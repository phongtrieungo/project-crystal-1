"""A01-S03 local presentation packs. Only declared, declarative inputs."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import tempfile
from graphlib import CycleError, TopologicalSorter

EXPORTER = "crystal-assets/1"
ID = re.compile(r"[a-z][a-z0-9-]*(?:[.][a-z][a-z0-9-]*)*")
LIMIT = 32 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"duplicate key {key}")
        obj[key] = value
    return obj


def read(path):
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    require(len(data) <= LIMIT, "file exceeds pack limit")
    return json.loads(data, object_pairs_hook=unique)


def fields(obj, names, label):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), f"invalid {label}")


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def vector(values, count, low, high):
    return (isinstance(values, list) and len(values) == count
            and all(integer(x, low, high) for x in values))


def identifier(value):
    return isinstance(value, str) and len(value) <= 96 and ID.fullmatch(value)


def validate(manifest, compiled):
    require(isinstance(manifest, dict) and "provenance" in manifest, "missing provenance")
    fields(manifest, "version pack revision provenance assets" +
           (" exporter sourceHash" if compiled else ""), "manifest")
    require(integer(manifest["version"], 1, 1) and identifier(manifest["pack"])
            and integer(manifest["revision"], 1, 2**31-1), "invalid pack identity")
    if compiled:
        require(manifest["exporter"] == EXPORTER, "unsupported exporter")
        require(isinstance(manifest["sourceHash"], str) and
                re.fullmatch("[0-9a-f]{64}", manifest["sourceHash"]), "invalid source hash")
    info = manifest["provenance"]
    fields(info, "origin creator rights inventory", "provenance")
    require(info["origin"] in ("project-original", "project-generated")
            and all(isinstance(v, str) and v.strip() for v in info.values()), "invalid provenance")
    entries = manifest["assets"]
    require(isinstance(entries, list) and entries, "empty asset list")
    graph = {}
    for entry in entries:
        require(isinstance(entry, dict) and identifier(entry.get("id")), "invalid asset ID")
        key = entry["id"]
        require(key not in graph, f"duplicate ID {key}")
        kind = entry.get("kind")
        require(kind in ("sprite", "mesh", "sound"), f"{key}: invalid kind")
        attrs = {"sprite": "size frames", "mesh": "", "sound": "rate samples"}
        fields(entry, "id kind requires " + attrs[kind] +
               (" sha256" if compiled else " source"), key)
        deps = entry["requires"]
        require(isinstance(deps, list) and all(map(identifier, deps))
                and len(set(deps)) == len(deps), f"{key}: invalid dependencies")
        graph[key] = deps
        if kind == "sprite":
            require(vector(entry["size"], 2, 1, 2048), f"{key}: invalid size")
            frames = entry["frames"]
            require(isinstance(frames, list) and frames, f"{key}: missing frames")
            for frame in frames:
                fields(frame, "rect pivot ms", "frame")
                _, _, w, h = rectangle(frame["rect"], entry["size"], f"{key}: frame bounds")
                pivot = frame["pivot"]
                require(vector(pivot, 2, 0, 2048) and pivot[0] <= w and pivot[1] <= h
                        and integer(frame["ms"], 1, 60000), f"{key}: invalid pivot or time")
        elif kind == "sound":
            require(integer(entry["rate"], 8000, 96000)
                    and integer(entry["samples"], 1, 960000), f"{key}: invalid audio metadata")
    for key, deps in graph.items():
        for dep in deps:
            require(dep in graph, f"{key}: missing reference {dep}")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        raise ValueError("dependency cycle") from exc


def rectangle(rect, size, error):
    require(vector(rect, 4, 0, 2048), error)
    x, y, w, h = rect
    require(w and h and x+w <= size[0] and y+h <= size[1], error)
    return rect


def sprite(entry):
    width, height = entry["size"]
    data = bytearray(width * height * 4)
    layers = entry["source"]
    require(isinstance(layers, list) and layers, "empty sprite")
    for layer in layers:
        require(isinstance(layer, list) and len(layer) == 5 and isinstance(layer[4], str)
                and re.fullmatch("[0-9a-f]{8}", layer[4]), "invalid RGBA layer")
        x, y, w, h = rectangle(layer[:4], entry["size"], "layer bounds")
        line = bytes.fromhex(layer[4]) * w
        for row in range(y, y+h):
            start = (row*width+x)*4
            data[start:start+len(line)] = line
    return bytes(data)


def mesh(source):
    fields(source, "vertices triangles", "mesh")
    vertices, triangles = source["vertices"], source["triangles"]
    require(isinstance(vertices, list) and isinstance(triangles, list)
            and len(vertices) >= 3 and triangles, "empty mesh")
    for point in vertices:
        require(vector(point, 3, -32768, 32767), "invalid vertex")
    for face in triangles:
        require(vector(face, 3, 0, len(vertices)-1) and len(set(face)) == 3, "invalid triangle")
    return canonical(source)


def sound(entry):
    params = entry["source"]
    fields(params, "hz seed", "synth")
    rate, count = entry["rate"], entry["samples"]
    hz, seed = params["hz"], params["seed"]
    require(integer(hz, 1, (rate-1)//2) and integer(seed, 0, 65535), "invalid tone")
    # Fixed-point triangle with seeded initial phase and linear decay.
    data = bytearray()
    for i in range(count):
        phase = (seed + i*hz*65536//rate) % 65536
        sample = (abs(phase-32768)-16384)*(count-i)//count
        data.extend(struct.pack("<h", sample))
    return bytes(data)


def compile_pack(source):
    validate(source, False)
    entries = sorted(source["assets"], key=lambda row: row["id"])
    normalized = [dict(e, requires=sorted(e["requires"])) for e in entries]
    manifest = dict(source, assets=[], exporter=EXPORTER,
                    sourceHash=digest(canonical(dict(source, assets=normalized))))
    payloads = {}
    total = 0
    for entry in normalized:
        if entry["kind"] == "sprite":
            data = sprite(entry)
        elif entry["kind"] == "sound":
            data = sound(entry)
        else:
            data = mesh(entry["source"])
        total += (len(data)+2)//3*4
        require(total <= LIMIT, "file exceeds pack limit")
        del entry["source"]
        entry["sha256"] = digest(data)
        manifest["assets"].append(entry)
        payloads[entry["id"]] = base64.b64encode(data).decode("ascii")
    return canonical(dict(manifest=manifest, manifestHash=digest(canonical(manifest)),
                          payloads=payloads))


def load(path):
    """Validate the whole pack before returning its manifest and ID-to-bytes map."""
    pack = read(path)
    fields(pack, "manifest manifestHash payloads", "pack")
    manifest = pack["manifest"]
    validate(manifest, True)
    require(digest(canonical(manifest)) == pack["manifestHash"], "manifest checksum")
    blobs = pack["payloads"]
    require(isinstance(blobs, dict) and set(blobs) == {e["id"] for e in manifest["assets"]},
            "payload IDs differ")
    result = {}
    for entry in manifest["assets"]:
        key = entry["id"]
        require(isinstance(blobs[key], str), f"{key}: invalid payload")
        data = base64.b64decode(blobs[key], validate=True)
        require(digest(data) == entry["sha256"], f"{key}: payload checksum")
        if entry["kind"] == "sprite":
            w, h = entry["size"]
            require(len(data) == w*h*4, f"{key}: sprite length")
        elif entry["kind"] == "sound":
            require(len(data) == entry["samples"]*2, f"{key}: audio length")
        else:
            require(mesh(json.loads(data, object_pairs_hook=unique)) == data, "invalid mesh")
        result[key] = data
    return manifest, result


def build(source, destination):
    require(source.resolve() != destination.resolve(), "output would overwrite source")
    original = read(source)
    data = compile_pack(original)
    require(len(data) <= LIMIT, "file exceeds pack limit")
    with tempfile.TemporaryDirectory(dir=destination.parent) as stage:
        candidate = Path(stage) / "candidate"
        candidate.write_bytes(data)
        manifest, _ = load(candidate)
        if destination.exists():
            current, _ = load(destination)
            require(current["pack"] == manifest["pack"], "different destination pack")
        os.replace(candidate, destination)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    export = commands.add_parser("build")
    export.add_argument("source", type=Path)
    export.add_argument("pack", type=Path)
    check = commands.add_parser("verify")
    check.add_argument("pack", type=Path)
    args = parser.parse_args()
    try:
        manifest = build(args.source, args.pack) if args.action == "build" else load(args.pack)[0]
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"{exc}\n")
    print(canonical(manifest).decode())


if __name__ == "__main__":
    main()
