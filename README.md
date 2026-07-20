# File Renamer

A small Python desktop app for **batch-renaming large sets of files** in one action. Pick a folder, set a base name and starting number, preview the new names, then rename thousands of files safely.

Built for portfolio use: clear structure, tested core logic, standard library only (no extra runtime dependencies).

## Features

- Folder picker for the files you want to rename (files in that folder only, not subfolders)
- Base name, starting number, zero-padding, and separator (`Photo_0001.jpg`, `Photo 0001.jpg`, etc.)
- Sort by file name or last modified time before numbering
- Live preview (up to 500 rows shown)
- Two-phase rename to reduce name-collision issues mid-run
- Validation when a target filename already exists

## Requirements

- Python 3.10+
- **tkinter** (included with most official Python builds on Windows and macOS; on some Linux distros install `python3-tk`)

## Quick start

```bash
git clone https://github.com/YOUR_USERNAME/file-renamer.git
cd file-renamer
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -e ".[dev]"   # optional: editable install + pytest
python -m file_renamer    # launch the GUI
```

You can also run without installing:

```bash
set PYTHONPATH=src          # Windows cmd
$env:PYTHONPATH="src"       # PowerShell
export PYTHONPATH=src       # macOS / Linux

python -m file_renamer
```

After `pip install -e .`, use the `file-renamer` command from anywhere.

## Usage

1. Click **Browse…** and select the folder containing your files.
2. Enter a **Base name** (e.g. `Vacation`).
3. Set **Start #** and **Digits** (e.g. start `1`, digits `4` → `Vacation_0001`).
4. Choose **Separator** and **Order by** if needed.
5. Review the **Preview** list.
6. Click **Rename files** and confirm.

Only regular files in the selected folder are renamed; subfolders and hidden/temp files are skipped unless they appear as normal files in that directory.

## Development

```bash
pip install -e ".[dev]"
pytest
```

Project layout:

- `src/file_renamer/renamer.py` — planning and rename execution
- `src/file_renamer/gui.py` — tkinter UI
- `tests/` — pytest coverage for the renamer

## License

MIT — see [LICENSE](LICENSE).

## Portfolio notes

This project demonstrates:

- Separating UI from domain logic for easier testing
- Safe batch filesystem operations on Windows/macOS/Linux
- Packaging with `pyproject.toml` and a console entry point
- A README and tests suitable for public GitHub hosting

Replace `YOUR_USERNAME` in the clone URL when you publish the repo.
