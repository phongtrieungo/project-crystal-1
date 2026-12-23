"""Exercise GW-09 in an isolated Chapter field with a local ZIP resource pack."""
import argparse
import io
import json
import math
from pathlib import Path
import struct
import tempfile
import wave
import zipfile

from verify_scene import stage


def wav(samples, rate):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(b"".join(struct.pack("<h", round(x * 32767)) for x in samples))
    return buf.getvalue()


def tone(hz, t):
    return math.sin(math.tau * hz * t)


def pack(path, missing):
    times = [i / 24000 for i in range(12000)]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("music.wav", wav((.08*tone(220, t) + .04*tone(330, t) for t in times), 24000))
        archive.writestr("air.wav", wav((.025*tone(148, t) for t in times), 24000))
        if not missing:
            archive.writestr("bell.wav", wav((.35*tone(880, t)*math.exp(-14*t) for t in times), 24000))


def verify(godot, work, listen):
    game, run = stage(godot, work, "audio.gd")
    cmd = (godot, "--headless", "--path", game, "--")
    mix = work / "mix.raw"
    full = work / "full.zip"
    partial = work / "partial.zip"
    pack(full, False)
    pack(partial, True)
    for fault in ("missing bell", "duplicate", "hidden"):
        path = partial if fault == "missing bell" else full
        out = run(*cmd, path, fault, "1", mix, expected=1)
        if "GW-09 " + fault not in out.splitlines():
            raise SystemExit(out)
        print("Rejected", fault)
    for profile in ("1", "2"):
        baseline = None
        for mode in ("sound", "mute"):
            out = run(*cmd, full, mode, profile, mix)
            trace = [line for line in out.splitlines() if line.startswith("GW-09 [")]
            if len(trace) != 1 or (baseline is not None and trace != baseline):
                raise SystemExit("Missing or divergent field trace")
            rows = json.loads(trace[0].removeprefix("GW-09 "))
            if len(rows) != 18 or [event for _, event, _ in rows].count(3) != 4:
                raise SystemExit("Expected two round trips")
            baseline = trace
            raw = mix.read_bytes()
            rate, = struct.unpack_from("<I", raw)
            samples = [left for left, right in struct.iter_unpack("<ff", raw[4:])]
            peak = max(map(abs, samples))
            if len(samples) < rate*2 or (peak != 0 if mode == "mute" else not .2 < peak < 1):
                raise SystemExit(f"Unexpected {mode} mix {len(samples)} frames, peak {peak}")
            if mode == "sound":
                # Only the bell exceeds the combined loop ceiling of 0.145.
                hits = [i for i, sample in enumerate(samples) if abs(sample) > .2]
                if sum(b - a > rate // 4 for a, b in zip(hits, hits[1:])) != 1:
                    raise SystemExit("Expected two separate bell attacks")
                (listen / f"ford-{profile}.wav").write_bytes(wav(samples, rate))
            print(profile, mode, len(samples), "frames, peak", round(peak, 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--listen", type=Path, required=True, help="New local directory outside Git")
    args = parser.parse_args()
    args.listen.mkdir()
    with tempfile.TemporaryDirectory(prefix="gw09-") as tmp:
        verify(args.godot.resolve(), Path(tmp), args.listen)
