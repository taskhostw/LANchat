import hashlib
import json
import os

import pytest

from lanchat.protocol import MSG_FILE_DATA, MSG_FILE_META
from lanchat.session import ChatSession
from lanchat.transfer import (
    FileReceiver,
    TransferError,
    sanitize_filename,
    send_file,
    unique_path,
)

from conftest import Inbox


# -- filename safety ---------------------------------------------------------
@pytest.mark.parametrize(
    "raw, expected",
    [
        ("report.pdf", "report.pdf"),
        ("..\\..\\Windows\\evil.dll", "evil.dll"),
        ("../../etc/passwd", "passwd"),
        ("C:\\Users\\x\\a.txt", "a.txt"),
        ("a<b>:c|d?.txt", "a_b__c_d_.txt"),
        ("..", "dosya"),
        ("   ", "dosya"),
        ("", "dosya"),
        ("con.txt", "_con.txt"),
        ("NUL", "_NUL"),
        ("trailing. . ", "trailing"),
        ("türkçe şğü.txt", "türkçe şğü.txt"),
    ],
)
def test_sanitize_filename(raw, expected):
    assert sanitize_filename(raw) == expected


def test_sanitize_truncates_long_names_keeping_extension():
    name = sanitize_filename("a" * 500 + ".mp4")
    assert len(name) <= 200 and name.endswith(".mp4")


def test_unique_path(tmp_path):
    (tmp_path / "a.txt").write_bytes(b"1")
    (tmp_path / "a (1).txt").write_bytes(b"1")
    assert unique_path(tmp_path, "a.txt") == tmp_path / "a (2).txt"
    assert unique_path(tmp_path, "new.txt") == tmp_path / "new.txt"


