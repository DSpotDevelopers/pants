# Copyright 2023 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).
from __future__ import annotations

import json
from textwrap import dedent

import pytest

from pants.backend.javascript import package_json
from pants.backend.javascript.dependency_inference.rules import (
    InferJSDependenciesRequest,
    InferNodePackageDependenciesRequest,
    InferStylesheetDependenciesRequest,
    JSSourceInferenceFieldSet,
    NodePackageInferenceFieldSet,
    StylesheetInferenceFieldSet,
)
from pants.backend.javascript.dependency_inference.rules import rules as dependency_inference_rules
from pants.backend.javascript.package_json import AllPackageJson
from pants.backend.javascript.target_types import JSSourcesGeneratorTarget, JSSourceTarget
from pants.backend.jsx.target_types import JSXSourcesGeneratorTarget, JSXSourceTarget
from pants.backend.tsx.target_types import TSXSourcesGeneratorTarget, TSXSourceTarget
from pants.backend.typescript.target_types import (
    TypeScriptSourcesGeneratorTarget,
    TypeScriptSourceTarget,
)
from pants.build_graph.address import Address
from pants.core.target_types import (
    FilesGeneratorTarget,
    FileTarget,
    ResourcesGeneratorTarget,
    ResourceTarget,
)
from pants.core.util_rules.unowned_dependency_behavior import UnownedDependencyError
from pants.engine.internals.graph import Owners, OwnersRequest
from pants.engine.rules import QueryRule
from pants.engine.target import (
    InferredDependencies,
    Target,
    TransitiveTargets,
    TransitiveTargetsRequest,
)
from pants.testutil.rule_runner import RuleRunner, engine_error
from pants.util.logging import LogLevel
from pants.util.ordered_set import FrozenOrderedSet


@pytest.fixture
def rule_runner() -> RuleRunner:
    rule_runner = RuleRunner(
        rules=[
            *dependency_inference_rules(),
            QueryRule(AllPackageJson, ()),
            QueryRule(Owners, (OwnersRequest,)),
            QueryRule(InferredDependencies, (InferNodePackageDependenciesRequest,)),
            QueryRule(InferredDependencies, (InferJSDependenciesRequest,)),
            QueryRule(InferredDependencies, (InferStylesheetDependenciesRequest,)),
            QueryRule(TransitiveTargets, (TransitiveTargetsRequest,)),
        ],
        target_types=[
            *package_json.target_types(),
            JSSourceTarget,
            JSSourcesGeneratorTarget,
            JSXSourceTarget,
            JSXSourcesGeneratorTarget,
            TSXSourceTarget,
            TSXSourcesGeneratorTarget,
            TypeScriptSourceTarget,
            TypeScriptSourcesGeneratorTarget,
            FileTarget,
            FilesGeneratorTarget,
            ResourceTarget,
            ResourcesGeneratorTarget,
        ],
    )
    return rule_runner


def given_package(name: str, version: str, **kwargs: str | dict[str, str] | list[str]) -> str:
    return json.dumps({"name": name, "version": version, **kwargs})


def given_package_with_workspaces(name: str, version: str, *workspaces: str) -> str:
    return json.dumps({"name": name, "version": version, "workspaces": list(workspaces)})


def get_inferred_package_jsons_address(
    rule_runner: RuleRunner, tgt: Target
) -> FrozenOrderedSet[Address]:
    return rule_runner.request(
        InferredDependencies,
        [InferNodePackageDependenciesRequest(NodePackageInferenceFieldSet.create(tgt))],
    ).include


