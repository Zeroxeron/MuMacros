"""Keyboard event normalization shared by capture and playback UI code."""

from __future__ import annotations

from typing import Any

from ..config import canonical_key_name


def key_to_name(key: Any) -> str:
    """Return a stable key identifier, preferring Windows VK identity.

    ``pynput`` key events can expose both ``char`` and ``vk``. The character is
    layout-dependent (for example ``ы`` on a Russian layout), while the VK is
    the stable key identity used by Windows input APIs. Preserve named pynput
    keys first, then use VK, and only fall back to a character on platforms
    where the event has no virtual-key code.
    """
    representation = canonical_key_name(str(key))
    if representation.startswith("Key."):
        return representation

    virtual_key = getattr(key, "vk", None)
    if isinstance(virtual_key, int) and not isinstance(virtual_key, bool):
        if 0 <= virtual_key <= 0xFFFF:
            return f"VK_{virtual_key:02X}"

    character = getattr(key, "char", None)
    if isinstance(character, str) and character:
        return character

    return representation
