"""Foto-Tagger: Einstellungen und eingebaute Listen (Synonyme, Marken, Regeln, unerwünschte Tags).

Teil des Kerns (Foto_tagger_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import os
import tempfile


# --- EINSTELLUNGEN ---
# Ordner und Modell sind variabel: beim Start abfragen (BEIM_START_FRAGEN) oder als Parameter übergeben:
#   python Foto_tagger_kern.py "D:\Fotos\2025" --modell qwen2.5-vl-7b-instruct
# Die beiden Werte hier sind nur die Vorschläge/Standardwerte.
BILD_ORDNER = os.path.join(os.path.expanduser("~"), "Pictures")


BEIM_START_FRAGEN = True                 # True = beim Start Ordner und Modell abfragen (Enter = Vorschlag übernehmen)


LETZTE_WAHL_MERKEN = True                # True = zuletzt gewählter Ordner/Modell wird beim nächsten Start vorgeschlagen


BEREITS_GETAGGTE_UEBERSPRINGEN = False   # True = Bilder mit vorhandenen Tags/Beschreibung/digiKam-Daten überspringen


EXIFTOOL_MARKER_UEBERSPRINGEN = False    # True = Bilder mit Foto_tagger-Marker überspringen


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


PROBELAUF_ANZAHL = 0                     # >0 = nach N tatsächlich getaggten Bildern stoppen (zum Testen)


DATEIDATUM_ERHALTEN = True               # True = "Änderungsdatum" der Datei bleibt unverändert (wichtig für Sortierung)


UNVERAENDERTE_NICHT_SCHREIBEN = True     # True = Bild nicht anfassen, wenn der Lauf nichts ändern würde (schont OneDrive)


GEO_MAX_FEHLER = 3                       # Ortsauflösung nach so vielen Bildern IN FOLGE ohne Antwort abschalten (0 = nie)


ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]  # Verwaltungs-Vorsilben, die OpenStreetMap manchmal voranstellt:


                                         #   "Parroquia San José" -> "San José" (gilt für Ort und Bundesland)

# --- SICHERHEIT BEIM ERNEUTEN TAGGEN ---
SICHERUNG_ERSTELLEN = True               # True = vor dem Ändern wird das Original gesichert


SICHERUNG_ORDNER = os.path.join(os.path.expanduser("~"), "Foto_tagger_Sicherung")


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


KI_BESCHREIBUNG_ERSETZEN = False         # True = eine Beschreibung, die der Foto-Tagger selbst geschrieben hat (und die


                                         #   seitdem niemand geändert hat), wird durch die neue ersetzt - z. B. nach
                                         #   dem Wechsel zu einem besseren Modell. Eigene Beschreibungen bleiben immer.
                                         #   Aus = vorhandene Beschreibungen werden nie überschrieben.
DIGIKAM_TAGSLIST_ERGAENZEN = True        # True = bei Bildern mit digiKam-TagsList die KI-Tags auch dort eintragen


DIGIKAM_KI_ELTERNTAG = "KI-Tags"         # KI-Tags erscheinen in digiKam unter diesem Eltern-Tag (leicht zu finden/löschen)


DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False  # True = statt "KI-Tags/Hund" vorhandenen Pfad wie "Tiere/Hund" verwenden


KI_PROTOKOLL_DATEI = "Foto_tagger_KI_Tags.json"  # liegt im BILD_ORDNER – bitte nicht löschen


# --- VOKABULAR-EINSTELLUNGEN (FÜR EINHEITLICHE TAGS IN DIGIKAM) ---
VORHANDENE_TAGS_ALS_VORLAGE = True       # True = Liest bestehende digiKam-Tags aus und gibt sie der KI als Vorlage mit


MAX_VORLAGE_TAGS = 40                    # Höchstzahl der häufigsten bestehenden Tags im KI-Prompt


                                         #   (mehr = einheitlicher, aber die KI übernimmt eher unpassende Begriffe)

# Feste Hauptkategorien, aus denen die KI nach Möglichkeit 1-2 passende Begriffe wählen soll
HAUPTKATEGORIEN = [
    "Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag",
    "Natur", "Landschaft", "Tiere", "Pflanzen", "Essen", "Trinken",
    "Architektur", "Technik", "Fahrzeug", "Sport", "Dokument", "Alltag"
]


# EINGEBAUTE Bibliothek: vereinheitlicht Begriffe automatisch (Schlüssel immer kleingeschrieben!).
# Mit der Oberfläche wird sie als Textdatei in den Ordner "Bibliotheken" geschrieben und kann dort bearbeitet
# werden (BIBLIOTHEK_ORDNER). Eigene Ergänzungen gehören in TAG_SYNONYME (weiter unten) - sie haben Vorrang.
EINGEBAUTE_SYNONYME = {
    "haushund": "Hund",
    "hunde": "Hund",
    "welpe": "Hund",
    "hauskatze": "Katze",
    "katzen": "Katze",
    "pkw": "Auto",
    "kfz": "Auto",
    "kraftfahrzeug": "Auto",
    "personenwagen": "Auto",
    "fahrräder": "Fahrrad",
    "rad": "Fahrrad",
    "bäume": "Baum",
    "blumen": "Blume",
    "berge": "Berg",
    "gebirge": "Berg",
    "wolken": "Wolke",
    "kinder": "Kind",
    "menschen": "Personen",
    "leute": "Personen",
    "speise": "Essen",
    "mahlzeit": "Essen",
    "gericht": "Essen",
    "getränk": "Trinken",
    "sonnig": "Sonnenschein",
    "winterlich": "Winter",
    "sommerlich": "Sommer",
    "herbstlich": "Herbst",
    "frühlingshaft": "Frühling",
    # --- ergänzt in v15 (aus den Testläufen) ---
    # Mehrzahl -> Einzahl
    "flugzeuge": "Flugzeug",
    "männer": "Mann",
    "frauen": "Frau",
    "stühle": "Stuhl",
    "tische": "Tisch",
    "flaschen": "Flasche",
    "bierflaschen": "Bierflasche",
    "wandbilder": "Wandbild",
    "wandgemälde": "Wandbild",
    "boote": "Boot",
    "autos": "Auto",
    "fahrzeuge": "Fahrzeug",
    "häuser": "Haus",
    "steine": "Stein",
    "koffern": "Koffer",
    "kabinen": "Kabine",
    "sitzreihen": "Sitzreihe",
    "schilder": "Schild",
    "informations-schilder": "Schild",
    "palmwedeln": "Palmwedel",
    "zelte": "Zelt",
    "verkehrskegeln": "Verkehrskegel",
    # gleiche Bedeutung -> ein Begriff
    "smartphone": "Handy",
    "telefon": "Handy",
    "mobiltelefon": "Handy",
    "selbstporträt": "Selfie",
    "selbstbildnis": "Selfie",
    "stewardin": "Flugbegleiterin",
    "rollfeld": "Vorfeld",
    "landebahn": "Startbahn",
    "start-und-landebahn": "Startbahn",
    "start- und landebahn": "Startbahn",
    "gepäckförderband": "Gepäckband",
    "durchsuchungsgerät": "Metalldetektor",
    "bauwerk": "Gebäude",
    "laden": "Geschäft",
    # englische Wörter
    "tarmac": "Vorfeld",
    "jetbridge": "Fluggastbrücke",
    "jetway": "Fluggastbrücke",
    "checkin": "Check-in",
    "shop": "Geschäft",
    "pickup": "Pick-up",
    "pickup-truck": "Pick-up",
    "pick-up-truck": "Pick-up",
    "steeringwheel": "Lenkrad",
    "steering wheel": "Lenkrad",
    "grass": "Gras",
    # Schreib- und Kunstwörter der KI
    "berger": "Berg",
    "bergen": "Berg",
    "verkehrskonus": "Verkehrskegel",
    "verkehrskonusse": "Verkehrskegel",
    "start-ende-bahn": "Startbahn",
    "durchgangsmagnet": "Metalldetektor",
    "durchgangssuchgerät": "Metalldetektor",
    "gleitwagen": "Bodenfahrzeug",
    "bodengleitwagen": "Bodenfahrzeug",
    "katzendie": "Katze",
    "macaw": "Ara",
    "macaws": "Ara",
    "parrot": "Papagei",
    "papageien": "Papagei",
    "suitcase": "Koffer",
    "currency": "Währung",
    "money": "Geld",
    "fische": "Fisch",
    "airport": "Flughafen",
    "galeria": "Galerie",
    "galería": "Galerie",
    "strasse": "Straße",
    "bench": "Bank",
    "cafe": "Café",
    "paare": "Paar",
    "küsse": "Kuss",
    "pferde": "Pferd",
    "tannen": "Tanne",
    "fichten": "Fichte",
    "körbe": "Korb",
    "holztische": "Tisch",
    "grasfeld": "Wiese",
    "grasland": "Wiese",
    "grasfläche": "Wiese",
    # --- ergänzt in V26.11.20 (Lauf über einen bereits getaggten Bestand) ---
    "moss": "Moos",
    "künstlicheintelligenz": "Künstliche Intelligenz",
    "kunstliche intelligenz": "Künstliche Intelligenz",
    "ki": "Künstliche Intelligenz",
    "paletten": "Palette",
    "holzpaletten": "Palette",
    "rohre": "Rohr",
    "baumstämme": "Baumstamm",
    "münzen": "Münze",
    "dokumente": "Dokument",
    "geschäfte": "Geschäft",
    "werkstücke": "Werkstück",
    "holzbretter": "Holzbrett",
    "bretter": "Brett",
    "lagerregale": "Lagerregal",
    "regale": "Regal",
    "werkshalle": "Werkhalle",
    "werkshallen": "Werkhalle",
    "werkhallen": "Werkhalle",
    "lastwagen": "LKW",                  # Abkürzung bleibt groß; steht "Lkw" im Bestand, gilt diese Schreibweise
    "lastkraftwagen": "LKW",
}


# Marken in offizieller Schreibweise (sonst würde z. B. "IKEA" zu "Ikea" vereinheitlicht) - eigene Bibliothek.
# Marken, die normal geschrieben werden (Samsung, Nokia, Philips, Dacia ...), brauchen keinen Eintrag.
EINGEBAUTE_MARKEN = {
    "ikea": "IKEA",
    "lego": "LEGO",
    "asus": "ASUS",
    "iphone": "iPhone",
    "ipad": "iPad",
    "imac": "iMac",
    "macbook": "MacBook",
    "airpods": "AirPods",
    "playstation": "PlayStation",
    "youtube": "YouTube",
    "whatsapp": "WhatsApp",
    "paypal": "PayPal",
    "dhl": "DHL",
    "bmw": "BMW",
    "vw": "VW",
    "hp": "HP",
    "lg": "LG",
    "aeg": "AEG",
    "obi": "OBI",
    "dm": "dm",
    "oneplus": "OnePlus",
    "gopro": "GoPro",
    "mercedes": "Mercedes-Benz",
    "mercedes benz": "Mercedes-Benz",
    "coca cola": "Coca-Cola",
    "cocacola": "Coca-Cola",
}


# EIGENE Synonyme (Oberfläche: "Eigene Synonyme") - haben Vorrang vor allen Bibliotheken.
TAG_SYNONYME = {}


# Ordner mit Bibliotheks-Dateien (*.txt). Leer = nur die eingebauten Listen (z. B. beim Start ohne Oberfläche).
BIBLIOTHEK_ORDNER = ""


BESTAND_ANGLEICHEN = True               # True = liefert die KI eine Mehrzahl ("Lagerregale") und gibt es im Bestand


                                        #   schon die Einzahl ("Lagerregal"), wird die vorhandene Form genommen -
                                        #   ebenso umgekehrt (KI "Brett", Bestand "Bretter" -> "Bretter")

LM_STUDIO_URL = "http://localhost:1234/v1"


MODELL = "qwen2.5-vl-7b-instruct"        # None = erstes in LM Studio geladenes Modell verwenden


MAX_BILDSEITE = 1536                     # Die KOPIE für die KI wird auf diese Kantenlänge verkleinert - das Foto auf der


                                         #   Platte bleibt immer unverändert in voller Größe.
                                         #   Größer = mehr Details erkennbar, aber mehr Kontext/Grafikspeicher nötig.
                                         #   0 = nicht verkleinern (Originalgröße an die KI; nur mit viel VRAM und großer
                                         #   Context Length in LM Studio sinnvoll - ein 12-MP-Foto braucht grob 12.000+ Token)
TAG_ANZAHL = "4-6"                       # gewünschte Tag-Anzahl (weniger = weniger Vermutungen)


KI_MIN_TAGS = 3                          # weniger brauchbare Tags = "Übersprungen", gar keine = "Fehler KI"; Bild bleibt


                                         #   in beiden Fällen unverändert (0 = Prüfung aus)
KI_MAX_TAGS = 10                         # mehr Tags werden abgeschnitten (die ersten zählen; 0 = keine Grenze)


AUFNAHMEZEIT_AN_KI = True                # True = Aufnahmedatum/-uhrzeit (EXIF) wird der KI mitgeteilt - hilft bei Tageszeit


                                         #   (Sonnenaufgang morgens, Sonnenuntergang abends, Nacht)
VORHANDENE_TAGS_ALS_KONTEXT = True       # True = die vorhandenen eigenen Tags des Bildes (ohne Personen, ohne frühere


                                         #   KI-Tags) gehen als "gelten als richtig" an die KI - sie ergänzt nur noch
                                         #   und widerspricht nicht (im Test: kein "Aal" mehr neben "Wels")
MAX_KONTEXT_TAGS = 30                    # Höchstzahl dieser Tags pro Bild in der Anfrage
MAX_HAUPTKATEGORIEN = 2                  # Schritt 62: höchstens so viele Hauptkategorien je Foto unter den KI-Tags (die
                                         #   ersten zählen; die Anfrage verlangt "1-2", manche Modelle nehmen alle;
                                         #   0 = keine Grenze)
KATEGORIEN_NACHFRAGE = True             # Schritt 67: True = nennt die KI fast nur Hauptkategorien (mindestens 4, dazu
                                         #   höchstens 1 anderer Tag - sie schreibt die Liste ab), wird einmal mit dem
                                         #   Hinweis "konkrete Dinge nennen" nachgefragt; bleibt es so: "Bitte ansehen"
ORDNERNAME_AN_KI = True                 # Schritt 60: True = die Ordnernamen vom Bilderordner bis zum Foto (bereinigt,
                                         #   z. B. "Kinder Firmung 2019 / Messe") gehen als Hinweis auf Anlass und Ort an
                                         #   die KI; Personennamen daraus sollen weder Tag noch Beschreibung werden


TAGESZEIT_PRUEFEN = True                 # True = KI-Tags Sonnenaufgang/-untergang an die Aufnahmezeit anpassen:


                                         #   vormittags -> Sonnenaufgang, nachmittags -> Sonnenuntergang, 10-15 Uhr -> weg
MARKER = "ExifTool (Foto_tagger)"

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
# Bibliothek KI_Regeln_Deutsch.txt (BIBLIOTHEK_ORDNER) und sind dort bearbeitbar; eigene Regeln -> PROMPT_REGELN.
EINGEBAUTE_KI_REGELN = [
    "Tagge nur, was im Bild eindeutig zu sehen ist. Im Zweifel weglassen.",
    "Jahreszeit, Wetter, Tageszeit und Stimmung nur angeben, wenn sie eindeutig erkennbar sind.",
    "Marken, Hersteller und Produktnamen (z. B. Samsung, Dacia, Nokia, Xiaomi, Philips) als Tag in der offiziellen "
    "Schreibweise angeben, aber NUR wenn der Name als Logo oder Schriftzug im Bild lesbar ist. Nie nach Form, Farbe "
    "oder Bemalung raten (z. B. keine Airline nach der Lackierung).",
    "Keine Orte, Länder, Personennamen oder Daten aus abgebildeten Texten, Schildern, Bildschirmen oder Fotos ableiten.",
    "Tierarten nur nennen, wenn sie eindeutig sind (z. B. Hund, Katze, Kuh, Pferd). Bei Fischen, Vögeln und Insekten "
    "im Zweifel nur 'Fisch', 'Vogel' oder 'Insekt'.",
    "Personen nicht namentlich benennen und keine Orte raten.",
    "Zeigt das Bild einen Bildschirm, ein Foto oder ein Dokument, tagge zuerst diesen Gegenstand "
    "(z. B. Smartphone, Fotoalbum, Dokument) und den Inhalt nur allgemein.",
    "'Dokument' nur für abfotografiertes Papier, Formulare, Belege oder Text - nie für Fotos von Personen, "
    "Fahrzeugen, Gebäuden oder Landschaften.",
]


PROMPT_REGELN = []                       # EIGENE Regeln (Oberfläche) - werden nach den Bibliotheks-Regeln angehängt


# Allgemeine KI-Tags weglassen, wenn ein genauerer Begriff schon da ist (eigener Tag oder KI-Tag):
#   "Fahrzeug" neben "Lkw", "Rohr" neben "Kanalrohr". Ortstags und eigene Tags werden nie entfernt.
OBERBEGRIFFE_WEGLASSEN = True


OBERBEGRIFFE = {
    "Fahrzeug": ["Auto", "Lkw", "Traktor", "Bus", "Motorrad", "Fahrrad", "Anhänger", "Bagger", "Baumaschine",
                 "Flugzeug", "Boot", "Schiff", "Zug", "Straßenbahn", "Wohnmobil", "Pick-up", "Kran", "Hebebühne",
                 "Gabelstapler", "Roller", "Quad", "Feuerwehrauto", "Krankenwagen", "Polizeiauto"],
    "Rohrleitung": ["Kanalrohr", "Rohr", "Abwasserrohr", "Drainage", "Wasserleitung"],
    "Tiere": ["Hund", "Katze", "Pferd", "Kuh", "Vogel", "Fisch", "Insekt", "Schaf", "Ziege", "Huhn", "Spinne"],
    "Pflanzen": ["Baum", "Blume", "Strauch", "Moos", "Gras", "Wiese", "Tanne", "Fichte"],
    "Essen": ["Kuchen", "Torte", "Pizza", "Brot", "Obst", "Gemüse", "Eis", "Suppe", "Salat"],
    "Technik": ["Computer", "Laptop", "Handy", "Tablet", "Kamera", "Fernseher", "Bildschirm", "Roboter"],
}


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


ENDUNGEN = (".jpg", ".jpeg", ".png", ".webp")


OHNE_IPTC = (".webp",)                   # Formate, in die kein IPTC geschrieben wird (XMP enthält alles)


EINGEBAUTE_UNERWUENSCHTE = {"bild", "foto", "fotografie", "aufnahme", "hintergrund", "szene", "motiv", "image", "photo",
                      # v15: Füllwörter ohne Suchwert
                      "outdoor", "indoor", "außen", "aussen", "außenbereich", "außenaufnahme", "innen",
                      "freiland", "freiluft", "draußen"}


UNERWUENSCHTE_TAGS = set()              # EIGENE unerwünschte Tags (Oberfläche) - zusätzlich zur Bibliothek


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
# die Projektadresse eintragen, z. B. "https://github.com/<konto>/foto-tagger".
PROJEKT_URL = "https://github.com/Weberbeis/foto-tagger"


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
    "Ermittelter_Ort", "Ermitteltes_Bundesland", "Ermitteltes_Land", "Vollstaendiger_Pfad", "Hinweis",
    "Modell", "KI_Antwort_Tags",
]


# Schritt 56: Berichte beginnen mit "_", damit sie im Explorer (Sortierung nach Name) vor den Fotos stehen.
# Alte Namen ohne "_" werden weiter gelesen; eine vorhandene alte Übersicht wird weitergeführt.
BERICHT_VORSILBE = "_"
VERGLEICH_DATEI = "_Modellvergleich_Uebersicht.csv"     # im BILD_ORDNER, wird bei jedem Vergleichslauf ergänzt
VERGLEICH_DATEI_ALT = "Modellvergleich_Uebersicht.csv"  # Name bis Schritt 55


SPERR_DATEI = os.path.join(tempfile.gettempdir(), "Foto_tagger.lock")   # Sperre gegen Doppelstart auf diesem PC


def schreibt_dateien():
    """False im Analyse- und Vergleichsmodus: dann werden weder Bilder noch Protokoll verändert."""
    return not NUR_ANALYSIEREN and not NUR_VERGLEICHEN
