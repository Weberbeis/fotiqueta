"""Fotiqueta: Fenster „Nacharbeiten“ (Schritt 205) - Konfliktkopien und übrig gebliebene Fotos aus „Ordner bereinigen“.

Teil der Oberfläche (Fotiqueta.py). Namen anderer Module werden als gui_modul.NAME angesprochen (jeder Name steht in
genau einem Modul). Die Logik steht in ft_nacharbeiten, die Texte in sprachen\\Texte_<kürzel>.json (ft_sprache,
Bereich „nacharbeiten“) - Vorbereitung auf Mehrsprachigkeit (Regel 8).
Vorlage: Prototyp Foto_tagger_Werkzeuge\\nacharbeiten_prototyp.py (Nutzer 30.11.2026).
"""
import os
import re
from datetime import datetime
import ft_zahlen
import ft_sprache
import ft_nacharbeiten as N
import dateinamen_bereinigen as db
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, messagebox, simpledialog
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = messagebox = simpledialog = None
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_stil
import gui_problemfotos


def nt(*pfad, ersatz="", **werte):
    """Text aus dem Bereich „nacharbeiten“ der Sprachdatei."""
    return ft_sprache.text("nacharbeiten", *pfad, ersatz=ersatz, **werte)


def nt_paar(*pfad):
    """[Überschrift, Zusatz] aus der Sprachdatei (z. B. Gruppen, Befunde) - leer, wenn es fehlt."""
    wert = ft_sprache.eintrag("nacharbeiten", *pfad)
    return (list(wert) + ["", ""])[:2] if isinstance(wert, list) else ["", ""]


