# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 418 (Nutzer 16.12.2026): Ort aus den GPS-Daten vor oder nach der KI abfragen („vor der KI“: er geht als Hinweis mit).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, tempfile, contextlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec)
sys.modules["Fotiqueta_kern"] = ft
spec.loader.exec_module(ft)
BP = sys.modules["ft_bildpruefung"]
PF = sys.modules["ft_problemfotos"]
KI = sys.modules["ft_ki"]
ft.GPS_ZU_ORT_AUFLOESEN = True
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.PROBLEMBILDER_UEBERSPRINGEN = ft.UNSCHAERFE_HINWEIS = False
ft.SICHERUNG_ERSTELLEN = False
ft.KI_MIN_TAGS = 3
ft.RECHTSCHREIBPRUEFUNG = False


OT = sys.modules["ft_ort"]
reihenfolge = []
ORT = {"ort": "Musterdorf", "bundesland": "Oberösterreich", "land": "Österreich"}


def lauf(ki_fehler=False, ort=ORT, gps=True, angaben=None):
    """Ein Foto durch verarbeite_bild; gibt (Zeile, Anfragen an die KI, geschriebene Pläne) zurück."""
    tmp = tempfile.mkdtemp()
    ft.BILD_ORDNER = tmp
    reihenfolge.clear()
    anfragen, geschrieben = [], []

    def ki(pfad, modell, prompt, vok):
        reihenfolge.append("ki")
        anfragen.append(prompt)
        if ki_fehler:
            raise RuntimeError("Server weg")
        return "Ein Kirchturm.", ["Kirchturm", "Platz", "Brunnen"]

    def osm(lat, lon):
        reihenfolge.append("ort")
        OT.letzte_ursache = "" if ort else "kein Ort"
        return dict(ort) if ort else None
    ft.analysiere_bild, ft.ermittle_ortsdaten = ki, osm
    ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **k: geschrieben.append((plan, od))
    foto = os.path.join(tmp, "a.jpg")
    meta = {"SourceFile": foto}
    if gps:
        meta.update({"GPSLatitude": 48.1, "GPSLongitude": 14.2})
    if angaben:
        sys.modules["ft_ordnerangaben"].ordner_angaben_speichern(tmp, [], *angaben)
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, ft.KI_PROTOKOLL_DATEI),
          "alt_csv": {}}
    with contextlib.redirect_stdout(io.StringIO()):
        z = ft.verarbeite_bild(foto, meta, "m", "ANFRAGE", kx, 1, 1)
    return z, anfragen, geschrieben


print("1) vor der KI (Standard)")
check("Standard: vor der KI", ft.GPS_ORT_AN_KI is True)
z, anf, ges = lauf()
check("erst OpenStreetMap, dann die KI - nur eine Ortsabfrage", reihenfolge == ["ort", "ki"], reihenfolge)
check("Ort steht in der Anfrage, hinter dem festen Teil", anf[0].startswith("ANFRAGE")
      and "Aufnahmeort laut GPS: Musterdorf, Oberösterreich, Österreich." in anf[0], anf)
check("… mit der Bitte, nichts dazuzudichten", "Nenne nichts, nur weil es zu diesem Ort passt" in anf[0])
check("Ortstags und Status wie bisher", z["Status"] == "Aktualisiert" and z["Ortsdaten_Status"] == "Ort ermittelt"
      and z["Ermittelter_Ort"] == "Musterdorf" and ges[0][1]["ort"] == "Musterdorf"
      and {"Musterdorf", "Kirchturm"} <= set(ges[0][0]["subject"]), (z["Status"], z["Ortsdaten_Status"], ges))
z, anf, ges = lauf(ki_fehler=True)
check("KI-Fehler: Ort steht trotzdem im Bericht", z["Status"].startswith("Fehler KI") and z["Ermittelter_Ort"] == "Musterdorf")
z, anf, ges = lauf(ort=None)
check("Kein Ort gefunden: kein Hinweis an die KI, Foto wird getaggt", "laut GPS" not in anf[0]
      and z["Status"] == "Aktualisiert" and z["Ortsdaten_Status"] == "kein Ort gefunden", z["Ortsdaten_Status"])

print("2) nach der KI")
ft.GPS_ORT_AN_KI = False
z, anf, ges = lauf()
check("erst die KI, dann OpenStreetMap", reihenfolge == ["ki", "ort"], reihenfolge)
check("die KI erfährt den Ort nicht, Ortstags trotzdem", "laut GPS" not in anf[0] and z["Ermittelter_Ort"] == "Musterdorf"
      and "Musterdorf" in ges[0][0]["subject"], anf)
lauf(ki_fehler=True)
check("KI-Fehler: gar keine Abfrage", reihenfolge == ["ki"], reihenfolge)
ft.GPS_ORT_AN_KI = True

print("3) ohne GPS, Ortsauflösung aus")
z, anf, ges = lauf(gps=False)
check("ohne GPS: keine Abfrage", reihenfolge == ["ki"] and "laut GPS" not in anf[0], reihenfolge)
z, anf, ges = lauf(gps=False, angaben=("Musterstadt", "", "Österreich"))
check("ohne GPS: Ort aus den Ordner-Angaben wie bisher", "laut Fotograf: Musterstadt" in anf[0]
      and z["Ermittelter_Ort"] == "Musterstadt", (anf, z["Ortsdaten_Status"]))
ft.GPS_ZU_ORT_AUFLOESEN = False
z, anf, ges = lauf()
check("Ortsauflösung aus: nichts wird gesendet", reihenfolge == ["ki"] and "laut GPS" not in anf[0]
      and z["Ortsdaten_Status"] == "Ortsauflösung aus", (reihenfolge, z["Ortsdaten_Status"]))
ft.GPS_ZU_ORT_AUFLOESEN = True

print("4) Texte in allen Sprachen")
import json
paket = os.path.dirname(os.path.abspath(SKRIPT))
for s in ("de", "en", "es"):
    a = json.load(open(os.path.join(paket, "inhalt", s, "anfrage.json"), encoding="utf-8"))
    o = json.load(open(os.path.join(paket, "sprachen", s, "seite_einstellungen.json"), encoding="utf-8"))["ort_wann"]
    check(f"{s}: Anfrage mit Platzhalter, beide Wahlmöglichkeiten mit Hinweis", "{ort}" in a["gps_ort"]
          and all(o[k][f] for k in ("vorher", "nachher") for f in ("text", "hinweis")) and o["vorher"]["text"] != o["nachher"]["text"])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
