"""Embed an ICO file into an existing Windows executable after compilation.

This applies RT_ICON and RT_GROUP_ICON resources through the Windows resource
API without passing Nuitka's ``--windows-icon-from-ico`` option. Keeping icon
resource editing separate avoids modifying Nuitka's generated PySide6
QApplication startup hooks.
"""

from __future__ import annotations

import argparse
import struct
from pathlib import Path
from typing import NamedTuple


RT_ICON = 3
RT_GROUP_ICON = 14


class IconImage(NamedTuple):
    width: int
    height: int
    color_count: int
    reserved: int
    planes: int
    bit_count: int
    data: bytes


def parse_ico(path: str | Path) -> list[IconImage]:
    raw = Path(path).read_bytes()
    if len(raw) < 6:
        raise ValueError("ICO file is too short")

    reserved, image_type, count = struct.unpack_from("<HHH", raw, 0)
    if reserved != 0 or image_type != 1 or count == 0:
        raise ValueError("File is not a valid Windows ICO")

    entry_size = 16
    directory_end = 6 + count * entry_size
    if directory_end > len(raw):
        raise ValueError("ICO directory is truncated")

    result: list[IconImage] = []
    for index in range(count):
        offset = 6 + index * entry_size
        width, height, colors, entry_reserved, planes, bits, size, data_offset = (
            struct.unpack_from("<BBBBHHII", raw, offset)
        )
        data_end = data_offset + size
        if size <= 0 or data_offset < directory_end or data_end > len(raw):
            raise ValueError(f"ICO image entry {index} has an invalid data range")
        result.append(IconImage(
            width, height, colors, entry_reserved, planes, bits,
            raw[data_offset:data_end],
        ))

    return result


def build_group_icon(images: list[IconImage]) -> bytes:
    if not images:
        raise ValueError("At least one icon image is required")
    if len(images) > 0xFFFF:
        raise ValueError("Too many icon images")

    chunks = [struct.pack("<HHH", 0, 1, len(images))]
    for resource_id, image in enumerate(images, start=1):
        chunks.append(struct.pack(
            "<BBBBHHIH",
            image.width,
            image.height,
            image.color_count,
            image.reserved,
            image.planes,
            image.bit_count,
            len(image.data),
            resource_id,
        ))
    return b"".join(chunks)


def embed_icon(executable: str | Path, icon_file: str | Path) -> None:
    executable = Path(executable).resolve()
    icon_file = Path(icon_file).resolve()
    if not executable.is_file():
        raise FileNotFoundError(executable)

    images = parse_ico(icon_file)
    group_data = build_group_icon(images)

    try:
        import win32api
    except ImportError as exc:
        raise RuntimeError("Embedding the executable icon requires pywin32") from exc

    update_handle = win32api.BeginUpdateResource(str(executable), False)
    if not update_handle:
        raise OSError(f"BeginUpdateResource failed for {executable}")

    completed = False
    try:
        for resource_id, image in enumerate(images, start=1):
            win32api.UpdateResource(update_handle, RT_ICON, resource_id, image.data)
        win32api.UpdateResource(update_handle, RT_GROUP_ICON, 1, group_data)
        win32api.EndUpdateResource(update_handle, False)
        completed = True
    finally:
        if not completed:
            try:
                win32api.EndUpdateResource(update_handle, True)
            except Exception:
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("icon", type=Path)
    args = parser.parse_args()
    embed_icon(args.executable, args.icon)
    print(f"Embedded {args.icon} into {args.executable}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
