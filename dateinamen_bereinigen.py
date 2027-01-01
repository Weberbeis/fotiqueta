"""
Dateinamen bereinigen - NUR Bild- und Videodateien
==================================================

Regeln:
  1. "(1)", "(2)" ... (auch mehrfach, z. B. "(1) (1) (1)") werden entfernt.
  2. Leerzeichen werden zu "_" (mehrere hintereinander zu einem "_").
  3. Ziffern, Datum und Uhrzeit bleiben unverändert: "IMG_20200218_170855 1.jpg" -> "IMG_20200218_170855_1.jpg".
  4. Gibt es den neuen Namen im selben Ordner schon, wird hochgezählt ("_1" -> "_2") bzw. "_1" angehängt.
     Es wird NIE eine Datei überschrieben oder gelöscht.
  5. Ordnernamen und andere Dateien (PDF, Dokumente, Datenbanken ...) bleiben unverändert. Einzige Ausnahme
     (abschaltbar, BERICHTE_VORANSTELLEN): CSV-Berichte von Fotiqueta (Tagging_Auswertung_*.csv,
     Tagging_Vergleich_*.csv, Modellvergleich_Uebersicht*.csv) bekommen ein "_" vorangestellt, damit sie im
     Explorer vor den Fotos stehen. Gibt es den Namen mit "_" schon, bleibt der Bericht, wie er ist, und wird
     in Konfliktkopien.csv gemeldet (kein Hochzählen - sonst würde eine falsche Übersicht weitergeführt).
  6. Sync-Konfliktkopien "(# Name clash ... #)" / "(# Edit conflict ... #)" werden NICHT umbenannt, sondern in
     Konfliktkopien.csv aufgelistet (mit Vergleich zum Original) - die gehören von Hand geprüft. Seit Schritt 205
     auch die von Nextcloud, Dropbox und Syncthing (Muster in sprachen\\de\\konfliktkopien.json).
  7. Fotiqueta_KI_Tags.json (KI-Protokoll von Fotiqueta) wird auf die neuen Namen umgestellt, ebenso
     _Fotiqueta_Problemfotos.json (Fenster „Problemfotos“, Schritt 69)
     (vorher gesichert). "zurueck" stellt die Einträge nur für tatsächlich zurückbenannte Dateien wieder um;
     ist ein alter Name inzwischen belegt, bleiben Datei und Eintrag beim neuen Namen (späterer Versuch möglich).
  8. Optional (VIDEOS_VERSCHIEBEN, Schritt 102; seit Umbau-Schritt 4 neben den Fotos): Videos kommen in einen
     Unterordner "Videos" neben ihren Fotos ("Sub\\a.avi" -> "Sub\\Videos\\a.avi"); Videos von Live-Fotos (gleicher
     Name wie ein Foto daneben) bleiben beim Foto; "zurueck" holt sie zurück und entfernt leer gewordene
     Videos-Ordner.
     Schritt 377 (Nutzer 15.12.2026: 96 GB Videos wanderten bei jedem Kopieren des Fotoarchivs mit): wahlweise in
     einen EIGENEN Ordner außerhalb des Bilderordners (VIDEO_ZIEL) mit derselben Unterordner-Struktur
     („<Bilderordner>\\Sub\\Videos\\a.avi“ -> „<VIDEO_ZIEL>\\Sub\\a.avi“) - auch auf ein anderes Laufwerk.

Bedienung:
  Einfach:   Ordner auf "Dateinamen_bereinigen.bat" ziehen -> Plan wird angezeigt -> mit "j" bestätigen.
  Befehle:   python dateinamen_bereinigen.py plan    "D:\\Fotosicherung"   (nur Plan, ändert nichts)
             python dateinamen_bereinigen.py los     "D:\\Fotosicherung"   (benennt laut letztem Plan um)
             python dateinamen_bereinigen.py zurueck "D:\\Fotosicherung"   (macht den letzten Lauf rückgängig)

Alle Pläne und Rückgängig-Protokolle liegen im Unterordner "Protokolle" neben diesem Skript, je Ordner getrennt.

Außerdem (Schritt 63, Reiter "Ordner bereinigen"): alte CSV-Berichte von Fotiqueta in den Papierkorb - je Ordner
bleibt der neueste Auswertungsbericht, die Vergleichsübersicht und jeder Bericht, den Fotiqueta noch braucht
(siehe plane_berichte).
"""
import os, re, sys, csv, json, shutil, hashlib, stat, time, errno
from datetime import datetime
import ft_zahlen
import ft_ausgabe                     # Schritt 211: Ausgabezeilen mit Kennung (nur Standardbibliothek)
import ft_sprache                      # Schritt 205: Texte und Muster aus sprachen\<kürzel>\<modul>.json
Z = ft_zahlen.zahl          # Tausenderpunkt in der Ausgabe (Schritt 66) - kurzer Name für die vielen Meldungen


def _db_text(*pfad, **werte):
    """Schritt 223 (Regel 8): Ausgabe und Meldungen (sprachen\\<sprache>\\dateinamen_bereinigen.json). Die Spalten und
    Werte der CSV-Listen (Grund, Ergebnis) bleiben deutsch - das Programm liest sie selbst wieder."""
    return ft_sprache.text("dateinamen_bereinigen", *pfad, **werte)


def _ba_text(*pfad, **werte):
    """Texte von „Alte Berichte aufräumen“ (Abschnitt „berichte_alt“)."""
    return _db_text("berichte_alt", *pfad, **werte)

BILD_VIDEO = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".tif", ".tiff", ".bmp", ".dng",
              ".cr2", ".cr3", ".nef", ".arw", ".orf", ".rw2", ".raf",
              ".mp4", ".mov", ".avi", ".mkv", ".m4v", ".3gp", ".mts", ".m2ts", ".wmv", ".mpg", ".mpeg",
              ".vob", ".flv", ".webm", ".divx", ".mod", ".asf", ".ogv", ".ts"}   # Schritt 103: weitere Videoformate
# In einer EXE (PyInstaller) liegt __file__ in einem temporären Ordner - dann zählt der Ordner der EXE
HIER = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
PROTOKOLL_WURZEL = os.path.join(HIER, "Protokolle")   # die Fotiqueta-Oberfläche setzt hier ihren eigenen Ordner
PROTOKOLL = "_Fotiqueta_KI_Tags.json"      # Schritt 562: „_“ vorne; Suche über ft_zahlen.ki_datei (auch alter Name)
# Schritt 205: Erkennungsmuster der Sync-Konfliktkopien stehen im Bereich „konfliktkopien“ der Sprachdateien
# sprachen\<kürzel>\konfliktkopien.json (ft_sprache) - die Muster sind in allen Sprachen gleich, gelesen wird die deutsche.


def _konflikt_regex():
    """Alle Muster der Sprachdatei in EINEM Ausdruck (Gruppennamen entfernt - sie dürfen sich nicht wiederholen);
    ohne Datei das bisherige „(# … #)“. Schritt 72: nicht gierig - zwei Marker -> Text dazwischen bleibt."""
    liste = ft_sprache.eintrag("konfliktkopien", sprache=ft_sprache.RUECKFALL) or []
    muster = [k.get("muster", "") for k in liste if isinstance(k, dict) and k.get("muster")]
    muster = [re.sub(r"\(\?P<\w+>", "(", m) for m in muster] or [r"\s*\(#.*?#\)"]
    return re.compile("|".join(f"(?:{m})" for m in muster))


SYNC_KONFLIKT = _konflikt_regex()
# Regel 5: CSV-Berichte von Fotiqueta mit dem alten Namen (ohne "_" am Anfang)
BERICHT = re.compile(r"(Tagging_(Auswertung|Vergleich)_.+|Modellvergleich_Uebersicht(_.+)?)\.csv", re.IGNORECASE)
BERICHTE_VORANSTELLEN = True          # die Oberfläche setzt das aus ihrem Häkchen
# Schritt 102 / Umbau-Schritt 4: Videos auf Wunsch in einen Unterordner "Videos" NEBEN ihren Fotos verschieben:
# <Bilderordner>\Sub\a.avi -> <Bilderordner>\Sub\Videos\a.avi (Name dabei wie üblich bereinigt). Rückgängig wie beim
# Umbenennen. Die Oberfläche setzt den Schalter aus ihrem Häkchen.
VIDEOS_VERSCHIEBEN = False
VIDEO_ORDNER = "Videos"
# Schritt 377 (Nutzer 15.12.2026): leer = wie bisher neben die Fotos; ein Ordner = alle Videos dorthin, mit derselben
# Unterordner-Struktur wie im Bilderordner, ohne die Zwischenordner „Videos“ („Sub\\Videos\\a.avi“ -> „<Ziel>\\Sub\\a.avi“).
# Muss AUSSERHALB des Bilderordners liegen (video_ziel_fehler). Die Oberfläche setzt den Wert.
VIDEO_ZIEL = ""
# Umbau-Schritt 4 (Prototyp, Schritt 3 „Ordnerstruktur bauen“): Videos beim Monat (JJJJ\MM\Videos) oder nicht anfassen;
# das Video eines Live-Fotos geht immer mit seinem Foto
EINSORTIEREN_VIDEOS = True
# Schritt 378 (Nutzer 15.12.2026: „Sollte ‚Videos verschieben‘ nicht in die Ordnerstruktur eingebaut werden?“): leer = wie
# bisher JJJJ\MM\Videos im Bilderordner; ein Ordner = die Videos nach <Ordner>\JJJJ\MM (derselbe eigene Video-Ordner
# wie in Schritt 1, ohne Zwischenordner „Videos“). Muss außerhalb des Bilderordners liegen. Die Oberfläche setzt den Wert.
EINSORTIEREN_VIDEO_ZIEL = ""
# Schritt 260 (Nutzer 05.12.2026): Tiefe der Ordnerstruktur - "jahr" (JJJJ), "monat" (JJJJ\MM, wie bisher) oder
# "tag" (JJJJ\MM\TT). Lose Videos kommen jeweils in den Unterordner „Videos“ daneben. Die Oberfläche setzt den Wert.
# Schritt 466 (Nutzer 18.12.2026: „Bei ‚Ordnerstruktur bauen‘ noch ‚leere Ordner löschen‘ als zusätzliche Option? Also
# bereits vorher vorhandene leere Ordner noch berücksichtigen“): nach dem Einsortieren alle leeren Ordner im
# Bilderordner löschen - auch solche, die schon vorher leer waren, auch mit eigenem Namen; nur Windows-Cache-Dateien
# zählen nicht als Inhalt. Vorher im Plan (Liste LEERE_ORDNER_PLAN), „Rückgängig“ legt sie wieder an.
LEERE_ORDNER_LOESCHEN = True           # die Oberfläche setzt das aus ihrem Häkchen
LEERE_ORDNER_PLAN = "Leere_Ordner_Plan.csv"     # im Protokollordner, Spalte „Ordner“ relativ zum Bilderordner
LEERE_ORDNER_FELDER = ["Ordner"]
# Schritt 561 (Code-Prüfung): das Inhaltsverzeichnis zählt auch nicht als Inhalt - es kann jetzt in jedem Unterordner liegen, und
# ohne Fotos daneben ist es wertlos (ft_verzeichnis.VERZEICHNIS_DATEI und der alte Name ohne „_“)
VERZEICHNIS_NAMEN = {"_fotiqueta_inhaltsverzeichnis.html", "fotiqueta_inhaltsverzeichnis.html"}
NUR_CACHE = {"thumbs.db", ".ds_store"} | VERZEICHNIS_NAMEN       # Code-Prüfung 468: „desktop.ini“ ist Inhalt (Anzeigename/Symbol des Ordners)
EINSORTIEREN_TIEFEN = ("jahr", "monat", "tag")
EINSORTIEREN_TIEFE = "monat"
VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".m4v", ".3gp", ".mts", ".m2ts", ".wmv", ".mpg", ".mpeg",
         ".vob", ".flv", ".webm", ".divx", ".mod", ".asf", ".ogv", ".ts"}   # Schritt 103: .VOB blieb liegen; .ts (Nutzer)
assert VIDEO <= BILD_VIDEO

# Schritt 141: reine Kameranamen (IMG_4201, DSC_1234, DSCF0042, P1010001 …) nach dem Aufnahmedatum umbenennen
# (IMG_20230319_075421.jpg wie bei Android). Nur Einzelfotos jpg/jpeg/heic - keine Serien- und Live-Fotos, keine
# eigenen Namen (der GANZE Name muss einem Kamera-Muster entsprechen). Ohne Aufnahmedatum bleibt der Name.
NACH_DATUM_UMBENENNEN = False          # die Oberfläche setzt das aus ihrem Häkchen
DATUM_ENDUNGEN = {".jpg", ".jpeg", ".heic", ".heif"}
KAMERA_NAME = re.compile(r"(?:IMG|DSC|DSCF|DSCN|DSCI|PICT|CIMG|SAM|DJI|GOPR|_DSC|_MG)_?\d{3,5}|P\d{7}", re.IGNORECASE)
DATUM_LESER = None                     # Funktion(pfade) -> {normcase(pfad): {...}}; None = über ft_exiftool
# Umbau-Schritt 4: Kopie eines Kamerafotos („DSC08425 - Kopie“, „DSC08425 Kopie“, „DSC08425 - Kopie (2)“,
# „DSC08425 Kopie 2“) - Gruppe 1 = Name des Originals
KOPIE_NAME = re.compile(r"(.+?)[\s_]*-?[\s_]*Kopie(?:[\s_]*\(?\d{1,3}\)?)?", re.IGNORECASE)
LETZTE_UEBRIG = []                     # Fotos, die nicht umbenannt/einsortiert wurden (mit Grund) - für die Liste
# Schritt 205: „Art“ = fester Schlüssel je Grund (live, serie, ohne_datum, kopie, konflikt_daneben) - das Fenster
# „Nacharbeiten“ entscheidet daran, nicht am (später übersetzten) Text in „Grund“ (Regel 8)
UEBRIG_FELDER = ["Ordner", "Datei", "Grund", "Art"]


KONFLIKT_FELDER = ["Ordner", "Datei", "Original", "Ergebnis", "Art"]   # Art: abweichend|identisch|original_fehlt|bericht


def _uebrig(ordner, datei, grund, art):
    LETZTE_UEBRIG.append({"Ordner": ordner, "Datei": datei, "Grund": grund, "Art": art})
_DATUM = re.compile(r"(\d{4}):(\d{2}):(\d{2}) (\d{2}):(\d{2}):(\d{2})")


def _tag_gibt_es(treffer):
    """Externe Prüfung 15.12.2026: „2020:02:31“ (Kamera mit falscher Uhr) ergab den Ordner 2020\\02\\31."""
    try:
        datetime(int(treffer.group(1)[:4]), int(treffer.group(2)), int(treffer.group(3)))
        return True
    except ValueError:
        return False


LESE_PAKET = 100                   # Schritt 384: Dateien je ExifTool-Aufruf beim Lesen der Aufnahmedaten (vorher 500)


_AUFNAHMEDATEN = {}                # Schritt 541: {normcase(Pfad): (Zustand der Datei, Aufnahmedaten)} bis zum Programmende


def _datei_zustand(pfad):
    """Größe, Änderungszeit und Dateikennung - ist etwas davon anders, wird die Datei neu gelesen. None: nicht lesbar."""
    try:
        st = os.stat(pfad)
        return st.st_size, st.st_mtime_ns, st.st_ino
    except OSError:
        return None


def lies_aufnahmedaten(pfade):
    """Schritt 541 (Nutzer 30.12.2026: „‚Aufnahmedaten lesen‘ macht er jetzt zum 2. Mal? Das braucht zu viel Zeit“): „Anwenden“
    erstellt den Plan zur Sicherheit neu - schon gelesene, unveränderte Dateien gehen dabei nicht noch einmal durch ExifTool."""
    if DATUM_LESER:
        return DATUM_LESER(pfade) if pfade else {}
    ergebnis, offen, zustand = {}, [], {}
    for p in pfade:
        k = os.path.normcase(os.path.abspath(p))
        zustand[k] = _datei_zustand(p)                     # vor dem Lesen: ändert sie sich dabei, gilt sie als geändert
        alt = _AUFNAHMEDATEN.get(k)
        if alt and zustand[k] and alt[0] == zustand[k]:
            ergebnis[k] = dict(alt[1])
        else:
            offen.append(p)

    def merken(teil):
        for k, info in teil.items():
            if zustand.get(k):
                _AUFNAHMEDATEN[k] = (zustand[k], dict(info))
    ergebnis.update(_lies_aufnahmedaten_neu(offen, merken))
    return ergebnis


def _lies_aufnahmedaten_neu(pfade, merken):
    """Schritt 141: Aufnahmedaten EINES ExifTool-Aufrufs für viele Dateien. Rückgabe {normcase(abs. Pfad): {"datum":
    "JJJJ:MM:TT hh:mm:ss" oder None, "serie": bool, "live": bool}}. Videos: QuickTime-Zeiten sind UTC -> Ortszeit."""
    if not pfade:
        return {}
    import ft_exiftool                                     # erst hier: das Skript bleibt sonst eigenständig
    ergebnis = {}
    # Schritt 384 (Nutzer 15.12.2026: „kein Feedback zur ungefähren Restzeit?“ - Struktur-Plan für ~1.800 Dateien
    # 4 min nur mit Laufbalken): Pakete zu LESE_PAKET Dateien, dazwischen „Aufnahmedaten lesen: 600 von 1.800 Dateien
    # · noch ca. 3 min“ als Aufgaben-Zeile (Balken mit echtem Stand)
    start, uhr, z = time.time(), ft_zahlen.Restzeit(), ft_zahlen.zahl
    for i in range(0, len(pfade), LESE_PAKET):
        teil = pfade[i:i + LESE_PAKET]
        r = ft_exiftool.run_exiftool(["-j", "-q", "-q", "-api", "QuickTimeUTC", "-DateTimeOriginal", "-CreateDate",
                                      "-BurstUUID", "-ContentIdentifier", "-LivePhotoVideoIndex", "-Error"] + teil, timeout=600)
        try:
            daten = json.loads(r.stdout or "[]")
        except ValueError:
            daten = []
        gelesen, unlesbar = {}, set()
        for m in daten:
            datum = None
            for feld in ("DateTimeOriginal", "CreateDate"):
                treffer = _DATUM.match(str(m.get(feld) or ""))
                # Schritt 200 (externe Prüfung): auch Monat und Tag prüfen - Kameras mit falscher Uhr schreiben
                # „2020:00:00“, das ergab Ordner „2020\00“ bzw. Namen „IMG_20200000_…“
                if treffer and not treffer.group(1).startswith("0000") and 1 <= int(treffer.group(2)) <= 12 \
                        and 1 <= int(treffer.group(3)) <= 31 and _tag_gibt_es(treffer):
                    datum = treffer.group(0)
                    break
            schl = os.path.normcase(os.path.abspath(m.get("SourceFile", "")))
            gelesen[schl] = {
                "datum": datum, "serie": bool(m.get("BurstUUID")),
                "live": bool(m.get("ContentIdentifier") or m.get("LivePhotoVideoIndex"))}
            if m.get("Error"):
                unlesbar.add(schl)
        # je Paket: auch nach „Stoppen“ ist das Gelesene nicht umsonst. Schritt 554 (Code-Prüfung): was ExifTool gerade nicht
        # öffnen konnte (Cloud-Abgleich, Virenscanner), nicht merken - es galt sonst bis zum Neustart als „kein Aufnahmedatum“
        merken({k: info for k, info in gelesen.items() if k not in unlesbar})
        ergebnis.update(gelesen)
        fertig = i + len(teil)
        if len(pfade) > LESE_PAKET:
            text = _db_text("daten_lesen", nr=z(fertig), gesamt=z(len(pfade)))
            if fertig < len(pfade):
                text += " · " + ft_zahlen.restzeit_text(uhr.schaetze(time.time() - start, fertig, len(pfade)))
            ft_ausgabe.zeile(text, art="aufgabe", was="aufnahmedaten", teil="lesen", nr=fertig, gesamt=len(pfade))
    return ergebnis


