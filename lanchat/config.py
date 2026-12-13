"""Persistent user settings, stored per user (not in the working directory)."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional

from lanchat.protocol import DEFAULT_PORT


def default_download_dir() -> str:
    return str(Path.home() / "Downloads" / "LANChat")


def config_path() -> Path:
    """``$LANCHAT_CONFIG`` if set, otherwise the platform's per-user config dir."""
    override = os.environ.get("LANCHAT_CONFIG")
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "LANChat" / "config.json"


@dataclass
class Config:
    nickname: str = "Kullanici"
    target_ip: str = "192.168.1.1"
    port: int = DEFAULT_PORT
    download_dir: str = field(default_factory=default_download_dir)

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "Config":
        """Load settings; a missing or damaged file yields the defaults."""
        path = path or config_path()
        cfg = cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cfg
        if not isinstance(data, dict):
            return cfg
        for key in ("nickname", "target_ip", "download_dir"):
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                setattr(cfg, key, value.strip())
        port = data.get("port")
        if isinstance(port, int) and not isinstance(port, bool) and 1 <= port <= 65535:
            cfg.port = port
        return cfg

    def save(self, path: Optional[Path] = None) -> None:
        """Write settings atomically so a crash never leaves a half-file."""
        path = path or config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(asdict(self), f, indent=4, ensure_ascii=False)
            os.replace(tmp, path)
        except OSError:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
