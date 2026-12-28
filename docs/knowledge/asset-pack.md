# A01-S03 · Offline presentation pack

[Issue #136](https://github.com/phongtrieungo/project-crystal-1/issues/136) · [A01 contract](../../specs/assets/README.md) · [Approved art guide](../art-direction/hd-2d.md#original-art-guide--a01-s02) · [Exporter and loader](../../tools/asset_pack.py)

Use this small v1 format to check original sprite, geometry and sound inputs before integration. It runs independently of the campaign importer, core, saves and Godot. The [evidence report](../../tests/assets/pack-report.json) covers the three A01 stories. Maintainer acceptance of the phase is tracked on [#120](https://github.com/phongtrieungo/project-crystal-1/issues/120).

## Build and verify

From the repository root with Python 3.9 or later, use an existing writable directory outside the checkout. The example creates a fresh temporary directory.

```sh
out=$(mktemp -d)
python3 -B tools/asset_pack.py build tests/assets/pack-source.json "$out/harbor.pack"
python3 -B tools/asset_pack.py verify "$out/harbor.pack"
python3 -B tests/assets/verify_pack.py
python3 -B specs/assets/check.py --case A01-S03 tests/assets/pack-report.json
```

Both CLI operations print the same normalized manifest on success. Bad input exits 1 with a diagnostic. The [integration check](../../tests/assets/verify_pack.py) builds twice, removes each temporary source and opens the pack in a new process. To inspect bytes locally, call `tools.asset_pack.load(pathlib.Path(...))` from Python. The result is the validated manifest and a dictionary of decoded payloads keyed by asset ID. The last command checks report metadata only.

## Sources

Codex authored the [editable inventory](../../tests/assets/pack-source.json) for Project Crystal from integer geometry, color values from the approved guide and an integer oscillator. No imported images, external samples or private data. Rights review covered the source recipe and synthetic test use. A12 owns any later distribution review. Keep real working media and generated outputs outside Git.

- **harbor.beacon** has two 32×48 frames in a transparent 64×48 atlas, bottom-center pivots and 180/240 ms durations. The layers draw an illuminated and a dim beacon. The asset references the plinth and ping.
- **harbor.plinth** has five vertices and six indexed triangles. Coordinates are signed integer units of 1/32 of a world unit, Y up.
- **harbor.ping** is a 600 Hz triangle with linear decay, 2,400 mono samples at 24 kHz and initial phase seed 135. No random input affects the sprite or mesh.

## Format v1

Use an integer version of 1, a stable pack ID, a positive integer revision and a shared provenance block. Include creator, inventory reference, rights scope and origin, either `project-original` or [`project-generated`](../../specs/assets/generated-art.md). Use separate packs for different provenance. Give every asset a stable ID, kind, requires list and editable source. IDs use up to 96 ASCII characters. Each dot-separated segment starts with a lowercase letter followed by lowercase letters, digits or hyphens. References must resolve within the same pack and form an acyclic graph. Keep IDs unchanged across revisions. Bump the revision for a changed delivery.

| Kind | Editable data | Encoded payload |
|---|---|---|
| sprite | Size, ordered frames with xywh rect, local pivot and ms. Ordered layers contain x, y, width, height and lowercase RGBA hex. Later layers overwrite earlier pixels. | Top-left row-major RGBA8, no padding. Rectangles must fit the atlas. Pivots may sit on frame boundaries. |
| mesh | Integer xyz vertices and ordered triples of distinct zero-based indices | Canonical JSON vertices and triangles, preserving winding |
| sound | Integer rate and sample count, tone frequency below Nyquist and uint16 phase seed | Mono signed 16-bit little-endian PCM, no header |

The exporter sorts IDs and requires lists, preserves other array order and writes compact JSON with sorted keys and ASCII escapes. SHA-256 covers the normalized source, each raw payload and the resulting manifest. The manifest retains metadata and replaces source recipes with payload digests. Keep the original recipe for seed and frequency recovery. The envelope holds the manifest, manifestHash and base64 payloads by ID. There are no timestamps or workspace paths. V1 limits each input and pack file to 32 MiB.

Build stages the file beside its destination, reloads and checks the candidate, then uses a same-filesystem atomic replace. A different pack ID or unreadable existing file blocks replacement. Use a new output name to recover from an invalid existing pack. Use one writer per destination. Checksums detect corruption. Authorship, signatures, crash durability and release readiness require separate evidence.

## Reproduction evidence

Baseline `eea6fa83f0085561f3afb87df3947da2fb3177bc`. See #136 for the tested head. macOS 27.2.1 ARM64, Python 3.15.2 standard library, exporter `crystal-assets/1`. The integration check expected identical normalized manifests, raw payloads and pack bytes across clean builds. It also checked the two beacon colors, transparent background, mesh winding and tone polarity and decay. Reordering assets and dependencies reproduced the pack. Changing the seed changed only the sound payload. Restoring the original reproduced the same bytes.

| SHA-256 input | Digest |
|---|---|
| Editable JSON file | `4a1e99a50742559f09e2e031266b31a3458e604d7b49776a26596a938565cf22` |
| Normalized source | `202479f96cedc06561056e4ff375b1ac07da179cc7196445e2beaea4e307458b` |
| Manifest | `16cd90bf22921a613f3a7a1e7f0a30f2ad8820d0ef0d9e4ee10d11aa5e77c9f3` |
| Sprite | `1f132105912584f1c3543095deb85ca92c8006dea6d2a5e1bcdbc0c892c0d8cc` |
| Mesh | `0fcc29983773c617efeed782a6b6a32db4ad0e1035c0d1dd58c9880ebaac05a5` |
| Sound | `6e114b9cd64baeb41d5a8b35333d173fd0ec4a2a614d1967c87dbb6805645ce5` |
| Whole pack | `59d484afece93e09805ca4e2a39d26ba65e7cb327ad620b3ba76bfa490bcdc49` |

## Failure and recovery

Deleting provenance initially failed the diagnostic assertion because the build returned “invalid manifest”. The corrected validator reports “missing provenance” before general schema checks. Duplicate beacon IDs fail during indexing. Moving the second frame to x=33 exceeds width 64 and fails at the frame bounds check. Removing the sound fails on the missing harbor.ping reference. Blank creator, unknown origin, cycles, invalid triangle indices, a Nyquist tone and a different destination identity also exit 1.

The test separately damages the staged manifest revision, removes a payload and changes sprite bytes. Verification rejects each at the manifest checksum, exact ID set or payload checksum respectively. The existing pack survives all 13 cases byte for byte. A corrected export and reload exit 0. No renderer, audio playback, animation, production art or platform packaging was verified here.
