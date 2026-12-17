from __future__ import annotations

import copy
import threading

import cv2
import numpy as np
import pytest

from mumacros.actions.registry import ActionContext, ActionHandlerError, ActionRegistry
from mumacros.platform.capture import CapturedFrame
from mumacros.vision.template_search import (
    _prepare_template,
    execute_template_search,
    find_best_match,
)


def _random_patch(seed: int = 12, height: int = 7, width: int = 9) -> np.ndarray:
    return np.random.default_rng(seed).integers(
        0, 256, (height, width, 3), dtype=np.uint8
    )


def _action(path, **overrides):
    data = {
        "path": str(path),
        "grayscale": True,
        "click": False,
        "random_area": True,
        "press_time": 0.05,
        "timeout": 0.2,
        "threshold": 0.8,
        "refresh_rate": 0.01,
    }
    data.update(overrides)
    return {"type": "find_template", "time": 0.0, "data": data}


def test_matcher_finds_exact_template_in_grayscale():
    patch = _random_patch()
    frame = np.random.default_rng(42).integers(
        0, 256, (60, 80, 3), dtype=np.uint8
    )
    frame[21:28, 33:42] = patch
    template = _prepare_template(patch)

    match = find_best_match(frame, template, grayscale=True)

    assert match is not None
    assert (match.x, match.y) == (33, 21)
    assert match.score > 0.99


def test_matcher_finds_exact_template_in_color():
    patch = _random_patch(seed=22, height=8, width=11)
    frame = np.random.default_rng(52).integers(
        0, 256, (55, 75, 3), dtype=np.uint8
    )
    frame[17:25, 29:40] = patch
    template = _prepare_template(patch)

    match = find_best_match(frame, template, grayscale=False)

    assert match is not None
    assert (match.x, match.y) == (29, 17)
    assert match.score > 0.99


def test_matcher_uses_alpha_mask_for_transparent_template_pixels():
    rng = np.random.default_rng(77)
    template_rgba = np.zeros((10, 12, 4), dtype=np.uint8)
    template_rgba[2:8, 3:10, :3] = rng.integers(
        0, 256, (6, 7, 3), dtype=np.uint8
    )
    template_rgba[2:8, 3:10, 3] = 255

    frame = rng.integers(0, 256, (45, 50, 3), dtype=np.uint8)
    frame[18:24, 21:28] = template_rgba[2:8, 3:10, :3]
    template = _prepare_template(template_rgba)

    match = find_best_match(frame, template, grayscale=False)

    assert match is not None
    assert (match.x, match.y) == (18, 16)
    assert match.score > 0.99


def test_search_captures_only_when_action_executes_and_ignores_stop_until_done(
    tmp_path,
):
    patch = _random_patch()
    path = tmp_path / "button.png"
    assert cv2.imwrite(str(path), patch)

    frame = np.random.default_rng(99).integers(
        0, 256, (50, 60, 3), dtype=np.uint8
    )
    frame[11:18, 19:28] = patch
    capture_calls = []

    stop_event = threading.Event()
    action = _action(path)
    macro_queue = [copy.deepcopy(action)]
    original_macro = copy.deepcopy(macro_queue)
    context = ActionContext(
        stop_event=stop_event,
    )

    def provider_and_request_stop():
        capture_calls.append(True)
        stop_event.set()
        return CapturedFrame(frame, (0, 0))

    context.frame_provider = provider_and_request_stop
    assert capture_calls == []

    result = ActionRegistry.with_builtins()
    from mumacros.playback.engine import PlaybackEngine
    playback_result = PlaybackEngine(result, context).run(macro_queue, stop_event)

    assert capture_calls == [True]
    assert macro_queue == original_macro
    assert stop_event.is_set()
    assert playback_result.executed_actions == 1


def test_search_clicks_template_center_and_releases_button(tmp_path):
    patch = _random_patch(seed=123, height=5, width=7)
    path = tmp_path / "target.png"
    assert cv2.imwrite(str(path), patch)

    frame = np.random.default_rng(202).integers(
        0, 256, (36, 44, 3), dtype=np.uint8
    )
    frame[9:14, 6:13] = patch

    class FakeBackend:
        def __init__(self):
            self.events = []

        def execute(self, action):
            self.events.append(copy.deepcopy(action))

    backend = FakeBackend()
    action = _action(
        path,
        click=True,
        random_area=False,
        press_time=0.0,
    )
    context = ActionContext(
        input_backend=backend,
        frame_provider=lambda: CapturedFrame(frame, (100, 200)),
    )

    execute_template_search(action, context)

    assert [event["type"] for event in backend.events] == [
        "mouse_down", "mouse_up"
    ]
    assert backend.events[0]["data"] == {
        "x": 109, "y": 211, "button": "left"
    }
    assert backend.events[1]["data"] == backend.events[0]["data"]


