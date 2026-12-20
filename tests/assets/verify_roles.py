"""A02-S01. Rebuild original role keys and inspect the decoded field pixels."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from art.roles import roster
from tools import asset_pack

ROLES = ("warden", "spark", "ranger", "medic", "skiffhand", "lanternist")
TIERS = ("base", "promoted")
SOLES = set(range(9, 16)) | set(range(17, 24))
PIN = "4.6.1.stable.official.14d19694e"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def export(directory):
    source = directory / "roles.json"
    source.write_text(json.dumps(roster.sources(), sort_keys=True))
    pack = directory / "roles.pack"
    asset_pack.build(source, pack)
    return asset_pack.load(pack)


def inspect(manifest, blobs):
    entries = {e["id"]: e for e in manifest["assets"]}
    require(set(entries) == {f"role.{r}.{t}" for r in ROLES for t in TIERS}, "catalog")
    masks, values = {}, {}
    for key, data in blobs.items():
        _, role, tier = key.split(".")
        entry = entries[key]
        frame, = entry["frames"]
        require(entry["size"] == [32, 48] and frame["rect"] == [0, 0, 32, 48], key)
        require(frame["pivot"] == [16, 48], f"pivot drift {key}")
        mask = {i for i, a in enumerate(data[3::4]) if a}
        require({i % 32 for i in mask if i // 32 == 47} == SOLES, f"sole drift {key}")
        x, y = roster.ROLES[role][1 + (tier == "promoted")]
        require(y*32+x in mask, f"empty gear anchor {key}")
        masks[key] = mask
        # Luma of occupied pixels only. Transparency is compared independently.
        values[key] = {i: (54*data[i*4]+183*data[i*4+1]+19*data[i*4+2])//256
                       for i in mask}

    distances = []
    for a, b in combinations(sorted(masks), 2):
        left, right = masks[a], masks[b]
        shape = len(left ^ right) / len(left | right)
        shared = left & right
        value = sum(abs(values[a][i]-values[b][i]) >= 32 for i in shared) / len(shared)
        require(shape >= 0.12, f"ambiguous mask {a} {b} {shape:.2%}")
        require(value >= 0.08, f"ambiguous values {a} {b} {value:.2%}")
        distances.append((shape, value, a, b))
    return distances


def reject(prefix, manifest, blobs):
    try:
        inspect(manifest, blobs)
    except ValueError as error:
        require(str(error).startswith(prefix), str(error))
        print("Rejected", error)
    else:
        raise AssertionError(f"missed {prefix}")


def render(editor, directory):
    editor = editor.resolve()
    require(subprocess.check_output([editor, "--version"], text=True).strip() == PIN, PIN)
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp)
        (project / "project.godot").write_text("config_version=5\n")
        shutil.copy2(Path(__file__).with_name("role_sheet.gd"), project)
        run = subprocess.run([editor, "--path", project, "--rendering-method", "gl_compatibility",
                              "--audio-driver", "Dummy", "--resolution", "640x360",
                              "--script", "role_sheet.gd", "--", directory],
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             timeout=60)
        require(not run.returncode and "ERROR:" not in run.stdout, run.stdout)
    for mode in ("color", "value", "mask"):
        for zoom in (1, 3):
            path = directory / f"{mode}-{zoom}x.png"
            require(path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, help="Render review sheets outside Git")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        with patch.object(roster, "crescent", lambda p: None):
            reject("ambiguous mask role.lanternist.base role.lanternist.promoted",
                   *export(directory))
        manifest, blobs = export(directory)
        key = "role.warden.promoted"
        shifted = dict(blobs)
        shifted[key] = blobs[key][128:] + bytes(128)
        reject(f"sole drift {key}", manifest, shifted)
        distances = inspect(manifest, blobs)
        print("Pairs", len(distances), "closest shape", min(distances),
              "closest value", min(distances, key=lambda pair: pair[1]))
        first = (directory / "roles.pack").read_bytes()
    out = Path(tempfile.mkdtemp(prefix="crystal-roles-")).resolve()
    require(ROOT not in out.parents, "set TMPDIR outside checkout")
    inspect(*export(out))
    require((out / "roles.pack").read_bytes() == first, "different second export")
    if args.godot:
        render(args.godot, out)
    files = sorted(p for p in out.iterdir() if p.is_file())
    (out / "SHA256SUMS").write_text("".join(
        f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files))
    print("A02-S01", sha256(first).hexdigest(), out)


if __name__ == "__main__":
    main()
