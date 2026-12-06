"""Desktop-Verknüpfung für die EXE (Schritt 75).

Fotiqueta hat kein Installationsprogramm (ZIP entpacken), deshalb legt die Oberfläche die Verknüpfung auf
Wunsch selbst an: beim ersten Start der EXE eine Rückfrage, später über „Einstellungen ▾“. Nur über die
Windows-Schnittstellen (IShellLinkW/IPersistFile per ctypes, Desktop über SHGetKnownFolderPath - bei OneDrive liegt
er z. B. unter OneDrive\\Desktop); kein PowerShell-Aufruf, keine zusätzliche Bibliothek.
"""
import ctypes
import ft_sprache                      # Schritt 227: Meldungen aus sprachen\<kürzel>\
import json
import os
import uuid

NAME = "Fotiqueta.lnk"
BESCHREIBUNG = ft_sprache.text("meldungen", "verknuepfung")      # Schritt 227
_FOLDERID_DESKTOP = "B4BFCC3A-DB2C-424C-B029-7FE99A87C641"
_CLSID_SHELLLINK = "00021401-0000-0000-C000-000000000046"
_IID_ISHELLLINKW = "000214F9-0000-0000-C000-000000000046"
_IID_IPERSISTFILE = "0000010B-0000-0000-C000-000000000046"


class _GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8)]


def _guid(text):
    u = uuid.UUID(text)
    g = _GUID()
    g.Data1, g.Data2, g.Data3 = u.fields[0], u.fields[1], u.fields[2]
    g.Data4[:] = u.bytes[8:]
    return g


def _methode(zeiger, index, *argtypes):
    vtbl = ctypes.cast(zeiger, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *argtypes)(vtbl[index])
    return lambda *a: fn(zeiger, *a)


def _freigeben(zeiger):
    if zeiger:
        vtbl = ctypes.cast(zeiger, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])(zeiger)


def desktop_ordner():
    """Echter Desktop-Ordner des Benutzers (auch wenn OneDrive ihn umgeleitet hat) - oder None."""
    if os.name != "nt":
        return None
    try:
        pfad = ctypes.c_wchar_p()
        hr = ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(_guid(_FOLDERID_DESKTOP)), 0, None,
                                                        ctypes.byref(pfad))
        try:
            if hr == 0 and pfad.value and os.path.isdir(pfad.value):
                return pfad.value
        finally:
            ctypes.windll.ole32.CoTaskMemFree(pfad)
    except (OSError, AttributeError):
        pass
    alt = os.path.join(os.environ.get("USERPROFILE", ""), "Desktop")
    return alt if os.path.isdir(alt) else None


def verknuepfung_pfad(ordner=None):
    ordner = ordner or desktop_ordner()
    return os.path.join(ordner, NAME) if ordner else None


def _shell_link():
    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx(None, 2)                     # Apartment-Modell (wie tkinter); schon initialisiert = ok
    link = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(_guid(_CLSID_SHELLLINK)), None, 1,
                                ctypes.byref(_guid(_IID_ISHELLLINKW)), ctypes.byref(link))
    if hr != 0 or not link:
        raise OSError(f"ShellLink: {hr & 0xFFFFFFFF:#x}")
    datei = ctypes.c_void_p()
    try:
        _methode(link, 0, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))(
            ctypes.byref(_guid(_IID_IPERSISTFILE)), ctypes.byref(datei))
    except OSError:
        _freigeben(link)
        raise
    return link, datei


def lege_an(ziel, lnk, arbeitsordner=None, symbol=None):
    """Verknüpfung lnk -> ziel anlegen bzw. überschreiben. Wirft OSError bei Fehlern."""
    link, datei = _shell_link()
    try:
        _methode(link, 20, ctypes.c_wchar_p)(ziel)                                    # SetPath
        _methode(link, 9, ctypes.c_wchar_p)(arbeitsordner or os.path.dirname(ziel))   # SetWorkingDirectory
        _methode(link, 7, ctypes.c_wchar_p)(BESCHREIBUNG)                             # SetDescription
        _methode(link, 17, ctypes.c_wchar_p, ctypes.c_int)(symbol or ziel, 0)        # SetIconLocation
        _methode(datei, 6, ctypes.c_wchar_p, ctypes.c_int)(lnk, 1)                    # IPersistFile.Save
    finally:
        _freigeben(datei)
        _freigeben(link)
    return lnk


def ziel_von(lnk):
    """Ziel einer vorhandenen Verknüpfung (Pfad der EXE) - oder None, wenn es sie nicht gibt/nicht lesbar ist."""
    if not lnk or not os.path.isfile(lnk):
        return None
    try:
        link, datei = _shell_link()
    except OSError:
        return None
    try:
        _methode(datei, 5, ctypes.c_wchar_p, ctypes.c_ulong)(lnk, 0)                  # IPersistFile.Load
        puffer = ctypes.create_unicode_buffer(1024)
        _methode(link, 3, ctypes.c_wchar_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong)(
            puffer, 1024, None, 0x4)                                                   # GetPath, SLGP_RAWPATH
        return puffer.value or None
    except OSError:
        return None
    finally:
        _freigeben(datei)
        _freigeben(link)


def gleicher_pfad(a, b):
    return bool(a and b) and os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def zustand(exe, lnk):
    """'fehlt' | 'passt' | 'veraltet' (Verknüpfung zeigt auf einen anderen Ort, z. B. nach Verschieben)."""
    ziel = ziel_von(lnk)
    if ziel is None:
        return "fehlt"
    return "passt" if gleicher_pfad(ziel, exe) else "veraltet"


# ---------- gemerkte Antwort (eigene kleine Datei neben den Einstellungen; „Zurücksetzen“ fragt nicht neu) ----------
def lies_merker(datei):
    try:
        with open(datei, encoding="utf-8-sig") as f:              # Schritt 259: auch mit BOM
            daten = json.load(f)
        return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def schreibe_merker(datei, **werte):
    daten = lies_merker(datei)
    daten.update(werte)
    try:
        os.makedirs(os.path.dirname(datei), exist_ok=True)
        with open(datei, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
