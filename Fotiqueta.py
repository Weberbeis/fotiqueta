"""
Fotiqueta - grafische Oberfläche (Windows) für Fotiqueta_kern.py

Start ohne EXE:  python Fotiqueta.py          (Fotiqueta_kern.py muss im selben Ordner liegen)
EXE bauen:       EXE_erstellen.bat doppelklicken     ->  dist\\Fotiqueta.exe

Die eigentliche Arbeit macht unverändert Fotiqueta_kern.py. Die Oberfläche setzt nur dessen Einstellungen,
startet den Lauf im Hintergrund, zeigt Ausgabe und Fortschritt an und kann nach dem aktuellen Bild sauber stoppen.
Die Einstellungen der Oberfläche werden in %APPDATA%\\Fotiqueta\\gui_einstellungen.json gespeichert.
"""
import os
import sys
import gc
import types

# Ohne Konsole (EXE / pythonw) gibt es kein stdout - Ausgaben dürfen trotzdem nicht abstürzen
class _Stumm:
    def write(self, *_):
        return 0

    def flush(self):
        pass


if sys.stdout is None:
    sys.stdout = _Stumm()
if sys.stderr is None:
    sys.stderr = _Stumm()



def _sprache_dialog(vorschlag):
    """Schritt 230: kleines Fenster „Sprache · Language · Idioma“ beim ersten Start - VOR dem Laden von Kern und
    Oberfläche (sie lesen ihre Texte beim Laden). Farben wie gui_stil (das hier noch nicht geladen werden darf)."""
    import tkinter as tk_
    from tkinter import ttk as ttk_
    import ft_sprache as sp
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    blau, grau, weiss, schrift = "#204b87", "#667085", "#ffffff", "Segoe UI"     # AKZENT_DUNKEL, GRAU, KARTE
    r = tk_.Tk()
    r.title("Fotiqueta")
    r.configure(bg=weiss)
    r.resizable(False, False)
    for ordner in (getattr(sys, "_MEIPASS", ""), os.path.dirname(os.path.abspath(__file__))):
        ico = os.path.join(ordner, "Fotiqueta.ico")
        if ordner and os.path.isfile(ico):
            try:
                r.iconbitmap(ico)
            except tk_.TclError:
                pass
            break
    rahmen = tk_.Frame(r, bg=weiss, padx=28, pady=22)
    rahmen.pack(fill="both", expand=True)
    kopf = " · ".join(sp.eintrag("allgemein", "sprache_wort", sprache=k) or k for k in sp.verfuegbar())
    tk_.Label(rahmen, text=kopf, font=(schrift, 14, "bold"), fg=blau, bg=weiss).pack(anchor="w", pady=(0, 12))
    wahl = tk_.StringVar(value=vorschlag)
    st = ttk_.Style(r)
    st.configure("Sprache.TRadiobutton", background=weiss, font=(schrift, 11))
    for k, name in sp.namen():
        ttk_.Radiobutton(rahmen, text=name, value=k, variable=wahl, style="Sprache.TRadiobutton").pack(anchor="w", pady=2)
    hinweis = tk_.Label(rahmen, font=(schrift, 9), fg=grau, bg=weiss, justify="left", wraplength=360)
    hinweis.pack(anchor="w", pady=(12, 14))
    knopf = ttk_.Button(rahmen, command=r.destroy)
    knopf.pack(anchor="e")

    def zeigen(*_):                        # Hinweis und Knopf in der gerade gewählten Sprache
        hinweis.configure(text=sp.eintrag("allgemein", "sprache_spaeter", sprache=wahl.get()) or "")
        knopf.configure(text=sp.eintrag("allgemein", "ok", sprache=wahl.get()) or "OK")
    wahl.trace_add("write", zeigen)
    zeigen()
    r.bind("<Return>", lambda e: r.destroy())
    r.bind("<Escape>", lambda e: r.destroy())
    r.protocol("WM_DELETE_WINDOW", r.destroy)          # Schließen = gewählte (vorgeschlagene) Sprache
    r.update_idletasks()
    x = (r.winfo_screenwidth() - r.winfo_reqwidth()) // 2
    y = (r.winfo_screenheight() - r.winfo_reqheight()) // 3
    r.geometry(f"+{max(0, x)}+{max(0, y)}")
    r.attributes("-topmost", True)
    r.after(300, lambda: r.attributes("-topmost", False))
    knopf.focus_set()
    ergebnis = {}
    wahl.trace_add("write", lambda *_: ergebnis.__setitem__("k", wahl.get()))
    ergebnis["k"] = vorschlag
    r.mainloop()
    return ergebnis["k"]