def datum_umbenennungen(wurzel):
    """Schritt 141: {normcase(pfad): neuer_basisname} für reine Kameranamen; Übergangene kommen mit Grund nach
    LETZTE_UEBRIG (kein Aufnahmedatum, Serienbild, Live-Foto, Konfliktkopie daneben)."""
    kandidaten, kopien = [], []
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))
                          and not ft_zahlen.ist_verknuepfung(os.path.join(ordner, u))]     # Schritt 504
        namen = {os.path.splitext(d)[0].lower(): d for d in dateien if os.path.splitext(d)[1].lower() in VIDEO}
        fotos = {os.path.splitext(d)[0].lower(): d for d in dateien if os.path.splitext(d)[1].lower() in DATUM_ENDUNGEN}
        # Schritt 203: Originale mit einer Sync-Konfliktkopie daneben behalten ihren Namen, bis die Kopie von Hand
        # geklärt ist - sonst zeigt „DSCF2986 (# Name clash … #).JPG“ auf ein Original, das es nicht mehr gibt
        mit_konflikt = {(SYNC_KONFLIKT.sub("", os.path.splitext(d)[0]) + os.path.splitext(d)[1]).lower()
                        for d in dateien if SYNC_KONFLIKT.search(os.path.splitext(d)[0])}
        for d in sorted(dateien):
            basis, ext = os.path.splitext(d)
            if ext.lower() not in DATUM_ENDUNGEN or SYNC_KONFLIKT.search(basis):
                continue
            k = KOPIE_NAME.fullmatch(basis)
            if d.lower() in mit_konflikt and (KAMERA_NAME.fullmatch(basis) or (k and KAMERA_NAME.fullmatch(k.group(1)))):
                _uebrig(ordner, d, "Konfliktkopie daneben (erst von Hand klären)", "konflikt_daneben")
                continue
            if KAMERA_NAME.fullmatch(basis):
                kandidaten.append((ordner, d, basis.lower() in namen))
            elif k and KAMERA_NAME.fullmatch(k.group(1)):      # Umbau-Schritt 4: „DSC08425 - Kopie.jpg“
                kopien.append((ordner, d, fotos.get(k.group(1).lower())))
    infos = lies_aufnahmedaten([os.path.join(o, d) for o, d, _ in kandidaten + kopien])
    neu, sekunden = {}, {}
    for ordner, d, mit_video in kandidaten:
        pfad = os.path.normcase(os.path.abspath(os.path.join(ordner, d)))
        info = infos.get(pfad) or {}
        grund, art = (("Live-Foto (Video gleichen Namens daneben)", "live") if mit_video else
                      ("Live-Foto", "live") if info.get("live") else ("Serienbild", "serie") if info.get("serie")
                      else ("kein Aufnahmedatum", "ohne_datum") if not info.get("datum") else ("", ""))
        if grund:
            _uebrig(ordner, d, grund, art)
            continue
        sekunden.setdefault((os.path.normcase(ordner), info["datum"]), []).append((ordner, d, pfad))
    for (_, datum), fotos in sekunden.items():
        if len(fotos) > 1:                     # mehrere Fotos in derselben Sekunde = Serie: lieber unverändert
            for ordner, d, _ in fotos:
                _uebrig(ordner, d, "Serienbild (mehrere Fotos in derselben Sekunde)", "serie")
            continue
        t = _DATUM.match(datum).groups()
        neu[fotos[0][2]] = f"IMG_{t[0]}{t[1]}{t[2]}_{t[3]}{t[4]}{t[5]}"
    # Umbau-Schritt 4 (Nutzer 26.11.2026): eine Kopie folgt ihrem Original - „DSC08425 - Kopie.jpg“ wird zu
    # „IMG_…_Kopie.jpg“. Kopien zählen NICHT als Serienbild (gleiche Aufnahmezeit wie das Original ist ja richtig).
    for ordner, d, original in kopien:
        pfad = os.path.normcase(os.path.abspath(os.path.join(ordner, d)))
        if original:
            orig_pfad = os.path.normcase(os.path.abspath(os.path.join(ordner, original)))
            if orig_pfad in neu:
                neu[pfad] = neu[orig_pfad] + "_Kopie"
            else:
                _uebrig(ordner, d, f"Kopie (Original {original} wird nicht umbenannt)", "kopie")
            continue
        info = infos.get(pfad) or {}                       # ohne Original: nach dem eigenen Aufnahmedatum
        grund, art = (("Live-Foto", "live") if info.get("live") else ("Serienbild", "serie") if info.get("serie")
                      else ("kein Aufnahmedatum", "ohne_datum") if not info.get("datum") else ("", ""))
        if grund:
            _uebrig(ordner, d, grund, art)
            continue
        t = _DATUM.match(info["datum"]).groups()
        neu[pfad] = f"IMG_{t[0]}{t[1]}{t[2]}_{t[3]}{t[4]}{t[5]}_Kopie"
    return neu


# ----------------------------------------------------------------------------------------------------------------
# Ablage der Pläne/Protokolle: Protokolle\<Ordnername>_<Kennung>\
# ----------------------------------------------------------------------------------------------------------------
def ablage(wurzel, anlegen=True):
    wurzel = os.path.abspath(wurzel)
    name = re.sub(r"[^\w\-]+", "_", os.path.basename(wurzel.rstrip("\\/")) or "Laufwerk").strip("_")[:40]
    kennung = hashlib.md5(os.path.normcase(wurzel).encode()).hexdigest()[:8]
    pfad = os.path.join(PROTOKOLL_WURZEL, f"{name}_{kennung}")
    if anlegen:
        os.makedirs(pfad, exist_ok=True)
    return pfad


def plan_datei(wurzel):
    return os.path.join(ablage(wurzel), "Umbenennungsplan.csv")


def konflikt_datei(wurzel):
    return os.path.join(ablage(wurzel), "Konfliktkopien.csv")


def letztes_log(wurzel):
    logs = sorted(f for f in os.listdir(ablage(wurzel))
                  if f.startswith("Rueckgaengig_") and f.endswith(".csv") and "_zurueckgenommen" not in f
                  and not f.endswith("_laufend.csv"))                   # Schritt 247: Begleitdatei von zurueck()
    return os.path.join(ablage(wurzel), logs[-1]) if logs else None


# ----------------------------------------------------------------------------------------------------------------
# Plan
# ----------------------------------------------------------------------------------------------------------------
def neuer_basisname(basis):
    ohne_zaehler = re.sub(r"\s*\(\d+\)", "", basis)
    # Schritt 101 (Nutzerwunsch): Leerzeichen um einen Bindestrich fallen weg - „X - Kopie“ wird „X-Kopie“ statt
    # „X_-_Kopie“. Nur echte Leerzeichen; schon bereinigte Namen mit „_-_“ bleiben unverändert.
    neu = re.sub(r"\s*-\s*", "-", ohne_zaehler.strip())
    neu = re.sub(r"\s+", "_", neu)
    neu = re.sub(r"_{2,}", "_", neu).strip("_")
    return neu or basis, ohne_zaehler != basis


def naechster_name(neu_basis, ext, belegt):
    """Freien Namen finden: 'X_1' belegt -> 'X_2' (hochzählen); sonst 'X' belegt -> 'X_1', 'X_2' ..."""
    if (neu_basis + ext).lower() not in belegt:
        return neu_basis + ext
    # Bewusst nur 1-2 Ziffern als Zähler: längere Endungen sind Bildnummern oder Uhrzeiten der Kamera
    # ('IMG_123', 'IMG_20200218_170855') und dürfen nicht hochgezählt werden ('IMG_124' wäre ein anderes Foto).
    m = re.fullmatch(r"(.*)_(\d{1,2})", neu_basis)
    stamm, n = (m.group(1), int(m.group(2))) if m else (neu_basis, 0)
    while True:
        n += 1
        if f"{stamm}_{n}{ext}".lower() not in belegt:
            return f"{stamm}_{n}{ext}"


JPEG_ENDUNGEN = (".jpg", ".jpeg")
SCHREIBZEIT = re.compile(rb"""(MetadataDate(?:>|="|='))[0-9T:.+\-Z ]{10,35}""")


def jpeg_bilddaten_ab(pfad):
    """Stelle, ab der in einem JPEG das eigentliche Bild steht (Marker SOS) - davor liegen Tags, Vorschau, EXIF. Beim
    Taggen ändert sich nur der Teil davor. None, wenn es kein lesbares JPEG ist."""
    with open(pfad, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return None
        while True:
            kopf = f.read(2)
            if len(kopf) < 2 or kopf[0] != 0xFF:
                return None
            while kopf[1] == 0xFF:                          # Füllbytes
                naechstes = f.read(1)
                if not naechstes:
                    return None
                kopf = b"\xff" + naechstes
            if kopf[1] == 0xDA:
                return f.tell() - 2
            if kopf[1] == 0x01 or 0xD0 <= kopf[1] <= 0xD7:  # Marker ohne Länge
                continue
            laenge = int.from_bytes(f.read(2), "big")
            if laenge < 2:
                return None
            f.seek(laenge - 2, 1)


def ohne_schreibzeit(kopf):
    """Schritt 447 (Nutzer 17.12.2026: „selbes Foto mit den selben Tags, es ist eindeutig ein Duplikat“): Kopf eines JPEG ohne
    den Zeitstempel, den Fotiqueta (wie andere Programme) beim Schreiben von Tags setzt. Schreibt man in zwei gleiche
    Dateien nacheinander dasselbe Album, unterscheiden sie sich nur darin - um eine Sekunde."""
    return SCHREIBZEIT.sub(rb"\1", kopf)


def inhalt_md5(pfad):
    """Prüfsumme einer Datei; bei JPEG zählt die Schreibzeit der Tags nicht mit. Alles andere muss gleich sein."""
    ab = jpeg_bilddaten_ab(pfad) if pfad.lower().endswith(JPEG_ENDUNGEN) else None
    with open(pfad, "rb") as f:
        h = hashlib.md5(ohne_schreibzeit(f.read(ab)) if ab else b"")
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def gleich(a, b):
    """Dieselbe Datei? Schritt 447: die Schreibzeit der Tags zählt nicht (inhalt_md5)."""
    try:
        return os.path.getsize(a) == os.path.getsize(b) and inhalt_md5(a) == inhalt_md5(b)
    except OSError:
        return False


def ist_verschoben(z):
    """Schritt 104: Plan-/Protokollzeile, bei der die Datei den Ordner wechselt (Video nach „Videos“)."""
    return "\\" in z.get("Neu", "") or "/" in z.get("Neu", "")


def ist_struktur_plan(plan):
    """Schritt 265: Plan von „Ordnerstruktur bauen“ (plane_einsortieren: jeder Grund beginnt mit „einsortiert nach“
    bzw. „umgeordnet von“ - fester, deutscher Planwert, nie übersetzt). Für die Ergebniszeile „Einsortiert“ statt
    „Umbenannt“ - auch wenn eine Datei am Ziel „_1“ bekam."""
    return bool(plan) and all(str(z.get("Grund") or "").startswith(("einsortiert nach", "umgeordnet von"))
                              for z in plan)

def video_ordner(wurzel):
    return os.path.join(os.path.abspath(wurzel), VIDEO_ORDNER)


def video_ziel(wurzel, ordner):
    """Zielordner eines Videos aus `ordner`: der Unterordner „Videos“ NEBEN seinen Fotos (`…\\Ordner\\clip.avi` ->
    `…\\Ordner\\Videos\\clip.avi`) - Umbau-Schritt 4 (Nutzer 27.11.2026: „machen wir in der neuen Version richtig“;
    vorher gesammelt in EINEM Ordner „Videos“ oben im Bilderordner, Schritt 102 - passte nicht zu seiner Struktur
    JJJJ\\MM\\Videos). None, wenn das Video schon in einem Videos-Ordner liegt (Schritt 146).
    Schritt 377: mit VIDEO_ZIEL derselbe Unterordner im eigenen Video-Ordner - auch aus einem Ordner „Videos“ (der
    Zwischenordner fällt weg, sonst „Videos\\…\\Videos“)."""
    o = os.path.normpath(os.path.abspath(ordner))
    rel = os.path.relpath(o, os.path.abspath(wurzel))
    if VIDEO_ZIEL:
        teile = [t for t in rel.split(os.sep) if t not in ("", os.curdir) and t.lower() != VIDEO_ORDNER.lower()]
        return os.path.join(os.path.abspath(VIDEO_ZIEL), *teile)
    if any(teil.lower() == VIDEO_ORDNER.lower() for teil in rel.split(os.sep)):
        return None
    return os.path.join(o, VIDEO_ORDNER)


def _unter(pfad, ordner):
    """pfad liegt in ordner oder ist ordner selbst (ohne Groß-/Kleinschreibung, auch über Laufwerke)."""
    p = os.path.normcase(os.path.normpath(os.path.abspath(pfad)))
    o = os.path.normcase(os.path.normpath(os.path.abspath(ordner)))
    return p == o or p.startswith(o.rstrip(os.sep) + os.sep)


def video_ziel_fehler(wurzel, ziel=None):
    """Schritt 377: Schlüssel des Fehlers (dateinamen_bereinigen.json „video_ziel_fehler“) oder None. Der eigene
    Video-Ordner muss ein voller Pfad AUSSERHALB des Bilderordners sein - darin würden die Videos beim nächsten Plan
    wieder mitgezählt; ein Ordner, der den Bilderordner enthält, würde die Fotos mit den Videos mischen."""
    ziel = VIDEO_ZIEL if ziel is None else ziel
    if not ziel or not os.path.isabs(ziel) or os.path.splitdrive(ziel)[1].strip("\\/") == "":
        return "kein_pfad"
    if _unter(ziel, wurzel):
        return "im_bilderordner"
    if _unter(wurzel, ziel):
        return "enthaelt_bilderordner"
    return None


def ist_extern(z):
    """Schritt 377: Plan-/Protokollzeile, deren Ziel ein voller Pfad ist (Video in den eigenen Video-Ordner)."""
    return os.path.isabs(z.get("Neu", "")) or bool(os.path.splitdrive(z.get("Neu", ""))[0])


def extern_wurzel(z, wurzel):
    """Schritt 377: Video-Ordner, in den die Zeile z verschoben hat - aus dem Ziel selbst zurückgerechnet (so viele
    Ebenen hinauf, wie der Ordner unter dem Bilderordner liegt, ohne Zwischenordner „Videos“). Gebraucht, um beim
    Rückgängig leer gewordene Unterordner dort zu entfernen, auch wenn die Einstellung inzwischen anders ist."""
    try:
        rel = os.path.relpath(os.path.abspath(z["Ordner"]), os.path.abspath(wurzel))
    except ValueError:
        return None
    if _ausserhalb(rel):
        return None
    o = os.path.dirname(os.path.abspath(z["Neu"]))
    if rel == os.curdir:
        # Schritt 378: „Ordnerstruktur bauen“ (Zeilen immer mit dem Bilderordner als „Ordner“) legt die Videos nach
        # <Video-Ordner>\JJJJ[\MM[\TT]] - die Datumsordner hinauf bis zum Video-Ordner. Ein Video direkt im
        # Bilderordner (Schritt 1) liegt direkt im Video-Ordner - dessen Name ist kein Datum.
        while re.fullmatch(r"\d{4}|\d{2}", os.path.basename(o)) and os.path.dirname(o) != o:
            o = os.path.dirname(o)
        return o
    tiefe = len([t for t in rel.split(os.sep) if t not in ("", os.curdir) and t.lower() != VIDEO_ORDNER.lower()])
    for _ in range(tiefe):
        o = os.path.dirname(o)
    return o


def live_videos(ordner, dateien):
    """Umbau-Schritt 4: Videos eines Live-Fotos (gleicher Name wie ein Foto daneben, z. B. IMG_4201.HEIC + IMG_4201.MOV)
    - {kleingeschriebener Dateiname des Videos: Dateiname des Fotos}. Sie bleiben immer beim Foto."""
    fotos = {os.path.splitext(d)[0].lower(): d for d in dateien
             if os.path.splitext(d)[1].lower() in BILD_VIDEO - VIDEO}
    return {d.lower(): fotos[os.path.splitext(d)[0].lower()] for d in dateien
            if os.path.splitext(d)[1].lower() in VIDEO and os.path.splitext(d)[0].lower() in fotos}


def konflikt_original(ordner, basis, ext):
    """Pfad des Originals einer Sync-Konfliktkopie. Schritt 203: steht das Original nicht unter dem alten Namen,
    dann unter dem schon bereinigten („IMG_1 1 (# Name clash … #).jpg“ -> „IMG_1_1.jpg“ aus einem früheren Lauf);
    sonst der Pfad unter dem alten Namen (existiert dann nicht = „Original fehlt“)."""
    alt = SYNC_KONFLIKT.sub("", basis)
    orig = os.path.join(ordner, alt + ext)
    if not os.path.isfile(orig):
        bereinigt = os.path.join(ordner, neuer_basisname(alt)[0] + ext)
        if os.path.isfile(bereinigt):
            return bereinigt
    return orig


def plane(wurzel):
    if VIDEOS_VERSCHIEBEN and VIDEO_ZIEL and video_ziel_fehler(wurzel):          # Schritt 377: nie in den Bilderordner
        raise ValueError(_db_text("video_ziel_fehler", video_ziel_fehler(wurzel), ziel=VIDEO_ZIEL, ordner=wurzel))
    zeilen, konflikte = [], []
    belegt_ziel, vorhanden_ziel = {}, {}                   # Schritt 102: Videos-Zielordner -> belegte Namen
    del LETZTE_UEBRIG[:]
    nach_datum = datum_umbenennungen(wurzel) if NACH_DATUM_UMBENENNEN else {}    # Schritt 141
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))
                          and not ft_zahlen.ist_verknuepfung(os.path.join(ordner, u))]     # Schritt 504
        belegt = {d.lower() for d in dateien}
        kandidaten = []
        ziel_ordner = video_ziel(wurzel, ordner) if VIDEOS_VERSCHIEBEN else None
        live = live_videos(ordner, dateien) if ziel_ordner else {}
        for d in sorted(dateien):
            basis, ext = os.path.splitext(d)
            # Schritt 562: auch das KI-Protokoll - nicht, solange ein Journal daneben liegt (das übernimmt erst der nächste Lauf)
            if BERICHTE_VORANSTELLEN and (BERICHT.fullmatch(d) or d == ft_zahlen.KI_DATEI_ALT
                                          and (d + ".journal").lower() not in belegt):       # Regel 5: Bericht von Fotiqueta
                ziel = "_" + d
                if ziel.lower() in belegt:
                    konflikte.append({"Ordner": ordner, "Datei": d, "Original": ziel, "Art": "bericht",
                                      "Ergebnis": "Bericht nicht umbenannt - der Name mit „_“ existiert schon"})
                else:
                    belegt.add(ziel.lower())
                    zeilen.append({"Ordner": ordner, "Alt": d, "Neu": ziel, "Grund": "Bericht: „_“ vorangestellt",
                                   "Duplikat": ""})
                continue
            if ext.lower() not in BILD_VIDEO:
                continue
            if SYNC_KONFLIKT.search(basis):                 # Sync-Konfliktkopie: nur auflisten
                orig = konflikt_original(ordner, basis, ext)
                if not os.path.isfile(orig):
                    art, st = "original_fehlt", "Original fehlt"
                elif gleich(orig, os.path.join(ordner, d)):
                    art, st = "identisch", "identisch mit Original - kann gelöscht werden"
                else:
                    art, st = "abweichend", "weicht vom Original ab - von Hand prüfen"
                # Schritt 205: „Art“ ist ein fester Schlüssel (sprachunabhängig, Regel 8) - „Ergebnis“ nur Anzeige
                konflikte.append({"Ordner": ordner, "Datei": d, "Original": os.path.basename(orig), "Art": art,
                                  "Ergebnis": st})
                continue
            neu_basis, hatte_zaehler = neuer_basisname(basis)
            datum_basis = nach_datum.get(os.path.normcase(os.path.abspath(os.path.join(ordner, d))))
            if datum_basis:                                    # Schritt 141: Kameraname -> Aufnahmedatum
                neu_basis, hatte_zaehler = datum_basis, False
            if ziel_ordner and ext.lower() in VIDEO and d.lower() not in live:   # Video verschieben (Live-Foto: bleibt)
                if ziel_ordner not in belegt_ziel:
                    vorhanden_ziel[ziel_ordner] = ({x.lower(): x for x in os.listdir(ziel_ordner)}
                                                   if os.path.isdir(ziel_ordner) else {})
                    belegt_ziel[ziel_ordner] = set(vorhanden_ziel[ziel_ordner])
                # Schritt 494 (Code-Prüfung B9, wie beim Einsortieren seit Schritt 264): liegt dort schon dasselbe Video
                # unter diesem Namen, nicht als „…_1“ daneben legen - es bleibt, wo es ist, und steht als Duplikat in
                # der Liste für „Nacharbeiten“
                gleichnamig = next((vorhanden_ziel[ziel_ordner][n.lower()] for n in (neu_basis + ext, d)
                                    if n.lower() in vorhanden_ziel[ziel_ordner]), None)
                if gleichnamig and gleich(os.path.join(ordner, d), os.path.join(ziel_ordner, gleichnamig)):
                    ort = os.path.join(ziel_ordner, gleichnamig)
                    _uebrig(ordner, d, "Duplikat: identisch mit "
                            + (ort if VIDEO_ZIEL else os.path.relpath(ort, os.path.abspath(wurzel))), "duplikat")
                    continue
                ziel = naechster_name(neu_basis, ext, belegt_ziel[ziel_ordner])
                belegt_ziel[ziel_ordner].add(ziel.lower())
                # Schritt 377: in den eigenen Video-Ordner mit vollem Pfad (kann auf einem anderen Laufwerk liegen -
                # dort gibt es keinen relativen Weg)
                grund = ["Video nach „" + (ziel_ordner if VIDEO_ZIEL else
                                           os.path.relpath(ziel_ordner, os.path.abspath(wurzel))) + "“ verschoben"]
                if ziel != d:
                    grund.append("Name bereinigt")
                zeilen.append({"Ordner": ordner, "Alt": d,
                               "Neu": (os.path.join(ziel_ordner, ziel) if VIDEO_ZIEL
                                       else os.path.relpath(os.path.join(ziel_ordner, ziel), ordner)),
                               "Grund": "; ".join(grund), "Duplikat": ""})
                belegt.discard(d.lower())
                continue
            if neu_basis + ext != d:
                kandidaten.append((d, neu_basis, ext, hatte_zaehler))
        belegt -= {d.lower() for d, *_ in kandidaten}       # umbenannte Dateien geben ihren Namen frei
        for d, neu_basis, ext, hatte_zaehler in kandidaten:
            grund = []
            if os.path.normcase(os.path.abspath(os.path.join(ordner, d))) in nach_datum:
                grund.append("nach Aufnahmedatum")                # Schritt 141
            if hatte_zaehler: grund.append("(n) entfernt")
            if re.search(r"\s", SYNC_KONFLIKT.sub("", os.path.splitext(d)[0]).replace("(", "").replace(")", "")):
                grund.append("Leerzeichen -> _")
            if not grund:               # Schritt 204: sonst bleibt nur „__“ -> „_“ bzw. „_“ am Rand (Grund war leer)
                grund.append("„_“ bereinigt")
            konflikt_mit = (neu_basis + ext) if (neu_basis + ext).lower() in belegt else ""
            ziel = naechster_name(neu_basis, ext, belegt)
            duplikat = ""
            if konflikt_mit:
                grund.append(f"'{konflikt_mit}' existiert -> {ziel}")
                andere = os.path.join(ordner, konflikt_mit)
                if os.path.isfile(andere) and gleich(andere, os.path.join(ordner, d)):
                    duplikat = f"identisch mit {konflikt_mit}"
            belegt.add(ziel.lower())
            zeilen.append({"Ordner": ordner, "Alt": d, "Neu": ziel, "Grund": "; ".join(grund), "Duplikat": duplikat})
    return zeilen, konflikte


