# Copyright 2023 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).
from __future__ import annotations

import json
import shutil
import textwrap
from pathlib import Path
from typing import cast

import pytest

from pants.backend.javascript import package_json
from pants.backend.javascript.goals import test
from pants.backend.javascript.goals.test import (
    JSCoverageData,
    JSTestFieldSet,
    JSTestRequest,
    TestMetadata,
)
from pants.backend.javascript.goals.testutil import load_js_test_project
from pants.backend.javascript.package_json import PackageJsonTarget
from pants.backend.javascript.target_types import (
    JSSourcesGeneratorTarget,
    JSTestsGeneratorTarget,
    JSTestTarget,
)
from pants.backend.tsx.target_types import (
    TSXSourcesGeneratorTarget,
    TSXTestsGeneratorTarget,
    TSXTestTarget,
)
from pants.backend.typescript.target_types import (
    TypeScriptSourcesGeneratorTarget,
    TypeScriptTestsGeneratorTarget,
    TypeScriptTestTarget,
)
from pants.build_graph.address import Address
from pants.core.goals.test import TestResult, get_filtered_environment
from pants.engine.rules import QueryRule
from pants.engine.target import Target
from pants.testutil.rule_runner import RuleRunner

ATTEMPTS_DEFAULT_OPTION = 2


@pytest.fixture(params=["npm", "pnpm", "yarn"])
def package_manager(request) -> str:
    return cast(str, request.param)


def _new_rule_runner() -> RuleRunner:
    return RuleRunner(
        rules=[
            *test.rules(),
            get_filtered_environment,
            QueryRule(TestResult, [JSTestRequest.Batch]),
        ],
        target_types=[
            PackageJsonTarget,
            JSSourcesGeneratorTarget,
            JSTestsGeneratorTarget,
            JSTestTarget,
            TypeScriptSourcesGeneratorTarget,
            TypeScriptTestsGeneratorTarget,
            TypeScriptTestTarget,
            TSXSourcesGeneratorTarget,
            TSXTestsGeneratorTarget,
            TSXTestTarget,
        ],
        objects=dict(package_json.build_file_aliases().objects),
    )


@pytest.fixture(scope="module")
def reusable_rule_runner() -> RuleRunner:
    return _new_rule_runner()


@pytest.fixture
def rule_runner(package_manager: str, reusable_rule_runner: RuleRunner) -> RuleRunner:
    # Retain downloaded tools once per suite. Every test starts with an empty
    # project and a fresh engine session, including after coverage/report options.
    root = Path(reusable_rule_runner.build_root)
    removed = {""}
    for path in root.iterdir():
        if path.name in (".pants.d", "BUILDROOT"):
            continue
        removed.add(path.name)
        if path.is_dir() and not path.is_symlink():
            removed.update(str(child.relative_to(root)) for child in path.rglob("*"))
            shutil.rmtree(path)
        else:
            path.unlink()
    reusable_rule_runner.scheduler.invalidate_files(removed)
    reusable_rule_runner.set_options(
        [
            f"--nodejs-package-manager={package_manager}",
            f"--test-attempts-default={ATTEMPTS_DEFAULT_OPTION}",
        ],
        env_inherit={"PATH"},
    )
    return reusable_rule_runner


@pytest.fixture
def jest_dev_dependencies() -> dict[str, str]:
    pkg = json.loads(
        (Path(__file__).parent / "test_resources/jest_project/package.json").read_text()
    )
    return cast(dict[str, str], pkg["devDependencies"])


def make_source_to_test(passing: bool = True):
    operation = "+" if passing else "-"

    return textwrap.dedent(
        f"""\
        export function add(x, y) {{
          return x {operation} y
        }}
        """
    )


def given_package_json(
    *,
    test_script: dict[str, str],
    dev_dependencies: dict[str, str],
    **kwargs,
) -> str:
    return json.dumps(
        {
            "name": "pkg",
            "version": "0.0.1",
            "type": "module",
            "scripts": {**test_script},
            "devDependencies": dev_dependencies,
            "main": "./src/index.mjs",
            **kwargs,
        }
    )