# Schritt 230: erster Start nach der Installation (noch keine Einstellungen) - Sprache erfragen, bevor etwas geladen wird
if __name__ == "__main__":
    import ft_sprache as _sp
    _sp.erststart(frage=_sprache_dialog)

# Schritt 229 (Phase 3): die Programmsprache liest der Kern beim Laden (nach dem Neuladen seiner Module) - die Module
# der Oberfläche werden erst danach geladen und lesen ihre Texte in dieser Sprache
import Fotiqueta_kern as ft
try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None

# --- Module der Oberfläche (seit Schritt 149) -------------------------------------------------------------------
# Die Oberfläche ist auf Module verteilt: gui_einstellungen, gui_system, gui_dialoge, gui_texte, gui_stil, gui_problemfotos, gui_nacharbeiten, gui_gesichter, gui_tageditor, gui_seite_einstellungen, gui_seite_gesichter, gui_seite_sicherungen, gui_seite_bereinigen, gui_haupt.
# Tests und Hilfsskripte sprechen weiterhin nur diese Datei an (gui.waehle_knopf = Attrappe, gui.App(...), gui.X lesen).
# Damit das überall ankommt, ist diese Datei eine "Fassade" - genau wie der Kern (Schritt 48):
#   - Lesen (gui.NAME): Steht NAME nicht hier, wird er im zuständigen Modul gelesen - immer der aktuelle Wert.
#   - Setzen (gui.NAME = Wert): wird in jedes Modul geschrieben, in dem NAME steht; steht er nirgends, in alle.
# Bei jedem Laden dieser Datei werden die Module frisch geladen (eigener Zustand, passend zum gerade geladenen Kern).
_HIER = os.path.dirname(os.path.abspath(__file__))
if _HIER not in sys.path:
    sys.path.insert(0, _HIER)
_MODULNAMEN = ('gui_einstellungen', 'gui_system', 'gui_dialoge', 'gui_texte', 'gui_stil', 'gui_problemfotos', 'gui_nacharbeiten', 'gui_gesichter', 'gui_alben', 'gui_tageditor', 'gui_seite_einstellungen', 'gui_seite_gesichter', 'gui_seite_sicherungen', 'gui_seite_bereinigen', 'gui_tiere', 'gui_seite_taggen', 'gui_seite_system', 'gui_lauf', 'gui_datenpflege', 'gui_uebersicht', 'gui_seite_alben', 'gui_seite_verzeichnis', 'gui_seite_pruefen', 'gui_haupt')
for _n in _MODULNAMEN:
    sys.modules.pop(_n, None)
import gui_einstellungen
import gui_system
import gui_dialoge
import gui_texte
import gui_stil
import gui_problemfotos
import gui_nacharbeiten
import gui_gesichter
import gui_alben
import gui_tageditor
import gui_seite_einstellungen
import gui_seite_gesichter
import gui_seite_sicherungen
import gui_seite_bereinigen
import gui_tiere
import gui_seite_taggen               # Schritt 275: Teile des Hauptfensters
import gui_seite_system
import gui_lauf
import gui_datenpflege
import gui_uebersicht
import gui_seite_alben
import gui_seite_verzeichnis
import gui_seite_pruefen
import gui_haupt
import uebergabe                      # Schritt 502: Übergabe von Fotiqueta Albums (nicht in _MODULE, nur uebergabe.NAME)
_MODULE = (gui_einstellungen, gui_system, gui_dialoge, gui_texte, gui_stil, gui_problemfotos, gui_nacharbeiten, gui_gesichter, gui_alben, gui_tageditor, gui_seite_einstellungen, gui_seite_gesichter, gui_seite_sicherungen, gui_seite_bereinigen, gui_tiere, gui_seite_taggen, gui_seite_system, gui_lauf, gui_datenpflege, gui_uebersicht, gui_seite_alben, gui_seite_verzeichnis, gui_seite_pruefen, gui_haupt)


