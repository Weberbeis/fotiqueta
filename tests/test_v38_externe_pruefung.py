# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 200: Befunde externer Prüfungen (29.11.2026) - Zeilenumbrüche an ExifTool, KI-Mindestzahl nach der
# Nachbearbeitung, ungültige ExifTool-Ausgabe, Schutzliste bei alten festen Tags, Datum „00“, Umbenennen in Ketten,
# KI-Protokoll im Oberordner, Journal ohne Protokoll, verwaiste Ausschnitte, gespiegelte EXIF-Ausrichtungen,
# Denkblöcke, Einstellungen sicher speichern, ZIP-Größengrenze, Tag-Editor öffnen, „Prüfen“ ohne globale Adresse.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, io, csv, shutil, tempfile, subprocess, importlib.util, contextlib, zipfile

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
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
ft.KI_MIN_TAGS = 0
ft.GLEICHES_MODELL_UEBERSPRINGEN = False
import ft_exiftool as FX
import ft_tags as FT
import ft_ki as FK
import ft_tageditor as TE
import dateinamen_bereinigen as db
import foto_backups as fb

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print(f"  OK   {name}")
    else: fail += 1; print(f"  FAIL {name} {info}")
stumm = lambda: contextlib.redirect_stdout(io.StringIO())

et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
et_da = os.path.isfile(et) or bool(shutil.which(et))

print("1) Zeilenumbrüche an ExifTool werden zu Leerzeichen")
_gesehen = {}
_alt_popen = FX.subprocess.Popen
class _Attrappe:
    def __init__(self, befehl, **k):
        _gesehen["args"] = open(befehl[-1], encoding="utf-8").read().split("\n"); self.returncode = 0
    def communicate(self, timeout=None): return "", ""
    def poll(self): return 0
FX.subprocess.Popen = _Attrappe
try:
    FX.run_exiftool(["-XMP:Description=Zeile eins\r\nZeile zwei\nDrei", "C:\\x.jpg"])
finally:
    FX.subprocess.Popen = _alt_popen
check("Argumentdatei: eine Zeile je Argument, Umbruch -> Leerzeichen",
      _gesehen.get("args") == ["-XMP:Description=Zeile eins Zeile zwei Drei", "C:\\x.jpg"], _gesehen.get("args"))
a = TE.editor_aenderung_neu() if hasattr(TE, "editor_aenderung_neu") else {"beschreibung": None}
TE.editor_beschreibung_setzen({"beschreibung": "Alt"}, a, "Neu\nzweite Zeile")
check("Tag-Editor: Beschreibung mit Umbruch wird einzeilig vorgemerkt", a["beschreibung"] == "Neu zweite Zeile", a)
TE.editor_beschreibung_setzen({"beschreibung": "Schon\nzweizeilig"}, a, "Schon\nzweizeilig")
check("… eine unveränderte mehrzeilige Beschreibung gilt nicht als Änderung", a["beschreibung"] is None, a)
if et_da:
    ft.EXIFTOOL = et
    from PIL import Image
    p = os.path.join(tempfile.mkdtemp(), "b.jpg"); Image.new("RGB", (40, 30)).save(p)
    r = FX.run_exiftool(["-overwrite_original", "-XMP:Description=A\nB", p])
    m = json.loads(subprocess.run([et, "-j", "-XMP:Description", p], capture_output=True).stdout)[0]
    check("Echtes ExifTool: zweizeilige Beschreibung wird als „A B“ geschrieben", m.get("Description") == "A B", (m, r.stderr))

print("2) Ungültige ExifTool-Ausgabe beim Einlesen: sauberer Abbruch")
_alt_run = FX.run_exiftool
FX.run_exiftool = lambda args, **k: subprocess.CompletedProcess(args, 0, '[{"SourceFile": "x.jpg", "Subj', "")
try:
    try:
        FX.lese_alle_metadaten(tempfile.mkdtemp()); erg = "kein Fehler"
    except RuntimeError as e:
        erg = str(e)
finally:
    FX.run_exiftool = _alt_run
check("Abgeschnittenes JSON -> RuntimeError mit verständlicher Meldung", "unvollständige Daten" in erg, erg)

