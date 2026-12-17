from __future__ import annotations

import pytest

from mumacros.models import validate_action, validate_macro


def test_validate_keyboard_action_normalizes_key():
    action = validate_action({
        "type": "key_down",
        "time": 0.125,
        "data": {"key": "Key.space"},
    })
    assert action == {
        "type": "key_down",
        "time": 0.125,
        "data": {"key": "Key.space"},
    }


@pytest.mark.parametrize("action", [
    {"type": " ", "time": 0, "data": {}},
    {"type": "wait", "time": -1, "data": {}},
    {"type": "wait", "time": float("nan"), "data": {}},
    {"type": "key_down", "time": 0, "data": {}},
    {"type": "mouse_move", "time": 0, "data": {"x": 1}},
    {"type": "mouse_down", "time": 0, "data": {"x": 1, "y": 2, "button": "sideways"}},
    {"type": "play_sound", "time": 0, "data": {"path": "x.wav", "volume": 1.1}},
    {"type": "win_notification", "time": 0, "data": {"text": " "}},
])
def test_invalid_actions_are_rejected(action):
    with pytest.raises(ValueError):
        validate_action(action)


def test_validate_macro_copies_inputs():
    source = [{"type": "mouse_move", "time": 0, "data": {"x": 1, "y": 2}}]
    result = validate_macro(source)
    result[0]["data"]["x"] = 9
    assert source[0]["data"]["x"] == 1


def test_keyboard_action_removes_repr_quotes_from_key_identifiers():
    action = validate_action({
        "type": "key_down",
        "time": 0.0,
        "data": {"key": "'a'"},
    })
    assert action["data"]["key"] == "a"


def test_unknown_action_payload_is_preserved_for_future_extensions():
    source = {
        "type": "future_action",
        "time": 0.125,
        "data": ["opaque", 7, {"enabled": True}],
    }
    assert validate_action(source) == source


def test_find_template_defaults_match_the_property_panel_defaults():
    action = validate_action({"type": "find_template", "time": 1.25, "data": {}})
    assert action["data"] == {
        "path": "",
        "grayscale": True,
        "click": True,
        "random_area": True,
        "key_press": None,
        "press_time": 0.05,
        "timeout": 3.0,
        "threshold": 0.8,
        "refresh_rate": 0.05,
    }


@pytest.mark.parametrize("data", [
    {"path": "", "grayscale": "yes"},
    {"path": "", "click": 1},
    {"path": "", "random_area": None},
    {"path": "", "press_time": -0.01},
    {"path": "", "timeout": float("inf")},
    {"path": "", "threshold": 1.01},
    {"path": "", "refresh_rate": 0.0},
])
def test_invalid_template_search_options_are_rejected(data):
    with pytest.raises(ValueError):
        validate_action({"type": "find_template", "time": 0, "data": data})


def test_find_template_key_press_accepts_none_and_normalizes_key_name():
    empty = validate_action({
        "type": "find_template", "time": 0, "data": {"key_press": " "}
    })
    named = validate_action({
        "type": "find_template", "time": 0, "data": {"key_press": "'Key.enter'"}
    })
    assert empty["data"]["key_press"] is None
    assert named["data"]["key_press"] == "Key.enter"


@pytest.mark.parametrize("value", [123, True, [], {}])
def test_find_template_rejects_non_string_key_press(value):
    with pytest.raises(ValueError, match="key_press"):
        validate_action({
            "type": "find_template", "time": 0, "data": {"key_press": value}
        })
