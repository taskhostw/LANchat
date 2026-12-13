"""A live chat session: one connection, a receiver thread, send helpers."""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Callable, Optional, Union

from lanchat.protocol import (
    MSG_CHAT,
    MSG_FILE_DATA,
    MSG_FILE_META,
    Connection,
    ProtocolError,
)
from lanchat.transfer import FileReceiver, ProgressFn, TransferError, send_file

NotifyFn = Callable[[str], None]

# Strip control characters (incl. ESC) so a peer cannot inject terminal escapes.
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def clean_text(text: str) -> str:
    return _CONTROL.sub("", text.replace("\r", " ").replace("\n", " "))


class ChatSession:
    """Owns a :class:`Connection` and reports incoming events via ``notify``.

    ``notify`` is called from the receiver thread with ready-to-print text.
    """

    def __init__(
        self,
        conn: Connection,
        nickname: str,
        download_dir: Union[str, Path],
        notify: NotifyFn,
    ) -> None:
        self.conn = conn
        self.nickname = clean_text(nickname) or "Kullanici"
        self._notify = notify
        self._receiver = FileReceiver(download_dir)
        self.closed = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # -- lifecycle ---------------------------------------------------------
    def start(self) -> None:
        self._thread = threading.Thread(
            target=self._receive_loop, name="lanchat-recv", daemon=True
        )
        self._thread.start()

    def close(self) -> None:
        self.closed.set()
        self.conn.close()

    def join(self, timeout: Optional[float] = None) -> None:
        if self._thread is not None:
            self._thread.join(timeout)

    # -- outgoing ----------------------------------------------------------
    def send_chat(self, text: str) -> None:
        self.conn.send(MSG_CHAT, f"[{self.nickname}]: {clean_text(text)}")

    def send_file(self, path: Union[str, Path], progress: Optional[ProgressFn] = None) -> int:
        return send_file(self.conn, path, progress)

    # -- incoming ----------------------------------------------------------
    def _receive_loop(self) -> None:
        try:
            while not self.closed.is_set():
                packet = self.conn.recv()
                if packet is None:
                    self._notify(
                        "[!] Bağlantı karşı taraftan kesildi. "
                        "Ana menüye dönmek için Enter'a basın."
                    )
                    break
                self._dispatch(*packet)
        except (OSError, ProtocolError) as exc:
            if not self.closed.is_set():
                self._notify(
                    f"[HATA] Bağlantı koptu: {exc}. "
                    "Ana menüye dönmek için Enter'a basın."
                )
        finally:
            self._receiver.abort()
            self.closed.set()
            self.conn.close()

    def _dispatch(self, msg_type: int, payload: bytes) -> None:
        if msg_type == MSG_CHAT:
            self._notify(clean_text(payload.decode("utf-8", errors="replace")))
        elif msg_type == MSG_FILE_META:
            self._on_file_meta(payload)
        elif msg_type == MSG_FILE_DATA:
            self._on_file_data(payload)

    def _on_file_meta(self, payload: bytes) -> None:
        try:
            meta = json.loads(payload.decode("utf-8"))
            info = self._receiver.start(meta)
        except (ValueError, TransferError) as exc:
            self._notify(f"[HATA] Dosya reddedildi: {exc}")
            return
        except OSError as exc:
            self._notify(f"[HATA] Dosya oluşturulamadı: {exc}")
            return
        self._notify(f"[SİSTEM] Dosya geliyor: {info.name} ({info.size} bayt)")
        if info.done:  # empty file: nothing more will arrive
            self._notify(f"[SİSTEM] Dosya başarıyla indi: {info.path}")

    def _on_file_data(self, payload: bytes) -> None:
        try:
            done = self._receiver.feed(payload)
        except TransferError as exc:
            self._notify(f"[HATA] {exc}")
            return
        if done is not None:
            self._notify(f"[SİSTEM] Dosya başarıyla indi: {done.path}")
