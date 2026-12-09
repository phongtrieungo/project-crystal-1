# Project Crystal · Phase 02 HD-2D Frontend

Original Lantern Ford town and battle presentation built with pinned Godot `4.6.1.stable.official.14d19694e` (`gl_compatibility`), typed GDScript (`frontend/godot/main.gd`), and a thin ARM64 C GDExtension (`frontend/extension/`) calling the authoritative public C ABI (`core/include/crystal_core.h`).

## Architecture boundary

- **Core owns gameplay (ADR-003, ADR-005, ADR-016):** Collision, map transitions, encounters, combat resolution, RNG and quest state execute exclusively in `core/src/crystal_core.c`.
- **Thin C GDExtension (`frontend/extension/`):** `crystal_bridge.c` and `crystal_gdextension.c` expose `CrystalFrontendBridge.dispatch_line(line: String) -> String` over the public C ABI with zero duplicated rules.
- **Typed GDScript HD-2D views (`frontend/godot/`):** `tile_map.json` maps semantic Lantern Ford places to 3D coordinates for rendering only. `main.gd` builds original procedural 3D town and battle scenes with nearest-neighbor pixel-art billboards, orthographic cameras (~45° azimuth, ~38° elevation), daylight/night lighting, quality (`standard`/`low`), reduced motion (`full`/`reduced`), and scalable HUD text (`1.0x`, `1.25x`, `1.5x`).

## Keyboard controls

- `W/A/S/D` or Arrow keys: move
- `E` / `Enter`: interact (Keeper / Vendor)
- `Space` / `1`: physical attack · `2`: cast · `3`: tonic · `4`: flee
- `Q`: toggle quality (`standard` / `low`)
- `M`: toggle motion (`full` / `reduced`)
- `L`: toggle lighting (`daylight` / `night`)
- `+` / `-`: scale HUD text

## Verification

Run the machine-verifiable PH2-P08 suite with the pinned Godot 4.6.1 executable (kept outside the repository):

```sh
python3 tests/phase-02/verify_presentation.py --godot /path/to/Godot --capture-dir /tmp/crystal-p08-captures
```

Or via `Makefile`:

```sh
make GODOT=/path/to/Godot phase02-presentation-check
```
