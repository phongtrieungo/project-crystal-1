# Lantern Ford HD-2D presentation

[P08 · #63](https://github.com/phongtrieungo/project-crystal-1/issues/63) delivers the original Lantern Ford HD-2D town and battle views under [PH2-P08](../../specs/phase-02/README.md) and the accepted macOS ARM64 frontend disposition in [ADR-002](../adr/README.md#adr-002--godot-as-frontend) and [ADR-017](../adr/README.md#adr-017--typed-gdscript-frontend).

## Presentation boundary and scene design

The frontend pairs a thin ARM64 C GDExtension (`frontend/extension/crystal_bridge.c`, `frontend/extension/crystal_gdextension.c`) with a typed GDScript Godot 4.6.1 Compatibility project (`frontend/godot/main.gd`, `frontend/godot/tile_map.json`). Every gameplay intent dispatches through the public Crystal C ABI (`core/include/crystal_core.h`), and the 3D scene renders only the returned authoritative snapshots and semantic events.

- **Town view:** Orthographic camera (~45° rotation, ~38° elevation) framing the cobblestone square (`town:0,0`, `town:1,0`), stone shop building with a warm amber glowing doorway (`shop:0,0`), lantern posts, Keeper and Vendor pixel-art billboards (`TEXTURE_FILTER_NEAREST`, `BILLBOARD_ENABLED`, grounded contact shadows), trail, river and bridge.
- **Battle view:** Switches to the dedicated 3D battle arena when an encounter is active, displaying the Mote/Wisp/Guardian target billboard with a floor target ring on the left and all four party members (Ira, Neri, Toma, Vale) with an active-turn highlight pad on the right.
- **Settings and input:** Quality (`standard` vs `low`, toggling shadows, fog, glow and daytime lantern lights), reduced motion (`full` vs `reduced`, disabling sprite bobbing and lantern flicker), lighting (`daylight` vs `night`), and HUD text scaling (`1.0x`, `1.25x`, `1.5x`) mutate rendering nodes only and never alter core collision, targeting or RNG. Keyboard controls map `W/A/S/D` or arrows to movement, `E`/`Enter` to interact, `Space`/`1`–`4` to battle actions, and `Q`/`M`/`L`/`+`/`-` to presentation controls.

## Verification

Run `python3 tests/phase-02/verify_presentation.py --godot /path/to/Godot` (or `make GODOT=/path/to/Godot phase02-presentation-check`) on Apple Silicon macOS with pinned Godot `4.6.1.stable.official.14d19694e`. The verifier:

1. Dumps `gdextension_interface.h` and `extension_api.json` from the pinned editor, confirms `float_64` `String`/`StringName` ABI sizes (8 bytes), and compiles `libcrystal_frontend.dylib` with `-std=c99 -Wall -Wextra -Werror`.
2. Runs the bounded editor scan (`--headless --editor --quit-after 120`) to verify clean extension registration.
3. Injects a deliberate renderer-dependent battle fault under `motion == "reduced"` and confirms `specs/phase-02/check.py --case PH2-P08` exits `1` at `step 29 (attack)`.
4. Runs `specs/phase-02/check.py --case PH2-P08` against the intact Godot presentation adapter across two fresh processes with socket access denied, verifying identical collision and combat results under both `standard/full` and `low/reduced` visual profiles.
5. Launches a rendered 1280×720 Compatibility window driven by `InputEventKey` events and captures five PNGs (`town_daylight_standard.png`, `town_night_standard.png`, `town_daylight_reduced.png`, `battle_daylight_standard.png`, `battle_night_reduced.png`), confirming doorway, Keeper, party, battle target and scaled HUD readability in daylight and at night.

Coverage is scoped to the macOS ARM64 prototype with original placeholder assets. Final art, notarized release packaging, non-macOS desktop platforms and browser gameplay saves remain separate.
