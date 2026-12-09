# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

from __future__ import annotations

import os
from collections.abc import Iterable

from pants.backend.javascript.subsystems.nodejs_tool import NodeJSToolBase
from pants.core.util_rules.config_files import ConfigFilesRequest
from pants.option.option_types import ArgsListOption, SkipOption
from pants.util.strutil import help_text

#: ESLint 9's flat configuration files, which it looks for from its working directory upwards
CONFIG_NAMES = tuple(f"eslint.config.{ext}" for ext in ("js", "mjs", "cjs", "ts", "mts", "cts"))
#: ESLint's own baseline of existing violations (`eslint --suppress-all` writes it): a listed
#: violation does not fail
SUPPRESSIONS = "eslint-suppressions.json"


class ESLint(NodeJSToolBase):
    options_scope = "eslint"
    name = "ESLint"
    help = help_text(
        """
        The ESLint linter for JavaScript and TypeScript (https://eslint.org/), judging each file
        against the flat configuration (`eslint.config.*`) of the project it runs from.
        """
    )

    default_version = "eslint@9.39.5"

    skip = SkipOption("lint")
    args = ArgsListOption(example="--no-warn-ignored --no-inline-config")

    def config_request(self, dirs: Iterable[str]) -> ConfigFilesRequest:
        """Every flat configuration and suppressions file from the build root down to each
        source's directory: ESLint reads the nearest configuration from its working directory,
        and the suppressions file beside it."""
        ancestors = {""}
        for directory in dirs:
            parts = directory.split(os.sep) if directory else []
            ancestors.update(os.path.join(*parts[:n]) for n in range(1, len(parts) + 1))
        return ConfigFilesRequest(
            discovery=True,
            check_existence=[
                os.path.join(d, name)
                for d in sorted(ancestors)
                for name in (*CONFIG_NAMES, SUPPRESSIONS)
            ],
        )
