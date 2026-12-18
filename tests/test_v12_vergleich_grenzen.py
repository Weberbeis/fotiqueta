# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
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

def ordner_mit_bildern(n=1, meta_extra=None):
    tmp = tempfile.mkdtemp()
    bilder = {}
    for i in range(n):
        p = os.path.join(tmp, f"{i:02d}.jpg"); open(p, "wb").write(b"\xff\xd8BILD" * 100)
        bilder[os.path.normpath(p)] = dict({"SourceFile": p, "Subject": ["Urlaub2020", "Hund", "Wiese"],
                                            "Keywords": ["Urlaub2020", "Hund", "Wiese"],
                                            "HistorySoftwareAgent": "ExifTool (Fotiqueta)"}, **(meta_extra or {}))
    return tmp, bilder

schreibvorgaenge = []
def fake_exiftool(args, **k):
    if "-j" in args: return NS(stdout="[]", stderr="")
    schreibvorgaenge.append(args); return NS(stdout="    1 image files updated", stderr="")

def lauf(tmp, bilder, ki, modus=None, protokoll=None, **einst):
    ft.BILD_ORDNER = tmp
    ft.NUR_ANALYSIEREN = modus == "analyse"; ft.NUR_VERGLEICHEN = modus == "vergleich"
    ft.SICHERUNG_ERSTELLEN = einst.pop("sicherung", False); ft.SICHERUNG_ORDNER = einst.pop("sicherung_ordner", os.path.join(tempfile.mkdtemp(), "S"))
    ft.GPS_ZU_ORT_AUFLOESEN = False; ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False; ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.PROBELAUF_ANZAHL = einst.pop("probelauf", 0)
    ft.KI_MIN_TAGS = einst.pop("min_tags", 3); ft.KI_MAX_TAGS = einst.pop("max_tags", 10)
    if protokoll is not None:
        json.dump(protokoll, open(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI), "w", encoding="utf-8"))
    ft.lese_alle_metadaten = lambda o: bilder
    ft.waehle_modell = lambda: einst.get("modell", "modell-a")
    ft.analysiere_bild = ki
    ft.run_exiftool = fake_exiftool
    schreibvorgaenge.clear()
    puffer = io.StringIO()
    with contextlib.redirect_stdout(puffer): ft.main()
    return puffer.getvalue()

def csv_zeilen(tmp, art="Auswertung"):
    d = sorted(glob.glob(os.path.join(tmp, f"_Tagging_{art}_*.csv")))
    return list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";")) if d else []

print("1) Leere / zu kurze KI-Antwort")
tmp, bilder = ordner_mit_bildern(1)
prot = {"00.jpg": {"subject": ["Hund", "Wiese"], "tagslist": [], "status": "done", "zeit": "2026-11-18 20:00:00"}}
out = lauf(tmp, bilder, lambda *a: ("", []), protokoll=prot)
z = csv_zeilen(tmp)
check("Leere Antwort -> Fehler KI, nichts geschrieben", z[0]["Status"].startswith("Fehler KI: keine brauchbaren") and not schreibvorgaenge, (z[0]["Status"], schreibvorgaenge))
check("Frühere KI-Tags bleiben im Protokoll", json.load(open(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI)))["00.jpg"]["subject"] == ["Hund", "Wiese"])
tmp, bilder = ordner_mit_bildern(1, {"HistorySoftwareAgent": ""})     # ohne Marker: keine früheren KI-Tags
out = lauf(tmp, bilder, lambda *a: ("x", ["Baum", "See"]))
# Schritt 330 (Nutzer 13.12.2026): nach Nachfrage ohne Ergebnis trotzdem schreiben - wenn das Foto keine früheren KI-Tags hat
_z = csv_zeilen(tmp)[0]
check("2 Tags bei Minimum 3, ohne frühere KI-Tags -> nachgefragt, geschrieben, Problemfoto",
      _z["Status"] == "Aktualisiert" and "Zu wenige KI-Tags (auch nach Nachfrage)" in _z["Hinweis"]
      and "zu wenige KI-Tags geschrieben (2, mindestens 3)" in _z["Hinweis"] and schreibvorgaenge, (_z["Status"], _z["Hinweis"]))
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["Baum", "See"]))       # mit Marker: Tags gelten als frühere KI-Tags
check("2 Tags bei Minimum 3, MIT früheren KI-Tags -> Übersprungen, Bild unverändert",
      csv_zeilen(tmp)[0]["Status"].startswith("Übersprungen (zu wenige KI-Tags: 2") and not schreibvorgaenge)
