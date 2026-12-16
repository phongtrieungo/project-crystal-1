# Asset production planning

[Planning #132](https://github.com/phongtrieungo/project-crystal-1/issues/132) maps the [asset contract](../../specs/assets/README.md) onto the [HD-2D baseline](hd-2d-presentation.md) at `eba7e0866e66187dc2a987abb866d78c31e4ba57`. The proposed evidence checker validates declared provenance and prerequisite coverage across twelve phases. Existing renderer and licensing limits remain unchanged.

On macOS ARM64, Python 3.15.2, run `python3 specs/assets/check.py --self-test`. All 36 synthetic scenarios pass and 144 mutations are rejected. Run `python3 specs/assets/check.py --case A01-S02 specs/assets/example.json` to see exit 1 at the missing A01-S02 record. Scoping that one-record example to A01-S01 returns 0. The example contains synthetic metadata only. No media has been produced or cleared. See #132 for the planning PR and review.
