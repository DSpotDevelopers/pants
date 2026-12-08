# Pants upstream proposals — owner review

Queue item **798**, **TODO-9828**. Snapshot: 8 December 2026. **Incomplete: do not submit these proposals yet.** Nothing was opened or commented upstream. No release, release branch, guard or judge was changed.

Upstream base: [`b8045d5daa655a7dbb70f533ff7e6f575d5df138`](https://github.com/pantsbuild/pants/commit/b8045d5daa655a7dbb70f533ff7e6f575d5df138), fetched from `pantsbuild/pants main`. Fork range audited: `release_2.33.2` through `2.33.2+dspot.26` (`9ed8916ce`), including fixes introduced in `.1`, not just the exclusive `.1..26` range. The `.15` release tag does not exist; its intended numbering is not treated as source evidence.

**Counts:** 33 still-needed proposal slices; 27 code branches prepared on this upstream base; 6 code branches not prepared; 15 prepared branches have passing focused current-base source-Pants results below. Three fixes are already upstream. Seven introduced changes are not proposed: six reverted experiments plus the company-specific preflight feature. These are **43 product decisions**, excluding the infrastructure/fixture work listed separately. Passing focused tests alone do not mark a branch submission-ready: lint/type checks and remaining regression/qualification gaps are recorded below.

## What prevents completion

Automatic command review rejected further branch creation on 8 December: its cached assessment requires repairing fleet-platform MR !2005, head `ecc82456d656e0df0034eec8ee85ca412b08ea09`, first. Live readback found label `owner:developer-37`, current-head approval, and failed Node validation job `346542` in pipeline `49137`. The queue instruction permits work only on item 798. No guard was changed and no alternate branch-creation route was used. Ownership/routing must be resolved by the coordinator before the six remaining branches can be created.

Rust-changing branches also need matched native qualification in the existing contributor lab on host 7612. This line has a 28 GiB volume; the documented lab reserves native builds for that host. None of the Rust-changing branches was tested using an unchanged native engine. The exact proposed commit must be built and its listed crates tested; the current-main artifact cannot qualify changed Rust.

## Upstream submission conventions

Current main has **no pull-request template file**. Its [contribution guide](https://github.com/pantsbuild/pants/blob/b8045d5daa655a7dbb70f533ff7e6f575d5df138/docs/docs/contributions/index.mdx#opening-a-pull-request) permits an ordinary description. The full internal draft bodies below use the company’s five required sections plus AI disclosure. Pants requires a human to compose the final title and description: the owner must write those interactions himself after reviewing these drafts, discuss the plan upstream where required, and disclose generated code. These texts are review material, not human-authored community posts.

Benjyw’s feedback on [#23754](https://github.com/pantsbuild/pants/pull/23754#discussion_r4567901749) applies throughout: package-manager-specific behavior belongs in `PackageManager`; add notes to the **existing** `docs/notes/2.35.x.md`. The 27 prepared branches add notes there. The still-unprepared immutable-store proposal must move pnpm store layout/selection into `PackageManager`, rather than retaining the downstream `name == "pnpm"` switch in the tool rule.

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

The initial stock `./pants` attempt failed before test execution: Python 3.14t was absent. Qualification then used the unmodified checkout launcher with `PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14`, verified free-threaded Python 3.14.4 from the published python-build-standalone 20260414 asset (SHA-256 `5c539d5421ce145e10ea455f5b50729db1f7a5591198a75eabed87a8a8b9d30e`). Native files came from upstream’s successful [test run 47610248398](https://github.com/pantsbuild/pants/actions/runs/47610248398), artifact `native_binaries..Linux-x86_64`. `build-support/bin/rust/print_engine_hash.sh` returned `749a128bc24e4ac196dcdab1e9be314c7f15c1e9`, exactly matching the artifact metadata. The native source/engine hash is unchanged for the tested Python-only branches. No path manipulation, raw Python test/lint tool, hook chain, substituted native artifact or extra source root was used.

All test commands below ran through source Pants with at most two local process workers. Each successful result belongs only to its listed branch/head and selection. No full-lane, all-affected-suite or downstream live qualification is claimed. Native compile tests, remaining Python tests, lint and type checks are still required where not recorded. No production service was contacted.

| Branch | Head | Focused result |
| --- | --- | --- |
| `dspot/propose-bundler-query-imports` | `d58d23574b3ee59c101edfcc2801872626a13b60` | 34 passed in 4.95s |
| `dspot/propose-typescript-js-specifiers` | `02b1800928dd3dd959859c55d26aa1914e2e288c` | 36 passed in 4.72s |
| `dspot/propose-stylesheet-links` | `baab9a3b109e2da3b03fd523106e35283d1b35ef` | 44 passed in 5.37s |
| `dspot/propose-typescript-root-project` | `f248da067a83e9dae39230c91523c92ea92423fd` | 7 passed, 28 deselected in 35.91s |
| `dspot/propose-node-project-import-scope` | `6b5cfe254235543af00c71f3a96068325a34fae5` | 34 passed in 5.09s |
| `dspot/propose-source-owner-memory` | `d5761341547bd9b04d57bbbd0d943b02ac199149` | 5 passed, 59 deselected in 1.51s |
| `dspot/propose-retained-memory` | `63d58493f64adf52c8a2245430554e090c7e06f5` | 17 passed in 1.18s |
| `dspot/propose-captured-output-names` | `e25c2d3f0f329e1520495c677da78fe4b1ed7b1a` | 2 passed in 1.18s |
| `dspot/propose-shell-package-metadata` | `a4a6f73de936f396e3438ec1a4a184cdf135b13f` | 1 passed, 7 deselected in 1.38s |
| `dspot/propose-corepack-sandbox-paths` | `be287723dc92b90196a395d7c8b7d8774e3f059a` | 6 passed, 36 deselected in 1.91s |
| `dspot/propose-ruff-python-assets` | `5e5ac33fa29cb0848b4362c70de4904a666ea63f` | 6 passed, 19 deselected in 4.65s |
| `dspot/propose-pbs-workspace-interpreter` | `de5f4113be58eb4d6c3e14685ee951d382ca9ace` | 2 passed, 5 deselected in 1.74s |
| `dspot/propose-duration-balanced-shards` | `60961a950ab2023d949eae75d39a6264e2249e26` | 13 passed in 0.31s; 1 passed, 27 deselected in 1.76s |
| `dspot/propose-javascript-test-environments` | `ff98313003952b313bc29e7fdeb69812fb3570dd` | 8 passed in 1.47s |
| `dspot/propose-non-module-imports` | `37c71db8761e51ed5b545a95e2f0cc9ae5855519` | 32 passed in 4.96s |

Observed environment limitation: the workspace archive selection passed `.tar.gz` and `.tar.xz`, but its `.zip` cell could not find the required `unzip` executable in this container. This is a failed local qualification, not a passing branch or an assertion about main CI. No skip, tool shim, fixture exception or increased timeout was added. The full command and result must be rerun in an environment providing the standard archive tools.


<a id="non-module-imports"></a>
## fix(javascript): infer owners of imported non-module files

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-non-module-imports`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-non-module-imports); head `37c71db8761e51ed5b545a95e2f0cc9ae5855519`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-non-module-imports](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-non-module-imports).

Full internal PR draft for the owner:

**Title:** fix(javascript): infer owners of imported non-module files

### 1. Why

JavaScript projects importing stylesheets or JSON are affected by this behavior. The root cause is that inference appends a module extension even when the import names an existing non-module file. Without this correction, valid file dependencies disappear from the target graph.

### 2. What changes

- JavaScript imports of non-module files now infer the target owning the exact imported path.
- Removes the extension-only candidate path.

### 3. How it is tested

Failing first, new regression tests over the pinned upstream implementation: **1 failed, 2 passed, 29 deselected in 1.69s**.

Passing focused selection on `37c71db8761e51ed5b545a95e2f0cc9ae5855519`: **32 passed in 4.96s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="bundler-query-imports"></a>
## fix(javascript): resolve imports with bundler queries

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-bundler-query-imports`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-bundler-query-imports); head `d58d23574b3ee59c101edfcc2801872626a13b60`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-bundler-query-imports](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-bundler-query-imports).

Prerequisite: `dspot/propose-non-module-imports`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** fix(javascript): resolve imports with bundler queries

### 1. Why

Projects using bundler import queries are affected by this behavior. The root cause is that query suffixes are interpreted as part of the filename and as glob syntax. Without this correction, valid imported assets and modules are reported unowned.

### 2. What changes

- JavaScript dependency inference strips bundler queries before resolving imported paths.
- Removes query text from filesystem candidate paths.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `d58d23574b3ee59c101edfcc2801872626a13b60`: **34 passed in 4.95s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-js-specifiers"></a>
## fix(javascript): infer TypeScript sources from JavaScript specifiers

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-typescript-js-specifiers`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-js-specifiers); head `02b1800928dd3dd959859c55d26aa1914e2e288c`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-typescript-js-specifiers](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-js-specifiers).

Prerequisite: `dspot/propose-bundler-query-imports`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** fix(javascript): infer TypeScript sources from JavaScript specifiers

### 1. Why

TypeScript projects using Node-style JavaScript specifiers are affected by this behavior. The root cause is that inference treats a JavaScript suffix as a complete source path instead of applying TypeScript extension substitution. Without this correction, TypeScript source dependencies are missing.

### 2. What changes

- JavaScript dependency inference applies TypeScript extension substitution to `.js` and `.jsx` imports.
- Removes the exact-JavaScript-path-only assumption.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `02b1800928dd3dd959859c55d26aa1914e2e288c`: **36 passed in 4.72s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="stylesheet-links"></a>
## feat(javascript): infer stylesheet import and source dependencies

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-stylesheet-links`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-stylesheet-links); head `baab9a3b109e2da3b03fd523106e35283d1b35ef`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-stylesheet-links](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-stylesheet-links).

