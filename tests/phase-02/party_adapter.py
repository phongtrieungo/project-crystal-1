#!/usr/bin/env python3
"""Drive the public party ABI and local stores for the PH2-P03 oracle."""
import argparse
import ctypes as c
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from checkpoint_store import CheckpointStore, InvalidCheckpoint
from local_import import ImportFailure, LANTERN_PACK, LocalPacks

U32 = c.c_uint32
HANDLE = c.c_void_p
CLASSES = ("", "warden", "spark", "ranger", "medic", "skiffhand", "lanternist")
PARTY_STATE_SIZE = 232
TOWN_STATE_SIZE = 260
ENCOUNTER_STATE_SIZE = 280
QUEST_STATE_SIZE = 284
FIELD_STATE_SIZE = 288
TARGETING_STATE_SIZE = 300
CLASSIC_V1 = 1
ENHANCED_V1 = 2
PROFILES = {"Classic@1": CLASSIC_V1, "Enhanced@1": ENHANCED_V1}
PROFILE_NAMES = {profile_id: name for name, profile_id in PROFILES.items()}
ENTRIES = {None: 0, "fallen_target": 1}
LANTERN_FORD_V1 = 2
PARTY_CREATED = 5
PLACES = {1: "town:0,0", 2: "town:1,0", 3: "shop:0,0", 4: "trail:0,0",
          5: "trail:1,0", 6: "trail:2,0", 7: "trail:3,0", 8: "lookout:0,0", 9: "far_bank:0,0"}
DIRECTIONS = {"north": 1, "east": 2, "south": 3, "west": 4}
ACTORS = {"keeper": 1, "vendor": 2}
ITEMS = {"reed_blade": 1, "iron_lantern": 2}
ITEM_NAMES = {item_id: name for name, item_id in ITEMS.items()}
TARGETS = {"mote": 1, "wisp": 2, "guardian": 3, "reed_moth": 4, "silt_moth": 5}
TARGET_NAMES = {target_id: name for name, target_id in TARGETS.items()}
MISS_REASONS = {1: "fallen"}
INTENT_ERRORS = {5: "invalid_command", 15: "invalid_member", 16: "blocked",
                 17: "unreachable", 18: "insufficient_funds", 19: "item_unavailable",
                 20: "out_of_turn", 21: "invalid_target", 22: "no_charges", 23: "crossing_locked"}
QUEST_FLAGS = ("guardian_defeated", "crossing_open", "quest_rewarded", "crossed")


class Config(c.Structure):
    _fields_ = [(field, U32) for field in ("size", "abi", "fixture", "profile", "seed")]


class Choice(c.Structure):
    _fields_ = [("class_id", U32), ("name", c.c_char * 32)]


class Submission(c.Structure):
    _fields_ = [("size", U32), ("count", U32), ("members", Choice * 4)]


class Member(c.Structure):
    _fields_ = [("choice", Choice), ("hp", U32), ("power", U32), ("charges", U32)]


class Party(c.Structure):
    _fields_ = [(field, U32) for field in ("size", "count", "place", "rng", "profile",
                                         "coins", "tonics")] + [("members", Member * 4)]


class Event(c.Structure):
    _fields_ = [("kind", U32), ("tick", U32)]


class SemanticEvent(c.Structure):
    _fields_ = [("event", Event), ("subject", U32), ("value", U32)]


class TownCommand(c.Structure):
    _fields_ = [(field, U32) for field in ("size", "kind", "subject", "value")]


class Town(c.Structure):
    _fields_ = [(field, U32) for field in ("size", "shop_open", "reed_blades", "iron_lanterns")]
    _fields_ += [("equipment", U32 * 4)]


class BattleCommand(c.Structure):
    _fields_ = [(field, U32) for field in ("size", "kind", "actor", "target")]


class Battle(c.Structure):
    _fields_ = [(field, U32) for field in ("size", "active_slot", "target", "target_hp", "retreat_place")]


class BattleTarget(c.Structure):
    _fields_ = [("id", U32), ("hp", U32)]


