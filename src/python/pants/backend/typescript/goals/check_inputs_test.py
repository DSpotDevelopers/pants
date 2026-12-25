# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any
from unittest.mock import patch

import pytest

from pants.backend.javascript.subsystems.nodejs_tool import prepare_tool_process
from pants.backend.typescript.goals import check
from pants.backend.typescript.goals.check import TypeScriptCheckFieldSet, TypeScriptCheckRequest
from pants.backend.typescript.goals.check_test_utils import (
    RuleRunnerWithProjectAndPackageManager,
    _create_rule_runner,
    _load_project_test_files,
)
from pants.build_graph.address import Address
from pants.core.goals.check import CheckResult, CheckResults
from pants.engine.fs import CreateDigest, Digest, DigestEntries, FileContent, Snapshot, SymlinkEntry
from pants.engine.internals.native_engine import MergeDigests
from pants.engine.intrinsics import (
    create_digest,
    digest_to_snapshot,
    execute_process,
    merge_digests,
)
from pants.engine.process import FallibleProcessResult, Process


@pytest.mark.parametrize("project_root", ["", "app"])
def test_reference_discovery_selects_the_same_programs_in_one_process(project_root: str) -> None:
    runner = _create_rule_runner("pnpm")
    basic = _load_project_test_files("basic_project")
    prefix = f"{project_root}/" if project_root else ""
    files = {
        prefix + "package.json": basic["basic_project/package.json"],
        prefix + "pnpm-lock.yaml": basic["basic_project/pnpm-lock.yaml"],
        prefix + "BUILD": ("package_json()" if project_root else "package_json(name='workspace')")
        + "\nfile(name='base', source='base.json')",
        prefix + "src/BUILD": f"typescript_sources(dependencies=['//{project_root}:base'])",
        prefix + "base.json": '{"files":["src/file-1.ts"]}',
        prefix + "configs/BUILD": "\n".join(
            f"file(name='program-{i}', source='program-{i}.json', "
            f"dependencies=['//{project_root}:base'])"
            for i in range(2)
        ),
        prefix + "tsconfig.json": json.dumps(
            {
                "files": [],
                "references": [{"path": f"configs/program-{i}.json"} for i in range(27)],
            }
        ),
    }
    for i in range(27):
        config: dict[str, Any] = {
            "compilerOptions": {"composite": True, "outDir": f"dist/{i}", "rootDir": "../src"},
            "files": [f"../src/file-{i}.ts"],
        }
        if i == 0:
            del config["files"]
            config.update(
                include=["../src/file-*.ts"], exclude=[f"../src/file-{j}.ts" for j in range(1, 27)]
            )
            config["references"] = [{"path": "./program-1.json"}]
        if i == 1:
            del config["files"]
            config["extends"] = "../base.json"
        files[prefix + f"configs/program-{i}.json"] = json.dumps(config)
        files[prefix + f"src/file-{i}.ts"] = f"export const value = {i};"
    runner.write_files(files)
    target = runner.get_target(Address(prefix + "src", relative_file_path="file-0.ts"))
    executions: list[Process] = []
    selections: list[check.TypeScriptPrograms | CheckResult] = []
    execute = execute_process
    select = check._select_tsconfig_programs

    async def capture_execution(process: Process, **kwargs: Any) -> FallibleProcessResult:
        executions.append(process)
        result = await execute(process, **kwargs)
        if not project_root and check._DISCOVER_PROGRAMS in process.argv and not result.exit_code:
            # Independent CLI oracle: the production call above must discover the
            # entire graph once, with byte-identical file lists to every old query.
            programs = json.loads(result.stdout)
            prefix = process.argv[: process.argv.index("node")]
            for config, program in programs.items():
                serial = await execute(
                    replace(process, argv=(*prefix, "tsc", "--showConfig", "--project", config)),
                    **kwargs,
                )
                assert serial.exit_code == 0, serial.stdout + serial.stderr
                assert (
                    json.dumps(program.get("files", [])).encode()
                    == json.dumps(json.loads(serial.stdout).get("files", [])).encode()
                )
        return result

    async def capture_selection(*args: Any, **kwargs: Any) -> Any:
        selection = await select(*args, **kwargs)
        selections.append(selection)
        return selection

    with (
        patch.object(check, "execute_process", capture_execution),
        patch.object(check, "_select_tsconfig_programs", capture_selection),
    ):
        result = runner.request(
            CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
        ).results[0]
    assert result.exit_code == 0, result.stdout + result.stderr
    assert selections == [
        check.TypeScriptPrograms(
            ("configs/program-0.json",),
            frozenset({prefix + "src/file-0.ts", prefix + "src/file-1.ts"}),
            (prefix + "configs/program-1.json", prefix + "configs/program-0.json"),
        )
    ]
    execution_count = len(executions)
    assert execution_count == 2, "discover the 28 configs once, then compile the selected closure"


