"""Qt application bootstrap."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6 import QtWidgets

from .platform.dpi import enable_per_monitor_dpi_awareness
from .gui.main_window import MuMacrosWindow
from .gui.theme import apply_dark_widget_theme
from .version import CURRENT_VERSION


def run_application(project_root: Path) -> int:
    enable_per_monitor_dpi_awareness()
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    app.setApplicationName("MuMacros")
    app.setApplicationVersion(CURRENT_VERSION)
    apply_dark_widget_theme(app)
    window = MuMacrosWindow(project_root)
    window.show()
    return app.exec()
