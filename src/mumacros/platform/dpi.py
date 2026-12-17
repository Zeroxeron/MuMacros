"""Windows DPI-awareness setup for consistent capture/injection coordinates."""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes


def enable_per_monitor_dpi_awareness() -> bool:
    """Enable per-monitor DPI awareness before creating any Qt windows.

    pynput's Windows listener reports physical desktop coordinates. Keeping the
    process per-monitor aware ensures its mouse controller injects coordinates
    in the same coordinate space, including on scaled and mixed-DPI displays.
    Returns False on non-Windows platforms and True when awareness is already
    configured or was successfully enabled.
    """
    if os.name != "nt":
        return False

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    try:
        set_context = user32.SetProcessDpiAwarenessContext
        set_context.argtypes = (wintypes.HANDLE,)
        set_context.restype = wintypes.BOOL
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 is the pseudo-handle -4.
        if set_context(wintypes.HANDLE(-4)):
            return True
        error = ctypes.get_last_error()
        if error == 5:  # ERROR_ACCESS_DENIED: awareness was set by a manifest/host.
            return True
    except AttributeError:
        pass

    # Windows 8.1 fallback: PROCESS_PER_MONITOR_DPI_AWARE = 2.
    try:
        shcore = ctypes.WinDLL("shcore", use_last_error=True)
        set_awareness = shcore.SetProcessDpiAwareness
        set_awareness.argtypes = (ctypes.c_int,)
        set_awareness.restype = ctypes.c_long
        result = int(set_awareness(2))
        if result == 0:  # S_OK
            return True
        if result == -2147024891:  # E_ACCESSDENIED: already configured.
            return True
    except (AttributeError, OSError):
        pass

    # Last fallback for older Windows versions. This is system-DPI awareness,
    # which is less accurate on mixed-DPI setups but still avoids virtualization
    # on the primary display.
    try:
        set_legacy = user32.SetProcessDPIAware
        set_legacy.argtypes = ()
        set_legacy.restype = wintypes.BOOL
        return bool(set_legacy()) or ctypes.get_last_error() == 5
    except AttributeError:
        return False
