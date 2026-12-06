"""Fotiqueta: Hauptfenster (App): Aufbau, Lauf, Prüfungen, Ausgabe, Einstellungen.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import sys
import time
import queue
import threading
import traceback
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_verknuepfung                 # Desktop-Verknüpfung (Schritt 75)
import ft_sprache                      # Schritt 206: Texte der Meldung „Neue Vorgaben“ (sprachen\<kürzel>\einstellungen.json)
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung (statt Text auswerten)
import ft_inhalt                       # Schritt 239: Felder je Sprache der Tags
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


def _hp_text(*pfad, **werte):
    """Schritt 220 (Regel 8): Texte des Hauptfensters (Datei sprachen\\<sprache>\\haupt.json)."""
    return ft_sprache.text("haupt", *pfad, **werte)


# ----------------------------------------------------------------------------------------------------------------
# Lauf im Hintergrund
# ----------------------------------------------------------------------------------------------------------------
class QueueSchreiber:
    """Leitet print-Ausgaben zeilenweise in eine Queue (Anzeige im Fenster)."""
    def __init__(self, q):
        self.q, self.puffer = q, ""

    def write(self, text):
        self.puffer += str(text)
        while "\n" in self.puffer:
            zeile, self.puffer = self.puffer.split("\n", 1)
            self.q.put(("zeile", zeile, None))
        return len(str(text))

    def flush(self):
        if self.puffer:
            self.q.put(("zeile", self.puffer, None))
            self.puffer = ""

    def mit_kennung(self, text, kennung):
        """Schritt 211: Zeile mit Kennung (ft_ausgabe.HOERER) - in derselben Queue wie print, also in der richtigen
        Reihenfolge. Die Kennung hängt an der ersten nicht leeren Zeile, Folgezeilen bekommen nur die Farbe."""
        self.flush()
        zeilen = str(text).split("\n")
        erste = next((i for i, z in enumerate(zeilen) if z.strip()), 0)
        nur_stufe = {"stufe": kennung["stufe"]} if kennung.get("stufe") else None
        for i, z in enumerate(zeilen):
            self.q.put(("zeile", z, kennung if i == erste else (nur_stufe if z.strip() else None)))


class Lauf:
    def __init__(self):
        self.q = queue.Queue()
        self.thread = None
        self.stopp_gewuenscht = False
        self.reserviert = False         # Schritt 269: Start vorgemerkt (KI-Prüfung läuft) - zählt als „läuft“

    def laeuft(self):
        """Läuft eine Aufgabe - oder ist der Start vorgemerkt (Schritt 269: während der KI-Prüfung darf keine andere
        Aufgabe beginnen, sonst liefen danach zwei gleichzeitig auf denselben Fotos)."""
        return self.reserviert or (self.thread is not None and self.thread.is_alive())

    def starte(self, ziel=None):
        """ziel = auszuführende Funktion (Standard: Tagging-Lauf). Ausgaben landen immer im Fenster."""
        if self.thread is not None and self.thread.is_alive():      # Schritt 269: nie zwei Arbeiter zugleich
            raise RuntimeError("Lauf.starte: es läuft schon eine Aufgabe")
        self.reserviert = False
        self.stopp_gewuenscht = False
        self.ziel = ziel or ft.main
        self.thread = threading.Thread(target=self._arbeite, daemon=True)
        self.thread.start()

    def stoppe(self):
        """Stopp nach dem aktuellen Bild. main() setzt das Signal beim Start zurück - deshalb wird es bei jedem
        Abholen der Ausgabe erneut gesetzt (siehe halte_stopp_aufrecht)."""
        self.stopp_gewuenscht = True
        ft.ABBRUCH_ANGEFORDERT = True

    def halte_stopp_aufrecht(self):
        if self.stopp_gewuenscht and self.laeuft():
            ft.ABBRUCH_ANGEFORDERT = True

    def _arbeite(self):
        alt_out, alt_err = sys.stdout, sys.stderr
        schreiber = QueueSchreiber(self.q)
        sys.stdout = sys.stderr = schreiber
        ft_ausgabe.HOERER = schreiber.mit_kennung               # Schritt 211: Zeilen mit Kennung
        try:
            getattr(self, "ziel", ft.main)()
        except FileNotFoundError as e:
            ft_ausgabe.zeile(_hp_text("abbruch", fehler=e), art="abbruch", stufe="fehler")
        except Exception:
            traceback.print_exc()
        finally:
            try:
                ft.rechtschreibung_freigeben()                     # Schritt 247: Prüfer dieses Threads freigeben
            except Exception:
                pass
            schreiber.flush()
            ft_ausgabe.HOERER = None
            sys.stdout, sys.stderr = alt_out, alt_err
            self.q.put(("ende", None))


class _KnopfZustand:
    """Stellvertreter für start_knopf / stopp_knopf: Die Lauf-Logik schaltet weiter beide (state="normal"/"disabled"),
    angezeigt wird EIN Knopf (Schritt 151, Nutzer 27.11.2026: Start/Stopp als ein Knopf – „passt gut“)."""

    def __init__(self, besitzer, name):
        self.besitzer, self.name, self.state = besitzer, name, "normal" if name == "start" else "disabled"

    def configure(self, **kw):
        if "state" in kw:
            self.state = str(kw["state"])
            self.besitzer.zeigen()

    config = configure

    def cget(self, schluessel):
        return self.state if schluessel == "state" else self.besitzer.knopf.cget(schluessel)

    def __getitem__(self, schluessel):
        return self.cget(schluessel)

    def instate(self, zustaende):
        gesperrt = self.state == "disabled"
        return all((z == "disabled") == gesperrt if not z.startswith("!") else (z[1:] == "disabled") != gesperrt
                   for z in zustaende)

    def invoke(self):
        if self.state != "disabled":
            return self.besitzer.app.starten() if self.name == "start" else self.besitzer.app.stoppen()


class StartStopp:
    """Ein Knopf für Start und Stoppen: „▶ Start“ (blau) → „■ Stoppen“ (rot) → nach dem Klick grau „Wird gestoppt …“,
    bis das aktuelle Foto fertig ist. Etwa 1 s nach dem Start gesperrt (kein Stopp durch einen Doppelklick)."""
    SPERRE_MS = 1000

    def __init__(self, app, eltern):
        self.app = app
        self.knopf = gui_stil.Knopf(eltern, _hp_text("start"), self._klick, art="primaer", gross=True,
                                    hinweis=_hp_text("start_hinweis"))
        self.start, self.stopp = _KnopfZustand(self, "start"), _KnopfZustand(self, "stopp")
        self._gesperrt_bis = 0.0
        self._stopp_vorher = False

    def _klick(self):
        if self.stopp.state != "disabled":
            if time.time() < self._gesperrt_bis:
                return
            self.stopp.invoke()
        elif self.start.state != "disabled":
            self.start.invoke()

    def zeigen(self):
        k = self.knopf
        stopp_an = self.stopp.state != "disabled"
        if stopp_an and not self._stopp_vorher:            # gerade gestartet: kurz sperren
            self._gesperrt_bis = time.time() + self.SPERRE_MS / 1000
            try:
                k.after(self.SPERRE_MS + 20, self.zeigen)
            except tk.TclError:
                pass
        self._stopp_vorher = stopp_an
        laeuft = hasattr(self.app, "lauf") and self.app.lauf.laeuft()
        if stopp_an:
            k.configure(text=_hp_text("stoppen"))
            k.farbe("stopp")
            k.sperren(time.time() < self._gesperrt_bis)
        elif self.start.state != "disabled":
            k.configure(text=_hp_text("start"))
            k.farbe("primaer")
            k.sperren(False)
        else:
            gestoppt = laeuft and getattr(self.app.lauf, "stopp_gewuenscht", False)
            k.configure(text=_hp_text("wird_gestoppt") if gestoppt else _hp_text("start"))
            k.farbe("sekundaer")                           # gesperrt: grau statt blau
            k.sperren(True)


class App(gui_seite_einstellungen.SeiteEinstellungen, gui_seite_gesichter.SeiteGesichter, gui_tiere.SeiteHaustiere, gui_seite_sicherungen.SeiteSicherungen, gui_seite_bereinigen.SeiteBereinigen):
    def __init__(self, root, einstellungs_pfad=None):
        self.root = root
        self.einstellungs_pfad = einstellungs_pfad
        self.lauf = Lauf()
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
        self.kopf_symbole = {}                                 # Schritt 164: Symbol im Seitenkopf
        self.ablagen, self.protokoll_offen, self.protokoll_kopf = {}, {}, {}
        self.werkzeug_teile, self.protokoll_manuell = {}, set()          # Schritt 159
        self.seiten, self.roll_seiten, self.bibliothek_infos = {}, {}, []
        self.hilfe_links, self.feld_widgets, self._baut_unter = {}, {}, None
        root.bind("<F1>", self.hilfe_oeffnen)            # Schritt 152: Hilfe zur sichtbaren Seite
        self.automatisch_eingeklappt = False
        self.gesichter_fenster = self.tageditor_fenster = self.problem_fenster = self.tiere_fenster = None
        self.nacharbeiten_fenster = None                    # Schritt 205
        self.kopf(werte)
        haupt = tk.Frame(root, bg=gui_stil.BG)
        haupt.pack(fill="both", expand=True)
        self.haupt = haupt
        self.seitenleiste(haupt)
        self.seiten_flaeche = tk.Frame(haupt, bg=gui_stil.BG)
        self.seiten_flaeche.pack(side="left", fill="both", expand=True)
        self.baue_ausgabe()                    # Fortschritt + Ausgaben: EIN Satz, wandert zur sichtbaren Seite
        self.baue_seite_taggen(werte)
        self.baue_reiter_gesichter(self.werkzeug_seite("gesichter", "Gesichter"), werte)
        self.baue_seite_haustiere(self.werkzeug_seite("haustiere", "Haustiere"), werte)     # Schritt 188
        self.baue_seite_tageditor()
        self.baue_reiter_sicherungen(self.werkzeug_seite("sicherungen", "Sicherungen"), werte)
        self.baue_seite_bereinigen(self.werkzeug_seite("bereinigen", "Ordner bereinigen"))   # Schritt 158
        self.baue_seite_system(werte)
        self.backup_seite = self.seiten["Sicherungen"]
        self._sicherung_schild_verbinden()
        # Umbau-Schritt 4: „ALLE Tags ersetzen“ folgt dem Sicherungsordner (ausgrauen, Hinweis)
        self.vars["SICHERUNG_ORDNER"].trace_add("write", lambda *_: self.root.after_idle(self._modus_zeigen))
        self._modus_zeigen()
        # Schritt 176: KI-Server (auch beim Laden/Importieren von Einstellungen)
        self.vars["KI_SERVER"].trace_add("write", lambda *_: self.root.after_idle(self._ki_server_zeigen))
        self._ki_server_zeigen()
        for k in ("GESICHTER_IM_LAUF", "GESICHTER_IM_VERGLEICH"):      # Schritt 155: Statuszeile unter „Durchlauf“
            self.vars[k].trace_add("write", lambda *_: self.gesichter_zeile_zeigen())
        self.gesichter_zeile_zeigen()
        self.zeige_seite("taggen")
        self.passe_fenstergroesse(haupt)
        self.fenster_platzieren()                        # Schritt 82: ganz sichtbar, letzte Ansicht
        self.root.after(200, self.pruefe_programme)
        self.root.after(100, self.lese_queue)
        self.root.after(1500, self.verknuepfung_beim_start)
        self.root.after(800, self.sicherungen_zahl_zeigen)   # Schritt 158: Zahl-Schild „Sicherungen“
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

        rechts = tk.Frame(k, bg=S.KARTE)
        rechts.pack(side="right", fill="y", padx=S.px(16), pady=S.px(8))
        mitte = tk.Frame(k, bg=S.KARTE)
        mitte.pack(side="left", fill="x", expand=True, padx=(S.px(24), S.px(8)), pady=S.px(8))
        mitte.columnconfigure(1, weight=1)
        self.pfad_zeile(mitte, 0, "BILD_ORDNER", werte, _hp_text("kopf", "bilderordner"))
        ttk.Label(mitte, text=_hp_text("kopf", "ki_modell")).grid(row=1, column=0, sticky="w", pady=3)
        self.vars["MODELL"] = tk.StringVar(value=werte["MODELL"])
        # Schritt 127: beim Aufklappen die Liste neu holen (im Hintergrund heruntergeladene Modelle erschienen sonst
        # erst nach „Prüfen“ oder einem Neustart)
        self.modell_box = ttk.Combobox(mitte, textvariable=self.vars["MODELL"], postcommand=self.modelle_auffrischen)
        self.modell_box.grid(row=1, column=1, sticky="ew", padx=6, pady=3)
        gui_dialoge.Hinweis(self.modell_box, next(f[3] for f in gui_einstellungen.FELDER if f[0] == "MODELL"))
        # Nutzer 27.11.2026: Klick ins Feld öffnet die Liste (vorher nur der kleine Pfeil); Tippen geht weiter, nach
        # Esc bzw. dem Schließen der Liste. Nach der Auswahl keine Markierung (blieb grau stehen).
        self.modell_box.bind("<ButtonRelease-1>", self._modell_klick, add="+")
        self.modell_box.bind("<<ComboboxSelected>>", lambda e: (self.modell_box.selection_clear(),
                                                                self.modell_box.icursor("end")), add="+")
        ttk.Button(mitte, text=_hp_text("kopf", "pruefen"), command=self.pruefe_programme).grid(row=1, column=2, sticky="ew", pady=3)
        schilder = tk.Frame(mitte, bg=S.KARTE)
        schilder.grid(row=0, column=3, rowspan=2, sticky="w", padx=(S.px(12), 0))
        self.lm_status = tk.Label(schilder, font=(S.SCHRIFT, 8, "bold"), padx=8, pady=3, anchor="w")
        self.lm_status.pack(anchor="w", pady=(0, 4))
        self.et_status = tk.Label(schilder, font=(S.SCHRIFT, 8, "bold"), padx=8, pady=3, anchor="w")
        self.et_status.pack(anchor="w")
        self.lm_status.hinweis = gui_dialoge.Hinweis(self.lm_status, _hp_text("schild", "ki_hinweis"))
        self.et_status.hinweis = gui_dialoge.Hinweis(self.et_status, _hp_text("schild", "exiftool_hinweis"))
        self._schild(self.lm_status, _hp_text("schild", "ki_wird_geprueft"), "grau")
        self._schild(self.et_status, _hp_text("schild", "exiftool_wird_geprueft"), "grau")
        # Doku-Links (öffnen die Datei neben der EXE, sonst die Fassung auf GitHub). Schritt 77: ohne Dateiformat.
        self.doku_links = {}
        zeile = tk.Frame(rechts, bg=S.KARTE)
        zeile.pack(anchor="ne")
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
        for w in (z, s, t):
            w.bind("<Button-1>", lambda e, k=schl: self.zeige_seite(k))
            w.bind("<Enter>", lambda e, k=schl: self.nav_farbe(k, hover=True))
            w.bind("<Leave>", lambda e, k=schl: self.nav_farbe(k))
        z.bind("<Return>", lambda e, k=schl: self.zeige_seite(k))
        z.bind("<space>", lambda e, k=schl: self.zeige_seite(k))
        self.nav[schl] = (z, s, t)
        self.nav_zahl[schl] = zahl

    def nav_farbe(self, schl, hover=False):
        S = gui_stil
        z, s, t = self.nav[schl]
        aktiv = schl == self.aktive_seite
        bg = S.SEITE_AKTIV if aktiv else S.SEITE_HOVER if hover else S.SEITE
        for w in (z, s, t):
            w.configure(bg=bg)
        z.configure(highlightbackground=bg)
        s.configure(fg="white" if aktiv else S.SEITE_TEXT)
        t.configure(fg="white" if aktiv else S.SEITE_TEXT, font=(S.SCHRIFT, 10, "bold" if aktiv else "normal"))

    def setze_nav_zahl(self, schl, zahl):
        """Kleines Zahl-Schild in der Seitenleiste (z. B. Anzahl gesicherter Läufe); 0/None = ausblenden."""
        l = self.nav_zahl.get(schl)
        if l is None:
            return
        if zahl:
            l.configure(text=ft_zahlen.zahl(zahl))
            if not l.winfo_manager():
                l.pack(side="right", padx=(0, gui_stil.px(10)))
        elif l.winfo_manager():
            l.pack_forget()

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
        self.protokoll_offen[schl] = offen
        ablage = self.ablagen[schl]
        if offen:
            ablage.pack(fill="both", expand=True)
        else:
            ablage.pack_forget()
        self.protokoll_kopf[schl].configure(text=_hp_text("protokoll", "ausblenden" if offen else "anzeigen"))
        self._werkzeug_anordnen(schl)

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
        knapp = True
        if masse:
            platz, bedarf, kopf, mindest = masse
            knapp = platz - bedarf - kopf < (mindest if offen else 0)
        if knapp:                                              # Leiste unten zuerst, Inhalt dehnbar und rollend
            rb.pack_propagate(True)
            unten.pack_configure(side="bottom", fill="both" if offen else "x", expand=bool(offen), before=rb)
            rb.pack_configure(fill="both", expand=True)
        else:                                                  # Inhalt so hoch wie nötig, Protokoll direkt darunter
            rb.pack_propagate(False)
            rb.configure(height=max(1, bedarf))
            rb.pack_configure(fill="x", expand=False)
            unten.pack_configure(side="top", fill="both" if offen else "x", expand=bool(offen), after=rb)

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
        fr.columnconfigure(0, weight=1)
        self.balken = ttk.Progressbar(fr, mode="determinate", style="Fort.Horizontal.TProgressbar")
        self.balken.grid(row=0, column=0, sticky="ew", pady=(2, 0))
        # Schritt 159 (Nutzer 27.11.2026: „was macht ein fetter grauer Balken?“): dünn und erst sichtbar, wenn ein Lauf
        # oder eine Aufgabe beginnt - danach bleibt er (voll) stehen, bis der nächste Vorgang startet
        self.balken.grid_remove()
        self.fortschritt_text = tk.Label(fr, text=ft_sprache.text("allgemein", "bereit"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.fortschritt_text.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.ausgabe_rahmen = ausgabe = tk.Frame(f, bg=S.KARTE)
        ausgabe.columnconfigure(0, weight=1)
        ausgabe.rowconfigure(0, weight=1)
        # Lange Zeilen umbrechen; Folgezeilen rücken bis hinter die Bildnummer ein (jedes Foto ein eigener Block).
        log_schrift = tkfont.Font(family="Consolas", size=9)
        # Schritt 86/95: drei Ausgaben an derselben Stelle - Tagging-Läufe, „Gesichter“, Werkzeuge (Ordner
        # bereinigen, Sicherungen). Sichtbar ist die zur Seite passende; self.log ist die der laufenden Aufgabe.
        self.ausgaben = {}
        self.status_je_ausgabe, self.status_besitzer = {}, "lauf"
        for art in ("lauf", "gesichter", "tiere", "werkzeuge"):   # Schritt 199: „Haustiere“ mit eigenem Protokoll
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

    def baue_seite_taggen(self, werte):
        """„Fotos taggen“: Modus-Umschalter + Sicherungs-Schild oben, vier Unterreiter, unten Aktionen, Statuswerte,
        Fortschritt und Ausgabe."""
        S = gui_stil
        a = self.ansicht("taggen")
        mod = tk.Frame(a, bg=S.BG)
        mod.pack(fill="x", padx=S.px(28))
        seg = tk.Frame(mod, bg=S.SEG_GRUND, highlightthickness=1, highlightbackground=S.SEG_RAND)
        seg.pack(side="left")
        self.seg_knoepfe = {}
        for wert, text, _ in S.MODI:
            l = tk.Label(seg, text=text, font=(S.SCHRIFT, 10), padx=S.px(16), pady=S.px(6), cursor="hand2",
                         bg=S.SEG_GRUND, fg=S.REITER_TEXT, takefocus=1)
            l.pack(side="left", padx=2, pady=2)
            for ereignis in ("<Button-1>", "<Return>", "<space>"):
                l.bind(ereignis, lambda e, w=wert: self.setze_modus(w))
            l.bind("<Enter>", lambda e, w=wert: self._seg_hover(w, True))
            l.bind("<Leave>", lambda e, w=wert: self._seg_hover(w, False))
            self.seg_knoepfe[wert] = l
        self.sicherung_schild = tk.Label(mod, font=(S.SCHRIFT, 9, "bold"), padx=10, pady=5, cursor="hand2")
        self.sicherung_schild.pack(side="right")
        self.sicherung_schild.bind("<Button-1>", lambda e: self.zeige_seite("sicherungen"))
        gui_dialoge.Hinweis(self.sicherung_schild, _hp_text("sicherung_schild", "hinweis"))
        self.modus_info = tk.Label(a, font=(S.SCHRIFT, 9), bg=S.BG, fg=S.GRAU, anchor="w")
        self.modus_info.pack(fill="x", padx=S.px(30), pady=(S.px(5), 0))

        # Unterreiter + Inhalt (einklappbar)
        # Schritt 159 (Nutzer 27.11.2026: „Wie vermeiden wir übrig gebliebenen Platz?“): die Optionen sind genau so hoch
        # wie der HÖCHSTE Unterreiter (gemessen, nichts springt beim Wechsel) - den Rest bekommt das Protokoll unten
        self.optionen = tk.Frame(a, bg=S.BG)
        self.optionen.pack(fill="x", pady=(S.px(10), 0))
        leiste = tk.Frame(self.optionen, bg=S.BG)
        leiste.pack(fill="x", padx=S.px(28))
        tk.Frame(self.optionen, bg=S.SEG_RAND, height=2).place(in_=leiste, relx=0, rely=1.0, relwidth=1.0, y=-2)
        rahmen = tk.Frame(self.optionen, bg=S.BG, height=S.px(300))
        rahmen.pack(fill="x")
        rahmen.pack_propagate(False)
        self.unter_rahmen = rahmen
        rahmen.bind("<Configure>", lambda e: self.root.after_idle(self._optionen_hoehe_anpassen))
        self.unter, self.unter_tabs, self.aktiv_unter = {}, {}, None
        alt = dict(zip(("durchlauf", "ki", "tags", "meta"),
                       ("Fotos taggen", "KI-Einstellungen", "Schlagwörter", "Metadaten schreiben")))
        for schl, text in S.UNTERREITER:
            t = tk.Label(leiste, text=text, font=(S.SCHRIFT, 10), fg=S.REITER_TEXT, bg=S.BG, padx=S.px(16),
                         pady=S.px(8), cursor="hand2", takefocus=1)
            t.pack(side="left")
            for ereignis in ("<Button-1>", "<Return>", "<space>"):
                t.bind(ereignis, lambda e, k=schl: self.zeige_unter(k))
            t.bind("<Enter>", lambda e, k=schl: self._unter_hover(k, True))
            t.bind("<Leave>", lambda e, k=schl: self._unter_hover(k, False))
            self.unter_tabs[schl] = t
            self.unter[schl] = self.inhalt_seite(rahmen, alt[schl])[0]
        # Schritt 250 (Nutzer 01.12.2026: „zu versteckt“): Sprache der Tags rechts in der Reiterzeile - immer sichtbar
        self.tag_sprache_leiste = self._tag_sprache_auswahl(leiste, werte)
        self.tag_sprache_leiste.pack(side="right", pady=(0, S.px(4)))
        self._strich = tk.Frame(leiste, bg=S.AKZENT, height=3)
        # Inhalte der Unterreiter (Reihenfolge wie bisher: Felder hängen teils voneinander ab); _baut_unter merkt,
        # in welchem Unterreiter ein Feld steht (Ausgrauen je Modus, Schritt 152)
        for unter, name, baue in (("durchlauf", "Fotos taggen", self.baue_reiter_fotos_taggen),
                                  ("meta", "Metadaten schreiben", self.baue_reiter_metadaten),
                                  ("tags", "Schlagwörter", self.baue_reiter_schlagwoerter),
                                  ("ki", "KI-Einstellungen", self.baue_reiter_ki)):
            self._baut_unter = unter
            baue(self.seiten[name], werte)
        self._baut_unter = None
        self.modus.trace_add("write", lambda *_: self._modus_zeigen())

        # Untere Karte: Aktionen, Statuswerte, Fortschritt, Ausgabe - vor den Optionen gepackt: bekommt immer Platz
        unten = tk.Frame(a, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND)
        unten.pack(fill="both", expand=True, side="bottom", before=self.optionen, pady=(S.px(10), 0))
        self.taggen_unten = unten
        akt = tk.Frame(unten, bg=S.KARTE)
        akt.pack(fill="x", padx=S.px(20), pady=(S.px(12), S.px(6)))
        self.aktionsleiste = akt
        self.start_stopp = StartStopp(self, akt)
        self.start_stopp.knopf.pack(side="left")
        self.start_knopf, self.stopp_knopf = self.start_stopp.start, self.start_stopp.stopp
        # Nutzer 27.11.2026: „geht unter“ - ausgeklappt normaler Knopf, eingeklappt hervorgehoben „Ausklappen“
        self.einklapp_knopf = gui_stil.Knopf(akt, gui_stil.EINKLAPPEN_TEXT_NEU[True], self.einstellungen_umschalten,
                                             hinweis=_hp_text("einklappen_hinweis"))
        self.einklapp_knopf.pack(side="left", padx=S.px(8))
        # rechts (von außen nach innen): Gesichter zuordnen | Tag-Editor | Problemfotos | Vergleich | Bericht | Ordner
        self.gesichter_knopf = gui_stil.Knopf(akt, _hp_text("knoepfe", "gesichter", "text"), self.gesichter_oeffnen,
                                              hinweis=_hp_text("knoepfe", "gesichter", "hinweis"))
        self.tageditor_knopf = gui_stil.Knopf(akt, _hp_text("knoepfe", "tageditor", "text"), self.tageditor_oeffnen,
                                              hinweis=_hp_text("knoepfe", "tageditor", "hinweis"))
        self.problem_knopf = gui_stil.Knopf(akt, _hp_text("knoepfe", "problemfotos", "text"), self.problemfotos_oeffnen,
                                            hinweis=_hp_text("knoepfe", "problemfotos", "hinweis"))
        for knopf in (self.gesichter_knopf, self.tageditor_knopf, self.problem_knopf,
                      gui_stil.Knopf(akt, _hp_text("knoepfe", "vergleich"), self.vergleich_oeffnen),
                      gui_stil.Knopf(akt, _hp_text("knoepfe", "bericht"), self.bericht_oeffnen),
                      gui_stil.Knopf(akt, _hp_text("knoepfe", "ordner"), self.ordner_oeffnen)):
            knopf.pack(side="right", padx=(S.px(6), 0))
        kpi = tk.Frame(unten, bg=S.KARTE)
        kpi.pack(fill="x", padx=S.px(20), pady=(S.px(4), S.px(4)))
        self.status_werte = {}
        for i, (schl, titel, farbe) in enumerate(S.KPI):
            # kompakt (Nutzer 27.11.2026): Wert und Bezeichnung in EINER Zeile; das letzte Kästchen ohne Abstand rechts,
            # damit die Reihe bündig mit Knöpfen und Balken abschließt (Nutzer: „nicht bündig“)
            f = tk.Frame(kpi, bg=S.KPI_GRUND, highlightthickness=1, highlightbackground=S.RAND)
            f.pack(side="left", fill="x", expand=True, padx=(0, 0 if i == len(S.KPI) - 1 else S.px(8)))
            l = tk.Label(f, text="–", font=(S.SCHRIFT, 12, "bold"), fg=farbe, bg=S.KPI_GRUND)
            l.pack(side="left", padx=(S.px(10), S.px(6)), pady=S.px(3))
            tk.Label(f, text=titel, font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KPI_GRUND).pack(side="left", pady=S.px(3))
            self.status_werte[schl] = l
        self.ablagen["taggen"] = tk.Frame(unten, bg=S.KARTE)
        self.ablagen["taggen"].pack(fill="both", expand=True)
        self.zeige_unter("durchlauf", melden=False)
        self._modus_zeigen()

    def _optionen_hoehe_anpassen(self):
        """Höhe der Unterreiter-Fläche = höchster Unterreiter (Inhalte brechen je nach Breite um, darum bei jeder
        Größenänderung neu). Reicht das Fenster nicht, nimmt sich das Protokoll seine 5 Zeilen zuerst (gepackt vor den
        Optionen), die Optionen rollen dann."""
        try:
            bedarf = max(self.seiten[n].winfo_reqheight() for n in ("Fotos taggen", "KI-Einstellungen",
                                                                    "Schlagwörter", "Metadaten schreiben"))
            bedarf += 2 * gui_stil.px(10)                     # Rand oben/unten des Unterreiters (zeige_unter)
            if bedarf > 1 and abs(int(self.unter_rahmen.cget("height")) - bedarf) > 1:
                self.unter_rahmen.configure(height=bedarf)
        except (tk.TclError, KeyError, AttributeError):
            pass

    def _seg_hover(self, wert, an):
        if wert != self.modus.get():
            self.seg_knoepfe[wert].configure(bg=gui_stil.SEG_HOVER if an else gui_stil.SEG_GRUND)

    def _unter_hover(self, schl, an):
        S = gui_stil
        if schl != self.aktiv_unter:
            self.unter_tabs[schl].configure(bg=S.SEG_GRUND if an else S.BG, fg=S.TEXT if an else S.REITER_TEXT)

    # ---------- Schritt 176: KI-Server (LM Studio / Ollama / ohne KI) ----------
    KI_FELDER = ("LM_STUDIO_URL", "MAX_BILDSEITE", "KI_TEMPERATUR", "MAX_ANTWORT_TOKENS", "KI_TIMEOUT",
                 "KI_MAX_FEHLER_FOLGE")

    def ki_server(self):
        v = self.vars.get("KI_SERVER") if hasattr(self, "vars") else None
        wert = v.get() if v is not None else ft.KI_SERVER
        return wert if wert in ft.KI_SERVER_ARTEN else "lmstudio"

    def ki_aus(self):
        return self.ki_server() == "aus"

    def ki_server_gewaehlt(self, wert=None):
        """Anderer KI-Server gewählt: passende Standard-Adresse vorschlagen (nur, wenn noch die des anderen Servers
        bzw. nichts eingetragen ist), Oberfläche anpassen, neu prüfen."""
        wert = wert or self.ki_server()
        url = self.vars["LM_STUDIO_URL"].get().strip() if "LM_STUDIO_URL" in self.vars else ""
        if wert in ft.KI_SERVER_ADRESSEN and (not url or url in ft.KI_SERVER_ADRESSEN.values()):
            self.vars["LM_STUDIO_URL"].set(ft.KI_SERVER_ADRESSEN[wert])
        self._ki_server_zeigen()
        self.pruefe_programme()

    def _ki_server_zeigen(self):
        """Ohne KI: Modellauswahl und KI-Parameter ausgegraut, Kopf zeigt grau „KI aus“, „Fotos taggen“ nur mit „Nur
        analysieren“ (Normaler Durchlauf / Vergleichsmodus ausgegraut) - keine Fehlermeldungen, wenn kein Modell da ist."""
        aus = self.ki_aus()
        box = getattr(self, "modell_box", None)
        if box is not None:
            box.configure(state="disabled" if aus else "normal")
        for k in self.KI_FELDER:
            for w in self.feld_widgets.get(k, (None, []))[1]:
                try:
                    w.configure(state="disabled" if aus else "normal")
                except tk.TclError:
                    pass
        if aus:
            if hasattr(self, "lm_status"):
                self._schild(self.lm_status, _hp_text("schild", "ki_aus"), "grau")
            if getattr(self, "modus", None) is not None and self.modus.get() != "analyse":
                self.setze_modus("analyse")
        if getattr(self, "seg_knoepfe", None):
            self._modus_zeigen()

    def setze_modus(self, wert):
        """Modus-Umschalter: setzt die beiden gespeicherten Schalter NUR_ANALYSIEREN / NUR_VERGLEICHEN."""
        if wert != "analyse" and self.ki_aus():               # Schritt 176: ohne KI nur „Nur analysieren“
            wert = "analyse"
        self.vars["NUR_ANALYSIEREN"].set(wert == "analyse")
        self.vars["NUR_VERGLEICHEN"].set(wert == "vergleich")
        self.modus.set(wert)

    def _modus_zeigen(self):
        S = gui_stil
        wert = self.modus.get() or "normal"
        ki_aus = self.ki_aus()
        for w, l in self.seg_knoepfe.items():
            an = w == wert
            gesperrt = ki_aus and w != "analyse"                # Schritt 176: ohne KI ausgegraut
            l.configure(bg=S.AKZENT if an else S.SEG_GRUND,
                        fg="white" if an else (S.HELLGRAU if gesperrt else S.REITER_TEXT),
                        font=(S.SCHRIFT, 10, "bold" if an else "normal"),
                        cursor="arrow" if gesperrt else "hand2")
        aus = self._ausgrauen(wert)
        self.modus_info.configure(text=(_hp_text("modus", "ki_aus") if ki_aus else
                                        next(t for w, _, t in S.MODI if w == wert)
                                        + (_hp_text("modus", "ausgegraut")
                                           if aus - {"VERGLEICH_NAME", "ALLE_TAGS_ERSETZEN"} else "")))
        self._alle_tags_hinweis_zeigen()
        self._sicherung_schild_zeigen()
        self.gesichter_zeile_zeigen()

    def gesichter_zeile_zeigen(self):
        """Schritt 155: sagt unter „Durchlauf“ je Modus, ob beim Lauf Gesichter gesucht werden (Prototyp)."""
        zeile = getattr(self, "gesichter_zeile", None)
        if zeile is None or "GESICHTER_IM_LAUF" not in self.vars:
            return
        wert = self.modus.get() or "normal"
        an, vergleich = self.vars["GESICHTER_IM_LAUF"].get(), self.vars["GESICHTER_IM_VERGLEICH"].get()
        if wert == "analyse":
            text, farbe = _hp_text("gesichter_zeile", "analyse"), gui_stil.GRAU
        elif an and (wert == "normal" or vergleich):
            text = _hp_text("gesichter_zeile", "mit") + (_hp_text("gesichter_zeile", "schreibt_nichts")
                                                         if wert == "vergleich" else "")
            farbe = gui_stil.TEXT
        else:
            text, farbe = _hp_text("gesichter_zeile", "nicht"), gui_stil.GRAU
        zeile.configure(text=text, fg=farbe)

    def gesperrte_felder(self, wert):
        """Grundsatz (Nutzer 27.11.2026): was im gewählten Modus nicht wirken kann, wird ausgegraut (Wert bleibt).
        Vorsichtig: nur, was sicher nicht wirkt (Schritt 152)."""
        aus = set(gui_stil.MODUS_AUS.get(wert, ()))
        if wert != "vergleich":
            aus.add("VERGLEICH_NAME")
        if wert == "analyse":                  # ohne KI, schreibt nichts außer der CSV
            aus |= {k for k, (unter, _) in self.feld_widgets.items() if unter in ("ki", "tags", "meta")}
            aus.discard("CSV_EXPORTIEREN")
        if not self._sicherungsordner_gesetzt():
            aus.add("ALLE_TAGS_ERSETZEN")      # Umbau-Schritt 4: nur mit Sicherungsordner (Nutzer 27.11.2026)
        if self.ki_aus():                      # Schritt 176: ohne KI - Adresse und KI-Parameter wirken nicht
            aus |= set(self.KI_FELDER)
        return aus

    def _sicherungsordner_gesetzt(self):
        v = self.vars.get("SICHERUNG_ORDNER")
        return bool(v is not None and v.get().strip())

    def _alle_tags_hinweis_zeigen(self):
        """Umbau-Schritt 4: Hinweis unter „ALLE vorhandenen Tags ersetzen“ - rot, solange kein Sicherungsordner da ist."""
        l = getattr(self, "alle_tags_hinweis", None)
        if l is None:
            return
        if self._sicherungsordner_gesetzt():
            l.configure(text=_hp_text("alle_tags", "tipp"),
                        foreground=gui_stil.GRAU, cursor="")
        else:
            l.configure(text=_hp_text("alle_tags", "warnung"), foreground=gui_stil.ROT,
                        cursor="hand2")

    def _ausgrauen(self, wert):
        aus = self.gesperrte_felder(wert)
        for k, (_, widgets) in self.feld_widgets.items():
            gesperrt = k in aus
            for w in widgets:
                try:
                    if isinstance(w, tk.Text):           # Textfelder nur grau (bleiben beschreibbar: Laden/Zurücksetzen)
                        w.configure(fg=gui_stil.HELLGRAU if gesperrt else gui_stil.TEXT)
                    else:
                        w.state(["disabled"] if gesperrt else ["!disabled"])
                except (AttributeError, tk.TclError):
                    pass
        return aus

    def _sicherung_schild_verbinden(self):
        self._sicherung_schild_zeigen()

    def _sicherung_schild_zeigen(self):
        """Sicherungs-Schild folgt dem Modus: normal = grün (Sicherung ist immer an), Vergleich/Analyse = blau „Fotos
        bleiben unverändert“."""
        S = gui_stil
        if not hasattr(self, "sicherung_schild"):
            return
        wert = self.modus.get() or "normal"
        # Nutzer 27.11.2026: „Nie ohne Sicherung“ - der rote Zustand „Sicherung AUS“ entfällt
        if wert == "normal":
            self.sicherung_schild.configure(text=_hp_text("sicherung_schild", "aktiv"), bg=S.GRUEN_HELL,
                                            fg=S.GRUEN)
        else:
            self.sicherung_schild.configure(text=_hp_text("sicherung_schild", "unveraendert"), bg=S.AKZENT_HELL, fg=S.AKZENT)

    def zeige_unter(self, schl, melden=True):
        """Unterreiter von „Fotos taggen“ zeigen."""
        S = gui_stil
        if self.aktiv_unter and self.aktiv_unter != schl:
            self.unter[self.aktiv_unter].pack_forget()
        self.aktiv_unter = schl
        self.unter[schl].pack(fill="both", expand=True, padx=(S.px(24), S.px(16)), pady=(S.px(10), S.px(10)))
        for k, t in self.unter_tabs.items():
            an = k == schl
            t.configure(fg=S.AKZENT if an else S.REITER_TEXT, font=(S.SCHRIFT, 10, "bold" if an else "normal"),
                        bg=S.KARTE if an else S.BG)
        self._strich.place(in_=self.unter_tabs[schl], relx=0, rely=1.0, relwidth=1.0, y=-3)
        self._strich.lift()
        if melden:
            self._reiter_gewechselt()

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
        self._reiter_gewechselt()
        if schl in self.werkzeug_teile:                        # Schritt 159: freien Platz dem Protokoll geben
            self.root.after_idle(lambda: self._werkzeug_platz(schl))

    def zeige_reiter(self, name):
        """Mit den bisherigen Reiternamen navigieren („Schlagwörter“ -> Fotos taggen › Schlagwörter)."""
        seite, unter = gui_stil.REITER_ORT.get(name, (name, None))
        self.zeige_seite(seite, unter)

    def baue_seite_tageditor(self):
        """Seite „Tag-Editor“ (Schritt 3a: Einstieg; der Ablauf in Schritten folgt in 3c)."""
        S = gui_stil
        a = self.ansicht("tageditor")
        rb = gui_stil.Rollbereich(a)
        rb.pack(fill="both", expand=True, padx=(S.px(24), S.px(16)), pady=(0, S.px(10)))
        # Schritt 151, Nachtrag 2 (Nutzer 27.11.2026: „Hier wäre genug Platz, um das deutlicher zu formulieren“)
        k = gui_stil.karte(rb.inhalt, _hp_text("tageditor_seite", "titel"),
                           untertitel=_hp_text("tageditor_seite", "untertitel"))
        k.pack(fill="x", pady=(0, S.px(12)))
        for nr, text in ((n, _hp_text("tageditor_seite", f"schritt{n}")) for n in (1, 2, 3)):
            z = tk.Frame(k.innen, bg=S.KARTE)
            z.pack(fill="x", pady=(0, S.px(6)))
            tk.Label(z, text=str(nr), font=(S.SCHRIFT, 9, "bold"), fg="white", bg=S.AKZENT, width=2).pack(
                side="left", anchor="n", padx=(0, S.px(10)))
            tk.Label(z, text=text, font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, justify="left", anchor="w",
                     wraplength=S.px(720)).pack(side="left", fill="x")
        gui_stil.Knopf(k.innen, _hp_text("tageditor_seite", "oeffnen"), self.tageditor_oeffnen, art="primaer").pack(
            anchor="w", pady=(S.px(6), 0))
        tk.Label(k.innen, text=_hp_text("tageditor_seite", "personen"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE,
                 justify="left", wraplength=S.px(760)).pack(anchor="w", pady=(S.px(10), 0))
        k = gui_stil.karte(rb.inhalt, _hp_text("tageditor_seite", "feste_titel"), hilfe=gui_texte.FESTE_TAGS_HINWEIS,
                           untertitel=_hp_text("tageditor_seite", "feste_untertitel"))
        k.pack(fill="x", pady=(0, S.px(12)))
        self.feste_tags_knopf = gui_stil.Knopf(k.innen, _hp_text("tageditor_seite", "feste_knopf"), self.ordner_angaben_oeffnen,
                                               hinweis=gui_texte.FESTE_TAGS_HINWEIS)
        self.feste_tags_knopf.pack(anchor="w")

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
        g = self.gruppe(seite, _hp_text("programm", "titel"), 2, "voll")
        gui_dialoge.Hinweis(g, _hp_text("programm", "hinweis"))
        k = tk.Frame(g, bg=S.KARTE)
        k.grid(row=0, column=0, columnspan=3, sticky="w")
        k.innen = k
        self._sprache_zeile(k.innen, werte)                    # Schritt 229 (Phase 3): Programmsprache
        self.programm_knoepfe = {}
        # zwei Zeilen: in einer Zeile wurde „Alle Einstellungen zurücksetzen …“ bei 150 % abgeschnitten
        # Schritt 220: programm_knoepfe hat Schlüssel (vorher die Beschriftung)
        for reihe in ((("export", self.alles_exportieren, "sekundaer"),   # Schritt 173
                       ("import", self.alles_importieren, "sekundaer")),
                      (("sichern", self.einstellungen_sichern, "sekundaer"),
                       ("laden", self.einstellungen_laden, "sekundaer"),
                       ("auto", self.auto_sicherungen_oeffnen, "sekundaer")),
                      (("bibliotheken", self.bibliotheken_oeffnen, "sekundaer"),
                       ("verknuepfung", self.verknuepfung_anlegen, "sekundaer"),
                       ("zuruecksetzen", self.standardwerte, "gefahr"))):
            z = tk.Frame(k.innen, bg=S.KARTE)
            z.pack(anchor="w", pady=(0, S.px(6)))
            for schl, befehl, art in reihe:
                knopf = gui_stil.Knopf(z, _hp_text("programm", schl), befehl, art=art)
                knopf.pack(side="left", padx=(0, S.px(8)), pady=2)
                self.programm_knoepfe[schl] = knopf
        tk.Label(k.innen, text=_hp_text("programm", "ein_fenster"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(anchor="w",
                                                                                               pady=(S.px(10), 0))

    def _sprache_zeile(self, eltern, werte):
        """Schritt 229 (Phase 3): Auswahl der Programmsprache. Gespeichert wird das Kürzel (SPRACHE); die Oberfläche
        liest ihre Texte beim Start, deshalb gilt eine andere Sprache nach einem Neustart (Hinweis in der neuen
        Sprache)."""
        S = gui_stil
        namen = ft_sprache.namen()
        z = tk.Frame(eltern, bg=S.KARTE)
        z.pack(anchor="w", pady=(0, S.px(10)))
        l = ttk.Label(z, text=_hp_text("sprache", "text"))
        l.pack(side="left", padx=(0, S.px(8)))
        self.vars["SPRACHE"] = tk.StringVar(value=werte.get("SPRACHE") or ft_sprache.SPRACHE)
        anzeige = tk.StringVar()
        box = ttk.Combobox(z, textvariable=anzeige, values=[n for _, n in namen], state="readonly", width=14)
        box.pack(side="left")
        tk.Label(z, text=_hp_text("sprache", "zusatz"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(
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
                    vorlage if isinstance(vorlage, str) else _hp_text("sprache", schl, sprache=anzeige.get()),
                    sprache=anzeige.get()))
        self.vars["SPRACHE"].trace_add("write", zeigen)
        box.bind("<<ComboboxSelected>>", gewaehlt)
        self.sprache_gewaehlt = gewaehlt                       # für Tests
        zeigen()

        # Schritt 250 (Nutzer 01.12.2026): Häkchen „Sprache der Tags folgt der Programmsprache“
        self.vars["TAG_SPRACHE_FOLGT"] = tk.BooleanVar(value=werte.get("TAG_SPRACHE_FOLGT") is True)
        h = ttk.Checkbutton(eltern, text=gui_einstellungen.BESCHRIFTUNG["TAG_SPRACHE_FOLGT"],
                            variable=self.vars["TAG_SPRACHE_FOLGT"], command=self.tag_sprache_folgt_geaendert)
        h.pack(anchor="w", pady=(0, S.px(10)))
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
        """Nur in der EXE: einmal fragen, ob eine Desktop-Verknüpfung angelegt werden soll; zeigt eine vorhandene auf
        einen anderen Ort (neue Version in neuem Ordner, Ordner verschoben), Umstellen anbieten - je EXE nur einmal."""
        self.bereinigen_hinweis()                    # Schritt 94: der Tipp „Dateinamen bereinigen“ kommt als ERSTES
        exe = gui_system.programm_exe()
        lnk = ft_verknuepfung.verknuepfung_pfad()
        if not exe or not lnk:
            return
        merker = ft_verknuepfung.lies_merker(self.verknuepfung_merker())
        stand = ft_verknuepfung.zustand(exe, lnk)
        if stand == "fehlt" and not merker.get("gefragt"):
            ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), gefragt=True)
            if messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("verknuepfung", "frage")):
                self.verknuepfung_anlegen(still=True)
        elif stand == "veraltet" and not ft_verknuepfung.gleicher_pfad(merker.get("nicht_umstellen", ""), exe):
            ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), nicht_umstellen=exe)
            alt = ft_verknuepfung.ziel_von(lnk)
            if messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("verknuepfung", "umstellen", alt=alt, exe=exe)):
                self.verknuepfung_anlegen(still=True)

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

    def verknuepfung_anlegen(self, still=False):
        exe = gui_system.programm_exe()
        lnk = ft_verknuepfung.verknuepfung_pfad()
        if not exe:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("verknuepfung", "nur_exe"))
            return None
        if not lnk:
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("verknuepfung", "kein_desktop"))
            return None
        try:
            ft_verknuepfung.lege_an(exe, lnk)
        except OSError as e:
            messagebox.showwarning(gui_einstellungen.TITEL, _hp_text("verknuepfung", "fehler", fehler=e))
            return None
        ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), gefragt=True)
        if not still:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("verknuepfung", "angelegt", pfad=lnk))
        self.schreibe(_hp_text("verknuepfung", "angelegt_zeile", pfad=lnk))
        return lnk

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
        w = tk.Text(eltern, height=hoehe, wrap="word", font=("Segoe UI", 9), relief="flat", highlightthickness=1,
                    highlightbackground=gui_stil.RAND, highlightcolor=gui_stil.AKZENT, padx=6, pady=4)
        w.insert("1.0", wert)
        return w

    def feld_oben(self, eltern, k, zeile, werte, spalte=0, beschriftung=None, hoehe=None, kopf=None):
        """Mehrzeiliges Feld mit der Beschriftung DARÜBER - für Karten, die nebeneinander stehen (Nutzer 27.11.2026:
        „ohne scrollen“). kopf = eigenes Element statt der Beschriftung (z. B. das Häkchen „Schutzliste aktiv“)."""
        _, typ, text, hilfe, _ = next(f for f in gui_einstellungen.FELDER if f[0] == k)
        teile = []
        if kopf is None:
            kopf = ttk.Label(eltern, text=beschriftung or text)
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
        einzeln, kein Menü) noch ganz sichtbar sind - gemessen in der echten Schrift (stimmt auch bei 125/150 %)."""
        self.root.update_idletasks()
        seitenleiste = gui_stil.px(gui_stil.SEITENLEISTE_BREITE) + 1
        aktionen = self.aktionsleiste.winfo_reqwidth() if getattr(self, "aktionsleiste", None) else 0
        kopf = self.kopf_rahmen.winfo_reqwidth() if getattr(self, "kopf_rahmen", None) else 0
        rand = gui_stil.px(28) + gui_stil.px(20) * 2 + gui_stil.px(16) + 4
        return max(900, seitenleiste + aktionen + rand, kopf + 4)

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
        ttk.Button(eltern, text=ft_sprache.text("allgemein", "durchsuchen"), command=waehlen).grid(row=zeile, column=spalte + 2, sticky="ew")

    def werte(self):
        """Alle Einstellungen in der Form der Datei. Schritt 239: die Felder aus JE_TAG_SPRACHE gehören zur gewählten
        Sprache der Tags, die übrigen Sprachen kommen aus self.sprach_werte."""
        feld = {k: (v.get("1.0", "end").strip() if isinstance(v, tk.Text) else v.get()) for k, v in self.vars.items()}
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

        def arbeit():
            et = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
            if server == "aus":                                # ohne KI: nicht fragen, keine Fehlermeldung
                modelle, fehler = [], None
            else:
                try:
                    modelle, fehler = gui_system.lade_modelle(werte.get("LM_STUDIO_URL") or ft.LM_STUDIO_URL), None
                except Exception as e:
                    modelle, fehler = [], e
            try:
                self.root.after(0, lambda: self.zeige_status(et, modelle, fehler, server))
            except (RuntimeError, tk.TclError):
                pass                      # Fenster inzwischen geschlossen - Ergebnis wird nicht mehr gebraucht
        if server == "aus":
            self._schild(self.lm_status, _hp_text("schild", "ki_aus"), "grau")
        else:
            self._schild(self.lm_status, _hp_text("schild", "server_wird_geprueft", server=ft.ki_server_name(server)), "grau")
        threading.Thread(target=arbeit, daemon=True).start()

    def modelle_auffrischen(self):
        """Schritt 127: beim Aufklappen der Modellauswahl kurz bei LM Studio nachfragen (lokal: Millisekunden). Ist
        LM Studio nicht erreichbar, bleibt die bisherige Liste stehen - kein Fehlerfenster, die Auswahl bleibt."""
        # Schritt 130: NICHT mehr im Klick selbst fragen – „localhost“ kostet unter Windows je Verbindung
        # ca. 2 s (erst IPv6, dann IPv4), zusammen ~4 s; so lange hing das Programm und die Liste klappte nicht auf
        # (Nutzer). Jetzt klappt die bisherige Liste sofort auf, die Antwort kommt im Hintergrund nach.
        if self.lauf.laeuft() or getattr(self, "_modelle_holen", False) or self.ki_aus():
            return
        url = self.vars["LM_STUDIO_URL"].get() if "LM_STUDIO_URL" in self.vars else ft.LM_STUDIO_URL
        server = self.ki_server()
        self._modelle_holen, self._modelle_antwort = True, None

        def arbeit():
            try:
                self._modelle_antwort = ft.modell_liste(timeout=5, versuche=0, url=url, server=server)
            except Exception:
                self._modelle_antwort = []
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
        if not modelle:
            return                                             # LM Studio nicht erreichbar: Liste bleibt, wie sie ist
        try:
            if list(self.modell_box["values"]) != list(modelle):
                self.modell_box["values"] = modelle
                # ist die Liste gerade aufgeklappt, die Einträge darin gleich mit erneuern
                liste = str(self.root.tk.call("ttk::combobox::PopdownWindow", self.modell_box)) + ".f.l"
                if self.root.tk.call("winfo", "ismapped", liste):
                    self.root.tk.call(liste, "delete", 0, "end")
                    self.root.tk.call(liste, "insert", "end", *modelle)
            self._schild(self.lm_status, _hp_text("schild", "modelle", server=ft.ki_server_name(self.ki_server()),
                                                  anzahl=len(modelle)), "ok")
        except tk.TclError:
            pass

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
            self._schild(self.lm_status, _hp_text("schild", "nicht_erreichbar", server=name), "fehler")
            return
        self.modell_box["values"] = modelle
        if modelle and self.vars["MODELL"].get().lower() not in [m.lower() for m in modelle]:
            self.vars["MODELL"].set(modelle[0])
        self._schild(self.lm_status, _hp_text("schild", "modelle", server=name, anzahl=len(modelle)),
                     "ok" if modelle else "warn")

    # ---------- Lauf ----------
    def starten(self, nur_dateien=None):
        """Tagging-Lauf starten. nur_dateien (Schritt 69, „Neu taggen“ im Fenster Problemfotos): nur diese Fotos,
        immer als normaler, schreibender Lauf; Überspringen-Schalter und Probelauf gelten dafür nicht."""
        if self.lauf.laeuft():
            if nur_dateien:
                messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("lauf", "laeuft_schon"))
            return
        if getattr(self, "_ki_pruefung_laeuft", False):     # Schritt 260: Prüfung des KI-Servers läuft noch
            return
        if self.ki_aus() and (nur_dateien or not self.vars["NUR_ANALYSIEREN"].get()):     # Schritt 176
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("lauf", "ki_aus"))
            return
        werte = self.werte()
        fehler = gui_einstellungen.uebernehme_einstellungen(werte)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("lauf", "korrigieren") + "\n\n- " + "\n- ".join(fehler))
            return
        gui_einstellungen.speichere_einstellungen(werte, self.einstellungs_pfad)
        ft.NUR_DATEIEN = list(nur_dateien) if nur_dateien else None
        if nur_dateien:                                    # gilt nur für diesen Lauf, nicht gespeichert
            ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False
        pfad, info = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("lauf", "exiftool", info=info))
            ft.NUR_DATEIEN = None
            return
        # Umbau-Schritt 4 (Nutzer 27.11.2026: „und das machen wir!“): „ALLE vorhandenen Tags ersetzen“ entfernt auch
        # eigene Tags - nur mit Sicherungsordner (ganzer Lauf rückgängig), nicht mit „*_original“ neben dem Foto
        if ft.schreibt_dateien() and ft.ALLE_TAGS_ERSETZEN and not ft.SICHERUNG_ORDNER:
            if messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("lauf", "alle_tags"), icon="warning"):
                self.zeige_seite("sicherungen")
            ft.NUR_DATEIEN = None
            return
        # Schritt 260 (Nutzer 05.12.2026): KI-Server kurz prüfen, BEVOR der Lauf beginnt - sonst kam „nicht erreichbar“
        # erst nach der Bestandsaufnahme (große Ordner: Minuten). Gilt für jeden Lauf mit KI, auch Vergleichsmodus.
        if not ft.NUR_ANALYSIEREN:
            self._ki_pruefung_laeuft = True
            self.lauf.reserviert = True           # Schritt 269: andere Aufgaben sehen „läuft“ und starten nicht
            try:
                bereit = self._ki_bereit_pruefen()
            finally:
                self._ki_pruefung_laeuft = False
                self.lauf.reserviert = False
            if not bereit or self.lauf.laeuft():
                ft.NUR_DATEIEN = None
                return
        if ft.schreibt_dateien():
            umfang =(_hp_text("lauf", "neu_taggen", anzahl=len(nur_dateien)) if nur_dateien else
                      _hp_text("lauf", "probelauf", anzahl=ft.PROBELAUF_ANZAHL) if ft.PROBELAUF_ANZAHL else
                      _hp_text("lauf", "alle"))
            ort = _hp_text("lauf", "ort_an" if ft.GPS_ZU_ORT_AUFLOESEN else "ort_aus")
            sicherung, ohne = gui_texte.sicherungs_hinweis_start(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
            kopf, rest = sicherung.split("\n", 1)        # erste Zeile = farbige Überschrift (rot AUS / grün AN)
            text = (f"{rest}\n\n{_hp_text('lauf', 'ordner', ordner=ft.BILD_ORDNER)}\n"
                    f"{_hp_text('lauf', 'modell', modell=ft.MODELL or _hp_text('lauf', 'erstes_modell'))}\n"
                    f"{_hp_text('lauf', 'tag_sprache', sprache=dict(ft_inhalt.namen()).get(ft_inhalt.sprache(), ft_inhalt.sprache()))}\n"
                    f"{umfang}\n{ort}\n{gui_texte.gesichter_hinweis_start()}\n{gui_texte.tiere_hinweis_start()}"
                    f"{gui_texte.ordner_angaben_hinweis_start(ft.BILD_ORDNER)}"
                    f"{gui_texte.alle_tags_hinweis_start()}")
            if self.herunterfahren.get():
                text += "\n\n" + _hp_text("lauf", "herunterfahren", minuten=gui_system.HERUNTERFAHREN_SEKUNDEN // 60)
            # Schritt 99: neuer Ordner mit unsauberen Dateinamen -> Tipp „Ordner bereinigen“ + eigener Knopf
            unsauber = 0 if nur_dateien else gui_texte.bereinigen_vorschlag(ft.BILD_ORDNER)
            if unsauber:
                text += "\n\n" + _hp_text("lauf", "tipp", anzahl=unsauber)
            # Nutzer 27.11.2026: „Nie ohne Sicherung“ - kein Knopf „Auf eigene Gefahr ohne Sicherung starten“ mehr
            knoepfe = [(_hp_text("lauf", "starten"), True)]
            if unsauber:
                knoepfe.append((_hp_text("lauf", "zuerst_bereinigen"), "bereinigen"))
            knoepfe.append((ft_sprache.text("allgemein", "abbrechen"), False))
            antwort = gui_dialoge.waehle_knopf(self.root, text, knoepfe, kopf=kopf, kopf_farbe=gui_system.OK_GRUEN,
                                               symbol="question", fokus=0)
            if antwort == "bereinigen":
                self.zeige_reiter("Ordner bereinigen")
            if antwort is not True:
                ft.NUR_DATEIEN = None
                return
        self.lauf_info, self.lauf_modus = {}, ("analyse" if ft.NUR_ANALYSIEREN else
                                               "vergleich" if ft.NUR_VERGLEICHEN else "normal")
        self.lauf_sicherung_an = bool(ft.SICHERUNG_ERSTELLEN)
        self.lauf_herunterfahren = bool(self.herunterfahren.get())
        self.aufgabe_art = "lauf"
        self._ausgabe_fuer("lauf")                                 # Schritt 86
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.balken.stop()
        self.balken.configure(mode="determinate", value=0, maximum=1)
        self.balken.grid()                                     # Schritt 159: erst ab dem ersten Lauf sichtbar
        self.start_zeit, self.erstes_bild_zeit = time.time(), None
        self.bearbeitet, self.erster_treffer_zeit = 0, None
        self.fortschritt_text.configure(text=_hp_text("lauf", "laeuft"))
        for schl in ("rest", "je"):
            if schl in self.status_werte:
                self.status_werte[schl].configure(text="–")
        self.start_knopf.configure(state="disabled")
        self.stopp_knopf.configure(state="normal")
        self.setze_dateinamen_knoepfe("disabled")
        self.nach_ende = None
        if self.einstellungen_sichtbar():                 # Schritt 58: Ausgabe bekommt die ganze Höhe
            self.automatisch_eingeklappt = True
            self.einstellungen_umschalten(False)
        self.lauf.starte()

    KI_PRUEFUNG_HOECHSTENS = 12     # Schritt 269: Sekunden - danach gilt der Server als „nicht erreichbar“

    def _ki_bereit_pruefen(self):
        """Schritt 260: True = KI-Server antwortet und das Modell ist da. Sonst Hinweis „KI-Modell nicht erreichbar“
        mit „Erneut prüfen“ / „Lauf abbrechen“ (Abbrechen ist vorgewählt, Esc/Kreuz = abbrechen). Die Prüfung läuft im
        Hintergrund (Server hängt: höchstens KI_PRUEFUNG_HOECHSTENS Sekunden), das Fenster bleibt bedienbar; Start und
        alle anderen Aufgaben sind so lange gesperrt (Lauf.reserviert, Schritt 269)."""
        while True:
            ergebnis = {}
            server = ft.ki_server_name()

            def arbeit():
                try:
                    ergebnis["r"] = ft.ki_bereit()
                except Exception as e:                       # nie hängen bleiben - als „nicht erreichbar“ werten
                    ergebnis["r"] = ("nicht_erreichbar", str(e))
            alter_text = self.fortschritt_text.cget("text")
            self.fortschritt_text.configure(text=_hp_text("lauf", "ki_pruefen", server=server))
            self.start_knopf.configure(state="disabled")
            self.root.configure(cursor="watch")
            t = threading.Thread(target=arbeit, daemon=True)
            t.start()
            ende = time.time() + getattr(self, "KI_PRUEFUNG_HOECHSTENS", App.KI_PRUEFUNG_HOECHSTENS)
            try:
                while t.is_alive():
                    if time.time() > ende:                   # Schritt 269: Ollama mit vielen Modellen o. Ä.
                        ergebnis["r"] = ("nicht_erreichbar", ft.verbindungsfehler_text(TimeoutError()))
                        break
                    self.root.update()
                    t.join(0.03)
            except tk.TclError:                              # Fenster während der Prüfung geschlossen
                return False
            finally:
                try:
                    self.root.configure(cursor="")
                    self.start_knopf.configure(state="normal")
                    self.fortschritt_text.configure(text=alter_text)
                except tk.TclError:
                    pass
            r = ergebnis.get("r")
            if r is None:
                return True
            art, fehler = r
            fehler = str(fehler).strip()
            if len(fehler) > 300:
                fehler = fehler[:300] + " …"
            if art == "modell":
                kopf, text = _hp_text("lauf", "ki_modell_kopf"), _hp_text("lauf", "ki_modell", fehler=fehler)
            else:
                kopf = _hp_text("lauf", "ki_nicht_erreichbar_kopf")
                text = _hp_text("lauf", "ki_nicht_erreichbar", server=server, adresse=ft.LM_STUDIO_URL,
                                hilfe=ft.ki_server_hilfe(), fehler=fehler)
            antwort = gui_dialoge.waehle_knopf(
                self.root, text, [(_hp_text("lauf", "erneut_pruefen"), "nochmal"), (_hp_text("lauf", "abbrechen"), False)],
                kopf=kopf, kopf_farbe=gui_system.WARN_ROT, symbol="warning", fokus=1)
            if antwort != "nochmal":
                return False

    def stoppen(self):
        self.lauf.stoppe()
        self.stopp_knopf.configure(state="disabled")
        self._gesichter_stopp("disabled")
        self._tiere_stopp("disabled")
        self.fortschritt_text.configure(text=_hp_text("lauf", "stoppt"))

    def lese_queue(self):
        self.lauf.halte_stopp_aufrecht()
        # Schritt 254 (Code-Prüfung): Meldung zum Umzug der Bibliotheken, die beim Aufbau des Fensters ohne Hörer kam
        offen = getattr(ft, "UMZUG_MELDUNGEN", None)
        while isinstance(offen, list) and offen:
            self.lauf.q.put(("zeile", offen.pop(0), {"stufe": "info"}))
        try:
            for _ in range(500):
                eintrag = self.lauf.q.get_nowait()
                art, inhalt = eintrag[0], eintrag[1]
                kennung = eintrag[2] if len(eintrag) > 2 else None      # Schritt 211 (ft_ausgabe)
                if art == "zeile":
                    self.schreibe(inhalt, kennung)
                    self.aktualisiere_fortschritt(inhalt, kennung)
                    self.aktualisiere_statuszeile(inhalt, kennung)
                    self.merke_laufzeile(inhalt, kennung)
                else:
                    # Schritt 163: „ende“ kommt kurz VOR dem Ende des Threads - erst abwarten, sonst gilt der Lauf in
                    # lauf_beendet noch als laufend (Zahl-Schild „Gesichter“ würde nicht aufgefrischt)
                    t = getattr(self.lauf, "thread", None)
                    if isinstance(t, threading.Thread) and t is not threading.current_thread():
                        t.join(timeout=2)
                    self.lauf_beendet()
        except queue.Empty:
            pass
        self.root.after(100, self.lese_queue)

    def aktualisiere_fortschritt(self, zeile, kennung=None):
        """Fortschrittszeile und Balken. Seit Schritt 211 aus der Kennung der Zeile (ft_ausgabe), nicht aus dem Text."""
        kennung = kennung if isinstance(kennung, dict) else {}
        art = kennung.get("art")
        if art in ("ergebnis", "vorgang_ergebnis", "plan"):
            self.ergebnis_text = zeile.strip()          # Tagging-Lauf und „Ordner bereinigen“ / „Sicherungen“
        # Schritt 115: Gesichter lernen/suchen (auch nach dem Taggen) in die Fortschrittszeile - sie zeigt immer,
        # was das Programm JETZT macht (vorher blieb „Bild 234 von 234“ stehen)
        # Schritt 193 (Code-Prüfung): ebenso „Tiere suchen/lernen“ (auch die Tiersuche nach dem Taggen)
        if art == "aufgabe" and not self.lauf.stopp_gewuenscht:
            self.fortschritt_text.configure(text=zeile.strip())
            # Schritt 181: „… 2.400/17.788 Fotos“ - der Balken zeigt den echten Stand statt nur Bewegung
            nr, gesamt = kennung.get("nr"), kennung.get("gesamt")
            if isinstance(nr, int) and isinstance(gesamt, int):
                if str(self.balken.cget("mode")) == "indeterminate":
                    self.balken.stop()
                self.balken.configure(mode="determinate", maximum=max(gesamt, 1), value=min(nr, gesamt))
                if not self.balken.winfo_manager():
                    self.balken.grid()
        f = gui_texte.lese_fortschritt(kennung)
        if not f:
            return
        nr, gesamt = f
        # Schritt 195 (Nutzer 28.11.2026: Balken beim „In Fotos schreiben“ „läuft nur hin und her“): Aufgaben
        # (Namen schreiben …) starten den Balken unbestimmt - kommt eine Zeile „[3/64] …“, zeigt er ab dann den
        # echten Stand. Der Probelauf gilt nur für Tagging-Läufe, nicht für Aufgaben.
        aufgabe = getattr(self, "aufgabe_art", "") == "aufgabe"
        if aufgabe and nr is not None and str(self.balken.cget("mode")) == "indeterminate":
            self.balken.stop()
            self.balken.configure(mode="determinate")
        ziel = min(ft.PROBELAUF_ANZAHL, gesamt) if ft.PROBELAUF_ANZAHL and not aufgabe else 0
        self.balken.configure(maximum=max(ziel or gesamt, 1))
        if nr is None:
            return
        jetzt = time.time()
        if ziel:
            # Probelauf: Es zählen nur geänderte bzw. im Vergleichsmodus analysierte Bilder - genau wie beim Stopp
            # im Skript. Übersprungene Bilder gehen schnell und verfälschen sonst die Restzeit.
            if kennung.get("bearbeitet"):
                self.bearbeitet = getattr(self, "bearbeitet", 0) + 1
                if getattr(self, "erster_treffer_zeit", None) is None:
                    self.erster_treffer_zeit = jetzt
            fertig = min(getattr(self, "bearbeitet", 0), ziel)
            self.balken.configure(value=fertig)
            z = ft_zahlen.zahl
            text = _hp_text("fortschritt", "probelauf", fertig=z(fertig), ziel=z(ziel), nr=z(nr), gesamt=z(gesamt))
            if fertig > 1:
                pro_bild = (jetzt - self.erster_treffer_zeit) / (fertig - 1)
                text += _hp_text("fortschritt", "zeit", je=gui_texte.dauer_je_bild_text(pro_bild),
                                 rest=gui_texte.zeit_text(pro_bild * (ziel - fertig)))
                App._kpi_zeit(self, pro_bild, ziel - fertig)     # über App: Tests rufen mit einer Attrappe auf
        else:
            self.balken.configure(value=nr)
            if self.erstes_bild_zeit is None:
                self.erstes_bild_zeit = jetzt
            text = _hp_text("fortschritt", "foto" if aufgabe else "bild", nr=ft_zahlen.zahl(nr),
                            gesamt=ft_zahlen.zahl(gesamt))
            if nr > 1:
                pro_bild = (jetzt - self.erstes_bild_zeit) / (nr - 1)
                text += _hp_text("fortschritt", "zeit", je=gui_texte.dauer_je_bild_text(pro_bild),
                                 rest=gui_texte.zeit_text(pro_bild * (gesamt - nr)))
                App._kpi_zeit(self, pro_bild, gesamt - nr)
        if not self.lauf.stopp_gewuenscht:
            self.fortschritt_text.configure(text=text)

    def _kpi_zeit(self, pro_bild, rest_bilder):
        """Schritt 151: Statuswerte „Restzeit“ und „je Bild“ (gleiche Rechnung wie die Fortschrittszeile)."""
        werte = getattr(self, "status_werte", {})
        if "je" in werte:
            werte["je"].configure(text=gui_texte.dauer_je_bild_text(pro_bild))
        if "rest" in werte:
            werte["rest"].configure(text="≈ " + gui_texte.zeit_text(pro_bild * max(0, rest_bilder)))

    def merke_laufzeile(self, zeile, kennung=None):
        """Für die Zusammenfassung am Laufende: Ergebnis, „Bitte ansehen“, Sicherung, Abbruch, CSV - seit Schritt 211
        aus der Kennung der Zeile (ft_ausgabe), nicht mehr aus dem Text."""
        info = getattr(self, "lauf_info", None)
        if info is None or not isinstance(kennung, dict):
            return
        art, z = kennung.get("art"), zeile.strip()
        if art == "ergebnis" and "zaehler" in kennung:            # nur das Ergebnis des Tagging-Laufs
            info["ergebnis"] = kennung.get("inhalt", z)
            info["fehler"], info["aktualisiert"] = kennung.get("fehler", 0), kennung.get("aktualisiert", 0)
        elif art == "csv":
            info["csv"] = kennung.get("pfad", "")
        elif art == "rechtschreibung":                             # Schritt 79
            info["rechtschreibung"] = z
        elif art == "ortsdaten":                                   # Schritt 83
            info["ortsdaten"] = z
        elif art == "abbruch":
            info["abbruch"] = z
        elif art in ("ansehen", "gesichert"):
            info[art] = kennung.get("anzahl", 0)

    def zeige_zusammenfassung(self, dauer, gestoppt):
        """Meldung am Ende eines Tagging-Laufs - muss mit OK bestätigt werden (Schritt 52)."""
        info = getattr(self, "lauf_info", {}) or {}
        teile, warnen = gui_texte.zusammenfassung_teile(info, getattr(self, "lauf_modus", "normal"),
                                                        getattr(self, "lauf_sicherung_an", True), dauer, gestoppt)
        kopf, abschnitte = teile[0][1], teile[1:]
        rest = "\n\n".join(t for _, t in abschnitte)
        bericht = info.get("csv")
        problemfotos = info.get("ansehen") and getattr(self, "lauf_modus", "normal") == "normal"
        # Nutzer 27.11.2026: Problemfotos gingen unter - gibt es welche, ist „Problemfotos ansehen (N)“ der blaue,
        # vorausgewählte Hauptknopf, sonst OK
        knoepfe = (([(_hp_text("abschluss", "problemfotos", anzahl=info['ansehen']), "problemfotos")]
                    if problemfotos else []) + ([(_hp_text("abschluss", "bericht"), "bericht")] if bericht else [])
                   + [(ft_sprache.text("allgemein", "ok"), None)])
        haupt = 0 if problemfotos else len(knoepfe) - 1
        wahl = gui_dialoge.waehle_knopf(self.root, rest, knoepfe, kopf=kopf, kopf_farbe=gui_system.WARN_ROT if warnen else gui_dialoge.REITER_FARBE,
                            symbol="warning" if warnen else "information", fokus=haupt, abschnitte=abschnitte,
                            primaer=haupt)
        if wahl == "problemfotos":
            self.problemfotos_oeffnen()
        elif wahl == "bericht" and bericht:
            if os.path.isfile(bericht):
                gui_system.oeffne(bericht)
            else:
                messagebox.showerror(gui_einstellungen.TITEL, _hp_text("abschluss", "bericht_fehlt", pfad=bericht))

    def starte_herunterfahren(self, dauer, gestoppt):
        """Nach dem Lauf herunterfahren (Schritt 53): Windows plant das Herunterfahren mit Vorwarnung; ein eigenes
        Fenster zählt herunter und kann abbrechen. Keine Zusammenfassung, die auf OK wartet - sie würde blockieren."""
        fehler = gui_system.herunterfahren_planen(gui_system.HERUNTERFAHREN_SEKUNDEN)
        if fehler:
            self.schreibe(_hp_text("herunterfahren", "fehler_zeile", fehler=fehler), {"stufe": "warnung"})
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("herunterfahren", "fehler", fehler=fehler))
            return self.zeige_zusammenfassung(dauer, gestoppt)
        self.schreibe(_hp_text("herunterfahren", "geplant", minuten=gui_system.HERUNTERFAHREN_SEKUNDEN // 60))
        d = tk.Toplevel(self.root)
        d.title(gui_einstellungen.TITEL)
        d.transient(self.root)
        d.resizable(False, False)
        d.attributes("-topmost", True)
        self.herunterfahren_fenster = d
        rahmen = ttk.Frame(d, padding=(18, 16, 18, 12))
        rahmen.pack(fill="both", expand=True)
        text, _ = gui_texte.zusammenfassung_lauf(getattr(self, "lauf_info", {}) or {}, getattr(self, "lauf_modus", "normal"),
                                       getattr(self, "lauf_sicherung_an", True), dauer, gestoppt)
        ende = time.time() + gui_system.HERUNTERFAHREN_SEKUNDEN
        schrift = tkfont.nametofont("TkDefaultFont").copy()
        schrift.configure(weight="bold", size=schrift.cget("size") + 2)
        uhr = ttk.Label(rahmen, text="", foreground=gui_system.WARN_ROT, font=schrift)
        uhr.pack(anchor="w", pady=(0, 10))
        ttk.Label(rahmen, text=text, wraplength=480, justify="left").pack(anchor="w")

        def abbrechen():
            fehler = gui_system.herunterfahren_abbrechen()
            d.destroy()
            self.schreibe(_hp_text("herunterfahren", "abgebrochen") if not fehler else
                          _hp_text("herunterfahren", "nicht_abgebrochen_zeile", fehler=fehler),
                          {"stufe": "warnung"} if fehler else None)
            if fehler:
                messagebox.showerror(gui_einstellungen.TITEL, _hp_text("herunterfahren", "nicht_abgebrochen", fehler=fehler))
            else:
                self.zeige_zusammenfassung(dauer, gestoppt)

        k = ttk.Button(rahmen, text=_hp_text("herunterfahren", "knopf"), command=abbrechen)
        k.pack(anchor="e", pady=(16, 0))
        k.focus_set()
        d.protocol("WM_DELETE_WINDOW", abbrechen)               # Schließen-Kreuz = abbrechen (sicherer)
        self.herunterfahren_knopf = k                           # für Tests

        def zaehlen():
            if not d.winfo_exists():
                return
            rest = max(0, int(ende - time.time()))
            uhr.configure(text=_hp_text("herunterfahren", "uhr", zeit=f"{rest // 60}:{rest % 60:02d}"))
            d.after(1000, zaehlen)
        zaehlen()

    def lauf_beendet(self):
        if str(self.balken.cget("mode")) == "indeterminate":         # Dateinamen-Aufgabe: Balken voll stehen lassen
            self.balken.stop()
            self.balken.configure(mode="determinate", maximum=1, value=1)
        dauer = gui_texte.zeit_text(time.time() - self.start_zeit) if self.start_zeit else ""
        zusatz = _hp_text("fortschritt", "gestoppt") if self.lauf.stopp_gewuenscht else ""
        ergebnis = getattr(self, "ergebnis_text", "")
        self.fortschritt_text.configure(text=_hp_text("fortschritt", "fertig", dauer=dauer, zusatz=zusatz,
                                                      ergebnis=ergebnis))
        if "rest" in getattr(self, "status_werte", {}):
            self.status_werte["rest"].configure(text="–")
        self.start_knopf.configure(state="normal")
        self.stopp_knopf.configure(state="disabled")
        self._gesichter_stopp("disabled")
        self._tiere_stopp("disabled")
        self.setze_dateinamen_knoepfe("normal")
        self.uebrig_zeigen()                                   # Schritt 158: „Ordner bereinigen“, Schritt 2
        # Schritt 162/163: Zahl-Schild „Gesichter“ nach JEDER Aufgabe - Lauf (Gesichter gleich mitsuchen), aber auch
        # „Ordner bereinigen“ (Gesichter-Daten hängen an den Dateipfaden)
        self.gesichter_status_zeigen(erzwingen=True)
        self.tiere_status_zeigen(erzwingen=True)                # Schritt 188: Zahl-Schild „Haustiere“
        self.ergebnis_text = ""
        if self.schliessen_nach_ende and getattr(self, "_schliessen_erneut_fragen", False):
            self.schliessen_nach_ende = self._schliessen_erneut_fragen = False   # Schritt 199: nächstes Fenster fragen
            self.root.after(50, self.beim_schliessen)
            return
        if self.schliessen_nach_ende:
            gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)   # Schritt 88: wie beim normalen Schließen
            self.fenster_merken()
            self.alles_beenden()
            return
        # Schritt 199 (Code-Prüfung): offene Fenster „Gesichter/Tiere zuordnen“ nach einem Lauf (die Suche am Laufende
        # hat geänderte Fotos neu untersucht: neue IDs, übertragene Entscheidungen) und nach Werkzeugen (Lauf
        # rückgängig, Ordner bereinigen) neu laden - sonst arbeiteten sie mit veralteten Daten weiter
        if getattr(self, "aufgabe_art", "") == "lauf" or self.log is self.ausgaben.get("werkzeuge"):
            for name in ("gesichter_fenster", "tiere_fenster"):
                fz = getattr(self, name, None)
                try:
                    if fz and fz.fenster.winfo_exists():
                        fz.neu_laden()
                except tk.TclError:
                    pass
        if getattr(self, "aufgabe_art", "") == "lauf":
            self.aufgabe_art = None
            fenster = getattr(self, "problem_fenster", None)
            if fenster and fenster.fenster.winfo_exists():       # Schritt 69: neue Befunde sofort zeigen
                fenster.neu_laden()
            if getattr(self, "automatisch_eingeklappt", False):   # Schritt 58: nur zurück, was der Start einklappte
                self.automatisch_eingeklappt = False
                self.einstellungen_umschalten(True)
            gestoppt = self.lauf.stopp_gewuenscht
            herunter, self.lauf_herunterfahren = getattr(self, "lauf_herunterfahren", False), False
            self.herunterfahren.set(False)                     # gilt nur für diesen einen Lauf
            if herunter and not gestoppt:                      # selbst gestoppt = jemand sitzt davor
                self.root.after(50, lambda: self.starte_herunterfahren(dauer, gestoppt))
            else:
                self.root.after(50, lambda: self.zeige_zusammenfassung(dauer, gestoppt))
        nachher, self.nach_ende = getattr(self, "nach_ende", None), None
        if nachher:
            nachher()

    def _ausgabe_fuer(self, art, nur_zeigen=False):
        """Schritt 86: Ausgabe „lauf“ oder „gesichter“ sichtbar machen (an derselben Stelle, gleicher Rollbalken);
        ohne nur_zeigen schreibt die nächste Aufgabe auch hinein."""
        w = self.ausgaben[art]
        if not nur_zeigen:
            self.log = w
            self._status_merken()
            self.status_besitzer = art                         # Schritt 95: Fortschrittszeile gehört dieser Ausgabe
            seite = getattr(self, "aktive_seite", None)        # Schritt 151: Protokoll der Werkzeug-Seite aufklappen
            if seite in getattr(self, "protokoll_offen", {}) and not self.protokoll_offen[seite]:
                self.protokoll_umschalten(seite, True)
        elif (art != self.status_besitzer and hasattr(self, "balken") and hasattr(self, "lauf")
              and not self.lauf.laeuft()):
            self._status_merken()                              # Schritt 95: Fortschrittszeile je Ausgabe tauschen
            # Schritt 159: noch nichts gelaufen = „Bereit.“ ohne Balken (vorher leere Zeile unter „Protokoll“)
            text, wert, hoechst, sichtbar = self.status_je_ausgabe.get(art, (ft_sprache.text("allgemein", "bereit"), 0, 100, False))
            self.balken.stop()
            self.balken.configure(mode="determinate", value=wert, maximum=hoechst)
            if sichtbar:
                self.balken.grid()
            else:
                self.balken.grid_remove()
            self.fortschritt_text.configure(text=text)
            self.status_besitzer = art
        if not w.winfo_manager():
            for andere in self.ausgaben.values():
                if andere is not w and andere.winfo_manager():
                    andere.grid_remove()
            w.grid(row=0, column=0, sticky="nsew")
            self.ausgabe_balken.configure(command=w.yview)
            w.configure(yscrollcommand=self.ausgabe_balken.set)

    def _status_merken(self):
        """Schritt 95: Fortschrittszeile und Balken der Ausgabe merken, der sie gerade gehören."""
        try:
            self.status_je_ausgabe[self.status_besitzer] = (self.fortschritt_text.cget("text"),
                                                            float(self.balken.cget("value")),
                                                            float(self.balken.cget("maximum")),
                                                            bool(self.balken.winfo_manager()))
        except (tk.TclError, ValueError):
            pass

    def _starte_aufgabe(self, funktion, titel, nach_ende=None, ausgabe="werkzeuge"):
        self._ausgabe_fuer(ausgabe)                                # Schritt 86
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.aufgabe_art = "aufgabe"                           # keine Lauf-Zusammenfassung am Ende
        self.balken.configure(mode="indeterminate", value=0, maximum=100)
        self.balken.grid()                                     # Schritt 159: erst ab dem ersten Vorgang sichtbar
        self.balken.start(15)                                  # läuft, solange die Aufgabe arbeitet
        self.start_zeit, self.erstes_bild_zeit = time.time(), None
        self.ergebnis_text = ""
        self.fortschritt_text.configure(text=titel + " ...")
        self.start_knopf.configure(state="disabled")
        self.stopp_knopf.configure(state="disabled")
        self.setze_dateinamen_knoepfe("disabled")
        self.nach_ende = nach_ende
        self.lauf.starte(funktion)

    def _reiter_gewechselt(self, _reiter=None):
        # Schritt 86/95: „Gesichter“ und „Ordner bereinigen“/„Sicherungen“ haben je eine eigene Ausgabe
        name = self._reiter_name()
        # Schritt 199 (Code-Prüfung): „Haustiere“ hat ein eigenes Protokoll - vorher teilte es sich eins mit „Gesichter“,
        # und eine Aufgabe auf der einen Seite löschte das Protokoll der anderen
        art = ("gesichter" if name == "Gesichter" else "tiere" if name == "Haustiere" else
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
        try:
            if self._reiter_name() == "Sicherungen" and not self.lauf.laeuft():     # Schritt 78: Seite liegt in RollSeite
                self.backups_aktualisieren()
        except (KeyError, tk.TclError):
            pass

    # ---------- Sonstiges ----------
    def _ordner(self):
        return gui_einstellungen.einlesen("BILD_ORDNER", "pfad", self.vars["BILD_ORDNER"].get())

    def bericht_oeffnen(self):
        ordner = self._ordner()
        bericht = (gui_system.neueste_datei(ordner, ("_Tagging_*.csv", "Tagging_*.csv"))   # neuer und alter Name (Schritt 56)
                   if os.path.isdir(ordner) else None)
        if bericht:
            gui_system.oeffne(bericht)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_bericht"))

    def vergleich_oeffnen(self):
        pfad = ft.vergleich_pfad(self._ordner())
        if os.path.isfile(pfad):
            gui_system.oeffne(pfad)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_vergleich"))

    def ordner_oeffnen(self):
        if os.path.isdir(self._ordner()):
            gui_system.oeffne(self._ordner())

    def problemfotos_oeffnen(self):
        """Fenster „Problemfotos“ für den eingestellten Bilderordner (Schritt 69); ist es schon offen, nach vorne
        holen und neu einlesen."""
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_bilderordner",
                                                                  ordner=ordner or _hp_text("oeffnen", "nicht_eingestellt")))
            return None
        f = self.problem_fenster
        if f and f.fenster.winfo_exists():
            f.neu_laden(ordner)
            f.fenster.deiconify()
            f.fenster.lift()
            f.fenster.focus_set()
            return f
        self.problem_fenster = gui_problemfotos.ProblemFenster(self, ordner)
        return self.problem_fenster

    # ---------- Tag-Editor (Schritt 129) ----------
    def tageditor_oeffnen(self, ordner=None, auswahl=None):
        """Fenster „Tag-Editor“ für den Bilderordner; ist es schon offen, nach vorne holen."""
        if self.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("lauf", "laeuft_schon"))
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
        ordner_vorgegeben = bool(ordner)
        ordner = ordner or self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("oeffnen", "kein_bilderordner",
                                                                  ordner=ordner or _hp_text("oeffnen", "nicht_eingestellt")))
            return None
        f = self.tageditor_fenster
        if f and not f.geschlossen and f.fenster.winfo_exists():
            f.fenster.deiconify()
            f.fenster.lift()
            f.fenster.focus_set()
            if ordner_vorgegeben or auswahl:                     # Schritt 235: Ordner/Auswahl nicht verwerfen
                f.zeige_ordner(ordner, auswahl)
            return f
        self.tageditor_fenster = gui_tageditor.TagEditorFenster(self, ordner, auswahl=auswahl)   # Schritt 233
        return self.tageditor_fenster

    def tageditor_aufgabe(self, funktion, titel, nach_ende=None):
        ft.ABBRUCH_ANGEFORDERT = False
        self._starte_aufgabe(funktion, titel, nach_ende=nach_ende)
        self.stopp_knopf.configure(state="normal")             # Schreiben lässt sich vor dem nächsten Foto stoppen

    def vorgaben_melden(self):
        """Schritt 206: still übernommene neue Vorgaben nennen und für selbst geänderte Werte nachfragen. Rückgabe:
        True = neue Vorgaben übernommen, False = eigene behalten, None = nur gemeldet."""
        uebernommen, neue = getattr(self, "vorgaben_meldung", ([], []))
        if not uebernommen and not neue:
            return None
        t = lambda schl, **w: ft_sprache.text("einstellungen", "vorgaben", schl, **w)
        kurz = lambda w: (str(w)[:60] + "…") if len(str(w)) > 60 else str(w)

        def feld_name(k):
            # Schritt 254 (Code-Prüfung): „HAUPTKATEGORIEN@en“ -> „Hauptkategorien (English)“ statt des Rohschlüssels
            basis, _, s = k.partition("@")
            name = gui_einstellungen.BESCHRIFTUNG.get(basis, basis).rstrip(":")
            return f"{name} ({dict(ft_inhalt.namen()).get(s, s)})" if s else name
        zeile = lambda k, alt, neu: t("zeile", feld=feld_name(k), alt=kurz(alt), neu=kurz(neu))
        teile = []
        if uebernommen:
            teile += [t("uebernommen")] + [zeile(*u) for u in uebernommen] + [t("sicherung"), ""]
        if neue:
            teile += [t("frage")] + [zeile(*n) for n in neue]
        optionen = [(t("ja"), True), (t("nein"), False)] if neue else [(t("ok"), None)]
        antwort = gui_dialoge.waehle_knopf(self.root, "\n".join(teile).strip(), optionen, kopf=t("kopf"),
                                           kopf_farbe=gui_system.OK_GRUEN, symbol="information", fokus=0)
        if neue and antwort:
            for k, _, neu in neue:
                # Schritt 254 (Code-Prüfung): Felder je Tag-Sprache - die Vorgabe gehört zu IHRER Sprache. Zeigt das
                # Feld gerade eine andere Sprache, kommt sie in die gemerkten Werte (vorher landete die deutsche
                # Vorgabe im Feld der gewählten Sprache, und „…@en“ wurde still übersprungen)
                basis, _, s = k.partition("@")
                if basis in gui_einstellungen.JE_TAG_SPRACHE and hasattr(self, "sprach_werte"):
                    self.werte()                                   # Feld in die gemerkten Werte übernehmen
                    if (s or ft_inhalt.RUECKFALL) != self.vars["TAG_SPRACHE"].get():
                        self.sprach_werte[k] = neu
                        continue
                    k = basis
                v = self.vars.get(k)
                if v is None:
                    continue
                if isinstance(v, tk.Text):
                    v.delete("1.0", "end")
                    v.insert("1.0", neu)
                else:
                    v.set(neu)
        if neue or uebernommen:            # gespeichert wird mit den jetzigen Vorgaben -> nicht noch einmal fragen
            gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.vorgaben_meldung = ([], [])
        return bool(antwort) if neue else None

    def standardwerte(self):
        if not messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("zuruecksetzen", "frage"), icon="warning"):
            return
        try:
            gesichert = gui_einstellungen.auto_sicherung(self.werte(), self.einstellungs_pfad)
        except OSError as e:
            if not messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("zuruecksetzen", "sicherung_fehler", fehler=e),
                                       icon="warning"):
                return
            gesichert = None
        std = dict(gui_einstellungen.STANDARD)
        std["BILD_ORDNER"] = self.vars["BILD_ORDNER"].get()
        std["MODELL"] = self.vars["MODELL"].get()
        if "SPRACHE" in self.vars:                       # Schritt 235: eine gerade gewählte Sprache bleibt
            std["SPRACHE"] = self.vars["SPRACHE"].get()
        for k in ("TAG_SPRACHE", "TAG_SPRACHE_FOLGT"):    # Schritt 239/250: Sprache der Tags = eigene Wahl, bleibt
            if k in self.vars:
                std[k] = self.vars[k].get()
        self.setze_werte(std)
        if gesichert:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("zuruecksetzen", "fertig", pfad=gesichert))

    def einstellungen_sichern(self):
        vorschlag = time.strftime("Fotiqueta_Einstellungen_%Y-%m-%d.json")
        start = gui_system.download_ordner()                 # Schritt 174: Vorschlag „Downloads“
        pfad = filedialog.asksaveasfilename(
            title=_hp_text("sichern", "titel"), initialfile=vorschlag,
            initialdir=start if os.path.isdir(start) else os.path.expanduser("~"),
            defaultextension=".json", filetypes=[(_hp_text("dateitypen", "einstellungen"), "*.json"),
                                                 (_hp_text("dateitypen", "alle"), "*.*")])
        if not pfad:
            return
        try:
            gui_einstellungen.exportiere_einstellungen(self.werte(), pfad)
        except OSError as e:
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("sichern", "fehler", fehler=e))
            return
        messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("sichern", "fertig", pfad=pfad))

    def netzwerk_fragen(self, werte, netzwerk):
        """Schritt 255 (Sicherheit): Netzwerkordner aus einer geladenen/importierten Datei erst nach Rückfrage."""
        if netzwerk and messagebox.askyesno(
                gui_einstellungen.TITEL, _hp_text("import", "netzwerk_frage", anzahl=len(netzwerk), liste="\n".join(
                    f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {v}" for k, v in netzwerk.items())),
                icon="warning", default="no"):
            werte.update(netzwerk)

    def einstellungen_laden(self, pfad=None):
        if pfad is None:
            ordner = gui_system.download_ordner()     # Schritt 256: wie „Einstellungen sichern“ (vorher Sicherungsordner)
            pfad = filedialog.askopenfilename(
                title=_hp_text("laden", "titel"),
                initialdir=ordner if os.path.isdir(ordner) else os.path.expanduser("~"),
                filetypes=[(_hp_text("dateitypen", "einstellungen"), "*.json"), (_hp_text("dateitypen", "alle"), "*.*")])
        if not pfad:
            return False
        try:
            neu = gui_einstellungen.importiere_einstellungen(pfad)
        except ValueError as e:
            messagebox.showerror(gui_einstellungen.TITEL, str(e))
            return False
        if not messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("laden", "frage", pfad=pfad)):
            del gui_einstellungen.OFFENE_UMSTELLUNG[:]   # Schritt 257: „Nein“ - Bibliotheken bleiben unberührt
            return False
        gui_einstellungen.uebernimm_offene_umstellung(neu)   # Schritt 257: erst jetzt Bibliotheken umstellen
        neu["BILD_ORDNER"] = self.vars["BILD_ORDNER"].get()
        neu["MODELL"] = self.vars["MODELL"].get()
        if "SPRACHE" in self.vars:                       # Schritt 235: Sprache wechselt nur über ihr eigenes Feld
            neu["SPRACHE"] = self.vars["SPRACHE"].get()
        for k in ("TAG_SPRACHE", "TAG_SPRACHE_FOLGT"):    # Schritt 239/250: ebenso die Sprache der Tags
            if k in self.vars:
                neu[k] = self.vars[k].get()
        # Schritt 255 (Sicherheit): fremde Dateien geprüft wie beim Import - die eigenen automatischen Sicherungen nicht
        # (sie sollen nach „Zurücksetzen“ alles zurückbringen)
        nicht, netzwerk = ([], {}) if gui_einstellungen.ist_eigene_sicherung(pfad, self.einstellungs_pfad) \
            else gui_einstellungen.schuetze_fremde_werte(neu, self.werte())
        self.netzwerk_fragen(neu, netzwerk)
        self.setze_werte(neu)
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        text = _hp_text("laden", "fertig")
        if nicht:
            text += ("\n\n" + _hp_text("import", "nicht_uebernommen") + "\n"
                     + "\n".join(f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {v}" for k, v in nicht))
        (messagebox.showwarning if nicht else messagebox.showinfo)(gui_einstellungen.TITEL, text)
        return True

    # ---------- Umzug auf einen neuen Rechner (Schritt 173) ----------
    def _gesichter_daten_vorhanden(self):
        o = ft.daten_ordner()
        return os.path.isdir(o) and any(n for _, _, ns in os.walk(o) for n in ns)

    def _im_hintergrund(self, titel, arbeit):
        """Schritt 175: längere Arbeit (Export/Import mit vielen Gesichtsbildern) in einem Thread - das Fenster bleibt
        ansprechbar (vorher „Keine Rückmeldung“), ein kleiner Dialog mit Balken sperrt solange das Hauptfenster.
        Rückgabe (ergebnis, fehler)."""
        erg = {}

        def lauf():
            try:
                erg["wert"] = arbeit()
            except BaseException as e:       # jede Ausnahme melden (vorher blieben manche still)
                erg["fehler"] = e
        import gc
        gc.collect()                         # alten Tk-Müll hier aufräumen, nicht im Hintergrund-Thread
        t = threading.Thread(target=lauf, daemon=True)
        t.start()
        d = tk.Toplevel(self.root)
        d.title(gui_einstellungen.TITEL)
        d.resizable(False, False)
        d.protocol("WM_DELETE_WINDOW", lambda: None)              # nicht mittendrin schließen
        ttk.Label(d, text=titel, padding=(gui_stil.px(18), gui_stil.px(14), gui_stil.px(18), gui_stil.px(6))).pack()
        balken = ttk.Progressbar(d, mode="indeterminate", length=gui_stil.px(320))
        balken.pack(padx=gui_stil.px(18), pady=(0, gui_stil.px(16)))
        balken.start(15)
        try:
            d.transient(self.root)
            gui_dialoge.fenster_mittig(d, self.root)
            d.grab_set()
        except tk.TclError:
            pass
        fertig = tk.BooleanVar(master=d, value=False)

        def pruefen():
            if t.is_alive():
                d.after(100, pruefen)
            else:
                fertig.set(True)
        d.after(100, pruefen)
        d.wait_variable(fertig)
        try:
            d.destroy()
        except tk.TclError:
            pass
        return erg.get("wert"), erg.get("fehler")

    def alles_exportieren(self, pfad=None, mit_gesichter=None):
        """Alles für einen neuen Rechner in EINE ZIP: Einstellungen, Bibliotheken, Tag-Editor, auf Wunsch Gesichter."""
        if self.lauf.laeuft():                # Schritt 175: nicht während Lernen/Suchen die Gesichter-Daten kopieren
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("aufgabe_laeuft"))
            return None
        if mit_gesichter is None:
            mit_gesichter = False
            if self._gesichter_daten_vorhanden():
                wahl = gui_dialoge.waehle_knopf(
                    self.root, _hp_text("export", "frage"),
                    [(_hp_text("export", "mit"), "mit"), (_hp_text("export", "ohne"), "ohne"),
                     (ft_sprache.text("allgemein", "abbrechen"), None)],
                    kopf=_hp_text("export", "kopf"), symbol="question", fokus=1)
                if wahl is None:
                    return None
                mit_gesichter = wahl == "mit"
        if pfad is None:
            start = gui_system.download_ordner()                 # Schritt 174: Vorschlag „Downloads“
            pfad = filedialog.asksaveasfilename(
                title=_hp_text("export", "titel"),
                initialfile=time.strftime("Fotiqueta_Export_%Y-%m-%d.zip"),
                initialdir=start if os.path.isdir(start) else os.path.expanduser("~"),
                defaultextension=".zip", filetypes=[(_hp_text("dateitypen", "export"), "*.zip"),
                                                    (_hp_text("dateitypen", "alle"), "*.*")])
            if not pfad:
                return None
        werte = self.werte()
        gui_einstellungen.speichere_einstellungen(werte, self.einstellungs_pfad)
        info, fehler = self._im_hintergrund(_hp_text("export", "warten"), lambda: gui_einstellungen.exportiere_alles(
            werte, pfad, mit_gesichter=mit_gesichter))
        if fehler is not None:
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("export", "fehler", fehler=fehler))
            return None
        teile = [_hp_text("export", "einstellungen"), _hp_text("export", "bibliotheken", anzahl=info["bibliotheken"])]
        if info["tag_editor"]:
            teile.append(_hp_text("export", "tageditor"))
        if info["gesichter"]:
            teile.append(_hp_text("export", "gesichter", anzahl=info["gesichter"]))
        if info.get("tiere"):                                   # Schritt 192
            teile.append(_hp_text("export", "tiere", anzahl=info["tiere"]))
        messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("export", "fertig", pfad=pfad, teile=", ".join(teile)))
        return info

    def alles_importieren(self, pfad=None, bestaetigt=False):
        """Umzugs-ZIP einspielen - vorher wird der bisherige Stand gesichert; fehlende Pfade werden genannt."""
        if self.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("aufgabe_laeuft"))
            return None
        offen = [f for f in (getattr(self, "gesichter_fenster", None), getattr(self, "tageditor_fenster", None),
                             getattr(self, "tiere_fenster", None))
                 if f is not None and not getattr(f, "geschlossen", False) and f.fenster.winfo_exists()]
        if offen:
            messagebox.showinfo(gui_einstellungen.TITEL, _hp_text("import", "fenster_offen"))
            return None
        if pfad is None:
            start = gui_system.download_ordner()                 # Schritt 174: Vorschlag „Downloads“
            pfad = filedialog.askopenfilename(
                title=_hp_text("import", "titel"),
                initialdir=start if os.path.isdir(start) else os.path.expanduser("~"),
                filetypes=[(_hp_text("dateitypen", "export"), "*.zip"), (_hp_text("dateitypen", "alle"), "*.*")])
            if not pfad:
                return None
        try:
            kopf = gui_einstellungen.lies_umzug(pfad)
        except ValueError as e:
            messagebox.showerror(gui_einstellungen.TITEL, str(e))
            return None
        kopf = {k: str(v) if not isinstance(v, bool) else v for k, v in kopf.items()}   # nur zur Anzeige
        if not bestaetigt and not messagebox.askyesno(
                gui_einstellungen.TITEL, _hp_text(
                    "import", "frage", pfad=pfad, version=kopf.get("fotiqueta", "?"), erstellt=kopf.get("erstellt", "?"),
                    gesichter=_hp_text("import", "mit_gesichter") if kopf.get("mit_gesichter") else "",
                    # Schritt 199 (Code-Prüfung): klar sagen, dass ALLE Tier-Daten dieses Rechners ersetzt werden
                    tiere=_hp_text("import", "mit_tieren") if kopf.get("mit_tieren") else "")):
            return None
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        ergebnis, fehler = self._im_hintergrund(_hp_text("import", "warten"), lambda: gui_einstellungen.importiere_alles(
            pfad, self.einstellungs_pfad))
        if fehler is not None:
            # Schritt 175: Prüf- und Lesefehler ändern nichts (alles wird erst in einen Zwischenordner entpackt). Ging
            # beim Einspielen selbst etwas schief, gilt der Stand auf der Platte - die Oberfläche übernimmt ihn, damit
            # das Speichern beim Beenden ihn nicht mit alten Werten überschreibt.
            if not isinstance(fehler, ValueError):
                self.setze_werte(gui_einstellungen.lade_einstellungen(self.einstellungs_pfad))
            messagebox.showerror(gui_einstellungen.TITEL, _hp_text("import", "fehler", fehler=fehler)
                                 + ("" if isinstance(fehler, ValueError) else _hp_text("import", "fehler_zusatz")))
            return None
        werte, info = ergebnis
        # Schritt 254 (Code-Prüfung): wie „Einstellungen laden“ - Programmsprache und Sprache der Tags bleiben die
        # dieses Rechners (vorher übernahm der Import sie still aus der ZIP: Tags plötzlich englisch, Oberfläche
        # nach dem Neustart spanisch)
        werte = dict(werte)
        for k in ("SPRACHE", "TAG_SPRACHE", "TAG_SPRACHE_FOLGT"):
            if k in self.vars:
                werte[k] = self.vars[k].get()
        if info.get("netzwerk"):                                  # Schritt 255 (Sicherheit)
            self.netzwerk_fragen(werte, info["netzwerk"])
            info = dict(info, fehlend=gui_einstellungen.fehlende_ordner(werte))   # nach der Antwort neu
        self.setze_werte(werte)
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        try:
            self.bibliothek_aktualisieren()
        except Exception:
            pass
        self.gesichter_status_zeigen(erzwingen=True)
        self.tiere_status_zeigen(erzwingen=True)                # Schritt 192
        text = (_hp_text("import", "uebernommen", anzahl=info["bibliotheken"])
                + (_hp_text("import", "gesichter", anzahl=info["gesichter"]) if info["gesichter"] else "")
                + (_hp_text("import", "tiere", anzahl=info["tiere"]) if info.get("tiere") else "") + ".")
        if info["fehlend"]:
            text += ("\n\n" + _hp_text("import", "fehlend") + "\n"
                     + "\n".join(f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {p}" for k, p in info["fehlend"])
                     + "\n\n" + _hp_text("import", "fehlend_hilfe"))
        if info.get("nicht_uebernommen"):
            text += ("\n\n" + _hp_text("import", "nicht_uebernommen") + "\n"
                     + "\n".join(f"• {gui_einstellungen.BESCHRIFTUNG.get(k, k)}: {v}" for k, v in info["nicht_uebernommen"]))
        text += "\n\n" + _hp_text("import", "vorher", pfad=info["sicherung"])
        try:
            self.sicherungen_zahl_zeigen()                 # anderer Sicherungsordner möglich
        except Exception:
            pass
        (messagebox.showwarning if info["fehlend"] or info.get("nicht_uebernommen") else messagebox.showinfo)(
            gui_einstellungen.TITEL, text)
        return info

    def nach_updates_suchen(self):
        """Nur auf Klick: neueste Version bei GitHub abfragen (im Hintergrund, das Fenster bleibt bedienbar)."""
        if getattr(self, "update_pruefung_laeuft", False):
            return
        self.update_pruefung_laeuft = True
        ergebnis = {}

        def holen():
            try:
                ergebnis["online"], ergebnis["adresse"] = gui_system.neueste_version_online()
            except Exception as e:
                ergebnis["fehler"] = e

        def zeigen():
            if thread.is_alive():
                self.root.after(200, zeigen)
                return
            self.update_pruefung_laeuft = False
            seite = ft.PROJEKT_URL + "/releases"
            if "fehler" in ergebnis:
                if messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("updates_fehler", fehler=ergebnis["fehler"])):
                    gui_system.oeffne_adresse(seite)
                return
            neuer, text = gui_system.update_meldung(ft.VERSION, ergebnis["online"])
            if neuer:
                if messagebox.askyesno(gui_einstellungen.TITEL, text):
                    gui_system.oeffne_adresse(ergebnis["adresse"])
            else:
                messagebox.showinfo(gui_einstellungen.TITEL, text)

        thread = threading.Thread(target=holen, daemon=True)
        thread.start()
        self.root.after(200, zeigen)

    def auto_sicherungen_oeffnen(self):
        ordner = gui_einstellungen.auto_sicherungs_ordner(self.einstellungs_pfad)
        os.makedirs(ordner, exist_ok=True)
        gui_system.oeffne(ordner)

    def beim_schliessen(self):
        # Schritt 129: Tag-Editor mit ungeschriebenen Änderungen - Schritt 175: ZUERST fragen. Seine Änderungen gibt es
        # nur im Speicher; die bestätigten Namen im Fenster „Gesichter“ sind dagegen gespeichert (gehen beim Schließen
        # nicht verloren). Vorher endete „Jetzt schreiben“ für die Gesichter mit dem Beenden - die Tag-Editor-Änderungen
        # waren dann ohne Rückfrage weg.
        t = getattr(self, "tageditor_fenster", None)
        if t and not t.geschlossen and t.fenster.winfo_exists() and not self.lauf.laeuft():
            wahl = t.offene_fragen("Programm")
            if wahl is None:
                return
            if wahl == "schreiben":
                if t.schreiben(alle=True, bestaetigt=True, danach_schliessen=True):
                    self.schliessen_nach_ende = True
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
            if messagebox.askyesno(gui_einstellungen.TITEL, _hp_text("schliessen_lauf")):
                self.schliessen_nach_ende = True
                self.stoppen()
            return
        gui_einstellungen.speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.fenster_merken()                            # Schritt 82
        self.alles_beenden()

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
