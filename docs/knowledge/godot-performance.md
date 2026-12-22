# GW-08 · Matched Lantern Ford measurements

[Issue #223](https://github.com/phongtrieungo/project-crystal-1/issues/223) · [Performance skill](../../.agents/skills/godot-performance/SKILL.md) · [Workflow contract](../../specs/godot-workflow/README.md) · [Product targets](../product/specification.md)

Baseline `7db1b2bd90c861f345ca8531e584355759b036e8`. The PR linked from #223 records the measured commit and results. This exercise measures repeatability at one revision. The first process per profile supplies its baseline. A claim about changes between revisions needs a separate matched comparison.

## Reproduce

Use a clean checkout on a graphical Apple Silicon desktop with Python 3, Apple command line tools and the official Godot 4.6.1.stable.official.14d19694e executable in GODOT. Keep the game visible and other work idle. Record device, OS, display, power mode and interruptions. Set REPORT to the external decision JSON from the PR.

```sh
git rev-parse HEAD
sw_vers -productVersion
sysctl -n machdep.cpu.brand_string
"$GODOT" --version
results=$(mktemp -d /private/tmp/gw08.XXXXXXXX) || exit 1
python3 -B tests/godot-workflow/verify_profile.py --godot "$GODOT" --samples "$results/pairs.json"
python3 -B specs/godot-workflow/check.py --case GW-08 "$REPORT"
```

Both commands should exit 0. The [runner](../../tests/godot-workflow/verify_profile.py) stages the public Chapter field with its C bridge. It launches two fresh graphical processes per profile in Classic then Enhanced order. The JSON contains two pairs in that order, each baseline then repeat. Keep local samples outside Git. The contract checker only validates reported decisions.

## Interpret the samples

- The [temporary scene](../../tests/godot-workflow/profile.gd) uses Compatibility at 1280×720, dummy audio and the Chapter orthographic camera at 45° yaw, 40° elevation and size 10.8. Start at (15,11). Record engine first-draw time separately. Enhanced resets the profile before sampling.
- After first draw and 60 warm-up frames, record 120 consecutive post-draw intervals while idle. Compare nearest-rank p50, p95 and p99 in microseconds. Divide by 1,000 for milliseconds. The draw count samples the final idle frame. These intervals include engine scheduling and waits. They do not measure GPU execution directly.
- Report Godot static allocation bytes at both ends and the signed difference separately. This excludes process peaks and cannot establish long-term growth. The older [Phase 02 telemetry](phase-02-proof.md) measured a different workload and peak RSS.
- After sampling, walk west twice, north twice, west five times and north twice. Measure confirm through the first post-draw callback in Keeper’s Hall. Require exit event 3 at tick 12 and identical arrival bytes per pair. The probe measures neither full process launch nor readiness for input.
- Reject changed context or arrival state before comparing deltas. Synthetic controls reject a cold editor versus a warm release on different devices, single-field mismatches and FPS-only evidence. Raising 12 of 120 intervals from 16 to 40 ms must raise p95 and p99 by 24 ms with unchanged median and allocation delta. A separate 1 MiB growth fixture must leave all percentiles unchanged. Restoring the baseline gives zero differences.

The short idle window excludes sustained travel, battle, packaged performance and thermal soak. No threshold, renderer option or quality change follows from the trial.
