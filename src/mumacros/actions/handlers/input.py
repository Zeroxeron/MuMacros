"""Keyboard and mouse action handlers."""

from __future__ import annotations

from ..registry import ActionContext, ActionHandlerError, ActionRegistry

INPUT_ACTION_TYPES = (
    "key_down",
    "key_up",
    "mouse_move",
    "mouse_down",
    "mouse_up",
    "scroll",
)


def register_input_handlers(registry: ActionRegistry) -> None:
    for action_type in INPUT_ACTION_TYPES:
        registry.register(action_type, execute_input_action)


def execute_input_action(action: dict, context: ActionContext) -> None:
    if context.input_backend is None:
        raise ActionHandlerError("No input execution backend is configured")
    context.input_backend.execute(action)
