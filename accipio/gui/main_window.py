"""The main window (mockup B, "compact"): a paste bar, filter chips, and one table.

Every queue operation (adding a link means a network request; refresh talks to aria2 and may move a file)
runs on ONE worker thread, in order, so the window never freezes and two operations never race. The window
only reads the store, which is safe from any thread, on a half-second timer.
"""
from __future__ import annotations

import concurrent.futures
import dataclasses
import os
import re
import subprocess
import sys
import threading
import time
import traceback
from dataclasses import dataclass
from typing import Callable, List, Optional

from PyQt6.QtCore import QModelIndex, QObject, QSettings, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QAction, QDesktopServices, QGuiApplication, QKeySequence, QPainter, QPalette, QShortcut
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                             QMainWindow, QMenu, QMessageBox, QProgressDialog, QPushButton, QStyle, QSystemTrayIcon,
                             QTableView, QVBoxLayout, QWidget)

from redactor_common.core import labels
from redactor_common.core import selfupdate
from redactor_common.core.selfupdate import KEY_CHECK_FOR_UPDATES
from redactor_common.gui.about_dialog import CreditsDialog
from redactor_common.gui.menu_builder import MenuAction, Separator, Submenu
from redactor_common.gui.standard_menus import AppMenu, StandardMenuSpec, build_standard_menu_bar, standard_help_items
from redactor_common.gui.update_controller import UpdateController

from accipio.core import (aria2, browser_settings, debug_log, handover, ipc, link, notices, ranges, rules,
                          settings as settings_mod, taskbar, toasts, ytdlp_update)
from accipio.core.queue import Queue
from accipio.core.store import ACTIVE, COMPLETE, ERROR, PAUSED, Row, Store
from accipio.core.version import APP_NAME, APP_REPO_URL, APP_VERSION
from accipio.gui import style
from accipio.gui.archive_box import ArchiveBox
from accipio.gui.browser_help import BrowserBar, ConnectDialog, resource_dir
from accipio.gui.playlist_question import PlaylistQuestion
from accipio.gui.taskbar_button import TaskbarButton
from accipio.gui.queue_model import (COLUMNS, FILTERS, FIRST_ORDER, FIRST_WIDTHS, NAME, PROGRESS, ProgressDelegate,
                                     QueueFilter, QueueModel, human_size)

LINK = re.compile(r"(?:https?|ftp)://\S+|magnet:\?\S+", re.IGNORECASE)


def links_in(text: str) -> List[str]:
    """Every http(s)/ftp link, and every magnet link, in pasted or dropped text, in order, without repeats. (What
    happens to a magnet link is the queue's business: passed on to a torrent program, or refused when that is off.)"""
    found = [_trimmed(m.group(0)) for m in LINK.finditer(text or "")]
    return list(dict.fromkeys(found))


def _trimmed(link: str) -> str:
    """A link without the punctuation of the sentence around it. A ")" goes only when the link has more ")" than
    "(" (code review card 139: Wikipedia's ``Dune_(novel)`` lost its bracket)."""
    while link:
        last = link[-1]
        if last in ".,;>\"'" or (last == ")" and link.count(")") > link.count("(")):
            link = link[:-1]
        else:
            break
    return link


def ytdlp_version() -> Optional[str]:
    """The yt-dlp this process runs: the updated one when ytdlp_update.activate chose it, else the bundled one."""
    try:
        from yt_dlp.version import __version__
        return __version__
    except Exception:
        return None


class Bridge(QObject):
    """Carries requests from the pipe's thread to the window's thread."""
    show_requested = pyqtSignal()
    quit_requested = pyqtSignal()                 # Accipio.exe --quit (the installer, the uninstaller)
    message = pyqtSignal(str)
    browser_seen = pyqtSignal()
    notice_clicked = pyqtSignal(str)              # a Windows notice was clicked: its finished file, or ""


TAKEOVER_WAIT = 8.0       # seconds a download Chrome hands over may take to check (under ipc.TIMEOUT, 10)
CLOSE_WAIT = 3.0          # seconds closing gives the queue's running call before it goes on (card 161)
OPEN = "&Open"            # the right-click menu says "Run setup.exe" for a finished program instead (92A)
UPDATES_FILE = "accipio_updates.json"    # the family's update-check file (on/off, last check, skipped version)
SETTINGS = "&Settings…"   # Accipio's own word, in the menu too (answer 113A); the family's menus say Preferences…
EMPTY_LIST = "Nothing here yet. Paste a link above, drop one on the window, or click a download in your browser."
PROBLEM_LENGTH = 90       # how much of a failed operation's last line the status bar shows before the "…"


class QueueTable(QTableView):
    """The list, with a line of help in the middle while it is empty (card 15)."""
    empty_text = ""

    def set_empty_text(self, text: str) -> None:
        if text != self.empty_text:
            self.empty_text = text
            self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.empty_text and self.model() is not None and self.model().rowCount() == 0:
            painter = QPainter(self.viewport())
            painter.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            painter.drawText(self.viewport().rect().adjusted(24, 0, -24, 0),
                             int(Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap), self.empty_text)
            painter.end()


@dataclass
class Services:
    """What the window works with; tests pass a fake engine and prober."""
    folder: str
    settings: settings_mod.Settings
    rules: List[rules.Rule]
    store: Store
    engine: object
    queue: Queue


def open_services(folder: str, engine=None, prober=None, video_engine=None, video_prober=None, keys=None) -> Services:
    """Load settings and rules, open the queue database, and start aria2 and the yt-dlp engine (unless
    engines are given; tests pass fakes, and ``video_engine=False`` leaves video sites out). ``keys`` is the key
    store of the link to other Accipios (the system keyring when None; tests pass a stand-in)."""
    current = settings_mod.load_settings(folder)
    debug_log.LOG.configure(folder, current.debug_log)
    debug_log.note("start", version=APP_VERSION, channel=selfupdate.channel_of(), folder=folder,
                   archives=current.unpack_archives, finished=current.clear_finished,
                   ask_playlists=current.ask_playlists)
    rule_list = settings_mod.load_rules(folder)
    store = Store(os.path.join(folder, "queue.db"))
    started = []                                       # card 160: what this call started is stopped again on a failure
    try:
        if engine is None:
            exe = aria2.find_aria2c()
            if exe is None:
                raise aria2.Aria2Error("aria2c was not found. Put aria2c.exe in an 'aria2' folder next to Accipio, "
                                       "or run python tools/fetch_engines.py in a checkout.")
            engine = aria2.Aria2(exe, os.path.join(folder, "aria2.session"), max_downloads=current.max_downloads,
                                 connections=current.connections).start()
            started.append(engine)
        if video_engine is None:
            from accipio.core import video
            video_engine = video.VideoEngine(video.find_ffmpeg(current.ffmpeg_path),
                                             max_downloads=current.max_downloads, quality=current.video_quality)
            started.append(video_engine)
            video_prober = video_prober or video.make_prober(video_engine)
        return _services(folder, current, rule_list, store, engine, prober, video_engine, video_prober, keys)
    except BaseException:
        close_services_quietly(store, started)
        raise


def close_services_quietly(store, engines) -> None:
    """After a failed start: stop the engines (aria2 saves its session) and close the queue database, never raising,
    so the start-up error is the one reported (code review card 160)."""
    for engine in engines:
        try:
            engine.stop()
        except Exception as error:                      # noqa: BLE001  the start-up error matters more
            debug_log.note("stopping an engine after a failed start failed", error=str(error))
    try:
        store.close()
    except Exception as error:                          # noqa: BLE001
        debug_log.note("closing the queue after a failed start failed", error=str(error))


