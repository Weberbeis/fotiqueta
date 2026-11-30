"""Fotiqueta: Texte aus Sprachdateien (Schritt 205) - Grundstein für die spätere Mehrsprachigkeit (Regel 8).

Die Texte stehen in sprachen\\Texte_<kürzel>.json (de, en, es …), nach Bereichen gegliedert:
    {"sprache": "Deutsch", "allgemein": {...}, "konfliktkopien": [...], "nacharbeiten": {"warum": {...}}, ...}
Ein neues Modul bekommt einfach einen eigenen Bereich. Fehlt ein Text in der gewählten Sprache, gilt der deutsche;
fehlt er auch dort, der übergebene Ersatz (sonst der letzte Schlüssel) - das Programm bricht nie an einem Text ab.

    import ft_sprache
    ft_sprache.text("nacharbeiten", "warum", "serie", anzahl=2, wann="…")
    ft_sprache.eintrag("konfliktkopien")                 # Liste/Bereich ohne Formatierung

Bewusst eigenständig (nur Standardbibliothek): auch dateinamen_bereinigen.py nutzt es.
"""
import os
import sys
import json

# In der EXE liegt der Ordner im Entpackordner (sys._MEIPASS), sonst neben diesem Modul
SPRACH_ORDNER = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "sprachen")
SPRACHE = "de"                           # Sprachkürzel; später aus den Einstellungen
RUECKFALL = "de"
_GELADEN = {}


def datei(kuerzel):
    return os.path.join(SPRACH_ORDNER, f"Texte_{kuerzel}.json")


def laden(kuerzel):
    """Inhalt von Texte_<kürzel>.json - {} wenn sie fehlt oder kaputt ist (einmal je Sprache gelesen)."""
    if kuerzel not in _GELADEN:
        try:
            with open(datei(kuerzel), encoding="utf-8-sig") as f:
                daten = json.load(f)
            _GELADEN[kuerzel] = daten if isinstance(daten, dict) else {}
        except (OSError, ValueError):
            _GELADEN[kuerzel] = {}
    return _GELADEN[kuerzel]


def neu_laden():
    """Nach Änderung von SPRACHE oder der Dateien (Tests)."""
    _GELADEN.clear()


def verfuegbar():
    """Kürzel aller vorhandenen Sprachdateien (z. B. ['de', 'en', 'es'])."""
    try:
        return sorted(n[6:-5] for n in os.listdir(SPRACH_ORDNER) if n.startswith("Texte_") and n.endswith(".json"))
    except OSError:
        return []


def _suche(daten, pfad):
    for teil in pfad:
        if isinstance(daten, dict) and teil in daten:
            daten = daten[teil]
        else:
            return None
    return daten


def eintrag(*pfad, sprache=None):
    """Roher Eintrag (Text, Liste oder Bereich) - gewählte Sprache, sonst Deutsch, sonst None."""
    for kuerzel in dict.fromkeys((sprache or SPRACHE, RUECKFALL)):
        wert = _suche(laden(kuerzel), pfad)
        if wert is not None:
            return wert
    return None


def text(*pfad, ersatz=None, **werte):
    """Text unter pfad, Platzhalter {name} mit werte gefüllt. Fehlt er: ersatz bzw. der letzte Schlüssel."""
    wert = eintrag(*pfad)
    if not isinstance(wert, str):
        wert = ersatz if ersatz is not None else (pfad[-1] if pfad else "")
    return fuellen(wert, **werte)


def fuellen(vorlage, **werte):
    """Platzhalter füllen - ein fehlender oder falsch geschriebener Platzhalter (Übersetzung) lässt den Text stehen."""
    try:
        return vorlage.format(**werte) if werte else vorlage
    except (KeyError, IndexError, ValueError):
        return vorlage
