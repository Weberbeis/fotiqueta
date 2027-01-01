"""Fotiqueta: Seite „Alben“ unter NACHARBEIT (Schritt 340).

Nutzer 13.12.2026: „hier unter ‚Nacharbeit‘ noch ‚Alben‘ hinzufügen?“ – Vorschlag angenommen: eine SCHLANKE Seite, kein
zweiter Editor. Zuordnen, Album zeigen und Exportieren bleiben im Tag-Editor (Fenster „Alben“: Fotos sehen und
auswählen, Vormerken, Sicherung) – die Seite erklärt kurz, was ein Album ist, zeigt die Alben für ganze Ordner (aus den
Ordner-Angaben, ohne Fotos zu lesen) und führt mit zwei Knöpfen dorthin. Das Zahl-Schild in der Seitenleiste nennt die
Zahl dieser Alben (ermittelt im Hintergrund zusammen mit dem Stand der Workflow-Schritte, gui_haupt).

Teil des Hauptfensters (App erbt SeiteAlben) - Namen eindeutig (test_v71).
"""
import ft_sprache
import ft_alben
try:
    import tkinter as tk
except ImportError:                       # Tests ohne Oberfläche
    tk = None
import gui_stil
import gui_dialoge


def _sa_text(*pfad, **werte):
    """Texte der Seite „Alben“ (sprachen\\<kürzel>\\seite_alben.json)."""
    return ft_sprache.text("seite_alben", *pfad, **werte)


ALBEN_ORDNER_ZEICHEN = 32         # längere Ordnernamen vorne gekürzt („…Urlaub/Venezuela 2019“)
ALBEN_SEITE_ZEILEN = 6          # so viele Ordner mit Alben auf der Seite, der Rest als „und N weitere“


