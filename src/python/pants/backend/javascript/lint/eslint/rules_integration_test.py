# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

import json
from textwrap import dedent
from typing import Any

import pytest

from pants.backend.javascript.lint.eslint import rules as eslint_rules
from pants.backend.javascript.lint.eslint import skip_field
from pants.backend.javascript.lint.eslint.rules import ESLintFieldSet, ESLintRequest
from pants.backend.javascript.subsystems import nodejs
from pants.backend.javascript.target_types import JSSourcesGeneratorTarget, JSSourceTarget
from pants.backend.python import target_types_rules
from pants.backend.typescript.target_types import (
    TypeScriptSourcesGeneratorTarget,
    TypeScriptTestsGeneratorTarget,
)
from pants.core.goals.lint import LintResult, Partitions
from pants.core.util_rules import config_files, source_files
from pants.engine.addresses import Address
from pants.engine.target import Target
from pants.testutil.rule_runner import QueryRule, RuleRunner


@pytest.fixture
def rule_runner() -> RuleRunner:
    return RuleRunner(
        rules=[
            *eslint_rules.rules(),
            *nodejs.rules(),
            *skip_field.rules(),
            *source_files.rules(),
            *config_files.rules(),
            *target_types_rules.rules(),
            QueryRule(Partitions, [ESLintRequest.PartitionRequest]),
            QueryRule(LintResult, [ESLintRequest.Batch]),
        ],
        target_types=[
            JSSourcesGeneratorTarget,
            JSSourceTarget,
            TypeScriptSourcesGeneratorTarget,
            TypeScriptTestsGeneratorTarget,
        ],
    )


#: one built-in rule, so the configuration needs no package of its own
CONFIG = 'export default [{ rules: { "no-debugger": "error" } }];\n'
GOOD_FILE = "export const greet = () => 'hello';\n"
BAD_FILE = "export const greet = () => {\n  debugger;\n  return 'hello';\n};\n"


def run_eslint(
    rule_runner: RuleRunner, targets: list[Target], *, extra_args: list[str] | None = None
) -> tuple[LintResult, ...]:
    rule_runner.set_options(
        [
            "--backend-packages=['pants.backend.javascript', "
            "'pants.backend.experimental.javascript.lint.eslint']",
            *(extra_args or ()),
        ],
        env_inherit={"PATH", "PYENV_ROOT", "HOME"},
    )
    partitions = rule_runner.request(
        Partitions[ESLintFieldSet, Any],
        [ESLintRequest.PartitionRequest(tuple(ESLintFieldSet.create(tgt) for tgt in targets))],
    )
    return tuple(
        rule_runner.request(
            LintResult, [ESLintRequest.Batch("", partition.elements, partition.metadata)]
        )
        for partition in partitions
    )


def target(rule_runner: RuleRunner, file: str, name: str = "t") -> Target:
    return rule_runner.get_target(Address("", target_name=name, relative_file_path=file))


def test_a_clean_file_passes(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {"eslint.config.mjs": CONFIG, "main.js": GOOD_FILE, "BUILD": "javascript_sources(name='t')"}
    )
    (result,) = run_eslint(rule_runner, [target(rule_runner, "main.js")])
    assert result.exit_code == 0, result.stdout


def test_a_violation_fails_with_eslints_message(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {"eslint.config.mjs": CONFIG, "main.js": BAD_FILE, "BUILD": "javascript_sources(name='t')"}
    )
    (result,) = run_eslint(rule_runner, [target(rule_runner, "main.js")])
    assert result.exit_code == 1
    assert "no-debugger" in result.stdout


def test_a_suppressed_violation_passes_and_a_new_one_beside_it_fails(
    rule_runner: RuleRunner,
) -> None:
    suppressions = json.dumps({"main.js": {"no-debugger": {"count": 1}}})
    rule_runner.write_files(
        {
            "eslint.config.mjs": CONFIG,
            "eslint-suppressions.json": suppressions,
            "main.js": BAD_FILE,
            "BUILD": "javascript_sources(name='t')",
        }
    )
    (result,) = run_eslint(rule_runner, [target(rule_runner, "main.js")])
    assert result.exit_code == 0, result.stdout
    rule_runner.write_files({"main.js": BAD_FILE.replace("debugger;", "debugger;\n  debugger;")})
    (result,) = run_eslint(rule_runner, [target(rule_runner, "main.js")])
    assert result.exit_code == 1
    assert "no-debugger" in result.stdout


def test_a_file_the_configuration_ignores_passes_without_a_warning(rule_runner: RuleRunner) -> None:
    config = (
        'export default [{ ignores: ["generated/**"] }, { rules: { "no-debugger": "error" } }];\n'
    )
    rule_runner.write_files(
        {
            "eslint.config.mjs": config,
            "generated/main.js": BAD_FILE,
            "generated/BUILD": "javascript_sources(name='t')",
        }
    )
    tgt = rule_runner.get_target(
        Address("generated", target_name="t", relative_file_path="main.js")
    )
    (result,) = run_eslint(rule_runner, [tgt], extra_args=["--eslint-args=--no-warn-ignored"])
    assert result.exit_code == 0, result.stdout
    assert "warning" not in result.stdout


def test_a_configuration_reads_the_modules_it_imports(rule_runner: RuleRunner) -> None:
    # the configuration's own closure is staged: without it the import fails and ESLint exits 2
    rule_runner.write_files(
        {
            "eslint.config.mjs": dedent(
                """\
                import { rules } from "./local-rules.mjs";
                export default [{ rules }];
                """
            ),
            "local-rules.mjs": 'export const rules = { "no-debugger": "error" };\n',
            "main.js": BAD_FILE,
            "BUILD": dedent(
                """\
                javascript_source(
                    name="config", source="eslint.config.mjs", dependencies=[":local-rules"]
                )
                javascript_source(name="local-rules", source="local-rules.mjs")
                javascript_source(name="main", source="main.js")
                """
            ),
        }
    )
    tgt = rule_runner.get_target(Address("", target_name="main"))
    (result,) = run_eslint(rule_runner, [tgt])
    assert result.exit_code == 1, result.stdout
    assert "no-debugger" in result.stdout


def test_skip_eslint_opts_a_target_out(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {"main.js": BAD_FILE, "BUILD": "javascript_sources(name='t', skip_eslint=True)"}
    )
    assert ESLintFieldSet.opt_out(target(rule_runner, "main.js"))


def test_typescript_sources_and_tests_are_eslints(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "main.ts": GOOD_FILE,
            "main.test.ts": GOOD_FILE,
            "BUILD": "typescript_sources(name='t')\ntypescript_tests(name='tests')",
        }
    )
    assert ESLintFieldSet.is_applicable(target(rule_runner, "main.ts"))
    assert ESLintFieldSet.is_applicable(target(rule_runner, "main.test.ts", name="tests"))
