# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""A root BUILD edit selects core dependents too; they must fit without dropping any tests."""

from pathlib import Path

import yaml


def parts_of(job: dict) -> list[dict]:
    """The matrix's jobs, as GitHub expands this one: each shard with the other keys' only value,
    then every `include` entry, whose own `shard` makes it one more job."""
    matrix = dict(job["strategy"]["matrix"])
    include = matrix.pop("include")
    shards = matrix.pop("shard")
    others = {key: value for key, (value,) in matrix.items()}
    assert not {entry["shard"] for entry in include} & set(shards)
    return [{"shard": shard, **others} for shard in shards] + include


def test_changed_tests_are_partitioned_completely_without_more_concurrency_or_time() -> None:
    job = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())["jobs"]["tests"]
    strategy = job.get("strategy", {})
    *shards, docker = parts_of(job)
    assert [part["shard"] for part in shards] == [f"{n}/8" for n in range(8)], (
        "the single job exhausted 30 minutes after 231 successful pytest targets; "
        "every native shard of the unchanged selection must run"
    )
    # Every target runs once: in a shard, or with its tag `docker` in the one part that has Docker.
    assert {part["tag"] for part in shards} == {"-docker"}
    assert (docker["tag"], docker["shard"]) == ("docker", "0/1")
    assert strategy["max-parallel"] == 1
    assert strategy["fail-fast"] is False
    assert job["timeout-minutes"] == 30
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM" not in job["env"]
    budget = next(s for s in job["steps"] if "dspot_slot_cpus.py" in s.get("run", ""))
    assert "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM=${cpus}" in budget["run"]
    assert "PANTS_TEST_SHARD" not in job["env"], "lint must not inherit a test partition"
    steps = job["steps"]
    (tests,) = [step for step in steps if "PANTS_TEST_SHARD" in step.get("env", {})]
    assert tests["env"]["PANTS_TEST_SHARD"] == "${{ matrix.shard }}"
    command = (
        """time ./pants --spec-files="$RUNNER_TEMP/qualified.txt" --tag='${{ matrix.tag }}' test"""
    )
    assert command in tests["run"]
    assert 'test "$(git rev-parse HEAD)" = "$EXPECTED_HEAD"' in tests["run"]
    assert "if" not in tests, "a successful or failed earlier shard must not omit another shard"
    (lint,) = [step for step in steps if step.get("if") == "matrix.shard == '0/8'"]
    assert 'time ./pants --spec-files="$RUNNER_TEMP/qualified.txt" lint' in lint["run"]
    assert "PANTS_TEST_SHARD" not in lint.get("env", {})
    for step in (lint, tests):
        assert step["env"]["BASE"] == "${{ needs.source.outputs.base }}"
        assert step["env"]["EXPECTED_HEAD"] == "${{ needs.source.outputs.head }}"


def test_only_the_docker_part_asks_for_the_socket() -> None:
    job = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())["jobs"]["tests"]
    assert job["runs-on"] == "${{ matrix.runs-on }}"
    *shards, docker = parts_of(job)
    heavy = ["self-hosted", "linux", "x64", "dspot", "heavy-ok"]
    assert all(part["runs-on"] == heavy for part in shards), "few machines offer the socket"
    assert docker["runs-on"] == [*heavy, "docker-socket"]


def test_a_shard_reaches_no_docker_on_any_machine() -> None:
    # A test that needs Docker and lacks the tag must fail, also where the machine has a socket: both
    # the engine's Docker client and the `docker` command read DOCKER_HOST.
    job = yaml.safe_load(Path(".github/workflows/dspot-pants.yaml").read_text())["jobs"]["tests"]
    *shards, docker = parts_of(job)
    (host,) = {part["docker-host"] for part in shards}
    assert host.startswith("unix:///this-part-of-the-tests-has-no-docker/")
    assert "tag-the-test-target-docker" in host
    assert docker["docker-host"] == "unix:///var/run/docker.sock"
    env = job["env"]
    assert env["DOCKER_HOST"] == "${{ matrix.docker-host }}"
    assert "DOCKER_HOST" in env["PANTS_TEST_EXTRA_ENV_VARS"]
    # A Pants a test starts gets it too.
    assert "DOCKER_HOST" in env["HERMETIC_ENV"].split(",")
