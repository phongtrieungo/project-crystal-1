# Phase 04 platform and release evidence v1

Planning proposal [#103](https://github.com/phongtrieungo/project-crystal-1/issues/103) for [#26](https://github.com/phongtrieungo/project-crystal-1/issues/26). Follow the [roadmap](../../docs/development-roadmap.md), [product targets](../../docs/product/specification.md#3-non-functional-requirements), [architecture](../../docs/architecture/system-design.md#platform-specific-constraints), [ADRs](../../docs/adr/README.md) and [test strategy](../../docs/testing.md). No target gains support from this proposal. Require contract review and merge before implementation. The maintainer owns platform decisions and publication.

The [Chapter 01 portability plan](../chapter-01/design-decisions.md#dd-04--early-portability-rehearsal) proposes an early Windows and Android rehearsal. PH4-S02 still governs target approval. PH4-T02 and PH4-T04 require their own release evidence.

## Evidence responsibilities

| Scenario | Owner and observable result |
|---|---|
| PH4-S01 | Planning supplies this checker and isolated synthetic self-test. |
| PH4-S02 | Maintainer records allowed integrations, toolchains, build commands, minimum devices and versions, measurable budgets and exclusions for each target. Revisit prototype-only decisions explicitly. |
| PH4-S03 | Provenance reviewer traces every shipped code, tool, font, art, audio and content file to approval, notices and a digest. Reject unknown or restricted files. |
| PH4-S04 | Storage owner exercises local pack validation, offline save, process restart, interruption, recovery, migration and incompatible loads without mutation. |
| PH4-S05 | Presentation owner verifies remapping, controller, keyboard and touch as applicable, scalable text, responsive layout and reduced motion across representative scenes. |
| PH4-S06 | Performance owner measures sustained frame times, memory, initial load and preloaded transitions under the applicable quality profiles. Compare ordered events and canonical hashes across settings. |
| PH4-T01 / T02 / T03 | Desktop owners test macOS ARM64, Windows x86-64 and Linux x86-64 respectively on clean installations. |
| PH4-T04 / T05 / T06 | Target owners test Android ARM64, iOS and Web respectively. Exercise lifecycle, persistence and offline restart on named device and browser versions. |
| PH4-R01 | Packaging owner reproduces candidate artifacts, checks digests and notices, and reruns smoke tests on each final package. |
| PH4-R02 | Maintainer reconciles the [accepted campaign evidence](../../docs/knowledge/phase-03-proof.md), target evidence, gaps, release notes and supported list on one candidate. |
| PH4-R03 | Release owner verifies explicit approval, published downloads, notices and offline smoke results. Stop before distribution without authorization. |

## Report protocol

Use [synthetic.json](synthetic.json) only as a schema example. Supply a JSON object with integer version 1, a lowercase 40-digit candidate Git SHA in `revision` and a `cases` object keyed by full scenario ID. Each row repeats that candidate revision and carries a nonempty evidence reference. Use one row per ID. The reference must resolve for reviewers to commands, environment, exact artifacts, expected and actual results, diagnostics, measured values, skips and owner. Keep private material outside Git and publish only reviewed summaries. A shared row requires status `pass` and evidence across every applicable target.

A target row names its exact target. For `pass`, identify the device matrix and build, then set each of the following fields to true only after the corresponding test passes on every claimed configuration. The installer and launcher cover `install`, supported input paths cover `controls`, S04 covers `storage` and `offline` after import with a denied network control, and repeated core hashes and events cover `replay`. S05 and S06 supply `accessibility` and `performance`. Failure or missing evidence blocks the claim. A maintainer-approved `excluded` row requires a reason, owner and linked disposition. It records a gap and never contributes to support.

Run from the root with Python 3.

```sh
python3 specs/phase-04/check.py --self-test
python3 specs/phase-04/check.py --case PH4-T01 report.json
python3 specs/phase-04/check.py --case PH4-R02 report.json
python3 specs/phase-04/check.py report.json
```

A scoped shared or target check validates its own row. Release checks include every shared and target row and preceding release gates. R02 requires at least one passing target and an exact `supported` list in T01–T06 order. A full report also requires R03. Exit 1 identifies an invalid report. Exit 0 verifies consistency only. Reviewers independently inspect the linked evidence, run the actual builds and follow the [three gates](../../docs/knowledge/review.md). The checker cannot authorize publication or validate the truth of attestations.