def schreibe(pfad, zeilen, felder):
    """CSV schreiben. Schritt 243 (externe Prüfung): über eine Zwischendatei und fest auf die Platte - ein Absturz
    beim Schreiben ließ sonst ein halbes Rückgängig-Protokoll/einen halben Plan zurück."""
    tmp = f"{pfad}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=felder, delimiter=";")
        w.writeheader(); w.writerows(ft_zahlen.csv_schutz(z) for z in zeilen)      # Schritt 255: keine Formeln
        f.flush()
        os.fsync(f.fileno())
    ersetze_sicher(tmp, pfad)


ERSETZEN_VERSUCHE, ERSETZEN_PAUSE = 6, 0.5


def ersetze_sicher(tmp, ziel):
    """Schritt 264: Zwischendatei an ihren Platz - hält OneDrive/digiKam die Zieldatei kurz fest („[WinError 5] Zugriff
    verweigert“, Erprobung 05.12.2026 bei _Fotiqueta_Problemfotos.json), mehrmals mit kurzer Pause versuchen (wie
    das Wiederherstellen, Schritt 131). Klappt es gar nicht, wird die Zwischendatei entfernt und der Fehler gemeldet.
    Schritt 269 (Code-Prüfung): nur noch ein Weg - ft_zahlen.ersetze_sicher (räumt die .tmp auch bei anderen Fehlern
    auf); Versuche/Pause bleiben über die Werte dieses Moduls einstellbar."""
    ft_zahlen.ersetze_sicher(tmp, ziel, ERSETZEN_VERSUCHE, ERSETZEN_PAUSE)


def benenne_sicher(alt, neu):
    """Schritt 266: Datei umbenennen/verschieben - ist sie gerade von einem anderen Programm geöffnet (Explorer-Vorschau,
    OneDrive beim Synchronisieren: „[WinError 32] … von einem anderen Prozess verwendet“, Erprobung 05.12.2026 beim
    Einsortieren), mehrmals mit kurzer Pause versuchen. os.rename überschreibt unter Windows nie - ein inzwischen
    belegtes Ziel bleibt ein Fehler (FileExistsError ist kein PermissionError), ebenso eine dauerhaft gesperrte Datei."""
    for i in range(ERSETZEN_VERSUCHE):
        try:
            os.rename(alt, neu)
            return
        except PermissionError:
            if i == ERSETZEN_VERSUCHE - 1:
                raise
            time.sleep(ERSETZEN_PAUSE)


def _anderes_laufwerk(e):
    """Schritt 377: os.rename kann nicht über Laufwerksgrenzen (Windows: Fehler 17, sonst EXDEV)."""
    return getattr(e, "winerror", None) == 17 or e.errno == errno.EXDEV


def _kopie_festschreiben(tmp):
    """Schritt 513: Kopie auf dem anderen Laufwerk fest auf die Platte bringen, BEVOR das Original gelöscht wird - für
    Verschobenes gibt es keine Sicherung, ein Stromausfall gerade dann hätte die einzige Fassung gekostet. Pflicht:
    klappt es nicht, bleibt das Original. Eine schreibgeschützte Kopie wird dafür kurz beschreibbar (Windows), danach wie vorher."""
    rechte = stat.S_IMODE(os.stat(tmp).st_mode)
    try:
        if not rechte & stat.S_IWRITE:
            os.chmod(tmp, rechte | stat.S_IWRITE)
        ft_zahlen.auf_platte(tmp, versuche=3)
        if not rechte & stat.S_IWRITE:
            os.chmod(tmp, rechte)
    except OSError as e:
        raise OSError(_db_text("kopie_nicht_fest", fehler=e)) from e


def _entferne_kopie(pfad):
    """Schritt 513: die eigene Kopie wieder löschen - auch eine schreibgeschützte (Windows löscht sie sonst nicht, die Datei
    läge danach doppelt)."""
    try:
        os.chmod(pfad, stat.S_IREAD | stat.S_IWRITE)
        os.remove(pfad)
    except OSError:
        pass


def _byte_gleich(a, b):
    """Schritt 515: Byte für Byte derselbe Inhalt in ZWEI verschiedenen Dateien (Größe, dann Inhalt). Nie True für ein
    und dieselbe Datei unter zwei Schreibweisen - sonst löschte der Aufrufer die einzige."""
    try:
        if os.path.samefile(a, b) or os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, "rb") as fa, open(b, "rb") as fb_:
            while True:
                ta, tb = fa.read(1 << 20), fb_.read(1 << 20)
                if ta != tb:
                    return False
                if not ta:
                    return True
    except (OSError, ValueError):
        return False


def verschiebe_sicher(alt, neu):
    """Schritt 377: wie benenne_sicher, aber auch auf ein anderes Laufwerk (eigener Video-Ordner): dort erst eine
    Kopie unter einem Zwischennamen neben dem Ziel (copy2 behält das Dateidatum - Programmregel), Größe prüfen, fest
    auf die Platte (Schritt 513), dann an den Platz (überschreibt nie: ist das Ziel inzwischen belegt, bleibt das Original
    und die Kopie verschwindet), erst danach das Original löschen. Lässt sich das Original nicht löschen (gesperrt), wird
    die Kopie wieder entfernt - es gibt die Datei nie doppelt und nie gar nicht."""
    try:
        benenne_sicher(alt, neu)
        return
    except OSError as e:
        if not _anderes_laufwerk(e):
            raise
    if os.path.exists(neu):
        raise FileExistsError(_db_text("ziel_existiert"))
    tmp = os.path.join(os.path.dirname(os.path.abspath(neu)), "." + os.path.basename(neu) + ".fotiqueta_tmp")
    try:
        shutil.copy2(alt, tmp)
        if os.path.getsize(tmp) != os.path.getsize(alt):
            raise OSError(_db_text("kopie_unvollstaendig"))
        _kopie_festschreiben(tmp)
        if os.path.exists(neu):
            raise FileExistsError(_db_text("ziel_existiert"))
        os.rename(tmp, neu)
    except BaseException:
        _entferne_kopie(tmp)
        raise
    for i in range(ERSETZEN_VERSUCHE):
        try:
            os.remove(alt)
            return
        except FileNotFoundError:
            return
        except OSError as e:
            # externe Prüfung 15.12.2026: auch bei anderen Fehlern als „gesperrt“ die Kopie wieder entfernen - sonst
            # lag die Datei danach doppelt (Quelle + Ziel), ohne Eintrag im Rückgängig-Protokoll
            if not isinstance(e, PermissionError) or i == ERSETZEN_VERSUCHE - 1:
                # Schritt 513: nur, wenn das Original wirklich noch da ist - bricht ein Netzlaufwerk gerade ab, kann es trotz
                # Fehler schon gelöscht sein; dann ist die Kopie die einzige Fassung (lieber doppelt als weg)
                if os.path.isfile(alt):
                    _entferne_kopie(neu)
                raise
            time.sleep(ERSETZEN_PAUSE)


def entferne_leere_ordner(ordner, wurzel, nur_datum=False):
    """Leer gewordene Ordner von `ordner` aufwärts entfernen, nie wurzel selbst und nie einen Ordner mit Inhalt.
    Schritt 264: OneDrive markiert neu angelegte Ordner schreibgeschützt - dann kann Windows sie nicht löschen
    (Erprobung 05.12.2026: leere Tagesordner blieben stehen); ist der Ordner wirklich leer, wird der Schreibschutz
    aufgehoben und erneut versucht. nur_datum: nur Ordner der Datumsstruktur (ist_datum_pfad)."""
    # Schritt 269 (Code-Prüfung): „D:\“ endet schon auf „\“ - mit „+ os.sep“ passte nie ein Ordner („D:\\\\…“)
    basis = os.path.normcase(os.path.normpath(os.path.abspath(wurzel))).rstrip(os.sep) + os.sep
    o = os.path.abspath(ordner)
    while os.path.normcase(o).startswith(basis) and len(os.path.normcase(o)) > len(basis):
        if nur_datum and not ist_datum_pfad(o, wurzel):
            break
        try:
            inhalt = os.listdir(o)
            if any(n.lower() not in VERZEICHNIS_NAMEN for n in inhalt):
                break
            for n in inhalt:                                    # Schritt 561: nur noch ein Inhaltsverzeichnis darin
                os.remove(os.path.join(o, n))
            try:
                os.rmdir(o)
            except PermissionError:
                os.chmod(o, stat.S_IWRITE)
                os.rmdir(o)
        except OSError:
            break
        o = os.path.dirname(o)


RUECK_FELDER = ["Ordner", "Neu", "Alt"]


def log_zeile(pfad, zeile, felder=RUECK_FELDER):
    """Schritt 243 (externe Prüfung): EINE erledigte Umbenennung sofort ans Rückgängig-Protokoll anhängen und fest auf
    die Platte schreiben (wie das KI-Protokoll). Vorher wurde das Protokoll nur alle 100 Dateien bzw. erst am Ende
    geschrieben - nach einem Absturz kannte „Letzte Änderung rückgängig“ bis zu 99 umbenannte Dateien nicht."""
    # Schritt 254 (Code-Prüfung): auch eine leere Datei (Absturz direkt nach dem Anlegen) bekommt die Kopfzeile -
    # sonst würde die erste Datenzeile beim Lesen zur Kopfzeile
    neu = not os.path.exists(pfad) or os.path.getsize(pfad) == 0
    with open(pfad, "a", encoding="utf-8-sig" if neu else "utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=felder, delimiter=";")
        if neu:
            w.writeheader()
        w.writerow(ft_zahlen.csv_schutz(zeile))
        f.flush()
        os.fsync(f.fileno())


def lies(pfad):
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        return list(ft_zahlen.csv_zeilen(csv.DictReader(f, delimiter=";")))


def lies_roh(pfad):
    """Schritt 255: dieselbe Datei ohne Entschärfung zurückzunehmen (für Protokolle von vor Schritt 255)."""
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def alte_schreibweise(pfad, eintraege, datei_feld="Neu"):
    """Schritt 255 (Code-Prüfung): Protokolle von vor Schritt 255 hatten kein schützendes „'“ - ein Name, der selbst mit
    „'“ beginnt, kam beim Lesen ohne an. Gibt es die Datei unter dem wörtlichen Namen, gilt dieser (ändert eintraege).
    Schritt 258: ebenso Dateien aus Schritt 255/256 mit „,'=“ im Namen (Komma-Regel kam erst mit 257); datei_feld =
    die Spalte mit dem Namen, der JETZT auf der Platte stehen muss („Neu“ im Rückgängig-Protokoll, „Alt“ im Plan).
    Schritt 259 (Code-Prüfung): nur wenn GENAU diese Spalte roh anders lautet und es die Datei roh gibt, ist die Zeile in
    alter Schreibweise - sonst übernahm ein frischer Plan das geschützte „'-Strand.jpg“ der anderen Spalte wörtlich."""
    try:
        roh = lies_roh(pfad)
    except (OSError, ValueError):
        return eintraege
    if len(roh) == len(eintraege):
        for z, r in zip(eintraege, roh):
            if all(isinstance(r.get(k), str) for k in RUECK_FELDER) and r[datei_feld] != z.get(datei_feld) \
                    and os.path.isfile(os.path.join(r["Ordner"], r[datei_feld])):
                z.update({k: r[k] for k in r if isinstance(r[k], str)})
    return eintraege


def zusammenfassung(wurzel, zeilen, konflikte):
    print(_db_text("ordner", ordner=wurzel))
    berichte = sum(1 for z in zeilen if z["Grund"].startswith("Bericht"))
    ft_ausgabe.zeile(_db_text("umzubenennen", anzahl=len(zeilen) - berichte)
                     + (_db_text("berichte", anzahl=berichte) if berichte else ""),
                     art="plan", anzahl=len(zeilen) - berichte)          # Schritt 211: Kennung
    k = [z for z in zeilen if "existiert" in z["Grund"]]
    if k:
        print(_db_text("mit_zaehler", anzahl=Z(len(k)), duplikate=Z(sum(1 for z in k if z["Duplikat"]))))
    videos = sum(1 for z in zeilen if z["Grund"].startswith("Video nach"))
    if videos:
        if VIDEO_ZIEL:                                                           # Schritt 377: eigener Video-Ordner
            print(_db_text("videos_plan_extern", anzahl=videos, ziel=VIDEO_ZIEL))
        else:
            print(_db_text("videos_plan", anzahl=videos, ordner=VIDEO_ORDNER))
    for z in zeilen[:12]:
        ziel = (z["Neu"] if ist_extern(z) else os.path.relpath(os.path.join(z["Ordner"], z["Neu"]), os.path.abspath(wurzel))
                if z["Grund"].startswith("Video nach") else z["Neu"])
        print(f"    {z['Alt']}  ->  {ziel}")
    if len(zeilen) > 12:
        print(_db_text("weitere", anzahl=Z(len(zeilen) - 12)))
    bericht_k = [z for z in konflikte if z["Ergebnis"].startswith("Bericht")]
    sync_k = [z for z in konflikte if not z["Ergebnis"].startswith("Bericht")]
    if sync_k:
        ident = sum(1 for z in sync_k if z["Ergebnis"].startswith("identisch"))
        print(_db_text("sync", anzahl=Z(len(sync_k)), identisch=Z(ident)))
    for z in bericht_k:
        ft_ausgabe.zeile(_db_text("bericht_bleibt", pfad=os.path.join(z["Ordner"], z["Datei"]), original=z["Original"]), stufe="warnung")
    if konflikte:
        print(_db_text("liste", pfad=konflikt_datei(wurzel)))
    print(_db_text("plan", pfad=plan_datei(wurzel)))


# ----------------------------------------------------------------------------------------------------------------
# Umbenennen / Rückgängig
# ----------------------------------------------------------------------------------------------------------------
def finde_protokolle(ordner, wurzel):
    """KI-Protokolle des Ordners und ALLER Elternordner. Schritt 200 (externe Prüfung): bis zum Laufwerk hinauf (wie
    _protokolle_oberhalb) - wurde vorher über einen Oberordner getaggt und jetzt nur ein Unterordner bereinigt, blieb
    das Protokoll im Oberordner auf den alten Namen; die früheren KI-Tags galten danach als eigene. wurzel bleibt
    nur aus Kompatibilität."""
    gefunden, o = [], os.path.abspath(ordner)
    while True:
        gefunden += [p for p in ft_zahlen.ki_dateien(o) if os.path.isfile(p)]
        if os.path.dirname(o) == o:
            return gefunden
        o = os.path.dirname(o)


def _ausserhalb(rel):
    """Relativer Pfad führt aus dem Ordner hinaus („..\\…“)?"""
    return rel == os.pardir or rel.startswith(os.pardir + os.sep)


def _rel_zur_wurzel(pfad, wurzel):
    """Relativer Pfad zum Bilderordner; „..“ ohne Bilderordner oder auf einem anderen Laufwerk (Schritt 377: eigener
    Video-Ordner - os.path.relpath bricht dort unter Windows ab)."""
    if not wurzel:
        return os.pardir
    try:
        return os.path.relpath(pfad, os.path.abspath(wurzel))
    except ValueError:
        return os.pardir


def stelle_protokolle_um(erledigt, wurzel, sicherung, nur_frei=False):
    """nur_frei (Schritt 515, Nachholen): steht unter dem neuen Namen schon ein Eintrag (das Foto wurde inzwischen neu
    getaggt), bleibt dieser - der alte fällt nur weg."""
    geladen, umgestellt, index = {}, 0, {}

    def lade(p):
        if p in geladen:
            return geladen[p]
        if os.path.exists(p + ".journal"):
            ft_ausgabe.zeile(_db_text("journal", pfad=p), stufe="warnung")
            geladen[p] = None
            return None
        # Schritt 200: ein unlesbares Protokoll (z. B. in einem Oberordner) wird übersprungen - es blockiert
        # nicht mehr das Umstellen der übrigen
        try:
            try:
                with open(p, encoding="utf-8-sig") as f:      # Schritt 258: auch mit BOM
                    inhalt = json.load(f)
            except RecursionError:                             # Schritt 258: zu tief verschachtelt = unlesbar
                raise ValueError(_db_text("ungueltig")) from None
            if not isinstance(inhalt, dict) or ft_zahlen.zu_tief(inhalt):     # Schritt 259: auch zu tief
                raise ValueError(_db_text("ungueltig"))
        except (OSError, ValueError) as e:
            ft_ausgabe.zeile(_db_text("protokoll_unlesbar", pfad=p, fehler=e), stufe="warnung")
            geladen[p] = None
            return None
        os.makedirs(sicherung, exist_ok=True)
        kopie = hashlib.md5(p.lower().encode()).hexdigest()[:12] + "_" + PROTOKOLL
        shutil.copy2(p, os.path.join(sicherung, kopie))
        index[kopie] = p
        geladen[p] = inhalt
        return inhalt
    def schluessel(pfad, p):
        return os.path.normcase(os.path.relpath(pfad, os.path.dirname(p)))
    empfaenger = []                                      # Protokolle, die Einträge bekommen (zuerst schreiben)
    for z in erledigt:
        alt_pfad = os.path.abspath(os.path.join(z["Ordner"], z["Alt"]))
        neu_pfad = os.path.abspath(os.path.join(z["Ordner"], z["Neu"]))
        # Schritt 264: ab dem Ordner der Datei suchen (beim Umordnen „2026\11\06\x.jpg“ kann das Protokoll in
        # „2026“ liegen); bei einfachen Namen ist das wie bisher z["Ordner"]
        # Schritt 269 (Code-Prüfung): ALLE Protokolle mit dem alten Namen - der Eintrag des nächsten zieht ins
        # nächste lesbare Protokoll über dem NEUEN Ort; vorher blieb er in einem Unterordner-Protokoll stehen, während
        # das Tagging ihn im Protokoll weiter oben suchte (KI-Tags galten dann als eigene), und Rückgängig fand ihn nicht
        quellen = [p for p in finde_protokolle(os.path.dirname(alt_pfad), wurzel)
                   if lade(p) is not None and schluessel(alt_pfad, p) in geladen[p]]
        if not quellen:
            continue
        ziel_p = next((q for q in finde_protokolle(os.path.dirname(neu_pfad), wurzel) if lade(q) is not None), None)
        if ziel_p is None:
            # kein lesbares Protokoll über dem neuen Ort: ein neues anlegen (im Bilderordner, sonst im neuen Ordner) -
            # nie über eine vorhandene, aber unlesbare Datei
            rel = _rel_zur_wurzel(neu_pfad, wurzel)
            ziel_p = ft_zahlen.ki_datei(os.path.dirname(neu_pfad) if _ausserhalb(rel) else os.path.abspath(wurzel))
            if os.path.exists(ziel_p) or os.path.exists(ziel_p + ".journal"):
                continue
            geladen[ziel_p] = {}
        eintrag = geladen[quellen[0]][schluessel(alt_pfad, quellen[0])]
        for p in quellen:
            geladen[p].pop(schluessel(alt_pfad, p), None)
        # das Ziel war beim Umbenennen frei (benenne_sicher überschreibt nie) - ein Eintrag dort ist veraltet
        if not (nur_frei and schluessel(neu_pfad, ziel_p) in geladen[ziel_p]):
            geladen[ziel_p][schluessel(neu_pfad, ziel_p)] = eintrag
        umgestellt += 1
        if ziel_p not in empfaenger:
            empfaenger.append(ziel_p)
    if index:
        with open(os.path.join(sicherung, "index.json"), "w", encoding="utf-8") as f:   # sofort geschlossen
            json.dump(index, f, ensure_ascii=False, indent=1)
    # Schritt 269: erst die Protokolle, die Einträge bekommen, dann die abgebenden - scheitert ein Schreiben (OneDrive-
    # Sperre), ist ein Eintrag höchstens doppelt, nie verloren
    for p in empfaenger + [p for p in geladen if p not in empfaenger]:
        daten = geladen[p]
        if daten is not None:
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False, indent=1)
            ersetze_sicher(tmp, p)
    return umgestellt


