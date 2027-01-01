"""Fotiqueta: Seite „Inhaltsverzeichnis“ unter NACHARBEIT (Schritt 560).

Nutzer 31.12.2026: „würde ich eine Funktion ‚in den jeweiligen Unterordner‘ wünschen. Sollte es nicht unter ‚Alben‘ im
Hauptmenü eine eigene Funktion dafür geben. Dann könnte man mehr Funktionen übersichtlich einbauen?“ - oben erstellen (Ordner,
je Unterordner eine Datei oder eine für alles, mit Vorschaubildern), unten, was es schon gibt (öffnen, aktualisieren, löschen).
Gelöscht werden nur die HTML-Dateien („klingt als ob man die Ordner löschen würde“). Die Logik steht in ft_verzeichnis.

Teil des Hauptfensters (App erbt SeiteVerzeichnis) - Namen eindeutig (test_v71).
"""
import os
import threading
import time
import dateinamen_bereinigen as db
import Fotiqueta_kern as ft
import ft_ausgabe
import ft_sprache
import ft_verknuepfung
import ft_verzeichnis
import ft_zahlen
try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    from tkinter import font as tkfont
except ImportError:                       # Tests ohne Oberfläche
    tk = ttk = filedialog = messagebox = tkfont = None
import gui_dialoge
import gui_einstellungen
import gui_stil
import gui_system
import gui_texte
import gui_uebersicht


def _sv_text(*pfad, **werte):
    """Texte der Seite „Inhaltsverzeichnis“ (sprachen\\<kürzel>\\seite_verzeichnis.json)."""
    return ft_sprache.text("seite_verzeichnis", *pfad, **werte)


OHNE_BILDER_BYTES = 900           # ungefähr je Foto ohne Vorschaubild (für die Größenangabe)
VERZEICHNIS_PHASEN = 2            # Fotos lesen, Dateien schreiben - EIN Balken


