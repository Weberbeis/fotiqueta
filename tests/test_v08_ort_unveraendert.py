# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, csv, io, tempfile, importlib.util, contextlib, builtins
from types import SimpleNamespace

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    m = types.ModuleType(name)
    for a in attrs:
        setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
    sys.modules[name] = m
pil = types.ModuleType("PIL"); pil.Image = types.ModuleType("PIL.Image"); pil.ImageOps = types.ModuleType("PIL.ImageOps")
sys.modules.update({"PIL": pil, "PIL.Image": pil.Image, "PIL.ImageOps": pil.ImageOps})
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft); ft.KI_MIN_TAGS = 0
ft.GLEICHES_MODELL_UEBERSPRINGEN = False   # diese Tests taggen absichtlich mehrfach mit demselben Test-Modell
ORIG_MERKE, ORIG_ORT, ORIG_SLEEP = ft.merke_ki_eintrag, ft.ermittle_ortsdaten, ft.time.sleep

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print(f"  OK   {name}")
    else: fail += 1; print(f"  FAIL {name} {info}")

MARKER = ["ExifTool (Fotiqueta)"]

def szenario():
    """Frisches Verzeichnis + Grundeinstellungen."""
    tmp = tempfile.mkdtemp()
    ft.BILD_ORDNER = tmp
    ft.GPS_ZU_ORT_AUFLOESEN = False
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False
    ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.SICHERUNG_ERSTELLEN = False
    ft.KI_TAGS_ERSETZEN = True
    ft.merke_ki_eintrag = ORIG_MERKE
    ft.ermittle_ortsdaten = ORIG_ORT
    ft.time.sleep = ORIG_SLEEP
    return tmp, os.path.join(tmp, "_Fotiqueta_KI_Tags.json")

def lauf(tmp, pp, meta, ki_tags, ortsdaten=None, protokoll=None, beschreibung="Beschreibung", schreib="ok"):
    aufrufe = []
    ft.analysiere_bild = lambda *a, **k: (beschreibung, list(ki_tags))
    ft.ermittle_ortsdaten = lambda lat, lon: ortsdaten
    def fake(pfad, beschr, plan, vb, od, **_):
        aufrufe.append(plan)
        if schreib == "fehler": raise RuntimeError("x")
        meta["Subject"] = list(plan["subject"]); meta["Keywords"] = ft.iptc_liste(plan["subject"])
        if plan["tagslist"] is not None: meta["TagsList"] = list(plan["tagslist"])
        meta["HistorySoftwareAgent"] = list(MARKER)
        if schreib == "absturz": raise KeyboardInterrupt()
    ft.schreibe_metadaten = fake
    prot = protokoll if protokoll is not None else ft.lade_ki_protokoll(pp)
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": prot, "protokoll_pfad": pp, "alt_csv": {}}
    z = ft.verarbeite_bild(os.path.join(tmp, "img.jpg"), meta, "m", "p", kx, 1, 1)
    return z, kx, aufrufe

stumm = lambda: contextlib.redirect_stdout(io.StringIO())

print("1) Ortstags bleiben erhalten, wenn die Ortsauflösung nichts liefert")
tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020", "Hund", "Musterstadt", "Oberösterreich", "Österreich"],
        "City": "Musterstadt", "State": "Oberösterreich", "Country": "Österreich"}
prot = {"img.jpg": {"subject": ["Hund", "Musterstadt", "Oberösterreich", "Österreich"], "tagslist": []}}
with stumm(): z, kx, _ = lauf(tmp, pp, meta, ["Katze"], ortsdaten=None, protokoll=prot)
check("Ortstags bleiben, Hund wird ersetzt", set(meta["Subject"]) == {"Urlaub2020", "Katze", "Musterstadt", "Oberösterreich", "Österreich"}, meta["Subject"])
check("Ortstags weiter als KI-Tags im Protokoll", {"Musterstadt", "Oberösterreich", "Österreich"} <= set(kx["protokoll"]["img.jpg"]["subject"]))
check("CSV-Spalte Ortsdaten_Status: kein GPS im Foto (Schritt 83)", z["Ortsdaten_Status"] == "kein GPS im Foto", z.get("Ortsdaten_Status"))

tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020", "Hund", "Musterstadt"], "City": "Linz"}   # Datei sagt jetzt Linz, nicht Musterstadt
prot = {"img.jpg": {"subject": ["Hund", "Musterstadt"], "tagslist": []}}
with stumm(): lauf(tmp, pp, meta, ["Katze"], protokoll=prot)
check("Passt der Ort nicht mehr zur Datei, wird der alte Ortstag entfernt", "Musterstadt" not in meta["Subject"], meta["Subject"])

