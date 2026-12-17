from __future__ import annotations

import pytest

from mumacros.storage.repository import MacroRepository


ACTIONS = [
    {"type": "mouse_move", "time": 0.000123456789012345, "data": {"x": 10, "y": 20}},
    {"type": "key_down", "time": 0.5, "data": {"key": "Key.space"}},
    {"type": "key_up", "time": 0.75, "data": {"key": "Key.space"}},
    {"type": "win_notification", "time": 1.0, "data": {"text": "hello, world"}},
]


@pytest.mark.parametrize("mode", ["csv", "json", "mmz"])
def test_repository_round_trip_all_formats(tmp_path, mode):
    repository = MacroRepository(tmp_path / "macros")
    path = repository.save("macro one", ACTIONS, mode)
    assert path.suffix == f".{mode}"
    assert repository.load("macro one", mode) == ACTIONS


def test_repository_prefers_requested_format_then_falls_back(tmp_path):
    repository = MacroRepository(tmp_path)
    repository.save("same", ACTIONS, "json")
    assert repository.load("same", "mmz") == ACTIONS


@pytest.mark.parametrize("name", [
    "../escape", "..", "CON", "NUL", "bad/name", "bad\\name", "",
])
def test_repository_rejects_unsafe_names(tmp_path, name):
    repository = MacroRepository(tmp_path)
    with pytest.raises(ValueError):
        repository.save(name, ACTIONS, "mmz")


def test_repository_rejects_legacy_csv_schema(tmp_path):
    repository = MacroRepository(tmp_path)
    (tmp_path / "legacy.csv").write_text("type,time,data\nkeyp,0,a\n", encoding="utf-8")
    with pytest.raises(ValueError, match="v0.4"):
        repository.load("legacy", "csv")


def test_list_macros_deduplicates_manually_imported_variants(tmp_path):
    repository = MacroRepository(tmp_path)
    (tmp_path / "same.mmz").write_bytes(b"not decoded by list operation")
    (tmp_path / "same.json").write_text("{}", encoding="utf-8")
    (tmp_path / "another.csv").write_text("", encoding="utf-8")
    assert repository.list_macros() == ["another", "same"]


def test_saving_in_new_format_replaces_stale_variants(tmp_path):
    repository = MacroRepository(tmp_path)
    old_actions = ACTIONS
    new_actions = [{"type": "wait", "time": 0.0, "data": {"duration": 2.0}}]
    json_path = repository.save("single", old_actions, "json")
    assert json_path.is_file()

    mmz_path = repository.save("single", new_actions, "mmz")
    assert mmz_path.is_file()
    assert not json_path.exists()
    assert repository.load("single", "json") == new_actions


def test_repository_rejects_non_string_storage_modes(tmp_path):
    repository = MacroRepository(tmp_path)
    with pytest.raises(ValueError, match="Unsupported macro storage mode"):
        repository.save("macro", ACTIONS, ["mmz"])
    with pytest.raises(FileNotFoundError):
        repository.load("missing", ["mmz"])
