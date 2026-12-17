"""Action dispatch registry used by playback and future action plugins."""

from __future__ import annotations

from dataclasses import dataclass, field
from threading import Event
from typing import Any, Callable


class ActionHandlerError(RuntimeError):
    """An action is invalid for the current host or could not be executed."""


@dataclass
class ActionContext:
    input_backend: Any = None
    repository: Any = None
    stop_event: Event | None = None
    macro_runner: Callable[[str, Event], None] | None = None
    frame_provider: Callable[[], Any] | None = None
    logger: Any = None
    resources: dict[str, Any] = field(default_factory=dict)


ActionHandler = Callable[[dict[str, Any], ActionContext], None]


class ActionRegistry:
    def __init__(self):
        self._handlers: dict[str, ActionHandler] = {}

    def register(self, action_type: str, handler: ActionHandler) -> None:
        if not action_type or not callable(handler):
            raise ValueError("An action type and callable handler are required")
        self._handlers[action_type] = handler

    def unregister(self, action_type: str) -> None:
        self._handlers.pop(action_type, None)

    def supports(self, action_type: str) -> bool:
        return action_type in self._handlers

    def execute(self, action: dict[str, Any], context: ActionContext) -> None:
        handler = self._handlers.get(action["type"])
        if handler is None:
            raise ActionHandlerError(f"No handler registered for '{action['type']}'")
        try:
            handler(action, context)
        except ActionHandlerError:
            raise
        except Exception as exc:
            raise ActionHandlerError(f"Action '{action['type']}' failed: {exc}") from exc

    @classmethod
    def with_builtins(cls) -> "ActionRegistry":
        from .builtins import register_builtin_actions

        registry = cls()
        register_builtin_actions(registry)
        return registry
