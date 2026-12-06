"""Fotiqueta: Texte aus Sprachdateien (Schritt 205, modular seit Schritt 210) - Grundlage der Mehrsprachigkeit (Regel 8).

Je Sprache ein Ordner, darin je Modul/Fenster genau EINE Datei (der Dateiname ist der Bereich):
    sprachen\\de\\allgemein.json, sprachen\\de\\nacharbeiten.json, sprachen\\en\\nacharbeiten.json …
Ein neues Modul bekommt einfach eine eigene Datei (in allen Sprachordnern). Fehlt ein Text oder eine Datei in der
gewählten Sprache, gilt der deutsche; fehlt er auch dort, der übergebene Ersatz (sonst der letzte Schlüssel) - das
Programm bricht nie an einem Text ab. Regeln für Übersetzer: sprachen\\LIESMICH.txt.

    import ft_sprache
    ft_sprache.text("nacharbeiten", "warum", "serie", anzahl=2, wann="…")   # Datei nacharbeiten.json
    ft_sprache.text("tageditor", "geschrieben", anzahl=3)    # {"eins": "1 Foto …", "mehr": "{anzahl} Fotos …"}
    ft_sprache.eintrag("konfliktkopien")                     # ganzer Inhalt einer Datei ohne Formatierung

Bewusst eigenständig (nur Standardbibliothek): auch dateinamen_bereinigen.py und ft_zahlen nutzen es.
"""
import os
import sys
import json

# In der EXE liegt der Ordner im Entpackordner (sys._MEIPASS), sonst neben diesem Modul
SPRACH_ORDNER = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "sprachen")
SPRACHE = "de"                           # Sprachkürzel; beim Start aus den Einstellungen (Schritt 229)
RUECKFALL = "de"
_GELADEN = {}                            # (kürzel, bereich) -> Inhalt der Datei


EINSTELLUNG = "SPRACHE"                  # Schlüssel in gui_einstellungen.json (Schritt 229, Phase 3)


def einstellungs_datei():
    """Wie gui_einstellungen.einstellungs_datei (hier ohne Oberfläche, damit die Sprache VOR deren Laden feststeht)."""
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Fotiqueta", "gui_einstellungen.json")


def waehle_aus_einstellungen(pfad=None):
    """Schritt 229 (Phase 3): Programmsprache beim Start aus den gespeicherten Einstellungen. Muss laufen, BEVOR die
    Oberfläche geladen wird - die Module lesen ihre Texte beim Laden; deshalb gilt eine andere Sprache nach einem
    Neustart. Fehlt die Einstellung oder die Sprache, bleibt die bisherige (Deutsch). Gibt das Kürzel zurück."""
    global SPRACHE
    try:
        with open(pfad or einstellungs_datei(), encoding="utf-8-sig") as f:
            wert = json.load(f).get(EINSTELLUNG)
    except (OSError, ValueError, AttributeError, RecursionError):     # Schritt 258: auch zu tief verschachtelt
        wert = None
    if isinstance(wert, str) and wert in verfuegbar() and wert != SPRACHE:
        SPRACHE = wert
        neu_laden()
    return SPRACHE


_WINDOWS_SPRACHEN = {0x07: "de", 0x09: "en", 0x0A: "es"}    # Hauptsprache der Windows-LANGID -> Sprachordner


def windows_sprache():
    """Schritt 230: Kürzel der Windows-Anzeigesprache, wenn es dafür einen Sprachordner gibt - sonst Deutsch."""
    try:
        import ctypes
        code = _WINDOWS_SPRACHEN.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF)
    except Exception:                                   # kein Windows
        code = None
    return code if code in verfuegbar() else RUECKFALL


def erststart(pfad=None, frage=None):
    """Schritt 230 (Nutzer 30.11.2026: „Beim Erststart fragen“): Gibt es noch KEINE Einstellungsdatei (erster Start nach
    der Installation), die Sprache erfragen - frage(vorschlag) gibt das Kürzel zurück, vorgeschlagen ist die
    Windows-Sprache - und als erste Einstellung speichern. So startet Fotiqueta gleich in dieser Sprache, ohne Neustart.
    Gibt das Kürzel zurück, sonst None (Datei vorhanden, nur eine Sprache, nicht beschreibbar)."""
    pfad = pfad or einstellungs_datei()
    if os.path.exists(pfad) or len(verfuegbar()) < 2:
        return None
    vorschlag = windows_sprache()
    try:
        code = frage(vorschlag) if frage else vorschlag
    except Exception:                                   # Dialog nicht möglich: Vorschlag nehmen
        code = vorschlag
    if code not in verfuegbar():
        code = vorschlag
    try:
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        # Schritt 235 (Code-Prüfung): „x“ statt „w“ - hat ein zweiter Start inzwischen die Einstellungen gespeichert
        # (zwei Sprachfragen nach Doppelklick), werden sie nicht überschrieben
        with open(pfad, "x", encoding="utf-8") as f:
            # Schritt 250: wer neu beginnt, bekommt die Tags gleich in seiner Sprache („folgt der Programmsprache“)
            json.dump({EINSTELLUNG: code, "TAG_SPRACHE_FOLGT": True}, f, ensure_ascii=False, indent=1)
    except FileExistsError:
        return code
    except OSError:
        return None
    return code


