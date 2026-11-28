"""The window side of the fixes from the code review of 2026-11-28, named by card number (offscreen)."""
import concurrent.futures
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6")

from accipio.core.rules import Condition, Rule  # noqa: E402
from accipio.gui import add_dialog  # noqa: E402
from accipio.gui.rules_dialog import RulesDialog  # noqa: E402
from tests.test_gui import app, world  # noqa: E402,F401  (fixtures)


def test_142_a_dropped_file_says_there_was_no_link(world, tmp_path):
    from PyQt6.QtCore import QMimeData, QPointF, Qt, QUrl
    from PyQt6.QtGui import QDropEvent
    win, engine, prober, base = world
    assert "drop a link" in win.paste.placeholderText()
    dropped = tmp_path / "x.torrent"
    dropped.write_bytes(b"d4:infoe")
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(dropped))])
    event = QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton,
                       Qt.KeyboardModifier.NoModifier)
    win.dropEvent(event)
    assert "No link in what was dropped" in win.statusBar().currentMessage()


def _done(value):
    future = concurrent.futures.Future()
    future.set_result(value)
    return future


def test_130_ok_is_refused_while_a_rule_has_a_regex_that_cannot_be_read(app, tmp_path):
    bad = Rule("Invoices", [Condition("name", ["*invoice*"], regex=True)], target="Default")
    dialog = RulesDialog([Rule("Fine"), bad], str(tmp_path))
    dialog.accept()
    assert dialog.result() == 0 and not dialog.refusal.isHidden()
    assert "Rule 2 (Invoices)" in dialog.refusal.text() and dialog.list.currentRow() == 1
    dialog.list.setCurrentRow(1)
    dialog.list.item(1).setData(256, Rule("Invoices", [Condition("name", [".*invoice.*"], regex=True)],
                                          target="Default"))
    dialog.current = None
    dialog.accept()
    assert dialog.result() == 1


def test_123_ok_is_refused_while_default_is_not_a_full_path(app, tmp_path):
    dialog = RulesDialog([], "Downloads")
    dialog.accept()
    assert dialog.result() == 0 and "full path" in dialog.refusal.text()


def test_136_a_step_of_0_in_the_add_box_is_a_message_not_a_crash(app, tmp_path):
    box = add_dialog.AddDialog("https://x.org/p[1-10:0].jpg", str(tmp_path / "Downloads"),
                               lambda fn, url: _done(fn(url)), lambda url: None, lambda t: t.split())
    assert box.groups[0].error and "step" in box.groups[0].error and box.chosen() == []


@pytest.mark.parametrize("typed, under", [("%default%\\Comics", "Comics"), ("Comics", "Comics"),
                                          ("%default%", "")])
def test_123_put_all_in_is_under_default_never_the_program_folder(app, tmp_path, typed, under):
    base = str(tmp_path / "Downloads")
    box = add_dialog.AddDialog("https://x.org/a.zip", base, lambda fn, url: _done(fn(url)), lambda url: None,
                               lambda t: t.split())
    box.all_in.setText(typed)
    entry = box.entries["https://x.org/a.zip"]
    assert box._folder_of(entry) == (os.path.normpath(os.path.join(base, under)), True)


def test_145_cancel_stops_the_checks_still_waiting(app, tmp_path):
    import threading
    gate, checked = threading.Event(), []

    def slow_preview(url):
        checked.append(url)
        gate.wait(5)
        raise RuntimeError("not served")
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        box = add_dialog.AddDialog("https://x.org/saga-[1-40].cbz", str(tmp_path), pool.submit, slow_preview,
                                   lambda t: t.split())
        box.reject()
        gate.set()
        pool.submit(lambda: None).result(5)
    finally:
        pool.shutdown(wait=True)
    assert len(checked) == 1                       # the one already running; the other 39 never started


def test_145_the_main_windows_add_box_does_not_use_the_queues_worker(world):
    win, engine, prober, base = world
    used = []
    win._show_add_dialog = lambda dialog: used.append(dialog.submit) or False
    win.open_add_dialog("https://x.org/a.zip")
    assert used == [win.checker.submit]


# ---- 160: a failed start stops the aria2 it started ----------------------------------------------------------------

def test_160_a_start_that_fails_after_aria2_started_stops_it_and_closes_the_queue(tmp_path, monkeypatch):
    import sqlite3
    from accipio.core import aria2, settings
    from accipio.gui import main_window as mw
    folder = str(tmp_path / "config")
    settings.save_settings(folder, settings.Settings(base_folder=str(tmp_path / "Downloads")))
    made = []

    class StandIn:
        def __init__(self, exe, session, **kw):
            self.stopped = False
            made.append(self)

        def start(self):
            return self

        def stop(self, wait=0.0):
            self.stopped = True

    stores = []
    real_store = mw.Store
    monkeypatch.setattr(mw, "Store", lambda path: stores.append(real_store(path)) or stores[-1])
    monkeypatch.setattr(aria2, "find_aria2c", lambda: "aria2c")
    monkeypatch.setattr(aria2, "Aria2", StandIn)

    def broken_queue(*args, **kwargs):
        raise ValueError("a damaged row")

    monkeypatch.setattr(mw, "Queue", broken_queue)
    with pytest.raises(ValueError, match="a damaged row"):
        mw.open_services(folder, video_engine=False)
    assert len(made) == 1 and made[0].stopped
    with pytest.raises(sqlite3.ProgrammingError):
        stores[0].rows()


def test_160_an_engine_passed_in_is_left_to_its_owner(tmp_path, monkeypatch):
    from accipio.core import settings
    from accipio.gui import main_window as mw
    from tests.test_gui import Engine
    folder = str(tmp_path / "config")
    settings.save_settings(folder, settings.Settings(base_folder=str(tmp_path / "Downloads")))
    monkeypatch.setattr(mw, "Queue", lambda *a, **k: (_ for _ in ()).throw(ValueError("x")))
    engine = Engine()
    with pytest.raises(ValueError):
        mw.open_services(folder, engine=engine, video_engine=False)
    assert not engine.stopped


# ---- 163: "download here" and Remove run on the same worker, one after the other -----------------------------------

def test_163_the_links_queue_changes_run_on_the_windows_worker(world):
    import threading
    win, engine, prober, base = world
    where = []
    for run in (win.link.run, win.link.sender.run):      # not_handed -> _download_here -> _start goes through these
        future = run(lambda: where.append(threading.current_thread().name))
        future.result(5)
    remove = win.run(lambda: where.append(threading.current_thread().name))
    remove.result(5)
    assert len(where) == 3 and len(set(where)) == 1 and where[0].startswith("accipio-queue")


# ---- 161: closing goes on when a step fails, and does not wait long for a running call ----------------------------

def test_161_a_failing_pipe_stop_still_stops_the_engine_and_closes_the_queue(world):
    import sqlite3

    class BadPipe:
        def stop(self):
            raise OSError("the pipe is broken")

    win, engine, prober, base = world
    win.ipc = BadPipe()
    win.close()
    assert engine.stopped
    with pytest.raises(sqlite3.ProgrammingError):
        win.services.store.rows()


def test_161_exit_gives_a_running_check_only_close_wait_seconds(world, monkeypatch):
    import threading
    import time
    from accipio.gui import main_window as mw
    win, engine, prober, base = world
    monkeypatch.setattr(mw, "CLOSE_WAIT", 0.2)
    release = threading.Event()
    win.worker.submit(release.wait, 10)                   # a link check that takes its time
    started = time.monotonic()
    try:
        win.close()
        assert time.monotonic() - started < 2.0
        assert engine.stopped
    finally:
        release.set()
