# Copyright 2023 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

from textwrap import dedent

import pytest

from pants.backend.shell.target_types import ShellCommandTarget, ShellCommandTestTarget
from pants.backend.visibility.lint import EnforceVisibilityRules, VisibilityFieldSet
from pants.backend.visibility.lint import rules as lint_rules
from pants.backend.visibility.rules import rules as visibility_rules
from pants.core.goals.lint import Lint, LintResult
from pants.core.target_types import FilesGeneratorTarget, GenericTarget
from pants.core.util_rules.partitions import _EmptyMetadata
from pants.engine.addresses import Address, Addresses
from pants.engine.internals.dep_rules import DependencyRuleActionDeniedError
from pants.engine.target import AlwaysTraverseDeps, Dependencies, DependenciesRequest, Target
from pants.testutil.rule_runner import QueryRule, RuleRunner, engine_error


@pytest.fixture
def rule_runner() -> RuleRunner:
    rule_runner = RuleRunner(
        rules=[
            *lint_rules(),
            *visibility_rules(),
            QueryRule(LintResult, (EnforceVisibilityRules.Batch,)),
            QueryRule(Addresses, (DependenciesRequest,)),
        ],
        target_types=[
            FilesGeneratorTarget,
            GenericTarget,
            ShellCommandTarget,
            ShellCommandTestTarget,
        ],
    )
    rule_runner.write_files(
        {
            "BUILD": dedent(
                """\
                __dependencies_rules__(
                    # No dependencies at all allowed
                    ("*", "!*"),
                )

                target(name="root")
                target(name="leaf", dependencies=["//:root"])

                """
            ),
        }
    )
    return rule_runner


def run_lint(
    rule_runner: RuleRunner,
    targets: list[Target],
    *,
    extra_args: list[str] | None = None,
) -> LintResult:
    rule_runner.set_options(
        ["--backend-packages=pants.backend.experimental.visibilty", *(extra_args or ())],
    )
    # Select the targets as the `lint` goal does.
    field_sets = [
        VisibilityFieldSet.create(tgt) for tgt in targets if VisibilityFieldSet.is_applicable(tgt)
    ]
    with rule_runner.scheduler._goals._execute(Lint):
        lint_result = rule_runner.request(
            LintResult,
            [
                EnforceVisibilityRules.Batch(
                    "",
                    tuple(field_sets),
                    partition_metadata=_EmptyMetadata(),
                ),
            ],
        )
    return lint_result


def test_lint_success(rule_runner: RuleRunner) -> None:
    tgt = rule_runner.get_target(Address("", target_name="root"))
    lint_result = run_lint(
        rule_runner,
        [tgt],
    )
    assert lint_result.exit_code == 0
    assert lint_result.stderr == ""
    assert lint_result.stdout == ""


def test_lint_failure(rule_runner: RuleRunner) -> None:
    tgt = rule_runner.get_target(Address("", target_name="leaf"))
    lint_result = run_lint(
        rule_runner,
        [tgt],
    )
    assert lint_result.exit_code == 1
    assert lint_result.stderr == ""
    assert (
        lint_result.stdout
        == dedent(
            """\
            //:leaf has 1 dependency violation:

              * BUILD[!*] -> : DENY
                target //:leaf -> target //:root
            """
        ).strip()
    )


# A `test_shell_command` has no `dependencies` field: its links stand in fields of their own.
SHELL_TEST_BUILD_FILES = {
    "app/BUILD": dedent(
        """\
        __dependencies_rules__(
            ("*", "allowed/**", "!*"),
        )

        test_shell_command(
            name="no_links",
            command="true",
        )
        test_shell_command(
            name="allowed",
            command="true",
            execution_dependencies=["allowed"],
            runnable_dependencies=["allowed"],
        )
        test_shell_command(
            name="execution",
            command="true",
            execution_dependencies=["allowed", "forbidden"],
        )
        test_shell_command(
            name="runnable",
            command="true",
            runnable_dependencies=["forbidden"],
        )
        """
    ),
    "allowed/BUILD": "target()",
    "forbidden/BUILD": "target()",
}


@pytest.mark.parametrize("name", ["no_links", "allowed"])
def test_lint_accepts_a_shell_test_that_keeps_the_rules(rule_runner: RuleRunner, name: str) -> None:
    rule_runner.write_files(SHELL_TEST_BUILD_FILES)
    tgt = rule_runner.get_target(Address("app", target_name=name))
    lint_result = run_lint(rule_runner, [tgt])
    assert lint_result.stdout == ""
    assert lint_result.exit_code == 0


@pytest.mark.parametrize("name", ["execution", "runnable"])
def test_lint_refuses_a_forbidden_link_of_a_shell_test(rule_runner: RuleRunner, name: str) -> None:
    rule_runner.write_files(SHELL_TEST_BUILD_FILES)
    tgt = rule_runner.get_target(Address("app", target_name=name))
    lint_result = run_lint(rule_runner, [tgt])
    assert lint_result.exit_code == 1
    assert (
        lint_result.stdout
        == dedent(
            f"""\
            app:{name} has 1 dependency violation:

              * app/BUILD[!*] -> forbidden : DENY
                test_shell_command app:{name} -> target forbidden:forbidden
            """
        ).strip()
    )


def test_lint_refuses_a_forbidden_input_that_the_outputs_exclude(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "app/BUILD": dedent(
                """\
                __dependencies_rules__(("*", "!*"))

                shell_command(
                    name="generate",
                    command="true",
                    execution_dependencies=["forbidden"],
                    output_dependencies=["!forbidden"],
                )
                """
            ),
            "forbidden/BUILD": "target()",
        }
    )
    tgt = rule_runner.get_target(Address("app", target_name="generate"))
    lint_result = run_lint(rule_runner, [tgt])
    assert lint_result.exit_code == 1
    assert "shell_command app:generate -> target forbidden:forbidden" in lint_result.stdout


def test_lint_leaves_out_a_target_without_links_of_its_own(rule_runner: RuleRunner) -> None:
    # The generator hands its `dependencies` to the targets it makes, and those are judged.
    rule_runner.write_files({"app/BUILD": "files(name='gen', sources=['*.txt'])", "app/a.txt": ""})
    tgt = rule_runner.get_target(Address("app", target_name="gen"))
    assert not VisibilityFieldSet.is_applicable(tgt)


def test_resolving_all_links_refuses_a_forbidden_one_of_a_shell_test(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(SHELL_TEST_BUILD_FILES)
    tgt = rule_runner.get_target(Address("app", target_name="execution"))
    request = DependenciesRequest(
        tgt.get(Dependencies), should_traverse_deps_predicate=AlwaysTraverseDeps()
    )
    with engine_error(DependencyRuleActionDeniedError, contains="app:execution has 1 dependency"):
        rule_runner.request(Addresses, [request])
