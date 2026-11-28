// Accipio for Chrome: hands downloads to the Accipio app through Chrome's native messaging.
//
// A download is caught in onDeterminingFilename, which Chrome runs BEFORE it picks a file name and before its
// "Save As" box (the "Ask where to save each file" setting). Chrome waits while the extension offers the link to
// Accipio. Only when Accipio says it took it is Chrome's copy cancelled, so no Save As box opens; if Accipio
// cannot be reached (not installed, refused), Chrome is told to go on as if nothing happened, Save As and all.
// So a click never gets lost. (Until 2026-11-05 this happened in onCreated, after Chrome had already opened Save
// As for people with that setting on.)
//
// Cookies for the link's site go along, so downloads behind a login work in Accipio too. They are sent
// only to the local Accipio app, never anywhere else. Incognito downloads are left alone.
//
// A file Chrome has to download itself (one a page builds: blob:, data:; or one Accipio's own request failed for) is
// reported to Accipio when Chrome has saved it, so the rules can still file it (fileLater, chromeSavedIt).

import { BROWSER, HOST, cookieHeader, isTakeable, send, userAgent } from "./common.js";

// Links the browser should download itself ("Download with Chrome instead"), as {url: until when} in session storage
// (code review card 154): kept when the service worker is stopped in between, and forgotten after PASS_FOR, so a
// link that never became a download (a 404, opened in the tab) is not left to Chrome hours later.
const PASS = "pass-through";
export const PASS_FOR = 30 * 1000;

async function passList() {
  const { [PASS]: list = {} } = await chrome.storage.session.get(PASS);
  const now = Date.now();
  return Object.fromEntries(Object.entries(list).filter(([, until]) => until > now));
}

async function passLater(url) {
  const list = await passList();
  list[url] = Date.now() + PASS_FOR;
  await chrome.storage.session.set({ [PASS]: list });
}

// Whether one of these links was given to the browser; it is forgotten then (one download per click).
async function passNow(...urls) {
  const list = await passList();
  const found = urls.filter((url) => url && url in list);
  for (const url of found) delete list[url];
  await chrome.storage.session.set({ [PASS]: list });
  return found.length > 0;
}

// Never anything from a private window (code review card 118): its link would be kept in Accipio's list, and the
// cookies sent along would be the normal profile's, which the private window deliberately does not have.
const PRIVATE = "Accipio is not used in private windows.";

async function takeoverOn() {
  const { takeover = true } = await chrome.storage.local.get("takeover");
  return takeover;
}

// takeover: Chrome has already started this download and drops it on a yes, so Accipio answers only after its
// own request worked (a no leaves the download with Chrome).
export async function offer(url, pageUrl, referrer = "", takeover = false) {
  return send({
    type: "add",
    takeover,
    url,
    page_url: pageUrl || "",
    referrer: referrer || pageUrl || "",
    cookies: await cookieHeader(url),
    user_agent: userAgent(),
  });
}

// A data: link holds the whole file; only its head ("data:text/plain;base64") is ever sent on.
function shortUrl(url) {
  return /^data:/i.test(url || "") ? url.split(",", 1)[0] : url || "";
}

// For Accipio's debug log (off unless switched on there): a download left to Chrome before Accipio was asked, and
// why. Never for incognito. A closed Accipio is not started for it (native_host.relay).
function leftToChrome(item, reason) {
  send({ type: "seen", reason, url: shortUrl(item.finalUrl || item.url), original_url: shortUrl(item.url),
         page_url: item.referrer || "", mime: item.mime || "", filename: item.filename || "" });
}

// Files Chrome has to download itself, which Accipio then files by the rules once Chrome has saved them (2026-11-17):
// a file a page builds itself (blob:, data:), which nothing outside the tab can fetch, and a download Accipio's own
// request failed for. Never incognito, "Download with Chrome instead" or the takeover switched off: there the user
// chose Chrome. Kept in session storage, because the service worker may be stopped before the download is done.
const LATER = "file-later-";

function builtInPage(url) {
  return /^(blob|data):/i.test(url || "");
}

async function fileLater(item) {
  try {
    // the name Chrome proposes: a different name in the end means the user typed one in Save As
    await chrome.storage.session.set({ [LATER + item.id]: { suggested: item.filename || "", page_url: item.referrer || "" } });
  } catch (e) {
    console.warn("Accipio cannot remember this download to file it later:", e);
  }
}

async function chromeSavedIt(id) {
  const key = LATER + id;
  const { [key]: waiting } = await chrome.storage.session.get(key);
  if (!waiting) return;
  await chrome.storage.session.remove(key);
  const [item] = await chrome.downloads.search({ id });
  if (!item || !item.filename) return;
  send({ type: "file", path: item.filename, suggested: waiting.suggested, url: shortUrl(item.finalUrl || item.url),
         page_url: item.referrer || waiting.page_url, mime: item.mime || "",
         user_agent: userAgent() });   // helps Accipio tell which browser, where its own helper cannot
}

