# Chapter 01 planning evidence

[CH01-01 #194](https://github.com/phongtrieungo/project-crystal-1/issues/194) tracks the exact revision and PR review for [The Fading Light](../../specs/chapter-01/README.md) under [#193](https://github.com/phongtrieungo/project-crystal-1/issues/193). The [Phase 03 exit record](phase-03-proof.md) establishes an offline prototype with one arrival tile per region. Walkable interiors, active enemies and chapter persistence require separate deliveries.

## What the checker establishes

At baseline `1608db2d45615f91e9a9c105d6769043947b41b5`, no chapter contract existed. The new [planning register](../../specs/chapter-01/cases.json) maps 12 issues to their observations and direct prerequisites. Every story feeds CH01-12. The four playtests assign one primary checkpoint to each delivery after design. Project columns show a snapshot of the native GitHub dependencies. Scheduled workflows remain disabled.

Run the [planning checks](../../specs/chapter-01/README.md#planning-checks) from the repository root. The synthetic trace exercises both mirror orders. With a premature road opening the checker reports step 9. With an extra nine coins it reports step 13. Removing PT-03 names the missing checkpoint. Adding a forward dependency identifies CH01-02. The intact records pass.

These observations apply to the design records only. The checker cannot measure difficulty, duration, accessibility, asset quality, device behavior or player comprehension. Keep the original prototype saves isolated. The maintainer approved the story direction on #194. The maintainer approved the [Chapter 01 Mac field build](chapter-01-field.md) on #198 under ADR-002, ADR-012 and ADR-017. No game binaries, private input, art or new dependencies are needed.

## Map verification

[CH01-02 #195](https://github.com/phongtrieungo/project-crystal-1/issues/195) extends the approved chapter at `153793a6eb2e5f62576b164f129e82f1a34423d5` with [the v1 atlas and verification commands](../../specs/chapter-01/maps.md). The checker validates marked thresholds and point IDs, floods walkable cells on each map, checks the available regions after each unlock and walks a continuous route through the Warden shortcut and Sen's hand-in. The left-first route takes 329 cardinal steps, excluding interactions and crossings. The opposite mirror order also reaches the signpost. All 22 directed transitions have safe arrivals.

Isolating (8,7) in Lantern Ford must identify the hall return tile. The checker also rejects a stair arrival on the door itself, a prematurely open Warden passage and a harbor gate without restoration. Restoring the manifest passes. The offline preview reads that same manifest. These checks cover original planning geometry only. CH01-04 owns rendered visibility. CH01-05 owns the runtime movement, collision and save tests.