PROBLEMFOTOS = "_Fotiqueta_Problemfotos.json"   # Schritt 69: gemerkte Problemfotos (ft_problemfotos) im Bilderordner
# Muss zu ft_einstellungen.PROBLEMFOTOS_DATEI passen (bewusst nicht importiert: diese Datei bleibt eigenständig).


def stelle_problemfotos_um(erledigt, wurzel):
    """Gemerkte Problemfotos auf die neuen Namen umstellen (sonst fielen umbenannte Fotos aus dem Fenster
    „Problemfotos“, samt Häkchen). Schlüssel = normcase(relativer Pfad), dazu "rel" mit Schreibweise."""
    geladen, umgestellt = {}, 0

    def listen(ordner):
        """Lesbare Listen vom Ordner bis zum Laufwerk (Schritt 200), nächste zuerst."""
        erg, o = [], os.path.abspath(ordner)
        while True:
            p = os.path.join(o, PROBLEMFOTOS)
            if os.path.isfile(p):
                if p not in geladen:
                    try:
                        with open(p, encoding="utf-8-sig") as f:      # Schritt 258: auch mit BOM
                            daten = json.load(f)
                        if ft_zahlen.zu_tief(daten):                   # Schritt 259: sonst Absturz beim Speichern
                            raise ValueError(_db_text("ungueltig"))
                        # Schritt 258 (Code-Prüfung): Typen prüfen wie ft_problemfotos.lade - eine Liste unter „fotos“
                        # oder ein Text als Eintrag brach das Umbenennen sonst NACH dem Umbenennen der Fotos ab
                        if not isinstance(daten, dict) or not isinstance(daten.get("fotos", {}), dict) \
                                or not isinstance(daten.get("geprueft", {}), dict):
                            raise ValueError(_db_text("ungueltig"))
                        daten.setdefault("fotos", {}); daten.setdefault("geprueft", {})
                        geladen[p] = daten
                    except Exception as e:                            # (RecursionError gehört dazu)
                        ft_ausgabe.zeile(_db_text("problemfotos_unlesbar", pfad=p, fehler=e), stufe="warnung")
                        geladen[p] = None
                if geladen[p] is not None:
                    erg.append(p)
            if os.path.dirname(o) == o:
                return erg
            o = os.path.dirname(o)

    def schluessel(pfad, p):
        return os.path.normcase(os.path.relpath(pfad, os.path.dirname(p)))
    empfaenger = []
    for z in erledigt:
        alt_pfad = os.path.abspath(os.path.join(z["Ordner"], z["Alt"]))      # Schritt 264: ab dem Ordner der Datei
        neu_pfad = os.path.abspath(os.path.join(z["Ordner"], z["Neu"]))
        # Schritt 269 (Code-Prüfung): wie beim KI-Protokoll - der Eintrag zieht in die nächste Liste über dem NEUEN
        # Ort (vorher blieb er in einer Unterordner-Liste stehen und das Foto fiel aus dem Fenster „Problemfotos“)
        quellen = [p for p in listen(os.path.dirname(alt_pfad))
                   if schluessel(alt_pfad, p) in geladen[p]["fotos"] or schluessel(alt_pfad, p) in geladen[p]["geprueft"]]
        if not quellen:
            continue
        ziel_p = next(iter(listen(os.path.dirname(neu_pfad))), None)
        if ziel_p is None:
            rel = _rel_zur_wurzel(neu_pfad, wurzel)
            ziel_p = os.path.join(os.path.dirname(neu_pfad) if _ausserhalb(rel) else os.path.abspath(wurzel), PROBLEMFOTOS)
            if os.path.exists(ziel_p):                   # vorhanden, aber unlesbar: nie überschreiben
                continue
            geladen[ziel_p] = {"version": 1, "fotos": {}, "geprueft": {}}
        foto, haken = None, None
        for p in quellen:
            k = schluessel(alt_pfad, p)
            f, g = geladen[p]["fotos"].pop(k, None), geladen[p]["geprueft"].pop(k, None)
            if foto is None and isinstance(f, dict):
                foto = f
            if haken is None and g is not None:
                haken = g
        neu = schluessel(neu_pfad, ziel_p)
        if foto is not None:
            geladen[ziel_p]["fotos"][neu] = dict(foto, rel=os.path.relpath(neu_pfad, os.path.dirname(ziel_p)))
            umgestellt += 1
        if haken is not None:
            geladen[ziel_p]["geprueft"][neu] = haken
        if ziel_p not in empfaenger:
            empfaenger.append(ziel_p)
    for p in empfaenger + [p for p in geladen if p not in empfaenger]:      # Schritt 269: Empfänger zuerst
        daten = geladen[p]
        if isinstance(daten, dict):
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False, indent=1)
            ersetze_sicher(tmp, p)
    return umgestellt


def _vorgang_zeile(vorgang, anzahl, fehler, rest):
    """„Umbenannt: 5 | Fehler: 0 | …“ - Wörter aus texte.json („vorgaenge“, „vorgang“), wie gui_texte.vorgang_ergebnis_text
    (dieses Modul importiert die Oberfläche nicht)."""
    trenner = ft_sprache.text("texte", "vorgang", "trenner")
    return (ft_sprache.text("texte", "vorgang", "wort_teil", wort=ft_sprache.text("texte", "vorgaenge", vorgang, "wort"),
                            anzahl=Z(anzahl)) + trenner
            + ft_sprache.text("texte", "vorgang", "fehler_teil", fehler=Z(fehler)) + trenner + rest)


# ----------------------------------------------------------------------------------------------------------------
# Schritt 515 (Code-Prüfung 514, F3): los() stellt das KI-Protokoll erst am Ende um. Endete das Programm mittendrin
# (Strom weg, Absturz) oder war das Protokoll gesperrt, behielten die schon umbenannten Fotos ihre Einträge unter dem
# alten Namen - beim nächsten KI-Lauf galten sie als neu und ihre früheren KI-Tags als eigene. Jetzt liegt neben dem
# Rückgängig-Protokoll ein Merker, bis das KI-Protokoll umgestellt ist; der nächste Plan, das nächste Anwenden und der
# nächste KI-Lauf ziehen es nach (Gegenstück zur Begleitdatei „…_laufend.csv“ des Rückgängig, Schritt 247).
# ----------------------------------------------------------------------------------------------------------------
MERKER_ENDUNG = ".protokoll_offen"      # „Rueckgaengig_<Zeit>.protokoll_offen“ - keine CSV, kein Rückgängig-Protokoll


def _offen_merker(log):
    return log[:-4] + MERKER_ENDUNG


def _merker_anlegen(log, wurzel):
    """Legt den Merker an (fest auf der Platte). Gelingt das nicht, läuft alles wie bisher ohne Nachholen."""
    try:
        with open(_offen_merker(log), "w", encoding="utf-8") as f:
            f.write(os.path.abspath(wurzel) + "\n")
            f.flush()
            os.fsync(f.fileno())
        return True
    except OSError:
        return False


def _merker_weg(log):
    try:
        os.remove(_offen_merker(log))
    except OSError:
        pass


def _journal_darueber(ordner_menge):
    """Liegt in einem der Ordner oder darüber (bis zum Laufwerk) ein Journal eines KI-Laufs - auch ohne Protokolldatei?"""
    gesehen = set()
    for o in ordner_menge:
        while o not in gesehen:
            gesehen.add(o)
            if any(os.path.exists(p + ".journal") for p in ft_zahlen.ki_dateien(o)):
                return True
            o = os.path.dirname(o)
    return False


def protokolle_nachholen(wurzel):
    """Zieht das KI-Protokoll (und die Problemfotos) für alle Läufe dieses Bilderordners nach, deren Merker noch liegt.
    Umgestellt wird nur, was wirklich noch umbenannt ist: die Datei liegt am neuen Platz und der alte ist frei - kein
    Raten. Ein Eintrag, der unter dem neuen Namen schon steht, bleibt. Liegt noch ein Journal eines KI-Laufs neben
    einem Protokoll, wartet der Merker (der KI-Lauf übernimmt es zuerst und ruft dann hier auf). Gibt die Zahl der
    nachgezogenen Einträge zurück; Fehler werden gemeldet, der Merker bleibt dann für den nächsten Versuch."""
    try:
        ab = ablage(wurzel, anlegen=False)
        merker = sorted(f for f in os.listdir(ab) if f.startswith("Rueckgaengig_") and f.endswith(MERKER_ENDUNG))
    except OSError:
        return 0
    gesamt = 0
    for name in merker:
        m_pfad = os.path.join(ab, name)
        log = m_pfad[:-len(MERKER_ENDUNG)] + ".csv"
        try:
            eintraege = alte_schreibweise(log, lies(log)) if os.path.isfile(log) else []
            offen = [z for z in eintraege if all(isinstance(z.get(k), str) and z.get(k) for k in RUECK_FELDER)
                     and os.path.isfile(os.path.join(z["Ordner"], z["Neu"]))
                     and not os.path.exists(os.path.join(z["Ordner"], z["Alt"]))]
            if offen:
                if _journal_darueber({os.path.dirname(os.path.abspath(os.path.join(z["Ordner"], z[k])))
                                      for z in offen for k in ("Alt", "Neu")}):
                    continue                              # erst das Journal (KI-Lauf), dann wir
                zeit = os.path.basename(log)[len("Rueckgaengig_"):-4]
                gesamt += stelle_protokolle_um(offen, wurzel,
                                               os.path.join(ab, f"KI_Protokoll_Sicherung_{zeit}_nachgeholt"), nur_frei=True)
                try:
                    stelle_problemfotos_um(offen, wurzel)
                except Exception as e:
                    ft_ausgabe.zeile(_db_text("problemfotos_neu", fehler=e), stufe="warnung")
            os.remove(m_pfad)
        except Exception as e:
            ft_ausgabe.zeile(_db_text("nachholen_fehler", fehler=e), stufe="warnung")
    if gesamt:
        ft_ausgabe.zeile(_db_text("nachgeholt", anzahl=Z(gesamt)), stufe="info")
    return gesamt


LETZTES_ERGEBNIS = None       # 2. Code-Prüfung 468: Zahlen des letzten Laufs von los() (Dateien, Fehler, leere Ordner)


def los(wurzel):
    if not os.path.isfile(plan_datei(wurzel)):                     # Schritt 72: verständlich statt Traceback
        print(_db_text("kein_plan"))
        return
    plan = alte_schreibweise(plan_datei(wurzel), lies(plan_datei(wurzel)), "Alt")     # Schritt 258: alter Plan
    # Schritt 466: die Liste leerer Ordner gilt nur zu einem Struktur-Plan (oder allein, wenn nichts einzusortieren ist)
    leere = lies_leere_ordner_plan(wurzel) if (not plan or ist_struktur_plan(plan)) else []
    if not plan and not leere:
        ft_ausgabe.zeile(_db_text("nichts"), art="plan", anzahl=0)
        return
    protokolle_nachholen(wurzel)                         # Schritt 515: erst, was ein früherer Lauf schuldig blieb
    zeit = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log = os.path.join(ablage(wurzel), f"Rueckgaengig_{zeit}.csv")
    sicherung = os.path.join(ablage(wurzel), f"KI_Protokoll_Sicherung_{zeit}")
    erledigt, fehler = [], []
    merker = _merker_anlegen(log, wurzel)                # Schritt 515: bis das KI-Protokoll umgestellt ist

    def schluessel(o, n):
        return os.path.normcase(os.path.abspath(os.path.join(o, n)))
    # Schritt 200 (externe Prüfung): Ziel ist der ALTE Name einer anderen, noch nicht umbenannten Datei des Plans
    # (z. B. „IMG_0001 (1).jpg“ -> „IMG_0001.jpg“, während „IMG_0001.jpg“ nach Datum umbenannt wird) - dann später noch
    # einmal versuchen statt „Ziel existiert inzwischen“ (vorher hing es an der alphabetischen Reihenfolge)
    noch_offen = {schluessel(z["Ordner"], z["Alt"]) for z in plan}
    offen, nr = list(plan), 0
    log_nachholen = False                                # Schritt 254: Anhängen ans Protokoll ist einmal gescheitert
    while offen:
        zurueck_gestellt, weiter = [], False
        for z in offen:
            alt, neu = os.path.join(z["Ordner"], z["Alt"]), os.path.join(z["Ordner"], z["Neu"])
            try:
                if not os.path.isfile(alt):
                    raise FileNotFoundError(_db_text("quelle_fehlt"))
                if os.path.exists(neu):
                    ziel = schluessel(z["Ordner"], z["Neu"])
                    if ziel in noch_offen and ziel != schluessel(z["Ordner"], z["Alt"]):
                        zurueck_gestellt.append(z)
                        continue
                    raise FileExistsError(_db_text("ziel_existiert"))
                os.makedirs(os.path.dirname(os.path.abspath(neu)), exist_ok=True)   # Schritt 102: Videos-Unterordner
                verschiebe_sicher(alt, neu)                      # überschreibt nie; gesperrt: erneut (Schritt 266);
                #                                                  Schritt 377: auch auf ein anderes Laufwerk
                eintrag = {"Ordner": z["Ordner"], "Neu": z["Neu"], "Alt": z["Alt"]}
                erledigt.append(eintrag)
                weiter = True
                # Schritt 243: sofort, nicht alle 100 Dateien. Schritt 254 (Code-Prüfung): scheitert das Anhängen
                # (Protokoll kurz gesperrt, Platte voll), ist die Datei trotzdem umbenannt - kein Datei-Fehler, das
                # ganze Protokoll wird am Ende aus „erledigt“ neu geschrieben
                try:
                    log_zeile(log, eintrag)
                except OSError:
                    log_nachholen = True
            except Exception as e:
                fehler.append(_db_text("datei_fehler", pfad=alt, fehler=e))
            noch_offen.discard(schluessel(z["Ordner"], z["Alt"]))
            nr += 1
        if zurueck_gestellt and not weiter:            # Kreis (A -> B, B -> A): nicht auflösbar, ehrlich melden
            fehler += [_db_text("datei_fehler", pfad=os.path.join(z["Ordner"], z["Alt"]), fehler=_db_text("ziel_existiert"))
                       for z in zurueck_gestellt]
            break
        offen = zurueck_gestellt
    if not erledigt or log_nachholen:                    # wie bisher: auch ein leeres Protokoll anlegen
        schreibe(log, erledigt, RUECK_FELDER)
    # Schritt 264: beim Umordnen leer gewordene Datumsordner entfernen (nur JJJJ\MM\TT\Videos, nie eigene Ordner);
    # „Rückgängig“ legt sie wieder an
    for o in sorted({os.path.dirname(os.path.abspath(os.path.join(z["Ordner"], z["Alt"])))
                     for z in erledigt if os.sep in z["Alt"] or "/" in z["Alt"]}, key=len, reverse=True):
        entferne_leere_ordner(o, wurzel, nur_datum=True)
    # Schritt 377: Videos in den eigenen Video-Ordner - leer gewordene Ordner im Bilderordner entfernen (nur leere, nie
    # den Bilderordner selbst); „Rückgängig“ legt sie wieder an
    for o in sorted({os.path.abspath(z["Ordner"]) for z in erledigt if ist_extern(z)}, key=len, reverse=True):
        entferne_leere_ordner(o, wurzel)
    # Schritt 466; 2. Code-Prüfung 468: ein Fehler hier (Platte voll, Datei gesperrt) darf das Umstellen von KI-Protokoll
    # und Problemfotos nicht verhindern
    leer_weg, leer_nicht = [], []
    try:
        if leere:
            leer_weg, leer_nicht = loesche_leere_ordner(wurzel, leere, protokoll=leere_ordner_log(log))
        if leer_weg:
            try:
                vorhanden = len(lies(leere_ordner_log(log))) if os.path.isfile(leere_ordner_log(log)) else 0
            except (OSError, ValueError):
                vorhanden = 0
            if vorhanden != len(leer_weg):
                schreibe(leere_ordner_log(log), [{"Ordner": o} for o in leer_weg], LEERE_ORDNER_FELDER)
    except (OSError, ValueError) as e:
        ft_ausgabe.zeile(_db_text("leere_ordner", "protokoll_fehler", fehler=e), stufe="warnung")
    _verwerfe_leere_ordner_plan(wurzel)
    try:
        umgestellt = stelle_protokolle_um(erledigt, wurzel, sicherung)
        _merker_weg(log)
    except Exception as e:
        # Schritt 515: der Merker bleibt - der nächste Plan, das nächste Anwenden oder der nächste KI-Lauf zieht nach
        umgestellt = _db_text("protokoll_fehler", fehler=e) + (_db_text("protokoll_spaeter") if merker else "")
    try:
        stelle_problemfotos_um(erledigt, wurzel)
    except Exception as e:
        ft_ausgabe.zeile(_db_text("problemfotos_neu", fehler=e), stufe="warnung")
    # Schritt 104: Videos deutlich nennen; Schritt 142: einsortierte Fotos getrennt zählen
    verschoben = sum(1 for z in erledigt if ist_verschoben(z) and os.path.splitext(z["Alt"])[1].lower() in VIDEO)
    einsortiert = sum(1 for z in erledigt if ist_verschoben(z) and os.path.splitext(z["Alt"])[1].lower() not in VIDEO)
    # Schritt 265: „Ordnerstruktur bauen“ benennt nichts um (Plan: nur Ordnerwechsel, gleicher Dateiname) - die
    # Ergebniszeile sagt dann „Einsortiert“ statt „Umbenannt“
    struktur = ist_struktur_plan(plan) or (not plan and bool(leere))           # Schritt 466: nur leere Ordner
    if struktur:
        rest = ((_db_text("videos_einsortiert_teil", anzahl=Z(verschoben)) if verschoben else "")
                + _db_text("eintraege_umgestellt", anzahl=Z(umgestellt)))
    else:
        rest = ((_db_text("videos_teil", anzahl=Z(verschoben)) if verschoben else "")
                + (_db_text("fotos_teil", anzahl=Z(einsortiert)) if einsortiert else "")
                + _db_text("eintraege_umgestellt", anzahl=Z(umgestellt)))
    vorgang = "einsortieren" if struktur else "umbenennen"
    global LETZTES_ERGEBNIS
    LETZTES_ERGEBNIS = {"wurzel": os.path.abspath(wurzel), "dateien": len(erledigt), "fehler": len(fehler),
                        "leer": len(leer_weg), "leer_nicht": len(leer_nicht)}   # 2. Code-Prüfung 468: für den Assistenten
    ft_ausgabe.zeile("\n" + _vorgang_zeile(vorgang, len(erledigt), len(fehler), rest), art="vorgang_ergebnis",
                     vorgang=vorgang, anzahl=len(erledigt), fehler=len(fehler), rest=rest)
    if verschoben and not struktur:
        extern = sorted({extern_wurzel(z, wurzel) or "" for z in erledigt if ist_extern(z)} - {""})
        if extern:                                                               # Schritt 377
            print(_db_text("videos_fertig_extern", anzahl=verschoben, ziel=extern[0]))
        else:
            print(_db_text("videos_fertig", anzahl=verschoben, ordner=VIDEO_ORDNER))
    if leer_weg:                                                              # Schritt 466
        ft_ausgabe.zeile(_db_text("leere_ordner", "geloescht", anzahl=len(leer_weg)), stufe="ok")
    if leer_nicht:
        ft_ausgabe.zeile(_db_text("leere_ordner", "nicht_geloescht", anzahl=len(leer_nicht)), stufe="warnung")
        for o in leer_nicht[:20]:
            ft_ausgabe.zeile(f"    {os.path.relpath(o, wurzel)}", stufe="warnung")
    for f in fehler[:20]:
        ft_ausgabe.zeile(_db_text("fehler_zeile", fehler=f), stufe="fehler")
    print(_db_text("rueckgaengig_protokoll", pfad=log))


