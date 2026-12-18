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
import ft_sprache                      # Schritt 213: Anzeigetexte aus sprachen\<kürzel>\problemfotos.json
import ft_bildpruefung                 # Schritt 226: gespeicherte Gründe in der Programmsprache anzeigen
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


def _pf_text(*pfad, **werte):
    return ft_sprache.text("problemfotos", *pfad, **werte)


def problemfotos_merken(liste):
    """Vor „Alte Berichte aufräumen“ (Schritt 69): Ordner, deren Problemfotos bisher nur in den Berichten stehen
    (noch keine _Fotiqueta_Problemfotos.json), bekommen die Datei - sonst gingen die Befunde verloren."""
    for ordner in sorted({z["Ordner"] for z in liste if db.AUSWERTUNG.fullmatch(z["Datei"])}):
        if not os.path.exists(ft.datei_pfad(ordner)):
            daten = ft.nach_lauf(ordner, [])
            if daten is not None and os.path.exists(ft.datei_pfad(ordner)):
                print(_pf_text("gemerkt", anzahl=ft_zahlen.zahl(len(daten["fotos"])), ordner=ordner))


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
            raise OSError(ft_sprache.text("meldungen", "explorer_ordner"))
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
        # Schritt 257 (Sicherheit): voller Pfad - ein bloßes „explorer“ sucht Windows auch im aktuellen Ordner
        explorer = os.path.join(os.environ.get("SystemRoot") or r"C:\Windows", "explorer.exe")
        subprocess.Popen(f'"{explorer}" /select,"{os.path.normpath(pfade[0])}"')


