"""Wire protocol.

Every packet on the TCP stream has the same framing (big-endian)::

    [TYPE : 1 byte] [LENGTH : 4 bytes] [PAYLOAD : LENGTH bytes]

Packet types:

====  ==============  ===================================================
Type  Name            Payload
====  ==============  ===================================================
1     ``MSG_CHAT``    UTF-8 text
2     ``MSG_FILE_META``  UTF-8 JSON: ``{"name", "size", "sha256"}``
3     ``MSG_FILE_DATA``  raw bytes (one chunk of the announced file)
====  ==============  ===================================================

``sha256`` is optional so older peers (which only send ``name``/``size``)
stay compatible.
"""

from __future__ import annotations

import socket
import struct
import threading
from typing import Optional, Tuple, Union

DEFAULT_PORT = 54321

MSG_CHAT = 1
MSG_FILE_META = 2
MSG_FILE_DATA = 3
_KNOWN_TYPES = (MSG_CHAT, MSG_FILE_META, MSG_FILE_DATA)

HEADER = struct.Struct(">BI")

CHUNK_SIZE = 64 * 1024            # size of one file chunk we send
MAX_TEXT_PAYLOAD = 64 * 1024      # chat messages and file metadata
MAX_DATA_PAYLOAD = 1024 * 1024    # file chunks (we accept up to 1 MiB)


class ProtocolError(Exception):
    """The peer sent something that violates the protocol."""


class Connection:
    """Thread-safe, framed wrapper around a connected TCP socket."""

    def __init__(self, sock: socket.socket) -> None:
        self._sock = sock
        self._send_lock = threading.Lock()
        self._closed = False

    # -- sending -----------------------------------------------------------
    def send(self, msg_type: int, payload: Union[str, bytes]) -> None:
        """Send one packet. Raises ``OSError`` if the connection is gone."""
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        limit = MAX_DATA_PAYLOAD if msg_type == MSG_FILE_DATA else MAX_TEXT_PAYLOAD
        if msg_type not in _KNOWN_TYPES or len(payload) > limit:
            raise ProtocolError("Gönderilecek paket geçersiz veya çok büyük.")
        with self._send_lock:
            self._sock.sendall(HEADER.pack(msg_type, len(payload)) + payload)

    # -- receiving ---------------------------------------------------------
    def recv(self) -> Optional[Tuple[int, bytes]]:
        """Read one packet. Returns ``None`` when the peer closed cleanly.

        Raises ``ProtocolError`` for malformed packets and ``OSError`` for
        socket failures.
        """
        header = self._recv_exact(HEADER.size)
        if header is None:
            return None
        msg_type, length = HEADER.unpack(header)
        if msg_type not in _KNOWN_TYPES:
            raise ProtocolError(f"Bilinmeyen paket türü: {msg_type}")
        limit = MAX_DATA_PAYLOAD if msg_type == MSG_FILE_DATA else MAX_TEXT_PAYLOAD
        if length > limit:
            raise ProtocolError(f"Paket çok büyük: {length} bayt")
        if length == 0:
            return msg_type, b""
        payload = self._recv_exact(length)
        if payload is None:
            return None
        return msg_type, payload

    def _recv_exact(self, size: int) -> Optional[bytes]:
        """Read exactly ``size`` bytes, or ``None`` if the peer hung up."""
        buf = bytearray(size)
        view = memoryview(buf)
        got = 0
        while got < size:
            n = self._sock.recv_into(view[got:], size - got)
            if n == 0:
                return None
            got += n
        return bytes(buf)

    # -- lifecycle ---------------------------------------------------------
    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._sock.close()
        except OSError:
            pass
