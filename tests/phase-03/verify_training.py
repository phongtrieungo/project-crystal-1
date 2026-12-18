"""PH3-C02 full replay, rejection invariants and charge fault control for #90."""

import ctypes as c
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys

from verify_passage import ROOT, record, report_case, require

CASE = "PH3-C02"
ORACLE = [sys.executable, "specs/phase-03/check.py", "--case", CASE, "--"]


def training_trace(profile=1):
    # Encode the expected public layout independently, including inactive members.
    expected = []
    for tick in (0, 0, 1, 1, 2, 2, 2, 3, 4, 5, 6, 7, 7):
        battle = tick >= 5
        header = struct.pack("<10I", 9 if battle else 8, 3, profile, 7, tick,
                             2 if tick >= 2 else 1, int(tick >= 6), 4, 0, 0)
        party = b"".join(struct.pack("<32s4I", *m) for m in (
            (b"Ira", 1, 12, 4, 0),
            (b"Neri", 7 if tick >= 3 else 2, 8, 2 + (tick >= 3) + (tick >= 4), int(tick < 6)),
            (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)))
        tail = struct.pack("<4I", int(tick >= 1), int(tick < 4), 0, 0)
        if battle:
            tail += struct.pack("<6I", int(tick != 6), 2, 0, 0, 1, 8 if tick == 5 else 4)
        expected.append(hashlib.sha256(header + party + tail).hexdigest())
    events = [[[19, 0, 1, 0]], [], [[20, 1, 0, 0]], [], [[21, 2, 2, 0], [19, 2, 2, 0]],
              [], [], [[22, 3, 1, 7]], [[9, 4, 1, 4]], [[2, 5, 1, 2]],
              [[23, 6, 1, 0], [3, 6, 1, 4]], [[24, 7, 0, 0]], []]
    return expected, events


def check_replay(adapter, case=CASE, trace=None):
    expected, events = trace if trace is not None else training_trace()
    spec = json.loads((ROOT / "specs/phase-03/cases.json").read_text())
    steps = [{"op": op, "args": args} for name in spec["cases"][case]
             for op, args, *_ in spec["segments"][name]]
    for delay in (0, 10):
        result = subprocess.run([str(adapter), "--trace", "--tick-delay-ms", str(delay)],
                                input=json.dumps({"version": 1, "steps": steps}), text=True,
                                capture_output=True, timeout=30, check=True)
        rows = json.loads(result.stdout)
        require(len(rows) == len(expected), "wrong trace length")
        for i, row in enumerate(rows):
            require(row["sha256"] == expected[i] and row["semantic"] == events[i],
                    f"step {i + 1} state or events differ at {delay} ms")
    print(f"{len(expected)} full state hashes and events match at 0/10 ms", *expected)


def check_guards(adapter):
    sys.path.insert(0, str(adapter.parent))
    module = runpy.run_path(str(adapter))
    session = module["Campaign"]()

    def act(op, args=None, code="ok"):
        before = session.canonical() if code != "ok" else None
        row, events = session.step(op, args or {})
        require(row["code"] == code, f"{op} returned {row['code']}")
        if before is not None:
            require(not events and session.canonical() == before, f"{op} mutated state")
        return row["state"]

    try:
        for equip in (False, True):
            act("start", {"pack": "windward@1", "seed": 7, "profile": "Classic@1"})
            act("promote", {"member": "Neri"}, "unreachable")
            act("claim_skiff")
            act("sail")
            rod = {"member": "Neri", "item": "rod"}
            act("equip", rod, "class_required")
            act("promote", {"member": "Neri"})
            if equip:
                act("equip", rod)
                act("equip", rod, "item_unavailable")
            act("challenge")
            act("challenge", code="invalid_command")
            act("cast", {"target": 0}, "invalid_target")
            act("cast", {"target": 2}, "invalid_target")
            # An older replay buffer must never silently lose active battle state.
            buf = (c.c_uint8 * module["STATE_SIZE"])()
            require(session.core.crystal_write_canonical_state(session.handle, buf, len(buf)) == 11,
                    "battle accepted V8")
            state = act("cast", {"target": 1})
            require(state["hp"] == [0, 4 if equip else 5], "incorrect rod bonus")
            act("cast", {"target": 1}, "invalid_command")
            act("wait")
            act("cast", {"target": 1}, "no_charges")
            require(act("wait")["turn"] == "Ira", "rejection consumed Neri's turn")
    finally:
        session.close()
    print("equipment, damage, turn, invalid targets, schema and charge guards passed")


def verify(checks, root):
    built = root / "native"
    adapter = built / "campaign-adapter"
    record(checks, "build training adapter", ["make", f"BUILD_DIR={built}", str(adapter)])
    mutant = root / "free-cast"
    shutil.copytree(built, mutant)
    source = (ROOT / "core/src/crystal_core.c").read_text()
    debit = "--neri->charges;"
    require(source.count(debit) == 1, "missing charge debit")
    broken = mutant / "free.c"
    broken.write_text(source.replace(debit, "/* fault: free cast */"))
    mac = sys.platform == "darwin"
    lib = mutant / ("libcrystal_core.dylib" if mac else "libcrystal_core.so")
    record(checks, "build free cast mutant", [
        "cc", "-std=c99", "-fPIC", "-dynamiclib" if mac else "-shared",
        "-Icore/include", str(broken), "-o", str(lib)])
    record(checks, "free cast rejected", ORACLE + [str(mutant / adapter.name)], expected_exit=1,
           predicate=lambda r: r.stderr.startswith(f"{CASE} run 1: step 11 (cast):")
           and '"charges":0' in r.stderr and '"charges":1' in r.stderr)
    offline = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] if mac else []
    record(checks, "intact training", offline + ORACLE + [str(adapter)],
           predicate=lambda r: "PH3-C02 adapter passed (13 steps)" in r.stdout)
    record(checks, "training guards and replay",
           offline + [sys.executable, "-B", str(Path(__file__).resolve()), str(adapter)])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        check_guards(Path(sys.argv[1]))
        check_replay(Path(sys.argv[1]))
    else:
        report_case(CASE, 90, verify)
