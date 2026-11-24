"""
Foto_tagger - grafische Oberfläche (Windows) für Foto_tagger_kern.py

Start ohne EXE:  python Foto_tagger_GUI.py          (Foto_tagger_kern.py muss im selben Ordner liegen)
EXE bauen:       EXE_erstellen.bat doppelklicken     ->  dist\\Foto_tagger.exe

Die eigentliche Arbeit macht unverändert Foto_tagger_kern.py. Die Oberfläche setzt nur dessen Einstellungen,
startet den Lauf im Hintergrund, zeigt Ausgabe und Fortschritt an und kann nach dem aktuellen Bild sauber stoppen.
Die Einstellungen der Oberfläche werden in %APPDATA%\\Foto_tagger\\gui_einstellungen.json gespeichert.
"""
import ast
import collections
import hashlib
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
import ft_gesichter                    # Gesichtserkennung (Schritt 71): Fenster „Gesichter“, Reiter „Gesichter“
import ft_verknuepfung                 # Desktop-Verknüpfung (Schritt 75)
import ft_ordnerangaben                # Ordner-Angaben: feste Tags + Ort je Ordner (Schritt 114)
import numpy as np
try:
    from PIL import Image, ImageTk     # Fenster „Gesichter“ (Ausschnitte, Vorschau)
except ImportError:                    # pragma: no cover
    Image = ImageTk = None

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
     "am Ende des Laufs unter 'Bitte ansehen' und im Fenster „Problemfotos“ (mit Vorschau) und zählen nicht als "
     "KI-Fehler (kein Abbruch nach mehreren in Folge).",
     "Fotos taggen"),
    ("UNSCHAERFE_HINWEIS", "bool", "Möglicherweise unscharfe Bilder melden",
     "Unscharfe Bilder werden trotzdem getaggt, aber im CSV-Hinweis, am Ende des Laufs unter 'Bitte ansehen' und im "
     "Fenster „Problemfotos“ genannt. Gewollte Unschärfe (Nebel, Nacht, Hintergrund) kann ebenfalls gemeldet werden – "
     "solche Fotos dort einfach abhaken.", "Fotos taggen"),
    ("UNSCHAERFE_GRENZE", "int", "Grenze für 'möglicherweise unscharf'",
     "Schärfewert der schärfsten Bildbereiche; darunter wird gemeldet. Höher = mehr Meldungen, niedriger = nur deutlich "
     "verwackelte Bilder. Der Wert jedes gemeldeten Bildes steht im CSV-Hinweis und im Fenster „Problemfotos“ "
     "(Spalte „Schärfe“ und beim einzelnen Foto). Standard 180.", "Fotos taggen"),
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
     "oder einem Texteditor. Die Problemfotos merkt sich der Foto-Tagger auch ohne CSV-Bericht (Fenster "
     "„Problemfotos“).", "Metadaten schreiben"),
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
     "Die KI nimmt daraus 1-2 Oberbegriffe, wenn sie eindeutig passen. Leer = aus. Schreibt die KI fast nur diese "
     "Liste ab, fragt der Foto-Tagger einmal nach; hilft das nicht, steht das Foto im Fenster „Problemfotos“.",
     "Schlagwörter"),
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
     "Weniger = Bild bleibt unverändert ('Übersprungen'), gar keine = 'Fehler KI'. 0 = Prüfung aus. Solche Fotos "
     "stehen im Fenster „Problemfotos“ und lassen sich dort einzeln neu taggen.",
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
    # --- Schritt 70: Schlagwörter prüfen ---
    ("ANLASS_AUS_ORDNER", "bool", "Anlass aus dem Ordnernamen für jedes Foto als Tag (z. B. Firmung, Hochzeit)",
     "Steht im Ordnernamen ein Anlass wie Firmung, Taufe, Hochzeit oder Geburtstag, bekommt JEDES Foto des Ordners "
     "diesen Tag; allgemeine Ersatzwörter der KI (Ausflug, Fest, Feier) fallen dann weg. Nur mit Ordnernamen als "
     "Hinweis.", "Schlagwörter"),
    ("VERWANDTSCHAFT_ERLAUBEN", "bool", "Verwandtschaft (Mutter, Bruder, Oma …) als Tag erlauben",
     "Aus = solche Wörter werden nie zum Tag: Die KI kann Verwandtschaft nicht sehen, sie rät nur („Mutter und "
     "Bruder“ neben einem Jugendlichen). Die echten Namen liefert die Gesichtserkennung.", "Schlagwörter"),
    ("RECHTSCHREIBPRUEFUNG", "bool", "Rechtschreibung neuer Tags prüfen (Windows-Wörterbuch)",
     "Korrigiert nur Eindeutiges, z. B. „Getränkbecher“ zu „Getränkebecher“, wenn die KI das Wort in der "
     "Beschreibung richtig geschrieben hat. Unbekannte Wörter stehen als Hinweis in der CSV und am Ende des Laufs; "
     "richtige Wörter (Marken, Namen) in der Bibliothek „Bekannte_Woerter_Deutsch.txt“ eintragen. Nutzt die in Windows "
     "eingebaute Prüfung (deutsches Wörterbuch) - nichts wird heruntergeladen.", "Schlagwörter"),
    ("UNBEKANNTE_TAGS_WEGLASSEN", "bool", "Wörter, die das Wörterbuch nicht kennt, weglassen",
     "Entfernt erfundene Wörter wie „Firibekleidung“. Achtung: auch Marken und Eigennamen, die das Wörterbuch nicht "
     "kennt (z. B. „Huracan“), fallen dann weg. Standard aus.", "Schlagwörter"),
    ("UNERWUENSCHTE_AUS_VORHANDENEN", "bool", "Unerwünschte Wörter auch aus vorhandenen Tags entfernen",
     "Sonst gelten die unerwünschten Wörter nur für neue KI-Tags. An = auch vorhandene Tags wie „Mutter“ oder "
     "„Anlass“ verschwinden (nie Personennamen). Mit Sicherung wie jede Änderung.", "Schlagwörter"),
    ("SYNONYME_AUF_VORHANDENE", "bool", "Eigene Synonyme auch auf vorhandene Tags anwenden",
     "Sonst gelten Synonyme nur für neue KI-Tags. An = Ihre eigenen Synonyme (Feld „Eigene Synonyme“ und "
     "„Eigene_Synonyme.txt“) ändern auch Tags, die schon im Foto stehen – z. B. „waller = Waller“ macht aus einem "
     "alten „waller“ ein „Waller“ (auch in der digiKam-Hierarchie). Nie Personennamen, nicht die eingebaute "
     "Bibliothek. Mit Sicherung wie jede Änderung.", "Schlagwörter"),
    ("MARKER_OHNE_PROTOKOLL_ALS_KI", "bool", "Kopierte Ordner: frühere Foto-Tagger-Inhalte als KI-Inhalte behandeln",
     "Gilt nur für Ordner ganz ohne Vorgeschichte (kein KI-Protokoll, keine alten Berichte), z. B. eine Kopie: Trägt "
     "ein Foto den Foto-Tagger-Marker, werden seine Tags (und mit „Beschreibungen ersetzen“ die Beschreibung) wie "
     "frühere KI-Tags ersetzt. Eigene Tags, die nach dem früheren Lauf dazukamen, würden mit ersetzt.",
     "Metadaten schreiben"),
    # --- Schritt 71: Gesichter ---
    ("GESICHTER_IM_LAUF", "bool", "Beim Taggen die Gesichter gleich mitsuchen",
     "Nach dem Taggen sucht der Foto-Tagger in den bearbeiteten Fotos die Gesichter (etwa 0,3 s je Foto, ohne "
     "Grafikkarte). Danach im Fenster „Gesichter“ Namen bestätigen. Geschrieben wird erst dort. Nur im normalen "
     "Durchlauf – nicht im Vergleichsmodus oder bei „Nur analysieren“ (dann „Gesichter im Bilderordner suchen“).",
     "Gesichter"),
    ("FOTO_BIBLIOTHEK", "pfad", "Foto-Bibliothek (zum Lernen der Namen)",
     "Oberster Fotoordner, in dem Sie in digiKam Gesichter benannt haben (z. B. Ihr ganzer Bilder-Ordner). Daraus "
     "lernt die Erkennung einmalig, wie Ihre Personen aussehen; danach nur noch neue oder geänderte Fotos.",
     "Gesichter"),
    ("GESICHT_MIN_PX", "int", "Mindestbreite eines Gesichts (Pixel)",
     "Kleinere Gesichter (meist zufällig im Hintergrund) werden nicht vorgelegt. Gilt für Fotos ab 1.600 px; kleinere "
     "Bilder anteilig, mindestens 40. Standard 80.", "Gesichter"),
    ("GESICHT_MIN_SCHAERFE", "int", "Mindestschärfe eines Gesichts",
     "Unschärfere Gesichter werden nicht vorgelegt. Gemessen an der Gesichtsmitte – andere Skala als die Schärfe des "
     "ganzen Fotos. Standard 100.", "Gesichter"),
    ("GESICHT_VORSCHLAEGE", "int", "Vorschläge",
     "Vorsichtig: weniger Vorschläge, fast nie falsch. Großzügig: mehr Vorschläge, mehr davon zum Prüfen. "
     "Ausgewogen (Mitte) = erprobte Voreinstellung.", "Gesichter"),
    ("GESICHT_GRUPPIERUNG", "int", "Unbekannte gruppieren",
     "Streng: kleine Gruppen, fast immer nur eine Person. Locker: größere Gruppen, eher gemischt. Ausgewogen (Mitte) "
     "= erprobte Voreinstellung.", "Gesichter"),
    ("PERSONEN_ELTERNTAG", "text", "digiKam-Zweig für Personen",
     "Wie digiKam: „Personen/Name“. Nur ändern, wenn Ihr Personen-Zweig in digiKam anders heißt (z. B. People).",
     "Gesichter"),
]
REITER = ["Fotos taggen", "Gesichter", "Metadaten schreiben", "Schlagwörter", "KI-Einstellungen", "Sicherungen",
          "Ordner bereinigen"]                            # nach Arbeitsablauf (Schritt 51; "Ordner bereinigen" seit
                                                         # Schritt 63, vorher "Dateinamen bereinigen"; "Gesichter" 71,
                                                         # seit Schritt 90 direkt neben "Fotos taggen" - Nutzerwunsch)
# Start/Stopp nur unter den vier Einstellungs-Reitern. Schritt 98: NICHT im Reiter „Gesichter“ - „Start“ dort startete
# den Tagging-Lauf, der Nutzer erwartete die Gesichtserkennung (der Reiter hat eigene Knöpfe).
MIT_STARTLEISTE = [r for r in REITER[:5] if r != "Gesichter"]
NUR_GUI = {"PROBELAUF_AKTIV", "EXIFTOOL_ORDNER"}
# Anzeigefilter im Reiter "Sicherungen"
ANZEIGE_ALLE, ANZEIGE_MIT_FOTO, ANZEIGE_OHNE_FOTO = "Alle", "Nur mit Foto", "Nur ohne Foto (verwaist)"
ANSICHT_LAEUFE, ANSICHT_FOTOS = "Läufe", "Einzelne Fotos"
MINIMUM = {"PROBELAUF_ANZAHL": 1, "GEO_MAX_FEHLER": 0, "MAX_VORLAGE_TAGS": 0, "MAX_BILDSEITE": 0,
           "KI_MIN_TAGS": 0, "KI_MAX_TAGS": 0, "MAX_ANTWORT_TOKENS": 0, "KI_TIMEOUT": 10, "KI_MAX_FEHLER_FOLGE": 0,
           "UNSCHAERFE_GRENZE": 0, "GESICHT_MIN_PX": 40, "GESICHT_MIN_SCHAERFE": 0,
           "GESICHT_VORSCHLAEGE": -2, "GESICHT_GRUPPIERUNG": -2}
MAXIMUM = {"GESICHT_VORSCHLAEGE": 2, "GESICHT_GRUPPIERUNG": 2}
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
        if schluessel in MAXIMUM and zahl > MAXIMUM[schluessel]:
            raise ValueError(f"{name}: höchstens {MAXIMUM[schluessel]}")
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


LADE_FEHLER = ""      # Schritt 72: Meldung für die Oberfläche, wenn die Einstellungsdatei nicht lesbar war


def lade_einstellungen(pfad=None):
    """Gespeicherte Einstellungen (sonst Standardwerte). Schritt 72: Eine beschädigte Datei wird nicht mehr still
    übergangen - sie wird als „…defekt_DATUM.json“ aufbewahrt (sonst überschriebe das nächste Speichern sie) und
    LADE_FEHLER nennt den Grund; die Oberfläche zeigt ihn beim Start an."""
    global LADE_FEHLER
    LADE_FEHLER = ""
    werte = dict(STANDARD)
    datei = pfad or einstellungs_datei()
    try:
        with open(datei, encoding="utf-8") as f:
            gespeichert = json.load(f)
        if not isinstance(gespeichert, dict):
            raise ValueError("kein gültiger Inhalt")
    except FileNotFoundError:
        return werte                                        # erster Start
    except (OSError, ValueError) as e:
        kopie = os.path.splitext(datei)[0] + time.strftime("_defekt_%Y-%m-%d_%H-%M-%S.json")
        try:
            shutil.copy2(datei, kopie)
            wo = f"Die Datei wurde aufbewahrt als:\n{kopie}"
        except OSError:
            wo = f"Die Datei liegt unter:\n{datei}"
        LADE_FEHLER = (f"Die gespeicherten Einstellungen konnten nicht gelesen werden ({e}). Es gelten die "
                       f"Standardwerte.\n\n{wo}\n\nÜber „Einstellungen ▾ → Automatische Sicherungen öffnen“ lässt "
                       "sich ein früherer Stand mit „Einstellungen laden …“ zurückholen.")
        return werte
    try:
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
    except Exception as e:                             # Umstellung alter Stände: gelesene Werte bleiben gültig
        LADE_FEHLER = (f"Einstellungen geladen, aber die Umstellung von einer älteren Version war nicht ganz möglich "
                       f"({e}). Bitte die Reiter kurz prüfen.")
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


def programm_exe():
    """Pfad der laufenden Foto_tagger.exe - None beim Start aus Python (dort keine Desktop-Verknüpfung)."""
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


SYMBOL_DATEI = "Foto_tagger.ico"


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
# Schritt 73: Die Release-Notes erscheinen nur noch als Textdatei (ab V26.11.20); ältere PDFs werden weiter gefunden.
DOKUMENT_ENDUNGEN = {"Anleitung_Foto_tagger": ("pdf",), "Release_Notes_Foto_tagger": ("txt", "pdf")}


def finde_dokument(praefix):
    """Anleitung (PDF) bzw. Release-Notes (TXT): neben der EXE (Windows-ZIP) oder eine Ebene darüber (EXE in
    "dist"). Bevorzugt die Datei zur laufenden Version, sonst die neueste. None, wenn keine da ist."""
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


def bereinigen_vorschlag(ordner):
    """Schritt 99 (nur lesend): Wie viele NOCH NIE GETAGGTE Bild-/Videodateien würde „Ordner bereinigen“ umbenennen?
    Schritt 100: je Foto geprüft - es zählt nur, wer in keinem KI-Protokoll (im Ordner der Datei oder darüber) steht.
    Vorher galt der ganze Ordner als getaggt, sobald darüber irgendein KI-Protokoll lag (z. B. von einem Lauf über den
    Oberordner) - dann kam der Tipp nie. Ohne Inhaltsvergleich, damit die Rückfrage schnell kommt."""
    geladen, oberhalb = {}, {}

    def schluessel(o):                                     # KI-Protokoll eines Ordners: Menge der Schlüssel
        if o not in geladen:
            p = os.path.join(o, db.PROTOKOLL)
            try:
                with open(p, encoding="utf-8") as f:
                    daten = json.load(f)
                geladen[o] = {os.path.normcase(k) for k in (daten if isinstance(daten, dict) else {})}
            except (OSError, ValueError):
                geladen[o] = set()
        return geladen[o]

    def protokoll_ordner(o):                               # Ordner mit KI-Protokoll: o selbst und alle darüber
        if o not in oberhalb:
            oben = os.path.dirname(o)
            darueber = protokoll_ordner(oben) if oben != o else []
            oberhalb[o] = ([o] if os.path.isfile(os.path.join(o, db.PROTOKOLL)) else []) + darueber
        return oberhalb[o]

    try:
        anzahl = 0
        for wurzel, unterordner, dateien in os.walk(os.path.abspath(ordner)):
            unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))]
            for d in dateien:
                basis, ext = os.path.splitext(d)
                if ext.lower() not in db.BILD_VIDEO or db.SYNC_KONFLIKT.search(basis) \
                        or db.neuer_basisname(basis)[0] + ext == d:
                    continue
                voll = os.path.join(wurzel, d)
                if not any(os.path.normcase(os.path.relpath(voll, po)) in schluessel(po)
                           for po in protokoll_ordner(wurzel)):
                    anzahl += 1
        return anzahl
    except Exception:
        return 0


def lern_ergebnis(gelesen, zu_lernen, gesamt, personen):
    """Schritt 111: Ergebniszeile von „Namen lernen“ - nennt die WIRKLICH gelesenen Fotos (vorher stand beim Stoppen
    „3.135 Fotos neu gelesen“, obwohl kein Foto gelesen war)."""
    z = ft_zahlen.zahl
    text = f"Lernsammlung {z(gesamt)} Gesichter von {z(personen)} Personen"
    if zu_lernen is None:
        return text + " (gestoppt beim Einlesen der digiKam-Namen – nichts geändert)."
    if gelesen < zu_lernen:
        return text + f" ({z(gelesen)} von {z(zu_lernen)} Fotos gelesen – gestoppt, beim nächsten Mal geht es weiter)."
    if not zu_lernen:
        return text + " (keine neuen oder geänderten Fotos)."
    return text + f" ({z(gelesen)} Fotos neu gelesen)."


def ordner_angaben_hinweis_start(ordner):
    """Schritt 114: Zeile für die Start-Rückfrage, wenn Ordner-Angaben gelten (sonst leer)."""
    try:
        liste = ft_ordnerangaben.ordner_angaben_liste(ordner)
    except OSError:
        return ""
    if not liste:
        return ""
    z = ft_zahlen.zahl
    if len(liste) == 1:
        a = liste[0][1]
        teile = ([f"feste Tags {', '.join(a['tags'])}"] if a["tags"] else []) + \
            ([f"Ort {ft_ordnerangaben.ordner_angaben_ort_text(a)}"] if ft_ordnerangaben.ordner_angaben_ort(a) else [])
        return "\nOrdner-Angaben: " + "; ".join(teile)
    return f"\nOrdner-Angaben: {z(len(liste))} Ordner mit festen Tags/Ort (Knopf „Ordner-Angaben“)"


def gesichter_hinweis_start():
    """Schritt 110: Zeile für die Start-Rückfrage (nur schreibende Läufe) - werden Gesichter mitgesucht?"""
    if not ft.GESICHTER_IM_LAUF:
        return "Gesichter: werden nicht mitgesucht"
    ok, grund = ft_gesichter.verfuegbar()
    if not ok:
        return f"Gesichter: werden nicht gesucht – Gesichtserkennung nicht verfügbar ({grund})"
    return ("Gesichter: werden nach dem Taggen mitgesucht (Namen kommen erst in die Fotos, wenn Sie sie im "
            "Fenster „Gesichter“ bestätigen und schreiben)")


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
        teile.append(f"Bitte ansehen: {ft_zahlen.zahl(info['ansehen'])} Foto(s) – mit Vorschau unter „Problemfotos "
                     f"ansehen“, die Liste mit Grund steht auch am Ende der Ausgabe." if modus == "normal" else
                     f"Bitte ansehen: {ft_zahlen.zahl(info['ansehen'])} Foto(s) – die Liste mit Grund steht am Ende "
                     f"der Ausgabe.")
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
    if info.get("ortsdaten"):                                         # Schritt 83
        teile.append(info["ortsdaten"])
    if info.get("rechtschreibung"):                                   # Schritt 79
        teile.append(info["rechtschreibung"])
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


