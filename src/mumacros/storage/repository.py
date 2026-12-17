"""Macro repository supporting JSON, CSV and the binary MMZ codec."""

from __future__ import annotations

import csv
import json
import re
import tempfile
import os
from pathlib import Path
from typing import Any

from ..models import validate_macro
from ..version import MACRO_SCHEMA_VERSION
from .mmz import MMZCodec

_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,63}$")
_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


class MacroRepository:
    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def validate_name(name: str) -> str:
        value = str(name).strip()
        if "/" in value or "\\" in value or Path(value).is_absolute():
            raise ValueError("Macro names cannot contain path separators")
        for suffix in (".mmz", ".json", ".csv"):
            if value.lower().endswith(suffix):
                value = value[:-len(suffix)]
                break
        if (
            not _NAME_PATTERN.fullmatch(value)
            or value in {".", ".."}
            or value.endswith((".", " "))
        ):
            raise ValueError("Macro name must be 1–64 safe letters, numbers, spaces, dots, dashes or underscores and cannot end in a dot or space")
        if value.split(".", 1)[0].upper() in _RESERVED_NAMES:
            raise ValueError("Macro name is reserved by Windows")
        return value

    def path_for(self, name: str, mode: str) -> Path:
        clean = self.validate_name(name)
        if not isinstance(mode, str) or mode not in {"mmz", "json", "csv"}:
            raise ValueError(f"Unsupported macro storage mode: {mode}")
        return self.directory / f"{clean}.{mode}"

    def save(self, name: str, actions: list[dict[str, Any]], mode: str = "mmz") -> Path:
        clean_name = self.validate_name(name)
        normalized = validate_macro(actions)
        path = self.path_for(clean_name, mode)
        if mode == "mmz":
            payload = MMZCodec.dumps(normalized)
            self._atomic_write_bytes(path, payload)
        elif mode == "json":
            document = {
                "schema_version": MACRO_SCHEMA_VERSION,
                "actions": normalized,
            }
            payload = json.dumps(
                document, ensure_ascii=False, allow_nan=False, indent=2
            ).encode("utf-8") + b"\n"
            self._atomic_write_bytes(path, payload)
        else:
            self._save_csv(path, normalized)

        # A macro name has one authoritative on-disk representation. Remove
        # stale variants only after the new format has been written safely.
        for other_mode in ("mmz", "json", "csv"):
            if other_mode == mode:
                continue
            stale_path = self.directory / f"{clean_name}.{other_mode}"
            try:
                stale_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as exc:
                raise OSError(
                    f"Saved {path.name}, but could not remove stale format {stale_path.name}: {exc}"
                ) from exc
        return path

    def load(self, name: str, preferred_mode: str | None = None) -> list[dict[str, Any]]:
        clean = self.validate_name(name)
        modes = (
            [preferred_mode]
            if isinstance(preferred_mode, str) and preferred_mode in {"mmz", "json", "csv"}
            else []
        )
        modes += [mode for mode in ("mmz", "json", "csv") if mode not in modes]
        for mode in modes:
            path = self.path_for(clean, mode)
            if path.is_file():
                if mode == "mmz":
                    return MMZCodec.loads(path.read_bytes())
                if mode == "json":
                    document = json.loads(path.read_text(encoding="utf-8"))
                    if not isinstance(document, dict):
                        raise ValueError("Invalid JSON macro document")
                    if document.get("schema_version") != MACRO_SCHEMA_VERSION:
                        raise ValueError("Unsupported JSON macro schema version")
                    return validate_macro(document.get("actions"))
                return self._load_csv(path)
        raise FileNotFoundError(f"Macro '{clean}' was not found")

    def list_macros(self) -> list[str]:
        names = {path.stem for path in self.directory.iterdir() if path.suffix.lower() in {".mmz", ".json", ".csv"}}
        return sorted(names, key=str.casefold)

    @staticmethod
    def _atomic_write_bytes(path: Path, payload: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    @classmethod
    def _save_csv(cls, path: Path, actions: list[dict[str, Any]]) -> None:
        import io

        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(
            buffer,
            fieldnames=["type", "time", "data_json", "extras_json"],
            lineterminator="\n",
        )
        writer.writeheader()
        for action in actions:
            extras = {key: value for key, value in action.items() if key not in {"type", "time", "data"}}
            writer.writerow({
                "type": action["type"],
                "time": repr(action["time"]),
                "data_json": json.dumps(action["data"], ensure_ascii=False, allow_nan=False, separators=(",", ":")),
                "extras_json": json.dumps(extras, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
            })
        cls._atomic_write_bytes(path, buffer.getvalue().encode("utf-8"))

    @staticmethod
    def _load_csv(path: Path) -> list[dict[str, Any]]:
        actions = []
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            expected = {"type", "time", "data_json", "extras_json"}
            if set(reader.fieldnames or []) != expected:
                raise ValueError("CSV macro does not use the v0.4 schema")
            for row in reader:
                data = json.loads(row["data_json"])
                extras = json.loads(row["extras_json"])
                if not isinstance(extras, dict):
                    raise ValueError("CSV extension fields must be an object")
                action = {"type": row["type"], "time": float(row["time"]), "data": data}
                action.update(extras)
                actions.append(action)
        return validate_macro(actions)
