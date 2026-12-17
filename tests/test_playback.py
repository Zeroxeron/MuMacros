from __future__ import annotations

import threading
import pytest

from mumacros.actions.registry import ActionContext, ActionRegistry
from mumacros.playback.engine import PlaybackEngine


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class FakeStopEvent:
    def __init__(self, clock, cancel_after_waits=None):
        self.clock = clock
        self.cancel_after_waits = cancel_after_waits
        self.waits = 0
        self.cancelled = False

    def wait(self, delay):
        self.waits += 1
        self.clock.now += max(0.0, delay)
        if self.cancel_after_waits is not None and self.waits >= self.cancel_after_waits:
            self.cancelled = True
        return self.cancelled

    def is_set(self):
        return self.cancelled

    def set(self):
        self.cancelled = True


class FakeBackend:
    def __init__(self):
        self.executed = []
        self.released = False

    def execute(self, action):
        self.executed.append(action["type"])

    def release_all(self):
        self.released = True


def test_playback_sorts_timestamps_and_releases_inputs():
    clock = FakeClock()
    backend = FakeBackend()
    registry = ActionRegistry()
    registry.register("wait", lambda action, context: backend.execute(action))
    context = ActionContext(input_backend=backend)
    engine = PlaybackEngine(registry, context, clock=clock)
    actions = [
        {"type": "wait", "time": 0.2, "data": {}},
        {"type": "wait", "time": 0.1, "data": {}},
    ]
    event = FakeStopEvent(clock)
    result = engine.run(actions, event)
    assert result.completed_loops == 1
    assert result.executed_actions == 2
    assert backend.executed == ["wait", "wait"]
    assert clock.now == 0.2
    assert backend.released is True


def test_playback_obeys_repeat_count():
    clock = FakeClock()
    backend = FakeBackend()
    registry = ActionRegistry()
    registry.register("wait", lambda action, context: backend.execute(action))
    engine = PlaybackEngine(registry, ActionContext(input_backend=backend), clock=clock)
    result = engine.run(
        [{"type": "wait", "time": 0.01, "data": {}}],
        FakeStopEvent(clock),
        loop_count=3,
    )
    assert result.completed_loops == 3
    assert result.executed_actions == 3
    assert len(backend.executed) == 3


def test_playback_can_be_cancelled_between_actions():
    clock = FakeClock()
    backend = FakeBackend()
    registry = ActionRegistry()
    registry.register("wait", lambda action, context: backend.execute(action))
    engine = PlaybackEngine(registry, ActionContext(input_backend=backend), clock=clock)
    event = FakeStopEvent(clock, cancel_after_waits=2)
    actions = [
        {"type": "wait", "time": 0.0, "data": {}},
        {"type": "wait", "time": 1.0, "data": {}},
        {"type": "wait", "time": 2.0, "data": {}},
    ]
    result = engine.run(actions, event, infinite=True)
    assert result.cancelled is True
    assert result.executed_actions == 1
    assert backend.released is True


def test_empty_macro_does_not_spin_in_infinite_mode():
    engine = PlaybackEngine(ActionRegistry(), ActionContext())
    result = engine.run([], threading.Event(), infinite=True)
    assert result.completed_loops == 0
    assert result.executed_actions == 0


def test_registry_is_extensible_without_modifying_playback_engine():
    result = []
    registry = ActionRegistry()
    registry.register("future_action", lambda action, context: result.append(action["data"]["value"]))
    engine = PlaybackEngine(registry, ActionContext())
    engine.run([{"type": "future_action", "time": 0, "data": {"value": 42}}], threading.Event())
    assert result == [42]


def test_wait_action_extends_the_timeline_for_following_actions():
    clock = FakeClock()
    backend = FakeBackend()
    observed_times = []

    class TimedBackend(FakeBackend):
        def execute(self, action):
            super().execute(action)
            observed_times.append(clock.now)

    timed_backend = TimedBackend()
    registry = ActionRegistry()
    registry.register("wait", lambda action, context: None)
    registry.register("future_action", lambda action, context: timed_backend.execute(action))
    engine = PlaybackEngine(registry, ActionContext(input_backend=timed_backend), clock=clock)
    event = FakeStopEvent(clock)
    engine.run([
        {"type": "wait", "time": 0.0, "data": {"duration": 0.5}},
        {"type": "future_action", "time": 0.1, "data": {}},
    ], event)
    assert observed_times == [0.6]


def test_nested_playback_can_defer_shared_backend_cleanup_to_parent():
    clock = FakeClock()
    backend = FakeBackend()
    registry = ActionRegistry()
    registry.register("wait", lambda action, context: backend.execute(action))
    engine = PlaybackEngine(registry, ActionContext(input_backend=backend), clock=clock)

    result = engine.run(
        [{"type": "wait", "time": 0.0, "data": {}}],
        FakeStopEvent(clock),
        release_on_exit=False,
    )

    assert result.completed_loops == 1
    assert backend.released is False


def test_builtin_action_registry_includes_current_and_planned_action_types():
    registry = ActionRegistry.with_builtins()
    for action_type in (
        "key_down", "key_up", "mouse_move", "mouse_down", "mouse_up",
        "scroll", "wait", "open_directory", "launch_file", "play_sound",
        "win_notification", "find_template", "run_macro",
    ):
        assert registry.supports(action_type)


def test_template_search_is_registered_as_a_builtin_action():
    registry = ActionRegistry.with_builtins()
    assert registry.supports("find_template")


def test_cancel_during_wait_releases_held_inputs():
    clock = FakeClock()
    backend = FakeBackend()
    registry = ActionRegistry()
    registry.register("wait", lambda action, context: backend.execute(action))
    engine = PlaybackEngine(registry, ActionContext(input_backend=backend), clock=clock)
    event = FakeStopEvent(clock, cancel_after_waits=2)

    result = engine.run(
        [{"type": "wait", "time": 0.0, "data": {"duration": 5.0}}],
        event,
    )

    assert result.cancelled is True
    assert result.executed_actions == 1
    assert backend.released is True


def test_action_failure_still_releases_held_inputs():
    from mumacros.actions.registry import ActionHandlerError

    backend = FakeBackend()
    registry = ActionRegistry()
    registry.register("broken", lambda action, context: (_ for _ in ()).throw(RuntimeError("failure")))
    engine = PlaybackEngine(registry, ActionContext(input_backend=backend))

    with pytest.raises(ActionHandlerError, match="failure"):
        engine.run(
            [{"type": "broken", "time": 0.0, "data": {}}],
            threading.Event(),
        )
    assert backend.released is True