def plan_umfang(plan):
    """Schritt 104: Umfang eines Umbenennungsplans in Worten - Verschieben von Videos ausdrücklich genannt."""
    videos = sum(1 for z in plan if db.ist_verschoben(z))
    rest = len(plan) - videos
    teile = []
    if rest:
        teile.append(f"{ft_zahlen.zahl(rest)} Datei(en) werden umbenannt")
    if videos:
        teile.append(f"{ft_zahlen.zahl(videos)} Video(s) werden in den Ordner „{db.VIDEO_ORDNER}“ VERSCHOBEN "
                     f"(Unterordner-Struktur bleibt)")
    return ", ".join(teile) + "."


def gesichter_hinweis_umbenennen(ordner, plan):
    """Schritt 93: Zusatz für die Rückfrage vor dem Umbenennen, wenn umzubenennende Fotos schon Gesichter-Daten
    haben (die hängen am Dateinamen und werden NICHT umgestellt - bewusst, Bereinigen gehört an den Anfang)."""
    fotos = [os.path.join(z["Ordner"], z["Alt"]) for z in plan
             if z.get("Alt") and not (z.get("Grund") or "").startswith("Bericht")]
    try:
        mit_daten, mit_entsch = ft_gesichter.betroffene_fotos(fotos)
    except Exception:
        return ""
    if not mit_daten:
        return ""
    text = (f"\n\nACHTUNG – Gesichter können dabei nicht berücksichtigt werden: {ft_zahlen.zahl(mit_daten)} dieser "
            f"Fotos wurden schon nach Gesichtern durchsucht. Nach dem Umbenennen gelten sie als neue Fotos und werden "
            f"neu durchsucht.")
    if mit_entsch:
        text += (f" Bei {ft_zahlen.zahl(mit_entsch)} Foto(s) gehen Entscheidungen verloren, die noch nicht in die "
                 f"Fotos geschrieben sind (bestätigte Namen, Ignorieren, Kein Gesicht, Später) – vorher im Fenster "
                 f"„Gesichter“ „In Fotos schreiben“.")
    return text + " Schon geschriebene Namen bleiben erhalten."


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
class RollSeite(ttk.Frame):
    """Reiterseite mit senkrechtem Rollbalken, der nur erscheint, wenn der Inhalt nicht ganz hineinpasst (Schritt 78).
    Inhalt kommt in .inhalt; die Seite verlangt so viel Höhe wie der Inhalt - ist Platz, sieht sie aus wie vorher."""

    def __init__(self, eltern, padding=0):
        super().__init__(eltern)
        grund = ttk.Style().lookup("TFrame", "background") or None
        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0, **({"background": grund} if grund else {}))
        self.balken = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.balken.set)
        self.inhalt = ttk.Frame(self.canvas, padding=padding)
        self._fenster = self.canvas.create_window(0, 0, window=self.inhalt, anchor="nw")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.inhalt.bind("<Configure>", self._inhalt_geaendert)
        self.canvas.bind("<Configure>", self._groesse_anpassen)
        if not getattr(eltern.winfo_toplevel(), "_rollrad", False):     # Mausrad einmal je Fenster anmelden
            eltern.winfo_toplevel()._rollrad = True
            self.bind_all("<MouseWheel>", RollSeite._rad, add="+")

    def _inhalt_geaendert(self, _e=None):
        b, h = self.inhalt.winfo_reqwidth(), self.inhalt.winfo_reqheight()
        if int(self.canvas.cget("width")) != b or int(self.canvas.cget("height")) != h:
            self.canvas.configure(width=b, height=h)
        self._groesse_anpassen()

    def _groesse_anpassen(self, _e=None):
        breite, hoehe = self.canvas.winfo_width(), self.canvas.winfo_height()
        noetig = self.inhalt.winfo_reqheight()
        if breite > 1:                               # passt der Inhalt nicht: natürliche Höhe (0), sonst ausfüllen
            self.canvas.itemconfigure(self._fenster, width=breite, height=hoehe if hoehe > noetig else 0)
        self.canvas.configure(scrollregion=(0, 0, max(1, breite), max(hoehe, noetig)))
        self._gemessen = noetig
        self.after_idle(self._nachmessen)            # umbrechende Texte ändern die Höhe erst nach dem Layout
        zu_klein = hoehe > 1 and noetig > hoehe + 1
        if zu_klein and not self.balken.winfo_ismapped():
            self.balken.grid(row=0, column=1, sticky="ns")
        elif not zu_klein and self.balken.winfo_ismapped():
            self.balken.grid_remove()
            self.canvas.yview_moveto(0)

    def _nachmessen(self):
        try:
            if self.inhalt.winfo_reqheight() != getattr(self, "_gemessen", None):
                self._inhalt_geaendert()
        except tk.TclError:
            pass

    def rollbar(self):
        return bool(self.balken.winfo_ismapped())

    @staticmethod
    def _rad(e):
        """Mausrad über einer Reiterseite rollt sie - außer über Elementen, die selbst rollen (Textfelder, Listen)."""
        try:
            w = e.widget.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError, AttributeError):
            return
        selbst_rollend = w is not None and w.winfo_class() in ("Text", "Treeview", "Listbox", "TCombobox")
        while w is not None and not isinstance(w, RollSeite):
            w = w.master
        if w is None or selbst_rollend or not w.rollbar():
            return
        w.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")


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


def problemfotos_merken(liste):
    """Vor „Alte Berichte aufräumen“ (Schritt 69): Ordner, deren Problemfotos bisher nur in den Berichten stehen
    (noch keine _Foto_tagger_Problemfotos.json), bekommen die Datei - sonst gingen die Befunde verloren."""
    for ordner in sorted({z["Ordner"] for z in liste if db.AUSWERTUNG.fullmatch(z["Datei"])}):
        if not os.path.exists(ft.datei_pfad(ordner)):
            daten = ft.nach_lauf(ordner, [])
            if daten is not None and os.path.exists(ft.datei_pfad(ordner)):
                print(f"Problemfotos aus den Berichten gemerkt ({ft_zahlen.zahl(len(daten['fotos']))}): {ordner}")


def im_explorer_zeigen(pfade):
    """Ordner im Explorer öffnen und die Fotos MARKIEREN (Schritt 69). 'explorer /select,…' als Argumentliste
    öffnete beim Nutzer nur den Ordner - daher die Windows-Funktion SHOpenFolderAndSelectItems; nur Fotos aus dem
    Ordner des ersten werden gemeinsam markiert. Notlösung: ein einziger Befehl mit Pfad in Anführungszeichen."""
    pfade = [os.path.normpath(p) for p in pfade]
    if not pfade:
        return
    if os.name != "nt":
        oeffne(os.path.dirname(pfade[0]))
        return
    import ctypes
    try:
        shell32, ole32 = ctypes.windll.shell32, ctypes.windll.ole32
        ole32.CoInitialize(None)
        parse = shell32.SHParseDisplayName
        parse.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_ulong,
                          ctypes.c_void_p]
        zeigen = shell32.SHOpenFolderAndSelectItems
        zeigen.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p), ctypes.c_ulong]
        ordner = os.path.dirname(pfade[0])
        ordner_pidl = ctypes.c_void_p()
        if parse(ordner, None, ctypes.byref(ordner_pidl), 0, None):
            raise OSError("Ordner nicht gefunden")
        kinder = []
        for p in pfade:
            if os.path.dirname(p) == ordner:
                pidl = ctypes.c_void_p()
                if not parse(p, None, ctypes.byref(pidl), 0, None):
                    kinder.append(pidl)
        feld = (ctypes.c_void_p * max(len(kinder), 1))(*[k.value for k in kinder])
        ergebnis = zeigen(ordner_pidl, len(kinder), feld, 0)
        for pidl in kinder + [ordner_pidl]:
            ole32.CoTaskMemFree(pidl)
        if ergebnis:
            raise OSError(f"Fehler {ergebnis}")
    except Exception:
        subprocess.Popen(f'explorer /select,"{pfade[0]}"')


def kurzname(name, laenge=16):
    """Name für Kacheln: „Anna Muster“ -> „Anna M.“ (Klammerzusätze zählen nicht)."""
    if len(name) <= laenge:
        return name
    teile = [t for t in name.split() if not t.startswith("(")] or name.split()
    k = f"{teile[0]} {teile[-1][0]}." if len(teile) > 1 else name
    return k if len(k) <= laenge else k[:laenge - 1] + "…"


def personenbild_pfad(name):
    return os.path.join(ft_gesichter.daten_ordner(), "personen_bilder",
                        hashlib.sha1(name.encode("utf-8")).hexdigest()[:16] + ".jpg")


