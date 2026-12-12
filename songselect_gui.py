#!/usr/bin/env python3
"""
SongSelect -> ChordPro  (grafische Oberfläche)

Benötigt: pip install customtkinter
Starten:  python songselect_gui.py
"""
import os
import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from songselect2chordpro import ConvertError, convert_source

APP_NAME = "SongSelect → ChordPro"
# Kopiert den ganzen Chart-Container (Kopfbereich + Songtext) ohne die riesigen <style>-Blöcke
CONSOLE_CMD = (
    "copy((()=>{const d=document.querySelector('#ChordSheetViewerContainer')"
    ".shadowRoot.querySelector('div').cloneNode(true);"
    "d.querySelectorAll('style').forEach(s=>s.remove());return d.outerHTML})())"
)
# Lesezeichen: ein Klick auf der Liedseite kopiert den Chart in die Zwischenablage
BOOKMARKLET = (
    "javascript:(async()=>{try{const d=document.querySelector('#ChordSheetViewerContainer')"
    ".shadowRoot.querySelector('div').cloneNode(true);"
    "d.querySelectorAll('style').forEach(s=>s.remove());"
    "await navigator.clipboard.writeText(d.outerHTML);alert('Lied kopiert')}"
    "catch(e){alert('Kein Chart gefunden: '+e.message)}})()"
)
ACCENT = "#7c5cd6"
ACCENT_HOVER = "#6a4bc2"

