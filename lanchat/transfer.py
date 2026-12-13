"""File transfer: safe naming, streaming receive with verification, send."""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Union

from lanchat.protocol import CHUNK_SIZE, MSG_FILE_DATA, MSG_FILE_META, Connection

ProgressFn = Callable[[int, int], None]

_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    f"{prefix}{i}" for prefix in ("COM", "LPT") for i in range(1, 10)
}
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_MAX_NAME_LEN = 200


class TransferError(Exception):
    """A file transfer could not be completed."""


def sanitize_filename(name: str, fallback: str = "dosya") -> str:
    """Reduce a peer-supplied name to a safe, single path component.

    Directory parts are dropped (blocks ``..\\..\\x`` style traversal), characters
    illegal on Windows are replaced, and reserved device names are defused.
    """
    name = name.replace("\\", "/").split("/")[-1]
    name = _INVALID_CHARS.sub("_", name).strip(" .")
    if not name:
        return fallback
    if name.split(".")[0].upper() in _RESERVED_NAMES:
        name = "_" + name
    if len(name) > _MAX_NAME_LEN:
        stem, ext = os.path.splitext(name)
        name = stem[: _MAX_NAME_LEN - len(ext)] + ext
    return name


def unique_path(directory: Path, name: str) -> Path:
    """Return ``directory/name``, adding `` (1)``, `` (2)``… if it exists."""
    candidate = directory / name
    if not candidate.exists() and not _part_path(candidate).exists():
        return candidate
    stem, ext = os.path.splitext(name)
    counter = 1
    while True:
        candidate = directory / f"{stem} ({counter}){ext}"
        if not candidate.exists() and not _part_path(candidate).exists():
            return candidate
        counter += 1


def _part_path(final: Path) -> Path:
    return final.with_name(final.name + ".part")


@dataclass
class IncomingFile:
    """Describes a file currently being (or just finished being) received."""

    name: str
    size: int
    path: Path
    done: bool = False


class FileReceiver:
    """Receives one file at a time into ``directory``.

    Data is streamed to ``<name>.part`` and only renamed to its final name
    once the byte count (and the SHA-256, when announced) match.
    """

    def __init__(self, directory: Union[str, Path]) -> None:
        self.directory = Path(directory)
        self._fh = None
        self._part: Optional[Path] = None
        self._info: Optional[IncomingFile] = None
        self._remaining = 0
        self._expected_digest: Optional[str] = None
        self._hasher = None

    @property
    def active(self) -> bool:
        return self._info is not None and not self._info.done

    def start(self, meta: dict) -> IncomingFile:
        """Begin receiving. Empty files are completed immediately."""
        self.abort()  # a new announcement replaces any unfinished transfer
        name, size, digest = self._validate(meta)

        self.directory.mkdir(parents=True, exist_ok=True)
        final = unique_path(self.directory, sanitize_filename(name))
        self._part = _part_path(final)
        self._fh = open(self._part, "wb")
        self._info = IncomingFile(name=final.name, size=size, path=final)
        self._remaining = size
        self._expected_digest = digest.lower() if digest else None
        self._hasher = hashlib.sha256()

        if size == 0:
            self._finish()
        return self._info

    def feed(self, chunk: bytes) -> Optional[IncomingFile]:
        """Write a chunk. Returns the finished file once complete.

        Chunks arriving with no active transfer are ignored (e.g. the tail of
        a transfer we already aborted).
        """
        if not self.active:
            return None
        if len(chunk) > self._remaining:
            self.abort()
            raise TransferError("Karşı taraf bildirdiğinden fazla veri gönderdi.")
        try:
            self._fh.write(chunk)
        except OSError as exc:
            self.abort()
            raise TransferError(f"Dosya yazılamadı: {exc}") from exc
        self._hasher.update(chunk)
        self._remaining -= len(chunk)
        if self._remaining == 0:
            return self._finish()
        return None

    def abort(self) -> None:
        """Drop any unfinished transfer and delete its partial file."""
        fh, part = self._fh, self._part
        self._fh = self._part = self._info = self._hasher = None
        self._remaining = 0
        self._expected_digest = None
        if fh is not None:
            try:
                fh.close()
            except OSError:
                pass
        if part is not None:
            try:
                part.unlink()
            except OSError:
                pass

    # -- internals ---------------------------------------------------------
    def _finish(self) -> IncomingFile:
        info = self._info
        fh, part = self._fh, self._part
        digest = self._hasher.hexdigest()
        expected = self._expected_digest
        self._fh = self._part = self._hasher = None
        self._expected_digest = None
        try:
            fh.close()
            if expected and digest != expected:
                raise TransferError(
                    f"'{info.name}' bozuk geldi (SHA-256 uyuşmuyor), silindi."
                )
            os.replace(part, info.path)
        except (TransferError, OSError) as exc:
            self._info = None
            try:
                part.unlink()
            except OSError:
                pass
            if isinstance(exc, TransferError):
                raise
            raise TransferError(f"Dosya kaydedilemedi: {exc}") from exc
        info.done = True
        return info

    @staticmethod
    def _validate(meta: object):
        if not isinstance(meta, dict):
            raise TransferError("Geçersiz dosya bilgisi.")
        name, size, digest = meta.get("name"), meta.get("size"), meta.get("sha256")
        if not isinstance(name, str):
            raise TransferError("Geçersiz dosya adı.")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise TransferError("Geçersiz dosya boyutu.")
        if digest is not None and not (
            isinstance(digest, str) and _SHA256_RE.match(digest)
        ):
            raise TransferError("Geçersiz SHA-256 değeri.")
        return name, size, digest


def sha256_of(path: Union[str, Path]) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def send_file(
    conn: Connection,
    path: Union[str, Path],
    progress: Optional[ProgressFn] = None,
) -> int:
    """Send ``path`` over ``conn``. Returns the number of bytes sent."""
    path = Path(path)
    if not path.is_file():
        raise TransferError(f"Dosya bulunamadı: {path}")

    size = path.stat().st_size
    meta = {"name": path.name, "size": size, "sha256": sha256_of(path)}
    conn.send(MSG_FILE_META, json.dumps(meta))

    sent = 0
    if progress:
        progress(0, size)
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            conn.send(MSG_FILE_DATA, chunk)
            sent += len(chunk)
            if progress:
                progress(sent, size)
    if sent != size:
        raise TransferError("Dosya gönderim sırasında değişti, aktarım eksik.")
    return sent
