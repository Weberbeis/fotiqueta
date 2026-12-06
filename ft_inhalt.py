"""Fotiqueta: Inhaltssprache - die Sprache der Tags, Beschreibungen, KI-Anfrage und Bibliotheken (Phase 4, Schritt 236).

Getrennt von der Programmsprache (ft_sprache, Ordner sprachen): wer die Oberfläche auf Englisch stellt, bekommt
deshalb nicht plötzlich englische Tags. Gewählt wird sie mit der Einstellung E.TAG_SPRACHE (eine für alle Ordner;
Nutzer 30.11.2026). Die Daten je Sprache stehen in inhalt\\<kürzel>\\<bereich>.json:

    inhalt\\de\\allgemein.json      Name der Sprache („Deutsch“) für die Auswahlliste
    inhalt\\de\\bibliotheken.json   Dateinamen, Namensanfänge und Kommentarzeilen der Bibliotheken

    import ft_inhalt
    ft_inhalt.sprache()                                  # 'de', 'en' oder 'es'
    ft_inhalt.text("bibliotheken", "dateien", "synonyme")    # 'Synonyme.txt' (in der Tag-Sprache)

Fehlt ein Eintrag in der gewählten Sprache, gilt der deutsche - das Programm bricht nie an einem Text ab.
"""
import os
import sys
import json
import ft_einstellungen as E

# In der EXE liegt der Ordner im Entpackordner (sys._MEIPASS), sonst neben diesem Modul
INHALT_ORDNER = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "inhalt")
RUECKFALL = "de"
_GELADEN = {}                            # (kürzel, bereich) -> Inhalt der Datei


def verfuegbar():
    """Kürzel aller Inhaltssprachen (Ordner mit allgemein.json), z. B. ['de', 'en', 'es']."""
    try:
        return sorted(n for n in os.listdir(INHALT_ORDNER)
                      if os.path.isfile(os.path.join(INHALT_ORDNER, n, "allgemein.json")))
    except OSError:
        return []


def sprache():
    """Gewählte Tag-Sprache (E.TAG_SPRACHE), wenn es sie gibt - sonst Deutsch."""
    code = getattr(E, "TAG_SPRACHE", RUECKFALL)
    return code if code in verfuegbar() else RUECKFALL


def anfrage(*pfad, **werte):
    """Schritt 237: Teil der KI-Anfrage in der Sprache der Tags (inhalt\\<kürzel>\\anfrage.json)."""
    return text("anfrage", *pfad, ersatz="", **werte)


def eingebaute_regeln(sprache=None):
    """Schritt 237: eingebaute Regeln für die KI in der Tag-Sprache. Deutsch = E.EINGEBAUTE_KI_REGELN (gelesen aus
    inhalt\\de\\anfrage.json; Tests ändern die Liste dort)."""
    s = sprache or globals()["sprache"]()
    if s == RUECKFALL:
        return list(E.EINGEBAUTE_KI_REGELN)
    return [str(r) for r in eintrag("anfrage", "ki_regeln", sprache=s) or []]


def hauptkategorien():
    """Schritt 237: wirksame Hauptkategorien. Deutsch = das Feld (E.HAUPTKATEGORIEN). In einer anderen Tag-Sprache gilt
    deren Liste - außer das Feld wurde selbst geändert, dann die eigene Liste (sie ist dann in der Sprache, die der
    Nutzer dort eingetragen hat)."""
    s = sprache()
    eigene = [str(k) for k in E.HAUPTKATEGORIEN or ()]
    if s == RUECKFALL:
        return eigene
    vorgabe_de = [str(k).lower() for k in eintrag("anfrage", "hauptkategorien", sprache=RUECKFALL) or ()]
    if [k.lower() for k in eigene] == vorgabe_de:
        return [str(k) for k in eintrag("anfrage", "hauptkategorien", sprache=s) or ()]
    return eigene


# Schritt 240: eingebaute Listen. Deutsch steht in inhalt\de\listen.json und wird in ft_einstellungen geladen (dort
# ändern Tests die Listen); die anderen Sprachen kommen direkt aus ihrer eigenen listen.json - ohne Rückfall auf
# Deutsch (eine fehlende Liste ist leer, sonst kämen deutsche Synonyme in englische Tags).
_LISTEN_DE = {"synonyme": "EINGEBAUTE_SYNONYME", "marken": "EINGEBAUTE_MARKEN", "unerwuenscht": "EINGEBAUTE_UNERWUENSCHTE",
              "oberbegriffe": "OBERBEGRIFFE", "anlaesse": "ANLAESSE", "anlass_ersatz": "ANLASS_ERSATZ",
              "immer_unerwuenscht": "IMMER_UNERWUENSCHT", "verwandtschaft": "VERWANDTSCHAFT"}
_MENGEN = ("unerwuenscht", "anlass_ersatz", "immer_unerwuenscht", "verwandtschaft")


def liste(name, sprache=None):
    """Eingebaute Liste der Tag-Sprache: „synonyme“ {alt: neu}, „oberbegriffe“ {Oberbegriff: [genauer]}, „anlaesse“
    {klein: Schreibweise}, die übrigen als Menge kleiner Wörter."""
    s = sprache or globals()["sprache"]()
    if s == RUECKFALL and name in _LISTEN_DE:
        return getattr(E, _LISTEN_DE[name])
    wert = (laden(s, "listen") or {}).get(name)
    if name in _MENGEN:
        return {str(w).lower() for w in wert} if isinstance(wert, list) else set()
    if name == "anlaesse":
        return {str(a).lower(): str(a) for a in wert} if isinstance(wert, list) else {}
    if name in ("synonyme", "marken"):                 # Schritt 246: Marken je Sprache
        return {str(k).lower(): str(v) for k, v in wert.items()} if isinstance(wert, dict) else {}
    return dict(wert) if isinstance(wert, dict) else {}


