# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, glob, tempfile, importlib.util, contextlib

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
stumm = lambda: contextlib.redirect_stdout(io.StringIO())

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

geschrieben = []
def fake_exiftool(args, **k):
    if "-j" in args: return NS(stdout="[]", stderr="")
    geschrieben.append(args); return NS(stdout="    1 image files updated", stderr="")

def ordner(n=1, meta=None):
    tmp = tempfile.mkdtemp(); bilder = {}
    for i in range(n):
        p = os.path.join(tmp, f"{i:02d}.jpg"); open(p, "wb").write(b"\xff\xd8BILD")
        bilder[os.path.normpath(p)] = dict({"SourceFile": p, "Subject": ["Urlaub2020"]}, **(meta or {}))
    return tmp, bilder

def lauf(tmp, bilder, ki, vergleich=False, sperr_datei=None):
    ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = vergleich; ft.VERGLEICH_NAME = ""
    ft.SICHERUNG_ERSTELLEN = False; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.PROBELAUF_ANZAHL = 0
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False; ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.KI_MIN_TAGS = 3; ft.KI_MAX_TAGS = 10; ft.KI_MAX_FEHLER_FOLGE = 5
    ft.SPERR_DATEI = sperr_datei or os.path.join(tempfile.mkdtemp(), "t.lock")
    ft.lese_alle_metadaten = lambda o: bilder
    ft.waehle_modell = lambda: "modell-a"
    ft.analysiere_bild = ki
    ft.run_exiftool = fake_exiftool
    geschrieben.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out): ft.main()
    return out.getvalue()

def csv_status(tmp, art="Auswertung"):
    import csv
    d = sorted(glob.glob(os.path.join(tmp, f"_Tagging_{art}_*.csv")))
    return [z["Status"] for z in csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";")] if d else []

print("A) Ortstag unter KI-Tags/ bleibt ohne Protokoll erhalten (Fehler aus v13)")
ft.KI_TAGS_ERSETZEN = True; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True; ft.DIGIKAM_KI_ELTERNTAG = "KI-Tags"
ft.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.SICHERUNG_ERSTELLEN = False
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False; ft.KI_MIN_TAGS = 3
meta = {"Subject": ["Urlaub2020", "Fuchs", "Musterstadt"], "TagsList": ["Reisen/Urlaub2020", "KI-Tags/Fuchs", "KI-Tags/Musterstadt"], "City": "Musterstadt"}
plan_merker = {}
def fake_schreibe(pfad, b, plan, vb, od, **k): plan_merker["p"] = plan
ft.schreibe_metadaten = fake_schreibe
ft.analysiere_bild = lambda *a: ("B", ["Igel", "Laub", "Garten"])
tmp = tempfile.mkdtemp(); ft.BILD_ORDNER = tmp
kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, "p.json"), "alt_csv": {}}
with stumm(): ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), meta, "m", "p", kx, 1, 1)
p = plan_merker["p"]
check("Musterstadt bleibt in Subject", "Musterstadt" in p["subject"] and "Fuchs" not in p["subject"], p["subject"])
check("KI-Tags/Musterstadt bleibt in der TagsList, KI-Tags/Fuchs ersetzt", "KI-Tags/Musterstadt" in p["tagslist"] and "KI-Tags/Fuchs" not in p["tagslist"], p["tagslist"])
kx_leer = {"protokoll": {}, "alt_csv": {}}   # frisch: der Lauf oben hat für a.jpg schon ein Protokoll angelegt
check("hole_alte_ki mit meta liefert KI-Tags-Pfade", ft.hole_alte_ki(kx_leer, "a.jpg", meta)["tagslist"] == ["KI-Tags/Fuchs", "KI-Tags/Musterstadt"])
check("hole_alte_ki ohne meta wie bisher", ft.hole_alte_ki(kx_leer, "a.jpg")["tagslist"] == [])
check("Nach dem Lauf steht Musterstadt als KI-Tag im Protokoll", "Musterstadt" in kx["protokoll"]["a.jpg"]["subject"])
kx_p = dict(kx, protokoll={"a.jpg": {"subject": [], "tagslist": []}})
check("Mit Protokoll gilt nur das Protokoll", ft.hole_alte_ki(kx_p, "a.jpg", meta) == {"subject": [], "tagslist": []})
meta_ohne_ort = dict(meta, City="Linz")
kx2 = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, "p2.json"), "alt_csv": {}}
with stumm(): ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), meta_ohne_ort, "m", "p", kx2, 1, 1)
check("Passt der Ort nicht mehr zur Datei, wird der alte Ortstag ersetzt", "Musterstadt" not in plan_merker["p"]["subject"], plan_merker["p"]["subject"])

