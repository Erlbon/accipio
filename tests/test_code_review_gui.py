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
