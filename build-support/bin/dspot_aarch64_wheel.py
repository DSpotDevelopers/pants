# Copyright 2026 Pants project contributors (see CONTRIBUTORS.md).
# Licensed under the Apache License, Version 2.0 (see LICENSE).

"""The release's linux_aarch64 wheel, from its linux_x86_64 wheel and the natives cross-built for aarch64.

`release.py build-wheels` packages pantsbuild.pants with the running interpreter's platform, and the running Pants loads
the checkout's own native engine, so one build cannot package another machine's natives. Everything else in the wheel is
the same Python for both machines: this keeps it, replaces the four native files with the aarch64 builds, names the
wheel's platform linux_aarch64 (its file manylinux2014_aarch64, as release.py names the x86_64 one) and rewrites RECORD.
It refuses a native that is not an aarch64 ELF file, and a wheel without exactly these four natives.

Usage: dspot_aarch64_wheel.py <x86_64 wheel> <directory of aarch64 natives> <output directory>
"""

from __future__ import annotations

import base64
import hashlib
import sys
import zipfile
from pathlib import Path

#: The wheel's native files and the cross-built file that replaces each, by name in the natives directory.
NATIVES = {
    "pants/engine/internals/native_engine.so": "native_engine.so",
    "pants/bin/native_client": "native_client",
    "pants/bin/sandboxer": "sandboxer",
    "pants/bin/pants_lock": "pants_lock",
}
#: ELF e_machine for AArch64.
EM_AARCH64 = 183


def aarch64_elf(data: bytes) -> bool:
    """Whether `data` is a 64-bit little-endian ELF file for AArch64."""
    return (
        data[:4] == b"\x7fELF"
        and data[4] == 2
        and data[5] == 1
        and int.from_bytes(data[18:20], "little") == EM_AARCH64
    )


def record_hash(data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    return f"sha256={digest}"


def repack(wheel: Path, natives: Path, out_dir: Path) -> Path:
    if "_x86_64.whl" not in wheel.name:
        raise SystemExit(f"not an x86_64 wheel: {wheel.name}")
    replacements = {}
    for member, name in NATIVES.items():
        data = (natives / name).read_bytes()
        if not aarch64_elf(data):
            raise SystemExit(f"{natives / name} is not an aarch64 ELF file")
        replacements[member] = data
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / wheel.name.replace("_x86_64.whl", "_aarch64.whl")
    with zipfile.ZipFile(wheel) as source:
        infos = source.infolist()
        found = {info.filename for info in infos} & set(NATIVES)
        if found != set(NATIVES):
            raise SystemExit(f"{wheel.name} lacks natives: {sorted(set(NATIVES) - found)}")
        (record,) = [i.filename for i in infos if i.filename.endswith(".dist-info/RECORD")]
        (wheel_meta,) = [i.filename for i in infos if i.filename.endswith(".dist-info/WHEEL")]
        files: dict[str, bytes] = {}
        for info in infos:
            if info.filename == record:
                continue
            data = replacements.get(info.filename) or source.read(info.filename)
            if info.filename == wheel_meta:
                lines = data.decode().splitlines()
                tags = [line for line in lines if line.startswith("Tag: ")]
                if not tags or not all(line.endswith("-linux_x86_64") for line in tags):
                    raise SystemExit(f"{wheel_meta} names no linux_x86_64 tag: {tags}")
                data = (
                    "\n".join(line.replace("-linux_x86_64", "-linux_aarch64") for line in lines)
                    + "\n"
                ).encode()
            files[info.filename] = data
        rows = [f"{name},{record_hash(data)},{len(data)}" for name, data in files.items()]
        rows.append(f"{record},,")
        files[record] = ("\n".join(rows) + "\n").encode()
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as out:
            for info in infos:
                copy = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                copy.external_attr = info.external_attr
                copy.compress_type = zipfile.ZIP_DEFLATED
                out.writestr(copy, files[info.filename])
    return target


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print(repack(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
