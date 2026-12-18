"""PH3-C05 paired campaign replay, independent slot 1 saves and targeting faults."""

import ctypes as c
import hashlib
from pathlib import Path
import runpy
import shutil
import struct
import sys
import tempfile

from verify_beacon import beacon_trace, commands, trace
from verify_passage import ROOT, record, report_case, require
from verify_training import training_trace

CASE = "PH3-C05"
ORACLE = [sys.executable, "specs/phase-03/check.py", "--case", CASE, "--"]


def enhanced_trace():
    hashes, events = training_trace(profile=2)
    party = b"".join(struct.pack("<32s4I", *m) for m in (
        (b"Ira", 1, 12, 4, 0), (b"Neri", 7, 8, 4, 0),
        (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)))
    # Ira's turn, victory through the restored retry, then the two gate attempts.
    for tick in (8, 9, 9, 9, 9, 9, 10, 10):
        battle, ended = tick == 8, tick == 10
        header = struct.pack("<10I", 9 if battle else 8, 3, 2, 7, tick, 3 if ended else 2,
                             1 if battle else 2, 4, 0 if battle else 5, 0)
        tail = struct.pack("<4I", 1, 0, int(not battle), int(ended))
        if battle:
            tail += struct.pack("<6I", 0, 2, 0, 0, 1, 4)
        hashes.append(hashlib.sha256(header + party + tail).hexdigest())
    events.extend([[[24, 8, 1, 0]],
                   [[18, 9, 0, 1], [3, 9, 1, 4], [4, 9, 1, 0], [25, 9, 0, 1], [13, 9, 0, 5]],
                   [], [], [], [], [[19, 10, 3, 0], [26, 10, 0, 0]], []])
    return hashes, events


def check_routes(adapter, steps):
    expected = (beacon_trace(), enhanced_trace())
    for delay in (0, 10):
        rows = trace(adapter, steps, delay)
        require(len(rows) == 43, "wrong paired trace length")
        workers = set()
        for route, inputs, (hashes, events) in zip(
                (rows[:22], rows[22:]), (steps[:22], steps[22:]), expected):
            split = len(route) - 4
            for segment in (route[:split], route[split:]):
                pids = {row.pop("pid") for row in segment}
                require(len(pids) == 1 and workers.isdisjoint(pids), "expected a fresh worker")
                workers.update(pids)
            for i, row in enumerate(route):
                require(row["sha256"] == hashes[i] and row["semantic"] == events[i],
                        f"{route[0]['state']['profile']} step {i+1} mismatch at {delay} ms")
            uninterrupted = trace(adapter, [s for s in inputs if s["op"] not in ("save", "restart")], delay)
            require(len({row.pop("pid") for row in uninterrupted}) == 1, "unexpected restart")
            require(route[:split-1] + route[split+1:] == uninterrupted, "changed restart suffix")
        print(f"{delay} ms: 43 canonical hashes and event batches matched across four workers")
    print("Classic and Enhanced final SHA-256", *(hashes[-1] for hashes, _ in expected))


