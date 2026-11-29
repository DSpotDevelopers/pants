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
)


def steps_of_the_tests_job() -> list[dict]:
    workflow = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())
    return workflow["jobs"]["tests"]["steps"]


def test_tests_job_installs_upstreams_jdk() -> None:
    assert install_jdk() in steps_of_the_tests_job()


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


def test_tests_job_installs_upstreams_test_interpreters() -> None:
    setup = [
        s for s in steps_of_the_tests_job() if s.get("uses", "").startswith("actions/setup-python@")
    ]
    assert len(setup) == 1
    installed = set(setup[0]["with"]["python-version"].split())
    # 3.14 is the pinned standalone interpreter the bootstrap step puts on PATH. setup-python
    # publishes no 3.7 for the runners' Ubuntu 24.04.
    assert set(PYTHON_VERSIONS_PER_PLATFORM[Platform.LINUX_X86_64]) - {"3.7", "3.14"} <= installed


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
