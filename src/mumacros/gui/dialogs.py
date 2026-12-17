"""Dialogs wired directly to the generated Qt Designer interfaces."""

from __future__ import annotations

from typing import Any

from PySide6 import QtCore, QtGui
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QMessageBox

from ui.ui_settings import Ui_Dialog as UiSettingsDialog
from ui.ui_target import Ui_Dialog as UiTargetDialog

from ..config import canonical_key_name
from ..platform.keyboard import key_to_name
from ..platform.preview import capture_window_pixmap
from ..platform.windows import enumerate_windows
from ..version import CURRENT_VERSION
from .theme import apply_combo_popup_theme


class SettingsDialog(QtCore.QObject):
    """Settings workflow backed only by controls in the Designer UI."""

    _SAVE_MODES = {
        ".mmz": "mmz", "mmz": "mmz", ".json": "json", "json": "json",
        ".csv": "csv", "csv": "csv",
    }
    _SAMPLING_MODES = {
        "all": "lossless", "lossless": "lossless", "balanced": "balanced",
        "reduced": "reduced", "clicks only": "clicks_only",
        "clicks_only": "clicks_only",
    }
    _SPECIAL_QT_KEYS = {
        Qt.Key.Key_Backspace: "Key.backspace",
        Qt.Key.Key_Tab: "Key.tab",
        Qt.Key.Key_Return: "Key.enter",
        Qt.Key.Key_Enter: "Key.enter",
        Qt.Key.Key_Escape: "Key.esc",
        Qt.Key.Key_Space: "Key.space",
        Qt.Key.Key_Delete: "Key.delete",
        Qt.Key.Key_Insert: "Key.insert",
        Qt.Key.Key_Home: "Key.home",
        Qt.Key.Key_End: "Key.end",
        Qt.Key.Key_PageUp: "Key.page_up",
        Qt.Key.Key_PageDown: "Key.page_down",
        Qt.Key.Key_Left: "Key.left",
        Qt.Key.Key_Right: "Key.right",
        Qt.Key.Key_Up: "Key.up",
        Qt.Key.Key_Down: "Key.down",
        Qt.Key.Key_Shift: "Key.shift",
        Qt.Key.Key_Control: "Key.ctrl",
        Qt.Key.Key_Alt: "Key.alt",
        Qt.Key.Key_Meta: "Key.cmd",
    }

    def __init__(
        self,
        settings: dict[str, Any],
        on_change,
        on_rebind,
        on_update_check=None,
        on_rebind_complete=None,
    ):
        app = QApplication.instance()
        super().__init__(app)
        self.dialog = QDialog()
        self.ui = UiSettingsDialog()
        self.ui.setupUi(self.dialog)
        self.settings = settings
        self.on_change = on_change
        self.on_rebind = on_rebind
        self.on_update_check = on_update_check
        self.on_rebind_complete = on_rebind_complete
        self._pending_rebind: str | None = None

        self.dialog.setWindowTitle("Settings")
        self.ui.label_settings_version.setText(f"MuMacros v{CURRENT_VERSION}")

        self.macro_mode = self.ui.box_save_format
        self.sampling_mode = self.ui.box_mouse_sampling
        self.update_live = self.ui.btn_toggle_upd_live
        self.input_sender = self.ui.box_input_sender
        self.update_button = self.ui.btn_check_updates

        self._assign_combo_data(self.macro_mode, self._SAVE_MODES)
        self._assign_combo_data(self.sampling_mode, self._SAMPLING_MODES)
        # The Designer UI has the only sender choices: direct and simple.
        for index in range(self.input_sender.count()):
            value = self.input_sender.itemText(index).strip().lower()
            self.input_sender.setItemData(index, value)

        self.ui.btn_settings_key_capture.clicked.connect(
            lambda: self._begin_rebind("capture")
        )
        self.ui.btn_settings_key_macro.clicked.connect(
            lambda: self._begin_rebind("macro")
        )
        self.macro_mode.currentIndexChanged.connect(self._save_values)
        self.sampling_mode.currentIndexChanged.connect(self._save_values)
        self.update_live.toggled.connect(self._update_live_state)
        self.input_sender.currentIndexChanged.connect(self._save_values)
        self.ui.le_default_time_difference.editingFinished.connect(self._save_values)
        self.update_button.clicked.connect(self._request_update_check)
        self.dialog.finished.connect(self._cancel_pending_rebind)

        self._app = app
        if self._app is not None:
            self._app.installEventFilter(self)

        apply_combo_popup_theme(self.dialog)
        self.refresh()

    @staticmethod
    def _assign_combo_data(combo: QComboBox, mapping: dict[str, str]) -> None:
        for index in range(combo.count()):
            text = combo.itemText(index).strip().lower()
            combo.setItemData(index, mapping.get(text, text.lstrip(".")))

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        if index < 0:
            index = combo.findText(str(value), Qt.MatchFlag.MatchFixedString)
        if index >= 0:
            combo.setCurrentIndex(index)

    def refresh(self) -> None:
        controls = (self.macro_mode, self.sampling_mode, self.update_live, self.input_sender)
        old_signals = [control.blockSignals(True) for control in controls]
        try:
            self._set_combo_data(self.macro_mode, self.settings["macro_saving_mode"])
            self._set_combo_data(self.sampling_mode, self.settings["input_sampling"])
            self._set_combo_data(self.input_sender, self.settings["input_sender"])
            self.update_live.setChecked(bool(self.settings["update_live"]))
            self.ui.le_default_time_difference.setText(
                f"{float(self.settings['default_time_difference']):g}"
            )
        finally:
            for control, was_blocked in zip(controls, old_signals):
                control.blockSignals(was_blocked)

        self._sync_update_live_button()
        self.ui.btn_settings_key_capture.setText(
            display_key_name(self.settings["key_capture"])
        )
        self.ui.btn_settings_key_macro.setText(
            display_key_name(self.settings["key_macro"])
        )
        self.ui.btn_settings_key_capture.setChecked(False)
        self.ui.btn_settings_key_macro.setChecked(False)

    def _sync_update_live_button(self) -> None:
        self.update_live.setText("On" if self.update_live.isChecked() else "Off")

    def _update_live_state(self, *_args) -> None:
        self._sync_update_live_button()
        self._save_values()

    def _save_values(self, *_args) -> None:
        save_mode = self.macro_mode.currentData()
        sampling_mode = self.sampling_mode.currentData()
        sender = self.input_sender.currentData()
        self.settings["macro_saving_mode"] = (
            save_mode if save_mode in {"mmz", "json", "csv"} else "mmz"
        )
        self.settings["input_sampling"] = (
            sampling_mode
            if sampling_mode in {"lossless", "balanced", "reduced", "clicks_only"}
            else "lossless"
        )
        self.settings["update_live"] = self.update_live.isChecked()
        self.settings["input_sender"] = sender if sender in {"direct", "simple"} else "direct"
        try:
            value = float(self.ui.le_default_time_difference.text().strip())
            if not 0.0 <= value <= 3600.0:
                raise ValueError
            self.settings["default_time_difference"] = value
        except (TypeError, ValueError):
            self.ui.le_default_time_difference.setText(
                f"{float(self.settings.get('default_time_difference', 0.1)):g}"
            )
        self.on_change()

    def _request_update_check(self) -> None:
        if self.on_update_check is None:
            QMessageBox.information(self.dialog, "MuMacros updates", "Update checking is not configured.")
            return
        self.on_update_check()

    def set_update_status(self, message: str, busy: bool = False) -> None:
        """Expose update progress using the existing native button only."""
        self.update_button.setEnabled(not busy)
        self.update_button.setText("Checking…" if busy else "Check new version")
        self.update_button.setToolTip(message)

    def _begin_rebind(self, kind: str) -> None:
        if self._pending_rebind is not None:
            self._cancel_pending_rebind()
        self._pending_rebind = kind
        button = self._rebind_button(kind)
        button.setChecked(True)
        button.setText("Press a key… (Esc cancels)")
        accepted = self.on_rebind(kind)
        if accepted is False:
            self._pending_rebind = None
            self.refresh()
            return
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
        button.setFocus(Qt.FocusReason.OtherFocusReason)

    def _rebind_button(self, kind: str):
        return (
            self.ui.btn_settings_key_capture
            if kind == "capture"
            else self.ui.btn_settings_key_macro
        )

    def _key_event_name(self, event: QtGui.QKeyEvent) -> str | None:
        qt_key = event.key()
        if qt_key == Qt.Key.Key_Escape:
            return None
        special = self._SPECIAL_QT_KEYS.get(qt_key)
        if special:
            return special
        key_number = int(qt_key)
        first_function_key = int(Qt.Key.Key_F1)
        last_function_key = int(Qt.Key.Key_F35)
        if first_function_key <= key_number <= last_function_key:
            return f"Key.f{key_number - first_function_key + 1}"
        native_vk = int(event.nativeVirtualKey() or 0)
        if 0 < native_vk <= 0xFFFF:
            return f"VK_{native_vk:02X}"
        text = event.text()
        if len(text) == 1 and text.isprintable():
            return text
        return None

    def eventFilter(self, watched, event) -> bool:
        if (
            self._pending_rebind is None
            or event.type() != QtCore.QEvent.Type.KeyPress
            or not self.dialog.isVisible()
            or not self.dialog.isActiveWindow()
        ):
            return False
        key_event = event
        if not isinstance(key_event, QtGui.QKeyEvent) or key_event.isAutoRepeat():
            return True
        kind = self._pending_rebind
        if key_event.key() == Qt.Key.Key_Escape:
            self._finish_rebind(kind, None)
            return True
        key_name = self._key_event_name(key_event)
        if key_name:
            self._finish_rebind(kind, key_name)
        return True

    def _finish_rebind(self, kind: str, key: str | None) -> None:
        self._pending_rebind = None
        if self.on_rebind_complete is not None:
            self.on_rebind_complete(kind, key)
        else:
            self.set_key(kind, key or "")

    def _cancel_pending_rebind(self, *_args) -> None:
        if self._pending_rebind is None:
            return
        kind = self._pending_rebind
        self._pending_rebind = None
        if self.on_rebind_complete is not None:
            self.on_rebind_complete(kind, None)
        self.refresh()

    def set_key(self, kind: str, key: str) -> None:
        setting = "key_capture" if kind == "capture" else "key_macro"
        other_setting = "key_macro" if kind == "capture" else "key_capture"
        normalized = canonical_key_name(key)
        button = self._rebind_button(kind)
        if not normalized:
            QMessageBox.warning(self.dialog, "Invalid hotkey", "A valid key must be selected.")
            self.refresh()
            return
        if normalized == self.settings[other_setting]:
            QMessageBox.warning(
                self.dialog,
                "Duplicate hotkey",
                "Recording and playback must use different keys.",
            )
            self.refresh()
            return
        self.settings[setting] = normalized
        button.setText(display_key_name(normalized))
        button.setChecked(False)
        self.on_change()

    def show(self) -> None:
        self.refresh()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()


