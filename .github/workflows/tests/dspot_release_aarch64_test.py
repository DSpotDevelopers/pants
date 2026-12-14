# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""The release's linux_aarch64 build, cross-compiled on the fleet's x86_64 runners.

Arm64 Mac lines cannot run the linux_x86_64 release natively. The fleet has no arm64 runner, and its Docker guard refuses
the privileged container a QEMU build needs, so the aarch64 release is cross-compiled: the x86_64 release's zig and
cargo-zigbuild build its four natives for aarch64-linux-gnu at the same glibc floor, and the x86_64 wheel supplies the
rest. The x86_64 release itself is only read.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import os
import subprocess
import tarfile
import zipfile
from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(".github/workflows/dspot-pants.yaml")
SCRIPT = Path("build-support/bin/dspot_release_aarch64.sh")
REPACK = Path("build-support/bin/dspot_aarch64_wheel.py")
STORE = Path("build-support/bin/dspot_ci_store.sh")
NATIVES = {
    "pants/engine/internals/native_engine.so": "native_engine.so",
    "pants/bin/native_client": "native_client",
    "pants/bin/sandboxer": "sandboxer",
    "pants/bin/pants_lock": "pants_lock",
}


def _job() -> dict:
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["release-aarch64"]


def test_the_aarch64_release_is_cross_built_on_an_x86_64_runner_without_emulation() -> None:
    job = _job()
    assert job["needs"] == ["source", "build"]
    assert (
        "x64" in job["runs-on"]
        and "ARM64" not in job["runs-on"]
        and "dspot-arm64" not in job["runs-on"]
    )
    text = yaml.safe_dump(job).lower()
    for refused in ("privileged", "binfmt", "qemu", "docker run", "buildx"):
        assert refused not in text, refused
    (build,) = [s for s in job["steps"] if s.get("run", "").strip() == str(SCRIPT)]
    assert build["env"]["EXPECTED_HEAD"] == "${{ needs.source.outputs.head }}"


def test_the_job_takes_the_build_jobs_release_and_retains_its_own() -> None:
    steps = _job()["steps"]
    (restore,) = [s for s in steps if "dspot_ci_store.sh get release" in s.get("run", "")]
    assert restore["env"]["CI_ARTIFACTS_RUN"] == "${{ needs.build.outputs.native-run }}"
    assert any("dspot_ci_store.sh put release-aarch64" in s.get("run", "") for s in steps)


def test_the_job_reports_its_peak_memory_and_cpu_even_when_it_fails() -> None:
    (report,) = [s for s in _job()["steps"] if s.get("name") == "Report peak memory and CPU"]
    assert report["if"] == "always()"
    assert "memory.peak" in report["run"] and "cpu.stat" in report["run"]


def test_the_status_needs_the_aarch64_release_too() -> None:
    result = yaml.safe_load(WORKFLOW.read_text())["jobs"]["result"]
    assert "release-aarch64" in result["needs"]
    assert "needs.release-aarch64.result" in yaml.safe_dump(result)


def test_the_script_cross_targets_aarch64_at_the_x86_64_releases_own_pins() -> None:
    script = SCRIPT.read_text()
    assert 'readonly TARGET="aarch64-unknown-linux-gnu"' in script
    assert "-target aarch64-linux-gnu.${GLIBC}" in script
    for pin in ("GLIBC", "ZIG_VERSION", "ZIG_SHA256", "CARGO_ZIGBUILD_VERSION"):
        assert f'{pin}="$(pin {pin})"' in script, pin
    assert "build-support/bin/dspot_release_build.sh" in script
    assert 'CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER="${wrappers}/cc"' in script
    assert "--lock 3rdparty/python/user_reqs.lock" in script
    assert "dspot_glibc_floor.py" in script
    assert "docker" not in script and "qemu" not in script.lower()


def _elf(machine: int) -> bytes:
    return b"\x7fELF\x02\x01" + bytes(12) + machine.to_bytes(2, "little") + b"payload"


def _record(files: dict[str, bytes]) -> bytes:
    rows = []
    for name, data in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        rows.append(f"{name},sha256={digest},{len(data)}")
    return ("\n".join([*rows, "pantsbuild.pants-1.dist-info/RECORD,,"]) + "\n").encode()


def _x86_64_wheel(folder: Path, *, natives: dict[str, str] = NATIVES) -> Path:
    files = {member: _elf(62) for member in natives}
    files["pants/__init__.py"] = b"# the same Python for both machines\n"
    files["pantsbuild.pants-1.dist-info/WHEEL"] = (
        b"Wheel-Version: 1.0\nTag: cp314-cp314-linux_x86_64\n"
    )
    wheel = folder / "pantsbuild_pants-1-cp314-cp314-manylinux2014_x86_64.whl"
    with zipfile.ZipFile(wheel, "w") as out:
        for name, data in files.items():
            info = zipfile.ZipInfo(name)
            info.external_attr = (0o755 if name.startswith("pants/bin/") else 0o644) << 16
            out.writestr(info, data)
        out.writestr("pantsbuild.pants-1.dist-info/RECORD", _record(files))
    return wheel