@pytest.mark.platform_specific_behavior
@pytest.mark.parametrize(
    "test_script, package_json_target",
    [
        pytest.param(
            {"test": "NODE_OPTIONS=--experimental-vm-modules jest"}, "package_json()", id="default"
        ),
        pytest.param(
            {"jest-test": "NODE_OPTIONS=--experimental-vm-modules jest"},
            textwrap.dedent(
                """\
                package_json(scripts=[node_test_script(entry_point="jest-test")])
                """
            ),
            id="custom_test_script",
        ),
    ],
)
@pytest.mark.parametrize("passing", [True, False])
def test_jest_tests_are_successful(
    rule_runner: RuleRunner,
    test_script: dict[str, str],
    package_json_target: str,
    passing: bool,
    package_manager: str,
    jest_dev_dependencies: dict[str, str],
) -> None:
    test_files = load_js_test_project("jest_project", package_manager=package_manager)
    test_files["jest_project/BUILD"] = package_json_target
    test_files["jest_project/package.json"] = given_package_json(
        test_script=test_script,
        dev_dependencies=jest_dev_dependencies,
    )
    test_files["jest_project/src/index.mjs"] = make_source_to_test(passing)

    rule_runner.write_files(test_files)

    tgt = rule_runner.get_target(
        Address("jest_project/src/tests", relative_file_path="index.test.js")
    )
    package = rule_runner.get_target(Address("jest_project", generated_name="pkg"))
    result = rule_runner.request(TestResult, [given_request_for(tgt, package=package)])
    if passing:
        assert b"Test Suites: 1 passed, 1 total" in result.stderr_bytes
        assert result.exit_code == 0
    else:
        assert result.exit_code == 1
        assert len(result.process_results) == ATTEMPTS_DEFAULT_OPTION


def test_batched_jest_tests_are_successful(
    rule_runner: RuleRunner,
    package_manager: str,
) -> None:
    test_files = load_js_test_project("jest_project", package_manager=package_manager)
    test_files["jest_project/src/tests/BUILD"] = (
        "javascript_tests(name='tests', batch_compatibility_tag='default')"
    )
    test_files["jest_project/src/tests/another.test.js"] = textwrap.dedent(
        """\
        /**
         * @jest-environment node
         */

        import { expect } from "@jest/globals"

        import { add } from "../index.mjs"

        test('adds 2 + 3 to equal 5', () => {
            expect(add(2, 3)).toBe(5);
        });
        """
    )

    rule_runner.write_files(test_files)

    tgt_1 = rule_runner.get_target(
        Address("jest_project/src/tests", relative_file_path="index.test.js")
    )
    tgt_2 = rule_runner.get_target(
        Address("jest_project/src/tests", relative_file_path="another.test.js")
    )
    package = rule_runner.get_target(Address("jest_project", generated_name="pkg"))
    result = rule_runner.request(TestResult, [given_request_for(tgt_1, tgt_2, package=package)])
    assert b"Test Suites: 2 passed, 2 total" in result.stderr_bytes
    assert result.exit_code == 0


def test_jest_tests_import_typescript_file(
    rule_runner: RuleRunner,
    package_manager: str,
    jest_dev_dependencies: dict[str, str],
) -> None:
    test_files = load_js_test_project("jest_project", package_manager=package_manager)
    test_files["jest_project/package.json"] = given_package_json(
        test_script={"test": "NODE_OPTIONS=--experimental-vm-modules jest"},
        dev_dependencies=jest_dev_dependencies,
        jest={
            "extensionsToTreatAsEsm": [".ts"],
        },
    )
    test_files["jest_project/src/BUILD"] = "typescript_sources()"
    test_files["jest_project/src/index.ts"] = make_source_to_test()
    test_files["jest_project/src/tests/BUILD"] = (
        "javascript_tests(name='tests', batch_compatibility_tag='default')"
    )
    test_files["jest_project/src/tests/index.test.js"] = textwrap.dedent(
        """\
        /**
         * @jest-environment node
         */

        import { expect } from "@jest/globals"

        import { add } from "../index.ts"

        test('adds 1 + 2 to equal 3', () => {
            expect(add(1, 2)).toBe(3);
        });
        """
    )

    rule_runner.write_files(test_files)

    tgt_1 = rule_runner.get_target(
        Address("jest_project/src/tests", relative_file_path="index.test.js")
    )
    package = rule_runner.get_target(Address("jest_project", generated_name="pkg"))
    result = rule_runner.request(TestResult, [given_request_for(tgt_1, package=package)])
    assert b"Test Suites: 1 passed, 1 total" in result.stderr_bytes
    assert result.exit_code == 0