def __getattr__(name):
    """gui.NAME lesen, wenn NAME in einem Modul steht (PEP 562)."""
    for m in _MODULE:
        if name in m.__dict__:
            return m.__dict__[name]
    raise AttributeError(f"Fotiqueta hat kein Attribut {name!r}")


class _Fassade(types.ModuleType):
    """gui.NAME = Wert / del gui.NAME an die Module weitergeben (siehe oben)."""
    def __setattr__(self, name, wert):
        ziele = [m for m in _MODULE if name in m.__dict__]
        if name in self.__dict__ or not ziele:
            super().__setattr__(name, wert)
        for m in ziele or _MODULE:
            setattr(m, name, wert)

    def __delattr__(self, name):
        gefunden = name in self.__dict__
        if gefunden:
            super().__delattr__(name)
        for m in _MODULE:
            if name in m.__dict__:
                delattr(m, name)
                gefunden = True
        if not gefunden:
            raise AttributeError(name)


def _eigenes_modul():
    """Das Modulobjekt dieser Datei (Tests laden sie auch unter anderem Namen, ohne Eintrag in sys.modules)."""
    for o in gc.get_referrers(globals()):
        if isinstance(o, types.ModuleType) and o.__dict__ is globals():
            return o
    raise RuntimeError("Modulobjekt der Oberfläche nicht gefunden")


_eigenes_modul().__class__ = _Fassade


PROGRAMM_SPERRE = None   # Schritt 137: bleibt bis zum Programmende gehalten (endet auch bei Absturz von selbst)


def programm_sperre_erwerben(pfad=None):
    """Schritt 137: nur EIN Programmfenster je PC. Rückgabe "ok" (Sperre gehalten), "laeuft" (ein anderes Fenster von
    Fotiqueta ist schon offen) oder "unmoeglich" (Sperrdatei nicht anlegbar - dann startet das Programm trotzdem;
    schreibende Läufe schützt weiterhin die Lauf-Sperre)."""
    global PROGRAMM_SPERRE
    sperre = ft.LaufSperre(pfad or ft.PROGRAMM_SPERR_DATEI)
    try:
        sperre.erwerben()
    except ft.SperreNichtMoeglich:
        return "unmoeglich"
    except RuntimeError:
        return "laeuft"
    PROGRAMM_SPERRE = sperre
    return "ok"


def fenstertitel_aller_sprachen():
    """Schritt 235 (Code-Prüfung): Der Fenstertitel enthält den Untertitel in der Programmsprache. Nach einem
    Sprachwechsel trägt das offene Fenster noch den Titel der alten Sprache - deshalb alle Sprachen durchprobieren
    (eigene zuerst)."""
    import ft_sprache
    titel = [gui_einstellungen.TITEL]
    for k in ft_sprache.verfuegbar():
        u = ft_sprache.eintrag("stil", "untertitel", sprache=k)
        if isinstance(u, str):
            t = f"Fotiqueta – {u} V{ft.VERSION}"
            if t not in titel:
                titel.append(t)
    return titel


def vorhandenes_fenster_zeigen():
    """Das schon offene Hauptfenster nach vorne holen (gleiche Version = gleicher Fenstertitel). True, wenn gefunden."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        user32 = ctypes.windll.user32
        h = 0
        for titel in fenstertitel_aller_sprachen():
            h = user32.FindWindowW(None, titel)
            if h:
                break
        if not h:
            return False
        if user32.IsIconic(h):
            user32.ShowWindow(h, 9)             # SW_RESTORE: minimiertes Fenster wiederherstellen
        user32.SetForegroundWindow(h)
        return True
    except Exception:
        return False


def hinweis_im_vordergrund(titel, text):
    """Schritt 147: Hinweis, der IMMER im Vordergrund bleibt (Nutzer 27.11.2026). Anlass: Der Hinweis des zweiten
    Programmstarts lag unbemerkt hinter anderen Fenstern; solange er offen war, lief der zweite Start weiter und
    hielt dist\\Fotiqueta.exe gesperrt – der EXE-Bau brach mit „noch geöffnet“ ab, obwohl das Hauptfenster zu war.
    Windows: MessageBoxW mit MB_TOPMOST | MB_SETFOREGROUND; sonst das übliche tk-Fenster."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, titel, 0x40 | 0x10000 | 0x40000)  # Info, Vordergrund, oben
            return
        except Exception:
            pass
    r = tk.Tk()
    r.withdraw()
    try:
        r.attributes("-topmost", True)
    except tk.TclError:
        pass
    messagebox.showinfo(titel, text, parent=r)
    r.destroy()


