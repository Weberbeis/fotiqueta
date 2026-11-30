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
     auch die von Nextcloud, Dropbox und Syncthing (Muster in sprachen\\Texte_de.json, Bereich „konfliktkopien“).
  7. Fotiqueta_KI_Tags.json (KI-Protokoll von Fotiqueta) wird auf die neuen Namen umgestellt, ebenso
     _Fotiqueta_Problemfotos.json (Fenster „Problemfotos“, Schritt 69)
     (vorher gesichert). "zurueck" stellt die Einträge nur für tatsächlich zurückbenannte Dateien wieder um;
     ist ein alter Name inzwischen belegt, bleiben Datei und Eintrag beim neuen Namen (späterer Versuch möglich).
  8. Optional (VIDEOS_VERSCHIEBEN, Schritt 102; seit Umbau-Schritt 4 neben den Fotos): Videos kommen in einen
     Unterordner "Videos" neben ihren Fotos ("Sub\\a.avi" -> "Sub\\Videos\\a.avi"); Videos von Live-Fotos (gleicher
     Name wie ein Foto daneben) bleiben beim Foto; "zurueck" holt sie zurück und entfernt leer gewordene
     Videos-Ordner.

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
import os, re, sys, csv, json, shutil, hashlib
from datetime import datetime
import ft_zahlen
import ft_sprache                      # Schritt 205: Texte und Muster aus sprachen\Texte_<kürzel>.json
Z = ft_zahlen.zahl          # Tausenderpunkt in der Ausgabe (Schritt 66) - kurzer Name für die vielen Meldungen

BILD_VIDEO = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".tif", ".tiff", ".bmp", ".dng",
              ".cr2", ".cr3", ".nef", ".arw", ".orf", ".rw2", ".raf",
              ".mp4", ".mov", ".avi", ".mkv", ".m4v", ".3gp", ".mts", ".m2ts", ".wmv", ".mpg", ".mpeg",
              ".vob", ".flv", ".webm", ".divx", ".mod", ".asf", ".ogv", ".ts"}   # Schritt 103: weitere Videoformate
# In einer EXE (PyInstaller) liegt __file__ in einem temporären Ordner - dann zählt der Ordner der EXE
HIER = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
PROTOKOLL_WURZEL = os.path.join(HIER, "Protokolle")   # die Fotiqueta-Oberfläche setzt hier ihren eigenen Ordner
PROTOKOLL = "Fotiqueta_KI_Tags.json"
# Schritt 205: Erkennungsmuster der Sync-Konfliktkopien stehen im Bereich „konfliktkopien“ der Sprachdateien
# sprachen\Texte_<kürzel>.json (ft_sprache) - die Muster sind in allen Sprachen gleich, gelesen wird die deutsche.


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
# Umbau-Schritt 4 (Prototyp, Schritt 3 „Ordnerstruktur bauen“): Videos beim Monat (JJJJ\MM\Videos) oder nicht anfassen;
# das Video eines Live-Fotos geht immer mit seinem Foto
EINSORTIEREN_VIDEOS = True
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


def lies_aufnahmedaten(pfade):
    """Schritt 141: Aufnahmedaten EINES ExifTool-Aufrufs für viele Dateien. Rückgabe {normcase(abs. Pfad): {"datum":
    "JJJJ:MM:TT hh:mm:ss" oder None, "serie": bool, "live": bool}}. Videos: QuickTime-Zeiten sind UTC -> Ortszeit."""
    if not pfade:
        return {}
    if DATUM_LESER:
        return DATUM_LESER(pfade)
    import ft_exiftool                                     # erst hier: das Skript bleibt sonst eigenständig
    ergebnis = {}
    for i in range(0, len(pfade), 500):
        teil = pfade[i:i + 500]
        r = ft_exiftool.run_exiftool(["-j", "-q", "-q", "-api", "QuickTimeUTC", "-DateTimeOriginal", "-CreateDate",
                                      "-BurstUUID", "-ContentIdentifier", "-LivePhotoVideoIndex"] + teil, timeout=600)
        try:
            daten = json.loads(r.stdout or "[]")
        except ValueError:
            daten = []
        for m in daten:
            datum = None
            for feld in ("DateTimeOriginal", "CreateDate"):
                treffer = _DATUM.match(str(m.get(feld) or ""))
                # Schritt 200 (externe Prüfung): auch Monat und Tag prüfen - Kameras mit falscher Uhr schreiben
                # „2020:00:00“, das ergab Ordner „2020\00“ bzw. Namen „IMG_20200000_…“
                if treffer and not treffer.group(1).startswith("0000") and 1 <= int(treffer.group(2)) <= 12 \
                        and 1 <= int(treffer.group(3)) <= 31:
                    datum = treffer.group(0)
                    break
            ergebnis[os.path.normcase(os.path.abspath(m.get("SourceFile", "")))] = {
                "datum": datum, "serie": bool(m.get("BurstUUID")),
                "live": bool(m.get("ContentIdentifier") or m.get("LivePhotoVideoIndex"))}
    return ergebnis