class SeiteAlben:
    """Seite „Alben“ des Hauptfensters (Schritt 340)."""

    def baue_seite_alben(self):
        S = gui_stil
        a = self.ansicht("alben")
        rb = gui_stil.Rollbereich(a)
        rb.pack(fill="both", expand=True, padx=(S.px(24), S.px(16)), pady=(0, S.px(10)))
        # 1) Was ein Album ist - und der Weg zum Bearbeiten (Tag-Editor, Fenster „Alben“)
        k = gui_stil.karte(rb.inhalt, _sa_text("was", "titel"), untertitel=_sa_text("was", "untertitel"))
        k.pack(fill="x", pady=(0, S.px(12)))
        for nr in (1, 2, 3):
            z = tk.Frame(k.innen, bg=S.KARTE)
            z.pack(fill="x", pady=(0, S.px(4)))
            tk.Label(z, text="•", font=(S.SCHRIFT, 9, "bold"), fg=S.GRAU, bg=S.KARTE, width=2, anchor="e").pack(
                side="left", anchor="n", padx=(0, S.px(8)))
            tk.Label(z, text=_sa_text("was", f"punkt{nr}"), font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE,
                     justify="left", anchor="w", wraplength=S.px(720)).pack(side="left", fill="x")
        reihe = tk.Frame(k.innen, bg=S.KARTE)
        reihe.pack(anchor="w", fill="x", pady=(S.px(8), 0))
        self.alben_knopf_editor = gui_stil.Knopf(reihe, _sa_text("knoepfe", "editor", "text"), self.alben_im_tageditor,
                                                 art="primaer", hinweis=_sa_text("knoepfe", "editor", "hinweis"))
        self.alben_knopf_editor.pack(side="left")
        # Schritt 371: „Fotos je Album“ steht im Inhaltsverzeichnis. Schritt 560: führt auf seine Seite
        self.alben_verzeichnis_knopf = gui_stil.Knopf(reihe, _sa_text("knoepfe", "verzeichnis", "text"),
                                                      lambda: self.zeige_seite("verzeichnis"), art="leise",
                                                      hinweis=_sa_text("knoepfe", "verzeichnis", "hinweis"), grund=S.KARTE)
        self.alben_verzeichnis_knopf.pack(side="left", padx=(S.px(12), 0))
        # 2) Alben für ganze Ordner (Ordner-Angaben) - ohne Fotos zu lesen
        k2 = gui_stil.karte(rb.inhalt, _sa_text("ordner", "titel"), untertitel=_sa_text("ordner", "untertitel"))
        k2.pack(fill="x", pady=(0, S.px(12)))
        self.alben_liste_rahmen = tk.Frame(k2.innen, bg=S.KARTE)
        self.alben_liste_rahmen.pack(fill="x")
        self.alben_ordner_symbol = S.ordner_symbol()
        gui_stil.Knopf(k2.innen, _sa_text("knoepfe", "ordner", "text"), self.ordner_angaben_oeffnen, art="sekundaer",
                       hinweis=_sa_text("knoepfe", "ordner", "hinweis")).pack(anchor="w", pady=(S.px(8), 0))
        self.alben_liste_zeigen(None)

    def alben_liste_zeigen(self, eintraege, offen=()):
        """Liste „Alben für ganze Ordner“ füllen; None = wird noch ermittelt. Setzt auch das Zahl-Schild.
        Schritt 402: offen = ft_alben.alben_offen_aus_angaben - Änderungen, die noch nicht in den Fotos stehen: gelbes
        „!“ in der Seitenleiste, gelbe Zeile über der Liste, Herausgenommenes rot durchgestrichen."""
        S = gui_stil
        r = getattr(self, "alben_liste_rahmen", None)
        if r is None:
            return
        try:
            for w in r.winfo_children():
                w.destroy()
        except tk.TclError:
            return
        if eintraege is None:
            tk.Label(r, text=_sa_text("ordner", "laeuft"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE).pack(anchor="w")
            return
        self.setze_nav_zahl("alben", ft_alben.alben_anzahl(eintraege),
                            offen=_sa_text("ordner", "offen_hinweis") if offen else "")
        if offen:
            # Schritt 404 (Nutzer 16.12.2026: „sieht aber ‚komisch‘ aus“): nur so breit wie der Satz, ohne Rand und Block
            kasten = tk.Frame(r, bg=S.GELB_HELL)
            kasten.pack(anchor="w", pady=(0, S.px(8)))
            tk.Label(kasten, text="!", font=(S.SCHRIFT, 9, "bold"), fg=S.GELB_SCHRIFT, bg=S.GELB_HELL).pack(
                side="left", anchor="n", padx=(S.px(10), S.px(8)), pady=S.px(5))
            tk.Label(kasten, text=_sa_text("ordner", "offen"), font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.GELB_HELL,
                     justify="left", anchor="w", wraplength=S.px(700)).pack(side="left", padx=(0, S.px(12)), pady=S.px(5))
        weg_von = dict(offen)
        da = {rel for rel, _ in eintraege}
        eintraege = list(eintraege) + [(rel, []) for rel, weg in offen if weg and rel not in da]
        # Schritt 425 (Code-Durchsicht): Ordner mit offenen Änderungen zuerst - die Liste zeigt nur die ersten; stand der
        # betroffene weiter unten, sagte die gelbe Zeile „Änderungen offen“, zu sehen war er nicht
        eintraege.sort(key=lambda e: e[0] not in weg_von)
        if not eintraege:
            tk.Label(r, text=_sa_text("ordner", "keine"), font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, justify="left",
                     wraplength=S.px(720)).pack(anchor="w")
            return
        # Nutzer 13.12.2026 („gut gesehen“): Ordner in einer festen Spalte, die Chips bündig untereinander; lange
        # Ordnernamen gekürzt (voller Pfad als Hinweis)
        tabelle = tk.Frame(r, bg=S.KARTE)
        tabelle.pack(fill="x")
        tabelle.columnconfigure(2, weight=1)
        for z, (rel, alben) in enumerate(eintraege[:ALBEN_SEITE_ZEILEN]):
            tk.Label(tabelle, image=self.alben_ordner_symbol, bg=S.KARTE).grid(row=z, column=0, padx=(0, S.px(6)),
                                                                              pady=(0, S.px(3)))
            name = _sa_text("ordner", "dieser") if rel == "." else rel
            kurz = name if len(name) <= ALBEN_ORDNER_ZEICHEN else "…" + name[-(ALBEN_ORDNER_ZEICHEN - 1):]
            l = tk.Label(tabelle, text=kurz, font=(S.SCHRIFT, 9), fg=S.GRAU, bg=S.KARTE, anchor="w")
            l.grid(row=z, column=1, sticky="w", padx=(0, S.px(12)), pady=(0, S.px(3)))
            if kurz != name:
                gui_dialoge.Hinweis(l, name)
            chips = gui_stil.TagChips(tabelle, waehlbar=False, min_zeilen=1, max_zeilen=None, grund=S.KARTE)
            chips.zeige([{"schl": f"{i}", "text": a, "art": "voll"} for i, a in enumerate(alben)]
                        + [{"schl": f"weg:{a.lower()}", "text": a, "art": "weg"} for a in weg_von.get(rel, [])])
            chips.grid(row=z, column=2, sticky="ew", pady=(0, S.px(3)))
        rest = len(eintraege) - ALBEN_SEITE_ZEILEN
        if rest > 0:
            tk.Label(r, text=_sa_text("ordner", "weitere", anzahl=rest), font=(S.SCHRIFT, 9), fg=S.GRAU,
                     bg=S.KARTE).pack(anchor="w")

    def alben_im_tageditor(self):
        """Tag-Editor öffnen und gleich das Fenster „Alben“ darüber (es füllt sich, sobald die Fotos gelesen sind)."""
        f = self.tageditor_oeffnen()
        if f is None:
            return None
        try:
            self.root.after(400, f.alben_oeffnen_wenn_fotos)     # Schritt 349: erst, wenn Fotos da sind
        except tk.TclError:
            pass
        return f