chrome.downloads.onChanged.addListener((delta) => {
  if (delta.state && delta.state.current === "complete") chromeSavedIt(delta.id).catch((e) => console.warn(e));
});

// Whether Accipio takes this download (false: leave it to Chrome).
async function decide(item) {
  const url = item.finalUrl || item.url;
  if (item.incognito) return false;
  if (!isTakeable(url)) {
    leftToChrome(item, "not an http, https or ftp link (blob:, data: and file: stay in the browser)");
    if (builtInPage(url) && (await takeoverOn())) await fileLater(item);
    return false;
  }
  if (await passNow(url, item.url)) {
    leftToChrome(item, `Download with ${BROWSER} instead`);
    return false;
  }
  if (!(await takeoverOn())) {
    leftToChrome(item, "taking over downloads is switched off in the extension");
    return false;
  }
  const reply = await offer(url, item.referrer, item.referrer, true);
  if (!reply || !reply.ok) {
    console.warn("Accipio did not take the download:", reply && reply.error);
    await fileLater(item);
    return false;
  }
  return true;
}

if (chrome.downloads.onDeterminingFilename) {
  chrome.downloads.onDeterminingFilename.addListener((item, suggest) => {
    decide(item).then(async (taken) => {
      if (taken) {
        await chrome.downloads.cancel(item.id).catch(() => {});
        await chrome.downloads.erase({ id: item.id }).catch(() => {});
      } else {
        suggest();                   // Chrome carries on with its own name (and Save As, if the user wants it)
      }
    }, () => suggest());
    return true;                     // the answer comes later: Chrome waits for it
  });
} else {
  // Firefox has no event before a download starts: it is already running (and Firefox has asked where to save, if
  // it is set to ask) when onCreated comes. The browser's copy goes on while Accipio checks the link. A yes stops
  // it, or deletes it if a small file was already done, so the file never ends up twice. A no leaves it alone.
  chrome.downloads.onCreated.addListener((item) => {
    decide(item).then(async (taken) => {
      const [now] = await chrome.downloads.search({ id: item.id });
      const done = now && now.state === "complete";
      if (taken) {
        if (done) await chrome.downloads.removeFile(item.id).catch(() => {});
        else await chrome.downloads.cancel(item.id).catch(() => {});
        await chrome.downloads.erase({ id: item.id }).catch(() => {});
      } else if (done) {
        await chromeSavedIt(item.id);    // it finished before it was remembered: report it now
      }
    }).catch((e) => console.warn(e));
  });
}

const MENUS = [
  { id: "accipio-link", title: "Download with Accipio", contexts: ["link"] },
  { id: "accipio-media", title: "Download with Accipio", contexts: ["image", "video", "audio"] },
  { id: "accipio-page", title: "Download this page's video with Accipio", contexts: ["page"] },
  { id: "accipio-chrome", title: `Download with ${BROWSER} instead`, contexts: ["link"] },
];

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    for (const menu of MENUS) chrome.contextMenus.create(menu);
  });
  send({ type: "ping" });          // tells a running Accipio the extension is in, so it stops showing how to add it
});

chrome.runtime.onStartup.addListener(() => {
  send({ type: "ping" });
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (!tab || tab.incognito) {
    console.warn(PRIVATE);            // the private window's own download (its normal right-click) still works
    return;
  }
  const page = info.pageUrl || tab.url || "";
  if (info.menuItemId === "accipio-chrome") {
    await passLater(info.linkUrl);    // before the download starts, or decide() would not know yet
    chrome.downloads.download({ url: info.linkUrl });
    return;
  }
  const url = info.menuItemId === "accipio-link" ? info.linkUrl
    : info.menuItemId === "accipio-media" ? info.srcUrl
    : page;
  if (!isTakeable(url)) return;
  const reply = await offer(url, page);
  if (!reply || !reply.ok) console.warn("Accipio could not be reached:", reply && reply.error);
});

// the popup asks through messages, so cookies and native messaging stay in one place
chrome.runtime.onMessage.addListener((message, sender, respond) => {
  if (message.type === "grab-page") {
    // the popup names its tab; a private one, or one that cannot be looked up, is refused (card 118)
    chrome.tabs.get(message.tabId)
      .then((tab) => (tab && !tab.incognito ? offer(message.url, message.url) : { ok: false, error: PRIVATE }),
            () => ({ ok: false, error: "the page's tab could not be found" }))
      .then(respond);
    return true;
  }
  if (message.type === "ping") {
    send({ type: "ping" }).then(respond);
    return true;
  }
  return false;
});

export { HOST };
