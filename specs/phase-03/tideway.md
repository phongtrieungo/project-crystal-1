# Tideway v1 regional contract

[PH3-R01 #94](https://github.com/phongtrieungo/project-crystal-1/issues/94) extends the [Phase 03 oracle](README.md) for the larger original campaign selected by the maintainer. The merged contract fixes the public scope through one ending. Run `make phase03-travel-check` for the [R02 adapter and restore checks](../../docs/knowledge/tideway-travel.md).

The [accepted Phase 03 evidence](../../docs/knowledge/phase-03-proof.md) covers all four journeys in Classic and Enhanced across the direct and shrine routes. See the [desktop guide](../../docs/knowledge/tideway-desktop.md) to play the same routes.

Run `make phase03-progression-check` for the [connected R03 cases and profile comparison](../../docs/knowledge/tideway-progression.md).

## Opening and route

Start offline with `tideway@1`, seed 7, the Windward party order and the [initial projection](regions.json) plus the selected profile. No imported data, save bridge, prior victory or pack conversion. Names shared with earlier examples carry no state. Keep slots isolated by pack and profile. Reject cross-pack loads without mutation.

The table lists every permitted directed edge. Each row is one map with one arrival tile (zero-based x right, y down). Walk or sail from that tile to the destination tile in one regional intent. All sailing requires a retained skiff, including T25. Landing never consumes it. Other regions cannot use the exit. The last map is terminal. Omitted fields, including class, equipment, charges, flags, coins and draw count, persist. Only the spire has combat. Other encounters are fixed interactions.

| Region | Interaction or checkpoint | Outgoing exit → destination |
|---|---|---|
| G01 Lantern Ford | Take the pass | T01 → G02 with pass |
| G02 Reedwood | Choose cave, harbor or home | T02 → G01, T03 → G03, T05 → G04 |
| G03 Echo Cave | Focus the lens | T04 → G02 |
| G04 Kite Harbor | Claim the skiff once | T06 → G02, T07 → G05 by sea |
| G05 Glass Sea | Choose a crossing | Sail T08 → G04, T09 → G06, T15 → G09, T21 → G12, T25 → G14 with pearl |
| G06 Ash Island | Land below the town | T10 → G05 by sea, T11 → G07 |
| G07 Bellmarket | Show the lens at the kiln | T12 → G06, T13 → G08 with lens |
| G08 Sunken Kiln | Stoke the ember | T14 → G07 |
| G09 Moon Island | Land near Tidecross | T16 → G05 by sea, T17 → G10 |
| G10 Tidecross | Bring heat to the vault | T18 → G09, T19 → G11 with ember |
| G11 Brine Vault | Thaw the pearl | T20 → G10 |
| G12 Reef Island | Optional landing | T22 → G05 by sea, T23 → G13 |
| G13 Rain Shrine | Pray once for two coins | T24 → G12 |
| G14 Storm Spire | Promote, equip, defeat the guards and earn the seal | T26 → G05 by sea, T27 → G15 with seal |
| G15 Dawn Beacon | Light once, reject a repeat | None |

The witnesses deliberately sail too early, try locked destinations, return for the lens and revisit the harbor and cleared spire. The optional witnesses visit the shrine after the victory, so the two coins bring five to seven. The bonus never gates completion. Take the spire training and profile-specific victory rows verbatim from [Windward](cases.json), including the failed equip, exhausted cast and ADR-008 targeting difference. The direct routes finish with five coins. All finish with one seal, two draws and zero charges.

## Executable mapping and ownership

For **every** Gnn and Tnn, the behavior ID is `tideway@1/Gnn` or `tideway@1/Tnn`, the case is `PH3-Gnn` or `PH3-Tnn` and the distinct private comparison ID is `PV-TW1-Gnn` or `PV-TW1-Tnn`. Apply the same mapping to A01–A04. All IDs share these assignments.

- [R02 #95](https://github.com/phongtrieungo/project-crystal-1/issues/95) owns tiles, exits, blocking, vehicle retention and regional saves. T01–T27 isolate the first Classic traversal of each exit. A named start fixture (Tnn or !Tnn) selects the reviewed state immediately before that step in the authored route. Supply fixtures independently in the test adapter. Never read checker results in the game. A blocked probe precedes success in a separate start where available.
- [R03 #96](https://github.com/phongtrieungo/project-crystal-1/issues/96) owns party, encounters, progression, gates and rewards. G01–G15 run connected Classic prefixes through first arrival and restore or through the local action when present. G14 includes victory. A01/A02 cover direct Classic/Enhanced runs and A03/A04 add the reef branch. Each starts once and carries the preceding exit into the next region.
- [R04 #97](https://github.com/phongtrieungo/project-crystal-1/issues/97) owns connected desktop travel, control mapping and visible feedback for every checkpoint in both graphics modes. Replay A01–A04 with ordinary controls offline. Compare uninterrupted runs with the restored runs at every arrival including the opening and beacon.
- The [maintainer #98](https://github.com/phongtrieungo/project-crystal-1/issues/98) owns authorized private comparisons. See the [original-only disposition and shared mechanics register](../../docs/knowledge/tideway-comparison.md). IDs reserve coverage only. Record missing or inapplicable observations explicitly, keep raw inputs private and follow the [behavior template](../behavior-template.md). [V02 #99](https://github.com/phongtrieungo/project-crystal-1/issues/99) reconciled all IDs against the reviewed build.

## Data and verification

[regions.json](regions.json) supplies original authored inputs and outcomes independent of the game. Each exit lists source, destination, operation, gate and expected arrival delta. Walk emits `walked` then `arrived`. Sail emits `sailed` then `arrived`. Prefix ! selects the specified denial with no events or changes. Other tokens select action rows in the [v1 protocol](README.md#executable-interface). Save and restart slot 1 after each arrival and each isolated travel probe. Compare the full projection on both operations. Real process replacement, canonical hashes and uninterrupted comparisons remain adapter obligations.

```sh
python3 specs/phase-03/regions.py
python3 specs/phase-03/check.py --self-test
python3 -B specs/phase-03/test_checker.py
```

The [coverage check](regions.py) requires the exact inventory, forward reachability, a path back to the ending from every region and witnesses with satisfied gates in both profiles. The tests mutate temporary copies with `--inventory`. These commands validate the checker only. For later deliveries, substitute the absolute adapter path and require exit 0 twice per scenario via the checker.

```sh
python3 specs/phase-03/check.py --suite travel -- /absolute/path/to/campaign-adapter
python3 specs/phase-03/check.py --suite regional -- /absolute/path/to/campaign-adapter
python3 specs/phase-03/check.py --suite all -- /absolute/path/to/campaign-adapter
```

Travel selects the 27 T cases. Regional includes all 46 Tideway cases. All adds the five Windward cases. Select any single case with `--case PH3-A03`. Keep the [existing regression and evidence requirements](README.md#evidence-beyond-the-projection).
