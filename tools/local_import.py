#!/usr/bin/env python3
"""Import a known local source and load its published semantic manifest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

SYNTHETIC_SOURCE = b"crystal-test-pack-v1"
SYNTHETIC_REVISION = "synthetic:corridor-v1"
SCHEMA = 1
PACK = "corridor-v1"
IDS = ("arena", "corridor", "dummy")
MANIFEST_LIMIT = 4096


class ImportFailure(ValueError):
    """A known import or load rejection."""


def synthetic_catalog():
    # Exact local byte identity is the only key in the public test catalog.
    return {(len(SYNTHETIC_SOURCE), hashlib.sha256(SYNTHETIC_SOURCE).digest()): SYNTHETIC_REVISION}


def semantic_manifest(revision):
    if revision == SYNTHETIC_REVISION:
        return {"schema": SCHEMA, "pack": PACK, "ids": list(IDS), "source_revision": revision}
    raise ImportFailure("unsupported_revision")


class LocalPacks:
    def __init__(self, directory):
        self.directory = Path(directory)

    def import_source(self, source):
        source = Path(source)
        if not source.is_file():
            raise ImportFailure("invalid_source")
        catalog = synthetic_catalog()
        max_size = max(size for size, _ in catalog)
        with source.open("rb") as handle:
            data = handle.read(max_size + 1)
        revision = catalog.get((len(data), hashlib.sha256(data).digest()))
        if revision is None:
            raise ImportFailure("unsupported_revision")

        manifest = semantic_manifest(revision)
        self._publish(manifest)
        return self.load(manifest["pack"])

    def _publish(self, manifest):
        self.directory.mkdir(parents=True, exist_ok=True)
        destination = self.directory / f"{manifest['pack']}.json"
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.directory,
                                             prefix=".manifest-", delete=False) as stream:
                temp = Path(stream.name)
                json.dump(manifest, stream, sort_keys=True, separators=(",", ":"))
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, destination)
            directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)

    def load(self, pack):
        if pack != PACK:
            raise ImportFailure("unknown_pack")
        try:
            with (self.directory / f"{pack}.json").open("rb") as stream:
                data = stream.read(MANIFEST_LIMIT + 1)
        except FileNotFoundError as error:
            raise ImportFailure("unknown_pack") from error
        if len(data) > MANIFEST_LIMIT:
            raise ImportFailure("invalid_manifest")
        try:
            manifest = json.loads(data)
        except (UnicodeError, ValueError, RecursionError) as error:
            raise ImportFailure("invalid_manifest") from error
        if (not isinstance(manifest, dict) or type(manifest.get("schema")) is not int or
                manifest != semantic_manifest(SYNTHETIC_REVISION)):
            raise ImportFailure("invalid_manifest")
        return {key: manifest[key] for key in ("schema", "pack", "ids")}

    def published(self):
        try:
            self.load(PACK)
        except ImportFailure:
            return []
        return [PACK]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack-dir", type=Path, required=True)
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("import").add_argument("source", type=Path)
    commands.add_parser("load").add_argument("pack")
    args = parser.parse_args()

    store = LocalPacks(args.pack_dir)
    try:
        if args.operation == "import":
            result = store.import_source(args.source)
        else:
            result = store.load(args.pack)
    except (ImportFailure, OSError) as error:
        print(f"local import: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
