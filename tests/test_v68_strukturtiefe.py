# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 264 (Nutzer 05.12.2026): „Ordnerstruktur bauen“ ordnet auch vorhandene Datumsordner (JJJJ, darin MM, darin
# TT, je mit „Videos“) in die gewählte Tiefe um - nur wenn Ordnername und Aufnahmedaten zusammenpassen; eigene Ordner
# bleiben. Dazu aus der Erprobung: leere Datumsordner trotz OneDrive-Schreibschutz entfernen, Rückgängig legt sie wieder
# an und hängt nicht mehr an Dateien, die ein späteres Rückgängig schon zurückgeholt hat, richtige Zählung Fotos/Videos,
# gesperrte Dateien beim Speichern erneut versuchen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, stat, tempfile, importlib.util, contextlib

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


DATEN = {}                           # Dateiname (klein) -> Aufnahmedatum


def leser(pfade):
    return {os.path.normcase(os.path.abspath(p)): {"datum": DATEN.get(os.path.basename(p).lower()), "serie": False,
                                                    "live": False} for p in pfade}


def still(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        erg = f(*a)
    return erg, aus.getvalue()


def dateien(w):
    """Alle Fotos/Videos relativ zu w (ohne Protokolle/Berichte)."""
    erg = set()
    for o, _, ds in os.walk(w):
        for d in ds:
            if os.path.splitext(d)[1].lower() in db.BILD_VIDEO:
                erg.add(os.path.relpath(os.path.join(o, d), w))
    return erg


alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.ERSETZEN_PAUSE)
db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.ERSETZEN_PAUSE = leser, tempfile.mkdtemp(), 0
J = os.path.join
try:
    print("1) Datumsordner nach dem Namen")
    w = tempfile.mkdtemp()
    for o in ("2026\\11\\06\\Videos", "2026\\Videos", "2026\\Urlaub\\03", "2026\\13", "2026\\11\\32", "08", "1850",
              "2016-06-18 Musterdorf", "Videos"):
        os.makedirs(J(w, o))
    d = db.datum_ordner(w)
    rel = {os.path.relpath(p, w): v for p, v in d.items()}
    check("erkannt: 2026, 2026\\Videos, 2026\\11, 2026\\11\\06 samt Videos",
          rel == {"2026": ("2026", None, None), "2026\\Videos": ("2026", None, None), "2026\\11": ("2026", "11", None),
                  "2026\\11\\06": ("2026", "11", "06"), "2026\\11\\06\\Videos": ("2026", "11", "06")}, rel)
    check("eigene Ordner: 08 direkt im Bilderordner, 2026\\Urlaub(\\03), 13. Monat, 32. Tag, 1850, Videos oben",
          not any(k in rel for k in ("08", "2026\\Urlaub", "2026\\Urlaub\\03", "2026\\13", "2026\\11\\32", "1850",
                                     "Videos", "2016-06-18 Musterdorf")))
    check("ist_datum_pfad", db.ist_datum_pfad(J(w, "2026", "11", "06", "Videos"), w)
          and not db.ist_datum_pfad(J(w, "2026", "Urlaub"), w) and not db.ist_datum_pfad(J(w, "08"), w)
          and not db.ist_datum_pfad(w, w))

    print("2) Tiefe wechseln JJJJ -> JJJJ\\MM\\TT, mit Plausibilitätsprüfung")
    DATEN.clear()
    DATEN.update({"a.jpg": "2026:11:06 10:00:00", "b.jpg": "2026:11:06 11:00:00", "c.jpg": "2026:12:01 09:00:00",
                  "lose.jpg": "2025:03:04 08:00:00", "film.mp4": "2026:11:06 12:00:00",
                  "img_1.heic": "2026:12:01 10:00:00", "img_1.mov": "2026:12:01 10:00:00",
                  "scan1.jpg": "2015:05:05 10:00:00", "scan2.jpg": "2015:05:06 10:00:00",
                  "scan3.jpg": "2015:05:07 10:00:00", "urlaub.jpg": "2026:08:01 10:00:00",
                  "aus11.jpg": "2026:11:20 10:00:00", "aus11b.jpg": "2026:11:21 10:00:00",
                  "aus11c.jpg": "2026:11:22 10:00:00", "aus11d.jpg": "2026:11:23 10:00:00",
                  "ausreisser.jpg": "2026:12:24 10:00:00"})
    w = tempfile.mkdtemp()
    for p in ("2026\\a.jpg", "2026\\b.jpg", "2026\\c.jpg", "2026\\Videos\\film.mp4", "2026\\img_1.heic",
              "2026\\img_1.mov", "2026\\ohne.jpg", "lose.jpg",
              "2020\\scan1.jpg", "2020\\scan2.jpg", "2020\\scan3.jpg",          # Name passt nicht -> bleibt
              "2026\\Urlaub\\urlaub.jpg",                                       # eigener Ordner -> bleibt
              "2026\\11\\aus11.jpg", "2026\\11\\aus11b.jpg", "2026\\11\\aus11c.jpg", "2026\\11\\aus11d.jpg",
              "2026\\11\\ausreisser.jpg"):                                      # 1 von 5 passt nicht -> bleibt
        leer(J(w, p))
    db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS = "tag", True
    plan, aus = still(db.erstelle_einsortier_plan, w)
    neu = {z["Alt"]: z["Neu"] for z in plan}
    soll = {"lose.jpg": "2025\\03\\04\\lose.jpg", "2026\\a.jpg": "2026\\11\\06\\a.jpg",
            "2026\\b.jpg": "2026\\11\\06\\b.jpg", "2026\\c.jpg": "2026\\12\\01\\c.jpg",
            "2026\\Videos\\film.mp4": "2026\\11\\06\\Videos\\film.mp4",
            "2026\\img_1.heic": "2026\\12\\01\\img_1.heic", "2026\\img_1.mov": "2026\\12\\01\\img_1.mov",
            "2026\\11\\aus11.jpg": "2026\\11\\20\\aus11.jpg", "2026\\11\\aus11b.jpg": "2026\\11\\21\\aus11b.jpg",
            "2026\\11\\aus11c.jpg": "2026\\11\\22\\aus11c.jpg", "2026\\11\\aus11d.jpg": "2026\\11\\23\\aus11d.jpg"}
    check("Plan: lose + aus Datumsordnern in Tagesordner, Video nach …\\Videos, Live-Video beim Foto", neu == soll, neu)
    check("2020 mit Fotos von 2015 bleibt (wie ein eigener Ordner) und wird genannt",
          not any(k.startswith("2020") for k in neu)
          and db.LETZTE_DATUM_ORDNER == [{"Ordner": "2020", "passend": 0, "gesamt": 3}]
          and "„2020“ bleibt unverändert" in aus and "0 von 3" in aus, (db.LETZTE_DATUM_ORDNER, aus))
    check("eigener Ordner 2026\\Urlaub bleibt", not any("Urlaub" in k for k in neu))
    check("Ausreißer in 2026\\11 bleibt liegen, steht in Schritt 2 (Art datum_ordner)",
          "2026\\11\\ausreisser.jpg" not in neu
          and [(os.path.relpath(u["Ordner"], w), u["Datei"], u["Art"]) for u in db.LETZTE_UEBRIG
               if u["Art"] == "datum_ordner"] == [("2026\\11", "ausreisser.jpg", "datum_ordner")], db.LETZTE_UEBRIG)
    check("ohne Datum im Datumsordner: bleibt still liegen", "2026\\ohne.jpg" not in neu
          and not any(u["Datei"] == "ohne.jpg" for u in db.LETZTE_UEBRIG))
    check("Grund nennt die Herkunft", any(z["Grund"] == "umgeordnet von 2026 nach 2026\\11\\06" for z in plan)
          and any(z["Grund"] == "einsortiert nach 2025\\03\\04" for z in plan), [z["Grund"] for z in plan])
    check("Ausgabe zählt die umgeordneten", "Einzusortieren: 11 Dateien nach Jahr\\Monat\\Tag" in aus
          and "davon 10 aus Datumsordnern umgeordnet" in aus, aus)

    _, aus = still(db.los, w)
    check("ausgeführt: alles am Ziel", all(os.path.isfile(J(w, p)) for p in soll.values()))
    check("leer gewordenes 2026\\Videos entfernt, 2026\\11 (Ausreißer) und 2026 bleiben",
          not os.path.exists(J(w, "2026", "Videos")) and os.path.isfile(J(w, "2026", "11", "ausreisser.jpg"))
          and os.path.isfile(J(w, "2026", "ohne.jpg")))
    check("eigene Ordner unberührt", os.path.isfile(J(w, "2020", "scan1.jpg"))
          and os.path.isfile(J(w, "2026", "Urlaub", "urlaub.jpg")))

    print("3) zurück auf JJJJ\\MM (gröber)")
    db.EINSORTIEREN_TIEFE = "monat"
    plan, _ = still(db.erstelle_einsortier_plan, w)
    neu = {z["Alt"]: z["Neu"] for z in plan}
    check("Tagesordner -> Monatsordner, 2026\\ohne.jpg/2020/Urlaub bleiben",
          neu.get("2026\\11\\06\\a.jpg") == "2026\\11\\a.jpg"
          and neu.get("2026\\11\\06\\Videos\\film.mp4") == "2026\\11\\Videos\\film.mp4"
          and neu.get("2025\\03\\04\\lose.jpg") == "2025\\03\\lose.jpg"
          and not any(k.startswith(("2020", "2026\\Urlaub")) or k == "2026\\ohne.jpg" for k in neu), neu)
    check("schon richtig liegende (2026\\11\\ausreisser.jpg ist Dez. -> bleibt) nicht im Plan",
          "2026\\11\\ausreisser.jpg" not in neu)
    vorher = dateien(w)
    import time; time.sleep(1.1)                          # eigenes Rückgängig-Protokoll (Name nach Sekunden)
    still(db.los, w)
    check("leere Tagesordner entfernt", not os.path.exists(J(w, "2026", "11", "06"))
          and not os.path.exists(J(w, "2025", "03", "04")) and os.path.isfile(J(w, "2026", "11", "a.jpg")))
    _, aus = still(db.zurueck, w)
    check("Rückgängig legt die Tagesordner wieder an", dateien(w) == vorher, sorted(dateien(w) ^ vorher))
    check("Zählung: Fotos und Videos getrennt",
          "davon 9 Fotos an ihren alten Ort zurückgeholt" in aus and "davon 2 Videos an ihren alten Ort" in aus, aus)

    print("4) Schreibgeschützter leerer Ordner (OneDrive)")
    w2 = tempfile.mkdtemp()
    os.makedirs(J(w2, "2026", "11", "06"))
    os.chmod(J(w2, "2026", "11", "06"), stat.S_IREAD)
    db.entferne_leere_ordner(J(w2, "2026", "11", "06"), w2)
    check("Schreibschutz aufgehoben, Kette bis unter den Bilderordner entfernt",
          not os.path.exists(J(w2, "2026")) and os.path.isdir(w2), os.listdir(w2))
    os.makedirs(J(w2, "2026", "Musterdorf"))
    db.entferne_leere_ordner(J(w2, "2026", "Musterdorf"), w2, nur_datum=True)
    check("nur_datum: eigener Ordner bleibt", os.path.isdir(J(w2, "2026", "Musterdorf")))
    leer(J(w2, "2027", "x.jpg"))
    db.entferne_leere_ordner(J(w2, "2027"), w2)
    check("Ordner mit Inhalt bleibt", os.path.isfile(J(w2, "2027", "x.jpg")))

    print("5) Rückgängig hängt nicht mehr fest (Erprobung 05.12.2026)")
    DATEN.clear()
    DATEN.update({"x.jpg": "2026:11:06 10:00:00", "y.jpg": "2026:11:07 10:00:00"})
    w3 = tempfile.mkdtemp()
    leer(J(w3, "x.jpg")); leer(J(w3, "y.jpg"))
    db.EINSORTIEREN_TIEFE = "tag"
    still(db.erstelle_einsortier_plan, w3); still(db.los, w3)                  # Lauf A: x, y -> Tagesordner
    os.rename(J(w3, "2026", "11", "06", "x.jpg"), J(w3, "x.jpg"))             # x kommt von außen zurück
    time.sleep(1.1)                                                           # Protokollname nach Sekunden
    still(db.erstelle_einsortier_plan, w3); still(db.los, w3)                  # Lauf B: nur x
    still(db.zurueck, w3)                                                      # B zurück: x wieder lose
    _, aus = still(db.zurueck, w3)                                             # A zurück: x liegt schon da
    ablage = db.ablage(w3)
    offen = [f for f in os.listdir(ablage) if f.startswith("Rueckgaengig_") and "_zurueckgenommen" not in f]
    check("Lauf A erledigt: x als „schon am alten Platz“, y zurück, kein offenes Protokoll mehr",
          os.path.isfile(J(w3, "x.jpg")) and os.path.isfile(J(w3, "y.jpg")) and not offen
          and "1 Datei lag schon wieder am alten Platz" in aus and "übersprungen" not in aus, (offen, aus))
    check("leere Tagesordner auch dabei entfernt", not os.path.exists(J(w3, "2026")), os.listdir(w3))
    # ohne späteres Rückgängig bleibt es vorsichtig: Datei fehlt -> „Datei fehlt“ statt „alter Name belegt“
    w4 = tempfile.mkdtemp()
    leer(J(w4, "x.jpg"))
    still(db.erstelle_einsortier_plan, w4); still(db.los, w4)
    os.remove(J(w4, "2026", "11", "06", "x.jpg")); leer(J(w4, "x.jpg"))       # fremde Datei unter dem alten Namen
    _, aus = still(db.zurueck, w4)
    # Schritt 515 (Code-Prüfung 514, F2): der Eintrag fällt aus dem Protokoll - für die fehlende Datei ist nie mehr etwas
    # zurückzuholen (vorher blieb er stehen und jeder weitere Klick hing an diesem Protokoll fest). Vorsichtig bleibt es
    # trotzdem: die fremde Datei wird nicht angefasst und das KI-Protokoll nicht auf sie umgestellt
    check("fremde Datei am alten Platz: Grund „Datei fehlt“, Protokoll erledigt, Datei bleibt", "Datei fehlt" in aus
          and db.letztes_log(w4) is None and os.path.isfile(J(w4, "x.jpg")), aus)

    print("6) KI-Protokoll beim Umordnen")
    DATEN.clear()
    DATEN.update({"k.jpg": "2026:11:06 10:00:00"})
    w5 = tempfile.mkdtemp()
    leer(J(w5, "2026", "11", "06", "k.jpg"))
    for p, inhalt in ((J(w5, db.PROTOKOLL), {}), (J(w5, "2026", "11", "06", db.PROTOKOLL), {"k.jpg": {"tags": ["Luna"]}})):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(inhalt, f)
    db.EINSORTIEREN_TIEFE = "monat"
    still(db.erstelle_einsortier_plan, w5); still(db.los, w5)
    oben = json.load(open(J(w5, db.PROTOKOLL), encoding="utf-8"))
    unten = json.load(open(J(w5, "2026", "11", "06", db.PROTOKOLL), encoding="utf-8"))
    check("Eintrag zieht ins Protokoll über dem neuen Ort (kein „..\\k.jpg“)",
          oben == {os.path.normcase("2026\\11\\k.jpg"): {"tags": ["Luna"]}} and unten == {}, (oben, unten))
    check("Tagesordner mit Protokoll bleibt (nicht leer)", os.path.isdir(J(w5, "2026", "11", "06")))

    print("7) Gesperrte Datei beim Speichern")
    echt, versuche = os.replace, []

    def zickig(a, b):
        versuche.append(b)
        if len(versuche) < 3:
            raise PermissionError(5, "Zugriff verweigert")
        return echt(a, b)
    w6 = tempfile.mkdtemp()
    ziel = J(w6, "liste.json")
    open(ziel + ".tmp", "w").close()
    os.replace = zickig
    try:
        db.ersetze_sicher(ziel + ".tmp", ziel)
    finally:
        os.replace = echt
    check("dritter Versuch klappt", len(versuche) == 3 and os.path.isfile(ziel) and not os.path.exists(ziel + ".tmp"))
    versuche.clear()
    open(ziel + ".tmp", "w").close()
    os.replace = lambda a, b: (_ for _ in ()).throw(PermissionError(5, "Zugriff verweigert"))
    try:
        try:
            db.ersetze_sicher(ziel + ".tmp", ziel)
            gemeldet = False
        except PermissionError:
            gemeldet = True
    finally:
        os.replace = echt
    check("dauerhaft gesperrt: Fehler wird gemeldet, keine .tmp bleibt", gemeldet and not os.path.exists(ziel + ".tmp"))

    print("7b) Schritt 266: Verschieben einer kurz geöffneten Datei (WinError 32) wird erneut versucht")
    echt_rename = os.rename
    w7 = tempfile.mkdtemp()
    open(J(w7, "a.jpg"), "w").close()
    open(J(w7, "b.jpg"), "w").close()
    DATEN.update({"a.jpg": "2026:11:27 16:46:48", "b.jpg": "2026:11:27 16:47:00"})
    db.DATUM_LESER, db.EINSORTIEREN_TIEFE = leser, "tag"
    with contextlib.redirect_stdout(io.StringIO()):
        db.erstelle_einsortier_plan(w7)
    gesperrt = []

    def geoeffnet(a, b):
        if os.path.basename(a) == "a.jpg" and len(gesperrt) < 2:
            gesperrt.append(a)
            raise PermissionError(13, "Der Prozess kann nicht auf die Datei zugreifen", a, 32)
        return echt_rename(a, b)
    os.rename = geoeffnet
    try:
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            db.los(w7)
    finally:
        os.rename = echt_rename
    check("kurz geöffnete Datei landet nach zwei Fehlversuchen doch im Tagesordner, kein Fehler",
          len(gesperrt) == 2 and os.path.isfile(J(w7, "2026", "11", "27", "a.jpg"))
          and os.path.isfile(J(w7, "2026", "11", "27", "b.jpg")) and "Fehler: 0" in aus.getvalue(), aus.getvalue())
    os.rename = lambda a, b: (_ for _ in ()).throw(PermissionError(13, "gesperrt", a, 32))
    try:
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            db.zurueck(w7)
    finally:
        os.rename = echt_rename
    check("dauerhaft gesperrt beim Rückgängig: übersprungen statt Absturz, Datei bleibt",
          os.path.isfile(J(w7, "2026", "11", "27", "a.jpg")) and "gesperrt" in aus.getvalue(), aus.getvalue())
    with contextlib.redirect_stdout(io.StringIO()):
        db.zurueck(w7)
    check("danach Rückgängig ohne Sperre: beide wieder lose",
          os.path.isfile(J(w7, "a.jpg")) and os.path.isfile(J(w7, "b.jpg")), os.listdir(w7))
finally:
    db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.ERSETZEN_PAUSE = alt

print("8) Texte in allen Sprachen")
for s in ("de", "en", "es"):
    dbt = json.load(open(os.path.join(paket, "sprachen", s, "dateinamen_bereinigen.json"), encoding="utf-8"))
    sb = json.load(open(os.path.join(paket, "sprachen", s, "seite_bereinigen.json"), encoding="utf-8"))
    check(f"{s}: neue Texte mit Platzhaltern",
          "{passend}" in dbt["datum_ordner_bleibt"]["mehr"] and "{ordner}" in dbt["datum_ordner_bleibt"]["eins"]
          and "{anzahl}" in dbt["einsortieren_umgeordnet"]["mehr"] and "{anzahl}" in dbt["zurueck_fotos"]["mehr"]
          and "{anzahl}" in dbt["schon_zurueck"]["mehr"] and dbt["uebrig"]["arten"]["datum_ordner"]
          and all("{aufbau}" in sb["nichts_einzusortieren"]["datumsordner"][f] for f in ("eins", "mehr")))
    check(f"{s}: Schritt 3 nennt keine „losen“ Dateien mehr als einzige",
          all(w not in sb["einsortieren_text"]["mehr"] for w in ("lose", "loose", "suelt")))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
