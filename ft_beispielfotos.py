"""Fotiqueta: Beispielfotos herunterladen, prüfen, entpacken und wieder löschen (Schritt 296).

Teil des Kerns (Fotiqueta_kern.py), bewusst NICHT in der Fassade (_MODULE): nur als ft_beispielfotos.NAME ansprechen.
Die Oberfläche (gui_datenpflege, Seite „Technik & System“) fragt vorher nach und zeigt nur an; hier steht der Ablauf,
damit er ohne Fenster testbar ist.

Die Beispielfotos (39 Fotos ohne Personen und ohne Tags) liegen als eigenes Release mit dem Tag „beispielfotos“
(Pre-release, damit „Nach Updates suchen“ weiter die Programmversion sieht) im GitHub-Projekt. Fotiqueta lädt nur
von dieser einen Adresse, prüft die SHA256-Prüfsumme und entpackt erst danach - nur JPEG- und Textdateien im
erwarteten Ordner. Das veröffentlichte ZIP darf deshalb nie ausgetauscht werden: frühere Programmversionen prüfen
es mit ihrer eingetragenen Prüfsumme. Neue Beispielfotos = neues ZIP + neue Werte hier (das Werkzeug
beispielfotos.py nennt sie).

Texte: keine eigenen. Fehler kommen als BeispielfotosFehler mit Schlüssel; die Oberfläche übersetzt sie (haupt.json,
Abschnitt „beispielfotos“ › „fehler“). Logik prüft nie Anzeigetext.
"""
import hashlib
import os
import shutil
import tempfile
import time
import urllib.request
import zipfile

import ft_einstellungen as E
import ft_zahlen                       # Schritt 564: ersetze_sicher
import ft_ort                          # programm_kennung() - dieselbe Kennung wie bei OpenStreetMap und GitHub

RELEASE_TAG = "beispielfotos"
ZIP_NAME = "Fotiqueta_Beispielfotos.zip"
ORDNER_NAME = "Fotiqueta_Beispielfotos"          # Wurzelordner im ZIP = Ordner unter „Dokumente“
# Vom Werkzeug beispielfotos.py (Schritt 295/296) - bei neuen Beispielfotos dort ablesen und hier eintragen
SHA256 = "f455e26b9e65483f3ebc79c432822339be3dd52c37a3ed7a0111c83f08553bd1"
GROESSE = 44_546_298                             # Bytes (für die Rückfrage und als Obergrenze beim Laden)
ANZAHL_FOTOS = 42
KENNDATEIEN = ("LIESMICH.txt", "README.txt", "LEAME.txt")   # daran erkennt Fotiqueta „seinen“ Ordner
ENDUNGEN = (".jpg", ".jpeg", ".txt")
BLOCK = 1 << 20


class BeispielfotosFehler(Exception):
    """Fehler mit Schlüssel für die Oberfläche: adresse, zu_gross, pruefsumme, zip_inhalt, vorhanden,
    nicht_beispielordner, papierkorb, nicht_geloescht."""

    def __init__(self, schluessel, **werte):
        super().__init__(schluessel)
        self.schluessel = schluessel
        self.werte = werte


def adresse():
    """Feste Download-Adresse des ZIPs im GitHub-Projekt."""
    return f"{E.PROJEKT_URL.rstrip('/')}/releases/download/{RELEASE_TAG}/{ZIP_NAME}"


