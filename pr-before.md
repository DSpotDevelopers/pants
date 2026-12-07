Mechanism fix: compose the pinned interpreter with PR and nightly qualification, part 2 after #70

## Why

Our maintained Pants build must qualify changes with the interpreter and cache repair it intends to ship. #70 extracts that mechanism from this previously oversized change. This remaining part connects the PR and nightly callers to it, using the existing qualified selection and granted slot CPUs. The previous automatic jobs ran the base branch's older caller, exhausted their test deadline and left dependent #66 waiting. Both parts now fit the review limit and need approval on their new exact heads.

## What changes

- The existing PR and nightly callers use the same pinned standalone installer before invoking Pants. The PR workflow proves both admitted runner classes and retains JDK/test-interpreter provisioning and the guarded Docker route.
- The PR caller uses the already-reviewed qualified selection and existing slot-CPU helper. #70 subsequently added eight native Pants test shards (0/8–7/8), max-parallel 1 and lint once. This merge retains that topology; each partition consumes the same qualified spec file and the existing slot CPU budget. No custom shard scheme, scope change, skip, retry, deadline or runner-capacity change.
- Plain merge `57049bace5047bd437e6f054d721a73a9eaeb63d` has parents `adab07c139ef0aa6efc6a1493f4f11945539e1e2` and prerequisite `ed5d745591c7e15fdc01888af44d2dac6e9148c8`. It preserves maintained release `ab8b18b7e145c5149f9fb6db0a38d4b47b1f34af`, including its newer version, native/sandboxer and release changes.
- Remove the duplicate identity test from the caller test file. Its function is unchanged in #70's separate identity target. Against the automatic merge tree, this duplicate removal is the only extra delta. No production feature is rewritten.
- Current review size: **251 ordinary changed lines** (+217/−34) against #70 at `66997fb2146eba194a8cb8976fb4d5eaa86e9b50`, across seven workflow/config/test files. No generated/formatting exclusions. The prerequisite is separately reviewed.
- Plain merge `7b134badcbaacd9a81d63fbebb6ffb4d352e1c50` has parents `57049bace5047bd437e6f054d721a73a9eaeb63d` and #70 `66997fb2146eba194a8cb8976fb4d5eaa86e9b50`. Its one conflicted workflow retains both the caller repair and native shards; the two owning controls now require that composition. The nightly test step lookup is inherited from #70. No mechanism implementation changed in this round.

**Stack order:** independently review/qualify and merge #70 into `dspot/2.33.2-patched` first. Then retarget this PR to that maintained release, carry/recheck the exact-head evidence and merge there. Do not merge this PR into the prerequisite feature branch. This PR keeps its original branch and history; it was neither rebased nor force-pushed.

## How it is tested

Current merge `7b134badcbaacd9a81d63fbebb6ffb4d352e1c50`: red replay keeps only the old caller workflow from `57049bace5` with the composed controls, producing **2 failed / 3 passed**: missing native matrix, and lint/test still coupled rather than lint once. Resolved workflow: **25 passed across all eight workflow-control targets**, plus eight reported lint checks (Autoflake, build-deprecations, Flake8, preamble, Ruff/build-file format, Ruff check/format and visibility). No raw Python test/lint tool is used.

Command: stock scie-pants launcher with released `2.33.2+dspot.16`, `--no-pantsd --test-force --test-output=all lint test .github/workflows/tests/`. The checked-out controls and their declared YAML/BUILD/shell inputs run under cached CPython 3.14.10. Local configuration removes only the unavailable Explorer/release/lockfile-fixture source plugins and selects that real interpreter; repository files are unchanged by this configuration. This is owning-control validation using the released executor, **not a new native engine build or Docker/hosted qualification**. Commands/config and red/green logs are retained in the line’s job-owned outbox `pants-42-takeover` with `.keep`. Whitespace passes.

The following is the historical split proof, retained rather than claimed as a new source-engine run:

Replay the existing caller controls with only the two workflow YAML files restored to #70's pre-caller bytes. Source Pants reports **7 failed, 7 passed** across the three caller targets: missing installer/proof job, missing qualified-selection/tool setup, and the nightly's wrong default Python. Restore the indexed composed workflow bytes afterward; the checkout has no residual probe change.

Green on `57049bace5047bd437e6f054d721a73a9eaeb63d`:

```sh
./pants lint test .github/workflows/tests/dspot_python_bootstrap_test.py .github/workflows/tests/dspot_tests_job_tools_test.py .github/workflows/tests/dspot_nightly_test.py .github/workflows/tests/dspot_venv_identity_test.py
```

