"""Fotiqueta: „Sicherungen“ (Läufe und Fotos zurückholen, löschen).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import Fotiqueta_kern as ft             # Schritt 428: Ordner-Angaben nach „Rückgängig“ prüfen
import foto_backups as fb              # Reiter "Sicherungen": Sicherungen auflisten, wiederherstellen, löschen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_alben
import ft_ordnerangaben                # Schritt 392: gespeicherte Ordner-Angaben nach „Rückgängig“ nennen
import ft_sicherung                    # Herkunft der Läufe (Spalte „Art“, Schritt 161)
import ft_sprache                      # Schritt 217: Anzeigetexte aus sprachen\<kürzel>\seite_sicherungen.json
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


def _si_text(*pfad, **werte):
    """Schritt 217 (Regel 8): Texte der Seite „Sicherungen“."""
    return ft_sprache.text("seite_sicherungen", *pfad, **werte)


# Schritt 217: gespeicherte bzw. berechnete Werte (Art im Kopf des Laufs, Status aus foto_backups) bleiben, wie sie
# sind (Regel 8: feste Werte) - übersetzt wird nur die Anzeige; Unbekanntes erscheint unverändert
ART_ANZEIGE = {ft_sicherung.ART_TAGGEN: "taggen", ft_sicherung.ART_NEU_TAGGEN: "neu_taggen",
               ft_sicherung.ART_GESICHTER: "gesichter", ft_sicherung.ART_TAGEDITOR: "tageditor",
               ft_sicherung.ART_ORDNERANGABEN: "ordnerangaben",   # Schritt 396
               ft_sicherung.ART_TIERE: "tiere", ft_sicherung.ART_ALBUMS: "albums"}      # Schritt 456
STATUS_ANZEIGE = {fb.STATUS_DA: "da", fb.STATUS_FEHLT: "fehlt", fb.STATUS_UNBEKANNT: "unbekannt"}


def art_text(art):
    return _si_text("arten", ART_ANZEIGE[art]) if art in ART_ANZEIGE else str(art or "")


def status_text(status):
    return _si_text("status", STATUS_ANZEIGE[status]) if status in STATUS_ANZEIGE else str(status or "")


def _sicherungs_alter(eintrag):
    """Sortierschlüssel 'alt -> neu': Einmal-Sicherungen und *_original stammen aus der Zeit vor den Lauf-Sicherungen
    und zählen als älteste; Läufe sortieren über ihre Kennung (JJJJ-MM-TT_hh-mm-ss)."""
    lauf = eintrag.get("lauf") or ""
    if lauf in (fb.ALTE_SICHERUNG, fb.NEBEN_DEM_BILD):
        return (0, lauf)
    return (1, eintrag.get("ordnung") or lauf)       # Schritt 255: gespeicherte Kennung (umbenannte Lauf-Ordner)


def mehrfach_gesicherte_fotos(eintraege):
    """Anzahl der Fotos, für die mehr als eine Sicherung markiert ist."""
    zaehler = {}
    for e in eintraege:
        k = os.path.normcase(e["original"])
        zaehler[k] = zaehler.get(k, 0) + 1
    return sum(1 for n in zaehler.values() if n > 1)


def eine_sicherung_je_foto(eintraege, aelteste=True):
    """Pro Foto genau eine Sicherung: die älteste (Stand vor dem ersten Lauf) oder die neueste. Reihenfolge der
    Liste bleibt erhalten."""
    beste = {}
    for e in eintraege:
        k = os.path.normcase(e["original"])
        if k not in beste:
            beste[k] = e
        elif (_sicherungs_alter(e) < _sicherungs_alter(beste[k])) == aelteste:
            beste[k] = e
    gewaehlt = {id(e) for e in beste.values()}
    return [e for e in eintraege if id(e) in gewaehlt]


class SeiteSicherungen:
    """„Sicherungen“ (Läufe und Fotos zurückholen, löschen) - Teil des Hauptfensters (App erbt davon)."""

    def baue_reiter_sicherungen(self, seite, werte):
        seite.rowconfigure(1, weight=1)                 # die Verwaltung nimmt den freien Platz ein
        g = self.gruppe(seite, _si_text("gruppe_einstellungen"), 0, "voll")
        # Nutzer 27.11.2026: „Nie ohne Sicherung“ - kein Häkchen mehr, die Sicherung ist immer an. Schritt 158
        # (Prototyp): Hinweis und Sicherungsordner in EINER Zeile
        l = ttk.Label(g, text=_si_text("immer"),
                      foreground=gui_stil.GRUEN)
        l.grid(row=0, column=0, columnspan=3, sticky="w", padx=(0, gui_stil.px(16)))
        gui_dialoge.Hinweis(l, _si_text("immer_hinweis"))
        g.columnconfigure(1, weight=0)
        g.columnconfigure(4, weight=1)
        self.feld(g, "SICHERUNG_ORDNER", 0, werte, spalte=1, beschriftung=_si_text("sicherungsordner"))
        g = self.gruppe(seite, _si_text("gruppe_verwalten"), 1, "voll")
        self.baue_backup_reiter(g)

    # ---------- Reiter "Sicherungen" ----------
    def baue_backup_reiter(self, seite):
        seite.columnconfigure(0, weight=1)
        seite.rowconfigure(2, weight=1)                 # die Liste nimmt den ganzen freien Platz ein
        # Zeilenhöhe nach der Schrift richten - sonst schneidet Windows bei 125/150 % Skalierung "_", "g", "p" ab
        zeile_px = tkfont.nametofont("TkDefaultFont").metrics("linespace") + 6
        ttk.Style().configure("Sicherungen.Treeview", rowheight=zeile_px)
        # Schritt 158 (Prototyp): die lange Erklärung steht hinter „?“ am Ende der Filterzeile
        text = _si_text("erklaerung")

        filter_zeile = ttk.Frame(seite)
        filter_zeile.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        ttk.Label(filter_zeile, text=_si_text("ansicht")).pack(side="left")
        self.backup_ansicht = tk.StringVar(value=gui_einstellungen.ANSICHT_LAEUFE)
        for wert in (gui_einstellungen.ANSICHT_LAEUFE, gui_einstellungen.ANSICHT_FOTOS):     # Schritt 217: Wert = Schlüssel
            ttk.Radiobutton(filter_zeile, text=_si_text("ansichten", wert), value=wert, variable=self.backup_ansicht,
                            command=self.backup_ansicht_wechseln).pack(side="left", padx=(6, 0))
        ttk.Separator(filter_zeile, orient="vertical").pack(side="left", fill="y", padx=12)
        self.backup_nur_ordner = tk.BooleanVar(value=False)    # Standard: alle Sicherungen zeigen
        nur = ttk.Checkbutton(filter_zeile, text=_si_text("nur_ordner"),
                              variable=self.backup_nur_ordner, command=self.backups_aktualisieren)
        nur.pack(side="left")
        gui_dialoge.Hinweis(nur, _si_text("nur_ordner_hinweis"))
        self.backup_anzeige_label = ttk.Label(filter_zeile, text=_si_text("anzeigen"))
        self.backup_anzeige_label.pack(side="left", padx=(16, 4))
        self.backup_anzeige = tk.StringVar(value=gui_einstellungen.ANZEIGE_ALLE)
        self.backup_anzeige_box = ttk.Combobox(filter_zeile, textvariable=self.backup_anzeige, state="readonly",
                                               width=24, values=[gui_einstellungen.ANZEIGE_ALLE, gui_einstellungen.ANZEIGE_MIT_FOTO, gui_einstellungen.ANZEIGE_OHNE_FOTO])
        self.backup_anzeige_box.pack(side="left")
        self.backup_anzeige_box.bind("<<ComboboxSelected>>", lambda e: self.backups_aktualisieren())
        gui_stil.frage(filter_zeile, text).pack(side="left", padx=(gui_stil.px(12), 0))
        gui_dialoge.Hinweis(self.backup_anzeige_box, _si_text("anzeige_hinweis"))
        self.backup_info = ttk.Label(seite, text="", foreground="#1A3358")
        self.backup_info.grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.warten_hinweis = tk.Label(seite, text=_si_text("warten"), font=(gui_stil.SCHRIFT, 10), fg=gui_stil.GRAU,
                                       bg=gui_stil.KARTE)                         # Schritt 538, gezeigt in sicherungen_warten

        schrift = tkfont.nametofont("TkDefaultFont")

        def baum(spalten, rechts=("groesse", "fotos")):
            """spalten: (Kennung, Titel, Mindestbreite, dehnbar, Mustertext). Die Breite richtet sich zusätzlich nach
            dem Mustertext in der echten Schrift - bei Windows-Skalierung (125/150 %) reichen feste Pixel nicht."""
            rahmen = ttk.Frame(seite)
            rahmen.columnconfigure(0, weight=1)
            rahmen.rowconfigure(0, weight=1)
            b = ttk.Treeview(rahmen, columns=[s[0] for s in spalten], show="headings", height=4,
                             selectmode="extended", style="Sicherungen.Treeview")
            for sp, titel, breite, dehnen, muster in spalten:
                breite = max(breite, schrift.measure(muster) + 24, schrift.measure(titel) + 24)
                b.heading(sp, text=titel)
                b.column(sp, width=breite, minwidth=40, stretch=dehnen, anchor="e" if sp in rechts else "w")
            b.tag_configure("fehlt", foreground=gui_stil.WARN)
            b.tag_configure("unbekannt", foreground=gui_stil.GRAU)
            b.tag_configure("zurueck", foreground=gui_stil.GRAU)
            b.grid(row=0, column=0, sticky="nsew")
            sb = ttk.Scrollbar(rahmen, orient="vertical", command=b.yview)
            sb.grid(row=0, column=1, sticky="ns")
            b.configure(yscrollcommand=gui_stil.rollbalken_bei_bedarf(sb))   # nur, wenn nötig (Nutzer 27.11.2026)
            b.bind("<Control-a>", lambda e: (b.selection_set(b.get_children()), "break")[1])

            def klick(e, b=b):
                """Einfacher Klick schaltet die Markierung EINES Eintrags um (wie ein Häkchen) - so lassen sich nach
                "Alle markieren" einzelne Fotos/Läufe abwählen. Umschalt- und Strg-Klick bleiben wie gewohnt."""
                if e.state & 0x0005:                          # Shift (1) oder Strg (4): Standardverhalten
                    return None
                if b.identify_region(e.x, e.y) not in ("cell", "tree"):
                    return None                               # Spaltenköpfe, Trennlinien: nicht anfassen
                iid = b.identify_row(e.y)
                if not iid:
                    return None
                if iid in b.selection():
                    b.selection_remove(iid)
                else:
                    b.selection_add(iid)
                b.focus(iid)
                return "break"
            b.bind("<Button-1>", klick)
            b.klick = klick                       # für Tests (Klicks erreichen ein verstecktes Fenster nicht)
            return rahmen, b

        self.backup_rahmen, self.backup_baum = baum((
            ("original", _si_text("spalten", "foto"), 220, True, ""),     # dehnbar: wächst mit (Schritt 278: 430 -> 220)
            ("lauf", _si_text("spalten", "gesichert_in"), 180, False, _si_text("muster_lauf", zeit="30.12.2026 20:00")),
            ("groesse", _si_text("spalten", "groesse"), 80, False, "888,8 MB"),
            ("status", _si_text("spalten", "status"), 210, False, max((status_text(s) for s in STATUS_ANZEIGE), key=len))))
        self.lauf_rahmen, self.lauf_baum = baum((
            ("lauf", _si_text("spalten", "lauf_vom"), 130, False, "30.12.2026 20:00"),
            ("art", _si_text("spalten", "art"), 120, False, max((art_text(a) for a in ART_ANZEIGE), key=len)),
            ("ordner", _si_text("spalten", "bilderordner"), 180, True, ""),   # dehnbar (Schritt 278: 380 -> 180)
            ("fotos", _si_text("spalten", "fotos"), 60, False, "888888"), ("groesse", _si_text("spalten", "groesse"), 80, False, "888,8 MB"),
            ("status", _si_text("spalten", "status"), 250, False,
             max((gui_stil.LAUF_STATUS_UNVOLLSTAENDIG, _si_text("muster_zurueck", zeit="30.12.2026 20:00")), key=len))))
        self.backup_eintraege, self.lauf_eintraege = {}, {}

        def leiste(knoepfe, baum):
            rahmen = ttk.Frame(seite)
            # Schritt 158 (Prototyp): Hauptaktion blau, Löschen rot - Schritt 217: die Art steht beim Knopf (vorher am
            # Text erkannt: „löschen“ in der Beschriftung, Regel 8)
            for beschriftung, befehl, hilfe, stil in knoepfe:
                k = ttk.Button(rahmen, text=beschriftung, command=befehl, style=stil)
                if getattr(befehl, "markieren", False):   # Text wechselt - Breite fest, nichts springt
                    k.configure(width=max(len(gui_stil.MARKIEREN_TEXT), len(gui_stil.AUFHEBEN_TEXT)))
                    self.markier_knoepfe[str(baum)] = k
                    baum.bind("<<TreeviewSelect>>", lambda e, b=baum: self.markier_text_aktualisieren(b), add="+")
                k.pack(side="left", padx=(0, 8))
                gui_dialoge.Hinweis(k, hilfe)
                self.backup_knoepfe.append(k)
            return rahmen

        self.backup_knoepfe, self.markier_knoepfe = [], {}
        def markieren(baum):
            f = lambda: self.alle_markieren_umschalten(baum)
            f.markieren = True                    # Knopf „Alle markieren“ (Text wechselt)
            return f

        kn = lambda schl: (_si_text("knoepfe", schl, "text"), _si_text("knoepfe", schl, "hinweis"))
        self.foto_leiste = leiste((
            (kn("wiederherstellen")[0], self.backups_wiederherstellen, kn("wiederherstellen")[1], "Primaer.TButton"),
            (kn("loeschen")[0], self.backups_loeschen, kn("loeschen")[1], "Gefahr.TButton"),
            (gui_stil.MARKIEREN_TEXT, markieren(self.backup_baum), _si_text("knoepfe", "markieren_fotos", "hinweis"), "TButton"),
            (kn("aktualisieren_fotos")[0], self.backups_aktualisieren, kn("aktualisieren_fotos")[1], "TButton"),
            (kn("ordner")[0], self.backup_ordner_oeffnen, kn("ordner")[1], "TButton")),
            self.backup_baum)
        self.lauf_leiste = leiste((
            (kn("rueckgaengig")[0], self.laeufe_rueckgaengig, kn("rueckgaengig")[1], "Primaer.TButton"),
            (kn("laeufe_loeschen")[0], self.laeufe_loeschen, kn("laeufe_loeschen")[1], "Gefahr.TButton"),
            (gui_stil.MARKIEREN_TEXT, markieren(self.lauf_baum), _si_text("knoepfe", "markieren_laeufe", "hinweis"), "TButton"),
            (kn("aktualisieren_laeufe")[0], self.backups_aktualisieren, kn("aktualisieren_laeufe")[1], "TButton"),
            (kn("ordner")[0], self.backup_ordner_oeffnen, kn("ordner")[1], "TButton")),
            self.lauf_baum)
        self.backup_ansicht_wechseln(aktualisieren=False)

    def backup_ansicht_wechseln(self, aktualisieren=True):
        laeufe = self.backup_ansicht.get() == gui_einstellungen.ANSICHT_LAEUFE
        zeigen, verbergen = ((self.lauf_rahmen, self.lauf_leiste), (self.backup_rahmen, self.foto_leiste)) if laeufe \
            else ((self.backup_rahmen, self.foto_leiste), (self.lauf_rahmen, self.lauf_leiste))
        for w in verbergen:
            w.grid_remove()
        zeigen[0].grid(row=2, column=0, columnspan=2, sticky="nsew")
        zeigen[1].grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.backup_anzeige_box.configure(state="disabled" if laeufe else "readonly")
        if aktualisieren:
            self.backups_aktualisieren()

    def _sicherungs_ordner(self):
        try:
            return gui_einstellungen.einlesen("SICHERUNG_ORDNER", "pfad", self.vars["SICHERUNG_ORDNER"].get())
        except ValueError:
            return self.vars["SICHERUNG_ORDNER"].get().strip()

    def backups_aktualisieren(self):
        """Liste der aktuellen Ansicht neu einlesen (Läufe oder einzelne Fotos)."""
        self._sicherungen_warten = False                       # Schritt 538
        self.warten_hinweis.place_forget()
        try:
            if self.backup_ansicht.get() == gui_einstellungen.ANSICHT_LAEUFE:
                return self._laeufe_aktualisieren()
            return self._fotos_aktualisieren()
        finally:                                  # neue Liste = keine Auswahl -> Knopf wieder "Alle markieren"
            for b in (self.backup_baum, self.lauf_baum):
                self.markier_text_aktualisieren(b)

    def _laeufe_aktualisieren(self):
        sicherung = self._sicherungs_ordner()
        bild = self._ordner()
        nur = bool(self.backup_nur_ordner.get())
        try:
            self.root.configure(cursor="watch"); self.root.update_idletasks()
            laeufe = fb.laeufe(sicherung, bild if os.path.isdir(bild or "") else None, nur_bilderordner=nur) \
                if sicherung else []
        finally:
            self.root.configure(cursor="")
        self.lauf_baum.delete(*self.lauf_baum.get_children())
        self.lauf_eintraege = {}
        for l in laeufe:
            if l["zurueckgenommen"]:
                status, tag = _si_text("status", "zurueck", zeit=fb.lauf_zeit_text(
                    l["zurueckgenommen"].replace(" ", "_").replace(":", "-"))), ("zurueck",)
            elif l["laeuft"]:
                status, tag = gui_stil.LAUF_STATUS_UNVOLLSTAENDIG, ()
            else:
                status, tag = _si_text("status", "moeglich"), ()
            if l["fehlen"]:
                status += _si_text("status", "fehlen", anzahl=l["fehlen"])
                tag = tag or ("fehlt",)
            iid = self.lauf_baum.insert("", "end", tags=tag, values=(
                fb.lauf_zeit_text(l["id"]), art_text(l["art"]), l["kopf"].get("bild_ordner", ""), ft_zahlen.zahl(l["anzahl"]),
                fb.groesse_text(l["groesse"]), status))
            self.lauf_eintraege[iid] = l
        alte = len([e for e in fb.liste(sicherung, bild if os.path.isdir(bild or "") else None, nur)
                    if e["lauf"] == fb.ALTE_SICHERUNG]) if sicherung and os.path.isdir(sicherung) else 0
        if not sicherung:
            text = _si_text("info", "kein_ordner")
        elif not os.path.isdir(sicherung):
            text = _si_text("info", "fehlt", ordner=sicherung)
        else:
            text = _si_text("info", "laeufe", laeufe=_si_text("laeufe", anzahl=len(laeufe)),
                           groesse=self.belegt_und_frei(sum(l["groesse"] for l in laeufe), sicherung), ordner=sicherung)
            if alte:
                text += _si_text("info", "alte", anzahl=alte)
        self.backup_info.configure(text=text)
        if not nur:
            self._nav_zahl_sicherungen(self.sicherungen_offen(laeufe))
        return laeufe

    @staticmethod
    def belegt_und_frei(belegt, ordner):
        """Schritt 452 (Nutzer 17.12.2026): „12,4 GB belegt, 310 GB frei auf dem Laufwerk“ - frei nur mit Sicherungsordner und
        wenn es sich feststellen lässt."""
        text = _si_text("info", "belegt", groesse=fb.groesse_text(belegt))
        frei = ft_sicherung.freier_platz(ordner) if ordner else None
        return text if frei is None else text + _si_text("info", "frei", groesse=fb.groesse_text(frei))

    @staticmethod
    def sicherungen_offen(laeufe):
        """Schritt 158: Zahl-Schild „Sicherungen“ in der Seitenleiste = Läufe, die sich noch rückgängig machen lassen."""
        return sum(1 for l in laeufe if not l.get("zurueckgenommen") and not l.get("laeuft"))

    def _nav_zahl_sicherungen(self, n):
        """Schritt 538 (Nutzer 29.12.2026: „Warum steht bei ‚Sicherungen‘ ein 1 daneben?“): Hinweis, was die Zahl bedeutet."""
        self.setze_nav_zahl("sicherungen", n, hinweis=_si_text("nav_zahl", anzahl=n) if n else "")

    def sicherungen_warten(self):
        """Schritt 538: Seite geöffnet, während eine Aufgabe läuft - die Liste wird dann nicht gelesen. Das sagen (vorher war
        sie wortlos leer) und danach von selbst einlesen (sicherungen_nach_aufgabe)."""
        self._sicherungen_warten = True
        b, rahmen = (self.lauf_baum, self.lauf_rahmen) if self.backup_ansicht.get() == gui_einstellungen.ANSICHT_LAEUFE \
            else (self.backup_baum, self.backup_rahmen)
        if not b.get_children():
            self.warten_hinweis.place(in_=rahmen, relx=0.5, rely=0.45, anchor="center")
            self.warten_hinweis.lift()

    def sicherungen_nach_aufgabe(self):
        """Nach jeder Aufgabe: wartende Liste einlesen, sonst nur die Zahl links (die Aufgabe hat vielleicht gesichert)."""
        if getattr(self, "_sicherungen_warten", False) and self.aktive_seite == "sicherungen":
            self.backups_aktualisieren()
        else:
            self.sicherungen_zahl_zeigen()

    def sicherungen_zahl_zeigen(self):
        """Zahl-Schild beim Start im Hintergrund ermitteln (das Einlesen kann bei vielen Läufen dauern)."""
        import threading
        sicherung = self._sicherungs_ordner()
        if not sicherung or not os.path.isdir(sicherung):
            self._nav_zahl_sicherungen(0)
            return
        ergebnis = {}

        def arbeit():
            try:
                ergebnis["n"] = self.sicherungen_offen(fb.laeufe(sicherung, None, nur_bilderordner=False))
            except Exception:
                ergebnis["n"] = None

        def abholen():
            if "n" not in ergebnis:
                self.root.after(200, abholen)
            elif ergebnis["n"] is not None:
                try:
                    self._nav_zahl_sicherungen(ergebnis["n"])
                except tk.TclError:
                    pass
        threading.Thread(target=arbeit, daemon=True).start()
        self.root.after(200, abholen)

    def _markierte_laeufe(self):
        return [self.lauf_eintraege[i] for i in self.lauf_baum.selection() if i in self.lauf_eintraege]

    @staticmethod
    def _angaben_offen_pruefen(bilder, sicherung, bild):
        """Schritt 428: stehen die Ordner-Angaben noch in den zurückgesetzten Fotos? (im Hintergrund) Darf das Zurücksetzen
        nie stören - ohne ExifTool bleibt es beim Hinweis in der Meldung."""
        try:
            return ft.ordner_angaben_offen_nach_ruecknahme(
                {b["original"] for b in bilder if b["original"] and fb.darf_nachsehen(b["original"], sicherung, bild)})
        except Exception:                                    # noqa: BLE001
            return 0

    def _angaben_stand_neu(self):
        ft_ordnerangaben.ordner_angaben_stand_leeren()       # Schritt 402: „steht in allen Fotos“ gilt nicht mehr
        if hasattr(self, "ordner_angaben_punkte_auffrischen"):
            self.ordner_angaben_punkte_auffrischen()

    def laeufe_rueckgaengig(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("vorgang_laeuft"))
            return
        markiert = [l for l in self._markierte_laeufe() if not l["zurueckgenommen"]]
        if not markiert:
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("laeufe_markieren"))
            return
        # Schritt 456: Umbenennen aus „Fotiqueta Albums“ (auch Nextcloud/Ordner-Angaben geändert) - nur dort ganz zurücknehmen
        dort = [l for l in markiert if fb.nur_dort_zuruecknehmen(l.get("kopf") or {})]
        if dort:
            liste = "\n".join(_si_text("lauf_zeile", zeit=fb.lauf_zeit_text(l["id"]), art=art_text(l.get("art")),
                                       fotos=_si_text("anzahl_fotos", anzahl=l["anzahl"])) for l in dort)
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("nur_dort", anzahl=len(dort), liste=liste,
                                                                     programm=fb.nur_dort_zuruecknehmen(dort[0]["kopf"])))
            return
        sicherung = self._sicherungs_ordner()
        bild = self._ordner()                    # externe Prüfung 15.12.2026: Server des Bilderordners gilt als bekannt
        ids = {l["id"] for l in markiert}
        fehlend = sorted({s for l in markiert for s in fb.spaetere_laeufe_mit_denselben_fotos(sicherung, l["id"])
                          if s not in ids})
        if fehlend:
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("neuere_zuerst", liste="\n".join(fb.lauf_zeit_text(s) for s in fehlend)))
            return
        # Schritt 400: mit der Art - an der Uhrzeit allein sah man nicht, dass auch der KI-Lauf markiert war
        namen = "\n".join(_si_text("lauf_zeile", zeit=fb.lauf_zeit_text(l["id"]), art=art_text(l.get("art")),
                                   fotos=_si_text("anzahl_fotos", anzahl=l["anzahl"]))
                          for l in markiert)
        if not self._sich_frage(_si_text("rueckgaengig_frage", laeufe=_si_text("laeufe", anzahl=len(markiert)), liste=namen,
                                         fotos=gui_texte.fotos_text_fuer_laeufe(markiert)),
                                "rueckgaengig", ("info", "ansehen"), "gelb"):
            return
        ergebnis = {}

        def arbeit():
            ergebnis["wert"] = fb.laeufe_zuruecknehmen(sicherung, sorted(ids), bild_ordner=bild)
            ergebnis["offen"] = self._angaben_offen_pruefen([b for l in markiert for b in l["bilder"]], sicherung, bild)
            # Schritt 392: hier im Hintergrund, der Ordner kann auf einem NAS liegen
            ergebnis["angaben"] = ft_ordnerangaben.ordner_angaben_fuer_fotos(
                {b["original"] for l in markiert for b in l["bilder"] if fb.darf_nachsehen(b["original"], sicherung, bild)})

        def danach():
            self.backups_aktualisieren()
            self._angaben_stand_neu()
            if "wert" in ergebnis:                           # Schritt 224: Abschlussfenster (Nutzer 30.11.2026)
                ok, fehler, zurueck = ergebnis["wert"]
                # Schritt 400 (Nutzertest 16.12.2026: „Zurückgesetzt: 118 Fotos“ nach zwei Läufen über dieselben 59): ok zählt
                # Sicherungen - hier jedes Foto nur einmal
                verschieden = {os.path.normcase(x["original"]) for l in markiert for x in l["bilder"]}
                self.sicherungen_abschluss("rueckgaengig", min(ok, len(verschieden)), fehler, laeufe=(zurueck, len(ids)),
                                           angaben=dict(ergebnis.get("angaben") or {}, offen=ergebnis.get("offen")))
        self._starte_aufgabe(arbeit, _si_text("aufgabe_rueckgaengig"), nach_ende=danach)

    def laeufe_loeschen(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("vorgang_laeuft"))
            return
        markiert = self._markierte_laeufe()
        if not markiert:
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("laeufe_markieren_kurz"))
            return
        sicherung = self._sicherungs_ordner()
        originale = sum(fb.enthaelt_originale(sicherung, l["id"]) for l in markiert if not l["zurueckgenommen"])
        warnung = _si_text("originale_warnung", anzahl=originale) if originale else ""
        groesse = fb.groesse_text(sum(l["groesse"] for l in markiert))
        if not self._sich_frage(_si_text("laeufe_loeschen_frage", laeufe=_si_text("laeufen", anzahl=len(markiert)),
                                         groesse=groesse) + warnung, "loeschen", ("info", "fehler"), "rot"):
            return
        ids = [l["id"] for l in markiert]
        ergebnis = {}

        def arbeit():
            ergebnis["wert"] = fb.laeufe_loeschen(sicherung, ids)

        def danach():
            self.backups_aktualisieren()
            wert = ergebnis.get("wert", (0, 0, False))
            if wert[2]:
                if messagebox.askyesno(gui_einstellungen.TITEL, _si_text("kein_papierkorb_laeufe"), icon="warning"):
                    self._starte_aufgabe(lambda: fb.laeufe_loeschen(sicherung, ids, endgueltig=True),
                                         _si_text("aufgabe_endgueltig"), nach_ende=self.backups_aktualisieren)
            elif "wert" in ergebnis:                         # Schritt 224: Abschlussfenster
                self.sicherungen_abschluss("loeschen", wert[0], wert[1], was="geloescht_laeufe")
        self._starte_aufgabe(arbeit, _si_text("aufgabe_laeufe_loeschen"), nach_ende=danach)

    def _fotos_aktualisieren(self):
        sicherung = self._sicherungs_ordner()
        bild = self._ordner()
        nur = bool(self.backup_nur_ordner.get())
        try:
            self.root.configure(cursor="watch"); self.root.update_idletasks()
            alle = fb.liste(sicherung, bild if os.path.isdir(bild or "") else None, nur_bilderordner=nur)
        finally:
            self.root.configure(cursor="")
        anzeige = self.backup_anzeige.get()
        if anzeige == gui_einstellungen.ANZEIGE_MIT_FOTO:
            eintraege = [e for e in alle if e["status"] == fb.STATUS_DA]
        elif anzeige == gui_einstellungen.ANZEIGE_OHNE_FOTO:
            eintraege = [e for e in alle if e["status"] != fb.STATUS_DA]
        else:
            eintraege = alle
        ohne_foto = sum(1 for e in alle if e["status"] != fb.STATUS_DA)
        self.backup_baum.delete(*self.backup_baum.get_children())
        self.backup_eintraege = {}
        for e in eintraege:
            tag = ("fehlt",) if e["status"] == fb.STATUS_FEHLT else ("unbekannt",) if e["status"] == fb.STATUS_UNBEKANNT else ()
            gesichert = (_si_text("gesichert", "alt") if e["lauf"] == fb.ALTE_SICHERUNG
                         else _si_text("gesichert", "neben") if e["lauf"] == fb.NEBEN_DEM_BILD
                         else _si_text("gesichert", "lauf", zeit=fb.lauf_zeit_text(e["lauf"])))
            iid = self.backup_baum.insert("", "end", tags=tag, values=(
                e["original"] or e["sicherung"], gesichert, fb.groesse_text(e["groesse"]), status_text(e["status"])))
            self.backup_eintraege[iid] = e
        gesamt = sum(e["groesse"] for e in eintraege)
        wo = (_si_text("info", "wo_ordner", ordner=sicherung) if sicherung else _si_text("info", "wo_neben"))
        if sicherung and not os.path.isdir(sicherung):
            self.backup_info.configure(text=_si_text("info", "fehlt", ordner=sicherung))
        else:
            text = _si_text("info", "fotos", anzahl=len(eintraege), groesse=self.belegt_und_frei(gesamt, sicherung), wo=wo)
            if ohne_foto and anzeige != gui_einstellungen.ANZEIGE_OHNE_FOTO:
                text += _si_text("info", "ohne_foto", anzahl=ft_zahlen.zahl(ohne_foto))
            self.backup_info.configure(text=text)
        return eintraege

    def backups_alle_markieren(self):
        self.backup_baum.selection_set(self.backup_baum.get_children())

    @staticmethod
    def _alle_markiert(baum):
        kinder = baum.get_children()
        return bool(kinder) and set(baum.selection()) >= set(kinder)

    def alle_markieren_umschalten(self, baum):
        """Knopf "Alle markieren": markiert alle Einträge - sind schon alle markiert, wird die Auswahl aufgehoben."""
        kinder = baum.get_children()
        if self._alle_markiert(baum):
            baum.selection_remove(kinder)
        else:
            baum.selection_set(kinder)
        self.markier_text_aktualisieren(baum)

    def markier_text_aktualisieren(self, baum):
        k = getattr(self, "markier_knoepfe", {}).get(str(baum))
        if k is not None:
            k.configure(text=gui_stil.AUFHEBEN_TEXT if self._alle_markiert(baum) else gui_stil.MARKIEREN_TEXT)

    def _markierte_backups(self):
        return [self.backup_eintraege[i] for i in self.backup_baum.selection() if i in self.backup_eintraege]

    def backups_wiederherstellen(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("vorgang_laeuft"))
            return
        markiert = self._markierte_backups()
        if not markiert:
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("sicherungen_markieren"))
            return
        moeglich = [e for e in markiert if e["status"] == fb.STATUS_DA]
        ohne = len(markiert) - len(moeglich)
        if not moeglich:
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("kein_foto_mehr"))
            return
        zusatz = _si_text("uebersprungen", anzahl=ohne) if ohne else ""
        mehrfach = mehrfach_gesicherte_fotos(moeglich)
        if mehrfach:
            wahl = gui_dialoge.waehle_knopf(
                self.root, _si_text("mehrfach", anzahl=mehrfach),
                [(_si_text("aelteste"), "alt"), (_si_text("neueste"), "neu"), (ft_sprache.text("allgemein", "abbrechen"), None)])
            if wahl is None:
                return
            moeglich = eine_sicherung_je_foto(moeglich, aelteste=(wahl == "alt"))
        # Schritt 456: Fotos aus einem Umbenennen in „Fotiqueta Albums“ - Nextcloud und Ordner-Angaben behalten den neuen Namen
        dort = fb.nur_dort_laeufe(self._sicherungs_ordner()) if self._sicherungs_ordner() else {}
        programm = next((dort[e["lauf"]] for e in moeglich if e.get("lauf") in dort), None)
        hinweis = _si_text("nur_dort_hinweis", programm=programm) if programm else ""
        if not self._sich_frage(_si_text("wiederherstellen_frage", anzahl=len(moeglich), zusatz=hinweis + zusatz),
                                "wiederherstellen", ("ansehen", "ansehen", "klein") if hinweis else ("ansehen", "klein"), "gelb"):
            return
        ergebnis = {}
        sicherung, bild = self._sicherungs_ordner(), self._ordner()     # externe Prüfung 15.12.2026 (NAS-Fotos)

        def arbeit():
            ergebnis["wert"] = fb.wiederherstellen(moeglich, sicherungs_ordner=sicherung, bild_ordner=bild)
            self._angaben_offen_pruefen(moeglich, sicherung, bild)

        def danach():
            self.backups_aktualisieren()
            self._angaben_stand_neu()
            if "wert" in ergebnis:                           # Schritt 224: Abschlussfenster
                self.sicherungen_abschluss("wiederherstellen", *ergebnis["wert"])
        self._starte_aufgabe(arbeit, _si_text("aufgabe_wiederherstellen"), nach_ende=danach)

    def backups_loeschen(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("vorgang_laeuft"))
            return
        markiert = self._markierte_backups()
        if not markiert:
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("sicherungen_markieren"))
            return
        groesse = fb.groesse_text(sum(e["groesse"] for e in markiert))
        if not self._sich_frage(_si_text("loeschen_frage", anzahl=len(markiert), groesse=groesse),
                                "loeschen", ("info",), "rot"):
            return
        sicherung = self._sicherungs_ordner()
        ergebnis = {}

        def arbeit():
            ergebnis["wert"] = fb.loeschen(markiert, sicherung)

        def danach():
            self.backups_aktualisieren()
            wert = ergebnis.get("wert", (0, 0, False))
            if wert[2]:
                rest = [e for e in markiert if os.path.isfile(e["sicherung"])]
                if rest and messagebox.askyesno(
                        gui_einstellungen.TITEL, _si_text("kein_papierkorb", anzahl=len(rest)), icon="warning"):
                    self._starte_aufgabe(lambda: fb.loeschen(rest, sicherung, endgueltig=True),
                                         _si_text("aufgabe_endgueltig"), nach_ende=self.backups_aktualisieren)
            elif "wert" in ergebnis:                         # Schritt 224: Abschlussfenster
                self.sicherungen_abschluss("loeschen", wert[0], wert[1], was="geloescht_sicherungen")
        self._starte_aufgabe(arbeit, _si_text("aufgabe_loeschen"), nach_ende=danach)

    def _sich_frage(self, text, knopf, arten, stufe):
        """Schritt 285 (Nutzer 07.12.2026): Rückfragen unter „Sicherungen“ im Stil der Start-Rückfrage - erster Absatz
        als Überschrift mit Ampel-Symbol (gelb: Spätere Änderungen gehen verloren, rot: Löschen), die weiteren Absätze
        je nach Art (Liste, gelber/roter Kasten, klein); Knopf mit Namen statt „Ja“. Beim Löschen ist „Abbrechen“
        vorausgewählt."""
        absaetze = [a.strip("\n") for a in text.split("\n\n") if a.strip()]
        teile = [(arten[min(i, len(arten) - 1)], a) for i, a in enumerate(absaetze[1:])]
        return gui_dialoge.rueckfrage(self.root, absaetze[0], teile, _si_text("frage_knopf", knopf),
                                      farbe=gui_stil.ROT if stufe == "rot" else gui_stil.TEXT,
                                      symbol="ampel_" + stufe, fokus=1 if stufe == "rot" else 0)

    @staticmethod
    def _kurze_liste(namen, hoechstens=4):
        return ", ".join(namen[:hoechstens]) + (" …" if len(namen) > hoechstens else "")

    def sicherungen_abschluss(self, vorgang, ok, fehler, laeufe=None, was=None, angaben=None):
        """Schritt 224 (Nutzer 30.11.2026: „es fehlt mir ein Fenster nach ENDE der Wiederherstellung“): Meldung nach
        Rückgängig, Wiederherstellen und Löschen - gegliedert wie die Zusammenfassung am Laufende; bei Problemen
        orange/rot mit Hinweis aufs Protokoll. vorgang: "rueckgaengig", "wiederherstellen" oder "loeschen"."""
        A = lambda *p, **w: _si_text("abschluss", *p, **w)
        abschnitte = []
        if vorgang == "loeschen":
            abschnitte.append(("ergebnis", A(was or "geloescht_sicherungen", anzahl=ok)))
            if fehler:
                abschnitte.append(("ansehen", A("nicht_geloescht", anzahl=fehler)))
            abschnitte.append(("modus", A("papierkorb")))
        else:
            abschnitte.append(("ergebnis", A("zurueckgesetzt", fotos=A("fotos", anzahl=ok))))
            if laeufe:
                abschnitte.append(("modus", A("laeufe", anzahl=ft_zahlen.zahl(laeufe[0]),
                                              gesamt=ft_zahlen.zahl(laeufe[1]))))
            if fehler:
                # Schritt 235 (Code-Prüfung): nach Art getrennt - KI-Protokolle und blockierte Läufe sind keine Fotos
                teile = getattr(fb, "LETZTE_FEHLER", None) or {}
                if sum(teile.get(k, 0) for k in ("fotos", "protokoll", "laeufe")) != fehler:
                    teile = {"fotos": fehler}
                if teile.get("fotos"):
                    abschnitte.append(("ansehen", A("nicht", anzahl=teile["fotos"])))
                if teile.get("protokoll"):
                    abschnitte.append(("ansehen", A("protokoll_nicht", anzahl=teile["protokoll"])))
                if teile.get("laeufe"):
                    abschnitte.append(("ansehen", A("laeufe_blockiert", anzahl=teile["laeufe"])))
                if laeufe:
                    abschnitte.append(("modus", A("bleibt")))
            if ok:
                abschnitte.append(("sicherung", A("tipp")))
                # Schritt 392 (Nutzertest 16.12.2026: „In den Alben bleibt aber Dezember 2026 stehen?“)
                teile = []
                if (angaben or {}).get("alben"):
                    teile.append(A("angaben_alben", anzahl=len(angaben["alben"]), liste=self._kurze_liste(
                        [ft_alben.album_anzeige_lang(k) for k in angaben["alben"]])))
                if (angaben or {}).get("tags"):
                    teile.append(A("angaben_tags", liste=self._kurze_liste(angaben["tags"])))
                if (angaben or {}).get("orte"):                  # Schritt 441: nur ein Ort - das „!“ kam ohne Erklärung
                    teile.append(A("angaben_ort", liste=self._kurze_liste(angaben["orte"], 2)))
                if teile:
                    abschnitte.append(("tipp", A("angaben", angaben=" · ".join(teile))
                                       + (" " + A("angaben_offen") if angaben.get("offen") else "")))
        kopf = A("kopf_fehler" if fehler else "kopf_ok", vorgang)
        self.letzter_abschluss = (kopf, abschnitte)                       # für Tests
        if getattr(self, "_abschluss_still", False):
            return None
        return gui_dialoge.waehle_knopf(
            self.root, "\n\n".join(t for _, t in abschnitte), [(ft_sprache.text("allgemein", "ok"), None)],
            kopf=kopf, kopf_farbe=gui_system.WARN_ROT if fehler else gui_system.OK_GRUEN,
            symbol="ampel_rot" if fehler else "ampel_gruen", fokus=0, abschnitte=abschnitte, primaer=0)

    def backup_ordner_oeffnen(self):
        sicherung = self._sicherungs_ordner()
        ziel = sicherung if sicherung else self._ordner()
        if ziel and os.path.isdir(ziel):
            gui_system.oeffne(ziel)
        else:
            messagebox.showwarning(gui_einstellungen.TITEL, _si_text("ordner_fehlt", ordner=ziel or _si_text("nicht_eingestellt")))