class BattleTargets(c.Structure):
    _fields_ = [("size", U32), ("active_slot", U32), ("target_count", U32),
                ("targets", BattleTarget * 2), ("retreat_place", U32)]


class Quest(c.Structure):
    _fields_ = [(field, U32) for field in ("size", *QUEST_FLAGS)]


def load_core():
    suffix = ".dylib" if sys.platform == "darwin" else ".so"
    core = c.CDLL(str(Path(__file__).resolve().with_name("libcrystal_core" + suffix)))
    signatures = {
        "crystal_create": (c.POINTER(Config), c.POINTER(HANDLE)),
        "crystal_destroy": (HANDLE,),
        "crystal_dispatch_party": (HANDLE, c.POINTER(Submission)),
        "crystal_step": (HANDLE,),
        "crystal_get_party": (HANDLE, c.POINTER(Party), U32),
        "crystal_dispatch_town": (HANDLE, c.POINTER(TownCommand)),
        "crystal_get_town": (HANDLE, c.POINTER(Town), U32),
        "crystal_dispatch_battle": (HANDLE, c.POINTER(BattleCommand)),
        "crystal_enter_fixture_entry": (HANDLE, U32),
        "crystal_get_battle": (HANDLE, c.POINTER(Battle), U32),
        "crystal_get_battle_targets": (HANDLE, c.POINTER(BattleTargets), U32),
        "crystal_get_quest": (HANDLE, c.POINTER(Quest), U32),
        "crystal_poll_events": (HANDLE, c.POINTER(Event), U32, U32, c.POINTER(U32)),
        "crystal_poll_semantic_events": (HANDLE, c.POINTER(SemanticEvent), U32, U32, c.POINTER(U32)),
        "crystal_write_canonical_state": (HANDLE, c.POINTER(c.c_uint8), U32),
        "crystal_restore_checkpoint": (HANDLE, c.POINTER(c.c_uint8), U32),
    }
    for name, args in signatures.items():
        function = getattr(core, name)
        function.argtypes = args
        function.restype = None if name == "crystal_destroy" else c.c_int32
    return core


def check(result):
    if result:
        raise ValueError(f"unexpected ABI result {result}")


def result(code="ok", events=(), **fields):
    return {"code": code, "events": list(events), **fields}


def deny_socket(event, _args):
    if event.startswith("socket."):
        raise RuntimeError("socket access denied")


def enable_offline():
    sys.addaudithook(deny_socket)
    try:
        with socket.socket():
            pass
    except RuntimeError as error:
        if str(error) == "socket access denied":
            return
        raise
    raise RuntimeError("socket guard inactive")


