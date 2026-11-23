# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, csv, json, glob, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    m = types.ModuleType(name)
    for a in attrs:
        setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
    sys.modules[name] = m
pil = types.ModuleType("PIL"); pil.Image = types.ModuleType("PIL.Image"); pil.ImageOps = types.ModuleType("PIL.ImageOps")
sys.modules.update({"PIL": pil, "PIL.Image": pil.Image, "PIL.ImageOps": pil.ImageOps})
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)
NS = types.SimpleNamespace

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

geschrieben = []
def fake_exiftool(args, **k):
    if "-j" in args: return NS(stdout="[]", stderr="")
    geschrieben.append(args); return NS(stdout="    1 image files updated", stderr="")

def ordner(meta_extra=None, n=1):
    tmp = tempfile.mkdtemp(); bilder = {}
    for i in range(n):
        p = os.path.join(tmp, f"{i:02d}.jpg"); open(p, "wb").write(b"\xff\xd8BILD" * 50)
        bilder[os.path.normpath(p)] = dict({"SourceFile": p, "Subject": ["Urlaub2020"], "Keywords": ["Urlaub2020"]}, **(meta_extra or {}))
    return tmp, bilder

def lauf(tmp, bilder, ki, vergleich=False, name="", **einst):
    ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = vergleich; ft.VERGLEICH_NAME = name
    ft.SICHERUNG_ERSTELLEN = False; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.PROBELAUF_ANZAHL = 0
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = einst.get("skip", False); ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.KI_MIN_TAGS = 3; ft.KI_MAX_TAGS = 10; ft.UNVERAENDERTE_NICHT_SCHREIBEN = True
    ft.lese_alle_metadaten = lambda o: bilder
    ft.waehle_modell = lambda: einst.get("modell", "modell-a")
    ft.analysiere_bild = ki
    ft.run_exiftool = fake_exiftool
    geschrieben.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out): ft.main()
    return out.getvalue()

ki3 = lambda *a: ("Ein Bild.", ["Igel", "Laub", "Garten"])

print("1) Stopp-Signal wird pro Lauf zurückgesetzt")
tmp, bilder = ordner()
ft.ABBRUCH_ANGEFORDERT = True
out = lauf(tmp, bilder, ki3)
check("Alter Stopp blockiert den neuen Lauf nicht", "Abbruch angefordert" not in out and len(geschrieben) == 1, out[-200:])

print("2) Marker nur setzen, wenn er fehlt")
args_mit = []
ft.run_exiftool = lambda a, **k: args_mit.append(a) or NS(stdout="1 image files updated", stderr="")
ft.SICHERUNG_ERSTELLEN = False
ft.schreibe_metadaten("a.jpg", "", {"subject": ["Hund"], "tagslist": None}, "x", None)
ft.schreibe_metadaten("a.jpg", "", {"subject": ["Hund"], "tagslist": None}, "x", None, marker_vorhanden=True)
check("Ohne Marker: wird gesetzt", any("HistorySoftwareAgent" in a for a in args_mit[0]))
check("Mit Marker: Historie bleibt unberührt", not any("HistorySoftwareAgent" in a for a in args_mit[1]))
check("MetadataDate wird trotzdem aktualisiert", any(a.startswith("-XMP:MetadataDate=") for a in args_mit[1]))
tmp, bilder = ordner({"HistorySoftwareAgent": "ExifTool (Foto_tagger)"})
lauf(tmp, bilder, ki3)
check("Im Lauf: Bild mit Marker -> kein neuer Historieneintrag", geschrieben and not any("HistorySoftwareAgent" in a for a in geschrieben[0]))
tmp, bilder = ordner()
lauf(tmp, bilder, ki3)
check("Im Lauf: Bild ohne Marker -> Marker gesetzt", geschrieben and any("HistorySoftwareAgent+=" in a for a in geschrieben[0]))

