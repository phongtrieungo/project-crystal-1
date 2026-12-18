"""Compare packaged Mac input, regional resume and rendering with the public adapter."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from verify_beacon import trace
from verify_passage import ROOT, require

sys.path.insert(0, str(ROOT / "specs/phase-03"))
import check

ACTIONS = {"claim_skiff": 6, "promote": 9, "equip": 10, "challenge": 11, "take_pass": 13,
           "focus": 14, "stoke": 15, "thaw": 16, "pray": 17, "light": 18}
CODES = {"ok": 0, "item_unavailable": 19, "no_charges": 22, "skiff_required": 24,
         "already_owned": 25, "seal_required": 26, "class_required": 27, "cleared": 28,
         "finished": 29, "pass_required": 30, "lens_required": 31, "ember_required": 32,
         "pearl_required": 33}
OFFLINE = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]


def intent(step, profile):
    op, args = step["op"], step["args"]
    if op == "start":
        return f"start {profile}"
    if op == "restart":
        return f"load {profile}"
    if op == "save":
        return op
    if op in ("sail", "walk"):
        return f"travel {7 if op == 'sail' else 12} {int(args['exit'][1:])}"
    if op in ("cast", "attack", "wait"):
        kind = {"attack": 1, "cast": 2, "wait": 5}[op]
        return f"battle {kind} {args.get('target', 0)}"
    return f"action {ACTIONS[op]}"


def launch(app, directory, items, reduced, render):
    request = {"steps": items, "reduced": reduced, "render": render}
    (directory / "request.json").write_text(json.dumps(request))
    output = directory / "rows.json"
    output.unlink(missing_ok=True)
    mode = ["--resolution", "1280x720", "--position", "20,20"] if render else ["--headless"]
    result = subprocess.run(OFFLINE + [str(app), *mode, "--audio-driver", "Dummy", "--quit-after", "1800"],
                            env=dict(os.environ, CRYSTAL_DESKTOP_TEST=str(directory)),
                            text=True, capture_output=True, timeout=45)
    require(result.returncode == 0 and output.exists() and "ERROR:" not in result.stderr,
            f"client failed at {items[0]}: {result.stderr} {result.stdout}")
    return json.loads(output.read_text())


def compare(case, indices, reference, rows):
    require(len(rows) == len(indices), f"{case} wrong row count at step {indices[0]+1}")
    for index, actual in zip(indices, rows):
        expected = reference[index]
        require(actual == expected, f"{case} step {index+1} expected {expected}, received {actual}")


def verify_case(app, adapter, spec, case, captures):
    request, expected = check.expand(spec, case)
    steps = request["steps"]
    profile = 1 if steps[0]["args"]["profile"] == "Classic@1" else 2
    adapter_rows = trace(adapter, steps, 0)
    check.compare(request, expected, [{k: row[k] for k in ("code", "events", "state")} for row in adapter_rows])
    reference = [[CODES[row["code"]], row["sha256"], row["semantic"]] for row in adapter_rows]
    lines = [intent(s, profile) for s in steps]
    starts = [0] + [i for i, step in enumerate(steps) if step["op"] == "restart"]
    for reduced in (False, True):
        label = case + ("-reduced" if reduced else "-standard")
        with tempfile.TemporaryDirectory(prefix="tideway-desktop-") as tmp:
            root = Path(tmp)
            # Render the uninterrupted journey with the real input handler.
            indices = [i for i, s in enumerate(steps) if s["op"] != "restart"]
            items = [{"line": "title", "capture": "title"}]
            for i in indices:
                item = {"line": lines[i], "step": f"{case} step {i+1}"}
                row = expected[i]
                if (steps[i]["op"] not in ("save", "walk", "sail") or row["code"] != "ok"
                        or i == 1 or (row["state"]["place"] == "G05" and steps[i]["op"] == "sail")):
                    item["capture"] = f"{i+1:03}-{steps[i]['op']}-{row['state']['place']}"
                items.append(item)
            rows = launch(app, root, items, reduced, True)
            compare(label, indices, reference, rows)
            target = captures / label
            target.mkdir(parents=True, exist_ok=True)
            for item in items:
                if "capture" in item:
                    path = root / (item["capture"] + ".png")
                    require(path.is_file() and path.stat().st_size > 10000, "missing capture " + str(path))
                    shutil.copy2(path, target / path.name)
            # Reject a broken reference at the first divergent step.
            broken = rows.copy()
            bad = indices.index(119)
            broken[bad] = [0, rows[bad][1], []]
            try:
                compare(label, indices, reference, broken)
            except RuntimeError as error:
                require(str(error).startswith(label + " step 120 "), "wrong diagnostic")
            else:
                raise RuntimeError("missed event divergence")
            print(label, "rendered trace passed", flush=True)
        with tempfile.TemporaryDirectory(prefix="tideway-restarts-") as tmp:
            for start, end in zip(starts, starts[1:] + [len(steps)]):
                items = [{"line": lines[i], "step": f"{case} step {i+1}"} for i in range(start, end)]
                rows = launch(app, Path(tmp), items, reduced, False)
                compare(label, range(start, end), reference, rows)
            print(label, len(steps), "rows,", len(starts)-1, "process replacements passed", flush=True)

    return [dict(op=step["op"], code=row["code"], sha256=row["sha256"], events=row["semantic"])
            for step, row in zip(steps, adapter_rows)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=ROOT / "build/tideway/Tideway.app/Contents/MacOS/Tideway")
    parser.add_argument("--adapter", type=Path, default=ROOT / "build/phase-01/campaign-adapter")
    parser.add_argument("--captures", type=Path, default=ROOT / "build/tideway/captures")
    parser.add_argument("--case", action="append", choices=[f"PH3-A0{i}" for i in range(1, 5)])
    parser.add_argument("--evidence", type=Path, help="Write verified public journey rows as JSON")
    args = parser.parse_args()
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(), platform.platform(),
          hashlib.sha256(args.app.read_bytes()).hexdigest(), flush=True)
    spec = check.regions.load(json.loads((ROOT / "specs/phase-03/cases.json").read_text()))
    with tempfile.TemporaryDirectory(prefix="tideway-missing-") as tmp:
        try:
            launch(args.app.resolve(), Path(tmp), [{"line": "start 1"},
                   {"line": "action 18", "step": "opening"}], False, False)
        except RuntimeError as error:
            require("Inaccessible input action 18 at opening" in str(error), str(error))
            print("Inaccessible interaction control detected", flush=True)
        else:
            raise RuntimeError("Beacon exposed at opening")
    journeys = {}
    for case in args.case or [f"PH3-A0{i}" for i in range(1, 5)]:
        journeys[case] = verify_case(args.app.resolve(), args.adapter.resolve(), spec, case, args.captures.resolve())
    if args.evidence:
        args.evidence.write_text(json.dumps(journeys))
