"""Drive the native Phase 01 core from the published synthetic pack, offline."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from check_import import CLI_PATH, EXPECTED_PACK, FIXTURE_PATH, archive_files
from check_replay import CASES, compare, expected_trace
from verification import OFFLINE


def verify(adapter, archive, root):
    package = archive_files(archive)
    cli = root / "local_import.py"
    cli.write_bytes(package[CLI_PATH])
    source = root / "original.fixture"
    source.write_bytes(package[FIXTURE_PATH])
    slots = root / "slots"
    packs = slots / "packs"

    imported = subprocess.run(
        [sys.executable, str(cli), "--pack-dir", str(packs), "import", str(source)],
        capture_output=True, text=True, timeout=20,
    )
    if imported.returncode or json.loads(imported.stdout) != EXPECTED_PACK:
        raise ValueError(f"packaged import failed: {imported.stderr.strip()}")
    source.unlink()

    trace = json.loads(CASES.read_text())["cases"]["TRACE-01"]
    request = {"version": 1, "steps": [{"op": row["op"], "args": row["args"]} for row in trace]}
    request["steps"][0]["args"] = {"pack": EXPECTED_PACK["pack"], "profile": "classic@1", "seed": 0}
    create_only = {"version": 1, "steps": request["steps"][:1]}
    argv = [sys.executable, "-c", OFFLINE, str(adapter.resolve()), "--slot-dir", str(slots), "--trace"]

    def play(inputs):
        return subprocess.run(argv, input=json.dumps(inputs), capture_output=True, text=True, timeout=30)

    manifest_path = packs / f"{EXPECTED_PACK['pack']}.json"
    valid = manifest_path.read_bytes()
    tampered = json.loads(valid)
    tampered["ids"][-1] = "changed"
    manifest_path.write_text(json.dumps(tampered))
    rejected = play(create_only)
    if (rejected.returncode != 1 or rejected.stdout or
            rejected.stderr.strip() != "headless adapter: invalid_manifest"):
        raise ValueError(f"expected tampered imported pack rejection, got exit {rejected.returncode}: "
                         f"{rejected.stderr.strip()}")
    manifest_path.write_bytes(valid)

    played = play(request)
    if played.returncode:
        raise ValueError(f"offline pack-to-core run failed: {played.stderr.strip()}")
    compare(expected_trace(trace), json.loads(played.stdout), case="IMPORT-01/TRACE-01")
    print("Pack-to-core: tampered manifest rejected before native creation")
    print("Pack-to-core: imported manifest drove TRACE-01 at ticks 0–4 with sockets denied")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adapter", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        with tempfile.TemporaryDirectory(prefix="crystal-pack-core-") as directory:
            verify(args.adapter, args.archive, Path(directory))
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