class GesichterFenster:
    """Fenster „Gesichter“ (Schritt 71; Vorlage: Prototyp gesichter_fenster_prototyp.py, vom Nutzer erprobt).
    Links Gruppen (Vorschläge je Person, Unbekannte, Prüfen/Vorhanden, Später, Bestätigt, Ignoriert, Kein Gesicht),
    Mitte die Gesichter der Gruppe, rechts Vorschau mit allen Namen, Aktionen, Rückgängig und „In Fotos schreiben“.
    Nach jeder Entscheidung werden die Vorschläge neu berechnet; die offene Gruppe bleibt stehen („neu“-Markierung)."""
    VH = 290
    GROESSEN = (("Klein", 80), ("Mittel", 120), ("Groß", 160))
    BLAU, AKTIV, GRUEN, ORANGE, GRAU = "#1f4e9a", "#1e88e5", "#2e7d32", "#b26a00", "#777777"

    def __init__(self, app, od):
        self.app, self.od = app, od
        self.vs = ft_gesichter.Vorschlaege(od)
        self.fenster = top = tk.Toplevel(app.root)
        top.title(f"Gesichter – {os.path.basename(od.ordner)}")
        top.geometry("1380x860")
        top.protocol("WM_DELETE_WINDOW", self.schliessen)          # Schritt 88: Rückfrage bei offenen Namen
        st = ttk.Style(top)
        st.configure("Titel.TLabel", foreground=self.BLAU, font=("Segoe UI", 10, "bold"))
        st.configure("Haupt.TButton", font=("Segoe UI", 10, "bold"))
        st.configure("Gesichter.Treeview", rowheight=int(top.winfo_fpixels("0.32i")), font=("Segoe UI", 9))
        self.gruppe, self.ansicht, self.vorher = None, [], {}
        self.markiert, self.aktiv, self.anker = set(), None, None
        self.bilder, self.pbilder, self.kachel_pos = {}, {}, {}
        self.vorschau_cache = (None, None)
        self.gross, self.zug, self.spalten = None, None, 1
        self.kgr = tk.IntVar(value=120)
        self.baue()
        self.liste_fuellen()
        erste = next((s for s, t, ks in self.gruppen_liste if ks), None)
        if erste:
            self.oeffne_gruppe(erste)

    # ---------- Aufbau
    def baue(self):
        top = self.fenster
        kopf = ttk.Frame(top, padding=(10, 6)); kopf.pack(fill="x")
        ttk.Label(kopf, text="Gesichter", style="Titel.TLabel").pack(side="left")
        self.l_offen = ttk.Label(kopf, text=""); self.l_offen.pack(side="left", padx=16)
        # Schritt 119: sichtbarer Weg hinaus (vorher nur das Fensterkreuz) - fragt wie das Kreuz bei offenen Namen nach
        b = ttk.Button(kopf, text="Schließen", command=self.schliessen)
        b.pack(side="right", padx=(6, 0))
        Hinweis(b, "Fenster schließen. Sind bestätigte Namen noch nicht geschrieben, kommt vorher eine Rückfrage "
                   "(jetzt schreiben, später – bleibt gespeichert – oder abbrechen).")
        self.b_schliessen = b                                      # für Tests
        b = ttk.Button(kopf, text="Einstellungen …", command=self.einstellungen)
        b.pack(side="right")
        Hinweis(b, "Mindestgröße, Schärfe, Vorschläge und Gruppierung stehen im Reiter „Gesichter“ des Hauptfensters. "
                   "Nach einer Änderung hier „Neu einlesen“.")
        b = ttk.Button(kopf, text="Neu einlesen", command=self.neu_laden)
        b.pack(side="right", padx=6)
        Hinweis(b, "Einstellungen aus dem Reiter „Gesichter“ übernehmen und alles neu berechnen.")
        ttk.Separator(top).pack(fill="x")

        pw = ttk.PanedWindow(top, orient="horizontal"); pw.pack(fill="both", expand=True)
        links = ttk.Frame(pw, padding=6); mitte = ttk.Frame(pw, padding=6); rechts = ttk.Frame(pw, padding=6)
        pw.add(links, weight=0); pw.add(mitte, weight=1); pw.add(rechts, weight=0)

        ttk.Label(links, text="Gruppen", style="Titel.TLabel").pack(anchor="w")
        self.baum = ttk.Treeview(links, show="tree", selectmode="browse", height=24, style="Gesichter.Treeview")
        self.baum.column("#0", width=int(top.winfo_fpixels("2.8i")))
        self.baum.pack(fill="both", expand=True, pady=(4, 0))
        self.baum.bind("<<TreeviewSelect>>", self.baum_gewaehlt)
        self.baum.tag_configure("kopf", foreground=self.BLAU, font=("Segoe UI", 9, "bold"))
        self.baum.tag_configure("grau", foreground="#888")
        self.baum.tag_configure("pruefen", foreground="#c62828")

        k = ttk.Frame(mitte); k.pack(fill="x")
        self.l_pbild = ttk.Label(k); self.l_pbild.pack(side="left", padx=(0, 6))
        self.l_gruppe = ttk.Label(k, text="", style="Titel.TLabel"); self.l_gruppe.pack(side="left")
        k2 = ttk.Frame(mitte); k2.pack(fill="x", pady=(4, 0))
        ttk.Button(k2, text="Alle markieren   [Strg+A]", command=self.alle_markieren).pack(side="left")
        ttk.Button(k2, text="Auswahl aufheben", command=self.auswahl_aufheben).pack(side="left", padx=6)
        self.b_pbild = ttk.Button(k2, text="Als Personenbild", command=self.bild_vom_aktiven)
        self.b_pbild.pack(side="left")
        self.t_pbild = Hinweis(self.b_pbild, "Das aktive Gesicht wird das Bild der Person.")
        self.l_info = ttk.Label(k2, text="", foreground="#666"); self.l_info.pack(side="left", padx=8)
        for text, wert in reversed(self.GROESSEN):
            ttk.Radiobutton(k2, text=text, value=wert, variable=self.kgr,
                            command=lambda: (self.zeichne_kacheln(), self.cv.focus_set())).pack(side="right")
        ttk.Label(k2, text="Bildgröße:", foreground="#666").pack(side="right", padx=(10, 2))
        k3 = ttk.Frame(mitte); k3.pack(fill="x", pady=(4, 0))
        self.b_alle_ign = ttk.Button(k3, text="Alle übrigen Unbekannten ignorieren …",
                                     command=self.alle_unbekannten_ignorieren)
        Hinweis(self.b_alle_ign, "Ignoriert alle offenen Gesichter OHNE Vorschlag (Gruppen „Unbekannt“ und "
                                 "„Einzelne“) auf einmal – für Feste mit vielen fremden Leuten. Rückgängig geht.")
        rahmen = ttk.Frame(mitte); rahmen.pack(fill="both", expand=True, pady=(4, 0))
        self.cv = tk.Canvas(rahmen, bg="white", highlightthickness=1, highlightbackground="#ccc")
        sb = ttk.Scrollbar(rahmen, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.cv.pack(side="left", fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: self.zeichne_kacheln())
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(-e.delta // 120, "units"))
        self.cv.bind("<ButtonPress-1>", self.maus_runter)
        self.cv.bind("<B1-Motion>", self.maus_zieht)
        self.cv.bind("<ButtonRelease-1>", self.maus_hoch)
        self.cv.bind("<Double-Button-1>", lambda e: self.grossansicht())
        self.cv.bind("<Button-3>", self.rechtsklick)
        self.l_hinweis = ttk.Label(mitte, foreground="#666", text="")
        self.l_hinweis.pack(anchor="w", pady=(4, 0))

        unten = ttk.Frame(rechts); unten.pack(side="bottom", fill="x")
        self.b_schreiben = tk.Button(unten, text="In Fotos schreiben", font=("Segoe UI", 11, "bold"), relief="flat",
                                     command=self.schreiben, pady=6)
        self.b_schreiben.pack(side="bottom", fill="x")
        Hinweis(self.b_schreiben, "Schreibt alle bestätigten Namen als Gesichtsbereich und Personen-Tag in die Fotos – "
                                  "so, wie digiKam sie liest. Mit Sicherung: rückgängig im Reiter „Sicherungen“.")
        ttk.Separator(unten).pack(side="bottom", fill="x", pady=6)
        self.b_zurueck = ttk.Button(unten, text="Rückgängig", command=self.rueckgaengig)
        self.b_zurueck.pack(side="bottom", fill="x")
        self.vorschau = tk.Canvas(rechts, width=440, height=self.VH, bg="#eee", highlightthickness=0, cursor="hand2")
        self.vorschau.pack()
        self.vorschau.bind("<Button-1>", lambda e: self.grossansicht())
        Hinweis(self.vorschau, "Klick: ganzes Foto groß – dort gehen alle Tasten, ein Klick auf ein anderes Gesicht "
                               "wählt es aus.")
        self.l_foto = ttk.Label(rechts, text="", foreground="#555", wraplength=440, justify="left")
        self.l_foto.pack(anchor="w", pady=(4, 2))
        self.l_vorschlag = ttk.Label(rechts, text="", wraplength=440, justify="left")
        self.l_vorschlag.pack(anchor="w", pady=(0, 6))
        self.knoepfe = {}
        for schl, text, taste, tip, stil in (
                ("ok", "Bestätigen", "Enter", "", "Haupt.TButton"),
                ("anders", "Anderer Name …", "N", "Einen bekannten Namen aus der Liste wählen.", "TButton"),
                ("neu", "Neuer Name …", "Strg+N", "Person ist noch nicht bekannt: Namen eintippen.", "TButton"),
                ("behalten", "digiKam-Namen behalten", "B", "Der vorhandene Name stimmt – nicht mehr vorlegen.",
                 "TButton"),
                ("spaeter", "Später", "S", "Name gerade nicht bekannt, aber wichtig – wird wieder vorgelegt "
                                           "(zählt als offen).", "TButton"),
                ("ignoriert", "Ignorieren (nicht zuordnen)", "I", "Echtes Gesicht, aber unwichtig (zufällig erwischt, "
                                                                  "Bild an der Wand …) – wird nie wieder vorgelegt.",
                 "TButton"),
                ("kein", "Kein Gesicht (Fehlerkennung)", "K", "Der Gesichtsfinder hat sich geirrt – der Fund wird "
                                                              "gemerkt und nicht mehr gezeigt.", "TButton"),
                ("offen", "Wieder offen", "O", "Entscheidung zurücknehmen (in Später/Bestätigt/Ignoriert/Kein Gesicht).",
                 "TButton")):
            b = ttk.Button(rechts, text=text, style=stil, command=lambda s=schl: self.aktion(s))
            b.pack(fill="x", pady=2, ipady=4 if schl == "ok" else 0)
            self.knoepfe[schl] = (b, text, taste, Hinweis(b, tip))
        ttk.Label(rechts, text="Rahmen aufziehen oder Strg/Umschalt+Klick markiert mehrere. Esc schließt.",
                  foreground="#777", wraplength=440).pack(anchor="w", pady=(6, 0))
        ttk.Separator(top).pack(fill="x")
        ttk.Label(top, text="Alles lokal auf diesem Rechner. Die Gesichts-Fingerabdrücke bleiben in Ihrem Benutzerordner "
                            "und lassen sich im Reiter „Gesichter“ jederzeit löschen.",
                  foreground="#666", padding=(10, 3)).pack(anchor="w")
        self.tasten_binden(top)

    def tasten_binden(self, w):
        for taste, fn in (("<Return>", lambda: self.aktion("ok")), ("n", lambda: self.aktion("anders")),
                          ("<Control-n>", lambda: self.aktion("neu")), ("s", lambda: self.aktion("spaeter")),
                          ("i", lambda: self.aktion("ignoriert")), ("k", lambda: self.aktion("kein")),
                          ("o", lambda: self.aktion("offen")), ("b", lambda: self.aktion("behalten")),
                          ("<space>", self.markiere_aktiv), ("<Control-a>", self.alle_markieren),
                          ("<Control-z>", self.rueckgaengig),
                          ("<Left>", lambda: self.bewege(-1)), ("<Right>", lambda: self.bewege(1)),
                          ("<Up>", lambda: self.bewege(-self.spalten)), ("<Down>", lambda: self.bewege(self.spalten))):
            w.bind(taste, lambda e, f=fn: self.taste(e, f))
        w.bind("<Escape>", lambda e: w.destroy())

    def taste(self, e, fn):
        if isinstance(e.widget, (tk.Entry, ttk.Entry)):
            return
        if e.widget.winfo_toplevel() not in (self.fenster, self.gross):
            return
        if isinstance(e.widget, ttk.Treeview) and e.keysym in ("Up", "Down"):
            return
        fn()
        return "break"

    # ---------- Daten
    def neu_laden(self):
        """Einstellungen übernehmen, Daten neu lesen (z. B. nach dem Schreiben) und alles neu berechnen."""
        fehler = uebernehme_einstellungen(self.app.werte())
        if fehler:
            messagebox.showerror(TITEL, "Bitte korrigieren:\n\n- " + "\n- ".join(fehler), parent=self.fenster)
            return
        self.od.lade()
        self.vs = ft_gesichter.Vorschlaege(self.od)
        g = self.gruppe
        self.liste_fuellen()
        if not any(s == g for s, t, ks in self.gruppen_liste):
            g = next((s for s, t, ks in self.gruppen_liste if ks), None)
        if g:
            self.oeffne_gruppe(g)

    def einstellungen(self):
        self.app.reiter.select(REITER.index("Gesichter"))
        self.app.root.lift()

    # ---------- Gruppenliste
    def liste_fuellen(self):
        vs = self.vs
        self.gruppen_liste = vs.gruppen()
        self.baum.delete(*self.baum.get_children())
        abschnitt = None
        for schl, titel, ks in self.gruppen_liste:
            neu = {"v": "Vorschläge", "u": "Unbekannt", "e": "Unbekannt", "pruefen": "Schon in digiKam benannt",
                   "vorhanden": "Schon in digiKam benannt"}.get(schl[0], "Erledigt / zurückgestellt")
            if neu != abschnitt:
                abschnitt = neu
                self.baum.insert("", "end", iid=f"#{neu}", text=neu, tags=("kopf",), open=True)
            tags = ("grau",) if schl[0] in ("ignoriert", "kein", "vorhanden") else \
                (("pruefen",) if schl[0] == "pruefen" and ks else ())
            bild = self.personenbild(titel, 22) if schl[0] == "v" else None
            self.baum.insert(f"#{neu}", "end", iid=repr(schl), text=f" {titel}  ({ft_zahlen.zahl(len(ks))})",
                             tags=tags, **({"image": bild} if bild else {}))
        if self.gruppe and self.baum.exists(repr(self.gruppe)):
            self.baum.selection_set(repr(self.gruppe))
        n, f = vs.offen_zahl()
        self.l_offen.configure(text=f"Offen: {ft_zahlen.zahl(n)} Gesichter in {ft_zahlen.zahl(f)} Fotos" if n
                               else "Fertig – alle Gesichter erledigt")
        z = len(vs.zu_schreiben())
        self.b_schreiben.configure(text=f"In Fotos schreiben ({ft_zahlen.zahl(z)})",
                                   bg="#2e7d32" if z else "#e0e0e0", fg="white" if z else "#888",
                                   activebackground="#256628" if z else "#e0e0e0")
        if self.od.rueck:
            self.b_zurueck.configure(text=f"Rückgängig: {self.od.rueck[-1]['text']}   [Strg+Z]")
            self.b_zurueck.state(["!disabled"])
        else:
            self.b_zurueck.configure(text="Rückgängig   [Strg+Z]"); self.b_zurueck.state(["disabled"])

    def baum_gewaehlt(self, _):
        sel = self.baum.selection()
        if not sel or sel[0].startswith("#"):
            return
        schl = ast.literal_eval(sel[0])
        if schl != self.gruppe:
            self.oeffne_gruppe(schl)

    def oeffne_gruppe(self, schl, aktiv=None):
        self.gruppe = schl
        eintrag = next((g for g in self.gruppen_liste if g[0] == schl), None)
        self.ansicht = list(eintrag[2]) if eintrag else []
        self.vorher = {k: (str(self.vs.p1[k]), self.vs.stufe(k)) for k in self.ansicht}
        self.markiert = set()
        self.aktiv = aktiv if aktiv in self.ansicht else (self.ansicht[0] if self.ansicht else None)
        self.anker = self.aktiv
        if self.baum.exists(repr(schl)):
            self.baum.selection_set(repr(schl)); self.baum.see(repr(schl))
        self.cv.yview_moveto(0)
        self.zeichne_kacheln(); self.zeige_aktiv()
        self.cv.focus_set()

    # ---------- Personenbilder
    def personenbild(self, name, groesse=48):
        schl = (name, groesse)
        if schl not in self.pbilder:
            pfad = personenbild_pfad(name)
            if not os.path.exists(pfad):                     # Ersatz: ein Gesicht dieser Person aus dem Ordner
                k = next((k for k in range(len(self.vs.ids)) if self.vs.name_von(k) == name), None)
                if k is None:
                    return None
                pfad = self.od.ausschnitt_pfad(self.vs.ids[k])
                if not os.path.exists(pfad):
                    return None
            img = Image.open(pfad); img.thumbnail((groesse, groesse))
            self.pbilder[schl] = ImageTk.PhotoImage(img)
        return self.pbilder[schl]

    def name_fuer_bild(self, k):
        n = self.vs.name_von(k)
        if n:
            return n
        if self.gruppe and self.gruppe[0] == "v":
            return self.gruppe[1]
        return str(self.vs.p1[k]) if self.vs.stufe(k) != "keine" else None

    def bild_vom_aktiven(self):
        if self.aktiv is not None and self.name_fuer_bild(self.aktiv):
            self.bild_setzen(self.aktiv, self.name_fuer_bild(self.aktiv))

    def rechtsklick(self, e):
        k = self.kachel_bei(e)
        if k is None:
            return
        name = self.name_fuer_bild(k)
        menue = tk.Menu(self.fenster, tearoff=0)
        if name:
            menue.add_command(label=f"Als Bild für „{name}“ verwenden", command=lambda: self.bild_setzen(k, name))
        else:
            menue.add_command(label="Erst einen Namen zuweisen, dann als Personenbild verwenden", state="disabled")
        menue.add_command(label="Foto öffnen", command=lambda: oeffne(self.od.voll(self.vs.foto[k])))
        menue.add_command(label="Im Explorer zeigen", command=lambda: im_explorer_zeigen([self.od.voll(self.vs.foto[k])]))
        menue.tk_popup(e.x_root, e.y_root)

    def bild_setzen(self, k, name):
        os.makedirs(os.path.dirname(personenbild_pfad(name)), exist_ok=True)
        img = Image.open(self.od.ausschnitt_pfad(self.vs.ids[k])); img.thumbnail((96, 96))
        img.save(personenbild_pfad(name), quality=88)
        for s in [s for s in self.pbilder if s[0] == name]:
            del self.pbilder[s]
        self.liste_fuellen(); self.knoepfe_beschriften()

    # ---------- Kacheln
    def wort(self, k):
        st = self.vs.stufe(k)
        return {"hoch": ("sicher", self.GRUEN), "mittel": ("bitte prüfen", self.ORANGE)}.get(st, ("unbekannt", self.GRAU))

    def kachel_texte(self, k):
        vs, g = self.vs, (self.gruppe[0] if self.gruppe else "")
        st = vs.status(k)
        komma = lambda x: f"{x:.2f}".replace(".", ",")
        if g == "pruefen":
            _, wer, s, eigen = vs.verdacht(k)
            return f"{kurzname(wer)}?", self.ORANGE, f"digiKam: {kurzname(str(vs.vorh[k]), 13)}"
        if st == "name":
            return kurzname(self.od.entsch[vs.ids[k]]["n"]), self.GRUEN, "bestätigt"
        if st in ("vorhanden", "behalten"):
            return kurzname(str(vs.vorh[k])), self.GRUEN, "aus digiKam"
        if vs.stufe(k) == "keine":
            return "unbekannt", self.GRAU, komma(vs.s1[k]) if vs.s1[k] > -1 else ""
        wort, farbe = self.wort(k)
        if g == "v" and str(vs.p1[k]) == self.gruppe[1]:
            return wort, farbe, komma(vs.s1[k])
        return kurzname(str(vs.p1[k])) + "?", farbe, f"{wort} · {komma(vs.s1[k])}"

    def zeichne_kacheln(self):
        cv = self.cv
        cv.delete("all")
        breite = max(1, cv.winfo_width() - 10)
        K = self.kgr.get()
        kw, kh = max(K, 100) + 20, K + 58
        self.spalten = max(1, breite // kw)
        self.kachel_pos = {}
        for n, k in enumerate(self.ansicht):
            x, y = 6 + (n % self.spalten) * kw, 6 + (n // self.spalten) * kh
            self.kachel_pos[k] = (x, y, x + kw - 6, y + kh - 6)
            if (k, K) not in self.bilder:
                try:
                    img = Image.open(self.od.ausschnitt_pfad(self.vs.ids[k]))
                    f = K / max(img.size)
                    img = img.resize((max(1, round(img.width * f)), max(1, round(img.height * f))), Image.LANCZOS)
                    self.bilder[(k, K)] = ImageTk.PhotoImage(img)
                except OSError:
                    self.bilder[(k, K)] = None
            markiert, aktiv = k in self.markiert, k == self.aktiv
            if aktiv:
                cv.create_rectangle(x - 2, y - 2, x + kw - 4, y + kh - 4, outline=self.AKTIV, width=4,
                                    fill="#d6e6fb" if markiert else "white")
            else:
                cv.create_rectangle(x, y, x + kw - 6, y + kh - 6, outline=self.BLAU if markiert else "#ddd",
                                    width=2 if markiert else 1, fill="#e3edfa" if markiert else "white")
            if markiert:
                cv.create_text(x + kw - 14, y + 10, text="✓", fill=self.BLAU, font=("Segoe UI", 10, "bold"))
            if self.bilder[(k, K)]:
                cv.create_image(x + (kw - 6) // 2, y + 4 + K // 2, image=self.bilder[(k, K)])
            z1, f1, z2 = self.kachel_texte(k)
            cv.create_text(x + (kw - 6) // 2, y + K + 8, text=z1, fill=f1, font=("Segoe UI", 9), anchor="n")
            cv.create_text(x + (kw - 6) // 2, y + K + 30, text=z2, fill="#999", font=("Segoe UI", 8), anchor="n")
            if k in self.vorher and self.vs.status(k) in (None, "spaeter") and \
                    self.vorher[k] != (str(self.vs.p1[k]), self.vs.stufe(k)):
                cv.create_rectangle(x + 4, y + 4, x + 36, y + 20, fill="#ffb300", outline="")
                cv.create_text(x + 20, y + 12, text="neu", fill="black", font=("Segoe UI", 8, "bold"))
        reihen = (len(self.ansicht) + self.spalten - 1) // self.spalten
        cv.configure(scrollregion=(0, 0, breite, max(reihen * kh + 10, cv.winfo_height())))
        if not self.ansicht:
            cv.create_text(breite // 2, 60, text="Diese Gruppe ist leer – nächste Gruppe links wählen.", fill="#888",
                           font=("Segoe UI", 11))
        self.knoepfe_beschriften()

    def kachel_bei(self, e):
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        return next((k for k, (x0, y0, x1, y1) in self.kachel_pos.items() if x0 <= x <= x1 and y0 <= y <= y1), None)

    def maus_runter(self, e):
        self.cv.focus_set()
        self.zug = {"x": self.cv.canvasx(e.x), "y": self.cv.canvasy(e.y), "k": self.kachel_bei(e),
                    "strg": bool(e.state & 0x4), "umsch": bool(e.state & 0x1), "rahmen": None,
                    "vorher": set(self.markiert)}

    def maus_zieht(self, e):
        z = self.zug
        if not z:
            return
        x, y = self.cv.canvasx(e.x), self.cv.canvasy(e.y)
        if z["rahmen"] is None and abs(x - z["x"]) + abs(y - z["y"]) < 8:
            return
        x0, x1 = sorted((z["x"], x)); y0, y1 = sorted((z["y"], y))
        drin = {k for k, (a, b, c, d) in self.kachel_pos.items() if a < x1 and c > x0 and b < y1 and d > y0}
        self.markiert = (z["vorher"] | drin) if z["strg"] else drin
        self.zeichne_kacheln()
        z["rahmen"] = self.cv.create_rectangle(z["x"], z["y"], x, y, outline=self.BLAU, dash=(3, 2), width=1)
        if e.y > self.cv.winfo_height() - 10:
            self.cv.yview_scroll(1, "units")
        elif e.y < 10:
            self.cv.yview_scroll(-1, "units")

    def maus_hoch(self, e):
        z, self.zug = self.zug, None
        if not z:
            return
        if z["rahmen"] is not None:
            if self.markiert:
                self.aktiv = next(k for k in self.ansicht if k in self.markiert)
                self.anker = self.aktiv
            self.zeichne_kacheln(); self.zeige_aktiv()
            return
        k = z["k"]
        if k is None:
            return
        if z["umsch"] and self.anker in self.ansicht:
            a, b = sorted((self.ansicht.index(self.anker), self.ansicht.index(k)))
            self.markiert = set(self.ansicht[a:b + 1])
        elif z["strg"]:
            self.markiert ^= {k}; self.anker = k
        else:
            self.markiert = {k}; self.anker = k
        self.aktiv = k
        self.zeichne_kacheln(); self.zeige_aktiv()

    def markiere_aktiv(self):
        if self.aktiv is not None:
            self.markiert ^= {self.aktiv}
            self.zeichne_kacheln()

    def alle_markieren(self):
        self.markiert = set(self.ansicht); self.zeichne_kacheln()

    def auswahl_aufheben(self):
        self.markiert = set(); self.zeichne_kacheln()

    def bewege(self, d):
        if not self.ansicht:
            return
        n = self.ansicht.index(self.aktiv) if self.aktiv in self.ansicht else 0
        self.aktiv = self.ansicht[max(0, min(len(self.ansicht) - 1, n + d))]
        self.zeichne_kacheln(); self.zeige_aktiv(); self.sichtbar(self.aktiv)

    def sichtbar(self, k):
        pos = self.kachel_pos.get(k)
        if not pos:
            return
        h = float(self.cv.cget("scrollregion").split()[3]) or 1
        oben, unten = self.cv.canvasy(0), self.cv.canvasy(self.cv.winfo_height())
        if pos[1] < oben or pos[3] > unten:
            self.cv.yview_moveto(max(0, pos[1] - 10) / h)

    def ziele(self):
        if self.markiert:
            return [k for k in self.ansicht if k in self.markiert]
        return [self.aktiv] if self.aktiv is not None else []

    def vorschlaege_fuer(self, ks):
        vs = self.vs
        if self.gruppe and self.gruppe[0] == "pruefen":
            return {k: vs.verdacht(k)[1] for k in ks}
        return {k: str(vs.p1[k]) for k in ks if vs.stufe(k) != "keine" and vs.status(k) in (None, "spaeter")}

    def knoepfe_beschriften(self):
        ks = self.ziele()
        n = len(ks)
        g = self.gruppe[0] if self.gruppe else ""
        for schl, (b, text, taste, t) in self.knoepfe.items():
            b.configure(text=f"{text}{f' ({n})' if n > 1 else ''}   [{taste}]")
        b, _, _, tip = self.knoepfe["ok"]
        mit = self.vorschlaege_fuer(ks)
        namen = collections.Counter(mit.values())
        if g in ("name", "vorhanden") or not ks:
            b.configure(text="Bestätigen   [Enter]"); b.state(["disabled"]); tip.text = ""
        elif not mit:
            b.configure(text="Name zuweisen …   [Enter]"); b.state(["!disabled"])
            tip.text = "Kein Vorschlag – öffnet die Namensauswahl."
        else:
            rest = n - len(mit)
            if len(namen) == 1:
                txt = f"Bestätigen: {kurzname(next(iter(namen)), 24)}" + (f" ({len(mit)})" if len(mit) > 1 else "")
            else:
                txt = f"Bestätigen: {len(mit)} Vorschläge ({len(namen)} Namen)"
            if rest:
                txt += f" + {rest}× Name …"
            b.configure(text=f"{txt}   [Enter]"); b.state(["!disabled"])
            tip.text = "\n".join(f"{z}× {nm}" for nm, z in namen.most_common()) + \
                ("\nOhne Vorschlag: Namensauswahl öffnet sich." if rest else "")
        self.knoepfe["offen"][0].state(["!disabled"] if g in ("spaeter", "name", "ignoriert", "kein") else ["disabled"])
        bb = self.knoepfe["behalten"][0]
        if g == "pruefen" and not bb.winfo_ismapped():
            bb.pack(fill="x", pady=2, before=self.knoepfe["spaeter"][0])
        elif g != "pruefen" and bb.winfo_ismapped():
            bb.pack_forget()
        if g in ("u", "e") and not self.b_alle_ign.winfo_ismapped():
            self.b_alle_ign.pack(side="left")
        elif g not in ("u", "e") and self.b_alle_ign.winfo_ismapped():
            self.b_alle_ign.pack_forget()
        titel = next((t for s, t, _ in self.gruppen_liste if s == self.gruppe), "")
        self.l_gruppe.configure(text=f"{'Vorschlag: ' if g == 'v' else ''}{titel} ({ft_zahlen.zahl(len(self.ansicht))})")
        pb = self.personenbild(self.gruppe[1], 40) if g == "v" else None
        self.l_pbild.configure(image=pb or "")
        name = self.name_fuer_bild(self.aktiv) if self.aktiv is not None else None
        self.b_pbild.state(["!disabled"] if name else ["disabled"])
        self.t_pbild.text = (f"Das aktive Gesicht wird das Bild für „{name}“ (Gruppenliste, Namensauswahl)." if name
                             else "Das aktive Gesicht hat noch keinen Namen.")
        self.l_info.configure(text=f"{len(self.markiert)} markiert" if self.markiert else "")
        self.l_hinweis.configure(text={
            "v": "Sichere zuerst, „bitte prüfen“ dahinter. Die Gruppe bleibt stehen; „neu“ = Vorschlag hat sich geändert.",
            "u": "Diese Gesichter sehen sich ähnlich – einmal benennen oder ignorieren gilt für alle markierten.",
            "e": "Gesichter ohne ähnliche Gesichter. Unwichtige mit I ignorieren.",
            "pruefen": "Name aus digiKam, aber einer anderen Person deutlich ähnlicher. Enter = ändern, B = behalten.",
            "vorhanden": "In digiKam schon benannt – nur zur Ansicht.",
            "spaeter": "Zurückgestellt – zählt noch als offen.",
            "name": "Bestätigt, aber noch nicht in die Fotos geschrieben. Falsches mit O zurücknehmen."}.get(g, ""))

    # ---------- Vorschau und Großansicht
    def foto_laden(self, pfad):
        if self.vorschau_cache[0] != pfad:
            self.vorschau_cache = (pfad, ft_gesichter.lade_bild(pfad)[0])
        return self.vorschau_cache[1]

    def beschriftung(self, k):
        vs = self.vs
        st = vs.status(k)
        if st in ("ignoriert", "kein", "ausgeblendet"):
            return "", "weg"
        n = vs.name_von(k)
        if n:
            return n, "name"
        if vs.stufe(k) != "keine":
            return f"{vs.p1[k]}?", "vorschlag"
        return "unbekannt", "unbekannt"

    def zeichne_gesichter(self, cv, foto_rel, aktiv, f, ox, oy, schrift=8, laenge=24):
        """Rahmen aller Gesichter eines Fotos; Namensschilder weichen einander aus."""
        andere, flaechen, belegt = [], [], []
        for k in np.where(self.vs.foto == foto_rel)[0]:
            k = int(k)
            g = self.od.g[self.vs.ids[k]]
            gw, gh = g["groesse"]
            bild_w = self.vorschau_cache[1].width if self.vorschau_cache[1] else gw
            fk = f * (bild_w / gw if gw else 1)
            b = np.asarray(g["box"]) * fk
            x0, y0, x1, y1 = ox + b[0], oy + b[1], ox + b[0] + b[2], oy + b[1] + b[3]
            text, art = self.beschriftung(k)
            if art == "weg" and k != aktiv:
                continue
            flaechen.append((k, x0, y0, x1, y1))
            if k == aktiv:
                cv.create_rectangle(x0 - 1, y0 - 1, x1 + 1, y1 + 1, outline="white", width=5)
                cv.create_rectangle(x0, y0, x1, y1, outline=self.AKTIV, width=3)
                continue
            farbe, strich = {"name": ("#43a047", None), "vorschlag": ("#ffb300", (4, 3))}.get(art, ("#cccccc", (3, 3)))
            cv.create_rectangle(x0, y0, x1, y1, outline=farbe, width=2 if art == "name" else 1, dash=strich)
            andere.append(text)
            if not text:
                continue
            t = cv.create_text(x0, y1 + 3, text=kurzname(text, laenge), fill="white", anchor="nw",
                               font=("Segoe UI", schrift, "bold" if art == "name" else "normal"))
            bb = list(cv.bbox(t))
            h = bb[3] - bb[1] + 2
            for versuch in range(8):
                if not any(bb[0] < c[2] and bb[2] > c[0] and bb[1] < c[3] and bb[3] > c[1] for c in belegt):
                    break
                cv.move(t, 0, -(y1 - y0) - h - 4 if versuch == 0 else h); bb = list(cv.bbox(t))
            belegt.append(bb)
            r = cv.create_rectangle(bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1, fill="#000000", stipple="gray50",
                                    outline="")
            cv.tag_lower(r, t)
        return andere, flaechen

    def zeige_aktiv(self):
        cv = self.vorschau
        cv.delete("all")
        k = self.aktiv
        if k is None:
            self.l_foto.configure(text=""); self.l_vorschlag.configure(text="")
            self.gross_zeichnen()
            return
        vs = self.vs
        rel = str(vs.foto[k])
        try:
            bild = self.foto_laden(self.od.voll(rel))
        except OSError as e:
            self.l_foto.configure(text=f"{rel}: nicht lesbar ({e})")
            return
        f = min(440 / bild.width, self.VH / bild.height)
        klein = bild.resize((max(1, int(bild.width * f)), max(1, int(bild.height * f))))
        self.vorschau_bild = ImageTk.PhotoImage(klein)
        ox, oy = (440 - klein.width) // 2, (self.VH - klein.height) // 2
        cv.create_image(ox, oy, image=self.vorschau_bild, anchor="nw")
        andere, _ = self.zeichne_gesichter(cv, rel, k, f, ox, oy, schrift=7, laenge=14)
        g = self.od.g[vs.ids[k]]
        self.l_foto.configure(text=f"{rel} · Gesicht {ft_zahlen.zahl(round(g['breite']))} px breit"
                                   + (f" · auch drauf: {', '.join(a for a in andere if a)}" if any(andere) else ""))
        komma = lambda x: f"{x:.2f}".replace(".", ",")
        st = vs.status(k)
        if self.gruppe and self.gruppe[0] == "pruefen":
            _, wer, s, eigen = vs.verdacht(k)
            t = f"digiKam sagt: {vs.vorh[k]} (Ähnlichkeit {komma(eigen)}) – sieht aber {wer} ähnlicher ({komma(s)})."
        elif vs.name_von(k):
            t = f"{'Bestätigt' if st == 'name' else 'In digiKam benannt'}: {vs.name_von(k)}"
        elif vs.stufe(k) == "keine":
            t = ("Kein Vorschlag" + (f" (am ähnlichsten: {vs.p1[k]} {komma(vs.s1[k])}, zu unsicher)"
                                      if vs.p1[k] else " (noch nichts gelernt)"))
        else:
            w, _ = self.wort(k)
            t = (f"Vorschlag: {vs.p1[k]} – {w}  (Ähnlichkeit {komma(vs.s1[k])}; "
                 f"als Nächstes ähnlich: {vs.p2[k]} {komma(vs.s2[k])})")
        self.l_vorschlag.configure(text=t)
        self.gross_zeichnen()

    def grossansicht(self):
        if self.aktiv is None:
            return
        if self.gross and self.gross.winfo_exists():
            self.gross.lift(); self.gross.focus_force(); return
        top = tk.Toplevel(self.fenster)
        top.geometry(f"{self.fenster.winfo_screenwidth() - 200}x{self.fenster.winfo_screenheight() - 200}+60+40")
        self.gross = top
        self.gross_cv = tk.Canvas(top, bg="#222", highlightthickness=0, cursor="hand2")
        self.gross_cv.pack(fill="both", expand=True)
        self.gross_l = ttk.Label(top, padding=(8, 4)); self.gross_l.pack(fill="x")
        self.gross_cv.bind("<Configure>", lambda e: self.gross_zeichnen())
        self.gross_cv.bind("<Button-1>", self.gross_klick)
        self.tasten_binden(top)
        top.bind("<Destroy>", lambda e: setattr(self, "gross", None) if e.widget is top else None)
        top.focus_force()

    def gross_zeichnen(self):
        top = self.gross
        if not top or not top.winfo_exists():
            return
        cv = self.gross_cv
        cv.delete("all")
        k = self.aktiv
        if k is None:
            top.title("Gruppe erledigt"); return
        rel = str(self.vs.foto[k])
        bild = self.foto_laden(self.od.voll(rel))
        W, H = max(cv.winfo_width(), 100), max(cv.winfo_height(), 100)
        f = min(W / bild.width, H / bild.height)
        gross = bild.resize((max(1, int(bild.width * f)), max(1, int(bild.height * f))))
        self.gross_bild = ImageTk.PhotoImage(gross)
        ox, oy = (W - gross.width) // 2, (H - gross.height) // 2
        cv.create_image(ox, oy, image=self.gross_bild, anchor="nw")
        _, self.gross_flaechen = self.zeichne_gesichter(cv, rel, k, f, ox, oy, schrift=10)
        top.title(rel)
        b = self.knoepfe["ok"][0].cget("text")
        self.gross_l.configure(text=f"{self.l_vorschlag.cget('text')}    —    Enter: {b.split('   [')[0]}    —    "
                                    "Klick auf ein Gesicht wählt es, Esc schließt.")

    def gross_klick(self, e):
        for k, x0, y0, x1, y1 in getattr(self, "gross_flaechen", []):
            if x0 <= e.x <= x1 and y0 <= e.y <= y1 and k != self.aktiv:
                if k not in self.ansicht:
                    ziel = next((s for s, t, ks in self.gruppen_liste if k in ks), None)
                    if ziel:
                        self.oeffne_gruppe(ziel, aktiv=k)
                self.aktiv, self.markiert, self.anker = k, {k}, k
                self.zeichne_kacheln(); self.zeige_aktiv(); self.sichtbar(k)
                self.gross_cv.focus_set()
                return

    # ---------- Aktionen
    def namen_waehlen(self, ks):
        """Namensauswahl: oben die ähnlichsten Personen, darunter alle (Suche), je Zeile Bild + „Zuweisen“."""
        eltern = self.gross if self.gross and self.gross.winfo_exists() else self.fenster
        dlg = tk.Toplevel(eltern)
        dlg.title("Name zuweisen"); dlg.transient(eltern); dlg.grab_set()
        # Schritt 97: Größe mit der Windows-Skalierung (125/150 %) mitwachsen lassen - sonst war der Knopf abgeschnitten
        f = max(1.0, dlg.winfo_fpixels("1i") / 96)
        dlg.geometry(f"{int(600 * f)}x{int(660 * f)}+{self.fenster.winfo_rootx() + 380}+{self.fenster.winfo_rooty() + 60}")
        dlg.minsize(int(460 * f), int(400 * f))
        erg, var = {"name": None}, tk.StringVar()

        def zuweisen(n):
            erg["name"] = n; dlg.destroy()

        def zeile(eltern_, name, rechts=""):
            z = ttk.Frame(eltern_, padding=(4, 3)); z.pack(fill="x")
            pb = self.personenbild(name, 48)
            bl = tk.Label(z, image=pb, width=50, height=50, bg="#eee") if pb else \
                tk.Label(z, text="?", width=6, height=3, bg="#eee", fg="#999")
            bl.pack(side="left")
            # Schritt 97: Knopf ZUERST packen - er behält seine volle Breite, der Text bekommt den Rest
            ttk.Button(z, text="Zuweisen", command=lambda: zuweisen(name)).pack(side="right")
            nl = ttk.Label(z, text=name, font=("Segoe UI", 11)); nl.pack(side="left", padx=10)
            if rechts:
                ttk.Label(z, text=rechts, foreground="#888").pack(side="left")
            for w in (bl, nl):
                w.bind("<Double-Button-1>", lambda e: zuweisen(name))

        oben = ttk.Frame(dlg, padding=(10, 8)); oben.pack(fill="x")
        ttk.Label(oben, text="Am ähnlichsten", style="Titel.TLabel").pack(anchor="w")
        aehnlich = self.vs.aehnlichste(ks, 3)
        for n, s in aehnlich:
            zeile(oben, n, f"Ähnlichkeit {s:.2f}".replace(".", ","))
        if not aehnlich:                                        # Schritt 87: leere Fläche erklären
            ttk.Label(oben, text="Noch keine bekannten Personen – Namen unten eintippen (oder vorher im Reiter "
                                 "„Gesichter“ „Namen lernen“).", foreground="#666", wraplength=int(540 * f)).pack(anchor="w")
        ttk.Separator(dlg).pack(fill="x", pady=4)
        such = ttk.Frame(dlg, padding=(10, 0)); such.pack(fill="x")
        ttk.Label(such, text="Person suchen oder neuen Namen eintippen:", style="Titel.TLabel").pack(anchor="w")
        ein = ttk.Entry(such, textvariable=var, font=("Segoe UI", 11)); ein.pack(fill="x", pady=4)
        rahmen = ttk.Frame(dlg); rahmen.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        cv = tk.Canvas(rahmen, highlightthickness=0)
        sb = ttk.Scrollbar(rahmen, orient="vertical", command=cv.yview)
        innen = ttk.Frame(cv)
        cv.create_window((0, 0), window=innen, anchor="nw", tags=("innen",))
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); cv.pack(side="left", fill="both", expand=True)
        innen.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure("innen", width=e.width))
        dlg.bind("<MouseWheel>", lambda e: cv.yview_scroll(-e.delta // 120, "units"))
        alle, sichtbar = self.vs.personen(), []

        def neuer_name():
            return " ".join(var.get().split())                   # Leerzeichen bereinigt

        def gleich(n):
            return next((p for p in alle if p.lower() == n.lower()), None)

        def filtern(*_):
            for w in innen.winfo_children():
                w.destroy()
            sichtbar.clear()
            neu = neuer_name()
            if neu and not gleich(neu):
                # Schritt 87: Eingetippter Name, den es noch nicht gibt, lässt sich direkt als neuen Namen zuweisen
                z = ttk.Frame(innen, padding=(4, 3)); z.pack(fill="x")
                tk.Label(z, text="+", width=3, height=1, bg="#e3ecf8", fg="#1E4E8C",
                         font=("Segoe UI", 16, "bold")).pack(side="left")
                ttk.Button(z, text="Neu zuweisen" + ("   [Enter]" if not any(neu.lower() in p.lower() for p in alle)
                                                       else ""), command=lambda: zuweisen(neuer_name())).pack(side="right")
                # Schritt 97: Text bricht um statt den Knopf zu verdrängen (lange Namen)
                tl = ttk.Label(z, text=f"„{neu}“ als neuen Namen", font=("Segoe UI", 11))
                tl.pack(side="left", padx=10, fill="x", expand=True)
                tl.bind("<Configure>", lambda e: e.widget.configure(wraplength=max(80, e.width - 4)))
            for n in alle:
                if var.get().lower() in n.lower():
                    zeile(innen, n); sichtbar.append(n)
            cv.yview_moveto(0)
        var.trace_add("write", filtern); filtern()

        def enter(_e=None):
            """Enter: genau so geschriebene Person > erste passende Person > neuer Name > ähnlichster Vorschlag."""
            neu = neuer_name()
            if neu:
                zuweisen(gleich(neu) or (sichtbar[0] if sichtbar else neu))
            elif aehnlich:
                zuweisen(aehnlich[0][0])
        ein.bind("<Return>", enter)
        ein.bind("<KP_Enter>", enter)
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        ein.focus_set(); self.fenster.wait_window(dlg)
        return erg["name"]

    def aktion(self, art):
        ks = self.ziele()
        if not ks:
            return
        g = self.gruppe[0]
        vs = self.vs
        if art == "ok":
            if g in ("name", "vorhanden"):
                return
            mit = self.vorschlaege_fuer(ks)
            ohne = [k for k in ks if k not in mit]
            if ohne:
                n = self.namen_waehlen(ohne)
                if not n:
                    return
                mit.update({k: n for k in ohne})
            vs.setze(ks, "name", mit)
        elif art == "anders":
            n = self.namen_waehlen(ks)
            if not n:
                return
            vs.setze(ks, "name", n)
        elif art == "neu":
            from tkinter import simpledialog
            n = simpledialog.askstring("Neuer Name", "Name der Person:", parent=self.gross or self.fenster)
            if not n or not n.strip():
                return
            vs.setze(ks, "name", n.strip())
        elif art == "offen":
            if g not in ("spaeter", "name", "ignoriert", "kein"):
                return
            vs.setze(ks, "offen")
        elif art == "behalten":
            if g != "pruefen":
                return
            vs.setze(ks, "behalten")
        else:
            if g == "vorhanden":
                return
            vs.setze(ks, art)
        self.nach_aktion(ks)

    def nach_aktion(self, ks):
        n = self.ansicht.index(ks[0]) if ks[0] in self.ansicht else 0
        self.ansicht = [k for k in self.ansicht if k not in ks]
        self.markiert -= set(ks)
        self.aktiv = self.ansicht[min(n, len(self.ansicht) - 1)] if self.ansicht else None
        self.anker = self.aktiv
        self.liste_fuellen(); self.zeichne_kacheln(); self.zeige_aktiv()
        if not self.ansicht:
            self.l_hinweis.configure(text="Gruppe erledigt – nächste Gruppe links wählen.")
        (self.gross_cv if self.gross and self.gross.winfo_exists() else self.cv).focus_set()

    def alle_unbekannten_ignorieren(self):
        ks = [k for s, t, g in self.gruppen_liste if s[0] in ("u", "e") for k in g]
        if not ks:
            return
        if not messagebox.askyesno(TITEL, f"{ft_zahlen.zahl(len(ks))} Gesichter ohne Vorschlag ignorieren?\n\n"
                                          "Sie werden nicht mehr vorgelegt. Mit „Rückgängig“ oder in der Gruppe "
                                          "„Ignoriert“ mit O lassen sie sich zurückholen.", parent=self.fenster):
            return
        self.vs.setze(ks, "ignoriert")
        self.liste_fuellen()
        erste = next((s for s, t, g in self.gruppen_liste if g), None)
        if erste:
            self.oeffne_gruppe(erste)

    def rueckgaengig(self):
        if not self.vs.rueckgaengig():
            return
        self.liste_fuellen()
        self.oeffne_gruppe(self.gruppe)

    def schreiben(self, bestaetigt=False, danach_schliessen=False):
        ids = self.vs.zu_schreiben()
        if not ids:
            messagebox.showinfo(TITEL, "Es gibt noch keine bestätigten Namen.", parent=self.fenster)
            return False
        fotos = {self.od.g[i]["rel"] for i in ids}
        # Schritt 107: gilt unabhängig vom Modus im Reiter „Fotos taggen“ (Namen werden immer geschrieben)
        if ft.SICHERUNG_ERSTELLEN and ft.SICHERUNG_ORDNER:
            sicherung = "mit Sicherung (rückgängig im Reiter „Sicherungen“)"
        elif ft.SICHERUNG_ERSTELLEN:
            sicherung = "mit Sicherung als „…_original“-Datei neben jedem Foto (kein Sicherungsordner eingestellt)"
        else:
            sicherung = "OHNE Sicherung (im Reiter „Sicherungen“ einschaltbar)"
        if not bestaetigt and not messagebox.askyesno(
                TITEL, f"{ft_zahlen.zahl(len(ids))} Namen in {ft_zahlen.zahl(len(fotos))} Fotos "
                       f"schreiben – {sicherung}?\n\nGeschrieben werden Gesichtsbereich und "
                       "Personen-Tag so, wie digiKam sie liest. digiKam: danach „Metadaten aus "
                       "Dateien neu einlesen“.", parent=self.fenster):
            return False
        if self.app.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Lauf. Bitte warten Sie, bis er fertig ist.", parent=self.fenster)
            return False
        od, vs = self.od, self.vs
        self.fenster.withdraw()                                 # während des Schreibens nichts ändern
        if self.gross and self.gross.winfo_exists():
            self.gross.destroy()

        def fertig():
            try:
                if danach_schliessen:
                    self.fenster.destroy()
                else:
                    self.fenster.deiconify()
                    self.neu_laden()
            except tk.TclError:
                pass
        self.app._gesichter_aufgabe(lambda: print("Ergebnis: Namen geschrieben in {} Fotos, Fehler: {}".format(
            *ft_gesichter.schreibe_namen(od, vs))), "Namen in Fotos schreiben", nach_ende=fertig)
        return True

    def offene_namen_fragen(self, beim="Fenster"):
        """Schritt 88: Gibt es bestätigte, noch nicht geschriebene Namen? Dann fragen. Rückgabe: 'schreiben',
        'spaeter' (bleibt gespeichert) oder None (abbrechen). Ohne offene Namen: 'spaeter' (nichts zu tun)."""
        ids = self.vs.zu_schreiben()
        if not ids:
            return "spaeter"
        fotos = {self.od.g[i]["rel"] for i in ids}
        z = ft_zahlen.zahl
        wer = "das Fenster „Gesichter“" if beim == "Fenster" else "den Foto-Tagger"
        text = (f"{z(len(ids))} bestätigte(r) Name(n) in {z(len(fotos))} Foto(s) stehen noch NICHT in den Fotos.\n\n"
                f"„Jetzt schreiben“ schreibt sie (mit Sicherung, wenn eingeschaltet) und schließt danach {wer}. "
                f"„Später“ schließt sofort – die Entscheidungen bleiben gespeichert, beim nächsten Öffnen des "
                f"Fensters „Gesichter“ für diesen Ordner zeigt „In Fotos schreiben“ sie wieder an.")
        if self.fenster.winfo_viewable():
            self.fenster.deiconify(); self.fenster.lift()
        return waehle_knopf(self.fenster, text, [("Jetzt schreiben", "schreiben"),
                                                 ("Später (bleibt gespeichert)", "spaeter"), ("Abbrechen", None)],
                            kopf="Namen noch nicht in die Fotos geschrieben", kopf_farbe=self.BLAU,
                            symbol="question", fokus=0)

    def schliessen(self):
        """Schritt 88: Schließen-Kreuz des Fensters - bei offenen Namen erst fragen."""
        wahl = self.offene_namen_fragen("Fenster")
        if wahl == "schreiben":
            self.schreiben(bestaetigt=True, danach_schliessen=True)
        elif wahl == "spaeter":
            if self.gross and self.gross.winfo_exists():
                self.gross.destroy()
            self.fenster.destroy()


class ProblemFenster:
    """Fenster „Problemfotos“ (Schritt 69; Vorlage: Prototyp problemfotos_prototyp.py, vom Nutzer abgenommen).
    Zeigt die gemerkten Problemfotos des Bilderordners (ft_problemfotos) nach Grund gruppiert, mit Vorschau,
    und bietet Öffnen, Im Explorer zeigen, Neu taggen, Abhaken und Papierkorb."""
    VORSCHAU = (440, 280)

    def __init__(self, app, ordner):
        self.app, self.ordner = app, ordner
        self.daten, self.liste, self.nach_id, self.bilder = ft.leer(), [], {}, {}
        self.fenster = w = tk.Toplevel(app.root)
        w.title(f"Problemfotos – {ordner}")
        w.geometry("1180x720")
        w.minsize(900, 520)
        st = ttk.Style()
        schrift = tkfont.nametofont("TkDefaultFont")
        self.fett = fett = schrift.copy()
        fett.configure(weight="bold")
        st.configure("Problem.Treeview", rowheight=schrift.metrics("linespace") + 6)
        st.configure("Filter.Toolbutton", padding=(10, 4))
        st.map("Filter.Toolbutton", foreground=[("selected", REITER_FARBE), ("disabled", "#999999")],
               font=[("selected", fett)])
        haupt = ttk.Frame(w, padding=10)
        haupt.pack(fill="both", expand=True)
        haupt.columnconfigure(0, weight=1)
        haupt.rowconfigure(2, weight=1)

        kopf = ttk.Frame(haupt)
        kopf.grid(row=0, column=0, sticky="ew")
        kopf.columnconfigure(0, weight=1)
        self.info = ttk.Label(kopf, font=fett, foreground=REITER_FARBE)
        self.info.grid(row=0, column=0, sticky="w")
        self.quelle = ttk.Label(kopf, foreground="#555555")
        self.quelle.grid(row=1, column=0, sticky="w")
        self.wieder_einblenden = tk.BooleanVar(value=False)
        k = ttk.Checkbutton(kopf, text="Abgehakte Fotos wieder einblenden", variable=self.wieder_einblenden,
                            command=self.fuelle)
        k.grid(row=0, column=1, rowspan=2, sticky="e")
        Hinweis(k, "Abgehakte Fotos erscheinen grau mit „✓ geprüft“. Ein Häkchen nimmt man zurück, indem man das "
                   "Foto markiert und noch einmal „Als geprüft abhaken“ drückt.")

        leiste = ttk.Frame(haupt)
        leiste.grid(row=1, column=0, sticky="w", pady=(8, 6))
        self.filter = tk.StringVar(value="alle")
        self.filter_knoepfe = {}
        for schl in ["alle"] + [g[0] for g in ft.GRUPPEN]:
            fk = ttk.Radiobutton(leiste, variable=self.filter, value=schl, style="Filter.Toolbutton",
                                 command=self.fuelle)
            fk.pack(side="left", padx=(0, 4))
            self.filter_knoepfe[schl] = fk

        self.teiler = teiler = ttk.PanedWindow(haupt, orient="horizontal")
        teiler.grid(row=2, column=0, sticky="nsew")
        links = ttk.LabelFrame(teiler, text="Fotos zum Ansehen", style="Gruppe.TLabelframe")
        links.columnconfigure(0, weight=1)
        links.rowconfigure(0, weight=1)
        self.baum = baum = ttk.Treeview(links, columns=("schaerfe", "lauf"), show="tree headings",
                                        style="Problem.Treeview", selectmode="extended")
        baum.heading("#0", text="Foto (relativ zum Bilderordner)")
        baum.heading("schaerfe", text="Schärfe")
        baum.heading("lauf", text="Lauf vom")
        baum.column("#0", width=280, minwidth=200, stretch=True)
        baum.column("schaerfe", width=schrift.measure("Schärfe") + 30, anchor="e", stretch=False)
        baum.column("lauf", width=schrift.measure("30.12.2026 20:00") + 40, stretch=False)
        baum.tag_configure("gruppe", font=fett, foreground=REITER_FARBE)
        baum.tag_configure("abgehakt", foreground="#999999")
        rollen = ttk.Scrollbar(links, orient="vertical", command=baum.yview)
        baum.configure(yscrollcommand=rollen.set)
        baum.grid(row=0, column=0, sticky="nsew")
        rollen.grid(row=0, column=1, sticky="ns")
        teiler.add(links, weight=3)
        rechts = ttk.LabelFrame(teiler, text="Vorschau", style="Gruppe.TLabelframe")
        rechts.columnconfigure(0, weight=1)
        rechts.rowconfigure(1, weight=1)
        self.vorschau = tk.Label(rechts, bg="#e9e9e9", width=self.VORSCHAU[0], height=self.VORSCHAU[1])
        self.vorschau.grid(row=0, column=0, sticky="n", pady=(2, 6))
        self.details = tk.Text(rechts, height=8, wrap="word", font=("Segoe UI", 9), relief="flat",
                               bg=st.lookup("TFrame", "background") or "SystemButtonFace")
        self.details.tag_configure("titel", font=("Segoe UI", 9, "bold"))
        self.details.tag_configure("grund", foreground="#a15c00")
        self.details.grid(row=1, column=0, sticky="nsew")
        teiler.add(rechts, weight=2)

        knoepfe = ttk.Frame(haupt)
        knoepfe.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.knoepfe = {}
        for text, befehl, hinweis in (
                ("Öffnen", self.oeffnen, "Foto im Standard-Bildprogramm öffnen (auch per Doppelklick)."),
                ("Im Explorer zeigen", self.explorer, "Ordner öffnen und das Foto darin markieren."),
                ("Neu taggen", self.neu_taggen,
                 "Die markierten Fotos mit den aktuellen Einstellungen und dem gewählten KI-Modell neu taggen – auch "
                 "wenn sie schon getaggt sind. Mit Sicherung und eigenem CSV-Bericht wie ein normaler Lauf."),
                ("Als geprüft abhaken", self.abhaken,
                 "Abgehakte Fotos werden nicht mehr gemeldet (auch nicht am Ende künftiger Läufe), solange der Grund "
                 "gleich bleibt. Noch einmal drücken nimmt das Häkchen zurück. Taste: Leertaste."),
                ("In den Papierkorb", self.papierkorb,
                 "Die markierten Fotos in den Windows-Papierkorb verschieben (dort wiederherstellbar). Taste: Entf.")):
            b = ttk.Button(knoepfe, text=text, command=befehl)
            b.pack(side="left", padx=(0, 8))
            Hinweis(b, hinweis)
            self.knoepfe[text] = b
        ttk.Button(knoepfe, text="Schließen", command=self.schliessen).pack(side="right")
        ttk.Button(knoepfe, text="Neu einlesen", command=self.neu_laden).pack(side="right", padx=(0, 8))
        self.hinweis = ttk.Label(haupt, foreground="#555555",
                                 text="Doppelklick öffnet das Foto · Leertaste: geprüft · Entf: Papierkorb · "
                                      "Strg/Umschalt: mehrere markieren")
        self.hinweis.grid(row=4, column=0, sticky="w", pady=(6, 0))

        baum.bind("<<TreeviewSelect>>", self.zeige)
        baum.bind("<Double-1>", lambda e: self.oeffnen() if baum.identify_row(e.y) in self.nach_id else None)
        baum.bind("<Delete>", lambda e: self.papierkorb())
        baum.bind("<space>", lambda e: self.abhaken())
        w.bind("<Escape>", lambda e: self.schliessen())
        w.protocol("WM_DELETE_WINDOW", self.schliessen)
        self.neu_laden()
        w.after(300, lambda: self.teiler.sashpos(0, 640) if w.winfo_exists() else None)

    # ---------- Daten ----------
    def neu_laden(self, ordner=None):
        if ordner:
            self.ordner = ordner
            self.fenster.title(f"Problemfotos – {ordner}")
        self.bilder.clear()
        try:
            self.daten = ft.lade(self.ordner)
            self.fehler = None
        except Exception as e:
            self.daten, self.fehler = ft.leer(), str(e)
        self.liste = ft.eintraege(self.daten, self.ordner)
        self.fuelle()

    def speichern(self):
        try:
            ft.speichere(self.ordner, self.daten)
            return True
        except OSError as e:
            messagebox.showerror(TITEL, f"{ft.PROBLEMFOTOS_DATEI} konnte nicht gespeichert werden:\n{e}",
                                 parent=self.fenster)
            return False

    def markierte(self):
        return [self.nach_id[i] for i in self.baum.selection() if i in self.nach_id]

    # ---------- Anzeige ----------
    def fuelle(self):
        z = ft_zahlen.zahl
        vorher = {e["schluessel"] for e in self.markierte()}
        self.baum.delete(*self.baum.get_children())
        self.nach_id.clear()
        sichtbar = [e for e in self.liste if self.wieder_einblenden.get() or not e["abgehakt"]]
        offen = sum(1 for e in self.liste if not e["abgehakt"])
        abgehakt = len(self.liste) - offen
        self.filter_knoepfe["alle"].configure(text=f"Alle ({z(len(sichtbar))})")
        for g, _, kurz in ft.GRUPPEN:
            n = sum(1 for e in sichtbar if e["gruppe"] == g)
            self.filter_knoepfe[g].configure(text=f"{kurz} ({z(n)})", state="normal" if n else "disabled")
            if not n and self.filter.get() == g:
                self.filter.set("alle")
        self.info.configure(text=f"{z(offen)} Foto(s) zum Ansehen" + (f", {z(abgehakt)} abgehakt" if abgehakt else ""))
        if self.fehler:
            self.quelle.configure(text=f"{ft.PROBLEMFOTOS_DATEI} ist nicht lesbar ({self.fehler}).",
                                  foreground=WARN_ROT)
        elif self.liste:
            letzter = max(e["zeit"] for e in self.liste)
            self.quelle.configure(text=f"Gemerkte Befunde aller Läufe in diesem Ordner, je Foto der neueste – "
                                       f"letzter Befund {self._zeit(letzter)}", foreground="#555555")
        else:
            self.quelle.configure(text="Keine Problemfotos in diesem Ordner.", foreground="#555555")
        auswahl = []
        for g, titel, _ in ft.GRUPPEN:
            if self.filter.get() not in ("alle", g):
                continue
            teil = sorted((e for e in sichtbar if e["gruppe"] == g), key=lambda e: e["rel"].lower())
            if not teil:
                continue
            kopf = self.baum.insert("", "end", text=f"{titel} ({z(len(teil))})", open=True, tags=("gruppe",))
            for e in teil:
                i = self.baum.insert(kopf, "end", text=e["rel"] + ("   ✓ geprüft" if e["abgehakt"] else ""),
                                     values=("" if e.get("schaerfe") is None else z(e["schaerfe"]),
                                             self._zeit(e["zeit"])),
                                     tags=("abgehakt",) if e["abgehakt"] else ())
                self.nach_id[i] = e
                if e["schluessel"] in vorher:
                    auswahl.append(i)
        if not auswahl and self.nach_id:
            auswahl = [next(iter(self.nach_id))]
        if auswahl:
            self.baum.selection_set(auswahl)
            self.baum.focus(auswahl[0])
            self.baum.see(auswahl[0])
        self.zeige()

    @staticmethod
    def _zeit(text):
        m = re.match(r"(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})", text or "")
        return f"{m.group(3)}.{m.group(2)}.{m.group(1)} {m.group(4)}:{m.group(5)}" if m else (text or "")

    def zeige(self, _=None):
        m = self.markierte()
        d = self.details
        d.configure(state="normal")
        d.delete("1.0", "end")
        for b in self.knoepfe.values():
            b.configure(state="normal" if m else "disabled")
        if not m:
            self.vorschau.configure(image="", text="")
            d.configure(state="disabled")
            return
        e = m[0]
        if e["pfad"] not in self.bilder:
            try:
                from PIL import Image, ImageOps, ImageTk
                with Image.open(e["pfad"]) as roh:
                    bild = ImageOps.exif_transpose(roh)
                    bild.thumbnail(self.VORSCHAU)
                    self.bilder[e["pfad"]] = ImageTk.PhotoImage(bild)
            except Exception:
                self.bilder[e["pfad"]] = None
        foto = self.bilder[e["pfad"]]
        self.vorschau.configure(image=foto or "", text="" if foto else "keine Vorschau möglich")
        d.insert("end", os.path.basename(e["pfad"]) + "\n", "titel")
        grund = e["grund"]
        if e.get("schaerfe") is not None and "Schärfe" not in grund:
            grund += f" (Schärfe {ft_zahlen.zahl(e['schaerfe'])})"
        d.insert("end", grund + ("   ✓ geprüft" if e["abgehakt"] else "") + "\n", "grund")
        for titel, schl in (("Beschreibung", "beschreibung"), ("Tags", "tags"), ("Modell", "modell")):
            if e.get(schl):
                d.insert("end", f"{titel}: ", "titel")
                d.insert("end", e[schl] + "\n")
        if len(m) > 1:
            d.insert("end", f"\n{ft_zahlen.zahl(len(m))} Fotos markiert – die Knöpfe gelten für alle.", "grund")
        d.configure(state="disabled")

    # ---------- Aktionen ----------
    def oeffnen(self):
        for e in self.markierte()[:5]:
            oeffne(e["pfad"])

    def explorer(self):
        m = self.markierte()
        if m:
            im_explorer_zeigen([e["pfad"] for e in m])

    def neu_taggen(self):
        m = self.markierte()
        if m:
            self.app.starten(nur_dateien=[e["pfad"] for e in m])

    def abhaken(self):
        m = self.markierte()
        if not m:
            return
        alle = all(e["abgehakt"] for e in m)
        ft.abhaken(self.daten, [e["schluessel"] for e in m], an=not alle)
        if self.speichern():
            self.liste = ft.eintraege(self.daten, self.ordner)
            self.fuelle()

    def papierkorb(self):
        m = self.markierte()
        if not m:
            return
        if self.app.lauf.laeuft():
            messagebox.showinfo(TITEL, "Während eines Laufs werden keine Fotos gelöscht.", parent=self.fenster)
            return
        namen = "\n".join(e["rel"] for e in m[:8]) + ("\n…" if len(m) > 8 else "")
        if not messagebox.askyesno(TITEL, f"{ft_zahlen.zahl(len(m))} Foto(s) in den Papierkorb verschieben?\n\n"
                                          f"{namen}\n\nAus dem Papierkorb lassen sie sich wiederherstellen.",
                                   parent=self.fenster):
            return
        weg, fehler = [], []
        for e in m:
            try:
                db.in_papierkorb(e["pfad"])
                weg.append(e["schluessel"])
            except Exception as ex:
                fehler.append(f"{e['rel']}: {ex}")
        ft.entferne(self.daten, weg)
        self.speichern()
        self.liste = ft.eintraege(self.daten, self.ordner)
        self.fuelle()
        if fehler:
            messagebox.showerror(TITEL, "Nicht in den Papierkorb verschoben:\n\n" + "\n".join(fehler[:10]),
                                 parent=self.fenster)

    def schliessen(self):
        self.fenster.destroy()
        if getattr(self.app, "problem_fenster", None) is self:
            self.app.problem_fenster = None


class App:
    def __init__(self, root, einstellungs_pfad=None):
        self.root = root
        self.einstellungs_pfad = einstellungs_pfad
        self.lauf = Lauf()
        self.vars = {}
        self.start_zeit = self.erstes_bild_zeit = None
        self.schliessen_nach_ende = False
        werte = lade_einstellungen(einstellungs_pfad)
        if LADE_FEHLER:                                  # Schritt 72: nicht still mit Standardwerten weitermachen
            meldung = LADE_FEHLER
            root.after(400, lambda: messagebox.showwarning(TITEL, meldung))

        root.title(TITEL)
        self.symbol = setze_symbol(root)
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
        self.einstellungs_menue.add_command(label="Desktop-Verknüpfung anlegen",
                                            command=self.verknuepfung_anlegen)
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
        # Doku-Links rechts in der Statuszeile (öffnen die Datei neben der EXE, sonst die Fassung auf GitHub).
        # Schritt 77: Hinweis ohne Dateiformat („… öffnen“) - das Format ist für den Nutzer unwichtig.
        self.doku_links = {}
        link_schrift = tkfont.nametofont("TkDefaultFont").copy()
        link_schrift.configure(underline=True)
        link_grund = ttk.Style().lookup("TFrame", "background")
        auf_github = " (fehlt sie neben dem Programm: im Browser auf GitHub)" if getattr(ft, "PROJEKT_URL", "") else ""
        links = [(titel, lambda e, p=praefix: oeffne_dokument(p), f"{titel} öffnen{auf_github}")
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
            link.hinweis = Hinweis(link, hinweis)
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
        self.roll_seiten = {}
        for name in REITER:
            # Schritt 78: Jede Seite liegt in einer RollSeite - passt der Inhalt nicht ins Fenster (kleiner Bildschirm,
            # Windows-Skalierung, Fenster verkleinert), erscheint ein Rollbalken statt abgeschnittener Einstellungen.
            rolle = RollSeite(reiter, padding=6)
            seite = rolle.inhalt
            seite.columnconfigure(0, weight=1)
            seite.columnconfigure(1, weight=1)
            reiter.add(rolle, text=name)
            seiten[name] = seite
            self.roll_seiten[name] = rolle
        self.bibliothek_infos = []
        self.baue_reiter_fotos_taggen(seiten["Fotos taggen"], werte)
        self.baue_reiter_metadaten(seiten["Metadaten schreiben"], werte)
        self.baue_reiter_schlagwoerter(seiten["Schlagwörter"], werte)
        self.baue_reiter_ki(seiten["KI-Einstellungen"], werte)
        self.baue_reiter_gesichter(seiten["Gesichter"], werte)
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
        # Rechts von links nach rechts: Ordner öffnen | Bericht öffnen | Vergleich öffnen | Problemfotos (Wunsch des
        # Nutzers: vom Allgemeinen zum Besonderen, Problemfotos ganz außen). side="right" packt von außen nach innen.
        self.gesichter_knopf = ttk.Button(knoepfe, text="Gesichter", command=self.gesichter_oeffnen)
        self.gesichter_knopf.pack(side="right", padx=(6, 0))
        Hinweis(self.gesichter_knopf, "Fenster „Gesichter“: gefundene Gesichter im Bilderordner benennen, ignorieren "
                                      "oder später entscheiden – mit dem ganzen Foto im Blick.")
        self.gesichter_fenster = None
        self.problem_knopf = ttk.Button(knoepfe, text="Problemfotos", command=self.problemfotos_oeffnen)
        self.problem_knopf.pack(side="right")
        ttk.Button(knoepfe, text="Vergleich öffnen", command=self.vergleich_oeffnen).pack(side="right", padx=6)
        ttk.Button(knoepfe, text="Bericht öffnen", command=self.bericht_oeffnen).pack(side="right")
        ttk.Button(knoepfe, text="Ordner öffnen", command=self.ordner_oeffnen).pack(side="right", padx=(0, 6))
        Hinweis(self.problem_knopf, "Fotos, die man sich ansehen sollte (Fehler, unscharf, zu wenige Tags …), aus "
                                    "allen schreibenden Läufen in diesem Ordner – mit Vorschau, Neu taggen, Abhaken "
                                    "und Papierkorb.")
        self.problem_fenster = None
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
        # Schritt 86: zwei Ausgaben an derselben Stelle - eine für Tagging-Läufe und Ordner-Aufgaben, eine für den
        # Reiter „Gesichter“ (Namen lernen, Gesichter suchen). Sichtbar ist die zum gewählten Reiter; self.log ist
        # die, in die die laufende Aufgabe schreibt.
        # Schritt 95: dritte Ausgabe „werkzeuge“ für „Ordner bereinigen“ und „Sicherungen“ - deren Meldungen standen
        # sonst nach dem Wechsel zurück in die Tagging-Reiter noch unten (samt Fortschrittszeile).
        self.ausgaben = {}
        self.status_je_ausgabe, self.status_besitzer = {}, "lauf"
        for art in ("lauf", "gesichter", "werkzeuge"):
            w = tk.Text(ausgabe, wrap="word", font=log_schrift, state="disabled", height=12, spacing3=2)
            w.tag_configure("umbruch", lmargin2=log_schrift.measure("[10000/10000] "))
            w.tag_raise("umbruch")
            for tag, farbe in (("fehler", "#b00020"), ("warnung", "#a15c00"), ("ok", "#1b6e20"), ("info", "#555555"),
                                ("blau", "#1E4E8C")):
                w.tag_configure(tag, foreground=farbe)
            self.ausgaben[art] = w
        self.log_lauf, self.log_gesichter = self.ausgaben["lauf"], self.ausgaben["gesichter"]
        self.log = self.log_lauf
        self.log_lauf.grid(row=0, column=0, sticky="nsew")
        sy = ttk.Scrollbar(ausgabe, orient="vertical", command=self.log_lauf.yview)
        sy.grid(row=0, column=1, sticky="ns")
        self.log_lauf.configure(yscrollcommand=sy.set)
        self.ausgabe_balken = sy

        self.passe_fenstergroesse(haupt)
        self.fenster_platzieren()                        # Schritt 82: ganz sichtbar, letzte Ansicht
        self.root.after_idle(self._teiler_anpassen)
        self.root.after(200, self.pruefe_programme)
        self.root.after(100, self.lese_queue)
        self.root.after(1500, self.verknuepfung_beim_start)

    # ---------- Desktop-Verknüpfung (Schritt 75) ----------
    def fenster_merker(self):
        return os.path.join(os.path.dirname(self.einstellungs_pfad or einstellungs_datei()), "fenster.json")

    def fenster_platzieren(self):
        """Schritt 82: Beim Start die zuletzt benutzte Größe/Lage (auch maximiert) und den letzten Reiter herstellen -
        immer begrenzt auf den Arbeitsbereich, damit unten nichts hinter der Taskleiste verschwindet. Ohne gemerkte
        Ansicht: oben am Bildschirm, waagerecht mittig."""
        bereich, rahmen = arbeitsbereich(self.root), fensterrahmen()
        merk = ft_verknuepfung.lies_merker(self.fenster_merker())
        geo = lies_geometrie(merk.get("geometrie"))
        if geo:
            b, h, x, y = geo
        else:
            b, h = getattr(self, "_start_groesse", (self.root.winfo_reqwidth(), self.root.winfo_reqheight()))
            x, y = bereich[0] + (bereich[2] - bereich[0] - b - rahmen[0]) // 2, bereich[1]
        b, h, x, y = passende_geometrie(b, h, x, y, bereich, rahmen)
        self.root.geometry(f"{b}x{h}+{x}+{y}")
        if merk.get("reiter") in REITER:
            try:
                self.reiter.select(REITER.index(merk["reiter"]))
            except tk.TclError:
                pass
        if merk.get("maximiert") and os.name == "nt":
            self.root.after(50, lambda: self.root.state("zoomed"))
        self.root.after(300, self._fenster_nachmessen)

    def _fenster_nachmessen(self):
        """Nach dem Anzeigen: echten Rahmen messen und das Fenster notfalls noch einmal hineinschieben."""
        try:
            if self.root.state() != "normal" or not self.root.winfo_ismapped():
                return
            rb = 2 * max(0, self.root.winfo_rootx() - self.root.winfo_x())
            rh = max(0, self.root.winfo_rooty() - self.root.winfo_y()) + rb // 2
            g = lies_geometrie(self.root.geometry())
            if not g or rh < 10:
                return
            neu = passende_geometrie(*g, arbeitsbereich(self.root), (rb, rh))
            if neu != g:
                self.root.geometry("{}x{}+{}+{}".format(*neu))
        except tk.TclError:
            pass

    def fenster_merken(self):
        """Schritt 82: Größe, Lage, maximiert und Reiter beim Schließen merken (eigene kleine Datei)."""
        try:
            zustand = self.root.state()
            werte = {"reiter": self._reiter_name()}
            if zustand == "zoomed":
                werte["maximiert"] = True                 # Größe davor bleibt gemerkt
            elif zustand == "normal":
                werte.update(maximiert=False, geometrie=self.root.geometry())
            ft_verknuepfung.schreibe_merker(self.fenster_merker(), **werte)
        except tk.TclError:
            pass

    def verknuepfung_merker(self):
        """Eigene kleine Datei neben den Einstellungen - „Alle Einstellungen zurücksetzen“ fragt dadurch nicht neu."""
        return os.path.join(os.path.dirname(self.einstellungs_pfad or einstellungs_datei()), "desktop_verknuepfung.json")

    def verknuepfung_beim_start(self):
        """Nur in der EXE: einmal fragen, ob eine Desktop-Verknüpfung angelegt werden soll; zeigt eine vorhandene auf
        einen anderen Ort (neue Version in neuem Ordner, Ordner verschoben), Umstellen anbieten - je EXE nur einmal."""
        self.bereinigen_hinweis()                    # Schritt 94: der Tipp „Dateinamen bereinigen“ kommt als ERSTES
        exe = programm_exe()
        lnk = ft_verknuepfung.verknuepfung_pfad()
        if not exe or not lnk:
            return
        merker = ft_verknuepfung.lies_merker(self.verknuepfung_merker())
        stand = ft_verknuepfung.zustand(exe, lnk)
        if stand == "fehlt" and not merker.get("gefragt"):
            ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), gefragt=True)
            if messagebox.askyesno(TITEL, "Soll eine Verknüpfung zum Foto-Tagger auf dem Desktop angelegt werden?\n\n"
                                          "Das geht auch später über „Einstellungen ▾ → Desktop-Verknüpfung anlegen“."):
                self.verknuepfung_anlegen(still=True)
        elif stand == "veraltet" and not ft_verknuepfung.gleicher_pfad(merker.get("nicht_umstellen", ""), exe):
            ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), nicht_umstellen=exe)
            alt = ft_verknuepfung.ziel_von(lnk)
            if messagebox.askyesno(TITEL, f"Die Desktop-Verknüpfung startet noch den Foto-Tagger hier:\n{alt}\n\n"
                                          f"Soll sie auf dieses Programm umgestellt werden?\n{exe}"):
                self.verknuepfung_anlegen(still=True)

    def bereinigen_hinweis(self):
        """Schritt 91: Nach der Installation (erster Start der EXE) EINMAL fragen, ob die Dateinamen vor dem ersten
        Taggen bereinigt werden sollen - danach nie wieder (gleiche Merker-Datei wie die Desktop-Verknüpfung)."""
        if not programm_exe():
            return False
        merker = ft_verknuepfung.lies_merker(self.verknuepfung_merker())
        if merker.get("bereinigen_gefragt"):
            return False
        ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), bereinigen_gefragt=True)
        if messagebox.askyesno(TITEL, "Tipp vor dem ersten Taggen: Sie sollten die Dateinamen Ihrer Fotos vorher "
                                      "bereinigen.\n\nDer Reiter „Ordner bereinigen“ entfernt „(1)“, „(2)“ … "
                                      "und ersetzt Leerzeichen in Bild- und Videonamen durch „_“ – mit einem Plan zum "
                                      "Prüfen vorher und „Rückgängig“. Jetzt, vor dem ersten Lauf, ist der beste "
                                      "Zeitpunkt: Dann passen Berichte und KI-Protokoll gleich zu den neuen Namen.\n\n"
                                      "Jetzt zum Reiter „Ordner bereinigen“ wechseln?"):
            self.reiter.select(REITER.index("Ordner bereinigen"))
            self._reiter_gewechselt(self.reiter)
            return True
        return False

    def verknuepfung_anlegen(self, still=False):
        exe = programm_exe()
        lnk = ft_verknuepfung.verknuepfung_pfad()
        if not exe:
            messagebox.showinfo(TITEL, "Die Desktop-Verknüpfung kann nur aus dem fertigen Programm (Foto_tagger.exe) "
                                       "angelegt werden.")
            return None
        if not lnk:
            messagebox.showwarning(TITEL, "Der Desktop-Ordner wurde nicht gefunden.")
            return None
        try:
            ft_verknuepfung.lege_an(exe, lnk)
        except OSError as e:
            messagebox.showwarning(TITEL, f"Die Verknüpfung konnte nicht angelegt werden:\n{e}")
            return None
        ft_verknuepfung.schreibe_merker(self.verknuepfung_merker(), gefragt=True)
        if not still:
            messagebox.showinfo(TITEL, f"Verknüpfung angelegt:\n{lnk}")
        self.schreibe(f"Desktop-Verknüpfung angelegt: {lnk}")
        return lnk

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
            w = tk.Text(eltern, height=3 if typ == "zeilen" else 2, wrap="word", font=("Segoe UI", 9))   # Synonyme: 2 (Schritt 80)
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

        # Schritt 121: eigener Rahmen (vorher im Rahmen „Ortsdaten“ – dort sah es nach „nur Ort“ aus); der Titel sagt,
        # dass die Angaben auch für Unterordner gelten (Nutzerwunsch 24.11.2026)
        g = self.gruppe(seite, "Angaben zu Ordnern/Unterordnern (feste Tags & Ort)", 1, "voll")
        oz = ttk.Frame(g)
        oz.grid(row=0, column=0, columnspan=3, sticky="w")
        k = ttk.Button(oz, text="Ordner-Angaben …", command=self.ordner_angaben_oeffnen)
        k.pack(side="left")
        Hinweis(k, "Für einen Ordner (und seine Unterordner) Tags festlegen, die in JEDES Foto geschrieben werden "
                   "(z. B. „Wels“), und den Aufnahmeort, wenn die Fotos kein GPS haben. Beides bekommt auch die KI "
                   "als Hinweis. Gespeichert als kleine Datei „_Foto_tagger_Ordner.json“ im jeweiligen Ordner.")
        self.ordner_angaben_info = ttk.Label(oz, text="", foreground="#555")
        self.ordner_angaben_info.pack(side="left", padx=(10, 0))
        if "BILD_ORDNER" in self.vars:
            self.vars["BILD_ORDNER"].trace_add("write", lambda *a: self.ordner_angaben_info_zeigen())
        self.ordner_angaben_info_zeigen()

        g = self.gruppe(seite, "Ortsdaten (GPS & OpenStreetMap)", 2, "voll")
        self.feld(g, "GPS_ZU_ORT_AUFLOESEN", 0, werte,
                  beschriftung="GPS-Koordinaten in Ortsnamen umwandeln (sendet nur die Koordinaten an OpenStreetMap)")
        ttk.Label(g, text=BESCHRIFTUNG["ORTSNAMEN_VORSILBEN_ENTFERNEN"] + ":").grid(row=1, column=0, sticky="w", pady=2)
        # Ein Eintrag über die volle Breite (Wunsch des Nutzers) - der Wert bleibt eine mit Komma getrennte Liste
        self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"] = tk.StringVar(value=werte["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e = ttk.Entry(g, textvariable=self.vars["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        e.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(6, 0), pady=2)
        Hinweis(e, hilfe["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
        self.feld(g, "GEO_MAX_FEHLER", 2, werte, beschriftung=BESCHRIFTUNG["GEO_MAX_FEHLER"] + ":")

    def ordner_angaben_info_zeigen(self):
        """Schritt 114: kurze Anzeige neben dem Knopf - wie viele Ordner-Angaben für den Bilderordner gelten."""
        try:
            ordner = self.vars["BILD_ORDNER"].get().strip() if "BILD_ORDNER" in self.vars else ""
            n = len(ft_ordnerangaben.ordner_angaben_liste(ordner)) if ordner and os.path.isdir(ordner) else 0
            self.ordner_angaben_info.configure(text=f"{ft_zahlen.zahl(n)} Ordner mit Angaben" if n else "")
        except (tk.TclError, AttributeError, OSError):
            pass

    def ordner_angaben_oeffnen(self):
        """Schritt 114: Dialog „Ordner-Angaben“ - feste Tags und Ort je Ordner (gilt für Unterordner mit)."""
        basis = self.vars["BILD_ORDNER"].get().strip()
        if not basis or not os.path.isdir(basis):
            messagebox.showerror(TITEL, "Bitte zuerst oben einen Bilderordner wählen.")
            return
        d = tk.Toplevel(self.root)
        d.title("Ordner-Angaben – feste Tags & Ort")
        d.transient(self.root)
        self.ordner_angaben_dialog = d                          # für Tests
        f = max(1.0, d.winfo_fpixels("1i") / 96)                # Schritt 116: gleich breit genug (mit Skalierung)
        d.geometry(f"{int(960 * f)}x{int(560 * f)}")
        d.minsize(int(760 * f), int(480 * f))
        r = ttk.Frame(d, padding=12)
        r.pack(fill="both", expand=True)
        r.columnconfigure(1, weight=1)
        ttk.Label(r, text="Gilt für den gewählten Ordner und alle Unterordner – auch bei späteren Läufen. Ein "
                          "Unterordner kann eigene Angaben haben, die dann vorgehen. Feste Tags kommen in jedes "
                          "Foto (als Ihre eigenen Tags). Der Ort gilt nur für Fotos OHNE GPS. Beides bekommt auch die "
                          "KI als Hinweis.\nWirksam ist nur, was unten in der Liste steht – Eingaben erst mit "
                          "„Speichern“ übernehmen.", foreground="#444", justify="left",
                  wraplength=int(900 * f)).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        werte = {"ordner": tk.StringVar(value=basis), "tags": tk.StringVar(), "ort": tk.StringVar(),
                 "bundesland": tk.StringVar(), "land": tk.StringVar()}
        self.ordner_angaben_werte = werte                       # für Tests

        def laden(*_):
            a = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get())
            werte["tags"].set(", ".join(a["tags"]))
            for k in ("ort", "bundesland", "land"):
                werte[k].set(a[k])

        def geaendert():
            """Schritt 116: Weichen die Felder von der gespeicherten Datei ab?"""
            a = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get())
            tags = [t.strip().lower() for t in werte["tags"].get().split(",") if t.strip()]
            return (tags != [t.lower() for t in a["tags"]]
                    or any(" ".join(werte[k].get().split()) != a[k] for k in ("ort", "bundesland", "land")))

        def weiter_trotz_aenderung():
            """Ungespeicherte Eingaben: fragen, ob gespeichert werden soll. False = abbrechen (nichts tun)."""
            if not geaendert():
                return True
            antwort = messagebox.askyesnocancel(
                TITEL, f"Die Eingaben für „{os.path.basename(werte['ordner'].get()) or werte['ordner'].get()}“ sind "
                       "noch nicht gespeichert.\n\nJetzt speichern?", parent=d)
            if antwort is None:
                return False
            if antwort:
                speichern()
            return True

        def waehlen():
            if not weiter_trotz_aenderung():
                return
            neu = filedialog.askdirectory(parent=d, initialdir=werte["ordner"].get(), title="Ordner wählen")
            if neu:
                werte["ordner"].set(os.path.normpath(neu))
                laden()
                markieren()
        ttk.Label(r, text="Ordner:").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(r, textvariable=werte["ordner"], state="readonly").grid(row=1, column=1, sticky="ew", padx=6)
        ttk.Button(r, text="Durchsuchen …", command=waehlen).grid(row=1, column=2, sticky="e")
        for z, (k, text) in enumerate((("tags", "Feste Tags (mit Komma):"), ("ort", "Ort:"),
                                       ("bundesland", "Bundesland:"), ("land", "Land:")), 2):
            ttk.Label(r, text=text).grid(row=z, column=0, sticky="w", pady=3)
            ttk.Entry(r, textvariable=werte[k]).grid(row=z, column=1, columnspan=2, sticky="ew", padx=6)
        ttk.Label(r, text="Vorhandene Angaben im Bilderordner (anklicken zum Bearbeiten):").grid(
            row=6, column=0, columnspan=3, sticky="w", pady=(10, 2))
        # exportselection=False: die Markierung bleibt, auch wenn man danach in ein Eingabefeld klickt (Schritt 116)
        liste = tk.Listbox(r, height=6, activestyle="none", exportselection=False)
        liste.grid(row=7, column=0, columnspan=3, sticky="nsew")
        r.rowconfigure(7, weight=1)
        eintraege = []

        def liste_fuellen():
            liste.delete(0, "end")
            eintraege.clear()
            for o, a in ft_ordnerangaben.ordner_angaben_liste(basis):
                name = os.path.relpath(o, basis) if os.path.normcase(o).startswith(os.path.normcase(basis)) else o
                teile = ([", ".join(a["tags"])] if a["tags"] else []) + \
                    ([ft_ordnerangaben.ordner_angaben_ort_text(a)] if ft_ordnerangaben.ordner_angaben_ort(a) else [])
                liste.insert("end", f"{'(Bilderordner)' if name == '.' else name}:  " + "  |  ".join(teile))
                eintraege.append(o)

        def markieren():
            """Den Ordner der Felder in der Liste markieren (falls er dort steht) und „Entfernen“ danach schalten."""
            liste.selection_clear(0, "end")
            gesucht = os.path.normcase(os.path.normpath(werte["ordner"].get()))
            for i, o in enumerate(eintraege):
                if os.path.normcase(os.path.normpath(o)) == gesucht:
                    liste.selection_set(i)
                    liste.see(i)
            knopf_schalten()

        def knopf_schalten():
            b_entfernen.configure(state="normal" if liste.curselection() else "disabled")

        def gewaehlt(_=None):
            sel = liste.curselection()
            if sel and os.path.normcase(eintraege[sel[0]]) != os.path.normcase(werte["ordner"].get()):
                if not weiter_trotz_aenderung():
                    markieren()                                 # Auswahl zurück auf den bisherigen Ordner
                    return
                werte["ordner"].set(eintraege[sel[0]])
                laden()
            knopf_schalten()
        liste.bind("<<ListboxSelect>>", gewaehlt)

        def speichern():
            try:
                ft_ordnerangaben.ordner_angaben_speichern(werte["ordner"].get(), werte["tags"].get(),
                                                         werte["ort"].get(), werte["bundesland"].get(),
                                                         werte["land"].get())
            except OSError as e:
                messagebox.showerror(TITEL, f"Konnte nicht speichern: {e}", parent=d)
                return
            liste_fuellen()
            markieren()
            self.ordner_angaben_info_zeigen()

        def entfernen():
            sel = liste.curselection()
            if not sel:
                return
            o = eintraege[sel[0]]
            if not messagebox.askyesno(TITEL, f"Die Angaben für „{os.path.basename(o) or o}“ entfernen?\n\n"
                                              "Bereits getaggte Fotos behalten die festen Tags zunächst. Beim nächsten "
                                              "Lauf über diese Fotos werden sie wieder entfernt (Ihre eigenen Tags "
                                              "bleiben).", parent=d):
                return
            werte["ordner"].set(o)
            for k in ("tags", "ort", "bundesland", "land"):
                werte[k].set("")
            speichern()

        def schliessen(_=None):
            if weiter_trotz_aenderung():
                d.destroy()
        kn = ttk.Frame(r)
        kn.grid(row=8, column=0, columnspan=3, sticky="e", pady=(10, 0))
        ttk.Button(kn, text="Speichern", command=speichern).pack(side="left", padx=4)
        b_entfernen = ttk.Button(kn, text="Markierte Angaben entfernen", command=entfernen, state="disabled")
        b_entfernen.pack(side="left", padx=4)
        Hinweis(b_entfernen, "Erst unten in der Liste einen Eintrag markieren.")
        ttk.Button(kn, text="Schließen", command=schliessen).pack(side="left", padx=4)
        self.ordner_angaben_knoepfe = {"entfernen": b_entfernen, "speichern": speichern, "liste": liste,
                                       "geaendert": geaendert}           # für Tests
        laden()
        liste_fuellen()
        markieren()
        d.bind("<Escape>", schliessen)
        d.protocol("WM_DELETE_WINDOW", schliessen)

    def baue_reiter_metadaten(self, seite, werte):
        g = self.gruppe(seite, "Vorhandene Metadaten behandeln", 0, 0)
        for z, k in enumerate(("KI_TAGS_ERSETZEN", "KI_BESCHREIBUNG_ERSETZEN", "ALTE_CSV_AUSWERTEN",
                               "MARKER_OHNE_PROTOKOLL_ALS_KI")):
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
        self.feld(g, "ANLASS_AUS_ORDNER", 5, werte)

        g = self.gruppe(seite, "Vokabular & eigene Listen", 1, "voll")
        self.feld(g, "HAUPTKATEGORIEN", 0, werte)
        self.feld(g, "UNERWUENSCHTE_TAGS", 1, werte)
        self.feld(g, "TAG_SYNONYME", 2, werte)
        k = ttk.Button(g, text="In Bibliothek übernehmen", command=self.synonyme_in_bibliothek)   # Schritt 80
        self.vars["TAG_SYNONYME"].grid_configure(columnspan=1)            # Feld schmaler, Knopf rechts daneben
        k.grid(row=2, column=2, sticky="ne", padx=(10, 0), pady=3)
        Hinweis(k, "Schreibt die eigenen Synonyme aus dem Feld in die Bibliothek „Eigene_Synonyme.txt“ und leert das "
                   "Feld. Sie gelten dort genauso: genau so geschrieben und mit Vorrang. Bearbeiten über „Bibliotheken "
                   "öffnen“.")
        self.synonyme_knopf = k
        self.baue_bibliotheks_zeile(g, 3, "vokabular")
        pz = ttk.Frame(g)                                  # Schritt 70: Prüfungen, zwei Zeilen
        pz.grid(row=4, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.kurzfeld(pz, "VERWANDTSCHAFT_ERLAUBEN", werte)
        self.kurzfeld(pz, "UNERWUENSCHTE_AUS_VORHANDENEN", werte)
        rz = ttk.Frame(g)
        rz.grid(row=5, column=0, columnspan=3, sticky="w")
        self.kurzfeld(rz, "RECHTSCHREIBPRUEFUNG", werte)
        self.kurzfeld(rz, "UNBEKANNTE_TAGS_WEGLASSEN", werte)
        sz = ttk.Frame(g)                                  # Schritt 113
        sz.grid(row=6, column=0, columnspan=3, sticky="w")
        self.kurzfeld(sz, "SYNONYME_AUF_VORHANDENE", werte)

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

    def baue_reiter_gesichter(self, seite, werte):
        """Schritt 71: Gesichtserkennung - Lernen, Suchen, Fenster, Anzeige-Einstellungen, Datenschutz."""
        g = self.gruppe(seite, "Gesichtserkennung", 0, "voll")
        self.feld(g, "GESICHTER_IM_LAUF", 0, werte)
        self.feld(g, "FOTO_BIBLIOTHEK", 1, werte, beschriftung=BESCHRIFTUNG["FOTO_BIBLIOTHEK"] + ":")
        kz = ttk.Frame(g)
        kz.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 2))
        for text, befehl, hilfe in (
                ("Namen lernen", self.gesichter_lernen,
                 "Liest alle in digiKam benannten Gesichter der Foto-Bibliothek und merkt sich, wie Ihre Personen "
                 "aussehen. Beim ersten Mal dauert das (etwa 0,3 s je Foto mit Gesicht), danach nur neue/geänderte."),
                ("Gesichter im Bilderordner suchen", self.gesichter_suchen,
                 "Sucht die Gesichter im eingestellten Bilderordner (auch ohne zu taggen) – z. B. für alte, schon "
                 "getaggte Ordner. Bereits untersuchte, unveränderte Fotos werden übersprungen."),
                ("Fenster „Gesichter“ öffnen", self.gesichter_oeffnen,
                 "Namen bestätigen, ändern, später, ignorieren – mit dem ganzen Foto im Blick. Geschrieben wird erst "
                 "mit „In Fotos schreiben“ (mit Sicherung, rückgängig im Reiter „Sicherungen“).")):
            b = ttk.Button(kz, text=text, command=befehl)
            b.pack(side="left", padx=(0, 8))
            Hinweis(b, hilfe)
        # Schritt 109: eigener Stopp-Knopf - seit Schritt 98 fehlt hier die Startleiste mit „Stoppen“
        self.gesichter_stopp_knopf = ttk.Button(kz, text="Lernen/Suchen stoppen", style="Stopp.TButton",
                                                command=self.stoppen, state="disabled")
        self.gesichter_stopp_knopf.pack(side="left", padx=(8, 0))
        Hinweis(self.gesichter_stopp_knopf, "Hält „Namen lernen“ bzw. „Gesichter im Bilderordner suchen“ an. Was bis "
                                            "dahin gelesen wurde, bleibt gespeichert – beim nächsten Mal geht es dort "
                                            "weiter.")
        self.gesichter_status = ttk.Label(g, text="", foreground="#555")
        self.gesichter_status.grid(row=3, column=0, columnspan=3, sticky="w", pady=(2, 0))

        g = self.gruppe(seite, "Anzeige & Vorschläge", 1, 0)
        self.feld(g, "GESICHT_MIN_PX", 0, werte, beschriftung=BESCHRIFTUNG["GESICHT_MIN_PX"] + ":")
        self.feld(g, "GESICHT_MIN_SCHAERFE", 1, werte, beschriftung=BESCHRIFTUNG["GESICHT_MIN_SCHAERFE"] + ":")
        for z, (k, links, rechts) in enumerate((("GESICHT_VORSCHLAEGE", "vorsichtig", "großzügig"),
                                                 ("GESICHT_GRUPPIERUNG", "streng", "locker")), 2):
            ttk.Label(g, text=BESCHRIFTUNG[k] + ":").grid(row=z, column=0, sticky="w", pady=2)
            zz = ttk.Frame(g)
            zz.grid(row=z, column=1, columnspan=2, sticky="w", padx=(6, 0))
            self.vars[k] = tk.IntVar(value=int(werte[k] or 0))
            ttk.Label(zz, text=links).pack(side="left")
            s = tk.Scale(zz, from_=-2, to=2, orient="horizontal", showvalue=False, variable=self.vars[k], length=140)
            s.pack(side="left", padx=4)
            ttk.Label(zz, text=rechts).pack(side="left")
            Hinweis(s, next(f[3] for f in FELDER if f[0] == k))

        def standard():
            for k in ("GESICHT_MIN_PX", "GESICHT_MIN_SCHAERFE", "GESICHT_VORSCHLAEGE", "GESICHT_GRUPPIERUNG"):
                self.vars[k].set(STANDARD[k] if k.startswith("GESICHT_MIN") else int(STANDARD[k]))
        b = ttk.Button(g, text="Standardwerte", command=standard)
        b.grid(row=4, column=0, sticky="w", pady=(6, 0))
        Hinweis(b, "Setzt Mindestbreite, Mindestschärfe und die beiden Regler auf die erprobten Werte zurück.")

        g = self.gruppe(seite, "Datenschutz & digiKam", 1, 1)
        ttk.Label(g, text="Alles bleibt auf diesem Rechner. Die „Fingerabdrücke“ der Gesichter sind biometrische "
                          "Daten; sie liegen nur in Ihrem Benutzerordner (%APPDATA%\\Foto_tagger\\Gesichter).",
                  wraplength=420, foreground="#555").grid(row=0, column=0, columnspan=3, sticky="w")
        b = ttk.Button(g, text="Lernsammlung und Gesichter-Daten löschen …", command=self.gesichter_daten_loeschen)
        b.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 4))
        Hinweis(b, "Löscht alle gelernten Gesichter und die Gesichter-Daten aller Ordner (nicht die Namen in den "
                   "Fotos). Danach muss neu gelernt werden.")
        self.feld(g, "PERSONEN_ELTERNTAG", 2, werte, breite=14, beschriftung=BESCHRIFTUNG["PERSONEN_ELTERNTAG"] + ":")
        self.root.after(500, self.gesichter_status_zeigen)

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
        for rolle in getattr(self, "roll_seiten", {}).values():     # Schritt 78: Rollbalken nachmessen
            rolle._inhalt_geaendert()
        self.teiler.sash_place(0, 0, self._teiler_soll())
        self.root.update_idletasks()
        for rolle in getattr(self, "roll_seiten", {}).values():
            rolle._groesse_anpassen()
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
        links, oben, rechts, unten = arbeitsbereich(self.root)
        verfuegbar = unten - oben - fensterrahmen()[1]                # Schritt 82: ohne Taskleiste und Titelleiste
        noetig = haupt.winfo_reqheight()
        if noetig > verfuegbar:
            zeilen_jetzt = int(self.log_lauf.cget("height"))
            zeile_px = max(1, self.log_lauf.winfo_reqheight() // max(1, zeilen_jetzt))
            zu_viel = -(-(noetig - verfuegbar) // zeile_px)        # aufgerundet: so viele Zeilen weniger
            zeilen = max(5, zeilen_jetzt - zu_viel)
            for w in self.ausgaben.values():
                w.configure(height=zeilen)
            self.root.update_idletasks()
            noetig = haupt.winfo_reqheight()
        # Breite: so breit, dass Reiter, Knöpfe und Hinweistexte nebeneinander passen - höchstens Bildschirmbreite
        breite = min(max(FENSTER_BREITE, haupt.winfo_reqwidth()), self.root.winfo_screenwidth() - 40)
        self._start_groesse = (breite, max(640, min(noetig, verfuegbar)))      # Schritt 82: für fenster_platzieren
        self.root.geometry("{}x{}".format(*self._start_groesse))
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
    def starten(self, nur_dateien=None):
        """Tagging-Lauf starten. nur_dateien (Schritt 69, „Neu taggen“ im Fenster Problemfotos): nur diese Fotos,
        immer als normaler, schreibender Lauf; Überspringen-Schalter und Probelauf gelten dafür nicht."""
        if self.lauf.laeuft():
            if nur_dateien:
                messagebox.showinfo(TITEL, "Es läuft gerade ein Lauf. Bitte warten Sie, bis er fertig ist.")
            return
        werte = self.werte()
        fehler = uebernehme_einstellungen(werte)
        if fehler:
            messagebox.showerror(TITEL, "Bitte korrigieren:\n\n- " + "\n- ".join(fehler))
            return
        speichere_einstellungen(werte, self.einstellungs_pfad)
        ft.NUR_DATEIEN = list(nur_dateien) if nur_dateien else None
        if nur_dateien:                                    # gilt nur für diesen Lauf, nicht gespeichert
            ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False
        pfad, info = finde_exiftool(einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(TITEL, f"ExifTool {info}.\n\nBitte ExifTool installieren (siehe Anleitung) oder im "
                                        f"Reiter 'KI-Einstellungen' den ExifTool-Ordner angeben.")
            ft.NUR_DATEIEN = None
            return
        if ft.schreibt_dateien():
            umfang =(f"Neu taggen: {ft_zahlen.zahl(len(nur_dateien))} ausgewählte Foto(s) – auch wenn sie schon "
                      f"getaggt sind." if nur_dateien else
                      f"Probelauf: höchstens {ft.PROBELAUF_ANZAHL} Bilder werden geändert."
                      if ft.PROBELAUF_ANZAHL else "Alle passenden Bilder werden geändert.")
            ort = ("Ortsauflösung: an (Koordinaten gehen an OpenStreetMap)" if ft.GPS_ZU_ORT_AUFLOESEN
                   else "Ortsauflösung: aus")
            sicherung, ohne = sicherungs_hinweis_start(ft.SICHERUNG_ERSTELLEN, ft.SICHERUNG_ORDNER)
            kopf, rest = sicherung.split("\n", 1)        # erste Zeile = farbige Überschrift (rot AUS / grün AN)
            text = (f"{rest}\n\nOrdner: {ft.BILD_ORDNER}\nModell: {ft.MODELL or '(erstes verfügbares)'}\n"
                    f"{umfang}\n{ort}\n{gesichter_hinweis_start()}{ordner_angaben_hinweis_start(ft.BILD_ORDNER)}")
            if self.herunterfahren.get():
                text += (f"\n\nAm Ende wird der Rechner heruntergefahren "
                         f"({HERUNTERFAHREN_SEKUNDEN // 60} Minuten Vorwarnung, abbrechbar).")
            # Schritt 99: neuer Ordner mit unsauberen Dateinamen -> Tipp „Ordner bereinigen“ + eigener Knopf
            unsauber = 0 if nur_dateien else bereinigen_vorschlag(ft.BILD_ORDNER)
            if unsauber:
                text += (f"\n\nTIPP – VOR DEM ERSTEN TAGGEN: {ft_zahlen.zahl(unsauber)} noch nicht getaggte "
                         f"Bild-/Videodatei(en) haben „(1)“, „(2)“ … oder Leerzeichen im Namen. Sie sollten den Ordner "
                         f"vorher im Reiter „Ordner bereinigen“ bereinigen – dann passen Berichte, KI-Protokoll und "
                         f"Gesichter von Anfang an.")
            knoepfe = [(START_OHNE_SICHERUNG if ohne else "Starten", True)]
            if unsauber:
                knoepfe.append(("Zuerst Ordner bereinigen", "bereinigen"))
            knoepfe.append(("Abbrechen", False))
            if ohne:     # ohne Sicherung: rote Warnung, eigener Gefahren-Knopf, vorausgewählt ist "Abbrechen"
                antwort = waehle_knopf(self.root, text, knoepfe, kopf=kopf, kopf_farbe=WARN_ROT, symbol="warning",
                                       fokus=len(knoepfe) - 1, gefahr=(0,))
            else:
                antwort = waehle_knopf(self.root, text, knoepfe, kopf=kopf, kopf_farbe=OK_GRUEN, symbol="question",
                                       fokus=0)
            if antwort == "bereinigen":
                self.reiter.select(REITER.index("Ordner bereinigen"))
                self._reiter_gewechselt(self.reiter)
            if antwort is not True:
                ft.NUR_DATEIEN = None
                return
        self.lauf_info, self.lauf_modus = {}, ("analyse" if ft.NUR_ANALYSIEREN else
                                               "vergleich" if ft.NUR_VERGLEICHEN else "normal")
        self.lauf_sicherung_an = bool(ft.SICHERUNG_ERSTELLEN)
        self.lauf_herunterfahren = bool(self.herunterfahren.get())
        self.aufgabe_art = "lauf"
        self._ausgabe_fuer("lauf")                                 # Schritt 86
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
        self._gesichter_stopp("disabled")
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
        # Schritt 115: Gesichter lernen/suchen (auch nach dem Taggen) in die Fortschrittszeile - sie zeigt immer,
        # was das Programm JETZT macht (vorher blieb „Bild 234 von 234“ stehen)
        if zeile.strip().startswith(("Gesichter suchen", "Gesichter lernen")) and not self.lauf.stopp_gewuenscht:
            self.fortschritt_text.configure(text=zeile.strip())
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
        elif z.startswith("Rechtschreibung:"):                     # Schritt 79
            info["rechtschreibung"] = z
        elif z.startswith("Ortsdaten:"):                           # Schritt 83
            info["ortsdaten"] = z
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
        problemfotos = info.get("ansehen") and getattr(self, "lauf_modus", "normal") == "normal"
        knoepfe = (([("Problemfotos ansehen", "problemfotos")] if problemfotos else []) +
                   ([("Bericht öffnen", "bericht")] if bericht else []) + [("OK", None)])
        wahl = waehle_knopf(self.root, rest, knoepfe, kopf=kopf, kopf_farbe=WARN_ROT if warnen else REITER_FARBE,
                            symbol="warning" if warnen else "information", fokus=len(knoepfe) - 1)
        if wahl == "problemfotos":
            self.problemfotos_oeffnen()
        elif wahl == "bericht" and bericht:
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
        self._gesichter_stopp("disabled")
        self.setze_dateinamen_knoepfe("normal")
        self.ergebnis_text = ""
        if self.schliessen_nach_ende:
            speichere_einstellungen(self.werte(), self.einstellungs_pfad)   # Schritt 88: wie beim normalen Schließen
            self.fenster_merken()
            self.root.destroy()
            return
        if getattr(self, "aufgabe_art", "") == "lauf":
            self.aufgabe_art = None
            fenster = getattr(self, "problem_fenster", None)
            if fenster and fenster.fenster.winfo_exists():       # Schritt 69: neue Befunde sofort zeigen
                fenster.neu_laden()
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
        # Schritt 102: Videos in den Ordner „Videos“ verschieben (Unterordner-Struktur bleibt), Standard aus
        self.videos_verschieben = tk.BooleanVar(value=False)
        v = ttk.Checkbutton(seite, variable=self.videos_verschieben,
                            text=f"Videos in den Ordner „{db.VIDEO_ORDNER}“ verschieben (Unterordner-Struktur bleibt)")
        v.grid(row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))
        Hinweis(v, f"Verschiebt alle Videos (mp4, mov, avi, mpg …) in den Ordner „{db.VIDEO_ORDNER}“ oben im "
                   f"Bilderordner, mit denselben Unterordnern: „Urlaub\\Film 1.mp4“ wird zu "
                   f"„{db.VIDEO_ORDNER}\\Urlaub\\Film_1.mp4“. Die Namen werden dabei wie üblich bereinigt. Steht vorher "
                   f"im Plan, lässt sich mit „Letzte Umbenennung rückgängig“ zurückholen. Fotos bleiben, wo sie sind.")
        leiste = ttk.Frame(seite)
        leiste.grid(row=3, column=0, columnspan=4, sticky="w", pady=(12, 4))
        self.dateinamen_knoepfe = []
        # Schritt 105 (Nutzerwunsch): Knöpfe in der Reihenfolge des Ablaufs - erstellen, ansehen, ausführen
        for beschriftung, befehl, hilfe in (
                ("Plan erstellen", self.dateinamen_plan,
                 "Zeigt, was umbenannt bzw. verschoben würde - ändert noch nichts."),
                ("Plan öffnen", self.dateinamen_plan_oeffnen,
                 "Öffnet den vollständigen Plan (CSV) mit dem in Windows eingestellten Programm."),
                ("Plan ausführen", self.dateinamen_umbenennen,
                 "Erstellt den Plan neu, fragt nach und benennt dann um (und verschiebt Videos, wenn angehakt)."),
                ("Letzte Umbenennung rückgängig", self.dateinamen_rueckgaengig,
                 "Stellt die Namen des letzten Laufs in diesem Ordner wieder her (inkl. KI-Protokoll und Videos)."),
                ("Protokollordner öffnen", self.dateinamen_protokolle_oeffnen,
                 "Öffnet im Explorer den Ordner mit Plan, Konfliktkopien.csv und allen Rückgängig-Protokollen "
                 "dieses Bilderordners (auch älterer Umbenennungen).")):
            k = ttk.Button(leiste, text=beschriftung, command=befehl)
            k.pack(side="left", padx=(0, 8))
            Hinweis(k, hilfe)
            self.dateinamen_knoepfe.append(k)
        ttk.Label(seite, text="Pläne und Rückgängig-Protokolle: " + db.PROTOKOLL_WURZEL,
                  foreground="#666666").grid(row=4, column=0, columnspan=4, sticky="w", pady=(8, 0))

    def setze_dateinamen_knoepfe(self, zustand):
        """Knöpfe der Reiter "Dateinamen" und "Sicherungen" - gesperrt, solange ein Vorgang läuft."""
        for k in (getattr(self, "dateinamen_knoepfe", []) + getattr(self, "berichte_knoepfe", [])
                  + getattr(self, "backup_knoepfe", [])):
            k.configure(state=zustand)

    def _dateinamen_ordner(self):
        if self.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
            return None
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showerror(TITEL, f"Bilderordner nicht gefunden: {ordner or '(leer)'}")
            return None
        if hasattr(self, "berichte_voranstellen"):
            db.BERICHTE_VORANSTELLEN = bool(self.berichte_voranstellen.get())
        if hasattr(self, "videos_verschieben"):
            db.VIDEOS_VERSCHIEBEN = bool(self.videos_verschieben.get())          # Schritt 102
        return ordner

    def _ausgabe_fuer(self, art, nur_zeigen=False):
        """Schritt 86: Ausgabe „lauf“ oder „gesichter“ sichtbar machen (an derselben Stelle, gleicher Rollbalken);
        ohne nur_zeigen schreibt die nächste Aufgabe auch hinein."""
        w = self.ausgaben[art]
        if not nur_zeigen:
            self.log = w
            self._status_merken()
            self.status_besitzer = art                         # Schritt 95: Fortschrittszeile gehört dieser Ausgabe
        elif (art != self.status_besitzer and hasattr(self, "balken") and hasattr(self, "lauf")
              and not self.lauf.laeuft()):
            self._status_merken()                              # Schritt 95: Fortschrittszeile je Ausgabe tauschen
            text, wert, hoechst = self.status_je_ausgabe.get(art, ("", 0, 100))
            self.balken.stop()
            self.balken.configure(mode="determinate", value=wert, maximum=hoechst)
            self.fortschritt_text.configure(text=text)
            self.status_besitzer = art
        if not w.winfo_manager():
            for andere in self.ausgaben.values():
                if andere is not w and andere.winfo_manager():
                    andere.grid_remove()
            w.grid(row=0, column=0, sticky="nsew")
            self.ausgabe_balken.configure(command=w.yview)
            w.configure(yscrollcommand=self.ausgabe_balken.set)

    def _status_merken(self):
        """Schritt 95: Fortschrittszeile und Balken der Ausgabe merken, der sie gerade gehören."""
        try:
            self.status_je_ausgabe[self.status_besitzer] = (self.fortschritt_text.cget("text"),
                                                            float(self.balken.cget("value")),
                                                            float(self.balken.cget("maximum")))
        except (tk.TclError, ValueError):
            pass

    def _starte_aufgabe(self, funktion, titel, nach_ende=None, ausgabe="werkzeuge"):
        self._ausgabe_fuer(ausgabe)                                # Schritt 86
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
            plan = db.lies(db.plan_datei(ordner))
        except Exception:
            plan = []
        if plan:
            messagebox.showinfo(TITEL, f"Plan erstellt: {plan_umfang(plan)}\n\n"
                                       "Einzelheiten stehen im Ausgabefenster unten oder über „Plan öffnen“.\n"
                                       "Es wurde noch nichts geändert - das geschieht erst mit „Plan ausführen“.")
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
            if messagebox.askyesno(TITEL, f"In\n{ordner}\n{plan_umfang(plan)}\n\nJetzt ausführen?\n\n"
                                          "Es wird nichts überschrieben oder gelöscht. Rückgängig ist jederzeit "
                                          "möglich." + gesichter_hinweis_umbenennen(ordner, plan), icon="warning"):
                self._starte_aufgabe(lambda: db.los(ordner), "Dateinamen: Umbenennen",
                                     nach_ende=lambda: self._videos_meldung(ordner))
        self._starte_aufgabe(lambda: db.erstelle_plan(ordner), "Dateinamen: Plan wird erstellt", nach_ende=fragen)

    def _videos_meldung(self, ordner):
        """Schritt 104: Nach dem Umbenennen deutlich sagen, dass und wohin Videos verschoben wurden."""
        try:
            log = db.letztes_log(ordner)
            anzahl = sum(1 for z in db.lies(log) if db.ist_verschoben(z)) if log else 0
        except Exception:
            anzahl = 0
        if not anzahl:
            return
        ziel = db.video_ordner(ordner)
        if waehle_knopf(self.root, f"{ft_zahlen.zahl(anzahl)} Video(s) wurden in den Ordner „{db.VIDEO_ORDNER}“ "
                                   f"verschoben – mit denselben Unterordnern wie vorher:\n{ziel}\n\n"
                                   f"Zurückholen: „Letzte Umbenennung rückgängig“.",
                        [(f"Ordner „{db.VIDEO_ORDNER}“ öffnen", True), ("OK", False)],
                        kopf="VIDEOS VERSCHOBEN", kopf_farbe=OK_GRUEN, symbol="information", fokus=1):
            oeffne(ziel)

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
                "KI-Protokoll. Die Problemfotos aus den alten Berichten merkt sich der Foto-Tagger vorher (Fenster "
                "„Problemfotos“). Ein älterer Bericht bleibt auch, solange der Foto-Tagger ihn noch braucht (KI-Tags sehr "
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
                def aufraeumen():
                    problemfotos_merken(liste)
                    db.berichte_aufraeumen(ordner, liste)
                self._starte_aufgabe(aufraeumen, "Alte Berichte: Papierkorb")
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
            messagebox.showinfo(TITEL, "Es gibt noch keine Protokolle. Sie entstehen mit „Plan erstellen“.")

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
                              f"{ft_zahlen.zahl(len(unerw))} unerwünschte Wörter, {ft_zahlen.zahl(info.get('eigene', 0))} eigene Synonyme, "
                              f"{ft_zahlen.zahl(info.get('bekannt', 0))} bekannte Wörter "
                              f"- eigene Einträge oben haben Vorrang"),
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
        # Schritt 86/95: „Gesichter“ und „Ordner bereinigen“/„Sicherungen“ haben je eine eigene Ausgabe
        name = self._reiter_name()
        art = ("gesichter" if name == "Gesichter" else
               "werkzeuge" if name in ("Ordner bereinigen", "Sicherungen") else "lauf")
        # Schritt 115: Solange etwas läuft, zeigt JEDER Reiter die Ausgabe der laufenden Aufgabe - im Reiter
        # „Gesichter“ stand sonst während eines Laufs noch das alte „Gesichter lernen“ (Nutzer, 24.11.2026)
        if hasattr(self, "lauf") and self.lauf.laeuft():
            art = next((a for a, w in self.ausgaben.items() if w is self.log), art)
        self._ausgabe_fuer(art, nur_zeigen=True)
        self.root.after_idle(self._teiler_anpassen)
        try:
            if self._reiter_name() == "Sicherungen" and not self.lauf.laeuft():     # Schritt 78: Seite liegt in RollSeite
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
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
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
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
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
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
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
            messagebox.showinfo(TITEL, "Es läuft gerade ein Vorgang. Bitte warten Sie, bis er fertig ist.")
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

    def problemfotos_oeffnen(self):
        """Fenster „Problemfotos“ für den eingestellten Bilderordner (Schritt 69); ist es schon offen, nach vorne
        holen und neu einlesen."""
        ordner = self._ordner()
        if not ordner or not os.path.isdir(ordner):
            messagebox.showinfo(TITEL, f"Den Bilderordner gibt es (noch) nicht: {ordner or '(nicht eingestellt)'}")
            return None
        f = self.problem_fenster
        if f and f.fenster.winfo_exists():
            f.neu_laden(ordner)
            f.fenster.deiconify()
            f.fenster.lift()
            f.fenster.focus_set()
            return f
        self.problem_fenster = ProblemFenster(self, ordner)
        return self.problem_fenster

    # ---------- Gesichter (Schritt 71) ----------
    def _gesichter_vorbereiten(self, ordner_noetig=True):
        """Einstellungen übernehmen, ExifTool und Modelle prüfen. Gibt True zurück, wenn es losgehen kann."""
        if self.lauf.laeuft():
            messagebox.showinfo(TITEL, "Es läuft gerade ein Lauf. Bitte warten Sie, bis er fertig ist.")
            return False
        werte = self.werte()
        fehler = uebernehme_einstellungen(werte)
        if fehler:
            messagebox.showerror(TITEL, "Bitte korrigieren:\n\n- " + "\n- ".join(fehler))
            return False
        speichere_einstellungen(werte, self.einstellungs_pfad)
        ok, grund = ft_gesichter.verfuegbar()
        if not ok:
            messagebox.showerror(TITEL, f"Die Gesichtserkennung ist nicht verfügbar: {grund}")
            return False
        pfad, info = finde_exiftool(einlesen("EXIFTOOL_ORDNER", "pfad", werte.get("EXIFTOOL_ORDNER", "")))
        if not pfad:
            messagebox.showerror(TITEL, f"ExifTool: {info}")
            return False
        if ordner_noetig and not os.path.isdir(ft.BILD_ORDNER or ""):
            messagebox.showerror(TITEL, f"Bilderordner nicht gefunden: {ft.BILD_ORDNER or '(leer)'}")
            return False
        return True

    def _gesichter_aufgabe(self, funktion, titel, nach_ende=None):
        ft.ABBRUCH_ANGEFORDERT = False
        self._starte_aufgabe(funktion, titel, nach_ende=nach_ende, ausgabe="gesichter")
        self.stopp_knopf.configure(state="normal")             # Lernen/Suchen lässt sich anhalten
        self._gesichter_stopp("normal")                        # Schritt 109: auch im Reiter „Gesichter“ sichtbar

    def _gesichter_stopp(self, zustand):
        knopf = getattr(self, "gesichter_stopp_knopf", None)
        if knopf is not None:
            try:
                knopf.configure(state=zustand)
            except tk.TclError:
                pass

    def gesichter_status_zeigen(self):
        ok, grund = ft_gesichter.verfuegbar()
        if not ok:
            text = f"Nicht verfügbar: {grund}"
        else:
            try:
                s = ft_gesichter.lade_sammlung()
                n, p = len(s["name"]), len(set(s["name"]))
                text = (f"Gelernt: {ft_zahlen.zahl(n)} Gesichter von {ft_zahlen.zahl(p)} Personen."
                        if n else "Noch nichts gelernt – zuerst „Namen lernen“ (Foto-Bibliothek angeben).")
            except Exception as e:
                text = f"Lernsammlung nicht lesbar ({e})"
        try:
            self.gesichter_status.configure(text=text)
        except tk.TclError:
            pass

    def gesichter_lernen(self):
        if not self._gesichter_vorbereiten(ordner_noetig=False):
            return
        bib = ft.FOTO_BIBLIOTHEK
        if not bib or not os.path.isdir(bib):
            messagebox.showerror(TITEL, "Bitte zuerst die Foto-Bibliothek angeben (der oberste Fotoordner, in dem Sie "
                                        "in digiKam Gesichter benannt haben).")
            return

        def arbeit():
            gelesen, zu_lernen, gesamt, personen = ft_gesichter.lerne_bibliothek(
                bib, abbruch=lambda: ft.ABBRUCH_ANGEFORDERT)
            print(f"Ergebnis: {lern_ergebnis(gelesen, zu_lernen, gesamt, personen)}")
        self._gesichter_aufgabe(arbeit, "Gesichter lernen", nach_ende=self.gesichter_status_zeigen)

    def gesichter_suchen(self, danach_oeffnen=True):
        if not self._gesichter_vorbereiten():
            return
        ordner = ft.BILD_ORDNER

        def arbeit():
            od = ft_gesichter.OrdnerDaten(ordner)
            n = od.suche(abbruch=lambda: ft.ABBRUCH_ANGEFORDERT)
            print(f"Ergebnis: {ft_zahlen.zahl(n)} Fotos untersucht, {ft_zahlen.zahl(len(od.g))} Gesichter im Ordner.")
        self._gesichter_aufgabe(arbeit, "Gesichter suchen",
                                nach_ende=(lambda: self.gesichter_oeffnen(suchen=False)) if danach_oeffnen else None)

    def gesichter_oeffnen(self, suchen=True):
        """Fenster „Gesichter“ für den Bilderordner; noch nicht untersuchte Fotos werden vorher gesucht."""
        if not self._gesichter_vorbereiten():
            return None
        if not len(ft_gesichter.lade_sammlung()["name"]) and not messagebox.askyesno(
                TITEL, "Es wurden noch keine Namen gelernt – dann gibt es keine Vorschläge, nur Gruppen unbekannter "
                       "Gesichter.\n\nTrotzdem öffnen? (Sonst im Reiter „Gesichter“ zuerst „Namen lernen“.)"):
            return None
        od = ft_gesichter.OrdnerDaten(ft.BILD_ORDNER)
        dateien = [os.path.join(w, n) for w, _, ns in os.walk(ft.BILD_ORDNER) for n in ns
                   if n.lower().endswith(ft.ENDUNGEN) and not n.startswith("_")]
        if suchen and any(od.braucht_suche(p) for p in dateien):
            self.gesichter_suchen()                            # öffnet danach selbst
            return None
        f = self.gesichter_fenster
        if f and f.fenster.winfo_exists():
            f.neu_laden()
            f.fenster.deiconify(); f.fenster.lift(); f.fenster.focus_set()
            return f
        self.gesichter_fenster = GesichterFenster(self, od)
        return self.gesichter_fenster

    def gesichter_daten_loeschen(self):
        if not messagebox.askyesno(TITEL, "Alle gelernten Gesichter und die Gesichter-Daten aller Ordner löschen?\n\n"
                                          "Die Namen in Ihren Fotos bleiben. Danach muss neu gelernt werden.",
                                   icon="warning"):
            return
        f = self.gesichter_fenster
        if f and f.fenster.winfo_exists():
            f.fenster.destroy()
        n = ft_gesichter.loesche_lernsammlung()
        messagebox.showinfo(TITEL, f"Gelöscht: {ft_zahlen.zahl(n)} Datei(en).")
        self.gesichter_status_zeigen()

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

    def synonyme_in_bibliothek(self):
        """Schritt 80: eigene Synonyme aus dem (kleinen) Feld in die Bibliothek Eigene_Synonyme.txt übertragen."""
        text = self.vars["TAG_SYNONYME"].get("1.0", "end").strip()
        if not text:
            messagebox.showinfo(TITEL, "Im Feld „Eigene Synonyme“ steht nichts zum Übernehmen.\n\nEinträge in der "
                                       "Bibliothek „Eigene_Synonyme.txt“ bearbeiten: „Bibliotheken öffnen“.")
            return None
        try:
            eintraege = einlesen("TAG_SYNONYME", "synonyme", text)
        except ValueError as e:
            messagebox.showerror(TITEL, str(e))
            return None
        if not ft.BIBLIOTHEK_ORDNER:
            messagebox.showwarning(TITEL, "Es ist kein Bibliotheks-Ordner eingestellt.")
            return None
        n = ft_zahlen.zahl(len(eintraege))
        if not messagebox.askyesno(TITEL, f"{n} eigene(s) Synonym(e) in die Bibliothek „Eigene_Synonyme.txt“ übernehmen?"
                                          f"\n\nSie gelten dort genauso (genau so geschrieben, mit Vorrang). Das Feld "
                                          f"wird danach geleert. Vorher werden die Einstellungen und die Bibliothek "
                                          f"automatisch gesichert."):
            return None
        try:
            auto_sicherung(self.werte(), self.einstellungs_pfad)
            sicherung = os.path.join(auto_sicherungs_ordner(self.einstellungs_pfad),
                                     time.strftime("Eigene_Synonyme_%Y-%m-%d_%H-%M-%S.txt"))
            neu, ersetzt = ft.uebernimm_eigene_synonyme(ft.BIBLIOTHEK_ORDNER, eintraege, sicherung)
        except OSError as e:
            messagebox.showerror(TITEL, f"Übernehmen nicht möglich:\n{e}\n\nDas Feld bleibt unverändert.")
            return None
        self.vars["TAG_SYNONYME"].delete("1.0", "end")
        speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.bibliothek_aktualisieren()
        messagebox.showinfo(TITEL, f"{ft_zahlen.zahl(neu)} Synonym(e) in „Eigene_Synonyme.txt“ übernommen"
                                   + (f" ({ft_zahlen.zahl(ersetzt)} gleichnamige(r) Eintrag/Einträge dort ersetzt)"
                                      if ersetzt else "") + ".")
        return neu

    def auto_sicherungen_oeffnen(self):
        ordner = auto_sicherungs_ordner(self.einstellungs_pfad)
        os.makedirs(ordner, exist_ok=True)
        oeffne(ordner)

    def beim_schliessen(self):
        # Schritt 88: offenes Fenster „Gesichter“ mit bestätigten, noch nicht geschriebenen Namen - erst fragen
        f = getattr(self, "gesichter_fenster", None)
        if f and f.fenster.winfo_exists() and not self.lauf.laeuft():
            wahl = f.offene_namen_fragen("Programm")
            if wahl is None:
                return
            if wahl == "schreiben":
                if f.schreiben(bestaetigt=True, danach_schliessen=True):
                    self.schliessen_nach_ende = True           # schließt nach dem Schreiben selbst
                return
        if self.lauf.laeuft():
            if messagebox.askyesno(TITEL, "Ein Lauf ist aktiv. Nach dem aktuellen Bild stoppen und schließen?\n"
                                          "(Protokoll und CSV werden gespeichert.)"):
                self.schliessen_nach_ende = True
                self.stoppen()
            return
        speichere_einstellungen(self.werte(), self.einstellungs_pfad)
        self.fenster_merken()                            # Schritt 82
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
