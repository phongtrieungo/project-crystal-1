"""CH01-06 · play the packaged village offline from New Game to the forest and back."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from verify_field import OFFLINE, ROOT, field, require
from verify_journey import begin, compile_journey, pack

KEYS = ("Up", "Right", "Down", "Left")
SHOTS = ROOT/"build/chapter-01/village"


def play(app, root, steps, capture=False):
    (root/"input.json").write_text(json.dumps(dict(play=True, capture=capture, steps=steps)))
    out = root/"output.json"
    out.unlink(missing_ok=True)
    mode = ["--resolution", "1280x720"] if capture else ["--headless"]
    run = subprocess.run(OFFLINE+[str(app), *mode, "--audio-driver", "Dummy", "--quit-after", "14000"],
                         env=dict(os.environ, CRYSTAL_FIELD_TEST=str(root)), text=True, capture_output=True, timeout=110)
    require(not run.returncode and out.exists() and "ERROR" not in run.stderr,
            (run.returncode, out.exists(), run.stderr[:1500]))
    if capture:
        SHOTS.mkdir(parents=True, exist_ok=True)
        for image in root.glob("*.png"):
            image.replace(SHOTS/image.name)
    rows = json.loads(out.read_text())
    require(len(rows) == sum(not s.startswith("shot:") for s in steps), "missing input")
    return rows


def path(text):
    """Left*2 Up E and so on."""
    for part in text.split():
        key, _, count = part.partition("*")
        yield from [key]*int(count or 1)


class Player:
    """Mirror each intent on a separate native session. Menus state their own command."""
    def __init__(self, call):
        self.call, self.steps, self.want = call, [], []

    def key(self, name, command=None, **expect):
        if command is None and name in KEYS and expect.get("mode", "field") == "field":
            d = KEYS.index(name)
            row = self.call(f"step 0 {d}")
            if row["status"] == 16 and row["facing"] != d:
                self.call(f"step 1 {d}")
        elif command:
            self.call(command)
        self.steps.append(name)
        self.want.append(dict(expect, bytes=self.call("equip 9 0")["bytes"]))

    def walk(self, text):
        for name in path(text):
            self.key(name, mode="field")

    def use(self, **expect):
        self.key("E", "step 2 0", **expect)

    def read(self, pages, then="field"):
        for i in range(pages):
            self.key("E", mode="talk" if i < pages-1 else then)

    def shot(self, name):
        self.steps.append("shot:"+name)

    def check(self, rows):
        for step, (row, want) in enumerate(zip(rows, self.want, strict=True)):
            for name, value in want.items():
                if callable(value):
                    require(value(row[name]), (step, row))
                elif value is not None:
                    require(row[name] == value, (step, name, value, row))


def journey(call, profile):
    p = Player(call)
    call("start 1")
    p.shot("title")
    # New Game rows are Classic, Enhanced and Quit until something is saved.
    p.key("Down", "", mode="title", focus=1)
    if profile == 1:
        p.key("Up", "", mode="title", focus=0)
    p.key("E", mode="party", focus=4)
    p.key("Up", mode="party", focus=0)
    p.shot("party")
    # Rename the second hero and move her to the front.
    p.key("Right", "", mode="party", focus=1)
    p.key("E", mode="party")
    for _ in "Neri":
        p.key("Backspace", mode="party")
    p.key("type:Wren", mode="party")
    p.key("Enter", mode="party")
    p.key("Shift+Left", mode="party", focus=0)
    p.shot("party-renamed")
    p.key("Down", "", mode="party", focus=4)
    begin(call, profile, (1, 0, 2, 3), ("Wren", "Ira", "Toma", "Vale"))
    p.key("E", mode="intro", text=lambda t: "every window" in t)
    p.shot("opening-lit")
    p.key("E", mode="intro", text=lambda t: "goes dark" in t)
    p.shot("opening-dark")
    p.key("E", mode="intro", text=lambda t: "Three short rings" in t)
    p.key("E", mode="intro", text=lambda t: "last ferry" in t)
    p.shot("opening-ira")
    p.key("E", mode="intro", text=lambda t: "teal roof" in t)
    p.key("E", mode="field", goal=lambda t: "teal roof" in t)
    p.shot("square")
    # The gate is shut before Sen. A closed road names the goal and moves nobody.
    p.walk("Left*2 Up*2 Left*5 Up*2")
    p.want[-1]["prompt"] = lambda t: "Keeper’s Hall" in t
    p.use(map="hall", mode="field", goal="Talk to Sen.")
    p.walk("Up*3")
    p.want[-1]["prompt"] = "E   •   Talk to Sen"
    p.use(mode="talk", event=4)
    p.shot("sen")
    p.key("E", mode="talk", text=lambda t: "still singing" in t)
    p.shot("neri")
    p.read(4)
    p.want[-1]["goal"] = lambda t: "north gate" in t
    p.use(mode="talk", event=8)  # No second pass.
    p.read(1)
    p.walk("Down*3")
    p.use(map="ford")
    p.walk("Down Right*13 Up")
    p.use(map="shop")
    p.walk("Right*2 Up*5 Left")
    p.want[-1]["prompt"] = "E   •   Talk to the outfitter"
    p.use(mode="talk", event=8)
    p.key("E", mode="shop", focus=0)
    p.shot("shop")
    p.key("E", "buy 1", mode="wear", coins=6)
    p.shot("wear")
    p.key("Down", "", mode="wear", focus=1)
    p.key("E", "equip 1 1", mode="shop", coins=6, notice=lambda t: t.startswith("Ira puts on"))
    p.key("Down", "", mode="shop", focus=1)
    p.key("E", "buy 2", mode="shop", coins=3)
    p.key("Up", "", mode="shop", focus=0)
    p.key("E", "buy 1", mode="shop", coins=3, result=18, notice=lambda t: "3 more" in t)
    p.shot("shop-denied")
    p.key("Escape", mode="field")
    p.key("Tab", mode="menu", focus=0)
    p.shot("menu")
    p.key("Down", "", mode="menu", focus=1)
    p.key("E", "equip 1 0", mode="menu", notice=lambda t: "returned" in t)
    p.key("E", "equip 1 1", mode="menu")
    p.key("Escape", mode="field")
    p.walk("Right Down*5 Left*2 Down")
    p.use(map="ford")
    p.walk("Down Left*14 Down*6 Left*3 Up")
    p.use(map="inn")
    p.walk("Left Up*4 Left")
    p.use(mode="talk", text=lambda t: "rested already" in t)
    p.shot("inn-rested")
    p.key("E", mode="field", coins=3)
    p.walk("Down*4 Right Down")
    p.use(map="ford")
    # Bell House, then the gate.
    p.walk("Right*3 Down*2 Right*3 Up")
    p.want[-1]["prompt"] = lambda t: "Bell House" in t
    p.use(map="west")
    p.walk("Up*3")
    p.use(mode="talk", text=lambda t: "Three short rings" in t)
    p.shot("boatman")
    p.read(2)
    p.walk("Down*3")
    p.use(map="ford")
    p.walk("Left*3 Up*8 Right*8")
    p.walk("Down")
    p.use(mode="talk", event=9, text=lambda t: "beacon is still dark" in t)
    p.read(1)
    p.walk("Up*7")
    p.want[-1]["prompt"] = lambda t: "Reedwood" in t
    p.shot("gate")
    p.use(map="wood")
    p.shot("forest")
    p.key("F5", mode="field", notice="Journey saved")
    p.walk("Down")
    p.use(map="ford")
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, required=True)
    app = parser.parse_args().app.resolve()
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), flush=True)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        call = compile_journey(root)
        plans = {profile: journey(call, profile) for profile in (1, 2)}
        (root/"2").mkdir()
        # Launch once first. Two first launches race on the engine's shader cache folder.
        play(app, root, ["Down"])
        with ThreadPoolExecutor(2) as pool:
            jobs = {n: pool.submit(play, app, root if n == 1 else root/"2", p.steps, n == 1) for n, p in plans.items()}
        (root/"2/fading-light-v2-2.field").rename(root/"fading-light-v2-2.field")
        for profile, p in plans.items():
            rows = jobs[profile].result()
            p.check(rows)
            slot = root/f"fading-light-v2-{profile}.field"
            saved = slot.read_bytes()
            at = next(i for i, r in enumerate(rows) if r["key"] == "F5")
            require(saved == b"FLIGHT02"+hashlib.sha256(saved[40:]).digest()+saved[40:]
                    and saved[40:].hex() == rows[at]["bytes"], "saved bytes")
            print(profile, len(rows), "keys from the title to Reedwood and back")
        # A fresh process continues each journey from its own row.
        for n, profile in enumerate((1, 2)):
            data = (root/f"fading-light-v2-{profile}.field").read_bytes()[40:].hex()
            row = play(app, root, ["Down"]*n+["E"])[-1]
            require((row["mode"], row["map"], row["bytes"]) == ("field", "wood", data), row)
        # Two saves offer Continue first. Returning to the title warns once about unsaved steps.
        rows = play(app, root, ["shot:continue", "E", "Up", "Tab", "Up", "Up", "E", "E"], True)
        require(rows[-2]["mode"] == "menu" and "unsaved" in rows[-2]["notice"] and rows[-1]["mode"] == "title", rows[-2:])

        # A tired party pays two coins, and one with a single coin sleeps free.
        for coins, left in ((12, 10), (1, 1)):
            blob = pack(field("inn", 4, 3, 3, 1), coins=coins, hp=(3, 8, 10, 4), charges=(0, 0, 0, 0))
            slot = root/"fading-light-v2-1.field"
            slot.write_bytes(b"FLIGHT02"+hashlib.sha256(blob).digest()+blob)
            steps = ["E", "E", "E", "shot:inn-%d" % coins, "Down", "E", "E", "E", "E"]
            rows = play(app, root, steps, True)
            require(rows[2]["mode"] == "inn" and rows[4]["mode"] == "field" and rows[4]["coins"] == coins, rows)
            call(f"load 1 {blob.hex()}")
            for command in ("step 2 0", "step 2 0", "rest"):
                row = call(command)
            require(rows[-1]["mode"] == "field" and rows[-1]["bytes"] == row["bytes"] and row["coins"] == left, rows[-1])

        # An older save upgrades, keeps its place and is never rewritten.
        for path_ in root.glob("fading-light-*"):
            path_.unlink()
        old = field("ford", 8, 7, 2, 1)
        legacy = b"FLIGHT01"+hashlib.sha256(old).digest()+old
        (root/"fading-light-v1-1.field").write_bytes(legacy)
        rows = play(app, root, ["E", "shot:upgraded", "F5"], True)
        require(rows[0]["bytes"] == pack(old).hex() and "upgraded" in rows[0]["notice"], rows[0])
        require((root/"fading-light-v1-1.field").read_bytes() == legacy
                and (root/"fading-light-v2-1.field").read_bytes()[40:] == pack(old), "legacy file")
        # A damaged new save must not silently fall back to older progress.
        (root/"fading-light-v2-1.field").write_bytes(b"FLIGHT02")
        row = play(app, root, ["E"])[-1]
        require(row["mode"] == "party", row)
        row = play(app, root, ["R"])[-1]
        require(row["mode"] == "title" and "could not be read" in row["notice"], row)
    print("CH01-06 packaged: both profiles played through, resumed, rested and upgraded offline")


if __name__ == "__main__":
    main()
