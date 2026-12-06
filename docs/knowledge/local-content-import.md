# Revision-gated local content import

[Work issue #33](https://github.com/phongtrieungo/project-crystal-1/issues/33) · [Phase card #23](https://github.com/phongtrieungo/project-crystal-1/issues/23) · [Phase 01 contract](../../specs/phase-01/README.md) · [ADR-001, ADR-004, ADR-013, ADR-014 and ADR-018](../adr/README.md)

P02 compatibility baseline `9eefe3f0c2d189f5a1e133d639a4597a1e975086`. The independent import path uses the original synthetic fixture named in IMPORT-01. It preserves the existing checkpoint format and core ABI.

## Import and load boundary

The [local importer](../../tools/local_import.py) opens a local file, reads at most the catalog maximum plus one byte and looks up length and SHA-256 before mapping a revision to semantic data. The only catalog entry in this scoped delivery is `synthetic:corridor-v1`, corresponding to the literal UTF-8 bytes `crystal-test-pack-v1` without a newline.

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

Verification covers the synthetic catalog, native Apple Silicon tooling and the process-level offline test. Private supported-revision acceptance is **blocked**. The fixture catalog contains only the synthetic revision, and no private input was accessed. #34 owns the pack-to-core and full phase acceptance checks.