@pytest.mark.parametrize("passing", [True, False])
def test_mocha_tests(
    passing: bool,
    package_manager: str,
    rule_runner: RuleRunner,
) -> None:
    test_files = load_js_test_project("mocha_project", package_manager=package_manager)
    test_files["mocha_project/src/index.mjs"] = make_source_to_test(passing)

    rule_runner.write_files(test_files)

    tgt = rule_runner.get_target(
        Address("mocha_project/src/tests", relative_file_path="index.test.mjs")
    )
    package = rule_runner.get_target(Address("mocha_project", generated_name="pkg"))
    result = rule_runner.request(TestResult, [given_request_for(tgt, package=package)])
    if passing:
        assert b"1 passing" in result.stdout_bytes
        assert result.exit_code == 0
    else:
        assert result.exit_code == 1
        assert len(result.process_results) == ATTEMPTS_DEFAULT_OPTION


def test_jest_test_with_coverage_reporting(
    package_manager: str,
    rule_runner: RuleRunner,
) -> None:
    rule_runner.set_options(
        args=[f"--nodejs-package-manager={package_manager}", "--test-use-coverage", "True"],
        env_inherit={"PATH"},
    )

    test_files = load_js_test_project("jest_project", package_manager=package_manager)
    test_files["jest_project/BUILD"] = textwrap.dedent(
        """\
        package_json(
            scripts=[
                node_test_script(
                    coverage_args=['--coverage', '--coverage-directory=.coverage/'],
                    coverage_output_files=['.coverage/clover.xml'],
                )
            ],
        )
        """
    )

    rule_runner.write_files(test_files)

    tgt = rule_runner.get_target(
        Address("jest_project/src/tests", relative_file_path="index.test.js")
    )
    package = rule_runner.get_target(Address("jest_project", generated_name="pkg"))
    result = rule_runner.request(TestResult, [given_request_for(tgt, package=package)])
    assert result.coverage_data

    rule_runner.write_digest(cast(JSCoverageData, result.coverage_data).snapshot.digest)
    assert Path(rule_runner.build_root, ".coverage/clover.xml").exists()


def given_request_for(*js_test: Target, package: Target) -> JSTestRequest.Batch:
    return JSTestRequest.Batch(
        "",
        tuple(JSTestFieldSet.create(tgt) for tgt in js_test),
        TestMetadata(tuple(), package),
    )


def test_typescript_test_files(
    rule_runner: RuleRunner,
    package_manager: str,
    jest_dev_dependencies: dict[str, str],
) -> None:
    test_files = load_js_test_project("jest_project", package_manager=package_manager)
    test_files["jest_project/package.json"] = given_package_json(
        test_script={"test": "jest"},
        dev_dependencies=jest_dev_dependencies,
        jest={
            "preset": "ts-jest",
        },
    )
    test_files["jest_project/src/BUILD"] = "typescript_sources()"
    test_files["jest_project/src/index.ts"] = textwrap.dedent(
        """\
        export function add(x: number, y: number): number {
          return x + y;
        }
        """
    )
    test_files["jest_project/src/tests/BUILD"] = "typescript_tests(name='tests')"
    test_files["jest_project/src/tests/index.test.ts"] = textwrap.dedent(
        """\
        import { add } from '../index';

        test('adds 1 + 2 to equal 3', () => {
            expect(add(1, 2)).toBe(3);
        });
        """
    )

    rule_runner.write_files(test_files)

    tgt = rule_runner.get_target(
        Address("jest_project/src/tests", relative_file_path="index.test.ts")
    )
    package = rule_runner.get_target(Address("jest_project", generated_name="pkg"))
    result = rule_runner.request(TestResult, [given_request_for(tgt, package=package)])
    assert b"Test Suites: 1 passed, 1 total" in result.stderr_bytes
    assert result.exit_code == 0


def test_tsx_test_files(
    rule_runner: RuleRunner,
    package_manager: str,
    jest_dev_dependencies: dict[str, str],
) -> None:
    test_files = load_js_test_project("jest_project", package_manager=package_manager)
    test_files["jest_project/package.json"] = given_package_json(
        test_script={"test": "jest"},
        dev_dependencies=jest_dev_dependencies,
        jest={"preset": "ts-jest", "globals": {"ts-jest": {"tsconfig": {"jsx": "react"}}}},
    )
    test_files["jest_project/tsconfig.json"] = json.dumps({"compilerOptions": {"jsx": "react"}})
    test_files["jest_project/src/BUILD"] = "tsx_sources()"
    test_files["jest_project/src/index.tsx"] = textwrap.dedent(
        """\
        export function add(x: number, y: number): number {
          return x + y;
        }
        """
    )
    test_files["jest_project/src/tests/BUILD"] = "tsx_tests(name='tests')"
    test_files["jest_project/src/tests/index.test.tsx"] = textwrap.dedent(
        """\
        import { add } from '../index';

        test('adds 1 + 2 to equal 3', () => {
            expect(add(1, 2)).toBe(3);
        });
        """
    )

    rule_runner.write_files(test_files)

    tgt = rule_runner.get_target(
        Address("jest_project/src/tests", relative_file_path="index.test.tsx")
    )
    package = rule_runner.get_target(Address("jest_project", generated_name="pkg"))
    result = rule_runner.request(TestResult, [given_request_for(tgt, package=package)])
    assert b"Test Suites: 1 passed, 1 total" in result.stderr_bytes
    assert result.exit_code == 0


