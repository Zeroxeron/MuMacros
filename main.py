"""MuMacros v0.6.0 launcher."""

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
