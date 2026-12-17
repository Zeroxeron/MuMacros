from __future__ import annotations

import sys
import types

from mumacros.platform.windows import focus_window


def test_focus_window_restores_and_foregrounds_target(monkeypatch):
    calls = []
    win32api = types.ModuleType("win32api")
    win32api.GetCurrentThreadId = lambda: 10
    win32con = types.ModuleType("win32con")
    win32con.SW_RESTORE = 9
    win32con.SW_SHOW = 5
    win32gui = types.ModuleType("win32gui")
    win32gui.IsWindow = lambda hwnd: hwnd == 200
    win32gui.IsIconic = lambda hwnd: True
    win32gui.ShowWindow = lambda hwnd, command: calls.append(("show", hwnd, command))
    win32gui.GetForegroundWindow = lambda: foreground[0]
    win32gui.BringWindowToTop = lambda hwnd: calls.append(("top", hwnd))

    def set_foreground(hwnd):
        calls.append(("foreground", hwnd))
        foreground[0] = hwnd

    win32gui.SetForegroundWindow = set_foreground
    win32gui.SetActiveWindow = lambda hwnd: calls.append(("active", hwnd))
    win32process = types.ModuleType("win32process")
    win32process.GetWindowThreadProcessId = lambda hwnd: (20 if hwnd == 200 else 30, 1)
    win32process.AttachThreadInput = lambda first, second, attach: calls.append(
        ("attach", first, second, attach)
    )
    foreground = [300]

    monkeypatch.setitem(sys.modules, "win32api", win32api)
    monkeypatch.setitem(sys.modules, "win32con", win32con)
    monkeypatch.setitem(sys.modules, "win32gui", win32gui)
    monkeypatch.setitem(sys.modules, "win32process", win32process)

    focus_window(200)

    assert ("show", 200, win32con.SW_RESTORE) in calls
    assert ("foreground", 200) in calls
    assert foreground[0] == 200
    assert ("attach", 10, 20, True) in calls
    assert ("attach", 10, 30, True) in calls
    assert ("attach", 10, 30, False) in calls
    assert ("attach", 10, 20, False) in calls


def test_focus_window_rejects_stale_hwnd(monkeypatch):
    win32api = types.ModuleType("win32api")
    win32con = types.ModuleType("win32con")
    win32gui = types.ModuleType("win32gui")
    win32gui.IsWindow = lambda hwnd: False
    win32process = types.ModuleType("win32process")
    monkeypatch.setitem(sys.modules, "win32api", win32api)
    monkeypatch.setitem(sys.modules, "win32con", win32con)
    monkeypatch.setitem(sys.modules, "win32gui", win32gui)
    monkeypatch.setitem(sys.modules, "win32process", win32process)

    import pytest
    with pytest.raises(ValueError, match="no longer available"):
        focus_window(123)
