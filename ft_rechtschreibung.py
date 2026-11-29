"""Fotiqueta: Rechtschreibprüfung neuer KI-Tags (seit Schritt 70) über die in Windows eingebaute Prüfung
(Windows Spell Checking API, deutsches Wörterbuch des Systems) - kein Download, keine Wörterbuchdatei im Paket.

Die KI erfindet gelegentlich Wörter ("Firibchen", "Firibekleidung") oder lässt Buchstaben aus ("Getränkbecher").
pruefe_tags() korrigiert einen Tag nur, wenn ein Vorschlag der Rechtschreibprüfung genau EINEN Buchstaben abweicht
UND so in der Beschreibung der KI oder im Bestand vorkommt (dann ist er sicher gemeint); unbekannte Wörter werden
gemeldet (Hinweis in der CSV) und nur mit UNBEKANNTE_TAGS_WEGLASSEN weggelassen - Marken und Eigennamen ("Tesla",
"Huracan") kennt das Wörterbuch oft nicht.
Ohne Windows-Prüfung (anderes System, Sprache nicht installiert) passiert nichts.
"""
import ctypes
import re
import threading
import uuid

import ft_einstellungen as E
import ft_zahlen

_ort = threading.local()
_cache = {}
VERFUEGBAR = None              # None = noch nicht geprüft, sonst True/False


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
    """COM-Methode Nummer index der Schnittstelle hinter zeiger aufrufbar machen."""
    vtbl = ctypes.cast(zeiger, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    fn = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *argtypes)(vtbl[index])
    return lambda *a: fn(zeiger, *a)


def _freigeben(zeiger):
    if zeiger:
        vtbl = ctypes.cast(zeiger, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])(zeiger)


def _pruefer():
    """ISpellChecker für Deutsch in diesem Thread (COM verlangt das je Thread) - oder None."""
    global VERFUEGBAR
    if VERFUEGBAR is False:
        return None
    if getattr(_ort, "pruefer", None):
        return _ort.pruefer
    try:
        ole32 = ctypes.windll.ole32
        ole32.CoInitializeEx(None, 0)
        fabrik = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(_guid("7AB36653-1796-484B-BDFA-E74F1DB7C1DC")), None, 1,
                                    ctypes.byref(_guid("8E018A9D-2415-4677-BF08-794EA61F94BB")), ctypes.byref(fabrik))
        if hr != 0 or not fabrik:
            raise OSError(f"SpellCheckerFactory: {hr:#x}")
        try:                                           # Schritt 200 (externe Prüfung): Fabrik IMMER freigeben
            unterstuetzt = ctypes.c_int(0)
            _methode(fabrik.value, 4, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int))(E.RECHTSCHREIBUNG_SPRACHE,
                                                                                        ctypes.byref(unterstuetzt))
            if not unterstuetzt.value:
                raise OSError(f"Sprache {E.RECHTSCHREIBUNG_SPRACHE} nicht installiert")
            pruefer = ctypes.c_void_p()
            _methode(fabrik.value, 5, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p))(E.RECHTSCHREIBUNG_SPRACHE,
                                                                                           ctypes.byref(pruefer))
        finally:
            _freigeben(fabrik.value)
        if not pruefer:
            raise OSError("kein Prüfer")
        _ort.pruefer = pruefer.value
        VERFUEGBAR = True
        return _ort.pruefer
    except Exception as e:                                  # kein Windows / API fehlt / Sprache fehlt
        if VERFUEGBAR is None:
            print(f"[Hinweis] Rechtschreibprüfung nicht verfügbar ({e}) - Tags werden nicht geprüft.")
        VERFUEGBAR = False
        return None


def ist_richtig(wort):
    """True/False - oder None, wenn nicht prüfbar."""
    if wort in _cache:
        return _cache[wort][0]
    p = _pruefer()
    if not p:
        return None
    fehler = ctypes.c_void_p()
    if _methode(p, 4, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p))(wort, ctypes.byref(fehler)) != 0 \
            or not fehler.value:                       # Schritt 200: nie über einen Null-Zeiger aufrufen
        return None
    eins = ctypes.c_void_p()
    hr = _methode(fehler.value, 3, ctypes.POINTER(ctypes.c_void_p))(ctypes.byref(eins))
    richtig = hr != 0 or not eins                             # S_FALSE = keine Fehler
    _freigeben(eins.value); _freigeben(fehler.value)
    _cache[wort] = (richtig, _cache.get(wort, (None, None))[1])
    return richtig


