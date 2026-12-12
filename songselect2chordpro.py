#!/usr/bin/env python3
"""
SongSelect -> ChordPro  (universell, keine Wortlisten)

HTML-Modus (exakt, für jedes Lied):
    Der Inhalt von <pre class="cproSongBody"> wird anhand der Struktur gelesen
    (Abschnitte, Zeilen, Akkord/Text-Paare). Es gibt keine Wortlisten.

Text-Modus (Word-/Notepad-Kopie, Akkorde kleben am Wort, z. B. "Ecome"):
    Ob "Ecome" ein Akkord ist, wird aus dem Lied selbst gelernt (Wortschatz aus
    eindeutigen Stellen). Unsichere Fälle werden gemeldet und lassen sich mit
    --keep / --chords festlegen.

Aufruf:
    python songselect2chordpro.py song.html -o song.cho
"""
import re
import sys
import argparse
from html.parser import HTMLParser

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹♯♭", "0123456789#b")


def norm(s):
    return s.translate(SUP)


# --------------------------------------------------------------- Akkordgrammatik
ROOT = r"[A-G](?:#|b)?"
QUAL = r"(?:maj|min|dim|aug|add|sus|M|m|\+|°|ø)?"
EXT = r"(?:\d{1,2}|sus\d?|add\d{1,2}|b\d|#\d|\([^)]*\))*"
BASS = r"(?:/" + ROOT + r")?"
CHORD = ROOT + QUAL + EXT + BASS
CHORD_FULL = re.compile(r"^\(?" + CHORD + r"\)?$")
CHORD_GLUED = re.compile(r"^(\(?)(" + CHORD + r")(\)?)(.*)$", re.S)
BARLIKE = re.compile(r"^(?:\|+|\|\||:?\|:?|%|\.|-|N\.?C\.?|x\d+|\[?x\d+\]?)$", re.I)


def is_chord(tok):
    return bool(CHORD_FULL.match(norm(tok)))


# --------------------------------------------------------------- Abschnittsnamen
# Nur eine Zuordnung Name -> ChordPro-Typ. Unbekannte Namen funktionieren trotzdem
# (werden als {comment: ...} ausgegeben, der Inhalt bleibt erhalten).
KIND = [
    ("verse", ("verse", "vers", "strophe", "couplet", "estrofa", "strofa", "verso")),
    ("chorus", ("chorus", "refrain", "refr", "coro", "estribillo", "ritornello", "pre-chorus",
                "prechorus", "pre chorus", "alternate chorus")),
    ("bridge", ("bridge", "bridge", "brücke", "puente", "pont", "ponte")),
]


def directive(name):
    n = name.strip().lower()
    for kind, keys in KIND:
        if any(n.startswith(k) for k in keys):
            return kind
    return None


def nice(name):
    name = name.strip()
    return name[:1].upper() + name[1:]


# --------------------------------------------------------------- Ausgabe
class Writer:
    def __init__(self):
        self.out = []
        self.env = None

    def close(self):
        if self.env:
            self.out.append("{end_of_%s}" % self.env)
            self.env = None

    def section(self, name):
        self.close()
        name = name.strip()
        if not name:
            return
        kind = directive(name)
        self.out.append("")
        if kind:
            self.out.append("{start_of_%s: %s}" % (kind, nice(name)))
            self.env = kind
        else:
            self.out.append("{comment: %s}" % nice(name))

    def chord_line(self, text):
        text = re.sub(r"\s+", " ", norm(text)).strip()
        if not text:
            return
        if "|" in text:
            self.out.append("{start_of_grid}\n%s\n{end_of_grid}" % text)
        else:
            self.out.append(" ".join("[%s]" % t for t in text.split()))

    def lyric_line(self, text):
        text = re.sub(r" {2,}", " ", text).rstrip()
        m = re.fullmatch(r"\((.*)\)", text.strip())
        if m:  # komplette Zeile in Klammern: Anweisung wie (REPEAT), (x2), ...
            text = "{comment: %s}" % m.group(1)
        if text:
            self.out.append(text)

    def comment(self, text):
        self.out.append("{comment: %s}" % text.strip().strip("()"))

    def result(self):
        self.close()
        return "\n".join(self.out).strip() + "\n"


