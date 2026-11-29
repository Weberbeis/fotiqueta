"""Fotiqueta: Fenster „Tag-Editor“.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import collections
import os
import re
import queue
import threading
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_ordnerangaben                # Ordner-Angaben: feste Tags + Ort je Ordner (Schritt 114)
import ft_tageditor                    # Tag-Editor: Tags, Beschreibung, Ort vieler Fotos bearbeiten (Schritt 129)
import ft_bibliotheken                 # Schutzliste im Tag-Editor (Schritt 140)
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
import gui_texte
import gui_stil


TAGEDITOR_ANDERER = "✎ eintragen …"          # letzter Eintrag der Ortslisten (Nutzerwunsch: sonst tippt man nie)


TAGEDITOR_VERSCHIEDEN = "(verschieden)"


TAGEDITOR_ORT_NAMEN = {"ort": "Ort", "bundesland": "Bundesland", "land": "Land"}


def tageditor_vorschlaege_binden(box, quelle):
    """Beim Tippen die Liste der Combobox auf passende Vorschläge eingrenzen (Wortanfang zuerst, dann enthalten).
    quelle: Liste oder Funktion, die die Liste liefert (Vokabular kann sich nach dem Einlesen ändern)."""
    def filtern(e):
        if e.keysym in ("Return", "Escape", "Up", "Down", "Tab"):
            return
        alle = quelle() if callable(quelle) else list(quelle)
        t = box.get().strip().lower()
        vorne = [x for x in alle if x.lower().startswith(t)]
        drin = [x for x in alle if t and t in x.lower() and not x.lower().startswith(t)]
        box["values"] = (vorne + drin)[:200]
    box.bind("<KeyRelease>", filtern, add="+")


def tageditor_eingabe(eltern, frage, vorgabe="", vorschlaege=()):
    """Kleine Eingabe mit Vorschlägen, mittig über dem Fenster (erst gesetzt, dann gezeigt). None = abgebrochen."""
    d = tk.Toplevel(eltern)
    d.withdraw()
    d.title(gui_einstellungen.TITEL)
    d.transient(eltern)
    ttk.Label(d, text=frage).pack(padx=12, pady=(12, 4), anchor="w")
    v = tk.StringVar(value=vorgabe)
    e = ttk.Combobox(d, textvariable=v, width=46, values=list(vorschlaege)[:200])
    e.pack(padx=12, fill="x")
    tageditor_vorschlaege_binden(e, vorschlaege)
    erg = {"w": None}

    def ok(_=None):
        erg["w"] = v.get().strip()
        d.destroy()
    k = ttk.Frame(d)
    k.pack(pady=10)
    ttk.Button(k, text="OK", command=ok).pack(side="left", padx=4)
    ttk.Button(k, text="Abbrechen", command=d.destroy).pack(side="left")
    e.bind("<Return>", ok)
    d.bind("<Escape>", lambda _: d.destroy())
    gui_dialoge.fenster_mittig(d, eltern)
    d.deiconify()
    e.focus_set()
    e.select_range(0, "end")
    try:
        d.grab_set()
    except tk.TclError:
        pass
    eltern.wait_window(d)
    return erg["w"]


class TagEditorFenster:
    """Fenster „Tag-Editor“ (Schritt 129; Vorlage: Prototyp tag_editor_prototyp.py, vom Nutzer erprobt).
    Links Ordnerbaum + Ordner-Angaben, Mitte die Fotos als Kacheln (EIN Canvas, Mehrfachauswahl, Rahmen aufziehen),
    rechts Vorschau, Tags der Auswahl mit Anzahl, Beschreibung (ein Foto), Ort der Auswahl und „In ausgewählte Fotos
    schreiben“. Änderungen werden nur vorgemerkt und erst beim Schreiben (mit Sicherung) in die Fotos übernommen."""
    VORSCHAU = (440, 300)
    # Nutzer (Erprobung 24.11.2026): jede Stufe größer – das bisherige „Mittel“ ist jetzt „Klein“
    GROESSEN = (("Klein", 120), ("Mittel", 180), ("Groß", 240))
    # Schritt 152: Farben der neuen Oberfläche (Logo-Blau, Grau aus gui_stil)
    BLAU, GRUEN, ROT, GRAU = gui_stil.AKZENT, "#2e7d32", "#B00020", gui_stil.GRAU

    def __init__(self, app, ordner):
        self.app = app
        self.start = os.path.normpath(ordner)
        self.ordner = None
        self.fotos, self.aenderung, self.reihenfolge = {}, {}, []
        self.auswahl, self.anker, self.tag_filter = set(), None, None
        self.kachel_pos, self.kachel_items, self.gefaerbt, self.bilder = {}, {}, {}, {}
        self.thumb_q, self.lese_q = queue.Queue(), queue.Queue()
        self.thumb_gen = self.lese_nr = 0
        self.liest = self.geschlossen = False
        self.gross = self.zug = None
        self.spalten, self.hierarchie, self.vokabular = 1, {}, []
        self._knoten, self._vorschau_bild, self._fertig, self._ergebnis = None, None, [], None
        self.fenster = top = tk.Toplevel(app.root)
        top.withdraw()                                           # erst mittig setzen, dann zeigen
        top.title("Tag-Editor")
        top.protocol("WM_DELETE_WINDOW", self.schliessen)
        k = ft_tageditor.editor_einstellung("kachel", 180)
        self.kgr = tk.IntVar(value=k if k in [w for _, w in self.GROESSEN] else 180)
        self.mit_unter = tk.BooleanVar(value=bool(ft_tageditor.editor_einstellung("mit_unterordnern", False)))
        self.baue()
        f = max(1.0, top.winfo_fpixels("1i") / 96)
        b = min(int(1500 * f), top.winfo_screenwidth() - 60)
        h = min(int(900 * f), top.winfo_screenheight() - 100)
        gui_dialoge.fenster_mittig(top, None, b, h)
        top.deiconify()
        self.baum_fuellen()
        top.after(80, self.abholen)

    # ---------- Aufbau
    def baue(self):
        top = self.fenster
        S = gui_stil
        S.karten_stil(top)                                       # Schritt 152: Design des Programms (Nutzer)
        self.namen_schrift = tkfont.Font(top, family="Segoe UI", size=9)      # Dateinamen unter den Kacheln
        # Kopf wie im Hauptfenster: Logo + „Tag-Editor“ (Nutzer 27.11.2026), voller Pfad (Nutzer: „Wo bin ich?“)
        self.kopf, pz, knoepfe = S.fenster_kopf(top, "Tag-Editor", gui_system.symbol_pfad())
        tk.Label(pz, text="Ordner:", font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(side="left")
        self.pfad_label = tk.Label(pz, text=self.start, font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE, anchor="w")
        self.pfad_label.pack(side="left", padx=6, fill="x", expand=True)
        S.Knopf(knoepfe, "Schließen", self.schliessen).pack(side="right", padx=(6, 0))
        S.Knopf(knoepfe, "Anderen Ordner öffnen …", self.wurzel_waehlen,
                hinweis="Einen anderen obersten Ordner für den Ordnerbaum links wählen.").pack(side="right")
        S.Knopf(knoepfe, "Im Explorer zeigen", lambda: gui_system.oeffne(self.ordner or self.start)).pack(
            side="right", padx=6)
        pw = ttk.PanedWindow(top, orient="horizontal")
        pw.pack(fill="both", expand=True, padx=S.px(10), pady=S.px(10))
        links, mitte, rechts = S.karte_bereich(pw), S.karte_bereich(pw), S.karte_bereich(pw)
        # Nutzer 27.11.2026 (maximiert: rechts viel Leerraum, Fotos kaum breiter): zusätzlicher Platz geht ganz an die
        # Fotos in der Mitte (mehr Spalten) - die Seitenspalten bleiben so breit wie nötig (Trenner verschiebbar)
        # Anordnung (Nutzer 27.11.2026: „Mir fehlt der Explorer rechts“, „Es reicht doch, den vorhandenen Bereich
        # aufzuteilen“ -> „Nebeneinander rechts“): Fotos | Ordnerbaum (samt „Feste Tags & Ort je Ordner“) | Bearbeiten.
        # Die Namen links/mitte/rechts bleiben (Aufbau unten unverändert).
        # Schritt 177 (Nutzer 28.11.2026: „‚Ordnerbaum‘ sollte natürlich ganz LINKS sein“): Ordnerbaum | Fotos |
        # Bearbeiten - wie im Windows-Explorer.
        pw.add(links, weight=0)
        pw.add(mitte, weight=1)
        pw.add(rechts, weight=0)
        self.bereiche = (links, mitte, rechts)                   # für Tests: Reihenfolge von links nach rechts

        # --- links: Ordnerbaum + Ordner-Angaben
        g = ttk.LabelFrame(links, text="Ordner", style="Gruppe.TLabelframe", padding=4)
        g.pack(fill="both", expand=True)
        self.ordner_bild = S.ordner_symbol()
        self.baum = ttk.Treeview(g, show="tree", selectmode="browse", style="Ordner.Treeview")
        sb = ttk.Scrollbar(g, orient="vertical", command=self.baum.yview, style="Duenn.Vertical.TScrollbar")
        self.baum.configure(yscrollcommand=sb.set)
        self.baum.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.baum.bind("<<TreeviewOpen>>", lambda e: self.unter_einfuegen(self.baum.focus()))
        self.baum.bind("<<TreeviewSelect>>", self.ordner_gewaehlt)
        oa = ttk.LabelFrame(links, text="Feste Tags & Ort je Ordner", style="Gruppe.TLabelframe", padding=4)
        gui_dialoge.Hinweis(oa, gui_texte.FESTE_TAGS_HINWEIS)
        oa.pack(fill="x", pady=(6, 0))
        self.oa_vars = {k: tk.StringVar() for k in ("tags", "ort", "bundesland", "land")}
        for z, (k, t) in enumerate((("tags", "Feste Tags"), ("ort", "Ort"), ("bundesland", "Bundesland"),
                                    ("land", "Land"))):
            ttk.Label(oa, text=t + ":").grid(row=z, column=0, sticky="w", padx=4, pady=1)
            ttk.Entry(oa, textvariable=self.oa_vars[k]).grid(row=z, column=1, sticky="ew", padx=4, pady=1)
        oa.columnconfigure(1, weight=1)
        self.oa_info = ttk.Label(oa, text="", foreground=self.GRAU, wraplength=300, justify="left")
        self.oa_info.grid(row=4, column=0, columnspan=2, sticky="w", padx=4)
        kz = ttk.Frame(oa)
        kz.grid(row=5, column=0, columnspan=2, sticky="ew", pady=4)
        b = ttk.Button(kz, text="Angaben speichern", command=self.oa_speichern)
        b.pack(side="left", padx=4)
        gui_dialoge.Hinweis(b, "Speichert die Angaben als „_Fotiqueta_Ordner.json“ in diesem Ordner – sie gelten auch für die "
                   "Unterordner und bei späteren Läufen (wie im Dialog „Feste Tags & Ort …“).")
        b = ttk.Button(kz, text="In alle Fotos …", command=self.oa_in_fotos)
        b.pack(side="left", padx=4)
        gui_dialoge.Hinweis(b, "Merkt die festen Tags für alle angezeigten Fotos vor, den Ort nur für Fotos ohne GPS. "
                   "Geschrieben wird erst mit „In ausgewählte Fotos schreiben“.")

        # --- Mitte: Kacheln
        kopf = ttk.Frame(mitte)
        kopf.pack(fill="x")
        ttk.Checkbutton(kopf, text="mit Unterordnern", variable=self.mit_unter, command=self.unter_umschalten).pack(
            side="left")
        ttk.Button(kopf, text="Alle markieren (Strg+A)", command=self.alle).pack(side="left", padx=6)
        ttk.Button(kopf, text="Auswahl aufheben", command=self.keine).pack(side="left")
        for text, wert in reversed(self.GROESSEN):       # ohne Wort „Bildgröße“ (wurde abgeschnitten)
            ttk.Radiobutton(kopf, text=text, value=wert, variable=self.kgr, command=self.groesse_gewaehlt).pack(
                side="right", padx=(4, 0))
        # zweite Zeile: Filter links, Anzahl rechts (in der ersten Zeile wurde „4 Fotos“ abgeschnitten)
        zeile2 = ttk.Frame(mitte)
        zeile2.pack(fill="x", pady=(2, 0))
        self.status = ttk.Label(zeile2, text="", foreground=self.GRAU)
        self.status.pack(side="right")
        self.filter_info = ttk.Label(zeile2, text="", foreground=self.BLAU)
        self.filter_info.pack(side="left", fill="x")
        rahmen = ttk.Frame(mitte)
        rahmen.pack(fill="both", expand=True, pady=(2, 0))
        self.cv = tk.Canvas(rahmen, bg="white", highlightthickness=0)
        sb2 = ttk.Scrollbar(rahmen, orient="vertical", command=self.cv.yview, style="Duenn.Vertical.TScrollbar")
        self.cv.configure(yscrollcommand=sb2.set)
        sb2.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: self.kacheln_zeichnen() if e.width != getattr(self, "_cv_breite", 0)
                     else None)
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(-e.delta // 120, "units"))
        self.cv.bind("<ButtonPress-1>", self.maus_runter)
        self.cv.bind("<B1-Motion>", self.maus_zieht)
        self.cv.bind("<ButtonRelease-1>", self.maus_hoch)
        self.cv.bind("<Double-Button-1>", self.doppelklick)
        ttk.Label(mitte, text="Strg/Umschalt+Klick oder Rahmen aufziehen: mehrere · Doppelklick: groß · Esc: Auswahl "
                              "und Filter aufheben", foreground="#777").pack(anchor="w")

        # --- rechts: Vorschau, Tags, Beschreibung, Ort, Schreiben
        unten = ttk.Frame(rechts)
        unten.pack(side="bottom", fill="x", pady=(8, 0))
        self.rechts_rahmen, self.unten_leiste = rechts, unten          # Schritt 169: Vorschau passt sich der Höhe an
        rechts.bind("<Configure>", lambda e: e.widget is rechts and self.fenster.after_idle(self._rechts_groesse),
                    add="+")
        self.b_schreiben = tk.Button(unten, text="In ausgewählte Fotos schreiben", font=("Segoe UI", 10, "bold"),
                                     relief="flat", bd=0, command=self.schreiben, padx=16, pady=7)
        # feste Breite für den LÄNGSTEN Text („… (9.999)“): die rechte Spalte ist genau so breit, dass „Verwerfen |
        # In ausgewählte Fotos schreiben (N)“ immer passt (Nutzer 27.11.2026: „Startbreite rechts genau so“) und
        # springt nicht, wenn die Zahl wächst
        _sf = tkfont.Font(top, family="Segoe UI", size=10, weight="bold")
        self.b_schreiben.configure(width=-(-_sf.measure("In ausgewählte Fotos schreiben (9.999)") // _sf.measure("0")))
        self.b_schreiben.pack(side="right")
        gui_dialoge.Hinweis(self.b_schreiben, "Schreibt die Änderungen der markierten Fotos – mit Sicherung, rückgängig unter "
                                  "„Sicherungen“. digiKam danach: „Metadaten aus Dateien neu einlesen“.")
        # kurze Beschriftungen (Nutzer 27.11.2026): die rechte Spalte bleibt schmal, nichts wird abgeschnitten
        self.b_verwerfen = ttk.Button(unten, text="Verwerfen", command=self.verwerfen)
        self.b_verwerfen.pack(side="right", padx=6)
        gui_dialoge.Hinweis(self.b_verwerfen, "Alle noch nicht geschriebenen Änderungen verwerfen.")
        self.offen_info = ttk.Label(unten, text="", foreground=self.BLAU)
        self.offen_info.pack(side="left")
        self.vorschau = ttk.Label(rechts, anchor="center", cursor="hand2")
        self.vorschau.pack(fill="x")
        self.vorschau.bind("<Double-1>", lambda e: len(self.auswahl) == 1 and self.gross_zeigen(next(iter(self.auswahl))))
        gui_dialoge.Hinweis(self.vorschau, "Doppelklick: Foto groß (←/→ blättern, Esc schließt).")
        self.vorschau_text = ttk.Label(rechts, text="", foreground=self.GRAU, wraplength=440, justify="left")
        self.vorschau_text.pack(fill="x")

        tg = ttk.LabelFrame(rechts, text="Tags der Auswahl", style="Gruppe.TLabelframe", padding=4)
        self.tags_rahmen = tg                 # gepackt erst unten: bei wenig Höhe schrumpft die Tagliste, nicht der Ort
        tz = ttk.Frame(tg)
        tz.pack(side="bottom", fill="x")
        nz = ttk.Frame(tg)
        nz.pack(side="bottom", fill="x", pady=(4, 0))
        ttk.Label(nz, text="Tag:").pack(side="left")      # Nutzer 27.11.2026: „Hinzufügen“ steht schon rechts
        self.neu_var = tk.StringVar()
        self.neu_box = ttk.Combobox(nz, textvariable=self.neu_var)
        self.neu_box.pack(side="left", fill="x", expand=True, padx=4)
        tageditor_vorschlaege_binden(self.neu_box, lambda: self.vokabular)
        self.neu_box.bind("<Return>", lambda ev: self.tag_hinzufuegen())
        gui_dialoge.Hinweis(self.neu_box, "Mehrere Tags mit Komma. Beim Tippen schlägt die Liste Tags aus diesem Ordner und dem "
                              "Vokabular vor.")
        ttk.Button(nz, text="Hinzufügen", command=self.tag_hinzufuegen).pack(side="left")
        ttk.Button(tz, text="Entfernen (Entf)", command=self.tags_entfernen).pack(side="left")
        ttk.Button(tz, text="Ersetzen …", command=self.tag_ersetzen).pack(side="left", padx=4)
        b = ttk.Button(tz, text="Fotos mit diesem Tag", command=self.fotos_mit_tag)
        self.b_mit_tag = b
        b.pack(side="left")
        gui_dialoge.Hinweis(b, "Zeigt nur die Fotos mit dem markierten Tag und markiert sie (auch Doppelklick auf den Tag). Esc "
                   "zeigt wieder alle.")
        self.tagliste = ttk.Treeview(tg, columns=("anzahl",), show="tree headings", height=8, selectmode="extended",
                                     style="Ordner.Treeview")
        self.tagliste.heading("#0", text="Tag")
        self.tagliste.heading("anzahl", text="in Fotos")
        self.tagliste.column("anzahl", width=110, anchor="center", stretch=False)
        self.tagliste.tag_configure("neu", foreground=self.GRUEN)
        self.tagliste.tag_configure("weg", foreground=self.ROT)
        self.tagliste.tag_configure("person", foreground=self.GRAU)
        self.tagliste.tag_configure("geschuetzt", font=("Segoe UI", 9, "bold"))       # Schritt 140: Schutzliste
        self.tagliste.pack(fill="both", expand=True, pady=(0, 4))
        self.tagliste.bind("<Delete>", lambda e: self.tags_entfernen())
        # Nutzer 27.11.2026: gewählte Tags stehen gleich im Feld „Tag:“ - „Hinzufügen“ ergänzt sie in allen markierten
        # Fotos, ein im Feld verbesserter Text ist die Vorgabe für „Ersetzen …“
        self.tagliste.bind("<<TreeviewSelect>>", self.tag_ins_feld, add="+")
        self.tagliste.bind("<Double-1>", lambda e: self.fotos_mit_tag())
        self.tagliste.bind("<Button-3>", self.tag_rechtsklick)
        gui_dialoge.Hinweis(self.tagliste, "Rechtsklick auf einen Tag: „Tag schützen“ (Schutzliste – fällt beim Ersetzen nie weg) "
                               "bzw. „Schutz aufheben“. Geschützte Tags sind fett.")

        bg = ttk.LabelFrame(rechts, text="Beschreibung (nur bei einem Foto)", style="Gruppe.TLabelframe", padding=4)
        # width klein: ohne Angabe fordert ein Text-Feld 80 Zeichen an - die rechte Spalte war dadurch viel zu breit
        # (Nutzer 27.11.2026, maximiert); das Feld dehnt sich mit der Spalte (fill="x")
        self.beschr = tk.Text(bg, height=3, width=30, wrap="word", font=("Segoe UI", 9), relief="flat", highlightthickness=1,
                              highlightbackground=gui_stil.RAND, highlightcolor=gui_stil.AKZENT, padx=6, pady=4)
        self.beschr.pack(fill="x")
        self.beschr.bind("<KeyRelease>", self.beschreibung_geaendert)

        og = ttk.LabelFrame(rechts, text="Ort der Auswahl", style="Gruppe.TLabelframe", padding=4)
        self.ort_rahmen = og
        self.ort_vars = {k: tk.StringVar() for k in ft_tageditor.EDITOR_ORT_FELDER}
        self.ort_boxen = {}
        for z, k in enumerate(ft_tageditor.EDITOR_ORT_FELDER):    # untereinander, volle Breite (Nutzer)
            ttk.Label(og, text=TAGEDITOR_ORT_NAMEN[k] + ":").grid(row=z, column=0, sticky="w", padx=(0, 4), pady=2)
            cb = ttk.Combobox(og, textvariable=self.ort_vars[k])
            cb.grid(row=z, column=1, sticky="ew", pady=2)
            cb.bind("<<ComboboxSelected>>", lambda e, k=k: self.ort_gewaehlt(k))
            self.ort_boxen[k] = cb
        og.columnconfigure(1, weight=1)
        self.ort_info = ttk.Label(og, text="", foreground=self.GRAU, wraplength=420, justify="left")
        self.ort_info.grid(row=3, column=0, columnspan=2, sticky="w")
        b = ttk.Button(og, text="Ort übernehmen (auch Ortstags tauschen)", command=self.ort_setzen)
        b.grid(row=4, column=0, columnspan=2, sticky="w", pady=(2, 0))
        gui_dialoge.Hinweis(b, "Setzt Ort/Bundesland/Land für die markierten Fotos und tauscht die Ortstags mit (alter Ortsname "
                   "heraus, neuer hinein). „(verschieden)“ lässt den Wert jedes Fotos, wie er ist. GPS-Koordinaten "
                   "bleiben unverändert.")
        # Packreihenfolge = Vorrang beim Platz (Nutzer 28.11.2026: im kleinen Fenster nur noch ein schwarzer Balken mit
        # „Ort der Auswahl“): Ort und Beschreibung bekommen zuerst ihre volle Höhe (von unten), die Tagliste den Rest
        og.pack(side="bottom", fill="x", pady=(6, 0))
        bg.pack(side="bottom", fill="x", pady=(6, 0))
        tg.pack(fill="both", expand=True, pady=(6, 0))
        top.bind("<Control-a>", lambda e: None if isinstance(top.focus_get(), (tk.Entry, ttk.Entry, tk.Text))
                 else (self.alle(), "break")[1])
        top.bind("<Escape>", lambda e: None if isinstance(e.widget, (tk.Entry, ttk.Entry, tk.Text)) else self.keine())

    # ---------- Ordnerbaum
    def wurzel_waehlen(self):
        neu = filedialog.askdirectory(title="Ordner für den Tag-Editor wählen", initialdir=self.start,
                                      parent=self.fenster)
        if not neu or not self.verwerfen_fragen():
            return
        self.aenderung = {}
        self._knoten = None
        self.start = os.path.normpath(neu)
        self.baum.delete(*self.baum.get_children())
        self.baum_fuellen()

    def baum_fuellen(self):
        wurzel = self.baum.insert("", "end", text=self.knoten_text(self.start, os.path.basename(self.start) or
                                                                   self.start), open=True,
                                  **({"image": self.ordner_bild} if self.ordner_bild else {}))
        self.pfad_von = {wurzel: self.start}
        self.unter_einfuegen(wurzel)
        self.baum.selection_set(wurzel)
        self.baum.focus(wurzel)

    @staticmethod
    def knoten_text(pfad, name):
        return name + ("  ●" if os.path.isfile(os.path.join(pfad, ft_ordnerangaben.ORDNER_ANGABEN_DATEI)) else "")

    def unter_einfuegen(self, knoten):
        if not knoten:
            return
        for k in self.baum.get_children(knoten):
            if self.baum.item(k, "text") == "…":
                self.baum.delete(k)
        if self.baum.get_children(knoten):
            return
        try:
            namen = sorted((n for n in os.listdir(self.pfad_von[knoten])
                            if os.path.isdir(os.path.join(self.pfad_von[knoten], n)) and not n.startswith((".", "_"))),
                           key=str.lower)
        except OSError:
            namen = []
        for n in namen:
            p = os.path.join(self.pfad_von[knoten], n)
            k = self.baum.insert(knoten, "end", text=self.knoten_text(p, n),
                                 **({"image": self.ordner_bild} if self.ordner_bild else {}))
            self.pfad_von[k] = p
            try:
                if any(os.path.isdir(os.path.join(p, x)) for x in os.listdir(p)):
                    self.baum.insert(k, "end", text="…")
            except OSError:
                pass

    def verwerfen_fragen(self):
        """Ungeschriebene Änderungen nicht still mitnehmen (externe Analyse). True = weiter (verwerfen)."""
        if not self.aenderung:
            return True
        return messagebox.askyesno(gui_einstellungen.TITEL, f"In {ft_zahlen.zahl(len(self.aenderung))} Foto(s) gibt es Änderungen, die "
                                          "noch nicht geschrieben sind.\n\nVerwerfen und weiter?", parent=self.fenster)

    def ordner_gewaehlt(self, _=None):
        sel = self.baum.selection()
        if not sel or sel[0] == self._knoten or sel[0] not in self.pfad_von:
            return
        if not self.verwerfen_fragen():
            if self._knoten:
                self.baum.selection_set(self._knoten)            # zurück zum bisherigen Ordner
            return
        self.aenderung = {}
        self._knoten = sel[0]
        self.ordner = self.pfad_von[sel[0]]
        self.pfad_label.configure(text=self.ordner)
        self.fenster.title(f"Tag-Editor – {self.ordner}")
        self.oa_laden()
        self.auswahl, self.tag_filter = set(), None
        self.thumb_gen += 1                            # Schritt 200: laufendes Laden der alten Vorschaubilder beenden
        self.bilder.clear()                            # … und sie freigeben (vorher wuchs der Speicher je Ordner)
        self.neu_laden()

    def oa_laden(self):
        ft_ordnerangaben.ordner_angaben_cache_leeren()
        a = ft_ordnerangaben.ordner_angaben_lesen(self.ordner)
        self.oa_vars["tags"].set(", ".join(a["tags"]))
        for k in ft_tageditor.EDITOR_ORT_FELDER:
            self.oa_vars[k].set(a.get(k, ""))
        w = ft_ordnerangaben.ordner_angaben_fuer_foto(os.path.join(self.ordner, "x.jpg"))
        geerbt, eigen = [], os.path.normcase(self.ordner)
        if w.get("tags") and w.get("quelle_tags") and os.path.normcase(w["quelle_tags"]) != eigen:
            geerbt.append(f"Tags {', '.join(w['tags'])} von „{os.path.basename(w['quelle_tags'])}“")
        if ft_ordnerangaben.ordner_angaben_ort(w) and w.get("quelle_ort") and os.path.normcase(w["quelle_ort"]) != eigen:
            geerbt.append(f"Ort {ft_ordnerangaben.ordner_angaben_ort_text(w)} von „{os.path.basename(w['quelle_ort'])}“")
        self.oa_info.configure(text=("Geerbt: " + "; ".join(geerbt)) if geerbt else "")

    # ---------- Einlesen (im Hintergrund – sonst „Keine Rückmeldung“ bei großen Ordnern)
    def unter_umschalten(self):
        ft_tageditor.editor_einstellung_setzen("mit_unterordnern", bool(self.mit_unter.get()))
        if not self.mit_unter.get() and self.aenderung and not self.verwerfen_fragen():
            self.mit_unter.set(True)
            return
        if not self.mit_unter.get():
            self.aenderung = {}
        self.neu_laden()

    def neu_laden(self, auswahl_behalten=False):
        if not self.ordner:
            return
        self.lese_nr += 1
        nr, ordner, unter = self.lese_nr, self.ordner, bool(self.mit_unter.get())
        self.liest = True
        merk = set(self.auswahl) if auswahl_behalten else set()
        self._auswahl_nach_laden = merk
        self.fotos, self.reihenfolge = {}, []
        self.auswahl = set()
        self.status.configure(text="lese Metadaten …")
        self.kacheln_zeichnen()
        self.rechts_aktualisieren()

        def arbeit():
            try:
                erg = ft_tageditor.editor_lies_ordner(ordner, unter,
                                                      abbruch=lambda: self.geschlossen or nr != self.lese_nr)
            except Exception as e:
                erg = e
            self.lese_q.put((nr, erg))
        threading.Thread(target=arbeit, daemon=True).start()

    def eingelesen(self, erg):
        self.liest = False
        if isinstance(erg, Exception):
            self.status.configure(text="")
            if not isinstance(erg, ft.ExifToolAbgebrochen):
                messagebox.showerror(gui_einstellungen.TITEL, f"Die Fotos konnten nicht gelesen werden: {erg}", parent=self.fenster)
            erg = {}
        self.fotos = erg
        # natürliche Reihenfolge wie im Explorer („Waller-2“ vor „Waller-10“)
        self.reihenfolge = sorted(erg, key=lambda p: [int(t) if t.isdigit() else t for t in
                                                      re.split(r"(\d+)", os.path.relpath(p, self.ordner).lower())])
        self.auswahl = {p for p in self._auswahl_nach_laden if p in erg}
        self.aenderung = {p: a for p, a in self.aenderung.items() if p in erg}
        self.hierarchie = ft_tageditor.editor_hierarchie(erg)
        self.vokabular_bauen()
        self.status.configure(text=f"{ft_zahlen.zahl(len(self.reihenfolge))} "
                                   f"{'Foto' if len(self.reihenfolge) == 1 else 'Fotos'}")
        self.kacheln_zeichnen()
        self.rechts_aktualisieren()

    def vokabular_bauen(self):
        """Vorschläge: Tags dieses Ordners (häufigste zuerst), dann Vokabular (Synonym-Ziele, Hauptkategorien)."""
        zaehl, schreib = collections.Counter(), {}
        for i in self.fotos.values():
            for t in i["tags"]:
                zaehl[t.lower()] += 1
                schreib.setdefault(t.lower(), t)
        erg = [schreib[k] for k, _ in zaehl.most_common()]
        try:
            weitere = sorted(set(ft.synonyme().values()) | set(ft.HAUPTKATEGORIEN), key=str.lower)
            weg = ft.unerwuenscht()
        except Exception:
            weitere, weg = [], set()
        bekannt = set(zaehl)
        for t in weitere:
            if t and t.lower() not in bekannt and t.lower() not in weg:
                erg.append(t)
                bekannt.add(t.lower())
        self.vokabular = erg
        self.neu_box["values"] = erg[:200]

    def abholen(self):
        """Ergebnisse der Hintergrund-Threads holen (Einlesen, Vorschaubilder) - nur im Hauptthread an tk."""
        if self.geschlossen:
            return
        try:
            while True:
                nr, erg = self.lese_q.get_nowait()
                if nr == self.lese_nr:
                    self.eingelesen(erg)
        except queue.Empty:
            pass
        n = 0
        while n < 60:
            try:
                p, K, gen, im = self.thumb_q.get_nowait()
            except queue.Empty:
                break
            n += 1
            if gen != self.thumb_gen:
                continue
            ph = ImageTk.PhotoImage(im)
            self.bilder[(p, K)] = ph
            if K == self.kgr.get() and p in self.kachel_items:
                self.cv.itemconfigure(self.kachel_items[p][1], image=ph)
        try:
            self.fenster.after(60 if n else 120, self.abholen)
        except tk.TclError:
            pass

    # ---------- Kacheln (EIN Canvas wie im Fenster „Gesichter“ – Widgets je Foto wurden ab ~800 Fotos träge)
    def sichtbare(self):
        return [p for p in self.reihenfolge if self.tag_filter is None or self.hat_tag(p, self.tag_filter)]

    def groesse_gewaehlt(self):
        ft_tageditor.editor_einstellung_setzen("kachel", self.kgr.get())
        self.kacheln_zeichnen()

    def kacheln_zeichnen(self):
        cv = self.cv
        cv.delete("all")
        self._cv_breite = cv.winfo_width()
        K = self.kgr.get()
        kw, kh = max(K, 90) + 16, K + 46
        breite = max(1, cv.winfo_width() - 10)
        self.spalten = sp = max(1, breite // kw)
        self.kachel_pos, self.kachel_items, self.gefaerbt = {}, {}, {}
        sicht = self.sichtbare()
        fehlen = []
        for n, p in enumerate(sicht):
            x, y = 6 + (n % sp) * kw, 6 + (n // sp) * kh
            r = cv.create_rectangle(x, y, x + kw - 6, y + kh - 6, outline=gui_stil.RAND, fill="white")
            bild = self.bilder.get((p, K))
            i = cv.create_image(x + (kw - 6) // 2, y + 4 + K // 2, **({"image": bild} if bild else {}))
            if not bild:
                fehlen.append(p)
            # Name auf die Kachelbreite gekürzt (vorher liefen lange Namen ineinander – Nutzer: „unleserlich“)
            cv.create_text(x + (kw - 6) // 2, y + K + 9, text=self.kurz_px(os.path.relpath(p, self.ordner), kw - 16),
                           fill="#444", font=self.namen_schrift, anchor="n")
            m = cv.create_text(x + 12, y + 11, text="", fill=self.GRUEN, font=("Segoe UI", 10, "bold"))
            self.kachel_items[p] = (r, i, m)
            self.kachel_pos[p] = (x, y, x + kw - 6, y + kh - 6)
        reihen = (len(sicht) + sp - 1) // sp
        cv.configure(scrollregion=(0, 0, breite, max(reihen * kh + 10, cv.winfo_height())))
        if not sicht:
            cv.create_text(max(breite // 2, 150), 60, fill="#888", font=("Segoe UI", 11),
                           text="Fotos werden gelesen …" if self.liest else "Keine Fotos in diesem Ordner.")
        self.farben()
        # Vorschaubilder im Hintergrund nachladen (alte Ladung bricht ab)
        self.thumb_gen += 1
        if fehlen and Image is not None:
            threading.Thread(target=self._thumbs_laden, args=(fehlen, K, self.thumb_gen), daemon=True).start()

    def _thumbs_laden(self, pfade, K, gen):
        for p in pfade:
            if gen != self.thumb_gen or self.geschlossen:
                return
            try:
                with Image.open(p) as im:                    # Datei sicher schließen (ExifTool muss sie ersetzen)
                    im.draft("RGB", (K * 2, K * 2))            # JPEG schneller verkleinert einlesen
                    im = ImageOps.exif_transpose(im)
                    im.thumbnail((K, K))
                    self.thumb_q.put((p, K, gen, im.convert("RGB")))
            except Exception:
                pass

    @staticmethod
    def kurz(t, n=18):
        return t if len(t) <= n else t[:8] + "…" + t[-(n - 9):]

    def kurz_px(self, t, breite):
        """Text auf 'breite' Pixel kürzen – Mitte heraus, damit Anfang und Ende (Nummer, Endung) lesbar bleiben."""
        f = self.namen_schrift
        if f.measure(t) <= breite:
            return t
        vorne, hinten = t[:len(t) // 2], t[len(t) // 2:]
        while (vorne or hinten) and f.measure(vorne + "…" + hinten) > breite:
            if len(vorne) >= len(hinten):
                vorne = vorne[:-1]
            else:
                hinten = hinten[1:]
        return vorne + "…" + hinten

    def farben(self):
        """Nur die Kacheln umfärben, deren Zustand sich geändert hat (Auswahl, vorgemerkte Änderung)."""
        for p, (r, i, m) in self.kachel_items.items():
            zustand = (p in self.auswahl, p in self.aenderung)
            if self.gefaerbt.get(p) == zustand:
                continue
            self.gefaerbt[p] = zustand
            sel, aend = zustand
            self.cv.itemconfigure(r, outline=self.BLAU if sel else (self.GRUEN if aend else gui_stil.RAND),
                                  width=3 if sel else (2 if aend else 1),
                                  fill=gui_stil.AKZENT_HELL if sel else "white")
            self.cv.itemconfigure(m, text="✎" if aend else "")

    def kachel_bei(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        return next((p for p, (x0, y0, x1, y1) in self.kachel_pos.items() if x0 <= x <= x1 and y0 <= y <= y1), None)

    def maus_runter(self, e):
        self.cv.focus_set()
        self.zug = {"x": self.cv.canvasx(e.x), "y": self.cv.canvasy(e.y), "p": self.kachel_bei(e),
                    "strg": bool(e.state & 0x4), "umsch": bool(e.state & 0x1), "rahmen": None,
                    "vorher": set(self.auswahl)}

    def maus_zieht(self, e):
        z = self.zug
        if not z:
            return
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        if z["rahmen"] is None and abs(x - z["x"]) + abs(y - z["y"]) < 8:
            return
        x0, x1 = sorted((z["x"], x))
        y0, y1 = sorted((z["y"], y))
        drin = {p for p, (a, b, c, d) in self.kachel_pos.items() if a < x1 and c > x0 and b < y1 and d > y0}
        self.auswahl = (z["vorher"] | drin) if z["strg"] else drin
        self.farben()
        if z["rahmen"] is None:
            z["rahmen"] = self.cv.create_rectangle(z["x"], z["y"], x, y, outline=self.BLAU, dash=(3, 2))
        else:
            self.cv.coords(z["rahmen"], z["x"], z["y"], x, y)
        if e.y > self.cv.winfo_height() - 10:
            self.cv.yview_scroll(1, "units")
        elif e.y < 10:
            self.cv.yview_scroll(-1, "units")

    def maus_hoch(self, e):
        z, self.zug = self.zug, None
        if not z:
            return
        if z["rahmen"] is not None:
            self.cv.delete(z["rahmen"])
            self.anker = next((p for p in self.sichtbare() if p in self.auswahl), None)
            self.auswahl_geaendert()
            return
        p = z["p"]
        if p is None:
            return
        sicht = self.sichtbare()                       # bei aktivem Filter nur angezeigte Fotos (externe Analyse)
        if z["umsch"] and self.anker in sicht:
            a, b = sorted((sicht.index(self.anker), sicht.index(p)))
            self.auswahl |= set(sicht[a:b + 1])
        elif z["strg"]:
            self.auswahl ^= {p}
            self.anker = p
        else:
            self.auswahl, self.anker = {p}, p
        self.auswahl_geaendert()

    def doppelklick(self, e):
        p = self.kachel_bei(e)
        if p:
            self.auswahl, self.anker = {p}, p
            self.auswahl_geaendert()
            self.gross_zeigen(p)

    def alle(self):
        self.auswahl = set(self.sichtbare())
        self.auswahl_geaendert()

    def keine(self):
        neu_zeichnen = self.tag_filter is not None
        self.auswahl, self.tag_filter = set(), None
        self.filter_info.configure(text="")
        if neu_zeichnen:
            self.kacheln_zeichnen()
        self.auswahl_geaendert()

    def auswahl_geaendert(self):
        self.farben()
        self.rechts_aktualisieren()

    # ---------- Großansicht (Doppelklick auf Kachel oder Vorschau)
    def gross_zeigen(self, p):
        """Foto groß in eigenem Fenster (bleibt offen): ←/→ blättern (wählt das Foto auch aus), Esc schließt."""
        if not self.gross or not self.gross.winfo_exists():
            self.gross = g = tk.Toplevel(self.fenster)
            g.withdraw()
            g.configure(background="#202020")
            self.gross_bild = tk.Label(g, background="#202020")
            self.gross_bild.pack(fill="both", expand=True)
            self.gross_text = tk.Label(g, background="#202020", foreground="#e8e8e8", font=("Segoe UI", 10),
                                       justify="left", anchor="w")
            self.gross_text.pack(fill="x", padx=10, pady=(4, 8))
            g.bind("<Escape>", lambda e: g.destroy())
            g.bind("<Left>", lambda e: self.gross_blaettern(-1))
            g.bind("<Right>", lambda e: self.gross_blaettern(1))
            gui_dialoge.fenster_mittig(g, None, int(g.winfo_screenwidth() * 0.8), int(g.winfo_screenheight() * 0.85))
            g.deiconify()
            g.bind("<Configure>", lambda e: e.widget is g and self.gross_laden())
        self.gross_pfad = p
        self.gross.title(f"{os.path.relpath(p, self.ordner)} – ←/→ blättern, Esc schließt")
        self._gross_mass = None
        self.gross_laden()
        self.gross.lift()
        self.gross.focus_force()

    def gross_laden(self):
        p = getattr(self, "gross_pfad", None)
        if not p or not self.gross or not self.gross.winfo_exists() or p not in self.fotos:
            return
        b, h = max(200, self.gross.winfo_width() - 20), max(200, self.gross.winfo_height() - 90)
        if self._gross_mass == (p, b, h):
            return
        self._gross_mass = (p, b, h)
        try:
            with Image.open(p) as im:
                im = ImageOps.exif_transpose(im)
                im.thumbnail((b, h))
                self._gross_ph = ImageTk.PhotoImage(im)
            self.gross_bild.configure(image=self._gross_ph, text="")
        except Exception as e:
            self.gross_bild.configure(image="", text=f"Foto nicht lesbar: {e}", foreground="#e8e8e8")
        f = self.fotos[p]
        ort = ft_tageditor.editor_ort(f, self.aenderung.get(p))
        self.gross_text.configure(text=f"{os.path.relpath(p, self.ordner)}\n"
                                       f"Tags: {', '.join(self.tags_von(p)) or '–'}"
                                       + (f"   ·   Personen: {', '.join(f['personen'])}" if f["personen"] else "")
                                       + f"\nOrt: {', '.join(v for v in ort.values() if v) or '–'}"
                                       + ("" if f["gps"] else "  (ohne GPS)"), wraplength=max(400, b))

    def gross_blaettern(self, schritt):
        liste = self.sichtbare()
        if self.gross_pfad not in liste:
            return
        p = liste[(liste.index(self.gross_pfad) + schritt) % len(liste)]
        self.auswahl, self.anker = {p}, p
        self.auswahl_geaendert()
        self.gross_zeigen(p)

    # ---------- wirksame Tags
    def tags_von(self, p):
        return ft_tageditor.editor_tags(self.fotos[p], self.aenderung.get(p))

    def hat_tag(self, p, tag):
        return tag.lower() in {x.lower() for x in self.tags_von(p)}

    def aend(self, p):
        return self.aenderung.setdefault(p, ft_tageditor.editor_aenderung_neu())

    def aufraeumen(self):
        for p in [p for p, a in self.aenderung.items() if ft_tageditor.editor_leer(a)]:
            del self.aenderung[p]

    def geaendert(self):
        self.aufraeumen()
        self.auswahl_geaendert()

    # ---------- rechte Seite
    def gewaehlt(self):
        return [p for p in self.reihenfolge if p in self.auswahl]

    def _vorschau_hoehe(self):
        """Schritt 169: Höhe der Vorschau nach dem freien Platz - die Tagliste behält mindestens etwa vier Zeilen,
        Beschreibung und Ort ihre volle Höhe (bei 1000 × 620 blieb sonst für die Tagliste eine Zeile, der Ort wurde
        wieder abgeschnitten). Höchstens VORSCHAU, mindestens ein kleines Bild."""
        S = gui_stil
        h = self.rechts_rahmen.winfo_height()
        if h <= 1:
            return self.VORSCHAU[1]
        belegt = sum(w.winfo_reqheight() for w in (self.unten_leiste, self.vorschau_text, self.ort_rahmen,
                                                   self.beschr.master))
        frei = h - belegt - self.tagliste_min_hoehe() - S.px(40)          # Abstände zwischen den Rahmen
        # zu wenig Platz für ein brauchbares Bild: keins (Großansicht per Doppelklick auf die Kachel bleibt)
        return 0 if frei < S.px(90) else int(min(self.VORSCHAU[1], frei))

    def tagliste_min_hoehe(self):
        """Platz für den Rahmen „Tags der Auswahl“ mit Kopf, ~4 Tagzeilen, Feld „Tag:“ und Knopfzeile."""
        zeile = int(ttk.Style().lookup("Ordner.Treeview", "rowheight") or 24)
        return 6 * zeile + sum(w.winfo_reqheight() for w in self.tags_rahmen.pack_slaves()
                               if w is not self.tagliste) + gui_stil.px(30)

    def _vorschau_laden(self, p):
        self._vorschau_bild = None
        self._vorschau_pfad, self._vorschau_h = p, self._vorschau_hoehe()
        if not self._vorschau_h:
            self.vorschau.configure(image="")
            return
        try:
            with Image.open(p) as im:
                # Schritt 175: JPEGs gleich verkleinert dekodieren (wie die Kacheln) - sonst bei 100-200-MP-Fotos
                # bei jedem Laden das ganze Bild (Sekunden, Hunderte MB)
                im.draft("RGB", (self.VORSCHAU[0] * 2, self.VORSCHAU[1] * 2))
                im = ImageOps.exif_transpose(im)
                im.thumbnail((self.VORSCHAU[0], self._vorschau_h))
                self._vorschau_bild = ImageTk.PhotoImage(im)
        except Exception:
            pass
        self.vorschau.configure(image=self._vorschau_bild or "")

    def _rechts_groesse(self, _e=None):
        """Fenster größer/kleiner: Vorschau neu skalieren, wenn sich die passende Höhe merklich ändert. Schritt 175:
        erst, wenn das Ziehen kurz ruht (vorher bei jedem Schritt neu geladen - ruckelte)."""
        if getattr(self, "_groesse_warten", None):
            try:
                self.fenster.after_cancel(self._groesse_warten)
            except tk.TclError:
                pass
        try:
            self._groesse_warten = self.fenster.after(250, self._rechts_groesse_jetzt)
        except tk.TclError:
            pass

    def _rechts_groesse_jetzt(self):
        self._groesse_warten = None
        if self.geschlossen:
            return
        p = getattr(self, "_vorschau_pfad", None)
        if not p or len(self.auswahl) != 1 or p not in self.auswahl:
            return
        try:
            if abs(self._vorschau_hoehe() - getattr(self, "_vorschau_h", 0)) > 8:
                self._vorschau_laden(p)
        except tk.TclError:                      # Fenster inzwischen zu
            pass

    def rechts_aktualisieren(self):
        sel = self.gewaehlt()
        n = len(sel)
        z = ft_zahlen.zahl
        schreibbar = sum(1 for p in sel if p in self.aenderung)
        self._schreib_knopf(f"In ausgewählte Fotos schreiben ({z(schreibbar)})", schreibbar)
        offen = len(self.aenderung)
        self.offen_info.configure(text=f"Ungeschrieben: {z(offen)} Foto(s)" if offen else "")
        # Vorschau
        self._vorschau_bild = None
        if n == 1:
            p = sel[0]
            self._vorschau_laden(p)
            f = self.fotos[p]
            self.vorschau_text.configure(text=os.path.relpath(p, self.ordner)
                                         + (f"   ·   Personen: {', '.join(f['personen'])}" if f["personen"] else "")
                                         + ("   ·   GPS" if f["gps"] else "   ·   ohne GPS"))
        else:
            self.vorschau_text.configure(text=f"{z(n)} Fotos ausgewählt" if n else
                                         "Fotos in der Mitte anklicken (Strg/Umschalt: mehrere, Strg+A: alle)")
        self.vorschau.configure(image=self._vorschau_bild or "")
        # Tags mit Anzahl
        self.tagliste.delete(*self.tagliste.get_children())
        zaehl, schreib = collections.Counter(), {}
        for p in sel:
            for t in self.tags_von(p):
                zaehl[t.lower()] += 1
                schreib.setdefault(t.lower(), t)
        neu_low = {t.lower() for p in sel for t in self.aenderung.get(p, {}).get("neu", [])}
        weg_low = {t for p in sel for t in self.aenderung.get(p, {}).get("weg", set())}
        schutz = ft_bibliotheken.geschuetzte_tags()                   # Schritt 140: geschützte Tags kennzeichnen
        for k in sorted(zaehl, key=lambda k: (-zaehl[k], k)):
            self.tagliste.insert("", "end", iid="t:" + k, text=schreib[k],
                                 values=(f"{z(zaehl[k])} von {z(n)}" if n > 1 else "",),
                                 tags=(("neu",) if k in neu_low else ()) + (("geschuetzt",) if k in schutz else ()))
        original = {t.lower(): t for p in sel for t in self.fotos[p]["tags"]}
        for k in sorted(weg_low - set(zaehl)):
            self.tagliste.insert("", "end", iid="w:" + k, text=f"{original.get(k, k)}  (wird entfernt)", values=("",),
                                 tags=("weg",))
        for x in sorted({x for p in sel for x in self.fotos[p]["personen"]}, key=str.lower):
            if not self.tagliste.exists("p:" + x.lower()):
                self.tagliste.insert("", "end", iid="p:" + x.lower(), text=f"{x}  (Person – im Fenster „Gesichter“)",
                                     values=("",), tags=("person",))
        # Beschreibung
        self.beschr.configure(state="normal")
        self.beschr.delete("1.0", "end")
        if n == 1:
            a = self.aenderung.get(sel[0]) or {}
            self.beschr.insert("1.0", a.get("beschreibung") if a.get("beschreibung") is not None
                               else self.fotos[sel[0]]["beschreibung"])
        else:
            self.beschr.insert("1.0", "" if not n else f"({z(n)} Fotos – Beschreibung nur einzeln bearbeitbar)")
            self.beschr.configure(state="disabled")
        # Ort: gleicher Wert -> anzeigen, sonst „(verschieden)“; Liste mit Anzahl je Wert („Musterdorf (76)“)
        info = []
        for k in ft_tageditor.EDITOR_ORT_FELDER:
            zw = collections.Counter(ft_tageditor.editor_ort(self.fotos[p], self.aenderung.get(p)).get(k, "")
                                     for p in sel)
            reihe = sorted(zw, key=lambda v: (-zw[v], v))
            self.ort_boxen[k]["values"] = [f"{v or '(leer)'} ({z(zw[v])})" for v in reihe] + [TAGEDITOR_ANDERER]
            self.ort_vars[k].set(reihe[0] if len(reihe) == 1 else ("" if not reihe else TAGEDITOR_VERSCHIEDEN))
            if len(reihe) > 1:
                info.append(", ".join(f"{v or '(leer)'} {z(zw[v])}×" for v in reihe))
        mit_gps = sum(1 for p in sel if self.fotos[p]["gps"])
        teile = (["Verschieden: " + " | ".join(info)] if info else []) + \
            ([f"{z(mit_gps)} der Auswahl mit GPS – die Koordinaten bleiben unverändert."] if mit_gps else [])
        self.ort_info.configure(text="\n".join(teile), foreground=self.GRAU)

    # ---------- Schutzliste (Schritt 140)
    def tag_rechtsklick(self, event):
        iid = self.tagliste.identify_row(event.y)
        if not iid or not iid.startswith("t:"):
            return
        if iid not in self.tagliste.selection():
            self.tagliste.selection_set(iid)
        tag = self.tagliste.item(iid, "text")
        menue = tk.Menu(self.fenster, tearoff=0)
        if tag.lower() in ft_bibliotheken.geschuetzte_tags():
            menue.add_command(label=f"Schutz aufheben: „{tag}“", command=lambda: self.tag_schutz(tag, False))
        else:
            menue.add_command(label=f"Tag schützen: „{tag}“", command=lambda: self.tag_schutz(tag, True))
        menue.add_separator()
        menue.add_command(label="Fotos mit diesem Tag wählen", command=self.fotos_mit_tag)
        try:
            menue.tk_popup(event.x_root, event.y_root)
        finally:
            menue.grab_release()

    def tag_schutz(self, tag, schuetzen):
        """Tag in die Bibliothek „Geschuetzte_Tags.txt“ eintragen bzw. dort abschalten (nichts in die Fotos)."""
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showinfo(gui_einstellungen.TITEL, "Kein Bibliotheks-Ordner eingestellt.", parent=self.fenster)
            return
        try:
            geaendert = ft_bibliotheken.setze_schutz(ft.BIBLIOTHEK_ORDNER, tag, schuetzen)
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, f"Schutzliste nicht änderbar:\n{e}", parent=self.fenster)
            return
        if not schuetzen and not geaendert and tag.lower() in {t.lower() for t in (ft.GESCHUETZTE_TAGS or ())}:
            messagebox.showinfo(gui_einstellungen.TITEL, f"„{tag}“ steht im Feld „Geschützte Tags“ („Fotos taggen › Schlagwörter“) – bitte dort "
                                       "entfernen.", parent=self.fenster)
        if schuetzen and not ft.SCHUTZLISTE_AKTIV:
            messagebox.showinfo(gui_einstellungen.TITEL, f"„{tag}“ ist eingetragen. Die Schutzliste ist unter „Fotos taggen › Schlagwörter“ aber "
                                       "abgeschaltet – sie wirkt erst, wenn „Schutzliste aktiv“ an ist.",
                                parent=self.fenster)
        self.rechts_aktualisieren()
        try:
            self.app.bibliothek_aktualisieren()
        except Exception:
            pass

    # ---------- Aktionen (nur vorgemerkt)
    def tag_ins_feld(self, _e=None):
        """Gewählte Tags (ohne Personen/„wird entfernt“) ins Feld „Tag:“ übernehmen, mehrere mit Komma."""
        tags = self.gewaehlte_tags()
        if tags:
            self.neu_var.set(", ".join(tags))
            self._feld_aus_auswahl = self.neu_var.get()

    def gewaehlte_tags(self):
        return [self.tagliste.item(i, "text") for i in self.tagliste.selection() if i.startswith("t:")]

    def tags_entfernen(self, tags=None):
        tags = tags or self.gewaehlte_tags()
        if not tags or not self.auswahl:
            return
        for p in self.auswahl:
            for t in tags:
                ft_tageditor.editor_tag_entfernen(self.fotos[p], self.aend(p), t)
        self.geaendert()

    def tag_hinzufuegen(self, tags=None):
        tags = tags or [t.strip() for t in self.neu_var.get().split(",") if t.strip()]
        if not tags:
            return
        if not self.auswahl:
            messagebox.showinfo(gui_einstellungen.TITEL, "Bitte zuerst Fotos markieren.", parent=self.fenster)
            return
        for p in self.auswahl:
            for t in tags:
                ft_tageditor.editor_tag_hinzufuegen(self.fotos[p], self.aend(p), t)
        self.neu_var.set("")
        self.geaendert()

    def tag_ersetzen(self, neu=None):
        tags = self.gewaehlte_tags()
        if len(tags) != 1:
            messagebox.showinfo(gui_einstellungen.TITEL, "Bitte genau einen Tag in der Liste markieren.", parent=self.fenster)
            return
        alt = tags[0]
        betroffen = [p for p in self.auswahl if self.hat_tag(p, alt)]
        if neu is None:
            # Vorgabe: im Feld „Tag:“ verbesserter Text (Nutzer 27.11.2026), sonst der alte Tag
            feld = self.neu_var.get().strip()
            vorgabe = feld if feld and "," not in feld and feld != alt else alt
            neu = tageditor_eingabe(self.fenster, f"„{alt}“ in {ft_zahlen.zahl(len(betroffen))} Foto(s) ersetzen "
                                                  "durch:", vorgabe, self.vokabular)
        if not neu or neu == alt:
            return
        for p in betroffen:
            ft_tageditor.editor_tag_ersetzen(self.fotos[p], self.aend(p), alt, neu)
        self.geaendert()

    def fotos_mit_tag(self):
        tags = self.gewaehlte_tags()
        if not tags:
            return
        self.tag_filter = tags[0]
        self.filter_info.configure(text=f"Filter: Fotos mit „{tags[0]}“ (Esc zeigt wieder alle)")
        self.kacheln_zeichnen()
        self.auswahl = set(self.sichtbare())
        self.auswahl_geaendert()

    def beschreibung_geaendert(self, _=None):
        sel = self.gewaehlt()
        if len(sel) != 1:
            return
        p = sel[0]
        ft_tageditor.editor_beschreibung_setzen(self.fotos[p], self.aend(p), self.beschr.get("1.0", "end"))
        self.aufraeumen()
        self.farben()
        offen = len(self.aenderung)
        self.offen_info.configure(text=f"Ungeschrieben: {ft_zahlen.zahl(offen)} Foto(s)" if offen else "")
        schreibbar = p in self.aenderung
        self._schreib_knopf(f"In ausgewählte Fotos schreiben ({1 if schreibbar else 0})", schreibbar)

    def _schreib_knopf(self, text, schreibbar):
        """Hauptknopf: dunkelgrün, sobald etwas zu schreiben ist (wie im Prototyp), sonst zurückhaltend grau."""
        S = gui_stil
        self.b_schreiben.configure(text=text, bg=S.GRUEN if schreibbar else "#e9edf3",
                                   fg="white" if schreibbar else S.HELLGRAU,
                                   activebackground="#14532d" if schreibbar else "#e9edf3",
                                   activeforeground="white" if schreibbar else S.HELLGRAU,
                                   cursor="hand2" if schreibbar else "arrow")

    def ort_gewaehlt(self, k):
        """„Musterdorf (76)“ -> „Musterdorf“; „✎ eintragen …“ -> Feld leeren und zum Tippen bereit."""
        wert = self.ort_vars[k].get()
        if wert == TAGEDITOR_ANDERER:
            self.ort_vars[k].set("")
            self.ort_boxen[k].focus_set()
            self.ort_info.configure(text="Neuen Wert eintippen, dann „Ort übernehmen“.", foreground=self.BLAU)
            return
        wert = re.sub(r"\s\([\d.]+\)$", "", wert)
        self.ort_vars[k].set("" if wert == "(leer)" else wert)

    def ort_werte(self):
        """Werte der Ortsfelder; None = „(verschieden)“ (jedes Foto behält seinen Wert)."""
        erg = {}
        for k, v in self.ort_vars.items():
            w = re.sub(r"\s\([\d.]+\)$", "", v.get().strip())
            if w == TAGEDITOR_ANDERER:
                w = ""
            erg[k] = None if w == TAGEDITOR_VERSCHIEDEN else ("" if w == "(leer)" else w)
        return erg

    def ort_setzen(self, auswahl=None, werte=None):
        auswahl = self.gewaehlt() if auswahl is None else auswahl
        if not auswahl:
            messagebox.showinfo(gui_einstellungen.TITEL, "Bitte zuerst Fotos markieren.", parent=self.fenster)
            return
        werte = werte or self.ort_werte()
        for p in auswahl:
            eigen = ft_tageditor.editor_ort(self.fotos[p], self.aenderung.get(p))
            ort = {k: (eigen.get(k, "") if werte.get(k) is None else werte[k]) for k in ft_tageditor.EDITOR_ORT_FELDER}
            ft_tageditor.editor_ort_setzen(self.fotos[p], self.aend(p), ort)
        self.geaendert()

    def verwerfen(self):
        if self.aenderung and messagebox.askyesno(gui_einstellungen.TITEL, f"Änderungen an {ft_zahlen.zahl(len(self.aenderung))} "
                                                         "Foto(s) verwerfen?", parent=self.fenster):
            self.aenderung = {}
            self.auswahl_geaendert()

    # ---------- Ordner-Angaben
    def oa_speichern(self):
        if not self.ordner:
            return
        try:
            ft_ordnerangaben.ordner_angaben_speichern(self.ordner, self.oa_vars["tags"].get(),
                                                     *(self.oa_vars[k].get() for k in ft_tageditor.EDITOR_ORT_FELDER))
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, f"Konnte nicht speichern: {e}", parent=self.fenster)
            return
        if self._knoten:
            self.baum.item(self._knoten, text=self.knoten_text(self.ordner, os.path.basename(self.ordner) or self.ordner))
        self.oa_laden()
        try:
            self.app.ordner_angaben_info_zeigen()
        except Exception:
            pass
        messagebox.showinfo(gui_einstellungen.TITEL, "Feste Tags & Ort gespeichert. Sie gelten für diesen Ordner und seine Unterordner "
                                   "bei den nächsten Läufen.\n\nIn die schon vorhandenen Fotos kommen sie mit „In alle "
                                   "Fotos …“.", parent=self.fenster)

    def oa_in_fotos(self, bestaetigt=False):
        tags = [t.strip() for t in self.oa_vars["tags"].get().split(",") if t.strip()]
        ort = {k: self.oa_vars[k].get().strip() for k in ft_tageditor.EDITOR_ORT_FELDER}
        if not tags and not any(ort.values()):
            messagebox.showinfo(gui_einstellungen.TITEL, "Keine festen Tags und kein Ort eingetragen.", parent=self.fenster)
            return
        ziel = self.sichtbare()
        ohne_gps = [p for p in ziel if not self.fotos[p]["gps"]]
        z = ft_zahlen.zahl
        if not bestaetigt and not messagebox.askyesno(
                gui_einstellungen.TITEL, f"Feste Tags: {', '.join(tags) or '–'}\nOrt: {', '.join(v for v in ort.values() if v) or '–'}"
                       f"\n\nFür alle {z(len(ziel))} angezeigten Fotos vormerken? Den Ort nur für die {z(len(ohne_gps))} "
                       "Fotos ohne GPS.\n\nGeschrieben wird erst mit „In ausgewählte Fotos schreiben“ – die Fotos "
                       "sind danach markiert.", parent=self.fenster):
            return
        for p in ziel:
            for t in tags:
                ft_tageditor.editor_tag_hinzufuegen(self.fotos[p], self.aend(p), t)
        if any(ort.values()) and ohne_gps:
            self.ort_setzen(ohne_gps, {k: (v or None) for k, v in ort.items()})
        self.auswahl = set(ziel)
        self.geaendert()

    # ---------- Schreiben
    def schreiben(self, alle=False, bestaetigt=False, danach_schliessen=False):
        pfade = [p for p in self.reihenfolge if p in self.aenderung and (alle or p in self.auswahl)]
        z = ft_zahlen.zahl
        if not pfade:
            rest = len(self.aenderung)
            messagebox.showinfo(gui_einstellungen.TITEL, "In den ausgewählten Fotos ist nichts geändert." +
                                (f"\n\nUngeschriebene Änderungen gibt es in {z(rest)} anderen Foto(s) (grün umrandet)."
                                 if rest else ""), parent=self.fenster)
            return False
        if self.app.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, "Es läuft gerade ein Lauf. Bitte warten Sie, bis er fertig ist.",
                                parent=self.fenster)
            return False
        # Schritt 137: nur prüfen, was das Schreiben braucht - ein ungültiger Bilderordner im Hauptfenster blockiert
        # den Tag-Editor (eigener Ordner) nicht mehr
        fehler = gui_einstellungen.uebernehme_einstellungen(self.app.werte(), pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, "Bitte korrigieren:\n\n- " + "\n- ".join(fehler), parent=self.fenster)
            return False
        if ft.SICHERUNG_ERSTELLEN and ft.SICHERUNG_ORDNER:
            sicherung = "mit Sicherung (rückgängig unter „Sicherungen“)"
        elif ft.SICHERUNG_ERSTELLEN:
            sicherung = "mit Sicherung als „…_original“-Datei neben jedem Foto (kein Sicherungsordner eingestellt)"
        else:
            sicherung = "OHNE Sicherung (unter „Sicherungen“ einschaltbar)"
        zeilen = [f"{os.path.relpath(p, self.ordner)}: {ft_tageditor.editor_aenderung_text(self.fotos[p], self.aenderung[p])}"
                  for p in pfade[:12]]
        if len(pfade) > 12:
            zeilen.append(f"… und {z(len(pfade) - 12)} weitere")
        if not bestaetigt and not messagebox.askyesno(
                gui_einstellungen.TITEL, f"{z(len(pfade))} {'Foto' if len(pfade) == 1 else 'Fotos'} schreiben – {sicherung}?\n\n"
                       + "\n".join(zeilen) + "\n\nDie Tags dieser Fotos gelten danach als Ihre eigenen (ein späterer "
                       "Lauf ersetzt sie nicht). digiKam: danach „Metadaten aus Dateien neu einlesen“.",
                parent=self.fenster):
            return False
        aend = {p: self.aenderung[p] for p in pfade}
        fotos, ordner = dict(self.fotos), self.ordner
        self._fertig, self._ergebnis = [], None
        self.fenster.withdraw()                                 # während des Schreibens nichts ändern
        if self.gross and self.gross.winfo_exists():
            self.gross.destroy()

        def arbeit():
            ok, fehler_, fertig = ft_tageditor.editor_schreiben(ordner, aend, fotos)
            self._fertig, self._ergebnis = fertig, (ok, fehler_)
            print(gui_texte.schreib_ergebnis("Änderungen", ok, fehler_))
            if ok:
                print("digiKam: bitte die Metadaten dieser Fotos aus den Dateien neu einlesen. Rückgängig unter "
                      "„Sicherungen“ (Lauf „Tag-Editor“).")

        def nachher():
            for p in self._fertig:
                self.aenderung.pop(p, None)
            if danach_schliessen and not self.aenderung:
                self.zerstoeren()
                return
            try:
                self.fenster.deiconify()
                gui_dialoge.fenster_im_arbeitsbereich(self.fenster)       # Nachtrag 3: nicht hinter der Taskleiste
                self.fenster.lift()
                self.neu_laden(auswahl_behalten=True)
                if self._ergebnis:
                    ok, fehler_ = self._ergebnis
                    messagebox.showinfo(gui_einstellungen.TITEL, f"{z(ok)} Foto(s) geschrieben" + (f", {z(fehler_)} Fehler (siehe "
                                        "Ausgabe im Hauptfenster)" if fehler_ else "") + ".\n\ndigiKam: „Metadaten aus "
                                        "Dateien neu einlesen“, sonst zeigt es noch den alten Stand.",
                                        parent=self.fenster)
            except tk.TclError:
                pass
        self.app.tageditor_aufgabe(arbeit, "Tag-Editor: in Fotos schreiben", nach_ende=nachher)
        # Schritt 171/175: Hauptfenster mit dem Fortschritt nach vorne - die Seite „Tag-Editor“ (von dort wird der Editor
        # meist geöffnet) hat keine Ausgabe, dann „Fotos taggen“ (Fortschritt, Protokoll und Stoppen)
        gui_dialoge.hauptfenster_zeigen(self.app, "taggen")
        return True

    # ---------- Schließen
    def offene_fragen(self, beim="Fenster"):
        """Ungeschriebene Änderungen? 'schreiben', 'verwerfen' oder None (abbrechen). Ohne Änderungen 'verwerfen'."""
        if not self.aenderung:
            return "verwerfen"
        wer = "den Tag-Editor" if beim == "Fenster" else "Fotiqueta"
        gui_dialoge.fenster_nach_vorne(self.fenster)        # Schritt 180: auch aus minimiert
        return gui_dialoge.waehle_knopf(self.fenster, f"In {ft_zahlen.zahl(len(self.aenderung))} Foto(s) gibt es Änderungen, die "
                                          f"noch NICHT in die Fotos geschrieben sind.\n\n„Jetzt schreiben“ schreibt sie "
                                          f"(mit Sicherung, wenn eingeschaltet) und schließt danach {wer}. „Verwerfen“ "
                                          "schließt – die Änderungen gehen verloren.",
                            [("Jetzt schreiben", "schreiben"), ("Verwerfen", "verwerfen"), ("Abbrechen", None)],
                            kopf="Änderungen noch nicht geschrieben", kopf_farbe=self.BLAU, symbol="question",
                            fokus=0, gefahr=(1,))

    def schliessen(self):
        wahl = self.offene_fragen("Fenster")
        if wahl == "schreiben":
            self.schreiben(alle=True, bestaetigt=True, danach_schliessen=True)
        elif wahl == "verwerfen":
            self.zerstoeren()

    def zerstoeren(self):
        self.geschlossen = True
        self.thumb_gen += 1
        self.lese_nr += 1                                      # laufendes Einlesen abbrechen
        try:
            if self.gross and self.gross.winfo_exists():
                self.gross.destroy()
            self.fenster.destroy()
        except tk.TclError:
            pass
        gui_dialoge.hauptfenster_zeigen(self.app)               # Schritt 171: nach dem Schließen vorne
