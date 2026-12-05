"""Reproduce the pinned SDL provenance and package notice checks."""
import hashlib
import importlib.util
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import zipfile


CANDIDATE_SHA = "0363a853f594625bbb5832f355f6f422e72f05f5"
SDL_SHA256 = "daad6044f75689ea5edb34eed0cc6dccac85246a3f469714d46da3a178ea7edc"
SDL_PREFIX = "src/SDL3/"
TARGET = "/x86_64-w64-mingw32/"


def git(candidate, *args):
    return subprocess.check_output(["git", "-C", candidate, *args])


def verify_sdl(candidate, archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SDL_SHA256:
        raise ValueError("SDL archive digest differs from the official release")
    paths = git(candidate, "ls-tree", "-r", "--name-only", CANDIDATE_SHA,
                SDL_PREFIX).decode().splitlines()
    if len(paths) != 98:
        raise ValueError(f"Expected 98 tracked SDL paths, found {len(paths)}")
    with tarfile.open(archive, "r:gz") as package:
        members = {
            member.name.split(TARGET, 1)[1]: member
            for member in package.getmembers() if TARGET in member.name and member.isfile()
        }
        for path in paths:
            name = path.removeprefix(SDL_PREFIX)
            with package.extractfile(members[name]) as upstream:
                if git(candidate, "show", f"{CANDIDATE_SHA}:{path}") != upstream.read():
                    raise ValueError(f"Vendor mismatch at {path}")
    print("SDL: 98 of 98 tracked files match the official archive")


def inspect_package(candidate, fixture):
    for directory in ("love", "runtime"):
        (fixture / directory).mkdir()
    for name in ("love/main.lua", "runtime/love.exe", "runtime/love.dll",
                 "runtime/license.txt", "ff1core.dll", "LICENSE"):
        (fixture / name).write_text("Synthetic audit fixture only\n")

    script = fixture / "make_release.py"
    script.write_bytes(git(candidate, "show", f"{CANDIDATE_SHA}:tools/make_release.py"))
    spec = importlib.util.spec_from_file_location("candidate_release", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PORT = str(fixture)
    runtime = fixture / "runtime"
    release = fixture / "release"
    module.build(SimpleNamespace(love=str(runtime)), str(fixture / "ff1core.dll"),
                 str(runtime / "love.exe"), str(release / "FF1-recomp"))
    with zipfile.ZipFile(release / "FF1-recomp-windows.zip") as package:
        contents = {
            PurePosixPath(name).name.casefold()
            for name in package.namelist() if not name.endswith("/")
        }
    print(f"LÖVE notice present: {'love-license.txt' in contents}")
    print(f"Root notice present as LICENSE: {'license' in contents}")
    if "love-license.txt" not in contents or "license" in contents:
        raise ValueError("Package differs from the observed pinned notice inventory")


if __name__ == "__main__":
    candidate, archive = (Path(arg).resolve() for arg in sys.argv[1:])
    verify_sdl(candidate, archive)
    with tempfile.TemporaryDirectory(prefix="crystal-notice-probe-") as directory:
        inspect_package(candidate, Path(directory))
