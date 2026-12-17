"""PH3-C03 Classic miss, atomic victory and one-time reward checks for #91."""

import ctypes as c
import hashlib
from pathlib import Path
import runpy
import shutil
import struct
import sys

from verify_passage import ROOT, record, report_case, require
from verify_training import check_replay, training_trace

CASE = "PH3-C03"
ORACLE = [sys.executable, "specs/phase-03/check.py", "--case", CASE, "--"]


def summit_trace():
    expected, events = training_trace()
    party = b"".join(struct.pack("<32s4I", *m) for m in (
        (b"Ira", 1, 12, 4, 0), (b"Neri", 7, 8, 4, 0),
        (b"Toma", 3, 10, 3, 0), (b"Vale", 4, 9, 2, 0)))
    for tick, actor in ((8, 0), (9, 1), (10, None), (10, None)):
        won = actor is None
        header = struct.pack("<10I", 8 if won else 9, 3, 1, 7, tick, 2,
                             2 if won else 1, 4, 5 if won else 0, 0)
        tail = struct.pack("<4I", 1, 0, int(won), 0)
        if not won:
            tail += struct.pack("<6I", actor, 2, 0, 0, 1, 4)
        expected.append(hashlib.sha256(header + party + tail).hexdigest())
    events.extend([[[24, 8, 1, 0]], [[17, 9, 0, 1]],
                   [[3, 10, 1, 4], [4, 10, 1, 0], [25, 10, 0, 1], [13, 10, 0, 5]], []])
    return expected, events


def check_spell_finish(adapter):
    # Save Neri's charge for the final hit to exercise the longest event batch.
    sys.path.insert(0, str(adapter.parent))
    module = runpy.run_path(str(adapter))
    session = module["Campaign"]()
    try:
        for op, args in (
            ("start", {"pack": "windward@1", "seed": 7, "profile": "Classic@1"}),
            ("claim_skiff", {}), ("sail", {}), ("promote", {"member": "Neri"}),
            ("equip", {"member": "Neri", "item": "rod"}), ("challenge", {}), ("wait", {}),
        ):
            require(session.step(op, args)[0]["code"] == "ok", f"{op} failed")
        before = session.canonical()
        row, events = session.step("attack", {"target": 2})
        require(row["code"] == "invalid_target" and not events and session.canonical() == before,
                "out-of-range attack mutated battle")
        row, events = session.step("attack", {"target": 1})
        require(events == [(3, 7, 1, 4)] and row["state"]["hp"] == [0, 4], "Ira's damage")
        command = module["BattleCommand"]
        cast = command(c.sizeof(command), 2, 1, 1)
        core, handle = session.core, session.handle
        require(core.crystal_dispatch_battle(handle, c.byref(cast)) == 0 and
                core.crystal_step(handle) == 0, "spell finish failed")
        event, count = module["SemanticEvent"], module["U32"]()
        result = core.crystal_poll_semantic_events(handle, (event * 4)(), 4, c.sizeof(event), c.byref(count))
        require(result == 8 and count.value == 5, "short buffer failed to preserve victory")
        require(session.drain() == [(23, 8, 1, 0), (3, 8, 1, 4), (4, 8, 1, 0),
                                    (25, 8, 0, 1), (13, 8, 0, 5)], "incomplete victory batch")
        battle = session.battle()
        require(not battle.target_count and not battle.active_slot and
                all(not t.id and not t.hp for t in battle.targets), "stale battle state")
        won = session.canonical()
        for _ in range(2):
            row, events = session.step("challenge", {})
            require(row["code"] == "cleared" and not events and session.canonical() == won and
                    row["state"]["coins"] == 5 and row["state"]["seal"], "duplicate reward")
    finally:
        session.close()
    print("Ira hit, spell finish, short buffer, cleared targets and repeated challenges passed")


def verify(checks, root):
    built = root / "native"
    adapter = built / "campaign-adapter"
    record(checks, "build summit adapter", ["make", f"BUILD_DIR={built}", str(adapter)])
    mac = sys.platform == "darwin"
    mutant = root / "double-pay"
    shutil.copytree(built, mutant)
    source = (ROOT / "core/src/crystal_core.c").read_text()
    guard = "if (core->windward.seal) return CRYSTAL_CLEARED;"
    require(source.count(guard) == 1, "missing clear guard")
    broken = mutant / "double.c"
    broken.write_text(source.replace(guard,
        "if (core->windward.seal) { core->party.coins += SPIRE_COINS; return CRYSTAL_CLEARED; }"))
    lib = mutant / ("libcrystal_core.dylib" if mac else "libcrystal_core.so")
    record(checks, "build duplicate reward mutant", [
        "cc", "-std=c99", "-fPIC", "-dynamiclib" if mac else "-shared",
        "-Icore/include", str(broken), "-o", str(lib)])
    record(checks, "duplicate reward detected", ORACLE + [str(mutant / adapter.name)], expected_exit=1,
           predicate=lambda r: r.stderr.startswith(f"{CASE} run 1: step 17 (challenge):")
           and '"coins":5' in r.stderr and '"coins":10' in r.stderr)
    offline = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"] if mac else []
    record(checks, "intact summit", offline + ORACLE + [str(adapter)],
           predicate=lambda r: "PH3-C03 adapter passed (17 steps)" in r.stdout)
    record(checks, "summit guards and replay",
           offline + [sys.executable, "-B", str(Path(__file__).resolve()), str(adapter)])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        check_spell_finish(Path(sys.argv[1]))
        check_replay(Path(sys.argv[1]), CASE, summit_trace())
    else:
        report_case(CASE, 91, verify)
