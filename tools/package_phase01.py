"""Build the local Phase 01 tooling archive and its content manifest."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def add_file(archive, name, data, mode=0o644):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = mode
    archive.addfile(info, io.BytesIO(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("library", type=Path)
    args = parser.parse_args()

    if args.library.name not in {"libcrystal_core.dylib", "libcrystal_core.so"}:
        parser.error("expected the built Phase 01 core library")
    sources = {
        "bin/local_import.py": ROOT / "tools/local_import.py",
        "include/crystal_core.h": ROOT / "core/include/crystal_core.h",
        f"lib/{args.library.name}": args.library,
        "fixtures/cleared-revision-v1.fixture": ROOT / "tools/fixtures/phase-01/cleared-revision-v1.fixture",
    }
    pending = None
    try:
        with tempfile.NamedTemporaryFile(dir=args.archive.parent, delete=False) as stream:
            pending = Path(stream.name)
            files = {}
            with tarfile.open(fileobj=stream, mode="w") as archive:
                for name, source in sorted(sources.items()):
                    data = source.read_bytes()
                    add_file(archive, name, data, mode=0o755 if name.startswith("bin/") else 0o644)
                    files[name] = hashlib.sha256(data).hexdigest()
                manifest = json.dumps({"schema": 1, "files": files}, sort_keys=True)
                add_file(archive, "manifest.json", (manifest + "\n").encode("utf-8"))
        os.replace(pending, args.archive)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
    print(args.archive)


if __name__ == "__main__":
    main()