def test_search_does_not_click_when_click_option_is_disabled(tmp_path):
    patch = _random_patch(seed=321)
    path = tmp_path / "target.png"
    assert cv2.imwrite(str(path), patch)

    frame = np.random.default_rng(404).integers(
        0, 256, (40, 50, 3), dtype=np.uint8
    )
    frame[8:15, 17:26] = patch

    context = ActionContext(
        frame_provider=lambda: CapturedFrame(frame, (0, 0)),
    )

    match = execute_template_search(
        _action(path, click=False),
        context,
    )
    assert (match.x, match.y) == (17, 8)


def test_search_timeout_reports_best_similarity_and_does_not_mutate_action_queue(
    tmp_path,
):
    patch = _random_patch(seed=812)
    path = tmp_path / "missing.png"
    assert cv2.imwrite(str(path), patch)

    frame = np.zeros((35, 40, 3), dtype=np.uint8)
    action = _action(path, timeout=0.0, threshold=0.99)
    macro = [copy.deepcopy(action)]

    context = ActionContext(
        frame_provider=lambda: CapturedFrame(frame, (0, 0)),
    )

    result = execute_template_search(action, context)

    assert result is None
    assert macro == [action]


def test_empty_template_path_fails_without_requesting_a_capture():
    calls = []

    def provider():
        calls.append(True)
        raise AssertionError("Capture must not occur without a template path")

    context = ActionContext(frame_provider=provider)
    with pytest.raises(ActionHandlerError, match="Choose an image template"):
        execute_template_search(_action(""), context)
    assert calls == []


def test_builtin_registry_executes_template_search_action(tmp_path):
    patch = _random_patch(seed=456)
    path = tmp_path / "target.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.random.default_rng(999).integers(
        0, 256, (45, 55, 3), dtype=np.uint8
    )
    frame[13:20, 23:32] = patch

    registry = ActionRegistry.with_builtins()
    context = ActionContext(
        frame_provider=lambda: CapturedFrame(frame, (0, 0))
    )

    registry.execute(_action(path), context)
    assert context.resources["template_image_cache"]


def test_template_match_completes_even_when_playback_stop_event_is_set(tmp_path):
    patch = _random_patch(seed=789)
    path = tmp_path / "target.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.random.default_rng(1001).integers(
        0, 256, (42, 48, 3), dtype=np.uint8
    )
    frame[12:19, 20:29] = patch

    event = threading.Event()
    calls = []

    def provider():
        calls.append(1)
        event.set()
        return CapturedFrame(frame, (0, 0))

    result = execute_template_search(
        _action(path, click=False),
        ActionContext(stop_event=event, frame_provider=provider),
    )
    assert result.x == 20
    assert len(calls) == 1



def test_random_click_uses_a_visible_pixel_inside_transparent_template(tmp_path, monkeypatch):
    template_rgba = np.zeros((8, 9, 4), dtype=np.uint8)
    visible = np.random.default_rng(550).integers(
        0, 256, (4, 5, 3), dtype=np.uint8
    )
    template_rgba[2:6, 3:8, :3] = visible
    template_rgba[2:6, 3:8, 3] = 255
    path = tmp_path / "alpha-target.png"
    assert cv2.imwrite(str(path), template_rgba)

    frame = np.random.default_rng(551).integers(
        0, 256, (40, 45, 3), dtype=np.uint8
    )
    frame[20:24, 14:19] = visible

    class FakeBackend:
        def __init__(self):
            self.events = []

        def execute(self, action):
            self.events.append(copy.deepcopy(action))

    backend = FakeBackend()
    monkeypatch.setattr(
        "mumacros.vision.template_search.random.randrange",
        lambda count: count - 1,
    )
    execute_template_search(
        _action(path, grayscale=False, click=True, random_area=True, press_time=0),
        ActionContext(
            input_backend=backend,
            frame_provider=lambda: CapturedFrame(frame, (100, 200)),
        ),
    )

    assert backend.events[0]["data"] == {
        "x": 118, "y": 223, "button": "left"
    }


def test_template_click_attempts_release_even_when_down_reports_an_error(tmp_path):
    patch = _random_patch(seed=600)
    path = tmp_path / "button.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.random.default_rng(601).integers(
        0, 256, (40, 50, 3), dtype=np.uint8
    )
    frame[7:14, 12:21] = patch

    class FailingBackend:
        def __init__(self):
            self.events = []

        def execute(self, action):
            self.events.append(copy.deepcopy(action))
            if action["type"] == "mouse_down":
                raise RuntimeError("simulated sender failure")

    backend = FailingBackend()
    with pytest.raises(RuntimeError, match="simulated sender failure"):
        execute_template_search(
            _action(path, click=True, random_area=False, press_time=0),
            ActionContext(
                input_backend=backend,
                frame_provider=lambda: CapturedFrame(frame, (0, 0)),
            ),
        )

    assert [event["type"] for event in backend.events] == [
        "mouse_down", "mouse_up"
    ]


