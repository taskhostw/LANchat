import socket
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lanchat.protocol import Connection  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def pair():
    """Two ``Connection`` objects joined over a real loopback TCP socket."""
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    client_sock = socket.create_connection(server.getsockname())
    server_sock, _ = server.accept()
    server.close()
    a, b = Connection(client_sock), Connection(server_sock)
    yield a, b
    a.close()
    b.close()


class Inbox:
    """Collects ``notify`` messages from a session's receiver thread."""

    def __init__(self):
        self.messages = []
        self._cond = threading.Condition()

    def __call__(self, text):
        with self._cond:
            self.messages.append(text)
            self._cond.notify_all()

    def wait_for(self, needle, timeout=10.0):
        with self._cond:
            ok = self._cond.wait_for(
                lambda: any(needle in m for m in self.messages), timeout
            )
        assert ok, f"never saw {needle!r}; got {self.messages}"
