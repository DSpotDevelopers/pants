# Copyright 2023 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).
import dataclasses
from collections.abc import Iterable
from dataclasses import dataclass

from pants.backend.tsx.target_types import TSX_FILE_EXTENSIONS
from pants.backend.typescript.target_types import (
    TS_FILE_EXTENSIONS,
    TypeScriptSourceField,
    TypeScriptSourcesGeneratorTarget,
    TypeScriptTestsGeneratorSourcesField,
    TypeScriptTestsGeneratorTarget,
)
from pants.core.goals.tailor import (
    AllOwnedSources,
    PutativeTarget,
    PutativeTargets,
    PutativeTargetsRequest,
)
from pants.core.target_types import (
    FilesGeneratingSourcesField,
    FileSourceField,
    ResourcesGeneratingSourcesField,
    ResourceSourceField,
)
from pants.core.util_rules.ownership import get_unowned_files_for_globs
from pants.core.util_rules.source_files import classify_files_for_sources_and_tests
from pants.engine.internals.native_engine import FilespecMatcher
from pants.engine.rules import Rule, collect_rules, rule
from pants.engine.target import AllTargets, AllUnexpandedTargets, Target
from pants.engine.unions import UnionRule
from pants.util.dirutil import group_by_dir
from pants.util.logging import LogLevel


@dataclass(frozen=True)
class PutativeTypeScriptTargetsRequest(PutativeTargetsRequest):
    pass


_LOG_DESCRIPTION_TEMPLATE = "Determine candidate {} to create"


class AllTypeScriptOwnedSources(AllOwnedSources):
    """Files with a compiler owner, or that a file/resource target names as data.

    A generic file/resource owner does not check TypeScript, so a TypeScript file it only reaches
    through a recursive `**` pattern (an audit over a tree) still gets a compiler owner. A file it
    names by a pattern of its own directories is the repository's choice to keep it as data (a config
    another checkout runs, an entry written against a library pinned elsewhere), so it gets none.
    """


_TYPESCRIPT_EXTENSIONS = (*TS_FILE_EXTENSIONS, *TSX_FILE_EXTENSIONS)


@rule(level=LogLevel.DEBUG, desc="Determine files already owned by TypeScript targets")
async def determine_all_typescript_owned_sources(
    all_targets: AllTargets, all_unexpanded_targets: AllUnexpandedTargets
) -> AllTypeScriptOwnedSources:
    named_by = {
        target.address: FilespecMatcher(
            [glob for glob in target[field].filespec["includes"] if "**" not in glob], ()
        )
        for target in all_unexpanded_targets
        for field in (FilesGeneratingSourcesField, ResourcesGeneratingSourcesField)
        if target.has_field(field)
    }

    def named_as_data(target: Target, path: str) -> bool:
        if not target.address.is_generated_target:
            return True  # a file/resource target names exactly its one source
        matcher = named_by.get(target.address.maybe_convert_to_target_generator())
        return matcher is not None and bool(matcher.matches([path]))

    owned: list[str] = []
    for target in all_targets:
        if target.has_field(TypeScriptSourceField):
            owned.append(target[TypeScriptSourceField].file_path)
            continue
        for field in (FileSourceField, ResourceSourceField):
            if target.has_field(field):
                path = target[field].file_path
                if path.endswith(_TYPESCRIPT_EXTENSIONS) and named_as_data(target, path):
                    owned.append(path)
    return AllTypeScriptOwnedSources(owned)


@rule(level=LogLevel.DEBUG, desc=_LOG_DESCRIPTION_TEMPLATE.format("TypeScript targets"))
async def find_putative_ts_targets(
    req: PutativeTypeScriptTargetsRequest, all_owned_sources: AllTypeScriptOwnedSources
) -> PutativeTargets:
    unowned_ts_files = await get_unowned_files_for_globs(
        req, all_owned_sources, (f"*{ext}" for ext in TS_FILE_EXTENSIONS)
    )
    classified_unowned_ts_files = classify_files_for_sources_and_tests(
        paths=unowned_ts_files,
        test_file_glob=TypeScriptTestsGeneratorSourcesField.default,
        sources_generator=TypeScriptSourcesGeneratorTarget,
        tests_generator=TypeScriptTestsGeneratorTarget,
    )

    return PutativeTargets(
        PutativeTarget.for_target_type(
            tgt_type, path=dirname, name=name, triggering_sources=sorted(filenames)
        )
        for tgt_type, paths, name in (dataclasses.astuple(f) for f in classified_unowned_ts_files)
        for dirname, filenames in group_by_dir(paths).items()
    )


def rules() -> Iterable[Rule | UnionRule]:
    return (
        *collect_rules(),
        UnionRule(PutativeTargetsRequest, PutativeTypeScriptTargetsRequest),
    )
