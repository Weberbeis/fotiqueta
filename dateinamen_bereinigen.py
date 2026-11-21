"""
Dateinamen bereinigen - NUR Bild- und Videodateien
==================================================

Regeln:
  1. "(1)", "(2)" ... (auch mehrfach, z. B. "(1) (1) (1)") werden entfernt.
  2. Leerzeichen werden zu "_" (mehrere hintereinander zu einem "_").
  3. Ziffern, Datum und Uhrzeit bleiben unverändert: "IMG_20200218_170855 1.jpg" -> "IMG_20200218_170855_1.jpg".
  4. Gibt es den neuen Namen im selben Ordner schon, wird hochgezählt ("_1" -> "_2") bzw. "_1" angehängt.
     Es wird NIE eine Datei überschrieben oder gelöscht.
  5. Ordnernamen und andere Dateien (PDF, Dokumente, Datenbanken ...) bleiben unverändert.
  6. Sync-Konfliktkopien "(# Name clash ... #)" / "(# Edit conflict ... #)" werden NICHT umbenannt, sondern in
     Konfliktkopien.csv aufgelistet (mit Vergleich zum Original) - die gehören von Hand geprüft.
  7. Foto_tagger_KI_Tags.json (KI-Protokoll des Foto-Taggers) wird auf die neuen Namen umgestellt
     (vorher gesichert). "zurueck" stellt die Einträge nur für tatsächlich zurückbenannte Dateien wieder um;
     ist ein alter Name inzwischen belegt, bleiben Datei und Eintrag beim neuen Namen (späterer Versuch möglich).

Bedienung:
  Einfach:   Ordner auf "Dateinamen_bereinigen.bat" ziehen -> Plan wird angezeigt -> mit "j" bestätigen.
  Befehle:   python dateinamen_bereinigen.py plan    "D:\\Fotosicherung"   (nur Plan, ändert nichts)
             python dateinamen_bereinigen.py los     "D:\\Fotosicherung"   (benennt laut letztem Plan um)
             python dateinamen_bereinigen.py zurueck "D:\\Fotosicherung"   (macht den letzten Lauf rückgängig)

Alle Pläne und Rückgängig-Protokolle liegen im Unterordner "Protokolle" neben diesem Skript, je Ordner getrennt.
"""
import os, re, sys, csv, json, shutil, hashlib
from datetime import datetime

BILD_VIDEO = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".gif", ".tif", ".tiff", ".bmp", ".dng",
              ".cr2", ".cr3", ".nef", ".arw", ".orf", ".rw2", ".raf",
              ".mp4", ".mov", ".avi", ".mkv", ".m4v", ".3gp", ".mts", ".m2ts", ".wmv", ".mpg", ".mpeg"}
# In einer EXE (PyInstaller) liegt __file__ in einem temporären Ordner - dann zählt der Ordner der EXE
HIER = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
PROTOKOLL_WURZEL = os.path.join(HIER, "Protokolle")   # die Foto-Tagger-Oberfläche setzt hier ihren eigenen Ordner
PROTOKOLL = "Foto_tagger_KI_Tags.json"
SYNC_KONFLIKT = re.compile(r"\s*\(#.*#\)")


# ----------------------------------------------------------------------------------------------------------------
# Ablage der Pläne/Protokolle: Protokolle\<Ordnername>_<Kennung>\
# ----------------------------------------------------------------------------------------------------------------
def ablage(wurzel):
    wurzel = os.path.abspath(wurzel)
    name = re.sub(r"[^\w\-]+", "_", os.path.basename(wurzel.rstrip("\\/")) or "Laufwerk").strip("_")[:40]
    kennung = hashlib.md5(os.path.normcase(wurzel).encode()).hexdigest()[:8]
    pfad = os.path.join(PROTOKOLL_WURZEL, f"{name}_{kennung}")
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
    neu = re.sub(r"\s+", "_", ohne_zaehler.strip())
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


def plane(wurzel):
    zeilen, konflikte = [], []
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))]
        belegt = {d.lower() for d in dateien}
        kandidaten = []
        for d in sorted(dateien):
            basis, ext = os.path.splitext(d)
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
    print(f"Umzubenennen: {len(zeilen)} Bild-/Videodateien")
    k = [z for z in zeilen if "existiert" in z["Grund"]]
    if k:
        print(f"  davon {len(k)} mit Zähler, weil der Name schon existiert"
              f" ({sum(1 for z in k if z['Duplikat'])} davon bytegleiche Duplikate)")
    for z in zeilen[:12]:
        print(f"    {z['Alt']}  ->  {z['Neu']}")
    if len(zeilen) > 12:
        print(f"    ... {len(zeilen) - 12} weitere")
    if konflikte:
        ident = sum(1 for z in konflikte if z["Ergebnis"].startswith("identisch"))
        print(f"Sync-Konfliktkopien (werden NICHT umbenannt): {len(konflikte)} - {ident} identisch mit Original")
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


def los(wurzel):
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
    print(f"\nUmbenannt: {len(erledigt)} | Fehler: {len(fehler)} | KI-Protokoll-Einträge umgestellt: {umgestellt}")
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
            os.rename(neu, alt)
            # umgekehrte Richtung: im KI-Protokoll wird der jetzige (neue) Name wieder zum alten
            zurueck_ok.append({"Ordner": z["Ordner"], "Alt": z["Neu"], "Neu": z["Alt"]})
        else:
            print("  übersprungen:", neu, "(alter Name inzwischen belegt)" if os.path.exists(alt) else "(Datei fehlt)")
            uebersprungen.append(z)
    print(f"Zurückbenannt: {len(zurueck_ok)} von {len(eintraege)}")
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
    if uebersprungen:
        # Rest bleibt im Rückgängig-Protokoll: "Letzte Umbenennung rückgängig" versucht ihn später erneut
        schreibe(log, list(reversed(uebersprungen)), ["Ordner", "Neu", "Alt"])
        print(f"  HINWEIS: {len(uebersprungen)} Datei(en) übersprungen - ihre KI-Protokoll-Einträge bleiben beim "
              f"neuen Namen. Nach dem Freimachen des alten Namens erneut rückgängig machen.")
    else:
        os.replace(log, log[:-4] + "_zurueckgenommen.csv")   # nicht versehentlich doppelt zurücknehmen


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
