# A04-S02 · Furnished interiors

[Issue #144](https://github.com/phongtrieungo/project-crystal-1/issues/144) · [Towns and buildings #123](https://github.com/phongtrieungo/project-crystal-1/issues/123) · [Asset contract](../../specs/assets/README.md)

## Sources

Codex for Project Crystal authored the [room modules](../../art/town/interiors.gd), [keyboard and camera trial](../../tests/assets/interiors_trial.gd) and [native replays](../../tests/assets/verify_interiors.py). Original deterministic geometry uses the [exterior materials](exteriors.md), [field poses](field-motion.md) and [Chapter 01 maps](../../specs/chapter-01/maps.json). No random seed, external media, extracted content or new dependencies. Internal trial only. Keep captures and compiled adapters outside Git.

## Interaction boundaries

Build on 11×9 field cells. The south threshold is (5,8) and arrival is (5,7). Dress B cells with steps, shelves, counters, beds and trunks. Steps are decorative. A wall crest identifies the local point. Each shop counter segment carries the same merchant ID. Use the open aisle around its east end.

| Room | Service intent | Approach from arrival | Exit intent |
| --- | --- | --- | --- |
| Bell House | west.boatman | NNN, face north | west.west |
| Riverside Inn | inn.host | WNNNN, face west | inn.inn |
| Outfitter | shop.merchant | EENNNNNW, face west | shop.shop |

Use Enter, Tab, Enter to emit the service and return IDs once each. These are synthetic controls. The verifier checks the IDs against the native routes, reverses the walk and confirms the south exit. In both profiles the field emits FIELD_EXIT on crossing. Service confirmation returns CRYSTAL_UNREACHABLE with unchanged bytes. The field currently has no boatman dialogue, paid rest or purchase command.

As in [GW-07](godot-ui.md), map the merchant to the separate PH2-P04 vendor for the transaction replay. Reject an unaffordable item, buy a reed blade, leave, re-enter and open the shop again in the same native session. Check the balance and inventory before and after retrying the blade. Both inspections must show four coins, one tonic and one blade. These are Phase 02 fixtures only.

## Reproduction

Use Python 3.15.2, Apple clang and Godot 4.6.1.stable.official.14d19694e on a graphical Apple Silicon desktop. Set GODOT to the executable and TMPDIR outside Git.

```sh
python3 -B tests/assets/verify_interiors.py --godot "$GODOT"
python3 -B tests/assets/verify_exteriors.py --godot "$GODOT"
python3 -B tests/chapter-01/verify_field.py
python3 -B tests/phase-02/verify_town.py
python3 -B tests/godot-workflow/verify_ui.py --godot "$GODOT"
python3 -B specs/assets/check.py --case A04-S02 tests/assets/interiors-report.json
```

Expect exit 0. The report checker checks references only. Unknown origin must exit 1. Inspect six views in the printed directory at 768×480 with 16 and 24 px text. Use 45° yaw, 40° elevation and 32 pixels per unit. Compare the SHA-256 of the concatenated binary PNG digests in table order on the same renderer.

| Input | SHA-256 |
| --- | --- |
| Interior source | `41b45ba8ee50677a3e5a193525884490da2cf66e76e362830b4e121af4206c91` |
| 16 px | `90c3f39789c3ab6181b34aeae35741c2ba452b17c57096c15de0ece08cc9a62d` |
| 24 px | `a38725cfbffe392adce960709692595b249f14ecbfd9878f35538a620a7d06e9` |

## Regressions

- Place a shelf at (6,3). It obscures 503 merchant pixels at each size. Remove it and require zero obscured NPC pixels before adding the leader. Low trunks at the boatman’s side also keep that sightline open.
- Compare the visible host and the full leader against source sprites within the A01 RGB tolerance. At adjacent positions the Ranger silhouette intersects 9, 3 and 4 NPC pixels respectively. Check this overlap independently from furniture and reject 12 or more pixels.
- This covers static service views, synthetic keyboard input and native routes separately. Live service integration, moving followers, localization, assistive technology and packaged playtesting remain unverified.
