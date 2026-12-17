"""Lossless, compressed MuMacros binary format (.mmz).

Container layout (big-endian header):
    4 bytes  magic ``MMZ\0``
    1 byte   format version
    1 byte   flags (currently zero)
    4 bytes  uncompressed payload size
    4 bytes  CRC-32 of the uncompressed payload
    ...      zlib stream (DEFLATE, level 9)

Payload layout:
    varint schema version
    varint string-table size; each string is UTF-8 length + bytes
    varint action count
    repeated action records:
        varint action-type string-table index
        8-byte little-endian IEEE-754 timestamp
        typed data value
        typed extra-fields value

Strings are interned once per macro. Timestamps and float values are stored as
binary64 without rounding; integers use zig-zag varints; nested lists and maps
are supported. The generic typed-value representation keeps the format
extensible without losing fields introduced by later action types.
"""

from __future__ import annotations

import math
import struct
import zlib
from typing import Any

from ..models import validate_macro
from ..version import MACRO_SCHEMA_VERSION, MMZ_FORMAT_VERSION

MAGIC = b"MMZ\x00"
HEADER = struct.Struct(">4sBBII")
MAX_UNCOMPRESSED_SIZE = 256 * 1024 * 1024

_TAG_NONE = 0
_TAG_FALSE = 1
_TAG_TRUE = 2
_TAG_INT = 3
_TAG_FLOAT = 4
_TAG_STRING = 5
_TAG_BYTES = 6
_TAG_LIST = 7
_TAG_MAP = 8


def _write_uvarint(value: int, output: bytearray) -> None:
    if value < 0:
        raise ValueError("Unsigned varint cannot be negative")
    while value >= 0x80:
        output.append((value & 0x7F) | 0x80)
        value >>= 7
    output.append(value)


def _read_uvarint(
    data: memoryview, offset: int, max_bits: int | None = 64
) -> tuple[int, int]:
    value = 0
    shift = 0
    while True:
        if offset >= len(data) or (max_bits is not None and shift > max_bits):
            raise ValueError("Invalid or truncated MMZ varint")
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
        shift += 7


def _zigzag_encode(value: int) -> int:
    return value * 2 if value >= 0 else (-value * 2) - 1


def _zigzag_decode(value: int) -> int:
    return (value >> 1) ^ -(value & 1)


def _collect_strings(value: Any, strings: set[str]) -> None:
    if isinstance(value, str):
        strings.add(value)
    elif isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("MMZ map keys must be strings")
            strings.add(key)
            _collect_strings(item, strings)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_strings(item, strings)


def _encode_value(value: Any, output: bytearray, string_ids: dict[str, int]) -> None:
    if value is None:
        output.append(_TAG_NONE)
    elif value is False:
        output.append(_TAG_FALSE)
    elif value is True:
        output.append(_TAG_TRUE)
    elif isinstance(value, int):
        output.append(_TAG_INT)
        _write_uvarint(_zigzag_encode(value), output)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("MMZ does not accept non-finite floats")
        output.append(_TAG_FLOAT)
        output.extend(struct.pack("<d", value))
    elif isinstance(value, str):
        output.append(_TAG_STRING)
        _write_uvarint(string_ids[value], output)
    elif isinstance(value, bytes):
        output.append(_TAG_BYTES)
        _write_uvarint(len(value), output)
        output.extend(value)
    elif isinstance(value, (list, tuple)):
        output.append(_TAG_LIST)
        _write_uvarint(len(value), output)
        for item in value:
            _encode_value(item, output, string_ids)
    elif isinstance(value, dict):
        output.append(_TAG_MAP)
        _write_uvarint(len(value), output)
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("MMZ map keys must be strings")
            _write_uvarint(string_ids[key], output)
            _encode_value(item, output, string_ids)
    else:
        raise ValueError(f"Unsupported MMZ value type: {type(value).__name__}")


def _decode_value(data: memoryview, offset: int, strings: list[str]) -> tuple[Any, int]:
    if offset >= len(data):
        raise ValueError("Truncated MMZ value")
    tag = data[offset]
    offset += 1
    if tag == _TAG_NONE:
        return None, offset
    if tag == _TAG_FALSE:
        return False, offset
    if tag == _TAG_TRUE:
        return True, offset
    if tag == _TAG_INT:
        # Generic extension integers are not limited to machine word size.
        # The overall decompressed-payload cap still bounds their maximum size.
        raw, offset = _read_uvarint(data, offset, max_bits=None)
        return _zigzag_decode(raw), offset
    if tag == _TAG_FLOAT:
        if offset + 8 > len(data):
            raise ValueError("Truncated MMZ float")
        return struct.unpack_from("<d", data, offset)[0], offset + 8
    if tag == _TAG_STRING:
        index, offset = _read_uvarint(data, offset)
        if index >= len(strings):
            raise ValueError("Invalid MMZ string reference")
        return strings[index], offset
    if tag == _TAG_BYTES:
        length, offset = _read_uvarint(data, offset)
        end = offset + length
        if end > len(data):
            raise ValueError("Truncated MMZ byte string")
        return bytes(data[offset:end]), end
    if tag == _TAG_LIST:
        count, offset = _read_uvarint(data, offset)
        if count > 10_000_000:
            raise ValueError("Unreasonable MMZ list size")
        result = []
        for _ in range(count):
            item, offset = _decode_value(data, offset, strings)
            result.append(item)
        return result, offset
    if tag == _TAG_MAP:
        count, offset = _read_uvarint(data, offset)
        if count > 10_000_000:
            raise ValueError("Unreasonable MMZ map size")
        result = {}
        for _ in range(count):
            key_id, offset = _read_uvarint(data, offset)
            if key_id >= len(strings):
                raise ValueError("Invalid MMZ map key reference")
            key = strings[key_id]
            item, offset = _decode_value(data, offset, strings)
            if key in result:
                raise ValueError("Duplicate MMZ map key")
            result[key] = item
        return result, offset
    raise ValueError(f"Unknown MMZ value tag: {tag}")


