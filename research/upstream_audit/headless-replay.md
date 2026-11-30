# Headless state access and deterministic replay audit

**Scope.** Phase 0 work issue [#2](https://github.com/phongtrieungo/project-crystal-1/issues/2). Candidate `0363a853f594625bbb5832f355f6f422e72f05f5`, the revision from [issue #1](apple-silicon-build.md). Tested on the same ARM64 Mac with the core-only linker adjustment documented there. This experiment used the supplied private reference and shipped no assets. [Pinned source](https://github.com/elripalda/ff1-recomp/tree/0363a853f594625bbb5832f355f6f422e72f05f5)

| Probe | Observed outcome |
|---|---|
| Headless lifecycle | **Pass for one process per run.** Loaded, initialized, stepped and quit the shared core. The probe never called `ff1_draw` or `ff1_audio`. The core can generate PCM in memory while stepping. Both Mach-O arm64 artifacts linked only to the core and/or libSystem, with no SDL or device framework dependency. |
| Semantic state | **Pass via internal symbols.** Observed entrance request at tick 60, standard map ID 8 at tick 114, battle start at 240, first recorded player fight reducing enemy HP at 928, and victory result 1 at exit tick 2784. Test hooks stage the entrance and formation. The battle advances via frame inputs. |
| Fixed-input repeatability | **Pass for the sampled state.** Two fresh processes with RNG counters `17,128,33,41` and identical commands produced 2,786 equal per-row hashes. A fresh process continuing from the initial overworld SRAM checkpoint matched every row after applying the same counters explicitly. |
| Native SRAM replay | **Fail as a deterministic checkpoint.** A fresh process restored the save but observed RNG counters `0,0,0,0` before injection. The first difference was the checkpoint at tick -1, in all four RNG fields. The first difference outside RNG was battle start at tick 240, including enemy slot presence and HP. The first fight reducing enemy HP moved to tick 555 and battle exit to tick 2432. |

## State and event sources

Rows are decimal CSV in this order. The probe hashes the chosen fields and stable event labels. It excludes pointers, C struct padding, framebuffer and audio samples.

| Fields | Pinned upstream source |
|---|---|
| Tick, input mask, event label | Probe-owned counter and labels. The entrance and battle-start labels delimit debug requests. Map entry and battle exit come from state transitions. Fight action requires a pending player attack and a decrease in total present enemy HP. |
| Top-level state, map mode and ID, party tile, frame counter | `g_ctx.state`, `g_ctx.mode`, `SM_GetMapId()` on standard maps (otherwise -1), `g_ctx.player.tile_x/y`, `g_ctx.framecounter`. See `src/game.h`, `src/sm_map.c` and `src/ff1core.c`. |
| Four RNG bytes | `Rng_GetState` in `src/rng.c`, ordered step, step sign, formation counter, battle counter. |
| Four characters | `g_ctx.save.characters[i]`, ordered class, current HP and ailments, from `data/generated/types.h`. |
| Battle fields while active | `g_btl` in `src/battle.c` and `src/battle_internal.h`. Formation, phase, pending action kind, attacker and target, then each enemy slot's presence, ID, HP and fled flag in slot order. The exit row appends the result. |

**Integration gap.** `ff1core.h` exposes a singleton frame loop and renderer-facing views. This probe reads revision-specific globals and infers transitions itself. The pinned public header has no stable semantic snapshot or event-polling interface. `Game_Save` and `Game_Start` persist and restore cartridge SRAM and overworld position. They do not serialize the live battle, input-edge state or generator globals. The experiment uses fresh processes, a boot-time overworld checkpoint and one route. Mid-session snapshot restore, same-process isolation, renderer-cadence independence and cross-platform determinism remain unverified. For adoption review, evaluate a semantic adapter and a versioned checkpoint that captures RNG and other required transient state under ADR-003, ADR-005, ADR-006 and ADR-012. [Decision records](../../docs/adr/README.md)

## Reproduce

Set `CANDIDATE` to the absolute path of the private pinned checkout with the [core-only build](apple-silicon-build.md), and `FF1_ROM` to the local supported reference. Run from the root of Project Crystal. The probe fails unless it observes map entry, an actual HP-reducing player attack and battle exit.

```sh
RUN="$(mktemp -d)"
clang -arch arm64 -std=c99 -Wall -Wextra -Werror \
  -I "$CANDIDATE/src" -I "$CANDIDATE/data/generated" \
  research/upstream_audit/probes/headless-replay.c \
  "$CANDIDATE/build-core-probe/ff1core.dylib" \
  -Wl,-rpath,"$CANDIDATE/build-core-probe" -o "$RUN/headless"
(
  set -e
  cd "$RUN"
  ./headless fresh "$FF1_ROM" fresh-a.sav > fresh-a.raw
  ./headless fresh "$FF1_ROM" fresh-b.sav > fresh-b.raw
  ./headless restore "$FF1_ROM" fresh-a.sav > restore.raw
  ./headless restore-unseeded "$FF1_ROM" fresh-a.sav > restore-unseeded.raw
  for run in fresh-a fresh-b restore restore-unseeded; do
    awk '/^-?[0-9]+,/' "$run.raw" > "$run.csv"
  done
  shasum -a 256 ./*.csv
  cmp fresh-a.csv fresh-b.csv
  cmp fresh-a.csv restore.csv
)
```

The SHA-256 of the three matching CSVs was `a1b4b3e73df6ffaecd1387316cea979cf0ba80cb01f0c13ae388eafb22a06c86`. The unseeded CSV had 2,434 rows and SHA-256 `9cf18a1c3068cab10ef731c8eb1183401a28247fa9bac23460e3cddabbb752eb`.

| Tick | Event | SHA-256 of matching CSV row, including newline |
|---:|---|---|
| -1 | checkpoint | `f764628b9db532989e343292b392a517e23524469cadc4830f7b9c2dce2592de` |
| 114 | map-entered | `a718c09704ff2f01af921e4e0020c5fef80102281601238af0a9498ba9fc4316` |
| 240 | battle-start | `d900799805756fb36eb5082d7f2d31265e20b8f43092805f9adcb50959c47d49` |
| 928 | fight-action | `694f04346dc49483ac514d9f65fcdc15175c998dd9453d95bc0ce7363c52e81e` |
| 2784 | battle-exit | `fed0884392ed4bcc01c9a0dd1aa58b6c1c70ed147ace52e9ab1a47f68ce485be` |

The unseeded checkpoint row hash was `520abe819961fc0576bdaa26986dfeed3f1b0b1a3216e64a2b9a2f82d6be1b04`. To locate differences, compare rows in order, first with all fields and then omitting columns 10–13. Keep the private save and raw traces out of Git.
