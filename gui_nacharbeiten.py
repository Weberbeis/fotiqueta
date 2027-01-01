"""Fotiqueta: Fenster „Nacharbeiten“ (Schritt 205) - Konfliktkopien und übrig gebliebene Fotos aus „Ordner bereinigen“.

Teil der Oberfläche (Fotiqueta.py). Namen anderer Module werden als gui_modul.NAME angesprochen (jeder Name steht in
genau einem Modul). Die Logik steht in ft_nacharbeiten, die Texte in sprachen\\<kürzel>\\nacharbeiten.json (ft_sprache,
Bereich „nacharbeiten“) - Vorbereitung auf Mehrsprachigkeit (Regel 8).
Vorlage: Prototyp Foto_tagger_Werkzeuge\\nacharbeiten_prototyp.py (Nutzer 30.11.2026).
"""
import os
import re
import time
import threading                      # Schritt 479: Papierkorb für viele Dateien im Hintergrund
from datetime import datetime
import ft_zahlen
import ft_sprache
import ft_einstellungen as E
import ft_nacharbeiten as N
import dateinamen_bereinigen as db
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = messagebox = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_stil
import gui_problemfotos
import foto_backups                   # Schritt 479: Größe lesbar (KB/MB/GB)


def _na_text(*pfad, **werte):
    """Schritt 222 (Regel 8): Text aus sprachen\\<sprache>\\nacharbeiten.json."""
    return ft_sprache.text("nacharbeiten", *pfad, **werte)


def nt(*pfad, ersatz="", **werte):
    """Text aus dem Bereich „nacharbeiten“ der Sprachdatei (ersatz nur für Einträge, die fehlen dürfen)."""
    return ft_sprache.text("nacharbeiten", *pfad, ersatz=ersatz, **werte)


def _fw(*pfad, **werte):
    """Texte des Fensters (Abschnitt „fenster“)."""
    return _na_text("fenster", *pfad, **werte)


def _zeit(zeitstempel):
    """Datum + Uhrzeit in der Schreibweise der Sprache."""
    t = datetime.fromtimestamp(zeitstempel)
    return ft_sprache.datum_zeit(f"{t:%Y}", f"{t:%m}", f"{t:%d}", f"{t:%H}", f"{t:%M}")


def nt_paar(*pfad):
    """[Überschrift, Zusatz] aus der Sprachdatei (z. B. Gruppen, Befunde) - leer, wenn es fehlt."""
    wert = ft_sprache.eintrag("nacharbeiten", *pfad)
    return (list(wert) + ["", ""])[:2] if isinstance(wert, list) else ["", ""]


