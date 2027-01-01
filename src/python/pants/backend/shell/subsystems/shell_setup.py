# Copyright 2021 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

from pants.core.util_rules.ambiguous_dependency_behavior import AmbiguityBehavior
from pants.core.util_rules.search_paths import ExecutableSearchPathsOptionMixin
from pants.option.option_types import BoolOption, EnumOption
from pants.option.subsystem import Subsystem
from pants.util.strutil import softwrap


class ShellSetup(Subsystem):
    options_scope = "shell-setup"
    help = "Options for Pants's Shell support."

    dependency_inference = BoolOption(
        default=True,
        help="Infer Shell dependencies on other Shell files by analyzing `source` statements.",
        advanced=True,
    )
    ambiguity_behavior = EnumOption(
        default=AmbiguityBehavior.warning,
        help=softwrap(
            f"""
            What to do when more than one target owns a file that a `source` statement names, and
            the target's `dependencies` choose none of them.

            `{AmbiguityBehavior.warning.value}`: log a warning and infer no dependency, as Pants
            always has. No visibility rule then judges the link.

            `{AmbiguityBehavior.error.value}`: fail, naming each such file and its owners.
            """
        ),
        advanced=True,
    )
    tailor_sources = BoolOption(
        default=True,
        help=softwrap("If true, add `shell_sources` targets with the `tailor` goal."),
        advanced=True,
    )
    tailor_shunit2_tests = BoolOption(
        default=True,
        help=softwrap("If true, add `shunit2_tests` targets with the `tailor` goal."),
        advanced=True,
    )

    class EnvironmentAware(ExecutableSearchPathsOptionMixin, Subsystem.EnvironmentAware):
        executable_search_paths_help = softwrap(
            """
            The PATH value that will be used to find shells
            and to run certain processes like the shunit2 test runner.
            """
        )
