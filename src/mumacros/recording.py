"""Thread-safe, timestamped input recorder with configurable move sampling."""

from __future__ import annotations

import threading
import time
from typing import Any, Callable

from .models import validate_action

_SAMPLING = {
    "lossless": (0.0, 0),
    "balanced": (0.008, 2),
    "reduced": (0.025, 5),
    "clicks_only": (float("inf"), 0),
}


class RecordingSession:
    def __init__(self, clock: Callable[[], float] = time.perf_counter):
        self._clock = clock
        self._lock = threading.RLock()
        self._started_at = 0.0
        self._last_move_at = 0.0
        self._last_move = None
        self._sampling_mode = "lossless"
        self._actions: list[dict[str, Any]] = []
        self._pressed_keys: set[str] = set()
        self._pressed_mouse: dict[str, tuple[int, int]] = {}
        self._active = False

    @property
    def active(self) -> bool:
        with self._lock:
            return self._active

    def start(self, sampling_mode: str = "lossless") -> None:
        if not isinstance(sampling_mode, str) or sampling_mode not in _SAMPLING:
            raise ValueError(f"Unsupported input sampling mode: {sampling_mode}")
        with self._lock:
            self._actions.clear()
            self._pressed_keys.clear()
            self._pressed_mouse.clear()
            self._sampling_mode = sampling_mode
            self._started_at = self._clock()
            self._last_move_at = self._started_at
            self._last_move = None
            self._active = True

    def stop(self) -> list[dict[str, Any]]:
        with self._lock:
            if self._active:
                elapsed = max(0.0, self._clock() - self._started_at)
                for key in sorted(self._pressed_keys):
                    self._actions.append(validate_action({
                        "type": "key_up", "time": elapsed, "data": {"key": key}
                    }))
                for button, position in sorted(self._pressed_mouse.items()):
                    self._actions.append(validate_action({
                        "type": "mouse_up",
                        "time": elapsed,
                        "data": {"x": position[0], "y": position[1], "button": button},
                    }))
            self._active = False
            result = [dict(action, data=dict(action["data"])) for action in self._actions]
            self._pressed_keys.clear()
            self._pressed_mouse.clear()
            return result

    def record(self, action_type: str, data: dict[str, Any]) -> bool:
        return self.record_with_action(action_type, data) is not None

    def record_with_action(
        self, action_type: str, data: dict[str, Any]
    ) -> dict[str, Any] | None:
        """Record an event and return that exact normalized event.

        Returning the inserted action under the same lock avoids a race where
        concurrent keyboard and mouse callbacks could otherwise read each
        other's most-recent event while preparing the live UI update.
        """
        with self._lock:
            if not self._active:
                return None
            now = self._clock()
            elapsed = max(0.0, now - self._started_at)
            if self._sampling_mode == "clicks_only" and action_type in {"mouse_move", "scroll"}:
                return None
            if action_type == "mouse_move" and not self._accept_mouse_move(now, data):
                return None
            action = validate_action({"type": action_type, "time": elapsed, "data": data})
            self._actions.append(action)
            if action_type == "key_down":
                self._pressed_keys.add(data["key"])
            elif action_type == "key_up":
                self._pressed_keys.discard(data["key"])
            elif action_type == "mouse_down":
                self._pressed_mouse[data["button"]] = (data["x"], data["y"])
            elif action_type == "mouse_up":
                self._pressed_mouse.pop(data["button"], None)
            return dict(action, data=dict(action["data"]))

    def record_key_down(self, key: str) -> bool:
        return self.record_key_down_with_action(key) is not None

    def record_key_down_with_action(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            if not self._active:
                return None
            now = self._clock()
            action = validate_action({
                "type": "key_down",
                "time": max(0.0, now - self._started_at),
                "data": {"key": key},
            })
            self._actions.append(action)
            self._pressed_keys.add(key)
            return dict(action, data=dict(action["data"]))

    def record_key_up(self, key: str) -> bool:
        return self.record_key_up_with_action(key) is not None

    def record_key_up_with_action(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            if not self._active:
                return None
            now = self._clock()
            action = validate_action({
                "type": "key_up",
                "time": max(0.0, now - self._started_at),
                "data": {"key": key},
            })
            self._actions.append(action)
            self._pressed_keys.discard(key)
            return dict(action, data=dict(action["data"]))

    def duration(self) -> float:
        with self._lock:
            if self._active:
                return max(0.0, self._clock() - self._started_at)
            return self._actions[-1]["time"] if self._actions else 0.0

    def snapshot(self) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(action, data=dict(action["data"])) for action in self._actions]

    def _accept_mouse_move(self, now: float, data: dict[str, Any]) -> bool:
        minimum_interval, minimum_distance = _SAMPLING[self._sampling_mode]
        if self._sampling_mode == "clicks_only":
            return False
        if self._sampling_mode == "lossless":
            self._last_move_at = now
            self._last_move = (data["x"], data["y"])
            return True
        position = (int(data["x"]), int(data["y"]))
        if self._last_move is None:
            accepted = True
        else:
            dx = position[0] - self._last_move[0]
            dy = position[1] - self._last_move[1]
            distance_sq = dx * dx + dy * dy
            accepted = (
                now - self._last_move_at >= minimum_interval
                and distance_sq >= minimum_distance * minimum_distance
            )
        if accepted:
            self._last_move_at = now
            self._last_move = position
        return accepted