print("3) KI-Mindestzahl gilt auch nach der Rechtschreibprüfung")
MARKER = ["ExifTool (Fotiqueta)"]
def lauf(ki_tags, pruef):
    tmp = tempfile.mkdtemp()
    ft.BILD_ORDNER = tmp; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False
    ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False; ft.SICHERUNG_ERSTELLEN = False; ft.KI_TAGS_ERSETZEN = True
    meta = {"Subject": ["Urlaub", "Hund"], "Keywords": ["Urlaub", "Hund"], "HistorySoftwareAgent": list(MARKER)}
    aufrufe = []
    ft.analysiere_bild = lambda *a, **k: ("Beschreibung", list(ki_tags))
    ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **_: aufrufe.append(plan)
    _alt_p = ft.ft_rechtschreibung.pruefe_tags
    ft.ft_rechtschreibung.pruefe_tags = pruef
    try:
        prot = {"img.jpg": {"subject": ["Hund"], "tagslist": []}}
        kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": prot, "protokoll_pfad": os.path.join(tmp, "p.json"),
              "alt_csv": {}}
        with stumm():
            z = ft.verarbeite_bild(os.path.join(tmp, "img.jpg"), meta, "m", "p", kx, 1, 1)
    finally:
        ft.ft_rechtschreibung.pruefe_tags = _alt_p
    return z, aufrufe
z, auf = lauf(["Xyzq", "Qwrt"], lambda tags, b, bek: ([], "Unbekannte weggelassen: Xyzq, Qwrt"))
check("Alle KI-Tags als unbekannt weggelassen: Foto bleibt unverändert (alter KI-Tag bleibt)",
      z["Status"].startswith("Übersprungen (zu wenige KI-Tags") and auf == [], (z["Status"], auf))
ft.KI_MIN_TAGS = 2
z, auf = lauf(["Katze", "Xyzq"], lambda tags, b, bek: (["Katze"], "Unbekannte weggelassen: Xyzq"))
check("Mindestzahl 2, nach der Prüfung nur 1: übersprungen", z["Status"].startswith("Übersprungen") and auf == [],
      (z["Status"], auf))
z, auf = lauf(["Katze", "Wiese"], lambda tags, b, bek: (list(tags), ""))
check("Genug KI-Tags: wird geschrieben", z["Status"] == "Aktualisiert" and len(auf) == 1, z["Status"])
ft.KI_MIN_TAGS = 0

print("4) Schutzliste gilt auch für früher feste Ordner-Tags")
bib = tempfile.mkdtemp(); ft.BIBLIOTHEK_ORDNER = bib
open(os.path.join(bib, "Geschuetzte_Tags.txt"), "w", encoding="utf-8").write("Thunfischfang\n")
ft.SCHUTZLISTE_AKTIV = True
try:
    ft.lade_bibliotheken(bib)
except Exception:
    pass
