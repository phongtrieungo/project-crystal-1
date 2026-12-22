---
name: godot-ui-ux
description: Design or review Project Crystal Godot Control menus, dialogue, inventory, shops, battle targeting and HUD feedback. Use for keyboard focus, modal isolation, readable scaling and overflow. Leave economy, combat rules and story decisions to their owners.
---

# Keep a keyboard route through the interface

Use the [project workflow](../project-crystal-game-dev/SKILL.md) and [Godot scene boundary](../godot-game-dev/SKILL.md). Identify the active scene, current snapshot, focused control and single intent each action may send. Check the [Chapter contract](../../../specs/chapter-01/README.md) before assuming an interaction exists. The current [field HUD](../../../frontend/chapter/field_hud.gd) draws text directly. Drawing a label creates no keyboard focus target.

## Layout and reading order

- Anchor a full-rect Control to the viewport. Use MarginContainer for edges, PanelContainer for opaque backing and VBoxContainer or HBoxContainer for measured content. Let the theme set fonts, separation and focus outlines. Keep the playfield center clear during exploration.
- Inspect the [project stretch settings](../../../frontend/godot/project.godot). Record both logical and output sizes. Resizing a stretched canvas alone can leave the same logical layout. Recheck after layout settles with long names, larger type, narrow windows and the longest localized choice.
- Reserve space for price, quantity, equipped state and command hints before abbreviating optional text. Wrap descriptions, stack columns or scroll the list while keeping the selected row and action visible. Check font metrics, ancestor clipping and the actual rendered frame. Never truncate costs or rely on hover.
- Check contrast against the backing over light and dark terrain. Pair color with a focus ring and marker, an explicit state label or a distinct shape. Caption critical sounds. Keep warnings legible with reduced motion.

## Modal ownership

1. Save the opener, clear held movement and repeat state, show the modal and focus a safe enabled action. Set focus_mode and explicit directional neighbors plus next and previous paths. Wrap within the top modal. Rebuild links when rows disappear.
2. Let focused controls handle navigation and activation. Consume cancel at the top layer and mark it handled before closing. Guard [field input and held repeats](../../../frontend/chapter/field.gd) while covered. A mouse blocker cannot isolate keyboard movement. Avoid dispatching the same confirm from both button signals and key callbacks.
3. On cancel, pop one layer without sending a purchase or turn. On confirm send one intent with stable IDs. Read success, rejection and counts from the core response. Do not subtract coins, move items or resolve targeting locally.
4. Restore focus to a still-visible enabled opener or a predictable surviving neighbor. Test release, key echo, focus loss and reopening. Require the field to remain unchanged during navigation and to accept the next fresh movement after close.

## Check each surface

| Surface | Recovery and feedback |
|---|---|
| Dialogue | Keep speaker and objective visible. Reveal text before advancing on a second press. Preserve the selected choice after a nested prompt. |
| Inventory | Show owner, quantity and equipped state in text. After use or sorting restore by item ID, then nearest row or Back if empty. |
| Shop | Put cost beside available funds. Explain rejection and preserve selection and balances. Refresh only from returned state. |
| Combat | Show actor, target, cost and availability. Cancel to the preceding choice without spending a turn. Present ordered results and current profile behavior. |
| HUD | Give contact and recovery prompts priority. Check the leader, exits and interaction hints at viewport edges. |

Run the [GW-07 keyboard comparison](../../../docs/knowledge/godot-ui.md). Follow the [testing skill](../godot-game-testing/SKILL.md) to report sizes, keys, first failure, corrected focus, intent count and state comparison. Keep synthetic keyboard injection, physical input, accessibility tooling and packaged evidence separate.
