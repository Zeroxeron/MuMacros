"""Versioned launch settings persisted as JSON."""

from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any

from .version import CURRENT_VERSION

DEFAULT_SETTINGS: dict[str, Any] = {
    "app_version": CURRENT_VERSION,
    "current_macro": "new_macro",
    "loop_count": 1,
    "infinite": False,
    "window_target": None,
    "screen_mode": True,
    "key_capture": "Key.f1",
    "key_macro": "Key.f2",
    "capture_mouse": True,
    "capture_keyboard": True,
    "macro_saving_mode": "mmz",
    "input_sampling": "lossless",
    "update_live": True,
    "input_sender": "direct",
    "default_time_difference": 0.1,
}

SAVE_MODES = {"csv", "json", "mmz"}
SAMPLING_MODES = {"lossless", "balanced", "reduced", "clicks_only"}
INPUT_SENDERS = {"simple", "direct"}


class SettingsStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        settings = dict(DEFAULT_SETTINGS)
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                settings.update(loaded)
                # Translate sender identifiers used by older builds to the
                # two stable labels exposed by the current Designer UI.
                legacy_sender = loaded.get("input_sender")
                if legacy_sender in {"pydirectinput", "direct"}:
                    settings["input_sender"] = "direct"
                elif legacy_sender in {"pynput", "pyinput", "simple"}:
                    settings["input_sender"] = "simple"
        except FileNotFoundError:
            pass
        except (OSError, json.JSONDecodeError):
            # Keep defaults; a subsequent save replaces a damaged settings file.
            pass
        return self.validate(settings)

    def save(self, settings: dict[str, Any]) -> None:
        normalized = self.validate(settings)
        normalized["app_version"] = CURRENT_VERSION
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(
            prefix=f".{self.path.name}.", suffix=".tmp", dir=self.path.parent
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(normalized, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    @staticmethod
    def validate(settings: dict[str, Any]) -> dict[str, Any]:
        result = dict(DEFAULT_SETTINGS)
        result.update(settings)
        try:
            result["loop_count"] = max(1, min(1_000_000, int(result["loop_count"])))
        except (TypeError, ValueError):
            result["loop_count"] = 1
        for name, default in (
            ("infinite", False),
            ("screen_mode", True),
            ("capture_mouse", True),
            ("capture_keyboard", True),
            ("update_live", True),
        ):
            if not isinstance(result[name], bool):
                result[name] = default

        sender = result.get("input_sender")
        sender_aliases = {
            "pydirectinput": "direct",
            "pynput": "simple",
            "pyinput": "simple",
        }
        if isinstance(sender, str):
            sender = sender_aliases.get(sender, sender)
        result["input_sender"] = sender if sender in INPUT_SENDERS else "direct"

        if not isinstance(result["macro_saving_mode"], str) or result["macro_saving_mode"] not in SAVE_MODES:
            result["macro_saving_mode"] = "mmz"
        if not isinstance(result["input_sampling"], str) or result["input_sampling"] not in SAMPLING_MODES:
            result["input_sampling"] = "lossless"

        try:
            time_difference = float(result.get("default_time_difference", 0.1))
            if not math.isfinite(time_difference) or not 0.0 <= time_difference <= 3600.0:
                raise ValueError
        except (TypeError, ValueError):
            time_difference = 0.1
        result["default_time_difference"] = time_difference

        capture_key = canonical_key_name(result.get("key_capture"))
        macro_key = canonical_key_name(result.get("key_macro"))
        if not _is_valid_key_name(capture_key):
            capture_key = DEFAULT_SETTINGS["key_capture"]
        if not _is_valid_key_name(macro_key) or macro_key == capture_key:
            macro_key = (
                "Key.f1" if capture_key == "Key.f2" else DEFAULT_SETTINGS["key_macro"]
            )
        result["key_capture"] = capture_key
        result["key_macro"] = macro_key

        target = result.get("window_target")
        if not isinstance(target, dict) or not target.get("hwnd"):
            result["window_target"] = None
        else:
            try:
                hwnd = int(target["hwnd"])
                if hwnd <= 0:
                    raise ValueError("Window handle must be positive")
                result["window_target"] = {
                    "title": str(target.get("title", "")),
                    "hwnd": hwnd,
                }
            except (TypeError, ValueError):
                result["window_target"] = None

        current_macro = result.get("current_macro", "new_macro")
        result["current_macro"] = (
            current_macro if isinstance(current_macro, str) and current_macro.strip()
            else "new_macro"
        )
        result["app_version"] = CURRENT_VERSION
        return result


def canonical_key_name(value: Any) -> str:
    """Remove pynput repr quotes while retaining special-key identifiers."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
        text = text[1:-1]
    return text


def _is_valid_key_name(value: str) -> bool:
    if len(value) == 1:
        return True
    if value.startswith("Key."):
        suffix = value[4:]
        return bool(suffix) and suffix.replace("_", "").isalnum()
    if value.startswith("VK_"):
        digits = value[3:]
        return 2 <= len(digits) <= 4 and all(char in "0123456789abcdefABCDEF" for char in digits)
    return False
