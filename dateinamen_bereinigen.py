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
     (abschaltbar, BERICHTE_VORANSTELLEN): CSV-Berichte des Foto-Taggers (Tagging_Auswertung_*.csv,
     Tagging_Vergleich_*.csv, Modellvergleich_Uebersicht*.csv) bekommen ein "_" vorangestellt, damit sie im
     Explorer vor den Fotos stehen. Gibt es den Namen mit "_" schon, bleibt der Bericht, wie er ist, und wird
     in Konfliktkopien.csv gemeldet (kein Hochzählen - sonst würde eine falsche Übersicht weitergeführt).
  6. Sync-Konfliktkopien "(# Name clash ... #)" / "(# Edit conflict ... #)" werden NICHT umbenannt, sondern in
     Konfliktkopien.csv aufgelistet (mit Vergleich zum Original) - die gehören von Hand geprüft.
  7. Foto_tagger_KI_Tags.json (KI-Protokoll des Foto-Taggers) wird auf die neuen Namen umgestellt, ebenso
     _Foto_tagger_Problemfotos.json (Fenster „Problemfotos“, Schritt 69)
     (vorher gesichert). "zurueck" stellt die Einträge nur für tatsächlich zurückbenannte Dateien wieder um;
     ist ein alter Name inzwischen belegt, bleiben Datei und Eintrag beim neuen Namen (späterer Versuch möglich).
  8. Optional (VIDEOS_VERSCHIEBEN, Schritt 102): Videos werden in den Ordner "Videos" oben im Bilderordner
     verschoben, die Unterordner-Struktur bleibt ("Sub\\a.avi" -> "Videos\\Sub\\a.avi"); "zurueck" holt sie zurück
     und entfernt leer gewordene Unterordner von "Videos".

Bedienung:
  Einfach:   Ordner auf "Dateinamen_bereinigen.bat" ziehen -> Plan wird angezeigt -> mit "j" bestätigen.
  Befehle:   python dateinamen_bereinigen.py plan    "D:\\Fotosicherung"   (nur Plan, ändert nichts)
             python dateinamen_bereinigen.py los     "D:\\Fotosicherung"   (benennt laut letztem Plan um)
             python dateinamen_bereinigen.py zurueck "D:\\Fotosicherung"   (macht den letzten Lauf rückgängig)

Alle Pläne und Rückgängig-Protokolle liegen im Unterordner "Protokolle" neben diesem Skript, je Ordner getrennt.

