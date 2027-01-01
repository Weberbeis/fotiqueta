"""Fotiqueta: Reiter „Ordner bereinigen“ (Dateinamen, Ordnerstruktur, alte Berichte).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import foto_backups                    # Schritt 411: Größe lesbar (KB/MB/GB)
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import Fotiqueta_kern as ft            # Schritt 469: Stopp-Signal der Duplikat-Suche (ABBRUCH_ANGEFORDERT)
import time
import ft_ausgabe
import ft_einstellungen as E
import ft_exiftool
import ft_sicherung                    # Schritt 532: freier Platz für die Sicherung
import ft_nacharbeiten                 # Schritt 205: Stand für Schritt 2 (Fenster „Nacharbeiten“)
import ft_ordnerangaben                # Schritt 531: Zwischenspeicher leeren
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
        """Schritt 468 (Nutzer 19.12.2026: „Prozess … Checkliste … übersichtlich, verständlich und mit klarem Ablauf“):
        Assistent - links „Ablauf“ (Checkliste der Schritte mit Ergebnis, darunter die gewählten Optionen), rechts immer
        nur der aktuelle Schritt in Rahmen: 1 Duplikate suchen, 2 Dateinamen bereinigen, 3 Ordnerstruktur bauen,
        4 Übriggebliebene ansehen, Abschluss (Zusammenfassung, Alles rückgängig, alte Berichte). Die Funktionen
        dahinter sind die bisherigen (Plan, Rückfrage, Rückgängig); der Stand des Durchgangs steht je Bilderordner in
        Assistent.json (dateinamen_bereinigen.assistent_*)."""
        S = gui_stil

        def knopf(eltern, text, befehl, symbol=None, stil="TButton", hinweis=None):
            k = ttk.Button(eltern, text=text, command=befehl, style=stil)
            # blaue Knöpfe (und solche, die blau werden können) ohne Symbol - Logo-Blau auf Blau wäre nicht zu sehen
            bild = S.linien_symbol(symbol, S.px(15)) if symbol and stil == "TButton" else None
            if bild:
                k.configure(image=bild, compound="left")
            k.hinweis = gui_dialoge.Hinweis(k, hinweis or "")
            return k

        def ueberschrift(eltern, text, symbol, groesse=10, bg=None):
            bg = bg or S.KARTE
            l = tk.Label(eltern, text=" " + text, font=(S.SCHRIFT, groesse, "bold"), fg=S.AKZENT_DUNKEL, bg=bg,
                         anchor="w", compound="left")
            bild = S.linien_symbol(symbol, S.px(groesse + 6)) if symbol else None
            if bild:
                l.configure(image=bild)
            return l

        def rahmen(eltern, zeile, titel, symbol, bg=None, rand=None):
            bg = bg or S.KARTE
            r = tk.Frame(eltern, bg=bg, highlightthickness=0 if rand is False else 1, highlightbackground=S.RAND)
            r.grid(row=zeile, column=0, sticky="ew", pady=(S.px(8), 0))
            r.columnconfigure(0, weight=1)
            ueberschrift(r, titel, symbol, bg=bg).grid(row=0, column=0, sticky="w", padx=S.px(14), pady=(S.px(10), S.px(4)))
            innen = tk.Frame(r, bg=bg)
            innen.grid(row=1, column=0, sticky="ew", padx=S.px(14), pady=(0, S.px(10)))
            innen.columnconfigure(0, weight=1)
            r.innen = innen
            return r

        def plan_hinweis(r):
            """Schritt 408: Platz neben den Knöpfen für „Auswahl geändert – Plan neu erstellen“."""
            return tk.Label(r, text=_sb_text("plan_veraltet"), font=(S.SCHRIFT, 9), fg=S.GELB_SCHRIFT, bg=S.GELB_HELL,
                            padx=S.px(8), pady=S.px(3))

        ganz = ttk.Frame(seite)
        ganz.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(S.px(2), 0))
        ganz.columnconfigure(1, weight=1)
        ganz.rowconfigure(0, weight=1)

        # --- links: Ablauf (Checkliste) und gewählte Optionen
        links = tk.Frame(ganz, bg=S.KARTE)
        links.grid(row=0, column=0, sticky="nsew", padx=(0, S.px(12)))
        ueberschrift(links, _sb_text("assistent", "ablauf"), None).grid(row=0, column=0, sticky="w", padx=S.px(16),
                                                                       pady=(S.px(14), S.px(6)))
        self.ablauf_zeilen = {}
        symbole = {"duplikate": "duplikate", "namen": "namen", "struktur": "ordner", "uebrig": "liste", "ende": "abschluss"}
        for n, schritt in enumerate(db.ASSISTENT_SCHRITTE):
            zeile = tk.Frame(links, bg=S.KARTE, cursor="hand2", takefocus=1)
            zeile.grid(row=n + 1, column=0, sticky="ew", padx=S.px(10), pady=1)
            zeile.columnconfigure(2, weight=1)
            punkt = tk.Label(zeile, text="○", width=2, font=(S.SCHRIFT, 11, "bold"), bg=S.KARTE, fg=S.GRAU)
            punkt.grid(row=0, column=0, rowspan=2, sticky="n", padx=(S.px(4), S.px(4)), pady=(S.px(6), 0))
            bild = tk.Label(zeile, image=S.linien_symbol(symbole[schritt], S.px(15)) or "", bg=S.KARTE)
            bild.grid(row=0, column=1, sticky="w", pady=(S.px(6), 0))
            titel = tk.Label(zeile, text=_sb_text("assistent", schritt, "kurz"), font=(S.SCHRIFT, 10, "bold"),
                             bg=S.KARTE, fg=S.TEXT, anchor="w")
            titel.grid(row=0, column=2, sticky="w", padx=(S.px(6), S.px(8)), pady=(S.px(6), 0))
            info = tk.Label(zeile, text="", font=(S.SCHRIFT, 8), bg=S.KARTE, fg=S.GRAU, anchor="w", justify="left",
                            wraplength=S.px(230))
            info.grid(row=1, column=1, columnspan=2, sticky="w", pady=(0, S.px(6)))
            for w in (zeile, punkt, bild, titel, info):
                w.bind("<Button-1>", lambda e, s=schritt: self._ablauf_klick(s))
            zeile.bind("<Return>", lambda e, s=schritt: self._ablauf_klick(s))
            self.ablauf_zeilen[schritt] = (zeile, punkt, bild, titel, info)
            self.__dict__.setdefault("ablauf_hinweise", {})[schritt] = gui_dialoge.Hinweis(titel, "")   # Schritt 473
        tk.Frame(links, bg=S.RAND, height=1).grid(row=10, column=0, sticky="ew", padx=S.px(16), pady=(S.px(6), S.px(4)))
        ueberschrift(links, _sb_text("assistent", "optionen_titel"), "optionen").grid(row=11, column=0, sticky="w",
                                                                                     padx=S.px(16))
        self.ablauf_optionen = tk.Label(links, text="", font=(S.SCHRIFT, 9), bg=S.KARTE, fg=S.TEXT, anchor="w",
                                        justify="left", wraplength=S.px(250))
        self.ablauf_optionen.grid(row=12, column=0, sticky="w", padx=S.px(18), pady=(S.px(2), S.px(6)))
        links.columnconfigure(0, minsize=S.px(280))

        # --- rechts: je Schritt eine Tafel, sichtbar ist nur die aktuelle
        rechts = tk.Frame(ganz, bg=S.KARTE)
        rechts.grid(row=0, column=1, sticky="nsew")
        rechts.columnconfigure(0, weight=1)
        rechts.rowconfigure(0, weight=1)
        self.ablauf_tafeln = {}

        # Schritt 531 (Nutzer 28.12.2026: „unabhängig vom ‚Fortschritt‘ von ‚Ordner bereinigen‘ auswählen“): Aufräumen steht
        # bei jedem Schritt da. Schritt 536 (Nutzer 29.12.2026: Rollbalken, solange eine Aufgabe läuft; „in eine Zeile mit
        # Rahmen und das ‚zurück, weiter und überspringen‘ darüber“): ganz unten statt links untereinander,
        # über die volle Breite von links an (Nutzer 29.12.2026: „durchgehend von links beginnen“)
        fuss = tk.Frame(ganz, bg=S.KARTE)
        fuss.grid(row=1, column=0, columnspan=2, sticky="ew")
        az = tk.Frame(fuss, bg=S.KARTE, highlightthickness=1, highlightbackground=S.RAND)
        az.pack(fill="x", padx=(S.px(16), S.px(22)), pady=(0, S.px(10)))
        ueberschrift(az, _sb_text("assistent", "berichte_titel"), "papierkorb").pack(side="left", padx=(S.px(12), S.px(10)),
                                                                                     pady=S.px(7))
        bk = knopf(az, _sb_knopf("berichte")[0], self.berichte_aufraeumen, None, hinweis=_sb_knopf("berichte")[1])
        # Schritt 532 (Nutzer 28.12.2026: „‚vorhandene Tags löschen‘ in rot, was alle Fotos von vorhandenen Tags befreit“)
        tl = knopf(az, _sb_knopf("tags_loeschen")[0], self.alle_tags_loeschen, None, "Gefahr.TButton",
                   _sb_knopf("tags_loeschen")[1])
        fd = knopf(az, _sb_knopf("fotiqueta_dateien")[0], self.fotiqueta_dateien_loeschen, None, "Gefahr.TButton",
                   _sb_knopf("fotiqueta_dateien")[1])
        for k in (bk, tl, fd):                                 # „Alle Fotiqueta-Dateien“ zuletzt (Nutzer 28.12.2026)
            k.pack(side="left", padx=(0, S.px(8)), pady=S.px(7))
        self.tags_loeschen_knopf, self.fotiqueta_dateien_knopf, self.aufraeumen_zeile = tl, fd, az

        def tafel(schritt, nr):
            t = tk.Frame(rechts, bg=S.KARTE)
            t.columnconfigure(0, weight=1)
            t.rowconfigure(8, weight=1)
            k = tk.Frame(t, bg=S.KARTE)
            k.grid(row=0, column=0, sticky="ew", padx=S.px(22), pady=(S.px(12), 0))
            k.columnconfigure(0, weight=1)
            tk.Label(k, text=_sb_text("assistent", "schritt_von", nr=nr) if nr else _sb_text("assistent", "fertig"),
                     font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE, anchor="w").grid(row=0, column=0, sticky="w")
            ueberschrift(k, _sb_text("assistent", schritt, "titel"), symbole[schritt], groesse=13).grid(
                row=1, column=0, sticky="w")
            tk.Label(k, text=_sb_text("assistent", schritt, "text"), font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE,
                     anchor="w", justify="left", wraplength=S.px(420)).grid(row=2, column=0, sticky="w", pady=(S.px(4), 0))
            innen = tk.Frame(t, bg=S.KARTE)
            innen.grid(row=1, column=0, sticky="ew", padx=S.px(22))
            innen.columnconfigure(0, weight=1)
            unten = tk.Frame(t, bg=S.KARTE)
            unten.grid(row=9, column=0, sticky="ew", padx=S.px(22), pady=(S.px(12), S.px(10)))      # Schritt 536: knapper
            unten.columnconfigure(2, weight=1)
            t.innen, t.unten = innen, unten
            self.ablauf_tafeln[schritt] = t
            return t

        def leiste_unten(t, schritt, plan_knopf=None, haupt=None):
            """Zurück | Plan erstellen | … | Schritt überspringen | Hauptknopf."""
            zk = knopf(t.unten, _sb_text("assistent", "knoepfe", "zurueck"), lambda s=schritt: self.ablauf_zurueck(s),
                       hinweis=_sb_text("assistent", "knoepfe", "zurueck_hinweis"))
            zk.grid(row=0, column=0, padx=(0, S.px(8)))
            if schritt == db.ASSISTENT_SCHRITTE[0]:
                zk.configure(state="disabled")
            pk = plan_knopf               # Schritt 478: „Plan erstellen“ steht oben im Plan-Kasten (wie „Duplikate suchen“)
            # Schritt 476 (Nutzer 19.12.2026: „könnte weiter links auch stehen“): der nächste Schritt direkt neben
            # „Plan erstellen“ - auf breiten Fenstern stand er ganz rechts außen; „Schritt überspringen“ bleibt rechts
            hk = knopf(t.unten, haupt[0], haupt[1], None, haupt[2] if len(haupt) > 2 else "Primaer.TButton",
                       haupt[3] if len(haupt) > 3 else None)
            hk.grid(row=0, column=1)
            t.unten.columnconfigure(2, weight=1)
            ue = knopf(t.unten, _sb_text("assistent", "knoepfe", "ueberspringen"),
                       lambda s=schritt: self.ablauf_ueberspringen(s),
                       hinweis=_sb_text("assistent", "knoepfe", "ueberspringen_hinweis"))
            ue.grid(row=0, column=3)
            return zk, pk, ue, hk

        def plan_kasten(t, zeile, art, plan):
            # Schritt 478 (Nutzer 19.12.2026: „Alle oben wäre gut“): wie in Schritt 1 und 4 oben die Knöpfe, die nur
            # vorbereiten („Plan erstellen“, „Plan öffnen“), darunter das Ergebnis; unten nur, was den Schritt abschließt
            r = rahmen(t.innen, zeile, _sb_text("assistent", "plan_titel"), "plan", bg=S.AKZENT_HELL, rand=False)
            zk = tk.Frame(r.innen, bg=S.AKZENT_HELL)
            zk.grid(row=0, column=0, sticky="w")
            pk = knopf(zk, _sb_knopf("plan")[0], plan, None, "Primaer.TButton", _sb_knopf("plan")[1])
            pk.pack(side="left", padx=(0, S.px(8)))
            ok = knopf(zk, _sb_knopf("plan_oeffnen")[0], self.dateinamen_plan_oeffnen, "oeffnen",
                       hinweis=_sb_knopf("plan_oeffnen")[1])
            ok.pack(side="left")
            schild = self._schild_baue(r.innen, S.AKZENT_HELL)            # Schritt 476: Ergebnis als Schild
            schild.grid(row=1, column=0, sticky="w", pady=(S.px(8), 0))
            self.__dict__.setdefault("ablauf_plan_schilder", {})[art] = schild
            return schild.text, ok, plan_hinweis(zk), pk

        # 1 Duplikate suchen (Schritt 386)
        t = tafel("duplikate", 1)
        r = rahmen(t.innen, 0, _sb_text("assistent", "suche_titel"), "duplikate")
        zr = tk.Frame(r.innen, bg=S.KARTE)
        zr.grid(row=0, column=0, sticky="w")
        dk = knopf(zr, _sb_knopf("duplikate")[0], self.duplikate_suchen, "duplikate", "Primaer.TButton",
                   _sb_knopf("duplikate")[1])
        dk.pack(side="left", padx=(0, S.px(8)))
        dn = knopf(zr, _sb_knopf("nacharbeiten")[0], self.nacharbeiten_oeffnen, "liste",
                   hinweis=_sb_knopf("nacharbeiten")[1])
        dn.pack(side="left")
        # Schritt 469 (Nutzer 19.12.2026: „der Lauf kann nicht gestoppt werden - nirgends“): Stopp nur während der Suche
        self.duplikate_pause_knopf = self.pause_knopf_bauen(zr)              # Schritt 486: links vom Stopp
        self.duplikate_stopp_knopf = ttk.Button(zr, text=_sb_text("assistent", "knoepfe", "stoppen"), style="Stopp.TButton",
                                                command=self._duplikate_stoppen)
        self.duplikate_stopp_knopf.hinweis = gui_dialoge.Hinweis(self.duplikate_stopp_knopf,
                                                                 _sb_text("assistent", "knoepfe", "stoppen_hinweis"))
        self.ablauf_duplikate_schild = self._schild_baue(r.innen, S.KARTE)        # Schritt 476
        self.ablauf_duplikate_schild.grid(row=1, column=0, sticky="w", pady=(S.px(8), 0))
        self.ablauf_duplikate_text = self.ablauf_duplikate_schild.text
        self.ablauf_unten = {"duplikate": leiste_unten(t, "duplikate", haupt=(
            _sb_text("assistent", "knoepfe", "weiter"), lambda: self.ablauf_weiter("duplikate"), "TButton"))}

        # 2 Dateinamen bereinigen
        t = tafel("namen", 2)
        r = rahmen(t.innen, 0, _sb_text("assistent", "optionen_rahmen"), "namen")
        # Schritt 141: reine Kameranamen nach Aufnahmedatum umbenennen, Standard aus
        self.nach_datum = tk.BooleanVar(value=False)
        nd = ttk.Checkbutton(r.innen, variable=self.nach_datum, text=_sb_text("nach_datum", "text"))
        nd.grid(row=0, column=0, sticky="w")
        gui_dialoge.Hinweis(nd, _sb_text("nach_datum", "hinweis"))
        # Schritt 56: alte CSV-Berichte von Fotiqueta mit "_" vorne, damit sie im Explorer vor den Fotos stehen
        self.berichte_voranstellen = tk.BooleanVar(value=True)
        h = ttk.Checkbutton(r.innen, variable=self.berichte_voranstellen, text=_sb_text("voranstellen", "text"))
        h.grid(row=1, column=0, sticky="w", pady=(S.px(4), 0))
        gui_dialoge.Hinweis(h, _sb_text("voranstellen", "hinweis"))
        tn, on, sn, pn = plan_kasten(t, 1, "namen", self.dateinamen_plan)
        zn, pn, un, an = leiste_unten(t, "namen", plan_knopf=pn, haupt=(
            _sb_text("assistent", "knoepfe", "anwenden"), self.dateinamen_umbenennen, "TButton", _sb_knopf("ausfuehren")[1]))
        self.ablauf_unten["namen"] = (zn, pn, un, an)

        # 3 Ordnerstruktur bauen (Schritt 142)
        t = tafel("struktur", 3)
        r = rahmen(t.innen, 0, _sb_text("assistent", "ordner_rahmen"), "ordner")
        az = tk.Frame(r.innen, bg=S.KARTE)
        az.grid(row=0, column=0, sticky="w")
        # Schritt 260 (Nutzer 05.12.2026): Aufbau der Struktur - JJJJ, JJJJ\MM (Vorgabe, wie bisher) oder JJJJ\MM\TT
        self.einsortier_tiefe = tk.StringVar(value="monat")
        for wert in db.EINSORTIEREN_TIEFEN:
            rb = ttk.Radiobutton(az, text=_sb_text("aufbau", wert, "text"), value=wert, variable=self.einsortier_tiefe)
            rb.pack(side="left", padx=(0, S.px(18)))
            gui_dialoge.Hinweis(rb, _sb_text("aufbau", wert, "hinweis"))
        # Schritt 466 (Nutzer 18.12.2026): leere Ordner gleich mit löschen - auch die, die schon vorher leer waren
        self.leere_ordner_loeschen = tk.BooleanVar(value=True)
        lo = ttk.Checkbutton(az, variable=self.leere_ordner_loeschen, text=_sb_text("leere_ordner", "text"))
        lo.pack(side="left", padx=(S.px(18), 0))               # Schritt 536: gleiche Zeile, spart Höhe
        gui_dialoge.Hinweis(lo, _sb_text("leere_ordner", "hinweis"))
        # Videos (Schritt 467/468: EINE Wahl, nur hier; „Dateinamen bereinigen“ benennt Videos nur um)
        r = rahmen(t.innen, 1, _sb_text("assistent", "videos_rahmen"), "video")
        vz = tk.Frame(r.innen, bg=S.KARTE)
        vz.grid(row=0, column=0, sticky="w")
        self.video_ziel = tk.StringVar(value="")              # leer = Vorschlag „Videos“ neben dem Bilderordner
        self.videos_einsortieren = tk.StringVar(value="monat")
        for wert in ("monat", "eigener", "nicht"):
            rb = ttk.Radiobutton(vz, text=_sb_text("videos_" + wert, "text"), value=wert, variable=self.videos_einsortieren,
                                 command=self._videos_gewaehlt)
            rb.pack(side="left", padx=(0, S.px(18)))
            gui_dialoge.Hinweis(rb, _sb_text("videos_" + wert, "hinweis"))
        self.videos_einsortieren.trace_add("write", lambda *_: self.video_ziel_zustand())
        zz = tk.Frame(r.innen, bg=S.KARTE)
        zz.grid(row=1, column=0, sticky="w", pady=(S.px(6), 0))
        self.video_ziel_label = ttk.Label(zz, image=S.ordner_symbol(), compound="left", text="", width=-VIDEO_ZIEL_BREITE)
        self.video_ziel_label.pack(side="left", padx=(0, S.px(12)))
        self.video_ziel_hinweis = gui_dialoge.Hinweis(self.video_ziel_label, " ")
        self.video_ziel_knopf = knopf(zz, _sb_text("video_ziel", "waehlen", "text"), self.video_ziel_waehlen, "ordner",
                                      hinweis=_sb_text("video_ziel", "waehlen", "hinweis"))
        self.video_ziel_knopf.pack(side="left")
        ts, os_, ss, ps = plan_kasten(t, 2, "struktur", self.einsortieren_plan)
        zs, ps, us, as_ = leiste_unten(t, "struktur", plan_knopf=ps, haupt=(
            _sb_text("assistent", "knoepfe", "anwenden"), self.einsortieren_ausfuehren, "TButton", _sb_knopf("struktur")[1]))
        self.ablauf_unten["struktur"] = (zs, ps, us, as_)

        # 4 Übriggebliebene ansehen (Schritt 205)
        t = tafel("uebrig", 4)
        r = rahmen(t.innen, 0, _sb_text("assistent", "uebrig_rahmen"), "liste")
        self.uebrig_schild = tk.Label(r.innen, text="", font=(S.SCHRIFT, 9), padx=S.px(10), pady=S.px(6), anchor="w",
                                      justify="left", cursor="hand2")
        self.uebrig_schild.grid(row=1, column=0, sticky="ew", pady=(S.px(8), 0))     # Schritt 478: Knöpfe oben
        self.uebrig_schild.bind("<Button-1>", lambda e: self.nacharbeiten_oeffnen())
        zr = tk.Frame(r.innen, bg=S.KARTE)
        zr.grid(row=0, column=0, sticky="w")
        self.nacharbeiten_knopf = knopf(zr, _sb_knopf("nacharbeiten")[0], self.nacharbeiten_oeffnen, "liste",
                                        "Primaer.TButton", _sb_knopf("nacharbeiten")[1])
        self.nacharbeiten_knopf.pack(side="left", padx=(0, S.px(8)))
        self.uebrig_knopf = knopf(zr, _sb_knopf("liste")[0], self.uebrig_oeffnen, "oeffnen", hinweis=_sb_knopf("liste")[1])
        self.uebrig_knopf.pack(side="left")
        self.ablauf_unten["uebrig"] = leiste_unten(t, "uebrig", haupt=(
            _sb_text("assistent", "knoepfe", "weiter"), lambda: self.ablauf_weiter("uebrig"), "TButton"))

        # Abschluss
        t = tafel("ende", None)
        r = rahmen(t.innen, 0, _sb_text("assistent", "geaendert_titel"), "liste")
        # Schritt 474 (Nutzer 19.12.2026: „Die Auflistung was geändert wurde ist etwas unscheinbar“): Kopfzeile mit der
        # Summe, je Zeile ein Zeichen in Ampelfarbe, Bezeichnungen dunkel, Geändertes fett
        self.ablauf_ergebnis_kopf = tk.Label(r.innen, text="", font=(S.SCHRIFT, 10, "bold"), fg=S.TEXT, bg=S.KARTE,
                                             anchor="w")
        self.ablauf_ergebnis_kopf.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, S.px(6)))
        self.ablauf_ergebnis, self.ablauf_ergebnis_zeichen = {}, {}
        for n, schl in enumerate(("duplikate", "namen", "struktur", "leer", "uebrig"), 1):
            zeichen = tk.Label(r.innen, text="–", width=2, font=(S.SCHRIFT, 10, "bold"), fg=S.GRAU, bg=S.KARTE)
            zeichen.grid(row=n, column=0, sticky="w", pady=1)
            tk.Label(r.innen, text=_sb_text("assistent", "ergebnis", schl), font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE,
                     anchor="w").grid(row=n, column=1, sticky="w", pady=1)
            w = tk.Label(r.innen, text="", font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE, anchor="w")
            w.grid(row=n, column=2, sticky="w", padx=(S.px(24), 0), pady=1)
            self.ablauf_ergebnis[schl], self.ablauf_ergebnis_zeichen[schl] = w, zeichen
        r.innen.columnconfigure(0, weight=0)
        r.innen.columnconfigure(2, weight=1)
        u = t.unten
        ak = knopf(u, _sb_text("assistent", "knoepfe", "alles"), self.ablauf_alles_zurueck, "rueckgaengig",
                   hinweis=_sb_text("assistent", "knoepfe", "alles_hinweis"))
        ak.grid(row=0, column=0, padx=(0, S.px(8)))
        rk = knopf(u, _sb_knopf("rueckgaengig")[0], self.dateinamen_rueckgaengig, "rueckgaengig",
                   hinweis=_sb_knopf("rueckgaengig")[1])
        rk.grid(row=0, column=1, padx=(0, S.px(8)))
        prk = knopf(u, _sb_knopf("protokolle")[0], self.dateinamen_protokolle_oeffnen, "ordner",
                    hinweis=_sb_knopf("protokolle")[1])
        prk.grid(row=1, column=0, columnspan=2, sticky="w", pady=(S.px(6), 0))
        nk = knopf(u, _sb_text("assistent", "knoepfe", "neu"), self.ablauf_neu, "neu",
                   hinweis=_sb_text("assistent", "knoepfe", "neu_hinweis"))
        nk.grid(row=0, column=3, padx=(0, S.px(8)))
        fk = knopf(u, _sb_text("assistent", "knoepfe", "taggen"), lambda: self.zeige_seite("taggen"), None,
                   "Primaer.TButton")
        fk.grid(row=0, column=4)
        self.ablauf_unten["ende"] = (ak, rk, prk, nk, fk)

        # Zeilenumbruch folgt der Breite der rechten Seite (feste Umbruchbreiten hätten das Fenster breiter gemacht)
        umbrechen = []

        def sammeln(w):
            for k in w.winfo_children():
                if isinstance(k, tk.Label) and int(str(k.cget("wraplength")) or 0) == S.px(420):
                    umbrechen.append(k)
                sammeln(k)
        sammeln(rechts)

        rollflaeche = rechts
        while rollflaeche is not None and not isinstance(rollflaeche, S.Rollbereich):
            rollflaeche = rollflaeche.master

        def breite(e):
            # Schritt 535: solange die Seite noch keine Breite hat (Fensteraufbau), richtet sich die Spalte nach dem Text und
            # der Text nach der Spalte - unter Windows wechselte das endlos (397/328), der Start hing
            if rollflaeche is not None and rollflaeche.cv.winfo_width() <= 1:
                return
            b = max(S.px(320), e.width - S.px(106))
            for k in umbrechen:
                try:
                    if int(str(k.cget("wraplength"))) != b:
                        k.configure(wraplength=b)
                except tk.TclError:
                    pass
        rechts.bind("<Configure>", breite, add="+")

        # Reihenfolge der Liste wie bisher (Tests, Sperren während eines Vorgangs)
        self.dateinamen_knoepfe = [pn, on, an, rk, prk, ps, os_, as_]
        # Schritt 408/409: „Plan öffnen“ und „Anwenden“ nur, solange der zuletzt erstellte Plan zu diesem Schritt UND
        # zur Auswahl passt; sonst grau, Hinweis daneben
        self.plan_knoepfe = {"namen": (on, an, sn), "struktur": (os_, as_, ss)}
        self.ablauf_plan_texte = {"namen": tn, "struktur": ts}
        for _o, aus, _s in self.plan_knoepfe.values():
            aus.hinweis_frei = aus.hinweis.text
        self._plan_stand, self._plan_gesperrt = None, False
        self._optionen_laden()                               # Schritt 544: gelten für alle Bilderordner, jede Änderung gleich gemerkt
        for v in (self.nach_datum, self.video_ziel, self.einsortier_tiefe, self.berichte_voranstellen,
                  self.videos_einsortieren, self.leere_ordner_loeschen):
            v.trace_add("write", lambda *_: self._optionen_merken())
        for v in (self.nach_datum, self.video_ziel, self.einsortier_tiefe, self.berichte_voranstellen,
                  self.videos_einsortieren, self.leere_ordner_loeschen, self.vars.get("BILD_ORDNER")):
            if v is not None:
                v.trace_add("write", lambda *_: self.plan_zustand())
        if self.vars.get("BILD_ORDNER") is not None:
            self.vars["BILD_ORDNER"].trace_add("write", lambda *_: self.ablauf_laden())
        # Code-Prüfung 468: auch Zurück/Überspringen/Weiter während einer Aufgabe gesperrt (beide schreiben den Stand)
        self.berichte_knoepfe = [bk, fd, tl, ak, nk] + [k for s in ("duplikate", "namen", "struktur", "uebrig")
                                                for k in (self.ablauf_unten[s][0], self.ablauf_unten[s][2])] + \
            [self.ablauf_unten["duplikate"][3], self.ablauf_unten["uebrig"][3]]
        self.duplikate_knoepfe = [dk, dn]                    # Schritt 386: während eines Vorgangs gesperrt
        self.ablauf_schritt = db.ASSISTENT_SCHRITTE[0]
        self.uebrig_zeigen()
        self.ablauf_laden()
        self.plan_zustand()

    # ---------- Schritt 468: Assistent - Stand, Anzeige, Weiterschalten
    def _ablauf_stand(self):
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            return None, None
        try:
            return ordner, db.assistent_lies(ordner)
        except OSError:
            return ordner, None

    def ablauf_optionen_lesen(self):
        """Die gewählten Optionen (für Assistent.json und die Liste links)."""
        return {"nach_datum": bool(self.nach_datum.get()), "voranstellen": bool(self.berichte_voranstellen.get()),
                "tiefe": self.einsortier_tiefe.get(), "videos": self.videos_einsortieren.get(),
                "video_ziel": self.video_ziel.get(), "leere": bool(self.leere_ordner_loeschen.get())}

    def ablauf_laden(self):
        """Stand des Durchgangs für den gewählten Bilderordner (Schritt 544: die Optionen hängen nicht mehr am Ordner)."""
        if not hasattr(self, "ablauf_tafeln"):
            return
        _ordner, stand = self._ablauf_stand()
        stand = stand or {"schritt": db.ASSISTENT_SCHRITTE[0], "optionen": {}}
        self._ablauf_uebrig = None                           # 2. Code-Prüfung 468: Zahl des vorigen Ordners nicht zeigen
        self.ablauf_zeigen(stand.get("schritt") or db.ASSISTENT_SCHRITTE[0], merken=False)

    def _videos_gewaehlt(self):
        """Schritt 544: „im eigenen Video-Ordner“ angeklickt - der gezeigte Ordner gilt ab jetzt fest. Als bloßer Vorschlag
        wechselte er mit jedem Bilderordner („Videos“ daneben)."""
        if self.videos_einsortieren.get() == "eigener" and not self.video_ziel.get().strip() and self.video_ziel_vorschlag():
            self.video_ziel.set(self.video_ziel_vorschlag())
        self.video_ziel_zustand()

    def _optionen_merken(self):
        try:
            db.optionen_schreibe(self.ablauf_optionen_lesen())
        except (OSError, tk.TclError):
            pass

    def _optionen_laden(self):
        o = db.optionen_lies()
        for schl, var in (("nach_datum", self.nach_datum), ("voranstellen", self.berichte_voranstellen),
                          ("leere", self.leere_ordner_loeschen)):
            if isinstance(o.get(schl), bool) and var.get() != o[schl]:
                var.set(o[schl])
        if o.get("tiefe") in db.EINSORTIEREN_TIEFEN and self.einsortier_tiefe.get() != o["tiefe"]:
            self.einsortier_tiefe.set(o["tiefe"])
        if o.get("videos") in ("monat", "eigener", "nicht") and self.videos_einsortieren.get() != o["videos"]:
            self.videos_einsortieren.set(o["videos"])
        if isinstance(o.get("video_ziel"), str) and self.video_ziel.get() != o["video_ziel"]:
            self.video_ziel.set(o["video_ziel"])
        self.video_ziel_zustand()

    def _ablauf_klick(self, schritt):
        """Klick in der Checkliste - nicht, solange eine Aufgabe läuft (sie schreibt den Stand selbst), und (Schritt 473)
        nicht auf einen Schritt, dessen Vorgänger noch offen sind."""
        if not self.lauf.laeuft() and self.ablauf_erreichbar(schritt):
            self.ablauf_zeigen(schritt)

    def ablauf_erreichbar(self, schritt, erledigt=None):
        """Schritt 473 (Nutzer 19.12.2026: Folgeschritte erst, wenn die vorigen ausgeführt oder bewusst übersprungen
        sind): erledigte/übersprungene Schritte, der gerade gezeigte und der erste offene - „Abschluss“ erst nach 1-4."""
        if erledigt is None:
            erledigt = ((self._ablauf_stand()[1] or {}).get("erledigt") or {})
        if schritt in erledigt or schritt == getattr(self, "ablauf_schritt", None):
            return True
        folge = list(db.ASSISTENT_SCHRITTE)
        return schritt in folge and all(s in erledigt for s in folge[:folge.index(schritt)])

    def _ablauf_erster_offener(self, erledigt):
        return next((s for s in db.ASSISTENT_SCHRITTE[:-1] if s not in erledigt), None)

    def ablauf_zeigen(self, schritt, merken=True):
        """Tafel des Schritts zeigen (Klick in der Checkliste, Weiter, Zurück)."""
        if schritt not in getattr(self, "ablauf_tafeln", {}):
            return
        for s, t in self.ablauf_tafeln.items():
            if s == schritt:
                t.grid(row=0, column=0, sticky="nsew")
            else:
                t.grid_remove()
        self.ablauf_schritt = schritt
        if merken:
            ordner, stand = self._ablauf_stand()
            if stand is not None and stand.get("schritt") != schritt:
                stand["schritt"] = schritt
                try:
                    db.assistent_schreibe(ordner, stand)
                except OSError:
                    pass
        if schritt == "uebrig":
            if merken:
                self.uebrig_zeigen()
            else:
                # 2. Code-Prüfung 468: beim Tippen im Feld „Bilderordner“ nicht je Zeichen alle Nacharbeiten-Listen lesen
                alt = getattr(self, "_ablauf_uebrig_auftrag", None)
                if alt:
                    try:
                        self.root.after_cancel(alt)
                    except tk.TclError:
                        pass
                self._ablauf_uebrig_auftrag = self.root.after(400, self._ablauf_uebrig_spaeter)
        self.ablauf_aktualisieren()

    def _ablauf_uebrig_spaeter(self):
        self._ablauf_uebrig_auftrag = None
        if getattr(self, "ablauf_schritt", None) == "uebrig":
            self.uebrig_zeigen()
            self.ablauf_aktualisieren()

    def ablauf_aktualisieren(self):
        """Checkliste (✓ erledigt, ▶ jetzt, ○ offen) mit Ergebnis, Optionen links, Zusammenfassung im Abschluss."""
        if not hasattr(self, "ablauf_zeilen"):
            return
        S = gui_stil
        _ordner, stand = self._ablauf_stand()
        erledigt = (stand or {}).get("erledigt") or {}
        offen = self._ablauf_erster_offener(erledigt)
        for schritt, (zeile, punkt, bild, titel, info) in self.ablauf_zeilen.items():
            jetzt = schritt == self.ablauf_schritt
            fertig = schritt in erledigt
            frei = self.ablauf_erreichbar(schritt, erledigt)              # Schritt 473: spätere Schritte grau
            for w in (zeile, punkt, bild, titel, info):
                w.configure(cursor="hand2" if frei else "arrow")
            zeile.configure(takefocus=1 if frei else 0)
            hinweis = getattr(self, "ablauf_hinweise", {}).get(schritt)
            if hinweis is not None:
                hinweis.text = "" if frei or not offen else _sb_text(
                    "assistent", "gesperrt", nr=db.ASSISTENT_SCHRITTE.index(offen) + 1,
                    name=_sb_text("assistent", offen, "kurz").split(None, 1)[-1])    # ohne die Nummer vorne
            grund = S.AKZENT_HELL if jetzt else S.KARTE
            for w in (zeile, punkt, bild, titel, info):
                w.configure(bg=grund)
            mit_fehler = fertig and (erledigt.get(schritt) or {}).get("fehler")
            punkt.configure(text="▶" if jetzt else "!" if mit_fehler else "✓" if fertig else "○",
                            fg=S.AKZENT if jetzt else S.GELB_SCHRIFT if mit_fehler else S.GRUEN if fertig else S.GRAU)
            titel.configure(fg=S.AKZENT_DUNKEL if jetzt else S.TEXT if frei else S.HELLGRAU)
            if not frei:
                punkt.configure(fg=S.HELLGRAU)
            text = self.ablauf_info(schritt, erledigt.get(schritt))
            info.configure(text=text)
            if text:                                         # ohne Ergebnis keine leere zweite Zeile
                info.grid()
            else:
                info.grid_remove()
        o = self.ablauf_optionen_lesen()
        zeilen = [("✓" if o["nach_datum"] else "–") + " " + _sb_text("assistent", "opt", "nach_datum"),
                  ("✓" if o["voranstellen"] else "–") + " " + _sb_text("assistent", "opt", "voranstellen"),
                  "✓ " + _sb_text("assistent", "opt", "videos", wahl=_sb_text("assistent", "opt", "videos_" + o["videos"])),
                  "✓ " + _sb_text("assistent", "opt", "tiefe", tiefe=_sb_text("aufbau", o["tiefe"], "text")),
                  ("✓" if o["leere"] else "–") + " " + _sb_text("leere_ordner", "text")]
        dup = (erledigt.get("duplikate") or {}).get("ueber")
        if dup is not None:
            zeilen.insert(0, "✓ " + _sb_text("assistent", "opt", "dup_ueber" if dup else "dup_selber"))
        self.ablauf_optionen.configure(text="\n".join(zeilen))
        # Duplikate: Stand der letzten Suche
        d = erledigt.get("duplikate")
        schild = self.ablauf_duplikate_schild
        z = ft_zahlen.zahl
        if getattr(self, "_dup_sucht", False):                 # Schritt 469: während der Suche
            self._schild_setzen(schild, None, _sb_text("assistent", "dup_sucht"))
        elif not d or d.get("uebersprungen"):
            self._schild_setzen(schild, None, self.ablauf_info("duplikate", d) or _sb_text("assistent", "dup_noch_nicht"))
        else:
            # Schritt 476: Ergebnis als Schild mit dem nächsten Schritt (statt Meldung)
            online = (_sb_text("duplikate_ergebnis", "nur_online", anzahl=d["online"]).strip() + " ") if d.get("online") else ""
            if d.get("anzahl"):
                self._schild_setzen(schild, "ansehen", _sb_text("assistent", "schild", "dup_gefunden", anzahl=d["anzahl"],
                                                                zahl=z(d["anzahl"])),
                                    online + _sb_text("assistent", "schild", "dup_weiter_nach"))
            elif d.get("gesucht") is not None:
                self._schild_setzen(schild, "gut", _sb_text("duplikate_ergebnis", "keine", gesucht=z(d["gesucht"])),
                                    online + _sb_text("assistent", "schild", "weiter_weiter"))
            else:                                            # Stand von vor Schritt 476 (ohne Zahl)
                self._schild_setzen(schild, "gut", self.ablauf_info("duplikate", d),
                                    _sb_text("assistent", "schild", "weiter_weiter"))
        # Abschluss
        summe = {"dateien": 0, "leer": 0, "fehler": 0}
        for schl, w in self.ablauf_ergebnis.items():
            quelle = erledigt.get("struktur") if schl == "leer" else erledigt.get(schl)
            zeichen, farbe, fett = self.ablauf_ergebnis_art(schl, quelle)          # Schritt 474
            w.configure(text=self.ablauf_info(schl, quelle, ende=True) or "–",
                        font=(S.SCHRIFT, 10, "bold" if fett else "normal"))
            self.ablauf_ergebnis_zeichen[schl].configure(text=zeichen, fg=farbe)
            if quelle and not quelle.get("uebersprungen") and not quelle.get("nichts"):
                if schl in ("namen", "struktur"):
                    summe["dateien"] += quelle.get("dateien") or 0
                    summe["fehler"] += quelle.get("fehler") or 0
                elif schl == "leer":
                    summe["leer"] += quelle.get("leer") or 0
        z = ft_zahlen.zahl
        if summe["dateien"] or summe["leer"] or summe["fehler"]:
            teile = [_sb_text("assistent", "kopf_dateien", anzahl=summe["dateien"], zahl=z(summe["dateien"]))]
            if summe["leer"]:
                teile.append(_sb_text("assistent", "kopf_leer", anzahl=summe["leer"], zahl=z(summe["leer"])))
            teile.append(_sb_text("assistent", "kopf_fehler", anzahl=summe["fehler"], zahl=z(summe["fehler"])))
            self.ablauf_ergebnis_kopf.configure(text=", ".join(teile), fg=S.GELB_SCHRIFT if summe["fehler"] else S.GRUEN)
        else:
            self.ablauf_ergebnis_kopf.configure(text=_sb_text("assistent", "kopf_nichts"), fg=S.GRAU)
        try:                                                 # Schritt 1 hat kein „Zurück“ (auch nach dem Entsperren)
            self.ablauf_unten["duplikate"][0].configure(state="disabled")
        except (KeyError, tk.TclError):
            pass
        # Immer nur EIN blauer Knopf (Regel 9): Duplikate - vor der Suche „Duplikate suchen“, danach „Weiter“;
        # Übriggebliebene - solange etwas offen ist „Nacharbeiten …“, sonst „Weiter“
        try:
            gesucht = "duplikate" in erledigt
            st = getattr(self, "_ablauf_uebrig", None)
            # Schritt 477 (Nutzer 19.12.2026, Bildschirmfoto: 1.075 Duplikate, aber „Weiter →“ blau): solange gefundene
            # Duplikate in „Nacharbeiten“ offen sind, ist dort der nächste Schritt
            dup_offen = gesucht and bool((erledigt.get("duplikate") or {}).get("anzahl")) and (
                st is None or bool((st[1] or {}).get("duplikat")))      # Liste noch nicht gelesen: als offen zeigen
            self.duplikate_knoepfe[0].configure(style="TButton" if gesucht else "Primaer.TButton")
            self.duplikate_knoepfe[1].configure(style="Primaer.TButton" if dup_offen else "TButton")
            self.ablauf_unten["duplikate"][3].configure(style="Primaer.TButton" if gesucht and not dup_offen else "TButton")
            offen = bool(st and st[0])
            self.nacharbeiten_knopf.configure(style="Primaer.TButton" if offen else "TButton")
            self.ablauf_unten["uebrig"][3].configure(style="TButton" if offen else "Primaer.TButton")
        except (KeyError, IndexError, AttributeError, tk.TclError):
            pass
        # Schritt 469 (Nutzer 19.12.2026: „Das Statusfenster unten schneidet oben was weg“): Schritt, Ergebnis oder
        # „Gewählte Optionen“ ändern die Höhe des Inhalts - die Seite neu aufteilen, sonst bleibt die alte Höhe stehen
        if hasattr(self, "werkzeug_neu_messen"):
            self.werkzeug_neu_messen("bereinigen")

    @staticmethod
    def ablauf_ergebnis_art(schritt, e):
        """Schritt 474: (Zeichen, Farbe, fett) einer Zeile im Abschluss - ✓ grün = geändert, ● = gefunden/bleibt
        (blau bzw. gelb), ! gelb = Fehler, – grau = übersprungen oder nichts zu tun."""
        S = gui_stil
        if not e or e.get("uebersprungen") or e.get("nichts"):
            return "–", S.GRAU, False
        if e.get("fehler"):
            return "!", S.GELB_SCHRIFT, True
        if schritt in ("namen", "struktur") and e.get("dateien") or schritt == "leer" and e.get("leer"):
            return "✓", S.GRUEN, True
        if schritt == "duplikate" and e.get("anzahl"):
            return "●", S.AKZENT, False
        if schritt == "uebrig" and e.get("offen"):
            return "●", S.GELB_SCHRIFT, False
        return "–", S.GRAU, False

    def ablauf_info(self, schritt, e, ende=False):
        """Kurzer Satz zum Ergebnis eines Schritts (Checkliste und Abschluss)."""
        z = ft_zahlen.zahl
        if not e:
            if not ende and schritt in ("namen", "struktur") and self._plan_stand and self._plan_stand[0] == schritt \
                    and self._plan_stand[1] == self.plan_auswahl(schritt):
                return _sb_text("assistent", "info", "plan")
            if schritt == "uebrig" and not ende:
                st = getattr(self, "_ablauf_uebrig", None)
                return _sb_text("assistent", "info", "uebrig_offen", anzahl=st[0]) if st and st[0] else ""
            return ""
        if e.get("uebersprungen"):
            return _sb_text("assistent", "info", "uebersprungen")
        if schritt == "duplikate":
            return (_sb_text("assistent", "info", "dup", anzahl=e.get("anzahl", 0), zahl=z(e.get("anzahl", 0)))
                    if e.get("anzahl") else _sb_text("assistent", "info", "dup_keine"))
        if schritt in ("namen", "struktur"):
            if e.get("nichts"):
                return _sb_text("assistent", "info", "nichts")
            if e.get("fehler"):
                return _sb_text("assistent", "info", "fehler", anzahl=e.get("dateien", 0), zahl=z(e.get("dateien", 0)),
                                fehler=z(e["fehler"]))
            text = _sb_text("assistent", "info", schritt, anzahl=e.get("dateien", 0), zahl=z(e.get("dateien", 0)))
            if schritt == "struktur" and e.get("leer") and not ende:
                text += _sb_text("assistent", "info", "leer_dazu", anzahl=e["leer"], zahl=z(e["leer"]))
            return text
        if schritt == "leer":
            return _sb_text("assistent", "info", "leer", anzahl=e.get("leer", 0), zahl=z(e.get("leer", 0))) \
                if e.get("leer") else ""
        if schritt == "uebrig":
            return (_sb_text("assistent", "info", "uebrig_offen", anzahl=e["offen"]) if e.get("offen")
                    else _sb_text("assistent", "info", "uebrig_nichts"))
        return ""

    def _ablauf_merken(self, schritt, angaben, log=None, weiter=True, ordner=None):
        """ordner: der Ordner, für den die Aufgabe lief (Code-Prüfung 468 - nicht der inzwischen gewählte)."""
        gewaehlt = self._ordner()
        ordner = ordner or gewaehlt
        if not ordner or not os.path.isdir(ordner):
            return
        try:
            stand = db.assistent_lies(ordner)
            stand["optionen"] = self.ablauf_optionen_lesen()
            db.assistent_schreibe(ordner, stand)
            stand = db.assistent_erledigt(ordner, schritt, angaben, log=log, weiter=weiter)
        except OSError:
            return
        if os.path.normcase(os.path.abspath(ordner)) != os.path.normcase(os.path.abspath(gewaehlt or "")):
            return                                           # anderer Ordner gewählt - dessen Anzeige bleibt
        if weiter:
            self.ablauf_zeigen(stand["schritt"], merken=False)
        else:
            self.ablauf_aktualisieren()

    def ablauf_weiter(self, schritt):
        """„Weiter →“ bei Duplikaten und Übriggebliebenen: erledigt (ohne Suche: übersprungen)."""
        ordner, stand = self._ablauf_stand()
        if stand is None:
            return
        if schritt == "uebrig":
            self.uebrig_zeigen()
            st = getattr(self, "_ablauf_uebrig", None)
            self._ablauf_merken("uebrig", {"offen": st[0] if st else 0})
        elif schritt in stand.get("erledigt", {}):
            self._ablauf_merken(schritt, stand["erledigt"][schritt])
        else:
            self._ablauf_merken(schritt, {"uebersprungen": True})

    def ablauf_ueberspringen(self, schritt):
        """Schritt auslassen. 2. Code-Prüfung 468: ein schon erledigter Schritt behält sein Ergebnis (samt Protokoll)."""
        _ordner, stand = self._ablauf_stand()
        e = ((stand or {}).get("erledigt") or {}).get(schritt)
        if e and not e.get("uebersprungen"):
            self._ablauf_merken(schritt, e)
        else:
            self._ablauf_merken(schritt, {"uebersprungen": True})

    def ablauf_zurueck(self, schritt):
        i = db.ASSISTENT_SCHRITTE.index(schritt)
        if i:
            self.ablauf_zeigen(db.ASSISTENT_SCHRITTE[i - 1])

    def ablauf_angewendet(self, schritt, ordner, vorher_log, nichts=False):
        """Nach „Anwenden“ (Umbenennen/Einsortieren): Ergebnis festhalten und zum nächsten Schritt."""
        if not hasattr(self, "ablauf_tafeln"):
            return
        if nichts:
            self._ablauf_merken(schritt, {"nichts": True}, ordner=ordner)
            return
        try:
            log, dateien, leer = db.assistent_ergebnis(ordner, vorher_log)
        except OSError:
            return
        e = db.LETZTES_ERGEBNIS or {}
        fehler = e.get("fehler", 0) if os.path.normcase(e.get("wurzel", "")) == os.path.normcase(os.path.abspath(ordner)) else 0
        if log:
            # 2. Code-Prüfung 468: mit Fehlern (z. B. Dateien gesperrt) nicht weiter - gelb markiert, Ausgabe ansehen
            angaben = {"dateien": dateien, "leer": leer}
            if fehler:
                angaben["fehler"] = fehler
            self._ablauf_merken(schritt, angaben, log=log, ordner=ordner, weiter=not fehler)

    def ablauf_neu(self):
        ordner = self._ordner()
        if ordner and os.path.isdir(ordner):
            db.assistent_neu(ordner)
        self.ablauf_zeigen(db.ASSISTENT_SCHRITTE[0])

    def ablauf_alles_zurueck(self):
        """„Alles rückgängig …“: alle Läufe dieses Durchgangs zurücknehmen (neuester zuerst)."""
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        offen = db.assistent_offene_laeufe(ordner)          # 2. Code-Prüfung 468: auch Umbenennungen in „Nacharbeiten“
        if not offen:
            messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("assistent", "nichts_zurueck"))
            return
        if self._bereinigen_frage("alles", ordner, [("info", _sb_text("assistent", "alles_text", anzahl=len(offen)))]):
            self._starte_aufgabe(self._plan_verbraucht(db.assistent_alles_zurueck, ordner),
                                 _sb_text("aufgabe", "rueckgaengig"), nach_ende=lambda: self._ablauf_abgleichen(ordner))

    # ---------- Schritt 408: passt der erstellte Plan noch zur Auswahl?
    def plan_auswahl(self, art):
        """Alles, was in den Plan eingeht: Bilderordner und die Auswahl des Schritts („namen“ = 1, „struktur“ = 3)."""
        ordner = os.path.normcase(os.path.normpath(self._ordner() or "."))
        if art == "struktur":
            wohin = self.videos_einsortieren.get()
            leere = bool(self.leere_ordner_loeschen.get()) if hasattr(self, "leere_ordner_loeschen") else True
            return (ordner, self.einsortier_tiefe.get(), wohin, self.video_ziel_wert() if wohin == "eigener" else "",
                    leere)                                   # Schritt 466
        return (ordner, bool(self.nach_datum.get()), bool(self.berichte_voranstellen.get()))     # Schritt 468: ohne Videos

    def plan_zustand(self):
        """„Plan öffnen“ und „Plan ausführen“/„Ordnerstruktur bauen“ grau, wenn es für diesen Schritt keinen Plan zur
        jetzigen Auswahl gibt (beide Schritte teilen sich eine Plan-Datei). Passt nur die Auswahl nicht mehr, steht es
        daneben."""
        stand = self._plan_stand
        for art, (knopf, ausfuehren, schild) in getattr(self, "plan_knoepfe", {}).items():
            try:
                meiner = stand is not None and stand[0] == art
                passt = meiner and stand[1] == self.plan_auswahl(art)
                leer = getattr(self, "ablauf_tafeln", None) is not None and \
                    getattr(self, "_plan_leer", None) == (art, self.plan_auswahl(art))
                for k in (knopf, ausfuehren):
                    k.configure(state="normal" if passt and not self._plan_gesperrt else "disabled")
                if leer and not self._plan_gesperrt:
                    # Schritt 468 (Code-Prüfung): leerer Plan - „Anwenden und weiter“ stellt „nichts zu tun“ fest und
                    # geht weiter (vorher blieb nur „Schritt überspringen“)
                    ausfuehren.configure(state="normal")
                    ausfuehren.hinweis.text = ausfuehren.hinweis_frei
                    passt_aktion = True
                else:
                    passt_aktion = passt
                ausfuehren.hinweis.text = ausfuehren.hinweis_frei if passt else _sb_text("plan_fehlt")
                knopf.hinweis.text = _sb_knopf("plan_oeffnen")[1] if passt else _sb_text("plan_fehlt")
                if meiner and not passt and not self._plan_gesperrt:
                    if not schild.winfo_manager():
                        schild.pack(side="left", padx=(gui_stil.px(4), 0))
                elif schild.winfo_manager():
                    schild.pack_forget()
                # Schritt 468: die gerade mögliche Aktion blau (Regel 9) - ohne passenden Plan „Plan erstellen“,
                # mit Plan „Anwenden und weiter“; im Plan-Kasten steht, was der Plan ändern würde
                unten = getattr(self, "ablauf_unten", {}).get(art)
                if unten and unten[1] is not None:
                    unten[1].configure(style="TButton" if passt_aktion else "Primaer.TButton")
                    ausfuehren.configure(style="Primaer.TButton" if passt_aktion else "TButton")
                schild = getattr(self, "ablauf_plan_schilder", {}).get(art)
                if schild is not None:
                    # Schritt 476: Ergebnis als Schild mit dem nächsten Schritt; ist nichts zu tun, heißt der blaue
                    # Knopf „Weiter →“ (es gibt nichts anzuwenden)
                    grund = getattr(self, "_plan_leer_grund", None) if art == "struktur" else None     # Schritt 471
                    leer_text = grund or (_sb_text("nichts_umzubenennen") if art == "namen"
                                          else _sb_text("assistent", "plan_nichts"))
                    if leer and not self._plan_gesperrt:
                        self._schild_setzen(schild, "gut", leer_text, _sb_text("assistent", "schild", "weiter_weiter"))
                    elif passt:
                        self._schild_setzen(schild, "info", self._ablauf_plan_text(art),
                                            _sb_text("assistent", "schild", "weiter_anwenden"))
                    elif self._plan_gesperrt and getattr(self, "_plan_anwenden", None) == art:
                        # Schritt 541: „Noch kein Plan“ sah aus, als finge alles von vorne an
                        self._schild_setzen(schild, None, _sb_text("assistent", "plan_pruefen"))
                    else:
                        self._schild_setzen(schild, None, _sb_text("assistent", "plan_veraltet_text") if meiner else
                                            _sb_text("assistent", "kein_plan"))
                    ausfuehren.configure(text=_sb_text("assistent", "knoepfe", "weiter" if leer else "anwenden"))
            except (tk.TclError, AttributeError):
                pass
        if hasattr(self, "ablauf_zeilen"):
            self.ablauf_aktualisieren()

    def _ablauf_plan_text(self, art):
        """Schritt 468: kurzer Inhalt des erstellten Plans für den Plan-Kasten (Dateinamen: wie die Meldung nach
        „Plan erstellen“; Struktur: Anzahl Dateien und leere Ordner)."""
        ordner = self._ordner()
        try:
            pfad = db.plan_datei(ordner)
            schl = (art, pfad, os.path.getmtime(pfad), os.path.getsize(pfad))
            if getattr(self, "_ablauf_plan_cache", (None,))[0] == schl:   # großer Plan nicht bei jedem Klick lesen
                return self._ablauf_plan_cache[1]
            plan = db.lies(pfad)
        except Exception:
            return ""
        if art == "namen":
            text = gui_texte.plan_umfang(plan).strip() if plan else _sb_text("nichts_umzubenennen")
        else:
            leere = db.lies_leere_ordner_plan(ordner)
            teile = [_sb_text("assistent", "plan_struktur", anzahl=len(plan), zahl=ft_zahlen.zahl(len(plan)))] if plan else []
            if leere:
                teile.append(_sb_text("assistent", "plan_leere", anzahl=len(leere), zahl=ft_zahlen.zahl(len(leere))))
            text = " · ".join(teile) or _sb_text("assistent", "plan_nichts")
        self._ablauf_plan_cache = (schl, text)
        return text

    @staticmethod
    def _schild_baue(eltern, grund):
        """Schritt 476 (Nutzer 19.12.2026: „‚nichts zu tun‘ muss man aber auch erst einmal finden … etwas ratlos“):
        Ergebnis von „Plan erstellen“/„Duplikate suchen“ als Schild - Zeichen in Ampelfarbe, fetter Satz, darunter
        der nächste Schritt. .text ist der Satz (Tests lesen ihn), .grund die Farbe des Kastens darum."""
        S = gui_stil
        f = tk.Frame(eltern, bg=grund)
        f.columnconfigure(1, weight=1)
        f.grund = grund
        f.punkt = tk.Label(f, text="", font=(S.SCHRIFT, 10, "bold"), bg=grund)
        # Schritt 568: padx - Windows zeichnet fette Zeilen mit „“ etwas breiter, als Tk sie misst; im englischen Plan fehlte am
        # Zeilenende ein Buchstabe („th“ statt „the“)
        f.text = tk.Label(f, text="", font=(S.SCHRIFT, 9), fg=S.TEXT, bg=grund, anchor="w", justify="left",
                          wraplength=S.px(420), padx=S.px(8))
        f.text.grid(row=0, column=1, sticky="w")
        f.weiter = tk.Label(f, text="", font=(S.SCHRIFT, 9), fg=S.TEXT, bg=grund, anchor="w", justify="left",
                            wraplength=S.px(420), padx=S.px(8))
        return f

    @staticmethod
    def _schild_setzen(f, art, text, weiter=""):
        """art: None = schlichter Text im Kasten (noch nichts gesucht/kein Plan), "gut" = grün ✓, "info" = blau ●,
        "ansehen" = gelb ●."""
        S = gui_stil
        if art and "\n\n" in text:
            # lange Gründe („Nichts einzusortieren – …“ mit Absätzen): nur der erste Absatz fett, der Rest normal darunter
            text, rest = text.split("\n\n", 1)
            weiter = rest.strip() + ("\n\n" + weiter if weiter else "")
        bg, zeichen, farbe = {"gut": (S.GRUEN_HELL, "✓", S.GRUEN), "info": (S.KARTE, "●", S.AKZENT),
                              "ansehen": (S.GELB_HELL, "●", S.GELB)}.get(art, (f.grund, "", None))
        f.configure(bg=bg, padx=S.px(10) if art else 0, pady=S.px(7) if art else 0)
        for w in (f.punkt, f.text, f.weiter):
            w.configure(bg=bg)
        if art:
            f.punkt.configure(text=zeichen, fg=farbe)
            f.punkt.grid(row=0, column=0, sticky="nw")
        else:
            f.punkt.grid_remove()
        f.text.configure(text=text, font=(S.SCHRIFT, 10, "bold") if art else (S.SCHRIFT, 9),
                         fg=S.TEXT if art else S.GRAU if f.grund == S.KARTE else S.TEXT)
        f.weiter.configure(text=weiter)
        if weiter:
            f.weiter.grid(row=1, column=1, sticky="w", pady=(S.px(2), 0))
        else:
            f.weiter.grid_remove()

    def _ablauf_plan_vormerken(self, ordner, text):
        """Schritt 471: ausführlicher Text zum Struktur-Plan (Ziele, umgeordnete, leere Ordner) für den Plan-Kasten -
        gilt, solange die Plan-Datei dieselbe ist (wie der Zwischenspeicher in _ablauf_plan_text)."""
        try:
            pfad = db.plan_datei(ordner)
            self._ablauf_plan_cache = (("struktur", pfad, os.path.getmtime(pfad), os.path.getsize(pfad)), text)
        except OSError:
            pass
        self.plan_zustand()

    def _plan_erstellen(self, art, funktion, ordner, anwenden=False):
        """Aufgabe, die den Plan erstellt und sich merkt, für welche Auswahl - gestoppt oder mit Fehler: kein Plan."""
        auswahl = self.plan_auswahl(art) if hasattr(self, "plan_knoepfe") else None
        self._plan_stand, self._plan_gescheitert = None, True         # Schritt 411: gilt, bis der neue Plan lesbar ist
        self._plan_leer = self._plan_leer_grund = None
        self._plan_anwenden = art if anwenden else None              # Schritt 541: für den Text im Plan-Kasten

        def arbeit():
            funktion(ordner)
            zeilen = db.lies(db.plan_datei(ordner))
            self._plan_gescheitert = False
            if not zeilen and not (art == "struktur" and db.lies_leere_ordner_plan(ordner)):     # Schritt 466
                self._plan_leer = (art, auswahl)             # Schritt 468: im Assistenten „Weiter“ (nichts zu tun)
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
        """Was nicht wirkt, ist ausgegraut (Regel 9): der Ordner nur bei „eigener Video-Ordner“. Zeigt den Ordner
        gekürzt (voller Pfad als Hinweis). Schritt 467: nur noch eine Zeile für beide Schritte."""
        if not hasattr(self, "video_ziel_label"):
            return
        eigener = self.videos_einsortieren.get() == "eigener"
        ziel = self.video_ziel_wert()
        leer = _sb_text("video_ziel", "leer")
        self.video_ziel_label.configure(text=gui_texte.kurzer_pfad(ziel, VIDEO_ZIEL_TEILE) if ziel else leer,
                                        state="normal" if eigener else "disabled")
        self.video_ziel_hinweis.text = ziel or leer
        self.video_ziel_knopf.configure(state="normal" if eigener else "disabled")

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
        self._ablauf_uebrig = st                                 # Schritt 468: für die Checkliste (nicht je Klick lesen)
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
        if hasattr(self, "ablauf_ergebnis"):                     # Schritt 468: Checkliste und blauer Knopf folgen
            self.ablauf_aktualisieren()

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
                                  (False, _sb_text("duplikate_frage", "selber_punkt")),    # Schritt 469: was die
                                  (False, _sb_text("duplikate_frage", "kopien"))])]        # zwei Knöpfe unterscheidet
        wahl = gui_dialoge.dreifach_frage(self.root, _sb_text("duplikate_frage", "kopf"), abschnitte,
                                          _sb_text("duplikate_frage", "selber"), _sb_text("duplikate_frage", "ueber"))
        if wahl is None:
            return
        ft_nacharbeiten.LETZTE_DUPLIKAT_SUCHE = None
        self._ablauf_dup_ueber = not wahl                     # Schritt 468: für „Gewählte Optionen“
        self._dup_sucht = True                                # Schritt 469: „Wird gesucht …“ im Kasten
        if hasattr(self, "ablauf_duplikate_text"):
            self.ablauf_duplikate_text.configure(text=_sb_text("assistent", "dup_sucht"))
        ft.ABBRUCH_ANGEFORDERT = False
        self._starte_aufgabe(lambda: ft_nacharbeiten.suche_duplikate(ordner, ueber_ordner=not wahl,
                                                                      abbruch=lambda: ft.ABBRUCH_ANGEFORDERT),
                             _sb_text("aufgabe", "duplikate"), nach_ende=lambda: self._duplikate_meldung(ordner))
        self.aufgabe_pausierbar = True                         # Schritt 489: Duplikate suchen kennt die Pause
        self._duplikate_stopp_zeigen(True)

    def _duplikate_stopp_zeigen(self, zeigen):
        k = getattr(self, "duplikate_stopp_knopf", None)
        if k is None:
            return
        p = getattr(self, "duplikate_pause_knopf", None)
        if zeigen:
            k.configure(state="normal")
            if p is not None:                                   # Schritt 486: „❚❚ Pause“ links vom Stopp
                p.pack(side="left", padx=(gui_stil.px(8), 0))
                self._pause_knoepfe_zeigen()
            k.pack(side="left", padx=(gui_stil.px(8), 0))
        else:
            k.pack_forget()
            if p is not None:
                p.pack_forget()

    def _duplikate_stoppen(self):
        self.stoppen()
        self.duplikate_stopp_knopf.configure(state="disabled")

    def _duplikate_meldung(self, ordner):
        self._dup_sucht = False
        self._duplikate_stopp_zeigen(False)
        self.uebrig_zeigen()
        e = ft_nacharbeiten.LETZTE_DUPLIKAT_SUCHE
        if not e:
            if hasattr(self, "ablauf_tafeln"):                # abgebrochen: wieder der alte Stand im Kasten
                self.ablauf_aktualisieren()
            return
        if hasattr(self, "ablauf_tafeln"):                    # Schritt 468: Ergebnis in die Checkliste, Schritt bleibt
            self._ablauf_merken("duplikate", {"anzahl": e["dateien"], "ueber": getattr(self, "_ablauf_dup_ueber", True),
                                              "gesucht": e.get("gesucht", 0), "online": e.get("nur_online", 0)},
                                weiter=False, ordner=ordner)
            return                                           # Schritt 476: keine Meldung - das Schild sagt es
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
        # Schritt 468 (Nutzer 19.12.2026: „Ordnerwechsel während eines Laufs - sollte gar nicht möglich sein“):
        # Bilderordner (Feld und „Durchsuchen …“) gesperrt, solange ein Lauf oder eine Aufgabe arbeitet
        for w in getattr(self, "pfad_felder", {}).get("BILD_ORDNER", ()):
            try:
                w.configure(state=("readonly" if isinstance(w, ttk.Entry) else "disabled") if zustand != "normal" else "normal")
            except tk.TclError:
                pass
        self.erkennen_sperren(zustand != "normal")            # Schritt 542
        self._plan_gesperrt = zustand != "normal"
        if not self._plan_gesperrt:
            self._plan_anwenden = None
        self.plan_zustand()                                  # Schritt 408

    def _dateinamen_ordner(self):
        if self.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _sb_text("vorgang_laeuft"))
            return None
        nf = getattr(self, "nacharbeiten_fenster", None)    # Schritt 540: wie beim Taggen (492) - dort wird gerade gelöscht
        if nf is not None and nf.papierkorb_laeuft_melden():
            return None
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(gui_einstellungen.TITEL, _sb_text("ordner_fehlt", ordner=ordner or _sb_text("leer")))
            return None
        if hasattr(self, "berichte_voranstellen"):
            db.BERICHTE_VORANSTELLEN = bool(self.berichte_voranstellen.get())
        if hasattr(self, "videos_einsortieren"):
            # Schritt 467 (Nutzer 18.12.2026): eine Wahl für beide Schritte. Schritt 1 verschiebt Videos nur noch in den
            # eigenen Video-Ordner (Schritt 377); „bei den Fotos“ und „nicht anfassen“ benennen sie nur um - den
            # Zwischenschritt in einen Unterordner „Videos“ (Schritt 102) gibt es nicht mehr, das macht Schritt 2
            # Schritt 468 (Nutzer 19.12.2026: „2 und 3 sind auch ok“): „Dateinamen bereinigen“ benennt Videos nur noch
            # um - auch bei „eigener Video-Ordner“; die Videos-Wahl wirkt nur in „Ordnerstruktur bauen“
            db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL = False, ""
        if hasattr(self, "nach_datum"):
            db.NACH_DATUM_UMBENENNEN = bool(self.nach_datum.get())              # Schritt 141
        if hasattr(self, "videos_einsortieren"):
            wohin = self.videos_einsortieren.get()
            db.EINSORTIEREN_VIDEOS = wohin != "nicht"                           # Umbau-Schritt 4
            # Schritt 378: in den eigenen Video-Ordner nach JJJJ\MM - derselbe Ordner wie in Schritt 1
            db.EINSORTIEREN_VIDEO_ZIEL = self.video_ziel_wert() if wohin == "eigener" else ""
        if hasattr(self, "leere_ordner_loeschen"):
            db.LEERE_ORDNER_LOESCHEN = bool(self.leere_ordner_loeschen.get())     # Schritt 466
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
            self._starte_aufgabe(self._plan_erstellen("struktur", db.erstelle_einsortier_plan, ordner, anwenden=True),
                                 _sb_text("aufgabe", "struktur_plan"),
                                 nach_ende=lambda: self._einsortieren_meldung(ordner, fragen=True))

    def _einsortieren_meldung(self, ordner, fragen):
        plan = SeiteBereinigen._plan_lesen(self, ordner)
        if plan is None:
            return
        leere = db.lies_leere_ordner_plan(ordner)                            # Schritt 466
        if not plan and not leere:
            if not fragen and hasattr(self, "ablauf_plan_texte"):
                # Schritt 471 (Nutzer 19.12.2026): im Assistenten keine Meldung nach „Plan erstellen“ - der Grund steht im
                # Plan-Kasten (dort stand nur „Nichts zu tun.“)
                self._plan_leer_grund = self._nichts_einzusortieren_text(ordner)
                self.plan_zustand()
                return
            if not hasattr(self, "ablauf_plan_texte"):             # Schritt 476: im Assistenten sagt es das Schild
                messagebox.showinfo(gui_einstellungen.TITEL, self._nichts_einzusortieren_text(ordner))
            if fragen:
                self.ablauf_angewendet("struktur", ordner, None, nichts=True)        # Schritt 468
            return
        vorher = db.letztes_log(ordner)
        if not plan:
            text = _sb_text("leere_ordner", "nur", anzahl=len(leere), liste=SeiteBereinigen._leere_liste(leere))
            if not fragen and hasattr(self, "ablauf_plan_texte"):
                return                                    # Schritt 471: der Plan-Kasten sagt es schon
            if not fragen:
                messagebox.showinfo(gui_einstellungen.TITEL, text)
            # Schritt 475 (Nutzer 19.12.2026, Bildschirmfoto der Rückfrage): kein „Nichts einzusortieren – aber …“ und
            # keine Ordner als Fließtext - ein klarer Satz, die Ordner als Liste mit Ordnersymbol
            elif self._bereinigen_frage("struktur_leer", ordner, [
                    ("info", _sb_text("leere_ordner", "frage_nur", anzahl=len(leere), zahl=ft_zahlen.zahl(len(leere))))]
                    + SeiteBereinigen._leere_abschnitte(leere)):                                       # Schritt 467
                self._starte_aufgabe(self._plan_verbraucht(db.los, ordner), _sb_text("aufgabe", "struktur"),
                                     nach_ende=lambda: self.ablauf_angewendet("struktur", ordner, vorher))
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
        # Schritt 544 (Nutzer 30.12.2026: „Ich möchte verhindern, dass unabsichtlich wieder Videodateien verschoben werden“):
        # bei „bei den Fotos“ nannte bisher weder der Plan noch die Rückfrage die Videos - in der Rückfrage jetzt gelb
        innen = sum(1 for p in plan if not db.ist_extern(p) and os.path.splitext(p["Alt"])[1].lower() in db.VIDEO
                    and os.path.basename(os.path.dirname(os.path.normpath(p["Neu"]))) == db.VIDEO_ORDNER)   # nicht: Live-Fotos
        videos_warnung = _sb_text("struktur_videos_innen", anzahl=innen, zahl=z(innen)) if innen else ""
        eigener = self.video_ziel.get().strip() if innen and hasattr(self, "video_ziel") else ""
        if eigener:
            videos_warnung += " " + _sb_text("struktur_videos_nicht_eigener", ziel=eigener)
        text_ohne_leere = text
        if innen:
            text += "\n\n" + _sb_text("struktur_videos_innen", anzahl=innen, zahl=z(innen))
        if leere:                                                             # Schritt 466
            text += _sb_text("leere_ordner", "dazu", anzahl=len(leere), liste=SeiteBereinigen._leere_liste(leere))
        if not fragen and hasattr(self, "ablauf_plan_texte"):
            # Schritt 471: im Assistenten keine Meldung - was der Plan tut, steht im Plan-Kasten (mit den Zielen)
            self._ablauf_plan_vormerken(ordner, "\n".join(t.strip() for t in text.split("\n\n") if t.strip()))
            return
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
        art = "struktur_mit_leeren" if leere else "struktur"                  # Schritt 467: grünes Schild stimmt
        teile = [("info", text_ohne_leere.strip())]
        if leere:                                                             # Schritt 475: Ordner als Liste
            teile += [("info", _sb_text("leere_ordner", "frage_dazu", anzahl=len(leere), zahl=z(len(leere))))]
            teile += SeiteBereinigen._leere_abschnitte(leere)
        if self._bereinigen_frage(art, ordner, teile + [("ansehen", videos_warnung), ("ansehen", hinweis)]):
            self._starte_aufgabe(self._plan_verbraucht(db.los, ordner), _sb_text("aufgabe", "struktur"),
                                 nach_ende=lambda: self.ablauf_angewendet("struktur", ordner, vorher))

    @staticmethod
    def _leere_abschnitte(leere, hoechstens=6):
        """Schritt 475: die obersten der zu löschenden leeren Ordner als Liste mit Ordnersymbol, darunter klein, wie
        viele es noch gibt (alle zeigt „Plan öffnen“)."""
        oben = sorted((r for r in leere if os.path.dirname(r) not in leere), key=str.lower)
        teile = [("ordnerliste", oben[:hoechstens])]
        if len(oben) > hoechstens:
            rest = len(oben) - hoechstens
            teile.append(("klein", _sb_text("leere_ordner", "weitere", anzahl=rest, zahl=ft_zahlen.zahl(rest))))
        return teile

    @staticmethod
    def _leere_liste(leere, hoechstens=6):
        """Schritt 466: die obersten der zu löschenden leeren Ordner, kurz („Party, 2018\\11 …“)."""
        oben = sorted((r for r in leere if os.path.dirname(r) not in leere), key=str.lower)
        return ", ".join(oben[:hoechstens]) + (" …" if len(oben) > hoechstens else "")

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
        if plan is None or hasattr(self, "ablauf_plan_texte"):
            return                                       # Schritt 471: im Assistenten steht es im Plan-Kasten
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
                if not hasattr(self, "ablauf_plan_texte"):         # Schritt 476: im Assistenten sagt es das Schild
                    messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("nichts_umzubenennen"))
                self.ablauf_angewendet("namen", ordner, None, nichts=True)            # Schritt 468
                return
            if self._bereinigen_frage("umbenennen", ordner, [("info", gui_texte.plan_umfang(plan).strip()),
                                                             ("ansehen", gui_texte.gesichter_hinweis_umbenennen(ordner, plan).strip())]):
                vorher = db.letztes_log(ordner)
                self._starte_aufgabe(self._plan_verbraucht(db.los, ordner), _sb_text("aufgabe", "umbenennen"),
                                     nach_ende=lambda: (self._videos_meldung(ordner),
                                                        self.ablauf_angewendet("namen", ordner, vorher)))
        self._starte_aufgabe(self._plan_erstellen("namen", db.erstelle_plan, ordner, anwenden=True), _sb_text("aufgabe", "plan"),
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
            self._starte_aufgabe(self._plan_verbraucht(db.zurueck, ordner), _sb_text("aufgabe", "rueckgaengig"),
                                 nach_ende=lambda: self._ablauf_abgleichen(ordner))       # Schritt 468

    def _ablauf_abgleichen(self, ordner):
        """Schritt 468: zurückgenommener Lauf -> sein Schritt ist im Assistenten wieder offen."""
        try:
            db.assistent_abgleichen(ordner)
        except OSError:
            pass
        self.ablauf_laden()

    def dateinamen_plan_oeffnen(self):
        ordner = self._ordner()
        pfad = db.plan_datei(ordner) if ordner and os.path.isdir(ordner) else None
        # Schritt 471 (Nutzer 19.12.2026: „Umbenennungsplan ist leer, aber Plan öffnen ist aktiv. Es sollten die zu
        # löschenden Ordner aufgelistet sein“): beim Struktur-Plan auch die Liste der leeren Ordner öffnen - ist der
        # Plan selbst leer, nur sie
        stand = getattr(self, "_plan_stand", None)
        struktur = (stand[0] if stand else getattr(self, "ablauf_schritt", None)) == "struktur"
        leer_pfad = db.leere_ordner_plan_datei(ordner) if pfad and struktur else None
        if leer_pfad and os.path.isfile(leer_pfad) and db.lies_leere_ordner_plan(ordner):
            try:
                ohne_dateien = not db.lies(pfad)
            except Exception:
                ohne_dateien = True
            if not ohne_dateien:
                gui_system.oeffne(pfad)
            gui_system.oeffne(leer_pfad)
        elif pfad and os.path.isfile(pfad):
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
        self._pruefung_bleibt = True                    # Schritt 531: nur gesucht - „Ordner prüfen“ gilt weiter
        self._starte_aufgabe(planen, _sb_text("aufgabe", "berichte_plan"), nach_ende=fragen)

    def tags_schreiben_bereit(self, eltern=None):
        """Schritt 530: Einstellungen übernehmen wie der Tag-Editor, ExifTool und Sicherungsordner da? Sonst Meldung + False."""
        werte = self.werte()
        fehler = gui_einstellungen.uebernehme_einstellungen(werte, pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
        if not fehler:
            pfad, info = gui_system.finde_exiftool(gui_einstellungen.einlesen("EXIFTOOL_ORDNER", "pfad",
                                                                              werte.get("EXIFTOOL_ORDNER", "")))
            fehler = [] if pfad else [info]
        if not fehler and not (E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER):
            fehler = [_sb_text("fragen", "tags", "ohne_sicherung")]
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, ft_sprache.text("nacharbeiten", "fenster", "neu_taggen", "nicht_bereit")
                                 + "\n\n- " + "\n- ".join(fehler), parent=eltern or self.root)
        return not fehler

    def alle_tags_loeschen(self):
        """Schritt 532: Tags und Beschreibung aus allen Fotos des Bilderordners entfernen - erst zählen, dann fragen, dann mit
        Lauf-Sicherung (ft_tageditor.editor_tags_leeren). GPS, Ort, Datum, Alben, Personen und Haustiere bleiben."""
        ordner = self._dateinamen_ordner()
        if not ordner or not self.tags_schreiben_bereit():
            return
        import ft_tageditor
        ft.ABBRUCH_ANGEFORDERT, ergebnis, letzte = False, {}, [0.0]
        stopp = self._pruefung_abbruch_oder_warten          # wartet in der Pause zwischen zwei Fotos

        def stand(nr, gesamt, balken=True):
            if nr == gesamt or time.time() - letzte[0] > 0.5:
                letzte[0] = time.time()
                ft_ausgabe.zeile(_sb_text("fragen", "tags", "stand", nr=ft_zahlen.zahl(nr), gesamt=ft_zahlen.zahl(gesamt)),
                                 art="aufgabe", was="tags", teil="lesen", **(dict(nr=nr, gesamt=gesamt) if balken else {}))

        def suchen():
            try:
                mit, alle, online = ft_tageditor.tags_vorhanden(ordner, stopp, stand)
            except ft_exiftool.ExifToolAbgebrochen:
                ergebnis["gestoppt"] = True
                ft_ausgabe.zeile(_sb_text("fragen", "tags", "gestoppt"), stufe="warnung")
                return
            groesse = 0
            for p in mit:
                try:
                    groesse += os.path.getsize(p)
                except OSError:
                    pass
            ergebnis.update(pfade=sorted(mit), alle=alle, online=online, groesse=groesse,
                            frei=ft_sicherung.freier_platz(E.SICHERUNG_ORDNER))

        def fragen():
            if ergebnis.get("gestoppt") or ft.ABBRUCH_ANGEFORDERT:      # auch, wenn die Suche im selben Moment fertig wurde
                return
            if "pfade" not in ergebnis:
                messagebox.showerror(gui_einstellungen.TITEL, _sb_text("fragen", "tags", "lesefehler"))
                return
            pfade = ergebnis["pfade"]
            online = _sb_text("fragen", "tags", "online", anzahl=ergebnis["online"]) if ergebnis["online"] else ""
            if not pfade:
                messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("fragen", "tags", "keine") + (" " + online if online else ""))
                return
            eng = ergebnis["frei"] is not None and ergebnis["frei"] < ergebnis["groesse"] + ft_sicherung.PLATZ_RESERVE
            platz = dict(groesse=foto_backups.groesse_text(ergebnis["groesse"]),
                         frei=foto_backups.groesse_text(ergebnis["frei"] or 0))
            teile = [("ordner", (_sb_text("fragen", "ordner", ordner=gui_texte.kurzer_pfad(ordner)), ordner)),
                     ("fehler", _sb_text("fragen", "tags", "folge")),
                     ("punkte", [(True, _sb_text("fragen", "tags", t)) for t in ("bleibt", "neu", "rueckgaengig")])]
            teile.append(("ansehen", _sb_text("fragen", "tags", "platz_eng", **platz)) if eng else
                         ("klein", _sb_text("fragen", "tags", "platz", **platz)))
            if online:
                teile.append(("klein", online))
            if not gui_dialoge.rueckfrage(self.root, _sb_text("fragen", "tags", "kopf", anzahl=len(pfade),
                                                              gesamt=ft_zahlen.zahl(ergebnis["alle"])), teile,
                                          _sb_text("fragen", "tags", "knopf"), farbe=gui_system.WARN_ROT, symbol="warning", fokus=1, gefahr=True):
                return
            erg = {}

            def leeren():
                # Schritt 540: das kurze Einlesen vorher nur als Text - der Balken füllt sich einmal, beim Schreiben
                erg["ok"], erg["fehler"] = ft_tageditor.editor_tags_leeren(ordner, pfade, abbruch=stopp,
                                                                           gelesen=lambda nr, g: stand(nr, g, balken=False))
                gui_texte.melde_schreib_ergebnis(_sb_text("aufgabe", "tags"), erg["ok"], erg["fehler"])

            def danach():
                self.uebrig_zeigen()
                if "ok" not in erg or erg["fehler"] or erg["ok"] < len(pfade):
                    messagebox.showwarning(gui_einstellungen.TITEL, _sb_text("fragen", "tags", "teilweise", anzahl=erg.get("ok", 0),
                                                                             gesamt=ft_zahlen.zahl(len(pfade))))
                else:
                    messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("fragen", "tags", "fertig", anzahl=erg["ok"]))
            ft.ABBRUCH_ANGEFORDERT = False
            self._starte_aufgabe(leeren, _sb_text("aufgabe", "tags"), nach_ende=danach)
            self.aufgabe_mit_stopp()
        self._pruefung_bleibt = True                    # nur gelesen - „Ordner prüfen“ gilt weiter
        self._starte_aufgabe(suchen, _sb_text("aufgabe", "tags_suche"), nach_ende=fragen)
        self.aufgabe_mit_stopp()

    def fotiqueta_dateien_loeschen(self):
        """Schritt 531: alles, was Fotiqueta im Bilderordner angelegt hat, in den Papierkorb - erst suchen, dann fragen."""
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        ergebnis, sicherung = {}, self.vars["SICHERUNG_ORDNER"].get().strip()      # Tk nur im Hauptthread lesen

        def suchen():
            liste = db.fotiqueta_dateien(ordner, [sicherung])
            for z in liste:
                print("  " + os.path.relpath(os.path.join(z["Ordner"], z["Datei"]), ordner))
            ergebnis["liste"] = liste

        def fragen():
            liste = ergebnis.get("liste")
            if liste is None:
                messagebox.showerror(gui_einstellungen.TITEL, _sb_text("plan_gescheitert"))
                return
            if not liste:
                messagebox.showinfo(gui_einstellungen.TITEL, _sb_text("fragen", "fotiqueta", "keine"))
                return
            je_art = {a: sum(z["Grund"] == a for z in liste) for a in db.FOTIQUETA_DATEIEN}
            teile = [("ordner", (_sb_text("fragen", "ordner", ordner=gui_texte.kurzer_pfad(ordner)), ordner)),
                     ("aenderungen", [(ft_zahlen.zahl(n), _sb_text("fragen", "fotiqueta", "arten", a))
                                      for a, n in je_art.items() if n])]
            teile += [("fehler", _sb_text("fragen", "fotiqueta", "folge_" + a)) for a in ("ki", "angaben") if je_art[a]]
            teile += [("ok", _sb_text("fragen", "fotiqueta", "sicher")), ("klein", _sb_text("fragen", "fotiqueta", "bleibt"))]
            if not gui_dialoge.rueckfrage(self.root, _sb_text("fragen", "fotiqueta", "kopf", anzahl=len(liste)), teile,
                                          _sb_text("fragen", "fotiqueta", "knopf"), farbe=gui_system.WARN_ROT,
                                          symbol="warning", fokus=1, gefahr=True):
                return

            def danach():
                ft_ordnerangaben.ordner_angaben_cache_leeren()
                self.uebrig_zeigen()                             # Zahlen links und Alben neu
            ft.ABBRUCH_ANGEFORDERT = False
            self._starte_aufgabe(lambda: db.berichte_aufraeumen(ordner, liste, abbruch=self._pruefung_abbruch_oder_warten),
                                 _sb_text("aufgabe", "fotiqueta"), nach_ende=danach)
            self.aufgabe_mit_stopp()
        self._pruefung_bleibt = True                    # nur gesucht - „Ordner prüfen“ gilt weiter
        self._starte_aufgabe(suchen, _sb_text("aufgabe", "fotiqueta_suche"), nach_ende=fragen)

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
