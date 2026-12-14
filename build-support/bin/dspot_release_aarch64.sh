#!/usr/bin/env bash
# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

# Builds the release's linux_aarch64 wheel and PEX on an x86_64 runner, with no emulation: the release's own zig and
# cargo-zigbuild cross-compile its four natives for aarch64-linux-gnu at the same glibc 2.28 floor, and the x86_64
# release's wheel (handed over by the build job) supplies everything else, the same Python for both machines.
#
# The x86_64 release is not rebuilt or changed here: its pins (glibc floor, zig, cargo-zigbuild) are read from
# dspot_release_build.sh, its wheel and PEX are only read. The aarch64 PEX is resolved by the pinned pex from the
# release's own lock (hashes checked) and must hold exactly the x86_64 PEX's project versions.
#
# Run by .github/workflows/dspot-pants.yaml's release-aarch64 job from the checked-out source, after the source's Rust
# toolchain and protoc are installed and the build job's release is restored, with PY naming the release's Python and
# EXPECTED_HEAD the source's commit.

set -euo pipefail

readonly TARGET="aarch64-unknown-linux-gnu"
readonly PEX_VERSION="v2.104.1"
readonly PEX_SHA256="09b82471a777606cc1b74af13c3a4c8d09982dfb2d448d5dd0ce5d408ea1035b"

repo="$(git rev-parse --show-toplevel)"
cd "${repo}"
test "$(git rev-parse HEAD)" = "${EXPECTED_HEAD:?the source commit this run builds}"

# The x86_64 release's own pins, so both machines' releases link against the same floor with the same tools.
pin() {
  local value
  value="$(sed -n "s/^readonly $1=\"\(.*\)\"$/\1/p" build-support/bin/dspot_release_build.sh)"
  test -n "${value}" || {
    echo "dspot_release_build.sh pins no $1" >&2
    exit 1
  }
  printf '%s\n' "${value}"
}
GLIBC="$(pin GLIBC)"
ZIG_VERSION="$(pin ZIG_VERSION)"
ZIG_SHA256="$(pin ZIG_SHA256)"
CARGO_ZIGBUILD_VERSION="$(pin CARGO_ZIGBUILD_VERSION)"
readonly GLIBC ZIG_VERSION ZIG_SHA256 CARGO_ZIGBUILD_VERSION

# zig and cargo-zigbuild, as the x86_64 release installs them, in the runner's tool cache.
zig_home="${RUNNER_TOOL_CACHE:-${HOME}/.cache}/dspot-zig/${ZIG_VERSION}"
if [[ ! -x "${zig_home}/zig" ]]; then
  archive="$(mktemp)"
  curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 \
    "https://ziglang.org/download/${ZIG_VERSION}/zig-x86_64-linux-${ZIG_VERSION}.tar.xz" --output "${archive}"
  echo "${ZIG_SHA256}  ${archive}" | sha256sum --check --strict -
  unpacked="$(mktemp -d)"
  tar --extract --xz --file "${archive}" --directory "${unpacked}" --strip-components=1
  mkdir -p "$(dirname "${zig_home}")"
  rm -rf "${zig_home}"
  mv "${unpacked}" "${zig_home}"
  rm -f "${archive}"
fi
export PATH="${zig_home}:${PATH}"
if [[ "$(cargo-zigbuild --version 2> /dev/null || true)" != "cargo-zigbuild ${CARGO_ZIGBUILD_VERSION}" ]]; then
  cargo install --locked --quiet cargo-zigbuild --version "${CARGO_ZIGBUILD_VERSION}"
fi
zigbuild="$(command -v cargo-zigbuild)"

# The aarch64 compiler and linker wrappers, outside the checkout (the engine hash covers build-support/bin/rust).
wrappers="${RUNNER_TEMP:?the runner temp folder}/dspot-glibc-${GLIBC}-aarch64"
mkdir -p "${wrappers}"
for tool in cc c++; do
  cat > "${wrappers}/${tool}" << EOF
#!/bin/sh
exec "${zigbuild}" zig ${tool} -- -g -fno-sanitize=all -target aarch64-linux-gnu.${GLIBC} "\$@"
EOF
  chmod +x "${wrappers}/${tool}"