Außerdem (Schritt 63, Reiter "Ordner bereinigen"): alte CSV-Berichte des Foto-Taggers in den Papierkorb - je Ordner
bleibt der neueste Auswertungsbericht, die Vergleichsübersicht und jeder Bericht, den der Foto-Tagger noch braucht
(siehe plane_berichte).
"""
import os, re, sys, csv, json, shutil, hashlib
from datetime import datetime
import ft_zahlen
Z = ft_zahlen.zahl          # Tausenderpunkt in der Ausgabe (Schritt 66) - kurzer Name für die vielen Meldungen

BILD_VIDEO = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".tif", ".tiff", ".bmp", ".dng",
              ".cr2", ".cr3", ".nef", ".arw", ".orf", ".rw2", ".raf",
              ".mp4", ".mov", ".avi", ".mkv", ".m4v", ".3gp", ".mts", ".m2ts", ".wmv", ".mpg", ".mpeg",
              ".vob", ".flv", ".webm", ".divx", ".mod", ".asf", ".ogv", ".ts"}   # Schritt 103: weitere Videoformate
# In einer EXE (PyInstaller) liegt __file__ in einem temporären Ordner - dann zählt der Ordner der EXE
HIER = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
PROTOKOLL_WURZEL = os.path.join(HIER, "Protokolle")   # die Foto-Tagger-Oberfläche setzt hier ihren eigenen Ordner
PROTOKOLL = "Foto_tagger_KI_Tags.json"
SYNC_KONFLIKT = re.compile(r"\s*\(#.*?#\)")      # Schritt 72: nicht gierig - zwei Marker -> Text dazwischen bleibt
# Regel 5: CSV-Berichte des Foto-Taggers mit dem alten Namen (ohne "_" am Anfang)
BERICHT = re.compile(r"(Tagging_(Auswertung|Vergleich)_.+|Modellvergleich_Uebersicht(_.+)?)\.csv", re.IGNORECASE)
BERICHTE_VORANSTELLEN = True          # die Oberfläche setzt das aus ihrem Häkchen
# Schritt 102: Videos auf Wunsch in den Ordner "Videos" oben im Bilderordner VERSCHIEBEN, die Unterordner-Struktur
# bleibt erhalten: <Bilderordner>\Sub\a.avi -> <Bilderordner>\Videos\Sub\a.avi (Name dabei wie üblich bereinigt).
# Rückgängig wie beim Umbenennen. Die Oberfläche setzt den Schalter aus ihrem Häkchen.
VIDEOS_VERSCHIEBEN = False
VIDEO_ORDNER = "Videos"
VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".m4v", ".3gp", ".mts", ".m2ts", ".wmv", ".mpg", ".mpeg",
         ".vob", ".flv", ".webm", ".divx", ".mod", ".asf", ".ogv", ".ts"}   # Schritt 103: .VOB blieb liegen; .ts (Nutzer)
assert VIDEO <= BILD_VIDEO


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
    """Schritt 102: Zielordner eines Videos aus `ordner` - gleiche Unterordner-Struktur unter <wurzel>\\Videos.
    None, wenn das Video schon im Videos-Ordner liegt."""
    basis = os.path.normpath(os.path.join(os.path.abspath(wurzel), VIDEO_ORDNER))
    o = os.path.normpath(os.path.abspath(ordner))
    if os.path.normcase(o) == os.path.normcase(basis) or os.path.normcase(o).startswith(os.path.normcase(basis) + os.sep):
        return None
    return os.path.normpath(os.path.join(basis, os.path.relpath(o, os.path.abspath(wurzel))))


def plane(wurzel):
    zeilen, konflikte = [], []
    belegt_ziel = {}                                       # Schritt 102: Videos-Zielordner -> belegte Namen
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))]
        belegt = {d.lower() for d in dateien}
        kandidaten = []
        ziel_ordner = video_ziel(wurzel, ordner) if VIDEOS_VERSCHIEBEN else None
        for d in sorted(dateien):
            basis, ext = os.path.splitext(d)
            if BERICHTE_VORANSTELLEN and BERICHT.fullmatch(d):       # Regel 5: Bericht des Foto-Taggers
                ziel = "_" + d
                if ziel.lower() in belegt:
                    konflikte.append({"Ordner": ordner, "Datei": d, "Original": ziel,
                                      "Ergebnis": "Bericht nicht umbenannt - der Name mit „_“ existiert schon"})
                else:
                    belegt.add(ziel.lower())
                    zeilen.append({"Ordner": ordner, "Alt": d, "Neu": ziel, "Grund": "Bericht: „_“ vorangestellt",
                                   "Duplikat": ""})
                continue
            if ext.lower() not in BILD_VIDEO:
                continue
            if SYNC_KONFLIKT.search(basis):                 # Sync-Konfliktkopie: nur auflisten
                orig = os.path.join(ordner, SYNC_KONFLIKT.sub("", basis) + ext)
                if not os.path.isfile(orig):
                    st = "Original fehlt"
                else:
                    st = ("identisch mit Original - kann gelöscht werden" if gleich(orig, os.path.join(ordner, d))
                          else "weicht vom Original ab - von Hand prüfen")
                konflikte.append({"Ordner": ordner, "Datei": d, "Original": os.path.basename(orig), "Ergebnis": st})
                continue
            neu_basis, hatte_zaehler = neuer_basisname(basis)
            if ziel_ordner and ext.lower() in VIDEO:           # Schritt 102: Video verschieben (auch mit sauberem Namen)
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
            if hatte_zaehler: grund.append("(n) entfernt")
            if re.search(r"\s", SYNC_KONFLIKT.sub("", os.path.splitext(d)[0]).replace("(", "").replace(")", "")):
                grund.append("Leerzeichen -> _")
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
          + (f" und {berichte} Bericht(e) des Foto-Taggers („_“ vorangestellt)" if berichte else ""))
    k = [z for z in zeilen if "existiert" in z["Grund"]]
    if k:
        print(f"  davon {Z(len(k))} mit Zähler, weil der Name schon existiert"
              f" ({sum(1 for z in k if z['Duplikat'])} davon bytegleiche Duplikate)")
    videos = sum(1 for z in zeilen if z["Grund"].startswith("Video nach"))
    if videos:
        print(f"  davon {Z(videos)} Video(s), die in den Ordner „{VIDEO_ORDNER}“ verschoben werden "
              f"(Unterordner-Struktur bleibt)")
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
    gefunden, o, wurzel = [], os.path.abspath(ordner), os.path.abspath(wurzel)
    while True:
        p = os.path.join(o, PROTOKOLL)
        if os.path.isfile(p):
            gefunden.append(p)
        if os.path.normcase(o) == os.path.normcase(wurzel) or os.path.dirname(o) == o:
            return gefunden
        o = os.path.dirname(o)


def stelle_protokolle_um(erledigt, wurzel, sicherung):
    geladen, umgestellt, index = {}, 0, {}
    for z in erledigt:
        for p in finde_protokolle(z["Ordner"], wurzel):
            if p not in geladen:
                if os.path.exists(p + ".journal"):
                    print(f"  HINWEIS: {p}.journal vorhanden - KI-Protokoll wird NICHT angepasst "
                          f"(erst den Foto-Tagger einmal laufen lassen)")
                    geladen[p] = None
                    continue
                os.makedirs(sicherung, exist_ok=True)
                kopie = hashlib.md5(p.lower().encode()).hexdigest()[:12] + "_" + PROTOKOLL
                shutil.copy2(p, os.path.join(sicherung, kopie))
                index[kopie] = p
                with open(p, encoding="utf-8") as f:
                    geladen[p] = json.load(f)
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


PROBLEMFOTOS = "_Foto_tagger_Problemfotos.json"   # Schritt 69: gemerkte Problemfotos (ft_problemfotos) im Bilderordner
# Muss zu ft_einstellungen.PROBLEMFOTOS_DATEI passen (bewusst nicht importiert: diese Datei bleibt eigenständig).


def stelle_problemfotos_um(erledigt, wurzel):
    """Gemerkte Problemfotos auf die neuen Namen umstellen (sonst fielen umbenannte Fotos aus dem Fenster
    „Problemfotos“, samt Häkchen). Schlüssel = normcase(relativer Pfad), dazu "rel" mit Schreibweise."""
    geladen, umgestellt, o = {}, 0, None
    for z in erledigt:
        o, w = os.path.abspath(z["Ordner"]), os.path.abspath(wurzel)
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
            if os.path.normcase(o) == os.path.normcase(w) or os.path.dirname(o) == o:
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
    for i, z in enumerate(plan, 1):
        alt, neu = os.path.join(z["Ordner"], z["Alt"]), os.path.join(z["Ordner"], z["Neu"])
        try:
            if not os.path.isfile(alt):
                raise FileNotFoundError("Quelle fehlt")
            if os.path.exists(neu):
                raise FileExistsError("Ziel existiert inzwischen")
            os.makedirs(os.path.dirname(os.path.abspath(neu)), exist_ok=True)   # Schritt 102: Videos-Unterordner
            os.rename(alt, neu)                              # os.rename überschreibt unter Windows nie
            erledigt.append({"Ordner": z["Ordner"], "Neu": z["Neu"], "Alt": z["Alt"]})
        except Exception as e:
            fehler.append(f"{alt}: {e}")
        if i % 100 == 0:
            schreibe(log, erledigt, ["Ordner", "Neu", "Alt"])
    schreibe(log, erledigt, ["Ordner", "Neu", "Alt"])
    try:
        umgestellt = stelle_protokolle_um(erledigt, wurzel, sicherung)
    except Exception as e:
        umgestellt = f"FEHLER ({e}) - Dateien sind umbenannt, KI-Protokoll unverändert"
    try:
        stelle_problemfotos_um(erledigt, wurzel)
    except Exception as e:
        print(f"  HINWEIS: Problemfotos nicht auf die neuen Namen umgestellt ({e})")
    verschoben = sum(1 for z in erledigt if ist_verschoben(z))          # Schritt 104: Videos deutlich nennen
    print(f"\nUmbenannt: {Z(len(erledigt))} | Fehler: {Z(len(fehler))}"
          + (f" | davon Videos verschoben: {Z(verschoben)}" if verschoben else "")
          + f" | KI-Protokoll-Einträge umgestellt: {Z(umgestellt)}")
    if verschoben:
        print(f"{Z(verschoben)} Video(s) in den Ordner „{VIDEO_ORDNER}“ verschoben (Unterordner-Struktur erhalten): "
              f"{video_ordner(wurzel)}")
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
            o = os.path.dirname(os.path.abspath(neu))
            basis = os.path.normcase(os.path.normpath(os.path.join(os.path.abspath(wurzel), VIDEO_ORDNER)))
            while os.path.normcase(o) == basis or os.path.normcase(o).startswith(basis + os.sep):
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
# kennt - der Foto-Tagger rekonstruiert daraus frühere KI-Tags (sehr alte Läufe ohne Protokoll).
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
        return "KI-Protokoll hat ein offenes Journal (erst den Foto-Tagger einmal laufen lassen)"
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
def erstelle_plan(wurzel):
    zeilen, konflikte = plane(wurzel)
    schreibe(plan_datei(wurzel), zeilen, ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    schreibe(konflikt_datei(wurzel), konflikte, ["Ordner", "Datei", "Original", "Ergebnis"])
    zusammenfassung(wurzel, zeilen, konflikte)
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
