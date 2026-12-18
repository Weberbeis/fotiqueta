"""Fotiqueta: Rechtschreibprüfung neuer KI-Tags (seit Schritt 70) über die in Windows eingebaute Prüfung
(Windows Spell Checking API, Wörterbuch des Systems in der Sprache der Tags - Schritt 238) - kein Download, keine
Wörterbuchdatei im Paket.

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
import ft_inhalt                       # Schritt 238: Wörterbuch der Sprache der Tags
import ft_zahlen
import ft_sprache                      # Schritt 226: Zeile am Laufende (sprachen\<kürzel>\rechtschreibung.json)
import ft_ausgabe                     # Schritt 228: Hinweise mit Kennung (Farbe) statt Wort-Erkennung


def _rs_text(*pfad, **werte):
    """Schritt 226 (Regel 8): Anzeige. Die CSV-Hinweise („Rechtschreibung: …“, „Unbekanntes Wort: …“) bleiben
    deutsch - rechtschreib_zusammenfassung liest sie selbst wieder."""
    return ft_sprache.text("rechtschreibung", *pfad, **werte)

_ort = threading.local()       # je Thread: {Tag-Sprache: ISpellChecker}
_cache = {}                    # (Tag-Sprache, Wort) -> (richtig, Vorschläge)
# Schritt 238: je Tag-Sprache - fehlt fehlt (nicht geprüft) / das verwendete Windows-Wörterbuch („es-ES“) / False
VERFUEGBAR = {}


def woerterbuecher(sprache=None):
    """Schritt 238: Windows-Wörterbücher der Tag-Sprache in der Reihenfolge, in der sie versucht werden (inhalt\\
    <kürzel>\\allgemein.json „rechtschreibung“, z. B. ["es-ES", "es-MX", "es-US"])."""
    liste = ft_inhalt.eintrag("allgemein", "rechtschreibung", sprache=sprache)
    return [str(c) for c in liste] if isinstance(liste, list) and liste else ["de-DE"]


def rechtschreibung_freigeben():
    """Schritt 247 (externe Prüfung): am Ende eines Laufs die Prüfer DIESES Threads freigeben und COM abmelden -
    vorher blieb je Lauf (eigener Thread) ein Prüfer samt Wörterbuch im Speicher."""
    for p in list((getattr(_ort, "pruefer", None) or {}).values()):
        try:
            _freigeben(p)
        except Exception:
            pass
    _ort.pruefer = {}
    for _ in range(getattr(_ort, "com", 0)):
        try:
            ctypes.windll.ole32.CoUninitialize()
        except Exception:
            pass
    _ort.com = 0


def neu_suchen():
    """Schritt 244 (EXE-Test 01.12.2026): „kein Wörterbuch“ galt für die ganze Sitzung - nach dem Installieren eines
    Windows-Wörterbuchs wurde ohne Neustart weder geprüft noch gewarnt. Jetzt zu Beginn jedes Laufs neu suchen (ein
    schon gefundenes Wörterbuch bleibt); fehlt es weiter, kommt der Hinweis in diesem Lauf wieder."""
    for s in [s for s, wert in VERFUEGBAR.items() if wert is False]:
        del VERFUEGBAR[s]


def woerterbuch():
    """Das Windows-Wörterbuch, mit dem gerade geprüft wird (z. B. „de-DE“) - oder None (nicht verfügbar)."""
    return _pruefer() and VERFUEGBAR.get(ft_inhalt.sprache()) or None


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
    """ISpellChecker für die Sprache der Tags in diesem Thread (COM verlangt das je Thread) - oder None. Schritt 238:
    das erste installierte Wörterbuch aus woerterbuecher(); fehlt jedes, einmal ein Hinweis und keine Prüfung."""
    sprache = ft_inhalt.sprache()
    if VERFUEGBAR.get(sprache) is False:
        return None
    vorhanden = getattr(_ort, "pruefer", None) or {}
    if vorhanden.get(sprache):
        return vorhanden[sprache]
    codes = woerterbuecher(sprache)
    try:
        ole32 = ctypes.windll.ole32
        if ole32.CoInitializeEx(None, 0) in (0, 1):        # S_OK/S_FALSE: später CoUninitialize (Schritt 247)
            _ort.com = getattr(_ort, "com", 0) + 1
        fabrik = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(_guid("7AB36653-1796-484B-BDFA-E74F1DB7C1DC")), None, 1,
                                    ctypes.byref(_guid("8E018A9D-2415-4677-BF08-794EA61F94BB")), ctypes.byref(fabrik))
        if hr != 0 or not fabrik:
            raise OSError(f"SpellCheckerFactory: {hr:#x}")
        try:                                           # Schritt 200 (externe Prüfung): Fabrik IMMER freigeben
            code = None
            for c in codes:
                unterstuetzt = ctypes.c_int(0)
                _methode(fabrik.value, 4, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int))(c, ctypes.byref(unterstuetzt))
                if unterstuetzt.value:
                    code = c
                    break
            if not code:
                raise OSError(_rs_text("nicht_installiert", sprache=" / ".join(codes)))
            pruefer = ctypes.c_void_p()
            _methode(fabrik.value, 5, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p))(code, ctypes.byref(pruefer))
        finally:
            _freigeben(fabrik.value)
        if not pruefer:
            raise OSError(_rs_text("kein_pruefer"))
        _ort.pruefer = {**vorhanden, sprache: pruefer.value}
        VERFUEGBAR[sprache] = code
        return pruefer.value
    except Exception as e:                                  # kein Windows / API fehlt / Sprache fehlt
        if sprache not in VERFUEGBAR:                       # Hinweis einmal je Sprache
            ft_ausgabe.zeile(_rs_text("nicht_verfuegbar", fehler=e), stufe="warnung")
        VERFUEGBAR[sprache] = False
        return None


def ist_richtig(wort):
    """True/False - oder None, wenn nicht prüfbar."""
    schl = (ft_inhalt.sprache(), wort)
    if schl in _cache and _cache[schl][0] is not None:
        return _cache[schl][0]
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
    _cache[schl] = (richtig, _cache.get(schl, (None, None))[1])
    return richtig


def vorschlaege(wort, anzahl=5):
    schl = (ft_inhalt.sprache(), wort)
    if schl in _cache and _cache[schl][1] is not None:
        return _cache[schl][1]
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
    _cache[schl] = (_cache.get(schl, (None, None))[0], erg)
    return erg


def _ein_zeichen_daneben(a, b):
    a, b = a.lower(), b.lower()
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    kurz, lang = (a, b) if len(a) < len(b) else (b, a)
    return any(lang[:i] + lang[i + 1:] == kurz for i in range(len(lang)))


def _gleiche_buchstaben(a, b):
    """Schritt 245: dieselben Buchstaben in derselben Reihenfolge - Leerzeichen, Bindestriche und Groß-/Kleinschreibung
    zählen nicht („Cardboard boxes“ = „Cardboardboxes“, „Coffee Table“ = „CoffeeTable“, aber nie „Milk“ = „Milka“)."""
    rein = lambda s: re.sub(r"[\s\-]+", "", s).lower()
    return rein(a) == rein(b)


def _als_wort(wort, text):
    """Schritt 244: steht wort als ganzes Wort in text (klein geschrieben)? Wortgrenzen = keine Buchstaben daneben."""
    return re.search(r"(?<![^\W\d_])" + re.escape(wort.lower()) + r"(?![^\W\d_])", text) is not None


LETZTE_KORREKTUREN = []        # Schritt 231: [(falsch, richtig)] der letzten pruefe_tags-Runde (je Foto)


def korrigiere_beschreibung(beschreibung, korrekturen=None):
    """Schritt 231 (Optimierung 1, Nutzer 30.11.2026): die eindeutigen Tag-Korrekturen („Thunfich“ -> „Thunfisch“) auch in der
    Beschreibung anwenden - nur ganze Wörter, Groß-/Kleinschreibung am Wortanfang bleibt wie im Text. Gibt
    (beschreibung, ["Thunfich -> Thunfisch", …]) zurück; ohne Korrekturen unverändert."""
    korrekturen = LETZTE_KORREKTUREN if korrekturen is None else korrekturen
    if not beschreibung or not korrekturen:
        return beschreibung, []
    geaendert = []
    for falsch, richtig in korrekturen:
        muster = re.compile(r"(?<![^\W\d_])" + re.escape(falsch) + r"(?![^\W\d_])", re.IGNORECASE)

        def ersetze(m, richtig=richtig):
            w = m.group(0)
            return (richtig[0].upper() if w[:1].isupper() else richtig[0].lower()) + richtig[1:]
        neu = muster.sub(ersetze, beschreibung)
        if neu != beschreibung:
            geaendert.append(f"{falsch} -> {richtig}")
            beschreibung = neu
    return beschreibung, geaendert


def pruefe_tags(tags, beschreibung="", bekannt=()):
    """Gibt (tags, hinweis) zurück. bekannt = Wörter, die nie geprüft werden (Bestand, Vokabular, Hauptkategorien)."""
    del LETZTE_KORREKTUREN[:]
    if not E.RECHTSCHREIBPRUEFUNG or not tags:
        return tags, ""
    bekannt = {b.lower() for b in bekannt}
    text = (beschreibung or "").lower()
    sprache = ft_inhalt.sprache()
    trennen = not (ft_inhalt.laden(sprache, "listen") or {}).get("zusammengesetzte_woerter",
                                                                 sprache == ft_inhalt.RUECKFALL)
    neu, korrigiert, unbekannt = [], [], []
    for t in tags:
        if t.lower() in bekannt or " " in t or len(t) < 4 or not re.fullmatch(r"[^\W\d_]+(-[^\W\d_]+)*", t):
            neu.append(t)
            continue
        richtig = ist_richtig(t)
        if richtig is None or richtig:
            neu.append(t)
            continue
        # Schritt 245 (EXE-Test 01.12.2026): zusammengeschriebene Begriffe („Cardboardboxes“, „CoffeeTable“) über den
        # Vorschlag des Wörterbuchs trennen - nur, wenn er aus GENAU denselben Buchstaben besteht (nur Leerzeichen
        # dazu), und nur in Sprachen ohne zusammengesetzte Wörter (im Deutschen ist „Getränkebecher“ richtig)
        if trennen:
            # jedes Teilwort mind. 3 Buchstaben und selbst richtig - sonst würde eine unbekannte Marke in Bruchstücke
            # zerlegt („Milka“ -> „Mil ka“, „DigiKam“ -> „Digi Kam“)
            getrennt = next((v for v in vorschlaege(t) if " " in v.strip() and _gleiche_buchstaben(v, t)
                             and all(len(w) >= 3 and ist_richtig(w) for w in v.split())), None)
            if getrennt:
                v = getrennt.strip()
                v = v[0].upper() + v[1:] if t[:1].isupper() else v
                korrigiert.append(f"{t} -> {v}")
                LETZTE_KORREKTUREN.append((t, v))
                neu.append(v)
                continue
        # Kandidaten: Vorschläge der Prüfung und Wörter aus der KI-Beschreibung, die nur einen Buchstaben abweichen
        # ("Getränkbecher" -> "Getränkebecher" steht in der Beschreibung). Genommen wird nur, was die KI selbst so
        # geschrieben hat oder was im Bestand steht - so wird aus einer Marke nie ein ähnliches Wort.
        woerter = {w for w in re.findall(r"[^\W\d_]{4,}", beschreibung or "")}
        kandidaten = [v for v in vorschlaege(t) if " " not in v] + sorted(woerter)
        # Schritt 244: als GANZES Wort in der Beschreibung - vorher genügte ein Teilstück („milk“ steckt in „Milka“,
        # „pale“ in „palets“), so wurde aus der Marke „Milka“ das Wort „Milk“, im Tag und in der Beschreibung
        treffer = [v for v in kandidaten if _ein_zeichen_daneben(t, v)
                   and (v.lower() in bekannt or _als_wort(v, text)) and ist_richtig(v) is not False]
        if treffer:
            v = treffer[0]
            v = v[0].upper() + v[1:] if t[:1].isupper() else v
            korrigiert.append(f"{t} -> {v}")
            LETZTE_KORREKTUREN.append((t, v))                  # Schritt 231: auch für die Beschreibung
            neu.append(v)
            continue
        unbekannt.append(t)
        if not E.UNBEKANNTE_TAGS_WEGLASSEN:
            neu.append(t)
    hinweise = ([f"Rechtschreibung: {', '.join(korrigiert)}"] if korrigiert else []) + \
               ([f"Unbekanntes Wort{' weggelassen' if E.UNBEKANNTE_TAGS_WEGLASSEN else ''}: {', '.join(unbekannt)}"]
                if unbekannt else [])
    return list(dict.fromkeys(neu)), "; ".join(hinweise)


def rechtschreib_zusammenfassung(hinweise, hoechstens=12):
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
        teile = [_rs_text("anzahl_mal", wort=w, anzahl=n) if n > 1 else w for w, n in zaehler.most_common(hoechstens)]
        rest = len(zaehler) - hoechstens
        return ", ".join(teile) + (_rs_text("weitere", anzahl=ft_zahlen.zahl(rest)) if rest > 0 else "")
    teile = []
    if korrigiert:
        teile.append(_rs_text("korrigiert", anzahl=sum(korrigiert.values()), liste=liste(korrigiert)))
    if unbekannt:
        teile.append(_rs_text("unbekannt", anzahl=len(unbekannt), liste=liste(unbekannt),
                              weggelassen=_rs_text("weggelassen", anzahl=len(unbekannt)) if weggelassen else ""))
    return _rs_text("zeile", teile="; ".join(teile))
