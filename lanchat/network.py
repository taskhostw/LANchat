"""Socket setup: listening for a peer, connecting to one, finding our IP."""

from __future__ import annotations

import os
import socket
from typing import Tuple


def get_local_ip() -> str:
    """Best-effort LAN address of this machine.

    Connecting a UDP socket sends no packets; it only lets the OS pick the
    outgoing interface, whose address we then read back.
    """
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        return probe.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "127.0.0.1"
    finally:
        probe.close()


def _tune(sock: socket.socket) -> None:
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    sock.settimeout(None)


def wait_for_peer(port: int, poll: float = 0.5) -> Tuple[socket.socket, Tuple[str, int]]:
    """Listen on ``port`` and block until one peer connects.

    The accept loop wakes up every ``poll`` seconds so Ctrl+C works on Windows.
    """
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if os.name != "nt":  # on Windows SO_REUSEADDR would allow port hijacking
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", port))
        server.listen(1)
        server.settimeout(poll)
        while True:
            try:
                conn, addr = server.accept()
            except socket.timeout:
                continue
            _tune(conn)
            return conn, addr
    finally:
        server.close()


def connect_to(host: str, port: int, timeout: float = 10.0) -> socket.socket:
    """Open a connection to a listening peer."""
    sock = socket.create_connection((host, port), timeout=timeout)
    _tune(sock)
    return sock
