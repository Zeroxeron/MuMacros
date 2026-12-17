"""Canonical macro action model and validation helpers.

A macro is an ordered list of dictionaries. Every action has ``type``,
``time`` (seconds from the beginning of playback), and ``data``. Action data
is JSON-compatible so the same model can be used by every storage backend.
"""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Any


ACTION_TYPES = {
    "wait",
    "key_down",
    "key_up",
    "mouse_move",
    "mouse_down",
    "mouse_up",
    "scroll",
    "open_directory",
    "launch_file",
    "play_sound",
    "win_notification",
    "find_template",
    "run_macro",
    "run_script",
    "activate_window",
    "close_window",
    "screenshot",
}

INPUT_ACTION_TYPES = {
    "key_down", "key_up", "mouse_move", "mouse_down", "mouse_up", "scroll"
}


def _require_mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    return value


def _require_nonempty_string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value


def _validate_json_value(value: Any, label: str = "Action data") -> None:
    if value is None or isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{label} contains a non-finite number")
        return
    if isinstance(value, list):
        for item in value:
            _validate_json_value(item, label)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"{label} object keys must be strings")
            _validate_json_value(item, label)
        return
    raise ValueError(f"{label} contains unsupported value type: {type(value).__name__}")


def validate_action(action: Any) -> dict[str, Any]:
    """Validate and return a defensive copy of one canonical action."""
    source = _require_mapping(action, "Action")
    action_type = _require_nonempty_string(source.get("type"), "Action type")
    # Unknown action types are retained as opaque extension actions. Playback
    # execution remains gated by ActionRegistry, which makes the model
    # forward-compatible with additional action plugins.

    try:
        timestamp = float(source.get("time", 0.0))
    except (TypeError, ValueError) as exc:
        raise ValueError("Action time must be a number") from exc
    if not math.isfinite(timestamp) or timestamp < 0:
        raise ValueError("Action time must be a finite, non-negative number")

    data = source.get("data", {})
    data = deepcopy(data)
    if not isinstance(data, (dict, list, str, int, float, bool, type(None))):
        raise ValueError("Action data must contain JSON-compatible values")

    if action_type in {"key_down", "key_up"}:
        data = _require_mapping(data, "Keyboard action data")
        key = _require_nonempty_string(data.get("key"), "Key").strip()
        if len(key) >= 2 and key[0] == key[-1] and key[0] in {"'", '"'}:
            key = key[1:-1]
        if not key:
            raise ValueError("Key must be a non-empty string")
        data["key"] = key
    elif action_type == "mouse_move":
        data = _require_mapping(data, "Mouse movement data")
        data["x"] = _require_int(data.get("x"), "Mouse x")
        data["y"] = _require_int(data.get("y"), "Mouse y")
    elif action_type in {"mouse_down", "mouse_up"}:
        data = _require_mapping(data, "Mouse button data")
        data["x"] = _require_int(data.get("x"), "Mouse x")
        data["y"] = _require_int(data.get("y"), "Mouse y")
        data["button"] = _require_nonempty_string(data.get("button"), "Mouse button").lower()
        if data["button"] not in {"left", "right", "middle", "x1", "x2"}:
            raise ValueError(f"Unsupported mouse button: {data['button']}")
    elif action_type == "scroll":
        data = _require_mapping(data, "Scroll data")
        data["x"] = _require_int(data.get("x"), "Scroll x")
        data["y"] = _require_int(data.get("y"), "Scroll y")
        data["delta"] = _require_int(data.get("delta"), "Scroll delta")
    elif action_type in {"open_directory", "launch_file"}:
        data = _require_mapping(data, f"{action_type} data")
        data["path"] = _require_nonempty_string(data.get("path"), "Path")
    elif action_type == "find_template":
        data = _require_mapping(data, "Template search data")
        path = data.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("Template image path must be a string")
        data["path"] = path.strip()

        key_press = data.get("key_press")
        if key_press is not None:
            if not isinstance(key_press, str):
                raise ValueError("Template search key_press must be a key name or None")
            key_press = key_press.strip()
            if len(key_press) >= 2 and key_press[0] == key_press[-1] and key_press[0] in {"'", '"'}:
                key_press = key_press[1:-1].strip()
            data["key_press"] = key_press or None
        else:
            data["key_press"] = None

        for field_name, default in (
            ("grayscale", True),
            ("click", True),
            ("random_area", True),
        ):
            value = data.get(field_name, default)
            if not isinstance(value, bool):
                raise ValueError(f"Template search option '{field_name}' must be a boolean")
            data[field_name] = value

        for field_name, default, minimum, maximum in (
            ("press_time", 0.05, 0.0, 60.0),
            ("timeout", 3.0, 0.0, 3600.0),
            ("threshold", 0.8, 0.0, 1.0),
            ("refresh_rate", 0.05, 0.001, 60.0),
        ):
            try:
                value = float(data.get(field_name, default))
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Template search '{field_name}' must be a number"
                ) from exc
            if not math.isfinite(value) or not minimum <= value <= maximum:
                raise ValueError(
                    f"Template search '{field_name}' must be between {minimum} and {maximum}"
                )
            data[field_name] = value
    elif action_type == "play_sound":
        data = _require_mapping(data, "Sound data")
        data["path"] = _require_nonempty_string(data.get("path"), "Sound path")
        try:
            volume = float(data.get("volume", 1.0))
        except (TypeError, ValueError) as exc:
            raise ValueError("Sound volume must be a number between 0 and 1") from exc
        if not math.isfinite(volume) or not 0.0 <= volume <= 1.0:
            raise ValueError("Sound volume must be between 0 and 1")
        data["volume"] = volume
    elif action_type == "win_notification":
        data = _require_mapping(data, "Notification data")
        data["text"] = _require_nonempty_string(data.get("text"), "Notification text")
    elif action_type == "run_macro":
        data = _require_mapping(data, "Run macro data")
        data["name"] = _require_nonempty_string(data.get("name"), "Macro name")
    elif action_type == "run_script":
        data = _require_mapping(data, "Run script data")
        data["path"] = _require_nonempty_string(data.get("path"), "Python script path")
    elif action_type in {"activate_window", "close_window"}:
        data = _require_mapping(data, f"{action_type} data")
        data["target"] = _require_nonempty_string(
            data.get("target"), "Window HWND or name"
        )
    elif action_type == "screenshot":
        data = _require_mapping(data, "Screenshot data")
        path = data.get("path", "")
        if path is None:
            path = ""
        if not isinstance(path, str):
            raise ValueError("Screenshot output directory must be a string")
        data["path"] = path.strip()
        image_format = str(data.get("format", "png")).lower().lstrip(".")
        if image_format not in {"png", "jpg"}:
            raise ValueError("Screenshot format must be png or jpg")
        data["format"] = image_format
    elif action_type == "wait":
        if data is None:
            data = {}
        if not isinstance(data, dict):
            raise ValueError("Wait action data must be an object")
        if "duration" in data:
            try:
                duration = float(data["duration"])
            except (TypeError, ValueError) as exc:
                raise ValueError("Wait duration must be a non-negative number") from exc
            if not math.isfinite(duration) or duration < 0:
                raise ValueError("Wait duration must be a finite, non-negative number")
            data["duration"] = duration

    _validate_json_value(data)
    result = {"type": action_type, "time": timestamp, "data": data}
    for key, value in source.items():
        if key not in result:
            _validate_json_value(value, f"Action extension field {key!r}")
            result[key] = deepcopy(value)
    return result


