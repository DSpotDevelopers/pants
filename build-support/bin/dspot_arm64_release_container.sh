#!/usr/bin/env bash
# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

# Inside dspot_arm64_release.sh's arm64 container: the build job's own steps (the pinned Python, the source's Rust
# toolchain, protoc, the release script, Garage) for linux_aarch64, then the container's peak memory and the time.

set -euo pipefail

readonly PROTOC_VERSION="23.4"
readonly PROTOC_SHA256="1c7750b6e038305b5a7fc3d0cda1ebefdf106a4f30a787bf826ed2fc47c3967d"

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates curl git jq unzip xz-utils build-essential > /dev/null

cd /src
# The streamed source as its own commit, which the release script checks against EXPECTED_HEAD.
git init -q && git -c user.name=release -c user.email=release@invalid add -A \
  && git -c user.name=release -c user.email=release@invalid commit -q -m source
work="/tmp/dspot-arm64"
mkdir -p "${work}/tools" "${work}/temp"
export RUNNER_TOOL_CACHE="${work}/tools" RUNNER_TEMP="${work}/temp" GITHUB_ENV="${work}/env" GITHUB_PATH="${work}/path"

build-support/bin/dspot_ci_python.sh
export "$(cat "${GITHUB_ENV}")" PATH="$(cat "${GITHUB_PATH}"):${PATH}"
curl --fail --silent --show-error --proto '=https' --tlsv1.2 https://sh.rustup.rs | sh -s -- -y -q --profile minimal --default-toolchain none
"${HOME}/.cargo/bin/rustup" default "$(sed -n 's/^channel = "\([^"]*\)"$/\1/p' src/rust/rust-toolchain)"
export PATH="${HOME}/.cargo/bin:${PATH}"
curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 \
  "https://github.com/protocolbuffers/protobuf/releases/download/v${PROTOC_VERSION}/protoc-${PROTOC_VERSION}-linux-aarch_64.zip" \
  --output "${work}/protoc.zip"
echo "${PROTOC_SHA256}  ${work}/protoc.zip" | sha256sum --check --strict -
unzip -q "${work}/protoc.zip" -d "${work}/protoc" && export PATH="${work}/protoc/bin:${PATH}"

EXPECTED_HEAD="$(git rev-parse HEAD)" build-support/bin/dspot_ci_store.sh restore-cache build
EXPECTED_HEAD="$(git rev-parse HEAD)" build-support/bin/dspot_release_build.sh
build-support/bin/dspot_ci_store.sh put release
build-support/bin/dspot_ci_store.sh save-cache build || true
if test -r /sys/fs/cgroup/memory.peak; then
  echo "Build peak memory (bytes): $(cat /sys/fs/cgroup/memory.peak)"
fi
