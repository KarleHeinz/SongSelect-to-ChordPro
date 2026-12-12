# SongSelect2ChordPro

Converts lead sheets from [CCLI SongSelect](https://songselect.ccli.com) into clean **ChordPro files** (`.cho`), with chords positioned above the correct syllable. Designed for apps such as SongbookPro, OnSong, ChordPro editors, and similar tools.

It also features a modern interface (light/dark mode), live preview, and **Save As**. It can be used as a command-line script or built as a standalone `.exe`.

## Features

- **Accurate conversion:** Chords, sections (verse, chorus, bridge, and custom names), chord lines (`| C#m B/D# | E |`), and annotations such as `(To Ch. 1a)` or `(x2)`.
- **Universal:** No word lists and no song-specific hardcoding. HTML mode reads only the structure of the page.
- **Metadata:** Title, key, tempo, time signature, and `{copyright}` and `{ccli}` metadata when present in the copied chart.
- **Automatic import:** Copy a song in the browser, and it automatically appears in the app.
- **Text mode:** Designed for text in which the chords are attached to words (`Ecome`), such as text copied from Word. Ambiguous matches are reported and can be resolved manually.
- **Color-coded preview:** Chords and directives are highlighted.

## Requirements

- Python 3.9 or newer (Windows, macOS, or Linux with Tkinter)
- A personal SongSelect account with access to the charts

## Installation

```bash
git clone https://github.com/<your-name>/SongSelect2ChordPro.git
cd SongSelect2ChordPro
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python songselect_gui.py
```

> Always use `python -m pip …`. This ensures that the package is installed in the active environment.

## Usage

### 1. Get the song from the browser

The tool does not log in to SongSelect or store any credentials. You remain logged in to your own browser and copy only the song you currently have open. There are two ways to do this:

**Bookmark (recommended)**
1. In the app, click **“Bookmarklet code.”**
2. Create a new bookmark in your browser and paste the code into the URL field.
3. Open a song page and click the bookmark. The chart is copied to your clipboard.

**Browser console**
1. In the app, click **“Copy browser command.”**
2. On the song page, press `F12`, open the **Console** tab, paste the command, and press Enter.

### 2. Convert and save

- Enable **Automatic Import**, and the copied song will appear in the app immediately.
- Alternatively, use **“From Clipboard”** or **“Choose File.”**
- The title and key are detected automatically when possible. You can overwrite them.
- Use **“Save As…”** to save the result as a `.cho` file.

### Command line

```bash
python songselect2chordpro.py song.html -o song.cho --title "Title" --key E
```

| Option | Description |
|---|---|
| `-o`, `--output` | Output file (default: stdout) |
| `--title`, `--key` | Set the title/key |
| `--keep Word1,Word2` | Text mode: these words are **not** chords |
| `--chords Word1,Word2` | Text mode: these words **always** contain a chord |

## Build as a Windows `.exe`

All project files must be in one folder. Then double-click `build.bat`. It creates a `.venv` if necessary, installs the packages inside it, and builds the application with PyInstaller. The result is `dist\SongSelect2ChordPro.exe`, using the icon from `icon.ico`.

## Create a Windows release

Under **Actions → Build Windows release → Run workflow**, enter a semantic version, for example `1.2.0` or `1.2.0-beta.1`. The action builds the Windows executable and creates a ZIP package with an SHA-256 checksum and a GitHub release.

Alternatively, push a tag such as `v1.2.0`. The action will then automatically create the corresponding release.

## Project structure

| File | Purpose |
|---|---|
| `songselect_gui.py` | Graphical interface (customtkinter) |
| `songselect2chordpro.py` | Converter and command-line tool |
| `icon.ico` | Application icon |
| `build.bat` | Builds the executable using `.venv` |
| `requirements.txt` | Dependencies |

## Notes and limitations

- **No bot or scraping.** The tool does not bypass SongSelect's protections or retrieve songs automatically. It only processes what you open and copy yourself in the browser.
- **Copyright.** Song lyrics and chords are protected. Use the generated files only within the scope of your CCLI license and the SongSelect terms of use, and do not upload them publicly (the `.gitignore` excludes `.cho` files from the repository).
- **Page structure.** HTML mode depends on the current structure of the SongSelect page. If CCLI changes that structure, an update may be required. In that case, please open an issue and include the copied HTML from an example.
- **Text mode.** Without a dictionary, not every position can be identified unambiguously (`Beth` or `B` + `eth`). The tool reports uncertain cases.
- This project is not affiliated with CCLI. “SongSelect” and “CCLI” are trademarks of their respective owners.

## License

[MIT](LICENSE)