Prerequisite: `dspot/propose-typescript-js-specifiers`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** feat(javascript): infer stylesheet import and source dependencies

### 1. Why

Applications importing design packages from stylesheets are affected by this behavior. The root cause is that dependency inference never reads stylesheet import and source directives. Without this correction, changing a stylesheet dependency can leave its consumers unselected.

### 2. What changes

- Stylesheet `@import` and Tailwind `@source` links infer their file and package dependencies.
- Removes manual dependency edges for inferable stylesheet links.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `baab9a3b109e2da3b03fd523106e35283d1b35ef`: **44 passed in 5.37s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-root-project"></a>
## fix(typescript): check repository-root Node projects

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-typescript-root-project`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-root-project); head `f248da067a83e9dae39230c91523c92ea92423fd`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-typescript-root-project](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-root-project).

Full internal PR draft for the owner:

**Title:** fix(typescript): check repository-root Node projects

### 1. Why

TypeScript projects rooted at the repository root are affected by this behavior. The root cause is that the checker invents a target address from an empty directory and constructs an absolute wrapper path. Without this correction, a valid program fails before reaching the compiler.

### 2. What changes

- TypeScript checks support Node projects at the repository root without constructing an absolute sandbox wrapper path.
- Removes the invalid empty-root lookup and absolute wrapper path.

### 3. How it is tested

Failing first, new regression tests over the pinned upstream implementation: **2 failed, 2 passed, 31 deselected in 7.12s**.

Passing focused selection on `f248da067a83e9dae39230c91523c92ea92423fd`: **7 passed, 28 deselected in 35.91s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/typescript/goals/check_test.py -- -k 'root or named or (basic_project_test1 and (success or failure or cache))'
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="javascript-test-environments"></a>
## fix(javascript): honor test execution environments

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-javascript-test-environments`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-javascript-test-environments); head `ff98313003952b313bc29e7fdeb69812fb3570dd`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-javascript-test-environments](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-javascript-test-environments).

