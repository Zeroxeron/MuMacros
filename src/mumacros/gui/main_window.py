"""Main Qt window and application workflow coordination."""

from __future__ import annotations

import copy
import logging
import os
import threading
from collections import deque
from pathlib import Path
from typing import Any

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from ui.ui_main import Ui_MainWindow

from ..actions.registry import ActionContext, ActionRegistry
from ..config import SettingsStore
from ..models import action_summary
from ..playback.backends import DeferredInputBackend, PynputBackend, PyDirectInputBackend
from ..playback.engine import PlaybackEngine
from ..platform.windows import focus_window
from ..recording import RecordingSession
from ..storage.repository import MacroRepository
from ..update import GitHubUpdateClient
from ..version import CURRENT_VERSION
from .action_editor import ActionEditorMixin
from .dialogs import SettingsDialog, TargetDialog, key_to_name
from .theme import apply_combo_popup_theme

LOGGER = logging.getLogger("mumacros")


class AppSignals(QObject):
    record_requested = Signal(bool)
    playback_requested = Signal(bool)
    playback_row = Signal(int)
    playback_status = Signal(str)
    playback_finished = Signal(object)
    error = Signal(str)
    update_check_finished = Signal(object)
    update_check_failed = Signal(str)
    update_download_finished = Signal(str)
    update_download_failed = Signal(str)


