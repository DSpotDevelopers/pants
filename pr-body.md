Mechanism fix: compose pinned-interpreter adoption with PR and nightly qualification after prerequisite #70.

## 1. Why

Company pipeline changes need the maintained Pants build to qualify with the interpreter it will ship. The interpreter mechanism belongs to prerequisite #70; this child adopts it in PR and nightly qualification. The prerequisite's extraction repair removed unrelated wheel packaging and the workaround for its expanded test selection, leaving this child's workflow in conflict with its base. Without a composed merge, this change and its dependent #46 cannot advance with their existing history and intended compiler configuration intact.

## 2. What changes

- PR and nightly callers install the same pinned standalone interpreter; the bootstrap proof covers the existing heavy and medium runner routes.
- Preserve the child's existing qualified selection, granted-slot CPU helper, eight native Pants shards with max-parallel 1, lint once, JDK/test interpreters and guarded Docker route. No new partition, exclusion, retry, timeout or capacity change is introduced in this merge round.
- Preserve the wheel CC/LDSHARED declarations, matching compiler exports and their owning control here in the adopting child. They are intentionally absent from the extraction-only prerequisite. Keep the newer base's graph release qualification and all other base changes.
- Resolve the workflow content conflict and retain the modified shard control. The nightly control continues identifying the test step by its pytest environment, since the child has separate lint and test steps.
- Removed: the stale merge conflict and duplicate interpreter-identity control already removed by the earlier split. No new helper, exception or debt record is added.

Stack order: qualify and merge #70 into `dspot/2.33.2-patched` first, then retarget and qualify #42, then #46. Do not merge this PR into the prerequisite feature branch. This round is an ordinary two-parent merge, without rebase or force-push; #46's branch is untouched.

## 3. How it is tested

- Failing first: `git merge --no-ff --no-commit origin/fix/mechanism-standalone-python-inputs` conflicts in the PR workflow and the modified/deleted shard control at original child head `7b134badcbaacd9a81d63fbebb6ffb4d352e1c50` and prerequisite `fbe10bb9b089ae7b44a927650940c299da26b315`.
- Passing on merge `32a9aa54e848694cb9d13e3bec99e587a6515066`: `pants --no-pantsd --rule-threads-core=2 --process-execution-local-parallelism=1 lint test .github/workflows/tests:: build-support/bin/dspot_relocate_python_test.py --test-output=all` — **27 tests pass across nine targets; all eight Pants lint checks pass**. `actionlint -shellcheck= -pyflakes= .github/workflows/dspot-pants.yaml .github/workflows/dspot-pants-nightly.yaml`, `bash -n build-support/bin/dspot_release_build.sh` and `git diff --check HEAD^1 HEAD` pass. The shellcheck/pyflakes subprocesses are not run by actionlint. No broad engine suite runs. Against prerequisite #70 this head has 315 changed lines (+286/−29); the workflow and retained caller controls match the prior child bytes.
- Local checks use the cached released `2.33.2+dspot.25` executor and its real CPython 3.14.10. A local configuration disables optional Explorer and lockfile-fixture source plugins whose dependencies are absent, and selects that interpreter. Ignored native resources are temporarily borrowed from that same executor so Pants can parse source targets; these are not a new native build or source-engine qualification.
- Historical qualification of the previous child head: [branch-workflow run 46315062099](https://github.com/DSpotDevelopers/pants/actions/runs/46315062099) passed source, both bootstrap classes, build, all eight test shards and result on `7b134badcb`. It is not proof for this new merge head. Current-head CI and independent re-approval remain required.
- Current-head readback: [run 47866144578](https://github.com/DSpotDevelopers/pants/actions/runs/47866144578) has source SUCCESS and build IN_PROGRESS; aggregate is PENDING. GitHub reports the merge head MERGEABLE. This is running qualification, not a hosted green claim.
- Live surface: none. This round deploys no service and publishes no release. Hosted Docker, pyenv compilation, the complete source-configured selection and release build cannot be established by the focused local controls.

## 4. Risks and what is still unproven

The root wheel definition belongs to this adopting child and can expand stock direct-dependent selection; the child's existing qualified-selection and shard callers must be qualified on their exact head, rather than inferred from the default-branch `pull_request_target` workflow. No local full-engine success or numeric hosted resource claim is made. #70 must finish its own qualification before this child is retargeted or merged. Independent reviewer approval must be renewed after this merge. Rollback: `git revert -m 1 32a9aa54e848694cb9d13e3bec99e587a6515066`; never rewrite either branch's history.

## 5. Rules it touches

ARCHITECTURE: aligned — one interpreter/bootstrap path; no company workflows, credentials or live stores change. PANTS: aligned — owning tests run through Pants, existing native sharding and selection remain, and explicit data dependencies describe actual shell/BUILD runtime reads. No new Python loader, custom Pants plugin, source root, debt entry, guard/judge change or runner-capacity change. The maintained upstream release and its newer source fixes are preserved. Only the owner submits upstream contributions.

Evidence: [published command configuration and focused logs](https://github.com/DSpotDevelopers/pants/tree/evidence/todo-8584-queue-307). Local proof remains in the job-owned outbox with `.keep`.
