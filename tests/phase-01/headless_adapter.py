#!/usr/bin/env python3
"""Translate the Phase 01 JSON command boundary to the public Crystal C ABI."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import sys
import time

U32 = c.c_uint32
HANDLE = c.c_void_p
ABI_VERSION = 1
OK = 0
INVALID_COMMAND = 5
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


def trace_tick(lib, handle, state, events):
    data = (c.c_uint8 * CANONICAL_STATE_SIZE)()
    check(lib.crystal_write_canonical_state(handle, data, len(data)), "canonical state")
    return {
        "tick": state["tick"],
        "state_hash": hashlib.sha256(data).hexdigest(),
        "events": events,
    }


def run(lib, request, trace=False, delay_ms=0):
    if type(request["version"]) is not int or request["version"] != 1:
        raise ValueError("unsupported request version")
    if not isinstance(request["steps"], list):
        raise ValueError("steps must be an array")

    handle = HANDLE()
    results = []
    tick_trace = []
    try:
        for row in request["steps"]:
            op, args = row["op"], row["args"]
            if op == "create":
                if handle:
                    raise ValueError("a core already exists")
                seed = args["seed"]
                if type(seed) is not int or not 0 <= seed <= 0xFFFFFFFF:
                    raise ValueError("seed must be an unsigned 32-bit integer")
                config = Config(c.sizeof(Config), ABI_VERSION, FIXTURES.get(args["fixture"], 0),
                                PROFILES.get(args["profile"], 0), seed)
                check(lib.crystal_create(c.byref(config), c.byref(handle)), "create")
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
            else:
                raise ValueError(f"unsupported operation {op!r}")
    finally:
        lib.crystal_destroy(handle)
    return tick_trace if trace else results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--tick-delay-ms", type=int, default=0)
    args = parser.parse_args()
    if args.tick_delay_ms < 0:
        parser.error("--tick-delay-ms must be nonnegative")
    try:
        result = run(load_core(), json.load(sys.stdin), args.trace, args.tick_delay_ms)
        print(json.dumps(result, separators=(",", ":")))
    except (KeyError, TypeError, ValueError, OSError) as error:
        print(f"headless adapter: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
