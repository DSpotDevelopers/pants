# Copyright 2027 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).
from __future__ import annotations

from collections.abc import Iterable
from enum import Enum

from pants.engine.addresses import Address
from pants.engine.target import ExplicitlyProvidedDependencies
from pants.util.strutil import bullet_list, softwrap


class AmbiguityBehavior(Enum):
    """What to do when more than one target owns an inferred dependency and none is chosen."""

    warning = "warning"
    error = "error"


class AmbiguousDependencyError(Exception):
    """More than one target owns a dependency Pants infers, and none was chosen."""


def remaining_ambiguous_owners(
    explicitly_provided_deps: ExplicitlyProvidedDependencies, addresses: Iterable[Address]
) -> tuple[Address, ...]:
    """The owners Pants warns of as ambiguous: none when the target's `dependencies` include one of
    them, or when its `!` ignores leave at most one."""
    if not addresses or explicitly_provided_deps.any_are_covered_by_includes(addresses):
        return ()
    remaining = explicitly_provided_deps.remaining_after_disambiguation(
        addresses, owners_must_be_ancestors=False
    )
    return tuple(sorted(remaining)) if len(remaining) > 1 else ()


def handle_ambiguous_dependencies(
    address: Address,
    ambiguity_behavior: AmbiguityBehavior,
    owners_by_name: Iterable[tuple[str, tuple[Address, ...]]],
    *,
    option: str,
) -> None:
    """Fail when `ambiguity_behavior` says so and a name has more than one owner left.

    No dependency is inferred for such a name, so neither the visibility rules nor
    `--changed-since` would see the link.
    """
    ambiguous = sorted((name, owners) for name, owners in owners_by_name if owners)
    if not ambiguous or ambiguity_behavior is AmbiguityBehavior.warning:
        return
    lines = [
        f"{name}: {', '.join(sorted(str(owner) for owner in owners))}" for name, owners in ambiguous
    ]
    raise AmbiguousDependencyError(
        softwrap(
            f"""
            More than one target owns these files or modules that the target {address} uses, so
            Pants cannot infer which to use:

            {bullet_list(lines)}

            Give each file one owning target, or name the one to use in the target's
            `dependencies` and ignore the others with `!`. `{option} = "warning"` only warns.
            """
        )
    )
