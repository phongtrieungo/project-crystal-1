"""CH01-06 native rules for the party, purse, equipment, inn and save upgrades."""
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_field import ROOT, DIR, field, generate, require

HEROES = [("Ira", 1, 12, 4, 0), ("Neri", 2, 8, 2, 1), ("Toma", 3, 10, 3, 0), ("Vale", 4, 9, 2, 0)]


def compile_journey(tmp, replace=None):
    generate(tmp)
    core = (ROOT/"core/src/crystal_journey.c").read_text()
    if replace:
        require(core.count(replace[0]) == 1, "missing mutation site")
        core = core.replace(*replace)
    source = tmp/"journey.c"
    source.write_text(core)
    lib = tmp/f"journey-{'fault' if replace else 'clean'}.dylib"
    subprocess.run(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wpedantic", "-fsanitize=undefined",
                    "-fno-sanitize-recover=undefined", "-Icore/include", "-I"+str(tmp), "-fPIC",
                    "-dynamiclib" if sys.platform == "darwin" else "-shared", "core/src/crystal_field.c",
                    source, "frontend/extension/journey_bridge.c", "-o", lib], cwd=ROOT, check=True)
    dispatch = ctypes.CDLL(str(lib)).crystal_frontend_dispatch_line
    dispatch.argtypes, dispatch.restype = [ctypes.c_char_p], ctypes.c_char_p
    return lambda line: json.loads(dispatch(line.encode()))


def pack(blob, coins=12, tonics=1, guards=0, order=(0, 1, 2, 3), worn=(0,)*4, hp=None, charges=None, names=None):
    """Independent writer for the documented layout."""
    out = b"FLJ1\1\0\0\0" + blob + coins.to_bytes(4, "little") + bytes([tonics, guards, 0, 0])
    for i, hero in enumerate(order):
        name = (names[i] if names else HEROES[hero][0]).encode()
        out += bytes([hero, worn[i], hp[i] if hp else HEROES[hero][2],
                      charges[i] if charges else HEROES[hero][4]]) + name.ljust(24, b"\0")
    return out


def begin(call, profile, order, names):
    return call(f"begin {profile} {''.join(map(str, order))} " + b"".join(n.encode().ljust(24, b"\0") for n in names).hex())