@pytest.mark.parametrize("package_manager", ["pnpm"])
@pytest.mark.parametrize("package_dir", ["", "project", "project/packages/browser"])
@pytest.mark.parametrize("report", [False, True])
@pytest.mark.parametrize("passing", [False, True])
@pytest.mark.parametrize("coverage", [False, True])
def test_test_reports_preserve_nested_outputs(
    package_dir: str,
    report: bool,
    passing: bool,
    coverage: bool,
    rule_runner: RuleRunner,
) -> None:
    runner = rule_runner
    runner.set_options(
        [
            "--nodejs-package-manager=pnpm",
            "--nodejs-package-managers={'pnpm': '9.15.4'}",
            f"--test-report={report}",
            f"--test-use-coverage={coverage}",
        ],
        env_inherit={"PATH"},
    )
    prefix = f"{package_dir}/" if package_dir else ""
    workspace = package_dir.endswith("/packages/browser")
    project_prefix = "project/" if workspace else prefix
    files = {
        f"{prefix}BUILD": textwrap.dedent(
            """\
            package_json(name='package', scripts=[node_test_script(
                report_args=['--reports'],
                report_output_files=['result.xml'],
                report_output_directories=['evidence', 'absent'],
                coverage_args=['--coverage'],
                coverage_output_files=['coverage.json'],
            )])
            javascript_tests(name='tests')
            """
        ),
        f"{prefix}package.json": json.dumps(
            {"name": "browser", "version": "1.0.0", "scripts": {"test": "node"}}
        ),
        f"{project_prefix}pnpm-lock.yaml": "lockfileVersion: '9.0'\nsettings:\n"
        "  autoInstallPeers: true\n  excludeLinksFromLockfile: false\n"
        "importers:\n  .: {}\n" + ("  packages/browser: {}\n" if workspace else ""),
        f"{prefix}browser.test.js": """const fs = require('node:fs');
        if (process.argv.includes('--coverage')) fs.writeFileSync('coverage.json', '{}');
        if (process.argv.includes('--reports')) {
            fs.mkdirSync('evidence/nested', { recursive: true });
            fs.writeFileSync('result.xml', '<testsuite/>');
            fs.writeFileSync('evidence/nested/trace.zip', Buffer.from([0, 80, 75, 255]));
            fs.writeFileSync('evidence/nested/screenshot.png', Buffer.from([137, 80, 78, 71]));
        }
        console.log('reports=' + process.argv.includes('--reports'));
        process.exit(PASSING ? 0 : 1);
        """.replace("PASSING", str(passing).lower()),
    }
    if workspace:
        files.update(
            {
                "project/BUILD": "package_json()",
                "project/package.json": json.dumps(
                    {"name": "root", "version": "1.0.0", "workspaces": ["packages/*"]}
                ),
                "project/pnpm-workspace.yaml": "packages:\n  - packages/*\n",
            }
        )
    runner.write_files(files)
    target = runner.get_target(
        Address(package_dir, target_name="tests", relative_file_path="browser.test.js")
    )
    package = runner.get_target(
        Address(package_dir, target_name="package", generated_name="browser")
    )
    result = runner.request(TestResult, [given_request_for(target, package=package)])
    assert result.exit_code == (0 if passing else 1), result.stdout_bytes + result.stderr_bytes
    assert f"reports={str(report).lower()}".encode() in result.stdout_bytes
    if coverage:
        assert result.coverage_data
        coverage_path = "packages/browser/coverage.json" if workspace else "coverage.json"
        assert cast(JSCoverageData, result.coverage_data).snapshot.files == (coverage_path,)
    else:
        assert result.coverage_data is None
    if report:
        assert result.xml_results
        runner.write_digest(result.xml_results.digest)
        output = Path(runner.build_root, result.path_safe_description)
        assert (output / "result.xml").read_bytes() == b"<testsuite/>"
        assert (output / "evidence/nested/trace.zip").read_bytes() == bytes([0, 80, 75, 255])
        assert (output / "evidence/nested/screenshot.png").read_bytes() == bytes([137, 80, 78, 71])
        assert len(result.xml_results.files) == 3
    else:
        assert result.xml_results is None