class TargetDialog:
    """Window picker built on the existing generated target-selection dialog."""

    def __init__(self, settings: dict[str, Any], on_selected):
        self.dialog = QDialog()
        self.ui = UiTargetDialog()
        self.ui.setupUi(self.dialog)
        self.settings = settings
        self.on_selected = on_selected
        self.windows: list[dict[str, Any]] = []
        self.ui.box_target_processes.currentIndexChanged.connect(self._combo_changed)
        self.ui.le_target_hwnd.editingFinished.connect(self._manual_hwnd_changed)
        self.ui.pushButton.clicked.connect(self._apply)
        self.ui.label_target_preview.setText(
            "Select a window to see its live preview."
        )
        self.ui.label_target_preview.setWordWrap(True)
        self.ui.label_target_preview.setScaledContents(False)
        apply_combo_popup_theme(self.dialog)
        self.dialog.setMinimumSize(680, 640)
        self.dialog.resize(680, 640)
        self._preview_timer = QtCore.QTimer(self.dialog)
        self._preview_timer.setInterval(650)
        self._preview_timer.timeout.connect(self._update_preview)
        self.dialog.finished.connect(self._preview_timer.stop)

    def refresh(self) -> None:
        self.windows = enumerate_windows()
        self.ui.box_target_processes.blockSignals(True)
        self.ui.box_target_processes.clear()
        for item in self.windows:
            self.ui.box_target_processes.addItem(item["title"], item["hwnd"])
        target = self.settings.get("window_target") or {}
        target_hwnd = target.get("hwnd")
        index = self.ui.box_target_processes.findData(target_hwnd)
        if index < 0 and self.ui.box_target_processes.count():
            index = 0
        self.ui.box_target_processes.setCurrentIndex(index)
        self.ui.box_target_processes.blockSignals(False)
        if index >= 0:
            self._combo_changed(index)
        else:
            self._set_preview_message("Select a window to preview it")

    def _combo_changed(self, index: int) -> None:
        if index < 0:
            return
        title = self.ui.box_target_processes.currentText()
        hwnd = self.ui.box_target_processes.currentData()
        self.ui.le_target_name.setText(title)
        self.ui.le_target_hwnd.setText(str(hwnd or ""))
        self._update_preview()

    def _set_preview_message(self, message: str) -> None:
        self.ui.label_target_preview.setPixmap(QtGui.QPixmap())
        self.ui.label_target_preview.setText(message)

    def _update_preview(self) -> None:
        text = self.ui.le_target_hwnd.text().strip()
        try:
            hwnd = int(text)
        except ValueError:
            self._set_preview_message("Select a window to preview it")
            return
        if hwnd <= 0:
            self._set_preview_message("Select a window to preview it")
            return

        pixmap = QtGui.QPixmap()
        try:
            pixmap = capture_window_pixmap(hwnd)
        except Exception:
            pixmap = QtGui.QPixmap()
        if pixmap.isNull():
            try:
                for screen in QApplication.screens():
                    candidate = screen.grabWindow(hwnd)
                    if not candidate.isNull():
                        pixmap = candidate
                        break
            except Exception:
                pixmap = QtGui.QPixmap()
        if pixmap.isNull():
            self._set_preview_message(
                "Preview unavailable. Restore the selected window and keep it visible."
            )
            return

        scaled = pixmap.scaled(
            self.ui.label_target_preview.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.ui.label_target_preview.setText("")
        self.ui.label_target_preview.setPixmap(scaled)
        self.ui.label_target_preview.setToolTip(
            f"Live preview: {self.ui.le_target_name.text()} (HWND {hwnd})"
        )

    def _manual_hwnd_changed(self) -> None:
        text = self.ui.le_target_hwnd.text().strip()
        try:
            hwnd = int(text)
        except ValueError:
            return
        if hwnd <= 0:
            return
        title = self.ui.le_target_name.text().strip()
        self._set_target(title, hwnd)
        self._update_preview()

    def _apply(self) -> None:
        try:
            hwnd = int(self.ui.le_target_hwnd.text().strip())
        except ValueError:
            QMessageBox.warning(self.dialog, "Invalid target", "Enter a valid window handle.")
            return
        title = self.ui.le_target_name.text().strip()
        if hwnd <= 0:
            QMessageBox.warning(self.dialog, "Invalid target", "Select a valid target window.")
            return
        self._set_target(title, hwnd)
        self._update_preview()
        self.dialog.accept()

    def _set_target(self, title: str, hwnd: int) -> None:
        target = {"title": title, "hwnd": int(hwnd)}
        self.settings["window_target"] = target
        self.on_selected(target)

    def show(self) -> None:
        self.refresh()
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
        self._update_preview()
        self._preview_timer.start()


def display_key_name(value: str) -> str:
    """Human-readable key label with no pynput repr quotes."""
    text = canonical_key_name(value)
    if text.startswith("Key."):
        name = text[4:].replace("_", " ")
        return name.upper() if name.startswith("f") and name[1:].isdigit() else name.title()
    if text.startswith("VK_"):
        try:
            virtual_key = int(text[3:], 16)
        except ValueError:
            return text
        if 0x30 <= virtual_key <= 0x39 or 0x41 <= virtual_key <= 0x5A:
            return chr(virtual_key)
        names = {
            0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x1B: "Esc",
            0x20: "Space", 0x21: "Page Up", 0x22: "Page Down",
            0x23: "End", 0x24: "Home", 0x25: "Left", 0x26: "Up",
            0x27: "Right", 0x28: "Down", 0x2D: "Insert", 0x2E: "Delete",
        }
        if 0x70 <= virtual_key <= 0x87:
            return f"F{virtual_key - 0x6F}"
        return names.get(virtual_key, text)
    return text.upper() if len(text) == 1 else text
