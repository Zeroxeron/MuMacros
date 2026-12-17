"""Built-in action handlers grouped by responsibility."""

from .automation import register_automation_handlers
from .flow import register_flow_handlers
from .input import register_input_handlers
from .media import register_media_handlers
from .notifications import register_notification_handlers
from .system import register_system_handlers

__all__ = [
    "register_automation_handlers",
    "register_flow_handlers",
    "register_input_handlers",
    "register_media_handlers",
    "register_notification_handlers",
    "register_system_handlers",
]