def _repack_module():
    spec = importlib.util.spec_from_file_location("dspot_aarch64_wheel", REPACK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _natives(folder: Path, machine: int = 183) -> Path:
    natives = folder / "natives"
    natives.mkdir()
    for name in NATIVES.values():
        (natives / name).write_bytes(_elf(machine))
    return natives


def test_the_aarch64_wheel_keeps_the_python_and_replaces_the_natives(tmp_path: Path) -> None:
    wheel = _x86_64_wheel(tmp_path)
    out = _repack_module().repack(wheel, _natives(tmp_path), tmp_path / "out")
    assert out.name == "pantsbuild_pants-1-cp314-cp314-manylinux2014_aarch64.whl"
    with zipfile.ZipFile(out) as archive:
        assert archive.read("pants/__init__.py") == b"# the same Python for both machines\n"
        assert b"Tag: cp314-cp314-linux_aarch64" in archive.read(
            "pantsbuild.pants-1.dist-info/WHEEL"
        )
        for member in NATIVES:
            assert int.from_bytes(archive.read(member)[18:20], "little") == 183, member
        assert archive.getinfo("pants/bin/native_client").external_attr >> 16 == 0o755
        for row in archive.read("pantsbuild.pants-1.dist-info/RECORD").decode().splitlines():
            name, digest, size = row.rsplit(",", 2)
            if digest:
                data = archive.read(name)
                expected = (
                    base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
                )
                assert digest == f"sha256={expected}" and int(size) == len(data), name


def test_must_fire_a_native_that_is_not_aarch64_or_a_missing_native_is_refused(
    tmp_path: Path,
) -> None:
    repack = _repack_module().repack
    with pytest.raises(SystemExit, match="not an aarch64 ELF file"):
        repack(_x86_64_wheel(tmp_path), _natives(tmp_path, machine=62), tmp_path / "out")
    partial = tmp_path / "partial"
    partial.mkdir()
    lacking = {k: v for k, v in NATIVES.items() if not k.endswith("pants_lock")}
    aarch64 = tmp_path / "aarch64"
    aarch64.mkdir()
    with pytest.raises(SystemExit, match="lacks natives"):
        repack(_x86_64_wheel(partial, natives=lacking), _natives(aarch64), tmp_path / "out2")


def test_the_store_hands_the_release_over_and_keeps_the_aarch64_release(tmp_path: Path) -> None:
    store = tmp_path / "store"
    aws = tmp_path / "aws"
    aws.write_text(
        "#!/bin/bash\nset -eu\n"
        'while [[ "$1" != s3 ]]; do shift; done\nshift 2\n'
        'src="$1"; dst="$2"\n'
        'if [[ "$src" == s3://* ]]; then src="$STORE/${src#s3://}"; fi\n'
        'if [[ "$dst" == s3://* ]]; then dst="$STORE/${dst#s3://}"; fi\n'
        'mkdir -p "$(dirname "$dst")"\ncp "$src" "$dst"\n'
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
        EXPECTED_HEAD="b" * 40,
        GITHUB_RUN_ID="7",
        GITHUB_RUN_ATTEMPT="1",
    )
    work = tmp_path / "work"
    wheels = work / "dist/deploy/wheels/pantsbuild.pants/1"
    wheels.mkdir(parents=True)
    (wheels / "pantsbuild_pants-1-cp314-cp314-manylinux2014_x86_64.whl").write_bytes(b"wheel")
    (work / "dist/src.python.pants").mkdir(parents=True)
    (work / "dist/src.python.pants/pants-pex.pex").write_bytes(b"pex")
    script = STORE.resolve()

    def run(*args: str, cwd: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(script), *args], cwd=cwd, env=env, capture_output=True, text=True
        )

    assert (put := run("put", "release", cwd=work)).returncode == 0, put.stderr
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    assert (got := run("get", "release", cwd=fresh)).returncode == 0, got.stderr
    assert (
        fresh
        / "dist/deploy/wheels/pantsbuild.pants/1/pantsbuild_pants-1-cp314-cp314-manylinux2014_x86_64.whl"
    ).read_bytes() == b"wheel"
    assert (fresh / "dist/src.python.pants/pants-pex.pex").read_bytes() == b"pex"

    (fresh / "dist/aarch64").mkdir()
    (fresh / "dist/aarch64/pants.1-cp314-linux_aarch64.pex").write_bytes(b"arm")
    assert (kept := run("put", "release-aarch64", cwd=fresh)).returncode == 0, kept.stderr
    archive = store / f"ci-artifacts/pants/{'b' * 40}/7-1/release-aarch64.tar.gz"
    with tarfile.open(archive) as tar:
        assert "dist/aarch64/pants.1-cp314-linux_aarch64.pex" in tar.getnames()
