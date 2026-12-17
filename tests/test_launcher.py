from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("mumacros_test_launcher", PROJECT_ROOT / "main.py")
assert SPEC is not None and SPEC.loader is not None
launcher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(launcher)


def test_source_launch_uses_source_project_directory(monkeypatch):
    monkeypatch.setattr(sys, "executable", "/usr/bin/python3")
    assert launcher._get_project_root() == (PROJECT_ROOT / "main.py").resolve().parent


def test_compiled_launch_uses_executable_directory(monkeypatch):
    monkeypatch.setattr(sys, "executable", "/opt/MuMacros/MuMacros.exe")
    assert launcher._get_project_root() == Path("/opt/MuMacros").resolve()


def test_launch_settings_is_valid_versioned_json():
    import json

    settings = json.loads((PROJECT_ROOT / "launch_settings.json").read_text(encoding="utf-8"))
    assert settings["app_version"] == "0.6.1"
    assert settings["input_sender"] == "direct"
    assert settings["loop_count"] == 1


def test_packaged_smoke_test_constructs_real_window_without_global_hooks():
    source = (PROJECT_ROOT / "main.py").read_text(encoding="utf-8")
    assert "MuMacrosWindow(smoke_root, enable_global_hooks=False)" in source
    assert "pynput._util.win32_vks" in source
    assert "window.settings_dialog.dialog.close()" in source
    assert "tempfile.TemporaryDirectory" in source
