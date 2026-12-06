"""Exercise an approved local input and emit only sanitized acceptance evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from verification import OFFLINE, ROOT

CLI = ROOT / "tools/local_import.py"
# Read the implementation's approval format before driving the separate CLI.
sys.path.insert(0, str(CLI.parent))
sys.dont_write_bytecode = True
from local_import import ImportFailure, PrivateApproval  # noqa: E402


def write_control_inputs(root):
    source = root / "input.json"
    wrong = root / "wrong.json"
    approval = root / "approval.json"
    document = {"schema": 1, "pack": "orchard-control",
                "entities": [{"id": "orchard", "kind": "map"}, {"id": "seedling", "kind": "actor"}]}
    data = (json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n").encode()
    source.write_bytes(data)
    wrong.write_bytes(data.replace(b"seedling", b"seed-lot"))
    approval.write_text(json.dumps({
        "schema": 1, "revision": "private:generated-control-v1", "pack": document["pack"],
        "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
    }))
    return approval, source, wrong


def published(directory):
    if not directory.exists():
        return []
    return [(path.name, path.read_bytes()) for path in sorted(directory.iterdir())]


def verify(approval_path, source, wrong, root, evidence):
    approved = PrivateApproval.read(approval_path)
    evidence["approved_revision"] = approved.revision
    output = root / "published"
    staged = root / "source.json"
    with source.open("rb") as handle:
        staged.write_bytes(handle.read(approved.size + 1))

    def run(name, operation, argument, expected_exit, diagnostic=None, private=True):
        command = [sys.executable, "-c", OFFLINE, str(CLI), "--pack-dir", str(output)]
        display = ["python", "<sockets-denied runner>", "<local-import-cli>", "--pack-dir", "<temporary>"]
        if private:
            command.extend(["--approved-revision", str(approval_path)])
            display.extend(["--approved-revision", "<local-approval>"])
        command.extend([operation, str(argument)])
        display.extend([operation, "<private input or pack>"])
        row = {"name": name, "command": display, "expected_exit": expected_exit, "passed": False}
        evidence["checks"].append(row)
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        row["exit"] = result.returncode
        if result.returncode != expected_exit:
            raise ValueError(f"{name}: unexpected exit status")
        if diagnostic is not None and result.stderr.strip() != f"local import: {diagnostic}":
            raise ValueError(f"{name}: unexpected rejection diagnostic")
        row["passed"] = True
        row["diagnostic"] = diagnostic
        return result.stdout

    def assert_evidence(name, predicate):
        evidence["checks"].append({"name": name, "passed": predicate})
        if not predicate:
            raise ValueError(f"{name}: assertion failed")

    run("public catalog rejects private bytes", "import", staged, 1, "unsupported_revision", private=False)
    run("reject wrong source before import", "import", wrong, 1, "unsupported_revision")
    assert_evidence("rejected inputs published nothing", not published(output))
    result = json.loads(run("import approved source offline", "import", staged, 0))
    after = published(output)
    assert_evidence("exactly one approved pack is published",
                    len(after) == 1 and after[0][0] == f"{approved.pack}.json")
    run("reject wrong source after import", "import", wrong, 1, "unsupported_revision")
    assert_evidence("existing pack bytes are unchanged", after == published(output))

    staged.unlink()
    offline = json.loads(run("load in a fresh process with the staged source removed",
                             "load", approved.pack, 0))
    assert_evidence("offline manifest equals imported manifest", offline == result)

    manifest = json.loads(after[0][1])
    entity = manifest["entities"][0]
    entity["kind"] = "actor" if entity["kind"] != "actor" else "map"
    (output / after[0][0]).write_text(json.dumps(manifest))
    run("reject changed semantic contents under the same revision", "load", approved.pack,
        1, "invalid_manifest")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-control", action="store_true", help="use generated controls, never a private pass")
    parser.add_argument("--approved-revision", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--wrong-source", type=Path)
    args = parser.parse_args()
    supplied = (args.approved_revision, args.source, args.wrong_source)
    if (args.generated_control and any(supplied)) or (not args.generated_control and not all(supplied)):
        parser.error("choose --generated-control or all three local input arguments")

    evidence = {
        "schema": 1, "issue": 33, "checks": [],
        "fixture": "generated control" if args.generated_control else "operator-supplied approved original revision",
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "offline_check": "Python socket operations denied in every CLI process",
        "private_acceptance": False,
    }
    try:
        def git_output(*command):
            return subprocess.run(["git", *command], cwd=ROOT, check=True, capture_output=True,
                                  text=True, timeout=10).stdout.strip()

        evidence["revision"] = git_output("rev-parse", "HEAD")
        if git_output("status", "--porcelain", "-uno"):
            raise ValueError("use a clean tracked checkout to record evidence")
        with tempfile.TemporaryDirectory(prefix="crystal-private-import-") as directory:
            root = Path(directory)
            paths = write_control_inputs(root) if args.generated_control else supplied
            verify(*paths, root, evidence)
        if (git_output("rev-parse", "HEAD") != evidence["revision"] or
                git_output("status", "--porcelain", "-uno")):
            raise ValueError("the candidate revision changed during verification")
    except ImportFailure as error:
        evidence.update(passed=False, failure=str(error))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as error:
        # Never report filenames, tracebacks, paths, source bytes or semantic IDs from private input.
        safe = str(error) if type(error) is ValueError else type(error).__name__
        evidence.update(passed=False, failure=safe)
    else:
        evidence.update(passed=True, private_acceptance=not args.generated_control)
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
