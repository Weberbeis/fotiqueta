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
import time
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_ordnerangaben                # Ordner-Angaben: feste Tags + Ort je Ordner (Schritt 114)
import ft_tageditor                    # Tag-Editor: Tags, Beschreibung, Ort vieler Fotos bearbeiten (Schritt 129)
import ft_bibliotheken                 # Schutzliste im Tag-Editor (Schritt 140)
import ft_inhalt                       # Schritt 237: Hauptkategorien in der Sprache der Tags
import ft_sprache                      # Schritt 214: Anzeigetexte aus sprachen\<kürzel>\tageditor.json
import ft_alben                        # Schritt 329: Alben und Unteralben
import ft_verzeichnis                  # Schritt 333: Inhaltsverzeichnis des Ordners (HTML)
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
import gui_alben                       # Schritt 329: Fenster „Alben“ (Album/Name als Tag)
import gui_uebersicht                  # Schritt 333: Dateigröße lesbar (groesse_text)


def _te_text(*pfad, **werte):
    """Schritt 214 (Regel 8): Anzeigetext aus sprachen\\<sprache>\\tageditor.json."""
    return ft_sprache.text("tageditor", *pfad, **werte)


TAGEDITOR_ANDERER = _te_text("anderer")          # letzter Eintrag der Ortslisten (Nutzerwunsch: sonst tippt man nie)


TAGEDITOR_VERSCHIEDEN = _te_text("verschieden")


TAGEDITOR_LEER = _te_text("leer")


TAGEDITOR_ORT_NAMEN = {k: _te_text("ort_namen", k) for k in ("ort", "bundesland", "land")}