ctk.set_appearance_mode("system")
ctk.set_default_color_theme("blue")


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1100x700")
        self.minsize(860, 560)
        # CTk setzt unter Windows nach ~200 ms sein eigenes Icon, deshalb verzögert setzen
        self.after(300, self._set_icon)
        self.source = ""
        self.source_name = ""
        self._last_clip = None
        self.mono = ctk.CTkFont(family="Consolas", size=13)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_header()
        self._build_body()
        self._build_footer()
        self._placeholder()

    def _set_icon(self):
        try:
            self.iconbitmap(resource_path("icon.ico"))
        except Exception:
            pass

    # ------------------------------------------------------------ UI
    def _build_header(self):
        bar = ctk.CTkFrame(self, corner_radius=0, fg_color=("#ffffff", "#1c1c22"))
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(4, weight=1)

        ctk.CTkLabel(bar, text="SongSelect → ChordPro",
                     font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, padx=(20, 24), pady=16)

        self.btn_open = ctk.CTkButton(bar, text="📂  Datei wählen", width=150, height=36,
                                      fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                      command=self.choose_file)
        self.btn_open.grid(row=0, column=1, padx=4)

        self.btn_paste = ctk.CTkButton(bar, text="📋  Aus Zwischenablage", width=180, height=36,
                                       fg_color="transparent", border_width=1,
                                       text_color=("gray10", "gray90"),
                                       command=self.paste_clipboard)
        self.btn_paste.grid(row=0, column=2, padx=4, sticky="w")

        self.btn_cmd = ctk.CTkButton(bar, text="🌐  Browser-Befehl kopieren", width=210, height=36,
                                     fg_color="transparent", border_width=1,
                                     text_color=("gray10", "gray90"),
                                     command=self.copy_console_cmd)
        self.btn_cmd.grid(row=0, column=3, padx=4)

        self.auto = ctk.CTkSwitch(bar, text="Auto-Import", command=self.toggle_auto,
                                  progress_color=ACCENT)
        self.auto.grid(row=0, column=4, padx=(14, 4))

        self.theme = ctk.CTkSegmentedButton(bar, values=["Hell", "Dunkel"],
                                            command=self.set_theme, width=130,
                                            selected_color=ACCENT, selected_hover_color=ACCENT_HOVER)
        self.theme.set("Dunkel" if ctk.get_appearance_mode() == "Dark" else "Hell")
        self.theme.grid(row=0, column=5, padx=20)

    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=(14, 6))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        # Optionen
        opts = ctk.CTkFrame(body, corner_radius=12)
        opts.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        opts.grid_columnconfigure(7, weight=1)

        ctk.CTkLabel(opts, text="Titel").grid(row=0, column=0, padx=(16, 6), pady=12)
        self.e_title = ctk.CTkEntry(opts, width=280, placeholder_text="z. B. O Come All Ye Faithful")
        self.e_title.grid(row=0, column=1, padx=(0, 16))
        ctk.CTkLabel(opts, text="Tonart").grid(row=0, column=2, padx=(0, 6))
        self.e_key = ctk.CTkEntry(opts, width=70, placeholder_text="E")
        self.e_key.grid(row=0, column=3, padx=(0, 16))
        ctk.CTkLabel(opts, text="Kein Akkord").grid(row=0, column=4, padx=(0, 6))
        self.e_keep = ctk.CTkEntry(opts, width=150, placeholder_text="Text-Modus: Beth,Christ")
        self.e_keep.grid(row=0, column=5, padx=(0, 16))
        ctk.CTkLabel(opts, text="Immer Akkord").grid(row=0, column=6, padx=(0, 6))
        self.e_force = ctk.CTkEntry(opts, width=150, placeholder_text="Text-Modus: Bhem")
        self.e_force.grid(row=0, column=7, padx=(0, 16), sticky="w")
        for e in (self.e_title, self.e_key, self.e_keep, self.e_force):
            e.bind("<KeyRelease>", lambda _e: self.convert())

        # Zwei Spalten: Eingabe / Ausgabe
        panes = ctk.CTkFrame(body, fg_color="transparent")
        panes.grid(row=1, column=0, sticky="nsew")
        panes.grid_columnconfigure((0, 1), weight=1, uniform="p")
        panes.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(panes, text="EINGABE  (SongSelect-HTML oder Text)",
                     font=ctk.CTkFont(size=11, weight="bold"), text_color="gray").grid(
            row=0, column=0, sticky="w", padx=4, pady=(0, 4))
        ctk.CTkLabel(panes, text="CHORDPRO-VORSCHAU",
                     font=ctk.CTkFont(size=11, weight="bold"), text_color="gray").grid(
            row=0, column=1, sticky="w", padx=4, pady=(0, 4))

        self.t_in = ctk.CTkTextbox(panes, font=self.mono, corner_radius=12, wrap="none")
        self.t_in.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.t_out = ctk.CTkTextbox(panes, font=self.mono, corner_radius=12, wrap="none")
        self.t_out.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        self.t_in.bind("<KeyRelease>", lambda _e: self._input_edited())
        self.t_in.bind("<<Paste>>", lambda _e: self.after(50, self._input_edited))

        self._tag_colors()

    def _build_footer(self):
        foot = ctk.CTkFrame(self, corner_radius=0, fg_color=("#ffffff", "#1c1c22"))
        foot.grid(row=2, column=0, sticky="ew")
        foot.grid_columnconfigure(0, weight=1)

        self.status = ctk.CTkLabel(foot, text="Bereit.", anchor="w", text_color="gray")
        self.status.grid(row=0, column=0, sticky="w", padx=20, pady=14)

        ctk.CTkButton(foot, text="Lesezeichen-Code", width=150, height=36,
                      fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"),
                      command=self.copy_bookmarklet).grid(row=0, column=1, padx=4)
        ctk.CTkButton(foot, text="Ausgabe kopieren", width=150, height=36,
                      fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"),
                      command=self.copy_output).grid(row=0, column=2, padx=4)
        self.btn_save = ctk.CTkButton(foot, text="💾  Speichern unter …", width=190, height=36,
                                      fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                      command=self.save_as, state="disabled")
        self.btn_save.grid(row=0, column=3, padx=(4, 20))

    # ------------------------------------------------------------ Hilfen
    def _tag_colors(self):
        tb = self.t_out._textbox
        tb.tag_config("dir", foreground="#8f6df0")
        tb.tag_config("chord", foreground="#2f9e6f")

    def _placeholder(self):
        self.t_in.insert("1.0", "")
        self.set_status("Datei wählen, aus der Zwischenablage einfügen oder Text direkt hier hineinkopieren.")

    def set_theme(self, v):
        ctk.set_appearance_mode("dark" if v == "Dunkel" else "light")

    def set_status(self, text, error=False):
        self.status.configure(text=text, text_color="#d9534f" if error else "gray")

    def copy_to_clipboard(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)

    def copy_console_cmd(self):
        self.copy_to_clipboard(CONSOLE_CMD)
        self.set_status("Befehl kopiert. In SongSelect: Lied öffnen, F12 → Konsole, einfügen + Enter, "
                        "dann hier „Aus Zwischenablage“ klicken.")

    # ------------------------------------------------------------ Auto-Import
    def copy_bookmarklet(self):
        self.copy_to_clipboard(BOOKMARKLET)
        self.set_status("Lesezeichen-Code kopiert: neues Lesezeichen anlegen, als URL einfügen. "
                        "Auf einer Liedseite anklicken, dann erscheint das Lied hier (Auto-Import an).")

    def toggle_auto(self):
        self._last_clip = None
        if self.auto.get():
            try:
                self._last_clip = self.clipboard_get()   # aktueller Inhalt zählt nicht als neu
            except tk.TclError:
                pass
            self.set_status("Auto-Import an: Lied im Browser kopieren, es erscheint automatisch hier.")
            self._poll()

    def _poll(self):
        if not self.auto.get():
            return
        try:
            clip = self.clipboard_get()
        except tk.TclError:
            clip = None
        if clip and clip != self._last_clip:
            self._last_clip = clip
            if "cproSong" in clip:
                self.source_name = ""
                self.t_in.delete("1.0", "end")
                self.t_in.insert("1.0", clip)
                self._input_edited()
                self.set_status(self.status.cget("text") + "  (automatisch importiert)")
        self.after(700, self._poll)

    # ------------------------------------------------------------ Aktionen
    def choose_file(self):
        path = filedialog.askopenfilename(
            title="SongSelect-Datei wählen",
            filetypes=[("HTML / Text", "*.html *.htm *.txt"), ("Alle Dateien", "*.*")])
        if not path:
            return
        for enc in ("utf-8-sig", "utf-8", "cp1252"):
            try:
                with open(path, encoding=enc) as f:
                    data = f.read()
                break
            except UnicodeDecodeError:
                continue
        else:
            messagebox.showerror(APP_NAME, "Datei konnte nicht gelesen werden.")
            return
        self.source_name = os.path.splitext(os.path.basename(path))[0]
        self.t_in.delete("1.0", "end")
        self.t_in.insert("1.0", data)
        self._input_edited(guess_title=True)

    def paste_clipboard(self):
        try:
            data = self.clipboard_get()
        except tk.TclError:
            self.set_status("Zwischenablage ist leer.", error=True)
            return
        self.source_name = ""
        self.t_in.delete("1.0", "end")
        self.t_in.insert("1.0", data)
        self._input_edited()

    def _input_edited(self, guess_title=False):
        self.source = self.t_in.get("1.0", "end-1c")
        if guess_title and not self.e_title.get().strip() and self.source_name:
            if not re.fullmatch(r"[\w\-]*attachment[\w\-]*|song|new\s*\d*", self.source_name, re.I):
                self.e_title.insert(0, self.source_name)
        self.convert()

    def convert(self):
        self.t_out.configure(state="normal")
        self.t_out.delete("1.0", "end")
        if not self.source.strip():
            self.btn_save.configure(state="disabled")
            return
        try:
            text, warn = convert_source(
                self.source, self.e_title.get().strip(), self.e_key.get().strip(),
                self.e_keep.get(), self.e_force.get())
        except ConvertError as e:
            self.btn_save.configure(state="disabled")
            self.set_status(str(e).split("\n")[0], error=True)
            self.t_out.insert("1.0", str(e))
            return
        self.t_out.insert("1.0", text)
        self._highlight()
        self.btn_save.configure(state="normal")
        n_lines = text.count("\n")
        n_chords = len(re.findall(r"\[[^\]]+\]", text))
        msg = f"Fertig: {n_lines} Zeilen, {n_chords} Akkorde."
        if warn:
            msg += "  ⚠ " + " ".join(warn)
        self.set_status(msg)

    def _highlight(self):
        tb = self.t_out._textbox
        for tag in ("dir", "chord"):
            tb.tag_remove(tag, "1.0", "end")
        for pat, tag in ((r"\{[^}]*\}", "dir"), (r"\[[^\]]*\]", "chord")):
            idx = "1.0"
            while True:
                cnt = tk.IntVar()
                pos = tb.search(pat, idx, stopindex="end", regexp=True, count=cnt)
                if not pos:
                    break
                end = f"{pos}+{cnt.get()}c"
                tb.tag_add(tag, pos, end)
                idx = end

    def copy_output(self):
        text = self.t_out.get("1.0", "end-1c")
        if text.strip():
            self.copy_to_clipboard(text)
            self.set_status("Ausgabe in die Zwischenablage kopiert.")

    def save_as(self):
        text = self.t_out.get("1.0", "end-1c")
        if not text.strip():
            return
        title = self.e_title.get().strip() or self.source_name or "song"
        safe = re.sub(r'[<>:"/\\|?*]+', "", title).strip() or "song"
        path = filedialog.asksaveasfilename(
            title="ChordPro speichern", initialfile=safe, defaultextension=".cho",
            filetypes=[("ChordPro", "*.cho *.chordpro *.crd *.chopro"), ("Textdatei", "*.txt")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text if text.endswith("\n") else text + "\n")
        except OSError as e:
            messagebox.showerror(APP_NAME, f"Speichern fehlgeschlagen:\n{e}")
            return
        self.set_status(f"Gespeichert: {path}")


if __name__ == "__main__":
    App().mainloop()