print("3) KI-Tags/... ohne Protokoll gelten als frühere KI-Tags")
ft.KI_TAGS_ERSETZEN = True; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True; ft.DIGIKAM_KI_ELTERNTAG = "KI-Tags"
ft.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False
meta = {"Subject": ["Anna", "Fuchs", "Hund"], "TagsList": ["Personen/Anna", "KI-Tags/Fuchs", "Tiere/Hund"], "RegionName": "Anna"}
kx = {"protokoll": {}, "alt_csv": {}, "hierarchie": {}}
plan = ft.plane_tags(meta, ["Igel", "Laub", "Garten"], kx, "a.jpg")
check("TagsList: KI-Tags/Fuchs ersetzt, eigene bleiben", plan["tagslist"] == ["Personen/Anna", "Tiere/Hund", "KI-Tags/Igel", "KI-Tags/Laub", "KI-Tags/Garten"], plan["tagslist"])
check("Subject: Fuchs raus, Anna und Hund bleiben", plan["subject"] == ["Anna", "Hund", "Igel", "Laub", "Garten"], plan["subject"])
check("Absturzschutz kennt die alten KI-Tags", "KI-Tags/Fuchs" in plan["alt_ki_tagslist"] and "Fuchs" in plan["alt_ki_subject"])
kx2 = {"protokoll": {"a.jpg": {"subject": [], "tagslist": []}}, "alt_csv": {}, "hierarchie": {}}
plan2 = ft.plane_tags(meta, ["Igel", "Laub", "Garten"], kx2, "a.jpg")
check("Mit Protokoll gilt das Protokoll (kein Raten)", "KI-Tags/Fuchs" in plan2["tagslist"] and "Fuchs" in plan2["subject"])
ft.KI_TAGS_ERSETZEN = False
plan3 = ft.plane_tags(meta, ["Igel", "Laub", "Garten"], kx, "a.jpg")
check("KI_TAGS_ERSETZEN = False: nichts wird entfernt", "KI-Tags/Fuchs" in plan3["tagslist"] and "Fuchs" in plan3["subject"])
ft.KI_TAGS_ERSETZEN = True
meta_hs = dict(meta, HierarchicalSubject=["Personen|Anna", "KI-Tags|Fuchs", "Tiere|Hund"])
plan4 = ft.plane_tags(meta_hs, ["Igel", "Laub", "Garten"], kx, "a.jpg")
check("Lightroom-Hierarchie: KI-Tags|Fuchs ebenfalls ersetzt", "KI-Tags|Fuchs" not in plan4["hierarchicalsubject"] and "Tiere|Hund" in plan4["hierarchicalsubject"], plan4["hierarchicalsubject"])

print("4) Hinweis im Vergleichsmodus bei aktiven Überspringen-Schaltern")
tmp, bilder = ordner()
out = lauf(tmp, bilder, ki3, vergleich=True, skip=True)
check("Hinweis erscheint", "Überspringen-Schalter aktiv" in out)
out = lauf(tmp, bilder, ki3, vergleich=True, skip=False)
check("Ohne Schalter kein Hinweis", "Überspringen-Schalter" not in out)

print("5) VERGLEICH_NAME")
tmp, bilder = ordner(n=2)
lauf(tmp, bilder, ki3, vergleich=True)
lauf(tmp, bilder, lambda *a: ("B", ["Rose", "Beet", "Sonne"]), vergleich=True, name="ohne Vorlage")
u = list(csv.DictReader(open(os.path.join(tmp, ft.VERGLEICH_DATEI), encoding="utf-8-sig"), delimiter=";"))
check("Gleiches Modell, zwei Einstellungen nebeneinander",
      u[0]["modell-a | Tags"] == "Igel, Laub, Garten" and u[0]["modell-a (ohne Vorlage) | Tags"] == "Rose, Beet, Sonne", list(u[0].keys()))
check("CSV-Name trägt die Bezeichnung", glob.glob(os.path.join(tmp, "_Tagging_Vergleich_*_ohne_Vorlage.csv")))
check("Keine Schreibvorgänge im Vergleich", not geschrieben)

print("6) Parameter --vergleich")
o = tempfile.mkdtemp()
ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = ""
with contextlib.redirect_stdout(io.StringIO()): r = ft.start_auswahl([o, "--vergleich", "ohne Vorlage", "--ohne-fragen"])
check("--vergleich NAME: Modus an, Bezeichnung gesetzt", r[0] and ft.NUR_VERGLEICHEN and ft.VERGLEICH_NAME == "ohne Vorlage")
ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = "alt"
with contextlib.redirect_stdout(io.StringIO()): ft.start_auswahl([o, "--vergleich", "--ohne-fragen"])
check("--vergleich ohne Namen: Modus an, Bezeichnung aus Einstellungen", ft.NUR_VERGLEICHEN and ft.VERGLEICH_NAME == "alt")
ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = ""
with contextlib.redirect_stdout(io.StringIO()): ft.start_auswahl([o, "--ohne-fragen"])
check("Ohne Parameter bleibt der Modus aus", ft.NUR_VERGLEICHEN is False)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
