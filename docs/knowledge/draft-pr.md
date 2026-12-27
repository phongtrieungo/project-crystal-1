# Draft PRs and review evidence

[OPT-03 #267](https://github.com/phongtrieungo/project-crystal-1/issues/267) · [Tracking](tracking.md) · [Review gates](review.md#review-gates)

Use [OPT-02](issue-start.md) to verify the issue and branch. Fetch origin, push the reviewed issue branch and obtain a [scoped-checks/1 report](scoped-checks.md) from a clean checkout of that exact commit. The tool reads the current branch and main from Git and GitHub. Run from the repository root. It never pushes code.

Prepare a local notes file outside the checkout. Replace every example with reviewed evidence. Include the environment, fixtures, negative and corrected outcomes, any additional mandatory checks, playtest assessment and handoff limits. All notes are intended for publication. Inspect them for private material.

```json
{
  "revision": "<full tested SHA>",
  "changes": "<outcome and reason>",
  "evidence": "<reproduction and durable evidence link>",
  "handoff": "<compatibility, gaps, Mac assessment and next owner>",
  "reviewer": "<reviewer>",
  "gates": [
    {"decision": "Pass", "reason": "<scope and baseline comparison>"},
    {"decision": "Changes requested", "reason": "<failing case and required fix>"},
    {"decision": "Pass", "reason": "<tracking and knowledge links>"}
  ],
  "verdict": "Changes requested"
}
```

Preview each action separately, substituting the assigned number and local paths.

```sh
python3 -B tools/draft_pr.py 267 "$report" "$notes"
# After reviewing the draft, repeat the command with --publish and its printed digest.
python3 -B tools/draft_pr.py 267 "$report" "$notes" --comment
# After human review, repeat the second command with --publish and its own digest.
```

A digest confirms the previewed content. It does not authenticate a reviewer. The reviewer supplies all three decisions and the verdict. A failed command requires Changes requested at Gate 2. Missing, incomplete or stale evidence stops publication. The tool compares selected commands with the actual committed diff. Review any extra issue-specific obligations independently.

A passing draft uses a closing link. A changes-requested draft references the issue. The tool copies the milestone, owners and relevant labels and verifies Project Crystal membership. It never submits a GitHub approval, changes draft status or merges. Link the verified review permalink back from the issue and roadmap card per the review workflow.

## Recovery and evidence

Publish serially. A readback verifies each write. After a lost response preview again. Existing matching drafts and comments return their URLs. Resolve partial tracking, conflicting comments or ambiguous history manually. For a new head, rerun checks, refresh the notes and reconcile the draft body with the printed replacement before reviewing. The tool leaves existing prose intact. It checks full SHA mentions conservatively and stops on truncated connections. GitHub reads and writes are separate operations. Recheck the head before merging.

Run `python3 -B tests/test_draft_pr.py` for the [offline fixtures](../../tests/test_draft_pr.py). A stale revision must stop before a write. A corrected synthetic revision permits separate draft and comment previews. A failed child preserves exit 17 and its diagnostic. A lost response and retry produce one draft and one comment. Fixtures exercise sequential retries and a later head. Concurrent publishers and human judgment remain outside this test.

## Player evidence in review notes

For [player-facing changes](godot-review.md), add a `player` object to the external notes. Changes under `frontend/chapter/` require that object or a nonempty top-level `no_player_effect` explanation. For other paths the reviewer determines applicability. Docs-only notes remain valid. The following synthetic fragment illustrates the expected shape.

```json
{
  "player": {
    "revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "route": "Lantern Ford to Keeper’s Hall, both profiles",
    "integration": false,
    "mac": "Defer",
    "reason": "Repeat after the Mac package is built.",
    "findings": {
      "animation": ["Pass", "Walk settled before entry."],
      "clipping": ["Pass", "Leader cleared the door."],
      "readability": ["Pass", "Prompt fit at 720p."],
      "input": ["Pass", "One press produced one arrival."],
      "navigation": ["Pass", "Exit remained reachable."],
      "pacing": ["Pass", "No repeated transition."],
      "feedback": ["Pass", "Hall title replaced the prompt."],
      "rendered": ["Pass", "Six fresh comparisons matched."]
    }
  }
}
```

Use the tested head for both revisions. Record commands, actual results, relevant inputs and evidence links in `evidence`. Each finding takes Pass, Fail, Missing or N/A and a specific explanation. Fail or Missing requires Changes requested at Gate 2 and a deferred playtest. Use N/A only where unaffected. Add a `package` finding for integration or a Mac recommendation. Integration needs a fresh Strict run. Recommend requires passing rendered and package findings plus the [Mac criteria](review.md#when-to-suggest-a-mac-playtest). The CLI checks declarations. Reviewers verify the artifacts and scope.