All four targets pass. Autoflake, flake8, preamble, ruff check/format and visibility pass without edits. The three caller targets also pass again after the controlled red replay (Pants reused matching local green results). No raw Python test/lint tool was run. #70 separately passes identity, relocation and release-build targets plus shell/Python lint. The identity function AST matches the original approved head.

Local source Pants uses the exact maintained-native artifact described in #70; native metadata hash matches this checkout. The checksum-pinned interpreter's real base/venv/header probes pass. No Docker daemon is available in this line's container. Hosted CI, managed image delivery and a new exact-head review are still pending.

## Risks and what is still unproven

Current prerequisite #70 is approved at `66997fb214` but its actual branch-workflow qualification [46292213889](https://github.com/DSpotDevelopers/pants/actions/runs/46292213889) fails shards 2,5,6. Shard 5 retains pyenv extension-build errors including missing `_ssl`, `_bz2` and `_ctypes`; shard 2’s custom-install inner output is truncated; shard 6’s plugin-resolver suite hits 120s after five of eight positions. Full diagnostics and exact job links: [dependency readback](https://github.com/DSpotDevelopers/pants/pull/70#issuecomment-7263244111). #70 must be repaired/qualified/merged before this PR is retargeted or lands.

Both old-head automatic runs `46274211045` (cancelled) and `46274259933` (success) are `pull_request_target`; their logs use default-main’s older broad command, not this caller’s changed workflow. Exact-head branch-workflow qualification [46315062099](https://github.com/DSpotDevelopers/pants/actions/runs/46315062099) has now completed **successfully** on `7b134badcbaacd9a81d63fbebb6ffb4d352e1c50`: source, both bootstrap classes, build, all eight native test shards and result pass. The downloaded job logs name this checkout, the pinned interpreter, the qualified spec file and native shard assignments. They qualify the changed callers and their selected controls; they do not supply the missing #70 pyenv/resolver qualification or clear earlier unrelated full-engine obligations. Previous 403s below are historical; this dispatch resolves the current permission wait. Exact-head approval is requested from developer-20 / the reviews track. The first composed hosted run must also report actual test/build memory and CPU measurements; no numeric resource claim is inferred from steps that only write the job summary.

The approval on old `adab07c139` does not approve this new merge head. Independent reviews-track approval and green checks are required on **both** new heads.

Retained hosted evidence:

- [Automatic run46233261106 / tests141258039034](https://github.com/DSpotDevelopers/pants/actions/runs/46233261106/job/141258039034) completed213 pytest targets without a recorded failed assertion before cancellation at the unchanged30-minute job limit. Its log actually runs `./pants --changed-since="$BASE" --changed-dependents=direct lint test` with local parallelism1 from the older base workflow. It never runs this branch's qualified-selection/slot-CPU caller. Source/build pass; the three failing result jobs aggregate cancelled tests. Cancellation alone is no new source diagnosis.
- [Authorized nightly46217819519 / job141205775226](https://github.com/DSpotDevelopers/pants/actions/runs/46217819519/job/141205775226) reports Coursier's240-second timeout and Buildbarn Compose exit125, `unknown flag: --project-name`, on the proart runner. [Fleet!1738](https://repo.ciberos.com/ops/fleet-platform/-/merge_requests/1738) already fixes the image source. A managed image digest and `docker compose version` receipt inside the actual job environment are still missing from its available discussion. Fleet runner-image delivery / server-manager-2 owns that installation and receipt.
- [Earlier tests141035773520](https://github.com/DSpotDevelopers/pants/actions/runs/46161604470/job/141035773520) has the separate `backend/docker/goals/run_image_integration_test.py::test_docker_run[True]` empty-stdout assertion. The nightly excludes this target; a different Docker target's success does not clear it. The qualification operator must retain this exact target's exit/stderr/stdout receipt. Coursier's stalled child/network cause also remains unmeasured.

The coordinator/authorized Actions operator owns exact-branch qualification after managed image delivery. Previous line-token dispatches returned403; no repeated dispatch, identity borrowing or machine workaround was made. Change Desk must retain these qualification conditions; focused local tests do not establish hosted success. Rollback: revert this PR's eventual release merge, then #70 if needed, preserving the branches.

## Rules it touches

ARCHITECTURE: aligned — one interpreter/bootstrap path, existing CPU-budget caller and qualified selection. PANTS: aligned — native targets and declared runtime inputs. No guard, capacity, timeout, release pin or scope exception changed. The fork remains the maintained official release plus patches. Installer/cache/relocation/compiler removal conditions are recorded in #70; these caller changes retire when that supported qualification path retires. Only the owner decides upstream submission.
