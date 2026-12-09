# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

from collections.abc import Iterable

from pants.backend.javascript.target_types import (
    JSSourcesGeneratorTarget,
    JSSourceTarget,
    JSTestsGeneratorTarget,
    JSTestTarget,
)
from pants.backend.jsx.target_types import (
    JSXSourcesGeneratorTarget,
    JSXSourceTarget,
    JSXTestsGeneratorTarget,
    JSXTestTarget,
)
from pants.backend.tsx.target_types import (
    TSXSourcesGeneratorTarget,
    TSXSourceTarget,
    TSXTestsGeneratorTarget,
    TSXTestTarget,
)
from pants.backend.typescript.target_types import (
    TypeScriptSourcesGeneratorTarget,
    TypeScriptSourceTarget,
    TypeScriptTestsGeneratorTarget,
    TypeScriptTestTarget,
)
from pants.engine.rules import Rule
from pants.engine.target import BoolField
from pants.engine.unions import UnionRule


class SkipESLintField(BoolField):
    alias = "skip_eslint"
    default = False
    help = "If true, don't run ESLint on this target's code."


#: every target that owns JavaScript or TypeScript sources or tests, and so ESLint's files
TARGETS = (
    JSSourceTarget,
    JSSourcesGeneratorTarget,
    JSTestTarget,
    JSTestsGeneratorTarget,
    JSXSourceTarget,
    JSXSourcesGeneratorTarget,
    JSXTestTarget,
    JSXTestsGeneratorTarget,
    TypeScriptSourceTarget,
    TypeScriptSourcesGeneratorTarget,
    TypeScriptTestTarget,
    TypeScriptTestsGeneratorTarget,
    TSXSourceTarget,
    TSXSourcesGeneratorTarget,
    TSXTestTarget,
    TSXTestsGeneratorTarget,
)


def rules() -> Iterable[Rule | UnionRule]:
    return tuple(target.register_plugin_field(SkipESLintField) for target in TARGETS)