# -- FileReceiver ------------------------------------------------------------
def test_receiver_happy_path_uses_part_file(tmp_path):
    rx = FileReceiver(tmp_path)
    data = b"hello world"
    info = rx.start({"name": "x.txt", "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    assert (tmp_path / "x.txt.part").exists() and not (tmp_path / "x.txt").exists()
    assert rx.feed(data[:5]) is None
    done = rx.feed(data[5:])
    assert done is info and info.done
    assert (tmp_path / "x.txt").read_bytes() == data
    assert not (tmp_path / "x.txt.part").exists()


def test_receiver_empty_file_completes_immediately(tmp_path):
    rx = FileReceiver(tmp_path)
    info = rx.start({"name": "empty.txt", "size": 0})
    assert info.done and not rx.active
    assert (tmp_path / "empty.txt").read_bytes() == b""
    # A stray chunk must not be written anywhere.
    assert rx.feed(b"stray") is None
    assert (tmp_path / "empty.txt").read_bytes() == b""


def test_receiver_path_traversal_stays_inside_directory(tmp_path):
    inbox = tmp_path / "inbox"
    rx = FileReceiver(inbox)
    rx.start({"name": "..\\..\\pwned.txt", "size": 1})
    rx.feed(b"x")
    assert (inbox / "pwned.txt").exists()
    assert not (tmp_path / "pwned.txt").exists()
    assert not (tmp_path.parent / "pwned.txt").exists()


def test_receiver_does_not_overwrite_existing(tmp_path):
    (tmp_path / "x.txt").write_bytes(b"original")
    rx = FileReceiver(tmp_path)
    rx.start({"name": "x.txt", "size": 3})
    rx.feed(b"new")
    assert (tmp_path / "x.txt").read_bytes() == b"original"
    assert (tmp_path / "x (1).txt").read_bytes() == b"new"


def test_receiver_rejects_hash_mismatch_and_cleans_up(tmp_path):
    rx = FileReceiver(tmp_path)
    rx.start({"name": "x.bin", "size": 3, "sha256": "0" * 64})
    with pytest.raises(TransferError):
        rx.feed(b"abc")
    assert list(tmp_path.iterdir()) == []


def test_receiver_rejects_excess_data(tmp_path):
    rx = FileReceiver(tmp_path)
    rx.start({"name": "x.bin", "size": 2})
    with pytest.raises(TransferError):
        rx.feed(b"abc")
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "meta",
    [
        None,
        [],
        {},
        {"name": 5, "size": 1},
        {"name": "a", "size": -1},
        {"name": "a", "size": "1"},
        {"name": "a", "size": True},
        {"name": "a", "size": 1, "sha256": "xyz"},
    ],
)
def test_receiver_rejects_bad_metadata(tmp_path, meta):
    with pytest.raises(TransferError):
        FileReceiver(tmp_path).start(meta)


def test_new_announcement_aborts_unfinished_transfer(tmp_path):
    rx = FileReceiver(tmp_path)
    rx.start({"name": "a.bin", "size": 10})
    rx.feed(b"12345")
    rx.start({"name": "b.bin", "size": 1})
    rx.feed(b"z")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["b.bin"]


# -- end to end over real TCP ------------------------------------------------
def _make_sessions(pair, tmp_path):
    a, b = pair
    inbox_a, inbox_b = Inbox(), Inbox()
    sa = ChatSession(a, "alice", tmp_path / "alice_in", inbox_a)
    sb = ChatSession(b, "bob", tmp_path / "bob_in", inbox_b)
    sa.start()
    sb.start()
    return sa, sb, inbox_a, inbox_b


def test_end_to_end_large_binary_file(pair, tmp_path):
    sa, sb, _, inbox_b = _make_sessions(pair, tmp_path)
    src = tmp_path / "big.bin"
    src.write_bytes(os.urandom(12 * 1024 * 1024 + 7))  # not a multiple of the chunk size

    progress = []
    sent = sa.send_file(src, lambda s, t: progress.append((s, t)))

    inbox_b.wait_for("başarıyla indi")
    got = tmp_path / "bob_in" / "big.bin"
    assert sent == src.stat().st_size
    assert got.read_bytes() == src.read_bytes()
    assert progress[-1] == (sent, sent)


def test_end_to_end_empty_and_unicode_names(pair, tmp_path):
    sa, sb, _, inbox_b = _make_sessions(pair, tmp_path)
    empty = tmp_path / "boş dosya.txt"
    empty.write_bytes(b"")
    sa.send_file(empty)
    inbox_b.wait_for("boş dosya.txt")
    sa.send_chat("sonraki mesaj")
    inbox_b.wait_for("sonraki mesaj")
    assert (tmp_path / "bob_in" / "boş dosya.txt").read_bytes() == b""


def test_chat_and_files_in_both_directions(pair, tmp_path):
    sa, sb, inbox_a, inbox_b = _make_sessions(pair, tmp_path)
    (tmp_path / "a.txt").write_text("from alice")
    (tmp_path / "b.txt").write_text("from bob")
    sa.send_chat("selam")
    sb.send_chat("merhaba")
    sa.send_file(tmp_path / "a.txt")
    sb.send_file(tmp_path / "b.txt")
    sa.send_file(tmp_path / "a.txt")  # same name again must not clobber
    inbox_b.wait_for("[alice]: selam")
    inbox_a.wait_for("[bob]: merhaba")
    inbox_a.wait_for("indi: " + str(tmp_path / "alice_in" / "b.txt"))
    inbox_b.wait_for("indi: " + str(tmp_path / "bob_in" / "a (1).txt"))
    assert sorted(p.name for p in (tmp_path / "bob_in").iterdir()) == ["a (1).txt", "a.txt"]
    assert (tmp_path / "alice_in" / "b.txt").read_text() == "from bob"


def test_malicious_peer_cannot_escape_download_dir(pair, tmp_path):
    a, b = pair
    inbox = Inbox()
    victim = ChatSession(b, "victim", tmp_path / "inbox", inbox)
    victim.start()
    a.send(MSG_FILE_META, json.dumps({"name": "..\\..\\pwned.txt", "size": 4}))
    a.send(MSG_FILE_DATA, b"evil")
    inbox.wait_for("başarıyla indi")
    assert (tmp_path / "inbox" / "pwned.txt").read_bytes() == b"evil"
    assert not (tmp_path / "pwned.txt").exists()


def test_stray_chunk_and_garbage_metadata_do_not_kill_session(pair, tmp_path):
    a, b = pair
    inbox = Inbox()
    victim = ChatSession(b, "victim", tmp_path / "inbox", inbox)
    victim.start()
    a.send(MSG_FILE_DATA, b"stray")
    a.send(MSG_FILE_META, b"{not json")
    a.send(MSG_FILE_META, json.dumps({"name": "a", "size": -5}))
    a.send(1, "[x]: still alive")
    inbox.wait_for("still alive")
    assert not victim.closed.is_set()


def test_terminal_escape_sequences_are_stripped(pair, tmp_path):
    a, b = pair
    inbox = Inbox()
    ChatSession(b, "v", tmp_path, inbox).start()
    a.send(1, "[x]: \x1b[2Jboo\x07\r\nnext")
    inbox.wait_for("boo")
    msg = next(m for m in inbox.messages if "boo" in m)
    assert "\x1b" not in msg and "\x07" not in msg and "\n" not in msg


def test_disconnect_is_reported_and_closes_session(pair, tmp_path):
    a, b = pair
    inbox = Inbox()
    session = ChatSession(b, "v", tmp_path, inbox)
    session.start()
    a.close()
    inbox.wait_for("kesildi")
    assert session.closed.wait(5)


def test_peer_dropping_mid_transfer_leaves_no_partial_file(pair, tmp_path):
    a, b = pair
    inbox = Inbox()
    session = ChatSession(b, "v", tmp_path / "inbox", inbox)
    session.start()
    a.send(MSG_FILE_META, json.dumps({"name": "half.bin", "size": 1000}))
    a.send(MSG_FILE_DATA, b"x" * 500)
    inbox.wait_for("Dosya geliyor")
    a.close()
    assert session.closed.wait(5)
    session.join(5)
    assert list((tmp_path / "inbox").iterdir()) == []


def test_send_file_missing_path(pair, tmp_path):
    a, _ = pair
    with pytest.raises(TransferError):
        send_file(a, tmp_path / "nope.bin")
