# Copyright 2023 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).
from __future__ import annotations

from pathlib import Path

import pytest

from pants.backend.tsx.goals import tailor as tsx_tailor
from pants.backend.tsx.target_types import TSXSourcesGeneratorTarget, TSXTestsGeneratorTarget
from pants.backend.typescript.goals import tailor
from pants.backend.typescript.goals.tailor import PutativeTypeScriptTargetsRequest
from pants.backend.typescript.target_types import (
    TypeScriptSourceField,
    TypeScriptSourcesGeneratorTarget,
    TypeScriptTestsGeneratorTarget,
)
from pants.core.goals.tailor import (
    AllOwnedSources,
    PutativeTarget,
    PutativeTargets,
    TailorGoal,
)
from pants.core.goals.tailor import (
    rules as core_tailor_rules,
)
from pants.core.target_types import FilesGeneratorTarget, ResourcesGeneratorTarget
from pants.core.util_rules import source_files
from pants.core.util_rules.source_files import ClassifiedSources
from pants.engine.internals.build_files import extract_build_file_options
from pants.engine.rules import QueryRule
from pants.engine.target import AllTargets
from pants.testutil.rule_runner import RuleRunner


@pytest.mark.parametrize("asset_type", ["files", "resources"])
@pytest.mark.parametrize("extension", ["ts", "tsx"])
def test_asset_owners_keep_data_out_of_typescript_tailor(asset_type: str, extension: str) -> None:
    runner = RuleRunner(
        rules=[
            *core_tailor_rules(),
            *source_files.rules(),
            *tailor.rules(),
            *tsx_tailor.rules(),
            extract_build_file_options,
        ],
        target_types=[
            FilesGeneratorTarget,
            ResourcesGeneratorTarget,
            TypeScriptSourcesGeneratorTarget,
            TypeScriptTestsGeneratorTarget,
            TSXSourcesGeneratorTarget,
            TSXTestsGeneratorTarget,
        ],
    )
    sources_type = "typescript_sources" if extension == "ts" else "tsx_sources"
    tests_type = "typescript_tests" if extension == "ts" else "tsx_tests"
    audit = f'{asset_type}(name="audit", sources=["**/*.{extension}"])\n'
    runner.write_files(
        {
            "src/BUILD": audit,
            "src/existing/BUILD": f"{sources_type}()\n{tests_type}(name='tests')\n",
            f"src/existing/owned.{extension}": "",
            f"src/existing/owned.test.{extension}": "",
            f"src/data/input.{extension}": "",
            f"unowned/source.{extension}": "",
            f"unowned/broken.test.{extension}": 'import {\nimport { missing } from "./source";\n',
        }
    )
    before = Path(runner.build_root, "src/existing/BUILD").read_text()
    result = runner.run_goal_rule(TailorGoal, args=["::"])
    assert result.exit_code == 0
    assert not Path(runner.build_root, "src/data/BUILD").exists()
    generated = Path(runner.build_root, "unowned/BUILD")
    assert generated.is_file(), "Unowned TypeScript must still get compiler and test owners"
    assert sources_type + "(" in generated.read_text()
    assert tests_type + "(" in generated.read_text()
    assert Path(runner.build_root, "src/BUILD").read_text() == audit
    assert Path(runner.build_root, "src/existing/BUILD").read_text() == before
    assert runner.run_goal_rule(TailorGoal, args=["--check", "::"]).exit_code == 0


@pytest.mark.parametrize("asset_type", ["files", "resources"])
def test_data_patterns_do_not_gain_compiler_owners(asset_type: str) -> None:
    runner = RuleRunner(
        rules=[
            *core_tailor_rules(),
            *source_files.rules(),
            *tailor.rules(),
            extract_build_file_options,
            QueryRule(AllTargets, ()),
        ],
        target_types=[
            FilesGeneratorTarget,
            ResourcesGeneratorTarget,
            TypeScriptSourcesGeneratorTarget,
            TypeScriptTestsGeneratorTarget,
        ],
    )
    runner.write_files(
        {
            "ci/BUILD": f'{asset_type}(sources=["vitest.*.ts"])',
            "ci/vitest.runtime.config.ts": 'import config from "./engine-only.config";',
            "ci/vitest.corpus.config.ts": 'import config from "./engine-only.config";',
            "ci/ordinary.ts": "",
            "packages/BUILD": f'{asset_type}(sources=["*/app/index.ts", "*/plugin/index.ts"])',
            "packages/example/app/index.ts": 'export * from "@library/app";',
            "packages/example/plugin/index.ts": 'export * from "@library/plugin";',
        }
    )
    before = {
        path.relative_to(runner.build_root): path.read_text()
        for path in Path(runner.build_root).rglob("BUILD")
    }
    result = runner.run_goal_rule(TailorGoal, args=["::"])
    assert result.exit_code == 0
    after = {
        path.relative_to(runner.build_root): path.read_text()
        for path in Path(runner.build_root).rglob("BUILD")
    }
    assert after.keys() == before.keys(), "Data-only packages must not acquire BUILD files"
    assert after[Path("packages/BUILD")] == before[Path("packages/BUILD")]
    assert "typescript_sources(" in after[Path("ci/BUILD")]
    assert "ordinary.ts" in after[Path("ci/BUILD")]
    assert runner.run_goal_rule(TailorGoal, args=["--check", "::"]).exit_code == 0

    compiler_sources = {
        target[TypeScriptSourceField].file_path
        for target in runner.request(AllTargets, [])
        if target.has_field(TypeScriptSourceField)
    }
    assert compiler_sources == {"ci/ordinary.ts"}