tmp, bilder = ordner_mit_bildern(8)
out = lauf(tmp, bilder, lambda *a: ("x", []))
check("Leere Antworten zählen für den Abbruch nach 5", len(csv_zeilen(tmp)) == 5 and "5 KI-Fehler in Folge" in out, len(csv_zeilen(tmp)))
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["Baum", "See"]), min_tags=0)
check("KI_MIN_TAGS = 0 schaltet die Prüfung ab", csv_zeilen(tmp)[0]["Status"] == "Aktualisiert")

print("2) Höchstzahl")
tmp, bilder = ordner_mit_bildern(1)
viele = [f"Tag{i:02d}" for i in range(14)]
out = lauf(tmp, bilder, lambda *a: ("x", list(viele)))
z = csv_zeilen(tmp)[0]
check("14 Tags -> die ersten 10", z["KI_Antwort_Tags"] == ", ".join(viele[:10]), z["KI_Antwort_Tags"])
check("Hinweis auf abgeschnittene Tags", "4 weitere KI-Tags abgeschnitten" in z["Hinweis"], z["Hinweis"])
check("Spalten Modell + KI_Antwort_Tags gefüllt", z["Modell"] == "modell-a")

print("3) Vergleichsmodus")
tmp, bilder = ordner_mit_bildern(3)
journal = os.path.join(tmp, ft.KI_PROTOKOLL_DATEI + ".journal")
open(journal, "w").write("\n" + json.dumps({"k": "00.jpg", "e": {"subject": ["Hund"], "tagslist": []}}) + "\n")
journal_vorher = open(journal).read()
sich = os.path.join(tempfile.mkdtemp(), "S")
out = lauf(tmp, bilder, lambda p, *a: (f"Beschreibung A {os.path.basename(p)}", ["Hund", "Wiese", "Sonne", "Gras"]),
           modus="vergleich", sicherung=True, sicherung_ordner=sich, modell="modell-a")
check("Keine Schreibvorgänge an Bildern", not schreibvorgaenge, schreibvorgaenge[:1])
check("Keine Sicherung angelegt", not os.path.exists(sich))
check("Protokoll nicht angelegt, Journal unverändert", not os.path.exists(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI)) and open(journal).read() == journal_vorher)
z = csv_zeilen(tmp, "Vergleich")
check("CSV 'Tagging_Vergleich_*', Status Vergleich", len(z) == 3 and all(r["Status"] == "Vergleich" for r in z), [r["Status"] for r in z])
check("Zeigt, was entfernt würde (alte KI-Tags laut Journal)", "Hund" not in z[0]["KI_Tags_entfernt"] and z[0]["KI_Antwort_Tags"] == "Hund, Wiese, Sonne, Gras")
check("Beschreibung immer sichtbar", z[0]["Neu_Beschreibung"].startswith("Beschreibung A"))
uebersicht = os.path.join(tmp, ft.VERGLEICH_DATEI)
u = list(csv.DictReader(open(uebersicht, encoding="utf-8-sig"), delimiter=";"))
check("Übersicht: 3 Zeilen, Spalten für modell-a", len(u) == 3 and u[0]["modell-a | Tags"] == "Hund, Wiese, Sonne, Gras", u[0].keys())
zaehler = {"n": 0}
def ki_b(p, *a):
    zaehler["n"] += 1
    if zaehler["n"] == 2: raise ConnectionError("weg")
    return ("Beschreibung B", ["Hund", "Rasen", "Garten"])
