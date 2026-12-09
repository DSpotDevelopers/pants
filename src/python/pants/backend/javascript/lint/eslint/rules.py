# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

import dataclasses
import os
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from pants.backend.javascript.lint.eslint.skip_field import SkipESLintField
from pants.backend.javascript.lint.eslint.subsystem import ESLint
from pants.backend.javascript.subsystems import nodejs_tool
from pants.backend.javascript.subsystems.nodejs_tool import prepare_tool_process
from pants.backend.javascript.target_types import JSRuntimeSourceField
from pants.core.goals.lint import LintResult, LintTargetsRequest
from pants.core.util_rules.config_files import find_config_file
from pants.core.util_rules.partitions import PartitionerType
from pants.core.util_rules.source_files import SourceFilesRequest, determine_source_files
from pants.engine.fs import MergeDigests
from pants.engine.internals.graph import OwnersRequest, find_owners, transitive_targets
from pants.engine.intrinsics import execute_process, merge_digests
from pants.engine.rules import Rule, collect_rules, implicitly, rule
from pants.engine.target import FieldSet, SourcesField, Target, TransitiveTargetsRequest
from pants.engine.unions import UnionRule
from pants.util.logging import LogLevel
from pants.util.strutil import pluralize


@dataclass(frozen=True)
class ESLintFieldSet(FieldSet):
    # the base of the JavaScript, JSX, TypeScript and TSX source fields
    required_fields = (JSRuntimeSourceField,)

    sources: JSRuntimeSourceField

    @classmethod
    def opt_out(cls, tgt: Target) -> bool:
        return tgt.get(SkipESLintField).value


class ESLintRequest(LintTargetsRequest):
    field_set_type = ESLintFieldSet
    tool_subsystem = ESLint  # type: ignore[assignment]
    partitioner_type = PartitionerType.DEFAULT_SINGLE_PARTITION


@rule(desc="Lint with ESLint", level=LogLevel.DEBUG)
async def run_eslint(
    request: ESLintRequest.Batch[ESLintFieldSet, Any], eslint: ESLint
) -> LintResult:
    sources = await determine_source_files(
        SourceFilesRequest(
            (field_set.sources for field_set in request.elements),
            for_sources_types=(JSRuntimeSourceField,),
        )
    )
    files = sources.snapshot.files
    config_files = await find_config_file(eslint.config_request(sources.snapshot.dirs))
    # A flat configuration is a module: what it imports (a shared configuration, a plugin of the
    # repository's own) is read from its sources, so the configuration's closure comes with it.
    owners = await find_owners(OwnersRequest(config_files.snapshot.files), **implicitly())
    closure = await transitive_targets(TransitiveTargetsRequest(owners), **implicitly())
    config_sources = await determine_source_files(
        SourceFilesRequest(
            tgt[SourcesField] for tgt in closure.closure if tgt.has_field(SourcesField)
        )
    )
    input_digest = await merge_digests(
        MergeDigests(
            (sources.snapshot.digest, config_files.snapshot.digest, config_sources.snapshot.digest)
        )
    )
    tool = eslint.request(
        # each file by its sandbox path: the process runs from its resolve's project directory
        args=(*eslint.args, *(os.path.join("{chroot}", file) for file in files)),
        input_digest=input_digest,
        description=f"Run ESLint on {pluralize(len(files), 'file')}.",
        level=LogLevel.DEBUG,
    )
    # ESLint only reads its packages: their store is linked into the sandbox, never copied into it
    process = await prepare_tool_process(
        dataclasses.replace(tool, immutable_package_store=True), **implicitly()
    )
    result = await execute_process(process, **implicitly())
    return LintResult.create(request, result)


def rules() -> Iterable[Rule | UnionRule]:
    return (
        *collect_rules(),
        *nodejs_tool.rules(),
        *ESLintRequest.rules(),
    )