def zurueck(wurzel):
    log = letztes_log(wurzel)
    if not log:
        print(_db_text("kein_rueckgaengig"))
        return
    eintraege = alte_schreibweise(log, lies(log))          # Schritt 255
    zurueck_ok, uebersprungen = [], []
    # Schritt 247 (externe Prüfung): jede gelungene Rückbenennung steht sofort in einer Begleitdatei. Brach ein früherer
    # Versuch ab, bevor das KI-Protokoll umgestellt war (Absturz, Stromausfall), stehen dort GENAU die Dateien, die er
    # schon zurückbenannt hat - ihr Protokoll wird jetzt nachgezogen. Kein Raten über vorhandene Dateien (unter dem
    # alten Namen kann inzwischen eine fremde Datei liegen, test_v26_robustheit Teil 9).
    laufend = log[:-4] + "_laufend.csv"
    if os.path.isfile(laufend):
        # Schritt 254 (Code-Prüfung): eine beim Absturz nur halb geschriebene Zeile (fehlende Felder) verwerfen - sie
        # brach sonst die Umstellung des KI-Protokolls für ALLE zurückbenannten Dateien ab
        schon = [z for z in lies(laufend) if all(isinstance(z.get(k), str) and z.get(k) for k in RUECK_FELDER)]
        erkannt = {(z["Ordner"], z["Neu"], z["Alt"]) for z in schon}
        zurueck_ok += [{"Ordner": z["Ordner"], "Alt": z["Neu"], "Neu": z["Alt"]} for z in schon]
        eintraege_rest = [z for z in eintraege if (z["Ordner"], z["Neu"], z["Alt"]) not in erkannt]
    else:
        eintraege_rest = eintraege
    offen = list(reversed(eintraege_rest))
    spaeter = spaeter_zurueckgeholt(log)                 # Schritt 264
    schon_da = []                                        # lagen schon am alten Platz (für das KI-Protokoll)
    nicht_da, listen = [], {}                            # Schritt 515: nichts mehr zurückzuholen / Ordnerinhalte
    fertig = False
    try:
        while offen:
            z = offen[0]
            neu, alt = os.path.join(z["Ordner"], z["Neu"]), os.path.join(z["Ordner"], z["Alt"])
            if os.path.isfile(neu) and not os.path.exists(alt):
                try:
                    # Schritt 264: beim Umordnen entfernte Datumsordner wieder anlegen
                    os.makedirs(os.path.dirname(os.path.abspath(alt)), exist_ok=True)
                    verschiebe_sicher(neu, alt)                  # Schritt 266: kurz gesperrt -> erneut;
                    #                                              Schritt 377: auch vom anderen Laufwerk zurück
                except OSError as e:
                    # Schritt 72: eine gesperrte Datei (digiKam, OneDrive) bricht nicht mehr alles ab - sonst blieben
                    # die schon zurückbenannten Fotos ohne Umstellung im KI-Protokoll
                    ft_ausgabe.zeile(_db_text("uebersprungen", pfad=neu, grund=e), stufe="warnung")
                    uebersprungen.append(offen.pop(0))
                    continue
                listen.clear()                  # Schritt 515: Ordnerinhalte haben sich geändert
                # umgekehrte Richtung: im KI-Protokoll wird der jetzige (neue) Name wieder zum alten
                eintrag = {"Ordner": z["Ordner"], "Alt": z["Neu"], "Neu": z["Alt"]}
                zurueck_ok.append(eintrag)
                offen.pop(0)                    # Schritt 254: vor dem Anhängen - nie in zurueck_ok UND in offen
                try:
                    log_zeile(laufend, {"Ordner": z["Ordner"], "Neu": z["Neu"], "Alt": z["Alt"]})   # Schritt 247: sofort
                except OSError:
                    pass                        # nur Absturzschutz; das Protokoll stellt zurueck_ok unten ohnehin um
                # Schritt 102: leer gewordene Unterordner von „Videos“ wieder entfernen (nur leere, nie mehr)
                # Schritt 142: ebenso die Jahr-/Monatsordner beim Einsortieren - nur Ordner, aus denen gerade eine
                # verschobene Datei zurückkam, nie den Bilderordner selbst
                # Schritt 264: mit aufgehobenem OneDrive-Schreibschutz (entferne_leere_ordner)
                if ist_verschoben(z):
                    entferne_leere_ordner(os.path.dirname(os.path.abspath(neu)), _rueck_wurzel(z, wurzel))
            elif not os.path.exists(neu) and os.path.isfile(alt) \
                    and os.path.normcase(os.path.abspath(alt)) in spaeter:
                # Schritt 264 (Erprobung 05.12.2026): ein SPÄTERER Lauf hat dieselbe Datei vom selben alten Platz
                # verschoben und wurde schon zurückgenommen - sie liegt also schon wieder hier. Vorher blieb der
                # Eintrag als „übersprungen“ stehen, und jeder weitere Klick hing an diesem Protokoll fest.
                schon_da.append({"Ordner": z["Ordner"], "Alt": z["Neu"], "Neu": z["Alt"]})
                offen.pop(0)
                listen.clear()
                if ist_verschoben(z):
                    entferne_leere_ordner(os.path.dirname(os.path.abspath(neu)), _rueck_wurzel(z, wurzel))
            elif os.path.isfile(neu) and os.path.isfile(alt) and _byte_gleich(neu, alt):
                # Schritt 515 (Code-Prüfung 514, F2): an beiden Orten liegt Byte für Byte dieselbe Datei - ein früheres
                # Rückgängig endete, nachdem die Kopie am alten Platz fertig war und bevor die am neuen entfernt wurde
                # (Absturz beim Zurückholen vom anderen Laufwerk), oder jemand hat sie von Hand zurückkopiert. Die
                # Datei am neuen Platz entfernen = zurückgeholt. Vorher „alter Name inzwischen belegt“ bei jedem Klick
                try:
                    _entferne_kopie(neu)
                except OSError as e:
                    ft_ausgabe.zeile(_db_text("uebersprungen", pfad=neu, grund=e), stufe="warnung")
                    uebersprungen.append(offen.pop(0))
                    continue
                listen.clear()
                zurueck_ok.append({"Ordner": z["Ordner"], "Alt": z["Neu"], "Neu": z["Alt"]})
                offen.pop(0)
                try:
                    log_zeile(laufend, {"Ordner": z["Ordner"], "Neu": z["Neu"], "Alt": z["Alt"]})
                except OSError:
                    pass
                if ist_verschoben(z):
                    entferne_leere_ordner(os.path.dirname(os.path.abspath(neu)), _rueck_wurzel(z, wurzel))
            else:
                # Schritt 264: Grund in der richtigen Reihenfolge - fehlt die Datei, nützt der Hinweis „alter Name
                # belegt“ nichts (sie lag dann meist schon am alten Platz)
                ft_ausgabe.zeile(_db_text("uebersprungen", pfad=neu,
                                          grund=_db_text("datei_fehlt" if not os.path.isfile(neu)
                                                         else "alter_name_belegt")),
                                 stufe="warnung")
                # Schritt 515 (F2): die Datei gibt es am neuen Platz wirklich nicht mehr (gelöscht oder von Hand
                # verschoben; der Ordner ist lesbar) - für sie ist nie mehr etwas zurückzuholen. Ihr Eintrag fällt aus
                # dem Rückgängig-Protokoll; vorher blieb er für immer stehen, jeder Klick hing an diesem Protokoll und
                # ältere Schritte ließen sich nicht mehr zurücknehmen. Das KI-Protokoll bleibt dafür, wie es ist (kein
                # Raten, ob am alten Platz dieselbe oder eine fremde Datei liegt). Nicht erreichbar (Laufwerk getrennt)
                # ist NICHT „weg“ - dann bleibt der Eintrag wie bisher für einen späteren Versuch
                if not os.path.lexists(neu) and ft_zahlen.wirklich_weg(neu, listen):
                    nicht_da.append(offen.pop(0))
                else:
                    uebersprungen.append(offen.pop(0))
        fertig = True
    finally:
        # Schritt 247 (externe Prüfung): auch bei einem Abbruch mittendrin das KI-Protokoll für alles Zurückbenannte
        # umstellen und den Rest im Rückgängig-Protokoll lassen (vorher erst nach der ganzen Schleife)
        if not fertig:
            _zurueck_protokolle(log, wurzel, zurueck_ok + schon_da, uebersprungen + offen, still=True,
                                verwerfen=bool(nicht_da))
    hatte_leere = os.path.isfile(leere_ordner_log(log))
    _leere_ordner_zurueck(log)                                               # Schritt 466
    if eintraege or zurueck_ok or uebersprungen or not hatte_leere:          # Schritt 466: Lauf nur mit leeren Ordnern
        _zurueck_zusammenfassung(zurueck_ok, uebersprungen, eintraege, schon=len(schon_da))
    if nicht_da:                                                             # Schritt 515
        ft_ausgabe.zeile(_db_text("nicht_zurueckholbar", anzahl=len(nicht_da)), stufe="warnung")
    _zurueck_protokolle(log, wurzel, zurueck_ok + schon_da, uebersprungen, verwerfen=bool(nicht_da))


def _rueck_wurzel(z, wurzel):
    """Schritt 377: bis wohin leer gewordene Ordner nach dem Zurückholen entfernt werden - im eigenen Video-Ordner
    dessen Unterordner (nie der Video-Ordner selbst), sonst wie bisher im Bilderordner."""
    if ist_extern(z):
        return extern_wurzel(z, wurzel) or os.path.dirname(os.path.abspath(z["Neu"]))
    return wurzel


def spaeter_zurueckgeholt(log):
    """Schritt 264: volle Pfade (normcase) aller Dateien, die ein SPÄTERER, schon zurückgenommener Lauf
    (Rueckgaengig_…_zurueckgenommen.csv mit späterem Zeitstempel) an diesen alten Platz zurückgeholt hat.
    Schritt 269 (Code-Prüfung): voller Pfad statt (Ordner, Name) - „D:\\Bilder“ + „2026\\x.jpg“ und
    „D:\\Bilder\\2026“ + „x.jpg“ sind dieselbe Datei; nur echte Rückholungen (die Datei lag danach am alten Platz und
    nicht mehr am neuen) zählen; die eigene Sammeldatei dieses Protokolls (gleicher Zeitstempel) nie."""
    ordner, name, erg = os.path.dirname(log), os.path.basename(log), set()
    try:
        namen = os.listdir(ordner)
    except OSError:
        return erg
    endung = "_zurueckgenommen.csv"
    for f in namen:
        if f.startswith("Rueckgaengig_") and f.endswith(endung) and f[:-len(endung)] > name[:-4]:
            try:
                for z in lies(os.path.join(ordner, f)):
                    o, alt, neu = z.get("Ordner") or "", z.get("Alt") or "", z.get("Neu") or ""
                    if o and alt and neu and not os.path.exists(os.path.join(o, neu)):
                        erg.add(os.path.normcase(os.path.abspath(os.path.join(o, alt))))
            except (OSError, ValueError):
                pass
    return erg


def _zurueck_zusammenfassung(zurueck_ok, uebersprungen, eintraege, schon=0):
    # Schritt 264: Videos und Fotos getrennt zählen - seit Schritt 142 wandern auch Fotos in andere Ordner (vorher
    # „davon 78 Videos aus „Videos“ zurückgeholt“ für 78 Fotos)
    verschoben = [z for z in zurueck_ok if ist_verschoben({"Neu": z["Alt"]})]
    zurueck_videos = sum(1 for z in verschoben if os.path.splitext(z["Neu"])[1].lower() in VIDEO)
    zurueck_fotos = len(verschoben) - zurueck_videos
    ft_ausgabe.zeile(_db_text("zurueckbenannt", anzahl=Z(len(zurueck_ok)), gesamt=Z(len(eintraege)))
                     + (_db_text("zurueck_fotos", anzahl=zurueck_fotos) if zurueck_fotos else "")
                     + (_db_text("zurueck_videos", anzahl=zurueck_videos) if zurueck_videos else ""), art="ergebnis",
                     # Schritt 235 (Code-Prüfung): teilweise zurückbenannt = orange, nicht grün
                     stufe="warnung" if uebersprungen or not (zurueck_ok or schon) else None, fehler=len(uebersprungen))
    if schon:
        print(_db_text("schon_zurueck", anzahl=schon))


def _zurueck_protokolle(log, wurzel, zurueck_ok, uebersprungen, still=False, verwerfen=False):
    # KI-Protokoll NUR für tatsächlich zurückbenannte Dateien umstellen (Schritt 43). Früher wurde die ganze
    # Sicherung des Protokolls zurückkopiert - auch für übersprungene Dateien, deren alter Name inzwischen einer
    # ANDEREN Datei gehört (deren Einträge zeigten dann auf das falsche Foto), und Einträge aus späteren
    # Tagging-Läufen gingen verloren. Vorher wird das Protokoll wie beim Umbenennen gesichert.
    if zurueck_ok:
        zeit = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        sicherung = os.path.join(ablage(wurzel), f"KI_Protokoll_Sicherung_{zeit}_vor_Rueckgaengig")
        try:
            umgestellt = stelle_protokolle_um(zurueck_ok, wurzel, sicherung)
            print(_db_text("zurueckgestellt", anzahl=Z(umgestellt)))
        except Exception as e:
            ft_ausgabe.zeile(_db_text("zurueck_fehler", fehler=e), stufe="fehler")
            # Schritt 515 (Code-Prüfung 514, F4): das Rückgängig-Protokoll bleibt, wie es ist, und die Begleitdatei
            # nennt ALLE zurückgeholten Dateien - der nächste Klick auf „Rückgängig“ zieht das KI-Protokoll nach (wie
            # nach einem Absturz, Schritt 247). Vorher wurde das Protokoll trotzdem gelöscht: kein zweiter Versuch.
            # Lässt sich die Begleitdatei nicht schreiben, geht es weiter wie bisher
            try:
                schreibe(log[:-4] + "_laufend.csv",
                         [{"Ordner": z["Ordner"], "Neu": z["Alt"], "Alt": z["Neu"]} for z in zurueck_ok], RUECK_FELDER)
                ft_ausgabe.zeile(_db_text("zurueck_nochmal"), stufe="warnung")
                return
            except OSError:
                pass
        try:
            stelle_problemfotos_um(zurueck_ok, wurzel)
        except Exception as e:
            ft_ausgabe.zeile(_db_text("problemfotos_alt", fehler=e), stufe="warnung")
    # Schritt 269 (Code-Prüfung): jede zurückgeholte Datei kommt sofort in die Sammeldatei „…_zurueckgenommen.csv“ -
    # vorher stand dort nach mehreren Teil-Versuchen nur der letzte Rest, und spaeter_zurueckgeholt kannte die früher
    # zurückgeholten Dateien nicht (ein älteres Protokoll hing dann wieder an „alter Name belegt“ fest)
    gesammelt = log[:-4] + "_zurueckgenommen.csv"
    gesammelt_ok = True
    try:
        for z in zurueck_ok:
            log_zeile(gesammelt, {"Ordner": z["Ordner"], "Neu": z["Alt"], "Alt": z["Neu"]})
    except OSError:
        gesammelt_ok = False
    if uebersprungen:
        # Rest bleibt im Rückgängig-Protokoll: "Letzte Änderung rückgängig" versucht ihn später erneut
        schreibe(log, list(reversed(uebersprungen)), ["Ordner", "Neu", "Alt"])
        if not still:
            ft_ausgabe.zeile(_db_text("uebersprungen_hinweis", anzahl=len(uebersprungen)), stufe="warnung")
    elif gesammelt_ok and os.path.isfile(gesammelt):
        os.remove(log)                                 # nicht versehentlich doppelt zurücknehmen
        _merker_weg(log)                               # Schritt 515: nichts mehr umbenannt - nichts nachzuholen
    elif verwerfen:
        # Schritt 515: im Protokoll stehen nur noch Einträge, für die nichts zurückzuholen war (Datei gelöscht) - keine
        # Sammeldatei „zurückgenommen“ daraus machen (ältere Protokolle läsen sie als „liegt wieder am alten Platz“)
        os.remove(log)
        _merker_weg(log)
    else:
        os.replace(log, gesammelt)                       # Notlösung wie bisher: das ganze Protokoll
        _merker_weg(log)
    # Schritt 247: KI-Protokoll umgestellt und Rest-Protokoll geschrieben - die Begleitdatei wird nicht mehr gebraucht
    try:
        os.remove(log[:-4] + "_laufend.csv")
    except OSError:
        pass


