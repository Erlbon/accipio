# Changelog

Build numbers have the form `YYYY-MM-DD#NN`, as in the Redactor apps. Each new build has a section here.

## 2026-12-24#01 -- Clearer questions before something is deleted, and new user pages

- **The uninstaller says what it deletes.** "Yes" deletes the whole folder `%APPDATA%\Accipio` with your rules, settings and download list, and you cannot get it back. Files you downloaded stay, unless you saved them in that folder. Before, the question did not say this.
- **After an update, the installer says "download list".** It said "downloads", which could mean the files.
- **A failed video that you add again keeps its parts.** Both downloads got the same file name, so removing the failed one deleted the parts of the new one. The new download now gets a name of its own.
- **Undo unpacking in the right-click menu** now asks first, and says when the archive is no longer in its folder.
- **Undo for an unpacked archive** now says what it does: it deletes the unpacked files at once, not to the Recycle Bin, and keeps a file you changed.
- **Import… in the Rules window** says that **Replace mine** deletes all your rules, folders and groups, and that the file decides where your downloads go.
- **Reset to built-in…** under File Groups says that your changes to the built-in groups are lost.
- An error named a tab that does not exist ("Rules > Folders"). It now says "Rules > Places". Two other texts in the Rules window are simpler.
- **The README is shorter,** and the longer text has its own pages in `docs/`.

## 2026-11-28#09 -- The extension stays out of private windows, and "Download with Chrome instead" runs out

- **Nothing from a private window.** "Never incognito" held only for clicked downloads. With the extension allowed in private windows, "Download with Accipio" in the right-click menu and the popup's button still sent the private page's link to Accipio, which kept it in its list, with the cookies of your normal profile. Both now do nothing in a private window; the popup says why.
- **"Download with Chrome instead"** is now remembered in the browser's session storage for 30 seconds. Before, it was kept only in the extension's memory and never ran out: a link that never became a download (a 404, a page that opened in the tab) was left to Chrome the next time you clicked it, hours later; and when the browser stopped the extension's worker in between, Accipio took a download you had given to Chrome.
- Extension 0.1.7 (Chrome, Edge and the others load it from the folder as before). The Firefox file has to be signed again before this build can be pushed.

## 2026-11-28#08 -- The browser's key file, once more

- **Two starts at once on Windows.** The one that lost the race to write the key could find the winner's file refusing to open for a moment, just after it was put in place, and stop with "Permission denied". It now tries again for up to a second. Found when the test of eight starts at once failed once in the pre-push run.

## 2026-11-28#07 -- Five suspicions checked: three were real and are fixed

- **A download that finished as you closed Accipio is finished.** aria2 leaves finished downloads out of its saved queue, so a file that completed after the last look became "The engine lost this download", and Retry fetched it again as "name (1)". Checked with real aria2: it happened. Now such a row is complete when its file is there, aria2's `.aria2` file beside it is not, and the size is the one the server gave.
- **A failed start no longer leaves aria2 running.** When something went wrong after aria2 had started (a damaged queue, the window itself), aria2 kept running until it noticed Accipio was gone, without saving its queue the normal way. It is now stopped and the queue database closed before the error is shown.
- **Closing always finishes.** Each step of closing now goes on when an earlier one fails (the browser's pipe, the tray icon), so aria2 always saves its queue and the database is always closed. Exit waits at most 3 seconds for a link check that is still running, instead of up to 15 seconds or more with the window frozen; a row caught checking says so at the next start.
- **No extra header lines.** A cookie, referrer or browser name with a line break in it, from another Accipio or the browser, went to aria2 as it was, and aria2 sent the part after the break as a header of its own (checked with a local server: an `X-Evil: 1` line arrived). Line breaks and other control characters are now turned into spaces where links come in, and again in what aria2 is given.
- **"Download here" and Remove** were checked and cannot race: in the window, both go through the same queue worker, one after the other. A test now holds that in place.

## 2026-11-28#06 -- A stricter commit check, a cleaner uninstall, and a README that matches

- **The commit check looks at what is committed.** The pre-commit hook now also checks renamed files, copes with names that hold spaces, and checks the staged copy of each file instead of the one on disk, so a broken part staged with `git add -p` no longer slips through.
- **Uninstalling** also removes Firefox's host file (`no.erlbon.accipio.firefox.json`) when you keep your settings. The step that waits for aria2 to close no longer breaks on an apostrophe in the program folder (a Windows user called O'Neil), and `[` or `]` in it are no longer read as wildcards. Read and compiled here; the installer itself was not run.
- **README:** torrents are passed on to your torrent program, never downloaded; running from source registers the browser link for Firefox too.

## 2026-11-28#05 -- The window keeps moving, and the link between Accipios is harder to misuse

- **Cancel in the Add box stops its link checks.** The checks now run on a thread of their own, so pasting a series of 500 links no longer holds up progress, Pause, Remove or a download taken over from the browser. Cancel drops the checks still waiting, and so does taking a link out of the text.
- **The archive box no longer freezes the window.** What is inside an archive is read once, in the background, when it arrives; the box reuses it for the suggestion and for every hover over its buttons. Before, a big `.tar.gz` was decompressed on the window's own thread, again on each hover.
- **Pairing codes.** A code now has its three tries for each address that connects. Before, any three connections from anywhere on the network used the code up, and the real sender was told no code was shown. That message now also says the code may have run out or been used.
- **Forget closes an open line at once.** An Accipio you forgot could go on sending downloads over a connection it already had open.
- **A new pairing never replaces an Accipio already paired.** The collector refuses a newcomer that claims the id of a paired sender (to pair the same two again, forget it on the collector first); the sender refuses a collector that claims to be a paired one at another address.
- **The browser's key file** is written whole and put in place only if none is there yet, readable by you only on Linux and Mac. Before, Accipio and the browser's helper starting at the same moment could each keep a different key, and the browser could not reach Accipio until a restart.

## 2026-11-28#04 -- Files land where they should, and leave nothing behind

- **The debug log no longer holds a link's password or tokens.** In every link it writes, the user name and password are left out and each query value is replaced by its length (`?token=<3>`), so "Copy for bug report" is safe to paste.
- **A magnet link's name is only a name.** A magnet whose name was a path (`C:\Windows\notepad.exe`, `..\..\x.exe`) made the finished row point at that file, and the row menu offered to run it.
- **The Add box's folder is kept while a playlist waits for your yes.** Before, every video went where the rules said.
- **Long and odd file names.** A name over 200 characters keeps its extension (the cut is in the name before it), never ends in a dot or a space, and stays within 255 bytes for Linux and Mac. Invisible direction marks, which can make `gpj.exe` look like `exe.jpg`, are taken out.
- **Removing an unfinished video deletes yt-dlp's parts**, also after a restart: the `.part` and `.ytdl` files, a stream finished before the merge (`Title.f137.mp4`) and the merge's `.temp` file.
- **Unpacking.** A failed unpack no longer leaves an `.accipio-part` file and its folder. An archive with `README.txt` and `readme.txt` unpacks as a folder (the second becomes `readme (1).txt`) instead of failing.
- **A link that ends in ")" keeps it when the bracket belongs to it**, such as Wikipedia's `Dune_(novel)`. A link from the browser is taken exactly as given.
- **The content check.** UTF-16 text is no longer taken for an MP3 (a bare MP3 now needs two real audio frames), and a zip with one picture and a text file is no longer called a comic book (a comic needs three pictures or a ComicInfo.xml).
- **Progress never shows more than 100 %.** A video's size from yt-dlp is an estimate the download can pass.
- **The paste bar says "Paste links or drop a link here"**, and a dropped file that holds no link says so in the status bar instead of doing nothing.

## 2026-11-28#03 -- Fewer ways to stop or crash Accipio

- **A regular expression that cannot be read no longer stops downloads.** A Name or Video condition with "Regular expression" ticked and `*.pdf` or `(` in it, a rename line with `a{99999999999}`, or a time rule with `²` in it simply does not fit now. Before, every download that reached such a rule failed. The Rules window also refuses OK while a rule has such an expression, says which rule, and selects it.
- **One file that cannot be moved no longer freezes the list.** When a finished download turns out to be another type and its new folder cannot be reached (a drive gone, a file held), it stays where it is and Why Here? says so. Any trouble with one download no longer stops the others from updating.
- **If aria2 stops (a crash, an antivirus, Task Manager), Accipio starts it again**, and the downloads it had saved come back. A download it had not saved yet becomes an error you can retry, instead of freezing. Video downloads keep updating meanwhile.
- **Only one Accipio runs.** Two browser clicks while Accipio was starting could start two copies on the same list. A second copy now waits for the first and brings it to the front. When Accipio is slow to answer the browser, the download is no longer sent a second time.
- **Settings and rules files.** If rules.json or settings.json cannot be opened at start (an antivirus scan, say), Accipio tries again, and otherwise starts on the defaults without touching the file and without saving over it later; the status bar says so if you change something. A file that really is damaged, or has the wrong shape, is kept beside it as `rules.json.broken-<date>-<time>` (before: an older `.broken` was overwritten, and a wrong shape stopped Accipio from opening). Importing such a file says what is wrong.
- **A relative folder.** "Put all in" in the Add box now reads `%default%\Comics` and a plain `Comics` as folders under Default, as a rule's folder does; before, `Comics` meant a folder inside Accipio's program folder. The Rules window refuses OK while Default is not a full path, and a download whose folder is still not a full path fails with the reason instead of starting.
- **The Add box:** a series with a step of 0 (`[1-10:0]`) shows a message instead of a crash, and a huge range is counted at once before the "this makes N links" question, instead of freezing first.
- **Updating yt-dlp twice in one session** no longer deletes the copy in use, which broke YouTube downloads until a restart. The old copy is removed at the next start.

