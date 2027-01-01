# DSpot's Pants build

This is official Pants **2.33.2** plus the reviewed fixes below. Every fix has a documented exit.
Upstream submission is optional and belongs only to the owner; it is not a build or approval gate.
Apart from the version label and this file, nothing else differs from the `release_2.33.2` tag.

Version: `2.33.2+dspot.29`. A repository pins it like any Pants version: `pants_version = "2.33.2+dspot.29"` in
`pants.toml`. The stock scie-pants launcher fetches it through `PANTS_BOOTSTRAP_URLS`, set in the repository's
committed `.pants.bootstrap`. There's no wrapper script.

Patch 26 (#80, narrowed by #83) is removed by TODO-2794: TypeScript and TSX Tailor
use upstream source ownership again. Explicit file/resource inputs stay data,
including globbed inputs, whether a pattern names a file or reaches it through
`**`; unowned TypeScript source and test files still receive compiler targets.
The full-goal controls cover both behaviours and an unchanged second pass.

| # | Patch (commits on this branch) | Review / upstream status | Exit |
|---|---|---|---|
| 1 | Install the transitive dependencies of pnpm workspace packages: upstream's own change, byte for byte (`nodejs_project_environment.py`, `package_manager.py` and both tests; its `docs/notes/2.35.x.md` entry is left out) | pantsbuild/pants#23754, merged on 2026-11-16 as `32a5115f0bc752b48501a78b3824b9bef1465235`; cherry-picked here in `+dspot.11` in place of our earlier copy, which reached the same behaviour by its own pnpm-only branch | Drops by itself at the first upstream pin that contains `32a5115f0` (it is on main, not on the 2.34.x branch: 2.35). |
| 2 | JS inference finds the owner of an imported non-module file, such as `./x.css` or `./rows.json` | Branch `dspot/js-infer-non-js-files` on this fork, on Pants main; the issue and PR are posted by a person (Pants requires human-written text) | Drop it when a Pants release we pin contains the upstream fix. |
| 3 | JS inference reads a bundler query's file: `./App.tsx?raw`, `./logo.svg?url` | Branch `dspot/js-infer-bundler-query` (on patch 2's), posted the same way | Drop it when a Pants release we pin contains the upstream fix. |
| 4 | A TypeScript `.js` specifier infers the source it compiles from: `./errors.js` -> `errors.ts`/`.tsx`/`.d.ts`, `./View.jsx` -> `View.tsx` | Branch `dspot/js-infer-ts-js-specifier` (on patch 3's), posted the same way | Drop it when a Pants release we pin contains the upstream fix. |
| 5 | TypeScript check keeps the repository-root Node project and a sandbox-relative root wrapper path (`9b4d1aed7`, `cfe58a301`) | Root-project support retained; subfolder projects use stock resolve lookup and unnamed package targets | Drop it when a Pants release we pin contains equivalent root-project/root-wrapper support. |
| 6 | Preserve TypeScript compiler inputs: imported JavaScript | DSpotDevelopers/pants#2, approved at `3fcae484e9`, and #3 (no snapshot of the installed resolve in config discovery), approved at `097d64486b`; upstream's 2.34 branch hydrates the checked targets' transitive dependencies (`029bd904d`), which does not cover our case: a TypeScript source importing a pnpm workspace package of the same Node project (`@flowsev/plugin-sdk`) reaches that package's `package_json` target, not its JS and declaration sources. Tried in `+dspot.11`'s pull request: `pants check workflows/accountancy-processes/plugin::` on dspot-company-data went from 34 to 132 errors, the 98 new ones all TS2305 `Module '"@flowsev/plugin-sdk"' has no exported member …` | Keep it at the 2.34 pin unless upstream hydrates a workspace package's sources for its importers; re-run that check on the pin. Keep config-program selection under patch 7 until upstream provides it. |
| 7 | TypeScript check builds the configs owning the selected sources, with their declared project references, rather than every member of a Node resolve; each program gets a compiler process of its own, references first, so the peak memory of a build that reuses the references' outputs is that of its largest program, not of all of them together (`--force` rebuilds the references in each process) | DSpotDevelopers/pants#2, approved at `3fcae484e9`, and #3 (no snapshot of the installed resolve in config discovery), approved at `097d64486b`; coordinator/owner owns external review and submission | Drop it when a Pants release we pin separates TypeScript programs from Node resolves. |
| 8 | TypeScript check consumes generated and packaged data dependencies of its active tsconfigs; package-shell targets build through package, never source codegen; output validation matches captured names without walking dependency links | DSpotDevelopers/pants#4, approved at `576f692d81524e907570921aa28bedfb26430f3c`; upstream preparation is parked under the owner's correction | Drop it when a pinned Pants release carries equivalent generated config-input and package/source separation. |

| 9 | JS/TS/TSX tests select existing execution environments; workspace-safe cache policy, archive extraction and Corepack paths | DSpotDevelopers/pants#5, approved at `455825ce1e72db3777a24e7d7aa6b62de12acadb` | Unblocks Pipeline 200 criterion 4; drop when a pinned upstream release provides equivalent execution-environment, bootstrap-path and cache behavior. |
| 10 | In a workspace environment, a Node.js project is installed into the checkout once per session (one install of the project, never reused from the process cache), so a new checkout under a warm cache still gets its node_modules | This branch's follow-up to patch 9 (its PR on this fork) | Drop it with patch 9, when a pinned upstream release installs workspace-environment Node.js projects per session. |
| 11 | `--changed-dependents` never selects a dependent's target generator: upstream drops the changed owners' generators (pantsbuild/pants#15313), and this applies the same rule to the dependents' generators, except one that is a direct owner (a deleted generated file); `changed_integration_test.py::test_change_dependent_in_another_generator` | DSpotDevelopers/pants#20, approved at `97887f08ba144945f672025515cb4f94dc4ddfc8`, merged to this fork's main as `a87bb3f648` | Drop it when a pinned upstream release excludes dependents' target generators from `--changed-dependents`. |
| 12 | In a workspace environment, the python-build-standalone provider installs its interpreter from the process sandbox's inputs, never from checkout-relative paths the workspace does not hold, so a `python_tests` with `environment="workspace"` gets its interpreter; `python_build_standalone/rules_test.py` | DSpotDevelopers/pants#19, approved at `b6d91e1971`, merged to this fork's main as `1d66212c47` | Drop it when a pinned upstream release installs python-build-standalone interpreters in a workspace environment. |
| 13 | A stylesheet's links infer their targets: `@import "@flowsev/design"` (a trailing `theme(...)` or `layer(...)` aside) and Tailwind's `@source "@flowsev/ui"` infer the package's node target, as a JavaScript import of the package does; `@import "./tokens.css"` infers the file's owner, and a relative link to a package's folder (Tailwind's `@source "../ui"`) that package; links resolve from the stylesheet's own folder, whichever target owns it; `@source not` links nothing. It reads the `.css` source of a `file` or `resource` target (`dependency_inference/rules.py`, `infer_stylesheet_dependencies`; eight cells in `rules_test.py`) | This fork's pull request; upstream submission optional and the owner's | Drop it when a Pants release we pin infers stylesheet `@import`/`@source` links. |
| 14 | `ruff check` also lints the `.py` files of `file` and `resource` targets when `[ruff].check_python_assets` is set (default off: stock behaviour). It is a second lint request under the same `ruff-check` id, so `--only=ruff-check` runs both, with the same Ruff, config and report; `skip_ruff_check` / `skip_ruff` are also accepted on `file`/`resource` targets (`ruff/check/rules.py`, `RuffLintPythonAssetsRequest`; six cells in `ruff/rules_integration_test.py`) | This fork's pull request; upstream submission optional and the owner's | Drop it when a Pants release we pin lints Python files owned by `file`/`resource` targets, or when no repository pinning this build sets `check_python_assets` (its Python read as data all owned by Python targets). |
| 15 | Each Pants process starts its own sandboxer on its own socket (`sandboxer-<pid>.sock`), never one socket path shared by every Pants process of a buildroot; a sandboxer killed mid-read releases its LMDB reader slots. Upstream's commit, applied unchanged but for its 2.34 release note (`sandboxer/src/lib.rs`, `sharded_lmdb/src/lib.rs`, `sandboxer/tests/integration_test.rs`) | pantsbuild/pants#23720 (fixes #23716), merged upstream as `88f57cf3e`, released in 2.34.0a0 | Drop it when the pinned upstream release is 2.34.0 or later. |
| 16 | `[test].preflight` (the address of any runnable target) and `[test].preflight_args`: before each selected test batch, the core `test` goal runs that runnable in a sandbox holding the batch's declared source closure (its targets' sources and every target they depend on, `execution_dependencies` included), with those paths as arguments; a nonzero exit fails the batch with the runnable's output and its test process never starts, in normal and `--debug` runs, whatever the target kind (pytest, `test_shell_command`, ...). Unset (the default): stock behaviour (`core/goals/test.py`, `run_test_preflight`; four cells in `backend/shell/goals/test_test.py`) | This fork's pull request; upstream submission optional and the owner's | Drop it when a Pants release we pin runs a configured input check before every test kind, or when no repository pinning this build sets `[test].preflight`. |
| 17 | Each `Sandboxer` gets its own socket, `sandboxer-<pid>-<n>.sock` (`n` counts the Sandboxers its process has created), never one socket per process: pantsd builds a new scheduler, and so a new Sandboxer, when its options change, while the old one's server still runs, and the two shared patch 15's `sandboxer-<pid>.sock`, so the new client could reach the old server and lose it mid-request ("materialize_directory() request to sandboxer process failed: transport error"; company main, app-tests 1/4, job 139571655427). (`sandboxer/src/lib.rs`, `sandboxer/src/tests.rs`) | DSpot's own; upstream 2.34 carries patch 15's per-process name, so the same defect: any upstream report is the owner's | Drop it with patch 15 when the pinned upstream release names each Sandboxer's socket on its own. |
| 18 | A digest subset looks up the files its globs match, and never walks the whole tree following its links: on a tree whose links form cycles (pnpm's workspace packages link to each other through their `node_modules`), that walk re-entered the cycles up to the link-depth limit, whatever the globs matched (company check: Pants OOM-killed at 5.4 GB, 1,856 link-depth warnings). With it, the TypeScript check's processes read pnpm's package store (`node_modules/.pnpm`) as an immutable input, linked into each sandbox, instead of a copy written into every sandbox (`NodeJSToolRequest.immutable_package_store`). The store must hold no link out of itself: the repository sets pnpm's `hoist-workspace-packages=false`. The sandboxer writes an immutable input, read-only, as it writes sandboxes, so the store's files never pass through the Pants process (`ImmutableInputs::new_with_materializer`, the sandboxer's `read_only` request; measured: linked but written by Pants, the check step's peak moved only -120 MiB, the sandboxer's saving landing in Pants). (`fs/store/src/snapshot_ops.rs` and its test; `fs/store/src/immutable_inputs.rs` and its test; `process_execution/sandboxer` and its test, `protos/pants/sandboxer.proto`; `engine/src/context.rs`; `javascript/subsystems/nodejs_tool.py`, `javascript/install_node_package.py`, `typescript/goals/check.py`; `check_inputs_test.py`) | This fork's pull request; upstream submission optional and the owner's | Drop the subset half when a pinned upstream release's subset no longer walks the tree's links; drop the store half when one links, or materializes once, a tool's installed package store, outside the Pants process. |
| 19 | A process shares one LMDB environment per shard of its local store, so dropping one of two stores opened on a directory no longer drops the process's fcntl locks on the lock files. A `--no-pantsd` run opens the store for its bootstrap scheduler and again for its main one; without this, the copy it drops released every lock, and patch 15's `mdb_reader_check` in the sandboxer it then starts reads the process's open read transactions as dead and frees their reader slots. Company CI aborted natively in `pants export --resolve=python-default` about a second in, just after the sandboxer started: `munmap_chunk(): invalid pointer`, exit 134 (2.33.2+dspot.16; jobs 140953370966 on dspot-aws-d5fb and 140932325270 on dspot-aspire5). Upstream's commit, excluding its 2.34 release note and the unused clock imports in its tests (`sharded_lmdb/src/lib.rs` and its tests, `pantsd/src/lib.rs`, `bootstrap_options.py`, `process_manager.py`, `global_options_test.py`) | pantsbuild/pants#23746, merged upstream as `21913fe47`, released in 2.34.0rc0; it is upstream's follow-up to #23720 (patch 15), which names this lock loss | Drop it with patch 15 when the pinned upstream release is 2.34.0 or later. |
| 20 | The sandboxer's runtime bounds its blocking pool to Pants' own executor rule (3 x its worker threads, as Pants' `max_threads` is 4 x its core threads), never tokio's default of 512. Materializing a directory runs one blocking file operation per file, and the sandboxer starts every file of a directory at once, so writing pnpm's 44,699-file store filled the whole pool: 518 threads, and about 0.45-0.62 GB of anonymous memory kept for the rest of the run beside every test (company PR checks on 6 GiB slots; measured on DSpotDevelopers/dspot-company-data#12408). (`sandboxer/src/lib.rs` `runtime` and `max_blocking_threads`, `sandboxer/bin/server.rs`, `sandboxer/src/tests.rs`) | DSpot's own; upstream's sandboxer server still runs under a default `#[tokio::main]`: any upstream report is the owner's | Drop it when the pinned upstream release bounds the sandboxer's blocking threads. |
| 21 | JavaScript inference continues through call-expression children after collecting a direct import/require, so literal modules inside callback and argument calls enter the ordinary target graph; parser cache version 2.18.1 invalidates the former missing edges. No whole-project hydration or explicit consumer edge is added. (`dep_inference/src/javascript/mod.rs` and tests, crate manifest and Cargo lock) | DSpotDevelopers/pants#71, approved at `6d33b8c69abb75002ebd0392d2bc66d0f1b88f8c`, merged as `1da1945e6e607b9a1808f2f17cb7d19688e23cf7` | Drop it when a pinned upstream release infers literal imports/requires nested in call arguments and callbacks with the same no-infer pragma behavior. |
| 22 | The native graph lookup index and Entry retain one shared immutable Arc-backed node payload instead of cloning the task and its Params; the head-owned release builder gates the full graph crate before packaging | DSpotDevelopers/pants#74, approved at `cc45b92bc01155fffec966c66baa6b2f533504b4`, merged as `c658beb6c9`; exact-head run 46348036056 passes all 20 active graph tests; same-output native query anonymous peak 1865.35 -> 1772.76 MiB (92.59 MiB less); whole-company-slot qualification remains on TODO-609 | Drop the payload patch when a pinned upstream release shares one immutable node payload between the lookup index and Entry. |
| 23 | The native memory summary iteratively follows each Python object's data referents, excluding shared interpreter metadata and counting retained children once across sharing and cycles instead of reporting only shallow headers (`util/collections.py` and its existing tests) | DSpot's own; native regression on dspot.22 reports 72 bytes for a nested 1 MiB allocation before repair | Drop it when the pinned upstream release reports retained data iteratively without following shared interpreter metadata. |
| 24 | Interned graph parameters retain one canonical Python object per strict type and equal value, using the same atomic dictionary operation for its id and payload (`engine/src/interning.rs` and the existing scheduler tests) | DSpot's own; dspot.22's native scheduler retains 24 equal 128 KiB payloads for 24 distinct consumers instead of one | Drop it when the pinned upstream release's parameter interner shares the canonical payload as well as the identifier. |
| 25 | First-party Node import candidates come from the source owner's Node project and its declared workspaces, rather than every package in the repository. Independent consumers may keep different copies with the same package name; sources without a package owner cannot borrow another project's packages. (`javascript/dependency_inference/rules.py` and its existing tests) | DSpot's own; [upstream workspace install model #20826](https://github.com/pantsbuild/pants/pull/20826) is related context, not a fix or a tracking report for this inference defect. A dedicated upstream submission belongs to the owner. | Drop it when a pinned upstream release scopes candidates by Node project/workspace and passes both npm and pnpm two-consumer ownership controls and the unrelated-package and undeclared-package-manager refusal controls. No upstream release containing this correction is identified yet. |
| 27 | Ordinary source-ownership queries do not request every candidate's BUILD-file address when BUILD-file matching is disabled (`engine/internals/graph.py` and its existing tests). | DSpot's own; TODO-794 native company selector control: peak process RSS 2127.40 -> 1666.31 MiB, with 3015 byte-identical addresses. Whole-part qualification remains required. | Drop it when a pinned upstream release avoids these unused ownership dependencies and passes the ordinary-file and requested-BUILD-file native graph controls. |
| 28 | An ESLint lint backend, `pants.backend.experimental.javascript.lint.eslint` (`backend/javascript/lint/eslint`, only `register.py` under `experimental`, as Prettier): `pants lint` runs ESLint on JS/TS/TSX/JSX sources and tests from the flat config (`eslint.config.*`) and the suppressions baseline (`eslint-suppressions.json`) of their project, with the configuration's own imports staged; `[eslint].install_from_resolve` runs the resolve's own ESLint and plugins; `skip_eslint` opts a target out | DSpot's own (TODO-10834): the company's TS/JS lint step is a CI script outside Pants because stock 2.33.2 has no ESLint backend; upstream's candidate is pantsbuild/pants#22663 (open, same backend name) | Drop it when a pinned upstream release ships an ESLint lint backend under this name that stages the flat config with its imports and the suppressions file, runs from a resolve, and passes `rules_integration_test.py`. |

| 29 | Source ownership resolves and indexes each declaring directory's targets once, by the directory's name, rather than collecting, ordering, hashing and rescanning every generated source for every file request. Wildcards and exclusions still use the native matcher; BUILD-file ownership still considers every candidate. (`engine/internals/graph.py` and its existing tests) | DSpot's own: a company planning profile found 7,533,513 candidate checks for 2,092 requests; the root BUILD census alone contributed 5,061,980. The native regression fails with 128 field visits instead of at most 32 before repair; a second one fails with 992 target hashes instead of none for directories that are already indexed. | Drop it when a pinned upstream release neither rescans nor re-sorts the generated-source candidates of a directory for each file, passes the ownership controls and preserves the exact company selection. |
| 30 | Completed `LockedMap` memo-cache reads use the ready cell without releasing and reacquiring the interpreter lock or reconciling an entry they did not insert (`engine/src/externs/memo.rs`). Misses, pending initialization and contended map locks keep the detached initialization path. | DSpot native graph profile: target generation repeatedly reads class/field metadata through this cache, with interpreter attachment dominating worker samples. | Drop it when a pinned upstream release avoids interpreter handoffs on completed memo reads and passes the cache, concurrency and key-release controls. |
| 31 | Node package ownership reuses the existing first-party package target collection instead of expanding every source's ancestor targets and checking their fields again (`javascript/package_json.py` and its existing tests). Nearest-package selection, residence-directory boundaries, third-party dependencies and independence from query filters remain unchanged. | DSpot company planning profile: repeated owning-package scans account for 9.38% of sampled thread time; the native regression retains the exact owners but fails on repeated address expansion before repair. | Drop it when a pinned upstream release reuses package-only candidates for ownership and passes the nearest-package, sibling-boundary, dependency and query-filter controls. |
| 32 | `[python-infer].ambiguity_behavior` and `[shell-setup].ambiguity_behavior` (`warning`, the default: stock behaviour; or `error`): with `error`, a Python target whose inferred import or asset, or a shell target whose `source`d file, more than one target owns, with none chosen by its `dependencies` (an include, or `!` ignores leaving one) or `ambiguity_resolution`, fails with `AmbiguousDependencyError`, naming each import or asset and its owners: exactly what Pants otherwise only warns of ("cannot safely infer a dependency because more than one target owns this"), and infers no dependency for. An ambiguous import already ends unowned, which `unowned_dependency_behavior = "error"` refuses; an ambiguous asset (a file or resource path), an import that may be missing (`except ImportError`) and a shell `source` had no way to fail, so the folder rules let a forbidden one through. JavaScript links every owner and needs no option. (`core/util_rules/ambiguous_dependency_behavior.py`, used by the Python and shell inference rules; `rules_test.py::test_infer_python_ambiguity_behavior`, `shell/dependency_inference_test.py::test_ambiguity_behavior`) | DSpot's own: dspot-company-data's Pipeline 200 criterion 3 counts these warnings, and only its nightly measure saw a change make one (20 Dec, `catalog-load.mjs`, two `files` owners). Upstream submission optional and the owner's | Drop it when a pinned upstream release can fail on an ambiguous inferred owner, or when no repository pinning this build sets `ambiguity_behavior`. |
| 33 | The folder rules (`__dependencies_rules__`, `__dependents_rules__`) judge every target that can link to another one. Stock judges only targets with a `dependencies` field, so the `execution_dependencies` and `runnable_dependencies` of a `test_shell_command` were never judged; `archive` and `package_shell_command` are in the same case. `pants lint` and the same check in the other goals now share one field set. A shell or ad-hoc process also resolves its target's own links before it stages them, so `pants test` refuses a forbidden one as it does for a Python test. A `!` ignore in the `dependencies` field (or `output_dependencies`) no longer hides the same address in a special link field, which does not support ignores and is always used whole. (`backend/visibility/rules.py` `VisibilityValidateFieldSet`; `backend/visibility/lint.py`; `core/util_rules/adhoc_process_support.py` `resolve_execution_environment`; `engine/internals/graph.py` `resolve_dependencies`; `lint_integration_test.py`, `process_inputs_integration_test.py`, `graph_test.py`) | DSpot's own: dspot-company-data's `ci/tests` shell test used a target of `ci/controls` against that folder's rule, and only the nightly Pipeline 200 count showed it. Upstream submission optional and the owner's | Drop it when a pinned upstream release judges targets whose links stand only in such fields and passes these tests. |

JSON compiler inputs use stock `file` targets with explicit dependencies. The compiler no longer
collects `resource` targets as JSON inputs; the existing file-target compiler test covers this path.
Module-specific declarations use stock `file` targets and explicit dependencies too. TypeScript and TSX
default globs and module-extension inference no longer carry the module-specific additions.
Package exports keep stock runtime-source inference. Declaration sources use ordinary TypeScript
ownership; exported data uses the stock `package_json(dependencies=[...])` field.
Static tsconfig data uses the same stock file dependency path. Patch 8 collects generated sources and
packages only; it no longer stages static file/resource data reached solely through a config owner.
Subfolder TypeScript project roots use unnamed `package_json()` targets and stock resolve lookup.
The repository-root case retains its discovered resolve and relative wrapper path: the stock empty-path
lookup and leading-slash wrapper filename do not provide a working root-project path in this release.

## Rules for this branch

`+dspot.29` releases patch 33 (#102): the folder rules also judge the links of a shell test, and a `!` ignore no
longer hides an input that the process uses. It holds `+dspot.28` and that patch, nothing else. Only Python files
change; the native build inputs are those of `+dspot.28`. A repository may hold links that only this build refuses, so
it repairs those first (`pants lint --only=visibility ::`), then moves its pin.

- Fixes are reviewed on this fork and recorded above with their removal conditions. The owner clarified on
  2026-11-12 that an open upstream PR is not required. Only the owner may submit or discuss changes upstream.
- `+dspot.2` is the same source as `+dspot.1`, rebuilt with only the version label changed, so it can be published as an
  immutable release (immutable releases were enabled on this fork after `+dspot.1` was published). `+dspot.3` adds
  patches 3 and 4; `+dspot.4` adds patch 5; `+dspot.5` adds patches 6 and 7; `+dspot.6` corrects them (#3: config
  discovery inventories sources and configs, never the installed resolve's links). `+dspot.7` adds patch 8
  from the approved config-input and package/output-validation fix. `+dspot.8` adds patch 9; `+dspot.9` adds patch 10; `+dspot.10` adds patches 11 and 12. `+dspot.11` replaces patch 1 with upstream's merged #23754 (owner, 16 Nov: where Pants already has a way, we use theirs); patch 6 stays, as its row says why. `+dspot.12` adds patch 13; `+dspot.13` adds patch 14; `+dspot.14` adds patch 15; `+dspot.16` adds patch 17; `+dspot.17` adds patch 18 (#63, a digest subset never walks the links it does not match; #60, pnpm's package store linked into the TypeScript check's sandboxes). `+dspot.18` adds patch 19; `+dspot.19` adds patch 20; `+dspot.20` adds patch 16's common test-input preflight. `+dspot.21` adds patch 21's nested-call inference repair; the selected TypeScript input boundary from #69 remains unchanged. `+dspot.22` adds patch 22's shared graph-node payload. `+dspot.23` adds patch 23's iterative memory summary and patch 24's canonical interned-parameter payload (#76). `+dspot.24` adds the reviewed Python-only fixes in #78 (project-scoped Node imports, patch 25), #80 (TypeScript/TSX compiler ownership beside audit resources, patch 26) and #81 (unused BUILD-file ownership fan-out removed, patch 27). Its Rust sources and native build inputs are unchanged from `+dspot.23`. `+dspot.25` incorporates #83 and #84: #84 removes patch 26 and its intermediate explicit-data-owner helper, restoring upstream source ownership for TypeScript and TSX. Explicit file/resource ownership, including globbed data, is respected; unowned compiler and test sources are still tailored. The memory repair from #81 remains included. Native inputs are unchanged from `+dspot.24`. `+dspot.27` adds patch 28, the ESLint lint backend, patch 29 and patch 30, which changes the native engine. `+dspot.28` adds patches 31 and 32, patch 7's compiler process for each program (#101), the planner repairs of #93, #94 and #95, and the linux_aarch64 build (#99). `+dspot.29` adds patch 33. Every release from `+dspot.2` on is
  immutable: the launcher can't check the PEX's hash.
- When a patch's upstream PR is released, the next build drops it and bumps the `+dspot.N` label. When none is left,
  repositories go back to the plain official version and this branch is retired.
- Building:
  - use Pants' own release steps (`.github/workflows/release.yaml`: `release.py build-wheels`, then
    `package src/python/pants:pants-pex`) with `VERSION` set to the label above, on our own machines, never on
    GitHub-hosted runners. Every native file is linked against glibc 2.28 (the manylinux_2_28 floor), not in the
    manylinux container, which our runners refuse: `build-support/bin/dspot_release_build.sh`, run by the build job
    of the default branch's `dspot-pants.yaml` (a `pull_request_target` run reads its workflow from `main`, never
    from this branch; the script comes from the pull request's head), links them through zig's 2.28 stubs, and
    `dspot_glibc_floor.py` refuses the release when any native file of its wheel or PEX needs a newer glibc;
  - the artifacts' names follow the official ones, `pants.<version>-cp314-<platform>.pex`.
- Qualifying a change: a pull request runs its change and its direct dependents (`dspot-pants.yaml`'s `tests`
  job). `.github/workflows/dspot-pants-nightly.yaml` runs every suite of the qualified scope
  (`build-support/bin/dspot_qualification_scope.toml`) once a day, and on a branch when dispatched. A change whose direct dependents are most of Pants (an edit to `src/python/pants/BUILD`) qualifies
  on that run.

## Source for this build

- Official base: `release_2.33.2`.
- Patches 1–5 are unchanged from immutable `2.33.2+dspot.4` (`835b8525b1`).
- Patches 6 and 7 are immutable `2.33.2+dspot.5`'s source (DSpotDevelopers/pants#2 at `3fcae484e9`, release commit
  `f8b6420a97`) plus DSpotDevelopers/pants#3 at `097d64486b`: its red control (`e4622b2c0`) and fix (`097d64486`),
  which inventory the source/config query input instead of snapshotting the prepared process's installed resolve
  (the pnpm workspace link cycle).
- Patch 8 was merged as `1c86a5a475cfe98fba5e0b6bfdc2c241010b089e` and is the approved source of DSpotDevelopers/pants#4 at `576f692d81524e907570921aa28bedfb26430f3c`:
  selected config data and package inputs, package/source separation and link-safe output validation.
- Patch 9 was merged as `4795dd5e5a49f350ddf9b6d7716e2e0cd086a1b7` (DSpotDevelopers/pants#5).
- Patch 10 was merged as `0ddb1517a9339087227fd4fa7dcb414b7c420a71` and is the approved source of DSpotDevelopers/pants#6 at `d58ac2fc71503d15ea6a9c8aaa079f04e2bd1977`:
  a workspace environment installs its Node.js project once per session.
- Patch 11 came with DSpotDevelopers/pants#24 (`c19349874`, and `0a1a1c035`'s formatting): DSpotDevelopers/pants#20's change,
  approved at `97887f08ba` and merged to this fork's main as `a87bb3f648`.
- Patch 12 is DSpotDevelopers/pants#19, merged as `1d66212c47`, cherry-picked here (`-m 1 -x`): the provider's rules and their test.
- `+dspot.11` takes upstream's way for patch 1 (owner DM 1034404, 16 Nov): its files are upstream's `32a5115f0` (pantsbuild/pants#23754). Patch 6 was tried with upstream 2.34.x's transitive hydration and kept: row 6 names the failing case.
- Patch 13 is this fork's stylesheet-link inference (`+dspot.12`): the company's app lane selects an app when a design
  library it styles itself with changes, which stock inference cannot see (it reads JavaScript and TypeScript only).
- Patch 14 is this fork's Ruff check of Python assets (`+dspot.13`): the company lints every tracked `.py` file, and 76
  of them are fixtures and other Python owned only by `file`/`resource` targets, which stock `ruff check` skips. Without
  it that lint stays a CI step outside Pants (`git ls-files '*.py' | xargs ruff check`).
- Patch 15 is upstream's per-process sandboxer socket (`+dspot.14`, pantsbuild/pants#23720 for #23716).
- Patch 16 is this fork's test-input preflight (`+dspot.20`): dspot-company-data retires a whole-tree workflow-test
  source scan, and a check run only by pytest would let `test_shell_command`/unittest targets bypass it.
- Patch 17 is the per-Sandboxer socket repair (`+dspot.16`, DSpotDevelopers/pants#41), retained in `+dspot.17`.
- This release commit changes only this record and `src/python/pants/VERSION`.

## Publishing a release

As `+dspot.28` was published. A published release can't be changed, so every check comes before that step.

1. A pull request changes the label and this record. Its run of `dspot-pants.yaml` builds both machines' files from the
   pull request's head: `build` the linux_x86_64 wheel and PEX, `release-aarch64` the linux_aarch64 ones. Both jobs
   refuse a native file that needs a newer glibc than 2.28. Every part of `tests` and `result` must be green.
2. After the merge, the merged tree must be the tested tree (`git rev-parse <commit>^{tree}` on both).
3. That run's `release.tar.gz` and `release-aarch64.tar.gz` are taken from the build store, each with its `.sha256`.
   The store keeps them for seven days. They are the files to publish, never a local rebuild.
4. Both archives must match their `.sha256`. Each PEX and wheel must name this version and its machine, hold the
   merged source's Python files byte for byte. Each PEX answers `pants --version` with the label before a
   repository names it.
5. The release stands on the merge commit, with both PEXes, both wheels, the testutil wheel and `SHA256SUMS`. After
   publishing, the files downloaded from their public addresses must match `SHA256SUMS`.
6. A repository moves its pin last: first its runners hold the file, then it trusts the file's checksum, then it names
   the version.

## JavaScript test execution environments (patch 9)

DSpotDevelopers/pants#5 was approved at `455825ce1e72db3777a24e7d7aa6b62de12acadb` and merged with a
merge commit at `4795dd5e5a49f350ddf9b6d7716e2e0cd086a1b7`. JavaScript, TypeScript and TSX tests and
their generators carry the existing execution environment into the stock test goal. Workspace results use
that environment's session cache policy, and archive extraction and Corepack preparation address their
sandbox inputs and outputs even when commands execute in the checkout. The package test script still receives
exactly the selected files.

This unblocks Pipeline 200 criterion 4 (BUILD files not from tailor): ordinary tailor-generated test targets can
replace handwritten test-as-source declarations and folder-runner inventories once this build is consumed.
Remove patch 9 when a pinned Pants release provides equivalent test-environment selection, sandbox bootstrap
paths and workspace result-cache behavior. Only the owner controls upstream submission.

This release adds patch 9 to immutable `2.33.2+dspot.7`. Its Rust and native-bootstrap source trees are
unchanged, so the four native binaries are reused byte for byte from that release's checksum-verified PEX.
The Python distribution and PEX are built from this source using stock Pants packaging targets.

## Workspace installs (patch 10)

Patch 9 gave workspace test results the environment's session cache policy, but not the install those tests read.
There the install's result is the project's `node_modules` in the checkout, which processes read in place, so a
cached install skipped in a new checkout leaves the tests with no `node_modules`. In a workspace environment the
project is now installed once per session, as one install of the whole project: every package of a project shares
its `node_modules` tree, and concurrent per-package installs into one tree race. Sandboxed environments keep the
cached per-package install and its captured `node_modules` digest unchanged.

## Buildbarn from containerized jobs

Buildbarn's test stacks copy their configuration and empty state directories into project-scoped
Docker volumes. An owned relay reaches the services on their Compose network over Docker exec;
only the test process listens locally. No daemon-host directory or published port is used.
Remove this patch when the pinned upstream stack supports a separate Docker daemon this way.

## Docker sandbox archive transfer

The Docker executor's archive helper stages each returned sandbox before replacing local inputs,
retaining modes and symlinks without overwriting hard-linked CAS data. It refuses foreign roots,
special files and traversal outside staging. The executor and retained replay copy declared inputs/outputs through owned sandbox volumes; recovery/shutdown deletes those volumes and preserves named caches.
The lifecycle primitive allocates disposable sandbox volumes and accepts their retained identity after a container disappears.
Remove these patches when a pinned upstream executor supports a separate daemon through volume/copy I/O.

## JavaScript test reports

`+dspot.26` fixes the JavaScript test rule's unused `node_test_script` report fields.
With `--test-report`, the process receives `report_args` and captures `report_output_files` and
`report_output_directories`, including nested files. The last test attempt's report subset is
returned through `TestResult.xml_results`, the existing core report API for all report formats.
Pants writes it under `<test-report-dir>/<test-batch>/`, where the batch uses the core test result's
path-safe description. This keeps identically named reports from separate test batches apart.
Workspace member paths are removed from the report subset before that batch prefix is added.
Coverage stays in its own subset; report settings have no effect without `--test-report`.

This removes the silent loss of declared browser evidence when the sandbox is deleted, allowing
Pipeline 200 criterion 7 to use native test reports without an external artifact-copy script.
The regression covers successful and failed tests, root/subfolder/workspace packages, nested binary
outputs, missing optional directories, and coverage with reporting enabled or disabled.
Exit: drop this correction when the pinned upstream release exports those declared JavaScript test
reports through the core report API and passes these controls. No upstream release with that fix is
identified; only the owner may submit it upstream. Company pins stay on `+dspot.25` until the released
candidate preserves the real browser reproducer's trace and screenshot.

## ESLint lint backend (patch 28)

`+dspot.27` adds `pants.backend.experimental.javascript.lint.eslint`, a lint-only backend (no `fmt`, no `--fix`).
Its field set requires `JSRuntimeSourceField`, the base of the JavaScript, JSX, TypeScript and TSX source fields, so
it owns every JS/TS source and test target. One process per resolve partition runs ESLint from the resolve's project
directory over the batch's files, by their sandbox paths. Its inputs are the batch's sources; every `eslint.config.*`
and `eslint-suppressions.json` from the build root down to each source's directory; and the transitive closure of
those configuration files' owners, so what a flat configuration imports (a shared configuration or a plugin of the
repository's own) is in the sandbox. With `[eslint].install_from_resolve`, ESLint and its plugins come from that
resolve's lockfile, linked from its package store, read-only. ESLint's own exit code is the lint result: 0 passes,
1 fails with its messages, 2 (a configuration error) fails. `[eslint].args` carries extra flags, such as
`--no-warn-ignored --no-inline-config`.

Exit: drop this patch when a pinned upstream release ships an ESLint lint backend under this name with those inputs
and passes `rules_integration_test.py`. pantsbuild/pants#22663 is the open candidate; only the owner may submit
upstream.

## Source ownership candidate index (patch 29)

Ancestor BUILD generators may own thousands of files outside a requested file's directory. Resolving
those generators is already cached, but matching each expanded candidate for each imported file was
quadratic in the number of source requests and generated files. Each tiny native matcher call also
detaches and reattaches to Python, amplifying that unnecessary work under concurrent ownership queries.
The rule now indexes literal include paths per declaring directory in the scheduler's ordinary cache.
The index is asked for by the directory's name, and the index rule itself resolves the targets resident
there. Asking for it by the targets themselves made every file request collect, sort and hash all the
targets of all the directories above it, only to find the index that was already there: about a quarter
of the processor time of a company planning question. Sibling queries share their ancestors' indexes
instead of retaining a new copy of every ancestor path with each different local candidate set. Queries
construct and call the unchanged native matcher only for possible literal owners and wildcard
candidates; indexes retain the existing target tuple, not an eagerly constructed matcher tuple. Native
matching still decides exclusions and normalized/escaped glob semantics. Live/deleted candidate
resolution, global filters, BUILD ownership, source blocks and unmatched-source reporting are unchanged.
The index depends on the directory's BUILD files and source globs, so a target or file that is new,
changed or gone creates a new index through normal invalidation. No repository-specific target, glob,
exception or selection policy is added.

This removes the repeated literal-candidate matching loop. The index is required to remove that work;
changing company census inputs would leave the same defect for any other ancestor generator. Tests cover
shared ancestor indexes, no repeated work for an indexed directory, lazy matcher construction, changed
source declarations, a target that is new or gone between two questions, files with one, several and no
owners, literal/normalized/glob patterns, exclusions, deleted and moved sources, generated targets under
a global filter, and existing BUILD-file behaviour. No new release or company pin is claimed by this
source change. Exit: remove patch 29 when a pinned upstream release provides equivalent indexed
ownership and passes these controls plus the exact company selection comparison. Rollback: revert this
source change and its consuming pin. Hosted company planning qualification remains required.

## Completed memo-cache reads (patch 30)

Graph construction generates file targets concurrently. Each target reads memoized class and field
metadata, but `LockedMap.get_or_insert` previously detached from Python even when a value was already
ready, then attached again to clone the result. It also reconciled the key a second time on every read,
although reconciliation is needed only after populating an entry. Those handoffs turn cache hits into
interpreter-lock contention between rule workers.

A completed cell now returns its value under a nonblocking map read while still attached to Python.
An unavailable map lock, an absent entry or an unfinished cell uses the existing detached initialization
path. No thread blocks on the map or another thread's initialization while holding the interpreter.
The map, exactly-once computation, failed-computation retry semantics and invalidation helpers stay the
same. Removed: the interpreter handoff and redundant reconciliation from completed cache reads.

Exit: remove patch 30 when a pinned upstream release supplies that behavior and passes the memoization,
concurrent-initialization, invalidation and key-release controls. No upstream submission is claimed;
external contributions belong to the owner. Rollback: revert this change and its consuming pin. The
standalone native probe and local graph experiment do not qualify a complete release: the fork's own
native build/CI and hosted company before/after on the same change remain required before adoption.
