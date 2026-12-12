set -euo pipefail
export BASE_SHA="$(git rev-parse --verify HEAD^1)"
python3 - <<'PY_SCOPE'
import json
import os
from ci.pipeline_scope import PACKAGES_ENV, changed_packages, published, schemas_needed, scope_paths

scope = "ci/pipeline-scope.txt"
os.environ[PACKAGES_ENV] = published(scope, scope_paths(scope))
answer = {"base": os.environ["BASE_SHA"], "scope": published(scope, ()).split()[0],
          "packages": changed_packages(scope, os.environ["BASE_SHA"],
              addresses_out=os.path.join(os.environ["RUNNER_TEMP"], "plan-selected.txt"))}
selected = os.path.join(os.environ["RUNNER_TEMP"], "plan-selected.txt")
schemas = schemas_needed(scope, selected)
with open(os.environ["GITHUB_OUTPUT"], "a") as output:
    print("packages=" + os.environ[PACKAGES_ENV], file=output)
    print("audit=" + json.dumps(answer), file=output)
    print("schemas=" + str(schemas).lower(), file=output)
PY_SCOPE
# A test too slow or large for a small slot (its own heavy tag) runs alone on the heavy class.
# Query-local filters retain the discovery graph until the complete phase's EXIT trap.
pants --spec-files="$RUNNER_TEMP/plan-selected.txt" --filter-tag-regex='-^nightly$' \
  --filter-target-type=python_test,test_shell_command,shunit2_test,javascript_test,typescript_test,jsx_test,tsx_test \
  list | tee "$RUNNER_TEMP/plan-tests.txt"
: > "$RUNNER_TEMP/plan-heavy.txt"
: > "$RUNNER_TEMP/plan-engine.txt"
if [ -s "$RUNNER_TEMP/plan-tests.txt" ]; then
  pants --spec-files="$RUNNER_TEMP/plan-tests.txt" --filter-tag-regex='^heavy$' list > "$RUNNER_TEMP/plan-heavy.txt"
  # the selected tests that run against the pinned engine (the tag sits on test targets only)
  pants --spec-files="$RUNNER_TEMP/plan-tests.txt" --filter-tag-regex='^pinned-engine$' list > "$RUNNER_TEMP/plan-engine.txt"
fi
# A compiler source can need the engine without selecting an engine-backed test.
# Ask Pants for its Node packages, then read their real package-manager links.
pants --spec-files="$RUNNER_TEMP/plan-selected.txt" --filter-tag-regex='-^nightly$' \
  --filter-target-type=javascript_source,typescript_source,jsx_source,tsx_source,javascript_test,typescript_test,jsx_test,tsx_test \
  list > "$RUNNER_TEMP/plan-node.txt"
: > "$RUNNER_TEMP/plan-packages.txt"
if [ -s "$RUNNER_TEMP/plan-node.txt" ]; then
  pants --spec-files="$RUNNER_TEMP/plan-node.txt" filedeps --transitive > "$RUNNER_TEMP/plan-packages.txt"
fi
pants run ci/corpus_engine_links.py -- --needed "$GITHUB_OUTPUT" "$RUNNER_TEMP/plan-engine.txt" < "$RUNNER_TEMP/plan-packages.txt"
heavy=$(paste -sd, "$RUNNER_TEMP/plan-heavy.txt")
# each heavy part with its one target's address as Pants' own filter: the exact address, anchored and escaped
heavy_parts=$(jq -Rnc '[inputs | select(length > 0)
  | {part: ., filter: (["^" + gsub("(?<c>[.^$*+?()\\[\\]{}|\\\\])"; "\\\(.c)") + "$"] | tojson)}]' "$RUNNER_TEMP/plan-heavy.txt")
echo "heavy=,$heavy," >> "$GITHUB_OUTPUT"
echo "heavy_parts=$heavy_parts" >> "$GITHUB_OUTPUT"