class MMZCodec:
    @staticmethod
    def dumps(actions: list[dict[str, Any]]) -> bytes:
        normalized = validate_macro(actions)
        strings: set[str] = set()
        for action in normalized:
            _collect_strings(action["type"], strings)
            _collect_strings(action["data"], strings)
            _collect_strings(
                {key: value for key, value in action.items() if key not in {"type", "time", "data"}},
                strings,
            )
        ordered_strings = sorted(strings)
        string_ids = {value: index for index, value in enumerate(ordered_strings)}

        payload = bytearray()
        _write_uvarint(MACRO_SCHEMA_VERSION, payload)
        _write_uvarint(len(ordered_strings), payload)
        for value in ordered_strings:
            encoded = value.encode("utf-8")
            _write_uvarint(len(encoded), payload)
            payload.extend(encoded)

        _write_uvarint(len(normalized), payload)
        for action in normalized:
            _write_uvarint(string_ids[action["type"]], payload)
            payload.extend(struct.pack("<d", action["time"]))
            _encode_value(action["data"], payload, string_ids)
            extras = {
                key: value for key, value in action.items()
                if key not in {"type", "time", "data"}
            }
            _encode_value(extras, payload, string_ids)

        raw = bytes(payload)
        if len(raw) > MAX_UNCOMPRESSED_SIZE:
            raise ValueError("Macro exceeds the MMZ uncompressed size limit")
        compressed = zlib.compress(raw, level=9)
        checksum = zlib.crc32(raw) & 0xFFFFFFFF
        return HEADER.pack(MAGIC, MMZ_FORMAT_VERSION, 0, len(raw), checksum) + compressed

    @staticmethod
    def loads(blob: bytes) -> list[dict[str, Any]]:
        if len(blob) < HEADER.size:
            raise ValueError("File is too small to be an MMZ macro")
        magic, version, flags, raw_size, expected_crc = HEADER.unpack_from(blob)
        if magic != MAGIC:
            raise ValueError("Invalid MMZ magic header")
        if version != MMZ_FORMAT_VERSION:
            raise ValueError(f"Unsupported MMZ format version: {version}")
        if flags != 0:
            raise ValueError("Unsupported MMZ feature flags")
        if raw_size > MAX_UNCOMPRESSED_SIZE:
            raise ValueError("MMZ uncompressed size limit exceeded")

        decompressor = zlib.decompressobj()
        try:
            raw = decompressor.decompress(blob[HEADER.size:], MAX_UNCOMPRESSED_SIZE + 1)
            if len(raw) > MAX_UNCOMPRESSED_SIZE or decompressor.unconsumed_tail:
                raise ValueError("MMZ decompressed data exceeds size limit")
            raw += decompressor.flush()
        except zlib.error as exc:
            raise ValueError("Invalid or corrupt MMZ compressed stream") from exc
        if len(raw) != raw_size:
            raise ValueError("MMZ payload size does not match header")
        if zlib.crc32(raw) & 0xFFFFFFFF != expected_crc:
            raise ValueError("MMZ checksum mismatch")
        if not decompressor.eof or decompressor.unused_data:
            raise ValueError("Invalid MMZ compressed stream")

        data = memoryview(raw)
        offset = 0
        schema, offset = _read_uvarint(data, offset)
        if schema != MACRO_SCHEMA_VERSION:
            raise ValueError(f"Unsupported macro schema version: {schema}")
        string_count, offset = _read_uvarint(data, offset)
        if string_count > 10_000_000:
            raise ValueError("Unreasonable MMZ string table size")
        strings: list[str] = []
        for _ in range(string_count):
            length, offset = _read_uvarint(data, offset)
            end = offset + length
            if end > len(data):
                raise ValueError("Truncated MMZ string table")
            try:
                strings.append(bytes(data[offset:end]).decode("utf-8"))
            except UnicodeDecodeError as exc:
                raise ValueError("Invalid UTF-8 string in MMZ table") from exc
            offset = end

        action_count, offset = _read_uvarint(data, offset)
        if action_count > 10_000_000:
            raise ValueError("Unreasonable MMZ action count")
        actions: list[dict[str, Any]] = []
        for _ in range(action_count):
            type_id, offset = _read_uvarint(data, offset)
            if type_id >= len(strings):
                raise ValueError("Invalid MMZ action type reference")
            if offset + 8 > len(data):
                raise ValueError("Truncated MMZ action timestamp")
            timestamp = struct.unpack_from("<d", data, offset)[0]
            offset += 8
            action_data, offset = _decode_value(data, offset, strings)
            extras, offset = _decode_value(data, offset, strings)
            if not isinstance(extras, dict):
                raise ValueError("Invalid MMZ action extension fields")
            action = {"type": strings[type_id], "time": timestamp, "data": action_data}
            action.update(extras)
            actions.append(action)
        if offset != len(data):
            raise ValueError("Unexpected trailing data in MMZ payload")
        return validate_macro(actions)
