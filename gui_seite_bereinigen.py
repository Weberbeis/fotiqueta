"""Fotiqueta: Reiter „Ordner bereinigen“ (Dateinamen, Ordnerstruktur, alte Berichte).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import foto_backups                    # Schritt 411: Größe lesbar (KB/MB/GB)
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_nacharbeiten                 # Schritt 205: Stand für Schritt 2 (Fenster „Nacharbeiten“)
import ft_sprache                      # Schritt 217: Anzeigetexte aus sprachen\<kürzel>\seite_bereinigen.json
import ft_uebersicht                   # Schritt 328: Lauf-Übersichten (HTML) mit aufräumen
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


# Schritt 377, Nachtrag: Platz für den Pfad des eigenen Video-Ordners (Zeichen) und angezeigte Ordner-Ebenen
VIDEO_ZIEL_BREITE = 55
VIDEO_ZIEL_TEILE = 5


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
                k.hinweis = gui_dialoge.Hinweis(k, hilfe)
                erg.append(k)
            return r, erg

        def plan_hinweis(r):
            """Schritt 408: Platz neben den Knöpfen für „Auswahl geändert – Plan neu erstellen“."""
            return tk.Label(r, text=_sb_text("plan_veraltet"), font=(S.SCHRIFT, 9), fg=S.GELB_SCHRIFT, bg=S.GELB_HELL,
                            padx=S.px(8), pady=S.px(3))

        # --- 1 Dateinamen bereinigen
        i = self.schritt_karte(seite, 0, 1, _sb_text("schritt1", "titel"), _sb_text("schritt1", "hilfe"), _sb_text("schritt1", "text"))
        # Schritt 141: reine Kameranamen nach Aufnahmedatum umbenennen, Standard aus
        self.nach_datum = tk.BooleanVar(value=False)
        nd = ttk.Checkbutton(i, variable=self.nach_datum, text=_sb_text("nach_datum", "text"))
        nd.grid(row=0, column=0, sticky="w")
        gui_dialoge.Hinweis(nd, _sb_text("nach_datum", "hinweis"))
        # Schritt 102, Umbau-Schritt 4 (Nutzer 27.11.2026): Videos in einen Unterordner „Videos“ NEBEN ihren Fotos
        # (vorher gesammelt oben im Bilderordner - entfällt), Standard aus.
        # Schritt 377 (Nutzer 15.12.2026: „96 GB Videos wurden immer mitkopiert, obwohl es nur um die Fotos ging“):
        # wahlweise in einen EIGENEN Ordner außerhalb des Bilderordners, mit denselben Unterordnern
        self.videos_verschieben = tk.BooleanVar(value=False)
        self.videos_wohin = tk.StringVar(value="neben")
        self.video_ziel = tk.StringVar(value="")              # leer = Vorschlag „Videos“ neben dem Bilderordner
        vz = ttk.Frame(i)
        vz.grid(row=1, column=0, sticky="w")
        v = ttk.Checkbutton(vz, variable=self.videos_verschieben, text=_sb_text("videos_verschieben", "text"),
                            command=self.video_ziel_zustand)
        v.pack(side="left", padx=(0, S.px(10)))
        gui_dialoge.Hinweis(v, _sb_text("videos_verschieben", "hinweis"))
        self.videos_wohin_knoepfe = []
        for wert in ("neben", "eigener"):
            rb = ttk.Radiobutton(vz, text=_sb_text("videos_wohin", wert, "text"), value=wert, variable=self.videos_wohin,
                                 command=self.video_ziel_zustand)
            rb.pack(side="left", padx=(0, S.px(14)))
            gui_dialoge.Hinweis(rb, _sb_text("videos_wohin", wert, "hinweis"))
            self.videos_wohin_knoepfe.append(rb)
        zz = ttk.Frame(i)
        zz.grid(row=2, column=0, sticky="w", pady=(S.px(2), 0))
        # Nachtrag 15.12.2026 (Nutzer: Knopf weiter nach rechts, damit der Pfad mehr Platz hat): Mindestbreite und
        # mehr Ordner im gekürzten Pfad
        self.video_ziel_label = ttk.Label(zz, image=S.ordner_symbol(), compound="left", text="", width=-VIDEO_ZIEL_BREITE)
        self.video_ziel_label.pack(side="left", padx=(S.px(24), S.px(12)))
        self.video_ziel_hinweis = gui_dialoge.Hinweis(self.video_ziel_label, " ")
        self.video_ziel_knopf = ttk.Button(zz, text=_sb_text("video_ziel", "waehlen", "text"), command=self.video_ziel_waehlen)
        self.video_ziel_knopf.pack(side="left")
        gui_dialoge.Hinweis(self.video_ziel_knopf, _sb_text("video_ziel", "waehlen", "hinweis"))
        r1, k1 = leiste(i, (
            (_sb_knopf("plan")[0], self.dateinamen_plan, _sb_knopf("plan")[1], "Primaer.TButton"),
            (_sb_knopf("plan_oeffnen")[0], self.dateinamen_plan_oeffnen, _sb_knopf("plan_oeffnen")[1], "TButton"),
            (_sb_knopf("ausfuehren")[0], self.dateinamen_umbenennen, _sb_knopf("ausfuehren")[1], "TButton")), 3)

        # --- 2 Übrig gebliebene ansehen
        i = self.schritt_karte(seite, 1, 2, _sb_text("schritt2", "titel"), _sb_text("schritt2", "hilfe"), _sb_text("schritt2", "text"))
        self.uebrig_schild = tk.Label(i, text="", font=(S.SCHRIFT, 9), padx=S.px(10), pady=S.px(6), anchor="w",
                                      justify="left", cursor="hand2")
        self.uebrig_schild.grid(row=0, column=0, sticky="ew")
        self.uebrig_schild.bind("<Button-1>", lambda e: self.nacharbeiten_oeffnen())
        _, k2 = leiste(i, ((_sb_knopf("nacharbeiten")[0], self.nacharbeiten_oeffnen, _sb_knopf("nacharbeiten")[1],
                            "Primaer.TButton"),
                           (_sb_knopf("liste")[0], self.uebrig_oeffnen, _sb_knopf("liste")[1], "TButton"),
                           # Schritt 386 (Nutzer 15.12.2026): gleiche Dateien in schon fertigen Ordnern finden
                           (_sb_knopf("duplikate")[0], self.duplikate_suchen, _sb_knopf("duplikate")[1], "TButton")), 1)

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
        # Schritt 378 (Nutzer 15.12.2026): dazu „im eigenen Video-Ordner“ - derselbe Ordner wie in Schritt 1, die Videos
        # dort nach JJJJ\MM
        self.videos_einsortieren = tk.StringVar(value="monat")
        for wert in ("monat", "eigener", "nicht"):
            rb = ttk.Radiobutton(vz, text=_sb_text("videos_" + wert, "text"), value=wert, variable=self.videos_einsortieren,
                                 command=self.video_ziel_zustand)
            rb.pack(side="left", padx=(0, S.px(14)))
            gui_dialoge.Hinweis(rb, _sb_text("videos_" + wert, "hinweis"))
        # Schritt 379 (Nutzer 15.12.2026: „Wie weiß man, dass man den Video-Ordner oben ändern muss?“): eigene Zeile
        # mit Ordner + „Ordner wählen …“ wie in Schritt 1 - beide Knöpfe ändern DENSELBEN Ordner (self.video_ziel)
        zz3 = ttk.Frame(i)
        zz3.grid(row=2, column=0, sticky="w", pady=(S.px(2), 0))
        self.video_ziel_label3 = ttk.Label(zz3, image=S.ordner_symbol(), compound="left", text="", width=-VIDEO_ZIEL_BREITE)
        self.video_ziel_label3.pack(side="left", padx=(S.px(24), S.px(12)))
        self.video_ziel_hinweis3 = gui_dialoge.Hinweis(self.video_ziel_label3, " ")
        self.video_ziel_knopf3 = ttk.Button(zz3, text=_sb_text("video_ziel", "waehlen", "text"), command=self.video_ziel_waehlen)
        self.video_ziel_knopf3.pack(side="left")
        gui_dialoge.Hinweis(self.video_ziel_knopf3, _sb_text("video_ziel", "waehlen3"))
        r3, k3 = leiste(i, (
            (_sb_knopf("struktur_plan")[0], self.einsortieren_plan, _sb_knopf("struktur_plan")[1], "Primaer.TButton"),
            # Schritt 263: gleicher Plan wie in Schritt 1 (Umbenennungsplan.csv) - die Meldung verweist auf „Plan öffnen“
            (_sb_knopf("plan_oeffnen")[0], self.dateinamen_plan_oeffnen, _sb_knopf("plan_oeffnen")[1], "TButton"),
            (_sb_knopf("struktur")[0], self.einsortieren_ausfuehren, _sb_knopf("struktur")[1], "TButton")), 3)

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
        self.berichte_voranstellen.trace_add("write", lambda *_: self.plan_zustand())     # Schritt 408
        # Reihenfolge der Liste wie bisher (Tests, Sperren während eines Vorgangs)
        self.dateinamen_knoepfe = k1 + k4[:2] + k3
        # Schritt 408 (Nutzer 16.12.2026: „Ich wähle was anders aus und denke es wird übernommen … das sollte abgesichert
        # sein!“): „Plan öffnen“ nur, solange der zuletzt erstellte Plan zu diesem Schritt UND zur Auswahl passt
        # Schritt 409 (Nutzer 16.12.2026: „‚Struktur bauen‘ MUSS ausgegraut sein, wenn was am Plan geändert wurde“): ebenso
        # „Plan ausführen“ und „Ordnerstruktur bauen“ - je Schritt (öffnen, ausführen, Hinweis daneben)
        self.plan_knoepfe = {"namen": (k1[1], k1[2], plan_hinweis(r1)), "struktur": (k3[1], k3[2], plan_hinweis(r3))}
        for _o, aus, _s in self.plan_knoepfe.values():
            aus.hinweis_frei = aus.hinweis.text
        self._plan_stand, self._plan_gesperrt = None, False
        for v in (self.nach_datum, self.videos_verschieben, self.videos_wohin, self.video_ziel, self.einsortier_tiefe,
                  self.videos_einsortieren, self.vars.get("BILD_ORDNER")):
            if v is not None:
                v.trace_add("write", lambda *_: self.plan_zustand())
        self.nacharbeiten_knopf, self.uebrig_knopf = k2[0], k2[1]
        self.berichte_knoepfe = [k4[2]]
        self.duplikate_knoepfe = [k2[2]]                     # Schritt 386: während eines Vorgangs gesperrt
        self.uebrig_zeigen()
        self.plan_zustand()

    # ---------- Schritt 408: passt der erstellte Plan noch zur Auswahl?
    def plan_auswahl(self, art):
        """Alles, was in den Plan eingeht: Bilderordner und die Auswahl des Schritts („namen“ = 1, „struktur“ = 3)."""
        ordner = os.path.normcase(os.path.normpath(self._ordner() or "."))
        if art == "struktur":
            wohin = self.videos_einsortieren.get()
            return ordner, self.einsortier_tiefe.get(), wohin, self.video_ziel_wert() if wohin == "eigener" else ""
        wohin = self.videos_wohin.get() if self.videos_verschieben.get() else ""
        return (ordner, bool(self.nach_datum.get()), bool(self.berichte_voranstellen.get()), wohin,
                self.video_ziel_wert() if wohin == "eigener" else "")

    def plan_zustand(self):
        """„Plan öffnen“ und „Plan ausführen“/„Ordnerstruktur bauen“ grau, wenn es für diesen Schritt keinen Plan zur
        jetzigen Auswahl gibt (beide Schritte teilen sich eine Plan-Datei). Passt nur die Auswahl nicht mehr, steht es
        daneben."""
        stand = self._plan_stand
        for art, (knopf, ausfuehren, schild) in getattr(self, "plan_knoepfe", {}).items():
            try:
                meiner = stand is not None and stand[0] == art
                passt = meiner and stand[1] == self.plan_auswahl(art)
                for k in (knopf, ausfuehren):
                    k.configure(state="normal" if passt and not self._plan_gesperrt else "disabled")
                ausfuehren.hinweis.text = ausfuehren.hinweis_frei if passt else _sb_text("plan_fehlt")
                knopf.hinweis.text = _sb_knopf("plan_oeffnen")[1] if passt else _sb_text("plan_fehlt")
                if meiner and not passt and not self._plan_gesperrt:
                    if not schild.winfo_manager():
                        schild.pack(side="left", padx=(gui_stil.px(4), 0))
                elif schild.winfo_manager():
                    schild.pack_forget()
            except (tk.TclError, AttributeError):
                pass

    def _plan_erstellen(self, art, funktion, ordner):
        """Aufgabe, die den Plan erstellt und sich merkt, für welche Auswahl - gestoppt oder mit Fehler: kein Plan."""
        auswahl = self.plan_auswahl(art) if hasattr(self, "plan_knoepfe") else None
        self._plan_stand, self._plan_gescheitert = None, True         # Schritt 411: gilt, bis der neue Plan lesbar ist

        def arbeit():
            funktion(ordner)
            zeilen = db.lies(db.plan_datei(ordner))
            self._plan_gescheitert = False
            if not zeilen:
                return                                       # Schritt 409: nichts zu tun - nichts zu öffnen, nichts auszuführen
            self._plan_stand = (art, auswahl)                # angezeigt am Ende der Aufgabe (setze_dateinamen_knoepfe)
        return arbeit

    def _plan_lesen(self, ordner):
        """Schritt 411 (externe Prüfung): der eben erstellte Plan ([] = nichts zu tun) oder None mit Meldung, wenn das
        Erstellen scheiterte (z. B. Plan-Datei in einer Tabellenkalkulation geöffnet). Vorher wurde dann die ALTE
        Plan-Datei gelesen - auch die des anderen Schritts - und zum Ausführen angeboten."""
        if not getattr(self, "_plan_gescheitert", False):
            try:
                return db.lies(db.plan_datei(ordner))
            except Exception:
                pass
        messagebox.showerror(gui_einstellungen.TITEL, _sb_text("plan_gescheitert"))
        return None

    def _plan_verbraucht(self, funktion, ordner):
        """Aufgabe, nach der kein Plan mehr stimmt (ausgeführt oder rückgängig gemacht)."""
        self._plan_stand = None
        return lambda: funktion(ordner)

    # ---------- Schritt 377: Videos in einen eigenen Ordner außerhalb des Bilderordners
    def video_ziel_vorschlag(self):
        """Vorschlag: Ordner „Videos“ NEBEN dem Bilderordner („D:\\Fotos“ -> „D:\\Videos“, „…\\Pictures“ ->
        „…\\Videos“); leer, wenn der Bilderordner ein ganzes Laufwerk ist."""
        ordner = self._ordner()
        if not ordner:
            return ""
        o = os.path.normpath(os.path.abspath(ordner))
        eltern = os.path.dirname(o)
        if not eltern or eltern == o:
            return ""
        return os.path.join(eltern, db.VIDEO_ORDNER)

    def video_ziel_wert(self):
        """Gewählter eigener Video-Ordner, sonst der Vorschlag."""
        return (self.video_ziel.get().strip() if hasattr(self, "video_ziel") else "") or self.video_ziel_vorschlag()

    def video_ziel_zustand(self):
        """Was nicht wirkt, ist ausgegraut (Regel 9): die Wahl „wohin“ nur mit Häkchen, der Ordner nur bei „eigener
        Ordner“. Zeigt den Ordner gekürzt (voller Pfad als Hinweis)."""
        if not hasattr(self, "video_ziel_label"):
            return
        an = bool(self.videos_verschieben.get())
        eigener1 = an and self.videos_wohin.get() == "eigener"
        # Schritt 378/379: Schritt 3 nutzt denselben Ordner, hat aber seit Schritt 379 eigene Anzeige + eigenen Knopf -
        # jede Zeile ist nur frei, wenn ihre eigene Wahl den Ordner braucht
        eigener3 = hasattr(self, "videos_einsortieren") and self.videos_einsortieren.get() == "eigener"
        for rb in self.videos_wohin_knoepfe:
            rb.configure(state="normal" if an else "disabled")
        ziel = self.video_ziel_wert()
        leer = _sb_text("video_ziel", "leer")
        self.video_ziel_label.configure(text=gui_texte.kurzer_pfad(ziel, VIDEO_ZIEL_TEILE) if ziel else leer,
                                        state="normal" if eigener1 else "disabled")
        self.video_ziel_hinweis.text = ziel or leer
        self.video_ziel_knopf.configure(state="normal" if eigener1 else "disabled")
        if hasattr(self, "video_ziel_label3"):
            self.video_ziel_label3.configure(text=gui_texte.kurzer_pfad(ziel, VIDEO_ZIEL_TEILE) if ziel else leer,
                                             state="normal" if eigener3 else "disabled")
            self.video_ziel_hinweis3.text = _sb_text("video_ziel", "schritt3", ziel=ziel or leer)
            self.video_ziel_knopf3.configure(state="normal" if eigener3 else "disabled")

    def video_ziel_waehlen(self):
        """Eigenen Video-Ordner wählen (darf noch nicht existieren - er wird beim Ausführen angelegt). Ein Ordner im
        Bilderordner (oder einer, der ihn enthält) wird gleich abgelehnt."""
        vorschlag = self.video_ziel_wert()
        start = vorschlag if os.path.isdir(vorschlag) else os.path.dirname(vorschlag) if vorschlag else ""
        gewaehlt = filedialog.askdirectory(parent=self.root, title=_sb_text("video_ziel", "dialog_titel"),
                                           initialdir=start or None, mustexist=False)
        if not gewaehlt:
            return
        gewaehlt = os.path.normpath(gewaehlt)
        if not self._video_ziel_ok(gewaehlt):
            return
        self.video_ziel.set(gewaehlt)
        self.video_ziel_zustand()

    def _video_ziel_ok(self, ziel):
        """Prüft den eigenen Video-Ordner gegen den Bilderordner (dateinamen_bereinigen.video_ziel_fehler) und meldet
        einen Fehler verständlich."""
        ordner = self._ordner()
        fehler = db.video_ziel_fehler(ordner or "", ziel) if ordner else None
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, ft_sprache.text("dateinamen_bereinigen", "video_ziel_fehler",
                                                                          fehler, ziel=ziel or "", ordner=ordner))
            return False
        return True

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
        if hasattr(self, "workflow_stand_pruefen"):              # Schritt 308: Stand in der Seitenleiste
            self.workflow_stand_pruefen()
        self.video_ziel_zustand()                                # Schritt 377: Vorschlag folgt dem Bilderordner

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
            messagebox.showwarning(gui_einstellungen.TITEL, _sb_text("kein_bilderordner", ordner=ordner or _sb_text("nicht_eingestellt")))
            return None
        if self.uebrig_stand() is None:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("nichts_nachzuarbeiten"))
            return None
        f = getattr(self, "nacharbeiten_fenster", None)
        try:
            if f and f.fenster.winfo_exists():
                f.neu_laden(ordner)
                gui_dialoge.werkzeug_vorne(f.fenster)               # Schritt 443
                return f
        except tk.TclError:
            pass
        self.nacharbeiten_fenster = gui_nacharbeiten.NacharbeitenFenster(self, ordner)
        return self.nacharbeiten_fenster

    # ---------- Schritt 386: Duplikate suchen
    def duplikate_suchen(self):
        """Fragt „nur im selben Ordner“ oder „auch über Ordner hinweg“ und sucht dann gleiche Dateien (ändert nichts);
        die Funde erscheinen in Schritt 2 / „Nacharbeiten“ als Gruppe „Duplikate“."""
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        # Schritt 391 (Nutzer 16.12.2026): kurz wie die Start-Rückfrage - Ordner gekürzt, ein Satz, Liste ✓/–
        abschnitte = [("ordner", (_sb_text("fragen", "ordner", ordner=gui_texte.kurzer_pfad(ordner)), ordner)),
                      ("text", _sb_text("duplikate_frage", "text")),
                      ("punkte", [(True, _sb_text("duplikate_frage", "nur_suche")),
                                  (True, _sb_text("duplikate_frage", "treffer")),
                                  (False, _sb_text("duplikate_frage", "kopien"))])]
        wahl = gui_dialoge.dreifach_frage(self.root, _sb_text("duplikate_frage", "kopf"), abschnitte,
                                          _sb_text("duplikate_frage", "selber"), _sb_text("duplikate_frage", "ueber"))
        if wahl is None:
            return
        ft_nacharbeiten.LETZTE_DUPLIKAT_SUCHE = None
        self._starte_aufgabe(lambda: ft_nacharbeiten.suche_duplikate(ordner, ueber_ordner=not wahl),
                             _sb_text("aufgabe", "duplikate"), nach_ende=lambda: self._duplikate_meldung(ordner))

    def _duplikate_meldung(self, ordner):
        self.uebrig_zeigen()
        e = ft_nacharbeiten.LETZTE_DUPLIKAT_SUCHE
        if not e:
            return
        z = ft_zahlen.zahl
        # Code-Review 386: Dateien „nur in der Cloud“ werden nicht verglichen (nicht herunterladen) - das sagen
        online = _sb_text("duplikate_ergebnis", "nur_online", anzahl=e["nur_online"]) if e.get("nur_online") else ""
        if not e["dateien"]:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("duplikate_ergebnis", "keine", gesucht=z(e["gesucht"]))
                                + online)
            return
        if messagebox.askyesno(gui_einstellungen.TITEL, _sb_text("duplikate_ergebnis", "gefunden", anzahl=e["dateien"],
                                                                 gruppen=z(e["gruppen"]), groesse=foto_backups.groesse_text(e["bytes"]))
                               + online + _sb_text("duplikate_ergebnis", "ansehen", anzahl=e["dateien"])):
            self.nacharbeiten_oeffnen()

    def setze_dateinamen_knoepfe(self, zustand):
        """Knöpfe der Reiter "Dateinamen" und "Sicherungen" - gesperrt, solange ein Vorgang läuft."""
        for k in (getattr(self, "dateinamen_knoepfe", []) + getattr(self, "berichte_knoepfe", [])
                  + getattr(self, "backup_knoepfe", []) + getattr(self, "duplikate_knoepfe", [])):
            k.configure(state=zustand)
        self._plan_gesperrt = zustand != "normal"
        self.plan_zustand()                                  # Schritt 408

    def _dateinamen_ordner(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _sb_text("vorgang_laeuft"))
            return None
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(gui_einstellungen.TITEL, _sb_text("ordner_fehlt", ordner=ordner or _sb_text("leer")))
            return None
        if hasattr(self, "berichte_voranstellen"):
            db.BERICHTE_VORANSTELLEN = bool(self.berichte_voranstellen.get())
        if hasattr(self, "videos_verschieben"):
            db.VIDEOS_VERSCHIEBEN = bool(self.videos_verschieben.get())          # Schritt 102
            # Schritt 377: eigener Video-Ordner nur mit Häkchen UND „eigener Ordner“ - sonst wie bisher daneben
            db.VIDEO_ZIEL = (self.video_ziel_wert() if db.VIDEOS_VERSCHIEBEN and hasattr(self, "videos_wohin")
                             and self.videos_wohin.get() == "eigener" else "")
        if hasattr(self, "nach_datum"):
            db.NACH_DATUM_UMBENENNEN = bool(self.nach_datum.get())              # Schritt 141
        if hasattr(self, "videos_einsortieren"):
            wohin = self.videos_einsortieren.get()
            db.EINSORTIEREN_VIDEOS = wohin != "nicht"                           # Umbau-Schritt 4
            # Schritt 378: in den eigenen Video-Ordner nach JJJJ\MM - derselbe Ordner wie in Schritt 1
            db.EINSORTIEREN_VIDEO_ZIEL = self.video_ziel_wert() if wohin == "eigener" else ""
        if hasattr(self, "einsortier_tiefe"):
            tiefe = self.einsortier_tiefe.get()                                # Schritt 260
            db.EINSORTIEREN_TIEFE = tiefe if tiefe in db.EINSORTIEREN_TIEFEN else "monat"
        return ordner

    # ---------- Schritt 142: Ordnerstruktur bauen
    def _einsortier_ziel_ok(self):
        """Schritt 378: eigener Video-Ordner für „Ordnerstruktur bauen“ geprüft (außerhalb des Bilderordners)."""
        return not (db.EINSORTIEREN_VIDEOS and db.EINSORTIEREN_VIDEO_ZIEL) or self._video_ziel_ok(db.EINSORTIEREN_VIDEO_ZIEL)

    def einsortieren_plan(self):
        ordner = self._dateinamen_ordner()
        if ordner and not self._einsortier_ziel_ok():
            return
        if ordner:
            self._starte_aufgabe(self._plan_erstellen("struktur", db.erstelle_einsortier_plan, ordner),
                                 _sb_text("aufgabe", "struktur_plan"),
                                 nach_ende=lambda: self._einsortieren_meldung(ordner, fragen=False))

    def einsortieren_ausfuehren(self):
        ordner = self._dateinamen_ordner()
        if ordner and not self._einsortier_ziel_ok():
            return
        if ordner:
            self._starte_aufgabe(self._plan_erstellen("struktur", db.erstelle_einsortier_plan, ordner),
                                 _sb_text("aufgabe", "struktur_plan"),
                                 nach_ende=lambda: self._einsortieren_meldung(ordner, fragen=True))

    def _einsortieren_meldung(self, ordner, fragen):
        plan = SeiteBereinigen._plan_lesen(self, ordner)
        if plan is None:
            return
        if not plan:
            messagebox.showinfo(gui_einstellungen.TITEL, self._nichts_einzusortieren_text(ordner))
            return
        z = ft_zahlen.zahl
        # JJJJ\MM[\Videos]\Datei; Schritt 378: im eigenen Video-Ordner <Ordner>\JJJJ\MM\Datei
        # Schritt 398: ist der Bilderordner selbst „2026\\12“, beginnt das Ziel nicht mit dem Jahr
        vor = db.wurzel_datum(ordner)
        jahre = [vor[0]] if vor else sorted({os.path.normpath(os.path.relpath(p["Neu"], db.extern_wurzel(p, ordner) or ordner)
                                         if db.ist_extern(p) else p["Neu"]).split(os.sep)[0] for p in plan})
        text = _sb_text("einsortieren_text", anzahl=len(plan), jahre=", ".join(jahre[:8]) + (" …" if len(jahre) > 8 else ""),
                        aufbau=db.aufbau_text())
        if vor:
            # Schritt 399 (Nutzertest 16.12.2026): ist der Bilderordner selbst „2026\\12“, das echte Ziel nennen -
            # „in 10 Unterordner von „2026\\12“: 01, 03, 05 …“ statt „nach „Jahr\\Monat\\Tag““
            unter = sorted({os.path.dirname(os.path.normpath(p["Neu"])) for p in plan if not db.ist_extern(p)})
            if unter and unter[0]:
                text = _sb_text("einsortieren_unter", anzahl=len(plan), ordner=os.path.join(*vor), unter=z(len(unter)),
                                liste=", ".join(unter[:12]) + (" …" if len(unter) > 12 else ""))
            elif unter == [""]:
                text = _sb_text("einsortieren_direkt", anzahl=len(plan), ordner=os.path.join(*vor))
        # Schritt 269 (Code-Prüfung): ein Wechsel der Ordnertiefe ordnet vorhandene Datumsordner um - die Rückfrage
        # sagt, wie viele Dateien das betrifft (vorher nur „N Dateien werden verschoben“)
        umgeordnet = sum(1 for p in plan if os.sep in os.path.normpath(p["Alt"]))
        if umgeordnet == len(plan):                     # Nutzer 05.12.2026: nicht „142 … Davon 142 …“
            text += _sb_text("struktur_umgeordnet_alle")
        elif umgeordnet:
            text += _sb_text("struktur_umgeordnet", anzahl=umgeordnet)
        extern = [p for p in plan if db.ist_extern(p)]                       # Schritt 378
        if extern:
            text += _sb_text("struktur_videos_extern", anzahl=len(extern),
                             ziel=db.extern_wurzel(extern[0], ordner) or db.EINSORTIEREN_VIDEO_ZIEL)
        if not fragen:
            # Schritt 399: im Stil der übrigen Rückfragen (Windows brach „Jahr\\Monat“ mitten im Begriff um)
            kopf = _sb_text("struktur_erstellt", "kopf")
            erster, *weitere = [t.strip() for t in text.split("\n\n") if t.strip()]
            abschnitte = [("ordner", (_sb_text("fragen", "ordner", ordner=gui_texte.kurzer_pfad(ordner)), ordner)),
                          ("text", erster),
                          ("punkte", [(True, t) for t in weitere] + [(False, _sb_text("struktur_erstellt", "nichts_geaendert"))]),
                          ("klein", _sb_text("struktur_erstellt", "einzelheiten"))]
            gui_dialoge.waehle_knopf(self.root, gui_dialoge.abschnitte_text(kopf, abschnitte),
                                     [(_sb_knopf("plan_oeffnen")[0], "plan"), (ft_sprache.text("allgemein", "ok"), None)],
                                     kopf=kopf, kopf_farbe=gui_dialoge.REITER_FARBE, symbol="information", fokus=1,
                                     abschnitte=abschnitte, primaer=1,
                                     oeffnen={"plan": self.dateinamen_plan_oeffnen})           # Schritt 401
            return
        hinweis = gui_texte.gesichter_hinweis_umbenennen(ordner, plan, verschieben=True).strip()
        if self._bereinigen_frage("struktur", ordner, [("info", text.strip()), ("ansehen", hinweis)]):
            self._starte_aufgabe(self._plan_verbraucht(db.los, ordner), _sb_text("aufgabe", "struktur"))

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
        if stand["lose"] and stand.get("wurzel_datum"):                        # Schritt 398
            text = _sb_text("nichts_einzusortieren", "ist_datumsordner", ordner=stand["wurzel_datum"])
        elif stand["lose"]:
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
        if ordner and db.VIDEOS_VERSCHIEBEN and db.VIDEO_ZIEL and not self._video_ziel_ok(db.VIDEO_ZIEL):    # Schritt 377
            return
        if ordner:
            self._starte_aufgabe(self._plan_erstellen("namen", db.erstelle_plan, ordner), _sb_text("aufgabe", "plan"),
                                 nach_ende=lambda: self._plan_meldung(ordner))

    def _plan_meldung(self, ordner):
        """Kurzes Ergebnis nach 'Plan erstellen' - auch wenn das Ausgabefenster klein ist."""
        plan = self._plan_lesen(ordner)
        if plan is None:
            return
        if plan:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("plan_erstellt", umfang=gui_texte.plan_umfang(plan)))
        else:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("nichts_umzubenennen"))

    def dateinamen_umbenennen(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        if db.VIDEOS_VERSCHIEBEN and db.VIDEO_ZIEL and not self._video_ziel_ok(db.VIDEO_ZIEL):          # Schritt 377
            return

        def fragen():
            plan = self._plan_lesen(ordner)
            if plan is None:
                return
            if not plan:
                messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("nichts_umzubenennen"))
                return
            if self._bereinigen_frage("umbenennen", ordner, [("info", gui_texte.plan_umfang(plan).strip()),
                                                             ("ansehen", gui_texte.gesichter_hinweis_umbenennen(ordner, plan).strip())]):
                self._starte_aufgabe(self._plan_verbraucht(db.los, ordner), _sb_text("aufgabe", "umbenennen"),
                                     nach_ende=lambda: self._videos_meldung(ordner))
        self._starte_aufgabe(self._plan_erstellen("namen", db.erstelle_plan, ordner), _sb_text("aufgabe", "plan"),
                             nach_ende=fragen)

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
        extern = sorted({db.extern_wurzel(z, ordner) or "" for z in verschoben if db.ist_extern(z)} - {""})
        if extern:                                  # Schritt 377: eigener Video-Ordner - diesen nennen und öffnen
            ziel, knopf = extern[0], _sb_text("video_ziel_oeffnen")
            wo = _sb_text("videos_wo_extern", ziel=ziel)
        else:
            ziel = ziele[0] if len(ziele) == 1 else ordner
            knopf = _sb_text("videos_ordner_oeffnen") if len(ziele) == 1 else _sb_text("bilderordner_oeffnen")
            wo = (_sb_text("videos_wo_einer", ziel=ziel) if len(ziele) == 1 else
                  _sb_text("videos_wo_viele", anzahl=ft_zahlen.zahl(len(ziele))))
        gui_dialoge.waehle_knopf(self.root, _sb_text("videos_meldung", anzahl=len(verschoben), wo=wo),
                                 [(knopf, "oeffnen"), (ft_sprache.text("allgemein", "ok"), None)],
                                 kopf=_sb_text("videos_kopf"), kopf_farbe=gui_system.OK_GRUEN, symbol="information",
                                 fokus=1, oeffnen={"oeffnen": lambda: gui_system.oeffne(ziel)})     # Schritt 401

    def dateinamen_rueckgaengig(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        if not db.letztes_log(ordner):
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("kein_rueckgaengig"))
            return
        if self._bereinigen_frage("rueckgaengig", ordner, []):
            self._starte_aufgabe(self._plan_verbraucht(db.zurueck, ordner), _sb_text("aufgabe", "rueckgaengig"))

    def dateinamen_plan_oeffnen(self):
        ordner = self._ordner()
        pfad = db.plan_datei(ordner) if ordner and os.path.isdir(ordner) else None
        if pfad and os.path.isfile(pfad):
            gui_system.oeffne(pfad)
        else:
            messagebox.showwarning(gui_einstellungen.TITEL, _sb_text("kein_plan"))

    # ---------- Alte Berichte aufräumen (Schritt 63; Knopf seit Schritt 158 in „Rückgängig & Aufräumen“) ----------
    def berichte_aufraeumen(self):
        """Alte CSV-Berichte (Schritt 63) und Lauf-Übersichten (Schritt 328, Nutzer 13.12.2026: „mit Rücksprache, ob alle
        oder nur die älteren - die neuesten bleiben“) in den Papierkorb. Erst planen und anzeigen, dann fragen."""
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        ergebnis = {}

        def planen():
            ergebnis["liste"] = db.zeige_berichte_plan(ordner)
            ergebnis["aeltere"], bleiben = ft_uebersicht.plane_uebersichten_loeschen(ordner, nur_aeltere=True)
            ergebnis["alle"] = sorted(ergebnis["aeltere"] + bleiben)
            if ergebnis["alle"]:
                print(ft_sprache.text("uebersicht", "plan_uebersichten", anzahl=ft_zahlen.zahl(len(ergebnis["alle"])),
                                      aeltere=ft_zahlen.zahl(len(ergebnis["aeltere"]))))

        def fragen():
            if "alle" not in ergebnis:                          # Schritt 411: Fehler ist nicht „keine Berichte“
                messagebox.showerror(gui_einstellungen.TITEL, _sb_text("plan_gescheitert"))
                return
            liste = ergebnis.get("liste") or []
            aeltere, alle = ergebnis.get("aeltere") or [], ergebnis.get("alle") or []
            if not liste and not alle:
                messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("keine_berichte"))
                return
            if not alle:
                if not self._bereinigen_frage("berichte", ordner,
                                              [("info", _sb_text("fragen", "berichte", "text", anzahl=len(liste)))]):
                    return
                html = []
            else:
                html = self._uebersichten_frage(ordner, liste, aeltere, alle)
                if html is None:
                    return
            weg = liste + [{"Ordner": os.path.dirname(p), "Datei": os.path.basename(p), "Grund": ""} for p in html]

            def aufraeumen():
                gui_problemfotos.problemfotos_merken(liste)
                db.berichte_aufraeumen(ordner, weg)
            self._starte_aufgabe(aufraeumen, _sb_text("aufgabe", "berichte"))
        self._starte_aufgabe(planen, _sb_text("aufgabe", "berichte_plan"), nach_ende=fragen)

    def _uebersichten_frage(self, ordner, liste, aeltere, alle):
        """Schritt 328: Rückfrage mit Wahl „Ältere aufräumen“ (je Ordner bleibt die neueste Übersicht) oder „Alle
        Übersichten löschen“. Gibt die Übersichten zurück, die in den Papierkorb sollen - None = Abbrechen."""
        teile = [("ordner", (_sb_text("fragen", "ordner", ordner=gui_texte.kurzer_pfad(ordner)), ordner))]
        if liste:
            teile.append(("info", _sb_text("fragen", "berichte", "text", anzahl=len(liste))))
        teile.append(("info", _sb_text("fragen", "berichte", "uebersichten", anzahl=len(alle)) + " "
                      + (_sb_text("fragen", "berichte", "uebersichten_aeltere", anzahl=len(aeltere)) if aeltere
                         else _sb_text("fragen", "berichte", "keine_aelteren"))))
        teile.append(("ok", _sb_text("fragen", "berichte", "sicher")))
        optionen = []
        if aeltere or liste:
            optionen.append((_sb_text("fragen", "berichte", "knopf_aeltere"), "aeltere"))
        optionen.append((_sb_text("fragen", "berichte", "knopf_alle"), "alle"))
        optionen.append((ft_sprache.text("allgemein", "abbrechen"), None))
        text = gui_dialoge.abschnitte_text(_sb_text("fragen", "berichte", "kopf_uebersichten"), teile)
        wahl = gui_dialoge.waehle_knopf(self.root, text, optionen, kopf=_sb_text("fragen", "berichte", "kopf_uebersichten"),
                                        kopf_farbe=gui_dialoge.REITER_FARBE, symbol="question", fokus=0,
                                        abschnitte=teile, primaer=0)
        if wahl == "aeltere":
            return list(aeltere)
        if wahl == "alle":
            return list(alle)
        return None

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
