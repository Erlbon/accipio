# Accipio

Accipio is a download manager for Windows. It puts each file in the folder that you want, by rules that you make. A browser extension sends the downloads that you click to Accipio.

## Download

Get the newest version from the [release page](https://github.com/Erlbon/accipio/releases/latest).

| File | What it is |
| --- | --- |
| `Accipio-<build>-windows-x64-setup.exe` | The installer. It installs Accipio for you alone and needs no administrator. |
| `Accipio-<build>-windows-x64.zip` | The same program without an installer. Unzip it, keep the whole folder, and start `Accipio.exe`. |

Accipio is not signed, so Windows can show a "Windows protected your PC" message. Press **More info**, then **Run anyway**.

## What it can do

- **Rules:** choose the folder by site, file type, name, size, time of day or video channel.
- **Folders by date:** a place such as `D:\Comics\{yyyy}-{MM}` changes with the month. Accipio makes missing folders.
- **New names:** a rule can also rename the file.
- **Browser:** works with Chrome, Edge, Firefox, Opera, Opera GX, Brave and Vivaldi.
- **Video sites:** downloads from YouTube and many other sites, with or without the picture.
- **Playlists:** asks before it downloads a whole playlist.
- **Series:** takes many files as one link, such as `https://x.org/saga-[001-150].cbz`.
- **Archives (trial):** looks inside `.zip` and `.tar` files, and unpacks them where you want. This is off until you switch it on.
- **Torrents:** passes magnet links and `.torrent` files on to your torrent program. Accipio does not download torrents itself. This is off until you switch it on.
- **Another PC:** can send a download to Accipio on another PC of yours.

Accipio cannot yet run a command when a download finishes, or start downloads at a set time.

## What you need

- Windows 10 or 11, 64-bit.
- One of the browsers above, for the downloads that you click. Firefox must be version 140 or newer.
- For video in full quality: the free program ffmpeg. The installer can get it for you. See [Video sites](https://github.com/Erlbon/accipio/blob/main/docs/video-sites.md).

## Before you start

> [!WARNING]
> Know which actions delete or move files. You cannot undo them in Accipio.
>
> - **Remove from List** on an unfinished download deletes the part that is already downloaded. Accipio asks first. It never deletes a finished file.
> - **Undo unpacking** deletes the files that came out of an archive, not to the Recycle Bin. Files that you changed stay.
> - **The uninstaller** asks if you also want to delete your rules, settings and download list. **Yes** deletes them for good. Your downloaded files stay.
> - **Files that only the browser can get** are saved by the browser. Accipio then moves them by your rules, unless you switch this off under **Settings > Browser**.

Accipio does not overwrite a file when a name is taken. The new file gets a number, such as `name (1).zip`.

Read [What happens to your files](https://github.com/Erlbon/accipio/blob/main/docs/your-files.md) for the details.

## First steps

1. Run the installer. Leave **Show how to add the browser extension** ticked on its last page.
2. Follow the steps on the help page that opens. They are also in [Connect your browser](https://github.com/Erlbon/accipio/blob/main/docs/browser.md).
3. In Accipio, open **Tools > Rules**.
4. On the **1 · Places** tab, select **Default**. Give it the folder where downloads go. At first this is your Downloads folder.
5. Press **OK**.
6. Click a download in your browser. It now shows in Accipio.

You can also paste a link in the bar at the top, and press **Enter**.

The installer can also start Accipio each time you sign in to Windows.

The **X** of the window hides Accipio, and downloads continue. To stop Accipio, choose **File > Exit** (**Ctrl+Q**).

If another download manager has a browser extension, switch that extension off. Otherwise both try to take the same downloads.

## Read more

- [Connect your browser](https://github.com/Erlbon/accipio/blob/main/docs/browser.md): the steps for each browser, and what the extension sees and sends.
- [Rules](https://github.com/Erlbon/accipio/blob/main/docs/rules.md): places, groups, rules, new names, series and archives.
- [What happens to your files](https://github.com/Erlbon/accipio/blob/main/docs/your-files.md): taken names, removing, unpacking, updating and uninstalling.
- [Video sites](https://github.com/Erlbon/accipio/blob/main/docs/video-sites.md): ffmpeg, playlists, and what to do when a site stops working.
- [Send downloads to another PC](https://github.com/Erlbon/accipio/blob/main/docs/other-accipios.md).
- [What changed in each build](https://github.com/Erlbon/accipio/blob/main/CHANGELOG.md).
- For developers: [run it from source, build it and test it](https://github.com/Erlbon/accipio/blob/main/docs/DEVELOPING.md).

## Help and contact

Questions, bugs and ideas: [open an issue](https://github.com/Erlbon/accipio/issues). If you found a security problem, use the [security page](https://github.com/Erlbon/accipio/security) instead.

A debug log helps with a bug report. Switch it on under **Settings > Program**, and repeat the problem. Then choose **Help > Copy Debug Log for a Bug Report**. The log holds the addresses and names of your downloads, so read it before you post it.

## Licence

Accipio's own source code has the [MIT licence](https://github.com/Erlbon/accipio/blob/main/LICENSE). The Windows build also contains libraries with the GPL-3.0 licence, so the build as a whole is under the GPL-3.0. The source of every part is public.

[CREDITS.md](https://github.com/Erlbon/accipio/blob/main/CREDITS.md) lists every part, its licence and its source.
