"""Fotiqueta: Fenster „Lauf-Übersicht“ (Schritt 328).

Zeigt einen Tagging-Lauf gut lesbar: oben die Zusammenfassung über alle Fotos (Zahlen, häufigste neue Tags,
Problemfotos), darunter je Foto Tags und Beschreibung vorher/nachher - neue Tags grün, entfernte rot durchgestrichen.
Je Foto: öffnen, im Explorer zeigen, im Tag-Editor öffnen. „Im Browser öffnen“ schreibt dieselbe Übersicht als
HTML-Datei neben den CSV-Bericht (auf Wunsch mit Vorschaubildern) und öffnet sie.
Die Logik steht in ft_uebersicht (ohne Fenster testbar); hier wird nur angezeigt und aufgerufen.

Teil der Oberfläche (Fotiqueta.py). Namen anderer Module werden als gui_modul.NAME angesprochen (jeder Name steht in
genau einem Modul).
"""
import os
import threading
import ft_zahlen
import ft_sprache
import ft_uebersicht
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = messagebox = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_stil
import gui_problemfotos


def _uf_text(*pfad, **werte):
    """Texte des Fensters „Lauf-Übersicht“ (sprachen\\<kürzel>\\uebersicht.json)."""
    return ft_sprache.text("uebersicht", *pfad, **werte)


def groesse_text(byte):
    """Dateigröße lesbar: „850 KB“, „12,4 MB“ (Dezimalzeichen der Sprache)."""
    if byte < 1024 * 1024:
        return f"{ft_zahlen.zahl(max(1, round(byte / 1024)))} KB"
    return f"{ft_sprache.dezimal(byte / 1024 / 1024, 1)} MB"