def check_slots(adapter, steps, root):
    sys.path.insert(0, str(adapter.parent))
    module = runpy.run_path(str(adapter))
    classic, enhanced = module["Campaign"](root), module["Campaign"](root)
    try:
        # Deliberately share a storage root. Separate per-start directories alone
        # would mask a collision between the two profiles' slot 1 files.
        for game, route in ((classic, steps[:22]), (enhanced, steps[22:])):
            for item in route[:-4]:
                game.step(item["op"], item["args"])
        for game, other, profile in ((classic, enhanced, 1), (enhanced, classic, 2)):
            slots = game.slots()
            saved, foreign = slots.read("1"), other.slots().read("1")
            require(saved == game.canonical() and struct.unpack_from("<I", saved, 8)[0] == profile,
                    "wrong profile or overwritten checkpoint")
            require(saved[:8] + saved[20:] == foreign[:8] + foreign[20:],
                    "checkpoint differs beyond profile and tick")
            game.step("open_gate", {})
            before = game.canonical()
            data = (c.c_uint8 * len(foreign)).from_buffer_copy(foreign)
            require(game.core.crystal_restore_checkpoint(game.handle, data, len(data)) == 13,
                    "core accepted another profile")
            require(before == game.canonical() and not game.drain(), "native rejection mutated state")
            slots.write("1", foreign)
            require(game.restore() == 13, "foreign slot accepted or hidden by backup")
            require(before == game.canonical() and not game.drain(), "rejected slot mutated state")
            slots.write("1", saved)
            require(game.restore() == 0 and game.canonical() == saved, "own slot restore failed")
        print("Independent slot 1 files and both cross-profile rejections passed")

        # The profile rule must not redirect spells or change living-target hits.
        for game, route in ((classic, steps[:22]), (enhanced, steps[22:])):
            for item in route[:10]:
                game.step(item["op"], item["args"])
            before = game.canonical()
            for op, index in (("cast", 0), ("attack", 2)):
                row, events = game.step(op, {"target": index})
                require(row["code"] == "invalid_target" and not events and game.canonical() == before,
                        "invalid selection changed the battle")
            row, events = game.step("attack", {"target": 1})
            require(events == [(3, 6, 1, 4)] and row["state"]["draws"] == 1, "living target changed")
        # A redirect that does not end the fight must still consume one turn.
        for item in steps[22:32]:
            enhanced.step(item["op"], item["args"])
        row, events = enhanced.step("attack", {"target": 0})
        require(events == [(18, 6, 0, 1), (3, 6, 1, 4)] and row["state"]["hp"] == [0, 4]
                and row["state"]["turn"] == "Ira" and row["state"]["draws"] == 1,
                "nonlethal redirect spent the wrong number of turns or draws")
    finally:
        classic.close()
        enhanced.close()


def verify(checks, root):
    built = root / "native"
    adapter = built / "campaign-adapter"
    record(checks, "build profiles adapter", ["make", f"BUILD_DIR={built}", str(adapter)])
    source = (ROOT / "core/src/crystal_core.c").read_text()
    guard = "if (core->profile == CRYSTAL_ENHANCED_V1) {"
    hit = "emit_data(core, CRYSTAL_HIT, index, damage);"
    require(source.count(guard) == source.count(hit) == 1, "missing targeting fault site")
    mac = sys.platform == "darwin"
    for name, step, mismatch in (
        ("classic-redirect", 15, '"events":["retargeted","hit"'),
        ("enhanced-double-hit", 37, '"events":["retargeted","hit","hit"'),
    ):
        mutant = root / name
        shutil.copytree(built, mutant)
        if name == "classic-redirect":
            modified = source.replace(guard, "if (1) {")
        else:
            # Give the temporary producer and consumer room for the sixth event
            # so the oracle sees the duplicate, without overflowing either buffer.
            array = "events[CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK]"
            client = mutant / adapter.name
            require(source.count(array) == 1 and client.read_text().count("SemanticEvent * 5") == 1,
                    "cannot safely expand the temporary event buffers")
            modified = source.replace(hit, hit + " if (index != command->target) " + hit)
            modified = modified.replace(array, "events[CRYSTAL_MAX_SEMANTIC_EVENTS_PER_TICK + 1]")
            client.write_text(client.read_text().replace("SemanticEvent * 5", "SemanticEvent * 6"))
        broken = mutant / "fault.c"
        broken.write_text(modified)
        lib = mutant / ("libcrystal_core.dylib" if mac else "libcrystal_core.so")
        record(checks, "build " + name, [
            "cc", "-std=c99", "-fPIC", "-dynamiclib" if mac else "-shared",
            "-Icore/include", str(broken), "-o", str(lib)])
        record(checks, name, ORACLE + [str(mutant / adapter.name)], expected_exit=1,
               predicate=lambda r: r.stderr.startswith(f"{CASE} run 1: step {step} (attack):")
               and mismatch in r.stderr.split("received ", 1)[-1])
    offline = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] if mac else []
    record(checks, "intact paired endings", offline + ORACLE + [str(adapter)],
           predicate=lambda r: "PH3-C05 adapter passed (43 steps)" in r.stdout)
    record(checks, "paired replay and profile isolation",
           offline + [sys.executable, "-B", str(Path(__file__).resolve()), str(adapter)])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        path, steps = Path(sys.argv[1]), commands(CASE)
        check_routes(path, steps)
        with tempfile.TemporaryDirectory() as tmp:
            check_slots(path, steps, Path(tmp))
    else:
        report_case(CASE, 93, verify)
