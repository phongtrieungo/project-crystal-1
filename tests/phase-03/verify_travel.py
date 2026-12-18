"""PH3-R02 whole-state travel, storage and negative controls for #95."""

import ctypes as c
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import struct
import sys
import tempfile

from verify_beacon import trace
from verify_passage import ROOT, record, report_case, require

ORACLE = [sys.executable, "specs/phase-03/check.py"]
START = {"pack": "tideway@1", "profile": "Classic@1", "seed": 7}


def expected_hash(state, tick):
    """Independent V10 encoding of a projected Classic departure or arrival."""
    flags = sum(1 << i for i, name in enumerate(
        ("pass", "skiff", "lens", "ember", "pearl", "seal", "blessing")) if state[name])
    header = struct.pack("<10I", 10, 4, 1, 7, tick, int(state["place"][1:]), state["draws"],
                         4, state["coins"], 0)
    neri = (b"Neri", 7, 8, 4, 0) if state["seal"] else (b"Neri", 2, 8, 2, 1)
    party = b"".join(struct.pack("<32s4I", *member) for member in (
        (b"Ira", 1, 12, 4, 0), neri, (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)))
    tail = struct.pack("<7I", state["skiff"], state["rod"] == "bag", state["seal"],
                       0, *state["xy"], flags)
    return hashlib.sha256(header + party + tail).hexdigest()


def replay(adapter):
    data = json.loads((ROOT / "specs/phase-03/regions.json").read_text())
    for key, (src, dst, mode, gate, _) in data["exits"].items():
        for blocked in (False, True) if key in data["denials"] else (False,):
            fixture = ("!" if blocked else "") + key
            start = {"op": "start", "args": dict(START, fixture=fixture)}
            travel = {"op": mode, "args": {"exit": key}}
            # Continue along an outgoing exit (or reject movement at the terminal).
            onward = next((k for k, edge in data["exits"].items()
                           if edge[0] == (src if blocked else dst)), key)
            follow = {"op": data["exits"][onward][2], "args": {"exit": onward}}
            restored = trace(adapter, [start, travel, {"op": "save", "args": {"slot": 1}},
                                       {"op": "restart", "args": {"slot": 1}}, follow], 0)
            direct = trace(adapter, [start, travel, follow], 10)
            pids = [row.pop("pid") for row in restored]
            require(pids[0] == pids[1] == pids[2] != pids[3] == pids[4], fixture + " worker")
            require(len({row.pop("pid") for row in direct}) == 1, fixture + " direct worker")
            require(restored[:2] + restored[4:] == direct, fixture + " divergent suffix")
            for row in restored[2:4]:
                require(row["sha256"] == direct[1]["sha256"] and not row["semantic"],
                        fixture + " changed at boundary")
            require(direct[0]["sha256"] == expected_hash(direct[0]["state"], 0)
                    and direct[1]["sha256"] == expected_hash(direct[1]["state"], int(not blocked)),
                    fixture + " canonical payload")
            if blocked:
                require(direct[0]["sha256"] == direct[1]["sha256"] and not direct[1]["semantic"],
                        fixture + " rejection changed state or events")
            else:
                region = int(dst[1:])
                require(direct[1]["semantic"] == [[21 if mode == "sail" else 27, 1, int(key[1:]), region],
                                                  [19, 1, region, 0]], fixture + " event payload")
    print("27 passages and 6 denials matched across 0/10 ms pacing, replacement and continuation")


