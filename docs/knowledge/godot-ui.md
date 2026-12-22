# GW-07 · Keyboard shop comparison

[Issue #222](https://github.com/phongtrieungo/project-crystal-1/issues/222) · [Godot UI specialist](../../.agents/skills/godot-ui-ux/SKILL.md) · [Workflow contract](../../specs/godot-workflow/README.md) · [Field evidence](chapter-01-field.md)

Baseline `db557987257cf6b837babb9567010e598e99f3b3`. See the PR linked from #222 for the tested commit and machine-readable decisions. Use an Apple Silicon graphical desktop, Python 3, Apple command line tools and the official Godot 4.6.1.stable.official.14d19694e editor. Set GODOT to the executable and REPORT to the external JSON from the PR.

```sh
comparison=$(mktemp -d /private/tmp/gw07.XXXXXXXX) || exit 1
python3 -B tests/godot-workflow/verify_ui.py --godot "$GODOT" --captures "$comparison/screens"
python3 -B tests/godot-workflow/verify_scene.py --godot "$GODOT"
python3 -B specs/godot-workflow/check.py --case GW-07 "$REPORT"
```

Expect exit 0 for each. The [runner](../../tests/godot-workflow/verify_ui.py) stages the [synthetic shop](../../tests/godot-workflow/shop.gd) over the Chapter field with its native bridge. It hides the ordinary HUD and disables content stretching in the temporary scene to exercise two logical sizes. The headless scene check independently verifies the shared staging helper. The report checker only compares recorded decisions.

## Keyboard trace

Run Classic and Enhanced from fresh field starts at 640×360 and 1280×720. The probe sends Godot viewport key presses and releases.

1. Enter on Outfitter opens the shop with Cancel focused. Up selects Buy, Tab returns to Cancel and Down wraps to Buy. W must leave canonical field bytes unchanged. The focused row gets a border and a leading greater-than marker.
2. Escape returns focus to Outfitter with zero requests. Enter reopens the shop. Up then Enter emits exactly one reed blade request and restores focus. The display balance stays at ten pending a core result. One fresh Up moves the party once.
3. The small faulty control must exit 1. It constrains the price to 240 pixels, forwards Up to the field and subtracts six locally. Require all three failures in each profile. The clean control uses the label minimum, gates unhandled input, clears held movement and emits only an intent.
4. Compare shop-640-bad.png with shop-640-good.png and shop-1280-good.png at actual size. The bad row cuts off the cost and purse. Both clean views show the full price, purse and focus cue. The label uses #FFF1CE over opaque #102635, about 13.86 to 1 by relative luminance. This calculation covers only the specified label colors. Discard the comparison directory after inspection.

## Purchase authority and limits

The harness separately replays the emitted item through the public [PH2-P04 synthetic shop](../../specs/phase-02/cases.json) and [C party adapter](../../tests/phase-02/party_adapter.py) for each profile. An unaffordable iron lantern leaves ten coins and the original tonic. The reed blade costs six and leaves four coins, one tonic and one blade. The prototype price belongs to that test fixture. The Chapter field has no live transaction binding in this sample.

This is a keyboard-only component check. Production stretching, dialogue, combat menus, pointer handling, physical keyboards, localization, assistive technology and packaged accessibility need separate evidence. No shipped UI, inventory or save changes.
