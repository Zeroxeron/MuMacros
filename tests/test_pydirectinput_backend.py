from __future__ import annotations

import sys
import types

import pytest

import mumacros.playback.backends as backends
from mumacros.playback.backends import PyDirectInputBackend, _pydirectinput_key


class FakePyDirectInput(types.ModuleType):
    def __init__(self):
        super().__init__("pydirectinput")
        self.PAUSE = 0.1
        self.events = []

    def keyDown(self, key):
        self.events.append(("keyDown", key))

    def keyUp(self, key):
        self.events.append(("keyUp", key))

    def moveTo(self, x, y, duration=0):
        self.events.append(("moveTo", x, y, duration))

    def mouseDown(self, button="left"):
        self.events.append(("mouseDown", button))

    def mouseUp(self, button="left"):
        self.events.append(("mouseUp", button))

def test_virtual_key_conversion_for_letters_functions_and_modifiers():
    assert _pydirectinput_key("VK_41") == "a"
    assert _pydirectinput_key("VK_30") == "0"
    assert _pydirectinput_key("VK_70") == "f1"
    assert _pydirectinput_key("Key.ctrl_l") == "ctrlleft"
    assert _pydirectinput_key("Key.page_up") == "pageup"
    assert _pydirectinput_key("VK_60") == "numpad0"
    assert _pydirectinput_key("Key.space") == "space"


def test_unknown_and_unsupported_virtual_keys_are_rejected():
    with pytest.raises(ValueError):
        _pydirectinput_key("VK_FFFF")
    with pytest.raises(ValueError, match="does not provide scan codes"):
        _pydirectinput_key("VK_7C")


def test_pydirectinput_backend_sends_and_releases_input(monkeypatch):
    fake = FakePyDirectInput()
    monkeypatch.setitem(sys.modules, "pydirectinput", fake)
    monkeypatch.setattr(backends.os, "name", "nt")

    wheel_events = []
    monkeypatch.setattr(
        PyDirectInputBackend,
        "_send_wheel",
        staticmethod(lambda delta: wheel_events.append(delta)),
    )
    backend = PyDirectInputBackend()
    assert fake.PAUSE == 0

    backend.execute({"type": "key_down", "time": 0, "data": {"key": "VK_41"}})
    backend.execute({"type": "key_up", "time": 0.1, "data": {"key": "VK_41"}})
    backend.execute({"type": "mouse_down", "time": 0.2, "data": {"x": 10, "y": 20, "button": "left"}})
    backend.execute({"type": "mouse_up", "time": 0.3, "data": {"x": 11, "y": 21, "button": "left"}})
    backend.execute({"type": "scroll", "time": 0.4, "data": {"x": 12, "y": 22, "delta": -2}})
    backend.execute({"type": "key_down", "time": 0.5, "data": {"key": "Key.shift"}})
    backend.execute({"type": "mouse_down", "time": 0.6, "data": {"x": 5, "y": 6, "button": "right"}})
    backend.release_all()

    assert ("keyDown", "a") in fake.events
    assert ("keyUp", "a") in fake.events
    assert ("mouseDown", "left") in fake.events
    assert ("mouseUp", "left") in fake.events
    assert -2 in wheel_events
    assert ("moveTo", 12, 22, 0) in fake.events
    assert ("keyUp", "shift") in fake.events
    assert ("mouseUp", "right") in fake.events
    assert fake.PAUSE == 0.1


def test_pydirectinput_backend_rejects_non_windows(monkeypatch):
    monkeypatch.setattr(backends.os, "name", "posix")
    with pytest.raises(RuntimeError, match="Windows"):
        PyDirectInputBackend()


def test_deferred_backend_does_not_create_sender_until_input_is_used():
    from mumacros.playback.backends import DeferredInputBackend

    created = []

    class FakeBackend:
        def __init__(self):
            self.events = []
            self.released = False

        def execute(self, action):
            self.events.append(action)

        def release_all(self):
            self.released = True

    proxy = DeferredInputBackend(lambda: created.append(FakeBackend()) or created[-1])
    proxy.release_all()
    assert created == []

    action = {"type": "key_down", "time": 0, "data": {"key": "a"}}
    proxy.execute(action)
    assert created[0].events == [action]
    proxy.release_all()
    assert created[0].released is True


def test_native_wheel_sender_uses_sendinput_with_signed_delta(monkeypatch):
    import ctypes
    from types import SimpleNamespace

    calls = []

    class FakeFunction:
        argtypes = None
        restype = None

        def __call__(self, count, pointer, size):
            event = pointer._obj
            calls.append((count, size, event.type, event.mi.mouseData, event.mi.dwFlags))
            return 1

    fake_user32 = SimpleNamespace(SendInput=FakeFunction())
    monkeypatch.setattr(
        ctypes, "windll", SimpleNamespace(user32=fake_user32), raising=False
    )

    PyDirectInputBackend._send_wheel(-2)

    assert len(calls) == 1
    count, size, input_type, wheel_data, flags = calls[0]
    assert count == 1
    assert size > 0
    assert input_type == 0  # INPUT_MOUSE
    assert wheel_data == (-(2 * 120)) & 0xFFFFFFFF
    assert flags == 0x0800  # MOUSEEVENTF_WHEEL


def test_extended_mouse_buttons_use_native_sendinput(monkeypatch):
    calls = []
    monkeypatch.setattr(
        PyDirectInputBackend,
        "_send_native_mouse",
        staticmethod(lambda flags, data: calls.append((flags, data))),
    )

    PyDirectInputBackend._send_extended_mouse("x1", down=True)
    PyDirectInputBackend._send_extended_mouse("x2", down=False)

    assert calls == [(0x0080, 1), (0x0100, 2)]
