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

    def handle(self):
        try:
            super().handle()
        except ConnectionError:
            pass                                 # aria2 hung up after the redirect: not a test failure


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


# ---- 125, 126, 135: settings and rules files that cannot be read ------------------------------------------

@pytest.fixture
def nothing_held():
    from accipio.core import settings
    settings.HELD.clear()
    yield settings
    settings.HELD.clear()


def _locked_open(monkeypatch, settings, ending):
    """open() refuses to read a file whose name ends so, as when a scanner holds it."""
    real_open = open

    def locked(path, *args, **kwargs):
        mode = args[0] if args else kwargs.get("mode", "r")
        if str(path).endswith(ending) and "r" in mode:
            raise PermissionError(13, "held by a scanner")
        return real_open(path, *args, **kwargs)
    monkeypatch.setattr("builtins.open", locked)
    monkeypatch.setattr(settings, "RETRY_PAUSE", 0)


def test_125_a_rules_file_that_cannot_be_opened_is_left_alone_and_never_saved_over(tmp_path, monkeypatch, nothing_held):
    from accipio.core import rules
    settings = nothing_held
    folder = str(tmp_path)
    settings.save_rules(folder, [rules.Rule("Mine")], rules.default_library())
    good = (tmp_path / "rules.json").read_text(encoding="utf-8")
    _locked_open(monkeypatch, settings, "rules.json")
    assert settings.load_rules(folder) == []
    monkeypatch.undo()
    assert settings.save_rules(folder, [], rules.default_library()) is False
    assert (tmp_path / "rules.json").read_text(encoding="utf-8") == good
    assert not list(tmp_path.glob("rules.json.broken*"))


