# Pinned consumer library imports: stock inference boundary

Observed 1 December 2026 with company main `c566a03ba3` and its pinned
Pants `2.33.2+dspot.16`. This is a reproduction, not an implemented repair.

## Why this matters

Company [#12549](https://github.com/DSpotDevelopers/dspot-company-data/pull/12549)
adds a native consumer with `@flowsev/library/app` and `@flowsev/library/plugin`.
The engine resolves those names through that consumer's exact `library.lock`.
Stock source owners do not supply that binding. Generating TypeScript paths can
resolve the two names, but a complete dependency graph must retain the selected
library project's own dependency owners as well.

Current company main has no other `packages/*/package.yaml` consumers. Its
`packages/ui`, `packages/store` and similar directories are Node libraries.
There is no existing native-consumer CI preparation to copy. The lane runs
`pants --changed-since=origin/main tailor --check` without installing the
consumer's pinned source view first.

## Native reproduction

Run the checked-in shell probe. It creates a disposable build root, uses the
company's existing stock bootstrap, and removes the build root afterwards:

```sh
bash build-support/bin/reproduce-pinned-consumer-inference.sh \
  /absolute/path/to/pants \
  /absolute/path/to/company-checkout \
  /absolute/path/to/results
```

It needs Git, jq and the already qualified Pants launcher. No Node installation,
engine, server, credentials or provider is used. The forty-character labels
identify two invented prepared views; this probe does not test Git admission.

1. Source owners alone: strict inference refuses the reserved library imports.
2. Generate an owner and local TypeScript paths for one prepared project:
   strict alias inference succeeds; the library resolves its shared import to
   that project's own `shared` package.
3. Add a second independent prepared project with the same shared package name
   and different source: Tailor's check and strict native inference both exit
   zero. The first project's source is unchanged. Nevertheless, its shared
   import moves to the second project's owner.

The native JSON for step 3 is:

```json
{
  "packages/example-one/libraries/1111111111111111111111111111111111111111/library/index.ts:library0": [
    "packages/example-two/libraries/2222222222222222222222222222222222222222/shared#__example/shared"
  ],
  "packages/example-two/libraries/2222222222222222222222222222222222222222/library/index.ts:library0": [
    "packages/example-two/libraries/2222222222222222222222222222222222222222/shared#__example/shared"
  ]
}
```

The probe's final assertion requires each result to stay under its own consumer.
It fails on the pinned build. Removing the second project restores the first
project's correct owner. Native inference reporting success is not sufficient.

A separate real-pin experiment materialized #12549's app/plugin source from
`5b33c2e01bff41e00c211d178e29b4c67c80c12e`, with no copied BUILD declarations.
After generated owners and asset owners, strict transitive inference succeeded,
but included first-party owners from the surrounding checkout (`packages/ui`,
`packages/store`, `workflows/accountancy-library/core`). That experiment alone
does not prove those dependencies came from the library pin. It was not shipped.

## Root and required repair

`all_first_party_node_package_targets` in
`src/python/pants/backend/javascript/package_json.py` returns packages from the
whole build root. `map_candidate_node_packages` in
`src/python/pants/backend/javascript/dependency_inference/rules.py` folds that
whole list into a dictionary keyed only by package name. A same-name package in
another prepared project overwrites the first one. A source root or more owners
does not change that map's key or project scope. The same code remains on fork
commit `1f5d302188a03daff211eb5cf633abc9070d0588`; that newer build was not executed
for this reproduction.

The required fork fix is project-scoped first-party Node package resolution:
use the requesting owner's declared Node project/workspace and dependency
relationship to select its candidate packages. Keep stock inference and strict
unowned refusals. Qualify two same-name packages in different prepared projects,
ordinary shared workspace imports, undeclared imports, and a pin change that
must not move another consumer's owners.

After that fix, CI/install can export each admitted lock's exact source view and
normal project/path metadata, then run stock Tailor with generated owners. Do
not add a global alias, map the consumer to library HEAD, rewrite transitive
imports in company code, add explicit inferred edges, or record an exception.

**Patch exit:** drop the project-scope patch when a pinned upstream Pants release
passes those native cases and selects the correct owners for two independent
pinned consumers. No patch/debt entry is added by this evidence-only branch.
