# Phase 03 dependency sync

[Operations #100](https://github.com/phongtrieungo/project-crystal-1/issues/100) moves the local dependency refresh for [Phase 03](https://github.com/users/phongtrieungo/projects/9/views/3) to [GitHub Actions](../../.github/workflows/phase03-dependencies.yml). Baseline `972b2bc5b02986db7b6913172dd2e66839b9d3d4`. This changes tracking only.

## Operation

The [sync script](../../tools/phase03_dependencies.py) reads direct children of #25 in the Project, including completed stories. Native issue relationships own both columns. An issue's prerequisites populate **Depends on** and its downstream issues populate **Required by**. Empty sets display an em dash. The job compares before writing and checks updated values against fresh reads. It never edits relationships, status or membership.

The schedule requests runs at minutes 13 and 43 UTC. GitHub may delay scheduled jobs. For an immediate refresh, run `gh workflow run phase03-dependencies.yml --ref main` after merge. Scheduled and manual jobs share one concurrency group. Pull requests run only synthetic tests. No laptop is needed after activation.

1. The maintainer stores a dedicated, expiring classic token with the `project` scope as the repository Actions secret `PHASE03_PROJECT_TOKEN`. This user-owned Project is private and the source repository is public. Keep credentials out of issue bodies, logs and local files. See [GitHub Project authentication](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions).
2. After review and merge, dispatch on main. Check the **sync** job ran, its story count matches the view and it verified the result. Record the run URL and SHA on #100. Pause the local Codex automation **Sync Phase 03 dependencies** only after that success.
3. On failure check token expiry, Project access, view filter and field identities. Incomplete reads or private dependencies halt the plan before any writes. For partial writes, correct the cause and rerun. If necessary disable this workflow and resume the local fallback. Rotate the credential before expiry.

## Evidence and limits

From the repository root with Python 3 and authenticated GitHub CLI, run the following checks.

```sh
python3 -m unittest discover -s tests -p test_phase03_dependencies.py -v
python3 tools/phase03_dependencies.py
```

The first command exercises synthetic additions, deletions, pagination, scope checks and unsuccessful read-back. Five tests passed on macOS ARM64. The synthetic comparison initially returns 1 with three stale cells. Applying the changes updates three cells, removing one edge updates two, and a repeat writes zero. The second command is read-only and exits 1 on differences or error. The live comparison found 12 stories and zero differences. Only the Actions run with the dedicated secret can establish hosted operation. Record the candidate and review links on #100.