def test_125_a_damaged_rules_file_is_set_aside_under_a_name_of_its_own(tmp_path, nothing_held):
    settings = nothing_held
    (tmp_path / "rules.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "rules.json.broken").write_text("older", encoding="utf-8")
    assert settings.load_rules(str(tmp_path)) == []
    aside = list(tmp_path.glob("rules.json.broken-*"))
    assert len(aside) == 1 and aside[0].read_text(encoding="utf-8") == "{not json"
    assert (tmp_path / "rules.json.broken").read_text(encoding="utf-8") == "older"


def test_126_a_damaged_settings_file_is_set_aside_and_a_locked_one_never_overwritten(tmp_path, monkeypatch,
                                                                                       nothing_held):
    settings = nothing_held
    (tmp_path / "settings.json").write_text("[1, 2]", encoding="utf-8")
    assert settings.load_settings(str(tmp_path)) == settings.Settings()
    assert len(list(tmp_path.glob("settings.json.broken-*"))) == 1
    settings.save_settings(str(tmp_path), settings.Settings(base_folder=str(tmp_path / "D")))
    good = (tmp_path / "settings.json").read_text(encoding="utf-8")
    _locked_open(monkeypatch, settings, "settings.json")
    settings.load_settings(str(tmp_path))
    monkeypatch.undo()
    assert settings.save_settings(str(tmp_path), settings.Settings()) is False
    assert (tmp_path / "settings.json").read_text(encoding="utf-8") == good


@pytest.mark.parametrize("text", ['{"rules": ["x"]}', '["x"]', '{"rules": [], "folders": ["x"]}',
                                  '{"rules": [{"name": "a", "conditions": ["x"]}]}'])
def test_135_a_rules_file_of_the_wrong_shape_is_set_aside_not_a_crash(tmp_path, text, nothing_held):
    settings = nothing_held
    (tmp_path / "rules.json").write_text(text, encoding="utf-8")
    assert settings.load_library(str(tmp_path)) is not None
    assert settings.load_rules(str(tmp_path)) == []
    assert len(list(tmp_path.glob("rules.json.broken-*"))) == 1


def test_135_importing_a_file_of_the_wrong_shape_says_so(tmp_path):
    from accipio.core import settings
    path = tmp_path / "theirs.json"
    path.write_text('{"rules": ["x"]}', encoding="utf-8")
    with pytest.raises(ValueError):
        settings.import_rules(str(path))


# ---- 130, 138: patterns that cannot be read never stop a download -----------------------------------------

def _download(name="report.pdf"):
    import datetime
    from accipio.core.rules import Download
    return Download(url="https://x.org/" + name, filename=name, when=datetime.datetime(2026, 11, 28, 10, 0))


@pytest.mark.parametrize("pattern", ["*.pdf", "(", "a{99999999999}"])
def test_130_138_a_bad_regex_in_a_condition_is_no_match(tmp_path, pattern):
    from accipio.core import rules
    rule = rules.Rule("Bad", [rules.Condition("name", [pattern], regex=True)], target="Default")
    placement = rules.place([rule], _download(), str(tmp_path), rules.default_library())
    assert placement.rule_numbers == ""
    assert any("is not a regular expression" in p for p in rules.validate(rule, rules.default_library()))


def test_138_a_huge_repeat_in_a_rename_line_or_filter_is_skipped(tmp_path):
    from accipio.core import rules
    rule = rules.Rule("R", target="Default", renames=[rules.Rename("a{99999999999}", "x.pdf"),
                                                      rules.Rename(".*", "{name|cut:b{99999999999}}.{ext}")])
    placement = rules.place([rule], _download(), str(tmp_path), rules.default_library())
    assert placement.filename == "report.pdf"
    assert rules.validate(rule, rules.default_library())


def test_138_a_superscript_digit_in_a_time_rule_is_a_cron_error():
    from accipio.core import cron
    for text in ("² * * * *", "*/² * * * *"):
        with pytest.raises(cron.CronError):
            cron.parse(text)


# ---- 131: one failed move does not stop the others ---------------------------------------------------------

def test_131_a_move_that_fails_after_sniffing_keeps_the_file_and_the_rest_go_on(world, monkeypatch):
    import shutil
    q, engine, prober, base, _ = world
    prober.serve("https://x.org/download", "download")
    prober.serve("https://x.org/b.epub", "b.epub", "application/epub+zip")
    first = q.store.get(q.add("https://x.org/download"))
    second = q.store.get(q.add("https://x.org/b.epub"))
    engine.finish(first.gid, b"%PDF-1.7 hello")
    engine.finish(second.gid, b"PK")

    def refuse(*args, **kwargs):
        raise PermissionError(13, "the drive is read-only")
    monkeypatch.setattr(shutil, "move", refuse)
    q.refresh()
    one, two = q.store.get(first.id), q.store.get(second.id)
    assert one.state == COMPLETE and one.filename == "download" and "could not be moved" in one.why
    assert os.path.isfile(one.path)
    assert two.state == COMPLETE


def test_131_a_row_that_raises_in_refresh_does_not_stop_the_next(world, monkeypatch):
    q, engine, prober, base, _ = world
    prober.serve("https://x.org/a.epub", "a.epub")
    prober.serve("https://x.org/b.epub", "b.epub")
    a = q.store.get(q.add("https://x.org/a.epub"))
    b = q.store.get(q.add("https://x.org/b.epub"))
    engine.finish(a.gid)
    engine.finish(b.gid)
    real = q._finish

    def finish(row, status):
        if row.id == a.id:
            raise OSError("odd")
        return real(row, status)
    monkeypatch.setattr(q, "_finish", finish)
    q.refresh()
    assert q.store.get(b.id).state == COMPLETE and q.store.get(a.id).state == ACTIVE


# ---- 133: a dead aria2 is started again ---------------------------------------------------------------------

class _DyingEngine(FakeEngine):
    """Stands in for an aria2 whose program can die and be started again (its session brings back its jobs)."""

    def __init__(self):
        super().__init__()
        self.dead = False
        self.revived = 0

    def all(self):
        if self.dead:
            raise aria2.Aria2Error("aria2c is not running")
        return super().all()

    def alive(self):
        return not self.dead

    def revive(self):
        self.dead = False
        self.revived += 1


def test_133_a_dead_engine_is_started_again_and_lost_rows_become_errors(tmp_path):
    from accipio.core.queue import Queue
    from accipio.core.store import Store
    from tests import samples
    engine, prober = _DyingEngine(), FakeProber()
    q = Queue(Store(str(tmp_path / "q.db")), engine, samples.sorting_rules, str(tmp_path / "D"), prober=prober,
              clock=lambda: TUE_1014, library_set=samples.sorting_library)
    prober.serve("https://x.org/a.epub", "a.epub")
    prober.serve("https://x.org/b.epub", "b.epub")
    kept = q.store.get(q.add("https://x.org/a.epub"))
    lost = q.store.get(q.add("https://x.org/b.epub"))
    engine.dead = True
    del engine.jobs[lost.gid]                       # not in the session file yet
    q.refresh()
    assert engine.revived == 1
    assert q.store.get(kept.id).state == ACTIVE
    assert q.store.get(lost.id).state == ERROR and "Retry" in q.store.get(lost.id).error


def test_133_an_engine_that_does_not_answer_is_reported_after_the_other_rows(world):
    q, engine, prober, base, _ = world

    def broken():
        raise OSError("refused")
    engine.all = broken
    with pytest.raises(OSError):
        q.refresh()


@needs_aria2
def test_133_a_killed_aria2c_comes_back_with_its_downloads(tmp_path, web):
    engine = aria2.Aria2(ARIA2C, str(tmp_path / "state" / "session.txt")).start()
    try:
        gid = engine.add(web + "/slow.bin", str(tmp_path), "s.bin", paused=True)
        engine.save_session()
        engine.process.kill()
        engine.process.wait(5)
        with pytest.raises(aria2.Aria2Error):
            engine.all()
        engine.revive()
        assert gid in [s.gid for s in engine.all()]
    finally:
        engine.kill()


# ---- 134: one Accipio per config folder ---------------------------------------------------------------------

def test_134_the_lock_is_held_once_per_folder(tmp_path):
    from accipio.core import instance
    first = instance.acquire(str(tmp_path))
    try:
        assert first is not None and instance.acquire(str(tmp_path)) is None
        other = instance.acquire(str(tmp_path / "other"))
        assert other is not None
        other.release()
    finally:
        first.release()
    again = instance.acquire(str(tmp_path))
    assert again is not None
    again.release()


def test_134_the_host_never_starts_a_second_accipio_or_resends_after_a_slow_answer(tmp_path, monkeypatch):
    from accipio import native_host
    from accipio.core import ipc
    sent, launched = [], []

    def slow(folder, message, timeout=ipc.TIMEOUT):
        sent.append(message)
        raise ipc.NoAnswer("Accipio did not answer within 10 seconds")
    monkeypatch.setattr(ipc, "send", slow)
    reply = native_host.relay({"type": "add", "url": "https://a.org/f"}, str(tmp_path), launch=lambda: launched.append(1))
    assert reply["ok"] is False and not launched and len(sent) == 1


def test_134_nothing_listening_is_not_running(tmp_path):
    from accipio.core import ipc
    with pytest.raises(ipc.NotRunning):
        ipc.send(str(tmp_path), {"type": "ping"}, timeout=2)


# ---- 136: the Add box and series patterns -------------------------------------------------------------------

def test_136_a_step_of_0_is_a_pattern_error_and_huge_ranges_are_counted_not_listed():
    from accipio.core import ranges
    with pytest.raises(ranges.PatternError):
        ranges.count("https://x.org/p[1-10:0].jpg")
    started = time.monotonic()
    assert ranges.count("https://x.org/p[1-9999999999].jpg") == 9999999999
    assert time.monotonic() - started < 1
    for link in ("https://x.org/p[1-10:3].jpg", "https://x.org/p[20-1:4].jpg", "https://x.org/[a-e][Z-X]{a,b}.jpg",
                 "https://x.org/s[01-03]/e[1-12].mkv"):
        assert ranges.count(link) == len(ranges.expand(link))


# ---- 137: a second yt-dlp update keeps the one in use --------------------------------------------------------

def test_137_a_second_update_keeps_the_folder_of_the_version_in_use(tmp_path, monkeypatch):
    from accipio.core import ytdlp_update as up
    from tests.test_ytdlp_update import FakePyPI
    pypi = FakePyPI("2026.10.30")
    up.install(str(tmp_path), up.latest_release(pypi), fetch=pypi)
    monkeypatch.setattr(up, "RUNNING_VERSION", "2026.10.30")          # what activate() set at start
    pypi = FakePyPI("2026.11.2")
    up.install(str(tmp_path), up.latest_release(pypi), fetch=pypi)
    assert sorted(os.listdir(tmp_path / "yt-dlp")) == ["2026.10.30", "2026.11.2", "current.txt"]


# ---- 123: never a relative folder -------------------------------------------------------------------------------

def test_123_a_folder_that_is_not_a_full_path_fails_the_row_instead_of_starting(world):
    q, engine, prober, base, _ = world
    prober.serve("https://x.org/a.zip", "a.zip")
    row = q.store.get(q.add("https://x.org/a.zip", folder="Comics"))
    assert row.state == ERROR and "not a full path" in row.error and not engine.jobs


# ---- 121: a magnet's name is only a name ------------------------------------------------------------------------

@pytest.mark.parametrize("dn", ["C:%5CWindows%5Cnotepad.exe", "..%5C..%5Cx%5Cevil.exe", "%2Fetc%2Fpasswd"])
def test_121_a_magnet_name_never_points_the_row_outside_its_folder(world, dn):
    from accipio.core import torrents
    q, engine, prober, base, _ = world
    q.torrents = torrents.QBITTORRENT
    q.pass_torrent = lambda *args, **kwargs: "Passed on."
    row = q.store.get(q.add("magnet:?xt=urn:btih:" + "a" * 40 + "&dn=" + dn))
    assert row.state == COMPLETE
    assert os.path.dirname(row.path) == row.folder and "\\" not in row.filename and "/" not in row.filename


# ---- 124: long and tricky names ----------------------------------------------------------------------------------

def test_124_a_long_name_keeps_its_extension_and_ends_legally():
    from accipio.core import rules
    assert rules.safe_part("a" * 250 + ".zip") == "a" * 196 + ".zip"
    cut = rules.safe_part("a" * 199 + ". b" + "c" * 50 + ".zip")
    assert cut.endswith(".zip") and len(cut) <= 200 and not cut[:-4].endswith((".", " "))
    assert rules.safe_part("x" * 300) == "x" * 200
    assert rules.safe_part("æ" * 200 + ".epub").encode("utf-8").__len__() <= 250
    assert rules.safe_part("æ" * 200 + ".epub").endswith(".epub")


def test_124_format_characters_are_removed():
    from accipio.core import rules
    assert rules.safe_part("photo‮gpj.exe") == "photogpj.exe"
    assert rules.safe_part("﻿report.pdf") == "report.pdf"


# ---- 128, 129: unpacking -----------------------------------------------------------------------------------------

def test_128_a_member_that_fails_its_check_leaves_nothing(tmp_path):
    import zipfile
    from accipio.core import unpack
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("dir/file.txt", b"hello world" * 1000)
    data = bytearray(archive.read_bytes())
    data[40] ^= 0xFF                                    # inside the compressed bytes: the CRC no longer fits
    archive.write_bytes(bytes(data))
    out = tmp_path / "out"
    moves = unpack.plan_folder(unpack.contents(str(archive)), str(out), "a.zip", exists=os.path.exists)
    with pytest.raises(unpack.UnpackError):
        unpack.extract(str(archive), moves)
    assert not out.exists() or [p for p in out.rglob("*")] == []


def test_129_names_that_differ_only_by_case_both_unpack(tmp_path):
    import zipfile
    from accipio.core import unpack
    archive = tmp_path / "b.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("README.txt", b"1")
        z.writestr("readme.txt", b"2")
    moves = unpack.plan_folder(unpack.contents(str(archive)), str(tmp_path / "o"), "b.zip", exists=os.path.exists)
    assert len({m.target.lower() for m in moves}) == 2
    unpack.extract(str(archive), moves)
    assert sorted(os.listdir(tmp_path / "o" / "b")) == ["README.txt", "readme (1).txt"]


# ---- 119: the debug log never holds a link's secrets --------------------------------------------------------------

def test_119_links_in_the_debug_log_lose_passwords_and_query_values(tmp_path):
    from accipio.core import debug_log
    log = debug_log.DebugLog()
    log.configure(str(tmp_path), True)
    log.note("check", url="https://user:pw@files.example/f.zip?token=abc&x=1#frag", page="https://p.example/?s=q",
             error="could not reach https://user:pw@files.example/f.zip?token=abc", headers={"Referer": "https://r/?k=v"})
    text = (tmp_path / debug_log.FILE).read_text(encoding="utf-8")
    assert "pw" not in text and "abc" not in text and "user" not in text and "k=v" not in text
    assert "https://files.example/f.zip?token=<3>&x=<1>#<4>" in text


# ---- 139: a link that ends in ")" ---------------------------------------------------------------------------------

def test_139_a_closing_bracket_that_belongs_to_the_link_stays():
    pytest.importorskip("PyQt6")
    from accipio.gui.main_window import links_in
    assert links_in("see https://en.wikipedia.org/wiki/Dune_(novel).") == ["https://en.wikipedia.org/wiki/Dune_(novel)"]
    assert links_in("(at https://x.org/a.zip)") == ["https://x.org/a.zip"]
    assert links_in("\"https://x.org/b.zip\",") == ["https://x.org/b.zip"]


# ---- 140: the content check ---------------------------------------------------------------------------------------

def test_140_utf16_text_is_not_an_mp3_and_one_picture_is_not_a_comic(tmp_path):
    import zipfile
    from accipio.core import sniff
    text = tmp_path / "download"
    text.write_bytes("hello, this is a log file".encode("utf-16"))
    assert sniff.sniff(str(text)) is None
    one = tmp_path / "one.zip"
    with zipfile.ZipFile(one, "w") as z:
        z.writestr("photo.jpg", b"x")
        z.writestr("notes.txt", b"x")
    assert sniff.sniff(str(one)) == "zip"
    comic = tmp_path / "comic.zip"
    with zipfile.ZipFile(comic, "w") as z:
        for n in range(3):
            z.writestr(f"{n:02d}.jpg", b"x")
    assert sniff.sniff(str(comic)) == "cbz"


# ---- 141: never more than 100 % -----------------------------------------------------------------------------------

def test_141_progress_never_shows_more_than_all(tmp_path):
    pytest.importorskip("PyQt6")
    from accipio.core.store import Store
    from accipio.gui.queue_model import QueueModel
    store = Store(str(tmp_path / "q.db"))
    row = store.get(store.add("https://x.org/v", state=ACTIVE, source="video", done=1030, total=1000))
    assert QueueModel.fraction(None, row) == 1.0


# ---- 146: an archive is read once, on the worker -------------------------------------------------------------------

def test_146_an_archive_is_read_once_when_it_arrives_and_the_plans_reuse_it(world, monkeypatch):
    import zipfile
    import io
    from accipio.core import unpack
    q, engine, prober, base, _ = world
    q.unpack_on = True
    prober.serve("https://x.org/pack.zip", "pack.zip", "application/zip")
    row = q.store.get(q.add("https://x.org/pack.zip"))
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("a.txt", b"1")
        z.writestr("b.pdf", b"2")
    engine.finish(row.gid, data.getvalue())
    reads = []
    real = unpack.contents
    monkeypatch.setattr(unpack, "contents", lambda path: reads.append(path) or real(path))
    q.refresh()
    assert len(reads) == 1 and q.has_read(row.id)
    for _ in range(5):                               # the box: the suggestion, then a hover over each button
        q.archive_plan(row.id, unpack.FOLDER)
        q.archive_plan(row.id, unpack.SORT)
    q.together_folder(row.id)
    assert len(reads) == 1


# ---- 155: the pre-commit hook checks renamed files and the staged copy ---------------------------------------------

def _git(repo, *args):
    import subprocess
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}   # the pre-push hook sets GIT_DIR
    hooks = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".githooks")
    return subprocess.run(["git", "-c", "core.hooksPath=" + hooks.replace(os.sep, "/"), "-c", "user.name=t",
                           "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
                          cwd=repo, env=env, capture_output=True, text=True)


def test_155_a_renamed_file_and_a_staged_broken_hunk_are_both_caught(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    assert _git(repo, "init", "-q").returncode == 0
    (repo / "a b.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", "a b.py")
    assert _git(repo, "commit", "-q", "-m", "one").returncode == 0
    _git(repo, "mv", "a b.py", "c d.py")                     # renamed, then broken: status R, a name with a space
    (repo / "c d.py").write_text("x = (\n", encoding="utf-8")
    _git(repo, "add", "c d.py")
    done = _git(repo, "commit", "-q", "-m", "two")
    assert done.returncode != 0 and "syntax error in c d.py" in done.stderr
    _git(repo, "add", "c d.py")                              # staged broken, disk fine afterwards
    (repo / "c d.py").write_text("x = 3\n", encoding="utf-8")
    done = _git(repo, "commit", "-q", "-m", "three")
    assert done.returncode != 0 and "syntax error in c d.py" in done.stderr
    _git(repo, "add", "c d.py")
    assert _git(repo, "commit", "-q", "-m", "four").returncode == 0


def test_155_control_characters_and_javascript_are_checked_in_the_staged_copy(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "n.md").write_bytes(b"a" + bytes([1]) + b"b\n")
    (repo / "m.mjs").write_text("export const a = (;\n", encoding="utf-8")
    _git(repo, "add", "n.md", "m.mjs")
    done = _git(repo, "commit", "-q", "-m", "one")
    assert done.returncode != 0
    assert "control character in n.md" in done.stderr and "syntax error in m.mjs" in done.stderr
    assert sorted(os.listdir(repo)) == [".git", "m.mjs", "n.md"]          # the staged copy for node is gone again


# ---- 156: the uninstaller removes the Firefox host file and survives an apostrophe in the path ---------------------

def test_156_the_uninstaller_deletes_the_firefox_host_file_and_quotes_the_folder():
    from accipio.core import browser
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "installer", "accipio.iss"), encoding="utf-8") as f:
        script = f.read()
    deleted = script.split("[UninstallDelete]")[1].split("\n[")[0]
    assert browser.HOST == "no.erlbon.accipio"
    assert '"{userappdata}\\Accipio\\{#HostKey}.firefox.json"' in deleted
    stop = next(line for line in script.splitlines() if 'RunOnceId: "WaitForAccipio"' in line)
    assert "-like" not in stop and "'{app}" not in stop
    assert "{code:AppForPowerShell}" in stop and ".StartsWith(" in stop
    assert "StringChangeEx(Result, '''', '''''', True)" in script


