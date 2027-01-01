"""Fotiqueta: Programmordner, Bildschirm und Fensterlage, ExifTool finden, Dokumente, Herunterfahren, Updates.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import re
import sys
import glob
import json
import subprocess
import Fotiqueta_kern as ft
import ft_sprache                      # Schritt 212: Anzeigetexte aus sprachen\<kürzel>\system.json
import gui_einstellungen


def _system_text(*pfad, **werte):
    return ft_sprache.text("system", *pfad, **werte)


# ----------------------------------------------------------------------------------------------------------------
# Programme finden
# ----------------------------------------------------------------------------------------------------------------
def programm_ordner():
    """Ordner der EXE bzw. dieses Skripts."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def download_ordner():
    """Schritt 174: Ordner „Downloads“ des Benutzers (Windows: der eingestellte, auch wenn er verschoben wurde) -
    Vorschlag für Export/Import. Rückfall: ~/Downloads, sonst der Benutzerordner."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                            ("Data4", ctypes.c_ubyte * 8)]
            # FOLDERID_Downloads {374DE290-123F-4565-9164-39C4925E467B}
            fid = GUID(0x374DE290, 0x123F, 0x4565, (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))
            zeiger = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(fid), 0, None, ctypes.byref(zeiger)) == 0:
                pfad = zeiger.value
                ctypes.windll.ole32.CoTaskMemFree(zeiger)
                if pfad and os.path.isdir(pfad):
                    return pfad
        except Exception:
            pass
    pfad = os.path.join(os.path.expanduser("~"), "Downloads")
    return pfad if os.path.isdir(pfad) else os.path.expanduser("~")


def programm_exe():
    """Pfad der laufenden Fotiqueta.exe - None beim Start aus Python (dort keine Desktop-Verknüpfung)."""
    return sys.executable if getattr(sys, "frozen", False) else None


def arbeitsbereich(root=None):
    """Schritt 82: (links, oben, rechts, unten) des Arbeitsbereichs - Hauptbildschirm OHNE Taskleiste."""
    if os.name == "nt":
        try:
            import ctypes
            import ctypes.wintypes
            r = ctypes.wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0):     # SPI_GETWORKAREA
                return r.left, r.top, r.right, r.bottom
        except (OSError, AttributeError):
            pass
    if root is not None:
        return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 60
    return 0, 0, 1920, 1020


def fensterrahmen():
    """Schritt 82: (breite, hoehe), die Windows um den Fensterinhalt legt (Ränder + Titelleiste) - geschätzt aus den
    Systemmaßen; nach dem Anzeigen misst die Oberfläche nach."""
    if os.name == "nt":
        try:
            import ctypes
            m = ctypes.windll.user32.GetSystemMetrics
            rand = m(32) + m(92)                     # SM_CXFRAME + SM_CXPADDEDBORDER
            return 2 * rand, m(4) + 2 * (m(33) + m(92))   # SM_CYCAPTION + 2 x (SM_CYFRAME + Polster)
        except (OSError, AttributeError):
            pass
    return 16, 45


def passende_geometrie(breite, hoehe, x, y, bereich, rahmen):
    """Schritt 82: Größe und Lage so begrenzen, dass das Fenster samt Titelleiste ganz im Arbeitsbereich liegt
    (Tk: x/y = linke obere Ecke des Rahmens, Breite/Höhe = Inhalt)."""
    links, oben, rechts, unten = bereich
    rb, rh = rahmen
    breite = max(200, min(breite, rechts - links - rb))
    hoehe = max(200, min(hoehe, unten - oben - rh))
    x = min(max(x, links), rechts - rb - breite)
    y = min(max(y, oben), unten - rh - hoehe)
    return breite, hoehe, x, y


def lies_geometrie(text):
    """'1324x900+10+20' -> (1324, 900, 10, 20) oder None."""
    m = re.fullmatch(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", str(text or "").strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3).replace("+-", "-").replace("--", "+")), \
        int(m.group(4).replace("+-", "-").replace("--", "+"))


SYMBOL_DATEI = "Fotiqueta.ico"


def symbol_pfad():
    """Programmsymbol (Schritt 74): in der EXE eingebettet (PyInstaller-Entpackordner), sonst neben dem Skript."""
    for ordner in (getattr(sys, "_MEIPASS", ""), programm_ordner()):
        if ordner and os.path.isfile(os.path.join(ordner, SYMBOL_DATEI)):
            return os.path.join(ordner, SYMBOL_DATEI)
    return None


def setze_symbol(root):
    """Symbol für Hauptfenster und alle weiteren Fenster (default=); fehlt es, bleibt das Standardsymbol."""
    pfad = symbol_pfad()
    if not pfad or os.name != "nt":
        return None
    try:
        root.iconbitmap(default=pfad)
        return pfad
    except Exception:
        return None


def finde_exiftool(wunsch_ordner="", setzen=True):
    """
    Sucht ExifTool: gewählter Ordner, Ordner der Anwendung, dessen Unterordner 'exiftool', dann PATH.
    Setzt ft.EXIFTOOL auf den gefundenen Pfad. Gibt (pfad, version) oder (None, grund) zurück.
    """
    namen = ("exiftool.exe", "exiftool") if os.name == "nt" else ("exiftool",)
    kandidaten = []
    for ordner in (wunsch_ordner, programm_ordner(), os.path.join(programm_ordner(), "exiftool")):
        if ordner:
            kandidaten += [os.path.join(ordner, n) for n in namen]
    gefunden = next((k for k in kandidaten if os.path.isfile(k)), None)
    if not gefunden:
        # Schritt 257: nicht im aktuellen Ordner suchen (wie shutil.which); Schritt 258: PATH nur, wenn keiner der
        # eigenen Ordner passt (vorher wurde PATH immer zuerst durchsucht)
        im_path = ft.programm_pfad("exiftool")
        gefunden = im_path if os.path.isfile(im_path) else None
    if not gefunden:
        return None, _system_text("exiftool", "nicht_gefunden")
    try:
        res = subprocess.run([gefunden, "-ver"], capture_output=True, text=True, timeout=30,
                             stdin=subprocess.DEVNULL, creationflags=gui_einstellungen.KEIN_FENSTER)
        version = (res.stdout or "").strip()
        if res.returncode != 0 or not version:
            return None, _system_text("exiftool", "startet_nicht",
                            grund=(res.stderr or '').strip()[:80] or _system_text("exiftool", "ordner_fehlt"))
    except Exception as e:
        return None, _system_text("exiftool", "startet_nicht", grund=e)
    if setzen:          # externe Prüfung 15.12.2026: „Prüfen“ im Hintergrund ändert ihn während eines Laufs nicht
        ft.EXIFTOOL = gefunden
    return gefunden, version


def lade_modelle(url, server=None):
    """Modelle des KI-Servers (LM Studio bzw. Ollama, ft.KI_SERVER) mit der angegebenen Adresse (kurzer Timeout).
    Schritt 200 (externe Prüfung): die Adresse wird nur übergeben - vorher setzte „Prüfen“ (im Hintergrund-Thread)
    ft.LM_STUDIO_URL um, auch während eines Laufs."""
    return ft.modell_liste(url=url, server=server) if server else ft.modell_liste(url=url)


def neueste_datei(ordner, muster):
    """Neueste Datei zu einem Muster oder mehreren Mustern (Tupel)."""
    dateien = [d for m in ((muster,) if isinstance(muster, str) else muster)
               for d in glob.glob(os.path.join(glob.escape(ordner), m))]
    return max(dateien, key=os.path.getmtime) if dateien else None


def oeffne(pfad):
    if os.name == "nt":
        os.startfile(pfad)
    else:
        subprocess.Popen(["xdg-open", pfad])


# Anzeigetext -> Dateianfang (Schritt 212: Anzeigetext aus der Sprachdatei)
DOKUMENTE = {_system_text("dokumente", "anleitung"): "Anleitung_Fotiqueta",
             _system_text("dokumente", "release_notes"): "Release_Notes_Fotiqueta"}


# Schritt 73: Die Release-Notes erscheinen nur noch als Textdatei (ab V26.11.20); ältere PDFs werden weiter gefunden.
DOKUMENT_ENDUNGEN = {"Anleitung_Fotiqueta": ("pdf",), "Release_Notes_Fotiqueta": ("txt", "pdf")}


# Schritt 125: Anleitung in Teil-PDFs (Nutzerentscheid 24.11.2026); ältere „Anleitung_Fotiqueta_V*.pdf“ als Ersatz
ANLEITUNG_ORDNER, ANLEITUNG_EINSTIEG = "Anleitung", "00_Uebersicht.pdf"
# Schritt 462 (Nutzer 18.12.2026): Release-Notes dreisprachig wie bei Fotiqueta Albums - „Anleitung\<sprache>\Release_Notes“
RELEASE_NOTES = "Release_Notes"


def anleitung_sprachen():
    """Schritt 251 (Doku-Runde, Phase 5): Unterordner der Anleitung in der Reihenfolge, in der sie gesucht werden -
    zuerst die Programmsprache („Anleitung\\en“, „Anleitung\\es“), dann die deutsche Fassung („Anleitung\\de“, seit
    Schritt 252 - Nutzerwunsch, alle Sprachen gleich), zuletzt „Anleitung“ selbst (Aufbau bis V26.11.30). Gleiche
    Dateinamen in allen Sprachen. Der Kern lädt ft_sprache beim Start neu - deshalb über sys.modules (siehe
    CLAUDE.md)."""
    sprache = getattr(sys.modules.get("ft_sprache", ft_sprache), "SPRACHE", "de") or "de"
    return ([sprache] if sprache != "de" else []) + ["de", ""]


def anleitung_teil(ordner, datei):
    """Pfad eines Teils der Anleitung unter „ordner“ in der Programmsprache (sonst deutsch) - None, wenn er fehlt."""
    for unter in anleitung_sprachen():
        pfad = os.path.join(ordner, ANLEITUNG_ORDNER, unter, datei) if unter else os.path.join(ordner, ANLEITUNG_ORDNER, datei)
        if os.path.isfile(pfad):
            return pfad
    return None


def anleitung_adresse(teil_md):
    """GitHub-Fassung eines Teils (Markdown) in der Programmsprache (deutsch: „Anleitung/de“)."""
    return f"{ft.PROJEKT_URL}/blob/main/{ANLEITUNG_ORDNER}/{anleitung_sprachen()[0]}/{teil_md}"


def finde_dokument(praefix):
    """Anleitung (PDF) bzw. Release-Notes (TXT): neben der EXE (Windows-ZIP) oder eine Ebene darüber (EXE in
    "dist"). Bevorzugt die Datei zur laufenden Version, sonst die neueste. None, wenn keine da ist.
    Seit Schritt 125: Anleitung in Teilen im Ordner „Anleitung“, Einstieg „00_Uebersicht.pdf“ (ohne Versionsnummer);
    seit Schritt 251 zuerst in der Programmsprache („Anleitung\\en\\00_Uebersicht.pdf“)."""
    if praefix == "Anleitung_Fotiqueta":
        for ordner in (programm_ordner(), os.path.dirname(programm_ordner())):
            teil = anleitung_teil(ordner, ANLEITUNG_EINSTIEG)
            if teil:
                return teil
    if praefix == "Release_Notes_Fotiqueta":             # Schritt 462: in der Programmsprache, sonst deutsch
        for ordner in (programm_ordner(), os.path.dirname(programm_ordner())):
            for endung in ("pdf", "md"):
                teil = anleitung_teil(ordner, f"{RELEASE_NOTES}.{endung}")
                if teil:
                    return teil
    for ordner in (programm_ordner(), os.path.dirname(programm_ordner())):
        for endung in DOKUMENT_ENDUNGEN.get(praefix, ("pdf",)):
            genau = os.path.join(ordner, f"{praefix}_V{ft.VERSION}.{endung}")
            if os.path.isfile(genau):
                return genau
        for endung in DOKUMENT_ENDUNGEN.get(praefix, ("pdf",)):
            neueste = neueste_datei(ordner, f"{praefix}_V*.{endung}")
            if neueste:
                return neueste
    return None


def dokument_adresse(praefix):
    """Ersatz, wenn die Datei fehlt: die Fassung im GitHub-Projekt (Anleitung als Markdown, Release-Notes als Text)."""
    if not getattr(ft, "PROJEKT_URL", ""):
        return None
    if praefix == "Anleitung_Fotiqueta":                 # Schritt 125: Übersicht der Teile (auf GitHub lesbar)
        return anleitung_adresse(f"{ANLEITUNG_EINSTIEG[:-4]}.md")
    if praefix == "Release_Notes_Fotiqueta":             # Schritt 462: Release-Notes in der Programmsprache
        return anleitung_adresse(f"{RELEASE_NOTES}.md")
    endung = "txt" if DOKUMENT_ENDUNGEN.get(praefix, ("pdf",))[0] == "txt" else "md"
    return f"{ft.PROJEKT_URL}/blob/main/{praefix}_V{ft.VERSION}.{endung}"


def oeffne_dokument(praefix):
    pfad = finde_dokument(praefix)
    if pfad:
        oeffne(pfad)
        return pfad
    adresse = dokument_adresse(praefix)
    if adresse:
        oeffne_adresse(adresse)
    return adresse


def oeffne_adresse(adresse):
    import webbrowser
    webbrowser.open(adresse)


# Schritt 152 (Nutzerentscheid 27.11.2026): „Hilfe zu dieser Seite“ und F1 öffnen den passenden Teil der Anleitung.
# Schlüssel: (Seite, Unterreiter) - Unterreiter nur bei „Fotos taggen“. Seit der Doku-Runde (Schritt 168) hat der
# Tag-Editor einen eigenen Teil 06; die Teile danach sind eine Nummer weiter gerückt.
HILFE_TEILE = {("taggen", "durchlauf"): "04_Fotos_taggen", ("taggen", "ki"): "10_KI",
               ("taggen", "tags"): "09_Schlagwoerter", ("taggen", "meta"): "08_Metadaten_schreiben",
               ("gesichter", None): "05_Gesichter", ("tageditor", None): "06_Tag_Editor",
               # Schritt 188/196: Teil 05 „Gesichter & Haustiere“ (Dateiname bleibt) - gleiche Bedienung
               ("haustiere", None): "05_Gesichter",
               ("sicherungen", None): "11_Sicherungen", ("bereinigen", None): "12_Ordner_bereinigen",
               ("ordnerangaben", None): "06_Tag_Editor",          # Schritt 307: feste Tags & Ort stehen in Teil 06
               ("pruefen", None): "12_Ordner_bereinigen",         # Schritt 430
               ("alben", None): "17_Alben",                       # Schritt 376: eigener Teil (Schritt 340: vorher 06)
               ("verzeichnis", None): "18_Inhaltsverzeichnis",    # Schritt 560
               ("system", None): "10_KI"}


def hilfe_pfad(teil):
    """Teil-PDF der Anleitung neben der EXE (oder eine Ebene darüber, EXE in „dist“) - None, wenn es fehlt.
    Seit Schritt 251 zuerst in der Programmsprache (Anleitung\\en, Anleitung\\es), sonst deutsch."""
    for ordner in (programm_ordner(), os.path.dirname(programm_ordner())):
        pfad = anleitung_teil(ordner, teil + ".pdf")
        if pfad:
            return pfad
    return None


def oeffne_hilfe(teil):
    """Teil der Anleitung öffnen; fehlt das PDF, die Fassung auf GitHub (wie die Links oben rechts)."""
    pfad = hilfe_pfad(teil)
    if pfad:
        oeffne(pfad)
        return pfad
    if getattr(ft, "PROJEKT_URL", ""):
        adresse = anleitung_adresse(f"{teil}.md")
        oeffne_adresse(adresse)
        return adresse
    return None


# Designregel 9: dieselben Werte wie gui_stil.ROT / gui_stil.GRUEN (gui_system darf gui_stil nicht importieren)
WARN_ROT, OK_GRUEN = "#c62828", "#166534"


HERUNTERFAHREN_SEKUNDEN = 120       # Vorwarnzeit vor dem Herunterfahren nach einem Lauf (Schritt 53)


OHNE_KONSOLE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def herunterfahren_planen(sekunden=HERUNTERFAHREN_SEKUNDEN):
    """Windows-Herunterfahren mit Vorwarnung planen ('shutdown /s /t'). Gibt eine Fehlermeldung zurück oder None."""
    try:
        r = subprocess.run([ft.programm_pfad("shutdown"), "/s", "/t", str(int(sekunden)), "/c",
                            _system_text("herunterfahren")],
                           capture_output=True, text=True, creationflags=OHNE_KONSOLE)
        return None if r.returncode == 0 else (r.stderr or r.stdout or _system_text("rueckgabewert", wert=r.returncode)).strip()
    except OSError as e:
        return str(e)


def herunterfahren_abbrechen():
    """Geplantes Herunterfahren abbrechen ('shutdown /a'). Gibt eine Fehlermeldung zurück oder None."""
    try:
        r = subprocess.run([ft.programm_pfad("shutdown"), "/a"], capture_output=True, text=True, creationflags=OHNE_KONSOLE)
        return None if r.returncode == 0 else (r.stderr or r.stdout or _system_text("rueckgabewert", wert=r.returncode)).strip()
    except OSError as e:
        return str(e)


def versions_tupel(text):
    """'v26.11.20' / 'V26.11.20' / '26.11.20' -> (26, 11, 20); None, wenn keine Version erkennbar ist."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(x) for x in m.groups()) if m else None