Full internal PR draft for the owner:

**Title:** fix(javascript): honor test execution environments

### 1. Why

JavaScript, TypeScript and TSX test users are affected by this behavior. The root cause is that test target field sets drop the selected execution environment and use an unconditional cache scope. Without this correction, workspace tests run in the wrong environment or reuse stale results.

### 2. What changes

- JavaScript, TypeScript and TSX tests honor their execution environment and its result cache policy.
- Removes the lost environment field and unconditional result-cache policy.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `ff98313003952b313bc29e7fdeb69812fb3570dd`: **8 passed in 1.47s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/goals/test_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="corepack-sandbox-paths"></a>
## fix(javascript): prepare Corepack inside the process sandbox

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-corepack-sandbox-paths`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-corepack-sandbox-paths); head `be287723dc92b90196a395d7c8b7d8774e3f059a`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-corepack-sandbox-paths](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-corepack-sandbox-paths).

Full internal PR draft for the owner:

**Title:** fix(javascript): prepare Corepack inside the process sandbox

### 1. Why

Node tests using workspace environments are affected by this behavior. The root cause is that Corepack setup and npm cache paths are relative to the checkout instead of the process sandbox. Without this correction, bootstrap files are created or read in the wrong location.

### 2. What changes

- Corepack preparation and the npm cache use process sandbox paths in workspace environments.
- Removes checkout-relative Corepack bootstrap paths.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `be287723dc92b90196a395d7c8b7d8774e3f059a`: **6 passed, 36 deselected in 1.91s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/subsystems/nodejs_test.py -- -k 'environment or process_with_tools'
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="workspace-archive-paths"></a>
## fix(archive): extract workspace inputs using sandbox paths

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-workspace-archive-paths`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-workspace-archive-paths); head `5e5b351c861a6962ace44e63f58d4704ccff7226`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-workspace-archive-paths](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-workspace-archive-paths).

Full internal PR draft for the owner:

**Title:** fix(archive): extract workspace inputs using sandbox paths

### 1. Why

Tools unpacked in workspace environments are affected by this behavior. The root cause is that archive input and output paths do not identify their sandbox locations. Without this correction, tool bootstrap cannot find its archive or extracted output.

### 2. What changes

- Archive extraction uses sandbox input and output paths in workspace environments.
- Removes ambiguous archive process paths.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/core/util_rules/archive_test.py
```

Attempted focused `workspace` selection: 1 failed, 2 passed, 28 deselected in 1.63s. The `.zip` cell failed because this container has no `unzip`; both tar variants passed. No source or test workaround was added.

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="workspace-node-installs"></a>
## fix(javascript): install workspace Node projects once per session

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-workspace-node-installs`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-workspace-node-installs); head `7372f185fd875493214866f9b8a7e6cf3a9813cc`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-workspace-node-installs](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-workspace-node-installs).