# ---- 159: a download that finished while Accipio was closing is finished, not lost ---------------------------------

@needs_aria2
def test_159_a_download_that_finished_after_the_last_refresh_is_complete_after_a_restart(tmp_path, web):
    from accipio.core.queue import Queue
    from accipio.core.store import Store
    session, db, downloads = (str(tmp_path / "state" / "session.txt"), str(tmp_path / "state" / "queue.db"),
                              str(tmp_path / "Downloads"))
    engine = aria2.Aria2(ARIA2C, session).start()
    try:
        q = Queue(Store(db), engine, lambda: [], downloads)
        row = q.store.get(q.add(web + "/get.php?id=7"))
        deadline = time.monotonic() + 20                  # finished in aria2, but no refresh() has seen it
        while engine.status(row.gid).state != "complete" and time.monotonic() < deadline:
            time.sleep(0.05)
        q.store.close()
    finally:
        engine.stop(wait=10)
    engine = aria2.Aria2(ARIA2C, session).start()
    try:
        q = Queue(Store(db), engine, lambda: [], downloads)
        again = q.store.get(row.id)
        q.store.close()
    finally:
        engine.kill()
    assert again.state == COMPLETE, again.error
    assert os.path.isfile(again.path) and again.done == again.total == os.path.getsize(again.path)