class MuMacrosWindow(ActionEditorMixin, QtWidgets.QMainWindow):
    def __init__(self, project_root: Path, *, enable_global_hooks: bool = True):
        super().__init__()
        self.project_root = project_root
        self._enable_global_hooks = bool(enable_global_hooks)
        self.settings_store = SettingsStore(project_root / "launch_settings.json")
        self.settings = self.settings_store.load()
        self.repository = MacroRepository(project_root / "macros")
        self.recorder = RecordingSession()
        self.actions: list[dict[str, Any]] = []
        self.state = "idle"
        self._state_lock = threading.RLock()
        self._binding_target: str | None = None
        self._stop_event: threading.Event | None = None
        self._playback_thread: threading.Thread | None = None
        self._listener_map: dict[str, Any] = {}
        self._listener_import_error_reported = False
        self._closing = False
        self._pending_live_actions: deque[dict[str, Any]] = deque()
        self._pending_live_lock = threading.Lock()
        self._ui_recording_ready = True
        self._loading_properties = False
        self._editing_rows: list[int] = []
        self._dirty_fields: set[str] = set()
        self._active_action_type = "wait"
        self._update_client: GitHubUpdateClient | None = None
        self._update_release = None
        self._update_thread: threading.Thread | None = None
        self._update_download_thread: threading.Thread | None = None

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        apply_combo_popup_theme(self)
        self.setWindowTitle(f"MuMacros v{CURRENT_VERSION}")
        app_icon_path = self.project_root / "icon.ico"
        app_icon = QtGui.QIcon(str(app_icon_path)) if app_icon_path.is_file() else QtGui.QIcon()
        if not app_icon.isNull():
            self.setWindowIcon(app_icon)
        else:
            self.setWindowIcon(QtGui.QIcon(":/icons/icons/logo.png"))
        self.signals = AppSignals()
        self.signals.record_requested.connect(self._request_recording)
        self.signals.playback_requested.connect(self._request_playback)
        self.signals.playback_row.connect(self._select_playback_row)
        self.signals.playback_status.connect(self.ui.label_status.setText)
        self.signals.playback_finished.connect(self._playback_finished)
        self.signals.error.connect(self._show_error)
        self.signals.update_check_finished.connect(self._on_update_check_finished)
        self.signals.update_check_failed.connect(self._on_update_check_failed)
        self.signals.update_download_finished.connect(self._on_update_download_finished)
        self.signals.update_download_failed.connect(self._on_update_download_failed)

        self._live_update_timer = QtCore.QTimer(self)
        self._live_update_timer.setInterval(50)
        self._live_update_timer.timeout.connect(self._flush_live_actions)
        self._live_update_timer.start()
        self._listener_watchdog = QtCore.QTimer(self)
        self._listener_watchdog.setInterval(2500)
        self._listener_watchdog.timeout.connect(self._ensure_input_listeners)
        self._listener_watchdog.start()

        self.settings_dialog = SettingsDialog(
            self.settings,
            self._save_settings,
            self._begin_keybind,
            self._check_for_updates,
            on_rebind_complete=self._apply_rebind,
        )
        self.target_dialog = TargetDialog(
            self.settings, self._target_selected
        )

        self._setup_actions_ui()
        self._setup_action_shortcuts()
        self._application = QtWidgets.QApplication.instance()
        if self._application is not None:
            self._application.installEventFilter(self)
        self._connect_ui()
        self._load_settings_into_ui()
        self._load_current_macro()
        if self._enable_global_hooks:
            self._start_input_listeners()

    # ------------------------------------------------------------------ UI
    def _connect_ui(self) -> None:
        self.ui.btn_record.clicked.connect(self._record_button_clicked)
        self.ui.btn_macro_run.clicked.connect(self._playback_button_clicked)
        self.ui.btn_settings.clicked.connect(self.settings_dialog.show)
        self.ui.btn_screen.clicked.connect(self.switch_target_screen)
        self.ui.btn_game.clicked.connect(self.open_target_selector)
        self.ui.btn_action_add.clicked.connect(self.add_action)
        self.ui.btn_action_remove.clicked.connect(self.remove_action)
        self.ui.btn_macro_save.clicked.connect(self.save_macro)
        self.ui.btn_macro_new.clicked.connect(self.new_macro)
        self.ui.btn_macro_delete.clicked.connect(self.clear_macro)
        self.ui.btn_open_folder.clicked.connect(self.open_macro_folder)
        self.ui.o_repeat.toggled.connect(self._repeat_toggled)
        self.ui.le_repeats.editingFinished.connect(self._repeat_count_changed)
        self.ui.le_macro.editingFinished.connect(self._macro_name_committed)
        self.ui.btn_mouse.toggled.connect(self._mouse_capture_toggled)
        self.ui.btn_keyboard.toggled.connect(self._keyboard_capture_toggled)
        self.ui.tableWidget.itemSelectionChanged.connect(self.show_properties)
        self.ui.box_actions.currentIndexChanged.connect(self._action_type_changed)

    def _setup_action_shortcuts(self) -> None:
        """Bind common editing shortcuts to the action list and editor."""
        table = self.ui.tableWidget
        self._action_shortcuts = []
        bindings = (
            (QtGui.QKeySequence.StandardKey.Copy, self.copy_selected_actions, table),
            (QtGui.QKeySequence.StandardKey.Paste, self.paste_actions, table),
            (QtGui.QKeySequence(QtCore.Qt.Key.Key_Delete), self.remove_action, table),
            (QtGui.QKeySequence.StandardKey.Undo, self.undo_action_edit, table),
            (QtGui.QKeySequence.StandardKey.Redo, self.redo_action_edit, table),
        )
        for sequence, callback, parent in bindings:
            shortcut = QtGui.QShortcut(sequence, parent)
            shortcut.setContext(
                QtCore.Qt.ShortcutContext.WidgetShortcut
            )
            shortcut.activated.connect(callback)
            self._action_shortcuts.append(shortcut)

    def _load_settings_into_ui(self) -> None:
        self.ui.le_macro.setText(self.settings["current_macro"])
        self.ui.le_repeats.setText(str(self.settings["loop_count"]))
        self.ui.o_repeat.setChecked(self.settings["infinite"])
        self.ui.btn_mouse.setChecked(not self.settings["capture_mouse"])
        self.ui.btn_keyboard.setChecked(not self.settings["capture_keyboard"])
        self.ui.btn_mouse.setToolTip("Toggle mouse recording")
        self.ui.btn_keyboard.setToolTip("Toggle keyboard recording")
        self._update_target_ui()
        self.settings_dialog.refresh()
        self._save_settings()

    def _load_current_macro(self) -> None:
        name = self.settings.get("current_macro", "new_macro")
        try:
            self.actions = self.repository.load(name, self.settings["macro_saving_mode"])
            self._set_macro_name_valid(True)
        except FileNotFoundError:
            self.actions = []
            self._set_macro_name_valid(False)
        except Exception as exc:
            self.actions = []
            self._set_macro_name_valid(False)
            LOGGER.exception("Unable to load current macro")
            self._show_error(f"Unable to load macro '{name}': {exc}")
        self.load_macro_actions()

    def _macro_name_committed(self) -> None:
        self._commit_pending_time(self._selected_rows())
        name = self.ui.le_macro.text().strip()
        try:
            clean = self.repository.validate_name(name)
            self.settings["current_macro"] = clean
            self.actions = self.repository.load(clean, self.settings["macro_saving_mode"])
            self.action_history.clear()
            self._set_macro_name_valid(True)
            self.load_macro_actions()
            self._save_settings()
        except FileNotFoundError:
            self._set_macro_name_valid(False)
        except Exception as exc:
            self._show_error(str(exc))
            self._set_macro_name_valid(False)

    def save_macro(self) -> None:
        self._commit_pending_time(self._selected_rows())
        try:
            name = self.repository.validate_name(self.ui.le_macro.text())
            path = self.repository.save(
                name, self.actions, self.settings["macro_saving_mode"]
            )
            self.settings["current_macro"] = name
            self._set_macro_name_valid(True)
            self._save_settings()
            self.ui.label_status.setText(f"Saved {path.name}")
        except Exception as exc:
            self._show_error(f"Unable to save macro: {exc}")

    def new_macro(self) -> None:
        self._commit_pending_time(self._selected_rows())
        if self.actions:
            self._push_history()
        self.actions = []
        self.action_history.clear()
        self.ui.le_macro.setText("new_macro")
        self.settings["current_macro"] = "new_macro"
        self._set_macro_name_valid(True)
        self.load_macro_actions()
        self._save_settings()

    def clear_macro(self) -> None:
        self._commit_pending_time(self._selected_rows())
        if self.actions:
            self._push_history()
        self.actions = []
        self.load_macro_actions()

    def _set_macro_name_valid(self, valid: bool) -> None:
        if valid:
            self.ui.le_macro.setStyleSheet(
                "QLineEdit{background-color: rgba(92,92,92,155); color: rgb(237,255,237); font-size: 20px; border-radius: 8px;}"
            )
        else:
            self.ui.le_macro.setStyleSheet(
                "QLineEdit{background-color: rgba(92,92,92,155); color: rgb(255,100,100); font-size: 20px; border-radius: 8px;}"
            )

    def open_macro_folder(self) -> None:
        self.repository.directory.mkdir(parents=True, exist_ok=True)
        try:
            if os.name == "nt":
                os.startfile(str(self.repository.directory))
            else:
                QtGui.QDesktopServices.openUrl(
                    QtCore.QUrl.fromLocalFile(str(self.repository.directory))
                )
        except Exception as exc:
            self._show_error(f"Unable to open macro folder: {exc}")

    # ------------------------------------------------------- action editing
    def _record_button_clicked(self, checked: bool) -> None:
        self._request_recording(bool(checked))

    def _request_recording(self, start: bool) -> None:
        if start:
            self._commit_pending_time(self._selected_rows())
        prestarted = False
        with self._state_lock:
            if start:
                # An empty-list hotkey start is prestarted in the listener to
                # avoid losing the first events. Existing actions require a
                # GUI confirmation, so that path is started on the GUI thread.
                prestarted = self.state == "recording" and self.recorder.active
                if not prestarted and self.state not in {"idle", "starting_record"}:
                    self.ui.btn_record.setChecked(self.state == "recording")
                    return
                if not prestarted:
                    self.state = "starting_record"
            else:
                if self.state not in {"recording", "stopping_record"}:
                    self.ui.btn_record.setChecked(False)
                    return
                self.state = "stopping_record"

        if start:
            if not prestarted and self.actions:
                answer = QMessageBox.question(
                    self,
                    "Replace current action list?",
                    "Recording will replace the current action list. Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    with self._state_lock:
                        self.state = "idle"
                    self.ui.btn_record.setChecked(False)
                    self.ui.label_status.setText("Recording cancelled")
                    return

            try:
                if not prestarted:
                    self._push_history() if self.actions else None
                    self.recorder.start(self.settings["input_sampling"])
                    with self._pending_live_lock:
                        self._pending_live_actions.clear()
                with self._state_lock:
                    self.actions = []
                    self.state = "recording"
                    self._ui_recording_ready = True
                self.load_macro_actions()
                self._flush_live_actions()
                self.ui.btn_record.setChecked(True)
                self.ui.label_status.setText("[Capturing] ...")
            except Exception as exc:
                with self._state_lock:
                    self.state = "idle"
                self.ui.btn_record.setChecked(False)
                self._show_error(str(exc))
        else:
            self.actions = self.recorder.stop()
            with self._state_lock:
                self.state = "idle"
                self._ui_recording_ready = False
            with self._pending_live_lock:
                self._pending_live_actions.clear()
            self.ui.btn_record.setChecked(False)
            self.ui.label_status.setText("Idle")
            self.load_macro_actions()

    def _playback_button_clicked(self, checked: bool) -> None:
        self._request_playback(bool(checked))

    def _request_playback(self, start: bool) -> None:
        if start:
            self._commit_pending_time(self._selected_rows())
        if not start:
            if self._stop_event is not None:
                self._stop_event.set()
            with self._state_lock:
                if self.state in {"playing", "starting_playback"}:
                    self.state = "stopping_playback"
            self.ui.label_status.setText("[Stopping] ...")
            self.ui.btn_macro_run.setChecked(False)
            return

        with self._state_lock:
            if self.state not in {"idle", "starting_playback"}:
                self.ui.btn_macro_run.setChecked(self.state in {"playing", "stopping_playback"})
                return
            self.state = "starting_playback"
        if not self.actions:
            with self._state_lock:
                self.state = "idle"
            self.ui.btn_macro_run.setChecked(False)
            self._show_error("The current macro has no actions.")
            return
        try:
            self.repository.validate_name(self.ui.le_macro.text())
            backend = DeferredInputBackend(self._create_input_backend)
        except Exception as exc:
            with self._state_lock:
                self.state = "idle"
            self.ui.btn_macro_run.setChecked(False)
            self._show_error(str(exc))
            return

        self._stop_event = threading.Event()
        self.ui.btn_macro_run.setChecked(True)
        self.ui.label_status.setText("[Running] ...")
        actions_snapshot = copy.deepcopy(self.actions)
        loop_count = max(1, int(self.settings["loop_count"]))
        infinite = bool(self.settings["infinite"])
        registry = ActionRegistry.with_builtins()
        context = ActionContext(
            input_backend=backend,
            repository=self.repository,
            stop_event=self._stop_event,
            frame_provider=self._create_template_frame_provider(),
            logger=LOGGER,
            resources={
                "project_root": self.project_root,
                "notification_hwnd": int(self.winId()),
            },
        )
        nested_state = {"depth": 0}

        def run_nested(name: str, stop_event: threading.Event) -> None:
            nested_state["depth"] += 1
            try:
                if nested_state["depth"] > 16:
                    raise RuntimeError("Nested macro call depth exceeded (16)")
                nested_actions = self.repository.load(name, self.settings["macro_saving_mode"])
                nested_context = ActionContext(
                    input_backend=backend,
                    repository=self.repository,
                    stop_event=stop_event,
                    macro_runner=run_nested,
                    frame_provider=context.frame_provider,
                    logger=LOGGER,
                    resources=context.resources,
                )
                PlaybackEngine(registry, nested_context).run(
                    nested_actions,
                    stop_event,
                    loop_count=1,
                    infinite=False,
                    release_on_exit=False,
                )
            finally:
                nested_state["depth"] -= 1

        context.macro_runner = run_nested
        engine = PlaybackEngine(registry, context)
        self._playback_thread = threading.Thread(
            target=self._playback_worker,
            args=(engine, actions_snapshot, self._stop_event, loop_count, infinite),
            name="MuMacrosPlayback",
            daemon=True,
        )
        with self._state_lock:
            self.state = "playing"
        self._playback_thread.start()
        self._save_settings()

    def _create_template_frame_provider(self):
        """Return a lazy frame callback; no screen pixels are captured here."""
        if self.settings.get("screen_mode", True):
            def capture_screen():
                from ..platform.capture import capture_desktop_frame
                return capture_desktop_frame()
            return capture_screen

        target = self.settings.get("window_target") or {}
        hwnd = int(target.get("hwnd") or 0)

        def capture_target():
            # Validate the target only when a screenshot/template action asks
            # for pixels. Utility-only macros must still be able to run when
            # window mode is selected but no target is currently configured.
            if hwnd <= 0:
                raise RuntimeError(
                    "Select a target window before using window-mode capture."
                )
            from ..platform.capture import capture_window_frame
            return capture_window_frame(hwnd)

        return capture_target

    def _create_input_backend(self):
        sender = self.settings.get("input_sender", "direct")

        # Always inject real desktop input. Window-message simulation is ignored
        # by many applications, so a selected target is foregrounded first and
        # the configured desktop-level sender injects the input stream.
        if not self.settings["screen_mode"]:
            target = self.settings.get("window_target")
            if not target:
                raise RuntimeError("Select a target window before using window mode.")
            focus_window(int(target["hwnd"]))

        if sender == "direct":
            return PyDirectInputBackend()
        if sender == "simple":
            return PynputBackend()
        raise RuntimeError(f"Unsupported input sender: {sender!r}")

    def _playback_worker(
        self,
        engine: PlaybackEngine,
        actions: list[dict[str, Any]],
        stop_event: threading.Event,
        loop_count: int,
        infinite: bool,
    ) -> None:
        try:
            result = engine.run(
                actions,
                stop_event,
                loop_count=loop_count,
                infinite=infinite,
                on_action=lambda row, action, loop: self._emit_playback_action(row, action, loop),
            )
            if not self._closing:
                self.signals.playback_finished.emit(result)
        except Exception as exc:
            LOGGER.exception("Playback stopped because an action failed")
            if not self._closing:
                self.signals.error.emit(str(exc))
                self.signals.playback_finished.emit(None)

    def _emit_playback_action(self, row: int, action: dict[str, Any], loop: int) -> None:
        if self._closing:
            return
        self.signals.playback_row.emit(row)
        self.signals.playback_status.emit(
            f"[Loop {loop}] {action['type']} — {action_summary(action)}"
        )

    def _playback_finished(self, result: Any) -> None:
        with self._state_lock:
            self.state = "idle"
        self.ui.btn_macro_run.setChecked(False)
        if result is not None:
            state = "Cancelled" if result.cancelled else "Completed"
            self.ui.label_status.setText(
                f"[{state}] {result.completed_loops} loop(s), {result.executed_actions} action(s)"
            )
        else:
            self.ui.label_status.setText("[Failed]")
        self.load_macro_actions()

    def _select_playback_row(self, row: int) -> None:
        if 0 <= row < self.ui.tableWidget.rowCount():
            self.ui.tableWidget.setCurrentCell(row, 1)

    # --------------------------------------------------------- input listeners
    def _start_input_listeners(self, notify: bool = True) -> None:
        try:
            from pynput import keyboard, mouse
        except Exception as exc:
            if not self._listener_import_error_reported:
                LOGGER.warning("Input listeners could not be started: %s", exc)
                self._listener_import_error_reported = True
            if notify:
                self.signals.error.emit(
                    f"Input capture requires pynput and an available desktop session: {exc}"
                )
            return

        specifications = {
            "keyboard": (
                keyboard.Listener,
                {
                    "on_press": self._guard_listener_callback(self._on_key_press),
                    "on_release": self._guard_listener_callback(self._on_key_release),
                },
            ),
            "mouse": (
                mouse.Listener,
                {
                    "on_move": self._guard_listener_callback(self._on_mouse_move),
                    "on_click": self._guard_listener_callback(self._on_mouse_click),
                    "on_scroll": self._guard_listener_callback(self._on_mouse_scroll),
                },
            ),
        }
        errors: list[str] = []
        for name, (listener_type, callbacks) in specifications.items():
            existing = self._listener_map.get(name)
            if existing is not None and existing.is_alive():
                continue
            try:
                listener = listener_type(**callbacks)
                listener.start()
                # Listener.wait() returns as soon as the native hook is ready,
                # avoiding a startup race with the first recorded keystroke.
                listener.wait()
                if not listener.is_alive():
                    raise RuntimeError("native input hook exited during startup")
                self._listener_map[name] = listener
            except Exception as exc:
                errors.append(f"{name}: {exc}")
                LOGGER.warning("Unable to start %s input listener: %s", name, exc)

        if len(self._listener_map) == 2:
            self._listener_import_error_reported = False

        if errors and notify:
            self.signals.error.emit(
                "Input capture is partially unavailable: " + "; ".join(errors)
            )

    @staticmethod
    def _guard_listener_callback(callback):
        """Prevent a single malformed event from terminating pynput's hook."""
        def guarded(*args):
            try:
                return callback(*args)
            except Exception:
                LOGGER.exception("Unhandled error in global input callback")
                return None
        return guarded

    def _ensure_input_listeners(self) -> None:
        if self._closing or not self._enable_global_hooks:
            return
        dead = [
            name for name in ("keyboard", "mouse")
            if name not in self._listener_map
            or not self._listener_map[name].is_alive()
        ]
        if dead:
            for name in dead:
                self._listener_map.pop(name, None)
            LOGGER.warning("Restarting stopped global input listener(s): %s", ", ".join(dead))
            self._start_input_listeners(notify=False)

    def _queue_live_action(self, action: dict[str, Any] | None) -> None:
        if action is None or not self.settings.get("update_live", True):
            return
        with self._pending_live_lock:
            self._pending_live_actions.append(action)

    def _flush_live_actions(self) -> None:
        if self._closing:
            return
        if self.state != "recording" or not self._ui_recording_ready:
            return
        with self._pending_live_lock:
            pending = list(self._pending_live_actions)
            self._pending_live_actions.clear()
        if not pending:
            return
        self.append_live_actions(pending)

    def _on_key_press(self, key: Any) -> None:
        key_name = key_to_name(key)
        with self._state_lock:
            state = self.state
            if state == "keybinding":
                # SettingsDialog captures the focused Qt key event and returns
                # it through _apply_rebind. Ignore the parallel global hook.
                return
            if state == "idle":
                if key_name == self.settings["key_capture"]:
                    if self.actions:
                        self.state = "starting_record"
                        self.signals.record_requested.emit(True)
                        return
                    try:
                        self.recorder.start(self.settings["input_sampling"])
                        with self._pending_live_lock:
                            self._pending_live_actions.clear()
                        self._ui_recording_ready = False
                        self.state = "recording"
                    except Exception as exc:
                        self.state = "idle"
                        self.signals.error.emit(f"Unable to start recording: {exc}")
                        return
                    self.signals.record_requested.emit(True)
                    return
                if key_name == self.settings["key_macro"]:
                    self.state = "starting_playback"
                    self.signals.playback_requested.emit(True)
                    return
            elif state == "recording":
                if key_name == self.settings["key_capture"]:
                    self.state = "stopping_record"
                    self.signals.record_requested.emit(False)
                    return
                if self.settings["capture_keyboard"]:
                    self._queue_live_action(
                        self.recorder.record_key_down_with_action(key_name)
                    )
            elif state in {"playing", "stopping_playback"}:
                if key_name == self.settings["key_macro"] and self._stop_event is not None:
                    self.state = "stopping_playback"
                    self._stop_event.set()
                    self.signals.playback_status.emit("[Stopping] ...")

    def _on_key_release(self, key: Any) -> None:
        key_name = key_to_name(key)
        with self._state_lock:
            if self.state == "recording" and self.settings["capture_keyboard"]:
                if key_name != self.settings["key_capture"]:
                    self._queue_live_action(
                        self.recorder.record_key_up_with_action(key_name)
                    )

    def _on_mouse_move(self, x: int, y: int, _injected: bool = False) -> None:
        with self._state_lock:
            if self.state == "recording" and self.settings["capture_mouse"]:
                self._queue_live_action(self.recorder.record_with_action(
                    "mouse_move", {"x": int(x), "y": int(y)}
                ))

    def _on_mouse_click(
        self, x: int, y: int, button: Any, pressed: bool, _injected: bool = False
    ) -> None:
        with self._state_lock:
            if self.state != "recording" or not self.settings["capture_mouse"]:
                return
            button_name = str(button).split(".")[-1].lower()
            kind = "mouse_down" if pressed else "mouse_up"
            self._queue_live_action(self.recorder.record_with_action(kind, {
                "x": int(x), "y": int(y), "button": button_name,
            }))

    def _on_mouse_scroll(
        self, x: int, y: int, _dx: int, dy: int, _injected: bool = False
    ) -> None:
        with self._state_lock:
            if self.state == "recording" and self.settings["capture_mouse"]:
                self._queue_live_action(self.recorder.record_with_action("scroll", {
                    "x": int(x), "y": int(y), "delta": int(dy),
                }))

    # --------------------------------------------------------------- settings
    def _begin_keybind(self, kind: str) -> bool:
        with self._state_lock:
            if self.state not in {"idle", "keybinding"}:
                self._show_error("Stop recording or playback before rebinding a key.")
                return False
            self.state = "keybinding"
            self._binding_target = kind
        button = (
            self.settings_dialog.ui.btn_settings_key_capture
            if kind == "capture"
            else self.settings_dialog.ui.btn_settings_key_macro
        )
        button.setText("Press a key…")
        self.settings_dialog.dialog.activateWindow()
        return True

    def _apply_rebind(self, kind: str, key: str | None) -> None:
        with self._state_lock:
            if self.state == "keybinding":
                self.state = "idle"
            self._binding_target = None
        if key:
            self.settings_dialog.set_key(kind, key)
        else:
            self.settings_dialog.refresh()

    def _save_settings(self) -> None:
        try:
            self.settings["app_version"] = CURRENT_VERSION
            if hasattr(self, "ui"):
                try:
                    self.settings["current_macro"] = self.repository.validate_name(
                        self.ui.le_macro.text()
                    )
                except ValueError:
                    pass
            self.settings_store.save(self.settings)
        except Exception:
            LOGGER.exception("Unable to persist launch settings")

    def _target_selected(self, target: dict[str, Any]) -> None:
        self.settings["window_target"] = target
        self.settings["screen_mode"] = False
        self._update_target_ui()
        self._save_settings()

    def _update_target_ui(self) -> None:
        self.ui.btn_screen.setChecked(bool(self.settings["screen_mode"]))
        self.ui.btn_game.setChecked(not bool(self.settings["screen_mode"]))
        target = self.settings.get("window_target")
        self.ui.btn_game.setToolTip(
            f"Window target: {target['title']} (HWND {target['hwnd']})"
            if target else "Select target window"
        )

    def open_target_selector(self) -> None:
        self.settings["screen_mode"] = False
        self._update_target_ui()
        self._save_settings()
        self.target_dialog.show()

    def switch_target_screen(self) -> None:
        self.settings["screen_mode"] = True
        self._update_target_ui()
        self._save_settings()

    def _repeat_toggled(self, checked: bool) -> None:
        self.settings["infinite"] = bool(checked)
        self._save_settings()

    def _repeat_count_changed(self) -> None:
        text = self.ui.le_repeats.text().strip()
        try:
            count = max(1, min(1_000_000, int(text)))
        except ValueError:
            count = 1
        self.ui.le_repeats.setText(str(count))
        self.settings["loop_count"] = count
        self._save_settings()

    def _mouse_capture_toggled(self, checked: bool) -> None:
        self.settings["capture_mouse"] = not bool(checked)
        self._save_settings()

    def _keyboard_capture_toggled(self, checked: bool) -> None:
        self.settings["capture_keyboard"] = not bool(checked)
        self._save_settings()

    # ------------------------------------------------------------- updates
    def _check_for_updates(self) -> None:
        if self._update_thread and self._update_thread.is_alive():
            return
        self.settings_dialog.set_update_status("Checking GitHub Releases…", busy=True)
        self._update_thread = threading.Thread(
            target=self._update_check_worker,
            name="MuMacrosUpdateCheck",
            daemon=True,
        )
        self._update_thread.start()

    def _update_check_worker(self) -> None:
        try:
            client = GitHubUpdateClient.from_file(
                self.project_root / "update_config.json"
            )
            result = client.check_for_updates()
            self.signals.update_check_finished.emit((client, result))
        except Exception as exc:
            self.signals.update_check_failed.emit(str(exc))

    def _on_update_check_finished(self, payload: object) -> None:
        client, result = payload
        self._update_client = client
        self._update_release = result.latest_release
        release = result.latest_release
        if not result.update_available:
            self.settings_dialog.set_update_status(
                f"You are up to date (v{result.current_version})."
            )
            QMessageBox.information(
                self, "MuMacros updates", f"MuMacros v{result.current_version} is up to date."
            )
            return

        self.settings_dialog.set_update_status(
            f"Update available: v{release.version} (current: v{result.current_version})."
        )
        box = QMessageBox(self)
        box.setWindowTitle("MuMacros update available")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"MuMacros v{release.version} is available.")
        notes = release.body.strip()
        if len(notes) > 1600:
            notes = notes[:1600].rstrip() + "…"
        box.setInformativeText(
            (notes + "\n\n" if notes else "")
            + "The installer will be downloaded only after SHA-256 verification. "
            "The app will not install or execute it automatically."
        )
        open_button = box.addButton(
            "Open release page", QMessageBox.ButtonRole.ActionRole
        )
        download_button = None
        if result.installer_asset is not None:
            download_button = box.addButton(
                "Download verified installer", QMessageBox.ButtonRole.AcceptRole
            )
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        clicked = box.clickedButton()
        if clicked is open_button:
            QtGui.QDesktopServices.openUrl(QtCore.QUrl(release.release_url))
        elif download_button is not None and clicked is download_button:
            self._download_update_installer()

    def _on_update_check_failed(self, message: str) -> None:
        self.settings_dialog.set_update_status("Update check failed. See details in the message.")
        QMessageBox.warning(
            self, "MuMacros update check", message
        )

    def _download_update_installer(self) -> None:
        if self._update_client is None or self._update_release is None:
            return
        if self._update_download_thread and self._update_download_thread.is_alive():
            return
        self.settings_dialog.set_update_status("Downloading and verifying installer…", busy=True)
        self._update_download_thread = threading.Thread(
            target=self._update_download_worker,
            args=(self._update_client, self._update_release),
            name="MuMacrosUpdateDownload",
            daemon=True,
        )
        self._update_download_thread.start()

    def _update_download_worker(self, client: GitHubUpdateClient, release) -> None:
        try:
            base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
            destination = base / "MuMacros" / "updates"
            path = client.download_installer(release, destination)
            self.signals.update_download_finished.emit(str(path))
        except Exception as exc:
            self.signals.update_download_failed.emit(str(exc))

    def _on_update_download_finished(self, path: str) -> None:
        self.settings_dialog.set_update_status(
            f"Installer verified and saved: {path}"
        )
        QMessageBox.information(
            self,
            "Installer downloaded",
            f"SHA-256 verification succeeded.\n\n{path}\n\n"
            "Close MuMacros, then run the installer to update the application.",
        )
        QtGui.QDesktopServices.openUrl(
            QtCore.QUrl.fromLocalFile(str(Path(path).parent))
        )

    def _on_update_download_failed(self, message: str) -> None:
        self.settings_dialog.set_update_status("Installer download failed.")
        QMessageBox.warning(self, "MuMacros update download", message)

    # ------------------------------------------------------------------ misc
    def _show_error(self, message: str) -> None:
        LOGGER.error("%s", message)
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("MuMacros")
        box.setText(message)
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.setStyleSheet(
            "QMessageBox { background-color: #202020; color: #eeeeee; }"
            "QMessageBox QLabel { color: #eeeeee; }"
            "QMessageBox QPushButton { color: #eeeeee; background-color: #454545;"
            " border: 1px solid #777777; border-radius: 4px; padding: 5px 14px; }"
            "QMessageBox QPushButton:hover { background-color: #606060; }"
        )
        box.exec()

    def eventFilter(self, watched, event) -> bool:
        """Route Ctrl+Z/Ctrl+Y to action history while editing action fields."""
        if event.type() == QtCore.QEvent.Type.KeyPress:
            focus = QtWidgets.QApplication.focusWidget()
            in_action_properties = any(
                field is focus or field.isAncestorOf(focus)
                for field in getattr(self, "fields", {}).values()
                if focus is not None
            )
            if in_action_properties and event.modifiers() & QtCore.Qt.KeyboardModifier.ControlModifier:
                if event.key() == QtCore.Qt.Key.Key_Z:
                    self.undo_action_edit()
                    return True
                if event.key() == QtCore.Qt.Key.Key_Y:
                    self.redo_action_edit()
                    return True
        return super().eventFilter(watched, event)

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        self._closing = True
        if self._application is not None:
            self._application.removeEventFilter(self)
        self._live_update_timer.stop()
        self._listener_watchdog.stop()
        if self._stop_event is not None:
            self._stop_event.set()
        if self.recorder.active:
            self.recorder.stop()
        for listener in self._listener_map.values():
            try:
                listener.stop()
            except Exception:
                LOGGER.exception("Unable to stop input listener")
        for listener in self._listener_map.values():
            try:
                listener.join(timeout=0.5)
            except Exception:
                LOGGER.exception("Unable to join input listener")
        if self._playback_thread and self._playback_thread.is_alive():
            self._playback_thread.join(timeout=2.0)
        self._save_settings()
        event.accept()

