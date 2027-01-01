"""Fotiqueta: Fenster „Gesichter“.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import ast
import collections
import hashlib
import os
import queue
import threading
import time
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_gesichter                    # Gesichtserkennung (Schritt 71): Fenster „Gesichter“, Reiter „Gesichter“
import ft_sprache                      # Schritt 215: Anzeigetexte aus sprachen\<kürzel>\gesichter.json
import numpy as np
try:
    from PIL import Image, ImageTk, ImageOps   # Fenster „Gesichter“ (Ausschnitte, Vorschau), Tag-Editor (Drehung)
except ImportError:                    # pragma: no cover
    Image = ImageTk = ImageOps = None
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
import gui_stil


def kurzname(name, laenge=16):
    """Name für Kacheln: „Anna Muster“ -> „Anna M.“ (Klammerzusätze zählen nicht). Schritt 554: ein „✓ “ davor und ein „?“
    dahinter bleiben stehen (aus „✓ Anna Muster“ wurde „✓ M.“)."""
    if len(name) <= laenge:
        return name
    vor, nach = "✓ " if name.startswith("✓ ") else "", "?" if name.endswith("?") else ""
    kern, laenge = name[len(vor):len(name) - len(nach)], laenge - len(vor) - len(nach)
    teile = [t for t in kern.split() if not t.startswith("(")] or kern.split()
    k = f"{teile[0]} {teile[-1][0]}." if len(teile) > 1 else kern
    return vor + (k if len(k) <= laenge else k[:laenge - 1] + "…") + nach


def _gf_text(*pfad, **werte):
    """Schritt 215 (Regel 8): gemeinsame Texte der Fenster „Gesichter/Tiere zuordnen“."""
    return ft_sprache.text("gesichter", *pfad, **werte)


def gesichter_texte(art):
    """Texte EINER Art („personen“ bzw. „tiere“) als Wörterbuch T - Schlüssel aus der deutschen Datei, Text in der
    gewählten Sprache (fehlt er: Deutsch). Einzahl/Mehrzahl-Einträge bleiben draußen (über art_text)."""
    de = ft_sprache.eintrag("gesichter", art, sprache=ft_sprache.RUECKFALL) or {}
    return {k: ft_sprache.text("gesichter", art, k) for k, v in de.items() if isinstance(v, str)}


def taste_text(text, taste):
    """„Bestätigen   [Enter]“ - die Taste steht getrennt (Regel 8: feste Buchstaben, Beschriftung übersetzt)."""
    return f"{text}   [{taste}]"


def personenbild_pfad(name):
    return os.path.join(ft_gesichter.daten_ordner(), "personen_bilder",
                        hashlib.sha1(name.encode("utf-8")).hexdigest()[:16] + ".jpg")


class GesichterFenster:
    """Fenster „Gesichter“ (Schritt 71; Vorlage: Prototyp gesichter_fenster_prototyp.py, vom Nutzer erprobt).
    Links Gruppen (Vorschläge je Person, Unbekannte, Prüfen/Vorhanden, Später, Bestätigt, Ignoriert, Kein Gesicht),
    Mitte die Gesichter der Gruppe, rechts Vorschau mit allen Namen, Aktionen, Rückgängig und „In Fotos schreiben“.
    Nach jeder Entscheidung werden die Vorschläge neu berechnet; die offene Gruppe bleibt stehen („neu“-Markierung)."""
    VH = 290
    GROESSEN = ((_gf_text("groessen", "klein"), 120), (_gf_text("groessen", "mittel"), 160), (_gf_text("groessen", "gross"), 220))   # Schritt 551: je eine Stufe größer
    # Designregel 9 (Nutzer 30.11.2026): Farbsinn aus gui_stil (vorher eigene Grün-/Orange-/Grautöne); Schritt 457: gelb statt Orange
    BLAU, AKTIV, GRUEN, WARNFARBE, GRAU = (gui_stil.AKZENT_DUNKEL, "#1e88e5", gui_stil.GRUEN, gui_stil.WARN,
                                        gui_stil.GRAU)
    # Schritt 550 (Nutzer 30.12.2026: „Die Farben sind gut zu erkennen, aber auch heftig … Kräftige, färbige Schrift und einen Rahmen
    # um das Bild“, Variante B): (Farbe, Schrift, Rahmenbreite) je Typ - „sicher“ ohne Rahmen, damit nur auffällt, was zu tun ist.
    # Schritt 551: die Farbe trägt auch das Schild mit der Ähnlichkeit links oben im Bild
    TYPEN = {"sicher": ("#1b7f3f", "#14692f", 0), "pruefen": ("#e6a700", "#8a5800", 3), "unbekannt": ("#667085", "#5a6478", 3),
             "bestaetigt": (gui_stil.GRUEN, gui_stil.GRUEN, 3), "anders": (gui_stil.ROT, "#b71c1c", 5)}
    KACHEL_UNTEN = 66                                          # Platz unter der Bildkante: Rand, zwei Textzeilen, Abstand
    # Schritt 188: alles, was das Tier-Fenster (gui_tiere.TiereFenster) anders macht, steht hier an EINER Stelle
    SEITE = "gesichter"
    # Schritt 215: alle Texte je Art aus sprachen\<kürzel>\gesichter.json („personen“) - Tier-Fenster: „tiere“
    ART = "personen"
    T = gesichter_texte("personen")

    def vorschlaege_klasse(self):
        return ft_gesichter.Vorschlaege

    def bild_pfad(self, name):
        return personenbild_pfad(name)

    def art_text(self, *pfad, **werte):
        """Text der eigenen Art (personen/tiere), z. B. mit Einzahl/Mehrzahl."""
        return ft_sprache.text("gesichter", getattr(self, "ART", "personen"), *pfad, **werte)

    def groesse_text(self, g):
        return self.art_text("groesse", px=ft_zahlen.zahl(round(g["breite"])))

    def namen_schreiben(self, od, vs):
        return ft_gesichter.schreibe_namen(od, vs)

    def aufgabe(self, funktion, titel, nach_ende=None):
        # Schritt 547: das Schreiben der Namen lässt sich anhalten und zeigt die Restzeit (wie Suchen und Lernen)
        self.app._gesichter_aufgabe(funktion, titel, nach_ende=nach_ende, pause=True)
        self.app.aufgabe_restzeit = True

    def seite_auffrischen(self):
        self.app.gesichter_status_zeigen(erzwingen=True)

    def __init__(self, app, od):
        self.app, self.od = app, od
        self.vs = self.vorschlaege_klasse()(od)
        self.fenster = top = tk.Toplevel(app.root)
        top.title(f"{self.T['titel']} – {os.path.basename(od.ordner)}")
        # Startgröße mit der Bildschirmskalierung (feste 1380 x 860 Pixel waren bei 150 % zu klein)
        # im Arbeitsbereich mittig (nicht hinter der Taskleiste - Nutzer 27.11.2026)
        gui_dialoge.ueber_hauptfenster(top, app.root, gui_stil.px(1380), gui_stil.px(860))   # Schritt 309
        top.protocol("WM_DELETE_WINDOW", self.schliessen)          # Schritt 88: Rückfrage bei offenen Namen
        top.bind("<Destroy>", self._bei_zerstoeren, add="+")
        st = ttk.Style(top)
        gui_stil.karten_stil(top)                                  # Schritt 154: Design des Programms
        st.configure("Titel.TLabel", foreground=gui_stil.AKZENT_DUNKEL, font=("Segoe UI", 10, "bold"))
        st.configure("Haupt.TButton", font=("Segoe UI", 10, "bold"))
        st.configure("Gesichter.Treeview", rowheight=int(top.winfo_fpixels("0.32i")), font=("Segoe UI", 9))
        self.gruppe, self.ansicht, self.vorher = None, [], {}
        self.markiert, self.aktiv, self.anker = set(), None, None
        self.bilder, self.pbilder, self.kachel_pos = {}, {}, {}
        self.vorschau_cache = (None, None)
        self.gross, self.zug, self.spalten = None, None, 1
        self.kgr = tk.IntVar(value=160)
        self._gross_liste, self._gross_fertig, self._gross_faden, self._gross_ohne = [], queue.Queue(), None, set()     # Schritt 551
        self.baue()
        self.liste_fuellen()
        erste = next((s for s, t, ks in self.gruppen_liste if ks), None)
        if erste:
            self.oeffne_gruppe(erste)

    # ---------- Aufbau
    def baue(self):
        top = self.fenster
        S = gui_stil
        # Kopf wie im Hauptfenster: Logo + „Gesichter zuordnen“ (Nutzer 27.11.2026, alle drei Fenster einheitlich)
        self.kopf, mitte_kopf, kopf = S.fenster_kopf(top, self.T["titel"], gui_system.symbol_pfad())
        self.l_offen = tk.Label(mitte_kopf, text="", font=(S.SCHRIFT, 10), fg=S.TEXT, bg=S.KARTE)
        self.l_offen.pack(side="left")
        # Schritt 119: sichtbarer Weg hinaus (vorher nur das Fensterkreuz) - fragt wie das Kreuz bei offenen Namen nach
        b = ttk.Button(kopf, text=_gf_text("schliessen", "text"), command=self.schliessen)
        b.pack(side="right", padx=(6, 0))
        gui_dialoge.Hinweis(b, _gf_text("schliessen", "hinweis"))
        self.b_schliessen = b                                      # für Tests
        b = ttk.Button(kopf, text=_gf_text("einstellungen"), command=self.einstellungen)
        b.pack(side="right")
        gui_dialoge.Hinweis(b, self.T["einst_tip"])
        b = ttk.Button(kopf, text=_gf_text("neu_einlesen"), command=self.neu_laden)
        b.pack(side="right", padx=6)
        gui_dialoge.Hinweis(b, self.T["neu_einlesen_tip"])

        # Schritt 546: vor den drei Karten gepackt - sonst verdrängte langer Text diese Zeile, und die Knöpfe rutschten mit
        self.l_datenschutz = tk.Label(top, text=self.T["datenschutz"], font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.BG, padx=S.px(12), pady=S.px(4))
        self.l_datenschutz.pack(side="bottom", anchor="w")
        pw = ttk.PanedWindow(top, orient="horizontal")
        pw.pack(fill="both", expand=True, padx=S.px(10), pady=(S.px(10), S.px(4)))
        links, mitte, rechts = S.karte_bereich(pw), S.karte_bereich(pw), S.karte_bereich(pw)
        pw.add(links, weight=0); pw.add(mitte, weight=1); pw.add(rechts, weight=0)

        ttk.Label(links, text=_gf_text("gruppen_titel"), style="Titel.TLabel").pack(anchor="w")
        self.baum = ttk.Treeview(links, show="tree", selectmode="browse", height=24, style="Gesichter.Treeview")
        self.baum.column("#0", width=int(top.winfo_fpixels("2.8i")))
        self.baum.pack(fill="both", expand=True, pady=(4, 0))
        self.baum.bind("<<TreeviewSelect>>", self.baum_gewaehlt)
        self.baum.tag_configure("kopf", foreground=self.BLAU, font=("Segoe UI", 9, "bold"))
        self.baum.tag_configure("grau", foreground=gui_stil.HELLGRAU)
        self.baum.tag_configure("pruefen", foreground=gui_stil.ROT)

        k = ttk.Frame(mitte); k.pack(fill="x")
        # Schritt 553: Bildgröße rechts in der Titelzeile - die Knopfreihe bekam „Sichere markieren“ dazu
        for text, wert in reversed(self.GROESSEN):
            ttk.Radiobutton(k, text=text, value=wert, variable=self.kgr,
                            command=lambda: (self.zeichne_kacheln(), self.cv.focus_set())).pack(side="right")
        ttk.Label(k, text=_gf_text("bildgroesse"), foreground=gui_stil.GRAU).pack(side="right", padx=(10, 2))
        self.l_pbild = ttk.Label(k); self.l_pbild.pack(side="left", padx=(0, 6))
        self.l_gruppe = ttk.Label(k, text="", style="Titel.TLabel"); self.l_gruppe.pack(side="left")
        k2 = ttk.Frame(mitte); k2.pack(fill="x", pady=(4, 0))
        # Schritt 563 (Nutzer): zuerst „Sichere markieren“, dann „Alle markieren“; feste Breite, damit die Knöpfe daneben nicht
        # wandern, wenn sich die Zahl ändert. Der Platz dafür kommt von „[Strg+A]“ - das steht jetzt im Hinweis des Knopfs
        text = _gf_text("sichere_markieren", "text")
        schrift = tkfont.Font(root=k2, font=ttk.Style(k2).lookup("TButton", "font") or "TkDefaultFont")
        breite = -(-schrift.measure(text + " (999)") // max(1, schrift.measure("0")))           # aufgerundet, in Ziffernbreiten
        self.b_sichere = ttk.Button(k2, text=text, width=-breite, command=self.sichere_markieren)
        self.b_sichere.pack(side="left", padx=(0, 6))
        alle = ttk.Button(k2, text=_gf_text("alle_markieren"), command=self.alle_markieren)
        alle.pack(side="left")
        gui_dialoge.Hinweis(alle, taste_text(_gf_text("alle_markieren"), _gf_text("tasten", "strg_a")))
        gui_dialoge.Hinweis(self.b_sichere, _gf_text("sichere_markieren", "tip"))
        ttk.Button(k2, text=_gf_text("auswahl_aufheben"), command=self.auswahl_aufheben).pack(side="left", padx=6)
        self.b_pbild = ttk.Button(k2, text=_gf_text("als_bild", bild=self.T["bild"]), command=self.bild_vom_aktiven)
        self.b_pbild.pack(side="left")
        self.t_pbild = gui_dialoge.Hinweis(self.b_pbild, _gf_text("bild_tip", einer=self.T["einer"], bild=self.T["bild"]))
        k3 = ttk.Frame(mitte); k3.pack(fill="x", pady=(4, 0))
        self.l_info = ttk.Label(k3, text="", foreground=gui_stil.GRAU); self.l_info.pack(side="left")
        # Schritt 548: Gesichter der offenen Gruppe, deren Vorschlag inzwischen anders heißt - Klick springt zum nächsten
        self.l_andere = tk.Label(k3, text="", font=(S.SCHRIFT, 9, "underline"), fg=S.AKZENT, bg=S.KARTE, cursor="hand2")
        self.l_andere.pack(side="left", padx=(S.px(8), 0))
        self.l_andere.bind("<Button-1>", lambda e: self.zum_anderen_namen())
        gui_dialoge.Hinweis(self.l_andere, _gf_text("andere_namen", "tip"))
        self.b_alle_ign = ttk.Button(k3, text=_gf_text("alle_ign"),
                                     command=self.alle_unbekannten_ignorieren)
        gui_dialoge.Hinweis(self.b_alle_ign, self.T["alle_ign_tip"])
        rahmen = ttk.Frame(mitte); rahmen.pack(fill="both", expand=True, pady=(4, 0))
        self.cv = tk.Canvas(rahmen, bg="white", highlightthickness=0)
        sb = ttk.Scrollbar(rahmen, orient="vertical", command=self.cv.yview, style="Duenn.Vertical.TScrollbar")
        # Schritt 505: beim Rollen die Bilder um den sichtbaren Teil laden und weit entfernte freigeben
        self.cv.configure(yscrollcommand=lambda a, b: (sb.set(a, b), self.gesichter_vorschau_spaeter()))
        sb.pack(side="right", fill="y"); self.cv.pack(side="left", fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: self.zeichne_kacheln())
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(gui_stil.rad_schritte(e), "units"))
        self.cv.bind("<ButtonPress-1>", self.maus_runter)
        self.cv.bind("<B1-Motion>", self.maus_zieht)
        self.cv.bind("<ButtonRelease-1>", self.maus_hoch)
        self.cv.bind("<Double-Button-1>", lambda e: self.grossansicht())
        self.cv.bind("<Button-3>", self.rechtsklick)
        self.l_hinweis = ttk.Label(mitte, foreground=gui_stil.GRAU, text="")
        self.l_hinweis.pack(anchor="w", pady=(4, 0))

        unten = ttk.Frame(rechts); unten.pack(side="bottom", fill="x")
        self.b_schreiben = tk.Button(unten, text=_gf_text("schreiben"), font=("Segoe UI", 11, "bold"), relief="flat",
                                     bd=0, command=self.schreiben, pady=7)
        self.b_schreiben.pack(side="bottom", fill="x")
        gui_dialoge.Hinweis(self.b_schreiben, self.T["schreiben_tip"])
        ttk.Separator(unten).pack(side="bottom", fill="x", pady=6)
        self.b_zurueck = ttk.Button(unten, text=_gf_text("rueckgaengig"), command=self.rueckgaengig)
        self.b_zurueck.pack(side="bottom", fill="x")
        # Schritt 546 (Nutzer 30.12.2026: „Die Buttons rechts springen – je nach Textlänge …“): Knöpfe unten verankert, der Text unter
        # dem Foto nutzt den freien Platz darüber; vor dem Foto gepackt - in einem niedrigen Fenster weicht der Text, kein Knopf
        block = ttk.Frame(rechts); block.pack(side="bottom", fill="x", pady=(0, 14))
        self.vorschau = tk.Canvas(rechts, width=440, height=self.VH, bg=S.BG, highlightthickness=0, cursor="hand2")
        self.vorschau.pack()
        self.vorschau.bind("<Button-1>", lambda e: self.grossansicht())
        gui_dialoge.Hinweis(self.vorschau, self.T["vorschau_tip"])
        self.l_foto = ttk.Label(rechts, text="", foreground=gui_stil.GRAU, wraplength=440, justify="left")
        self.l_foto.pack(fill="x", pady=(4, 2))
        self.l_vorschlag = ttk.Label(rechts, text="", wraplength=440, justify="left")
        self.l_vorschlag.pack(fill="x", pady=(0, 6))               # Schritt 579: ganze Spalte - sonst fehlte kurz das Zeilenende
        self.knoepfe = {}
        # Schritt 215: Beschriftungen aus der Sprachdatei, die Tasten bleiben feste Buchstaben (Regel 8)
        for schl, text, taste, tip, stil in (
                ("ok", _gf_text("knoepfe", "ok", "text"), _gf_text("tasten", "enter"), "", "Haupt.TButton"),
                ("anders", _gf_text("knoepfe", "anders", "text"), "N", _gf_text("knoepfe", "anders", "tip"), "TButton"),
                ("neu", _gf_text("knoepfe", "neu", "text"), _gf_text("tasten", "strg_n"), self.T["neu_tip"], "TButton"),
                ("behalten", self.T["behalten"], "B", _gf_text("knoepfe", "behalten", "tip"), "TButton"),
                ("spaeter", _gf_text("knoepfe", "spaeter", "text"), "S", _gf_text("knoepfe", "spaeter", "tip"), "TButton"),
                ("ignoriert", _gf_text("knoepfe", "ignoriert", "text"), "I", self.T["ignor_tip"], "TButton"),
                ("kein", self.T["kein"], "K", self.T["kein_tip"], "TButton"),
                ("offen", _gf_text("knoepfe", "offen", "text"), "O", self.T["offen_tip"], "TButton")):
            b = ttk.Button(block, text=text, style=stil, command=lambda s=schl: self.aktion(s))
            b.pack(fill="x", pady=2, ipady=4 if schl == "ok" else 0)
            self.knoepfe[schl] = (b, text, taste, gui_dialoge.Hinweis(b, tip))
        ttk.Label(block, text=_gf_text("mehrere_tip"),
                  foreground=gui_stil.GRAU, wraplength=440).pack(anchor="w", pady=(6, 0))
        # Schritt 558: Umbruch nach dem wirklichen Platz - die Spalte ist oft etwas schmaler als 440, das Zeilenende fehlte dann
        self.vorschau.bind("<Configure>", lambda e: self.umbruch_rechts(e.width), add="+")
        self.tasten_binden(top)

    def umbruch_rechts(self, breite):
        for label in (self.l_foto, self.l_vorschlag):
            label.configure(wraplength=max(200, breite - 4))

    def tasten_binden(self, w):
        for taste, fn in (("<Return>", lambda: self.aktion("ok")), ("n", lambda: self.aktion("anders")),
                          ("<Control-n>", lambda: self.aktion("neu")), ("s", lambda: self.aktion("spaeter")),
                          ("i", lambda: self.aktion("ignoriert")), ("k", lambda: self.aktion("kein")),
                          ("o", lambda: self.aktion("offen")), ("b", lambda: self.aktion("behalten")),
                          ("<space>", self.markiere_aktiv), ("<Control-a>", self.alle_markieren),
                          ("<Control-z>", self.rueckgaengig),
                          ("<Left>", lambda: self.bewege(-1)), ("<Right>", lambda: self.bewege(1)),
                          ("<Up>", lambda: self.bewege(-self.spalten)), ("<Down>", lambda: self.bewege(self.spalten))):
            w.bind(taste, lambda e, f=fn: self.taste(e, f))
        # Schritt 175: Esc im Fenster selbst wie „Schließen“ (Rückfrage bei offenen Namen, Hauptfenster nach vorne);
        # in der Großansicht schließt Esc nur diese
        w.bind("<Escape>", lambda e: self.schliessen() if w is self.fenster else w.destroy())

    def taste(self, e, fn):
        if isinstance(e.widget, (tk.Entry, ttk.Entry)):
            return
        if e.widget.winfo_toplevel() not in (self.fenster, self.gross):
            return
        if isinstance(e.widget, ttk.Treeview) and e.keysym in ("Up", "Down"):
            return
        fn()
        return "break"

    # ---------- Daten
    def neu_laden(self, od=None):
        """Einstellungen übernehmen, Daten neu lesen (z. B. nach dem Schreiben) und alles neu berechnen.
        Schritt 199 (Code-Prüfung): od = Daten eines ANDEREN Bilderordners - vorher zeigte ein offenes Fenster nach dem
        Wechsel des Bilderordners weiter den alten Ordner."""
        fehler = gui_einstellungen.uebernehme_einstellungen(self.app.werte())
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, _gf_text("korrigieren", liste="\n- ".join(fehler)), parent=self.fenster)
            return
        if od is not None and os.path.normcase(od.ordner) != os.path.normcase(self.od.ordner):
            self.od = od
            self.gruppe, self.markiert, self.aktiv, self.anker = None, set(), None, None
            self.fenster.title(f"{self.T['titel']} – {os.path.basename(od.ordner)}")
        else:
            self.od.lade()
        # Schritt 199 (Code-Prüfung): Kachelbilder sind nach der POSITION gemerkt - nach einer Neusuche verschieben sich
        # die Positionen, ohne Leeren zeigten Kacheln das Bild eines anderen Funds neben dem neuen Vorschlag
        self.bilder = {}
        self.vorschau_cache = (None, None)
        self.vs = self.vorschlaege_klasse()(self.od)
        g = self.gruppe
        self.liste_fuellen()
        if not any(s == g for s, t, ks in self.gruppen_liste):
            g = next((s for s, t, ks in self.gruppen_liste if ks), None)
        if g:
            self.oeffne_gruppe(g)

    def einstellungen(self):
        """Schritt 169: zeigt die Seite „Gesichter“ (Anzeige & Vorschläge) - vorher Reiter der alten Oberfläche, seit
        Schritt 151 ohne Wirkung (AttributeError)."""
        self.app.zeige_seite(getattr(self, "SEITE", "gesichter"))
        self.app.root.deiconify()
        self.app.root.lift()

    # ---------- Gruppenliste
    def liste_fuellen(self):
        vs = self.vs
        self.gruppen_liste = vs.gruppen()
        # Schritt 199 (Code-Prüfung): zugeklappte Abschnitte bleiben zu - die Liste wird nach jeder Entscheidung neu
        # aufgebaut, vorher klappte z. B. „Schon … benannt“ (80+ Personen) jedes Mal wieder auf
        zu = {i for i in self.baum.get_children() if not self.baum.item(i, "open")}
        self.baum.delete(*self.baum.get_children())
        abschnitt = None
        for schl, titel, ks in self.gruppen_liste:
            neu = {"v": _gf_text("abschnitte", "v"), "u": _gf_text("abschnitte", "u"), "e": _gf_text("abschnitte", "u"),
                   "pruefen": self.T["benannt_abschnitt"],
                   "vorhanden": self.T["benannt_abschnitt"]}.get(schl[0], _gf_text("abschnitte", "erledigt"))
            if neu != abschnitt:
                abschnitt = neu
                self.baum.insert("", "end", iid=f"#{neu}", text=neu, tags=("kopf",), open=f"#{neu}" not in zu)
            tags = ("grau",) if schl[0] in ("ignoriert", "kein") else \
                (("pruefen",) if schl[0] == "pruefen" and ks else ())
            # Schritt 190: auch die vorhandenen Namen (je Name eine Gruppe) mit Personen-/Tierbild
            bild = self.personenbild(titel, 22) if schl[0] in ("v", "vorhanden") else None
            self.baum.insert(f"#{neu}", "end", iid=repr(schl), text=f" {titel}  ({ft_zahlen.zahl(len(ks))})",
                             tags=tags, **({"image": bild} if bild else {}))
        if self.gruppe and self.baum.exists(repr(self.gruppe)):
            self.baum.selection_set(repr(self.gruppe))
        n, f = vs.offen_zahl()
        # Schritt 199: Einzahl („Offen: 1 Tier in 1 Foto“ statt „1 Tiere in 1 Fotos“)
        self.l_offen.configure(text=_gf_text("offen_zeile", was=self.art_text("offen", anzahl=n),
                                             fotos=_gf_text("anzahl_fotos", anzahl=f)) if n
                               else _gf_text("fertig", viele=self.T["viele"]))
        z = len(vs.zu_schreiben())
        self.b_schreiben.configure(text=_gf_text("schreiben_n", anzahl=ft_zahlen.zahl(z)),
                                   bg=gui_stil.GRUEN if z else "#e9edf3", fg="white" if z else gui_stil.HELLGRAU,
                                   activebackground="#14532d" if z else "#e9edf3",
                                   activeforeground="white" if z else gui_stil.HELLGRAU)
        if self.od.rueck:
            self.b_zurueck.configure(text=self.passender_text(self.b_zurueck, [_gf_text(
                "rueckgaengig_text", text=self.vs.rueck_text(self.od.rueck[-1]))], _gf_text("tasten", "strg_z")))
            self.b_zurueck.state(["!disabled"])
        else:
            self.b_zurueck.configure(text=taste_text(_gf_text("rueckgaengig"), _gf_text("tasten", "strg_z")))
            self.b_zurueck.state(["disabled"])

    def baum_gewaehlt(self, _):
        sel = self.baum.selection()
        if not sel or sel[0].startswith("#"):
            return
        schl = ast.literal_eval(sel[0])
        if schl != self.gruppe:
            self.oeffne_gruppe(schl)

    def oeffne_gruppe(self, schl, aktiv=None):
        self.gruppe = schl
        eintrag = next((g for g in self.gruppen_liste if g[0] == schl), None)
        self.ansicht = list(eintrag[2]) if eintrag else []
        self.vorher = {k: (str(self.vs.p1[k]), self.vs.stufe(k)) for k in self.ansicht}
        self.markiert = set()
        self.aktiv = aktiv if aktiv in self.ansicht else (self.ansicht[0] if self.ansicht else None)
        self.anker = self.aktiv
        if self.baum.exists(repr(schl)):
            self.baum.selection_set(repr(schl)); self.baum.see(repr(schl))
        self.cv.yview_moveto(0)
        self.zeichne_kacheln(); self.zeige_aktiv()
        self.cv.focus_set()

    # ---------- Personenbilder
    def personenbild(self, name, groesse=48):
        schl = (name, groesse)
        if schl not in self.pbilder:
            pfad = self.bild_pfad(name)
            if not os.path.exists(pfad):                     # Ersatz: ein Gesicht dieser Person aus dem Ordner
                k = next((k for k in range(len(self.vs.ids)) if self.vs.name_von(k) == name), None)
                if k is None:
                    return None
                pfad = self.od.ausschnitt_pfad(self.vs.ids[k])
                if not os.path.exists(pfad):
                    return None
            # Schritt 493 (Code-Prüfung): ein beschädigtes Personenbild (abgebrochenes Speichern, volle Platte) darf
            # das Fenster nicht am Öffnen hindern - dann eben ohne Bild
            try:
                with Image.open(pfad) as img:
                    img.thumbnail((groesse, groesse))
                    self.pbilder[schl] = ImageTk.PhotoImage(img)
            except Exception:
                self.pbilder[schl] = None
        return self.pbilder[schl]

    def name_fuer_bild(self, k):
        n = self.vs.name_von(k)
        if n:
            return n
        if self.gruppe and self.gruppe[0] in ("v", "vorhanden") and len(self.gruppe) > 1:
            return self.gruppe[1]
        return str(self.vs.p1[k]) if self.vs.stufe(k) != "keine" else None

    def bild_vom_aktiven(self):
        if self.aktiv is not None and self.name_fuer_bild(self.aktiv):
            self.bild_setzen(self.aktiv, self.name_fuer_bild(self.aktiv))

    def rechtsklick(self, e):
        k = self.kachel_bei(e)
        if k is None:
            return
        name = self.name_fuer_bild(k)
        menue = tk.Menu(self.fenster, tearoff=0)
        if name:
            menue.add_command(label=_gf_text("menue", "als_bild", name=name), command=lambda: self.bild_setzen(k, name))
        else:
            menue.add_command(label=_gf_text("menue", "erst_name", bild=self.T["bild"]), state="disabled")
        menue.add_command(label=_gf_text("menue", "foto_oeffnen"), command=lambda: gui_system.oeffne(self.od.voll(self.vs.foto[k])))
        menue.add_command(label=_gf_text("menue", "explorer"), command=lambda: gui_problemfotos.im_explorer_zeigen([self.od.voll(self.vs.foto[k])]))
        try:
            menue.tk_popup(e.x_root, e.y_root)
        finally:
            menue.grab_release()             # externe Prüfung 15.12.2026

    def bild_setzen(self, k, name):
        # Schritt 493 (Code-Prüfung): erst in eine Hilfsdatei, dann ersetzen - ein abgebrochenes Speichern ließ sonst
        # ein halbes Bild zurück; fehlt der Ausschnitt, bleibt das alte Bild
        ziel = self.bild_pfad(name)
        try:
            os.makedirs(os.path.dirname(ziel), exist_ok=True)
            with Image.open(self.od.ausschnitt_pfad(self.vs.ids[k])) as img:
                img.thumbnail((96, 96))
                img.save(ziel + ".tmp", "JPEG", quality=88)
            ft_zahlen.ersetze_sicher(ziel + ".tmp", ziel)
        except OSError:
            return
        for s in [s for s in self.pbilder if s[0] == name]:
            del self.pbilder[s]
        self.liste_fuellen(); self.knoepfe_beschriften()

    # ---------- Kacheln
    def wort(self, k):
        st = self.vs.stufe(k)
        return {"hoch": (_gf_text("wort", "sicher"), self.GRUEN), "mittel": (_gf_text("wort", "pruefen"), self.WARNFARBE)}.get(
            st, (_gf_text("wort", "unbekannt"), self.GRAU))

    def kachel_texte(self, k):
        """(Name, Farbsinn, Status, Ähnlichkeit) - Schritt 551: die Ähnlichkeit steht im Bild, darunter Name und Status."""
        vs, g = self.vs, (self.gruppe[0] if self.gruppe else "")
        st = vs.status(k)
        komma = ft_sprache.dezimal                     # Schritt 215: Dezimalzeichen der Sprache
        if g == "pruefen":
            _, wer, s, eigen = vs.verdacht(k)
            return f"{wer}?", self.WARNFARBE, f"{self.T['quelle']}: {kurzname(str(vs.vorh[k]), 13)}", komma(s)
        if st == "name":
            n = str(self.od.entsch[vs.ids[k]]["n"])    # Wert nur, wenn er zu diesem Namen gehört
            return n, self.GRUEN, _gf_text("bestaetigt"), komma(vs.s1[k]) if str(vs.p1[k]) == n and vs.s1[k] > -1 else ""
        if st in ("vorhanden", "behalten"):
            return str(vs.vorh[k]), self.GRUEN, self.T["aus_quelle"], ""
        doppelt = getattr(vs, "doppelt", {}).get(k)            # Schritt 194
        if doppelt and st in (None, "spaeter"):
            return _gf_text("doppelt"), self.WARNFARBE, _gf_text("wie_name", name=kurzname(doppelt[0], 16)), komma(doppelt[1])
        wert = komma(vs.s1[k]) if vs.s1[k] > -1 else ""
        if vs.stufe(k) == "keine":
            return _gf_text("wort", "unbekannt"), self.GRAU, "", wert
        wort, farbe = self.wort(k)
        return str(vs.p1[k]), farbe, wort, wert

    def kachel_typ(self, k, farbe, anders):
        """Schritt 550: Schlüssel in TYPEN; farbe = Farbsinn aus kachel_texte (Grün sicher, Gelb prüfen, Grau unbekannt)."""
        if anders:
            return "anders"
        if self.vs.status(k) == "name":
            return "bestaetigt"
        return "pruefen" if farbe == self.WARNFARBE else "sicher" if farbe == self.GRUEN else "unbekannt"

    def bildrahmen_setzen(self, k, bild):
        """Schritt 550/551: Rahmen genau um das Bild, Schild mit der Ähnlichkeit in seiner linken oberen Ecke - die Größe
        steht erst fest, wenn das Bild geladen ist."""
        r = getattr(self, "_rahmen_items", {}).get(k)
        if not r or not bild:
            return
        cv, d = self.cv, r["dicke"]
        # Schritt 554: erst hier anlegen - in Gruppen mit Tausenden sind nur die Kacheln in der Nähe des Sichtbaren geladen
        if d and not r["rahmen"]:
            r["rahmen"] = cv.create_rectangle(0, 0, 0, 0, fill=r["ton"], outline="", state="normal")
            cv.tag_lower(r["rahmen"], self._bild_items[k])
        if r["wert"] and not r["schild"]:
            r["schild"] = (cv.create_rectangle(0, 0, 0, 0, fill=r["ton"], outline=""),
                           cv.create_text(0, 0, text=r["wert"], fill=r["zahl"], font=self._kachel_schriften[1], anchor="nw",
                                          state="normal"))
        b, h = bild.width(), bild.height()
        x, y = r["mx"] - b // 2, r["my"] - h // 2
        if r["rahmen"]:
            cv.coords(r["rahmen"], x - d, y - d, x + b + d, y + h + d)
        if r["schild"]:
            grund, zahl = r["schild"]
            cv.coords(zahl, x - d + 6, y - d + 2)
            _, _, x1, y1 = cv.bbox(zahl)
            cv.coords(grund, x - d, y - d, x1 + 5, y1 + 2)

    def kachel_schrift(self, text, breite, schriften):
        """Schritt 551: (Text, Schrift) - ganzer Name, wenn er passt, sonst kleiner, zuletzt „Anna M.“."""
        merker = self.__dict__.setdefault("_schrift_merker", {})
        if (text, breite) not in merker:
            wahl = [(t, s) for t in (text, kurzname(text, 20), kurzname(text)) for s in schriften]
            merker[text, breite] = next((w for w in wahl if w[1].measure(w[0]) <= breite), wahl[-1])
        return merker[text, breite]

    def zeichne_kacheln(self):
        cv = self.cv
        cv.delete("all")
        breite = max(1, cv.winfo_width() - 10)
        K = self.kgr.get()
        kw, kh = max(K, 100) + 20, K + self.KACHEL_UNTEN
        self.spalten = max(1, breite // kw)
        self.kachel_pos, self._bild_items, self._rahmen_items = {}, {}, {}
        if not hasattr(self, "_kachel_schriften"):             # einmal je Fenster, Breiten gemerkt (Gruppen mit Tausenden Kacheln)
            self._kachel_schriften = tuple(tkfont.Font(root=cv, font=("Segoe UI", *g)) for g in ((10, "bold"), (9, "bold"), (9,)))
            self._schrift_merker = {}
        gross, klein, zeile = self._kachel_schriften
        alle_anderen = set(self.andere_namen())
        for n, k in enumerate(self.ansicht):
            x, y = 6 + (n % self.spalten) * kw, 6 + (n // self.spalten) * kh
            self.kachel_pos[k] = (x, y, x + kw - 6, y + kh - 6)
            markiert, aktiv = k in self.markiert, k == self.aktiv
            if aktiv:
                cv.create_rectangle(x - 2, y - 2, x + kw - 4, y + kh - 4, outline=self.AKTIV, width=4,
                                    fill="#d6e6fb" if markiert else "white")
            else:
                cv.create_rectangle(x, y, x + kw - 6, y + kh - 6, outline=self.BLAU if markiert else "#ddd",
                                    width=2 if markiert else 1, fill="#e3edfa" if markiert else "white")
            name, farbe, status, wert = self.kachel_texte(k)
            typ = self.kachel_typ(k, farbe, k in alle_anderen)
            ton, schrift, dicke = self.TYPEN[typ]
            if typ == "bestaetigt":
                name = "✓ " + name
            elif typ == "anders":
                status = _gf_text("anderer_name")
            if k in self.vorher and self.vs.status(k) in (None, "spaeter") and \
                    self.vorher[k] != (str(self.vs.p1[k]), self.vs.stufe(k)):
                status = " · ".join(t for t in (_gf_text("neu_marke"), status) if t)       # Schritt 551: vorher Marke im Bild
            mx, my = x + (kw - 6) // 2, y + 8 + K // 2
            # Schritt 505: Bild erst, wenn die Kachel in der Nähe des sichtbaren Teils liegt (gesichter_vorschau)
            bild = self.bilder.get((k, K))
            self._bild_items[k] = cv.create_image(mx, my, **({"image": bild} if bild else {}))
            self._rahmen_items[k] = {"rahmen": None, "schild": None, "dicke": dicke, "ton": ton, "mx": mx, "my": my, "wert": wert,
                                     "zahl": "black" if typ == "pruefen" else "white"}
            self.bildrahmen_setzen(k, bild)
            if markiert:
                cv.create_text(x + kw - 14, y + 10, text="✓", fill=self.BLAU, font=("Segoe UI", 10, "bold"))
            t, s = self.kachel_schrift(name, kw - 14, (gross, klein))
            cv.create_text(mx, y + K + 13, text=t, fill=schrift, font=s, anchor="n")
            passt = self.kachel_schrift(status + " ", kw - 14, (zeile,))[0] == status + " "          # sonst eine Stufe kleiner
            cv.create_text(mx, y + K + 36, text=status, fill=schrift, font=zeile if passt else ("Segoe UI", 8), anchor="n")
        reihen = (len(self.ansicht) + self.spalten - 1) // self.spalten
        cv.configure(scrollregion=(0, 0, breite, max(reihen * kh + 10, cv.winfo_height())))
        if not self.ansicht:
            cv.create_text(breite // 2, 60, text=_gf_text("leer_gruppe"), fill="#888",
                           font=("Segoe UI", 11))
        self.knoepfe_beschriften()
        self.gesichter_vorschau()

    def gesichter_vorschau_spaeter(self):
        """Schritt 505: nach dem Rollen (gebündelt) die Bilder auffrischen."""
        if getattr(self, "_gv_nach", None) is None:
            try:
                self._gv_nach = self.cv.after(80, self.gesichter_vorschau)
            except (tk.TclError, AttributeError):
                self._gv_nach = None

    def gesichter_vorschau(self):
        """Schritt 505: Tk hängt unter Windows ab ~4.500 angezeigten Bildern - eine große Gruppe („Unbekannt“) lud
        vorher alle Ausschnitte auf einmal. Jetzt nur um den sichtbaren Teil laden, weiter entfernte freigeben."""
        self._gv_nach = None
        try:
            if not self.cv.winfo_exists():
                return
        except (tk.TclError, AttributeError):
            return
        K, folge, items = self.kgr.get(), list(self.ansicht), getattr(self, "_bild_items", {})
        kh, sp, n = K + getattr(self, "KACHEL_UNTEN", 66), max(1, getattr(self, "spalten", 1)), len(folge)
        la, lb = gui_stil.kachel_bereich(self.cv, kh, sp, n, gui_stil.VORSCHAU_SCHIRME_LADEN)
        ha, hb = gui_stil.kachel_bereich(self.cv, kh, sp, n, gui_stil.VORSCHAU_SCHIRME_HALTEN)
        halten = set(folge[ha:hb])
        for schl in [s for s in self.bilder if s[1] != K or s[0] not in halten]:
            it = items.get(schl[0]) if schl[1] == K else None
            if it and self.bilder[schl]:
                try:
                    self.cv.itemconfigure(it, image="")            # erst die Anzeige lösen, dann freigeben
                except tk.TclError:
                    pass
            del self.bilder[schl]
        for k in folge[la:lb]:
            if (k, K) not in self.bilder:
                self.bilder[(k, K)] = GesichterFenster.kachelbild(self, k, K)
                if self.bilder[(k, K)] and k in items:
                    try:
                        self.cv.itemconfigure(items[k], image=self.bilder[(k, K)])
                        GesichterFenster.bildrahmen_setzen(self, k, self.bilder[(k, K)])
                    except tk.TclError:
                        pass

        if K > ft_gesichter.AUSSCHNITT_PX and hasattr(self, "_gross_liste"):
            self.grosse_anfordern(folge[la:lb], K)

    def kachelbild(self, k, K):
        i = self.vs.ids[k]
        datei = self.od.ausschnitt_datei(i, K) if hasattr(self.od, "ausschnitt_datei") else self.od.ausschnitt_pfad(i)
        try:
            with Image.open(datei) as img:
                f = K / max(img.size)
                return ImageTk.PhotoImage(img.resize((max(1, round(img.width * f)), max(1, round(img.height * f))), Image.LANCZOS))
        except OSError:
            return None

    def grosse_anfordern(self, ks, K):
        """Schritt 551: für „Groß“ die fehlenden größeren Ausschnitte im Hintergrund aus den Fotos schneiden - bis dahin steht
        der kleine da. Immer nur, was gerade in der Nähe des sichtbaren Teils liegt (nach dem Rollen zählt die neue Stelle)."""
        od, vs = self.od, self.vs
        liste = []
        for k in ks:
            i = vs.ids[k]
            if (od.ordner, i) not in self._gross_ohne and i in od.g and od.ausschnitt_datei(i, K) != od.gross_pfad(i):
                g = od.g[i]
                liste.append((k, i, K, od, od.voll(g["rel"]), tuple(float(v) for v in g["box"]), tuple(g["groesse"]), od.gross_pfad(i)))
        self._gross_liste[:] = liste
        if liste and not (self._gross_faden and self._gross_faden.is_alive()):
            self.grosse_starten()

    def grosse_starten(self):
        auftraege, fertig = self._gross_liste, self._gross_fertig

        def arbeit():                                      # kein Tk in diesem Faden
            while True:
                try:
                    a = auftraege.pop(0)
                except IndexError:
                    return
                try:
                    gut = ft_gesichter.schneide_gross(a[4], a[5], a[6], a[7], a[3].AUSSCHNITT_RAND)
                except Exception:                          # z. B. beschädigtes Bild: dieses Gesicht bleibt beim kleinen
                    gut = False
                fertig.put((a, gut))
        self._gross_faden = threading.Thread(target=arbeit, daemon=True)
        self._gross_faden.start()
        self.cv.after(60, self.grosse_abholen)

    def grosse_abholen(self):
        try:
            if not self.cv.winfo_exists():
                self._gross_liste[:] = []
                return
        except tk.TclError:
            return
        laeuft = self._gross_faden is not None and self._gross_faden.is_alive()        # vor dem Leeren fragen
        while True:
            try:
                (k, i, K, od, *_), gut = self._gross_fertig.get_nowait()
            except queue.Empty:
                break
            if not gut:
                self._gross_ohne.add((od.ordner, i))
            elif od is self.od and K == self.kgr.get() and k < len(self.vs.ids) and self.vs.ids[k] == i and (k, K) in self.bilder:
                neu = self.kachelbild(k, K)
                if neu and k in self._bild_items:
                    self.cv.itemconfigure(self._bild_items[k], image=neu)
                    self.bilder[(k, K)] = neu
                    self.bildrahmen_setzen(k, neu)
        if laeuft:
            self.cv.after(60, self.grosse_abholen)
        elif self._gross_liste:                                # kam dazu, als der Faden gerade endete
            self.grosse_starten()

    def kachel_bei(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        return next((k for k, (x0, y0, x1, y1) in self.kachel_pos.items() if x0 <= x <= x1 and y0 <= y <= y1), None)

    def maus_runter(self, e):
        self.cv.focus_set()
        self.zug = {"x": self.cv.canvasx(e.x), "y": self.cv.canvasy(e.y), "k": self.kachel_bei(e),
                    "strg": bool(e.state & 0x4), "umsch": bool(e.state & 0x1), "rahmen": None,
                    "vorher": set(self.markiert)}

    def maus_zieht(self, e):
        z = self.zug
        if not z:
            return
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        if z["rahmen"] is None and abs(x - z["x"]) + abs(y - z["y"]) < 8:
            return
        x0, x1 = sorted((z["x"], x)); y0, y1 = sorted((z["y"], y))
        drin = {k for k, (a, b, c, d) in self.kachel_pos.items() if a < x1 and c > x0 and b < y1 and d > y0}
        self.markiert = (z["vorher"] | drin) if z["strg"] else drin
        self.zeichne_kacheln()
        z["rahmen"] = self.cv.create_rectangle(z["x"], z["y"], x, y, outline=self.BLAU, dash=(3, 2), width=1)
        if e.y > self.cv.winfo_height() - 10:
            self.cv.yview_scroll(1, "units")
        elif e.y < 10:
            self.cv.yview_scroll(-1, "units")

    def maus_hoch(self, e):
        z, self.zug = self.zug, None
        if not z:
            return
        if z["rahmen"] is not None:
            if self.markiert:
                self.aktiv = next(k for k in self.ansicht if k in self.markiert)
                self.anker = self.aktiv
            self.zeichne_kacheln(); self.zeige_aktiv()
            return
        k = z["k"]
        if k is None:
            return
        if z["umsch"] and self.anker in self.ansicht:
            a, b = sorted((self.ansicht.index(self.anker), self.ansicht.index(k)))
            self.markiert = set(self.ansicht[a:b + 1])
        elif z["strg"]:
            self.markiert ^= {k}; self.anker = k
        else:
            self.markiert = {k}; self.anker = k
        self.aktiv = k
        self.zeichne_kacheln(); self.zeige_aktiv()

    def markiere_aktiv(self):
        if self.aktiv is not None:
            self.markiert ^= {self.aktiv}
            self.zeichne_kacheln()

    def alle_markieren(self):
        self.markiert = set(self.ansicht); self.zeichne_kacheln()

    def sichere(self):
        """Schritt 553: die „sicheren“ (grünen) der offenen Gruppe - ohne anderen Namen, doppelte und schon entschiedene."""
        vs, andere, doppelt = self.vs, set(self.andere_namen()), getattr(self.vs, "doppelt", {})
        return [k for k in self.ansicht if vs.status(k) in (None, "spaeter") and vs.stufe(k) == "hoch" and k not in andere and k not in doppelt]

    def sichere_markieren(self):
        """Schritt 553 (Nutzer 30.12.2026: „‚Sichere markieren‘ einbauen“): nur die grünen - statt der bisherigen Auswahl."""
        ks = self.sichere()
        if not ks:
            return
        self.markiert = set(ks)
        self.aktiv = self.anker = ks[0]
        self.zeichne_kacheln(); self.zeige_aktiv(); self.sichtbar(self.aktiv)
        self.cv.focus_set()

    def auswahl_aufheben(self):
        self.markiert = set(); self.zeichne_kacheln()

    def bewege(self, d):
        if not self.ansicht:
            return
        n = self.ansicht.index(self.aktiv) if self.aktiv in self.ansicht else 0
        self.aktiv = self.ansicht[max(0, min(len(self.ansicht) - 1, n + d))]
        self.zeichne_kacheln(); self.zeige_aktiv(); self.sichtbar(self.aktiv)

    def sichtbar(self, k):
        pos = self.kachel_pos.get(k)
        if not pos:
            return
        h = float(self.cv.cget("scrollregion").split()[3]) or 1
        oben, unten = self.cv.canvasy(0), self.cv.canvasy(self.cv.winfo_height())
        if pos[1] < oben or pos[3] > unten:
            self.cv.yview_moveto(max(0, pos[1] - 10) / h)

    def ziele(self):
        if self.markiert:
            return [k for k in self.ansicht if k in self.markiert]
        return [self.aktiv] if self.aktiv is not None else []

    def passender_text(self, knopf, texte, taste):
        """Schritt 548: der erste Text, der samt Taste auf den Knopf passt; sonst der letzte mit „…“ gekürzt - die Taste bleibt."""
        breite = knopf.winfo_width() if knopf.winfo_width() > 1 else 440
        st = ttk.Style(self.fenster)
        stil = str(knopf.cget("style")) or "TButton"
        schrift = tkfont.Font(root=self.fenster, font=st.lookup(stil, "font") or "TkDefaultFont")
        platz = breite - 28                                    # Innenabstand 2 × 10 und Rand
        for t in texte:
            if schrift.measure(taste_text(t, taste)) <= platz:
                return taste_text(t, taste)
        t = texte[-1]
        while len(t) > 4 and schrift.measure(taste_text(t + " …", taste)) > platz:
            t = t[:-1].rstrip()
        return taste_text(t + " …", taste)

    def andere_namen(self):
        """Schritt 548: noch offene Gesichter einer Vorschlags-Gruppe, die inzwischen einen anderen Vorschlag haben."""
        if not self.gruppe or self.gruppe[0] != "v":
            return []
        vs = self.vs
        return [k for k in self.ansicht if vs.stufe(k) != "keine" and vs.status(k) in (None, "spaeter") and str(vs.p1[k]) != self.gruppe[1]]

    def zum_anderen_namen(self):
        """Zum nächsten davon springen (nach dem letzten wieder zum ersten); die Markierung bleibt."""
        andere = self.andere_namen()
        if not andere:
            return
        stelle = {k: n for n, k in enumerate(self.ansicht)}
        hier = stelle.get(self.aktiv, -1) if self.aktiv in andere else -1
        self.aktiv = self.anker = next((k for k in andere if stelle[k] > hier), andere[0])
        self.zeichne_kacheln(); self.zeige_aktiv(); self.sichtbar(self.aktiv)
        self.cv.focus_set()

    def vorschlaege_fuer(self, ks):
        vs = self.vs
        if self.gruppe and self.gruppe[0] == "pruefen":
            return {k: vs.verdacht(k)[1] for k in ks}
        return {k: str(vs.p1[k]) for k in ks if vs.stufe(k) != "keine" and vs.status(k) in (None, "spaeter")}

    def knoepfe_beschriften(self):
        ks = self.ziele()
        n = len(ks)
        z = ft_zahlen.zahl                             # Schritt 199: Tausenderpunkt auch auf den Knöpfen
        g = self.gruppe[0] if self.gruppe else ""
        for schl, (b, text, taste, t) in self.knoepfe.items():
            b.configure(text=taste_text(f"{text}{f' ({z(n)})' if n > 1 else ''}", taste))
        b, _, ok_taste, tip = self.knoepfe["ok"]
        mit = self.vorschlaege_fuer(ks)
        namen = collections.Counter(mit.values())
        if g in ("name", "vorhanden") or not ks:
            b.configure(text=taste_text(_gf_text("knoepfe", "ok", "text"), ok_taste)); b.state(["disabled"]); tip.text = ""
        elif not mit:
            b.configure(text=taste_text(_gf_text("ok", "zuweisen"), ok_taste)); b.state(["!disabled"])
            tip.text = _gf_text("ok", "zuweisen_tip")
        else:
            rest = n - len(mit)
            plus = _gf_text("ok", "plus", anzahl=z(rest)) if rest else ""
            if len(namen) == 1:
                # Schritt 548: kürzerer Name, wenn der Knopf sonst abgeschnitten wäre
                texte = [_gf_text("ok", "name", name=kurzname(next(iter(namen)), l)) + (f" ({z(len(mit))})" if len(mit) > 1 else "") + plus
                         for l in (24, 18, 12)]
            else:
                texte = [_gf_text("ok", s, anzahl=z(len(mit)), namen=z(len(namen))) + plus for s in ("viele", "viele_kurz")]
            b.configure(text=self.passender_text(b, texte, ok_taste)); b.state(["!disabled"])
            tip.text = "\n".join(_gf_text("ok", "tip_zeile", anzahl=z(anz), name=nm) for nm, anz in namen.most_common()) + \
                (_gf_text("ok", "ohne_vorschlag_tip") if rest else "")
        self.knoepfe["offen"][0].state(["!disabled"] if g in ("spaeter", "name", "ignoriert", "kein") else ["disabled"])
        # Schritt 546: immer da und sonst grau - ein- und ausgeblendet verschob er die übrigen Knöpfe
        self.knoepfe["behalten"][0].state(["!disabled"] if g == "pruefen" else ["disabled"])
        if g in ("u", "e") and not self.b_alle_ign.winfo_ismapped():
            self.b_alle_ign.pack(side="left")
        elif g not in ("u", "e") and self.b_alle_ign.winfo_ismapped():
            self.b_alle_ign.pack_forget()
        titel = next((t for s, t, _ in self.gruppen_liste if s == self.gruppe), "")
        self.l_gruppe.configure(text=_gf_text("gruppe_kopf_vorschlag" if g == "v" else "gruppe_kopf", titel=titel,
                                              anzahl=ft_zahlen.zahl(len(self.ansicht))))
        pb = self.personenbild(self.gruppe[1], 40) if g in ("v", "vorhanden") and len(self.gruppe) > 1 else None
        self.l_pbild.configure(image=pb or "")
        name = self.name_fuer_bild(self.aktiv) if self.aktiv is not None else None
        self.b_pbild.state(["!disabled"] if name else ["disabled"])
        self.t_pbild.text = (_gf_text("pbild_tip_name", einer=self.T["einer"], name=name)
                             if name else _gf_text("pbild_tip_ohne", einer=self.T["einer"]))
        self.l_info.configure(text=_gf_text("markiert", anzahl=len(self.markiert)) if self.markiert else getattr(self, "_meldung", ""),
                              foreground=gui_stil.GRAU if self.markiert else gui_stil.GRUEN)
        sichere = len(self.sichere())
        self.b_sichere.configure(text=_gf_text("sichere_markieren", "text") + (f" ({z(sichere)})" if sichere else ""))
        self.b_sichere.state(["!disabled" if sichere else "disabled"])
        andere = self.andere_namen()
        self.l_andere.configure(text=_gf_text("andere_namen", "text", anzahl=len(andere), zahl=z(len(andere)),
                                              name=kurzname(str(self.vs.p1[andere[0]]), 24)) if andere else "")
        self.l_hinweis.configure(text={
            "v": _gf_text("hinweise", "v"),
            "u": self.T["hinweis_u"],
            "e": self.T["hinweis_e"],
            "pruefen": self.T["hinweis_pruefen"],
            "vorhanden": self.T["hinweis_vorhanden"],
            "spaeter": _gf_text("hinweise", "spaeter"),
            "name": _gf_text("hinweise", "name")}.get(g, ""))

    # ---------- Vorschau und Großansicht
    def foto_laden(self, pfad):
        if self.vorschau_cache[0] != pfad:
            faden, vor = getattr(self, "_vorladen", None) or (None, {})
            if faden and vor.get("pfad") == pfad:              # wird gerade geladen: darauf warten statt ein zweites Mal lesen
                faden.join()
            bild = vor.get("bild") if vor.get("pfad") == pfad else None
            self.vorschau_cache = (pfad, bild or ft_gesichter.lade_bild(pfad)[0])
        return self.vorschau_cache[1]

    def naechstes_foto_vorladen(self):
        """Schritt 579: das Foto des übernächsten Gesichts schon im Hintergrund lesen - nach dem nächsten Klick steht es sofort da."""
        if self.aktiv not in self.ansicht or (getattr(self, "_vorladen", None) and self._vorladen[0].is_alive()):
            return
        n = self.ansicht.index(self.aktiv) + 1
        if n >= len(self.ansicht):
            return
        vor = {"pfad": self.od.voll(str(self.vs.foto[self.ansicht[n]])), "bild": None}
        if vor["pfad"] == self.vorschau_cache[0]:
            return

        def lesen():                                           # kein Tk in diesem Faden
            try:
                vor["bild"] = ft_gesichter.lade_bild(vor["pfad"])[0]
            except Exception:                                  # nicht lesbar: beim Anzeigen kommt die Meldung
                pass
        self._vorladen = threading.Thread(target=lesen, daemon=True), vor
        self._vorladen[0].start()

    def beschriftung(self, k):
        vs = self.vs
        st = vs.status(k)
        if st in ("ignoriert", "kein", "ausgeblendet"):
            return "", "weg"
        n = vs.name_von(k)
        if n:
            return n, "name"
        if vs.stufe(k) != "keine":
            return f"{vs.p1[k]}?", "vorschlag"
        return _gf_text("wort", "unbekannt"), "unbekannt"

    def zeichne_gesichter(self, cv, foto_rel, aktiv, f, ox, oy, schrift=8, laenge=24):
        """Rahmen aller Gesichter eines Fotos; Namensschilder weichen einander aus."""
        andere, flaechen, belegt = [], [], []
        for k in np.where(self.vs.foto == foto_rel)[0]:
            k = int(k)
            g = self.od.g[self.vs.ids[k]]
            gw, gh = g["groesse"]
            bild_w = self.vorschau_cache[1].width if self.vorschau_cache[1] else gw
            fk = f * (bild_w / gw if gw else 1)
            b = np.asarray(g["box"]) * fk
            x0, y0, x1, y1 = ox + b[0], oy + b[1], ox + b[0] + b[2], oy + b[1] + b[3]
            text, art = self.beschriftung(k)
            if art == "weg" and k != aktiv:
                continue
            flaechen.append((k, x0, y0, x1, y1))
            if k == aktiv:
                cv.create_rectangle(x0 - 1, y0 - 1, x1 + 1, y1 + 1, outline="white", width=5)
                cv.create_rectangle(x0, y0, x1, y1, outline=self.AKTIV, width=3)
                continue
            farbe, strich = {"name": ("#43a047", None), "vorschlag": ("#ffb300", (4, 3))}.get(art, ("#cccccc", (3, 3)))
            cv.create_rectangle(x0, y0, x1, y1, outline=farbe, width=2 if art == "name" else 1, dash=strich)
            andere.append(text)
            if not text:
                continue
            t = cv.create_text(x0, y1 + 3, text=kurzname(text, laenge), fill="white", anchor="nw",
                               font=("Segoe UI", schrift, "bold" if art == "name" else "normal"))
            bb = list(cv.bbox(t))
            h = bb[3] - bb[1] + 2
            for versuch in range(8):
                if not any(bb[0] < c[2] and bb[2] > c[0] and bb[1] < c[3] and bb[3] > c[1] for c in belegt):
                    break
                cv.move(t, 0, -(y1 - y0) - h - 4 if versuch == 0 else h); bb = list(cv.bbox(t))
            belegt.append(bb)
            r = cv.create_rectangle(bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1, fill="#000000", stipple="gray50",
                                    outline="")
            cv.tag_lower(r, t)
        return andere, flaechen

    def zeige_aktiv(self):
        cv = self.vorschau
        cv.delete("all")
        k = self.aktiv
        if k is None:
            self.l_foto.configure(text=""); self.l_vorschlag.configure(text="")
            self.gross_zeichnen()
            return
        vs = self.vs
        rel = str(vs.foto[k])
        try:
            bild = self.foto_laden(self.od.voll(rel))
        except OSError as e:
            self.l_foto.configure(text=_gf_text("nicht_lesbar", rel=rel, fehler=e))
            return
        f = min(440 / bild.width, self.VH / bild.height)
        klein = bild.resize((max(1, int(bild.width * f)), max(1, int(bild.height * f))))
        self.vorschau_bild = ImageTk.PhotoImage(klein)
        ox, oy = (440 - klein.width) // 2, (self.VH - klein.height) // 2
        cv.create_image(ox, oy, image=self.vorschau_bild, anchor="nw")
        andere, _ = self.zeichne_gesichter(cv, rel, k, f, ox, oy, schrift=7, laenge=14)
        g = self.od.g[vs.ids[k]]
        self.l_foto.configure(text=f"{rel} · {self.groesse_text(g)}"
                                   + (_gf_text("auch_drauf", namen=", ".join(a for a in andere if a)) if any(andere) else ""))
        komma = ft_sprache.dezimal                     # Schritt 215: Dezimalzeichen der Sprache
        st = vs.status(k)
        if self.gruppe and self.gruppe[0] == "pruefen":
            _, wer, s, eigen = vs.verdacht(k)
            t = _gf_text("pruefen_text", quelle_sagt=self.T["quelle_sagt"], vorh=vs.vorh[k], eigen=komma(eigen), wer=wer,
                         wert=komma(s))
        elif vs.name_von(k):
            t = _gf_text("benannt_name", was=_gf_text("bestaetigt_kopf") if st == "name" else self.T["benannt"], name=vs.name_von(k))
        elif getattr(vs, "doppelt", {}).get(k):
            name_d, s_d = vs.doppelt[k]
            t = _gf_text("doppelt_text", name=name_d, wert=komma(s_d))
        elif vs.stufe(k) == "keine":
            t = _gf_text("kein_vorschlag") + (_gf_text("zu_unsicher", name=vs.p1[k], wert=komma(vs.s1[k])) if vs.p1[k]
                                         else _gf_text("nichts_gelernt"))
        else:
            w, _ = self.wort(k)
            # Schritt 193: ohne zweiten Namen (nur EIN bekannter Name) kein „als Nächstes ähnlich:  -1,00“
            t = (_gf_text("vorschlag", name=vs.p1[k], wort=w, wert=komma(vs.s1[k]))
                 + (_gf_text("naechster", name=vs.p2[k], wert=komma(vs.s2[k])) if vs.p2[k] else ")"))
        self.l_vorschlag.configure(text=t)
        self.gross_zeichnen()

    def grossansicht(self):
        if self.aktiv is None:
            return
        if self.gross and self.gross.winfo_exists():
            gui_dialoge.werkzeug_vorne(self.gross)             # Schritt 543: auch aus minimiert, und danach noch einmal nachsehen
            return
        top = tk.Toplevel(self.fenster)
        top.geometry(f"{self.fenster.winfo_screenwidth() - 200}x{self.fenster.winfo_screenheight() - 200}+60+40")
        self.gross = top
        self.gross_cv = tk.Canvas(top, bg="#222", highlightthickness=0, cursor="hand2")
        # Schritt 545: Zoom - Knöpfe rechts unten, Mausrad an der Stelle des Mauszeigers, Ziehen verschiebt den Ausschnitt
        self.gross_zoom, self.gross_stand, self.gross_voll, self.gross_zug = ft_zahlen.ZoomAusschnitt(), None, None, None
        unten = ttk.Frame(top); unten.pack(side="bottom", fill="x")
        self.gross_cv.pack(fill="both", expand=True)
        leiste = ttk.Frame(unten, padding=(4, 4, 8, 4)); leiste.pack(side="right")
        self.gross_knoepfe = {}
        for schl, zeichen, fn in (("kleiner", "−", lambda: self.gross_zoomen(1 / 1.5)), ("stufe", None, None),
                                  ("groesser", "+", lambda: self.gross_zoomen(1.5)),
                                  ("ganz", _gf_text("zoom", "ganz"), lambda: self.gross_zoomen(0))):
            if fn is None:
                x = ttk.Label(leiste, width=7, anchor="center")
            else:
                x = ttk.Button(leiste, text=zeichen, command=fn, takefocus=False, **({} if schl == "ganz" else {"width": 3}))
                gui_dialoge.Hinweis(x, _gf_text("zoom", schl + "_tip"))
            x.pack(side="left", padx=2)
            self.gross_knoepfe[schl] = x
        self.gross_l = ttk.Label(unten, padding=(8, 4)); self.gross_l.pack(side="left", fill="x", expand=True)
        self.gross_cv.bind("<Configure>", lambda e: self.gross_zeichnen())
        self.gross_cv.bind("<Button-1>", lambda e: setattr(self, "gross_zug", [e.x, e.y, False]))
        self.gross_cv.bind("<B1-Motion>", lambda e: self.gross_ziehen(e))
        self.gross_cv.bind("<ButtonRelease-1>", lambda e: self.gross_loslassen(e))
        self.gross_cv.bind("<MouseWheel>", lambda e: self.gross_zoomen(1.25 ** -gui_stil.rad_schritte(e), e.x, e.y) or "break")
        self.tasten_binden(top)
        for tasten, faktor in ((("<plus>", "<KP_Add>"), 1.5), (("<minus>", "<KP_Subtract>"), 1 / 1.5), (("<Key-0>", "<KP_0>"), 0)):
            for taste in tasten:
                top.bind(taste, lambda e, f=faktor: self.gross_zoomen(f))
        top.bind("<Destroy>", lambda e: (setattr(self, "gross", None), setattr(self, "gross_voll", None)) if e.widget is top else None)
        gui_dialoge.werkzeug_vorne(top)                        # Schritt 543

    def gross_zeichnen(self):
        top = self.gross
        if not top or not top.winfo_exists():
            return
        cv = self.gross_cv
        cv.delete("all")
        self.gross_flaechen, self.gross_mass = [], None
        k = self.aktiv
        if k is None:
            top.title(_gf_text("gruppe_erledigt")); return
        rel = str(self.vs.foto[k])
        try:
            bild = self.foto_laden(self.od.voll(rel))
        except (OSError, ValueError):        # externe Prüfung 15.12.2026: Foto inzwischen gelöscht/unlesbar
            top.title(rel)
            return
        W, H = max(cv.winfo_width(), 100), max(cv.winfo_height(), 100)
        zoom, mass = self.gross_zoom, (W, H, bild.width, bild.height)
        self.gross_mass = mass
        if self.gross_stand != (rel, k):                       # Schritt 545: neues Foto ganz; anderes Gesicht im Foto sichtbar
            if self.gross_stand and self.gross_stand[0] == rel:
                g = self.od.g[self.vs.ids[k]]
                b = np.asarray(g["box"]) * (bild.width / g["groesse"][0] if g["groesse"][0] else 1)
                zoom.hinzeigen(b[0], b[1], b[0] + b[2], b[1] + b[3], *mass)
            else:
                zoom.ganz(); self.gross_voll = None
            self.gross_stand = (rel, k)
        f, ox, oy = zoom.lage(*mass)
        # nur den sichtbaren Ausschnitt rechnen - auch bei achtfacher Vergrößerung flott
        x0, y0, x1, y1 = max(0, ox), max(0, oy), min(W, ox + bild.width * f), min(H, oy + bild.height * f)
        quelle = self.gross_quelle(rel, bild) if f > 1 else bild
        fx, fy = quelle.width / bild.width / f, quelle.height / bild.height / f
        teil = quelle.resize((max(1, round(x1 - x0)), max(1, round(y1 - y0))),
                             box=(max(0, (x0 - ox) * fx), max(0, (y0 - oy) * fy),
                                  min(quelle.width, (x1 - ox) * fx), min(quelle.height, (y1 - oy) * fy)))
        self.gross_bild = ImageTk.PhotoImage(teil)
        cv.create_image(round(x0), round(y0), image=self.gross_bild, anchor="nw")
        kn = self.gross_knoepfe
        kn["stufe"].configure(text=f"{round(zoom.stufe * 100)} %")
        for schl, geht in (("kleiner", zoom.stufe > 1), ("ganz", zoom.stufe > 1), ("groesser", zoom.stufe < zoom.HOECHSTENS)):
            kn[schl].state(["!disabled" if geht else "disabled"])
        _, self.gross_flaechen = self.zeichne_gesichter(cv, rel, k, f, ox, oy, schrift=10)
        top.title(rel)
        b = self.knoepfe["ok"][0].cget("text")
        # die Taste steht nach „   [“ (taste_text) - abgeschnitten wird die von uns gebaute Form, nicht übersetzter Text
        self.gross_l.configure(text=_gf_text("gross_zeile", vorschlag=self.l_vorschlag.cget("text"),
                                                  knopf=b.split("   [")[0], einer=self.T["einer"]))

    def gross_quelle(self, rel, bild):
        """Schritt 545: beim Hineinzoomen die volle Auflösung (die Vorschau lädt große JPEGs verkleinert)."""
        if not self.gross_voll or self.gross_voll[0] != rel:
            try:
                self.gross_voll = (rel, ft_gesichter.lade_bild(self.od.voll(rel), voll=True)[0])
            except (OSError, ValueError, MemoryError):
                self.gross_voll = (rel, bild)
        return self.gross_voll[1]

    def gross_zoomen(self, faktor, x=None, y=None):
        """Schritt 545: um (x, y) größer/kleiner, ohne Stelle um die Mitte; 0 = ganzes Bild."""
        mass = getattr(self, "gross_mass", None)
        if not mass or not self.gross or not self.gross.winfo_exists():
            return
        if not faktor:
            self.gross_zoom.ganz()
        elif not self.gross_zoom.zoomen(faktor, mass[0] / 2 if x is None else x, mass[1] / 2 if y is None else y, *mass):
            return
        self.gross_spaeter()

    def gross_spaeter(self):
        """Neu zeichnen, sobald gerade keine Eingaben mehr anstehen - sonst ruckelt es beim Drehen und Ziehen."""
        if not getattr(self, "_gross_wartet", False):
            self._gross_wartet = True

            def zeichnen():
                self._gross_wartet = False
                self.gross_zeichnen()
            self.fenster.after_idle(zeichnen)

    def gross_ziehen(self, e):
        z = self.gross_zug
        if not z or not getattr(self, "gross_mass", None) or self.gross_zoom.stufe <= 1:
            return
        if not z[2] and abs(e.x - z[0]) + abs(e.y - z[1]) < 5:
            return                                             # ein leicht verwackelter Klick bleibt ein Klick
        self.gross_cv.configure(cursor="fleur")
        self.gross_zoom.schieben(e.x - z[0], e.y - z[1], *self.gross_mass)
        self.gross_zug = [e.x, e.y, True]
        self.gross_spaeter()

    def gross_loslassen(self, e):
        z, self.gross_zug = self.gross_zug, None
        self.gross_cv.configure(cursor="hand2")
        if z and not z[2]:
            self.gross_klick(e)

    def gross_klick(self, e):
        for k, x0, y0, x1, y1 in getattr(self, "gross_flaechen", []):
            if x0 <= e.x <= x1 and y0 <= e.y <= y1 and k != self.aktiv:
                if k not in self.ansicht:
                    ziel = next((s for s, t, ks in self.gruppen_liste if k in ks), None)
                    if ziel:
                        self.oeffne_gruppe(ziel, aktiv=k)
                self.aktiv, self.markiert, self.anker = k, {k}, k
                self.zeichne_kacheln(); self.zeige_aktiv(); self.sichtbar(k)
                self.gross_cv.focus_set()
                return

    # ---------- Aktionen
    def dialog_eltern(self):
        """Schritt 552 (Nutzer 30.12.2026: „‚anderer Name‘ funktioniert gerade nicht – warum?“): an welches Fenster eine Rückfrage
        gehört. An die Großansicht nur, wenn dort gearbeitet wird - war sie minimiert, blieb die Rückfrage mit ihr unsichtbar."""
        g = self.gross
        if g and g.winfo_exists() and gui_dialoge._sichtbar_normal(g):
            try:
                f = self.fenster.focus_get()
            except KeyError:                                   # Fokus in einer Auswahlliste
                f = None
            if f is not None and f.winfo_toplevel() is g:
                return g
        return self.fenster

    def namen_waehlen(self, ks):
        """Namensauswahl: oben die ähnlichsten Personen, darunter alle (Suche), je Zeile Bild + „Zuweisen“."""
        offen = getattr(self, "_namen_dlg", None)
        if offen is not None and offen.winfo_exists():         # Schritt 552: nie zwei Auswahlfenster übereinander
            gui_dialoge.werkzeug_vorne(offen)
            return None
        eltern = self.dialog_eltern()
        self._namen_dlg = dlg = tk.Toplevel(eltern)
        dlg.title(_gf_text("name_zuweisen")); dlg.transient(eltern)
        gui_dialoge.dialog_vorne_halten(dlg, eltern)  # externe Prüfung 15.12.2026: Schritt-145-Schutz
        # Schritt 97: Größe mit der Windows-Skalierung (125/150 %) mitwachsen lassen - sonst war der Knopf abgeschnitten
        f = max(1.0, dlg.winfo_fpixels("1i") / 96)
        # Schritt 179: über dem Fenster, aber immer im sichtbaren Arbeitsbereich (nie an einem minimierten Fenster)
        gui_dialoge.fenster_mittig(dlg, self.fenster, int(600 * f), int(660 * f))
        dlg.minsize(int(460 * f), int(400 * f))
        erg, var = {"name": None}, tk.StringVar()

        def zuweisen(n):
            erg["name"] = n; dlg.destroy()

        def zeile(eltern_, name, rechts=""):
            z = ttk.Frame(eltern_, padding=(4, 3)); z.pack(fill="x")
            pb = self.personenbild(name, 48)
            bl = tk.Label(z, image=pb, width=50, height=50, bg="#eee") if pb else \
                tk.Label(z, text="?", width=6, height=3, bg="#eee", fg="#999")
            bl.pack(side="left")
            # Schritt 97: Knopf ZUERST packen - er behält seine volle Breite, der Text bekommt den Rest
            ttk.Button(z, text=_gf_text("zuweisen"), command=lambda: zuweisen(name)).pack(side="right")
            nl = ttk.Label(z, text=name, font=("Segoe UI", 11)); nl.pack(side="left", padx=10)
            if rechts:
                ttk.Label(z, text=rechts, foreground=gui_stil.GRAU).pack(side="left")
            for w in (bl, nl):
                w.bind("<Double-Button-1>", lambda e: zuweisen(name))

        oben = ttk.Frame(dlg, padding=(10, 8)); oben.pack(fill="x")
        ttk.Label(oben, text=_gf_text("am_aehnlichsten"), style="Titel.TLabel").pack(anchor="w")
        aehnlich = self.vs.aehnlichste(ks, 3)
        for n, s in aehnlich:
            zeile(oben, n, _gf_text("aehnlichkeit", wert=ft_sprache.dezimal(s)))
        if not aehnlich:                                        # Schritt 87: leere Fläche erklären
            ttk.Label(oben, text=self.T["keine_bekannten"], foreground=gui_stil.GRAU, wraplength=int(540 * f)).pack(anchor="w")
        ttk.Separator(dlg).pack(fill="x", pady=4)
        such = ttk.Frame(dlg, padding=(10, 0)); such.pack(fill="x")
        ttk.Label(such, text=self.T["suchen"], style="Titel.TLabel").pack(anchor="w")
        ein = ttk.Entry(such, textvariable=var, font=("Segoe UI", 11)); ein.pack(fill="x", pady=4)
        rahmen = ttk.Frame(dlg); rahmen.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        cv = tk.Canvas(rahmen, highlightthickness=0)
        sb = ttk.Scrollbar(rahmen, orient="vertical", command=cv.yview)
        innen = ttk.Frame(cv)
        cv.create_window((0, 0), window=innen, anchor="nw", tags=("innen",))
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); cv.pack(side="left", fill="both", expand=True)
        innen.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure("innen", width=e.width))
        dlg.bind("<MouseWheel>", lambda e: cv.yview_scroll(gui_stil.rad_schritte(e), "units"))
        alle, sichtbar = self.vs.personen(), []

        def neuer_name():
            return " ".join(var.get().split())                   # Leerzeichen bereinigt

        def gleich(n):
            return next((p for p in alle if p.lower() == n.lower()), None)

        def filtern(*_):
            for w in innen.winfo_children():
                w.destroy()
            sichtbar.clear()
            neu = neuer_name()
            if neu and not gleich(neu):
                # Schritt 87: Eingetippter Name, den es noch nicht gibt, lässt sich direkt als neuen Namen zuweisen
                z = ttk.Frame(innen, padding=(4, 3)); z.pack(fill="x")
                tk.Label(z, text="+", width=3, height=1, bg="#e3ecf8", fg="#1E4E8C",
                         font=("Segoe UI", 16, "bold")).pack(side="left")
                ttk.Button(z, text=(_gf_text("neu_zuweisen") if any(neu.lower() in p.lower() for p in alle)
                                    else taste_text(_gf_text("neu_zuweisen"), _gf_text("tasten", "enter"))),
                           command=lambda: zuweisen(neuer_name())).pack(side="right")
                # Schritt 97: Text bricht um statt den Knopf zu verdrängen (lange Namen)
                tl = ttk.Label(z, text=_gf_text("als_neuer_name", name=neu), font=("Segoe UI", 11))
                tl.pack(side="left", padx=10, fill="x", expand=True)
                tl.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(80, e.width - 4)))
            for n in alle:
                if var.get().lower() in n.lower():
                    zeile(innen, n); sichtbar.append(n)
            cv.yview_moveto(0)
        var.trace_add("write", filtern); filtern()

        def enter(_e=None):
            """Enter: genau so geschriebene Person > erste passende Person > neuer Name > ähnlichster Vorschlag."""
            neu = neuer_name()
            if neu:
                zuweisen(gleich(neu) or (sichtbar[0] if sichtbar else neu))
            elif aehnlich:
                zuweisen(aehnlich[0][0])
        ein.bind("<Return>", enter)
        ein.bind("<KP_Enter>", enter)
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        ein.focus_set(); self.fenster.wait_window(dlg)
        return erg["name"]

    # ---------- Entscheidungen
    WARTEN_AB = 0.25                       # Sekunden: ab hier zählen Klicks und Tasten aus der Wartezeit nicht mehr

    def meldung(self, text, bleibt=0):
        """Schritt 579: Rückmeldung über den Bildern (nur, solange nichts markiert ist); bleibt = Millisekunden, 0 = bis zur nächsten."""
        self._meldung = text
        if getattr(self, "_meldung_nach", None):
            self.fenster.after_cancel(self._meldung_nach)
        self._meldung_nach = self.fenster.after(bleibt, self.meldung_weg) if bleibt else None
        self.l_info.configure(text=text, foreground=gui_stil.GRUEN if bleibt else gui_stil.AKZENT_DUNKEL)

    def meldung_weg(self):
        self._meldung, self._meldung_nach = "", None
        try:
            if self.l_info.winfo_exists() and not self.markiert:
                self.l_info.configure(text="")
        except tk.TclError:
            pass

    def ausfuehren(self, was):
        """Schritt 579 (Nutzer 31.12.2026: „… nimmt dann mehrere Klicks an. Ohne einen ‚Status‘ zu liefern“): sofort zeigen, dass der Klick
        ankam, dann was() ausführen. Dauert es länger, gelten weitere Klicks von dieser Zeit nicht - sie träfen schon das nächste Gesicht."""
        if getattr(self, "_beschaeftigt", False):
            return
        self._beschaeftigt, start = True, time.monotonic()
        try:
            self.meldung(_gf_text("uebernehme"))
            self.fenster.configure(cursor="watch")
            self.fenster.update_idletasks()
            was()
            if time.monotonic() - start > self.WARTEN_AB:
                self.fenster.update()                          # wartende Klicks und Tasten laufen hier ins Leere (_beschaeftigt)
        finally:
            self._beschaeftigt = False
            if self._meldung == _gf_text("uebernehme"):        # Fehler unterwegs: nicht stehen lassen
                self.meldung_weg()
            try:
                self.fenster.configure(cursor="")
            except tk.TclError:                                # inzwischen geschlossen
                pass

    def aktion(self, art):
        ks = self.ziele()
        if not ks or getattr(self, "_beschaeftigt", False):
            return
        self._aktion_in = self.dialog_eltern()
        g = self.gruppe[0]
        vs = self.vs
        if art == "ok":
            if g in ("name", "vorhanden"):
                return
            mit = self.vorschlaege_fuer(ks)
            ohne = [k for k in ks if k not in mit]
            if ohne:
                n = self.namen_waehlen(ohne)
                if not n:
                    return
                mit.update({k: n for k in ohne})
            setzen = ("name", mit)
        elif art == "anders":
            n = self.namen_waehlen(ks)
            if not n:
                return
            setzen = ("name", n)
        elif art == "neu":
            # Schritt 425: im Programmstil statt des Windows-Fensters mit „OK/Cancel“ (wie Schritt 367)
            n = gui_stil.namen_fragen(self.dialog_eltern(),
                                      _gf_text("neuer_name"), "", self.T["wer_ist"], "", _gf_text("zuweisen"),
                                      lambda t: " ".join(t.split()) or None)
            if not n:
                return
            # denselben Namen, nur anders geschrieben („luna“), nicht als zweite Person anlegen (wie in der Namensauswahl)
            setzen = ("name", next((p for p in vs.personen() if p.lower() == n.lower()), n))
        elif art == "offen":
            if g not in ("spaeter", "name", "ignoriert", "kein"):
                return
            setzen = ("offen",)
        elif art == "behalten":
            if g != "pruefen":
                return
            setzen = ("behalten",)
        else:
            if g == "vorhanden":
                return
            setzen = (art,)

        def uebernehmen():
            vs.setze(ks, *setzen)
            self.nach_aktion(ks)
        self.ausfuehren(uebernehmen)

    def nach_aktion(self, ks):
        n = self.ansicht.index(ks[0]) if ks[0] in self.ansicht else 0
        self.ansicht = [k for k in self.ansicht if k not in ks]
        self.markiert -= set(ks)
        self.aktiv = self.ansicht[min(n, len(self.ansicht) - 1)] if self.ansicht else None
        self.anker = self.aktiv
        self.liste_fuellen(); self.zeichne_kacheln()
        if self.od.rueck and hasattr(self, "l_info"):
            self.meldung("✓ " + self.vs.rueck_text(self.od.rueck[-1]), bleibt=4000)
            self.fenster.update_idletasks()                    # Schritt 579: das Ergebnis steht da, bevor das nächste Foto geladen ist
        self.zeige_aktiv()
        self.naechstes_foto_vorladen()
        if not self.ansicht:
            self.l_hinweis.configure(text=_gf_text("gruppe_erledigt_hinweis"))
        # dort weiter, wo die Aktion begann (nach einer Rückfrage ist der Fokus noch unterwegs)
        wo = getattr(self, "_aktion_in", None) or self.dialog_eltern()
        (self.gross_cv if wo is self.gross and self.gross and self.gross.winfo_exists() else self.cv).focus_set()

    def alle_unbekannten_ignorieren(self):
        ks = [k for s, t, g in self.gruppen_liste if s[0] in ("u", "e") for k in g]
        if not ks:
            return
        # Schritt 215: Einzahl/Mehrzahl aus der Sprachdatei (vorher Textersetzung „Gesichter“ -> „Gesicht“)
        if not messagebox.askyesno(gui_einstellungen.TITEL, self.art_text("ohne_vorschlag_ign", anzahl=len(ks))
                                   + _gf_text("ign_zusatz"), parent=self.fenster):
            return

        def uebernehmen():
            self.vs.setze(ks, "ignoriert")
            self.liste_fuellen()
            erste = next((s for s, t, g in self.gruppen_liste if g), None)
            if erste:
                self.oeffne_gruppe(erste)
            self.meldung("✓ " + self.vs.rueck_text(self.od.rueck[-1]), bleibt=4000)
        self.ausfuehren(uebernehmen)

    def rueckgaengig(self):
        if not self.od.rueck or getattr(self, "_beschaeftigt", False):
            return
        text = self.vs.rueck_text(self.od.rueck[-1])

        def uebernehmen():
            if self.vs.rueckgaengig():
                self.liste_fuellen()
                self.oeffne_gruppe(self.gruppe)
                self.meldung("✓ " + _gf_text("rueckgaengig_text", text=text), bleibt=4000)
        self.ausfuehren(uebernehmen)

    def schreiben(self, bestaetigt=False, danach_schliessen=False):
        ids = self.vs.zu_schreiben()
        if not ids:
            messagebox.showwarning(gui_einstellungen.TITEL, _gf_text("keine_bestaetigten"), parent=self.fenster)
            return False
        fotos = {self.od.g[i]["rel"] for i in ids}
        # externe Prüfung 15.12.2026: aktuelle Sicherungs-/ExifTool-Ordner übernehmen (wie der Tag-Editor) - vorher
        # schrieb ein offenes Fenster nach einer Änderung dieser Ordner weiter mit den alten
        if not self.app.lauf.laeuft():
            fehler = gui_einstellungen.uebernehme_einstellungen(self.app.werte(), pruefe=gui_einstellungen.TAGEDITOR_PRUEFT)
            if fehler:
                messagebox.showerror(gui_einstellungen.TITEL, _gf_text("korrigieren", liste="\n- ".join(fehler)),
                                     parent=self.fenster)
                return False
        # Schritt 107: gilt unabhängig vom Modus im Reiter „Fotos taggen“ (Namen werden immer geschrieben)
        # Schritt 285: Rückfrage im Stil der Start-Rückfrage, Knopf „Schreiben“ statt „Ja“
        sicherung, farbe = gui_dialoge.sicherung_teil(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
        if not bestaetigt and not gui_dialoge.rueckfrage(
                self.fenster, _gf_text("schreiben_kopf", namen=ft_zahlen.zahl(len(ids)),
                                       fotos=_gf_text("anzahl_fotos", anzahl=len(fotos))),
                [("info", sicherung), ("klein", self.T["geschrieben_wird"] + " " + ft_sprache.text("dialoge", "neu_einlesen"))],
                ft_sprache.text("dialoge", "schreiben"), farbe=farbe):
            return False
        if self.app.lauf.laeuft():
            messagebox.showwarning(gui_einstellungen.TITEL, _gf_text("lauf_laeuft"), parent=self.fenster)
            return False
        od, vs = self.od, self.vs
        self.fenster.withdraw()                                 # während des Schreibens nichts ändern
        getattr(self, "_gross_liste", [])[:] = []               # Schritt 554: und keine Ausschnitte mehr aus diesen Fotos schneiden
        if getattr(self, "_vorladen", None):
            self._vorladen[0].join()                            # Schritt 579: kein Foto offen halten, das gleich geschrieben wird
            self._vorladen = None
        if self.gross and self.gross.winfo_exists():
            self.gross.destroy()
        def fertig():
            try:
                if danach_schliessen:
                    self.fenster.destroy()
                    self.hauptfenster_zeigen(seite=None)
                else:
                    self.fenster.deiconify()
                    self.neu_laden()
            except tk.TclError:
                pass
        self.aufgabe(lambda: gui_texte.melde_schreib_ergebnis(_gf_text("ergebnis_was"), *self.namen_schreiben(od, vs)),
                     _gf_text("aufgabe"), nach_ende=fertig)
        # Schritt 170 (Nutzer 28.11.2026: „sonst denkt man, das Programm ist abgestürzt“): das Fenster verschwindet -
        # also das Hauptfenster mit dem Fortschritt nach vorne holen. Schritt 175: ERST die Aufgabe starten (sonst
        # las eine Auffrischung beim Seitenwechsel die Gesichter-Daten, die das Schreiben ersetzt), die Seite nur
        # wechseln, wenn die sichtbare keinen Fortschritt zeigt
        self.hauptfenster_zeigen()
        return True

    def hauptfenster_zeigen(self, seite=""):
        """Hauptfenster sichtbar und vorne; zeigt die sichtbare Seite keinen Fortschritt, die eigene Seite
        („Gesichter“ bzw. „Haustiere“). seite=None: ohne Seitenwechsel."""
        gui_dialoge.hauptfenster_zeigen(self.app, getattr(self, "SEITE", "gesichter") if seite == "" else seite)

    def offene_namen_fragen(self, beim="Fenster"):
        """Schritt 88: Gibt es bestätigte, noch nicht geschriebene Namen? Dann fragen. Rückgabe: 'schreiben',
        'spaeter' (bleibt gespeichert) oder None (abbrechen). Ohne offene Namen: 'spaeter' (nichts zu tun)."""
        ids = self.vs.zu_schreiben()
        if not ids:
            return "spaeter"
        fotos = {self.od.g[i]["rel"] for i in ids}
        wer = self.T["fenster"] if beim == "Fenster" else _gf_text("wer_programm")     # beim: Schlüssel, nicht übersetzt
        text = (_gf_text("offen_namen", anzahl=len(ids), fotos=_gf_text("anzahl_fotos", anzahl=len(fotos)))
                + _gf_text("offen_rest", wer=wer, fenster_des=self.T["fenster_des"]))
        # Schritt 180 (Nutzer 28.11.2026: Fenster minimiert, Hauptfenster schließen -> „ich sehe keine Rückfrage“):
        # vorher nur nach vorne geholt, wenn es schon sichtbar war - minimiert blieb die Rückfrage mit ihm unsichtbar
        gui_dialoge.fenster_nach_vorne(self.fenster)
        return gui_dialoge.waehle_knopf(self.fenster, text, [(_gf_text("jetzt_schreiben"), "schreiben"),
                                                 (_gf_text("spaeter_gespeichert"), "spaeter"),
                                                 (ft_sprache.text("allgemein", "abbrechen"), None)],
                            kopf=_gf_text("offen_kopf"), kopf_farbe=self.BLAU,
                            symbol="question", fokus=0)

    def _bei_zerstoeren(self, e):
        """Schritt 162: Fenster zu -> Stand der Seite „Gesichter“ und Zahl-Schild in der Seitenleiste auffrischen
        (Zuordnen ändert die Zahl der offenen Gesichter). Nicht beim Beenden des Programms."""
        if e.widget is self.fenster:
            getattr(self, "_gross_liste", [])[:] = []          # Schritt 551: keine weiteren Ausschnitte schneiden
        if e.widget is not self.fenster or getattr(self.app, "beendet", False):
            return
        try:
            # Schritt 188: eigene Seite (Gesichter bzw. Haustiere); Attrappen ohne die Methode -> Gesichter
            auffrischen = getattr(self, "seite_auffrischen", None) or \
                (lambda: self.app.gesichter_status_zeigen(erzwingen=True))
            self.app.root.after(200, auffrischen)
        except (tk.TclError, AttributeError):
            pass

    def schliessen(self):
        """Schritt 88: Schließen-Kreuz des Fensters - bei offenen Namen erst fragen."""
        wahl = self.offene_namen_fragen("Fenster")
        if wahl == "schreiben":
            self.schreiben(bestaetigt=True, danach_schliessen=True)
        elif wahl == "spaeter":
            if self.gross and self.gross.winfo_exists():
                self.gross.destroy()
            self.fenster.destroy()
            # Schritt 171: auch beim normalen Schließen nach vorne - Schritt 175: ohne Seitenwechsel (riss sonst z. B.
            # während eines Laufs von „Fotos taggen“ weg)
            self.hauptfenster_zeigen(seite=None)