def vorschlaege(wort, anzahl=5):
    if wort in _cache and _cache[wort][1] is not None:
        return _cache[wort][1]
    p = _pruefer()
    if not p:
        return []
    aufz = ctypes.c_void_p()
    if _methode(p, 5, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p))(wort, ctypes.byref(aufz)) != 0 or not aufz:
        return []
    weiter = _methode(aufz.value, 3, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_ulong))
    erg = []
    for _ in range(anzahl):
        s, n = ctypes.c_void_p(), ctypes.c_ulong(0)
        if weiter(1, ctypes.byref(s), ctypes.byref(n)) != 0 or not n.value:
            break
        erg.append(ctypes.wstring_at(s.value))
        ctypes.windll.ole32.CoTaskMemFree(s)
    _freigeben(aufz.value)
    _cache[wort] = (_cache.get(wort, (None, None))[0], erg)
    return erg


def _ein_zeichen_daneben(a, b):
    a, b = a.lower(), b.lower()
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    kurz, lang = (a, b) if len(a) < len(b) else (b, a)
    return any(lang[:i] + lang[i + 1:] == kurz for i in range(len(lang)))


def pruefe_tags(tags, beschreibung="", bekannt=()):
    """Gibt (tags, hinweis) zurück. bekannt = Wörter, die nie geprüft werden (Bestand, Vokabular, Hauptkategorien)."""
    if not E.RECHTSCHREIBPRUEFUNG or not tags:
        return tags, ""
    bekannt = {b.lower() for b in bekannt}
    text = (beschreibung or "").lower()
    neu, korrigiert, unbekannt = [], [], []
    for t in tags:
        if t.lower() in bekannt or " " in t or len(t) < 4 or not re.fullmatch(r"[^\W\d_]+(-[^\W\d_]+)*", t):
            neu.append(t)
            continue
        richtig = ist_richtig(t)
        if richtig is None or richtig:
            neu.append(t)
            continue
        # Kandidaten: Vorschläge der Prüfung und Wörter aus der KI-Beschreibung, die nur einen Buchstaben abweichen
        # ("Getränkbecher" -> "Getränkebecher" steht in der Beschreibung). Genommen wird nur, was die KI selbst so
        # geschrieben hat oder was im Bestand steht - so wird aus einer Marke nie ein ähnliches Wort.
        woerter = {w for w in re.findall(r"[^\W\d_]{4,}", beschreibung or "")}
        kandidaten = [v for v in vorschlaege(t) if " " not in v] + sorted(woerter)
        treffer = [v for v in kandidaten if _ein_zeichen_daneben(t, v)
                   and (v.lower() in bekannt or v.lower() in text) and ist_richtig(v) is not False]
        if treffer:
            v = treffer[0]
            v = v[0].upper() + v[1:] if t[:1].isupper() else v
            korrigiert.append(f"{t} -> {v}")
            neu.append(v)
            continue
        unbekannt.append(t)
        if not E.UNBEKANNTE_TAGS_WEGLASSEN:
            neu.append(t)
    hinweise = ([f"Rechtschreibung: {', '.join(korrigiert)}"] if korrigiert else []) + \
               ([f"Unbekanntes Wort{' weggelassen' if E.UNBEKANNTE_TAGS_WEGLASSEN else ''}: {', '.join(unbekannt)}"]
                if unbekannt else [])
    return list(dict.fromkeys(neu)), "; ".join(hinweise)


def zusammenfassung(hinweise, hoechstens=12):
    """Schritt 79: Eine Zeile für das Laufende aus den CSV-Hinweisen aller Fotos - oder "".
    Beispiel: „Rechtschreibung: 2 Tags korrigiert (Getränkbecher -> Getränkebecher); 3 unbekannte Wörter: …“"""
    from collections import Counter
    korrigiert, unbekannt, weggelassen = Counter(), Counter(), False
    for h in hinweise:
        for teil in (h or "").split("; "):
            if teil.startswith("Rechtschreibung: "):
                korrigiert.update(p.strip() for p in teil[len("Rechtschreibung: "):].split(", ") if p.strip())
            m = re.match(r"Unbekanntes Wort( weggelassen)?: (.*)", teil)
            if m:
                weggelassen = weggelassen or bool(m.group(1))
                unbekannt.update(w.strip() for w in m.group(2).split(", ") if w.strip())
    if not korrigiert and not unbekannt:
        return ""

    def liste(zaehler):
        teile = [f"{w} ({n}x)" if n > 1 else w for w, n in zaehler.most_common(hoechstens)]
        rest = len(zaehler) - hoechstens
        return ", ".join(teile) + (f" und {ft_zahlen.zahl(rest)} weitere" if rest > 0 else "")
    teile = []
    if korrigiert:
        teile.append(f"{ft_zahlen.zahl(sum(korrigiert.values()))} Tag(s) korrigiert ({liste(korrigiert)})")
    if unbekannt:
        teile.append(f"{ft_zahlen.zahl(len(unbekannt))} unbekannte(s) Wort/Wörter{' weggelassen' if weggelassen else ''}: "
                     f"{liste(unbekannt)} – richtige Wörter in „Bekannte_Woerter_Deutsch.txt“ eintragen "
                     f"(Bibliotheken öffnen)")
    return "Rechtschreibung: " + "; ".join(teile)
