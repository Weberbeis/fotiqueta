"""Fotiqueta: Rückfragen, Hinweise (Tooltips) und Hilfen für Fenster und Dialoge.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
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


def _abschnitte_zeigen(rahmen, abschnitte):
    """Zusammenfassung gegliedert statt einfarbig (Nutzer 27.11.2026): Ergebnis groß und fett, „Bitte ansehen“ und
    Abbruch als farbiger Kasten, Sicherung grün, Rechtschreibung orange, CSV klein und grau."""
    import gui_stil as S                        # erst hier: gui_stil importiert dieses Modul
    breite = S.px(470)
    stile = {   # art: (Schrift-Zusatz, Schriftfarbe, Kasten-Hintergrund oder None, Abstand darüber)
        "ergebnis": ((11, "bold"), S.TEXT, None, 0),
        "abbruch": ((9, "bold"), S.ROT, S.ROT_HELL, 10),
        "ansehen": ((10, "bold"), S.WARN, S.WARN_HELL, 10),
        "sicherung_warn": ((9, "bold"), S.ROT, S.ROT_HELL, 10),
        "sicherung": ((9,), S.GRUEN, None, 10),
        "modus": ((9,), S.AKZENT_DUNKEL, None, 10),
        "ort": ((9,), S.TEXT, None, 8),
        "rechtschreibung": ((9,), S.WARN, None, 8),
        "csv": ((8,), S.GRAU, None, 10),
    }
    for art, text in abschnitte:
        schrift, farbe, kasten, oben = stile.get(art, ((9,), S.TEXT, None, 8))
        if art == "ansehen":
            text = "⚠  " + text
        if kasten:
            f = tk.Frame(rahmen, bg=kasten, padx=S.px(10), pady=S.px(7))
            f.pack(anchor="w", fill="x", pady=(S.px(oben), 0))
            tk.Label(f, text=text, font=(S.SCHRIFT,) + schrift, fg=farbe, bg=kasten, justify="left", anchor="w",
                     wraplength=breite - S.px(20)).pack(anchor="w")
        else:
            tk.Label(rahmen, text=text, font=(S.SCHRIFT,) + schrift, fg=farbe, bg=S.KARTE, justify="left", anchor="w",
                     wraplength=breite).pack(anchor="w", pady=(S.px(oben), 0))


def waehle_knopf(eltern, text, optionen, kopf=None, kopf_farbe=None, symbol="warning", fokus=0, gefahr=(),
                 abschnitte=None, primaer=None):
    """Rückfrage mit beschrifteten Knöpfen statt Ja/Nein - wenn die Antworten keine Ja/Nein-Antworten sind.
    optionen: [(Beschriftung, Rückgabewert)]; der letzte Eintrag gilt auch für Esc und das Schließen-Kreuz.
    kopf: fette, farbige Überschrift mit Symbol ('warning', 'question', 'information'), z. B. rot "SICHERUNG IST
    AUS!" oder grün "SICHERUNG IST AN"; fokus: Index des vorausgewählten Knopfs (Enter); gefahr: Indizes der Knöpfe
    mit roter Schrift. abschnitte: [(art, text)] statt text - gegliederte Darstellung (Zusammenfassung am Laufende);
    primaer: Index des blau hervorgehobenen Hauptknopfs. Gibt den Rückgabewert des gedrückten Knopfs zurück."""
    warnung = kopf
    abbruch = optionen[-1][1]
    ergebnis = {"wert": abbruch}
    d = tk.Toplevel(eltern)
    d.title(gui_einstellungen.TITEL)
    d.transient(eltern)
    d.resizable(False, False)
    rahmen = ttk.Frame(d, padding=(18, 16, 18, 12))
    rahmen.pack(fill="both", expand=True)
    if warnung:
        kopf = ttk.Frame(rahmen)
        kopf.pack(anchor="w", fill="x", pady=(0, 10))
        try:
            ttk.Label(kopf, image=f"::tk::icons::{symbol}").pack(side="left", padx=(0, 10))
        except tk.TclError:
            pass
        schrift = tkfont.nametofont("TkDefaultFont").copy()
        schrift.configure(weight="bold", size=schrift.cget("size") + 2)
        ttk.Label(kopf, text=warnung, foreground=kopf_farbe or gui_system.WARN_ROT, font=schrift, wraplength=440,
                  justify="left").pack(side="left")
    if abschnitte:
        _abschnitte_zeigen(rahmen, abschnitte)
    else:
        ttk.Label(rahmen, text=text, wraplength=480, justify="left").pack(anchor="w")
    leiste = ttk.Frame(rahmen)
    leiste.pack(anchor="e", pady=(16, 0))
    # Stile „Gefahr.TButton“ und „Primaer.TButton“ legt gui_stil.richte_neuen_stil_ein an

    def waehle(wert):
        ergebnis["wert"] = wert
        d.destroy()

    knoepfe = []
    for i, (beschriftung, wert) in enumerate(optionen):
        k = ttk.Button(leiste, text=beschriftung, command=lambda w=wert: waehle(w),
                       style="Gefahr.TButton" if i in gefahr else "Primaer.TButton" if i == primaer else "TButton")
        k.pack(side="left", padx=(8, 0))
        knoepfe.append(k)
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
            if user32 is not None and user32.GetForegroundWindow() == h:   # Hauptfenster vorne -> Rückfrage darüber
                nach_vorne()
            d.after(takt, pruefen)
        except tk.TclError:
            pass
    d.after(takt, pruefen)
    return blinkt


LETZTER_DIALOG = None


class Hinweis:
    """Kleines Hilfefenster beim Überfahren mit der Maus. Schritt 152 (Nutzer 27.11.2026): dunkel im neuen Stil, erscheint
    nach kurzer Pause rechts neben dem Mauszeiger unter dem Element - verdeckt die Beschriftung links nicht mehr."""
    VERZOEGERUNG_MS = 450

    def __init__(self, widget, text):
        self.widget, self.text, self.fenster, self._plan = widget, text, None, None
        if text:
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
        if self.fenster:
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