print("B) Zu wenige KI-Tags")
spec2 = importlib.util.spec_from_file_location("ft2", SKRIPT)
ft = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(ft)
tmp, bilder = ordner(8)
out = lauf(tmp, bilder, lambda *a: ("Ein Dokument.", ["Dokument", "Text"]))
st = csv_status(tmp)
check("8 schlichte Bilder mit je 2 Tags: kein Abbruch", len(st) == 8 and "KI-Fehler in Folge" not in out, (len(st), out[-200:]))
# Schritt 330 (Nutzer 13.12.2026): ohne frühere KI-Tags werden wenige Tags nach der Nachfrage trotzdem geschrieben
check("Status 'Aktualisiert' (wenige Tags trotzdem geschrieben)", all(s == "Aktualisiert" for s in st), st[:2])
check("Geschrieben", bool(geschrieben))
tmp, bilder = ordner(8)
out = lauf(tmp, bilder, lambda *a: ("x", []))
check("Leere Antworten: Abbruch nach 5", len(csv_status(tmp)) == 5 and "5 KI-Fehler in Folge" in out)
tmp, bilder = ordner(1)
lauf(tmp, bilder, lambda *a: ("Ein Dokument.", ["Dokument"]), vergleich=True)
import csv
u = list(csv.DictReader(open(os.path.join(tmp, ft.VERGLEICH_DATEI), encoding="utf-8-sig"), delimiter=";"))
# Schritt 330: ein Foto ohne frühere KI-Tags bekommt auch mit nur einem Tag einen Vorschlag (vorher „(Übersprungen …)“)
check("Vergleichsübersicht zeigt den Vorschlag trotz nur einem Tag", u[0]["modell-a | Tags"] == "Dokument", u[0]["modell-a | Tags"])

print("C) Sperrdatei nicht anlegbar")
tmp, bilder = ordner(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["Igel", "Laub", "Garten"]), sperr_datei=tempfile.mkdtemp())   # Ordner statt Datei
check("Schreibender Lauf ohne Doppelstart-Schutz: klarer Abbruch, nichts geschrieben (Schritt 43)",
      "Doppelstart-Schutz konnte nicht eingerichtet werden" in out and len(geschrieben) == 0, out[-300:])
out = lauf(tmp, bilder, lambda *a: ("x", ["Igel", "Laub", "Garten"]), vergleich=True, sperr_datei=tempfile.mkdtemp())
check("Vergleichsmodus (schreibt keine Fotos) läuft ohne Sperre weiter",
      "Doppelstart-Schutz" not in out and "[Vergleich]" in out and len(geschrieben) == 0, out[-300:])
check("Keine falsche Meldung 'läuft bereits'", "läuft auf diesem PC bereits" not in out)

print("D) KI-Antwort mit Text und Klammern vor dem JSON")
vm = {}
check("Text mit {Platzhalter} vor dem JSON",
      ft.parse_ki_antwort('Format {beschreibung, tags}: {"beschreibung": "x", "tags": ["Hund", "Wiese", "Baum"]}', vm)[1] == ["Hund", "Wiese", "Baum"])
check("Fremdes JSON-Objekt davor wird übergangen",
      ft.parse_ki_antwort('{"hinweis": 1} {"beschreibung": "y", "tags": ["Igel", "Moos"]}', vm) == ("Y", ["Igel", "Moos"]))
# (Schritt 122: Beispielwort „Laub“ ersetzt - ist jetzt Synonym für „Blatt“)
check("Verschachtelt: inneres Objekt mit tags", ft.parse_ki_antwort('{"ergebnis": {"tags": ["Katze", "Sofa"]}}', vm)[1] == ["Katze", "Sofa"])
try: ft.parse_ki_antwort('{kaputt} und {"auch": "nichts"}', vm); r = "kein Fehler"
except ValueError as e: r = "ValueError"
check("Kein passendes Objekt -> sauberer Fehler", r == "ValueError")
check("Denkmodell weiterhin korrekt", ft.parse_ki_antwort('Entwurf {"tags": ["E"]}</think>{"beschreibung": "z", "tags": ["Rose", "Beet"]}', vm)[1] == ["Rose", "Beet"])

print("F) Sicherung eines schon bearbeiteten Bildes wird nie ersetzt")
basis = tempfile.mkdtemp(); bild = os.path.join(basis, "a.png")
original = b"\x89PNG-ORIGINAL" * 100
open(bild, "wb").write(original)
ft.SICHERUNG_ORDNER = os.path.join(basis, "Sicherung"); ft.BILD_ORDNER = basis
ft.sichere_original(bild)
open(bild, "wb").write(original + b"METADATEN-AM-ENDE")      # Format, das Metadaten hinten anhängt
ft.sichere_original(bild, bild_bearbeitet=True)
check("Mit Marker: Sicherung bleibt das Original", open(ft.sicherungs_ziel(bild), "rb").read() == original)
ziel = ft.sicherungs_ziel(bild)
open(ziel, "wb").write(original[:300])                        # halbe Kopie aus v10, Bild noch unbearbeitet
open(bild, "wb").write(original)
with stumm(): ft.sichere_original(bild, bild_bearbeitet=False)
check("Ohne Marker: halbe v10-Kopie wird weiterhin repariert", open(ziel, "rb").read() == original)

print("E) Rückgabewerte der Testdateien")
hier = os.path.dirname(os.path.abspath(__file__))
ohne = [os.path.basename(f) for f in glob.glob(os.path.join(hier, "test_*.py"))
        if "sys.exit(1 if fail else 0)" not in open(f, encoding="utf-8").read()]
check("Alle Testdateien setzen den Rückgabewert", not ohne, ohne)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
