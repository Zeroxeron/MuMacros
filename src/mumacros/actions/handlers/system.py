"""Operating-system actions such as opening directories and launching files."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from ..registry import ActionContext, ActionHandlerError, ActionRegistry


def register_system_handlers(registry: ActionRegistry) -> None:
    registry.register("open_directory", open_directory)
    registry.register("launch_file", launch_file)


def _open_path(path: Path) -> None:
    if os.name == "nt":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def open_directory(action: dict, context: ActionContext) -> None:
    path = Path(action["data"]["path"]).expanduser()
    if not path.is_dir():
        raise ActionHandlerError(f"Directory does not exist: {path}")
    _open_path(path)


def launch_file(action: dict, context: ActionContext) -> None:
    path = Path(action["data"]["path"]).expanduser()
    if not path.is_file():
        raise ActionHandlerError(f"File does not exist: {path}")
    _open_path(path)