@pytest.mark.parametrize("missing", [False, True])
def test_reference_discovery_retains_configuration_errors(missing: bool) -> None:
    runner = _create_rule_runner("pnpm")
    files = _load_project_test_files("basic_project")
    files["basic_project/tsconfig.json"] = json.dumps(
        {"files": [], "references": [{"path": "configs/program.json"}]}
    )
    if not missing:
        files["basic_project/configs/program.json"] = json.dumps(
            {"files": ["../src/index.ts"], "compilerOptions": {"unknownOption": True}}
        )
    runner.write_files(files)
    target = runner.get_target(
        Address("basic_project/src", target_name="ts_sources", relative_file_path="index.ts")
    )
    result = runner.request(
        CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
    ).results[0]
    assert result.exit_code != 0
    assert ("TS5083" if missing else "TS5023") in result.stdout + result.stderr


@pytest.mark.parametrize("comment", ["/* valid trailing comma */", "// valid trailing comma\n"])
def test_reference_discovery_retains_commented_arbitrary_references(comment: str) -> None:
    runner = _create_rule_runner("pnpm")
    basic = _load_project_test_files("basic_project")
    runner.write_files(
        {
            "package.json": basic["basic_project/package.json"],
            "pnpm-lock.yaml": basic["basic_project/pnpm-lock.yaml"],
            "BUILD": "package_json(name='workspace')",
            "src/BUILD": "typescript_sources()",
            "src/index.ts": "export const value = 1;",
            "tsconfig.json": '{"files":[],"references":[{"path":"configs/program.json"}]}',
            "configs/program.json": '{"files":[],"references":[{"path":"./leaf.json"}, '
            + comment
            + " ]}",
            "configs/leaf.json": '{"files":["../src/index.ts"],'
            '"compilerOptions":{"outDir":"dist"}}',
        }
    )
    target = runner.get_target(Address("src", relative_file_path="index.ts"))
    executions: list[Process] = []
    execute = execute_process

    async def capture_execution(process: Process, **kwargs: Any) -> FallibleProcessResult:
        executions.append(process)
        return await execute(process, **kwargs)

    with patch.object(check, "execute_process", capture_execution):
        result = runner.request(
            CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
        ).results[0]
    assert result.exit_code == 0, result.stdout + result.stderr
    assert len(executions) == 2, "discover the reference graph once, then compile the leaf"
    discovery, compilation = executions
    assert check._DISCOVER_PROGRAMS in discovery.argv
    assert "configs/leaf.json" in compilation.argv
    assert {"tsconfig.json", "configs/program.json", "configs/leaf.json"}.issubset(
        runner.request(Snapshot, [discovery.input_digest]).files
    )
    assert "src/index.ts" in runner.request(Snapshot, [compilation.input_digest]).files


