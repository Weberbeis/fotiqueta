"""Fotiqueta: Hauptfenster - Seite „Fotos taggen“ (Unterreiter, Modus, KI-Server, Ausgrauen, Sicherungs-Schild).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 275 ein eigenes Modul (vorher in gui_haupt.py). Namen anderer Module
werden als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen. Die Texte stehen weiter in sprachen\\<kürzel>\\haupt.json.
"""
import Fotiqueta_kern as ft
import ft_sprache                      # Texte des Hauptfensters (sprachen\<kürzel>\haupt.json)
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import threading
import time
import gui_dialoge
import gui_stil
import gui_lauf                        # Schritt 275: StartStopp (Start/Stopp-Knopf)


def _ht_text(*pfad, **werte):
    """Schritt 275 (Regel 8): Texte des Hauptfensters (sprachen\\<sprache>\\haupt.json), eigener Name je Modul."""
    return ft_sprache.text("haupt", *pfad, **werte)


class SeiteTaggen:
    """Seite „Fotos taggen“ (Unterreiter, Modus, KI-Server, Ausgrauen, Sicherungs-Schild).

    Teil des Hauptfensters: App erbt davon (Schritt 275 aus gui_haupt.py ausgelagert)."""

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
        gui_dialoge.Hinweis(self.sicherung_schild, _ht_text("sicherung_schild", "hinweis"))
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
        self.start_stopp = gui_lauf.StartStopp(self, akt)
        self.start_stopp.knopf.pack(side="left")
        self.start_knopf, self.stopp_knopf = self.start_stopp.start, self.start_stopp.stopp
        # Nutzer 27.11.2026: „geht unter“ - ausgeklappt normaler Knopf, eingeklappt hervorgehoben „Ausklappen“
        self.einklapp_knopf = gui_stil.Knopf(akt, gui_stil.EINKLAPPEN_TEXT_NEU[True], self.einstellungen_umschalten,
                                             hinweis=_ht_text("einklappen_hinweis"))
        self.einklapp_knopf.pack(side="left", padx=S.px(8))
        # rechts (von außen nach innen): Gesichter zuordnen | Tag-Editor | Problemfotos | Vergleich | Lauf-Übersicht | Ordner
        # Schritt 328: „Bericht öffnen“ → Fenster „Lauf-Übersicht“ (darin „CSV-Bericht öffnen“)
        self.gesichter_knopf = gui_stil.Knopf(akt, _ht_text("knoepfe", "gesichter", "text"), self.gesichter_oeffnen,
                                              hinweis=_ht_text("knoepfe", "gesichter", "hinweis"))
        self.tageditor_knopf = gui_stil.Knopf(akt, _ht_text("knoepfe", "tageditor", "text"), self.tageditor_oeffnen,
                                              hinweis=_ht_text("knoepfe", "tageditor", "hinweis"))
        self.problem_knopf = gui_stil.Knopf(akt, _ht_text("knoepfe", "problemfotos", "text"), self.problemfotos_oeffnen,
                                            hinweis=_ht_text("knoepfe", "problemfotos", "hinweis"))
        # Schritt 371: „Inhaltsverzeichnis“ öffnet die vorhandene Datei des Bilderordners (grau, solange es keine gibt)
        self.verzeichnis_knopf = gui_stil.Knopf(akt, _ht_text("knoepfe", "verzeichnis", "text"),
                                                lambda: self.inhaltsverzeichnis_oeffnen(),
                                                hinweis=_ht_text("knoepfe", "verzeichnis", "hinweis"))
        for knopf in (self.gesichter_knopf, self.tageditor_knopf, self.problem_knopf,
                      gui_stil.Knopf(akt, _ht_text("knoepfe", "vergleich"), self.vergleich_oeffnen),
                      self.verzeichnis_knopf,
                      gui_stil.Knopf(akt, _ht_text("knoepfe", "uebersicht"), self.lauf_uebersicht_oeffnen),
                      gui_stil.Knopf(akt, _ht_text("knoepfe", "ordner"), self.ordner_oeffnen)):
            # Schritt 371, Nachtrag (test_v43: die Reihe machte das Fenster in es 1.307 px breit): etwas kompakter
            knopf.configure(padx=S.px(9))
            knopf.pack(side="right", padx=(S.px(4), 0))
        if "BILD_ORDNER" in getattr(self, "vars", {}):          # Schritt 371: grau, solange es keines gibt
            self.vars["BILD_ORDNER"].trace_add("write", lambda *_: self.root.after_idle(self.verzeichnis_knopf_schalten))
        self.root.after(300, self.verzeichnis_knopf_schalten)
        kpi = tk.Frame(unten, bg=S.KARTE)
        kpi.pack(fill="x", padx=S.px(20), pady=(S.px(4), S.px(4)))
        self.status_werte, self.kpi_kacheln = {}, {}
        for i, (schl, titel, farbe) in enumerate(S.KPI):
            # kompakt (Nutzer 27.11.2026): Wert und Bezeichnung in EINER Zeile; das letzte Kästchen ohne Abstand rechts,
            # damit die Reihe bündig mit Knöpfen und Balken abschließt (Nutzer: „nicht bündig“)
            f = tk.Frame(kpi, bg=S.KPI_GRUND, highlightthickness=2, highlightbackground=S.RAND)
            f.pack(side="left", fill="x", expand=True, padx=(0, 0 if i == len(S.KPI) - 1 else S.px(8)))
            l = tk.Label(f, text="–", font=(S.SCHRIFT, 12, "bold"), fg=farbe, bg=S.KPI_GRUND)
            l.pack(side="left", padx=(S.px(10), S.px(6)), pady=S.px(2))
            t = tk.Label(f, text=titel, font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KPI_GRUND)
            t.pack(side="left", pady=S.px(2))
            self.status_werte[schl], self.kpi_kacheln[schl] = l, (f, l, t)
        self.ablagen["taggen"] = tk.Frame(unten, bg=S.KARTE)
        self.ablagen["taggen"].pack(fill="both", expand=True)
        self.zeige_unter("durchlauf", melden=False)
        self._modus_zeigen()

    def kpi_hervorheben(self, an):
        """Schritt 416 (Nutzer 16.12.2026: „ich möchte das richtig sehen können … Rahmen oder Hintergrund“): die Statuswerte,
        die sich ändern, während des Laufs mit hellblauem Grund und blauem Rahmen - danach wieder ruhig."""
        self.kpi_lauf_an = bool(an)
        for schl in gui_stil.KPI_IM_LAUF:
            self._kpi_farbe(schl, gui_stil.KPI_LAUF_GRUND if an else gui_stil.KPI_GRUND,
                            gui_stil.KPI_LAUF_RAND if an else gui_stil.RAND,
                            gui_stil.TEXT if an else gui_stil.GRAU, gui_stil.AKZENT)

    def kpi_foto_fertig(self):
        """Schritt 417 (Nutzer 16.12.2026: „„noch im Lauf“ blinkt kurz grün bei jedem Foto?“): Kästchen kurz grün, dann wieder
        blau. Höchstens einmal je Sekunde - übersprungene Fotos kommen zu Dutzenden, das flackerte sonst."""
        if not getattr(self, "kpi_lauf_an", False) or time.monotonic() - getattr(self, "_kpi_blink_zeit", 0) < 1.0:
            return
        self._kpi_blink_zeit = time.monotonic()
        self._kpi_farbe("noch", gui_stil.KPI_FOTO_GRUND, gui_stil.KPI_FOTO_RAND, gui_stil.TEXT, gui_stil.GRUEN)
        self._kpi_blink = self.root.after(gui_stil.KPI_FOTO_MS, lambda: self.kpi_hervorheben(self.kpi_lauf_an))

    def _kpi_farbe(self, schl, grund, rand, titel_farbe, wert_farbe):
        if schl in getattr(self, "kpi_kacheln", {}):
            rahmen, wert, titel = self.kpi_kacheln[schl]
            try:
                rahmen.configure(bg=grund, highlightbackground=rand)
                wert.configure(bg=grund, fg=wert_farbe)
                titel.configure(bg=grund, fg=titel_farbe)
            except tk.TclError:                                # Fenster schon geschlossen
                pass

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
            hinweis = getattr(self, "modell_aus_hinweis", None)       # Schritt 317: ohne KI ausgeblendet
            if hinweis is not None:
                (box.grid_remove if aus else box.grid)()
                (hinweis.grid if aus else hinweis.grid_remove)()
        for k in self.KI_FELDER:
            for w in self.feld_widgets.get(k, (None, []))[1]:
                try:
                    w.configure(state="disabled" if aus else "normal")
                except tk.TclError:
                    pass
        if aus:
            if hasattr(self, "lm_status"):
                self._schild(self.lm_status, _ht_text("schild", "ki_aus"), "grau")
            if getattr(self, "modus", None) is not None and self.modus.get() != "analyse":
                self.setze_modus("analyse")
        if getattr(self, "seg_knoepfe", None):
            self._modus_zeigen()

    def ki_auswaehlen(self):
        """Schritt 313 (Nutzer 11.12.2026): Knopf „Auswählen …“ im Kopf - kleine Rückfrage im Stil der Start-Rückfrage:
        LM Studio / Ollama / Ohne lokale KI verwenden, darunter das Modell (Liste des gewählten Servers, im Hintergrund
        geholt). „Übernehmen“ setzt dieselbe Einstellung wie „Technik & System“ und prüft neu (wie früher „Prüfen“)."""
        S = gui_stil
        d = tk.Toplevel(self.root)
        d.title(_ht_text("ki_wahl", "titel"))
        d.transient(self.root)
        d.resizable(False, False)
        r = ttk.Frame(d, padding=(18, 16, 18, 12))
        r.pack(fill="both", expand=True)
        kopf = ttk.Frame(r)
        kopf.pack(anchor="w", fill="x", pady=(0, 8))
        gui_dialoge._ampel_symbol(kopf, gui_dialoge.symbol_stufe("information")).pack(side="left", padx=(0, 10))
        fett = tkfont.nametofont("TkDefaultFont").copy()
        fett.configure(weight="bold", size=fett.cget("size") + 2)
        ttk.Label(kopf, text=_ht_text("ki_wahl", "titel"), foreground=gui_dialoge.REITER_FARBE, font=fett).pack(side="left")
        ttk.Label(r, text=_ht_text("ki_wahl", "satz")).pack(anchor="w", pady=(0, 8))
        server = tk.StringVar(value=self.ki_server())
        for wert in ("lmstudio", "ollama", "aus"):
            ttk.Radiobutton(r, text=_ht_text("ki_wahl", "server", wert), value=wert, variable=server,
                            command=lambda: holen()).pack(anchor="w", pady=1)
        # ttk.Label: gleicher Hintergrund wie die Rückfrage (tk.Label stand als grauer Kasten da)
        ttk.Label(r, text=_ht_text("ki_wahl", "aus_hinweis"), font=(S.SCHRIFT, 8), foreground=S.GRAU, justify="left",
                  wraplength=S.px(380)).pack(anchor="w", padx=(S.px(22), 0), pady=(0, 10))
        modell_teil = ttk.Frame(r)                               # ohne KI ausgeblendet (Nutzer 11.12.2026)
        z = ttk.Frame(modell_teil)
        z.pack(anchor="w", fill="x")
        ttk.Label(z, text=_ht_text("ki_wahl", "modell")).pack(side="left", padx=(0, 8))
        modell = tk.StringVar(value=self.vars["MODELL"].get())
        box = ttk.Combobox(z, textvariable=modell, width=34, values=list(self.modell_box.cget("values") or ()))
        box.pack(side="left")
        stand = ttk.Label(modell_teil, font=(S.SCHRIFT, 8), foreground=S.GRAU, anchor="w")
        stand.pack(anchor="w", fill="x", pady=(4, 0))
        # Schritt 321 (Code-Prüfung): Antworten je Anfrage-Nummer - beim schnellen Umschalten kam sonst die veraltete
        # Antwort zuerst, beide Abfragen hörten auf und die richtige wurde nie gezeigt („lädt …“ blieb stehen)
        anfrage = {"nr": 0, "erg": {}}

        def holen():
            wert = server.get()
            anfrage["nr"] += 1
            if wert == "aus":
                modell_teil.pack_forget()
                return
            if not modell_teil.winfo_manager():
                modell_teil.pack(anchor="w", fill="x", before=leiste)
            nr = anfrage["nr"]
            url = self.vars["LM_STUDIO_URL"].get().strip() if "LM_STUDIO_URL" in self.vars else ""
            if not url or url in ft.KI_SERVER_ADRESSEN.values():
                url = ft.KI_SERVER_ADRESSEN.get(wert, url)
            stand.configure(text=_ht_text("ki_wahl", "laedt"), foreground=S.GRAU)

            def arbeit():
                try:
                    erg = (ft.modell_liste(timeout=5, url=url, server=wert), None)
                except Exception as e:                           # Server aus/nicht erreichbar: nur Hinweis
                    erg = ([], e)
                anfrage["erg"][nr] = erg
            threading.Thread(target=arbeit, daemon=True).start()
            d.after(150, lambda: abholen(nr))

        def abholen(nr):
            if nr != anfrage["nr"]:                              # inzwischen anders gewählt: veraltet
                return
            e = anfrage["erg"].pop(nr, None)
            try:
                if e is None:
                    d.after(150, lambda: abholen(nr))
                    return
                namen, fehler = e
                box.configure(values=namen)
                if fehler is None:                               # Schritt 394: nur Modelle, die der Server hat
                    modell.set(ft.passendes_modell(
                        modell.get(), self.vars["MODELL"].get().strip() or getattr(self, "_modell_frueher", ""), namen))
                else:                                            # Schritt 407: ohne Verbindung kein Modell
                    modell.set("")
                if fehler is not None:
                    stand.configure(text=_ht_text("ki_wahl", "nicht_erreichbar"), foreground=S.ROT)
                elif not namen:
                    stand.configure(text=_ht_text("ki_wahl", "keine"), foreground=S.ROT)
                else:
                    stand.configure(text=_ht_text("ki_wahl", "modelle", anzahl=len(namen)), foreground=S.GRUEN)
            except tk.TclError:
                pass                                             # Fenster inzwischen geschlossen

        def uebernehmen(_e=None):
            wert = server.get()
            if wert != "aus" and modell.get().strip():
                self.vars["MODELL"].set(modell.get().strip())
            d.destroy()
            if "KI_SERVER" in self.vars:
                self.vars["KI_SERVER"].set(wert)
            self.ki_server_gewaehlt(wert)                        # Adresse, Ausgrauen, neu prüfen

        leiste = ttk.Frame(r)
        leiste.pack(anchor="e", pady=(14, 0))
        ok = ttk.Button(leiste, text=_ht_text("ki_wahl", "uebernehmen"), style="Primaer.TButton", command=uebernehmen)
        ok.pack(side="left", padx=(8, 0))
        ttk.Button(leiste, text=ft_sprache.text("allgemein", "abbrechen"), command=d.destroy).pack(side="left", padx=(8, 0))
        d.bind("<Escape>", lambda e: d.destroy())
        d.bind("<Return>", uebernehmen)
        holen()
        gui_dialoge.dialog_platzieren(d, self.root)
        ok.focus_set()
        gui_dialoge.dialog_vorne_halten(d, self.root)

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
        self.modus_info.configure(text=(_ht_text("modus", "ki_aus") if ki_aus else
                                        next(t for w, _, t in S.MODI if w == wert)
                                        + (_ht_text("modus", "ausgegraut")
                                           if aus - {"VERGLEICH_NAME", "ALLE_TAGS_ERSETZEN"} else "")))
        self._alle_tags_hinweis_zeigen()
        self._sicherung_schild_zeigen()
        self.gesichter_zeile_zeigen()

    def gesichter_zeile_zeigen(self):
        """Schritt 155/403/405: Häkchen „Gesichter/Tiere gleich mitsuchen“ unter „Durchlauf“ - bei „Nur analysieren“
        ausgegraut; im Vergleichsmodus mit Zusatz, wenn dort nicht gesucht wird (eigene Einstellung auf den Seiten
        „Gesichter“ und „Haustiere“)."""
        wert = self.modus.get() or "normal"
        for k, (haken, zusatz) in getattr(self, "mitsuchen", {}).items():
            vergleich = self.vars.get(k.replace("_IM_LAUF", "_IM_VERGLEICH"))
            if vergleich is None:                          # die Seite wird noch gebaut
                continue
            nicht = wert == "vergleich" and self.vars[k].get() and not vergleich.get()
            haken.configure(state="disabled" if wert == "analyse" else "normal")
            zusatz.configure(text=_ht_text("mitsuchen_vergleich", k) if nicht else "")

    def gesperrte_felder(self, wert):
        """Grundsatz (Nutzer 27.11.2026): was im gewählten Modus nicht wirken kann, wird ausgegraut (Wert bleibt).
        Vorsichtig: nur, was sicher nicht wirkt (Schritt 152)."""
        aus = set(gui_stil.MODUS_AUS.get(wert, ()))
        if wert != "vergleich":
            aus.add("VERGLEICH_NAME")
        if wert == "analyse":                  # ohne KI, schreibt nichts außer der CSV
            aus |= {k for k, (unter, _) in self.feld_widgets.items() if unter in ("ki", "tags", "meta")}
            aus.discard("CSV_EXPORTIEREN")
            aus.add("UEBERSICHT_ERSTELLEN")    # Schritt 328: ein Analyselauf schreibt keine Lauf-Übersicht
        if not self._sicherungsordner_gesetzt():
            aus.add("ALLE_TAGS_ERSETZEN")      # Umbau-Schritt 4: nur mit Sicherungsordner (Nutzer 27.11.2026)
        gps = self.vars.get("GPS_ZU_ORT_AUFLOESEN")
        if gps is not None and not gps.get():
            aus |= {"GPS_ORT_AN_KI", "ORTSNAMEN_VORSILBEN_ENTFERNEN", "GEO_MAX_FEHLER"}     # Schritt 418/419: ohne GPS ohne Wirkung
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
            l.configure(text=_ht_text("alle_tags", "tipp"),
                        foreground=gui_stil.GRAU, cursor="")
        else:
            l.configure(text=_ht_text("alle_tags", "warnung"), foreground=gui_stil.ROT,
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
            self.sicherung_schild.configure(text=_ht_text("sicherung_schild", "aktiv"), bg=S.GRUEN_HELL,
                                            fg=S.GRUEN)
        else:
            self.sicherung_schild.configure(text=_ht_text("sicherung_schild", "unveraendert"), bg=S.AKZENT_HELL, fg=S.AKZENT)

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
