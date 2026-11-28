// Drives extension/background.js with a stand-in for Chrome and checks how it hands downloads to Accipio.
// Run by tests/test_browser.py (node tests/js/takeover.mjs); exits non-zero with the reason on a failure.
//
// The point (2026-11-05): the takeover happens in onDeterminingFilename, before Chrome's own "Save As" box, and
// a download Accipio did not take is handed back with suggest() so Chrome carries on as usual.

const state = { reply: { ok: true }, takeover: true, sent: [], cancelled: [], erased: [], listener: null,
                session: {}, changed: null, saved: {}, menu: null, message: null, tabs: {}, downloaded: [] };
const noop = { addListener() {} };

globalThis.chrome = {
  storage: {
    local: { get: async () => ({ takeover: state.takeover }) },
    session: {
      get: async (key) => (key in state.session ? { [key]: state.session[key] } : {}),
      set: async (values) => { Object.assign(state.session, values); },
      remove: async (key) => { delete state.session[key]; },
    },
  },
  cookies: { getAll: async () => [{ name: "session", value: "abc" }] },
  runtime: {
    lastError: null,
    getURL: (path) => "chrome-extension://ongnefecmhlaofpaaoehcdmdinnlgble/" + path,
    sendNativeMessage: (host, message, callback) => { state.sent.push(message); callback(state.reply); },
    onInstalled: noop, onStartup: noop, onMessage: { addListener: (f) => { state.message = f; } },
  },
  contextMenus: { onClicked: { addListener: (f) => { state.menu = f; } }, removeAll() {}, create() {} },
  tabs: { get: async (id) => { if (!(id in state.tabs)) throw new Error("no tab " + id); return state.tabs[id]; } },
  downloads: {
    onDeterminingFilename: { addListener: (f) => { state.listener = f; } },
    onCreated: noop,
    onChanged: { addListener: (f) => { state.changed = f; } },
    search: async (query) => (state.saved[query.id] ? [state.saved[query.id]] : []),
    cancel: async (id) => { state.cancelled.push(id); },
    erase: async (query) => { state.erased.push(query.id); },
    download(options) { state.downloaded.push(options.url); },
  },
};
if (!globalThis.navigator) globalThis.navigator = { userAgent: "test" };

await import(new URL("../../extension/background.js", import.meta.url));

function fail(why) {
  console.error("FAIL: " + why);
  process.exit(1);
}

async function determine(item) {
  let suggested = false;
  const waits = state.listener(item, () => { suggested = true; });
  if (waits !== true) fail("the listener must return true so Chrome waits for the answer");
  await new Promise((resolve) => setTimeout(resolve, 20));
  return suggested;
}

const link = { id: 1, url: "https://a.org/book.epub", referrer: "https://a.org/page", incognito: false };

if (!state.listener) fail("no onDeterminingFilename listener: Chrome's Save As box would open first");

// Accipio takes it: cancelled and erased, Chrome is never told to go on (so no Save As box).
let suggested = await determine(link);
if (suggested || state.cancelled[0] !== 1 || state.erased[0] !== 1) fail("a taken download must be cancelled, not suggested");
const sent = state.sent.at(-1);
if (sent.type !== "add" || sent.url !== link.url || sent.page_url !== link.referrer || sent.cookies !== "session=abc")
  fail("the offer to Accipio is wrong: " + JSON.stringify(sent));
if (sent.takeover !== true) fail("a hand-over must say so, or Accipio says yes before its own check worked");

// Accipio cannot be reached: Chrome goes on with its own name, nothing cancelled.
state.reply = { ok: false, error: "Accipio is not running" };
state.cancelled = [];
suggested = await determine({ ...link, id: 2 });
if (!suggested || state.cancelled.length) fail("a download Accipio did not take must go back to Chrome");

// Incognito, a blob: link, and the takeover switched off: straight back to Chrome, nothing offered. Accipio's debug
// log gets a note ("seen", 2026-11-07) for the last two, never for incognito.
state.reply = { ok: true };
for (const [what, item, takeover, noted] of [["incognito", { ...link, id: 3, incognito: true }, true, false],
                                             ["blob link", { ...link, id: 4, url: "blob:https://a.org/x" }, true, true],
                                             ["takeover off", { ...link, id: 5 }, false, true]]) {
  state.takeover = takeover;
  const before = state.sent.length;
  const goesToChrome = await determine(item);
  const after = state.sent.slice(before);
  if (!goesToChrome || after.some((m) => m.type !== "seen")) fail(what + " must go to Chrome without asking Accipio");
  if (after.length !== (noted ? 1 : 0)) fail(what + (noted ? " must be noted for the debug log" : " must never be noted"));
  if (noted && (after[0].url !== item.url || !after[0].reason || "cookies" in after[0]))
    fail("the note is wrong: " + JSON.stringify(after[0]));
}

// Files Chrome downloads itself are reported once Chrome has saved them, so Accipio can file them by the rules
// (2026-11-17): a blob: or data: file, and one Accipio said no to. Never incognito, takeover off, or one Accipio took.
async function saved(id, item) {
  state.saved[id] = { id, ...item };
  const before = state.sent.length;
  state.changed({ id, state: { current: "complete" } });
  await new Promise((resolve) => setTimeout(resolve, 20));
  return state.sent.slice(before);
}

state.takeover = true;
state.reply = { ok: true };
const blob = { id: 10, url: "blob:https://a.org/1234", referrer: "https://a.org/page", filename: "notes.txt", incognito: false };
await determine(blob);
let told = await saved(10, { url: blob.url, referrer: blob.referrer, filename: "C:\\Users\\me\\Downloads\\notes.txt", mime: "text/plain" });
if (told.length !== 1 || told[0].type !== "file" || told[0].path !== "C:\\Users\\me\\Downloads\\notes.txt"
    || told[0].suggested !== "notes.txt" || told[0].url !== blob.url || told[0].page_url !== blob.referrer
    || told[0].user_agent !== navigator.userAgent)
  fail("a finished blob: file must be reported with its path and the name Chrome proposed: " + JSON.stringify(told));