# ----------------------------------------------------------------------------------------------------------------
# Alte Berichte aufräumen (Schritt 63): je Ordner bleibt der neueste Auswertungsbericht und die Vergleichsübersicht;
# ältere Auswertungen, Vergleichs-CSVs und gesperrt gespeicherte Übersicht-Kopien kommen in den Papierkorb.
# Schutz: Eine Auswertung bleibt, solange sie KI-Tags eines noch vorhandenen Fotos enthält, die kein KI-Protokoll
# kennt - Fotiqueta rekonstruiert daraus frühere KI-Tags (sehr alte Läufe ohne Protokoll).
# ----------------------------------------------------------------------------------------------------------------
AUSWERTUNG = re.compile(r"_?Tagging_Auswertung_(.+)\.csv", re.IGNORECASE)
VERGLEICH = re.compile(r"_?Tagging_Vergleich_(.+)\.csv", re.IGNORECASE)
UEBERSICHT_KOPIE = re.compile(r"_?Modellvergleich_Uebersicht_(.+)\.csv", re.IGNORECASE)


def _protokolle_oberhalb(ordner):
    """Alle KI-Protokolle im Ordner und darüber (bis zum Laufwerk) als {Ordner: Schlüsselmenge}; None, wenn
    eines davon ein offenes Journal hat (dann ist nicht sicher, was es enthält)."""
    gefunden, o = {}, os.path.abspath(ordner)
    while True:
        p = ft_zahlen.ki_datei(o)
        if os.path.isfile(p):
            if os.path.exists(p + ".journal"):
                return None
            try:
                with open(p, encoding="utf-8-sig") as f:              # Schritt 258: auch mit BOM
                    daten = json.load(f)
            except RecursionError:
                raise ValueError(p) from None
            # Schritt 258 (Code-Prüfung): ein Protokoll ohne Tabelle gilt als unlesbar (Aufrufer behält die Berichte)
            # statt als leer - sonst kämen Berichte in den Papierkorb, die frühere KI-Tags noch belegen
            if not isinstance(daten, dict):
                raise ValueError(p)
            gefunden[o] = {os.path.normcase(k) for k in daten}
        if os.path.dirname(o) == o:
            return gefunden
        o = os.path.dirname(o)


def _wird_noch_gebraucht(csv_pfad):
    """Grund (Text), warum eine Auswertung bleiben muss - oder ''."""
    ordner = os.path.dirname(csv_pfad)
    try:
        protokolle = _protokolle_oberhalb(ordner)
    except Exception as e:
        return _ba_text("protokoll_unlesbar", fehler=e)
    if protokolle is None:
        return _ba_text("journal_offen")
    try:
        with open(csv_pfad, encoding="utf-8-sig", errors="replace", newline="") as f:
            kopf = f.readline(); f.seek(0)
            leser = csv.DictReader(f, delimiter=";" if kopf.count(";") >= kopf.count(",") else ",")
            # Berichte ab V26.11.20 (Spalte "Modell"): Diese Versionen schreiben das KI-Protokoll immer VOR dem Foto
            # und setzen es beim Rückgängigmachen mit zurück - gibt es ein Protokoll, ist es maßgeblich und der
            # Bericht wird nicht gebraucht (sonst blieben nach "Lauf rückgängig" alle älteren Berichte stehen).
            if protokolle and "Modell" in (leser.fieldnames or []):
                return ""
            for z in ft_zahlen.csv_zeilen(leser):
                if (z.get("Status") or "").strip() != "Aktualisiert":
                    continue
                foto = z.get("Vollstaendiger_Pfad") or (os.path.join(ordner, z.get("Ordner") or ".", z["Dateiname"])
                                                         if z.get("Dateiname") else "")
                # Schritt 255 (Sicherheit): ein Bericht darf nie zum Nachsehen auf einem fremden Server führen. Geprüft und
                # nachgesehen wird DERSELBE bereinigte Pfad („\??\UNC\…“ sah vorher harmlos aus). Ohne Nachsehen ist nicht
                # klar, ob der Bericht gebraucht wird - im Zweifel bleibt er (z. B. NAS einmal als \\NAS, heute als Z:\).
                foto = os.path.abspath(foto) if foto else ""
                server = os.path.splitdrive(foto)[0]
                if server.startswith("\\\\") and os.path.normcase(server) != os.path.normcase(
                        os.path.splitdrive(os.path.abspath(ordner))[0]):
                    return _ba_text("unbekannte_tags", datei=os.path.basename(foto))
                if not foto or not os.path.isfile(foto):
                    continue                                  # Foto gibt es nicht mehr - nichts zu rekonstruieren
                bekannt = False
                for basis, schluessel in protokolle.items():
                    try:
                        if os.path.normcase(os.path.relpath(foto, basis)) in schluessel:
                            bekannt = True
                            break
                    except ValueError:                        # anderes Laufwerk
                        continue
                if not bekannt:
                    return _ba_text("unbekannte_tags", datei=os.path.basename(foto))
    except Exception as e:
        return _ba_text("nicht_lesbar", fehler=e)
    return ""


_BERICHT_ZEIT = re.compile(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d")


def _berichts_zeit(ordner, datei):
    """Schritt 257: Zeitpunkt eines Berichts zum Sortieren - aus dem Namen, wenn er ein gültiges Datum trägt, sonst das
    Dateidatum. Vorher zählte der Text im Namen: ein Bericht „…_zzz.csv“ galt als neuester und der echte neueste kam
    womöglich in den Papierkorb."""
    teil = AUSWERTUNG.fullmatch(datei).group(1)
    # Schritt 258 (Code-Prüfung): das Datum am ANFANG zählt - eine Kopie „…_2026-12-01_10-00-00 - Kopie.csv“ sortierte
    # sonst nach ihrem (neueren) Dateidatum und galt als neuester Bericht
    # Schritt 259 (Code-Prüfung): bei gleicher Zeit gilt das Original (Name ohne Zusatz) als neuer als die Kopie - sonst
    # entschied die Reihenfolge im Verzeichnis (auf FAT/exFAT gewann die Kopie)
    treffer = _BERICHT_ZEIT.match(teil)
    if treffer:
        try:
            return (datetime.strptime(treffer.group(0), "%Y-%m-%d_%H-%M-%S").strftime("%Y-%m-%d_%H-%M-%S"),
                    1 if teil == treffer.group(0) else 0)
        except ValueError:
            pass
    try:
        return (datetime.fromtimestamp(os.path.getmtime(os.path.join(ordner, datei))).strftime("%Y-%m-%d_%H-%M-%S"), 0)
    except (OSError, ValueError, OverflowError):
        return ("", 0)


def plane_berichte(wurzel):
    """(loeschen, behalten): Listen von {Ordner, Datei, Grund} für alle Berichte im Ordner und den Unterordnern."""
    loeschen, behalten = [], []
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))
                          and not ft_zahlen.ist_verknuepfung(os.path.join(ordner, u))]     # Schritt 504
        auswertungen = sorted((d for d in dateien if AUSWERTUNG.fullmatch(d)),
                              key=lambda d, o=ordner: _berichts_zeit(o, d))      # Zeitstempel, mit oder ohne "_"
        for d in sorted(dateien):
            if VERGLEICH.fullmatch(d):
                loeschen.append({"Ordner": ordner, "Datei": d, "Grund": _ba_text("vergleichslauf")})
            elif UEBERSICHT_KOPIE.fullmatch(d):
                loeschen.append({"Ordner": ordner, "Datei": d, "Grund": _ba_text("uebersicht_kopie")})
        for i, d in enumerate(auswertungen):
            if i == len(auswertungen) - 1:
                behalten.append({"Ordner": ordner, "Datei": d, "Grund": _ba_text("neuester")})
                continue
            grund = _wird_noch_gebraucht(os.path.join(ordner, d))
            if grund:
                behalten.append({"Ordner": ordner, "Datei": d, "Grund": grund})
            else:
                loeschen.append({"Ordner": ordner, "Datei": d, "Grund": _ba_text("aelter")})
    return loeschen, behalten


# Schritt 531 (Nutzer 28.12.2026: „alle Fotiqueta Dateien löschen, was dann wirklich alles löscht, was von Fotiqueta
# angelegt wurde. Also alle CSV, html, und so weiter“): Art -> Muster des ganzen Dateinamens. Nur Namen, die Fotiqueta
# selbst vergibt - eine eigene „Reise.csv“ bleibt. „a.jpg_original“ gehört NICHT dazu: das sind die Originalfotos.
FOTIQUETA_DATEIEN = {
    "berichte": r"_?Tagging_(Auswertung|Vergleich)_.+\.csv|_?Modellvergleich_Uebersicht(_.+)?\.csv"
                r"|_?Tagging_(Auswertung|Vergleich)_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d.*\.html",
    "verzeichnis": r"_?Fotiqueta_Inhaltsverzeichnis\.html",
    "ki": r"_?(Fotiqueta|Foto_tagger)_KI_Tags(_alt)?\.json(\.journal(\.defekt)?)?",
    "problemfotos": r"_Fotiqueta_Problemfotos\.json",
    "angaben": r"_Fotiqueta_Ordner\.json(\.defekt\d*)?",
}
_FOTIQUETA_MUSTER = {art: re.compile(f"(?:{m})(?:\\.tmp)?", re.IGNORECASE) for art, m in FOTIQUETA_DATEIEN.items()}


def fotiqueta_art(datei):
    """Welche Art Fotiqueta-Datei ist das (Schlüssel von FOTIQUETA_DATEIEN)? None = nicht von Fotiqueta. Auch
    Konfliktkopien der Sync-Programme zählen dazu."""
    namen = {datei, SYNC_KONFLIKT.sub("", datei)}
    return next((art for art, m in _FOTIQUETA_MUSTER.items() if any(m.fullmatch(n) for n in namen)), None)


def fotiqueta_dateien(wurzel, auslassen=()):
    """Alles, was Fotiqueta im Bilderordner samt Unterordnern angelegt hat: [{Ordner, Datei, Grund (Art)}]. auslassen:
    Ordner, die nicht durchsucht werden (Sicherungen, Protokolle - falls sie im Bilderordner liegen)."""
    nicht = {os.path.normcase(os.path.abspath(o)) for o in list(auslassen) + [PROTOKOLL_WURZEL] if o}
    erg = []
    for ordner, unterordner, dateien in os.walk(os.path.abspath(wurzel)):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))
                          and os.path.normcase(os.path.join(ordner, u)) not in nicht
                          and not ft_zahlen.ist_verknuepfung(os.path.join(ordner, u))]
        erg += [{"Ordner": ordner, "Datei": d, "Grund": art} for d in sorted(dateien) if (art := fotiqueta_art(d))]
    return erg


# Antworten von SHFileOperationW: Zugriff verweigert (5, DE_ACCESSDENIEDSRC), Datei in Benutzung (32, 33)
PAPIERKORB_GRUENDE = {5: "verweigert", 0x78: "verweigert", 32: "benutzt", 33: "benutzt"}


def in_papierkorb(pfad):
    """Datei in den Windows-Papierkorb verschieben (wiederherstellbar). Fehler als Ausnahme.
    Schritt 560 (Nutzer-Bild 31.12.2026: „Papierkorb fehlgeschlagen (Code 120)“ bei drei Dateien, die Nextcloud neu geladen
    hatte): bei „verweigert“ einmal ohne Schreibschutz versuchen; klappt es nicht, ist er wie vorher, und der Grund steht in
    Worten da. Zugriffsrechte ändert Fotiqueta nicht."""
    if os.name != "nt":
        raise OSError(_ba_text("nur_windows"))
    code, abgebrochen = _papierkorb_einmal(pfad)
    if PAPIERKORB_GRUENDE.get(code) == "verweigert":
        try:
            rechte = os.stat(pfad).st_mode
            if not rechte & stat.S_IWRITE:
                os.chmod(pfad, rechte | stat.S_IWRITE)
                code, abgebrochen = _papierkorb_einmal(pfad)
                if os.path.exists(pfad):
                    os.chmod(pfad, rechte)
        except OSError:
            pass
    if code or abgebrochen or os.path.exists(pfad):
        grund = PAPIERKORB_GRUENDE.get(code)
        raise OSError(_ba_text("papierkorb_grund", grund, code=code) if grund else _ba_text("papierkorb_fehler", code=code))


def _papierkorb_einmal(pfad):
    """Ein Versuch -> (Antwort von Windows, abgebrochen?)."""
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    # Schritt 321 (Code-Prüfung): FOF_WANTNUKEWARNING - auf Laufwerken ohne Papierkorb (Netzwerkfreigabe, viele
    # USB-Laufwerke, Datei größer als der Papierkorb) löschte Windows mit FOF_NOCONFIRMATION sonst still ENDGÜLTIG und
    # meldete Erfolg; jetzt fragt Windows vorher („endgültig löschen?“), Nein = Fehler, die Datei bleibt
    FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI, FOF_WANTNUKEWARNING = \
        3, 0x4, 0x10, 0x40, 0x400, 0x4000
    op = SHFILEOPSTRUCTW(None, FO_DELETE, os.path.abspath(pfad) + "\0", None,
                         FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI | FOF_WANTNUKEWARNING,
                         False, None, None)
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    return rc, bool(op.fAnyOperationsAborted)


def zeige_berichte_plan(wurzel):
    loeschen, behalten = plane_berichte(wurzel)
    print(_db_text("ordner", ordner=wurzel))
    print(_ba_text("plan", anzahl=Z(len(loeschen))))
    for z in loeschen[:40]:
        print(_ba_text("zeile", datei=os.path.relpath(os.path.join(z["Ordner"], z["Datei"]), wurzel), grund=z["Grund"]))
    if len(loeschen) > 40:
        print(_db_text("weitere", anzahl=Z(len(loeschen) - 40)))
    if behalten:
        print(_ba_text("bleiben", anzahl=Z(len(behalten))))
        for z in behalten[:40]:
            print(_ba_text("zeile", datei=os.path.relpath(os.path.join(z["Ordner"], z["Datei"]), wurzel), grund=z["Grund"]))
    print(_ba_text("immer"))
    return loeschen


def berichte_aufraeumen(wurzel, liste=None, abbruch=None):
    """Die Berichte laut Plan in den Papierkorb (vorher erneut planen, falls keine Liste übergeben wird). Schritt 534: mit
    Stand für Balken und Statuszeile; abbruch() -> True hält vor der nächsten Datei an."""
    liste = plane_berichte(wurzel)[0] if liste is None else liste
    ok, fehler, letzte = 0, [], 0.0
    for nr, z in enumerate(liste, 1):
        if abbruch and abbruch():
            break
        if time.time() - letzte >= 0.5 or nr == len(liste):
            letzte = time.time()
            ft_ausgabe.zeile(ft_sprache.text("nacharbeiten", "fenster", "alle_laeuft", anzahl=Z(nr), gesamt=Z(len(liste))),
                             art="aufgabe", was="berichte", teil="loeschen", nr=nr, gesamt=len(liste))
        pfad = os.path.join(z["Ordner"], z["Datei"])
        try:
            in_papierkorb(pfad)
            ok += 1
        except Exception as e:
            fehler.append(f"{pfad}: {e}")
    # gleicher Aufbau wie "Umbenannt: n | Fehler: m" - die Oberfläche färbt die Zeile danach ein
    rest = _ba_text("papierkorb_rest")
    ft_ausgabe.zeile("\n" + _vorgang_zeile("loeschen", ok, len(fehler), rest), art="vorgang_ergebnis",
                     vorgang="loeschen", anzahl=ok, fehler=len(fehler), rest=rest)
    for f in fehler[:20]:
        ft_ausgabe.zeile(_db_text("fehler_zeile", fehler=f), stufe="fehler")
    return ok, fehler


# ----------------------------------------------------------------------------------------------------------------
def uebrig_datei(wurzel):
    return os.path.join(ablage(wurzel), "Nicht_umbenannt.csv")


def zeige_uebrig(wurzel, was):
    """Schritt 141: Liste der übergangenen Fotos schreiben und kurz zusammenfassen (zum Nacharbeiten von Hand)."""
    schreibe(uebrig_datei(wurzel), LETZTE_UEBRIG, UEBRIG_FELDER)
    if not LETZTE_UEBRIG:
        return
    from collections import Counter
    # Schritt 223: Anzeige über die Art (Schlüssel); die Spalte „Grund“ der CSV bleibt deutsch
    gruende = Counter(ft_sprache.text("dateinamen_bereinigen", "uebrig", "arten", z.get("Art") or "-",
                                      ersatz=z["Grund"].split(" (")[0]) for z in LETZTE_UEBRIG)
    print(_db_text("uebrig", "nicht", was=_db_text("uebrig", was), anzahl=len(LETZTE_UEBRIG),
                   gruende=", ".join(f"{g} {Z(n)}" for g, n in gruende.most_common())))
    print(_db_text("uebrig", "liste", pfad=uebrig_datei(wurzel)))


