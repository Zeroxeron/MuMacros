"""Deadline-based playback scheduler independent of Qt."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any, Callable

from ..actions.registry import ActionContext, ActionRegistry
from ..models import validate_macro


@dataclass(frozen=True)
class PlaybackResult:
    completed_loops: int
    cancelled: bool
    executed_actions: int


class PlaybackEngine:
    def __init__(
        self,
        registry: ActionRegistry,
        context: ActionContext,
        clock: Callable[[], float] = time.perf_counter,
    ):
        self.registry = registry
        self.context = context
        self.clock = clock

    def run(
        self,
        actions: list[dict[str, Any]],
        stop_event: threading.Event,
        loop_count: int = 1,
        infinite: bool = False,
        on_action: Callable[[int, dict[str, Any], int], None] | None = None,
        release_on_exit: bool = True,
    ) -> PlaybackResult:
        normalized = validate_macro(actions)
        if not normalized:
            return PlaybackResult(0, stop_event.is_set(), 0)
        if isinstance(loop_count, bool) or not isinstance(loop_count, int) or loop_count < 1:
            raise ValueError("Loop count must be a positive integer")
        if not isinstance(infinite, bool):
            raise ValueError("Infinite-loop mode must be a boolean")
        scheduled = sorted(enumerate(normalized), key=lambda pair: (pair[1]["time"], pair[0]))
        self.context.stop_event = stop_event
        completed_loops = 0
        executed = 0

        try:
            loop_index = 0
            while infinite or loop_index < loop_count:
                if stop_event.is_set():
                    break
                origin = self.clock()
                accumulated_wait = 0.0
                for original_index, action in scheduled:
                    deadline = origin + action["time"] + accumulated_wait
                    delay = max(0.0, deadline - self.clock())
                    if stop_event.wait(delay):
                        return PlaybackResult(completed_loops, True, executed)
                    if on_action is not None:
                        on_action(original_index, action, loop_index + 1)
                    self.registry.execute(action, self.context)
                    executed += 1
                    if action["type"] == "wait":
                        duration = float(action.get("data", {}).get("duration", 0.0))
                        if duration and stop_event.wait(duration):
                            return PlaybackResult(completed_loops, True, executed)
                        accumulated_wait += duration
                completed_loops += 1
                loop_index += 1
            return PlaybackResult(completed_loops, stop_event.is_set(), executed)
        finally:
            # Nested macros share their parent's backend and held-input state.
            # Only the outermost run owns final cleanup.
            if release_on_exit:
                backend = self.context.input_backend
                if backend is not None:
                    try:
                        backend.release_all()
                    except Exception:
                        if self.context.logger:
                            self.context.logger.exception("Failed to release held inputs")