def datum_umbenennungen(wurzel):
    """Schritt 141: {normcase(pfad): neuer_basisname} für reine Kameranamen; Übergangene kommen mit Grund nach
    LETZTE_UEBRIG (kein Aufnahmedatum, Serienbild, Live-Foto, Konfliktkopie daneben)."""
    kandidaten, kopien = [], []
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))]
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
                  if f.startswith("Rueckgaengig_") and f.endswith(".csv") and "_zurueckgenommen" not in f)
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


def md5(pfad, block=1 << 20):
    h = hashlib.md5()
    with open(pfad, "rb") as f:
        for teil in iter(lambda: f.read(block), b""):
            h.update(teil)
    return h.hexdigest()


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


def gleich(a, b):
    try:
        return os.path.getsize(a) == os.path.getsize(b) and md5(a) == md5(b)
    except OSError:
        return False


def ist_verschoben(z):
    """Schritt 104: Plan-/Protokollzeile, bei der die Datei den Ordner wechselt (Video nach „Videos“)."""
    return "\\" in z.get("Neu", "") or "/" in z.get("Neu", "")


def video_ordner(wurzel):
    return os.path.join(os.path.abspath(wurzel), VIDEO_ORDNER)


def video_ziel(wurzel, ordner):
    """Zielordner eines Videos aus `ordner`: der Unterordner „Videos“ NEBEN seinen Fotos (`…\\Ordner\\clip.avi` ->
    `…\\Ordner\\Videos\\clip.avi`) - Umbau-Schritt 4 (Nutzer 27.11.2026: „machen wir in der neuen Version richtig“;
    vorher gesammelt in EINEM Ordner „Videos“ oben im Bilderordner, Schritt 102 - passte nicht zu seiner Struktur
    JJJJ\\MM\\Videos). None, wenn das Video schon in einem Videos-Ordner liegt (Schritt 146)."""
    o = os.path.normpath(os.path.abspath(ordner))
    rel = os.path.relpath(o, os.path.abspath(wurzel))
    if any(teil.lower() == VIDEO_ORDNER.lower() for teil in rel.split(os.sep)):
        return None
    return os.path.join(o, VIDEO_ORDNER)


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
    zeilen, konflikte = [], []
    belegt_ziel = {}                                       # Schritt 102: Videos-Zielordner -> belegte Namen
    del LETZTE_UEBRIG[:]
    nach_datum = datum_umbenennungen(wurzel) if NACH_DATUM_UMBENENNEN else {}    # Schritt 141
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))]
        belegt = {d.lower() for d in dateien}
        kandidaten = []
        ziel_ordner = video_ziel(wurzel, ordner) if VIDEOS_VERSCHIEBEN else None
        live = live_videos(ordner, dateien) if ziel_ordner else {}
        for d in sorted(dateien):
            basis, ext = os.path.splitext(d)
            if BERICHTE_VORANSTELLEN and BERICHT.fullmatch(d):       # Regel 5: Bericht von Fotiqueta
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
                    belegt_ziel[ziel_ordner] = ({x.lower() for x in os.listdir(ziel_ordner)}
                                                if os.path.isdir(ziel_ordner) else set())
                ziel = naechster_name(neu_basis, ext, belegt_ziel[ziel_ordner])
                belegt_ziel[ziel_ordner].add(ziel.lower())
                grund = ["Video nach „" + os.path.relpath(ziel_ordner, os.path.abspath(wurzel)) + "“ verschoben"]
                if ziel != d:
                    grund.append("Name bereinigt")
                zeilen.append({"Ordner": ordner, "Alt": d, "Neu": os.path.relpath(os.path.join(ziel_ordner, ziel), ordner),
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
    with open(pfad, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=felder, delimiter=";")
        w.writeheader(); w.writerows(zeilen)


def lies(pfad):
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def zusammenfassung(wurzel, zeilen, konflikte):
    print(f"\nOrdner: {wurzel}")
    berichte = sum(1 for z in zeilen if z["Grund"].startswith("Bericht"))
    print(f"Umzubenennen: {Z(len(zeilen) - berichte)} Bild-/Videodateien"
          + (f" und {berichte} Bericht(e) von Fotiqueta („_“ vorangestellt)" if berichte else ""))
    k = [z for z in zeilen if "existiert" in z["Grund"]]
    if k:
        print(f"  davon {Z(len(k))} mit Zähler, weil der Name schon existiert"
              f" ({sum(1 for z in k if z['Duplikat'])} davon bytegleiche Duplikate)")
    videos = sum(1 for z in zeilen if z["Grund"].startswith("Video nach"))
    if videos:
        print(f"  davon {Z(videos)} Video(s), die in einen Unterordner „{VIDEO_ORDNER}“ neben ihren Fotos verschoben "
              f"werden (Videos von Live-Fotos bleiben beim Foto)")
    for z in zeilen[:12]:
        ziel = (os.path.relpath(os.path.join(z["Ordner"], z["Neu"]), os.path.abspath(wurzel))
                if z["Grund"].startswith("Video nach") else z["Neu"])
        print(f"    {z['Alt']}  ->  {ziel}")
    if len(zeilen) > 12:
        print(f"    ... {Z(len(zeilen) - 12)} weitere")
    bericht_k = [z for z in konflikte if z["Ergebnis"].startswith("Bericht")]
    sync_k = [z for z in konflikte if not z["Ergebnis"].startswith("Bericht")]
    if sync_k:
        ident = sum(1 for z in sync_k if z["Ergebnis"].startswith("identisch"))
        print(f"Sync-Konfliktkopien (werden NICHT umbenannt): {Z(len(sync_k))} - {Z(ident)} identisch mit Original")
    for z in bericht_k:
        print(f"HINWEIS: {os.path.join(z['Ordner'], z['Datei'])} bleibt, wie er ist - „{z['Original']}“ gibt es "
              f"schon (bei Bedarf von Hand zusammenführen oder eine der beiden Dateien umbenennen)")
    if konflikte:
        print(f"Liste: {konflikt_datei(wurzel)}")
    print(f"Vollständiger Plan: {plan_datei(wurzel)}")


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
        p = os.path.join(o, PROTOKOLL)
        if os.path.isfile(p):
            gefunden.append(p)
        if os.path.dirname(o) == o:
            return gefunden
        o = os.path.dirname(o)


def stelle_protokolle_um(erledigt, wurzel, sicherung):
    geladen, umgestellt, index = {}, 0, {}
    for z in erledigt:
        for p in finde_protokolle(z["Ordner"], wurzel):
            if p not in geladen:
                if os.path.exists(p + ".journal"):
                    print(f"  HINWEIS: {p}.journal vorhanden - KI-Protokoll wird NICHT angepasst "
                          f"(erst Fotiqueta einmal laufen lassen)")
                    geladen[p] = None
                    continue
                # Schritt 200: ein unlesbares Protokoll (z. B. in einem Oberordner) wird übersprungen - es blockiert
                # nicht mehr das Umstellen der übrigen
                try:
                    with open(p, encoding="utf-8") as f:
                        inhalt = json.load(f)
                    if not isinstance(inhalt, dict):
                        raise ValueError("kein gültiger Inhalt")
                except (OSError, ValueError) as e:
                    print(f"  HINWEIS: {p} nicht lesbar ({e}) - dieses KI-Protokoll wird nicht angepasst")
                    geladen[p] = None
                    continue
                os.makedirs(sicherung, exist_ok=True)
                kopie = hashlib.md5(p.lower().encode()).hexdigest()[:12] + "_" + PROTOKOLL
                shutil.copy2(p, os.path.join(sicherung, kopie))
                index[kopie] = p
                geladen[p] = inhalt
            daten = geladen[p]
            if daten is None:
                continue
            basis = os.path.dirname(p)
            alt = os.path.normcase(os.path.relpath(os.path.join(z["Ordner"], z["Alt"]), basis))
            neu = os.path.normcase(os.path.relpath(os.path.join(z["Ordner"], z["Neu"]), basis))
            if alt in daten and neu not in daten:
                daten[neu] = daten.pop(alt); umgestellt += 1
    if index:
        with open(os.path.join(sicherung, "index.json"), "w", encoding="utf-8") as f:   # sofort geschlossen
            json.dump(index, f, ensure_ascii=False, indent=1)
    for p, daten in geladen.items():
        if daten is not None:
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False, indent=1)
            os.replace(tmp, p)
    return umgestellt


PROBLEMFOTOS = "_Fotiqueta_Problemfotos.json"   # Schritt 69: gemerkte Problemfotos (ft_problemfotos) im Bilderordner
# Muss zu ft_einstellungen.PROBLEMFOTOS_DATEI passen (bewusst nicht importiert: diese Datei bleibt eigenständig).


def stelle_problemfotos_um(erledigt, wurzel):
    """Gemerkte Problemfotos auf die neuen Namen umstellen (sonst fielen umbenannte Fotos aus dem Fenster
    „Problemfotos“, samt Häkchen). Schlüssel = normcase(relativer Pfad), dazu "rel" mit Schreibweise."""
    geladen, umgestellt, o = {}, 0, None
    for z in erledigt:
        o = os.path.abspath(z["Ordner"])
        while True:
            p = os.path.join(o, PROBLEMFOTOS)
            if os.path.isfile(p):
                if p not in geladen:
                    try:
                        with open(p, encoding="utf-8") as f:
                            geladen[p] = json.load(f)
                    except Exception as e:
                        print(f"  HINWEIS: {p} nicht lesbar ({e}) - Problemfotos nicht umgestellt")
                        geladen[p] = None
                daten = geladen[p]
                if isinstance(daten, dict):
                    basis = os.path.dirname(p)
                    rel_neu = os.path.relpath(os.path.join(z["Ordner"], z["Neu"]), basis)
                    alt = os.path.normcase(os.path.relpath(os.path.join(z["Ordner"], z["Alt"]), basis))
                    neu = os.path.normcase(rel_neu)
                    fotos, geprueft = daten.get("fotos") or {}, daten.get("geprueft") or {}
                    if alt in fotos and neu not in fotos:
                        fotos[neu] = dict(fotos.pop(alt), rel=rel_neu)
                        umgestellt += 1
                    if alt in geprueft and neu not in geprueft:
                        geprueft[neu] = geprueft.pop(alt)
            if os.path.dirname(o) == o:                # Schritt 200: bis zum Laufwerk (wie finde_protokolle)
                break
            o = os.path.dirname(o)
    for p, daten in geladen.items():
        if isinstance(daten, dict):
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(daten, f, ensure_ascii=False, indent=1)
            os.replace(tmp, p)
    return umgestellt


def los(wurzel):
    if not os.path.isfile(plan_datei(wurzel)):                     # Schritt 72: verständlich statt Traceback
        print("Kein Plan vorhanden – bitte zuerst „plan“ ausführen (in der Oberfläche: „Plan erstellen“).")
        return
    plan = lies(plan_datei(wurzel))
    if not plan:
        print("Nichts umzubenennen.")
        return
    zeit = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log = os.path.join(ablage(wurzel), f"Rueckgaengig_{zeit}.csv")
    sicherung = os.path.join(ablage(wurzel), f"KI_Protokoll_Sicherung_{zeit}")
    erledigt, fehler = [], []

    def schluessel(o, n):
        return os.path.normcase(os.path.abspath(os.path.join(o, n)))
    # Schritt 200 (externe Prüfung): Ziel ist der ALTE Name einer anderen, noch nicht umbenannten Datei des Plans
    # (z. B. „IMG_0001 (1).jpg“ -> „IMG_0001.jpg“, während „IMG_0001.jpg“ nach Datum umbenannt wird) - dann später noch
    # einmal versuchen statt „Ziel existiert inzwischen“ (vorher hing es an der alphabetischen Reihenfolge)
    noch_offen = {schluessel(z["Ordner"], z["Alt"]) for z in plan}
    offen, nr = list(plan), 0
    while offen:
        zurueck_gestellt, weiter = [], False
        for z in offen:
            alt, neu = os.path.join(z["Ordner"], z["Alt"]), os.path.join(z["Ordner"], z["Neu"])
            try:
                if not os.path.isfile(alt):
                    raise FileNotFoundError("Quelle fehlt")
                if os.path.exists(neu):
                    ziel = schluessel(z["Ordner"], z["Neu"])
                    if ziel in noch_offen and ziel != schluessel(z["Ordner"], z["Alt"]):
                        zurueck_gestellt.append(z)
                        continue
                    raise FileExistsError("Ziel existiert inzwischen")
                os.makedirs(os.path.dirname(os.path.abspath(neu)), exist_ok=True)   # Schritt 102: Videos-Unterordner
                os.rename(alt, neu)                              # os.rename überschreibt unter Windows nie
                erledigt.append({"Ordner": z["Ordner"], "Neu": z["Neu"], "Alt": z["Alt"]})
                weiter = True
            except Exception as e:
                fehler.append(f"{alt}: {e}")
            noch_offen.discard(schluessel(z["Ordner"], z["Alt"]))
            nr += 1
            if nr % 100 == 0:
                schreibe(log, erledigt, ["Ordner", "Neu", "Alt"])
        if zurueck_gestellt and not weiter:            # Kreis (A -> B, B -> A): nicht auflösbar, ehrlich melden
            fehler += [f"{os.path.join(z['Ordner'], z['Alt'])}: Ziel existiert inzwischen" for z in zurueck_gestellt]
            break
        offen = zurueck_gestellt
    schreibe(log, erledigt, ["Ordner", "Neu", "Alt"])
    try:
        umgestellt = stelle_protokolle_um(erledigt, wurzel, sicherung)
    except Exception as e:
        umgestellt = f"FEHLER ({e}) - Dateien sind umbenannt, KI-Protokoll unverändert"
    try:
        stelle_problemfotos_um(erledigt, wurzel)
    except Exception as e:
        print(f"  HINWEIS: Problemfotos nicht auf die neuen Namen umgestellt ({e})")
    # Schritt 104: Videos deutlich nennen; Schritt 142: einsortierte Fotos getrennt zählen
    verschoben = sum(1 for z in erledigt if ist_verschoben(z) and os.path.splitext(z["Alt"])[1].lower() in VIDEO)
    einsortiert = sum(1 for z in erledigt if ist_verschoben(z) and os.path.splitext(z["Alt"])[1].lower() not in VIDEO)
    print(f"\nUmbenannt: {Z(len(erledigt))} | Fehler: {Z(len(fehler))}"
          + (f" | davon Videos verschoben: {Z(verschoben)}" if verschoben else "")
          + (f" | davon Fotos einsortiert: {Z(einsortiert)}" if einsortiert else "")
          + f" | KI-Protokoll-Einträge umgestellt: {Z(umgestellt)}")
    if verschoben:
        print(f"{Z(verschoben)} Video(s) in einen Unterordner „{VIDEO_ORDNER}“ neben ihren Fotos verschoben.")
    for f in fehler[:20]:
        print("  FEHLER", f)
    print(f"Rückgängig-Protokoll: {log}")


def zurueck(wurzel):
    log = letztes_log(wurzel)
    if not log:
        print("Kein Rückgängig-Protokoll für diesen Ordner gefunden.")
        return
    eintraege = lies(log)
    zurueck_ok, uebersprungen = [], []
    for z in reversed(eintraege):
        neu, alt = os.path.join(z["Ordner"], z["Neu"]), os.path.join(z["Ordner"], z["Alt"])
        if os.path.isfile(neu) and not os.path.exists(alt):
            try:
                os.rename(neu, alt)
            except OSError as e:
                # Schritt 72: eine gesperrte Datei (digiKam, OneDrive) bricht nicht mehr alles ab - sonst blieben
                # die schon zurückbenannten Fotos ohne Umstellung im KI-Protokoll
                print("  übersprungen:", neu, f"({e})")
                uebersprungen.append(z)
                continue
            # umgekehrte Richtung: im KI-Protokoll wird der jetzige (neue) Name wieder zum alten
            zurueck_ok.append({"Ordner": z["Ordner"], "Alt": z["Neu"], "Neu": z["Alt"]})
            # Schritt 102: leer gewordene Unterordner von „Videos“ wieder entfernen (nur leere, nie mehr)
            # Schritt 142: ebenso die Jahr-/Monatsordner beim Einsortieren - nur Ordner, aus denen gerade eine
            # verschobene Datei zurückkam, nie den Bilderordner selbst
            o = os.path.dirname(os.path.abspath(neu))
            basis = os.path.normcase(os.path.normpath(os.path.abspath(wurzel)))
            while ist_verschoben(z) and os.path.normcase(o).startswith(basis + os.sep):
                try:
                    os.rmdir(o)                              # schlägt fehl, wenn noch etwas darin liegt
                except OSError:
                    break
                o = os.path.dirname(o)
        else:
            print("  übersprungen:", neu, "(alter Name inzwischen belegt)" if os.path.exists(alt) else "(Datei fehlt)")
            uebersprungen.append(z)
    zurueck_videos = sum(1 for z in zurueck_ok if ist_verschoben({"Neu": z["Alt"]}))    # Schritt 104
    print(f"Zurückbenannt: {Z(len(zurueck_ok))} von {Z(len(eintraege))}"
          + (f" (davon {Z(zurueck_videos)} Video(s) aus „{VIDEO_ORDNER}“ an den alten Ort zurückgeholt)"
             if zurueck_videos else ""))
    # KI-Protokoll NUR für tatsächlich zurückbenannte Dateien umstellen (Schritt 43). Früher wurde die ganze
    # Sicherung des Protokolls zurückkopiert - auch für übersprungene Dateien, deren alter Name inzwischen einer
    # ANDEREN Datei gehört (deren Einträge zeigten dann auf das falsche Foto), und Einträge aus späteren
    # Tagging-Läufen gingen verloren. Vorher wird das Protokoll wie beim Umbenennen gesichert.
    if zurueck_ok:
        zeit = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        sicherung = os.path.join(ablage(wurzel), f"KI_Protokoll_Sicherung_{zeit}_vor_Rueckgaengig")
        try:
            umgestellt = stelle_protokolle_um(zurueck_ok, wurzel, sicherung)
            print(f"KI-Protokoll-Einträge zurückgestellt: {umgestellt}")
        except Exception as e:
            print(f"  FEHLER: KI-Protokoll nicht angepasst ({e}) - die Dateien tragen wieder die alten Namen.")
        try:
            stelle_problemfotos_um(zurueck_ok, wurzel)
        except Exception as e:
            print(f"  HINWEIS: Problemfotos nicht auf die alten Namen zurückgestellt ({e})")
    if uebersprungen:
        # Rest bleibt im Rückgängig-Protokoll: "Letzte Umbenennung rückgängig" versucht ihn später erneut
        schreibe(log, list(reversed(uebersprungen)), ["Ordner", "Neu", "Alt"])
        print(f"  HINWEIS: {Z(len(uebersprungen))} Datei(en) übersprungen - ihre KI-Protokoll-Einträge bleiben beim "
              f"neuen Namen. Nach dem Freimachen des alten Namens erneut rückgängig machen.")
    else:
        os.replace(log, log[:-4] + "_zurueckgenommen.csv")   # nicht versehentlich doppelt zurücknehmen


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
        p = os.path.join(o, PROTOKOLL)
        if os.path.isfile(p):
            if os.path.exists(p + ".journal"):
                return None
            with open(p, encoding="utf-8") as f:
                daten = json.load(f)
            gefunden[o] = {os.path.normcase(k) for k in (daten if isinstance(daten, dict) else {})}
        if os.path.dirname(o) == o:
            return gefunden
        o = os.path.dirname(o)


def _wird_noch_gebraucht(csv_pfad):
    """Grund (Text), warum eine Auswertung bleiben muss - oder ''."""
    ordner = os.path.dirname(csv_pfad)
    try:
        protokolle = _protokolle_oberhalb(ordner)
    except Exception as e:
        return f"KI-Protokoll nicht lesbar ({e})"
    if protokolle is None:
        return "KI-Protokoll hat ein offenes Journal (erst Fotiqueta einmal laufen lassen)"
    try:
        with open(csv_pfad, encoding="utf-8-sig", errors="replace", newline="") as f:
            kopf = f.readline(); f.seek(0)
            leser = csv.DictReader(f, delimiter=";" if kopf.count(";") >= kopf.count(",") else ",")
            # Berichte ab V26.11.20 (Spalte "Modell"): Diese Versionen schreiben das KI-Protokoll immer VOR dem Foto
            # und setzen es beim Rückgängigmachen mit zurück - gibt es ein Protokoll, ist es maßgeblich und der
            # Bericht wird nicht gebraucht (sonst blieben nach "Lauf rückgängig" alle älteren Berichte stehen).
            if protokolle and "Modell" in (leser.fieldnames or []):
                return ""
            for z in leser:
                if (z.get("Status") or "").strip() != "Aktualisiert":
                    continue
                foto = z.get("Vollstaendiger_Pfad") or (os.path.join(ordner, z.get("Ordner") or ".", z["Dateiname"])
                                                         if z.get("Dateiname") else "")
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
                    return f"enthält KI-Tags von {os.path.basename(foto)}, die kein KI-Protokoll kennt"
    except Exception as e:
        return f"nicht lesbar ({e})"
    return ""


def plane_berichte(wurzel):
    """(loeschen, behalten): Listen von {Ordner, Datei, Grund} für alle Berichte im Ordner und den Unterordnern."""
    loeschen, behalten = [], []
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))]
        auswertungen = sorted((d for d in dateien if AUSWERTUNG.fullmatch(d)),
                              key=lambda d: AUSWERTUNG.fullmatch(d).group(1))     # Zeitstempel, mit oder ohne "_"
        for d in sorted(dateien):
            if VERGLEICH.fullmatch(d):
                loeschen.append({"Ordner": ordner, "Datei": d, "Grund": "Vergleichslauf (Fotos blieben unverändert)"})
            elif UEBERSICHT_KOPIE.fullmatch(d):
                loeschen.append({"Ordner": ordner, "Datei": d, "Grund": "Kopie der Vergleichsübersicht (war gesperrt)"})
        for i, d in enumerate(auswertungen):
            if i == len(auswertungen) - 1:
                behalten.append({"Ordner": ordner, "Datei": d, "Grund": "neuester Bericht in diesem Ordner"})
                continue
            grund = _wird_noch_gebraucht(os.path.join(ordner, d))
            if grund:
                behalten.append({"Ordner": ordner, "Datei": d, "Grund": grund})
            else:
                loeschen.append({"Ordner": ordner, "Datei": d, "Grund": "älterer Bericht (neuerer vorhanden)"})
    return loeschen, behalten