def erstelle_plan(wurzel):
    protokolle_nachholen(wurzel)                   # Schritt 515: was ein abgebrochener Lauf schuldig blieb
    _verwerfe_leere_ordner_plan(wurzel)            # Schritt 466: gehört nur zum Struktur-Plan
    zeilen, konflikte = plane(wurzel)
    schreibe(plan_datei(wurzel), zeilen, ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    schreibe(konflikt_datei(wurzel), konflikte, KONFLIKT_FELDER)
    zusammenfassung(wurzel, zeilen, konflikte)
    if NACH_DATUM_UMBENENNEN:                                                   # Schritt 141
        datum = sum(1 for z in zeilen if z["Grund"].startswith("nach Aufnahmedatum"))
        print(_db_text("nach_datum", anzahl=datum))
        zeige_uebrig(wurzel, "datum")
    elif LETZTE_UEBRIG:         # Schritt 494: Videos, die im Videos-Ordner schon liegen (Duplikate)
        zeige_uebrig(wurzel, "verschoben")
    else:                       # Schritt 204: keine veraltete Liste eines früheren Plans mit Datum stehen lassen
        try:
            os.remove(uebrig_datei(wurzel))
        except FileNotFoundError:
            pass
    return zeilen


# ----------------------------------------------------------------------------------------------------------------
# Schritt 142: Ordnerstruktur bauen - lose Fotos/Videos direkt im Bilderordner nach JJJJ\MM einsortieren (Videos nach
# JJJJ\MM\Videos - Schritt 144, Struktur des Nutzers). Ordner mit eigenem Namen und deren Inhalt bleiben unverändert; ohne Aufnahmedatum bleibt die Datei
# liegen (kein Dateidatum als Ersatz). Schritt 260: wahlweise auch JJJJ oder JJJJ\MM\TT (EINSORTIEREN_TIEFE).
# Eigener Schritt nach dem Umbenennen (Nutzer: erst umbenennen, dann auswerten,
# dann bauen). Ausführen/Rückgängig wie beim Umbenennen (gleicher Plan, gleiches Rückgängig-Protokoll).
# ----------------------------------------------------------------------------------------------------------------
def einsortier_teil(datum, tiefe=None):
    """Schritt 260: Zielordner (relativ) aus „JJJJ:MM:TT hh:mm:ss“ je nach EINSORTIEREN_TIEFE - JJJJ, JJJJ\\MM oder
    JJJJ\\MM\\TT. Unbekannter Wert -> Monat (bisheriges Verhalten)."""
    tiefe = tiefe or EINSORTIEREN_TIEFE
    if tiefe == "jahr":
        return datum[:4]
    if tiefe == "tag":
        return os.path.join(datum[:4], datum[5:7], datum[8:10])
    return os.path.join(datum[:4], datum[5:7])


def aufbau_text(tiefe=None):
    """Schritt 260: Aufbau der Struktur für Ausgabe/Meldungen in der Programmsprache (z. B. „Jahr\\Monat“)."""
    tiefe = tiefe if tiefe in EINSORTIEREN_TIEFEN else (EINSORTIEREN_TIEFE if EINSORTIEREN_TIEFE in EINSORTIEREN_TIEFEN
                                                        else "monat")
    return _db_text("aufbau", tiefe)


# Schritt 264 (Nutzer 05.12.2026: „Wenn die Ordnerstruktur schon JJJJ\MM oder JJJJ\MM\TT ist, sollte ein Wechsel der
# Strukturtiefe doch möglich sein? Nur ein eigener Ordnername sollte unangetastet bleiben.“): Datumsordner (JJJJ direkt
# im Bilderordner, darin MM, darin TT, je mit „Videos“) werden mit umgeordnet - aber nur, wenn ihr Name zu den
# Aufnahmedaten der Fotos darin passt (Nutzer: „dann haben wir nie Konflikte mit eigenen Ordnernamen, die zufällig
# 2022 oder 08 heißen“). Einzelne Fotos mit anderem Datum in einem passenden Ordner bleiben liegen (Schritt 2).
DATUM_ORDNER_ANTEIL = 0.8          # so viele der Fotos/Videos mit Datum müssen zum Ordnernamen passen
_JAHR = re.compile(r"(?:19|20)\d\d")
_ZWEI = re.compile(r"\d\d")


def _datumsteile_gueltig(teile):
    """(JJJJ[, MM[, TT]]) als Ordnernamen?"""
    return (1 <= len(teile) <= 3 and bool(_JAHR.fullmatch(teile[0])) and all(_ZWEI.fullmatch(t) for t in teile[1:])
            and (len(teile) < 2 or 1 <= int(teile[1]) <= 12) and (len(teile) < 3 or 1 <= int(teile[2]) <= 31))


def wurzel_datum(wurzel):
    """Schritt 398 (Nutzertest 16.12.2026: Bilderordner „…\\2026\\12“ - der Plan legte „2026\\12\\2026\\12“ an): Ist der
    Bilderordner selbst ein Datumsordner, seine Teile - ("2026", "12") -, sonst ()."""
    teile = tuple(os.path.abspath(wurzel).split(os.sep))
    return next((teile[-n:] for n in (3, 2, 1) if len(teile) > n and _datumsteile_gueltig(teile[-n:])), ())


def teil_in_wurzel(teil, vor):
    """Schritt 398: Zielordner „2026\\12\\16“ relativ zu einem Bilderordner, der selbst schon `vor` ("2026", "12") ist:
    „16“; "" = der Bilderordner selbst. None, wenn das Ziel nicht darin liegt."""
    teile = tuple(teil.split(os.sep))
    return os.sep.join(teile[len(vor):]) if teile[:len(vor)] == tuple(vor) else None


LETZTE_DATUM_ORDNER = []           # Datumsordner, die stehen bleiben (Name passt nicht) - für die Ausgabe
ORDNER_ANGABEN = "_Fotiqueta_Ordner.json"   # Schritt 269: muss zu ft_ordnerangaben.ORDNER_ANGABEN_DATEI passen


def datum_ordner(wurzel):
    """Schritt 264: Datumsordner unter wurzel nach dem NAMEN - {abs. Pfad: (JJJJ, MM|None, TT|None)}. Der Unterordner
    „Videos“ eines Datumsordners trägt dessen Datum. „08“ direkt im Bilderordner, „2026\\Urlaub“, „2016-06-18 …“ sind
    eigene Ordner (samt allem darunter). Ob die Fotos zum Namen passen, prüft plane_einsortieren.
    Schritt 398: ist der Bilderordner selbst „2026“ oder „2026\\12“, zählen darin auch „12“ bzw. „16“."""
    erg = {}

    def unter(pfad):
        # Schritt 269 (Code-Prüfung): keine Verknüpfungen/Junctions - ein „2026“, der auf einen anderen Ort zeigt,
        # hätte Fotos von dort in den Bilderordner gezogen (und leer gewordene Ordner dort entfernt)
        try:
            return sorted(n for n in os.listdir(pfad) if os.path.isdir(os.path.join(pfad, n))
                          and not os.path.islink(os.path.join(pfad, n)) and not os.path.isjunction(os.path.join(pfad, n))
                          and not n.startswith(("$RECYCLE", "System Volume Information")))
        except OSError:
            return []

    def eintragen(pfad, datum):
        erg[pfad] = datum
        for n in unter(pfad):
            if n.lower() == VIDEO_ORDNER.lower():
                erg[os.path.join(pfad, n)] = datum

    def ebene(pfad, teile):
        for n in unter(pfad):
            if _datumsteile_gueltig(teile + (n,)):
                eintragen(os.path.join(pfad, n), (teile + (n, None, None))[:3])
                ebene(os.path.join(pfad, n), teile + (n,))
    vor = wurzel_datum(wurzel)
    if vor:
        eintragen(wurzel, (vor + (None, None))[:3])
        del erg[wurzel]                                     # nur die Ordner DARUNTER
        ebene(wurzel, vor)
    ebene(wurzel, ())
    return erg


def ist_datum_pfad(ordner, wurzel):
    """Schritt 264: liegt `ordner` (nach dem Namen) in der Datumsstruktur - JJJJ[\\MM[\\TT]][\\Videos]? Nur solche leer
    gewordenen Ordner entfernt „Ordnerstruktur bauen“ - nie einen Ordner mit eigenem Namen."""
    try:
        teile = os.path.relpath(os.path.abspath(ordner), os.path.abspath(wurzel)).split(os.sep)
    except ValueError:
        return False
    if teile and teile[-1].lower() == VIDEO_ORDNER.lower():
        teile = teile[:-1]
    vor = wurzel_datum(wurzel)                              # Schritt 398: „12“ im Bilderordner „2026“
    return _datumsteile_gueltig(teile) or bool(vor and teile and _datumsteile_gueltig(list(vor) + teile))


def _passt(datum, soll):
    """„JJJJ:MM:TT …“ passt zum Datumsordner (JJJJ, MM|None, TT|None)?"""
    return (datum[:4] == soll[0] and (soll[1] is None or datum[5:7] == soll[1])
            and (soll[2] is None or datum[8:10] == soll[2]))


def _medien(ordner):
    try:
        return sorted(d for d in os.listdir(ordner) if os.path.isfile(os.path.join(ordner, d))
                      and os.path.splitext(d)[1].lower() in BILD_VIDEO and not SYNC_KONFLIKT.search(d))
    except OSError:
        return []


def plane_einsortieren(wurzel):
    wurzel = os.path.abspath(wurzel)
    if EINSORTIEREN_VIDEOS and EINSORTIEREN_VIDEO_ZIEL and video_ziel_fehler(wurzel, EINSORTIEREN_VIDEO_ZIEL):
        raise ValueError(_db_text("video_ziel_fehler", video_ziel_fehler(wurzel, EINSORTIEREN_VIDEO_ZIEL),
                                  ziel=EINSORTIEREN_VIDEO_ZIEL, ordner=wurzel))           # Schritt 378
    del LETZTE_UEBRIG[:]
    del LETZTE_DATUM_ORDNER[:]
    vor = wurzel_datum(wurzel)                              # Schritt 398: Bilderordner ist selbst „2026\\12“
    ordner_datum = {wurzel: (vor + (None, None))[:3] if vor else None}
    ordner_datum.update(datum_ordner(wurzel))
    je_ordner = {o: _medien(o) for o in ordner_datum}
    infos = lies_aufnahmedaten([os.path.join(o, d) for o, ds in je_ordner.items() for d in ds])

    def datum_von(o, d):
        return (infos.get(os.path.normcase(os.path.join(o, d))) or {}).get("datum")

    # Schritt 264: je Datumsordner zählen, wie viele Fotos/Videos mit Datum (in ihm und seinen Datums-Unterordnern)
    # zu seinem Namen passen
    # Schritt 269 (Code-Prüfung): jede Datei zählt nur bei ihrem Ordner und dessen Datums-Elternordnern (vorher jeder
    # Ordner gegen jeden - bei Tausenden Tagesordnern spürbar langsam)
    zaehler = {o: [0, 0] for o, soll in ordner_datum.items() if soll is not None and o != wurzel}
    for o2, soll2 in ordner_datum.items():
        if soll2 is None or o2 == wurzel:
            continue
        for d in je_ordner[o2]:
            dat = datum_von(o2, d)
            if not dat:
                continue
            o = o2
            while o in zaehler:
                zaehler[o][0] += 1
                zaehler[o][1] += _passt(dat, ordner_datum[o])
                o = os.path.dirname(o)
    zaehler = {o: tuple(v) for o, v in zaehler.items()}

    # Schritt 269 (Code-Prüfung): ein Datumsordner mit „Feste Tags & Ort“ (_Fotiqueta_Ordner.json) bleibt stehen -
    # seine Fotos verlören beim Umordnen die Angaben, die nur für diesen Ordner gelten
    angaben = {o for o, soll in ordner_datum.items() if soll is not None and o != wurzel and os.path.isfile(os.path.join(o, ORDNER_ANGABEN))}

    def stimmig(o):
        if o in angaben:
            return False
        mit, passend = zaehler[o]
        return mit > 0 and passend >= DATUM_ORDNER_ANTEIL * mit

    def gueltig(o):                                     # der Ordner UND alle Datumsordner über ihm passen
        while o != wurzel:
            if not stimmig(o):
                return False
            o = os.path.dirname(o)
        return True
    for o in sorted(zaehler, key=os.path.normcase):
        # nur den obersten nicht passenden Ordner nennen (seine Unterordner bleiben ohnehin stehen)
        if (zaehler[o][0] or o in angaben) and not stimmig(o) and gueltig(os.path.dirname(o)) \
                and (os.path.basename(o).lower() != VIDEO_ORDNER.lower() or o in angaben):
            LETZTE_DATUM_ORDNER.append({"Ordner": os.path.relpath(o, wurzel), "passend": zaehler[o][1],
                                        "gesamt": zaehler[o][0]})
            if o in angaben:
                LETZTE_DATUM_ORDNER[-1]["angaben"] = True

    zeilen, belegt_ziel, geplant = [], {}, {}
    # Schritt 382 (Nutzer 15.12.2026): am Ziel schon vorhandene Dateien (Name klein -> echter Name). Liegt dort dieselbe
    # Datei Byte für Byte, wird nicht verschoben (vorher: zweite Fassung „_1“ daneben - 132 Doppel in einem Ordner)
    vorhanden, duplikate = {}, set()
    for o in sorted(ordner_datum, key=lambda x: (x != wurzel, os.path.normcase(x))):
        soll = ordner_datum[o]
        if soll is not None and not gueltig(o):
            continue                                       # wie ein Ordner mit eigenem Namen: bleibt unverändert
        dateien = je_ordner[o]
        live = live_videos(o, dateien)                     # Umbau-Schritt 4: Live-Fotos nicht trennen
        # Fotos vor Videos: der Zielname des Fotos steht fest, bevor sein Video an der Reihe ist
        dateien = sorted(dateien, key=lambda d: (os.path.splitext(d)[1].lower() in VIDEO, d.lower()))
        for d in dateien:
            basis, ext = os.path.splitext(d)
            ist_live = d.lower() in live
            video = ext.lower() in VIDEO and not ist_live
            if video and not EINSORTIEREN_VIDEOS:
                continue                                   # Auswahl „Videos: nicht anfassen“
            # Video eines Live-Fotos: kommt mit seinem Foto in denselben Ordner (nicht nach „Videos“)
            datum = datum_von(o, live[d.lower()]) if ist_live else datum_von(o, d)
            if not datum:
                if soll is not None and o != wurzel:
                    continue                               # liegt schon in einem Datumsordner - bleibt still liegen
                if not ist_live:
                    _uebrig(o, d, "kein Aufnahmedatum", "ohne_datum")
                else:
                    _uebrig(o, d, "Live-Foto (Foto ohne Aufnahmedatum – bleibt beim Foto)", "live")
                continue
            if soll is not None and not _passt(datum, soll):
                if not ist_live:                           # das Video folgt seinem Foto, auch beim Liegenbleiben
                    _uebrig(o, d, f"Aufnahmedatum passt nicht zum Ordner ({datum[:10].replace(':', '-')})",
                            "datum_ordner")
                continue
            teil = teil_datum = einsortier_teil(datum)
            extern = video and bool(EINSORTIEREN_VIDEO_ZIEL)
            if extern:
                # Schritt 378: in den eigenen Video-Ordner nach JJJJ\MM (ohne Zwischenordner „Videos“)
                ziel_ordner = os.path.join(os.path.abspath(EINSORTIEREN_VIDEO_ZIEL), teil)
            elif video:
                # Struktur des Nutzers (26.11.2026): JJJJ\MM\Videos - das Video bleibt bei den Fotos seines Monats
                # (Schritt 260: bzw. seines Jahres/Tages)
                teil = os.path.join(teil, VIDEO_ORDNER)
            if not extern:
                if vor:                                    # Schritt 398: „2026\\12“ nicht noch einmal darin anlegen
                    if len(teil_datum.split(os.sep)) < len(vor):
                        geplant[(o, d.lower())] = basis    # gröberer Aufbau als der Bilderordner: bleibt
                        continue
                    teil = teil_in_wurzel(teil, vor)
                    if teil is None:
                        geplant[(o, d.lower())] = basis    # „2023\\05“ im Bilderordner „2026\\12“: bleibt
                        continue
                ziel_ordner = os.path.join(wurzel, teil) if teil else wurzel
            if os.path.normcase(ziel_ordner) == os.path.normcase(o):
                geplant[(o, d.lower())] = basis            # liegt schon richtig
                continue
            if ziel_ordner not in belegt_ziel:
                vorhanden[ziel_ordner] = ({x.lower(): x for x in os.listdir(ziel_ordner)}
                                          if os.path.isdir(ziel_ordner) else {})
                belegt_ziel[ziel_ordner] = set(vorhanden[ziel_ordner])
            # Live-Foto: das Video bekommt denselben Namen wie sein Foto am Ziel (auch wenn das Foto „_1“ bekam)
            stamm = geplant.get((o, live[d.lower()].lower()), basis) if ist_live else basis
            gleichnamig = vorhanden[ziel_ordner].get((stamm + ext).lower())
            foto_doppelt = ist_live and (o, live[d.lower()].lower()) in duplikate
            if gleichnamig and gleich(os.path.join(o, d), os.path.join(ziel_ordner, gleichnamig)):
                # Schritt 382: dieselbe Datei liegt schon dort - nicht verschieben, zum Nacharbeiten melden
                ort = os.path.join(ziel_ordner, gleichnamig)
                duplikate.add((o, d.lower()))
                geplant[(o, d.lower())] = basis
                _uebrig(o, d, f"Duplikat: identisch mit {ort if extern else os.path.relpath(ort, wurzel)}", "duplikat")
                continue
            if foto_doppelt:
                # Foto ist ein Duplikat und bleibt liegen, sein Video ist es nicht: Video bleibt beim Foto
                _uebrig(o, d, "Live-Foto (Foto ist ein Duplikat – Video bleibt beim Foto)", "live")
                continue
            ziel = naechster_name(stamm, ext, belegt_ziel[ziel_ordner])
            belegt_ziel[ziel_ordner].add(ziel.lower())
            geplant[(o, d.lower())] = os.path.splitext(ziel)[0]
            rel_alt = os.path.relpath(os.path.join(o, d), wurzel)
            nach = ziel_ordner if extern else (teil or os.path.join(*vor))              # Schritt 378: voller Pfad im eigenen Video-Ordner
            grund = ((f"einsortiert nach {nach}" if soll is None or o == wurzel
                      else f"umgeordnet von {os.path.relpath(o, wurzel)} nach {nach}")
                     + ("; Live-Foto (Video bleibt beim Foto)" if ist_live else "")
                     + (f"; '{d}' existiert dort -> {ziel}" if ziel != d and stamm == basis else ""))
            zeilen.append({"Ordner": wurzel, "Alt": rel_alt,
                           "Neu": os.path.join(ziel_ordner, ziel) if extern else os.path.join(teil, ziel),
                           "Grund": grund, "Duplikat": ""})
    return zeilen


def einsortier_stand(wurzel, max_ordner=5):
    """Schritt 263: warum der Struktur-Plan leer ist - Anzahl loser Fotos/Videos direkt im Bilderordner, solcher in
    Ordnern mit eigenem Namen (bleiben immer unverändert, samt den ersten dieser Ordner) und - Schritt 264 - in
    Datumsordnern (liegen schon passend oder Name/Datum passen nicht). Nur lesend."""
    wurzel = os.path.abspath(wurzel)
    datum = {os.path.normcase(p) for p in datum_ordner(wurzel)}
    lose, unter, in_datum, ordner = 0, 0, 0, []
    for pfad, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = sorted(u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))
                               and not ft_zahlen.ist_verknuepfung(os.path.join(pfad, u)))     # Schritt 504
        n = sum(1 for d in dateien if os.path.splitext(d)[1].lower() in BILD_VIDEO and not SYNC_KONFLIKT.search(d))
        if os.path.normcase(pfad) == os.path.normcase(wurzel):
            lose = n
        elif os.path.normcase(pfad) in datum:
            in_datum += n
        elif n:
            unter += n
            erster = os.path.relpath(pfad, wurzel)
            # Ordner mit eigenem Namen: der oberste, der kein Datumsordner ist (z. B. „2026\Urlaub“)
            teile = erster.split(os.sep)
            for i in range(1, len(teile) + 1):
                if os.path.normcase(os.path.join(wurzel, *teile[:i])) not in datum:
                    erster = os.path.join(*teile[:i])
                    break
            if erster not in ordner:
                ordner.append(erster)
    erg = {"lose": lose, "unterordner": unter, "datumsordner": in_datum,
           "ordner": ", ".join(ordner[:max_ordner]) + (" …" if len(ordner) > max_ordner else "")}
    vor = wurzel_datum(wurzel)
    if vor:
        erg["wurzel_datum"] = os.path.join(*vor)            # Schritt 398
    return erg


def leere_ordner_plan_datei(wurzel):
    return os.path.join(ablage(wurzel), LEERE_ORDNER_PLAN)


def plane_leere_ordner(wurzel, zeilen):
    """Schritt 466: Ordner unter wurzel (nie wurzel selbst), die nach dem Struktur-Plan `zeilen` leer sind - schon jetzt
    leer oder durch den Plan geleert. Leer = keine Datei außer NUR_CACHE (bzw. nur Dateien, die der Plan wegverschiebt)
    und nur leere Unterordner. Ordner, in die der Plan etwas legt, versteckte Ordner („.“), Papierkorb und
    Verknüpfungen bleiben, ebenso jeder Ordner, der so einen enthält. Rückgabe: Pfade relativ zu wurzel, tiefste zuerst."""
    wurzel = os.path.abspath(wurzel)
    nc = os.path.normcase
    weg = {nc(os.path.abspath(os.path.join(z["Ordner"], z["Alt"]))) for z in zeilen}
    ziele = set()
    for z in zeilen:
        if ist_extern(z):
            continue
        o = os.path.dirname(os.path.abspath(os.path.join(z["Ordner"], z["Neu"])))
        while nc(o).startswith(nc(wurzel)) and nc(o) != nc(wurzel):
            ziele.add(nc(o))
            o = os.path.dirname(o)
    for o in (EINSORTIEREN_VIDEO_ZIEL, VIDEO_ZIEL):     # eigener Video-Ordner bleibt immer (liegt eigentlich außerhalb)
        if not o:
            continue
        o = os.path.abspath(o)
        while nc(o).startswith(nc(wurzel)) and nc(o) != nc(wurzel):
            ziele.add(nc(o))
            o = os.path.dirname(o)
    gesehen = []
    for ordner, unter, dateien in os.walk(wurzel):
        behalten = [u for u in unter if not u.startswith(("$RECYCLE", "System Volume Information", "."))
                    and not os.path.islink(os.path.join(ordner, u))
                    and not (hasattr(os.path, "isjunction") and os.path.isjunction(os.path.join(ordner, u)))]
        gesperrt = len(behalten) != len(unter)          # ausgelassener Unterordner zählt als Inhalt
        unter[:] = sorted(behalten)
        gesehen.append((ordner, list(unter), dateien, gesperrt))
    leer = set()
    for ordner, unter, dateien, gesperrt in reversed(gesehen):      # Unterordner vor ihren Eltern
        if nc(ordner) == nc(wurzel) or gesperrt or nc(ordner) in ziele:
            continue
        if any(d.lower() not in NUR_CACHE and nc(os.path.join(ordner, d)) not in weg for d in dateien):
            continue
        if all(nc(os.path.join(ordner, u)) in leer for u in unter):
            leer.add(nc(ordner))
    erg = [os.path.relpath(o, nc(wurzel)) for o in leer]
    # zurück zur echten Schreibweise (normcase macht unter Windows klein)
    echt = {nc(os.path.relpath(o, wurzel)): os.path.relpath(o, wurzel) for o, *_ in gesehen}
    return sorted((echt.get(r, r) for r in erg), key=lambda r: (-r.count(os.sep), r.lower()))


