# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""How DSpot's Pants build makes the release it publishes.

The build job runs one script from the checked-out source, so a pull request changes how the release is built and
proves it in its own run (`pull_request_target` takes the workflow from the default branch, never the build). The script
links every native file against glibc 2.28, the floor `DSPOT-PATCHES.md` names, and refuses the release when any
native file of its wheel or PEX needs a newer glibc.
"""

from __future__ import annotations

import os
import platform
import subprocess
import tarfile
from pathlib import Path

import yaml

WORKFLOW = Path(".github/workflows/dspot-pants.yaml")
SCRIPT = Path("build-support/bin/dspot_release_build.sh")


def test_the_wheel_receives_the_existing_floor_compiler() -> None:
    script = SCRIPT.read_text()
    assert 'export CC="${wrappers}/cc"' in script
    assert 'export LDSHARED="${wrappers}/cc -shared"' in script
    assert "export PANTS_SUBPROCESS_ENVIRONMENT_ENV_VARS=\"+['CC','LDSHARED']\"" in script


def _build_steps() -> list[dict]:
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["build"]["steps"]


def test_the_build_job_builds_the_release_with_the_sources_script() -> None:
    (step,) = [
        s for s in _build_steps() if s.get("name") == "Build the release from the checked source"
    ]
    assert step["run"].strip() == str(SCRIPT), step["run"]
    assert step["env"]["EXPECTED_HEAD"] == "${{ needs.source.outputs.head }}"


def test_the_script_links_natives_against_the_floor_and_checks_the_wheel_and_pex() -> None:
    script = SCRIPT.read_text()
    assert 'readonly GLIBC="2.28"' in script
    assert "-target ${ARCH}-linux-gnu.${GLIBC}" in script
    assert 'export "CARGO_TARGET_${TARGET_VAR^^}_LINKER=${wrappers}/cc"' in script
    check = script[script.index("dspot_glibc_floor.py") :]
    assert '--glibc "${GLIBC}"' in check
    assert "pantsbuild_pants-" in check and "dist/src.python.pants/pants-pex.pex" in check


def test_the_wrappers_stay_outside_the_checkout_and_no_cached_engine_is_reused() -> None:
    """The engine hash covers build-support/bin/rust's files, so wrappers written there change the build's hash but not
    the tests job's checkout: the tests job then rebuilds the engine it was handed, without a Rust toolchain. The
    wrappers live in the runner's temp folder instead, and a release clears the bootstrap's native-code cache, so it
    never reuses an engine of the same source linked against the runner's glibc."""
    script = SCRIPT.read_text()
    assert 'wrappers="${RUNNER_TEMP:?' in script
    assert "build-support/bin/rust/glibc" not in script
    assert 'rm -rf "${HOME}/.cache/pants/native_code"' in script