def test_162_header_text_is_kept_on_one_line():
    evil = "a=1" + chr(13) + chr(10) + "X-Evil: 1"
    assert probe.clean_headers({"Cookie": evil, "Referer": "https://p.example/", "X" + chr(10): "y"}) == {
        "Cookie": "a=1  X-Evil: 1", "Referer": "https://p.example/", "X": "y"}
    assert probe.clean_headers(None) == {}
    assert probe.one_line("tab" + chr(9) + "stays" + chr(0) + chr(127)) == "tab" + chr(9) + "stays  "


def test_162_a_cookie_with_a_line_break_reaches_aria2_and_the_peer_row_on_one_line(world):
    q, engine, prober, base, _ = world
    evil = "a=1" + chr(13) + chr(10) + "X-Evil: 1"
    prober.serve("https://x.org/a.zip", "a.zip", "application/zip", 10)
    row = q.store.get(q.add("https://x.org/a.zip", headers={"Cookie": evil, "User-Agent": "UA" + chr(10) + "X: 2"}))
    assert all(chr(13) not in h and chr(10) not in h for h in engine.jobs[row.gid]["headers"])
    assert "Cookie: a=1  X-Evil: 1" in engine.jobs[row.gid]["headers"]
    peer_row, _ = q.receive("https://x.org/b.zip", peer_id="p", peer_name="Laptop", headers={"Cookie": evil})
    assert q.store.get(peer_row).headers == {"Cookie": "a=1  X-Evil: 1"}