class NacharbeitenFenster:
    """Liste links (nach Grund und Ordner), rechts zwei Vorschauen nebeneinander mit farbigem Schild, darunter
    „Warum steht das hier?“, Befund mit Empfehlung und Prüfliste; unten die Aktionen je Art."""
    VORSCHAU = (380, 200)              # Schritt 520: vorher 230 - Platz für Ordner und Explorer-Knopf darunter
    PFAD_ZEILEN = 6                    # Schritt 536/537: höchstens so viele Ordnerebenen unter einer Vorschau, bei wenig Höhe 4
    UNTER_VORSCHAU = 380               # Schritt 536: Höhe für alles außer der Vorschau (Titel, Name, Baum, Knöpfe, Befund)
    NACH_SPRUNG = 0.5                  # Schritt 540: Sekunden, die das nächste Paar zu sehen sein muss, bevor Abhaken wieder gilt
    RESTZEIT_AB = 3                    # Schritt 525: Sekunden, ab denen beim Löschen die Restzeit erscheint
    ORIGINAL_ORDNER = 8                # Schritt 520: so viele Ordner der Originale nennt die Übersicht höchstens
    FARBEN = None                      # beim ersten Fenster aus gui_stil gesetzt

    def __init__(self, app, ordner):
        S = gui_stil
        self.app, self.ordner = app, ordner
        self.eintraege, self.nach_id, self.bilder, self.vergleich, self.geprueft = [], {}, {}, {}, set()
        self.seiten = [None, None]
        self.laengen = {}                  # Schritt 465: Länge je Video (ExifTool, einmal je Datei)
        self.neu_taggen = tk.BooleanVar(master=app.root, value=False)   # Schritt 530: Haken „Vorhandene Tags löschen“
        self.offene_gruppen = set()        # Schritt 501: vom Nutzer aufgeklappte Gruppen (Start: alle zu)
        # Schritt 279 (Ampel, Nutzer 07.12.2026): „orange“ war bräunlich - jetzt gelbe Fläche mit dunkler Schrift
        NacharbeitenFenster.FARBEN = {"gelb": (S.TEXT, S.GELB_HELL), "gruen": (S.GRUEN, S.GRUEN_HELL),
                                      "blau": (S.AKZENT_DUNKEL, S.AKZENT_HELL), "rot": (S.ROT, S.ROT_HELL)}
        self.fenster = w = tk.Toplevel(app.root)
        w.title(_fw("titel", ordner=ordner))
        w.minsize(1000, 600)
        gui_dialoge.ueber_hauptfenster(w, app.root, S.px(1320), S.px(800))                    # Schritt 309
        S.karten_stil(w)
        _, mitte, _ = S.fenster_kopf(w, _fw("kopf"), gui_system.symbol_pfad())
        self.info = tk.Label(mitte, font=(S.SCHRIFT, 10, "bold"), fg=S.AKZENT_DUNKEL, bg=S.KARTE, anchor="w")
        self.info.pack(anchor="w")
        self.quelle = tk.Label(mitte, font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.quelle.pack(anchor="w")

        haupt = tk.Frame(w, bg=S.BG)
        haupt.pack(fill="both", expand=True, padx=S.px(10), pady=S.px(10))
        haupt.columnconfigure(0, weight=1)
        haupt.rowconfigure(1, weight=1)

        leiste = tk.Frame(haupt, bg=S.BG)
        leiste.grid(row=0, column=0, sticky="ew", pady=(0, S.px(8)))
        self.filter = tk.StringVar(value="alle")
        self.filter_knoepfe = {}
        seg = gui_stil.segment_leiste(leiste)                  # Schritt 331: wie der Modus-Umschalter
        seg.pack(side="left")
        for schl in ("alle",) + N.GRUPPEN:
            fk = ttk.Radiobutton(seg, variable=self.filter, value=schl, style="Filter.Toolbutton", command=self.fuelle)
            fk.pack(side="left", padx=2, pady=2)
            self.filter_knoepfe[schl] = fk
        self.wieder = tk.BooleanVar(value=False)
        ttk.Checkbutton(leiste, text=_fw("wieder"), variable=self.wieder,
                        command=self.fuelle).pack(side="right")

        self.teiler = teiler = ttk.PanedWindow(haupt, orient="horizontal")
        teiler.grid(row=1, column=0, sticky="nsew")
        links = S.karte_bereich(teiler)
        links.columnconfigure(0, weight=1)
        links.rowconfigure(1, weight=1)
        # Bereichsüberschriften blau wie „Ordner“/„Gruppen“/„Vorschau“ in den anderen Fenstern (Designregel 9)
        tk.Label(links, text=_fw("liste"), font=(S.SCHRIFT, 11, "bold"), fg=S.AKZENT_DUNKEL,
                 bg=S.KARTE, anchor="w").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, S.px(6)))
        schrift = tkfont.Font(w, family=S.SCHRIFT, size=10)
        st = ttk.Style()
        st.configure("Nach.Treeview", font=(S.SCHRIFT, 10), rowheight=schrift.metrics("linespace") + S.px(8),
                     background=S.KARTE, fieldbackground=S.KARTE)
        st.map("Nach.Treeview", background=[("selected", S.AKZENT_HELL)], foreground=[("selected", S.AKZENT_DUNKEL)])
        self.baum = baum = ttk.Treeview(links, show="tree", style="Nach.Treeview", selectmode="extended")
        baum.tag_configure("gruppe", font=(S.SCHRIFT, 10, "bold"), foreground=S.AKZENT_DUNKEL)
        # Ordner wie im Tag-Editor: blaues Symbol, dunkle Schrift (Nutzer 27.11. und 30.11.2026: „so blass“ - nie grau)
        baum.tag_configure("ordner", foreground=S.TEXT)
        self.ordner_bild = S.ordner_symbol()
        baum.tag_configure("abgehakt", foreground=S.HELLGRAU)
        rollen = ttk.Scrollbar(links, orient="vertical", command=baum.yview, style="Duenn.Vertical.TScrollbar")
        baum.configure(yscrollcommand=S.rollbalken_bei_bedarf(rollen))
        baum.grid(row=1, column=0, sticky="nsew")
        rollen.grid(row=1, column=1, sticky="ns")
        # Schritt 278 (Nutzer 07.12.2026: „hier fehlt der horizontale Scrollbalken“): lange Zeilen (Dateiname · Grund)
        # waren rechts abgeschnitten - Baumspalte so breit wie die längste Zeile, waagrechter Bildlauf bei Bedarf
        quer = ttk.Scrollbar(links, orient="horizontal", command=baum.xview, style="Duenn.Horizontal.TScrollbar")
        baum.configure(xscrollcommand=S.rollbalken_bei_bedarf(quer))
        quer.grid(row=2, column=0, sticky="ew")
        self._baum_schrift = (schrift, tkfont.Font(w, family=S.SCHRIFT, size=10, weight="bold"))
        self._baum_breite = 0
        baum.bind("<Configure>", lambda e: self._baumspalte_anpassen(), add="+")
        teiler.add(links, weight=2)

        rechts = S.karte_bereich(teiler)
        rechts.columnconfigure(0, weight=1)
        rechts.columnconfigure(1, weight=1)
        rechts.rowconfigure(8, weight=1)
        tk.Label(rechts, text=_fw("vorschau"), font=(S.SCHRIFT, 11, "bold"), fg=S.AKZENT_DUNKEL, bg=S.KARTE,
                 anchor="w").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, S.px(6)))
        self.titel = [tk.Label(rechts, font=(S.SCHRIFT, 10, "bold"), bg=S.KARTE, padx=S.px(12), pady=S.px(3))
                      for _ in range(2)]
        # ohne feste width/height: ohne Bild zählt tkinter sie in ZEICHEN - das ergab eine riesige leere Fläche
        # (Nutzer 30.11.2026, Klick auf einen Ordner); leere Vorschauen werden ausgeblendet (setze_seite)
        self.bild = [tk.Label(rechts, bg=S.BG, cursor="hand2") for _ in range(2)]
        self.unter = [tk.Label(rechts, font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, justify="center") for _ in range(2)]
        self.zusatz = [tk.Label(rechts, font=(S.SCHRIFT, 9, "bold"), fg=S.TEXT, bg=S.KARTE, justify="center")
                       for _ in range(2)]
        for i in range(2):
            self.titel[i].grid(row=1, column=i, pady=(0, 4))
            self.bild[i].grid(row=2, column=i, padx=4)
            self.unter[i].grid(row=3, column=i, pady=(4, 0))
            self.zusatz[i].grid(row=4, column=i, pady=(0, 6))
            self.bild[i].bind("<Double-1>", lambda e, i=i: self.oeffne_seite(i))
        # Schritt 520 (Nutzer 28.12.2026: „bei den Pfaden bzw. bei den einzelnen Dateien ‚im Explorer‘ öffnen“): unter jeder
        # Vorschau der Ordner - der abweichende Teil blau und fett - und ein eigener Knopf; beim Klick auf einen Ordner
        # dasselbe für „Dieser Ordner“ und „Originale“
        self.pfad_zeile, self.pfad_teile, self.pfad_hinweis, self.pfad_knopf, self.knopf_hinweis = [], [], [], [], []
        self.behalten_knopf = []
        for i in range(2):
            # Schritt 536 (Nutzer 29.12.2026: „Bei den Videos ist unter den Videos der Pfad nicht gut zu erkennen“, „als
            # vertikaler Baum … besser lesbar“): ohne Hintergrund („wirkt so markiert“), jede Ebene eine Zeile mit Ordnersymbol, dunkle Schrift
            z = tk.Frame(rechts, bg=S.KARTE)
            z.grid(row=5, column=i, sticky="n", pady=(S.px(6), S.px(8)))
            teile = []
            for ebene in range(self.PFAD_ZEILEN):
                r = tk.Frame(z, bg=S.KARTE)
                r.grid(row=ebene, column=0, sticky="w", padx=(S.px(20) * max(0, ebene - 1), 0))
                if ebene:
                    tk.Label(r, text="└", font=(S.SCHRIFT, 10), fg=S.GRAU, bg=S.KARTE, bd=0, padx=0, pady=0).pack(
                        side="left", padx=(S.px(6), S.px(4)))
                r.symbol = tk.Label(r, image=self.ordner_bild or "", bg=S.KARTE, bd=0, padx=0, pady=0)
                r.symbol.pack(side="left", padx=(0, S.px(6)))
                t = tk.Label(r, font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE, bd=0, padx=0, pady=0)
                t.pack(side="left")
                t.zeile = r
                teile.append(t)
            self.pfad_zeile.append(z)
            self.pfad_teile.append(teile)
            self.pfad_hinweis.append([gui_dialoge.Hinweis(t, " ") for t in teile])       # voller Pfad
            kn = tk.Frame(rechts, bg=S.KARTE)
            kn.grid(row=6, column=i, pady=(0, S.px(8)))
            k = S.Knopf(kn, _fw("im_explorer", "text"))
            k.configure(image=self.ordner_bild or "", compound="left")
            k.grid(row=0, column=0)
            # Schritt 528: bei Duplikaten unter BEIDEN Vorschauen „Diese behalten …“ - die andere kommt in den Papierkorb
            b = S.Knopf(kn, _fw("behalten", "text"), lambda i=i: self.diese_behalten(i), hinweis=_fw("behalten", "hinweis"))
            b.grid(row=0, column=1, padx=(S.px(6), 0))
            self.behalten_knopf.append(b)
            self.pfad_knopf.append(k)
            self.knopf_hinweis.append(gui_dialoge.Hinweis(k, " "))
        # mittig darunter „Beide behalten“ (Nutzer 28.12.2026): löscht nichts, hakt das Paar als geprüft ab
        self.beide_knopf = S.Knopf(rechts, _fw("behalten", "beide"), self.paar_abhaken, hinweis=_fw("behalten", "beide_hinweis"))
        self.beide_knopf.grid(row=7, column=0, columnspan=2, pady=(0, S.px(8)))
        self.beide_knopf.grid_remove()
        self.behalten_eintrag = None
        self._pfade = [None, None]                                # (eigener, anderer Pfad) je Seite
        self.details = d = tk.Text(rechts, width=1, height=9, wrap="word", font=(S.SCHRIFT, 10), relief="flat", bg=S.KARTE,
                                   fg=S.TEXT, highlightthickness=0, tabs=(S.px(250),), spacing1=2)
        for tag, opt in (("titel", {"font": (S.SCHRIFT, 10, "bold")}),
                         # Abschnittsüberschriften wie überall im Programm fett im Akzent-Blau (Nutzer 30.11.2026)
                         ("abschnitt", {"font": (S.SCHRIFT, 10, "bold"), "foreground": S.AKZENT_DUNKEL}), ("gut", {"foreground": S.GRUEN}),
                         ("warn", {"foreground": S.WARN}), ("rot", {"foreground": S.ROT}),
                         ("grau", {"foreground": S.GRAU}), ("gross", {"font": (S.SCHRIFT, 11, "bold")}),
                         ("wert", {"lmargin2": S.px(250)}), ("blau", {"foreground": S.AKZENT_DUNKEL}),
                         ("empf", {"font": (S.SCHRIFT, 10, "bold"), "foreground": S.AKZENT_DUNKEL,
                                   "background": S.AKZENT_HELL, "lmargin1": 6, "lmargin2": 6, "rmargin": 6})):
            d.tag_configure(tag, **opt)
        # Schritt 279 (Ampel wie in „Problemfotos“): Befund als Schild - rot = verschieden/fehlt, gelb = nur teilweise
        # gleich bzw. weitere Aufnahmen, grün = gleich; gelb mit dunkler Schrift (gelbe Schrift wäre unlesbar)
        for art, (punkt, schrift, flaeche) in {"rot": (S.ROT, S.ROT, S.ROT_HELL), "gelb": (S.GELB, S.TEXT, S.GELB_HELL),
                                               "gruen": (S.GRUEN, S.GRUEN, S.GRUEN_HELL)}.items():
            d.tag_configure(f"schild_{art}", font=(S.SCHRIFT, 10, "bold"), foreground=schrift, background=flaeche,
                            spacing1=S.px(4), spacing3=S.px(4))
            d.tag_configure(f"punkt_{art}", font=(S.SCHRIFT, 10, "bold"), foreground=punkt, background=flaeche,
                            spacing1=S.px(4), spacing3=S.px(4))
        d.grid(row=8, column=0, columnspan=2, sticky="nsew")
        rb = ttk.Scrollbar(rechts, orient="vertical", command=d.yview, style="Duenn.Vertical.TScrollbar")
        rb.grid(row=8, column=2, sticky="ns")
        d.configure(yscrollcommand=S.rollbalken_bei_bedarf(rb))
        teiler.add(rechts, weight=3)

        unten = tk.Frame(haupt, bg=S.BG)
        unten.grid(row=2, column=0, sticky="ew", pady=(S.px(8), 0))
        self.aktionen = tk.Frame(unten, bg=S.BG)
        self.aktionen.pack(side="left")
        S.Knopf(unten, _fw("schliessen"), self.schliessen).pack(side="right")
        S.Knopf(unten, _fw("neu_einlesen"), self.neu_laden).pack(side="right", padx=(0, 8))
        tk.Label(haupt, bg=S.BG, fg=S.GRAU, font=(S.SCHRIFT, 8), anchor="w",
                 text=_fw("tasten")).grid(row=3, column=0, sticky="w", pady=(6, 0))

        baum.bind("<<TreeviewSelect>>", self.zeige)
        baum.bind("<space>", self._leertaste)
        # Schritt 540: im ganzen Fenster mitlesen, ob die Leertaste noch gedrückt ist (nach dem Knopf springt der Fokus)
        self._leer_unten, self._leer_zuletzt, self._gesprungen = False, 0.0, (0.0, None)
        w.bind("<KeyPress-space>", self._leer_gedrueckt, add="+")
        w.bind("<KeyRelease-space>", lambda e: setattr(self, "_leer_unten", False), add="+")
        baum.bind("<Delete>", lambda e: self.papierkorb())
        # Schritt 479 (Nutzer 19.12.2026: „Strg+A … alle markieren?“): alle Dateien der gewählten Gruppe bzw. des
        # gewählten Ordners - nie die ganze Liste (sonst landeten mit Entf auch einmalige Fotos im Papierkorb)
        # Nutzer 19.12.2026: „Strg+A funktioniert rechts seltsamerweise“ - im Textfeld markierte Tk den ganzen Text
        # (blaue Fläche); dort und im ganzen Fenster gilt Strg+A jetzt der Liste links
        for wo in (baum, self.details, w):
            for taste in ("<Control-a>", "<Control-A>"):
                wo.bind(taste, self._strg_a)
        baum.bind("<<TreeviewClose>>", self.zugeklappt)           # Schritt 527
        baum.bind("<Button-3>", self.rechtsklick)                 # Schritt 520
        baum.bind("<Double-1>", lambda e: self.oeffne_seite(0) if baum.identify_row(e.y) in self.nach_id else None)
        w.bind("<Escape>", lambda e: self.schliessen())
        w.protocol("WM_DELETE_WINDOW", self.schliessen)
        # Schritt 279 (wie „Problemfotos“): Liste und Vorschau schrumpfen gemeinsam, Vorschauen passen sich der Breite
        # an, Mindestgröße gemessen (Knopfleiste und Filter ganz sichtbar)
        self._rechts = rechts
        self._mass_gezeigt = None
        rechts.bind("<Configure>", self._vorschau_anpassen, add="+")
        self.teiler_zustand = S.teiler_mitlaufend(teiler, 0.33, 300, 460)
        self._unten = unten
        self.neu_laden()
        w.update_idletasks()
        self._mindestgroesse()

    # ---------- Daten / Liste ----------
    def neu_laden(self, ordner=None):
        if ordner:
            self.ordner = ordner
            self.fenster.title(_fw("titel", ordner=ordner))
        self.fenster.configure(cursor="watch")
        self.fenster.update_idletasks()
        try:
            self.eintraege = N.lade_eintraege(self.ordner)
            self.geprueft_fehler = None
            try:
                self.geprueft = N.lade_geprueft_sicher(self.ordner)
            except OSError as ex:                      # Schritt 454: gesperrt - dann auch nicht überschreiben
                self.geprueft, self.geprueft_fehler = set(), ex
        finally:
            self.fenster.configure(cursor="")
        self.vergleich.clear()
        for b in getattr(self, "bild", []):        # Schritt 279: erst lösen, dann freigeben
            b.configure(image="")
        self.bilder.clear()
        self.laengen.clear()
        ablage = db.ablage(self.ordner, anlegen=False)
        zeiten = [os.path.getmtime(os.path.join(ablage, n)) for n in ("Konfliktkopien.csv", "Nicht_umbenannt.csv")
                  if os.path.isfile(os.path.join(ablage, n))]
        # Schritt 465: nur „Duplikate suchen“ gelaufen - vorher stand „Noch keine Listen …“ neben „50 Dateien“
        dup = os.path.join(ablage, N.DUPLIKATE_DATEI)
        dzeit = os.path.getmtime(dup) if os.path.isfile(dup) else None
        # Schritt 501: die Duplikat-Liste kann auch aus „Ordner prüfen“ stammen
        aus_pruefung = bool(dzeit) and N.duplikate_herkunft(self.ordner) == "pruefen"
        if zeiten and dzeit:
            quelle = _fw("quelle_beide_pruefen" if aus_pruefung else "quelle_beide", zeit=_zeit(max(zeiten)), zeit2=_zeit(dzeit))
        elif zeiten:
            quelle = _fw("quelle", zeit=_zeit(max(zeiten)))
        else:
            quelle = _fw("quelle_pruefen" if aus_pruefung else "quelle_duplikate", zeit=_zeit(dzeit)) if dzeit \
                else _fw("keine_listen")
        self.quelle.configure(text=quelle)
        self.fuelle()

    def wurzel_rel(self, ordner):
        try:
            rel = os.path.relpath(ordner, self.ordner)
        except ValueError:
            return ordner
        return ordner if rel.startswith("..") else (_fw("bilderordner") if rel == "." else rel)

    def _rel_teile(self, ordner):
        """Schritt 279: Ordner als Teile-Tupel relativ zum Bilderordner ('' = der Bilderordner selbst), None = außerhalb."""
        try:
            rel = os.path.relpath(ordner, self.ordner)
        except ValueError:
            return None
        return None if rel.startswith("..") else ft_zahlen.ordner_teile(rel)

    def ist_geprueft(self, e):
        return N.schluessel(e["pfad"]) in self.geprueft

    def anzeige_name(self, e):
        """Konfliktkopie kurz: „Originalname · Namenskonflikt am 13.01.2026“ statt des langen Sync-Namens."""
        if e["gruppe"] != "konflikt":
            return e["datei"]
        w = N.konflikt_warum(e["datei"])
        name = os.path.basename(e.get("original") or N.ohne_zusatz(e["datei"]))
        if not w:
            return name
        programm, art, _, _, datum = w
        erstes = (ft_sprache.eintrag("konfliktkopien") or [{}])[0].get("programm", "")
        vorn = "" if programm == erstes else f"{programm}: "
        return f"{name}  ·  {vorn}{art}{N.am_text(N.erkenne_konflikt(os.path.splitext(e['datei'])[0])[1])}"

    def fuelle(self):
        z = ft_zahlen.zahl
        vorher = {self.nach_id[i]["pfad"] for i in self.baum.selection() if i in self.nach_id}
        reihe = self._reihe() if vorher and getattr(self, "_filter_gezeigt", None) == self.filter.get() else []   # Schritt 539
        # Schritt 501 (Nutzer 20.12.2026: „‚Nacharbeiten‘ MUSS mit geschlossenem Ordnerbaum starten. Sonst ergeben sich
        # Diskrepanzen an der angezeigten Anzahl der Duplikate“ - die aufgeklappten „Doppelten Fotos (109)“ verdeckten
        # „Doppelte Videos (827)“, der Knopf sagte „Alle 109 …“ bei 936 oben): die Gruppen stehen zugeklappt
        # untereinander, nichts ist gewählt. Was der Nutzer aufklappt, bleibt beim Neu-Füllen offen.
        for i, k in getattr(self, "knoten", {}).items():
            if k[1] is None:
                try:
                    (self.offene_gruppen.add if self.baum.item(i, "open") else self.offene_gruppen.discard)(k[0])
                except tk.TclError:
                    pass
        self.baum.delete(*self.baum.get_children())
        self.nach_id.clear()
        self.knoten = {}                               # Gruppen- und Ordnerzeilen -> Übersicht beim Anklicken
        sichtbar = [e for e in self.eintraege if self.wieder.get() or not self.ist_geprueft(e)]
        offen = sum(1 for e in self.eintraege if not self.ist_geprueft(e))
        abgehakt = len(self.eintraege) - offen
        self.info.configure(text=_fw("info", anzahl=offen) + (_fw("abgehakt", anzahl=abgehakt) if abgehakt else ""))
        self.filter_knoepfe["alle"].configure(text=_fw("alle", anzahl=z(len(sichtbar))))
        for g in N.GRUPPEN:
            n = sum(1 for e in sichtbar if e["gruppe"] == g)
            self.filter_knoepfe[g].configure(text=f"{nt_paar('gruppen', g)[1] or g} ({z(n)})",
                                             state="normal" if n else "disabled")
            if not n and self.filter.get() == g:
                self.filter.set("alle")
        auswahl = []
        # Schritt 465: Duplikate als zwei Stämme „Doppelte Fotos“ / „Doppelte Videos“ (ein Filter „Duplikate“)
        bloecke = [(a, g) for g in N.GRUPPEN for a in ((g, "duplikat_video") if g == "duplikat" else (g,))]
        for anzeige, g in bloecke:
            if self.filter.get() not in ("alle", g):
                continue
            teil = [e for e in sichtbar if e["gruppe"] == g and N.anzeige_gruppe(e) == anzeige]
            if not teil:
                continue
            gk = self.baum.insert("", "end", text=f"{nt_paar('gruppen', anzeige)[0] or anzeige} ({z(len(teil))})",
                                  open=anzeige in self.offene_gruppen, tags=("gruppe",))
            schon_gewaehlt = len(auswahl)
            self.knoten[gk] = (anzeige, None, teil)
            # Schritt 279 (Nutzer 07.12.2026: „Ordner einzeln als echten Stamm“): Ordner als Baum unter dem Grund,
            # Ketten mit nur einem Unterordner zusammengefasst (ft_zahlen.ordner_baum); der Bilderordner selbst und
            # Ordner außerhalb bleiben je eine eigene Zeile wie bisher
            innen, aussen = {}, {}
            for e in teil:
                rel = self._rel_teile(e["ordner"])
                (aussen.setdefault(e["ordner"], []) if rel is None else innen.setdefault(rel, [])).append(e)

            def dateien(eltern, liste):
                for e in sorted(liste, key=lambda x: x["datei"].lower()):
                    i = self.baum.insert(eltern, "end", text=self.anzeige_name(e) + (_fw("geprueft") if self.ist_geprueft(e)
                                                                                    else ""),
                                         tags=("abgehakt",) if self.ist_geprueft(e) else ())
                    self.nach_id[i] = e
                    if e["pfad"] in vorher:
                        auswahl.append(i)

            def ordnerzeile(eltern, text, ordner, liste):
                ok = self.baum.insert(eltern, "end", text=text, open=True, tags=("ordner",), image=self.ordner_bild or "")
                self.knoten[ok] = (anzeige, ordner, liste)
                return ok

            def zweige(eltern, knoten):
                for anzeige, teile, kinder in knoten:
                    unter = [e for t, l in innen.items() if t[:len(teile)] == teile for e in l]
                    ok = ordnerzeile(eltern, anzeige, os.path.join(self.ordner, *teile), unter)
                    dateien(ok, innen.get(teile, []))
                    zweige(ok, kinder)
            if () in innen:
                dateien(ordnerzeile(gk, _fw("bilderordner"), self.ordner, innen[()]), innen[()])
            zweige(gk, ft_zahlen.ordner_baum(set(innen) - {()}))
            for ordner in sorted(aussen, key=str.lower):
                dateien(ordnerzeile(gk, ordner, ordner, aussen[ordner]), aussen[ordner])
            if len(auswahl) > schon_gewaehlt:            # Schritt 501: die gewählte Datei bleibt sichtbar
                self.baum.item(gk, open=True)
                self.offene_gruppen.add(anzeige)
        self._filter_gezeigt = self.filter.get()
        self._baum_breite = self._laengste_zeile()
        self._baumspalte_anpassen()
        weiter = None if auswahl else self._naechste_zeile(reihe, vorher)
        if weiter:                                         # Schritt 539: Gewähltes ist erledigt - gleich das nächste zeigen
            auswahl = [weiter]
            gk = weiter
            while self.baum.parent(gk):
                gk = self.baum.parent(gk)
            self.baum.item(gk, open=True)
            self.offene_gruppen.add(self.knoten[gk][0])
            self.baum.focus_set()                          # Pfeiltasten, Leertaste und Entf wirken gleich wieder
        # Schritt 501: keine Datei mehr von selbst wählen (sie lag in der ersten Gruppe und klappte sie auf)
        if auswahl:
            self.baum.selection_set(auswahl)
            self.baum.focus(auswahl[0])
            if weiter:                                     # die folgenden auch zeigen, nicht nur die Zeile am Rand
                reihe = self._reihe()                      # nur eigene Gruppe: see() klappt sonst die nächste auf
                gruppe = next(g for i, _p, g in reihe if i == weiter)
                alle = [i for i, _p, g in reihe if g == gruppe]
                self.baum.see(alle[min(alle.index(weiter) + 4, len(alle) - 1)])
            self.baum.see(auswahl[0])
        else:
            self.baum.yview_moveto(0)
        self.zeige()
        if weiter:
            self.fenster.update_idletasks()
            self._gesprungen = time.time(), self.nach_id[weiter]["pfad"]       # Schritt 540: ab hier ist es zu sehen

    def _reihe(self):
        """Alle Dateizeilen von oben nach unten: [(Zeile, Pfad, Gruppe)]."""
        erg = []

        def gehe(i, gruppe):
            for k in self.baum.get_children(i):
                if k in self.nach_id:
                    erg.append((k, self.nach_id[k]["pfad"], gruppe))
                else:
                    gehe(k, gruppe or self.knoten[k][0])
        gehe("", None)
        return erg

    def _naechste_zeile(self, reihe, vorher):
        """Schritt 539 (Nutzer 29.12.2026: „Man ‚fliegt‘ aus dem Ordnerbaum. Es sollte das nächste Foto bereits markiert
        sein“): die gewählten Dateien stehen nicht mehr da (gelöscht, behalten, abgehakt) - die nächste derselben Gruppe,
        am Ende die davor. Gruppe fertig: None, dann erscheint die Übersicht. reihe: Zeilen vor dem Neu-Füllen."""
        stellen = [n for n, (_i, p, _g) in enumerate(reihe) if p in vorher]
        if not stellen:
            return None
        gruppe = reihe[stellen[-1]][2]
        jetzt = {p: i for i, p, g in self._reihe() if g == gruppe}
        for _i, p, _g in reihe[stellen[-1] + 1:] + reihe[:stellen[-1]][::-1]:
            if p in jetzt:
                return jetzt[p]
        return None

    def _laengste_zeile(self):
        """Schritt 278: Breite der längsten Zeile im Baum (Einrückung je Ebene + Symbol + Text) in Bildpunkten."""
        normal, fett = self._baum_schrift
        einzug = gui_stil.px(20)
        breite = 0

        def gehe(eltern, tiefe):
            nonlocal breite
            for i in self.baum.get_children(eltern):
                f = fett if "gruppe" in self.baum.item(i, "tags") else normal
                bild = gui_stil.px(22) if self.baum.item(i, "image") else 0
                breite = max(breite, (tiefe + 1) * einzug + bild + f.measure(self.baum.item(i, "text")) + gui_stil.px(4))
                gehe(i, tiefe + 1)
        gehe("", 0)
        return breite

    def _baumspalte_anpassen(self):
        """Baumspalte nie schmaler als die Liste (sonst weißer Rand), bei langen Zeilen breiter (waagrechter Bildlauf).
        Schritt 501: Tk füllt die Breite selbst (stretch) und geht nie unter die längste Zeile (minwidth) - vorher
        rechneten wir die Breite aus der Breite der Liste nach; die hängt aber an den Rollbalken und an der
        Fensteraufteilung: mit zugeklappten Gruppen schaukelten sich Spalte, Rollbalken und Aufteilung auf, das Fenster
        hing in einer Endlosschleife von <Configure>."""
        try:
            breite = max(int(self._baum_breite or 0), 1)
            self.baum.column("#0", width=breite, minwidth=breite, stretch=True)
        except tk.TclError:
            pass

    def _strg_a(self, _e=None):
        self.baum.focus_set()
        self.alle_markieren()
        return "break"

    def alle_markieren(self):
        """Schritt 479: Strg+A - alle Dateizeilen unter dem gewählten Knoten (Gruppe/Ordner); ist eine Datei gewählt,
        unter ihrem Ordner."""
        sel = self.baum.selection()
        if not sel:
            return
        knoten = sel[0] if sel[0] in self.knoten else self.baum.parent(sel[0])
        if not knoten:
            return
        ids = []

        def sammle(i):
            for k in self.baum.get_children(i):
                if k in self.nach_id:
                    ids.append(k)
                sammle(k)
        sammle(knoten)
        if ids:
            self.baum.selection_set(ids)
            self.baum.focus(ids[0])
            self.baum.see(ids[0])

    def markierte(self):
        return [self.nach_id[i] for i in self.baum.selection() if i in self.nach_id]

    # ---------- Anzeige ----------
    def _mass(self):
        """Schritt 279: Größe je Vorschau (zwei nebeneinander) - höchstens VORSCHAU, schmaler bei wenig Platz rechts."""
        voll = (gui_stil.px(self.VORSCHAU[0]), gui_stil.px(self.VORSCHAU[1]))
        frei = (self._rechts.winfo_width() - gui_stil.px(40)) // 2 if getattr(self, "_rechts", None) else 0
        if frei < 50:
            return voll
        breite = max(gui_stil.px(140), min(voll[0], frei // 20 * 20))
        hoehe = round(voll[1] * breite / voll[0])
        # Schritt 536: niedriges Fenster - Platz für Ordnerbaum, Knöpfe und Befund darunter lassen
        rest = (self._rechts.winfo_height() - gui_stil.px(self.UNTER_VORSCHAU + 20 * (self._pfad_zeilen() - 4))) // 20 * 20
        return breite, max(gui_stil.px(90), min(hoehe, rest)) if self._rechts.winfo_height() > 50 else hoehe

    def _vorschau_anpassen(self, _=None):
        """Neuaufbau erst, wenn das Fenster zur Ruhe kommt (Code-Prüfung 279: beim Ziehen und nach einer neuen
        Mindestgröße sonst mehrfach hintereinander)."""
        if self._mass_gezeigt is None:
            return
        if getattr(self, "_anpassen_id", None):
            self.fenster.after_cancel(self._anpassen_id)
        self._anpassen_id = self.fenster.after(150, self._vorschau_jetzt)

    def _vorschau_jetzt(self):
        self._anpassen_id = None
        try:
            if self.fenster.winfo_exists() and self._mass() != self._mass_gezeigt:
                self.zeige()
            for i in range(2):                                   # Schritt 520: Pfade an die neue Breite anpassen
                self._pfad_schreiben(i)
        except tk.TclError:
            pass

    def _mindestgroesse(self):
        """Schritt 279: Fenster nie schmaler als Knopfleiste bzw. Filter (Knöpfe wechseln je Eintrag - nachmessen)."""
        try:
            teile = [self._unten.winfo_reqwidth()] + [k.master.winfo_reqwidth() for k in self.filter_knoepfe.values()][:1]
            self.fenster.minsize(max(max(teile) + gui_stil.px(60), gui_stil.px(300 + 460 + 20),
                                      # Schritt 528: beide Knöpfe unter jeder Vorschau ganz sichtbar
                                      gui_stil.px(300 + 80) + 2 * max(b.master.winfo_reqwidth() for b in self.behalten_knopf)),
                                  600)
        except (tk.TclError, AttributeError):
            pass

    def vorschau(self, pfad):
        if N.ist_video(pfad):                  # Schritt 465: kein Bild - Anzeige „▶ Video“ (setze_seite)
            return None
        mass = self._mass()
        if mass != self._mass_gezeigt:
            # Code-Prüfung 279: nur Vorschauen der aktuellen Größe behalten - erst die Anzeigen lösen, dann freigeben
            for b in getattr(self, "bild", []):
                b.configure(image="")
            self.bilder = {k: v for k, v in self.bilder.items() if k[1] == mass}
        self._mass_gezeigt = mass
        if (pfad, mass) not in self.bilder:
            try:
                from PIL import Image, ImageOps, ImageTk
                with Image.open(pfad) as roh:
                    roh.draft("RGB", (mass[0] * 2, mass[1] * 2))
                    b = ImageOps.exif_transpose(roh)
                    b.thumbnail(mass)
                    self.bilder[(pfad, mass)] = ImageTk.PhotoImage(b)
            except Exception:
                self.bilder[(pfad, mass)] = None
        return self.bilder[(pfad, mass)]

    def setze_seite(self, i, titel, pfad, unter="", zusatz="", farbe="blau"):
        """Überschrift als farbiges Schild (Nutzer 30.11.2026), Vorschau, Name/Größe/Datum, Zusatz in Orange."""
        fg, bg = self.FARBEN[farbe] if titel else (gui_stil.TEXT, gui_stil.KARTE)
        self.titel[i].configure(text=titel, fg=fg, bg=bg)
        self.zusatz[i].configure(text=zusatz)
        self.seiten[i] = pfad
        b = self.vorschau(pfad) if pfad else None
        ohne = _fw("video_vorschau") if N.ist_video(pfad) else _fw("keine_vorschau")      # Schritt 465
        self.bild[i].configure(image=b or "", text="" if (b or not pfad) else ohne, bg=gui_stil.BG, cursor="hand2",
                               padx=0 if b else gui_stil.px(20), pady=0 if b else gui_stil.px(20))
        self.unter[i].configure(text=unter)
        for w in (self.titel[i], self.bild[i], self.unter[i], self.zusatz[i]):
            w.grid() if (pfad or titel or unter) else w.grid_remove()
        if not zusatz:                                     # Schritt 520: leere Zeile sparen
            self.zusatz[i].grid_remove()
        self.unter[i].grid_configure(row=3) if self.unter[i].winfo_manager() else None
        self.pfad_zeile[i].grid_configure(row=5)
        # zwei Seiten gleich breit (sonst verschiebt der breitere Knopf die Mitte); eine allein wie bisher
        beide = bool(self.titel[0].winfo_manager() and self.titel[1].winfo_manager())
        for j in range(2):
            self.titel[0].master.columnconfigure(j, uniform="seite" if beide else "")
        self.setze_pfad(i, None)                           # Schritt 520: Ordner und Knopf folgen in zeige_pfade

    # ---------- Schritt 520: Ordner und Explorer-Knopf je Seite ----------
    def setze_pfad(self, i, ordner, anderer=None, datei=None):
        """Ordnerzeile und Knopf unter Seite i. datei: der Knopf markiert sie im Explorer, sonst öffnet er den Ordner."""
        self._pfade[i] = (self.wurzel_rel(ordner), self.wurzel_rel(anderer) if anderer else "") if ordner else None
        k = self.pfad_knopf[i]
        self.behalten_knopf[i].grid_remove()               # nur bei Duplikaten (zeige_pfade)
        self.beide_knopf.grid_remove()
        if not ordner:
            k.befehl = None
            self.pfad_zeile[i].grid_remove()
            k.grid_remove()
            return
        schl = "im_explorer" if datei else "explorer_ordner"
        k.configure(text=_fw("im_explorer", "text") if datei else _fw("explorer_ordner", "text"))
        k.befehl = (lambda: gui_problemfotos.im_explorer_zeigen([datei])) if datei else (lambda: self.ordner_oeffnen(ordner))
        self.knopf_hinweis[i].text = _fw(schl, "hinweis")
        for h in self.pfad_hinweis[i]:
            h.text = ordner
        self.pfad_zeile[i].grid()
        k.grid()
        self._pfad_schreiben(i)

    def _pfad_zeilen(self):
        return 4 if 1 < self._rechts.winfo_height() < gui_stil.px(560) else self.PFAD_ZEILEN

    def _pfad_schreiben(self, i):
        """Ordner als Baum untereinander, abweichende Ebenen fett blau - lange Namen gekürzt, der volle Pfad steht im Hinweis."""
        if not self._pfade[i]:
            return
        S = gui_stil
        zeilen = N.pfad_baum(*self._pfade[i], hoechstens=self._pfad_zeilen())
        platz = max(self._spaltenbreite(), S.px(240)) - S.px(60)
        for ebene, t in enumerate(self.pfad_teile[i]):
            if ebene >= len(zeilen):
                t.zeile.grid_remove()
                continue
            _, name, abweichend = zeilen[ebene]
            schrift = (S.SCHRIFT, 10, "bold") if abweichend else (S.SCHRIFT, 10)
            messen = tkfont.Font(root=self.fenster, font=schrift)
            frei = platz - S.px(20) * ebene
            t.configure(text=N.name_kuerzen(name, lambda x: messen.measure(x) <= frei), font=schrift,
                        fg=S.AKZENT if abweichend else S.TEXT)
            t.zeile.symbol.pack_forget() if name == "…" else t.zeile.symbol.pack(side="left", padx=(0, S.px(6)), before=t)
            t.zeile.grid()

    def _spaltenbreite(self):
        """Platz je Seite rechts (zwei nebeneinander); 0, solange das Fenster noch nicht aufgebaut ist."""
        return (self._rechts.winfo_width() - gui_stil.px(60)) // 2 if getattr(self, "_rechts", None) else 0

    def zeige_pfade(self):
        """Einzelne Datei gewählt: Ordner und „Im Explorer zeigen“ unter beiden Vorschauen."""
        ordner = [os.path.dirname(p) if p else None for p in self.seiten]
        for i in range(2):
            self.setze_pfad(i, ordner[i], ordner[1 - i], self.seiten[i])
        e = next(iter(self.markierte()), None)
        self.behalten_eintrag = e if e and e.get("art") in N.PAAR_ARTEN and all(self.seiten) else None
        if self.behalten_eintrag:
            for b in self.behalten_knopf:
                b.grid()
            if not self.ist_geprueft(self.behalten_eintrag):
                self.beide_knopf.grid()

    def setze_ordner(self, i, titel, unter, ordner=None, anderer=None, farbe="blau"):
        """Seite i zeigt einen Ordner statt einer Datei (großes Ordnersymbol, Pfad, Anzahl, Knopf)."""
        self.setze_seite(i, titel, None, unter, farbe=farbe)
        self.bild[i].configure(image=gui_stil.ordner_symbol(gui_stil.px(36)) or "", text="", bg=gui_stil.KARTE, cursor="",
                               padx=0, pady=0)
        self.pfad_zeile[i].grid_configure(row=3)                  # erst der Pfad, dann die Anzahl
        self.unter[i].grid_configure(row=5)
        self.setze_pfad(i, ordner, anderer)

    def ordner_oeffnen(self, ordner):
        if not os.path.isdir(ordner):                             # inzwischen verschoben oder gelöscht
            messagebox.showwarning(gui_einstellungen.TITEL, _fw("ordner_weg", ordner=ordner), parent=self.fenster)
            return
        gui_system.oeffne(ordner)

    def rechtsklick(self, event):
        """Rechtsklick in der Liste: Menü für die Datei(en) bzw. den Ordner unter der Maus. Eine Zeile außerhalb der
        Auswahl wird dabei gewählt, mehrere markierte Dateien bleiben markiert."""
        i = self.baum.identify_row(event.y)
        if not i or getattr(self, "_loescht", False):
            return
        if i not in self.baum.selection():
            self.baum.selection_set(i)
            self.baum.focus(i)
        self.fenster.update_idletasks()
        punkte = self.menue_punkte(i)
        if not punkte:
            return
        if getattr(self, "_menue", None):
            self._menue.destroy()
        self._menue = menue = tk.Menu(self.fenster, tearoff=0)
        leer = self._leeres_bild()
        for punkt in punkte:
            if punkt is None:
                menue.add_separator()
            else:
                text, befehl, mit_ordner, _ = punkt
                menue.add_command(label=" " + text, command=befehl, compound="left",
                                  image=(self.ordner_bild if mit_ordner else leer) or "")
        try:
            menue.tk_popup(event.x_root, event.y_root)
        finally:
            menue.grab_release()

    def _leeres_bild(self):
        """Durchsichtiges Bild so groß wie das Ordnersymbol - die Texte im Menü stehen damit bündig."""
        if not self.ordner_bild:
            return None
        if not getattr(self, "_leer", None):
            self._leer = tk.PhotoImage(master=self.fenster, width=self.ordner_bild.width(), height=self.ordner_bild.height())
        return self._leer

    def menue_punkte(self, i):
        """Einträge des Rechtsklick-Menüs für Zeile i: (Text, Befehl, mit Ordnersymbol, Erklärung) oder None = Trennlinie.
        Die Erklärungen zeigt „Hilfe“ (Schritt 523)."""
        punkte = self._menue_datei(i) if i in self.nach_id else self._menue_ordner(i)
        if not punkte:
            return []
        e = self.nach_id.get(i)
        duplikat = e["art"] == "duplikat" if e else self.knoten[i][0] in ("duplikat", "duplikat_video")
        erklaert = [(p[0], p[3]) for p in punkte if p]
        return punkte + [None, (_fw("hilfe", "text"), lambda: self.menue_hilfe(erklaert, duplikat), False, "")]

    def _menue_datei(self, i):
        originale = [e["original"] for e in self.markierte() if e.get("original") and os.path.isfile(e["original"])]
        punkte = [(_fw("oeffnen", "text"), lambda: gui_system.oeffne(self.nach_id[i]["pfad"]), False,
                   _fw("oeffnen", "hinweis")), None,
                  (_fw("im_explorer", "text"), self.explorer, True, _fw("im_explorer", "hinweis"))]
        if originale:
            punkte.append((_fw("original_im_explorer"), lambda: gui_problemfotos.im_explorer_zeigen(originale), True,
                           _fw("hilfe", "original_im_explorer")))
        punkte += [None, (_fw("abhaken", "text"), self.abhaken, False, _fw("abhaken", "hinweis")),
                   (_fw("papierkorb"), self.papierkorb, False, _fw("papierkorb_dateien"))]
        paare = self.duplikat_paare(self.markierte())                        # Schritt 528
        if paare:
            punkte.append((_fw("behalten", "menue", anzahl=len(paare)), lambda: self.duplikate_behalten(paare), False,
                           _fw("behalten", "menue_hilfe")))
        return punkte

    def _menue_ordner(self, i):
        if i not in getattr(self, "knoten", {}):
            return []
        gruppe, ordner, eintraege = self.knoten[i]
        punkte = []
        if ordner:
            punkte.append((_fw("explorer_ordner", "text"), lambda: self.ordner_oeffnen(ordner), True,
                           _fw("explorer_ordner", "hinweis")))
            ziele = N.originale_ordner(eintraege)
            if len(ziele) == 1:                          # bei mehreren stehen sie rechts zum Anklicken
                punkte.append((_fw("originale_oeffnen"), lambda: self.ordner_oeffnen(ziele[0][0]), True,
                               _fw("hilfe", "originale_oeffnen")))
        offen = self.offene_duplikate(gruppe, eintraege)
        if offen:
            punkte += ([None] if punkte else []) + [(_fw("alle_papierkorb", "text", anzahl=len(offen)),
                                                     lambda: self.alle_in_papierkorb(offen), False,
                                                     _fw("hilfe", "alle_papierkorb"))]
        voll = self.vollstaendige(eintraege) if gruppe == "aehnlich" else []          # Schritt 530
        if voll:
            punkte += ([None] if punkte else []) + [(_fw("aehnlich", "alle", anzahl=len(voll)),
                                                     lambda: self.aehnliche_in_papierkorb(eintraege), False,
                                                     _fw("aehnlich", "alle_hinweis"))]
        if offen and ordner:                                      # Schritt 528: nicht für eine ganze Gruppe
            punkte.append((_fw("behalten", "menue", anzahl=len(offen)), lambda: self.duplikate_behalten(offen), False,
                           _fw("behalten", "menue_hilfe")))
        if offen and ordner and self._rel_teile(ordner):          # Schritt 522: nie der Bilderordner selbst
            punkte.append((_fw("ordner_loeschen"), lambda: self.ordner_loeschen(ordner), False,
                           _fw("hilfe", "ordner_loeschen")))
        return punkte

    def menue_hilfe(self, erklaert, duplikat):
        """Schritt 523 (Nutzer 28.12.2026: „Hilfe bei Rechtsklick? Würde ich begrüßen“): was jeder Menüpunkt tut; bei
        Duplikaten zuerst, welche der gleichen Dateien bleibt. „Anleitung öffnen“ zeigt Teil 12."""
        abschnitte = []
        if duplikat:
            abschnitte = [("text", _fw("hilfe", "regel")), ("text", _fw("hilfe", "regeln")), ("klein", _fw("hilfe", "datum")),
                          ("text", _fw("hilfe", "andere"))]
        abschnitte.append(("aenderungen", erklaert))
        if gui_dialoge.rueckfrage(self.fenster, _fw("hilfe", "kopf_duplikate") if duplikat else _fw("hilfe", "kopf"),
                                  abschnitte, _fw("hilfe", "anleitung"), nein=_fw("schliessen"), symbol="information", fokus=1):
            gui_system.oeffne_hilfe("12_Ordner_bereinigen")

    def zeige_grund(self, d, eintraege):
        """Schritt 523: warum gerade das Original bleibt - nur, wenn für alle dieselbe Regel gilt."""
        grund = N.gemeinsamer_grund(eintraege) if eintraege else None
        if grund:
            d.insert("end", _fw("bleibt", "titel", anzahl=len(eintraege)) + "  ", "abschnitt")
            d.insert("end", _fw("bleibt", grund, anzahl=len(eintraege)) + "\n", "grau")

    def offene_duplikate(self, gruppe, eintraege):
        """Duplikate einer Gruppe/eines Ordners, die noch nicht abgehakt sind (für „Alle … in den Papierkorb“)."""
        if gruppe not in ("duplikat", "duplikat_video"):
            return []
        return [e for e in eintraege if e.get("art") == "duplikat" and e.get("original") and not self.ist_geprueft(e)]

    @staticmethod
    def datei_info(pfad, name=None):
        try:
            return _fw("datei_info", name=name or os.path.basename(pfad), bytes=ft_zahlen.zahl(os.path.getsize(pfad)),
                       zeit=_zeit(os.path.getmtime(pfad)))
        except OSError:
            return name or os.path.basename(pfad)

    def _laenge_zeile(self, pfad):
        """Schritt 465: Zeile „Dauer 1:23“ unter einem Video (ExifTool, je Datei einmal) - bei Fotos leer."""
        if not pfad or not N.ist_video(pfad):
            return ""
        if pfad not in self.laengen:
            try:                                             # Code-Prüfung 468: „nur online“ nicht herunterladen
                online = N._nur_online(os.stat(pfad))
            except OSError:
                online = True
            if online:
                self.laengen[pfad] = None
            else:
                self.fenster.configure(cursor="watch")
                self.fenster.update_idletasks()
                try:
                    self.laengen[pfad] = N.video_laenge(pfad)
                finally:
                    self.fenster.configure(cursor="")
        sek = self.laengen[pfad]
        return "" if sek is None else "\n" + _fw("dauer", dauer=N.video_laenge_text(sek))

    def _vergleich(self, a, b):
        schl = (a, b)
        if schl not in self.vergleich:
            self.fenster.configure(cursor="watch")
            self.fenster.update_idletasks()      # nicht update(): das würde zeige() mitten hinein erneut starten
            try:
                self.vergleich[schl] = N.vergleiche(a, b)
            except Exception:
                self.vergleich[schl] = None
            finally:
                self.fenster.configure(cursor="")
        return self.vergleich[schl]

    def zeige(self, _=None):
        # Schritt 525: während des Löschens bleibt die rechte Seite stehen - ein Klick in die Liste entfernte sonst
        # „Anhalten“ und den Balken; danach baut _fertig alles neu auf
        if getattr(self, "_loescht", False):
            return
        self.seiten = [None, None]
        m = self.markierte()
        d = self.details
        d.configure(state="normal")
        for c in d.winfo_children():           # Schritt 299: eingebettete Tag-Chips freigeben
            c.destroy()
        d.delete("1.0", "end")
        for k in self.aktionen.winfo_children():
            k.destroy()
        if not m:
            for i in range(2):
                self.setze_seite(i, "", None)
            auswahl = [i for i in self.baum.selection() if i in getattr(self, "knoten", {})]
            if auswahl:
                self.zeige_uebersicht(d, *self.knoten[auswahl[0]])
            else:
                self.zeige_start(d)                      # Schritt 501
            d.configure(state="disabled")
            return
        e = m[0]
        if e["gruppe"] == "konflikt":
            self.zeige_konflikt(e, d)
        elif e["gruppe"] == "aehnlich":
            self.zeige_aehnlich(e, d)
        elif e["gruppe"] == "serie":
            self.zeige_serie(e, d)
        else:
            # Schritt 465: „Video“ statt „Foto“, Länge statt Vorschau
            self.setze_seite(0, _fw("video" if N.ist_video(e["pfad"]) else "foto"), e["pfad"],
                             self.datei_info(e["pfad"]) + self._laenge_zeile(e["pfad"]))
            orig = e.get("original") if e["art"] == "duplikat" else None
            if orig and os.path.isfile(orig):                               # Schritt 382: die gleiche Datei daneben
                self.setze_seite(1, _fw("original"), orig, self.datei_info(orig) + self._laenge_zeile(orig),
                                 farbe="gruen")
            else:
                self.setze_seite(1, "", None)
            self.schild(d, N.grund_anzeige(e), "gelb")                       # Schritt 235: übersetzt
            d.insert("end", _na_text("warum_titel") + "  ", "abschnitt")
            erklaerung = (N.duplikat_warum(e) if e["gruppe"] == "duplikat"          # Schritt 465: je Herkunft/Art
                          else N.warum(e["art"] if e["gruppe"] == "anderes" else e["gruppe"],
                                       datum=N.datum_aus_grund(e.get("grund", ""))))   # Schritt 269
            d.insert("end", (erklaerung or N.warum("anderes")) + "\n", "grau")
            if orig:
                self.zeige_grund(d, [e])                                     # Schritt 523
            liste = ([(_fw("umbenennen", "text"), self.umbenennen, "primaer", _fw("umbenennen", "hinweis"))]
                     if e["gruppe"] == "ohne_datum" else [])
            if e["art"] == "datum_ordner":                                   # Schritt 383: Ziel nennen + Knopf
                liste = [(_fw("datumsordner", "text"), self.in_datumsordner, "primaer", _fw("datumsordner", "hinweis"),
                          not self.zeige_datumsziele(d, e))]
            self.knoepfe(liste + [(_fw("papierkorb"), self.papierkorb, "gefahr", _fw("papierkorb_dateien"))])
        self.zeige_pfade()                                                   # Schritt 520
        if len(m) > 1:
            d.insert("end", _fw("markiert", anzahl=len(m)), "abschnitt")
        d.configure(state="disabled")

    def zeige_start(self, d):
        """Schritt 501: nichts gewählt (so startet das Fenster) - rechts alle Gruppen mit ihrer Zahl, damit sichtbar ist,
        wie sich die Zahl oben zusammensetzt (z. B. 109 Fotos + 827 Videos = 936), und wie es weitergeht.
        Schritt 526 (Nutzer 28.12.2026: „rechts fehlt auch eine Erklärung. Das Fenster sagt sehr wenig aus“): je Gruppe,
        was sie bedeutet, wie viel Platz frei wird und was zu tun ist; ein Klick auf die Überschrift öffnet sie."""
        gruppen = [(i, *self.knoten[i]) for i in self.baum.get_children("") if i in self.knoten]
        gui_stil.Knopf(self.aktionen, _fw("hilfe", "anleitung"), lambda: gui_system.oeffne_hilfe("12_Ordner_bereinigen"),
                       hinweis=_fw("start", "anleitung_hinweis")).pack(side="left", padx=(0, 8))
        if not gruppen:
            self.schild(d, _fw("start", "leer"), "gruen")
            d.insert("end", _fw("start", "leer_abgehakt" if self.eintraege else "leer_text") + "\n", "grau")
            return
        d.insert("end", self.info.cget("text") + "\n\n", ("gross", "blau"))
        for nr, (i, gruppe, _, eintraege) in enumerate(gruppen):
            marke = f"gruppe_{nr}"
            anfang = d.index("end-1c")
            d.insert("end", self.baum.item(i, "text"), "abschnitt")
            d.tag_add(marke, anfang, "end-1c")
            d.tag_bind(marke, "<Button-1>", lambda _e, i=i: self.gruppe_oeffnen(i))
            d.tag_bind(marke, "<Enter>", lambda _e: d.configure(cursor="hand2"))
            d.tag_bind(marke, "<Leave>", lambda _e: d.configure(cursor=""))
            d.insert("end", "\n")
            self.gruppe_erklaeren(d, gruppe, eintraege)
        d.insert("end", _fw("start", "sicher") + "\n\n", "grau")
        d.insert("end", _fw("start_hinweis"), "empf")

    def gruppe_erklaeren(self, d, gruppe, eintraege):
        """Schritt 526/527: Infotext einer Gruppe - Ordner, frei werdender Platz, Bedeutung, Grund, „Was tun?“."""
        duplikat = gruppe in ("duplikat", "duplikat_video")
        stand = [_fw("start", "ordner", anzahl=len({os.path.normcase(e["ordner"]) for e in eintraege}))]
        if duplikat:
            stand.append(_fw("start", "frei", groesse=foto_backups.groesse_text(N.papierkorb_groesse(eintraege))))
        d.insert("end", " · ".join(stand) + "\n", "grau")
        d.insert("end", _fw("start", "was", gruppe) + "\n")
        if duplikat:
            self.zeige_grund(d, eintraege)
        d.insert("end", _fw("start", "tun_titel") + "  ", "abschnitt")
        d.insert("end", _fw("start", "tun", gruppe) + "\n\n")

    def zugeklappt(self, _e=None):
        """Schritt 527 (Nutzer 28.12.2026: „nach dem Einklappen der Ordnerstruktur wieder der Infotext“): wird eine Gruppe
        zugeklappt, in der etwas gewählt ist, ist danach nichts mehr gewählt - rechts steht wieder die Startansicht."""
        gruppe = self.baum.focus()                       # ttk setzt den Fokus vor dem Ereignis auf die zugeklappte Zeile
        if not gruppe or self.baum.parent(gruppe):
            return                                       # Unterordner: Auswahl bleibt
        for i in self.baum.selection():
            while self.baum.parent(i):
                i = self.baum.parent(i)
            if i == gruppe:
                self.baum.selection_set(())
                return

    def gruppe_oeffnen(self, i):
        """Schritt 526: Klick auf eine Gruppe in der Startansicht - links aufklappen und wählen."""
        if self.baum.exists(i):
            self.baum.item(i, open=True)
            self.baum.selection_set(i)
            self.baum.focus(i)
            self.baum.see(i)

    def zeige_uebersicht(self, d, gruppe, ordner, eintraege):
        """Klick auf eine Gruppe oder einen Ordner (Nutzer 30.11.2026: „kommt gar nichts“): was darin liegt, mit
        Erklärung - und für Ordner „Ordner im Explorer öffnen“."""
        z = ft_zahlen.zahl
        titel = nt_paar("gruppen", gruppe)[0] or gruppe
        if ordner:
            self.ordner_seiten(d, gruppe, ordner, eintraege)                 # Schritt 520
        else:
            d.insert("end", titel + "\n", ("gross", "blau"))
            d.insert("end", _fw("dateien", anzahl=len(eintraege)) + " ", "grau")
            self.gruppe_erklaeren(d, gruppe, eintraege)                      # Schritt 527
        for e in sorted(eintraege, key=lambda x: x["datei"].lower())[:30]:
            d.insert("end", "  " + self.anzeige_name(e) + (f"   ({self.wurzel_rel(e['ordner'])})"
                                                            if not ordner or e["ordner"] != ordner else "")
                     + "\n", "wert")
        if len(eintraege) > 30:
            d.insert("end", _fw("weitere", anzahl=z(len(eintraege) - 30)), "grau")
        d.insert("end", "\n")
        # Schritt 479 (Nutzer 19.12.2026: „das muss einfacher gehen – mit wenigen Klicks“): ganze Gruppe/ganzer Ordner
        # Duplikate auf einmal in den Papierkorb - die Gegenstücke bleiben (je Datei geprüft)
        offen = self.offene_duplikate(gruppe, eintraege)
        if offen:
            d.insert("end", _fw("alle_hinweis"), "grau")
            gui_stil.Knopf(self.aktionen, _fw("alle_papierkorb", "text", anzahl=len(offen)),
                           lambda: self.alle_in_papierkorb(offen), art="gefahr",
                           hinweis=_fw("alle_papierkorb", "hinweis")).pack(side="left", padx=(0, 8))
        elif gruppe == "aehnlich" and self.vollstaendige(eintraege):          # Schritt 530
            voll = self.vollstaendige(eintraege)
            d.insert("end", _fw("aehnlich", "alle_hinweis") + "\n", "grau")
            gui_stil.Knopf(self.aktionen, _fw("aehnlich", "alle", anzahl=len(voll)), lambda: self.aehnliche_in_papierkorb(eintraege),
                           art="gefahr", hinweis=_fw("aehnlich", "alle_hinweis")).pack(side="left", padx=(0, 8))
        else:
            d.insert("end", _fw("anklicken"), "empf")

    def vollstaendige(self, eintraege):
        """Schritt 530: offene Fotos, deren Gegenstück alle ihre Angaben enthält - nur die gehen gesammelt."""
        return [e for e in eintraege if e.get("art") == "aehnlich" and e.get("vollstaendig") and not self.ist_geprueft(e)]

    def ordner_seiten(self, d, gruppe, ordner, eintraege):
        """Schritt 520 (Nutzer 28.12.2026: „geht das auch bei den ‚ganzen Ordnern‘?“): links „Dieser Ordner“, rechts der
        Ordner der Originale - je mit Pfad, Anzahl und „Ordner im Explorer öffnen“. Liegen die Originale in mehreren
        Ordnern, stehen diese darunter zum Anklicken (nie viele Explorer-Fenster auf einmal)."""
        n = len(eintraege)
        ziele = N.originale_ordner(eintraege)
        einer = ziele[0][0] if len(ziele) == 1 else None
        hier = (_fw("doppelte_videos", anzahl=n) if gruppe == "duplikat_video" else
                _fw("doppelte_fotos", anzahl=n) if gruppe == "duplikat" else _fw("dateien", anzahl=n))
        self.setze_ordner(0, _fw("dieser_ordner"), hier, ordner, einer)
        if ziele:
            zahl = _fw("originale_zahl", anzahl=sum(k for _, k in ziele))
            self.setze_ordner(1, _fw("originale"), zahl if einer else zahl + "\n" + _fw("in_ordnern", anzahl=len(ziele)),
                              einer, ordner, farbe="gruen")
        if ziele:                                                 # Schritt 523
            vorher = d.index("end-1c")
            self.zeige_grund(d, [e for e in eintraege if e.get("original")])
            if d.index("end-1c") != vorher:
                d.insert("end", "\n")
        if len(ziele) > 1:
            d.insert("end", _fw("originale_liegen") + "\n", "abschnitt")
            for nr, (pfad, k) in enumerate(ziele[:self.ORIGINAL_ORDNER]):
                marke = f"ordner_{nr}"
                d.tag_configure(marke, lmargin1=gui_stil.px(8), lmargin2=gui_stil.px(8))
                d.tag_bind(marke, "<Button-1>", lambda _e, p=pfad: self.ordner_oeffnen(p))
                d.tag_bind(marke, "<Enter>", lambda _e, m=marke: (d.configure(cursor="hand2"),
                                                                   d.tag_configure(m, background=gui_stil.AKZENT_HELL)))
                d.tag_bind(marke, "<Leave>", lambda _e, m=marke: (d.configure(cursor=""), d.tag_configure(m, background="")))
                anfang = d.index("end-1c")
                if self.ordner_bild:
                    d.image_create("end", image=self.ordner_bild, padx=2)
                d.insert("end", f" {self.wurzel_rel(pfad)}   ({ft_zahlen.zahl(k)})\n")
                d.tag_add(marke, anfang, "end-1c")
            if len(ziele) > self.ORIGINAL_ORDNER:
                d.insert("end", _fw("weitere_ordner", anzahl=len(ziele) - self.ORIGINAL_ORDNER) + "\n", "grau")
            d.insert("end", "\n")
        d.insert("end", (_fw("videos_hier") if gruppe == "duplikat_video" else _fw("fotos_hier") if gruppe == "duplikat"
                         else _fw("dateien_hier")) + "\n", "abschnitt")

    def zeige_aehnlich(self, e, d):
        """Schritt 530 (Nutzer 28.12.2026: „was machen wir mit den 144 Fotos?“): gleiches Bild, andere Tags oder Angaben -
        nebeneinander, darunter was sich unterscheidet; rechts der Vorschlag, was bleibt."""
        orig = e["original"]
        self.setze_seite(0, _fw("aehnlich", "links"), e["pfad"], self.datei_info(e["pfad"]))
        self.setze_seite(1, _fw("aehnlich", "rechts"), orig, self.datei_info(orig), farbe="gruen")
        self.schild(d, nt_paar("befund", "metadaten")[0], "gelb")
        d.insert("end", " " + _fw("aehnlich", "voll" if e.get("vollstaendig") else "teils") + " \n\n", "empf")
        v = self._vergleich(e["pfad"], orig)
        if v:
            seiten = (_fw("aehnlich", "nur_links"), _fw("aehnlich", "nur_rechts"))
            # Schritt 540: Drehung, Kamera, Urheber und Farbprofil nur, wenn sie verschieden sind
            dazu = tuple(n for n, gleich, _ in v["pruefung"] if gleich is False and n in ("drehung", "kamera", "urheber", "farbprofil"))
            self.pruefliste(d, v, ("tags", "beschreibung", "ort", "personen", "datum", "bewertung") + dazu, tags_namen=seiten,
                            seiten=(_fw("aehnlich", "seite_links"), _fw("aehnlich", "seite_rechts")))
        self.knoepfe([(_fw("papierkorb"), self.papierkorb, "gefahr", _fw("aehnlich", "papierkorb_hinweis"))])

    def pruefliste(self, d, v, namen, werte_zeigen=True, tags_namen=None, seiten=None):
        kurz = lambda t: (t[:160] + "…") if len(t) > 160 else t
        tags_namen = tags_namen or (_fw("nur_kopie"), _fw("nur_original"))
        for name, gleich, wert in v["pruefung"]:
            if name not in namen:
                continue
            d.insert("end", f"  {nt('pruefliste', name, ersatz=name)}\t")
            if gleich is None:
                d.insert("end", _fw("beide_fehlen"), "grau")
                continue
            d.insert("end", _fw("gleich") if gleich else _fw("verschieden"), "gut" if gleich else "rot")
            if name == "masse" and wert:
                d.insert("end", f"   ({wert})", "grau")
            elif name == "bytes" and not gleich:
                d.insert("end", _fw("bytes", a=ft_zahlen.zahl(wert[0]), b=ft_zahlen.zahl(wert[1])), "grau")
            d.insert("end", "\n")
            if gleich or not werte_zeigen:
                continue
            if name == "tags":                      # nur die abweichenden Tags nennen
                # Schritt 299 (Nutzer 11.12.2026): als Chips wie im Tag-Editor - hellblau, je Seite eine Zeile
                for titel, liste in zip(tags_namen, (v["nur_a"], v["nur_b"])):
                    if liste:
                        d.insert("end", f"      {titel}:\n", "titel")
                        gui_stil.chips_im_text(d, liste[:20], einzug=gui_stil.px(24))
                        d.insert("end", "\n")
            elif name in v["werte"]:
                for titel, w in zip(seiten or (_fw("kopie"), _fw("original")), v["werte"][name]):
                    d.insert("end", f"      {titel}:\t", "titel")
                    d.insert("end", (kurz(" | ".join(w)) if w else _fw("leer")) + "\n", "wert")

    def zeige_konflikt(self, e, d):
        orig = e.get("original")
        da = bool(orig and os.path.isfile(orig))
        w = N.konflikt_warum(e["datei"])
        info = self.datei_info(e["pfad"], N.ohne_zusatz(e["datei"]))
        erstes = (ft_sprache.eintrag("konfliktkopien") or [{}])[0].get("programm", "")
        titel = _fw("konfliktkopie") + (f" ({w[0]})" if w and w[0] != erstes else "")
        self.setze_seite(0, titel, e["pfad"], info, _fw("zusatz", zusatz=w[2]) if w else "", farbe="gelb")
        self.setze_seite(1, _fw("original") if da else _fw("original_fehlt"), orig if da else None,
                         self.datei_info(orig) if da else os.path.basename(orig or ""), farbe="gruen" if da else "rot")
        d.insert("end", _na_text("warum_titel") + "  ", "abschnitt")
        if w:
            d.insert("end", w[3] + "\n\n", "grau")
        knoepfe = []
        if not da:
            kopf, empf = nt_paar("befund", "original_fehlt")
            self.schild(d, kopf, "rot")
            d.insert("end", N.warum("original_fehlt", original=os.path.basename(orig or "")) + "\n", "grau")
            d.insert("end", " " + empf + " \n", "empf")
            self.knoepfe([(_fw("kopie_behalten", "text"), self.kopie_behalten, "primaer", _fw("kopie_behalten", "hinweis")),
                          (_fw("papierkorb"), self.papierkorb, "gefahr", None)])
            return
        v = self._vergleich(e["pfad"], orig)
        if not v:
            self.schild(d, _fw("kein_vergleich").strip(), "gelb")
        else:
            kopf, empf = nt_paar("befund", v["art"])
            self.schild(d, kopf, {"identisch": "gruen", "technisch": "gruen", "metadaten": "gelb"}.get(v["art"], "rot"))
            d.insert("end", " " + empf + " \n\n", "empf")
            self.pruefliste(d, v, ("bild", "masse", "bytes", "datum", "tags", "beschreibung", "ort", "personen",
                                   "bewertung"))
            if v["art"] == "technisch":
                d.insert("end", "\n" + nt("technisch", anzahl=len(v["technisch"]),
                                         beispiele=", ".join(v["technisch"][:3])) + "\n", "grau")
            elif v["technisch"]:
                d.insert("end", "\n" + nt("technisch_auch", anzahl=len(v["technisch"])) + "\n", "grau")
            d.insert("end", nt("neuer", v["neuer"]) + "\n", "grau")
        haupt = not v or v["art"] in ("identisch", "technisch", "metadaten")
        knoepfe += [(_fw("kopie_loeschen", "text"), self.kopie_loeschen, "primaer" if haupt else "sekundaer",
                     _fw("kopie_loeschen", "hinweis")),
                    (_fw("statt_original", "text"), self.kopie_behalten, "sekundaer", _fw("statt_original", "hinweis")),
                    (_fw("beide", "text"), self.beide_behalten, "sekundaer", _fw("beide", "hinweis", name=N.beide_name(e)))]
        self.knoepfe(knoepfe)

    def zeige_serie(self, e, d):
        p = e.get("partner") or []
        self.setze_seite(0, _fw("dieses_foto"), e["pfad"], self.datei_info(e["pfad"]))
        self.setze_seite(1, _fw("gleiche_sekunde") + (_fw("weitere_partner", anzahl=ft_zahlen.zahl(len(p) - 1))
                                                      if len(p) > 1 else ""),
                         p[0]["pfad"] if p else None, self.datei_info(p[0]["pfad"]) if p else "")
        t = re.match(r"(\d{4}):(\d{2}):(\d{2}) (\d{2}:\d{2}:\d{2})", e.get("datum", ""))
        wann = ft_sprache.datum_zeit(t.group(1), t.group(2), t.group(3), *t.group(4).split(":", 1)) if t else "?"
        d.insert("end", _na_text("warum_titel") + "  ", "abschnitt")
        d.insert("end", N.warum("serie", anzahl=len(p) + 1, wann=wann) + "\n\n", "grau")
        if p:
            v = self._vergleich(e["pfad"], p[0]["pfad"])
            if v:
                art = "doppelt" if v["art"] in ("identisch", "technisch") else "serie"
                kopf, empf = nt_paar("befund", art)
                self.schild(d, kopf, "rot" if art == "doppelt" else "gelb")
                d.insert("end", " " + empf + " \n\n", "empf")
                self.pruefliste(d, v, ("bild", "tags", "beschreibung"), werte_zeigen=False)
        if e.get("vorschlag"):
            d.insert("end", _fw("neue_namen"), "abschnitt")
            for x in [e] + p:
                d.insert("end", f"  {x['datei']}\t→  ")
                d.insert("end", x.get("vorschlag") or "?", ("titel", "blau"))
                d.insert("end", (_fw("bruchteil", wert=x["subsek"]) if x.get("subsek") else "") + "\n", "grau")
            d.insert("end", _fw("reihenfolge"), "grau")
        self.knoepfe(([(_fw("serie_umbenennen", "text"), self.serie_umbenennen, "primaer",
                        _fw("serie_umbenennen", "hinweis"))] if e.get("vorschlag") else [])
                     + [(_fw("papierkorb"), self.papierkorb, "gefahr", _fw("papierkorb_fotos"))])

    @staticmethod
    def schild(d, text, art):
        """Schritt 279: Befund als Schild im Textfeld („ ● identisch “) - Fläche nur hinter dem Text. Ein ✓/✗ am Anfang
        der Befundtexte fällt weg - der Punkt in der Ampelfarbe sagt es schon (Nutzer-Bild: „● ✗ Doppelt“)."""
        text = text[2:] if text[:2] in ("✓ ", "✗ ") else text
        d.insert("end", " ● ", f"punkt_{art}")
        d.insert("end", text + " ", f"schild_{art}")
        d.insert("end", "\n")

    def knoepfe(self, liste):
        S = gui_stil
        for text, befehl, art, hinweis, *gesperrt in liste:
            k = S.Knopf(self.aktionen, text, befehl, art=art, hinweis=hinweis)
            k.pack(side="left", padx=(0, 8))
            if gesperrt and gesperrt[0]:                    # Schritt 383 (Regel 9): nicht möglich -> ausgegraut
                k.sperren(True)
        for schl, befehl in (("oeffnen", lambda: self.oeffne_seite(0)), ("im_explorer", self.explorer),
                             ("abhaken", self.abhaken)):
            text, hinweis = _fw(schl, "text"), _fw(schl, "hinweis")
            # umrandete Knöpfe wie in Problemfotos/Tag-Editor (Designregel 9) - nicht als blaue Link-Schrift
            S.Knopf(self.aktionen, text, befehl, hinweis=hinweis).pack(side="left", padx=(0, 8))
        if getattr(self, "_unten", None) is not None:      # Schritt 279: Knöpfe je Eintrag verschieden - nachmessen
            self.fenster.update_idletasks()
            self._mindestgroesse()

    # ---------- Aktionen ----------
    def oeffne_seite(self, i):
        if self.seiten[i]:
            gui_system.oeffne(self.seiten[i])

    def explorer(self):
        m = self.markierte()
        if m:
            gui_problemfotos.im_explorer_zeigen([e["pfad"] for e in m])

    def _leer_gedrueckt(self, _e=None):
        self._leer_unten, self._leer_zuletzt = True, time.time()

    def _leertaste(self, _e=None):
        """Schritt 540: eine gehaltene Leertaste hakt nur einmal ab - Windows wiederholt den Tastendruck, solange sie unten ist.
        Kam das Loslassen nie an (Meldung dazwischen), gilt sie nach gut einer Sekunde ohne Wiederholung als losgelassen."""
        if not (self._leer_unten and time.time() - self._leer_zuletzt < 1.2):
            self.abhaken()

    def _noch_ungesehen(self):
        """Schritt 540 (Code-Prüfung): nach dem Abhaken ist gleich das nächste Paar gewählt (Schritt 539) - ein Doppelklick
        hätte es ungesehen mit abgehakt. Abhaken geht erst, wenn es kurz zu sehen war; selbst Gewähltes gleich."""
        wann, pfad = self._gesprungen
        return time.time() - wann < self.NACH_SPRUNG and [e["pfad"] for e in self.markierte()] == [pfad]

    def abhaken(self):
        m = self.markierte()
        if not m or self._noch_ungesehen():
            return
        alle = all(self.ist_geprueft(e) for e in m)
        for e in m:
            (self.geprueft.discard if alle else self.geprueft.add)(N.schluessel(e["pfad"]))
        self.abhaken_speichern()

    def abhaken_speichern(self):
        try:
            if getattr(self, "geprueft_fehler", None):
                raise self.geprueft_fehler
            N.speichere_geprueft(self.ordner, self.geprueft)
        except OSError as ex:
            messagebox.showerror(gui_einstellungen.TITEL, _fw("speichern_fehler", fehler=ex), parent=self.fenster)
        self.fuelle()
        self._seite_auffrischen()

    def _darf(self):
        if getattr(self, "_loescht", False) or (getattr(self.app, "lauf", None) and self.app.lauf.laeuft()):
            messagebox.showwarning(gui_einstellungen.TITEL, _fw("vorgang_laeuft"), parent=self.fenster)
            return False
        return True

    def _fragen(self, text):
        return messagebox.askyesno(gui_einstellungen.TITEL, text, parent=self.fenster, icon="warning")

    def _fertig(self, erledigt, fehler, protokoll=None, gesamt=None, ordner_weg=None, leere=0, nur_geloescht=False):
        dazu = " " + _fw("leere_weg", anzahl=leere) if leere else ""         # Schritt 523
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _fw("nicht_alles") + "\n\n" + "\n".join(fehler[:10])
                                 + ("\n\n" + dazu.strip() if dazu else ""),
                                 parent=self.fenster)
        elif gesamt and len(erledigt) < gesamt:                 # Schritt 479: angehalten - gelb (Regel 9)
            messagebox.showwarning(gui_einstellungen.TITEL, _fw("angehalten", anzahl=len(erledigt), gesamt=ft_zahlen.zahl(gesamt)) + dazu
                                   + (("\n\n" + _fw("fertig_liste", datei=os.path.basename(protokoll))) if protokoll else ""),
                                   parent=self.fenster)
        elif gesamt:                                            # Schritt 479: viele auf einmal - Ergebnis mit Liste
            # Schritt 522: dazu, ob der Ordner weg ist - blieb er (gesperrt, neue Datei darin), gelb (Regel 9)
            zeigen = messagebox.showwarning if ordner_weg is False else messagebox.showinfo
            zeigen(gui_einstellungen.TITEL, _fw("fertig_papierkorb", anzahl=len(erledigt)) + dazu
                                + ("" if ordner_weg is None else " " + (_fw("ordner_geloescht") if ordner_weg
                                                                         else _fw("ordner_geblieben")))
                                + (("\n\n" + _fw("fertig_liste", datei=os.path.basename(protokoll))) if protokoll else ""),
                                parent=self.fenster)
        self.neu_laden()
        self._seite_auffrischen()
        # Schritt 529: nach dem Löschen stimmt die übrige Prüfung noch (_seite_auffrischen führt die Zahl nach)
        if not nur_geloescht and hasattr(self.app, "pruefung_veraltet"):               # Schritt 441: gilt nicht mehr
            self.app.pruefung_veraltet()

    def _seite_auffrischen(self):
        if hasattr(self.app, "pruefung_abgleichen"):             # Schritt 529
            self.app.pruefung_abgleichen()
        if hasattr(self.app, "uebrig_zeigen"):
            try:
                self.app.uebrig_zeigen()
            except tk.TclError:
                pass

    def kopie_loeschen(self):
        m = [e for e in self.markierte() if e["gruppe"] == "konflikt"]
        if not m or not self._darf():
            return
        namen = "\n".join(e["datei"] for e in m[:8]) + ("\n…" if len(m) > 8 else "")
        if self._fragen(_fw("frage_kopien", anzahl=len(m), namen=namen)):
            self._fertig(*N.papierkorb([e["pfad"] for e in m]), nur_geloescht=True)

    def kopie_behalten(self):
        e = next(iter(self.markierte()), None)
        if not e or e["gruppe"] != "konflikt" or not self._darf():
            return
        o = os.path.basename(e.get("original") or N.ohne_zusatz(e["datei"]))
        da = bool(e.get("original") and os.path.isfile(e["original"]))
        text = _fw("kopie_schritte" if da else "kopie_umbenennen", original=o, kopie=e["datei"])
        if self._fragen(_fw("kopie_frage", text=text)):
            self._fertig(*N.kopie_behalten(self.ordner, e))

    def beide_behalten(self):
        e = next(iter(self.markierte()), None)
        if not e or e["gruppe"] != "konflikt" or not self._darf():
            return
        neu = N.beide_name(e)
        if self._fragen(_fw("beide_frage", kopie=e["datei"], neu=neu)):
            self._fertig(*N.beide_behalten(self.ordner, e, neu))   # Schritt 268/269: bestätigter Name

    def serie_umbenennen(self):
        e = next(iter(self.markierte()), None)
        if not e or e["gruppe"] != "serie" or not self._darf():
            return
        zeilen = "\n".join(f"{x['datei']}  →  {x.get('vorschlag')}" for x in [e] + (e.get("partner") or []))
        if self._fragen(_fw("serie_frage", zeilen=zeilen)):
            self._fertig(*N.serie_umbenennen(self.ordner, e))

    def umbenennen(self):
        e = next(iter(self.markierte()), None)
        if not e or not self._darf():
            return
        basis, ext = os.path.splitext(e["datei"])
        # Schritt 425: im Programmstil statt des Windows-Fensters mit „OK/Cancel“ (wie Schritt 367)
        neu = gui_stil.namen_fragen(self.fenster, _fw("umbenennen", "text").rstrip(" …"),
                                    _fw("neuer_name", datei=e["datei"], endung=ext), "", db.neuer_basisname(basis)[0],
                                    _fw("umbenennen", "text").rstrip(" …"), lambda t: t.strip() or None)
        if not neu:
            return
        if neu.lower().endswith(ext.lower()):
            neu = neu[:-len(ext)]
        fehler = N.name_pruefen(neu)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, fehler, parent=self.fenster)
            return
        self._fertig(*N.umbenennen(self.ordner, [(e["ordner"], e["datei"], neu + ext)]))

    # ---------- Schritt 383: In den Datumsordner verschieben ----------
    def zeige_datumsziele(self, d, e):
        """Zielordner unter dem Befund nennen („Ziel: 2020\\02 (nach Aufnahmedatum …)“) - bei widersprechendem
        Datum im Dateinamen beide. True, wenn verschoben werden kann."""
        ziele, widerspruch = N.datumsziele(self.ordner, e)
        moeglich = [z for z in ziele if not z["hier"]]
        d.insert("end", "\n" + _fw("ziel_titel") + "  ", "abschnitt")
        if not moeglich:
            d.insert("end", _fw("ziel_keins") + "\n", "grau")
            return False
        for i, z in enumerate(ziele):
            d.insert("end", ("" if i == 0 else "\t") + z["rel"], "wert")
            d.insert("end", "  " + _fw("ziel_" + z["quelle"], datum=z["datum"])
                     + ("  " + _fw("ziel_hier") if z["hier"] else "") + "\n", "grau")
        if widerspruch:
            d.insert("end", _fw("ziel_widerspruch") + "\n", "empf")
        return True

    def in_datumsordner(self):
        m = [e for e in self.markierte() if e["art"] == "datum_ordner"]
        if not m or not self._darf():
            return
        auftraege, offen = [], []
        if len(m) == 1:
            ziele, widerspruch = N.datumsziele(self.ordner, m[0])
            if widerspruch:                                  # nie blind: der Nutzer wählt
                aufnahme, name = ziele[0], ziele[1]
                wahl = gui_dialoge.dreifach_frage(
                    self.fenster, _fw("wahl_kopf", datei=m[0]["datei"]), [("text", _fw("ziel_widerspruch"))],
                    _fw("wahl_aufnahme", ordner=aufnahme["rel"]),
                    _fw("wahl_hier" if name["hier"] else "wahl_name", ordner=name["rel"]))
                if wahl is None:
                    return
                if not wahl and name["hier"]:                # Dateiname passt zum Ordner -> bleibt, gilt als geprüft
                    self.geprueft.add(N.schluessel(m[0]["pfad"]))
                    self.abhaken_speichern()
                    return
                auftraege = [(m[0], (aufnahme if wahl else name)["ordner"])]
            elif ziele and not ziele[0]["hier"]:
                auftraege = [(m[0], ziele[0]["ordner"])]
        else:
            for e in m:
                ziel = N.eindeutiges_ziel(self.ordner, e)
                (auftraege.append((e, ziel)) if ziel else offen.append(e))
            if not auftraege:
                messagebox.showwarning(gui_einstellungen.TITEL, _fw("verschieben_keins"), parent=self.fenster)
                return
            zeilen = "\n".join(f"{e['datei']}  →  {os.path.relpath(z, self.ordner)}" for e, z in auftraege[:8]) \
                + ("\n…" if len(auftraege) > 8 else "")
            abschnitte = [("text", zeilen)] + ([("text", _fw("verschieben_bleiben", anzahl=len(offen)))] if offen else [])
            if not gui_dialoge.rueckfrage(self.fenster, _fw("verschieben_kopf", anzahl=len(auftraege)), abschnitte,
                                          _fw("verschieben_ja")):
                return
        if not auftraege:
            return
        erledigt, fehler, doppelt = N.in_datumsordner(self.ordner, auftraege)
        if doppelt:
            namen = "\n".join(e["datei"] for e in doppelt[:8]) + ("\n…" if len(doppelt) > 8 else "")
            if gui_dialoge.rueckfrage(self.fenster, _fw("doppelt_kopf", anzahl=len(doppelt)), [("text", namen)],
                                      _fw("papierkorb"), symbol="warning"):
                _, f2 = N.papierkorb_eintraege(doppelt)         # Code-Review 387: Gegenstück noch einmal prüfen
                fehler = list(fehler) + list(f2)
        self._fertig(erledigt, fehler)

    def papierkorb(self):
        m = self.markierte()
        if not m or not self._darf():
            return
        if len(m) > 20 and all(e.get("art") == "duplikat" and e.get("original") for e in m):
            self.alle_in_papierkorb(m)              # Schritt 479: viele Duplikate - Rückfrage + Hintergrund
            return
        if m[0].get("art") == "aehnlich" and len(m) == 1:           # Schritt 530: mit Vergleich, was bleibt
            self._paar_loeschen(m)
            return
        if all(e.get("art") == "aehnlich" for e in m):
            self.aehnliche_in_papierkorb(m)
            return
        # gemischte Auswahl: Fotos mit eigenen Angaben nie nebenbei löschen
        m = [dict(e, nur_vollstaendig=True) if e.get("art") == "aehnlich" else e for e in m]
        namen = "\n".join(e["datei"] for e in m[:8]) + ("\n…" if len(m) > 8 else "")
        if self._fragen(_fw("papierkorb_frage", anzahl=len(m), namen=namen)):
            # Code-Review 386: Duplikate nur, solange die gleiche Datei noch da ist (nie beide Fassungen)
            erledigt, fehler = N.papierkorb_eintraege(m)
            N.papierkorb_protokoll(self.ordner, m, erledigt)       # Schritt 479: Liste des Gelöschten
            self._fertig(erledigt, fehler, nur_geloescht=True)

    def aehnliche_in_papierkorb(self, eintraege):
        """Schritt 530: gleiche Bilder gesammelt löschen - nur, wo die Fassung, die bleibt, alles enthält."""
        voll = [dict(e, nur_vollstaendig=True) for e in self.vollstaendige(eintraege)]
        if not self._darf():
            return
        if not voll:
            messagebox.showwarning(gui_einstellungen.TITEL, _fw("aehnlich", "keine_vollen"), parent=self.fenster)
            return
        self._paar_loeschen(voll, bleiben=sum(not self.ist_geprueft(e) for e in eintraege) - len(voll))

    def alle_in_papierkorb(self, eintraege):
        """Schritt 479 (Nutzer 19.12.2026: „das muss einfacher gehen“): alle offenen Duplikate einer Gruppe oder eines
        Ordners auf einmal - eine Rückfrage, dann im Hintergrund mit Fortschritt und „Anhalten“. Jede Datei nur, wenn
        ihr Gegenstück JETZT noch da und gleich ist (N.papierkorb_eintraege); danach Liste im Protokollordner."""
        if not eintraege or not self._darf():
            return
        ordner = sorted({self.wurzel_rel(e["ordner"]) for e in eintraege}, key=str.lower)
        groesse = foto_backups.groesse_text(N.papierkorb_groesse(eintraege))
        abschnitte = [("text", _fw("alle_frage", "text")),
                      ("punkte", [(True, _fw("alle_frage", "bleibt")), (True, _fw("alle_frage", "pruefung")),
                                  (True, _fw("alle_frage", "wieder", groesse=groesse)),
                                  (True, _fw("alle_frage", "liste")), (True, _fw("alle_frage", "leere"))]),
                      ("ordnerliste", ordner[:6])]
        if len(ordner) > 6:
            abschnitte.append(("klein", _fw("alle_frage", "weitere_ordner", anzahl=len(ordner) - 6)))
        abschnitte.append(("klein", _fw("alle_frage", "sync")))
        if not gui_dialoge.rueckfrage(self.fenster, _fw("alle_frage", "kopf", anzahl=len(eintraege)), abschnitte,
                                      _fw("alle_frage", "ja"), farbe=gui_system.WARN_ROT, symbol="warning"):
            return
        self._loesche_im_hintergrund(list(eintraege))

    @staticmethod
    def duplikat_paare(eintraege):
        return [e for e in eintraege if e.get("art") == "duplikat" and e.get("original") and os.path.isfile(e["original"])]

    def diese_behalten(self, i):
        """Schritt 528: Knopf unter Vorschau i - diese Datei bleibt, die andere kommt in den Papierkorb."""
        if self.behalten_eintrag:
            if i == 0:
                self.duplikate_behalten([self.behalten_eintrag])
            else:
                self._paar_loeschen([self.behalten_eintrag])

    def paar_abhaken(self):
        """Schritt 528: „Beide behalten“ - nichts löschen, das gezeigte Paar als geprüft abhaken."""
        if self.behalten_eintrag and not self._noch_ungesehen():
            self.geprueft.add(N.schluessel(self.behalten_eintrag["pfad"]))
            self.abhaken_speichern()

    def duplikate_behalten(self, eintraege):
        """Schritt 528 (Nutzer 28.12.2026: „Das muss im Programm einfacher gehen“): die Duplikate bleiben, ihre Originale
        kommen in den Papierkorb - eine Datei, mehrere oder ein ganzer Ordner."""
        behalten = {"art": eintraege[0]["art"], "original": {}, "dateien": {N.schluessel(e["pfad"]) for e in eintraege}}
        for e in eintraege:
            behalten["original"].setdefault(N.schluessel(e["original"]), e["pfad"])
        self._paar_loeschen(N.getauscht(eintraege), behalten)

    def _paar_loeschen(self, weg, behalten=None, bleiben=0):
        """Rückfrage und Löschen für Paare: weg[…]["pfad"] kommt in den Papierkorb, ["original"] bleibt."""
        if not weg or not self._darf():
            return
        n = len(weg)
        aehnlich = weg[0].get("art") == "aehnlich"               # Schritt 530
        punkte = [(True, _fw("aehnlich", "pruefung") if aehnlich else _fw("alle_frage", "pruefung")),
                  (True, _fw("alle_frage", "wieder", groesse=foto_backups.groesse_text(N.papierkorb_groesse(weg)))),
                  (True, _fw("alle_frage", "leere"))]
        if n == 1:
            rel = lambda p: os.path.normpath(os.path.join(self.wurzel_rel(os.path.dirname(p)), os.path.basename(p)))
            abschnitte = [("aenderungen", [(_fw("behalten", "bleibt"), rel(weg[0]["original"])),
                                           (_fw("behalten", "weg"), rel(weg[0]["pfad"]))]), ("punkte", punkte)]
        else:
            ordner = sorted({self.wurzel_rel(e["ordner"]) for e in weg}, key=str.lower)
            abschnitte = [("text", _fw("aehnlich", "viele") if aehnlich else _fw("behalten", "viele")), ("ordnerliste", ordner[:6])]
            if len(ordner) > 6:
                abschnitte.append(("klein", _fw("alle_frage", "weitere_ordner", anzahl=len(ordner) - 6)))
            abschnitte.append(("punkte", punkte + ([(False, _fw("aehnlich", "bleiben", anzahl=bleiben))] if bleiben else [])))
        # Schritt 530 (Nutzer: „als zusätzliche Option ‚vorhandene Tags löschen‘. Damit es neu getaggt werden kann“)
        taggbar = [e for e in weg if e["original"].lower().endswith(E.ENDUNGEN)]
        if taggbar:                                      # genannt wird, WELCHES Foto (Nutzer: „Wo wird das eindeutig erklärt?“)
            bleiben_tags = {N.schluessel(e["original"]) for e in taggbar}
            abschnitte.append(("haken", (_fw("neu_taggen", "text", anzahl=len(bleiben_tags),
                                                 datei=os.path.basename(taggbar[0]["original"])), self.neu_taggen, _fw("neu_taggen", "hinweis"))))
        abschnitte.append(("klein", _fw("alle_frage", "sync")))
        if not gui_dialoge.rueckfrage(self.fenster, _fw("aehnlich", "kopf", anzahl=n) if aehnlich and n > 1
                                      else _fw("behalten", "kopf", anzahl=n), abschnitte,
                                      # Nutzer 28.12.2026: „‚In den Papierkorb‘, wenn ich ‚diese behalten‘ anklicke? Verwirrend!“
                                      _fw("alle_frage", "ja") if aehnlich and n > 1 else _fw("behalten", "ja", anzahl=n),
                                      farbe=gui_system.WARN_ROT, symbol="warning"):
            return
        leeren = bool(taggbar) and self.neu_taggen.get()
        if leeren and not self._schreiben_bereit():      # vor dem Löschen klären, nicht danach
            return
        if n > 1:
            self._loesche_im_hintergrund(weg, behalten=behalten, leeren=leeren)
            return
        self.fenster.configure(cursor="watch")
        self.fenster.update_idletasks()
        try:                                             # eine Datei: gleich hier, ohne Fertig-Meldung
            erledigt, fehler = N.papierkorb_eintraege(weg)
            N.papierkorb_protokoll(self.ordner, weg, erledigt)
            if behalten:
                N.duplikate_umhaengen(self.ordner, behalten, erledigt)
            N.leere_ordner_entfernen(self.ordner, erledigt)
        finally:
            self.fenster.configure(cursor="")
        self._fertig(erledigt, fehler, nur_geloescht=True)
        if leeren:
            self.tags_leeren(weg, erledigt)

    def _schreiben_bereit(self):
        """Schritt 530: Einstellungen übernehmen wie der Tag-Editor (Sicherungsordner, ExifTool) - False + Meldung."""
        return self.app.tags_schreiben_bereit(self.fenster)

    def tags_leeren(self, weg, erledigt):
        """Schritt 530: nach dem Löschen Tags und Beschreibung der behaltenen Fotos entfernen - nur, wo die andere Fassung
        wirklich weg ist. Ein Foto gleich hier, viele als Aufgabe des Hauptfensters (Fortschritt, Stoppen)."""
        geloescht = {N.schluessel(p) for p in erledigt}
        pfade = list(dict.fromkeys(e["original"] for e in weg if N.schluessel(e["pfad"]) in geloescht
                                   and e["original"].lower().endswith(E.ENDUNGEN)))
        if not pfade:
            return
        erg = {}
        import ft_tageditor                              # erst hier: braucht den geladenen Kern (Programmversion)

        def arbeit(**k):
            erg["ok"], erg["fehler"] = ft_tageditor.editor_tags_leeren(self.ordner, pfade, **k)

        def danach():
            if not self.fenster.winfo_exists():
                return
            self.neu_laden()
            if erg.get("fehler", 1) or erg["ok"] < len(pfade):
                messagebox.showwarning(gui_einstellungen.TITEL, _fw("neu_taggen", "fehler", anzahl=len(pfade) - erg.get("ok", 0)),
                                       parent=self.fenster)
            else:
                self.quelle.configure(text=_fw("neu_taggen", "fertig", anzahl=erg["ok"]))
        if len(pfade) > 1:
            self.app._pruefung_bleibt = True
            self.app.tageditor_aufgabe(arbeit, _fw("neu_taggen", "aufgabe"), nach_ende=danach)
            return
        self.fenster.configure(cursor="watch")
        self.fenster.update_idletasks()
        try:
            arbeit(fortschritt=lambda *a, **k: None, abbruch=lambda: False)
        except Exception as ex:
            messagebox.showerror(gui_einstellungen.TITEL, _fw("neu_taggen", "nicht_bereit") + f"\n\n{ex}", parent=self.fenster)
            return
        finally:
            self.fenster.configure(cursor="")
        danach()

    def ordner_loeschen(self, ordner):
        """Schritt 522 (Nutzer 28.12.2026: „mir fehlt noch ‚gesamten Ordner löschen‘“): alle Duplikate im Ordner (Fotos und
        Videos, samt Unterordnern) in den Papierkorb, danach den leeren Ordner löschen. Liegt darin noch etwas anderes,
        bleibt der Ordner - dann nur die Duplikate anbieten."""
        if not self._darf():
            return
        teile = self._rel_teile(ordner)
        drin = [e for e in self.eintraege if e.get("art") == "duplikat" and e.get("original") and not self.ist_geprueft(e)
                and (self._rel_teile(e["ordner"]) or ())[:len(teile)] == teile and os.path.isfile(e["pfad"])]
        andere = N.ordner_andere_dateien(ordner, drin)
        if andere:
            # Schritt 523: Originale getrennt nennen - vorher stand auch bei ihnen „kein Duplikat bekannt“
            originale = {N.schluessel(e["original"]) for e in self.eintraege if e.get("art") == "duplikat" and e.get("original")}
            weitere = [r for r in andere if N.schluessel(os.path.join(ordner, r)) not in originale]
            n = len(andere) - len(weitere)
            abschnitte = [("punkte", ([(True, _fw("ordner_andere", "originale", anzahl=n))] if n else [])
                           + ([(True, _fw("ordner_andere", "bleiben", anzahl=len(weitere)))] if weitere else []))]
            if weitere:
                abschnitte += [("text", _fw("ordner_andere", "text")), ("text", "\n".join(weitere[:6]))]
            if len(weitere) > 6:
                abschnitte.append(("klein", _fw("ordner_andere", "weitere", anzahl=len(weitere) - 6)))
            if gui_dialoge.rueckfrage(self.fenster, _fw("ordner_andere", "kopf_originale") if n
                                      else _fw("ordner_andere", "kopf", anzahl=len(weitere)), abschnitte,
                                      _fw("ordner_andere", "ja"), farbe=gui_stil.TEXT, symbol="ampel_gelb"):
                self.alle_in_papierkorb(drin)
            return
        abschnitte = [("ordnerliste", [self.wurzel_rel(ordner)]),
                      ("text", _fw("ordner_frage", "text", anzahl=len(drin))),
                      ("punkte", [(True, _fw("alle_frage", "bleibt")), (True, _fw("alle_frage", "pruefung")),
                                  (True, _fw("alle_frage", "wieder", groesse=foto_backups.groesse_text(N.papierkorb_groesse(drin)))),
                                  (True, _fw("alle_frage", "liste"))]),
                      ("klein", _fw("alle_frage", "sync"))]
        if gui_dialoge.rueckfrage(self.fenster, _fw("ordner_frage", "kopf"), abschnitte, _fw("ordner_frage", "ja"),
                                  farbe=gui_system.WARN_ROT, symbol="warning"):
            self._loesche_im_hintergrund(drin, ordner)

    def _loesche_im_hintergrund(self, eintraege, ordner=None, behalten=None, leeren=False):
        """ordner (Schritt 522): danach auch den leeren Ordner löschen - nur, wenn jede Datei weg ist."""
        stand = {"fertig": 0, "ergebnis": None}
        self._loescht, self._loesch_stopp = True, False
        for k in self.aktionen.winfo_children():
            k.destroy()

        def anhalten():
            self._loesch_stopp = True
            stopp.sperren(True)
        stopp = gui_stil.Knopf(self.aktionen, _fw("anhalten", "text"), anhalten, art="stopp",
                               hinweis=_fw("anhalten", "hinweis"))
        stopp.pack(side="left", padx=(0, 8))
        # Schritt 525 (Nutzer 28.12.2026: „Fortschrittsbalken beim Löschen vieler Duplikate fehlt“): grüner Balken wie im
        # Hauptfenster, daneben die Restzeit - nach Datenmenge, weil vor jedem Löschen beide Dateien gelesen werden
        self.loesch_balken = balken = ttk.Progressbar(self.aktionen, mode="determinate", maximum=max(1, len(eintraege)),
                                                      length=gui_stil.px(260), style="Fort.Horizontal.TProgressbar")
        balken.pack(side="left", padx=(gui_stil.px(8), gui_stil.px(10)))
        self.loesch_rest = rest = tk.Label(self.aktionen, font=(gui_stil.SCHRIFT, 9), fg=gui_stil.GRAU, bg=gui_stil.BG)
        rest.pack(side="left")
        bytes_bis = [0]                         # bytes_bis[i] = Größe der ersten i Dateien (vor dem Löschen gemessen)
        for e in eintraege:
            bytes_bis.append(bytes_bis[-1] + N.papierkorb_groesse([e]))
        uhr, start = ft_zahlen.Restzeit(), time.time()

        def arbeit():
            try:
                stand["ergebnis"] = N.papierkorb_eintraege(
                    eintraege, fortschritt=lambda i, n: stand.__setitem__("fertig", i),
                    abbruch=lambda: self._loesch_stopp)
            except BaseException as e:          # jede Ausnahme melden
                stand["ergebnis"] = ([], [str(e)])
        import gc
        gc.collect()                            # Tk-Müll hier aufräumen, nicht im Hintergrund-Thread (Schritt 425)
        threading.Thread(target=arbeit, daemon=True).start()

        def pruefen():
            if stand["ergebnis"] is None:
                fertig, vergangen = stand["fertig"], time.time() - start
                self.info.configure(text=_fw("alle_laeuft", anzahl=ft_zahlen.zahl(fertig),
                                             gesamt=ft_zahlen.zahl(len(eintraege))))
                balken.configure(value=fertig)
                if bytes_bis[fertig] and vergangen >= self.RESTZEIT_AB and not self._loesch_stopp:
                    rest.configure(text=ft_zahlen.restzeit_text(uhr.schaetze(vergangen, bytes_bis[fertig], bytes_bis[-1])))
                elif self._loesch_stopp:
                    rest.configure(text="")
                self.fenster.after(200, pruefen)
                return
            self._loescht = False
            erledigt, fehler = stand["ergebnis"]
            protokoll = N.papierkorb_protokoll(self.ordner, eintraege, erledigt)
            if behalten:                                         # Schritt 528: Originale gelöscht, Liste nachziehen
                N.duplikate_umhaengen(self.ordner, behalten, erledigt)
            weg = N.ordner_entfernen(self.ordner, ordner) if ordner and not fehler and len(erledigt) == len(eintraege) else None
            leere = [] if ordner else N.leere_ordner_entfernen(self.ordner, erledigt)              # Schritt 523
            self._fertig(erledigt, fehler, protokoll=protokoll, gesamt=len(eintraege), ordner_weg=weg, leere=len(leere),
                         nur_geloescht=True)
            if leeren:
                self.tags_leeren(eintraege, erledigt)
        self.fenster.after(200, pruefen)

    def papierkorb_laeuft_melden(self):
        """Schritt 492 (Code-Prüfung): True + Hinweis, solange im Hintergrund Duplikate in den Papierkorb gehen - das
        Hauptfenster startet dann keinen KI-Lauf im selben Ordner."""
        if not getattr(self, "_loescht", False):
            return False
        messagebox.showwarning(gui_einstellungen.TITEL, _fw("vorgang_laeuft"), parent=self.fenster)
        return True

    def schliessen(self):
        if getattr(self, "_loescht", False):    # Schritt 479: erst anhalten lassen, dann schließen
            self._loesch_stopp = True
            messagebox.showwarning(gui_einstellungen.TITEL, _fw("erst_warten"), parent=self.fenster)
            return
        self.fenster.destroy()
        if getattr(self.app, "nacharbeiten_fenster", None) is self:
            self.app.nacharbeiten_fenster = None
        gui_dialoge.hauptfenster_zeigen(self.app)               # Schritt 309: zurück zum Hauptfenster
