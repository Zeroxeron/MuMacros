from __future__ import annotations

import importlib.util
import struct
import sys
import types
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT_ROOT / "build" / "embed_icon.py"
SPEC = importlib.util.spec_from_file_location("mumacros_build_embed_icon", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
embed_icon_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(embed_icon_module)


def make_ico(entries: list[tuple[int, int, bytes]]) -> bytes:
    header = struct.pack("<HHH", 0, 1, len(entries))
    directory = bytearray()
    payload = bytearray()
    offset = 6 + len(entries) * 16
    for width, height, image in entries:
        directory.extend(struct.pack(
            "<BBBBHHII",
            width if width < 256 else 0,
            height if height < 256 else 0,
            0, 0, 1, 32, len(image), offset,
        ))
        payload.extend(image)
        offset += len(image)
    return header + bytes(directory) + bytes(payload)


def test_parse_ico_and_build_group_preserves_each_image(tmp_path):
    path = tmp_path / "multi.ico"
    path.write_bytes(make_ico([(16, 16, b"small"), (32, 32, b"large")]))

    images = embed_icon_module.parse_ico(path)
    group = embed_icon_module.build_group_icon(images)

    assert [image.data for image in images] == [b"small", b"large"]
    reserved, image_type, count = struct.unpack_from("<HHH", group, 0)
    assert (reserved, image_type, count) == (0, 1, 2)
    first_resource_id = struct.unpack_from("<H", group, 6 + 12)[0]
    second_resource_id = struct.unpack_from("<H", group, 6 + 14 + 12)[0]
    assert (first_resource_id, second_resource_id) == (1, 2)


def test_parse_ico_rejects_bad_header(tmp_path):
    path = tmp_path / "bad.ico"
    path.write_bytes(b"not an ico")
    try:
        embed_icon_module.parse_ico(path)
    except ValueError as exc:
        assert "valid Windows ICO" in str(exc) or "too short" in str(exc)
    else:
        raise AssertionError("Invalid ICO was accepted")


def test_embed_icon_writes_group_and_all_images(monkeypatch, tmp_path):
    executable = tmp_path / "MuMacros.exe"
    executable.write_bytes(b"fake pe")
    icon_file = tmp_path / "icon.ico"
    icon_file.write_bytes(make_ico([(16, 16, b"a"), (32, 32, b"b")]))

    calls = []
    fake_api = types.ModuleType("win32api")
    fake_api.BeginUpdateResource = lambda path, delete: calls.append(("begin", path, delete)) or 123
    fake_api.UpdateResource = lambda handle, kind, name, data: calls.append(
        ("update", handle, kind, name, data)
    )
    fake_api.EndUpdateResource = lambda handle, discard: calls.append(
        ("end", handle, discard)
    )
    monkeypatch.setitem(sys.modules, "win32api", fake_api)

    embed_icon_module.embed_icon(executable, icon_file)

    update_calls = [call for call in calls if call[0] == "update"]
    assert [(call[2], call[3]) for call in update_calls] == [
        (embed_icon_module.RT_ICON, 1),
        (embed_icon_module.RT_ICON, 2),
        (embed_icon_module.RT_GROUP_ICON, 1),
    ]
    assert calls[-1] == ("end", 123, False)


def test_embed_icon_discards_resource_update_on_failure(monkeypatch, tmp_path):
    executable = tmp_path / "MuMacros.exe"
    executable.write_bytes(b"fake pe")
    icon_file = tmp_path / "icon.ico"
    icon_file.write_bytes(make_ico([(16, 16, b"a")]))

    calls = []
    fake_api = types.ModuleType("win32api")
    fake_api.BeginUpdateResource = lambda path, delete: 456

    def fail_update(*_args):
        raise OSError("resource write failed")

    fake_api.UpdateResource = fail_update
    fake_api.EndUpdateResource = lambda handle, discard: calls.append((handle, discard))
    monkeypatch.setitem(sys.modules, "win32api", fake_api)

    try:
        embed_icon_module.embed_icon(executable, icon_file)
    except OSError as exc:
        assert "resource write failed" in str(exc)
    else:
        raise AssertionError("The resource update failure was swallowed")

    assert calls == [(456, True)]


def test_installer_and_shortcuts_use_the_application_icon():
    installer = (PROJECT_ROOT / "build" / "installer.iss").read_text(encoding="utf-8")
    assert "SetupIconFile=..\\icon.ico" in installer
    assert 'IconFilename: "{app}\\icon.ico"' in installer
