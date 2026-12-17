from __future__ import annotations

import struct

import pytest

from mumacros.storage.mmz import HEADER, MAGIC, MMZCodec


def sample_actions():
    return [
        {"type": "key_down", "time": 0.10000000000000002, "data": {"key": "a"}},
        {"type": "key_up", "time": 0.25000000000000006, "data": {"key": "a"}},
        {"type": "mouse_move", "time": 0.5, "data": {"x": -32768, "y": 32767}},
        {"type": "mouse_down", "time": 0.6, "data": {"x": 100, "y": 200, "button": "left"}},
        {"type": "scroll", "time": 0.7, "data": {"x": 100, "y": 200, "delta": -120}},
        {"type": "play_sound", "time": 1.0, "data": {"path": "C:/sounds/notify.wav", "volume": 0.37}},
        {"type": "win_notification", "time": 1.1, "data": {"text": "A notification"}},
        {"type": "future_action", "time": 1.2, "data": {"value": 1}},
    ]


def test_mmz_round_trip_preserves_actions_and_float_bits():
    source = sample_actions()[:-1]
    blob = MMZCodec.dumps(source)
    result = MMZCodec.loads(blob)
    assert result == source
    for left, right in zip(source, result):
        assert struct.pack("<d", left["time"]) == struct.pack("<d", right["time"])


def test_mmz_round_trip_preserves_extension_fields():
    source = [{
        "type": "wait", "time": 0.0, "data": {},
        "future_extension": {"enabled": True, "tags": ["alpha", "beta"], "value": 2**60},
    }]
    assert MMZCodec.loads(MMZCodec.dumps(source)) == source


def test_mmz_compresses_repetitive_input_data():
    actions = [
        {"type": "mouse_move", "time": i / 1000, "data": {"x": i % 1920, "y": i % 1080}}
        for i in range(5000)
    ]
    encoded = MMZCodec.dumps(actions)
    assert len(encoded) < 70_000
    assert len(encoded) < len(repr(actions).encode("utf-8"))


def test_mmz_rejects_bad_magic():
    blob = bytearray(MMZCodec.dumps(sample_actions()[:-1]))
    blob[0:4] = b"BAD!"
    with pytest.raises(ValueError, match="magic"):
        MMZCodec.loads(bytes(blob))


def test_mmz_rejects_checksum_mismatch():
    blob = bytearray(MMZCodec.dumps(sample_actions()[:-1]))
    blob[-1] ^= 0xFF
    with pytest.raises(ValueError):
        MMZCodec.loads(bytes(blob))


def test_mmz_rejects_unsupported_version():
    blob = bytearray(MMZCodec.dumps(sample_actions()[:-1]))
    blob[4] = 99
    with pytest.raises(ValueError, match="version"):
        MMZCodec.loads(bytes(blob))


def test_mmz_rejects_truncated_file():
    with pytest.raises(ValueError):
        MMZCodec.loads(b"MMZ\x00")


def test_mmz_preserves_large_signed_integers():
    source = [{
        "type": "future_action",
        "time": 0.0,
        "data": {"large_positive": 2**100, "large_negative": -(2**130)},
    }]
    assert MMZCodec.loads(MMZCodec.dumps(source)) == source


def test_mmz_preserves_scalar_and_list_extension_payloads():
    source = [
        {"type": "future_string", "time": 0.0, "data": "opaque payload"},
        {"type": "future_list", "time": 0.125, "data": [1, 2, {"enabled": True}]},
        {"type": "future_none", "time": 0.25, "data": None},
    ]
    assert MMZCodec.loads(MMZCodec.dumps(source)) == source
