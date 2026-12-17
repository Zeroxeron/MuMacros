from __future__ import annotations

import json

from mumacros.config import DEFAULT_SETTINGS, SettingsStore


def test_defaults_are_v060_lossless_mmz_and_direct_sender():
    assert DEFAULT_SETTINGS["app_version"] == "0.6.0"
    assert DEFAULT_SETTINGS["macro_saving_mode"] == "mmz"
    assert DEFAULT_SETTINGS["input_sampling"] == "lossless"
    assert DEFAULT_SETTINGS["update_live"] is True
    assert DEFAULT_SETTINGS["input_sender"] == "direct"


def test_settings_save_and_load(tmp_path):
    path = tmp_path / "launch_settings.json"
    store = SettingsStore(path)
    settings = store.load()
    settings.update({
        "loop_count": 12,
        "infinite": True,
        "window_target": {"title": "Test Window", "hwnd": 1234},
        "screen_mode": False,
        "capture_mouse": False,
        "macro_saving_mode": "json",
        "input_sampling": "balanced",
        "update_live": False,
        "input_sender": "simple",
    })
    store.save(settings)
    loaded = store.load()
    assert loaded["loop_count"] == 12
    assert loaded["infinite"] is True
    assert loaded["window_target"] == {"title": "Test Window", "hwnd": 1234}
    assert loaded["screen_mode"] is False
    assert loaded["capture_mouse"] is False
    assert loaded["macro_saving_mode"] == "json"
    assert loaded["input_sampling"] == "balanced"
    assert loaded["update_live"] is False
    assert loaded["input_sender"] == "simple"
    assert loaded["app_version"] == "0.6.0"


def test_legacy_repr_quotes_are_removed_from_key_settings(tmp_path):
    path = tmp_path / "launch_settings.json"
    path.write_text(json.dumps({"key_capture": "'c'", "key_macro": '"Key.f2"'}), encoding="utf-8")
    settings = SettingsStore(path).load()
    assert settings["key_capture"] == "c"
    assert settings["key_macro"] == "Key.f2"


def test_invalid_settings_fall_back_to_safe_defaults(tmp_path):
    path = tmp_path / "launch_settings.json"
    path.write_text(json.dumps({
        "loop_count": "not-a-number",
        "macro_saving_mode": "pickle",
        "input_sampling": "unbounded",
        "input_sender": "unknown",
        "update_live": "true",
        "window_target": {"hwnd": "not an int"},
    }), encoding="utf-8")
    settings = SettingsStore(path).load()
    assert settings["loop_count"] == 1
    assert settings["macro_saving_mode"] == "mmz"
    assert settings["input_sampling"] == "lossless"
    assert settings["input_sender"] == "direct"
    assert settings["update_live"] is True
    assert settings["window_target"] is None


def test_settings_validation_handles_unexpected_unhashable_values():
    from mumacros.config import SettingsStore

    settings = SettingsStore.validate({
        "macro_saving_mode": ["mmz"],
        "input_sampling": {"mode": "lossless"},
        "window_target": {"title": "invalid", "hwnd": -1},
        "current_macro": None,
    })
    assert settings["macro_saving_mode"] == "mmz"
    assert settings["input_sampling"] == "lossless"
    assert settings["window_target"] is None
    assert settings["current_macro"] == "new_macro"


def test_invalid_or_duplicate_hotkeys_fall_back_to_distinct_defaults():
    settings = SettingsStore.validate({
        "key_capture": None,
        "key_macro": "Key.f1",
    })
    assert settings["key_capture"] == "Key.f1"
    assert settings["key_macro"] == "Key.f2"

    settings = SettingsStore.validate({
        "key_capture": "Key.f2",
        "key_macro": "Key.f2",
    })
    assert settings["key_capture"] == "Key.f2"
    assert settings["key_macro"] == "Key.f1"


def test_direct_sender_is_a_supported_persisted_sender(tmp_path):
    path = tmp_path / "launch_settings.json"
    store = SettingsStore(path)
    settings = store.load()
    settings["input_sender"] = "direct"
    store.save(settings)
    assert store.load()["input_sender"] == "direct"


def test_simple_sender_is_an_explicitly_selectable_sender():
    assert SettingsStore.validate({"input_sender": "simple"})["input_sender"] == "simple"


def test_legacy_sender_names_migrate_to_current_labels(tmp_path):
    path = tmp_path / "launch_settings.json"
    path.write_text(
        json.dumps({"app_version": "4.2.0", "input_sender": "pynput"}),
        encoding="utf-8",
    )
    store = SettingsStore(path)
    assert store.load()["input_sender"] == "simple"

    path.write_text(
        json.dumps({"app_version": "0.5b", "input_sender": "pydirectinput"}),
        encoding="utf-8",
    )
    assert store.load()["input_sender"] == "direct"


def test_default_time_difference_is_validated_and_persisted(tmp_path):
    path = tmp_path / "launch_settings.json"
    store = SettingsStore(path)
    settings = store.load()
    assert settings["default_time_difference"] == 0.1
    settings["default_time_difference"] = 0.25
    store.save(settings)
    assert store.load()["default_time_difference"] == 0.25

    assert SettingsStore.validate({"default_time_difference": -1})[
        "default_time_difference"
    ] == 0.1
