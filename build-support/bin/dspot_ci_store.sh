#!/usr/bin/env bash
# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

# Native/release handoff and Rust caches in the fleet's existing Garage bucket.
# CI jobs bind the repository's Vault-mastered secrets to the transfer environment.
set +x
set -euo pipefail
export AWS_ACCESS_KEY_ID="${CI_ARTIFACTS_S3_ACCESS_KEY_ID:?runner Garage writer key missing}"
export AWS_SECRET_ACCESS_KEY="${CI_ARTIFACTS_S3_SECRET_ACCESS_KEY:?runner Garage writer secret missing}"
export AWS_EC2_METADATA_DISABLED=true AWS_MAX_ATTEMPTS=1 AWS_PAGER=''
export AWS_REQUEST_CHECKSUM_CALCULATION=when_required AWS_RESPONSE_CHECKSUM_VALIDATION=when_required
export AWS_CONFIG_FILE=/dev/null AWS_SHARED_CREDENTIALS_FILE=/dev/null
unset AWS_SESSION_TOKEN AWS_PROFILE

stage="$(mktemp -d "${RUNNER_TEMP:?}/pants-store.XXXXXX")"
trap 'rm -rf -- "$stage"' EXIT
aws="${CI_ARTIFACTS_AWS:-${RUNNER_TOOL_CACHE:?}/aws-cli/2.32.0/bin/aws}"
if [[ ! -x "$aws" ]]; then
  root="${RUNNER_TOOL_CACHE}/aws-cli/2.32.0"
  mkdir -p "$root"
  exec 9> "$root/install.lock"
  flock 9
  if [[ ! -x "$aws" ]]; then
    curl --fail --silent --show-error --location \
      https://awscli.amazonaws.com/awscli-exe-linux-x86_64-2.32.0.zip -o "$stage/aws.zip"
    echo "2e57ed5587de3789d39841c0f309134ccc13a215af597c7739f7102deca30dad  $stage/aws.zip" | sha256sum --check --status
    unzip -q "$stage/aws.zip" -d "$stage"
    "$stage/aws/install" --install-dir "$root/install" --bin-dir "$root/bin" --update > /dev/null
  fi
  flock -u 9
fi
s3() {
  if ! "$aws" --endpoint-url "${CI_ARTIFACTS_S3_ENDPOINT:-http://dspot-ci-artifacts:3900}" \
    --region "${CI_ARTIFACTS_S3_REGION:-dspot}" --no-cli-pager --cli-connect-timeout 10 --cli-read-timeout 60 "$@" 2> "$stage/error"; then
    echo 'Garage operation failed; no GitHub storage fallback' >&2
    return 1
  fi
}
bucket="${CI_ARTIFACTS_S3_BUCKET:-ci-artifacts}"
head="${EXPECTED_HEAD:-$(git rev-parse HEAD)}"
[[ "$head" =~ ^[0-9a-f]{40}$ && "${GITHUB_REPOSITORY:?}" == DSpotDevelopers/pants ]]
run="${CI_ARTIFACTS_RUN:-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}}"
[[ "$run" =~ ^[0-9]+-[0-9]+$ ]]
# The bucket's default seven-day retention matches the replaced native/release artifacts.
prefix="pants"
operation="${1:?put|get|save-cache|restore-cache}"
kind="${2:?native|release|release-aarch64|build|build-aarch64|nightly}"
case "$operation:$kind" in
  # The release-aarch64 job takes the build job's release (its x86_64 wheel and PEX) and keeps its own.
  put:native | get:native | put:release | get:release | put:release-aarch64)
    key="$prefix/$head/$run/$kind.tar.gz"
    ;;
  save-cache:build | restore-cache:build | save-cache:nightly | restore-cache:nightly | save-cache:build-aarch64 | restore-cache:build-aarch64)
    # Cargo checks source freshness. Separate release's glibc linker from nightly's native linker; the aarch64 cross
    # build keys on its own script as well.
    inputs=(src/rust/Cargo.lock src/rust/rust-toolchain build-support/bin/dspot_release_build.sh)
    if [[ "$kind" == build-aarch64 ]]; then inputs+=(build-support/bin/dspot_release_aarch64.sh); fi
    fingerprint="$(cat "${inputs[@]}" | sha256sum | cut -d' ' -f1)"
    prefix="$prefix/cache/$(uname -sm | tr ' ' '-')/$kind/$fingerprint/"
    key="${prefix}${head}-${run}.tar.gz"
    ;;
  *)
    echo 'Unknown Garage operation or archive kind' >&2
    exit 1
    ;;
esac
if [[ "$operation" == restore-cache ]]; then
  # JSON applies the query to all pages together; text would return one key per page.
  key="$(s3 s3api list-objects-v2 --bucket "$bucket" --prefix "$prefix" \
    --query "sort_by((Contents || \`[]\`)[?ends_with(Key, '.tar.gz')], &LastModified)[-1].Key" --output json | jq -r '. // empty')"
  if [[ -z "$key" ]]; then
    echo 'Garage Rust cache miss'
    exit 0
  fi
fi
if [[ "$operation" == put || "$operation" == save-cache ]]; then
  case "$kind" in
    native)
      tar -czf "$stage/data.tar.gz" -C src/python/pants bin/native_client bin/sandboxer bin/pants_lock \
        engine/internals/native_engine.so engine/internals/native_engine.so.metadata
      ;;
    release) tar -czf "$stage/data.tar.gz" dist/deploy/wheels dist/src.python.pants/pants-pex* ;;
    release-aarch64) tar -czf "$stage/data.tar.gz" dist/aarch64 ;;
    build | build-aarch64 | nightly)
      mkdir -p src/rust/target "$HOME/.cargo/registry" "$HOME/.cargo/git"
      tar -czf "$stage/data.tar.gz" src/rust/target -C "$HOME" .cargo/registry .cargo/git
      ;;
  esac
  sha256sum "$stage/data.tar.gz" | cut -d' ' -f1 > "$stage/digest"
  # Publish the data last: listing sees only complete generations with their digest already present.
  s3 s3 cp "$stage/digest" "s3://$bucket/$key.sha256" --only-show-errors
  s3 s3 cp "$stage/data.tar.gz" "s3://$bucket/$key" --only-show-errors
  if [[ "$kind" == native && -n "${GITHUB_OUTPUT:-}" ]]; then echo "run=$run" >> "$GITHUB_OUTPUT"; fi
  echo "Garage stored $kind for $head (run $run)"
else
  s3 s3 cp "s3://$bucket/$key.sha256" "$stage/digest" --only-show-errors
  s3 s3 cp "s3://$bucket/$key" "$stage/data.tar.gz" --only-show-errors
  digest="$(cat "$stage/digest")"
  [[ "$digest" =~ ^[0-9a-f]{64}$ ]]
  echo "$digest  $stage/data.tar.gz" | sha256sum --check --status
  if [[ "$kind" == native ]]; then
    tar -xzf "$stage/data.tar.gz" --no-same-owner -C src/python/pants
  elif [[ "$kind" == release ]]; then
    tar -xzf "$stage/data.tar.gz" --no-same-owner
  else
    tar -xzf "$stage/data.tar.gz" --no-same-owner --exclude=.cargo
    tar -xzf "$stage/data.tar.gz" --no-same-owner -C "$HOME" .cargo
  fi
  echo "Garage restored $kind for $head (run $run)"
fi