def in_papierkorb(pfad):
    """Datei in den Windows-Papierkorb verschieben (wiederherstellbar). Fehler als Ausnahme."""
    if os.name != "nt":
        raise OSError("Papierkorb nur unter Windows")
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI = 3, 0x4, 0x10, 0x40, 0x400
    op = SHFILEOPSTRUCTW(None, FO_DELETE, os.path.abspath(pfad) + "\0", None,
                         FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI, False, None, None)
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if rc or op.fAnyOperationsAborted or os.path.exists(pfad):
        raise OSError(f"Papierkorb fehlgeschlagen (Code {rc})")


def zeige_berichte_plan(wurzel):
    loeschen, behalten = plane_berichte(wurzel)
    print(f"\nOrdner: {wurzel}")
    print(f"Alte Berichte für den Papierkorb: {Z(len(loeschen))}")
    for z in loeschen[:40]:
        print(f"    {os.path.relpath(os.path.join(z['Ordner'], z['Datei']), wurzel)}  -  {z['Grund']}")
    if len(loeschen) > 40:
        print(f"    ... {Z(len(loeschen) - 40)} weitere")
    if behalten:
        print(f"Bleiben: {Z(len(behalten))}")
        for z in behalten[:40]:
            print(f"    {os.path.relpath(os.path.join(z['Ordner'], z['Datei']), wurzel)}  -  {z['Grund']}")
    print("Die Vergleichsübersicht (_Modellvergleich_Uebersicht.csv) und das KI-Protokoll bleiben immer.")
    return loeschen


