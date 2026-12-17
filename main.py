"""MuMacros v0.6.1 application launcher."""

from __future__ import annotations

import faulthandler
import logging
import os
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path


def _get_project_root() -> Path:
    """Resolve the folder containing the executable or source project."""
    executable = Path(sys.executable)
    executable_stem = executable.stem.casefold()
    compiled = (
        bool(getattr(sys, "frozen", False))
        or "__compiled__" in globals()
        or not executable_stem.startswith("python")
    )
    entry_point = executable if compiled else Path(__file__)
    return entry_point.resolve().parent


PROJECT_ROOT = _get_project_root()
SOURCE_DIR = PROJECT_ROOT / "src"
if SOURCE_DIR.is_dir():
    sys.path.insert(0, str(SOURCE_DIR))

_LOG_HANDLER: RotatingFileHandler | None = None
_LOG_PATH: Path | None = None


def _configure_logging() -> logging.Logger:
    """Enable startup logging before importing Qt or application modules."""
    global _LOG_HANDLER, _LOG_PATH
    logger = logging.getLogger("mumacros")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if logger.handlers:
        return logger

    candidates = [PROJECT_ROOT / "mumacros.log"]
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "MuMacros" / "mumacros.log")

    for log_path in candidates:
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            _LOG_HANDLER = RotatingFileHandler(
                log_path, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
            )
            _LOG_PATH = log_path
            _LOG_HANDLER.setFormatter(logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s: %(message)s"
            ))
            logger.addHandler(_LOG_HANDLER)
            try:
                faulthandler.enable(_LOG_HANDLER.stream, all_threads=True)
            except (RuntimeError, OSError, AttributeError):
                pass
            return logger
        except OSError:
            continue

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    return logger


def _show_startup_error(message: str) -> None:
    """Show a native error dialog if Python startup reached this handler."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                None,
                message,
                "MuMacros could not start",
                0x10,  # MB_ICONERROR
            )
            return
        except Exception:
            pass
    try:
        sys.stderr.write(message + "\n")
    except Exception:
        pass


def _run_package_smoke_test() -> int:
    """Instantiate the real Qt application window without installing hooks."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    # Force-load dynamic Windows modules selected by pynput with importlib.
    # These imports are also included explicitly by the Nuitka build script.
    from PySide6 import QtGui, QtWidgets
    import resources_rc  # noqa: F401
    import pynput.keyboard._win32  # noqa: F401
    import pynput.mouse._win32  # noqa: F401
    import pynput._util.win32  # noqa: F401
    import pynput._util.win32_vks  # noqa: F401
    from mumacros.gui.main_window import MuMacrosWindow
    from mumacros.gui.theme import apply_dark_widget_theme
    from mumacros.version import CURRENT_VERSION

    application = QtWidgets.QApplication(["MuMacros", "-platform", "offscreen"])
    application.setApplicationName("MuMacros")
    application.setApplicationVersion(CURRENT_VERSION)
    icon_path = PROJECT_ROOT / "icon.ico"
    if icon_path.is_file():
        icon = QtGui.QIcon(str(icon_path))
        if icon.isNull():
            raise RuntimeError("The bundled application icon could not be loaded.")
        application.setWindowIcon(icon)

    apply_dark_widget_theme(application)
    # Use a temporary writable root so the test exercises settings and macro
    # storage without leaving test-generated files inside the release payload.
    with tempfile.TemporaryDirectory(prefix="MuMacros-smoke-") as temporary_root:
        smoke_root = Path(temporary_root)
        if icon_path.is_file():
            (smoke_root / "icon.ico").write_bytes(icon_path.read_bytes())

        # This exercises the actual main window, settings dialog, target dialog,
        # settings persistence, action editor, and generated resources. Global
        # keyboard/mouse hooks are deliberately disabled on the headless runner.
        window = MuMacrosWindow(smoke_root, enable_global_hooks=False)
        if window.windowIcon().isNull():
            raise RuntimeError("The MuMacros main window has no valid application icon.")

        window.show()
        application.processEvents()
        window.settings_dialog.dialog.close()
        window.target_dialog.dialog.close()
        window.close()
        application.processEvents()
    application.quit()
    return 0


def main() -> int:
    logger = _configure_logging()
    if "--smoke-test" in sys.argv[1:]:
        try:
            return _run_package_smoke_test()
        except Exception:
            logger.exception("Packaged application smoke test failed")
            return 1

    try:
        from mumacros.platform.dpi import enable_per_monitor_dpi_awareness
        from mumacros.app import run_application

        enable_per_monitor_dpi_awareness()
        logger.info("Starting MuMacros from %s", PROJECT_ROOT)
        return int(run_application(PROJECT_ROOT))
    except Exception as exc:
        logger.exception("MuMacros startup failed")
        _show_startup_error(
            "MuMacros could not start.\n\n"
            f"{exc}\n\n"
            f"A diagnostic log was written to: {_LOG_PATH or (PROJECT_ROOT / 'mumacros.log')}"
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