def check(call):
    def load(blob, profile=1, want=0):
        row = call(f"load {profile} {blob.hex()}")
        require(row["status"] == want, (want, row["status"], blob.hex()))
        return row

    def denied(command, prior, code):
        row = call(command)
        require((row["status"], row["event"], row["bytes"]) == (code, 0, prior["bytes"]), (command, code, row))

    def done(command, event):
        before = call("equip 9 0")["tick"]
        row = call(command)
        require((row["status"], row["event"], row["tick"]) == (0, event, before+1), (command, row))
        return row

    for profile in (1, 2):
        row = call(f"start {profile}")
        require(row["bytes"] == pack(bytes.fromhex(row["field"])).hex(), row)
        require([(m["name"], m["class"], m["hp"], m["power"], m["charges"]) for m in row["party"]] == HEROES, row["party"])
        # Rename and reorder. Each hero keeps the same class.
        names = ["Åsa", "Rook", "Toma", "O'Neil"]
        row = begin(call, profile, (3, 0, 2, 1), names)
        require(row["status"] == 0 and [m["name"] for m in row["party"]] == names
                and [m["class"] for m in row["party"]] == [4, 1, 3, 2], row)
        for order, bad in (((0, 0, 2, 3), "Ira"), ((0, 1, 2, 3), ""), ((0, 1, 2, 3), " Ira"),
                           ((0, 1, 2, 3), 'I"ra'), ((0, 1, 2, 3), "I\nra"), ((0, 1, 2, 3), "I"*24)):
            line = f"begin {profile} {''.join(map(str, order))} " + b"".join(
                n.encode()[:24].ljust(24, b"\0") for n in (bad, "B", "C", "D")).hex()
            denied(line, row, 15)

        # Outfitter: preview prices from the purse, then a denied purchase changes nothing.
        shop = pack(field("shop", 6, 2, 3, 1, profile))
        load(shop, profile)
        row = done("buy 1", 10)
        require((row["coins"], row["guards"], row["tonics"]) == (6, 1, 1), row)
        row = done("buy 2", 10)
        require((row["coins"], row["guards"], row["tonics"]) == (3, 1, 2), row)
        denied("buy 1", row, 18)
        denied("buy 3", row, 19)
        denied("equip 4 1", row, 21)
        denied("equip 0 0", row, 19)
        row = done("equip 2 1", 11)
        require(row["guards"] == 0 and [m["guard"] for m in row["party"]] == [0, 0, 1, 0], row)
        denied("equip 2 1", row, 25)
        denied("equip 0 1", row, 19)
        kept = row["bytes"]
        require(load(bytes.fromhex(kept), profile)["bytes"] == kept, "round trip")
        row = done("equip 2 0", 12)
        row = done("buy 2", 10)
        require(row["coins"] == 0, row)
        denied("buy 2", row, 18)
        load(pack(field("shop", 6, 2, 1, 1, profile)), profile)
        denied("buy 1", call("equip 9 0"), 17)  # Turned away from the merchant.

        # Inn: paid, free when poor, and no charge for a rested party.
        inn = field("inn", 4, 3, 3, 1, profile)
        row = load(pack(inn), profile)
        denied("rest", row, 28)
        for coins, left in ((12, 10), (2, 0), (1, 1), (0, 0)):
            load(pack(inn, coins=coins, hp=(1, 8, 5, 9), charges=(0, 0, 0, 0)), profile)
            row = done("rest", 13)
            require(row["coins"] == left and row["rested"] == 1
                    and all((m["hp"], m["charges"]) == (m["max_hp"], m["max_charges"]) for m in row["party"]), row)
        denied("buy 1", row, 17)
        denied("rest", load(pack(field("hall", 5, 4, 0, 1, profile), hp=(1, 8, 10, 9)), profile), 17)

        # Sen gives one pass. Every later talk and each resident only answers.
        load(pack(field("hall", 5, 4, 0, 0, profile)), profile)
        require(done("step 2 0", 4)["flags"] == 1, "pass")
        row = done("step 2 0", 8)
        require(row["flags"] == 1 and row["coins"] == 12, row)
        for room, x, y, face in (("shop", 6, 2, 3), ("inn", 4, 3, 3), ("west", 5, 4, 0), ("east", 5, 4, 0)):
            load(pack(field(room, x, y, face, 0, profile)), profile)
            require(done("step 2 0", 8)["flags"] == 0, room)
        load(pack(field("ford", 15, 10, 0, 0, profile)), profile)
        done("step 2 0", 9)
        denied("step 2 0" if call("step 1 1")["status"] else "step 2 0", call("equip 9 0"), 17)

        # Encounter contact blocks menus and cannot be restored.
        load(pack(field("wood", 13, 17, 0, 1, profile)), profile)
        row = call("step 0 0")
        require(row["contact"] == 1, row)
        denied("equip 0 1", row, 6)
        denied("rest", row, 6)
        load(bytes.fromhex(row["bytes"]), profile, 10)

        # A version 1 field save keeps place and progress and gains the opening party.
        for old in (field("ford", 8, 7, 2, 1, profile), field("wood", 25, 12, 1, 31, profile)):
            row = call(f"load {profile} {old.hex()}")
            require((row["status"], row["event"], row["bytes"]) == (0, 14, pack(old).hex()), row)
        good = call("equip 9 0")
        base = field("ford", 15, 11, 0, 0, profile)
        whole = pack(base)
        cases = [(whole[:-1], 12), (whole+b"\0", 10), (b"FLJ2"+whole[4:], 12), (b"FLJ1\2"+whole[5:], 11),
                 (b"CRYSTAL1"+whole[8:], 12), (pack(field("ford", 15, 11, 0, 0, 3-profile)), 13),
                 (pack(base, coins=13), 10), (pack(base, coins=12, tonics=2), 10), (pack(base, coins=7, guards=1), 10),
                 (pack(base, tonics=0), 10), (pack(base, order=(0, 0, 2, 3)), 10), (pack(base, hp=(13, 8, 10, 9)), 10),
                 (pack(base, hp=(0, 8, 10, 9)), 10), (pack(base, charges=(1, 1, 0, 0)), 10),
                 (pack(base, names=["", "a", "b", "c"]), 10), (whole[:46]+b"\1"+whole[47:], 10)]
        for blob, code in cases:
            denied(f"load {profile} {blob.hex()}", good, code)
        denied(f"load {profile} zz", good, 10)
    return True


def main():
    print(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), flush=True)
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        faulty = compile_journey(tmp, ("if (view.coins < price) return CRYSTAL_INSUFFICIENT_FUNDS;",
                                       "if (view.coins < price) { journey->bytes[COINS] = 0; return CRYSTAL_INSUFFICIENT_FUNDS; }"))
        try:
            check(faulty)
        except RuntimeError as error:
            require("buy 1" in str(error), error)
            print("Rejected a build that empties the purse on a denied purchase")
        else:
            raise RuntimeError("missed a charged refusal")
        check(compile_journey(tmp))
    print("CH01-06 native: both profiles passed party, prices, equipment, inn, talk and save upgrades")


if __name__ == "__main__":
    main()