@pytest.mark.parametrize("broken", [(), ("-library", "tests")])
def test_each_program_compiles_in_its_own_process_after_its_references(
    broken: tuple[str, ...],
) -> None:
    runner = _create_rule_runner("pnpm")
    runner.set_options(
        ["--nodejs-package-manager=pnpm", "--typescript-extra-build-args=['--verbose']"],
        env_inherit={"PATH"},
    )
    basic = _load_project_test_files("basic_project")
    files = {
        "package.json": basic["basic_project/package.json"],
        "pnpm-lock.yaml": basic["basic_project/pnpm-lock.yaml"],
        "BUILD": "package_json(name='workspace')",
        "tsconfig.json": json.dumps(
            {"files": [], "references": [{"path": "tests"}, {"path": "app"}]}
        ),
    }
    # The tests reference the library twice: directly, and through the app. A path that starts
    # with a hyphen is still a program, never a compiler option.
    references = {"-library": (), "app": ("-library",), "tests": ("-library", "app")}
    for program, referenced in references.items():
        value = "'text'" if program in broken else "1"
        files[f"{program}/BUILD"] = "typescript_sources()"
        files[f"{program}/index.ts"] = f"export const value: number = {value};"
        files[f"{program}/tsconfig.json"] = json.dumps(
            {
                "compilerOptions": {"composite": True, "outDir": "dist", "rootDir": "."},
                "files": ["index.ts"],
                "references": [{"path": f"../{path}"} for path in referenced],
            }
        )
    runner.write_files(files)
    result = runner.request(
        CheckResults,
        [
            TypeScriptCheckRequest(
                TypeScriptCheckFieldSet.create(
                    runner.get_target(Address(program, relative_file_path="index.ts"))
                )
                for program in ("tests", "app")
            )
        ],
    ).results[0]
    # The compiler opens every process with the list of its programs.
    processes = result.stdout.split("Projects in this build:")[1:]
    assert len(processes) == len(references), result.stdout + result.stderr
    if broken:
        assert result.exit_code != 0
        for program in broken:
            assert f"{program}/index.ts(1,14): error TS2322" in result.stdout
    else:
        assert result.exit_code == 0, result.stdout + result.stderr
        # Each process compiles one program and reuses what the earlier ones wrote.
        for program, output in zip(references, processes):
            built = [line for line in output.splitlines() if "Building project '" in line]
            assert len(built) == 1, output
            assert f"{program}/tsconfig.json'" in built[0], output


def test_discovery_does_not_snapshot_cyclic_installed_workspace_links() -> None:
    runner = _create_rule_runner("pnpm")
    runner.write_files(_load_project_test_files("basic_project"))
    target = runner.get_target(
        Address("basic_project/src", target_name="ts_sources", relative_file_path="index.ts")
    )
    links = {
        SymlinkEntry("basic_project/first/node_modules/@test/second", "../../../second"),
        SymlinkEntry("basic_project/second/node_modules/@test/first", "../../../first"),
    }
    installed: set[Digest] = set()
    executions: list[Process] = []
    prepare = prepare_tool_process
    execute = execute_process

    async def install_links(*args: Any, **kwargs: Any) -> Process:
        process = await prepare(*args, **kwargs)
        workspace = await create_digest(
            CreateDigest(
                [
                    FileContent("basic_project/first/package.json", b'{"name":"@test/first"}'),
                    FileContent("basic_project/second/package.json", b'{"name":"@test/second"}'),
                    *links,
                ]
            )
        )
        digest = await merge_digests(MergeDigests([process.input_digest, workspace]))
        installed.add(digest)
        return replace(process, input_digest=digest)

    async def source_inventory(digest: Digest) -> Snapshot:
        # Refuse before walking the cycle, so the red control cannot exhaust its host.
        assert digest not in installed, "discovery snapshots the installed workspace cycle"
        return await digest_to_snapshot(digest)

    async def capture_execution(process: Process, **kwargs: Any) -> FallibleProcessResult:
        executions.append(process)
        return await execute(process, **kwargs)

    with (
        patch.object(check, "prepare_tool_process", install_links),
        patch.object(check, "digest_to_snapshot", source_inventory, create=True),
        patch.object(check, "execute_process", capture_execution),
    ):
        results = runner.request(
            CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
        )
    assert len(executions) == 2
    assert check._DISCOVER_PROGRAMS in executions[0].argv
    assert "--build" in executions[1].argv
    for process in executions:
        entries = runner.request(DigestEntries, [process.input_digest])
        assert links.issubset(entries), "compiler process lost the installed workspace links"
    assert len(results.results) == 1
    result = results.results[0]
    assert result.exit_code == 0, result.stdout + result.stderr


