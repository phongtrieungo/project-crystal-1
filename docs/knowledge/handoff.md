# Resume a tested issue across sessions

[OPT-05 #268](https://github.com/phongtrieungo/project-crystal-1/issues/268) · [Workflow modes](../../specs/workflow/README.md) · [Live triage](review.md#triage-and-start-the-next-assigned-issue)

Use this local snapshot when changing sessions on the same open issue. Save the original [scoped report](scoped-checks.md) and handoff together in a private directory outside the checkout. Use a clean issue branch and authenticated GitHub CLI. The tool only reads GitHub.

```sh
# Example for issue 268. Choose an existing private directory for $session.
python3 -B tools/scoped_checks.py --base origin/main --run "$session/checks.json"
python3 -B tools/handoff.py save 268 "$session/checks.json" "$session/context.json" \
  --scope workflow docs --decisions ADR-009 ADR-014 no-adr-change \
  --gaps review measurement --next-owner reviewer --next-action review
```

In the next session, check out the same tested revision, fetch origin and supply the same two local files.

```sh
python3 -B tools/handoff.py resume 268 "$session/checks.json" "$session/context.json"
```

Exit 0 prints a refreshed JSON summary. Use it to locate the issue, changed files, governing decisions and remaining work. Follow required repository instructions and recheck the live assignment. The next role and action describe intent and convey no authorization. A valid handoff may contain failed tests. Inspect the original report for diagnostics and rerun verification after corrections.

## What can be reused

- `handoff/1` records the issue and update time, main and candidate revisions, completed direct prerequisites, public links, mode, check IDs and exits, verdict and report digest.
- Use `save --help` for allowed scope, ADR, gap, owner and action identifiers. Cite the decisions that govern this work. Keep detailed rationale in the linked public issue or specification. The handoff omits free text, machine paths, credentials, issue bodies, command output and diagnostics. Save creates a new owner-only file and refuses to overwrite one.
- Resume checks the live issue, main, published branch when present, and all direct blockers. An unavailable API, truncated dependency list, private or external prerequisite, changed issue timestamp, dirty checkout or different report invalidates reuse. Re-triage changes, refresh evidence as necessary and save to a new file. A missing remote branch is allowed for local work.
- Reports must cover the actual diff and contain complete passed or failed results. Record `tests` among the gaps for a failure. A missing or skipped check requires fresh evidence. The digest detects report changes. It cannot verify the honesty of the author. Review scope and decisions independently.

## Evidence

Run `python3 -B tests/test_handoff.py` from the root. [Synthetic sessions](../../tests/test_handoff.py) use disposable Git repositories, a real scoped docs report and a local GitHub CLI fixture. Separate processes recover the same safe context. A later commit must exit 1 with `Handoff invalid: Stale head or base` and no context on stdout. Other cases cover changed remote and baseline, issue updates, replaced and reopened prerequisites, inaccessible records, sensitive text, missing evidence and failed checks. No external service is needed for the tests.