def lies_leere_ordner_plan(wurzel):
    """Schritt 466: geplante leere Ordner (relativ) - [] ohne Plan."""
    p = leere_ordner_plan_datei(wurzel)
    try:
        return [z["Ordner"] for z in lies(p) if z.get("Ordner")] if os.path.isfile(p) else []
    except (OSError, ValueError, KeyError):
        return []


def _verwerfe_leere_ordner_plan(wurzel):
    try:
        os.remove(leere_ordner_plan_datei(wurzel))
    except FileNotFoundError:
        pass
    except OSError:              # Code-Prüfung 468: z. B. in einer Tabellenkalkulation offen - Inhalt leeren
        try:
            schreibe(leere_ordner_plan_datei(wurzel), [], LEERE_ORDNER_FELDER)
        except OSError:
            pass


def _nur_cache(pfad):
    """Schritt 466: Inhalt eines Ordners - None, wenn es ihn nicht (mehr) gibt; sonst (nur Cache-Dateien?, Liste)."""
    try:
        inhalt = os.listdir(pfad)
    except FileNotFoundError:
        return None
    except OSError:                          # Code-Prüfung 468: gesperrt/kein Ordner mehr -> „nicht gelöscht“
        return False, []
    return all(n.lower() in NUR_CACHE and os.path.isfile(os.path.join(pfad, n)) for n in inhalt), inhalt


def loesche_leere_ordner(wurzel, liste, protokoll=None):
    """Schritt 466: die geplanten Ordner löschen (tiefste zuerst) - nur, wenn sie noch leer sind (nur Cache-Dateien);
    die Cache-Dateien kommen mit weg. Schreibgeschützte Ordner (OneDrive, Schritt 264) werden freigegeben.
    Rückgabe (gelöscht, nicht_geloescht) als volle Pfade; Ordner, die es nicht mehr gibt, zählen zu keinem."""
    wurzel = os.path.abspath(wurzel)
    geloescht, nicht = [], []
    for rel in sorted(liste, key=lambda r: (-os.path.normpath(r).count(os.sep), r.lower())):
        p = os.path.normpath(os.path.join(wurzel, rel))
        if os.path.normcase(p) == os.path.normcase(wurzel) or not _unter(p, wurzel):
            continue
        stand = _nur_cache(p)
        if stand is None:
            continue
        if not stand[0]:
            nicht.append(p)
            continue
        try:
            for n in stand[1]:
                q = os.path.join(p, n)
                try:
                    os.remove(q)
                except PermissionError:
                    os.chmod(q, stat.S_IWRITE)
                    os.remove(q)
            try:
                os.rmdir(p)
            except PermissionError:
                os.chmod(p, stat.S_IWRITE)
                os.rmdir(p)
            geloescht.append(p)
            if protokoll:                # 2. Code-Prüfung 468: sofort ins Protokoll (wie die Dateien, log_zeile)
                try:
                    log_zeile(protokoll, {"Ordner": p}, LEERE_ORDNER_FELDER)
                except OSError:
                    pass                 # wird am Ende aus „geloescht“ neu geschrieben
        except OSError:
            nicht.append(p)
    return geloescht, nicht


def leere_ordner_log(log):
    """Schritt 466: Liste der gelöschten leeren Ordner neben dem Rückgängig-Protokoll (gleiche Zeit)."""
    return os.path.join(os.path.dirname(log), os.path.basename(log).replace("Rueckgaengig_", "Leere_Ordner_", 1))


def _leere_ordner_zurueck(log):
    """Schritt 466: beim Zurücknehmen die gelöschten leeren Ordner wieder anlegen (ohne Cache-Dateien, die legt Windows
    bei Bedarf neu an). Die Liste wird danach als „…_zurueckgenommen“ abgelegt."""
    p = leere_ordner_log(log)
    if not os.path.isfile(p):
        return
    try:
        ordner = [z["Ordner"] for z in lies(p) if z.get("Ordner")]
    except (OSError, ValueError, KeyError):
        return
    n = 0
    for o in reversed(ordner):          # Liste steht tiefste zuerst - übergeordnete zuerst anlegen, damit jeder zählt
        try:
            if not os.path.isdir(o):
                os.mkdir(o) if os.path.isdir(os.path.dirname(o)) else os.makedirs(o, exist_ok=True)
                n += 1
        except OSError as e:
            ft_ausgabe.zeile(_db_text("leere_ordner", "nicht_angelegt", ordner=o, fehler=e), stufe="warnung")
    try:
        os.replace(p, p[:-4] + "_zurueckgenommen.csv")
    except OSError:
        pass
    if n:
        print(_db_text("leere_ordner", "zurueck", anzahl=n))


# ---------- Schritt 468: Assistent „Ordner bereinigen“ (Nutzer 19.12.2026: „ein ‚Prozess starten‘ … eine Art
# Checkliste … am Ende ‚Rückgängig‘ und ‚Berichte löschen‘“) - Stand eines Durchgangs je Bilderordner
ASSISTENT_DATEI = "Assistent.json"
ASSISTENT_SCHRITTE = ("duplikate", "namen", "struktur", "uebrig", "ende")


def assistent_datei(wurzel):
    return os.path.join(ablage(wurzel), ASSISTENT_DATEI)


def assistent_lies(wurzel):
    """Stand des Durchgangs: {"schritt": …, "erledigt": {schritt: {…}}, "logs": [Rückgängig-Protokolle des
    Durchgangs], "optionen": {…}}. Ohne Datei (oder unlesbar): Anfang. Legt keinen Protokollordner an."""
    stand = {"schritt": ASSISTENT_SCHRITTE[0], "erledigt": {}, "logs": [], "optionen": {}}
    try:
        pfad = os.path.join(ablage(wurzel, anlegen=False), ASSISTENT_DATEI)
        with open(pfad, encoding="utf-8") as f:
            daten = json.load(f)
    except (OSError, ValueError, TypeError):
        return stand
    if isinstance(daten, dict):
        if daten.get("schritt") in ASSISTENT_SCHRITTE:
            stand["schritt"] = daten["schritt"]
        for k in ("erledigt", "optionen"):
            if isinstance(daten.get(k), dict):
                stand[k] = {s: w for s, w in daten[k].items() if isinstance(s, str)
                            and (k == "optionen" or isinstance(w, dict))}
        for e in stand["erledigt"].values():         # Code-Prüfung 468: nur Dateinamen als Protokoll
            if not isinstance(e.get("log"), str) or os.path.basename(e["log"]) != e["log"]:
                e.pop("log", None)
        if isinstance(daten.get("logs"), list):
            stand["logs"] = [n for n in daten["logs"] if isinstance(n, str) and os.path.basename(n) == n]
    return stand


def assistent_schreibe(wurzel, stand):
    """Speichert den Stand (erst in eine Hilfsdatei, dann ersetzen - nie halb geschrieben)."""
    pfad = assistent_datei(wurzel)
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        json.dump(stand, f, ensure_ascii=False, indent=1)
    ft_zahlen.ersetze_sicher(tmp, pfad)


def optionen_datei():
    return os.path.join(PROTOKOLL_WURZEL, "Optionen.json")


def optionen_lies():
    """Schritt 544 (Nutzer 30.12.2026: „Es sollte die gewählte Einstellung IMMER beibehalten werden“): die Optionen von „Ordner
    bereinigen“ gelten für alle Bilderordner. Beim ersten Mal aus den bisherigen Ständen je Ordner: der neueste mit einem selbst
    gewählten Video-Ordner, sonst der neueste. Schritt 554: steht der neueste auf „nicht anfassen“, gilt er - das ist selbst gewählt."""
    try:
        with open(optionen_datei(), encoding="utf-8") as f:
            o = json.load(f)
        if isinstance(o, dict):
            return o
    except (OSError, ValueError):
        pass
    alte = []
    try:
        for name in os.listdir(PROTOKOLL_WURZEL):
            pfad = os.path.join(PROTOKOLL_WURZEL, name, ASSISTENT_DATEI)
            try:
                with open(pfad, encoding="utf-8") as f:
                    o = json.load(f).get("optionen")
                if isinstance(o, dict) and o:
                    alte.append((o.get("videos") == "eigener" and bool(o.get("video_ziel")), os.path.getmtime(pfad), o))
            except (OSError, ValueError, AttributeError):
                pass
    except OSError:
        pass
    if not alte:
        return {}
    neuester = max(alte, key=lambda a: a[1])[2]
    return neuester if neuester.get("videos") == "nicht" else max(alte, key=lambda a: a[:2])[2]


def optionen_schreibe(optionen):
    os.makedirs(PROTOKOLL_WURZEL, exist_ok=True)
    tmp = optionen_datei() + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        json.dump(optionen, f, ensure_ascii=False, indent=1)
    ft_zahlen.ersetze_sicher(tmp, optionen_datei())


def assistent_neu(wurzel):
    """„Neu beginnen“: Stand verwerfen (Protokolle und Rückgängig-Listen bleiben)."""
    try:
        os.remove(os.path.join(ablage(wurzel, anlegen=False), ASSISTENT_DATEI))
    except OSError:
        pass


def assistent_naechster(schritt):
    i = ASSISTENT_SCHRITTE.index(schritt) if schritt in ASSISTENT_SCHRITTE else 0
    return ASSISTENT_SCHRITTE[min(i + 1, len(ASSISTENT_SCHRITTE) - 1)]


def assistent_ergebnis(wurzel, vorher_log):
    """Was ein Lauf von „Plan ausführen“/„Ordnerstruktur bauen“ geändert hat: (Name des neuen Rückgängig-Protokolls
    oder None, Anzahl Dateien, Anzahl gelöschter leerer Ordner)."""
    log = letztes_log(wurzel)
    if not log or (vorher_log and os.path.normcase(log) == os.path.normcase(vorher_log)):
        return None, 0, 0
    try:
        dateien = len(lies(log))
    except (OSError, ValueError):
        dateien = 0
    leer = 0
    if os.path.isfile(leere_ordner_log(log)):
        try:
            leer = len(lies(leere_ordner_log(log)))
        except (OSError, ValueError):
            leer = 0
    return os.path.basename(log), dateien, leer


def assistent_erledigt(wurzel, schritt, angaben, log=None, weiter=True):
    """Hält fest, dass ein Schritt erledigt (oder übersprungen) ist, merkt das Rückgängig-Protokoll und geht weiter."""
    stand = assistent_lies(wurzel)
    stand["erledigt"][schritt] = dict(angaben, **({"log": log} if log else {}))
    if log and log not in stand["logs"]:
        stand["logs"].append(log)
    if weiter:
        stand["schritt"] = assistent_naechster(schritt)
    assistent_schreibe(wurzel, stand)
    return stand


def assistent_abgleichen(wurzel):
    """Nach „Letzte Änderung rückgängig“ (oder Rückgängig außerhalb des Assistenten): Läufe, deren Protokoll schon
    zurückgenommen ist, aus dem Stand nehmen - der zugehörige Schritt gilt dann wieder als offen."""
    try:
        ab = ablage(wurzel, anlegen=False)
        if not os.path.isfile(os.path.join(ab, ASSISTENT_DATEI)):
            return
    except OSError:
        return
    stand = assistent_lies(wurzel)
    da = {n for n in stand["logs"] if os.path.isfile(os.path.join(ab, n))}
    weg = [s for s, e in stand["erledigt"].items() if e.get("log") and e["log"] not in da]
    if not weg and len(da) == len(stand["logs"]):
        return
    for s in weg:
        stand["erledigt"].pop(s, None)
    stand["logs"] = [n for n in stand["logs"] if n in da]
    if weg:
        stand["schritt"] = min(weg, key=ASSISTENT_SCHRITTE.index)
    assistent_schreibe(wurzel, stand)


def assistent_offene_laeufe(wurzel):
    """2. Code-Prüfung 468: alle noch nicht zurückgenommenen Läufe seit dem ersten Lauf dieses Durchgangs, neuester
    zuletzt - auch Umbenennungen im Fenster „Nacharbeiten“ (Schritt 4 schreibt eigene Rückgängig-Protokolle). Die
    Protokollnamen tragen Datum und Uhrzeit, sortiert ist also zeitlich."""
    stand = assistent_lies(wurzel)
    if not stand["logs"]:
        return []
    beginn = min(stand["logs"])
    try:
        ab = ablage(wurzel, anlegen=False)
        namen = os.listdir(ab)
    except OSError:
        return []
    return sorted(f for f in namen if f.startswith("Rueckgaengig_") and f.endswith(".csv") and f >= beginn
                  and "_zurueckgenommen" not in f and not f.endswith("_laufend.csv"))


def assistent_alles_zurueck(wurzel):
    """„Alles rückgängig“: nimmt die Läufe DIESES Durchgangs zurück, neuester zuerst - alle seit seinem ersten Lauf
    (auch Umbenennungen in „Nacharbeiten“), jeweils über zurueck() = „Letzte Änderung rückgängig“. Holt ein Rückgängig
    nicht alles zurück (Datei fehlt/belegt), hört es auf (sonst endlos). Der Stand wird in jedem Fall gespeichert;
    danach steht der Assistent wieder bei „Dateinamen bereinigen“ bzw. beim ersten noch offenen Schritt."""
    stand = assistent_lies(wurzel)
    fertig = False
    try:
        while True:
            offen = assistent_offene_laeufe(wurzel)
            if not offen:
                fertig = True
                break
            name = offen[-1]
            log = letztes_log(wurzel)
            if not log or os.path.basename(log) != name:        # sollte nicht vorkommen (letztes_log = neuestes)
                break
            zurueck(wurzel)
            nachher = letztes_log(wurzel)
            if nachher and os.path.basename(nachher) == name:
                ft_ausgabe.zeile(_db_text("assistent", "nicht_ganz", name=name), stufe="warnung")
                break
    finally:
        ab = ablage(wurzel)
        stand["logs"] = [n for n in stand["logs"] if os.path.isfile(os.path.join(ab, n))]
        weg = [s for s, e in stand["erledigt"].items() if e.get("log") and not os.path.isfile(os.path.join(ab, e["log"]))]
        for s in weg:
            stand["erledigt"].pop(s, None)
        if fertig:
            for s in ("namen", "struktur", "uebrig"):
                stand["erledigt"].pop(s, None)
            stand["schritt"] = "namen"
        elif weg:
            stand["schritt"] = min(weg, key=ASSISTENT_SCHRITTE.index)
        assistent_schreibe(wurzel, stand)
    if fertig:
        print(_db_text("assistent", "alles_zurueck"))
    return fertig


LETZTE_EINSORTIER_STAND = None     # Schritt 269: (Ordner, einsortier_stand) des letzten leeren Plans


def erstelle_einsortier_plan(wurzel):
    global LETZTE_EINSORTIER_STAND
    LETZTE_EINSORTIER_STAND = None
    protokolle_nachholen(wurzel)                   # Schritt 515: was ein abgebrochener Lauf schuldig blieb
    zeilen = plane_einsortieren(wurzel)
    if not zeilen:
        # Schritt 269 (Code-Prüfung): den Grund für den leeren Plan hier im Hintergrund ermitteln, nicht in der Oberfläche
        try:
            LETZTE_EINSORTIER_STAND = (os.path.abspath(wurzel), einsortier_stand(wurzel))
        except OSError:
            pass
    schreibe(plan_datei(wurzel), zeilen, ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    leere = plane_leere_ordner(wurzel, zeilen) if LEERE_ORDNER_LOESCHEN else []        # Schritt 466
    schreibe(leere_ordner_plan_datei(wurzel), [{"Ordner": r} for r in leere], LEERE_ORDNER_FELDER)
    print(_db_text("ordner", ordner=wurzel))
    videos = sum(1 for z in zeilen if os.path.basename(os.path.dirname(z["Neu"])).lower() == VIDEO_ORDNER.lower())
    extern = sum(1 for z in zeilen if ist_extern(z))                         # Schritt 378: eigener Video-Ordner
    umgeordnet = sum(1 for z in zeilen if os.sep in z["Alt"])                  # Schritt 264: aus Datumsordnern
    print(_db_text("einsortieren", anzahl=len(zeilen), aufbau=aufbau_text())
          + (_db_text("einsortieren_umgeordnet", anzahl=umgeordnet) if umgeordnet else "")
          + (_db_text("einsortieren_videos", anzahl=videos, ordner=VIDEO_ORDNER, aufbau=aufbau_text()) if videos else "")
          + (_db_text("einsortieren_videos_extern", anzahl=extern, ziel=EINSORTIEREN_VIDEO_ZIEL, aufbau=aufbau_text())
             if extern else ""))
    from collections import Counter
    for teil, n in sorted(Counter(os.path.dirname(z["Neu"]) for z in zeilen).items())[:24]:
        print(f"    {teil or os.path.join(*wurzel_datum(wurzel))}: {Z(n)}")
    doppelt = sum(1 for z in LETZTE_UEBRIG if z.get("Art") == "duplikat")      # Schritt 382
    if doppelt:
        ft_ausgabe.zeile(_db_text("einsortieren_duplikate", anzahl=doppelt), stufe="warnung")
    zeige_uebrig(wurzel, "einsortiert")
    for d in LETZTE_DATUM_ORDNER:                                             # Schritt 264
        if d.get("angaben"):                                                  # Schritt 269
            ft_ausgabe.zeile(_db_text("datum_ordner_angaben", ordner=d["Ordner"]), stufe="warnung")
            continue
        ft_ausgabe.zeile(_db_text("datum_ordner_bleibt", ordner=d["Ordner"], passend=Z(d["passend"]),
                                  anzahl=d["gesamt"]), stufe="warnung")
    print(_db_text("eigene_ordner"))
    if leere:                                                                 # Schritt 466
        oben = [r for r in leere if os.path.dirname(r) not in leere]
        ft_ausgabe.zeile(_db_text("leere_ordner", "plan", anzahl=len(leere)), stufe="info")
        for r in sorted(oben, key=str.lower)[:20]:
            print(f"    {r}")
        if len(oben) > 20:
            print(_db_text("leere_ordner", "weitere", anzahl=len(oben) - 20, pfad=leere_ordner_plan_datei(wurzel)))
    print(_db_text("plan", pfad=plan_datei(wurzel)))
    return zeilen


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    argumente = sys.argv[1:]
    befehl = argumente[0].lower() if argumente and argumente[0].lower() in ("plan", "los", "zurueck") else "interaktiv"
    ordner = argumente[1] if befehl != "interaktiv" and len(argumente) > 1 else (argumente[0] if argumente else "")
    ordner = ordner.strip().strip('"')
    if not ordner or not os.path.isdir(ordner):
        print(_db_text("kommandozeile", "ordner_fehlt"))
        print('  python dateinamen_bereinigen.py plan "D:\\Fotos"')
        sys.exit(1)
    ordner = os.path.abspath(ordner)
    if befehl == "plan":
        erstelle_plan(ordner)
    elif befehl == "los":
        los(ordner)
    elif befehl == "zurueck":
        zurueck(ordner)
    else:
        if erstelle_plan(ordner):
            antwort = input(_db_text("kommandozeile", "frage"))
            antwort = antwort.replace("﻿", "").strip().lower()
            if antwort in [a.strip() for a in _db_text("kommandozeile", "ja").split(",")]:
                los(ordner)
            else:
                print(_db_text("kommandozeile", "abgebrochen"))