## 2026-11-28#02 -- No torrent behind your back, no cookies to another site

- **A link to a .torrent or .metalink file now only saves that file.** Before, aria2 then started downloading and seeding the torrent's content by itself, in the background, where the list never showed it. aria2 is now told not to follow such files, and its DHT, peer exchange and local peer discovery are off.
- **The site's cookies stay with the site.** When a link from the browser redirects to another host (a mirror, a CDN), the check no longer sends that host your login cookie, and aria2 is given the address the link ends at, without the cookie. A browser does the same. Retry looks again first when the download carries cookies.
- **aria2 no longer reads an aria2.conf of your own** that another download manager may have written (a proxy, certificate checks off, a command to run). On Linux and Mac (later) its password goes in a private file instead of on its command line. Not done: aria2's own session file in the config folder still holds the cookie of a download that has not finished (aria2 has no cookie setting per download); open item 168.
- **A server that answers with something that is not HTTP, or a link with a broken host name, now fails the row with a message.** Before, the row said "checking" until Accipio was restarted, and Retry did nothing.

## 2026-11-28#01 -- Built with the newest redactor_common

- Built with redactor_common 2026-11-28-01 (was 2026-11-08-02): the fixes from the redactor_common review of 27 November and every tag since 8 November. No change you can see in Accipio; all 735 tests pass with it.

## 2026-11-18#01 -- Settings in pages, tidier menus, and a list you can read at a glance

These are the fixes from the review of the menus and the UX of 2026-11-17.

- **Settings is no longer one long form.** A list on the left has six pages: Downloads, Video sites, Browser, Torrents, Notifications, Program. Under each control one plain sentence says what it does; before, much of that was only in tooltips. Number boxes and drop-downs are as wide as their content. Three labels now name their setting: "Video quality", "Finished downloads", "Notices and sounds".
- **"Downloads go to" and "Archives" in Settings are links** that open the Rules window on the right tab. The note about restarting stands under "Connections per file", where it belongs.
- **Other Accipios has its own line in the Tools menu** and is no longer a row in Settings. The window opens with one question, "This PC: sends to another Accipio / collects for others / both", and shows only that part. The question decides only what you see: picking "sends" does not switch accepting off, and the window says so if it is still on. Each part starts with its three steps in order, and "Copy Address and Port" is now a button beside the port.
- **The word is "Settings" everywhere,** in the Tools menu too (it said "Preferences…").
- **Status is the second column,** after Name, and all eight columns fit in the window at a first start. If you have arranged the columns yourself, your arrangement is kept.
- **Columns can be hidden:** View > Columns, or right-click the header. Name always shows.
- **The Rule column shows the rule's name** ("Archives") instead of its number, and keeps it when you reorder the rules later. Downloads added before this build still show the number. The number is in the tooltip and in Why Here?.
- **Menus.** A line that cannot be used is grey. The Downloads menu follows the selection: with nothing selected, the lines that act on a download are switched off, the same as in the right-click menu. Clear Finished moved from File to Downloads. New: Pause All and Resume All, in Downloads and on the tray icon. The right-click menu has "Open Link in Browser". Exit shows Ctrl+Q.
- **The list.** A paused download has a grey bar, so blue always means "moving now". An empty list says how to start. The yellow bar about the browser is pale in light mode. Each header is aligned as its column.
- **When something Accipio tries fails,** the problem stays at the bottom right until you click it; the click shows the whole text with a Copy button. Before, it was gone after ten seconds.
- **What Cancel cannot undo says so.** "Delete the log…" asks first, and the ffmpeg line says "installed just now" after Install ffmpeg.
- **Rules window:** the buttons under the lists are "+ New", "Copy", "Delete" on all four tabs (Copy is new on Places, File Groups and Site Groups), and all five tabs have the same background in dark mode.
- **Connect your browser** no longer has empty bands, and "Copy file" stands beside the Firefox paragraph.
- **Other Accipios on a small screen:** the two tables shrink and scroll, and the window never opens taller than the screen.
- The queue file gets a new column for the rule's name. An older Accipio will not open a queue file this build has used.

## 2026-11-17#12 -- An Accipio's address is copied and pasted, not typed

- **Settings > Other Accipios, on the collecting PC:** right-click an address in the list and pick "Copy Address and Port" (also Ctrl+C) or "Copy Address". A line at the bottom says what was copied.
- **On the sending PC,** paste it into the Address field. An address pasted with its port, such as `100.101.102.103:47610`, fills the port too when you leave the field or press Pair.
- **"Copy Code"** appears beside the countdown while a pairing code is shown.
- **The list of paired Accipios** has "Copy Address" on right-click (and Ctrl+C) for one that collects for this PC.

## 2026-11-17#11 -- Downloads that belong to another Accipio have their own colour

- **A violet tint marks every download another Accipio is involved in**. On the sending PC: the rows that are waiting for, sent to, finished on or failed on another Accipio. On the collecting PC: the rows that came from another Accipio. One colour for both directions. A selected row shows the normal blue selection instead. The tint is mixed from the palette in use, so it reads in dark and in light.
- **The words stay,** so the colour is never the only sign: the Status texts and the place's name in the Folder column are as before. On the collecting PC the Folder column now also names the sender after the folder: "Comics ← Laptop".
- **The progress bar of a download sent to another Accipio**: empty while it waits, a hollow bar with a violet outline once it is sent, filled violet when it finished there. Green now always means "the file is on this PC". A download that failed there has a hollow bar with a red outline: nothing was downloaded on this PC, so there is no part of the bar to fill.
- **The same mark in the Add box and in the Places list**: a link that will go to another Accipio has a tinted row in the Add box (a series row too, when all its links go there), and a place that is another Accipio is tinted in the Places list, with the tooltip "Another Accipio".
- Sorting by Folder on the collecting PC goes by the folder, not by who sent the file. Every header still resizes and sorts.

## 2026-11-17#10 -- The windows for sending downloads to another Accipio: Places, and Settings > Other Accipios

- **Third part of "send my downloads to the Accipio on another PC": the windows.** Everything is off until you switch it on. What is still to come is the real test between two PCs.
- **The Folders tab is now called Places.** A place is a folder on this PC, as before, or another Accipio. For the second kind you pick which paired Accipio it is (from a list, never typed), what happens while it cannot be reached ("Wait for it", the default, or "Download here instead"), and whether the site's login cookies go along (on unless you switch it off). A small note beside the machine says "connected" or "not reachable right now". A rule that points at such a place reads "another Accipio; its own rules choose the folder there".
- **Settings has a new row, Other Accipios, with a "Set up…" button.** The window it opens takes effect at once and has only Close.
  - *This PC collects:* a tick "Accept downloads from the Accipios paired below" (off until you tick it), the list of this PC's addresses with the name of each network (nothing is listened on until you tick it), the port, and "Show a pairing code", which shows a code that is good for five minutes, with the time left.
  - *This PC sends:* the collector's address, port and the code it shows, and "Pair".
  - *Paired Accipios:* the list, with Forget.
  - This Accipio's name, as the others show it.
- **An address that cannot be listened on is named,** in that window, in Settings and in the status bar at start. On a Python without pre-shared keys (older than 3.13) the whole window is switched off and says why.
- **Forget tidies up.** On the sending PC, a row that was "Sent" to an Accipio you have forgotten fails with the reason (how it went there can no longer be asked); Retry sends it again once the two are paired. On the collecting PC, finished rows from a forgotten sender are no longer kept back from the automatic clearing.
- **The Add box** shows the place's name ("Collector") for a link that goes to another Accipio, instead of a folder.
- **Rows without a folder** (waiting for, sent to or finished on another Accipio): "Show in Folder" is greyed out in the right-click menu, and "Why here?" starts with the place instead of an empty path. The archive box no longer offers another Accipio as a folder to unpack into.
- **Not tried yet:** two real Accipios talking (that is the next step, first two copies on one PC), Windows' own credential store, Windows Firewall's question the first time Accipio listens on a network address, and an installer build.
- **The port** the box starts at is 47610; it can be changed on each PC.

## 2026-11-17#09 -- Rules and the queue can send a download to another Accipio (still no window for it)

