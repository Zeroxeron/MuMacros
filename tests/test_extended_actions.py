from __future__ import annotations

import logging
import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from mumacros.actions.registry import ActionContext, ActionRegistry
from mumacros.models import action_summary, validate_action
from mumacros.playback.engine import PlaybackEngine


def _context(tmp_path: Path, **kwargs) -> ActionContext:
    return ActionContext(
        stop_event=threading.Event(),
        logger=logging.getLogger("test-extended-actions"),
        resources={"project_root": tmp_path},
        **kwargs,
    )


def test_new_action_models_validate_and_summarize():
    actions = [
        {"type": "run_script", "time": 0, "data": {"path": "task.py"}},
        {"type": "activate_window", "time": 1, "data": {"target": "Notepad"}},
        {"type": "close_window", "time": 2, "data": {"target": "123456"}},
        {"type": "screenshot", "time": 3, "data": {}},
        {"type": "screenshot", "time": 4, "data": {"path": "captures", "format": "jpg"}},
    ]
    normalized = [validate_action(action) for action in actions]
    assert normalized[3]["data"] == {"path": "", "format": "png"}
    assert normalized[4]["data"] == {"path": "captures", "format": "jpg"}
    assert "task.py" in action_summary(normalized[0])
    assert "Notepad" in action_summary(normalized[1])
    assert "screenshots/png" in action_summary(normalized[3])


def test_new_action_model_rejects_missing_required_values():
    with pytest.raises(ValueError):
        validate_action({"type": "run_script", "time": 0, "data": {"path": ""}})
    with pytest.raises(ValueError):
        validate_action({"type": "activate_window", "time": 0, "data": {"target": " "}})
    with pytest.raises(ValueError):
        validate_action({"type": "screenshot", "time": 0, "data": {"format": "gif"}})


def test_run_script_launches_without_waiting(monkeypatch, tmp_path):
    from mumacros.actions.handlers import automation

    script = tmp_path / "work.py"
    script.write_text("print('ok')", encoding="utf-8")
    calls = []
    monkeypatch.setattr(automation.subprocess, "Popen", lambda *a, **k: calls.append((a, k)))
    action = validate_action({"type": "run_script", "time": 0, "data": {"path": str(script)}})
    automation.run_script(action, _context(tmp_path))
    assert len(calls) == 1
    assert calls[0][0][0][1] == str(script.resolve())
    assert calls[0][1]["cwd"] == str(tmp_path)


def test_run_script_failure_is_nonfatal(monkeypatch, tmp_path):
    from mumacros.actions.handlers import automation

    monkeypatch.setattr(
        automation.subprocess,
        "Popen",
        lambda *a, **k: (_ for _ in ()).throw(OSError("process creation blocked")),
    )
    action = validate_action({"type": "run_script", "time": 0, "data": {"path": str(tmp_path / "missing.py")}})
    automation.run_script(action, _context(tmp_path))


def test_activate_window_failure_is_nonfatal(monkeypatch, tmp_path):
    from mumacros.actions.handlers import automation
    from mumacros.platform import windows

    monkeypatch.setattr(windows, "resolve_window", lambda target: 123)
    monkeypatch.setattr(windows, "focus_window", lambda hwnd: (_ for _ in ()).throw(OSError("denied")))
    action = validate_action({"type": "activate_window", "time": 0, "data": {"target": "Notepad"}})
    automation.activate_window(action, _context(tmp_path))


def test_close_window_failure_is_nonfatal_on_unsupported_host(tmp_path):
    from mumacros.actions.handlers.automation import close_window

    action = validate_action({"type": "close_window", "time": 0, "data": {"target": "Notepad"}})
    close_window(action, _context(tmp_path))


def test_screenshot_saves_sequential_names_and_uses_custom_directory(monkeypatch, tmp_path):
    import cv2
    from mumacros.actions.handlers.media import save_screenshot

    writes = []
    monkeypatch.setattr(cv2, "imwrite", lambda name, image: writes.append((name, image.shape)) or True)
    frame = SimpleNamespace(image=np.zeros((3, 4, 3), dtype=np.uint8), origin=(0, 0))
    action = validate_action({"type": "screenshot", "time": 0, "data": {"path": "captures", "format": "jpg"}})
    context = _context(tmp_path, frame_provider=lambda: frame)
    save_screenshot(action, context)
    save_screenshot(action, context)

    assert writes == [
        (str(tmp_path / "captures" / "s_1.jpg"), (3, 4, 3)),
        (str(tmp_path / "captures" / "s_2.jpg"), (3, 4, 3)),
    ]


