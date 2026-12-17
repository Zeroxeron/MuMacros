"""Audio and image-related actions."""

from __future__ import annotations

import ctypes
import os
import re
from ctypes import wintypes
from pathlib import Path
from typing import Any

from ..registry import ActionContext, ActionHandlerError, ActionRegistry


_ALIAS_RE = re.compile(r"^mumacros_sound_[0-9]+$")


def register_media_handlers(registry: ActionRegistry) -> None:
    registry.register("play_sound", play_sound)
    registry.register("find_template", find_template)
    registry.register("screenshot", save_screenshot)


def _send_mci_command(command: str) -> str:
    """Send one MCI command through Windows' built-in winmm library."""
    if os.name != "nt":
        raise OSError("Sound playback through MCI is available on Windows only")

    winmm = ctypes.WinDLL("winmm", use_last_error=True)
    send = winmm.mciSendStringW
    send.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.UINT, wintypes.HWND]
    send.restype = wintypes.UINT
    output = ctypes.create_unicode_buffer(512)
    result = int(send(command, output, len(output), None))
    if result:
        error_text = ctypes.create_unicode_buffer(512)
        get_error = winmm.mciGetErrorStringW
        get_error.argtypes = [wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
        get_error.restype = wintypes.BOOL
        if get_error(result, error_text, len(error_text)):
            message = error_text.value
        else:
            message = f"MCI error {result}"
        raise OSError(message)
    return output.value


def play_sound(action: dict[str, Any], context: ActionContext) -> None:
    """Play supported Windows media asynchronously without pygame.

    MCI is part of Windows (winmm.dll). Finished aliases are reclaimed the
    next time another sound is played, allowing multiple overlapping sounds
    without keeping a heavyweight multimedia framework in the application.
    """
    path = Path(action["data"]["path"]).expanduser()
    if not path.is_file():
        raise ActionHandlerError(f"Sound file does not exist: {path}")
    if '"' in str(path):
        raise ActionHandlerError("Sound paths cannot contain a double quote")

    try:
        aliases = context.resources.setdefault("mci_sound_aliases", set())
        # Release aliases whose playback has completed. If the device vanished
        # or its state cannot be queried, close it defensively as well.
        for alias in tuple(aliases):
            if not isinstance(alias, str) or not _ALIAS_RE.fullmatch(alias):
                aliases.discard(alias)
                continue
            try:
                mode = _send_mci_command(f"status {alias} mode").strip().lower()
            except OSError:
                mode = "stopped"
            if mode == "stopped":
                try:
                    _send_mci_command(f"close {alias}")
                except OSError:
                    pass
                aliases.discard(alias)

        counter = int(context.resources.get("mci_sound_counter", 0)) + 1
        context.resources["mci_sound_counter"] = counter
        alias = f"mumacros_sound_{counter}"
        _send_mci_command(f'open "{path}" alias {alias}')
        aliases.add(alias)
        try:
            volume = float(action["data"].get("volume", 1.0))
            volume_mci = max(0, min(1000, round(volume * 1000)))
            _send_mci_command(f"setaudio {alias} volume to {volume_mci}")
            _send_mci_command(f"play {alias}")
        except Exception:
            try:
                _send_mci_command(f"close {alias}")
            finally:
                aliases.discard(alias)
            raise
    except Exception as exc:
        raise ActionHandlerError(f"Unable to play sound: {exc}") from exc


def find_template(action: dict, context: ActionContext) -> None:
    # Imported lazily so ordinary macros do not load OpenCV or initialize any
    # screen-capture resources unless this action is actually encountered.
    from ...vision.template_search import execute_template_search

    execute_template_search(action, context)


def save_screenshot(action: dict, context: ActionContext) -> None:
    """Save an on-demand frame as the next s_N image in screenshots/."""
    try:
        if context.frame_provider is None:
            raise RuntimeError("No screen/window capture provider is configured")

        frame = context.frame_provider()
        image = getattr(frame, "image", frame)
        if image is None:
            raise RuntimeError("Screen capture returned no image")

        project_root = Path(context.resources.get("project_root", Path.cwd()))
        output_value = str(action["data"].get("path", "")).strip()
        output_dir = Path(output_value).expanduser() if output_value else project_root / "screenshots"
        if not output_dir.is_absolute():
            output_dir = project_root / output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        image_format = str(action["data"].get("format", "png")).lower()
        extension = "jpg" if image_format == "jpg" else "png"
        counters = context.resources.setdefault("screenshot_counters", {})
        counter_key = (str(output_dir.resolve()), extension)
        index = max(1, int(counters.get(counter_key, 1)))
        while True:
            destination = output_dir / f"s_{index}.{extension}"
            if not destination.exists():
                break
            index += 1
        counters[counter_key] = index + 1

        import cv2
        if not cv2.imwrite(str(destination), image):
            raise OSError(f"Image encoder could not write {destination}")
        if context.logger is not None:
            context.logger.info("Screenshot saved: %s", destination)
    except Exception as exc:
        logger = context.logger
        if logger is not None:
            try:
                logger.warning("Action screenshot was skipped: %s", exc)
            except Exception:
                pass