tmp, pp = szenario()
meta = {"Subject": ["Musterstadt", "Urlaub2020"], "City": "Musterstadt"}            # Ortstag gehört dem Nutzer (nicht im Protokoll)
with stumm(): lauf(tmp, pp, meta, ["Katze"])
check("Eigener Ortstag bleibt, ohne Dopplung", meta["Subject"].count("Musterstadt") == 1 and "Katze" in meta["Subject"], meta["Subject"])

tmp, pp = szenario()
ft.GPS_ZU_ORT_AUFLOESEN = True
meta = {"Subject": ["Hund", "Musterstadt"], "City": "Musterstadt", "GPSLatitude": 48.1, "GPSLongitude": 14.0}
prot = {"img.jpg": {"subject": ["Hund", "Musterstadt"], "tagslist": []}}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Katze"], protokoll=prot)
check("CSV-Hinweis bei fehlender Ortsauflösung", "Ortsauflösung ohne Ergebnis" in z["Hinweis"] and "beibehalten" in z["Hinweis"], z["Hinweis"])
check("CSV-Spalte Ortsdaten_Status: ohne Ergebnis", z["Ortsdaten_Status"] == "ohne Ergebnis", z.get("Ortsdaten_Status"))

tmp, pp = szenario()
ft.GPS_ZU_ORT_AUFLOESEN = True
meta = {"Subject": ["Hund"], "GPSLatitude": 47.2, "GPSLongitude": 11.4}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Katze"], ortsdaten={"ort": "Rad", "bundesland": "Tirol", "land": "Österreich"})
check("Mit Ortsdaten: Ortstags kommen aus der Auflösung", {"Rad", "Tirol", "Österreich", "Katze"} <= set(meta["Subject"]), meta["Subject"])
check("CSV-Spalte Ortsdaten_Status: Ort ermittelt", z["Ortsdaten_Status"] == "Ort ermittelt", z.get("Ortsdaten_Status"))
ft.GPS_ZU_ORT_AUFLOESEN = False
meta = {"Subject": ["Hund"], "GPSLatitude": 47.2, "GPSLongitude": 11.4}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Katze"])
check("CSV-Spalte Ortsdaten_Status: Ortsauflösung aus", z["Ortsdaten_Status"] == "Ortsauflösung aus", z.get("Ortsdaten_Status"))
check("Spalte steht in der CSV direkt nach dem Land", ft.SPALTEN.index("Ortsdaten_Status") == ft.SPALTEN.index("Ermitteltes_Land") + 1)
ft.GPS_ZU_ORT_AUFLOESEN = True

print("2) Nominatim-Schutz (Circuit-Breaker)")
class GeocoderRateLimited(Exception): pass
ft.ermittle_ortsdaten = ORIG_ORT      # die echte Funktion testen (vorherige Szenarien haben sie ersetzt)
ft.time.sleep = lambda s: None
aufrufe = {"n": 0}
def reverse_down(*a, **k): aufrufe["n"] += 1; raise ConnectionError("down")
ft.geolocator = SimpleNamespace(reverse=reverse_down)
ft.geo_cache.clear(); ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False; ft.GEO_MAX_FEHLER = 3
with stumm():
    for i in range(3): ft.ermittle_ortsdaten(48 + i, 14)
check("3 Versuche pro Bild, nach 3 Bildern abgeschaltet", aufrufe["n"] == 9 and ft.geo_abgeschaltet, aufrufe)
n = aufrufe["n"]
with stumm(): r = ft.ermittle_ortsdaten(50, 15)
check("Danach keine Anfragen mehr", aufrufe["n"] == n and r is None)
aufrufe["n"] = 0
def reverse_429(*a, **k): aufrufe["n"] += 1; raise GeocoderRateLimited("429")
ft.geolocator = SimpleNamespace(reverse=reverse_429)
ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False
with stumm(): ft.ermittle_ortsdaten(48, 14)
check("Rate-Limit: kein Wiederholen (1 Anfrage)", aufrufe["n"] == 1, aufrufe)
state = {"gut": False}
def reverse_flaky(*a, **k):
    if not state["gut"]: raise ConnectionError("down")
    return SimpleNamespace(raw={"address": {"town": "Musterstadt", "state": "Oberösterreich", "country": "Österreich"}})
ft.geolocator = SimpleNamespace(reverse=reverse_flaky)
ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False; ft.geo_cache.clear()
with stumm():
    ft.ermittle_ortsdaten(1, 1); ft.ermittle_ortsdaten(2, 2)      # 2 Bilder ohne Antwort
    state["gut"] = True
    r = ft.ermittle_ortsdaten(3, 3)                               # Erfolg setzt den Zähler zurück
    state["gut"] = False
    ft.ermittle_ortsdaten(4, 4); ft.ermittle_ortsdaten(5, 5)
