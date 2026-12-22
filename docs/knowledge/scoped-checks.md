# Scoped checks for a committed candidate

[OPT-04 #266](https://github.com/phongtrieungo/project-crystal-1/issues/266) · [Workflow modes](../../specs/workflow/README.md) · [Command registry](../../tools/scoped_checks.py)

From the repository root, preview the committed changes since the reviewed baseline. Compare the plan with the live issue, including mandatory scenarios and the highest risk identified during triage. Supply a higher mode or repeat `--require ID` to add registered checks. Run only trusted revisions, since the checks execute repository code.

```sh
python3 -B tools/scoped_checks.py --base origin/main
python3 -B tools/scoped_checks.py --base origin/main --mode Standard --require OPT-04
report_dir=$(mktemp -d)
python3 -B tools/scoped_checks.py --base origin/main --mode Standard --require OPT-04 --run "$report_dir/checks.json"
```

Use a clean checkout for execution and a new report outside it. The base must be an ancestor of HEAD. Both sides of renames count. The preview ignores pending edits and cannot serve as evidence. A passing report covers only the selected commands. Review links, exercise any additional issue-specific or manual checks separately and keep the [three gates](review.md#review-gates). Unregistered requirements must remain explicit gaps until verified.

| Scope | Minimum checks |
|---|---|
| README or Markdown under docs | Fast checks diff whitespace. Declare behavioral changes separately. |
| Workflow contracts, startup, draft, handoff, measurement, scope and dependency tools or their tests | Standard adds OPT-01 planning and modes, OPT-02, OPT-03, OPT-04, OPT-05, OPT-06 and dependency sync tests. |
| Chapter frontend, Chapter 01 or Godot workflow tests | Standard adds OPT-01, native field and GW-02 scene checks. Set GODOT to the pinned executable. These checks cover headless behavior only. |
| Mixed or elevated scope | Union of affected checks. Standard always includes OPT-01. Strict includes every registered check, including native Phase 01, 02 and 03 targets. |
| Empty or unrecognized paths | Strict with an unresolved scope gap even if all commands pass. Inspect the owning specification before claiming coverage. |

## Evidence and limits

The local `scoped-checks/1` JSON records the base and candidate SHA, environment, mode, required IDs, actual per-command status, exit and decoded output byte count when available, and overall verdict. The first failed command determines the exit code. A signal maps to 128 plus its number. Explicit `--skip ID`, missing Godot, missing completion markers, timeouts, reported skips or a changed checkout prevent a pass. Incomplete runs without command failures exit 2. Preview or missing evidence cannot establish a pass. Preserve the original report and use a new path for a retry.

Only the first useful diagnostic is retained per failure, limited to 240 characters. Common credential markers, absolute paths and private filenames are filtered. Use public synthetic checks only and inspect diagnostics before sharing. The filter cannot recognize arbitrary secrets.

Run `python3 -B tests/test_scoped_checks.py` for [synthetic fixtures](../../tests/test_scoped_checks.py). A disposable child exits 17 and prints two errors. The runner must return 17 and retain only the first sanitized error. Correcting that child while skipping required checks must yield incomplete and exit 2. A complete clean docs case exits 0. Run the actual candidate separately as above. No hosted CI, publication or cost measurement is involved.
