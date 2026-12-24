# Developing Accipio

This page is for people who change Accipio. Users can read the [README](../README.md).

- [design.md](design.md) holds the agreed design.
- [CLAUDE.md](../CLAUDE.md) holds the decisions, the code layout and the conventions.

## Run from source

You need Python 3.10 or newer. The link between two PCs needs Python 3.13 or newer.

```powershell
python -m pip install .
python tools\fetch_engines.py      # aria2, once per clone
python -m accipio                  # also registers the browser link for Chrome, Edge and Firefox
```

Then load the `extension` folder unpacked, as in [Connect your browser](browser.md).

Starting Accipio points the browser link at that copy. After a test, start the copy that you want the browser to use.

## Tests

```powershell
python -m pip install pytest
python -m pytest
```

The tests of aria2 are skipped when `aria2c` is not there. Run `git config core.hooksPath .githooks` once per clone: the hooks check each commit, and run the tests before a push.

## Build the exe and the installer

Run `build_exe.bat` on Windows. It installs what the build needs, and gets aria2 if it is missing. It makes `dist\Accipio\Accipio.exe`, a folder build of about 85 MB, so copy the whole `Accipio` folder.

Starting the exe points the browser link at it.

When Inno Setup 6 is installed (`winget install JRSoftware.InnoSetup`), it also makes the installer from `installer\accipio.iss`. The installer is `dist\Accipio-<build>-windows-x64-setup.exe`.

The build puts `README.md`, `CHANGELOG.md`, `CREDITS.md` and `LICENSE` in `_internal`, but not `docs/`. That is why the README links to its other pages with full web addresses.

## The Firefox extension

`python tools\make_firefox_extension.py` makes Firefox's version from the `extension` folder. Mozilla signs it, and the signed file is `extension-firefox\accipio-firefox.xpi`.

A test fails when the signed file does not match `extension`. So every change of a script, a page or the manifest there needs a new version number and a new signature.

## Build numbers

Each commit that changes code runs `python bump_version.py`, and adds a section to `CHANGELOG.md` for the new build.

## What is not done yet

- Running a command when a download finishes. The rules editor hides that field until it works.
- Schedules.
- A listing in the Chrome Web Store.
