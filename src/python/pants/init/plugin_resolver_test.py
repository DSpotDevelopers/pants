# Copyright 2015 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

import base64
import hashlib
import importlib.metadata
import io
import os
import sys
import tarfile
import textwrap
from collections.abc import Generator, Iterable, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

from pants.backend.python.util_rules.interpreter_constraints import InterpreterConstraints
from pants.engine.env_vars import CompleteEnvironmentVars
from pants.engine.internals.scheduler import ExecutionError
from pants.init.options_initializer import create_bootstrap_scheduler
from pants.init.plugin_resolver import PluginResolver
from pants.option.options_bootstrapper import OptionsBootstrapper
from pants.testutil.python_interpreter_selection import (
    PY_310,
    PY_311,
    skip_unless_python310_and_python311_present,
)
from pants.testutil.rule_runner import EXECUTOR
from pants.util.contextutil import temporary_dir
from pants.util.dirutil import safe_rmtree, touch
from pants.util.strutil import softwrap

DEFAULT_VERSION = "0.0.0"


@dataclass
class Plugin:
    name: str
    version: str | None = None
    install_requires: list[str] | None = None


def _write_distribution(plugin: Plugin, repo_dir: Path, sdist: bool) -> None:
    # These plugins contain only distribution metadata. Building setuptools and installing it
    # into an isolated environment for every archive tests packaging machinery, not resolution.
    name = canonicalize_name(plugin.name).replace("-", "_")
    version = plugin.version or DEFAULT_VERSION
    dist_info = f"{name}-{version}.dist-info"
    metadata = f"Metadata-Version: 2.1\nName: {plugin.name}\nVersion: {version}\n"
    metadata += "".join(f"Requires-Dist: {req}\n" for req in plugin.install_requires or ())
    files = {
        f"{dist_info}/METADATA": metadata,
        f"{dist_info}/WHEEL": "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    record = []
    for path, content in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(content.encode()).digest()).rstrip(b"=")
        record.append(f"{path},sha256={digest.decode()},{len(content.encode())}\n")
    files[f"{dist_info}/RECORD"] = "".join(record) + f"{dist_info}/RECORD,,\n"
    wheel_name = f"{name}-{version}-py3-none-any.whl"
    repo_dir.mkdir(parents=True, exist_ok=True)
    if not sdist:
        with ZipFile(repo_dir / wheel_name, "w") as wheel:
            for path, content in files.items():
                wheel.writestr(path, content)
        return

    # Keep real source-build coverage: pip must invoke this in-tree PEP 517 backend to obtain
    # a wheel. It needs no external build dependencies, so the repository can stay offline.
    sources = {
        "PKG-INFO": metadata,
        "pyproject.toml": (
            '[build-system]\nrequires = []\nbuild-backend = "backend"\nbackend-path = ["."]\n'
        ),
        "backend.py": textwrap.dedent(
            f"""\
            from pathlib import Path
            from zipfile import ZipFile

            def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
                with ZipFile(Path(wheel_directory) / {wheel_name!r}, "w") as wheel:
                    for path, content in {files!r}.items():
                        wheel.writestr(path, content)
                return {wheel_name!r}
            """
        ),
    }
    with tarfile.open(repo_dir / f"{name}-{version}.tar.gz", "w:gz") as archive:
        for path, content in sources.items():
            data = content.encode()
            info = tarfile.TarInfo(f"{name}-{version}/{path}")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))


@dataclass
class MockDistribution:
    name: str
    version: Version

    def create(self, site_packages_path: Path) -> None:
        # Create package directory
        pkg_dir = site_packages_path / self.name
        pkg_dir.mkdir(parents=True, exist_ok=True)

        # Create __init__.py
        (pkg_dir / "__init__.py").write_text(
            textwrap.dedent('''\
            f"""Mock package for testing."""
            __version__ = "{self.version}"

            def mock_function():
                return "Mock function called"
            ''')
        )

        # Create a module
        (pkg_dir / "module1.py").write_text(
            textwrap.dedent("""\
            def test_function():
            return "Test function from module1"
        """)
        )

        # Create dist-info directory (for installed package simulation)
        dist_info = site_packages_path / f"{self.name}-{self.version}.dist-info"
        dist_info.mkdir(exist_ok=True)

        # Create METADATA file
        (dist_info / "METADATA").write_text(
            textwrap.dedent(f"""\
            Metadata-Version: 2.1
            Name: {self.name}
            Version: {self.version}
            Summary: A mock package for testing
            Author: Test Author
            """)
        )

        # Create top_level.txt
        (dist_info / "top_level.txt").write_text(f"{self.name}\n")