def dokumente_ordner():
    """Ordner „Dokumente“ des Benutzers (Windows: der eingestellte, auch wenn er verschoben wurde oder in OneDrive
    liegt). Rückfall: ~/Documents, sonst der Benutzerordner."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                            ("Data4", ctypes.c_ubyte * 8)]
            # FOLDERID_Documents {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
            fid = GUID(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
            zeiger = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(fid), 0, None, ctypes.byref(zeiger)) == 0:
                pfad = zeiger.value
                ctypes.windll.ole32.CoTaskMemFree(zeiger)
                if pfad and os.path.isdir(pfad):
                    return pfad
        except Exception:
            pass
    pfad = os.path.join(os.path.expanduser("~"), "Documents")
    return pfad if os.path.isdir(pfad) else os.path.expanduser("~")


def ziel_ordner(basis=None):
    """Hierhin kommen die Beispielfotos: <Dokumente>\\Fotiqueta_Beispielfotos."""
    return os.path.join(basis or dokumente_ordner(), ORDNER_NAME)


def vorhanden(ordner):
    """Ist das ein Beispielfoto-Ordner von Fotiqueta? (Name und mindestens eine der LIESMICH-Dateien.)"""
    return (os.path.basename(os.path.normpath(ordner or "")) == ORDNER_NAME and os.path.isdir(ordner)
            and any(os.path.isfile(os.path.join(ordner, n)) for n in KENNDATEIEN))


def anzahl_fotos(ordner):
    """JPEG-Dateien im Ordner und seinen Unterordnern."""
    return sum(1 for _, _, namen in os.walk(ordner) for n in namen if n.lower().endswith((".jpg", ".jpeg")))


def herunterladen(ziel_datei, url=None, sha256=None, max_bytes=None, oeffnen=None, timeout=30):
    """Lädt das ZIP nach ziel_datei und prüft dabei die Prüfsumme. Nur https - auch nach Weiterleitungen (GitHub
    leitet auf seinen Dateispeicher um). Größer als erwartet oder falsche Prüfsumme: Datei weg, Fehler.
    oeffnen: für Tests (Ersatz für urllib.request.urlopen)."""
    url = url or adresse()
    sha256 = (sha256 or SHA256).lower()
    max_bytes = max_bytes or GROESSE + (1 << 20)
    if not url.lower().startswith("https://"):
        raise BeispielfotosFehler("adresse", adresse=url)
    anfrage = urllib.request.Request(url, headers={"User-Agent": ft_ort.programm_kennung()})
    pruef = hashlib.sha256()
    gelesen = 0
    try:
        with (oeffnen or urllib.request.urlopen)(anfrage, timeout=timeout) as antwort:
            endgueltig = str(getattr(antwort, "geturl", lambda: url)() or url)
            if not endgueltig.lower().startswith("https://"):
                raise BeispielfotosFehler("adresse", adresse=endgueltig)
            with open(ziel_datei, "wb") as f:
                while True:
                    block = antwort.read(BLOCK)
                    if not block:
                        break
                    gelesen += len(block)
                    if gelesen > max_bytes:
                        raise BeispielfotosFehler("zu_gross", groesse=gelesen)
                    pruef.update(block)
                    f.write(block)
        if pruef.hexdigest() != sha256:
            raise BeispielfotosFehler("pruefsumme")
    except BaseException:
        try:
            os.remove(ziel_datei)
        except OSError:
            pass
        raise
    return gelesen


def _eintraege_pruefen(zf, max_bytes):
    """Nur Ordner ORDNER_NAME/…, keine absoluten Pfade und kein „..“, nur JPEG/Text, Gesamtgröße begrenzt."""
    summe = 0
    for info in zf.infolist():
        name = info.filename
        teile = name.rstrip("/").split("/")
        if (not name.startswith(ORDNER_NAME + "/") or "\\" in name or ":" in name or ".." in teile
                or any(not t for t in teile)):
            raise BeispielfotosFehler("zip_inhalt", name=name)
        if not info.is_dir() and not name.lower().endswith(ENDUNGEN):
            raise BeispielfotosFehler("zip_inhalt", name=name)
        summe += info.file_size
        if summe > max_bytes:
            raise BeispielfotosFehler("zu_gross", groesse=summe)


def entpacken(zip_pfad, basis, max_bytes=None):
    """Entpackt nach <basis>\\Fotiqueta_Beispielfotos - erst in einen Hilfsordner daneben, dann in einem Schritt an
    seinen Platz (ein abgebrochenes Entpacken hinterlässt keinen halben Ordner). Dateidatum = Aufnahmedatum (wie im
    ZIP). Rückgabe: (Ordner, Anzahl Fotos)."""
    ziel = ziel_ordner(basis)
    if os.path.exists(ziel):
        raise BeispielfotosFehler("vorhanden", ordner=ziel)
    hilfe = tempfile.mkdtemp(prefix=".fotiqueta_beispielfotos_", dir=basis)
    try:
        with zipfile.ZipFile(zip_pfad) as zf:
            _eintraege_pruefen(zf, max_bytes or 2 * GROESSE)
            for info in zf.infolist():
                pfad = os.path.join(hilfe, *info.filename.rstrip("/").split("/"))
                if info.is_dir():
                    os.makedirs(pfad, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(pfad), exist_ok=True)
                with zf.open(info) as quelle, open(pfad, "wb") as aus:
                    shutil.copyfileobj(quelle, aus, BLOCK)
                try:
                    zeit = time.mktime(info.date_time + (0, 0, -1))
                    os.utime(pfad, (zeit, zeit))
                except (OverflowError, ValueError, OSError):
                    pass
        os.replace(os.path.join(hilfe, ORDNER_NAME), ziel)
    finally:
        shutil.rmtree(hilfe, ignore_errors=True)
    return ziel, anzahl_fotos(ziel)


def holen(basis=None, url=None, sha256=None, oeffnen=None, ersetzen=False):
    """Herunterladen, prüfen, entpacken - die ZIP-Datei selbst wird danach gelöscht. Rückgabe: (Ordner, Anzahl).
    ersetzen=True (Schritt 321, Code-Prüfung): vorhandene Beispielfotos erst dann in den Papierkorb, wenn die neuen
    vollständig geladen und entpackt sind - vorher wurde der alte Ordner zuerst gelöscht, und ein gescheiterter
    Download (kein Internet) ließ gar keine Beispielfotos zurück."""
    basis = basis or dokumente_ordner()
    os.makedirs(basis, exist_ok=True)
    ziel = ziel_ordner(basis)
    alt_da = os.path.exists(ziel)
    if alt_da and not ersetzen:
        raise BeispielfotosFehler("vorhanden", ordner=ziel)
    zip_pfad = os.path.join(basis, f".{ORDNER_NAME}_download.zip")
    neu_basis = tempfile.mkdtemp(prefix=".fotiqueta_beispielfotos_neu_", dir=basis) if alt_da else basis
    try:
        herunterladen(zip_pfad, url=url, sha256=sha256, oeffnen=oeffnen)
        ordner, anzahl = entpacken(zip_pfad, neu_basis)
        if alt_da:
            loeschen(ziel)                               # nur ein echter Beispielordner, in den Papierkorb
            # Schritt 564 (externe Prüfung 31.12.2026): hält Windows den neuen Ordner kurz fest (Virenscanner, Synchronisierung),
            # wiederholen, sonst kopieren - vorher waren die neuen Fotos dann weg und die alten im Papierkorb
            try:
                ft_zahlen.ersetze_sicher(ordner, ziel, behalten=True)
            except OSError:
                shutil.copytree(ordner, ziel, dirs_exist_ok=True)
            ordner = ziel
        return ordner, anzahl
    finally:
        try:
            os.remove(zip_pfad)
        except OSError:
            pass
        if alt_da:
            shutil.rmtree(neu_basis, ignore_errors=True)


def in_papierkorb(pfad):
    """Datei oder Ordner in den Windows-Papierkorb (SHFileOperationW mit „Rückgängig erlauben“). Auf Laufwerken
    ohne Papierkorb fragt Windows selbst, ob endgültig gelöscht werden soll. Andere Systeme: Fehler."""
    if os.name != "nt":
        raise BeispielfotosFehler("papierkorb", fehler="Windows")
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", ctypes.c_void_p),
                    ("pTo", ctypes.c_void_p), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI, FOF_WANTNUKEWARNING = \
        3, 0x4, 0x10, 0x40, 0x400, 0x4000
    puffer = ctypes.create_unicode_buffer(os.path.abspath(pfad) + "\0")       # Liste endet mit zwei Nullen
    op = SHFILEOPSTRUCTW(None, FO_DELETE, ctypes.cast(puffer, ctypes.c_void_p), None,
                         FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI | FOF_WANTNUKEWARNING,
                         False, None, None)
    ergebnis = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if ergebnis != 0 or op.fAnyOperationsAborted:
        raise BeispielfotosFehler("papierkorb", fehler=f"0x{ergebnis:X}" if ergebnis else "abgebrochen")


def loeschen(ordner, papierkorb=None):
    """Beispielfoto-Ordner in den Papierkorb - nur, wenn er wirklich einer ist (Name + LIESMICH), nie einen anderen
    Ordner. Sicherungen von Läufen mit den Beispielfotos liegen im Sicherungsordner und bleiben."""
    if not vorhanden(ordner):
        raise BeispielfotosFehler("nicht_beispielordner", ordner=ordner)
    (papierkorb or in_papierkorb)(ordner)
    if os.path.exists(ordner):
        raise BeispielfotosFehler("nicht_geloescht", ordner=ordner)
