"""Qt application bootstrap."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6 import QtGui, QtWidgets

from .platform.dpi import enable_per_monitor_dpi_awareness
from .gui.main_window import MuMacrosWindow
from .gui.theme import apply_dark_widget_theme
from .version import CURRENT_VERSION


def run_application(project_root: Path) -> int:
    enable_per_monitor_dpi_awareness()
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    app.setApplicationName("MuMacros")
    app.setApplicationVersion(CURRENT_VERSION)
    icon_path = project_root / "icon.ico"
    icon = QtGui.QIcon(str(icon_path)) if icon_path.is_file() else QtGui.QIcon()
    if icon.isNull():
        icon = QtGui.QIcon(":/icons/icons/logo.png")
    if not icon.isNull():
        app.setWindowIcon(icon)
    apply_dark_widget_theme(app)
    window = MuMacrosWindow(project_root)
    if not icon.isNull():
        window.setWindowIcon(icon)
    window.show()
    return app.exec()