meta = {"Subject": ["Thunfischfang", "Wiese"], "Keywords": ["Thunfischfang", "Wiese"]}
kontext = {"protokoll": {"x.jpg": {"subject": [], "tagslist": [], "feste": ["Thunfischfang", "Wiese"]}},
           "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
plan = ft.plane_tags(meta, ["Hund"], kontext, "x.jpg", feste=[])
check("Früher fester, jetzt geschützter Tag bleibt; ungeschützter fällt weg",
      "Thunfischfang" in plan["subject"] and "Wiese" not in plan["subject"], plan["subject"])

print("5) Datum mit Monat/Tag „00“ gilt als ohne Aufnahmedatum")
_alt_run = FX.run_exiftool
FX.run_exiftool = lambda args, **k: subprocess.CompletedProcess(args, 0, json.dumps([
    {"SourceFile": "C:/a.jpg", "DateTimeOriginal": "2020:00:00 00:00:00"},
    {"SourceFile": "C:/b.jpg", "DateTimeOriginal": "2020:13:05 10:00:00", "CreateDate": "2020:05:03 10:00:00"},
    {"SourceFile": "C:/c.jpg", "DateTimeOriginal": "2021:07:31 08:09:10"}]), "")
_alt_leser = db.DATUM_LESER; db.DATUM_LESER = None
try:
    d = db.lies_aufnahmedaten(["C:/a.jpg", "C:/b.jpg", "C:/c.jpg"])
finally:
    FX.run_exiftool = _alt_run; db.DATUM_LESER = _alt_leser
w = {os.path.basename(k): v["datum"] for k, v in d.items()}
check("„2020:00:00“ -> kein Datum", w.get("a.jpg") is None, w)
check("Monat 13 ungültig, CreateDate gültig -> CreateDate", w.get("b.jpg") == "2020:05:03 10:00:00", w)
check("Gültiges Datum bleibt", w.get("c.jpg") == "2021:07:31 08:09:10", w)

print("6) Umbenennen in einer Kette (Ziel ist der alte Name einer anderen Datei)")
db.PROTOKOLL_WURZEL = tempfile.mkdtemp()
wz = tempfile.mkdtemp()
for n, inhalt in (("IMG_0001.jpg", b"eins"), ("IMG_0001 (1).jpg", b"zwei")):
    open(os.path.join(wz, n), "wb").write(inhalt)
db.schreibe(db.plan_datei(wz), [
    {"Ordner": wz, "Alt": "IMG_0001 (1).jpg", "Neu": "IMG_0001.jpg", "Grund": "(n) entfernt", "Duplikat": ""},
    {"Ordner": wz, "Alt": "IMG_0001.jpg", "Neu": "IMG_20230319_075421.jpg", "Grund": "nach Aufnahmedatum",
     "Duplikat": ""}], ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
with stumm():
    db.los(wz)
check("Beide umbenannt, Inhalte richtig",
      open(os.path.join(wz, "IMG_20230319_075421.jpg"), "rb").read() == b"eins"
      and open(os.path.join(wz, "IMG_0001.jpg"), "rb").read() == b"zwei", sorted(os.listdir(wz)))
wk = tempfile.mkdtemp()                                   # Kreis A -> B, B -> A: ehrlich als Fehler
for n in ("A.jpg", "B.jpg"):
    open(os.path.join(wk, n), "wb").write(n.encode())
db.schreibe(db.plan_datei(wk), [{"Ordner": wk, "Alt": "A.jpg", "Neu": "B.jpg", "Grund": "", "Duplikat": ""},
                                {"Ordner": wk, "Alt": "B.jpg", "Neu": "A.jpg", "Grund": "", "Duplikat": ""}],
          ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    db.los(wk)
check("Kreis: nichts umbenannt, zwei Fehler gemeldet", open(os.path.join(wk, "A.jpg"), "rb").read() == b"A.jpg"
      and "Fehler: 2" in puffer.getvalue(), puffer.getvalue()[-300:])

print("7) KI-Protokoll im OBERordner wird beim Bereinigen eines Unterordners gefunden")
oben = tempfile.mkdtemp(); unten = os.path.join(oben, "2026"); os.makedirs(unten)
open(os.path.join(oben, db.PROTOKOLL), "w", encoding="utf-8").write(
    json.dumps({os.path.normcase(os.path.join("2026", "IMG_0002.jpg")): {"subject": ["Hund"], "tagslist": []}}))
check("finde_protokolle sucht über den gewählten Ordner hinaus",
      os.path.join(oben, db.PROTOKOLL) in db.finde_protokolle(unten, unten))
with stumm():
    db.stelle_protokolle_um([{"Ordner": unten, "Alt": "IMG_0002.jpg", "Neu": "IMG_20260101_120000.jpg"}], unten,
                            tempfile.mkdtemp())
daten = json.load(open(os.path.join(oben, db.PROTOKOLL), encoding="utf-8"))
check("… und stellt den Eintrag auf den neuen Namen um",
      os.path.normcase(os.path.join("2026", "IMG_20260101_120000.jpg")) in daten, list(daten))
ganz_oben = tempfile.mkdtemp(); mitte = os.path.join(ganz_oben, "Fotos"); tief = os.path.join(mitte, "2026")
os.makedirs(tief)
open(os.path.join(ganz_oben, db.PROTOKOLL), "w", encoding="utf-8").write("{kaputt")
open(os.path.join(mitte, db.PROTOKOLL), "w", encoding="utf-8").write(
    json.dumps({os.path.normcase(os.path.join("2026", "x.jpg")): {"subject": ["Hund"]}}))
with stumm():
    db.stelle_protokolle_um([{"Ordner": tief, "Alt": "x.jpg", "Neu": "y.jpg"}], tief, tempfile.mkdtemp())
check("Ein unlesbares Protokoll weiter oben blockiert das Umstellen der übrigen nicht",
      os.path.normcase(os.path.join("2026", "y.jpg")) in json.load(open(os.path.join(mitte, db.PROTOKOLL),
                                                                     encoding="utf-8")))

print("8) Einmal-Sicherung: auch ein allein stehendes Journal wird bereinigt")
oj = tempfile.mkdtemp(); fj = os.path.join(oj, "f.jpg"); open(fj, "wb").write(b"x")
pj = os.path.join(oj, fb.KI_PROTOKOLL)
open(pj + ".journal", "w", encoding="utf-8").write(json.dumps({"k": "f.jpg", "e": {"subject": ["Hund"]}}) + "\n")
aend = fb._alte_protokoll_aenderungen(fj)
check("Journal ohne Protokoll wird erkannt", any(p == pj for p, _, _ in aend), aend)
with stumm():
    n, fehler = fb._setze_ki_protokoll(aend)
check("… Eintrag entfernt, Journal weg", n == 1 and not fehler and not os.path.exists(pj + ".journal")
      and json.load(open(pj, encoding="utf-8")) == {}, (n, fehler))

print("9) Gesichter: verwaiste Ausschnitte, gespiegelte Ausrichtungen, Namen-Einlesen")
try:
    import numpy as np
    from PIL import Image, ImageOps
    import ft_gesichter as G
    gesichter_da = True
except ImportError:
    gesichter_da = False
    print("  (numpy/Pillow fehlen - Teil übersprungen)")
if gesichter_da:
    o9 = tempfile.mkdtemp(); f9 = os.path.join(o9, "weg.jpg"); open(f9, "wb").write(b"x")
    od = G.OrdnerDaten(o9)
    od.g[0] = {"rel": "weg.jpg", "v": np.zeros(128, np.float32), "box": np.array([0, 0, 1, 1], np.float32),
               "breite": 50, "schaerfe": 100, "lang": 1600, "name": "", "groesse": (10, 10)}
    od.fotos["weg.jpg"] = {"mtime": 0, "ids": [0]}
    Image.new("RGB", (10, 10)).save(od.ausschnitt_pfad(0))
    os.remove(f9)
    with stumm():
        od.suche()
    check("Gelöschtes Foto: Ausschnitt-Datei wird mit entfernt", not os.path.exists(od.ausschnitt_pfad(0)))
    # Ausrichtungen 1-8: Rahmen im ungedrehten Bild -> nach exif_transpose an der richtigen Stelle?
    W0, H0 = 200, 100
    area = {"X": 0.25, "Y": 0.3, "W": 0.1, "H": 0.2}                # Mitte, Breite/Höhe im UNgedrehten Bild
    alle_ok, fehler_o = True, []
    for o in range(1, 9):
        roh = Image.new("RGB", (W0, H0), (0, 0, 0))
        x0, y0 = int((area["X"] - area["W"] / 2) * W0), int((area["Y"] - area["H"] / 2) * H0)
        roh.paste((255, 0, 0), (x0, y0, x0 + int(area["W"] * W0), y0 + int(area["H"] * H0)))
        exif = roh.getexif(); exif[0x0112] = o
        pfo = os.path.join(o9, f"o{o}.jpg"); roh.save(pfo, exif=exif, quality=95)
        with Image.open(pfo) as b:
            gezeigt = ImageOps.exif_transpose(b).convert("RGB")
        W, H = gezeigt.size
        rot = np.argwhere(np.asarray(gezeigt)[:, :, 0] > 128)
        ist = (rot[:, 1].min(), rot[:, 0].min())                     # x, y links oben
        soll = G.mwg_zu_box(area, W, H, o)
        zurueck = G.box_zu_mwg(soll, W, H, o)
        if abs(ist[0] - soll[0]) > 3 or abs(ist[1] - soll[1]) > 3 or \
                any(abs(zurueck[k] - area[k]) > 1e-4 for k in area):
            alle_ok = False; fehler_o.append((o, ist, tuple(round(float(v)) for v in soll[:2]), zurueck))
    check("Alle 8 EXIF-Ausrichtungen (auch gespiegelt 2/4/5/7): Rahmen an der richtigen Stelle, Umkehrung stimmt",
          alle_ok, fehler_o)
    _alt_run = FX.run_exiftool
    FX.run_exiftool = lambda args, **k: subprocess.CompletedProcess(args, 0, '[{"SourceFile": "x.jpg", "Reg', "")
    try:
        try:
            G.lies_rahmen(None, ["x.jpg"]); erg = "kein Fehler"
        except RuntimeError as e:
            erg = str(e)
    finally:
        FX.run_exiftool = _alt_run
    check("Namen einlesen: abgeschnittene Ausgabe -> verständlicher Fehler", "unvollständige Daten" in erg, erg)

print("10) Denkmodelle: zweiter, abgeschnittener Denkblock")
try:
    FK.entferne_denktext("<think>a</think> {\"x\": 1} <think>noch mehr"); erg = "kein Fehler"
except ValueError as e:
    erg = str(e)
check("Zweites offenes <think> -> Hinweis auf MAX_ANTWORT_TOKENS", "MAX_ANTWORT_TOKENS" in erg, erg)
check("Normaler Fall unverändert", FK.entferne_denktext("<think>a</think>{\"tags\": []}") == "{\"tags\": []}")

print("11) Oberfläche: Einstellungen sicher speichern, ZIP-Grenze, Tag-Editor öffnen, Prüfen")
import gui_einstellungen as GE
import gui_system as GS
pf = os.path.join(tempfile.mkdtemp(), "gui.json")
GE.speichere_einstellungen({"BILD_ORDNER": "C:\\x"}, pf)
check("Einstellungen gespeichert, keine Zwischendatei liegt herum",
      json.load(open(pf, encoding="utf-8"))["BILD_ORDNER"] == "C:\\x"
      and not [d for d in os.listdir(os.path.dirname(pf)) if d.endswith(".tmp")])
check("Größengrenze für den Import gesetzt (4 GB)", GE.UMZUG_MAX_BYTES == 4 * 2 ** 30)
zp = os.path.join(tempfile.mkdtemp(), "gross.zip")
epf = os.path.join(tempfile.mkdtemp(), "gui_einstellungen.json")
with zipfile.ZipFile(zp, "w") as z:
    z.writestr(GE.UMZUG_KENNUNG, json.dumps({"fotiqueta": "x", "erstellt": "y"}))
    z.writestr(GE.UMZUG_EINSTELLUNGEN, json.dumps({}))
    z.writestr("Bibliotheken/a.txt", "x" * 2000)
_alt_max = GE.UMZUG_MAX_BYTES; GE.UMZUG_MAX_BYTES = 1000
try:
    try:
        GE.importiere_alles(zp, epf); erg = "kein Fehler"
    except ValueError as e:
        erg = str(e)
finally:
    GE.UMZUG_MAX_BYTES = _alt_max
check("Zu große ZIP: abgelehnt, „nichts geändert“", "zu groß" in erg and "nichts geändert" in erg, erg)
_alt_ml, _gesehen_url = ft.modell_liste, {}
ft.modell_liste = lambda **k: _gesehen_url.update(k) or ["m1"]
vorher = ft.LM_STUDIO_URL
try:
    erg = GS.lade_modelle("http://127.0.0.1:9999/v1")
finally:
    ft.modell_liste = _alt_ml
check("„Prüfen“: Adresse wird übergeben, nicht global umgestellt",
      erg == ["m1"] and _gesehen_url.get("url") == "http://127.0.0.1:9999/v1" and ft.LM_STUDIO_URL == vorher,
      (_gesehen_url, ft.LM_STUDIO_URL))
quelle = open(os.path.join(paket, "gui_haupt.py"), encoding="utf-8").read()
start = quelle.index("def tageditor_oeffnen")
check("Tag-Editor öffnen prüft nur, was er braucht (TAGEDITOR_PRUEFT)",
      "pruefe=gui_einstellungen.TAGEDITOR_PRUEFT" in quelle[start:start + 1500])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
