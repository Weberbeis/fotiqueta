"""Fotiqueta: Hauptfenster - Seite „Technik & System“ (Programm, Sprache, Sprache der Tags).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 275 ein eigenes Modul (vorher in gui_haupt.py). Namen anderer Module
werden als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen. Die Texte stehen weiter in sprachen\\<kürzel>\\haupt.json.
"""
import ft_sprache                      # Texte des Hauptfensters (sprachen\<kürzel>\haupt.json)
import ft_inhalt                       # Schritt 239: Felder je Sprache der Tags
import ft_zahlen
import ft_beispielfotos                # Schritt 296: Anzahl und Größe für den Hinweis
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import gui_einstellungen
import gui_dialoge
import gui_stil


def _hs_text(*pfad, **werte):
    """Schritt 275 (Regel 8): Texte des Hauptfensters (sprachen\\<sprache>\\haupt.json), eigener Name je Modul."""
    return ft_sprache.text("haupt", *pfad, **werte)


class SeiteSystem:
    """Seite „Technik & System“ (Programm, Sprache, Sprache der Tags).

    Teil des Hauptfensters: App erbt davon (Schritt 275 aus gui_haupt.py ausgelagert)."""

    def baue_seite_system(self, werte):
        """Seite „Technik & System“: Einmal-Einstellungen (LM Studio & Modell-Parameter, Pfade - Schritt 152) und die
        Programm-Knöpfe des früheren Menüs „Einstellungen ▾“ (Schritt 151)."""
        S = gui_stil
        a = self.ansicht("system")
        rb = gui_stil.Rollbereich(a)
        rb.pack(fill="both", expand=True, padx=(S.px(24), S.px(16)), pady=(0, S.px(10)))
        self.system_inhalt = seite = rb.inhalt
        seite.columnconfigure(0, weight=1)
        seite.columnconfigure(1, weight=1)
        self.baue_technik(seite, werte)
        g = self.gruppe(seite, _hs_text("programm", "titel"), 2, "voll")
        gui_dialoge.Hinweis(g, _hs_text("programm", "hinweis"))
        k = tk.Frame(g, bg=S.KARTE)
        k.grid(row=0, column=0, columnspan=3, sticky="w")
        k.innen = k
        self._sprache_zeile(k.innen, werte)                    # Schritt 229 (Phase 3): Programmsprache
        self.programm_knoepfe = {}
        # Schritt 296, Nachtrag (Nutzer 08.12.2026: „wir sollten hier etwas Struktur einbauen“, Variante A): je Thema eine
        # Zeile mit Beschriftung links - wie „Pfade“ darüber; die Knopftexte sind dadurch kürzer („Sichern …“).
        # Zurücksetzen (rot) steht als letzter Knopf unten rechts, nicht mehr zwischen harmlosen Knöpfen.
        # Schritt 220: programm_knoepfe hat Schlüssel (vorher die Beschriftung)
        raster = tk.Frame(k.innen, bg=S.KARTE)
        raster.pack(anchor="w")
        self.programm_gruppen = {}
        for z, (gruppe, reihe) in enumerate((
                ("gruppe_umzug", (("export", self.alles_exportieren, "sekundaer"),           # Schritt 173
                                  ("import", self.alles_importieren, "sekundaer"))),
                ("gruppe_einstellungen", (("sichern", self.einstellungen_sichern, "sekundaer"),
                                          ("laden", self.einstellungen_laden, "sekundaer"),
                                          ("auto", self.auto_sicherungen_oeffnen, "sekundaer"))),
                ("gruppe_beispielfotos", (("beispiel_holen", self.beispielfotos_holen, "sekundaer"),
                                          ("beispiel_loeschen", self.beispielfotos_loeschen, "sekundaer"))),
                ("gruppe_sonstiges", (("bibliotheken", self.bibliotheken_oeffnen, "sekundaer"),
                                      ("verknuepfung_startmenue", lambda: self.verknuepfung_knopf("startmenue"), "sekundaer"),
                                      ("verknuepfung_desktop", lambda: self.verknuepfung_knopf("desktop"), "sekundaer"),
                                      ("zuruecksetzen", self.standardwerte, "gefahr"))))):
            l = ttk.Label(raster, text=_hs_text("programm", gruppe))
            l.grid(row=z, column=0, sticky="w", padx=(0, S.px(12)), pady=(0, S.px(6)))
            self.programm_gruppen[gruppe] = l
            zeile = tk.Frame(raster, bg=S.KARTE)
            zeile.grid(row=z, column=1, sticky="w", pady=(0, S.px(6)))
            for schl, befehl, art in reihe:
                text = "" if schl.startswith("verknuepfung_") else _hs_text("programm", schl)      # Schritt 451: wechselt
                knopf = gui_stil.Knopf(zeile, text, befehl, art=art,
                                       hinweis=self._programm_hinweis(schl))
                knopf.pack(side="left", padx=(0, S.px(8)), pady=2)
                self.programm_knoepfe[schl] = knopf
        self.verknuepfung_knoepfe_zeigen()                     # Schritt 451: „anlegen“ oder „entfernen“
        a.bind("<Map>", lambda e: self.verknuepfung_knoepfe_zeigen(), add="+")     # inzwischen im Explorer gelöscht?
        self.beispielfotos_knoepfe_zeigen()                    # „löschen“ nur, wenn der Ordner da ist
        tk.Label(k.innen, text=_hs_text("programm", "ein_fenster"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(anchor="w",
                                                                                               pady=(S.px(10), 0))

    def _programm_hinweis(self, schl):
        """Schritt 296: Hinweis (Tooltip) zu den Knöpfen der Beispielfotos; die übrigen Knöpfe erklärt der Hinweis
        der Gruppe."""
        if schl == "beispiel_holen":
            return _hs_text("programm", "beispiel_holen_hinweis", anzahl=ft_zahlen.zahl(ft_beispielfotos.ANZAHL_FOTOS),
                            groesse=ft_zahlen.zahl(round(ft_beispielfotos.GROESSE / 1048576)))
        if schl == "beispiel_loeschen":
            return _hs_text("programm", "beispiel_loeschen_hinweis")
        return None

    def _sprache_zeile(self, eltern, werte):
        """Schritt 229 (Phase 3): Auswahl der Programmsprache. Gespeichert wird das Kürzel (SPRACHE); die Oberfläche
        liest ihre Texte beim Start, deshalb gilt eine andere Sprache nach einem Neustart (Hinweis in der neuen
        Sprache)."""
        S = gui_stil
        namen = ft_sprache.namen()
        z = tk.Frame(eltern, bg=S.KARTE)
        # Schritt 296, Nachtrag 3 (Nutzer 08.12.2026): Häkchen „Sprache der Tags folgt …“ in derselben Zeile, dafür
        # mehr Abstand zu den Knopfzeilen darunter
        z.pack(anchor="w", pady=(0, S.px(18)))
        l = ttk.Label(z, text=_hs_text("sprache", "text"))
        l.pack(side="left", padx=(0, S.px(8)))
        self.vars["SPRACHE"] = tk.StringVar(value=werte.get("SPRACHE") or ft_sprache.SPRACHE)
        anzeige = tk.StringVar()
        box = ttk.Combobox(z, textvariable=anzeige, values=[n for _, n in namen], state="readonly", width=14)
        box.pack(side="left")
        tk.Label(z, text=_hs_text("sprache", "zusatz"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(
            side="left", padx=(S.px(10), 0))
        hinweis = next(f[3] for f in gui_einstellungen.FELDER if f[0] == "SPRACHE")
        for w in (l, box):
            gui_dialoge.Hinweis(w, hinweis)
        self.sprache_box = box

        def zeigen(*_):
            code = self.vars["SPRACHE"].get()
            anzeige.set(next((n for k, n in namen if k == code), code))

        def gewaehlt(_=None):
            code = next((k for k, n in namen if n == anzeige.get()), None)
            if not code or code == self.vars["SPRACHE"].get():
                return
            self.vars["SPRACHE"].set(code)
            gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
            if code != ft_sprache.SPRACHE:                     # Hinweis gleich in der gewählten Sprache
                # Schritt 250: folgt die Sprache der Tags, wechselt sie beim Neustart mit - das sagt der Hinweis
                schl = "neustart_tags" if self.vars["TAG_SPRACHE_FOLGT"].get() and code in ft_inhalt.verfuegbar() \
                    else "neustart"
                vorlage = ft_sprache.eintrag("haupt", "sprache", schl, sprache=code)
                messagebox.showinfo(gui_einstellungen.TITEL, ft_sprache.fuellen(
                    vorlage if isinstance(vorlage, str) else _hs_text("sprache", schl, sprache=anzeige.get()),
                    sprache=anzeige.get()))
        self.vars["SPRACHE"].trace_add("write", zeigen)
        box.bind("<<ComboboxSelected>>", gewaehlt)
        self.sprache_gewaehlt = gewaehlt                       # für Tests
        zeigen()

        # Schritt 250 (Nutzer 01.12.2026): Häkchen „Sprache der Tags folgt der Programmsprache“
        self.vars["TAG_SPRACHE_FOLGT"] = tk.BooleanVar(value=werte.get("TAG_SPRACHE_FOLGT") is True)
        h = ttk.Checkbutton(z, text=gui_einstellungen.BESCHRIFTUNG["TAG_SPRACHE_FOLGT"],
                            variable=self.vars["TAG_SPRACHE_FOLGT"], command=self.tag_sprache_folgt_geaendert)
        h.pack(side="left", padx=(S.px(28), 0))
        gui_dialoge.Hinweis(h, next(f[3] for f in gui_einstellungen.FELDER if f[0] == "TAG_SPRACHE_FOLGT"))
        self.tag_sprache_folgt_haken = h
        self.vars["TAG_SPRACHE_FOLGT"].trace_add("write", lambda *_: self.tag_sprache_sperre_zeigen())
        self.tag_sprache_sperre_zeigen()

    def tag_sprache_folgt_geaendert(self):
        """Schritt 250: Häkchen gesetzt -> Sprache der Tags gleich auf die Programmsprache, die gerade gilt (mit dem
        üblichen Hinweis); entfernt -> die Tag-Sprache bleibt, wie sie ist, und ist wieder frei wählbar."""
        s = gui_einstellungen.folgende_tag_sprache({"TAG_SPRACHE_FOLGT": bool(self.vars["TAG_SPRACHE_FOLGT"].get())})
        if s and s != self.vars["TAG_SPRACHE"].get() and self.tag_sprache_im_lauf_gesperrt():
            self.vars["TAG_SPRACHE_FOLGT"].set(False)      # Schritt 254: Häkchen zurück, Sprache bleibt
            return
        if s and s != self.vars["TAG_SPRACHE"].get():
            self.werte()                                   # Felder der bisherigen Sprache merken
            self.vars["TAG_SPRACHE"].set(s)
            self._zeige_sprachfelder(s)
            self.tag_sprache_gewechselt(s, dict(ft_inhalt.namen()).get(s, s))
        else:
            gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
