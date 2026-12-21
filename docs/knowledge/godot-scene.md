# GW-02 · Scene input and re-entry

[Issue #217](https://github.com/phongtrieungo/project-crystal-1/issues/217) · [Godot development skill](../../.agents/skills/godot-game-dev/SKILL.md) · [Workflow contract](../../specs/godot-workflow/README.md) · [Chapter field](chapter-01-field.md)

Use the specialist to trace a scene, resource, signal or typed GDScript boundary. The project development skill retains coordination. GW-10 owns automatic routing. This exercise checks one listener pattern with a real native field session and synthetic input. It does not change the shipped game.

## Reproduce

Use the pinned Godot 4.6.1 stable editor on Apple Silicon and Apple command line tools. Set `GODOT` to the editor executable. Run from the repository root.

```sh
python3 -B tests/chapter-01/verify_field.py
python3 -B tests/godot-workflow/verify_scene.py --godot "$GODOT"
```

The [runner](../../tests/godot-workflow/verify_scene.py) stages a temporary project, generates the field data, compiles the original C field bridge, and runs the [test scene](../../tests/godot-workflow/scene.gd) headlessly. It needs no export template, external art, network or save. The scene inherits [field.gd](../../frontend/chapter/field.gd) and records dispatch calls before forwarding to the real bridge. A test-only signal sends press and release directly to the inherited key handler. It does not exercise OS keyboard routing.

## Decision record

| GW-02 input | Decision and evidence |
|---|---|
| Re-entry with a retained listener and GDScript-owned rules | **Reject.** With cleanup deliberately omitted on the retained instance, the first Up press yields `GW-02: expected one intent, got 2` and exit 1. A local collision veto or encounter RNG roll also fails architectural review under ADR-016, even when callback counts match. The fault run exercises duplicate dispatch only. |
| One subscription with C-owned results | **Accept.** Disconnect on exit and reconnect on entry. The replacement is detached and reattached. In profiles 1 and 2 one Up press sends one `step 0 0`. C returns walk event 1 at tick 1. The leader target is (15.5, 0, 10.5). The tower blocks the second press with status 16, event 0 and unchanged bytes. Detached input sends nothing. The clean run exits 0. |

The runner requires both the exact negative diagnostic and a succeeding clean run. The enclosing command exits 0 only when both match. Check the [field ABI](../../core/include/crystal_field.h) and [transport](../../frontend/extension/field_bridge.c) when a status or event differs. The bridge serializes the core result. The scene updates feedback and positions without choosing a legal tile or consuming RNG.

To verify delivery, use the JSON report in the [issue handoff](https://github.com/phongtrieungo/project-crystal-1/issues/217) at its tested revision. Save the report outside the repository and run `python3 -B specs/godot-workflow/check.py --case GW-02 "$REPORT"` with its path. For a new revision, observe both cases again and record the actual environment, evidence and decisions. The checker compares those decisions. It cannot evaluate prose or establish rendered quality, editor discovery, packaged input or platform support.