def tageszeit(sprache=None):
    """Schritt 240: (Sonnenaufgang, Sonnenuntergang) als Tags der Tag-Sprache - für die Prüfung mit der Aufnahmezeit."""
    s = sprache or globals()["sprache"]()
    wert = (laden(s, "listen") or {}).get("tageszeit") or {}
    return str(wert.get("aufgang") or "Sonnenaufgang"), str(wert.get("untergang") or "Sonnenuntergang")


_MEHRZAHL_ERSATZ = {"regeln": [("en", "", 5), ("n", "", 4), ("er", "", 4), ("e", "", 5), ("s", "", 4)],
                    "umlaut": True, "verb_klein": True, "kein_dativ": True, "akzente_gleich": False}


def mehrzahl(sprache=None):
    """Schritt 241: Regeln für Einzahl/Mehrzahl der Tag-Sprache (listen.json „mehrzahl“): {"regeln": [(Endung Mehrzahl,
    Endung Einzahl, Mindestlänge Einzahl)], "umlaut", "verb_klein", "kein_dativ", "akzente_gleich"}. Fehlt der Eintrag:
    die deutschen Regeln bei Deutsch, sonst keine Angleichung."""
    s = sprache or globals()["sprache"]()
    wert = (laden(s, "listen") or {}).get("mehrzahl")
    if not isinstance(wert, dict):
        return dict(_MEHRZAHL_ERSATZ) if s == RUECKFALL else {"regeln": []}
    regeln = [(str(r[0]).lower(), str(r[1]).lower(), int(r[2])) for r in wert.get("regeln") or ()
              if isinstance(r, (list, tuple)) and len(r) == 3]
    return {"regeln": regeln, **{k: bool(wert.get(k)) for k in ("umlaut", "verb_klein", "kein_dativ", "akzente_gleich")}}


def waehle_aus_einstellungen(pfad=None):
    """Tag-Sprache gleich beim Laden des Kerns aus den gespeicherten Einstellungen (wie die Programmsprache) - so nennen
    auch Texte, die beim Start entstehen (Hinweise der Felder), schon die richtigen Bibliotheksnamen. Schritt 250: mit
    „TAG_SPRACHE_FOLGT“ gilt die Programmsprache."""
    import ft_sprache
    try:
        with open(pfad or ft_sprache.einstellungs_datei(), encoding="utf-8-sig") as f:
            daten = json.load(f)
        wert = daten.get("TAG_SPRACHE")
        # Schritt 250: folgt der Programmsprache (die beim Laden des Kerns schon gewählt ist); gibt es zu ihr keine
        # Tag-Sprache, bleibt die gespeicherte
        if daten.get("TAG_SPRACHE_FOLGT") is True and ft_sprache.SPRACHE in verfuegbar():
            wert = ft_sprache.SPRACHE
    except (OSError, ValueError, AttributeError, RecursionError):     # Schritt 258: auch zu tief verschachtelt
        wert = None
    if isinstance(wert, str) and wert in verfuegbar():
        E.TAG_SPRACHE = wert
    return sprache()


def namen():
    """[(kürzel, Name der Sprache in ihr selbst)], z. B. [("de", "Deutsch"), ("en", "English"), ("es", "Español")]."""
    return [(k, (laden(k, "allgemein") or {}).get("sprache") or k) for k in verfuegbar()]


def laden(kuerzel, bereich):
    """Inhalt von inhalt\\<kürzel>\\<bereich>.json - None, wenn sie fehlt oder kaputt ist (einmal gelesen)."""
    schluessel = (kuerzel, bereich)
    if schluessel not in _GELADEN:
        try:
            with open(os.path.join(INHALT_ORDNER, kuerzel, f"{bereich}.json"), encoding="utf-8-sig") as f:
                _GELADEN[schluessel] = json.load(f)
        except (OSError, ValueError):
            _GELADEN[schluessel] = None
    return _GELADEN[schluessel]


def neu_laden():
    """Nach Änderung der Dateien (Tests)."""
    _GELADEN.clear()


def eintrag(*pfad, sprache=None):
    """Roher Eintrag - pfad[0] ist die Datei, der Rest der Weg darin. Gewählte Sprache, sonst Deutsch, sonst None."""
    if not pfad:
        return None
    for kuerzel in dict.fromkeys((sprache or globals()["sprache"](), RUECKFALL)):
        daten = laden(kuerzel, pfad[0])
        for teil in pfad[1:]:
            daten = daten.get(teil) if isinstance(daten, dict) else None
        if daten is not None:
            return daten
    return None


def text(*pfad, sprache=None, ersatz=None, **werte):
    """Text unter pfad mit gefüllten Platzhaltern {name}. Fehlt er: ersatz bzw. der letzte Schlüssel."""
    wert = eintrag(*pfad, sprache=sprache)
    if not isinstance(wert, str):
        wert = ersatz if ersatz is not None else (pfad[-1] if pfad else "")
    try:
        return wert.format(**werte) if werte else wert
    except (KeyError, IndexError, ValueError):
        return wert
