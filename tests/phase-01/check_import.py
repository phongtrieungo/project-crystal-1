"""Check the produced public archive and drive its importer without sockets."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

LIBRARY = "libcrystal_core.dylib" if sys.platform == "darwin" else "libcrystal_core.so"
FIXTURE_PATH = "fixtures/cleared-revision-v1.fixture"
CLI_PATH = "bin/local_import.py"
ALLOWLIST = {CLI_PATH, "include/crystal_core.h", f"lib/{LIBRARY}", FIXTURE_PATH, "manifest.json"}
EXPECTED_PACK = {"schema": 1, "pack": "corridor-v1", "ids": ["arena", "corridor", "dummy"]}

OFFLINE = """
import runpy
import socket
import sys

def deny_network(event, args):
    if event.startswith("socket."):
        raise RuntimeError("socket access denied")

sys.addaudithook(deny_network)
try:
    socket.socket()
except RuntimeError:
    pass
else:
    raise RuntimeError("offline test guard is inactive")

sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def archive_files(path):
    with tarfile.open(path, "r") as archive:
        entries = archive.getmembers()
        names = {entry.name for entry in entries}
        unexpected = sorted(names - ALLOWLIST)
        missing = sorted(ALLOWLIST - names)
        if unexpected or missing or len(names) != len(entries) or any(not e.isfile() for e in entries):
            raise ValueError(f"package allowlist mismatch: unexpected={unexpected}, missing={missing}")
        data = {}
        for entry in entries:
            with archive.extractfile(entry) as file:
                data[entry.name] = file.read()
    manifest = json.loads(data.pop("manifest.json"))
    if not isinstance(manifest, dict) or type(manifest.get("schema")) is not int:
        raise ValueError("public archive schema must be integer 1")
    expected = {name: hashlib.sha256(contents).hexdigest() for name, contents in data.items()}
    if manifest != {"schema": 1, "files": expected}:
        raise ValueError("public archive manifest does not match the bytes")
    if data[FIXTURE_PATH] != b"crystal-test-pack-v1":
        raise ValueError("archive fixture differs from the cleared synthetic source")
    return data


def verify_cli(data, directory):
    cli = directory / "local_import.py"
    cli.write_bytes(data[CLI_PATH])
    approved = directory / "approved.fixture"
    approved.write_bytes(data[FIXTURE_PATH])
    unknown = directory / "unknown.fixture"
    unknown.write_bytes(data[FIXTURE_PATH][:-1] + b"x")
    published = directory / "published"

    def run(operation, value):
        return subprocess.run(
            [sys.executable, "-c", OFFLINE, str(cli), "--pack-dir", str(published),
             operation, str(value)], capture_output=True, text=True, timeout=20,
        )

    def expect_unknown(before):
        result = run("import", unknown)
        if result.returncode != 1 or result.stderr.strip() != "local import: unsupported_revision":
            raise ValueError(f"unknown source did not fail with unsupported_revision: {result.stderr}")
        after = {path.name: path.read_bytes() for path in published.iterdir()} if published.exists() else {}
        if after != before:
            raise ValueError("unknown source changed the published pack set")

    expect_unknown({})
    imported = run("import", approved)
    if imported.returncode or json.loads(imported.stdout) != EXPECTED_PACK:
        raise ValueError(f"approved source did not import: {imported.stderr}")
    snapshot = {path.name: path.read_bytes() for path in published.iterdir()}
    if set(snapshot) != {"corridor-v1.json"}:
        raise ValueError("import did not publish exactly one pack")
    expect_unknown(snapshot)
    approved.unlink()
    loaded = run("load", "corridor-v1")
    if loaded.returncode or json.loads(loaded.stdout) != EXPECTED_PACK:
        raise ValueError(f"offline load failed: {loaded.stderr}")
    (published / "corridor-v1.json").write_bytes(b'{"schema":1}')
    corrupt = run("load", "corridor-v1")
    if corrupt.returncode != 1 or corrupt.stderr.strip() != "local import: invalid_manifest":
        raise ValueError("loader accepted an invalid persisted manifest")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        data = archive_files(args.archive)
        with tempfile.TemporaryDirectory(prefix="crystal-test-import-") as temp:
            verify_cli(data, Path(temp))
    except (OSError, ValueError, tarfile.TarError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    print("IMPORT-01 package: manifest and cleared allowlist match all archive bytes")
    print("IMPORT-01 packaged CLI: unknown revision left slots unchanged; cleared manifest loaded offline")
    print("IMPORT-01 packaged CLI: invalid persisted manifest was rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
