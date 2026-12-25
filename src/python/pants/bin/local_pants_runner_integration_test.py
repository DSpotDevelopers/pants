# Copyright 2021 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

import os
import signal
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import pytest

from pants.testutil.pants_integration_test import (
    PantsJoinHandle,
    PantsResult,
    kill_daemon,
    run_pants,
    run_pants_with_workdir_without_waiting,
    setup_tmpdir,
    temporary_workdir,
)


def test_print_stacktrace() -> None:
    def run(args: Sequence[str]) -> PantsResult:
        return run_pants(command=[*args, "list", "definitely-does-not-exist::"])

    list_rule_name = "pants.backend.project_info.list_targets"
    no_print_stacktrace = run(["--no-print-stacktrace"])
    assert "Traceback" not in no_print_stacktrace.stderr
    assert "Engine traceback:" in no_print_stacktrace.stderr
    assert list_rule_name not in no_print_stacktrace.stderr

    print_stacktrace = run(["--print-stacktrace"])
    assert "Traceback" in print_stacktrace.stderr
    assert "Engine traceback:" in print_stacktrace.stderr
    assert list_rule_name in print_stacktrace.stderr


@dataclass(frozen=True)
class RunsInOneTmpdir:
    """Runs of Pants that share an execution root, as those of one machine share its temporary directory."""

    execution_root: Path
    started: Path
    sources: str
    workdir: str

    def start(self, target: str, *args: str, use_pantsd: bool = False) -> PantsJoinHandle:
        return run_pants_with_workdir_without_waiting(
            [
                "--backend-packages=pants.backend.shell",
                f"--local-execution-root-dir={self.execution_root}",
                f"--pants-subprocessdir={self.workdir}",
                *args,
                "test",
                "--force",
                f"{self.sources}:{target}",
            ],
            workdir=self.workdir,
            use_pantsd=use_pantsd,
        )

    def start_and_wait_for_its_test(self, target: str) -> PantsJoinHandle:
        self.started.unlink(missing_ok=True)
        handle = self.start(target)
        deadline = time.time() + 60
        while not self.started.exists():
            assert handle.process.poll() is None and time.time() < deadline, "its test never ran"
            time.sleep(0.05)
        return handle

    def left_behind(self) -> list[str]:
        return sorted(str(p.relative_to(self.execution_root)) for p in self.execution_root.iterdir())


@pytest.fixture
def runs(tmp_path: Path) -> Iterator[RunsInOneTmpdir]:
    execution_root = tmp_path / "execution"
    started = tmp_path / "started"
    build = f"""
test_shell_command(name="passes", command="true")
test_shell_command(name="fails", command="exit 3")
test_shell_command(name="waits", command="touch {started}; sleep 30", tools=["touch", "sleep"])
"""
    with setup_tmpdir({"BUILD": build}) as sources, temporary_workdir() as workdir:
        yield RunsInOneTmpdir(execution_root, started, sources, workdir)


@contextmanager
def daemon_of(runs: RunsInOneTmpdir) -> Iterator[None]:
    try:
        yield
    finally:
        kill_daemon(runs.workdir)


def test_a_run_leaves_nothing_behind_when_its_test_passes_or_fails(runs: RunsInOneTmpdir) -> None:
    runs.start("passes").join().assert_success()
    assert runs.left_behind() == []
    runs.start("fails").join().assert_failure()
    assert runs.left_behind() == []


def test_an_interrupted_run_leaves_nothing_behind(runs: RunsInOneTmpdir) -> None:
    run = runs.start_and_wait_for_its_test("waits")
    os.kill(run.process.pid, signal.SIGINT)
    run.join().assert_failure()
    assert runs.left_behind() == []


def test_the_next_run_removes_what_a_killed_run_left_but_not_a_live_run(
    runs: RunsInOneTmpdir,
) -> None:
    killed = runs.start_and_wait_for_its_test("waits")
    os.kill(killed.process.pid, signal.SIGKILL)
    killed.join().assert_failure()
    assert runs.left_behind() != []

    live = runs.start_and_wait_for_its_test("waits")
    of_live_run = runs.left_behind()
    runs.start("passes").join().assert_success()
    assert runs.left_behind() != []
    assert set(runs.left_behind()) <= set(of_live_run)
    live.join().assert_success()
    assert runs.left_behind() == []


def test_a_daemon_leaves_nothing_behind_when_it_ends(runs: RunsInOneTmpdir) -> None:
    with daemon_of(runs):
        runs.start("passes", use_pantsd=True).join().assert_success()
        assert runs.left_behind() != []
    assert runs.left_behind() == []


def test_a_sandbox_kept_on_request_stays(runs: RunsInOneTmpdir) -> None:
    runs.start("fails", "--keep-sandboxes=on_failure").join().assert_failure()
    runs.start("passes").join().assert_success()
    assert len(list(runs.execution_root.rglob("__run.sh"))) == 1
