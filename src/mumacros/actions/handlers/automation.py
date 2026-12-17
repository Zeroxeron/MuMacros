"""Optional automation actions that must never stop macro playback."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from ..registry import ActionContext, ActionRegistry


def register_automation_handlers(registry: ActionRegistry) -> None:
    registry.register("run_script", run_script)
    registry.register("activate_window", activate_window)
    registry.register("close_window", close_window)


def _warn_nonfatal(context: ActionContext, action_type: str, exc: Exception) -> None:
    """Record an optional action failure without stopping macro playback."""
    logger = context.logger
    if logger is not None:
        try:
            logger.warning("Action %s was skipped: %s", action_type, exc)
        except Exception:
            pass


def run_script(action: dict, context: ActionContext) -> None:
    """Launch a Python script in a separate interpreter without blocking playback."""
    try:
        path = Path(action["data"]["path"]).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Python script does not exist: {path}")
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0
        subprocess.Popen(
            [sys.executable, str(path)],
            cwd=str(path.parent),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=(os.name != "nt"),
            creationflags=creationflags,
        )
    except Exception as exc:
        _warn_nonfatal(context, "run_script", exc)


def activate_window(action: dict, context: ActionContext) -> None:
    """Bring a window to the foreground by HWND or visible title."""
    try:
        from ...platform.windows import focus_window, resolve_window

        hwnd = resolve_window(action["data"]["target"])
        focus_window(hwnd)
    except Exception as exc:
        _warn_nonfatal(context, "activate_window", exc)


def close_window(action: dict, context: ActionContext) -> None:
    """Request a graceful WM_CLOSE by HWND or visible title."""
    try:
        if os.name != "nt":
            raise RuntimeError("Window close actions are supported on Windows only")
        import win32con
        import win32gui
        from ...platform.windows import resolve_window

        hwnd = resolve_window(action["data"]["target"])
        # pywin32's PostMessage wrapper returns None on success on some
        # releases; let its raised win32 error signal failure instead of
        # treating a successful None return as a rejected request.
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
    except Exception as exc:
        _warn_nonfatal(context, "close_window", exc)
