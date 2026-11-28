"""The fixes from the code review of 2026-11-28 (cards 116-163), one test or more per card, named by its number.

Nothing here leaves the PC: local servers on 127.0.0.1, tmp_path, stand-in engines and probers."""
import http.server
import os
import threading
import time

import pytest

from accipio.core import aria2, probe
from accipio.core.store import ACTIVE, COMPLETE, ERROR, PROBING
from tests.test_queue import FakeEngine, FakeProber, TUE_1014, under, world  # noqa: F401  (world is a fixture)

ARIA2C = aria2.find_aria2c()
needs_aria2 = pytest.mark.skipif(ARIA2C is None, reason="no aria2c (run python tools/fetch_engines.py)")


# ---- two local "sites": one redirects to the other under another host name -------------------------------

class _Seen(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _answer(self):
        self.server.seen.append({"path": self.path, "cookie": self.headers.get("Cookie"),
                                 "authorization": self.headers.get("Authorization")})
        target = self.server.redirect_to
        if target and self.path.startswith("/dl"):
            self.send_response(302)
            self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = b"hello"
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    do_GET = _answer
    do_HEAD = _answer


@pytest.fixture
def two_sites():
    """``a`` (http://127.0.0.1:port/dl) redirects to ``b`` under the name localhost: another host for a browser."""
    servers = []
    for _ in range(2):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Seen)
        server.daemon_threads = True
        server.seen, server.redirect_to = [], ""
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
    a, b = servers
    a.redirect_to = f"http://localhost:{b.server_address[1]}/f.bin"
    yield a, b, f"http://127.0.0.1:{a.server_address[1]}/dl"
    for server in servers:
        server.shutdown()
        server.server_close()


# ---- 116: aria2 never follows a .torrent or .metalink, no DHT --------------------------------------------

def test_116_aria2_is_told_not_to_follow_torrents_or_metalinks(tmp_path):
    line = aria2.Aria2("aria2c", str(tmp_path / "s.txt"), ipv6=False).command_line()
    for flag in ("--follow-torrent=false", "--follow-metalink=false", "--enable-dht=false", "--enable-dht6=false",
                 "--enable-peer-exchange=false", "--bt-enable-lpd=false"):
        assert flag in line


@needs_aria2
def test_116_the_running_aria2_has_following_and_dht_off(tmp_path):
    engine = aria2.Aria2(ARIA2C, str(tmp_path / "state" / "session.txt")).start()
    try:
        options = engine.call("getGlobalOption")
    finally:
        engine.kill()
    assert options["follow-torrent"] == "false" and options["follow-metalink"] == "false"
    assert options["enable-dht"] == "false" and options["enable-dht6"] == "false"
    assert options["enable-peer-exchange"] == "false" and options["bt-enable-lpd"] == "false"


# ---- 117: the site's cookies never go to the host a redirect leads to ------------------------------------

@pytest.mark.parametrize("first, second, same", [
    ("https://a.example/x", "https://a.example/y", True),
    ("http://a.example/x", "https://a.example/y", True),           # up to https: a browser keeps them
    ("https://a.example/x", "http://a.example/y", False),          # down to http: no
    ("https://a.example/x", "https://b.example/y", False),
    ("https://a.example/x", "https://cdn.a.example/y", False),
    ("https://a.example/x", "https://a.example:443/y", True),
    ("http://a.example:8080/x", "http://a.example:9090/y", False),
    ("https://A.example/x", "https://a.EXAMPLE/y", True),
])
def test_117_same_site(first, second, same):
    assert probe.same_site(first, second) is same


def test_117_the_probe_drops_cookies_on_a_redirect_to_another_host(two_sites):
    a, b, url = two_sites
    found = probe.probe(url, headers={"Cookie": "session=SECRET", "Authorization": "Basic eDp5",
                                      "Referer": "https://page.example/"})
    assert found.url.startswith("http://localhost:")
    assert a.seen[0]["cookie"] == "session=SECRET"
    assert b.seen and all(s["cookie"] is None and s["authorization"] is None for s in b.seen)


def test_117_the_probe_keeps_cookies_on_the_same_host(web):
    seen = probe.probe(web + "/redirect", headers={"Cookie": "a=1"})
    assert seen.filename == "real.zip"


def test_117_aria2_gets_the_end_address_without_cookies_when_the_link_goes_elsewhere(world):
    q, engine, prober, base, _ = world
    prober.answers["https://site.example/get?id=1"] = probe.Probe("https://cdn.example/Dune.epub", "Dune.epub",
                                                                  "application/epub+zip", 2000, True)
    row = q.store.get(q.add("https://site.example/get?id=1", headers={"Cookie": "s=1", "Referer": "https://site.example/"}))
    job = engine.jobs[row.gid]
    assert job["url"] == "https://cdn.example/Dune.epub"
    assert job["headers"] == ["Referer: https://site.example/"]


