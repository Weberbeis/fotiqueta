"""
Foto_tagger - grafische Oberfläche (Windows) für Foto_tagger_kern.py

Start ohne EXE:  python Foto_tagger_GUI.py          (Foto_tagger_kern.py muss im selben Ordner liegen)
EXE bauen:       EXE_erstellen.bat doppelklicken     ->  dist\\Foto_tagger.exe

Die eigentliche Arbeit macht unverändert Foto_tagger_kern.py. Die Oberfläche setzt nur dessen Einstellungen,
startet den Lauf im Hintergrund, zeigt Ausgabe und Fortschritt an und kann nach dem aktuellen Bild sauber stoppen.
Die Einstellungen der Oberfläche werden in %APPDATA%\\Foto_tagger\\gui_einstellungen.json gespeichert.
"""
import os
import re
import sys
import glob
import json
import time
import queue
import shutil
import threading
import traceback
import subprocess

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

import Foto_tagger_kern as ft
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen
import foto_backups as fb              # Reiter "Sicherungen": Sicherungen auflisten, wiederherstellen, löschen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)

try:                                   # tkinter wird nur für das Fenster gebraucht (Logik ist ohne testbar)
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk, filedialog, messagebox
except ImportError:                    # pragma: no cover
    tk = tkfont = ttk = filedialog = messagebox = None

TITEL = f"Foto_tagger V{ft.VERSION}"
KEIN_FENSTER = 0x08000000 if os.name == "nt" else 0       # CREATE_NO_WINDOW

# ----------------------------------------------------------------------------------------------------------------
# Was die Oberfläche anzeigt: (Schlüssel, Typ, Beschriftung, Hilfetext, Reiter)
# ----------------------------------------------------------------------------------------------------------------
FELDER = [
    ("BILD_ORDNER", "pfad", "Bilderordner", "Wird inklusive aller Unterordner bearbeitet.", "oben"),
    ("MODELL", "modell", "KI-Modell",
     "Modelle, die LM Studio gerade anbietet. Nur Modelle mit Bildverständnis (Vision) sind geeignet. "
     "Leer = erstes verfügbares Modell.", "oben"),
    # --- Fotos taggen ---
    ("NUR_ANALYSIEREN", "bool", "Nur analysieren (Bestandsaufnahme ohne KI, nichts verändern)",
     "Zählt nur, welche Bilder schon Tags haben, und schreibt die CSV. LM Studio wird nicht gebraucht.", "Fotos taggen"),
    ("NUR_VERGLEICHEN", "bool", "Vergleichsmodus (KI analysiert, Bilder bleiben unverändert)",
     "Ergebnisse nur in der CSV und in _Modellvergleich_Uebersicht.csv - zum Vergleichen von Modellen und "
     "Einstellungen. Je Modell einen Lauf machen.", "Fotos taggen"),
    ("VERGLEICH_NAME", "text", "Bezeichnung des Vergleichslaufs (optional)",
     "z. B. 'ohne Vorlage' - wird an die Spalten der Vergleichsübersicht gehängt, um Einstellungen mit demselben "
     "Modell zu vergleichen.", "Fotos taggen"),
    ("PROBELAUF_AKTIV", "bool", "Probelauf: nach dieser Anzahl Bilder stoppen",
     "Zum Testen. Gezählt werden Bilder, die geändert (bzw. im Vergleichsmodus analysiert) wurden.", "Fotos taggen"),
    ("PROBELAUF_ANZAHL", "int", "Anzahl Bilder im Probelauf", "", "Fotos taggen"),
    ("BEREITS_GETAGGTE_UEBERSPRINGEN", "bool", "Bereits getaggte Bilder überspringen",
     "Bilder mit Sach-Tags oder Beschreibung (auch aus digiKam) werden ausgelassen. Nur Gesichter/Personen "
     "zählen nicht als getaggt. Für reine Nachträge neuer Fotos einschalten.", "Fotos taggen"),
    ("EXIFTOOL_MARKER_UEBERSPRINGEN", "bool", "Von Foto_tagger bearbeitete Bilder überspringen",
     "Bilder mit dem Foto_tagger-Marker werden ausgelassen - praktisch zum Fortsetzen nach einem Abbruch.", "Fotos taggen"),
    ("GLEICHES_MODELL_UEBERSPRINGEN", "bool", "Schon mit diesem KI-Modell getaggte Bilder überspringen",
     "Ein erneuter Lauf mit demselben Modell liefert nur andere, nicht bessere Tags. Mit einem neuen Modell werden die "
     "Bilder automatisch neu getaggt. Ausschalten, wenn geänderte Synonyme/Regeln auf schon getaggte Bilder "
     "angewendet werden sollen.", "Fotos taggen"),
    ("PROBLEMBILDER_UEBERSPRINGEN", "bool", "Fast schwarze, weiße, einfarbige oder völlig unscharfe Bilder ohne KI überspringen",
     "Z. B. versehentlich in der Tasche ausgelöste Fotos oder ein Finger vor der Linse. Sie bleiben unverändert, stehen "
     "am Ende des Laufs unter 'Bitte ansehen' und zählen nicht als KI-Fehler (kein Abbruch nach mehreren in Folge).",
     "Fotos taggen"),
    ("UNSCHAERFE_HINWEIS", "bool", "Möglicherweise unscharfe Bilder melden",
     "Unscharfe Bilder werden trotzdem getaggt, aber im CSV-Hinweis und am Ende des Laufs unter 'Bitte ansehen' "
     "genannt. Gewollte Unschärfe (Nebel, Nacht, Hintergrund) kann ebenfalls gemeldet werden.", "Fotos taggen"),
    ("UNSCHAERFE_GRENZE", "int", "Grenze für 'möglicherweise unscharf'",
     "Schärfewert der schärfsten Bildbereiche; darunter wird gemeldet. Höher = mehr Meldungen, niedriger = nur deutlich "
     "verwackelte Bilder. Der Wert jedes gemeldeten Bildes steht im CSV-Hinweis. Standard 180.", "Fotos taggen"),
    ("GPS_ZU_ORT_AUFLOESEN", "bool", "GPS in Ortsnamen umwandeln (OpenStreetMap)",
     "ACHTUNG: sendet die GPS-Koordinaten an OpenStreetMap (Nominatim). Die Bilder selbst bleiben lokal. "
     "Ortsdaten © OpenStreetMap-Mitwirkende (openstreetmap.org/copyright).", "Fotos taggen"),
    ("GEO_MAX_FEHLER", "int", "Ortsauflösung abschalten nach Fehlern in Folge",
     "Nach so vielen Bildern in Folge ohne Antwort von OpenStreetMap wird die Ortsauflösung für den Lauf "
     "abgeschaltet. 0 = nie.", "Fotos taggen"),
    ("ORTSNAMEN_VORSILBEN_ENTFERNEN", "liste", "Vorsilben aus Ortsnamen entfernen (mit Komma getrennt)",
     "Z. B. 'Parroquia' macht aus 'Parroquia San José' den Ort 'San José'. Leer = aus.", "Fotos taggen"),
    # --- Metadaten schreiben / Sicherungen ---
    ("SICHERUNG_ERSTELLEN", "bool", "Originale vor dem Ändern sichern",
     "Jedes Bild wird vor der ersten Änderung kopiert. Es bleibt immer das allererste Original erhalten.",
     "Sicherungen"),
    ("SICHERUNG_ORDNER", "pfad", "Sicherungsordner",
     "Außerhalb von OneDrive und außerhalb des Bilderordners. Leer = 'bild.jpg_original' neben dem Bild "
     "(wird mit OneDrive hochgeladen und blockiert wiederholtes Taggen).", "Sicherungen"),
    ("KI_TAGS_ERSETZEN", "bool", "Frühere KI-Tags ersetzen statt anhäufen",
     "Eigene Tags, Personen und digiKam-/Lightroom-Tags bleiben immer erhalten.", "Metadaten schreiben"),
    ("KI_BESCHREIBUNG_ERSETZEN", "bool", "Vom Foto-Tagger geschriebene Beschreibungen ersetzen",
     "Für den Wechsel zu einem besseren Modell: Eine Beschreibung, die der Foto-Tagger selbst geschrieben hat und die "
     "seitdem niemand geändert hat, wird durch die neue ersetzt. Eigene oder in digiKam geänderte Beschreibungen "
     "bleiben immer. Aus = vorhandene Beschreibungen werden nie überschrieben.", "Metadaten schreiben"),
    ("ALTE_CSV_AUSWERTEN", "bool", "Alte KI-Tags aus früheren CSV-Berichten erkennen",
     "Für Bilder, die mit älteren Versionen (v5 und früher) getaggt wurden.", "Metadaten schreiben"),
    ("UNVERAENDERTE_NICHT_SCHREIBEN", "bool", "Unveränderte Bilder nicht neu schreiben",
     "Schont OneDrive: kein erneuter Upload, wenn sich nichts ändert.", "Metadaten schreiben"),
    ("DATEIDATUM_ERHALTEN", "bool", "Änderungsdatum der Dateien erhalten",
     "Wichtig für die Sortierung nach Datum im Explorer.", "Metadaten schreiben"),
    ("CSV_EXPORTIEREN", "bool", "CSV-Bericht im Bilderordner speichern",
     "Semikolon-getrennt, UTF-8 - öffnet mit jeder Tabellenkalkulation (z. B. LibreOffice Calc, Microsoft Excel) "
     "oder einem Texteditor.", "Metadaten schreiben"),
    ("IPTC_NORMGERECHT", "bool", "IPTC-Werte normgerecht kürzen",
     "IPTC erlaubt nur begrenzte Längen (Schlagwort 64 Bytes). XMP behält immer den vollen Text.",
     "Metadaten schreiben"),
    # --- Schlagwörter ---
    ("DIGIKAM_TAGSLIST_ERGAENZEN", "bool", "KI-Tags auch in die digiKam-TagsList eintragen",
     "Nur bei Bildern, die schon eine digiKam-TagsList haben; sonst zeigt digiKam die neuen Tags nicht.",
     "Schlagwörter"),
    ("DIGIKAM_KI_ELTERNTAG", "text", "Eltern-Tag in digiKam",
     "KI-Tags erscheinen in digiKam darunter, z. B. 'KI-Tags/Hund'. Leer = ohne Eltern-Tag.", "Schlagwörter"),
    ("DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN", "bool", "Vorhandene digiKam-Hierarchie nutzen",
     "Statt 'KI-Tags/Hund' einen vorhandenen Pfad wie 'Tiere/Hund' verwenden.", "Schlagwörter"),
    ("VORHANDENE_TAGS_ALS_VORLAGE", "bool", "Vorhandene Tags der KI als Vorlage geben",
     "Für einheitliche Schreibweise mit deinem Bestand. Mehr Vorlage = die KI übernimmt eher unpassende Begriffe.",
     "Schlagwörter"),
    ("MAX_VORLAGE_TAGS", "int", "Höchstzahl Vorlage-Tags", "Mehr Tags machen den Prompt länger.", "Schlagwörter"),
    ("TAG_ANZAHL", "text", "Gewünschte Tag-Anzahl", "z. B. 4-6. Weniger Tags = weniger Vermutungen.",
     "Schlagwörter"),
    ("HAUPTKATEGORIEN", "liste", "Hauptkategorien (mit Komma getrennt)",
     "Die KI nimmt daraus 1-2 Oberbegriffe, wenn sie eindeutig passen. Leer = aus.", "Schlagwörter"),
    ("UNERWUENSCHTE_TAGS", "menge", "Eigene unerwünschte Tags (mit Komma getrennt)",
     "Zusätzlich zur Bibliothek 'Unerwuenschte_Tags_Deutsch.txt': diese Tags werden verworfen.",
     "Schlagwörter"),
    ("TAG_SYNONYME", "synonyme", "Eigene Synonyme (eine Zeile pro Eintrag: alt = neu)",
     "Zusätzlich zu den Bibliotheken (Synonyme, Marken) - eigene Einträge haben Vorrang, z. B. 'hunde = Hund'. "
     "Ein eigener Eintrag gilt genau so geschrieben, auch wenn deine Tags noch eine andere Groß-/Kleinschreibung "
     "haben (z. B. 'homag = HOMAG'). Sonst gilt die häufigste Schreibweise deiner Tags.", "Schlagwörter"),
    ("BESTAND_ANGLEICHEN", "bool", "Einzahl/Mehrzahl an vorhandene Tags angleichen",
     "Liefert die KI 'Lagerregale' und gibt es in deinen Tags schon 'Lagerregal', wird die vorhandene Form genommen - "
     "ebenso umgekehrt ('Brett' wird zu deinem 'Bretter'). "
     "Es wird nur auf Begriffe abgebildet, die du schon verwendest.", "Schlagwörter"),
    ("OBERBEGRIFFE_WEGLASSEN", "bool", "Allgemeine Begriffe weglassen, wenn ein genauerer da ist",
     "Kein KI-Tag 'Fahrzeug' neben 'Lkw', kein 'Rohr' neben 'Kanalrohr', kein 'Holz' neben 'Brennholz'. "
     "Eigene Tags und Ortstags werden nie entfernt.", "Schlagwörter"),
    # --- KI-Einstellungen ---
    ("LM_STUDIO_URL", "text", "LM-Studio-Adresse", "Standard: http://localhost:1234/v1", "KI-Einstellungen"),
    ("MAX_BILDSEITE", "int", "Bildgröße für die KI (längste Seite, Pixel; 0 = nicht verkleinern)",
     "Nur die Kopie für die KI wird verkleinert, das Foto bleibt unverändert. Größer = mehr Details, braucht aber "
     "mehr Context Length und Grafikspeicher. 0 = Originalgröße (für starke Hardware).", "KI-Einstellungen"),
    ("AUFNAHMEZEIT_AN_KI", "bool", "Aufnahmezeit an die KI geben",
     "Datum und Uhrzeit aus den Bilddaten werden mitgeschickt - hilft bei Sonnenaufgang/-untergang und Tag/Nacht. "
     "Eine Jahreszeit wird daraus bewusst nicht abgeleitet.", "KI-Einstellungen"),
    ("VORHANDENE_TAGS_ALS_KONTEXT", "bool", "Vorhandene Tags des Bildes als Kontext an die KI geben",
     "Die eigenen Tags (ohne Personen und frühere KI-Tags) gelten als richtig - die KI ergänzt nur fehlende Begriffe "
     "und widerspricht nicht (z. B. kein 'Aal' neben 'Wels').", "Schlagwörter"),
    ("ORDNERNAME_AN_KI", "bool", "Ordnernamen als Hinweis auf Anlass und Ort an die KI geben",
     "Die Ordner vom Bilderordner bis zum Foto gehen bereinigt mit, z. B. 'Kinder_Firmung_20190518' als "
     "'Kinder Firmung 2019' - so erkennt die KI etwa eine Firmung, Hochzeit oder ein Urlaubsziel. Allgemeine Namen wie "
     "'Bilder' oder 'DCIM' entfallen. Personennamen daraus sollen weder Tag noch Beschreibung werden.", "Schlagwörter"),
    ("TAGESZEIT_PRUEFEN", "bool", "Sonnenauf-/-untergang mit der Uhrzeit abgleichen",
     "Vormittags wird ein KI-Tag 'Sonnenuntergang' zu 'Sonnenaufgang', nachmittags umgekehrt; zwischen 10 und 15 Uhr "
     "fallen beide weg. Gilt überall auf der Welt.", "KI-Einstellungen"),
    ("KI_MIN_TAGS", "int", "Mindestzahl brauchbarer Tags",
     "Weniger = Bild bleibt unverändert ('Übersprungen'), gar keine = 'Fehler KI'. 0 = Prüfung aus.",
     "Schlagwörter"),
    ("KI_MAX_TAGS", "int", "Höchstzahl Tags", "Mehr werden abgeschnitten (die ersten zählen). 0 = keine Grenze.",
     "Schlagwörter"),
    ("MAX_ANTWORT_TOKENS", "int", "Höchstlänge der KI-Antwort (Tokens)",
     "Inklusive Denktext. Bei 'Antwort abgeschnitten' erhöhen. 0 = ohne Grenze.", "KI-Einstellungen"),
    ("KI_TIMEOUT", "int", "Wartezeit pro Bild (Sekunden)", "Danach gilt das Bild als 'Fehler KI'.", "KI-Einstellungen"),
    ("KI_TEMPERATUR", "float", "Temperatur",
     "0 = bei gleichem Foto (fast) immer dieselbe Antwort (empfohlen). Höher = abwechslungsreicher, aber jeder Lauf "
     "liefert andere Tags. Denkmodelle laufen mit 0.6 oft stabiler.", "KI-Einstellungen"),
    ("KI_MAX_FEHLER_FOLGE", "int", "Abbruch nach KI-Fehlern in Folge", "0 = nie abbrechen.", "KI-Einstellungen"),
    ("PROMPT_REGELN", "zeilen", "Eigene Regeln für die KI (eine pro Zeile)",
     "Zusätzlich zur Bibliothek 'KI_Regeln_Deutsch.txt' (Knopf 'Bibliotheken öffnen' darunter): eigene Regeln werden "
     "danach nummeriert an die Anfrage gehängt, z. B. 'Tagge nur, was eindeutig zu sehen ist.'", "KI-Einstellungen"),
    ("EXIFTOOL_ORDNER", "pfad", "ExifTool-Ordner (optional)",
     "Nur nötig, wenn ExifTool weder im PATH noch neben dieser Anwendung (auch im Unterordner 'exiftool') liegt. "
     "Der Ordner muss exiftool.exe und exiftool_files enthalten.", "KI-Einstellungen"),
]
REITER = ["Fotos taggen", "Metadaten schreiben", "Schlagwörter", "KI-Einstellungen", "Sicherungen",
          "Ordner bereinigen"]                            # nach Arbeitsablauf (Schritt 51; "Ordner bereinigen" seit
                                                         # Schritt 63, vorher "Dateinamen bereinigen")
MIT_STARTLEISTE = REITER[:4]                    # Start/Stopp nur unter den Einstellungs-Reitern
NUR_GUI = {"PROBELAUF_AKTIV", "EXIFTOOL_ORDNER"}
# Anzeigefilter im Reiter "Sicherungen"
ANZEIGE_ALLE, ANZEIGE_MIT_FOTO, ANZEIGE_OHNE_FOTO = "Alle", "Nur mit Foto", "Nur ohne Foto (verwaist)"
ANSICHT_LAEUFE, ANSICHT_FOTOS = "Läufe", "Einzelne Fotos"
MINIMUM = {"PROBELAUF_ANZAHL": 1, "GEO_MAX_FEHLER": 0, "MAX_VORLAGE_TAGS": 0, "MAX_BILDSEITE": 0,
           "KI_MIN_TAGS": 0, "KI_MAX_TAGS": 0, "MAX_ANTWORT_TOKENS": 0, "KI_TIMEOUT": 10, "KI_MAX_FEHLER_FOLGE": 0,
           "UNSCHAERFE_GRENZE": 0}
BESCHRIFTUNG = {k: b for k, _, b, *_ in FELDER}


# ----------------------------------------------------------------------------------------------------------------
# Werte umwandeln, prüfen, übernehmen (ohne Fenster testbar)
# ----------------------------------------------------------------------------------------------------------------
def anzeige(typ, wert):
    """Python-Wert -> Anzeige in der Oberfläche."""
    if typ == "bool":
        return bool(wert)
    if wert is None:
        return ""
    if typ == "liste":
        return ", ".join(str(x) for x in wert)
    if typ == "menge":
        return ", ".join(sorted(str(x) for x in wert))
    if typ == "zeilen":
        return "\n".join(str(x) for x in wert)
    if typ == "synonyme":
        return "\n".join(f"{k} = {v}" for k, v in wert.items())
    return str(wert)


def standardwerte():
    """Werte aus Foto_tagger_kern.py (Stand beim Programmstart), dazu sichere Vorgaben der Oberfläche."""
    werte = {k: anzeige(typ, getattr(ft, k)) for k, typ, *_ in FELDER if k not in NUR_GUI}
    werte["PROBELAUF_AKTIV"] = True                       # beim ersten Start sicher: nur ein Probelauf
    werte["PROBELAUF_ANZAHL"] = str(ft.PROBELAUF_ANZAHL or 3)
    werte["EXIFTOOL_ORDNER"] = ""
    return werte


