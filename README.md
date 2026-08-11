# Word's Quest - Photo Dictionary

A small desktop dictionary app built with Python and Tkinter. Type a word,
see its definition, and see a matching illustration alongside it. You can
also add new words directly from the app, and they're saved to the local
dictionary file for future lookups.

![Word's Quest screenshot](docs/screenshot.png)

## Features

- **Word lookup** - search the local dictionary for a word and see its
  definition instantly.
- **Photo matching** - words that have a matching illustration under
  `assets/images/` show the picture alongside the definition, scaled to fit
  without distortion.
- **Graceful empty states** - searching for a word that isn't in the
  dictionary shows a clear "not found" message instead of crashing or
  leaving a blank screen; words without a matching photo show a "no picture
  available" placeholder instead of a broken image.
- **Add your own words** - a second tab lets you add a new word and meaning,
  which is appended to `data/dictionary.csv` and immediately available to
  search.
- **Live word count** - a status line at the bottom tracks how many words are
  currently in the dictionary.

## Tech stack

- Python 3
- Tkinter / `ttk` for the UI, with a custom `ttk.Style` theme (no default
  gray Tk look)
- [Pillow](https://python-pillow.org/) for loading and resizing photos
- The standard library `csv` module for reading and writing the dictionary

## Data source

Word definitions live in [`data/dictionary.csv`](data/dictionary.csv), a
simple two-column CSV (`name,meaning`). The app reads this file at startup
and writes new entries back to it when you use the "Add a Word" tab - there
is no network call or web scraping involved, so the app works fully offline
and lookups are instant.

The illustrations in `assets/images/` are sample stock images bundled only
as placeholder content for this demo. They are not original photography and
carry no redistribution license - swap them out for your own licensed or
original images if you plan to use this project for anything beyond a
personal portfolio piece. See the note at the bottom of [`LICENSE`](LICENSE)
for details.

## Project structure

```
main.py                    entry point - creates the Tk root and launches the app
photo_dictionary/
    data.py                 loads/searches/updates the dictionary CSV and image index
    ui.py                    ttk widgets, layout, styling, and the two app tabs
data/dictionary.csv         word/meaning pairs
assets/images/               illustrations, matched to words by filename
assets/logo.jpg               small app logo shown in the header
docs/screenshot.png         screenshot used in this README
```

## Setup

Requires Python 3.9+ with Tkinter available (Tkinter ships with the standard
python.org installers on Windows and macOS; on Linux you may need to install
your distribution's `python3-tk` package separately).

```bash
git clone https://github.com/Jenks00/Photo-Dictionary-with-python-Tkinter.git
cd Photo-Dictionary-with-python-Tkinter

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
python main.py
```

## Adding your own words and pictures

- To add a word from within the app, use the "Add a Word" tab - it writes
  straight to `data/dictionary.csv`.
- To attach a picture to a word, drop an image into `assets/images/` named
  after the word (e.g. `assets/images/lighthouse.jpg` for the word
  "lighthouse"). Matching is case-insensitive, so `Lighthouse.jpg` works too.

## Packaging

To share a standalone build that doesn't require Python to be installed,
package it with [PyInstaller](https://pyinstaller.org/):

```bash
pip install pyinstaller
pyinstaller --noconsole --onefile --add-data "data;data" --add-data "assets;assets" main.py
```

(On macOS/Linux, use `:` instead of `;` in `--add-data`.) The bundled
executable will be created under `dist/`.

## Notes on this version

This is a redesign of an earlier version of the project. The original had
several duplicate, half-finished screens wired together with a fragile
"import a module to open its window" navigation trick, which broke as soon
as you tried to navigate back and forth between screens. This version
consolidates everything into a single window with proper tab-based
navigation, fixes that navigation bug, and rebuilds the UI with `ttk`
styling, consistent spacing, and clearer empty/error states.
