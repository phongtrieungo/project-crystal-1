# OPT-01 mode selection

[Work #264](https://github.com/phongtrieungo/project-crystal-1/issues/264) · [Workflow v1](../../specs/workflow/README.md) · [Synthetic cases](../../specs/workflow/scenarios.json)

On macOS arm64 with Python 3.15.2, run from a clean checkout of the candidate linked from the work issue.

```sh
python3 -B specs/workflow/mode.py docs saves --expect Fast
python3 -B specs/workflow/mode.py docs saves --expect Strict
python3 -B specs/workflow/check.py OPT-01
python3 -B specs/workflow/check.py
```

The first command must exit 1 with `expected Fast, required Strict`. The corrected declaration prints `Strict` and exits 0. The checker compares exit code and both output streams for 12 selections and one rejected downgrade. Both checker commands exit 0 on the v1 plan.

The caller identifies affected areas. Missing context inside an otherwise valid declaration can escape detection. Reassess the actual diff at review. No game runtime, Project automation, test selection or token measurement is exercised here. OPT-06 owns measurement.
