"""Check generation records for project-generated pictures. See generated-art.md for the rule."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def text(value):
    return isinstance(value, str) and bool(value.strip())


def day(value):
    try:
        return text(value) and date.fromisoformat(value) <= date.today()
    except ValueError:
        return False


def validate(record, root=ROOT):
    def need(ok, message):
        if not ok:
            raise ValueError(message)

    need(isinstance(record, dict) and type(record.get("version")) is int and record["version"] == 1, "expected version 1")
    need(record.get("origin") == "project-generated", "generated art declared as another origin")
    # Links from the service carry account IDs, and clone commands carry a key.
    body = {k: v for k, v in record.items() if k != "terms"}
    need("://" not in json.dumps(body), "record holds a service link")
    need(text(record.get("service")), "missing service")
    terms = record.get("terms")
    need(isinstance(terms, dict) and text(terms.get("url")) and day(terms.get("updated")) and day(terms.get("read")),
         "missing terms")
    pictures = record.get("pictures")
    need(isinstance(pictures, list) and pictures, "missing pictures")
    seen = set()
    for picture in pictures:
        need(isinstance(picture, dict) and text(picture.get("file")), "missing file")
        name = picture["file"]
        need(name not in seen, f"{name}: repeated picture")
        seen.add(name)
        path = (root / name).resolve()
        need(path.is_relative_to(root.resolve()) and path.is_file(), f"{name}: missing picture")
        need(hashlib.sha256(path.read_bytes()).hexdigest() == picture.get("sha256"), f"{name}: picture changed")
        steps = picture.get("steps")
        need(isinstance(steps, list) and steps, f"{name}: missing steps")
        for step in steps:
            need(isinstance(step, dict) and all(text(step.get(k)) for k in ("tool", "id")) and day(step.get("date"))
                 and isinstance(step.get("settings"), dict), f"{name}: incomplete step")
            need(text(step.get("prompt")), f"{name}: missing prompt")
        need(isinstance(picture.get("references"), list) and all(map(text, picture["references"])),
             f"{name}: missing references")
        need(text(picture.get("edits")), f"{name}: missing edits")
    return len(pictures)


def self_test():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "hero.png").write_bytes(b"synthetic picture")

        def record():
            return dict(version=1, origin="project-generated", service="Synthetic service",
                        terms=dict(url="https://example.test/terms", updated="2026-01-01", read="2026-01-02"),
                        pictures=[dict(file="hero.png", sha256=hashlib.sha256(b"synthetic picture").hexdigest(),
                                       steps=[dict(tool="draw", id="job-1", date="2026-01-03", prompt="a hero", settings={})],
                                       references=[], edits="none")])

        validate(record(), root)
        cases = [
            ("generated art declared as another origin", lambda r: r.update(origin="project-original")),
            ("missing terms", lambda r: r["terms"].pop("read")),
            ("record holds a service link", lambda r: r["pictures"][0]["steps"][0].update(id="https://example.test/account/1")),
            ("hero.png: picture changed", lambda r: r["pictures"][0].update(sha256="0"*64)),
            ("hero.png: missing prompt", lambda r: r["pictures"][0]["steps"][0].update(prompt=" ")),
            ("hero.png: incomplete step", lambda r: r["pictures"][0]["steps"][0].update(date="2999-01-01")),
            ("hero.png: missing references", lambda r: r["pictures"][0].pop("references")),
            ("hero.png: missing edits", lambda r: r["pictures"][0].pop("edits")),
            ("hero.png: repeated picture", lambda r: r["pictures"].append(r["pictures"][0])),
            ("../hero.png: missing picture", lambda r: r["pictures"][0].update(file="../hero.png")),
        ]
        for expected, spoil in cases:
            bad = record()
            spoil(bad)
            try:
                validate(bad, root)
            except ValueError as error:
                if str(error) != expected:
                    raise
                print("Rejected", expected)
            else:
                raise ValueError(f"accepted: {expected}")
        validate(record(), root)
    print(f"Generation records: 1 accepted, {len(cases)} rejected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("record", type=Path, nargs="?")
    args = parser.parse_args()
    if bool(args.record) == args.self_test:
        parser.error("use --self-test or one record")
    try:
        if args.self_test:
            self_test()
        else:
            print(validate(json.loads(args.record.read_text(encoding="utf-8"))), "pictures match their record")
    except (OSError, ValueError) as error:
        sys.exit(str(error))
