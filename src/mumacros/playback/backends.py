"""Desktop input injection backend."""

from __future__ import annotations

import os
from typing import Any


def _pynput_key(value: str):
    from pynput.keyboard import Key, KeyCode

    text = str(value)
    if text.startswith("VK_"):
        try:
            return KeyCode.from_vk(int(text[3:], 16))
        except ValueError as exc:
            raise ValueError(f"Invalid virtual-key identifier: {value!r}") from exc
    if len(text) == 1:
        return Key.space if text == " " else text
    if text.startswith("Key."):
        name = text[4:]
        key = getattr(Key, name, None)
        if key is not None:
            return key
    aliases = {"spacebar": "space", "esc": "esc"}
    name = aliases.get(text.lower(), text.lower())
    key = getattr(Key, name, None)
    if key is not None:
        return key
    raise ValueError(f"Unsupported keyboard key: {value!r}")


def _pynput_button(value: str):
    from pynput.mouse import Button

    button = getattr(Button, value.lower(), None)
    if button is None:
        raise ValueError(f"Unsupported mouse button: {value!r}")
    return button


class PynputBackend:
    """Send actual desktop input through pynput controllers."""

    def __init__(self):
        from pynput.keyboard import Controller as KeyboardController
        from pynput.mouse import Controller as MouseController

        self.keyboard = KeyboardController()
        self.mouse = MouseController()
        self._pressed_keys: set[Any] = set()
        self._pressed_buttons: set[Any] = set()
        self._pressed_unicode: dict[str, tuple[int, ...]] = {}

    @staticmethod
    def _send_unicode(value: str, key_up: bool = False) -> bool:
        """Inject a Unicode key through SendInput when VK mapping is absent.

        This supports older macros containing layout-dependent characters
        (for example a Cyrillic character recorded by earlier versions). New
        recordings store VK identifiers instead and therefore do not depend
        on the active keyboard layout.
        """
        if os.name != "nt" or not value:
            return False

        import ctypes
        from ctypes import wintypes

        ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else wintypes.ULONG

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [
                ("wVk", wintypes.WORD),
                ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ULONG_PTR),
            ]

        class INPUTUNION(ctypes.Union):
            _fields_ = [("ki", KEYBDINPUT)]

        class INPUT(ctypes.Structure):
            _anonymous_ = ("union",)
            _fields_ = [("type", wintypes.DWORD), ("union", INPUTUNION)]

        encoded = value.encode("utf-16-le")
        units = tuple(
            int.from_bytes(encoded[i:i + 2], "little")
            for i in range(0, len(encoded), 2)
        )
        flags = 0x0004 | (0x0002 if key_up else 0)  # KEYEVENTF_UNICODE | KEYUP
        ordered_units = tuple(reversed(units)) if key_up else units
        inputs = (INPUT * len(ordered_units))()
        for index, code_unit in enumerate(ordered_units):
            inputs[index].type = 1  # INPUT_KEYBOARD
            inputs[index].ki = KEYBDINPUT(0, code_unit, flags, 0, 0)
        send_input = ctypes.windll.user32.SendInput
        # Keep the second argument as void* so this shared Win32 function
        # remains compatible with both keyboard INPUT and mouse INPUT layouts.
        send_input.argtypes = (wintypes.UINT, ctypes.c_void_p, ctypes.c_int)
        send_input.restype = wintypes.UINT
        sent = send_input(
            len(inputs), inputs, ctypes.sizeof(INPUT)
        )
        if sent != len(inputs):
            raise OSError("Windows SendInput could not inject the Unicode key")
        return True

    def execute(self, action: dict[str, Any]) -> None:
        kind = action["type"]
        data = action["data"]
        if kind in {"key_down", "key_up"}:
            key_name = str(data["key"])
            if len(key_name) == 1 and not key_name.isascii() and os.name == "nt":
                if kind == "key_down":
                    if self._send_unicode(key_name, key_up=False):
                        encoded = key_name.encode("utf-16-le")
                        self._pressed_unicode[key_name] = tuple(
                            int.from_bytes(encoded[i:i + 2], "little")
                            for i in range(0, len(encoded), 2)
                        )
                else:
                    if key_name in self._pressed_unicode:
                        self._send_unicode(key_name, key_up=True)
                        self._pressed_unicode.pop(key_name, None)
                return
            key = _pynput_key(key_name)
            if kind == "key_down":
                self.keyboard.press(key)
                self._pressed_keys.add(key)
            else:
                self.keyboard.release(key)
                self._pressed_keys.discard(key)
            return
        if kind == "mouse_move":
            self.mouse.position = (int(data["x"]), int(data["y"]))
            return
        if kind in {"mouse_down", "mouse_up"}:
            self.mouse.position = (int(data["x"]), int(data["y"]))
            button = _pynput_button(data["button"])
            if kind == "mouse_down":
                self.mouse.press(button)
                self._pressed_buttons.add(button)
            else:
                self.mouse.release(button)
                self._pressed_buttons.discard(button)
            return
        if kind == "scroll":
            self.mouse.position = (int(data["x"]), int(data["y"]))
            self.mouse.scroll(0, int(data["delta"]))
            return

    def release_all(self) -> None:
        errors = []
        for value in tuple(self._pressed_unicode):
            try:
                self._send_unicode(value, key_up=True)
            except Exception as exc:
                errors.append(exc)
            finally:
                self._pressed_unicode.pop(value, None)
        for key in tuple(self._pressed_keys):
            try:
                self.keyboard.release(key)
            except Exception as exc:
                errors.append(exc)
            finally:
                self._pressed_keys.discard(key)
        for button in tuple(self._pressed_buttons):
            try:
                self.mouse.release(button)
            except Exception as exc:
                errors.append(exc)
            finally:
                self._pressed_buttons.discard(button)
        if errors:
            raise RuntimeError(f"Unable to release {len(errors)} held input(s)") from errors[0]



