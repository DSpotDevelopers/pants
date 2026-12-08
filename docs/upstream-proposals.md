# Pants upstream proposals — owner review

Queue item **813**, **TODO-9828**; revalidates the inventory and the native qualifications from items 800 and 802 / TODO-9952. Snapshot: 8 December 2026. **Incomplete: do not submit these proposals yet.** Nothing was opened or commented upstream. No release, release branch, guard or judge was changed.

**Publication:** all 33 proposal branches and this review branch are published to `DSpotDevelopers/pants`. Each proposal below names its exact head and cross-fork compare link. No PR was opened, including in the fork. The owner alone opens anything upstream.

Upstream base: [`b8045d5daa655a7dbb70f533ff7e6f575d5df138`](https://github.com/pantsbuild/pants/commit/b8045d5daa655a7dbb70f533ff7e6f575d5df138), fetched from `pantsbuild/pants main`. Fork range audited: `release_2.33.2` through `2.33.2+dspot.26` (`9ed8916ce`), including fixes introduced in `.1`, not just the exclusive `.1..26` range. The `.15` release tag does not exist; its intended numbering is not treated as source evidence.

**Counts:** 43 product decisions: **33 still-needed proposals, three already upstream, seven not proposed**. All **33 proposal branches are prepared and published**. **29 branches have the requested passing focused qualification**; **four remain blocked**: two require system UnZip installation and two require a Docker daemon. Of the eleven native-dependent branches, nine pass their listed qualification and two compile with passing daemon-free tests but lack Docker integration proof. Passing focused tests do not establish full upstream submission readiness.

## Revalidation for owner review

`git ls-remote https://github.com/pantsbuild/pants.git refs/heads/main` still returns `b8045d5daa655a7dbb70f533ff7e6f575d5df138`. All 33 proposal heads match the previously published qualification heads, so their recorded results remain attached to the same code. `git merge-base --is-ancestor` succeeds for current main and every proposal, and for every stated prerequisite and its child. No rebase or proposal-code change was necessary. Each proposal adds a note to the existing `docs/notes/2.35.x.md`; direct incremental compare links below separate stacked fixes from their prerequisites. Every incremental diff is below 400 changed lines.

The audit includes all 26 active numbered entries in `.26`'s `DSPOT-PATCHES.md` (1–27 except the removed 26), the six reverted behaviors, and the five unnumbered product changes: duration sharding, three Docker executor fixes, and test reports. Splitting the multi-part entries 8, 9 and 18 gives the 43 decisions below. The three already-upstream commits are ancestors of current main. This checks `.1`'s fixes as well as later releases; it does not extend the requested range to changes after `.26`.

This round verifies source, branch ancestry, publication, existing test receipts and the environment. It does **not** claim another test run or turn a blocked result into a pass. Existing commands, results, tested heads and native log hashes remain below. Tests that already passed are not repeated for this review-file edit.

Validation passed for all 33 branch/head/release-note checks and all ten stack comparisons (largest incremental diff: 348 changed lines), the 20 earlier Python qualification heads, 12 successful clean-head native/bootstrap receipts, and all 20 recorded native log SHA-256 values. The one-off review-file check also verified all five nonempty sections in each of the 33 drafts. `git diff --check` passes. These are provenance and document checks, not new execution qualifications.

## What prevents completion

The remaining four environment gates are specific: `workspace-archive-paths` and `changed-dependents` require the standard UnZip executable in system directories; this unprivileged container cannot install it there. `docker-sandbox-volumes` and `docker-owned-volume-cleanup` require Docker access; `/var/run/docker.sock` is absent. Their native compilation failures have been fixed, and their daemon-free tests pass. No timeout, retry, exception or skip replaces any failing cell.

Rechecked in item 813: the line is UID 1000, its effective capability set is empty, the standard binary directories are not writable, and neither `sudo` nor `doas` is installed. There is no Docker client or socket. The earlier real UnZip package was extracted into the job cache, but `RuleRunner.set_options` constructs its own option environment and the archive fixture supplies no alternative system-binary paths; an outer Pants option or `PATH` entry does not install that binary where the unchanged fixture searches. The recorded `dpkg` install attempt fails with permission denied. Completion requires provisioning the test container with system UnZip and access to a test Docker daemon, followed by the four commands below. The disposable native build/tool caches were removed after publication under the disk rule and must be rebuilt before rerunning native checks.

| Proposal | Exact outstanding command, after provisioning | Current recorded result |
| --- | --- | --- |
| `workspace-archive-paths` | `./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/core/util_rules/archive_test.py -- -k test_extract_archive_in_workspace` | 1 failed, 2 passed; missing system UnZip |
| `changed-dependents` | `./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/vcs/changed_integration_test.py -- -k 'another_generator or change_transitive_dep or deleted_file'` | 2 failed, 1 passed; missing system UnZip |
| `docker-sandbox-volumes` | `./cargo test -p docker` | 5 passed, 62 failed; missing Docker socket |
| `docker-owned-volume-cleanup` | `./cargo test -p docker` | 6 passed, 62 failed; missing Docker socket |

The native tests ran in this line's own container using Pants' stock `./cargo` entry point and `MODE=debug ./pants` bootstrap. The contributor lab is no longer a prerequisite for the nine passing native qualifications. Before submission, the owner still needs the outstanding baseline regressions, scoped lint/type checks and the four environment qualifications identified below. The owner alone composes and opens upstream submissions; no PR was opened in either repository.

## Upstream submission conventions

Current main has **no pull-request template file**. Its [contribution guide](https://github.com/pantsbuild/pants/blob/b8045d5daa655a7dbb70f533ff7e6f575d5df138/docs/docs/contributions/index.mdx#opening-a-pull-request) permits an ordinary description. The full internal draft bodies below use the company’s five required sections plus AI disclosure. Pants requires a human to compose the final title and description: the owner must write those interactions himself after reviewing these drafts, discuss the plan upstream where required, and disclose generated code. These texts are review material, not human-authored community posts.

Benjyw’s feedback on [#23754](https://github.com/pantsbuild/pants/pull/23754#discussion_r4567901749) applies throughout: package-manager-specific behavior belongs in `PackageManager`; add notes to the **existing** `docs/notes/2.35.x.md`. All 33 prepared branches add notes there. The immutable-store proposal places layout and package-manager selection in `PackageManager`; its tool rule has no pnpm-name switch. Stores with outward or absolute links retain their sandbox locations rather than being relocated incorrectly.

Stacked branches are identified below. Their main compare links include prerequisite fixes; for an individual upstream submission, wait for the prerequisite to merge and rebase, or use the stated parent for review. Review each incremental change separately; do not submit a stack as one large PR. Branches without a parent are based directly on the pinned main. The graph payload port preserves upstream EntryStorage/run-scope changes; the ownership port preserves upstream BUILD-block matching and codegen behavior.

## Why #23759 was closed

The author [closed #23759 on 11 November](https://github.com/pantsbuild/pants/pull/23759#issuecomment-6799352413) because the internal upstream-contribution review process had not finished. It was not merged and the closure comment does not reject the technical approach. The current fork later deliberately restored stock lookup for named subfolder targets; the prepared replacement proposes only repository-root support and preserves unnamed subfolder behavior.

## Complete product inventory

| Source / patch family | Decision on pinned upstream main | Proposal / upstream evidence |
| --- | --- | --- |
| 1 — pnpm transitive workspace installs | Already upstream | [`32a5115f0bc752b48501a78b3824b9bef1465235`](https://github.com/pantsbuild/pants/commit/32a5115f0bc752b48501a78b3824b9bef1465235), #23754. Main contains PackageManager-owned selector suffix. |
| 15 — per-process sandboxer socket | Already upstream | [`88f57cf3ec558cd2c0e48b339a41155c2b531c60`](https://github.com/pantsbuild/pants/commit/88f57cf3ec558cd2c0e48b339a41155c2b531c60), #23720. Per-instance collision remains separate below. |
| 19 — shared LMDB shard environment and daemon identity | Already upstream | [`21913fe474111bc3292f2e2b818cd30071d6d623`](https://github.com/pantsbuild/pants/commit/21913fe474111bc3292f2e2b818cd30071d6d623), #23746; verified ancestor of main. |
| 2 — infer owners of imported non-module files | Still needed: inference appends a module extension even when the import names an existing non-module file. | [non-module-imports](#non-module-imports) |
| 3 — resolve imports with bundler queries | Still needed: query suffixes are interpreted as part of the filename and as glob syntax. | [bundler-query-imports](#bundler-query-imports) |
| 4 — infer TypeScript sources from JavaScript specifiers | Still needed: inference treats a JavaScript suffix as a complete source path instead of applying TypeScript extension substitution. | [typescript-js-specifiers](#typescript-js-specifiers) |
| 13 — infer stylesheet import and source dependencies | Still needed: dependency inference never reads stylesheet import and source directives. | [stylesheet-links](#stylesheet-links) |
| 5 — check repository-root Node projects | Still needed: the checker invents a target address from an empty directory and constructs an absolute wrapper path. | [typescript-root-project](#typescript-root-project) |
| 9a — honor test execution environments | Still needed: test target field sets drop the selected execution environment and use an unconditional cache scope. | [javascript-test-environments](#javascript-test-environments) |
| 9b — prepare Corepack inside the process sandbox | Still needed: Corepack setup and npm cache paths are relative to the checkout instead of the process sandbox. | [corepack-sandbox-paths](#corepack-sandbox-paths) |
| 9c — extract workspace inputs using sandbox paths | Still needed: archive input and output paths do not identify their sandbox locations. | [workspace-archive-paths](#workspace-archive-paths) |
| 10 — install workspace Node projects once per session | Still needed: the process cache reuses an install whose actual result was node_modules in another checkout. | [workspace-node-installs](#workspace-node-installs) |
| 11 — exclude dependent target generators from change selection | Still needed: a dependent target generator is retained even though it represents every generated sibling. | [changed-dependents](#changed-dependents) |
| 12 — install standalone interpreters from workspace sandbox inputs | Still needed: the standalone interpreter installer reads checkout-relative archive paths instead of declared sandbox inputs. | [pbs-workspace-interpreter](#pbs-workspace-interpreter) |
| 14 — check Python files declared as data | Still needed: Ruff check only receives Python source target fields. | [ruff-python-assets](#ruff-python-assets) |
| 17 — allocate a socket for each sandboxer instance | Still needed: a per-process socket name is shared by multiple sandboxer instances. | [sandboxer-instance-sockets](#sandboxer-instance-sockets) |
| 18a — avoid traversing unmatched links in digest subsets | Still needed: digest subset walks the whole tree following links after matching its globs. | [digest-subset-links](#digest-subset-links) |
| 20 — bound the blocking thread pool | Still needed: the sandboxer keeps Tokio’s default blocking pool of up to 512 threads. | [sandboxer-blocking-pool](#sandboxer-blocking-pool) |
| 21 — infer imports inside call arguments and callbacks | Still needed: the parser stops traversing a call expression after handling the outer call. | [nested-javascript-imports](#nested-javascript-imports) |
| 22 — share immutable node payloads with the lookup index | Still needed: the lookup index and graph entry each retain a cloned node payload. | [shared-graph-node](#shared-graph-node) |
| 23 — account for retained Python data iteratively | Still needed: the summary counts only shallow Python headers rather than owned data referents. | [retained-memory](#retained-memory) |
| 24 — retain canonical interned parameter objects | Still needed: interning shares an identifier while retaining each equal incoming Python object. | [interned-parameters](#interned-parameters) |
| 25 — scope package imports to the owning Node project | Still needed: first-party package candidates are collected repository-wide rather than from the owning project. | [node-project-import-scope](#node-project-import-scope) |
| 27 — avoid unused BUILD dependencies in source ownership | Still needed: the owners rule requests every candidate BUILD address even when BUILD matching is disabled. | [source-owner-memory](#source-owner-memory) |
| 8b — read package metadata without executing its producer | Still needed: the package producer is registered as source code generation. | [shell-package-metadata](#shell-package-metadata) |
| 8c — validate captured output names without walking links | Still needed: validation walks a snapshot rather than matching the captured entry names. | [captured-output-names](#captured-output-names) |
| #45 — balance test shards by measured process duration | Still needed: hash partitioning has no knowledge of measured batch execution time. | [duration-balanced-shards](#duration-balanced-shards) |
| 7 — check selected programs and their references | Still needed: the checker treats a Node dependency resolve as the compilation boundary. | [typescript-program-selection](#typescript-program-selection) |
| 8a — materialize generated and packaged configuration data | Still needed: the checker does not materialize those active configuration dependency products. | [typescript-config-data](#typescript-config-data) |
| #52 — stage archive outputs without modifying CAS links | Still needed: archive extraction can overwrite files hard-linked to the content-addressed store. | [docker-archive-staging](#docker-archive-staging) |
| .26 / #86 — export declared test reports through the core test goal | Still needed: the test rule ignores declared report arguments and output paths. | [javascript-test-reports](#javascript-test-reports) |
| 6 / #69 — hydrate imported workspace package sources | Still needed: the inferred package_json dependency does not include that package’s JavaScript and declaration source closure. | [typescript-workspace-inputs](#typescript-workspace-inputs) |
| 18b — link immutable package stores into tool sandboxes | Still needed: each tool process materializes another copy of the package store. | [immutable-node-store](#immutable-node-store) |
| 18c — materialize immutable inputs outside the Pants process | Still needed: the main Pants process still writes the immutable store before linking it. | [immutable-input-materializer](#immutable-input-materializer) |
| #53 — execute through owned volumes and archive transfers | Still needed: the executor bind-mounts client-host sandbox paths that the daemon does not share. | [docker-sandbox-volumes](#docker-sandbox-volumes) |
| #54 — clean owned volumes after containers disappear | Still needed: sandbox volume ownership is lost when cleanup can no longer inspect the container. | [docker-owned-volume-cleanup](#docker-owned-volume-cleanup) |
| Resource-only JSON compiler inputs | Not worth proposing | Removed by `8152eb8d4`: explicit stock file dependencies supply the inputs; do not revive resource-only collection. |
| Implicit module declaration ownership | Not worth proposing | Removed by `8ed25963d`: stock declaration/file ownership and explicit dependencies retained. |
| Implicit static tsconfig data collection | Not worth proposing | Removed by `61bc61d16`: use existing file dependencies; only generated/packaged inputs remain proposed. |
| Named subfolder resolve shortcut | Not worth proposing from this release line | Removed by `2b7aa7aed`; proposing the reverted shortcut would not represent the current reviewed fork. Root support is separate. |
| Extra ownership inferred from package exports | Not worth proposing | Removed by `e9912c21a`: stock runtime exports and explicit declared data dependencies retained. |
| 26 — TypeScript/TSX compiler ownership beside data/audit targets | Not worth proposing | Added in #80, narrowed by #83, removed by #84 (`7cdcbbe79`), released in .25. Current fork respects stock explicit data ownership. |
| 16 — common test-input preflight hook | Not worth proposing as a product defect fix | Opt-in company policy hook (`a40390029`), not a regression in the stock test contract. An upstream feature/design discussion and a demonstrated general use case would be needed before proposing this extension. No branch prepared. |

### Excluded CI, release and test infrastructure

Version labels, `DSPOT-PATCHES.md`, fork release/build workflows, glibc/linker wrappers, App trust, qualification closure/scope/cache/runner routing, nightly scheduling and tool installation are fork plumbing. Fixture-only repairs are also not product fixes: #43 Docker/GNU/ELF assumptions (`4e7d98d91`), #48 ordered lint mocks (`20ce73044`), #49 CPU budget extraction, #50 ambient FaaS store isolation (`6cdc3e5c8`), JS engine fixture reuse (`37f2051be`), #51 Buildbarn test-stack relay/networking (`fa7de2519`, `7ace871c8`), #57 cache/local-helper proofs (`3ba66dd48`), and #59 plugin public-version fixture (`d29d53d0e`). Buildbarn’s relay is test infrastructure; the Docker executor’s volume/archive behavior is a product fix and is included. No product fix is classified upstream merely because a prepared branch already exists.

## Qualification environment and evidence

The earlier Python-only qualifications run through the unmodified source `./pants` launcher with at most two local process workers. The engine artifact from upstream run [47610248398](https://github.com/pantsbuild/pants/actions/runs/47610248398), artifact `native_binaries..Linux-x86_64`, has archive SHA-256 `6fdbfb5d8559e2d9b235280d4b17b8bcfaf5659a5feaef1c6ac7bafc82bd5b1b`; its engine hash `749a128bc24e4ac196dcdab1e9be314c7f15c1e9` exactly matches the Python-only branches. New qualification uses free-threaded PBS Python 3.14.4, release 20260414, install-only archive SHA-256 `c1a845a79da56265dc49628bc3b9e20d34f04674fd2d637ee40cbe259d2b1b95`. Those historical artifact results do not qualify changed Rust. Queue item 802 built the changed Rust described below from each listed head. Pinned Rust 1.100.1 rustfmt parsed/formatted the ten native ports; Cargo 1.100.1 regenerated the Docker lock dependency without upgrading packages; the nested-import dependency-parser lock entry was validated by the same generator during item 800. The new native commands left the lock unchanged. Formatting is not compilation or testing.

The first report-export attempt exhausted disk because every parameter case created another engine; the port now retains one suite engine and resets each project/session. TypeScript qualification exposed unconditional preservation of temporary tool inputs; the config-data fixture now uses default cleanup. Failed attempts are not passes. Only closed, generated test directories from this item were removed, after checking process cwd and file descriptors; source, unpushed work and other workspaces were preserved. Archive checks still cannot find UnZip: the real Debian binary is in the job tool cache, but the stock fixture searches only system directories and this container cannot install there. The failing zip cell remains explicit; no search-path exception, shim or skip was added.

### Local native qualification (queue item 802)

Ubuntu 24.04, x86_64; Rust/Cargo 1.100.1 (`rustc 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf`), protobuf compiler 3.21.12, CMake 3.28.3 and GCC 13.3.0. Python is the same free-threaded PBS Python 3.14.4 above. Debian build dependencies, Cargo/Rustup state and build output are under the job cache. No source launcher, hook, guard, judge, release branch or release was changed. The native source-Pants tests use binaries built by the stock bootstrap at their own source heads, never an unchanged main/release engine.

The following environment precedes every new command shown below (the cache contains the real extracted Debian tools, not replacement executables):

```sh
export CARGO_HOME=/jobs/codex-v-r1-20261114/cache-disk/native-802/cargo
export RUSTUP_HOME=/jobs/codex-v-r1-20261114/cache-disk/native-802/rustup
export PATH="$CARGO_HOME/bin:/jobs/codex-v-r1-20261114/cache-disk/native-802/system/usr/bin:$PATH"
export LD_LIBRARY_PATH=/jobs/codex-v-r1-20261114/cache-disk/native-802/system/usr/lib/x86_64-linux-gnu
export CARGO_BUILD_JOBS=2 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0 CARGO_INCREMENTAL=0
export CARGO_TARGET_DIR=/jobs/codex-v-r1-20261114/cache-disk/native-802/target
export PY=/jobs/codex-v-r1-20261114/cache-disk/native-802/python/bin/python3.14
export MODE=debug PANTS_NATIVE_CODE_CACHE_MAX_ENTRIES=1
```

The `src/rust/target` path points to that job build cache so the unmodified bootstrap finds its normal output paths. The current native source-Pants metadata hashes are recorded below. The graph, socket and parser baseline runs applied those three test-only diffs together to pinned main; no production implementation was changed. The interning baseline applied only its Python test diff. Native compile diagnostics removed by this round were the Bollard volume API type mismatches in two stacked proposals and the duplicate/stale sandboxer test code in the materializer proposal. Formatting used the pinned `./cargo fmt` for the touched crates. Completed, closed test stores and regenerable build caches were removed under the disk budget; only owned directory permissions were restored for cleanup, never modes of CAS-linked files.

| Branch | Tested head | Passing focused result |
| --- | --- | --- |
| `dspot/propose-non-module-imports` | `37c71db8761e51ed5b545a95e2f0cc9ae5855519` | 32 passed in 4.96s |
| `dspot/propose-bundler-query-imports` | `d58d23574b3ee59c101edfcc2801872626a13b60` | 34 passed in 4.95s |
| `dspot/propose-typescript-js-specifiers` | `02b1800928dd3dd959859c55d26aa1914e2e288c` | 36 passed in 4.72s |
| `dspot/propose-stylesheet-links` | `baab9a3b109e2da3b03fd523106e35283d1b35ef` | 44 passed in 5.37s |
| `dspot/propose-typescript-root-project` | `f248da067a83e9dae39230c91523c92ea92423fd` | 7 passed, 28 deselected in 35.91s |
| `dspot/propose-javascript-test-environments` | `ff98313003952b313bc29e7fdeb69812fb3570dd` | 8 passed in 1.47s |
| `dspot/propose-corepack-sandbox-paths` | `be287723dc92b90196a395d7c8b7d8774e3f059a` | 6 passed, 36 deselected in 1.91s |
| `dspot/propose-workspace-node-installs` | `95acb97ec4747982e4106ed3c81d552a977b439f` | 2 passed, 33 deselected in 26.10s |
| `dspot/propose-pbs-workspace-interpreter` | `de5f4113be58eb4d6c3e14685ee951d382ca9ace` | 2 passed, 5 deselected in 1.74s |
| `dspot/propose-ruff-python-assets` | `5e5ac33fa29cb0848b4362c70de4904a666ea63f` | 6 passed, 19 deselected in 4.65s |
| `dspot/propose-retained-memory` | `63d58493f64adf52c8a2245430554e090c7e06f5` | 17 passed in 1.18s |
| `dspot/propose-node-project-import-scope` | `6b5cfe254235543af00c71f3a96068325a34fae5` | 34 passed in 5.09s |
| `dspot/propose-source-owner-memory` | `d5761341547bd9b04d57bbbd0d943b02ac199149` | 5 passed, 59 deselected in 1.51s |
| `dspot/propose-shell-package-metadata` | `a4a6f73de936f396e3438ec1a4a184cdf135b13f` | 1 passed, 7 deselected in 1.38s |
| `dspot/propose-captured-output-names` | `e25c2d3f0f329e1520495c677da78fe4b1ed7b1a` | 2 passed in 1.18s |
| `dspot/propose-duration-balanced-shards` | `60961a950ab2023d949eae75d39a6264e2249e26` | 13 passed in 0.31s; 1 passed, 27 deselected in 1.76s |
| `dspot/propose-typescript-program-selection` | `dcf981e04871a2dd9dcf5869489a2daadde43e79` | 16 passed, 31 deselected in 49.19s |
| `dspot/propose-typescript-config-data` | `7bf548a3172a21062fbaf3e3c06346c95b573f33` | 8 passed, 43 deselected in 24.00s |
| `dspot/propose-javascript-test-reports` | `6093c8af44ed54459db43f35e39330dd6215b9a7` | 5 passed in 1.10s; 57 passed in 164.11s (0:02:44) |
| `dspot/propose-typescript-workspace-inputs` | `29acd9acd06ce50b1ad8dee40a60299921538bcf` | 13 passed, 43 deselected in 53.90s |
| `dspot/propose-sandboxer-instance-sockets` | `d53878adbce6eca39669cb460b1c12d3f4bd157f` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.27s |
| `dspot/propose-digest-subset-links` | `a540de8f31bd2243a00665966e9b1f6aa8f0f41d` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 117 filtered out; finished in 0.27s |
| `dspot/propose-sandboxer-blocking-pool` | `8eacc25e3045ab7978df71bcc3ac122a4bad4562` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.56s |
| `dspot/propose-nested-javascript-imports` | `66f9be0fdb5afb1ec2e967dbc5291488fe60659d` | ok. 45 passed; 0 failed; 0 ignored; 0 measured; 19 filtered out; finished in 0.00s |
| `dspot/propose-shared-graph-node` | `2a028db226e29ec1d8098c507c90ad3dd46db9bc` | ok. 24 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 4.78s |
| `dspot/propose-interned-parameters` | `afd819d8af58b429cd12c2de62f7be63a4bc6859` | 15 passed in 4.84s |
| `dspot/propose-docker-archive-staging` | `e1f86fe83c6909e709226185b486734cdff14580` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 63 filtered out; finished in 0.00s |
| `dspot/propose-immutable-node-store` | `6d732a83fe63f7346f5711ad24c2bb66ee0df0f8` | 25 passed in 52.99s; 31 passed in 156.13s (0:02:36) |
| `dspot/propose-immutable-input-materializer` | `efde8827d5cff65fd4d58214429e9b1425208c17` | ok. 1 passed; 0 failed; 0 ignored; 0 measured; 120 filtered out; finished in 0.06s; ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.25s; exit 0; Pants 2.34.0a0 loaded |

No production or deployed company was contacted. No full-lane or all-affected-suite run is claimed. Exact commands follow under each proposal; gaps remain explicit.

<a id="non-module-imports"></a>
## fix(javascript): infer owners of imported non-module files

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-non-module-imports`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-non-module-imports); head `37c71db8761e51ed5b545a95e2f0cc9ae5855519`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-non-module-imports](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-non-module-imports).
Full internal PR draft for the owner:

**Title:** fix(javascript): infer owners of imported non-module files

### 1. Why

JavaScript projects importing stylesheets or JSON are affected by this behavior. The root cause is that inference appends a module extension even when the import names an existing non-module file. Without this correction, valid file dependencies disappear from the target graph.

### 2. What changes

- JavaScript imports of non-module files now infer the target owning the exact imported path.
- Removes the extension-only candidate path.

### 3. How it is tested

Failing first on pinned main: **1 failed, 2 passed, 29 deselected in 1.69s**.

Passing focused tests at `37c71db8761e51ed5b545a95e2f0cc9ae5855519`: **32 passed in 4.96s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="bundler-query-imports"></a>
## fix(javascript): resolve imports with bundler queries

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-bundler-query-imports`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-bundler-query-imports); head `d58d23574b3ee59c101edfcc2801872626a13b60`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-bundler-query-imports](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-bundler-query-imports).

Prerequisite: `dspot/propose-non-module-imports`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-non-module-imports...dspot/propose-bundler-query-imports); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(javascript): resolve imports with bundler queries

### 1. Why

Projects using bundler import queries are affected by this behavior. The root cause is that query suffixes are interpreted as part of the filename and as glob syntax. Without this correction, valid imported assets and modules are reported unowned.

### 2. What changes

- JavaScript dependency inference strips bundler queries before resolving imported paths.
- Removes query text from filesystem candidate paths.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `d58d23574b3ee59c101edfcc2801872626a13b60`: **34 passed in 4.95s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-js-specifiers"></a>
## fix(javascript): infer TypeScript sources from JavaScript specifiers

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-typescript-js-specifiers`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-js-specifiers); head `02b1800928dd3dd959859c55d26aa1914e2e288c`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-typescript-js-specifiers](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-js-specifiers).

Prerequisite: `dspot/propose-bundler-query-imports`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-bundler-query-imports...dspot/propose-typescript-js-specifiers); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(javascript): infer TypeScript sources from JavaScript specifiers

### 1. Why

TypeScript projects using Node-style JavaScript specifiers are affected by this behavior. The root cause is that inference treats a JavaScript suffix as a complete source path instead of applying TypeScript extension substitution. Without this correction, TypeScript source dependencies are missing.

### 2. What changes

- JavaScript dependency inference applies TypeScript extension substitution to `.js` and `.jsx` imports.
- Removes the exact-JavaScript-path-only assumption.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `02b1800928dd3dd959859c55d26aa1914e2e288c`: **36 passed in 4.72s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="stylesheet-links"></a>
## feat(javascript): infer stylesheet import and source dependencies

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-stylesheet-links`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-stylesheet-links); head `baab9a3b109e2da3b03fd523106e35283d1b35ef`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-stylesheet-links](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-stylesheet-links).

Prerequisite: `dspot/propose-typescript-js-specifiers`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-typescript-js-specifiers...dspot/propose-stylesheet-links); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** feat(javascript): infer stylesheet import and source dependencies

### 1. Why

Applications importing design packages from stylesheets are affected by this behavior. The root cause is that dependency inference never reads stylesheet import and source directives. Without this correction, changing a stylesheet dependency can leave its consumers unselected.

### 2. What changes

- Stylesheet `@import` and Tailwind `@source` links infer their file and package dependencies.
- Removes manual dependency edges for inferable stylesheet links.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `baab9a3b109e2da3b03fd523106e35283d1b35ef`: **44 passed in 5.37s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-root-project"></a>
## fix(typescript): check repository-root Node projects

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-typescript-root-project`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-root-project); head `f248da067a83e9dae39230c91523c92ea92423fd`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-typescript-root-project](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-root-project).
Full internal PR draft for the owner:

**Title:** fix(typescript): check repository-root Node projects

### 1. Why

TypeScript projects rooted at the repository root are affected by this behavior. The root cause is that the checker invents a target address from an empty directory and constructs an absolute wrapper path. Without this correction, a valid program fails before reaching the compiler.

### 2. What changes

- TypeScript checks support Node projects at the repository root without constructing an absolute sandbox wrapper path.
- Removes the invalid empty-root lookup and absolute wrapper path.

### 3. How it is tested

Failing first on pinned main: **2 failed, 2 passed, 31 deselected in 7.12s**.

Passing focused tests at `f248da067a83e9dae39230c91523c92ea92423fd`: **7 passed, 28 deselected in 35.91s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/typescript/goals/check_test.py -- -k 'root or named or (basic_project_test1 and (success or failure or cache))'
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="javascript-test-environments"></a>
## fix(javascript): honor test execution environments

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-javascript-test-environments`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-javascript-test-environments); head `ff98313003952b313bc29e7fdeb69812fb3570dd`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-javascript-test-environments](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-javascript-test-environments).
Full internal PR draft for the owner:

**Title:** fix(javascript): honor test execution environments

### 1. Why

JavaScript, TypeScript and TSX test users are affected by this behavior. The root cause is that test target field sets drop the selected execution environment and use an unconditional cache scope. Without this correction, workspace tests run in the wrong environment or reuse stale results.

### 2. What changes

- JavaScript, TypeScript and TSX tests honor their execution environment and its result cache policy.
- Removes the lost environment field and unconditional result-cache policy.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `ff98313003952b313bc29e7fdeb69812fb3570dd`: **8 passed in 1.47s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/goals/test_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="corepack-sandbox-paths"></a>
## fix(javascript): prepare Corepack inside the process sandbox

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-corepack-sandbox-paths`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-corepack-sandbox-paths); head `be287723dc92b90196a395d7c8b7d8774e3f059a`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-corepack-sandbox-paths](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-corepack-sandbox-paths).
Full internal PR draft for the owner:

**Title:** fix(javascript): prepare Corepack inside the process sandbox

### 1. Why

Node tests using workspace environments are affected by this behavior. The root cause is that Corepack setup and npm cache paths are relative to the checkout instead of the process sandbox. Without this correction, bootstrap files are created or read in the wrong location.

### 2. What changes

- Corepack preparation and the npm cache use process sandbox paths in workspace environments.
- Removes checkout-relative Corepack bootstrap paths.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `be287723dc92b90196a395d7c8b7d8774e3f059a`: **6 passed, 36 deselected in 1.91s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/subsystems/nodejs_test.py -- -k 'environment or process_with_tools'
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="workspace-archive-paths"></a>
## fix(archive): extract workspace inputs using sandbox paths

**Decision: still needed.** Qualification blocked by the missing system UnZip package; do not submit yet.

Published branch: [`dspot/propose-workspace-archive-paths`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-workspace-archive-paths); head `5e5b351c861a6962ace44e63f58d4704ccff7226`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-workspace-archive-paths](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-workspace-archive-paths).
Full internal PR draft for the owner:

**Title:** fix(archive): extract workspace inputs using sandbox paths

### 1. Why

Tools unpacked in workspace environments are affected by this behavior. The root cause is that archive input and output paths do not identify their sandbox locations. Without this correction, tool bootstrap cannot find its archive or extracted output.

### 2. What changes

- Archive extraction uses sandbox input and output paths in workspace environments.
- Removes ambiguous archive process paths.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

The real Ubuntu UnZip package was downloaded and extracted in the job cache. `apt-get install -y --no-install-recommends unzip` could not acquire `/var/lib/dpkg/lock-frontend` (permission denied); this container is uid 1000 with no sudo. These fixtures deliberately isolate their configuration and search system directories, so a PATH-only install does not make the executable available to them. No fixture search-path edit, shim, test skip or success claim was added.

```sh
./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/core/util_rules/archive_test.py -- -k test_extract_archive_in_workspace
```

Result on `5e5b351c861a6962ace44e63f58d4704ccff7226`: **1 failed, 2 passed, 28 deselected in 2.33s** (exit 1). Log `workspace-archive-paths-current.log`, SHA-256 `bd9c936fd5194285aea2245e2f3407058abdb5ba470c7e9c562b5a526ec2ef6f`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="workspace-node-installs"></a>
## fix(javascript): install workspace Node projects once per session

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-workspace-node-installs`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-workspace-node-installs); head `95acb97ec4747982e4106ed3c81d552a977b439f`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-workspace-node-installs](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-workspace-node-installs).

Prerequisite: `dspot/propose-javascript-test-environments`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-javascript-test-environments...dspot/propose-workspace-node-installs); submit only after the parent lands and this branch is rebased.

Additional prerequisites: `dspot/propose-workspace-archive-paths` and `dspot/propose-corepack-sandbox-paths`. Their real workspace bootstrap fixes are composed into this branch; the archive proposal still needs its separate zip cell qualified with system UnZip.
Full internal PR draft for the owner:

**Title:** fix(javascript): install workspace Node projects once per session

### 1. Why

Node tests in newly created workspace checkouts are affected by this behavior. The root cause is that the process cache reuses an install whose actual result was node_modules in another checkout. Without this correction, tests start without installed packages or concurrent member installs race.

### 2. What changes

- Workspace Node projects install once per Pants session, including new checkouts with a warm process cache.
- Removes reused workspace install results and competing per-member installs.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `95acb97ec4747982e4106ed3c81d552a977b439f`: **2 passed, 33 deselected in 26.10s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/goals/test_integration_test.py -- -k workspace
```

Scoped source-Pants `lint check` on the two touched Python files passed: autoflake, flake8, preamble, Ruff check/format, visibility and mypy.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="changed-dependents"></a>
## fix(vcs): exclude dependent target generators from change selection

**Decision: still needed.** Qualification blocked by the missing system UnZip package; do not submit yet.

Published branch: [`dspot/propose-changed-dependents`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-changed-dependents); head `3521ae9845afdecea1e18bf25fd0c2972cb12e3a`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-changed-dependents](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-changed-dependents).
Full internal PR draft for the owner:

**Title:** fix(vcs): exclude dependent target generators from change selection

### 1. Why

Users selecting tests from changed dependencies are affected by this behavior. The root cause is that a dependent target generator is retained even though it represents every generated sibling. Without this correction, unchanged sibling targets are selected.

### 2. What changes

- `--changed-dependents` excludes dependent generators that would otherwise select unchanged sibling targets.
- Removes dependent generators that are not direct changed owners.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

The real Ubuntu UnZip package was downloaded and extracted in the job cache. `apt-get install -y --no-install-recommends unzip` could not acquire `/var/lib/dpkg/lock-frontend` (permission denied); this container is uid 1000 with no sudo. These fixtures deliberately isolate their configuration and search system directories, so a PATH-only install does not make the executable available to them. No fixture search-path edit, shim, test skip or success claim was added.

```sh
./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/vcs/changed_integration_test.py -- -k 'another_generator or change_transitive_dep or deleted_file'
```

Result on `3521ae9845afdecea1e18bf25fd0c2972cb12e3a`: **2 failed, 1 passed, 9 deselected in 25.06s** (exit 1). Log `changed-dependents-current.log`, SHA-256 `cfb247123c4389cb664fb8787c96baffc06005a6217be9ba0a86a662b7ec77f7`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="pbs-workspace-interpreter"></a>
## fix(python): install standalone interpreters from workspace sandbox inputs

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-pbs-workspace-interpreter`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-pbs-workspace-interpreter); head `de5f4113be58eb4d6c3e14685ee951d382ca9ace`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-pbs-workspace-interpreter](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-pbs-workspace-interpreter).
Full internal PR draft for the owner:

**Title:** fix(python): install standalone interpreters from workspace sandbox inputs

### 1. Why

Python tests selecting a workspace environment are affected by this behavior. The root cause is that the standalone interpreter installer reads checkout-relative archive paths instead of declared sandbox inputs. Without this correction, the interpreter cannot be installed in that environment.

### 2. What changes

- The python-build-standalone provider installs interpreters from sandbox inputs in workspace environments.
- Removes checkout-relative interpreter bootstrap paths.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `de5f4113be58eb4d6c3e14685ee951d382ca9ace`: **2 passed, 5 deselected in 1.74s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/python/providers/python_build_standalone/rules_test.py -- -k install_from_digest
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="ruff-python-assets"></a>
## feat(ruff): check Python files declared as data

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-ruff-python-assets`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-ruff-python-assets); head `5e5ac33fa29cb0848b4362c70de4904a666ea63f`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-ruff-python-assets](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-ruff-python-assets).
Full internal PR draft for the owner:

**Title:** feat(ruff): check Python files declared as data

### 1. Why

Repositories retaining Python fixtures as data are affected by this behavior. The root cause is that Ruff check only receives Python source target fields. Without this correction, tracked Python data files are silently left unlinted.

### 2. What changes

- The opt-in `[ruff].check_python_assets` option includes Python files owned by file and resource targets in Ruff checks.
- Removes the need for a separate raw-Ruff command for explicitly opted-in data files.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `5e5ac33fa29cb0848b4362c70de4904a666ea63f`: **6 passed, 19 deselected in 4.65s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/python/lint/ruff/rules_integration_test.py -- -k python_assets
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="sandboxer-instance-sockets"></a>
## fix(sandboxer): allocate a socket for each sandboxer instance

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-sandboxer-instance-sockets`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-sandboxer-instance-sockets); head `d53878adbce6eca39669cb460b1c12d3f4bd157f`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-sandboxer-instance-sockets](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-sandboxer-instance-sockets).
Full internal PR draft for the owner:

**Title:** fix(sandboxer): allocate a socket for each sandboxer instance

### 1. Why

Long-running Pants processes replacing their scheduler are affected by this behavior. The root cause is that a per-process socket name is shared by multiple sandboxer instances. Without this correction, the new client can reach an old server and lose its transport.

### 2. What changes

- Each sandboxer instance uses its own socket, including multiple schedulers within one Pants process.
- Removes the one-socket-per-process collision.

### 3. How it is tested

All commands use the qualification environment above.

Baseline regression: pinned upstream main `b8045d5daa655a7dbb70f533ff7e6f575d5df138` with only the proposal regression tests applied, no production implementation changes. Two sandboxers in one process have the same socket path; assert_ne fails.

```sh
./cargo test -p sandboxer --lib test_each_sandboxer_of_one_process_has_its_own_socket
```

Result on `b8045d5daa655a7dbb70f533ff7e6f575d5df138`: **FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 3 filtered out; finished in 0.06s** (exit 101). Log `baseline-socket-red.log`, SHA-256 `d35fdead2ec684b598b8f5d4430276696d194c121d803a19321d36e3bff18a26`.

```sh
./cargo test -p sandboxer --lib
```

Result on `d53878adbce6eca39669cb460b1c12d3f4bd157f`: **ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.27s** (exit 0). Log `sandboxer-instance-sockets-green.log`, SHA-256 `a830dea3a2ce85b203bb1cb5b1cb30205f2eb2b09fadf4ce3e99388ae6618e3c`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="digest-subset-links"></a>
## fix(store): avoid traversing unmatched links in digest subsets

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-digest-subset-links`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-digest-subset-links); head `a540de8f31bd2243a00665966e9b1f6aa8f0f41d`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-digest-subset-links](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-digest-subset-links).
Full internal PR draft for the owner:

**Title:** fix(store): avoid traversing unmatched links in digest subsets

### 1. Why

Projects with cyclic workspace package links are affected by this behavior. The root cause is that digest subset walks the whole tree following links after matching its globs. Without this correction, unmatched cycles cause excessive work and memory use.

### 2. What changes

- Digest subsets avoid traversing unmatched symlinks, preventing excessive work on cyclic workspace installs.
- Removes the unmatched whole-tree link walk.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

```sh
./cargo test -p store snapshot_ops_tests
```

Result on `a540de8f31bd2243a00665966e9b1f6aa8f0f41d`: **ok. 4 passed; 0 failed; 0 ignored; 0 measured; 117 filtered out; finished in 0.27s** (exit 0). Log `digest-subset-links-green.log`, SHA-256 `228284dadb5a14891d131fbf7dee1b9645a5717ff62bd423354d9f588e2adc2d`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="sandboxer-blocking-pool"></a>
## fix(sandboxer): bound the blocking thread pool

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-sandboxer-blocking-pool`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-sandboxer-blocking-pool); head `8eacc25e3045ab7978df71bcc3ac122a4bad4562`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-sandboxer-blocking-pool](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-sandboxer-blocking-pool).
Full internal PR draft for the owner:

**Title:** fix(sandboxer): bound the blocking thread pool

### 1. Why

Memory-constrained Pants runs materializing large directories are affected by this behavior. The root cause is that the sandboxer keeps Tokio’s default blocking pool of up to 512 threads. Without this correction, thread stacks consume memory long after materialization.

### 2. What changes

- The sandboxer bounds blocking threads in proportion to its worker count, reducing retained memory during large materializations.
- Removes the unbounded-by-worker-count blocking pool.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

```sh
./cargo test -p sandboxer --lib
```

Result on `8eacc25e3045ab7978df71bcc3ac122a4bad4562`: **ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.56s** (exit 0). Log `sandboxer-blocking-pool-green.log`, SHA-256 `d3cdc4fa55b96ef483d09900e2ad6d620fa8b65315d865396401c0f4a3d34129`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="nested-javascript-imports"></a>
## fix(javascript): infer imports inside call arguments and callbacks

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-nested-javascript-imports`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-nested-javascript-imports); head `66f9be0fdb5afb1ec2e967dbc5291488fe60659d`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-nested-javascript-imports](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-nested-javascript-imports).
Full internal PR draft for the owner:

**Title:** fix(javascript): infer imports inside call arguments and callbacks

### 1. Why

JavaScript projects using imports or requires inside call arguments are affected by this behavior. The root cause is that the parser stops traversing a call expression after handling the outer call. Without this correction, literal imports in callbacks and nested arguments are missed.

### 2. What changes

- JavaScript inference finds literal imports and requires nested in call arguments and callbacks.
- Removes the premature child-traversal stop.

### 3. How it is tested

All commands use the qualification environment above.

Baseline regression: pinned upstream main `b8045d5daa655a7dbb70f533ff7e6f575d5df138` with only the proposal regression tests applied, no production implementation changes. The nested import produces no dependency instead of the expected module.

```sh
./cargo test -p dep_inference javascript::tests::nested_call_imports
```

Result on `b8045d5daa655a7dbb70f533ff7e6f575d5df138`: **FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 63 filtered out; finished in 0.00s** (exit 101). Log `baseline-parser-red.log`, SHA-256 `5058fe6b35df18a45198dfdc76d1640a26e9bcc7cc053205661c7cdfb8064bcb`.

```sh
./cargo test -p dep_inference javascript
```

Result on `66f9be0fdb5afb1ec2e967dbc5291488fe60659d`: **ok. 45 passed; 0 failed; 0 ignored; 0 measured; 19 filtered out; finished in 0.00s** (exit 0). Log `nested-javascript-imports-green.log`, SHA-256 `514357f9608b2c3171596936144d069e1f01b3bb1a70aeb5242c824a06775e40`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="shared-graph-node"></a>
## fix(graph): share immutable node payloads with the lookup index

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-shared-graph-node`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-shared-graph-node); head `2a028db226e29ec1d8098c507c90ad3dd46db9bc`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-shared-graph-node](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-shared-graph-node).
Full internal PR draft for the owner:

**Title:** fix(graph): share immutable node payloads with the lookup index

### 1. Why

Pants runs retaining large native target graphs are affected by this behavior. The root cause is that the lookup index and graph entry each retain a cloned node payload. Without this correction, equivalent immutable graph data occupies memory twice.

### 2. What changes

- The native graph shares immutable node data between entries and its lookup index instead of retaining duplicate payloads.
- Removes the duplicate index and entry payload.

### 3. How it is tested

All commands use the qualification environment above.

Baseline regression: pinned upstream main `b8045d5daa655a7dbb70f533ff7e6f575d5df138` with only the proposal regression tests applied, no production implementation changes. The index and graph entry point to different payloads; the pointer-sharing assertion fails.

```sh
./cargo test -p graph node_index_reuses_the_entry_payload
```

Result on `b8045d5daa655a7dbb70f533ff7e6f575d5df138`: **FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 23 filtered out; finished in 0.00s** (exit 101). Log `baseline-graph-red.log`, SHA-256 `572759cecb5e5a0b3c7902a7707958d9e506d5b66f2c467af4dbadb9794a6642`.

```sh
./cargo test -p graph
```

Result on `2a028db226e29ec1d8098c507c90ad3dd46db9bc`: **ok. 24 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 4.78s** (exit 0). Log `shared-graph-node-green.log`, SHA-256 `8b99fab398eb17fe5736ec2b823537c60c6033ae7e2c7d22cc3ad0de2dc8da33`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="retained-memory"></a>
## fix(stats): account for retained Python data iteratively

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-retained-memory`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-retained-memory); head `63d58493f64adf52c8a2245430554e090c7e06f5`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-retained-memory](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-retained-memory).
Full internal PR draft for the owner:

**Title:** fix(stats): account for retained Python data iteratively

### 1. Why

Users diagnosing retained Pants memory are affected by this behavior. The root cause is that the summary counts only shallow Python headers rather than owned data referents. Without this correction, large retained allocations are under-reported.

### 2. What changes

- Memory summaries include retained data children, count sharing and cycles once, and handle deeply nested objects without recursion.
- Removes shallow-only accounting and recursive traversal.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `63d58493f64adf52c8a2245430554e090c7e06f5`: **17 passed in 1.18s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/util/collections_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="interned-parameters"></a>
## fix(engine): retain canonical interned parameter objects

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-interned-parameters`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-interned-parameters); head `afd819d8af58b429cd12c2de62f7be63a4bc6859`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-interned-parameters](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-interned-parameters).
Full internal PR draft for the owner:

**Title:** fix(engine): retain canonical interned parameter objects

### 1. Why

Pants runs with equal parameter values across many consumers are affected by this behavior. The root cause is that interning shares an identifier while retaining each equal incoming Python object. Without this correction, identical parameter payloads remain duplicated.

### 2. What changes

- Interned graph parameters share a canonical Python payload as well as an identifier, preserving strict type identity.
- Removes duplicate equal interned payloads.

### 3. How it is tested

All commands use the qualification environment above.

Baseline regression: pinned upstream main `b8045d5daa655a7dbb70f533ff7e6f575d5df138` with only the proposal regression tests applied, no production implementation changes. The engine retains 24 equal SharedPayload objects instead of one; strict type equality still passes.

```sh
./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/engine/internals/scheduler_test.py -- -k 'test_interned_params_retain_one_equal_payload or test_strict_equals'
```

Result on `b8045d5daa655a7dbb70f533ff7e6f575d5df138`: **1 failed, 1 passed, 13 deselected in 1.92s** (exit 1). Log `baseline-interned-parameters-red.log`, SHA-256 `28a5fe02ccc122789b5294fe8439194d66293e01b203054ac2b863fd37738039`.

```sh
./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/engine/internals/scheduler_test.py
```

Result on `afd819d8af58b429cd12c2de62f7be63a4bc6859`: **15 passed in 4.84s** (exit 0). Log `interned-parameters-green.log`, SHA-256 `552b6225f30fcaa9090741fe91caa618df4b7186948807102aad89eed3923d32`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="node-project-import-scope"></a>
## fix(javascript): scope package imports to the owning Node project

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-node-project-import-scope`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-node-project-import-scope); head `6b5cfe254235543af00c71f3a96068325a34fae5`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-node-project-import-scope](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-node-project-import-scope).
Full internal PR draft for the owner:

**Title:** fix(javascript): scope package imports to the owning Node project

### 1. Why

Repositories with independent Node consumers are affected by this behavior. The root cause is that first-party package candidates are collected repository-wide rather than from the owning project. Without this correction, imports resolve to another consumer or an undeclared package.

### 2. What changes

- First-party JavaScript package imports resolve within the importing source’s Node project and declared workspaces.
- Removes cross-project first-party package borrowing.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `6b5cfe254235543af00c71f3a96068325a34fae5`: **34 passed in 5.09s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="source-owner-memory"></a>
## fix(engine): avoid unused BUILD dependencies in source ownership

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-source-owner-memory`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-source-owner-memory); head `d5761341547bd9b04d57bbbd0d943b02ac199149`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-source-owner-memory](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-source-owner-memory).
Full internal PR draft for the owner:

**Title:** fix(engine): avoid unused BUILD dependencies in source ownership

### 1. Why

Large repositories querying ordinary source ownership are affected by this behavior. The root cause is that the owners rule requests every candidate BUILD address even when BUILD matching is disabled. Without this correction, unused ownership dependency edges retain memory.

### 2. What changes

- Source ownership avoids requesting candidate BUILD-file addresses when the query does not match BUILD files.
- Removes unneeded BUILD-address dependencies.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `d5761341547bd9b04d57bbbd0d943b02ac199149`: **5 passed, 59 deselected in 1.51s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/engine/internals/graph_test.py -- -k owners
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="shell-package-metadata"></a>
## fix(shell): read package metadata without executing its producer

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-shell-package-metadata`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-shell-package-metadata); head `a4a6f73de936f396e3438ec1a4a184cdf135b13f`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-shell-package-metadata](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-shell-package-metadata).
Full internal PR draft for the owner:

**Title:** fix(shell): read package metadata without executing its producer

### 1. Why

Rules reading a shell package’s source metadata are affected by this behavior. The root cause is that the package producer is registered as source code generation. Without this correction, a metadata read executes the package command.

### 2. What changes

- Reading shell-package source metadata no longer executes the package producer.
- Removes the package-as-source-codegen registration.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `a4a6f73de936f396e3438ec1a4a184cdf135b13f`: **1 passed, 7 deselected in 1.38s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/shell/goals/package_test.py -- -k package_metadata
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="captured-output-names"></a>
## fix(packaging): validate captured output names without walking links

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-captured-output-names`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-captured-output-names); head `e25c2d3f0f329e1520495c677da78fe4b1ed7b1a`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-captured-output-names](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-captured-output-names).
Full internal PR draft for the owner:

**Title:** fix(packaging): validate captured output names without walking links

### 1. Why

Ad hoc process outputs containing workspace links are affected by this behavior. The root cause is that validation walks a snapshot rather than matching the captured entry names. Without this correction, cyclic dependency links are expanded unnecessarily.

### 2. What changes

- Ad hoc process output validation matches captured names without expanding symlink targets.
- Removes link-following output validation.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `e25c2d3f0f329e1520495c677da78fe4b1ed7b1a`: **2 passed in 1.18s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/core/util_rules/adhoc_process_support_test.py
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="duration-balanced-shards"></a>
## feat(test): balance test shards by measured process duration

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-duration-balanced-shards`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-duration-balanced-shards); head `60961a950ab2023d949eae75d39a6264e2249e26`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-duration-balanced-shards](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-duration-balanced-shards).
Full internal PR draft for the owner:

**Title:** feat(test): balance test shards by measured process duration

### 1. Why

Teams running uneven native test batches across shards are affected by this behavior. The root cause is that hash partitioning has no knowledge of measured batch execution time. Without this correction, one shard can dominate completion while others are idle.

### 2. What changes

- Test sharding can optionally balance whole batches using previously measured process durations.
- Removes duration-blind assignment when timing data is explicitly configured.

### 3. How it is tested

A failing-first result on pinned main is still required; historical downstream tests are provenance rather than new baseline proof.

Passing focused tests at `60961a950ab2023d949eae75d39a6264e2249e26`: **13 passed in 0.31s; 1 passed, 27 deselected in 1.76s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/core/util_rules/sharding_test.py src/python/pants/core/goals/test_test.py -- -k 'shard or measured or history or input_order'
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-program-selection"></a>
## fix(typescript): check selected programs and their references

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-typescript-program-selection`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-program-selection); head `dcf981e04871a2dd9dcf5869489a2daadde43e79`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-typescript-program-selection](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-program-selection).

Prerequisite: `dspot/propose-typescript-root-project`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-typescript-root-project...dspot/propose-typescript-program-selection); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(typescript): check selected programs and their references

### 1. Why

Users checking selected TypeScript sources are affected by this behavior. The root cause is that the checker treats a Node dependency resolve as the compilation boundary. Without this correction, unselected programs and invalid sibling configurations affect the selected check.

### 2. What changes

- TypeScript checks build the programs containing selected sources and their declared project references, without validating unrelated output directories.
- Removes resolve-wide compilation in place of selected-program checking.

### 3. How it is tested

The first composed port failed two root cases with `ResolveError`; resolving the root at the actual discovery call site removed that failure. A new baseline red run for the whole selected-program feature is still required.

Passing focused tests at `dcf981e04871a2dd9dcf5869489a2daadde43e79`: **16 passed, 31 deselected in 49.19s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/typescript/goals/check_test.py -- -k 'test_check_selects_tsconfig_program_without_unrelated_sibling or test_typescript_check_with_root_and_subfolder_project'
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-config-data"></a>
## fix(typescript): materialize generated and packaged configuration data

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-typescript-config-data`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-config-data); head `7bf548a3172a21062fbaf3e3c06346c95b573f33`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-typescript-config-data](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-config-data).

Prerequisite: `dspot/propose-typescript-program-selection`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-typescript-program-selection...dspot/propose-typescript-config-data); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(typescript): materialize generated and packaged configuration data

### 1. Why

TypeScript programs with generated or packaged configuration dependencies are affected by this behavior. The root cause is that the checker does not materialize those active configuration dependency products. Without this correction, the compiler cannot read its declared generated inputs.

### 2. What changes

- TypeScript checks materialize generated and packaged data dependencies of active configuration files.
- Removes missing generated and packaged configuration inputs.

### 3. How it is tested

The first ordinary root controls failed rule registration with `KeyError: pants.core.goals.package.build_package`. Registering the real packaging capability in the shared fixture removed the failure. A baseline behavioral red for generated config data is still required.

Passing focused tests at `7bf548a3172a21062fbaf3e3c06346c95b573f33`: **8 passed, 43 deselected in 24.00s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/typescript/goals/check_test.py -- -k 'test_generated_typescript_config_data_dependencies or test_typescript_check_with_root_and_subfolder_project'
```

Scoped lint/type checks remain required where no result is recorded.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="docker-archive-staging"></a>
## fix(docker): stage archive outputs without modifying CAS links

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-docker-archive-staging`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-docker-archive-staging); head `e1f86fe83c6909e709226185b486734cdff14580`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-docker-archive-staging](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-docker-archive-staging).
Full internal PR draft for the owner:

**Title:** fix(docker): stage archive outputs without modifying CAS links

### 1. Why

Docker test execution using copied sandboxes are affected by this behavior. The root cause is that archive extraction can overwrite files hard-linked to the content-addressed store. Without this correction, sandbox outputs mutate cached input bytes.

### 2. What changes

- Docker archive extraction stages sandbox outputs before replacement, preserving symlinks, file modes and hard-linked CAS inputs.
- Removes direct extraction onto CAS-linked input files.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

```sh
./cargo test -p docker volume_archive
```

Result on `e1f86fe83c6909e709226185b486734cdff14580`: **ok. 4 passed; 0 failed; 0 ignored; 0 measured; 63 filtered out; finished in 0.00s** (exit 0). Log `docker-archive-staging-green.log`, SHA-256 `969e04da5b71ab0d81d8f3dc213a9760aefee9cefbd1a35f6d8c8730d0ca631d`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="javascript-test-reports"></a>
## fix(javascript): export declared test reports through the core test goal

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-javascript-test-reports`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-javascript-test-reports); head `6093c8af44ed54459db43f35e39330dd6215b9a7`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-javascript-test-reports](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-javascript-test-reports).
Full internal PR draft for the owner:

**Title:** fix(javascript): export declared test reports through the core test goal

### 1. Why

JavaScript browser and test-report consumers are affected by this behavior. The root cause is that the test rule ignores declared report arguments and output paths. Without this correction, reports, traces and screenshots disappear with the sandbox.

### 2. What changes

- JavaScript tests capture declared reports and export them through the core test report API, keeping nested evidence and coverage separate.
- Removes the silently unused report declarations.

### 3. How it is tested

Failing first on the prerequisite implementation: **12 failed, 12 passed, 33 deselected in 10.65s**.

Passing focused tests at `6093c8af44ed54459db43f35e39330dd6215b9a7`: **5 passed in 1.10s; 57 passed in 164.11s (0:02:44)**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/goals/test_integration_test.py src/python/pants/backend/javascript/goals/test_test.py
```

Scoped source-Pants `lint check` on the two touched Python files passed: autoflake, flake8, preamble, Ruff check/format, visibility and mypy.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-workspace-inputs"></a>
## fix(typescript): hydrate only active program dependency inputs

**Decision: still needed.** Passing focused tests recorded; remaining qualification is explicit.

Published branch: [`dspot/propose-typescript-workspace-inputs`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-workspace-inputs); head `29acd9acd06ce50b1ad8dee40a60299921538bcf`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-typescript-workspace-inputs](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-workspace-inputs).

Prerequisite: `dspot/propose-typescript-config-data`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-typescript-config-data...dspot/propose-typescript-workspace-inputs); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(typescript): hydrate only active program dependency inputs

### 1. Why

TypeScript consumers importing workspace package source entry points are affected by this behavior. The root cause is eager project-wide hydration before program selection; narrowing that hydration must also retain the imported workspace package source closure. Without this correction, exports and imported workspace types are missing from the compiler sandbox.

### 2. What changes

- TypeScript checks hydrate source entry points of imported workspace packages, including their transitive imports and generated TypeScript.
- Removes resolve-wide hydration and missing imported workspace inputs.

### 3. How it is tested

Failing first on the prerequisite implementation: **1 failed, 4 passed, 51 deselected in 14.73s**.

Passing focused tests at `29acd9acd06ce50b1ad8dee40a60299921538bcf`: **13 passed, 43 deselected in 53.90s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/typescript/goals/check_test.py -- -k 'test_compiler_receives_imported_inputs or test_typescript_check_does_not_expand_an_unselected_program or test_generated_typescript_config_data_dependencies or test_typescript_check_with_root_and_subfolder_project'
```

Scoped source-Pants `lint check` on the two touched Python files passed: autoflake, flake8, preamble, Ruff check/format, visibility and mypy.

Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="immutable-node-store"></a>
## fix(javascript): link immutable package stores into tool sandboxes

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-immutable-node-store`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-immutable-node-store); head `6d732a83fe63f7346f5711ad24c2bb66ee0df0f8`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-immutable-node-store](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-immutable-node-store).

Prerequisite: `dspot/propose-digest-subset-links`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-digest-subset-links...dspot/propose-immutable-node-store); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(javascript): link immutable package stores into tool sandboxes

### 1. Why

TypeScript checks repeatedly using a large pnpm install are affected by this behavior. The root cause is that each tool process materializes another copy of the package store. Without this correction, materialization repeats work and increases peak memory.

### 2. What changes

- Read-only Node tools can link their package manager’s immutable store into each sandbox instead of copying it repeatedly.
- Removes per-sandbox copies of a read-only package store.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

```sh
./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/subsystems/nodejs_tool_test.py
```

Result on `6d732a83fe63f7346f5711ad24c2bb66ee0df0f8`: **25 passed in 52.99s** (exit 0). Log `immutable-node-store-tools.log`, SHA-256 `1d1d66a6a1e49e8630ac23f6d0204a9f0bc1ba3c90fdcd490e6b6682152aea7b`.

```sh
./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/typescript/goals/check_test.py
```

Result on `6d732a83fe63f7346f5711ad24c2bb66ee0df0f8`: **31 passed in 156.13s (0:02:36)** (exit 0). Log `immutable-node-store-typescript.log`, SHA-256 `c320d43fea5185e86e9221f26c6cd46ae0819ddd82f74ff251647e5153c41ea8`.

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

PackageManager owns the store layout. Relocation is limited to self-contained stores; absolute/outward workspace links keep their original sandbox locations. Real default pnpm workspace layouts and process execution still require matched qualification. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="immutable-input-materializer"></a>
## fix(sandboxer): materialize immutable inputs outside the Pants process

**Decision: still needed.** Passing matched native tests recorded; remaining submission qualification is explicit.

Published branch: [`dspot/propose-immutable-input-materializer`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-immutable-input-materializer); head `efde8827d5cff65fd4d58214429e9b1425208c17`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-immutable-input-materializer](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-immutable-input-materializer).
Full internal PR draft for the owner:

**Title:** fix(sandboxer): materialize immutable inputs outside the Pants process

### 1. Why

Pants runs linking large immutable process inputs are affected by this behavior. The root cause is that the main Pants process still writes the immutable store before linking it. Without this correction, the memory cost moves from the sandboxer into Pants.

### 2. What changes

- With a sandboxer enabled, immutable process inputs are written read-only by the sandboxer instead of passing through the Pants process.
- Removes materialization of immutable blobs inside the main Pants process.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

Native failing-first result on the original proposal head `681dab9bfd61b040c2141cb5c417e82a7acbec12`: Native tests failed with E0252 from a duplicate PermissionsExt import and E0061 from a stale request call missing read_only. The duplicate import is removed and the mutable missing-digest request passes false. Both test suites pass, and the full engine/client/sandboxer/lock bootstrap loads this head.

```sh
./cargo test -p store immutable_inputs
```

Result on `efde8827d5cff65fd4d58214429e9b1425208c17`: **ok. 1 passed; 0 failed; 0 ignored; 0 measured; 120 filtered out; finished in 0.06s** (exit 0). Log `immutable-input-materializer-store-green.log`, SHA-256 `6b03805b304e9c9cb44c7540c36e8a82c32988950528109efdc3e79de70a4518`.

```sh
./cargo test -p sandboxer --lib
```

Result on `efde8827d5cff65fd4d58214429e9b1425208c17`: **ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.25s** (exit 0). Log `immutable-input-materializer-sandboxer-green.log`, SHA-256 `ea73997e47a5968bbd689922eed52fdef6768d44e036f257f2638a279c64edb8`.

```sh
./pants --no-pantsd --version
```

Result on `efde8827d5cff65fd4d58214429e9b1425208c17`: **exit 0; Pants 2.34.0a0 loaded** (exit 0). Log `immutable-input-materializer-bootstrap.log`, SHA-256 `3009bbc5958686168f4428a22c3327aecbb6b0e61e615c847b603de7fca4cffb`.

Formatting on this head: `./cargo fmt -p sandboxer --check` passed (exit 0).

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The listed native checks now pass at this exact head; they do not prove every engine consumer or a complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="docker-sandbox-volumes"></a>
## fix(docker): execute through owned volumes and archive transfers

**Decision: still needed.** Native compilation repaired and daemon-free tests pass; Docker integration qualification remains blocked.

Published branch: [`dspot/propose-docker-sandbox-volumes`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-docker-sandbox-volumes); head `56ad442d41ffb915e0963c80f5da922b22d7a139`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-docker-sandbox-volumes](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-docker-sandbox-volumes).

Prerequisite: `dspot/propose-docker-archive-staging`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-docker-archive-staging...dspot/propose-docker-sandbox-volumes); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(docker): execute through owned volumes and archive transfers

### 1. Why

Docker execution through a separate daemon are affected by this behavior. The root cause is that the executor bind-mounts client-host sandbox paths that the daemon does not share. Without this correction, a container cannot read its declared inputs.

### 2. What changes

- The Docker executor transfers sandboxes through owned Docker volumes and archive copies, supporting a separate Docker daemon.
- Removes the requirement that client and Docker daemon share sandbox paths.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

Native failing-first result on the original proposal head `e711d2cfe2a8ac41117195986b11ff0f65317bb5`: Native compilation failed with E0308 and E0283: Bollard 0.21 expects an optional volume name and a concrete RemoveVolumeOptions type. The port now supplies those API types at creation and both removal paths.

The corrected tree, committed as the head above, compiled and ran the full `./cargo test -p docker`: **5 passed, 62 failed**, all 62 at missing `/var/run/docker.sock`. Pinned main under the same command has **1 passed, 62 failed** at that same socket. The exact-head archive selection below passes; the daemon-dependent contribution is not qualified.

```sh
./cargo test -p docker volume_archive
```

Result on `56ad442d41ffb915e0963c80f5da922b22d7a139`: **ok. 4 passed; 0 failed; 0 ignored; 0 measured; 63 filtered out; finished in 0.00s** (exit 0). Log `docker-sandbox-volumes-unit.log`, SHA-256 `e860169d81d0257a0e9fe99f13a3e9fe3110ab647c8de222f3d223c8035d8416`.

Formatting on this head: `./cargo fmt -p docker --check` passed (exit 0).

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Matched native compilation and the daemon-free tests pass at this head. Real volume creation, remote-daemon archive transfers and cleanup still require the listed Docker integration tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="docker-owned-volume-cleanup"></a>
## fix(docker): clean owned volumes after containers disappear

**Decision: still needed.** Native compilation repaired and daemon-free tests pass; Docker integration qualification remains blocked.

Published branch: [`dspot/propose-docker-owned-volume-cleanup`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-docker-owned-volume-cleanup); head `4e88ce6feee988d5253b28b1a85141f8222b09d9`.
Compare: [pantsbuild:main...DSpotDevelopers:dspot/propose-docker-owned-volume-cleanup](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-docker-owned-volume-cleanup).

Prerequisite: `dspot/propose-docker-sandbox-volumes`. [Review only this fix](https://github.com/DSpotDevelopers/pants/compare/dspot/propose-docker-sandbox-volumes...dspot/propose-docker-owned-volume-cleanup); submit only after the parent lands and this branch is rebased.
Full internal PR draft for the owner:

**Title:** fix(docker): clean owned volumes after containers disappear

### 1. Why

Docker executors recovering after a container disappears are affected by this behavior. The root cause is that sandbox volume ownership is lost when cleanup can no longer inspect the container. Without this correction, disposable owned volumes remain after recovery or shutdown.

### 2. What changes

- Docker sandbox volume cleanup retains ownership when a container disappears before recovery or shutdown.
- Removes orphaned owned sandbox volumes.

### 3. How it is tested

All commands use the qualification environment above.

A failing-first behavioral regression on pinned upstream main remains required where no result is recorded; a passing compile is not that proof.

Native failing-first result on the original proposal head `2f6080da334c75ba46b2c1475702411846fa34bc`: Native compilation exposed the same Bollard request-type mismatches in the extracted cleanup helper and failed-create cleanup. The corrected parent was merged without replacing the owned cleanup path, and the helper uses the current API types.

Exact-head `./cargo test -p docker`: **6 passed, 62 failed** at `SocketNotFoundError("/var/run/docker.sock")`. The same command on pinned main has **1 passed, 62 failed** at the same socket. The exact-head cleanup mock below covers owned missing-container cleanup, idempotent 404 responses, and a 500 error; real volume lifecycle remains unproven.

```sh
./cargo test -p docker container_cleanup
```

Result on `4e88ce6feee988d5253b28b1a85141f8222b09d9`: **ok. 1 passed; 0 failed; 0 ignored; 0 measured; 67 filtered out; finished in 0.01s** (exit 0). Log `docker-owned-volume-cleanup-unit.log`, SHA-256 `3b8edd28c76b80fa5b6802cb11ec41f113f91a21b507966dc052212787dcd071`.

Formatting on this head: `./cargo fmt -p docker --check` passed (exit 0).

Scoped lint/type checks and remaining baseline regressions are still required where no result is recorded. Live surface: none deployed; these checks qualify only the listed build-tool behavior. No company pipeline or live service result is claimed.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Matched native compilation and the daemon-free tests pass at this head. Real volume creation, remote-daemon archive transfers and cleanup still require the listed Docker integration tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

## Native qualification results and rollback

| Proposal | Tested head | Result |
| --- | --- | --- |
| `dspot/propose-sandboxer-instance-sockets` | `d53878adbce6eca39669cb460b1c12d3f4bd157f` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.27s |
| `dspot/propose-digest-subset-links` | `a540de8f31bd2243a00665966e9b1f6aa8f0f41d` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 117 filtered out; finished in 0.27s |
| `dspot/propose-sandboxer-blocking-pool` | `8eacc25e3045ab7978df71bcc3ac122a4bad4562` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.56s |
| `dspot/propose-nested-javascript-imports` | `66f9be0fdb5afb1ec2e967dbc5291488fe60659d` | ok. 45 passed; 0 failed; 0 ignored; 0 measured; 19 filtered out; finished in 0.00s |
| `dspot/propose-shared-graph-node` | `2a028db226e29ec1d8098c507c90ad3dd46db9bc` | ok. 24 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 4.78s |
| `dspot/propose-interned-parameters` | `afd819d8af58b429cd12c2de62f7be63a4bc6859` | 15 passed in 4.84s |
| `dspot/propose-docker-archive-staging` | `e1f86fe83c6909e709226185b486734cdff14580` | ok. 4 passed; 0 failed; 0 ignored; 0 measured; 63 filtered out; finished in 0.00s |
| `dspot/propose-immutable-node-store` | `6d732a83fe63f7346f5711ad24c2bb66ee0df0f8` | 25 passed in 52.99s; 31 passed in 156.13s (0:02:36) |
| `dspot/propose-immutable-input-materializer` | `efde8827d5cff65fd4d58214429e9b1425208c17` | ok. 1 passed; 0 failed; 0 ignored; 0 measured; 120 filtered out; finished in 0.06s; ok. 4 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.25s; exit 0; Pants 2.34.0a0 loaded |
| `dspot/propose-docker-sandbox-volumes` | `56ad442d41ffb915e0963c80f5da922b22d7a139` | BLOCKED: Docker daemon access; ok. 4 passed; 0 failed; 0 ignored; 0 measured; 63 filtered out; finished in 0.00s |
| `dspot/propose-docker-owned-volume-cleanup` | `4e88ce6feee988d5253b28b1a85141f8222b09d9` | BLOCKED: Docker daemon access; ok. 1 passed; 0 failed; 0 ignored; 0 measured; 67 filtered out; finished in 0.01s |
| `dspot/propose-workspace-archive-paths` | `5e5b351c861a6962ace44e63f58d4704ccff7226` | BLOCKED: system UnZip installation; 1 failed, 2 passed, 28 deselected in 2.33s |
| `dspot/propose-changed-dependents` | `3521ae9845afdecea1e18bf25fd0c2972cb12e3a` | BLOCKED: system UnZip installation; 2 failed, 1 passed, 9 deselected in 25.06s |

Native source-Pants metadata:
- `archive-native`: engine_version: a8c80b9f60f0f33916b7b0a48f050a182c404c9c.
- `baseline-native`: engine_version: a8c80b9f60f0f33916b7b0a48f050a182c404c9c.
- `immutable-input-materializer-native`: engine_version: bd65817161b8f23a88522f3d865085260da2c07b.
- `immutable-node-store-native`: engine_version: 8a31095abe93dd9a5b04212367d2a18058dfe449.
- `interned-parameters-native`: engine_version: 9308ac2a2d9c7fc027804807e20bc993e2051550.

Raw logs and receipts are retained in `/jobs/codex-v-r1-20261114/outbox/pants-upstream-802/`, protected by its `.keep` marker for the owner review; commands, heads, outcome summaries and log hashes above are durable in this file. No production service was contacted and no full-lane test run is claimed.

Rollback for this qualification update: restore this review file from `e4d60f237561f5f5e938b8986d0b7903bb2e11b7` on this branch. The three separately recorded native repair commits can be reverted normally if needed; no force push, release change or upstream write is part of this work.
