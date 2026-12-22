# Workflow measurement and limits

[OPT-06 #269](https://github.com/phongtrieungo/project-crystal-1/issues/269) · [Phase disposition #263](https://github.com/phongtrieungo/project-crystal-1/issues/263) · [Comparison tool](../../tools/workflow_metrics.py)

## Reproduce the display comparison

Use a clean candidate with repository history, the reviewed baseline and the pinned Godot executable in GODOT. Use a new private output directory outside the checkout. The Strict run records byte counts for decoded subprocess output without retaining the underlying logs.

```sh
out=$(mktemp -d)
python3 -B tools/scoped_checks.py --base 1d66289ba6bb099126b9b21e6fe0b562bde40c26 --mode Strict --run "$out/strict.json"
python3 -B tools/workflow_metrics.py replay "$out/strict.json" > "$out/pairs.json"
python3 -B tools/workflow_metrics.py compare "$out/pairs.json"
python3 -B tests/test_workflow_metrics.py
```

The replay uses three merged workflow patches. Fast takes the new documentation file only. Standard takes the complete patch. Strict deliberately raises the same full scope. Within each pair both displays use identical revisions, files, check IDs and outcomes. The sample source identifies the candidate that supplied command sizes and the historical review comment. Original reviews recorded all three gates passing.

| Patch | Full SHA | Original comment size in UTF-8 bytes |
|---|---|---|
| [#271](https://github.com/phongtrieungo/project-crystal-1/pull/271#issuecomment-7917371280) | ef867a5073422abcb6e7597b9d8bc1154830d653 | 1,529 |
| [#272](https://github.com/phongtrieungo/project-crystal-1/pull/272#issuecomment-7917978076) | fd48138c42ef0ba8cab3020e14e210530886d28d | 1,445 |
| [#274](https://github.com/phongtrieungo/project-crystal-1/pull/274#issuecomment-7918423213) | 1d66289ba6bb099126b9b21e6fe0b562bde40c26 | 1,769 |

| Stage | Baseline display | Optimized display |
|---|---|---|
| Reads | Full review guide at patch revision | Same guide excluding the Mac route and Phase 01 assignment sections for these workflow tasks |
| Administration | Indented synthetic tracking JSON | Same fields in compact JSON, checked by round trip |
| Implementation | Committed diff text | Identical diff |
| Tests | Combined output of selected commands | Scoped runner selection and result lines |
| Review | UTF-8 length of the original GitHub comment body | Same length, including all gates |

This is a controlled text replay. It does not reconstruct historical sessions. One candidate Strict run supplies command sizes to all nine pairs. The historical cases do not each rerun the game. Documentation-only whitespace checks are usually silent, so a summary can add text. Keep the explicit result for auditability. Keep the full report locally and reuse it for the draft and handoff.

For workflow-only work outside Phase 01, `python3 -B tools/workflow_metrics.py context` prints the focused review sections. Use the full [review guide](review.md) for player-facing changes or Phase 01. Always check the actual issue, governing decisions, tracking and added requirements separately.

## Interpretation and new inputs

The comparison sums each stage per mode. Reduction is 100 times the difference divided by the baseline total. Negative values mean growth. The range covers individual pairs and is descriptive. Three related patches with shared output cannot supply independent confidence intervals. Paths, timings, platform and compiler output can affect sizes. Throughput is accepted fixture cases per 100,000 units of displayed text. Rework counts extra attempts in the input. The fixed successful replays have zero retries by construction. Actual engineering throughput, rework, cost, cached context, generated reasoning and per-stage token usage remain unknown.

To compare separately observed token samples use `compare` on a new `workflow-counts/1` document. Follow the [synthetic schema example](../../tests/test_workflow_metrics.py). Use a single unit, either `tokens` or `utf8_bytes`. Include at least one matched pair per mode. Supply common workload IDs, original task revisions, source identifiers and check lists. Record both arms' five nonnegative integer stage counts, rework, completed checks and actual gate decisions. Keep failed or incomplete trials visible in the handoff. The comparator refuses to report gains when required evidence is absent or a gate fails.

The arithmetic fixture converts 100 and 80 synthetic tokens to 20% reduction. Zero workload totals must exit 1 before emitting a percentage. The fixture is a correctness test. No conversion from bytes to tokens is assumed. Seek maintainer disposition on the measured scope before closure.
