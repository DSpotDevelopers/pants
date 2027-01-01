# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

from textwrap import dedent

import pytest

from pants.backend.adhoc import run_system_binary
from pants.backend.adhoc.target_types import SystemBinaryTarget
from pants.backend.codegen import export_codegen_goal
from pants.backend.codegen.export_codegen_goal import ExportCodegen
from pants.backend.shell.goals import test as shell_test
from pants.backend.shell.target_types import ShellCommandTarget, ShellCommandTestTarget
from pants.backend.shell.util_rules import shell_command
from pants.backend.visibility.rules import rules as visibility_rules
from pants.core.goals import package
from pants.core.goals import test as core_test
from pants.core.goals.test import Test
from pants.core.target_types import FileTarget
from pants.core.util_rules import archive, source_files, system_binaries
from pants.engine.internals.dep_rules import DependencyRuleActionDeniedError
from pants.testutil.rule_runner import GoalRuleResult, RuleRunner, engine_error


@pytest.fixture
def rule_runner() -> RuleRunner:
    rule_runner = RuleRunner(
        rules=[
            *visibility_rules(),
            *shell_test.rules(),
            *shell_command.rules(),
            *export_codegen_goal.rules(),
            *core_test.rules(),
            *package.rules(),
            *source_files.rules(),
            *archive.rules(),
            *system_binaries.rules(),
            *run_system_binary.rules(),
        ],
        target_types=[
            FileTarget,
            ShellCommandTarget,
            ShellCommandTestTarget,
            SystemBinaryTarget,
        ],
    )
    provider = dedent(
        """\
        file(name="input", source="input.txt")
        system_binary(name="cat", binary_name="cat")
        """
    )
    rule_runner.write_files(
        {
            "app/BUILD": dedent(
                """\
                __dependencies_rules__(
                    ("*", "allowed/**", "!*"),
                )

                test_shell_command(
                    name="allowed",
                    workdir="/",
                    command="test -n \\"$(cat allowed/input.txt)\\"",
                    execution_dependencies=["allowed:input"],
                    runnable_dependencies=["allowed:cat"],
                )
                test_shell_command(
                    name="execution",
                    workdir="/",
                    command="test -f forbidden/input.txt",
                    execution_dependencies=["forbidden:input"],
                )
                test_shell_command(
                    name="runnable",
                    workdir="/",
                    command="echo input | cat",
                    runnable_dependencies=["forbidden:cat"],
                )
                shell_command(
                    name="generate_allowed",
                    workdir="/",
                    command="test -f allowed/input.txt && echo staged > result.txt",
                    output_files=["result.txt"],
                    execution_dependencies=["allowed:input"],
                    output_dependencies=["!allowed:input"],
                )
                shell_command(
                    name="generate_forbidden",
                    workdir="/",
                    command="test -f forbidden/input.txt && echo staged > result.txt",
                    output_files=["result.txt"],
                    execution_dependencies=["forbidden:input"],
                    output_dependencies=["!forbidden:input"],
                )
                """
            ),
            "allowed/BUILD": provider,
            "allowed/input.txt": "input",
            "forbidden/BUILD": provider,
            "forbidden/input.txt": "input",
        }
    )
    return rule_runner


def run_test_goal(rule_runner: RuleRunner, name: str, *global_args: str) -> GoalRuleResult:
    return rule_runner.run_goal_rule(
        Test, global_args=global_args, args=[f"app:{name}"], env_inherit={"PATH"}
    )


def test_a_shell_test_runs_with_an_allowed_link(rule_runner: RuleRunner) -> None:
    assert run_test_goal(rule_runner, "allowed").exit_code == 0


@pytest.mark.parametrize("name", ["execution", "runnable"])
def test_a_shell_test_with_a_forbidden_link_does_not_run(
    rule_runner: RuleRunner, name: str
) -> None:
    with engine_error(DependencyRuleActionDeniedError, contains=f"app:{name} has 1 dependency"):
        run_test_goal(rule_runner, name)


@pytest.mark.parametrize("name", ["execution", "runnable"])
def test_a_shell_test_runs_when_the_rules_are_not_enforced(
    rule_runner: RuleRunner, name: str
) -> None:
    assert run_test_goal(rule_runner, name, "--no-visibility-enforce").exit_code == 0


def run_codegen_goal(rule_runner: RuleRunner, name: str, *global_args: str) -> GoalRuleResult:
    return rule_runner.run_goal_rule(
        ExportCodegen, global_args=global_args, args=[f"app:{name}"], env_inherit={"PATH"}
    )


def test_an_input_the_outputs_exclude_is_judged_as_an_input(rule_runner: RuleRunner) -> None:
    assert run_codegen_goal(rule_runner, "generate_allowed").exit_code == 0
    with engine_error(
        DependencyRuleActionDeniedError, contains="app:generate_forbidden has 1 dependency"
    ):
        run_codegen_goal(rule_runner, "generate_forbidden")


def test_an_input_the_outputs_exclude_is_used_when_the_rules_are_not_enforced(
    rule_runner: RuleRunner,
) -> None:
    result = run_codegen_goal(rule_runner, "generate_forbidden", "--no-visibility-enforce")
    assert result.exit_code == 0
