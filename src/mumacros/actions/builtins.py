"""Register the built-in action handlers."""

from __future__ import annotations

from .handlers import (
    register_automation_handlers,
    register_flow_handlers,
    register_input_handlers,
    register_media_handlers,
    register_notification_handlers,
    register_system_handlers,
)
from .registry import ActionRegistry


def register_builtin_actions(registry: ActionRegistry) -> None:
    """Install the default handlers; optional features stay isolated by module."""
    register_input_handlers(registry)
    register_automation_handlers(registry)
    register_flow_handlers(registry)
    register_system_handlers(registry)
    register_media_handlers(registry)
    register_notification_handlers(registry)