Prerequisite: `dspot/propose-javascript-test-environments`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** fix(javascript): install workspace Node projects once per session

### 1. Why

Node tests in newly created workspace checkouts are affected by this behavior. The root cause is that the process cache reuses an install whose actual result was node_modules in another checkout. Without this correction, tests start without installed packages or concurrent member installs race.

### 2. What changes

- Workspace Node projects install once per Pants session, including new checkouts with a warm process cache.
- Removes reused workspace install results and competing per-member installs.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/backend/javascript/install_node_package_test.py src/python/pants/backend/javascript/goals/test_integration_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="changed-dependents"></a>
## fix(vcs): exclude dependent target generators from change selection

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-changed-dependents`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-changed-dependents); head `3521ae9845afdecea1e18bf25fd0c2972cb12e3a`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-changed-dependents](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-changed-dependents).

Full internal PR draft for the owner:

**Title:** fix(vcs): exclude dependent target generators from change selection

### 1. Why

Users selecting tests from changed dependencies are affected by this behavior. The root cause is that a dependent target generator is retained even though it represents every generated sibling. Without this correction, unchanged sibling targets are selected.

### 2. What changes

- `--changed-dependents` excludes dependent generators that would otherwise select unchanged sibling targets.
- Removes dependent generators that are not direct changed owners.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/vcs/changed_integration_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="pbs-workspace-interpreter"></a>
## fix(python): install standalone interpreters from workspace sandbox inputs

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-pbs-workspace-interpreter`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-pbs-workspace-interpreter); head `de5f4113be58eb4d6c3e14685ee951d382ca9ace`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-pbs-workspace-interpreter](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-pbs-workspace-interpreter).

Full internal PR draft for the owner:

**Title:** fix(python): install standalone interpreters from workspace sandbox inputs

### 1. Why

Python tests selecting a workspace environment are affected by this behavior. The root cause is that the standalone interpreter installer reads checkout-relative archive paths instead of declared sandbox inputs. Without this correction, the interpreter cannot be installed in that environment.

### 2. What changes

- The python-build-standalone provider installs interpreters from sandbox inputs in workspace environments.
- Removes checkout-relative interpreter bootstrap paths.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `de5f4113be58eb4d6c3e14685ee951d382ca9ace`: **2 passed, 5 deselected in 1.74s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/python/providers/python_build_standalone/rules_test.py -- -k install_from_digest
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="ruff-python-assets"></a>
## feat(ruff): check Python files declared as data

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-ruff-python-assets`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-ruff-python-assets); head `5e5ac33fa29cb0848b4362c70de4904a666ea63f`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-ruff-python-assets](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-ruff-python-assets).

Full internal PR draft for the owner:

**Title:** feat(ruff): check Python files declared as data

### 1. Why

Repositories retaining Python fixtures as data are affected by this behavior. The root cause is that Ruff check only receives Python source target fields. Without this correction, tracked Python data files are silently left unlinted.

### 2. What changes

- The opt-in `[ruff].check_python_assets` option includes Python files owned by file and resource targets in Ruff checks.
- Removes the need for a separate raw-Ruff command for explicitly opted-in data files.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `5e5ac33fa29cb0848b4362c70de4904a666ea63f`: **6 passed, 19 deselected in 4.65s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/python/lint/ruff/rules_integration_test.py -- -k python_assets
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="sandboxer-instance-sockets"></a>
## fix(sandboxer): allocate a socket for each sandboxer instance

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-sandboxer-instance-sockets`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-sandboxer-instance-sockets); head `d53878adbce6eca39669cb460b1c12d3f4bd157f`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-sandboxer-instance-sockets](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-sandboxer-instance-sockets).

Full internal PR draft for the owner:

**Title:** fix(sandboxer): allocate a socket for each sandboxer instance

### 1. Why

Long-running Pants processes replacing their scheduler are affected by this behavior. The root cause is that a per-process socket name is shared by multiple sandboxer instances. Without this correction, the new client can reach an old server and lose its transport.

### 2. What changes

