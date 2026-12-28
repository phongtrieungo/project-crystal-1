"""A01-S03 integration check. All generated media stays in temporary storage."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import asset_pack

FIXTURE = Path(__file__).with_name("pack-source.json").read_bytes()
IDS = ["harbor.beacon", "harbor.ping", "harbor.plinth"]


def check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def cli(*args, rejection=None):
    run = subprocess.run([sys.executable, "-B", asset_pack.__file__, *args],
                         cwd=args[-1].parent, capture_output=True, text=True, timeout=15)
    if rejection:
        check(run.returncode == 1 and run.stderr.startswith(rejection),
              (rejection, run.returncode, run.stderr))
        print("Rejected", rejection)
        return
    check(run.returncode == 0 and not run.stderr, run.stderr)
    return json.loads(run.stdout)


def inspect(pack):
    manifest, blobs = asset_pack.load(pack)
    check(cli("verify", pack) == manifest, "loader and CLI differ")
    check(list(blobs) == IDS, "ID round trip")
    beacon, ping, plinth = manifest["assets"]
    check(beacon["requires"] == IDS[1:], "references")
    for item in manifest["assets"]:
        check(hashlib.sha256(blobs[item["id"]]).hexdigest() == item["sha256"], "digest")
    check(beacon["frames"] == json.loads(FIXTURE)["assets"][0]["frames"], "frame metadata")
    pixels = blobs[beacon["id"]]
    check(len(pixels) == 64*48*4 and pixels[:4] == bytes(4), "atlas or transparency")
    for x, rgba in [(14, "fff9c8ff"), (46, "42b8afff")]:
        start = (12*64+x)*4
        check(pixels[start:start+4].hex() == rgba, f"frame sample at {x}")
    check(json.loads(blobs[plinth["id"]]) == json.loads(FIXTURE)["assets"][1]["source"],
          "mesh vertices or winding")
    check(ping["rate"] == 24000 and ping["samples"] == 2400, "sound metadata")
    samples = struct.unpack("<2400h", blobs[ping["id"]])
    check(samples[0] == 16249 and samples[20] < -15000 and abs(samples[-1]) < 8,
          "tone phase, polarity or decay")
    return manifest


def clean_build(directory):
    directory.mkdir()
    source, pack = directory / "source.json", directory / "local.pack"
    source.write_bytes(FIXTURE)
    built = cli("build", source, pack)
    source.unlink()  # Reload in a new process without access to the original input path.
    check(inspect(pack) == built, "manifest round trip")
    return pack


def origins():
    """Generated art keeps its own label through the pack."""
    source = json.loads(FIXTURE)
    source["provenance"]["origin"] = "project-generated"
    kept = json.loads(asset_pack.compile_pack(source))["manifest"]["provenance"]["origin"]
    check(kept == "project-generated", "origin label lost")


def regressions(directory, pack):
    prior = pack.read_bytes()
    check(hashlib.sha256(prior).hexdigest() ==
          "59d484afece93e09805ca4e2a39d26ba65e7cb327ad620b3ba76bfa490bcdc49",
          "v1 fixture bytes changed")
    source = directory / "changed.json"
    for diagnostic, mutate in [
        ("different destination pack", lambda s: s.update(pack="another-pack")),
        ("duplicate ID harbor.beacon", lambda s: s["assets"].append(s["assets"][0])),
        ("missing provenance", lambda s: s.pop("provenance")),
        ("invalid provenance", lambda s: s["provenance"].update(creator=" ")),
        ("invalid provenance", lambda s: s["provenance"].update(origin="unknown")),
        ("harbor.beacon: frame bounds", lambda s: s["assets"][0]["frames"][1].update(rect=[33,0,32,48])),
        ("harbor.beacon: missing reference harbor.ping", lambda s: s["assets"].pop()),
        ("dependency cycle", lambda s: s["assets"][2].update(requires=[IDS[0]])),
        ("invalid triangle", lambda s: s["assets"][1]["source"]["triangles"].append([1,2,5])),
        ("invalid tone", lambda s: s["assets"][2]["source"].update(hz=12000)),
    ]:
        bad = json.loads(FIXTURE)
        mutate(bad)
        source.write_text(json.dumps(bad))
        cli("build", source, pack, rejection=diagnostic)
        check(pack.read_bytes() == prior, "failed export replaced working pack")
        asset_pack.load(pack)

    # Simulate damaged exporter output after source checks, before atomic replacement.
    source.write_bytes(FIXTURE)
    for diagnostic, damage in [
        ("manifest checksum", lambda p: p["manifest"].update(revision=2)),
        ("payload IDs differ", lambda p: p["payloads"].pop(IDS[1])),
        ("harbor.beacon: payload checksum", lambda p: p["payloads"].update({IDS[0]: "AAAA"})),
    ]:
        broken = json.loads(prior)
        damage(broken)
        staged = json.dumps(broken).encode()
        damaged = directory / "damaged.pack"
        damaged.write_bytes(staged)
        cli("verify", damaged, rejection=diagnostic)
        with patch.object(asset_pack, "compile_pack", return_value=staged):
            try:
                asset_pack.build(source, pack)
            except ValueError as exc:
                check(str(exc) == diagnostic, str(exc))
            else:
                raise AssertionError("damaged candidate installed")
        check(pack.read_bytes() == prior, "working pack damaged")
        print("Rejected staged", diagnostic)

    original = asset_pack.load(pack)[1]
    fixed = json.loads(FIXTURE)
    fixed["assets"][0]["requires"].reverse()
    fixed["assets"].reverse()
    source.write_text(json.dumps(fixed, sort_keys=True))
    cli("build", source, pack)
    check(pack.read_bytes() == prior, "input order changed pack")
    inspect(pack)
    fixed["revision"] += 1
    fixed["assets"][0]["source"]["seed"] += 1
    source.write_text(json.dumps(fixed))
    cli("build", source, pack)
    manifest, changed = asset_pack.load(pack)
    check(manifest["revision"] == 2 and changed[IDS[1]] != original[IDS[1]], "seed ignored")
    check(all(changed[k] == original[k] for k in (IDS[0], IDS[2])), "unrelated payload changed")
    source.write_bytes(FIXTURE)
    cli("build", source, pack)
    check(pack.read_bytes() == prior, "corrected export diverged")
    inspect(pack)


def main():
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        a = clean_build(directory / "first")
        b = clean_build(directory / "second")
        check(a.read_bytes() == b.read_bytes(), "clean pack bytes differ")
        check(asset_pack.load(a) == asset_pack.load(b), "manifest or payloads differ")
        origins()
        regressions(directory, a)
        print("A01-S03 passed", hashlib.sha256(a.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
