# Chapter 01 field playtest

[CH01-05 #198](https://github.com/phongtrieungo/project-crystal-1/issues/198) builds on [the approved maps](../../specs/chapter-01/maps.md) at `e7b5da82138743a0149285fe20d99ac6dac0fcb1`. See the linked PR on #198 for the tested revision, results and review. Use original map data and synthetic checkpoints only.

## Try the movement route

Use the pinned [Mac tools](tideway-desktop.md) on Apple Silicon. Set GODOT to the executable and TEMPLATE to the matching macos.zip. From the repository root run

```sh
python3 -B specs/chapter-01/check.py --case CH01-05
python3 -B tests/chapter-01/verify_field.py
python3 -B tools/build_tideway.py --chapter --godot "$GODOT" --template "$TEMPLATE"
python3 -B tests/chapter-01/verify_field.py --app build/chapter-01/FadingLight.app/Contents/MacOS/FadingLight
open build/chapter-01/FadingLight.app
```

Allow 2–3 minutes. Use arrows or WASD to walk, Shift with a direction to face and E to interact. From the starting tile tap left twice, up twice, left five times and up twice. Enter Keeper’s Hall with E. Walk up three tiles and talk to Sen. Turn south with Shift + Down, save with F5, quit and reopen. F9 should restore the same party facing south. Use Fn if needed. Walk down three tiles and press E. Back in Lantern Ford, move down twice, right six times, up eight and right once. Turn north and use the gate. Check whether the camera makes it easy to find both doors. Keys 1 and 2 start fresh Classic and Enhanced sessions, discarding unsaved changes. Load after selecting the profile.

The first prowler stops the party. Escape retreats. Combat, the full opening, party setup and final art belong to later work. This movement check precedes [PT-01](../../specs/chapter-01/README.md). Later maps are exercised with staged flags only.

## Runtime contract

[Generation](../../tools/field_maps.py) validates the same manifest for C and Godot. The [field API](../../core/include/crystal_field.h) advances one tick and emits one event on success. A blocked move or denied gate leaves all bytes unchanged. Turn separately to face a door from its landing. Confirm places the four members together at the opposite landing facing away from the threshold. Each step advances the trail. The orthographic camera follows the leader at 45° yaw and 40° elevation, snaps across maps and pads near edges to keep the leader clear of the HUD. Camera interpolation is presentation only.

The canonical 32 bytes contain `FLD1`, little-endian uint32 schema 1, then one byte each for profile, map index in the fixed MAPS list, flags, NESW facing and contact. Bits 0–5 represent pass, prowler cleared, left and right mirrors, victory and restoration. Bytes 16–23 hold four xy pairs, 24–27 the little-endian tick. All gaps are zero. Restore checks map access, walkable contiguous positions, flag prerequisites and profile before replacing state. Contact cannot be saved or restored. Future combat, inventory and quest state require a versioned extension.

Each `user://fading-light-v1-<profile>.field` holds `FLIGHT01`, the 32-byte SHA-256 digest and canonical bytes. Validate a temporary write before renaming it. Keep a verified prior slot as .previous. Recover missing or recognizable damaged saves from that backup, retaining a damaged primary as .damaged before resaving. Refuse to replace an existing damage archive or invalid backup. An incompatible primary blocks both load and save even beside a good backup. A regression first reproduced an incorrect backup restore and displacement of a synthetic CRYSTAL1 file. The [packaged test](../../tests/chapter-01/verify_field.py) checks both rejections and unchanged file contents.

The planning checker covers the design. The native test covers both profiles and all directed exits. The packaged test denies networking, uses temporary slots and compares keyboard results with native events and canonical bytes. It compares camera positions and the entire resumed suffix against an uninterrupted run and writes local village, hall and forest PNGs under build/chapter-01/captures. These checks do not establish combat outcomes, finished visibility or player comprehension.
