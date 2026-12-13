<p align="center">
  <img src="docs/assets/thumbnail.png" alt="LAN Chat: peer-to-peer terminal chat with verified file transfer" width="100%">
</p>

<p align="center">
  <a href="https://github.com/taskhostw/LANchat/actions/workflows/ci.yml"><img src="https://github.com/taskhostw/LANchat/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/taskhostw/LANchat/releases/latest"><img src="https://img.shields.io/github/v/release/taskhostw/LANchat?color=2dd4bf" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-818cf8" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/dependencies-none-4ade80" alt="No dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="MIT license"></a>
</p>

<p align="center">
  <b>Talk to a machine on your network and send it files: no server, no accounts, no packages to install.</b><br>
  One side listens, the other connects. Every file is checked with SHA-256 before it is saved.
</p>

<p align="center">
  <a href="#features">Features</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#security">Security</a> ·
  <a href="README.tr.md">🇹🇷 Türkçe</a>
</p>

---

<a id="features"></a>

## ✨ Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>💬 Direct 1-to-1 chat</h3>
      Plain TCP between two machines on the LAN. Nothing in the middle, nothing to sign up for.
    </td>
    <td width="50%" valign="top">
      <h3>📁 Two-way file transfer</h3>
      Pick a file with a native dialog (<code>/dosya</code>) or pass a path. Files of any size stream in 64 KiB chunks, so memory stays flat.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>✅ Verified delivery</h3>
      Each file carries a SHA-256 digest. A corrupted or truncated file is rejected and never reaches your folder.
    </td>
    <td valign="top">
      <h3>🛡️ Safe by construction</h3>
      Incoming names are sanitised (no path traversal, no Windows reserved names), existing files are never overwritten, and data lands in a <code>.part</code> file first.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>🧼 Terminal-safe</h3>
      Control characters in peer messages are stripped, so a peer cannot inject escape sequences into your terminal.
    </td>
    <td valign="top">
      <h3>📦 Zero dependencies</h3>
      Pure Python standard library (<code>tkinter</code> is only used for the optional file dialog). Or grab the single <code>.exe</code>.
    </td>
  </tr>
</table>

<a id="screenshots"></a>

## 🖼️ Screenshots

<p align="center">
  <img src="docs/assets/chat.png" alt="Two terminals: mehmet (server) and ayse (client) chatting and transferring rapor.pdf" width="100%">
  <br>
  <sub>Chat and file transfer between two machines: server on the left, client on the right.</sub>
</p>

<p align="center">
  <img src="docs/assets/menu.png" alt="LAN Chat main menu and connecting to the server" width="62%">
  <br>
  <sub>The main menu: be the server, be the client, or edit your settings.</sub>
</p>

> The screenshots are rendered from the real output of two running instances; names, addresses and paths are sample values.
> The interface language is Turkish.

<a id="quick-start"></a>

## 🚀 Quick start

### Option A: Windows executable

Download **`lanchat.exe`** from the [latest release](https://github.com/taskhostw/LANchat/releases/latest) and run it. No Python needed.

### Option B: From source

Requires Python 3.10 or newer.

```bash
git clone https://github.com/taskhostw/LANchat.git
cd LANchat
python -m lanchat
```

On Windows you can also double-click `run.bat`.

### Connect two computers

1. On computer **A** choose **`1. Sunucu Ol`** (be the server). It prints its address, e.g. `192.168.1.20:54321`.
2. On computer **B** choose **`3. Ayarları Düzenle`**, enter A's IP address once, then choose **`2. İstemci Ol`** (be the client).
3. Chat. Type `/dosya` to send a file.

Both machines must be on the same network and the server's firewall must allow the port
(Windows asks the first time; allow it for *private* networks).

## ⌨️ Commands

| Command          | What it does                              |
| ---------------- | ----------------------------------------- |
| `/dosya`         | Open a file picker and send the file      |
| `/dosya <path>`  | Send the given file                       |
| `/yardim`        | Show the command list                     |
| `exit`           | Leave the chat and return to the menu     |

Received files are saved to `~/Downloads/LANChat` by default (change it in **Ayarları Düzenle**).

## ⚙️ Configuration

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

<a id="how-it-works"></a>

## 🔧 How it works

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

### Project structure

```text
LANchat/
├── lanchat/
│   ├── __main__.py   # python -m lanchat entry point
│   ├── cli.py        # menu, prompt loop, file dialog (the only UI code)
│   ├── session.py    # ChatSession: receiver thread, dispatch, send helpers
│   ├── transfer.py   # filename safety, FileReceiver, send_file
│   ├── protocol.py   # packet framing and the thread-safe Connection
│   ├── network.py    # listen / connect / local IP discovery
│   └── config.py     # per-user settings
├── tests/            # pytest suite (real loopback TCP, large files, hostile peers)
├── docs/assets/      # README images (and their HTML sources)
├── scripts/          # build_exe.ps1 (PyInstaller)
├── .github/workflows # CI and release automation
├── run.bat           # Windows launcher
└── pyproject.toml
```

Dependencies point one way: `cli → session → transfer → protocol`, with `network` and `config` as leaves.
Only `cli.py` prints or reads input, so the rest is easy to test and reuse.

## 🧪 Development

```bash
pip install pytest
python -m pytest
```

The suite runs real loopback TCP connections: multi-megabyte transfers, empty files, Unicode names,
hostile file names, truncated packets and peers that disconnect mid-transfer.

Build a standalone Windows executable:

```powershell
powershell -File scripts/build_exe.ps1   # -> dist/lanchat.exe
```

Pushing a tag such as `v3.1.0` makes GitHub Actions run the tests, build `lanchat.exe` and publish it as a release.

<a id="security"></a>

## 🔒 Security notes

LAN Chat is designed for **trusted local networks**.

- Traffic is **not encrypted** and peers are **not authenticated**: anyone who can reach the port can connect
  while the server is waiting, and anyone on the path can read the traffic. Do not use it over the internet or
  on untrusted Wi-Fi. For remote use, put it inside a VPN or an SSH tunnel.
- Incoming files are accepted automatically. They are confined to the download folder and never overwrite existing
  files, but they do use disk space; only connect to people you trust.
- One peer at a time; IPv4 only.

## 🩺 Troubleshooting

| Symptom | Fix |
| ------- | --- |
| `BAĞLANTI HATASI` / timeout | Check the IP, make sure the other side already chose *Sunucu Ol*, and allow the app through the firewall. |
| Address already in use | Another instance is still listening on that port; close it or change `port` in the config. |
| File dialog does not appear | Use `/dosya <path>` instead (the app also falls back to asking for a path). |
| Weird characters on Windows | Use Windows Terminal, or run `chcp 65001` in `cmd`. |

## 📄 License

[MIT](LICENSE)

## 👤 Author

**Behçet Akbulut**, AI operator and full-stack developer.

- Project page: [behcet.tr/en/projects/lanchat](https://behcet.tr/en/projects/lanchat)
- Website: [behcet.tr](https://behcet.tr)
- LinkedIn: [linkedin.com/in/behcet-akbulut](https://www.linkedin.com/in/behcet-akbulut)
- GitHub: [github.com/taskhostw](https://github.com/taskhostw)
