# Verified knowledge and merge publishing

**Status.** Proposed for maintainer review. This design extends the [existing three gates](review.md) and [technical-concept](technical-concept.md).

## Source of truth

| Question | Authoritative record |
|---|---|
| What should the game do? | The applicable versioned product or behavior specification. A decision record supplies the rationale and approved exceptions. |
| What is currently implemented and verified? | A reviewed claim on main, indexed by technical-concept, with an exact tested revision, an observable assertion and reproducible evidence. |
| What work is approved, blocked or in review? | The work issue and delivery review, linked to their milestone. The Project card records the maintainer's phase decision. |
| How can a reader find the answer? | The Wiki is a generated guide to accepted claims. Its links resolve back to versioned files and verification evidence. |

Keep implementation and its knowledge record in the same PR. Preserve old results by linking their successors. Record disagreements as triage items with links to both sources. A discrepancy between expected and observed behavior requires a finding or an approved decision before it becomes a new contract.

## Small, searchable claim records

Start with one Markdown file per independently verifiable claim. Use machine-readable metadata for routing and a short body for rationale and reproduction. Extend the existing technical-concept index with stable IDs and subsystem links. Agents can search names, IDs, platforms and terms using Git before a separate retrieval service is warranted.

| Field | Meaning |
|---|---|
| Identity and scope | Stable ID, claim kind, subsystem, explicit assertion, applicable platform, rules profile and versions. |
| Disposition | Proposed, verified, refuted, blocked or superseded. Only current verified claims enter the generated verified index. A verified observation can establish that an experiment failed. |
| Dependencies and conflicts | Owning spec or ADR, affected contracts, and any claim superseded by this record. |
| Expected result | Observable passing criteria agreed at triage. Record important negative cases and non-goals. |
| Evidence | Fixture or input identity, test or reproduction command, environment, expected and observed outcomes, immutable tested revision, CI run or durable report, and coverage limits. |
| Traceability | Work issue, delivery PR, delivery review, and milestone. GitHub supplies the reviewed head SHA and merged revision. Record a distinct upstream SHA when the experiment uses a dependency. |

Use durable summaries and links to tests in the repository. CI artifacts can expire, so preserve the reproducer and the evidence needed to repeat high-value results. Store sanitized findings for private inputs.

### Example from the existing browser audit

The assertion is that a single-threaded Godot 4.6.1 Web export in the tested Chrome profile restores a two-step **synthetic** checkpoint through the JavaScript bridge. The expected digest after reload is 9604. The report records the pinned candidate, browser, exact commands, and observed digest. Evidence supports this fixture and environment. Web GDExtension and gameplay saves have separate claims with their own acceptance criteria. [Browser audit](../../research/upstream_audit/browser-feasibility.md) · [PR #10](https://github.com/phongtrieungo/project-crystal-1/pull/10) · [Review #11](https://github.com/phongtrieungo/project-crystal-1/issues/11)

## Triage before assigning implementation

1. Search the latest main for the behavior, affected subsystem, platform, rule profile, ADR and open issues. Cite the governing specification and applicable claim IDs. Record the baseline revision and any contradictory results.
2. Describe the user-visible outcome, preserved invariants, and at least one case that would falsify the proposed behavior. For corrections, capture expected versus observed behavior on the baseline. For new behavior, use a failing acceptance case or a concrete comparison of candidate approaches. For discovery, state the experimental question and evidence required.
3. If an assumption changes a contract or architectural choice, record the decision before assigning implementation. Use a short discovery issue when competing approaches materially change compatibility, portability or effort. Routine, reversible implementation choices can remain with the agent.
4. Give the implementing agent the claim IDs, acceptance cases and scope. The reviewer reruns the acceptance cases or checks trusted CI for the exact proposed revision. Include a negative case and relevant regression checks. User-facing changes may need an observable scenario beyond unit tests.

## Verification and publishing

| Stage | Responsibility | Expected effect |
|---|---|---|
| Gate 1 · Scope and conflicts | Reviewer checks the baseline, acceptance criteria and any intentional changes. | Unresolved conflicts return to triage. |
| Gate 2 · Verification | CI runs executable checks. The reviewer independently examines the criteria, test quality and results for the exact head SHA. | A green build supports the checks that ran. Manual or skipped coverage remains explicit. |
| Gate 3 · Workflow and handoff | Reviewer checks claim metadata, coverage boundaries and supersession. | The merged PR contains the record and a traceable review. Recheck affected gates when the head or relevant baseline changes. |
| After merge · Publish | A GitHub Action reads accepted records from main and regenerates the Wiki index and a managed evidence block on the matching Phase card. | Retrying produces the same content. A publishing failure is visible in Actions. Maintainers still decide phase status and adoption. |

Start with a read-only PR check that validates claim metadata, links and the declared verification path, and shows a preview of the proposed output. Implementation PRs reference their claim changes or state why they establish no new durable fact. A structural check cannot verify the truth of a claim. Make the check required only after the maintainer validates it on representative PRs.

For the publisher, trigger on a merge into main and support a manual reconciliation run. Regenerate from current main on every run so a missed event or partial update is recoverable. Accept a claim for publishing only when trusted GitHub review or reviewer attestations cover the exact PR head and the record is now on main. A checkbox in author-edited text alone cannot establish approval. Keep writer credentials separate from PR checks. Run trusted publisher code with claim text treated as data. The Wiki publishes public summaries only. The Project update modifies its managed evidence block and preserves the human decision and status. Use stable claim IDs so retries and supersession do not create duplicate entries.

## Pilot acceptance

- Recreate the existing browser evidence as one claim and verify its preview points to the same candidate, report and review.
- Reject a missing reproducer, a stale attestation, an unresolved conflict, or a claim outside the evidence scope during review. The automated check handles machine-detectable cases and the reviewer handles judgment.
- Run the publisher twice and confirm the Wiki and Phase card have one entry with identical content. Simulate one downstream write failure and confirm a reconciliation run repairs it.
- Confirm the user's Project and Wiki can be written using dedicated credentials approved for those destinations before enabling publication. [GitHub Projects automation](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions) · [GitHub Wiki editing](https://docs.github.com/en/communities/documenting-your-project-with-wikis/adding-or-editing-wiki-pages)
