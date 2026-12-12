#!/usr/bin/env bash
# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

# Builds DSpot's linux_aarch64 release on an x86_64 runner: the source streams into an arm64 container this runner's
# Docker runs under QEMU, where dspot_arm64_release_container.sh builds the release with dspot_release_build.sh and
# keeps it in Garage, exactly as a native arm64 runner would. No arm64 runner is needed (none exists in the fleet).
#
# Run by .github/workflows/dspot-pants.yaml's release-aarch64 job from the checked-out source, with EXPECTED_HEAD and
# the job's Garage environment.

set -euo pipefail

# Ubuntu 24.04's multi-platform index, and QEMU's binfmt installer, pinned by digest.
readonly IMAGE="ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391"
readonly BINFMT="tonistiigi/binfmt:qemu-v9.2.2-52@sha256:1b804311fe87047a4c96d38b4b3ef6f62fca8cd125265917a9e3dc3c996c39e6"

repo="$(git rev-parse --show-toplevel)"
cd "${repo}"
test "$(git rev-parse HEAD)" = "${EXPECTED_HEAD:?the source commit this run builds}"

arm64() { docker run --rm --platform linux/arm64 "$@"; }
# This Docker runs arm64 images once QEMU's binfmt handler is registered on its host (once per boot, privileged).
if [[ "$(arm64 "${IMAGE}" uname -m 2> /dev/null || true)" != aarch64 ]]; then
  docker run --rm --privileged "${BINFMT}" --install arm64
  test "$(arm64 "${IMAGE}" uname -m)" = aarch64
fi

# A socket runner's paths are not the Docker host's, so the source travels on stdin, never by a bind mount.
git ls-files -z --cached | tar --create --null --files-from=- \
  | arm64 --interactive --env EXPECTED_HEAD --env GITHUB_REPOSITORY --env GITHUB_RUN_ID --env GITHUB_RUN_ATTEMPT \
      --env CI_ARTIFACTS_S3_ACCESS_KEY_ID --env CI_ARTIFACTS_S3_SECRET_ACCESS_KEY --env CI_ARTIFACTS_S3_ENDPOINT \
      --env CI_ARTIFACTS_S3_BUCKET --env CI_ARTIFACTS_S3_REGION \
      "${IMAGE}" bash -c 'mkdir -p /src && tar --extract --directory /src && exec /src/build-support/bin/dspot_arm64_release_container.sh'