def test_template_timeout_runs_to_completion_after_playback_stop_event(tmp_path):
    patch = _random_patch(seed=790)
    path = tmp_path / "not-present.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.zeros((42, 48, 3), dtype=np.uint8)

    event = threading.Event()
    calls = []

    def provider():
        calls.append(1)
        event.set()
        return CapturedFrame(frame, (0, 0))

    result = execute_template_search(
        _action(path, click=False, timeout=0.04, refresh_rate=0.01),
        ActionContext(stop_event=event, frame_provider=provider),
    )

    assert result is None
    assert event.is_set()
    assert len(calls) >= 2

def test_non_template_macro_actions_never_capture_a_frame():
    calls = []

    def provider():
        calls.append(True)
        raise AssertionError("A normal macro action must not capture the screen")

    registry = ActionRegistry.with_builtins()
    context = ActionContext(frame_provider=provider)
    from mumacros.playback.engine import PlaybackEngine

    result = PlaybackEngine(registry, context).run(
        [{"type": "wait", "time": 0.0, "data": {"duration": 0.0}}],
        threading.Event(),
    )

    assert result.executed_actions == 1
    assert calls == []


def test_template_search_key_press_is_released_after_press_time(tmp_path, monkeypatch):
    patch = _random_patch(seed=902, height=6, width=8)
    path = tmp_path / "key-target.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.random.default_rng(903).integers(
        0, 256, (40, 50, 3), dtype=np.uint8
    )
    frame[12:18, 19:27] = patch

    class FakeBackend:
        def __init__(self):
            self.events = []

        def execute(self, action):
            self.events.append(copy.deepcopy(action))

    sleeps = []
    monkeypatch.setattr("mumacros.vision.template_search.time.sleep", sleeps.append)
    backend = FakeBackend()
    result = execute_template_search(
        _action(
            path, click=False, key_press="Key.enter", press_time=0.12,
        ),
        ActionContext(
            input_backend=backend,
            frame_provider=lambda: CapturedFrame(frame, (0, 0)),
        ),
    )

    assert result is not None
    assert [event["type"] for event in backend.events] == ["key_down", "key_up"]
    assert backend.events[0]["data"] == backend.events[1]["data"] == {"key": "Key.enter"}
    assert sleeps == [0.12]


def test_template_search_can_click_and_press_key_with_shared_press_time(tmp_path, monkeypatch):
    patch = _random_patch(seed=904, height=6, width=8)
    path = tmp_path / "click-key-target.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.random.default_rng(905).integers(
        0, 256, (40, 50, 3), dtype=np.uint8
    )
    frame[10:16, 20:28] = patch

    class FakeBackend:
        def __init__(self):
            self.events = []

        def execute(self, action):
            self.events.append(copy.deepcopy(action))

    backend = FakeBackend()
    sleeps = []
    monkeypatch.setattr("mumacros.vision.template_search.time.sleep", sleeps.append)
    execute_template_search(
        _action(
            path, click=True, random_area=False, key_press="a", press_time=0.075,
        ),
        ActionContext(
            input_backend=backend,
            frame_provider=lambda: CapturedFrame(frame, (100, 200)),
        ),
    )

    assert [event["type"] for event in backend.events] == [
        "mouse_down", "key_down", "key_up", "mouse_up"
    ]
    assert backend.events[0]["data"] == backend.events[3]["data"]
    assert backend.events[1]["data"] == backend.events[2]["data"] == {"key": "a"}
    assert sleeps == [0.075]


def test_template_search_timeout_is_a_silent_noop_without_input_events(tmp_path):
    patch = _random_patch(seed=906)
    path = tmp_path / "timeout-noop.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.zeros((35, 40, 3), dtype=np.uint8)

    class FakeBackend:
        def __init__(self):
            self.events = []

        def execute(self, action):
            self.events.append(action)

    backend = FakeBackend()
    result = execute_template_search(
        _action(path, click=True, key_press="a", timeout=0.0),
        ActionContext(
            input_backend=backend,
            frame_provider=lambda: CapturedFrame(frame, (0, 0)),
        ),
    )

    assert result is None
    assert backend.events == []


def test_template_key_press_attempts_release_if_key_down_fails(tmp_path):
    patch = _random_patch(seed=907)
    path = tmp_path / "key-failure.png"
    assert cv2.imwrite(str(path), patch)
    frame = np.random.default_rng(908).integers(
        0, 256, (40, 50, 3), dtype=np.uint8
    )
    frame[8:15, 17:26] = patch

    class FailingBackend:
        def __init__(self):
            self.events = []

        def execute(self, action):
            self.events.append(copy.deepcopy(action))
            if action["type"] == "key_down":
                raise RuntimeError("simulated key sender failure")

    backend = FailingBackend()
    with pytest.raises(RuntimeError, match="simulated key sender failure"):
        execute_template_search(
            _action(path, click=False, key_press="Key.space", press_time=0),
            ActionContext(
                input_backend=backend,
                frame_provider=lambda: CapturedFrame(frame, (0, 0)),
            ),
        )

    assert [event["type"] for event in backend.events] == ["key_down", "key_up"]
