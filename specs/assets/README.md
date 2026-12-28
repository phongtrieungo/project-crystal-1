# Original asset production contract v1

Accepted planning contract [#132](https://github.com/phongtrieungo/project-crystal-1/issues/132) for the [HD-2D direction](../../docs/art-direction/hd-2d.md). Each phase has three ordered stories. The [scenario register](cases.json) records direct story dependencies, expected observations and a regression to detect. The maintainer accepts each phase after review. Production requires an assignment and reviewed prerequisites.

| Phase | Project view | Entry phases | Outcome |
|---|---|---|---|
| [A01](https://github.com/phongtrieungo/project-crystal-1/issues/120) | [Art direction and asset pipeline](https://github.com/users/phongtrieungo/projects/9/views/5) | None | Define and validate original HD-2D style, authoring conventions, reproducible exports and provenance. |
| [A02](https://github.com/phongtrieungo/project-crystal-1/issues/121) | [Characters and animation](https://github.com/users/phongtrieungo/projects/9/views/6) | A01 | Deliver original four-direction heroes, promoted classes, NPCs and readable battle animation. |
| [A03](https://github.com/phongtrieungo/project-crystal-1/issues/122) | [Natural environments](https://github.com/users/phongtrieungo/projects/9/views/7) | A01 | Build seamless terrain, vegetation, coastlines and animated water for synthetic maps. |
| [A04](https://github.com/phongtrieungo/project-crystal-1/issues/123) | [Towns and buildings](https://github.com/users/phongtrieungo/projects/9/views/8) | A03 | Assemble readable modular streets, buildings, bridges and accessible interiors. |
| [A05](https://github.com/phongtrieungo/project-crystal-1/issues/124) | [Caves and dungeons](https://github.com/users/phongtrieungo/projects/9/views/9) | A03 | Dress traversable caves, ruins and hazardous rooms without obscuring navigation. |
| [A06](https://github.com/phongtrieungo/project-crystal-1/issues/125) | [Monsters and bosses](https://github.com/users/phongtrieungo/projects/9/views/10) | A02 | Create distinctive original enemy families, boss silhouettes and event-driven animations. |
| [A07](https://github.com/phongtrieungo/project-crystal-1/issues/126) | [Vehicles and world objects](https://github.com/users/phongtrieungo/projects/9/views/11) | A03 | Present travel modes, docking and landmarks in sync with authoritative map state. |
| [A08](https://github.com/phongtrieungo/project-crystal-1/issues/127) | [Magic and visual effects](https://github.com/users/phongtrieungo/projects/9/views/12) | A06 | Make spell, hit, healing and status events readable at different speeds and motion settings. |
| [A09](https://github.com/phongtrieungo/project-crystal-1/issues/128) | [UI and icons](https://github.com/users/phongtrieungo/projects/9/views/13) | A01 | Produce a scalable interface kit, portraits and original icons with accessible interaction states. |
| [A10](https://github.com/phongtrieungo/project-crystal-1/issues/129) | [Music and sound effects](https://github.com/users/phongtrieungo/projects/9/views/14) | A01 | Compose original themes, synthesize effects and mix event-driven audio without external samples. |
| [A11](https://github.com/phongtrieungo/project-crystal-1/issues/130) | [HD-2D integration and polish](https://github.com/users/phongtrieungo/projects/9/views/15) | A04, A05, A07, A08, A09, A10 | Integrate all art and audio in a playable showcase and verify readability, performance and deterministic behavior. |
| [A12](https://github.com/phongtrieungo/project-crystal-1/issues/131) | [Asset verification and release](https://github.com/users/phongtrieungo/projects/9/views/16) | A11 | Audit origin, regressions and reproducibility and hand a cleared asset manifest to Phase 04. |

## Boundaries

- **Authors** create original designs, geometry, textures, score, synthesis patches and interface elements. Characters and opponents may instead use recorded PixelLab art under the [generated art rule](generated-art.md). No downloaded art packs, copied designs, extracted data or sample libraries. Preserve editable sources, parameters, tools, versions, seeds where relevant and output digests in approved storage. Use original synthetic public fixtures. Keep private inputs and captures outside Git.
- **Art direction** tests the proposed scale and palette before freezing dimensions. Apply the [architecture](../../docs/architecture/system-design.md) and [ADRs](../../docs/adr/README.md). Renderers and audio consumers follow semantic events. The core owns collision, quest flags, turn order and RNG. Compare the same commands with changed quality, playback speed, reduced motion and audio disabled.
- **Reviewers** check actual sources and output, licensing, reproducibility, device limits and failed and corrected observations. Require stable content IDs and versioned pack manifests. A12 supplies evidence to [Phase 04 provenance](https://github.com/phongtrieungo/project-crystal-1/issues/107) and [packaging](https://github.com/phongtrieungo/project-crystal-1/issues/117). No licensing, dependency, platform or publication decision follows from this plan.

## Verification

For A01-S03 use the [offline pack guide](../../docs/knowledge/asset-pack.md) to build and load the synthetic fixture and check failure recovery. For A02-S01 use the [role references and native-scale review](../../docs/knowledge/role-designs.md) to check the six base and promoted pairs. [A02-S02 field motion](../../docs/knowledge/field-motion.md) tests four-direction animation against native field snapshots in a separate Godot scene.

Run from the repository root with Python 3.

```sh
python3 specs/assets/check.py --self-test
python3 specs/assets/check.py --case A03-S03 report.json
python3 specs/assets/check.py report.json
```

Use the [synthetic record](example.json) as a format example. Each report has integer version 1 and a records object keyed by scenario. A scoped check requires the named scenario and its transitive prerequisites. A full check requires all 36. Each row names the author, identifies project-original origin, or [project-generated](generated-art.md) origin with its generation record, and references the source inventory, rights review, reproducible evidence and negative case. For planning records, reference the authored specification and review. Cite prior reviewed evidence for prerequisites. Set result to pass only after reproducing the specified observations.

The checker exits 1 on an invalid or missing record. It checks metadata coverage and declared origin. It cannot establish authorship, clear rights, inspect media or verify a performance claim. Review the referenced evidence under the [three gates](../../docs/knowledge/review.md) and [testing strategy](../../docs/testing.md). Include candidate SHA, platform, fixture provenance, commands, expected and observed results, known gaps and responsible owner.