def _services(folder, current, rule_list, store, engine, prober, video_engine, video_prober, keys) -> Services:
    library = settings_mod.load_library(folder)
    if rules.modernize(rule_list, library):            # older rules: named folders, first fit
        settings_mod.save_rules(folder, rule_list, library)
    holder = {"rules": rule_list, "library": library}
    kwargs = {"prober": prober} if prober else {}
    queue = Queue(store, engine, lambda: holder["rules"], current.base_folder, clear_finished=current.clear_finished,
                  clear_after_minutes=current.clear_after_minutes,
                  video_engine=video_engine or None, video_prober=video_prober,
                  library_set=lambda: holder["library"], speed_limit=current.speed_limit_kib * 1024, **kwargs)
    queue.unpack_on, queue.after_unpack = current.unpack_archives, current.after_unpack
    queue.ask_playlists = current.ask_playlists
    queue.torrents, queue.qbittorrent_path = current.torrents, current.qbittorrent_path
    services = Services(folder, current, rule_list, store, engine, queue)
    services.video_engine = video_engine or None
    services._holder = holder
    services.node = link.Node(folder, keys)
    return services


class MainWindow(QMainWindow):
    def __init__(self, services: Services, tick_ms: int = 500):
        super().__init__()
        self.services = services
        self.queue = services.queue
        self.read_browsers = browser_settings.read                 # the browsers' own settings; tests put a fake here
        self.queue.browser_asks = lambda browser: browser_settings.asks(self.read_browsers(), browser)
        self.worker = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="accipio-queue")
        # card 145: the Add box checks its links on a thread of its own, so 500 checks never hold up progress, Pause,
        # Remove or a browser takeover; Cancel drops the checks still waiting
        self.checker = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="accipio-check")
        self.failures: List[str] = []
        self.ytdlp_updater = ytdlp_update.update                   # tests put a fake here
        self._refreshing: Optional[concurrent.futures.Future] = None
        self.setWindowTitle(APP_NAME)
        self.resize(1000, 560)
        self.setAcceptDrops(True)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 8, 8, 4)

        self.browser_bar = BrowserBar()
        self.browser_bar.connect_clicked.connect(self.connect_browser)
        self.browser_bar.setVisible(not services.settings.browser_connected)
        layout.addWidget(self.browser_bar)

        bar = QHBoxLayout()
        self.paste = QLineEdit()
        self.paste.setPlaceholderText("Paste links or drop a link here")
        self.paste.returnPressed.connect(self.add_from_bar)
        self.paste.setToolTip("Enter adds the links at once; Shift+Enter opens the Add box to check them first")
        boxed = QShortcut(QKeySequence("Shift+Return"), self.paste, context=Qt.ShortcutContext.WidgetShortcut)
        boxed.activated.connect(lambda: self.open_add_dialog(self.paste.text(), from_bar=True))
        self.add_button = QPushButton("Add")
        self.add_button.clicked.connect(self.add_from_bar)
        self.rules_button = QPushButton("Rules…")
        self.rules_button.clicked.connect(lambda: self.open_rules())
        self.settings_button = QPushButton("Settings…")
        self.settings_button.clicked.connect(lambda: self.open_settings())
        bar.addWidget(self.paste, 1)
        for button in (self.add_button, self.rules_button, self.settings_button):
            bar.addWidget(button)
        layout.addLayout(bar)

        chips = QHBoxLayout()
        self.chip_group = QButtonGroup(self)
        self.chips = {}
        for name in FILTERS:
            chip = QPushButton(name)
            chip.setCheckable(True)
            style.make_chip(chip)
            chip.clicked.connect(lambda _=False, n=name: self.set_filter(n))
            self.chip_group.addButton(chip)
            self.chips[name] = chip
            chips.addWidget(chip)
        self.chips["All"].setChecked(True)
        chips.addStretch(1)
        self.speed_label = QLabel("")
        chips.addWidget(self.speed_label)
        layout.addLayout(chips)

        self.model = QueueModel(services.settings.base_folder, self)
        self.proxy = QueueFilter(self)
        self.proxy.setSourceModel(self.model)
        self.table = QueueTable()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(-1, Qt.SortOrder.AscendingOrder)          # queue order until a header is clicked
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(style.ROW_HEIGHT)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setItemDelegate(style.TintDelegate(self.table))      # the wash of a row for another Accipio
        self.table.setItemDelegateForColumn(PROGRESS, ProgressDelegate(self.table))
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)   # every column can be resized...
        header.setSectionsClickable(True)                                 # ...and sorted
        header.setStretchLastSection(True)
        # a first start (114A): Status second, every column in sight at 1000 px. _restore_layout then puts back a
        # header that was saved before, order, widths and hidden columns, so a window already arranged keeps it.
        for position, column in enumerate(FIRST_ORDER):
            header.moveSection(header.visualIndex(column), position)
            header.resizeSection(column, FIRST_WIDTHS[column])
        header.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self.show_column_menu)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        self.table.doubleClicked.connect(self.open_item)
        layout.addWidget(self.table, 1)
        self.archive_box = ArchiveBox()                  # a finished archive: what now? (the unpack trial)
        self.archive_box.chosen.connect(self._archive_chosen)
        self.archive_box.undo.connect(self._undo_unpack)
        self.archive_box.seen.connect(self._archive_seen)
        self.playlist_question = PlaylistQuestion(self)     # before a playlist downloads: yes or no (58D)
        self.playlist_question.answered.connect(self._playlist_answered)
        self._playlists_answered: set = set()
        self._archive_busy: set = set()                  # rows handed to the worker; their box stays shut
        self._archive_reading: set = set()               # archives being read on the worker for the box (card 146)
        layout.addWidget(self.archive_box)
        self.setCentralWidget(central)

        # the last operation that failed stays here until it is clicked (card 19); a click shows it in full
        self.problem_text = ""
        self.problem_button = QPushButton()
        self.problem_button.setFlat(True)
        self.problem_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.problem_button.setStyleSheet(f"QPushButton {{ color: {style.WARNING_COLOR}; border: none; padding: 0 8px; "
                                          "min-height: 0; }")
        self.problem_button.setToolTip("Something Accipio tried to do failed. Click to read it in full and copy it.")
        self.problem_button.clicked.connect(self.problem_clicked)
        self.problem_button.hide()
        self.statusBar().addPermanentWidget(self.problem_button)
        self.build_label = QLabel(f"Build {APP_VERSION}")
        self.statusBar().addPermanentWidget(self.build_label)
        # The family's update framework: the installer writes update-channel = windows-installer beside the exe, the zip
        # carries windows-zip, and each release's update-manifest.json names the file. close() from code quits for real.
        self.updates = UpdateController(self, APP_NAME, APP_VERSION, APP_REPO_URL,
                                        os.path.join(services.folder, UPDATES_FILE))
        self._build_menus()
        self._restore_layout()
        self.notices = notices.Notices(services.settings.notice_kinds())
        self._clicked_path = ""
        self.tray = self._build_tray()
        self._quitting = False                     # Exit, or Windows ending the session; else the X hides to the tray
        app = QApplication.instance()
        if app is not None:
            app.setQuitOnLastWindowClosed(False)   # a message box closed while hidden must not end Accipio
            app.commitDataRequest.connect(self._session_ending)
        self.unread_failures = taskbar.UnreadFailures()
        self.taskbar_button = TaskbarButton(self)         # tests put a fake here
        self._look: Optional[taskbar.Look] = None
        self._button_told = False

        self.bridge = Bridge(self)
        self.bridge.show_requested.connect(self.bring_to_front)
        self.bridge.quit_requested.connect(lambda: self.quit_app())
        self.bridge.message.connect(lambda text: self.statusBar().showMessage(text, 6000))
        self.bridge.browser_seen.connect(self.browser_connected)
        self.bridge.notice_clicked.connect(self.notice_clicked)
        from accipio.gui import appicon
        self.toaster = toasts.Toaster(appicon.PNG, self.bridge.notice_clicked.emit)   # tests put fakes in these three
        self.play_sound: Callable[[str], None] = toasts.play
        self.quiet_now: Callable[[], bool] = toasts.quiet_now
        try:
            self.ipc: Optional[ipc.Server] = ipc.Server(services.folder, self.handle_message).start()
        except OSError as error:
            self.ipc = None
            self.statusBar().showMessage(f"The browser cannot reach Accipio: {error}", 10000)

        # the link to other Accipios: a sender always, a listener only while Settings ask for one
        self.link = handover.Service(self.queue, services.node, run=self.run)
        self.link.apply(services.settings.link_accept, services.settings.link_addresses, services.settings.link_port)
        self._tell_link_problems()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(tick_ms)
        self.updates.start_auto_check()                 # only when switched on in Settings, at most once a day
        if services.video_engine is not None:
            self.run(ytdlp_update.note_in_use, services.folder)     # on the worker: importing yt-dlp takes a moment
        self.reload()

    # ---- the browser and a second start ----------------------------------------------------------------------

    def handle_message(self, message: dict) -> dict:
        """A message from the extension's native host or a second Accipio. Runs on the pipe's thread."""
        kind = message.get("type")
        if message.get("via") == "browser":
            self.bridge.browser_seen.emit()
        if kind in ("add", "seen"):
            debug_log.note("from browser" if kind == "add" else "left to Chrome by the extension",
                           **{k: v for k, v in message.items() if k not in ("type", "user_agent")})
        if kind == "seen":
            return {"ok": True}
        if kind == "file":                          # the browser downloaded it itself and has saved it now
            on = self.services.settings.file_browser_saves
            debug_log.note("saved by the browser itself", filing="on" if on else "switched off in Settings",
                           **{k: v for k, v in message.items() if k not in ("type", "via", "user_agent")})
            if on:                                  # the move may take a while (another drive): no waiting for it
                self.run(self.queue.file_saved, str(message.get("path") or ""), url=str(message.get("url") or ""),
                         page_url=str(message.get("page_url") or ""), mime=str(message.get("mime") or ""),
                         suggested=str(message.get("suggested") or ""),
                         # the native host saw which browser started it; an older host: guess from the user agent
                         browser=str(message.get("browser") or "")
                         or browser_settings.browser_of(str(message.get("user_agent") or "")))
            return {"ok": True, "filed": on}
        if kind == "ping":
            return {"ok": True, "version": APP_VERSION}
        if kind == "show":
            self.bridge.show_requested.emit()
            return {"ok": True}
        if kind == "quit":                          # stop the way File > Exit does; the caller waits for the pid
            self.bridge.quit_requested.emit()
            return {"ok": True, "pid": os.getpid()}
        if kind == "add":
            given = str(message.get("url") or "").strip()     # card 139: the browser's link is taken as it is
            links = [given] if LINK.fullmatch(given) else links_in(given)
            if not links:
                return {"ok": False, "error": "not a link Accipio can download"}
            headers = {name: str(message[key]) for key, name in
                       (("cookies", "Cookie"), ("referrer", "Referer"), ("user_agent", "User-Agent")) if message.get(key)}
            added = self.run(self.queue.add, links[0], page_url=str(message.get("page_url") or ""), headers=headers)
            if message.get("takeover"):
                answer = self._taken_over(added, links[0])
                debug_log.note("answer to Chrome", url=links[0], taken=answer.get("ok"), error=answer.get("error", ""))
                return answer
            self.bridge.message.emit(f"From the browser: {links[0]}")
            return {"ok": True}
        return {"ok": False, "error": f"unknown message {kind!r}"}

    def _taken_over(self, added: concurrent.futures.Future, link: str) -> dict:
        """A download Chrome had already started. Chrome throws its copy away once Accipio says yes, so the yes
        waits until Accipio's own request worked; otherwise Chrome keeps the download and nothing is lost
        (a link that works only once, a form's download, a site that refuses Accipio)."""
        try:
            row_id = added.result(timeout=TAKEOVER_WAIT)
        except concurrent.futures.TimeoutError:
            # Chrome goes on with it, so Accipio's late copy must not run beside it
            added.add_done_callback(lambda f: f.exception() is None and self.run(self.queue.remove, f.result()))
            debug_log.note("takeover timed out", url=link, waited=TAKEOVER_WAIT)
            return {"ok": False, "error": "Accipio took too long to check the link; Chrome downloads it."}
        except Exception as error:
            return {"ok": False, "error": str(error)}
        row = self.queue.store.get(row_id)
        if row is None or row.state == ERROR:
            self.run(self.queue.remove, row_id)
            return {"ok": False, "error": row.error if row else "the download is gone"}
        self.bridge.message.emit(f"From the browser: {link}")
        return {"ok": True}

    def bring_to_front(self) -> None:
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()

    # ---- notifications ---------------------------------------------------------------------------------------

    def _build_tray(self) -> Optional[QSystemTrayIcon]:
        """The tray icon that carries Windows' notifications. None where the desktop has no tray."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        icon = self.windowIcon()
        if icon.isNull():
            icon = self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowDown)
        tray = QSystemTrayIcon(icon, self)
        tray.setToolTip(APP_NAME)
        menu = QMenu(self)
        menu.addAction(f"Show {APP_NAME}", self.bring_to_front)
        menu.addSeparator()
        menu.addAction(self.actions_by_key["pause_all"])        # the same two lines as in Downloads (card 11)
        menu.addAction(self.actions_by_key["resume_all"])
        menu.addSeparator()
        menu.addAction(labels.EXIT, self.quit_app)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: self.bring_to_front()
                               if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        tray.messageClicked.connect(self.notice_clicked)
        tray.show()
        return tray

    def tell(self, rows: List[Row]) -> None:
        """Note what changed since the last look and show the notices that are due. "Added" is left out while
        the window is in front: the user just did it there."""
        now = time.monotonic()
        self.notices.observe(rows, now)
        for notice in self.notices.due(now, self.services.settings.base_folder):
            if notice.kind == notices.ADDED and self.isActiveWindow():
                continue
            self._show_notice(notice)

    def _looking(self) -> bool:
        return self.isActiveWindow()

    def show_progress(self, rows: List[Row]) -> None:
        """The taskbar button, the window title and the tray tooltip (core/taskbar.py). A failure stays red until
        the window has been in front."""
        self.unread_failures.observe(rows, looking=self._looking())
        look = taskbar.look(rows, self.unread_failures.count)
        if look != self._look:
            self._look = look
            self.setWindowTitle(look.title)
            if self.tray is not None:
                self.tray.setToolTip(look.title)
            self._button_told = False
        if not self._button_told:                         # until Windows takes it: the button may not exist yet
            self._button_told = self.taskbar_button.show(look)

    def _show_notice(self, notice: notices.Notice) -> None:
        self._notify(notice.kind, notice.title, notice.text, self.services.settings.sound_for(notice.kind),
                     notice.path, warning=notice.kind == notices.FAILED)

    def _notify(self, kind: str, title: str, text: str, sound: str, path: str = "", warning: bool = False,
                tray_ms: int = 6000) -> None:
        """One notice with one sound (core/toasts.py): through Windows with the sound named in it, a sound file of
        the user's played beside a silent one; else the tray's message, with Windows' sound. Nothing where the
        desktop has no tray. The debug log says how it went (85A)."""
        if self.tray is None:
            return
        if self.toaster.show(title, text, sound, path):
            played = "no"
            if toasts.is_file(sound):
                played = "quiet" if self.quiet_now() else "yes"
                if played == "yes":
                    self.play_sound(sound)
            debug_log.note("notice", kind=kind, title=title, sound=sound, shown="windows", played=played)
            return
        debug_log.note("notice", kind=kind, title=title, sound=sound, shown="tray", played="no")
        self._clicked_path = path
        icon = QSystemTrayIcon.MessageIcon.Warning if warning else QSystemTrayIcon.MessageIcon.Information
        self.tray.showMessage(title, text, icon, tray_ms)

    def notice_clicked(self, path: Optional[str] = None) -> None:
        """A click on one finished file shows it in its folder; any other notice brings the window up. A Windows
        notice names its file; the tray's message has the one it showed last."""
        path = self._clicked_path if path is None else path
        debug_log.note("notice clicked", path=path)
        if path and os.path.isfile(path):
            self._show_in_folder(path)
        else:
            self.bring_to_front()

    def _show_in_folder(self, path: str) -> None:
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))

    # ---- menus -----------------------------------------------------------------------------------------------

    def _build_menus(self) -> None:
        spec = StandardMenuSpec(
            file=[MenuAction("add_links", "&Add Links…", lambda: self.open_add_dialog(), shortcut="Ctrl+N"),  # not "checked"
                  Separator(),
                  MenuAction("exit", labels.EXIT, self.quit_app, shortcut="Ctrl+Q")],   # Windows has no "quit" key
            edit=[MenuAction("paste_links", "&Paste Links", self.paste_links, shortcut="Ctrl+Shift+V"),
                  Separator(),
                  MenuAction("select_all", "Select &All", self.table.selectAll, shortcut="Ctrl+A")],
            view=[MenuAction(f"show_{name.lower()}", label, lambda _=False, n=name: self.set_filter(n), shortcut=f"Ctrl+{i}")
                  for i, (name, label) in enumerate(zip(FILTERS, ("Show A&ll", "Show A&ctive", "Show &Done", "Show &Failed")), 1)]
            + [Separator(),                       # which columns show (card 13); the header's right-click has the same
               Submenu("Colu&mns", [MenuAction(f"column_{column}", name, lambda on, c=column: self.show_column(c, on),
                                               checkable=True, enabled=column != NAME)
                                    for column, name in enumerate(COLUMNS)])],
            app_menus=[AppMenu("&Downloads", [
                MenuAction("pause", "&Pause", self.pause_selected, shortcut="Space"),
                MenuAction("resume", "&Resume", self.resume_selected),
                MenuAction("retry", "Re&try", self.retry_selected, shortcut="Ctrl+R"),
                Separator(),
                MenuAction("pause_all", "Pause A&ll", self.pause_all),
                MenuAction("resume_all", "Resume &All", self.resume_all),
                Separator(),
                MenuAction("open_file", OPEN, self.open_selected),   # no Ctrl+O: in the family that is Open Files
                MenuAction("open_folder", "Show in &Folder", self.open_folder_of_selected, shortcut="Ctrl+Shift+F"),
                MenuAction("copy_link", "&Copy Link", self.copy_link_of_selected, shortcut="Ctrl+C"),
                MenuAction("open_in_browser", "Open Link in &Browser", self.open_link_of_selected),
                MenuAction("why_here", "&Why Here?", self.why_selected, shortcut="Ctrl+I"),
                Separator(),
                MenuAction("remove", labels.REMOVE_FROM_LIST, self.remove_selected, shortcut="Delete"),
                MenuAction("clear_finished", "Clear Fi&nished", self.clear_finished),   # acts on the list: here (card 1)
            ])],
            tools=[MenuAction("rules", "&Rules…", self.open_rules, shortcut="Ctrl+Shift+R"),
                   MenuAction("other_accipios", "Other &Accipios…", self.open_link_dialog),      # answer 112B
                   MenuAction("connect_browser", "Connect &Browser…", self.connect_browser),
                   MenuAction("update_ytdlp", "&Update yt-dlp…", self.update_ytdlp),
                   Separator(),
                   MenuAction("preferences", SETTINGS, self.open_settings, shortcut="Ctrl+,")],
            help=standard_help_items(APP_NAME, self.open_changelog, self.show_credits, self.about,
                                     extra=[MenuAction("open_debug_log", "Open &Debug Log", self.open_debug_log),
                                            MenuAction("copy_debug_log", "Copy Debug Log for a &Bug Report",
                                                       self.copy_debug_log)],
                                     updates_slot=self.updates.check_now),
        )
        self.menus = build_standard_menu_bar(self, spec)
        self.actions_by_key = self.action_registry          # key -> QAction, attached by build_standard_menu_bar
        self.actions_by_key[f"column_{NAME}"].setChecked(True)      # Name is always shown: ticked and switched off
        self._tick_columns()
        self.table.selectionModel().selectionChanged.connect(self.fit_actions)
        self.fit_actions()

    # ---- which columns show (card 13) ------------------------------------------------------------------------

    def show_column(self, column: int, on: bool) -> None:
        """Show or hide one column. Name always stays. The header's saved state remembers it with the widths."""
        if column != NAME:
            self.table.horizontalHeader().setSectionHidden(column, not on)
        self._tick_columns()

    def _tick_columns(self) -> None:
        header = self.table.horizontalHeader()
        for column in range(len(COLUMNS)):
            self.actions_by_key[f"column_{column}"].setChecked(not header.isSectionHidden(column))

    def show_column_menu(self, point) -> None:
        """A right-click on the header: the same ticks as View > Columns."""
        menu = QMenu(self)
        for column in range(len(COLUMNS)):
            menu.addAction(self.actions_by_key[f"column_{column}"])
        menu.exec(self.table.horizontalHeader().mapToGlobal(point))

    # ---- the worker ------------------------------------------------------------------------------------------

    def run(self, fn: Callable, *args, **kwargs) -> concurrent.futures.Future:
        """Run a queue operation on the worker thread; a failure shows in the status bar, never kills the app."""
        future = self.worker.submit(fn, *args, **kwargs)

        def done(f):
            error = f.exception()
            if error is not None:
                self.failures.append("".join(traceback.format_exception(type(error), error, error.__traceback__)).strip())
        future.add_done_callback(done)
        return future

    # ---- an operation that failed (card 19) --------------------------------------------------------------------

    def show_problem(self, text: str) -> None:
        """Keep the last failed operation in the status bar until it is clicked: its last line there, all of it
        (the program's own error text, with where it happened) behind the click."""
        self.problem_text = text
        last = (text.strip().splitlines() or [""])[-1].strip()
        debug_log.note("operation failed", error=last)
        short = last if len(last) <= PROBLEM_LENGTH else last[:PROBLEM_LENGTH - 1].rstrip() + "…"
        self.problem_button.setText(f"Problem: {short}")
        self.problem_button.show()

    def problem_clicked(self) -> None:
        text = self.problem_text
        if not text:
            return
        if self._show_problem_box(text):
            QGuiApplication.clipboard().setText(f"{APP_NAME} {APP_VERSION}\n{text}")
            self.statusBar().showMessage("The problem's text is on the clipboard.", 6000)
        self.problem_text = ""
        self.problem_button.hide()

    def _show_problem_box(self, text: str) -> bool:
        """The whole text of a failed operation, with Copy. True when Copy was chosen (tests replace this)."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("A problem")
        box.setText("Something Accipio tried to do failed. Downloads that were running go on.")
        box.setInformativeText((text.strip().splitlines() or [""])[-1])
        box.setDetailedText(text)
        copy = box.addButton("Copy", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        return box.clickedButton() is copy

    def flush(self) -> None:
        """Wait until the worker has done everything asked of it, then show the result (tests, and closing)."""
        self.checker.submit(lambda: None).result()
        self.worker.submit(lambda: None).result()
        self.reload()

    def tick(self) -> None:
        if self._refreshing is None or self._refreshing.done():
            self._refreshing = self.run(self.queue.refresh)
        self.reload()

    def reload(self) -> None:
        selected = {r.id for r in self.selected_rows()}
        rows = self.queue.rows()
        self.model.set_rows(rows, dict(self.queue.speeds))
        self.tell(rows)
        self.show_progress(rows)
        if selected and not {r.id for r in self.selected_rows()}:
            self.select_ids(selected)
        counts = self.model.counts()
        for name, chip in self.chips.items():
            chip.setText(f"{name} {counts[name]}")
        speed = self.model.total_speed()
        self.speed_label.setText(f"↓ {human_size(speed)}/s" if speed else "")
        self._update_archive_box(rows)
        self._update_playlist_question(rows)
        self.table.set_empty_text("" if rows else EMPTY_LIST)
        self.fit_actions()
        while self.failures:
            self.show_problem(self.failures.pop(0))

    # ---- playlists: asked, never assumed ---------------------------------------------------------------------

    def _update_playlist_question(self, rows: List[Row]) -> None:
        """One question at a time, for the oldest row that waits for one. Accipio comes to the front to ask."""
        box = self.playlist_question
        waiting = [r for r in rows if r.video.get("ask") and r.id not in self._playlists_answered]
        if box.isVisible():
            if any(r.id == box.row_id for r in waiting):
                return
            box.hide()                                    # the row went away (removed) meanwhile
        if waiting:
            self.bring_to_front()
            box.ask(min(waiting, key=lambda r: r.id))

    def _playlist_answered(self, row_id: int, take_all: bool, never: bool) -> None:
        self._playlists_answered.add(row_id)              # the answer clears the row's question on the worker
        self.run(self.queue.answer_playlist, row_id, take_all)
        if never:
            self.apply_settings(dataclasses.replace(self.services.settings, ask_playlists=False))

    # ---- archives (the unpack trial) ---------------------------------------------------------------------------

    def _update_archive_box(self, rows: List[Row]) -> None:
        """The box shows the selected archive that waits for a choice (or that a rule unpacked unseen), else the
        oldest such one."""
        def wants(r: Row) -> bool:
            state = r.unpack.get("state")
            return r.id not in self._archive_busy and r.state == COMPLETE and (
                state == "waiting" or (state == "done" and r.unpack.get("by_rule") and not r.unpack.get("seen")))
        candidates = [r for r in rows if wants(r)]
        if not candidates:
            self.archive_box.clear()
            return
        selected = {r.id for r in self.selected_rows()}
        row = next((r for r in candidates if r.id in selected), candidates[0])
        state = row.unpack["state"]
        if self.archive_box.key == (row.id, state):
            return
        if state == "done":
            self.archive_box.show_done(row)
            return
        if not self.queue.has_read(row.id):
            # card 146: the archive is read on the worker (a big .tar.gz takes a while), never on this thread; the
            # box appears at the next reload after that
            if row.id not in self._archive_reading:
                self._archive_reading.add(row.id)
                future = self.run(self.queue.archive_entries, row)
                future.add_done_callback(lambda _, rid=row.id: self._archive_reading.discard(rid))
                self.statusBar().showMessage(f"Reading the archive {row.filename}…", 4000)
            return
        library = self.services._holder["library"]
        d = rules.Download(row.url, row.filename, row.page_url)
        known = rules.known_extensions(library.groups)
        group = next((g.name for g in library.groups if rules.group_matches(g, d, known)), "")
        site = next((s.name for s in library.site_groups if rules.site_group_matches(s, d)), "")

        def plan(mode: str, folder_name: str, row_id: int = row.id):
            folder = self.queue.folder_named(row_id, folder_name) if mode == "folder" else ""
            return self.queue.archive_plan(row_id, mode, folder)
        self.archive_box.show_waiting(
            row, plan, self.services.settings.base_folder, [rules.DEFAULT_FOLDER] + [f.name for f in library.folders if not f.remote],
            self.queue.together_folder(row.id), [g.name for g in library.groups], group,
            [s.name for s in library.site_groups], site)

    def _busy_with(self, row_id: int, future: concurrent.futures.Future) -> None:
        self._archive_busy.add(row_id)
        future.add_done_callback(lambda _: self._archive_busy.discard(row_id))

    def _archive_chosen(self, row_id: int, mode: str, folder_name: str, remember) -> None:
        if remember:
            group, site = remember
            keep_in = folder_name if mode == "folder" else self.queue.placed_folder(row_id)
            rule = rules.remembered_rule(group, site, mode, keep_in)
            self.apply_rules([rule] + list(self.services._holder["rules"]))
            self.statusBar().showMessage(f'New rule "{rule.name}" at the top of your rules.', 6000)
        if mode == "keep":
            self._busy_with(row_id, self.run(self.queue.keep_packed, row_id))
            return
        folder = self.queue.folder_named(row_id, folder_name) if mode == "folder" else ""
        self._busy_with(row_id, self.run(self.queue.unpack_archive, row_id, mode, folder))

    def _ask_undo_unpack(self, rows: List[Row]) -> None:
        """Undo from the right-click menu: with a question, because the box that says what it does is not on the screen there."""
        gone = sum(1 for r in rows if not os.path.isfile(r.path))
        text = ("Delete the files that came out of " + ("this archive" if len(rows) == 1 else f"these {len(rows)} archives")
                + "? They are deleted at once, not to the Recycle Bin. A file you changed is kept.")
        if gone:
            text += ("\n\n" + ("The archive is" if len(rows) == 1 else f"{gone} of the archives " + ("is" if gone == 1 else "are"))
                     + " no longer in its folder. First check that it is in the Recycle Bin, or you lose the files.")
        if QMessageBox.question(self, "Undo unpacking", text) == QMessageBox.StandardButton.Yes:
            for row in rows:
                self._undo_unpack(row.id)

    def _undo_unpack(self, row_id: int) -> None:
        self.archive_box.clear()

        def report(future):
            kept = future.result() if future.exception() is None else []
            if kept:
                self.bridge.message.emit(f"Undone. {len(kept)} file(s) changed since were kept: {kept[0]}")
        future = self.run(self.queue.undo_unpack, row_id)
        future.add_done_callback(report)
        self._busy_with(row_id, future)

    def _archive_seen(self, row_id: int) -> None:
        self.archive_box.clear()
        self._busy_with(row_id, self.run(self.queue.seen, row_id))

    # ---- adding ----------------------------------------------------------------------------------------------

    def focus_paste_bar(self) -> None:
        self.paste.setFocus()
        self.paste.selectAll()

    def add_links(self, text: str, page_url: str = "") -> int:
        """Add the links in pasted or dropped text. A series (``saga-[001-150].cbz``) opens the Add box instead,
        so its links are seen and checked before anything starts. Returns how many links there were."""
        links = links_in(text)
        if any(ranges.has_pattern(link) for link in links):
            self.open_add_dialog("\n".join(links))
            return len(links)
        for link in links:
            self.run(self.queue.add, link, page_url=page_url)
        if links:
            self.statusBar().showMessage(f"Adding {len(links)} link{'s' if len(links) > 1 else ''}…", 4000)
        return len(links)

    def add_from_bar(self) -> None:
        text = self.paste.text()
        if not text.strip():
            return
        if any(ranges.has_pattern(link) for link in links_in(text)):
            self.open_add_dialog(text, from_bar=True)         # the bar is cleared only when the box adds them
            return
        if self.add_links(text):
            self.paste.clear()
        else:
            self.statusBar().showMessage("No link there: paste an address that starts with http://, https:// or ftp://, "
                                         "or a magnet link", 6000)

    def open_add_dialog(self, text: Optional[str] = None, from_bar: bool = False) -> Optional[object]:
        """The Add box: the given text, else the paste bar's, else links on the clipboard. Returns the dialog
        (tests drive it through ``exec``'s stand-in ``_show_add_dialog``)."""
        from accipio.gui.add_dialog import AddDialog
        if text is None:
            text = self.paste.text() or ("\n".join(links_in(QGuiApplication.clipboard().text())))
        dialog = AddDialog(text, self.services.settings.base_folder, self.checker.submit, self.queue.preview, links_in, self)
        if self._show_add_dialog(dialog):
            for url, folder in dialog.chosen():
                entry = dialog.entries.get(url)                    # a ticked playlist row is the yes to it
                whole = bool(entry and entry.preview and entry.preview.kind == "playlist")
                self.run(self.queue.add, url, folder=folder, whole_list=whole)
            if from_bar:
                self.paste.clear()
        return dialog

    def _show_add_dialog(self, dialog) -> bool:
        return bool(dialog.exec())

    def paste_links(self) -> None:
        if not self.add_links(QGuiApplication.clipboard().text()):
            self.statusBar().showMessage("The clipboard holds no link", 4000)

    def dragEnterEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls() or mime.hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        mime = event.mimeData()
        text = "\n".join(u.toString() for u in mime.urls()) if mime.hasUrls() else mime.text()
        if self.add_links(text):
            event.acceptProposedAction()
        else:                                             # card 142: a dropped file is not a link
            self.statusBar().showMessage("No link in what was dropped. Drop a link, or paste one.", 6000)

    # ---- the selection ---------------------------------------------------------------------------------------

    def selected_rows(self) -> List[Row]:
        rows = []
        for index in self.table.selectionModel().selectedRows() if self.table.selectionModel() else []:
            row = self.model.row_at(self.proxy.mapToSource(index))
            if row:
                rows.append(row)
        return rows

    def select_ids(self, ids) -> None:
        selection = self.table.selectionModel()
        for position, row in enumerate(self.model.rows):
            if row.id in ids:
                index = self.proxy.mapFromSource(self.model.index(position, 0))
                if index.isValid():
                    selection.select(index, selection.SelectionFlag.Select | selection.SelectionFlag.Rows)

    def _each(self, fn: Callable[[int], None], states=None) -> None:
        for row in self.selected_rows():
            if states is None or row.state in states:
                self.run(fn, row.id)

    def pause_selected(self) -> None:
        rows = self.selected_rows()
        if rows and all(r.state == PAUSED for r in rows):          # Space toggles
            self._each(self.queue.resume, (PAUSED,))
        else:
            self._each(self.queue.pause, (ACTIVE,))

    def resume_selected(self) -> None:
        self._each(self.queue.resume, (PAUSED,))

    def pause_all(self) -> None:
        """Downloads > Pause All and the tray's: every running download, whatever is selected (card 11)."""
        self.run(self.queue.pause_all)

    def resume_all(self) -> None:
        self.run(self.queue.resume_all)

    def retry_selected(self) -> None:
        self._each(self.queue.retry, (ERROR,))

    def remove_selected(self) -> None:
        rows = self.selected_rows()
        unfinished = [r for r in rows if r.state != COMPLETE]
        if unfinished:
            answer = QMessageBox.question(
                self, "Remove from list",
                f"Stop {len(unfinished)} unfinished download{'s' if len(unfinished) > 1 else ''} and delete "
                "what was downloaded so far? Finished files are never deleted.")
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._each(self.queue.remove)

    def clear_finished(self) -> None:
        self.run(self.queue.clear_finished)

    def open_folder_of_selected(self) -> None:
        rows = self.selected_rows()
        if rows and rows[0].folder and os.path.isdir(rows[0].folder):
            QDesktopServices.openUrl(QUrl.fromLocalFile(rows[0].folder))

    def open_item(self, index: QModelIndex) -> None:
        self._open(self.model.row_at(self.proxy.mapToSource(index)))

    def open_selected(self) -> None:
        rows = self.selected_rows()
        if rows:
            self._open(rows[0])

    @staticmethod
    def _openable(row: Optional[Row]) -> bool:
        return bool(row and row.state == COMPLETE and os.path.isfile(row.path))

    def _open(self, row: Optional[Row]) -> None:
        """A finished file opens in its own program; a program (setup.exe, an .msi) runs, and Windows still shows
        its own warning for a file from the internet (92A)."""
        if self._openable(row):
            QDesktopServices.openUrl(QUrl.fromLocalFile(row.path))

    @staticmethod
    def _open_label(row: Optional[Row]) -> str:
        """"Run setup.exe" for a finished program, "Open" for everything else."""
        if MainWindow._openable(row) and rules.split_name(os.path.basename(row.path))[1] in rules.GROUPS["Programs"]:
            return f"Run {os.path.basename(row.path)}"
        return OPEN

    def copy_link_of_selected(self) -> None:
        rows = self.selected_rows()
        if rows:
            QGuiApplication.clipboard().setText("\n".join(r.url for r in rows))

    def open_link_of_selected(self) -> None:
        """The link in the default browser: for a page Accipio cannot get past (a hoster's captcha, Q59A)."""
        rows = self.selected_rows()
        if rows:
            QDesktopServices.openUrl(QUrl(rows[0].url))

    def why_selected(self) -> None:
        rows = self.selected_rows()
        if rows:
            row = rows[0]
            where = row.path or (f"{row.remote['place']} (another Accipio)" if row.remote.get("place") else row.url)
            text = f"{where}\n\n{row.why or 'Not placed yet.'}"
            if row.state == ERROR and row.error:
                text += f"\n\nError: {row.error}"
            QMessageBox.information(self, "Why here?", text)

    def show_context_menu(self, point) -> None:
        rows = self.selected_rows()
        if not rows:
            return
        self.fit_actions()                                 # the same lines, on and off, as the Downloads menu
        menu = QMenu(self)
        for key in ("pause", "resume", "retry", None, "open_file", "open_folder", "copy_link",
                    "open_in_browser",                     # the failed one whose page wants a captcha
                    "why_here", None, "remove"):
            if key is None:
                menu.addSeparator()
            else:
                menu.addAction(self.actions_by_key[key])
        unpacked = [r for r in rows if r.unpack.get("state") == "done"]
        if unpacked:
            menu.addSeparator()
            menu.addAction("Undo unpacking", lambda: self._ask_undo_unpack(unpacked))
        menu.exec(self.table.viewport().mapToGlobal(point))

    @staticmethod
    def fitting(rows: List[Row]) -> dict:
        """Which lines of the Downloads menu fit these selected rows (card 9): action key -> on or off. The one
        place that decides it, for the menu bar and for the right-click menu. Nothing selected: every line that
        acts on the selection is off. Pause is also on when everything selected is paused, because Space, its
        key, then resumes (a switched-off line's key does nothing)."""
        states = {r.state for r in rows}
        first = rows[0] if rows else None
        some = bool(rows)
        return {"pause": ACTIVE in states or (some and states == {PAUSED}), "resume": PAUSED in states,
                "retry": ERROR in states, "open_file": MainWindow._openable(first),
                "open_folder": bool(first and first.folder), "copy_link": some, "open_in_browser": some,
                "why_here": some, "remove": some}

    def fit_actions(self, *_) -> None:
        """Switch the Downloads lines on and off for what is selected now. Called when the selection changes and
        when the rows do (a download finishes while it is selected)."""
        rows = self.selected_rows()
        for key, on in self.fitting(rows).items():
            self.actions_by_key[key].setEnabled(on)
        self.actions_by_key["open_file"].setText(self._open_label(rows[0] if rows else None))

    def set_filter(self, name: str) -> None:
        self.chips[name].setChecked(True)
        self.proxy.set_filter(name)

    # ---- dialogs ---------------------------------------------------------------------------------------------

    def show_credits(self) -> None:
        CreditsDialog(os.path.join(resource_dir(), "CREDITS.md"), self).exec()

    # ---- the debug log (72B) ---------------------------------------------------------------------------------

    def _debug_log_missing(self) -> bool:
        path = os.path.join(self.services.folder, debug_log.FILE)
        if os.path.isfile(path):
            return False
        state = "on, but nothing has been written yet" if debug_log.LOG.on else \
            "off. Switch it on under Tools > Settings > Program (Debug log), then do what went wrong again"
        QMessageBox.information(self, "Debug Log", f"The debug log is {state}.")
        return True

    def open_debug_log(self) -> None:
        if not self._debug_log_missing():
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.join(self.services.folder, debug_log.FILE)))

    def copy_debug_log(self) -> None:
        """The version, the channel and the last lines, ready to paste into a bug report."""
        if self._debug_log_missing():
            return
        header = f"{APP_NAME} {APP_VERSION} ({selfupdate.channel_of() or 'channel unknown'})"
        QApplication.clipboard().setText(debug_log.LOG.report(header=header))
        self.statusBar().showMessage("The debug log's last lines are on the clipboard.", 6000)

    def connect_browser(self) -> None:
        ConnectDialog(self).exec()

    def browser_connected(self) -> None:
        """The extension talked to Accipio: the bar goes, for good."""
        self.browser_bar.hide()
        if not self.services.settings.browser_connected:
            self.services.settings.browser_connected = True
            settings_mod.save_settings(self.services.folder, self.services.settings)

    def open_rules(self, tab: str = "", parent=None) -> None:
        """The Rules window. ``tab`` ("places" or "archives") opens it there: Settings' two signposts do that,
        with the Settings window as ``parent`` (card 2)."""
        from accipio.gui.rules_dialog import RulesDialog
        dialog = RulesDialog(self.services._holder["rules"], self.services.settings.base_folder, parent or self,
                             library=self.services._holder["library"], archives=self.services.settings.unpack_archives,
                             after_unpack=self.services.settings.after_unpack, peers_of=self.link.node.peers,
                             reach=self.link.reach, link_problem=self.link.unavailable)
        if tab:
            dialog.show_tab(tab)
        if self._show_rules_dialog(dialog):
            self.apply_rules(dialog.result_rules(), dialog.result_library())
            unpack_on, after = dialog.archives_tab.result()
            changed = dataclasses.replace(self.services.settings, base_folder=dialog.result_base_folder(),
                                          unpack_archives=unpack_on, after_unpack=after)
            if changed != self.services.settings:        # the Default folder (Folders) or the Archives tab
                self.apply_settings(changed)

    def apply_rules(self, new_rules: List[rules.Rule], library: Optional[rules.Library] = None) -> None:
        self.services._holder["rules"] = new_rules
        self.services.rules = new_rules
        if library is not None:
            self.services._holder["library"] = library
        if not settings_mod.save_rules(self.services.folder, new_rules, self.services._holder["library"]):
            self.statusBar().showMessage(settings_mod.HELD_MESSAGE.format(name="rules.json"), 15000)
            return
        self.statusBar().showMessage("Rules saved. They apply to downloads added from now on.", 5000)

    def _show_rules_dialog(self, dialog) -> bool:
        return bool(dialog.exec())

    def open_settings(self) -> None:
        from accipio.gui.settings_dialog import SettingsDialog
        dialog = SettingsDialog(self.services.settings, self, check_updates=self.updates.settings.enabled,
                                browsers=self.read_browsers(), open_rules=self.open_rules,
                                base_folder_of=lambda: self.services.settings.base_folder)
        if dialog.exec():
            self.updates.settings.update(**{KEY_CHECK_FOR_UPDATES: dialog.check_updates.isChecked()})
            # onto the settings as they are NOW: Rules, opened from a signpost in Settings, may have changed the
            # Default folder or Archives meanwhile, and the browser may have connected
            self.apply_settings(dialog.result_settings(self.services.settings))
        else:
            self._use_ffmpeg(self.services.settings.ffmpeg_path)     # Install ffmpeg counts even after Cancel

    # ---- the link to other Accipios ----------------------------------------------------------------------------

    def open_link_dialog(self) -> None:
        """Tools > Other Accipios (answer 112B). The window saves at once, through ``apply_link``."""
        from accipio.gui.link_dialog import LinkDialog
        self._show_link_dialog(LinkDialog(self.link, lambda: self.services.settings, self.apply_link, self,
                                          save_role=self.apply_link_role))

    def _show_link_dialog(self, dialog) -> None:
        dialog.exec()

    def apply_link(self, accept: bool, addresses: List[str], port: int) -> None:
        """The three link settings, from the Other Accipios window: saved and applied now."""
        self.apply_settings(dataclasses.replace(self.services.settings, link_accept=bool(accept),
                                                link_addresses=list(addresses), link_port=int(port)))

    def apply_link_role(self, role: str) -> None:
        """Which part of the Other Accipios window this PC uses (answer 115B). Only what that window shows."""
        self.services.settings = dataclasses.replace(self.services.settings, link_role=role)
        settings_mod.save_settings(self.services.folder, self.services.settings)

    def _tell_link_problems(self) -> None:
        if self.link.problems:
            self.statusBar().showMessage(self.link.status_text(), 10000)

    def _use_ffmpeg(self, chosen: str) -> None:
        """Videos added from now on use this ffmpeg (or the one found), without a restart."""
        if self.services.video_engine is not None:
            from accipio.core import video
            self.services.video_engine.ffmpeg = video.find_ffmpeg(chosen)

    def apply_settings(self, new: settings_mod.Settings) -> None:
        self.services.settings = new
        if not settings_mod.save_settings(self.services.folder, new):
            self.statusBar().showMessage(settings_mod.HELD_MESSAGE.format(name="settings.json"), 15000)
        self.queue.base_folder = new.base_folder
        self.model.base_folder = new.base_folder
        self.queue.clear_finished_how, self.queue.clear_after_minutes = new.clear_finished, new.clear_after_minutes
        self.queue.unpack_on, self.queue.after_unpack = new.unpack_archives, new.after_unpack
        self.queue.ask_playlists = new.ask_playlists
        self.queue.torrents, self.queue.qbittorrent_path = new.torrents, new.qbittorrent_path
        debug_log.LOG.configure(self.services.folder, new.debug_log)
        debug_log.note("settings saved", archives=new.unpack_archives, finished=new.clear_finished,
                       ask_playlists=new.ask_playlists, torrents=new.torrents)
        self.notices.enabled = set(new.notice_kinds())
        self.queue.speed_limit = new.speed_limit_kib * 1024        # a total; refresh() shares it between the engines
        for engine in (self.services.engine, self.services.video_engine):
            if engine is not None:
                self.run(engine.set_limits, max_downloads=new.max_downloads)
        if self.services.video_engine is not None:
            self.services.video_engine.quality = new.video_quality
        self._use_ffmpeg(new.ffmpeg_path)
        self.link.apply(new.link_accept, new.link_addresses, new.link_port)
        self.statusBar().showMessage("Settings saved.", 4000)
        self._tell_link_problems()

    # ---- updating yt-dlp -------------------------------------------------------------------------------------

    def update_ytdlp(self) -> None:
        """Fetch the newest yt-dlp from PyPI (see ytdlp_update), with a progress box whose Cancel works. The new one
        is used from the next start, so offer to restart."""
        from redactor_common.gui.background_call import BackgroundCancelled, call_in_background
        running = ytdlp_version()
        box = QProgressDialog("Looking for a newer yt-dlp…", "Cancel", 0, 0, self)
        box.setWindowTitle("Update yt-dlp")
        box.setWindowModality(Qt.WindowModality.ApplicationModal)
        box.setMinimumDuration(0)
        cancel = threading.Event()
        box.canceled.connect(cancel.set)
        box.show()
        try:
            result = call_in_background(self.ytdlp_updater, self.services.folder, running, cancel=cancel,
                                        cancel_signal=box.canceled)
        except (BackgroundCancelled, ytdlp_update.Cancelled):
            return
        except ytdlp_update.UpdateError as error:
            QMessageBox.warning(self, "Update yt-dlp", str(error))
            return
        finally:
            box.close()
        if not result.waiting:
            QMessageBox.information(self, "Update yt-dlp", f"yt-dlp {running or result.latest} is the newest version.")
            return
        done = "is installed" if result.installed else "is already downloaded"
        answer = QMessageBox.question(
            self, "Update yt-dlp",
            f"yt-dlp {result.latest} {done}. Accipio uses it from its next start.\n\n"
            "Restart Accipio now? Downloads in progress carry on after the restart.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)
        if answer == QMessageBox.StandardButton.Yes:
            self.restart()

    def restart(self) -> None:
        """Close the way Exit does (the engines save their state), then start Accipio again once this one is gone."""
        from accipio import native_host
        app = QApplication.instance()
        app.aboutToQuit.connect(native_host.launch_app)
        if self.close():
            app.quit()
        else:
            app.aboutToQuit.disconnect(native_host.launch_app)

    def open_changelog(self) -> None:
        QDesktopServices.openUrl(QUrl(APP_REPO_URL + "/blob/main/CHANGELOG.md"))

    def about(self) -> None:
        QMessageBox.about(self, f"About {APP_NAME}",
                          f"<h3>{APP_NAME}</h3><p>Build {APP_VERSION}</p><p>A download manager that puts each file "
                          f"where your rules say.</p><p>yt-dlp {ytdlp_version() or 'not found'}</p>"
                          f"<p><a href='{APP_REPO_URL}'>{APP_REPO_URL}</a></p>"
                          "<p>MIT licence. Downloads by aria2 (GPL-2.0), run as a separate program.</p>")

    # ---- layout memory and closing ---------------------------------------------------------------------------

    def _layout_store(self) -> QSettings:
        """Window size and the columns (order, widths, which are hidden), in an ini file in Accipio's own folder (never the registry)."""
        return QSettings(os.path.join(self.services.folder, "window.ini"), QSettings.Format.IniFormat)

    def _restore_layout(self) -> None:
        stored = self._layout_store()
        geometry = stored.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        header = stored.value("window/header")
        if header is not None:
            self.table.horizontalHeader().restoreState(header)
            self.table.horizontalHeader().setSectionHidden(NAME, False)
            self._tick_columns()

    def quit_app(self) -> None:
        """File > Exit, the tray's Exit and Ctrl+Q: stop for real."""
        self._quitting = True
        self.close()

    def _session_ending(self, *_):
        self._quitting = True                      # Windows logs off or shuts down: never hold it up

    def _hide_to_tray(self) -> None:
        """The window's X (Q57A): downloads go on in the tray. Said once per PC, in a notification."""
        self.hide()
        stored = self._layout_store()
        if not stored.value("window/told_tray", False, type=bool):
            stored.setValue("window/told_tray", True)
            self._notify("still running", APP_NAME, f"{APP_NAME} is still running here, so downloads go on. Click its icon in the "
                         "notification area to open it; right-click the icon and choose Exit to quit.",
                         "Notification.Default", tray_ms=8000)

    def closeEvent(self, event):
        # only a close the user made (the X, Alt+F4) hides; close() from code (Exit, Restart, the updaters) quits
        if event.spontaneous() and not self._quitting and self.tray is not None and self.tray.isVisible():
            event.ignore()
            self._hide_to_tray()
            return
        # card 161: each step on its own, so one that fails (the pipe, the tray) never keeps aria2 from saving its
        # session or the queue from being closed; the failure goes to the debug log
        def step(what, call):
            try:
                call()
            except Exception as error:                    # noqa: BLE001  closing goes on whatever happens
                debug_log.note("closing: a step failed", step=what, error=f"{type(error).__name__}: {error}")

        try:
            step("window layout", self._save_layout)
            step("timer", self.timer.stop)
            step("link", self.link.stop)                  # before the worker goes: the listener hands work to it
            if self.tray is not None:
                step("tray", self.tray.hide)              # else Windows keeps a dead icon until the mouse passes
            close = getattr(self.taskbar_button, "close", None)
            if close:
                step("taskbar button", close)
            if self.ipc is not None:
                step("pipe", self.ipc.stop)
            step("checks", lambda: self.checker.shutdown(wait=False, cancel_futures=True))
            step("worker", self._stop_worker)
        finally:
            for engine in (self.services.engine, getattr(self.services, "video_engine", None)):
                stop = getattr(engine, "stop", None)
                if stop:
                    step("engine", stop)
            step("queue database", self.services.store.close)
            super().closeEvent(event)
            QApplication.quit()                    # quit-on-last-window is off (see __init__)

    def _save_layout(self) -> None:
        stored = self._layout_store()
        stored.setValue("window/geometry", self.saveGeometry())
        stored.setValue("window/header", self.table.horizontalHeader().saveState())

    def _stop_worker(self) -> None:
        """Drop what waits, and give what runs (a link check can take 15 s or more, a video's removal 10 s)
        CLOSE_WAIT seconds, never longer: Exit should not freeze the window, and --quit gives up after 30 s.
        Whatever is still running then is cut short by the engines stopping; a row caught checking is
        "Accipio closed while checking this link" at the next start (card 161)."""
        self.worker.shutdown(wait=False, cancel_futures=True)
        deadline = time.monotonic() + CLOSE_WAIT
        for thread in list(getattr(self.worker, "_threads", ())):
            thread.join(max(0.0, deadline - time.monotonic()))
            if thread.is_alive():
                debug_log.note("closing: the queue's worker was still busy", seconds=CLOSE_WAIT)
