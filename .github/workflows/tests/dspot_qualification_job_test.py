# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""Qualification must provide the tools its selected integration suites actually use."""

from pathlib import Path

import yaml


def _tests_job() -> dict:
    return yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())["jobs"]["tests"]


def test_changed_targets_use_the_release_lines_qualified_selection() -> None:
    commands = "\n".join(step.get("run", "") for step in _tests_job()["steps"])
    assert '"$PY" build-support/bin/dspot_qualified_selection.py "$BASE"' in commands
    assert './pants --spec-files="$RUNNER_TEMP/qualified.txt" lint test' in commands
    assert './pants --changed-since="$BASE" --changed-dependents=direct lint test' not in commands


def test_selected_tests_use_the_slot_cpu_budget() -> None:
    job = _tests_job()
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM" not in job["env"]
    commands = "\n".join(step.get("run", "") for step in job["steps"])
    assert '"$PY" build-support/bin/dspot_slot_cpus.py' in commands
    assert 'echo "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM=${cpus}" >> "$GITHUB_ENV"' in commands
    assert commands.index("dspot_slot_cpus.py") < commands.index("time ./pants")


def test_qualification_runs_every_native_shard_even_when_one_fails() -> None:
    jobs = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())["jobs"]
    job = jobs["tests"]
    shards = job["strategy"]["matrix"]["shard"]
    assert sorted(shards) == list(range(len(shards))) and len(shards) > 1
    assert job["strategy"]["fail-fast"] is False
    assert job["env"]["PANTS_TEST_SHARD"] == "${{ matrix.shard }}/" + str(len(shards))
    assert "tests" in jobs["result"]["needs"] and not job.get("continue-on-error", False)
