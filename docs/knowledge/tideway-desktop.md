# Tideway desktop playtest

[PH3-R04 #97](https://github.com/phongtrieungo/project-crystal-1/issues/97) · [Campaign #25](https://github.com/phongtrieungo/project-crystal-1/issues/25) · [Regional contract](../../specs/phase-03/tideway.md) · [ADR-002](../adr/README.md#adr-002--godot-as-frontend)

The maintainer extended the pinned Godot Compatibility and typed GDScript prototype to Phase 03 on Apple Silicon. The local ad-hoc signed app uses original procedural dioramas, pixel sprites and a menu for the one-tile regional maps. The public C ABI resolves all actions. The [bridge](../../frontend/extension/tideway_bridge.c) drains ordered events, reads semantic snapshots and transports canonical bytes. The [client](../../frontend/tideway/tideway.gd) keeps a checksummed V10 slot and previous copy per profile under Godot's Tideway user directory. Load validates a fresh core before replacing the live party. Use field saves outside combat. The V11 battle trace is replay-only.

## Build and play offline

From a clean tracked checkout on Apple Silicon, use the Godot 4.6.1 stable official editor, its matching macOS export template, Apple command line tools and Python 3. Supply the editor executable and the template archive from the matching export templates. No private input is needed.

```sh
export GODOT=/path/to/Godot.app/Contents/MacOS/Godot
export TEMPLATE=/path/to/templates/macos.zip
python3 -B tools/build_tideway.py --godot "$GODOT" --template "$TEMPLATE"
open build/tideway/Tideway.app
```

Choose Classic or Enhanced. Follow the gold objective. Take the pass, visit Echo Cave through Reedwood and claim the skiff at Kite Harbor. Visit Ash Island and Moon Island for the ember and pearl. At Storm Spire promote Neri, equip the rod and challenge the guards. Cast on Guard II and strike the living guard. Classic loses a turn on a fallen target. Enhanced redirects that strike. After victory, sail to Reef Island for the optional shrine or continue to Dawn Beacon. Light the beacon and return to the title for another journey.

| Action | Keyboard | Controller |
|---|---|---|
| Select and confirm | Up, Down, Enter | D-pad up/down, A |
| Save or reload active profile | F5, F9 | X, Y |
| Toggle reduced motion and lower effects | Q | Left shoulder |
| Toggle larger text | T | Right shoulder |
| Title or return to live session | Escape | Start |

On a Mac with media keys, hold Fn for F5 and F9. Resume from the title after quitting. Starting a new journey leaves the old slot intact until the next save.

## Verification

```sh
make phase01-check phase02-integrated-check build/phase-01/campaign-adapter
python3 specs/phase-03/regions.py
python3 specs/phase-03/check.py --suite all -- "$PWD/build/phase-01/campaign-adapter"
python3 -B tests/phase-02/verify_presentation.py --godot "$GODOT"
python3 -B tests/phase-03/verify_desktop.py
```

The [desktop verifier](../../tests/phase-03/verify_desktop.py) takes adapter traces for A01–A04, checks the public expectations, and compares status, canonical SHA-256 and ordered events. The packaged input driver navigates the same menu as a player using injected keyboard events in standard mode and controller button events in reduced mode with enlarged text. Rendered journeys use different frame pacing. Each crosses the ending and starts again. Screenshots under `build/tideway/captures` support visual inspection at 1280 × 720. A separate pass launches the same executable with headless display after each save, using temporary isolated slots. Each child must observe denial of the native socket or loopback bind. A missing menu action and a dropped event must fail with the earliest divergent step.

The initial ending menu could not inspect the lit beacon a second time. The corrected menu exposes that interaction and the core returns finished. The [issue](https://github.com/phongtrieungo/project-crystal-1/issues/97) records the tested revision, hardware and results. Automated input does not establish physical controller compatibility. The host template is universal but the extension is ARM64 only. Intel Macs, distribution signing, notarization, final art, private comparison and other platforms remain outside this prototype.