@contextmanager
def plugin_resolution(
    *,
    python_version: str | None = None,
    chroot: str | None = None,
    plugins: Sequence[Plugin] = (),
    requirements: Iterable[str] = (),
    sdist: bool = True,
    existing_distributions: Sequence[MockDistribution] = (),
    available_distributions: Sequence[Plugin] = (),
    inherit_existing_constraints: bool = False,
    use_pypi: bool = False,
):
    @contextmanager
    def provide_chroot(existing: str | None) -> Generator[tuple[str, bool]]:
        if existing:
            yield existing, False
        else:
            with temporary_dir(cleanup=False) as new_chroot:
                yield new_chroot, True

    @contextmanager
    def save_sys_path() -> Generator[list[str]]:
        """Restores the previous `sys.path` once context ends."""
        orig_sys_path = sys.path
        sys.path = sys.path[:]
        try:
            yield orig_sys_path
        finally:
            sys.path = orig_sys_path

    # Default to resolving with whatever we're currently running with.
    interpreter_constraints = (
        InterpreterConstraints([f"=={python_version}.*"]) if python_version else None
    )
    with provide_chroot(chroot) as (root_dir, create_artifacts), save_sys_path() as saved_sys_path:
        env: dict[str, str] = {}
        repo_dir = os.path.join(root_dir, "repo")

        def _create_artifact(
            name: str, version: str | None, install_requires: Sequence[str] | None
        ) -> None:
            if create_artifacts:
                _write_distribution(
                    Plugin(name, version, list(install_requires or ())), Path(repo_dir), sdist
                )

        env.update(
            PANTS_PYTHON_REPOS_FIND_LINKS=f"['file://{repo_dir}/']",
            PANTS_PYTHON_RESOLVER_CACHE_TTL="1",
        )
        if not use_pypi:
            env.update(PANTS_PYTHON_REPOS_INDEXES="[]")

        if plugins:
            plugin_list = []
            for plugin in plugins:
                version = plugin.version
                plugin_list.append(f"{plugin.name}=={version}" if version else plugin.name)
                _create_artifact(plugin.name, version, plugin.install_requires)
            env["PANTS_PLUGINS"] = f"[{','.join(map(repr, plugin_list))}]"

            for distribution in available_distributions:
                _create_artifact(
                    distribution.name, distribution.version, distribution.install_requires
                )

            for requirement in tuple(requirements):
                r = Requirement(requirement)
                assert len(r.specifier) == 1, (
                    f"Expected requirement {requirement} to only have one comparison."
                )
                specs = next(iter(r.specifier))
                _create_artifact(canonicalize_name(r.name), specs.version, [])

        configpath = os.path.join(root_dir, "pants.toml")
        if create_artifacts:
            touch(configpath)

        args = [
            "pants",
            f"--pants-config-files=['{configpath}']",
        ]

        options_bootstrapper = OptionsBootstrapper.create(env=env, args=args, allow_pantsrc=False)
        complete_env = CompleteEnvironmentVars(
            {**{k: os.environ[k] for k in ["PATH", "HOME", "PYENV_ROOT"] if k in os.environ}, **env}
        )
        bootstrap_scheduler = create_bootstrap_scheduler(options_bootstrapper, EXECUTOR)
        cache_dir = options_bootstrapper.bootstrap_options.for_global_scope().named_caches_dir

        site_packages_path = Path(root_dir, "site-packages")
        for dist in existing_distributions:
            dist.create(site_packages_path)
            _create_artifact(dist.name, str(dist.version), [])
        if existing_distributions:
            sys.path.insert(0, str(site_packages_path))

        plugin_resolver = PluginResolver(
            bootstrap_scheduler,
            interpreter_constraints,
            inherit_existing_constraints=inherit_existing_constraints,
        )
        plugin_paths = plugin_resolver.resolve(options_bootstrapper, complete_env, requirements)

        for plugin_path in plugin_paths:
            assert Path(os.path.realpath(cache_dir)) in Path(os.path.realpath(plugin_path)).parents

        yield plugin_paths, root_dir, repo_dir, saved_sys_path