@pytest.fixture
def rule_runner() -> RuleRunner:
    return RuleRunner(
        rules=[
            *tailor.rules(),
            QueryRule(PutativeTargets, (PutativeTypeScriptTargetsRequest, AllOwnedSources)),
        ],
        target_types=[TypeScriptSourcesGeneratorTarget],
    )


@pytest.mark.parametrize(
    "files,putative_map",
    [
        pytest.param(
            {
                "src/owned/BUILD": "typescript_sources()\n",
                "src/owned/OwnedFile.ts": "",
                "src/unowned/UnownedFile1.ts": "",
                "src/unowned/UnownedFile2.ts": "",
                "src/unowned/UnownedFile3.ts": "",
            },
            [
                ClassifiedSources(
                    TypeScriptSourcesGeneratorTarget,
                    ["UnownedFile1.ts", "UnownedFile2.ts", "UnownedFile3.ts"],
                )
            ],
            id="only_typescript_sources",
        ),
        pytest.param(
            {
                "src/owned/BUILD": "typescript_sources()\n",
                "src/owned/OwnedFile.ts": "",
                "src/unowned/UnownedFile1.test.ts": "",
                "src/unowned/UnownedFile2.test.ts": "",
                "src/unowned/UnownedFile3.test.ts": "",
            },
            [
                ClassifiedSources(
                    TypeScriptTestsGeneratorTarget,
                    ["UnownedFile1.test.ts", "UnownedFile2.test.ts", "UnownedFile3.test.ts"],
                    "tests",
                )
            ],
            id="only_typescript_tests",
        ),
        pytest.param(
            {
                "src/owned/BUILD": "typescript_sources()\n",
                "src/owned/OwnedFile.ts": "",
                "src/unowned/UnownedFile1.ts": "",
                "src/unowned/UnownedFile1.test.ts": "",
            },
            [
                ClassifiedSources(
                    TypeScriptTestsGeneratorTarget, ["UnownedFile1.test.ts"], "tests"
                ),
                ClassifiedSources(TypeScriptSourcesGeneratorTarget, ["UnownedFile1.ts"]),
            ],
            id="both_tests_and_source",
        ),
    ],
)
def test_find_putative_ts_targets(
    rule_runner: RuleRunner, files: dict, putative_map: list[ClassifiedSources]
) -> None:
    rule_runner.write_files(files)
    putative_targets = rule_runner.request(
        PutativeTargets,
        [
            PutativeTypeScriptTargetsRequest(("src/owned", "src/unowned")),
            AllOwnedSources(["src/owned/OwnedFile.ts"]),
        ],
    )
    expected_targets = PutativeTargets(
        [
            PutativeTarget.for_target_type(
                source_class.target_type, "src/unowned", source_class.name, source_class.files
            )
            for source_class in putative_map
        ]
    )
    assert putative_targets == expected_targets


@pytest.mark.parametrize(
    "files,putative_map",
    [
        pytest.param(
            {
                "src/owned/BUILD": "typescript_sources()\n",
                "src/owned/OwnedFile.ts": "",
                # sources have been tailored before; now need to tailor tests target
                "src/partially_unowned/BUILD": "typescript_sources()\n",
                "src/partially_unowned/OwnedFile.ts": "",
                "src/partially_unowned/UnownedFile.test.ts": "",
            },
            [
                ClassifiedSources(TypeScriptTestsGeneratorTarget, ["UnownedFile.test.ts"], "tests"),
            ],
            id="source_tailored_but_tests_are_not",
        ),
    ],
)
def test_find_putative_ts_targets_partially_owned(
    rule_runner: RuleRunner, files: dict, putative_map: list[ClassifiedSources]
) -> None:
    """Check that if `typescript_sources` target exist owning all `*.ts` files, the `.test.ts` files
    can still be tailored."""
    rule_runner.write_files(files)
    putative_targets = rule_runner.request(
        PutativeTargets,
        [
            PutativeTypeScriptTargetsRequest(("src/owned", "src/partially_unowned")),
            AllOwnedSources(["src/owned/OwnedFile.ts", "src/partially_unowned/OwnedFile.ts"]),
        ],
    )
    expected_targets = PutativeTargets(
        [
            PutativeTarget.for_target_type(
                source_class.target_type,
                "src/partially_unowned",
                source_class.name,
                source_class.files,
            )
            for source_class in putative_map
        ]
    )
    assert putative_targets == expected_targets
