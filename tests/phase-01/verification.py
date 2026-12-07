"""Common evidence capture for the Phase 01 native verification commands."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DARWIN_LIBRARIES = {"@rpath/libcrystal_core.dylib", "/usr/lib/libSystem.B.dylib"}


def record(checks, name, command, expected_exit=0, predicate=lambda run: True):
    check = {"name": name, "command": command, "expected_exit": expected_exit}
    checks.append(check)
    try:
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as error:
        check.update(exit=None, stdout="", stderr=str(error), passed=False)
        raise RuntimeError(f"{name} could not run") from error
    check.update(exit=run.returncode, stdout=run.stdout, stderr=run.stderr,
                 passed=run.returncode == expected_exit and predicate(run))
    if not check["passed"]:
        raise RuntimeError(f"{name} failed")
    return run.stdout.strip()


def dependencies(output):
    return {line.strip().split(" (", 1)[0] for line in output.splitlines()[1:]}


OFFLINE = """
import os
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
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
runpy.run_path(sys.argv[0], run_name="__main__")
"""