def test_infers_esmodule_js_dependencies(rule_runner: RuleRunner) -> None:
    rule_runner.max_workunit_verbosity = LogLevel.TRACE
    rule_runner.set_options([])
    rule_runner.scheduler.enable_streaming_workunits()
    rule_runner.write_files(
        {
            "src/js/BUILD": dedent(
                """\
                javascript_sources()
                jsx_sources(name='jsx')
                typescript_sources(name='ts')
                tsx_sources(name='tsx')
                """
            ),
            "src/js/index.mjs": dedent(
                """\
                import fs from "fs";
                import { x } from "./moduleA";
                import { y } from "./moduleB";
                import { z } from "./moduleC";
                import { w } from "./moduleD";
                import { u } from "./moduleE";
                import { v } from "./moduleF";
                """
            ),
            "src/js/moduleA.mjs": "",
            "src/js/moduleB.jsx": "",
            "src/js/moduleC.ts": "",
            "src/js/moduleD.tsx": "",
            # isolated .d.ts
            "src/js/moduleE.d.ts": "",
            # separate .js and .d.ts
            "src/js/moduleF.js": "",
            "src/js/moduleF.d.ts": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js", relative_file_path="index.mjs"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/js", relative_file_path="moduleA.mjs"),
        Address("src/js", relative_file_path="moduleB.jsx", target_name="jsx"),
        Address("src/js", relative_file_path="moduleC.ts", target_name="ts"),
        Address("src/js", relative_file_path="moduleD.tsx", target_name="tsx"),
        Address("src/js", relative_file_path="moduleE.d.ts", target_name="ts"),
        Address("src/js", relative_file_path="moduleF.js", target_name="js"),
        Address("src/js", relative_file_path="moduleF.d.ts", target_name="ts"),
    }
    units = rule_runner.scheduler.poll_workunits(LogLevel.TRACE)["completed"]
    inference_spans = {
        unit["span_id"] for unit in units if unit["name"].endswith(".infer_js_source_dependencies")
    }
    assert inference_spans
    # Import resolution should submit engine requests directly. An anonymous coroutine for
    # every import adds scheduling work even when its underlying queries are already cached.
    assert not [
        unit
        for unit in units
        if unit["name"] == "generator" and unit.get("parent_id") in inference_spans
    ]


def test_infers_esmodule_js_dependencies_from_ancestor_files(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": dedent(
                """\
                javascript_sources()
                jsx_sources(name='jsx')
                typescript_sources(name='ts')
                tsx_sources(name='tsx')
                """
            ),
            "src/js/a/BUILD": "javascript_sources()",
            "src/js/a/index.mjs": dedent(
                """\
                import fs from "fs";
                import { x } from "../moduleA";
                import { y } from "../moduleB";
                import { z } from "../moduleC";
                import { w } from "../moduleD";
                import { u } from "../moduleE";
                import { v } from "../moduleF";
                """
            ),
            "src/js/moduleA.mjs": "",
            "src/js/moduleB.jsx": "",
            "src/js/moduleC.ts": "",
            "src/js/moduleD.tsx": "",
            # isolated .d.ts
            "src/js/moduleE.d.ts": "",
            # separate .js and .d.ts
            "src/js/moduleF.js": "",
            "src/js/moduleF.d.ts": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js/a", relative_file_path="index.mjs"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/js", relative_file_path="moduleA.mjs"),
        Address("src/js", relative_file_path="moduleB.jsx", target_name="jsx"),
        Address("src/js", relative_file_path="moduleC.ts", target_name="ts"),
        Address("src/js", relative_file_path="moduleD.tsx", target_name="tsx"),
        Address("src/js", relative_file_path="moduleE.d.ts", target_name="ts"),
        Address("src/js", relative_file_path="moduleF.js", target_name="js"),
        Address("src/js", relative_file_path="moduleF.d.ts", target_name="ts"),
    }


def test_infers_commonjs_js_dependencies_from_ancestor_files(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": dedent(
                """\
                javascript_sources()
                jsx_sources(name='jsx')
                typescript_sources(name='ts')
                tsx_sources(name='tsx')
                """
            ),
            "src/js/a/BUILD": "javascript_sources()",
            "src/js/a/index.cjs": dedent(
                """\
                const fs = require("fs");
                const { x } = require("../moduleA.cjs");
                const { y } = require("../moduleB.jsx");
                const { z } = require("../moduleC.ts");
                const { w } = require("../moduleD.tsx");
                """
            ),
            "src/js/moduleA.cjs": "",
            "src/js/moduleB.jsx": "",
            "src/js/moduleC.ts": "",
            "src/js/moduleD.tsx": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js/a", relative_file_path="index.cjs"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/js", relative_file_path="moduleA.cjs"),
        Address("src/js", relative_file_path="moduleB.jsx", target_name="jsx"),
        Address("src/js", relative_file_path="moduleC.ts", target_name="ts"),
        Address("src/js", relative_file_path="moduleD.tsx", target_name="tsx"),
    }