def _require_int(value: Any, label: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be an integer")
    try:
        result = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be an integer") from exc
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"{label} must be an integer")
    return result


def validate_macro(actions: Any) -> list[dict[str, Any]]:
    if not isinstance(actions, list):
        raise ValueError("A macro must be a list of actions")
    return [validate_action(action) for action in actions]


def action_summary(action: dict[str, Any]) -> str:
    """Produce concise UI text for an action."""
    data = action.get("data", {})
    kind = action.get("type", "unknown")
    if kind in {"key_down", "key_up"}:
        detail = data.get("key", "")
    elif kind in {"mouse_move", "mouse_down", "mouse_up", "scroll"}:
        detail = ", ".join(f"{key}={value}" for key, value in data.items())
    elif kind in {"open_directory", "launch_file", "find_template"}:
        detail = data.get("path", "")
    elif kind == "play_sound":
        detail = f"{data.get('path', '')} (volume {data.get('volume', 1.0):.2f})"
    elif kind == "win_notification":
        detail = data.get("text", "")
    elif kind == "run_macro":
        detail = data.get("name", "")
    elif kind == "run_script":
        detail = data.get("path", "")
    elif kind in {"activate_window", "close_window"}:
        detail = data.get("target", "")
    elif kind == "screenshot":
        detail = data.get("path") or f"screenshots/{data.get('format', 'png')}"
    elif kind == "wait" and data.get("duration"):
        detail = f"{data['duration']}s"
    else:
        detail = ""
    return f"{kind}: {detail}" if detail else kind
