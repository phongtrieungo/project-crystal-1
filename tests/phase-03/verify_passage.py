"""PH3-C01 public client, oracle, offline checks and synthetic negative control."""

import hashlib
import json
from pathlib import Path
import platform
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase-01"))
from verification import ROOT, record

CASE = "PH3-C01"
ORACLE = [sys.executable, "specs/phase-03/check.py", "--case", CASE, "--"]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def check_sessions(adapter):
    sys.path.insert(0, str(adapter.parent))
    module = runpy.run_path(str(adapter))
    campaign = module["Campaign"]()
    start = {"pack": "windward@1", "seed": 7, "profile": "Classic@1"}
    try:
        initial = campaign.step("start", start)
        original = campaign.canonical()
        campaign.step("claim_skiff", {})
        campaign.step("sail", {})
        moved = campaign.canonical()
        require(moved != original, "movement missing from canonical state")
        for pack in ("unknown@1", "lantern-ford@1"):
            try:
                campaign.step("start", {**start, "pack": pack})
            except ValueError as error:
                require(str(error) == "unknown_pack", "incorrect pack diagnostic")
            else:
                raise RuntimeError("accepted another pack")
            require(campaign.canonical() == moved and not campaign.drain(), "failed load mutated session")
        require(campaign.step("start", start) == initial and campaign.canonical() == original,
                "new session retained previous progress")
    finally:
        campaign.close()
    print("unknown and foreign packs rejected, clean restart passed")


def check_replay(adapter):
    # Derive complete canonical bytes independently from the public layout.
    party = b"".join(struct.pack("<32s4I", *m) for m in (
        (b"Ira", 1, 12, 4, 0), (b"Neri", 2, 8, 2, 1),
        (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)))
    states = []
    for tick, place, skiff in ((0, 1, 0), (1, 1, 1), (2, 2, 1)):
        header = struct.pack("<10I", 8, 3, 1, 7, tick, place, 0, 4, 0, 0)
        states.append(hashlib.sha256(header + party + struct.pack("<4I", skiff, 1, 0, 0)).hexdigest())
    events = [[[19, 0, 1, 0]], [], [[20, 1, 0, 0]], [], [[21, 2, 2, 0], [19, 2, 2, 0]], []]
    spec = json.loads((ROOT / "specs/phase-03/cases.json").read_text())
    steps = [{"op": op, "args": args} for name in spec["cases"][CASE]
             for op, args, *_ in spec["segments"][name]]
    for delay in (0, 10):
        result = subprocess.run([str(adapter), "--trace", "--tick-delay-ms", str(delay)],
                                input=json.dumps({"version": 1, "steps": steps}), text=True,
                                capture_output=True, timeout=30, check=True)
        rows = json.loads(result.stdout)
        require([row["sha256"] for row in rows] == [h for h in states for _ in range(2)],
                f"canonical replay differs at {delay} ms")
        require([row["semantic"] for row in rows] == events, f"event replay differs at {delay} ms")
    print("0/10 ms canonical hashes and ordered semantic events passed", *states)


def verify(checks, root):
    built = root / "native"
    adapter = built / "campaign-adapter"
    record(checks, "build client and adapter", [
        "make", f"BUILD_DIR={built}", str(built / "passage-client"), str(adapter)])
    mutant = root / "early-sail"
    shutil.copytree(built, mutant)
    source = (ROOT / "core/src/crystal_core.c").read_text()
    guard = "if (!core->windward.skiff) return CRYSTAL_SKIFF_REQUIRED;"
    require(source.count(guard) == 1, "missing skiff guard")
    broken = mutant / "early.c"
    broken.write_text(source.replace(guard, "/* fault: admit early sail */"))
    mac = sys.platform == "darwin"
    lib = mutant / ("libcrystal_core.dylib" if mac else "libcrystal_core.so")
    record(checks, "build early-sail mutant", [
        "cc", "-std=c99", "-fPIC", "-dynamiclib" if mac else "-shared",
        "-Icore/include", str(broken), "-o", str(lib)])
    record(checks, "early sail rejected by oracle", ORACLE + [str(mutant / adapter.name)],
           expected_exit=1, predicate=lambda r: r.stderr.startswith(f"{CASE} run 1: step 2 (sail):")
           and '"code":"skiff_required"' in r.stderr and '"code":"ok"' in r.stderr)

    offline = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] if mac else []
    record(checks, "public C client", offline + [str(built / "passage-client")] + (["--offline"] if mac else []),
           predicate=lambda r: not mac or "native socket control denied" in r.stdout)
    record(checks, "intact passage", offline + ORACLE + [str(adapter)],
           predicate=lambda r: "PH3-C01 adapter passed (6 steps)" in r.stdout)
    record(checks, "session isolation and deterministic replay",
           offline + [sys.executable, str(Path(__file__).resolve()), str(adapter)])


def report_case(case, issue, verify_case, fixture="original Windward v1"):
    report = {"scenario": case, "issue": issue, "platform": platform.platform(),
              "python": sys.version.split()[0], "fixture": fixture,
              "native_network_denial": sys.platform == "darwin", "checks": [], "passed": False}
    try:
        checks = report["checks"]
        report["revision"] = record(checks, "revision", ["git", "rev-parse", "HEAD"])
        record(checks, "clean tracked files", ["git", "status", "--porcelain", "-uno"],
               predicate=lambda run: not run.stdout)
        report["compiler"] = record(checks, "compiler", ["cc", "--version"]).splitlines()[0]
        with tempfile.TemporaryDirectory() as tmp:
            verify_case(checks, Path(tmp))
        report["passed"] = True
    finally:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        check_sessions(Path(sys.argv[1]))
        check_replay(Path(sys.argv[1]))
    else:
        report_case(CASE, 89, verify)