@needs_aria2
def test_162_aria2_never_sends_an_extra_header_line(tmp_path):
    import socket
    seen = []

    def serve(sock):
        conn, _ = sock.accept()
        data = b""
        conn.settimeout(5)
        while b"\r\n\r\n" not in data:
            chunk = conn.recv(4096)
            if not chunk:
                break
            data += chunk
        seen.append(data)
        conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nConnection: close\r\n\r\nhello")
        conn.close()

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen()
    thread = threading.Thread(target=serve, args=(sock,), daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{sock.getsockname()[1]}/f.bin"
    evil = "a=1" + chr(13) + chr(10) + "X-Evil: 1"
    engine = aria2.Aria2(ARIA2C, str(tmp_path / "state" / "session.txt"), ipv6=False).start()
    try:
        engine.add(url, str(tmp_path / "dl"), "f.bin", headers=["Cookie: " + evil], referer="https://p/" + chr(10) + "Y: 1",
                   user_agent="UA" + chr(13) + chr(10) + "Z: 1")
        thread.join(10)
    finally:
        engine.kill()
        sock.close()
    request = seen[0].decode("latin-1")
    lines = request.split("\r\n")
    assert "Cookie: a=1  X-Evil: 1" in lines
    assert not any(line.startswith(("X-Evil", "Y:", "Z:")) for line in lines)


def test_159_a_half_file_with_its_aria2_control_file_is_still_lost(world, tmp_path):
    from accipio.core.queue import Queue
    q, engine, prober, base, _ = world
    prober.serve("https://x.org/big.bin", "big.bin", "application/octet-stream", size=10)
    row = q.store.get(q.add("https://x.org/big.bin"))
    os.makedirs(row.folder, exist_ok=True)
    with open(row.path, "wb") as f:
        f.write(b"0123456789")
    with open(row.path + ".aria2", "wb") as f:
        f.write(b"x")
    engine.jobs.clear()                                   # aria2 lost it
    Queue(q.store, engine, lambda: [], base)
    assert q.store.get(row.id).state == ERROR
    os.remove(row.path + ".aria2")
    with open(row.path, "wb") as f:                       # no control file, but shorter than the server said
        f.write(b"01234")
    q.store.update(row.id, state=ACTIVE, error="")
    Queue(q.store, engine, lambda: [], base)
    assert q.store.get(row.id).state == ERROR