class SeiteVerzeichnis:
    """Seite „Inhaltsverzeichnis“ des Hauptfensters (Schritt 560)."""

    def baue_seite_verzeichnis(self, seite):
        S = gui_stil
        self.vz_anderer_ordner = ""                      # leer = Bilderordner
        self.vz_stand, self.vz_zeilen, self._vz_suche = None, {}, 0
        self._vz_warten = None
        seite.rowconfigure(1, weight=1)
        k = S.karte(seite, _sv_text("erstellen", "titel"), untertitel=_sv_text("erstellen", "untertitel"))
        k.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, S.px(12)))
        z = tk.Frame(k.innen, bg=S.KARTE)
        z.pack(fill="x", pady=(0, S.px(8)))
        self.vz_ordner_bild = S.ordner_symbol()
        self.vz_ordner_label = tk.Label(z, image=self.vz_ordner_bild, compound="left", font=(S.SCHRIFT, 9, "bold"), fg=S.TEXT,
                                        bg=S.KARTE, padx=S.px(6))
        self.vz_ordner_label.pack(side="left")
        self.vz_ordner_hinweis = gui_dialoge.Hinweis(self.vz_ordner_label, " ")
        self.vz_ordner_art = tk.Label(z, text=_sv_text("bilderordner"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE)
        self.vz_waehlen_knopf = S.Knopf(z, _sv_text("knoepfe", "waehlen", "text"), self.vz_ordner_waehlen,
                                        hinweis=_sv_text("knoepfe", "waehlen", "hinweis"))
        self.vz_waehlen_knopf.pack(side="left", padx=(S.px(12), 0))
        self.vz_zurueck_knopf = S.Knopf(z, _sv_text("knoepfe", "zurueck"), lambda: self.vz_ordner_setzen(""), art="leise",
                                        grund=S.KARTE)
        gemerkt = ft_verknuepfung.lies_merker(self.fenster_merker()).get("verzeichnis")
        gemerkt = gemerkt if isinstance(gemerkt, dict) else {}
        self.vz_art = tk.StringVar(value=gemerkt.get("art") if gemerkt.get("art") in ("start", "alles") else "start")
        self.vz_bilder = tk.BooleanVar(value=gemerkt.get("bilder") is not False)
        for art in ("start", "alles"):
            ttk.Radiobutton(k.innen, text=_sv_text("arten", art, "text"), value=art, variable=self.vz_art).pack(anchor="w")
            tk.Label(k.innen, text=_sv_text("arten", art, "erklaerung"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE,
                     justify="left", wraplength=S.px(700)).pack(anchor="w", padx=(S.px(24), 0), pady=(0, S.px(4)))
        z = tk.Frame(k.innen, bg=S.KARTE)
        z.pack(anchor="w", pady=(S.px(2), 0))
        self.vz_bilder_haken = ttk.Checkbutton(z, text=_sv_text("bilder"), variable=self.vz_bilder)
        self.vz_bilder_haken.pack(side="left")
        self.vz_bilder_grund = tk.Label(z, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE)
        self.vz_bilder_grund.pack(side="left", padx=(S.px(8), 0))
        z = tk.Frame(k.innen, bg=S.KARTE)
        z.pack(anchor="w", pady=(S.px(10), 0))
        self.vz_erstellen_knopf = S.Knopf(z, _sv_text("knoepfe", "erstellen"), self.vz_erstellen, art="primaer")
        self.vz_erstellen_knopf.pack(side="left")
        self.vz_umfang = tk.Label(z, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE)
        self.vz_umfang.pack(side="left", padx=(S.px(12), 0))
        # 2) was es schon gibt
        k = S.karte(seite, _sv_text("liste", "titel"))
        k.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(0, S.px(12)))
        r = tk.Frame(k.innen, bg=S.KARTE)
        r.pack(fill="both", expand=True)
        r.columnconfigure(0, weight=1)
        r.rowconfigure(0, weight=1)
        ttk.Style().configure("Verzeichnis.Treeview", rowheight=tkfont.nametofont("TkDefaultFont").metrics("linespace") + 6)
        self.vz_baum = b = ttk.Treeview(r, columns=("ordner", "art", "fotos", "zeit"), show="headings", height=5,
                                        selectmode="extended", style="Verzeichnis.Treeview")
        messen = tkfont.nametofont("TkDefaultFont").measure
        arten = [_sv_text("liste", "arten", a) for a in ("start", "alles", "ordner", "alt", "cloud")]
        for sp, muster in (("ordner", ""), ("art", max(arten, key=messen)), ("fotos", "888.888"), ("zeit", "31.12.2026 00:00")):
            titel = _sv_text("liste", "spalten", sp)
            breite = 200 if sp == "ordner" else max(messen(muster), messen(titel)) + S.px(24)
            b.heading(sp, text=titel, anchor="e" if sp == "fotos" else "w")
            b.column(sp, width=breite, minwidth=40, stretch=sp == "ordner", anchor="e" if sp == "fotos" else "w")
        b.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(r, orient="vertical", command=b.yview)
        sb.grid(row=0, column=1, sticky="ns")
        b.configure(yscrollcommand=S.rollbalken_bei_bedarf(sb))
        b.bind("<<TreeviewSelect>>", lambda e: self.vz_knoepfe_zeigen())
        b.bind("<Double-1>", lambda e: self.vz_oeffnen() if b.identify_row(e.y) else None)
        b.bind("<Return>", lambda e: self.vz_oeffnen())
        b.bind("<Control-a>", lambda e: (b.selection_set(b.get_children()), "break")[1])
        self.vz_leer = tk.Label(r, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE)
        z = tk.Frame(k.innen, bg=S.KARTE)
        z.pack(anchor="w", pady=(S.px(8), 0))
        self.vz_listen_knoepfe = {}
        for schl, befehl, art in (("oeffnen", self.vz_oeffnen, "sekundaer"), ("aktualisieren", self.vz_aktualisieren, "sekundaer"),
                                  ("loeschen", self.vz_loeschen, "gefahr")):
            kn = S.Knopf(z, _sv_text("knoepfe", schl, "text"), befehl, art=art, hinweis=_sv_text("knoepfe", schl, "hinweis"))
            kn.pack(side="left", padx=(0, S.px(8)))
            self.vz_listen_knoepfe[schl] = kn
        for v in (self.vz_art, self.vz_bilder):
            v.trace_add("write", lambda *_: self.vz_gewaehlt())
        self.vars["BILD_ORDNER"].trace_add("write", lambda *_: self.root.after_idle(self._vz_bilderordner_neu))
        self.vz_ordner_setzen("", suchen=False)

    # ---------- Ordner und Stand
    def vz_ordner(self):
        return self.vz_anderer_ordner or self._ordner() or ""

    def vz_ordner_setzen(self, ordner, suchen=True, warten=0):
        eigen = self._ordner() or ""
        gleich = not ordner or os.path.normcase(os.path.abspath(ordner)) == os.path.normcase(os.path.abspath(eigen or "."))
        self.vz_anderer_ordner = "" if gleich and eigen else ordner
        jetzt = self.vz_ordner()
        self.vz_ordner_label.configure(text=gui_texte.kurzer_pfad(jetzt) or "–")
        self.vz_ordner_hinweis.text = jetzt
        S = gui_stil
        for w, an in ((self.vz_ordner_art, not self.vz_anderer_ordner), (self.vz_zurueck_knopf, bool(self.vz_anderer_ordner))):
            w.pack_forget()
            if an:
                w.pack(side="left", **({"before": self.vz_waehlen_knopf} if w is self.vz_ordner_art else {"padx": (S.px(8), 0)}))
        self._vz_suche += 1                               # eine noch laufende Suche gehört zum vorigen Ordner
        self.vz_stand = None
        self.vz_zeigen()
        if suchen:
            self.vz_suchen(warten)

    def _vz_bilderordner_neu(self):
        """Anderer Bilderordner: die Seite folgt ihm; gesucht wird erst, wenn sie zu sehen ist - und erst, wenn kurz nichts mehr
        getippt wurde (Schritt 561: bei jedem gültigen Zwischenstand, z. B. „D:\\“, startete eine eigene Suche)."""
        self.vz_ordner_setzen("", suchen=self.aktive_seite == "verzeichnis", warten=600)

    def vz_ordner_waehlen(self):
        neu = filedialog.askdirectory(parent=self.root, initialdir=self.vz_ordner() or None, title=_sv_text("ordner_waehlen"))
        if neu:
            self.vz_ordner_setzen(os.path.normpath(neu))

    def vz_suchen(self, warten=0):
        """Fotos zählen und vorhandene Dateien suchen - im Hintergrund; eine neue Suche beendet die vorige."""
        self._vz_suche += 1
        nr, ergebnis = self._vz_suche, {}
        if self._vz_warten:
            self.root.after_cancel(self._vz_warten)
            self._vz_warten = None
        if warten:
            self._vz_warten = self.root.after(warten, self.vz_suchen)
            return
        ordner = self.vz_ordner()
        self.vz_knoepfe_zeigen()
        if not ordner or not os.path.isdir(ordner):
            self.vz_stand = {"fotos": 0, "ordner": 0, "dateien": []}
            self.vz_zeigen()
            return

        def arbeit():
            try:
                ergebnis["stand"] = ft_verzeichnis.verzeichnis_stand(ordner, abbruch=lambda: nr != self._vz_suche)
            except Exception:
                ergebnis["stand"] = {"fotos": 0, "ordner": 0, "dateien": []}

        def holen():
            if nr != self._vz_suche:
                return
            if th.is_alive():
                self.root.after(150, holen)
                return
            self.vz_stand = ergebnis["stand"]
            self.vz_zeigen()
        th = threading.Thread(target=arbeit, daemon=True)
        th.start()
        self.root.after(50, holen)

    def vz_zeigen(self):
        stand, b = self.vz_stand, self.vz_baum
        markiert = {self.vz_zeilen[i]["pfad"] for i in b.selection() if i in self.vz_zeilen}
        b.delete(*b.get_children())
        self.vz_zeilen = {}
        for d in (stand or {}).get("dateien", ()):
            iid = b.insert("", "end", values=(
                _sv_text("liste", "dieser") if d["rel"] == "." else d["rel"], _sv_text("liste", "arten", d["art"] or "alt"),
                "" if d["fotos"] is None else ft_zahlen.zahl(d["fotos"]), ft_sprache.datum_zeit(
                    *time.strftime("%Y %m %d %H %M", time.localtime(d["zeit"])).split())))        # Schritt 561: je Sprache
            self.vz_zeilen[iid] = d
            if d["pfad"] in markiert:
                b.selection_add(iid)
        if self.vz_zeilen:
            self.vz_leer.place_forget()
        else:
            self.vz_leer.configure(text=_sv_text("liste", "laeuft" if stand is None else "keine"))
            self.vz_leer.place(relx=0.5, rely=0.6, anchor="center")
        self.vz_gewaehlt(merken=False)

    def vz_gewaehlt(self, merken=True):
        """Umfang, Häkchen „mit Vorschaubildern“ und Knöpfe passend zur Wahl; die Wahl wird gemerkt."""
        stand, art = self.vz_stand, self.vz_art.get()
        zu_viele = art == "alles" and bool(stand) and stand["fotos"] > ft_verzeichnis.ALLES_BILDER_HOECHSTENS
        self.vz_bilder_haken.state(["disabled" if zu_viele else "!disabled"])
        self.vz_bilder_grund.configure(text=_sv_text(
            "bilder_grenze", zahl=ft_zahlen.zahl(ft_verzeichnis.ALLES_BILDER_HOECHSTENS)) if art == "alles" else "")
        if stand is None:
            text = _sv_text("umfang", "laeuft")
        elif not stand["fotos"]:
            text = _sv_text("umfang", "keine")
        else:
            je = ft_verzeichnis.VORSCHAU_BYTES if self.vz_bilder.get() and not zu_viele else OHNE_BILDER_BYTES
            text = " · ".join((_sv_text("umfang", "fotos", anzahl=stand["fotos"]), _sv_text("umfang", "ordner", anzahl=stand["ordner"]),
                               _sv_text("umfang", "groesse", groesse=gui_uebersicht.groesse_text(stand["fotos"] * je))))
        self.vz_umfang.configure(text=text)
        self.vz_knoepfe_zeigen()
        if merken:
            ft_verknuepfung.schreibe_merker(self.fenster_merker(), verzeichnis={"art": art, "bilder": bool(self.vz_bilder.get())})

    def vz_knoepfe_zeigen(self):
        """Grau, was gerade nichts bewirkt."""
        laeuft = hasattr(self, "lauf") and self.lauf.laeuft()
        n = len(self.vz_baum.selection())
        self.vz_erstellen_knopf.sperren(laeuft or not (self.vz_stand and self.vz_stand["fotos"]))
        self.vz_listen_knoepfe["oeffnen"].sperren(n != 1)
        self.vz_listen_knoepfe["aktualisieren"].sperren(laeuft or not n)
        self.vz_listen_knoepfe["loeschen"].sperren(laeuft or not self.vz_zeilen)

    def _vz_markierte(self):
        return [self.vz_zeilen[i] for i in self.vz_baum.selection() if i in self.vz_zeilen]

    # ---------- Ausführen
    def vz_oeffnen(self):
        m = self._vz_markierte()
        if len(m) == 1:
            gui_system.oeffne(m[0]["pfad"])

    def vz_erstellen(self):
        ordner = self.vz_ordner()
        if ordner:
            self._vz_schreiben([(ordner, self.vz_art.get(), bool(self.vz_bilder.get()))], oeffnen=True)

    def vz_aktualisieren(self):
        m = self._vz_markierte()
        if m:
            self._vz_schreiben(lambda: ft_verzeichnis.auftraege_aktualisieren(m), oeffnen=len(m) == 1)

    def _vz_schreiben(self, auftraege, oeffnen):
        """auftraege: Liste oder Funktion, die sie liefert (im Hintergrund - liest Dateien)."""
        if not self._pruefung_vorbereiten():             # läuft schon etwas, ExifTool fehlt …
            return
        ergebnis, hier = {}, self.vz_ordner()
        oberster = os.path.abspath(self._ordner())       # bis dorthin wird eine Startseite gesucht (Link zurück)
        if not (os.path.normcase(os.path.abspath(hier)) + os.sep).startswith(os.path.normcase(oberster).rstrip(os.sep) + os.sep):
            oberster = hier
        uhr = {"schl": None, "start": 0.0, "letzte": 0.0, "rest": None}

        def stand(schl, phase, nr, gesamt):
            """Text und Balken: Teil x von 2 mit Restzeit dieses Teils (höchstens viermal je Sekunde)."""
            jetzt = time.time()
            if uhr["schl"] != schl:
                uhr.update(schl=schl, start=jetzt, letzte=0.0, rest=ft_zahlen.Restzeit())
                ft_ausgabe.zeile(_sv_text("lauf", schl), art="aufgabe", was="verzeichnis", teil="start",
                                 phase=(phase, VERZEICHNIS_PHASEN))
            if not gesamt or nr < gesamt and jetzt - uhr["letzte"] < 0.25:
                return
            uhr["letzte"] = jetzt
            text = _sv_text("lauf", schl + "_stand", nr=ft_zahlen.zahl(nr), gesamt=ft_zahlen.zahl(gesamt))
            if nr < gesamt:
                text += " · " + ft_sprache.text("seite_pruefen", "lauf", "teil", nr=phase + 1, gesamt=VERZEICHNIS_PHASEN)
                if jetzt - uhr["start"] >= 3 and nr:
                    text += " · " + ft_zahlen.restzeit_text(uhr["rest"].schaetze(jetzt - uhr["start"], nr, gesamt))
            ft_ausgabe.zeile(text, art="aufgabe", was="verzeichnis", teil=None, nr=nr, gesamt=gesamt)

        def abbruch():
            t0 = time.time()
            ende = self._pruefung_abbruch_oder_warten()
            if time.time() - t0 > 0.5:                   # Pause zählt nicht zur Restzeit
                uhr.update(start=uhr["start"] + time.time() - t0, rest=ft_zahlen.Restzeit())
            return ende

        def arbeit():
            stand("lesen", 0, 0, 0)
            try:
                e = ft_verzeichnis.verzeichnisse_erstellen(
                    auftraege() if callable(auftraege) else auftraege, oberster, lesen=lambda n, g: stand("lesen", 0, n, g),
                    schreiben=lambda n, g: stand("schreiben", 1, n, g), abbruch=abbruch)
            except (OSError, RuntimeError, ValueError) as f:     # Schritt 561: ExifTool gescheitert, Laufwerk weg …
                ergebnis["fehler"] = str(f)
                ft_ausgabe.zeile(_sv_text("fehler", fehler=f), stufe="fehler")
                return
            if e is None:
                ft_ausgabe.zeile(_sv_text("gestoppt"), stufe="warnung")
                return
            ergebnis["wert"] = e
            for o, f in e["fehler"][:50]:
                ft_ausgabe.zeile(f"{o}: {ft_verzeichnis.fehler_grund(f)}", stufe="fehler")
            if e["cloud"]:
                ft_ausgabe.zeile(_sv_text("cloud", anzahl=e["cloud"]), stufe="warnung")
            if e["ohne_bilder"]:
                ft_ausgabe.zeile(_sv_text("ohne_bilder", zahl=ft_zahlen.zahl(ft_verzeichnis.ALLES_BILDER_HOECHSTENS)), stufe="info")
            text = _sv_text("fertig", anzahl=e["anzahl"], groesse=gui_uebersicht.groesse_text(e["bytes"])) if e["anzahl"] else ""
            if e["unveraendert"]:                        # Schritt 561: was gleich geblieben ist, wird nicht neu geschrieben
                text += (" " if text else "") + _sv_text("unveraendert", anzahl=e["unveraendert"])
            ft_ausgabe.zeile(text or _sv_text("nichts"), art="ergebnis", fehler=len(e["fehler"]))

        def danach():
            e = ergebnis.get("wert")
            if ergebnis.get("fehler"):
                messagebox.showerror(gui_einstellungen.TITEL, _sv_text("fehler", fehler=ergebnis["fehler"]), parent=self.root)
            if e and e["fehler"]:
                messagebox.showwarning(gui_einstellungen.TITEL, _sv_text("nicht_alle", anzahl=len(e["fehler"]), liste="\n".join(
                    f"{o}: {ft_verzeichnis.fehler_grund(f)}" for o, f in e["fehler"][:5]) + ("\n…" if len(e["fehler"]) > 5 else "")), parent=self.root)
            if e and e["pfade"] and oeffnen:
                gui_system.oeffne(e["pfade"][0])
        self._vz_starten(arbeit, _sv_text("lauf", "aufgabe"), danach)

    def _vz_starten(self, arbeit, titel, danach):
        ft.ABBRUCH_ANGEFORDERT = False
        self._pruefung_bleibt = True                     # an den Fotos ändert sich nichts - „Ordner prüfen“ gilt weiter
        self._starte_aufgabe(arbeit, titel, nach_ende=danach, ausgabe="verzeichnis")
        self.aufgabe_mit_stopp()
        self.vz_knoepfe_zeigen()

    def vz_loeschen(self):
        """Nur die HTML-Dateien in den Papierkorb: die markierten, ohne Markierung alle der Liste."""
        dateien = self._vz_markierte() or list(self.vz_zeilen.values())
        if not dateien:
            return
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, ft_sprache.text("seite_pruefen", "fehler", "laeuft"))
            return
        ordner = self.vz_ordner()
        namen = sorted({os.path.basename(d["pfad"]) for d in dateien})
        teile = [("ordner", (gui_texte.kurzer_pfad(ordner), ordner)),
                 # Schritt 566: genau die Namen, die gelöscht werden - auch der von früher ohne „_“
                 ("info", _sv_text("loeschen", "was", datei=namen[0]) if len(namen) == 1
                  else _sv_text("loeschen", "was_beide", datei=ft_verzeichnis.VERZEICHNIS_DATEI, alt=ft_verzeichnis.VERZEICHNIS_DATEI_ALT)),
                 ("ok", _sv_text("loeschen", "bleibt")), ("klein", _sv_text("loeschen", "papierkorb"))]
        if not gui_dialoge.rueckfrage(self.root, _sv_text("loeschen", "kopf", anzahl=len(dateien)), teile,
                                      _sv_text("loeschen", "knopf"), farbe=gui_system.WARN_ROT, symbol="warning", fokus=1,
                                      gefahr=True):
            return
        liste = [{"Ordner": os.path.dirname(d["pfad"]), "Datei": os.path.basename(d["pfad"]), "Grund": "verzeichnis"} for d in dateien]
        self._vz_starten(lambda: db.berichte_aufraeumen(ordner, liste, abbruch=self._pruefung_abbruch_oder_warten),
                         _sv_text("loeschen", "aufgabe"), None)