done
export CC_aarch64_unknown_linux_gnu="${wrappers}/cc"
export CXX_aarch64_unknown_linux_gnu="${wrappers}/c++"
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER="${wrappers}/cc"
# aws-lc's jitter entropy source must be compiled without optimisation, which zig's driver does not keep.
export AWS_LC_SYS_NO_JITTER_ENTROPY=1
# The engine is a CPython 3.14 extension module (no libpython link), so pyo3 needs only the target's version.
export PYO3_CROSS_PYTHON_VERSION="3.14"
export PYO3_CROSS_PYTHON_IMPLEMENTATION="CPython"

# The target for the source's own toolchain (src/rust/rust-toolchain), which ./cargo runs.
(cd src/rust && rustup target add "${TARGET}")

TIMEFORMAT='release-aarch64 elapsed=%R user=%U system=%S seconds'
natives="${RUNNER_TEMP}/dspot-natives-aarch64"
rm -rf "${natives}" dist/aarch64
mkdir -p "${natives}" dist/aarch64
time {
  # The natives the bootstrap builds for the running machine (build-support/bin/rust/bootstrap_code.sh), for aarch64.
  ./cargo build --locked --release --features=extension-module --target "${TARGET}" \
    -p engine -p client -p sandboxer -p pants_lock
  built="src/rust/target/${TARGET}/release"
  cp "${built}/libengine.so" "${natives}/native_engine.so"
  cp "${built}/pants" "${natives}/native_client"
  cp "${built}/sandboxer" "${built}/pants_lock" "${natives}/"

  x86_64_wheel="$(echo dist/deploy/wheels/pantsbuild.pants/*/pantsbuild_pants-*-manylinux2014_x86_64.whl)"
  test -f "${x86_64_wheel}"
  wheel="$("${PY:-python3}" build-support/bin/dspot_aarch64_wheel.py "${x86_64_wheel}" "${natives}" dist/aarch64)"

  # The pinned pex (Pants' own, src/python/pants/backend/python/util_rules/pex_cli.py) in the runner's tool cache.
  pex="${RUNNER_TOOL_CACHE:-${HOME}/.cache}/dspot-pex/${PEX_VERSION}/pex"
  if [[ ! -f "${pex}" ]]; then
    mkdir -p "$(dirname "${pex}")"
    curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 \
      "https://github.com/pex-tool/pex/releases/download/${PEX_VERSION}/pex" --output "${pex}.download"
    echo "${PEX_SHA256}  ${pex}.download" | sha256sum --check --strict -
    mv "${pex}.download" "${pex}"
  fi
  # src/python/pants:pants-pex's PEX settings (its scie aside), for aarch64, from the release's lock.
  version="$(basename "$(dirname "${x86_64_wheel}")")"
  "${PY:-python3}" "${pex}" --lock 3rdparty/python/user_reqs.lock --project "${wheel}" \
    --platform "manylinux_2_28_aarch64-cp-3.14-cp314" -c pants --venv --python-shebang '/usr/bin/env python' \
    --no-strip-pex-env -o "dist/aarch64/pants.${version}-cp314-linux_aarch64.pex"
}

# Both machines' PEXes hold the same project versions, and every native file is aarch64 at the glibc floor.
"${PY:-python3}" - "dist/src.python.pants/pants-pex.pex" "dist/aarch64/pants.${version}-cp314-linux_aarch64.pex" << 'EOF'
import json, sys, zipfile
def projects(path):
    names = json.loads(zipfile.ZipFile(path).read("PEX-INFO"))["distributions"]
    return {"-".join(name.split("-")[:2]) for name in names}
x86_64, aarch64 = projects(sys.argv[1]), projects(sys.argv[2])
if x86_64 != aarch64:
    raise SystemExit(f"the PEXes differ: x86_64 only {sorted(x86_64 - aarch64)}, aarch64 only {sorted(aarch64 - x86_64)}")
print(f"both PEXes hold the same {len(aarch64)} project versions")
EOF
"${PY:-python3}" build-support/bin/dspot_glibc_floor.py --glibc "${GLIBC}" \
  "${wheel}" "dist/aarch64/pants.${version}-cp314-linux_aarch64.pex"