def storage(adapter, root):
    sys.path.insert(0, str(adapter.parent))
    module = runpy.run_path(str(adapter))
    game = module["Campaign"](root, pack=START["pack"])
    try:
        game.step("start", START)
        require(game.state()["place"] == "G01", "opening")
        initial = game.canonical()
        for i in range(2, 28):
            require(game.core.crystal_dispatch_travel(game.handle, 12, i) == 17
                    and game.canonical() == initial and not game.drain(), f"foreign exit T{i:02}")
        game.step("start", dict(START, fixture="!T07"))
        for op, args, expected in (("walk", {"exit": "T07"}, "invalid_command"),
                                   ("sail", {"exit": "T09"}, "unreachable"),
                                   ("sail", {"exit": "T07"}, "skiff_required")):
            before = game.canonical()
            row, events = game.step(op, args)
            require(row["code"] == expected and not events and game.canonical() == before, op)
        require(game.step("claim_skiff", {})[1] == [(20, 1, 0, 0)], "skiff event")
        harbor = game.canonical()
        require(game.step("claim_skiff", {})[0]["code"] == "already_owned"
                and game.canonical() == harbor, "duplicate skiff")
        require(game.save(), "harbor save")
        game.step("sail", {"exit": "T07"})
        sea = game.canonical()
        require(sea != harbor and not game.save(before_replace=True), "interrupted write")
        require(game.slots().read("1") == harbor and game.save(), "primary lost")
        require(game.restore() == 0 and game.canonical() == sea, "skiff lost on restore")
        for offset, value, expected in ((0, 99, 11), (4, 3, 12), (8, 2, 13), (20, 16, 10),
                                        (232, 0, 10), (248, 99, 10), (256, 1, 10)):
            data = bytearray(sea)
            struct.pack_into("<I", data, offset, value)
            buf = (c.c_uint8 * len(data)).from_buffer_copy(data)
            result = game.core.crystal_restore_checkpoint(game.handle, buf, len(data))
            require(result == expected and game.canonical() == sea and not game.drain(),
                    f"invalid restore at {offset}")
        primary = game.slots().directory / "1.checkpoint"
        primary.write_bytes(primary.read_bytes()[:-1])
        require(game.restore() == 0 and game.canonical() == harbor, "previous slot recovery")
        game.step("sail", {"exit": "T07"})
        require(game.canonical() == sea, "recovered sailing")
        game.step("start", dict(START, fixture="T09", profile="Enhanced@1"))
        require(game.save() and game.restore() == 0 and game.state()["profile"] == "Enhanced@1",
                "Enhanced slot")
        game.step("start", START)
        require(game.restore() == 0 and game.canonical() == harbor, "Classic slot isolation")
        game.step("sail", {"exit": "T07"})
        (root / "packs" / "tideway@1.json").write_text("{}")
        require(game.restore() == 12 and game.canonical() == sea, "invalid manifest")
    finally:
        game.close()
    print("Skiff claim, invalid exits, incompatible payloads, interrupted write and backup passed")


def verify(checks, root):
    built = root / "native"
    adapter = built / "campaign-adapter"
    record(checks, "build", ["make", f"BUILD_DIR={built}", str(adapter)])
    mac = sys.platform == "darwin"
    offline = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] if mac else []
    source = (ROOT / "core/src/crystal_core.c").read_text()
    for case, old, new, diagnostic in (
        ("PH3-T13", "if (edge->gate &&", "if (edge->gate != CRYSTAL_LENS && edge->gate &&",
         "step 2 (walk):"),
        ("PH3-T09", "    *core = next;", "    next.windward.skiff = 0;\n    *core = next;", "step 4 (restart):"),
    ):
        mutant = root / case
        shutil.copytree(built, mutant)
        start = source.index("static CrystalResult restore_region(") if case == "PH3-T09" else 0
        offset = source.index(old, start)
        broken = mutant / "broken.c"
        mutated = source[:offset] + new + source[offset + len(old):]
        if case == "PH3-T13":
            # The checker receives a whole run. Permit the same impossible kiln
            # entry on restore so the later save cannot mask the first bad move.
            guard = "place == 8 || (flags & CRYSTAL_EMBER)"
            require(mutated.count(guard) == 1, "kiln restore guard missing")
            mutated = mutated.replace(guard, "flags & CRYSTAL_EMBER")
        broken.write_text(mutated)
        library = mutant / ("libcrystal_core.dylib" if mac else "libcrystal_core.so")
        record(checks, "inject " + case, ["cc", "-std=c99", "-fPIC", "-dynamiclib" if mac else "-shared",
                                         "-Icore/include", str(broken), "-o", str(library)])
        record(checks, "detect " + case, offline + ORACLE + ["--case", case, "--", str(mutant / adapter.name)],
               expected_exit=1, predicate=lambda run: run.stderr.startswith(f"{case} run 1: {diagnostic}"))
    record(checks, "travel", offline + ORACLE + ["--suite", "travel", "--", str(adapter)],
           predicate=lambda run: run.stdout.count("adapter passed") == 27)
    record(checks, "Windward", offline + ORACLE + ["--case", "PH3-C01", "--case", "PH3-C04",
                                                   "--", str(adapter)])
    record(checks, "replay and storage", offline + [sys.executable, "-B", str(Path(__file__).resolve()),
                                                   str(adapter)])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        replay(Path(sys.argv[1]))
        with tempfile.TemporaryDirectory() as directory:
            storage(Path(sys.argv[1]), Path(directory))
    else:
        report_case("PH3-T01–T27", 95, verify, fixture="original Tideway and Windward v1")
