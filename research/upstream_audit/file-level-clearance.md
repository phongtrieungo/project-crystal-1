# File-level clearance for the pinned FF1-recomp core

[Work issue #37](https://github.com/phongtrieungo/project-crystal-1/issues/37) · [ADR-001](../../docs/adr/README.md#adr-001--reuse-ff1-recomp-conditionally) · [Prior provenance audit](source-provenance.md)

Project Crystal baseline `5393ecbfae78b23c1eb62d35f3f7bb9649c1d5f5`. Candidate [elripalda/ff1-recomp at `0363a853f594625bbb5832f355f6f422e72f05f5`](https://github.com/elripalda/ff1-recomp/tree/0363a853f594625bbb5832f355f6f422e72f05f5). The proposed reuse allowlist is empty. The files below are the inventory for a clearance decision. #30 remains blocked.

## Source lineage

The candidate's recorded history starts with a root import at [`6aa7bb7`](https://github.com/elripalda/ff1-recomp/commit/6aa7bb7). No Git submodule identifies the disassembly input. The [extractor](https://github.com/elripalda/ff1-recomp/blob/0363a853f594625bbb5832f355f6f422e72f05f5/tools/extract_data.py#L23) calls the neighboring directory the FF1Disassembly root. The [port plan](https://github.com/elripalda/ff1-recomp/blob/0363a853f594625bbb5832f355f6f422e72f05f5/PLAN.md) and source and header comments cite banks and routines. Searches of current and initial trees, reachable history, and indexed upstream issues and PRs found no attribution to a specific disassembly repository and input revision. The two comparison repositories in audit #4 remain unconfirmed. Confidence is high for the inspected tree and build inputs. The origin of the disassembly remains unresolved.

The candidate's [root MIT notice](https://github.com/elripalda/ff1-recomp/blob/0363a853f594625bbb5832f355f6f422e72f05f5/LICENSE) first appears in [`d903e51`](https://github.com/elripalda/ff1-recomp/commit/d903e51). Carry it for any applicable authorized reuse. The notice and repository history provide no file-level evidence for the disassembly input, derived layouts and hardcoded tables. PROV-002 found the root notice missing from a synthetic package. Any later packaging verification must compare the actual manifest and notices with the approved allowlist.

## File inventory and proposed dispositions

The pinned [CMake recipe](https://github.com/elripalda/ff1-recomp/blob/0363a853f594625bbb5832f355f6f422e72f05f5/CMakeLists.txt) declares 35 translation units for `ff1core`. Apple Clang reported 72 project headers reached by those units. This is the dependency set for the current target on the observed platform. It includes presentation and audio sources linked into that target. The minimum set after a refactor remains to be measured.

| Paths | Evidence and proposed disposition |
|---|---|
| All source files and headers listed below | Hold. Root MIT notice recorded. The available material leaves source lineage and redistribution basis unresolved for this reuse decision. |
| `src/rom_layout.h`, `src/romdata.c`, `src/romdata_storage.c` and the listed `data/generated/` headers | Hold. Examine layouts, definitions, constants and table provenance file by file. Audit #4 identified a hardcoded 64-color palette in `data/generated/palette_data.h`. Its origin remains unresolved. |
| `CMakeLists.txt` and `LICENSE` | Use the build recipe and notice as evidence. Any later plan to copy the recipe belongs in the path review. Retain applicable notices if reuse is authorized. |
| `tests/test_main.c` | Hold. This is the upstream logic test's only additional project path beyond the dependency set below. The test references the disassembly and its full execution uses the private ROM. Project Crystal public verification uses cleared synthetic fixtures. |
| `src/SDL3/**` | Exclude from this case. None appeared in the core dependency scan. PROV-001 traced the 98 bundled Windows MinGW paths to SDL 3.4.14 and recorded the vendor notice separately. |
| Other upstream tests, LÖVE, screenshots, extraction and packaging tools, unreferenced generated headers | Exclude from the current proposed scope. Keep reference checkouts, ROMs and decoded content outside the repository. |

### ARM64 core paths on hold

Core translation units (35).

- `src/apu.c`
- `src/battle.c`
- `src/battle_draw.c`
- `src/btl_core.c`
- `src/ff1core.c`
- `src/game.c`
- `src/intro.c`
- `src/lineup.c`
- `src/mapobj.c`
- `src/menu.c`
- `src/minigame.c`
- `src/minimap.c`
- `src/music.c`
- `src/overworld_map.c`
- `src/party.c`
- `src/ppu.c`
- `src/ptygen.c`
- `src/render_overworld.c`
- `src/render_sm.c`
- `src/rng.c`
- `src/rom.c`
- `src/romdata.c`
- `src/romdata_storage.c`
- `src/save.c`
- `src/screen_fx.c`
- `src/sfx.c`
- `src/shop.c`
- `src/sm_map.c`
- `src/story.c`
- `src/talk.c`
- `src/text.c`
- `src/title.c`
- `src/ui.c`
- `src/view3d_battle.c`
- `src/view3d_world.c`

Core headers (72).

- `data/generated/armor_data.h`
- `data/generated/battle_backdrops.h`
- `data/generated/battle_domains.h`
- `data/generated/battle_formations.h`
- `data/generated/battle_messages.h`
- `data/generated/battle_palettes.h`
- `data/generated/battle_sfx_data.h`
- `data/generated/battle_ui.h`
- `data/generated/chr_data.h`
- `data/generated/class_starting_stats.h`
- `data/generated/constants.h`
- `data/generated/encounter_data.h`
- `data/generated/enemy_ai.h`
- `data/generated/enemy_data.h`
- `data/generated/enemy_names.h`
- `data/generated/fiend_tsa.h`
- `data/generated/game_flags_init.h`
- `data/generated/level_up_data.h`
- `data/generated/magic_data.h`
- `data/generated/map_data.h`
- `data/generated/mapobj_data.h`
- `data/generated/menu_data.h`
- `data/generated/minimap_data.h`
- `data/generated/music_data.h`
- `data/generated/ow_objects.h`
- `data/generated/palette_data.h`
- `data/generated/rng_table.h`
- `data/generated/rom_banks.h`
- `data/generated/shop_data.h`
- `data/generated/story_data.h`
- `data/generated/tables_decl.h`
- `data/generated/teleport_data.h`
- `data/generated/text_data.h`
- `data/generated/treasure_data.h`
- `data/generated/types.h`
- `data/generated/weapon_data.h`
- `src/apu.h`
- `src/battle.h`
- `src/battle_internal.h`
- `src/btl_core.h`
- `src/config.h`
- `src/ff1core.h`
- `src/game.h`
- `src/input.h`
- `src/intro.h`
- `src/lineup.h`
- `src/mapobj.h`
- `src/menu.h`
- `src/minigame.h`
- `src/minimap.h`
- `src/music.h`
- `src/overworld_map.h`
- `src/party.h`
- `src/ppu.h`
- `src/ptygen.h`
- `src/render_overworld.h`
- `src/render_sm.h`
- `src/rng.h`
- `src/rom.h`
- `src/rom_layout.h`
- `src/romdata.h`
- `src/save.h`
- `src/screen_fx.h`
- `src/sfx.h`
- `src/shop.h`
- `src/sm_map.h`
- `src/story.h`
- `src/talk.h`
- `src/text.h`
- `src/title.h`
- `src/ui.h`
- `src/view3d.h`

## Verification and handoff

On macOS 27.2.1 arm64, Apple Clang 21.0.0 and Python 3.15.2, exported the pinned `CMakeLists.txt`, `src/`, `data/generated/` and `tests/` outside the repository with `git archive`. Read `ROMDATA_SOURCES` and `SOURCES`, applied the `CORE_SOURCES` removal list and added the explicit `ff1core` inputs. For each resulting translation unit, ran `clang -std=c99 -MM -Isrc -Idata/generated -Isrc/SDL3/include <source-path>` from the export directory. Normalized relative paths, excluded absolute SDK paths and deduplicated. Repeated the dependency scan for the `ff1-tests` target. Expected a project-local list with no vendor SDL includes. Observed 35 source paths, 72 project headers, no SDL includes and one additional upstream logic test source. The scan resolves active includes for this target configuration. It does not build or link the target. CMake was unavailable in this environment.

For the public lineage check, used `git ls-tree -r` for submodules, `git grep` for repository names and URL patterns on the pinned tree and root import, and `git log -G` over the candidate's reachable history for disassembly URLs and named repository owners. GitHub issue and PR searches for “disassembly” in both the fork and parent returned no indexed results. No private reference inputs or ROMs were used.

The maintainer still needs an attributable lineage record identifying the exact repository and revision and the documented basis for any selected paths. A focused inquiry to the upstream author could request those identifiers, the origin of generated headers and hardcoded values, and any file-specific notices or permissions. If an essential path stays unresolved, return to the maintainer before refactoring. Keep #37 open for the missing evidence and the recorded path dispositions.