def berichte_aufraeumen(wurzel, liste=None):
    """Die Berichte laut Plan in den Papierkorb (vorher erneut planen, falls keine Liste übergeben wird)."""
    liste = plane_berichte(wurzel)[0] if liste is None else liste
    ok, fehler = 0, []
    for z in liste:
        pfad = os.path.join(z["Ordner"], z["Datei"])
        try:
            in_papierkorb(pfad)
            ok += 1
        except Exception as e:
            fehler.append(f"{pfad}: {e}")
    # gleicher Aufbau wie "Umbenannt: n | Fehler: m" - die Oberfläche färbt die Zeile danach ein
    print(f"\nGelöscht: {Z(ok)} | Fehler: {Z(len(fehler))} | in den Papierkorb verschoben (dort wiederherstellbar)")
    for f in fehler[:20]:
        print("  FEHLER", f)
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
    gruende = Counter(z["Grund"].split(" (")[0] for z in LETZTE_UEBRIG)
    print(f"Nicht {was}: {Z(len(LETZTE_UEBRIG))} Datei(en) – "
          + ", ".join(f"{g} {Z(n)}" for g, n in gruende.most_common()) + " – bleiben unverändert")
    print(f"Liste zum Nacharbeiten: {uebrig_datei(wurzel)}")


