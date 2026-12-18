"""PH3-C04 offline restart, whole-state replay and storage failures for #92."""

import ctypes as c
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile

from verify_passage import ROOT, record, report_case, require
from verify_summit import summit_trace

CASE = "PH3-C04"
ORACLE = [sys.executable, "specs/phase-03/check.py", "--case", CASE, "--"]


def commands(case=CASE):
    spec = json.loads((ROOT / "specs/phase-03/cases.json").read_text())
    return [{"op": op, "args": args} for name in spec["cases"][case]
            for op, args, *_ in spec["segments"][name]]


def trace(adapter, steps, delay, *options):
    result = subprocess.run([str(adapter), "--trace", "--worker-pid", "--tick-delay-ms", str(delay), *options],
                            input=json.dumps({"version": 1, "steps": steps}), text=True,
                            capture_output=True, timeout=30, check=True)
    return json.loads(result.stdout)


def beacon_trace():
    hashes, events = summit_trace()
    party = b"".join(struct.pack("<32s4I", *m) for m in (
        (b"Ira", 1, 12, 4, 0), (b"Neri", 7, 8, 4, 0),
        (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)))
    beacon = struct.pack("<10I", 8, 3, 1, 7, 11, 3, 2, 4, 5, 0) + party + struct.pack("<4I", 1, 0, 1, 1)
    hashes.extend([hashes[-1]] * 3 + [hashlib.sha256(beacon).hexdigest()] * 2)
    events.extend([[], [], [], [[19, 11, 3, 0], [26, 11, 0, 0]], []])
    return hashes, events


def check_replay(adapter, steps):
    hashes, events = beacon_trace()
    for delay in (0, 10):
        restored = trace(adapter, steps, delay)
        uninterrupted = trace(adapter, steps[:17] + steps[19:], delay)
        before = {row.pop("pid") for row in restored[:18]}
        after = {row.pop("pid") for row in restored[18:]}
        require(len(before) == len(after) == 1 and before.isdisjoint(after), "worker was not replaced")
        require(len({row.pop("pid") for row in uninterrupted}) == 1, "unexpected worker replacement")
        require(len(restored) == 22 and restored[:17] + restored[19:] == uninterrupted,
                f"restored and uninterrupted traces differ at {delay} ms")
        for i, row in enumerate(restored):
            require(row["sha256"] == hashes[i] and row["semantic"] == events[i],
                    f"step {i + 1} canonical state or events differ at {delay} ms")
    print("Distinct workers and identical uninterrupted suffix at 0/10 ms. Spire and beacon SHA-256",
          hashes[16], hashes[-1])