- **Second part of "send my downloads to the Accipio on another PC".** A place can now be a folder on this PC or another Accipio, and a rule can send downloads there. There is still no window to make such a place or to switch the listening on; that is the next build. Until then nothing changes in daily use.
- **What the sending PC does:** it checks the link as always (the rules need the real name and type), and when the rule that fits says "another Accipio" it hands the link over instead of downloading it. The other Accipio's own rules choose the folder there.
- **What the row shows on the sending PC:** "Waiting for Collector" while the other PC cannot be reached, "Sent to Collector" once it has the link, then "Finished on Collector, in Comics" or "Failed on Collector: reason". There is no live percent. A failure there gives the usual notice; a download that finishes there gives none.
- **Each such place has two choices.** "Send the site's cookies along" (on unless switched off): without it, links behind a login fail on the other PC. And what to do while the other PC is away or cannot fetch the link: wait for it (the default), or download here. "Download here" places the file by this PC's other rules, as if the rules that say "another Accipio" were not there; when no other rule fits, it goes to the Default folder.
- **Magnet links and .torrent files always wait** for the other PC, whatever the place says. A magnet link is sent over as a link, and the other PC's own Torrents setting decides what happens to it. No torrent is ever downloaded by Accipio itself, on either PC.
- **Remove on the sending PC** also stops and removes the download on the other PC when it is not finished there: at once, or as soon as the other PC is back. A file the other PC has finished is never touched from here. Retry on a row that failed there sends it again.
- **On the collecting PC,** a download that came from another Accipio says so in "why here?" ("Sent from Laptop"). Its finished row is kept, even when finished rows are cleared automatically, until the sending PC has heard how it went. An Accipio can ask about and remove only the downloads it sent itself, and a download that came from another Accipio is never sent on to a third.
- When the sending PC cannot check a link itself (a site blocked there), it goes by the name in the link, and still hands the link over when that name fits a rule for another Accipio.
- A folder chosen by hand in the Add box keeps the download on this PC. So does a file the browser had to download itself.
- Tried only by the tests: two stand-in Accipios on this PC talking over 127.0.0.1, with stand-in download engines. Not tried: two real machines, real downloads, a real torrent program, and anything in a window, since no window can make such a place yet.

## 2026-11-17#08 -- The line between two Accipios (the core only; nothing to see yet)

- **First part of "send my downloads to the Accipio on another PC".** This build holds only the inner workings (`accipio/core/link.py`); there is no window for it yet, and nothing in Accipio uses it. Rules that send downloads to another Accipio, and the windows for it, come in later builds.
- **How two Accipios get to trust each other:** the collecting PC shows a code of twelve letters and digits in three groups (like `K7QM-2XRD-9FHP`, without the look-alikes 0, O, 1, I and L). Typed into the sending PC, it works once, for five minutes, and three attempts end it. The two then agree on a long key, which is kept in Windows' credential store, never in a settings file.
- **Everything on the line is encrypted** with that key (TLS with a pre-shared key, from Python itself). An Accipio that is not paired, or one that has been forgotten, is refused.
- **The collecting PC listens only on the addresses you tick.** Nothing ticked means nothing listens.
- Accipio now needs the `keyring` package (it was not a requirement before), and Python 3.13 or newer for the link itself; on an older Python the rest of Accipio works and the link says plainly why it cannot.
- Tried only by the tests, between two stand-in Accipios on this PC (127.0.0.1). Not tried: two real machines, the real Windows credential store, and an installer build with `keyring` in it.

## 2026-11-17#07 -- Magnet links and .torrent files are passed on to your torrent program

- **Accipio can now pass torrents on.** It does not download them itself. **Settings > Torrents** has three choices:
  - **Leave them alone** (as before, and the default): a magnet link is refused, a .torrent file is kept as a file.
  - **Open them with the torrent program Windows uses**: works with any torrent program. That program decides where its files go.
  - **Send them to qBittorrent, saving where my rules say**: qBittorrent is started with the link or the file and told to save in the folder your rules choose. Accipio finds qBittorrent itself; Browse… picks another one.
- **A magnet link** can be pasted into the paste bar or the Add box. Its row is finished as soon as it is passed on, and "why here?" says where it went. For the rules it counts as a file named after the torrent with the ending `.torrent`, so a file group with the extension `torrent` and a rule for it choose the folder.
- **A .torrent file** that Accipio has downloaded is passed on when it finishes. The .torrent file stays where the rules put it, and with qBittorrent the torrent's own files are saved in that same folder.
- If there is nothing to pass a torrent to (no torrent program, qBittorrent not found), the row says so; a magnet link's row fails with the reason and Retry passes it on once that is fixed.
- Not tried with a real torrent program: no torrent was started on the PC this was built on. The qBittorrent option uses only `--save-path`, which has the same name in qBittorrent 4.6 and 5.
- Not yet: right-clicking a magnet link in the browser and choosing "Download with Accipio". That needs a new version of the browser extension, which comes with the next batch of extension changes. A magnet link you simply click still goes straight to your torrent program, as always.

## 2026-11-17#06 -- Firefox, for everyone

