# Generated art rule

[Issue #304](https://github.com/phongtrieungo/project-crystal-1/issues/304) · [ADR-019](../../docs/adr/README.md#adr-019--recorded-generated-art) · [Asset contract](README.md)

On 2026-12-28 the maintainer approved a plan to move the Chapter 01 cast to PixelLab art. The maintainer accepted this rule the same day in [#309](https://github.com/phongtrieungo/project-crystal-1/pull/309). It approves no picture. Each one still needs its own review.

## Two origins

| Origin | Meaning | Source kept in the repository |
|---|---|---|
| `project-original` | Drawn by project code or by hand | Editable source that rebuilds the output |
| `project-generated` | Made for this project with an approved generation service | The final PNG and its generation record |

Never declare generated art as `project-original`. Hand edits to a generated picture do not change its origin. Keep the two origins in separate packs.

PixelLab is the only approved service, and only for characters, opponents and their animation. Another service or another kind of asset needs a new decision. Everything else stays `project-original`.

## Generation record

A committed picture can be rebuilt into the game exactly. It cannot be generated again exactly, so the PNG is the source. Commit one JSON record beside the pictures.

| Field | Content |
|---|---|
| `version`, `origin`, `service` | 1, `project-generated` and the service name |
| `terms` | URL, last-updated date and the date they were read |
| `pictures[].file`, `sha256` | Path from the repository root and digest of the committed PNG |
| `pictures[].steps[]` | Tool, job or character ID, date, exact prompt and settings, in order |
| `pictures[].references[]` | Every picture given to the service, by path or ID. Use an empty list for none. |
| `pictures[].edits` | What was changed by hand, or `none` |

Record IDs, never service links, because links carry account IDs. Keep keys out of the repository.

- **Inputs.** Give the service only prompts and pictures made for this project. Never send ROM content, extracted art, another game's sprites, a real person's likeness or an artist's name.
- **Before animating,** compare every still direction with the front view. Gear stays in the same hand, so a mirrored view is not a substitute.
- **In play.** The game never calls the service. Pictures ship inside the build under [ADR-018](../../docs/adr/README.md#adr-018--no-network-dependent-gameplay).

## License reading

Read on 2026-12-28 from the [PixelLab terms](https://pixellab.ai/termsofservice), last updated 2026-10-30, and the notes under its public prices. This is a reading for planning and not legal advice.

- The user owns the output and may use, modify and distribute it, commercially or not (sections 1.3 and 3.3).
- The output may not train AI models without permission (sections 1.2 and 3.3).
- The user is responsible for infringement (section 3.3).
- Section 4.1 also applies the CreativeML Open RAIL-M license. It claims no rights in the output and restricts harmful uses.

**Open questions.** The terms do not mention public repositories or say whether generated art can be protected by copyright. This repository is public and has no license file, so nothing yet tells readers about the training limit. The maintainer owns these questions. Resolve them with [A12](https://github.com/phongtrieungo/project-crystal-1/issues/131) and ADR-015 before any release. Read the terms again before a release or when their date changes.

## Checks

```sh
python3 -B specs/assets/generated.py --self-test
python3 -B specs/assets/generated.py path/to/record.json
```

In an [evidence report](README.md#verification), a row with origin `project-generated` also names its record in `generation`. The checks establish that a record is complete and matches its pictures. They cannot tell whether an undeclared picture was generated, clear rights or judge the art.
