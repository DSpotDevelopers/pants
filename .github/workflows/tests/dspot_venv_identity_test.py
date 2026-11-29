# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""The development venv belongs to one real interpreter installation."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


def test_venv_identity_follows_the_real_interpreter(tmp_path: Path) -> None:
    interpreters = []
    for name in ("first", "second"):
        target = tmp_path / name / "python"
        target.parent.mkdir()
        shutil.copy2(Path(sys.executable).resolve(), target)
        interpreters.append(target)
    alias = tmp_path / "alias"
    alias.symlink_to(interpreters[0])

    def venv(python: Path) -> str:
        return subprocess.check_output(
            ["bash", "-c", "source build-support/pants_venv; venv_dir"],
            env={**os.environ, "PY": str(python), "PYTHONHOME": sys.base_prefix},
            text=True,
        ).strip()

    assert venv(interpreters[0]) == venv(alias), "aliases share the same interpreter"
    assert venv(interpreters[0]) != venv(interpreters[1]), (
        "different installations must not share a venv"
    )
