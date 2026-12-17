"""Action-list editor with live properties, clipboard, drag ordering and history."""

from __future__ import annotations

import copy
import json
from typing import Any

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout,
    QLineEdit, QPushButton, QSpinBox, QWidget,
)

from ..config import canonical_key_name
from ..models import action_summary, validate_action, validate_macro
from .action_history import ActionHistory, reorder_action_block


BUTTON_STYLE = (
    "QPushButton {background-color: rgba(255, 255, 255,90);border-radius: 8px;"
    "border: 2px solid rgba(232, 234, 237, 255);color: rgba(232, 234, 237, 255);}"
    "QPushButton:hover {background-color: rgba(255, 255, 212,100);}"
    "QPushButton:pressed {background-color: rgba(0, 255, 0,140);}"
)
LINE_EDIT_STYLE = (
    "QLineEdit {background-color: rgba(255, 255, 255,90);"
    "color: rgba(232, 234, 237, 255);border-radius: 8px;border: 2px solid;}"
)
LABEL_STYLE = "color: rgba(255, 255, 255,255);background: rgba(0, 0, 0, 0);"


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

        self.action_history = ActionHistory(limit=150)
        self._history_fields_open: set[str] = set()
        self._pending_time_value: float | None = None
        self._committing_pending_time = False
        self._loading_properties = False
        self._editing_rows: list[int] = []
        self._active_action_type = "wait"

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

        self._add_field("grayscale", "Search in grayscale", self._checkbox())
        self._add_field("click", "Click when found", self._checkbox())
        self._add_field("random_area", "Click random point in template", self._checkbox())
        self._add_field("key_press", "Key press (optional)", self._line_edit("None (no key)"))
        self._add_field("press_time", "Press time (s)", self._double_spin(0.0, 60.0, 3))
        self._add_field("timeout", "Search timeout (s)", self._double_spin(0.0, 3600.0, 3))
        self._add_field("threshold", "Similarity threshold", self._double_spin(0.0, 1.0, 3))
        self._add_field("refresh_rate", "Screen/window refresh (s)", self._double_spin(0.001, 60.0, 3))

        # No Apply button: existing action properties are committed directly
        # as the user edits them. Time remains pending until selection changes.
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
        self._set_field_values(self._default_field_values())

        table = self.ui.tableWidget
        table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.ExtendedSelection)
        table.setDragEnabled(True)
        table.setAcceptDrops(True)
        table.setDropIndicatorShown(True)
        table.setDragDropMode(QtWidgets.QAbstractItemView.DragDropMode.DragDrop)
        table.setDefaultDropAction(Qt.DropAction.MoveAction)
        table.installEventFilter(self)

    @staticmethod
    def _default_field_values() -> dict[str, Any]:
        return {
            "time": 0.0, "duration": 0.0, "key": "", "x": 0, "y": 0,
            "button": "left", "delta": 120, "path": "", "volume": 1.0,
            "text": "", "macro_name": "", "window_target": "", "format": "png",
            "grayscale": True, "click": True, "random_area": True,
            "key_press": None, "press_time": 0.05, "timeout": 3.0,
            "threshold": 0.8, "refresh_rate": 0.05,
        }

    def _add_field(self, name: str, label: str, widget: QWidget) -> None:
        self.fields[name] = widget
        self.inputs[name] = widget
        if isinstance(widget, QLineEdit):
            widget.setStyleSheet(LINE_EDIT_STYLE)
        elif isinstance(widget, QPushButton):
            widget.setStyleSheet(BUTTON_STYLE)
        self.ui.layout_action.addRow(label, widget)
        label_widget = self.ui.layout_action.labelForField(widget)
        if label_widget is not None:
            label_widget.setStyleSheet(LABEL_STYLE)
        self._connect_field_events(name, widget)

    def _add_path_field(self, name: str, label: str) -> None:
        container = QWidget(self.ui.verticallayout_action_properties)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        line_edit = self._line_edit("Select a path")
        browse = QPushButton("…", container)
        browse.setMaximumWidth(30)
        browse.setStyleSheet(BUTTON_STYLE)
        browse.clicked.connect(lambda: self._browse_path(name))
        layout.addWidget(line_edit, 1)
        layout.addWidget(browse)
        self.fields[name] = container
        self.inputs[name] = line_edit
        self.path_label = QtWidgets.QLabel(label, self.ui.verticallayout_action_properties)
        self.path_label.setStyleSheet(LABEL_STYLE)
        self.ui.layout_action.addRow(self.path_label, container)
        self._connect_field_events(name, line_edit)

    def _connect_field_events(self, name: str, widget: QWidget) -> None:
        if isinstance(widget, QLineEdit):
            widget.textEdited.connect(lambda _text, n=name: self._field_changed(n))
            widget.editingFinished.connect(lambda n=name: self._end_field_edit(n))
        elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            widget.valueChanged.connect(lambda _value, n=name: self._field_changed(n))
            widget.editingFinished.connect(lambda n=name: self._end_field_edit(n))
        elif isinstance(widget, QComboBox):
            widget.activated.connect(lambda _index, n=name: self._field_changed(n))
        elif isinstance(widget, QCheckBox):
            widget.toggled.connect(lambda _checked, n=name: self._field_changed(n))

    @staticmethod
    def _line_edit(placeholder: str) -> QLineEdit:
        widget = QLineEdit()
        widget.setPlaceholderText(placeholder)
        widget.setStyleSheet(LINE_EDIT_STYLE)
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

    def _end_field_edit(self, name: str) -> None:
        self._history_fields_open.discard(name)

    def _selected_rows(self) -> list[int]:
        return sorted({index.row() for index in self.ui.tableWidget.selectedIndexes()})

    def _push_history(self) -> None:
        self.action_history.push(self.actions)
        self._history_fields_open.clear()

    def _push_history_for_field(self, name: str, widget: QWidget) -> None:
        # Typing a path/key creates one history entry per editing session,
        # rather than one entry per keystroke. Spin controls are treated the
        # same way; checkboxes and combo-box activations are discrete steps.
        if isinstance(widget, (QLineEdit, QSpinBox, QDoubleSpinBox)):
            if name in self._history_fields_open:
                return
            self._history_fields_open.add(name)
        self._push_history()
        if isinstance(widget, (QLineEdit, QSpinBox, QDoubleSpinBox)):
            self._history_fields_open.add(name)

    def _field_value(self, name: str) -> Any:
        widget = self.inputs[name]
        if isinstance(widget, QLineEdit):
            text = widget.text().strip()
            if name == "key_press":
                return canonical_key_name(text) or None
            return text
        if isinstance(widget, QCheckBox):
            if widget.checkState() == Qt.CheckState.PartiallyChecked:
                return None
            return widget.isChecked()
        if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            return widget.value()
        if isinstance(widget, QComboBox):
            return widget.currentText()
        return None

    def _field_changed(self, name: str) -> None:
        if self._loading_properties:
            return
        rows = self._selected_rows()
        if not rows:
            return
        if name == "time":
            self._pending_time_value = float(self._field_value("time"))
            return

        widget = self.inputs[name]
        value = self._field_value(name)
        self._push_history_for_field(name, widget)
        changed_rows: list[int] = []
        for row in rows:
            if not 0 <= row < len(self.actions):
                continue
            action = self.actions[row]
            self._apply_property_to_action(action, name, value)
            changed_rows.append(row)
        self._refresh_action_rows(changed_rows)

    @staticmethod
    def _apply_property_to_action(action: dict[str, Any], name: str, value: Any) -> None:
        kind = action["type"]
        data = action.setdefault("data", {})
        if name == "duration" and kind == "wait":
            data["duration"] = float(value)
        elif name == "key" and kind in {"key_down", "key_up"}:
            data["key"] = canonical_key_name(value)
        elif name in {"x", "y"} and kind in {"mouse_move", "mouse_down", "mouse_up", "scroll"}:
            data[name] = int(value)
        elif name == "button" and kind in {"mouse_down", "mouse_up"}:
            data["button"] = str(value).lower()
        elif name == "delta" and kind == "scroll":
            data["delta"] = int(value)
        elif name == "path" and kind in {
            "open_directory", "launch_file", "play_sound", "find_template",
            "run_script", "screenshot",
        }:
            data["path"] = str(value)
        elif name == "volume" and kind == "play_sound":
            data["volume"] = float(value)
        elif name == "text" and kind == "win_notification":
            data["text"] = str(value)
        elif name == "macro_name" and kind == "run_macro":
            data["name"] = str(value)
        elif name == "window_target" and kind in {"activate_window", "close_window"}:
            data["target"] = str(value)
        elif name == "format" and kind == "screenshot":
            data["format"] = str(value).lower()
        elif kind == "find_template" and name in {
            "grayscale", "click", "random_area", "key_press", "press_time",
            "timeout", "threshold", "refresh_rate",
        }:
            data[name] = value

    def _refresh_action_rows(self, rows: list[int]) -> None:
        table = self.ui.tableWidget
        was_blocked = table.blockSignals(True)
        try:
            for row in rows:
                if not 0 <= row < len(self.actions):
                    continue
                action = self.actions[row]
                table.setItem(row, 0, QtWidgets.QTableWidgetItem(format_time(action["time"])))
                table.setItem(row, 1, QtWidgets.QTableWidgetItem(action_summary(action)))
        finally:
            table.blockSignals(was_blocked)
        self._update_macro_summary()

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
                            Qt.CheckState.Checked if bool(value) else Qt.CheckState.Unchecked
                        )
                elif isinstance(widget, QSpinBox):
                    widget.setValue(int(value or 0))
                elif isinstance(widget, QDoubleSpinBox):
                    widget.setValue(float(value or 0.0))
                elif isinstance(widget, QComboBox):
                    index = -1 if value is None else widget.findText(str(value))
                    widget.setCurrentIndex(index)
            self._history_fields_open.clear()
        finally:
            self._loading_properties = False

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
                self, "Select template image", current,
                "Image files (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;All files (*)",
            )
        else:
            path, _ = QFileDialog.getOpenFileName(self, "Select file", current)
        if path:
            self.inputs[name].setText(path)
            self._field_changed(name)
            self._end_field_edit(name)

    def _action_type_changed(self, _index: int) -> None:
        if self._loading_properties:
            return
        rows = self._selected_rows()
        if rows:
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
        values = self._default_field_values()
        values["time"] = self._suggested_time()
        self._set_field_values(values)
        self.ui.label_action_info.setText("New action")

    # --------------------------------------------------------------- macro list
    def _update_macro_summary(self) -> None:
        duration = max((action["time"] for action in self.actions), default=0.0)
        self.ui.label_macro_title.setText(f" [{len(self.actions)}] ({duration:.2f}s)")

    def load_macro_actions(self, selected_rows: list[int] | None = None) -> None:
        table = self.ui.tableWidget
        was_blocked = table.blockSignals(True)
        try:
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
        finally:
            table.blockSignals(was_blocked)
        if selected_rows is None:
            self._editing_rows = []
        self._pending_time_value = None
        self._update_macro_summary()
        self.show_properties()

    def append_live_actions(self, actions: list[dict[str, Any]]) -> None:
        table = self.ui.tableWidget
        was_blocked = table.blockSignals(True)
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
            table.blockSignals(was_blocked)
        self._update_macro_summary()

    def show_properties(self) -> None:
        if self.state in {"playing", "starting_playback", "stopping_playback"}:
            return
        rows = self._selected_rows()
        if (
            self._pending_time_value is not None
            and rows != self._editing_rows
            and not self._committing_pending_time
        ):
            self._commit_pending_time(rows)
            return

        self._editing_rows = rows
        self._history_fields_open.clear()
        if not rows:
            action_type = self.ui.box_actions.currentData() or "wait"
            self._active_action_type = action_type
            self._update_path_label(action_type)
            self.ui.label_action_info.setText("New action")
            self._set_visible_fields(self._field_rules[action_type])
            values = self._default_field_values()
            values["time"] = self._suggested_time()
            self._set_field_values(values)
            return

        selected = [self.actions[row] for row in rows if row < len(self.actions)]
        if not selected:
            return
        types = {action["type"] for action in selected}
        action_type = selected[0]["type"]
        self._active_action_type = action_type
        self._update_path_label(action_type)
        index = self.ui.box_actions.findData(action_type)
        if index >= 0 and self.ui.box_actions.currentIndex() != index:
            self._loading_properties = True
            try:
                self.ui.box_actions.setCurrentIndex(index)
            finally:
                self._loading_properties = False
        self.ui.label_action_info.setText(
            f"Step #{rows[0] + 1}" if len(rows) == 1 else f"{len(rows)} actions selected"
        )
        allowed = self._field_rules.get(action_type, {"time"})
        if len(types) > 1:
            allowed = {"time"}
            self.ui.label_action_info.setText(f"{len(rows)} mixed actions selected (time only)")
        self._set_visible_fields(allowed)
        values = self._action_to_fields(selected[0])
        if len(selected) > 1:
            for name in allowed:
                distinct = [self._action_to_fields(item).get(name) for item in selected]
                if any(value != distinct[0] for value in distinct[1:]):
                    values[name] = None
        self._set_field_values({name: values[name] for name in allowed if name in values})

    def _action_to_fields(self, action: dict[str, Any]) -> dict[str, Any]:
        kind = action["type"]
        data = action.get("data", {})
        values: dict[str, Any] = {"time": action["time"]}
        if kind == "wait":
            values["duration"] = data.get("duration", 0.0)
        elif kind in {"key_down", "key_up"}:
            values["key"] = data.get("key", "")
        elif kind in {"mouse_move", "mouse_down", "mouse_up", "scroll"}:
            values["x"] = data.get("x", 0)
            values["y"] = data.get("y", 0)
            if kind in {"mouse_down", "mouse_up"}:
                values["button"] = data.get("button", "left")
            if kind == "scroll":
                values["delta"] = data.get("delta", 0)
        elif kind in {"open_directory", "launch_file", "run_script", "screenshot"}:
            values["path"] = data.get("path", "")
            if kind == "screenshot":
                values["format"] = data.get("format", "png")
        elif kind == "find_template":
            values.update({
                "path": data.get("path", ""),
                "grayscale": data.get("grayscale", True),
                "click": data.get("click", True),
                "random_area": data.get("random_area", True),
                "key_press": data.get("key_press"),
                "press_time": data.get("press_time", 0.05),
                "timeout": data.get("timeout", 3.0),
                "threshold": data.get("threshold", 0.8),
                "refresh_rate": data.get("refresh_rate", 0.05),
            })
        elif kind == "play_sound":
            values["path"] = data.get("path", "")
            values["volume"] = data.get("volume", 1.0)
        elif kind == "win_notification":
            values["text"] = data.get("text", "")
        elif kind == "run_macro":
            values["macro_name"] = data.get("name", "")
        elif kind in {"activate_window", "close_window"}:
            values["window_target"] = data.get("target", "")
        return values

    def _action_from_fields(self, action_type: str) -> dict[str, Any]:
        data: dict[str, Any]
        if action_type == "wait":
            data = {"duration": self._field_value("duration")}
        elif action_type in {"key_down", "key_up"}:
            data = {"key": canonical_key_name(self._field_value("key"))}
        elif action_type == "mouse_move":
            data = {"x": self._field_value("x"), "y": self._field_value("y")}
        elif action_type in {"mouse_down", "mouse_up"}:
            data = {
                "x": self._field_value("x"), "y": self._field_value("y"),
                "button": self._field_value("button"),
            }
        elif action_type == "scroll":
            data = {
                "x": self._field_value("x"), "y": self._field_value("y"),
                "delta": self._field_value("delta"),
            }
        elif action_type in {"open_directory", "launch_file", "run_script"}:
            data = {"path": self._field_value("path")}
        elif action_type == "find_template":
            data = {
                "path": self._field_value("path"),
                "grayscale": self._field_value("grayscale"),
                "click": self._field_value("click"),
                "random_area": self._field_value("random_area"),
                "key_press": self._field_value("key_press"),
                "press_time": self._field_value("press_time"),
                "timeout": self._field_value("timeout"),
                "threshold": self._field_value("threshold"),
                "refresh_rate": self._field_value("refresh_rate"),
            }
        elif action_type == "play_sound":
            data = {"path": self._field_value("path"), "volume": self._field_value("volume")}
        elif action_type == "win_notification":
            data = {"text": self._field_value("text")}
        elif action_type == "run_macro":
            data = {"name": self._field_value("macro_name")}
        elif action_type in {"activate_window", "close_window"}:
            data = {"target": self._field_value("window_target")}
        elif action_type == "screenshot":
            data = {"path": self._field_value("path"), "format": self._field_value("format")}
        else:
            data = {}
        return validate_action({
            "type": action_type,
            "time": self._field_value("time"),
            "data": data,
        })

    def add_action(self) -> None:
        action_type = self.ui.box_actions.currentData()
        if not action_type:
            return
        try:
            action = self._action_from_fields(action_type)
            self._commit_pending_time(self._selected_rows())
            self._push_history()
            self.actions.append(action)
            inserted_id = id(action)
            self.actions = [
                item for _index, item in sorted(
                    enumerate(self.actions),
                    key=lambda pair: (float(pair[1]["time"]), pair[0]),
                )
            ]
            selected = next(
                index for index, item in enumerate(self.actions)
                if id(item) == inserted_id
            )
            self.load_macro_actions([selected])
        except Exception as exc:
            self._show_error(f"Cannot add action: {exc}")

    def _commit_pending_time(self, next_selected_rows: list[int] | None = None) -> None:
        if self._pending_time_value is None or self._committing_pending_time:
            return
        old_rows = [row for row in self._editing_rows if 0 <= row < len(self.actions)]
        requested = self._pending_time_value
        self._pending_time_value = None
        if not old_rows:
            return

        selected_refs = []
        for row in (next_selected_rows or []):
            if 0 <= row < len(self.actions):
                selected_refs.append(self.actions[row])
        self._push_history()
        first_time = float(self.actions[old_rows[0]]["time"])
        offset = requested - first_time
        for row in old_rows:
            self.actions[row]["time"] = max(0.0, float(self.actions[row]["time"]) + offset)
        self.actions = [
            action for _index, action in sorted(
                enumerate(self.actions), key=lambda pair: (float(pair[1]["time"]), pair[0])
            )
        ]
        selected_ids = {id(action) for action in selected_refs}
        new_rows = [index for index, action in enumerate(self.actions) if id(action) in selected_ids]
        self._committing_pending_time = True
        try:
            self.load_macro_actions(new_rows if new_rows else None)
        finally:
            self._committing_pending_time = False

    def remove_action(self) -> None:
        self._commit_pending_time(self._selected_rows())
        rows = self._selected_rows()
        if not rows:
            return
        self._push_history()
        for row in reversed(rows):
            if 0 <= row < len(self.actions):
                self.actions.pop(row)
        self.load_macro_actions()

    def undo_action_edit(self) -> None:
        if self._pending_time_value is not None:
            self._commit_pending_time(self._selected_rows())
        restored = self.action_history.undo(self.actions)
        if restored is not None:
            self.actions = restored
            self.load_macro_actions()

    def redo_action_edit(self) -> None:
        restored = self.action_history.redo(self.actions)
        if restored is not None:
            self.actions = restored
            self.load_macro_actions()

    def copy_selected_actions(self) -> None:
        self._commit_pending_time(self._selected_rows())
        rows = self._selected_rows()
        if not rows:
            return
        payload = [self.actions[row] for row in rows if 0 <= row < len(self.actions)]
        QtGui.QGuiApplication.clipboard().setText(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        )

    def paste_actions(self) -> None:
        text = QtGui.QGuiApplication.clipboard().text()
        try:
            parsed = json.loads(text)
            source = parsed if isinstance(parsed, list) else [parsed]
            pasted = validate_macro(source)
            if not pasted:
                return
        except Exception:
            return

        self._commit_pending_time(self._selected_rows())
        rows = self._selected_rows()
        insert_at = max(rows) + 1 if rows else len(self.actions)
        dtd = float(self.settings.get("default_time_difference", 0.1))
        original_first = float(pasted[0]["time"])
        desired_first = (
            float(self.actions[insert_at - 1]["time"]) + dtd
            if insert_at > 0 else original_first
        )
        offset = desired_first - original_first
        for action in pasted:
            action["time"] = max(0.0, float(action["time"]) + offset)

        self._push_history()
        inserted_ids = {id(action) for action in pasted}
        self.actions[insert_at:insert_at] = pasted
        self.actions = [
            action for _index, action in sorted(
                enumerate(self.actions), key=lambda pair: (float(pair[1]["time"]), pair[0])
            )
        ]
        selected = [index for index, action in enumerate(self.actions) if id(action) in inserted_ids]
        self.load_macro_actions(selected)

    def _suggested_time(self) -> float:
        dtd = float(self.settings.get("default_time_difference", 0.1))
        if self._editing_rows:
            return max(self.actions[row]["time"] for row in self._editing_rows) + dtd
        if self.actions:
            return max(action["time"] for action in self.actions) + dtd
        return 0.0

    def eventFilter(self, watched, event) -> bool:
        table = getattr(getattr(self, "ui", None), "tableWidget", None)
        if watched is table:
            event_type = event.type()
            if event_type in {QtCore.QEvent.Type.DragEnter, QtCore.QEvent.Type.DragMove}:
                if event.source() is table:
                    event.acceptProposedAction()
                    return True
            elif event_type == QtCore.QEvent.Type.Drop and event.source() is table:
                self._commit_pending_time(self._selected_rows())
                source_rows = self._selected_rows()
                if not source_rows:
                    event.ignore()
                    return True
                point = event.position().toPoint()
                destination_row = table.rowAt(point.y())
                if destination_row < 0:
                    insertion_index = len(self.actions)
                else:
                    rect = table.visualRect(table.model().index(destination_row, 0))
                    insertion_index = destination_row + (1 if point.y() >= rect.center().y() else 0)
                result = reorder_action_block(
                    self.actions,
                    source_rows,
                    insertion_index,
                    float(self.settings.get("default_time_difference", 0.1)),
                )
                if result.actions != self.actions:
                    self._push_history()
                    self.actions = result.actions
                    self.load_macro_actions(result.selected_rows)
                event.acceptProposedAction()
                return True
        return super().eventFilter(watched, event)