- Each sandboxer instance uses its own socket, including multiple schedulers within one Pants process.
- Removes the one-socket-per-process collision.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p sandboxer --lib
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="digest-subset-links"></a>
## fix(store): avoid traversing unmatched links in digest subsets

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-digest-subset-links`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-digest-subset-links); head `8dbacd10c21502e74101cbc4901b4557fe056cc5`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-digest-subset-links](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-digest-subset-links).

Full internal PR draft for the owner:

**Title:** fix(store): avoid traversing unmatched links in digest subsets

### 1. Why

Projects with cyclic workspace package links are affected by this behavior. The root cause is that digest subset walks the whole tree following links after matching its globs. Without this correction, unmatched cycles cause excessive work and memory use.

### 2. What changes

- Digest subsets avoid traversing unmatched symlinks, preventing excessive work on cyclic workspace installs.
- Removes the unmatched whole-tree link walk.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p store snapshot_ops_tests
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="sandboxer-blocking-pool"></a>
## fix(sandboxer): bound the blocking thread pool

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-sandboxer-blocking-pool`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-sandboxer-blocking-pool); head `8eacc25e3045ab7978df71bcc3ac122a4bad4562`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-sandboxer-blocking-pool](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-sandboxer-blocking-pool).

Full internal PR draft for the owner:

**Title:** fix(sandboxer): bound the blocking thread pool

### 1. Why

Memory-constrained Pants runs materializing large directories are affected by this behavior. The root cause is that the sandboxer keeps Tokio’s default blocking pool of up to 512 threads. Without this correction, thread stacks consume memory long after materialization.

### 2. What changes

- The sandboxer bounds blocking threads in proportion to its worker count, reducing retained memory during large materializations.
- Removes the unbounded-by-worker-count blocking pool.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p sandboxer --lib
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="nested-javascript-imports"></a>
## fix(javascript): infer imports inside call arguments and callbacks

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-nested-javascript-imports`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-nested-javascript-imports); head `66f9be0fdb5afb1ec2e967dbc5291488fe60659d`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-nested-javascript-imports](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-nested-javascript-imports).

Full internal PR draft for the owner:

**Title:** fix(javascript): infer imports inside call arguments and callbacks

### 1. Why

JavaScript projects using imports or requires inside call arguments are affected by this behavior. The root cause is that the parser stops traversing a call expression after handling the outer call. Without this correction, literal imports in callbacks and nested arguments are missed.

### 2. What changes

- JavaScript inference finds literal imports and requires nested in call arguments and callbacks.
- Removes the premature child-traversal stop.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p dep_inference javascript
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="shared-graph-node"></a>
## fix(graph): share immutable node payloads with the lookup index

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-shared-graph-node`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-shared-graph-node); head `2a028db226e29ec1d8098c507c90ad3dd46db9bc`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-shared-graph-node](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-shared-graph-node).

Full internal PR draft for the owner:

**Title:** fix(graph): share immutable node payloads with the lookup index

### 1. Why

Pants runs retaining large native target graphs are affected by this behavior. The root cause is that the lookup index and graph entry each retain a cloned node payload. Without this correction, equivalent immutable graph data occupies memory twice.

### 2. What changes

- The native graph shares immutable node data between entries and its lookup index instead of retaining duplicate payloads.
- Removes the duplicate index and entry payload.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p graph
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="retained-memory"></a>
## fix(stats): account for retained Python data iteratively

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-retained-memory`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-retained-memory); head `63d58493f64adf52c8a2245430554e090c7e06f5`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-retained-memory](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-retained-memory).

Full internal PR draft for the owner:

**Title:** fix(stats): account for retained Python data iteratively

### 1. Why

Users diagnosing retained Pants memory are affected by this behavior. The root cause is that the summary counts only shallow Python headers rather than owned data referents. Without this correction, large retained allocations are under-reported.

### 2. What changes

- Memory summaries include retained data children, count sharing and cycles once, and handle deeply nested objects without recursion.
- Removes shallow-only accounting and recursive traversal.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `63d58493f64adf52c8a2245430554e090c7e06f5`: **17 passed in 1.18s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/util/collections_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="interned-parameters"></a>
## fix(engine): retain canonical interned parameter objects

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-interned-parameters`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-interned-parameters); head `afd819d8af58b429cd12c2de62f7be63a4bc6859`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-interned-parameters](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-interned-parameters).

Full internal PR draft for the owner:

**Title:** fix(engine): retain canonical interned parameter objects

### 1. Why

Pants runs with equal parameter values across many consumers are affected by this behavior. The root cause is that interning shares an identifier while retaining each equal incoming Python object. Without this correction, identical parameter payloads remain duplicated.

### 2. What changes

- Interned graph parameters share a canonical Python payload as well as an identifier, preserving strict type identity.
- Removes duplicate equal interned payloads.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/engine/internals/scheduler_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="node-project-import-scope"></a>
## fix(javascript): scope package imports to the owning Node project

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-node-project-import-scope`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-node-project-import-scope); head `6b5cfe254235543af00c71f3a96068325a34fae5`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-node-project-import-scope](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-node-project-import-scope).

Full internal PR draft for the owner:

**Title:** fix(javascript): scope package imports to the owning Node project

### 1. Why

Repositories with independent Node consumers are affected by this behavior. The root cause is that first-party package candidates are collected repository-wide rather than from the owning project. Without this correction, imports resolve to another consumer or an undeclared package.

### 2. What changes

- First-party JavaScript package imports resolve within the importing source’s Node project and declared workspaces.
- Removes cross-project first-party package borrowing.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `6b5cfe254235543af00c71f3a96068325a34fae5`: **34 passed in 5.09s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/javascript/dependency_inference/rules_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="source-owner-memory"></a>
## fix(engine): avoid unused BUILD dependencies in source ownership

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-source-owner-memory`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-source-owner-memory); head `d5761341547bd9b04d57bbbd0d943b02ac199149`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-source-owner-memory](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-source-owner-memory).

