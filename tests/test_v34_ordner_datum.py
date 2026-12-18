# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 141/142: „Ordner bereinigen“ - reine Kameranamen nach Aufnahmedatum umbenennen (nur Einzelfotos jpg/jpeg/
# heic, keine Serien-/Live-Fotos, eigene Namen bleiben) und lose Fotos nach JJJJ\MM einsortieren (Videos nach
# Videos\JJJJ\MM, ohne Datum bleibt liegen, Ordner mit eigenem Namen unverändert); Ausführen und Rückgängig.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def leer(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    open(pfad, "wb").close()


def anders(pfad):
    """Schritt 382: Datei mit eigenem Inhalt - ein gleichnamiges leeres Foto wäre sonst ein byte-gleiches Duplikat."""
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(b"schon vorher da")


DATEN = {}                                   # Dateiname (klein) -> (datum, serie, live)
def leser(pfade):
    erg = {}
    for p in pfade:
        d = DATEN.get(os.path.basename(p).lower(), (None, False, False))
        erg[os.path.normcase(os.path.abspath(p))] = {"datum": d[0], "serie": d[1], "live": d[2]}
    return erg


alt = (db.DATUM_LESER, db.NACH_DATUM_UMBENENNEN, db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN)
db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN = leser, tempfile.mkdtemp(), False
still = contextlib.redirect_stdout(io.StringIO())
try:
    print("1) Kameranamen erkennen")
    for n in ("IMG_4201", "img_4201", "DSC_1234", "DSC01234", "DSCF0042", "DSCN1234", "P1010001", "GOPR0012", "_MG_1234"):
        check(f"{n} ist ein Kameraname", db.KAMERA_NAME.fullmatch(n) is not None)
    for n in ("IMG_E4201", "IMG_20230319_075421", "Urlaub_Kreta_12", "Grossglockner_029", "IMG_4201_1", "IMG 4201"):
        check(f"{n} ist KEIN Kameraname", db.KAMERA_NAME.fullmatch(n) is None)

    print("2) Plan: nach Aufnahmedatum umbenennen")
    w = tempfile.mkdtemp()
    for n in ("IMG_4201.jpg", "IMG_4202.JPG", "IMG_4203.heic", "IMG_4204.jpg", "IMG_4204.MOV", "IMG_4205.jpg",
              "IMG_4206.jpg", "IMG_4207.jpg", "IMG_4208.jpg", "IMG_4209.png", "Urlaub_12.jpg",
              "IMG_20230319_075421.jpg"):
        leer(os.path.join(w, n))
    leer(os.path.join(w, "Sub", "DSC_0001.jpg"))
    DATEN.update({"img_4201.jpg": ("2023:03:19 07:54:21", False, False),     # gleiches Datum wie vorhandene Datei
                  "img_4202.jpg": ("2023:03:19 08:00:00", False, False),
                  "img_4203.heic": ("2023:03:20 10:11:12", False, False),
                  "img_4204.jpg": ("2023:03:21 10:00:00", False, False),     # Live-Foto (MOV daneben)
                  "img_4205.jpg": ("2023:03:21 11:00:00", True, False),      # Serienbild (BurstUUID)
                  "img_4206.jpg": ("2023:03:21 12:00:00", False, True),      # Live (ContentIdentifier)
                  "img_4207.jpg": ("2023:03:22 09:09:09", False, False),     # zwei in derselben Sekunde
                  "img_4208.jpg": ("2023:03:22 09:09:09", False, False),
                  "img_4209.png": ("2023:03:22 10:00:00", False, False),     # PNG: nicht dabei
                  "dsc_0001.jpg": ("2021:07:01 12:30:00", False, False)})
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        plan = db.erstelle_plan(w)
    neu = {z["Alt"]: z["Neu"] for z in plan}
    check("IMG_4202.JPG -> IMG_20230319_080000.JPG (Endung bleibt)", neu.get("IMG_4202.JPG") == "IMG_20230319_080000.JPG", neu)
    check("HEIC geht mit", neu.get("IMG_4203.heic") == "IMG_20230320_101112.heic", neu)
    check("Name schon belegt -> „_1“", neu.get("IMG_4201.jpg") == "IMG_20230319_075421_1.jpg", neu)
    check("Unterordner mit", neu.get("DSC_0001.jpg") == "IMG_20210701_123000.jpg", neu)
    check("Grund „nach Aufnahmedatum“", all(z["Grund"].startswith("nach Aufnahmedatum") for z in plan), plan)
    for n in ("IMG_4204.jpg", "IMG_4205.jpg", "IMG_4206.jpg", "IMG_4207.jpg", "IMG_4208.jpg", "IMG_4209.png",
              "Urlaub_12.jpg", "IMG_20230319_075421.jpg", "IMG_4204.MOV"):
        check(f"{n} bleibt unverändert", n not in neu)
    uebrig = {z["Datei"]: z["Grund"] for z in db.lies(db.uebrig_datei(w))}
    check("Liste: Live-Foto (MOV daneben)", uebrig.get("IMG_4204.jpg", "").startswith("Live-Foto"), uebrig)
    check("Liste: Serienbild", uebrig.get("IMG_4205.jpg") == "Serienbild", uebrig)
    check("Liste: Live-Foto (Kennung)", uebrig.get("IMG_4206.jpg") == "Live-Foto", uebrig)
    check("Liste: gleiche Sekunde = Serienbild", uebrig.get("IMG_4207.jpg", "").startswith("Serienbild (mehrere"), uebrig)
    check("Ausgabe nennt Anzahl und Liste", "Nach Aufnahmedatum umbenannt werden: 4" in aus.getvalue()
          and "Nicht nach Datum umbenannt: 5" in aus.getvalue(), aus.getvalue())
    DATEN["img_4202.jpg"] = (None, False, False)
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_plan(w)
    check("Ohne Aufnahmedatum: Name bleibt, steht in der Liste", "IMG_4202.JPG" not in {z["Alt"] for z in plan}
          and any(z["Grund"] == "kein Aufnahmedatum" for z in db.lies(db.uebrig_datei(w))))
    db.NACH_DATUM_UMBENENNEN = False
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_plan(w)
    check("Häkchen aus: keine Datum-Umbenennung", not plan, plan)
    check("Schritt 204: Häkchen aus: alte Liste „Nicht umbenannt“ entfernt", not os.path.exists(db.uebrig_datei(w)))

    print("3) Umbenennen ausführen und rückgängig")
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()):
        db.erstelle_plan(w)
        db.los(w)
    check("Umbenannt", os.path.isfile(os.path.join(w, "IMG_20230320_101112.heic"))
          and not os.path.exists(os.path.join(w, "IMG_4203.heic")))
    with contextlib.redirect_stdout(io.StringIO()):
        db.zurueck(w)
    check("Rückgängig: alter Name zurück", os.path.isfile(os.path.join(w, "IMG_4203.heic")))
    db.NACH_DATUM_UMBENENNEN = False

    print("4) Ordnerstruktur bauen (JJJJ\\MM)")
    w2 = tempfile.mkdtemp()
    for n in ("IMG_20230319_075421.jpg", "a.jpg", "b.jpg", "film.mp4", "ohne.jpg", "notiz.txt"):
        leer(os.path.join(w2, n))
    leer(os.path.join(w2, "2016-06-18 Großglockner", "c.jpg"))
    anders(os.path.join(w2, "2023", "03", "a.jpg"))                               # Ziel schon belegt
    prot = os.path.join(w2, db.PROTOKOLL)
    json.dump({"a.jpg": {"subject": ["X"]}}, open(prot, "w", encoding="utf-8"))
    DATEN.update({"img_20230319_075421.jpg": ("2023:03:19 07:54:21", False, False),
                  "a.jpg": ("2023:03:25 10:00:00", False, False), "b.jpg": ("2022:12:31 23:59:59", False, False),
                  "film.mp4": ("2023:04:01 10:00:00", False, False), "c.jpg": ("2016:06:18 10:00:00", False, False)})
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        plan = db.erstelle_einsortier_plan(w2)
    neu = {z["Alt"]: z["Neu"] for z in plan}
    check("Foto nach 2023\\03", neu.get("IMG_20230319_075421.jpg") == os.path.join("2023", "03", "IMG_20230319_075421.jpg"), neu)
    check("Dezember nach 2022\\12", neu.get("b.jpg") == os.path.join("2022", "12", "b.jpg"), neu)
    check("Name im Ziel belegt -> „_1“", neu.get("a.jpg") == os.path.join("2023", "03", "a_1.jpg"), neu)
    check("Video nach 2023\\04\\Videos (bei den Fotos seines Monats)",
          neu.get("film.mp4") == os.path.join("2023", "04", "Videos", "film.mp4"), neu)
    check("Ausgabe nennt „Jahr\\Monat\\Videos“", "davon 1 Video nach „Jahr\\Monat\\Videos“" in aus.getvalue(),
          aus.getvalue())
    check("Ohne Datum bleibt liegen", "ohne.jpg" not in neu
          and any(z["Datei"] == "ohne.jpg" for z in db.lies(db.uebrig_datei(w2))))
    check("Andere Dateien und Ordner mit eigenem Namen bleiben", "notiz.txt" not in neu and "c.jpg" not in neu, neu)
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        db.los(w2)
    check("Verschoben", os.path.isfile(os.path.join(w2, "2022", "12", "b.jpg"))
          and os.path.isfile(os.path.join(w2, "2023", "04", "Videos", "film.mp4")))
    # Schritt 265: Ordnerstruktur benennt nicht um - „Einsortiert“ statt „Umbenannt“, Videos getrennt gezählt
    check("Ausgabe: „Einsortiert: 4“, davon Videos, kein „Umbenannt“",
          "Einsortiert: 4" in aus.getvalue() and "davon Videos: 1" in aus.getvalue()
          and "Umbenannt" not in aus.getvalue() and "davon Fotos" not in aus.getvalue(), aus.getvalue())
    check("Ist Struktur-Plan erkannt, Umbenennungsplan nicht",
          db.ist_struktur_plan([{"Alt": "a.jpg", "Neu": "2023\\03\\a_1.jpg", "Grund": "einsortiert nach 2023\\03; x"}])
          and not db.ist_struktur_plan([{"Alt": "a b.jpg", "Neu": "a_b.jpg", "Grund": "Leerzeichen"}])
          and not db.ist_struktur_plan([]))
    import gui_texte as _gt
    _z = _gt.umbenennen_zusammenfassung("", {"art": "vorgang_ergebnis", "vorgang": "einsortieren", "anzahl": 141,
                                              "fehler": 1, "rest": "x"})
    check("Oberfläche: „Einsortieren abgeschlossen - 1 Datei konnte nicht einsortiert werden“",
          _z and "Einsortieren abgeschlossen" in _z[0][0][0] and "einsortiert werden" in _z[0][0][0]
          and _z[1][0][0] == "Einsortiert: 141", _z)
    k = json.load(open(prot, encoding="utf-8"))
    check("KI-Protokoll auf den neuen Pfad umgestellt", os.path.normcase(os.path.join("2023", "03", "a_1.jpg")) in k, k)
    with contextlib.redirect_stdout(io.StringIO()):
        db.zurueck(w2)
    check("Rückgängig: Fotos wieder lose", all(os.path.isfile(os.path.join(w2, n))
                                                 for n in ("a.jpg", "b.jpg", "film.mp4", "IMG_20230319_075421.jpg")))
    check("Leere Jahr-/Monats- und Videoordner entfernt", not os.path.exists(os.path.join(w2, "2022"))
          and not os.path.exists(os.path.join(w2, "2023", "04")))
    check("Vorher vorhandener Ordner mit Inhalt bleibt", os.path.isfile(os.path.join(w2, "2023", "03", "a.jpg")))
    check("KI-Protokoll zurückgestellt", "a.jpg" in json.load(open(prot, encoding="utf-8")))

    print("5) Umbau-Schritt 4: Live-Fotos beim Einsortieren nicht trennen, Videos „nicht anfassen“")
    w3 = tempfile.mkdtemp()
    for n in ("IMG_4301.HEIC", "IMG_4301.MOV", "IMG_4302.jpg", "IMG_4302.mov", "clip.mp4", "ohne.heic", "ohne.mov"):
        leer(os.path.join(w3, n))
    anders(os.path.join(w3, "2023", "05", "IMG_4302.jpg"))                     # Zielname des Fotos belegt
    DATEN.update({"img_4301.heic": ("2023:05:01 10:00:00", False, True),
                  "img_4301.mov": ("2023:05:01 08:00:00", False, False),          # Video-Zeit (UTC) anders
                  "img_4302.jpg": ("2023:05:02 10:00:00", False, False),
                  "img_4302.mov": ("2023:06:30 10:00:00", False, False),          # sogar anderer Monat
                  "clip.mp4": ("2023:05:03 10:00:00", False, False), "ohne.heic": (None, False, False),
                  "ohne.mov": ("2023:05:04 10:00:00", False, False)})
    with contextlib.redirect_stdout(io.StringIO()):
        neu = {z["Alt"]: z["Neu"] for z in db.erstelle_einsortier_plan(w3)}
    check("Live-Foto: Video im selben Monatsordner wie das Foto (nicht in „Videos“)",
          neu.get("IMG_4301.HEIC") == os.path.join("2023", "05", "IMG_4301.HEIC")
          and neu.get("IMG_4301.MOV") == os.path.join("2023", "05", "IMG_4301.MOV"), neu)
    check("Live-Foto: Video folgt dem Foto auch in anderen Monat und bekommt denselben Namen („_1“)",
          neu.get("IMG_4302.jpg") == os.path.join("2023", "05", "IMG_4302_1.jpg")
          and neu.get("IMG_4302.mov") == os.path.join("2023", "05", "IMG_4302_1.mov"), neu)
    check("Foto ohne Aufnahmedatum: sein Video bleibt auch liegen", "ohne.heic" not in neu and "ohne.mov" not in neu
          and any(z["Datei"] == "ohne.mov" and z["Grund"].startswith("Live-Foto")
                  for z in db.lies(db.uebrig_datei(w3))), neu)
    check("Loses Video weiterhin nach „Monat\\Videos“", neu.get("clip.mp4") == os.path.join("2023", "05", "Videos",
                                                                                          "clip.mp4"), neu)
    db.EINSORTIEREN_VIDEOS = False
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            neu = {z["Alt"]: z["Neu"] for z in db.erstelle_einsortier_plan(w3)}
    finally:
        db.EINSORTIEREN_VIDEOS = True
    check("„Videos: nicht anfassen“: loses Video bleibt, Video des Live-Fotos geht trotzdem mit",
          "clip.mp4" not in neu and neu.get("IMG_4301.MOV") == os.path.join("2023", "05", "IMG_4301.MOV"), neu)

    print("6) Umbau-Schritt 4: „Kameraname Kopie.jpg“ folgt seinem Original")
    w4 = tempfile.mkdtemp()
    for n in ("DSC08425.jpg", "DSC08425 - Kopie.jpg", "DSC08425 Kopie.JPG", "DSC08426.jpg", "DSC08426 - Kopie.jpg",
              "DSC08427 - Kopie.jpg", "Urlaub - Kopie.jpg"):
        leer(os.path.join(w4, n))
    DATEN.update({"dsc08425.jpg": ("2023:03:19 07:54:21", False, False),
                  "dsc08425 - kopie.jpg": ("2023:03:19 07:54:21", False, False),   # gleiche Sekunde: KEIN Serienbild
                  "dsc08425 kopie.jpg": ("2023:03:19 07:54:21", False, False),
                  "dsc08426.jpg": ("2023:03:20 10:00:00", True, False),            # Original ist Serienbild
                  "dsc08426 - kopie.jpg": ("2023:03:20 10:00:00", True, False),
                  "dsc08427 - kopie.jpg": ("2023:03:21 11:00:00", False, False)})  # Original fehlt
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()):
        neu = {z["Alt"]: z["Neu"] for z in db.erstelle_plan(w4)}
    db.NACH_DATUM_UMBENENNEN = False
    check("Original nach Datum, Kopien folgen mit „_Kopie“ (zweite „_Kopie_1“)",
          neu.get("DSC08425.jpg") == "IMG_20230319_075421.jpg"
          and neu.get("DSC08425 - Kopie.jpg") == "IMG_20230319_075421_Kopie.jpg"
          and neu.get("DSC08425 Kopie.JPG") == "IMG_20230319_075421_Kopie_1.JPG", neu)
    uebrig = {z["Datei"]: z["Grund"] for z in db.lies(db.uebrig_datei(w4))}
    check("Original wird nicht umbenannt (Serienbild): Kopie bleibt auch, mit Grund",
          neu.get("DSC08426 - Kopie.jpg") == "DSC08426-Kopie.jpg"          # nur die übliche Leerzeichen-Regel
          and uebrig.get("DSC08426 - Kopie.jpg", "").startswith("Kopie (Original"),
          (neu, uebrig))
    check("Kopie ohne Original: nach eigenem Aufnahmedatum mit „_Kopie“",
          neu.get("DSC08427 - Kopie.jpg") == "IMG_20230321_110000_Kopie.jpg", neu)
    check("Eigener Name mit „Kopie“ bleibt (nur Leerzeichen bereinigt)", neu.get("Urlaub - Kopie.jpg") == "Urlaub-Kopie.jpg",
          neu)

    print("7) Schritt 203: Kameraname mit Sync-Konfliktkopie daneben behält seinen Namen")
    w5 = tempfile.mkdtemp()
    for n in ("DSCF2986.JPG", "DSCF2986 (# Name clash 2026-01-16 abc #).JPG", "DSCF2986 - Kopie.JPG", "DSCF2987.JPG"):
        leer(os.path.join(w5, n))
    DATEN.update({"dscf2986.jpg": ("2017:07:27 17:03:11", False, False),
                  "dscf2986 - kopie.jpg": ("2017:07:27 17:03:11", False, False),
                  "dscf2987.jpg": ("2017:07:27 17:03:15", False, False)})
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_plan(w5)
    db.NACH_DATUM_UMBENENNEN = False
    neu = {z["Alt"]: z["Neu"] for z in plan}
    uebrig = {z["Datei"]: z["Grund"] for z in db.lies(db.uebrig_datei(w5))}
    check("Original mit Konfliktkopie bleibt, steht mit Grund in der Liste", "DSCF2986.JPG" not in neu
          and uebrig.get("DSCF2986.JPG", "").startswith("Konfliktkopie daneben"), (neu, uebrig))
    check("Seine „Kopie“ folgt ihm (bleibt bis auf die Leerzeichen-Regel)",
          neu.get("DSCF2986 - Kopie.JPG") == "DSCF2986-Kopie.JPG"
          and uebrig.get("DSCF2986 - Kopie.JPG", "").startswith("Kopie (Original"), (neu, uebrig))
    check("Konfliktkopie selbst bleibt, Foto ohne Konfliktkopie wird umbenannt",
          not any("Name clash" in a for a in neu) and neu.get("DSCF2987.JPG") == "IMG_20170727_170315.JPG", neu)
finally:
    db.DATUM_LESER, db.NACH_DATUM_UMBENENNEN, db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN = alt

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