def namen():
    """[(kürzel, Name der Sprache in ihr selbst)], z. B. [("de", "Deutsch"), ("en", "English"), ("es", "Español")]."""
    return [(k, (laden(k, "allgemein") or {}).get("sprache") or k) for k in verfuegbar()]


def datei(kuerzel, bereich):
    """Pfad der Sprachdatei eines Bereichs, z. B. sprachen\\en\\nacharbeiten.json."""
    return os.path.join(SPRACH_ORDNER, kuerzel, f"{bereich}.json")


def laden(kuerzel, bereich):
    """Inhalt von sprachen\\<kürzel>\\<bereich>.json - None, wenn sie fehlt oder kaputt ist (einmal gelesen)."""
    schluessel = (kuerzel, bereich)
    if schluessel not in _GELADEN:
        try:
            with open(datei(kuerzel, bereich), encoding="utf-8-sig") as f:
                _GELADEN[schluessel] = json.load(f)
        except (OSError, ValueError):
            _GELADEN[schluessel] = None
    return _GELADEN[schluessel]


def neu_laden():
    """Nach Änderung von SPRACHE oder der Dateien (Tests)."""
    _GELADEN.clear()


def verfuegbar():
    """Kürzel aller vorhandenen Sprachordner mit allgemein.json (z. B. ['de', 'en', 'es'])."""
    try:
        return sorted(n for n in os.listdir(SPRACH_ORDNER)
                      if os.path.isfile(os.path.join(SPRACH_ORDNER, n, "allgemein.json")))
    except OSError:
        return []


def bereiche(kuerzel=RUECKFALL):
    """Namen aller Sprachdateien einer Sprache (ohne .json), z. B. ['allgemein', 'nacharbeiten', …]."""
    try:
        return sorted(n[:-5] for n in os.listdir(os.path.join(SPRACH_ORDNER, kuerzel)) if n.endswith(".json"))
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
    """Roher Eintrag (Text, Liste oder Bereich) - pfad[0] ist die Datei, der Rest der Weg darin.
    Gewählte Sprache, sonst Deutsch, sonst None."""
    if not pfad:
        return None
    for kuerzel in dict.fromkeys((sprache or SPRACHE, RUECKFALL)):
        wert = _suche(laden(kuerzel, pfad[0]), pfad[1:])
        if wert is not None:
            return wert
    return None


def ist_mehrzahl_form(wert):
    """Eintrag mit Einzahl/Mehrzahl: {"eins": "…", "mehr": "…"}."""
    return isinstance(wert, dict) and isinstance(wert.get("eins"), str) and isinstance(wert.get("mehr"), str)


class Text(str):
    """Schritt 235 (Code-Prüfung, Regel 8): Text in der Programmsprache, der seine DEUTSCHE Fassung mitträgt (.de).
    Für Fehlermeldungen, die sowohl angezeigt als auch gespeichert werden (CSV-Status „Fehler KI: …“, Grund der
    Problemfotos) - gespeichert wird immer die deutsche Fassung, sonst tauchte ein abgehaktes Problemfoto nach einem
    Sprachwechsel wieder auf. „+“ verbindet beide Fassungen."""

    def __new__(cls, wert, de=None):
        obj = super().__new__(cls, wert)
        obj.de = str(wert) if de is None else str(de)
        return obj

    def __add__(self, anderes):
        return Text(str(self) + str(anderes), self.de + str(getattr(anderes, "de", anderes)))


def mit_deutsch(*pfad, **werte):
    """Wie text(), aber als Text mit der deutschen Fassung in .de.
    Schritt 254 (Code-Prüfung): eingesetzte Werte, die selbst eine deutsche Fassung tragen (Text oder Ausnahme mit
    Text, z. B. „abgeschnitten (… kein JSON …)“), kommen in .de ebenfalls deutsch hinein - vorher stand dort die
    Programmsprache, und der gespeicherte Grund hing doch wieder von der Sprache ab."""
    deutsche_werte = {k: (deutsch(v) if isinstance(v, (Text, BaseException)) else v) for k, v in werte.items()}
    return Text(text(*pfad, **werte), text(*pfad, _sprache=RUECKFALL, **deutsche_werte))