def test_the_package_store_is_linked_into_each_typescript_process_not_written_into_it() -> None:
    runner = _create_rule_runner("pnpm")
    runner.write_files(_load_project_test_files("basic_project"))
    target = runner.get_target(
        Address("basic_project/src", target_name="ts_sources", relative_file_path="index.ts")
    )
    executions: list[Process] = []
    execute = execute_process

    async def capture_execution(process: Process, **kwargs: Any) -> FallibleProcessResult:
        executions.append(process)
        return await execute(process, **kwargs)

    with patch.object(check, "execute_process", capture_execution):
        results = runner.request(
            CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
        )
    store = "basic_project/node_modules/.pnpm"
    assert [(check._DISCOVER_PROGRAMS in p.argv, "--build" in p.argv) for p in executions] == [
        (True, False),
        (False, True),
    ]
    for process in executions:
        assert store in process.immutable_input_digests, process.description
        written = runner.request(Snapshot, [process.input_digest]).files
        assert not [path for path in written if path.startswith(store + "/")], process.description
        linked = runner.request(Snapshot, [process.immutable_input_digests[store]]).files
        assert any(path.endswith("/package.json") for path in linked), process.description
    # tsc resolved react's types through the linked store
    assert len(results.results) == 1
    result = results.results[0]
    assert result.exit_code == 0, result.stdout + result.stderr


def test_compiler_digest_excludes_unrelated_declared_assets() -> None:
    runner = _create_rule_runner("pnpm")
    files = _load_project_test_files("basic_project")
    unrelated = {
        "basic_project/misc/unrelated.whl": "x" * (1024 * 1024),
        "basic_project/misc/unrelated.json": '{"unrelated":true}',
        "basic_project/misc/unrelated.d.ts": "declare const unrelated: number;\n",
    }
    files.update(unrelated)
    files["basic_project/misc/BUILD"] = (
        "file(name='wheel', source='unrelated.whl')\n"
        "resource(name='json', source='unrelated.json')\n"
        "file(name='types', source='unrelated.d.ts')\n"
    )
    runner.write_files(files)
    target = runner.get_target(
        Address("basic_project/src", target_name="ts_sources", relative_file_path="index.ts")
    )
    original = check._prepare_tsc_build_process
    processes: list[Process] = []

    async def capture(*args: Any, **kwargs: Any) -> Process:
        process = await original(*args, **kwargs)
        processes.append(process)
        return process

    with patch.object(check, "_prepare_tsc_build_process", capture):
        results = runner.request(
            CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
        )
    assert len(results.results) == 1
    result = results.results[0]
    assert result.exit_code == 0, result.stdout + result.stderr
    assert len(processes) == 1
    snapshot = runner.request(Snapshot, [processes[0].input_digest])
    unexpected = set(unrelated).intersection(snapshot.files)
    assert not unexpected, f"unrelated compiler inputs: {sorted(unexpected)}"
    assert "basic_project/src/index.ts" in snapshot.files


JS_TYPE_ERROR_FILE_NUMBER_TO_STRING = (
    'let x = "hello";\nx = 42; // Type error: cannot assign number to string\n'
)


@pytest.mark.parametrize("asset_kind", ["json", "declaration"])
def test_compiler_receives_declared_package_export_data(asset_kind: str) -> None:
    runner = _create_rule_runner("pnpm")
    files = _load_project_test_files("basic_project")
    asset = "schema.json" if asset_kind == "json" else "schema.d.ts"
    package = json.loads(files["basic_project/package.json"])
    package["exports"] = {"./schema": f"./{asset}"}
    files["basic_project/package.json"] = json.dumps(package)
    files["basic_project/BUILD"] = (
        f'package_json(dependencies=[":schema"])\nfile(name="schema", source="{asset}")\n'
    )
    if asset_kind == "declaration":
        # Exported data can also have a normal TypeScript source owner.
        files["basic_project/BUILD"] += (
            "typescript_sources(name='exports', sources=['schema.d.ts'])\n"
        )
    config = json.loads(files["basic_project/tsconfig.json"])
    config["compilerOptions"].update(
        module="NodeNext", moduleResolution="NodeNext", rootDir=".", resolveJsonModule=True
    )
    config["include"].append(asset)
    files["basic_project/tsconfig.json"] = json.dumps(config)
    files[f"basic_project/{asset}"] = (
        '{"answer":42}' if asset_kind == "json" else "export declare const answer: number;"
    )
    source = (
        f"import schema from '{package['name']}/schema' with {{type:'json'}};\n"
        "export const answer: number = schema.answer;\n"
        if asset_kind == "json"
        else f"import {{answer as value}} from '{package['name']}/schema';\n"
        "export const answer: number = value;\n"
    )
    files["basic_project/src/index.ts"] = source
    runner.write_files(files)
    target = runner.get_target(
        Address("basic_project/src", target_name="ts_sources", relative_file_path="index.ts")
    )
    request = TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])
    result = runner.request(CheckResults, [request]).results[0]
    assert result.exit_code == 0, result.stdout + result.stderr
    runner.write_files({"basic_project/src/index.ts": source.replace(": number", ": string")})
    result = runner.request(CheckResults, [request]).results[0]
    assert result.exit_code != 0
    assert "TS2322" in result.stdout