def test_screenshot_failure_is_nonfatal(tmp_path):
    from mumacros.actions.handlers.media import save_screenshot

    action = validate_action({"type": "screenshot", "time": 0, "data": {}})
    context = _context(tmp_path, frame_provider=lambda: (_ for _ in ()).throw(OSError("capture failed")))
    save_screenshot(action, context)


def test_optional_actions_never_abort_the_remaining_macro(monkeypatch, tmp_path):
    from mumacros.actions.handlers import automation

    monkeypatch.setattr(
        automation.subprocess,
        "Popen",
        lambda *a, **k: (_ for _ in ()).throw(OSError("no process")),
    )
    actions = [
        {"type": "run_script", "time": 0, "data": {"path": str(tmp_path / "missing.py")}},
        {"type": "activate_window", "time": 0, "data": {"target": "missing"}},
        {"type": "close_window", "time": 0, "data": {"target": "missing"}},
        {"type": "screenshot", "time": 0, "data": {}},
        {"type": "wait", "time": 0, "data": {"duration": 0}},
    ]
    result = PlaybackEngine(ActionRegistry.with_builtins(), _context(tmp_path)).run(
        actions, threading.Event(), loop_count=1
    )
    assert result.completed_loops == 1
    assert result.executed_actions == 5
    assert result.cancelled is False


def test_activate_window_resolves_and_focuses_target(monkeypatch, tmp_path):
    from mumacros.actions.handlers import automation
    from mumacros.platform import windows

    focused = []
    monkeypatch.setattr(windows, "resolve_window", lambda target: 9876)
    monkeypatch.setattr(windows, "focus_window", lambda hwnd: focused.append(hwnd))
    action = validate_action({
        "type": "activate_window", "time": 0, "data": {"target": "Sample Window"}
    })

    automation.activate_window(action, _context(tmp_path))
    assert focused == [9876]


def test_close_window_posts_graceful_close(monkeypatch, tmp_path):
    import sys
    import types
    from mumacros.actions.handlers import automation
    from mumacros.platform import windows

    posts = []
    monkeypatch.setattr(automation.os, "name", "nt")
    monkeypatch.setattr(windows, "resolve_window", lambda target: 4321)
    fake_con = types.ModuleType("win32con")
    fake_con.WM_CLOSE = 0x0010
    fake_gui = types.ModuleType("win32gui")
    fake_gui.PostMessage = lambda *args: posts.append(args)  # pywin32 success may return None
    monkeypatch.setitem(sys.modules, "win32con", fake_con)
    monkeypatch.setitem(sys.modules, "win32gui", fake_gui)
    action = validate_action({
        "type": "close_window", "time": 0, "data": {"target": "4321"}
    })

    automation.close_window(action, _context(tmp_path))
    assert posts == [(4321, 0x0010, 0, 0)]


def test_screenshot_default_directory_and_png_format(monkeypatch, tmp_path):
    import cv2
    from mumacros.actions.handlers.media import save_screenshot

    writes = []
    monkeypatch.setattr(cv2, "imwrite", lambda name, image: writes.append(name) or True)
    frame = SimpleNamespace(image=np.zeros((2, 2, 3), dtype=np.uint8), origin=(0, 0))
    action = validate_action({"type": "screenshot", "time": 0, "data": {}})

    save_screenshot(action, _context(tmp_path, frame_provider=lambda: frame))
    assert writes == [str(tmp_path / "screenshots" / "s_1.png")]


def test_new_action_payloads_roundtrip_through_all_macro_formats(tmp_path):
    from mumacros.storage.repository import MacroRepository

    actions = [
        validate_action({
            "type": "run_script", "time": 0.1, "data": {"path": "tools/task.py"}
        }),
        validate_action({
            "type": "activate_window", "time": 0.2, "data": {"target": "Editor"}
        }),
        validate_action({
            "type": "close_window", "time": 0.3, "data": {"target": "12345"}
        }),
        validate_action({
            "type": "screenshot", "time": 0.4, "data": {"path": "captures", "format": "jpg"}
        }),
    ]

    repository = MacroRepository(tmp_path / "macros")
    for mode in ("mmz", "json", "csv"):
        name = f"actions_{mode}"
        repository.save(name, actions, mode)
        assert repository.load(name, mode) == actions


def test_native_windows_notification_is_registered_and_optional(monkeypatch, tmp_path):
    from mumacros.actions.handlers import notifications

    registry = ActionRegistry.with_builtins()
    assert registry.supports("win_notification")

    # The notification action is best-effort on unsupported platforms and
    # must not depend on importing an optional third-party notification lib.
    monkeypatch.setattr(notifications, "os", SimpleNamespace(name="posix"))
    action = {"type": "win_notification", "time": 0, "data": {"text": "Hello"}}
    notifications.send_windows_notification(action, _context(tmp_path))