class UebersichtFenster:
    """Fenster „Lauf-Übersicht“: ein Lauf (CSV-Bericht) des Bilderordners - Zusammenfassung, Problemfotos, je Foto
    vorher/nachher. Muster wie „Problemfotos“ (Liste links, Vorschau und Einzelheiten rechts)."""
    VORSCHAU = (420, 260)
    TAGS_OBEN = 16             # Schritt 331: so viele häufigste Inhalts-Tags oben (alle stehen in der HTML-Datei)
    FILTER = ("alle", "problem", "geaendert", "vorschlag", "unveraendert", "uebersprungen", "fehler", "analyse")

    def __init__(self, app, ordner, csv_pfad=None):
        self.app, self.ordner = app, ordner
        self.daten, self.nach_id, self.bilder, self.laeufe = None, {}, {}, []
        self.html_arbeit = None
        self.fenster = w = tk.Toplevel(app.root)
        w.title(_uf_text("fenster", "titel", ordner=ordner))
        w.minsize(900, 560)
        gui_dialoge.ueber_hauptfenster(w, app.root, gui_stil.px(1180), gui_stil.px(760))     # Schritt 309
        schrift = tkfont.nametofont("TkDefaultFont")
        self.fett = fett = schrift.copy()
        fett.configure(weight="bold")
        st = ttk.Style()
        st.configure("Uebersicht.Treeview", rowheight=schrift.metrics("linespace") + 6)
        gui_stil.karten_stil(w)
        self.kopf = gui_stil.fenster_kopf(w, _uf_text("fenster", "kopf"), gui_system.symbol_pfad())[0]
        haupt = ttk.Frame(w, padding=10)
        haupt.pack(fill="both", expand=True, padx=gui_stil.px(10), pady=gui_stil.px(10))
        haupt.columnconfigure(0, weight=1)
        haupt.rowconfigure(3, weight=1)

        # Zeile 0: Auswahl des Laufs
        oben = ttk.Frame(haupt)
        oben.grid(row=0, column=0, sticky="ew")
        oben.columnconfigure(2, weight=1)
        ttk.Label(oben, text=_uf_text("fenster", "lauf_label")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.lauf_wahl = tk.StringVar()
        self.lauf_liste = ttk.Combobox(oben, textvariable=self.lauf_wahl, state="readonly", width=40)
        self.lauf_liste.grid(row=0, column=1, sticky="w")
        self.lauf_liste.bind("<<ComboboxSelected>>", lambda e: self._lauf_gewaehlt())
        gui_dialoge.Hinweis(self.lauf_liste, _uf_text("fenster", "lauf_hinweis"))
        ttk.Button(oben, text=_uf_text("knoepfe", "neu_einlesen", "text"),
                   command=lambda: self.neu_laden(self.ordner)).grid(row=0, column=3, sticky="e")

        # Zeile 1: Zusammenfassung über alle Fotos + häufigste neue Tags
        zf = tk.Frame(haupt, bg=gui_stil.KARTE, highlightthickness=1, highlightbackground=gui_stil.RAND)
        zf.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        zf.columnconfigure(0, weight=1)
        self.zf_zeile1 = tk.Label(zf, font=(gui_stil.SCHRIFT, 11, "bold"), fg=gui_stil.AKZENT_DUNKEL,
                                  bg=gui_stil.KARTE, anchor="w", justify="left")
        self.zf_zeile1.grid(row=0, column=0, sticky="ew", padx=gui_stil.px(12), pady=(gui_stil.px(8), 0))
        self.zf_zeile2 = tk.Label(zf, font=(gui_stil.SCHRIFT, 9), fg=gui_stil.GRAU, bg=gui_stil.KARTE, anchor="w",
                                  justify="left")
        self.zf_zeile2.grid(row=1, column=0, sticky="ew", padx=gui_stil.px(12))
        self.problem_schild = tk.Label(zf, font=(gui_stil.SCHRIFT, 9, "bold"), padx=gui_stil.px(10),
                                       pady=gui_stil.px(4), cursor="hand2")
        self.problem_schild.grid(row=0, column=1, rowspan=2, sticky="e", padx=gui_stil.px(12), pady=(gui_stil.px(8), 0))
        self.problem_schild.bind("<Button-1>", lambda e: self._filter_setzen("problem"))
        gui_dialoge.Hinweis(self.problem_schild, _uf_text("fenster", "problem_hinweis"))
        # Schritt 331 (Bild des Nutzers: sichtbar war nur eine spätere Zeile, „Steinwände 13 …“): so hoch wie der Inhalt,
        # ohne eigenen Bildlauf - dafür nur die häufigsten Tags (TAGS_OBEN)
        self.tag_chips = gui_stil.TagChips(zf, waehlbar=False, min_zeilen=1, max_zeilen=None, grund=gui_stil.KARTE)
        self.tag_chips.grid(row=2, column=0, columnspan=2, sticky="ew", padx=gui_stil.px(10),
                            pady=(gui_stil.px(4), gui_stil.px(8)))

        # Zeile 2: Filter
        leiste = gui_stil.segment_leiste(haupt)                # Schritt 331: wie der Modus-Umschalter
        leiste.grid(row=2, column=0, sticky="w", pady=(8, 6))
        self.filter = tk.StringVar(value="alle")
        self.filter_knoepfe = {}
        for schl in self.FILTER:
            fk = ttk.Radiobutton(leiste, variable=self.filter, value=schl, style="Filter.Toolbutton",
                                 command=self.fuelle)
            fk.pack(side="left", padx=2, pady=2)
            self.filter_knoepfe[schl] = fk

        # Zeile 3: Liste links, Vorher/Nachher rechts
        self.teiler = teiler = ttk.PanedWindow(haupt, orient="horizontal")
        teiler.grid(row=3, column=0, sticky="nsew")
        links = ttk.LabelFrame(teiler, text=_uf_text("fenster", "liste"), style="Gruppe.TLabelframe")
        links.columnconfigure(0, weight=1)
        links.rowconfigure(0, weight=1)
        self.baum = baum = ttk.Treeview(links, columns=("status",), show="tree headings", style="Uebersicht.Treeview",
                                        selectmode="extended")
        baum.heading("#0", text=_uf_text("fenster", "spalte_foto"), anchor="w")
        baum.heading("status", text=_uf_text("fenster", "spalte_status"), anchor="w")
        baum.column("#0", width=300, minwidth=140, stretch=True)
        baum.column("status", width=gui_stil.px(150), stretch=False)
        baum.tag_configure("ordner", foreground=gui_stil.TEXT)
        baum.tag_configure("leise", foreground=gui_stil.GRAU)
        baum.tag_configure("fehler", foreground=gui_stil.ROT)
        self.ordner_bild = gui_stil.ordner_symbol()
        rollen = ttk.Scrollbar(links, orient="vertical", command=baum.yview, style="Duenn.Vertical.TScrollbar")
        baum.configure(yscrollcommand=gui_stil.rollbalken_bei_bedarf(rollen))
        baum.grid(row=0, column=0, sticky="nsew")
        rollen.grid(row=0, column=1, sticky="ns")
        teiler.add(links, weight=2)
        rechts = ttk.LabelFrame(teiler, text=_uf_text("fenster", "vorher_nachher"), style="Gruppe.TLabelframe")
        rechts.columnconfigure(0, weight=1)
        rechts.rowconfigure(1, weight=1)
        self.vorschau = tk.Label(rechts, bg=gui_stil.KARTE, anchor="nw", cursor="hand2")
        self.vorschau.bind("<Double-1>", lambda e: self.oeffnen())
        self.vorschau.grid(row=0, column=0, sticky="nw", padx=(gui_stil.px(4), 0), pady=(gui_stil.px(4), 6))
        self.details = tk.Text(rechts, width=1, height=10, wrap="word", font=(gui_stil.SCHRIFT, 9), relief="flat",
                               bg=gui_stil.KARTE, fg=gui_stil.TEXT, highlightthickness=0)
        self.details.tag_configure("titel", font=(gui_stil.SCHRIFT, 10, "bold"))
        self.details.tag_configure("abschnitt", font=(gui_stil.SCHRIFT, 9, "bold"), foreground=gui_stil.AKZENT_DUNKEL,
                                   spacing1=gui_stil.px(6))
        self.details.tag_configure("leise", foreground=gui_stil.GRAU)
        self.details.tag_configure("neu", foreground=gui_stil.GRUEN)
        self.details.tag_configure("rot", foreground=gui_stil.ROT, font=(gui_stil.SCHRIFT, 9, "bold"))
        d_rollen = ttk.Scrollbar(rechts, orient="vertical", command=self.details.yview,
                                 style="Duenn.Vertical.TScrollbar")
        self.details.configure(yscrollcommand=gui_stil.rollbalken_bei_bedarf(d_rollen))
        self.details.grid(row=1, column=0, sticky="nsew", padx=(gui_stil.px(4), 0))
        d_rollen.grid(row=1, column=1, sticky="ns")
        teiler.add(rechts, weight=3)

        # Zeile 4: Knöpfe
        knoepfe = ttk.Frame(haupt)
        knoepfe.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        self.knoepfe = {}
        for schl, befehl, stil in (("tageditor", self.tageditor, "Primaer.TButton"), ("oeffnen", self.oeffnen, "TButton"),
                                   ("explorer", self.explorer, "TButton")):
            b = ttk.Button(knoepfe, text=_uf_text("knoepfe", schl, "text"), command=befehl, style=stil)
            b.pack(side="left", padx=(0, 8))
            gui_dialoge.Hinweis(b, _uf_text("knoepfe", schl, "hinweis"))
            self.knoepfe[schl] = b
        ttk.Button(knoepfe, text=_uf_text("knoepfe", "schliessen", "text"), command=self.schliessen).pack(side="right")
        for schl, befehl in (("csv", self.csv_oeffnen), ("browser", self.im_browser)):
            b = ttk.Button(knoepfe, text=_uf_text("knoepfe", schl, "text"), command=befehl)
            b.pack(side="right", padx=(0, 8))
            gui_dialoge.Hinweis(b, _uf_text("knoepfe", schl, "hinweis"))
            self.knoepfe[schl] = b
        self.mit_vorschau = tk.BooleanVar(value=False)
        v = ttk.Checkbutton(knoepfe, text=_uf_text("knoepfe", "vorschau", "text"), variable=self.mit_vorschau)
        v.pack(side="right", padx=(0, 8))
        gui_dialoge.Hinweis(v, _uf_text("knoepfe", "vorschau", "hinweis"))
        # Schritt 331, Nachtrag (Nutzer 13.12.2026: „Ganz ohne Rückmeldung ist das nicht gut, wenn man nicht weiß, ob jetzt
        # was passiert“): gut sichtbar neben den Knöpfen, solange die HTML-Datei entsteht und der Browser sie öffnet
        # eigene Zeile unter den Knöpfen (rechts, unter „Im Browser öffnen“) - in der Knopfzeile wäre es bei langen
        # spanischen Texten zu eng
        unten = ttk.Frame(haupt)
        unten.grid(row=5, column=0, sticky="ew", pady=(6, 0))
        self.status = ttk.Label(unten, foreground=gui_stil.GRAU, text=_uf_text("fenster", "tasten"))
        self.status.pack(side="left")
        self.html_info = ttk.Label(unten, text="", foreground=gui_stil.AKZENT_DUNKEL, font=(gui_stil.SCHRIFT, 10, "bold"))
        self.html_info.pack(side="right")

        baum.bind("<<TreeviewSelect>>", self.zeige)
        baum.bind("<Double-1>", lambda e: self.oeffnen() if baum.identify_row(e.y) in self.nach_id else None)
        baum.bind("<Return>", lambda e: self.tageditor())
        w.bind("<Escape>", lambda e: self.schliessen())
        w.protocol("WM_DELETE_WINDOW", self.schliessen)
        self._rechts = rechts
        self.teiler_zustand = gui_stil.teiler_mitlaufend(teiler, 0.42, 280, 340)
        w.update_idletasks()
        rand = 2 * 10 + 2 * gui_stil.px(10) + gui_stil.px(24)
        w.minsize(max(knoepfe.winfo_reqwidth(), leiste.winfo_reqwidth(), gui_stil.px(280 + 340 + 20)) + rand, 560)
        self.neu_laden(ordner, csv_pfad)

    # ---------- Daten ----------
    def neu_laden(self, ordner=None, csv_pfad=None):
        """Läufe des Ordners einlesen und einen zeigen (den angegebenen, sonst den bisher gewählten, sonst den
        neuesten)."""
        if ordner:
            self.ordner = ordner
            self.fenster.title(_uf_text("fenster", "titel", ordner=ordner))
        bisher = self.daten["csv"] if self.daten and not csv_pfad else None
        self.laeufe = ft_uebersicht.laeufe_im_ordner(self.ordner)
        if csv_pfad and not any(os.path.normcase(p) == os.path.normcase(csv_pfad) for _, _, p in self.laeufe):
            art, zeit = ft_uebersicht.lauf_aus_name(csv_pfad)          # Bericht aus einem anderen Ordner
            self.laeufe.insert(0, (zeit.replace(" ", "_").replace(":", "-"), art, csv_pfad))
        self.lauf_liste.configure(values=[self._lauf_name(z, a) for z, a, _ in self.laeufe])
        ziel = csv_pfad or bisher
        idx = next((i for i, (_, _, p) in enumerate(self.laeufe)
                    if ziel and os.path.normcase(p) == os.path.normcase(ziel)), 0)
        if self.laeufe:
            self.lauf_liste.current(idx)
            self._lade(self.laeufe[idx][2])
        else:
            self.lauf_wahl.set("")
            self._lade(None)

    @staticmethod
    def _lauf_name(zeit, art):
        return _uf_text("fenster", "lauf_eintrag", zeit=ft_uebersicht.zeit_anzeige(zeit),
                        art=_uf_text("fenster", "art_namen", art, ersatz=art))

    def _lauf_gewaehlt(self):
        i = self.lauf_liste.current()
        if 0 <= i < len(self.laeufe):
            self._lade(self.laeufe[i][2])

    def _lade(self, csv_pfad):
        self.vorschau.configure(image="")
        self.bilder.clear()
        self.fehler = None
        if not csv_pfad:
            self.daten = None
        else:
            try:
                self.daten = ft_uebersicht.lade_lauf(csv_pfad)
            except Exception as e:
                self.daten, self.fehler = None, str(e)
        self.filter.set("alle")
        self._zusammenfassung()
        self.fuelle()

    def markierte(self):
        return [self.nach_id[i] for i in self.baum.selection() if i in self.nach_id]

    # ---------- Anzeige ----------
    def _zusammenfassung(self):
        S, z = gui_stil, ft_zahlen.zahl
        d = self.daten
        if not d:
            text = (_uf_text("fenster", "nicht_lesbar", fehler=self.fehler) if self.fehler
                    else _uf_text("fenster", "kein_lauf"))
            self.zf_zeile1.configure(text=text, fg=S.ROT if self.fehler else S.GRAU)
            self.zf_zeile2.configure(text="")
            self.problem_schild.grid_remove()
            self.tag_chips.zeige([])
            for schl in ("csv", "browser"):
                self.knoepfe[schl].configure(state="disabled")
            return
        for schl in ("csv", "browser"):
            self.knoepfe[schl].configure(state="normal")
        teile = ft_uebersicht.zusammenfassung_zeilen(d)
        # Zeile 1: die Zahlen der Fotos, Zeile 2: Tags, Beschreibungen, Modell, Dauer
        arten = set(ft_uebersicht.ARTEN) | {"fotos"}
        z1 = [f"{wert} {name}" for schl, name, wert in teile if schl in arten]
        z2 = [f"{name}: {wert}" for schl, name, wert in teile if schl not in arten and schl != "problemfotos"]
        self.zf_zeile1.configure(text="  ·  ".join(z1), fg=S.AKZENT_DUNKEL)
        kopf = _uf_text("fenster", "lauf_vom", zeit=ft_uebersicht.zeit_anzeige(d["zeit"]))
        if d["art"] == "Vergleich":
            kopf += "  ·  " + _uf_text("fenster", "vergleich_kurz")
        if d.get("orte"):                                   # Schritt 330: Orte getrennt vom Inhalt (Chips = Inhalt)
            z2.append(_uf_text("fenster", "orte_kurz", liste=", ".join(
                f"{t} ({ft_zahlen.zahl(n)})" for t, n in d["orte"][:5])))
        self.zf_zeile2.configure(text="  ·  ".join([kopf] + z2))
        n = len(d["problemfotos"])
        fg, bg = (S.GRUEN, S.GRUEN_HELL) if not n else (S.ROT, S.ROT_HELL) if any(
            f["problem_stufe"] == "fehler" for f in d["problemfotos"]) else (S.TEXT, S.GELB_HELL)
        self.problem_schild.configure(text=_uf_text("fenster", "problem_schild", anzahl=n), fg=fg, bg=bg,
                                      cursor="hand2" if n else "")
        self.problem_schild.grid()
        # Schritt 331, Nachtrag (Nutzer 13.12.2026): hellblau wie im Tag-Editor - hier ist JEDER Tag neu, Grün unterschiede
        # nichts; Grün bleibt im Vorher/Nachher
        self.tag_chips.zeige([{"schl": f"{i}:{t.lower()}", "text": t, "zusatz": z(k), "art": "teil"}
                              for i, (t, k) in enumerate(d["tags"][:self.TAGS_OBEN])])
        self.tag_chips.cv.yview_moveto(0)

    def _filter_setzen(self, schl):
        if self.daten and self.daten["problemfotos"] or schl != "problem":
            self.filter.set(schl)
            self.fuelle()

    def _sichtbar(self, f):
        fl = self.filter.get()
        return fl == "alle" or (fl == "problem" and f["problem"]) or f["art"] == fl

    def fuelle(self):
        z = ft_zahlen.zahl
        vorher = {f["rel"] for f in self.markierte()}
        self.baum.delete(*self.baum.get_children())
        self.nach_id.clear()
        fotos = self.daten["fotos"] if self.daten else []
        zahlen = {"alle": len(fotos), "problem": sum(1 for f in fotos if f["problem"])}
        for a in ft_uebersicht.ARTEN:
            zahlen[a] = sum(1 for f in fotos if f["art"] == a)
        for fk in self.filter_knoepfe.values():
            fk.pack_forget()
        for schl, fk in self.filter_knoepfe.items():
            name = (_uf_text("fenster", "filter_alle") if schl == "alle" else
                    _uf_text("fenster", "filter_problem") if schl == "problem" else _uf_text("arten", schl))
            fk.configure(text=_uf_text("fenster", "filter", name=name, anzahl=z(zahlen[schl])),
                         state="normal" if zahlen[schl] or schl == "alle" else "disabled")
            # Vorschlag (Vergleichslauf) und Analyse nur zeigen, wenn es sie in diesem Lauf gibt
            if zahlen[schl] or schl not in ("vorschlag", "analyse"):
                fk.pack(side="left", padx=2, pady=2)
        if self.filter.get() != "alle" and not zahlen.get(self.filter.get()):
            self.filter.set("alle")
        sichtbar = [f for f in fotos if self._sichtbar(f)]
        je_ordner = {}
        for f in sichtbar:
            je_ordner.setdefault(ft_zahlen.ordner_teile(f["ordner"]), []).append(f)
        auswahl = []

        def eintraege(eltern, liste):
            for f in sorted(liste, key=lambda x: x["datei"].lower()):
                tag = "fehler" if f["art"] == "fehler" else "leise" if f["art"] in ("unveraendert", "uebersprungen",
                                                                                    "analyse") else ""
                status = f["problem"] or self._status_kurz(f)
                i = self.baum.insert(eltern, "end", text=f["datei"], values=(status,), tags=(tag,) if tag else ())
                self.nach_id[i] = f
                if f["rel"] in vorher:
                    auswahl.append(i)

        def ordner(eltern, knoten):
            for anzeige, teile, kinder in knoten:
                o = self.baum.insert(eltern, "end", text=anzeige, open=True, tags=("ordner",),
                                     image=self.ordner_bild or "")
                eintraege(o, je_ordner.get(teile, []))
                ordner(o, kinder)
        eintraege("", je_ordner.get((), []))
        ordner("", ft_zahlen.ordner_baum(set(je_ordner) - {()}))
        if not auswahl and self.nach_id:
            auswahl = [next(iter(self.nach_id))]
        if auswahl:
            self.baum.selection_set(auswahl)
            self.baum.focus(auswahl[0])
            self.baum.see(auswahl[0])
        self.zeige()

    @staticmethod
    def _status_kurz(f):
        if f["art"] in ("geaendert", "vorschlag") or f.get("nachgetragen"):      # Schritt 425: nur Ordner-Angaben
            teile = []
            if f["neu"]:
                teile.append(_uf_text("fenster", "neu_kurz", anzahl=len(f["neu"])))
            if f["weg"]:
                teile.append(_uf_text("fenster", "weg_kurz", anzahl=len(f["weg"])))
            return " · ".join(teile) or _uf_text("arten", f["art"])
        return _uf_text("arten", f["art"])

    def _chips(self, eintraege):
        """Tags als Chips im Textfeld (nur Anzeige) - eigene Arten je Tag (neu grün, entfernt rot durchgestrichen)."""
        d = self.details
        if not eintraege:
            d.insert("end", "–\n", "leise")
            return
        try:
            breite = d.winfo_width()
        except tk.TclError:
            breite = 1
        breite = max((breite if breite > 1 else gui_stil.px(420)) - gui_stil.px(30), gui_stil.px(200))
        c = gui_stil.TagChips(d, waehlbar=False, min_zeilen=1, max_zeilen=None, grund=d.cget("bg"))
        c.cv.configure(width=breite)
        c.zeige(eintraege)
        d.window_create("end", window=c, pady=gui_stil.px(2))
        d.insert("end", "\n")

    def zeige(self, _=None):
        m = self.markierte()
        d = self.details
        d.configure(state="normal")
        for c in d.winfo_children():
            c.destroy()
        d.delete("1.0", "end")
        for schl in ("tageditor", "oeffnen", "explorer"):
            self.knoepfe[schl].configure(state="normal" if m else "disabled")
        if not m:
            self.vorschau.configure(image="", text="")
            d.configure(state="disabled")
            return
        f = m[0]
        self._vorschau_zeigen(f)
        d.insert("end", f["rel"] + "\n", "titel")
        d.insert("end", f["status_anzeige"] + "\n", "rot" if f["art"] == "fehler" else "leise")
        if f.get("nachgetragen"):                                # Schritt 425
            d.insert("end", f["nachgetragen"] + "\n", "leise")
        if f["problem"] and f["art"] != "fehler":
            d.insert("end", _uf_text("fenster", "problem", grund=f["problem"]) + "\n", "rot")
        if f["ort"]:
            d.insert("end", _uf_text("ort", ort=f["ort"]) + "\n", "leise")
        vorschlag = f["art"] == "vorschlag"
        d.insert("end", _uf_text("fenster", "tags_vorher") + "\n", "abschnitt")
        self._chips([{"schl": f"v{i}", "text": t, "art": "teil"} for i, t in enumerate(f["vorher"])])
        d.insert("end", _uf_text("fenster", "tags_vorschlag" if vorschlag else "tags_nachher") + "\n", "abschnitt")
        neu = {t.lower() for t in f["neu"]}
        self._chips([{"schl": f"n{i}", "text": t, "art": "neu" if t.lower() in neu else "teil"}
                     for i, t in enumerate(f["nachher"])]
                    + [{"schl": f"w{i}", "text": t, "art": "weg"} for i, t in enumerate(f["weg"])])
        d.insert("end", _uf_text("fenster", "beschr_vorher") + "\n", "abschnitt")
        d.insert("end", (f["beschr_vorher"] or "–") + "\n", "" if f["beschr_vorher"] else "leise")
        d.insert("end", _uf_text("fenster", "beschr_vorschlag" if vorschlag else "beschr_nachher") + "\n", "abschnitt")
        if f["beschr_geaendert"]:
            d.insert("end", (f["beschr_nachher"] or "–") + "\n", "neu")
        else:
            d.insert("end", _uf_text("fenster", "beschr_gleich") + "\n", "leise")
        if f["modell"]:
            d.insert("end", _uf_text("fenster", "modell", modell=f["modell"]) + "\n", "leise")
        if len(m) > 1:
            d.insert("end", "\n" + _uf_text("fenster", "mehrere", anzahl=len(m)), "abschnitt")
        d.configure(state="disabled")

    def _vorschau_zeigen(self, f):
        mass = (gui_stil.px(self.VORSCHAU[0]), gui_stil.px(self.VORSCHAU[1]))
        if f["pfad"] not in self.bilder:
            if len(self.bilder) > 60:                      # nicht unbegrenzt Vorschauen im Speicher halten
                self.vorschau.configure(image="")
                self.bilder.clear()
            try:
                from PIL import Image, ImageOps, ImageTk
                with Image.open(f["pfad"]) as roh:
                    bild = ImageOps.exif_transpose(roh)
                    bild.thumbnail(mass)
                    self.bilder[f["pfad"]] = ImageTk.PhotoImage(bild)
            except Exception:
                self.bilder[f["pfad"]] = None
        foto = self.bilder.get(f["pfad"])
        self.vorschau.configure(image=foto or "", text="" if foto else _uf_text("fenster", "keine_vorschau"),
                                fg=gui_stil.GRAU)

    # ---------- Aktionen ----------
    def oeffnen(self):
        for f in self.markierte()[:5]:
            if os.path.isfile(f["pfad"]):
                gui_system.oeffne(f["pfad"])
            else:
                messagebox.showwarning(gui_einstellungen.TITEL, _uf_text("fenster", "foto_fehlt", pfad=f["pfad"] or f["rel"]),
                                    parent=self.fenster)
                return

    def explorer(self):
        m = [f for f in self.markierte() if os.path.isfile(f["pfad"])]
        if m:
            gui_problemfotos.im_explorer_zeigen([f["pfad"] for f in m])

    def tageditor(self):
        """Tag-Editor für den Ordner des (ersten) markierten Fotos - die markierten Fotos dieses Ordners sind dort
        gleich ausgewählt (wie in „Problemfotos“)."""
        alle = self.markierte()
        # Schritt 493 (Code-Prüfung): Fotos, die es nicht mehr gibt, haben keinen Pfad - vorher öffnete sich dafür der
        # Tag-Editor über dem GANZEN Bilderordner (ohne Auswahl)
        m = [f for f in alle if f["pfad"] and os.path.isfile(f["pfad"])]
        if not m:
            if alle:
                messagebox.showwarning(gui_einstellungen.TITEL, _uf_text("fenster", "foto_fehlt", pfad=alle[0]["pfad"] or alle[0]["rel"]),
                                       parent=self.fenster)
            return None
        ordner = os.path.dirname(m[0]["pfad"])
        return self.app.tageditor_oeffnen(ordner, auswahl=[f["pfad"] for f in m
                                                            if os.path.normcase(os.path.dirname(f["pfad"]))
                                                            == os.path.normcase(ordner)])

    def csv_oeffnen(self):
        if self.daten and os.path.isfile(self.daten["csv"]):
            gui_system.oeffne(self.daten["csv"])

    def im_browser(self):
        """HTML-Übersicht schreiben (mit Vorschaubildern im Hintergrund) und im Browser öffnen - mit Rückmeldung: Knopf
        „Wird erstellt …“, daneben was gerade passiert (Fortschritt der Vorschaubilder, „wird im Browser geöffnet“),
        Sanduhr-Zeiger."""
        if not self.daten or self.html_arbeit:
            return
        daten, mit = self.daten, bool(self.mit_vorschau.get())
        stand = {"nr": 0, "gesamt": len(daten["fotos"]), "pfad": None, "fehler": None}
        z = ft_zahlen.zahl

        def arbeit():
            try:
                stand["pfad"] = ft_uebersicht.schreibe_html(
                    daten, mit_vorschau=mit, fortschritt=lambda nr, gesamt: stand.update(nr=nr))
            except Exception as e:
                stand["fehler"] = e

        def fertig_zeigen(text):
            try:
                self.html_info.configure(text="")
                self.status.configure(text=text)
                self.fenster.configure(cursor="")
            except tk.TclError:
                pass

        def abholen():
            try:
                if not self.fenster.winfo_exists():
                    return
            except tk.TclError:
                return
            if self.html_arbeit.is_alive():
                self.html_info.configure(text=_uf_text("fenster", "html_erstellen", nr=z(stand["nr"]),
                                                       gesamt=z(stand["gesamt"])) if mit and stand["nr"]
                                         else _uf_text("fenster", "html_bitte_warten"))
                self.fenster.after(200, abholen)
                return
            self.html_arbeit = None
            self.knoepfe["browser"].configure(state="normal", text=_uf_text("knoepfe", "browser", "text"))
            if stand["fehler"]:
                fertig_zeigen(_uf_text("fenster", "tasten"))
                messagebox.showerror(gui_einstellungen.TITEL, _uf_text("fenster", "html_fehler", fehler=stand["fehler"]),
                                     parent=self.fenster)
                return
            try:
                groesse = groesse_text(os.path.getsize(stand["pfad"]))
            except OSError:
                groesse = "?"
            # der Browser braucht bei großen Dateien selbst ein paar Sekunden - so lange sichtbar sagen, was passiert
            self.html_info.configure(text=_uf_text("fenster", "html_oeffnet", groesse=groesse))
            gui_system.oeffne(stand["pfad"])
            self.fenster.after(8000, lambda: fertig_zeigen(_uf_text("fenster", "html_gespeichert", groesse=groesse,
                                                                    datei=os.path.basename(stand["pfad"]))))

        self.knoepfe["browser"].configure(state="disabled", text=_uf_text("knoepfe", "browser", "laeuft"))
        self.html_info.configure(text=_uf_text("fenster", "html_bitte_warten"))
        self.fenster.configure(cursor="watch")
        self.html_arbeit = threading.Thread(target=arbeit, daemon=True, name="fotiqueta_schreibt_uebersicht")
        self.html_arbeit.start()
        self.fenster.after(100, abholen)

    def schliessen(self):
        self.fenster.destroy()
        if getattr(self.app, "uebersicht_fenster", None) is self:
            self.app.uebersicht_fenster = None
        gui_dialoge.hauptfenster_zeigen(self.app)               # Schritt 309: zurück zum Hauptfenster
