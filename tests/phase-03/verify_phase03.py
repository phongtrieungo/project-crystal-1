"""PH3-V02. Verify one clean Apple Silicon campaign candidate and emit local JSON."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from verify_desktop import OFFLINE, ROOT, check, require

PYTHON = [sys.executable, "-B"]


def reconcile(lines):
    windward = json.loads((ROOT / "specs/phase-03/cases.json").read_text())
    regional = check.regions.load(windward)
    remaining = {}
    for spec in (windward, regional):
        for case in spec["cases"]:
            _, expected = check.expand(spec, case)
            remaining[case] = f"{case} adapter passed ({len(expected)} steps)"
    for line in lines:
        case = line.partition(" ")[0]
        require(remaining.pop(case, None) == line, f"unexpected or duplicate result {line}")
    if remaining:
        raise RuntimeError(f"missing result {next(iter(remaining))}")


def candidate():
    subprocess.run(["git", "diff", "--quiet", "HEAD"], cwd=ROOT, check=True)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def verify(args, report, output):
    def run(name, command, expected=0, stdin=None):
        print(name, file=sys.stderr, flush=True)
        result = subprocess.run(command, cwd=ROOT, input=stdin, capture_output=True, text=True, timeout=1200)
        report["checks"].append(dict(name=name, command=list(map(str, command)), exit=result.returncode,
                                     stdout=result.stdout, stderr=result.stderr))
        require(result.returncode == expected, f"{name} exited {result.returncode}: {result.stderr[-500:]}")
        return result.stdout.splitlines()

    revision = report["revision"] = candidate()
    adapter = output / "native/campaign-adapter"
    run("build", ["make", f"BUILD_DIR={adapter.parent}", adapter])
    run("inventory", PYTHON + ["specs/phase-03/regions.py"])
    oracle = OFFLINE + PYTHON + ["specs/phase-03/check.py"]
    run("lost seal and recovery", PYTHON + ["tests/phase-03/verify_beacon.py"])
    run("Windward", oracle + ["--", adapter])
    results = run("all", oracle + ["--suite", "all", "--", adapter])
    incomplete = [line for line in results if not line.startswith("PH3-G13 ")]
    run("missing region", PYTHON + [Path(__file__).resolve(), "--check-results"], 1, "\n".join(incomplete))
    require(report["checks"][-1]["stderr"].strip() == "missing result PH3-G13", "wrong missing ID")
    reconcile(results)
    report["inventory"] = results
    for name in ("travel", "progression"):
        run(name, OFFLINE + PYTHON + [f"tests/phase-03/verify_{name}.py", adapter])
    comparison = run("comparison", PYTHON + ["tests/phase-03/verify_comparison.py"])
    report["comparison"] = json.loads(comparison[-1])
    for phase, extra in (("01", []), ("02", ["--godot", args.godot])):
        lines = run("Phase " + phase, PYTHON + [f"tests/phase-{phase}/verify_phase{phase}.py", *extra])
        proof = json.loads("\n".join(lines))
        require(proof["passed"] and proof["revision"] == revision, "invalid Phase " + phase + " evidence")

    run("export", PYTHON + ["tools/build_tideway.py", "--godot", args.godot,
                             "--template", args.template, "--output", output])
    evidence = output / "journeys.json"
    desktop = run("desktop", PYTHON + ["tests/phase-03/verify_desktop.py", "--adapter", adapter,
                  "--app", output / "Tideway.app/Contents/MacOS/Tideway", "--captures", output / "captures",
                  "--evidence", evidence])
    report["journeys"] = json.loads(evidence.read_text())
    require(desktop[0].split()[0] == revision and candidate() == revision, "candidate changed")
    for case in (line.split()[0] for line in results if line.startswith("PH3-A")):
        rows = report["journeys"][case]
        for mode in ("standard", "reduced"):
            label = f"{case}-{mode}"
            require(f"{label} rendered trace passed" in desktop and
                    f"{label} {len(rows)} rows, {sum(r['op'] == 'restart' for r in rows)} process replacements passed"
                    in desktop, f"incomplete desktop evidence for {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-results", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--godot", type=Path)
    parser.add_argument("--template", type=Path)
    args = parser.parse_args()
    if args.check_results:
        try:
            reconcile(sys.stdin.read().splitlines())
        except RuntimeError as error:
            sys.exit(str(error))
        return
    if not args.godot or not args.template:
        parser.error("provide --godot and --template")
    (ROOT / "build").mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="phase03-", dir=ROOT / "build"))
    report = dict(platform=platform.platform(), python=platform.python_version(), output=str(output),
                  checks=[], passed=False)
    try:
        verify(args, report, output)
        report["passed"] = True
    finally:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