def starte_gui():
    if tk is None:
        print(__import__("ft_sprache").text("meldungen", "start", "tkinter"))
        return
    if os.name == "nt":
        try:                                   # scharfe Schrift auf hochauflösenden Bildschirmen
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    # Schritt 502: Übergabe von Fotiqueta Albums (--ordner, --ziel) - nur ein Bilderordner, nie Zugangsdaten
    start = uebergabe.argumente(sys.argv[1:], "fotiqueta", "albums")
    if programm_sperre_erwerben() == "laeuft":
        # Schritt 137: ein zweites Fenster würde dieselben Fotos, Sicherungen und KI-Protokolle beschreiben (Tag-Editor,
        # Gesichter, Ordner bereinigen haben keine eigene Sperre) - lieber das offene Fenster zeigen
        gezeigt = vorhandenes_fenster_zeigen()
        if start:          # Schritt 502: das offene Fenster holt die Übergabe selbst ab (uebergabe.json) - ohne Meldung
            return
        import ft_sprache                                      # Schritt 228: Startmeldung in der Programmsprache
        hinweis_im_vordergrund(gui_einstellungen.TITEL, ft_sprache.text("meldungen", "start", "offen")
                               + ft_sprache.text("meldungen", "start", "nach_vorne" if gezeigt else "taskleiste"))
        return
    root = tk.Tk()
    gui_haupt.App(root, uebergabe_start=start)
    gui_dialoge.meldungen_im_stil()                            # Schritt 420: auch einfache Meldungen in unserem Stil
    root.mainloop()
    programm_beenden()


SCHREIB_THREAD = "fotiqueta_schreibt"       # Namensanfang der Threads, auf die beim Beenden gewartet wird
SCHREIB_THREAD_WARTEN = 60                  # Sekunden je Thread


def programm_beenden():
    """Nach dem Schließen des Hauptfensters (Nutzer 27.11.2026: „Ein Programm kann offen bleiben, obwohl es beendet
    wird“): noch laufende ExifTool-Prozesse beenden, die Programm-Sperre freigeben und den Prozess sicher beenden -
    auch wenn ein Hintergrund-Thread (Anfrage an LM Studio, Einlesen, Vorschaubilder) noch arbeitet. Einstellungen
    und Fenster-Lage sind zu diesem Zeitpunkt schon gespeichert."""
    # Schritt 425 (Code-Durchsicht, gemessen): Reste der Fenster jetzt hier aufräumen. Räumte sonst ein noch schreibender
    # Thread sie auf, wartete er je Tk-Schrift 1 s auf die beendete Fensterschleife - der Export konnte so über die 60 s
    # unten hinaus dauern und wäre mitten im Schreiben beendet worden
    try:
        import gc
        gc.collect()
        gc.disable()
    except Exception:
        pass
    # externe Prüfung 15.12.2026: Album-Export, Inhaltsverzeichnis und HTML-Übersicht schreiben in eigenen Threads -
    # os._exit beendete sie mitten im Kopieren (halbe Dateien/.tmp im Zielordner). Erst auf sie warten (sie
    # brauchen evtl. noch ExifTool), dann ExifTool beenden und die Sperre freigeben.
    try:
        import threading
        for t in threading.enumerate():
            if t.name.startswith(SCHREIB_THREAD) and t.is_alive():
                t.join(timeout=SCHREIB_THREAD_WARTEN)
    except Exception:
        pass
    try:
        ft.beende_alle()
    except Exception:
        pass
    try:
        if PROGRAMM_SPERRE is not None:
            PROGRAMM_SPERRE.freigeben()
    except Exception:
        pass
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(0)


if __name__ == "__main__":
    starte_gui()
