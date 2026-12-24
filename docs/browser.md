# Connect your browser

The extension sends the downloads that you click to Accipio. You add it by hand, once for each browser, because it is not in the browsers' stores.

Accipio shows a yellow bar until the first browser is connected. **Tools > Connect Browser…** opens a window with these same steps and buttons to copy each address.

**The Accipio folder** is `%LOCALAPPDATA%\Programs\Accipio`, unless you chose another one. If you use the zip, it is the folder that you unzipped.

## Chrome, Edge, Opera, Opera GX, Brave and Vivaldi

1. Copy `chrome://extensions` into the address bar, and press **Enter**. This address works in all these browsers.
2. Switch on **Developer mode**.
3. Click **Load unpacked**.
4. Choose the folder `_internal\extension` in the Accipio folder.

After an update of Accipio, press the reload button on Accipio's card on the same page. A restart of the browser does the same.

## Firefox

Firefox takes one file, which Mozilla has signed.

1. Press **Ctrl+Shift+A** to open the Add-ons page.
2. Click the cogwheel, and choose **Install Add-on From File**.
3. Choose the file `_internal\extension-firefox\accipio-firefox.xpi` in the Accipio folder.

Do this again after an update of Accipio. Firefox keeps its own copy of the file.

## Use it

- **Click a download.** Accipio checks the link first. When Accipio can download it, the extension cancels the browser's own download. When Accipio cannot, the browser downloads the file as usual.
- **Firefox starts its own download first.** When Accipio takes the file, the extension stops that download. If Firefox had already finished it, the extension deletes Firefox's copy.
- **Right-click a link, picture, video or sound,** and choose **Download with Accipio**.
- **Right-click a page,** and choose **Download this page's video with Accipio**. The extension's button in the toolbar has the same choice.
- **To leave one link to the browser,** right-click it and choose **Download with Chrome instead**. In Firefox, the line says **Download with Firefox instead**.
- **To leave all downloads to the browser,** click the extension's button, and clear **Send downloads to Accipio**.

If Accipio is closed when you click a download, it starts by itself.

If you use the zip and move its folder, start `Accipio.exe` once from the new place. Then add the extension again from there.

## Files that the browser saves itself

Accipio cannot get some files. One example is a file that a page makes itself, such as an export. Another is a file that the site gives only to the browser. The browser then saves the file in its own download folder.

> [!WARNING]
> Open **Settings > Browser** if you want these files to stay where the browser saved them. Clear **Move files the browser had to download itself to where the rules say**. This setting is on at first, and Accipio moves such files by your rules. There is no undo, but **Downloads > Why Here?** shows the old folder.

- If the name is taken in the new folder, the file gets a number. Accipio overwrites nothing.
- If the browser is set to ask where to save each file, Accipio leaves the file where you put it.
- If Accipio cannot know that setting, it leaves a file that you gave your own name.
- If Accipio cannot move a file, the file stays where it is.

## What the extension can see and send

**What it may see.** The browser says that the extension can read data on all websites, and it can read cookies. It needs this to get the cookies of the site that a download comes from. Its code does not read the content of pages.

**What it sends when it offers a download to Accipio:**

- the address of the file or page, and the address of the page that you clicked on
- the cookies that the browser has for the address of the file, so that downloads behind a login work
- the browser's name and version (not from Firefox)

**What it sends for other downloads.** While Accipio is running, the extension also tells it about downloads that stay with the browser. It sends the address of the file, the address of the page, the file type and the name, but no cookies. It does this also when **Send downloads to Accipio** is off. Accipio uses this only for its debug log, which is off until you switch it on.

For a file that the browser saved itself, the extension also sends the place on the disk.

**Where it goes.** The extension sends this only to the Accipio program on your PC. Accipio then uses the address and the cookies to download the file from the site, as your browser does. Your own rules can also send a download to [another PC of yours](other-accipios.md), with its cookies.

**Cookies can let someone use your login.** Accipio keeps them in its own folder, `%APPDATA%\Accipio`, only while the download is not finished. A failed download keeps them until you remove it from the list. The debug log never holds them.

**Private windows.** The extension sends nothing from a private window, even if you allow it there.