STANDARD = standardwerte()


def einlesen(schluessel, typ, wert):
    """Anzeige -> Python-Wert. Wirft ValueError mit verständlicher Meldung."""
    name = BESCHRIFTUNG[schluessel]
    if typ == "bool":
        return bool(wert)
    text = str(wert).strip()
    if typ == "int":
        try:
            zahl = int(text)
        except ValueError:
            raise ValueError(f"{name}: '{text}' ist keine ganze Zahl")
        if zahl < MINIMUM.get(schluessel, 0):
            raise ValueError(f"{name}: mindestens {MINIMUM.get(schluessel, 0)}")
        if schluessel == "MAX_BILDSEITE" and 0 < zahl < 256:
            raise ValueError(f"{name}: 0 (nicht verkleinern) oder mindestens 256")
        return zahl
    if typ == "float":
        try:
            zahl = float(text.replace(",", "."))
        except ValueError:
            raise ValueError(f"{name}: '{text}' ist keine Zahl")
        if not 0 <= zahl <= 2:
            raise ValueError(f"{name}: erlaubt sind 0 bis 2")
        return zahl
    if typ == "pfad":
        return os.path.abspath(os.path.expanduser(text.strip('"'))) if text else ""
    if typ == "modell":
        return text or None
    if typ in ("liste", "menge"):
        teile = [t.strip() for t in re.split(r"[,;\n]", text) if t.strip()]
        return list(dict.fromkeys(teile)) if typ == "liste" else {t.lower() for t in teile}
    if typ == "zeilen":
        return [z.strip() for z in text.splitlines() if z.strip()]
    if typ == "synonyme":
        ergebnis = {}
        for nr, zeile in enumerate(text.splitlines(), 1):
            if not zeile.strip():
                continue
            teile = re.split(r"\s*(?:=|->)\s*", zeile.strip(), maxsplit=1)
            if len(teile) != 2 or not teile[0] or not teile[1]:
                raise ValueError(f"{name}: Zeile {nr} '{zeile.strip()}' - Format 'alt = neu'")
            ergebnis[teile[0].lower()] = teile[1]
        return ergebnis
    return text


def uebernehme_einstellungen(werte):
    """Prüft alle Werte und setzt sie in Foto_tagger_kern. Gibt Fehlermeldungen zurück; bei Fehlern wird NICHTS
    übernommen."""
    fehler, neu = [], {}
    for k, typ, *_ in FELDER:
        if k == "PROBELAUF_ANZAHL" and not werte.get("PROBELAUF_AKTIV"):
            neu[k] = 0
            continue
        try:
            neu[k] = einlesen(k, typ, werte.get(k, STANDARD.get(k, "")))
        except ValueError as e:
            fehler.append(str(e))
    ordner = neu.get("BILD_ORDNER", "")
    if not ordner or not os.path.isdir(ordner):
        fehler.append(f"Bilderordner nicht gefunden: {ordner or '(leer)'}")
    if not str(neu.get("LM_STUDIO_URL", "")).startswith(("http://", "https://")):
        fehler.append("LM-Studio-Adresse muss mit http:// beginnen")
    if not neu.get("TAG_ANZAHL"):
        fehler.append("Gewünschte Tag-Anzahl darf nicht leer sein")
    if neu.get("EXIFTOOL_ORDNER") and not os.path.isdir(neu["EXIFTOOL_ORDNER"]):
        fehler.append(f"ExifTool-Ordner nicht gefunden: {neu['EXIFTOOL_ORDNER']}")
    if fehler:
        return fehler
    for k, wert in neu.items():
        if k not in NUR_GUI:
            setattr(ft, k, wert)
    return []


def einstellungs_datei():
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Foto_tagger", "gui_einstellungen.json")


# Pläne und Rückgängig-Protokolle des Reiters "Dateinamen" pro Windows-Benutzer (immer beschreibbar, auch wenn die
# EXE in einem schreibgeschützten Ordner liegt)
db.PROTOKOLL_WURZEL = os.path.join(os.path.dirname(einstellungs_datei()), "Dateinamen_Protokolle")
# Bibliotheken (Synonyme, Marken, unerwünschte Tags) als bearbeitbare Textdateien pro Windows-Benutzer
ft.BIBLIOTHEK_ORDNER = os.path.join(os.path.dirname(einstellungs_datei()), "Bibliotheken")


SYNONYME_STAND = 24   # Version der eingebauten Listen. Ältere gespeicherte Einstellungen werden EINMAL ergänzt.
                      #   Ab 22: eingebaute Listen stehen in den Bibliotheken, die Felder enthalten nur Eigenes.
                      #   23: Temperatur-Standard 0.2 -> 0 (ein selbst gewählter anderer Wert bleibt).
                      #   24: Regeln für die KI stehen in der Bibliothek KI_Regeln_Deutsch.txt, das Feld enthält
                      #       nur noch eigene Regeln.
                      #   Erhöhen, wenn neue Einträge dazukommen (16: Marken-Schreibweisen, Ara, Papagei ...;
                      #   17: Airport, Galeria, Strasse; 18: Tierarten-Regel, Füllwörter, Bench/Cafe/Paare ...;
                      #   19: Grasfeld/Grasland -> Wiese; 20: Moos, Künstliche Intelligenz, Palette, Rohr, Lkw,
                      #   Regel "Dokument nur für Papier"; 21: Geschäfte, Werkstücke, Bretter, Lagerregale,
                      #   Werkshalle -> Werkhalle).


def ergaenze_menge(gespeichert_text, standard_text):
    """Unerwünschte Tags: gespeicherte behalten, fehlende eingebaute ergänzen."""
    teile = [t.strip() for t in re.split(r"[,;\n]", str(gespeichert_text)) if t.strip()]
    vorhanden = {t.lower() for t in teile}
    teile += [t.strip() for t in str(standard_text).split(",") if t.strip() and t.strip().lower() not in vorhanden]
    return ", ".join(teile)


def ergaenze_regeln(text, stand=0):
    """Neue eingebaute Regeln anhängen, wenn sie in den gespeicherten Regeln noch fehlen - jede nur für Einstellungen,
    die älter als die Regel sind (selbst gelöschte Regeln kommen danach nicht wieder)."""
    zeilen = [z for z in str(text).splitlines() if z.strip()]
    for r in ft.EINGEBAUTE_KI_REGELN:
        if stand < 18 and r.startswith("Tierarten nur nennen") and \
                not any(z.strip().startswith("Tierarten") for z in zeilen):
            zeilen.append(r)
        if stand < 20 and r.startswith("'Dokument' nur für") and not any("'Dokument' nur" in z for z in zeilen):
            zeilen.append(r)
    return "\n".join(zeilen)

# Regel aus v14/v15-Anfang, die Marken verbot. Steht sie unverändert in gespeicherten Einstellungen, wird sie durch
# die neuen Regeln ersetzt (Marken taggen, Orte/Namen von Bildschirmen weiter nicht). Eigene Regeln bleiben.
ALTE_MARKEN_REGEL = ("Keine Orte, Länder, Namen, Marken oder Daten aus abgebildeten Texten, Schildern, Bildschirmen "
                     "oder Fotos ableiten.")


# Erste v15-Fassung der Marken-Regel (erlaubte auch "eindeutig erkennbar" - führte zu geratenen Marken).
ERSTE_MARKEN_REGEL_V15 = ("Marken, Hersteller und Produktnamen (z. B. Samsung, Dacia, Nokia, Xiaomi, Philips) als Tag "
                          "in der offiziellen Schreibweise angeben, wenn Logo oder Schriftzug lesbar ist oder das "
                          "Produkt eindeutig erkennbar ist - nicht raten.")


