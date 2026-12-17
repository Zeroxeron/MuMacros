"""Small command-line runner for the complete MuMacros test suite."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence


class MuMacrosTester:
    """Discover and run all checks under ``tests/`` using pytest."""

    def __init__(self, project_root: Path | None = None) -> None:
        self.project_root = (
            Path(project_root).resolve()
            if project_root is not None
            else Path(__file__).resolve().parents[1]
        )
        self.tests_directory = self.project_root / "tests"

    def run(self, extra_args: Sequence[str] = ()) -> int:
        try:
            import pytest
        except ImportError as exc:
            raise RuntimeError(
                "The test runner requires pytest; install requirements.txt first"
            ) from exc
        return int(
            pytest.main(
                [str(self.tests_directory), "-q", *list(extra_args)]
            )
        )


if __name__ == "__main__":
    raise SystemExit(MuMacrosTester().run(sys.argv[1:]))
