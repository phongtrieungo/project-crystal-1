#!/usr/bin/env python3
"""Translate the Phase 01 JSON command boundary to the public Crystal C ABI."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from checkpoint_store import CheckpointStore, InvalidCheckpoint
from local_import import ImportFailure, LocalPacks

U32 = c.c_uint32
HANDLE = c.c_void_p
ABI_VERSION = 1
OK = 0
INVALID_COMMAND = 5
INVALID_SAVE = 10
RESTORE_ERRORS = {
    INVALID_SAVE: "invalid_save", 11: "incompatible_schema",
    12: "incompatible_content", 13: "incompatible_profile",
}
DEFAULT_CONFIG = {"fixture": "corridor-v1", "profile": "classic@1", "seed": 0}
FIXTURES = {"corridor-v1": 1}
PROFILES = {"classic@1": 1}
COMMANDS = {"east": 1, "attack": 2}
MODES = {1: "world", 2: "battle"}
EVENTS = {1: "moved", 2: "battle_started", 3: "hit", 4: "battle_won"}
MAX_EVENTS = 2
CANONICAL_STATE_SIZE = 32


class Config(c.Structure):
    _fields_ = [(name, U32) for name in ("size", "abi_version", "fixture", "profile", "seed")]


class Command(c.Structure):
    _fields_ = [("size", U32), ("kind", U32)]


class Snapshot(c.Structure):
    _fields_ = [(name, U32) for name in ("size", "tick", "x", "mode", "rng", "target_hp")]


class Event(c.Structure):
    _fields_ = [("kind", U32), ("tick", U32)]


def load_core():
    extension = ".dylib" if sys.platform == "darwin" else ".so"
    lib = c.CDLL(str(Path(__file__).resolve().with_name("libcrystal_core" + extension)))
    signatures = [
        ("crystal_create", (c.POINTER(Config), c.POINTER(HANDLE)), c.c_int32),
        ("crystal_destroy", (HANDLE,), None),
        ("crystal_dispatch", (HANDLE, c.POINTER(Command)), c.c_int32),
        ("crystal_step", (HANDLE,), c.c_int32),
        ("crystal_get_snapshot", (HANDLE, c.POINTER(Snapshot), U32), c.c_int32),
        ("crystal_write_canonical_state", (HANDLE, c.POINTER(c.c_uint8), U32), c.c_int32),
        ("crystal_restore_checkpoint", (HANDLE, c.POINTER(c.c_uint8), U32), c.c_int32),
        ("crystal_poll_events", (HANDLE, c.POINTER(Event), U32, U32, c.POINTER(U32)), c.c_int32),
    ]
    for name, args, result in signatures:
        function = getattr(lib, name)
        function.argtypes = args
        function.restype = result
    return lib


def check(result, operation):
    if result != OK:
        raise ValueError(f"{operation} failed with ABI result {result}")


def snapshot(lib, handle):
    state = Snapshot()
    check(lib.crystal_get_snapshot(handle, c.byref(state), c.sizeof(state)), "snapshot")
    return {
        "tick": state.tick,
        "x": state.x,
        "mode": MODES[state.mode],
        "rng": state.rng,
        "target_hp": state.target_hp,
    }


def drain(lib, handle):
    events = (Event * MAX_EVENTS)()
    count = U32()
    check(lib.crystal_poll_events(handle, events, len(events), c.sizeof(Event), c.byref(count)),
          "poll events")
    return [{"kind": EVENTS[event.kind], "tick": event.tick} for event in events[:count.value]]


def canonical_bytes(lib, handle):
    data = (c.c_uint8 * CANONICAL_STATE_SIZE)()
    check(lib.crystal_write_canonical_state(handle, data, len(data)), "canonical state")
    return bytes(data)


def trace_tick(lib, handle, state, events):
    return {
        "tick": state["tick"],
        "state_hash": hashlib.sha256(canonical_bytes(lib, handle)).hexdigest(),
        "events": events,
    }


def create(lib, args, handle):
    seed = args["seed"]
    if type(seed) is not int or not 0 <= seed <= 0xFFFFFFFF:
        raise ValueError("seed must be an unsigned 32-bit integer")
    config = Config(c.sizeof(Config), ABI_VERSION, FIXTURES.get(args["fixture"], 0),
                    PROFILES.get(args["profile"], 0), seed)
    check(lib.crystal_create(c.byref(config), c.byref(handle)), "create")


def corrupt_copy(payload, fault):
    if fault == "truncate":
        return payload[:-1]
    offset = {"unknown_schema": 0, "other_content": 4, "other_profile": 8}.get(fault)
    if offset is None:
        raise ValueError(f"unsupported restore fault {fault!r}")
    return payload[:offset] + b"\xff" * 4 + payload[offset + 4:]


def restore_payload(lib, handle, store, slot, fault, *, backup=False):
    try:
        payload = store.read(slot, backup=backup)
    except InvalidCheckpoint:
        return INVALID_SAVE
    if fault is not None:
        payload = corrupt_copy(payload, fault)
    data = (c.c_uint8 * len(payload)).from_buffer_copy(payload)
    return lib.crystal_restore_checkpoint(handle, data, len(data))


def restore(lib, handle, store, args):
    temporary = not handle
    if temporary:
        create(lib, DEFAULT_CONFIG, handle)
    result = None
    try:
        fault = args.get("fault")
        result = restore_payload(lib, handle, store, args["slot"], fault)
        if result == INVALID_SAVE and fault is None:
            result = restore_payload(lib, handle, store, args["slot"], None, backup=True)
        if result == OK:
            return snapshot(lib, handle)
        if result not in RESTORE_ERRORS:
            check(result, "restore")
        return {"error": RESTORE_ERRORS[result],
                "snapshot": None if temporary else snapshot(lib, handle),
                "events": [event["kind"] for event in drain(lib, handle)]}
    finally:
        if temporary and result != OK:
            lib.crystal_destroy(handle)
            handle.value = None


def import_fixture(packs, fixture):
    fixtures = {
        "unknown-bytes-v1": b"unknown",
        "cleared-bytes-v1": b"crystal-test-pack-v1",
    }
    with tempfile.TemporaryDirectory(prefix="crystal-import-source-") as directory:
        source = Path(directory) / "input.fixture"
        source.write_bytes(fixtures[fixture])
        try:
            return packs.import_source(source)
        except ImportFailure as error:
            return {"error": str(error), "published": packs.published()}


def run_segment(lib, steps, store, packs, trace=False, delay_ms=0):
    handle = HANDLE()
    results = []
    tick_trace = []
    try:
        for row in steps:
            op, args = row["op"], row["args"]
            if op == "create":
                if handle:
                    raise ValueError("a core already exists")
                if "pack" in args:
                    if "fixture" in args:
                        raise ValueError("choose a pack or a fixture")
                    manifest = packs.load(args["pack"])
                    args = {**args, "fixture": manifest["pack"]}
                create(lib, args, handle)
                state = snapshot(lib, handle)
                results.append(state)
                if trace:
                    tick_trace.append(trace_tick(lib, handle, state, []))
            elif op in ("dispatch", "step"):
                if not handle:
                    raise ValueError("create a core before dispatching")
                command = Command(c.sizeof(Command), COMMANDS.get(args["command"], 0))
                result = lib.crystal_dispatch(handle, c.byref(command))
                if result != INVALID_COMMAND:
                    check(result, "dispatch")
                    if op == "step":
                        if delay_ms:
                            time.sleep(delay_ms / 1000)
                        check(lib.crystal_step(handle), "step")
                state = snapshot(lib, handle)
                events = drain(lib, handle)
                row = {"snapshot": state, "events": [event["kind"] for event in events]}
                if result == INVALID_COMMAND:
                    row["error"] = "invalid_command"
                elif trace and op == "step":
                    tick_trace.append(trace_tick(lib, handle, state, events))
                results.append(row)
            elif op == "save":
                if not handle:
                    raise ValueError("create or restore a core before saving")
                fault = args.get("fault")
                if fault not in (None, "before_replace"):
                    raise ValueError(f"unsupported save fault {fault!r}")
                saved = store.write(args["slot"], canonical_bytes(lib, handle),
                                    before_replace=fault == "before_replace")
                results.append("saved" if saved else "interrupted")
            elif op == "restore":
                result = restore(lib, handle, store, args)
                results.append(result)
                if trace and "error" not in result:
                    tick_trace.append(trace_tick(lib, handle, result, []))
            elif op == "import":
                results.append(import_fixture(packs, args["fixture"]))
            elif op == "load":
                if args["network"] is not False:
                    raise ValueError("expected local-only loading")
                packs.load(args["pack"])
                results.append("ready")
            else:
                raise ValueError(f"unsupported operation {op!r}")
    finally:
        lib.crystal_destroy(handle)
    return tick_trace if trace else results


def run_request(request, args, directory):
    if type(request["version"]) is not int or request["version"] != 1:
        raise ValueError("unsupported request version")
    steps = request["steps"]
    if not isinstance(steps, list):
        raise ValueError("steps must be an array")
    if args.worker or not any(step["op"] == "restart" for step in steps):
        store = CheckpointStore(directory)
        packs = LocalPacks(Path(directory) / "packs")
        return run_segment(load_core(), steps, store, packs, args.trace, args.tick_delay_ms)

    argv = [sys.executable, str(Path(__file__).resolve()), "--worker", "--slot-dir", str(directory),
            "--tick-delay-ms", str(args.tick_delay_ms)]
    if args.trace:
        argv.append("--trace")
    segment = []
    results = []
    for step in [*steps, None]:
        if step is not None and step["op"] != "restart":
            segment.append(step)
            continue
        if segment:
            # The worker exits and releases its core handle before the next worker starts.
            worker = subprocess.run(argv, input=json.dumps({"version": 1, "steps": segment}),
                                    capture_output=True, text=True, timeout=30)
            if worker.returncode:
                raise ValueError(f"checkpoint worker exited {worker.returncode}: {worker.stderr.strip()}")
            results.extend(json.loads(worker.stdout))
            segment.clear()
        if step is not None and not args.trace:
            results.append("empty")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--tick-delay-ms", type=int, default=0)
    parser.add_argument("--slot-dir", type=Path)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.tick_delay_ms < 0:
        parser.error("--tick-delay-ms must be nonnegative")
    try:
        request = json.load(sys.stdin)
        if args.slot_dir is not None:
            result = run_request(request, args, args.slot_dir)
        else:
            with tempfile.TemporaryDirectory(prefix="crystal-slots-") as directory:
                result = run_request(request, args, directory)
        print(json.dumps(result, separators=(",", ":")))
    except (KeyError, TypeError, ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"headless adapter: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
