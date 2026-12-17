"""Control-flow actions."""

from __future__ import annotations

from ..registry import ActionContext, ActionHandlerError, ActionRegistry


def register_flow_handlers(registry: ActionRegistry) -> None:
    registry.register("wait", wait_action)
    registry.register("run_macro", run_macro)


def wait_action(action: dict, context: ActionContext) -> None:
    # The scheduler accounts for the wait duration in the macro timeline.
    return None


def run_macro(action: dict, context: ActionContext) -> None:
    if context.macro_runner is None or context.stop_event is None:
        raise ActionHandlerError("Nested macro execution is not configured")
    context.macro_runner(action["data"]["name"], context.stop_event)
