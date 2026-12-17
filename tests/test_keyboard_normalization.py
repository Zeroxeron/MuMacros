from __future__ import annotations

from types import SimpleNamespace

from mumacros.platform.keyboard import key_to_name


class NamedKey:
    char = None
    vk = None

    def __str__(self):
        return "Key.f1"


def test_named_pynput_keys_keep_their_key_enum_name():
    assert key_to_name(NamedKey()) == "Key.f1"


def test_virtual_key_is_preferred_over_layout_dependent_character():
    key = SimpleNamespace(char="ы", vk=0x53)
    assert key_to_name(key) == "VK_53"


def test_virtual_key_is_used_for_ascii_printable_characters_too():
    key = SimpleNamespace(char="a", vk=0x41)
    assert key_to_name(key) == "VK_41"


def test_character_is_fallback_when_no_virtual_key_is_available():
    key = SimpleNamespace(char="é", vk=None)
    assert key_to_name(key) == "é"


def test_virtual_key_is_normalized_to_padded_uppercase_hex():
    key = SimpleNamespace(char="\x01", vk=0x0D)
    assert key_to_name(key) == "VK_0D"
