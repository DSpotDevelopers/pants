# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""The tests job runs the change's selection within the qualified scope, with the tools upstream's
own test jobs install for it, so a qualified suite runs instead of skipping for a missing tool."""

from __future__ import annotations

from pathlib import Path

import yaml
from pants_release.generate_github_workflows import (
    PYTHON_VERSIONS_PER_PLATFORM,
    Platform,
    install_jdk,
    install_protoc,
)


def steps_of_the_tests_job() -> list[dict]:
    workflow = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())
    return workflow["jobs"]["tests"]["steps"]


def test_tests_job_installs_upstreams_jdk() -> None:
    assert install_jdk() in steps_of_the_tests_job()


def test_every_protoc_step_is_upstreams() -> None:
    # Upstream's step signs in with the job's own token. Without it the step shares the machine's
    # anonymous GitHub allowance, and the build fails once that is used up.
    steps = [
        step
        for name in ("dspot-pants.yaml", "dspot-pants-nightly.yaml")
        for job in yaml.safe_load(Path(".github/workflows", name).read_text())["jobs"].values()
        for step in job["steps"]
        if "setup-protoc@" in step.get("uses", "")
    ]
    assert steps == [install_protoc()] * 3


def test_tests_job_runs_only_the_qualified_selection() -> None:
    steps = steps_of_the_tests_job()
    select = 'dspot_qualified_selection.py "$BASE" > "$RUNNER_TEMP/qualified.txt"'
    selection = next(i for i, s in enumerate(steps) if select in s.get("run", ""))
    commands = [(i, s["run"]) for i, s in enumerate(steps) if "./pants" in s.get("run", "")]
    assert len(commands) == 2, "lint once and test every native partition"
    for i, run in commands:
        assert selection < i
        assert './pants --spec-files="$RUNNER_TEMP/qualified.txt"' in run
        assert "--changed-since" not in run, "both consumers use the same qualified selection"


def test_a_skipped_test_fails_the_job() -> None:
    # pants.toml's `--noskip` does that. A list without `+` in the environment replaces it: a suite
    # whose tool is missing then skips, and the job is green.
    (tests,) = [s for s in steps_of_the_tests_job() if "PANTS_PYTEST_ARGS" in s.get("env", {})]
    assert tests["env"]["PANTS_PYTEST_ARGS"].startswith("+[")


def test_tests_job_installs_upstreams_test_interpreters() -> None:
    setup = [
        s for s in steps_of_the_tests_job() if s.get("uses", "").startswith("actions/setup-python@")
    ]
    assert len(setup) == 1
    installed = {
        ".".join(version.split(".")[:2]) for version in setup[0]["with"]["python-version"].split()
    }
    # setup-python publishes no 3.7 for the runners' Ubuntu 24.04. Exact patch pins on
    # the release line still provide their corresponding upstream minor versions.
    assert set(PYTHON_VERSIONS_PER_PLATFORM[Platform.LINUX_X86_64]) - {"3.7", "3.14"} <= installed


def test_tests_job_runs_pants_at_the_slots_cpus() -> None:
    # Pants runs one process per CPU it sees, and a runner's container sees the host's CPUs: the job
    # sets it from the slot's granted CPUs before Pants runs, never a fixed number in its env.
    workflow = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM" not in workflow["jobs"]["tests"]["env"]
    runs = [s.get("run", "") for s in workflow["jobs"]["tests"]["steps"]]
    budget = next(i for i, r in enumerate(runs) if "build-support/bin/dspot_slot_cpus.py" in r)
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM=" in runs[budget]
    assert budget < next(i for i, r in enumerate(runs) if "./pants" in r)


def test_tests_job_restores_and_saves_its_pants_cache() -> None:
    workflow = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())
    job = workflow["jobs"]["tests"]
    env = job["env"]
    # A restored LMDB must be owned by this job, never extracted onto a live host store.
    assert env["XDG_CACHE_HOME"] == "${{ github.workspace }}/.pants.d/qualification-cache"
    assert "XDG_CACHE_HOME" in env["PANTS_TEST_EXTRA_ENV_VARS"]
    assert "HERMETIC_ENV" in env["PANTS_TEST_EXTRA_ENV_VARS"]
    assert "XDG_CACHE_HOME" in env["HERMETIC_ENV"].split(",")
    assert env["PANTS_PANTSD"] == "false"

    steps = job["steps"]
    restore = next(
        i for i, s in enumerate(steps) if s.get("uses", "").startswith("actions/cache/restore@")
    )
    save = next(
        i for i, s in enumerate(steps) if s.get("uses", "").startswith("actions/cache/save@")
    )
    selection = next(
        i for i, s in enumerate(steps) if "dspot_qualified_selection.py" in s.get("run", "")
    )
    execute = [i for i, s in enumerate(steps) if "./pants" in s.get("run", "")]
    assert len(execute) == 2
    assert restore < selection < execute[0] < execute[1] < save
    assert steps[restore]["with"]["path"] == "${{ env.XDG_CACHE_HOME }}/pants"
    assert steps[save]["with"]["path"] == steps[restore]["with"]["path"]
    assert (
        steps[save]["with"]["key"] == "${{ steps.qualification-cache.outputs.cache-primary-key }}"
    )
    key = steps[restore]["with"]["key"]
    assert "${{ github.run_id }}" in key and "${{ github.run_attempt }}" in key
    assert steps[restore]["with"]["restore-keys"] in key
    # Keep work from a normally failed test pass, but do not snapshot a cancelled process.
    assert "!cancelled()" in steps[save]["if"]
    assert "success()" not in steps[save]["if"]


def test_tests_job_uses_the_granted_cpu_budget_before_selection() -> None:
    workflow = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())
    job = workflow["jobs"]["tests"]
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM" not in job["env"]
    steps = job["steps"]
    budget = next(i for i, s in enumerate(steps) if "dspot_slot_cpus.py" in s.get("run", ""))
    selection = next(
        i for i, s in enumerate(steps) if "dspot_qualified_selection.py" in s.get("run", "")
    )
    assert budget < selection
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM=${cpus}" in steps[budget]["run"]
    assert '>> "$GITHUB_ENV"' in steps[budget]["run"]


def test_every_shard_can_publish_a_distinct_cache_generation() -> None:
    job = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())["jobs"]["tests"]
    restore = next(s for s in job["steps"] if s.get("id") == "qualification-cache")
    key = restore["with"]["key"]
    assert key.endswith("-${{ strategy.job-index }}"), (
        "an immutable cache key must not discard later parts' warmed inputs"
    )
