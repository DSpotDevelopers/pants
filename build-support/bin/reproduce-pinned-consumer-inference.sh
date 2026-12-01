#!/usr/bin/env bash
# Reproduce first-party Node imports crossing two prepared consumer projects.
set -euo pipefail
if [ "$#" -ne 3 ]; then
  echo "usage: $0 /absolute/pants /absolute/company-checkout /absolute/results" >&2
  exit 2
fi
pants=$1
bootstrap=$2
results=$3
mkdir -p "$results"
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
cp "$bootstrap/.pants.bootstrap" "$bootstrap/pants-bootstrap-urls.json" "$root/"
cat > "$root/pants.toml" <<'CONFIG'
[GLOBAL]
pants_version = "2.33.2+dspot.16"
backend_packages = ["pants.backend.experimental.javascript", "pants.backend.experimental.typescript"]
build_patterns = ["BUILD.pants"]
[tailor]
build_file_name = "BUILD.pants"
CONFIG
printf '%s\n' '{"name":"native-consumer-probe","version":"1.0.0"}' > "$root/package.json"
git -c core.hooksPath=/dev/null init -q "$root"
cd "$root"
# Pin-shaped labels distinguish prepared source views. This does not test Git admission.
project() {
  local name=$1 pin=$2 p="packages/$1"
  mkdir -p "$p/app" "$p/plugin" "$p/libraries/$pin/library" "$p/libraries/$pin/shared"
  printf 'packages:\n  - libraries/*/*\n' > "$p/pnpm-workspace.yaml"
  printf '{"name":"@example/pinned-library","version":"1.0.0","dependencies":{"@example/shared":"workspace:*"}}\n' \
    > "$p/libraries/$pin/library/package.json"
  printf '%s\n' 'export {default} from "@example/shared";' > "$p/libraries/$pin/library/index.ts"
  printf '{"name":"@example/shared","version":"1.0.0","exports":{".":"./index.ts"}}\n' \
    > "$p/libraries/$pin/shared/package.json"
  printf 'export default "%s";\n' "$name" > "$p/libraries/$pin/shared/index.ts"
  printf '%s\n' 'export {default} from "@flowsev/library/app";' > "$p/app/index.ts"
  printf '%s\n' 'export {default} from "@flowsev/library/plugin";' > "$p/plugin/index.ts"
}
metadata() {
  local name=$1 pin=$2 p="packages/$1"
  printf '{"name":"%s","version":"1.0.0","private":true}\n' "$name" > "$p/package.json"
  cat > "$p/tsconfig.json" <<CONFIG
{"compilerOptions":{"paths":{
  "@flowsev/library/app":["./libraries/$pin/library/index.ts"],
  "@flowsev/library/plugin":["./libraries/$pin/library/index.ts"]
}}}
CONFIG
}
one=1111111111111111111111111111111111111111
two=2222222222222222222222222222222222222222
project example-one "$one"
"$pants" --no-pantsd tailor packages:: > "$results/owners.log" 2>&1
# Native source owners alone do not describe the reserved library imports.
rc=0
"$pants" --no-pantsd --nodejs-infer-unowned-dependency-behavior=error dependencies \
  packages/example-one/app/index.ts packages/example-one/plugin/index.ts > "$results/aliases-red.log" 2>&1 || rc=$?
if [ "$rc" -eq 0 ] || ! grep -Eq '@flowsev/library/(app|plugin)' "$results/aliases-red.log"; then
  echo 'The expected alias refusal was not reproduced' >&2
  exit 2
fi
metadata example-one "$one"
"$pants" --no-pantsd tailor packages:: > "$results/one-tailor.log" 2>&1
"$pants" --no-pantsd --nodejs-infer-unowned-dependency-behavior=error dependencies \
  packages/example-one/app/index.ts packages/example-one/plugin/index.ts > "$results/aliases-owned.log" 2>&1
first="packages/example-one/libraries/$one/library/index.ts"
"$pants" --no-pantsd dependencies --format=json "$first" > "$results/one.json" 2> "$results/one.log"
jq -e 'all(.[]; length > 0 and all(.[]; startswith("packages/example-one/")))' "$results/one.json"
project example-two "$two"
metadata example-two "$two"
"$pants" --no-pantsd tailor packages:: > "$results/two-tailor.log" 2>&1
"$pants" --no-pantsd tailor --check packages:: > "$results/tailor-check.log" 2>&1
second="packages/example-two/libraries/$two/library/index.ts"
# Native strict inference exits zero, but its result currently crosses project ownership.
"$pants" --no-pantsd --nodejs-infer-unowned-dependency-behavior=error dependencies --format=json \
  "$first" "$second" > "$results/two.json" 2> "$results/two.log"
cat "$results/two.json"
# This is the intended assertion: each project's library stays with its own shared source.
jq -e 'to_entries | all(.[];
  . as $entry | ($entry.key | split("/")[1]) as $consumer |
  ($entry.value | length > 0 and all(.[]; startswith("packages/" + $consumer + "/"))))' "$results/two.json"
