"""Fotiqueta: Reiter „Ordner bereinigen“ (Dateinamen, Ordnerstruktur, alte Berichte).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_nacharbeiten                 # Schritt 205: Stand für Schritt 2 (Fenster „Nacharbeiten“)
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
        i = self.schritt_karte(
            seite, 0, 1, "Dateinamen bereinigen",
            "Datum und Uhrzeit im Namen bleiben exakt erhalten. Gibt es den neuen Namen schon, wird „_1“, „_2“ … "
            "angehängt – es wird nie etwas überschrieben oder gelöscht. Sync-Konfliktkopien „(# … #)“ werden nur "
            "aufgelistet. Ein KI-Protokoll von Fotiqueta wird automatisch auf die neuen Namen umgestellt.",
            "Entfernt „(1)“, „(2)“ … aus den Namen von Bild- und Videodateien und ersetzt Leerzeichen durch „_“ – "
            "im Bilderordner samt Unterordnern.")
        # Schritt 141: reine Kameranamen nach Aufnahmedatum umbenennen, Standard aus
        self.nach_datum = tk.BooleanVar(value=False)
        nd = ttk.Checkbutton(i, variable=self.nach_datum,
                             text="Reine Kameranamen nach Aufnahmedatum (IMG_4201.jpg → IMG_20230319_075421.jpg)")
        nd.grid(row=0, column=0, sticky="w")
        gui_dialoge.Hinweis(nd, "Nur Einzelfotos (jpg, jpeg, heic), deren GANZER Name ein Kameraname ist (IMG_4201, DSC_1234, "
                    "DSCF0042, P1010001 …). Eigene Namen („Urlaub_Kreta_12“), Namen mit Datum, Serienbilder, Live-Fotos "
                    "und Fotos ohne Aufnahmedatum bleiben unverändert – sie stehen in Schritt 2 zum Nacharbeiten. "
                    "Rückgängig wie jede Umbenennung.")
        # Schritt 102, Umbau-Schritt 4 (Nutzer 27.11.2026): Videos in einen Unterordner „Videos“ NEBEN ihren Fotos
        # (vorher gesammelt oben im Bilderordner - entfällt), Standard aus
        self.videos_verschieben = tk.BooleanVar(value=False)
        v = ttk.Checkbutton(i, variable=self.videos_verschieben,
                            text=f"Videos in einen Unterordner „{db.VIDEO_ORDNER}“ neben ihren Fotos verschieben")
        v.grid(row=1, column=0, sticky="w")
        gui_dialoge.Hinweis(v, f"Jedes Video (mp4, mov, avi, mpg …) kommt in einen Unterordner „{db.VIDEO_ORDNER}“ in "
                   f"seinem Ordner: „Urlaub\\Film 1.mp4“ wird zu „Urlaub\\{db.VIDEO_ORDNER}\\Film_1.mp4“. Videos, die "
                   f"schon in einem Ordner „{db.VIDEO_ORDNER}“ liegen, und das Video eines Live-Fotos (IMG_4201.HEIC + "
                   f"IMG_4201.MOV) bleiben stehen. Steht vorher im Plan, zurückholen mit „Letzte Umbenennung "
                   f"rückgängig“. Fotos bleiben, wo sie sind.")
        _, k1 = leiste(i, (
            ("Plan erstellen", self.dateinamen_plan, "Zeigt, was umbenannt bzw. verschoben würde - ändert noch nichts.",
             "Primaer.TButton"),
            ("Plan öffnen", self.dateinamen_plan_oeffnen,
             "Öffnet den vollständigen Plan (CSV) mit dem in Windows eingestellten Programm.", "TButton"),
            ("Plan ausführen", self.dateinamen_umbenennen,
             "Erstellt den Plan neu, fragt nach und benennt dann um (und verschiebt Videos, wenn angehakt).",
             "TButton")), 2)

        # --- 2 Übrig gebliebene ansehen
        i = self.schritt_karte(
            seite, 1, 2, "Übrig gebliebene ansehen",
            "Was nicht automatisch umbenannt bzw. einsortiert wurde (Konfliktkopien.csv, Nicht_umbenannt.csv im "
            "Protokollordner), zeigt das Fenster „Nacharbeiten“ mit Vorschau, Vergleich Kopie ↔ Original und "
            "Empfehlung – zum Löschen, Behalten oder Umbenennen mit einem Klick. Die Listen entstehen mit „Plan "
            "erstellen“ (Schritt 1) bzw. „Struktur-Plan erstellen“ (Schritt 3).",
            "Konfliktkopien, Serienbilder, Live-Fotos, Fotos ohne Aufnahmedatum.")
        self.uebrig_schild = tk.Label(i, text="", font=(S.SCHRIFT, 9), padx=S.px(10), pady=S.px(6), anchor="w",
                                      justify="left", cursor="hand2")
        self.uebrig_schild.grid(row=0, column=0, sticky="ew")
        self.uebrig_schild.bind("<Button-1>", lambda e: self.nacharbeiten_oeffnen())
        _, k2 = leiste(i, (("Nacharbeiten …", self.nacharbeiten_oeffnen,
                            "Öffnet das Fenster „Nacharbeiten“: Konfliktkopien mit dem Original vergleichen, "
                            "Serienbilder und übrige Fotos ansehen und mit einem Klick erledigen (Papierkorb, "
                            "Umbenennen – rückgängig wie jede Umbenennung).", "Primaer.TButton"),
                           ("Liste öffnen", self.uebrig_oeffnen,
                            "Öffnet „Nicht_umbenannt.csv“ mit dem in Windows eingestellten Programm.", "TButton")), 1)

        # --- 3 Ordnerstruktur bauen (Schritt 142, bewusst getrennt vom Umbenennen)
        i = self.schritt_karte(
            seite, 2, 3, "Ordnerstruktur bauen",
            "Nur lose Fotos/Videos direkt im Bilderordner. Ordner mit eigenem Namen bleiben unverändert, Fotos ohne "
            "Aufnahmedatum bleiben liegen (Schritt 2). Rückgängig mit „Letzte Umbenennung rückgängig“ – leere "
            "Jahr-/Monatsordner werden dabei wieder entfernt.",
            "Lose Fotos nach JJJJ\\MM – beim Monat ihrer Aufnahme. Das Video eines Live-Fotos bleibt immer beim Foto.")
        # Umbau-Schritt 4 (Prototyp): Auswahl für die übrigen Videos
        vz = ttk.Frame(i)
        vz.grid(row=0, column=0, sticky="w")
        ttk.Label(vz, text="Videos:").pack(side="left", padx=(0, S.px(10)))
        self.videos_einsortieren = tk.BooleanVar(value=True)
        for text, wert, hilfe in ((f"beim Monat (JJJJ\\MM\\{db.VIDEO_ORDNER})", True,
                                   "Lose Videos kommen in den Unterordner „Videos“ des Monats ihrer Aufnahme – neben "
                                   "die Fotos dieses Monats."),
                                  ("nicht anfassen", False, "Lose Videos bleiben, wo sie sind (außer dem Video eines "
                                                            "Live-Fotos – das geht immer mit seinem Foto).")):
            rb = ttk.Radiobutton(vz, text=text, value=wert, variable=self.videos_einsortieren)
            rb.pack(side="left", padx=(0, S.px(14)))
            gui_dialoge.Hinweis(rb, hilfe)
        _, k3 = leiste(i, (
            ("Struktur-Plan erstellen", self.einsortieren_plan,
             "Zeigt, welche losen Fotos/Videos direkt im Bilderordner in „JJJJ\\MM“ (Videos in „JJJJ\\MM\\Videos“) "
             "kämen - ändert noch nichts.", "Primaer.TButton"),
            ("Ordnerstruktur bauen", self.einsortieren_ausfuehren,
             "Erstellt den Struktur-Plan neu, fragt nach und verschiebt dann.", "TButton")), 1)

        # --- Rückgängig & Aufräumen (ohne Nummer)
        i = self.schritt_karte(seite, 3, None, "Rückgängig & Aufräumen")
        _, k4 = leiste(i, (
            ("Letzte Umbenennung rückgängig", self.dateinamen_rueckgaengig,
             "Stellt die Namen des letzten Laufs in diesem Ordner wieder her (inkl. KI-Protokoll, Videos und "
             "Ordnerstruktur).", "TButton"),
            ("Protokollordner öffnen", self.dateinamen_protokolle_oeffnen,
             "Öffnet im Explorer den Ordner mit Plan, Konfliktkopien.csv, Nicht_umbenannt.csv und allen "
             "Rückgängig-Protokollen dieses Bilderordners (auch älterer Umbenennungen). Alle Protokolle liegen in: "
             + db.PROTOKOLL_WURZEL, "TButton"),
            ("Alte Berichte aufräumen …", self.berichte_aufraeumen,
             "Verschiebt alte CSV-Berichte von Fotiqueta in den Windows-Papierkorb – im Bilderordner und allen "
             "Unterordnern. Je Ordner bleibt der neueste Auswertungsbericht, ebenso die Vergleichsübersicht und das "
             "KI-Protokoll. Die Problemfotos aus den alten Berichten merkt sich Fotiqueta vorher (Fenster "
             "„Problemfotos“). Ein älterer Bericht bleibt auch, solange Fotiqueta ihn noch braucht. Zeigt zuerst alle "
             "Dateien mit Grund und fragt dann nach.", "TButton")), 0)
        # Schritt 56: alte CSV-Berichte von Fotiqueta mit "_" vorne, damit sie im Explorer vor den Fotos stehen
        self.berichte_voranstellen = tk.BooleanVar(value=True)
        h = ttk.Checkbutton(i, variable=self.berichte_voranstellen,
                            text="Alte CSV-Berichte mit „_“ vorne benennen (im Explorer vor den Fotos)")
        h.grid(row=1, column=0, sticky="w", pady=(S.px(6), 0))
        gui_dialoge.Hinweis(h, "Tagging_Auswertung_…, Tagging_Vergleich_… und Modellvergleich_Uebersicht.csv werden zu "
                   "„_Tagging_Auswertung_…“ usw. – beim nächsten „Plan ausführen“. Neue Berichte heißen schon so. "
                   "Fotiqueta findet beide Schreibweisen. Andere CSV-Dateien bleiben unverändert.")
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
            text, fg, bg = "Noch keine Liste – sie entsteht mit „Plan erstellen“ (Schritt 1) bzw. „Struktur-Plan " \
                           "erstellen“ (Schritt 3).", S.GRAU, S.KPI_GRUND
        elif not st[0]:
            text, fg, bg = "✓  Nichts übrig – alles umbenannt, einsortiert oder abgehakt.", S.GRUEN, S.GRUEN_HELL
        else:
            # Schritt 205: Gruppen in fester Reihenfolge, Namen aus der Sprachdatei; Klick öffnet „Nacharbeiten“
            teile = " · ".join(f"{gui_nacharbeiten.nt_paar('gruppen', g)[1] or g} {z(st[1][g])}"
                               for g in ft_nacharbeiten.GRUPPEN if st[1].get(g))
            text = f"{z(st[0])} {'Datei' if st[0] == 1 else 'Dateien'} übrig:  {teile}   →  Nacharbeiten"
            fg, bg = S.WARN, S.WARN_HELL
        self.uebrig_schild.configure(text=text, fg=fg, bg=bg)

    def uebrig_oeffnen(self):
        ablage = self._ablage_ohne_anlegen()
        pfad = os.path.join(ablage, "Nicht_umbenannt.csv") if ablage else None
        if pfad and os.path.isfile(pfad):
            gui_system.oeffne(pfad)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, "Für diesen Ordner gibt es noch keine Liste der übrig gebliebenen "
                                                         "Dateien. Sie entsteht mit „Plan erstellen“ (Schritt 1, mit "
                                                         "„nach Aufnahmedatum“) bzw. „Struktur-Plan erstellen“ (Schritt 3).")

    def nacharbeiten_oeffnen(self):
        """Fenster „Nacharbeiten“ (Schritt 205) für den Bilderordner; ist es schon offen, nach vorne holen und neu
        einlesen."""
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showinfo(gui_einstellungen.TITEL, f"Den Bilderordner gibt es (noch) nicht: {ordner or '(nicht eingestellt)'}")
            return None
        if self.uebrig_stand() is None:
            messagebox.showinfo(gui_einstellungen.TITEL, "Für diesen Ordner gibt es noch nichts nachzuarbeiten. Die Listen "
                                                         "entstehen mit „Plan erstellen“ (Schritt 1) bzw. „Struktur-Plan "
                                                         "erstellen“ (Schritt 3).")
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
            messagebox.showinfo(gui_einstellungen.TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
            return None
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(gui_einstellungen.TITEL, f"Bilderordner nicht gefunden: {ordner or '(leer)'}")
            return None
        if hasattr(self, "berichte_voranstellen"):
            db.BERICHTE_VORANSTELLEN = bool(self.berichte_voranstellen.get())
        if hasattr(self, "videos_verschieben"):
            db.VIDEOS_VERSCHIEBEN = bool(self.videos_verschieben.get())          # Schritt 102
        if hasattr(self, "nach_datum"):
            db.NACH_DATUM_UMBENENNEN = bool(self.nach_datum.get())              # Schritt 141
        if hasattr(self, "videos_einsortieren"):
            db.EINSORTIEREN_VIDEOS = bool(self.videos_einsortieren.get())       # Umbau-Schritt 4
        return ordner

    # ---------- Schritt 142: Ordnerstruktur bauen
    def einsortieren_plan(self):
        ordner = self._dateinamen_ordner()
        if ordner:
            self._starte_aufgabe(lambda: db.erstelle_einsortier_plan(ordner), "Ordnerstruktur: Plan wird erstellt",
                                 nach_ende=lambda: self._einsortieren_meldung(ordner, fragen=False))

    def einsortieren_ausfuehren(self):
        ordner = self._dateinamen_ordner()
        if ordner:
            self._starte_aufgabe(lambda: db.erstelle_einsortier_plan(ordner), "Ordnerstruktur: Plan wird erstellt",
                                 nach_ende=lambda: self._einsortieren_meldung(ordner, fragen=True))

    def _einsortieren_meldung(self, ordner, fragen):
        try:
            plan = db.lies(db.plan_datei(ordner))
        except Exception:
            plan = []
        if not plan:
            messagebox.showinfo(gui_einstellungen.TITEL, "Nichts einzusortieren - direkt im Bilderordner liegen keine Fotos/Videos mit "
                                       "Aufnahmedatum.")
            return
        z = ft_zahlen.zahl
        jahre = sorted({os.path.normpath(p["Neu"]).split(os.sep)[0] for p in plan})     # JJJJ\MM[\Videos]\Datei
        text = (f"{z(len(plan))} lose Datei(en) werden in Jahr-/Monatsordner verschoben "
                f"({', '.join(jahre[:8])}{' …' if len(jahre) > 8 else ''}).")
        if not fragen:
            messagebox.showinfo(gui_einstellungen.TITEL, f"Struktur-Plan erstellt: {text}\n\nEinzelheiten im Ausgabefenster unten oder "
                                       "über „Plan öffnen“. Es wurde noch nichts geändert.")
            return
        if messagebox.askyesno(gui_einstellungen.TITEL, f"In\n{ordner}\n{text}\n\nJetzt ausführen?\n\nEs wird nichts überschrieben "
                                      "oder gelöscht. Rückgängig mit „Letzte Umbenennung rückgängig“."
                                      + gui_texte.gesichter_hinweis_umbenennen(ordner, plan), icon="warning"):
            self._starte_aufgabe(lambda: db.los(ordner), "Ordnerstruktur: Verschieben")

    def dateinamen_plan(self):
        ordner = self._dateinamen_ordner()
        if ordner:
            self._starte_aufgabe(lambda: db.erstelle_plan(ordner), "Dateinamen: Plan wird erstellt",
                                 nach_ende=lambda: self._plan_meldung(ordner))

    def _plan_meldung(self, ordner):
        """Kurzes Ergebnis nach 'Plan erstellen' - auch wenn das Ausgabefenster klein ist."""
        try:
            plan = db.lies(db.plan_datei(ordner))
        except Exception:
            plan = []
        if plan:
            messagebox.showinfo(gui_einstellungen.TITEL, f"Plan erstellt: {gui_texte.plan_umfang(plan)}\n\n"
                                       "Einzelheiten stehen im Ausgabefenster unten oder über „Plan öffnen“.\n"
                                       "Es wurde noch nichts geändert - das geschieht erst mit „Plan ausführen“.")
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, "Nichts umzubenennen - alle Bild- und Videonamen sind schon sauber.")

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
                messagebox.showinfo(gui_einstellungen.TITEL, "Nichts umzubenennen - alle Bild- und Videonamen sind schon sauber.")
                return
            if messagebox.askyesno(gui_einstellungen.TITEL, f"In\n{ordner}\n{gui_texte.plan_umfang(plan)}\n\nJetzt ausführen?\n\n"
                                          "Es wird nichts überschrieben oder gelöscht. Rückgängig ist jederzeit "
                                          "möglich." + gui_texte.gesichter_hinweis_umbenennen(ordner, plan), icon="warning"):
                self._starte_aufgabe(lambda: db.los(ordner), "Dateinamen: Umbenennen",
                                     nach_ende=lambda: self._videos_meldung(ordner))
        self._starte_aufgabe(lambda: db.erstelle_plan(ordner), "Dateinamen: Plan wird erstellt", nach_ende=fragen)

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
        wo = (f"in den Unterordner „{db.VIDEO_ORDNER}“:\n{ziel}" if len(ziele) == 1 else
              f"in {ft_zahlen.zahl(len(ziele))} Unterordner „{db.VIDEO_ORDNER}“ – jeweils neben ihren Fotos.")
        if gui_dialoge.waehle_knopf(self.root, f"{ft_zahlen.zahl(len(verschoben))} Video(s) wurden verschoben {wo}\n\n"
                                   f"Zurückholen: „Letzte Umbenennung rückgängig“.",
                        [(f"Ordner „{db.VIDEO_ORDNER}“ öffnen" if len(ziele) == 1 else "Bilderordner öffnen", True),
                         ("OK", False)],
                        kopf="VIDEOS VERSCHOBEN", kopf_farbe=gui_system.OK_GRUEN, symbol="information", fokus=1):
            gui_system.oeffne(ziel)

    def dateinamen_rueckgaengig(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        if not db.letztes_log(ordner):
            messagebox.showinfo(gui_einstellungen.TITEL, "Für diesen Ordner gibt es keine Umbenennung, die rückgängig gemacht werden kann.")
            return
        if messagebox.askyesno(gui_einstellungen.TITEL, f"Letzte Umbenennung in\n{ordner}\nrückgängig machen?"):
            self._starte_aufgabe(lambda: db.zurueck(ordner), "Dateinamen: Rückgängig")

    def dateinamen_plan_oeffnen(self):
        ordner = self._ordner()
        pfad = db.plan_datei(ordner) if ordner and os.path.isdir(ordner) else None
        if pfad and os.path.isfile(pfad):
            gui_system.oeffne(pfad)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, "Für diesen Ordner gibt es noch keinen Plan. Erst „Plan erstellen“ klicken.")

    # ---------- Alte Berichte aufräumen (Schritt 63; Knopf seit Schritt 158 in „Rückgängig & Aufräumen“) ----------
    def berichte_aufraeumen(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        ergebnis = {}

        def fragen():
            liste = ergebnis.get("liste") or []
            if not liste:
                messagebox.showinfo(gui_einstellungen.TITEL, "Keine alten Berichte zum Aufräumen – je Ordner gibt es nur den neuesten "
                                           "oder noch benötigte Berichte.")
                return
            if messagebox.askyesno(gui_einstellungen.TITEL, f"{ft_zahlen.zahl(len(liste))} alte(n) Bericht(e) in\n{ordner}\nin den Papierkorb "
                                          "verschieben?\n\nDie Liste mit Grund steht im Ausgabefenster. Aus dem "
                                          "Papierkorb lassen sie sich wiederherstellen.", icon="warning"):
                def aufraeumen():
                    gui_problemfotos.problemfotos_merken(liste)
                    db.berichte_aufraeumen(ordner, liste)
                self._starte_aufgabe(aufraeumen, "Alte Berichte: Papierkorb")
        self._starte_aufgabe(lambda: ergebnis.setdefault("liste", db.zeige_berichte_plan(ordner)),
                             "Alte Berichte: Plan wird erstellt", nach_ende=fragen)

    def dateinamen_protokolle_oeffnen(self):
        """Schritt 57: Protokollordner dieses Bilderordners im Explorer öffnen (Plan, Konfliktkopien, alle
        Rückgängig-Protokolle). Gibt es ihn noch nicht, den gemeinsamen Ordner aller Bilderordner."""
        ordner = self._ordner()
        pfad = db.ablage(ordner, anlegen=False) if ordner and os.path.isdir(ordner) else None
        if pfad and os.path.isdir(pfad):
            gui_system.oeffne(pfad)
        elif os.path.isdir(db.PROTOKOLL_WURZEL):
            messagebox.showinfo(gui_einstellungen.TITEL, "Für diesen Bilderordner gibt es noch keine Protokolle. Es wird der Ordner "
                                       f"mit den Protokollen aller Bilderordner geöffnet:\n{db.PROTOKOLL_WURZEL}")
            gui_system.oeffne(db.PROTOKOLL_WURZEL)
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, "Es gibt noch keine Protokolle. Sie entstehen mit „Plan erstellen“.")