check("Erfolg setzt Zähler zurück (nicht abgeschaltet nach 2+2 Fehlern)", r["ort"] == "Musterstadt" and not ft.geo_abgeschaltet)
ft.GEO_MAX_FEHLER = 0; ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False
with stumm():
    for i in range(6): ft.ermittle_ortsdaten(10 + i, 20)
check("GEO_MAX_FEHLER = 0 schaltet nie ab", not ft.geo_abgeschaltet)
ft.GEO_MAX_FEHLER = 3; ft.geo_abgeschaltet = False; ft.geo_fehler_folge = 0; ft.time.sleep = ORIG_SLEEP

print("3) Journal-Fehler")
tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020"]}
def kaputt(kontext, schluessel, eintrag, versuche=3): raise OSError("Platte voll")
ft.merke_ki_eintrag = kaputt
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund"])
check("pending nicht speicherbar: kein Abbruch, Status 'Fehler Protokoll'", z["Status"].startswith("Fehler Protokoll"), z["Status"])
check("... und das Bild wurde NICHT geschrieben", auf == [] and meta["Subject"] == ["Urlaub2020"])

tmp, pp = szenario()
ft.time.sleep = lambda s: None
fehler = {"n": 2}
orig_fsync = os.fsync
def fsync_flaky(fd):
    if fehler["n"] > 0: fehler["n"] -= 1; raise PermissionError("gesperrt")
    return orig_fsync(fd)
os.fsync = fsync_flaky
kx = {"protokoll": {}, "protokoll_pfad": pp}
try: ft.merke_ki_eintrag(kx, "a.jpg", {"subject": ["X"], "tagslist": []})
finally: os.fsync = orig_fsync
check("Kurze Sperre: nach 2 Fehlschlägen klappt der 3. Versuch", kx["protokoll"].get("a.jpg", {}).get("subject") == ["X"])
fehler["n"] = 99; os.fsync = fsync_flaky
kx2 = {"protokoll": {}, "protokoll_pfad": pp}
try:
    ft.merke_ki_eintrag(kx2, "b.jpg", {"subject": ["Y"], "tagslist": []}); geworfen = False
except OSError: geworfen = True
finally: os.fsync = orig_fsync
check("Dauerhafter Fehler: OSError, Speicher unverändert", geworfen and "b.jpg" not in kx2["protokoll"])
ft.time.sleep = ORIG_SLEEP

tmp, pp = szenario()
with open(ft.journal_pfad(pp), "w", encoding="utf-8") as f: f.write('{"k": "kaputt", "e": {"subj')   # abgebrochene Zeile ohne Zeilenende
kx = {"protokoll": {}, "protokoll_pfad": pp}
ft.merke_ki_eintrag(kx, "c.jpg", {"subject": ["Z"], "tagslist": []})
d = ft.lade_ki_protokoll(pp)
check("Eintrag nach abgebrochener Zeile bleibt lesbar", d.get("c.jpg", {}).get("subject") == ["Z"] and "kaputt" not in d, d)

tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020"]}
with stumm(): lauf(tmp, pp, meta, ["Hund", "Wiese"])            # Lauf 1 normal
zaehler = {"n": 0}
def merke_done_kaputt(kontext, schluessel, eintrag, versuche=3):
    zaehler["n"] += 1
    if eintrag.get("status") == "done": raise OSError("weg")
    return ORIG_MERKE(kontext, schluessel, eintrag, versuche)
ft.merke_ki_eintrag = merke_done_kaputt
with stumm(): z, kx, _ = lauf(tmp, pp, meta, ["Katze"])
check("Abschluss-Eintrag scheitert: Bild trotzdem 'Aktualisiert'", z["Status"] == "Aktualisiert", z["Status"])
check("... im Speicher steht der endgültige Stand", kx["protokoll"]["img.jpg"]["status"] == "done" and kx["protokoll"]["img.jpg"]["subject"] == ["Katze"])
ft.merke_ki_eintrag = ORIG_MERKE
prot_platte = ft.lade_ki_protokoll(pp)
check("... auf der Platte bleibt der pending-Eintrag (Obermenge)", prot_platte["img.jpg"]["status"] == "pending" and {"Hund", "Wiese", "Katze"} <= set(prot_platte["img.jpg"]["subject"]), prot_platte)
with stumm(): lauf(tmp, pp, meta, ["Igel"])
check("Nächster Lauf (Protokoll nur von der Platte): nichts klebt", meta["Subject"] == ["Urlaub2020", "Igel"], meta["Subject"])

