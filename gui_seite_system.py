"""Fotiqueta: Hauptfenster - Seite „Technik & System“ (Programm, Sprache, Sprache der Tags).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 275 ein eigenes Modul (vorher in gui_haupt.py). Namen anderer Module
werden als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen. Die Texte stehen weiter in sprachen\\<kürzel>\\haupt.json.
"""
import ft_sprache                      # Texte des Hauptfensters (sprachen\<kürzel>\haupt.json)
import ft_inhalt                       # Schritt 239: Felder je Sprache der Tags
import ft_zahlen
import ft_beispielfotos                # Schritt 296: Anzahl und Größe für den Hinweis
import ft_verknuepfung                 # Schritt 495: Fotiqueta Albums finden (Verknüpfung)
import Fotiqueta_kern as ft            # Schritt 495: ALBUMS_URL
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import gui_einstellungen
import gui_dialoge
import gui_stil
import gui_system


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
        seite.columnconfigure(0, weight=1, uniform="system")   # Schritt 495: beide Karten-Spalten gleich breit
        seite.columnconfigure(1, weight=1, uniform="system")
        self.baue_technik(seite, werte)
        # Schritt 495 (Nutzer 20.12.2026: „Mir gefällt die Seite nicht. Speziell der untere Bereich. Irgendwelche Buttons
        # in verschachtelter Anordnung“): statt EINER Karte „Programm“ mit Zeilen „Neuer Rechner:/Sonstiges:“ je Thema
        # eine eigene Karte wie „KI-Server“ und „Pfade“ darüber - fette Überschrift, ein Satz, wofür sie da ist, die
        # Knöpfe darunter; zwei Spalten, damit alles ohne Scrollen passt. „Zurücksetzen“ steht allein in einer
        # Karte, nicht neben harmlosen Knöpfen; seit Schritt 516 weiß wie die anderen, nur der Knopf ist rot (Nutzer
        # 27.12.2026: „Es ist kein Fehler. Nur den Button … bitte rot, als Warnung“). Weg: „Bibliotheken öffnen“ (steht schon bei „Pfade“)
        # und der Satz über das zweite Fenster.
        # Schritt 220: programm_knoepfe hat Schlüssel (vorher die Beschriftung); programm_gruppen: Karte je Thema
        self.programm_knoepfe, self.programm_gruppen = {}, {}
        g = self.programm_karte(seite, "sprache", 2, 0)
        self._sprache_zeile(g.inhalt, werte)                   # Schritt 229 (Phase 3): Programmsprache
        for schl, zeile, spalte, reihe in (
                ("starten", 2, 1, (("verknuepfung_startmenue", lambda: self.verknuepfung_knopf("startmenue"), "sekundaer"),
                                   ("verknuepfung_desktop", lambda: self.verknuepfung_knopf("desktop"), "sekundaer"))),
                ("umzug", 3, 0, (("export", self.alles_exportieren, "sekundaer"),           # Schritt 173
                                 ("import", self.alles_importieren, "sekundaer"))),
                ("einstellungen", 3, 1, (("sichern", self.einstellungen_sichern, "sekundaer"),
                                         ("laden", self.einstellungen_laden, "sekundaer"),
                                         ("auto", self.auto_sicherungen_oeffnen, "sekundaer"))),
                ("beispielfotos", 4, 0, (("beispiel_holen", self.beispielfotos_holen, "sekundaer"),
                                         ("beispiel_loeschen", self.beispielfotos_loeschen, "sekundaer"))),
                ("albums", 4, 1, (("albums", self.albums_klick, "sekundaer"),)),
                ("zuruecksetzen", 5, "voll", (("zuruecksetzen", self.standardwerte, "stopp"),))):
            g = self.programm_karte(seite, schl, zeile, spalte)
            knoepfe = tk.Frame(g.inhalt, bg=g.grund)
            knoepfe.pack(anchor="w")
            for k_schl, befehl, art in reihe:
                text = "" if k_schl.startswith("verknuepfung_") else _hs_text("programm", k_schl)   # Schritt 451: wechselt
                knopf = gui_stil.Knopf(knoepfe, text, befehl, art=art, hinweis=self._programm_hinweis(k_schl),
                                       grund=g.grund)
                knopf.pack(side="left", padx=(0, S.px(8)), pady=2)
                self.programm_knoepfe[k_schl] = knopf
        self.verknuepfung_knoepfe_zeigen()                     # Schritt 451: „anlegen“ oder „entfernen“
        a.bind("<Map>", lambda e: self.verknuepfung_knoepfe_zeigen(), add="+")     # inzwischen im Explorer gelöscht?
        self.beispielfotos_knoepfe_zeigen()                    # „löschen“ nur, wenn der Ordner da ist
        self.albums_knopf_zeigen()                             # Schritt 495: „Öffnen“ oder „Installieren …“
        a.bind("<Map>", lambda e: self.albums_knopf_zeigen(), add="+")             # inzwischen installiert?

    def albums_knopf_zeigen(self):
        """Schritt 495 (Nutzer 20.12.2026: „Und Fotiqueta Albums installieren“): ist Fotiqueta Albums da (Verknüpfung im
        Startmenü/auf dem Desktop), heißt der Knopf „Öffnen“, sonst „Installieren …“ (Download-Seite auf GitHub)."""
        knopf = getattr(self, "programm_knoepfe", {}).get("albums")
        if knopf is None:
            return
        schl = "albums_oeffnen" if ft_verknuepfung.albums_exe() else "albums_installieren"
        try:
            knopf.configure(text=_hs_text("programm", schl))
            if getattr(knopf, "hinweis", None) is None:
                knopf.hinweis = gui_dialoge.Hinweis(knopf, "-")
            knopf.hinweis.text = _hs_text("programm", schl + "_hinweis")
        except tk.TclError:
            pass

    def albums_klick(self):
        """Schritt 495: Fotiqueta Albums starten - oder, wenn es (noch) nicht da ist, seine Download-Seite öffnen."""
        exe = ft_verknuepfung.albums_exe()
        if exe:
            gui_system.oeffne(exe)
        else:
            gui_system.oeffne_adresse(ft.ALBUMS_URL)
        self.albums_knopf_zeigen()

    def programm_karte(self, seite, schl, zeile, spalte):
        """Schritt 495: Karte eines Themas auf „Technik & System“ - Überschrift, ein Satz (grau), darunter Platz für
        Knöpfe (.inhalt). „voll“ = über beide Spalten: Satz links, Knopf rechts."""
        S = gui_stil
        voll = spalte == "voll"
        g = ttk.LabelFrame(seite, text=_hs_text("programm", "karten", schl, "titel"),
                           style="Gruppe.TLabelframe")
        g.grid(row=zeile, column=0 if voll else spalte, columnspan=2 if voll else 1,
               sticky="nsew", padx=4, pady=3)
        g.grund = S.KARTE
        satz = _hs_text("programm", "karten", schl, "text")
        if satz:
            # width=1: der Satz bestimmt nie die Breite der Karte (sonst schaukeln Breite und Umbruch einander auf -
            # unter Windows hing test_v43 bei 1.000 Pixel Fensterbreite)
            l = tk.Label(g, text=satz, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=g.grund, justify="left",
                         anchor="w", width=1)
            # Karte über die ganze Breite: Satz links, Knopf rechts in einer Zeile (passt ohne Scrollen)
            l.pack(side="left", fill="x", expand=True) if voll else l.pack(anchor="w", fill="x", pady=(0, S.px(6)))
            l.bind("<Configure>", lambda e, l=l: self._satz_umbrechen(l, e.width), add="+")
        g.inhalt = tk.Frame(g, bg=g.grund)
        g.inhalt.pack(side="right") if voll else g.inhalt.pack(anchor="w", fill="x")
        self.programm_gruppen[schl] = g
        return g

    def _satz_umbrechen(self, label, breite):
        """Schritt 495: Satz einer Karte auf die zugeteilte Breite umbrechen - nur wenn sich etwas ändert."""
        neu = max(gui_stil.px(200), breite - 4)
        try:
            if int(float(str(label.cget("wraplength")) or 0)) != neu:
                label.configure(wraplength=neu)
        except (tk.TclError, ValueError):
            pass

    def _programm_hinweis(self, schl):
        """Schritt 296: Hinweis (Tooltip) zu den Knöpfen der Beispielfotos; die übrigen Knöpfe erklärt der Satz
        ihrer Karte (Schritt 495)."""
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
        z.pack(anchor="w")                                       # Schritt 495: eigene Karte „Sprache“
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
        h = ttk.Checkbutton(eltern, text=gui_einstellungen.BESCHRIFTUNG["TAG_SPRACHE_FOLGT"],
                            variable=self.vars["TAG_SPRACHE_FOLGT"], command=self.tag_sprache_folgt_geaendert)
        h.pack(anchor="w", pady=(S.px(6), 0))                  # Schritt 495: eigene Zeile (Karte halb so breit)
        gui_dialoge.Hinweis(h, next(f[3] for f in gui_einstellungen.FELDER if f[0] == "TAG_SPRACHE_FOLGT"))
        self.tag_sprache_folgt_haken = h
        # Schritt 581 (Nutzer 31.12.2026: „Wie könnte ich eine deutsche Programmsprache mit spanischen Tags machen?“): sagen, wo es weitergeht
        self.tag_sprache_weg = tk.Label(eltern, bg=S.KARTE, anchor="w", justify="left")
        self.tag_sprache_weg.pack(anchor="w", padx=(S.px(22), 0))
        self.tag_sprache_weg.bind("<Button-1>", self._zur_tag_sprache)
        self.vars["TAG_SPRACHE_FOLGT"].trace_add("write", lambda *_: self.tag_sprache_sperre_zeigen())
        self.tag_sprache_sperre_zeigen()

    def tag_sprache_weg_zeigen(self):
        """Schritt 581: Zeile unter dem Häkchen - mit Häkchen, wie man es trennt; ohne die geltende Sprache als Link zur Auswahl."""
        l = getattr(self, "tag_sprache_weg", None)
        if l is None:
            return
        S = gui_stil
        if self.tag_sprache_folgt():
            l.configure(text=_hs_text("sprache", "tags_trennen"), font=(S.SCHRIFT, 9), fg=S.GRAU, cursor="")
        else:
            v = self.vars.get("TAG_SPRACHE")
            code = v.get() if v is not None else ft_inhalt.sprache()
            l.configure(text=_hs_text("sprache", "tags_aendern", sprache=dict(ft_inhalt.namen()).get(code, code)),
                        font=(S.SCHRIFT, 9, "underline"), fg=S.AKZENT, cursor="hand2")

    def _zur_tag_sprache(self, _=None):
        """Schritt 581: Klick auf die Zeile - zur Auswahl „Sprache der Tags“ auf „Fotos taggen“."""
        if self.tag_sprache_folgt():
            return
        self.zeige_seite("taggen")
        box = getattr(self, "tag_sprache_box", None)
        if box is not None:
            box.focus_set()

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