# --------------------------------------------------------------- HTML-Modus
class SongHTML(HTMLParser):
    """Liest cproSongSection / cproSongLine / chordWrapper / cproDirection aus."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.sections = []      # [name, [lines]]
        self.line = None
        self.wrap = None
        self.in_comment = False
        self.in_title = False
        self.in_dir = False
        self.comment = ""
        self.title = ""
        self.dirtext = ""
        self.in_num = False
        self.in_li = False
        self.ccli = ""
        self.copyright = []
        self.buf = ""

    def _sec(self):
        if not self.sections:
            self.sections.append(["", []])
        return self.sections[-1]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        self.stack.append((tag, classes))
        if "cproSongSection" in classes:
            self.sections.append(["", []])
        elif "cproComment" in classes:
            self.in_comment, self.comment = True, ""
        elif "cproTitle" in classes:
            self.in_title, self.title = True, ""
        elif "cproSongLine" in classes:
            self.line = {"only": "chordsOnly" in classes, "items": []}
            self._sec()[1].append(self.line)
        elif "chordWrapper" in classes:
            self.wrap = {"chord": "", "name": a.get("data-chordname"), "text": "", "inchord": 0}
        elif "cproDirection" in classes:
            self.in_dir, self.dirtext = True, ""
        elif "songnumber" in classes:
            self.in_num, self.buf = True, ""
        elif tag == "li" and "copyright" in self.cls_above():
            self.in_li, self.buf = True, ""
        elif self.wrap is not None and "chord" in classes:
            self.wrap["inchord"] += 1
            if a.get("data-chordname"):
                self.wrap["name"] = a["data-chordname"]
            self.stack[-1] = (tag, classes + ["__chord__"])
        elif tag == "br" and self.line is not None:
            self.line["items"].append(("text", " "))

    def cls_above(self):
        out = set()
        for _t, c in self.stack[:-1]:
            out.update(c)
        return out

    def handle_endtag(self, tag):
        if not self.stack:
            return
        _t, classes = self.stack.pop()
        if "cproSongLine" in classes:
            self.line = None
        if "songnumber" in classes:
            self.in_num = False
            m = re.search(r"\d+", self.buf)
            if m:
                self.ccli = m.group(0)
        if tag == "li" and self.in_li:
            self.in_li = False
            if self.buf.strip():
                self.copyright.append(re.sub(r"\s+", " ", self.buf).strip())
        if "cproComment" in classes:
            self.in_comment = False
            self._sec()[0] = self.comment.strip()
        elif "cproTitle" in classes:
            self.in_title = False
        elif "cproDirection" in classes:
            self.in_dir = False
            if self.line is not None:
                self.line["items"].append(("dir", self.dirtext.strip()))
        elif "chordWrapper" in classes and self.wrap is not None:
            w = self.wrap
            chord = (w["name"] or w["chord"]).strip()
            if self.line is not None:
                self.line["items"].append(("wrap", chord, w["text"]))
            self.wrap = None
        elif "__chord__" in classes and self.wrap is not None:
            self.wrap["inchord"] -= 1

    def handle_data(self, data):
        if self.in_num or self.in_li:
            self.buf += data
        elif self.in_comment:
            self.comment += data
        elif self.in_title:
            self.title += data
        elif self.in_dir:
            self.dirtext += data
        elif self.wrap is not None:
            if self.wrap["inchord"]:
                self.wrap["chord"] += data
            else:
                self.wrap["text"] += data
        elif self.line is not None:
            self.line["items"].append(("text", data.replace("\n", "")))


def convert_html(src):
    p = SongHTML()
    p.feed(src)
    w = Writer()
    for name, lines in p.sections:
        w.section(name)
        for ln in lines:
            if ln["only"]:
                w.chord_line(" ".join(norm(it[1]) for it in ln["items"] if it[0] == "wrap"))
                continue
            s = ""
            for it in ln["items"]:
                if it[0] == "wrap":
                    s += ("[%s]" % norm(it[1]) if it[1] else "") + it[2]
                elif it[0] == "dir":
                    s += " {comment: %s}" % it[1].strip("()")
                else:
                    s += it[1]
            w.lyric_line(s)
    return w.result(), p.title.strip(), p.copyright, p.ccli


# --------------------------------------------------------------- Text-Modus
def word_key(s):
    return re.sub(r"[^\w']+", "", s.lower())


def looks_like_header(s, prev_blank, next_exists):
    t = s.strip()
    if not t or len(t.split()) > 4:
        return False
    if re.fullmatch(r"\[[^\]]+\]\s*(?:\[?x\d+\]?)?", t) or t.endswith(":"):
        return True
    if not (prev_blank and next_exists):
        return False
    first = t.lower().lstrip("[(")
    if directive(first) is not None or re.search(r"\d+[a-z]?\s*\)?\]?$", t):
        return True
    return False


def chords_only(tokens):
    return bool(tokens) and all(
        BARLIKE.match(t) or t.strip("|") == "" or is_chord(t.strip("|")) for t in tokens
    )


def convert_text(src, keep=frozenset(), force=frozenset()):
    lines = [l.rstrip() for l in norm(src).splitlines()]

    # ---- Pass 1: Wortschatz aus eindeutigen Stellen lernen
    vocab = set()
    strong = []   # (token, chord, rest)

    def classify_pass(learn):
        for ln in lines:
            toks = ln.split()
            for i, tok in enumerate(toks):
                m = CHORD_GLUED.match(tok)
                if not m or not m.group(4):
                    if not m:
                        vocab.add(word_key(tok))
                    continue
                ch, rest = m.group(2), m.group(4)
                if strong_split(ch, rest):
                    vocab.add(word_key(rest))
    def strong_split(ch, rest):
        # Rest beginnt NICHT mit Kleinbuchstabe (ECome, F#-, C#m(...)) oder Akkord hat # / b / Slash / Ziffer
        return (not rest[0].islower() and rest[0] not in "#/)b") or bool(re.search(r"[#/\d(]", ch))

    classify_pass(True)
    classify_pass(True)

    unsure = []

    def candidates(tok):
        for end in range(len(tok), 0, -1):
            head, rest = tok[:end], tok[end:]
            if CHORD_FULL.match(head) and not (rest and rest[0] in "#/)"):
                yield head, rest

    def score(head, rest):
        """Wie plausibel ist 'head ist Akkord, rest ist Text'? Nur Indizien, keine Wortlisten."""
        if rest == "":
            return 10
        c = head.strip("()")
        sc = 0
        if not rest[0].islower():            # ECome, F#-, (C#m)Lord ...
            sc += 3
        if re.search(r"[#/\d]", c):          # C#, E/G#, F#m7 kommen in Wörtern kaum vor
            sc += 2
        wr = word_key(rest)
        if wr in vocab:                      # Rest ist ein Wort, das im Lied eindeutig vorkommt
            sc += 3
        if len(wr) >= 4:
            sc += 1
        return sc

    def decide(tok):
        keepk = {word_key(k) for k in keep}
        forcek = {word_key(k) for k in force}
        if not CHORD_GLUED.match(tok) or word_key(tok) in keepk:
            return None
        cands = [(score(h, r), -len(h), h, r) for h, r in candidates(tok)]
        if not cands:
            return None
        sc, _l, head, rest = max(cands)
        if word_key(tok) in forcek:
            return head, rest
        wt = word_key(tok)
        word_sc = 4 if wt in vocab else 0
        if sc > word_sc:
            if sc <= 1:
                unsure.append("%s → [%s]%s" % (tok, head, rest))
            return head, rest
        if word_sc == 0:
            unsure.append("%s → Wort" % tok)
        return None

    w = Writer()
    n = len(lines)
    for idx, raw in enumerate(lines):
        s = raw.strip()
        if not s:
            continue
        prev_blank = idx == 0 or not lines[idx - 1].strip()
        if looks_like_header(s, prev_blank, idx + 1 < n):
            w.section(s.strip("[]: "))
            continue
        toks = s.split()
        if chords_only(toks):
            w.chord_line(s)
            continue
        tail = ""
        mt = re.search(r"\s*\(([^)]*)\)\s*$", s)
        if mt and not is_chord(mt.group(0).strip()):
            tail = " {comment: %s}" % mt.group(1)
            s = s[: mt.start()]
            toks = s.split()
        out, pending = [], None
        for j, tok in enumerate(toks):
            if tok.startswith("N.C.") and tok != "N.C.":
                d = ("N.C.", tok[4:])
            else:
                d = decide(tok)
            if d is not None and d[1] == "":
                # alleinstehender Akkord -> ans nächste Wort hängen,
                # ein einzelnes "A" nur am Zeilenende (sonst Artikel)
                if d[0] == "A" and j != len(toks) - 1:
                    d = None
                else:
                    if pending:
                        out.append("[%s]" % pending)
                    pending = d[0]
                    continue
            if d is not None:
                tok = "[%s]%s" % d
            if pending:
                tok = "[%s]%s" % (pending, tok)
                pending = None
            out.append(tok)
        if pending:
            out.append("[%s]" % pending)
        w.lyric_line(" ".join(out) + tail)
    warn = sorted(set(unsure))
    return w.result(), warn


# --------------------------------------------------------------- API / CLI
class ConvertError(Exception):
    pass


def split_words(s):
    return {x.strip() for x in re.split(r"[,;\n]", s or "") if x.strip()}


def convert_source(src, title="", key="", keep="", chords=""):
    """Rückgabe: (chordpro_text, warnungen). Wirft ConvertError bei unbrauchbarer Eingabe."""
    if not src.strip():
        raise ConvertError("Die Eingabe ist leer.")
    if "cproSong" not in src and re.search(r"<(!doctype|html|head)", src, re.I):
        raise ConvertError(
            "Das ist eine komplett gespeicherte Webseite ohne Songdaten (der Chart liegt im Shadow-DOM).\n"
            "Bitte den Konsolenbefehl benutzen, der das <pre class=\"cproSongBody\"> kopiert.")
    warn = []
    extra = ""
    if "cproSong" in src:
        body, found_title, copyr, ccli = convert_html(src)
        title = title or found_title
        for c in copyr:
            extra += "{copyright: %s}\n" % c
        if ccli:
            extra += "{ccli: %s}\n" % ccli
        # Kopfbereich (falls mitkopiert): "Key - E | Tempo - 79 | Time - 4/4"
        pre = src.find("<pre")
        head_txt = re.sub(r"<[^>]+>", " ", src[:pre] if pre > 0 else "")
        head_txt = norm(re.sub(r"\s+", " ", head_txt))
        if not key:
            m = re.search(r"\bKey\s*[-–:]\s*([A-G][#b]?m?)\b", head_txt)
            key = m.group(1) if m else ""
        m = re.search(r"\bTempo\s*[-–:]\s*(\d{2,3})\b", head_txt)
        if m:
            extra += "{tempo: %s}\n" % m.group(1)
        m = re.search(r"\bTime\s*[-–:]\s*(\d{1,2}/\d{1,2})\b", head_txt)
        if m:
            extra += "{time: %s}\n" % m.group(1)
    else:
        body, unsure = convert_text(src, split_words(keep), split_words(chords))
        if unsure:
            warn.append("Unsicher: " + "; ".join(unsure) +
                        " – bei Bedarf unter „Kein Akkord“ bzw. „Immer Akkord“ eintragen.")
    head = ""
    if title:
        head += "{title: %s}\n" % title
    if key:
        head += "{key: %s}\n" % key
    return head + extra + body, warn


def main():
    ap = argparse.ArgumentParser(description="SongSelect -> ChordPro")
    ap.add_argument("input", nargs="?", help="Datei (.html/.txt); ohne Angabe: stdin")
    ap.add_argument("-o", "--output")
    ap.add_argument("--title", default="")
    ap.add_argument("--key", default="")
    ap.add_argument("--keep", default="", help="Text-Modus: Wörter, die KEINE Akkorde sind")
    ap.add_argument("--chords", default="", help="Text-Modus: Wörter, die einen Akkord enthalten")
    a = ap.parse_args()
    src = open(a.input, encoding="utf-8-sig").read() if a.input else sys.stdin.read()
    try:
        res, warn = convert_source(src, a.title, a.key, a.keep, a.chords)
    except ConvertError as e:
        sys.exit(str(e))
    if a.output:
        open(a.output, "w", encoding="utf-8").write(res)
    else:
        sys.stdout.write(res)
    for x in warn:
        print("\n" + x, file=sys.stderr)


if __name__ == "__main__":
    main()
