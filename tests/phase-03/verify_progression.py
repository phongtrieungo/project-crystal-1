"""PH3-R03 connected campaign replay and persistence checks for #96."""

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

sys.path.insert(0, str(ROOT / "specs/phase-03"))
import check


def canonical_hash(state, tick):
    """Encode the oracle's independent V10 field or V11 battle expectation."""
    battle = state["hp"] is not None
    profile = {"Classic@1": 1, "Enhanced@1": 2}[state["profile"]]
    payload = struct.pack("<10I", 11 if battle else 10, 4, profile, 7, tick,
                          int(state["place"][1:]), state["draws"], 4, state["coins"], 0)
    promoted = state["class"] == "conductor"
    neri = (b"Neri", 7 if promoted else 2, 8, 2 + promoted + (state["rod"] == "Neri"), state["charges"])
    for member in ((b"Ira", 1, 12, 4, 0), neri, (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)):
        payload += struct.pack("<32s4I", *member)
    flags = sum(1 << i for i, name in enumerate(
        ("pass", "skiff", "lens", "ember", "pearl", "seal", "blessing")) if state[name])
    payload += struct.pack("<7I", state["skiff"], state["rod"] == "bag", state["seal"],
                           state["ended"], *state["xy"], flags)
    if battle:
        payload += struct.pack("<6I", int(state["turn"] == "Neri"), 2, 0, state["hp"][0], 1, state["hp"][1])
    return hashlib.sha256(payload).hexdigest()


def replay(adapter, spec, case):
    request, expected = check.expand(spec, case)
    steps = request["steps"]
    require(sum(s["op"] == "start" for s in steps) == 1 and "fixture" not in steps[0]["args"],
            case + " must start once at the opening")
    storage = ("save", "restart")
    direct = trace(adapter, [s for s in steps if s["op"] not in storage], 10)
    restored = trace(adapter, steps, 0)
    require(len({r.pop("pid") for r in direct}) == 1, case + " direct worker replaced")
    require(len(restored) == len(steps), case + " incomplete trace")
    tick = index = restarts = 0
    previous_pid = None
    for i, (step, row, want) in enumerate(zip(steps, restored, expected), 1):
        op = step["op"]
        where = f"{case} step {i} ({op})"
        pid = row.pop("pid")
        if previous_pid is not None:
            require((pid != previous_pid) == (op == "restart"), where + " worker lifetime")
        previous_pid = pid
        restarts += op == "restart"
        if op not in storage:
            require(row == direct[index], where + " changed after restore or pacing")
            index += 1
            if op != "start" and want["code"] == "ok":
                tick += 1
        require(row["sha256"] == canonical_hash(want["state"], tick), where + " wrong canonical state")
        require(all(e[1] == tick for e in row["semantic"]), where + " event tick")
        if want["code"] != "ok" or op in storage:
            require(not row["semantic"] and row["sha256"] == restored[i-2]["sha256"],
                    where + " rejection or storage mutated session")
    require(index == len(direct), case + " extra direct rows")
    require(sum("ending" in r["events"] for r in restored) == 1, case + " ending count")
    print(case, len(steps), "steps,", restarts, "restarts, final SHA-256", restored[-1]["sha256"])
    return restored