def neueste_version_online(timeout=10):
    """Fragt das neueste Release im GitHub-Projekt ab: (Versionstext, Adresse der Release-Seite).
    Übertragen wird nur die Programmkennung (User-Agent) - wie bei jedem Aufruf einer Webseite."""
    import urllib.request
    api = ft.PROJEKT_URL.replace("https://github.com/", "https://api.github.com/repos/").rstrip("/") + "/releases/latest"
    anfrage = urllib.request.Request(api, headers={"User-Agent": ft.programm_kennung(),
                                                   "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
        daten = json.loads(antwort.read(5_000_000).decode("utf-8"))      # Schritt 375: Obergrenze (externe Prüfung)
    # Schritt 247 (externe Prüfung): nur eine Release-Seite auf github.com öffnen - sonst die eigene Projektseite
    adresse = str(daten.get("html_url") or "")
    if not adresse.startswith("https://github.com/"):
        adresse = ft.PROJEKT_URL + "/releases"
    return daten.get("tag_name") or daten.get("name") or "", adresse


def update_meldung(installiert, online):
    """(neuer, Text) für das Ergebnis der Update-Prüfung."""
    i, o = versions_tupel(installiert), versions_tupel(online)
    if o and i and o > i:
        return True, _system_text("update", "neuer", neu=".".join(f"{x:02d}" for x in o), installiert=installiert)
    if o and i:
        return False, _system_text("update", "aktuell", installiert=installiert)
    return False, _system_text("update", "nicht_vergleichbar", online=online or _system_text("update", "unbekannt"))


def arbeitsbereich_bei(x, y, widget):
    """(links, oben, rechts, unten) des Bildschirms an Punkt x, y OHNE Taskleiste (Windows: Monitor-Arbeitsbereich,
    auch bei mehreren Bildschirmen). Sonst ganzer Bildschirm."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                            ("dwFlags", wintypes.DWORD)]
            u = ctypes.windll.user32
            u.MonitorFromPoint.restype = ctypes.c_void_p
            u.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
            u.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
            mon = u.MonitorFromPoint(wintypes.POINT(int(x), int(y)), 2)        # 2 = nächster Monitor
            info = MONITORINFO()
            info.cbSize = ctypes.sizeof(MONITORINFO)
            if mon and u.GetMonitorInfoW(mon, ctypes.byref(info)):
                r = info.rcWork
                return r.left, r.top, r.right, r.bottom
        except Exception:
            pass
    return 0, 0, widget.winfo_screenwidth(), widget.winfo_screenheight()
