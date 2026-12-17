from __future__ import annotations

from mumacros.actions.handlers import media
from mumacros.actions.registry import ActionContext


def test_play_sound_uses_native_mci_without_pygame(tmp_path, monkeypatch):
    sound = tmp_path / "audio file.wav"
    sound.write_bytes(b"not really audio; command is mocked")
    commands = []

    def fake_send(command):
        commands.append(command)
        if command.startswith("status "):
            return "stopped"
        return ""

    monkeypatch.setattr(media, "_send_mci_command", fake_send)
    context = ActionContext()
    action = {
        "type": "play_sound",
        "time": 0.0,
        "data": {"path": str(sound), "volume": 0.4},
    }

    media.play_sound(action, context)
    assert commands == [
        f'open "{sound}" alias mumacros_sound_1',
        "setaudio mumacros_sound_1 volume to 400",
        "play mumacros_sound_1",
    ]
    assert context.resources["mci_sound_aliases"] == {"mumacros_sound_1"}


def test_play_sound_closes_completed_alias_before_next_sound(tmp_path, monkeypatch):
    sound = tmp_path / "click.wav"
    sound.write_bytes(b"x")
    commands = []

    def fake_send(command):
        commands.append(command)
        if command.startswith("status "):
            return "stopped"
        return ""

    monkeypatch.setattr(media, "_send_mci_command", fake_send)
    context = ActionContext()
    action = {"type": "play_sound", "time": 0, "data": {"path": str(sound)}}
    media.play_sound(action, context)
    media.play_sound(action, context)

    assert "close mumacros_sound_1" in commands
    assert "play mumacros_sound_2" in commands
    assert context.resources["mci_sound_aliases"] == {"mumacros_sound_2"}
