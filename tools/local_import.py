#!/usr/bin/env python3
"""Import a known local source and load its published semantic manifest."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

SYNTHETIC_SOURCE = b"crystal-test-pack-v1"
SYNTHETIC_REVISION = "synthetic:corridor-v1"
SCHEMA = 1
PACK = "corridor-v1"
IDS = ("arena", "corridor", "dummy")
LANTERN_SOURCE = b"lantern-ford-source@1"
LANTERN_REVISION = "synthetic:lantern-ford-v1"
LANTERN_PACK = "lantern-ford@1"
LANTERN_IDS = ("town", "warden", "spark", "ranger", "medic", "skiffhand", "lanternist", "tonic")
WINDWARD_SOURCE = b"windward-source@1"
WINDWARD_PACK = "windward@1"
WINDWARD_IDS = ("quay", "spire", "skiff", "rod", "warden", "spark", "ranger", "medic")
TIDEWAY_SOURCE = b"tideway-source@1"
TIDEWAY_PACK = "tideway@1"
TIDEWAY_IDS = (tuple(f"g{i:02}" for i in range(1, 16)) + tuple(f"t{i:02}" for i in range(1, 28))
               + ("skiff", "pass", "lens", "ember", "pearl", "seal", "blessing", "rod"))
SYNTHETIC_PACKS = {
    TIDEWAY_PACK: (TIDEWAY_SOURCE, "synthetic:tideway-v1", TIDEWAY_IDS),
    PACK: (SYNTHETIC_SOURCE, SYNTHETIC_REVISION, IDS),
    LANTERN_PACK: (LANTERN_SOURCE, LANTERN_REVISION, LANTERN_IDS),
    WINDWARD_PACK: (WINDWARD_SOURCE, "synthetic:windward-v1", WINDWARD_IDS),
}
MANIFEST_LIMIT = 4096
PRIVATE_SOURCE_LIMIT = 32 * 1024
PRIVATE_MANIFEST_LIMIT = 3 * PRIVATE_SOURCE_LIMIT
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]{0,63}")
ENTITY_KINDS = {"arena", "map", "actor"}


class ImportFailure(ValueError):
    """A known import or load rejection."""


def synthetic_catalog():
    # Exact local byte identity is the only key in the public test catalog.
    return {(len(source), hashlib.sha256(source).digest()): pack
            for pack, (source, _, _) in SYNTHETIC_PACKS.items()}


def semantic_manifest(pack):
    _, revision, ids = SYNTHETIC_PACKS[pack]
    return {"schema": SCHEMA, "pack": pack, "ids": list(ids), "source_revision": revision}


def read_bytes(path, limit, error):
    path = Path(path)
    if not path.is_file():
        raise ImportFailure(error)
    with path.open("rb") as stream:
        return stream.read(limit + 1)


def parse_document(data, keys, error):
    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ImportFailure(error)
        return fields

    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ImportFailure(error) from exc
    if (not isinstance(document, dict) or document.keys() != keys or
            type(document["schema"]) is not int or document["schema"] != SCHEMA):
        raise ImportFailure(error)
    return document


def canonical_document(document):
    return (json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def identifier(value):
    return isinstance(value, str) and IDENTIFIER.fullmatch(value) is not None


@dataclass(frozen=True)
class PrivateApproval:
    revision: str
    pack: str
    size: int
    sha256: str

    @classmethod
    def read(cls, path):
        data = read_bytes(path, MANIFEST_LIMIT, "invalid_approval")
        if len(data) > MANIFEST_LIMIT:
            raise ImportFailure("invalid_approval")
        doc = parse_document(data, {"schema", "revision", "pack", "size", "sha256"}, "invalid_approval")
        sha256, size, revision, pack = doc["sha256"], doc["size"], doc["revision"], doc["pack"]
        if (not isinstance(revision, str) or not revision.startswith("private:") or
                not identifier(revision.removeprefix("private:")) or
                not identifier(pack) or pack in SYNTHETIC_PACKS or type(size) is not int or
                not 0 < size <= PRIVATE_SOURCE_LIMIT or
                not isinstance(sha256, str) or not re.fullmatch("[0-9a-f]{64}", sha256)):
            raise ImportFailure("invalid_approval")
        return cls(revision, pack, size, sha256)

    def accepts(self, data):
        return len(data) == self.size and hashlib.sha256(data).hexdigest() == self.sha256

    def manifest(self, source, error):
        if source["pack"] != self.pack or not isinstance(source["entities"], list) or not source["entities"]:
            raise ImportFailure(error)
        ids = []
        for entity in source["entities"]:
            if (not isinstance(entity, dict) or entity.keys() != {"id", "kind"} or
                    not identifier(entity["id"]) or not isinstance(entity["kind"], str) or
                    entity["kind"] not in ENTITY_KINDS):
                raise ImportFailure(error)
            ids.append(entity["id"])
        if len(ids) != len(set(ids)):
            raise ImportFailure(error)
        return {**source, "ids": ids, "source_revision": self.revision, "source_sha256": self.sha256}


class LocalPacks:
    def __init__(self, directory, approval=None):
        self.directory = Path(directory)
        self.approval = approval

    def import_source(self, source):
        if self.approval is None:
            catalog = synthetic_catalog()
            data = read_bytes(source, max(size for size, _ in catalog), "invalid_source")
            pack = catalog.get((len(data), hashlib.sha256(data).digest()))
            if pack is None:
                raise ImportFailure("unsupported_revision")
            manifest = semantic_manifest(pack)
        else:
            data = read_bytes(source, self.approval.size, "invalid_source")
            if not self.approval.accepts(data):
                raise ImportFailure("unsupported_revision")
            document = parse_document(data, {"schema", "pack", "entities"}, "invalid_source")
            manifest = self.approval.manifest(document, "invalid_source")
            if data != canonical_document(document):
                raise ImportFailure("noncanonical_source")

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
        approved_packs = SYNTHETIC_PACKS if self.approval is None else (self.approval.pack,)
        if not isinstance(pack, str) or pack not in approved_packs:
            raise ImportFailure("unknown_pack")
        limit = MANIFEST_LIMIT if self.approval is None else PRIVATE_MANIFEST_LIMIT
        try:
            with (self.directory / f"{pack}.json").open("rb") as stream:
                data = stream.read(limit + 1)
        except FileNotFoundError as error:
            raise ImportFailure("unknown_pack") from error
        if len(data) > limit:
            raise ImportFailure("invalid_manifest")
        expected_fields = {"schema", "pack", "ids", "source_revision"}
        if self.approval is not None:
            expected_fields |= {"entities", "source_sha256"}
        manifest = parse_document(data, expected_fields, "invalid_manifest")
        if self.approval is None:
            expected = semantic_manifest(pack)
        else:
            source = {key: manifest[key] for key in ("schema", "pack", "entities")}
            expected = self.approval.manifest(source, "invalid_manifest")
            if not self.approval.accepts(canonical_document(source)):
                raise ImportFailure("invalid_manifest")
        if manifest != expected:
            raise ImportFailure("invalid_manifest")
        return {key: manifest[key] for key in ("schema", "pack", "ids")}

    def published(self):
        approved_packs = SYNTHETIC_PACKS if self.approval is None else (self.approval.pack,)
        published = []
        for pack in approved_packs:
            try:
                self.load(pack)
            except ImportFailure:
                continue
            published.append(pack)
        return published


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack-dir", type=Path, required=True)
    parser.add_argument("--approved-revision", type=Path, help="local private revision approval JSON")
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("import").add_argument("source", type=Path)
    commands.add_parser("load").add_argument("pack")
    args = parser.parse_args()

    try:
        approval = PrivateApproval.read(args.approved_revision) if args.approved_revision else None
        store = LocalPacks(args.pack_dir, approval)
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