_PYDIRECTINPUT_SPECIAL_KEYS = {
    "alt_l": "altleft", "alt_r": "altright", "alt_gr": "altright",
    "ctrl_l": "ctrlleft", "ctrl_r": "ctrlright", "ctrl": "ctrl",
    "shift_l": "shiftleft", "shift_r": "shiftright", "shift": "shift",
    "cmd": "win", "cmd_l": "winleft", "cmd_r": "winright",
    "esc": "esc", "escape": "esc", "enter": "enter",
    "return": "enter", "space": "space", "page_up": "pageup",
    "page_down": "pagedown", "print_screen": "printscreen",
    "caps_lock": "capslock", "num_lock": "numlock",
    "scroll_lock": "scrolllock", "backspace": "backspace",
    "delete": "delete", "insert": "insert", "home": "home",
    "end": "end", "left": "left", "right": "right",
    "up": "up", "down": "down", "tab": "tab",
}

_PYDIRECTINPUT_VK_KEYS = {
    0x08: "backspace", 0x09: "tab", 0x0D: "enter", 0x10: "shift",
    0x11: "ctrl", 0x12: "alt", 0x13: "pause", 0x14: "capslock",
    0x1B: "esc", 0x20: "space", 0x21: "pageup", 0x22: "pagedown",
    0x23: "end", 0x24: "home", 0x25: "left", 0x26: "up",
    0x27: "right", 0x28: "down", 0x2C: "printscreen", 0x2D: "insert",
    0x2E: "delete", 0x5B: "win", 0x5C: "win", 0x5D: "apps",
    0x6A: "multiply", 0x6B: "add", 0x6D: "subtract",
    0x6E: "decimal", 0x6F: "divide", 0x90: "numlock",
    0x91: "scrolllock", 0xA0: "shiftleft", 0xA1: "shiftright",
    0xA2: "ctrlleft", 0xA3: "ctrlright", 0xA4: "altleft", 0xA5: "altright",
    0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-",
    0xBE: ".", 0xBF: "/", 0xC0: "`", 0xDB: "[",
    0xDC: "\\", 0xDD: "]", 0xDE: "'", 0xE2: "\\",
}


