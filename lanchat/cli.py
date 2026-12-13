"""Interactive terminal front-end."""

from __future__ import annotations

import argparse
import os
import sys
import threading
import time
from typing import Optional

from lanchat import __version__
from lanchat.config import Config
from lanchat.network import connect_to, get_local_ip, wait_for_peer
from lanchat.protocol import Connection, ProtocolError
from lanchat.session import ChatSession
from lanchat.transfer import TransferError

PROMPT = "Siz > "
_print_lock = threading.Lock()


def notify(text: str) -> None:
    """Print an incoming event without wrecking the user's prompt line."""
    with _print_lock:
        print(f"\r\n{text}\n{PROMPT}", end="", flush=True)


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def pick_file() -> str:
    """Ask for a file with a native dialog, falling back to typing a path."""
    try:
        from tkinter import Tk, filedialog

        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            return filedialog.askopenfilename(title="Gönderilecek Dosyayı Seçin")
        finally:
            root.destroy()
    except Exception:
        return input("Dosya yolu: ").strip().strip('"')


def make_progress():
    last = -1

    def progress(sent: int, total: int) -> None:
        nonlocal last
        percent = 100 if total == 0 else int(sent * 100 / total)
        if percent != last:
            last = percent
            sys.stdout.write(f"\rTransfer: %{percent}")
            sys.stdout.flush()

    return progress


def send_file_command(session: ChatSession, arg: str) -> bool:
    """Handle ``/dosya``. Returns False if the connection is unusable."""
    path = arg.strip().strip('"') or pick_file()
    if not path:
        print("[!] Dosya seçilmedi.")
        return True
    name = os.path.basename(path)
    print(f"[SİSTEM] '{name}' gönderime hazırlanıyor (SHA-256 hesaplanıyor)...")
    try:
        session.send_file(path, make_progress())
    except TransferError as exc:
        print(f"\n[HATA] {exc}")
        return not session.closed.is_set()
    except (OSError, ProtocolError) as exc:
        print(f"\n[HATA] Bağlantı hatası (gönderim): {exc}")
        return False
    print(f"\n[SİSTEM] '{name}' gönderildi!")
    return True


HELP = (
    "Komutlar:\n"
    "  /dosya           dosya seç ve gönder\n"
    "  /dosya <yol>     verilen dosyayı gönder\n"
    "  /yardim          bu yardımı göster\n"
    "  exit             sohbetten çık"
)


def chat_loop(session: ChatSession) -> None:
    print(f"\n--- SOHBET BAŞLADI ({session.nickname}) ---")
    print("'/dosya' ile dosya gönderebilir, '/yardim' ile komutları görebilirsiniz. 'exit' ile çıkın.\n")
    try:
        while not session.closed.is_set():
            try:
                line = input(PROMPT)
            except (EOFError, KeyboardInterrupt):
                break
            if session.closed.is_set():
                break
            text = line.strip()
            if not text:
                continue
            command = text.lower()
            if command in ("exit", "/exit"):
                break
            if command in ("/yardim", "/help"):
                print(HELP)
            elif command == "/dosya" or command.startswith("/dosya "):
                if not send_file_command(session, text[len("/dosya"):]):
                    break
            else:
                try:
                    session.send_chat(text)
                except (OSError, ProtocolError) as exc:
                    print(f"[HATA] Bağlantı hatası (gönderim): {exc}")
                    break
    finally:
        session.close()
        session.join(1.0)
    print("\n[SİSTEM] Sohbet kapatıldı.")


def run_server(cfg: Config) -> None:
    print(f"\n[SUNUCU] {get_local_ip()}:{cfg.port} dinleniyor... (iptal: Ctrl+C)")
    try:
        sock, addr = wait_for_peer(cfg.port)
    except OSError as exc:
        print(f"HATA: {exc}")
        input("Devam etmek için Enter...")
        return
    print(f"[✓] {addr[0]} bağlandı!")
    start_session(sock, cfg)


def run_client(cfg: Config) -> None:
    print(f"\n[İSTEMCİ] {cfg.target_ip}:{cfg.port} adresine bağlanılıyor...")
    try:
        sock = connect_to(cfg.target_ip, cfg.port)
    except OSError as exc:
        print(f"BAĞLANTI HATASI: {exc}")
        print("1. IP adresini kontrol et.")
        print("2. Sunucunun '1'e basıp beklemede olduğundan emin ol.")
        print("3. Güvenlik Duvarını kontrol et.")
        input("Devam etmek için Enter...")
        return
    print("[✓] Bağlandı!")
    start_session(sock, cfg)


def start_session(sock, cfg: Config) -> None:
    session = ChatSession(Connection(sock), cfg.nickname, cfg.download_dir, notify)
    print(f"[SİSTEM] Gelen dosyalar: {cfg.download_dir}")
    session.start()
    chat_loop(session)


def edit_settings(cfg: Config) -> None:
    nick = input(f"Yeni Nick ({cfg.nickname}): ").strip()
    ip = input(f"Yeni Hedef IP ({cfg.target_ip}): ").strip()
    folder = input(f"Gelen dosyalar klasörü ({cfg.download_dir}): ").strip().strip('"')
    if nick:
        cfg.nickname = nick
    if ip:
        cfg.target_ip = ip
    if folder:
        cfg.download_dir = folder
    try:
        cfg.save()
        print("[✓] Kaydedildi.")
    except OSError as exc:
        print(f"[HATA] Ayarlar kaydedilemedi: {exc}")
    time.sleep(1)


def menu(cfg: Config) -> None:
    clear_screen()
    while True:
        print("\n=== LAN CHAT ===")
        print(f"Mevcut Nick : {cfg.nickname}")
        print(f"Hedef IP    : {cfg.target_ip}")
        print(f"Port        : {cfg.port}")
        print("----------------------------")
        print("1. Sunucu Ol (Bağlantı Bekle)")
        print("2. İstemci Ol (Bağlan)")
        print("3. Ayarları Düzenle")
        print("4. Çıkış")

        try:
            choice = input("Seçim: ").strip()
        except (EOFError, KeyboardInterrupt):
            return

        try:
            if choice == "1":
                run_server(cfg)
            elif choice == "2":
                run_client(cfg)
            elif choice == "3":
                edit_settings(cfg)
                clear_screen()
            elif choice == "4":
                return
            else:
                print("[!] Geçersiz seçim.")
        except KeyboardInterrupt:
            print("\n[SİSTEM] İptal edildi.")


def main(argv: Optional[list] = None) -> None:
    parser = argparse.ArgumentParser(
        prog="lanchat", description="Terminal tabanlı LAN sohbeti ve dosya aktarımı."
    )
    parser.add_argument("--version", action="version", version=f"lanchat {__version__}")
    parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    menu(Config.load())


if __name__ == "__main__":
    main()
