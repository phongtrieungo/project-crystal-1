# Revision-gated local content import

[Work issue #33](https://github.com/phongtrieungo/project-crystal-1/issues/33) · [Phase card #23](https://github.com/phongtrieungo/project-crystal-1/issues/23) · [Phase 01 contract](../../specs/phase-01/README.md) · [ADR-001, ADR-004, ADR-013, ADR-014 and ADR-018](../adr/README.md)

P02 compatibility baseline `9eefe3f0c2d189f5a1e133d639a4597a1e975086`. The independent import path uses the original synthetic fixture named in IMPORT-01. It preserves the existing checkpoint format and core ABI.

## Import and load boundary

The [local importer](../../tools/local_import.py) opens a local file, reads at most the catalog maximum plus one byte and looks up length and SHA-256 before mapping a revision to semantic data. The built-in public catalog contains only `synthetic:corridor-v1`, corresponding to the literal UTF-8 bytes `crystal-test-pack-v1` without a newline.

The importer writes one JSON manifest with schema 1, pack key `corridor-v1`, source revision identity, and ordered stable IDs `arena`, `corridor`, and `dummy`. It stages the file inside the destination directory, syncs it, then publishes with an atomic replacement. Unsupported bytes are rejected before publication. The loader reads and validates the persisted manifest by pack key without opening the original input. Import and load require local files and use no network. IMPORT-01 exercises these same code paths through the headless adapter.

Use the CLI with an output directory outside the checkout:

```sh
python3 tools/local_import.py --pack-dir /tmp/crystal-packs import tools/fixtures/phase-01/cleared-revision-v1.fixture
python3 tools/local_import.py --pack-dir /tmp/crystal-packs load corridor-v1
```

## Machine-verifiable definition of done

On macOS, run from a clean candidate revision:

```sh
python3 tests/phase-01/verify_import.py > /tmp/crystal-import-evidence.json
```

| Check | Observable result |
|---|---|
| Synthetic oracle | ABI-01, TRACE-01, SAVE-01 through SAVE-03 and IMPORT-01 pass with a native build from an empty build directory. |
| Package inventory | `make phase01-package` emits a candidate tooling archive. The verifier checks its actual file list and per-file SHA-256 digests against the explicit cleared list and manifest. The only fixture is the original synthetic marker. Disposable archives with an unlisted test fixture or a boolean schema version are rejected. |
| Revision rejection | The packaged CLI rejects a same-length unknown input and leaves the published file set and bytes unchanged before and after a valid import. |
| Offline load and validation | In a separate Python process that denies socket operations through an audit hook, the packaged CLI loads the stored pack after removal of its original input. The same loader rejects an invalid manifest. |
| Evidence | JSON records the exact revision, environment, fixtures, commands, exit statuses, diagnostics and coverage limits. |

Verification covers the synthetic catalog, native Apple Silicon tooling and the process-level offline test. Private supported-revision acceptance remains **pending an approved independent input**. The separate [private acceptance path](#private-original-content-acceptance) records such a run without publishing its contents. #34 owns the pack-to-core and full phase acceptance checks.


## Private original-content acceptance

Use this path with original metadata you are authorized to use. It is a Project Crystal source format for independent content. It does not decode a ROM, copy a reference game, or install data into the native core. Pack-to-core integration remains a separate Phase 01 check.

Keep the source, approval, wrong-revision control, decoded packs and raw test output outside the repository. The private approval file is supplied by the maintainer. It is separate from the built-in synthetic catalog. An approval pins one private revision and does not permit reuse of upstream files.

The v1 source has fields `schema` (integer 1), `pack` (local ID), and a nonempty `entities` array. Each entity has a unique `id` and a `kind` of `arena`, `map` or `actor`. IDs start with a lowercase letter and contain up to 64 lowercase letters, digits and hyphens. The source is canonical UTF-8 JSON with keys sorted, compact separators, and one final newline. The proof source is limited to 32 KiB. For an original authoring JSON file, the following command produces the byte representation to approve:

```sh
python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin), sort_keys=True, separators=(",", ":")))' \
  < /local/original/source.json > /local/original/approved-source.json
```

The maintainer creates a local approval JSON with integer `schema: 1`, a unique `revision` such as `private:opening-area-v1`, the source `pack`, its exact byte `size`, and its lowercase `sha256`. Use `wc -c` and `shasum -a 256` on the finalized source. The public `corridor-v1` pack ID is reserved. Approving a digest pins bytes. Provenance and permission remain the maintainer's decision.

The import gate checks length and digest before parsing. The loader reconstructs the canonical source from the stored semantic entities and checks the approved digest again. The original source file is unnecessary on load, and edits to the published pack fail validation.

Run the acceptance command at a clean candidate revision. Supply a distinct file with wrong bytes for the rejection check:

```sh
python3 tests/phase-01/verify_private_import.py \
  --approved-revision /local/original/approval.json \
  --source /local/original/approved-source.json \
  --wrong-source /local/original/wrong-revision.json \
  > /tmp/crystal-private-import-evidence.json
```

The command checks rejection before and after import, verifies that the key and prior pack bytes stay intact, and loads in a fresh process with socket operations denied after removing the staged source. It also checks rejection of modified semantic contents. The JSON reports the revision identifier, command shape, exits and assertions without paths, hashes, entity IDs, or source bytes. Redact any sensitive revision name before sharing the report.

Use `--generated-control` to verify the tooling with temporary original inputs. That report always records `private_acceptance: false`. For actual acceptance, supply the maintainer-approved source and wrong-revision control, then review the sanitized operator report before closing #33.
