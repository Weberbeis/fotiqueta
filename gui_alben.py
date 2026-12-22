"""Fotiqueta: Fenster „Alben“ im Tag-Editor (Schritt 329).

Ein Album ist ein Tag in der Datei („Album/Italien 2024“, ft_alben) - programmunabhängig und dauerhaft. Hier:
markierte Fotos einem Album hinzufügen oder herausnehmen (vorgemerkt wie jede Änderung im Tag-Editor, geschrieben mit
„In ausgewählte Fotos schreiben“), die Fotos eines Albums zeigen und das Album exportieren (Kopien in einen eigenen
Ordner, Standard: Downloads - fragt jedes Mal nach dem Ziel, warnt, wenn das Ziel im Bilderordner liegt).

Teil der Oberfläche (Fotiqueta.py). Namen anderer Module als gui_modul.NAME (jeder Name in genau einem Modul).
"""
import os
import threading
import Fotiqueta_kern as ft
import ft_zahlen
import ft_sprache
import ft_alben
import ft_tageditor
import ft_ordnerangaben               # Schritt 350: Alben aus den Ordner-Angaben in der Auswahlliste
import ft_verknuepfung                # Schritt 502: Fotiqueta Albums über seine Verknüpfung finden
import uebergabe                      # Schritt 502: Übergabe an Fotiqueta Albums - nur der Ordner, nie Zugangsdaten
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = ttk = filedialog = messagebox = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_stil


def _ab_text(*pfad, **werte):
    """Texte des Fensters „Alben“ (sprachen\\<kürzel>\\alben.json)."""
    return ft_sprache.text("alben", *pfad, **werte)


