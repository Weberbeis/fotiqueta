"""Fotiqueta: Einstellungen und eingebaute Listen (Synonyme, Marken, Regeln, unerwünschte Tags).

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import os
import tempfile

# Schritt 139: 200-MP-Handyfotos (16.320 × 12.240 px) lagen über Pillows Schutzgrenze (~179 MP) und brachen mit
# „DecompressionBombError“ ab. Es sind eigene Fotos, keine fremden Dateien - Grenze einmal für alle Module anheben
# (Pillow-Einstellung gilt für den ganzen Prozess; dieses Modul wird von allen anderen zuerst geladen).
# Schritt 242 (externe Prüfung): 300 Mio. statt 1 Mrd. - Pillow bricht erst beim DOPPELTEN ab (also ab 600 Mio.
# Pixeln, vorher 2 Mrd.); 200-MP-Fotos gehen weiter, ein riesiges PNG/WebP kann nicht mehr Gigabytes RAM belegen.
MAX_BILDPIXEL = 300_000_000
try:
    from PIL import Image as _PIL_Image
    _PIL_Image.MAX_IMAGE_PIXELS = MAX_BILDPIXEL
except ImportError:
    pass


# --- EINSTELLUNGEN ---
# Ordner und Modell sind variabel: beim Start abfragen (BEIM_START_FRAGEN) oder als Parameter übergeben:
#   python Fotiqueta_kern.py "D:\Fotos\2025" --modell qwen3-vl-8b-nsfw-caption-v4.5
# Die beiden Werte hier sind nur die Vorschläge/Standardwerte.
BILD_ORDNER = os.path.join(os.path.expanduser("~"), "Pictures")


BEIM_START_FRAGEN = True                 # True = beim Start Ordner und Modell abfragen (Enter = Vorschlag übernehmen)


LETZTE_WAHL_MERKEN = True                # True = zuletzt gewählter Ordner/Modell wird beim nächsten Start vorgeschlagen


BEREITS_GETAGGTE_UEBERSPRINGEN = False   # True = Bilder mit vorhandenen Tags/Beschreibung/digiKam-Daten überspringen


EXIFTOOL_MARKER_UEBERSPRINGEN = False    # True = Bilder mit Fotiqueta-Marker überspringen


GLEICHES_MODELL_UEBERSPRINGEN = True     # True = Bilder, die schon mit DEMSELBEN Modell getaggt wurden, auslassen -


                                         #   ein erneuter Lauf mit gleichem Modell liefert nur andere, nicht bessere
                                         #   Tags. Ein neues Modell taggt sie automatisch neu. (Merkt sich das
                                         #   KI-Protokoll ab V26.11.20.)
GPS_ZU_ORT_AUFLOESEN = True              # True = GPS -> Ortsname (ACHTUNG: sendet Koordinaten an OpenStreetMap!)


NUR_ANALYSIEREN = False                  # True = Nur Bestandsaufnahme ohne KI (Dry-Run, ändert nichts)


NUR_VERGLEICHEN = False                  # True = KI analysiert, Ergebnis NUR in CSV + Vergleichsübersicht, Bilder bleiben


                                         #   unverändert. Zum Vergleichen von Modellen/Einstellungen (je Modell ein Lauf).
VERGLEICH_NAME = ""                      # optionale Bezeichnung eines Vergleichslaufs, z. B. "ohne Vorlage" - wird an die


                                         #   Spalten der Übersicht angehängt (gleiches Modell, andere Einstellung)
CSV_EXPORTIEREN = True                   # True = Auswertungs-CSV im BILD_ORDNER speichern
# Schritt 328 (Nutzer 13.12.2026): am Laufende die Lauf-Übersicht als HTML neben den CSV-Bericht (braucht den Bericht)
UEBERSICHT_ERSTELLEN = True
# Schritt 333: am Laufende das Inhaltsverzeichnis (Fotiqueta_Inhaltsverzeichnis.html) im Ordner aktualisieren -
# in allen Modi (liest nur die Fotos)
INHALTSVERZEICHNIS_ERSTELLEN = True


PROBELAUF_ANZAHL = 0                     # >0 = nach N tatsächlich getaggten Bildern stoppen (zum Testen)


# Schritt 286: DATEIDATUM_ERHALTEN entfällt - das Änderungsdatum der Dateien bleibt immer erhalten (ExifTool -P)


# Schritt 287: UNVERAENDERTE_NICHT_SCHREIBEN entfällt - unveränderte Bilder werden nie neu geschrieben (schont OneDrive)


GEO_MAX_FEHLER = 3                       # Ortsauflösung nach so vielen Bildern IN FOLGE ohne Antwort abschalten (0 = nie)


# Schritt 199 (Nutzer 29.11.2026): dazu „Gemeinde“, „Marktgemeinde“, „Stadtgemeinde“ (Österreich, OpenStreetMap-Feld
# municipality: „Marktgemeinde Musterdorf“ -> „Musterdorf“)
ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia", "Gemeinde", "Marktgemeinde", "Stadtgemeinde"]
#                                        Verwaltungs-Vorsilben, die OpenStreetMap manchmal voranstellt:


                                         #   "Parroquia San José" -> "San José" (gilt für Ort und Bundesland)

# --- SICHERHEIT BEIM ERNEUTEN TAGGEN ---
SICHERUNG_ERSTELLEN = True               # True = vor dem Ändern wird das Original gesichert


SICHERUNG_ORDNER = os.path.join(os.path.expanduser("~"), "Fotiqueta_Sicherung")


                                         # Sicherungen landen hier (NICHT in OneDrive), abgelegt nach vollem Pfad:
                                         #   C:\Users\x\Bilder\2026\a.jpg -> SICHERUNG_ORDNER\C\Users\x\Bilder\2026\a.jpg
                                         #   Es bleibt immer das allererste Original erhalten.
                                         #   Wiederherstellen und Löschen: Reiter "Sicherungen" der Oberfläche
                                         #   (Logik in foto_backups.py).
                                         # "" = stattdessen "bild.jpg_original" direkt neben dem Bild (wird mit OneDrive
                                         #   hochgeladen!). Rückgängig: exiftool -restore_original -r "BILD_ORDNER"
                                         #   Löschen: exiftool -delete_original! -r "BILD_ORDNER"
KI_TAGS_ERSETZEN = True                  # True = früher von der KI gesetzte Tags werden ersetzt statt angehäuft


ALTE_CSV_AUSWERTEN = True                # True = alte KI-Tags aus früheren CSV-Auswertungen rekonstruieren


KI_BESCHREIBUNG_ERSETZEN = False         # True = eine Beschreibung, die Fotiqueta selbst geschrieben hat (und die


                                         #   seitdem niemand geändert hat), wird durch die neue ersetzt - z. B. nach
                                         #   dem Wechsel zu einem besseren Modell. Eigene Beschreibungen bleiben immer.
                                         #   Aus = vorhandene Beschreibungen werden nie überschrieben.
DIGIKAM_TAGSLIST_ERGAENZEN = True        # True = bei Bildern mit digiKam-TagsList die KI-Tags auch dort eintragen


DIGIKAM_KI_ELTERNTAG = "KI-Tags"         # KI-Tags erscheinen in digiKam unter diesem Eltern-Tag (leicht zu finden/löschen)


DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False  # True = statt "KI-Tags/Hund" vorhandenen Pfad wie "Tiere/Hund" verwenden


KI_PROTOKOLL_DATEI = "Fotiqueta_KI_Tags.json"  # liegt im BILD_ORDNER – bitte nicht löschen
PROBLEMFOTOS_DATEI = "_Fotiqueta_Problemfotos.json"   # Schritt 69: Problemfotos + abgehakte, im BILD_ORDNER


# --- VOKABULAR-EINSTELLUNGEN (FÜR EINHEITLICHE TAGS IN DIGIKAM) ---
VORHANDENE_TAGS_ALS_VORLAGE = True       # True = Liest bestehende digiKam-Tags aus und gibt sie der KI als Vorlage mit


MAX_VORLAGE_TAGS = 40                    # Höchstzahl der häufigsten bestehenden Tags im KI-Prompt


                                         #   (mehr = einheitlicher, aber die KI übernimmt eher unpassende Begriffe)

def _deutsch(datei, schluessel, ersatz):
    """Schritt 237/240: Eintrag aus inhalt\\de\\<datei>.json - der deutsche Text der Inhaltssprache steht nur dort, die
    anderen Tag-Sprachen haben ihre eigenen Dateien (ft_inhalt). Fehlt die Datei oder passt der Typ nicht: ersatz."""
    import sys
    import json
    pfad = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "inhalt", "de",
                        datei + ".json")
    try:
        with open(pfad, encoding="utf-8-sig") as f:
            wert = json.load(f).get(schluessel)
    except (OSError, ValueError, AttributeError):
        wert = None
    return wert if isinstance(wert, type(ersatz)) else ersatz


def _deutsche_anfrage(schluessel):
    """Schritt 237: Liste aus inhalt\\de\\anfrage.json (eingebaute Regeln, Hauptkategorien)."""
    return [str(w) for w in _deutsch("anfrage", schluessel, [])]


def _deutsche_liste(schluessel, ersatz):
    """Schritt 240: eingebaute Liste aus inhalt\\de\\listen.json (Synonyme, unerwünschte Tags, Oberbegriffe …)."""
    return _deutsch("listen", schluessel, ersatz)


# Feste Hauptkategorien, aus denen die KI nach Möglichkeit 1-2 passende Begriffe wählen soll (Vorgabe = die deutsche
# Liste; in einer anderen Sprache der Tags gilt deren Liste, solange diese hier nicht selbst geändert wurde - Schritt 237)
HAUPTKATEGORIEN = _deutsche_anfrage("hauptkategorien")


# EINGEBAUTE Bibliothek: vereinheitlicht Begriffe automatisch (Schlüssel immer kleingeschrieben!).
# Mit der Oberfläche wird sie als Textdatei in den Ordner "Bibliotheken" geschrieben und kann dort bearbeitet
# werden (BIBLIOTHEK_ORDNER). Eigene Ergänzungen gehören in TAG_SYNONYME (weiter unten) - sie haben Vorrang.
EINGEBAUTE_SYNONYME = _deutsche_liste("synonyme", {})          # Schritt 240: inhalt\de\listen.json


# Marken in offizieller Schreibweise (sonst würde z. B. "IKEA" zu "Ikea" vereinheitlicht) - eigene Bibliothek.
# Marken, die normal geschrieben werden (Samsung, Nokia, Philips, Dacia ...), brauchen keinen Eintrag.
EINGEBAUTE_MARKEN = _deutsche_liste("marken", {})   # Schritt 246: inhalt\de\listen.json (je Sprache eigene)


# EIGENE Synonyme (Oberfläche: "Eigene Synonyme") - haben Vorrang vor allen Bibliotheken.
TAG_SYNONYME = {}


# Ordner mit Bibliotheks-Dateien (*.txt). Leer = nur die eingebauten Listen (z. B. beim Start ohne Oberfläche).
BIBLIOTHEK_ORDNER = ""


# Schritt 236 (Phase 4, Nutzer 30.11.2026): Sprache der Tags, Beschreibungen und Bibliotheken („de“, „en“, „es“) -
# getrennt von der Programmsprache, EINE für alle Ordner. Die Bibliotheken liegen je Sprache in BIBLIOTHEK_ORDNER\<kürzel>.
TAG_SPRACHE = "de"


BESTAND_ANGLEICHEN = True               # True = liefert die KI eine Mehrzahl ("Lagerregale") und gibt es im Bestand


                                        #   schon die Einzahl ("Lagerregal"), wird die vorhandene Form genommen -
                                        #   ebenso umgekehrt (KI "Brett", Bestand "Bretter" -> "Bretter")

# Schritt 132 (Nutzerentscheid 24.11.2026): 127.0.0.1 statt „localhost“ - unter Windows kostet „localhost“ ca. 2 s je
# neuer Verbindung (erst IPv6, dann IPv4; Schritt 130). Gespeicherte Einstellungen bleiben, wie sie sind.
LM_STUDIO_URL = "http://127.0.0.1:1234/v1"     # Adresse des KI-Servers (Name bleibt - gespeicherte Einstellungen)

# Schritt 176 (Nutzer 28.11.2026: „LM Studio/Ollama/ohne KI“): welcher KI-Server - beide sprechen die OpenAI-kompatible
# Schnittstelle; „aus“ = Fotiqueta ohne KI (Gesichter, Tag-Editor, Werkzeuge, „Nur analysieren“)
KI_SERVER = "lmstudio"
KI_SERVER_ARTEN = ("lmstudio", "ollama", "aus")
KI_SERVER_NAMEN = {"lmstudio": "LM Studio", "ollama": "Ollama", "aus": "ohne KI"}
KI_SERVER_ADRESSEN = {"lmstudio": "http://127.0.0.1:1234/v1", "ollama": "http://127.0.0.1:11434/v1"}


# Schritt 132 (Nutzerentscheid 24.11.2026): bestes Modell der Vergleiche - keine falsche Fischart, nimmt Ordner-Angaben auf
MODELL = "qwen3-vl-8b-nsfw-caption-v4.5"  # None = erstes in LM Studio geladenes Modell verwenden


MAX_BILDSEITE = 1536                     # Die KOPIE für die KI wird auf diese Kantenlänge verkleinert - das Foto auf der


                                         #   Platte bleibt immer unverändert in voller Größe.
                                         #   Größer = mehr Details erkennbar, aber mehr Kontext/Grafikspeicher nötig.
                                         #   0 = nicht verkleinern (Originalgröße an die KI; nur mit viel VRAM und großer
                                         #   Context Length in LM Studio sinnvoll - ein 12-MP-Foto braucht grob 12.000+ Token)
TAG_ANZAHL = "4-6"                       # gewünschte Tag-Anzahl (weniger = weniger Vermutungen)


KI_MIN_TAGS = 3                          # weniger brauchbare Tags = "Übersprungen", gar keine = "Fehler KI"; Bild bleibt
# Schritt 330 (Nutzer 13.12.2026, Lauf mit 18 übersprungenen Fotos - meist Szenen mit Personen, 1-2 Tags, gute
# Beschreibung): bei zu wenigen Tags einmal nachfragen; bringt das nichts, Beschreibung und Tags trotzdem schreiben und
# das Foto als Problemfoto melden - aber nur, wenn das Foto noch keine früheren KI-Tags hat (die blieben sonst nicht)
WENIGE_TAGS_NACHFRAGE = True
WENIGE_TAGS_SCHREIBEN = True


                                         #   in beiden Fällen unverändert (0 = Prüfung aus)
KI_MAX_TAGS = 10                         # mehr Tags werden abgeschnitten (die ersten zählen; 0 = keine Grenze)


AUFNAHMEZEIT_AN_KI = True                # True = Aufnahmedatum/-uhrzeit (EXIF) wird der KI mitgeteilt - hilft bei Tageszeit


                                         #   (Sonnenaufgang morgens, Sonnenuntergang abends, Nacht)
VORHANDENE_TAGS_ALS_KONTEXT = True       # True = die vorhandenen eigenen Tags des Bildes (ohne Personen, ohne frühere


                                         #   KI-Tags) gehen als "gelten als richtig" an die KI - sie ergänzt nur noch
                                         #   und widerspricht nicht (im Test: kein "Aal" mehr neben "Thunfisch")
MAX_KONTEXT_TAGS = 30                    # Höchstzahl dieser Tags pro Bild in der Anfrage
MAX_HAUPTKATEGORIEN = 2                  # Schritt 62: höchstens so viele Hauptkategorien je Foto unter den KI-Tags (die
                                         #   ersten zählen; die Anfrage verlangt "1-2", manche Modelle nehmen alle;
                                         #   0 = keine Grenze)
KATEGORIEN_NACHFRAGE = True             # Schritt 67: True = nennt die KI fast nur Hauptkategorien (mindestens 4, dazu
                                         #   höchstens 1 anderer Tag - sie schreibt die Liste ab), wird einmal mit dem
                                         #   Hinweis "konkrete Dinge nennen" nachgefragt; bleibt es so: "Bitte ansehen"
GPS_ORT_AN_KI = True                    # Schritt 418: True = Ort aus den GPS-Daten VOR der KI abfragen und ihr als Hinweis geben
                                         #   (genauer benennen, nichts dazudichten); False = erst nach der KI-Antwort
ORDNERNAME_AN_KI = True                 # Schritt 60: True = die Ordnernamen vom Bilderordner bis zum Foto (bereinigt,
                                         #   z. B. "Kinder Firmung 2019 / Messe") gehen als Hinweis auf Anlass und Ort an
                                         #   die KI; Personennamen daraus sollen weder Tag noch Beschreibung werden


TAGESZEIT_PRUEFEN = True                 # True = KI-Tags Sonnenaufgang/-untergang an die Aufnahmezeit anpassen:


                                         #   vormittags -> Sonnenaufgang, nachmittags -> Sonnenuntergang, 10-15 Uhr -> weg
MARKER = "ExifTool (Fotiqueta)"

# Problembild-Erkennung (ft_bildpruefung, ab Schritt 49): technische Prüfung jedes Fotos vor der KI (rund 20 ms je Foto)
PROBLEMBILDER_UEBERSPRINGEN = True       # True = fast schwarze/weiße oder einfarbige Fotos ohne KI überspringen
                                         #   ("Übersprungen (zu dunkel)" ...) - zählen nicht als KI-Fehler
UNSCHAERFE_HINWEIS = True                # True = möglicherweise unscharfe Fotos trotzdem taggen, aber im Hinweis und in
                                         #   der Liste am Laufende melden
UNSCHAERFE_GRENZE = 180                  # Schärfe (zweitschärfste von 16 Kacheln) darunter = "möglicherweise unscharf"
                                         #   (0 = aus). Erste Messung an 56 Fotos: verwackelt 162, weich aber brauchbar
                                         #   210-230, üblich 300-2000 - an weiteren echten Fotos abstimmen
VOELLIG_UNSCHARF_GRENZE = 20             # Schärfe darunter = "völlig unscharf" (z. B. Finger vor der Linse) -> wird wie
                                         #   "zu dunkel" ohne KI übersprungen (PROBLEMBILDER_UEBERSPRINGEN; 0 = aus).
                                         #   Testordner: solche Fotos 5-7, die KI lieferte dafür nur "Abstrakt, Farbe"
DUNKEL_HELLIGKEIT = 20                  # Helligkeit (0-255) darunter + Streuung unter FLAU_STREUUNG = "zu dunkel"
HELL_HELLIGKEIT = 240                    # Helligkeit darüber + Streuung unter FLAU_STREUUNG = "zu hell"
FLAU_STREUUNG = 12
EINFARBIG_STREUUNG = 5                   # Streuung darunter (bei jeder Helligkeit) = "einfarbig"
PRUEF_KANTE = 768                        # Längste Seite (Pixel), auf die zum Prüfen verkleinert wird


# EINGEBAUTE Regeln für die KI (werden nummeriert an den Prompt angehängt). Mit Oberfläche stehen sie in der
# Bibliothek Bibliotheken\de\KI_Regeln.txt und sind dort bearbeitbar; eigene Regeln -> PROMPT_REGELN.
# Schritt 237: Text in inhalt\de\anfrage.json („ki_regeln“); andere Tag-Sprachen: inhalt\<kürzel>\anfrage.json.
EINGEBAUTE_KI_REGELN = _deutsche_anfrage("ki_regeln")


PROMPT_REGELN = []                       # EIGENE Regeln (Oberfläche) - werden nach den Bibliotheks-Regeln angehängt


# Allgemeine KI-Tags weglassen, wenn ein genauerer Begriff schon da ist (eigener Tag oder KI-Tag):
#   "Fahrzeug" neben "Lkw", "Rohr" neben "Kanalrohr". Ortstags und eigene Tags werden nie entfernt.
OBERBEGRIFFE_WEGLASSEN = True


OBERBEGRIFFE = _deutsche_liste("oberbegriffe", {})               # Schritt 240: inhalt\de\listen.json


# Grenzen für die KI (wichtig bei Denkmodellen, die sonst sehr lange "nachdenken" können)
MAX_ANTWORT_TOKENS = 6000                # Höchstlänge der Antwort inkl. Denktext; ohne Denkmodell reichen ~300


KI_TIMEOUT = 600                         # Sekunden, die auf EIN Bild gewartet wird


KI_TEMPERATUR = 0.0                      # 0 = bei gleichem Foto (fast) immer dieselbe Antwort; im Test lieferte 0.2 bei


                                         #   jedem Lauf andere Tags. Denkmodelle laufen mit ~0.6 oft stabiler.
KI_MAX_FEHLER_FOLGE = 5                  # Lauf abbrechen nach so vielen KI-Fehlern in Folge (0 = nie)


EXIFTOOL = "exiftool"                    # Befehl oder voller Pfad, z. B. r"C:\ExifTool\exiftool.exe"


EXIFTOOL_TIMEOUT_SCHREIBEN = 120         # Sekunden für das Schreiben EINES Bildes; danach wird ExifTool beendet und


                                         #   das Bild als "Fehler Schreiben" gezählt (Lauf geht weiter). Das Einlesen
                                         #   ganzer Ordner hat bewusst kein Limit (10000 Fotos dauern länger).
ABBRUCH_ANGEFORDERT = False              # wird von der Oberfläche gesetzt: Lauf nach dem aktuellen Bild beenden
LAUF_PAUSE = False                       # Schritt 484: ❚❚ Pause - der Lauf wartet vor dem nächsten Bild bzw. der
                                         #   nächsten Datei, bis die Oberfläche es zurücksetzt (▶ Fortsetzen) oder stoppt
NUR_DATEIEN = None                       # Schritt 69 ("Neu taggen" im Fenster Problemfotos): Liste vollständiger
                                         #   Pfade - nur diese Fotos, Überspringen-Schalter und Probelauf gelten
                                         #   dann nicht; wird nie gespeichert und nach dem Lauf zurückgesetzt


ENDUNGEN = (".jpg", ".jpeg", ".png", ".webp")


OHNE_IPTC = (".webp",)                   # Formate, in die kein IPTC geschrieben wird (XMP enthält alles)


EINGEBAUTE_UNERWUENSCHTE = set(_deutsche_liste("unerwuenscht", []))   # Schritt 240: inhalt\de\listen.json


# (Schritt 122: Synonyme/Marken aus den Bibliotheken des Nutzers übernommen - seit Schritt 240/246 in
# inhalt\<kürzel>\listen.json. Bewusst NICHT: „man = MAN“, „dacia = DACIA“.)


UNERWUENSCHTE_TAGS = set()             # EIGENE unerwünschte Tags (Oberfläche) - zusätzlich zur Bibliothek


# Schritt 70: Foto trägt Fotiqueta-Marker, aber im Ordner gibt es kein Protokoll dazu (z. B. kopierter Ordner):
# True = die vorhandenen Sach-Tags (und mit KI_BESCHREIBUNG_ERSETZEN die Beschreibung) gelten als frühere KI-Inhalte und
# werden ersetzt. Eigene Tags, die NACH dem früheren Lauf dazukamen, würden dann mit ersetzt (Sicherung greift).
MARKER_OHNE_PROTOKOLL_ALS_KI = True


# Schritt 70: True = Unerwünschte Tags (Bibliothek, eigene, Verwandtschaft) auch aus den VORHANDENEN Tags eines Fotos
# entfernen, nicht nur aus neuen KI-Tags. Standard aus: vorhandene Tags sind meist eigene.
UNERWUENSCHTE_AUS_VORHANDENEN = False


# Schritt 113: True = EIGENE Synonyme (Feld + Eigene_Synonyme.txt, nicht die eingebaute Bibliothek) auch auf die
# VORHANDENEN Tags anwenden („thunfisch = Thunfisch“ ändert ein altes „thunfisch“). Personen nie. Standard aus.
SYNONYME_AUF_VORHANDENE = False


# Schritt 140: Schutzliste - Tags, die nie wegfallen (bei „ALLE vorhandenen Tags ersetzen“, „Frühere KI-Tags ersetzen“
# und „Unerwünschte auch aus vorhandenen Tags“). Bibliothek Geschuetzte_Tags.txt (ein Tag je Zeile, Zweige als
# „Vereine/*“) + Feld GESCHUETZTE_TAGS. Für Anlass-/Kontext-Tags, die die KI nicht sehen kann (Firmenfeier, Messe …).
SCHUTZLISTE_AKTIV = True
GESCHUETZTE_TAGS = set()            # Schritt 236: Dateiname je Tag-Sprache - ft_bibliotheken.datei(ordner, "geschuetzt")


# Schritt 124: True = ALLE vorhandenen Sach-Tags werden durch die neuen KI-Tags ersetzt - auch eigene und die aus
# digiKam/Lightroom (TagsList, HierarchicalSubject). Bleiben: Personen (auch Personen-Zweige) und Ortstags (Ort/
# Bundesland/Land der Datei, Zweige „Orte/…“); feste Tags der Ordner-Angaben kommen wieder hinein. Vorhandene Tags gehen
# dann auch nicht mehr als Kontext an die KI (sonst wiederholt sie die falschen). Nur mit Sicherung. Standard aus.
ALLE_TAGS_ERSETZEN = False
ORT_ZWEIGE = {"orte", "ort", "places", "place", "locations", "location", "geografie", "geographie"}


# Schritt 71: Gesichtserkennung (ft_gesichter) - alles lokal; Fingerabdrücke in %APPDATA%\Fotiqueta\Gesichter
GESICHTER_IM_LAUF = True                 # beim Taggen die Gesichter gleich mitsuchen (~0,3 s je Foto, Prozessor)
GESICHTER_IM_VERGLEICH = False           # Schritt 135: auch im Vergleichsmodus (nach dem letzten Foto, schreibt nichts)
FOTO_BIBLIOTHEK = ""                     # oberster Fotoordner: daraus lernt die Erkennung die digiKam-Namen
GESICHT_MIN_PX = 80                      # Mindestbreite eines Gesichts (Original-Pixel, Fotos ab 1.600 px)
GESICHT_MIN_SCHAERFE = 100               # Mindestschärfe der Gesichtsmitte
GESICHT_VORSCHLAEGE = 0                  # -2 sehr vorsichtig ... 0 ausgewogen ... 2 sehr großzügig
GESICHT_GRUPPIERUNG = 0                  # -2 sehr streng ... 0 ausgewogen ... 2 sehr locker (Unbekannte gruppieren)
PERSONEN_ELTERNTAG = "Personen"          # digiKam-Zweig für Personen-Tags („Personen/Name“)

# Schritt 186: Haustiere wiedererkennen (ft_tiere) - Hund/Katze finden (NanoDet), Tier wiedererkennen (DINOv2);
# alles lokal, Daten in %APPDATA%\Fotiqueta\Tiere. Geschrieben wird nur der Tag „Haustiere/Name“ (kein Rahmen).
TIERE_IM_LAUF = True                     # Schritt 187: beim Taggen die Tiere gleich mitsuchen (~0,12 s je Foto)
TIERE_IM_VERGLEICH = False               # Schritt 189: auch im Vergleichsmodus (nach dem letzten Foto, schreibt nichts)
# digiKam-Zweig für Tiernamen („Haustiere/Luna“). NICHT „Tiere“ (Nutzerentscheid 28.11.2026): unter „Tiere“ stehen in
# digiKam oft Tierarten („Tiere/Hund“, „Tiere/Karpfen“) - die würden sonst als Namen gelesen und geschützt
TIERE_ELTERNTAG = "Haustiere"
TIER_MIN_PX = 64                         # Mindestgröße (kürzere Seite des Tiers, bezogen auf 1.600 px lange Seite)
TIER_MIN_SCHAERFE = 40                   # Schritt 191: Mindestschärfe (eigene Skala; 2024/2025 kein echter Hund < 46)
TIER_VORSCHLAEGE = 0                     # -2 sehr vorsichtig ... 0 ausgewogen ... 2 sehr großzügig
TIER_GRUPPIERUNG = 0                     # -2 sehr streng ... 0 ausgewogen ... 2 sehr locker (Unbekannte gruppieren)


# Schritt 70: Rechtschreibprüfung neuer KI-Tags mit der in Windows eingebauten Prüfung (ft_rechtschreibung).
# Korrigiert nur, was eindeutig ist (ein Buchstabe, Wort steht so in der KI-Beschreibung oder im Bestand).
RECHTSCHREIBPRUEFUNG = True
# Schritt 238: das Wörterbuch folgt der Sprache der Tags (inhalt\<kürzel>\allgemein.json „rechtschreibung“)
UNBEKANNTE_TAGS_WEGLASSEN = False        # True = Wörter, die das Wörterbuch nicht kennt, weglassen (Achtung: Marken)


# Schritt 70: Anlass aus dem Ordnernamen als Tag für jedes Foto des Ordners (nur mit ORDNERNAME_AN_KI)
ANLASS_AUS_ORDNER = True
ANLAESSE = {a.lower(): a for a in _deutsche_liste("anlaesse", [])}   # Schritt 240: inhalt\de\listen.json
ANLASS_ERSATZ = set(_deutsche_liste("anlass_ersatz", []))     # fallen dann weg


# Schritt 70: immer unerwünscht (auch mit eigener Bibliothek) - Wörter, die die KI aus unserem Hinweistext übernimmt.
# Schritt 133: dazu „Person(en)“ (kein Suchwert, Namen kommen über die Gesichter; Personen-Zweige „Personen/…“ bleiben
# geschützt) und „Berger“ (nsfw-caption schreibt es statt „Berg“/„Berge“).
IMMER_UNERWUENSCHT = set(_deutsche_liste("immer_unerwuenscht", []))


# Schritt 70: Verwandtschaft kann die KI nicht sehen, nur raten ("Mutter und Bruder" neben einem Jugendlichen).
# Mit der Gesichtserkennung kommen die echten Namen. True = solche Wörter trotzdem als Tag zulassen.
VERWANDTSCHAFT_ERLAUBEN = False
VERWANDTSCHAFT = set(_deutsche_liste("verwandtschaft", []))


# IPTC erlaubt pro Eintrag nur eine bestimmte Anzahl BYTES (Umlaute zählen in UTF-8 doppelt).
# True = IPTC-Werte werden passend gekürzt (ohne Umlaute zu zerschneiden); in XMP steht immer der volle Text.
IPTC_NORMGERECHT = True


IPTC_GRENZEN = {
    "Keywords": 64,
    "Caption-Abstract": 2000,
    "City": 32,
    "Province-State": 32,
    "Country-PrimaryLocationName": 64,
}


# Kennung gegenüber OpenStreetMap/Nominatim (deren Nutzungsregeln verlangen eine eindeutige Programmkennung,
# höchstens 1 Anfrage pro Sekunde und die Quellenangabe "© OpenStreetMap-Mitwirkende"). Nach der Veröffentlichung
# die Projektadresse eintragen, z. B. "https://github.com/<konto>/fotiqueta".
PROJEKT_URL = "https://github.com/Weberbeis/fotiqueta"
# Schritt 495 (Nutzer 20.12.2026): Download-Seite des eigenständigen Programms „Fotiqueta Albums“ (Karte auf „Technik & System“)
ALBUMS_URL = "https://github.com/Weberbeis/fotiqueta-albums/releases"


OSM_QUELLENANGABE = "Ortsdaten © OpenStreetMap-Mitwirkende (openstreetmap.org/copyright)"


ANTWORT_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "bildanalyse",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "beschreibung": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["beschreibung", "tags"],
            "additionalProperties": False,
        },
    },
}


SPALTEN = [
    "Zeitpunkt", "Status", "Bereits_mit_ExifTool_bearbeitet", "ExifTool_Marker_Details",
    "Ordner", "Dateiname", "Vorher_Beschreibung", "Vorher_Tags_und_Personen",
    "Neu_Beschreibung", "Gesamte_Bereinigte_Tags", "KI_Tags_neu", "KI_Tags_entfernt",
    "digiKam_TagsList_neu", "GPS_Koordinaten",
    "Ermittelter_Ort", "Ermitteltes_Bundesland", "Ermitteltes_Land", "Ortsdaten_Status",      # Schritt 83
    "Vollstaendiger_Pfad", "Hinweis",
    "Modell", "KI_Antwort_Tags",
]


# Schritt 56: Berichte beginnen mit "_", damit sie im Explorer (Sortierung nach Name) vor den Fotos stehen.
# Alte Namen ohne "_" werden weiter gelesen; eine vorhandene alte Übersicht wird weitergeführt.
BERICHT_VORSILBE = "_"
VERGLEICH_DATEI = "_Modellvergleich_Uebersicht.csv"     # im BILD_ORDNER, wird bei jedem Vergleichslauf ergänzt
VERGLEICH_DATEI_ALT = "Modellvergleich_Uebersicht.csv"  # Name bis Schritt 55


SPERR_DATEI = os.path.join(tempfile.gettempdir(), "Fotiqueta.lock")   # Sperre gegen Doppelstart auf diesem PC
# Schritt 137: Sperre gegen ein zweites geöffnetes Programmfenster (eigene Datei - die Lauf-Sperre oben nimmt derselbe
# Prozess beim Start eines Laufs zusätzlich; zwei Sperren auf dieselbe Datei würden sich im selben Prozess blockieren)
PROGRAMM_SPERR_DATEI = os.path.join(tempfile.gettempdir(), "Fotiqueta_Programm.lock")


def pause_abwarten():
    """Schritt 486 (Nutzer 19.12.2026: „Gesichter Suchen? Tiere Suchen?“ - Pause auch dort): wartet, solange die
    Oberfläche „❚❚ Pause“ gesetzt hat (LAUF_PAUSE) und niemand stoppt. Gibt die gewartete Zeit in Sekunden zurück -
    die Schleifen rücken damit ihren Start nach (die Pause zählt nicht zur Restzeit)."""
    import time
    t0 = time.time()
    while LAUF_PAUSE and not ABBRUCH_ANGEFORDERT:
        time.sleep(0.2)
    return time.time() - t0


def schreibt_dateien():
    """False im Analyse- und Vergleichsmodus: dann werden weder Bilder noch Protokoll verändert."""
    return not NUR_ANALYSIEREN and not NUR_VERGLEICHEN