if ((await saved(10, { url: blob.url, filename: "C:\\x\\notes.txt" })).length) fail("a file is reported once only");

const data = { id: 11, url: "data:text/plain;base64," + "QUJD".repeat(5000), referrer: "", filename: "big.txt", incognito: false };
const noted = state.sent.length;
await determine(data);
told = await saved(11, { url: data.url, filename: "C:\\x\\big.txt" });
if (told.length !== 1 || told[0].url !== "data:text/plain;base64") fail("a data: link's content must never be sent on");
if (state.sent[noted].url !== "data:text/plain;base64") fail("the debug note must not carry a data: link's content either");

state.reply = { ok: false, error: "the server answered 403" };
await determine({ ...link, id: 12, filename: "book.epub" });
state.reply = { ok: true };
told = await saved(12, { url: link.url, referrer: link.referrer, filename: "C:\\x\\book.epub" });
if (told.length !== 1 || told[0].type !== "file") fail("a download Accipio said no to must be reported when Chrome has saved it");

await determine({ ...link, id: 13 });                                  // Accipio took it
if ((await saved(13, { url: link.url, filename: "C:\\x\\book.epub" })).length) fail("a download Accipio took is not Chrome's to report");
await determine({ ...blob, id: 14, incognito: true });
if ((await saved(14, { url: blob.url, filename: "C:\\x\\notes.txt" })).length) fail("incognito must never be reported");
state.takeover = false;
await determine({ ...blob, id: 15 });
if ((await saved(15, { url: blob.url, filename: "C:\\x\\notes.txt" })).length) fail("with the takeover off Chrome's files are left alone");
if ((await saved(99, { url: link.url, filename: "C:\\x\\other.bin" })).length) fail("a download nobody asked about is not reported");

// Code review card 118: nothing from a private window, also not by right-click or the popup's button.
state.takeover = true;
state.reply = { ok: true };
const normalTab = { id: 7, url: "https://a.org/page", incognito: false };
const privateTab = { id: 8, url: "https://a.org/page", incognito: true };
state.tabs = { 7: normalTab, 8: privateTab };
const pause = () => new Promise((resolve) => setTimeout(resolve, 20));
for (const menuItemId of ["accipio-link", "accipio-media", "accipio-page", "accipio-chrome"]) {
  const before = state.sent.length;
  const downloads = state.downloaded.length;
  await state.menu({ menuItemId, linkUrl: link.url, srcUrl: link.url, pageUrl: privateTab.url }, privateTab);
  if (state.sent.length !== before || state.downloaded.length !== downloads)
    fail(menuItemId + " in a private window must do nothing: " + JSON.stringify(state.sent.slice(before)));
}
let before = state.sent.length;
await state.menu({ menuItemId: "accipio-link", linkUrl: link.url, pageUrl: normalTab.url }, normalTab);
if (state.sent.length !== before + 1 || state.sent.at(-1).url !== link.url) fail("a normal window's right-click must still offer the link");

async function ask(message) {
  let answer = null;
  if (state.message(message, {}, (reply) => { answer = reply; }) !== true) fail("the popup's message must be answered later");
  await pause();
  return answer;
}
before = state.sent.length;
let answer = await ask({ type: "grab-page", url: privateTab.url, tabId: 8 });
if (answer.ok || !/private/.test(answer.error) || state.sent.length !== before) fail("the popup's button must refuse a private tab");
answer = await ask({ type: "grab-page", url: privateTab.url });
if (answer.ok || state.sent.length !== before) fail("the popup's button must refuse a tab it cannot look up");
answer = await ask({ type: "grab-page", url: normalTab.url, tabId: 7 });
if (!answer.ok || state.sent.length !== before + 1) fail("the popup's button must still send a normal tab's page");

// Code review card 154: "Download with Chrome instead" lives in session storage (kept when the service worker
// stops) and only for PASS_FOR: after that the same link is Accipio's again.
const { PASS_FOR } = await import(new URL("../../extension/background.js", import.meta.url));
const realNow = Date.now;
let now = realNow();
Date.now = () => now;
const later = "https://a.org/later.zip";
await state.menu({ menuItemId: "accipio-chrome", linkUrl: later, pageUrl: normalTab.url }, normalTab);
if (state.downloaded.at(-1) !== later) fail("Download with Chrome instead must start the browser's download");
if (!state.session["pass-through"] || !(later in state.session["pass-through"])) fail("the link must be kept in session storage");
before = state.sent.length;
if (!(await determine({ ...link, id: 20, url: later }))) fail("a link given to Chrome must go to Chrome");
if (state.sent.slice(before).some((m) => m.type === "add")) fail("a link given to Chrome must not be offered to Accipio");
before = state.sent.length;
if (await determine({ ...link, id: 21, url: later })) fail("one click lets Chrome have one download only");
if (state.sent.at(-1).type !== "add") fail("the second click must go to Accipio");
await state.menu({ menuItemId: "accipio-chrome", linkUrl: later, pageUrl: normalTab.url }, normalTab);  // a 404, say
now += PASS_FOR + 1;
before = state.sent.length;
if (await determine({ ...link, id: 22, url: later })) fail("an old Download with Chrome instead must have run out");
if (Object.keys(state.session["pass-through"]).length) fail("a run-out link must be dropped from session storage");
Date.now = realNow;

console.log("ok");