class NacharbeitenFenster:
    """Liste links (nach Grund und Ordner), rechts zwei Vorschauen nebeneinander mit farbigem Schild, darunter
    „Warum steht das hier?“, Befund mit Empfehlung und Prüfliste; unten die Aktionen je Art."""
    VORSCHAU = (380, 230)
    FARBEN = None                      # beim ersten Fenster aus gui_stil gesetzt

    def __init__(self, app, ordner):
        S = gui_stil
        self.app, self.ordner = app, ordner
        self.eintraege, self.nach_id, self.bilder, self.vergleich, self.geprueft = [], {}, {}, {}, set()
        self.seiten = [None, None]
        NacharbeitenFenster.FARBEN = {"orange": (S.WARN, S.WARN_HELL), "gruen": (S.GRUEN, S.GRUEN_HELL),
                                      "blau": (S.AKZENT_DUNKEL, S.AKZENT_HELL), "rot": (S.ROT, S.ROT_HELL)}
        self.fenster = w = tk.Toplevel(app.root)
        w.title(f"Nacharbeiten – {ordner}")
        gui_dialoge.fenster_mittig(w, None, S.px(1320), S.px(800))
        w.minsize(1000, 600)
        S.karten_stil(w)
        _, mitte, _ = S.fenster_kopf(w, "Nacharbeiten", gui_system.symbol_pfad())
        self.info = tk.Label(mitte, font=(S.SCHRIFT, 10, "bold"), fg=S.AKZENT_DUNKEL, bg=S.KARTE, anchor="w")
        self.info.pack(anchor="w")
        self.quelle = tk.Label(mitte, font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE, anchor="w")
        self.quelle.pack(anchor="w")

        haupt = tk.Frame(w, bg=S.BG)
        haupt.pack(fill="both", expand=True, padx=S.px(10), pady=S.px(10))
        haupt.columnconfigure(0, weight=1)
        haupt.rowconfigure(1, weight=1)

        leiste = tk.Frame(haupt, bg=S.BG)
        leiste.grid(row=0, column=0, sticky="ew", pady=(0, S.px(8)))
        self.filter = tk.StringVar(value="alle")
        self.filter_knoepfe = {}
        st = ttk.Style()
        st.configure("Filter.Toolbutton", padding=(10, 4))
        st.map("Filter.Toolbutton", foreground=[("selected", S.AKZENT_DUNKEL), ("disabled", "#999999")],
               font=[("selected", (S.SCHRIFT, 9, "bold"))])
        for schl in ("alle",) + N.GRUPPEN:
            fk = ttk.Radiobutton(leiste, variable=self.filter, value=schl, style="Filter.Toolbutton", command=self.fuelle)
            fk.pack(side="left", padx=(0, 4))
            self.filter_knoepfe[schl] = fk
        self.wieder = tk.BooleanVar(value=False)
        ttk.Checkbutton(leiste, text="Abgehakte wieder einblenden", variable=self.wieder,
                        command=self.fuelle).pack(side="right")

        self.teiler = teiler = ttk.PanedWindow(haupt, orient="horizontal")
        teiler.grid(row=1, column=0, sticky="nsew")
        links = S.karte_bereich(teiler)
        links.columnconfigure(0, weight=1)
        links.rowconfigure(1, weight=1)
        # Bereichsüberschriften blau wie „Ordner“/„Gruppen“/„Vorschau“ in den anderen Fenstern (Designregel 9)
        tk.Label(links, text="Dateien zum Nacharbeiten", font=(S.SCHRIFT, 11, "bold"), fg=S.AKZENT_DUNKEL,
                 bg=S.KARTE, anchor="w").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, S.px(6)))
        schrift = tkfont.Font(w, family=S.SCHRIFT, size=10)
        st.configure("Nach.Treeview", font=(S.SCHRIFT, 10), rowheight=schrift.metrics("linespace") + S.px(8),
                     background=S.KARTE, fieldbackground=S.KARTE)
        st.map("Nach.Treeview", background=[("selected", S.AKZENT_HELL)], foreground=[("selected", S.AKZENT_DUNKEL)])
        self.baum = baum = ttk.Treeview(links, show="tree", style="Nach.Treeview", selectmode="extended")
        baum.tag_configure("gruppe", font=(S.SCHRIFT, 10, "bold"), foreground=S.AKZENT_DUNKEL)
        # Ordner wie im Tag-Editor: blaues Symbol, dunkle Schrift (Nutzer 27.11. und 30.11.2026: „so blass“ - nie grau)
        baum.tag_configure("ordner", foreground=S.TEXT)
        self.ordner_bild = S.ordner_symbol()
        baum.tag_configure("abgehakt", foreground=S.HELLGRAU)
        rollen = ttk.Scrollbar(links, orient="vertical", command=baum.yview, style="Duenn.Vertical.TScrollbar")
        baum.configure(yscrollcommand=S.rollbalken_bei_bedarf(rollen))
        baum.grid(row=1, column=0, sticky="nsew")
        rollen.grid(row=1, column=1, sticky="ns")
        teiler.add(links, weight=2)

        rechts = S.karte_bereich(teiler)
        rechts.columnconfigure(0, weight=1)
        rechts.columnconfigure(1, weight=1)
        rechts.rowconfigure(5, weight=1)
        tk.Label(rechts, text="Vorschau & Befund", font=(S.SCHRIFT, 11, "bold"), fg=S.AKZENT_DUNKEL, bg=S.KARTE,
                 anchor="w").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, S.px(6)))
        self.titel = [tk.Label(rechts, font=(S.SCHRIFT, 10, "bold"), bg=S.KARTE, padx=S.px(12), pady=S.px(3))
                      for _ in range(2)]
        # ohne feste width/height: ohne Bild zählt tkinter sie in ZEICHEN - das ergab eine riesige leere Fläche
        # (Nutzer 30.11.2026, Klick auf einen Ordner); leere Vorschauen werden ausgeblendet (setze_seite)
        self.bild = [tk.Label(rechts, bg=S.BG, cursor="hand2") for _ in range(2)]
        self.unter = [tk.Label(rechts, font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, justify="center") for _ in range(2)]
        self.zusatz = [tk.Label(rechts, font=(S.SCHRIFT, 9, "bold"), fg=S.WARN, bg=S.KARTE, justify="center")
                       for _ in range(2)]
        for i in range(2):
            self.titel[i].grid(row=1, column=i, pady=(0, 4))
            self.bild[i].grid(row=2, column=i, padx=4)
            self.unter[i].grid(row=3, column=i, pady=(4, 0))
            self.zusatz[i].grid(row=4, column=i, pady=(0, 6))
            self.bild[i].bind("<Double-1>", lambda e, i=i: self.oeffne_seite(i))
        self.details = d = tk.Text(rechts, height=9, wrap="word", font=(S.SCHRIFT, 10), relief="flat", bg=S.KARTE,
                                   fg=S.TEXT, highlightthickness=0, tabs=(S.px(250),), spacing1=2)
        for tag, opt in (("titel", {"font": (S.SCHRIFT, 10, "bold")}),
                         # Abschnittsüberschriften wie überall im Programm fett im Akzent-Blau (Nutzer 30.11.2026)
                         ("abschnitt", {"font": (S.SCHRIFT, 10, "bold"), "foreground": S.AKZENT_DUNKEL}), ("gut", {"foreground": S.GRUEN}),
                         ("warn", {"foreground": S.WARN}), ("rot", {"foreground": S.ROT}),
                         ("grau", {"foreground": S.GRAU}), ("gross", {"font": (S.SCHRIFT, 11, "bold")}),
                         ("wert", {"lmargin2": S.px(250)}), ("blau", {"foreground": S.AKZENT_DUNKEL}),
                         ("empf", {"font": (S.SCHRIFT, 10, "bold"), "foreground": S.AKZENT_DUNKEL,
                                   "background": S.AKZENT_HELL, "lmargin1": 6, "lmargin2": 6, "rmargin": 6})):
            d.tag_configure(tag, **opt)
        d.grid(row=5, column=0, columnspan=2, sticky="nsew")
        rb = ttk.Scrollbar(rechts, orient="vertical", command=d.yview, style="Duenn.Vertical.TScrollbar")
        rb.grid(row=5, column=2, sticky="ns")
        d.configure(yscrollcommand=S.rollbalken_bei_bedarf(rb))
        teiler.add(rechts, weight=3)

        unten = tk.Frame(haupt, bg=S.BG)
        unten.grid(row=2, column=0, sticky="ew", pady=(S.px(8), 0))
        self.aktionen = tk.Frame(unten, bg=S.BG)
        self.aktionen.pack(side="left")
        S.Knopf(unten, "Schließen", self.schliessen).pack(side="right")
        S.Knopf(unten, "Neu einlesen", self.neu_laden).pack(side="right", padx=(0, 8))
        tk.Label(haupt, bg=S.BG, fg=S.GRAU, font=(S.SCHRIFT, 8), anchor="w",
                 text="Doppelklick auf ein Bild öffnet es · Leertaste: abhaken · Entf: in den Papierkorb · "
                      "Strg/Umschalt: mehrere markieren · Umbenennungen: „Letzte Umbenennung rückgängig“"
                 ).grid(row=3, column=0, sticky="w", pady=(6, 0))

        baum.bind("<<TreeviewSelect>>", self.zeige)
        baum.bind("<space>", lambda e: self.abhaken())
        baum.bind("<Delete>", lambda e: self.papierkorb())
        baum.bind("<Double-1>", lambda e: self.oeffne_seite(0) if baum.identify_row(e.y) in self.nach_id else None)
        w.bind("<Escape>", lambda e: self.schliessen())
        w.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.neu_laden()
        w.after(300, lambda: teiler.sashpos(0, S.px(430)) if w.winfo_exists() else None)

    # ---------- Daten / Liste ----------
    def neu_laden(self, ordner=None):
        if ordner:
            self.ordner = ordner
            self.fenster.title(f"Nacharbeiten – {ordner}")
        self.fenster.configure(cursor="watch")
        self.fenster.update_idletasks()
        try:
            self.eintraege = N.lade_eintraege(self.ordner)
            self.geprueft = N.lade_geprueft(self.ordner)
        finally:
            self.fenster.configure(cursor="")
        self.vergleich.clear()
        self.bilder.clear()
        ablage = db.ablage(self.ordner, anlegen=False)
        zeiten = [os.path.getmtime(os.path.join(ablage, n)) for n in ("Konfliktkopien.csv", "Nicht_umbenannt.csv")
                  if os.path.isfile(os.path.join(ablage, n))]
        self.quelle.configure(text=(f"Aus dem letzten Plan von „Ordner bereinigen“ "
                                    f"({datetime.fromtimestamp(max(zeiten)):%d.%m.%Y %H:%M}) · bereits erledigte "
                                    f"Dateien fallen weg") if zeiten else
                              "Noch keine Listen – zuerst unter „Ordner bereinigen“ einen Plan erstellen.")
        self.fuelle()

    def wurzel_rel(self, ordner):
        try:
            rel = os.path.relpath(ordner, self.ordner)
        except ValueError:
            return ordner
        return ordner if rel.startswith("..") else ("(Bilderordner)" if rel == "." else rel)

    def ist_geprueft(self, e):
        return N.schluessel(e["pfad"]) in self.geprueft

    def anzeige_name(self, e):
        """Konfliktkopie kurz: „Originalname · Namenskonflikt am 13.01.2026“ statt des langen Sync-Namens."""
        if e["gruppe"] != "konflikt":
            return e["datei"]
        w = N.konflikt_warum(e["datei"])
        name = os.path.basename(e.get("original") or N.ohne_zusatz(e["datei"]))
        if not w:
            return name
        programm, art, _, _, datum = w
        erstes = (ft_sprache.eintrag("konfliktkopien") or [{}])[0].get("programm", "")
        vorn = "" if programm == erstes else f"{programm}: "
        return f"{name}  ·  {vorn}{art}{N.am_text(N.erkenne_konflikt(os.path.splitext(e['datei'])[0])[1])}"

    def fuelle(self):
        z = ft_zahlen.zahl
        vorher = {self.nach_id[i]["pfad"] for i in self.baum.selection() if i in self.nach_id}
        self.baum.delete(*self.baum.get_children())
        self.nach_id.clear()
        self.knoten = {}                               # Gruppen- und Ordnerzeilen -> Übersicht beim Anklicken
        sichtbar = [e for e in self.eintraege if self.wieder.get() or not self.ist_geprueft(e)]
        offen = sum(1 for e in self.eintraege if not self.ist_geprueft(e))
        abgehakt = len(self.eintraege) - offen
        self.info.configure(text=f"{z(offen)} {'Datei' if offen == 1 else 'Dateien'} zum Nacharbeiten"
                                 + (f", {z(abgehakt)} abgehakt" if abgehakt else ""))
        self.filter_knoepfe["alle"].configure(text=f"Alle ({z(len(sichtbar))})")
        for g in N.GRUPPEN:
            n = sum(1 for e in sichtbar if e["gruppe"] == g)
            self.filter_knoepfe[g].configure(text=f"{nt_paar('gruppen', g)[1] or g} ({z(n)})",
                                             state="normal" if n else "disabled")
            if not n and self.filter.get() == g:
                self.filter.set("alle")
        auswahl = []
        for g in N.GRUPPEN:
            if self.filter.get() not in ("alle", g):
                continue
            teil = [e for e in sichtbar if e["gruppe"] == g]
            if not teil:
                continue
            gk = self.baum.insert("", "end", text=f"{nt_paar('gruppen', g)[0] or g} ({z(len(teil))})", open=True,
                                  tags=("gruppe",))
            self.knoten[gk] = (g, None, teil)
            je_ordner = {}
            for e in teil:
                je_ordner.setdefault(e["ordner"], []).append(e)
            for ordner in sorted(je_ordner, key=str.lower):
                ok = self.baum.insert(gk, "end", text=self.wurzel_rel(ordner), open=True, tags=("ordner",),
                                      image=self.ordner_bild or "")
                self.knoten[ok] = (g, ordner, je_ordner[ordner])
                for e in sorted(je_ordner[ordner], key=lambda x: x["datei"].lower()):
                    i = self.baum.insert(ok, "end", text=self.anzeige_name(e) + ("   ✓ geprüft" if self.ist_geprueft(e)
                                                                                else ""),
                                         tags=("abgehakt",) if self.ist_geprueft(e) else ())
                    self.nach_id[i] = e
                    if e["pfad"] in vorher:
                        auswahl.append(i)
        erstes = not auswahl
        if not auswahl and self.nach_id:
            auswahl = [next(iter(self.nach_id))]
        if auswahl:
            self.baum.selection_set(auswahl)
            self.baum.focus(auswahl[0])
            if erstes:
                self.baum.yview_moveto(0)
            else:
                self.baum.see(auswahl[0])
        self.zeige()

    def markierte(self):
        return [self.nach_id[i] for i in self.baum.selection() if i in self.nach_id]

    # ---------- Anzeige ----------
    def vorschau(self, pfad):
        if pfad not in self.bilder:
            try:
                from PIL import Image, ImageOps, ImageTk
                with Image.open(pfad) as roh:
                    roh.draft("RGB", (self.VORSCHAU[0] * 2, self.VORSCHAU[1] * 2))
                    b = ImageOps.exif_transpose(roh)
                    b.thumbnail((gui_stil.px(self.VORSCHAU[0]), gui_stil.px(self.VORSCHAU[1])))
                    self.bilder[pfad] = ImageTk.PhotoImage(b)
            except Exception:
                self.bilder[pfad] = None
        return self.bilder[pfad]

    def setze_seite(self, i, titel, pfad, unter="", zusatz="", farbe="blau"):
        """Überschrift als farbiges Schild (Nutzer 30.11.2026), Vorschau, Name/Größe/Datum, Zusatz in Orange."""
        fg, bg = self.FARBEN[farbe] if titel else (gui_stil.TEXT, gui_stil.KARTE)
        self.titel[i].configure(text=titel, fg=fg, bg=bg)
        self.zusatz[i].configure(text=zusatz)
        self.seiten[i] = pfad
        b = self.vorschau(pfad) if pfad else None
        self.bild[i].configure(image=b or "", text="" if (b or not pfad) else "keine Vorschau möglich",
                               padx=0 if b else gui_stil.px(20), pady=0 if b else gui_stil.px(20))
        self.unter[i].configure(text=unter)
        for w in (self.titel[i], self.bild[i], self.unter[i], self.zusatz[i]):
            w.grid() if (pfad or titel or unter) else w.grid_remove()

    @staticmethod
    def datei_info(pfad, name=None):
        try:
            return (f"{name or os.path.basename(pfad)}\n{ft_zahlen.zahl(os.path.getsize(pfad))} Bytes · geändert "
                    f"{datetime.fromtimestamp(os.path.getmtime(pfad)):%d.%m.%Y %H:%M}")
        except OSError:
            return name or os.path.basename(pfad)

    def _vergleich(self, a, b):
        schl = (a, b)
        if schl not in self.vergleich:
            self.fenster.configure(cursor="watch")
            self.fenster.update_idletasks()      # nicht update(): das würde zeige() mitten hinein erneut starten
            try:
                self.vergleich[schl] = N.vergleiche(a, b)
            except Exception:
                self.vergleich[schl] = None
            finally:
                self.fenster.configure(cursor="")
        return self.vergleich[schl]

    def zeige(self, _=None):
        self.seiten = [None, None]
        m = self.markierte()
        d = self.details
        d.configure(state="normal")
        d.delete("1.0", "end")
        for k in self.aktionen.winfo_children():
            k.destroy()
        if not m:
            for i in range(2):
                self.setze_seite(i, "", None)
            auswahl = [i for i in self.baum.selection() if i in getattr(self, "knoten", {})]
            if auswahl:
                self.zeige_uebersicht(d, *self.knoten[auswahl[0]])
            d.configure(state="disabled")
            return
        e = m[0]
        if e["gruppe"] == "konflikt":
            self.zeige_konflikt(e, d)
        elif e["gruppe"] == "serie":
            self.zeige_serie(e, d)
        else:
            self.setze_seite(0, "Foto", e["pfad"], self.datei_info(e["pfad"]))
            self.setze_seite(1, "", None)
            d.insert("end", e["grund"] + "\n", ("gross", "warn"))
            d.insert("end", nt("warum_titel", ersatz="Warum steht das hier?") + "  ", "abschnitt")
            d.insert("end", N.warum(e["art"] if e["gruppe"] == "anderes" else e["gruppe"]) + "\n", "grau")
            liste = [("Umbenennen …", self.umbenennen, "primaer", "Neuen Namen eingeben (Vorschlag: bereinigter Name). "
                      "Rückgängig mit „Letzte Umbenennung rückgängig“.")] if e["gruppe"] == "ohne_datum" else []
            self.knoepfe(liste + [("In den Papierkorb", self.papierkorb, "gefahr",
                                   "Markierte Dateien in den Windows-Papierkorb (dort wiederherstellbar).")])
        if len(m) > 1:
            d.insert("end", f"\n\n{ft_zahlen.zahl(len(m))} Dateien markiert – Abhaken, Explorer und Papierkorb gelten "
                            "für alle.", "warn")
        d.configure(state="disabled")

    def zeige_uebersicht(self, d, gruppe, ordner, eintraege):
        """Klick auf eine Gruppe oder einen Ordner (Nutzer 30.11.2026: „kommt gar nichts“): was darin liegt, mit
        Erklärung - und für Ordner „Ordner im Explorer öffnen“."""
        z = ft_zahlen.zahl
        titel = nt_paar("gruppen", gruppe)[0] or gruppe
        if ordner and self.ordner_bild:
            d.image_create("end", image=self.ordner_bild, padx=2)
        d.insert("end", (f" {self.wurzel_rel(ordner)}" if ordner else titel) + "\n", ("gross", "blau"))
        d.insert("end", f"{z(len(eintraege))} {'Datei' if len(eintraege) == 1 else 'Dateien'}"
                        + (f" – {titel}" if ordner else "") + "\n\n", "grau")
        for e in sorted(eintraege, key=lambda x: x["datei"].lower())[:30]:
            d.insert("end", "  " + self.anzeige_name(e) + (f"   ({self.wurzel_rel(e['ordner'])})" if not ordner else "")
                     + "\n", "wert")
        if len(eintraege) > 30:
            d.insert("end", f"  … und {z(len(eintraege) - 30)} weitere\n", "grau")
        d.insert("end", "\n")
        d.insert("end", " Eine Datei links anklicken, um sie anzusehen und zu bearbeiten. \n", "empf")
        if ordner:
            gui_stil.Knopf(self.aktionen, "Ordner im Explorer öffnen", lambda: gui_system.oeffne(ordner),
                           hinweis="Öffnet diesen Ordner im Windows-Explorer.").pack(side="left", padx=(0, 8))

    def pruefliste(self, d, v, namen, werte_zeigen=True, tags_namen=("nur in der Kopie", "nur im Original")):
        kurz = lambda t: (t[:160] + "…") if len(t) > 160 else t
        for name, gleich, wert in v["pruefung"]:
            if name not in namen:
                continue
            d.insert("end", f"  {nt('pruefliste', name, ersatz=name)}\t")
            if gleich is None:
                d.insert("end", "–  in beiden nicht vorhanden\n", "grau")
                continue
            d.insert("end", "✓ gleich" if gleich else "✗ verschieden", "gut" if gleich else "rot")
            if name == "masse" and wert:
                d.insert("end", f"   ({wert})", "grau")
            elif name == "bytes" and not gleich:
                d.insert("end", f"   ({ft_zahlen.zahl(wert[0])} / {ft_zahlen.zahl(wert[1])} Bytes)", "grau")
            d.insert("end", "\n")
            if gleich or not werte_zeigen:
                continue
            if name == "tags":                      # nur die abweichenden Tags nennen
                for titel, liste in zip(tags_namen, (v["nur_a"], v["nur_b"])):
                    if liste:
                        d.insert("end", f"      {titel}:\t", "titel")
                        d.insert("end", ", ".join(liste[:20]) + "\n", "wert")
            elif name in v["werte"]:
                for titel, w in zip(("Kopie", "Original"), v["werte"][name]):
                    d.insert("end", f"      {titel}:\t", "titel")
                    d.insert("end", (kurz(" | ".join(w)) if w else "(leer)") + "\n", "wert")

    def zeige_konflikt(self, e, d):
        orig = e.get("original")
        da = bool(orig and os.path.isfile(orig))
        w = N.konflikt_warum(e["datei"])
        info = self.datei_info(e["pfad"], N.ohne_zusatz(e["datei"]))
        erstes = (ft_sprache.eintrag("konfliktkopien") or [{}])[0].get("programm", "")
        titel = "Konfliktkopie" + (f" ({w[0]})" if w and w[0] != erstes else "")
        self.setze_seite(0, titel, e["pfad"], info, f"Zusatz: {w[2]}" if w else "", farbe="orange")
        self.setze_seite(1, "Original" if da else "Original fehlt", orig if da else None,
                         self.datei_info(orig) if da else os.path.basename(orig or ""), farbe="gruen" if da else "rot")
        d.insert("end", nt("warum_titel", ersatz="Warum steht das hier?") + "  ", "abschnitt")
        if w:
            d.insert("end", w[3] + "\n\n", "grau")
        knoepfe = []
        if not da:
            kopf, empf = nt_paar("befund", "original_fehlt")
            d.insert("end", kopf + "\n", ("gross", "rot"))
            d.insert("end", N.warum("original_fehlt", original=os.path.basename(orig or "")) + "\n", "grau")
            d.insert("end", " " + empf + " \n", "empf")
            self.knoepfe([("Kopie behalten", self.kopie_behalten, "primaer",
                           "Die Kopie bekommt den Namen des Originals."),
                          ("In den Papierkorb", self.papierkorb, "gefahr", None)])
            return
        v = self._vergleich(e["pfad"], orig)
        if not v:
            d.insert("end", "Vergleich nicht möglich – bitte beide Dateien öffnen und ansehen.\n", "warn")
        else:
            kopf, empf = nt_paar("befund", v["art"])
            farbe = {"identisch": "gut", "technisch": "gut", "metadaten": "warn"}.get(v["art"], "rot")
            d.insert("end", kopf + "\n", ("gross", farbe))
            d.insert("end", " " + empf + " \n\n", "empf")
            self.pruefliste(d, v, ("bild", "masse", "bytes", "datum", "tags", "beschreibung", "ort", "personen",
                                   "bewertung"))
            if v["art"] == "technisch":
                d.insert("end", "\n" + nt("technisch", anzahl=len(v["technisch"]),
                                         beispiele=", ".join(v["technisch"][:3])) + "\n", "grau")
            elif v["technisch"]:
                d.insert("end", "\n" + nt("technisch_auch", anzahl=len(v["technisch"])) + "\n", "grau")
            d.insert("end", nt("neuer", v["neuer"]) + "\n", "grau")
        haupt = not v or v["art"] in ("identisch", "technisch", "metadaten")
        knoepfe += [("Kopie löschen", self.kopie_loeschen, "primaer" if haupt else "sekundaer",
                     "Die Konfliktkopie in den Papierkorb – das Original bleibt."),
                    ("Kopie statt Original behalten", self.kopie_behalten, "sekundaer",
                     "Das Original in den Papierkorb, die Kopie bekommt seinen Namen."),
                    ("Beide behalten", self.beide_behalten, "sekundaer",
                     f"Die Kopie bekommt einen eigenen Namen ({N.beide_name(e)}).")]
        self.knoepfe(knoepfe)

    def zeige_serie(self, e, d):
        p = e.get("partner") or []
        self.setze_seite(0, "Dieses Foto", e["pfad"], self.datei_info(e["pfad"]))
        self.setze_seite(1, "Gleiche Sekunde" + (f" (+{len(p) - 1} weitere)" if len(p) > 1 else ""),
                         p[0]["pfad"] if p else None, self.datei_info(p[0]["pfad"]) if p else "")
        t = re.match(r"(\d{4}):(\d{2}):(\d{2}) (\d{2}:\d{2}:\d{2})", e.get("datum", ""))
        wann = f"{t.group(3)}.{t.group(2)}.{t.group(1)} {t.group(4)}" if t else "?"
        d.insert("end", nt("warum_titel", ersatz="Warum steht das hier?") + "  ", "abschnitt")
        d.insert("end", N.warum("serie", anzahl=len(p) + 1, wann=wann) + "\n\n", "grau")
        if p:
            v = self._vergleich(e["pfad"], p[0]["pfad"])
            if v:
                art = "doppelt" if v["art"] in ("identisch", "technisch") else "serie"
                kopf, empf = nt_paar("befund", art)
                d.insert("end", kopf + "\n", ("gross", "rot" if art == "doppelt" else "warn"))
                d.insert("end", " " + empf + " \n\n", "empf")
                self.pruefliste(d, v, ("bild", "tags", "beschreibung"), werte_zeigen=False)
        if e.get("vorschlag"):
            d.insert("end", "\nNeue Namen bei „Trotzdem nach Datum umbenennen“:\n", "abschnitt")
            for x in [e] + p:
                d.insert("end", f"  {x['datei']}\t→  ")
                d.insert("end", x.get("vorschlag") or "?", ("titel", "blau"))
                d.insert("end", (f"   (Bruchteil {x['subsek']})" if x.get("subsek") else "") + "\n", "grau")
            d.insert("end", "Reihenfolge nach Sekundenbruchteil, sonst nach Dateiname.\n", "grau")
        self.knoepfe(([("Trotzdem nach Datum umbenennen", self.serie_umbenennen, "primaer",
                        "Alle Fotos dieser Sekunde bekommen den Datumsnamen mit „_1“, „_2“ … (Liste oben). "
                        "Rückgängig mit „Letzte Umbenennung rückgängig“.")] if e.get("vorschlag") else [])
                     + [("In den Papierkorb", self.papierkorb, "gefahr",
                         "Markierte Fotos in den Windows-Papierkorb (dort wiederherstellbar).")])

    def knoepfe(self, liste):
        S = gui_stil
        for text, befehl, art, hinweis in liste:
            S.Knopf(self.aktionen, text, befehl, art=art, hinweis=hinweis).pack(side="left", padx=(0, 8))
        for text, befehl, hinweis in (("Öffnen", lambda: self.oeffne_seite(0), "Im Standard-Bildprogramm öffnen."),
                                      ("Im Explorer zeigen", self.explorer, "Ordner öffnen und die Datei markieren."),
                                      ("Als geprüft abhaken", self.abhaken,
                                       "Nicht mehr anzeigen (Leertaste). Noch einmal drücken nimmt es zurück.")):
            # umrandete Knöpfe wie in Problemfotos/Tag-Editor (Designregel 9) - nicht als blaue Link-Schrift
            S.Knopf(self.aktionen, text, befehl, hinweis=hinweis).pack(side="left", padx=(0, 8))

    # ---------- Aktionen ----------
    def oeffne_seite(self, i):
        if self.seiten[i]:
            gui_system.oeffne(self.seiten[i])

    def explorer(self):
        m = self.markierte()
        if m:
            gui_problemfotos.im_explorer_zeigen([e["pfad"] for e in m])

    def abhaken(self):
        m = self.markierte()
        if not m:
            return
        alle = all(self.ist_geprueft(e) for e in m)
        for e in m:
            (self.geprueft.discard if alle else self.geprueft.add)(N.schluessel(e["pfad"]))
        try:
            N.speichere_geprueft(self.ordner, self.geprueft)
        except OSError as ex:
            messagebox.showerror(gui_einstellungen.TITEL, f"Konnte nicht gespeichert werden:\n{ex}", parent=self.fenster)
        self.fuelle()
        self._seite_auffrischen()

    def _darf(self):
        if getattr(self.app, "lauf", None) and self.app.lauf.laeuft():
            messagebox.showinfo(gui_einstellungen.TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig "
                                                         "ist.", parent=self.fenster)
            return False
        return True

    def _fragen(self, text):
        return messagebox.askyesno(gui_einstellungen.TITEL, text, parent=self.fenster, icon="warning")

    def _fertig(self, erledigt, fehler):
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, "Nicht alles hat geklappt:\n\n" + "\n".join(fehler[:10]),
                                 parent=self.fenster)
        self.neu_laden()
        self._seite_auffrischen()

    def _seite_auffrischen(self):
        if hasattr(self.app, "uebrig_zeigen"):
            try:
                self.app.uebrig_zeigen()
            except tk.TclError:
                pass

    def kopie_loeschen(self):
        m = [e for e in self.markierte() if e["gruppe"] == "konflikt"]
        if not m or not self._darf():
            return
        namen = "\n".join(e["datei"] for e in m[:8]) + ("\n…" if len(m) > 8 else "")
        if self._fragen(f"{ft_zahlen.zahl(len(m))} Konfliktkopie(n) in den Papierkorb verschieben?\n\n{namen}\n\n"
                        "Die Originale bleiben. Aus dem Papierkorb lassen sie sich wiederherstellen."):
            self._fertig(*N.papierkorb([e["pfad"] for e in m]))

    def kopie_behalten(self):
        e = next(iter(self.markierte()), None)
        if not e or e["gruppe"] != "konflikt" or not self._darf():
            return
        o = os.path.basename(e.get("original") or N.ohne_zusatz(e["datei"]))
        da = bool(e.get("original") and os.path.isfile(e["original"]))
        text = (f"1. Das Original „{o}“ kommt in den Papierkorb.\n2. „{e['datei']}“ bekommt den Namen „{o}“."
                if da else f"„{e['datei']}“ bekommt den Namen „{o}“.")
        if self._fragen(f"Kopie behalten?\n\n{text}\n\nDas Original lässt sich aus dem Papierkorb wiederherstellen, "
                        "die Umbenennung mit „Letzte Umbenennung rückgängig“ zurücknehmen."):
            self._fertig(*N.kopie_behalten(self.ordner, e))

    def beide_behalten(self):
        e = next(iter(self.markierte()), None)
        if not e or e["gruppe"] != "konflikt" or not self._darf():
            return
        neu = N.beide_name(e)
        if self._fragen(f"Beide behalten?\n\n„{e['datei']}“\nbekommt den Namen\n„{neu}“.\n\nDas Original bleibt "
                        "unverändert. Rückgängig mit „Letzte Umbenennung rückgängig“."):
            self._fertig(*N.umbenennen(self.ordner, [(e["ordner"], e["datei"], neu)]))

    def serie_umbenennen(self):
        e = next(iter(self.markierte()), None)
        if not e or e["gruppe"] != "serie" or not self._darf():
            return
        zeilen = "\n".join(f"{x['datei']}  →  {x.get('vorschlag')}" for x in [e] + (e.get("partner") or []))
        if self._fragen(f"Nach Aufnahmedatum umbenennen?\n\n{zeilen}\n\nRückgängig mit „Letzte Umbenennung "
                        "rückgängig“."):
            self._fertig(*N.serie_umbenennen(self.ordner, e))

    def umbenennen(self):
        e = next(iter(self.markierte()), None)
        if not e or not self._darf():
            return
        basis, ext = os.path.splitext(e["datei"])
        neu = simpledialog.askstring(gui_einstellungen.TITEL, f"Neuer Name für „{e['datei']}“ (ohne „{ext}“):",
                                     initialvalue=db.neuer_basisname(basis)[0], parent=self.fenster)
        if not neu:
            return
        neu = neu.strip()
        if neu.lower().endswith(ext.lower()):
            neu = neu[:-len(ext)]
        fehler = N.name_pruefen(neu)
        if fehler:
            messagebox.showerror(gui_einstellungen.TITEL, fehler, parent=self.fenster)
            return
        self._fertig(*N.umbenennen(self.ordner, [(e["ordner"], e["datei"], neu + ext)]))

    def papierkorb(self):
        m = self.markierte()
        if not m or not self._darf():
            return
        namen = "\n".join(e["datei"] for e in m[:8]) + ("\n…" if len(m) > 8 else "")
        if self._fragen(f"{ft_zahlen.zahl(len(m))} Datei(en) in den Papierkorb verschieben?\n\n{namen}\n\n"
                        "Aus dem Papierkorb lassen sie sich wiederherstellen."):
            self._fertig(*N.papierkorb([e["pfad"] for e in m]))

    def schliessen(self):
        self.fenster.destroy()
        if getattr(self.app, "nacharbeiten_fenster", None) is self:
            self.app.nacharbeiten_fenster = None