def test_setting_typescript_version_emits_warning(
    basic_rule_runner: RuleRunnerWithProjectAndPackageManager, caplog
) -> None:
    rule_runner, test_project, package_manager = basic_rule_runner
    test_files = _load_project_test_files(test_project)
    rule_runner.write_files(test_files)

    rule_runner.set_options(
        [f"--nodejs-package-manager={package_manager}", "--typescript-version=typescript@5.0.0"],
        env_inherit={"PATH"},
    )

    target = rule_runner.get_target(
        Address("basic_project/src", target_name="ts_sources", relative_file_path="index.ts")
    )
    request = TypeScriptCheckRequest(field_sets=(TypeScriptCheckFieldSet.create(target),))
    rule_runner.request(CheckResults, [request])

    assert caplog.records
    assert "You set --typescript-version=typescript@5.0.0" in caplog.text
    assert "This setting is ignored because TypeScript always uses" in caplog.text


def test_check_javascript_enabled_via_tsconfig(
    basic_rule_runner: RuleRunnerWithProjectAndPackageManager,
) -> None:
    rule_runner, test_project, _ = basic_rule_runner
    test_files = _load_project_test_files(test_project)

    tsconfig_content = json.loads(test_files["basic_project/tsconfig.json"])
    tsconfig_content["compilerOptions"]["allowJs"] = True
    tsconfig_content["compilerOptions"]["checkJs"] = True
    test_files["basic_project/tsconfig.json"] = json.dumps(tsconfig_content, indent=2)

    test_files["basic_project/src/error.js"] = JS_TYPE_ERROR_FILE_NUMBER_TO_STRING
    test_files["basic_project/src/BUILD"] = (
        'javascript_sources(name="js_sources")\ntypescript_sources()\n'
    )

    rule_runner.write_files(test_files)

    js_target = rule_runner.get_target(
        Address("basic_project/src", target_name="js_sources", relative_file_path="error.js")
    )
    request = TypeScriptCheckRequest(field_sets=(TypeScriptCheckFieldSet.create(js_target),))
    results = rule_runner.request(CheckResults, [request])

    assert len(results.results) == 1
    assert results.results[0].exit_code != 0
    assert "error.js" in results.results[0].stdout
    assert "Type 'number' is not assignable to type 'string'" in results.results[0].stdout


def test_check_javascript_disabled_via_tsconfig(
    basic_rule_runner: RuleRunnerWithProjectAndPackageManager,
) -> None:
    rule_runner, test_project, _ = basic_rule_runner
    test_files = _load_project_test_files(test_project)

    # Use the same JS file with type error that would be caught if processed
    test_files["basic_project/src/error.js"] = JS_TYPE_ERROR_FILE_NUMBER_TO_STRING
    test_files["basic_project/src/BUILD"] = (
        'javascript_sources(name="js_sources")\ntypescript_sources()\n'
    )

    rule_runner.write_files(test_files)

    js_target = rule_runner.get_target(
        Address("basic_project/src", target_name="js_sources", relative_file_path="error.js")
    )
    request = TypeScriptCheckRequest(field_sets=(TypeScriptCheckFieldSet.create(js_target),))
    results = rule_runner.request(CheckResults, [request])

    assert len(results.results) == 1
    assert results.results[0].exit_code == 0
    assert "error.js" not in results.results[0].stdout


