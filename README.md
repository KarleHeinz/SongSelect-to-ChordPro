# SongSelect2ChordPro

Wandelt Liedblätter aus [CCLI SongSelect](https://songselect.ccli.com) in saubere **ChordPro-Dateien** (`.cho`) um, mit Akkorden genau über der richtigen Silbe. Gedacht für Apps wie SongbookPro, OnSong, ChordPro-Editoren und ähnliche.

Mit einer modernen Oberfläche (Hell/Dunkel), Live-Vorschau und „Speichern unter …". Auch als Kommandozeilen-Skript nutzbar und als einzelne `.exe` baubar.

```
O [E]come all ye [B]faithful [E/G#]joyful [A]and [E/B]trium - [B]phant
```

## Funktionen

- **Exakte Umwandlung:** Akkorde, Abschnitte (Verse, Chorus, Bridge, beliebige eigene Namen), Akkordzeilen (`| C#m B/D# | E |`) und Hinweise wie `(To Ch. 1a)` oder `(x2)`.
- **Universell:** Keine Wortlisten, nichts liedspezifisch festverdrahtet. Der HTML-Modus liest nur die Struktur der Seite.
- **Metadaten:** Titel, Tonart, Tempo, Taktart sowie `{copyright}` und `{ccli}`, wenn sie im kopierten Chart stehen.
- **Auto-Import:** Lied im Browser kopieren, es erscheint automatisch in der App.
- **Text-Modus:** Für Text, bei dem die Akkorde am Wort kleben (`Ecome`), z. B. aus Word. Unsichere Stellen werden gemeldet und lassen sich von Hand festlegen.
- **Vorschau mit Farben:** Akkorde und Direktiven sind hervorgehoben.

## Voraussetzungen

- Python 3.9 oder neuer (Windows, macOS oder Linux mit Tkinter)
- Ein eigenes SongSelect-Konto mit Zugriff auf die Charts

## Installation

```bash
git clone https://github.com/<dein-name>/SongSelect2ChordPro.git
cd SongSelect2ChordPro
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python songselect_gui.py
```

> Immer `python -m pip …` benutzen. So landet das Paket garantiert in der aktiven Umgebung.

## Benutzung

### 1. Lied aus dem Browser holen

Das Tool meldet sich **nicht** bei SongSelect an und speichert keine Zugangsdaten. Du bleibst in deinem eigenen, eingeloggten Browser und kopierst nur das Lied, das du gerade offen hast. Dafür gibt es zwei Wege:

**Lesezeichen (empfohlen)**
1. In der App auf **„Lesezeichen-Code"** klicken.
2. Im Browser ein neues Lesezeichen anlegen und den Code als URL einfügen.
3. Auf einer Liedseite das Lesezeichen anklicken. Der Chart liegt dann in der Zwischenablage.

**Browser-Konsole**
1. In der App auf **„Browser-Befehl kopieren"** klicken.
2. Auf der Liedseite `F12` drücken, den Tab **Konsole** öffnen, einfügen, Enter.

### 2. Umwandeln und speichern

- **Auto-Import** einschalten, dann erscheint das kopierte Lied sofort in der App.
- Alternativ **„Aus Zwischenablage"** oder **„Datei wählen"**.
- Titel und Tonart werden, wenn möglich, automatisch erkannt. Du kannst sie überschreiben.
- Mit **„Speichern unter …"** als `.cho` ablegen.

### Kommandozeile

```bash
python songselect2chordpro.py song.html -o song.cho --title "Titel" --key E
```

| Option | Bedeutung |
|---|---|
| `-o`, `--output` | Ausgabedatei (sonst stdout) |
| `--title`, `--key` | Titel / Tonart setzen |
| `--keep Wort1,Wort2` | Text-Modus: diese Wörter sind **keine** Akkorde |
| `--chords Wort1,Wort2` | Text-Modus: diese Wörter enthalten **immer** einen Akkord |

## Als .exe bauen (Windows)

Alle Dateien liegen in einem Ordner. Dann `build.bat` doppelklicken. Sie legt bei Bedarf eine `.venv` an, installiert die Pakete dort und baut mit PyInstaller. Ergebnis: `dist\SongSelect2ChordPro.exe` (mit Icon aus `icon.ico`).

## Projektstruktur

| Datei | Zweck |
|---|---|
| `songselect_gui.py` | Oberfläche (customtkinter) |
| `songselect2chordpro.py` | Konverter, auch als Kommandozeilen-Tool |
| `icon.ico` | App-Icon |
| `build.bat` | Baut die exe mit der `.venv` |
| `requirements.txt` | Abhängigkeiten |

## Hinweise und Grenzen

- **Kein Bot, kein Scraping.** Das Tool umgeht keinen Schutz von SongSelect und holt keine Lieder automatisiert. Es verarbeitet nur, was du selbst im Browser öffnest und kopierst.
- **Urheberrecht.** Liedtexte und Akkorde sind geschützt. Nutze die erzeugten Dateien nur im Rahmen deiner CCLI-Lizenz und der SongSelect-Nutzungsbedingungen, und lade sie nicht öffentlich hoch (die `.gitignore` hält `.cho`-Dateien aus dem Repo).
- **Offizieller Export.** Mit SongSelect Premium kannst du Lieder auch direkt als ChordPro oder PDF herunterladen. Dieses Tool ist für Fälle gedacht, in denen das nicht reicht, und für Text aus anderen Quellen.
- **Seitenaufbau.** Der HTML-Modus hängt an der aktuellen Struktur der SongSelect-Seite. Ändert CCLI sie, kann eine Anpassung nötig sein. Dann gerne ein Issue mit dem kopierten HTML eines Beispiels öffnen.
- **Text-Modus.** Ohne Wörterbuch ist nicht jede Stelle eindeutig (`Beth` oder `B`+`eth`). Das Tool meldet unsichere Fälle.
- **Android.** Die App läuft nur auf dem Computer. Die `.cho`-Dateien lassen sich aufs Handy übertragen und dort in einer ChordPro-fähigen App öffnen.
- Dieses Projekt steht in keiner Verbindung zu CCLI. „SongSelect" und „CCLI" sind Marken ihrer Inhaber.

## Lizenz

[MIT](LICENSE)