def test_infers_js_dependencies_via_config(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "root/project/BUILD": "package_json()",
            "root/project/package.json": given_package("ham", "0.0.1", main="./src/index.js"),
            "root/project/jsconfig.json": json.dumps(
                {"compilerOptions": {"paths": {"*": ["./src/*"]}}}
            ),
            "root/project/src/BUILD": "javascript_sources()",
            "root/project/src/index.js": dedent(
                """\
                import button from "components/button.js";
                """
            ),
            "root/project/src/components/BUILD": "javascript_sources()",
            "root/project/src/components/button.js": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("root/project/src", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("root/project/src/components", relative_file_path="button.js")
    }


def test_infers_js_dependencies_via_config_and_extension_less_imports(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "root/project/BUILD": "package_json()",
            "root/project/package.json": given_package("ham", "0.0.1", main="./src/index.js"),
            "root/project/jsconfig.json": json.dumps(
                {"compilerOptions": {"paths": {"*": ["./src/*"]}}}
            ),
            "root/project/src/BUILD": "javascript_sources()",
            "root/project/src/index.js": dedent(
                """\
                import { Button } from "components";
                """
            ),
            "root/project/src/components/BUILD": "javascript_sources()",
            "root/project/src/components/index.js": "export { Button } from 'components/button'",
            "root/project/src/components/button.js": "",
        }
    )

    root_index_tgt = rule_runner.get_target(
        Address("root/project/src", relative_file_path="index.js")
    )

    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(root_index_tgt))],
    ).include

    assert set(addresses) == {Address("root/project/src/components", relative_file_path="index.js")}


def test_infers_js_dependencies_with_file_suffix(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "root/project/src/__generated__/BUILD": "javascript_sources()",
            "root/project/src/__generated__/moduleA.generated.js": "",
            "root/project/src/BUILD": "javascript_sources()",
            "root/project/src/index.js": dedent(
                """\
                import { x } from "./__generated__/moduleA.generated";
                """
            ),
        }
    )

    index_tgt = rule_runner.get_target(Address("root/project/src", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("root/project/src/__generated__", relative_file_path="moduleA.generated.js"),
    }


def test_infers_dependencies_on_targets_owning_imported_non_js_files(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": dedent(
                """\
                javascript_sources()
                resources(name="styles", sources=["*.css"])
                files(name="data", sources=["*.json"])
                """
            ),
            "src/js/index.js": dedent(
                """\
                import "./index.css";
                import rows from "./rows.json";
                """
            ),
            "src/js/index.css": "",
            "src/js/rows.json": "[]",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/js", target_name="styles", relative_file_path="index.css"),
        Address("src/js", target_name="data", relative_file_path="rows.json"),
    }


