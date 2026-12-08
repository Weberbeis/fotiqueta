"""Fotiqueta: Reiter „Ordner bereinigen“ (Dateinamen, Ordnerstruktur, alte Berichte).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_nacharbeiten                 # Schritt 205: Stand für Schritt 2 (Fenster „Nacharbeiten“)
import ft_sprache                      # Schritt 217: Anzeigetexte aus sprachen\<kürzel>\seite_bereinigen.json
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
import gui_problemfotos
import gui_nacharbeiten
import gui_stil


def _sb_text(*pfad, **werte):
    """Schritt 217 (Regel 8): Texte der Seite „Ordner bereinigen“ ({videos} = Name des Video-Unterordners)."""
    werte.setdefault("videos", db.VIDEO_ORDNER)
    return ft_sprache.text("seite_bereinigen", *pfad, **werte)


def _sb_knopf(schl):
    """(Beschriftung, Hinweis) eines Knopfs der Seite."""
    return _sb_text("knoepfe", schl, "text"), _sb_text("knoepfe", schl, "hinweis", ordner=db.PROTOKOLL_WURZEL)


class SeiteBereinigen:
    """Reiter „Ordner bereinigen“ (Dateinamen, Ordnerstruktur, alte Berichte) - Teil des Hauptfensters (App erbt davon)."""

    # ---------- Seite „Ordner bereinigen“ (3c, Prototyp: Schritte 1-3 + Rückgängig & Aufräumen) ----------
    def baue_seite_bereinigen(self, seite):
        """Schritt 158: nummerierte Schritte wie im Prototyp - 1 Dateinamen bereinigen, 2 Übrig gebliebene ansehen,
        3 Ordnerstruktur bauen; darunter „Rückgängig & Aufräumen“. Lange Erklärungen hinter „?“. Funktionen unverändert."""
        S = gui_stil

        def leiste(eltern, knoepfe, zeile):
            r = ttk.Frame(eltern)
            r.grid(row=zeile, column=0, sticky="w", pady=(S.px(6), 0))
            erg = []
            for beschriftung, befehl, hilfe, stil in knoepfe:
                k = ttk.Button(r, text=beschriftung, command=befehl, style=stil)
                k.pack(side="left", padx=(0, 8))
                gui_dialoge.Hinweis(k, hilfe)
                erg.append(k)
            return r, erg

        # --- 1 Dateinamen bereinigen
        i = self.schritt_karte(seite, 0, 1, _sb_text("schritt1", "titel"), _sb_text("schritt1", "hilfe"), _sb_text("schritt1", "text"))
        # Schritt 141: reine Kameranamen nach Aufnahmedatum umbenennen, Standard aus
        self.nach_datum = tk.BooleanVar(value=False)
        nd = ttk.Checkbutton(i, variable=self.nach_datum, text=_sb_text("nach_datum", "text"))
        nd.grid(row=0, column=0, sticky="w")
        gui_dialoge.Hinweis(nd, _sb_text("nach_datum", "hinweis"))
        # Schritt 102, Umbau-Schritt 4 (Nutzer 27.11.2026): Videos in einen Unterordner „Videos“ NEBEN ihren Fotos
        # (vorher gesammelt oben im Bilderordner - entfällt), Standard aus
        self.videos_verschieben = tk.BooleanVar(value=False)
        v = ttk.Checkbutton(i, variable=self.videos_verschieben, text=_sb_text("videos_verschieben", "text"))
        v.grid(row=1, column=0, sticky="w")
        gui_dialoge.Hinweis(v, _sb_text("videos_verschieben", "hinweis"))
        _, k1 = leiste(i, (
            (_sb_knopf("plan")[0], self.dateinamen_plan, _sb_knopf("plan")[1], "Primaer.TButton"),
            (_sb_knopf("plan_oeffnen")[0], self.dateinamen_plan_oeffnen, _sb_knopf("plan_oeffnen")[1], "TButton"),
            (_sb_knopf("ausfuehren")[0], self.dateinamen_umbenennen, _sb_knopf("ausfuehren")[1], "TButton")), 2)

        # --- 2 Übrig gebliebene ansehen
        i = self.schritt_karte(seite, 1, 2, _sb_text("schritt2", "titel"), _sb_text("schritt2", "hilfe"), _sb_text("schritt2", "text"))
        self.uebrig_schild = tk.Label(i, text="", font=(S.SCHRIFT, 9), padx=S.px(10), pady=S.px(6), anchor="w",
                                      justify="left", cursor="hand2")
        self.uebrig_schild.grid(row=0, column=0, sticky="ew")
        self.uebrig_schild.bind("<Button-1>", lambda e: self.nacharbeiten_oeffnen())
        _, k2 = leiste(i, ((_sb_knopf("nacharbeiten")[0], self.nacharbeiten_oeffnen, _sb_knopf("nacharbeiten")[1],
                            "Primaer.TButton"),
                           (_sb_knopf("liste")[0], self.uebrig_oeffnen, _sb_knopf("liste")[1], "TButton")), 1)

        # --- 3 Ordnerstruktur bauen (Schritt 142, bewusst getrennt vom Umbenennen)
        i = self.schritt_karte(seite, 2, 3, _sb_text("schritt3", "titel"), _sb_text("schritt3", "hilfe"), _sb_text("schritt3", "text"))
        # Schritt 260 (Nutzer 05.12.2026): Aufbau der Struktur - JJJJ, JJJJ\MM (Vorgabe, wie bisher) oder JJJJ\MM\TT
        az = ttk.Frame(i)
        az.grid(row=0, column=0, sticky="w")
        ttk.Label(az, text=_sb_text("aufbau_label")).pack(side="left", padx=(0, S.px(10)))
        self.einsortier_tiefe = tk.StringVar(value="monat")
        for wert in db.EINSORTIEREN_TIEFEN:
            rb = ttk.Radiobutton(az, text=_sb_text("aufbau", wert, "text"), value=wert, variable=self.einsortier_tiefe)
            rb.pack(side="left", padx=(0, S.px(14)))
            gui_dialoge.Hinweis(rb, _sb_text("aufbau", wert, "hinweis"))
        # Umbau-Schritt 4 (Prototyp): Auswahl für die übrigen Videos
        vz = ttk.Frame(i)
        vz.grid(row=1, column=0, sticky="w", pady=(S.px(2), 0))
        ttk.Label(vz, text=_sb_text("videos_label")).pack(side="left", padx=(0, S.px(10)))
        self.videos_einsortieren = tk.BooleanVar(value=True)
        for text, wert, hilfe in ((_sb_text("videos_monat", "text"), True, _sb_text("videos_monat", "hinweis")),
                                  (_sb_text("videos_nicht", "text"), False, _sb_text("videos_nicht", "hinweis"))):
            rb = ttk.Radiobutton(vz, text=text, value=wert, variable=self.videos_einsortieren)
            rb.pack(side="left", padx=(0, S.px(14)))
            gui_dialoge.Hinweis(rb, hilfe)
        _, k3 = leiste(i, (
            (_sb_knopf("struktur_plan")[0], self.einsortieren_plan, _sb_knopf("struktur_plan")[1], "Primaer.TButton"),
            # Schritt 263: gleicher Plan wie in Schritt 1 (Umbenennungsplan.csv) - die Meldung verweist auf „Plan öffnen“
            (_sb_knopf("plan_oeffnen")[0], self.dateinamen_plan_oeffnen, _sb_knopf("plan_oeffnen")[1], "TButton"),
            (_sb_knopf("struktur")[0], self.einsortieren_ausfuehren, _sb_knopf("struktur")[1], "TButton")), 2)

        # --- Rückgängig & Aufräumen (ohne Nummer)
        i = self.schritt_karte(seite, 3, None, _sb_text("aufraeumen_titel"))
        _, k4 = leiste(i, (
            (_sb_knopf("rueckgaengig")[0], self.dateinamen_rueckgaengig, _sb_knopf("rueckgaengig")[1], "TButton"),
            (_sb_knopf("protokolle")[0], self.dateinamen_protokolle_oeffnen, _sb_knopf("protokolle")[1], "TButton"),
            (_sb_knopf("berichte")[0], self.berichte_aufraeumen, _sb_knopf("berichte")[1], "TButton")), 0)
        # Schritt 56: alte CSV-Berichte von Fotiqueta mit "_" vorne, damit sie im Explorer vor den Fotos stehen
        self.berichte_voranstellen = tk.BooleanVar(value=True)
        h = ttk.Checkbutton(i, variable=self.berichte_voranstellen, text=_sb_text("voranstellen", "text"))
        h.grid(row=1, column=0, sticky="w", pady=(S.px(6), 0))
        gui_dialoge.Hinweis(h, _sb_text("voranstellen", "hinweis"))
        # Reihenfolge der Liste wie bisher (Tests, Sperren während eines Vorgangs)
        self.dateinamen_knoepfe = k1 + k4[:2] + k3
        self.nacharbeiten_knopf, self.uebrig_knopf = k2[0], k2[1]
        self.berichte_knoepfe = [k4[2]]
        self.uebrig_zeigen()

    def _ablage_ohne_anlegen(self):
        ordner = self._ordner()
        return db.ablage(ordner, anlegen=False) if ordner and os.path.isdir(ordner) else None

    def uebrig_stand(self):
        """(offen, {Gruppe: Anzahl}) aus Konfliktkopien.csv + Nicht_umbenannt.csv des Bilderordners - nur noch
        vorhandene, nicht abgehakte Dateien (Schritt 205, ft_nacharbeiten.stand); None = noch keine Liste."""
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            return None
        try:
            st = ft_nacharbeiten.stand(ordner)
        except Exception:
            return None
        return None if st is None else (st["offen"], st["gruppen"])

    def uebrig_zeigen(self):
        """Schritt 2: Stand der übrig gebliebenen Dateien (orange = etwas zu tun, grün = nichts übrig, grau = noch keine
        Liste)."""
        S = gui_stil
        if not hasattr(self, "uebrig_schild"):
            return
        st = self.uebrig_stand()
        z = ft_zahlen.zahl
        if st is None:
            text, fg, bg = _sb_text("uebrig", "keine_liste"), S.GRAU, S.KPI_GRUND
        elif not st[0]:
            text, fg, bg = _sb_text("uebrig", "nichts"), S.GRUEN, S.GRUEN_HELL
        else:
            # Schritt 205: Gruppen in fester Reihenfolge, Namen aus der Sprachdatei; Klick öffnet „Nacharbeiten“
            teile = " · ".join(_sb_text("uebrig", "teil", gruppe=gui_nacharbeiten.nt_paar("gruppen", g)[1] or g, anzahl=z(st[1][g]))
                               for g in ft_nacharbeiten.GRUPPEN if st[1].get(g))
            text = _sb_text("uebrig", "offen", anzahl=st[0], teile=teile)
            fg, bg = S.WARN, S.WARN_HELL
        self.uebrig_schild.configure(text=text, fg=fg, bg=bg)

    def uebrig_oeffnen(self):
        ablage = self._ablage_ohne_anlegen()
        pfad = os.path.join(ablage, "Nicht_umbenannt.csv") if ablage else None
        if pfad and os.path.isfile(pfad):
            gui_system.oeffne(pfad)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("keine_liste"))

    def nacharbeiten_oeffnen(self):
        """Fenster „Nacharbeiten“ (Schritt 205) für den Bilderordner; ist es schon offen, nach vorne holen und neu
        einlesen."""
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("kein_bilderordner", ordner=ordner or _sb_text("nicht_eingestellt")))
            return None
        if self.uebrig_stand() is None:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("nichts_nachzuarbeiten"))
            return None
        f = getattr(self, "nacharbeiten_fenster", None)
        try:
            if f and f.fenster.winfo_exists():
                f.neu_laden(ordner)
                f.fenster.deiconify()
                f.fenster.lift()
                f.fenster.focus_set()
                return f
        except tk.TclError:
            pass
        self.nacharbeiten_fenster = gui_nacharbeiten.NacharbeitenFenster(self, ordner)
        return self.nacharbeiten_fenster

    def setze_dateinamen_knoepfe(self, zustand):
        """Knöpfe der Reiter "Dateinamen" und "Sicherungen" - gesperrt, solange ein Vorgang läuft."""
        for k in (getattr(self, "dateinamen_knoepfe", []) + getattr(self, "berichte_knoepfe", [])
                  + getattr(self, "backup_knoepfe", [])):
            k.configure(state=zustand)

    def _dateinamen_ordner(self):
        if self.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("vorgang_laeuft"))
            return None
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(gui_einstellungen.TITEL, _sb_text("ordner_fehlt", ordner=ordner or _sb_text("leer")))
            return None
        if hasattr(self, "berichte_voranstellen"):
            db.BERICHTE_VORANSTELLEN = bool(self.berichte_voranstellen.get())
        if hasattr(self, "videos_verschieben"):
            db.VIDEOS_VERSCHIEBEN = bool(self.videos_verschieben.get())          # Schritt 102
        if hasattr(self, "nach_datum"):
            db.NACH_DATUM_UMBENENNEN = bool(self.nach_datum.get())              # Schritt 141
        if hasattr(self, "videos_einsortieren"):
            db.EINSORTIEREN_VIDEOS = bool(self.videos_einsortieren.get())       # Umbau-Schritt 4
        if hasattr(self, "einsortier_tiefe"):
            tiefe = self.einsortier_tiefe.get()                                # Schritt 260
            db.EINSORTIEREN_TIEFE = tiefe if tiefe in db.EINSORTIEREN_TIEFEN else "monat"
        return ordner

    # ---------- Schritt 142: Ordnerstruktur bauen
    def einsortieren_plan(self):
        ordner = self._dateinamen_ordner()
        if ordner:
            self._starte_aufgabe(lambda: db.erstelle_einsortier_plan(ordner), _sb_text("aufgabe", "struktur_plan"),
                                 nach_ende=lambda: self._einsortieren_meldung(ordner, fragen=False))

    def einsortieren_ausfuehren(self):
        ordner = self._dateinamen_ordner()
        if ordner:
            self._starte_aufgabe(lambda: db.erstelle_einsortier_plan(ordner), _sb_text("aufgabe", "struktur_plan"),
                                 nach_ende=lambda: self._einsortieren_meldung(ordner, fragen=True))

    def _einsortieren_meldung(self, ordner, fragen):
        try:
            plan = db.lies(db.plan_datei(ordner))
        except Exception:
            plan = []
        if not plan:
            messagebox.showinfo(gui_einstellungen.TITEL, self._nichts_einzusortieren_text(ordner))
            return
        z = ft_zahlen.zahl
        jahre = sorted({os.path.normpath(p["Neu"]).split(os.sep)[0] for p in plan})     # JJJJ\MM[\Videos]\Datei
        text = _sb_text("einsortieren_text", anzahl=len(plan), jahre=", ".join(jahre[:8]) + (" …" if len(jahre) > 8 else ""),
                        aufbau=db.aufbau_text())
        # Schritt 269 (Code-Prüfung): ein Wechsel der Ordnertiefe ordnet vorhandene Datumsordner um - die Rückfrage
        # sagt, wie viele Dateien das betrifft (vorher nur „N Dateien werden verschoben“)
        umgeordnet = sum(1 for p in plan if os.sep in os.path.normpath(p["Alt"]))
        if umgeordnet == len(plan):                     # Nutzer 05.12.2026: nicht „142 … Davon 142 …“
            text += _sb_text("struktur_umgeordnet_alle")
        elif umgeordnet:
            text += _sb_text("struktur_umgeordnet", anzahl=umgeordnet)
        if not fragen:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("struktur_erstellt", text=text))
            return
        hinweis = gui_texte.gesichter_hinweis_umbenennen(ordner, plan, verschieben=True).strip()
        if self._bereinigen_frage("struktur", ordner, [("info", text.strip()), ("ansehen", hinweis)]):
            self._starte_aufgabe(lambda: db.los(ordner), _sb_text("aufgabe", "struktur"))

    @staticmethod
    def _nichts_einzusortieren_text(ordner):
        """Schritt 263: leerer Struktur-Plan - Grund nennen (lose Dateien ohne Aufnahmedatum bzw. Fotos nur in
        Unterordnern, die „Ordnerstruktur bauen“ nie anfasst)."""
        try:
            # Schritt 269 (Code-Prüfung): beim Erstellen des Plans im Hintergrund schon ermittelt - sonst lief der Gang
            # durch alle Unterordner hier im Oberflächen-Thread (Fenster „Keine Rückmeldung“ bei großen Bibliotheken)
            vorab = db.LETZTE_EINSORTIER_STAND
            if vorab and os.path.normcase(vorab[0]) == os.path.normcase(os.path.abspath(ordner)):
                stand = vorab[1]
            else:
                stand = db.einsortier_stand(ordner)
        except Exception:
            stand = {"lose": 0, "unterordner": 0, "datumsordner": 0, "ordner": ""}
        if stand["lose"]:
            text = _sb_text("nichts_einzusortieren", "lose", anzahl=stand["lose"])
        else:
            text = _sb_text("nichts_einzusortieren", "keine_losen")
        if stand.get("datumsordner"):                                          # Schritt 264
            text += "\n\n" + _sb_text("nichts_einzusortieren", "datumsordner", anzahl=stand["datumsordner"],
                                      aufbau=db.aufbau_text())
        if stand["unterordner"]:
            text += "\n\n" + _sb_text("nichts_einzusortieren", "unterordner", anzahl=stand["unterordner"],
                                      ordner=stand["ordner"])
        return text

    def _bereinigen_frage(self, art, ordner, teile):
        """Schritt 285 (Nutzer 07.12.2026): Rückfragen unter „Ordner bereinigen“ im Stil der Start-Rückfrage - Ordner
        gekürzt (voller Pfad beim Darüberfahren), Inhalt, Hinweise (leere fallen weg), „nichts wird überschrieben“ als
        grünes Schild, Knopf mit Namen statt „Ja“."""
        abschnitte = [("ordner", (_sb_text("fragen", "ordner", ordner=gui_texte.kurzer_pfad(ordner)), ordner))]
        abschnitte += [(a, t) for a, t in teile if t]
        sicher = (ft_sprache.eintrag("seite_bereinigen", "fragen", art) or {}).get("sicher")
        if sicher:
            abschnitte.append(("ok", _sb_text("fragen", art, "sicher")))
        return gui_dialoge.rueckfrage(self.root, _sb_text("fragen", art, "kopf"), abschnitte,
                                      _sb_text("fragen", art, "knopf"))

    def dateinamen_plan(self):
        ordner = self._dateinamen_ordner()
        if ordner:
            self._starte_aufgabe(lambda: db.erstelle_plan(ordner), _sb_text("aufgabe", "plan"),
                                 nach_ende=lambda: self._plan_meldung(ordner))

    def _plan_meldung(self, ordner):
        """Kurzes Ergebnis nach 'Plan erstellen' - auch wenn das Ausgabefenster klein ist."""
        try:
            plan = db.lies(db.plan_datei(ordner))
        except Exception:
            plan = []
        if plan:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("plan_erstellt", umfang=gui_texte.plan_umfang(plan)))
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("nichts_umzubenennen"))

    def dateinamen_umbenennen(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return

        def fragen():
            try:
                plan = db.lies(db.plan_datei(ordner))
            except Exception:
                plan = []
            if not plan:
                messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("nichts_umzubenennen"))
                return
            if self._bereinigen_frage("umbenennen", ordner, [("info", gui_texte.plan_umfang(plan).strip()),
                                                             ("ansehen", gui_texte.gesichter_hinweis_umbenennen(ordner, plan).strip())]):
                self._starte_aufgabe(lambda: db.los(ordner), _sb_text("aufgabe", "umbenennen"),
                                     nach_ende=lambda: self._videos_meldung(ordner))
        self._starte_aufgabe(lambda: db.erstelle_plan(ordner), _sb_text("aufgabe", "plan"), nach_ende=fragen)

    def _videos_meldung(self, ordner):
        """Schritt 104: Nach dem Umbenennen deutlich sagen, dass und wohin Videos verschoben wurden."""
        try:
            log = db.letztes_log(ordner)
            verschoben = [z for z in db.lies(log) if db.ist_verschoben(z)] if log else []
        except Exception:
            verschoben = []
        if not verschoben:
            return
        # Umbau-Schritt 4: je Ordner ein Unterordner „Videos“ - nur einer betroffen: diesen öffnen, sonst den Bilderordner
        ziele = sorted({os.path.dirname(os.path.normpath(os.path.join(z["Ordner"], z["Neu"]))) for z in verschoben})
        ziel = ziele[0] if len(ziele) == 1 else ordner
        wo = (_sb_text("videos_wo_einer", ziel=ziel) if len(ziele) == 1 else
              _sb_text("videos_wo_viele", anzahl=ft_zahlen.zahl(len(ziele))))
        if gui_dialoge.waehle_knopf(self.root, _sb_text("videos_meldung", anzahl=len(verschoben), wo=wo),
                        [(_sb_text("videos_ordner_oeffnen") if len(ziele) == 1 else _sb_text("bilderordner_oeffnen"), True),
                         (ft_sprache.text("allgemein", "ok"), False)],
                        kopf=_sb_text("videos_kopf"), kopf_farbe=gui_system.OK_GRUEN, symbol="information", fokus=1):
            gui_system.oeffne(ziel)

    def dateinamen_rueckgaengig(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        if not db.letztes_log(ordner):
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("kein_rueckgaengig"))
            return
        if self._bereinigen_frage("rueckgaengig", ordner, []):
            self._starte_aufgabe(lambda: db.zurueck(ordner), _sb_text("aufgabe", "rueckgaengig"))

    def dateinamen_plan_oeffnen(self):
        ordner = self._ordner()
        pfad = db.plan_datei(ordner) if ordner and os.path.isdir(ordner) else None
        if pfad and os.path.isfile(pfad):
            gui_system.oeffne(pfad)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("kein_plan"))

    # ---------- Alte Berichte aufräumen (Schritt 63; Knopf seit Schritt 158 in „Rückgängig & Aufräumen“) ----------
    def berichte_aufraeumen(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        ergebnis = {}

        def fragen():
            liste = ergebnis.get("liste") or []
            if not liste:
                messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("keine_berichte"))
                return
            if self._bereinigen_frage("berichte", ordner, [("info", _sb_text("fragen", "berichte", "text", anzahl=len(liste)))]):
                def aufraeumen():
                    gui_problemfotos.problemfotos_merken(liste)
                    db.berichte_aufraeumen(ordner, liste)
                self._starte_aufgabe(aufraeumen, _sb_text("aufgabe", "berichte"))
        self._starte_aufgabe(lambda: ergebnis.setdefault("liste", db.zeige_berichte_plan(ordner)),
                             _sb_text("aufgabe", "berichte_plan"), nach_ende=fragen)

    def dateinamen_protokolle_oeffnen(self):
        """Schritt 57: Protokollordner dieses Bilderordners im Explorer öffnen (Plan, Konfliktkopien, alle
        Rückgängig-Protokolle). Gibt es ihn noch nicht, den gemeinsamen Ordner aller Bilderordner."""
        ordner = self._ordner()
        pfad = db.ablage(ordner, anlegen=False) if ordner and os.path.isdir(ordner) else None
        if pfad and os.path.isdir(pfad):
            gui_system.oeffne(pfad)
        elif os.path.isdir(db.PROTOKOLL_WURZEL):
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("keine_protokolle_ordner", ordner=db.PROTOKOLL_WURZEL))
            gui_system.oeffne(db.PROTOKOLL_WURZEL)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("keine_protokolle"))
