"""Fotiqueta: „Sicherungen“ (Läufe und Fotos zurückholen, löschen).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import foto_backups as fb              # Reiter "Sicherungen": Sicherungen auflisten, wiederherstellen, löschen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_sicherung                    # Herkunft der Läufe (Spalte „Art“, Schritt 161)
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


def _sicherungs_alter(eintrag):
    """Sortierschlüssel 'alt -> neu': Einmal-Sicherungen und *_original stammen aus der Zeit vor den Lauf-Sicherungen
    und zählen als älteste; Läufe sortieren über ihre Kennung (JJJJ-MM-TT_hh-mm-ss)."""
    lauf = eintrag.get("lauf") or ""
    if lauf in (fb.ALTE_SICHERUNG, fb.NEBEN_DEM_BILD):
        return (0, lauf)
    return (1, lauf)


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
        g = self.gruppe(seite, "Sicherungs-Einstellungen", 0, "voll")
        # Nutzer 27.11.2026: „Nie ohne Sicherung“ - kein Häkchen mehr, die Sicherung ist immer an. Schritt 158
        # (Prototyp): Hinweis und Sicherungsordner in EINER Zeile
        l = ttk.Label(g, text="🛡  Originale werden immer gesichert (je Lauf, samt KI-Protokoll)",
                      foreground=gui_stil.GRUEN)
        l.grid(row=0, column=0, columnspan=3, sticky="w", padx=(0, gui_stil.px(16)))
        gui_dialoge.Hinweis(l, "Vor jeder Änderung sichert Fotiqueta den bisherigen Stand der Fotos – mit Sicherungsordner je "
                               "Lauf in einem eigenen Ordner (ganzer Lauf rückgängig), ohne als „*_original“ neben dem "
                               "Foto (nur einzelne Fotos). Abschalten lässt sich das nicht.")
        g.columnconfigure(1, weight=0)
        g.columnconfigure(4, weight=1)
        self.feld(g, "SICHERUNG_ORDNER", 0, werte, spalte=1, beschriftung="Sicherungsordner:")
        g = self.gruppe(seite, "Gesicherte Läufe & einzelne Fotos verwalten", 1, "voll")
        self.baue_backup_reiter(g)

    # ---------- Reiter "Sicherungen" ----------
    def baue_backup_reiter(self, seite):
        seite.columnconfigure(0, weight=1)
        seite.rowconfigure(2, weight=1)                 # die Liste nimmt den ganzen freien Platz ein
        # Zeilenhöhe nach der Schrift richten - sonst schneidet Windows bei 125/150 % Skalierung "_", "g", "p" ab
        zeile_px = tkfont.nametofont("TkDefaultFont").metrics("linespace") + 6
        ttk.Style().configure("Sicherungen.Treeview", rowheight=zeile_px)
        # Schritt 158 (Prototyp): die lange Erklärung steht hinter „?“ am Ende der Filterzeile
        text = ("Vor jedem Schreiben sichert Fotiqueta den bisherigen Stand der Fotos – je Lauf in einem eigenen "
                "Ordner (Einstellungen oben). Ansicht „Läufe“: einen ganzen Lauf exakt rückgängig machen "
                "(Fotos und KI-Protokoll). Ansicht „Einzelne Fotos“: einzelne Fotos zurücksetzen. Nicht mehr "
                "benötigte Sicherungen lassen sich löschen (in den Papierkorb). Ein Klick markiert einen Eintrag "
                "oder hebt die Markierung wieder auf.")

        filter_zeile = ttk.Frame(seite)
        filter_zeile.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        ttk.Label(filter_zeile, text="Ansicht:").pack(side="left")
        self.backup_ansicht = tk.StringVar(value=gui_einstellungen.ANSICHT_LAEUFE)
        for wert in (gui_einstellungen.ANSICHT_LAEUFE, gui_einstellungen.ANSICHT_FOTOS):
            ttk.Radiobutton(filter_zeile, text=wert, value=wert, variable=self.backup_ansicht,
                            command=self.backup_ansicht_wechseln).pack(side="left", padx=(6, 0))
        ttk.Separator(filter_zeile, orient="vertical").pack(side="left", fill="y", padx=12)
        self.backup_nur_ordner = tk.BooleanVar(value=False)    # Standard: alle Sicherungen zeigen
        nur = ttk.Checkbutton(filter_zeile, text="Nur Fotos aus dem gewählten Bilderordner",
                              variable=self.backup_nur_ordner, command=self.backups_aktualisieren)
        nur.pack(side="left")
        gui_dialoge.Hinweis(nur, "Aus: alle Sicherungen im Sicherungsordner anzeigen - auch von anderen Ordnern und Laufwerken.")
        self.backup_anzeige_label = ttk.Label(filter_zeile, text="Anzeigen:")
        self.backup_anzeige_label.pack(side="left", padx=(16, 4))
        self.backup_anzeige = tk.StringVar(value=gui_einstellungen.ANZEIGE_ALLE)
        self.backup_anzeige_box = ttk.Combobox(filter_zeile, textvariable=self.backup_anzeige, state="readonly",
                                               width=24, values=[gui_einstellungen.ANZEIGE_ALLE, gui_einstellungen.ANZEIGE_MIT_FOTO, gui_einstellungen.ANZEIGE_OHNE_FOTO])
        self.backup_anzeige_box.pack(side="left")
        self.backup_anzeige_box.bind("<<ComboboxSelected>>", lambda e: self.backups_aktualisieren())
        gui_stil.frage(filter_zeile, text).pack(side="left", padx=(gui_stil.px(12), 0))
        gui_dialoge.Hinweis(self.backup_anzeige_box, "„Nur ohne Foto“ zeigt verwaiste Sicherungen - das Foto wurde gelöscht, "
                                         "verschoben oder umbenannt. Mit „Alle markieren“ und „Markierte löschen“ "
                                         "lassen sie sich entfernen.")
        self.backup_info = ttk.Label(seite, text="", foreground="#1A3358")
        self.backup_info.grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))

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
            b.tag_configure("fehlt", foreground="#a15c00")
            b.tag_configure("unbekannt", foreground="#777777")
            b.tag_configure("zurueck", foreground="#777777")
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
            ("original", "Foto", 430, True, ""), ("lauf", "Gesichert in", 180, False, "Lauf vom 30.12.2026 20:00"),
            ("groesse", "Größe", 80, False, "888,8 MB"),
            ("status", "Status", 210, False, max((fb.STATUS_DA, fb.STATUS_FEHLT, fb.STATUS_UNBEKANNT), key=len))))
        self.lauf_rahmen, self.lauf_baum = baum((
            ("lauf", "Lauf vom", 130, False, "30.12.2026 20:00"),
            ("art", "Art", 120, False, max((ft_sicherung.ART_TAGGEN, ft_sicherung.ART_NEU_TAGGEN,
                                             ft_sicherung.ART_GESICHTER, ft_sicherung.ART_TAGEDITOR,
                                             ft_sicherung.ART_TIERE), key=len)),
            ("ordner", "Bilderordner", 380, True, ""),
            ("fotos", "Fotos", 60, False, "888888"), ("groesse", "Größe", 80, False, "888,8 MB"),
            ("status", "Status", 250, False, max((gui_stil.LAUF_STATUS_UNVOLLSTAENDIG, "zurückgenommen am 30.12.2026 20:00"),
                                                 key=len))))
        self.backup_eintraege, self.lauf_eintraege = {}, {}

        def leiste(knoepfe, baum):
            rahmen = ttk.Frame(seite)
            for beschriftung, befehl, hilfe in knoepfe:
                # Schritt 158 (Prototyp): Hauptaktion blau, Löschen rot
                stil = ("Primaer.TButton" if beschriftung in ("Markierte Läufe rückgängig machen", "Markierte wiederherstellen")
                        else "Gefahr.TButton" if "löschen" in beschriftung else "TButton")
                k = ttk.Button(rahmen, text=beschriftung, command=befehl, style=stil)
                if beschriftung == gui_stil.MARKIEREN_TEXT:   # Text wechselt zu "Auswahl aufheben" - Breite fest, nichts springt
                    k.configure(width=max(len(gui_stil.MARKIEREN_TEXT), len(gui_stil.AUFHEBEN_TEXT)))
                    self.markier_knoepfe[str(baum)] = k
                    baum.bind("<<TreeviewSelect>>", lambda e, b=baum: self.markier_text_aktualisieren(b), add="+")
                k.pack(side="left", padx=(0, 8))
                gui_dialoge.Hinweis(k, hilfe)
                self.backup_knoepfe.append(k)
            return rahmen

        self.backup_knoepfe, self.markier_knoepfe = [], {}
        self.foto_leiste = leiste((
            ("Markierte wiederherstellen", self.backups_wiederherstellen,
             "Kopiert die Sicherung über das Foto. Die Sicherung bleibt erhalten."),
            ("Markierte löschen", self.backups_loeschen, "Verschiebt die markierten Sicherungen in den Papierkorb."),
            (gui_stil.MARKIEREN_TEXT, lambda: self.alle_markieren_umschalten(self.backup_baum),
             "Alle angezeigten Sicherungen auswählen (Strg+A) - nochmals drücken hebt die Auswahl wieder auf."),
            ("Liste aktualisieren", self.backups_aktualisieren, "Sicherungen neu einlesen."),
            ("Sicherungsordner öffnen", self.backup_ordner_oeffnen, "Öffnet den Sicherungsordner im Explorer.")),
            self.backup_baum)
        self.lauf_leiste = leiste((
            ("Markierte Läufe rückgängig machen", self.laeufe_rueckgaengig,
             "Setzt die Fotos der markierten Läufe auf den Stand VOR dem Lauf zurück - samt KI-Protokoll."),
            ("Markierte Läufe löschen", self.laeufe_loeschen,
             "Verschiebt die Sicherungen der markierten Läufe in den Papierkorb."),
            (gui_stil.MARKIEREN_TEXT, lambda: self.alle_markieren_umschalten(self.lauf_baum),
             "Alle Läufe auswählen (Strg+A) - nochmals drücken hebt die Auswahl wieder auf."),
            ("Liste aktualisieren", self.backups_aktualisieren, "Läufe neu einlesen."),
            ("Sicherungsordner öffnen", self.backup_ordner_oeffnen, "Öffnet den Sicherungsordner im Explorer.")),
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
                status, tag = f"zurückgenommen am {fb.lauf_zeit_text(l['zurueckgenommen'].replace(' ', '_').replace(':', '-'))}", ("zurueck",)
            elif l["laeuft"]:
                status, tag = gui_stil.LAUF_STATUS_UNVOLLSTAENDIG, ()
            else:
                status, tag = "rückgängig möglich", ()
            if l["fehlen"]:
                status += f" | {ft_zahlen.zahl(l['fehlen'])} Foto(s) fehlen"
                tag = tag or ("fehlt",)
            iid = self.lauf_baum.insert("", "end", tags=tag, values=(
                fb.lauf_zeit_text(l["id"]), l["art"], l["kopf"].get("bild_ordner", ""), ft_zahlen.zahl(l["anzahl"]),
                fb.groesse_text(l["groesse"]), status))
            self.lauf_eintraege[iid] = l
        alte = len([e for e in fb.liste(sicherung, bild if os.path.isdir(bild or "") else None, nur)
                    if e["lauf"] == fb.ALTE_SICHERUNG]) if sicherung and os.path.isdir(sicherung) else 0
        if not sicherung:
            text = "Kein Sicherungsordner eingestellt - Läufe werden nur mit Sicherungsordner einzeln gesichert."
        elif not os.path.isdir(sicherung):
            text = f"Sicherungsordner gibt es noch nicht: {sicherung}"
        else:
            text = (f"{gui_texte.laeufe_text(len(laeufe))}, {fb.groesse_text(sum(l['groesse'] for l in laeufe))} - "
                    f"im Sicherungsordner {sicherung}")
            if alte:
                text += f"   |   dazu {ft_zahlen.zahl(alte)} Einmal-Sicherung(en) aus älteren Versionen (Ansicht „Einzelne Fotos“)"
        self.backup_info.configure(text=text)
        if not nur:
            self.setze_nav_zahl("sicherungen", self.sicherungen_offen(laeufe))
        return laeufe

    @staticmethod
    def sicherungen_offen(laeufe):
        """Schritt 158: Zahl-Schild „Sicherungen“ in der Seitenleiste = Läufe, die sich noch rückgängig machen lassen."""
        return sum(1 for l in laeufe if not l.get("zurueckgenommen") and not l.get("laeuft"))

    def sicherungen_zahl_zeigen(self):
        """Zahl-Schild beim Start im Hintergrund ermitteln (das Einlesen kann bei vielen Läufen dauern)."""
        import threading
        sicherung = self._sicherungs_ordner()
        if not sicherung or not os.path.isdir(sicherung):
            self.setze_nav_zahl("sicherungen", 0)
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
                    self.setze_nav_zahl("sicherungen", ergebnis["n"])
                except tk.TclError:
                    pass
        threading.Thread(target=arbeit, daemon=True).start()
        self.root.after(200, abholen)

    def _markierte_laeufe(self):
        return [self.lauf_eintraege[i] for i in self.lauf_baum.selection() if i in self.lauf_eintraege]

    def laeufe_rueckgaengig(self):
        if self.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
            return
        markiert = [l for l in self._markierte_laeufe() if not l["zurueckgenommen"]]
        if not markiert:
            messagebox.showinfo(gui_einstellungen.TITEL, "Bitte zuerst einen oder mehrere Läufe markieren, die noch nicht "
                                       "zurückgenommen sind.")
            return
        sicherung = self._sicherungs_ordner()
        ids = {l["id"] for l in markiert}
        fehlend = sorted({s for l in markiert for s in fb.spaetere_laeufe_mit_denselben_fotos(sicherung, l["id"])
                          if s not in ids})
        if fehlend:
            messagebox.showinfo(gui_einstellungen.TITEL, "Neuere Läufe haben dieselben Fotos danach noch einmal geändert. Bitte diese "
                                       "zuerst zurücknehmen (oder mit markieren):\n\n" +
                                "\n".join(fb.lauf_zeit_text(s) for s in fehlend))
            return
        namen = "\n".join(f"  • {fb.lauf_zeit_text(l['id'])}  ({l['anzahl']} Fotos)" for l in markiert)
        if not messagebox.askyesno(gui_einstellungen.TITEL, f"{gui_texte.laeufe_text(len(markiert))} rückgängig machen?\n\n{namen}\n\n"
                                          f"{gui_texte.fotos_text_fuer_laeufe(markiert)} erhalten den Stand VOR dem Lauf "
                                          "zurück, das KI-Protokoll "
                                          "ebenso. Änderungen, die seitdem an diesen Fotos gemacht wurden (z. B. in "
                                          "digiKam), gehen dabei verloren. Die Sicherungen bleiben erhalten.",
                                   icon="warning"):
            return
        self._starte_aufgabe(lambda: fb.laeufe_zuruecknehmen(sicherung, sorted(ids)),
                             "Sicherungen: Läufe rückgängig machen", nach_ende=self.backups_aktualisieren)

    def laeufe_loeschen(self):
        if self.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
            return
        markiert = self._markierte_laeufe()
        if not markiert:
            messagebox.showinfo(gui_einstellungen.TITEL, "Bitte zuerst einen oder mehrere Läufe markieren.")
            return
        sicherung = self._sicherungs_ordner()
        originale = sum(fb.enthaelt_originale(sicherung, l["id"]) for l in markiert if not l["zurueckgenommen"])
        warnung = (f"\n\nACHTUNG: Für {originale} Foto(s) ist das die älteste Sicherung - also das Original vor dem "
                   "ersten Taggen. Danach lassen sich diese Fotos nicht mehr auf den Ursprungszustand zurücksetzen."
                   if originale else "")
        groesse = fb.groesse_text(sum(l["groesse"] for l in markiert))
        if not messagebox.askyesno(gui_einstellungen.TITEL, f"Sicherungen von {gui_texte.laeufe_text(len(markiert), dativ=True)} ({groesse}) löschen?\n\n"
                                          "Sie werden in den Windows-Papierkorb verschoben. Diese Läufe lassen sich "
                                          "danach nicht mehr rückgängig machen. Die Fotos selbst bleiben unverändert."
                                          + warnung, icon="warning"):
            return
        ids = [l["id"] for l in markiert]
        ergebnis = {}

        def arbeit():
            ergebnis["wert"] = fb.laeufe_loeschen(sicherung, ids)

        def danach():
            self.backups_aktualisieren()
            if ergebnis.get("wert", (0, 0, False))[2] and messagebox.askyesno(
                    gui_einstellungen.TITEL, "Der Papierkorb ist hier nicht möglich (z. B. Netzlaufwerk).\n\nDie Sicherungen dieser "
                           "Läufe ENDGÜLTIG löschen? Das lässt sich nicht rückgängig machen.", icon="warning"):
                self._starte_aufgabe(lambda: fb.laeufe_loeschen(sicherung, ids, endgueltig=True),
                                     "Sicherungen: Endgültig löschen", nach_ende=self.backups_aktualisieren)
        self._starte_aufgabe(arbeit, "Sicherungen: Läufe löschen", nach_ende=danach)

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
            gesichert = ("Einmal-Sicherung (alt)" if e["lauf"] == fb.ALTE_SICHERUNG
                         else "*_original neben dem Bild" if e["lauf"] == fb.NEBEN_DEM_BILD
                         else f"Lauf vom {fb.lauf_zeit_text(e['lauf'])}")
            iid = self.backup_baum.insert("", "end", tags=tag, values=(
                e["original"] or e["sicherung"], gesichert, fb.groesse_text(e["groesse"]), e["status"]))
            self.backup_eintraege[iid] = e
        gesamt = sum(e["groesse"] for e in eintraege)
        wo = (f"im Sicherungsordner {sicherung}" if sicherung
              else "als „*_original“ neben den Bildern (kein Sicherungsordner eingestellt)")
        if sicherung and not os.path.isdir(sicherung):
            self.backup_info.configure(text=f"Sicherungsordner gibt es noch nicht: {sicherung}")
        else:
            text = f"{ft_zahlen.zahl(len(eintraege))} Sicherung(en) angezeigt, {fb.groesse_text(gesamt)} - {wo}"
            if ohne_foto and anzeige != gui_einstellungen.ANZEIGE_OHNE_FOTO:
                text += f"   |   davon ohne Foto: {ohne_foto}"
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
            messagebox.showinfo(gui_einstellungen.TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
            return
        markiert = self._markierte_backups()
        if not markiert:
            messagebox.showinfo(gui_einstellungen.TITEL, "Bitte zuerst Sicherungen in der Liste markieren (Strg+A = alle).")
            return
        moeglich = [e for e in markiert if e["status"] == fb.STATUS_DA]
        ohne = len(markiert) - len(moeglich)
        if not moeglich:
            messagebox.showinfo(gui_einstellungen.TITEL, "Für die markierten Sicherungen gibt es kein Foto mehr am ursprünglichen Ort "
                                       "(umbenannt, verschoben oder gelöscht) - nichts wiederherzustellen.")
            return
        zusatz = (f"\n\n{ohne} markierte Sicherung(en) werden übersprungen: Das Foto liegt nicht mehr am "
                  f"ursprünglichen Ort." if ohne else "")
        mehrfach = mehrfach_gesicherte_fotos(moeglich)
        if mehrfach:
            wahl = gui_dialoge.waehle_knopf(
                self.root, f"Für {mehrfach} Foto(s) sind mehrere Sicherungen markiert (aus verschiedenen Läufen). "
                           "Welcher Stand soll zurückkommen?\n\n"
                           "Älteste Sicherung: Stand vor dem ersten Lauf – meist das Original.\n"
                           "Neueste Sicherung: Stand vor dem letzten Lauf.",
                [("Älteste Sicherung", "alt"), ("Neueste Sicherung", "neu"), ("Abbrechen", None)])
            if wahl is None:
                return
            moeglich = eine_sicherung_je_foto(moeglich, aelteste=(wahl == "alt"))
        if not messagebox.askyesno(gui_einstellungen.TITEL, f"{ft_zahlen.zahl(len(moeglich))} Foto(s) aus der Sicherung wiederherstellen?\n\n"
                                          "Die Fotos erhalten den Stand aus der markierten Sicherung zurück (Spalte "
                                          "„Gesichert in“: Stand vor diesem Lauf). Alle danach geschriebenen Tags und "
                                          "Beschreibungen (auch aus digiKam) gehen in diesen Dateien verloren. Die "
                                          "Sicherungen selbst bleiben erhalten." + zusatz, icon="warning"):
            return
        self._starte_aufgabe(lambda: fb.wiederherstellen(moeglich), "Sicherungen: Wiederherstellen",
                             nach_ende=self.backups_aktualisieren)

    def backups_loeschen(self):
        if self.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
            return
        markiert = self._markierte_backups()
        if not markiert:
            messagebox.showinfo(gui_einstellungen.TITEL, "Bitte zuerst Sicherungen in der Liste markieren (Strg+A = alle).")
            return
        groesse = fb.groesse_text(sum(e["groesse"] for e in markiert))
        if not messagebox.askyesno(gui_einstellungen.TITEL, f"{ft_zahlen.zahl(len(markiert))} Sicherung(en) ({groesse}) löschen?\n\n"
                                          "Sie werden in den Windows-Papierkorb verschoben. Danach lassen sich diese "
                                          "Fotos nicht mehr über Fotiqueta auf den Stand vor dem Taggen "
                                          "zurücksetzen. Die Fotos selbst bleiben unverändert.", icon="warning"):
            return
        sicherung = self._sicherungs_ordner()
        ergebnis = {}

        def arbeit():
            ergebnis["wert"] = fb.loeschen(markiert, sicherung)

        def danach():
            self.backups_aktualisieren()
            if ergebnis.get("wert", (0, 0, False))[2]:
                rest = [e for e in markiert if os.path.isfile(e["sicherung"])]
                if rest and messagebox.askyesno(
                        gui_einstellungen.TITEL, f"Der Papierkorb ist hier nicht möglich (z. B. Netzlaufwerk).\n\n{ft_zahlen.zahl(len(rest))} "
                               "Sicherung(en) ENDGÜLTIG löschen? Das lässt sich nicht rückgängig machen.",
                        icon="warning"):
                    self._starte_aufgabe(lambda: fb.loeschen(rest, sicherung, endgueltig=True),
                                         "Sicherungen: Endgültig löschen", nach_ende=self.backups_aktualisieren)
        self._starte_aufgabe(arbeit, "Sicherungen: Löschen", nach_ende=danach)

    def backup_ordner_oeffnen(self):
        sicherung = self._sicherungs_ordner()
        ziel = sicherung if sicherung else self._ordner()
        if ziel and os.path.isdir(ziel):
            gui_system.oeffne(ziel)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, f"Den Ordner gibt es (noch) nicht: {ziel or '(nicht eingestellt)'}")
