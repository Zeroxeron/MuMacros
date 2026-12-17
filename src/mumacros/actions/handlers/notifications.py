"""Dependency-free Windows notification-area balloon action."""

from __future__ import annotations

import ctypes
import logging
import os
import threading
from ctypes import wintypes

from ..registry import ActionContext, ActionRegistry

_LOG = logging.getLogger("mumacros")
_NIM_ADD = 0x00000000
_NIM_MODIFY = 0x00000001
_NIM_DELETE = 0x00000002
_NIF_MESSAGE = 0x00000001
_NIF_ICON = 0x00000002
_NIF_TIP = 0x00000004
_NIF_INFO = 0x00000010
_NIIF_INFO = 0x00000001
_ICON_ID = 0x4D4D  # 'MM'
_IDI_APPLICATION = 32512


class _NotifyIconDataW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeout", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", ctypes.c_byte * 16),
        ("hBalloonIcon", wintypes.HICON),
    ]


def register_notification_handlers(registry: ActionRegistry) -> None:
    registry.register("win_notification", send_windows_notification)


def send_windows_notification(action: dict, context: ActionContext) -> None:
    """Show a short native notification-area balloon with built-in Windows APIs.

    This is deliberately best-effort: an unavailable tray host or a rejected
    notification must not stop later actions in the macro.
    """
    if os.name != "nt":
        _warn(context, "Windows notifications are only available on Windows")
        return

    hwnd = int(context.resources.get("notification_hwnd") or 0)
    if not hwnd:
        _warn(context, "Windows notification skipped: application window handle unavailable")
        return

    message = str(action.get("data", {}).get("text", "")).strip()
    if not message:
        return

    try:
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(_NotifyIconDataW)]
        shell32.Shell_NotifyIconW.restype = wintypes.BOOL
        user32.LoadIconW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        user32.LoadIconW.restype = wintypes.HICON

        icon = user32.LoadIconW(None, ctypes.c_void_p(_IDI_APPLICATION))
        data = _NotifyIconDataW()
        data.cbSize = ctypes.sizeof(_NotifyIconDataW)
        data.hWnd = wintypes.HWND(hwnd)
        data.uID = _ICON_ID
        data.uFlags = _NIF_ICON | _NIF_TIP
        data.hIcon = icon
        data.szTip = "MuMacros"

        added = bool(shell32.Shell_NotifyIconW(_NIM_ADD, ctypes.byref(data)))
        if not added:
            # The icon may already be registered from a previous notification.
            if not shell32.Shell_NotifyIconW(_NIM_MODIFY, ctypes.byref(data)):
                raise ctypes.WinError(ctypes.get_last_error())

        data.uFlags = _NIF_INFO
        data.szInfoTitle = "MuMacros"
        data.szInfo = message[:255]
        data.uTimeout = 10000
        data.dwInfoFlags = _NIIF_INFO
        if not shell32.Shell_NotifyIconW(_NIM_MODIFY, ctypes.byref(data)):
            raise ctypes.WinError(ctypes.get_last_error())

        def remove_icon() -> None:
            try:
                shell32.Shell_NotifyIconW(_NIM_DELETE, ctypes.byref(data))
            except Exception:
                _LOG.debug("Unable to remove notification icon", exc_info=True)

        previous_timer = context.resources.get("notification_timer")
        if previous_timer is not None:
            previous_timer.cancel()
        timer = threading.Timer(15.0, remove_icon)
        timer.daemon = True
        context.resources["notification_timer"] = timer
        timer.start()
    except Exception as exc:
        _warn(context, f"Windows notification was skipped: {exc}")


def _warn(context: ActionContext, message: str) -> None:
    logger = context.logger or _LOG
    try:
        logger.warning("%s", message)
    except Exception:
        pass
