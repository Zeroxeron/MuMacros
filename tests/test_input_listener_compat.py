from __future__ import annotations

import ast
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_mouse_callbacks_accept_pynput_injected_argument():
    source = (PROJECT_ROOT / "src/mumacros/gui/main_window.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    main_window = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "MuMacrosWindow"
    )
    methods = {
        node.name: node for node in main_window.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }

    expected = {
        "_on_mouse_move": 4,
        "_on_mouse_click": 6,
        "_on_mouse_scroll": 6,
    }
    for name, argument_count in expected.items():
        args = methods[name].args
        positional = args.posonlyargs + args.args
        assert len(positional) == argument_count
        assert positional[-1].arg == "_injected"
        assert len(args.defaults) >= 1


def test_pynput_minimum_version_includes_python_313_listener_fix():
    requirements = (PROJECT_ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "pynput>=1.7.8,<2" in requirements


def test_build_checks_the_compiled_executable_before_packaging():
    build_script = (PROJECT_ROOT / "build/build_windows.ps1").read_text(
        encoding="utf-8"
    )
    assert "--include-qt-plugins=platforms,styles,imageformats,iconengines" in build_script
    assert "pynput.mouse._win32" in build_script
    assert "--smoke-test" in build_script
    assert "embed_icon.py" in build_script


def test_main_window_can_disable_global_hooks_for_packaged_smoke_test():
    source = (PROJECT_ROOT / "src/mumacros/gui/main_window.py").read_text(encoding="utf-8")
    assert "enable_global_hooks: bool = True" in source
    assert "if self._enable_global_hooks:" in source
    assert "if self._closing or not self._enable_global_hooks:" in source