class AlbenFenster:
    """Kleines Fenster über dem Tag-Editor: Album wählen oder neu eingeben, markierte Fotos hinzufügen/entfernen,
    Fotos des Albums zeigen, Album exportieren."""

    def __init__(self, editor):
        self.editor = editor
        self.export_arbeit = None
        self.fenster = d = tk.Toplevel(editor.fenster)
        d.withdraw()
        d.title(_ab_text("titel"))
        d.transient(editor.fenster)
        d.resizable(False, False)
        S = gui_stil
        S.karten_stil(d)
        r = ttk.Frame(d, padding=(16, 14, 16, 12))
        r.pack(fill="both", expand=True)
        r.columnconfigure(1, weight=1)
        tk.Label(r, text=_ab_text("kopf"), font=(S.SCHRIFT, 13, "bold"), fg=S.TITEL_BLAU,
                 bg=str(ttk.Style().lookup("TFrame", "background")) or S.KARTE).grid(row=0, column=0, columnspan=3,
                                                                                   sticky="w")
        ttk.Label(r, text=_ab_text("erklaerung", zweig=ft_alben.album_zweig()), foreground=S.GRAU, wraplength=460,
                  justify="left").grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 10))
        ttk.Label(r, text="✎ " + _ab_text("album_label")).grid(row=2, column=0, sticky="w", padx=(0, 6))
        self.name = tk.StringVar()
        self.box = ttk.Combobox(r, textvariable=self.name, width=36, style="Eingabe.TCombobox")
        self.box.grid(row=2, column=1, columnspan=2, sticky="ew")
        self.box.bind("<<ComboboxSelected>>", lambda e: self.ausgewaehlt())
        self.box.bind("<KeyRelease>", lambda e: self.zeige_stand())
        gui_dialoge.Hinweis(self.box, _ab_text("album_hinweis"))
        self.stand = ttk.Label(r, text="", foreground=S.GRAU, wraplength=460, justify="left")
        self.stand.grid(row=3, column=0, columnspan=3, sticky="w", pady=(6, 10))
        z1 = ttk.Frame(r)
        z1.grid(row=4, column=0, columnspan=3, sticky="w")
        self.knoepfe = {}
        for schl, befehl, stil in (("hinzufuegen", self.hinzufuegen, "Primaer.TButton"),
                                   ("entfernen", self.entfernen, "TButton"), ("zeigen", self.zeigen, "TButton")):
            b = ttk.Button(z1, text=_ab_text("knoepfe", schl, "text"), command=befehl, style=stil)
            b.pack(side="left", padx=(0, 8))
            gui_dialoge.Hinweis(b, _ab_text("knoepfe", schl, "hinweis"))
            self.knoepfe[schl] = b
        z2 = ttk.Frame(r)
        z2.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        b = ttk.Button(z2, text=_ab_text("knoepfe", "exportieren", "text"), command=self.exportieren)
        b.pack(side="left")
        gui_dialoge.Hinweis(b, _ab_text("knoepfe", "exportieren", "hinweis"))
        self.knoepfe["exportieren"] = b
        b = ttk.Button(z2, text=_ab_text("knoepfe", "umbenennen", "text"), command=self.umbenennen)   # Schritt 364
        b.pack(side="left", padx=(8, 0))
        gui_dialoge.Hinweis(b, _ab_text("knoepfe", "umbenennen", "hinweis"))
        self.knoepfe["umbenennen"] = b
        # Schritt 502 (Nutzer 19.12.2026): Übergabe an Fotiqueta Albums - nur dieses Programm spricht mit Diensten
        b = ttk.Button(z2, text=_ab_text("knoepfe", "cloud", "text"), command=self.mit_cloud)
        b.pack(side="left", padx=(8, 0))
        gui_dialoge.Hinweis(b, _ab_text("knoepfe", "cloud", "hinweis"))
        self.knoepfe["cloud"] = b
        ttk.Button(z2, text=_ab_text("knoepfe", "schliessen", "text"), command=self.schliessen).pack(side="right")
        d.bind("<Escape>", lambda e: self.schliessen())
        d.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.aktualisieren()
        gui_dialoge.fenster_mittig(d, editor.fenster)
        d.deiconify()
        self.box.focus_set()

    # ---------- Daten
    def bekannte(self):
        """{Schlüssel: Anzahl} aller Alben und Unteralben der eingelesenen Fotos (mit vorgemerkten Änderungen; ein
        Unteralbum zählt beim übergeordneten mit)."""
        return ft_alben.alben_im_bestand(
            {"TagsList": [ft_alben.album_zweig() + "/" + k for k in ft_tageditor.editor_alben(info, self.editor.aenderung.get(p))]}
            for p, info in self.editor.fotos.items())

    def ordner_alben(self):
        """Schritt 350 (Nutzer 13.12.2026: „Großglockner“ stand links unter „Ordner-Angaben“, in der Auswahl aber nie):
        Alben, die über Ordner-Angaben für die eingelesenen Ordner gelten (eigene und geerbte) - aus den kleinen
        Angaben-Dateien, ohne Fotos zu lesen."""
        ordner = {os.path.dirname(p) for p in self.editor.fotos}
        if self.editor.ordner:
            ordner.add(self.editor.ordner)
        erg = []
        for o in sorted(ordner):
            for k in ft_ordnerangaben.ordner_angaben_fuer_foto(os.path.join(o, "x.jpg")).get("alben", []):
                if k.lower() not in {x.lower() for x in erg}:
                    erg.append(k)
        return erg

    def schluessel_aus_eingabe(self):
        """Album-Schlüssel aus dem Feld - auch für Einträge „Name – nur Ordner-Angabe …“ der Liste."""
        text = self.name.get()
        return getattr(self, "_anzeige", {}).get(text) or ft_alben.album_schluessel(text)

    def ausgewaehlt(self):
        """Eintrag der Liste gewählt: im Feld nur der Name (ohne Zusatz „nur Ordner-Angabe“)."""
        k = getattr(self, "_anzeige", {}).get(self.name.get())
        if k:
            self.name.set(ft_alben.album_anzeige_lang(k))
        self.zeige_stand()

    def fotos_im_album(self, name, nur_geschrieben=False):
        """Fotos im Album (oder einem seiner Unteralben)."""
        schl = ft_alben.album_schluessel(name)
        erg = []
        for p in self.editor.reihenfolge:
            info = self.editor.fotos[p]
            alben = info.get("alben", []) if nur_geschrieben else \
                ft_tageditor.editor_alben(info, self.editor.aenderung.get(p))
            if ft_alben.ist_im_album(alben, schl):
                erg.append(p)
        return erg

    def aktualisieren(self):
        bekannt = self.bekannte()
        # Schritt 350: dazu die Alben aus den Ordner-Angaben, die noch in keinem eingelesenen Foto stehen - gekennzeichnet
        in_fotos = {k.lower() for k in bekannt}
        nur_angabe = [k for k in self.ordner_alben() if k.lower() not in in_fotos]
        self._anzeige = {_ab_text("nur_angabe", album=ft_alben.album_anzeige_lang(k)): k for k in nur_angabe}
        self.box.configure(values=[ft_alben.album_anzeige_lang(k) for k in bekannt] + list(self._anzeige))
        if not self.name.get() and bekannt:
            sel = self.editor.gewaehlt()
            gemeinsam = None
            for p in sel:
                a = {x.lower() for x in ft_tageditor.editor_alben(self.editor.fotos[p], self.editor.aenderung.get(p))}
                gemeinsam = a if gemeinsam is None else gemeinsam & a
            vorschlag = next((n for n in bekannt if gemeinsam and n.lower() in gemeinsam), "")
            self.name.set(ft_alben.album_anzeige_lang(vorschlag))
        self.zeige_stand()

    def zeige_stand(self):
        z = ft_zahlen.zahl
        name = self.schluessel_aus_eingabe()
        markiert = len(self.editor.auswahl)
        if not markiert:
            # Nutzer-Bild 13.12.2026: „0 Fotos markiert“ und alles grau - sagen, was zuerst zu tun ist
            self.stand.configure(text=_ab_text("stand_keine_markiert"))
        elif not name:
            self.stand.configure(text=_ab_text("stand_leer", markiert=z(markiert)))
        else:
            im = len(self.fotos_im_album(name))
            self.stand.configure(text=_ab_text("stand", album=ft_alben.album_anzeige_lang(name), anzahl=im,
                                               markiert=z(markiert)))
        # Schritt 374 (Knopf-Regel, Schritt 338): nur bedienbar, wenn sich etwas ändern würde - „Hinzufügen“, solange ein
        # markiertes Foto noch nicht im Album ist, „Herausnehmen“, solange eines drin ist (vorher blieb „Hinzufügen“
        # nach dem Klick blau, obwohl schon alle markierten Fotos im Album waren)
        rein = raus = False
        if name:
            low = ft_alben.album_schluessel(name).lower()
            for p in self.editor.auswahl:
                alben = ft_tageditor.editor_alben(self.editor.fotos[p], self.editor.aenderung.get(p))
                rein = rein or low not in {x.lower() for x in alben}
                raus = raus or ft_alben.ist_im_album(alben, low)
        self.knoepfe["hinzufuegen"].configure(state="normal" if rein else "disabled",
                                              style="Primaer.TButton" if rein else "TButton")
        self.knoepfe["entfernen"].configure(state="normal" if raus else "disabled")
        for schl in ("zeigen", "exportieren"):
            self.knoepfe[schl].configure(state="normal" if name and self.fotos_im_album(name) else "disabled")
        # Schritt 364: umbenennen, wenn das Album in Fotos oder Ordner-Angaben vorkommt
        da = bool(name) and (bool(self.fotos_im_album(name)) or any(
            ft_alben.ist_im_album([k], name) for k in self.ordner_alben()))
        self.knoepfe["umbenennen"].configure(state="normal" if da else "disabled")

    def _name(self):
        """Album-Schlüssel aus der Eingabe („Venezuela/2019“ → „Venezuela/Venezuela 2019“) - oder Hinweis."""
        name = self.schluessel_aus_eingabe()
        if not name:
            messagebox.showwarning(gui_einstellungen.TITEL, _ab_text("kein_name"), parent=self.fenster)
        return name

    # ---------- Aktionen
    def hinzufuegen(self):
        name = self._name()
        if not name or not self.editor.auswahl:
            return
        for p in self.editor.auswahl:
            ft_tageditor.editor_album_hinzufuegen(self.editor.fotos[p], self.editor.aend(p), name)
        self.name.set(ft_alben.album_anzeige_lang(name))
        self.editor.geaendert()
        self.aktualisieren()

    def entfernen(self):
        name = self._name()
        if not name or not self.editor.auswahl:
            return
        for p in self.editor.auswahl:
            ft_tageditor.editor_album_entfernen(self.editor.fotos[p], self.editor.aend(p), name)
        self.editor.geaendert()
        self.aktualisieren()

    def umbenennen(self):
        """Schritt 364 (Nutzer 13.12.2026: „Wenn es einfach ist, bauen wir Umbenennen ein – das vermeidet Fehler vom
        Benutzer“): Album samt Unteralben umbenennen - in allen eingelesenen Fotos (gleich geschrieben, mit Sicherung)
        und in den Ordner-Angaben, die es enthalten. Vorher eine Rückfrage mit Anzahl und Ordnern."""
        alt = self._name()
        if not alt:
            return
        anzeige = ft_alben.album_anzeige_lang(alt)
        e = self.editor
        # Schritt 375 (externe Prüfung M2): erst prüfen, ob geschrieben werden kann - vorher wurden die Ordner-Angaben
        # schon umbenannt, und erst danach lehnte das Schreiben der Fotos ab (Lauf läuft, Einstellung ungültig)
        if e.app.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _ab_text("umbenennen", "lauf_laeuft"), parent=self.fenster)
            return
        fehler = gui_einstellungen.uebernehme_einstellungen(e.app.werte(), pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _ab_text("umbenennen", "korrigieren",
                                                                   liste="\n- ".join(fehler)), parent=self.fenster)
            return
        neu = self.neuer_name_fragen(alt)
        if not neu:
            return
        fotos = [p for p in e.reihenfolge
                 if ft_alben.ist_im_album(ft_tageditor.editor_alben(e.fotos[p], e.aenderung.get(p)), alt)]
        wurzel = getattr(e, "start", None) or e.ordner
        ordner = ft_ordnerangaben.ordner_angaben_album_umbenennen(wurzel, alt, neu) if wurzel else []
        if not fotos and not ordner:
            return
        abschnitte = [("punkte", [(True, _ab_text("umbenennen", "von_nach", alt=anzeige,
                                                  neu=ft_alben.album_anzeige_lang(neu)))])]
        if fotos:
            abschnitte.append(("info", _ab_text("umbenennen", "fotos", anzahl=len(fotos))))
        if ordner:
            abschnitte.append(("info", _ab_text("umbenennen", "angaben", liste=", ".join(
                os.path.basename(o.rstrip("\\/")) or o for o in ordner))))
        abschnitte.append(("klein", _ab_text("umbenennen", "nur_eingelesen")))
        sicherung, farbe = gui_dialoge.sicherung_teil(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
        if fotos:
            abschnitte.append(("klein", sicherung))
        knopf = _ab_text("umbenennen", "knopf_fotos", anzahl=len(fotos)) if fotos else _ab_text("umbenennen", "knopf")
        if not gui_dialoge.rueckfrage(self.fenster, _ab_text("umbenennen", "kopf"), abschnitte, knopf, farbe=farbe):
            return
        if ordner:
            try:
                ft_ordnerangaben.ordner_angaben_album_umbenennen(wurzel, alt, neu, speichern=True)
                ft_ordnerangaben.ordner_angaben_stand_leeren()
            except OSError as fehler:
                messagebox.showerror(gui_einstellungen.TITEL, _ab_text("umbenennen", "fehler", fehler=fehler),
                                     parent=self.fenster)
                return
            try:
                e.oa_laden()
            except (AttributeError, tk.TclError):
                pass
            try:                                          # Schritt 365: offenes Fenster „Ordner-Angaben“ nachziehen
                e.app.ordner_angaben_punkte_auffrischen()
            except (AttributeError, tk.TclError):
                pass
        for p in fotos:
            ft_tageditor.editor_album_umbenennen(e.fotos[p], e.aend(p), alt, neu)
        self.name.set(ft_alben.album_anzeige_lang(neu))
        e.geaendert()
        self.aktualisieren()
        if fotos:
            e.schreiben(bestaetigt=True, pfade=fotos)          # gleich in die Dateien - Ergebnis meldet der Tag-Editor

    def neuer_name_fragen(self, alt):
        """Schritt 367 (Nutzer 13.12.2026: statt des Windows-Fensters mit „OK/Cancel“): kleines Fenster im Programmstil
        (gui_stil.namen_fragen) - „Weiter“ grau, solange der Name leer oder unverändert ist. Gibt den neuen
        Album-Schlüssel zurück oder None."""
        def pruefen(text):
            n = ft_alben.album_schluessel(text)
            return n if n and n.lower() != str(alt).lower() else None
        return gui_stil.namen_fragen(self.fenster, _ab_text("umbenennen", "kopf"),
                                     _ab_text("umbenennen", "bisher", album=ft_alben.album_anzeige_lang(alt)),
                                     _ab_text("umbenennen", "neu_label"), ft_alben.album_anzeige_lang(alt),
                                     _ab_text("umbenennen", "weiter"), pruefen, hinweis=_ab_text("album_hinweis"))

    def zeigen(self):
        name = self._name()
        if name:
            self.editor.album_filter(name)
            self.zeige_stand()

    def exportieren(self):
        """Fotos des Albums (so wie sie in den Dateien stehen) als Kopie in einen Ordner - Ziel jedes Mal wählen."""
        name = self._name()
        if not name or self.export_arbeit:
            return
        pfade = self.fotos_im_album(name, nur_geschrieben=True)
        offen = len(self.fotos_im_album(name)) - len(pfade)
        anzeige = ft_alben.album_anzeige(name)
        if not pfade:
            messagebox.showwarning(gui_einstellungen.TITEL, _ab_text("export_nichts", album=anzeige), parent=self.fenster)
            return
        basis = filedialog.askdirectory(title=_ab_text("export_ziel_titel", album=anzeige), initialdir=gui_system.download_ordner(),
                                        parent=self.fenster, mustexist=True)
        if not basis:
            return
        ziel = ft_alben.export_ordner(basis, name)
        bilder = self.editor.app._ordner() if hasattr(self.editor.app, "_ordner") else ""
        abschnitte = [("ordner", (_ab_text("export_ziel", ordner=ziel), ziel)),
                      ("info", _ab_text("export_info", anzahl=len(pfade)))]
        if offen:
            abschnitte.append(("ansehen", _ab_text("export_offen", anzahl=offen)))
        im_archiv = ft_alben.ist_innerhalb(ziel, bilder) or ft_alben.ist_innerhalb(ziel, self.editor.start)
        if im_archiv:
            abschnitte.append(("fehler", _ab_text("export_im_archiv")))
        else:
            abschnitte.append(("ok", _ab_text("export_sicher")))
        if not gui_dialoge.rueckfrage(self.fenster, _ab_text("export_kopf", album=anzeige), abschnitte,
                                      _ab_text("export_knopf"), farbe=gui_stil.ROT if im_archiv else None,
                                      symbol="warning" if im_archiv else "question", fokus=1 if im_archiv else 0):
            return
        stand = {"nr": 0, "erg": None, "fehler": None}

        def arbeit():
            try:
                stand["erg"] = ft_alben.album_exportieren(pfade, basis, name,
                                                          fortschritt=lambda nr, g: stand.update(nr=nr))
            except Exception as e:
                stand["fehler"] = e

        def abholen():
            try:
                if not self.fenster.winfo_exists():
                    return
            except tk.TclError:
                return
            if self.export_arbeit.is_alive():
                self.stand.configure(text=_ab_text("export_laeuft", nr=ft_zahlen.zahl(stand["nr"]),
                                                   gesamt=ft_zahlen.zahl(len(pfade))))
                self.fenster.after(200, abholen)
                return
            self.export_arbeit = None
            self.knoepfe["exportieren"].configure(state="normal")
            self.zeige_stand()
            if stand["fehler"]:
                messagebox.showerror(gui_einstellungen.TITEL, _ab_text("export_fehler", fehler=stand["fehler"]),
                                     parent=self.fenster)
                return
            e = stand["erg"]
            teile = [("info", _ab_text("export_ergebnis", kopiert=e["kopiert"], schon=e["schon_da"]))]
            if e["fehler"]:
                teile.append(("fehler", _ab_text("export_fehlerliste", anzahl=len(e["fehler"]),
                                                 liste="\n".join(f"{os.path.basename(p)}: {t}"
                                                                 for p, t in e["fehler"][:5]))))
            gui_dialoge.waehle_knopf(self.fenster, gui_dialoge.abschnitte_text(_ab_text("export_fertig"), teile),
                                     [(_ab_text("export_oeffnen"), "oeffnen"),
                                      (ft_sprache.text("allgemein", "ok"), None)],
                                     kopf=_ab_text("export_fertig"),
                                     kopf_farbe=gui_stil.ROT if e["fehler"] else gui_stil.GRUEN,
                                     symbol="ampel_rot" if e["fehler"] else "ampel_gruen", abschnitte=teile,
                                     primaer=0, oeffnen={"oeffnen": lambda: gui_system.oeffne(e["ziel"])})   # Schritt 401

        self.knoepfe["exportieren"].configure(state="disabled")
        self.export_arbeit = threading.Thread(target=arbeit, daemon=True, name="fotiqueta_schreibt_alben")
        self.export_arbeit.start()
        self.fenster.after(100, abholen)

    def mit_cloud(self, exe=None, senden=None):
        """Schritt 502: „Mit Cloud abgleichen …“ - Fotiqueta Albums mit dem Ordner des Tag-Editors öffnen (Richtung
        wählbar). GRENZE (Nutzer 19.12.2026): Fotiqueta übergibt nur Ordner, Ziel und Album (uebergabe.FELDER) - nie
        Zugangsdaten. Vorgemerkte Änderungen erst schreiben: Albums liest die Alben aus den Dateien.
        exe / senden: zum Testen statt Verknüpfung und Programmstart. -> Ziel, wenn übergeben, sonst None"""
        e = self.editor
        titel = _ab_text("cloud", "kopf")
        if e.app.lauf.laeuft():                  # nicht ausgeführt -> gelb (Regel 9, Schritt 440)
            messagebox.showwarning(titel, _ab_text("cloud", "laeuft"), parent=self.fenster)
            return None
        if e.aenderung:
            wahl = gui_dialoge.waehle_knopf(self.fenster, _ab_text("cloud", "offen", anzahl=len(e.aenderung)),
                                            [(_ab_text("cloud", "jetzt_schreiben"), "schreiben"),
                                             (ft_sprache.text("allgemein", "abbrechen"), None)],
                                            kopf=titel, kopf_farbe=gui_stil.TITEL_BLAU, symbol="information", primaer=0)
            if wahl == "schreiben":
                e.schreiben(alle=True)
            return None
        exe = exe or ft_verknuepfung.albums_exe()
        if not exe:
            wahl = gui_dialoge.waehle_knopf(self.fenster, _ab_text("cloud", "fehlt"),
                                            [(_ab_text("cloud", "installieren"), "installieren"),
                                             (ft_sprache.text("allgemein", "abbrechen"), None)],
                                            kopf=titel, kopf_farbe=gui_stil.TITEL_BLAU, symbol="information")
            if wahl == "installieren":
                gui_system.oeffne_adresse(ft.ALBUMS_URL)
            return None
        ordner = e.start
        abschnitte = [("text", _ab_text("cloud", "frage")), ("ordnerliste", [ordner]), ("text", _ab_text("cloud", "was")),
                      ("klein", _ab_text("cloud", "nur_ordner"))]
        ziel = gui_dialoge.waehle_knopf(
            self.fenster, gui_dialoge.abschnitte_text(titel, abschnitte),
            [(_ab_text("cloud", r), r) for r in uebergabe.PROGRAMME["albums"]["ziele"]]
            + [(ft_sprache.text("allgemein", "abbrechen"), None)], kopf=titel, kopf_farbe=gui_stil.TITEL_BLAU,
            symbol="question", abschnitte=abschnitte, primaer=0)
        if not ziel:
            return None
        try:
            (senden or uebergabe.senden)("fotiqueta", "albums", ordner, ziel=ziel,
                                         album=self.schluessel_aus_eingabe() or None, exe=exe)
        except (OSError, uebergabe.UebergabeFehler) as fehler:
            messagebox.showerror(titel, _ab_text("cloud", "fehler", grund=fehler), parent=self.fenster)
            return None
        return ziel

    def schliessen(self):
        try:
            self.fenster.destroy()
        except tk.TclError:
            pass
        if getattr(self.editor, "alben_fenster", None) is self:
            self.editor.alben_fenster = None
