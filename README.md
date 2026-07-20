# File Renamer

Batch-rename hundreds or thousands of files in one go: pick a folder, set a base name and starting number, preview the new names, then apply.

**For clients and non-developers:** download **`FileRenamer.exe`** from [Releases](https://github.com/TroyMorgan06/File-Renamer/releases) — no Python, no install wizard, no extra packages. Double-click and use. See [FOR-USERS.txt](FOR-USERS.txt) for step-by-step instructions you can send to anyone.

The app uses only the Python standard library at runtime (tkinter for the UI). The `.exe` version bundles that runtime inside the file so end users need nothing else.

## Download (recommended)

| Step | What to do |
|------|------------|
| 1 | Open **Releases** on GitHub |
| 2 | Download **`FileRenamer.exe`** from the latest release |
| 3 | Double-click it |

Windows may warn that the app is unsigned; choose **More info → Run anyway** (common for small tools without a code-signing certificate).

To publish a release yourself: tag a version (e.g. `v0.1.0`) and push — GitHub Actions builds the `.exe` automatically (see [Building the executable](#building-the-executable)).

## Features

- Folder picker for the files you want to rename (files in that folder only, not subfolders)
- Base name, starting number, zero-padding, and separator (`Photo_0001.jpg`, `Photo 0001.jpg`, etc.)
- Sort by file name or last modified time, ascending or descending
- Live preview (up to 500 rows shown)
- In-app confirmation banner (works reliably in the Windows .exe)
- Two-phase rename to reduce name-collision issues mid-run
- Clearer errors for locked files / OneDrive sync issues
- Validation when a target filename already exists
- Modern Windows folder picker and refreshed desktop UI

## Usage

1. Click **Browse…** and select the folder containing your files.
2. Enter a **Base name** (e.g. `Vacation`).
3. Set **Start #** and **Digits** (e.g. start `1`, digits `4` → `Vacation_0001`).
4. Choose **Separator** and **Order by** if needed.
5. Review the **Preview** list.
6. Click **Rename files** and confirm.

Only regular files in the selected folder are renamed.

## Run from source (developers)

Requires Python 3.10+ and tkinter (included with the official Windows installer from [python.org](https://www.python.org/downloads/)).

```powershell
git clone https://github.com/TroyMorgan06/File-Renamer.git
cd file-renamer
$env:PYTHONPATH = "src"
python -m file_renamer
```

Tests:

```powershell
python -m pip install pytest
$env:PYTHONPATH = "src"
python -m pytest
```

## Building the executable

Only needed when **you** want to produce `FileRenamer.exe` (not end users).

```powershell
cd file-renamer
.\scripts\build-windows.ps1
```

Output: `dist\FileRenamer.exe`. Upload that file to a GitHub Release, or push a tag `v0.1.0` and let the workflow in `.github/workflows/release-windows.yml` build and attach it.

PyInstaller is a **build-time** tool only — it is not required to run the `.exe`.

## Project layout

- `src/file_renamer/renamer.py` — planning and rename execution
- `src/file_renamer/gui.py` — desktop UI
- `tests/` — pytest for the renamer logic
- `FOR-USERS.txt` — plain-language instructions for non-technical users

## License

MIT — see [LICENSE](LICENSE).