def check_storage(adapter, steps, root):
    sys.path.insert(0, str(adapter.parent))
    module = runpy.run_path(str(adapter))
    game = module["Campaign"](root)
    try:
        for index, step in enumerate(steps[:18], 1):
            game.step(step["op"], step["args"])
            if index in (1, 6, 10):
                buf = (c.c_uint8 * module["STATE_SIZE"])()
                require(game.core.crystal_write_spire_checkpoint(game.handle, buf, len(buf)) == 5,
                        f"premature save at step {index}")
        slots = game.slots()
        saved = slots.read("1")
        require(saved == game.canonical(), "slot differs from live spire")
        game.step("open_gate", {})
        live = game.canonical()

        def unchanged():
            require(game.canonical() == live and not game.drain(), "failed restore changed live state")

        def reject_native(payload, expected):
            data = (c.c_uint8 * len(payload)).from_buffer_copy(payload)
            code = game.core.crystal_restore_checkpoint(game.handle, data, len(data))
            require(code == expected, f"restore returned {code} instead of {expected}")
            unchanged()

        reject_native(saved[:-1], 10)
        for offset, value, code in ((0, 99, 11), (4, 2, 12), (8, 2, 13), (28, 3, 10),
                                    (32, 10, 10), (40, 0, 10), (132, 2, 10), (232, 0, 10),
                                    (236, 2, 10), (240, 0, 10), (244, 1, 10)):
            bad = bytearray(saved)
            struct.pack_into("<I", bad, offset, value)
            reject_native(bad, code)
        reject_native(struct.pack("<I", 9) + bytes(268), 11)

        # Produce a real V7 Lantern Ford payload and prove both directions reject conversion.
        config = module["Config"]
        cfg = config(c.sizeof(config), 1, 2, 1, 7)
        lantern = module["HANDLE"]()
        core = game.core
        require(core.crystal_create(c.byref(cfg), c.byref(lantern)) == 0, "Lantern Ford creation")
        try:
            v7 = (c.c_uint8 * 300)()
            require(core.crystal_write_canonical_state(lantern, v7, len(v7)) == 0 and v7[0] == 7,
                    "V7 write failed")
            require(core.crystal_restore_checkpoint(lantern, v7, len(v7)) == 0, "V7 restore failed")
            reject_native(bytes(v7), 12)
            data = (c.c_uint8 * len(saved)).from_buffer_copy(saved)
            require(core.crystal_restore_checkpoint(lantern, data, len(data)) == 12, "V8 entered V7")
        finally:
            core.crystal_destroy(lantern)

        manifest = root / "packs/windward@1.json"
        original = manifest.read_bytes()
        manifest.write_bytes(original.replace(b"windward@1", b"unknown@1"))
        require(game.restore() == 12, "accepted foreign manifest")
        unchanged()
        manifest.write_bytes(original)

        primary = root / "slots/1.checkpoint"
        envelope = primary.read_bytes()
        primary.write_bytes(envelope[:-1])
        require(game.restore() == 10, "truncated slot loaded without backup")
        unchanged()
        primary.write_bytes(envelope)
        require(game.restore() == 0 and game.canonical() == saved, "valid restore failed")

        # A prior valid slot must not hide intact but incompatible content.
        for offset, value, expected in ((0, 99, 11), (4, 2, 12), (8, 2, 13)):
            bad = bytearray(saved)
            struct.pack_into("<I", bad, offset, value)
            slots.write("1", bad)
            live = game.canonical()
            require(game.restore() == expected, "incompatibility hidden by backup")
            unchanged()
            primary.write_bytes(envelope)

        # Win with a different seed so a mistaken replacement is observable.
        game.step("start", {**steps[0]["args"], "seed": 31})
        for step in steps[1:17]:
            game.step(step["op"], step["args"])
        live = game.canonical()
        require(live != saved and not game.save(before_replace=True), "interruption failed")
        require(primary.read_bytes() == envelope and not list(primary.parent.glob(".staged-*")),
                "interrupted write replaced primary or leaked staging")
        unchanged()
        require(game.save() and slots.read("1") == live and slots.read("1", backup=True) == saved,
                "previous-good rotation failed")
        primary.write_bytes(primary.read_bytes()[:-1])
        recovered = trace(adapter, steps[18:], 0, "--worker", str(root))
        require(recovered[0]["sha256"] == hashlib.sha256(saved).hexdigest() and
                recovered[1]["code"] == "cleared" and recovered[-1]["code"] == "finished",
                "fresh worker failed to recover the previous spire")
        unchanged()
    finally:
        game.close()
    print("V7 round trip, cross-pack/profile/schema rejection, invalid fields, truncation, "
          "interruption and fresh-process previous-good recovery passed")


def verify(checks, root):
    built = root / "native"
    adapter = built / "campaign-adapter"
    record(checks, "build beacon adapter", ["make", f"BUILD_DIR={built}", str(adapter)])
    mutant = root / "lost-seal"
    shutil.copytree(built, mutant)
    source = (ROOT / "core/src/crystal_core.c").read_text()
    commit = "*core = next;"
    start = source.index("static CrystalResult restore_spire(")
    end = source.index("\n}", start)
    require(source.count(commit, start, end) == 1, "missing spire restore commit")
    offset = source.index(commit, start, end) + len(commit)
    broken = mutant / "lost.c"
    broken.write_text(source[:offset] + " core->windward.seal = 0;" + source[offset:])
    mac = sys.platform == "darwin"
    lib = mutant / ("libcrystal_core.dylib" if mac else "libcrystal_core.so")
    record(checks, "build lost-seal mutant", [
        "cc", "-std=c99", "-fPIC", "-dynamiclib" if mac else "-shared",
        "-Icore/include", str(broken), "-o", str(lib)])
    record(checks, "lost seal detected", ORACLE + [str(mutant / adapter.name)], expected_exit=1,
           predicate=lambda r: r.stderr.startswith(f"{CASE} run 1: step 19 (restart):")
           and '"seal":true' in r.stderr and '"seal":false' in r.stderr)
    offline = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] if mac else []
    record(checks, "intact beacon", offline + ORACLE + [str(adapter)],
           predicate=lambda r: "PH3-C04 adapter passed (22 steps)" in r.stdout)
    record(checks, "offline replacement, replay and recovery",
           offline + [sys.executable, "-B", str(Path(__file__).resolve()), str(adapter)])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        path = Path(sys.argv[1])
        steps = commands()
        check_replay(path, steps)
        with tempfile.TemporaryDirectory() as tmp:
            check_storage(path, steps, Path(tmp))
    else:
        report_case(CASE, 92, verify)
