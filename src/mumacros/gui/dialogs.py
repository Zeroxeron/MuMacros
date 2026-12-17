"""Dialogs that extend the existing generated Qt interfaces at runtime."""

from __future__ import annotations

from typing import Any

from PySide6 import QtCore, QtGui
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton
)

from ui.ui_settings import Ui_Dialog as UiSettingsDialog
from ui.ui_target import Ui_Dialog as UiTargetDialog

from ..config import canonical_key_name
from ..platform.keyboard import key_to_name
from ..platform.preview import capture_window_pixmap
from ..platform.windows import enumerate_windows
from ..version import CURRENT_VERSION
from .theme import apply_combo_popup_theme


class SettingsDialog:
    """Settings workflow backed directly by the generated native UI controls."""

    _SAVE_MODES = {
        ".mmz": "mmz",
        "mmz": "mmz",
        ".json": "json",
        "json": "json",
        ".csv": "csv",
        "csv": "csv",
    }
    _SAMPLING_MODES = {
        "all": "lossless",
        "lossless": "lossless",
        "balanced": "balanced",
        "reduced": "reduced",
    }

    def __init__(self, settings: dict[str, Any], on_change, on_rebind, on_update_check=None):
        self.dialog = QDialog()
        self.ui = UiSettingsDialog()
        self.ui.setupUi(self.dialog)
        self.settings = settings
        self.on_change = on_change
        self.on_rebind = on_rebind
        self.on_update_check = on_update_check
        self.ui.label_settings_version.setText(f"MuMacros v{CURRENT_VERSION}")

        self.update_button = QPushButton("Check for updates", self.dialog)
        self.update_button.setObjectName("btn_check_updates")
        self.update_button.setStyleSheet(
            "QPushButton { color: #eeeeee; background-color: #414141; "
            "border: 1px solid #666666; border-radius: 4px; padding: 5px 10px; }"
            "QPushButton:hover { background-color: #555555; }"
            "QPushButton:disabled { color: #999999; }"
        )
        self.update_status = QLabel("Check GitHub Releases for a newer version.", self.dialog)
        self.update_status.setObjectName("label_update_status")
        self.update_status.setWordWrap(True)
        self.update_status.setStyleSheet("QLabel { color: #bbbbbb; font-size: 9pt; }")
        self.ui.verticalLayout.addWidget(self.update_button)
        self.ui.verticalLayout.addWidget(self.update_status)
        self.update_button.clicked.connect(self._request_update_check)
        self.dialog.setMinimumSize(350, 370)
        self.dialog.setMaximumSize(350, 430)
        self.dialog.resize(350, 400)

        # These controls are part of the current Designer UI. Set itemData
        # values once so the rest of the application uses stable config keys
        # rather than depending on the displayed label text.
        self.macro_mode = self.ui.box_save_format
        self.sampling_mode = self.ui.box_mouse_sampling
        self.update_live = self.ui.o_update_live
        self.input_sender = self.ui.box_input_sender
        self._assign_combo_data(self.macro_mode, self._SAVE_MODES)
        self._assign_combo_data(self.sampling_mode, self._SAMPLING_MODES)
        for index in range(self.input_sender.count()):
            text = self.input_sender.itemText(index).strip().lower()
            self.input_sender.setItemData(index, text)
        # The Designer file keeps the original pynput option. Add the second
        # supported backend here so the native control remains the single UI.
        if self.input_sender.findData("pydirectinput") < 0:
            self.input_sender.addItem("PyDirectInput", "pydirectinput")

        # The Designer uses a radio button for this single toggle; disable
        # auto-exclusivity so users can switch the option back off.
        self.update_live.setAutoExclusive(False)
        self.ui.btn_settings_key_capture.clicked.connect(
            lambda: self.on_rebind("capture")
        )
        self.ui.btn_settings_key_macro.clicked.connect(
            lambda: self.on_rebind("macro")
        )
        self.macro_mode.currentIndexChanged.connect(self._save_values)
        self.sampling_mode.currentIndexChanged.connect(self._save_values)
        self.update_live.toggled.connect(self._update_live_state)
        self.input_sender.currentIndexChanged.connect(self._save_values)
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
            # Settings can outlive a translated label; use the known text map
            # as a fallback without adding another widget or option.
            index = combo.findText(str(value), Qt.MatchFlag.MatchFixedString)
        if index >= 0:
            combo.setCurrentIndex(index)

    def refresh(self) -> None:
        macro_signals = self.macro_mode.blockSignals(True)
        sampling_signals = self.sampling_mode.blockSignals(True)
        live_signals = self.update_live.blockSignals(True)
        sender_signals = self.input_sender.blockSignals(True)
        try:
            self._set_combo_data(self.macro_mode, self.settings["macro_saving_mode"])
            self._set_combo_data(self.sampling_mode, self.settings["input_sampling"])
            self._set_combo_data(self.input_sender, self.settings["input_sender"])
            self.update_live.setChecked(bool(self.settings["update_live"]))
        finally:
            self.macro_mode.blockSignals(macro_signals)
            self.sampling_mode.blockSignals(sampling_signals)
            self.update_live.blockSignals(live_signals)
            self.input_sender.blockSignals(sender_signals)

        self._sync_update_live_label()
        self.ui.btn_settings_key_capture.setText(
            display_key_name(self.settings["key_capture"])
        )
        self.ui.btn_settings_key_macro.setText(
            display_key_name(self.settings["key_macro"])
        )
        self.ui.btn_settings_key_capture.setChecked(False)
        self.ui.btn_settings_key_macro.setChecked(False)

    def _sync_update_live_label(self) -> None:
        self.update_live.setText(
            "Enabled" if self.update_live.isChecked() else "Disabled"
        )

    def _update_live_state(self, *_args) -> None:
        self._sync_update_live_label()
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
            if sampling_mode in {"lossless", "balanced", "reduced"}
            else "lossless"
        )
        self.settings["update_live"] = self.update_live.isChecked()
        self.settings["input_sender"] = (
            sender if sender in {"pynput", "pydirectinput"} else "pydirectinput"
        )
        self.on_change()

    def _request_update_check(self) -> None:
        if self.on_update_check is None:
            self.set_update_status("Update checking is not configured.")
            return
        self.on_update_check()

    def set_update_status(self, message: str, busy: bool = False) -> None:
        self.update_status.setText(message)
        self.update_button.setEnabled(not busy)
        self.update_button.setText("Checking…" if busy else "Check for updates")

    def set_key(self, kind: str, key: str) -> None:
        setting = "key_capture" if kind == "capture" else "key_macro"
        other_setting = "key_macro" if kind == "capture" else "key_capture"
        normalized = canonical_key_name(key)
        button = (
            self.ui.btn_settings_key_capture
            if kind == "capture"
            else self.ui.btn_settings_key_macro
        )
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
        self.apply_button = QPushButton("Use selected window", self.dialog)
        self.ui.verticalLayout.insertWidget(
            max(0, self.ui.verticalLayout.count() - 2), self.apply_button
        )
        self.ui.box_target_processes.currentIndexChanged.connect(self._combo_changed)
        self.ui.le_target_hwnd.editingFinished.connect(self._manual_hwnd_changed)
        self.apply_button.clicked.connect(self._apply)
        self.ui.label_target_preview.setText(
            "Select a window to see its live preview."
        )
        self.ui.label_target_preview.setWordWrap(True)
        self.ui.label_target_preview.setScaledContents(False)
        apply_combo_popup_theme(self.dialog)
        # The existing generated form is slightly shorter than the fixed
        # 640x360 preview plus its selectors. Expand it at runtime rather than
        # editing the generated UI source.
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
        """Show a live thumbnail of the currently selected native window."""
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

        target_size = self.ui.label_target_preview.size()
        scaled = pixmap.scaled(
            target_size,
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
        return names.get(virtual_key, text)
    return text.upper() if len(text) == 1 else text