print("4) Unveränderte Bilder werden nicht angefasst")
def basis_meta(**extra):
    m = {"Subject": ["Urlaub2020", "Hund", "Wiese"], "Keywords": ["Urlaub2020", "Hund", "Wiese"],
         "HistorySoftwareAgent": list(MARKER), "Description": "Vorhanden"}
    m.update(extra); return m
prot = lambda: {"img.jpg": {"subject": ["Hund", "Wiese"], "tagslist": []}}

tmp, pp = szenario(); meta = basis_meta()
with stumm(): z, kx, auf = lauf(tmp, pp, meta, ["Wiese", "Hund"], protokoll=prot())
check("Gleiche Tags in anderer Reihenfolge: 'Unverändert', nichts geschrieben", z["Status"] == "Unverändert" and auf == [], (z["Status"], len(auf)))
check("... Protokoll wird trotzdem fortgeschrieben", kx["protokoll"]["img.jpg"]["status"] == "done" and set(kx["protokoll"]["img.jpg"]["subject"]) == {"Hund", "Wiese"})

tmp, pp = szenario(); meta = basis_meta()
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund", "Fuchs"], protokoll=prot())
check("Andere Tags: wird geschrieben", z["Status"] == "Aktualisiert" and len(auf) == 1)

tmp, pp = szenario(); meta = basis_meta(); del meta["HistorySoftwareAgent"]
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=prot())
check("Marker fehlt: wird geschrieben (Marker muss gesetzt werden)", z["Status"] == "Aktualisiert")

tmp, pp = szenario(); meta = basis_meta(Description="")
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=prot(), beschreibung="Ein Hund")
check("Neue Beschreibung nötig: wird geschrieben", z["Status"] == "Aktualisiert")

# Schritt 287: „Unveränderte Bilder nicht neu schreiben“ ist eine feste Regel - kein Schalter mehr
check("Keine Einstellung „Unveränderte nicht neu schreiben“ mehr", not hasattr(sys.modules["ft_einstellungen"],
      "UNVERAENDERTE_NICHT_SCHREIBEN"))

tmp, pp = szenario()
meta = basis_meta(TagsList=["Reisen/Italien", "KI-Tags/Hund", "KI-Tags/Wiese"])
p = {"img.jpg": {"subject": ["Hund", "Wiese"], "tagslist": ["KI-Tags/Hund", "KI-Tags/Wiese"]}}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=p)
check("Mit digiKam-TagsList: unverändert erkannt", z["Status"] == "Unverändert", z["Status"])

tmp, pp = szenario()
meta = basis_meta(City="Musterstadt", State="Oberösterreich", Country="Österreich")
meta["Subject"] += ["Musterstadt", "Oberösterreich", "Österreich"]; meta["Keywords"] += ["Musterstadt", "Oberösterreich", "Österreich"]
p = {"img.jpg": {"subject": ["Hund", "Wiese", "Musterstadt", "Oberösterreich", "Österreich"], "tagslist": []}}
od = {"ort": "Musterstadt", "bundesland": "Oberösterreich", "land": "Österreich"}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Hund", "Wiese"], ortsdaten=od, protokoll=p)
check("Gleicher Ort wie in der Datei: unverändert", z["Status"] == "Unverändert", z["Status"])
tmp, pp = szenario()
meta2 = dict(meta); meta2["City"] = "Linz"
with stumm(): z, _, _ = lauf(tmp, pp, meta2, ["Hund", "Wiese"], ortsdaten=od, protokoll=json.loads(json.dumps(p)))
check("Anderer Ort in der Datei: wird geschrieben", z["Status"] == "Aktualisiert", z["Status"])

tmp, pp = szenario()
lang = "Sehr" + "langer" * 14 + "Tag"                              # > 64 Bytes -> IPTC-Keyword wird gekürzt
meta = basis_meta(); meta["Subject"].append(lang); meta["Keywords"].append(ft.kuerze_bytes(lang, 64))
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=prot())
check("Gekürzte IPTC-Keywords verursachen keinen Dauer-Schreibvorgang", z["Status"] == "Unverändert", z["Status"])

print("5) null im Protokoll")
for felder in ({"subject": None, "tagslist": None}, {"subject": ["Hund"], "tagslist": None}, {"subject": None, "tagslist": []}, "kaputt", None):
    tmp, pp = szenario(); meta = {"Subject": ["Hund"]}
    try:
        with stumm(): lauf(tmp, pp, meta, ["Katze"], protokoll={"img.jpg": felder}); res = "ok"
    except Exception as e:
        res = f"{type(e).__name__}: {e}"
    check(f"Eintrag {felder!r} -> kein Absturz", res == "ok", res)