- **Firefox users can now add Accipio's extension.** It comes with Accipio as one file, signed by Mozilla: `extension-firefox\accipio-firefox.xpi` in Accipio's folder. On Firefox's Add-ons page (Ctrl+Shift+A), click the cogwheel, choose **Install Add-on From File** and pick it. The help page has the steps and, when it is open in Firefox, a link that installs it directly; Tools > Connect Browser shows the file and copies its path.
- Tried on 2026-11-17 in a real Firefox 160 with the signed file, installed for good as a user would: a clicked download was handed to Accipio, and a file a page built itself was saved by Firefox and then moved by Accipio. The link on the help page and installing by hand in a visible Firefox have not been tried.
- **Firefox keeps its own copy of the file.** After an update of Accipio, install the file again to get the extension that came with it. (The other browsers load the extension from Accipio's folder and only need their card reloaded.)
- The installer's last page and the README name Firefox too.

## 2026-11-17#05 -- The extension says what it needs

- The browser extension's own description, the line each browser shows in its list of extensions, now reads: "Hands the downloads you click to the Accipio download manager on this computer, which saves each file where your rules say. Needs the free Accipio app. Nothing is sent to any server." The old line did not say that the extension does nothing without the Accipio app. Extension 0.1.6; nothing else in it changed.

## 2026-11-17#04 -- Firefox: built and tried, waiting for Mozilla's signature

- **Accipio's extension now runs in Firefox**, from the same scripts as the Chrome one (`python tools/make_firefox_extension.py` writes Firefox's version to `dist\firefox` and a zip beside it). **It is not available to users yet:** Firefox only keeps an extension that Mozilla has signed, and that step is still to be done. Until then it loads only as a temporary add-on, which is gone when Firefox closes. Nothing in the help page or the installer mentions Firefox yet for that reason.
- Tried on 2026-11-17 in a real Firefox 160, hidden, with a fresh profile and a scratch copy of Accipio: a clicked download was handed to Accipio, which downloaded it while Firefox's own copy was stopped; and a file a page built itself (a "blob:" link) was saved by Firefox and then moved by Accipio. Mozilla's validator finds no errors.
- **How Firefox differs:** it has nothing like Chrome's moment before a download starts, so the hand-over happens just after. If Firefox is set to ask where to save, it has already asked. The browser's copy is stopped when Accipio takes the file, or deleted if a small file had already finished, so nothing ends up twice.
- Accipio registers its helper program for Firefox as it does for the others (a manifest of Firefox's own kind and a registry entry, both for this user only; the uninstaller removes the entry).
- **Settings > Browser's own files** reads Firefox's own settings too (each profile's folder and whether it asks where to save), and Firefox's company policies.
- What the Firefox extension passes on is declared to Mozilla, as it demands since November 2025: the addresses of a download and its page, and that site's cookies. They go to the Accipio app on the same PC and nowhere else. The browser's own details (its user agent) are not passed on from Firefox.
- The browser extension is now 0.1.5 (reload its card after updating). In Chrome and the others nothing changes for the user.

## 2026-11-17#03 -- Brave, Vivaldi and Opera GX

- **Accipio's extension also works in Brave, Vivaldi and Opera GX**, loaded by hand the same way, with no change to the extension. Tried on 2026-11-17 in real ones (Brave 1.99, Vivaldi 8.3, Opera GX 139), each with a fresh profile: the extension loads under the same ID and reaches Accipio. A full download by a click in those browsers has not been tried yet.
- **Accipio now knows which browser a download came from.** Vivaldi looks exactly like Google Chrome to an extension, and Opera GX like Opera, so Accipio's own helper program, which the browser starts, looks at which program started it. With that, a file one of these browsers saved itself is judged by that browser's own "ask where to save" setting, and the debug log names the browser.
- **Settings > Browser's own files** lists the profiles of all six browsers, and reads Brave's company policies as it does Chrome's and Edge's.
- The help page, the Connect your browser box, the installer and the README name all six.

## 2026-11-17#02 -- Edge and Opera

- **Accipio's extension works in Edge and Opera as it does in Chrome**, loaded by hand the same way (Developer mode, Load unpacked, the same folder). No change to the extension was needed. Tried on 2026-11-17 in a real Edge 157 and a real Opera 140, each with a fresh profile: the extension loads under the same ID, reaches Accipio, and has everything it uses for the hand-over. A full download by a click in those browsers has not been tried yet.
- The help page, the Connect your browser box, the installer and the README now name all three browsers. The help page shows the extensions address of the browser it is open in (`edge://extensions`, `opera://extensions`); `chrome://extensions` works in all three.
- **Settings > Browser's own files** now also reads Opera's own settings (where it saves, whether it asks where to save), and a file Opera saved itself is treated by Opera's setting, not Chrome's. No company policies are read for Opera.
- Brave and Vivaldi call themselves Chrome, so Accipio takes them for Chrome and reads Chrome's settings for them. They have not been tried.

## 2026-11-17#01 -- Files the browser has to download itself are filed by the rules

- **Some files only the browser can fetch, and they used to stay in its own download folder, untouched by your rules.** The first kind is a file a page builds itself (an export button, a "blob:" link): it exists only inside that tab, so Accipio cannot download it. The second is a download the site refuses Accipio, which Chrome then finishes. Now the extension tells Accipio when Chrome has saved such a file, and Accipio moves it to where the rules say and lists it as finished. "Why here?" says where it came from. Seen with OCR text files built inside a Library of Congress tab.
- **Settings > Browser's own files** switches this off; it is on by default. Off: such files stay where the browser saved them.
- **A file you placed yourself stays where you put it.** Accipio now reads Chrome's and Edge's own settings (only reads, never changes): when the browser is set to "Ask where to save each file", you chose the place, and the file is listed but not moved. Where that cannot be known (the browser's profiles differ, or its settings cannot be read), a file whose name differs from the one the browser proposed counts as placed by you.
- **Settings shows what each browser is set to do**, one line per profile: where it saves, whether it asks where to save, and anything your organisation has fixed by policy (the download folder, the Save As question, blocked downloads).
- Nothing is overwritten (a taken name gets " (1)"), a file that cannot be moved stays where it is and its row says why, and an archive goes through the archive trial like any other. Incognito downloads, "Download with Chrome instead" and downloads made while the takeover is switched off are left alone, as before.
- A "data:" link's content is no longer sent to Accipio for the debug log, only its first few characters (such a link holds the whole file).
- **The browser extension is now 0.1.4: reload its card on chrome://extensions after updating**, or none of this happens.

## 2026-11-08#03 -- Run a downloaded program from the list

- **Right-click a finished program and pick "Run setup.exe"** (the name of the file you downloaded). The same line says "Open" for any other finished file, and it is also under Downloads > Open. It does what a double-click on the row already did, which is to start the file the way Windows would, with Windows' own warning for a file from the internet. "Programs" means the file types the Programs rule uses (exe, msi, msix, bat, ps1 and so on).

## 2026-11-08#02 -- Updates get through when GitHub's download address fails

- **Help > Check for Updates no longer stops at a GitHub download error.** On 2026-11-08, github.com's release downloads answered "504 Gateway Time-out" for almost two hours while GitHub's API served the same files. The update check now fetches the release's manifest and installer through the API when their usual address fails; each file is still checked against the checksum GitHub lists for it. This helps updates from this build on: a copy updating from an older build still uses the old way once.
- Built with redactor_common 2026-11-08-02 (also: a failed release gate stops the programs it started).

## 2026-11-08#01 -- The fix in 2026-11-07#13, released

- Built with redactor_common 2026-11-07-13: its detached release run no longer breaks the installer build, which stopped #13's release before anything was published. Nothing in Accipio changes beyond #13.

## 2026-11-07#13 -- A video resumed soon after a pause no longer gets stuck

- **A video could hang as "active" with nothing downloading** when it was resumed just as its pause took hold: Resume saw the paused download still winding down, counted on it to carry on, and started nothing. A busy PC widens that moment. Every Resume now starts the video again; the new start waits until the old one has let go, so the two never write the same file.
- A Resume clicked before the download had noticed the pause was ignored, and the video ended up paused. It now goes on.
- Built with redactor_common 2026-11-07-12 (its release tool can run on its own, `--detach`; nothing in Accipio's window changes).

## 2026-11-07#12 -- Every dropped connection is caught, and logged

- aria2 can drop the connection in two ways: while Accipio reads its answer, or while Accipio is still sending the request. #11 caught only the first. Both are now treated alike: a read is tried again, and a new download is checked and, if aria2 does not have it, sent again.
- With the debug log on, each drop writes an "aria2 dropped" line: which call, which try, and what happened next (tried again, aria2 had it, sent again, or gave up). That shows how often aria2 drops connections on your PC, and when. It happened for about one in five downloads there, but only once in about 2,300 calls in a test here with a real aria2 downloading at full speed, so something on that PC makes it far more frequent.

## 2026-11-07#11 -- A download no longer goes back to Chrome when aria2 drops the connection

- **A download from the browser could open Chrome's own download window** when aria2, Accipio's download engine, dropped the connection just as the download was handed to it (seen in the debug log as "engine refused ... aria2 dropped the connection during addUri"). Accipio could not tell whether aria2 had it, so it left the download to Chrome rather than risk fetching it twice. Now Accipio gives each download its own id first: after a dropped connection it asks aria2 for that id and sends the download again only if aria2 does not have it. The same goes for starting a download over.
- Built with redactor_common 2026-11-07-11 (its release tool's fixes; nothing in Accipio's window changes).

## 2026-11-07#10 -- Notices in the debug log

- With the debug log on, each notice writes one line: which notice, its sound, whether Windows showed it or the tray's message had to, and whether a sound file of yours was played (or kept quiet while Windows held notices back). A click on a notice is noted too.

## 2026-11-07#09 -- A sound of its own for each notice

- **Added, finished and failed downloads now sound different.** Settings > Notify when has one line per notice: a checkbox, its sound and a **Play** button. The sounds are Windows' notification sounds (by default: Windows' notification for added, New mail for finished, Reminder for failed), No sound, or **A sound file…** of your own (.wav).
- Accipio now hands its notices to Windows itself, not through the tray, so Windows plays only the sound picked for that notice. Before, Windows played its one notification sound for every notice. Do not disturb and the switches under Windows Settings > System > Notifications > Accipio apply as for any app. A sound file of yours plays beside a silent notice, and keeps quiet while Windows holds notices back. Clicking a "finished" notice still shows the file in its folder.
- Windows needs to know Accipio by name for this, so Accipio writes one registry key, `HKCU\Software\Classes\AppUserModelId\Erlbon.Accipio`, which the uninstaller removes. If Windows cannot show the notice, Accipio uses the tray's message as before.
- The program is about 1.2 MB larger (PyWinRT, the library that talks to Windows' notices).

## 2026-11-07#08 -- The release gate runs Accipio

- Releases are now tested the way you hit today's problems by hand (redactor_common 2026-11-07-09). Before a release is offered, the previous Accipio runs, minimized and with a scratch profile, while it updates itself. It has to stop by itself (no program closed by force, as the installer's log shows). Then the new Accipio has to start, run for 20 seconds without a crash log, and stop when asked.

## 2026-11-07#07 -- A zip of comics follows the Comics rule

- **A comic pack from getcomics.org (a .zip of .cbz files) asked what to do, although the Comics rule said "archives are unpacked as a folder there".** That choice applied only to downloads the rule itself matched, and a .zip is not a comic. Now, when no rule with an archive choice matches the archive's own name, Accipio looks at the files inside. If they land under one rule with an archive choice, and they are more than half of the archive by size, that rule's choice is used, in that rule's folder. A cover or an .nfo goes along. If more than a tenth of the archive would land under another rule (comics and ebooks together), Accipio asks, and the debug log says which rules and how much of each.
- "Unpacked as a folder" never wraps a pack that already has one folder inside in a second folder of the same name. Choose "sorted by the rules" on the Comics rule to put the comics straight into the Comics folder, with no folder for the pack.
- Rules > Archives says this under its list of rules.

## 2026-11-07#06 -- A debug log

- **Preferences > Debug log** (off unless you switch it on) writes `debug.log` in Accipio's folder, with one line for each thing Accipio saw or decided. That covers what the browser offered, and each download the extension left to Chrome without asking Accipio, with the reason. It also covers how long each check of a link took and what it found, which rule placed it and why, and the answer sent back to Chrome (taken, or why not, including "took too long"). The end of each download is there too, and for an archive, why it was unpacked or why Accipio asks.
- Cookies and other header values are never written, only that they were there. The log stays under 5 MB, with one older file beside it, and **Delete the log** removes both.
- **Help > Open Debug Log** shows it. **Help > Copy Debug Log for a Bug Report** puts the version, how this copy was installed and the last 400 lines on the clipboard.
- The browser extension is now 0.1.3. Chrome loads the new version the next time it starts, or reload it on the extensions page.

## 2026-11-07#05 -- Choose when finished downloads leave the list

- **Settings > Finished** replaces "Keep finished downloads in the list after a restart" with four choices: keep them until you clear them, clear them at the next start (the default, as before), clear them a number of minutes after they finish (15 unless you change it), or clear them as soon as they finish (after a few seconds, so the "finished" notification still comes). Your old setting carries over.
- Only the list is cleared: the files stay where they were saved. An archive still waiting for your choice stays until you have made it. Edit > Clear Finished works with every choice.

## 2026-11-07#04 -- Installing over a running Accipio, and the first start after it

- **Installing over a running Accipio no longer closes it, or aria2, by force.** The installer already asked Accipio to stop the way File > Exit does, but then waited only for Accipio itself. aria2 takes about four seconds longer to exit, so Windows found it still running and closed it. The installer now waits, for up to 30 seconds, until no program in Accipio's folder is running (redactor_common 2026-11-07-07).
- **The first start after such an install could crash** with "An existing connection was forcibly closed by the remote host": aria2 answered once and then dropped the connection while Accipio read the download list. A dropped connection is now tried twice more for anything that only reads. If it stays down, Accipio says it cannot start its download engine instead of showing the crash dialog. A call that changes something (adding a download) is never sent twice.

## 2026-11-07#03 -- The first release offered through the update framework

- The same program as 2026-11-07#02 (below, a pre-release). This one went through the full release gate before anyone was offered it: a copy of 2026-11-07#02 was installed in a scratch folder, updated itself to this release with its own Check for Updates code, reported the new version, and uninstalled cleanly.
- Copies of 2026-11-06-04 and -13: install this release once by hand with the installer from the release page. After that, Check for Updates installs updates itself.

## 2026-11-07#02 -- Updates through the family's update framework (pre-release)

- **Check for Updates no longer guesses.** Accipio now uses the update framework every app of the family shares (redactor_common 2026-11-07-05). Each release carries `update-manifest.json`, which names the exact installer and zip with their sizes and checksums, and each copy knows how it was put on the PC: the installer marks its copy as installed, and the zip's copy says it came from the zip. An installed Accipio downloads the installer the manifest names, checks it, closes and is updated and started again.
- **Every "cannot update" says why**, in the update box, next to Open Download Page, with a Copy Details button. That covers a copy from the zip, a release from before the framework, and a download that does not match its checksum.
- **New releases are tested before anyone gets them.** A release is first published as a pre-release. The previous release is installed in a scratch folder and has to update itself to the new one with its own updater, then uninstall cleanly. Only then does the release become the one Check for Updates offers.
- `Accipio.exe --version`, `--check-update` and `--update` answer from the command line, and `REDACTOR_CONFIG_DIR` points Accipio at a scratch profile.
- Accipio's own update code is gone, and releases no longer carry the extra `accipio-setup.exe`. Copies of 2026-11-06-04 and -13 cannot update to this release by themselves (they look for a file name no release has); install it once by hand with the installer from the release page. From then on, Check for Updates installs updates itself.

## 2026-11-07#01 -- (not released)

- The first build on the update framework; its release stopped at the build step (the release tool could not start `build_exe.bat`). Everything it held is in 2026-11-07#02.

## 2026-11-06#14 -- Check for Updates installs again (not released; replaced by 2026-11-07#02)

- **An installed Accipio only offered "Open Download Page"** since 2026-11-06-04. The shared update code (redactor_common 2026-11-06-01) learned to recognise installed copies on its own and then looked for a file called `accipio-setup-setup.exe`, found none it could verify, and gave up on installing. Accipio now keeps to its own installer flow, so **Update Now** downloads `accipio-setup.exe`, checks it and runs it, as before.
- (Planned here: releases would also carry the installer under the odd name. Decided 2026-11-07: no such bridge file; those copies are updated by hand once.)

## 2026-11-06#13 -- Examples under the fields, not in them

- **Grey example text inside empty fields looked like real values** (a file group's Names showed `*invoice*, *Vol.??*` although it had none). In the Rules window an empty field now stays empty, and its example is a small grey line under it: folders, file groups, site groups, a rule's name, the conditions under More conditions, and the time window's cron line. The renamer shows one example line under its rows instead of one in every row.
- Prompts that nobody takes for a value stay inside their fields, such as "Paste a link to see which rules hit…".

## 2026-11-06#12 -- Uninstalling and updating stop Accipio properly again

- **Uninstalling a running Accipio failed** since the window's X hides it to the tray (#09): the uninstaller's close request only hid it, so after a wait it gave up, left Accipio running and left its files behind. An update closed it by force instead, which skips saving aria2's download session.
- **New: `Accipio.exe --quit`** stops the running Accipio the way File > Exit does and waits until it is gone. The uninstaller uses it, then stops by force only what is still running after 20 seconds; the installer uses it before replacing files when the installed build knows it (this one onward).

## 2026-11-06#11 -- A playlist downloads only after you say yes

- **A video link that comes from a playlist is just that video.** A YouTube link such as `watch?v=…&list=…` used to fetch every video in the list. Now the video starts at once, and Accipio comes to the front and asks: **Just this video** (the default; Esc gives it too) or **All N videos**. The list is looked up beside the queue, so other links are not held up while it is counted.
- **A YouTube Mix is never offered.** A link with `list=RD…` is YouTube's radio list around a song, which it keeps extending (371 to 1,954 videos for the same song), so such a link is simply its video, with no question.
- **A link to a playlist itself waits for a yes.** It shows as one row and nothing downloads until you answer **Download all N** or **Don't download** (the default). A waiting playlist is asked about again after a restart.
- **A playlist row ticked in the Add box** counts as the yes, so there is no second question.
- **"Always just the video, don't ask again"** in the box switches the question off; Settings > Playlists switches it back on. A link to a playlist itself always asks.

## 2026-11-06#10 -- A new icon: a glove reaching to catch

- **Accipio has a new icon**: a work glove reaching to catch, on a teal tile. The old one, an arrow dropping into a tray, looked like a setup program still running.
- **The installer has an icon of its own**: the same glove with a small box in the corner, so `accipio-setup.exe` and Accipio itself can be told apart. The Chrome extension's icon changes with the app's; reload its card under chrome://extensions to see it.

## 2026-11-06#09 -- Closing the window keeps Accipio running in the tray

- **The window's X (or Alt+F4) now hides Accipio to the tray** instead of quitting, so downloads go on and the browser can still hand files over. The first time, a notification says so. Click the tray icon to bring the window back.
- **To quit**, use File > Exit (Ctrl+Q) or right-click the tray icon and choose Exit. Updates, Restart and Windows shutting down still close Accipio as before. Where the desktop has no tray, the X quits as it used to.

## 2026-11-06#08 -- Downloads work on a PC without IPv6

- **vikingfile downloads failed** with "Network problem has occurred. cause: A socket operation was attempted to an unreachable network". The file sits on a storage server with an IPv6 address; on a PC with no IPv6 route the download engine tried that address and gave up, where Chrome quietly used IPv4. Accipio now checks at start whether the PC can reach IPv6 at all (nothing is sent) and, if not, keeps the engine on IPv4.

## 2026-11-06#07 -- A link that is a web page says so

- **A link that turns out to be a web page is no longer downloaded as if it were the file.** A file hoster's link (vikingfile and the like) is a page you click through first, often past a captcha; Accipio used to save that page under the file's place. The row now fails with "this link is a web page, not a file…", and the Add box shows the same. A page asked for by name (`….html`) or handed over by the server as a file still downloads.
- **Downloads > Open Link in Browser** (also on the right-click menu) opens a row's link in your browser.

## 2026-11-06#06 -- A rule's folder is hard to miss

- **The rule list says where each rule sends its files**: "6  Comics  → Comics". A rule that goes to Default, or to a folder that no longer exists (which also means Default), shows in amber.
- **The "go to" row** has a bold label and shows the full path the files land in today. While it is Default (or a missing folder) it says so in amber: "D:\Downloads — the same place as no rule at all. Pick a folder?" A comics rule left on Default had sent comics to Default unnoticed.

## 2026-11-06#05 -- Archives get a tab of their own in the Rules window

- **Rules > 5 · Archives** now holds the archive trial: the switch for looking inside zips and tars, what happens to an archive once its files are out, and a list of the rules that already say what to do with one. It was under Settings, where it was hard to find; Settings now only points to the tab.
- Switching the trial on shows each rule's "and archives are" choice at once, without reopening the window. Cancel leaves the trial as it was.

## 2026-11-06#04 -- shared part moves to redactor_common 2026-11-06#01

- redactor_common's menu items no longer pass Qt's "checked" flag into the action they call. That flag is what crashed File > Add Links and View > Show Done (fixed here in #01 and #02); now no menu item can hit it again. No visible change.

## 2026-11-06#03 -- ffmpeg under Settings

- **Settings has an ffmpeg row** under "Video sites". It shows the ffmpeg Accipio uses, or says in amber that none was found and what that costs (lower quality from video sites, no mp3).
- **Install ffmpeg** (shown only when none is found) installs it with winget, the same way the installer offers to, under a progress box whose Cancel stops it. The row and the video downloads use it at once, without a restart.
- **Browse…** picks an `ffmpeg.exe` of your own; **Find automatically** (shown only while one is picked) goes back to searching. A picked file that is later deleted is ignored and the search takes over.
- The greyed-out ffmpeg line at the bottom of Settings is gone.

## 2026-11-06#02 -- View > Show All, Active, Done and Failed work again

- **The View menu's filters (Ctrl+1 to Ctrl+4) crashed** the same way as Add Links: the menu's on/off state was taken for the filter's name. The filter chips above the list were never affected. Tests now click every one of these menu items, and the Rules window's group drop-downs, which turned out fine.

## 2026-11-06#01 -- File > Add Links works again

- **File > Add Links… (Ctrl+N) crashed** with "setPlainText … unexpected type 'bool'": the menu passed its on/off state along as the text of the Add box. It opens the box again, with the paste bar's links or the clipboard's.

## 2026-11-05#06 -- The taskbar button shows the downloads

- **A progress bar on Accipio's taskbar button** for all unfinished downloads together. It is in your Windows accent colour while they run (Windows 11 picks the colour), yellow when all are paused, and red when a download failed while the window was in the background. It stays red until you bring Accipio to the front. When no size is known, as with some videos, the bar slides.
- **A badge on the button** counts the running downloads, or the paused ones when nothing runs, up to "9+".
- **The window title says the same in words**, so hovering the taskbar button or the tray icon shows "Accipio – 3 downloading, 45%", "2 paused" or "1 failed".

## 2026-11-05#05 -- Release

Everything since 2026-11-04#06, in one release:

- No Save As box for downloads Accipio takes (#01).
- Series of links, such as `saga-[001-150].cbz`, in the Add box (#02).
- A download Chrome hands over is checked before Chrome lets go of it; downloaded files carry Windows' "from the internet" mark; the speed limit is a real total (#03).
- Archives: look inside, then decide, as a trial switched on under Settings > Archives (#04).

After updating, press the reload button on Accipio's card in `chrome://extensions` so Chrome picks up extension 0.1.2.

## 2026-11-05#04 -- Archives: look inside, then decide (trial)

- **A trial, off until you switch it on:** Settings > Archives, "Look inside downloaded zips and tars and ask what to do".
- **A finished .zip or .tar shows what is inside**, in a box under the list: "tool.zip: 3 files inside. What now?", where each file would go, and three buttons: **Unpack as a folder in** (a folder you pick; everything stays together in `<folder>\<archive name>\`, a program with its readme), **Sort them** (each file goes through your rules as if downloaded on its own; what no rule fits goes to `Default\<archive name>\`) and **Keep packed**. Hover a button to see where the files would go.
- **The suggested button comes first**, chosen from the contents: a program inside means "as a folder" (in the folder your rules give the program); files your rules all know mean "sort them"; anything else stays packed until you say.
- **"Do this every time for Archives from <site group>"** turns your choice into an ordinary rule at the top of your rules. A rule can also say it in the Rules tab: *go to* a folder *and archives are* kept packed / unpacked as a folder there / sorted by the rules. Such archives are unpacked at once, and the box then says what happened, with **Undo**.
- **Undo** (also in the row's right-click menu) removes the unpacked files and the folders it made, and the archive waits for a choice again. A file you changed since is kept.
- **After unpacking** the archive is kept, or moved to the Recycle Bin (Settings > Archives).
- **Only real archive endings are opened**: .zip, .tar, .tar.gz/.tgz, .tar.bz2, .tar.xz. Files that are zips underneath (.cbz, .epub, .docx, .jar, .apk) never are. rar and 7z come later, through 7-Zip.
- **Safe by design:** no file inside can land outside its folder (`..\`, absolute paths and drive letters are taken apart), nothing is overwritten, an archive that would unpack to more than 50 GB or 20,000 files is left packed, a password-protected or damaged one says so on its row, a failure halfway leaves nothing behind, and every unpacked file carries Windows' "from the internet" mark as the archive did.

## 2026-11-05#03 -- Safer hand-over from Chrome, Windows' download warning, one speed limit

- **Downloaded files carry Windows' "from the internet" mark**, as files Chrome saves do. A program downloaded through Accipio now gets the SmartScreen warning before it runs, and a downloaded Office document opens in Protected View. Before this, a program Accipio took from Chrome ran without any warning. Drives that cannot hold the mark (FAT32 sticks, some network shares) keep the file as it is, as with Chrome.
- **A download Chrome hands over is checked before Chrome lets go of it.** Accipio used to say yes as soon as the link was in its list, and Chrome then threw its own copy away; if Accipio's own request failed (a link that works only once, a download made by a form, a site that refuses anyone but the browser) the file was gone and only an error row was left. Now Accipio answers only once its own request worked; otherwise Chrome simply downloads the file itself. If the check takes more than 8 seconds, Chrome keeps the download too.
- **The total speed limit is a total.** Each video used to get the whole limit on its own, on top of the direct downloads; three videos and a file could run at four times the limit. The limit is now shared between direct downloads and videos by how many run in each.
- The extension is version 0.1.2: reload Accipio's card in `chrome://extensions` after updating.

## 2026-11-05#02 -- Series of links: saga-[001-150].cbz

- **One link can stand for a whole series**, as in curl and DownThemAll: `page[1-20].jpg`, `img[001-150].png` (leading zeros kept), `v[1-100:5].zip` (a step), `[a-z].pdf`, `{intro,main,outro}.mp3`, and combinations such as `s[1-3]/e[01-10].mkv`. Ordinary links that happen to hold brackets (an IPv6 address, `?ids[]=4`) stay one link.
- **A series opens the Add box**, from the paste bar, Edit > Paste Links or a drop, so nothing starts unseen. It shows as one folded row with one tick, one folder and a summary ("148 ready · 2 failed"); click its name to unfold it and untick single files, double-click its folder to send the whole series elsewhere. Links that do not exist are left out by themselves. The links are checked one at a time, so a site is not flooded.
- **A series of more than 1,000 links asks first**, since one typo can make millions.
- In the Add box, links going to the Default folder say "Default" (it said "base folder").

## 2026-11-05#01 -- No Save As box for downloads Accipio takes

- With Chrome's "Ask where to save each file before downloading" switched on, Chrome opened its Save As box even though Accipio had already taken the download. The extension now takes downloads over before Chrome picks a name, so the box no longer opens for them. A download Accipio does not take (Accipio not running, a link it cannot use, the takeover switched off) goes on in Chrome as before, Save As included.
- The extension is version 0.1.1. After updating Accipio, press the reload button on Accipio's card in `chrome://extensions` (or restart Chrome) so Chrome picks up the new version.

## 2026-11-04#06 -- One folder per older rule, whichever version it came through

- A rule with a typed folder and a subfolder that already went through 2026-11-04#04 (which named the folder but kept the subfolder) now ends with one folder, the named one extended by the subfolder, instead of that folder plus a second one beside it. A folder another rule also uses is left alone and the rule gets a folder of its own.

## 2026-11-04#05 -- A rule is one sentence

- **The Rules tab reads as a sentence:** *Rule* name; *if downloaded from* site groups; *files that are* file groups; *go to* a folder; then *after downloading, rename*. Site groups and file groups are picked from a list and shown as chips (several allowed, ✕ to remove); nothing is typed. No site group means anywhere, no file group means any file.
- **More conditions** (name, size, time of day, source, video channel and the like) are folded away until you open them.
- **Rename lines** sit right in the rule, one row each (pattern → new name, with ↑ ↓ ✕ for their order), with **Try a name** under them.
- **The first rule that fits wins.** "Stop / Continue to the rules below" is gone, and so are the marks for it in the list.
- **No more "+ subfolder" or "except" on a rule.** A different place is a folder of its own in the Folders tab; leaving extensions out is done in the file group.
- **The rule list is narrower**, so the rule itself gets the room.
- **Older rules are brought up to date** when the Rules window or Accipio opens, keeping where their files land: a subfolder becomes a folder of its own, an "except" list becomes a copy of the file group without those extensions ("Video without ts"), and Continue goes.

## 2026-11-04#04 -- One Default folder to start with

- **A new setup starts with one folder, Default, and no rules**: everything goes to Default until you write a rule. No folders (Video, Books, Comics...) or rules are filled in for you any more. The built-in file groups are still there to use.
- **Default is set in Rules > Folders**, at the top. It is the folder that used to be "Base folder" in Preferences (Preferences now just says where it is). It cannot be renamed or deleted, and no other folder may be called Default.
- **New folders start as `%default%\<name>`**, under Default, so they follow it when Default moves. `%default%` alone is Default itself; a plain relative path still means the same as `%default%\...`. Browsing to a folder inside Default writes it this way too.
- A rule can pick **Default** as its folder.
- Setups that already have rules or folders keep them as they are.

## 2026-11-04#03 -- Check for Updates and Credits

- **Help > Check for Updates** works (it was greyed out). It asks GitHub for the newest release and, when there is one, shows what changed with **Update Now**, **Skip This Version** and **Not Now**. Update Now downloads the new installer, checks it against the checksum GitHub lists, and runs it: Accipio closes, is updated and starts again, and downloads carry on. A copy run from the zip or from source gets **Open Download Page** instead.
- **Preferences > Updates:** "Check for a new version once a day" (off unless you switch it on). Nothing about you or your files is sent.
- **Help > Credits** works: what Accipio is built on (aria2, yt-dlp, PyQt6 and Qt, Python and the rest) and their licences.
- Each release also carries the installer as `accipio-setup.exe`, the name the update check looks for. `build_exe.bat` makes that copy.

## 2026-11-04#02 -- Folders, file groups, site groups and a renamer

- **The Rules window has four tabs**, in the order you set things up: **Folders**, **File Groups**, **Site Groups** and **Rules**. The test box sits under all four and has a new field for the page a link was clicked on.
- **Folders** are named places, with tokens (`D:\Comics\_Inbox\{yyyy}-{MM}`); a relative one is under the base folder. A rule picks a folder from a list, so changing a folder moves every rule that uses it. Each folder shows where it points today and which rules use it. A folder still in use cannot be deleted.
- **File Groups** are what a download is: extensions (`cbz, cbr`) and name wildcards (`*invoice*`); any one is enough. The built-in groups (Video, Audio, Images, Documents, Ebooks, Comics, Archives, Programs) can be edited (move `iso` out of Archives, say), and **Reset to built-in** puts them back.
- **Site Groups** (optional) are where a download comes from. A site matches the page you clicked on, the file's own address, or either, so a link site whose files sit on hosters is caught through its page.
- **Rules** say "in file group Comics, except cbt", "from site group Comic sites", and so on. Renaming a folder or group renames it in every rule.
- **The renamer** is the last part of a rule: lines of "if the name contains *regular expression*, rename to *template*", with the pattern's groups as `{1}`, `{2}`… The first line that fits renames the file; with none, the name is kept (before, a rule's rename changed every file it caught). A **Try a name** field shows the result as you type. A rename from an older version becomes a line that fits every name, so it keeps working.
- **Books and comics have their own folders** by default (Books and Comics).
- **Export… and Import…** in the Rules window save the rules, folders and groups to a file and load them on another PC. Importing can add to yours (a folder or group of theirs with a name you use arrives as "Name (imported)") or replace yours.
- Rules from older versions that typed a folder path get a named folder for it the first time this version starts.
- **Connecting the browser:** until the extension has talked to Accipio once, a bar across the window says so and opens a box with the three steps and buttons that copy `chrome://extensions` and the extension folder. **Tools > Connect Browser** opens it any time. The extension now greets Accipio when it is installed and when the browser starts, so the bar goes by itself.
- **The installer** no longer tries to open Chrome's extensions page (Chrome refuses that to other programs, so it opened a plain window): it offers a help page with the steps and copy buttons instead. When Free Download Manager, Internet Download Manager or a similar program is installed, its last page says to switch one of the two browser extensions off. It never changes the other program.
- **Tools > Update yt-dlp** tries again for a few seconds when Windows briefly refuses to move the new copy into place (a virus scanner still reading the fresh files); it used to fail at once.

## 2026-11-04#01 -- A Windows installer

- **`Accipio-<build>-windows-x64-setup.exe`** installs Accipio for your user only (`%LOCALAPPDATA%\Programs\Accipio`, no admin rights), with a Start menu entry and an optional desktop icon, and points Chrome and Edge at it. The zip stays for those who would rather not install.
- **Options in the installer:** start Accipio (minimized) when you sign in to Windows, off unless ticked; and install ffmpeg with winget, offered only when no ffmpeg is found.
- **The browser extension:** the last page offers to open the extensions page and the extension's folder, and says what to click there. Shown on a first install only.
- **Updating:** run a newer installer. It closes a running Accipio (and its aria2), replaces the program folder and keeps your rules, settings and downloads.
- **Uninstalling** (Windows' Settings > Apps) closes Accipio, removes the browser link and the sign-in entry, and asks whether to delete your rules, settings and download list as well (kept unless you say yes).
- `Accipio.exe --register` points the browsers at Accipio and quits (the installer runs it); `--minimized` starts with the window minimized.
- ffmpeg installed by winget is found even when Accipio was started before winget changed PATH.
- `build_exe.bat` also builds the installer when Inno Setup 6 is installed (`installer\accipio.iss`).

## 2026-11-02#01 -- Update yt-dlp from the Tools menu

- **Tools > Update yt-dlp…** fetches the newest yt-dlp from PyPI, so video sites keep working without a new Accipio build. It also fetches the yt-dlp-ejs version that yt-dlp asks for (it handles YouTube's JavaScript checks). Each file is checked against PyPI's SHA-256 before anything is unpacked. A progress box with a working Cancel shows while it runs; a failure is told in plain words and changes nothing.
- The new yt-dlp goes into `yt-dlp\<version>` in Accipio's folder and is used from the next start; Accipio offers to restart (downloads carry on afterwards). It is used only while it is newer than the copy inside the exe: a later Accipio build with a newer yt-dlp wins, and the old update is deleted.
- **Help > About** shows the yt-dlp version in use, and `yt-dlp\in-use.txt` says which one was loaded and from where.
- **The "Run" field in the rules editor is hidden** until commands actually run. A command already saved with a rule is kept.
- **The build works again:** `build_exe.bat` failed at `pip install .` because setuptools found both `accipio` and `extension` as packages; only `accipio` is installed now. The exe carries yt-dlp's version information so updates can be compared with it.

## 2026-10-29#05 -- A softer look

- **Rounded corners everywhere:** buttons, the paste bar, text fields, drop-downs and spin boxes, the tables and lists (in a rounded frame with a flat header), the group boxes in the rules editor, menus and tooltips. The filter buttons are pills, filled when chosen.
- **Progress is a rounded bar** with the percentage beside it: the accent colour while downloading, green when done, red when failed.
- **Quieter lines:** borders, hover shades and the slim rounded scrollbar are mixed from the theme's own background and text colours, so light mode is as soft as dark (the theme's standard border colour is near-black in light mode). Rows are a little taller.
- Every window gets it: the main window, the Add box, the rules editor and Preferences.

## 2026-10-29#04 -- Accipio's icon

- **The icon:** a white arrow landing in a tray, on a blue tile. It is on the exe, the window, the taskbar, the notification-area icon and the notifications, and on the browser extension's toolbar button and extensions page.
- `accipio/gui/appicon/accipio.svg` is the master; `python tools/make_icons.py` makes the .ico (seven sizes, each drawn from the SVG so the small ones stay sharp), a 256-pixel PNG and the extension's icons. They are committed, so a build needs no extra step.
- The exe no longer carries two Qt plugins whose libraries it leaves out.

## 2026-10-29#03 -- The Windows build

- **`build_exe.bat`** makes `dist\Accipio\Accipio.exe` with PyInstaller (fetching aria2 first if it is missing). Copy the whole `Accipio` folder; the exe needs the `_internal` folder beside it.
- A folder, not one file, on purpose: every download clicked in the browser starts the exe again as the browser link, and a one-file exe would unpack itself to a temp folder on each click. The link answers in about 0.3 seconds.
- About 85 MB: the Qt parts Accipio never uses (video codecs, PDF, software OpenGL, translations) are left out.
- aria2 and its licence texts are inside; ffmpeg is not bundled (one in an `ffmpeg` folder next to the exe, on PATH or in the usual install folders is used).
- Tested on the built exe: the window, a direct download (aria2), a YouTube video with picture and sound joined (yt-dlp + ffmpeg), the browser link, and a second start handing over to the first.

## 2026-10-29#02 -- Renaming: filters and pieces of the old name

- **Filters on any token**, after a `|`, run left to right so a messy name can be trimmed step by step: `{name|strip:www.SiteRips.org|dots|cut:\b(1080p|WEB-DL|x264-GRP)\b|trim|title}.{ext}` turns `www.SiteRips.org_-_the_last_ship.2014.1080p.WEB-DL.x264-GRP.mkv` into `The Last Ship 2014.mkv`. The filters: `lower`, `upper`, `title`, `dots` (dots and underscores to spaces), `trim`, `replace:old:new`, `strip:a:b:…`, `cut:regex`, `sub:regex:new` (with `\1`), `before:text`, `after:text`, `max:80`, `default:text`. They work in folders and subfolders too. Hover the Folder, Subfolder or Rename field in the rules editor for the list.
- **Pieces of the old name as tokens:** a regular expression in a rule's name (or video) condition hands its groups to that rule as `{1}`, `{2}`, … or by name: with `^(?P<show>.+?)[ ._]S(?P<season>\d+)E(\d+)`, the folder `TV\{show|dots}\Season {season}` and the name `{show|dots} - S{season}E{3}.{ext}` file `The.Show.S01E05.1080p.WEB.mkv` as `TV\The Show\Season 01\The Show - S01E05.mkv`.
- **Renames chain:** a rule that renames and continues hands the new name to the rules below, so one rule can clean names and the next add a date.
- The rules editor says what is wrong in plain words: an unknown filter, the wrong number of arguments, a broken regular expression, or a piece no pattern captures. The test box shows the final name as you type.
- A `|` inside brackets, as in `(1080p|720p)`, needs no escape; write `\:` for a `:` inside an argument.

## 2026-10-29#01 -- Notifications: added, finished, failed

- **Windows notifications** tell you when downloads are added, finish or fail, so you need not keep the window open. Accipio puts an icon in the notification area for them (click it to bring up the window; right-click for Show Accipio and Exit).
- **Batches become one notice:** downloads of one kind that happen within a second and a half of each other are told together ("5 downloads added", with the first three names), so a playlist or a pile of links never floods the screen.
- **Click a "Download finished" notice** to see the file in its folder; any other notice brings up the window.
- "Download added" is not shown while Accipio's window is in front, since you just added it there. Nothing already in the list at start is announced.
- **Tools > Preferences > Notify when:** Added, Finished, Failed, each on or off (all on by default).

## 2026-10-28#08 -- Fix: the browser link could hang

- **A connection that stalled while proving its key held up every connection after it**, so the browser, a second start of Accipio, or Accipio's own tests could wait forever (it froze one test run). The key is now checked on each connection's own thread, and a caller gives up after 10 seconds instead of waiting for ever. A test that hangs on the old code pins it.
- A test stuck for two minutes now prints where every thread is, instead of hanging silently.

## 2026-10-28#07 -- The Add box: check links before adding them

- **File > Add Links… (Ctrl+N), or Shift+Enter in the paste bar**, opens the Add box with the links from the bar (or the clipboard). Plain Enter still adds at once.
- Every link is checked with its server or video site while the box is open, and gets a row: name, folder (shown under the base folder), the rule that placed it, and Ready with the size (and "video" or "N videos" for a playlist), or the server's error. Links that fail are greyed out and left out; untick any you do not want. Hover a name for "why here?".
- **Double-click a folder** to send that one link somewhere else, or **Put all in** one folder for the whole lot. A folder chosen here is kept even if the rules would move the file later.
- Edit the links in the box and only the new ones are checked; removed ones disappear. The button says how many will be added.

## 2026-10-28#06 -- The Chrome extension: clicked downloads go to Accipio

- **The extension** (folder `extension`, loaded in Chrome or Edge as an unpacked extension) takes over the downloads you click: Chrome's download is paused, offered to Accipio, and cancelled only once Accipio has it. If Accipio cannot be reached, Chrome simply carries on, so a click is never lost. Cookies, the page address and the browser's identity go along, so downloads behind a login work. Incognito downloads and `blob:`/`data:` links stay with the browser.
- **Right-click:** "Download with Accipio" on links, pictures, video and audio; "Download this page's video with Accipio" anywhere on a page; and "Download with Chrome instead" on a link, for the times you want the browser to keep one (extensions are not told which keys were held during a download, so this menu item and the toolbar switch take the place of a modifier key).
- **The toolbar button** shows whether Accipio is ready, switches the takeover on and off, and sends the page you are on to yt-dlp.
- **Accipio starts itself:** a download clicked while Accipio is closed starts it and arrives once it is up.
- **Only one Accipio:** starting it a second time brings the running one to the front.
- At every start Accipio registers its native messaging host for Chrome and Edge, for this user only (no admin). The browser reaches the app over a local pipe that needs a key from Accipio's own folder, so no other program can send downloads in.
- ffmpeg is now found the same way the Redactor apps find it (bundled copy, PATH, or the usual install folders).

## 2026-10-28#05 -- Video sites through yt-dlp

- **Paste a YouTube (or Vimeo, or any of yt-dlp's sites) link and it downloads the video.** Accipio asks the site first for the title, channel, uploader and playlist, so the file is named after the title and the rules can place it: the default rule puts it in `Video\{uploader}`, and a rule can test the channel, uploader, playlist or title, or use them in a folder (`Video\{channel}\{yyyy}`). A plain file link still goes to aria2; only real video sites go to yt-dlp.
- **Playlists:** a playlist link becomes one download per video, and `{playlist}` can name their folder.
- **Quality** (Tools > Preferences > Video sites): Best, Up to 1080p, Up to 720p, or Audio only (mp3). At the same resolution H.264 in mp4 is preferred, because it plays everywhere; YouTube otherwise often hands out AV1, which Windows cannot play without an extra codec.
- **ffmpeg** joins the separate picture and sound most sites send. Accipio uses one in `bin\ffmpeg`, or the one on PATH; without it you get the best single file and audio is not converted to mp3 (the Preferences say which).
- **Pause and resume** work for videos too (yt-dlp continues its `.part` file), and video downloads still running or paused when Accipio closes pick up again at the next start. Removing an unfinished video deletes only its half-finished parts.
- Tested for real on YouTube ("Me at the zoo": probed in 2.6 s, merged picture and sound, placed in `Video\jawed`).

## 2026-10-28#04 -- The window and the rules editor: Accipio can be used

- **Start it with `python -m accipio`.** Its settings, rules, queue and window layout live in `%APPDATA%\Accipio`.
- **The main window** (the compact layout): paste one or many links in the bar (or drop them on the window) and press Enter or Add. The filter buttons All / Active / Done / Failed show counts, the total speed is on the right, and the table has Name, Size, Progress, Speed, Time left, Folder (shown under the base folder), Rule and Status. Every column can be resized and sorted, and the widths are remembered.
- **"Why here?"** shows when you hover a download (and in Downloads > Why Here?, Ctrl+I): the rules that placed it, and the error if it failed. Double-click a finished download to open it; Downloads > Show in Folder opens its folder.
- **Pause / resume** with Space, **Retry** with Ctrl+R, **Remove from List** with Delete (an unfinished download asks first, and finished files are never deleted), **Clear Finished** in the File menu.
- **The rules editor** (Tools > Rules…, or the Rules… button): the rules on the left, dragged into order, each marked → (continue) or ■ (stop); New, Duplicate, Delete. On the right the selected rule: name, enabled, one row per condition (domain, file type with a Groups menu, name, size, time, source, video field), then folder with Browse, subfolder, rename, stop or continue, and what is wrong with the rule in plain words. The **time condition** has weekday buttons and an hour range that read back as a sentence ("Weekdays, 08:00–16:00"), with the cron lines in an Advanced field.
- **The test box** at the bottom shows, as you type a link, the final path, the rules that hit and the ones skipped, using your unsaved edits. Saved rules apply to links added afterwards.
- **Settings** (Tools > Preferences…, Ctrl+,): base folder, downloads at once, connections per file, total speed limit, and history (off by default).
- The window never freezes: every queue operation runs on one worker thread in order. The menus follow the family's standard layout (File, Edit, View, Downloads, Tools, Help) and pass its menu check.

## 2026-10-28#03 -- The download queue (no window yet)

- **The queue ties it together:** a link is checked with the server, placed by the rules and handed to aria2; a timer brings progress, speed and state up to date. It lives in one SQLite file, so it survives a crash or a restart.
- **No two downloads share a file:** a name is free only if no file has it AND no other unfinished download is heading for it, so two `setup.exe` downloads at once become `setup.exe` and `setup (1).exe`.
- **Files whose type was unknown are looked at when they finish.** A `download` or `file.bin` whose first bytes show a PDF, ZIP, EXE, picture, video, epub, comic (cbz) or Office file gets that extension and goes through the rules again, which may move it (from Other to Documents, say); "why here?" says so. A file with a known extension is never second-guessed, and a folder chosen by hand in the Add box is kept.
- **A server that cannot resume** is started over by itself after a pause, up to three times, before it shows as an error.
- **Retry** a failed download: one that never got a name is checked and placed again; one whose file name was taken in the meantime gets a free name.
- **Removing** an unfinished download deletes its half-finished file, but only when aria2's control file beside it proves it is Accipio's. A finished file is never touched.
- **After a restart**, downloads the engine no longer has, or that were being checked when Accipio closed, show as errors you can retry.
- **Privacy:** cookies and other headers sent with a download are wiped when it finishes. Finished downloads are forgotten at the next start unless history is turned on (off by default).

## 2026-10-28#02 -- The download engine (aria2) and the link check (no window yet)

- **aria2 runs the direct downloads.** Accipio starts its own aria2c on 127.0.0.1 with a random port and secret, and aria2c stops by itself if Accipio crashes. Downloads go to the folder and name the rules chose; the folder is created when needed. Pause, resume, remove, the number of downloads at once and a total speed limit work while downloads run. Unfinished downloads are saved and come back after a restart.
- **Nothing is ever overwritten.** A file that is already there makes the download fail instead. aria2's own "continue" mode stays off: with it on, aria2 took a file you already had for a half-finished download and wrote the new file into it (caught by a test before any release).
- **Servers that cannot resume:** resuming one after a pause fails with "resume not supported"; the engine can then start it over from zero, removing only its own half-finished file.
- **Closing is instant:** aria2c on Windows takes about four seconds to exit, so Accipio saves the queue first and lets aria2 finish on its own.
- **The link check** asks the server, before downloading, for the real file name, type and size: the name from the server's Content-Disposition (including UTF-8 names like `æøå.epub`), else from the address after redirects. A script link gets the extension of what it serves (`get.php` that is a zip becomes `get.zip`), and a name with folders in it is cut to the name. Servers that refuse a HEAD request are asked for one byte instead.
- `python tools/fetch_engines.py` fetches aria2 1.37.0 from its official release into `bin/`, checked against a pinned SHA-256, with its licence texts.

## 2026-10-28#01 -- The rules engine and cron time windows (no window yet)

- **Rules decide where a download goes.** An ordered list; a rule whose conditions all match sets a folder, adds a subfolder, renames the file and/or queues a command, then stops or lets the rules below add to it (a domain rule sets the base folder, a type rule adds the subfolder).
- **Conditions:** domain (of the file or of the page it was clicked on; `example.com` covers its subdomains), file type (groups such as Video or Ebooks, extensions, MIME types; a known extension wins over the MIME type the server sends), name (wildcards or regular expressions), size, time, direct download or video site, and the video's channel, uploader, playlist or title.
- **Time windows are cron lines underneath.** The picker's "weekdays 08:30–16:15" becomes exact cron lines, and lines read back as a sentence ("Weekdays, 08:30–16:15"). A window past midnight carries on into the next day. Unlike classic cron, a day-of-month AND a weekday must both match, so "Monday, the 1st to the 7th" means the first Monday.
- **Folder tokens** `{yyyy} {MM} {dd} {week} {weekday} {domain} {pagedomain} {name} {ext} {channel} {uploader} {playlist} {title}` make folders rotate by date. A token's value is always one safe folder name: a channel called "AC/DC" or ".." cannot climb out of its folder, and Windows' reserved names are avoided.
- **"Why here?"** lists the rules that hit and what each did; the Rule column shows them as `1+5`. Name clashes become `name (1).ext`, never an overwrite.
- **The default rule set** sorts video sites by uploader, then Video, Audio, Images, Books (ebooks and comics), Documents, Archives, Programs, and Other.
- Rules are stored as JSON; keys from a newer version are skipped rather than refused. The editor can ask a rule what is wrong with it in plain words.