def deutsch(fehler):
    """Deutsche Fassung einer Fehlermeldung (Ausnahme oder Text) - für gespeicherte Werte."""
    a = fehler.args[0] if isinstance(fehler, BaseException) and len(fehler.args) == 1 else fehler
    return getattr(a, "de", None) or str(fehler)


def text(*pfad, ersatz=None, _sprache=None, **werte):
    """Text unter pfad, Platzhalter {name} mit werte gefüllt. Fehlt er: ersatz bzw. der letzte Schlüssel.
    Ist der Eintrag {"eins", "mehr"}, wählt anzahl=… die Form; eine ganze Zahl kommt mit Tausenderzeichen hinein.
    _sprache: nur intern (mit_deutsch) - sonst gilt SPRACHE."""
    wert = eintrag(*pfad, sprache=_sprache)
    anzahl = werte.get("anzahl")
    if ist_mehrzahl_form(wert):
        wert = wert["eins"] if anzahl == 1 else wert["mehr"]
    # Schritt 235 (Code-Prüfung): eine ganze Zahl als anzahl immer mit Tausenderzeichen (Regel 3) - auch in Texten
    # ohne Einzahl/Mehrzahl („Problemfotos ansehen (1.234)“)
    if isinstance(anzahl, int) and not isinstance(anzahl, bool):
        werte["anzahl"] = zahl(anzahl, sprache=_sprache)   # Schritt 254: deutsche Fassung mit deutschem Zeichen
    if not isinstance(wert, str):
        wert = ersatz if ersatz is not None else (pfad[-1] if pfad else "")
    for name, quelle in PLATZHALTER.items():          # Schritt 236: z. B. {bib_geschuetzt} = Dateiname der Bibliothek
        if name not in werte and "{" + name + "}" in wert:
            try:
                werte[name] = quelle() if callable(quelle) else quelle
            except Exception:                         # nie an einem Text abbrechen
                pass
    return fuellen(wert, **werte)


# Schritt 236: Platzhalter, die andere Module bereitstellen (Name -> Wert oder Funktion ohne Argumente) - z. B. setzt
# ft_bibliotheken {bib_geschuetzt} auf den Dateinamen in der Sprache der Tags („Geschuetzte_Tags.txt“ /
# „Etiquetas_protegidas.txt“). Bleibt beim Neuladen dieses Moduls (importlib.reload) erhalten.
PLATZHALTER = globals().get("PLATZHALTER") or {}


def fuellen(vorlage, **werte):
    """Platzhalter füllen - ein fehlender oder falsch geschriebener Platzhalter (Übersetzung) lässt den Text stehen."""
    try:
        return vorlage.format(**werte) if werte else vorlage
    except (KeyError, IndexError, ValueError):
        return vorlage


def datum_zeit(jahr, monat, tag, stunde, minute):
    """Datum + Uhrzeit in der Schreibweise der Sprache (allgemein.json „datum_zeit“; Deutsch: 30.11.2026 14:39)."""
    vorlage = eintrag("allgemein", "datum_zeit")
    return fuellen(vorlage if isinstance(vorlage, str) else "{tag}.{monat}.{jahr} {stunde}:{minute}",
                   jahr=jahr, monat=monat, tag=tag, stunde=stunde, minute=minute)


def dezimal(wert, stellen=2):
    """Kommazahl mit dem Dezimalzeichen der Sprache (allgemein.json „zahl_dezimal“; Deutsch: 0,83, Englisch: 0.83)."""
    zeichen = eintrag("allgemein", "zahl_dezimal")
    return f"{wert:.{stellen}f}".replace(".", zeichen if isinstance(zeichen, str) else ",")


def tausender(sprache=None):
    """Tausenderzeichen der gewählten Sprache (allgemein.json „zahl_tausender“; Deutsch: Punkt)."""
    zeichen = eintrag("allgemein", "zahl_tausender", sprache=sprache)
    return zeichen if isinstance(zeichen, str) else "."


def zahl(n, sprache=None):
    """Ganze Zahl mit dem Tausenderzeichen der Sprache: 1352 -> '1.352' (de) bzw. '1,352' (en). Anderes unverändert.
    sprache: Kürzel (Schritt 254, für die deutsche Fassung von mit_deutsch) - sonst die Programmsprache."""
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    if isinstance(n, bool) or not isinstance(n, int):
        return str(n)
    return f"{n:,}".replace(",", tausender(sprache))