# Schritt 214: „Wert (Anzahl)“ der Ortslisten - Anzahl mit Tausenderzeichen jeder Sprache (Punkt, Komma, Leerzeichen)
TAGEDITOR_ANZAHL_ZUSATZ = re.compile(r"\s\([\d.,\s\u00a0\u202f]+\)$")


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
    e = ttk.Combobox(d, textvariable=v, width=46, values=list(vorschlaege)[:200], style="Eingabe.TCombobox")
    e.pack(padx=12, fill="x")
    tageditor_vorschlaege_binden(e, vorschlaege)
    erg = {"w": None}

    def ok(_=None):
        erg["w"] = v.get().strip()
        d.destroy()
    k = ttk.Frame(d)
    k.pack(pady=10)
    ttk.Button(k, text=ft_sprache.text("allgemein", "ok"), command=ok).pack(side="left", padx=4)
    ttk.Button(k, text=ft_sprache.text("allgemein", "abbrechen"), command=d.destroy).pack(side="left")
    e.bind("<Return>", ok)
    d.bind("<Escape>", lambda _: d.destroy())
    gui_dialoge.fenster_mittig(d, eltern)
    d.deiconify()
    e.focus_set()
    e.select_range(0, "end")
    try:
        gui_dialoge.dialog_vorne_halten(d, eltern)  # externe Prüfung 15.12.2026: Schritt-145-Schutz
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
    GROESSEN = ((_te_text("groessen", "klein"), 120), (_te_text("groessen", "mittel"), 180),
                (_te_text("groessen", "gross"), 240))
    # Schritt 152: Farben der neuen Oberfläche (Logo-Blau, Grau aus gui_stil)
    BLAU, GRUEN, ROT, GRAU = gui_stil.AKZENT, gui_stil.GRUEN, gui_stil.ROT, gui_stil.GRAU     # Designregel 9

    def __init__(self, app, ordner, auswahl=None, nur=False):
        self.app = app
        # Schritt 233: Fotos, die nach dem ersten Einlesen ausgewählt sein sollen (Knopf „Tag-Editor“ in „Problemfotos“)
        self.vorauswahl = {os.path.normcase(os.path.normpath(p)) for p in (auswahl or ())}
        self.nur_fotos, self._nur_start = set(), set(self.vorauswahl) if nur else set()     # Schritt 446: nur diese zeigen
        self.start = os.path.normpath(ordner)
        self.ordner = None
        self.fotos, self.aenderung, self.reihenfolge = {}, {}, []
        self.auswahl, self.anker, self.tag_filter = set(), None, None
        self.alben_fenster = None                                 # Schritt 329
        self.verzeichnis_arbeit = None                            # Schritt 333: Inhaltsverzeichnis wird geschrieben
        self.kachel_pos, self.kachel_items, self.gefaerbt, self.bilder = {}, {}, {}, {}
        # Schritt 505: Vorschaubilder nur um den sichtbaren Teil (vorschau_auffrischen)
        self._kachel_liste, self._vorschau_halten, self._vorschau_kaputt, self._vorschau_nach = [], set(), set(), None
        self.thumb_q, self.lese_q, self.zaehl_q = queue.Queue(), queue.Queue(), queue.Queue()
        self.thumb_gen = self.lese_nr = 0
        self._thumb_lock, self._thumb_warte = threading.Lock(), None          # Schritt 321: ein Lader beim Einlesen
        self.liest = self.geschlossen = False
        self.gross = self.zug = None
        self.spalten, self.hierarchie, self.vokabular = 1, {}, []
        self._knoten, self._vorschau_bild, self._fertig, self._ergebnis = None, None, [], None
        self.fenster = top = tk.Toplevel(app.root)
        top.withdraw()                                           # erst mittig setzen, dann zeigen
        top.title(_te_text("titel"))
        top.protocol("WM_DELETE_WINDOW", self.schliessen)
        k = ft_tageditor.editor_einstellung("kachel", 180)
        self.kgr = tk.IntVar(value=k if k in [w for _, w in self.GROESSEN] else 180)
        self.mit_unter = tk.BooleanVar(value=bool(ft_tageditor.editor_einstellung("mit_unterordnern", False)))
        self.baue()
        f = max(1.0, top.winfo_fpixels("1i") / 96)
        b = min(int(1500 * f), top.winfo_screenwidth() - 60)
        h = min(int(900 * f), top.winfo_screenheight() - 100)
        gui_dialoge.ueber_hauptfenster(top, app.root, b, h)        # Schritt 309: genau über dem Hauptfenster
        top.deiconify()
        self.baum_fuellen()
        top.after(80, self.abholen)

    # ---------- Aufbau
    def umbruch_rechts(self, breite):
        self.vorschau_text.configure(wraplength=max(200, min(440, breite - 24)))
        for label in (self.ort_zeile, self.ort_info):
            label.configure(wraplength=max(200, min(420, breite - 44)))

    def baue(self):
        top = self.fenster
        S = gui_stil
        S.karten_stil(top)                                       # Schritt 152: Design des Programms (Nutzer)
        self.namen_schrift = tkfont.Font(top, family="Segoe UI", size=9)      # Dateinamen unter den Kacheln
        # Kopf wie im Hauptfenster: Logo + „Tag-Editor“ (Nutzer 27.11.2026), voller Pfad (Nutzer: „Wo bin ich?“)
        self.kopf, pz, knoepfe = S.fenster_kopf(top, _te_text("titel"), gui_system.symbol_pfad())
        tk.Label(pz, text=_te_text("ordner_label"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(side="left")
        self.pfad_label = tk.Label(pz, text=self.start, font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE, anchor="w")
        self.pfad_label.pack(side="left", padx=6, fill="x", expand=True)
        S.Knopf(knoepfe, _te_text("schliessen"), self.schliessen).pack(side="right", padx=(6, 0))
        S.Knopf(knoepfe, _te_text("anderer_ordner", "text"), self.wurzel_waehlen,
                hinweis=_te_text("anderer_ordner", "hinweis")).pack(side="right")
        S.Knopf(knoepfe, _te_text("explorer"), lambda: gui_system.oeffne(self.ordner or self.start),
                hinweis=_te_text("explorer_hinweis")).pack(side="right", padx=6)
        # Schritt 333: Inhaltsverzeichnis des Ordners - im Kopf, weil es den ganzen Ordner betrifft (nicht die Auswahl)
        S.Knopf(knoepfe, _te_text("verzeichnis", "text"), self.verzeichnis_erstellen,
                hinweis=_te_text("verzeichnis", "hinweis")).pack(side="right")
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
        g = ttk.LabelFrame(links, text=_te_text("rahmen_ordner"), style="Gruppe.TLabelframe", padding=4)
        g.pack(fill="both", expand=True)
        self.ordner_bild = S.ordner_symbol()
        # Schritt 303: rechts die Zahl der Fotos je Ordner (samt Unterordnern) - nach dem Zählen mit Unterordnern
        self.baum = ttk.Treeview(g, show="tree", selectmode="browse", style="Ordner.Treeview", columns=("anzahl",))
        # Breite für höchstens „999.999“ Fotos je Ordner (Nutzer 11.12.2026: mehr braucht es nicht) - gemessen
        _zb = tkfont.Font(top, family=gui_stil.SCHRIFT, size=10).measure(ft_zahlen.zahl(999999)) + gui_stil.px(12)
        self.baum.column("anzahl", width=_zb, minwidth=_zb, anchor="e", stretch=False)
        # Nachtrag (Nutzer-Bild: Ordnernamen neben der Zahl abgeschnitten): Namensspalte so breit wie vorher der Baum
        self.baum.column("#0", width=gui_stil.px(220), minwidth=gui_stil.px(120), stretch=True)
        self.baum.tag_configure("anzahl", foreground=gui_stil.GRAU)
        sb = ttk.Scrollbar(g, orient="vertical", command=self.baum.yview, style="Duenn.Vertical.TScrollbar")
        self.baum.configure(yscrollcommand=gui_stil.rollbalken_bei_bedarf(sb, vor=self.baum))   # Schritt 399
        # Schritt 356: unter dem Baum erklären, was die farbigen Punkte heißen
        S.ordner_punkte_legende(g).pack(side="bottom", fill="x", pady=(S.px(6), 0))
        self.baum.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.baum.bind("<<TreeviewOpen>>", lambda e: self.unter_einfuegen(self.baum.focus()))
        self.baum.bind("<<TreeviewSelect>>", self.ordner_gewaehlt)
        # Schritt 342 (Nutzer 13.12.2026: „Ordner-Angaben aus dem Tag-Editor entfernen und nur mehr anzeigen, was
        # eingetragen ist – dafür einen Button“): bearbeitet wird nur noch im Fenster „Ordner-Angaben“; hier steht, was
        # für den gewählten Ordner gilt (eigene und geerbte Angaben), darunter der Knopf dorthin
        oa = ttk.LabelFrame(links, text=_te_text("rahmen_oa"), style="Gruppe.TLabelframe", padding=4)
        gui_dialoge.Hinweis(oa, gui_texte.FESTE_TAGS_HINWEIS)
        oa.pack(fill="x", pady=(6, 0))
        self.oa_anzeige = tk.Frame(oa, bg=gui_stil.KARTE)
        self.oa_anzeige.pack(fill="x", padx=2)
        b = ttk.Button(oa, text=_te_text("oa_anzeige", "knopf", "text"), command=self.oa_bearbeiten)
        b.pack(anchor="w", padx=2, pady=(6, 2))
        gui_dialoge.Hinweis(b, _te_text("oa_anzeige", "knopf", "hinweis"))
        self.b_oa_bearbeiten = b

        # --- Mitte: Kacheln
        kopf = ttk.Frame(mitte)
        kopf.pack(fill="x")
        ttk.Checkbutton(kopf, text=_te_text("mit_unter"), variable=self.mit_unter, command=self.unter_umschalten).pack(
            side="left")
        # Schritt 558: Bildgröße oben rechts, Markieren in eigener Zeile (wie „Gesichter zuordnen“) - alles in einer Zeile war
        # in der Startgröße zu breit, „Klein“ und „Mittel“ waren abgeschnitten
        markieren = ttk.Frame(mitte)
        markieren.pack(fill="x", pady=(2, 0))
        ttk.Button(markieren, text=_te_text("alle_markieren"), command=self.alle).pack(side="left", padx=(0, 6))
        ttk.Button(markieren, text=_te_text("auswahl_aufheben"), command=self.keine).pack(side="left")
        self.kopf_zeilen = (kopf, markieren)                      # für Tests: nichts abgeschnitten
        for text, wert in reversed(self.GROESSEN):
            ttk.Radiobutton(kopf, text=text, value=wert, variable=self.kgr, command=self.groesse_gewaehlt).pack(
                side="right", padx=(4, 0))
        # dritte Zeile: Filter links, Anzahl rechts (in der ersten Zeile wurde „4 Fotos“ abgeschnitten)
        zeile2 = ttk.Frame(mitte)
        zeile2.pack(fill="x", pady=(2, 0))
        # Schritt 301: während des Einlesens rechts „Einlesen abbrechen“ (die Fotos erscheinen schon paketweise)
        self.b_lese_abbrechen = gui_stil.Knopf(zeile2, _te_text("lese_abbrechen"), self.lesen_abbrechen, art="leise",
                                               grund=gui_stil.KARTE)
        self.status = ttk.Label(zeile2, text="", foreground=self.GRAU)
        self.status.pack(side="right")
        # Schritt 353 (Nutzer 13.12.2026: „das Einlesen sollte etwas Feedback geben – was jetzt passiert und wie lange
        # man noch warten muss“): schmaler Balken neben dem Stand, auch wenn schon Kacheln die Mitte füllen
        self.lese_balken_kopf = ttk.Progressbar(zeile2, length=gui_stil.px(150), mode="determinate")
        self.filter_info = ttk.Label(zeile2, text="", foreground=self.BLAU)
        self.filter_info.pack(side="left", fill="x")
        rahmen = ttk.Frame(mitte)
        rahmen.pack(fill="both", expand=True, pady=(2, 0))
        self.cv = tk.Canvas(rahmen, bg="white", highlightthickness=0)
        sb2 = ttk.Scrollbar(rahmen, orient="vertical", command=self.cv.yview, style="Duenn.Vertical.TScrollbar")
        self.sb_kacheln = sb2                    # Schritt 346: bei leerer Fläche ausgeblendet (kacheln_zeichnen)
        # Schritt 505: beim Rollen die Vorschaubilder um den sichtbaren Teil laden und weit entfernte freigeben
        self.cv.configure(yscrollcommand=lambda a, b: (sb2.set(a, b), self.vorschau_spaeter()))
        sb2.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        self.cv.bind("<Configure>", self._breite_geaendert)
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(gui_stil.rad_schritte(e), "units"))
        self.cv.bind("<ButtonPress-1>", self.maus_runter)
        self.cv.bind("<B1-Motion>", self.maus_zieht)
        self.cv.bind("<ButtonRelease-1>", self.maus_hoch)
        self.cv.bind("<Double-Button-1>", self.doppelklick)
        self.l_tasten = ttk.Label(mitte, text=_te_text("tasten_mitte"), foreground=gui_stil.GRAU, justify="left")
        self.l_tasten.pack(fill="x")                              # Schritt 558: bricht um statt abgeschnitten zu werden
        self.l_tasten.bind("<Configure>", lambda e: self.l_tasten.configure(wraplength=max(200, e.width)))

        # --- rechts: Vorschau, Tags, Beschreibung, Ort, Schreiben
        unten = ttk.Frame(rechts)
        unten.pack(side="bottom", fill="x", pady=(8, 0))
        self.rechts_rahmen, self.unten_leiste = rechts, unten          # Schritt 169: Vorschau passt sich der Höhe an
        rechts.bind("<Configure>", lambda e: e.widget is rechts and self.fenster.after_idle(self._rechts_groesse),
                    add="+")
        self.b_schreiben = tk.Button(unten, text=_te_text("schreiben", "text", anzahl=0), font=("Segoe UI", 10, "bold"),
                                     relief="flat", bd=0, command=self.schreiben, padx=16, pady=7)
        # feste Breite für den LÄNGSTEN Text („… (9.999)“): die rechte Spalte ist genau so breit, dass „Verwerfen |
        # In ausgewählte Fotos schreiben (N)“ immer passt (Nutzer 27.11.2026: „Startbreite rechts genau so“) und
        # springt nicht, wenn die Zahl wächst
        _sf = tkfont.Font(top, family="Segoe UI", size=10, weight="bold")
        self.b_schreiben.configure(width=-(-_sf.measure(_te_text("schreiben", "text", anzahl=9999)) // _sf.measure("0")))
        self.b_schreiben.pack(side="right")
        gui_dialoge.Hinweis(self.b_schreiben, _te_text("schreiben", "hinweis"))
        # kurze Beschriftungen (Nutzer 27.11.2026): die rechte Spalte bleibt schmal, nichts wird abgeschnitten
        self.b_verwerfen = ttk.Button(unten, text=_te_text("verwerfen", "text"), command=self.verwerfen)
        self.b_verwerfen.pack(side="right", padx=6)
        gui_dialoge.Hinweis(self.b_verwerfen, _te_text("verwerfen", "hinweis"))
        self.offen_info = ttk.Label(unten, text="", foreground=self.BLAU)
        self.offen_info.pack(side="left")
        self.vorschau = ttk.Label(rechts, anchor="center", cursor="hand2")
        self.vorschau.pack(fill="x")
        self.vorschau.bind("<Double-1>", lambda e: len(self.auswahl) == 1 and self.gross_zeigen(next(iter(self.auswahl))))
        gui_dialoge.Hinweis(self.vorschau, _te_text("vorschau_hinweis"))
        self.vorschau_text = ttk.Label(rechts, text="", foreground=self.GRAU, wraplength=440, justify="left")
        self.vorschau_text.pack(fill="x")

        tg = ttk.LabelFrame(rechts, text=_te_text("rahmen_tags"), style="Gruppe.TLabelframe", padding=4)
        self.tags_rahmen = tg                 # gepackt erst unten: bei wenig Höhe schrumpfen die Tags, nicht der Ort
        # Schritt 298 (Nutzer 11.12.2026: „Mir gefällt das Design im Video“): Tags als Chips statt Tabelle - dunkel =
        # in allen markierten Fotos, hell mit „2/3“ = nur in einigen, × entfernt, Klick markiert (für „Ersetzen …“)
        self.legende = ttk.Label(tg, text="", foreground=gui_stil.GRAU, font=(gui_stil.SCHRIFT, 8))
        self.legende.pack(side="bottom", anchor="w", pady=(4, 0))
        tz = ttk.Frame(tg)
        tz.pack(side="bottom", fill="x", pady=(4, 0))
        nz = ttk.Frame(tg)
        nz.pack(side="bottom", fill="x", pady=(6, 0))
        # Nutzer 11.12.2026: Stift direkt vor dem Eingabefeld, Feld hellblau wie die Beschreibung (sonst „geht es
        # komplett unter, hier etwas eingeben zu können“)
        tk.Label(nz, text="✎ " + _te_text("tag_label"), font=(gui_stil.SCHRIFT, 9), fg=gui_stil.AKZENT_DUNKEL,
                 bg=str(ttk.Style().lookup("TFrame", "background")) or gui_stil.KARTE).pack(side="left")   # Stift wie überall
        self.neu_var = tk.StringVar()
        self.neu_box = ttk.Combobox(nz, textvariable=self.neu_var, style="Eingabe.TCombobox")
        self.neu_box.einfuege_trenner = ", "    # Schritt 439: kopierte Liste (je Zeile ein Tag) wird zu einzelnen Tags
        self.neu_box.pack(side="left", fill="x", expand=True, padx=4)
        tageditor_vorschlaege_binden(self.neu_box, lambda: self.vokabular)
        self.neu_box.bind("<Return>", lambda ev: self.tag_hinzufuegen())
        gui_dialoge.Hinweis(self.neu_box, _te_text("neu_hinweis"))
        ttk.Button(nz, text=_te_text("hinzufuegen"), command=self.tag_hinzufuegen, style="Primaer.TButton").pack(
            side="left")
        ttk.Button(tz, text=_te_text("ersetzen"), command=self.tag_ersetzen).pack(side="left")
        b = ttk.Button(tz, text=_te_text("mit_tag", "text"), command=self.fotos_mit_tag)
        self.b_mit_tag = b
        b.pack(side="left", padx=4)
        gui_dialoge.Hinweis(b, _te_text("mit_tag", "hinweis"))
        b = ttk.Button(tz, text=_te_text("alben_knopf", "text"), command=self.alben_oeffnen)       # Schritt 329
        b.pack(side="left")
        gui_dialoge.Hinweis(b, _te_text("alben_knopf", "hinweis"))
        # Nutzer 27.11.2026: gewählte Tags stehen gleich im Feld „Tag:“ - „Hinzufügen“ ergänzt sie in allen markierten
        # Fotos, ein im Feld verbesserter Text ist die Vorgabe für „Ersetzen …“
        # Nachtrag (Nutzer 11.12.2026: „Tags in einen sichtbaren Rahmen setzen? … die Beschreibung geht unter“):
        # Tags und Beschreibung je in einem deutlich sichtbaren Rahmen (gleiche Randfarbe wie die Knöpfe)
        self.chips_rahmen = chips_rahmen = tk.Frame(tg, bg="white", highlightthickness=1, highlightbackground=gui_stil.KNOPF_RAND,
                                padx=gui_stil.px(6), pady=gui_stil.px(6))
        chips_rahmen.pack(fill="both", expand=True)
        self.tag_chips = gui_stil.TagChips(chips_rahmen, bei_auswahl=self.tag_ins_feld,
                                           bei_entfernen=self.chips_entfernen,
                                           bei_doppelklick=lambda _s: self.fotos_mit_tag(),
                                           bei_rechtsklick=self.tag_rechtsklick, min_zeilen=3, grund="white")
        self.tag_chips.pack(fill="both", expand=True)
        gui_dialoge.Hinweis(self.tag_chips.cv, _te_text("tagliste_hinweis"))

        # Nachtrag 3 (Nutzer 11.12.2026: Stift mit „hier ändern“ in der Zeile der Überschrift, kleiner): eigene
        # Überschrift aus zwei Teilen - „Beschreibung“ wie die anderen Rahmen, daneben klein „✎ hier ändern“
        kopf = tk.Frame(rechts, bg=gui_stil.KARTE)
        tk.Label(kopf, text=_te_text("rahmen_beschr"), font=(gui_stil.SCHRIFT, 10, "bold"), fg=gui_stil.AKZENT_DUNKEL,
                 bg=gui_stil.KARTE).pack(side="left")          # wie „Gruppe.TLabelframe.Label“ (gui_stil)
        self.beschr_hinweis = tk.Label(kopf, text="✎ " + _te_text("beschr_bearbeiten"), font=(gui_stil.SCHRIFT, 8),
                                       fg=gui_stil.AKZENT, bg=gui_stil.KARTE, cursor="hand2")
        bg = ttk.LabelFrame(rechts, labelwidget=kopf, style="Gruppe.TLabelframe", padding=4)
        self.beschr_hinweis.bind("<Button-1>", self.beschreibung_bearbeiten)
        # width klein: ohne Angabe fordert ein Text-Feld 80 Zeichen an - die rechte Spalte war dadurch viel zu breit
        # (Nutzer 27.11.2026, maximiert); das Feld dehnt sich mit der Spalte (fill="x")
        # Schritt 303, Nachtrag (Nutzer 11.12.2026: „die Beschreibung ist auch sehr blass … es geht genau um diese
        # Inhalte“): größer und in voller Textfarbe wie die Chips - 11 pt statt 9 pt
        # Nachtrag 2 („ich sehe keinen Unterschied“): hellblau hinterlegt mit blauem Rand und halbfett - die Beschreibung
        # steht damit gleichwertig neben den blauen Chips
        self.beschr = tk.Text(bg, height=3, width=30, wrap="word", font=(gui_stil.SCHRIFT + " Semibold", 11),
                              relief="flat", highlightthickness=2, fg=gui_stil.TEXT, bg=gui_stil.AKZENT_HELL,
                              insertbackground=gui_stil.TEXT, spacing2=3, highlightbackground=gui_stil.EINGABE_RAND,
                              highlightcolor=gui_stil.AKZENT, padx=10, pady=8)
        self.beschr.bind("<KeyRelease>", self.beschreibung_geaendert)
        # beim Darüberfahren blauer Rand und Textzeiger (Nutzer: Hinweis, dass man schreiben kann)
        self.beschr.bind("<Enter>", lambda e: self.beschr.configure(highlightbackground=gui_stil.AKZENT), add="+")
        self.beschr.bind("<Leave>", lambda e: self.beschr.configure(highlightbackground=gui_stil.EINGABE_RAND), add="+")
        self.beschr.configure(cursor="xterm")
        # Schritt 298 (Nutzer 11.12.2026: der graue Hinweis „geht etwas unter“): bei mehreren/keinem Foto statt des
        # gesperrten Feldes ein blauer Info-Kasten mit klarer Handlung
        self.beschr_kasten = gui_stil.info_kasten(bg, "")
        self.beschr_kasten.pack(fill="x")

        og = ttk.LabelFrame(rechts, text=_te_text("rahmen_ort"), style="Gruppe.TLabelframe", padding=4)
        self.ort_rahmen = og
        # Schritt 298: Ort als eine Zeile wie im Vorstellungsvideo; die drei Felder erst mit „Ort ändern …“
        self.ort_zeile = ttk.Label(og, text="", foreground=gui_stil.AKZENT_DUNKEL, font=(gui_stil.SCHRIFT, 10, "bold"),
                                   wraplength=420, justify="left")
        self.ort_zeile.pack(anchor="w")
        self.ort_info = ttk.Label(og, text="", foreground=self.GRAU, wraplength=420, justify="left")
        # Schritt 558: bei schmaler Spalte (Anzeige 100 %) früher umbrechen, sonst fehlte das Zeilenende
        rechts.bind("<Configure>", lambda e: e.widget is rechts and self.umbruch_rechts(e.width), add="+")
        self.ort_info.pack(anchor="w")
        self.ort_aendern_knopf = ttk.Button(og, text=_te_text("ort_aendern"), command=self.ort_felder_umschalten)
        self.ort_aendern_knopf.pack(anchor="w", pady=(4, 0))
        self.ort_felder = ttk.Frame(og)
        self.ort_vars = {k: tk.StringVar() for k in ft_tageditor.EDITOR_ORT_FELDER}
        self.ort_boxen = {}
        for z, k in enumerate(ft_tageditor.EDITOR_ORT_FELDER):    # untereinander, volle Breite (Nutzer)
            ttk.Label(self.ort_felder, text=_te_text("feld", name=TAGEDITOR_ORT_NAMEN[k])).grid(
                row=z, column=0, sticky="w", padx=(0, 4), pady=2)
            cb = ttk.Combobox(self.ort_felder, textvariable=self.ort_vars[k], style="Eingabe.TCombobox")
            cb.grid(row=z, column=1, sticky="ew", pady=2)
            cb.bind("<<ComboboxSelected>>", lambda e, k=k: self.ort_gewaehlt(k))
            self.ort_boxen[k] = cb
        self.ort_felder.columnconfigure(1, weight=1)
        b = ttk.Button(self.ort_felder, text=_te_text("ort_uebernehmen", "text"), command=self.ort_setzen)
        b.grid(row=3, column=0, columnspan=2, sticky="w", pady=(2, 0))
        gui_dialoge.Hinweis(b, _te_text("ort_uebernehmen", "hinweis"))
        # Schritt 285, Nachtrag (Nutzer 07.12.2026: Ort auf „Kirchham am Inn“ geändert, „Schreiben“ meldete „nichts
        # geändert“ - „Ort übernehmen“ war nicht gedrückt): der Knopf wird blau, solange ein geänderter Ort noch nicht
        # übernommen ist; „Schreiben“ übernimmt ihn selbst
        self.ort_knopf = b
        for v in self.ort_vars.values():
            v.trace_add("write", lambda *a: self._ort_knopf_zeigen())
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
        neu = filedialog.askdirectory(title=_te_text("ordner_waehlen"), initialdir=self.start,
                                      parent=self.fenster)
        if not neu or not self.verwerfen_fragen():
            return
        self.aenderung = {}
        self._knoten = None
        self.start = os.path.normpath(neu)
        self.baum.delete(*self.baum.get_children())
        self.baum_fuellen()

    def zeige_ordner(self, ordner, auswahl=None, nur=False):
        """Schritt 235 (Code-Prüfung): ein schon offener Tag-Editor übernimmt Ordner und Auswahl (Knopf „Tag-Editor“
        im Fenster „Problemfotos“). Sind alle gewünschten Fotos schon eingelesen, wird nur die Auswahl gesetzt; sonst
        wird – nach der Rückfrage zu ungeschriebenen Änderungen – der Ordner gewechselt. False = abgelehnt."""
        vor = {os.path.normcase(os.path.normpath(p)) for p in (auswahl or ())}
        da = {os.path.normcase(os.path.normpath(p)): p for p in self.fotos}
        if vor and not self.liest and vor <= set(da):
            self.auswahl = {da[k] for k in vor}
            if nur or getattr(self, "nur_fotos", None):                            # Schritt 446
                self.nur_fotos = vor if nur else set()
                self.tag_filter = None
                self.nur_hinweis_zeigen()
                self.kacheln_zeichnen()
            self.auswahl_geaendert()
            return True
        if not self.verwerfen_fragen():
            return False
        self.aenderung = {}
        self._knoten = None
        self.start = os.path.normpath(ordner)
        self.vorauswahl, self._nur_start = vor, set(vor) if nur else set()
        self.baum.delete(*self.baum.get_children())
        self.baum_fuellen()
        return True

    def ordner_ansteuern(self, pfad):
        """Schritt 366: einen Unterordner im Baum aufklappen und wählen (nach dem Wiederöffnen)."""
        try:
            ziel = os.path.normcase(os.path.abspath(pfad))
            knoten = next((k for k, p in self.pfad_von.items() if os.path.normcase(p) == os.path.normcase(self.start)),
                          None)
            while knoten is not None:
                p = os.path.normcase(os.path.abspath(self.pfad_von[knoten]))
                if p == ziel:
                    self.baum.see(knoten)
                    self.baum.selection_set(knoten)
                    self.baum.focus(knoten)
                    return True
                if not ft_ordnerangaben.ordner_angaben_liegt_unter(ziel, p):     # Schritt 375: auch „F:\\“
                    return False
                self.unter_einfuegen(knoten)
                self.baum.item(knoten, open=True)
                knoten = next((k for k in self.baum.get_children(knoten) if k in self.pfad_von and (
                    ft_ordnerangaben.ordner_angaben_liegt_unter(ziel, os.path.normcase(os.path.abspath(self.pfad_von[k]))))),
                    None)
        except (tk.TclError, AttributeError):
            pass
        return False

    def baum_fuellen(self):
        bild = self.knoten_bild(self.start)
        wurzel = self.baum.insert("", "end", text=self.knoten_text(self.start, os.path.basename(self.start) or
                                                                   self.start), open=True,
                                  **({"image": bild} if bild else {}))
        self.pfad_von = {wurzel: self.start}
        self.unter_einfuegen(wurzel)
        self.baum.selection_set(wurzel)
        self.baum.focus(wurzel)
        self.alle_zaehlen()

    def alle_zaehlen(self):
        """Schritt 303, Nachtrag (Nutzer-Bild 11.12.2026: Zahl erst nach dem Anklicken, „Bilder 3“): beim Öffnen im
        Hintergrund ALLE Ordner unter dem obersten zählen (ohne ExifTool, schnell) - die Zahlen stehen gleich im Baum,
        immer samt Unterordnern."""
        start = self.start
        self.zaehl_nr = getattr(self, "zaehl_nr", 0) + 1
        nr = self.zaehl_nr

        def arbeit():
            try:
                pfade = ft_tageditor.editor_dateien(start, True,
                                                    abbruch=lambda: self.geschlossen or nr != self.zaehl_nr)
                self.zaehl_q.put((nr, ft_tageditor.editor_anzahl_je_ordner(pfade, start)))
            except Exception:
                pass
        threading.Thread(target=arbeit, daemon=True).start()

    @staticmethod
    def knoten_text(pfad, name):
        return name

    @staticmethod
    def knoten_bild(pfad):
        """Schritt 352 (Nutzer 13.12.2026: „die Punkte neben dem Ordnernamen farblich anpassen, dass es zum Status
        passt“): Ordner mit eigenen Ordner-Angaben bekommen einen Punkt - grün: stehen in allen Fotos, gelb: fehlen
        noch in Fotos, grau: noch nicht geprüft. Schritt 355: gleiches Bild im Fenster „Ordner-Angaben“
        (`gui_stil.ordner_symbol_stand`)."""
        return gui_stil.ordner_symbol_stand(pfad)

    def knoten_bilder_setzen(self):
        for k, p in getattr(self, "pfad_von", {}).items():
            bild = self.knoten_bild(p)
            if bild:
                try:
                    self.baum.item(k, image=bild)
                except tk.TclError:
                    pass

    def oa_stand_merken(self, betroffen):
        """Schritt 352: nach dem Einlesen - wenn ALLE Fotos des Ordners samt Unterordnern angezeigt sind - je Ordner mit
        eigenen Ordner-Angaben merken, ob in allen seinen Fotos schon alles steht (sonst bleibt der Stand ungeprüft).
        Schritt 355: gemerkt in ft_ordnerangaben (gilt auch für das Fenster „Ordner-Angaben“)."""
        basis = os.path.normcase(os.path.abspath(self.ordner))
        gezaehlt = getattr(self, "ordner_anzahl", {}).get(basis)
        # Schritt 425 (Code-Durchsicht): es zählen nur Fotos DIESES Ordners, ganz gelesen. Beim Wechsel in einen Ordner mit
        # weniger Fotos standen noch die des vorigen da - der neue Ordner galt ungelesen als erledigt (gelbes „!“ weg)
        fotos = [p for p in self.reihenfolge
                 if ft_ordnerangaben.ordner_angaben_liegt_unter(os.path.normcase(os.path.abspath(p)), basis)]
        ganz = self.tag_filter is None and not getattr(self, "_lese_abgebrochen", False) and (
            len(fotos) >= gezaehlt if gezaehlt else (self.mit_unter.get() or not self.hat_unterordner(self.ordner)))
        if ganz and fotos:
            vorher = ft_ordnerangaben.ordner_angaben_staende()
            ft_ordnerangaben.ordner_angaben_stand_merken(self.ordner, fotos, betroffen)
            self.app_ordnerbaum_auffrischen()
            if vorher != ft_ordnerangaben.ordner_angaben_staende():        # Schritt 425: auch Unterordner
                f = getattr(self.app, "workflow_stand_pruefen", None)      # Schritt 402: „!“ in der Seitenleiste
                if f:
                    f()

    def app_ordnerbaum_auffrischen(self):
        """Schritt 355: Punkte im Baum des Fensters „Ordner-Angaben“ nachziehen, wenn es offen ist."""
        f = getattr(self.app, "ordner_angaben_baum_auffrischen", None)
        if f:
            try:
                f()
            except (tk.TclError, AttributeError):
                pass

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
                            if os.path.isdir(os.path.join(self.pfad_von[knoten], n))
                            and not n.startswith((".", "_", "$RECYCLE", "System Volume Information"))),
                           key=str.lower)
        except OSError:
            namen = []
        for n in namen:
            p = os.path.join(self.pfad_von[knoten], n)
            bild = self.knoten_bild(p)
            k = self.baum.insert(knoten, "end", text=self.knoten_text(p, n), values=(self.anzahl_text(p),),
                                 **({"image": bild} if bild else {}))
            self.pfad_von[k] = p
            try:
                if any(os.path.isdir(os.path.join(p, x)) for x in os.listdir(p)):
                    self.baum.insert(k, "end", text="…")
            except OSError:
                pass

    def anzahl_text(self, pfad):
        """Schritt 303: „1.234“ für den Ordnerbaum, wenn der Ordner gezählt ist (sonst leer)."""
        n = getattr(self, "ordner_anzahl", {}).get(os.path.normcase(os.path.abspath(pfad)))
        return ft_zahlen.zahl(n) if n else ""

    def anzahlen_setzen(self, zahlen):
        """Schritt 303 (Nutzer 11.12.2026: „Wie viele gesamt und wie viele in welchen Ordnern?“): Fotos je Ordner
        (samt Unterordnern) rechts im Baum zeigen."""
        self.ordner_anzahl = dict(zahlen)
        if not self.reihenfolge and self.unter_hinweis_noetig():   # Schritt 346: Hinweis jetzt mit Zahl
            self.kacheln_zeichnen()
        for k, p in getattr(self, "pfad_von", {}).items():
            try:
                self.baum.set(k, "anzahl", self.anzahl_text(p))
            except tk.TclError:
                pass

    def verwerfen_fragen(self):
        """Ungeschriebene Änderungen nicht still mitnehmen (externe Analyse). True = weiter (verwerfen)."""
        if not self.aenderung:
            return True
        return messagebox.askyesno(gui_einstellungen.TITEL, _te_text("verwerfen_weiter", anzahl=len(self.aenderung)),
                                   parent=self.fenster)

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
        self.fenster.title(_te_text("titel_ordner", ordner=self.ordner))
        self.fotos, self.reihenfolge = {}, []          # Schritt 425: die des vorigen Ordners sagen nichts über diesen
        self.oa_laden()
        self.auswahl, self.tag_filter = set(), None
        self.nur_fotos, self._nur_start = getattr(self, "_nur_start", set()), set()     # Schritt 446: gilt nur für diesen Aufruf
        if any(os.path.normcase(os.path.dirname(p)) != os.path.normcase(self.ordner) for p in self.nur_fotos):
            self.mit_unter.set(True)                   # liegen in Unterordnern (Einstellung selbst bleibt)
        self.nur_hinweis_zeigen()
        self.thumb_gen += 1                            # Schritt 200: laufendes Laden der alten Vorschaubilder beenden
        self.bilder.clear()                            # … und sie freigeben (vorher wuchs der Speicher je Ordner)
        self._vorschau_kaputt = set()                  # Schritt 505: im neuen Ordner neu versuchen
        self.neu_laden()

    def oa_laden(self):
        """Schritt 342: was für den gewählten Ordner gilt - feste Tags und Alben als Chips (eigene blau, geerbte weiß
        umrandet „von „Ordner““), Ort als Zeile; nichts eingetragen: ein grauer Satz. Nur Anzeige."""
        S = gui_stil
        try:
            for w in self.oa_anzeige.winfo_children():
                w.destroy()
        except (AttributeError, tk.TclError):
            return
        if not self.ordner:
            return
        ft_ordnerangaben.ordner_angaben_cache_leeren()
        w = ft_ordnerangaben.ordner_angaben_fuer_foto(os.path.join(self.ordner, "x.jpg"))
        eigen = os.path.normcase(os.path.abspath(self.ordner))

        def von(quelle):
            return "" if not quelle or os.path.normcase(os.path.abspath(quelle)) == eigen else os.path.basename(quelle)

        herkunft = []                    # Ordner, von denen geerbt wird (für die Zeile darunter)

        def chip(text, quelle, schl):
            # Nutzer-Bild 13.12.2026 („sieht nicht sauber aus“): im schmalen Rahmen ohne „von „Ordner““ im Chip (wurde
            # abgeschnitten) - geerbte nur umrandet, woher steht einmal klein darunter
            o = von(quelle)
            if o and o not in herkunft:
                herkunft.append(o)
            return {"schl": schl, "text": text, "art": "geerbt" if o else "voll"}
        zeilen = []
        if w.get("tags"):
            zeilen.append(("tags", [chip(t, w.get("quelle_tags"), f"t{i}") for i, t in enumerate(w["tags"])]))
        if w.get("alben"):
            zeilen.append(("alben", [chip(ft_alben.album_anzeige_lang(n), q, f"a{i}")
                                     for i, (n, q) in enumerate(zip(w["alben"], w.get("quelle_alben", [])))]))
        ort = ft_ordnerangaben.ordner_angaben_ort_text(w) if ft_ordnerangaben.ordner_angaben_ort(w) else ""
        z = 0
        for k, eintraege in zeilen:
            tk.Label(self.oa_anzeige, text=_te_text("oa_anzeige", k), font=(S.SCHRIFT, 9), fg=S.TEXT,
                     bg=S.KARTE).grid(row=z, column=0, sticky="nw", padx=(2, 6), pady=(S.px(7), 0))
            c = gui_stil.TagChips(self.oa_anzeige, waehlbar=False, min_zeilen=1, max_zeilen=None, grund=S.KARTE)
            c.zeige(eintraege)
            c.grid(row=z, column=1, sticky="ew", pady=(0, 2))
            z += 1
        if ort:
            tk.Label(self.oa_anzeige, text=_te_text("oa_anzeige", "ort"), font=(S.SCHRIFT, 9), fg=S.TEXT,
                     bg=S.KARTE).grid(row=z, column=0, sticky="nw", padx=(2, 6), pady=(2, 0))
            o = von(w.get("quelle_ort"))
            tk.Label(self.oa_anzeige, text=ort + (_te_text("oa_anzeige", "geerbt", ordner=o) if o else ""),
                     font=(S.SCHRIFT, 9), fg=S.AKZENT_DUNKEL, bg=S.KARTE, justify="left", anchor="w",
                     wraplength=S.px(260)).grid(row=z, column=1, sticky="w", pady=(2, 0))
            z += 1
        if herkunft and zeilen:
            tk.Label(self.oa_anzeige, text=_te_text("oa_anzeige", "umrandet", ordner=", ".join(
                _te_text("oa_anzeige", "ordner_name", ordner=o) for o in herkunft)), font=(S.SCHRIFT, 8), fg=S.GRAU,
                bg=S.KARTE, justify="left", anchor="w", wraplength=S.px(260)).grid(row=z, column=0, columnspan=2,
                                                                                   sticky="w", padx=2, pady=(0, 2))
            z += 1
        if self.fotos and not self.liest:
            wirksam = ft_tageditor.editor_oa_wirksam(self.sichtbare(), self.ordner,
                                                     ft_ordnerangaben.ordner_angaben_lesen(self.ordner))
            betroffen = ft_tageditor.editor_oa_betroffen(self.fotos, self.aenderung, wirksam)
            # Schritt 352: Punkte im Ordnerbaum. Schritt 425: gemerkt wird, was in den Dateien steht - nur Vorgemerktes
            # (noch nicht geschrieben) machte den Ordner sonst zu früh „erledigt“
            self.oa_stand_merken(ft_tageditor.editor_oa_betroffen(self.fotos, {}, wirksam) if self.aenderung
                                 else betroffen)
        self.knoten_bilder_setzen()
        if z and self.fotos and not self.liest:
            # Schritt 351 (Nutzer 13.12.2026: „das widerspricht sich jetzt aber – oder?“): Soll (Ordner-Angaben) und Ist
            # (die angezeigten Fotos) unterscheiden - sagen, ob die Angaben schon in den Fotos stehen
            fehlt = len(betroffen)
            tk.Label(self.oa_anzeige, text=_te_text("oa_anzeige", "fehlt", anzahl=fehlt, gesamt=ft_zahlen.zahl(len(wirksam)))
                     if fehlt else _te_text("oa_anzeige", "drin"), font=(S.SCHRIFT, 8, "bold"),
                     fg=S.TEXT if fehlt else S.GRUEN, bg=S.GELB_HELL if fehlt else S.GRUEN_HELL, justify="left",
                     anchor="w", wraplength=S.px(270), padx=S.px(6), pady=S.px(3)).grid(
                row=z, column=0, columnspan=2, sticky="ew", padx=2, pady=(2, 2))
            z += 1
        if not z:
            tk.Label(self.oa_anzeige, text=_te_text("oa_anzeige", "keine"), font=(S.SCHRIFT, 9), fg=S.GRAU,
                     bg=S.KARTE, justify="left", wraplength=S.px(280)).grid(row=0, column=0, columnspan=2, sticky="w")
        self.oa_anzeige.columnconfigure(1, weight=1)

    def oa_bearbeiten(self):
        """Fenster „Ordner-Angaben“ für den gewählten Ordner öffnen (Schritt 342)."""
        # Schritt 345: danach zurück hierher. Schritt 366: dieses Fenster schließt dafür (nur EIN Fenster bearbeitet) -
        # gemerkt werden oberster und gewählter Ordner, damit es beim selben Ordner wieder aufgeht
        self.app.ordner_angaben_oeffnen(ordner=self.ordner, zurueck=(self.start, self.ordner))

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
        self._vorauswahl_jetzt, self.vorauswahl = getattr(self, "vorauswahl", set()), set()
        self.fotos, self.reihenfolge = {}, []
        self.auswahl = set()
        self.status.configure(text=_te_text("lese"))
        # Schritt 301 (Nutzer 11.12.2026: „ich warte und warte“ - es fehlt das Zeichen, dass gearbeitet wird): erst
        # zählen, dann in Paketen lesen; in der Mitte Zahl, Balken und „Einlesen abbrechen“
        self._lese_abgebrochen = False
        self.b_lese_abbrechen.pack(side="right", padx=(8, 0), before=self.status)
        self.lese_balken_kopf.pack(side="right", padx=(8, 0), before=self.status)
        self.status.configure(foreground=gui_stil.TEXT)
        self._lese_start = None
        self.lese_anzeige(_te_text("lese_zaehlen", anzahl=ft_zahlen.zahl(0)), None)
        self.kacheln_zeichnen()
        self.rechts_aktualisieren()
        ab = lambda: self.geschlossen or nr != self.lese_nr
        nur = set(getattr(self, "nur_fotos", ()))

        def arbeit():
            try:
                pfade = ft_tageditor.editor_dateien(ordner, unter, abbruch=ab,
                                                    fortschritt=lambda k: self.lese_q.put((nr, ("zaehlt", k))))
                if nur:                                   # Schritt 446: die gesuchten Fotos zuerst lesen und zeigen
                    pfade.sort(key=lambda p: os.path.normcase(os.path.normpath(p)) not in nur)
                self.lese_q.put((nr, ("gezaehlt", pfade)))
            except Exception as e:
                self.lese_q.put((nr, e))
        threading.Thread(target=arbeit, daemon=True).start()

    # Schritt 301: ab so vielen Fotos mit Unterordnern erst fragen (Nutzer: ganzes Archiv dauerte ohne Rückmeldung)
    TAGEDITOR_FRAGE_AB = 2000

    def gezaehlt(self, pfade):
        """Fotos sind gezählt: bei sehr vielen (nur mit Unterordnern) fragen, dann in Paketen lesen."""
        nr, n = self.lese_nr, len(pfade)
        if n > self.TAGEDITOR_FRAGE_AB and self.mit_unter.get():
            kurz = os.path.basename(self.ordner.rstrip("\\/")) or self.ordner
            if not gui_dialoge.rueckfrage(self.fenster, _te_text("viele_kopf", anzahl=ft_zahlen.zahl(n)),
                                          [("ordner", (kurz, self.ordner)), ("text", _te_text("viele_text"))],
                                          _te_text("viele_ja"), _te_text("viele_nein")):
                # nur die Fotos direkt in diesem Ordner. Schritt 321 (Code-Prüfung): ungeschriebene Änderungen werden
                # wie beim Abwählen von „mit Unterordnern“ erst nach Rückfrage verworfen - will man sie behalten, wird
                # das Einlesen beendet (vorher blieb „Fotos werden gelesen“ stehen und es geschah nichts mehr)
                if self.aenderung and not self.verwerfen_fragen():
                    self.lesen_abbrechen()
                    return
                self.aenderung = {}
                self.mit_unter.set(False)
                ft_tageditor.editor_einstellung_setzen("mit_unterordnern", False)
                self.neu_laden()
                return
            if nr != self.lese_nr:                        # inzwischen ein anderer Ordner gewählt
                return
        self.lese_anzeige(_te_text("lese_stand", anzahl=ft_zahlen.zahl(0), gesamt=ft_zahlen.zahl(n)), (0, n))
        self._lese_start = time.monotonic()               # Schritt 353: für „noch ~ 19 s“
        ab = lambda: self.geschlossen or nr != self.lese_nr

        def arbeit():
            try:
                erg = ft_tageditor.editor_lies_dateien(
                    pfade, abbruch=ab, fortschritt=lambda k, g, teil: self.lese_q.put((nr, ("stand", k, g, teil))))
            except Exception as e:
                erg = e
            self.lese_q.put((nr, erg))
        threading.Thread(target=arbeit, daemon=True).start()

    def lese_anzeige(self, text, stand):
        """Schritt 301: Anzeige in der Mitte, solange gelesen wird - Text, Balken (None = läuft ohne Zahl), Hinweis,
        dass das Programm arbeitet, und „Einlesen abbrechen“. Wird in kacheln_zeichnen auf den Canvas gesetzt."""
        if not getattr(self, "lese_rahmen", None):
            S = gui_stil
            r = self.lese_rahmen = tk.Frame(self.cv, bg="white")
            tk.Label(r, text=_te_text("werden_gelesen"), font=(S.SCHRIFT, 12, "bold"), fg=S.AKZENT_DUNKEL,
                     bg="white").pack(pady=(0, S.px(6)))
            self.lese_zahl = tk.Label(r, text="", font=(S.SCHRIFT, 11), fg=S.TEXT, bg="white")
            self.lese_zahl.pack()
            self.lese_balken = ttk.Progressbar(r, length=S.px(360), mode="determinate")
            self.lese_balken.pack(pady=S.px(8))
            tk.Label(r, text=_te_text("lese_hinweis"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg="white",
                     wraplength=S.px(420), justify="center").pack()
            S.Knopf(r, _te_text("lese_abbrechen"), self.lesen_abbrechen).pack(pady=(S.px(10), 0))
        self.lese_zahl.configure(text=text)
        self.status.configure(text=text)
        for balken in (self.lese_balken, self.lese_balken_kopf):
            if stand is None:
                if str(balken.cget("mode")) != "indeterminate":
                    balken.configure(mode="indeterminate")
                    balken.start(15)
            else:
                if str(balken.cget("mode")) != "determinate":
                    balken.stop()
                    balken.configure(mode="determinate")
                balken.configure(maximum=max(stand[1], 1), value=stand[0])

    def lese_stand_text(self, k, g):
        """Schritt 353: „Tags werden gelesen: 120 von 580 Fotos · noch ~ 19 s“ - die Restzeit erst, wenn die Schätzung
        trägt (ab 3 s Lesezeit; das erste kleine Paket enthält den Start von ExifTool)."""
        z = ft_zahlen.zahl
        stand = _te_text("lese_stand", anzahl=z(k), gesamt=z(g))
        start = getattr(self, "_lese_start", None)
        if start is None or not 0 < k < g:
            return stand
        vergangen = time.monotonic() - start
        if vergangen < 3:
            return stand
        rest = vergangen / k * (g - k)
        return _te_text("lese_rest", stand=stand, zeit=gui_texte.zeit_text(max(1, rest)))

    def lese_kopf_aus(self, gelesen=None):
        """Schritt 353: Balken oben weg, Stand wieder grau; nach dem Lesen kurz „580 Fotos – eingelesen in 12 s“."""
        try:
            self.lese_balken_kopf.stop()
            self.lese_balken_kopf.pack_forget()
            self.status.configure(foreground=self.GRAU)
        except (AttributeError, tk.TclError):
            return
        start = getattr(self, "_lese_start", None)
        if gelesen and start is not None:
            self.status.configure(text=_te_text("lese_fertig", fotos=_te_text("anzahl_fotos", anzahl=gelesen),
                                                zeit=gui_texte.zeit_text(max(1, time.monotonic() - start))))
        self._lese_start = None

    def lesen_abbrechen(self):
        """Schritt 301: laufendes Zählen/Einlesen beenden (ExifTool wird beendet); die Mitte sagt, was jetzt geht."""
        self.lese_nr += 1
        self.liest = False
        self._lese_abgebrochen = True
        try:
            self.lese_balken.stop()
        except (AttributeError, tk.TclError):
            pass
        self.status.configure(text=_te_text("anzahl_fotos", anzahl=len(self.reihenfolge)) if self.reihenfolge else "")
        self.b_lese_abbrechen.pack_forget()
        self.lese_kopf_aus()
        self.lese_rahmen_entfernen()
        # Schritt 321 (Code-Prüfung): Vorschläge aus den schon gelesenen Fotos (sonst galten die des vorigen Ordners)
        self.hierarchie = ft_tageditor.editor_hierarchie(self.fotos)
        self.vokabular_bauen()
        self.kacheln_zeichnen()
        self.rechts_aktualisieren()

    @staticmethod
    def natur_schluessel(rel):
        """natürliche Reihenfolge wie im Explorer („Thunfisch-2“ vor „Thunfisch-10“)."""
        # Schritt 493 (Code-Prüfung): nach der Stelle entscheiden, nicht mit isdigit() - „²“ gilt dort als Ziffer, int("²")
        # bricht aber ab (Datei „3²4.jpg“: das Einlesen blieb stehen)
        return [int(t) if i % 2 else t for i, t in enumerate(re.split(r"(\d+)", rel.lower()))]

    def teil_eingelesen(self, teil):
        """Schritt 301 (Nutzer 11.12.2026: „es war einfach noch keine Ansicht verfügbar, nur laden“): die Fotos eines
        gelesenen Pakets gleich zeigen - hinten angehängt, ohne die vorhandenen Kacheln neu zu zeichnen. Am Ende
        sortiert eingelesen() alles in die natürliche Reihenfolge."""
        neu = sorted((p for p in teil if p not in self.fotos),
                     key=lambda p: self.natur_schluessel(os.path.relpath(p, self.ordner)))
        self.fotos.update(teil)
        self.reihenfolge.extend(neu)
        if self.alben_fenster:                           # Schritt 350: Auswahlliste „Album“ füllt sich beim Einlesen
            try:
                self.alben_fenster.aktualisieren()
            except tk.TclError:
                self.alben_fenster = None
        neu = [p for p in neu if self.in_auswahl_nur(p)]         # Schritt 446
        if neu and getattr(self, "nur_fotos", None):             # … gleich markieren, nicht erst am Ende des Lesens
            self.auswahl |= set(neu)
            self.rechts_aktualisieren()
        if self.tag_filter is not None or not neu:
            return
        if not self.kachel_pos:                          # erste Fotos: Lese-Anzeige in der Mitte weg, Kacheln her
            self.kacheln_zeichnen()
        else:
            self.kacheln_anhaengen(neu)

    def kacheln_anhaengen(self, neu):
        """Kacheln hinten anfügen (gleiche Größe und Spalten wie kacheln_zeichnen), Vorschaubilder nachladen."""
        cv, K, sp = self.cv, self.kgr.get(), self.spalten
        kw, kh = max(K, 90) + 16, K + 46
        for p in neu:
            self._kachel_malen(p, len(self.kachel_pos), K, kw, kh, sp)
        reihen = (len(self.kachel_pos) + sp - 1) // sp
        breite = max(1, cv.winfo_width() - 10)
        cv.configure(scrollregion=(0, 0, breite, max(reihen * kh + 10, cv.winfo_height())))
        self.vorschau_auffrischen()                     # Schritt 505: nur um den sichtbaren Teil

    def vorschau_spaeter(self):
        """Schritt 505: nach dem Rollen (gebündelt) die Vorschaubilder auffrischen."""
        if getattr(self, "_vorschau_nach", None) is None and not self.geschlossen:
            try:
                self._vorschau_nach = self.fenster.after(80, self.vorschau_auffrischen)
            except (tk.TclError, AttributeError):
                self._vorschau_nach = None

    def vorschau_auffrischen(self):
        """Schritt 505: Tk hängt unter Windows ab ~4.500 angezeigten Bildern (Absturz mit 14.183 Fotos). Daher nur die
        Vorschaubilder um den sichtbaren Teil laden (gui_stil.kachel_bereich) und weiter entfernte freigeben - beim
        Zurückrollen werden sie neu geladen. Sichtbare zuerst, dann darunter, dann darüber."""
        self._vorschau_nach = None
        if self.geschlossen or Image is None:
            return
        liste, K = self._kachel_liste, self.kgr.get()
        kh, sp, n = K + 46, max(1, getattr(self, "spalten", 1)), len(liste)        # wie kacheln_zeichnen
        sa, sb = gui_stil.kachel_bereich(self.cv, kh, sp, n, 0)
        la, lb = gui_stil.kachel_bereich(self.cv, kh, sp, n, gui_stil.VORSCHAU_SCHIRME_LADEN)
        ha, hb = gui_stil.kachel_bereich(self.cv, kh, sp, n, gui_stil.VORSCHAU_SCHIRME_HALTEN)
        halten = set(liste[ha:hb])
        for schl in [k for k in self.bilder if k[1] != K or k[0] not in halten]:
            it = self.kachel_items.get(schl[0]) if schl[1] == K else None
            if it:
                try:
                    self.cv.itemconfigure(it[1], image="")        # erst die Anzeige lösen, dann freigeben
                except tk.TclError:
                    pass
            del self.bilder[schl]
        self._vorschau_halten = halten
        kaputt = self._vorschau_kaputt
        fehlen = [p for p in liste[sa:sb] + liste[sb:lb] + liste[la:sa][::-1]
                  if (p, K) not in self.bilder and p not in kaputt]
        if fehlen:
            self._thumbs_dazu(fehlen, K)

    def _thumbs_dazu(self, pfade, K):
        """Schritt 321 (Code-Prüfung): Vorschaubilder über EINEN Lader nachladen - vorher startete jedes Paket einen
        eigenen (bei 17.502 Fotos rund 70 gleichzeitig, OneDrive lud parallel). Schritt 505: die Liste ist jeweils die
        vollständige aktuelle Wunschliste (sichtbarer Teil zuerst) und ersetzt die vorige."""
        gen = self.thumb_gen
        if not hasattr(self, "_thumb_lock"):
            self._thumb_lock, self._thumb_warte = threading.Lock(), None
        with self._thumb_lock:
            w = self._thumb_warte
            if w is not None and w["laeuft"] and w["gen"] == gen and w["K"] == K:
                w["liste"].clear()                       # Schritt 505: neue Wunschliste statt anhängen
                w["liste"].extend(pfade)                 # der laufende Lader nimmt sie mit
                return
            w = self._thumb_warte = {"gen": gen, "K": K, "liste": collections.deque(pfade), "laeuft": True}
        threading.Thread(target=self._thumbs_warte_laden, args=(w,), daemon=True).start()

    def _thumbs_warte_laden(self, w):
        while True:
            with self._thumb_lock:
                if not w["liste"] or w["gen"] != self.thumb_gen or self.geschlossen:
                    w["laeuft"] = False
                    return
                p = w["liste"].popleft()
            if p not in getattr(self, "_vorschau_halten", (p,)):   # Schritt 505: inzwischen weggerollt
                continue
            self._thumbs_laden([p], w["K"], w["gen"])

    def lese_rahmen_entfernen(self):
        """Schritt 318: die Lese-Anzeige ist ein Fenster auf dem Canvas - nach dem Lesen wieder weg, damit auf dem
        Canvas nur Kacheln (Zeichenelemente) stehen. Beim nächsten Lesen baut lese_anzeige sie neu."""
        r = getattr(self, "lese_rahmen", None)
        if r is not None:
            try:
                self.lese_balken.stop()
                r.destroy()
            except (AttributeError, tk.TclError):
                pass
            self.lese_rahmen = None

    def eingelesen(self, erg):
        self.liest = False
        self.b_lese_abbrechen.pack_forget()
        waehrend = set(self.auswahl)                     # Schritt 301: schon während des Lesens markierte Fotos
        try:
            self.lese_balken.stop()
        except (AttributeError, tk.TclError):
            pass
        if isinstance(erg, Exception):
            self.status.configure(text="")
            if not isinstance(erg, ft.ExifToolAbgebrochen):
                messagebox.showerror(gui_einstellungen.TITEL, _te_text("lesefehler", fehler=erg), parent=self.fenster)
            erg = {}
        self.fotos = erg
        # natürliche Reihenfolge wie im Explorer („Thunfisch-2“ vor „Thunfisch-10“)
        self.reihenfolge = sorted(erg, key=lambda p: self.natur_schluessel(os.path.relpath(p, self.ordner)))
        vor = getattr(self, "_vorauswahl_jetzt", set())
        self.auswahl = {p for p in erg if p in self._auswahl_nach_laden or p in waehrend
                        or os.path.normcase(os.path.normpath(p)) in vor}
        self._vorauswahl_jetzt = set()
        self.aenderung = {p: a for p, a in self.aenderung.items() if p in erg}
        self.hierarchie = ft_tageditor.editor_hierarchie(erg)
        self.vokabular_bauen()
        self.status.configure(text=_te_text("anzahl_fotos", anzahl=len(self.reihenfolge)))
        self.lese_kopf_aus(gelesen=len(self.reihenfolge))   # Schritt 353
        self.lese_rahmen_entfernen()
        self.kacheln_zeichnen()
        self.rechts_aktualisieren()
        self.oa_laden()                                   # Schritt 351: „steht schon in den Fotos?“ neu bewerten
        self.alben_hinweis_zeigen()                       # Schritt 354: „Fotos markieren – dann …“
        if self.alben_fenster:                            # Schritt 340: Fenster „Alben“ schon offen (von der Seite)
            try:
                self.alben_fenster.aktualisieren()
            except tk.TclError:
                self.alben_fenster = None

    def vokabular_bauen(self):
        """Vorschläge: Tags dieses Ordners (häufigste zuerst), dann Vokabular (Synonym-Ziele, Hauptkategorien)."""
        zaehl, schreib = collections.Counter(), {}
        for i in self.fotos.values():
            for t in i["tags"]:
                zaehl[t.lower()] += 1
                schreib.setdefault(t.lower(), t)
        erg = [schreib[k] for k, _ in zaehl.most_common()]
        try:
            weitere = sorted(set(ft.synonyme().values()) | set(ft_inhalt.hauptkategorien()), key=str.lower)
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
            self._abholen_jetzt()
        finally:
            # Schritt 493 (Code-Prüfung): immer wieder anmelden - ein Fehler in einem der Schritte (z. B. ein nicht
            # darstellbares Vorschaubild) ließ das Fenster sonst für immer bei „Lese …“ stehen
            try:
                self.fenster.after(60 if getattr(self, "_abgeholt", 0) else 120, self.abholen)
            except tk.TclError:
                pass

    def _abholen_jetzt(self):
        self._abgeholt = 0
        try:
            while True:
                nr, erg = self.lese_q.get_nowait()
                if nr != self.lese_nr:
                    continue
                if isinstance(erg, tuple):                # Schritt 301: Zwischenstände des Zählens/Einlesens
                    z = ft_zahlen.zahl
                    if erg[0] == "zaehlt":
                        self.lese_anzeige(_te_text("lese_zaehlen", anzahl=z(erg[1])), None)
                    elif erg[0] == "stand":
                        self.lese_anzeige(self.lese_stand_text(erg[1], erg[2]), erg[1:3])
                        self.teil_eingelesen(erg[3])
                    elif erg[0] == "gezaehlt":
                        self.gezaehlt(erg[1])
                    continue
                self.eingelesen(erg)
        except queue.Empty:
            pass
        try:                                             # Schritt 303: Zahlen je Ordner (Hintergrund-Zählung)
            while True:
                nr, zahlen = self.zaehl_q.get_nowait()
                if nr == getattr(self, "zaehl_nr", 0):
                    self.anzahlen_setzen(zahlen)
        except queue.Empty:
            pass
        n = 0
        while n < 60:
            try:
                p, K, gen, im = self.thumb_q.get_nowait()
            except queue.Empty:
                break
            n += 1
            self._abgeholt = n
            if gen != self.thumb_gen or K != self.kgr.get() or p not in getattr(self, "_vorschau_halten", (p,)):
                continue                                 # Schritt 505: inzwischen weggerollt oder andere Größe
            ph = ImageTk.PhotoImage(im)
            self.bilder[(p, K)] = ph
            if K == self.kgr.get() and p in self.kachel_items:
                self.cv.itemconfigure(self.kachel_items[p][1], image=ph)

    # ---------- Kacheln (EIN Canvas wie im Fenster „Gesichter“ – Widgets je Foto wurden ab ~800 Fotos träge)
    def sichtbare(self):
        return [p for p in self.reihenfolge if self.in_auswahl_nur(p)
                and (self.tag_filter is None or self.hat_tag(p, self.tag_filter))]

    def in_auswahl_nur(self, p):
        """Schritt 446 (Nutzer 17.12.2026: „Ich möchte den Tag-Editor mit den beiden Fotos“): zeigt der Tag-Editor gerade nur
        bestimmte Fotos (Knopf in „Ordner prüfen“), gehört p dazu?"""
        nur = getattr(self, "nur_fotos", None)
        return not nur or os.path.normcase(os.path.normpath(p)) in nur

    def nur_hinweis_zeigen(self):
        n = len(getattr(self, "nur_fotos", ()))
        try:
            self.filter_info.configure(text=_te_text("filter_nur", anzahl=n) if n else "")
        except (AttributeError, tk.TclError):
            pass

    def _breite_geaendert(self, e):
        """Externe Prüfung 15.12.2026: beim Ziehen am Fensterrand erst zeichnen, wenn die Breite kurz stehen bleibt -
        vorher wurde bei jedem Pixel alles neu gezeichnet und ein neuer Lade-Thread gestartet."""
        if e.width == getattr(self, "_cv_breite", 0):
            return
        alt = getattr(self, "_zeichnen_spaeter", None)
        if alt:
            try:
                self.fenster.after_cancel(alt)
            except tk.TclError:
                pass
        self._zeichnen_spaeter = self.fenster.after(120, self._zeichnen_jetzt)

    def _zeichnen_jetzt(self):
        self._zeichnen_spaeter = None
        if not self.geschlossen:
            self.kacheln_zeichnen()

    def groesse_gewaehlt(self):
        ft_tageditor.editor_einstellung_setzen("kachel", self.kgr.get())
        # externe Prüfung 15.12.2026: Vorschaubilder der anderen Größen freigeben (vorher blieben alle im Speicher)
        K = self.kgr.get()
        self.bilder = {k: v for k, v in self.bilder.items() if k[1] == K}
        self.kacheln_zeichnen()

    def kacheln_zeichnen(self):
        cv = self.cv
        cv.delete("all")
        alt = getattr(self, "_unter_rahmen", None)            # Hinweis „mit Unterordnern“ vom letzten Zeichnen
        if alt is not None:
            try:
                alt.destroy()
            except tk.TclError:
                pass
            self._unter_rahmen = None
        self._cv_breite = cv.winfo_width()
        K = self.kgr.get()
        kw, kh = max(K, 90) + 16, K + 46
        breite = max(1, cv.winfo_width() - 10)
        self.spalten = sp = max(1, breite // kw)
        self.kachel_pos, self.kachel_items, self.gefaerbt = {}, {}, {}
        sicht = self.sichtbare()
        # Schritt 346 (Nutzer 13.12.2026): ohne Fotos kein (voller grauer) Rollbalken - nur bei leerer Fläche, damit die
        # Breite beim Rollen nicht hin und her springt
        sb = getattr(self, "sb_kacheln", None)
        if sb is not None:
            if not sicht and sb.winfo_manager():
                sb.pack_forget()
            elif sicht and not sb.winfo_manager():
                sb.pack(side="right", fill="y", before=cv)
        self._kachel_liste = []                                  # Schritt 505: Reihenfolge für vorschau_auffrischen
        for n, p in enumerate(sicht):
            self._kachel_malen(p, n, K, kw, kh, sp)
        reihen = (len(sicht) + sp - 1) // sp
        cv.configure(scrollregion=(0, 0, breite, max(reihen * kh + 10, cv.winfo_height())))
        if not sicht and self.liest and getattr(self, "lese_rahmen", None):
            cv.create_window(max(breite // 2, 150), 40, window=self.lese_rahmen, anchor="n")     # Schritt 301
        elif not sicht and self.unter_hinweis_noetig():
            # Nutzer 13.12.2026 („Es verwirrt, wenn hier gar nichts erscheint, wenn die Unterordner deaktiviert sind –
            # die Option muss man erst mal finden“): leerer Ordner mit Fotos in Unterordnern -> sagen und Knopf
            n = getattr(self, "ordner_anzahl", {}).get(os.path.normcase(os.path.abspath(self.ordner or ".")))
            rahmen = self._unter_rahmen = tk.Frame(cv, bg="white")
            tk.Label(rahmen, text=_te_text("unter_hinweis", "mit_zahl", anzahl=n) if n else _te_text("unter_hinweis", "text"),
                     fg="#666", bg="white", font=("Segoe UI", 11), justify="center",
                     wraplength=max(breite - 60, 200)).pack()
            ttk.Button(rahmen, text=_te_text("unter_hinweis", "knopf"), style="Primaer.TButton",
                       command=self.unter_einschalten).pack(pady=(10, 0))
            cv.create_window(max(breite // 2, 150), 50, window=rahmen, anchor="n")
        elif not sicht:
            cv.create_text(max(breite // 2, 150), 60, fill="#888", font=("Segoe UI", 11), width=max(breite - 40, 200),
                           justify="center", text=_te_text("lese_abgebrochen") if getattr(self, "_lese_abgebrochen", False)
                           else (_te_text("werden_gelesen") if self.liest else _te_text("keine_fotos")))
        self.farben()
        # Vorschaubilder im Hintergrund nachladen (alte Ladung bricht ab) - Schritt 505: nur um den sichtbaren Teil
        self.thumb_gen += 1
        self.vorschau_auffrischen()

    def _kachel_malen(self, p, n, K, kw, kh, sp):
        """Eine Kachel an Stelle n zeichnen. True = Vorschaubild fehlt noch."""
        cv = self.cv
        x, y = 6 + (n % sp) * kw, 6 + (n // sp) * kh
        r = cv.create_rectangle(x, y, x + kw - 6, y + kh - 6, outline=gui_stil.RAND, fill="white")
        bild = self.bilder.get((p, K))
        i = cv.create_image(x + (kw - 6) // 2, y + 4 + K // 2, **({"image": bild} if bild else {}))
        # Name auf die Kachelbreite gekürzt (vorher liefen lange Namen ineinander – Nutzer: „unleserlich“)
        cv.create_text(x + (kw - 6) // 2, y + K + 9, text=self.kurz_px(os.path.relpath(p, self.ordner), kw - 16),
                       fill="#444", font=self.namen_schrift, anchor="n")
        m = cv.create_text(x + 12, y + 11, text="", fill=self.GRUEN, font=("Segoe UI", 10, "bold"))
        self.kachel_items[p] = (r, i, m)
        self.kachel_pos[p] = (x, y, x + kw - 6, y + kh - 6)
        self._kachel_liste.append(p)                             # Schritt 505
        return not bild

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
                self._vorschau_kaputt.add(p)             # Schritt 505: nicht bei jedem Rollen erneut versuchen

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
        neu_zeichnen = self.tag_filter is not None or bool(getattr(self, "nur_fotos", None))
        self.auswahl, self.tag_filter, self.nur_fotos = set(), None, set()
        self.filter_info.configure(text="")
        if neu_zeichnen:
            self.kacheln_zeichnen()
        self.auswahl_geaendert()

    def auswahl_geaendert(self):
        self.farben()
        self.rechts_aktualisieren()
        if getattr(self, "alben_bei_markierung", False):          # Schritt 354: erstes Markieren -> Fenster „Alben“
            if self.auswahl:
                self.alben_bei_markierung = False
                if self.tag_filter is None:
                    self.filter_info.configure(text="")
                self.fenster.after_idle(self.alben_oeffnen)
            else:
                self.alben_hinweis_zeigen()
        if self.alben_fenster:                                   # Schritt 329: Zahlen im Fenster „Alben“
            try:
                self.alben_fenster.zeige_stand()
            except tk.TclError:
                self.alben_fenster = None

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
        self.gross.title(_te_text("gross_titel", name=os.path.relpath(p, self.ordner)))
        self._gross_mass = None
        self.gross_laden()
        gui_dialoge.werkzeug_vorne(self.gross)                 # Schritt 543: wie bei „Gesichter zuordnen“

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
            self.gross_bild.configure(image="", text=_te_text("nicht_lesbar", fehler=e), foreground="#e8e8e8")
        f = self.fotos[p]
        ort = ft_tageditor.editor_ort(f, self.aenderung.get(p))
        self.gross_text.configure(text=os.path.relpath(p, self.ordner) + "\n"
                                  + _te_text("gross_tags", tags=", ".join(self.tags_von(p)) or "–")
                                  + (_te_text("zusatz_personen", personen=", ".join(f["personen"])) if f["personen"] else "")
                                  + "\n" + _te_text("gross_ort", ort=", ".join(v for v in ort.values() if v) or "–")
                                  + ("" if f["gps"] else _te_text("zusatz_ohne_gps_gross")), wraplength=max(400, b))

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
        if isinstance(tag, tuple):                               # Schritt 329: ("album", Schlüssel) - auch Unteralben
            return ft_alben.ist_im_album(ft_tageditor.editor_alben(self.fotos[p], self.aenderung.get(p)), tag[1])
        return tag.lower() in {x.lower() for x in self.tags_von(p)}

    # ---------- Alben (Schritt 329)
    def alben_oeffnen(self):
        """Fenster „Alben“: markierte Fotos einem Album hinzufügen/herausnehmen, Album zeigen, exportieren."""
        if getattr(self, "alben_bei_markierung", False):          # Schritt 354: selbst geöffnet - Hinweis weg
            self.alben_bei_markierung = False
            if self.tag_filter is None:
                self.filter_info.configure(text="")
        f = self.alben_fenster
        try:
            if f and f.fenster.winfo_exists():
                f.aktualisieren()
                f.fenster.lift()
                return f
        except tk.TclError:
            pass
        self.alben_fenster = gui_alben.AlbenFenster(self)
        return self.alben_fenster

    def unter_hinweis_noetig(self):
        """Leer, weil „mit Unterordnern“ aus ist, die Fotos aber in Unterordnern liegen?"""
        if self.liest or self.mit_unter.get() or not self.ordner or self.tag_filter is not None \
                or getattr(self, "_lese_abgebrochen", False):
            return False
        n = getattr(self, "ordner_anzahl", {}).get(os.path.normcase(os.path.abspath(self.ordner)))
        return bool(n) if getattr(self, "ordner_anzahl", None) else self.hat_unterordner(self.ordner)

    def unter_einschalten(self):
        """Knopf im leeren Ordner: „mit Unterordnern“ an und neu einlesen (wie das Häkchen)."""
        self.mit_unter.set(True)
        self.unter_umschalten()

    @staticmethod
    def hat_unterordner(ordner):
        """Gibt es sichtbare Unterordner? (für den Hinweis „ohne Unterordner“ beim Inhaltsverzeichnis)"""
        try:
            return any(e.is_dir() and not e.name.startswith(".") for e in os.scandir(ordner))
        except OSError:
            return False

    def verzeichnis_erstellen(self):
        """Schritt 333 (Nutzer 13.12.2026): Inhaltsverzeichnis des Ordners aus den eingelesenen Fotos (kein neues
        Lesen) - Rückfrage mit/ohne Vorschaubilder, im Hintergrund schreiben, dann im Browser öffnen. Rückmeldung in
        der Zeile über den Fotos (Sanduhr, Fortschritt der Vorschaubilder, „wird im Browser geöffnet“)."""
        if self.verzeichnis_arbeit:
            return
        if self.liest:
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("verzeichnis", "liest"), parent=self.fenster)
            return
        if not self.fotos or not self.ordner:
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("verzeichnis", "keine"), parent=self.fenster)
            return
        kopf = _te_text("verzeichnis", "kopf")
        abschnitte = [("ordner", (self.ordner, self.ordner)),
                      ("info", _te_text("verzeichnis", "info", anzahl=len(self.fotos)))]
        if not self.mit_unter.get() and self.hat_unterordner(self.ordner):
            abschnitte.append(("klein", _te_text("verzeichnis", "ohne_unter")))
        offen = sum(1 for a in self.aenderung.values() if not ft_tageditor.editor_leer(a))
        if offen:
            abschnitte.append(("ansehen", _te_text("verzeichnis", "offen", anzahl=offen)))
        # Schritt 560 (Nutzer 31.12.2026): mit Vorschaubildern je Ordner eine Datei - nicht eine riesige im Hauptordner
        ordner = ft_verzeichnis.verzeichnis_ordner(self.fotos, self.ordner)
        viele = len(ordner) > 1 or "." not in ordner
        if viele:
            abschnitte.append(("info", _te_text("verzeichnis", "ohne_bilder")))
            abschnitte.append(("info", _te_text(
                "verzeichnis", "je_ordner", anzahl=len(set(ordner) | {"."}),
                groesse=gui_uebersicht.groesse_text(len(self.fotos) * ft_verzeichnis.VORSCHAU_BYTES))))
        abschnitte.append(("klein", _te_text("verzeichnis", "dateien" if viele else "datei")))
        wahl = gui_dialoge.waehle_knopf(self.fenster, gui_dialoge.abschnitte_text(kopf, abschnitte),
                                        [(_te_text("verzeichnis", "erstellen"), "ohne"),
                                         (_te_text("verzeichnis", "mit_vorschau"), "mit"),
                                         (ft_sprache.text("allgemein", "abbrechen"), None)],
                                        kopf=kopf, kopf_farbe=gui_dialoge.REITER_FARBE, symbol="question",
                                        abschnitte=abschnitte, primaer=0)
        if not wahl:
            return
        mit = wahl == "mit"
        fotos, wurzel = dict(self.fotos), self.ordner
        oberster = ft.BILD_ORDNER or wurzel
        stand = {"nr": 0, "gesamt": len(fotos), "pfad": None, "fehler": None, "anzahl": 1, "bytes": None, "nicht": [], "gleich": 0}
        z = ft_zahlen.zahl

        def arbeit():
            try:
                # Schritt 561: in einem Unterordner bleibt der Weg zurück zur Startseite erhalten
                zurueck = ft_verzeichnis.link_zur_startseite(wurzel, oberster)
                if mit and viele:
                    erg = ft_verzeichnis.verzeichnisse_schreiben(fotos, wurzel, zurueck=zurueck, abbruch=lambda: self.geschlossen,
                                                                 fortschritt=lambda nr, gesamt: stand.update(nr=nr))
                    if erg:
                        stand.update(pfad=erg["pfad"], anzahl=erg["anzahl"], bytes=erg["bytes"], nicht=erg["fehler"],
                                     gleich=erg["unveraendert"])
                    return
                stand["pfad"], neu = ft_verzeichnis.verzeichnis_aktualisieren(
                    ft_verzeichnis.verzeichnis_daten(fotos, wurzel), mit_vorschau=mit, zurueck=zurueck,
                    fortschritt=lambda nr, gesamt: stand.update(nr=nr))
                stand.update(anzahl=int(neu), gleich=int(not neu))
            except Exception as e:
                stand["fehler"] = e

        def status_zurueck():
            try:
                if not self.verzeichnis_arbeit:
                    self.status.configure(text=_te_text("anzahl_fotos", anzahl=len(self.reihenfolge)))
            except tk.TclError:
                pass

        def abholen():
            try:
                if not self.fenster.winfo_exists():
                    return
            except tk.TclError:
                return
            if self.verzeichnis_arbeit.is_alive():
                self.status.configure(text=_te_text("verzeichnis", "vorschau", nr=z(stand["nr"]), gesamt=z(stand["gesamt"]))
                                      if mit and stand["nr"] else _te_text("verzeichnis", "laeuft"))
                self.fenster.after(200, abholen)
                return
            self.verzeichnis_arbeit = None
            self.fenster.configure(cursor="")
            if stand["fehler"]:
                status_zurueck()
                messagebox.showerror(gui_einstellungen.TITEL, _te_text("verzeichnis", "fehler", fehler=ft_verzeichnis.fehler_grund(stand["fehler"])),
                                     parent=self.fenster)
                return
            def nicht_alle_melden():
                liste = "\n".join(f"{ordner_name(o)}: {ft_verzeichnis.fehler_grund(f)}" for o, f in stand["nicht"][:5])
                messagebox.showwarning(gui_einstellungen.TITEL, _te_text(
                    "verzeichnis", "nicht_alle", anzahl=len(stand["nicht"]),
                    liste=liste + ("\n…" if len(stand["nicht"]) > 5 else "")), parent=self.fenster)

            def ordner_name(o):
                return os.path.basename(wurzel) or wurzel if o == "." else o
            if not stand["pfad"]:                             # abgebrochen (Fenster geschlossen) oder Startseite gesperrt
                status_zurueck()
                if stand["nicht"]:
                    nicht_alle_melden()
                return
            try:
                groesse = gui_uebersicht.groesse_text(stand["bytes"] or os.path.getsize(stand["pfad"]))
            except OSError:
                groesse = "?"
            self.status.configure(text=_te_text("verzeichnis", "unveraendert") if not stand["anzahl"]      # Schritt 561
                                  else _te_text("verzeichnis", "oeffnet", groesse=groesse) if stand["anzahl"] == 1
                                  else _te_text("verzeichnis", "oeffnet_viele", zahl=z(stand["anzahl"]), groesse=groesse))
            gui_system.oeffne(stand["pfad"])
            if stand["nicht"]:
                nicht_alle_melden()
            try:
                self.app.verzeichnis_knopf_schalten()          # Schritt 371: Knöpfe im Hauptfenster jetzt frei
            except (AttributeError, tk.TclError):
                pass
            self.fenster.after(8000, status_zurueck)

        self.fenster.configure(cursor="watch")
        self.status.configure(text=_te_text("verzeichnis", "laeuft"))
        self.verzeichnis_arbeit = threading.Thread(target=arbeit, daemon=True, name="fotiqueta_schreibt_verzeichnis")
        self.verzeichnis_arbeit.start()
        self.fenster.after(100, abholen)

    def alben_oeffnen_wenn_fotos(self):
        """Seite „Alben“ → „Fotos in Alben einordnen …“. Schritt 349: nicht über einem leeren Tag-Editor. Schritt 354
        (Nutzer-Bild 13.12.2026: nach dem Einlesen lag das Fenster mitten über den Fotos, die man erst markieren muss –
        „A ist gut, dann weiß man, was man tun muss“): über den Kacheln steht blau „Fotos markieren (Strg+A: alle) –
        dann öffnet sich das Fenster „Alben““; es öffnet sich beim ersten Markieren, mit den markierten Fotos."""
        if self.auswahl:
            self.alben_bei_markierung = False
            return self.alben_oeffnen()
        self.alben_bei_markierung = True
        self.alben_hinweis_zeigen()
        return None

    def alben_hinweis_zeigen(self):
        """Schritt 354: Hinweis über den Kacheln, solange auf das erste Markieren gewartet wird (sonst nichts)."""
        if getattr(self, "alben_bei_markierung", False) and not self.auswahl and self.tag_filter is None:
            try:
                self.filter_info.configure(text=_te_text("alben_markieren"))
            except tk.TclError:
                pass

    def album_filter(self, name):
        """Nur die Fotos eines Albums zeigen (Esc zeigt wieder alle) - wie „Fotos mit Tag“."""
        self.tag_filter, self.nur_fotos = ("album", name), set()
        self.filter_info.configure(text=_te_text("filter_album", album=ft_alben.album_anzeige_lang(name)))
        self.kacheln_zeichnen()
        self.auswahl = set(self.sichtbare())
        self.auswahl_geaendert()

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
        """Platz für den Rahmen „Tags der Auswahl“ mit Kopf, drei Zeilen Chips, Feld „Tag:“, Knöpfen und Legende."""
        # Schritt 318: + Rahmen um die Chips (Schritt 304, Rand und Innenabstand)
        return self.tag_chips._hoehe_fuer(3) + gui_stil.px(30) + sum(
            w.winfo_reqheight() for w in self.tags_rahmen.pack_slaves() if w is not self.chips_rahmen) + gui_stil.px(30)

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
        self._schreib_knopf(_te_text("schreiben", "text", anzahl=z(schreibbar)), schreibbar)
        offen = len(self.aenderung)
        self.offen_info.configure(text=_te_text("ungeschrieben", anzahl=offen) if offen else "")
        # Vorschau
        self._vorschau_bild = None
        if n == 1:
            p = sel[0]
            self._vorschau_laden(p)
            f = self.fotos[p]
            self.vorschau_text.configure(text=os.path.relpath(p, self.ordner)
                                         + (_te_text("zusatz_personen", personen=", ".join(f["personen"])) if f["personen"] else "")
                                         + (_te_text("zusatz_gps") if f["gps"] else _te_text("zusatz_ohne_gps")))
        else:
            self.vorschau_text.configure(text=_te_text("ausgewaehlt", anzahl=z(n)) if n else _te_text("anklicken"))
        self.vorschau.configure(image=self._vorschau_bild or "")
        # Tags als Chips (Schritt 298: Logik in ft_tageditor.editor_chips)
        paare = [(self.fotos[p], self.aenderung.get(p)) for p in sel]
        # Nutzer 11.12.2026 (leerer Rahmen „Tags der Auswahl“): sagen, was hier hinkommt bzw. wie man Tags hinzufügt
        self.tag_chips.leer_text = _te_text("chips_leer_ohne") if n else _te_text("chips_leer_keins")
        self.tag_chips.zeige(ft_tageditor.editor_chips(paare, ft_bibliotheken.geschuetzte_tags())
                             + ft_tageditor.editor_alben_chips(paare))          # Schritt 329: Alben als Chips
        self.legende.configure(text=_te_text("chips_legende") if n > 1 else "")
        # Beschreibung: ein Foto -> Feld; sonst blauer Kasten (Schritt 298)
        self.beschr.configure(state="normal")
        self.beschr.delete("1.0", "end")
        if n == 1:
            a = self.aenderung.get(sel[0]) or {}
            self.beschr.insert("1.0", a.get("beschreibung") if a.get("beschreibung") is not None
                               else self.fotos[sel[0]]["beschreibung"])
            self.beschr_kasten.pack_forget()
            self.beschr.pack(fill="x")
            self.beschr_hinweis.pack(side="left", padx=(8, 0), pady=(2, 0))
        else:
            self.beschr.pack_forget()
            self.beschr_hinweis.pack_forget()
            self.beschr_kasten.setzen(_te_text("beschr_info_titel", anzahl=z(n)) if n else _te_text("beschr_keins"),
                                      _te_text("beschr_info_text"))
            self.beschr_kasten.pack(fill="x")
        # Ort: eine Zeile; Felder: gleicher Wert -> anzeigen, sonst „(verschieden)“; Liste mit Anzahl je Wert
        # („Musterdorf (76)“)
        info = []
        for k in ft_tageditor.EDITOR_ORT_FELDER:
            zw = collections.Counter(ft_tageditor.editor_ort(self.fotos[p], self.aenderung.get(p)).get(k, "")
                                     for p in sel)
            reihe = sorted(zw, key=lambda v: (-zw[v], v))
            self.ort_boxen[k]["values"] = [_te_text("ort_wert", wert=v or TAGEDITOR_LEER, anzahl=z(zw[v])) for v in reihe] \
                + [TAGEDITOR_ANDERER]
            self.ort_vars[k].set(reihe[0] if len(reihe) == 1 else ("" if not reihe else TAGEDITOR_VERSCHIEDEN))
            if len(reihe) > 1:
                info.append(", ".join(_te_text("ort_info_wert", wert=v or TAGEDITOR_LEER, anzahl=z(zw[v])) for v in reihe))
        zeile, verschieden = ft_tageditor.editor_ort_zeile(paare)
        self.ort_zeile.configure(text=zeile if zeile else (_te_text("ort_verschieden") if verschieden
                                                           else (_te_text("ort_keiner") if n else "")),
                                 foreground=gui_stil.AKZENT_DUNKEL if zeile else self.GRAU)
        mit_gps = sum(1 for p in sel if self.fotos[p]["gps"])
        teile = ([_te_text("verschieden_info", liste=" | ".join(info))] if info else []) + \
            ([_te_text("mit_gps", anzahl=z(mit_gps))] if mit_gps else [])
        self.ort_info.configure(text="\n".join(teile), foreground=self.GRAU)
        if not n and self.ort_felder.winfo_manager():
            self.ort_felder_umschalten()

    def ort_felder_umschalten(self):
        """Schritt 298: Felder Ort/Bundesland/Land zeigen bzw. wieder ausblenden („Ort ändern …“)."""
        if self.ort_felder.winfo_manager():
            self.ort_felder.pack_forget()
            self.ort_aendern_knopf.configure(text=_te_text("ort_aendern"))
        else:
            self.ort_felder.pack(fill="x", pady=(4, 0))
            self.ort_aendern_knopf.configure(text=_te_text("ort_ausblenden"))
            self.ort_boxen[ft_tageditor.EDITOR_ORT_FELDER[0]].focus_set()

    # ---------- Schutzliste (Schritt 140)
    def tag_rechtsklick(self, event, schl):
        """Rechtsklick auf einen Chip (der Chip ist dann markiert): Tag schützen / Schutz aufheben."""
        if not schl.startswith("t:"):
            return
        tag = self.tag_chips.eintrag(schl)["text"]
        menue = tk.Menu(self.fenster, tearoff=0)
        if tag.lower() in ft_bibliotheken.geschuetzte_tags():
            menue.add_command(label=_te_text("schutz_aufheben", tag=tag), command=lambda: self.tag_schutz(tag, False))
        else:
            menue.add_command(label=_te_text("schuetzen", tag=tag), command=lambda: self.tag_schutz(tag, True))
        menue.add_separator()
        menue.add_command(label=_te_text("fotos_mit_tag_waehlen"), command=self.fotos_mit_tag)
        try:
            menue.tk_popup(event.x_root, event.y_root)
        finally:
            menue.grab_release()

    def tag_schutz(self, tag, schuetzen):
        """Tag in die Bibliothek „Geschuetzte_Tags.txt“ eintragen bzw. dort abschalten (nichts in die Fotos)."""
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("kein_bibliotheksordner"), parent=self.fenster)
            return
        try:
            geaendert = ft_bibliotheken.setze_schutz(ft.BIBLIOTHEK_ORDNER, tag, schuetzen)
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, _te_text("schutz_fehler", fehler=e), parent=self.fenster)
            return
        if not schuetzen and not geaendert and tag.lower() in {t.lower() for t in (ft.GESCHUETZTE_TAGS or ())}:
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("im_feld", tag=tag), parent=self.fenster)
        if schuetzen and not ft.SCHUTZLISTE_AKTIV:
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("schutz_aus", tag=tag), parent=self.fenster)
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
        return [self.tag_chips.eintrag(s)["text"] for s in self.tag_chips.auswahl() if s.startswith("t:")]

    def chips_entfernen(self, schl):
        """× an einem Chip bzw. Entf: Tags aus allen markierten Fotos nehmen (vorgemerkt). Personen und „wird entfernt“
        haben kein ×."""
        tags = [self.tag_chips.eintrag(s)["text"] for s in schl if s.startswith("t:") and self.tag_chips.eintrag(s)]
        if tags:
            self.tags_entfernen(tags)
        alben = [s[2:] for s in schl if s.startswith("a:")]          # Schritt 329: × an einem Album-Chip
        if alben and self.auswahl:
            for p in self.auswahl:
                for n in alben:
                    ft_tageditor.editor_album_entfernen(self.fotos[p], self.aend(p), n)
            self.geaendert()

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
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("zuerst_markieren"), parent=self.fenster)
            return
        for p in self.auswahl:
            for t in tags:
                ft_tageditor.editor_tag_hinzufuegen(self.fotos[p], self.aend(p), t)
        self.neu_var.set("")
        self.geaendert()

    def tag_ersetzen(self, neu=None):
        tags = self.gewaehlte_tags()
        if len(tags) != 1:
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("genau_einen"), parent=self.fenster)
            return
        alt = tags[0]
        betroffen = [p for p in self.auswahl if self.hat_tag(p, alt)]
        if neu is None:
            # Vorgabe: im Feld „Tag:“ verbesserter Text (Nutzer 27.11.2026), sonst der alte Tag
            feld = self.neu_var.get().strip()
            vorgabe = feld if feld and "," not in feld and feld != alt else alt
            neu = tageditor_eingabe(self.fenster, _te_text("ersetzen_frage", alt=alt, anzahl=len(betroffen)), vorgabe,
                                    self.vokabular)
        if not neu or neu == alt:
            return
        for p in betroffen:
            ft_tageditor.editor_tag_ersetzen(self.fotos[p], self.aend(p), alt, neu)
        self.geaendert()

    def fotos_mit_tag(self):
        tags = self.gewaehlte_tags()
        alben = [s[2:] for s in self.tag_chips.auswahl() if s.startswith("a:")]
        if alben and not tags:                                   # Schritt 329: Doppelklick auf einen Album-Chip
            name = next((n for p in self.fotos.values() for n in p.get("alben", []) if n.lower() == alben[0]),
                        None) or next((n for a in self.aenderung.values() for n in a.get("alben_neu", [])
                                       if n.lower() == alben[0]), alben[0])
            self.album_filter(name)
            return
        if not tags:
            return
        self.tag_filter, self.nur_fotos = tags[0], set()
        self.filter_info.configure(text=_te_text("filter", tag=tags[0]))
        self.kacheln_zeichnen()
        self.auswahl = set(self.sichtbare())
        self.auswahl_geaendert()

    def beschreibung_bearbeiten(self, _e=None):
        """„✎ hier ändern“: Cursor ans Ende der Beschreibung, Feld hat den Fokus (blauer Rand) - sofort weiterschreiben."""
        try:
            self.beschr.focus_force()
            self.beschr.mark_set("insert", "end-1c")
            self.beschr.see("insert")
        except tk.TclError:
            pass
        return "break"

    def beschreibung_geaendert(self, _=None):
        sel = self.gewaehlt()
        if len(sel) != 1:
            return
        p = sel[0]
        ft_tageditor.editor_beschreibung_setzen(self.fotos[p], self.aend(p), self.beschr.get("1.0", "end"))
        self.aufraeumen()
        self.farben()
        offen = len(self.aenderung)
        self.offen_info.configure(text=_te_text("ungeschrieben", anzahl=offen) if offen else "")
        schreibbar = p in self.aenderung
        self._schreib_knopf(_te_text("schreiben", "text", anzahl=1 if schreibbar else 0), schreibbar)

    def _schreib_knopf(self, text, schreibbar):
        """Hauptknopf: dunkelgrün, sobald etwas zu schreiben ist (wie im Prototyp), sonst zurückhaltend grau."""
        S = gui_stil
        self.b_schreiben.configure(text=text, bg=S.GRUEN if schreibbar else "#e9edf3",
                                   fg="white" if schreibbar else S.HELLGRAU,
                                   activebackground="#14532d" if schreibbar else "#e9edf3",
                                   activeforeground="white" if schreibbar else S.HELLGRAU,
                                   cursor="hand2" if schreibbar else "arrow")
        # Schritt 374 (Knopf-Regel): „Verwerfen“ nur, solange es ungeschriebene Änderungen gibt (vorher immer
        # bedienbar - der Klick tat dann nichts)
        v = getattr(self, "b_verwerfen", None)
        if v is not None:
            try:
                v.configure(state="normal" if self.aenderung else "disabled")
            except tk.TclError:
                pass

    def ort_gewaehlt(self, k):
        """„Musterdorf (76)“ -> „Musterdorf“; „✎ eintragen …“ -> Feld leeren und zum Tippen bereit."""
        wert = self.ort_vars[k].get()
        if wert == TAGEDITOR_ANDERER:
            self.ort_vars[k].set("")
            self.ort_boxen[k].focus_set()
            self.ort_info.configure(text=_te_text("neuer_wert"), foreground=self.BLAU)
            return
        wert = TAGEDITOR_ANZAHL_ZUSATZ.sub("", wert)              # Schritt 214: Tausenderzeichen jeder Sprache
        self.ort_vars[k].set("" if wert == TAGEDITOR_LEER else wert)

    def ort_werte(self):
        """Werte der Ortsfelder; None = „(verschieden)“ (jedes Foto behält seinen Wert)."""
        erg = {}
        for k, v in self.ort_vars.items():
            w = TAGEDITOR_ANZAHL_ZUSATZ.sub("", v.get().strip())
            if w == TAGEDITOR_ANDERER:
                w = ""
            erg[k] = None if w == TAGEDITOR_VERSCHIEDEN else ("" if w == TAGEDITOR_LEER else w)
        return erg

    def ort_offen(self):
        """Schritt 285, Nachtrag: Weicht ein Ortsfeld vom Ort eines markierten Fotos ab (noch nicht übernommen)?"""
        werte = self.ort_werte()
        for p in self.gewaehlt():
            eigen = ft_tageditor.editor_ort(self.fotos[p], self.aenderung.get(p))
            if any(w is not None and w != (eigen.get(k) or "") for k, w in werte.items()):
                return True
        return False

    def _ort_knopf_zeigen(self):
        try:
            self.ort_knopf.configure(style="Primaer.TButton" if self.ort_offen() else "TButton")
        except (AttributeError, tk.TclError):
            pass

    def ort_setzen(self, auswahl=None, werte=None):
        auswahl = self.gewaehlt() if auswahl is None else auswahl
        if not auswahl:
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("zuerst_markieren"), parent=self.fenster)
            return
        werte = werte or self.ort_werte()
        for p in auswahl:
            eigen = ft_tageditor.editor_ort(self.fotos[p], self.aenderung.get(p))
            ort = {k: (eigen.get(k, "") if werte.get(k) is None else werte[k]) for k in ft_tageditor.EDITOR_ORT_FELDER}
            ft_tageditor.editor_ort_setzen(self.fotos[p], self.aend(p), ort)
        self.geaendert()

    def verwerfen(self):
        if self.aenderung and messagebox.askyesno(gui_einstellungen.TITEL, _te_text("verwerfen_frage", anzahl=len(self.aenderung)),
                                                  parent=self.fenster):
            self.aenderung = {}
            self.auswahl_geaendert()

    # ---------- Ordner-Angaben
    # ---------- Schreiben
    def schreiben(self, alle=False, bestaetigt=False, danach_schliessen=False, pfade=None):
        if self.ort_offen():                     # Schritt 285, Nachtrag: geänderten Ort nicht verlieren
            self.ort_setzen()
        nur = set(pfade) if pfade is not None else None        # Schritt 364: nur diese Fotos (Album umbenennen)
        pfade = [p for p in self.reihenfolge if p in self.aenderung
                 and (p in nur if nur is not None else (alle or p in self.auswahl))]
        z = ft_zahlen.zahl
        if not pfade:
            rest = len(self.aenderung)
            messagebox.showinfo(gui_einstellungen.TITEL, _te_text("nichts_geaendert") +
                                (_te_text("andere_geaendert", anzahl=rest) if rest else ""), parent=self.fenster)
            return False
        if self.app.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _te_text("lauf_laeuft"), parent=self.fenster)
            return False
        # Schritt 137: nur prüfen, was das Schreiben braucht - ein ungültiger Bilderordner im Hauptfenster blockiert
        # den Tag-Editor (eigener Ordner) nicht mehr
        fehler = gui_einstellungen.uebernehme_einstellungen(self.app.werte(), pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _te_text("korrigieren", liste="\n- ".join(fehler)), parent=self.fenster)
            return False
        # Schritt 285 (Nutzer 07.12.2026): Rückfrage im Stil der Start-Rückfrage - Sicherung, Änderungen als Liste
        # (Datei | Änderung), Hinweise klein; Knopf „Schreiben“ statt „Ja“
        sicherung, farbe = gui_dialoge.sicherung_teil(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
        zeilen = [(os.path.relpath(p, self.ordner), ft_tageditor.editor_aenderung_text(self.fotos[p], self.aenderung[p]))
                  for p in pfade[:12]]
        if len(pfade) > 12:
            zeilen.append((_te_text("und_weitere", anzahl=z(len(pfade) - 12)), ""))
        if not bestaetigt and not gui_dialoge.rueckfrage(
                self.fenster, _te_text("frage_kopf", anzahl=len(pfade)),
                [("info", sicherung), ("aenderungen", zeilen),
                 # Schritt 369, Nachtrag (Nutzer-Bild 13.12.2026, nur Album herausgenommen): „gelten danach als Ihre
                 # eigenen“ nur, wenn sich Tags ändern - Alben allein lassen frühere KI-Tags KI-Tags (Schritt 329)
                 ("klein", (_te_text("eigene") + " " if any(self.aenderung[p]["neu"] or self.aenderung[p]["weg"]
                                                            or self.aenderung[p]["umbenannt"] for p in pfade) else "")
                  + ft_sprache.text("dialoge", "neu_einlesen"))],
                ft_sprache.text("dialoge", "schreiben"), farbe=farbe):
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
            gui_texte.melde_schreib_ergebnis(_te_text("ergebnis_was"), ok, fehler_)
            if ok:
                print(_te_text("digikam_ausgabe"))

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
                    # Schritt 348 (Nutzer 13.12.2026: Ampelfarben wie die übrigen Rückfragen statt Windows-Meldung):
                    # grün ohne Fehler, rot mit Fehlern
                    ok, fehler_ = self._ergebnis
                    abschnitte = [("ergebnis", _te_text("geschrieben", anzahl=ok) + ".")]
                    if fehler_:
                        abschnitte.append(("fehler", _te_text("fertig", "fehler", anzahl=fehler_)))
                    abschnitte += [("klein", ft_sprache.text("dialoge", "neu_einlesen")),
                                   ("klein", _te_text("fertig", "rueckgaengig"))]
                    kopf = _te_text("fertig", "kopf_fehler" if fehler_ else "kopf")
                    gui_dialoge.waehle_knopf(self.fenster, gui_dialoge.abschnitte_text(kopf, abschnitte),
                                             [(ft_sprache.text("allgemein", "ok"), None)], kopf=kopf,
                                             kopf_farbe=gui_stil.ROT if fehler_ else gui_stil.GRUEN,
                                             symbol="ampel_rot" if fehler_ else "ampel_gruen",
                                             abschnitte=abschnitte, primaer=0)
            except tk.TclError:
                pass
        self.app.tageditor_aufgabe(arbeit, _te_text("aufgabe"), nach_ende=nachher)
        # Schritt 171/175: Hauptfenster mit dem Fortschritt nach vorne - die Seite „Tag-Editor“ (von dort wird der Editor
        # meist geöffnet) hat keine Ausgabe, dann „Fotos taggen“ (Fortschritt, Protokoll und Stoppen)
        gui_dialoge.hauptfenster_zeigen(self.app, "taggen")
        return True

    # ---------- Schließen
    def offene_fragen(self, beim="Fenster"):
        """Ungeschriebene Änderungen? 'schreiben', 'verwerfen' oder None (abbrechen). Ohne Änderungen 'verwerfen'."""
        if not self.aenderung:
            return "verwerfen"
        wer = _te_text("wer_fenster") if beim == "Fenster" else _te_text("wer_programm")    # beim: Schlüssel, nicht übersetzt
        gui_dialoge.fenster_nach_vorne(self.fenster)        # Schritt 180: auch aus minimiert
        return gui_dialoge.waehle_knopf(self.fenster, _te_text("offen_frage", anzahl=len(self.aenderung), wer=wer),
                            [(_te_text("jetzt_schreiben"), "schreiben"), (_te_text("verwerfen", "text"), "verwerfen"),
                             (ft_sprache.text("allgemein", "abbrechen"), None)],
                            kopf=_te_text("offen_kopf"), kopf_farbe=self.BLAU, symbol="question",
                            fokus=0, gefahr=(1,))

    def schliessen(self):
        wahl = self.offene_fragen("Fenster")
        if wahl == "schreiben":
            self.schreiben(alle=True, bestaetigt=True, danach_schliessen=True)
        elif wahl == "verwerfen":
            self.zerstoeren()

    def zerstoeren(self):
        self.geschlossen = True
        if self.alben_fenster:                                   # Schritt 329
            self.alben_fenster.schliessen()
        self.thumb_gen += 1
        self.lese_nr += 1                                      # laufendes Einlesen abbrechen
        try:
            if self.gross and self.gross.winfo_exists():
                self.gross.destroy()
            self.fenster.destroy()
        except tk.TclError:
            pass
        gui_dialoge.hauptfenster_zeigen(self.app)               # Schritt 171: nach dem Schließen vorne
