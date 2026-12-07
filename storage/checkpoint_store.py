"""Local POSIX slot storage for fixed-size canonical checkpoint payloads."""
from contextlib import contextmanager
import fcntl
import hashlib
import os
from pathlib import Path
import re
import tempfile

MAGIC = b"CRYSTAL1"
DIGEST_SIZE = hashlib.sha256().digest_size
PAYLOAD_SIZE = 32


class InvalidCheckpoint(ValueError):
    """A file is missing or does not contain an intact checkpoint envelope."""


class CheckpointStore:
    def __init__(self, directory, *, payload_size=PAYLOAD_SIZE, legacy_payload_sizes=()):
        sizes = (payload_size, *legacy_payload_sizes)
        if any(type(size) is not int or size <= 0 for size in sizes):
            raise ValueError("invalid checkpoint payload size")
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.payload_size = payload_size
        self.envelope_sizes = {len(MAGIC) + DIGEST_SIZE + size for size in sizes}

    def _slot(self, slot):
        if not isinstance(slot, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", slot):
            raise ValueError("invalid slot name")
        return self.directory / f"{slot}.checkpoint"

    @contextmanager
    def _staged(self, data):
        with tempfile.NamedTemporaryFile(dir=self.directory, prefix=".staged-", delete=False) as f:
            path = Path(f.name)
            try:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
                f.close()
                yield path
            finally:
                path.unlink(missing_ok=True)

    def _sync_directory(self):
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _read(self, path):
        try:
            with path.open("rb") as f:
                data = f.read(max(self.envelope_sizes) + 1)
        except FileNotFoundError as error:
            raise InvalidCheckpoint("checkpoint missing") from error
        if len(data) not in self.envelope_sizes or not data.startswith(MAGIC):
            raise InvalidCheckpoint("invalid checkpoint envelope")
        offset = len(MAGIC) + DIGEST_SIZE
        payload = data[offset:]
        if data[len(MAGIC):offset] != hashlib.sha256(payload).digest():
            raise InvalidCheckpoint("checkpoint checksum mismatch")
        return data

    @contextmanager
    def _locked(self, primary):
        with primary.with_suffix(".lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def read(self, slot, *, backup=False):
        primary = self._slot(slot)
        with self._locked(primary):
            path = primary.with_suffix(".previous") if backup else primary
            return self._read(path)[len(MAGIC) + DIGEST_SIZE:]

    def write(self, slot, payload, *, before_replace=False):
        if len(payload) != self.payload_size:
            raise ValueError("wrong checkpoint payload size")
        primary = self._slot(slot)
        backup = primary.with_suffix(".previous")
        data = MAGIC + hashlib.sha256(payload).digest() + payload
        with self._locked(primary), self._staged(data) as staged:
            if before_replace:
                return False
            try:
                old = self._read(primary)
            except InvalidCheckpoint:
                old = None
            if old is not None:
                with self._staged(old) as saved:
                    os.replace(saved, backup)
                    self._sync_directory()
            os.replace(staged, primary)
            self._sync_directory()
        return True
