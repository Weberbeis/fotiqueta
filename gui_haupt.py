"""Fotiqueta: Hauptfenster (App): Aufbau, Kopf, Seitenleiste, Navigation, Bausteine, Prüfungen, Werkzeug-Seiten.

Seit Schritt 275 in Teilen: gui_seite_taggen (Seite „Fotos taggen“), gui_seite_system (Technik & System),
gui_lauf (Lauf, Fortschritt, Laufende), gui_datenpflege (Einstellungen sichern/laden, Umzug, Updates) - App erbt
von ihnen wie von den übrigen Seiten.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import threading
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_verknuepfung                 # Desktop-Verknüpfung (Schritt 75)
import ft_sprache                      # Schritt 206: Texte der Meldung „Neue Vorgaben“ (sprachen\<kürzel>\einstellungen.json)
import ft_inhalt                       # Schritt 239: Felder je Sprache der Tags
import ft_ordnerangaben                # Schritt 308: Stand „Ordner-Angaben“ in der Seitenleiste
import ft_alben                        # Schritt 340: Alben für ganze Ordner (Seite „Alben“)
import ft_verzeichnis                  # Schritt 371: Inhaltsverzeichnis öffnen (Hauptfenster, Laufende, Alben)
import uebergabe                       # Schritt 502: Übergabe von Fotiqueta Albums (nur ein Bilderordner)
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
import gui_problemfotos
import gui_tageditor
import gui_seite_einstellungen
import gui_seite_gesichter
import gui_seite_sicherungen
import gui_seite_bereinigen
import gui_tiere                       # Schritt 188: Seite „Haustiere“, Fenster „Tiere zuordnen“
import gui_seite_taggen                # Schritt 275: Teile des Hauptfensters (vorher in dieser Datei)
import gui_seite_system
import gui_lauf
import gui_datenpflege
import gui_uebersicht                  # Schritt 328: Fenster „Lauf-Übersicht“
import gui_seite_alben                 # Schritt 340: Seite „Alben“ (NACHARBEIT)
import gui_seite_verzeichnis           # Schritt 560: Seite „Inhaltsverzeichnis“ (NACHARBEIT)
import gui_seite_pruefen               # Schritt 430: Seite „Ordner prüfen“ (ORDNUNG)


KOPF_FELD_MINDESTBREITE = 240          # Schritt 278: Bilderordner/KI-Modell im Kopf nie schmaler (bei 100 %)
MINDESTBREITE_ZIEL = 1280               # Schritt 278: Fenster-Mindestbreite höchstens so breit (bei 100 %, test_v43)


def _hp_text(*pfad, **werte):
    """Schritt 220 (Regel 8): Texte des Hauptfensters (Datei sprachen\\<sprache>\\haupt.json)."""
    return ft_sprache.text("haupt", *pfad, **werte)


class App(gui_seite_einstellungen.SeiteEinstellungen, gui_seite_gesichter.SeiteGesichter,
          gui_tiere.SeiteHaustiere, gui_seite_sicherungen.SeiteSicherungen, gui_seite_bereinigen.SeiteBereinigen,
          gui_seite_taggen.SeiteTaggen, gui_seite_system.SeiteSystem, gui_lauf.LaufSteuerung,
          gui_datenpflege.Datenpflege, gui_seite_alben.SeiteAlben, gui_seite_pruefen.SeitePruefen,
          gui_seite_verzeichnis.SeiteVerzeichnis):   # Schritt 275: Teile ausgelagert; 340: Alben
    def __init__(self, root, einstellungs_pfad=None, uebergabe_start=None):
        self.root = root
        self.einstellungs_pfad = einstellungs_pfad
        self.lauf = gui_lauf.Lauf()
        self.vars = {}
        self.start_zeit = self.erstes_bild_zeit = None
        self.schliessen_nach_ende = False
        werte = gui_einstellungen.lade_einstellungen(einstellungs_pfad, start=True)
        if gui_einstellungen.LADE_FEHLER:                                  # Schritt 72: nicht still mit Standardwerten weitermachen
            meldung = gui_einstellungen.LADE_FEHLER
            root.after(400, lambda: messagebox.showwarning(gui_einstellungen.TITEL, meldung))
        # Schritt 206: neue Vorgaben nach einem Update melden bzw. erfragen (Listen gelten für DIESEN Start)
        self.vorgaben_meldung = (list(gui_einstellungen.VORGABEN_UEBERNOMMEN), list(gui_einstellungen.NEUE_VORGABEN))
        if any(self.vorgaben_meldung):
            root.after(700, self.vorgaben_melden)
        # Schritt 239: Felder je Sprache der Tags - die Felder zeigen die gewählte, die übrigen werden hier gemerkt
        self.sprach_werte = gui_einstellungen.sprach_werte(werte)
        werte = gui_einstellungen.fuer_tag_sprache(werte)

        root.title(gui_einstellungen.TITEL)
        self.symbol = gui_system.setze_symbol(root)
        root.protocol("WM_DELETE_WINDOW", self.beim_schliessen)
        # Schritt 151 (Umbau „Fotiqueta“, Schritt 3a): neue Oberfläche nach dem Prototyp ui_prototyp_fotiqueta.py
        # (vom Nutzer abgenommen) - Kopf mit Logo, helle Seitenleiste (Workflow / Werkzeuge / System), Seiten mit
        # Titel. Die Felder hängen weiter an self.vars[SCHLÜSSEL] (gespeicherte Einstellungen gelten weiter).
        gui_stil.richte_neuen_stil_ein(root)
        gui_stil.richte_lauf_knoepfe_ein()
        self.ansichten, self.nav, self.nav_zahl, self.aktive_seite = {}, {}, {}, None
        self.nav_hinweise = {}
        self.nav_stand, self.nav_arbeit = {}, None             # Schritt 442: Stand je Eintrag; wo gerade gearbeitet wird
        self.kopf_symbole = {}                                 # Schritt 164: Symbol im Seitenkopf
        self.ablagen, self.protokoll_offen, self.protokoll_kopf = {}, {}, {}
        self.werkzeug_teile, self.protokoll_manuell = {}, set()          # Schritt 159
        self.protokoll_durch_aufgabe = {}                                # Schritt 396: {Seite: vorher von Hand zu?}
        self.protokoll_ergebnis = {}                                     # Schritt 397: {Seite: Ergebnis neben „Protokoll anzeigen“}
        self.seiten, self.roll_seiten, self.bibliothek_infos = {}, {}, []
        self.hilfe_links, self.feld_widgets, self._baut_unter = {}, {}, None
        root.bind("<F1>", self.hilfe_oeffnen)            # Schritt 152: Hilfe zur sichtbaren Seite
        self.automatisch_eingeklappt = False
        self.gesichter_fenster = self.tageditor_fenster = self.problem_fenster = self.tiere_fenster = None
        self.nacharbeiten_fenster = None                    # Schritt 205
        self.uebersicht_fenster = None                      # Schritt 328
        self.kopf(werte)
        haupt = tk.Frame(root, bg=gui_stil.BG)
        haupt.pack(fill="both", expand=True)
        self.haupt = haupt
        self.seitenleiste(haupt)
        self.seiten_flaeche = tk.Frame(haupt, bg=gui_stil.BG)
        self.seiten_flaeche.pack(side="left", fill="both", expand=True)
        self.baue_ausgabe()                    # Fortschritt + Ausgaben: EIN Satz, wandert zur sichtbaren Seite
        self.baue_seite_pruefen(self.werkzeug_seite("pruefen", "Ordner prüfen"))            # Schritt 430
        self.baue_seite_ordnerangaben()                                                    # Schritt 307
        self.baue_seite_taggen(werte)
        self.baue_reiter_gesichter(self.werkzeug_seite("gesichter", "Gesichter"), werte)
        self.baue_seite_haustiere(self.werkzeug_seite("haustiere", "Haustiere"), werte)     # Schritt 188
        self.baue_seite_tageditor()
        self.baue_seite_alben()                                                            # Schritt 340
        self.baue_seite_verzeichnis(self.werkzeug_seite("verzeichnis", "Inhaltsverzeichnis"))    # Schritt 560
        self.baue_reiter_sicherungen(self.werkzeug_seite("sicherungen", "Sicherungen"), werte)
        self.baue_seite_bereinigen(self.werkzeug_seite("bereinigen", "Ordner bereinigen"))   # Schritt 158
        self.baue_seite_system(werte)
        self.backup_seite = self.seiten["Sicherungen"]
        self._sicherung_schild_verbinden()
        # Umbau-Schritt 4: „ALLE Tags ersetzen“ folgt dem Sicherungsordner (ausgrauen, Hinweis)
        self.vars["SICHERUNG_ORDNER"].trace_add("write", lambda *_: self.root.after_idle(self._modus_zeigen))
        self.vars["GPS_ZU_ORT_AUFLOESEN"].trace_add("write", lambda *_: self.root.after_idle(self._modus_zeigen))   # 418
        self._modus_zeigen()
        # Schritt 176: KI-Server (auch beim Laden/Importieren von Einstellungen)
        self.vars["KI_SERVER"].trace_add("write", lambda *_: self.root.after_idle(self._ki_server_zeigen))
        self.vars["KI_SERVER"].trace_add("write", lambda *_: self.root.after_idle(self.taggen_stand_zeigen))  # 308
        self.vars["BILD_ORDNER"].trace_add("write", lambda *_: self.workflow_stand_pruefen())             # 308
        self.workflow_stand_pruefen()
        # Schritt 288, Nachtrag 2: anderer Bilderordner - Zahlen und Ausgabe des letzten Laufs gelten nicht mehr
        self.vars["BILD_ORDNER"].trace_add("write", lambda *_: self.root.after_idle(self.ordner_gewechselt))
        self.vars["BILD_ORDNER"].trace_add("write", lambda *_: self.root.after_idle(self.pruefung_ordner_neu))   # 430
        self.root.after_idle(self.pruefung_ordner_neu)         # Schritt 529: gemerktes Ergebnis vom letzten Mal
        self._ki_server_zeigen()
        for k in ("GESICHTER_IM_LAUF", "GESICHTER_IM_VERGLEICH", "TIERE_IM_LAUF", "TIERE_IM_VERGLEICH"):   # Schritt 155/405
            self.vars[k].trace_add("write", lambda *_: self.gesichter_zeile_zeigen())
        self.gesichter_zeile_zeigen()
        self.zeige_seite("taggen")
        self.passe_fenstergroesse(haupt)
        self.fenster_platzieren()                        # Schritt 82: ganz sichtbar, letzte Ansicht
        # externe Prüfung 15.12.2026: gespeicherte Einstellungen gleich im Kern gelten lassen (ohne Fehlermeldung) -
        # bis zum ersten Lauf standen dort sonst die Standardwerte (Sicherungen, Rückfragen nannten falsche Ordner)
        try:
            gui_einstellungen.uebernehme_einstellungen(self.werte(), pruefe=())
        except Exception:
            pass
        self.root.after(200, self.pruefe_programme)
        self.root.after(100, self.lese_queue)
        self.root.after(1500, self.verknuepfung_beim_start)
        self.root.after(800, self.sicherungen_zahl_zeigen)   # Schritt 158: Zahl-Schild „Sicherungen“
        self.root.after(2500, self.nacht_lauf_melden)        # Schritt 332: Lauf vor dem Herunterfahren
        # Schritt 502: Übergabe von Fotiqueta Albums - beim Start mitgegeben (--ordner) oder vorher abgelegt (gleicher
        # Inhalt, nur einmal anwenden); bei offenem Fenster holt _uebergabe_horchen sie ab
        liegt = uebergabe.abholen("fotiqueta")
        if uebergabe_start or liegt:
            self.root.after(600, lambda: self.uebergabe_anwenden(uebergabe_start or liegt))
        self.root.after(1000, self._uebergabe_horchen)
        # Zahl-Schild „Gesichter“ beim Start (Schritt 162): ermittelt baue_reiter_gesichter nach 0,5 s - Schritt 169:
        # kein zweiter Aufruf hier (beide rechneten parallel denselben Stand)

    # ---------- Schritt 151: Gerüst der neuen Oberfläche ----------
    def kopf(self, werte):
        """Kopf: Logo + Name (so breit wie die Seitenleiste), Bilderordner, KI-Modell, Prüfen, Status-Schilder,
        rechts oben Anleitung/Neuigkeiten/Nach Updates suchen (Nutzer 27.11.2026)."""
        S = gui_stil
        k = tk.Frame(self.root, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND)
        k.pack(fill="x")
        self.kopf_rahmen = k
        links = tk.Frame(k, bg=S.KARTE, width=S.px(S.SEITENLEISTE_BREITE))
        links.pack(side="left", fill="y")
        links.pack_propagate(False)
        marke = tk.Frame(links, bg=S.KARTE)
        marke.pack(side="left", padx=(S.px(14), S.px(4)), pady=S.px(8))
        self.logo_bild = S.lade_logo(gui_system.symbol_pfad(), S.px(52))
        if self.logo_bild:
            tk.Label(marke, image=self.logo_bild, bg=S.KARTE).pack(side="left")
        txt = tk.Frame(marke, bg=S.KARTE)
        txt.pack(side="left", padx=(S.px(8), 0))
        tk.Label(txt, text=S.NAME, font=(S.SCHRIFT, 16, "bold"), fg=S.TITEL_BLAU, bg=S.KARTE).pack(anchor="w")
        # Schritt 252: längere Untertitel (Spanisch „el etiquetador de fotos local“) brechen um, statt abgeschnitten zu
        # werden - Platz = Breite der Seitenleiste minus Ränder und Logo
        frei = S.px(S.SEITENLEISTE_BREITE - 14 - 4 - 8 - 4) - (S.px(52) if self.logo_bild else 0)
        self.kopf_untertitel = tk.Label(txt, text=S.UNTERTITEL, font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE,
                                        justify="left", wraplength=max(frei, S.px(80)))
        self.kopf_untertitel.pack(anchor="w")

        # Schritt 278 (Nutzer 07.12.2026): die Links rechts oben stehen jetzt in der Zeile der ExifTool-Anzeige - die
        # Statusanzeige des KI-Servers hat oben die ganze Breite (spanisch „… no responde – inicie el servidor y luego
        # «Comprobar»“ nahm sonst den Feldern Bilderordner/KI-Modell den Platz: „C:\Us“). Felder mit Mindestbreite.
        mitte = tk.Frame(k, bg=S.KARTE)
        mitte.pack(side="left", fill="x", expand=True, padx=(S.px(24), S.px(16)), pady=S.px(8))
        mitte.columnconfigure(1, weight=1, minsize=S.px(KOPF_FELD_MINDESTBREITE))
        mitte.columnconfigure(4, weight=1)
        self.pfad_zeile(mitte, 0, "BILD_ORDNER", werte, _hp_text("kopf", "bilderordner"))
        self.ki_modell_label = ttk.Label(mitte, text=_hp_text("kopf", "ki_modell"))
        self.ki_modell_label.grid(row=1, column=0, sticky="w", pady=3)
        self.vars["MODELL"] = tk.StringVar(value=werte["MODELL"])
        # Schritt 127: beim Aufklappen die Liste neu holen (im Hintergrund heruntergeladene Modelle erschienen sonst
        # erst nach „Prüfen“ oder einem Neustart)
        self.modell_box = ttk.Combobox(mitte, textvariable=self.vars["MODELL"], postcommand=self.modelle_auffrischen)
        self.modell_box.grid(row=1, column=1, sticky="ew", padx=6, pady=3)
        # Schritt 317 (Nutzer 11.12.2026: „Ich habe ‚keine KI‘ gewählt! Was sehen wir?“): ohne KI statt des Modellnamens
        # ein grauer Hinweis an derselben Stelle - das gewählte Modell bleibt gemerkt, falls die KI wieder an geht
        self.modell_aus_hinweis = tk.Label(mitte, text=_hp_text("kopf", "ohne_ki"), font=(S.SCHRIFT, 10), fg=S.GRAU,
                                           bg=S.KARTE, anchor="w")
        self.modell_aus_hinweis.grid(row=1, column=1, sticky="ew", padx=8, pady=3)
        self.modell_aus_hinweis.grid_remove()
        gui_dialoge.Hinweis(self.modell_box, next(f[3] for f in gui_einstellungen.FELDER if f[0] == "MODELL"))
        # Nutzer 27.11.2026: Klick ins Feld öffnet die Liste (vorher nur der kleine Pfeil); Tippen geht weiter, nach
        # Esc bzw. dem Schließen der Liste. Nach der Auswahl keine Markierung (blieb grau stehen).
        self.modell_box.bind("<ButtonRelease-1>", self._modell_klick, add="+")
        self.modell_box.bind("<<ComboboxSelected>>", lambda e: (self.modell_box.selection_clear(),
                                                                self.modell_box.icursor("end")), add="+")
        # Schritt 313 (Nutzer 11.12.2026: „nicht ‚Prüfen‘ sondern ‚Auswählen‘ und dann gibt es ‚Ohne lokale KI verwenden‘“):
        # kleine Auswahl LM Studio / Ollama / ohne KI mit Modell; „Übernehmen“ prüft neu wie früher „Prüfen“
        self.ki_auswahl_knopf = ttk.Button(mitte, text=_hp_text("kopf", "auswaehlen"), command=self.ki_auswaehlen)
        self.ki_auswahl_knopf.grid(row=1, column=2, sticky="ew", pady=3)
        # Schritt 480 (Nutzer 19.12.2026: „‚Exiftool‘ oben neben Ordner und KI-Verbindung unten, neben KI-Modell.
        # Anleitung, Neuigkeiten und Updates dann neben Exiftool“): jedes Schild in der Zeile, zu der es gehört - die
        # KI-Anzeige behält die ganze restliche Breite (Schritt 278: lange spanische Texte)
        self.lm_status = tk.Label(mitte, font=(S.SCHRIFT, 8, "bold"), padx=8, pady=3, anchor="w")
        self.lm_status.grid(row=1, column=3, columnspan=2, sticky="w", padx=(S.px(12), 0), pady=3)
        self.et_status = tk.Label(mitte, font=(S.SCHRIFT, 8, "bold"), padx=8, pady=3, anchor="w")
        self.et_status.grid(row=0, column=3, sticky="w", padx=(S.px(12), 0), pady=3)
        self.lm_status.hinweis = gui_dialoge.Hinweis(self.lm_status, _hp_text("schild", "ki_hinweis"))
        self.et_status.hinweis = gui_dialoge.Hinweis(self.et_status, _hp_text("schild", "exiftool_hinweis"))
        self._schild(self.lm_status, _hp_text("schild", "ki_wird_geprueft"), "grau")
        self._schild(self.et_status, _hp_text("schild", "exiftool_wird_geprueft"), "grau")
        # Doku-Links (öffnen die Datei neben der EXE, sonst die Fassung auf GitHub). Schritt 77: ohne Dateiformat.
        self.doku_links = {}
        zeile = tk.Frame(mitte, bg=S.KARTE)
        zeile.grid(row=0, column=4, sticky="e", padx=(S.px(12), 0))
        self.kopf_links = zeile
        auf_github = _hp_text("links", "auf_github") if getattr(ft, "PROJEKT_URL", "") else ""
        links_ = [(titel, lambda e, p=praefix: gui_system.oeffne_dokument(p),
                   _hp_text("links", "oeffnen", titel=titel, github=auf_github),
                   # Anzeige wie im Prototyp: „Neuigkeiten“ statt „Release Notes“ (Schlüssel in doku_links bleibt);
                   # Schritt 220: erkannt am Dateinamen, nicht am Anzeigetext
                   _hp_text("links", "neuigkeiten") if praefix.startswith("Release_Notes") else titel)
                  for titel, praefix in gui_system.DOKUMENTE.items()]
        if getattr(ft, "PROJEKT_URL", ""):
            updates = _hp_text("links", "updates")
            links_.append((updates, lambda e: self.nach_updates_suchen(), _hp_text("links", "updates_hinweis"), updates))
        for titel, aktion, hinweis, anzeige in links_:
            link = tk.Label(zeile, text=anzeige, fg=S.AKZENT, bg=S.KARTE,
                            cursor="hand2",
                            font=(S.SCHRIFT, 9, "underline"))
            link.pack(side="left", padx=(S.px(12), 0))
            link.bind("<Button-1>", aktion)
            link.aktion = aktion                  # für Tests (Klicks erreichen ein verstecktes Fenster nicht)
            link.hinweis = gui_dialoge.Hinweis(link, hinweis)
            self.doku_links[titel] = link

    def _schild(self, label, text, art):
        """Farbiges Status-Schild im Kopf: ok (grün), fehler (rot), warn (orange), grau (wird geprüft)."""
        S = gui_stil
        if label is getattr(self, "lm_status", None):          # Schritt 480: merken - auf Seiten ohne KI grau
            self._lm_art, self._lm_text = art, text
            if self.aktive_seite not in (None,) + self.KI_SEITEN:
                art = "grau"
                if text == _hp_text("schild", "ki_aus"):        # „Auswählen …“ ist dort grau - nur „Ohne KI“
                    text = _hp_text("schild", "ki_aus_kurz")
        fg, bg = {"ok": (S.GRUEN, S.GRUEN_HELL), "fehler": (S.ROT, S.ROT_HELL), "warn": (S.WARN, S.WARN_HELL),
                  "grau": (S.GRAU, "#eef1f6")}[art]
        label.configure(text="● " + text, fg=fg, bg=bg)

    def seitenleiste(self, eltern):
        """Helle Seitenleiste (Nutzer 27.11.2026): WORKFLOW / WERKZEUGE oben, SYSTEM unten, aktiver Eintrag blau."""
        S = gui_stil
        rahmen = tk.Frame(eltern, bg=S.SEITE_LINIE, width=S.px(S.SEITENLEISTE_BREITE) + 1)
        rahmen.pack(side="left", fill="y")
        rahmen.pack_propagate(False)
        sl = tk.Frame(rahmen, bg=S.SEITE)
        sl.pack(side="left", fill="both", expand=True, padx=(0, 1))      # 1 px Linie zum Inhalt
        unten = tk.Frame(sl, bg=S.SEITE)
        unten.pack(side="bottom", fill="x", pady=(0, S.px(14)))
        vorher = None
        for schl, symbol, titel, _, gruppe in S.SEITEN:
            ziel = unten if gruppe == "system" else sl                 # Schritt 212: Gruppe ist ein Schlüssel
            if gruppe != vorher:
                if vorher is not None:
                    tk.Frame(ziel, bg=S.SEITE_LINIE, height=1).pack(fill="x", padx=S.px(16),
                                                                    pady=(S.px(12) if ziel is sl else 0, 0))
                tk.Label(ziel, text=S.GRUPPEN.get(gruppe, gruppe), font=(S.SCHRIFT, 8, "bold"), fg=S.SEITE_TITEL, bg=S.SEITE,
                         anchor="w").pack(fill="x", padx=S.px(20), pady=(S.px(16) if ziel is sl else S.px(12), S.px(6)))
                vorher = gruppe
            self.nav_eintrag(ziel, schl, symbol, titel)
        # Schritt 560 (Nutzer 31.12.2026: „Ist das mit der Höhe vom Menü links ein Problem?“): reicht die Höhe nicht (kleiner
        # Bildschirm, große Skalierung), rücken Einträge und Überschriften zusammen - „Technik & System“ bleibt zu sehen
        self.nav_leiste, self.nav_enge, self._nav_auftrag = (rahmen, sl, unten), 0, None
        rahmen.bind("<Configure>", self._nav_hoehe_neu)

    NAV_ENGE = ((1, 1), (2, 5), (0, 1))                # Abstände mal so viel: normal, etwas weniger als halb, keine

    def _nav_hoehe_neu(self, e):
        """Erst im Leerlauf und nie zweimal vorgemerkt - Umpacken mitten in der Größenänderung stört Tk."""
        if e.height > 1 and self._nav_auftrag is None:
            def jetzt():
                self._nav_auftrag = None
                self.nav_hoehe_anpassen(self.nav_leiste[0].winfo_height())
            self._nav_auftrag = self.root.after_idle(jetzt)

    def _nav_abstaende(self):
        """[(Element, Abstand oben, unten)] - so, wie sie beim Aufbau gesetzt wurden (einmal gemerkt)."""
        if not getattr(self, "_nav_normal", None):
            _rahmen, sl, unten = self.nav_leiste
            self._nav_normal = []
            for w in [unten] + [w for w in sl.winfo_children() if w is not unten] + unten.winfo_children() \
                    + [s for _z, s, _t in self.nav.values()]:
                p = w.pack_info()["pady"]
                p = p if isinstance(p, tuple) else (p, p)
                self._nav_normal.append((w, int(p[0]), int(p[1])))
        return self._nav_normal

    def nav_bedarf(self, stufe):
        """Höhe, die die Seitenleiste mit diesen Abständen braucht - gerechnet, nicht ausprobiert (sonst flackert sie)."""
        mal, durch = self.NAV_ENGE[stufe]
        rand = {str(w): oben * mal // durch + unten * mal // durch for w, oben, unten in self._nav_abstaende()}
        eintrag = {str(z): max(s.winfo_reqheight() + rand[str(s)], t.winfo_reqheight()) + 2 * int(str(z.cget("highlightthickness")))
                   for z, s, t in self.nav.values()}
        symbole = {str(s) for _z, s, _t in self.nav.values()} | {str(self.nav_leiste[2])}
        return rand[str(self.nav_leiste[2])] + sum(eintrag.get(str(w), w.winfo_reqheight()) + rand[str(w)]
                                                   for w, _o, _u in self._nav_abstaende() if str(w) not in symbole)

    def nav_hoehe_anpassen(self, hoehe):
        try:
            stufe = next((i for i in range(len(self.NAV_ENGE)) if self.nav_bedarf(i) <= hoehe), len(self.NAV_ENGE) - 1)
            if stufe != self.nav_enge:
                self.nav_enge = stufe
                mal, durch = self.NAV_ENGE[stufe]
                for w, oben, unten in self._nav_abstaende():
                    w.pack_configure(pady=(oben * mal // durch, unten * mal // durch))
        except (tk.TclError, KeyError):
            pass

    def nav_eintrag(self, eltern, schl, symbol, titel):
        S = gui_stil
        z = tk.Frame(eltern, bg=S.SEITE, cursor="hand2", takefocus=1, highlightthickness=1,
                     highlightbackground=S.SEITE, highlightcolor=S.AKZENT)
        z.pack(fill="x", padx=S.px(12), pady=1)
        symbol, schrift = S.seiten_symbol(eltern, schl, symbol, 12)    # Schritt 163: echtes Zahnrad statt „Blume“
        breite = 3 if schrift[0] == S.SCHRIFT else S.symbol_breite(eltern, schrift)
        s = tk.Label(z, text=symbol, font=schrift, fg=S.SEITE_TEXT, bg=S.SEITE, width=breite)
        s.pack(side="left", pady=S.px(6))
        t = tk.Label(z, text=titel, font=(S.SCHRIFT, 10), fg=S.SEITE_TEXT, bg=S.SEITE, anchor="w")
        t.pack(side="left", fill="x", expand=True)
        zahl = tk.Label(z, font=(S.SCHRIFT, 8, "bold"), fg=S.AKZENT, bg="white", padx=6)   # Zahl-Schild (später)
        zahl.hinweis = gui_dialoge.Hinweis(zahl, " ")                     # Schritt 402: sagt, was noch offen ist
        zahl.hinweis.text = ""
        zahl.bind("<Button-1>", lambda e, k=schl: self.nav_geklickt(k), add="+")
        for w in (z, s, t):
            w.bind("<Button-1>", lambda e, k=schl: self.nav_geklickt(k))
            w.bind("<Enter>", lambda e, k=schl: self.nav_farbe(k, hover=True))
            w.bind("<Leave>", lambda e, k=schl: self.nav_farbe(k))
        z.bind("<Return>", lambda e, k=schl: self.nav_geklickt(k))
        z.bind("<space>", lambda e, k=schl: self.nav_geklickt(k))
        self.nav[schl] = (z, s, t)
        self.nav_zahl[schl] = zahl

    def nav_geklickt(self, schl):
        """Klick in der Seitenleiste: Seite zeigen; „Ordner-Angaben“ öffnet dazu gleich ihr Fenster (Schritt 307,
        Nutzer 11.12.2026: „Der Eintrag ‚Ordner-Angaben‘ in der Seitenleiste würde nur dieses Fenster öffnen“)."""
        self.zeige_seite(schl)
        if schl == "ordnerangaben":
            self.ordner_angaben_oeffnen()
        elif schl == "tageditor":               # Schritt 312 (Nutzer 11.12.2026: „Bitte direkt öffnen“)
            self.tageditor_oeffnen()

    def nav_farbe(self, schl, hover=False):
        S = gui_stil
        z, s, t = self.nav[schl]
        aktiv = schl == self.aktive_seite
        bg = S.SEITE_AKTIV if aktiv else S.SEITE_HOVER if hover else S.SEITE
        # Schritt 491 (Nutzer 19.12.2026: „Es sollte das ganze Feld ‚Ordner prüfen‘ gelb werden, nicht nur das kleine
        # Symbol“): der Eintrag der angehaltenen Arbeit ganz in Infogelb; ist es die offene Seite, mit gelbem Rand und fett
        pausiert = schl == getattr(self, "nav_arbeit", None) and bool(getattr(ft, "LAUF_PAUSE", False))
        if pausiert:
            bg = "#f9edb8" if hover and not aktiv else S.GELB_HELL
        for w in (z, s, t):
            w.configure(bg=bg)
        z.configure(highlightbackground=S.GELB if pausiert and aktiv else bg)
        if pausiert:
            s.configure(fg=S.GELB_SCHRIFT)
            t.configure(fg=S.GELB_SCHRIFT, font=(S.SCHRIFT, 10, "bold" if aktiv else "normal"))
            return
        # Schritt 308 (Nutzer: „Natürlich ‚ohne KI‘ berücksichtigt“): ohne KI wirkt „Fotos taggen“ nur eingeschränkt
        # (nur analysieren) - Eintrag ausgegraut wie alles, was im gewählten Modus nicht wirkt (Designregel 9)
        aus = schl == "taggen" and hasattr(self, "ki_aus") and "KI_SERVER" in getattr(self, "vars", {}) and self.ki_aus()
        farbe = "white" if aktiv else (S.HELLGRAU if aus else S.SEITE_TEXT)
        s.configure(fg=farbe)
        t.configure(fg=farbe, font=(S.SCHRIFT, 10, "bold" if aktiv else "normal"))

    def setze_nav_zahl(self, schl, zahl, erledigt=False, offen="", hinweis=None):
        """Kleines Zahl-Schild in der Seitenleiste (z. B. Anzahl gesicherter Läufe); 0/None = ausblenden.
        Schritt 308 (Nutzer 11.12.2026: „im Workflow sollte auch angezeigt werden, wo man sich befindet“ – Stand je
        Schritt): erledigt=True und keine Zahl -> grünes „✓“.
        Schritt 402 (Nutzer 16.12.2026: „sehen, dass hier noch Änderungen ‚offen‘ sind. So ähnlich wie die grünen Haken“):
        offen = Satz, was noch in die Fotos zu schreiben ist -> gelbes „!“ mit dem Satz als Hinweis.
        Schritt 442: Wird dort gerade gearbeitet, steht ein blaues „…“ - der Stand kommt danach wieder."""
        l = self.nav_zahl.get(schl)
        if l is None:
            return
        self.nav_stand[schl] = (zahl, erledigt, offen)
        if hinweis is not None:                                 # Schritt 529: woraus sich die Zahl zusammensetzt
            self.nav_hinweise[schl] = hinweis
        S = gui_stil
        arbeit = schl == self.nav_arbeit
        # Schritt 489 (Nutzer 19.12.2026: „Wo habe ich ‚Pause‘ gedrückt?“): in der Pause „⏸“ statt „…“
        pausiert = arbeit and bool(getattr(ft, "LAUF_PAUSE", False))
        l.hinweis.text = _hp_text("nav_pause" if pausiert else "nav_arbeit") if arbeit else offen or (self.nav_hinweise.get(schl, "") if zahl else "")
        if schl in self.nav and (pausiert or getattr(l, "_war_pausiert", False)):
            self.nav_farbe(schl)                                # Schritt 491: ganzer Eintrag gelb bzw. wieder normal
        l._war_pausiert = pausiert
        if zahl or erledigt or offen or arbeit:
            if arbeit:                                          # Schritt 490: Pause gezeichnet (Zeichen „⏸“ zu eng)
                if pausiert:                                    # Schritt 490: gelb wie „!“ (Nutzer: „Infogelb“)
                    l.configure(text="", image=S.pause_symbol(S.GELB_SCHRIFT, S.px(10)), fg=S.GELB_SCHRIFT,
                                bg=S.GELB_HELL, width=S.px(18))
                else:
                    l.configure(text="…", image="", fg=S.AKZENT, bg=S.AKZENT_HELL, width=2)
            elif offen:
                l.configure(text="!", image="", fg=S.GELB_SCHRIFT, bg=S.GELB_HELL, width=2)   # Schritt 404: so groß wie ✓
            elif zahl:
                l.configure(text=ft_zahlen.zahl(zahl), image="", bg="white", width=0,
                            fg=S.GRAU if schl == "sicherungen" else S.AKZENT)      # Schritt 538: dort ist nichts zu tun - grau
            else:
                l.configure(text="✓", image="", fg=S.GRUEN, bg=S.GRUEN_HELL, width=2)
            l.pack(side="right", padx=(0, self._nav_zahl_abstand(schl, l)))
        elif l.winfo_manager():
            l.pack_forget()

    def nav_arbeit_zeigen(self, schl=None):
        """Schritt 442 (Nutzer 17.12.2026: grüner Haken, während geschrieben wird - „eher etwas, was ‚Bearbeitung‘
        verdeutlicht“): blaues „…“ beim Eintrag, auf dessen Seite gerade gearbeitet wird; None = fertig."""
        alt, self.nav_arbeit = self.nav_arbeit, schl
        for k in {alt, schl} - {None}:
            self.setze_nav_zahl(k, *self.nav_stand.get(k, (0, False, "")))
        self.status_knoepfe_zeigen()                            # Schritt 489

    def status_knoepfe_zeigen(self):
        """Schritt 489: kleine Knöpfe neben der Statuszeile - nur, solange etwas läuft und man NICHT auf der Seite ist, auf
        der gearbeitet wird (dort stehen die großen Knöpfe). „⏸ Pause“ nur bei Aufgaben, die eine Pause kennen; in der
        Pause „▶ Fortsetzen“ (blau)."""
        sk = getattr(self, "status_knoepfe", None)
        if sk is None:
            return
        try:
            laeuft = self.lauf.laeuft() and not self.lauf.stopp_gewuenscht
            if not laeuft or (self.aktive_seite == getattr(self, "nav_arbeit", None)
                              and not getattr(self, "aufgabe_stopp_unten", False)):
                sk.grid_remove()
                return
            pausiert = bool(getattr(ft, "LAUF_PAUSE", False))
            p = self.status_pause
            if getattr(self, "aufgabe_pausierbar", False):
                gui_stil.knopf_fest(p, _hp_text("fortsetzen" if pausiert else "pause"),      # Schritt 490/491
                                    [_hp_text("pause"), _hp_text("fortsetzen")], None if pausiert else gui_stil.pause_symbol())
                p.farbe("primaer" if pausiert else "pause")
                if not p.winfo_manager():
                    p.pack(side="left", padx=(0, gui_stil.px(6)), before=self.status_stopp)
            else:
                p.pack_forget()
            sk.grid()
        except tk.TclError:
            pass

    def _nav_zahl_abstand(self, schl, l):
        """Schritt 427 (Windows-Test 17.12.2026: „19“ neben «Copias de seguridad» abgeschnitten): reicht der Platz neben
        einem langen Titel nicht, wird das Zahl-Schild schmaler. Gerechnet mit fettem Titel (aktive Seite), damit es beim
        Seitenwechsel nicht springt. -> Abstand zum rechten Rand."""
        S = gui_stil
        z, s, t = self.nav[schl]
        titel = tkfont.Font(root=z, font=(S.SCHRIFT, 10, "bold")).measure(t.cget("text")) + t.winfo_reqwidth() \
            - tkfont.Font(root=z, font=t.cget("font")).measure(t.cget("text"))
        platz = S.px(S.SEITENLEISTE_BREITE) - 2 * S.px(12) - 2 - s.winfo_reqwidth() - titel
        # Schritt 428: fünfstellige Zahlen („34.527“ bei „Ordner bereinigen“) - zuletzt auch ohne Rand und kleiner
        for innen, rand, groesse in ((6, S.px(10), 8), (3, S.px(4), 8), (1, S.px(2), 8), (0, S.px(2), 7)):
            l.configure(padx=innen, font=(S.SCHRIFT, groesse, "bold"), borderwidth=1 if groesse == 8 else 0)
            if l.winfo_reqwidth() + rand <= platz:
                break
        return rand

    # ---------- Schritt 308: Stand der Workflow-Schritte in der Seitenleiste
    def workflow_stand_pruefen(self, _e=None):
        """Im Hintergrund für den Bilderordner prüfen: Dateinamen noch zu bereinigen (+ Übriggebliebenes) und ob es
        Ordner-Angaben gibt. Ergebnis holt workflow_stand_holen im Hauptthread ab (tk nur dort)."""
        if getattr(self, "_wf_warten", None):
            try:
                self.root.after_cancel(self._wf_warten)
            except tk.TclError:
                pass
        try:
            self._wf_warten = self.root.after(600, self._workflow_stand_starten)
        except tk.TclError:
            pass

    def _workflow_stand_starten(self):
        self._wf_warten = None
        # Schritt 321 (Code-Prüfung): nie zwei Durchsuchungen des Archivs zugleich - läuft schon eine, wird danach
        # einmal neu geprüft (vorher startete jeder Seitenwechsel eine weitere; bei großen Archiven auf OneDrive/NAS
        # liefen mehrere komplette Durchläufe parallel, und eine veraltete Antwort konnte die neue verdrängen)
        if getattr(self, "_wf_laeuft", False):
            self._wf_nochmal = True
            return
        ordner = self.vars["BILD_ORDNER"].get().strip()
        if not ordner or not os.path.isdir(ordner):
            self.setze_nav_zahl("bereinigen", 0)
            self.setze_nav_zahl("ordnerangaben", 0)
            self.alben_liste_zeigen([])                         # Schritt 340
            if hasattr(self, "ordner_angaben_info_zeigen"):
                self.ordner_angaben_info_zeigen(anzahl=0)       # Schritt 375
            return
        self._wf_laeuft, self._wf_nochmal = True, False
        ergebnis = {}

        def arbeit():
            try:
                namen = gui_texte.bereinigen_vorschlag(ordner)
                liste = ft_ordnerangaben.ordner_angaben_liste(ordner)
                # Schritt 340: Alben für ganze Ordner gleich mit (Seite „Alben“, Zahl-Schild) - kein zweiter Durchlauf
                # Schritt 402: was davon noch nicht in den Fotos steht (Ordner mit offenen Angaben, offene Alben)
                offen = [o for o, a in liste if ft_ordnerangaben.ordner_angaben_offen(o, a)]
                ergebnis["erg"] = (ordner, namen, len(liste), ft_alben.alben_aus_angaben(liste, ordner), offen,
                                   ft_alben.alben_offen_aus_angaben(liste, ordner))
            except Exception:
                ergebnis["erg"] = None
        th = threading.Thread(target=arbeit, daemon=True)
        th.start()
        self.root.after(200, lambda: self._workflow_stand_holen(th, ergebnis))

    def _workflow_stand_holen(self, th=None, ergebnis=None):
        if th is not None and th.is_alive():
            try:
                self.root.after(200, lambda: self._workflow_stand_holen(th, ergebnis))
            except tk.TclError:
                pass
            return
        self._wf_laeuft = False
        if getattr(self, "_wf_nochmal", False):              # inzwischen erneut angefordert: jetzt nachholen
            self._wf_nochmal = False
            self._workflow_stand_starten()
            return
        erg = (ergebnis or {}).get("erg")
        if erg is None:
            return
        ordner, namen, angaben, alben, angaben_offen, alben_offen = erg
        if os.path.normcase(os.path.normpath(ordner)) != os.path.normcase(os.path.normpath(
                self.vars["BILD_ORDNER"].get().strip() or ".")):
            return                                            # Bilderordner inzwischen gewechselt (neue Prüfung folgt)
        uebrig = self.uebrig_stand() if hasattr(self, "uebrig_stand") else None
        offen = namen + (uebrig[0] if uebrig else 0)
        teile = [f"{ft_zahlen.zahl(n)} {ft_sprache.eintrag('nacharbeiten', 'gruppen', g)[1]}"
                 for g, n in (uebrig[1] if uebrig else {}).items() if n]
        teile += [_hp_text("nav_namen", anzahl=namen)] if namen else []
        self.setze_nav_zahl("bereinigen", offen, erledigt=not offen, hinweis="\n".join(teile))      # Schritt 529
        # freiwillig: nur ✓, wenn es Angaben gibt; Schritt 402: gelbes „!“, solange etwas davon in den Fotos fehlt
        self.setze_nav_zahl("ordnerangaben", 0, erledigt=bool(angaben), offen=_hp_text(
            "stand_offen", liste=", ".join(os.path.basename(o.rstrip("\\/")) or o for o in angaben_offen[:3])
            + (" …" if len(angaben_offen) > 3 else "")) if angaben_offen else "")
        if hasattr(self, "ordner_angaben_info_zeigen"):                 # Schritt 375: Zahl neben dem Knopf, ohne
            self.ordner_angaben_info_zeigen(anzahl=angaben)             # eigenen Durchlauf im Vordergrund
        self.alben_liste_zeigen(alben, alben_offen)                                   # Schritt 340: Seite „Alben“ + Zahl-Schild

    def taggen_stand_zeigen(self, offen=None, gesamt=None):
        """Schritt 308: „Fotos taggen“ – offene Fotos als Zahl, ✓ wenn alle getaggt; ohne KI nichts (ausgegraut)."""
        if offen is not None:
            self._taggen_stand = (offen, gesamt)
        offen, gesamt = getattr(self, "_taggen_stand", (None, None))
        if self.ki_aus() or offen is None:
            self.setze_nav_zahl("taggen", 0)
        else:
            self.setze_nav_zahl("taggen", offen, erledigt=bool(gesamt) and not offen)
        self.nav_farbe("taggen")

    def ansicht(self, schl):
        """Rahmen einer Seite mit Titel und Untertitel."""
        S = gui_stil
        _, symbol, titel, untertitel, _ = next(s for s in S.SEITEN if s[0] == schl)
        a = tk.Frame(self.seiten_flaeche, bg=S.BG)
        self.ansichten[schl] = a
        k = tk.Frame(a, bg=S.BG)
        k.pack(fill="x", padx=S.px(28), pady=(S.px(16), S.px(8)))
        # Schritt 164 (Nutzer 28.11.2026): Symbol der Seite links im Kopf, bündig mit dem Inhalt; Titel und Untertitel
        # rücken nach rechts. Feste Spaltenbreite, damit der Titel auf allen Seiten an derselben Stelle beginnt.
        k.columnconfigure(0, minsize=S.px(38))
        k.columnconfigure(1, weight=1)
        sym_text, sym_schrift = S.seiten_symbol(k, schl, symbol, 17)
        sym = tk.Label(k, text=sym_text, font=sym_schrift, fg=S.TITEL_BLAU, bg=S.BG)
        sym.grid(row=0, column=0, sticky="w")
        self.kopf_symbole[schl] = sym
        z = tk.Frame(k, bg=S.BG)
        z.grid(row=0, column=1, sticky="ew")
        tk.Label(z, text=titel, font=(S.SCHRIFT, 17, "bold"), fg=S.TITEL_BLAU, bg=S.BG).pack(side="left")
        # Schritt 152: Hilfe neben dem Titel (Nutzerentscheid 27.11.2026) - öffnet den passenden Teil der Anleitung
        hilfe = tk.Label(z, text=_hp_text("hilfe", "text"), font=(S.SCHRIFT, 9, "underline"), fg=S.AKZENT, bg=S.BG,
                         cursor="hand2", takefocus=1)
        hilfe.pack(side="left", padx=(S.px(18), 0), pady=(S.px(6), 0))
        for ereignis in ("<Button-1>", "<Return>", "<space>"):
            hilfe.bind(ereignis, lambda e: self.hilfe_oeffnen())
        gui_dialoge.Hinweis(hilfe, _hp_text("hilfe", "hinweis"))
        self.hilfe_links[schl] = hilfe
        tk.Label(k, text=untertitel, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.BG).grid(row=1, column=1, sticky="w",
                                                                                pady=(2, 0))
        return a

    def hilfe_teil(self):
        """Teil der Anleitung zur sichtbaren Seite (unter „Fotos taggen“ zum gewählten Unterreiter)."""
        seite = self.aktive_seite or "taggen"
        unter = (getattr(self, "aktiv_unter", None) or "durchlauf") if seite == "taggen" else None
        return gui_system.HILFE_TEILE[(seite, unter)]

    def hilfe_oeffnen(self, _e=None):
        return gui_system.oeffne_hilfe(self.hilfe_teil())

    def inhalt_seite(self, eltern, name):
        """Rollbarer Inhalt einer Seite (zwei Spalten für die übernommenen Rahmen der alten Reiter)."""
        rb = gui_stil.Rollbereich(eltern)
        seite = rb.inhalt
        seite.columnconfigure(0, weight=1)
        seite.columnconfigure(1, weight=1)
        self.seiten[name], self.roll_seiten[name] = seite, rb
        return rb, seite

    def werkzeug_seite(self, schl, name):
        """Seite mit einklappbarem Protokoll unten (Prototyp: „▸ Protokoll anzeigen“) - gibt den Inhalt zurück."""
        S = gui_stil
        a = self.ansicht(schl)
        unten = tk.Frame(a, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND)
        unten.pack(side="bottom", fill="x")
        kopf = tk.Label(unten, text=_hp_text("protokoll", "anzeigen"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w",
                        padx=S.px(20), pady=S.px(7), cursor="hand2", takefocus=1)
        kopf.pack(fill="x")
        for ereignis in ("<Button-1>", "<Return>", "<space>"):
            kopf.bind(ereignis, lambda e, s=schl: self.protokoll_umschalten(s))
        self.ablagen[schl] = tk.Frame(unten, bg=S.KARTE)
        self.protokoll_kopf[schl], self.protokoll_offen[schl] = kopf, False
        rb, seite = self.inhalt_seite(a, name)
        rb.pack(fill="both", expand=True, padx=(S.px(24), S.px(16)), pady=(0, S.px(10)))
        self.werkzeug_teile[schl] = (a, unten, rb)
        a.bind("<Configure>", lambda e, s=schl: self.root.after_idle(lambda: self._werkzeug_platz(s)), add="+")
        return seite

    def protokoll_umschalten(self, schl, offen=None, manuell=True):
        """manuell=False nur für die Automatik (_werkzeug_platz). Klick des Nutzers oder eine startende Aufgabe zählen
        als Entscheidung - danach klappt die Automatik auf dieser Seite nichts mehr um."""
        if schl not in self.protokoll_offen:
            return
        offen = (not self.protokoll_offen[schl]) if offen is None else offen
        if manuell:                              # die Wahl gilt, die Automatik hält sich dann raus
            self.protokoll_manuell.add(schl)
            self.protokoll_durch_aufgabe.pop(schl, None)
        self.protokoll_offen[schl] = offen
        ablage = self.ablagen[schl]
        if offen:
            ablage.pack(fill="both", expand=True)
        else:
            ablage.pack_forget()
        if offen:
            self.protokoll_ergebnis.pop(schl, None)
        ergebnis = self.protokoll_ergebnis.get(schl)         # Schritt 397: zugeklappt bleibt das Ergebnis lesbar
        self.protokoll_kopf[schl].configure(text=_hp_text("protokoll", "ausblenden" if offen else "anzeigen")
                                            + (f"   ·   {ergebnis}" if ergebnis else ""),
                                            fg=gui_stil.TEXT if ergebnis else gui_stil.GRAU)
        self._werkzeug_anordnen(schl)

    def protokoll_fuer_aufgabe(self, schl):
        """Schritt 396: Eine startende Aufgabe klappt das Protokoll auf - gemerkt, damit es danach wieder zugeht."""
        if self.protokoll_offen.get(schl) is not False:
            return
        war_manuell = schl in self.protokoll_manuell
        self.protokoll_umschalten(schl, True)
        self.protokoll_durch_aufgabe[schl] = war_manuell

    def protokoll_nach_aufgabe(self, mit_fehlern=False, ergebnis=""):
        """Schritt 396 (Nutzertest 16.12.2026: in „Ordner bereinigen“ war unten die Knopfreihe abgeschnitten): blieb das
        Protokoll nach einer Aufgabe offen, fehlte der Seite der Platz und sie rollte. Jetzt gilt danach wieder, was vorher
        galt - zu, wenn der Nutzer es zugeklappt hatte, sonst entscheidet der Platz. Nach Fehlern bleibt es offen.
        ergebnis (Schritt 397): steht dann neben „Protokoll anzeigen“ - „Rückgängig“, „Ordnerstruktur bauen“ oder „lernen“
        melden sich am Ende nur im Protokoll."""
        if mit_fehlern:
            return
        ergebnis = ergebnis if len(ergebnis) <= 150 else ergebnis[:149].rstrip() + "…"
        for schl, war_manuell in list(self.protokoll_durch_aufgabe.items()):
            self.protokoll_ergebnis[schl] = ergebnis
            if war_manuell:
                self.protokoll_umschalten(schl, False)
                continue
            self.protokoll_durch_aufgabe.pop(schl, None)
            self.protokoll_manuell.discard(schl)
            self._werkzeug_platz(schl)                   # andere Seite sichtbar: zeige_seite prüft beim Wechsel

    def _werkzeug_masse(self, schl):
        """(Platz für Inhalt + Protokoll, Höhe des Inhalts, Höhe der Leiste „Protokoll …“, Mindesthöhe eines offenen
        Protokolls mit 3 Zeilen) - oder None, solange die Seite noch nicht angezeigt wurde."""
        a, _unten, rb = self.werkzeug_teile[schl]
        if a.winfo_height() <= 1:
            return None
        S = gui_stil
        schrift = tkfont.Font(font=self.ausgaben["werkzeuge"].cget("font"))
        mindest = (self.fortschritt_rahmen.winfo_reqheight() + 3 * (schrift.metrics("linespace") + 2) + S.px(14)
                   + S.px(14))
        return (a.winfo_height() - rb.winfo_y() - S.px(10), rb.inhalt.winfo_reqheight(),
                self.protokoll_kopf[schl].winfo_reqheight() + 2, mindest)

    def _werkzeug_anordnen(self, schl):
        """Schritt 159 (Nutzer 27.11.2026: „Wie vermeiden wir übrig gebliebenen Platz?“) - kein eingeklemmter leerer
        Streifen mehr: Protokoll zu = die Leiste „Protokoll anzeigen“ steht direkt unter dem Inhalt (darunter normaler
        Seitenhintergrund); Protokoll offen = es füllt den ganzen Platz unter dem Inhalt. Reicht das Fenster nicht,
        hat die Leiste unten Vorrang und der Inhalt rollt (wie bisher). „Sicherungen“: die Liste füllt den Platz."""
        teile = self.werkzeug_teile.get(schl)
        if not teile:
            return
        _a, unten, rb = teile
        try:
            masse = self._werkzeug_masse(schl) if schl != "sicherungen" else None
        except (tk.TclError, KeyError):
            masse = None
        offen = self.protokoll_offen.get(schl)
        if masse and offen:
            self._protokoll_zeilen(masse)
        knapp = True
        if masse:
            platz, bedarf, kopf, mindest = masse
            knapp = platz - bedarf - kopf < (mindest if offen else 0)
        if knapp:                                              # Leiste unten zuerst, Inhalt dehnbar und rollend
            # Schritt 469: der Inhalt hat Vorrang - ein offenes Protokoll behält nur seine eigene Höhe (5 Zeilen), statt
            # den Platz zur Hälfte zu nehmen und die Knöpfe der Seite abzuschneiden
            rb.pack_propagate(True)
            unten.pack_configure(side="bottom", fill="x", expand=False, before=rb)
            rb.pack_configure(fill="both", expand=True)
        else:                                                  # Inhalt so hoch wie nötig, Protokoll direkt darunter
            rb.pack_propagate(False)
            rb.configure(height=max(1, bedarf))
            rb.pack_configure(fill="x", expand=False)
            unten.pack_configure(side="top", fill="both" if offen else "x", expand=bool(offen), after=rb)

    def _protokoll_zeilen(self, masse):
        """Schritt 536 (Nutzer 29.12.2026: „Während das Statusfenster aktiv ist gibt es einen Scrollbalken“): reicht der Platz
        nicht, gibt das Protokoll bis zu 3 seiner 5 Zeilen ab, damit die Seite nicht rollt. Gerechnet nur mit Höhen, die nicht
        von der Zeilenzahl abhängen - so kann sich nichts aufschaukeln (Schritt 535)."""
        platz, bedarf, kopf, _mindest = masse
        w = self.ausgaben["werkzeuge"]
        zeile = tkfont.Font(font=w.cget("font")).metrics("linespace") + 2
        rest = platz - bedarf - kopf - self.fortschritt_rahmen.winfo_reqheight() - 4 * gui_stil.px(5) - 14
        n = max(2, min(5, rest // zeile))
        for art, text in self.ausgaben.items():
            if art != "lauf" and int(text.cget("height")) != n:          # „Fotos taggen“ hat keine einklappbare Leiste
                text.configure(height=n)

    def werkzeug_neu_messen(self, schl):
        """Schritt 469: nach einer Änderung im Inhalt (einmal je Leerlauf) neu aufteilen. Passt der Inhalt in die
        Fläche, ist er im Rollbereich auf deren Höhe festgesetzt - eine größere Anforderung meldet dann kein Ereignis."""
        auftraege = self.__dict__.setdefault("_neu_messen_auftrag", {})
        if auftraege.get(schl):
            return

        def jetzt():
            auftraege[schl] = None
            teile = self.werkzeug_teile.get(schl)
            if teile:
                try:                             # erst die neue Höhe ausrechnen lassen (sonst misst es die alte)
                    teile[2].update_idletasks()
                except tk.TclError:
                    return
                teile[2]._anpassen()
            self._werkzeug_platz(schl)
        try:
            auftraege[schl] = self.root.after_idle(jetzt)
        except (tk.TclError, AttributeError):
            auftraege[schl] = None

    def _werkzeug_platz(self, schl):
        """Ist unter dem Inhalt einer Werkzeug-Seite Platz für mindestens 3 Protokollzeilen, klappt das Protokoll von
        selbst auf und füllt ihn; sonst bleibt es zu (Leiste direkt unter dem Inhalt). Nicht auf „Sicherungen“ und nicht,
        wenn der Nutzer (oder eine startende Aufgabe) selbst auf-/zugeklappt hat."""
        teile = self.werkzeug_teile.get(schl)
        if not teile or self.aktive_seite != schl:
            return
        try:
            masse = self._werkzeug_masse(schl) if schl != "sicherungen" else None
            if (masse and schl not in self.protokoll_manuell
                    and not (hasattr(self, "lauf") and self.lauf.laeuft())):
                platz, bedarf, kopf, mindest = masse
                passt = platz - bedarf - kopf >= mindest
                if passt != self.protokoll_offen[schl]:
                    self.protokoll_umschalten(schl, passt, manuell=False)
                    return
            self._werkzeug_anordnen(schl)
        except (tk.TclError, KeyError):
            pass

    def baue_ausgabe(self):
        """Fortschritt und die drei Ausgaben (Lauf, Gesichter, Werkzeuge) - werden in die sichtbare Seite gehängt."""
        S = gui_stil
        f = self.seiten_flaeche
        self.fortschritt_rahmen = fr = tk.Frame(f, bg=S.KARTE)
        fr.columnconfigure(1, weight=1)
        self._fortschritt_hoehe = 0

        def hoehe_neu(e):                                      # Schritt 536: Balken oder „Pause/Stoppen“ dazugekommen
            if e.height != self._fortschritt_hoehe:
                self._fortschritt_hoehe = e.height
                self.root.after_idle(lambda: self._werkzeug_anordnen(self.aktive_seite))
        fr.bind("<Configure>", hoehe_neu, add="+")
        self.balken = ttk.Progressbar(fr, mode="determinate", style="Fort.Horizontal.TProgressbar")
        self.balken.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        # Schritt 159 (Nutzer 27.11.2026: „was macht ein fetter grauer Balken?“): dünn und erst sichtbar, wenn ein Lauf
        # oder eine Aufgabe beginnt - danach bleibt er (voll) stehen, bis der nächste Vorgang startet
        self.balken.grid_remove()
        self.fortschritt_text = tk.Label(fr, text=ft_sprache.text("allgemein", "bereit"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.fortschritt_text.grid(row=1, column=1, sticky="ew", pady=(2, 0))
        # Schritt 489 (Nutzer 19.12.2026: „Wo habe ich ‚Pause‘ gedrückt?“): auf jeder ANDEREN Seite als der, auf der
        # gearbeitet wird, stehen neben der Zeile „⏸ Pause“/„▶ Fortsetzen“ und „■ Stoppen“ (klein)
        self.status_knoepfe = sk = tk.Frame(fr, bg=S.KARTE)
        # Schritt 534 (Nutzer 28.12.2026: „‚Pause - Stoppen‘ ganz rechts passt gar nicht“): links, direkt vor dem Text
        sk.grid(row=1, column=0, sticky="w", pady=(S.px(6), S.px(4)), padx=(0, S.px(12)))
        self.status_pause = S.Knopf(sk, _hp_text("pause"), self.pause_umschalten, art="pause",
                                    hinweis=_hp_text("pause_hinweis"))
        self.status_stopp = S.Knopf(sk, _hp_text("stoppen"), self.stoppen, art="stopp", hinweis=_hp_text("stoppen_hinweis"))
        self.status_stopp.pack(side="right")
        sk.grid_remove()
        self.ausgabe_rahmen = ausgabe = tk.Frame(f, bg=S.KARTE)
        ausgabe.columnconfigure(0, weight=1)
        ausgabe.rowconfigure(0, weight=1)
        # Lange Zeilen umbrechen; Folgezeilen rücken bis hinter die Bildnummer ein (jedes Foto ein eigener Block).
        log_schrift = tkfont.Font(family="Consolas", size=9)
        # Schritt 86/95: drei Ausgaben an derselben Stelle - Tagging-Läufe, „Gesichter“, Werkzeuge (Ordner
        # bereinigen, Sicherungen). Sichtbar ist die zur Seite passende; self.log ist die der laufenden Aufgabe.
        self.ausgaben = {}
        self.status_je_ausgabe, self.status_besitzer = {}, "lauf"
        for art in ("lauf", "gesichter", "tiere", "werkzeuge", "pruefen", "verzeichnis"):   # Schritt 199: „Haustiere“ mit eigenem Protokoll
            w = tk.Text(ausgabe, wrap="word", font=log_schrift, state="disabled", height=5, spacing3=2,
                        bg=S.LOG_GRUND, fg=S.TEXT, relief="flat", highlightthickness=1, highlightbackground=S.RAND,
                        padx=8, pady=5)
            w.tag_configure("umbruch", lmargin2=log_schrift.measure("[10000/10000] "))
            w.tag_raise("umbruch")
            for tag, farbe in (("fehler", S.ROT), ("warnung", S.WARN), ("ok", S.GRUEN), ("info", S.GRAU),   # Designregel 9
                                ("blau", S.AKZENT_DUNKEL)):
                w.tag_configure(tag, foreground=farbe)
            self.ausgaben[art] = w
        self.log_lauf, self.log_gesichter = self.ausgaben["lauf"], self.ausgaben["gesichter"]
        self.log = self.log_lauf
        self.log_lauf.grid(row=0, column=0, sticky="nsew")
        sy = ttk.Scrollbar(ausgabe, orient="vertical", command=self.log_lauf.yview, style="Duenn.Vertical.TScrollbar")
        sy.grid(row=0, column=1, sticky="ns")
        self.log_lauf.configure(yscrollcommand=sy.set)
        self.ausgabe_balken = sy

    def _ausgabe_umhaengen(self, schl):
        """Fortschritt + Ausgabe in die Ablage der Seite hängen (Taggen: unter den Statuswerten; Werkzeuge: im
        einklappbaren Protokoll). Seiten ohne Ausgabe (Tag-Editor, Technik & System) zeigen sie nicht."""
        S = gui_stil
        for w in (self.fortschritt_rahmen, self.ausgabe_rahmen):
            w.pack_forget()
        ablage = self.ablagen.get(schl)
        if ablage is None:
            return
        self.fortschritt_rahmen.pack(in_=ablage, fill="x", padx=S.px(20), pady=(S.px(2), S.px(4)))
        self.ausgabe_rahmen.pack(in_=ablage, fill="both", expand=True, padx=S.px(20), pady=(S.px(2), S.px(12)))
        self.fortschritt_rahmen.lift()
        self.ausgabe_rahmen.lift()

    def zeige_seite(self, schl, unter=None):
        """Seite der Seitenleiste zeigen (unter: Unterreiter von „Fotos taggen“)."""
        if self.aktive_seite and self.aktive_seite != schl:
            self.ansichten[self.aktive_seite].pack_forget()
        self.aktive_seite = schl
        self.ansichten[schl].pack(fill="both", expand=True)
        if unter:
            self.zeige_unter(unter, melden=False)
        for k in self.nav:
            self.nav_farbe(k)
        self._ausgabe_umhaengen(schl)
        self.status_knoepfe_zeigen()                            # Schritt 489
        self._ki_zeile_zeigen()                                # Schritt 480: KI-Modell nur, wo die KI arbeitet
        self._reiter_gewechselt()
        if schl in self.werkzeug_teile:                        # Schritt 159: freien Platz dem Protokoll geben
            self.root.after_idle(lambda: self._werkzeug_platz(schl))
        if schl in ("bereinigen", "ordnerangaben", "taggen", "alben"):   # Schritt 308/340: Stand neu prüfen
            self.workflow_stand_pruefen()

    KI_SEITEN = ("taggen", "system")          # Schritt 480: nur hier wirkt die Zeile „KI-Modell“

    def _ki_zeile_zeigen(self):
        """Schritt 480 (Nutzer 19.12.2026: „Auf Seiten, die keine KI brauchen, wird die Zeile ‚KI-Modell‘ nur
        ausgegraut“): Beschriftung, Modellfeld und „Auswählen …“ grau, wo die KI nicht arbeitet (Ordner prüfen/
        bereinigen, Gesichter, Haustiere, Tags bearbeiten, Alben, Sicherungen, Ordner-Angaben). Die Einstellung selbst
        bleibt unverändert; das KI-Schild zeigt weiter den Stand der Verbindung, aber grau statt in Ampelfarbe (ein rotes
        „nicht erreichbar“ auf „Ordner prüfen“ wäre nur Ablenkung)."""
        box = getattr(self, "modell_box", None)
        if box is None:
            return
        wirkt = self.aktive_seite in (None,) + self.KI_SEITEN
        try:
            box.configure(state="normal" if wirkt and not self.ki_aus() else "disabled")
            self.ki_modell_label.configure(foreground="" if wirkt else gui_stil.HELLGRAU)
            self.ki_auswahl_knopf.state(["!disabled"] if wirkt else ["disabled"])
            lm = self.lm_status                                 # KI-Schild: gleicher Text, ohne Ampelfarbe
            self._schild(lm, getattr(self, "_lm_text", lm.cget("text")[2:]), getattr(self, "_lm_art", "grau"))
        except (tk.TclError, AttributeError):
            pass

    def zeige_reiter(self, name):
        """Mit den bisherigen Reiternamen navigieren („Schlagwörter“ -> Fotos taggen › Schlagwörter)."""
        seite, unter = gui_stil.REITER_ORT.get(name, (name, None))
        self.zeige_seite(seite, unter)

    def baue_seite_ordnerangaben(self):
        """Seite „Ordner-Angaben“ (Schritt 307): kurze Erklärung und der Knopf für das Fenster „Feste Tags & Ort je
        Ordner“ (wie „Tags bearbeiten“ mit „Tag-Editor öffnen“). Ein Klick in der Seitenleiste öffnet das Fenster gleich."""
        S = gui_stil
        a = self.ansicht("ordnerangaben")
        rb = gui_stil.Rollbereich(a)
        rb.pack(fill="both", expand=True, padx=(S.px(24), S.px(16)), pady=(0, S.px(10)))
        k = gui_stil.karte(rb.inhalt, _hp_text("tageditor_seite", "feste_titel"), hilfe=gui_texte.FESTE_TAGS_HINWEIS,
                           untertitel=_hp_text("tageditor_seite", "feste_untertitel"))
        k.pack(fill="x", pady=(0, S.px(12)))
        self.feste_tags_knopf = gui_stil.Knopf(k.innen, _hp_text("tageditor_seite", "feste_knopf"),
                                               self.ordner_angaben_oeffnen, art="sekundaer",
                                               hinweis=gui_texte.FESTE_TAGS_HINWEIS)
        self.feste_tags_knopf.pack(anchor="w")

    def baue_seite_tageditor(self):
        """Seite „Tag-Editor“ (Schritt 3a: Einstieg; der Ablauf in Schritten folgt in 3c)."""
        S = gui_stil
        a = self.ansicht("tageditor")
        rb = gui_stil.Rollbereich(a)
        rb.pack(fill="both", expand=True, padx=(S.px(24), S.px(16)), pady=(0, S.px(10)))
        # Schritt 305: Anleitung als schlichte Liste mit grauen Zahlen (blaue Zahlen-Kästchen = Arbeitsschritte mit eigenen
        # Knöpfen), Knopf grau. Schritt 307: „Feste Tags & Ort je Ordner“ hat eine eigene Seite „Ordner-Angaben“.
        # Schritt 151, Nachtrag 2 (Nutzer 27.11.2026: „Hier wäre genug Platz, um das deutlicher zu formulieren“)
        k = gui_stil.karte(rb.inhalt, _hp_text("tageditor_seite", "titel"),
                           untertitel=_hp_text("tageditor_seite", "untertitel"))
        k.pack(fill="x", pady=(0, S.px(12)))
        for nr, text in ((n, _hp_text("tageditor_seite", f"schritt{n}")) for n in (1, 2, 3)):
            z = tk.Frame(k.innen, bg=S.KARTE)
            z.pack(fill="x", pady=(0, S.px(4)))
            tk.Label(z, text=f"{nr}.", font=(S.SCHRIFT, 9, "bold"), fg=S.GRAU, bg=S.KARTE, width=2, anchor="e").pack(
                side="left", anchor="n", padx=(0, S.px(8)))
            tk.Label(z, text=text, font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, justify="left", anchor="w",
                     wraplength=S.px(720)).pack(side="left", fill="x")
        z = tk.Frame(k.innen, bg=S.KARTE)
        z.pack(anchor="w", pady=(S.px(8), 0))
        gui_stil.Knopf(z, _hp_text("tageditor_seite", "oeffnen"), self.tageditor_oeffnen, art="sekundaer").pack(side="left")
        # Schritt 560 (Nutzer 31.12.2026: „hier muss die Funktion zum Erstellen des Inhaltsverzeichnisses auch erwähnt werden“)
        gui_stil.Knopf(z, _hp_text("tageditor_seite", "verzeichnis"), lambda: self.zeige_seite("verzeichnis"), art="leise",
                       hinweis=_hp_text("tageditor_seite", "verzeichnis_hinweis"), grund=S.KARTE).pack(side="left", padx=(S.px(12), 0))
        tk.Label(k.innen, text=_hp_text("tageditor_seite", "personen"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE,
                 justify="left", wraplength=S.px(760)).pack(anchor="w", pady=(S.px(10), 0))

    # ---------- Desktop-Verknüpfung (Schritt 75) ----------
    def fenster_merker(self):
        return os.path.join(os.path.dirname(self.einstellungs_pfad or gui_einstellungen.einstellungs_datei()), "fenster.json")

    def fenster_platzieren(self):
        """Schritt 82: Beim Start die zuletzt benutzte Größe/Lage (auch maximiert) und den letzten Reiter herstellen -
        immer begrenzt auf den Arbeitsbereich, damit unten nichts hinter der Taskleiste verschwindet. Ohne gemerkte
        Ansicht: oben am Bildschirm, waagerecht mittig."""
        bereich, rahmen = gui_system.arbeitsbereich(self.root), gui_system.fensterrahmen()
        merk = ft_verknuepfung.lies_merker(self.fenster_merker())
        geo = gui_system.lies_geometrie(merk.get("geometrie"))
        if geo:
            b, h, x, y = geo
        else:
            b, h = getattr(self, "_start_groesse", (self.root.winfo_reqwidth(), self.root.winfo_reqheight()))
            x, y = bereich[0] + (bereich[2] - bereich[0] - b - rahmen[0]) // 2, bereich[1]
        b, h, x, y = gui_system.passende_geometrie(b, h, x, y, bereich, rahmen)
        self.root.geometry(f"{b}x{h}+{x}+{y}")
        if merk.get("reiter") in gui_stil.REITER_ORT:
            try:
                self.zeige_reiter(merk["reiter"])
            except tk.TclError:
                pass
        if merk.get("maximiert") and os.name == "nt":
            self.root.after(50, lambda: self.root.state("zoomed"))
        self.root.after(300, self._fenster_nachmessen)

    def _fenster_nachmessen(self):
        """Nach dem Anzeigen: echten Rahmen messen und das Fenster notfalls noch einmal hineinschieben."""
        try:
            if self.root.state() != "normal" or not self.root.winfo_ismapped():
                return
            rb = 2 * max(0, self.root.winfo_rootx() - self.root.winfo_x())
            rh = max(0, self.root.winfo_rooty() - self.root.winfo_y()) + rb // 2
            g = gui_system.lies_geometrie(self.root.geometry())
            if not g or rh < 10:
                return
            neu = gui_system.passende_geometrie(*g, gui_system.arbeitsbereich(self.root), (rb, rh))
            if neu != g:
                self.root.geometry("{}x{}+{}+{}".format(*neu))
        except tk.TclError:
            pass

    def fenster_merken(self):
        """Schritt 82: Größe, Lage, maximiert und Reiter beim Schließen merken (eigene kleine Datei)."""
        try:
            zustand = self.root.state()
            werte = {"reiter": self._reiter_name()}
            if zustand == "zoomed":
                werte["maximiert"] = True                 # Größe davor bleibt gemerkt
            elif zustand == "normal":
                werte.update(maximiert=False, geometrie=self.root.geometry())
            ft_verknuepfung.schreibe_merker(self.fenster_merker(), **werte)
        except tk.TclError:
            pass

    def verknuepfung_merker(self):
        """Eigene kleine Datei neben den Einstellungen - „Alle Einstellungen zurücksetzen“ fragt dadurch nicht neu."""
        return os.path.join(os.path.dirname(self.einstellungs_pfad or gui_einstellungen.einstellungs_datei()), "desktop_verknuepfung.json")

    def verknuepfung_beim_start(self):
        """Nur in der EXE: einmal fragen, ob Fotiqueta ins Startmenü (Schritt 450) und auf den Desktop soll; zeigt eine
        vorhandene Verknüpfung auf einen anderen Ort (neue Version in neuem Ordner, Ordner verschoben), Umstellen anbieten -
        je EXE nur einmal."""
        self.bereinigen_hinweis()                    # Schritt 94: der Tipp „Dateinamen bereinigen“ kommt als ERSTES
        exe = gui_system.programm_exe()
        if not exe:
            return
        datei = self.verknuepfung_merker()
        fehlt, veraltet = ft_verknuepfung.verknuepfungen_offen(exe, ft_verknuepfung.lies_merker(datei))
        if veraltet:
            ft_verknuepfung.schreibe_merker(datei, **{ft_verknuepfung.MERKER_JE_ORT[o][1]: exe for o, _ in veraltet})
            alt = "\n".join(f"{_hp_text('verknuepfung', o)}: {ziel}" for o, ziel in veraltet)
            if messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("verknuepfung", "umstellen", alt=alt, exe=exe)):
                for o, _ in veraltet:
                    self.verknuepfung_anlegen(ort=o)
        if fehlt:
            ft_verknuepfung.schreibe_merker(datei, **{ft_verknuepfung.MERKER_JE_ORT[o][0]: True for o in fehlt})
            for o in self.verknuepfung_frage(fehlt):
                self.verknuepfung_anlegen(ort=o)

    def verknuepfung_frage(self, fehlt):
        """Schritt 450: eine Rückfrage für beide Orte. Gibt die gewählten Orte zurück."""
        optionen = [(_hp_text("verknuepfung", "nur", o), (o,)) for o in fehlt]
        if len(fehlt) > 1:
            optionen.insert(0, (_hp_text("verknuepfung", "beides"), tuple(fehlt)))
        optionen.append((_hp_text("verknuepfung", "nicht"), ()))
        kopf = _hp_text("verknuepfung", "frage", "beide" if len(fehlt) > 1 else fehlt[0])
        return gui_dialoge.waehle_knopf(self.root, _hp_text("verknuepfung", "spaeter"), optionen, kopf=kopf,
                                        kopf_farbe=gui_dialoge.REITER_FARBE, symbol="question", fokus=0, primaer=0)

    def bereinigen_hinweis(self):
        """Schritt 91: Nach der Installation (erster Start der EXE) EINMAL fragen, ob die Dateinamen vor dem ersten
        Taggen bereinigt werden sollen - danach nie wieder (gleiche Merker-Datei wie die Desktop-Verknüpfung)."""
        if not gui_system.programm_exe():
            return False
        merker = ft_verknuepfung.lies_merker(self.verknuepfung_merker())
        if merker.get("bereinigen_gefragt"):
            return False
        ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), bereinigen_gefragt=True)
        if messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("bereinigen_tipp")):
            self.zeige_reiter("Ordner bereinigen")
            return True
        return False

    def verknuepfung_anlegen(self, ort="desktop"):
        exe = gui_system.programm_exe()
        lnk = ft_verknuepfung.verknuepfung_pfad(ort=ort)
        if not exe:
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("verknuepfung", "nur_exe"))
            return None
        if not lnk:
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("verknuepfung", "kein_ordner", ort=_hp_text("verknuepfung", ort)))
            return None
        try:
            ft_verknuepfung.lege_an(exe, lnk)
        except OSError as e:
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("verknuepfung", "fehler", fehler=e))
            return None
        ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), **{ft_verknuepfung.MERKER_JE_ORT[ort][0]: True})
        self.schreibe(_hp_text("verknuepfung", "angelegt_zeile", pfad=lnk))
        self.verknuepfung_knoepfe_zeigen()
        return lnk

    def verknuepfung_entfernen(self, ort="desktop"):
        """Schritt 451: Gegenstück zum Anlegen."""
        lnk = ft_verknuepfung.verknuepfung_pfad(ort=ort)
        if ft_verknuepfung.zustand(gui_system.programm_exe(), lnk) == "veraltet":     # Schritt 454: inzwischen für eine andere EXE
            self.verknuepfung_knoepfe_zeigen()
            return None
        try:
            ft_verknuepfung.loesche_verknuepfung(lnk)
        except OSError as e:
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("verknuepfung", "fehler_entfernen", fehler=e))
            return None
        ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), **{ft_verknuepfung.MERKER_JE_ORT[ort][0]: True})
        self.schreibe(_hp_text("verknuepfung", "entfernt_zeile", pfad=lnk))
        self.verknuepfung_knoepfe_zeigen()
        return lnk

    def verknuepfung_knopf(self, ort):
        """Schritt 451 (Nutzer 17.12.2026: „erstellen und entfernen mit einem Button“): tut, was auf dem Knopf steht."""
        return (self.verknuepfung_entfernen if ort in self.verknuepfung_da else self.verknuepfung_anlegen)(ort=ort)

    def verknuepfung_knoepfe_zeigen(self):
        """„… anlegen“ oder „… entfernen“, je nachdem, ob die Verknüpfung da ist und dieses Programm startet. Zeigt sie auf
        eine andere EXE, bleibt es bei „anlegen“ (stellt sie um)."""
        exe = gui_system.programm_exe()
        self.verknuepfung_da = {o for o in ft_verknuepfung.MERKER_JE_ORT if exe and ft_verknuepfung.zustand(
            exe, ft_verknuepfung.verknuepfung_pfad(ort=o)) == "passt"}
        for o in ft_verknuepfung.MERKER_JE_ORT:
            knopf = getattr(self, "programm_knoepfe", {}).get("verknuepfung_" + o)
            if knopf is not None:
                knopf.configure(text=_hp_text("verknuepfung", "knopf_weg" if o in self.verknuepfung_da else "knopf", o))

    # ---------- Aufbau der Reiter (Schritt 51) ----------
    def gruppe(self, seite, titel, zeile, spalte):
        """Beschrifteter Rahmen. spalte: 0 (links), 1 (rechts) oder "voll" (ganze Breite)."""
        g = ttk.LabelFrame(seite, text=titel, style="Gruppe.TLabelframe")
        if spalte == "voll":
            g.grid(row=zeile, column=0, columnspan=2, sticky="nsew", padx=4, pady=3)
        else:
            g.grid(row=zeile, column=spalte, sticky="nsew", padx=4, pady=3)
        g.columnconfigure(1, weight=1)
        return g

    def schritt_karte(self, seite, zeile, nr, titel, hilfe=None, untertitel=None):
        """Weiße Karte mit Schritt-Nummer (weiß auf Logo-Blau), Titel, „?“ und grauem Untertitel - wie im Prototyp
        „Ordner bereinigen“ (3c). nr=None: Karte ohne Nummer. Gibt den Inhaltsrahmen zurück (Raster, Spalte 0 dehnt)."""
        S = gui_stil
        karte = tk.Frame(seite, bg=S.KARTE)
        karte.grid(row=zeile, column=0, columnspan=2, sticky="nsew", padx=4, pady=3)
        kopf = tk.Frame(karte, bg=S.KARTE)
        kopf.pack(fill="x", padx=S.px(14), pady=(S.px(10), 0))
        if nr is not None:
            tk.Label(kopf, text=str(nr), font=(S.SCHRIFT, 10, "bold"), fg="white", bg=S.AKZENT, width=3,
                     pady=S.px(1)).pack(side="left", padx=(0, S.px(10)))
        tk.Label(kopf, text=titel, font=(S.SCHRIFT, 10, "bold"), fg=S.AKZENT_DUNKEL, bg=S.KARTE).pack(side="left")
        if hilfe:
            S.frage(kopf, hilfe).pack(side="left", padx=S.px(8))
        if untertitel:
            tk.Label(karte, text=untertitel, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w",
                     justify="left").pack(fill="x", padx=S.px(14), pady=(S.px(4), 0))
        innen = ttk.Frame(karte)
        innen.pack(fill="x", padx=S.px(14), pady=(S.px(6), S.px(10)))
        innen.columnconfigure(0, weight=1)
        karte.titel = titel
        return innen

    def feld(self, eltern, k, zeile, werte, spalte=0, breite=None, beschriftung=None):
        """Ein Feld aus FELDER. spalte = Gruppe aus drei Rasterspalten (Beschriftung, Eingabe, Knopf); zweispaltige
        Rahmen nutzen spalte 0 und 1."""
        _, typ, text, hilfe, _ = next(f for f in gui_einstellungen.FELDER if f[0] == k)
        text, c = beschriftung or text, 3 * spalte
        teile = []
        if typ == "bool":
            self.vars[k] = tk.BooleanVar(value=werte[k])
            w = ttk.Checkbutton(eltern, text=text, variable=self.vars[k])
            w.grid(row=zeile, column=c, columnspan=3, sticky="w", pady=1)
        elif typ == "pfad":
            self.pfad_zeile(eltern, zeile, k, werte, text, hilfe, spalte=c)
            return
        elif typ in ("liste", "menge", "synonyme", "zeilen"):
            teile.append(ttk.Label(eltern, text=text))
            teile[-1].grid(row=zeile, column=c, sticky="nw", pady=3)
            w = self._textfeld(eltern, werte[k], 3 if typ == "zeilen" else 2)      # Synonyme: 2 (Schritt 80)
            w.grid(row=zeile, column=c + 1, columnspan=2, sticky="ew", padx=(6, 0), pady=3)
            self.vars[k] = w
        else:
            teile.append(ttk.Label(eltern, text=text))
            teile[-1].grid(row=zeile, column=c, sticky="w", pady=2)
            self.vars[k] = tk.StringVar(value=werte[k])
            w = ttk.Entry(eltern, textvariable=self.vars[k], width=breite or 8)
            w.grid(row=zeile, column=c + 1, sticky="w", padx=(6, 14), pady=2)
        for t in [w] + teile:              # Hinweis auch an der Beschriftung (Nutzer 27.11.2026: „Info fehlt!“)
            gui_dialoge.Hinweis(t, hilfe)
        self._merke_feld(k, teile + [w])

    @staticmethod
    def _textfeld(eltern, wert, hoehe):
        # width=1: die Breite kommt allein aus dem Raster (sticky="ew") - ohne Angabe will tk.Text 80 Zeichen breit
        # sein, und die Mindestbreite (Schritt 278) zählte drei solche Felder nebeneinander (EXE-Test 07.12.2026)
        w = tk.Text(eltern, width=1, height=hoehe, wrap="word", font=("Segoe UI", 9), relief="flat", highlightthickness=1,
                    highlightbackground=gui_stil.RAND, highlightcolor=gui_stil.AKZENT, padx=6, pady=4)
        w.insert("1.0", wert)
        return w

    def feld_oben(self, eltern, k, zeile, werte, spalte=0, beschriftung=None, hoehe=None, kopf=None):
        """Mehrzeiliges Feld mit der Beschriftung DARÜBER - für Karten, die nebeneinander stehen (Nutzer 27.11.2026:
        „ohne scrollen“). kopf = eigenes Element statt der Beschriftung (z. B. das Häkchen „Schutzliste aktiv“)."""
        _, typ, text, hilfe, _ = next(f for f in gui_einstellungen.FELDER if f[0] == k)
        teile = []
        if kopf is None:
            kopf = self.umbruch_folgt(ttk.Label(eltern, text=beschriftung or text, justify="left"))
            teile.append(kopf)
        kopf.grid(row=zeile, column=spalte, sticky="w", pady=(0, 3))
        w = self._textfeld(eltern, werte[k], hoehe or (3 if typ == "zeilen" else 2))
        w.grid(row=zeile + 1, column=spalte, sticky="nsew", pady=(0, 2))
        self.vars[k] = w
        for t in [w] + teile:
            gui_dialoge.Hinweis(t, hilfe)
        self._merke_feld(k, teile + [w])
        return w

    def _merke_feld(self, k, widgets):
        """Schritt 152: Elemente je Einstellung merken (Unterreiter, in dem sie stehen) - fürs Ausgrauen je Modus."""
        alt = self.feld_widgets.get(k, (self._baut_unter, []))
        self.feld_widgets[k] = (alt[0], alt[1] + list(widgets))

    def kurzfeld(self, leiste, k, werte, text=None, breite=6):
        """Beschriftung + Eingabe nebeneinander in einer Zeile (pack), z. B. 'Mindestzahl: [3]'."""
        _, typ, beschriftung, hilfe, _ = next(f for f in gui_einstellungen.FELDER if f[0] == k)
        teile = []
        if typ == "bool":
            if k not in self.vars:                          # Schritt 403: steht das Häkchen schon woanders, dasselbe
                self.vars[k] = tk.BooleanVar(value=werte[k])
            w = ttk.Checkbutton(leiste, text=text or beschriftung, variable=self.vars[k])
            w.pack(side="left")
        else:
            if text:
                teile.append(ttk.Label(leiste, text=text))
                teile[-1].pack(side="left")
            self.vars[k] = tk.StringVar(value=werte[k])
            w = ttk.Entry(leiste, textvariable=self.vars[k], width=breite)
            w.pack(side="left", padx=(4, 14))
        for t in [w] + teile:              # Hinweis auch an der Beschriftung (Nutzer 27.11.2026: „Info fehlt!“)
            gui_dialoge.Hinweis(t, hilfe)
        self._merke_feld(k, teile + [w])
        return w

    # ---------- Navigation und Einklappen (Schritt 151; vorher Reiter + Trenner, Schritt 58) ----------
    def _reiter_name(self):
        """Name im Stil der bisherigen Reiter (für Ausgabe-Wahl, Fenster-Merker, Tests): Unterreiter von „Fotos
        taggen“ heißen wie die alten Reiter, sonst der Titel der Seite."""
        seite = self.aktive_seite or "taggen"
        if seite == "taggen":
            unter = getattr(self, "aktiv_unter", None) or "durchlauf"
            return next(n for n, ort in gui_stil.REITER_ORT.items() if ort == ("taggen", unter))
        return next(n for n, ort in gui_stil.REITER_ORT.items() if ort[0] == seite)

    def einstellungen_sichtbar(self):
        return bool(self.optionen.winfo_manager())

    def _teiler_anpassen(self):
        """Rollbereiche nachmessen (früher: Trenner auf die Höhe des Reiters setzen)."""
        for rb in getattr(self, "roll_seiten", {}).values():
            rb._anpassen()

    def einstellungen_umschalten(self, zeigen=None):
        """Optionen von „Fotos taggen“ ein-/ausblenden; ausgeblendet hat die Ausgabe die ganze Höhe."""
        S = gui_stil
        sichtbar = self.einstellungen_sichtbar()
        zeigen = (not sichtbar) if zeigen is None else zeigen
        if zeigen and not sichtbar:
            self.optionen.pack(fill="x", pady=(S.px(10), 0), after=self.modus_info)
        elif not zeigen and sichtbar:
            self.optionen.pack_forget()                        # das Protokoll (expand) bekommt die ganze Höhe
        self.einklapp_knopf.configure(text=S.EINKLAPPEN_TEXT_NEU[zeigen])
        self.einklapp_knopf.farbe("sekundaer" if zeigen else "primaer")

    def aktualisiere_statuszeile(self, zeile, kennung=None):
        """Feste Statuszeile aus der Bestandsaufnahme (Bilder gesamt, bereits getaggt, offen), dem Modell und am
        Laufende aus „Bestand nach dem Lauf“. Seit Schritt 211 aus der Kennung der Zeile (ft_ausgabe)."""
        if not isinstance(kennung, dict):
            return
        if kennung.get("art") == "bestand":
            for schluessel in ("gesamt", "offen", "getaggt"):
                if kennung.get(schluessel) is not None and schluessel in self.status_werte:
                    self.status_werte[schluessel].configure(text=ft_zahlen.zahl(kennung[schluessel]))
            if kennung.get("offen") is not None:                 # Schritt 308: Stand in der Seitenleiste
                self.taggen_stand_zeigen(kennung["offen"], kennung.get("gesamt"))
        elif kennung.get("art") == "modell" and "modell" in self.status_werte:
            self.status_werte["modell"].configure(text=str(kennung.get("modell", "")))

    # ---------- Bausteine ----------
    def passe_fenstergroesse(self, haupt):
        """Startgröße wie im Prototyp (1180 x 860 bei 100 %, mal Skalierung), begrenzt auf den Arbeitsbereich ohne
        Taskleiste (Schritt 82). Die Seiten rollen, wenn der Platz nicht reicht (Schritt 151)."""
        self.root.update_idletasks()
        links, oben, rechts, unten = gui_system.arbeitsbereich(self.root)
        verfuegbar = unten - oben - gui_system.fensterrahmen()[1]
        breite = min(max(gui_stil.px(1180), self.mindestbreite()), self.root.winfo_screenwidth() - 40)
        hoehe = max(600, min(gui_stil.px(860), verfuegbar))
        self._start_groesse = (breite, hoehe)                       # Schritt 82: für fenster_platzieren
        self.root.geometry("{}x{}".format(*self._start_groesse))
        self.root.minsize(min(self.mindestbreite(), breite), 600)

    def mindestbreite(self):
        """Schmalste Fensterbreite, bei der Kopf und Aktionsleiste (Start + alle Knöpfe, Nutzer 27.11.2026: Knöpfe
        einzeln, kein Menü) noch ganz sichtbar sind - gemessen in der echten Schrift (stimmt auch bei 125/150 %).
        Schritt 278: auch der breiteste Seiteninhalt (alle Seiten und Unterreiter, sichtbar oder nicht) und die
        Statusanzeige des KI-Servers mit ihrem LÄNGSTEN Text - vorher wurden spanische Häkchen-Texte abgeschnitten
        („diccionario de W…“) und die lange Meldung „nicht erreichbar“ drückte die Kopf-Felder zusammen."""
        # Bibliotheks-Titelzeilen haben die Kartenbreite als feste Breite - zum Messen auf ihren Inhalt verkleinern,
        # sonst misst sich die aktuelle Fensterbreite selbst mit (EXE-Test 07.12.2026: Mindestbreite = Bildschirm)
        # (dazu Beschriftungen mit mitlaufendem Umbruch, umbruch_folgt)
        koepfe = [kp for kp in getattr(self, "breite_anpassbar", []) if kp.winfo_exists()]
        for kp in koepfe:
            kp.anpassen(nur_inhalt=True)
        self.root.update_idletasks()
        try:
            return self._mindestbreite_messen()
        finally:
            for kp in koepfe:
                kp.anpassen()

    def umbruch_folgt(self, label, mindest=260):
        """Schritt 278: Beschriftung bricht um, sobald ihr Platz (Rasterzelle bzw. Elternelement) schmaler ist als der
        Text - lange Erklärungen bestimmten sonst die Mindestbreite des Fensters. Zum Messen der Mindestbreite gilt
        ein fester Umbruch bei `mindest` (wie die Bibliotheks-Titelzeilen: in self.breite_anpassbar, mit anpassen)."""
        eltern = label.master

        def platz():
            info = label.grid_info()
            if info:
                sp, zl = int(info["column"]), int(info["row"])
                bbox = eltern.grid_bbox(sp, zl, sp + int(info["columnspan"]) - 1, zl)
                return bbox[2] if bbox else 0
            return eltern.winfo_width()

        def anpassen(_e=None, nur_inhalt=False):
            if not label.winfo_exists():
                return
            ziel = gui_stil.px(mindest) if nur_inhalt else max(gui_stil.px(mindest), platz() - gui_stil.px(4))
            if str(label.cget("wraplength")) != str(ziel):
                label.configure(wraplength=ziel)
        eltern.bind("<Configure>", anpassen, add="+")
        label.anpassen = anpassen
        self.breite_anpassbar = getattr(self, "breite_anpassbar", []) + [label]
        anpassen(nur_inhalt=True)
        return label

    def _mindestbreite_messen(self):
        S = gui_stil
        seitenleiste = S.px(S.SEITENLEISTE_BREITE) + 1
        aktionen = self.aktionsleiste.winfo_reqwidth() if getattr(self, "aktionsleiste", None) else 0
        kopf = self.kopf_rahmen.winfo_reqwidth() if getattr(self, "kopf_rahmen", None) else 0
        kopf += self._kopf_reserve()
        rand = S.px(28) + S.px(20) * 2 + S.px(16) + 4
        # Seiteninhalt: Rollbereiche sind links px(24), rechts px(16) eingerückt; px(14) für einen möglichen Rollbalken
        inhalte = [rb.inhalt.winfo_reqwidth() for rb in getattr(self, "roll_seiten", {}).values()
                   if getattr(rb, "inhalt", None) is not None]
        inhalt = seitenleiste + max(inhalte, default=0) + S.px(24) + S.px(16) + S.px(14) + 4
        return max(900, seitenleiste + aktionen + rand, kopf + 4, inhalt)

    def _kopf_reserve(self):
        """Schritt 278: zusätzliche Kopfbreite, damit die Statusanzeige des KI-Servers auch mit ihrem längsten Text
        (z. B. „… nicht erreichbar – Server starten, dann „Prüfen““) hineinpasst - gemessen wird der Kopf mit dem
        gerade angezeigten (meist kurzen) Text."""
        lm = getattr(self, "lm_status", None)
        if lm is None:
            return 0
        try:
            schrift = tkfont.Font(root=lm, font=lm.cget("font"))
            texte = [_hp_text("schild", "ki_wird_geprueft"), _hp_text("schild", "ki_aus")]
            for server in ("LM Studio", "Ollama"):
                texte += [_hp_text("schild", "server_wird_geprueft", server=server),
                          _hp_text("schild", "nicht_erreichbar", server=server),
                          _hp_text("schild", "modelle", server=server, anzahl=99)]
            laengste = max(schrift.measure(t) for t in texte) + 2 * 8 + 6       # padx=8 je Seite + Rahmen
        except (tk.TclError, AttributeError, TypeError):
            return 0
        zeile2 = self.et_status.winfo_reqwidth() + (self.kopf_links.winfo_reqwidth() + gui_stil.px(12)
                                                    if getattr(self, "kopf_links", None) else 0)
        jetzt = max(lm.winfo_reqwidth(), zeile2)
        return max(0, laengste - jetzt)

    def pfad_zeile(self, eltern, zeile, k, werte, beschriftung=None, hilfe=None, spalte=0):
        feld = next(f for f in gui_einstellungen.FELDER if f[0] == k)
        l = ttk.Label(eltern, text=beschriftung or feld[2])
        l.grid(row=zeile, column=spalte, sticky="w", pady=3)
        self.vars[k] = tk.StringVar(value=werte[k])
        e = ttk.Entry(eltern, textvariable=self.vars[k])
        e.grid(row=zeile, column=spalte + 1, sticky="ew", padx=6, pady=3)
        for t in (e, l):                   # Hinweis auch an der Beschriftung (Nutzer 27.11.2026: „Info fehlt!“)
            gui_dialoge.Hinweis(t, hilfe if hilfe is not None else feld[3])
        self.pfad_beschriftungen = getattr(self, "pfad_beschriftungen", {})
        self.pfad_beschriftungen[k] = l                                 # für Tests

        def waehlen():
            aktuell = self.vars[k].get()
            start = aktuell if os.path.isdir(aktuell) else os.path.expanduser("~")
            gewaehlt = filedialog.askdirectory(initialdir=start, title=beschriftung or feld[2])
            if gewaehlt:
                self.vars[k].set(os.path.normpath(gewaehlt))
        knopf = ttk.Button(eltern, text=ft_sprache.text("allgemein", "durchsuchen"), command=waehlen)
        knopf.grid(row=zeile, column=spalte + 2, sticky="ew")
        self.pfad_felder = getattr(self, "pfad_felder", {})
        self.pfad_felder[k] = (e, knopf)                     # Schritt 468: während eines Laufs gesperrt

    def werte(self):
        """Alle Einstellungen in der Form der Datei. Schritt 239: die Felder aus JE_TAG_SPRACHE gehören zur gewählten
        Sprache der Tags, die übrigen Sprachen kommen aus self.sprach_werte."""
        feld = {k: (v.get("1.0", "end").strip() if isinstance(v, tk.Text) else v.get()) for k, v in self.vars.items()}
        if getattr(self, "_modell_geleert", False) and not str(feld.get("MODELL") or "").strip():
            # Schritt 394: nur die Anzeige ist leer - gespeichert bleibt die Wahl des Nutzers
            feld["MODELL"] = getattr(self, "_modell_frueher", "")
        if not hasattr(self, "sprach_werte"):
            return feld
        erg = gui_einstellungen.mit_sprach_werten(feld, self.sprach_werte)
        self.sprach_werte.update({k: erg[k] for k in self.sprach_werte if k in erg})
        return erg

    def _zeige_sprachfelder(self, sprache):
        """Schritt 239: Felder aus JE_TAG_SPRACHE mit dem Inhalt dieser Tag-Sprache füllen."""
        for k in gui_einstellungen.JE_TAG_SPRACHE:
            v = self.vars.get(k)
            if v is None:
                continue
            sk = gui_einstellungen.sprach_schluessel(k, sprache)
            text = self.sprach_werte.get(sk, gui_einstellungen.STANDARD.get(sk, ""))
            if isinstance(v, tk.Text):
                v.delete("1.0", "end")
                v.insert("1.0", text)
            else:
                v.set(text)

    def setze_werte(self, werte):
        """Werte in Dateiform in die Felder (Schritt 239: sprachabhängige Felder in der Tag-Sprache aus werte)."""
        werte = gui_einstellungen.gleiche_tag_sprache_an(dict(werte))     # Schritt 250
        if hasattr(self, "sprach_werte"):
            self.sprach_werte = gui_einstellungen.sprach_werte(werte)
            werte = gui_einstellungen.fuer_tag_sprache(werte)
        for k, v in self.vars.items():
            if isinstance(v, tk.Text):
                v.delete("1.0", "end")
                v.insert("1.0", werte[k])
            else:
                v.set(werte[k])
        if "TAG_SPRACHE" in self.vars and self.vars["TAG_SPRACHE"].get() in ft_inhalt.verfuegbar():
            ft.TAG_SPRACHE = self.vars["TAG_SPRACHE"].get()      # Schritt 239: z. B. nach „Alles importieren“

    def schreibe(self, zeile, kennung=None):
        """Zeile ins Protokoll; kennung (Schritt 211, ft_ausgabe) bestimmt Farbe, Aufteilung und Ersetzen."""
        self.log.configure(state="normal")
        # Schritt 183 (Nutzer 28.11.2026: „Ja, umbauen“): Fortschrittszeilen („Gesichter suchen: 1.250/17.788 Fotos …“)
        # nicht hundertfach untereinander - folgt eine Zeile derselben Art direkt auf die vorige, ersetzt sie diese.
        # So bleibt je Phase EINE Zeile mit dem letzten Stand; Hinweise und Ergebnis gehen nicht mehr unter.
        art = gui_texte.fortschritt_art(kennung)
        if art and getattr(self.log, "fortschritt_art", None) == art:
            self.log.delete("end-2l linestart", "end-1c")
        self.log.fortschritt_art = art
        teile = gui_texte.umbenennen_zusammenfassung(zeile, kennung)
        if teile:
            for stuecke in teile:
                for text, farbe in stuecke:
                    self.log.insert("end", text, (farbe, "umbruch") if farbe else "umbruch")
                self.log.insert("end", "\n")
        else:
            farbe = gui_texte.farbe_fuer(zeile, kennung)
            self.log.insert("end", zeile + "\n", (farbe, "umbruch") if farbe else "umbruch")
        if int(self.log.index("end-1c").split(".")[0]) > 20000:     # Speicher schonen
            self.log.delete("1.0", "2000.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    # ---------- Prüfungen ----------
    def pruefe_programme(self):
        werte = self.werte()
        server = self.ki_server()                              # Schritt 176
        if not self.lauf.laeuft():
            ft.KI_SERVER = server
        # Schritt 321 (Code-Prüfung): nur das Ergebnis der NEUESTEN Prüfung zeigen (zwei schnelle Prüfungen desselben
        # Servers: die ältere konnte zuletzt ankommen und das neue Ergebnis überschreiben)
        self._pruef_nr = nr = getattr(self, "_pruef_nr", 0) + 1

        ergebnis = {}
        laeuft = self.lauf.laeuft()

        def arbeit():
            # Code-Review 390: Ergebnis IMMER ablegen - sonst fragte abholen() nach einem unerwarteten Fehler ewig nach
            try:
                ergebnis["wert"] = pruefen()
            except Exception as e:
                ergebnis["wert"] = ((None, str(e)), [], e)

        def pruefen():
            et = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")),
                                           setzen=not laeuft)
            if server == "aus":                                # ohne KI: nicht fragen, keine Fehlermeldung
                modelle, fehler = [], None
            else:
                try:
                    # externe Prüfung 15.12.2026: mit dem Server-Typ der Oberfläche (während eines Laufs bleibt
                    # ft.KI_SERVER absichtlich der des Laufs)
                    modelle, fehler = gui_system.lade_modelle(werte.get("LM_STUDIO_URL") or ft.LM_STUDIO_URL,
                                                              server=server), None
                except Exception as e:
                    modelle, fehler = [], e
            return et, modelle, fehler

        # externe Prüfung 15.12.2026: kein root.after aus dem Hintergrund-Thread (unter Tk 9 nicht sicher) - der
        # Hauptthread holt das Ergebnis ab
        def abholen():
            try:
                if "wert" not in ergebnis:
                    self.root.after(100, abholen)
                    return
            except (RuntimeError, tk.TclError):
                return
            if nr == self._pruef_nr:
                self.zeige_status(*ergebnis["wert"], server)
        if server == "aus":
            self._schild(self.lm_status, _hp_text("schild", "ki_aus"), "grau")
        else:
            self._schild(self.lm_status, _hp_text("schild", "server_wird_geprueft", server=ft.ki_server_name(server)), "grau")
        threading.Thread(target=arbeit, daemon=True).start()
        self.root.after(100, abholen)

    def modelle_auffrischen(self):
        """Schritt 127: beim Aufklappen der Modellauswahl kurz bei LM Studio nachfragen (lokal: Millisekunden). Ist
        LM Studio nicht erreichbar, sind Liste und Feld leer (Schritt 407) - kein Fehlerfenster, die Wahl bleibt gemerkt."""
        # Schritt 130: NICHT mehr im Klick selbst fragen – „localhost“ kostet unter Windows je Verbindung
        # ca. 2 s (erst IPv6, dann IPv4), zusammen ~4 s; so lange hing das Programm und die Liste klappte nicht auf
        # (Nutzer). Jetzt klappt die bisherige Liste sofort auf, die Antwort kommt im Hintergrund nach.
        if self.lauf.laeuft() or getattr(self, "_modelle_holen", False) or self.ki_aus():
            return
        url = self.vars["LM_STUDIO_URL"].get() if "LM_STUDIO_URL" in self.vars else ft.LM_STUDIO_URL
        server = self.ki_server()
        self._modelle_holen, self._modelle_antwort, self._modelle_server = True, None, server

        def arbeit():
            try:
                self._modelle_antwort = ft.modell_liste(timeout=5, versuche=0, url=url, server=server)
            except Exception:
                self._modelle_antwort = None
            finally:
                self._modelle_holen = False
        threading.Thread(target=arbeit, daemon=True).start()
        self.root.after(100, self._modelle_abholen)

    def _modell_klick(self, e):
        """Klick in den Text des Modellfelds klappt die Liste auf (der Pfeil tut das ohnehin selbst). Nicht, wenn
        gerade Text markiert wurde (Ziehen mit der Maus) - dann will man tippen/kopieren."""
        box = self.modell_box
        try:
            if "textarea" not in str(box.identify(e.x, e.y)) or box.selection_present():
                return
            liste = str(self.root.tk.call("ttk::combobox::PopdownWindow", box))
            if not self.root.tk.call("winfo", "ismapped", liste):
                self.root.tk.call("ttk::combobox::Post", box)
        except tk.TclError:
            pass

    def _modelle_abholen(self):
        if getattr(self, "_modelle_holen", False):
            self.root.after(100, self._modelle_abholen)
            return
        modelle = self._modelle_antwort
        if getattr(self, "_modelle_server", None) != self.ki_server():
            return                                             # inzwischen anderer KI-Server gewählt: veraltet
        if modelle is None:                                    # Schritt 407: nicht erreichbar - kein Modell zeigen
            try:
                self._ki_nicht_erreichbar(ft.ki_server_name(self.ki_server()))
            except tk.TclError:
                pass
            return
        try:
            if list(self.modell_box["values"]) != list(modelle):
                self.modell_box["values"] = modelle
                # ist die Liste gerade aufgeklappt, die Einträge darin gleich mit erneuern
                liste = str(self.root.tk.call("ttk::combobox::PopdownWindow", self.modell_box)) + ".f.l"
                if self.root.tk.call("winfo", "ismapped", liste):
                    self.root.tk.call(liste, "delete", 0, "end")
                    self.root.tk.call(liste, "insert", "end", *modelle)
            self._schild(self.lm_status, _hp_text("schild", "modelle", server=ft.ki_server_name(self.ki_server()),
                                                  anzahl=len(modelle)), "ok" if modelle else "warn")
            # Schritt 394: erreichbar, aber ohne Modell. Schritt 397: danach sind wieder Modelle da - das Feld blieb sonst
            # leer, obwohl der Lauf mit der gemerkten Wahl gestartet wäre
            if not modelle or getattr(self, "_modell_geleert", False):
                self._modell_abgleichen(modelle)
        except tk.TclError:
            pass

    def _ki_nicht_erreichbar(self, name):
        """Schritt 407 (Nutzer 16.12.2026, Ollama gewählt und nicht gestartet, im Feld stand das Modell von LM Studio:
        „Ohne Verbindung - kein Modell!“): rotes Schild, Feld und Liste leer. Gespeichert bleibt die Wahl des Nutzers,
        sie kommt mit der nächsten Antwort des Servers zurück."""
        self._schild(self.lm_status, _hp_text("schild", "nicht_erreichbar", server=name), "fehler")
        self.modell_box["values"] = []
        self._modell_abgleichen([])

    def modell_nach_pruefung(self):
        """Schritt 407: Server inzwischen gestartet und gleich „Start“ gedrückt - die Prüfung war erfolgreich, also das
        gemerkte Modell wieder zeigen (der Lauf benutzt es)."""
        gemerkt = getattr(self, "_modell_frueher", "")
        if getattr(self, "_modell_geleert", False) and gemerkt and not self.vars["MODELL"].get().strip():
            self.vars["MODELL"].set(gemerkt)
            self._modell_geleert = False
            self._schild(self.lm_status, _hp_text("schild", "verbunden", server=ft.ki_server_name(self.ki_server())), "ok")

    def _modell_abgleichen(self, modelle):
        """Schritt 394 (Nutzer 16.12.2026: bei „0 Modelle“ stand das alte Modell noch im Feld): nach einer ANTWORT des
        Servers zeigt das Feld nur ein Modell, das er hat - ohne Modelle ist es leer. Das verdrängte wird gemerkt und
        kommt zurück, sobald ein Server es wieder anbietet. Nicht erreichbar (Schritt 407): wie ohne Modelle."""
        jetzt = self.vars["MODELL"].get()
        neu = ft.passendes_modell(jetzt, getattr(self, "_modell_frueher", ""), modelle)
        if neu != jetzt:
            if jetzt.strip():
                self._modell_frueher = jetzt
            self.vars["MODELL"].set(neu)
        self._modell_geleert = not modelle

    def zeige_status(self, et, modelle, fehler, server=None):
        pfad, info = et
        self._schild(self.et_status, _hp_text("schild", "exiftool" if pfad else "exiftool_fehlt", info=info),
                     "ok" if pfad else "fehler")
        server = server or self.ki_server()
        if server != self.ki_server():
            return                                            # inzwischen anderer KI-Server gewählt: veraltet
        if server == "aus":
            self._schild(self.lm_status, _hp_text("schild", "ki_aus"), "grau")
            return
        name = ft.ki_server_name(server)
        if fehler is not None:
            self._ki_nicht_erreichbar(name)
            return
        self.modell_box["values"] = modelle
        self._modell_abgleichen(modelle)
        self._schild(self.lm_status, _hp_text("schild", "modelle", server=name, anzahl=len(modelle)),
                     "ok" if modelle else "warn")

    def _reiter_gewechselt(self, _reiter=None):
        # Schritt 86/95: „Gesichter“ und „Ordner bereinigen“/„Sicherungen“ haben je eine eigene Ausgabe
        name = self._reiter_name()
        # Schritt 199 (Code-Prüfung): „Haustiere“ hat ein eigenes Protokoll - vorher teilte es sich eins mit „Gesichter“,
        # und eine Aufgabe auf der einen Seite löschte das Protokoll der anderen
        art = ("gesichter" if name == "Gesichter" else "tiere" if name == "Haustiere" else
               # Schritt 432: „Ordner prüfen“ mit eigenem Protokoll (nach einem Seitenwechsel stand dort das des Laufs)
               "pruefen" if name == "Ordner prüfen" else "verzeichnis" if name == "Inhaltsverzeichnis" else
               "werkzeuge" if name in ("Ordner bereinigen", "Sicherungen") else "lauf")
        # Schritt 115: Solange etwas läuft, zeigt JEDER Reiter die Ausgabe der laufenden Aufgabe - im Reiter
        # „Gesichter“ stand sonst während eines Laufs noch das alte „Gesichter lernen“ (Nutzer, 24.11.2026)
        if hasattr(self, "lauf") and self.lauf.laeuft():
            art = next((a for a, w in self.ausgaben.items() if w is self.log), art)
        self._ausgabe_fuer(art, nur_zeigen=True)
        self.root.after_idle(self._teiler_anpassen)
        if name == "Gesichter" and not (hasattr(self, "lauf") and self.lauf.laeuft()):
            self.gesichter_status_zeigen()                     # Schritt 155: Stand der drei Schritte auffrischen
        if name == "Haustiere" and not (hasattr(self, "lauf") and self.lauf.laeuft()):
            self.tiere_status_zeigen()                         # Schritt 188
        if name == "Ordner bereinigen":
            self.uebrig_zeigen()                               # Schritt 158: Stand von Schritt 2
        if name == "Inhaltsverzeichnis" and hasattr(self, "vz_baum"):
            self.vz_suchen()                                   # Schritt 560: was gibt es schon (auch während eines Laufs)
        try:
            if self._reiter_name() == "Sicherungen":            # Schritt 78: Seite liegt in RollSeite
                self.sicherungen_warten() if self.lauf.laeuft() else self.backups_aktualisieren()      # Schritt 538
        except (KeyError, tk.TclError):
            pass

    # ---------- Sonstiges ----------
    def _ordner(self):
        return gui_einstellungen.einlesen("BILD_ORDNER", "pfad", self.vars["BILD_ORDNER"].get())

    def inhaltsverzeichnis_pfad(self, ordner=None):
        """Schritt 371: Pfad des vorhandenen Inhaltsverzeichnisses im (Bilder-)Ordner - leer, wenn es keines gibt."""
        o = ordner or self._ordner()
        return ft_verzeichnis.vorhandenes_verzeichnis(o) if o else ""

    def inhaltsverzeichnis_oeffnen(self, ordner=None):
        """Schritt 371 (Nutzer 13.12.2026: „Gibt es eine kurze Variante, das Inhaltsverzeichnis zu öffnen?“): die
        vorhandene Datei gleich im Browser öffnen - ohne neu einzulesen (das macht die Seite „Inhaltsverzeichnis“)."""
        p = self.inhaltsverzeichnis_pfad(ordner)
        if p and os.path.isfile(p):
            gui_system.oeffne(p)
            return True
        messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("verzeichnis", "fehlt"))
        return False

    def verzeichnis_knopf_schalten(self, *_):
        """Schritt 371: Knopf „Inhaltsverzeichnis“ grau, solange es im Bilderordner noch keines gibt."""
        try:
            da = os.path.isfile(self.inhaltsverzeichnis_pfad())
        except (TypeError, ValueError, OSError):
            da = False
        k = getattr(self, "verzeichnis_knopf", None)          # Schritt 560: der auf „Alben“ führt auf die Seite
        if k is not None:
            try:
                k.sperren(not da)
            except tk.TclError:
                pass

    def bericht_oeffnen(self):
        ordner = self._ordner()
        bericht = (gui_system.neueste_datei(ordner, ("_Tagging_*.csv", "Tagging_*.csv"))   # neuer und alter Name (Schritt 56)
                   if os.path.isdir(ordner) else None)
        if bericht:
            gui_system.oeffne(bericht)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_bericht"))

    def vergleich_oeffnen(self, ordner=None):
        pfad = ft.vergleich_pfad(ordner or self._ordner())        # Schritt 336: ordner = Lauf vor dem Herunterfahren
        if os.path.isfile(pfad):
            gui_system.oeffne(pfad)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_vergleich"))

    def ordner_oeffnen(self):
        if os.path.isdir(self._ordner()):
            gui_system.oeffne(self._ordner())

    def problemfotos_oeffnen(self, ordner=None):
        """Fenster „Problemfotos“ für den eingestellten Bilderordner (Schritt 69); ist es schon offen, nach vorne
        holen und neu einlesen. Schritt 336: ordner = Ordner eines früheren Laufs (Zusammenfassung nach dem
        Herunterfahren)."""
        ordner = ordner or self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_bilderordner",
                                                                  ordner=ordner or _hp_text("oeffnen", "nicht_eingestellt")))
            return None
        f = self.problem_fenster
        if f and f.fenster.winfo_exists():
            f.neu_laden(ordner)
            gui_dialoge.werkzeug_vorne(f.fenster)               # Schritt 443
            return f
        self.problem_fenster = gui_problemfotos.ProblemFenster(self, ordner)
        return self.problem_fenster

    def lauf_uebersicht_oeffnen(self, csv_pfad=None):
        """Schritt 328: Fenster „Lauf-Übersicht“ für den Bilderordner - csv_pfad = dieser Lauf, sonst der neueste. Ist
        es schon offen, nach vorne holen und neu einlesen."""
        ordner = self._ordner()
        if csv_pfad:
            ordner = os.path.dirname(csv_pfad)
        if not ordner or not os.path.isdir(ordner):
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_bilderordner",
                                                                  ordner=ordner or _hp_text("oeffnen", "nicht_eingestellt")))
            return None
        f = self.uebersicht_fenster
        try:
            if f and f.fenster.winfo_exists():
                f.neu_laden(ordner, csv_pfad)
                gui_dialoge.werkzeug_vorne(f.fenster)               # Schritt 443
                return f
        except tk.TclError:
            pass
        self.uebersicht_fenster = gui_uebersicht.UebersichtFenster(self, ordner, csv_pfad)
        return self.uebersicht_fenster

    # ---------- Übergabe von Fotiqueta Albums (Schritt 502, uebergabe.py) ----------
    def _uebergabe_horchen(self):
        """Etwa jede Sekunde: liegt eine Übergabe von Fotiqueta Albums im Eingang? Nicht, solange eine Rückfrage offen
        ist (die Übergabe wartet dann im Eingang, längstens uebergabe.GUELTIG Sekunden)."""
        try:
            if os.path.exists(uebergabe.eingang("fotiqueta")) and self.root.grab_current() is None:
                d = uebergabe.abholen("fotiqueta")
                if d:
                    self.uebergabe_anwenden(d)
        except tk.TclError:
            return
        finally:
            try:
                self.root.after(1000, self._uebergabe_horchen)
            except tk.TclError:
                pass

    def uebergabe_anwenden(self, d):
        """Fotiqueta Albums übergibt einen Bilderordner (Ziel „editor“, „In Fotiqueta öffnen“): den Tag-Editor mit diesem
        Ordner öffnen. Ist er schon offen, wechselt er dorthin bzw. liest ihn neu ein (Albums hat vielleicht Alben in die
        Fotos geschrieben) - vorher die übliche Rückfrage zu ungeschriebenen Änderungen. Der Bilderordner im Hauptfenster
        bleibt. GRENZE (Nutzer 19.12.2026): eine Übergabe trägt nur Ordner, Ziel und Album (uebergabe.FELDER), nie
        Zugangsdaten."""
        gui_dialoge.fenster_nach_vorne(self.root)
        return self.tageditor_oeffnen(ordner=d["ordner"])

    # ---------- Tag-Editor (Schritt 129) ----------
    def tageditor_oeffnen(self, ordner=None, auswahl=None, nur=False):
        """Fenster „Tag-Editor“ für den Bilderordner; ist es schon offen, nach vorne holen. nur (Schritt 446): nur die Fotos
        aus auswahl zeigen (Esc zeigt alle)."""
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("lauf", "laeuft_schon"))
            return None
        werte = self.werte()
        # Schritt 200 (externe Prüfung): wie beim Schreiben im Tag-Editor nur prüfen, was er braucht - ungültige
        # KI-Einstellungen (z. B. leere Tag-Anzahl) blockierten sonst schon das Öffnen
        fehler = gui_einstellungen.uebernehme_einstellungen(werte, pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("lauf", "korrigieren") + "\n\n- " + "\n- ".join(fehler))
            return None
        pfad, info = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("oeffnen", "exiftool", info=info))
            return None
        if not self.ordner_angaben_schliessen():                  # Schritt 366: nur EIN Fenster bearbeitet
            return None
        ordner_vorgegeben = bool(ordner)
        ordner = ordner or self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_bilderordner",
                                                                  ordner=ordner or _hp_text("oeffnen", "nicht_eingestellt")))
            return None
        f = self.tageditor_fenster
        if f and not f.geschlossen and f.fenster.winfo_exists():
            gui_dialoge.werkzeug_vorne(f.fenster)               # Schritt 443
            if ordner_vorgegeben or auswahl:                     # Schritt 235: Ordner/Auswahl nicht verwerfen
                f.zeige_ordner(ordner, auswahl, nur=nur)
            return f
        self.tageditor_fenster = gui_tageditor.TagEditorFenster(self, ordner, auswahl=auswahl, nur=nur)   # Schritt 233
        return self.tageditor_fenster

    def tageditor_aufgabe(self, funktion, titel, nach_ende=None):
        ft.ABBRUCH_ANGEFORDERT = False
        self._starte_aufgabe(funktion, titel, nach_ende=nach_ende)
        self.stopp_knopf.configure(state="normal")             # Schreiben lässt sich vor dem nächsten Foto stoppen

    def beim_schliessen(self):
        # Schritt 129: Tag-Editor mit ungeschriebenen Änderungen - Schritt 175: ZUERST fragen. Seine Änderungen gibt es
        # nur im Speicher; die bestätigten Namen im Fenster „Gesichter“ sind dagegen gespeichert (gehen beim Schließen
        # nicht verloren). Vorher endete „Jetzt schreiben“ für die Gesichter mit dem Beenden - die Tag-Editor-Änderungen
        # waren dann ohne Rückfrage weg.
        # Schritt 492 (Code-Prüfung): „Nacharbeiten“ legt gerade viele Duplikate in den Papierkorb - erst anhalten lassen
        # (sein Fenster meldet das), sonst bräche das Löschen mittendrin ab und die Liste Papierkorb_….csv fehlte
        nf = getattr(self, "nacharbeiten_fenster", None)
        if nf is not None and getattr(nf, "_loescht", False):
            nf.schliessen()
            return
        t = getattr(self, "tageditor_fenster", None)
        if t and not t.geschlossen and t.fenster.winfo_exists() and not self.lauf.laeuft():
            wahl = t.offene_fragen("Programm")
            if wahl is None:
                return
            if wahl == "schreiben":
                if t.schreiben(alle=True, bestaetigt=True, danach_schliessen=True):
                    self.schliessen_nach_ende = True
                return
        # Schritt 375 (externe Prüfung M3): ungespeicherte Eingaben im Fenster „Ordner-Angaben“ erst erfragen - vorher
        # gingen sie beim Beenden still verloren
        if not self.lauf.laeuft() and hasattr(self, "ordner_angaben_schliessen") and not self.ordner_angaben_schliessen():
            return
        # Schritt 88: offenes Fenster „Gesichter“ mit bestätigten, noch nicht geschriebenen Namen - erst fragen
        # (Schritt 188: ebenso „Tiere zuordnen“)
        fenster = [getattr(self, "gesichter_fenster", None), getattr(self, "tiere_fenster", None)]
        for nr, f in enumerate(fenster):
            if f and f.fenster.winfo_exists() and not self.lauf.laeuft():
                wahl = f.offene_namen_fragen("Programm")
                if wahl is None:
                    return
                if wahl == "schreiben":
                    if f.schreiben(bestaetigt=True, danach_schliessen=True):
                        self.schliessen_nach_ende = True       # schließt nach dem Schreiben selbst
                        # Schritt 199 (Code-Prüfung): hat das ANDERE Fenster auch noch offene Namen, nach dem Schreiben
                        # noch einmal fragen - vorher schloss das Programm ohne Rückfrage zum Fenster „Tiere zuordnen“
                        self._schliessen_erneut_fragen = any(
                            g and g.fenster.winfo_exists() and g.vs.zu_schreiben() for g in fenster[nr + 1:])
                    return
        if self.lauf.laeuft():
            if self._schliessen_waehrend_lauf_fragen():
                # Schritt 425 (Code-Durchsicht): der Lauf ist fertig geworden, während die Frage offen war - gleich
                # schließen (vorher blieb das Programm offen und beendete sich erst nach der NÄCHSTEN Aufgabe von selbst)
                if not self.lauf.laeuft():
                    self.root.after(50, self.beim_schliessen)
                    return
                self.schliessen_nach_ende = True
                self.stoppen()
            return
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.fenster_merken()                            # Schritt 82
        self.alles_beenden()

    def _schliessen_waehrend_lauf_fragen(self):
        """Schritt 482 (Nutzer-Bild 19.12.2026: beim Schließen während „Ordner prüfen“ kam „Ein Lauf ist aktiv. Nach dem
        aktuellen Bild stoppen …?“ mit Ja/Nein): Rückfrage im Stil der Start-Rückfrage (Designregel 9) - beim KI-Lauf wie
        bisher, bei jeder anderen Aufgabe mit ihrem Namen; Knöpfe mit Verb, nichts in Klammern."""
        def t(schl, **w):
            return _hp_text("schliessen_frage", schl, **w)
        if getattr(self, "aufgabe_art", None) == "aufgabe":
            kopf = t("aufgabe_kopf", titel=str(getattr(self, "aufgabe_titel", "") or "").rstrip(" .…"))
            abschnitte, ja = [("text", t("aufgabe_text")), ("klein", t("aufgabe_klein"))], t("aufgabe_ja")
        else:
            kopf, ja = t("lauf_kopf"), t("lauf_ja")
            abschnitte = [("text", t("lauf_text")), ("klein", t("lauf_klein"))]
        return gui_dialoge.rueckfrage(self.root, kopf, abschnitte, ja, nein=t("weiter"))

    def alles_beenden(self):
        """Nutzer 27.11.2026: „Ein Programm kann offen bleiben, obwohl es beendet wird“ - JEDES eigene Fenster schließen
        und noch laufende ExifTool-Prozesse (samt perl.exe) beenden, dann das Hauptfenster. Den Prozess selbst beendet
        danach starte_gui (nichts bleibt im Task-Manager)."""
        self.beendet = True                                    # Schritt 162: Fenster frischen beim Schließen nichts mehr auf
        for w in list(self.root.winfo_children()):
            if isinstance(w, tk.Toplevel):
                try:
                    w.destroy()
                except tk.TclError:
                    pass
        try:
            ft.beende_alle()
        except Exception:
            pass
        self.root.destroy()