def erstelle_plan(wurzel):
    zeilen, konflikte = plane(wurzel)
    schreibe(plan_datei(wurzel), zeilen, ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    schreibe(konflikt_datei(wurzel), konflikte, KONFLIKT_FELDER)
    zusammenfassung(wurzel, zeilen, konflikte)
    if NACH_DATUM_UMBENENNEN:                                                   # Schritt 141
        datum = sum(1 for z in zeilen if z["Grund"].startswith("nach Aufnahmedatum"))
        print(f"Nach Aufnahmedatum umbenannt werden: {Z(datum)} Foto(s) mit reinem Kameranamen")
        zeige_uebrig(wurzel, "nach Datum umbenannt")
    else:                       # Schritt 204: keine veraltete Liste eines früheren Plans mit Datum stehen lassen
        try:
            os.remove(uebrig_datei(wurzel))
        except FileNotFoundError:
            pass
    return zeilen


# ----------------------------------------------------------------------------------------------------------------
# Schritt 142: Ordnerstruktur bauen - lose Fotos/Videos direkt im Bilderordner nach JJJJ\MM einsortieren (Videos nach
# JJJJ\MM\Videos - Schritt 144, Struktur des Nutzers). Ordner mit eigenem Namen und deren Inhalt bleiben unverändert; ohne Aufnahmedatum bleibt die Datei
# liegen (kein Dateidatum als Ersatz). Eigener Schritt nach dem Umbenennen (Nutzer: erst umbenennen, dann auswerten,
# dann bauen). Ausführen/Rückgängig wie beim Umbenennen (gleicher Plan, gleiches Rückgängig-Protokoll).
# ----------------------------------------------------------------------------------------------------------------
def plane_einsortieren(wurzel):
    wurzel = os.path.abspath(wurzel)
    del LETZTE_UEBRIG[:]
    dateien = sorted(d for d in os.listdir(wurzel) if os.path.isfile(os.path.join(wurzel, d))
                     and os.path.splitext(d)[1].lower() in BILD_VIDEO and not SYNC_KONFLIKT.search(d))
    infos = lies_aufnahmedaten([os.path.join(wurzel, d) for d in dateien])
    zeilen, belegt_ziel, geplant = [], {}, {}
    live = live_videos(wurzel, dateien)                    # Umbau-Schritt 4: Live-Fotos nicht trennen
    # Fotos vor Videos: der Zielname des Fotos steht fest, bevor sein Video an der Reihe ist
    dateien = sorted(dateien, key=lambda d: (os.path.splitext(d)[1].lower() in VIDEO, d.lower()))

    def datum_von(d):
        return (infos.get(os.path.normcase(os.path.join(wurzel, d))) or {}).get("datum")
    for d in dateien:
        basis, ext = os.path.splitext(d)
        if ext.lower() in VIDEO and d.lower() not in live and not EINSORTIEREN_VIDEOS:
            continue                                       # Auswahl „Videos: nicht anfassen“
        # Video eines Live-Fotos: kommt mit seinem Foto in denselben Monatsordner (nicht nach „Videos“)
        datum = datum_von(live[d.lower()]) if d.lower() in live else datum_von(d)
        if not datum:
            if d.lower() not in live:
                _uebrig(wurzel, d, "kein Aufnahmedatum", "ohne_datum")
            else:
                _uebrig(wurzel, d, "Live-Foto (Foto ohne Aufnahmedatum – bleibt beim Foto)", "live")
            continue
        teil = os.path.join(datum[:4], datum[5:7])
        if ext.lower() in VIDEO and d.lower() not in live:
            # Struktur des Nutzers (26.11.2026): JJJJ\MM\Videos - das Video bleibt bei den Fotos seines Monats
            teil = os.path.join(teil, VIDEO_ORDNER)
        ziel_ordner = os.path.join(wurzel, teil)
        if ziel_ordner not in belegt_ziel:
            belegt_ziel[ziel_ordner] = ({x.lower() for x in os.listdir(ziel_ordner)}
                                        if os.path.isdir(ziel_ordner) else set())
        # Live-Foto: das Video bekommt denselben Namen wie sein Foto am Ziel (auch wenn das Foto „_1“ bekam)
        stamm = geplant.get(live[d.lower()].lower(), basis) if d.lower() in live else basis
        ziel = naechster_name(stamm, ext, belegt_ziel[ziel_ordner])
        belegt_ziel[ziel_ordner].add(ziel.lower())
        geplant[d.lower()] = os.path.splitext(ziel)[0]
        grund = (f"einsortiert nach {teil}" + ("; Live-Foto (Video bleibt beim Foto)" if d.lower() in live else "")
                 + (f"; '{d}' existiert dort -> {ziel}" if ziel != d and stamm == basis else ""))
        zeilen.append({"Ordner": wurzel, "Alt": d, "Neu": os.path.join(teil, ziel), "Grund": grund, "Duplikat": ""})
    return zeilen


def erstelle_einsortier_plan(wurzel):
    zeilen = plane_einsortieren(wurzel)
    schreibe(plan_datei(wurzel), zeilen, ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    print(f"\nOrdner: {wurzel}")
    videos = sum(1 for z in zeilen if os.path.basename(os.path.dirname(z["Neu"])).lower() == VIDEO_ORDNER.lower())
    print(f"Einzusortieren: {Z(len(zeilen))} lose Datei(en) nach Jahr\\Monat"
          + (f" (davon {Z(videos)} Video(s) nach „Jahr\\Monat\\{VIDEO_ORDNER}“)" if videos else ""))
    from collections import Counter
    for teil, n in sorted(Counter(os.path.dirname(z["Neu"]) for z in zeilen).items())[:24]:
        print(f"    {teil}: {Z(n)}")
    zeige_uebrig(wurzel, "einsortiert")
    print("Ordner mit eigenem Namen und ihr Inhalt bleiben unverändert.")
    print(f"Vollständiger Plan: {plan_datei(wurzel)}")
    return zeilen


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    argumente = sys.argv[1:]
    befehl = argumente[0].lower() if argumente and argumente[0].lower() in ("plan", "los", "zurueck") else "interaktiv"
    ordner = argumente[1] if befehl != "interaktiv" and len(argumente) > 1 else (argumente[0] if argumente else "")
    ordner = ordner.strip().strip('"')
    if not ordner or not os.path.isdir(ordner):
        print("Ordner fehlt oder nicht gefunden. Ordner auf Dateinamen_bereinigen.bat ziehen oder:")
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
            antwort = input("\nJetzt umbenennen? (j = ja, alles andere = abbrechen): ")
            antwort = antwort.replace("﻿", "").strip().lower()
            if antwort in ("j", "ja"):
                los(ordner)
            else:
                print("Abgebrochen - nichts wurde verändert.")