def test_no_plugins() -> None:
    with plugin_resolution() as (plugin_paths, _, _, saved_sys_path):
        assert len(plugin_paths) == 0
        assert saved_sys_path == sys.path


@pytest.mark.parametrize("sdist", (False, True), ids=("bdist", "sdist"))
def test_plugins(sdist: bool) -> None:
    with plugin_resolution(
        plugins=[Plugin("jake", "1.2.3"), Plugin("jane")],
        sdist=sdist,
        requirements=["lib==4.5.6"],
    ) as (
        _,
        _,
        _,
        _,
    ):

        def assert_dist_version(name: str, expected_version: str) -> None:
            dist = importlib.metadata.distribution(name)
            assert dist.version == expected_version, (
                f"Expected distribution {name} to have version {expected_version}, got {dist.version}"
            )

        assert_dist_version(name="jake", expected_version="1.2.3")
        assert_dist_version(name="jane", expected_version=DEFAULT_VERSION)


@pytest.mark.parametrize("sdist", (False, True), ids=("bdist", "sdist"))
def test_exact_requirements(sdist: bool) -> None:
    with plugin_resolution(
        plugins=[Plugin("jake", "1.2.3"), Plugin("jane", "3.4.5")], sdist=sdist
    ) as results:
        plugin_paths1, chroot, repo_dir, saved_sys_path = results
        assert len(plugin_paths1) > 0

        # Kill the repo source dir and re-resolve. If the PluginResolver truly detects exact
        # requirements it should skip any resolves and load directly from the still intact
        # cache.
        safe_rmtree(repo_dir)

        with plugin_resolution(
            chroot=chroot, plugins=[Plugin("jake", "1.2.3"), Plugin("jane", "3.4.5")]
        ) as results2:
            plugin_paths2, _, _, _ = results2
            assert plugin_paths1 == plugin_paths2


def test_range_deps() -> None:
    # Test that when a plugin has a range dependency, the active sys.path constrains the
    # resolve to the already-loaded version rather than the highest available version.
    with plugin_resolution(
        plugins=[Plugin("jane", "3.4.5", ["testdep>=1,<3"])],
        existing_distributions=[MockDistribution(name="testdep", version=Version("2.0.0"))],
        available_distributions=[Plugin("testdep", "2.1.0")],
        inherit_existing_constraints=True,
    ) as (
        plugin_paths,
        _,
        _,
        _,
    ):
        dists = {
            canonicalize_name(dist.name): dist.version
            for dist in importlib.metadata.distributions(path=plugin_paths)
        }
        assert dists[canonicalize_name("testdep")] == "2.0.0"


@skip_unless_python310_and_python311_present
@pytest.mark.parametrize("sdist", (False, True), ids=("bdist", "sdist"))
def test_exact_requirements_interpreter_change(sdist: bool) -> None:
    with plugin_resolution(
        python_version=PY_310,
        plugins=[Plugin("jake", "1.2.3"), Plugin("jane", "3.4.5")],
        sdist=sdist,
    ) as results:
        plugin_paths_1, chroot, repo_dir, saved_sys_path = results

        safe_rmtree(repo_dir)
        with pytest.raises(ExecutionError):
            with plugin_resolution(
                python_version=PY_311,
                chroot=chroot,
                plugins=[Plugin("jake", "1.2.3"), Plugin("jane", "3.4.5")],
            ):
                pytest.fail(
                    softwrap(
                        """
                            Plugin re-resolution is expected for an incompatible interpreter and it
                            is expected to fail since we removed the dist `repo_dir` above.
                        """
                    )
                )

        # But for a compatible interpreter the exact resolve results should be re-used and load
        # directly from the still in-tact cache.
        with plugin_resolution(
            python_version=PY_310,
            chroot=chroot,
            plugins=[Plugin("jake", "1.2.3"), Plugin("jane", "3.4.5")],
        ) as results2:
            plugin_paths_2, _, _, _ = results2
            assert plugin_paths_1 == plugin_paths_2