class Session:
    def __init__(self, directory, tick_delay_ms=0, profile=CLASSIC_V1):
        self.core = load_core()
        self.handle = HANDLE()
        self.seed = 0
        self.profile = profile
        self.tick_delay_ms = tick_delay_ms
        self.packs = LocalPacks(directory / "packs")
        self.slots = CheckpointStore(
            directory / "lantern-ford-v1", payload_size=TARGETING_STATE_SIZE,
            legacy_payload_sizes=(
                PARTY_STATE_SIZE, TOWN_STATE_SIZE, ENCOUNTER_STATE_SIZE,
                QUEST_STATE_SIZE, FIELD_STATE_SIZE,
            ),
        )

    def reset(self, args):
        seed = args["seed"]
        profile = args["profile"]
        if profile not in PROFILES or type(seed) is not int or not 0 <= seed <= 0xffffffff:
            raise ValueError("unsupported fixture profile or seed")
        self.profile = PROFILES[profile]
        self.seed = seed
        return result()

    def import_source(self, args):
        with tempfile.TemporaryDirectory(prefix="crystal-party-import-") as directory:
            source = Path(directory) / "input.fixture"
            source.write_bytes(args["source"].encode("utf-8"))
            try:
                manifest = self.packs.import_source(source)
            except ImportFailure as error:
                if str(error) == "unsupported_revision":
                    return result("unknown_revision")
                raise
        return result(pack=manifest["pack"])

    def load(self, args):
        if self.handle:
            raise ValueError("a party core is already loaded")
        try:
            manifest = self.packs.load(args["pack"])
        except ImportFailure as error:
            if str(error) == "unknown_pack":
                return result("missing_pack")
            raise
        if manifest["pack"] != LANTERN_PACK:
            raise ValueError("unsupported party pack")
        entry = args.get("entry")
        if entry not in ENTRIES:
            raise ValueError(f"unsupported fixture entry {entry!r}")
        config = Config(c.sizeof(Config), 1, LANTERN_FORD_V1, self.profile, self.seed)
        check(self.core.crystal_create(c.byref(config), c.byref(self.handle)))
        if entry is not None:
            check(self.core.crystal_enter_fixture_entry(self.handle, ENTRIES[entry]))
        return result()

    def party(self):
        party = Party()
        check(self.core.crystal_get_party(self.handle, c.byref(party), c.sizeof(party)))
        return party

    def battle(self):
        battle = Battle()
        check(self.core.crystal_get_battle(self.handle, c.byref(battle), c.sizeof(battle)))
        return battle

    def battle_targets(self):
        battle = BattleTargets()
        check(self.core.crystal_get_battle_targets(self.handle, c.byref(battle), c.sizeof(battle)))
        return battle

    def inspect(self, args):
        party = self.party()
        town = Town()
        check(self.core.crystal_get_town(self.handle, c.byref(town), c.sizeof(town)))
        counts = {"tonic": party.tonics, "reed_blade": town.reed_blades, "iron_lantern": town.iron_lanterns}
        battle = self.battle_targets()
        quest = Quest()
        check(self.core.crystal_get_quest(self.handle, c.byref(quest), c.sizeof(quest)))
        equipment = {party.members[slot].choice.name.decode("utf-8"): ITEM_NAMES[item]
                     for slot, item in enumerate(town.equipment) if item}
        targets = {TARGET_NAMES[t.id]: t.hp for t in battle.targets[:battle.target_count]}
        state = {
            "party": [[m.choice.name.decode("utf-8"), CLASSES[m.choice.class_id], m.hp, m.power, m.charges]
                      for m in party.members[:party.count]],
            "resources": {"coins": party.coins, "items": {name: count for name, count in counts.items() if count},
                          "equipment": equipment},
            "place": PLACES[party.place],
            "rng": party.rng,
            "profile": PROFILE_NAMES[party.profile],
            "pack": LANTERN_PACK,
            "battle": {"active": party.members[battle.active_slot].choice.name.decode("utf-8"),
                       "targets": targets} if battle.target_count else None,
            "flags": {name: bool(getattr(quest, name)) for name in QUEST_FLAGS},
        }
        return result(state={group: state[group] for group in args["groups"]})

    def create_party(self, args):
        choices = args["members"]
        submission = Submission(c.sizeof(Submission), len(choices))
        # For other counts the core reads only the count and rejects the submission.
        if len(choices) == len(submission.members):
            for slot, (name, class_name) in enumerate(choices):
                encoded = name.encode("utf-8")
                class_id = CLASSES.index(class_name) if class_name in CLASSES else 0
                if len(encoded) >= 32 or b"\0" in encoded:
                    encoded = b""
                submission.members[slot] = Choice(class_id, encoded)
        status = self.core.crystal_dispatch_party(self.handle, c.byref(submission))
        if status in (5, 14, 15):
            return result({5: "invalid_command", 14: "party_size", 15: "invalid_member"}[status])
        check(status)
        self.step()
        event = Event()
        count = U32()
        check(self.core.crystal_poll_events(
            self.handle, c.byref(event), 1, c.sizeof(event), c.byref(count)
        ))
        if count.value != 1 or event.kind != PARTY_CREATED:
            raise ValueError("expected one native party-created event")
        names = [member.choice.name.decode("utf-8") for member in self.party().members]
        return result(events=[{"party_created": names}])

    def town_action(self, op, args):
        if op == "move":
            kind, subject, value = 1, DIRECTIONS.get(args["direction"], 0), 0
        elif op == "interact":
            kind, subject, value = 2, ACTORS.get(args["target"], 0), 0
        elif op == "buy":
            kind, subject, value = 3, ITEMS.get(args["item"], 0), 0
        else:
            kind, subject, value = 4, self.actor_slot(args["actor"]), ITEMS.get(args["item"], 0)

        command = TownCommand(c.sizeof(TownCommand), kind, subject, value)
        return self.resolve(self.core.crystal_dispatch_town(self.handle, c.byref(command)))

    def actor_slot(self, name):
        party = self.party()
        matches = [slot for slot, member in enumerate(party.members[:party.count])
                   if member.choice.name.decode("utf-8") == name]
        return matches[0] if len(matches) == 1 else party.count

    def battle_action(self, op, args):
        actor = self.actor_slot(args["actor"])
        if op in ("attack", "cast"):
            kind = 1 if op == "attack" else 2
            target = TARGETS.get(args["target"], 0)
        elif op == "use_item":
            if args["item"] != "tonic":
                return result("item_unavailable")
            kind, target = 3, self.actor_slot(args["target"])
        else:
            kind, target = 4, 0
        command = BattleCommand(c.sizeof(BattleCommand), kind, actor, target)
        return self.resolve(self.core.crystal_dispatch_battle(self.handle, c.byref(command)))

    def resolve(self, status):
        if status in INTENT_ERRORS:
            return result(INTENT_ERRORS[status])
        check(status)
        self.step()
        events = (SemanticEvent * 3)()
        count = U32()
        check(self.core.crystal_poll_semantic_events(
            self.handle, events, len(events), c.sizeof(SemanticEvent), c.byref(count)
        ))
        return result(events=[self.project_event(event) for event in events[:count.value]])

    def step(self):
        if self.tick_delay_ms:
            time.sleep(self.tick_delay_ms / 1000)
        check(self.core.crystal_step(self.handle))

    def project_event(self, event):
        subject, value = event.subject, event.value
        if event.event.kind == 1:
            return {"moved": PLACES[subject]}
        if event.event.kind == 2:
            return {"encounter": [TARGET_NAMES[subject]]}
        if event.event.kind in (3, 10):
            key = "hit" if event.event.kind == 3 else "spell_hit"
            battle = self.battle_targets()
            remaining = next((t.hp for t in battle.targets[:battle.target_count] if t.id == subject), 0)
            return {key: [TARGET_NAMES[subject], value, remaining]}
        if event.event.kind == 4:
            return {"victory": {1: "trail", 2: "trail", 3: "lookout"}[subject]}
        if event.event.kind == 6:
            return {"dialogue": {1: "tide_notice", 2: "tide_released"}[subject]}
        if event.event.kind == 7:
            return {"shop_opened": {2: "vendor"}[subject]}
        if event.event.kind == 8:
            return {"purchased": [ITEM_NAMES[subject], value]}
        if event.event.kind == 9:
            member = self.party().members[subject]
            return {"equipped": [member.choice.name.decode("utf-8"), ITEM_NAMES[value]]}
        if event.event.kind == 11:
            member = self.party().members[value]
            return {"item_used": [{3: "tonic"}[subject], member.choice.name.decode("utf-8")]}
        if event.event.kind == 12:
            return {"fled": bool(value)}
        if event.event.kind == 13:
            return {"coins_awarded": value}
        if event.event.kind == 14:
            return {"guardian_defeated": bool(value)}
        if event.event.kind == 15:
            return {"crossing_open": bool(value)}
        if event.event.kind == 16:
            return {"crossed": bool(value)}
        if event.event.kind == 17:
            return {"miss": [TARGET_NAMES[subject], MISS_REASONS[value]]}
        if event.event.kind == 18:
            return {"retargeted": [TARGET_NAMES[subject], TARGET_NAMES[value]]}
        raise ValueError(f"unexpected native event {event.event.kind}")

    def save(self, args):
        fault = args.get("fault")
        if fault not in (None, "before_replace"):
            raise ValueError(f"unsupported save fault {fault!r}")
        payload = (c.c_uint8 * TARGETING_STATE_SIZE)()
        check(self.core.crystal_write_canonical_state(self.handle, payload, len(payload)))
        saved = self.slots.write(args["slot"], bytes(payload), before_replace=fault == "before_replace")
        return result("ok" if saved else "interrupted")

    def restore(self, args):
        source = args.get("source")
        if source not in (None, "truncated_copy"):
            raise ValueError(f"unsupported restore source {source!r}")

        def read(backup):
            try:
                payload = self.slots.read(args["slot"], backup=backup)
            except InvalidCheckpoint:
                return 10
            if source == "truncated_copy":
                payload = payload[:-1]
            data = (c.c_uint8 * len(payload)).from_buffer_copy(payload)
            return self.core.crystal_restore_checkpoint(self.handle, data, len(data))

        fresh = not self.handle
        if fresh:
            loaded = self.load({"pack": LANTERN_PACK})
            if loaded["code"] != "ok":
                return loaded
        status = read(False)
        if status == 10 and source is None:
            status = read(True)
        if status and fresh:
            self.core.crystal_destroy(self.handle)
            self.handle = HANDLE()
        if status in (10, 11, 12, 13):
            return result({10: "invalid_checkpoint", 11: "incompatible_schema",
                           12: "incompatible_content", 13: "incompatible_profile"}[status])
        check(status)
        return result()

    def run(self, steps, offline):
        if offline:
            enable_offline()
        operations = {"reset": self.reset, "import": self.import_source, "load": self.load,
                      "create_party": self.create_party, "inspect": self.inspect,
                      "save": self.save, "restore": self.restore}
        results = []
        try:
            for step in steps:
                op, args = step["op"], step["args"]
                if op == "network" and args["mode"] == "denied":
                    if not offline:
                        enable_offline()
                        offline = True
                    results.append(result())
                elif op in ("move", "interact", "buy", "equip"):
                    results.append(self.town_action(op, args))
                elif op in ("attack", "cast", "use_item", "flee"):
                    results.append(self.battle_action(op, args))
                else:
                    results.append(operations[op](args))
            return results
        finally:
            self.core.crystal_destroy(self.handle)


