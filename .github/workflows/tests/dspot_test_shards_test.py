# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""A root BUILD edit selects core dependents too; they must fit without dropping any tests."""

from pathlib import Path

import yaml


def test_changed_tests_are_partitioned_completely_without_more_concurrency_or_time() -> None:
    job = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())["jobs"]["tests"]
    strategy = job.get("strategy", {})
    assert strategy.get("matrix", {}).get("shard") == list(range(8)), (
        "the single job exhausted 30 minutes after 231 successful pytest targets; "
        "every native shard of the unchanged selection must run"
    )
    assert strategy["max-parallel"] == 1
    assert strategy["fail-fast"] is False
    assert job["timeout-minutes"] == 30
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM" not in job["env"]
    budget = next(s for s in job["steps"] if "dspot_slot_cpus.py" in s.get("run", ""))
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM=${cpus}" in budget["run"]
    assert "PANTS_TEST_SHARD" not in job["env"], "lint must not inherit a test partition"
    steps = job["steps"]
    (tests,) = [step for step in steps if "PANTS_TEST_SHARD" in step.get("env", {})]
    assert tests["env"]["PANTS_TEST_SHARD"] == "${{ matrix.shard }}/8"
    assert 'time ./pants --spec-files="$RUNNER_TEMP/qualified.txt" test' in tests["run"]
    assert 'test "$(git rev-parse HEAD)" = "$EXPECTED_HEAD"' in tests["run"]
    assert "if" not in tests, "a successful or failed earlier shard must not omit another shard"
    (lint,) = [step for step in steps if step.get("if") == "matrix.shard == 0"]
    assert 'time ./pants --spec-files="$RUNNER_TEMP/qualified.txt" lint' in lint["run"]
    assert "PANTS_TEST_SHARD" not in lint.get("env", {})
    for step in (lint, tests):
        assert step["env"]["BASE"] == "${{ needs.source.outputs.base }}"
        assert step["env"]["EXPECTED_HEAD"] == "${{ needs.source.outputs.head }}"