def test_a_dotted_module_name_still_completes_to_its_source_file(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "javascript_sources()",
            "src/js/index.js": 'import { x } from "./moduleA.generated";',
            "src/js/moduleA.generated.js": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {Address("src/js", relative_file_path="moduleA.generated.js")}


def test_an_imported_non_js_file_no_target_owns_is_still_unowned(rule_runner: RuleRunner) -> None:
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    rule_runner.write_files(
        {
            "src/js/BUILD": "javascript_sources()",
            "src/js/index.js": 'import "./index.css";',
            "src/js/index.css": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js", relative_file_path="index.js"))
    with engine_error(UnownedDependencyError, contains="index.css"):
        rule_runner.request(
            InferredDependencies,
            [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
        )


def test_a_bundler_query_names_the_file_before_it(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": dedent(
                """\
                javascript_sources()
                tsx_sources(name="tsx")
                resources(name="assets", sources=["*.svg"])
                """
            ),
            "src/js/index.js": dedent(
                """\
                import source from "./App.tsx?raw";
                import logo from "./logo.svg?url";
                """
            ),
            "src/js/App.tsx": "",
            "src/js/logo.svg": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/js", target_name="tsx", relative_file_path="App.tsx"),
        Address("src/js", target_name="assets", relative_file_path="logo.svg"),
    }


def test_an_unowned_import_with_a_bundler_query_is_reported_as_written(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    rule_runner.write_files(
        {
            "src/js/BUILD": "javascript_sources()",
            "src/js/index.js": 'import styles from "./missing.css?inline";',
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js", relative_file_path="index.js"))
    with engine_error(UnownedDependencyError, contains="./missing.css?inline"):
        rule_runner.request(
            InferredDependencies,
            [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
        )


def test_a_js_specifier_resolves_to_the_typescript_source_it_compiles_from(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/ts/BUILD": dedent(
                """\
                typescript_sources()
                tsx_sources(name="tsx")
                """
            ),
            "src/ts/index.ts": dedent(
                """\
                import { errors } from "./errors.js";
                import { View } from "./View.jsx";
                """
            ),
            "src/ts/errors.ts": "",
            "src/ts/View.tsx": "",
        }
    )

    index_tgt = rule_runner.get_target(Address("src/ts", relative_file_path="index.ts"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/ts", relative_file_path="errors.ts"),
        Address("src/ts", target_name="tsx", relative_file_path="View.tsx"),
    }


def test_a_js_specifier_with_no_js_or_typescript_file_is_still_unowned(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    rule_runner.write_files(
        {
            "src/ts/BUILD": "typescript_sources()",
            "src/ts/index.ts": 'import { errors } from "./errors.js";',
        }
    )

    index_tgt = rule_runner.get_target(Address("src/ts", relative_file_path="index.ts"))
    with engine_error(UnownedDependencyError, contains="./errors.js"):
        rule_runner.request(
            InferredDependencies,
            [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
        )


def test_infers_js_dependencies_with_compiled_typescript_modules(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": dedent(
                """\
                javascript_sources()
                typescript_sources(name="ts")
                """
            ),
            "src/js/index.js": dedent(
                """\
                import { x } from "./moduleA";
                """
            ),
            "src/js/moduleA.ts": "",
            "src/js/moduleA.js": "",  # Compiled output from tsc
        }
    )

    index_tgt = rule_runner.get_target(Address("src/js", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(index_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/js", relative_file_path="moduleA.js"),
        Address("src/js", target_name="ts", relative_file_path="moduleA.ts"),
    }


def test_unmatched_js_dependencies_and_error_unowned_behaviour(rule_runner: RuleRunner) -> None:
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    rule_runner.write_files(
        {
            "root/project/BUILD": "package_json()",
            "root/project/package.json": given_package("ham", "0.0.1", main="./src/index.js"),
            "root/project/jsconfig.json": json.dumps(
                {"compilerOptions": {"paths": {"*": ["./src/*"]}}}
            ),
            "root/project/src/BUILD": "javascript_sources()",
            "root/project/src/index.js": dedent(
                """\
                import { Button } from "components";
                """
            ),
            "root/project/src/components/BUILD": "javascript_sources()",
            "root/project/src/components/button.js": "",
        }
    )

    root_index_tgt = rule_runner.get_target(
        Address("root/project/src", relative_file_path="index.js")
    )

    with engine_error(UnownedDependencyError, contains="components"):
        rule_runner.request(
            InferredDependencies,
            [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(root_index_tgt))],
        )


def test_unmatched_local_js_dependencies_fulfilled_with_third_party_package(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    rule_runner.write_files(
        {
            "root/project/BUILD": "package_json()",
            "root/project/package.json": given_package(
                "ham", "0.0.1", main="./src/index.js", dependencies={"components": "*"}
            ),
            "root/project/jsconfig.json": json.dumps(
                {"compilerOptions": {"paths": {"*": ["./src/*"]}}}
            ),
            "root/project/src/BUILD": "javascript_sources()",
            "root/project/src/index.js": dedent(
                """\
                import { Button } from "components";
                """
            ),
        }
    )

    root_index_tgt = rule_runner.get_target(
        Address("root/project/src", relative_file_path="index.js")
    )

    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(root_index_tgt))],
    ).include

    assert set(addresses) == {Address("root/project", generated_name="components")}


def test_infers_main_package_json_field_js_source_dependency(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package("ham", "0.0.1", main="lib/index.js"),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": "",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js", generated_name="ham"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferNodePackageDependenciesRequest(NodePackageInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js/lib", relative_file_path="index.js")}


def test_infers_browser_package_json_field_js_source_dependency(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package("ham", "0.0.1", browser="lib/index.js"),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": "",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js", generated_name="ham"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferNodePackageDependenciesRequest(NodePackageInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js/lib", relative_file_path="index.js")}


def test_infers_bin_package_json_field_js_source_dependency(rule_runner: RuleRunner) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package("ham", "0.0.1", bin="bin/index.js"),
            "src/js/bin/BUILD": "javascript_sources()",
            "src/js/bin/index.js": "",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js", generated_name="ham"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferNodePackageDependenciesRequest(NodePackageInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js/bin", relative_file_path="index.js")}


@pytest.mark.parametrize(
    "source, owner",
    [
        ("index.js", "javascript_sources"),
        ("index.d.ts", "typescript_sources"),
        ("schema.json", "files"),
        ("schema.json", "resources"),
    ],
)
@pytest.mark.parametrize("export_form", ["string", "root", "subpath"])
def test_package_exports_keep_runtime_inference_and_declared_data(
    rule_runner: RuleRunner, source: str, owner: str, export_form: str
) -> None:
    path = f"lib/{source}"
    exports = path if export_form == "string" else {"." if export_form == "root" else "lib": path}
    runtime = owner in ("javascript_sources", "typescript_sources")
    package = "package_json()" if runtime else f'package_json(dependencies=["src/js/lib/{source}"])'
    rule_runner.write_files(
        {
            "src/js/BUILD": package,
            "src/js/package.json": given_package("ham", "0.0.1", exports=exports),
            "src/js/lib/BUILD": f'{owner}(sources=["{source}"])',
            f"src/js/lib/{source}": "",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js", generated_name="ham"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferNodePackageDependenciesRequest(NodePackageInferenceFieldSet.create(pkg_tgt))],
    ).include

    exported = Address("src/js/lib", relative_file_path=source)
    assert set(addresses) == ({exported} if runtime else set())
    dependencies = rule_runner.request(
        TransitiveTargets, [TransitiveTargetsRequest([pkg_tgt.address])]
    )
    assert exported in {target.address for target in dependencies.dependencies}


@pytest.mark.parametrize("exports", ("lib/*.js", {".": "lib/*.js"}, {"lib": "lib/*.js"}))
def test_infers_exports_package_json_field_js_source_dependency_with_stars(
    rule_runner: RuleRunner, exports: str | dict[str, str]
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package("ham", "0.0.1", exports=exports),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": "",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js", generated_name="ham"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferNodePackageDependenciesRequest(NodePackageInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js/lib", relative_file_path="index.js")}


@pytest.mark.parametrize("exports", ("lib/*.js", {".": "lib/*.js"}, {"lib": "lib/*"}))
def test_infers_exports_package_json_field_js_source_dependency_with_stars_interpreted_as_recursive(
    rule_runner: RuleRunner, exports: str | dict[str, str]
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package("ham", "0.0.1", exports=exports),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": "",
            "src/js/lib/subdir/BUILD": "javascript_sources()",
            "src/js/lib/subdir/index.js": "",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js", generated_name="ham"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferNodePackageDependenciesRequest(NodePackageInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {
        Address("src/js/lib/subdir", relative_file_path="index.js"),
        Address("src/js/lib", relative_file_path="index.js"),
    }


def test_infers_third_party_package_json_field_js_source_dependency(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package(
                "ham", "0.0.1", main="lib/index.js", dependencies={"chalk": "5.0.2"}
            ),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": dedent(
                """\
                import chalk from "chalk";
                """
            ),
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js", generated_name="chalk")}


def test_infers_scoped_third_party_package_json_field_js_source_dependency(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package(
                "ham", "0.0.1", main="lib/index.js", dependencies={"@angular/core": "14.0.0"}
            ),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": dedent(
                """\
                import { Component } from "@angular/core";
                """
            ),
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js", generated_name="__angular/core")}


def test_infers_third_party_package_json_field_js_source_dependency_with_subpath(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package(
                "ham", "0.0.1", main="lib/index.js", dependencies={"@mui/material": "5.0.0"}
            ),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": dedent(
                """\
                import Button from '@mui/material/Button';
                """
            ),
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js", generated_name="__mui/material")}


def test_infers_third_party_package_json_field_js_source_dependency_with_import_subpaths(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package(
                "ham",
                "0.0.1",
                main="lib/index.js",
                dependencies={"chalk": "5.0.2"},
                imports={"#myChalk": "chalk"},
            ),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": dedent(
                """\
                import chalk from "#myChalk";
                """
            ),
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js", generated_name="chalk")}


def test_infers_third_party_package_json_field_js_source_dependency_with_import_subpaths_with_star_replacements(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package(
                "ham",
                "0.0.1",
                main="lib/index.js",
                dependencies={"chalk": "5.0.2"},
                imports={"#myChalk/*.js": "chalk/stuff/*.js"},
            ),
            "src/js/lib/BUILD": "javascript_sources()",
            "src/js/lib/index.js": dedent(
                """\
                import chalk from "#myChalk/index.js";
                """
            ),
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js", generated_name="chalk")}


def test_infers_first_party_package_json_field_js_source_dependency(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package_with_workspaces("project", "0.0.1", "*"),
            "src/js/a/BUILD": "package_json()",
            "src/js/a/package.json": given_package("ham", "0.0.1"),
            "src/js/a/lib/BUILD": "javascript_sources()",
            "src/js/a/lib/index.js": dedent(
                """\
                import { x } from "spam";
                """
            ),
            "src/js/b/BUILD": "package_json()",
            "src/js/b/package.json": given_package("spam", "0.0.1"),
            "src/js/b/lib/BUILD": "javascript_sources()",
            "src/js/b/lib/index.js": "const x = 2;",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/a/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js/b", generated_name="spam")}


@pytest.mark.parametrize("workspace_kind", ["npm", "pnpm"])
def test_first_party_imports_stay_in_the_owning_project(
    rule_runner: RuleRunner, workspace_kind: str
) -> None:
    # Independent consumers can pin different copies of the same named library. A
    # repository-wide name map silently selects one consumer's copy for both.
    for consumer in ("one", "two"):
        root = f"packages/{consumer}"
        files = {
            f"{root}/BUILD": "package_json()",
            f"{root}/package.json": given_package(
                consumer,
                "1.0.0",
                packageManager=f"{workspace_kind}@{'10.2.4' if workspace_kind == 'npm' else '9.5.0'}",
                **({"workspaces": ["libraries/*"]} if workspace_kind == "npm" else {}),
            ),
            f"{root}/libraries/client/BUILD": "package_json()",
            f"{root}/libraries/client/package.json": given_package(
                "@example/client", "1.0.0", dependencies={"@example/shared": "workspace:*"}
            ),
            f"{root}/libraries/client/src/BUILD": "javascript_sources()",
            f"{root}/libraries/client/src/index.js": 'import shared from "@example/shared";\n',
            f"{root}/libraries/shared/BUILD": "package_json()",
            f"{root}/libraries/shared/package.json": given_package("@example/shared", "1.0.0"),
        }
        if workspace_kind == "pnpm":
            files[f"{root}/pnpm-workspace.yaml"] = "packages:\n  - libraries/*\n"
        rule_runner.write_files(files)

    for consumer in ("one", "two"):
        root = f"packages/{consumer}/libraries"
        source = rule_runner.get_target(
            Address(f"{root}/client/src", relative_file_path="index.js")
        )
        inferred = rule_runner.request(
            InferredDependencies,
            [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(source))],
        ).include
        assert set(inferred) == {Address(f"{root}/shared", generated_name="__example/shared")}


def test_an_undeclared_package_manager_never_resolves_across_projects(
    rule_runner: RuleRunner,
) -> None:
    # A pnpm workspace file is read only when the project declares pnpm. Without
    # that declaration, each package is its own project: refuse the import rather
    # than silently borrowing another consumer's same-named library package.
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    for consumer in ("one", "two"):
        root = f"packages/{consumer}"
        rule_runner.write_files(
            {
                f"{root}/BUILD": "package_json()",
                f"{root}/package.json": given_package(consumer, "1.0.0"),
                f"{root}/pnpm-workspace.yaml": "packages:\n  - libraries/*\n",
                f"{root}/libraries/client/BUILD": "package_json()",
                f"{root}/libraries/client/package.json": given_package("@example/client", "1.0.0"),
                f"{root}/libraries/client/src/BUILD": "javascript_sources()",
                f"{root}/libraries/client/src/index.js": 'import shared from "@example/shared";\n',
                f"{root}/libraries/shared/BUILD": "package_json()",
                f"{root}/libraries/shared/package.json": given_package("@example/shared", "1.0.0"),
            }
        )
    for consumer in ("one", "two"):
        source = rule_runner.get_target(
            Address(f"packages/{consumer}/libraries/client/src", relative_file_path="index.js")
        )
        with engine_error(UnownedDependencyError, contains="@example/shared"):
            rule_runner.request(
                InferredDependencies,
                [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(source))],
            )


@pytest.mark.parametrize("has_package", [False, True])
def test_imports_cannot_reach_an_unrelated_nested_package(
    rule_runner: RuleRunner, has_package: bool
) -> None:
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    rule_runner.write_files(
        {
            "app/src/BUILD": "javascript_sources()",
            "app/src/index.js": 'import spam from "spam";\n',
            "app/unrelated/BUILD": "package_json()",
            "app/unrelated/package.json": given_package("spam", "1.0.0"),
        }
    )
    if has_package:
        rule_runner.write_files(
            {"app/BUILD": "package_json()", "app/package.json": given_package("app", "1.0.0")}
        )
    source = rule_runner.get_target(Address("app/src", relative_file_path="index.js"))
    with engine_error(UnownedDependencyError, contains="spam"):
        rule_runner.request(
            InferredDependencies,
            [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(source))],
        )


def test_infers_first_party_package_json_field_js_source_dependency_with_import_subpaths(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package_with_workspaces("project", "0.0.1", "*"),
            "src/js/a/BUILD": "package_json()",
            "src/js/a/package.json": given_package("ham", "0.0.1", imports={"#spam": "spam"}),
            "src/js/a/lib/BUILD": "javascript_sources()",
            "src/js/a/lib/index.js": dedent(
                """\
                import { x } from "#spam";
                """
            ),
            "src/js/b/BUILD": "package_json()",
            "src/js/b/package.json": given_package("spam", "0.0.1"),
            "src/js/b/lib/BUILD": "javascript_sources()",
            "src/js/b/lib/index.js": "const x = 2;",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/a/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js/b", generated_name="spam")}


def test_infers_first_party_package_json_field_js_source_dependency_with_starred_import_subpaths(
    rule_runner: RuleRunner,
) -> None:
    rule_runner.write_files(
        {
            "src/js/BUILD": "package_json()",
            "src/js/package.json": given_package_with_workspaces("project", "0.0.1", "*"),
            "src/js/a/BUILD": "package_json()",
            "src/js/a/package.json": given_package(
                "ham", "0.0.1", imports={"#spam/*.js": "spam/lib/*.js"}
            ),
            "src/js/a/lib/BUILD": "javascript_sources()",
            "src/js/a/lib/index.js": dedent(
                """\
                import { x } from "#spam/index.js";
                """
            ),
            "src/js/b/BUILD": "package_json()",
            "src/js/b/package.json": given_package("spam", "0.0.1"),
            "src/js/b/lib/BUILD": "javascript_sources()",
            "src/js/b/lib/index.js": "const x = 2;",
        }
    )

    pkg_tgt = rule_runner.get_target(Address("src/js/a/lib", relative_file_path="index.js"))
    addresses = rule_runner.request(
        InferredDependencies,
        [InferJSDependenciesRequest(JSSourceInferenceFieldSet.create(pkg_tgt))],
    ).include

    assert set(addresses) == {Address("src/js/b", generated_name="spam")}


def get_inferred_stylesheet_dependencies(rule_runner: RuleRunner, address: Address) -> set[Address]:
    tgt = rule_runner.get_target(address)
    return set(
        rule_runner.request(
            InferredDependencies,
            [InferStylesheetDependenciesRequest(StylesheetInferenceFieldSet.create(tgt))],
        ).include
    )


def given_design_package_and_app(rule_runner: RuleRunner, app_css: str) -> None:
    rule_runner.write_files(
        {
            "BUILD": "package_json()",
            "package.json": given_package_with_workspaces(
                "project", "0.0.1", "packages/*", "apps/*"
            ),
            "packages/design/BUILD": "package_json()\nfiles(name='data', sources=['*.css'])",
            "packages/design/package.json": given_package(
                "@flowsev/design", "0.0.1", exports={".": "./index.css"}
            ),
            "packages/design/index.css": '@import "./tokens.css";\n',
            "packages/design/tokens.css": ":root { --accent: red; }\n",
            "apps/costs/BUILD": "package_json()",
            "apps/costs/package.json": given_package(
                "costs", "0.0.1", dependencies={"@flowsev/design": "workspace:*"}
            ),
            "apps/costs/src/BUILD": "resources(name='styles', sources=['*.css'])",
            "apps/costs/src/index.css": app_css,
        }
    )


def test_a_stylesheet_import_of_a_package_infers_the_package(rule_runner: RuleRunner) -> None:
    given_design_package_and_app(rule_runner, '@import "@flowsev/design" theme(static);\n')
    assert get_inferred_stylesheet_dependencies(
        rule_runner, Address("apps/costs/src", target_name="styles", relative_file_path="index.css")
    ) == {Address("packages/design", generated_name="__flowsev/design")}


def test_a_tailwind_source_of_a_package_infers_the_package_and_an_exclusion_does_not(
    rule_runner: RuleRunner,
) -> None:
    given_design_package_and_app(
        rule_runner, '@source "@flowsev/design";\n@source not "../legacy";\n'
    )
    assert get_inferred_stylesheet_dependencies(
        rule_runner, Address("apps/costs/src", target_name="styles", relative_file_path="index.css")
    ) == {Address("packages/design", generated_name="__flowsev/design")}


def test_a_relative_stylesheet_import_infers_the_owner_of_the_file(rule_runner: RuleRunner) -> None:
    given_design_package_and_app(rule_runner, "")
    assert get_inferred_stylesheet_dependencies(
        rule_runner, Address("packages/design", target_name="data", relative_file_path="index.css")
    ) == {Address("packages/design", target_name="data", relative_file_path="tokens.css")}


def test_a_commented_out_import_and_a_url_infer_nothing(rule_runner: RuleRunner) -> None:
    given_design_package_and_app(
        rule_runner,
        '/* @import "@flowsev/design"; */\n@import url("https://fonts.example/x.css");\n',
    )
    assert (
        get_inferred_stylesheet_dependencies(
            rule_runner,
            Address("apps/costs/src", target_name="styles", relative_file_path="index.css"),
        )
        == set()
    )


def test_an_unowned_stylesheet_import_is_reported(rule_runner: RuleRunner) -> None:
    given_design_package_and_app(rule_runner, '@import "@flowsev/missing";\n')
    rule_runner.set_options(["--nodejs-infer-unowned-dependency-behavior=error"])
    with engine_error(UnownedDependencyError, contains="@flowsev/missing"):
        get_inferred_stylesheet_dependencies(
            rule_runner,
            Address("apps/costs/src", target_name="styles", relative_file_path="index.css"),
        )


@pytest.mark.parametrize("target_type", ["files", "resources"])
def test_only_stylesheets_enter_stylesheet_inference(
    rule_runner: RuleRunner, target_type: str
) -> None:
    given_design_package_and_app(rule_runner, "")
    rule_runner.write_files(
        {
            "apps/costs/src/BUILD": f"{target_type}(name='styles', sources=['*.css', '*.txt'])",
            "apps/costs/src/notes.txt": '@import "@flowsev/design";\n',
        }
    )
    notes = rule_runner.get_target(
        Address("apps/costs/src", target_name="styles", relative_file_path="notes.txt")
    )
    stylesheet = rule_runner.get_target(
        Address("apps/costs/src", target_name="styles", relative_file_path="index.css")
    )
    assert not StylesheetInferenceFieldSet.is_applicable(notes)
    assert StylesheetInferenceFieldSet.is_applicable(stylesheet)


def test_a_stylesheet_resolves_packages_from_its_own_folder_whoever_owns_it(
    rule_runner: RuleRunner,
) -> None:
    # Node resolves a stylesheet's imports from the file's folder: a target declared above the app's
    # package (a whole-tree `resources`) still reaches the app's third-party packages.
    given_design_package_and_app(rule_runner, '@import "tailwindcss";\n')
    rule_runner.write_files(
        {
            "apps/BUILD": "resources(name='tree', sources=['costs/src/*.css'])",
            "apps/costs/package.json": given_package(
                "costs", "0.0.1", dependencies={"tailwindcss": "4.0.0"}
            ),
        }
    )
    assert get_inferred_stylesheet_dependencies(
        rule_runner, Address("apps", target_name="tree", relative_file_path="costs/src/index.css")
    ) == {Address("apps/costs", generated_name="tailwindcss")}


def test_a_tailwind_source_of_a_package_folder_infers_the_package(rule_runner: RuleRunner) -> None:
    # Tailwind's `@source` also takes a folder to scan; a folder that is a package is that package
    given_design_package_and_app(rule_runner, '@source "../../../packages/design";\n')
    assert get_inferred_stylesheet_dependencies(
        rule_runner, Address("apps/costs/src", target_name="styles", relative_file_path="index.css")
    ) == {Address("packages/design", generated_name="__flowsev/design")}