def run_request(steps, root, tick_delay_ms=0):
    directory = root
    segment = []
    results = []
    offline = False
    profile = "Classic@1"
    for index, step in enumerate([*steps, None]):
        op = step["op"] if step is not None else None
        if op not in (None, "reset", "restart"):
            segment.append(step)
            continue
        if segment:
            argv = [sys.executable, str(Path(__file__).resolve()), "--worker", str(directory),
                    "--tick-delay-ms", str(tick_delay_ms), "--profile", profile]
            if offline:
                argv.append("--offline")
            worker = subprocess.run(argv, input=json.dumps({"version": 1, "steps": segment}),
                                    capture_output=True, text=True, timeout=30)
            if worker.returncode:
                raise ValueError(f"party worker exited {worker.returncode}: {worker.stderr.strip()}")
            results.extend(json.loads(worker.stdout))
            offline |= any(row["op"] == "network" for row in segment)
            segment.clear()
        if op == "reset":
            directory = root / str(index)
            offline = False
            profile = step["args"].get("profile", "Classic@1")
            segment.append(step)
        elif op == "restart":
            results.append(result())
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--offline", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--profile", default="Classic@1", help=argparse.SUPPRESS)
    parser.add_argument("--tick-delay-ms", type=int, default=0)
    args = parser.parse_args()
    if args.tick_delay_ms < 0:
        parser.error("--tick-delay-ms must be nonnegative")
    if args.profile not in PROFILES:
        parser.error(f"unsupported profile {args.profile!r}")
    try:
        request = json.load(sys.stdin)
        if type(request["version"]) is not int or request["version"] != 1:
            raise ValueError("unsupported request version")
        steps = request["steps"]
        if not isinstance(steps, list):
            raise ValueError("steps must be an array")
        if args.worker is not None:
            output = Session(args.worker, args.tick_delay_ms, PROFILES[args.profile]).run(steps, args.offline)
        else:
            with tempfile.TemporaryDirectory(prefix="crystal-party-") as directory:
                output = run_request(steps, Path(directory), args.tick_delay_ms)
        print(json.dumps(output, allow_nan=False))
    except (KeyError, OSError, RuntimeError, TypeError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"party adapter: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
