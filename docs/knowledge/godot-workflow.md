# GW-01 · Workflow planning checks

[Issue #216](https://github.com/phongtrieungo/project-crystal-1/issues/216) · [Workflow contract and commands](../../specs/godot-workflow/README.md) · [CLI regressions](../../specs/godot-workflow/test_check.py)

The checker compares a planning inventory and recorded decisions. The regression suite invokes the public CLI from a temporary directory with synthetic copies. It checks exit codes, first diagnostics and a corrected review result. An altered owner and swapped review inputs initially passed structural validation. Candidate copies now compare those fields against the repository reference as well.

Run the plan and CLI tests at the reviewed revision. Check the 13 story IDs and 23 direct dependencies against [#215](https://github.com/phongtrieungo/project-crystal-1/issues/215) independently. The plan does not certify any specialist, rendering, export, accessibility, game behavior or platform. Maintainer acceptance follows merge and is recorded on #216.