out = lauf(tmp, bilder, ki_b, modus="vergleich", modell="modell-b")
u = list(csv.DictReader(open(uebersicht, encoding="utf-8-sig"), delimiter=";"))
check("Zweites Modell: neue Spalten, erste bleiben", u[0]["modell-a | Tags"] == "Hund, Wiese, Sonne, Gras" and u[0]["modell-b | Tags"] == "Hund, Rasen, Garten", list(u[0].keys()))
check("Fehler beim zweiten Modell sichtbar markiert", u[1]["modell-b | Tags"].startswith("(Fehler KI"), u[1]["modell-b | Tags"])
out = lauf(tmp, bilder, lambda *a: ("neu", ["Katze", "Sofa", "Decke"]), modus="vergleich", modell="modell-a")
u = list(csv.DictReader(open(uebersicht, encoding="utf-8-sig"), delimiter=";"))
check("Gleiches Modell erneut: Spalte ersetzt, keine Dopplung", u[0]["modell-a | Tags"] == "Katze, Sofa, Decke"
      and list(u[0].keys()).count("modell-a | Tags") == 1 and u[0]["modell-b | Tags"] == "Hund, Rasen, Garten")
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich", modell="modell-c", probelauf=2)
check("Probelauf zählt Vergleichszeilen", len(csv_zeilen(tmp, "Vergleich")) == 2, len(csv_zeilen(tmp, "Vergleich")))
os.remove(uebersicht); os.makedirs(uebersicht)      # gesperrt simulieren (Ziel nicht ersetzbar)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich", modell="modell-d")
check("Gesperrte Übersicht -> Kopie mit Zeitstempel", "gesperrt" in out and glob.glob(os.path.join(tmp, "_Modellvergleich_Uebersicht_*.csv")), out[-300:])

v = tempfile.mkdtemp()
neu_v, alt_v = os.path.join(v, ft.VERGLEICH_DATEI), os.path.join(v, ft.VERGLEICH_DATEI_ALT)
check("Neue Berichte beginnen mit '_' (Schritt 56)", ft.VERGLEICH_DATEI.startswith("_")
      and glob.glob(os.path.join(tmp, "_Tagging_Vergleich_*.csv")) and not glob.glob(os.path.join(tmp, "Tagging_*.csv")))
r1 = ft.vergleich_pfad(v); open(alt_v, "w").close(); r2 = ft.vergleich_pfad(v); open(neu_v, "w").close()
check("Übersicht: neuer Name; nur alte vorhanden -> alte weiterführen; beide -> neue", (r1, r2, ft.vergleich_pfad(v))
      == (neu_v, alt_v, neu_v), (r1, r2))

print("4) Analysemodus schreibfrei")
tmp, bilder = ordner_mit_bildern(1)
journal = os.path.join(tmp, ft.KI_PROTOKOLL_DATEI + ".journal")
open(journal, "w").write("\n" + json.dumps({"k": "00.jpg", "e": {"subject": ["X"], "tagslist": []}}) + "\n")
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="analyse")
check("Journal bleibt, kein Protokoll angelegt", os.path.exists(journal) and not os.path.exists(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI)))

print("5) ExifTool-Lesefehler")
spec2 = importlib.util.spec_from_file_location("ft2", SKRIPT)
ft2 = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(ft2)
ft2.run_exiftool = lambda a, **k: NS(stdout="", stderr="Can't locate Image/ExifTool.pm in @INC")
try: ft2.lese_alle_metadaten(tempfile.mkdtemp()); r = "kein Fehler"
except RuntimeError as e: r = str(e)
check("ExifTool kaputt -> RuntimeError statt 0 Bilder", "konnte nicht lesen" in r, r)
ft2.run_exiftool = lambda a, **k: NS(stdout="", stderr="")
check("Leerer Ordner -> leeres Ergebnis", ft2.lese_alle_metadaten(tempfile.mkdtemp()) == {})
ft2.run_exiftool = lambda a, **k: NS(stdout='[{"SourceFile": "a.jpg"}]', stderr="Error: File format error - b.jpg")
with contextlib.redirect_stdout(io.StringIO()) as o: r = ft2.lese_alle_metadaten(tempfile.mkdtemp())
check("Teilfehler -> Hinweis, Rest wird gelesen", len(r) == 1 and "1 Lesefehler" in o.getvalue())
tmp = tempfile.mkdtemp()
ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False
ft.lese_alle_metadaten = lambda o: (_ for _ in ()).throw(RuntimeError("ExifTool konnte nicht lesen: X"))
with contextlib.redirect_stdout(io.StringIO()) as o: ft.main()
check("main: Abbruch mit Meldung, keine CSV", "[Abbruch] ExifTool konnte nicht lesen" in o.getvalue() and not glob.glob(os.path.join(tmp, "*.csv")))
ft.lese_alle_metadaten = lambda o: {}
with contextlib.redirect_stdout(io.StringIO()) as o: ft.main()
check("main: 0 Bilder -> klare Meldung", "Keine Bilder" in o.getvalue())

