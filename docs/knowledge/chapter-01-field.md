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

The app opens on the [title screen](chapter-01-village.md#play-it) since CH01-06. Start a New Game first, then follow this movement route. Allow 2–3 minutes. Use arrows or WASD to walk, Shift with a direction to face and E to interact. From the starting tile tap left twice, up twice, left five times and up twice. Enter Keeper’s Hall with E. Walk up three tiles and talk to Sen. Turn south with Shift + Down, save with F5, quit and reopen. F9 should restore the same party facing south. Use Fn if needed. Walk down three tiles and press E. Back in Lantern Ford, move down twice, right six times, up eight and right once. Turn north and use the gate. Check whether the camera makes it easy to find both doors. Choose Classic or Enhanced from the title screen.

The first prowler stops the party. Escape retreats. Combat, the full opening, party setup and final art belong to later work. This movement check precedes [PT-01](../../specs/chapter-01/README.md). Later maps are exercised with staged flags only.

## Runtime contract

[Generation](../../tools/field_maps.py) validates the same manifest for C and Godot. The [field API](../../core/include/crystal_field.h) advances one tick and emits one event on success. A blocked move or denied gate leaves all bytes unchanged. Turn separately to face a door from its landing. Confirm places the four members together at the opposite landing facing away from the threshold. Each step advances the trail. The orthographic camera follows the leader at 45° yaw and 40° elevation, snaps across maps and pads near edges to keep the leader clear of the HUD. Camera interpolation is presentation only.

The canonical 32 bytes contain `FLD1`, little-endian uint32 schema 1, then one byte each for profile, map index in the fixed MAPS list, flags, NESW facing and contact. Bits 0–5 represent pass, prowler cleared, left and right mirrors, victory and restoration. Bytes 16–23 hold four xy pairs, 24–27 the little-endian tick. All gaps are zero. Restore checks map access, walkable contiguous positions, flag prerequisites and profile before replacing state. Contact cannot be saved or restored. Future combat, inventory and quest state require a versioned extension.

The app now writes [version 2 journey saves](chapter-01-village.md#saves) that embed these bytes. The rules below apply to both versions.

Each `user://fading-light-v1-<profile>.field` holds `FLIGHT01`, the 32-byte SHA-256 digest and canonical bytes. Validate a temporary write before renaming it. Keep a verified prior slot as .previous. Recover missing or recognizable damaged saves from that backup, retaining a damaged primary as .damaged before resaving. Refuse to replace an existing damage archive or invalid backup. An incompatible primary blocks both load and save even beside a good backup. A regression first reproduced an incorrect backup restore and displacement of a synthetic CRYSTAL1 file. The [packaged test](../../tests/chapter-01/verify_field.py) checks both rejections and unchanged file contents.

The planning checker covers the design. The native test covers both profiles and all directed exits. The packaged test denies networking, uses temporary slots and compares keyboard results with native events and canonical bytes. It compares camera positions and the entire resumed suffix against an uninterrupted run and writes local village, hall and forest PNGs under build/chapter-01/captures. These checks do not establish combat outcomes, finished visibility or player comprehension.

## CH01-03 · Field actors

[Issue #196](https://github.com/phongtrieungo/project-crystal-1/issues/196) placed the party and residents in the chapter. [Issue #298](https://github.com/phongtrieungo/project-crystal-1/issues/298) replaced their art with the [A02-S04 heroes and residents](hero-designs.md). Ira, Neri, Toma and Vale show the Warden, Spark, Ranger and Medic. These are visual assignments only. Each of the five residents has a separate design. They stay on their solid map points and face a neighboring leader. Party setup, dialogue and commerce remain separate work.

The [chapter builder](../../tools/build_tideway.py) compiles the nine original sheets from [editable poses](../../art/roles/heroes.py) through the offline pack validator. The staged field_cast.gd retains the selected source hash and per-ID RGBA hashes. Reject incorrect bounds, durations, pivots and absent soles before embedding. Tideway skips this step.

[Actors](../../frontend/chapter/field_actor.gd) use nearest 40×60 cells at 32 pixels per world unit, pinned to the bottom center. Followers turn from native trail changes. On a shared landing followers stand right, left and far right of the leader. The leader keeps its exact anchor. A 200 ms tile plays four of eight walk exposures, so one full stride spans two tiles. Holding a key repeats at the same pace from the first step. A turn takes 120 ms per quarter. Press **R** to snap to committed positions and facings without blinks or tweening. This session setting never enters a field save.

In a disposable checkout run the [Mac route](#try-the-movement-route), then run

```sh
python3 -B specs/chapter-01/check.py --case CH01-03
python3 -B tests/chapter-01/verify_cast.py --app build/chapter-01/FadingLight.app/Contents/MacOS/FadingLight
```

Expect a rejected missing east settle at merchant frame 47 and a successful rebuild. The [cast verifier](../../tests/chapter-01/verify_cast.py) drives five routes per mode per profile with networking denied. It samples six presentation times per input and compares the native status, event, bytes, map and facing. Inspect the Classic PNGs under build/chapter-01/captures for four directions, the pass, merchant and three villagers at both settings. Enhanced uses headless pose checks. Use the [warmed comparison](godot-capture.md) for both profiles. The regular field verifier retains real-time movement and save coverage. Keep raw images local.

## CH01-04 · Dressed maps

[Issue #197](https://github.com/phongtrieungo/project-crystal-1/issues/197) replaces the placeholder blocks on all eleven maps. Baseline `4cd36bb332d8b9d757ceea8ef47c5d2a07413db5`. The native core, `maps.json`, flags, events and saves are unchanged. [Scenery](../../frontend/chapter/field_scenery.gd) reads the grid, links and flags and never dispatches a command.

### Sources

Codex and Claude for Project Crystal authored the modules. All inputs are original project work. No external media, extracted data or new dependency.

| Maps | Source modules and IDs |
|---|---|
| Lantern Ford, Reedwood, Kite Harbor road | [Field terrain](../../art/field/terrain.py) from the A03-S01 [ground](ground.md) motifs `g e p s w`, six [grove](forest.md) sheets `grove.tree.{alder,fir,copper}.day` and `grove.bush.{berry,juniper,rust}.day`, and the A03-S03 [current mask and shader](water.md) |
| Village buildings | A04-S01 [exteriors](exteriors.md) through [field_house.gd](../../frontend/chapter/field_house.gd). Keeper’s Hall is a 7×5 house with a teal roof and crown crest. |
| Five interiors | A04-S02 [interiors](interiors.md) through [field_room.gd](../../frontend/chapter/field_room.gd), which adds furniture for Keeper’s Hall and Lamp House |
| Cave mouth, Upper gallery | A05-S01 [crags, treads and arch](cave.md), A05-S02 [chest](sanctuary.md) |
| Mirror room, Warden chamber | A05-S03 [basin, mirrors, glyphs and pillars](depths.md) |

The [builder](../../tools/build_tideway.py) validates the grove sheets through the offline pack and embeds them with their hashes. A terrain tile depends on its own cell and eight neighbors. Grass overgrows a path and a bank overhangs water inside the receiving cell, so no cell changes kind. Twelve cells of scenery continue past each outdoor edge.

### What the flags show

| Flag | Before | After |
|---|---|---|
| Forest pass | Bars at the north gate | Open gate |
| Left or right mirror | Raised gold plate and a dull etched line | Lowered cyan plate and a lit line to the seal |
| Both mirrors, victory | Bars at the seal and the return passage | Open passages. The Warden marker and warning ring disappear. |
| Restoration | Dusk, a hollow beacon and an unlit ferry short of the pier | Warm light, a lit beacon with a sweeping beam, the ferry docked and the road open |

Reduced motion holds the beam still, slows the water and stops the embers. FLD1 has no cache or chest record, so both stay closed. Enemy markers remain placeholders until A06.

### Keeping the party visible

Buildings, rocks and tall shelves between the camera and the party drop to a low footing. A rock in front of a landmark stays low. Trees become bushes or hedges where they would cover a walkable tile. Near map corners the camera now moves further past the edge, so the HUD clears the party and the next threshold. Only the upper gallery is raised, by presentation alone. The feet follow each tread and the camera climbs evenly.

### Reproduction

```sh
python3 -B specs/chapter-01/check.py --case CH01-04
python3 -B tests/chapter-01/verify_scenery.py --godot "$GODOT" --captures build/chapter-01/scenery
python3 -B tools/build_tideway.py --chapter --godot "$GODOT" --template "$TEMPLATE"
python3 -B tests/chapter-01/verify_field.py --app build/chapter-01/FadingLight.app/Contents/MacOS/FadingLight
python3 -B tests/chapter-01/verify_cast.py --app build/chapter-01/FadingLight.app/Contents/MacOS/FadingLight
```

The first command checks planning only. The [scenery verifier](../../tests/chapter-01/verify_scenery.py) needs a graphical desktop and takes about 25 seconds. It compares drawn floors, water, plants and obstacles with the map tokens. It paints the leader a flat color and requires every pixel to survive on all 1,201 walkable tiles and at the midpoint of 1,904 steps. It views each entrance, landmark and closed gate from every tile that can use it, before and after its flag. At least half of the landmark must show, clear of the HUD. The 47 captures include dark and restored views. Keep them local.

### Regressions

- With the cutaway disabled the leader is hidden on 109 village tiles, 10 outfitter tiles and 78 upper gallery tiles. The verifier must reject all three.
- The first pass hid part of the leader behind the flood post, three lamp posts and the shop, inn and house shelves. Shorter posts and lowered shelves cleared them.
- The first depth test compared a tower’s top with the leader’s feet and cut the beacon away at the starting tile. Comparing depths along one view ray keeps it standing.
- With the taller A02-S04 leader one lava ember crossed a single sprite pixel in the mirror room. The embers now rise less.
- The shop awning hid 54 percent of the door from its own step. It now sits higher and closer to the wall.

The visibility samples use the leader alone in Classic. Followers can overlap each other or a wall for a few steps after leaving a building. These checks do not cover sustained performance, other window sizes, other platforms or a first-time player’s understanding.
