#!/usr/bin/env python3
"""Translate Windward v1 operations and public core snapshots for PH3-C01 through PH3-C03."""

import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

from local_import import LocalPacks, WINDWARD_PACK, WINDWARD_SOURCE
from party_adapter import (BattleCommand, BattleTargets, CLASSES, CLASSIC_V1, Config, HANDLE, Party, PROFILE_NAMES,
                           SemanticEvent, U32, check, enable_offline, load_core)

WINDWARD_V1 = 3
STATE_SIZE = 248
TRAINING_SIZE = 272
WINDWARD_CLASSES = CLASSES + ("conductor",)
ACTIONS = {"claim_skiff": 6, "sail": 7, "open_gate": 8, "promote": 9,
           "equip": 10, "challenge": 11}
ARGS = {"promote": {"member": "Neri"}, "equip": {"member": "Neri", "item": "rod"}}
BATTLE_ACTIONS = {"attack": 1, "cast": 2, "wait": 5}
EVENTS = {19: "arrived", 20: "skiff_acquired", 21: "sailed", 22: "promoted",
          9: "equipped", 2: "battle_started", 23: "charge_spent", 3: "hit", 24: "waited",
          17: "miss", 4: "victory", 25: "seal_awarded", 13: "coins_awarded"}
RESULTS = {0: "ok", 17: "unreachable", 24: "skiff_required", 25: "already_owned", 26: "seal_required",
           27: "class_required", 19: "item_unavailable", 22: "no_charges", 21: "invalid_target",
           5: "invalid_command", 28: "cleared"}
PLACES = {1: "quay", 2: "spire"}


class Command(c.Structure):
    _fields_ = [("size", U32), ("kind", U32)]


class Windward(c.Structure):
    _fields_ = [(name, U32) for name in ("size", "skiff", "rods", "seal", "ended")]


class Campaign:
    def __init__(self):
        self.core = load_core()
        self.core.crystal_dispatch.argtypes = (HANDLE, c.POINTER(Command))
        self.core.crystal_get_windward.argtypes = (HANDLE, c.POINTER(Windward), U32)
        self.handle = HANDLE()

    def close(self):
        self.core.crystal_destroy(self.handle)
        self.handle = HANDLE()

    def start(self, args):
        seed = args["seed"]
        if args["pack"] != WINDWARD_PACK:
            raise ValueError("unknown_pack")
        if args["profile"] != "Classic@1" or type(seed) is not int or not 0 <= seed <= 0xffffffff:
            raise ValueError("invalid profile or seed")
        with tempfile.TemporaryDirectory(prefix="windward-") as directory:
            root = Path(directory)
            source = root / "source.fixture"
            source.write_bytes(WINDWARD_SOURCE)
            packs = LocalPacks(root / "packs")
            packs.import_source(source)
            manifest = packs.load(args["pack"])
            if manifest["pack"] != WINDWARD_PACK:
                raise ValueError("unknown_pack")
        # Replace a running session only after validation and successful creation.
        config = Config(c.sizeof(Config), 1, WINDWARD_V1, CLASSIC_V1, seed)
        fresh = HANDLE()
        check(self.core.crystal_create(c.byref(config), c.byref(fresh)))
        self.close()
        self.handle = fresh

    def battle(self):
        battle = BattleTargets()
        check(self.core.crystal_get_battle_targets(self.handle, c.byref(battle), c.sizeof(battle)))
        return battle

    def state(self):
        party, world = Party(), Windward()
        check(self.core.crystal_get_party(self.handle, c.byref(party), c.sizeof(party)))
        check(self.core.crystal_get_windward(self.handle, c.byref(world), c.sizeof(world)))
        battle = self.battle()
        hp = [target.hp for target in battle.targets[:battle.target_count]]
        actor = party.members[battle.active_slot].choice.name.decode() if hp else None
        neri = party.members[1]
        return {"profile": PROFILE_NAMES[party.profile], "place": PLACES[party.place],
                "skiff": bool(world.skiff), "class": WINDWARD_CLASSES[neri.choice.class_id],
                "charges": neri.charges, "rod": {0: "Neri", 1: "bag"}[world.rods],
                "hp": hp or None, "turn": actor, "draws": party.rng, "seal": bool(world.seal),
                "coins": party.coins, "ended": bool(world.ended)}

    def drain(self):
        events = (SemanticEvent * 5)()
        count = U32()
        poll = self.core.crystal_poll_semantic_events
        check(poll(self.handle, events, len(events), c.sizeof(SemanticEvent), c.byref(count)))
        rows = [(e.event.kind, e.event.tick, e.subject, e.value) for e in events[:count.value]]
        check(poll(self.handle, None, 0, c.sizeof(SemanticEvent), c.byref(count)))
        if count.value:
            raise ValueError("second event drain not empty")
        return rows

    def canonical(self):
        size = TRAINING_SIZE if self.battle().target_count else STATE_SIZE
        data = (c.c_uint8 * size)()
        check(self.core.crystal_write_canonical_state(self.handle, data, len(data)))
        return bytes(data)

    def step(self, op, args):
        if op == "start":
            self.start(args)
            code = 0
        else:
            if not self.handle:
                raise ValueError("start required")
            if op in BATTLE_ACTIONS:
                target = args.get("target", 0)
                if (args != ({"target": target} if op != "wait" else {}) or
                        type(target) is not int or not 0 <= target <= 0xffffffff):
                    raise ValueError("invalid battle arguments")
                cmd = BattleCommand(c.sizeof(BattleCommand), BATTLE_ACTIONS[op],
                                    self.battle().active_slot, target)
                code = self.core.crystal_dispatch_battle(self.handle, c.byref(cmd))
            else:
                if op not in ACTIONS or args != ARGS.get(op, {}):
                    raise ValueError("invalid campaign command")
                cmd = Command(c.sizeof(Command), ACTIONS[op])
                code = self.core.crystal_dispatch(self.handle, c.byref(cmd))
            if code == 0:
                check(self.core.crystal_step(self.handle))
        events = self.drain()
        row = {"code": RESULTS[code], "events": [EVENTS[e[0]] for e in events], "state": self.state()}
        return row, events


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--tick-delay-ms", type=int, default=0)
    options = parser.parse_args()
    enable_offline()
    request = json.load(sys.stdin)
    if type(request["version"]) is not int or request["version"] != 1:
        raise ValueError("unsupported version")
    session = Campaign()
    rows = []
    try:
        for step in request["steps"]:
            if options.tick_delay_ms:
                time.sleep(options.tick_delay_ms / 1000)
            row, events = session.step(step["op"], step["args"])
            if options.trace:
                row["sha256"] = hashlib.sha256(session.canonical()).hexdigest()
                row["semantic"] = events
            rows.append(row)
    finally:
        session.close()
    json.dump(rows, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError) as error:
        sys.exit(str(error))
