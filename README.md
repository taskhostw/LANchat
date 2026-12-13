# LAN Chat

[![CI](https://github.com/taskhostw/lan-chat/actions/workflows/ci.yml/badge.svg)](https://github.com/taskhostw/lan-chat/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A tiny peer-to-peer terminal chat for your local network with **verified file transfer**.
No server, no accounts, no third-party packages — one side listens, the other connects, and you talk.

> 🇹🇷 Türkçe dokümantasyon: [README.tr.md](README.tr.md)

## Features

- **Direct 1-to-1 chat** over TCP on the LAN (default port `54321`).
- **File transfer in both directions** with a native file picker (`/dosya`) or a path (`/dosya C:\path\file.zip`).
- **Integrity checked** — every file carries a SHA-256 digest; a corrupted or truncated file is rejected and never saved.
- **Safe by construction** — incoming file names are sanitised (no path traversal, no Windows reserved names),
  existing files are never overwritten (`file (1).ext`), and data lands in a `.part` file first.
- **Terminal-safe** — control characters in peer messages are stripped, so a peer cannot inject escape sequences.
- **Large files** stream in 64 KiB chunks; memory use stays flat regardless of file size.
- **Zero dependencies** — pure standard library (`tkinter` is only used for the optional file dialog).
- Settings are stored per user, outside the project folder.

## Quick start

### Option A — Windows executable

Download `lanchat.exe` from the [Releases](../../releases) page and run it. No Python needed.

### Option B — From source

Requires Python 3.9+.

```bash
git clone https://github.com/taskhostw/lan-chat.git
cd lan-chat
python -m lanchat
```

On Windows you can also double-click `run.bat`.

### Connecting two computers

1. On computer **A** choose **`1. Sunucu Ol`** (be the server). It shows its address, e.g. `192.168.1.20:54321`.
2. On computer **B** choose **`3. Ayarları Düzenle`**, enter A's IP address once, then choose **`2. İstemci Ol`** (be the client).
3. Chat. Type `/dosya` to send a file.

Both machines must be on the same network, and the server's firewall must allow the port
(Windows will ask the first time — allow it for *private* networks).

```text
=== LAN CHAT ===
Mevcut Nick : ayse
Hedef IP    : 192.168.1.20
Port        : 54321
----------------------------
1. Sunucu Ol (Bağlantı Bekle)
2. İstemci Ol (Bağlan)
3. Ayarları Düzenle
4. Çıkış
Seçim: 2

[İSTEMCİ] 192.168.1.20:54321 adresine bağlanılıyor...
[✓] Bağlandı!

--- SOHBET BAŞLADI (ayse) ---
Siz > merhaba!
[mehmet]: selam, dosyayı gönder
Siz > /dosya
Transfer: %100
[SİSTEM] 'rapor.pdf' gönderildi!
```

> The interface is in Turkish.

## Commands

| Command          | What it does                              |
| ---------------- | ----------------------------------------- |
| `/dosya`         | Open a file picker and send the file      |
| `/dosya <path>`  | Send the given file                       |
| `/yardim`        | Show the command list                     |
| `exit`           | Leave the chat and return to the menu     |

Received files are saved to `~/Downloads/LANChat` by default (change it in **Ayarları Düzenle**).

## Configuration

Settings live in a JSON file in your user profile:

| Platform      | Location                                  |
| ------------- | ----------------------------------------- |
| Windows       | `%APPDATA%\LANChat\config.json`           |
| Linux / macOS | `~/.config/LANChat/config.json`           |

Override the location with the `LANCHAT_CONFIG` environment variable.

```json
{
    "nickname": "ayse",
    "target_ip": "192.168.1.20",
    "port": 54321,
    "download_dir": "C:\\Users\\ayse\\Downloads\\LANChat"
}
```

## How it works

```mermaid
sequenceDiagram
    participant S as Sender
    participant R as Receiver
    S->>S: SHA-256 of file
    S->>R: FILE_META {name, size, sha256}
    R->>R: sanitise name, open name.part
    loop 64 KiB chunks
        S->>R: FILE_DATA bytes
        R->>R: write + update hash
    end
    R->>R: size and SHA-256 match? rename .part to final name
```

Everything travels over one TCP stream as length-prefixed packets:

```text
[ TYPE : 1 byte ][ LENGTH : 4 bytes, big-endian ][ PAYLOAD : LENGTH bytes ]
```

| Type | Name        | Payload                                   |
| ---- | ----------- | ----------------------------------------- |
| 1    | `CHAT`      | UTF-8 text                                |
| 2    | `FILE_META` | JSON `{"name", "size", "sha256"}`         |
| 3    | `FILE_DATA` | raw bytes of one chunk                    |

Packet sizes are capped (64 KiB for text/metadata, 1 MiB for chunks) so a misbehaving peer cannot make the
receiver allocate unbounded memory. `sha256` is optional on the wire, which keeps the protocol compatible
with earlier versions of this app.

## Project structure

```text
lan-chat/
├── lanchat/
│   ├── __main__.py   # python -m lanchat entry point
│   ├── cli.py        # menu, prompt loop, file dialog (the only UI code)
│   ├── session.py    # ChatSession: receiver thread, dispatch, send helpers
│   ├── transfer.py   # filename safety, FileReceiver, send_file
│   ├── protocol.py   # packet framing and the thread-safe Connection
│   ├── network.py    # listen / connect / local IP discovery
│   └── config.py     # per-user settings
├── tests/            # pytest suite (real loopback TCP, large files, hostile peers)
├── scripts/          # build_exe.ps1 (PyInstaller)
├── .github/workflows # CI and release automation
├── run.bat           # Windows launcher
└── pyproject.toml
```

Dependencies point one way: `cli → session → transfer → protocol`, with `network` and `config` as leaves.
Only `cli.py` prints or reads input, so the rest is easy to test and reuse.

## Development

```bash
pip install pytest
python -m pytest
```

Build a standalone Windows executable:

```powershell
powershell -File scripts/build_exe.ps1   # -> dist/lanchat.exe
```

Pushing a tag such as `v3.1.0` makes GitHub Actions run the tests, build `lanchat.exe` and publish it as a release.

## Security notes

LAN Chat is designed for **trusted local networks**.

- Traffic is **not encrypted** and peers are **not authenticated**: anyone who can reach the port can connect
  while the server is waiting, and anyone on the path can read the traffic. Do not use it over the internet or
  on untrusted Wi-Fi. For remote use, put it inside a VPN or an SSH tunnel.
- Incoming files are accepted automatically. They are confined to the download folder and never overwrite existing
  files, but they do use disk space — only connect to people you trust.
- One peer at a time; IPv4 only.

## Troubleshooting

| Symptom | Fix |
| ------- | --- |
| `BAĞLANTI HATASI` / timeout | Check the IP, make sure the other side already chose *Sunucu Ol*, and allow the app through the firewall. |
| Address already in use | Another instance is still listening on that port; close it or change `port` in the config. |
| File dialog does not appear | Use `/dosya <path>` instead (the app also falls back to asking for a path). |
| Weird characters on Windows | Use Windows Terminal, or run `chcp 65001` in `cmd`. |

## License

[MIT](LICENSE)