print("6) Hauptschleife: ein Fehler beendet nicht den Lauf")
tmp, pp = szenario()
bilder = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": []} for i in range(12)}
bilder[os.path.join(tmp, "00.jpg")] = {"Subject": ["Hund"]}       # war schon getaggt (Schritt 54)
ft.lese_alle_metadaten = lambda o: bilder
ft.MODELL = "m"; ft.waehle_modell = lambda: "m"
def fake_verarbeite(pfad, meta, modell, prompt, kontext, nr, gesamt):
    if nr in (2, 3): raise RuntimeError("Bug bei diesem Bild")
    z = {k: "" for k in ft.SPALTEN}; z.update({"Status": "Aktualisiert", "Dateiname": os.path.basename(pfad), "Vollstaendiger_Pfad": pfad})
    return z
ft.verarbeite_bild = fake_verarbeite
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer): ft.main()
zeilen = list(csv.DictReader(open([os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".csv")][0], encoding="utf-8-sig"), delimiter=";"))
check("Alle 12 Bilder in der CSV, 2 mit Fehlerstatus", len(zeilen) == 12 and sum(z["Status"].startswith("Fehler unerwartet") for z in zeilen) == 2, len(zeilen))
check("CSV hat die Spalte 'Hinweis'", "Hinweis" in zeilen[0])
check("Zusammenfassung wird ausgegeben", "Ergebnis: Aktualisiert: 10" in puffer.getvalue(), puffer.getvalue()[-200:])
check("Bestand nach dem Lauf: 1 vorher + 9 neu getaggt, 2 offen (Schritt 54)",
      "Bestand nach dem Lauf: 12 Bilder | Mit Tags (alle Programme): 10 | Ohne Tags: 2" in puffer.getvalue(),
      [z for z in puffer.getvalue().splitlines() if z.startswith("Bestand")])

tmp, pp = szenario()
bilder = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": []} for i in range(15)}
ft.lese_alle_metadaten = lambda o: bilder
def immer_fehler(*a, **k): raise RuntimeError("kaputt")
ft.verarbeite_bild = immer_fehler
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer): ft.main()
zeilen = list(csv.DictReader(open([os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".csv")][0], encoding="utf-8-sig"), delimiter=";"))
check("Nach 10 Fehlern in Folge endet der Lauf (nicht alle 15 durchlaufen)", len(zeilen) == 10 and "10 unerwartete Fehler" in puffer.getvalue(), len(zeilen))

print("7) Schritt 134: Hinweis zu Fotos mit Marker ohne Protokoll passt zur Einstellung")
ALT_134 = (ft.ALLE_TAGS_ERSETZEN, ft.MARKER_OHNE_PROTOKOLL_ALS_KI)
ft.verarbeite_bild = fake_verarbeite
def kopf(alle, marker_als_ki):
    tmp, pp = szenario()                       # Ordner ohne Protokoll und ohne Berichte (wie eine Kopie)
    bilder = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": ["Hund"], "HistorySoftwareAgent": list(MARKER)} for i in range(2)}
    ft.lese_alle_metadaten = lambda o: bilder
    ft.ALLE_TAGS_ERSETZEN, ft.MARKER_OHNE_PROTOKOLL_ALS_KI = alle, marker_als_ki
    puffer = io.StringIO()
    with contextlib.redirect_stdout(puffer): ft.main()
    return puffer.getvalue()
try:
    t = kopf(False, False)
    check("Ohne Optionen: „alte KI-Tags behalten, neue nur ergänzt“", "neue nur ergänzt" in t
          and "Alle vorhandenen Tags ersetzen" not in t, [z for z in t.splitlines() if "Hinweis" in z])
    t = kopf(False, True)
    check("Kopie + Marker als KI: „gelten als frühere KI-Tags und werden ersetzt“",
          "werden ersetzt" in t and "neue nur ergänzt" not in t, [z for z in t.splitlines() if "Hinweis" in z])
    t = kopf(True, False)
    check("Alle Tags ersetzen: eigene Zeile, kein falscher Hinweis",
          "Alle vorhandenen Tags ersetzen: an" in t and "Personen, Ortstags" in t and "neue nur ergänzt" not in t,
          [z for z in t.splitlines() if "Hinweis" in z or "Alle vorhandenen" in z])
finally:
    ft.ALLE_TAGS_ERSETZEN, ft.MARKER_OHNE_PROTOKOLL_ALS_KI = ALT_134

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
