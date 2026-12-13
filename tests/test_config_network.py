import json
import threading

from lanchat.config import Config
from lanchat.network import connect_to, get_local_ip, wait_for_peer
from lanchat.protocol import MSG_CHAT, Connection

from conftest import free_port


def test_config_roundtrip(tmp_path):
    path = tmp_path / "sub" / "config.json"
    cfg = Config(nickname="Zeynep", target_ip="10.0.0.5", port=4000, download_dir="D:/in")
    cfg.save(path)
    loaded = Config.load(path)
    assert loaded == cfg


def test_config_missing_file_gives_defaults(tmp_path):
    assert Config.load(tmp_path / "nope.json") == Config()


def test_config_corrupt_or_wrong_types_fall_back(tmp_path):
    path = tmp_path / "c.json"
    path.write_text("{ not json", encoding="utf-8")
    assert Config.load(path) == Config()
    path.write_text(json.dumps({"nickname": 5, "port": 99999, "target_ip": "  "}), encoding="utf-8")
    assert Config.load(path) == Config()
    path.write_text("[1, 2]", encoding="utf-8")
    assert Config.load(path) == Config()


def test_config_ignores_legacy_and_unknown_keys(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"nickname": "ali", "last_ip": "1.2.3.4", "x": 1}), encoding="utf-8")
    cfg = Config.load(path)
    assert cfg.nickname == "ali" and cfg.target_ip == Config().target_ip


def test_get_local_ip_is_an_ipv4_string():
    parts = get_local_ip().split(".")
    assert len(parts) == 4 and all(p.isdigit() for p in parts)


def test_server_and_client_connect_over_loopback():
    port = free_port()
    result = {}

    def serve():
        sock, addr = wait_for_peer(port, poll=0.1)
        result["conn"] = Connection(sock)
        result["addr"] = addr

    t = threading.Thread(target=serve, daemon=True)
    t.start()

    client = None
    for _ in range(50):  # the server needs a moment to start listening
        try:
            client = connect_to("127.0.0.1", port, timeout=1)
            break
        except OSError:
            threading.Event().wait(0.1)
    assert client is not None
    t.join(5)

    c = Connection(client)
    c.send(MSG_CHAT, "ping")
    assert result["conn"].recv() == (MSG_CHAT, b"ping")
    assert result["addr"][0] == "127.0.0.1"
    c.close()
    result["conn"].close()