print("6) Sicherungsordner im Bilderordner")
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), sicherung=True, sicherung_ordner=os.path.join(tmp, "Sicherung"))
check("Sicherung im Bilderordner -> Abbruch", "überschneiden sich" in out and not schreibvorgaenge and not csv_zeilen(tmp))
aussen = tempfile.mkdtemp(); innen = os.path.join(aussen, "Bilder"); os.makedirs(innen)
out = lauf(innen, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), sicherung=True, sicherung_ordner=aussen)
check("Bilderordner im Sicherungsordner -> Abbruch", "überschneiden sich" in out)
check("Ähnlicher Name ist keine Überschneidung", not ft.liegt_in(tmp + "_Sicherung", tmp))
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich", sicherung=True, sicherung_ordner=os.path.join(tmp, "S"))
check("Im Vergleichsmodus kein Abbruch (es wird nichts gesichert)", "überschneiden" not in out and csv_zeilen(tmp, "Vergleich"))

print("7) Sperre gegen Doppelstart")
fremd = ft.LaufSperre(ft.SPERR_DATEI); fremd.erwerben()      # simuliert einen laufenden ersten Lauf
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Zweiter Lauf bricht ab, solange der erste läuft", "läuft auf diesem PC bereits" in out and not schreibvorgaenge, out[-200:])
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich")
check("Vergleichsmodus braucht keine Sperre", "Vergleich" in out and "bereits" not in out)
fremd.freigeben()
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Nach Ende des ersten Laufs geht es wieder", "bereits" not in out and schreibvorgaenge)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Eigene Sperre wird nach dem Lauf freigegeben", "bereits" not in out)

print("8) Prompt")
ft.BIBLIOTHEK_KI_REGELN = []          # wie eine Regel-Bibliothek, in der alle Regeln abgeschaltet sind
ft.PROMPT_REGELN = ["Regel eins.", "Regel zwei."]
p = ft.baue_prompt(["Hund", "Wiese"])
check("Regeln nummeriert enthalten", "(1) Regel eins." in p and "(2) Regel zwei." in p)
check("Keine Verben, Vokabular nur wenn passend", "keine Verben" in p and "nur weil er in der Liste steht" in p)
ft.PROMPT_REGELN = []
check("Ohne Regeln kein 'Regeln:'", "Regeln:" not in ft.baue_prompt([]))
check("Beschreibung: nur Sichtbares, keine Bemerkungen über Fehlendes/das Foto (Schritt 64)",
      "nicht zu sehen ist" in ft.baue_prompt([]) and "keine Angaben zum Foto selbst" in ft.baue_prompt([]))
ft.BIBLIOTHEK_KI_REGELN = None
check("Ohne Bibliothek gelten die eingebauten Regeln", "(1) " + ft.EINGEBAUTE_KI_REGELN[0] in ft.baue_prompt([]))
check("Standard-Regeln vorhanden", len(importlib.util.module_from_spec(spec).__dict__) >= 0 and "Bildschirmen" in open(os.path.join(os.path.dirname(SKRIPT), "inhalt", "de", "anfrage.json"), encoding="utf-8").read())   # Schritt 237

print("9) Für die Oberfläche")
erzeugt = []
ft.OpenAI = lambda **k: erzeugt.append(k) or NS(with_options=lambda **o: NS(models=NS(list=lambda: NS(data=[NS(id="m")]))))
ft.LM_STUDIO_URL = "http://127.0.0.1:9999/v1"
check("modell_liste nutzt aktuelle Adresse", ft.modell_liste() == ["m"] and erzeugt[-1]["base_url"] == "http://127.0.0.1:9999/v1")
ft.geo_abgeschaltet, ft.geo_fehler_folge = True, 7
tmp, bilder = ordner_mit_bildern(1)
lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Ortsauflösung pro Lauf zurückgesetzt", ft.geo_abgeschaltet is False and ft.geo_fehler_folge == 0)

print("10) Standardwerte auf Genauigkeit")
frisch = importlib.util.module_from_spec(spec); spec.loader.exec_module(frisch)
check("MAX_BILDSEITE 1536, TAG_ANZAHL 4-6, MAX_VORLAGE_TAGS 40, KI_MIN_TAGS 3, KI_MAX_TAGS 10",
      (frisch.MAX_BILDSEITE, frisch.TAG_ANZAHL, frisch.MAX_VORLAGE_TAGS, frisch.KI_MIN_TAGS, frisch.KI_MAX_TAGS) == (1536, "4-6", 40, 3, 10))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
