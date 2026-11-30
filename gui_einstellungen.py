"""Fotiqueta: Einstellungen der Oberfläche: Felder, Standardwerte, Laden, Speichern, Sichern.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import re
import glob
import json
import time
import shutil
import zipfile
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in Meldungen (Schritt 175)
import ft_tiere                        # Schritt 192: Tier-Daten im Umzug (nicht in der Fassade des Kerns)
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen


TITEL = f"Fotiqueta – der lokale Foto-Tagger V{ft.VERSION}"


KEIN_FENSTER = 0x08000000 if os.name == "nt" else 0       # CREATE_NO_WINDOW


# ----------------------------------------------------------------------------------------------------------------
# Was die Oberfläche anzeigt: (Schlüssel, Typ, Beschriftung, Hilfetext, Reiter)
# ----------------------------------------------------------------------------------------------------------------
FELDER = [
    ("BILD_ORDNER", "pfad", "Bilderordner", "Wird inklusive aller Unterordner bearbeitet.", "oben"),
    ("MODELL", "modell", "KI-Modell",
     "Modelle, die der KI-Server (LM Studio oder Ollama) gerade anbietet - nur Modelle mit Bildverständnis (Vision). "
     "Leer = erstes verfügbares Modell.", "oben"),
    # --- Fotos taggen ---
    ("NUR_ANALYSIEREN", "bool", "Nur analysieren (Bestandsaufnahme ohne KI, nichts verändern)",
     "Zählt nur, welche Bilder schon Tags haben, und schreibt die CSV. Ein KI-Server wird nicht gebraucht.", "Fotos taggen"),
    ("NUR_VERGLEICHEN", "bool", "Vergleichsmodus (KI analysiert, Bilder bleiben unverändert)",
     "Ergebnisse nur in der CSV und in _Modellvergleich_Uebersicht.csv - zum Vergleichen von Modellen und "
     "Einstellungen. Je Modell einen Lauf machen.", "Fotos taggen"),
    ("VERGLEICH_NAME", "text", "Bezeichnung des Vergleichslaufs (optional)",
     "z. B. 'ohne Vorlage' - wird an die Spalten der Vergleichsübersicht gehängt, um Einstellungen mit demselben "
     "Modell zu vergleichen.", "Fotos taggen"),
    ("PROBELAUF_AKTIV", "bool", "Probelauf: nach dieser Anzahl Bilder stoppen",
     "Zum Testen. Gezählt werden Bilder, die geändert (bzw. im Vergleichsmodus analysiert) wurden.", "Fotos taggen"),
    ("PROBELAUF_ANZAHL", "int", "Anzahl Bilder im Probelauf",
     "So viele Bilder verarbeitet der Probelauf, dann stoppt er. Gezählt werden Bilder, die geändert (bzw. im "
     "Vergleichsmodus analysiert) wurden – übersprungene zählen nicht. Wirkt nur mit dem Häkchen „Probelauf“.",
     "Fotos taggen"),
    ("BEREITS_GETAGGTE_UEBERSPRINGEN", "bool", "Bereits getaggte Bilder überspringen",
     "Bilder mit Sach-Tags oder Beschreibung (auch aus digiKam) werden ausgelassen. Nur Gesichter/Personen "
     "zählen nicht als getaggt. Für reine Nachträge neuer Fotos einschalten.", "Fotos taggen"),
    ("EXIFTOOL_MARKER_UEBERSPRINGEN", "bool", "Von Fotiqueta bearbeitete Bilder überspringen",
     "Bilder mit dem Fotiqueta-Marker werden ausgelassen - praktisch zum Fortsetzen nach einem Abbruch.", "Fotos taggen"),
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
     "Z. B. 'Parroquia' macht aus 'Parroquia San José' den Ort 'San José'. Mehrere mit Komma trennen. Leer = aus.", "Fotos taggen"),
    # --- Metadaten schreiben / Sicherungen ---
    # SICHERUNG_ERSTELLEN ist KEINE Einstellung mehr: im Programm immer an (Nutzer 27.11.2026: „Nie ohne Sicherung“)
    ("SICHERUNG_ORDNER", "pfad", "Sicherungsordner",
     "Außerhalb von OneDrive und außerhalb des Bilderordners. Leer = 'bild.jpg_original' neben dem Bild "
     "(wird mit OneDrive hochgeladen und blockiert wiederholtes Taggen).", "Sicherungen"),
    ("KI_TAGS_ERSETZEN", "bool", "Frühere KI-Tags ersetzen statt anhäufen",
     "Eigene Tags, Personen und digiKam-/Lightroom-Tags bleiben immer erhalten.", "Metadaten schreiben"),
    ("ALLE_TAGS_ERSETZEN", "bool", "ALLE vorhandenen Tags ersetzen (auch eigene und aus digiKam)",
     "Vorsicht: Alle Sach-Tags eines Fotos werden durch die neuen KI-Tags ersetzt – auch selbst vergebene und die "
     "digiKam-/Lightroom-Hierarchie. Es bleiben nur Personen (auch „Personen/…“) und Ortstags (Ort, Bundesland, Land, "
     "Zweig „Orte/…“); feste Tags (Feste Tags & Ort je Ordner) kommen wieder hinein. Vorhandene Tags gehen dann nicht als "
     "Kontext an die KI. Startet nur mit Sicherung. Tipp: erst im Vergleichsmodus ansehen, was wegfiele, und "
     "„Bereits getaggte Bilder überspringen“ ausschalten. Beschreibungen: eigenes Häkchen darunter. "
     "digiKam danach: „Metadaten aus Dateien neu einlesen“. Standard aus.", "Metadaten schreiben"),
    ("KI_BESCHREIBUNG_ERSETZEN", "bool", "Von Fotiqueta geschriebene Beschreibungen ersetzen",
     "Für den Wechsel zu einem besseren Modell: Eine Beschreibung, die Fotiqueta selbst geschrieben hat und die "
     "seitdem niemand geändert hat, wird durch die neue ersetzt. Eigene oder in digiKam geänderte Beschreibungen "
     "bleiben immer. Aus = vorhandene Beschreibungen werden nie überschrieben.", "Metadaten schreiben"),
    ("ALTE_CSV_AUSWERTEN", "bool", "Alte KI-Tags aus früheren CSV-Berichten erkennen",
     "Für Bilder, die mit älteren Versionen (v5 und früher) getaggt wurden.", "Metadaten schreiben"),
    ("UNVERAENDERTE_NICHT_SCHREIBEN", "bool", "Unveränderte Bilder nicht neu schreiben",
     "Schont OneDrive: kein erneuter Upload, wenn sich nichts ändert.", "Metadaten schreiben"),
    ("DATEIDATUM_ERHALTEN", "bool", "Änderungsdatum der Dateien erhalten",
     "Wichtig für die Sortierung nach Datum im Explorer.", "Metadaten schreiben"),
    ("CSV_EXPORTIEREN", "bool", "CSV-Bericht im Bilderordner speichern",
     "Dateiname _Tagging_Auswertung_DATUM.csv, im Vergleichsmodus _Tagging_Vergleich_DATUM.csv. Semikolon-getrennt, UTF-8 - öffnet mit jeder Tabellenkalkulation (z. B. LibreOffice Calc, Microsoft Excel) "
     "oder einem Texteditor. Die Problemfotos merkt sich Fotiqueta auch ohne CSV-Bericht (Fenster "
     "„Problemfotos“).", "Metadaten schreiben"),
    ("IPTC_NORMGERECHT", "bool", "IPTC-Werte normgerecht kürzen",
     "IPTC erlaubt nur begrenzte Längen (Schlagwort 64 Bytes). XMP behält immer den vollen Text.",
     "Metadaten schreiben"),
    # digiKam: seit 27.11.2026 im Unterreiter „Metadaten“ (bestimmt, wie geschrieben wird; „ohne scrollen“)
    ("DIGIKAM_TAGSLIST_ERGAENZEN", "bool", "KI-Tags auch in die digiKam-TagsList eintragen",
     "Nur bei Bildern, die schon eine digiKam-TagsList haben; sonst zeigt digiKam die neuen Tags nicht.",
     "Metadaten schreiben"),
    ("DIGIKAM_KI_ELTERNTAG", "text", "Eltern-Tag in digiKam",
     "KI-Tags erscheinen in digiKam darunter, z. B. 'KI-Tags/Hund'. Leer = ohne Eltern-Tag.", "Metadaten schreiben"),
    ("DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN", "bool", "Vorhandene digiKam-Hierarchie nutzen",
     "Statt 'KI-Tags/Hund' einen vorhandenen Pfad wie 'Tiere/Hund' verwenden.", "Metadaten schreiben"),
    # --- Schlagwörter ---
    ("VORHANDENE_TAGS_ALS_VORLAGE", "bool", "Vorhandene Tags der KI als Vorlage geben",
     "Für einheitliche Schreibweise mit deinem Bestand. Mehr Vorlage = die KI übernimmt eher unpassende Begriffe.",
     "Schlagwörter"),
    ("MAX_VORLAGE_TAGS", "int", "Höchstzahl Vorlage-Tags", "Mehr Tags machen den Prompt länger.", "Schlagwörter"),
    ("TAG_ANZAHL", "text", "Gewünschte Tag-Anzahl", "z. B. 4-6. Weniger Tags = weniger Vermutungen.",
     "Schlagwörter"),
    ("HAUPTKATEGORIEN", "liste", "Hauptkategorien (mit Komma getrennt)",
     "Die KI nimmt daraus 1-2 Oberbegriffe, wenn sie eindeutig passen. Leer = aus. Schreibt die KI fast nur diese "
     "Liste ab, fragt Fotiqueta einmal nach; hilft das nicht, steht das Foto im Fenster „Problemfotos“.",
     "Schlagwörter"),
    ("UNERWUENSCHTE_TAGS", "menge", "Eigene unerwünschte Tags (mit Komma getrennt)",
     "Zusätzlich zur Bibliothek 'Unerwuenschte_Tags_Deutsch.txt': diese Tags werden verworfen.",
     "Schlagwörter"),
    ("GESCHUETZTE_TAGS", "menge", "Geschützte Tags (mit Komma getrennt)",
     "Schutzliste (Schritt 140): diese Tags fallen nie weg – weder bei „ALLE vorhandenen Tags ersetzen“ noch bei "
     "„Frühere KI-Tags ersetzen“ oder „Unerwünschte auch aus vorhandenen Tags“. Für Anlass-Tags, die die KI nicht "
     "sehen kann (Firmenfeier, Messe, Dienstreise …). Zusätzlich zur Bibliothek „Geschuetzte_Tags.txt“ (dort auch "
     "ganze digiKam-Zweige als „Vereine/*“); im Tag-Editor per Rechtsklick „Tag schützen“.", "Schlagwörter"),
    ("SCHUTZLISTE_AKTIV", "bool", "Schutzliste aktiv",
     "An = geschützte Tags (Feld darunter und „Geschuetzte_Tags.txt“) bleiben immer erhalten. Aus = Verhalten wie "
     "früher (die Liste bleibt gespeichert).", "Schlagwörter"),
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
    # Schritt 176: KI-Server wählbar (LM Studio, Ollama, ohne KI)
    ("KI_SERVER", "text", "KI-Server",
     "LM Studio oder Ollama (beide lokal) - oder „Ohne KI“: dann gibt es kein automatisches Taggen, aber Gesichter, "
     "Tag-Editor, feste Tags & Ort, die Werkzeuge und „Nur analysieren“ gehen weiter, ohne Fehlermeldungen.",
     "KI-Einstellungen"),
    ("LM_STUDIO_URL", "text", "Adresse des KI-Servers", "LM Studio: http://127.0.0.1:1234/v1, Ollama: "
     "http://127.0.0.1:11434/v1 (wird beim Wechsel des Servers vorgeschlagen). 127.0.0.1 ist schneller als "
     "„localhost“, das unter Windows je Verbindung ca. 2 s kostet (erst IPv6, dann IPv4).", "KI-Einstellungen"),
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
    ("MARKER_OHNE_PROTOKOLL_ALS_KI", "bool", "Kopierte Ordner: frühere Fotiqueta-Inhalte als KI-Inhalte behandeln",
     "Gilt nur für Ordner ganz ohne Vorgeschichte (kein KI-Protokoll, keine alten Berichte), z. B. eine Kopie: Trägt "
     "ein Foto Fotiqueta-Marker, werden seine Tags (und mit „Beschreibungen ersetzen“ die Beschreibung) wie "
     "frühere KI-Tags ersetzt. Eigene Tags, die nach dem früheren Lauf dazukamen, würden mit ersetzt.",
     "Metadaten schreiben"),
    # --- Schritt 71: Gesichter ---
    ("GESICHTER_IM_LAUF", "bool", "Beim Taggen die Gesichter gleich mitsuchen",
     "Nach dem Taggen sucht Fotiqueta in den bearbeiteten Fotos die Gesichter (etwa 0,3 s je Foto, ohne "
     "Grafikkarte). Danach im Fenster „Gesichter“ Namen bestätigen. Geschrieben wird erst dort. Im normalen "
     "Durchlauf; im Vergleichsmodus nur mit „auch im Vergleichsmodus“, bei „Nur analysieren“ nie (dann „Gesichter "
     "im Bilderordner suchen“).",
     "Gesichter"),
    ("GESICHTER_IM_VERGLEICH", "bool", "auch im Vergleichsmodus",
     "Sucht die Gesichter auch nach einem Vergleichslauf – erst nach dem letzten Foto, damit die Zeit je Foto für den "
     "Modellvergleich unverfälscht bleibt. In die Fotos wird dabei nichts geschrieben; die gefundenen Gesichter stehen "
     "danach im Fenster „Gesichter“ bereit (Daten nur in %APPDATA%). Wirkt nur, wenn „Beim Taggen die Gesichter "
     "gleich mitsuchen“ an ist.",
     "Gesichter"),
    ("FOTO_BIBLIOTHEK", "pfad", "Foto-Bibliothek (zum Lernen der Namen)",
     "Oberster Fotoordner mit benannten Gesichtern – z. B. in digiKam oder schon mit Fotiqueta benannt (meist Ihr "
     "ganzer Bilder-Ordner). Daraus "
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
    ("PERSONEN_ELTERNTAG", "text", "Zweig für Personennamen",
     "Wie in digiKam üblich: „Personen/Name“. Nur ändern, wenn Ihr Personen-Zweig anders heißt (z. B. People).",
     "Gesichter"),
    # --- Schritt 188: Haustiere ---
    ("TIERE_IM_LAUF", "bool", "Beim Taggen die Tiere gleich mitsuchen",
     "Nach dem Taggen sucht Fotiqueta in den bearbeiteten Fotos Hunde und Katzen (etwa 0,12 s je Foto, ohne "
     "Grafikkarte). Benannt und geschrieben wird erst unter „Haustiere“ › „Tiere zuordnen“. Nur im normalen "
     "Durchlauf; im Vergleichsmodus nur mit „auch im Vergleichsmodus“, bei „Nur analysieren“ nie.", "Haustiere"),
    ("TIERE_IM_VERGLEICH", "bool", "auch im Vergleichsmodus",
     "Sucht die Tiere auch nach einem Vergleichslauf – erst nach dem letzten Foto, damit die Zeit je Foto für den "
     "Modellvergleich unverfälscht bleibt. In die Fotos wird dabei nichts geschrieben; die gefundenen Tiere stehen "
     "danach unter „Haustiere“ bereit. Wirkt nur, wenn „Beim Taggen die Tiere gleich mitsuchen“ an ist.", "Haustiere"),
    ("TIER_MIN_PX", "int", "Mindestgröße eines Tiers (Pixel)",
     "Kleinere Tiere (weit weg, im Hintergrund) werden nicht vorgelegt. Gemessen an der kürzeren Seite des Tiers, "
     "bezogen auf ein Foto mit 1.600 px langer Seite. Standard 64.", "Haustiere"),
    ("TIER_MIN_SCHAERFE", "int", "Mindestschärfe eines Tiers",
     "Verwischte Tiere werden nicht vorgelegt. Gemessen am Tier selbst – eigene Skala, nicht vergleichbar mit der "
     "Schärfe der Gesichter. Dunkle Tiere haben von Natur aus niedrigere Werte. Standard 40 (an echten Fotos "
     "abgestimmt: kein scharfer Hund lag darunter). 0 = aus.", "Haustiere"),
    ("TIER_VORSCHLAEGE", "int", "Vorschläge",
     "Vorsichtig: weniger Vorschläge, fast nie falsch. Großzügig: mehr Vorschläge, mehr davon zum Prüfen. "
     "Ausgewogen (Mitte) = im Blindtest erprobte Voreinstellung.", "Haustiere"),
    ("TIER_GRUPPIERUNG", "int", "Unbekannte gruppieren",
     "Streng: kleine Gruppen, fast immer nur ein Tier. Locker: größere Gruppen, eher gemischt. Ausgewogen (Mitte) "
     "= Voreinstellung.", "Haustiere"),
    ("TIERE_ELTERNTAG", "text", "Zweig für Tiernamen",
     "„Haustiere/Name“ – bewusst nicht „Tiere“: dort stehen in digiKam oft Tierarten („Tiere/Hund“), die sonst als "
     "Namen gelten würden. Alles unter diesem Zweig gilt als Tiername – deshalb dort keine Tierarten ablegen "
     "(nicht „Haustiere/Hund“). Auch verschachtelt möglich („Tiere/Haustiere“). Nur ändern, wenn Ihr Zweig für "
     "Tiernamen anders heißt.", "Haustiere"),
]


REITER = ["Fotos taggen", "Gesichter", "Haustiere", "Metadaten schreiben", "Schlagwörter", "KI-Einstellungen",
          "Sicherungen", "Ordner bereinigen"]  # Schritt 188: „Haustiere“                        # nach Arbeitsablauf (Schritt 51; "Ordner bereinigen" seit


                                                         # Schritt 63, vorher "Dateinamen bereinigen"; "Gesichter" 71,
                                                         # seit Schritt 90 direkt neben "Fotos taggen" - Nutzerwunsch)
# Start/Stopp nur unter den vier Einstellungs-Reitern. Schritt 98: NICHT auf der Seite „Gesichter“ - „Start“ dort startete
# den Tagging-Lauf, der Nutzer erwartete die Gesichtserkennung (der Reiter hat eigene Knöpfe).
MIT_STARTLEISTE = [r for r in REITER[:6] if r not in ("Gesichter", "Haustiere")]


NUR_GUI = {"PROBELAUF_AKTIV", "EXIFTOOL_ORDNER"}


# Anzeigefilter im Reiter "Sicherungen"
ANZEIGE_ALLE, ANZEIGE_MIT_FOTO, ANZEIGE_OHNE_FOTO = "Alle", "Nur mit Foto", "Nur ohne Foto (verwaist)"


ANSICHT_LAEUFE, ANSICHT_FOTOS = "Läufe", "Einzelne Fotos"


MINIMUM = {"PROBELAUF_ANZAHL": 1, "GEO_MAX_FEHLER": 0, "MAX_VORLAGE_TAGS": 0, "MAX_BILDSEITE": 0,
           "KI_MIN_TAGS": 0, "KI_MAX_TAGS": 0, "MAX_ANTWORT_TOKENS": 0, "KI_TIMEOUT": 10, "KI_MAX_FEHLER_FOLGE": 0,
           "UNSCHAERFE_GRENZE": 0, "GESICHT_MIN_PX": 40, "GESICHT_MIN_SCHAERFE": 0,
           "GESICHT_VORSCHLAEGE": -2, "GESICHT_GRUPPIERUNG": -2, "TIER_MIN_PX": 16, "TIER_MIN_SCHAERFE": 0, "TIER_VORSCHLAEGE": -2,
           "TIER_GRUPPIERUNG": -2}


MAXIMUM = {"GESICHT_VORSCHLAEGE": 2, "GESICHT_GRUPPIERUNG": 2, "TIER_VORSCHLAEGE": 2, "TIER_GRUPPIERUNG": 2}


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
    """Werte aus Fotiqueta_kern.py (Stand beim Programmstart), dazu sichere Vorgaben der Oberfläche."""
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


TAGEDITOR_PRUEFT = ("SICHERUNG_ORDNER", "EXIFTOOL_ORDNER")


def uebernehme_einstellungen(werte, pruefe=None):
    """Prüft alle Werte und setzt sie in Fotiqueta_kern. Gibt Fehlermeldungen zurück; bei Fehlern wird NICHTS
    übernommen. Schritt 137: `pruefe` (Schlüssel) - nur Fehler dieser Felder zählen; fehlerhafte andere Felder werden
    still übergangen (alter Wert bleibt). Für den Tag-Editor, der z. B. keinen gültigen Bilderordner braucht."""
    def zaehlt(k):
        return pruefe is None or k in pruefe
    fehler, neu = [], {}
    for k, typ, *_ in FELDER:
        if k == "PROBELAUF_ANZAHL" and not werte.get("PROBELAUF_AKTIV"):
            neu[k] = 0
            continue
        try:
            neu[k] = einlesen(k, typ, werte.get(k, STANDARD.get(k, "")))
        except ValueError as e:
            if zaehlt(k):
                fehler.append(str(e))
    ordner = neu.get("BILD_ORDNER", "")
    if not ordner or not os.path.isdir(ordner):
        if zaehlt("BILD_ORDNER"):
            fehler.append(f"Bilderordner nicht gefunden: {ordner or '(leer)'}")
        else:
            neu.pop("BILD_ORDNER", None)
    if neu.get("KI_SERVER") not in ft.KI_SERVER_ARTEN:                # Schritt 176
        neu["KI_SERVER"] = STANDARD.get("KI_SERVER", "lmstudio")
    if neu.get("KI_SERVER") != "aus" and not str(neu.get("LM_STUDIO_URL", "")).startswith(("http://", "https://")):
        if zaehlt("LM_STUDIO_URL"):
            fehler.append("Adresse des KI-Servers muss mit http:// beginnen")
        else:
            neu.pop("LM_STUDIO_URL", None)
    if not neu.get("TAG_ANZAHL"):
        if zaehlt("TAG_ANZAHL"):
            fehler.append("Gewünschte Tag-Anzahl darf nicht leer sein")
        else:
            neu.pop("TAG_ANZAHL", None)
    # Schritt 199 (Code-Prüfung): Tier-Zweig nie leer (sonst „/Luna“, nie wieder erkannt) und ohne Leerzeichen am Rand
    teile = [t.strip() for t in re.split(r"[/|]", str(neu.get("TIERE_ELTERNTAG", ""))) if t.strip()]
    if "TIERE_ELTERNTAG" in neu:
        if teile:
            neu["TIERE_ELTERNTAG"] = "/".join(teile)
        elif zaehlt("TIERE_ELTERNTAG"):
            fehler.append("Zweig für Tiernamen darf nicht leer sein (Standard: Haustiere)")
        else:
            neu.pop("TIERE_ELTERNTAG", None)
    if neu.get("EXIFTOOL_ORDNER") and not os.path.isdir(neu["EXIFTOOL_ORDNER"]):
        fehler.append(f"ExifTool-Ordner nicht gefunden: {neu['EXIFTOOL_ORDNER']}")
    if fehler:
        return fehler
    for k, wert in neu.items():
        if k not in NUR_GUI:
            setattr(ft, k, wert)
    ft.SICHERUNG_ERSTELLEN = True          # Nutzer 27.11.2026: „Nie ohne Sicherung“ - nicht abschaltbar
    return []


def einstellungs_datei():
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Fotiqueta", "gui_einstellungen.json")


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

# ---------- Schritt 206: neue Vorgaben bei Updates ----------
# Nutzer 30.11.2026: gespeicherte Werte haben immer Vorrang - eine verbesserte Programm-Vorgabe kam deshalb nie an
# (Vorsilben: gespeichert „Parroquia“, Vorgabe seit Schritt 199 „Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde“).
# Jetzt wird mit den Einstellungen gespeichert, welche Vorgaben dabei galten („_vorgaben“). Beim Laden je Feld:
#   Wert = frühere Vorgabe (nie selbst geändert)  -> neue Vorgabe still übernehmen (VORGABEN_UEBERNOMMEN)
#   Wert selbst geändert, Vorgabe inzwischen neu  -> Wert bleibt, einmal nachfragen (NEUE_VORGABEN)
# Persönliche Felder (Ordner, Modell) bleiben immer. Vorher wird automatisch gesichert (beim Programmstart).
VORGABEN_PERSOENLICH = {"BILD_ORDNER", "MODELL", "SICHERUNG_ORDNER", "FOTO_BIBLIOTHEK", "EXIFTOOL_ORDNER"}
# Frühere Vorgaben für Einstellungen, die noch ohne „_vorgaben“ gespeichert wurden (vor Schritt 206). Ergänzen, wenn
# sich eine Vorgabe ändert, damit auch ältere Einstellungen sie bekommen.
FRUEHERE_VORGABEN = {
    "ORTSNAMEN_VORSILBEN_ENTFERNEN": ("Parroquia",),                  # bis Schritt 198
    "LM_STUDIO_URL": ("http://localhost:1234/v1",),                    # bis Schritt 132
}
VORGABEN_UEBERNOMMEN = []   # [(Schlüssel, bisheriger Wert, neue Vorgabe)] - still übernommen
NEUE_VORGABEN = []          # [(Schlüssel, eigener Wert, neue Vorgabe)] - Nutzer fragen


def _vorgabe_gleich(a, b):
    """Werte vergleichen, ohne dass Leerzeichen um Kommas oder Groß-/Kleinschreibung bei Wahr/Falsch zählen."""
    norm = lambda w: re.sub(r"\s*,\s*", ", ", str(w).strip()) if not isinstance(w, bool) else w
    return norm(a) == norm(b)


def gespeicherte_vorgaben():
    """Die Vorgaben, die beim Speichern mitgeschrieben werden."""
    return {k: v for k, v in STANDARD.items() if k not in NUR_GUI and k not in VORGABEN_PERSOENLICH}


def gleiche_vorgaben_ab(werte, gespeichert):
    """Schritt 206: neue Programm-Vorgaben in geladene Werte übernehmen (siehe oben). Füllt VORGABEN_UEBERNOMMEN und
    NEUE_VORGABEN; ändert werte direkt."""
    del VORGABEN_UEBERNOMMEN[:], NEUE_VORGABEN[:]
    alte = gespeichert.get("_vorgaben") if isinstance(gespeichert.get("_vorgaben"), dict) else {}
    for k, neu in gespeicherte_vorgaben().items():
        if k not in gespeichert or k not in werte:
            continue                                          # nie gespeichert: gilt ohnehin die Vorgabe
        # mitgespeicherte Vorgabe gilt allein; die Liste früherer Vorgaben nur für Einstellungen von vor Schritt 206
        # (sonst würde nach „Meine Werte behalten“ bei jedem Start wieder gefragt)
        frueher = [alte[k]] if k in alte else list(FRUEHERE_VORGABEN.get(k, ()))
        frueher = [f for f in frueher if not _vorgabe_gleich(f, neu)]
        if not frueher or _vorgabe_gleich(werte[k], neu):
            continue                                          # Vorgabe unverändert bzw. Wert schon neu
        if any(_vorgabe_gleich(werte[k], f) for f in frueher):
            VORGABEN_UEBERNOMMEN.append((k, werte[k], neu))
            werte[k] = neu
        else:
            NEUE_VORGABEN.append((k, werte[k], neu))


def lade_einstellungen(pfad=None, start=False):
    """Gespeicherte Einstellungen (sonst Standardwerte). Schritt 72: Eine beschädigte Datei wird nicht mehr still
    übergangen - sie wird als „…defekt_DATUM.json“ aufbewahrt (sonst überschriebe das nächste Speichern sie) und
    LADE_FEHLER nennt den Grund; die Oberfläche zeigt ihn beim Start an. start=True (Programmstart): vor dem
    Übernehmen neuer Vorgaben automatisch sichern (Schritt 206)."""
    global LADE_FEHLER
    LADE_FEHLER = ""
    del VORGABEN_UEBERNOMMEN[:], NEUE_VORGABEN[:]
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
            elif (k in werte and isinstance(werte[k], str) and isinstance(v, (int, float))
                  and not isinstance(v, bool)):
                # Schritt 175: Regler (IntVar) speichern Zahlen, die Vorgabe ist Text - vorher wurden „Vorschläge“ und
                # „Unbekannte gruppieren“ deshalb bei jedem Start/Import auf die Vorgabe zurückgesetzt
                werte[k] = str(v)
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
        vorher = dict(werte)
        gleiche_vorgaben_ab(werte, gespeichert)        # Schritt 206
        if VORGABEN_UEBERNOMMEN and start:
            try:
                auto_sicherung(vorher, datei)
            except OSError:
                pass
    except Exception as e:                             # Umstellung alter Stände: gelesene Werte bleiben gültig
        LADE_FEHLER = (f"Einstellungen geladen, aber die Umstellung von einer älteren Version war nicht ganz möglich "
                       f"({e}). Bitte die Einstellungen kurz prüfen.")
    return werte


def speichere_einstellungen(werte, pfad=None):
    try:
        pfad = pfad or einstellungs_datei()
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        # Schritt 200 (externe Prüfung): erst in eine Zwischendatei, dann ersetzen - ein Absturz mitten im Schreiben
        # hinterließ sonst eine leere/kaputte Einstellungsdatei
        tmp = f"{pfad}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(werte, _synonyme_stand=SYNONYME_STAND, _vorgaben=gespeicherte_vorgaben()), f,
                      ensure_ascii=False, indent=1)
        for versuch in range(5):                       # OneDrive/Virenscanner sperren kurz
            try:
                os.replace(tmp, pfad)
                break
            except PermissionError:
                if versuch == 4:
                    raise
                time.sleep(0.2)
    except OSError:
        try:
            os.remove(tmp)
        except (OSError, NameError):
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
    daten = dict(werte, _synonyme_stand=SYNONYME_STAND, _fotiqueta=ft.VERSION, _vorgaben=gespeicherte_vorgaben(),
                 _gesichert=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    return pfad


def auto_sicherung(werte, einstellungs_pfad=None):
    """Sicherung mit Zeitstempel vor dem Zurücksetzen. Hält die letzten MAX_AUTO_SICHERUNGEN Dateien."""
    ordner = auto_sicherungs_ordner(einstellungs_pfad)
    stamm = time.strftime("Einstellungen_%Y-%m-%d_%H-%M-%S")
    pfad, n = os.path.join(ordner, stamm + ".json"), 0
    while os.path.exists(pfad):            # Schritt 143: zwei Sicherungen in derselben Sekunde überschrieben sich
        n += 1
        pfad = os.path.join(ordner, f"{stamm}_{n}.json")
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
        raise ValueError("Die Datei enthält keine Fotiqueta-Einstellungen.")
    return lade_einstellungen(pfad)          # gleiche Prüfung und Ergänzung wie beim Programmstart


# ---------- Umzug auf einen neuen Rechner (Schritt 173) ----------
# Nutzer 28.11.2026: „Ich installiere Fotiqueta auf einem neuen Rechner und kann alles Nötige einfach importieren und
# genauso weitermachen.“ EINE ZIP-Datei mit Einstellungen, allen Bibliotheken, den Tag-Editor-Einstellungen und auf
# Wunsch den Gesichter-Daten. NICHT hinein (passt nur zum alten Rechner): Fensterposition, Desktop-Verknüpfung,
# Rückgängig-Protokolle von „Ordner bereinigen“, automatische Einstellungs-Sicherungen. Was mit den Fotos wandert
# (KI-Protokoll, feste Tags & Ort, Problemfotos), liegt in den Fotoordnern; die Lauf-Sicherungen sind meist zu groß.
UMZUG_KENNUNG = "fotiqueta_umzug.json"
UMZUG_EINSTELLUNGEN = "gui_einstellungen.json"
UMZUG_TAGEDITOR = "tag_editor.json"
UMZUG_PFADE = ("BILD_ORDNER", "SICHERUNG_ORDNER", "FOTO_BIBLIOTHEK", "EXIFTOOL_ORDNER")
# Schritt 175 (Code-Prüfung): nur diese Dateiarten werden eingespielt - eine untergeschobene Export-Datei konnte sonst
# z. B. eine „exiftool.exe“ in die Bibliotheken legen und per Einstellung beim nächsten Start ausführen lassen
UMZUG_ENDUNGEN = {"Bibliotheken": (".txt",), "Gesichter": (".npz", ".json", ".jpg"),
                  "Tiere": (".npz", ".json", ".jpg")}     # Schritt 192: Tier-Daten (immer dabei, nicht biometrisch)
# Nicht übernommen (gelten für DIESEN Rechner): ExifTool-Ordner (ein mitgebrachter Pfad könnte auf ein fremdes
# Programm zeigen); die KI-Adresse nur, wenn sie lokal ist (sonst gingen die Fotos an einen fremden Server)
UMZUG_NICHT_UEBERNEHMEN = ("EXIFTOOL_ORDNER",)
UMZUG_MAX_VOR_IMPORT = 3              # automatische Sicherungen vor einem Import, die aufgehoben werden
UMZUG_MAX_BYTES = 4 * 2 ** 30         # Schritt 200: höchstens 4 GB entpackt (große Gesichter-Daten passen gut hinein)
UMZUG_STAGING = "_Import_Zwischenstand"


def _umzug_temp(n):
    """Halb geschriebene Dateien (…tmp, …tmp.npz, …import_tmp) - nie exportieren."""
    n = n.lower()
    return ".tmp" in n or n.endswith("_tmp") or "import_tmp" in n


def _umzug_dateien(ordner, praefix):
    """[(Name im ZIP, Pfad)] aller Dateien eines Ordners (ohne halb geschriebene Temp-Dateien)."""
    erg = []
    if ordner and os.path.isdir(ordner):
        for wurzel, ordner_namen, namen in os.walk(ordner):
            ordner_namen[:] = [o for o in ordner_namen if o != UMZUG_STAGING]
            for n in sorted(namen):
                if _umzug_temp(n):
                    continue
                p = os.path.join(wurzel, n)
                erg.append((praefix + os.path.relpath(p, ordner).replace(os.sep, "/"), p))
    return erg


def exportiere_alles(werte, ziel, mit_gesichter=False):
    """Schreibt die Umzugs-ZIP. Gibt {"bibliotheken": n, "gesichter": n, "tiere": n, "tag_editor": bool} zurück; wirft
    OSError. Schritt 192: die Tier-Daten (Lernsammlung, Funde je Ordner) kommen immer mit - keine biometrischen Daten.
    Schritt 175: scheitert das Schreiben, bleibt keine halbe „….tmp“ liegen (sie könnte Gesichter-Daten enthalten);
    Dateien mit Datum vor 1980 brechen nicht mehr ab (strict_timestamps=False)."""
    teile = _umzug_dateien(ft.BIBLIOTHEK_ORDNER, "Bibliotheken/")
    n_bib = len(teile)
    te = ft._editor_einstellungs_pfad()
    if os.path.isfile(te):
        teile.append((UMZUG_TAGEDITOR, te))
    ges = _umzug_dateien(ft.daten_ordner(), "Gesichter/") if mit_gesichter else []
    teile += ges
    tiere = _umzug_dateien(ft_tiere.daten_ordner(), "Tiere/")
    teile += tiere
    os.makedirs(os.path.dirname(os.path.abspath(ziel)), exist_ok=True)
    tmp = ziel + ".tmp"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
            z.writestr(UMZUG_KENNUNG, json.dumps({"fotiqueta": ft.VERSION, "erstellt": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                  "mit_gesichter": bool(ges), "mit_tieren": bool(tiere)},
                                                 ensure_ascii=False, indent=1))
            z.writestr(UMZUG_EINSTELLUNGEN, json.dumps(dict(werte, _synonyme_stand=SYNONYME_STAND),
                                                       ensure_ascii=False, indent=1))
            for name, p in teile:
                z.write(p, name)
        os.replace(tmp, ziel)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return {"bibliotheken": n_bib, "gesichter": len(ges), "tiere": len(tiere), "tag_editor": os.path.isfile(te)}


def lies_umzug(pfad):
    """Kopf einer Umzugs-ZIP ({"fotiqueta", "erstellt", "mit_gesichter"}). ValueError mit verständlicher Meldung -
    Schritt 175: auch für verschlüsselte, ungewöhnlich gepackte oder beschädigte Dateien (nicht nur OSError)."""
    try:
        with zipfile.ZipFile(pfad) as z:
            info = z.getinfo(UMZUG_KENNUNG)
            if info.file_size > 100_000:
                raise ValueError("Kennung zu groß")
            kopf = json.loads(z.read(UMZUG_KENNUNG).decode("utf-8"))
            if UMZUG_EINSTELLUNGEN not in z.namelist() or not isinstance(kopf, dict):
                raise KeyError(UMZUG_EINSTELLUNGEN)
            # Schritt 199 (Code-Prüfung): ob Tier-Daten drin sind, steht im Inhalt (auch bei Exporten ohne Kennung) -
            # für die Rückfrage, die dann klar „ALLE Tier-Daten“ nennt
            kopf["mit_tieren"] = any(n.startswith("Tiere/") for n in z.namelist())
    except KeyError:
        raise ValueError("Die Datei ist kein Fotiqueta-Export (es fehlen die Einstellungen bzw. die Kennung).")
    except Exception as e:                    # BadZipFile, zlib.error, RuntimeError (Kennwort), NotImplementedError …
        raise ValueError(f"Die Datei kann nicht gelesen werden ({e}).")
    return kopf


def _umzug_ziel(name, einstellungs_pfad):
    """Pfad auf diesem Rechner für einen Namen in der ZIP - None für Unbekanntes, unsichere Namen (..) und fremde
    Dateiarten (Schritt 175: Bibliotheken nur .txt, Gesichter nur .npz/.json/.jpg)."""
    teile = name.split("/")
    if (not name or name.endswith("/") or name.startswith("/") or ":" in name or "\\" in name
            or any(t in ("", ".", "..") or t != t.strip(" .") for t in teile)):
        return None
    if name == UMZUG_EINSTELLUNGEN:
        return einstellungs_pfad
    if name == UMZUG_TAGEDITOR:
        return ft._editor_einstellungs_pfad()
    if len(teile) > 1 and teile[0] in UMZUG_ENDUNGEN and name.lower().endswith(UMZUG_ENDUNGEN[teile[0]]) \
            and not _umzug_temp(teile[-1]):
        if teile[0] == "Bibliotheken" and ft.BIBLIOTHEK_ORDNER:
            return os.path.join(ft.BIBLIOTHEK_ORDNER, *teile[1:])
        if teile[0] == "Gesichter":
            return os.path.join(ft.daten_ordner(), *teile[1:])
        if teile[0] == "Tiere":                           # Schritt 192
            return os.path.join(ft_tiere.daten_ordner(), *teile[1:])
    return None


def _ki_adresse_lokal(adresse):
    """Schritt 175: KI-Adresse auf diesem Rechner (localhost/127.x/::1)?"""
    m = re.match(r"^\s*https?://(\[[^\]]+\]|[^/:]+)", str(adresse or ""), re.I)
    host = (m.group(1).strip("[]").lower() if m else "")
    return host in ("localhost", "::1") or host.startswith("127.")


def _vor_import_aufraeumen(ordner, behalten=UMZUG_MAX_VOR_IMPORT):
    alte = sorted(glob.glob(os.path.join(ordner, "Vor_Import_*.zip")))
    for p in alte[:-behalten] if behalten else alte:
        try:
            os.remove(p)
        except OSError:
            pass


def vor_import_mit_gesichtern(einstellungs_pfad=None):
    """Automatische Sicherungen vor einem Import, die Gesichter-Daten enthalten (Datenschutz: „Gesichter-Daten
    löschen“ entfernt sie mit)."""
    erg = []
    for p in glob.glob(os.path.join(auto_sicherungs_ordner(einstellungs_pfad), "Vor_Import_*.zip")):
        try:
            with zipfile.ZipFile(p) as z:
                if any(n.startswith("Gesichter/") for n in z.namelist()):
                    erg.append(p)
        except Exception:
            erg.append(p)                     # unlesbar: im Zweifel mitlöschen
    return erg


def importiere_alles(pfad, einstellungs_pfad=None):
    """Spielt eine Umzugs-ZIP ein. Schritt 175 (Code-Prüfung): zuerst wird ALLES geprüft und in einen Zwischenordner
    entpackt - eine beschädigte oder fremde Datei ändert dann nichts (ValueError). Erst danach: Sicherung des
    bisherigen Stands (Gesichter-Daten nur, wenn die ZIP welche mitbringt und sie also ersetzt werden), Gesichter
    ersetzen (kein Gemisch), Dateien an ihren Platz. ExifTool-Ordner und eine nicht lokale KI-Adresse werden nicht
    übernommen. Gibt (werte, info) zurück; info: {"sicherung", "fehlend": [(Schlüssel, Pfad)], "bibliotheken",
    "gesichter", "nicht_uebernommen": [(Schlüssel, Wert)]}. Wirft ValueError bzw. OSError."""
    einstellungs_pfad = einstellungs_pfad or einstellungs_datei()
    kopf = lies_umzug(pfad)
    basis = os.path.dirname(einstellungs_pfad)
    staging = os.path.join(basis, UMZUG_STAGING)
    shutil.rmtree(staging, ignore_errors=True)
    zaehler, plan, nicht_uebernommen = {"bibliotheken": 0, "gesichter": 0, "tiere": 0}, [], []
    try:
        # 1) prüfen und entpacken - noch nichts ersetzt
        try:
            with zipfile.ZipFile(pfad) as z:
                # Schritt 200 (externe Prüfung): Größengrenze - eine manipulierte/defekte ZIP füllt sonst die Platte.
                # zipfile liest je Eintrag nie mehr als dessen angegebene Größe, die Summe genügt als Prüfung.
                gesamt = sum(i.file_size for i in z.infolist() if _umzug_ziel(i.filename, einstellungs_pfad))
                if gesamt > UMZUG_MAX_BYTES:
                    raise ValueError(f"Die Datei ist zu groß ({gesamt // 2 ** 20:,} MB entpackt, höchstens "
                                     f"{UMZUG_MAX_BYTES // 2 ** 20:,} MB). Es wurde nichts geändert."
                                     .replace(",", "."))
                for info in z.infolist():
                    ziel = _umzug_ziel(info.filename, einstellungs_pfad)
                    if ziel is None:
                        continue
                    zwischen = os.path.join(staging, *info.filename.split("/"))
                    os.makedirs(os.path.dirname(zwischen), exist_ok=True)
                    with z.open(info) as quelle, open(zwischen, "wb") as f:
                        shutil.copyfileobj(quelle, f)       # prüft dabei die CRC jedes Eintrags
                    plan.append((info.filename, zwischen, ziel))
        except (OSError, ValueError):                       # ValueError: Größengrenze (Meldung schon verständlich)
            raise
        except Exception as e:                # BadZipFile (CRC), zlib.error, EOFError, RuntimeError, …
            raise ValueError(f"Die Datei ist beschädigt oder nicht lesbar ({e}). Es wurde nichts geändert.")
        einst = next((zw for n, zw, _ in plan if n == UMZUG_EINSTELLUNGEN), None)
        try:
            with open(einst, encoding="utf-8") as f:
                neu = json.load(f)
            if not isinstance(neu, dict):
                raise ValueError("kein gültiger Inhalt")
        except (OSError, ValueError, TypeError) as e:
            raise ValueError(f"Die Einstellungen in der Datei sind nicht lesbar ({e}). Es wurde nichts geändert.")
        alt = lade_einstellungen(einstellungs_pfad)
        for k in UMZUG_NICHT_UEBERNEHMEN:
            if k in neu and str(neu.get(k, "")).strip() != str(alt.get(k, "")).strip():
                nicht_uebernommen.append((k, neu.get(k)))
            neu[k] = alt.get(k, STANDARD.get(k, ""))
        if not _ki_adresse_lokal(neu.get("LM_STUDIO_URL", "")):
            nicht_uebernommen.append(("LM_STUDIO_URL", neu.get("LM_STUDIO_URL")))
            neu["LM_STUDIO_URL"] = alt.get("LM_STUDIO_URL", STANDARD.get("LM_STUDIO_URL", ""))
        with open(einst, "w", encoding="utf-8") as f:
            json.dump(neu, f, ensure_ascii=False, indent=1)
        # 2) Sicherung des bisherigen Stands - Gesichter-Daten nur, wenn sie ersetzt werden
        mit_ges = any(n.startswith("Gesichter/") for n, _, _ in plan)
        sich_ordner = auto_sicherungs_ordner(einstellungs_pfad)
        vorher = os.path.join(sich_ordner, time.strftime("Vor_Import_%Y-%m-%d_%H-%M-%S.zip"))
        exportiere_alles(alt, vorher, mit_gesichter=mit_ges)
        _vor_import_aufraeumen(sich_ordner)
        # 3) einspielen. Schritt 193 (Code-Prüfung): Gesichter- und Tier-Daten werden ersetzt (kein Gemisch), aber
        # erst BEISEITE gelegt (Ordner umbenannt) - klappt das für einen nicht (Datei in Benutzung), kommt alles zurück
        # und nichts ist geändert. Vorher waren die Gesichter-Daten schon gelöscht, wenn das Löschen der Tier-Daten
        # danach scheiterte.
        beiseite = []
        ersetzen = [(ft.daten_ordner(), "Gesichter")] if mit_ges else []
        if any(n.startswith("Tiere/") for n, _, _ in plan):
            ersetzen.append((ft_tiere.daten_ordner(), "Tier"))
        def zurueck_legen():
            for a_o, o in reversed(beiseite):
                try:
                    shutil.rmtree(o, ignore_errors=True)        # halb eingespielte Daten weg
                    os.replace(a_o, o)
                except OSError:
                    pass
        for ordner, was in ersetzen:
            if not os.path.isdir(ordner):
                continue
            alt_ordner = ordner + ".vor_import"
            shutil.rmtree(alt_ordner, ignore_errors=True)
            # Schritt 199 (Code-Prüfung): mehrmals versuchen - eine Hintergrund-Auffrischung kann eine Datei kurz offen
            # halten (wie ft_gesichter.daten_ersetzen; vorher scheiterte der Import sofort)
            for versuch in range(ft.DATEN_ERSETZEN_VERSUCHE):
                try:
                    os.replace(ordner, alt_ordner)
                    beiseite.append((alt_ordner, ordner))
                    break
                except OSError:
                    if versuch < ft.DATEN_ERSETZEN_VERSUCHE - 1:
                        time.sleep(ft.DATEN_ERSETZEN_PAUSE)
                        continue
                    zurueck_legen()
                    raise OSError(f"{was}-Daten gerade in Benutzung. Es wurde nichts eingespielt. Der vorherige Stand "
                                  f"liegt zusätzlich in: {vorher}")
        try:
            for name, zwischen, ziel in plan:
                os.makedirs(os.path.dirname(ziel), exist_ok=True)
                try:
                    os.replace(zwischen, ziel)
                except OSError:
                    shutil.copy2(zwischen, ziel)      # anderes Laufwerk o. Ä.
                if name.startswith("Bibliotheken/"):
                    zaehler["bibliotheken"] += 1
                elif name.startswith("Gesichter/"):
                    zaehler["gesichter"] += 1
                elif name.startswith("Tiere/"):
                    zaehler["tiere"] += 1
        except OSError as e:
            # Schritt 199 (Code-Prüfung): scheitert das Einspielen (volle Platte …), kommen die beiseitegelegten
            # Gesichter-/Tier-Daten zurück - vorher blieb „….vor_import“ liegen und die Daten fehlten
            zurueck_legen()
            raise OSError(f"Einspielen fehlgeschlagen ({e}). Gesichter- und Tier-Daten sind wieder wie vorher; "
                          f"Einstellungen und Bibliotheken ggf. teilweise übernommen. Der vorherige Stand liegt in: "
                          f"{vorher}")
        for alt_ordner, _ in beiseite:                     # erst jetzt die alten Daten weg (Stand liegt im Vor_Import)
            shutil.rmtree(alt_ordner, ignore_errors=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    werte = lade_einstellungen(einstellungs_pfad)          # gleiche Prüfung und Umstellung wie beim Programmstart
    fehlend = []
    for k in UMZUG_PFADE:
        try:
            p = einlesen(k, "pfad", str(werte.get(k, "")))
        except ValueError:
            p = str(werte.get(k, ""))
        if p and not os.path.isdir(p):
            fehlend.append((k, p))
    return werte, dict(zaehler, sicherung=vorher, fehlend=fehlend, version=kopf.get("fotiqueta", "?"),
                       nicht_uebernommen=nicht_uebernommen)
