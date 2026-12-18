#!/usr/bin/env python3
"""Translate Windward v1 operations and public core snapshots for PH3-C01 through PH3-C05."""

import argparse
import ctypes as c
import hashlib
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import time

from checkpoint_store import CheckpointStore, InvalidCheckpoint
from local_import import ImportFailure, LocalPacks, WINDWARD_PACK, WINDWARD_SOURCE
from party_adapter import (TARGETING_STATE_SIZE, BattleCommand, BattleTargets, CLASSES,
                           CLASSIC_V1, Config, HANDLE, Party, PROFILE_NAMES, PROFILES,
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
          17: "miss", 18: "retargeted", 4: "victory", 25: "seal_awarded", 13: "coins_awarded", 26: "ending"}
RESULTS = {0: "ok", 17: "unreachable", 24: "skiff_required", 25: "already_owned", 26: "seal_required",
           27: "class_required", 19: "item_unavailable", 22: "no_charges", 21: "invalid_target",
           5: "invalid_command", 28: "cleared", 29: "finished"}
PLACES = {1: "quay", 2: "spire", 3: "beacon"}


class Command(c.Structure):
    _fields_ = [("size", U32), ("kind", U32)]


class Windward(c.Structure):
    _fields_ = [(name, U32) for name in ("size", "skiff", "rods", "seal", "ended")]


class Campaign:
    def __init__(self, directory=None, profile=CLASSIC_V1):
        self.profile = profile
        self.directory = directory
        self.core = load_core()
        self.core.crystal_dispatch.argtypes = (HANDLE, c.POINTER(Command))
        self.core.crystal_get_windward.argtypes = (HANDLE, c.POINTER(Windward), U32)
        self.core.crystal_write_spire_checkpoint.argtypes = (HANDLE, c.POINTER(c.c_uint8), U32)
        self.handle = HANDLE()

    def close(self):
        self.core.crystal_destroy(self.handle)
        self.handle = HANDLE()

    def start(self, args):
        seed = args["seed"]
        if args["pack"] != WINDWARD_PACK:
            raise ValueError("unknown_pack")
        if args["profile"] not in PROFILES or type(seed) is not int or not 0 <= seed <= 0xffffffff:
            raise ValueError("invalid profile or seed")
        with tempfile.TemporaryDirectory(prefix="windward-") as directory:
            source = Path(directory) / "source.fixture"
            source.write_bytes(WINDWARD_SOURCE)
            packs = LocalPacks((self.directory or Path(directory)) / "packs")
            packs.import_source(source)
            packs.load(args["pack"])
        profile = PROFILES[args["profile"]]
        fresh = self.create(seed, profile)
        self.profile = profile
        self.close()
        self.handle = fresh

    def create(self, seed, profile):
        config = Config(c.sizeof(Config), 1, WINDWARD_V1, profile, seed)
        fresh = HANDLE()
        check(self.core.crystal_create(c.byref(config), c.byref(fresh)))
        return fresh

    def slots(self):
        if self.directory is None:
            raise ValueError("missing storage directory")
        # Let the core identify intact foreign V7 and replay-only V9 payloads.
        # Keep the original Classic slot path compatible with PH3-C04.
        folder = "slots" if self.profile == CLASSIC_V1 else "slots-enhanced-v1"
        return CheckpointStore(self.directory / folder, payload_size=STATE_SIZE,
                               legacy_payload_sizes=(TARGETING_STATE_SIZE, TRAINING_SIZE))

    def save(self, *, before_replace=False):
        data = (c.c_uint8 * STATE_SIZE)()
        check(self.core.crystal_write_spire_checkpoint(self.handle, data, len(data)))
        return self.slots().write("1", bytes(data), before_replace=before_replace)

    def restore(self):
        # Only the published manifest and slot files survive process replacement.
        store = self.slots()
        try:
            LocalPacks(self.directory / "packs").load(WINDWARD_PACK)
        except ImportFailure:
            return 12
        for backup in (False, True):
            try:
                payload = store.read("1", backup=backup)
            except InvalidCheckpoint:
                continue
            data = (c.c_uint8 * len(payload)).from_buffer_copy(payload)
            fresh = self.create(0, self.profile)
            try:
                self.drain(fresh)  # Discard the new handle's tick-zero arrival.
                code = self.core.crystal_restore_checkpoint(fresh, data, len(data))
                if code == 10:  # Invalid state can recover from the previous slot.
                    continue
                if code:
                    return code  # Never mask pack, profile or schema incompatibility.
                self.close()
                self.handle = fresh
                fresh = HANDLE()
                return 0
            finally:
                self.core.crystal_destroy(fresh)
        return 10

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

    def drain(self, handle=None):
        handle = self.handle if handle is None else handle
        events = (SemanticEvent * 5)()
        count = U32()
        poll = self.core.crystal_poll_semantic_events
        check(poll(handle, events, len(events), c.sizeof(SemanticEvent), c.byref(count)))
        rows = [(e.event.kind, e.event.tick, e.subject, e.value) for e in events[:count.value]]
        check(poll(handle, None, 0, c.sizeof(SemanticEvent), c.byref(count)))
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
        elif op in ("save", "restart"):
            if args != {"slot": 1} or type(args["slot"]) is not int:
                raise ValueError("invalid slot")
            if op == "save":
                if not self.save():
                    raise ValueError("interrupted save")
            else:
                check(self.restore())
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


