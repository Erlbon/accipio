# What happens to your files

## When a name is taken

Accipio does not overwrite a file. If `book.pdf` is there already, the new file gets the name `book (1).pdf`, then `book (2).pdf`.

## When you remove a download from the list

Select the download, and choose **Downloads > Remove from List** (**Delete**).

> [!WARNING]
> Do not remove an unfinished download if you want to continue it. Accipio stops it and deletes the part that is already downloaded, not to the Recycle Bin. Accipio asks first. **Retry** on a failed download also deletes that part and starts from zero, and it does not ask.

- **A finished file stays on the disk.** Only its line in the list goes.
- **A download on another PC** stops there too, if it is not finished. See [Send downloads to another PC](other-accipios.md).

**Downloads > Clear Finished** takes the finished downloads off the list. The files stay. **Settings > Downloads** can do this for you, for example at each start.

## When Accipio unpacks an archive

This part is a trial, and it is off until you switch it on. See [Archives](rules.md#5--archives-trial).

- Accipio overwrites nothing. If the unpacking fails, Accipio deletes the files that it had unpacked, and the archive stays.
- After unpacking, Accipio keeps the archive or moves it to the Recycle Bin. You choose this under **Rules > 5 · Archives**. At first Accipio keeps it.

> [!WARNING]
> Move the files that you want to keep before you use **Undo unpacking**. It deletes the unpacked files at once, not to the Recycle Bin. The right-click menu asks first, but the **Undo** button does not. A file that you changed stays. If the archive went to the Recycle Bin, restore it from there to unpack it again.

## When you update Accipio

1. Get the newest installer from the [release page](https://github.com/Erlbon/accipio/releases/latest), or choose **Help > Check for Updates**.
2. Run it. It closes Accipio and replaces the program.

Your rules, settings, download list and downloaded files stay.

> [!WARNING]
> Do not keep files of your own in the `_internal` folder of the Accipio folder. The installer deletes that whole folder at each update.

If you use the zip:

1. Exit Accipio.
2. Delete the old `_internal` folder. Old files in it can disturb the new version.
3. Unzip the new version over the old Accipio folder.

An older version cannot always open the download list of a newer version.

## When you uninstall Accipio

> [!WARNING]
> Answer **No** when the uninstaller asks to delete your rules, settings and download list, unless you are sure. **Yes** deletes the whole folder `%APPDATA%\Accipio`, and you cannot get it back. To keep a copy of your rules, first choose **Tools > Rules > Export…**, and save the file in another folder.

1. Open Windows **Settings > Apps**.
2. Find Accipio, and choose **Uninstall**.
3. Answer the question about your rules, settings and download list. **No** is the answer that is ready.

**Your downloaded files stay.** The only exception is a file that you saved inside `%APPDATA%\Accipio`.

The uninstaller does not remove these things:

- The extension in your browser. Remove it on the browser's extensions page.
- ffmpeg. Uninstall it under Windows **Settings > Apps**.
- The keys of paired PCs, in Windows' Credential Manager. To remove them, use **Forget** in **Tools > Other Accipios** before you uninstall.

If you use the zip, there is no uninstaller. Exit Accipio and delete its folder. Your rules, settings and list stay in `%APPDATA%\Accipio` until you delete that folder too.

## What Accipio keeps on your PC

All of this is in `%APPDATA%\Accipio`:

- your rules and settings
- the download list, with the address of each download
- the cookies of unfinished downloads
- a newer yt-dlp, if you updated it
- the debug log, if you switched it on, and a log of the last crash

Windows also marks each downloaded file as "from the internet", as browsers do. This mark holds the address of the file and its page. Windows uses it to warn you before a downloaded program runs.

Accipio looks for a new version only if you ask, or if you switch on the daily check under **Settings > Program**. It then asks GitHub, and sends nothing about you or your files.
