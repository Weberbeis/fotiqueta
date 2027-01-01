"""Fotiqueta: Rückfragen, Hinweise (Tooltips) und Hilfen für Fenster und Dialoge.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import re
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None
import ft_sprache                      # Schritt 212: Anzeigetexte aus sprachen\<kürzel>\dialoge.json
import gui_einstellungen
import gui_system


START_OHNE_SICHERUNG = ft_sprache.text("dialoge", "start_ohne_sicherung")      # Schritt 212: Sprachdatei


def symbol_stufe(symbol, kopf_farbe=None):
    """Schritt 281, Nachtrag 4 (Nutzer 07.12.2026: „warum ist hier ein Fragezeichen?“ - lila Windows-Symbol neben
    grüner Überschrift): gezeichnetes Symbol statt der Tk-Symbole. Grüne Überschrift -> grünes Häkchen, Warnung -> rot,
    Rückfrage -> blaues „?“, Hinweis -> blaues „i“; „ampel_…“ gibt die Stufe direkt vor."""
    symbol = str(symbol or "")
    if symbol.startswith("ampel_"):
        return symbol[6:]
    if kopf_farbe and str(kopf_farbe).lower() == gui_system.OK_GRUEN.lower():
        return "gruen"
    return {"warning": "rot", "error": "rot", "question": "frage"}.get(symbol, "info")


def _ampel_symbol(eltern, stufe):
    """Schritt 281, Nachtrag 3 (Nutzer 07.12.2026): Kreis in der Ampelfarbe statt des orangen Tk-Warnsymbols -
    rot und gelb mit „!“, grün mit Häkchen; auf Gelb dunkle Schrift (weiß wäre zu blass)."""
    import gui_stil as S                        # erst hier: gui_stil importiert dieses Modul
    farbe, zeichen, schrift = {"rot": (S.ROT, "!", "white"), "gelb": (S.GELB, "!", S.TEXT),
                               "gruen": (S.GRUEN, "✓", "white"),
                               # Nachtrag 4: auch Rückfragen und Hinweise im Programm-Blau statt der Windows-Symbole
                               "frage": (S.AKZENT, "?", "white"), "info": (S.AKZENT, "i", "white")
                               }.get(stufe, (S.AKZENT, "i", "white"))
    d = S.px(32)
    c = tk.Canvas(eltern, width=d, height=d, highlightthickness=0, bd=0, bg=S.KARTE)
    c.create_oval(1, 1, d - 1, d - 1, fill=farbe, outline=farbe)
    c.create_text(d / 2, d / 2, text=zeichen, fill=schrift, font=(S.SCHRIFT, 13 if zeichen == "✓" else 15, "bold"))
    c.ampel = stufe                             # für Tests
    return c


ABSCHNITT_HOECHSTENS = 1500              # Zeichen je Abschnitt einer Rückfrage


def abschnitt_kurz(text):
    """Schritt 436: sehr lange Texte (versehentlich eingefügte Webseite) in Rückfragen kürzen."""
    return text[:ABSCHNITT_HOECHSTENS].rstrip() + " …" if isinstance(text, str) and len(text) > ABSCHNITT_HOECHSTENS else text


def _abschnitte_zeigen(rahmen, abschnitte):
    """Zusammenfassung gegliedert statt einfarbig (Nutzer 27.11.2026): Ergebnis groß und fett, Fehler/Abbruch und
    „Bitte ansehen“ als farbiger Kasten, Sicherung grün, CSV klein und grau. Schritt 279 (Nutzer 07.12.2026:
    Ampelfarben wie in „Problemfotos“): rot = Fehler, gelb = bitte ansehen / Rechtschreibung, grün = ohne Fehler -
    mit Punkt in der Ampelfarbe; gelb immer mit dunkler Schrift (gelbe Schrift wäre unlesbar), kein Orange mehr."""
    import gui_stil as S                        # erst hier: gui_stil importiert dieses Modul
    breite = S.px(470)
    stile = {   # art: (Schrift-Zusatz, Schriftfarbe, Kasten-Hintergrund oder None, Abstand darüber, Punktfarbe)
        "ergebnis": ((11, "bold"), S.TEXT, None, 0, None),
        "ok": ((9, "bold"), S.GRUEN, S.GRUEN_HELL, 8, S.GRUEN),
        "abbruch": ((9, "bold"), S.ROT, S.ROT_HELL, 10, S.ROT),
        "fehler": ((10, "bold"), S.ROT, S.ROT_HELL, 10, S.ROT),
        "ansehen": ((10, "bold"), S.TEXT, S.GELB_HELL, 10, S.GELB),
        "sicherung_warn": ((9, "bold"), S.ROT, S.ROT_HELL, 10, None),
        "sicherung": ((9,), S.GRUEN, None, 10, None),
        "modus": ((9,), S.AKZENT_DUNKEL, None, 10, None),
        "ort": ((9,), S.TEXT, None, 8, None),
        "rechtschreibung": ((9,), S.TEXT, S.GELB_HELL, 8, S.GELB),
        "csv": ((8,), S.GRAU, None, 10, None),
        "klein": ((8,), S.GRAU, None, 10, None),                     # Schritt 285: Nebenhinweis (z. B. neu einlesen)
        "tipp": ((9,), S.TEXT, S.GELB_HELL, 10, S.GELB),       # Schritt 285, Nachtrag: Tipp gelb, aber nicht fett
    }
    schmal = ("ok", "rechtschreibung")          # Schild nur so breit wie der Text; die übrigen als Kasten
    for art, text in abschnitte:
        if art == "haken":                       # Schritt 530: (Beschriftung, BooleanVar, Erklärung) - Option zum Ankreuzen
            tk.Checkbutton(rahmen, text=text[0], variable=text[1], font=(S.SCHRIFT, 9, "bold"), fg=S.TEXT, bg=S.KARTE,
                           activebackground=S.KARTE, selectcolor=S.KARTE, bd=0, highlightthickness=0, justify="left",
                           wraplength=breite - S.px(24),
                           anchor="w").pack(anchor="w", pady=(S.px(12), 0))
            tk.Label(rahmen, text=text[2], font=(S.SCHRIFT, 8), fg=S.GRAU, bg=S.KARTE, justify="left", anchor="w",
                     wraplength=breite - S.px(24)).pack(anchor="w", padx=(S.px(22), 0))
            continue
        text = abschnitt_kurz(text)
        # Schritt 284 (Nutzer 07.12.2026: Start-Rückfrage „zuviel an Informationen“ - „eine einfache Liste mit kleinen
        # Haken“): Ordner gekürzt mit vollem Pfad als Hinweis, Optionen als Liste ✓ an / – aus
        if art == "ordner":
            anzeige, voll = text
            l = tk.Label(rahmen, text=anzeige, font=(S.SCHRIFT, 9, "bold"), fg=S.TEXT, bg=S.KARTE, justify="left",
                         anchor="w", wraplength=breite)
            l.pack(anchor="w", pady=(S.px(10), 0))
            Hinweis(l, voll)
            continue
        if art == "aenderungen":                # Schritt 285: [(Datei, Änderung)] - Tag-Editor „Schreiben“
            f = tk.Frame(rahmen, bg=S.KARTE)
            f.pack(anchor="w", pady=(S.px(8), 0))
            for z, (name, aenderung) in enumerate(text):
                tk.Label(f, text=name, font=(S.SCHRIFT, 9, "bold"), fg=S.TEXT, bg=S.KARTE, anchor="nw",
                         justify="left").grid(row=z, column=0, sticky="nw", padx=(0, S.px(10)))
                tk.Label(f, text=aenderung, font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, justify="left", anchor="w",
                         wraplength=breite - S.px(160)).grid(row=z, column=1, sticky="w")
            continue
        if art == "ordnerliste":                 # Schritt 475: Ordner untereinander, blaues Symbol + dunkle Schrift (Regel 9)
            f = tk.Frame(rahmen, bg=S.KARTE)
            f.pack(anchor="w", pady=(S.px(6), 0), padx=(S.px(4), 0))
            for z, name in enumerate(text):
                tk.Label(f, image=S.ordner_symbol() or "", bg=S.KARTE).grid(row=z, column=0, sticky="w")
                tk.Label(f, text=name, font=(S.SCHRIFT, 9), fg=S.TEXT, bg=S.KARTE, justify="left", anchor="w",
                         wraplength=breite - S.px(40)).grid(row=z, column=1, sticky="w", padx=(S.px(6), 0))
            continue
        if art == "punkte":
            f = tk.Frame(rahmen, bg=S.KARTE)
            f.pack(anchor="w", pady=(S.px(8), 0))
            for z, (an, eintrag) in enumerate(text):
                tk.Label(f, text="✓" if an else "–", font=(S.SCHRIFT, 10, "bold"), fg=S.GRUEN if an else S.GRAU,
                         bg=S.KARTE, width=2, anchor="w").grid(row=z, column=0, sticky="nw")
                tk.Label(f, text=eintrag, font=(S.SCHRIFT, 9), fg=S.TEXT if an else S.GRAU, bg=S.KARTE,
                         justify="left", anchor="w", wraplength=breite - S.px(30)).grid(row=z, column=1, sticky="w")
            continue
        schrift, farbe, kasten, oben, punkt = stile.get(art, ((9,), S.TEXT, None, 8, None))
        if punkt:
            f = tk.Frame(rahmen, bg=kasten, padx=S.px(10), pady=S.px(5 if art in schmal else 7))
            f.pack(anchor="w", fill=None if art in schmal else "x", pady=(S.px(oben), 0))
            tk.Label(f, text="●", font=(S.SCHRIFT,) + schrift, fg=punkt, bg=kasten).pack(side="left", anchor="n")
            tk.Label(f, text=text, font=(S.SCHRIFT,) + schrift, fg=farbe, bg=kasten, justify="left", anchor="w",
                     wraplength=breite - S.px(40)).pack(side="left", padx=(S.px(6), 0))
            continue
        if kasten:
            f = tk.Frame(rahmen, bg=kasten, padx=S.px(10), pady=S.px(7))
            f.pack(anchor="w", fill="x", pady=(S.px(oben), 0))
            tk.Label(f, text=text, font=(S.SCHRIFT,) + schrift, fg=farbe, bg=kasten, justify="left", anchor="w",
                     wraplength=breite - S.px(20)).pack(anchor="w")
        else:
            tk.Label(rahmen, text=text, font=(S.SCHRIFT,) + schrift, fg=farbe, bg=S.KARTE, justify="left", anchor="w",
                     wraplength=breite).pack(anchor="w", pady=(S.px(oben), 0))


def waehle_knopf(eltern, text, optionen, kopf=None, kopf_farbe=None, symbol="warning", fokus=0, gefahr=(),
                 abschnitte=None, primaer=None, oeffnen=None, vorbei=None, auffrischen=None):
    """Rückfrage mit beschrifteten Knöpfen statt Ja/Nein - wenn die Antworten keine Ja/Nein-Antworten sind.
    optionen: [(Beschriftung, Rückgabewert)]; der letzte Eintrag gilt auch für Esc und das Schließen-Kreuz.
    kopf: fette, farbige Überschrift mit Symbol ('warning', 'question', 'information'), z. B. rot "SICHERUNG IST
    AUS!" oder grün "SICHERUNG IST AN"; fokus: Index des vorausgewählten Knopfs (Enter); gefahr: Indizes der Knöpfe
    mit roter Schrift. abschnitte: [(art, text)] statt text - gegliederte Darstellung (Zusammenfassung am Laufende);
    primaer: Index des blau hervorgehobenen Hauptknopfs. Gibt den Rückgabewert des gedrückten Knopfs zurück.
    oeffnen (Schritt 401, Nutzer 16.12.2026: „Bitte nur bei ‚OK‘-Klick das Fenster schließen lassen“): {Rückgabewert:
    Funktion} - diese Knöpfe zeigen nur etwas, die Meldung bleibt. Gibt die Funktion ein eigenes Fenster zurück (mit
    .fenster), tritt die Meldung zurück, solange es offen ist, und kommt danach wieder. vorbei(): True = Meldung
    überholt (inzwischen neuer Lauf), sie schließt sich dann von selbst. auffrischen(Rückgabewert) (Schritt 429): kommt
    die Meldung nach einem eigenen Fenster wieder, liefert es die neuen Angaben (optionen, kopf_farbe, symbol, abschnitte,
    fokus, primaer als dict) oder None = unverändert."""
    abbruch = optionen[-1][1]
    ergebnis = {"wert": abbruch}
    d = tk.Toplevel(eltern)
    d.title(gui_einstellungen.TITEL)
    d.transient(eltern)
    d.resizable(False, False)
    rahmen = ttk.Frame(d, padding=(18, 16, 18, 12))
    rahmen.pack(fill="both", expand=True)
    knoepfe = []
    # Stile „Gefahr.TButton“ und „Primaer.TButton“ legt gui_stil.richte_neuen_stil_ein an

    def waehle(wert):
        ergebnis["wert"] = wert
        d.destroy()

    def zeige(wert):
        f = oeffnen[wert]()
        if getattr(f, "fenster", None) is not None:
            dialog_zuruecktreten(d, eltern, vorbei=vorbei, schliessen=lambda: waehle(abbruch),
                                 wieder=lambda: nachziehen(wert))

    def nachziehen(wert):
        neu = auffrischen(wert) if auffrischen else None
        if neu:
            for w in rahmen.winfo_children():
                w.destroy()
            knoepfe.clear()
            baue(**neu)
            d.update_idletasks()
            knoepfe[neu["fokus"]].focus_set()

    def baue(optionen, kopf_farbe, symbol, abschnitte, primaer, fokus):
        # Schritt 436 (Nutzer 17.12.2026: Fenster „Ordner-Angaben“ reagierte nicht mehr - die Rückfrage war 4.785 Pixel hoch,
        # ihre Knöpfe lagen unter dem Bildschirmrand): die Knöpfe bekommen ihren Platz zuerst, unten
        leiste = ttk.Frame(rahmen)
        leiste.pack(side="bottom", anchor="e", pady=(16, 0))
        if kopf:
            zeile = ttk.Frame(rahmen)
            zeile.pack(anchor="w", fill="x", pady=(0, 10))
            _ampel_symbol(zeile, symbol_stufe(symbol, kopf_farbe)).pack(side="left", padx=(0, 10))
            schrift = tkfont.nametofont("TkDefaultFont").copy()
            schrift.configure(weight="bold", size=schrift.cget("size") + 2)
            ttk.Label(zeile, text=kopf, foreground=kopf_farbe or gui_system.WARN_ROT, font=schrift, wraplength=440,
                      justify="left").pack(side="left")
        if abschnitte:
            _abschnitte_zeigen(rahmen, abschnitte)
        elif text:
            ttk.Label(rahmen, text=abschnitt_kurz(text), wraplength=480, justify="left").pack(anchor="w")
        for i, (beschriftung, wert) in enumerate(optionen):
            k = ttk.Button(leiste, text=beschriftung,
                           command=(lambda w=wert: zeige(w)) if oeffnen and wert in oeffnen
                           else (lambda w=wert: waehle(w)),
                           style="Gefahr.TButton" if i in gefahr else "Primaer.TButton" if i == primaer else "TButton")
            k.pack(side="left", padx=(8, 0))
            knoepfe.append(k)
    baue(optionen, kopf_farbe, symbol, abschnitte, primaer, fokus)
    d.protocol("WM_DELETE_WINDOW", lambda: waehle(abbruch))
    d.bind("<Escape>", lambda e: waehle(abbruch))
    dialog_platzieren(d, eltern)
    knoepfe[fokus].focus_set()
    d.bind("<Return>", lambda e: e.widget.invoke() if isinstance(e.widget, ttk.Button) else None)
    dialog_vorne_halten(d, eltern)             # sperrt das Hauptfenster nur, solange die Rückfrage sichtbar ist
    global LETZTER_DIALOG
    LETZTER_DIALOG = (d, knoepfe)              # für Tests: Knöpfe ohne Mausklick auslösen
    eltern.wait_window(d)
    return ergebnis["wert"]


# Schritt 285: Tests ersetzen messagebox.askyesno/askyesnocancel durch Attrappen - dann antwortet die Attrappe auch
# für rueckfrage/dreifach_frage (sonst bliebe dort ein echtes Fenster offen und der Test hinge)
_ASKYESNO = messagebox.askyesno if messagebox else None
_ASKYESNOCANCEL = messagebox.askyesnocancel if messagebox else None


def abschnitte_text(kopf, abschnitte):
    """Schritt 285: Rückfrage als einfacher Text (Attrappen in Tests, Ersatz)."""
    zeilen = [kopf] if kopf else []
    for art, t in abschnitte or ():
        if art == "ordner":
            zeilen.append(t[0])
        elif art == "punkte":
            zeilen.append("\n".join(("✓ " if an else "– ") + e for an, e in t))
        elif art == "aenderungen":
            zeilen.append("\n".join(f"{n}: {a}" if a else n for n, a in t))
        elif art == "ordnerliste":
            zeilen.append("\n".join(t))
        elif art == "haken":
            zeilen.append(("☑ " if t[1].get() else "☐ ") + t[0] + "\n" + t[2])
        elif t:
            zeilen.append(str(t))
    return "\n\n".join(zeilen)


def rueckfrage(eltern, kopf, abschnitte, ja, nein=None, farbe=None, symbol="question", fokus=0, gefahr=False):
    """Schritt 285 (Nutzer 07.12.2026: Rückfragen wie die neue Start-Rückfrage): Ja/Nein-Frage im Stil des Programms -
    Überschrift mit gezeichnetem Symbol, gegliederte Abschnitte, beschriftete Knöpfe („Rückgängig machen“ statt
    „Ja“). Gibt True zurück, wenn der erste Knopf gewählt wurde. gefahr (Schritt 533): er löscht viel - rote Schrift."""
    text = abschnitte_text(kopf, abschnitte)
    if messagebox and messagebox.askyesno is not _ASKYESNO:
        return bool(messagebox.askyesno(gui_einstellungen.TITEL, text, parent=eltern))
    wahl = waehle_knopf(eltern, text, [(ja, True), (nein or ft_sprache.text("allgemein", "abbrechen"), False)],
                        kopf=kopf, kopf_farbe=farbe or REITER_FARBE, symbol=symbol, fokus=fokus,
                        abschnitte=abschnitte, primaer=0 if fokus == 0 and not gefahr else None,
                        gefahr=(0,) if gefahr else ())
    return wahl is True


def sicherung_teil(an, ordner):
    """Schritt 285: Satz zur Sicherung für Schreib-Rückfragen und die Farbe der Überschrift - grün mit Sicherungsordner,
    blau mit „…_original“ neben dem Foto, rot ohne Sicherung."""
    if an and ordner:
        return ft_sprache.text("dialoge", "sicherung", "ordner"), gui_system.OK_GRUEN
    if an:
        return ft_sprache.text("dialoge", "sicherung", "original"), REITER_FARBE
    return ft_sprache.text("dialoge", "sicherung", "aus"), gui_system.WARN_ROT


def dreifach_frage(eltern, kopf, abschnitte, ja, nein, farbe=None, symbol="question"):
    """Schritt 285: wie rueckfrage mit drei Knöpfen - True (ja), False (nein), None (Abbrechen/Esc)."""
    text = abschnitte_text(kopf, abschnitte)
    if messagebox and messagebox.askyesnocancel is not _ASKYESNOCANCEL:
        return messagebox.askyesnocancel(gui_einstellungen.TITEL, text, parent=eltern)
    return waehle_knopf(eltern, text, [(ja, True), (nein, False), (ft_sprache.text("allgemein", "abbrechen"), None)],
                        kopf=kopf, kopf_farbe=farbe or REITER_FARBE, symbol=symbol, fokus=0,
                        abschnitte=abschnitte, primaer=0)


# ---------- Schritt 420 (Nutzer 16.12.2026: „nicht unser Design!“): einfache Meldungen im Stil der Rückfragen
KOPF_HOECHSTENS = 110                      # Zeichen - längere erste Sätze bleiben Text unter einer allgemeinen Überschrift


ABKUERZUNGEN = (" bzw", " usw", " evtl", " inkl", " ca", " etc", " nr", " vgl", " sog", " aprox", " ej", " approx", " incl")


# Schritt 504 (externe Prüfung): ein Apostroph zwischen zwei Buchstaben („can't“, „don't“) ist kein Anführungszeichen
_APOSTROPH_IM_WORT = re.compile(r"(?<=[^\W\d_])'(?=[^\W\d_])")


def meldung_teilen(text):
    """Text einer einfachen Meldung in (Überschrift, Rest) teilen: erster Satz bzw. der Teil vor „ – “ oder „: “. Nie
    innerhalb von Anführungszeichen oder Pfaden. Überschrift None = erster Satz zu lang (dann gilt die allgemeine)."""
    text = str(text or "").strip()
    absatz, _, rest = text.partition("\n")             # rest behält eine Leerzeile am Anfang
    absatz = absatz.strip()
    if rest[:1] not in ("", "\n") and absatz[-1:] not in ".!?:":     # Satz läuft in der nächsten Zeile weiter
        return None, text

    def ganz(t):
        return (t.count("„") == t.count("“") and t.count("«") == t.count("»") and t.count("(") == t.count(")")
                and _APOSTROPH_IM_WORT.sub("", t).count("'") % 2 == 0 and "\\" not in t)
    # Satzende: kein einzelner Buchstabe davor („z. B.“), danach Großbuchstabe; Gedankenstrich/Doppelpunkt mit Leerzeichen
    for m in re.finditer(r"(?<=[\w)“»]{2})[.](?=\s+[A-ZÄÖÜÁÉÍÓÚÑ¿¡„«“])|[!?](?=\s)|\s[–-](?=\s)|:(?=\s)", absatz):
        if m.group() == "." and absatz[:m.start()].lower().endswith(ABKUERZUNGEN):
            continue
        strich = m.group().strip() in ("–", "-", ":")
        kopf = absatz[:m.start() if strich or m.group() == "." else m.end()].strip()
        if len(kopf) > KOPF_HOECHSTENS:
            break
        if len(kopf) >= 4 and ganz(kopf):
            danach = absatz[m.end():].strip()
            if strich and danach[:1].islower():
                danach = danach[0].upper() + danach[1:]
            return kopf, (danach + "\n" + rest).strip("\n")
    if len(absatz) <= KOPF_HOECHSTENS:
        return absatz.rstrip(".:").rstrip(), rest.strip("\n")
    return None, text


def _eltern_fenster(parent=None):
    """Fenster, über dem eine Meldung erscheint: das angegebene, sonst das gerade benutzte, sonst das Hauptfenster.
    Schritt 425: nicht das angegebene, wenn es zurückgetreten (versteckt) oder schon geschlossen ist - die Meldung wäre
    unsichtbar und das Programm wartete auf ihren Knopf."""
    if parent is not None:
        try:
            if parent.winfo_toplevel().state() != "withdrawn":
                return parent
        except (tk.TclError, AttributeError):
            pass
    wurzel = tk._default_root
    try:
        f = wurzel.focus_get()
        oben = f.winfo_toplevel() if f is not None else None
        if oben is not None and oben.winfo_viewable():
            return oben
    except (tk.TclError, KeyError, AttributeError):
        pass
    return wurzel


def _meldung_fenster(text, art, parent, optionen, fokus=0):
    import gui_stil as S                        # erst hier: gui_stil importiert dieses Modul
    kopf, rest = meldung_teilen(text)
    symbol, farbe = {"info": ("information", REITER_FARBE), "frage": ("question", REITER_FARBE),
                     "warnung": ("ampel_gelb", S.TEXT), "fehler": ("warning", gui_system.WARN_ROT)}[art]
    return waehle_knopf(_eltern_fenster(parent), rest, optionen, kopf=kopf or ft_sprache.text("allgemein", "meldung", art),
                        kopf_farbe=farbe, symbol=symbol, fokus=fokus, primaer=0 if fokus == 0 else None)


def meldungen_im_stil():
    """Schritt 420: messagebox.showinfo/showwarning/showerror/askyesno für das laufende Programm durch Fenster im Stil der
    Rückfragen ersetzen - eine Stelle statt gut 150. Ruft nur Fotiqueta.starte_gui auf; Tests setzen eigene Attrappen."""
    global _ASKYESNO

    def zeiger(art):
        def zeige(title=None, message=None, parent=None, **_):
            _meldung_fenster(message, art, parent, [(ft_sprache.text("allgemein", "ok"), "ok")])
            return "ok"
        return zeige

    def frage(title=None, message=None, parent=None, icon=None, default=None, **_):
        return _meldung_fenster(message, "fehler" if icon in ("warning", "error") else "frage", parent,
                                [(ft_sprache.text("allgemein", "ja"), True), (ft_sprache.text("allgemein", "nein"), False)],
                                fokus=1 if default == "no" else 0) is True
    messagebox.showinfo, messagebox.showwarning, messagebox.showerror = zeiger("info"), zeiger("warnung"), zeiger("fehler")
    messagebox.askyesno = _ASKYESNO = frage


def _sichtbar_normal(w):
    """Ist das Fenster von w sichtbar und weder minimiert noch versteckt? (Minimiert meldet Windows Platzhalter-
    Koordinaten um -32000 - daran ausgerichtete Fenster landen weit außerhalb des Bildschirms.)"""
    try:
        oben = w.winfo_toplevel()
        return bool(oben.winfo_viewable()) and oben.state() in ("normal", "zoomed")
    except tk.TclError:
        return False


def fenster_nach_vorne(w):
    """Schritt 180: Fenster für eine Rückfrage sichtbar machen - auch aus minimiert/versteckt (eine Rückfrage zu einem
    minimierten Fenster bleibt sonst mit ihm unsichtbar, und das Schließen wartet ewig)."""
    try:
        oben = w.winfo_toplevel()
        if oben.state() in ("iconic", "withdrawn"):
            oben.deiconify()
        oben.lift()
        oben.focus_force()
        oben.update_idletasks()
    except tk.TclError:
        pass


def dialog_platzieren(d, eltern):
    """Rückfrage mittig (oberes Drittel) über 'eltern' - aber IMMER ganz im Arbeitsbereich eines Bildschirms.
    Schritt 179 (Nutzer 28.11.2026: „Fotiqueta hängt wieder“): Zwei Rückfragen des Fensters „Gesichter zuordnen“
    lagen bei x = -20.834 - unsichtbar, aber mit Sperre (grab); das Programm wirkte aufgehängt. Ursache: Ausrichtung
    an einem gerade minimierten Fenster. Jetzt: ist 'eltern' nicht normal sichtbar, mittig auf dem Bildschirm unter dem
    Mauszeiger; in jedem Fall in den Arbeitsbereich geschoben."""
    d.update_idletasks()
    w, h = d.winfo_reqwidth(), d.winfo_reqheight()
    rand_b, rand_h = gui_system.fensterrahmen()
    if _sichtbar_normal(eltern):
        x = eltern.winfo_rootx() + max(0, (eltern.winfo_width() - w) // 2)
        y = eltern.winfo_rooty() + max(0, (eltern.winfo_height() - h) // 3)
        links, oben, rechts, unten = gui_system.arbeitsbereich_bei(x + w // 2, y + h // 2, d)
    else:
        links, oben, rechts, unten = gui_system.arbeitsbereich_bei(d.winfo_pointerx(), d.winfo_pointery(), d)
        x, y = links + (rechts - links - w - rand_b) // 2, oben + (unten - oben - h - rand_h) // 3
    x = max(links, min(x, rechts - w - rand_b))
    y = max(oben, min(y, unten - h - rand_h))
    if h > unten - oben - rand_h:                  # Schritt 436: nie höher als der Bildschirm
        d.geometry(f"{w}x{unten - oben - rand_h}")
    d.geometry(f"+{x}+{y}")
    return x, y


def _fenster_handle(w):
    """Windows-Handle des äußeren Fensters (mit Rahmen) eines tk-Fensters, sonst None."""
    if os.name != "nt":
        return None
    try:
        return int(w.winfo_toplevel().wm_frame(), 16) or None
    except (tk.TclError, ValueError):
        return None


def taskleiste_blinken(w):
    """Lässt den Taskleisten-Knopf orange blinken, bis das Fenster nach vorne geholt wird (nur wenn es gerade NICHT
    vorne ist). Gibt True zurück, wenn geblinkt wird."""
    h = _fenster_handle(w)
    if not h:
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        if user32.GetForegroundWindow() == h:
            return False

        class FLASHWINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                        ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]
        info = FLASHWINFO(ctypes.sizeof(FLASHWINFO), h, 0x3 | 0xC, 0, 0)   # FLASHW_ALL | FLASHW_TIMERNOFG
        user32.FlashWindowEx(ctypes.byref(info))
        return True
    except Exception:
        return False


def hauptfenster_zeigen(app, seite=None):
    """Schritt 170/171 (Nutzer 28.11.2026: „sonst denkt man, das Programm ist abgestürzt“): Wenn ein eigenes Fenster
    (Gesichter zuordnen, Tag-Editor) verschwindet - Schließen oder Schreiben -, das Hauptfenster sichtbar und nach vorne
    holen (auch aus der Taskleiste). `seite`: Schritt 175 - nur wenn die sichtbare Seite keinen Fortschritt/kein
    Protokoll zeigt (z. B. „Tag-Editor“, „Technik & System“), wird zu dieser Seite gewechselt; sonst bleibt die Seite.
    Nicht beim Beenden des Programms."""
    try:
        if getattr(app, "beendet", False):
            return
        if seite and getattr(app, "aktive_seite", None) not in getattr(app, "ablagen", {}):
            app.zeige_seite(seite)
        r = app.root
        if r.state() in ("iconic", "withdrawn"):
            r.deiconify()
        r.lift()
        r.focus_force()
    except Exception:                     # Fenster schon weg (Programmende) - nie stören
        pass


def dialog_vorne_halten(d, eltern, takt=400):
    """Schritt 145: Rückfrage, die das Hauptfenster sperrt (grab) - ohne dass man sich aussperren kann.
    Anlass (Nutzer, 27.11.2026): Am Laufende ließ sich das Hauptfenster „nicht mehr in den Vordergrund holen“, auch
    nicht über Win+Tab. Nachgestellt: Ist das Hauptfenster minimiert, geht eine transiente Rückfrage unsichtbar auf
    (withdrawn); hält sie trotzdem die Sperre (grab_set), verwirft Tk das Wiederherstellen aus der Taskleiste - das
    Fenster bleibt für immer minimiert, die Rückfrage für immer unsichtbar. Ohne Sperre stellt Windows beide her.
    Jetzt: Sperre NUR, solange die Rückfrage sichtbar ist (sonst freigeben, beim Wiedererscheinen neu setzen);
    Taskleiste blinkt, wenn das Programm nicht vorne ist; ist das Hauptfenster vorne, springt die Rückfrage darüber
    und bekommt den Fokus."""
    blinkt = taskleiste_blinken(eltern)
    h = _fenster_handle(eltern)

    def sperre_anpassen():
        try:
            sichtbar = bool(d.winfo_viewable())
            hat = d.grab_current() == d
            if sichtbar and not hat:
                d.grab_set()
            elif not sichtbar and hat:
                d.grab_release()
        except tk.TclError:
            pass

    d.lift()
    sperre_anpassen()

    def nach_vorne():
        try:
            if not d.winfo_exists():
                return
            if d.state() in ("withdrawn", "iconic") and eltern.winfo_toplevel().state() == "normal":
                d.deiconify()
            d.lift()
            d.focus_force()
        except tk.TclError:
            pass

    user32 = None
    if h:
        try:
            import ctypes
            user32 = ctypes.windll.user32
        except Exception:
            user32 = None

    def pruefen():
        try:
            if not d.winfo_exists():
                return
            sperre_anpassen()
            if user32 is not None and not getattr(d, "_fq_pause", False) and user32.GetForegroundWindow() == h:   # Hauptfenster vorne -> Rückfrage darüber
                nach_vorne()
            d.after(takt, pruefen)
        except tk.TclError:
            pass
    d.after(takt, pruefen)
    return blinkt


def _anderes_fenster_offen(d, eltern):
    """Ist außer dem Fenster eltern und seiner Meldung d noch ein Fenster des Programms zu sehen (ohne Hilfetexte)?"""
    haupt = d._root()
    ebenen = [haupt] + [w for w in haupt.winfo_children() if isinstance(w, tk.Toplevel)]
    for w in (c for e in ebenen for c in e.winfo_children() if isinstance(c, tk.Toplevel)):
        if w not in (d, eltern.winfo_toplevel()) and w.winfo_viewable() and not w.overrideredirect():
            return w
    return None


def dialog_zuruecktreten(d, eltern, vorbei=None, schliessen=None, takt=300, wieder=None):
    """Schritt 401: Meldung verstecken, solange ein eigenes Fenster (Problemfotos, Lauf-Übersicht) offen ist - mit ihrer
    Sperre (grab) ließe es sich nicht bedienen. Danach kommt sie wieder; vorbei() = True: gleich schließen.
    wieder() (Schritt 429): unmittelbar davor aufgerufen, um den Inhalt nachzuziehen."""
    d._fq_pause = True
    try:
        if d.grab_current() == d:
            d.grab_release()
    except tk.TclError:
        pass
    d.withdraw()

    def pruefen():
        try:
            if not d.winfo_exists():
                return
            if vorbei and vorbei():
                if schliessen:
                    schliessen()
                return
            if _anderes_fenster_offen(d, eltern) or not _sichtbar_normal(eltern):
                d.after(takt, pruefen)
                return
            if wieder:
                try:
                    wieder()
                finally:                              # die Meldung kommt in jedem Fall zurück
                    d._fq_pause = False
                    d.deiconify()
            d._fq_pause = False
            d.deiconify()
            d.lift()
            d.focus_force()                        # die Sperre setzt dialog_vorne_halten wieder
        except tk.TclError:
            pass
    d.after(takt, pruefen)


LETZTER_DIALOG = None


class Hinweis:
    """Kleines Hilfefenster beim Überfahren mit der Maus. Schritt 152 (Nutzer 27.11.2026): dunkel im neuen Stil, erscheint
    nach kurzer Pause rechts neben dem Mauszeiger unter dem Element - verdeckt die Beschriftung links nicht mehr."""
    VERZOEGERUNG_MS = 450

    def __init__(self, widget, text):
        self.widget, self.text, self.fenster, self._plan = widget, text, None, None
        # Schritt 548 (Nutzer 30.12.2026: „das ist so nicht möglich“ - der Hinweis auf „Bestätigen“ kam nie): immer binden,
        # auch wenn der Text erst später gesetzt wird; ohne Text zeigt zeige() nichts
        widget.bind("<Enter>", self._geplant, add="+")
        widget.bind("<Leave>", self.verstecke, add="+")
        widget.bind("<ButtonPress>", self.verstecke, add="+")

    def _geplant(self, e=None):
        self._maus_x = getattr(e, "x_root", None)
        if self._plan is None:
            try:
                self._plan = self.widget.after(self.VERZOEGERUNG_MS, self.zeige)
            except tk.TclError:
                pass

    def zeige(self, _=None):
        self._plan = None
        if self.fenster or not self.text:                # Schritt 402: Text kann später geleert werden (Seitenleiste)
            return
        w = self.widget
        maus_x = getattr(self, "_maus_x", None)
        x = (maus_x + 14) if maus_x is not None else w.winfo_rootx() + 20
        y = w.winfo_rooty() + w.winfo_height() + 4
        self.fenster = tk.Toplevel(w)
        self.fenster.wm_overrideredirect(True)
        self.fenster.withdraw()
        tk.Label(self.fenster, text=self.text, justify="left", wraplength=420, background="#1d2433",
                 foreground="white", font=("Segoe UI", 9), borderwidth=0, padx=10, pady=7).pack()
        # Schritt 129, Nachtrag 2: nicht unter der Taskleiste verschwinden (Nutzer, Knöpfe unten im Tag-Editor) –
        # passt der Hinweis unten nicht in den Arbeitsbereich, kommt er über das Element; rechts nach innen schieben
        self.fenster.update_idletasks()
        b, h = self.fenster.winfo_reqwidth(), self.fenster.winfo_reqheight()
        links, oben, rechts, unten = gui_system.arbeitsbereich_bei(w.winfo_rootx(), w.winfo_rooty(), w)
        if y + h > unten:
            y = max(oben, w.winfo_rooty() - h - 4)
        x = max(links, min(x, rechts - b))
        self.fenster.wm_geometry(f"+{x}+{y}")
        self.fenster.deiconify()

    def verstecke(self, _=None):
        if self._plan is not None:
            try:
                self.widget.after_cancel(self._plan)
            except tk.TclError:
                pass
            self._plan = None
        if self.fenster:
            self.fenster.destroy()
            self.fenster = None


REITER_FARBE, REITER_HELL, REITER_AKTIV_MAUS = "#1E4E8C", "#DCE5F2", "#C4D4EC"


def fenster_mittig(fenster, ueber=None, breite=None, hoehe=None):
    """Fenster mittig über 'ueber' (sonst auf dem Bildschirm) – nicht links oben (Nutzerwunsch beim Tag-Editor)."""
    fenster.update_idletasks()
    w, h = breite or fenster.winfo_reqwidth(), hoehe or fenster.winfo_reqheight()
    if ueber is not None and not _sichtbar_normal(ueber):        # Schritt 179: nie an einem minimierten Fenster
        ueber = None
    if ueber is not None:
        mx, my = ueber.winfo_rootx() + ueber.winfo_width() // 2, ueber.winfo_rooty() + ueber.winfo_height() // 2
    else:
        mx, my = fenster.winfo_pointerx(), fenster.winfo_pointery()
    # Nachtrag 3: im Arbeitsbereich bleiben (nicht hinter der Taskleiste) – Rahmen und Titelleiste mitrechnen
    links, oben, rechts, unten = gui_system.arbeitsbereich_bei(mx, my, fenster)
    # Schritt 154, Nachtrag: etwas Luft zur Taskleiste (Nutzer 27.11.2026: „Fenster starten wieder hinter der
    # Taskleiste“ - der Tag-Editor schloss bei 150 % ohne Abstand genau an ihr ab)
    unten -= max(8, int(round(fenster.winfo_fpixels("1i") / 96 * 8)))
    rand_b, rand_h = gui_system.fensterrahmen()
    if breite and hoehe:
        w, h = min(w, rechts - links - rand_b), min(h, unten - oben - rand_h)
    if ueber is not None:
        x, y = mx - w // 2, ueber.winfo_rooty() + (ueber.winfo_height() - h) // 3
    else:
        x, y = links + (rechts - links - w - rand_b) // 2, oben + (unten - oben - h - rand_h) // 3
    x = max(links, min(x, rechts - w - rand_b))
    y = max(oben, min(y, unten - h - rand_h))
    fenster.geometry((f"{w}x{h}" if breite and hoehe else "") + f"+{x}+{y}")


def werkzeug_vorne(fenster, sofort=True):
    """Schritt 443 (Nutzer 17.12.2026: „Das Fenster ‚Nacharbeiten‘ kam nicht in den Vordergrund“): Öffnet sich ein
    Werkzeug-Fenster gleich nach einer Rückfrage, aktiviert Windows danach noch einmal das Hauptfenster und verdeckt es.
    Deshalb kurz darauf nachsehen und es wieder nach vorne holen - außer inzwischen ist eine Rückfrage oder ein anderes
    Fenster des Programms an der Reihe. sofort=False: das Fenster wird gerade erst aufgebaut."""
    def nachsehen():
        try:
            if not _sichtbar_normal(fenster) or fenster.grab_current() is not None:
                return
            f = fenster.focus_get()
            oben = f.winfo_toplevel() if f is not None else None
            eltern = fenster.winfo_toplevel().master
            # Schritt 543 (Nutzer 30.12.2026: „dass die Detailansicht nicht in den Vordergrund kommt“): auch wenn es den Fokus
            # hat, aber noch unter dem Fenster liegt, aus dem es geöffnet wurde
            if oben is None or oben is eltern or (_sichtbar_normal(eltern) and int(fenster.tk.call(
                    "wm", "stackorder", fenster.winfo_toplevel()._w, "isbelow", eltern.winfo_toplevel()._w))):
                fenster_nach_vorne(fenster)
        except (tk.TclError, KeyError, AttributeError):       # Fenster schon zu; KeyError: Fokus in einer Auswahlliste
            pass
    if sofort:
        fenster_nach_vorne(fenster)
    for ms in (80, 300):
        fenster.after(ms, nachsehen)


def ueber_hauptfenster(fenster, haupt, breite=None, hoehe=None):
    """Schritt 309 (Nutzer 11.12.2026, Regel für alle Werkzeug-Fenster): genau über dem Hauptfenster öffnen - gleiche
    Stelle, gleiche Größe, maximiert, wenn das Hauptfenster maximiert ist. Man wechselt wie zwischen Seiten, auf dem
    Bildschirm liegt nichts verstreut. Ist das Hauptfenster nicht sichtbar (minimiert, versteckt): wie bisher mittig."""
    try:
        if haupt is not None and _sichtbar_normal(haupt):
            haupt.update_idletasks()
            if haupt.state() == "zoomed":
                fenster.geometry(f"+{haupt.winfo_x()}+{haupt.winfo_y()}")      # gleicher Bildschirm
                fenster.state("zoomed")
            else:
                fenster.geometry(haupt.geometry())
                fenster_im_arbeitsbereich(fenster)                  # Mindestgröße größer als das Hauptfenster
            werkzeug_vorne(fenster, sofort=False)                   # Schritt 443
            return
    except tk.TclError:
        pass
    fenster_mittig(fenster, None, breite, hoehe)


def fenster_im_arbeitsbereich(fenster):
    """Liegt das Fenster (teilweise) hinter der Taskleiste oder außerhalb, wird es hineingeschoben/verkleinert."""
    try:
        fenster.update_idletasks()
        if fenster.state() == "zoomed":
            return
        x, y, w, h = fenster.winfo_x(), fenster.winfo_y(), fenster.winfo_width(), fenster.winfo_height()
        links, oben, rechts, unten = gui_system.arbeitsbereich_bei(x + w // 2, y + h // 2, fenster)
        rand_b, rand_h = gui_system.fensterrahmen()
        if x < links or y < oben or x + w + rand_b > rechts or y + h + rand_h > unten:
            w, h = min(w, rechts - links - rand_b), min(h, unten - oben - rand_h)
            x, y = max(links, min(x, rechts - w - rand_b)), max(oben, min(y, unten - h - rand_h))
            fenster.geometry(f"{w}x{h}+{x}+{y}")
    except tk.TclError:
        pass