def _pydirectinput_key(value: str) -> str:
    """Convert canonical MuMacros identifiers to PyDirectInput key names."""
    text = str(value).strip()
    if text.startswith("VK_"):
        try:
            virtual_key = int(text[3:], 16)
        except ValueError as exc:
            raise ValueError(f"Invalid virtual-key identifier: {value!r}") from exc
        if 0x30 <= virtual_key <= 0x39:
            return chr(virtual_key)
        if 0x41 <= virtual_key <= 0x5A:
            return chr(virtual_key).lower()
        if 0x70 <= virtual_key <= 0x7B:
            return f"f{virtual_key - 0x6F}"
        if 0x7C <= virtual_key <= 0x87:
            raise ValueError(
                f"PyDirectInput 1.0.4 does not provide scan codes for {value!r}"
            )
        if 0x60 <= virtual_key <= 0x69:
            return f"numpad{virtual_key - 0x60}"
        key = _PYDIRECTINPUT_VK_KEYS.get(virtual_key)
        if key is not None:
            return key
        raise ValueError(f"Unsupported virtual key for PyDirectInput: {value!r}")

    if text.startswith("Key."):
        name = text[4:].lower()
        if name.startswith("f") and name[1:].isdigit():
            return name
        return _PYDIRECTINPUT_SPECIAL_KEYS.get(name, name)
    if len(text) == 1:
        return text.lower() if text.isalpha() else text

    name = text.lower()
    return _PYDIRECTINPUT_SPECIAL_KEYS.get(name, name)


