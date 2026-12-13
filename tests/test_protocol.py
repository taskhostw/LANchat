import struct

import pytest

from lanchat.protocol import (
    MAX_TEXT_PAYLOAD,
    MSG_CHAT,
    MSG_FILE_DATA,
    Connection,
    ProtocolError,
)


def test_roundtrip_text_and_binary(pair):
    a, b = pair
    a.send(MSG_CHAT, "merhaba İ ğ ş 👋")
    a.send(MSG_FILE_DATA, bytes(range(256)) * 10)
    assert b.recv() == (MSG_CHAT, "merhaba İ ğ ş 👋".encode())
    assert b.recv() == (MSG_FILE_DATA, bytes(range(256)) * 10)


def test_empty_payload(pair):
    a, b = pair
    a.send(MSG_CHAT, b"")
    assert b.recv() == (MSG_CHAT, b"")


def test_clean_close_returns_none(pair):
    a, b = pair
    a.close()
    assert b.recv() is None


def test_truncated_packet_returns_none(pair):
    a, b = pair
    a._sock.sendall(struct.pack(">BI", MSG_CHAT, 100) + b"short")
    a.close()
    assert b.recv() is None


def test_rejects_unknown_type(pair):
    a, b = pair
    a._sock.sendall(struct.pack(">BI", 99, 0))
    with pytest.raises(ProtocolError):
        b.recv()


def test_rejects_oversized_length_without_allocating(pair):
    a, b = pair
    a._sock.sendall(struct.pack(">BI", MSG_CHAT, 0xFFFFFFFF))
    with pytest.raises(ProtocolError):
        b.recv()


def test_send_rejects_oversized_text(pair):
    a, _ = pair
    with pytest.raises(ProtocolError):
        a.send(MSG_CHAT, b"x" * (MAX_TEXT_PAYLOAD + 1))


def test_fragmented_delivery(pair):
    """TCP may split a packet arbitrarily; recv must reassemble it."""
    a, b = pair
    raw = struct.pack(">BI", MSG_CHAT, 11) + b"hello world"
    for i in range(len(raw)):
        a._sock.sendall(raw[i : i + 1])
    assert b.recv() == (MSG_CHAT, b"hello world")