def worker(steps, options):
    session = Campaign(options.worker, PROFILES[options.profile])
    rows = []
    try:
        for step in steps:
            if options.tick_delay_ms:
                time.sleep(options.tick_delay_ms / 1000)
            row, events = session.step(step["op"], step["args"])
            if options.trace:
                row["sha256"] = hashlib.sha256(session.canonical()).hexdigest()
                row["semantic"] = events
            if options.worker_pid:
                row["pid"] = os.getpid()
            rows.append(row)
    finally:
        session.close()
    return rows


def run_request(steps, options, root):
    rows = []
    directory = None
    # Wait for the previous game process to exit before launching its successor.
    boundaries = [i for i, step in enumerate(steps) if step["op"] in ("start", "restart")]
    if steps and (not boundaries or boundaries[0] != 0):
        raise ValueError("start required")
    for start, end in zip(boundaries, boundaries[1:] + [len(steps)]):
        if steps[start]["op"] == "start":
            directory = root / str(start)
            profile = steps[start]["args"]["profile"]
        if directory is None:
            raise ValueError("start required")
        argv = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker", str(directory),
                "--profile", profile, "--tick-delay-ms", str(options.tick_delay_ms)]
        if options.trace:
            argv.append("--trace")
        if options.worker_pid:
            argv.append("--worker-pid")
        request = {"version": 1, "steps": steps[start:end]}
        run = subprocess.run(argv, input=json.dumps(request), capture_output=True, text=True, timeout=30)
        if run.returncode:
            raise ValueError(f"campaign worker exited {run.returncode}: {run.stderr.strip()}")
        rows.extend(json.loads(run.stdout))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--tick-delay-ms", type=int, default=0)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--profile", choices=PROFILES, default="Classic@1", help=argparse.SUPPRESS)
    parser.add_argument("--worker-pid", action="store_true", help=argparse.SUPPRESS)
    options = parser.parse_args()
    enable_offline()
    request = json.load(sys.stdin)
    if type(request["version"]) is not int or request["version"] != 1:
        raise ValueError("unsupported version")
    if options.worker is not None:
        rows = worker(request["steps"], options)
    else:
        with tempfile.TemporaryDirectory(prefix="windward-") as directory:
            rows = run_request(request["steps"], options, Path(directory))
    json.dump(rows, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError) as error:
        sys.exit(str(error))
