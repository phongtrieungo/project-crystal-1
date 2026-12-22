# GW-04 · Field, walk and Mac export evidence

[Issue #219](https://github.com/phongtrieungo/project-crystal-1/issues/219) · [Testing skill](../../.agents/skills/godot-game-testing/SKILL.md) · [Acceptance contract](../../specs/godot-workflow/README.md) · [Field fixtures](chapter-01-field.md) · [Walk sources](field-motion.md)

Baseline `2ac5adc4892fddf98a0f4085999cedb3c727f459`. The PR review linked from #219 records the tested commit, environment, commands and results. Use a disposable clean checkout of that commit on an Apple Silicon graphical desktop. Keep the checkout separate from the working game because the field verifier writes fixed capture names under build/chapter-01/captures.

## Run from the checkout root

Use Python 3.10 or later, Apple command line tools, sandbox-exec and the official Godot 4.6.1 stable editor. Set GODOT to its executable and TEMPLATE to the matching non-Mono templates/macos.zip extracted from the [official release](https://github.com/godotengine/godot-builds/releases/tag/4.6.1-stable). Verify the release archive digest before extraction and record the template hash. The builder checks the editor version. A filename alone cannot establish the template version.

```sh
git rev-parse HEAD
sw_vers -productVersion
uname -m
python3 --version
cc --version
"$GODOT" --version
shasum -a 256 "$TEMPLATE"
TMPDIR="$(mktemp -d /private/tmp/crystal-gw04.XXXXXXXX)" || exit 1
export TMPDIR
python3 -B tests/chapter-01/verify_field.py
python3 -B tests/assets/verify_walk.py
python3 -B tests/godot-workflow/verify_scene.py --godot "$GODOT"
python3 -B tests/assets/verify_walk.py --godot "$GODOT"
```

Require `4.6.1.stable.official.14d19694e` and Compatibility for rendering. Check every exit. Native coverage includes 22 directed exits and 480 poses across the two verifiers. The [headless listener test](godot-scene.md) must catch duplicate dispatch and pass after cleanup. Only the graphical walk run produces six rendered histories, 5,148 anchor checks and 286 step images plus 48 cast images. Check runs.json against the shared native history. Three party orders run at two speeds. Reject native-only evidence for both rendering and packaging.

## Export and compare

```sh
python3 -B tools/build_tideway.py --chapter --godot "$GODOT" --template "$TEMPLATE" --output "$TMPDIR/export"
APP="$TMPDIR/export/FadingLight.app/Contents/MacOS/FadingLight"
python3 -B tests/chapter-01/verify_field.py --app "$APP"
python3 -B tests/godot-workflow/verify_events.py --app "$APP" --inject-mismatch
```

The [field harness](../../tests/chapter-01/verify_field.py) launches the package with network access denied. The [driver](../../frontend/chapter/field_test.gd) checks that denial. CRYSTAL_FIELD_TEST redirects slots to a temporary directory across restarts. Require the Classic Ford–Hall–Reedwood trace and resumed suffix to match, recovery after truncation and interrupted writes, foreign save preservation and Enhanced reload. The harness uses graphical processes for captures and headless ones for other checks.

The final command must exit 1 specifically at `GW-04 profile 2 Up 1 event: expected 1, got 0`. The [probe](../../tests/godot-workflow/verify_events.py) changes one observed event in memory after the offline run. Identical bytes cannot excuse it. Repeat without injection.

```sh
python3 -B tests/godot-workflow/verify_events.py --app "$APP"
python3 -B specs/godot-workflow/check.py --case GW-04 "$REPORT"
```

Require exit 0 for both. From a new game per profile the first Up walks north (status 0, event 1). The second hits the tower (16, 0) without changing canonical bytes. Check map and facing too. This two-step comparison does not extend the entire Classic route to Enhanced. Set REPORT to the external JSON from the PR. The checker compares decisions only.

## Handoff and cleanup

Log the first differing input, profile, field and expected versus observed value with the exact command and revision. Distinguish reruns from injected failures. Keep raw output local. The harness removes temporary slots and bridges on normal exit. After review discard only the disposable checkout and this run’s temporary directory, including walk packs, captures and export. Restore the prior TMPDIR or close the test shell. Leave player saves and shared editor tools untouched. These tests establish no final art, physical keyboard, other platform or complete chapter coverage.
