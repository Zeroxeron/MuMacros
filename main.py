"""MuMacros v0.5b launcher."""

# ----- DO NOT REMOVE -----
#    USEFUL LINKS :
# https://fonts.google.com/icons?icons.set=Material+Icons
# https://youtu.be/au01t_WOe_Q
# https://rutube.ru/video/ae9df11b859f2e2a5465135b37e1e9d9/?r=wd - custom titleBar
#
#    DESIGNER :
# Y:\PyProjects\MuMacros\.venv\Lib\site-packages\PySide6\designer.exe
#
#    USER INTERFACE UPDATES :
# pyside6-rcc ui\resources.qrc -o resources_rc.py
# pyside6-uic ui\designer\ui_main.ui -o ui\ui_main.py
# pyside6-uic ui\designer\ui_settings.ui -o ui\ui_settings.py
# pyside6-uic ui\designer\ui_target.ui -o ui\ui_target.py



from __future__ import annotations

import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(sys.argv[0]).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from mumacros.platform.dpi import enable_per_monitor_dpi_awareness  # noqa: E402
from mumacros.app import run_application  # noqa: E402
enable_per_monitor_dpi_awareness()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler(PROJECT_ROOT / "mumacros.log", encoding="utf-8")],
    )
    raise SystemExit(run_application(PROJECT_ROOT))