Full internal PR draft for the owner:

**Title:** fix(engine): avoid unused BUILD dependencies in source ownership

### 1. Why

Large repositories querying ordinary source ownership are affected by this behavior. The root cause is that the owners rule requests every candidate BUILD address even when BUILD matching is disabled. Without this correction, unused ownership dependency edges retain memory.

### 2. What changes

- Source ownership avoids requesting candidate BUILD-file addresses when the query does not match BUILD files.
- Removes unneeded BUILD-address dependencies.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `d5761341547bd9b04d57bbbd0d943b02ac199149`: **5 passed, 59 deselected in 1.51s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/engine/internals/graph_test.py -- -k owners
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="shell-package-metadata"></a>
## fix(shell): read package metadata without executing its producer

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-shell-package-metadata`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-shell-package-metadata); head `a4a6f73de936f396e3438ec1a4a184cdf135b13f`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-shell-package-metadata](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-shell-package-metadata).

Full internal PR draft for the owner:

**Title:** fix(shell): read package metadata without executing its producer

### 1. Why

Rules reading a shell package’s source metadata are affected by this behavior. The root cause is that the package producer is registered as source code generation. Without this correction, a metadata read executes the package command.

### 2. What changes

- Reading shell-package source metadata no longer executes the package producer.
- Removes the package-as-source-codegen registration.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `a4a6f73de936f396e3438ec1a4a184cdf135b13f`: **1 passed, 7 deselected in 1.38s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/backend/shell/goals/package_test.py -- -k package_metadata
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="captured-output-names"></a>
## fix(packaging): validate captured output names without walking links

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-captured-output-names`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-captured-output-names); head `e25c2d3f0f329e1520495c677da78fe4b1ed7b1a`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-captured-output-names](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-captured-output-names).

Full internal PR draft for the owner:

**Title:** fix(packaging): validate captured output names without walking links

### 1. Why

Ad hoc process outputs containing workspace links are affected by this behavior. The root cause is that validation walks a snapshot rather than matching the captured entry names. Without this correction, cyclic dependency links are expanded unnecessarily.

### 2. What changes

- Ad hoc process output validation matches captured names without expanding symlink targets.
- Removes link-following output validation.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `e25c2d3f0f329e1520495c677da78fe4b1ed7b1a`: **2 passed in 1.18s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/core/util_rules/adhoc_process_support_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="duration-balanced-shards"></a>
## feat(test): balance test shards by measured process duration

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-duration-balanced-shards`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-duration-balanced-shards); head `60961a950ab2023d949eae75d39a6264e2249e26`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-duration-balanced-shards](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-duration-balanced-shards).

Full internal PR draft for the owner:

**Title:** feat(test): balance test shards by measured process duration

### 1. Why

Teams running uneven native test batches across shards are affected by this behavior. The root cause is that hash partitioning has no knowledge of measured batch execution time. Without this correction, one shard can dominate completion while others are idle.

### 2. What changes

- Test sharding can optionally balance whole batches using previously measured process durations.
- Removes duration-blind assignment when timing data is explicitly configured.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Passing focused selection on `60961a950ab2023d949eae75d39a6264e2249e26`: **13 passed in 0.31s; 1 passed, 27 deselected in 1.76s**.

```sh
PY=/jobs/codex-v-r1-20261114/cache-disk/upstream-python/python/bin/python3.14 ./pants --no-pantsd --process-execution-local-parallelism=2 test --output=all src/python/pants/core/util_rules/sharding_test.py src/python/pants/core/goals/test_test.py -- -k 'shard or measured or history or input_order'
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-program-selection"></a>
## fix(typescript): check selected programs and their references

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-typescript-program-selection`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-program-selection); head `962b1cc0ae0fa5fae382e31a6e520b66fadcb9cc`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-typescript-program-selection](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-program-selection).

Full internal PR draft for the owner:

**Title:** fix(typescript): check selected programs and their references

### 1. Why

Users checking selected TypeScript sources are affected by this behavior. The root cause is that the checker treats a Node dependency resolve as the compilation boundary. Without this correction, unselected programs and invalid sibling configurations affect the selected check.

### 2. What changes

- TypeScript checks build the programs containing selected sources and their declared project references, without validating unrelated output directories.
- Removes resolve-wide compilation in place of selected-program checking.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/backend/typescript/goals/check_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-config-data"></a>
## fix(typescript): materialize generated and packaged configuration data

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-typescript-config-data`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-typescript-config-data); head `99f261a2e5c6988f27a9e01916a90c13a7948020`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-typescript-config-data](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-config-data).