def ersetze_alte_regeln(text):
    marke = [r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Marken, Hersteller")]
    neue = marke + [r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Keine Orte, Länder, Personennamen")]
    zeilen = []
    for z in str(text).splitlines():
        if z.strip() == ALTE_MARKEN_REGEL:
            zeilen += [r for r in neue if r not in zeilen]
        elif z.strip() == ERSTE_MARKEN_REGEL_V15:
            zeilen += [r for r in marke if r not in zeilen]
        else:
            zeilen.append(z)
    return "\n".join(zeilen)


def synonym_schluessel(zeile):
    teile = re.split(r"\s*(?:=|->)\s*", zeile.strip(), maxsplit=1)
    return teile[0].lower() if len(teile) == 2 and teile[0] and teile[1] else None


def ergaenze_synonyme(gespeichert_text, standard_text):
    """Gespeicherte Synonyme behalten (auch eigene Änderungen) und nur fehlende Einträge der neuen Liste anhängen."""
    zeilen = [z for z in str(gespeichert_text).splitlines() if z.strip()]
    vorhanden = {synonym_schluessel(z) for z in zeilen}
    neu = [z for z in str(standard_text).splitlines() if z.strip() and synonym_schluessel(z) not in vorhanden]
    return "\n".join(zeilen + neu)


# Eingebaute Einträge, die erst mit Stand 20/21 dazukamen - fehlen sie in älteren Einstellungen, wurden sie nicht
# gelöscht, sondern gab es sie damals noch nicht.
SYNONYME_SEIT = {
    20: {"moss", "künstlicheintelligenz", "kunstliche intelligenz", "ki", "paletten", "holzpaletten", "rohre",
         "baumstämme", "münzen", "dokumente", "lastwagen", "lastkraftwagen"},
    21: {"geschäfte", "werkstücke", "holzbretter", "bretter", "lagerregale", "regale", "werkshalle", "werkshallen",
         "werkhallen"},
}


def trenne_eigene_synonyme(text, stand):
    """Umstellung auf Bibliotheken (Stand 22): Aus der gespeicherten Gesamtliste bleiben nur EIGENE Einträge
    (neue oder geänderte). Gibt (eigene_text, abgeschaltete_schluessel) zurück - abgeschaltet = eingebaute Einträge,
    die der Nutzer früher gelöscht hatte (sie werden in der Bibliothek mit # abgeschaltet)."""
    eingebaut = {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}
    eigene, gespeichert = [], set()
    for z in str(text).splitlines():
        k = synonym_schluessel(z)
        if not k:
            continue
        gespeichert.add(k)
        wert = re.split(r"\s*(?:=|->)\s*", z.strip(), maxsplit=1)[1].strip()
        if eingebaut.get(k) != wert:
            eigene.append(z.strip())
    abgeschaltet = set()
    if stand >= 19 and gespeichert:
        spaeter = set().union(*(s for st, s in SYNONYME_SEIT.items() if st > stand))
        abgeschaltet = {k for k in eingebaut if k not in gespeichert and k not in spaeter}
    return "\n".join(eigene), abgeschaltet


def trenne_eigene_regeln(text, stand):
    """Umstellung auf die Regel-Bibliothek (Stand 24): Gibt (eigene_text, eingebaute_in_gespeicherter_reihenfolge,
    abgeschaltete) zurück. Abgeschaltet = eingebaute Regeln, die in gespeicherten Einstellungen ab Stand 18 fehlen
    (vom Nutzer gelöscht). Ältere Stände hatten andere Regeltexte - dort wird nichts abgeschaltet."""
    zeilen = [z.strip() for z in str(text).splitlines() if z.strip()]
    eingebaut = set(ft.EINGEBAUTE_KI_REGELN)
    eigene = [z for z in zeilen if z not in eingebaut]
    reihenfolge = [z for z in zeilen if z in eingebaut]
    abgeschaltet = [r for r in ft.EINGEBAUTE_KI_REGELN if r not in zeilen] if stand >= 18 else []
    return "\n".join(eigene), reihenfolge, abgeschaltet


def trenne_eigene_menge(text, stand):
    """Wie trenne_eigene_synonyme für die unerwünschten Tags."""
    teile = [t.strip() for t in re.split(r"[,;\n]", str(text)) if t.strip()]
    eigene = [t for t in teile if t.lower() not in ft.EINGEBAUTE_UNERWUENSCHTE]
    gespeichert = {t.lower() for t in teile}
    abgeschaltet = ({w for w in ft.EINGEBAUTE_UNERWUENSCHTE if w not in gespeichert}
                    if stand >= 18 and gespeichert else set())
    return ", ".join(eigene), abgeschaltet


def lade_einstellungen(pfad=None):
    werte = dict(STANDARD)
    try:
        with open(pfad or einstellungs_datei(), encoding="utf-8") as f:
            gespeichert = json.load(f)
        for k, v in gespeichert.items():
            if k in werte and isinstance(v, type(werte[k])):
                werte[k] = v
        stand = gespeichert.get("_synonyme_stand", 0)
        # Alter Standard 0.2 lieferte bei jedem Lauf andere Tags -> einmalig auf den neuen Standard 0 setzen
        if stand < 23 and str(werte.get("KI_TEMPERATUR", "")).replace(",", ".").strip() in ("0.2", "0.20"):
            werte["KI_TEMPERATUR"] = STANDARD["KI_TEMPERATUR"]
        # Umstellung auf Bibliotheken: Eingebautes steht ab jetzt in den Bibliotheksdateien, im Feld bleibt nur
        # Eigenes. Früher gelöschte eingebaute Einträge werden in der Bibliothek abgeschaltet (# davor).
        abgeschaltet = set()
        if stand < 22 and "TAG_SYNONYME" in gespeichert:
            werte["TAG_SYNONYME"], weg = trenne_eigene_synonyme(werte["TAG_SYNONYME"], stand)
            abgeschaltet |= weg
        if stand < 22 and "UNERWUENSCHTE_TAGS" in gespeichert:
            werte["UNERWUENSCHTE_TAGS"], weg = trenne_eigene_menge(werte["UNERWUENSCHTE_TAGS"], stand)
            abgeschaltet |= weg
        if abgeschaltet and ft.BIBLIOTHEK_ORDNER:
            try:
                ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
                ft.schalte_bibliothek_eintraege_ab(ft.BIBLIOTHEK_ORDNER, abgeschaltet)
            except OSError:
                pass
        if stand < 20 and "PROMPT_REGELN" in gespeichert:
            werte["PROMPT_REGELN"] = ergaenze_regeln(werte["PROMPT_REGELN"], stand)
        if "PROMPT_REGELN" in gespeichert:
            werte["PROMPT_REGELN"] = ersetze_alte_regeln(werte["PROMPT_REGELN"])
        # Umstellung auf die Regel-Bibliothek: eingebaute Regeln (in gespeicherter Reihenfolge) wandern in
        # KI_Regeln_Deutsch.txt, im Feld bleiben nur eigene Regeln. Der Prompt bleibt dadurch gleich.
        if stand < 24 and "PROMPT_REGELN" in gespeichert:
            eigene, reihenfolge, weg = trenne_eigene_regeln(werte["PROMPT_REGELN"], stand)
            if ft.BIBLIOTHEK_ORDNER:
                try:
                    ft.uebernimm_ki_regeln(ft.BIBLIOTHEK_ORDNER, reihenfolge, weg)
                    werte["PROMPT_REGELN"] = eigene
                except OSError:
                    pass                               # Bibliothek nicht schreibbar: Feld bleibt, wie es war
    except Exception:
        pass
    return werte


def speichere_einstellungen(werte, pfad=None):
    try:
        pfad = pfad or einstellungs_datei()
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "w", encoding="utf-8") as f:
            json.dump(dict(werte, _synonyme_stand=SYNONYME_STAND), f, ensure_ascii=False, indent=1)
    except OSError:
        pass


# ---------- Persönliche Einstellungen sichern / laden ----------
MAX_AUTO_SICHERUNGEN = 20


def auto_sicherungs_ordner(einstellungs_pfad=None):
    """Automatische Sicherungen liegen neben gui_einstellungen.json im Unterordner Einstellungs_Sicherungen."""
    return os.path.join(os.path.dirname(einstellungs_pfad or einstellungs_datei()), "Einstellungs_Sicherungen")


def exportiere_einstellungen(werte, pfad):
    """Schreibt alle Einstellungen (inkl. eigener Synonyme, unerwünschter Tags, KI-Regeln) in eine JSON-Datei.
    Wirft OSError, wenn das Schreiben scheitert."""
    os.makedirs(os.path.dirname(os.path.abspath(pfad)), exist_ok=True)
    daten = dict(werte, _synonyme_stand=SYNONYME_STAND, _foto_tagger=ft.VERSION,
                 _gesichert=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    return pfad


def auto_sicherung(werte, einstellungs_pfad=None):
    """Sicherung mit Zeitstempel vor dem Zurücksetzen. Hält die letzten MAX_AUTO_SICHERUNGEN Dateien."""
    ordner = auto_sicherungs_ordner(einstellungs_pfad)
    pfad = os.path.join(ordner, time.strftime("Einstellungen_%Y-%m-%d_%H-%M-%S.json"))
    exportiere_einstellungen(werte, pfad)
    alte = sorted(glob.glob(os.path.join(ordner, "Einstellungen_*.json")))
    for p in alte[:-MAX_AUTO_SICHERUNGEN]:
        try:
            os.remove(p)
        except OSError:
            pass
    return pfad


def importiere_einstellungen(pfad):
    """Liest eine gesicherte Einstellungsdatei. Wirft ValueError mit verständlicher Meldung, wenn es keine ist."""
    try:
        with open(pfad, encoding="utf-8") as f:
            gespeichert = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(f"Die Datei kann nicht gelesen werden ({e}).")
    if not isinstance(gespeichert, dict) or not any(k in STANDARD for k in gespeichert):
        raise ValueError("Die Datei enthält keine Foto_tagger-Einstellungen.")
    return lade_einstellungen(pfad)          # gleiche Prüfung und Ergänzung wie beim Programmstart


# ----------------------------------------------------------------------------------------------------------------
# Programme finden
# ----------------------------------------------------------------------------------------------------------------
def programm_ordner():
    """Ordner der EXE bzw. dieses Skripts."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def finde_exiftool(wunsch_ordner=""):
    """
    Sucht ExifTool: gewählter Ordner, Ordner der Anwendung, dessen Unterordner 'exiftool', dann PATH.
    Setzt ft.EXIFTOOL auf den gefundenen Pfad. Gibt (pfad, version) oder (None, grund) zurück.
    """
    namen = ("exiftool.exe", "exiftool") if os.name == "nt" else ("exiftool",)
    kandidaten = []
    for ordner in (wunsch_ordner, programm_ordner(), os.path.join(programm_ordner(), "exiftool")):
        if ordner:
            kandidaten += [os.path.join(ordner, n) for n in namen]
    gefunden = next((k for k in kandidaten if os.path.isfile(k)), None) or shutil.which("exiftool")
    if not gefunden:
        return None, "nicht gefunden"
    try:
        res = subprocess.run([gefunden, "-ver"], capture_output=True, text=True, timeout=30,
                             stdin=subprocess.DEVNULL, creationflags=KEIN_FENSTER)
        version = (res.stdout or "").strip()
        if res.returncode != 0 or not version:
            return None, f"startet nicht ({(res.stderr or '').strip()[:80] or 'Ordner exiftool_files fehlt?'})"
    except Exception as e:
        return None, f"startet nicht ({e})"
    ft.EXIFTOOL = gefunden
    return gefunden, version


def lade_modelle(url):
    """Modelle von LM Studio mit der angegebenen Adresse (kurzer Timeout)."""
    ft.LM_STUDIO_URL = url
    return ft.modell_liste()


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


DOKUMENTE = {"Anleitung": "Anleitung_Foto_tagger", "Release Notes": "Release_Notes_Foto_tagger"}


def finde_dokument(praefix):
    """PDF der Anleitung bzw. Release-Notes: neben der EXE (Windows-ZIP) oder eine Ebene darüber (EXE in "dist").
    Bevorzugt die Datei zur laufenden Version, sonst die neueste. None, wenn keine da ist."""
    for ordner in (programm_ordner(), os.path.dirname(programm_ordner())):
        genau = os.path.join(ordner, f"{praefix}_V{ft.VERSION}.pdf")
        if os.path.isfile(genau):
            return genau
        neueste = neueste_datei(ordner, f"{praefix}_V*.pdf")
        if neueste:
            return neueste
    return None


def dokument_adresse(praefix):
    """Ersatz, wenn das PDF fehlt: die Fassung im GitHub-Projekt (dort als Markdown lesbar)."""
    if not getattr(ft, "PROJEKT_URL", ""):
        return None
    return f"{ft.PROJEKT_URL}/blob/main/{praefix}_V{ft.VERSION}.md"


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


WARN_ROT, OK_GRUEN = "#B00020", "#1B6E20"
START_OHNE_SICHERUNG = "Auf eigene Gefahr ohne Sicherung starten"


def waehle_knopf(eltern, text, optionen, kopf=None, kopf_farbe=None, symbol="warning", fokus=0, gefahr=()):
    """Rückfrage mit beschrifteten Knöpfen statt Ja/Nein - wenn die Antworten keine Ja/Nein-Antworten sind.
    optionen: [(Beschriftung, Rückgabewert)]; der letzte Eintrag gilt auch für Esc und das Schließen-Kreuz.
    kopf: fette, farbige Überschrift mit Symbol ('warning', 'question', 'information'), z. B. rot "SICHERUNG IST
    AUS!" oder grün "SICHERUNG IST AN"; fokus: Index des vorausgewählten Knopfs (Enter); gefahr: Indizes der Knöpfe
    mit roter Schrift. Gibt den Rückgabewert des gedrückten Knopfs zurück."""
    warnung = kopf
    abbruch = optionen[-1][1]
    ergebnis = {"wert": abbruch}
    d = tk.Toplevel(eltern)
    d.title(TITEL)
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
        ttk.Label(kopf, text=warnung, foreground=kopf_farbe or WARN_ROT, font=schrift, wraplength=440,
                  justify="left").pack(side="left")
    ttk.Label(rahmen, text=text, wraplength=480, justify="left").pack(anchor="w")
    leiste = ttk.Frame(rahmen)
    leiste.pack(anchor="e", pady=(16, 0))
    ttk.Style().configure("Gefahr.TButton", foreground=WARN_ROT)

    def waehle(wert):
        ergebnis["wert"] = wert
        d.destroy()

    knoepfe = []
    for i, (beschriftung, wert) in enumerate(optionen):
        k = ttk.Button(leiste, text=beschriftung, command=lambda w=wert: waehle(w),
                       style="Gefahr.TButton" if i in gefahr else "TButton")
        k.pack(side="left", padx=(8, 0))
        knoepfe.append(k)
    d.protocol("WM_DELETE_WINDOW", lambda: waehle(abbruch))
    d.bind("<Escape>", lambda e: waehle(abbruch))
    d.update_idletasks()
    x = eltern.winfo_rootx() + max(0, (eltern.winfo_width() - d.winfo_reqwidth()) // 2)
    y = eltern.winfo_rooty() + max(0, (eltern.winfo_height() - d.winfo_reqheight()) // 3)
    d.geometry(f"+{x}+{y}")
    knoepfe[fokus].focus_set()
    d.bind("<Return>", lambda e: e.widget.invoke() if isinstance(e.widget, ttk.Button) else None)
    try:
        d.grab_set()
    except tk.TclError:
        pass
    global LETZTER_DIALOG
    LETZTER_DIALOG = (d, knoepfe)              # für Tests: Knöpfe ohne Mausklick auslösen
    eltern.wait_window(d)
    return ergebnis["wert"]


LETZTER_DIALOG = None


def _sicherungs_alter(eintrag):
    """Sortierschlüssel 'alt -> neu': Einmal-Sicherungen und *_original stammen aus der Zeit vor den Lauf-Sicherungen
    und zählen als älteste; Läufe sortieren über ihre Kennung (JJJJ-MM-TT_hh-mm-ss)."""
    lauf = eintrag.get("lauf") or ""
    if lauf in (fb.ALTE_SICHERUNG, fb.NEBEN_DEM_BILD):
        return (0, lauf)
    return (1, lauf)


def mehrfach_gesicherte_fotos(eintraege):
    """Anzahl der Fotos, für die mehr als eine Sicherung markiert ist."""
    zaehler = {}
    for e in eintraege:
        k = os.path.normcase(e["original"])
        zaehler[k] = zaehler.get(k, 0) + 1
    return sum(1 for n in zaehler.values() if n > 1)


def eine_sicherung_je_foto(eintraege, aelteste=True):
    """Pro Foto genau eine Sicherung: die älteste (Stand vor dem ersten Lauf) oder die neueste. Reihenfolge der
    Liste bleibt erhalten."""
    beste = {}
    for e in eintraege:
        k = os.path.normcase(e["original"])
        if k not in beste:
            beste[k] = e
        elif (_sicherungs_alter(e) < _sicherungs_alter(beste[k])) == aelteste:
            beste[k] = e
    gewaehlt = {id(e) for e in beste.values()}
    return [e for e in eintraege if id(e) in gewaehlt]


HERUNTERFAHREN_SEKUNDEN = 120       # Vorwarnzeit vor dem Herunterfahren nach einem Lauf (Schritt 53)
OHNE_KONSOLE = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def herunterfahren_planen(sekunden=HERUNTERFAHREN_SEKUNDEN):
    """Windows-Herunterfahren mit Vorwarnung planen ('shutdown /s /t'). Gibt eine Fehlermeldung zurück oder None."""
    try:
        r = subprocess.run(["shutdown", "/s", "/t", str(int(sekunden)), "/c",
                            "Foto-Tagger: Lauf beendet - der Rechner wird heruntergefahren."],
                           capture_output=True, text=True, creationflags=OHNE_KONSOLE)
        return None if r.returncode == 0 else (r.stderr or r.stdout or f"Rückgabewert {r.returncode}").strip()
    except OSError as e:
        return str(e)


def herunterfahren_abbrechen():
    """Geplantes Herunterfahren abbrechen ('shutdown /a'). Gibt eine Fehlermeldung zurück oder None."""
    try:
        r = subprocess.run(["shutdown", "/a"], capture_output=True, text=True, creationflags=OHNE_KONSOLE)
        return None if r.returncode == 0 else (r.stderr or r.stdout or f"Rückgabewert {r.returncode}").strip()
    except OSError as e:
        return str(e)


def sicherungs_hinweis_start(sicherung_an, sicherung_ordner):
    """Absatz zur Sicherung für die Rückfrage vor einem schreibenden Lauf: (Text, ohne_sicherung).
    Ohne Sicherung muss klar sein, dass sich NICHTS wiederherstellen lässt (Schritt 52, Wunsch des Nutzers)."""
    if not sicherung_an:
        return ("ACHTUNG – SICHERUNG IST AUS!\n"
                "Die Fotos werden direkt verändert. Ein Wiederherstellen ist danach NICHT möglich – weder einzelne "
                "Fotos noch der ganze Lauf.\n"
                "Zum Einschalten: Reiter „Sicherungen“ → „Originale vor dem Ändern sichern“.", True)
    if not sicherung_ordner:
        return ("SICHERUNG IST AN (als Kopie neben jedem Foto)\n"
                "Gesichert wird als „*_original“ neben jedem Foto. Einzelne Fotos lassen sich im Reiter „Sicherungen“ "
                "(Ansicht „Einzelne Fotos“) zurücksetzen; ein ganzer Lauf lässt sich so nicht zurücknehmen. "
                "Empfehlung: einen Sicherungsordner angeben.", False)
    return (f"SICHERUNG IST AN\n"
            f"Der Stand jedes Fotos vor der Änderung wird gesichert in:\n"
            f"{os.path.join(sicherung_ordner, 'Laeufe')}\n"
            f"Der ganze Lauf lässt sich danach im Reiter „Sicherungen“ rückgängig machen (Fotos und KI-Protokoll).",
            False)


def zusammenfassung_lauf(info, modus, sicherung_an, dauer="", gestoppt=False):
    """Text der Meldung am Ende eines Tagging-Laufs (muss mit OK bestätigt werden): (Titelzeile + Text, warnen).
    info: aus der Ausgabe gesammelt - ergebnis ('Ergebnis: …'), ansehen (Anzahl), gesichert (Anzahl Fotos),
    abbruch (Zeile), csv (Pfad). modus: 'normal', 'vergleich' oder 'analyse'."""
    teile = [f"Lauf beendet{' nach ' + dauer if dauer else ''}{' (gestoppt)' if gestoppt else ''}."]
    ergebnis = (info.get("ergebnis") or "").replace("Ergebnis:", "").strip()
    teile.append("Ergebnis: " + (ergebnis or "keine Fotos bearbeitet"))
    zahlen = [(art.strip(), ft_zahlen.lies_zahl(n)) for art, n in re.findall(r"([^,:]+):\s*(\d[\d.]*)", ergebnis)]
    fehler = sum(n for art, n in zahlen if art.startswith("Fehler"))
    geaendert = sum(n for art, n in zahlen if art == "Aktualisiert")
    warnen = bool(fehler or info.get("abbruch"))
    if info.get("abbruch"):
        teile.append(info["abbruch"].strip())
    if info.get("ansehen"):
        teile.append(f"Bitte ansehen: {ft_zahlen.zahl(info['ansehen'])} Foto(s) – die Liste mit Grund steht am Ende der Ausgabe.")
    if modus == "analyse":
        teile.append("Nur analysiert – es wurden keine Fotos verändert.")
    elif modus == "vergleich":
        teile.append("Vergleichsmodus – es wurden keine Fotos verändert. Ergebnisse: „Bericht öffnen“ und "
                     "„Vergleich öffnen“.")
    elif not geaendert and not info.get("gesichert"):
        teile.append("Es wurde kein Foto verändert.")
    elif info.get("gesichert"):
        teile.append(f"Sicherung: {ft_zahlen.zahl(info['gesichert'])} Foto(s) gesichert. Der Lauf lässt sich im Reiter „Sicherungen“ "
                     f"rückgängig machen.")
    elif not sicherung_an:
        warnen = True
        teile.append(f"Sicherung war AUS – die Änderungen an {ft_zahlen.zahl(geaendert)} Foto(s) lassen sich NICHT rückgängig machen.")
    else:
        teile.append("Sicherung: als „*_original“ neben den Fotos – einzelne Fotos lassen sich im Reiter "
                     "„Sicherungen“ (Ansicht „Einzelne Fotos“) zurücksetzen.")
    if info.get("csv"):
        teile.append("CSV-Bericht: " + os.path.basename(info["csv"]))
    return "\n\n".join(teile), warnen


def laeufe_text(n, dativ=False):
    """'1 Lauf' / '3 Läufe' (Dativ: '3 Läufen') statt 'Lauf/Läufe'."""
    t = ft_zahlen.zahl(n)
    return f"{t} Lauf" if n == 1 else f"{t} Läufen" if dativ else f"{t} Läufe"


def fotos_text_fuer_laeufe(laeufe):
    """'6 Foto(s) (9 Sicherungen)': Haben mehrere Läufe dieselben Fotos geändert, zählt jedes Foto nur einmal -
    die Summe der Sicherungen steht in Klammern. Ohne Überschneidung nur '9 Foto(s)'."""
    sicherungen = sum(l["anzahl"] for l in laeufe)
    verschieden = len({os.path.normcase(os.path.abspath(b["original"])) for l in laeufe for b in l.get("bilder", [])
                       if b.get("original")}) or sicherungen
    if verschieden < sicherungen:
        return f"{ft_zahlen.zahl(verschieden)} Foto(s) ({ft_zahlen.zahl(sicherungen)} Sicherungen)"
    return f"{ft_zahlen.zahl(sicherungen)} Foto(s)"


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
        daten = json.loads(antwort.read().decode("utf-8"))
    return daten.get("tag_name") or daten.get("name") or "", daten.get("html_url") or ft.PROJEKT_URL + "/releases"


def update_meldung(installiert, online):
    """(neuer, Text) für das Ergebnis der Update-Prüfung."""
    i, o = versions_tupel(installiert), versions_tupel(online)
    if o and i and o > i:
        return True, (f"Eine neuere Version ist verfügbar: V{'.'.join(f'{x:02d}' for x in o)}\n"
                      f"Installiert: V{installiert}\n\nRelease-Seite auf GitHub öffnen?")
    if o and i:
        return False, f"Die installierte Version V{installiert} ist aktuell."
    return False, f"Die Version auf GitHub ({online or 'unbekannt'}) konnte nicht verglichen werden."


# ----------------------------------------------------------------------------------------------------------------
# Lauf im Hintergrund
# ----------------------------------------------------------------------------------------------------------------
class QueueSchreiber:
    """Leitet print-Ausgaben zeilenweise in eine Queue (Anzeige im Fenster)."""
    def __init__(self, q):
        self.q, self.puffer = q, ""

    def write(self, text):
        self.puffer += str(text)
        while "\n" in self.puffer:
            zeile, self.puffer = self.puffer.split("\n", 1)
            self.q.put(("zeile", zeile))
        return len(str(text))

    def flush(self):
        if self.puffer:
            self.q.put(("zeile", self.puffer))
            self.puffer = ""


class Lauf:
    def __init__(self):
        self.q = queue.Queue()
        self.thread = None
        self.stopp_gewuenscht = False

    def laeuft(self):
        return self.thread is not None and self.thread.is_alive()

    def starte(self, ziel=None):
        """ziel = auszuführende Funktion (Standard: Tagging-Lauf). Ausgaben landen immer im Fenster."""
        self.stopp_gewuenscht = False
        self.ziel = ziel or ft.main
        self.thread = threading.Thread(target=self._arbeite, daemon=True)
        self.thread.start()

    def stoppe(self):
        """Stopp nach dem aktuellen Bild. main() setzt das Signal beim Start zurück - deshalb wird es bei jedem
        Abholen der Ausgabe erneut gesetzt (siehe halte_stopp_aufrecht)."""
        self.stopp_gewuenscht = True
        ft.ABBRUCH_ANGEFORDERT = True

    def halte_stopp_aufrecht(self):
        if self.stopp_gewuenscht and self.laeuft():
            ft.ABBRUCH_ANGEFORDERT = True

    def _arbeite(self):
        alt_out, alt_err = sys.stdout, sys.stderr
        schreiber = QueueSchreiber(self.q)
        sys.stdout = sys.stderr = schreiber
        try:
            getattr(self, "ziel", ft.main)()
        except FileNotFoundError as e:
            print(f"[Abbruch] Programm oder Datei nicht gefunden: {e}\n"
                  f"          Ist ExifTool installiert? Im Reiter 'KI-Einstellungen' den ExifTool-Ordner angeben.")
        except Exception:
            traceback.print_exc()
        finally:
            schreiber.flush()
            sys.stdout, sys.stderr = alt_out, alt_err
            self.q.put(("ende", None))


def lese_fortschritt(zeile):
    """(nummer, gesamt) aus '[12/1.340] ...', (None, gesamt) aus der Bestandsaufnahme, sonst None.
    Zahlen mit oder ohne Tausenderpunkt (seit Schritt 66 mit)."""
    m = re.match(r"\[(\d[\d.]*)/(\d[\d.]*)\]", zeile)
    if m:
        return ft_zahlen.lies_zahl(m.group(1)), ft_zahlen.lies_zahl(m.group(2))
    m = re.match(r"Bestandsaufnahme: (\d[\d.]*) Bilder", zeile)
    if m:
        return None, ft_zahlen.lies_zahl(m.group(1))
    return None


def zeit_text(sekunden):
    sekunden = int(sekunden)
    if sekunden < 90:
        return f"{sekunden} s"
    if sekunden < 5400:
        return f"{round(sekunden / 60)} min"
    return f"{sekunden // 3600} h {round(sekunden % 3600 / 60)} min"


def dauer_je_bild_text(sekunden):
    """Durchschnittliche Dauer je Bild für die Fortschrittszeile: unter 10 s mit einer Nachkommastelle (4,2 s)."""
    if sekunden < 10:
        return f"{sekunden:.1f} s".replace(".", ",")
    return zeit_text(sekunden)


def farbe_fuer(zeile):
    if re.search(r"Fehler|\[Abbruch\]|Traceback|Error", zeile):
        return "fehler"
    if re.search(r"Warnung|Hinweis|Übersprungen|abgeschaltet", zeile):
        return "warnung"
    if "[Fertig]" in zeile or "[Vergleich]" in zeile or zeile.startswith("Ergebnis:"):
        return "ok"
    if "[Unverändert]" in zeile:
        return "info"
    if "[Wiederhergestellt]" in zeile:
        return "ok"
    return None


def umbenennen_zusammenfassung(zeile):
    """Abschlusszeile des Reiters "Dateinamen" farbig aufteilen, statt sie wegen des Worts "Fehler" ganz rot zu
    zeigen. Liefert Zeilen aus (Text, Farbe)-Stücken - oder None, wenn es nicht diese Zeile ist."""
    m = re.match(r"\s*(Umbenannt|Wiederhergestellt|Gelöscht): (\d[\d.]*) \| Fehler: (\d[\d.]*)(.*)$", zeile)
    if not m:
        return None
    wort, anzahl, fehler, rest = m.group(1), m.group(2), ft_zahlen.lies_zahl(m.group(3)), m.group(4)
    vorgang, verb = {"Umbenannt": ("Umbenennen", "umbenannt"),
                     "Wiederhergestellt": ("Wiederherstellen", "wiederhergestellt"),
                     "Gelöscht": ("Löschen", "gelöscht")}[wort]
    if fehler == 0:
        hinweis = [(f"{vorgang} ohne Fehler abgeschlossen.", "ok")]
    else:
        hinweis = [(f"{vorgang} abgeschlossen - {ft_zahlen.zahl(fehler)} Datei(en) konnten nicht {verb} werden "
                    f"(Gründe stehen oben).", "fehler")]
    zahlen = [(f"{wort}: {anzahl}", "ok"), (" | ", None), (f"Fehler: {ft_zahlen.zahl(fehler)}", "fehler")]
    if rest.strip():
        zahlen += [(" | ", None), (rest.strip(" |"), "blau")]
    return [hinweis, zahlen]


# ----------------------------------------------------------------------------------------------------------------
# Fenster
# ----------------------------------------------------------------------------------------------------------------
class Hinweis:
    """Kleines Hilfefenster beim Überfahren mit der Maus."""
    def __init__(self, widget, text):
        self.widget, self.text, self.fenster = widget, text, None
        if text:
            widget.bind("<Enter>", self.zeige)
            widget.bind("<Leave>", self.verstecke)

    def zeige(self, _=None):
        if self.fenster:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.fenster = tk.Toplevel(self.widget)
        self.fenster.wm_overrideredirect(True)
        self.fenster.wm_geometry(f"+{x}+{y}")
        tk.Label(self.fenster, text=self.text, justify="left", wraplength=440, background="#ffffe0",
                 relief="solid", borderwidth=1, padx=6, pady=4).pack()

    def verstecke(self, _=None):
        if self.fenster:
            self.fenster.destroy()
            self.fenster = None


REITER_FARBE, REITER_HELL, REITER_AKTIV_MAUS = "#1E4E8C", "#DCE5F2", "#C4D4EC"
FENSTER_BREITE = 1200                    # Startbreite (wird auf kleinen Bildschirmen begrenzt)
TEILER_MIN_OBEN = 60                     # Schritt 58: Reiterleiste bleibt beim Ziehen sichtbar
TEILER_MIN_UNTEN = 200                   # Startleiste, Statuszeile, Fortschritt und einige Zeilen Ausgabe
EINKLAPPEN_TEXT = {True: "▲ Einstellungen ausblenden", False: "▼ Einstellungen einblenden"}
REITER_SCHRIFT = ("Segoe UI", 9)         # wie die übrige Oberfläche (vorher 10 - nahm unnötig Breite weg)
REITER_ABSTAND = (12, 5)                 # Innenabstand der Reiter (waagrecht, senkrecht)
LAUF_STATUS_UNVOLLSTAENDIG = "unvollständig (abgebrochen?) - rückgängig möglich"
MARKIEREN_TEXT, AUFHEBEN_TEXT = "Alle markieren", "Auswahl aufheben"   # ein Knopf, Text wechselt


def richte_reiter_stil_ein():
    """Gut erkennbare Reiter: aktiver Reiter dunkel mit weißer, fetter Schrift, die anderen hell abgesetzt.
    Das Windows-Standardthema ignoriert Hintergrundfarben bei Reitern - daher ein eigenes Reiter-Element."""
    st = ttk.Style()
    try:
        st.element_create("Reiter.tab", "from", "default")
    except tk.TclError:                # schon vorhanden (zweites Fenster im selben Programm)
        pass
    st.layout("Reiter.TNotebook.Tab", [("Reiter.tab", {"sticky": "nswe", "children": [
        ("Notebook.padding", {"side": "top", "sticky": "nswe", "children": [
            ("Notebook.label", {"side": "top", "sticky": ""})]})]})])
    st.configure("Reiter.TNotebook.Tab", padding=REITER_ABSTAND, font=REITER_SCHRIFT, background=REITER_HELL,
                 foreground="#1A3358", borderwidth=1)
    st.map("Reiter.TNotebook.Tab", background=[("selected", REITER_FARBE), ("active", REITER_AKTIV_MAUS)],
           foreground=[("selected", "white")], font=[("selected", REITER_SCHRIFT + ("bold",))])


def richte_gruppen_stil_ein():
    """Beschriftete Rahmen der Reiter: Überschrift blau und fett (vom Nutzer im Prototyp abgenommen)."""
    st = ttk.Style()
    st.configure("Gruppe.TLabelframe.Label", font=REITER_SCHRIFT + ("bold",), foreground=REITER_FARBE)
    st.configure("Gruppe.TLabelframe", padding=(10, 4, 10, 8))


STATUSZEILE = (("gesamt", "Bilder gesamt:"), ("offen", "Offen:"), ("getaggt", "Bereits getaggt (inkl. digiKam):"),
               ("modell", "Modell:"))


START_BLAU, START_BLAU_MAUS = REITER_FARBE, "#2A62AA"   # blau statt grün - Grün wirkte zu einladend
STOPP_ROT, STOPP_ROT_MAUS = "#C62828", "#D32F2F"
KNOPF_GESPERRT, KNOPF_GESPERRT_TEXT = "#E2E2E2", "#9A9A9A"


def richte_lauf_knoepfe_ein():
    """Start blau, Stoppen rot - aber nur, solange der Knopf bedienbar ist. Gesperrt ist er grau. Da immer genau
    einer der beiden gesperrt ist, ist immer nur EINE Farbe zu sehen. Eigenes Knopf-Element, weil das
    Windows-Standardthema Hintergrundfarben bei Knöpfen ignoriert."""
    st = ttk.Style()
    try:
        st.element_create("Farbknopf.border", "from", "default")
    except tk.TclError:                # schon vorhanden (zweites Fenster im selben Programm)
        pass
    for stil, farbe, maus in (("Start.TButton", START_BLAU, START_BLAU_MAUS),
                              ("Stopp.TButton", STOPP_ROT, STOPP_ROT_MAUS)):
        st.layout(stil, [("Farbknopf.border", {"sticky": "nswe", "border": "1", "children": [
            ("Button.focus", {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [
                    ("Button.label", {"sticky": "nswe"})]})]})]})])
        st.configure(stil, font=("Segoe UI", 10, "bold"), padding=(18, 5), anchor="center", relief="flat",
                     borderwidth=1, background=farbe, foreground="white")
        st.map(stil, background=[("disabled", KNOPF_GESPERRT), ("active", maus)],
               foreground=[("disabled", KNOPF_GESPERRT_TEXT)], relief=[("pressed", "sunken")])


class App:
    def __init__(self, root, einstellungs_pfad=None):
        self.root = root
        self.einstellungs_pfad = einstellungs_pfad
        self.lauf = Lauf()
        self.vars = {}
        self.start_zeit = self.erstes_bild_zeit = None
        self.schliessen_nach_ende = False
        werte = lade_einstellungen(einstellungs_pfad)

        root.title(TITEL)
        root.geometry(f"{FENSTER_BREITE}x840")
        root.minsize(900, 640)              # vorläufig - passe_fenstergroesse misst die echte Mindestbreite
        root.protocol("WM_DELETE_WINDOW", self.beim_schliessen)
        richte_reiter_stil_ein()
        richte_lauf_knoepfe_ein()

        haupt = ttk.Frame(root, padding=10)
        haupt.pack(fill="both", expand=True)
        haupt.columnconfigure(0, weight=1)
        haupt.rowconfigure(1, weight=1)                  # Reiter + Ausgabe (mit verschiebbarem Trenner)

        # --- oben: Ordner, Modell, Status ---
        # Rahmen ohne Überschrift (war "Was soll bearbeitet werden?"); ein LabelFrame ließe oben eine leere Lücke
        oben = ttk.Frame(haupt, padding=8, relief="groove", borderwidth=2)
        self.kopf_rahmen = oben
        oben.grid(row=0, column=0, sticky="ew")
        oben.columnconfigure(1, weight=1)
        self.pfad_zeile(oben, 0, "BILD_ORDNER", werte)
        ttk.Label(oben, text=BESCHRIFTUNG["MODELL"]).grid(row=1, column=0, sticky="w", pady=3)
        self.vars["MODELL"] = tk.StringVar(value=werte["MODELL"])
        self.modell_box = ttk.Combobox(oben, textvariable=self.vars["MODELL"])
        self.modell_box.grid(row=1, column=1, sticky="ew", padx=6)
        Hinweis(self.modell_box, next(f[3] for f in FELDER if f[0] == "MODELL"))
        ttk.Button(oben, text="Prüfen / Modelle laden", command=self.pruefe_programme).grid(row=1, column=2, sticky="ew")
        status = ttk.Frame(oben)
        status.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0), padx=(0, 6))
        # Gilt für ALLE Reiter - deshalb hier oben und nicht in einem Reiter
        einst = ttk.Button(oben, text="Einstellungen  ▾")
        self.einstellungs_menue = tk.Menu(einst, tearoff=False)
        einst.configure(command=lambda: self.einstellungs_menue.tk_popup(
            einst.winfo_rootx(), einst.winfo_rooty() + einst.winfo_height()))
        self.einstellungs_menue.add_command(label="Einstellungen sichern …", command=self.einstellungen_sichern)
        self.einstellungs_menue.add_command(label="Einstellungen laden …", command=self.einstellungen_laden)
        self.einstellungs_menue.add_command(label="Automatische Sicherungen öffnen",
                                            command=self.auto_sicherungen_oeffnen)
        self.einstellungs_menue.add_command(label="Bibliotheken öffnen", command=self.bibliotheken_oeffnen)
        self.einstellungs_menue.add_separator()
        self.einstellungs_menue.add_command(label="Alle Einstellungen zurücksetzen …", command=self.standardwerte)
        einst.grid(row=2, column=2, sticky="ew", pady=(6, 0))
        Hinweis(einst, "Persönliche Einstellungen (auch eigene Synonyme, unerwünschte Tags, KI-Regeln) in eine "
                       "Datei sichern, aus einer Datei laden oder alles zurücksetzen. Vor dem Zurücksetzen wird "
                       "automatisch gesichert.")
        self.lm_status = ttk.Label(status, text="LM Studio: wird geprüft ...")
        self.lm_status.pack(side="left")
        ttk.Label(status, text="   |   ").pack(side="left")
        self.et_status = ttk.Label(status, text="ExifTool: wird geprüft ...")
        self.et_status.pack(side="left")
        # Doku-Links rechts in der Statuszeile (öffnen das PDF neben der EXE, sonst die Fassung auf GitHub)
        self.doku_links = {}
        link_schrift = tkfont.nametofont("TkDefaultFont").copy()
        link_schrift.configure(underline=True)
        link_grund = ttk.Style().lookup("TFrame", "background")
        auf_github = " (fehlt sie neben dem Programm: im Browser auf GitHub)" if getattr(ft, "PROJEKT_URL", "") else ""
        links = [(titel, lambda e, p=praefix: oeffne_dokument(p), f"{titel} als PDF öffnen{auf_github}")
                 for titel, praefix in DOKUMENTE.items()]
        if getattr(ft, "PROJEKT_URL", ""):
            links.append(("Nach Updates suchen", lambda e: self.nach_updates_suchen(),
                          "Fragt bei GitHub nach, ob es eine neuere Version gibt (nur beim Klick, sonst nie). "
                          "Übertragen wird dabei nur die Programmkennung, keine Fotos und keine Einstellungen."))
        for i, (titel, aktion, hinweis) in enumerate(reversed(links)):
            if i:
                ttk.Label(status, text="   ").pack(side="right")
            link = tk.Label(status, text=titel, fg=REITER_FARBE, cursor="hand2", font=link_schrift,
                            **({"bg": link_grund} if link_grund else {}))
            link.pack(side="right")
            link.bind("<Button-1>", aktion)
            link.aktion = aktion                  # für Tests (Klicks erreichen ein verstecktes Fenster nicht)
            Hinweis(link, hinweis)
            self.doku_links[titel] = link

        # --- Reiter nach Arbeitsablauf (Schritt 51; Vorlage: Prototyp ui_prototyp.py, vom Nutzer abgenommen) ---
        # Je Reiter beschriftete Rahmen; die Felder kommen weiter aus FELDER (Schlüssel, Beschriftung, Hinweis).
        richte_gruppen_stil_ein()
        # Schritt 58: Reiter oben und Ausgabe unten mit verschiebbarem Trenner. Der obere Teil ist so hoch wie der
        # gewählte Reiter (keine leere Fläche mehr unter kurzen Reitern); beim Lauf wird er eingeklappt.
        grund = ttk.Style().lookup("TFrame", "background") or "SystemButtonFace"
        self.teiler = tk.PanedWindow(haupt, orient="vertical", sashwidth=8, sashrelief="raised", bd=0,
                                     opaqueresize=True, bg=grund, sashcursor="sb_v_double_arrow")
        # KEIN cursor= hier: Tk vererbt ihn an alle Elemente darin (Doppelpfeil überall). Der Doppelpfeil gehört
        # nur auf den Trenner selbst (sashcursor).
        self.teiler.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        self.oben_teil = ttk.Frame(self.teiler)
        self.unten_teil = unten = ttk.Frame(self.teiler)
        unten.columnconfigure(0, weight=1)
        unten.rowconfigure(3, weight=1)
        self.teiler.add(self.oben_teil, minsize=TEILER_MIN_OBEN, stretch="never")
        self.teiler.add(unten, minsize=TEILER_MIN_UNTEN, stretch="always")
        self.teiler_merk = {}                            # vom Nutzer gezogene Trennerhöhe je Reiter (diese Sitzung)
        self.automatisch_eingeklappt = False
        self.teiler.bind("<ButtonRelease-1>", self._teiler_gezogen, add="+")
        self.teiler.bind("<ButtonRelease-1>", self._zeiger_zuruecksetzen, add="+")
        # Bewegt sich die Maus über irgendeinem anderen Element, darf der Doppelpfeil nicht mehr gesetzt sein
        self.root.bind_all("<Motion>", self._zeiger_pruefen, add="+")
        reiter = ttk.Notebook(self.oben_teil, style="Reiter.TNotebook")
        reiter.pack(fill="both", expand=True)
        self.reiter = reiter
        seiten = {}
        for name in REITER:
            seite = ttk.Frame(reiter, padding=6)
            seite.columnconfigure(0, weight=1)
            seite.columnconfigure(1, weight=1)
            reiter.add(seite, text=name)
            seiten[name] = seite
        self.bibliothek_infos = []
        self.baue_reiter_fotos_taggen(seiten["Fotos taggen"], werte)
        self.baue_reiter_metadaten(seiten["Metadaten schreiben"], werte)
        self.baue_reiter_schlagwoerter(seiten["Schlagwörter"], werte)
        self.baue_reiter_ki(seiten["KI-Einstellungen"], werte)
        self.baue_reiter_sicherungen(seiten["Sicherungen"], werte)
        dateinamen = self.gruppe(seiten["Ordner bereinigen"], "Dateinamen bereinigen", 0, "voll")
        self.baue_dateinamen_reiter(dateinamen)
        self.baue_berichte_rahmen(self.gruppe(seiten["Ordner bereinigen"], "Alte Berichte aufräumen", 1, "voll"))
        self.backup_seite = seiten["Sicherungen"]
        self.seiten = seiten
        reiter.bind("<<NotebookTabChanged>>", lambda e: self._reiter_gewechselt(reiter))

        # --- Startleiste: nur unter den vier Einstellungs-Reitern (in "Sicherungen" und "Ordner bereinigen"
        #     wäre "Start" missverständlich) ---
        self.start_leiste = knoepfe = ttk.Frame(unten)
        self.start_knopf = ttk.Button(knoepfe, text="Start", style="Start.TButton", command=self.starten)
        self.start_knopf.pack(side="left")
        self.stopp_knopf = ttk.Button(knoepfe, text="Stoppen", style="Stopp.TButton", command=self.stoppen,
                                      state="disabled")
        self.stopp_knopf.pack(side="left", padx=6)
        Hinweis(self.stopp_knopf, "Stoppt nach dem aktuellen Bild. Protokoll und CSV werden gespeichert.")
        self.einklapp_knopf = ttk.Button(knoepfe, text=EINKLAPPEN_TEXT[True], command=self.einstellungen_umschalten)
        self.einklapp_knopf.pack(side="left", padx=(12, 0))
        Hinweis(self.einklapp_knopf, "Reiter ein- oder ausblenden - ausgeblendet hat die Ausgabe die ganze Höhe. "
                                     "Beim Start eines Laufs werden die Reiter automatisch ausgeblendet und danach "
                                     "wieder eingeblendet. Die Grenze zwischen Reitern und Ausgabe lässt sich auch "
                                     "mit der Maus verschieben.")
        ttk.Button(knoepfe, text="Vergleich öffnen", command=self.vergleich_oeffnen).pack(side="right")
        ttk.Button(knoepfe, text="Bericht öffnen", command=self.bericht_oeffnen).pack(side="right", padx=6)
        ttk.Button(knoepfe, text="Ordner öffnen", command=self.ordner_oeffnen).pack(side="right")
        self._startleiste_zeigen()

        # --- Feste Statuszeile über der Ausgabe (Werte aus "Bestandsaufnahme: ..." und "Modell: ...") ---
        zeile = ttk.Frame(unten, padding=(6, 3), relief="groove", borderwidth=1)
        zeile.grid(row=1, column=0, sticky="ew", pady=(8, 4))
        self.status_werte = {}
        fett = tkfont.nametofont("TkDefaultFont").copy()
        fett.configure(weight="bold")
        for i, (schluessel, text) in enumerate(STATUSZEILE):
            if i:
                ttk.Label(zeile, text="   |   ").pack(side="left")
            ttk.Label(zeile, text=text).pack(side="left")
            self.status_werte[schluessel] = ttk.Label(zeile, text=" -", font=fett)
            self.status_werte[schluessel].pack(side="left")
        self.status_werte["modell"].configure(text=" " + (werte.get("MODELL") or "-"))

        # --- Fortschritt und Ausgabe: gemeinsam für alle Reiter (Tagging-Lauf und Dateinamen) ---
        fortschritt = ttk.Frame(unten)
        fortschritt.grid(row=2, column=0, sticky="ew", pady=(0, 4))
        fortschritt.columnconfigure(0, weight=1)
        self.balken = ttk.Progressbar(fortschritt, mode="determinate")
        self.balken.grid(row=0, column=0, sticky="ew")
        self.fortschritt_text = ttk.Label(fortschritt, text="Bereit.")
        self.fortschritt_text.grid(row=1, column=0, sticky="w")

        # --- Ausgabe ---
        ausgabe = ttk.Frame(unten)
        ausgabe.grid(row=3, column=0, sticky="nsew")
        ausgabe.columnconfigure(0, weight=1)
        ausgabe.rowconfigure(0, weight=1)
        # Lange Zeilen umbrechen (vorher waren Tags und Ort nur per Querscrollen lesbar). Folgezeilen rücken bis hinter
        # die Bildnummer ein, damit jedes Foto als eigener Block erkennbar bleibt.
        log_schrift = tkfont.Font(family="Consolas", size=9)
        self.log = tk.Text(ausgabe, wrap="word", font=log_schrift, state="disabled", height=12,
                           spacing3=2)
        self.log.grid(row=0, column=0, sticky="nsew")
        sy = ttk.Scrollbar(ausgabe, orient="vertical", command=self.log.yview)
        sy.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=sy.set)
        self.log.tag_configure("umbruch", lmargin2=log_schrift.measure("[10000/10000] "))
        self.log.tag_raise("umbruch")
        for tag, farbe in (("fehler", "#b00020"), ("warnung", "#a15c00"), ("ok", "#1b6e20"), ("info", "#555555"),
                            ("blau", "#1E4E8C")):
            self.log.tag_configure(tag, foreground=farbe)

        self.passe_fenstergroesse(haupt)
        self.root.after_idle(self._teiler_anpassen)
        self.root.after(200, self.pruefe_programme)
        self.root.after(100, self.lese_queue)

    # ---------- Aufbau der Reiter (Schritt 51) ----------
    def gruppe(self, seite, titel, zeile, spalte):
        """Beschrifteter Rahmen. spalte: 0 (links), 1 (rechts) oder "voll" (ganze Breite)."""
        g = ttk.LabelFrame(seite, text=titel, style="Gruppe.TLabelframe")
        if spalte == "voll":
            g.grid(row=zeile, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        else:
            g.grid(row=zeile, column=spalte, sticky="nsew", padx=4, pady=4)
        g.columnconfigure(1, weight=1)
        return g

    def feld(self, eltern, k, zeile, werte, spalte=0, breite=None, beschriftung=None):
        """Ein Feld aus FELDER. spalte = Gruppe aus drei Rasterspalten (Beschriftung, Eingabe, Knopf); zweispaltige
        Rahmen nutzen spalte 0 und 1."""
        _, typ, text, hilfe, _ = next(f for f in FELDER if f[0] == k)
        text, c = beschriftung or text, 3 * spalte
        if typ == "bool":
            self.vars[k] = tk.BooleanVar(value=werte[k])
            w = ttk.Checkbutton(eltern, text=text, variable=self.vars[k])
            w.grid(row=zeile, column=c, columnspan=3, sticky="w", pady=1)
        elif typ == "pfad":
            self.pfad_zeile(eltern, zeile, k, werte, text, hilfe, spalte=c)
            return
        elif typ in ("liste", "menge", "synonyme", "zeilen"):
            ttk.Label(eltern, text=text).grid(row=zeile, column=c, sticky="nw", pady=3)
            w = tk.Text(eltern, height=3 if typ in ("synonyme", "zeilen") else 2, wrap="word", font=("Segoe UI", 9))
            w.insert("1.0", werte[k])
            w.grid(row=zeile, column=c + 1, columnspan=2, sticky="ew", padx=(6, 0), pady=3)
            self.vars[k] = w
        else:
            ttk.Label(eltern, text=text).grid(row=zeile, column=c, sticky="w", pady=2)
            self.vars[k] = tk.StringVar(value=werte[k])
            w = ttk.Entry(eltern, textvariable=self.vars[k], width=breite or 8)
            w.grid(row=zeile, column=c + 1, sticky="w", padx=(6, 14), pady=2)
        Hinweis(w, hilfe)

    def kurzfeld(self, leiste, k, werte, text=None, breite=6):
        """Beschriftung + Eingabe nebeneinander in einer Zeile (pack), z. B. 'Mindestzahl: [3]'."""
        _, typ, beschriftung, hilfe, _ = next(f for f in FELDER if f[0] == k)
        if typ == "bool":
            self.vars[k] = tk.BooleanVar(value=werte[k])
            w = ttk.Checkbutton(leiste, text=text or beschriftung, variable=self.vars[k])
            w.pack(side="left")
        else:
            if text:
                ttk.Label(leiste, text=text).pack(side="left")
            self.vars[k] = tk.StringVar(value=werte[k])
            w = ttk.Entry(leiste, textvariable=self.vars[k], width=breite)
            w.pack(side="left", padx=(4, 14))
        Hinweis(w, hilfe)
        return w

    def baue_reiter_fotos_taggen(self, seite, werte):
        # Modus als Auswahlknöpfe statt der zwei Häkchen NUR_VERGLEICHEN / NUR_ANALYSIEREN (Schlüssel bleiben)
        g = self.gruppe(seite, "Modus & Umfang", 0, 0)
        analyse = self.vars["NUR_ANALYSIEREN"] = tk.BooleanVar(value=werte["NUR_ANALYSIEREN"])
        vergleich = self.vars["NUR_VERGLEICHEN"] = tk.BooleanVar(value=werte["NUR_VERGLEICHEN"])
        self.modus = tk.StringVar()

        def modus_aus_schaltern(*_):
            self.modus.set("analyse" if analyse.get() else "vergleich" if vergleich.get() else "normal")

        def schalter_aus_modus():
            m = self.modus.get()          # vorher merken - das erste set() löst die Rückmeldung an self.modus aus
            analyse.set(m == "analyse")
            vergleich.set(m == "vergleich")
        analyse.trace_add("write", modus_aus_schaltern)
        vergleich.trace_add("write", modus_aus_schaltern)
        modus_aus_schaltern()
        hilfe = {f[0]: f[3] for f in FELDER}
        for z, (wert, text, h) in enumerate((
                ("normal", "Normaler Durchlauf (KI analysiert und schreibt Metadaten)",
                 "Die KI analysiert die Fotos, Tags und Beschreibung werden geschrieben (mit Sicherung)."),
                ("vergleich", BESCHRIFTUNG["NUR_VERGLEICHEN"], hilfe["NUR_VERGLEICHEN"]),
                ("analyse", BESCHRIFTUNG["NUR_ANALYSIEREN"], hilfe["NUR_ANALYSIEREN"]))):
            r = ttk.Radiobutton(g, text=text, value=wert, variable=self.modus, command=schalter_aus_modus)
            r.grid(row=z * 2, column=0, columnspan=3, sticky="w", pady=1)
            Hinweis(r, h)
            if wert == "vergleich":
                zz = ttk.Frame(g)
                zz.grid(row=z * 2 + 1, column=0, columnspan=3, sticky="w", padx=(22, 0))
                self.kurzfeld(zz, "VERGLEICH_NAME", werte, "Bezeichnung (optional)", breite=28)
        pz = ttk.Frame(g)
        pz.grid(row=6, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.kurzfeld(pz, "PROBELAUF_AKTIV", werte, "Probelauf: nach")
        w = self.kurzfeld(pz, "PROBELAUF_ANZAHL", werte, breite=5)
        w.pack_configure(padx=4)
        ttk.Label(pz, text="verarbeiteten Bildern stoppen").pack(side="left")
        # Nicht gespeichert und nach jedem Lauf wieder aus - sonst fährt der Rechner Tage später unerwartet herunter
        self.herunterfahren = tk.BooleanVar(value=False)
        h = ttk.Checkbutton(g, text="Am Ende den Rechner herunterfahren", variable=self.herunterfahren)
        h.grid(row=7, column=0, columnspan=3, sticky="w", pady=(2, 0))
        Hinweis(h, f"Nur für den nächsten Lauf (wird nicht gespeichert). Heruntergefahren wird nur nach einem normal "
                   f"beendeten Lauf - nicht, wenn Sie selbst 'Stoppen' drücken - mit {HERUNTERFAHREN_SEKUNDEN // 60} "
                   f"Minuten Vorwarnung und Knopf 'Herunterfahren abbrechen'. Ergebnis und CSV-Bericht sind gespeichert.")

        g = self.gruppe(seite, "Welche Bilder überspringen?", 0, 1)
        for z, k in enumerate(("GLEICHES_MODELL_UEBERSPRINGEN", "BEREITS_GETAGGTE_UEBERSPRINGEN",
                               "EXIFTOOL_MARKER_UEBERSPRINGEN", "PROBLEMBILDER_UEBERSPRINGEN", "UNSCHAERFE_HINWEIS")):
            beschriftung = {"BEREITS_GETAGGTE_UEBERSPRINGEN": "Alle bereits getaggten Bilder überspringen (inkl. digiKam; "
                                                              "Personen allein zählen nicht)",
                            "EXIFTOOL_MARKER_UEBERSPRINGEN": "Alle vom Foto_tagger bearbeiteten Bilder überspringen"}.get(k)
            self.feld(g, k, z, werte, beschriftung=beschriftung)
        uz = ttk.Frame(g)
        uz.grid(row=5, column=0, columnspan=3, sticky="w", padx=(22, 0))
        self.kurzfeld(uz, "UNSCHAERFE_GRENZE", werte, "Grenze für „möglicherweise unscharf“:", breite=6)

        g = self.gruppe(seite, "Ortsdaten (GPS & OpenStreetMap)", 1, "voll")
        self.feld(g, "GPS_ZU_ORT_AUFLOESEN", 0, werte,
                  beschriftung="GPS-Koordinaten in Ortsnamen umwandeln (sendet nur die Koordinaten an OpenStreetMap)")
        ttk.Label(g, text=BESCHRIFTUNG["ORTSNAMEN_VORSILBEN_ENTFERNEN"] + ":").grid(row=1, column=0, sticky="w", pady=2)
        # Ein Eintrag über die volle Breite (Wunsch des Nutzers) - der Wert bleibt eine mit Komma getrennte Liste
        self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"] = tk.StringVar(value=werte["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e = ttk.Entry(g, textvariable=self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(6, 0), pady=2)
        Hinweis(e, hilfe["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        self.feld(g, "GEO_MAX_FEHLER", 2, werte, beschriftung=BESCHRIFTUNG["GEO_MAX_FEHLER"] + ":")

    def baue_reiter_metadaten(self, seite, werte):
        g = self.gruppe(seite, "Vorhandene Metadaten behandeln", 0, 0)
        for z, k in enumerate(("KI_TAGS_ERSETZEN", "KI_BESCHREIBUNG_ERSETZEN", "ALTE_CSV_AUSWERTEN")):
            self.feld(g, k, z, werte)
        g = self.gruppe(seite, "Datei- & Norm-Optionen", 0, 1)
        for z, k in enumerate(("UNVERAENDERTE_NICHT_SCHREIBEN", "DATEIDATUM_ERHALTEN", "IPTC_NORMGERECHT")):
            self.feld(g, k, z, werte, beschriftung="IPTC-Werte normgerecht kürzen (XMP behält den vollen Text)"
                      if k == "IPTC_NORMGERECHT" else None)
        g = self.gruppe(seite, "Berichte", 1, "voll")
        self.feld(g, "CSV_EXPORTIEREN", 0, werte, beschriftung="CSV-Bericht im Bilderordner speichern "
                  "(_Tagging_Auswertung_DATUM.csv, im Vergleichsmodus _Tagging_Vergleich_DATUM.csv)")

    def baue_reiter_schlagwoerter(self, seite, werte):
        g = self.gruppe(seite, "Tag-Anzahl & Kontext", 0, "voll")
        az = ttk.Frame(g)
        az.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 2))
        self.kurzfeld(az, "KI_MIN_TAGS", werte, "Mindestzahl:", breite=5)
        self.kurzfeld(az, "TAG_ANZAHL", werte, "Gewünscht:", breite=7)
        self.kurzfeld(az, "KI_MAX_TAGS", werte, "Höchstzahl:", breite=5)
        kz = ttk.Frame(g)                                  # beide Kontext-Häkchen in einer Zeile (Schritt 60)
        kz.grid(row=1, column=0, columnspan=3, sticky="w")
        self.kurzfeld(kz, "VORHANDENE_TAGS_ALS_KONTEXT", werte)
        ttk.Label(kz, text="     ").pack(side="left")
        self.kurzfeld(kz, "ORDNERNAME_AN_KI", werte, text="Ordnernamen als Hinweis auf Anlass und Ort an die KI geben")
        vz = ttk.Frame(g)
        vz.grid(row=2, column=0, columnspan=3, sticky="w")
        self.kurzfeld(vz, "VORHANDENE_TAGS_ALS_VORLAGE", werte)
        ttk.Label(vz, text="     ").pack(side="left")
        self.kurzfeld(vz, "MAX_VORLAGE_TAGS", werte, "Höchstzahl Vorlage-Tags:", breite=5)
        self.feld(g, "BESTAND_ANGLEICHEN", 3, werte)
        self.feld(g, "OBERBEGRIFFE_WEGLASSEN", 4, werte)

        g = self.gruppe(seite, "Vokabular & eigene Listen", 1, "voll")
        self.feld(g, "HAUPTKATEGORIEN", 0, werte)
        self.feld(g, "UNERWUENSCHTE_TAGS", 1, werte)
        self.feld(g, "TAG_SYNONYME", 2, werte)
        self.baue_bibliotheks_zeile(g, 3, "vokabular")

        g = self.gruppe(seite, "digiKam-Integration", 2, "voll")
        self.feld(g, "DIGIKAM_TAGSLIST_ERGAENZEN", 0, werte)
        dz = ttk.Frame(g)
        dz.grid(row=1, column=0, columnspan=3, sticky="w")
        self.kurzfeld(dz, "DIGIKAM_KI_ELTERNTAG", werte, BESCHRIFTUNG["DIGIKAM_KI_ELTERNTAG"] + ":", breite=16)
        self.kurzfeld(dz, "DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN", werte)

    def baue_reiter_ki(self, seite, werte):
        g = self.gruppe(seite, "Verbindung & Bildvorbereitung", 0, "voll")
        g.columnconfigure(1, weight=0)
        self.feld(g, "LM_STUDIO_URL", 0, werte, breite=32, beschriftung=BESCHRIFTUNG["LM_STUDIO_URL"] + ":")
        self.feld(g, "MAX_BILDSEITE", 0, werte, spalte=1, beschriftung=BESCHRIFTUNG["MAX_BILDSEITE"] + ":")
        self.feld(g, "AUFNAHMEZEIT_AN_KI", 1, werte)
        self.feld(g, "TAGESZEIT_PRUEFEN", 1, werte, spalte=1)

        g = self.gruppe(seite, "Inhaltliche KI-Regeln", 1, "voll")
        self.feld(g, "PROMPT_REGELN", 0, werte)
        self.baue_bibliotheks_zeile(g, 1, "regeln")

        g = self.gruppe(seite, "Modell-Parameter & Technik", 2, "voll")
        g.columnconfigure(1, weight=0)
        for z, (links, rechts) in enumerate((("KI_TEMPERATUR", "MAX_ANTWORT_TOKENS"),
                                             ("KI_TIMEOUT", "KI_MAX_FEHLER_FOLGE"))):
            self.feld(g, links, z, werte, beschriftung=BESCHRIFTUNG[links] + ":")
            self.feld(g, rechts, z, werte, spalte=1, beschriftung=BESCHRIFTUNG[rechts] + ":")
        ez = ttk.Frame(g)
        ez.grid(row=2, column=0, columnspan=6, sticky="ew", pady=(4, 0))
        ez.columnconfigure(1, weight=1)
        self.pfad_zeile(ez, 0, "EXIFTOOL_ORDNER", werte, BESCHRIFTUNG["EXIFTOOL_ORDNER"] + ":")

    def baue_reiter_sicherungen(self, seite, werte):
        seite.rowconfigure(1, weight=1)                 # die Verwaltung nimmt den freien Platz ein
        g = self.gruppe(seite, "Sicherungs-Einstellungen", 0, "voll")
        self.feld(g, "SICHERUNG_ERSTELLEN", 0, werte,
                  beschriftung="Originale vor dem Ändern sichern (je Lauf, samt KI-Protokoll)")
        self.feld(g, "SICHERUNG_ORDNER", 1, werte, beschriftung=BESCHRIFTUNG["SICHERUNG_ORDNER"] + ":")
        g = self.gruppe(seite, "Gesicherte Läufe & einzelne Fotos verwalten", 1, "voll")
        self.baue_backup_reiter(g)

    def _startleiste_zeigen(self):
        """Start/Stopp und Ordner/Bericht/Vergleich nur unter den vier Einstellungs-Reitern zeigen."""
        try:
            name = self.reiter.tab(self.reiter.select(), "text")
        except tk.TclError:
            name = REITER[0]
        if name in MIT_STARTLEISTE:
            self.start_leiste.grid(row=0, column=0, sticky="ew", pady=(6, 0))
        else:
            self.start_leiste.grid_remove()

    # ---------- Trenner und Einklappen (Schritt 58) ----------
    def _reiter_name(self):
        try:
            return self.reiter.tab(self.reiter.select(), "text")
        except tk.TclError:
            return REITER[0]

    def einstellungen_sichtbar(self):
        return str(self.oben_teil) in [str(p) for p in self.teiler.panes()]

    def _teiler_soll(self):
        """Höhe des oberen Teils: so hoch wie der gewählte Reiter (Reiterleiste + Inhalt) - oder die Höhe, auf die
        der Nutzer den Trenner bei diesem Reiter gezogen hat."""
        name = self._reiter_name()
        if name in self.teiler_merk:
            return self.teiler_merk[name]
        groesste = max(s.winfo_reqheight() for s in self.seiten.values())
        leiste = max(0, self.reiter.winfo_reqheight() - groesste)
        return leiste + self.seiten[name].winfo_reqheight() + 2

    def _teiler_anpassen(self):
        if not self.einstellungen_sichtbar():
            return
        self.root.update_idletasks()
        self.teiler.sash_place(0, 0, self._teiler_soll())
        self._zeiger_zuruecksetzen()

    def _zeiger_zuruecksetzen(self, _event=None):
        """Über dem Trenner setzt Tk den Zeiger des GANZEN PanedWindow auf den Doppelpfeil und stellt ihn erst zurück,
        wenn sich die Maus wieder über der Trennfläche selbst bewegt. Verlässt man den Trenner zügig in einen Reiter
        oder die Ausgabe, erben alle Elemente dort den Doppelpfeil (vom Nutzer per Bildschirmaufnahme gezeigt).
        Deshalb beim Verlassen, nach dem Ziehen und nach jedem Verschieben ausdrücklich zurücksetzen (Schritt 58,
        Nachtrag 3). Über dem Trenner selbst zeigt Tk den Doppelpfeil weiter."""
        try:
            self.teiler.configure(cursor="")
        except tk.TclError:
            pass

    def _zeiger_pruefen(self, event):
        """Mausbewegung über einem Element: Steht der Trennbereich noch auf Doppelpfeil (Tk setzt das über dem Trenner
        und nimmt es nur bei einem 'Leave' zurück, das nicht immer ankommt), zurücksetzen."""
        if event.widget is not self.teiler and str(self.teiler.cget("cursor")):
            self._zeiger_zuruecksetzen()

    def _teiler_gezogen(self, _event=None):
        if self.einstellungen_sichtbar():
            self.teiler_merk[self._reiter_name()] = self.teiler.sash_coord(0)[1]

    def einstellungen_umschalten(self, zeigen=None):
        """Reiter ein-/ausblenden; ausgeblendet hat die Ausgabe die ganze Höhe."""
        sichtbar = self.einstellungen_sichtbar()
        zeigen = (not sichtbar) if zeigen is None else zeigen
        if zeigen and not sichtbar:
            self.teiler.add(self.oben_teil, before=self.unten_teil, minsize=TEILER_MIN_OBEN, stretch="never")
            self.root.after_idle(self._teiler_anpassen)
        elif not zeigen and sichtbar:
            self.teiler.forget(self.oben_teil)
            self.root.after_idle(self._zeiger_zuruecksetzen)
        self.einklapp_knopf.configure(text=EINKLAPPEN_TEXT[zeigen])

    def aktualisiere_statuszeile(self, zeile):
        """Feste Statuszeile aus 'Bestandsaufnahme: 394 Bilder | Bereits getaggt (inkl. digiKam): 212 | ... | Offen: 182'
        und 'Modell: ...'; am Laufende aus 'Bestand nach dem Lauf: ...' (gleicher Aufbau)."""
        z = zeile.strip()
        if z.startswith(("Bestandsaufnahme:", "Bestand nach dem Lauf:")):
            for schluessel, muster in (("gesamt", r"^[^:]*:\s*(\d[\d.]*)"), ("offen", r"Offen:\s*(\d[\d.]*)"),
                                       ("getaggt", r"Bereits getaggt[^:]*:\s*(\d[\d.]*)")):
                m = re.search(muster, z)
                if m:
                    self.status_werte[schluessel].configure(text=" " + m.group(1))
        elif z.startswith("Modell:"):
            self.status_werte["modell"].configure(text=" " + z.split(":", 1)[1].strip())

    # ---------- Bausteine ----------
    def passe_fenstergroesse(self, haupt):
        """Fensterhöhe nach dem Inhalt richten, damit Fortschritt und Ausgabe immer zu sehen sind (der höchste Reiter
        bestimmt die Höhe des oberen Teils). Auf kleinen Bildschirmen wird die Ausgabe auf weniger Zeilen verkürzt."""
        self.root.update_idletasks()
        verfuegbar = self.root.winfo_screenheight() - 90           # Taskleiste und Titelleiste
        noetig = haupt.winfo_reqheight()
        if noetig > verfuegbar:
            zeilen_jetzt = int(self.log.cget("height"))
            zeile_px = max(1, self.log.winfo_reqheight() // max(1, zeilen_jetzt))
            zu_viel = -(-(noetig - verfuegbar) // zeile_px)        # aufgerundet: so viele Zeilen weniger
            zeilen = max(5, zeilen_jetzt - zu_viel)
            self.log.configure(height=zeilen)
            self.root.update_idletasks()
            noetig = haupt.winfo_reqheight()
        # Breite: so breit, dass Reiter, Knöpfe und Hinweistexte nebeneinander passen - höchstens Bildschirmbreite
        breite = min(max(FENSTER_BREITE, haupt.winfo_reqwidth()), self.root.winfo_screenwidth() - 40)
        self.root.geometry(f"{breite}x{max(640, min(noetig, verfuegbar))}")
        self.root.minsize(min(self.mindestbreite(), breite), 640)

    def mindestbreite(self):
        """Schmalste Fensterbreite, bei der die Reiterleiste und die Kopfzeile (Status, Links, Knöpfe) noch
        vollständig sichtbar sind - gemessen in der echten Schrift, damit es auch bei Windows-Skalierung
        (125/150 %) stimmt; feste Pixel reichen dort nicht."""
        reiter_schrift = tkfont.Font(family=REITER_SCHRIFT[0], size=REITER_SCHRIFT[1], weight="bold")  # aktiv = fett
        reiter = sum(reiter_schrift.measure(n) + 2 * REITER_ABSTAND[0] + 6 for n in REITER)   # Text + Abstand + Rand
        kopf = self.kopf_rahmen.winfo_reqwidth() if getattr(self, "kopf_rahmen", None) else 0
        return max(900, reiter + 2 * 10 + 10, kopf + 2 * 10)

    def pfad_zeile(self, eltern, zeile, k, werte, beschriftung=None, hilfe=None, spalte=0):
        feld = next(f for f in FELDER if f[0] == k)
        ttk.Label(eltern, text=beschriftung or feld[2]).grid(row=zeile, column=spalte, sticky="w", pady=3)
        self.vars[k] = tk.StringVar(value=werte[k])
        e = ttk.Entry(eltern, textvariable=self.vars[k])
        e.grid(row=zeile, column=spalte + 1, sticky="ew", padx=6, pady=3)
        Hinweis(e, hilfe if hilfe is not None else feld[3])

        def waehlen():
            aktuell = self.vars[k].get()
            start = aktuell if os.path.isdir(aktuell) else os.path.expanduser("~")
            gewaehlt = filedialog.askdirectory(initialdir=start, title=beschriftung or feld[2])
            if gewaehlt:
                self.vars[k].set(os.path.normpath(gewaehlt))
        ttk.Button(eltern, text="Durchsuchen ...", command=waehlen).grid(row=zeile, column=spalte + 2, sticky="ew")

    def werte(self):
        return {k: (v.get("1.0", "end").strip() if isinstance(v, tk.Text) else v.get()) for k, v in self.vars.items()}

    def setze_werte(self, werte):
        for k, v in self.vars.items():
            if isinstance(v, tk.Text):
                v.delete("1.0", "end")
                v.insert("1.0", werte[k])
            else:
                v.set(werte[k])

    def schreibe(self, zeile):
        self.log.configure(state="normal")
        teile = umbenennen_zusammenfassung(zeile)
        if teile:
            for stuecke in teile:
                for text, farbe in stuecke:
                    self.log.insert("end", text, (farbe, "umbruch") if farbe else "umbruch")
                self.log.insert("end", "\n")
        else:
            farbe = farbe_fuer(zeile)
            self.log.insert("end", zeile + "\n", (farbe, "umbruch") if farbe else "umbruch")
        if int(self.log.index("end-1c").split(".")[0]) > 20000:     # Speicher schonen
            self.log.delete("1.0", "2000.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    # ---------- Prüfungen ----------
    def pruefe_programme(self):
        werte = self.werte()

        def arbeit():
            et = finde_exiftool(einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
            try:
                modelle, fehler = lade_modelle(werte.get("LM_STUDIO_URL") or ft.LM_STUDIO_URL), None
            except Exception as e:
                modelle, fehler = [], e
            try:
                self.root.after(0, lambda: self.zeige_status(et, modelle, fehler))
            except (RuntimeError, tk.TclError):
                pass                      # Fenster inzwischen geschlossen - Ergebnis wird nicht mehr gebraucht
        self.lm_status.configure(text="LM Studio: wird geprüft ...", foreground="")
        threading.Thread(target=arbeit, daemon=True).start()

    def zeige_status(self, et, modelle, fehler):
        pfad, info = et
        self.et_status.configure(text=f"ExifTool: {info}" + ("" if pfad else "  (siehe Reiter 'KI-Einstellungen')"),
                                 foreground="#1b6e20" if pfad else "#b00020")
        if fehler is not None:
            self.lm_status.configure(text="LM Studio: nicht erreichbar - Server starten, dann 'Prüfen'",
                                     foreground="#b00020")
            return
        self.modell_box["values"] = modelle
        if modelle and self.vars["MODELL"].get().lower() not in [m.lower() for m in modelle]:
            self.vars["MODELL"].set(modelle[0])
        self.lm_status.configure(text=f"LM Studio: verbunden, {len(modelle)} Modell(e)",
                                 foreground="#1b6e20" if modelle else "#a15c00")

    # ---------- Lauf ----------
    def starten(self):
        if self.lauf.laeuft():
            return
        werte = self.werte()
        fehler = uebernehme_einstellungen(werte)
        if fehler:
            messagebox.showerror(TITEL, "Bitte korrigieren:\n\n- " + "\n- ".join(fehler))
            return
        speichere_einstellungen(werte, self.einstellungs_pfad)
        pfad, info = finde_exiftool(einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(TITEL, f"ExifTool {info}.\n\nBitte ExifTool installieren (siehe Anleitung) oder im "
                                        f"Reiter 'KI-Einstellungen' den ExifTool-Ordner angeben.")
            return
        if ft.schreibt_dateien():
            umfang = (f"Probelauf: höchstens {ft.PROBELAUF_ANZAHL} Bilder werden geändert."
                      if ft.PROBELAUF_ANZAHL else "Alle passenden Bilder werden geändert.")
            ort = ("Ortsauflösung: an (Koordinaten gehen an OpenStreetMap)" if ft.GPS_ZU_ORT_AUFLOESEN
                   else "Ortsauflösung: aus")
            sicherung, ohne = sicherungs_hinweis_start(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
            kopf, rest = sicherung.split("\n", 1)        # erste Zeile = farbige Überschrift (rot AUS / grün AN)
            text = (f"{rest}\n\nOrdner: {ft.BILD_ORDNER}\nModell: {ft.MODELL or '(erstes verfügbares)'}\n"
                    f"{umfang}\n{ort}")
            if self.herunterfahren.get():
                text += (f"\n\nAm Ende wird der Rechner heruntergefahren "
                         f"({HERUNTERFAHREN_SEKUNDEN // 60} Minuten Vorwarnung, abbrechbar).")
            if ohne:     # ohne Sicherung: rote Warnung, eigener Gefahren-Knopf, vorausgewählt ist "Abbrechen"
                if not waehle_knopf(self.root, text, [(START_OHNE_SICHERUNG, True), ("Abbrechen", False)],
                                    kopf=kopf, kopf_farbe=WARN_ROT, symbol="warning", fokus=1, gefahr=(0,)):
                    return
            elif not waehle_knopf(self.root, text, [("Starten", True), ("Abbrechen", False)],
                                  kopf=kopf, kopf_farbe=OK_GRUEN, symbol="question", fokus=0):
                return
        self.lauf_info, self.lauf_modus = {}, ("analyse" if ft.NUR_ANALYSIEREN else
                                               "vergleich" if ft.NUR_VERGLEICHEN else "normal")
        self.lauf_sicherung_an = bool(ft.SICHERUNG_ERSTELLEN)
        self.lauf_herunterfahren = bool(self.herunterfahren.get())
        self.aufgabe_art = "lauf"
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.balken.stop()
        self.balken.configure(mode="determinate", value=0, maximum=1)
        self.start_zeit, self.erstes_bild_zeit = time.time(), None
        self.bearbeitet, self.erster_treffer_zeit = 0, None
        self.fortschritt_text.configure(text="Läuft ...")
        self.start_knopf.configure(state="disabled")
        self.stopp_knopf.configure(state="normal")
        self.setze_dateinamen_knoepfe("disabled")
        self.nach_ende = None
        if self.einstellungen_sichtbar():                 # Schritt 58: Ausgabe bekommt die ganze Höhe
            self.automatisch_eingeklappt = True
            self.einstellungen_umschalten(False)
        self.lauf.starte()

    def stoppen(self):
        self.lauf.stoppe()
        self.stopp_knopf.configure(state="disabled")
        self.fortschritt_text.configure(text="Wird nach dem aktuellen Bild gestoppt ...")

    def lese_queue(self):
        self.lauf.halte_stopp_aufrecht()
        try:
            for _ in range(500):
                art, inhalt = self.lauf.q.get_nowait()
                if art == "zeile":
                    self.schreibe(inhalt)
                    self.aktualisiere_fortschritt(inhalt)
                    self.aktualisiere_statuszeile(inhalt)
                    self.merke_laufzeile(inhalt)
                else:
                    self.lauf_beendet()
        except queue.Empty:
            pass
        self.root.after(100, self.lese_queue)

    def aktualisiere_fortschritt(self, zeile):
        if zeile.strip().startswith(("Ergebnis:", "Umzubenennen:", "Umbenannt:", "Zurückbenannt:",
                                     "Nichts umzubenennen", "Wiederhergestellt:", "Gelöscht:")):
            self.ergebnis_text = zeile.strip()          # Tagging-Lauf und Reiter "Dateinamen" / "Sicherungen"
        f = lese_fortschritt(zeile)
        if not f:
            return
        nr, gesamt = f
        ziel = min(ft.PROBELAUF_ANZAHL, gesamt) if ft.PROBELAUF_ANZAHL else 0
        self.balken.configure(maximum=max(ziel or gesamt, 1))
        if nr is None:
            return
        jetzt = time.time()
        if ziel:
            # Probelauf: Es zählen nur geänderte bzw. im Vergleichsmodus analysierte Bilder - genau wie beim Stopp
            # im Skript. Übersprungene Bilder gehen schnell und verfälschen sonst die Restzeit.
            if re.match(r"\[\d[\d.]*/\d[\d.]*\] \[(Fertig|Vergleich)\]", zeile):
                self.bearbeitet = getattr(self, "bearbeitet", 0) + 1
                if getattr(self, "erster_treffer_zeit", None) is None:
                    self.erster_treffer_zeit = jetzt
            fertig = min(getattr(self, "bearbeitet", 0), ziel)
            self.balken.configure(value=fertig)
            z = ft_zahlen.zahl
            text = f"Probelauf: {z(fertig)} von {z(ziel)} Bildern  (Bild {z(nr)} von {z(gesamt)} im Ordner)"
            if fertig > 1:
                pro_bild = (jetzt - self.erster_treffer_zeit) / (fertig - 1)
                text += (f"  -  ca. {dauer_je_bild_text(pro_bild)} je Bild"
                         f"  -  ca. {zeit_text(pro_bild * (ziel - fertig))} verbleibend")
        else:
            self.balken.configure(value=nr)
            if self.erstes_bild_zeit is None:
                self.erstes_bild_zeit = jetzt
            text = f"Bild {ft_zahlen.zahl(nr)} von {ft_zahlen.zahl(gesamt)}"
            if nr > 1:
                pro_bild = (jetzt - self.erstes_bild_zeit) / (nr - 1)
                text += (f"  -  ca. {dauer_je_bild_text(pro_bild)} je Bild"
                         f"  -  ca. {zeit_text(pro_bild * (gesamt - nr))} verbleibend")
        if not self.lauf.stopp_gewuenscht:
            self.fortschritt_text.configure(text=text)

    def merke_laufzeile(self, zeile):
        """Für die Zusammenfassung am Laufende: Ergebnis, 'Bitte ansehen', Sicherung, Abbruch, CSV aus der Ausgabe."""
        info = getattr(self, "lauf_info", None)
        if info is None:
            return
        z = zeile.strip()
        if z.startswith("Ergebnis:"):
            info["ergebnis"] = z
        elif z.startswith("CSV-Auswertung gespeichert unter:"):
            info["csv"] = z.split(":", 1)[1].strip()
        elif z.startswith("[Abbruch]") or z.startswith("10 unerwartete Fehler in Folge"):
            info["abbruch"] = z
        else:
            m = re.match(r"Bitte ansehen \((\d[\d.]*)\):", z) or re.match(r"Lauf-Sicherung: (\d[\d.]*) Bild", z)
            if m:
                info["ansehen" if z.startswith("Bitte") else "gesichert"] = ft_zahlen.lies_zahl(m.group(1))

    def zeige_zusammenfassung(self, dauer, gestoppt):
        """Meldung am Ende eines Tagging-Laufs - muss mit OK bestätigt werden (Schritt 52)."""
        info = getattr(self, "lauf_info", {}) or {}
        text, warnen = zusammenfassung_lauf(info, getattr(self, "lauf_modus", "normal"),
                                            getattr(self, "lauf_sicherung_an", True), dauer, gestoppt)
        kopf, rest = text.split("\n\n", 1)
        bericht = info.get("csv")
        knoepfe = ([("Bericht öffnen", "bericht")] if bericht else []) + [("OK", None)]
        wahl = waehle_knopf(self.root, rest, knoepfe, kopf=kopf, kopf_farbe=WARN_ROT if warnen else REITER_FARBE,
                            symbol="warning" if warnen else "information", fokus=len(knoepfe) - 1)
        if wahl == "bericht" and bericht:
            if os.path.isfile(bericht):
                oeffne(bericht)
            else:
                messagebox.showerror(TITEL, f"Bericht nicht gefunden:\n{bericht}")

    def starte_herunterfahren(self, dauer, gestoppt):
        """Nach dem Lauf herunterfahren (Schritt 53): Windows plant das Herunterfahren mit Vorwarnung; ein eigenes
        Fenster zählt herunter und kann abbrechen. Keine Zusammenfassung, die auf OK wartet - sie würde blockieren."""
        fehler = herunterfahren_planen(HERUNTERFAHREN_SEKUNDEN)
        if fehler:
            self.schreibe(f"[Hinweis] Herunterfahren nicht möglich: {fehler}")
            messagebox.showerror(TITEL, f"Der Rechner konnte nicht heruntergefahren werden:\n{fehler}")
            return self.zeige_zusammenfassung(dauer, gestoppt)
        self.schreibe(f"Der Rechner wird in {HERUNTERFAHREN_SEKUNDEN // 60} Minuten heruntergefahren "
                      f"(Ergebnis und CSV-Bericht sind gespeichert).")
        d = tk.Toplevel(self.root)
        d.title(TITEL)
        d.transient(self.root)
        d.resizable(False, False)
        d.attributes("-topmost", True)
        self.herunterfahren_fenster = d
        rahmen = ttk.Frame(d, padding=(18, 16, 18, 12))
        rahmen.pack(fill="both", expand=True)
        text, _ = zusammenfassung_lauf(getattr(self, "lauf_info", {}) or {}, getattr(self, "lauf_modus", "normal"),
                                       getattr(self, "lauf_sicherung_an", True), dauer, gestoppt)
        ende = time.time() + HERUNTERFAHREN_SEKUNDEN
        schrift = tkfont.nametofont("TkDefaultFont").copy()
        schrift.configure(weight="bold", size=schrift.cget("size") + 2)
        uhr = ttk.Label(rahmen, text="", foreground=WARN_ROT, font=schrift)
        uhr.pack(anchor="w", pady=(0, 10))
        ttk.Label(rahmen, text=text, wraplength=480, justify="left").pack(anchor="w")

        def abbrechen():
            fehler = herunterfahren_abbrechen()
            d.destroy()
            self.schreibe("Herunterfahren abgebrochen." if not fehler else
                          f"[Hinweis] Herunterfahren konnte nicht abgebrochen werden: {fehler}")
            if fehler:
                messagebox.showerror(TITEL, f"Abbrechen nicht möglich: {fehler}\n\nNotfalls in der Eingabeaufforderung "
                                            f"'shutdown /a' eingeben.")
            else:
                self.zeige_zusammenfassung(dauer, gestoppt)

        k = ttk.Button(rahmen, text="Herunterfahren abbrechen", command=abbrechen)
        k.pack(anchor="e", pady=(16, 0))
        k.focus_set()
        d.protocol("WM_DELETE_WINDOW", abbrechen)               # Schließen-Kreuz = abbrechen (sicherer)
        self.herunterfahren_knopf = k                           # für Tests

        def zaehlen():
            if not d.winfo_exists():
                return
            rest = max(0, int(ende - time.time()))
            uhr.configure(text=f"Der Rechner wird in {rest // 60}:{rest % 60:02d} min heruntergefahren.")
            d.after(1000, zaehlen)
        zaehlen()

    def lauf_beendet(self):
        if str(self.balken.cget("mode")) == "indeterminate":         # Dateinamen-Aufgabe: Balken voll stehen lassen
            self.balken.stop()
            self.balken.configure(mode="determinate", maximum=1, value=1)
        dauer = zeit_text(time.time() - self.start_zeit) if self.start_zeit else ""
        zusatz = " (gestoppt)" if self.lauf.stopp_gewuenscht else ""
        ergebnis = getattr(self, "ergebnis_text", "")
        self.fortschritt_text.configure(text=f"Fertig nach {dauer}{zusatz}.  {ergebnis}")
        self.start_knopf.configure(state="normal")
        self.stopp_knopf.configure(state="disabled")
        self.setze_dateinamen_knoepfe("normal")
        self.ergebnis_text = ""
        if self.schliessen_nach_ende:
            self.root.destroy()
            return
        if getattr(self, "aufgabe_art", "") == "lauf":
            self.aufgabe_art = None
            if getattr(self, "automatisch_eingeklappt", False):   # Schritt 58: nur zurück, was der Start einklappte
                self.automatisch_eingeklappt = False
                self.einstellungen_umschalten(True)
            gestoppt = self.lauf.stopp_gewuenscht
            herunter, self.lauf_herunterfahren = getattr(self, "lauf_herunterfahren", False), False
            self.herunterfahren.set(False)                     # gilt nur für diesen einen Lauf
            if herunter and not gestoppt:                      # selbst gestoppt = jemand sitzt davor
                self.root.after(50, lambda: self.starte_herunterfahren(dauer, gestoppt))
            else:
                self.root.after(50, lambda: self.zeige_zusammenfassung(dauer, gestoppt))
        nachher, self.nach_ende = getattr(self, "nach_ende", None), None
        if nachher:
            nachher()

    # ---------- Reiter "Dateinamen" ----------
    def baue_dateinamen_reiter(self, seite):
        text = ("Entfernt „(1)“, „(2)“ … aus den Namen von Bild- und Videodateien und ersetzt Leerzeichen durch „_“. "
                "Datum und Uhrzeit im Namen bleiben exakt erhalten. Gibt es den neuen Namen schon, wird „_1“, „_2“ … "
                "angehängt – es wird nie etwas überschrieben oder gelöscht. Sync-Konfliktkopien „(# … #)“ werden nur "
                "aufgelistet. Ein KI-Protokoll des Foto-Taggers wird automatisch auf die neuen Namen umgestellt.\n\n"
                "Bearbeitet wird der oben gewählte Bilderordner inklusive aller Unterordner.")
        erklaerung = ttk.Label(seite, text=text, wraplength=700, justify="left")
        erklaerung.grid(row=0, column=0, columnspan=4, sticky="ew")
        erklaerung.bind("<Configure>", lambda e: erklaerung.configure(wraplength=max(300, e.width - 10)))
        # Schritt 56: alte CSV-Berichte des Foto-Taggers mit "_" vorne, damit sie im Explorer vor den Fotos stehen
        self.berichte_voranstellen = tk.BooleanVar(value=True)
        h = ttk.Checkbutton(seite, variable=self.berichte_voranstellen,
                            text="Auch CSV-Berichte des Foto-Taggers umbenennen („_“ vorne – im Explorer vor den Fotos)")
        h.grid(row=1, column=0, columnspan=4, sticky="w", pady=(10, 0))
        Hinweis(h, "Tagging_Auswertung_…, Tagging_Vergleich_… und Modellvergleich_Uebersicht.csv werden zu "
                   "„_Tagging_Auswertung_…“ usw. Neue Berichte heißen schon so. Der Foto-Tagger findet beide "
                   "Schreibweisen. Andere CSV-Dateien bleiben unverändert.")
        leiste = ttk.Frame(seite)
        leiste.grid(row=2, column=0, columnspan=4, sticky="w", pady=(12, 4))
        self.dateinamen_knoepfe = []
        for beschriftung, befehl, hilfe in (
                ("1. Plan erstellen", self.dateinamen_plan,
                 "Zeigt, was umbenannt würde - ändert noch nichts."),
                ("2. Umbenennen", self.dateinamen_umbenennen,
                 "Erstellt den Plan neu, fragt nach und benennt dann um."),
                ("Letzte Umbenennung rückgängig", self.dateinamen_rueckgaengig,
                 "Stellt die Namen des letzten Laufs in diesem Ordner wieder her (inkl. KI-Protokoll)."),
                ("Plan öffnen", self.dateinamen_plan_oeffnen,
                 "Öffnet den vollständigen Plan (CSV) mit dem in Windows eingestellten Programm."),
                ("Protokollordner öffnen", self.dateinamen_protokolle_oeffnen,
                 "Öffnet im Explorer den Ordner mit Plan, Konfliktkopien.csv und allen Rückgängig-Protokollen "
                 "dieses Bilderordners (auch älterer Umbenennungen).")):
            k = ttk.Button(leiste, text=beschriftung, command=befehl)
            k.pack(side="left", padx=(0, 8))
            Hinweis(k, hilfe)
            self.dateinamen_knoepfe.append(k)
        ttk.Label(seite, text="Pläne und Rückgängig-Protokolle: " + db.PROTOKOLL_WURZEL,
                  foreground="#666666").grid(row=3, column=0, columnspan=4, sticky="w", pady=(8, 0))

    def setze_dateinamen_knoepfe(self, zustand):
        """Knöpfe der Reiter "Dateinamen" und "Sicherungen" - gesperrt, solange ein Vorgang läuft."""
        for k in (getattr(self, "dateinamen_knoepfe", []) + getattr(self, "berichte_knoepfe", [])
                  + getattr(self, "backup_knoepfe", [])):
            k.configure(state=zustand)

    def _dateinamen_ordner(self):
        if self.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten, bis er fertig ist.")
            return None
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(TITEL, f"Bilderordner nicht gefunden: {ordner or '(leer)'}")
            return None
        if hasattr(self, "berichte_voranstellen"):
            db.BERICHTE_VORANSTELLEN = bool(self.berichte_voranstellen.get())
        return ordner

    def _starte_aufgabe(self, funktion, titel, nach_ende=None):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.aufgabe_art = "aufgabe"                           # keine Lauf-Zusammenfassung am Ende
        self.balken.configure(mode="indeterminate", value=0, maximum=100)
        self.balken.start(15)                                  # läuft, solange die Aufgabe arbeitet
        self.start_zeit, self.erstes_bild_zeit = time.time(), None
        self.ergebnis_text = ""
        self.fortschritt_text.configure(text=titel + " ...")
        self.start_knopf.configure(state="disabled")
        self.stopp_knopf.configure(state="disabled")
        self.setze_dateinamen_knoepfe("disabled")
        self.nach_ende = nach_ende
        self.lauf.starte(funktion)

    def dateinamen_plan(self):
        ordner = self._dateinamen_ordner()
        if ordner:
            self._starte_aufgabe(lambda: db.erstelle_plan(ordner), "Dateinamen: Plan wird erstellt",
                                 nach_ende=lambda: self._plan_meldung(ordner))

    def _plan_meldung(self, ordner):
        """Kurzes Ergebnis nach 'Plan erstellen' - auch wenn das Ausgabefenster klein ist."""
        try:
            anzahl = len(db.lies(db.plan_datei(ordner)))
        except Exception:
            anzahl = 0
        if anzahl:
            messagebox.showinfo(TITEL, f"Plan erstellt: {ft_zahlen.zahl(anzahl)} Datei(en) würden umbenannt.\n\n"
                                       "Einzelheiten stehen im Ausgabefenster unten oder über „Plan öffnen“.\n"
                                       "Es wurde noch nichts geändert - umbenannt wird erst mit „2. Umbenennen“.")
        else:
            messagebox.showinfo(TITEL, "Nichts umzubenennen - alle Bild- und Videonamen sind schon sauber.")

    def dateinamen_umbenennen(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return

        def fragen():
            try:
                plan = db.lies(db.plan_datei(ordner))
            except Exception:
                plan = []
            if not plan:
                messagebox.showinfo(TITEL, "Nichts umzubenennen - alle Bild- und Videonamen sind schon sauber.")
                return
            if messagebox.askyesno(TITEL, f"{ft_zahlen.zahl(len(plan))} Datei(en) in\n{ordner}\njetzt umbenennen?\n\n"
                                          "Es wird nichts überschrieben oder gelöscht. Rückgängig ist jederzeit "
                                          "möglich.", icon="warning"):
                self._starte_aufgabe(lambda: db.los(ordner), "Dateinamen: Umbenennen")
        self._starte_aufgabe(lambda: db.erstelle_plan(ordner), "Dateinamen: Plan wird erstellt", nach_ende=fragen)

    def dateinamen_rueckgaengig(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        if not db.letztes_log(ordner):
            messagebox.showinfo(TITEL, "Für diesen Ordner gibt es keine Umbenennung, die rückgängig gemacht werden kann.")
            return
        if messagebox.askyesno(TITEL, f"Letzte Umbenennung in\n{ordner}\nrückgängig machen?"):
            self._starte_aufgabe(lambda: db.zurueck(ordner), "Dateinamen: Rückgängig")

    def dateinamen_plan_oeffnen(self):
        ordner = self._ordner()
        pfad = db.plan_datei(ordner) if ordner and os.path.isdir(ordner) else None
        if pfad and os.path.isfile(pfad):
            oeffne(pfad)
        else:
            messagebox.showinfo(TITEL, "Für diesen Ordner gibt es noch keinen Plan. Erst „Plan erstellen“ klicken.")

    # ---------- Alte Berichte aufräumen (Schritt 63) ----------
    def baue_berichte_rahmen(self, g):
        text = ("Verschiebt alte CSV-Berichte des Foto-Taggers in den Windows-Papierkorb – im Bilderordner und allen "
                "Unterordnern. Je Ordner bleibt der neueste Auswertungsbericht, ebenso die Vergleichsübersicht und das "
                "KI-Protokoll. Ein älterer Bericht bleibt auch, solange der Foto-Tagger ihn noch braucht (KI-Tags sehr "
                "alter Läufe, die kein KI-Protokoll kennt). Vorher werden alle Dateien mit Grund aufgelistet.")
        erkl = ttk.Label(g, text=text, wraplength=700, justify="left")
        erkl.grid(row=0, column=0, columnspan=4, sticky="ew")
        erkl.bind("<Configure>", lambda e: erkl.configure(wraplength=max(300, e.width - 10)))
        k = ttk.Button(g, text="Alte Berichte aufräumen …", command=self.berichte_aufraeumen)
        k.grid(row=1, column=0, sticky="w", pady=(10, 4))
        Hinweis(k, "Zeigt zuerst, welche Berichte in den Papierkorb kämen, und fragt dann nach.")
        self.berichte_knoepfe = [k]

    def berichte_aufraeumen(self):
        ordner = self._dateinamen_ordner()
        if not ordner:
            return
        ergebnis = {}

        def fragen():
            liste = ergebnis.get("liste") or []
            if not liste:
                messagebox.showinfo(TITEL, "Keine alten Berichte zum Aufräumen – je Ordner gibt es nur den neuesten "
                                           "oder noch benötigte Berichte.")
                return
            if messagebox.askyesno(TITEL, f"{ft_zahlen.zahl(len(liste))} alte(n) Bericht(e) in\n{ordner}\nin den Papierkorb "
                                          "verschieben?\n\nDie Liste mit Grund steht im Ausgabefenster. Aus dem "
                                          "Papierkorb lassen sie sich wiederherstellen.", icon="warning"):
                self._starte_aufgabe(lambda: db.berichte_aufraeumen(ordner, liste), "Alte Berichte: Papierkorb")
        self._starte_aufgabe(lambda: ergebnis.setdefault("liste", db.zeige_berichte_plan(ordner)),
                             "Alte Berichte: Plan wird erstellt", nach_ende=fragen)

    def dateinamen_protokolle_oeffnen(self):
        """Schritt 57: Protokollordner dieses Bilderordners im Explorer öffnen (Plan, Konfliktkopien, alle
        Rückgängig-Protokolle). Gibt es ihn noch nicht, den gemeinsamen Ordner aller Bilderordner."""
        ordner = self._ordner()
        pfad = db.ablage(ordner, anlegen=False) if ordner and os.path.isdir(ordner) else None
        if pfad and os.path.isdir(pfad):
            oeffne(pfad)
        elif os.path.isdir(db.PROTOKOLL_WURZEL):
            messagebox.showinfo(TITEL, "Für diesen Bilderordner gibt es noch keine Protokolle. Es wird der Ordner "
                                       f"mit den Protokollen aller Bilderordner geöffnet:\n{db.PROTOKOLL_WURZEL}")
            oeffne(db.PROTOKOLL_WURZEL)
        else:
            messagebox.showinfo(TITEL, "Es gibt noch keine Protokolle. Sie entstehen mit „1. Plan erstellen“.")

    # ---------- Bibliotheken (Reiter "Schlagwörter" und "KI-Einstellungen") ----------
    def baue_bibliotheks_zeile(self, seite, zeile, art="vokabular"):
        """art 'vokabular' = Synonyme, Marken, unerwünschte Tags; 'regeln' = Regeln für die KI."""
        ttk.Label(seite, text="Bibliotheken").grid(row=zeile, column=0, sticky="nw", pady=(8, 3))
        rahmen = ttk.Frame(seite)
        rahmen.grid(row=zeile, column=1, columnspan=2, sticky="ew", padx=6, pady=(8, 3))
        rahmen.columnconfigure(0, weight=1)
        info = ttk.Label(rahmen, text="", foreground="#1A3358", justify="left", wraplength=500)
        info.grid(row=0, column=0, sticky="ew")
        # Text bricht passend zur verfügbaren Breite um, statt unter den Knopf zu laufen
        info.bind("<Configure>", lambda e: info.configure(wraplength=max(200, e.width - 10)))
        k = ttk.Button(rahmen, text="Bibliotheken öffnen", command=self.bibliotheken_oeffnen)
        k.grid(row=0, column=1, sticky="ne", padx=(10, 0))
        Hinweis(k, "Öffnet den Ordner mit den Bibliotheken (Textdateien). Bearbeiten mit jedem Texteditor; weitere "
                   ".txt-Dateien, z. B. von anderen Nutzern oder in einer anderen Sprache, einfach hineinlegen. "
                   "Wirkt ab dem nächsten Lauf.")
        self.bibliothek_infos.append((info, art))
        self.bibliothek_aktualisieren()

    def bibliothek_aktualisieren(self):
        try:
            syn, unerw, info = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
            vokabular = [d for d in info["dateien"] if d not in info["regel_dateien"]]
            texte = {
                "vokabular": (f"{len(vokabular)} Datei(en): {', '.join(vokabular)}\n{ft_zahlen.zahl(len(syn))} Synonyme und Marken, "
                              f"{ft_zahlen.zahl(len(unerw))} unerwünschte Wörter - eigene Einträge oben haben Vorrang"),
                "regeln": (f"{len(info['regel_dateien'])} Datei(en): {', '.join(info['regel_dateien']) or '-'}\n"
                           f"{len(info['regeln'])} Regeln für die KI - eigene Regeln oben kommen danach dazu"),
            }
        except OSError as e:
            fehler = f"Bibliotheken nicht lesbar ({e}) - es gelten die eingebauten Listen."
            texte = {"vokabular": fehler, "regeln": fehler}
        for label, art in self.bibliothek_infos:
            label.configure(text=texte[art])

    def bibliotheken_oeffnen(self):
        try:
            ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
        except OSError:
            pass
        oeffne(ft.BIBLIOTHEK_ORDNER)
        self.bibliothek_aktualisieren()

    # ---------- Reiter "Sicherungen" ----------
    def baue_backup_reiter(self, seite):
        seite.columnconfigure(0, weight=1)
        seite.rowconfigure(2, weight=1)                 # die Liste nimmt den ganzen freien Platz ein
        # Zeilenhöhe nach der Schrift richten - sonst schneidet Windows bei 125/150 % Skalierung "_", "g", "p" ab
        zeile_px = tkfont.nametofont("TkDefaultFont").metrics("linespace") + 6
        ttk.Style().configure("Sicherungen.Treeview", rowheight=zeile_px)
        text = ("Vor jedem Schreiben sichert der Foto-Tagger den bisherigen Stand der Fotos – je Lauf in einem eigenen "
                "Ordner (Einstellungen oben). Ansicht „Läufe“: einen ganzen Lauf exakt rückgängig machen "
                "(Fotos und KI-Protokoll). Ansicht „Einzelne Fotos“: einzelne Fotos zurücksetzen. Nicht mehr "
                "benötigte Sicherungen lassen sich löschen (in den Papierkorb). Ein Klick markiert einen Eintrag "
                "oder hebt die Markierung wieder auf.")
        erklaerung = ttk.Label(seite, text=text, wraplength=700, justify="left")
        erklaerung.grid(row=0, column=0, columnspan=2, sticky="ew")
        erklaerung.bind("<Configure>", lambda e: erklaerung.configure(wraplength=max(300, e.width - 10)))

        filter_zeile = ttk.Frame(seite)
        filter_zeile.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 4))
        ttk.Label(filter_zeile, text="Ansicht:").pack(side="left")
        self.backup_ansicht = tk.StringVar(value=ANSICHT_LAEUFE)
        for wert in (ANSICHT_LAEUFE, ANSICHT_FOTOS):
            ttk.Radiobutton(filter_zeile, text=wert, value=wert, variable=self.backup_ansicht,
                            command=self.backup_ansicht_wechseln).pack(side="left", padx=(6, 0))
        ttk.Separator(filter_zeile, orient="vertical").pack(side="left", fill="y", padx=12)
        self.backup_nur_ordner = tk.BooleanVar(value=False)    # Standard: alle Sicherungen zeigen
        nur = ttk.Checkbutton(filter_zeile, text="Nur Fotos aus dem gewählten Bilderordner",
                              variable=self.backup_nur_ordner, command=self.backups_aktualisieren)
        nur.pack(side="left")
        Hinweis(nur, "Aus: alle Sicherungen im Sicherungsordner anzeigen - auch von anderen Ordnern und Laufwerken.")
        self.backup_anzeige_label = ttk.Label(filter_zeile, text="Anzeigen:")
        self.backup_anzeige_label.pack(side="left", padx=(16, 4))
        self.backup_anzeige = tk.StringVar(value=ANZEIGE_ALLE)
        self.backup_anzeige_box = ttk.Combobox(filter_zeile, textvariable=self.backup_anzeige, state="readonly",
                                               width=24, values=[ANZEIGE_ALLE, ANZEIGE_MIT_FOTO, ANZEIGE_OHNE_FOTO])
        self.backup_anzeige_box.pack(side="left")
        self.backup_anzeige_box.bind("<<ComboboxSelected>>", lambda e: self.backups_aktualisieren())
        Hinweis(self.backup_anzeige_box, "„Nur ohne Foto“ zeigt verwaiste Sicherungen - das Foto wurde gelöscht, "
                                         "verschoben oder umbenannt. Mit „Alle markieren“ und „Markierte löschen“ "
                                         "lassen sie sich entfernen.")
        self.backup_info = ttk.Label(seite, text="", foreground="#1A3358")
        self.backup_info.grid(row=4, column=0, columnspan=2, sticky="w", pady=(6, 0))

        schrift = tkfont.nametofont("TkDefaultFont")

        def baum(spalten, rechts=("groesse", "fotos")):
            """spalten: (Kennung, Titel, Mindestbreite, dehnbar, Mustertext). Die Breite richtet sich zusätzlich nach
            dem Mustertext in der echten Schrift - bei Windows-Skalierung (125/150 %) reichen feste Pixel nicht."""
            rahmen = ttk.Frame(seite)
            rahmen.columnconfigure(0, weight=1)
            rahmen.rowconfigure(0, weight=1)
            b = ttk.Treeview(rahmen, columns=[s[0] for s in spalten], show="headings", height=4,
                             selectmode="extended", style="Sicherungen.Treeview")
            for sp, titel, breite, dehnen, muster in spalten:
                breite = max(breite, schrift.measure(muster) + 24, schrift.measure(titel) + 24)
                b.heading(sp, text=titel)
                b.column(sp, width=breite, minwidth=40, stretch=dehnen, anchor="e" if sp in rechts else "w")
            b.tag_configure("fehlt", foreground="#a15c00")
            b.tag_configure("unbekannt", foreground="#777777")
            b.tag_configure("zurueck", foreground="#777777")
            b.grid(row=0, column=0, sticky="nsew")
            sb = ttk.Scrollbar(rahmen, orient="vertical", command=b.yview)
            sb.grid(row=0, column=1, sticky="ns")
            b.configure(yscrollcommand=sb.set)
            b.bind("<Control-a>", lambda e: (b.selection_set(b.get_children()), "break")[1])

            def klick(e, b=b):
                """Einfacher Klick schaltet die Markierung EINES Eintrags um (wie ein Häkchen) - so lassen sich nach
                "Alle markieren" einzelne Fotos/Läufe abwählen. Umschalt- und Strg-Klick bleiben wie gewohnt."""
                if e.state & 0x0005:                          # Shift (1) oder Strg (4): Standardverhalten
                    return None
                if b.identify_region(e.x, e.y) not in ("cell", "tree"):
                    return None                               # Spaltenköpfe, Trennlinien: nicht anfassen
                iid = b.identify_row(e.y)
                if not iid:
                    return None
                if iid in b.selection():
                    b.selection_remove(iid)
                else:
                    b.selection_add(iid)
                b.focus(iid)
                return "break"
            b.bind("<Button-1>", klick)
            b.klick = klick                       # für Tests (Klicks erreichen ein verstecktes Fenster nicht)
            return rahmen, b

        self.backup_rahmen, self.backup_baum = baum((
            ("original", "Foto", 430, True, ""), ("lauf", "Gesichert in", 180, False, "Lauf vom 30.12.2026 20:00"),
            ("groesse", "Größe", 80, False, "888,8 MB"),
            ("status", "Status", 210, False, max((fb.STATUS_DA, fb.STATUS_FEHLT, fb.STATUS_UNBEKANNT), key=len))))
        self.lauf_rahmen, self.lauf_baum = baum((
            ("lauf", "Lauf vom", 130, False, "30.12.2026 20:00"), ("ordner", "Bilderordner", 380, True, ""),
            ("fotos", "Fotos", 60, False, "888888"), ("groesse", "Größe", 80, False, "888,8 MB"),
            ("status", "Status", 250, False, max((LAUF_STATUS_UNVOLLSTAENDIG, "zurückgenommen am 30.12.2026 20:00"),
                                                 key=len))))
        self.backup_eintraege, self.lauf_eintraege = {}, {}

        def leiste(knoepfe, baum):
            rahmen = ttk.Frame(seite)
            for beschriftung, befehl, hilfe in knoepfe:
                k = ttk.Button(rahmen, text=beschriftung, command=befehl)
                if beschriftung == MARKIEREN_TEXT:   # Text wechselt zu "Auswahl aufheben" - Breite fest, nichts springt
                    k.configure(width=max(len(MARKIEREN_TEXT), len(AUFHEBEN_TEXT)))
                    self.markier_knoepfe[str(baum)] = k
                    baum.bind("<<TreeviewSelect>>", lambda e, b=baum: self.markier_text_aktualisieren(b), add="+")
                k.pack(side="left", padx=(0, 8))
                Hinweis(k, hilfe)
                self.backup_knoepfe.append(k)
            return rahmen

        self.backup_knoepfe, self.markier_knoepfe = [], {}
        self.foto_leiste = leiste((
            ("Liste aktualisieren", self.backups_aktualisieren, "Sicherungen neu einlesen."),
            (MARKIEREN_TEXT, lambda: self.alle_markieren_umschalten(self.backup_baum),
             "Alle angezeigten Sicherungen auswählen (Strg+A) - nochmals drücken hebt die Auswahl wieder auf."),
            ("Markierte wiederherstellen", self.backups_wiederherstellen,
             "Kopiert die Sicherung über das Foto. Die Sicherung bleibt erhalten."),
            ("Markierte löschen", self.backups_loeschen, "Verschiebt die markierten Sicherungen in den Papierkorb."),
            ("Sicherungsordner öffnen", self.backup_ordner_oeffnen, "Öffnet den Sicherungsordner im Explorer.")),
            self.backup_baum)
        self.lauf_leiste = leiste((
            ("Liste aktualisieren", self.backups_aktualisieren, "Läufe neu einlesen."),
            (MARKIEREN_TEXT, lambda: self.alle_markieren_umschalten(self.lauf_baum),
             "Alle Läufe auswählen (Strg+A) - nochmals drücken hebt die Auswahl wieder auf."),
            ("Markierte Läufe rückgängig machen", self.laeufe_rueckgaengig,
             "Setzt die Fotos der markierten Läufe auf den Stand VOR dem Lauf zurück - samt KI-Protokoll."),
            ("Markierte Läufe löschen", self.laeufe_loeschen,
             "Verschiebt die Sicherungen der markierten Läufe in den Papierkorb."),
            ("Sicherungsordner öffnen", self.backup_ordner_oeffnen, "Öffnet den Sicherungsordner im Explorer.")),
            self.lauf_baum)
        self.backup_ansicht_wechseln(aktualisieren=False)

    def backup_ansicht_wechseln(self, aktualisieren=True):
        laeufe = self.backup_ansicht.get() == ANSICHT_LAEUFE
        zeigen, verbergen = ((self.lauf_rahmen, self.lauf_leiste), (self.backup_rahmen, self.foto_leiste)) if laeufe \
            else ((self.backup_rahmen, self.foto_leiste), (self.lauf_rahmen, self.lauf_leiste))
        for w in verbergen:
            w.grid_remove()
        zeigen[0].grid(row=2, column=0, columnspan=2, sticky="nsew")
        zeigen[1].grid(row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.backup_anzeige_box.configure(state="disabled" if laeufe else "readonly")
        if aktualisieren:
            self.backups_aktualisieren()

    def _sicherungs_ordner(self):
        try:
            return einlesen("SICHERUNG_ORDNER", "pfad", self.vars["SICHERUNG_ORDNER"].get())
        except ValueError:
            return self.vars["SICHERUNG_ORDNER"].get().strip()

    def _reiter_gewechselt(self, reiter):
        self._startleiste_zeigen()
        self.root.after_idle(self._teiler_anpassen)
        try:
            if reiter.nametowidget(reiter.select()) is self.backup_seite and not self.lauf.laeuft():
                self.backups_aktualisieren()
        except (KeyError, tk.TclError):
            pass

    def backups_aktualisieren(self):
        """Liste der aktuellen Ansicht neu einlesen (Läufe oder einzelne Fotos)."""
        try:
            if self.backup_ansicht.get() == ANSICHT_LAEUFE:
                return self._laeufe_aktualisieren()
            return self._fotos_aktualisieren()
        finally:                                  # neue Liste = keine Auswahl -> Knopf wieder "Alle markieren"
            for b in (self.backup_baum, self.lauf_baum):
                self.markier_text_aktualisieren(b)

    def _laeufe_aktualisieren(self):
        sicherung = self._sicherungs_ordner()
        bild = self._ordner()
        nur = bool(self.backup_nur_ordner.get())
        try:
            self.root.configure(cursor="watch"); self.root.update_idletasks()
            laeufe = fb.laeufe(sicherung, bild if os.path.isdir(bild or "") else None, nur_bilderordner=nur) \
                if sicherung else []
        finally:
            self.root.configure(cursor="")
        self.lauf_baum.delete(*self.lauf_baum.get_children())
        self.lauf_eintraege = {}
        for l in laeufe:
            if l["zurueckgenommen"]:
                status, tag = f"zurückgenommen am {fb.lauf_zeit_text(l['zurueckgenommen'].replace(' ', '_').replace(':', '-'))}", ("zurueck",)
            elif l["laeuft"]:
                status, tag = LAUF_STATUS_UNVOLLSTAENDIG, ()
            else:
                status, tag = "rückgängig möglich", ()
            if l["fehlen"]:
                status += f" | {l['fehlen']} Foto(s) fehlen"
                tag = tag or ("fehlt",)
            iid = self.lauf_baum.insert("", "end", tags=tag, values=(
                fb.lauf_zeit_text(l["id"]), l["kopf"].get("bild_ordner", ""), l["anzahl"],
                fb.groesse_text(l["groesse"]), status))
            self.lauf_eintraege[iid] = l
        alte = len([e for e in fb.liste(sicherung, bild if os.path.isdir(bild or "") else None, nur)
                    if e["lauf"] == fb.ALTE_SICHERUNG]) if sicherung and os.path.isdir(sicherung) else 0
        if not sicherung:
            text = "Kein Sicherungsordner eingestellt - Läufe werden nur mit Sicherungsordner einzeln gesichert."
        elif not os.path.isdir(sicherung):
            text = f"Sicherungsordner gibt es noch nicht: {sicherung}"
        else:
            text = (f"{laeufe_text(len(laeufe))}, {fb.groesse_text(sum(l['groesse'] for l in laeufe))} - "
                    f"im Sicherungsordner {sicherung}")
            if alte:
                text += f"   |   dazu {alte} Einmal-Sicherung(en) aus älteren Versionen (Ansicht „Einzelne Fotos“)"
        self.backup_info.configure(text=text)
        return laeufe

    def _markierte_laeufe(self):
        return [self.lauf_eintraege[i] for i in self.lauf_baum.selection() if i in self.lauf_eintraege]

    def laeufe_rueckgaengig(self):
        if self.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten, bis er fertig ist.")
            return
        markiert = [l for l in self._markierte_laeufe() if not l["zurueckgenommen"]]
        if not markiert:
            messagebox.showinfo(TITEL, "Bitte zuerst einen oder mehrere Läufe markieren, die noch nicht "
                                       "zurückgenommen sind.")
            return
        sicherung = self._sicherungs_ordner()
        ids = {l["id"] for l in markiert}
        fehlend = sorted({s for l in markiert for s in fb.spaetere_laeufe_mit_denselben_fotos(sicherung, l["id"])
                          if s not in ids})
        if fehlend:
            messagebox.showinfo(TITEL, "Neuere Läufe haben dieselben Fotos danach noch einmal geändert. Bitte diese "
                                       "zuerst zurücknehmen (oder mit markieren):\n\n" +
                                "\n".join(fb.lauf_zeit_text(s) for s in fehlend))
            return
        namen = "\n".join(f"  • {fb.lauf_zeit_text(l['id'])}  ({l['anzahl']} Fotos)" for l in markiert)
        if not messagebox.askyesno(TITEL, f"{laeufe_text(len(markiert))} rückgängig machen?\n\n{namen}\n\n"
                                          f"{fotos_text_fuer_laeufe(markiert)} erhalten den Stand VOR dem Lauf "
                                          "zurück, das KI-Protokoll "
                                          "ebenso. Änderungen, die seitdem an diesen Fotos gemacht wurden (z. B. in "
                                          "digiKam), gehen dabei verloren. Die Sicherungen bleiben erhalten.",
                                   icon="warning"):
            return
        self._starte_aufgabe(lambda: fb.laeufe_zuruecknehmen(sicherung, sorted(ids)),
                             "Sicherungen: Läufe rückgängig machen", nach_ende=self.backups_aktualisieren)

    def laeufe_loeschen(self):
        if self.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten, bis er fertig ist.")
            return
        markiert = self._markierte_laeufe()
        if not markiert:
            messagebox.showinfo(TITEL, "Bitte zuerst einen oder mehrere Läufe markieren.")
            return
        sicherung = self._sicherungs_ordner()
        originale = sum(fb.enthaelt_originale(sicherung, l["id"]) for l in markiert if not l["zurueckgenommen"])
        warnung = (f"\n\nACHTUNG: Für {originale} Foto(s) ist das die älteste Sicherung - also das Original vor dem "
                   "ersten Taggen. Danach lassen sich diese Fotos nicht mehr auf den Ursprungszustand zurücksetzen."
                   if originale else "")
        groesse = fb.groesse_text(sum(l["groesse"] for l in markiert))
        if not messagebox.askyesno(TITEL, f"Sicherungen von {laeufe_text(len(markiert), dativ=True)} ({groesse}) löschen?\n\n"
                                          "Sie werden in den Windows-Papierkorb verschoben. Diese Läufe lassen sich "
                                          "danach nicht mehr rückgängig machen. Die Fotos selbst bleiben unverändert."
                                          + warnung, icon="warning"):
            return
        ids = [l["id"] for l in markiert]
        ergebnis = {}

        def arbeit():
            ergebnis["wert"] = fb.laeufe_loeschen(sicherung, ids)

        def danach():
            self.backups_aktualisieren()
            if ergebnis.get("wert", (0, 0, False))[2] and messagebox.askyesno(
                    TITEL, "Der Papierkorb ist hier nicht möglich (z. B. Netzlaufwerk).\n\nDie Sicherungen dieser "
                           "Läufe ENDGÜLTIG löschen? Das lässt sich nicht rückgängig machen.", icon="warning"):
                self._starte_aufgabe(lambda: fb.laeufe_loeschen(sicherung, ids, endgueltig=True),
                                     "Sicherungen: Endgültig löschen", nach_ende=self.backups_aktualisieren)
        self._starte_aufgabe(arbeit, "Sicherungen: Läufe löschen", nach_ende=danach)

    def _fotos_aktualisieren(self):
        sicherung = self._sicherungs_ordner()
        bild = self._ordner()
        nur = bool(self.backup_nur_ordner.get())
        try:
            self.root.configure(cursor="watch"); self.root.update_idletasks()
            alle = fb.liste(sicherung, bild if os.path.isdir(bild or "") else None, nur_bilderordner=nur)
        finally:
            self.root.configure(cursor="")
        anzeige = self.backup_anzeige.get()
        if anzeige == ANZEIGE_MIT_FOTO:
            eintraege = [e for e in alle if e["status"] == fb.STATUS_DA]
        elif anzeige == ANZEIGE_OHNE_FOTO:
            eintraege = [e for e in alle if e["status"] != fb.STATUS_DA]
        else:
            eintraege = alle
        ohne_foto = sum(1 for e in alle if e["status"] != fb.STATUS_DA)
        self.backup_baum.delete(*self.backup_baum.get_children())
        self.backup_eintraege = {}
        for e in eintraege:
            tag = ("fehlt",) if e["status"] == fb.STATUS_FEHLT else ("unbekannt",) if e["status"] == fb.STATUS_UNBEKANNT else ()
            gesichert = ("Einmal-Sicherung (alt)" if e["lauf"] == fb.ALTE_SICHERUNG
                         else "*_original neben dem Bild" if e["lauf"] == fb.NEBEN_DEM_BILD
                         else f"Lauf vom {fb.lauf_zeit_text(e['lauf'])}")
            iid = self.backup_baum.insert("", "end", tags=tag, values=(
                e["original"] or e["sicherung"], gesichert, fb.groesse_text(e["groesse"]), e["status"]))
            self.backup_eintraege[iid] = e
        gesamt = sum(e["groesse"] for e in eintraege)
        wo = (f"im Sicherungsordner {sicherung}" if sicherung
              else "als „*_original“ neben den Bildern (kein Sicherungsordner eingestellt)")
        if sicherung and not os.path.isdir(sicherung):
            self.backup_info.configure(text=f"Sicherungsordner gibt es noch nicht: {sicherung}")
        else:
            text = f"{ft_zahlen.zahl(len(eintraege))} Sicherung(en) angezeigt, {fb.groesse_text(gesamt)} - {wo}"
            if ohne_foto and anzeige != ANZEIGE_OHNE_FOTO:
                text += f"   |   davon ohne Foto: {ohne_foto}"
            self.backup_info.configure(text=text)
        return eintraege

    def backups_alle_markieren(self):
        self.backup_baum.selection_set(self.backup_baum.get_children())

    @staticmethod
    def _alle_markiert(baum):
        kinder = baum.get_children()
        return bool(kinder) and set(baum.selection()) >= set(kinder)

    def alle_markieren_umschalten(self, baum):
        """Knopf "Alle markieren": markiert alle Einträge - sind schon alle markiert, wird die Auswahl aufgehoben."""
        kinder = baum.get_children()
        if self._alle_markiert(baum):
            baum.selection_remove(kinder)
        else:
            baum.selection_set(kinder)
        self.markier_text_aktualisieren(baum)

    def markier_text_aktualisieren(self, baum):
        k = getattr(self, "markier_knoepfe", {}).get(str(baum))
        if k is not None:
            k.configure(text=AUFHEBEN_TEXT if self._alle_markiert(baum) else MARKIEREN_TEXT)

    def _markierte_backups(self):
        return [self.backup_eintraege[i] for i in self.backup_baum.selection() if i in self.backup_eintraege]

    def backups_wiederherstellen(self):
        if self.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten, bis er fertig ist.")
            return
        markiert = self._markierte_backups()
        if not markiert:
            messagebox.showinfo(TITEL, "Bitte zuerst Sicherungen in der Liste markieren (Strg+A = alle).")
            return
        moeglich = [e for e in markiert if e["status"] == fb.STATUS_DA]
        ohne = len(markiert) - len(moeglich)
        if not moeglich:
            messagebox.showinfo(TITEL, "Für die markierten Sicherungen gibt es kein Foto mehr am ursprünglichen Ort "
                                       "(umbenannt, verschoben oder gelöscht) - nichts wiederherzustellen.")
            return
        zusatz = (f"\n\n{ohne} markierte Sicherung(en) werden übersprungen: Das Foto liegt nicht mehr am "
                  f"ursprünglichen Ort." if ohne else "")
        mehrfach = mehrfach_gesicherte_fotos(moeglich)
        if mehrfach:
            wahl = waehle_knopf(
                self.root, f"Für {mehrfach} Foto(s) sind mehrere Sicherungen markiert (aus verschiedenen Läufen). "
                           "Welcher Stand soll zurückkommen?\n\n"
                           "Älteste Sicherung: Stand vor dem ersten Lauf – meist das Original.\n"
                           "Neueste Sicherung: Stand vor dem letzten Lauf.",
                [("Älteste Sicherung", "alt"), ("Neueste Sicherung", "neu"), ("Abbrechen", None)])
            if wahl is None:
                return
            moeglich = eine_sicherung_je_foto(moeglich, aelteste=(wahl == "alt"))
        if not messagebox.askyesno(TITEL, f"{ft_zahlen.zahl(len(moeglich))} Foto(s) aus der Sicherung wiederherstellen?\n\n"
                                          "Die Fotos erhalten den Stand aus der markierten Sicherung zurück (Spalte "
                                          "„Gesichert in“: Stand vor diesem Lauf). Alle danach geschriebenen Tags und "
                                          "Beschreibungen (auch aus digiKam) gehen in diesen Dateien verloren. Die "
                                          "Sicherungen selbst bleiben erhalten." + zusatz, icon="warning"):
            return
        self._starte_aufgabe(lambda: fb.wiederherstellen(moeglich), "Sicherungen: Wiederherstellen",
                             nach_ende=self.backups_aktualisieren)

    def backups_loeschen(self):
        if self.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten, bis er fertig ist.")
            return
        markiert = self._markierte_backups()
        if not markiert:
            messagebox.showinfo(TITEL, "Bitte zuerst Sicherungen in der Liste markieren (Strg+A = alle).")
            return
        groesse = fb.groesse_text(sum(e["groesse"] for e in markiert))
        if not messagebox.askyesno(TITEL, f"{ft_zahlen.zahl(len(markiert))} Sicherung(en) ({groesse}) löschen?\n\n"
                                          "Sie werden in den Windows-Papierkorb verschoben. Danach lassen sich diese "
                                          "Fotos nicht mehr über den Foto-Tagger auf den Stand vor dem Taggen "
                                          "zurücksetzen. Die Fotos selbst bleiben unverändert.", icon="warning"):
            return
        sicherung = self._sicherungs_ordner()
        ergebnis = {}

        def arbeit():
            ergebnis["wert"] = fb.loeschen(markiert, sicherung)

        def danach():
            self.backups_aktualisieren()
            if ergebnis.get("wert", (0, 0, False))[2]:
                rest = [e for e in markiert if os.path.isfile(e["sicherung"])]
                if rest and messagebox.askyesno(
                        TITEL, f"Der Papierkorb ist hier nicht möglich (z. B. Netzlaufwerk).\n\n{ft_zahlen.zahl(len(rest))} "
                               "Sicherung(en) ENDGÜLTIG löschen? Das lässt sich nicht rückgängig machen.",
                        icon="warning"):
                    self._starte_aufgabe(lambda: fb.loeschen(rest, sicherung, endgueltig=True),
                                         "Sicherungen: Endgültig löschen", nach_ende=self.backups_aktualisieren)
        self._starte_aufgabe(arbeit, "Sicherungen: Löschen", nach_ende=danach)

    def backup_ordner_oeffnen(self):
        sicherung = self._sicherungs_ordner()
        ziel = sicherung if sicherung else self._ordner()
        if ziel and os.path.isdir(ziel):
            oeffne(ziel)
        else:
            messagebox.showinfo(TITEL, f"Den Ordner gibt es (noch) nicht: {ziel or '(nicht eingestellt)'}")

    # ---------- Sonstiges ----------
    def _ordner(self):
        return einlesen("BILD_ORDNER", "pfad", self.vars["BILD_ORDNER"].get())

    def bericht_oeffnen(self):
        ordner = self._ordner()
        bericht = (neueste_datei(ordner, ("_Tagging_*.csv", "Tagging_*.csv"))   # neuer und alter Name (Schritt 56)
                   if os.path.isdir(ordner) else None)
        if bericht:
            oeffne(bericht)
        else:
            messagebox.showinfo(TITEL, "In diesem Ordner gibt es noch keinen CSV-Bericht.")

    def vergleich_oeffnen(self):
        pfad = ft.vergleich_pfad(self._ordner())
        if os.path.isfile(pfad):
            oeffne(pfad)
        else:
            messagebox.showinfo(TITEL, "In diesem Ordner gibt es noch keine Vergleichsübersicht.\n"
                                       "Sie entsteht bei einem Lauf im Vergleichsmodus.")

    def ordner_oeffnen(self):
        if os.path.isdir(self._ordner()):
            oeffne(self._ordner())

    def standardwerte(self):
        if not messagebox.askyesno(TITEL, "Die Einstellungen ALLER Reiter auf die Standardwerte zurücksetzen?\n\n"
                                          "Dazu gehören auch die Synonymliste, die unerwünschten Tags und die Regeln "
                                          "für die KI. Die jetzigen Einstellungen werden vorher automatisch gesichert "
                                          "und lassen sich mit „Einstellungen laden“ zurückholen.\n\n"
                                          "Bilderordner und KI-Modell bleiben.", icon="warning"):
            return
        try:
            gesichert = auto_sicherung(self.werte(), self.einstellungs_pfad)
        except OSError as e:
            if not messagebox.askyesno(TITEL, f"Die automatische Sicherung ist fehlgeschlagen ({e}).\n\n"
                                              "Trotzdem zurücksetzen? Eigene Einträge gehen dann verloren.",
                                       icon="warning"):
                return
            gesichert = None
        std = dict(STANDARD)
        std["BILD_ORDNER"] = self.vars["BILD_ORDNER"].get()
        std["MODELL"] = self.vars["MODELL"].get()
        self.setze_werte(std)
        if gesichert:
            messagebox.showinfo(TITEL, f"Zurückgesetzt. Die vorherigen Einstellungen sind gesichert in:\n\n{gesichert}"
                                       "\n\nZurückholen: Einstellungen ▾ → Einstellungen laden …")

    def einstellungen_sichern(self):
        vorschlag = time.strftime("Foto_tagger_Einstellungen_%Y-%m-%d.json")
        start = os.path.join(os.path.expanduser("~"), "Documents")
        pfad = filedialog.asksaveasfilename(
            title="Persönliche Einstellungen sichern", initialfile=vorschlag,
            initialdir=start if os.path.isdir(start) else os.path.expanduser("~"),
            defaultextension=".json", filetypes=[("Foto_tagger-Einstellungen", "*.json"), ("Alle Dateien", "*.*")])
        if not pfad:
            return
        try:
            exportiere_einstellungen(self.werte(), pfad)
        except OSError as e:
            messagebox.showerror(TITEL, f"Sichern fehlgeschlagen: {e}")
            return
        messagebox.showinfo(TITEL, f"Einstellungen gesichert in:\n\n{pfad}\n\nEnthalten sind alle Reiter - auch "
                                   "eigene Synonyme, unerwünschte Tags und Regeln für die KI.")

    def einstellungen_laden(self, pfad=None):
        if pfad is None:
            ordner = auto_sicherungs_ordner(self.einstellungs_pfad)
            pfad = filedialog.askopenfilename(
                title="Gesicherte Einstellungen laden",
                initialdir=ordner if os.path.isdir(ordner) else os.path.expanduser("~"),
                filetypes=[("Foto_tagger-Einstellungen", "*.json"), ("Alle Dateien", "*.*")])
        if not pfad:
            return False
        try:
            neu = importiere_einstellungen(pfad)
        except ValueError as e:
            messagebox.showerror(TITEL, str(e))
            return False
        if not messagebox.askyesno(TITEL, f"Einstellungen aus\n{pfad}\nübernehmen?\n\nDie jetzigen Einstellungen "
                                          "aller Reiter werden ersetzt (Bilderordner und KI-Modell bleiben)."):
            return False
        neu["BILD_ORDNER"] = self.vars["BILD_ORDNER"].get()
        neu["MODELL"] = self.vars["MODELL"].get()
        self.setze_werte(neu)
        speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        messagebox.showinfo(TITEL, "Einstellungen geladen und übernommen.")
        return True

    def nach_updates_suchen(self):
        """Nur auf Klick: neueste Version bei GitHub abfragen (im Hintergrund, das Fenster bleibt bedienbar)."""
        if getattr(self, "update_pruefung_laeuft", False):
            return
        self.update_pruefung_laeuft = True
        ergebnis = {}

        def holen():
            try:
                ergebnis["online"], ergebnis["adresse"] = neueste_version_online()
            except Exception as e:
                ergebnis["fehler"] = e

        def zeigen():
            if thread.is_alive():
                self.root.after(200, zeigen)
                return
            self.update_pruefung_laeuft = False
            seite = ft.PROJEKT_URL + "/releases"
            if "fehler" in ergebnis:
                if messagebox.askyesno(TITEL, f"GitHub ist gerade nicht erreichbar ({ergebnis['fehler']}).\n\n"
                                              f"Release-Seite im Browser öffnen?"):
                    oeffne_adresse(seite)
                return
            neuer, text = update_meldung(ft.VERSION, ergebnis["online"])
            if neuer:
                if messagebox.askyesno(TITEL, text):
                    oeffne_adresse(ergebnis["adresse"])
            else:
                messagebox.showinfo(TITEL, text)

        thread = threading.Thread(target=holen, daemon=True)
        thread.start()
        self.root.after(200, zeigen)

    def auto_sicherungen_oeffnen(self):
        ordner = auto_sicherungs_ordner(self.einstellungs_pfad)
        os.makedirs(ordner, exist_ok=True)
        oeffne(ordner)

    def beim_schliessen(self):
        if self.lauf.laeuft():
            if messagebox.askyesno(TITEL, "Ein Lauf ist aktiv. Nach dem aktuellen Bild stoppen und schließen?\n"
                                          "(Protokoll und CSV werden gespeichert.)"):
                self.schliessen_nach_ende = True
                self.stoppen()
            return
        speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.root.destroy()


def starte_gui():
    if tk is None:
        print("tkinter fehlt - bitte Python von python.org installieren (enthält tkinter).")
        return
    if os.name == "nt":
        try:                                   # scharfe Schrift auf hochauflösenden Bildschirmen
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    starte_gui()
