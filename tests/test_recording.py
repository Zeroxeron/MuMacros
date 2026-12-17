from __future__ import annotations

from mumacros.recording import RecordingSession


class FakeClock:
    def __init__(self):
        self.now = 10.0

    def __call__(self):
        return self.now

    def advance(self, amount):
        self.now += amount


def test_lossless_mode_records_every_mouse_move_and_input_event():
    clock = FakeClock()
    recorder = RecordingSession(clock)
    recorder.start("lossless")
    recorder.record("mouse_move", {"x": 1, "y": 2})
    clock.advance(0.001)
    recorder.record("mouse_move", {"x": 2, "y": 3})
    clock.advance(0.001)
    recorder.record_key_down("a")
    # Repeated key-down callbacks are retained in lossless mode.
    recorder.record_key_down("a")
    clock.advance(0.002)
    recorder.record_key_up("a")
    actions = recorder.stop()
    assert [action["type"] for action in actions] == [
        "mouse_move", "mouse_move", "key_down", "key_down", "key_up"
    ]
    assert abs(actions[1]["time"] - 0.001) < 1e-12


def test_lossless_mode_preserves_key_release_without_recorded_press():
    clock = FakeClock()
    recorder = RecordingSession(clock)
    recorder.start("lossless")
    assert recorder.record_key_up("a") is True
    assert recorder.snapshot()[0]["type"] == "key_up"


def test_balanced_and_reduced_sampling_coalesce_mouse_moves_only():
    for mode in ("balanced", "reduced"):
        clock = FakeClock()
        recorder = RecordingSession(clock)
        recorder.start(mode)
        recorder.record("mouse_move", {"x": 0, "y": 0})
        clock.advance(0.001)
        recorder.record("mouse_move", {"x": 10, "y": 10})
        # Key transitions are never coalesced by the sampling mode.
        recorder.record_key_down("a")
        recorder.record_key_up("a")
        actions = recorder.stop()
        assert len(actions) == 3
        assert [item["type"] for item in actions] == ["mouse_move", "key_down", "key_up"]


def test_start_resets_previous_recording():
    clock = FakeClock()
    recorder = RecordingSession(clock)
    recorder.start()
    recorder.record("mouse_move", {"x": 1, "y": 1})
    recorder.stop()
    recorder.start()
    assert recorder.snapshot() == []
    assert recorder.duration() == 0.0


def test_stop_closes_held_keys_and_mouse_buttons():
    clock = FakeClock()
    recorder = RecordingSession(clock)
    recorder.start("lossless")
    recorder.record_key_down("a")
    recorder.record("mouse_down", {"x": 4, "y": 5, "button": "left"})
    clock.advance(0.25)
    actions = recorder.stop()
    assert [action["type"] for action in actions] == [
        "key_down", "mouse_down", "key_up", "mouse_up"
    ]
    assert actions[-2]["time"] == actions[-1]["time"] == 0.25


def test_record_with_action_returns_the_exact_inserted_event_for_live_updates():
    clock = FakeClock()
    recorder = RecordingSession(clock)
    recorder.start("lossless")
    clock.advance(0.125)
    inserted = recorder.record_with_action("mouse_move", {"x": 12, "y": 34})
    assert inserted == {
        "type": "mouse_move",
        "time": 0.125,
        "data": {"x": 12, "y": 34},
    }
    assert recorder.snapshot() == [inserted]


def test_clicks_only_sampling_records_button_clicks_and_keyboard_but_not_moves_or_scroll():
    clock = FakeClock()
    recorder = RecordingSession(clock)
    recorder.start("clicks_only")
    assert recorder.record_with_action("mouse_move", {"x": 1, "y": 2}) is None
    assert recorder.record_with_action("scroll", {"x": 1, "y": 2, "delta": 1}) is None
    recorder.record_with_action("mouse_down", {"x": 10, "y": 20, "button": "left"})
    recorder.record_key_down("a")
    actions = recorder.stop()
    assert [action["type"] for action in actions] == [
        "mouse_down", "key_down", "key_up", "mouse_up"
    ]