Prerequisite: `dspot/propose-typescript-program-selection`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** fix(typescript): materialize generated and packaged configuration data

### 1. Why

TypeScript programs with generated or packaged configuration dependencies are affected by this behavior. The root cause is that the checker does not materialize those active configuration dependency products. Without this correction, the compiler cannot read its declared generated inputs.

### 2. What changes

- TypeScript checks materialize generated and packaged data dependencies of active configuration files.
- Removes missing generated and packaged configuration inputs.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/backend/typescript/goals/check_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="docker-archive-staging"></a>
## fix(docker): stage archive outputs without modifying CAS links

**Decision: still needed.** Prepared code branch; qualification incomplete.

Branch: [`dspot/propose-docker-archive-staging`](https://github.com/DSpotDevelopers/pants/tree/dspot/propose-docker-archive-staging); head `e1f86fe83c6909e709226185b486734cdff14580`.
Compare: [pantsbuild main…DSpotDevelopers dspot/propose-docker-archive-staging](https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-docker-archive-staging).

Full internal PR draft for the owner:

**Title:** fix(docker): stage archive outputs without modifying CAS links

### 1. Why

Docker test execution using copied sandboxes are affected by this behavior. The root cause is that archive extraction can overwrite files hard-linked to the content-addressed store. Without this correction, sandbox outputs mutate cached input bytes.

### 2. What changes

- Docker archive extraction stages sandbox outputs before replacement, preserving symlinks, file modes and hard-linked CAS inputs.
- Removes direct extraction onto CAS-linked input files.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p docker volume_archive
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The prepared change adds its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="javascript-test-reports"></a>
## fix(javascript): export declared test reports through the core test goal

**Decision: still needed.** Code branch not prepared: creation was blocked; text is review material only.

Intended branch: `dspot/propose-javascript-test-reports`. Compare link will be valid only after the branch is prepared and pushed: `https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-javascript-test-reports`.

Full internal PR draft for the owner:

**Title:** fix(javascript): export declared test reports through the core test goal

### 1. Why

JavaScript browser and test-report consumers are affected by this behavior. The root cause is that the test rule ignores declared report arguments and output paths. Without this correction, reports, traces and screenshots disappear with the sandbox.

### 2. What changes

- JavaScript tests capture declared reports and export them through the core test report API, keeping nested evidence and coverage separate.
- Removes the silently unused report declarations.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/backend/javascript/goals/test_test.py src/python/pants/backend/javascript/goals/test_integration_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The remaining port must add its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="typescript-workspace-inputs"></a>
## fix(typescript): hydrate imported workspace package sources

**Decision: still needed.** Code branch not prepared: creation was blocked; text is review material only.

Intended branch: `dspot/propose-typescript-workspace-inputs`. Compare link will be valid only after the branch is prepared and pushed: `https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-typescript-workspace-inputs`.

Full internal PR draft for the owner:

**Title:** fix(typescript): hydrate imported workspace package sources

### 1. Why

TypeScript consumers importing workspace package source entry points are affected by this behavior. The root cause is that the inferred package_json dependency does not include that package’s JavaScript and declaration source closure. Without this correction, exports and imported workspace types are missing from the compiler sandbox.

### 2. What changes

- TypeScript checks hydrate source entry points of imported workspace packages, including their transitive imports and generated TypeScript.
- Removes resolve-wide hydration and missing imported workspace inputs.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/backend/typescript/goals/check_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The remaining port must add its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="immutable-node-store"></a>
## fix(javascript): link immutable package stores into tool sandboxes

**Decision: still needed.** Code branch not prepared: creation was blocked; text is review material only.

Intended branch: `dspot/propose-immutable-node-store`. Compare link will be valid only after the branch is prepared and pushed: `https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-immutable-node-store`.

Prerequisite: `dspot/propose-digest-subset-links`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** fix(javascript): link immutable package stores into tool sandboxes

### 1. Why

TypeScript checks repeatedly using a large pnpm install are affected by this behavior. The root cause is that each tool process materializes another copy of the package store. Without this correction, materialization repeats work and increases peak memory.

### 2. What changes

- Read-only Node tools can link their package manager’s immutable store into each sandbox instead of copying it repeatedly.
- Removes per-sandbox copies of a read-only package store.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./pants --no-pantsd test src/python/pants/backend/javascript/subsystems/nodejs_tool_test.py src/python/pants/backend/typescript/goals/check_test.py
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The remaining port must add its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="immutable-input-materializer"></a>
## fix(sandboxer): materialize immutable inputs outside the Pants process

**Decision: still needed.** Code branch not prepared: creation was blocked; text is review material only.

Intended branch: `dspot/propose-immutable-input-materializer`. Compare link will be valid only after the branch is prepared and pushed: `https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-immutable-input-materializer`.

Full internal PR draft for the owner:

**Title:** fix(sandboxer): materialize immutable inputs outside the Pants process

### 1. Why

Pants runs linking large immutable process inputs are affected by this behavior. The root cause is that the main Pants process still writes the immutable store before linking it. Without this correction, the memory cost moves from the sandboxer into Pants.

### 2. What changes

- With a sandboxer enabled, immutable process inputs are written read-only by the sandboxer instead of passing through the Pants process.
- Removes materialization of immutable blobs inside the main Pants process.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p store immutable_inputs && ./cargo test -p sandboxer --lib
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The remaining port must add its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="docker-sandbox-volumes"></a>
## fix(docker): execute through owned volumes and archive transfers

**Decision: still needed.** Code branch not prepared: creation was blocked; text is review material only.

Intended branch: `dspot/propose-docker-sandbox-volumes`. Compare link will be valid only after the branch is prepared and pushed: `https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-docker-sandbox-volumes`.

Prerequisite: `dspot/propose-docker-archive-staging`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** fix(docker): execute through owned volumes and archive transfers

### 1. Why

Docker execution through a separate daemon are affected by this behavior. The root cause is that the executor bind-mounts client-host sandbox paths that the daemon does not share. Without this correction, a container cannot read its declared inputs.

### 2. What changes

- The Docker executor transfers sandboxes through owned Docker volumes and archive copies, supporting a separate Docker daemon.
- Removes the requirement that client and Docker daemon share sandbox paths.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p docker
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The remaining port must add its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

<a id="docker-owned-volume-cleanup"></a>
## fix(docker): clean owned volumes after containers disappear

**Decision: still needed.** Code branch not prepared: creation was blocked; text is review material only.

Intended branch: `dspot/propose-docker-owned-volume-cleanup`. Compare link will be valid only after the branch is prepared and pushed: `https://github.com/pantsbuild/pants/compare/main...DSpotDevelopers:dspot/propose-docker-owned-volume-cleanup`.

Prerequisite: `dspot/propose-docker-sandbox-volumes`; inspect the incremental diff against that parent.

Full internal PR draft for the owner:

**Title:** fix(docker): clean owned volumes after containers disappear

### 1. Why

Docker executors recovering after a container disappears are affected by this behavior. The root cause is that sandbox volume ownership is lost when cleanup can no longer inspect the container. Without this correction, disposable owned volumes remain after recovery or shutdown.

### 2. What changes

- Docker sandbox volume cleanup retains ownership when a container disappears before recovery or shutdown.
- Removes orphaned owned sandbox volumes.

### 3. How it is tested

Failing-first qualification on the pinned upstream implementation is still required; no new red result is claimed here. Historical downstream commits are source provenance, not proof on upstream main.

Required native test command (not yet qualified on this proposal):

```sh
./cargo test -p docker
```

Live check: no deployed surface; this changes the build tool. The company pipeline and a deployed service were not qualified by these tests. Scoped lint and type checks remain required before submission.

### 4. Risks and what is still unproven

The touched dependency, execution or accounting behavior must retain existing consumers and platform behavior. Focused tests do not establish complete backend qualification. The branch is based on current upstream APIs, but its Rust changes require a matched native build and the listed crate tests. Undo by reverting the proposed change; no release or deployment is part of this proposal.

### 5. Rules it touches

Pants development rules apply: plain imports, named rule calls and Pants-managed Python tools. Package-manager-specific logic belongs to `PackageManager`. The remaining port must add its release note to existing `docs/notes/2.35.x.md`. No exception, allow-list, custom Pants plugin, release-branch change, guard change or judge change is proposed.

### AI disclosure

The downstream source and tests were generated with LLM assistance and reviewed internally. Codex prepared this upstream port and this internal review text. The owner must review the code, finish the listed qualification, and compose his own final upstream title and description in accordance with Pants’ contribution policy.

## Remaining work / rollback

1. Resolve the command guard’s ownership/routing conflict for fleet-platform !2005 without changing the guard.
2. Create and review the six missing ports; apply PackageManager ownership to immutable-store layout and preserve upstream TypeScript codegen and active-program semantics. Split Docker transfer/lifecycle contributions by their stated prerequisites.
3. Finish current-base red/green, scoped lint and type checks for every prepared proposal; run matched Rust tests in the existing contributor lab. None of these branches is declared fully submission-ready.
4. Update this single review file with exact tested heads and only then hand the owner the final submission set. The owner alone opens anything upstream.

Rollback is deletion of the new `dspot/propose-*` branches and `dspot/upstream-proposals` review branch. Upstream and `dspot/2.33.2-patched` remain untouched.