def test_native_archive_keeps_its_exact_run_and_executable_modes(tmp_path: Path) -> None:
    store = tmp_path / "store"
    store.mkdir()
    aws = tmp_path / "aws"
    aws.write_text(
        "#!/bin/bash\nset -eu\n"
        'while [[ "$1" != s3 && "$1" != s3api ]]; do shift; done\n'
        'if [[ "$1" == s3api ]]; then\n'
        '  shift 2; bucket=""; prefix=""; output=""\n'
        '  while (( $# )); do case "$1" in --bucket) bucket="$2";; --prefix) prefix="$2";; --output) output="$2";; esac; shift 2; done\n'
        # Text output applies JMESPath once per page; it must not be used for a global newest key.
        '  [[ "$output" == json ]] || exit 1\n'
        '  find "$STORE/$bucket/$prefix" -name "*.tar.gz" 2>/dev/null | sort | tail -1 | sed "s|$STORE/$bucket/||" | jq -Rsc \'split("\\n")[0] | select(length > 0)\'\n'
        "  exit 0\nfi\nshift 2\n"
        'src="$1"; dst="$2"\n'
        'if [[ "$src" == s3://* ]]; then src="$STORE/${src#s3://}"; fi\n'
        'if [[ "$dst" == s3://* ]]; then dst="$STORE/${dst#s3://}"; fi\n'
        'mkdir -p "$(dirname "$dst")"\n'
        'cp "$src" "$dst"\n'
    )
    aws.chmod(0o755)
    env = dict(
        os.environ,
        HOME=str(tmp_path),
        RUNNER_TEMP=str(tmp_path),
        STORE=str(store),
        CI_ARTIFACTS_AWS=str(aws),
        CI_ARTIFACTS_S3_ACCESS_KEY_ID="fixture",
        CI_ARTIFACTS_S3_SECRET_ACCESS_KEY="fixture",
        GITHUB_REPOSITORY="DSpotDevelopers/pants",
        EXPECTED_HEAD="a" * 40,
        GITHUB_RUN_ID="123",
        GITHUB_RUN_ATTEMPT="2",
    )
    script = SCRIPT.with_name("dspot_ci_store.sh").resolve()
    native = tmp_path / "src/python/pants"
    paths = [
        "bin/native_client",
        "bin/sandboxer",
        "bin/pants_lock",
        "engine/internals/native_engine.so",
        "engine/internals/native_engine.so.metadata",
    ]
    for path in paths:
        file = native / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(path)
        file.chmod(0o755 if path.startswith("bin/") else 0o644)

    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(script), *args], cwd=tmp_path, env=env, capture_output=True, text=True
        )

    result = run("put", "native")
    assert result.returncode == 0, result.stderr
    for path in paths:
        (native / path).unlink()
    result = run("get", "native")
    assert result.returncode == 0, result.stderr
    for path in paths:
        assert (native / path).read_text() == path
    assert (native / "bin/native_client").stat().st_mode & 0o111 == 0o111
    assert (store / "ci-artifacts/pants" / ("a" * 40) / f"123-2/native-{platform.machine()}.tar.gz").is_file()
    # A test-only rerun reads its successful producer's attempt; another head never matches.
    env.update(GITHUB_RUN_ATTEMPT="3", CI_ARTIFACTS_RUN="123-2")
    assert run("get", "native").returncode == 0
    env["EXPECTED_HEAD"] = "b" * 40
    assert run("get", "native").returncode != 0
    env["EXPECTED_HEAD"] = "a" * 40
    # A shortened/corrupt object must fail before extracting anything.
    next(store.rglob("*.tar.gz")).write_bytes(b"corrupt")
    (native / "bin/native_client").unlink()
    assert run("get", "native").returncode != 0
    assert not (native / "bin/native_client").exists()
    # Save only Cargo's reusable inputs, never credentials or installed executables.
    rust = tmp_path / "src/rust"
    (rust / "target").mkdir(parents=True)
    for path in (
        rust / "Cargo.lock",
        rust / "rust-toolchain",
        rust / "target/object",
        tmp_path / "build-support/bin/dspot_release_build.sh",
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("build input")
    cargo = tmp_path / ".cargo"
    cargo.mkdir()
    (cargo / "credentials.toml").write_text("private")
    assert run("restore-cache", "build").returncode == 0
    assert run("save-cache", "build").returncode == 0
    archive_path = next((store / "ci-artifacts/pants/cache").rglob("*.tar.gz"))
    with tarfile.open(archive_path) as archive:
        assert ".cargo/credentials.toml" not in archive.getnames()
    (rust / "target/object").unlink()
    assert run("restore-cache", "nightly").returncode == 0
    assert not (rust / "target/object").exists(), "linker modes must not share a cache"
    result = run("restore-cache", "build")
    assert result.returncode == 0, result.stderr
    assert (rust / "target/object").read_text() == "build input"
    # Release payloads retain the same paths and bytes.
    for path in ("dist/deploy/wheels/pants.whl", "dist/src.python.pants/pants-pex.pex"):
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(path)
    assert run("put", "release").returncode == 0
    release = next(store.rglob(f"release-{platform.machine()}.tar.gz"))
    with tarfile.open(release) as archive:
        for path in ("dist/deploy/wheels/pants.whl", "dist/src.python.pants/pants-pex.pex"):
            assert archive.extractfile(path).read().decode() == path
    env.pop("CI_ARTIFACTS_S3_SECRET_ACCESS_KEY")
    assert run("put", "release").returncode != 0


def test_native_handoff_and_rust_caches_use_garage() -> None:
    steps = _build_steps()
    upload = [s for s in steps if s.get("run", "").endswith("dspot_ci_store.sh put native")]
    assert len(upload) == 1, "the engine handoff must be stored in Garage"
    assert upload[0]["env"]["EXPECTED_HEAD"] == "${{ needs.source.outputs.head }}"
    tests = yaml.safe_load(WORKFLOW.read_text())["jobs"]["tests"]["steps"]
    assert any(s.get("run", "").endswith("dspot_ci_store.sh get native") for s in tests)
    for path in (WORKFLOW, WORKFLOW.with_name("dspot-pants-nightly.yaml")):
        text = path.read_text()
        assert "actions/upload-artifact@" not in text
        assert "actions/download-artifact@" not in text
        assert "Swatinem/rust-cache@" not in text
        assert "dspot_ci_store.sh restore-cache" in text
        assert "dspot_ci_store.sh save-cache" in text
        for job in yaml.safe_load(text)["jobs"].values():
            if not any("dspot_ci_store.sh" in step.get("run", "") for step in job["steps"]):
                continue
            for name in (
                "CI_ARTIFACTS_S3_ACCESS_KEY_ID",
                "CI_ARTIFACTS_S3_SECRET_ACCESS_KEY",
                "CI_ARTIFACTS_S3_ENDPOINT",
                "CI_ARTIFACTS_S3_BUCKET",
                "CI_ARTIFACTS_S3_REGION",
            ):
                assert job.get("env", {}).get(name) == "${{ secrets." + name + " }}", name


def test_the_release_is_built_for_each_machine_from_its_own_pins() -> None:
    """x86_64 and aarch64 each take their own zig, standalone Python and AWS CLI by checksum; any other machine is
    refused rather than handed another's."""
    for path, pins in ((SCRIPT, ("02aa270f183da276", "958ed7d1e00d0ea7")),
                       (Path("build-support/bin/dspot_ci_python.sh"), ("493c477b4a88bb1e", "7dbb43b742c04083")),
                       (Path("build-support/bin/dspot_ci_store.sh"), ("2e57ed5587de3789", "3070c0f6cc12e63c"))):
        text = path.read_text()
        assert "x86_64)" in text and "aarch64)" in text and "*)" in text, path
        assert all(pin in text for pin in pins), path


def test_a_dispatched_release_builds_linux_aarch64_in_an_arm64_container_on_an_x86_runner() -> None:
    """The fleet has no arm64 runner: a dispatched release builds linux_aarch64 on the tests job's x86_64 runner class,
    in an arm64 container under QEMU, from the same release script and pinned Python, and keeps it in Garage."""
    job = yaml.safe_load(WORKFLOW.read_text())["jobs"]["release-aarch64"]
    assert job["runs-on"] == yaml.safe_load(WORKFLOW.read_text())["jobs"]["tests"]["runs-on"]
    assert job["if"] == "github.event_name == 'workflow_dispatch'"
    assert job["needs"] == ["source"]
    (build,) = [step for step in job["steps"] if step.get("run", "").strip() == "build-support/bin/dspot_arm64_release.sh"]
    assert build["env"]["EXPECTED_HEAD"] == "${{ needs.source.outputs.head }}"
    host = Path("build-support/bin/dspot_arm64_release.sh").read_text()
    assert "--platform linux/arm64" in host and "--install arm64" in host
    assert all("@sha256:" in line for line in host.splitlines() if line.startswith(("readonly IMAGE=", "readonly BINFMT=")))
    assert "--volume" not in host and " -v " not in host, "a socket runner's paths are not the Docker host's"
    inside = Path("build-support/bin/dspot_arm64_release_container.sh").read_text().splitlines()
    order = [next(i for i, line in enumerate(inside) if needle in line) for needle in
             ("build-support/bin/dspot_ci_python.sh", str(SCRIPT), "dspot_ci_store.sh put release", "memory.peak")]
    assert order == sorted(order)


def test_the_aarch64_release_reports_its_peak_memory_and_time() -> None:
    """A CI job added to the fleet states what it uses (RULE-091): the arm64 container's cgroup peak memory beside the
    release script's elapsed, user and system time, so its runner size is chosen from a measurement."""
    inside = Path("build-support/bin/dspot_arm64_release_container.sh").read_text()
    assert "Build peak memory (bytes): $(cat /sys/fs/cgroup/memory.peak)" in inside
    assert "TIMEFORMAT='release elapsed=%R user=%U system=%S seconds'" in SCRIPT.read_text()
