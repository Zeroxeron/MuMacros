from __future__ import annotations

import sys
import types

from mumacros.playback.backends import PynputBackend


class FakeController:
    def __init__(self):
        self.events = []
        self._position = (0, 0)

    @property
    def position(self):
        return self._position

    @position.setter
    def position(self, value):
        self._position = tuple(value)
        self.events.append(("move", self._position))

    def press(self, value):
        self.events.append(("press", value))

    def release(self, value):
        self.events.append(("release", value))

    def scroll(self, dx, dy):
        self.events.append(("scroll", dx, dy))


def install_fake_pynput(monkeypatch):
    keyboard = types.ModuleType("pynput.keyboard")
    mouse = types.ModuleType("pynput.mouse")
    keyboard_controller = FakeController()
    mouse_controller = FakeController()

    class FakeKey:
        space = "SPACE"
        shift = "SHIFT"

    class FakeKeyCode:
        @staticmethod
        def from_vk(value):
            return ("VK", value)

    class FakeButton:
        left = "LEFT"
        right = "RIGHT"
        middle = "MIDDLE"
        x1 = "X1"
        x2 = "X2"

    keyboard.Key = FakeKey
    keyboard.KeyCode = FakeKeyCode
    keyboard.Controller = lambda: keyboard_controller
    mouse.Button = FakeButton
    mouse.Controller = lambda: mouse_controller
    package = types.ModuleType("pynput")
    package.keyboard = keyboard
    package.mouse = mouse
    monkeypatch.setitem(sys.modules, "pynput", package)
    monkeypatch.setitem(sys.modules, "pynput.keyboard", keyboard)
    monkeypatch.setitem(sys.modules, "pynput.mouse", mouse)
    return keyboard_controller, mouse_controller


def test_pynput_backend_sends_vk_keyboard_and_releases_held_key(monkeypatch):
    keyboard, _mouse = install_fake_pynput(monkeypatch)
    backend = PynputBackend()

    backend.execute({
        "type": "key_down", "time": 0.0,
        "data": {"key": "VK_53"},
    })
    backend.execute({
        "type": "key_up", "time": 0.1,
        "data": {"key": "VK_53"},
    })

    assert keyboard.events == [
        ("press", ("VK", 0x53)),
        ("release", ("VK", 0x53)),
    ]


def test_pynput_backend_sends_mouse_move_press_release_and_scroll(monkeypatch):
    _keyboard, mouse = install_fake_pynput(monkeypatch)
    backend = PynputBackend()

    backend.execute({
        "type": "mouse_down", "time": 0.0,
        "data": {"x": 120, "y": 240, "button": "left"},
    })
    backend.execute({
        "type": "mouse_move", "time": 0.1,
        "data": {"x": 130, "y": 250},
    })
    backend.execute({
        "type": "scroll", "time": 0.2,
        "data": {"x": 130, "y": 250, "delta": -2},
    })
    backend.execute({
        "type": "mouse_up", "time": 0.3,
        "data": {"x": 130, "y": 250, "button": "left"},
    })

    assert mouse.events == [
        ("move", (120, 240)),
        ("press", "LEFT"),
        ("move", (130, 250)),
        ("move", (130, 250)),
        ("scroll", 0, -2),
        ("move", (130, 250)),
        ("release", "LEFT"),
    ]


def test_release_all_releases_all_currently_held_inputs(monkeypatch):
    keyboard, mouse = install_fake_pynput(monkeypatch)
    backend = PynputBackend()
    backend.execute({
        "type": "key_down", "time": 0.0, "data": {"key": "a"}
    })
    backend.execute({
        "type": "mouse_down", "time": 0.0,
        "data": {"x": 4, "y": 5, "button": "right"},
    })

    backend.release_all()

    assert keyboard.events[-1] == ("release", "a")
    assert mouse.events[-1] == ("release", "RIGHT")
