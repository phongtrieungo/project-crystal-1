#!/usr/bin/env python3
"""Drive the Godot 4.6.1 HD-2D frontend and C GDExtension for the PH2-P08 oracle."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

from local_import import ImportFailure, LANTERN_PACK, LocalPacks


def deny_socket(event, _args):
    if event.startswith("socket."):
        raise RuntimeError("socket access denied")


def enable_offline():
    sys.addaudithook(deny_socket)
    try:
        with socket.socket():
            pass
    except RuntimeError as error:
        if str(error) == "socket access denied":
            return
        raise
    raise RuntimeError("socket guard inactive")


def load_runtime_config():
    here = Path(__file__).resolve().parent
    config_path = here / "runtime_config.json"
    if config_path.is_file():
        data = json.loads(config_path.read_text(encoding="utf-8"))
        return Path(data["godot"]), Path(data["project_dir"])
    godot = os.environ.get("CRYSTAL_GODOT")
    project_dir = os.environ.get("CRYSTAL_FRONTEND_DIR")
    if not godot or not project_dir:
        raise RuntimeError("missing runtime_config.json or CRYSTAL_GODOT / CRYSTAL_FRONTEND_DIR")
    return Path(godot), Path(project_dir)


def main():
    request = json.loads(sys.stdin.read())
    if type(request.get("version")) is not int or request["version"] != 1:
        raise ValueError("unsupported Phase 02 wire version")

    godot, project_dir = load_runtime_config()
    steps = request["steps"]
    results = [None] * len(steps)
    godot_indices = []
    godot_steps = []
    offline_enabled = False

    with tempfile.TemporaryDirectory(prefix="crystal-ph2-p08-") as tmp:
        root = Path(tmp)
        packs = LocalPacks(root / "packs")

        for idx, step in enumerate(steps):
            op = step["op"]
            args = step.get("args", {})
            if op == "import":
                src_dir = root / f"import-{idx}"
                src_dir.mkdir()
                source_file = src_dir / "input.fixture"
                source_file.write_bytes(args["source"].encode("utf-8"))
                try:
                    manifest = packs.import_source(source_file)
                except ImportFailure as err:
                    if str(err) == "unsupported_revision":
                        results[idx] = {"code": "unknown_revision", "events": []}
                        continue
                    raise
                results[idx] = {"code": "ok", "events": [], "pack": manifest["pack"]}
            elif op == "network":
                if args.get("mode") != "denied":
                    raise ValueError(f"unsupported network mode {args.get('mode')!r}")
                if not offline_enabled:
                    enable_offline()
                    offline_enabled = True
                results[idx] = {"code": "ok", "events": []}
            elif op == "load":
                try:
                    manifest = packs.load(args["pack"])
                except ImportFailure as err:
                    if str(err) == "unknown_pack":
                        results[idx] = {"code": "missing_pack", "events": []}
                        continue
                    raise
                if manifest["pack"] != LANTERN_PACK:
                    raise ValueError("unsupported pack")
                godot_indices.append(idx)
                godot_steps.append(step)
            elif op == "reset":
                packs = LocalPacks(root / f"packs-{idx}")
                godot_indices.append(idx)
                godot_steps.append(step)
            else:
                godot_indices.append(idx)
                godot_steps.append(step)

        if godot_steps:
            in_file = root / "steps.json"
            out_file = root / "results.json"
            log_file = root / "godot.log"
            in_file.write_text(json.dumps({"steps": godot_steps}), encoding="utf-8")
            proc = subprocess.run(
                [
                    str(godot),
                    "--headless",
                    "--log-file", str(log_file),
                    "--path", str(project_dir),
                    "--quit-after", "600",
                    "--",
                    "--ph2-steps", str(in_file),
                    "--ph2-out", str(out_file),
                ],
                text=True,
                capture_output=True,
                timeout=45,
            )
            if proc.returncode != 0 or not out_file.is_file():
                sys.stderr.write(
                    f"Godot frontend exited {proc.returncode}\n{proc.stdout}\n{proc.stderr}\n"
                )
                return 1
            godot_results = json.loads(out_file.read_text(encoding="utf-8"))
            if len(godot_results) != len(godot_indices):
                raise RuntimeError("Godot frontend step count mismatch")
            for orig_idx, res in zip(godot_indices, godot_results):
                results[orig_idx] = res

    print(json.dumps(results, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
