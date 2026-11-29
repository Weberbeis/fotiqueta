"""Fotiqueta: Fenster „Problemfotos“.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import re
import subprocess
import Fotiqueta_kern as ft
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
try:
    from PIL import Image, ImageTk, ImageOps   # Fenster „Gesichter“ (Ausschnitte, Vorschau), Tag-Editor (Drehung)
except ImportError:                    # pragma: no cover
    Image = ImageTk = ImageOps = None
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_stil


def problemfotos_merken(liste):
    """Vor „Alte Berichte aufräumen“ (Schritt 69): Ordner, deren Problemfotos bisher nur in den Berichten stehen
    (noch keine _Fotiqueta_Problemfotos.json), bekommen die Datei - sonst gingen die Befunde verloren."""
    for ordner in sorted({z["Ordner"] for z in liste if db.AUSWERTUNG.fullmatch(z["Datei"])}):
        if not os.path.exists(ft.datei_pfad(ordner)):
            daten = ft.nach_lauf(ordner, [])
            if daten is not None and os.path.exists(ft.datei_pfad(ordner)):
                print(f"Problemfotos aus den Berichten gemerkt ({ft_zahlen.zahl(len(daten['fotos']))}): {ordner}")


def im_explorer_zeigen(pfade):
    """Ordner im Explorer öffnen und die Fotos MARKIEREN (Schritt 69). 'explorer /select,…' als Argumentliste
    öffnete beim Nutzer nur den Ordner - daher die Windows-Funktion SHOpenFolderAndSelectItems; nur Fotos aus dem
    Ordner des ersten werden gemeinsam markiert. Notlösung: ein einziger Befehl mit Pfad in Anführungszeichen."""
    pfade = [os.path.normpath(p) for p in pfade]
    if not pfade:
        return
    if os.name != "nt":
        gui_system.oeffne(os.path.dirname(pfade[0]))
        return
    import ctypes
    try:
        shell32, ole32 = ctypes.windll.shell32, ctypes.windll.ole32
        ole32.CoInitialize(None)
        parse = shell32.SHParseDisplayName
        parse.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_ulong,
                          ctypes.c_void_p]
        zeigen = shell32.SHOpenFolderAndSelectItems
        zeigen.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), ctypes.c_ulong]
        ordner = os.path.dirname(pfade[0])
        ordner_pidl = ctypes.c_void_p()
        if parse(ordner, None, ctypes.byref(ordner_pidl), 0, None):
            raise OSError("Ordner nicht gefunden")
        kinder = []
        for p in pfade:
            if os.path.dirname(p) == ordner:
                pidl = ctypes.c_void_p()
                if not parse(p, None, ctypes.byref(pidl), 0, None):
                    kinder.append(pidl)
        feld = (ctypes.c_void_p * max(len(kinder), 1))(*[k.value for k in kinder])
        ergebnis = zeigen(ordner_pidl, len(kinder), feld, 0)
        for pidl in kinder + [ordner_pidl]:
            ole32.CoTaskMemFree(pidl)
        if ergebnis:
            raise OSError(f"Fehler {ergebnis}")
    except Exception:
        # Schritt 200 (externe Prüfung, bewusst so gelassen): als EIN Text - als Argumentliste öffnete der Explorer beim
        # Nutzer nur den Ordner, ohne das Foto zu markieren (Schritt 69). „"“ kann in Windows-Dateinamen nicht vorkommen.
        subprocess.Popen(f'explorer /select,"{os.path.normpath(pfade[0])}"')


class ProblemFenster:
    """Fenster „Problemfotos“ (Schritt 69; Vorlage: Prototyp problemfotos_prototyp.py, vom Nutzer abgenommen).
    Zeigt die gemerkten Problemfotos des Bilderordners (ft_problemfotos) nach Grund gruppiert, mit Vorschau,
    und bietet Öffnen, Im Explorer zeigen, Neu taggen, Abhaken und Papierkorb."""
    VORSCHAU = (440, 280)

    def __init__(self, app, ordner):
        self.app, self.ordner = app, ordner
        self.daten, self.liste, self.nach_id, self.bilder = ft.leer(), [], {}, {}
        self.fenster = w = tk.Toplevel(app.root)
        w.title(f"Problemfotos – {ordner}")
        # mit Skalierung, im Arbeitsbereich mittig (nicht hinter der Taskleiste - Nutzer 27.11.2026)
        gui_dialoge.fenster_mittig(w, None, gui_stil.px(1180), gui_stil.px(720))
        w.minsize(900, 520)
        st = ttk.Style()
        schrift = tkfont.nametofont("TkDefaultFont")
        self.fett = fett = schrift.copy()
        fett.configure(weight="bold")
        st.configure("Problem.Treeview", rowheight=schrift.metrics("linespace") + 6)
        st.configure("Filter.Toolbutton", padding=(10, 4))
        st.map("Filter.Toolbutton", foreground=[("selected", gui_dialoge.REITER_FARBE), ("disabled", "#999999")],
               font=[("selected", fett)])
        # Schritt 154: Design des Programms - Kopf mit Logo + „Problemfotos“, Inhalt als weiße Karte auf hellem Grund
        gui_stil.karten_stil(w)
        self.kopf = gui_stil.fenster_kopf(w, "Problemfotos", gui_system.symbol_pfad())[0]
        haupt = ttk.Frame(w, padding=10)
        haupt.pack(fill="both", expand=True, padx=gui_stil.px(10), pady=gui_stil.px(10))
        haupt.columnconfigure(0, weight=1)
        haupt.rowconfigure(2, weight=1)

        kopf = ttk.Frame(haupt)
        kopf.grid(row=0, column=0, sticky="ew")
        kopf.columnconfigure(0, weight=1)
        self.info = ttk.Label(kopf, font=fett, foreground=gui_dialoge.REITER_FARBE)
        self.info.grid(row=0, column=0, sticky="w")
        self.quelle = ttk.Label(kopf, foreground="#555555")
        self.quelle.grid(row=1, column=0, sticky="w")
        self.wieder_einblenden = tk.BooleanVar(value=False)
        k = ttk.Checkbutton(kopf, text="Abgehakte Fotos wieder einblenden", variable=self.wieder_einblenden,
                            command=self.fuelle)
        k.grid(row=0, column=1, rowspan=2, sticky="e")
        gui_dialoge.Hinweis(k, "Abgehakte Fotos erscheinen grau mit „✓ geprüft“. Ein Häkchen nimmt man zurück, indem man das "
                   "Foto markiert und noch einmal „Als geprüft abhaken“ drückt.")

        leiste = ttk.Frame(haupt)
        leiste.grid(row=1, column=0, sticky="w", pady=(8, 6))
        self.filter = tk.StringVar(value="alle")
        self.filter_knoepfe = {}
        for schl in ["alle"] + [g[0] for g in ft.GRUPPEN]:
            fk = ttk.Radiobutton(leiste, variable=self.filter, value=schl, style="Filter.Toolbutton",
                                 command=self.fuelle)
            fk.pack(side="left", padx=(0, 4))
            self.filter_knoepfe[schl] = fk

        self.teiler = teiler = ttk.PanedWindow(haupt, orient="horizontal")
        teiler.grid(row=2, column=0, sticky="nsew")
        links = ttk.LabelFrame(teiler, text="Fotos zum Ansehen", style="Gruppe.TLabelframe")
        links.columnconfigure(0, weight=1)
        links.rowconfigure(0, weight=1)
        self.baum = baum = ttk.Treeview(links, columns=("schaerfe", "lauf"), show="tree headings",
                                        style="Problem.Treeview", selectmode="extended")
        baum.heading("#0", text="Foto (relativ zum Bilderordner)")
        baum.heading("schaerfe", text="Schärfe")
        baum.heading("lauf", text="Lauf vom")
        baum.column("#0", width=280, minwidth=200, stretch=True)
        baum.column("schaerfe", width=schrift.measure("Schärfe") + 30, anchor="e", stretch=False)
        baum.column("lauf", width=schrift.measure("30.12.2026 20:00") + 40, stretch=False)
        baum.tag_configure("gruppe", font=fett, foreground=gui_stil.AKZENT_DUNKEL)
        baum.tag_configure("abgehakt", foreground="#999999")
        rollen = ttk.Scrollbar(links, orient="vertical", command=baum.yview, style="Duenn.Vertical.TScrollbar")
        baum.configure(yscrollcommand=gui_stil.rollbalken_bei_bedarf(rollen))     # nur, wenn nötig
        baum.grid(row=0, column=0, sticky="nsew")
        rollen.grid(row=0, column=1, sticky="ns")
        teiler.add(links, weight=3)
        rechts = ttk.LabelFrame(teiler, text="Vorschau", style="Gruppe.TLabelframe")
        rechts.columnconfigure(0, weight=1)
        rechts.rowconfigure(1, weight=1)
        self.vorschau = tk.Label(rechts, bg=gui_stil.BG, width=self.VORSCHAU[0], height=self.VORSCHAU[1])
        self.vorschau.grid(row=0, column=0, sticky="n", pady=(2, 6))
        self.details = tk.Text(rechts, height=8, wrap="word", font=("Segoe UI", 9), relief="flat",
                               bg=gui_stil.KARTE, fg=gui_stil.TEXT, highlightthickness=0)
        self.details.tag_configure("titel", font=("Segoe UI", 9, "bold"))
        self.details.tag_configure("grund", foreground="#a15c00")
        self.details.grid(row=1, column=0, sticky="nsew")
        teiler.add(rechts, weight=2)

        knoepfe = ttk.Frame(haupt)
        knoepfe.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.knoepfe = {}
        for text, befehl, hinweis in (
                ("Öffnen", self.oeffnen, "Foto im Standard-Bildprogramm öffnen (auch per Doppelklick)."),
                ("Im Explorer zeigen", self.explorer, "Ordner öffnen und das Foto darin markieren."),
                ("Neu taggen", self.neu_taggen,
                 "Die markierten Fotos mit den aktuellen Einstellungen und dem gewählten KI-Modell neu taggen – auch "
                 "wenn sie schon getaggt sind. Mit Sicherung und eigenem CSV-Bericht wie ein normaler Lauf."),
                ("Als geprüft abhaken", self.abhaken,
                 "Abgehakte Fotos werden nicht mehr gemeldet (auch nicht am Ende künftiger Läufe), solange der Grund "
                 "gleich bleibt. Noch einmal drücken nimmt das Häkchen zurück. Taste: Leertaste."),
                ("In den Papierkorb", self.papierkorb,
                 "Die markierten Fotos in den Windows-Papierkorb verschieben (dort wiederherstellbar). Taste: Entf.")):
            b = ttk.Button(knoepfe, text=text, command=befehl)
            b.pack(side="left", padx=(0, 8))
            gui_dialoge.Hinweis(b, hinweis)
            self.knoepfe[text] = b
        ttk.Button(knoepfe, text="Schließen", command=self.schliessen).pack(side="right")
        ttk.Button(knoepfe, text="Neu einlesen", command=self.neu_laden).pack(side="right", padx=(0, 8))
        self.hinweis = ttk.Label(haupt, foreground="#555555",
                                 text="Doppelklick öffnet das Foto · Leertaste: geprüft · Entf: Papierkorb · "
                                      "Strg/Umschalt: mehrere markieren")
        self.hinweis.grid(row=4, column=0, sticky="w", pady=(6, 0))

        baum.bind("<<TreeviewSelect>>", self.zeige)
        baum.bind("<Double-1>", lambda e: self.oeffnen() if baum.identify_row(e.y) in self.nach_id else None)
        baum.bind("<Delete>", lambda e: self.papierkorb())
        baum.bind("<space>", lambda e: self.abhaken())
        w.bind("<Escape>", lambda e: self.schliessen())
        w.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.neu_laden()
        w.after(300, lambda: self.teiler.sashpos(0, 640) if w.winfo_exists() else None)

    # ---------- Daten ----------
    def neu_laden(self, ordner=None):
        if ordner:
            self.ordner = ordner
            self.fenster.title(f"Problemfotos – {ordner}")
        self.bilder.clear()
        try:
            self.daten = ft.lade(self.ordner)
            self.fehler = None
        except Exception as e:
            self.daten, self.fehler = ft.leer(), str(e)
        self.liste = ft.eintraege(self.daten, self.ordner)
        self.fuelle()

    def speichern(self):
        try:
            ft.speichere(self.ordner, self.daten)
            return True
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, f"{ft.PROBLEMFOTOS_DATEI} konnte nicht gespeichert werden:\n{e}",
                                 parent=self.fenster)
            return False

    def markierte(self):
        return [self.nach_id[i] for i in self.baum.selection() if i in self.nach_id]

    # ---------- Anzeige ----------
    def fuelle(self):
        z = ft_zahlen.zahl
        vorher = {e["schluessel"] for e in self.markierte()}
        self.baum.delete(*self.baum.get_children())
        self.nach_id.clear()
        sichtbar = [e for e in self.liste if self.wieder_einblenden.get() or not e["abgehakt"]]
        offen = sum(1 for e in self.liste if not e["abgehakt"])
        abgehakt = len(self.liste) - offen
        self.filter_knoepfe["alle"].configure(text=f"Alle ({z(len(sichtbar))})")
        for g, _, kurz in ft.GRUPPEN:
            n = sum(1 for e in sichtbar if e["gruppe"] == g)
            self.filter_knoepfe[g].configure(text=f"{kurz} ({z(n)})", state="normal" if n else "disabled")
            if not n and self.filter.get() == g:
                self.filter.set("alle")
        self.info.configure(text=f"{z(offen)} Foto(s) zum Ansehen" + (f", {z(abgehakt)} abgehakt" if abgehakt else ""))
        if self.fehler:
            self.quelle.configure(text=f"{ft.PROBLEMFOTOS_DATEI} ist nicht lesbar ({self.fehler}).",
                                  foreground=gui_system.WARN_ROT)
        elif self.liste:
            letzter = max(e["zeit"] for e in self.liste)
            self.quelle.configure(text=f"Gemerkte Befunde aller Läufe in diesem Ordner, je Foto der neueste – "
                                       f"letzter Befund {self._zeit(letzter)}", foreground="#555555")
        else:
            self.quelle.configure(text="Keine Problemfotos in diesem Ordner.", foreground="#555555")
        auswahl = []
        for g, titel, _ in ft.GRUPPEN:
            if self.filter.get() not in ("alle", g):
                continue
            teil = sorted((e for e in sichtbar if e["gruppe"] == g), key=lambda e: e["rel"].lower())
            if not teil:
                continue
            kopf = self.baum.insert("", "end", text=f"{titel} ({z(len(teil))})", open=True, tags=("gruppe",))
            for e in teil:
                i = self.baum.insert(kopf, "end", text=e["rel"] + ("   ✓ geprüft" if e["abgehakt"] else ""),
                                     values=("" if e.get("schaerfe") is None else z(e["schaerfe"]),
                                             self._zeit(e["zeit"]) + (" (Vergleich)" if e.get("vergleich") else "")),
                                     tags=("abgehakt",) if e["abgehakt"] else ())
                self.nach_id[i] = e
                if e["schluessel"] in vorher:
                    auswahl.append(i)
        if not auswahl and self.nach_id:
            auswahl = [next(iter(self.nach_id))]
        if auswahl:
            self.baum.selection_set(auswahl)
            self.baum.focus(auswahl[0])
            self.baum.see(auswahl[0])
        self.zeige()

    @staticmethod
    def _zeit(text):
        m = re.match(r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})", text or "")
        return f"{m.group(3)}.{m.group(2)}.{m.group(1)} {m.group(4)}:{m.group(5)}" if m else (text or "")

    def zeige(self, _=None):
        m = self.markierte()
        d = self.details
        d.configure(state="normal")
        d.delete("1.0", "end")
        for b in self.knoepfe.values():
            b.configure(state="normal" if m else "disabled")
        if not m:
            self.vorschau.configure(image="", text="")
            d.configure(state="disabled")
            return
        e = m[0]
        if e["pfad"] not in self.bilder:
            try:
                from PIL import Image, ImageOps, ImageTk
                with Image.open(e["pfad"]) as roh:
                    bild = ImageOps.exif_transpose(roh)
                    bild.thumbnail(self.VORSCHAU)
                    self.bilder[e["pfad"]] = ImageTk.PhotoImage(bild)
            except Exception:
                self.bilder[e["pfad"]] = None
        foto = self.bilder[e["pfad"]]
        self.vorschau.configure(image=foto or "", text="" if foto else "keine Vorschau möglich")
        d.insert("end", os.path.basename(e["pfad"]) + "\n", "titel")
        grund = e["grund"]
        if e.get("schaerfe") is not None and "Schärfe" not in grund:
            grund += f" (Schärfe {ft_zahlen.zahl(e['schaerfe'])})"
        d.insert("end", grund + ("   ✓ geprüft" if e["abgehakt"] else "") + "\n", "grund")
        for titel, schl in (("Beschreibung", "beschreibung"), ("Tags", "tags"), ("Modell", "modell")):
            if e.get(schl):
                d.insert("end", f"{titel}: ", "titel")
                d.insert("end", e[schl] + "\n")
        if len(m) > 1:
            d.insert("end", f"\n{ft_zahlen.zahl(len(m))} Fotos markiert – die Knöpfe gelten für alle.", "grund")
        d.configure(state="disabled")

    # ---------- Aktionen ----------
    def oeffnen(self):
        for e in self.markierte()[:5]:
            gui_system.oeffne(e["pfad"])

    def explorer(self):
        m = self.markierte()
        if m:
            im_explorer_zeigen([e["pfad"] for e in m])

    def neu_taggen(self):
        m = self.markierte()
        if m:
            self.app.starten(nur_dateien=[e["pfad"] for e in m])

    def abhaken(self):
        m = self.markierte()
        if not m:
            return
        alle = all(e["abgehakt"] for e in m)
        ft.abhaken(self.daten, [e["schluessel"] for e in m], an=not alle)
        if self.speichern():
            self.liste = ft.eintraege(self.daten, self.ordner)
            self.fuelle()

    def papierkorb(self):
        m = self.markierte()
        if not m:
            return
        if self.app.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, "Während eines Laufs werden keine Fotos gelöscht.", parent=self.fenster)
            return
        namen = "\n".join(e["rel"] for e in m[:8]) + ("\n…" if len(m) > 8 else "")
        if not messagebox.askyesno(gui_einstellungen.TITEL, f"{ft_zahlen.zahl(len(m))} Foto(s) in den Papierkorb verschieben?\n\n"
                                          f"{namen}\n\nAus dem Papierkorb lassen sie sich wiederherstellen.",
                                   parent=self.fenster):
            return
        weg, fehler = [], []
        for e in m:
            try:
                db.in_papierkorb(e["pfad"])
                weg.append(e["schluessel"])
            except Exception as ex:
                fehler.append(f"{e['rel']}: {ex}")
        ft.entferne(self.daten, weg)
        self.speichern()
        self.liste = ft.eintraege(self.daten, self.ordner)
        self.fuelle()
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, "Nicht in den Papierkorb verschoben:\n\n" + "\n".join(fehler[:10]),
                                 parent=self.fenster)

    def schliessen(self):
        self.fenster.destroy()
        if getattr(self.app, "problem_fenster", None) is self:
            self.app.problem_fenster = None