class PyDirectInputBackend:
    """Desktop input adapter using PyDirectInput's DirectInput-compatible API.

    The dependency is imported only when this sender is selected. PyDirectInput
    has a per-call global pause by default; setting it to zero while this backend
    is alive avoids adding artificial delays to timestamped macro playback.
    """

    def __init__(self):
        if os.name != "nt":
            raise RuntimeError("PyDirectInput is only supported on Windows")
        try:
            import pydirectinput
        except ImportError as exc:
            raise RuntimeError(
                "PyDirectInput is not installed. Install requirements.txt."
            ) from exc

        self.api = pydirectinput
        self._pressed_keys: set[str] = set()
        self._pressed_buttons: set[str] = set()
        self._pressed_unicode: set[str] = set()
        self._previous_pause = getattr(self.api, "PAUSE", None)
        if self._previous_pause is not None:
            self.api.PAUSE = 0
        self._pause_restored = False

    def execute(self, action: dict[str, Any]) -> None:
        kind = action["type"]
        data = action["data"]
        if kind in {"key_down", "key_up"}:
            key_name = str(data["key"])
            if len(key_name) == 1 and not key_name.isascii():
                if kind == "key_down":
                    if PynputBackend._send_unicode(key_name, key_up=False):
                        self._pressed_unicode.add(key_name)
                elif key_name in self._pressed_unicode:
                    PynputBackend._send_unicode(key_name, key_up=True)
                    self._pressed_unicode.discard(key_name)
                return
            key = _pydirectinput_key(key_name)
            mapping = getattr(self.api, "KEYBOARD_MAPPING", None)
            if mapping is not None and key not in mapping:
                raise ValueError(
                    f"PyDirectInput does not support the key identifier {key_name!r}"
                )
            if kind == "key_down":
                sent = self.api.keyDown(key)
                if sent is False:
                    raise OSError(f"PyDirectInput could not press key {key_name!r}")
                self._pressed_keys.add(key)
            else:
                sent = self.api.keyUp(key)
                if sent is False:
                    raise OSError(f"PyDirectInput could not release key {key_name!r}")
                self._pressed_keys.discard(key)
            return

        if kind == "mouse_move":
            self.api.moveTo(int(data["x"]), int(data["y"]), duration=0)
            return

        if kind in {"mouse_down", "mouse_up"}:
            x, y = int(data["x"]), int(data["y"])
            button = str(data["button"]).lower()
            self.api.moveTo(x, y, duration=0)
            if button in {"x1", "x2"}:
                self._send_extended_mouse(button, down=(kind == "mouse_down"))
            elif kind == "mouse_down":
                self.api.mouseDown(button=button)
            else:
                self.api.mouseUp(button=button)
            if kind == "mouse_down":
                self._pressed_buttons.add(button)
            else:
                self._pressed_buttons.discard(button)
            return

        if kind == "scroll":
            # PyDirectInput 1.0.4 intentionally does not implement wheel APIs.
            # Move to the recorded pointer position, then emit the native
            # Windows wheel event (one notch = 120 wheel units).
            self.api.moveTo(int(data["x"]), int(data["y"]), duration=0)
            self._send_wheel(int(data["delta"]))
            return

    @staticmethod
    def _send_native_mouse(flags: int, mouse_data: int) -> None:
        """Send a mouse event using the same SendInput API as PyDirectInput."""
        import ctypes
        from ctypes import wintypes

        ULONG_PTR = ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8 else wintypes.ULONG

        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", wintypes.LONG),
                ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD),
                ("dwExtraInfo", ULONG_PTR),
            ]

        class INPUTUNION(ctypes.Union):
            _fields_ = [("mi", MOUSEINPUT)]

        class INPUT(ctypes.Structure):
            _anonymous_ = ("union",)
            _fields_ = [
                ("type", wintypes.DWORD),
                ("union", INPUTUNION),
            ]

        user32 = ctypes.windll.user32
        # The function pointer is shared by the keyboard and mouse senders.
        # Use void* rather than a structure-specific pointer signature so
        # either INPUT union layout can be submitted safely.
        user32.SendInput.argtypes = (
            wintypes.UINT,
            ctypes.c_void_p,
            ctypes.c_int,
        )
        user32.SendInput.restype = wintypes.UINT
        event = INPUT(
            type=0,  # INPUT_MOUSE
            mi=MOUSEINPUT(0, 0, int(mouse_data) & 0xFFFFFFFF, int(flags), 0, 0),
        )
        sent = user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT))
        if sent != 1:
            raise OSError("Windows SendInput could not inject the mouse event")

    @staticmethod
    def _send_wheel(delta: int) -> None:
        """Send wheel notches through SendInput (one notch = 120 units)."""
        PyDirectInputBackend._send_native_mouse(
            0x0800, (int(delta) * 120) & 0xFFFFFFFF  # MOUSEEVENTF_WHEEL
        )

    @staticmethod
    def _send_extended_mouse(button: str, *, down: bool) -> None:
        """Send X1/X2 buttons through SendInput where PyDirectInput lacks mapping."""
        flag = 0x0080 if down else 0x0100  # MOUSEEVENTF_XDOWN / MOUSEEVENTF_XUP
        data = 1 if button == "x1" else 2  # XBUTTON1 / XBUTTON2
        PyDirectInputBackend._send_native_mouse(flag, data)

    def release_all(self) -> None:
        errors: list[Exception] = []
        for value in tuple(self._pressed_unicode):
            try:
                PynputBackend._send_unicode(value, key_up=True)
            except Exception as exc:
                errors.append(exc)
            finally:
                self._pressed_unicode.discard(value)
        for key in tuple(self._pressed_keys):
            try:
                self.api.keyUp(key)
            except Exception as exc:
                errors.append(exc)
            finally:
                self._pressed_keys.discard(key)
        for button in tuple(self._pressed_buttons):
            try:
                if button in {"x1", "x2"}:
                    self._send_extended_mouse(button, down=False)
                else:
                    self.api.mouseUp(button=button)
            except Exception as exc:
                errors.append(exc)
            finally:
                self._pressed_buttons.discard(button)
        if not self._pause_restored and self._previous_pause is not None:
            try:
                self.api.PAUSE = self._previous_pause
            finally:
                self._pause_restored = True
        if errors:
            raise RuntimeError(
                f"Unable to release {len(errors)} held PyDirectInput input(s)"
            ) from errors[0]

    close = release_all


class DeferredInputBackend:
    """Create the selected input backend only when an input action is reached.

    Macros containing only scripts, window actions, screenshots, notifications,
    or other non-input actions do not need a configured target window or an
    installed input-injection package merely to start playback.
    """

    def __init__(self, factory):
        self._factory = factory
        self._backend = None

    def _get_backend(self):
        if self._backend is None:
            self._backend = self._factory()
        return self._backend

    def execute(self, action: dict[str, Any]) -> None:
        self._get_backend().execute(action)

    def release_all(self) -> None:
        if self._backend is not None:
            self._backend.release_all()

    close = release_all