@pytest.mark.parametrize(
    "module_kind", ["javascript", "declaration", "commonjs_declaration", "ambient"]
)
def test_compiler_receives_imported_inputs(module_kind: str) -> None:
    rule_runner = _create_rule_runner("pnpm")
    files = _load_project_test_files("basic_project")
    config = json.loads(files["basic_project/tsconfig.json"])
    config["compilerOptions"].update(allowJs=True, checkJs=False, resolveJsonModule=True)
    files["basic_project/tsconfig.json"] = json.dumps(config)
    if module_kind == "ambient":
        files["basic_project/src/index.ts"] = (
            "import {answer} from 'virtual:answer';\nexport const result: number = answer;\n"
        )
        files["basic_project/src/virtual.d.ts"] = (
            "declare module 'virtual:answer' {export const answer: number;}\n"
        )
        files["basic_project/src/BUILD"] += '\nfile(name="types", source="virtual.d.ts")\n'
    else:
        extension = "cjs" if module_kind == "commonjs_declaration" else "mjs"
        files["basic_project/src/index.ts"] = (
            f"import {{answer}} from './values.{extension}';\nexport const result: number = answer;\n"
        )
        files[f"basic_project/src/values.{extension}"] = "export const answer = 42;\n"
        files["basic_project/src/BUILD"] += '\njavascript_sources(name="js")\n'
        if module_kind in ("declaration", "commonjs_declaration"):
            declaration = "d.cts" if module_kind == "commonjs_declaration" else "d.mts"
            files[f"basic_project/src/values.{extension}"] = (
                "exports.answer = 'runtime';\n"
                if extension == "cjs"
                else "export const answer = 'runtime';\n"
            )
            files[f"basic_project/src/values.{declaration}"] = (
                "export declare const answer: number;\n"
            )
            files["basic_project/src/BUILD"] += (
                f'\nfile(name="types", source="values.{declaration}")\n'
            )
            files["basic_project/src/BUILD"] = files["basic_project/src/BUILD"].replace(
                'typescript_sources(name="ts_sources")',
                'typescript_sources(name="ts_sources", dependencies=[":types"])',
            )
    rule_runner.write_files(files)
    target = rule_runner.get_target(
        Address("basic_project/src", target_name="ts_sources", relative_file_path="index.ts")
    )
    results = rule_runner.request(
        CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
    )
    assert len(results.results) == 1
    result = results.results[0]
    assert result.exit_code == 0, result.stdout + result.stderr


def test_javascript_only_project_does_not_require_a_typescript_compiler() -> None:
    rule_runner = _create_rule_runner("pnpm")
    rule_runner.write_files(
        {
            "BUILD": "package_json(name='workspace')\njavascript_sources(name='js')\n",
            "package.json": '{"name":"javascript-only","private":true}',
            "index.js": "export const answer = 42;\n",
        }
    )
    target = rule_runner.get_target(Address("", target_name="js", relative_file_path="index.js"))
    results = rule_runner.request(
        CheckResults, [TypeScriptCheckRequest([TypeScriptCheckFieldSet.create(target)])]
    )
    assert len(results.results) == 1
    assert results.results[0].exit_code == 0


def test_typescript_check_resolves_member_only_deps(
    pnpm_member_dep_rule_runner: RuleRunnerWithProjectAndPackageManager,
) -> None:
    """Regression test: @types/node is declared only on the member, not the root.

    Pre-fix, tsc ran from the workspace root and couldn't see member/node_modules,
    so it failed with TS2304 (Cannot find name 'process').
    """
    rule_runner, test_project, _ = pnpm_member_dep_rule_runner
    test_files = _load_project_test_files(test_project)
    rule_runner.write_files(test_files)

    target = rule_runner.get_target(
        Address(
            f"{test_project}/member/src",
            target_name="ts_sources",
            relative_file_path="node_types.ts",
        )
    )
    field_set = TypeScriptCheckFieldSet.create(target)
    request = TypeScriptCheckRequest([field_set])
    results = rule_runner.request(CheckResults, [request])

    assert len(results.results) == 1
    result = results.results[0]
    assert result.exit_code == 0, (
        f"TypeScript check failed — member node_modules likely missing from sandbox:\n"
        f"{result.stdout}\n{result.stderr}"
    )