def test_117_aria2_keeps_link_and_cookies_on_the_same_site(world):
    q, engine, prober, base, _ = world
    prober.answers["https://site.example/get?id=1"] = probe.Probe("https://site.example/files/Dune.epub", "Dune.epub",
                                                                  "application/epub+zip", 2000, True)
    row = q.store.get(q.add("https://site.example/get?id=1", headers={"Cookie": "s=1"}))
    job = engine.jobs[row.gid]
    assert job["url"] == "https://site.example/get?id=1" and job["headers"] == ["Cookie: s=1"]


def test_117_retry_looks_again_before_aria2_gets_the_cookies(world):
    q, engine, prober, base, _ = world
    prober.answers["https://site.example/get?id=1"] = probe.Probe("https://cdn.example/Dune.epub", "Dune.epub",
                                                                  "application/epub+zip", 2000, True)
    row = q.store.get(q.add("https://site.example/get?id=1", headers={"Cookie": "s=1"}))
    engine.fail(row.gid, "1", "network")
    q.refresh()
    assert q.store.get(row.id).state == ERROR
    q.retry(row.id)
    row = q.store.get(row.id)
    assert row.state == ACTIVE
    job = engine.jobs[row.gid]
    assert job["url"] == "https://cdn.example/Dune.epub" and job["headers"] == []


@needs_aria2
def test_117_end_to_end_no_cookie_reaches_the_other_host(tmp_path, two_sites):
    from accipio.core.queue import Queue
    from accipio.core.store import Store
    from tests import samples
    a, b, url = two_sites
    engine = aria2.Aria2(ARIA2C, str(tmp_path / "state" / "session.txt"), ipv6=False).start()
    try:
        q = Queue(Store(str(tmp_path / "state" / "queue.db")), engine, samples.sorting_rules,
                  str(tmp_path / "Downloads"), library_set=samples.sorting_library)
        row_id = q.add(url, headers={"Cookie": "session=SECRET"})
        deadline = time.monotonic() + 20
        while q.store.get(row_id).state in (ACTIVE, PROBING) and time.monotonic() < deadline:
            q.refresh()
            time.sleep(0.05)
        assert q.store.get(row_id).state == COMPLETE
    finally:
        engine.kill()
    assert b.seen and all(s["cookie"] is None for s in b.seen)


# ---- 120: never the user's own aria2.conf -----------------------------------------------------------------

def test_120_aria2_does_not_read_the_users_aria2_conf(tmp_path):
    engine = aria2.Aria2("aria2c", str(tmp_path / "s.txt"), ipv6=False)
    engine.secret_in_file = False
    assert "--no-conf=true" in engine.command_line()


def test_120_off_windows_the_secret_is_in_a_private_file_not_on_the_command_line(tmp_path):
    engine = aria2.Aria2("aria2c", str(tmp_path / "s.txt"), ipv6=False)
    engine.secret = "abc123"
    engine.secret_file = engine._write_secret_file()
    line = engine.command_line()
    assert f"--conf-path={engine.secret_file}" in line and "--no-conf=true" not in line
    assert not any(a.startswith("--rpc-secret") for a in line)
    with open(engine.secret_file, encoding="ascii") as conf:
        assert conf.read() == "rpc-secret=abc123\n"
    if os.name != "nt":
        assert os.stat(engine.secret_file).st_mode & 0o077 == 0


# ---- 132: a server that answers oddly fails the row, never "checking" for ever ---------------------------

def test_132_a_link_that_cannot_be_checked_is_a_probe_error():
    with pytest.raises(probe.ProbeError):
        probe.probe("http://[::1/x")


def test_132_a_reply_that_is_not_http_is_a_probe_error():
    import socket
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)

    def answer():
        conn, _ = listener.accept()
        conn.recv(4096)
        conn.sendall(b"this is not http\r\n\r\n")
        conn.close()
    threading.Thread(target=answer, daemon=True).start()
    try:
        with pytest.raises(probe.ProbeError):
            probe.probe(f"http://127.0.0.1:{listener.getsockname()[1]}/x", timeout=5)
    finally:
        listener.close()


def test_132_any_other_failure_in_the_check_is_an_error_row(world):
    q, engine, prober, base, _ = world

    def broken(url, headers=None):
        raise KeyError("odd")
    q.prober = broken
    row = q.store.get(q.add("https://x.org/a.zip"))
    assert row.state == ERROR and "could not be checked" in row.error
