"""Reusable action table and property-editor behavior."""

from __future__ import annotations

import copy
from typing import Any

from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout,
    QLineEdit, QPushButton, QSpinBox, QWidget,
)

from ..config import canonical_key_name
from ..models import action_summary, validate_action


def format_time(value: float) -> str:
    return f"{value:.9f}".rstrip("0").rstrip(".") or "0"


class ActionEditorMixin:
    """Action CRUD and property editor; host supplies the main-window UI."""

    def _setup_actions_ui(self) -> None:
        self.action_types = [
            ("Wait", "wait"),
            ("Key press", "key_down"),
            ("Key release", "key_up"),
            ("Mouse move", "mouse_move"),
            ("Mouse press", "mouse_down"),
            ("Mouse release", "mouse_up"),
            ("Scroll", "scroll"),
            ("Open directory", "open_directory"),
            ("Launch file", "launch_file"),
            ("Play sound", "play_sound"),
            ("Windows notification", "win_notification"),
            ("Find image template", "find_template"),
            ("Run another macro", "run_macro"),
            ("Run script", "run_script"),
            ("Activate window", "activate_window"),
            ("Close window", "close_window"),
            ("Screenshot", "screenshot"),
        ]
        self.ui.box_actions.blockSignals(True)
        self.ui.box_actions.clear()
        for label, action_type in self.action_types:
            self.ui.box_actions.addItem(label, action_type)
        self.ui.box_actions.blockSignals(False)

        self.fields: dict[str, QWidget] = {}
        self.inputs: dict[str, Any] = {}

        self._add_field("time", "Time (s)", self._double_spin(0.0, 86400.0, 9))
        self._add_field("duration", "Wait duration (s)", self._double_spin(0.0, 86400.0, 9))
        self._add_field("key", "Key", self._line_edit("e.g. a or Key.space"))
        self._add_field("x", "X", self._int_spin(-1_000_000, 1_000_000))
        self._add_field("y", "Y", self._int_spin(-1_000_000, 1_000_000))
        button = QComboBox(self.ui.verticallayout_action_properties)
        button.addItems(["left", "right", "middle", "x1", "x2"])
        self._add_field("button", "Button", button)
        self._add_field("delta", "Scroll delta", self._int_spin(-10000, 10000))
        self._add_path_field("path", "Path")
        self._add_field("volume", "Volume (0–1)", self._double_spin(0.0, 1.0, 3))
        self._add_field("text", "Notification text", self._line_edit("Notification text"))
        self._add_field("macro_name", "Macro name", self._line_edit("Macro to run"))
        self._add_field("window_target", "HWND or window name", self._line_edit("HWND or exact window title"))
        screenshot_format = QComboBox(self.ui.verticallayout_action_properties)
        screenshot_format.addItems(["png", "jpg"])
        self._add_field("format", "Image format", screenshot_format)

        # Template-search options are stored directly in the action data. The
        # fields are shown only for find_template and do not run any capture
        # work while the user is editing a macro.
        self._add_field("grayscale", "Search in grayscale", self._checkbox())
        self._add_field("click", "Click when found", self._checkbox())
        self._add_field("random_area", "Click random point in template", self._checkbox())
        self._add_field("key_press", "Key press (optional)", self._line_edit("None (no key)"))
        self._add_field("press_time", "Press time (s)", self._double_spin(0.0, 60.0, 3))
        self._add_field("timeout", "Search timeout (s)", self._double_spin(0.0, 3600.0, 3))
        self._add_field("threshold", "Similarity threshold", self._double_spin(0.0, 1.0, 3))
        self._add_field("refresh_rate", "Screen/window refresh (s)", self._double_spin(0.001, 60.0, 3))

        self.apply_button = QPushButton("Apply to selected", self.ui.verticallayout_action_properties)
        self.apply_button.clicked.connect(self.apply_selected_actions)
        self.ui.verticalLayout_4.insertWidget(2, self.apply_button)
        self._field_rules = {
            "wait": {"time", "duration"},
            "key_down": {"time", "key"},
            "key_up": {"time", "key"},
            "mouse_move": {"time", "x", "y"},
            "mouse_down": {"time", "x", "y", "button"},
            "mouse_up": {"time", "x", "y", "button"},
            "scroll": {"time", "x", "y", "delta"},
            "open_directory": {"time", "path"},
            "launch_file": {"time", "path"},
            "play_sound": {"time", "path", "volume"},
            "win_notification": {"time", "text"},
            "find_template": {
                "time", "path", "grayscale", "click", "random_area",
                "key_press", "press_time", "timeout", "threshold", "refresh_rate",
            },
            "run_macro": {"time", "macro_name"},
            "run_script": {"time", "path"},
            "activate_window": {"time", "window_target"},
            "close_window": {"time", "window_target"},
            "screenshot": {"time", "path", "format"},
        }
        self._set_visible_fields({"time"})
        self._set_field_values({
            "time": 0.0, "duration": 0.0, "key": "", "x": 0, "y": 0,
            "button": "left", "delta": 120, "path": "", "volume": 1.0,
            "text": "", "macro_name": "", "window_target": "", "format": "png", "grayscale": True, "click": True,
            "random_area": True, "key_press": None, "press_time": 0.05, "timeout": 3.0,
            "threshold": 0.8, "refresh_rate": 0.05,
        })
        self.ui.tableWidget.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.ui.tableWidget.setSelectionMode(
            QtWidgets.QAbstractItemView.SelectionMode.ExtendedSelection
        )

    def _add_field(self, name: str, label: str, widget: QWidget) -> None:
        self.fields[name] = widget
        self.inputs[name] = widget
        self.ui.layout_action.addRow(label, widget)
        self._connect_field_dirty(name, widget)

    def _add_path_field(self, name: str, label: str) -> None:
        container = QWidget(self.ui.verticallayout_action_properties)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        line_edit = self._line_edit("Select a path")
        browse = QPushButton("…", container)
        browse.setMaximumWidth(30)
        browse.clicked.connect(lambda: self._browse_path(name))
        layout.addWidget(line_edit, 1)
        layout.addWidget(browse)
        self.fields[name] = container
        self.inputs[name] = line_edit
        self.path_label = QtWidgets.QLabel(label, self.ui.verticallayout_action_properties)
        self.ui.layout_action.addRow(self.path_label, container)
        self._connect_field_dirty(name, line_edit)

    def _connect_field_dirty(self, name: str, widget: QWidget) -> None:
        if isinstance(widget, QLineEdit):
            widget.textEdited.connect(lambda _text, n=name: self._mark_dirty(n))
        elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            widget.valueChanged.connect(lambda _value, n=name: self._mark_dirty(n))
        elif isinstance(widget, QComboBox):
            widget.activated.connect(lambda _index, n=name: self._mark_dirty(n))
        elif isinstance(widget, QCheckBox):
            widget.toggled.connect(lambda _checked, n=name: self._mark_dirty(n))

    @staticmethod
    def _line_edit(placeholder: str) -> QLineEdit:
        widget = QLineEdit()
        widget.setPlaceholderText(placeholder)
        return widget

    @staticmethod
    def _checkbox() -> QCheckBox:
        widget = QCheckBox()
        widget.setTristate(True)
        return widget

    @staticmethod
    def _int_spin(minimum: int, maximum: int) -> QSpinBox:
        widget = QSpinBox()
        widget.setRange(minimum, maximum)
        return widget

    @staticmethod
    def _double_spin(minimum: float, maximum: float, decimals: int) -> QDoubleSpinBox:
        widget = QDoubleSpinBox()
        widget.setRange(minimum, maximum)
        widget.setDecimals(decimals)
        widget.setSingleStep(0.01)
        return widget

    def _mark_dirty(self, name: str) -> None:
        if not self._loading_properties:
            self._dirty_fields.add(name)

    def _set_visible_fields(self, visible: set[str]) -> None:
        for name, widget in self.fields.items():
            self.ui.layout_action.setRowVisible(widget, name in visible)

    def _update_path_label(self, action_type: str) -> None:
        labels = {
            "open_directory": "Directory to open",
            "launch_file": "File to launch",
            "play_sound": "Sound file",
            "find_template": "Template to search",
            "run_script": "Python script",
            "screenshot": "Screenshot output directory (optional)",
        }
        self.path_label.setText(labels.get(action_type, "Path"))

    def _set_field_values(self, values: dict[str, Any]) -> None:
        self._loading_properties = True
        try:
            for name, value in values.items():
                widget = self.inputs.get(name)
                if widget is None:
                    continue
                if isinstance(widget, QLineEdit):
                    widget.setText("" if value is None else str(value))
                elif isinstance(widget, QCheckBox):
                    if value is None:
                        widget.setCheckState(Qt.CheckState.PartiallyChecked)
                    else:
                        widget.setCheckState(
                            Qt.CheckState.Checked if bool(value)
                            else Qt.CheckState.Unchecked
                        )
                elif isinstance(widget, QSpinBox):
                    widget.setValue(int(value or 0))
                elif isinstance(widget, QDoubleSpinBox):
                    widget.setValue(float(value or 0.0))
                elif isinstance(widget, QComboBox):
                    index = -1 if value is None else widget.findText(str(value))
                    widget.setCurrentIndex(index)
            self._dirty_fields.clear()
        finally:
            self._loading_properties = False

    def _get_field_value(self, name: str) -> Any:
        widget = self.inputs[name]
        if isinstance(widget, QLineEdit):
            text = widget.text().strip()
            if name == "key_press":
                return canonical_key_name(text) or None
            return text
        if isinstance(widget, QCheckBox):
            return widget.isChecked()
        if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            return widget.value()
        if isinstance(widget, QComboBox):
            return widget.currentText()
        return None

    def _browse_path(self, name: str) -> None:
        current = self.inputs[name].text().strip()
        if name == "path" and self._active_action_type in {"open_directory", "screenshot"}:
            title = "Select screenshot output directory" if self._active_action_type == "screenshot" else "Select directory"
            path = QFileDialog.getExistingDirectory(self, title, current)
        elif name == "path" and self._active_action_type == "run_script":
            path, _ = QFileDialog.getOpenFileName(
                self, "Select Python script", current, "Python files (*.py);;All files (*)"
            )
        elif name == "path" and self._active_action_type == "find_template":
            path, _ = QFileDialog.getOpenFileName(
                self,
                "Select template image",
                current,
                "Image files (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;All files (*)",
            )
        else:
            path, _ = QFileDialog.getOpenFileName(self, "Select file", current)
        if path:
            self.inputs[name].setText(path)
            self._mark_dirty(name)

    def _action_type_changed(self, _index: int) -> None:
        if self._loading_properties:
            return
        rows = sorted({index.row() for index in self.ui.tableWidget.selectedIndexes()})
        if rows:
            # The type of an existing action is immutable in the property
            # editor. Restore the selected action's type instead of letting
            # the creation selector expose fields for a different action.
            selected_type = self.actions[rows[0]]["type"]
            selected_index = self.ui.box_actions.findData(selected_type)
            if selected_index >= 0:
                self._loading_properties = True
                try:
                    self.ui.box_actions.setCurrentIndex(selected_index)
                finally:
                    self._loading_properties = False
            self.show_properties()
            return

        action_type = self.ui.box_actions.currentData()
        if not action_type:
            return
        self._active_action_type = action_type
        self._update_path_label(action_type)
        self._set_visible_fields(self._field_rules[action_type])
        self.apply_button.setEnabled(False)
        self.ui.label_action_info.setText("New action")
        self._set_field_values({
            "time": self._suggested_time(),
            "duration": 0.0,
            "key": "",
            "x": 0,
            "y": 0,
            "button": "left",
            "delta": 120,
            "path": "",
            "volume": 1.0,
            "text": "",
            "macro_name": "",
            "window_target": "",
            "format": "png",
            "grayscale": True,
            "click": True,
            "random_area": True,
            "key_press": None,
            "press_time": 0.05,
            "timeout": 3.0,
            "threshold": 0.8,
            "refresh_rate": 0.05,
        })

    # --------------------------------------------------------------- macro
    def load_macro_actions(self, selected_rows: list[int] | None = None) -> None:
        table = self.ui.tableWidget
        table.blockSignals(True)
        table.setRowCount(len(self.actions))
        for row, action in enumerate(self.actions):
            time_item = QtWidgets.QTableWidgetItem(format_time(action["time"]))
            action_item = QtWidgets.QTableWidgetItem(action_summary(action))
            time_item.setFlags(time_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            action_item.setFlags(action_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            table.setItem(row, 0, time_item)
            table.setItem(row, 1, action_item)
        table.clearSelection()
        if selected_rows is not None:
            selection = table.selectionModel()
            flags = (
                QtCore.QItemSelectionModel.SelectionFlag.Select
                | QtCore.QItemSelectionModel.SelectionFlag.Rows
            )
            for row in selected_rows:
                if 0 <= row < len(self.actions):
                    selection.select(table.model().index(row, 0), flags)
        table.blockSignals(False)
        if selected_rows is None:
            self._editing_rows = []
        duration = max((action["time"] for action in self.actions), default=0.0)
        self.ui.label_macro_title.setText(f" [{len(self.actions)}] ({duration:.2f}s)")
        self.show_properties()

    def append_live_actions(self, actions: list[dict[str, Any]]) -> None:
        """Append a batch of newly captured actions without rebuilding the table.

        The GUI controller batches listener events onto the Qt thread. This
        keeps lossless mouse recording responsive while still showing the
        growing action list during capture.
        """
        table = self.ui.tableWidget
        table.blockSignals(True)
        try:
            for source in actions:
                action = copy.deepcopy(source)
                row = len(self.actions)
                self.actions.append(action)
                table.insertRow(row)
                time_item = QtWidgets.QTableWidgetItem(format_time(action["time"]))
                action_item = QtWidgets.QTableWidgetItem(action_summary(action))
                time_item.setFlags(time_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                action_item.setFlags(action_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                table.setItem(row, 0, time_item)
                table.setItem(row, 1, action_item)
        finally:
            table.blockSignals(False)

        duration = max((action["time"] for action in self.actions), default=0.0)
        self.ui.label_macro_title.setText(
            f" [{len(self.actions)}] ({duration:.2f}s)"
        )

    def show_properties(self) -> None:
        if self.state in {"playing", "starting_playback", "stopping_playback"}:
            return
        rows = sorted({index.row() for index in self.ui.tableWidget.selectedIndexes()})
        self._editing_rows = rows
        self._dirty_fields.clear()
        if not rows:
            action_type = self.ui.box_actions.currentData() or "wait"
            self._active_action_type = action_type
            self._update_path_label(action_type)
            self.ui.label_action_info.setText("New action")
            self.apply_button.setEnabled(False)
            self._set_visible_fields(self._field_rules[action_type])
            self._set_field_values({
                "time": self._suggested_time(), "duration": 0.0, "key": "",
                "x": 0, "y": 0, "button": "left", "delta": 120, "path": "",
                "volume": 1.0, "text": "", "macro_name": "",
                "window_target": "", "format": "png",
                "grayscale": True, "click": True, "random_area": True,
                "key_press": None, "press_time": 0.05, "timeout": 3.0,
                "threshold": 0.8, "refresh_rate": 0.05,
            })
            return

        selected = [self.actions[row] for row in rows if row < len(self.actions)]
        if not selected:
            return
        types = {action["type"] for action in selected}
        action_type = selected[0]["type"]
        self._active_action_type = action_type
        self._update_path_label(action_type)
        self._loading_properties = True
        try:
            index = self.ui.box_actions.findData(action_type)
            if index >= 0:
                self.ui.box_actions.setCurrentIndex(index)
            self.ui.label_action_info.setText(
                f"Step #{rows[0] + 1}" if len(rows) == 1 else f"{len(rows)} actions selected"
            )
            allowed = self._field_rules.get(action_type, {"time"})
            if action_type not in self._field_rules:
                self.ui.label_action_info.setText(
                    f"Step #{rows[0] + 1} — unsupported action (time only)"
                )
            if len(types) > 1:
                allowed = {"time"}
                self.ui.label_action_info.setText(
                    f"{len(rows)} mixed actions selected (time only)"
                )
            self._set_visible_fields(allowed)
            values = self._action_to_fields(selected[0])
            if len(selected) > 1:
                for name in allowed:
                    distinct = [self._action_to_fields(item).get(name) for item in selected]
                    if any(value != distinct[0] for value in distinct[1:]):
                        values[name] = None
            self._set_field_values({name: values[name] for name in allowed if name in values})
            self.apply_button.setEnabled(True)
        finally:
            self._loading_properties = False
            self._dirty_fields.clear()

    def _action_to_fields(self, action: dict[str, Any]) -> dict[str, Any]:
        kind = action["type"]
        data = action.get("data", {})
        values: dict[str, Any] = {"time": action["time"]}
        if kind == "wait":
            values["duration"] = data.get("duration", 0.0)
        if kind in {"key_down", "key_up"}:
            values["key"] = data.get("key", "")
        elif kind in {"mouse_move", "mouse_down", "mouse_up", "scroll"}:
            values["x"] = data.get("x", 0)
            values["y"] = data.get("y", 0)
            if kind in {"mouse_down", "mouse_up"}:
                values["button"] = data.get("button", "left")
            if kind == "scroll":
                values["delta"] = data.get("delta", 0)
        elif kind in {"open_directory", "launch_file"}:
            values["path"] = data.get("path", "")
        elif kind == "find_template":
            values["path"] = data.get("path", "")
            values["grayscale"] = data.get("grayscale", True)
            values["click"] = data.get("click", True)
            values["random_area"] = data.get("random_area", True)
            values["key_press"] = data.get("key_press")
            values["press_time"] = data.get("press_time", 0.05)
            values["timeout"] = data.get("timeout", 3.0)
            values["threshold"] = data.get("threshold", 0.8)
            values["refresh_rate"] = data.get("refresh_rate", 0.05)
        elif kind == "play_sound":
            values["path"] = data.get("path", "")
            values["volume"] = data.get("volume", 1.0)
        elif kind == "win_notification":
            values["text"] = data.get("text", "")
        elif kind == "run_macro":
            values["macro_name"] = data.get("name", "")
        elif kind == "run_script":
            values["path"] = data.get("path", "")
        elif kind in {"activate_window", "close_window"}:
            values["window_target"] = data.get("target", "")
        elif kind == "screenshot":
            values["path"] = data.get("path", "")
            values["format"] = data.get("format", "png")
        return values

    def _action_from_fields(self, action_type: str) -> dict[str, Any]:
        data: dict[str, Any] = {}
        if action_type == "wait":
            data = {"duration": self._get_field_value("duration")}
        elif action_type in {"key_down", "key_up"}:
            data = {"key": canonical_key_name(self._get_field_value("key"))}
        elif action_type == "mouse_move":
            data = {"x": self._get_field_value("x"), "y": self._get_field_value("y")}
        elif action_type in {"mouse_down", "mouse_up"}:
            data = {
                "x": self._get_field_value("x"),
                "y": self._get_field_value("y"),
                "button": self._get_field_value("button"),
            }
        elif action_type == "scroll":
            data = {
                "x": self._get_field_value("x"),
                "y": self._get_field_value("y"),
                "delta": self._get_field_value("delta"),
            }
        elif action_type in {"open_directory", "launch_file"}:
            data = {"path": self._get_field_value("path")}
        elif action_type == "find_template":
            data = {
                "path": self._get_field_value("path"),
                "grayscale": self._get_field_value("grayscale"),
                "click": self._get_field_value("click"),
                "random_area": self._get_field_value("random_area"),
                "key_press": self._get_field_value("key_press"),
                "press_time": self._get_field_value("press_time"),
                "timeout": self._get_field_value("timeout"),
                "threshold": self._get_field_value("threshold"),
                "refresh_rate": self._get_field_value("refresh_rate"),
            }
        elif action_type == "play_sound":
            data = {
                "path": self._get_field_value("path"),
                "volume": self._get_field_value("volume"),
            }
        elif action_type == "win_notification":
            data = {"text": self._get_field_value("text")}
        elif action_type == "run_macro":
            data = {"name": self._get_field_value("macro_name")}
        elif action_type == "run_script":
            data = {"path": self._get_field_value("path")}
        elif action_type in {"activate_window", "close_window"}:
            data = {"target": self._get_field_value("window_target")}
        elif action_type == "screenshot":
            data = {
                "path": self._get_field_value("path"),
                "format": self._get_field_value("format"),
            }
        return validate_action({
            "type": action_type,
            "time": self._get_field_value("time"),
            "data": data,
        })

    def add_action(self) -> None:
        action_type = self.ui.box_actions.currentData()
        if not action_type:
            return
        try:
            action = self._action_from_fields(action_type)
            insert_at = max(self._editing_rows) + 1 if self._editing_rows else len(self.actions)
            self.actions.insert(insert_at, action)
            self.load_macro_actions([insert_at])
        except Exception as exc:
            self._show_error(f"Cannot add action: {exc}")

    def apply_selected_actions(self) -> None:
        if not self._editing_rows or not self._dirty_fields:
            return
        updated_rows = []
        for row in self._editing_rows:
            if not 0 <= row < len(self.actions):
                continue
            action = copy.deepcopy(self.actions[row])
            data = action.get("data", {})
            kind = action["type"]
            if kind in self._field_rules and not isinstance(data, dict):
                self._show_error(f"Cannot update selected action: {kind} data is not an object")
                return
            try:
                if "time" in self._dirty_fields:
                    action["time"] = float(self._get_field_value("time"))
                if kind == "wait" and "duration" in self._dirty_fields:
                    data["duration"] = float(self._get_field_value("duration"))
                if kind in {"key_down", "key_up"} and "key" in self._dirty_fields:
                    data["key"] = canonical_key_name(self._get_field_value("key"))
                if kind in {"mouse_move", "mouse_down", "mouse_up", "scroll"}:
                    for field in ("x", "y"):
                        if field in self._dirty_fields:
                            data[field] = self._get_field_value(field)
                    if kind in {"mouse_down", "mouse_up"} and "button" in self._dirty_fields:
                        data["button"] = self._get_field_value("button")
                    if kind == "scroll" and "delta" in self._dirty_fields:
                        data["delta"] = self._get_field_value("delta")
                if kind in {"open_directory", "launch_file", "play_sound", "find_template", "run_script", "screenshot"}:
                    if "path" in self._dirty_fields:
                        data["path"] = self._get_field_value("path")
                    if kind == "play_sound" and "volume" in self._dirty_fields:
                        data["volume"] = self._get_field_value("volume")
                    if kind == "screenshot" and "format" in self._dirty_fields:
                        data["format"] = self._get_field_value("format")
                    if kind == "find_template":
                        for field_name in (
                            "grayscale", "click", "random_area", "key_press", "press_time",
                            "timeout", "threshold", "refresh_rate",
                        ):
                            if field_name in self._dirty_fields:
                                data[field_name] = self._get_field_value(field_name)
                if kind == "win_notification" and "text" in self._dirty_fields:
                    data["text"] = self._get_field_value("text")
                if kind == "run_macro" and "macro_name" in self._dirty_fields:
                    data["name"] = self._get_field_value("macro_name")
                if kind in {"activate_window", "close_window"} and "window_target" in self._dirty_fields:
                    data["target"] = self._get_field_value("window_target")
                action["data"] = data
                updated_rows.append((row, validate_action(action)))
            except Exception as exc:
                self._show_error(f"Cannot update selected action: {exc}")
                return
        for row, updated_action in updated_rows:
            self.actions[row] = updated_action
        self._dirty_fields.clear()
        self.load_macro_actions([row for row, _action in updated_rows])

    def remove_action(self) -> None:
        rows = sorted(
            {index.row() for index in self.ui.tableWidget.selectedIndexes()},
            reverse=True,
        )
        if not rows:
            return
        for row in rows:
            if 0 <= row < len(self.actions):
                self.actions.pop(row)
        self._editing_rows = []
        self.load_macro_actions()

    def _suggested_time(self) -> float:
        if self._editing_rows:
            return self.actions[max(self._editing_rows)]["time"]
        if self.actions:
            return max(action["time"] for action in self.actions) + 0.01
        return 0.0

    # ------------------------------------------------------ recording/playback