class ProblemFenster:
    """Fenster „Problemfotos“ (Schritt 69; Vorlage: Prototyp problemfotos_prototyp.py, vom Nutzer abgenommen).
    Zeigt die gemerkten Problemfotos des Bilderordners (ft_problemfotos) nach Grund gruppiert, mit Vorschau,
    und bietet Öffnen, Im Explorer zeigen, Neu taggen, Abhaken und Papierkorb."""
    VORSCHAU = (440, 280)

    def __init__(self, app, ordner):
        self.app, self.ordner = app, ordner
        self.daten, self.liste, self.nach_id, self.bilder = ft.leer(), [], {}, {}
        self.fenster = w = tk.Toplevel(app.root)
        w.title(_pf_text("fenster_titel", ordner=ordner))
        # mit Skalierung, im Arbeitsbereich mittig (nicht hinter der Taskleiste - Nutzer 27.11.2026)
        w.minsize(900, 520)
        gui_dialoge.ueber_hauptfenster(w, app.root, gui_stil.px(1180), gui_stil.px(720))     # Schritt 309
        st = ttk.Style()
        schrift = tkfont.nametofont("TkDefaultFont")
        self.fett = fett = schrift.copy()
        fett.configure(weight="bold")
        st.configure("Problem.Treeview", rowheight=schrift.metrics("linespace") + 6)
        # Schritt 154: Design des Programms - Kopf mit Logo + „Problemfotos“, Inhalt als weiße Karte auf hellem Grund
        gui_stil.karten_stil(w)
        self.kopf = gui_stil.fenster_kopf(w, _pf_text("kopf"), gui_system.symbol_pfad())[0]
        haupt = ttk.Frame(w, padding=10)
        haupt.pack(fill="both", expand=True, padx=gui_stil.px(10), pady=gui_stil.px(10))
        haupt.columnconfigure(0, weight=1)
        haupt.rowconfigure(2, weight=1)

        kopf = ttk.Frame(haupt)
        kopf.grid(row=0, column=0, sticky="ew")
        kopf.columnconfigure(0, weight=1)
        self.info = ttk.Label(kopf, font=fett, foreground=gui_dialoge.REITER_FARBE)
        self.info.grid(row=0, column=0, sticky="w")
        self.quelle = ttk.Label(kopf, foreground=gui_stil.GRAU)
        self.quelle.grid(row=1, column=0, sticky="w")
        self.wieder_einblenden = tk.BooleanVar(value=False)
        k = ttk.Checkbutton(kopf, text=_pf_text("wieder_einblenden"), variable=self.wieder_einblenden,
                            command=self.fuelle)
        k.grid(row=0, column=1, rowspan=2, sticky="e")
        gui_dialoge.Hinweis(k, _pf_text("wieder_einblenden_hinweis"))

        leiste = gui_stil.segment_leiste(haupt)                # Schritt 331: wie der Modus-Umschalter
        leiste.grid(row=1, column=0, sticky="w", pady=(8, 6))
        self.filter = tk.StringVar(value="alle")
        self.filter_knoepfe = {}
        for schl in ["alle"] + [g[0] for g in ft.GRUPPEN]:
            fk = ttk.Radiobutton(leiste, variable=self.filter, value=schl, style="Filter.Toolbutton",
                                 command=self.fuelle)
            fk.pack(side="left", padx=2, pady=2)
            self.filter_knoepfe[schl] = fk

        self.teiler = teiler = ttk.PanedWindow(haupt, orient="horizontal")
        teiler.grid(row=2, column=0, sticky="nsew")
        links = ttk.LabelFrame(teiler, text=_pf_text("liste"), style="Gruppe.TLabelframe")
        links.columnconfigure(0, weight=1)
        links.rowconfigure(0, weight=1)
        # Schritt 279 (Nutzer 07.12.2026): Grund → Ordner (echter Baum, zusammengefasste Ketten) → Dateiname; Spalte
        # „Schärfe“ entfällt (steht unter der Vorschau), „Lauf vom“ fest so breit wie ihr Inhalt, waagrechter Bildlauf
        self.baum = baum = ttk.Treeview(links, columns=("lauf",), show="tree headings",
                                        style="Problem.Treeview", selectmode="extended")
        baum.heading("#0", text=_pf_text("spalte_foto"), anchor="w")
        baum.heading("lauf", text=_pf_text("spalte_lauf"), anchor="w")
        baum.column("#0", width=280, minwidth=120, stretch=False)
        baum.column("lauf", stretch=False)
        baum.tag_configure("gruppe", font=fett, foreground=gui_stil.AKZENT_DUNKEL)
        baum.tag_configure("ordner", foreground=gui_stil.TEXT)
        baum.tag_configure("abgehakt", foreground=gui_stil.HELLGRAU)
        self.ordner_bild = gui_stil.ordner_symbol()
        self._schrift = schrift
        self._baum_breite = 0
        rollen = ttk.Scrollbar(links, orient="vertical", command=baum.yview, style="Duenn.Vertical.TScrollbar")
        baum.configure(yscrollcommand=gui_stil.rollbalken_bei_bedarf(rollen))     # nur, wenn nötig
        quer = ttk.Scrollbar(links, orient="horizontal", command=baum.xview, style="Duenn.Horizontal.TScrollbar")
        baum.configure(xscrollcommand=gui_stil.rollbalken_bei_bedarf(quer))
        baum.grid(row=0, column=0, sticky="nsew")
        rollen.grid(row=0, column=1, sticky="ns")
        quer.grid(row=1, column=0, sticky="ew")
        baum.bind("<Configure>", lambda e: self._spalten_anpassen(), add="+")
        teiler.add(links, weight=3)
        rechts = ttk.LabelFrame(teiler, text=_pf_text("vorschau"), style="Gruppe.TLabelframe")
        rechts.columnconfigure(0, weight=1)
        rechts.rowconfigure(3, weight=1)
        # Nutzer 07.12.2026: Foto linksbündig (mit etwas Rand), damit Schilder und Text darunter nicht „im leeren Raum“
        # stehen; feste Höhe bleibt (Text springt nicht zwischen Hoch- und Querformat), ohne grauen Kasten
        self.vorschau = tk.Label(rechts, bg=gui_stil.KARTE, width=gui_stil.px(self.VORSCHAU[0]),
                                 height=gui_stil.px(self.VORSCHAU[1]), anchor="nw",
                                 cursor="hand2")
        # Nutzer 07.12.2026: Doppelklick auf das Vorschaubild öffnet das Foto (wie in „Nacharbeiten“)
        self.vorschau.bind("<Double-1>", lambda e: self.oeffnen())
        self.vorschau.grid(row=0, column=0, sticky="nw", padx=(gui_stil.px(4), 0), pady=(gui_stil.px(4), 8))
        # Schritt 279, Nachtrag 4 (Nutzer 07.12.2026: „Der Hauptgrund ist rot – weitere Schwächen sind gelb“,
        # „Ampelfarben“): Schilder wie im Kopf - rot der Grund, warum das Foto in der Liste steht; die Schärfe gelb,
        # wenn sie zusätzlich unter der Grenze liegt, grün, wenn sie passt
        schilder = tk.Frame(rechts, bg=gui_stil.KARTE)
        schilder.grid(row=2, column=0, sticky="w", padx=(gui_stil.px(4), 0), pady=(0, 6))
        self.grund_schild = self._schild(schilder)
        self.schaerfe = self._schild(schilder)
        self.vergleich_schild = self._schild(schilder)            # blau = reine Information (kein Urteil über das Foto)
        self.details = tk.Text(rechts, width=1, height=8, wrap="word", font=("Segoe UI", 9), relief="flat",
                               bg=gui_stil.KARTE, fg=gui_stil.TEXT, highlightthickness=0)
        self.details.tag_configure("titel", font=("Segoe UI", 9, "bold"))
        self.details.tag_configure("abschnitt", font=("Segoe UI", 9, "bold"), foreground=gui_stil.AKZENT_DUNKEL)
        self.details.tag_configure("grund", font=("Segoe UI", 9, "bold"), foreground=gui_stil.AKZENT_DUNKEL)
        self.details.grid(row=3, column=0, sticky="nsew", padx=(gui_stil.px(4), 0))
        teiler.add(rechts, weight=2)

        knoepfe = ttk.Frame(haupt)
        knoepfe.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.knoepfe = {}
        # Schritt 213: self.knoepfe nach Schlüssel (vorher nach dem angezeigten Text)
        for schl, befehl in (("oeffnen", self.oeffnen), ("explorer", self.explorer), ("neu_taggen", self.neu_taggen),
                             ("abhaken", self.abhaken), ("papierkorb", self.papierkorb)):
            b = ttk.Button(knoepfe, text=_pf_text("knoepfe", schl, "text"), command=befehl)
            b.pack(side="left", padx=(0, 8))
            gui_dialoge.Hinweis(b, _pf_text("knoepfe", schl, "hinweis"))
            self.knoepfe[schl] = b
        ttk.Button(knoepfe, text=_pf_text("knoepfe", "schliessen", "text"), command=self.schliessen).pack(side="right")
        ttk.Button(knoepfe, text=_pf_text("knoepfe", "neu_einlesen", "text"),
                   command=self.neu_laden).pack(side="right", padx=(0, 8))
        # Schritt 233 (Optimierung 4, Nutzer 30.11.2026): fehlende Tags gleich von Hand ergänzen statt neu taggen
        b = ttk.Button(knoepfe, text=_pf_text("knoepfe", "tageditor", "text"), command=self.tageditor)
        b.pack(side="right", padx=(0, 8))
        gui_dialoge.Hinweis(b, _pf_text("knoepfe", "tageditor", "hinweis"))
        self.knoepfe["tageditor"] = b
        self.hinweis = ttk.Label(haupt, foreground=gui_stil.GRAU, text=_pf_text("tasten"))
        self.hinweis.grid(row=4, column=0, sticky="w", pady=(6, 0))

        baum.bind("<<TreeviewSelect>>", self.zeige)
        baum.bind("<Double-1>", lambda e: self.oeffnen() if baum.identify_row(e.y) in self.nach_id else None)
        baum.bind("<Delete>", lambda e: self.papierkorb())
        baum.bind("<space>", lambda e: self.abhaken())
        w.bind("<Escape>", lambda e: self.schliessen())
        w.protocol("WM_DELETE_WINDOW", self.schliessen)
        # Schritt 279 (Nutzer 07.12.2026, Fenster kleiner gezogen): Liste und Vorschau schrumpfen gemeinsam, die Vorschau
        # passt sich der Breite an, Mindestgröße gemessen (alle Knöpfe und Filter sichtbar)
        self._rechts = rechts
        self._vorschau_mass = None
        rechts.bind("<Configure>", self._vorschau_anpassen, add="+")
        self.teiler_zustand = gui_stil.teiler_mitlaufend(teiler, 0.55, 300, 300)
        w.update_idletasks()
        rand = 2 * 10 + 2 * gui_stil.px(10) + gui_stil.px(24)
        w.minsize(max(knoepfe.winfo_reqwidth(), leiste.winfo_reqwidth(), gui_stil.px(300 + 300 + 20)) + rand, 520)
        self.neu_laden()

    # ---------- Daten ----------
    def neu_laden(self, ordner=None):
        if ordner:
            self.ordner = ordner
            self.fenster.title(_pf_text("fenster_titel", ordner=ordner))
        self.vorschau.configure(image="")             # Schritt 279: erst lösen, dann die Bilder freigeben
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
            messagebox.showerror(gui_einstellungen.TITEL, _pf_text("speichern_fehler", datei=ft.PROBLEMFOTOS_DATEI,
                                                                   fehler=e), parent=self.fenster)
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
        self.filter_knoepfe["alle"].configure(text=_pf_text("filter_alle", anzahl=z(len(sichtbar))))
        for g, _, kurz in ft.GRUPPEN:
            n = sum(1 for e in sichtbar if e["gruppe"] == g)
            self.filter_knoepfe[g].configure(text=_pf_text("filter", name=kurz, anzahl=z(n)),
                                             state="normal" if n else "disabled")
            if not n and self.filter.get() == g:
                self.filter.set("alle")
        self.info.configure(text=_pf_text("info", anzahl=offen)                       # Einzahl/Mehrzahl
                                 + (_pf_text("info_abgehakt", anzahl=abgehakt) if abgehakt else ""))
        if self.fehler:
            self.quelle.configure(text=_pf_text("nicht_lesbar", datei=ft.PROBLEMFOTOS_DATEI, fehler=self.fehler),
                                  foreground=gui_system.WARN_ROT)
        elif self.liste:
            letzter = max(e["zeit"] for e in self.liste)
            self.quelle.configure(text=_pf_text("quelle", zeit=self._zeit(letzter)), foreground=gui_stil.GRAU)
        else:
            self.quelle.configure(text=_pf_text("keine"), foreground=gui_stil.GRAU)
        auswahl = []
        for g, titel, _ in ft.GRUPPEN:
            if self.filter.get() not in ("alle", g):
                continue
            teil = [e for e in sichtbar if e["gruppe"] == g]
            if not teil:
                continue
            kopf = self.baum.insert("", "end", text=_pf_text("gruppe_kopf", titel=titel, anzahl=z(len(teil))),
                                    open=True, tags=("gruppe",))
            je_ordner = {}
            for e in teil:
                je_ordner.setdefault(ft_zahlen.ordner_teile(os.path.dirname(e["rel"])), []).append(e)

            def fotos(eltern, liste):
                for e in sorted(liste, key=lambda x: os.path.basename(x["rel"]).lower()):
                    i = self.baum.insert(eltern, "end", text=os.path.basename(e["rel"])
                                         + (_pf_text("geprueft") if e["abgehakt"] else ""),
                                         values=(self._lauf_text(e),), tags=("abgehakt",) if e["abgehakt"] else ())
                    self.nach_id[i] = e
                    if e["schluessel"] in vorher:
                        auswahl.append(i)

            def ordner(eltern, knoten):
                for anzeige, teile, kinder in knoten:
                    o = self.baum.insert(eltern, "end", text=anzeige, open=True, tags=("ordner",),
                                         image=self.ordner_bild or "")
                    fotos(o, je_ordner.get(teile, []))
                    ordner(o, kinder)
            fotos(kopf, je_ordner.get((), []))                 # Fotos direkt im Bilderordner
            ordner(kopf, ft_zahlen.ordner_baum(set(je_ordner) - {()}))
        self._spalten_messen()
        if not auswahl and self.nach_id:
            auswahl = [next(iter(self.nach_id))]
        if auswahl:
            self.baum.selection_set(auswahl)
            self.baum.focus(auswahl[0])
            self.baum.see(auswahl[0])
        self.zeige()

    def _lauf_text(self, e):
        return self._zeit(e["zeit"])                  # „Vergleich“ steht im blauen Schild unter der Vorschau

    def _spalten_messen(self):
        """Schritt 279: „Lauf vom“ so breit wie Überschrift bzw. längster Eintrag (in der echten Schrift - auch
        spanisch und bei 125/150 %), Spalte „Foto“ so breit wie die längste Zeile (Einrückung + Symbol + Text)."""
        s, f = self._schrift, self.fett
        lauf = [self._lauf_text(e) for e in self.nach_id.values()] + [_pf_text("spalte_lauf")]
        self.baum.column("lauf", width=max(s.measure(t) for t in lauf) + gui_stil.px(24))
        einzug, breite = gui_stil.px(20), s.measure(_pf_text("spalte_foto")) + gui_stil.px(24)

        def gehe(eltern, tiefe):
            nonlocal breite
            for i in self.baum.get_children(eltern):
                tags = self.baum.item(i, "tags")
                bild = gui_stil.px(22) if self.baum.item(i, "image") else 0
                breite = max(breite, (tiefe + 1) * einzug + bild
                             + (f if "gruppe" in tags else s).measure(self.baum.item(i, "text")) + gui_stil.px(4))
                gehe(i, tiefe + 1)
        gehe("", 0)
        self._baum_breite = breite
        self._spalten_anpassen()

    def _spalten_anpassen(self):
        """Spalte „Foto“ nie schmaler als der freie Platz (kein weißer Rand), bei langen Zeilen breiter (Bildlauf)."""
        try:
            frei = self.baum.winfo_width() - int(self.baum.column("lauf", "width")) - 2
            self.baum.column("#0", width=max(self._baum_breite, frei))
        except tk.TclError:
            pass

    @staticmethod
    def _zeit(text):
        m = re.match(r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})", text or "")
        return ft_sprache.datum_zeit(*m.groups()) if m else (text or "")          # Schritt 213: je Sprache

    def zeige(self, _=None):
        m = self.markierte()
        d = self.details
        d.configure(state="normal")
        for c in d.winfo_children():           # Schritt 299: eingebettete Tag-Chips freigeben
            c.destroy()
        d.delete("1.0", "end")
        for b in self.knoepfe.values():
            b.configure(state="normal" if m else "disabled")
        if not m:
            self.vorschau.configure(image="", text="")
            for s in (self.grund_schild, self.schaerfe, self.vergleich_schild):
                s.pack_forget()
            d.configure(state="disabled")
            return
        e = m[0]
        mass = self._mass()
        if mass != self._vorschau_mass:
            # Code-Prüfung 279: nur Vorschauen der aktuellen Größe behalten (sonst je 20-px-Stufe ein weiteres Bild
            # je Foto bis „Neu einlesen“) - erst die Anzeige lösen, dann freigeben
            self.vorschau.configure(image="")
            self.bilder = {k: v for k, v in self.bilder.items() if k[1] == mass}
        self._vorschau_mass = mass
        if (e["pfad"], mass) not in self.bilder:
            try:
                from PIL import Image, ImageOps, ImageTk
                with Image.open(e["pfad"]) as roh:
                    bild = ImageOps.exif_transpose(roh)
                    bild.thumbnail(mass)
                    self.bilder[(e["pfad"], mass)] = ImageTk.PhotoImage(bild)
            except Exception:
                self.bilder[(e["pfad"], mass)] = None
        for s in (self.grund_schild, self.schaerfe, self.vergleich_schild):
            s.text.configure(wraplength=max(mass[0], gui_stil.px(200)))
        foto = self.bilder.get((e["pfad"], mass))
        # in EINEM Aufruf: das bisherige Bild kann nach „Neu einlesen“ schon freigegeben sein (Tk-Fehler „image does not
        # exist“, wenn zuerst nur die Größe gesetzt wird)
        self.vorschau.configure(image=foto or "", text="" if foto else _pf_text("keine_vorschau"),
                                width=mass[0], height=mass[1])
        d.insert("end", os.path.basename(e["pfad"]) + "\n", "titel")
        # Der Grund ist ein gespeicherter Wert aus dem CSV-Bericht (Regel 8: fest) - er wird so gezeigt, wie er steht.
        # „Schärfe“ prüft nur, ob ältere gespeicherte Gründe die Zahl schon enthalten (Daten, kein Anzeigetext).
        grund = ft_bildpruefung.grund_anzeige(e["grund"])          # Schritt 226: Anzeige in der Programmsprache
        self._schilder_zeigen(e, grund)
        for schl in ("beschreibung", "tags", "modell"):
            if e.get(schl):
                d.insert("end", _pf_text("details", schl) + ": ", "titel")
                if schl == "tags":                  # Schritt 299 (Nutzer 11.12.2026): Tags als Chips
                    d.insert("end", "\n")
                    gui_stil.chips_im_text(d, [t.strip() for t in e[schl].split(",") if t.strip()], art="voll")
                    d.insert("end", "\n")
                    continue
                d.insert("end", e[schl] + "\n")
        if len(m) > 1:
            d.insert("end", _pf_text("mehrere", anzahl=ft_zahlen.zahl(len(m))), "abschnitt")
        d.configure(state="disabled")

    def _mass(self):
        """Schritt 279: Größe der Vorschau - höchstens VORSCHAU, schmaler, wenn rechts weniger Platz ist (Seitenverhältnis
        bleibt, in 20-px-Stufen, damit beim Ziehen nicht jedes Pixel neu gerechnet wird)."""
        voll = (gui_stil.px(self.VORSCHAU[0]), gui_stil.px(self.VORSCHAU[1]))     # Code-Prüfung 279: mit Skalierung
        frei = self._rechts.winfo_width() - gui_stil.px(24) if getattr(self, "_rechts", None) else 0
        breite = voll[0] if frei < 50 else max(gui_stil.px(160), min(voll[0], frei // 20 * 20))
        return breite, round(voll[1] * breite / voll[0])

    def _vorschau_anpassen(self, _=None):
        """Nach einer Größenänderung erst neu aufbauen, wenn das Fenster zur Ruhe kommt (Code-Prüfung 279: beim Ziehen
        sonst viele Neuaufbauten hintereinander)."""
        if self._vorschau_mass is None:
            return
        if getattr(self, "_anpassen_id", None):
            self.fenster.after_cancel(self._anpassen_id)
        self._anpassen_id = self.fenster.after(150, self._vorschau_jetzt)

    def _vorschau_jetzt(self):
        self._anpassen_id = None
        try:
            if self.fenster.winfo_exists() and self._mass() != self._vorschau_mass:
                self.zeige()
        except tk.TclError:
            pass

    @staticmethod
    def _schild(eltern):
        """Schild wie im Kopf („● ExifTool 13.64“): Punkt + Text auf heller Fläche; eigener Punkt, damit Gelb lesbar
        bleibt (gelber Punkt, dunkle Schrift)."""
        f = tk.Frame(eltern, padx=8, pady=3)
        f.punkt = tk.Label(f, text="●", font=(gui_stil.SCHRIFT, 9, "bold"))
        f.punkt.pack(side="left", anchor="n")
        f.text = tk.Label(f, font=(gui_stil.SCHRIFT, 9, "bold"), justify="left", anchor="w",
                          wraplength=gui_stil.px(ProblemFenster.VORSCHAU[0]))
        f.text.pack(side="left", padx=(4, 0))
        return f

    @staticmethod
    def _schild_setzen(schild, text, art):
        S = gui_stil
        punkt, schrift, flaeche = {"rot": (S.ROT, S.ROT, S.ROT_HELL), "gelb": (S.GELB, S.TEXT, S.GELB_HELL),
                                   "gruen": (S.GRUEN, S.GRUEN, S.GRUEN_HELL),
                                   "blau": (S.AKZENT, S.AKZENT_DUNKEL, S.AKZENT_HELL)}[art]
        for w in (schild, schild.punkt, schild.text):
            w.configure(bg=flaeche)
        schild.punkt.configure(fg=punkt)
        schild.text.configure(text=text, fg=schrift)
        schild.pack(anchor="w", pady=(0, 4))

    def _schilder_zeigen(self, e, grund):
        """Schritt 279 (Ampel): rot = Hauptgrund (passt zur Gruppe links); Schärfe gelb, wenn sie ZUSÄTZLICH unter der
        Grenze liegt, grün, wenn sie passt; ist die Schärfe selbst der Grund (Gruppe „unscharf“), steht sie im roten
        Schild. Ohne Messwert kein Schärfe-Schild."""
        wert = e.get("schaerfe")
        grenze, voellig = ft.UNSCHAERFE_GRENZE, ft.VOELLIG_UNSCHARF_GRENZE
        messung = None if wert is None else "{}: {}".format(_pf_text("schaerfe", "titel"), _pf_text(
            "schaerfe", "wert", wert=ft_zahlen.zahl(wert), grenze=ft_zahlen.zahl(grenze)))
        haupt = grund + (_pf_text("geprueft") if e["abgehakt"] else "")
        self.schaerfe.pack_forget()
        self.vergleich_schild.pack_forget()
        if e.get("gruppe") == "unscharf" and messung:
            self._schild_setzen(self.grund_schild, f"{haupt} – {messung}", "rot")
        else:
            self._schild_setzen(self.grund_schild, haupt, "rot")
        if messung and e.get("gruppe") != "unscharf":
            art = "voellig" if wert < voellig else "unscharf" if wert < grenze else "ok"
            self._schild_setzen(self.schaerfe, f"{messung} – {_pf_text('schaerfe', art)}",
                                "gruen" if art == "ok" else "gelb")
        # Nutzer 07.12.2026 („Vergleich?“): Befund aus einem Vergleichslauf als blaues Info-Schild - die Spalte
        # „Lauf vom“ zeigt nur noch das Datum (vorher „… (Vergleich)“, rechts abgeschnitten)
        if e.get("vergleich"):
            self._schild_setzen(self.vergleich_schild, _pf_text("vergleich_schild"), "blau")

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

    def tageditor(self):
        """Schritt 233: Tag-Editor für den Ordner des (ersten) markierten Fotos öffnen - die markierten Fotos dieses
        Ordners sind dort gleich ausgewählt."""
        m = self.markierte()
        if not m:
            return None
        ordner = os.path.dirname(m[0]["pfad"])
        return self.app.tageditor_oeffnen(ordner, auswahl=[e["pfad"] for e in m
                                                            if os.path.normcase(os.path.dirname(e["pfad"]))
                                                            == os.path.normcase(ordner)])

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
            messagebox.showwarning(gui_einstellungen.TITEL, _pf_text("lauf_laeuft"), parent=self.fenster)
            return
        namen = "\n".join(e["rel"] for e in m[:8]) + ("\n…" if len(m) > 8 else "")
        if not messagebox.askyesno(gui_einstellungen.TITEL, _pf_text("papierkorb_frage", anzahl=len(m), namen=namen),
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
        if weg and hasattr(self.app, "pruefung_veraltet"):       # Schritt 441: „Ordner prüfen“ gilt nicht mehr
            self.app.pruefung_veraltet()
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _pf_text("papierkorb_fehler", liste="\n".join(fehler[:10])),
                                 parent=self.fenster)

    def schliessen(self):
        self.fenster.destroy()
        if getattr(self.app, "problem_fenster", None) is self:
            self.app.problem_fenster = None
        gui_dialoge.hauptfenster_zeigen(self.app)               # Schritt 309: zurück zum Hauptfenster
