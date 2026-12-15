# OpenTFC

A small, open-source spiritual successor to OldTimer's **TFC** (Temp File
Cleaner) — the one-button tool techs used for years to clear junk off a
machine before running anything else. OldTimer's original is unmaintained
and no longer reliable on current Windows versions, so this is a from-scratch
rewrite with the same philosophy: no settings to get wrong, no bundled
toolbars, just empty the temp folders and get out of the way.

![OpenTFC main window, showing a preview of temp files that would be removed](docs/screenshot.png)

## Download

Prebuilt binaries for Windows, macOS, and Linux are attached to each
[release](https://github.com/heartlandtechforge/opentfc/releases/latest) —
no Python install required. On the latest release page, under **Assets**:

- **Windows** — download `OpenTFC-windows.exe`, then double-click it to run.
  Windows SmartScreen may warn that it's from an unrecognized publisher
  (it's unsigned); click **More info** → **Run anyway**.
- **macOS** — download `OpenTFC-macos.zip`, unzip it, then **right-click
  (or Control-click) `OpenTFC.app` → Open → Open** the first time (plain
  double-clicking will be blocked by Gatekeeper since the app isn't
  notarized). After that first approval it opens normally.
- **Linux** — download `OpenTFC-linux`, then in a terminal:
  `chmod +x OpenTFC-linux && ./OpenTFC-linux`

## What it does

- Empties temp folders: the OS-wide temp directory (`Windows\Temp`, `/tmp`,
  `/var/tmp`) and the current user's own temp folder.
- Optionally clears browser **caches only** — Chrome, Firefox, Edge, Brave,
  Opera, and Safari — never history, cookies, saved passwords, or bookmarks.
- If run as Administrator/root, can do the same for every user account on
  the machine, not just the one you're logged in as.
- Never deletes a target directory itself, only what's inside it, so apps
  that expect their temp/cache folder to exist don't break.
- Skips anything in use (e.g. locked by a running program) instead of
  failing — no forced reboot required.
- "Preview only" mode shows what would be removed, and how much space it
  would free, without deleting anything.

It does **not** touch browser history, cookies, saved passwords, prefetch
files, or the registry. That's out of scope on purpose.

## Running it

Requires Python 3.9+ (Tkinter is included with the standard Windows and
macOS installers; on Linux install your distro's `tk` package, e.g.
`sudo pacman -S tk` or `sudo apt install python3-tk`).

```bash
python3 -m opentfc
```

For a double-click-and-go executable (no Python install required on the
target machine), build one with [PyInstaller](https://pyinstaller.org/):

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name OpenTFC launcher.py
```

The resulting binary lands in `dist/`.

## Scripted / headless use

For cleaning many machines without clicking through a GUI each time, pass
flags instead:

```bash
opentfc --clean                     # clean current user's temp folders
opentfc --clean --browsers          # also clear browser caches
opentfc --clean --browsers --all-users   # requires Administrator/root
opentfc --dry-run --browsers        # preview only, nothing is deleted
```

Output is printed to the console and also written to a timestamped log file
in the system temp directory — useful on Windows, where a `--windowed`
build has no console to print to in the first place.

## Running the tests

```bash
python3 -m unittest discover -s tests
```

## Safety notes

- The cleaner refuses to act on root-ish paths (`/`, a drive root, your home
  directory itself) even if a path computation goes wrong somewhere
  upstream — see `opentfc/cleaner.py`.
- All target directories are built from an explicit allowlist in
  `opentfc/paths.py`; nothing is ever deleted based on a user-supplied path.

## Contributing

Issues and PRs welcome — especially reports of temp/cache paths on OSes or
browsers not yet covered in `opentfc/paths.py`.

## License

MIT — see [LICENSE](LICENSE).