def extra_checks(adapter, spec, root):
    sys.path.insert(0, str(adapter.parent))
    module = runpy.run_path(str(adapter))
    game = module["Campaign"](root, pack="tideway@1")

    def reject(op, args, code):
        before = game.canonical()
        row, events = game.step(op, args)
        require(row["code"] == code and not events and before == game.canonical(), op + " altered state")

    def reload_field():
        before = game.canonical()
        require(game.save() and game.restore() == 0 and before == game.canonical() and not game.drain(),
                "field restore changed progress")

    try:
        for case in ("PH3-A03", "PH3-A04"):
            request, expected = check.expand(spec, case)
            for step, want in zip(request["steps"], expected):
                op, args = step["op"], step["args"]
                if op in ("save", "restart"):
                    continue
                row, _ = game.step(op, args)
                require(row == want, f"{case} {op} changed after extra checks")
                if op == "start":
                    reject("light", {}, "unreachable")
                    reject("open_gate", {}, "invalid_command")
                if want["code"] != "ok":
                    continue
                if op in ("take_pass", "focus", "stoke", "thaw", "pray"):
                    reload_field()
                    reject(op, args, "cleared")
                if op in ("promote", "equip"):
                    reload_field()
                    reject(op, args, "class_required" if op == "promote" else "item_unavailable")
                if op == "challenge":
                    reject("sail", {"exit": "T26"}, "invalid_command")
                    reject("light", {}, "invalid_command")
                    payload = game.canonical()
                    data = (c.c_uint8 * len(payload)).from_buffer_copy(payload)
                    require(game.core.crystal_restore_checkpoint(game.handle, data, len(data)) == 11
                            and game.canonical() == payload, "V11 accepted as checkpoint")
                if op == "light":
                    reload_field()
                    reject("light", {}, "finished")
    finally:
        game.close()
    print("Both profiles rejected premature completion, repeat rewards and battle travel. V10 reloads passed.")


def verify(checks, root):
    built = root / "native"
    adapter = built / "campaign-adapter"
    record(checks, "build", ["make", f"BUILD_DIR={built}", str(adapter)])
    mac = sys.platform == "darwin"
    offline = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] if mac else []
    oracle = offline + [sys.executable, "specs/phase-03/check.py"]
    mutant = root / "repeat"
    shutil.copytree(built, mutant)
    source = (ROOT / "core/src/crystal_core.c").read_text()
    guard = "if (core->region.flags & action->flag) return CRYSTAL_CLEARED;"
    require(source.count(guard) == 1, "missing repeat guard")
    broken = mutant / "repeat.c"
    broken.write_text(source.replace(guard, "/* fault: allow duplicate shrine payout */"))
    library = mutant / ("libcrystal_core.dylib" if mac else "libcrystal_core.so")
    record(checks, "inject duplicate payout", ["cc", "-std=c99", "-fPIC", "-dynamiclib" if mac else "-shared",
                                               "-Icore/include", str(broken), "-o", str(library)])
    record(checks, "detect duplicate payout", oracle + ["--case", "PH3-G13", "--", str(mutant / adapter.name)],
           expected_exit=1, predicate=lambda run: run.stderr.startswith("PH3-G13 run 1: step 133 (pray):")
           and '"coins":9' in run.stderr and '"code":"cleared"' in run.stderr)
    for group, count in (("G", 15), ("A", 4), ("T", 27), ("C", 5)):
        names = [f"PH3-{group}{i:02}" for i in range(1, count + 1)]
        args = [arg for name in names for arg in ("--case", name)]
        record(checks, "oracle " + group, oracle + args + ["--", str(adapter)],
               predicate=lambda run: run.stdout.count("adapter passed") == len(names))
    record(checks, "paired replay", offline + [sys.executable, "-B", str(Path(__file__).resolve()), str(adapter)])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        adapter = Path(sys.argv[1])
        spec = check.regions.load(json.loads((ROOT / "specs/phase-03/cases.json").read_text()))
        for classic, enhanced in (("PH3-A01", "PH3-A02"), ("PH3-A03", "PH3-A04")):
            left, right = replay(adapter, spec, classic), replay(adapter, spec, enhanced)
            first = next(i for i, (a, b) in enumerate(zip(left, right)) if a["semantic"] != b["semantic"])
            require(first == 119 and left[first]["events"] == ["miss"]
                    and right[first]["events"][:2] == ["retargeted", "hit"], "ADR-008 divergence")
            require(len(left) == len(right) + 1 and
                    dict(left[-1]["state"], profile="Enhanced@1") == right[-1]["state"], "paired endings")
        with tempfile.TemporaryDirectory() as directory:
            extra_checks(adapter, spec, Path(directory))
    else:
        report_case("PH3-R03", 96, verify, fixture="original Tideway and Windward v1")
