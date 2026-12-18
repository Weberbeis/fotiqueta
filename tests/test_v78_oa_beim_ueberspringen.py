# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 360 (Nutzer 13.12.2026, Variante A): übersprungene Fotos (schon mit diesem Modell / bereits getaggt)
# bekommen trotzdem die Ordner-Angaben - ohne KI, nur wenn etwas fehlt; KI-Tags, Beschreibung und Modell bleiben.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, tempfile, contextlib, importlib.util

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
OA = sys.modules["ft_ordnerangaben"]
ft.GPS_ZU_ORT_AUFLOESEN = False
ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.PROBLEMBILDER_UEBERSPRINGEN = ft.UNSCHAERFE_HINWEIS = False
ft.SICHERUNG_ERSTELLEN = False
ft.RECHTSCHREIBPRUEFUNG = False
ft.GLEICHES_MODELL_UEBERSPRINGEN = True
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False
ft.NUR_VERGLEICHEN = ft.NUR_ANALYSIEREN = False


def lauf(tmp, meta, protokoll, alben=(), tags=""):
    ft.BILD_ORDNER = tmp
    OA.ordner_angaben_cache_leeren()
    if alben or tags:
        OA.ordner_angaben_speichern(tmp, tags, "", "", "", alben=", ".join(alben))
    elif os.path.exists(os.path.join(tmp, OA.ORDNER_ANGABEN_DATEI)):
        os.remove(os.path.join(tmp, OA.ORDNER_ANGABEN_DATEI))
    OA.ordner_angaben_cache_leeren()
    ki, geschrieben = [], []
    ft.analysiere_bild = lambda *a, **k: ki.append(a) or ("neu", ["Neu1", "Neu2", "Neu3"])
    ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **k: geschrieben.append((b, plan))
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": protokoll,
          "protokoll_pfad": os.path.join(tmp, ft.KI_PROTOKOLL_DATEI), "alt_csv": {}}
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        z = ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), meta, "m", "ANFRAGE", kx, 1, 1)
    return z, ki, geschrieben, kx, out.getvalue()


tmp = tempfile.mkdtemp()
pfad = os.path.join(tmp, "a.jpg")
ft.BILD_ORDNER = tmp
schl = sys.modules["ft_protokoll"].protokoll_schluessel(pfad)
meta = {"SourceFile": pfad, "Subject": ["Hund", "Wiese"], "Description": "Ein Hund auf der Wiese."}


def protokoll():
    return {schl: {"status": "done", "modell": "m", "subject": ["Hund", "Wiese"], "tagslist": [],
                   "beschreibungen": ["Ein Hund auf der Wiese."]}}


print("1) ohne Ordner-Angaben: übersprungen, nichts geschrieben")
z, ki, ges, kx, out = lauf(tmp, dict(meta), protokoll())
check("Status übersprungen, keine KI, nichts geschrieben",
      z["Status"] == "Übersprungen (schon mit diesem Modell getaggt)" and not ki and not ges, (z["Status"], ki, ges))

print("2) Album fehlt: nachgetragen, ohne KI")
z, ki, ges, kx, out = lauf(tmp, dict(meta), protokoll(), alben=["Dezember"])
plan = ges[0][1] if ges else {}
check("Status bleibt übersprungen, keine KI-Anfrage", z["Status"] == "Übersprungen (schon mit diesem Modell getaggt)"
      and not ki, (z["Status"], ki))
check("geschrieben: Album dazu, Hund/Wiese bleiben, keine neue Beschreibung",
      ges and ges[0][0] == "" and "Album/Dezember" in (plan.get("tagslist") or [])
      and {"Hund", "Wiese"} <= set(plan.get("subject", [])), ges)
check("Hinweis „Ordner-Angaben nachgetragen“", "Ordner-Angaben nachgetragen" in z["Hinweis"], z["Hinweis"])
e = kx["protokoll"].get(schl, {})
check("Protokoll: Modell und KI-Tags unverändert", e.get("modell") == "m" and set(e.get("subject", [])) >= {"Hund", "Wiese"},
      e)

print("3) Album schon im Foto: übersprungen, nichts geschrieben")
m2 = dict(meta, Subject=["Hund", "Wiese", "Album/Dezember"], TagsList=["Album/Dezember"])
check("ordner_angaben_fehlen erkennt das vorhandene Album",
      not ft.ordner_angaben_fehlen(m2, {"alben": ["Dezember"], "tags": []}, ""))
z, ki, ges, kx, out = lauf(tmp, m2, protokoll(), alben=["Dezember"])
check("nichts geschrieben", z["Status"] == "Übersprungen (schon mit diesem Modell getaggt)" and not ges and not ki,
      (z["Status"], ges))

print("4) fester Tag fehlt, bereits getaggt (ohne Protokoll): nachgetragen, Modell nicht gemerkt")
ft.GLEICHES_MODELL_UEBERSPRINGEN, ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False, True
z, ki, ges, kx, out = lauf(tmp, dict(meta), {}, tags="Urlaub")
check("bereits getaggt: fester Tag geschrieben, keine KI", z["Status"] == "Übersprungen (bereits getaggt / digiKam)"
      and not ki and ges and "Urlaub" in ges[0][1].get("subject", []), (z["Status"], ges))
check("kein „mit diesem Modell getaggt“ im Protokoll", not kx["protokoll"].get(schl, {}).get("modell"),
      kx["protokoll"].get(schl))
check("fehlt-Prüfung: fester Tag", ft.ordner_angaben_fehlen(dict(meta), {"tags": ["Urlaub"]}, "")
      and not ft.ordner_angaben_fehlen(dict(meta), {"tags": ["hund"]}, ""))

print("5) Vergleichslauf: nie schreiben")
ft.NUR_VERGLEICHEN = True
z, ki, ges, kx, out = lauf(tmp, dict(meta), {}, tags="Urlaub")
check("Vergleich: übersprungen, nichts geschrieben", z["Status"] == "Übersprungen (bereits getaggt / digiKam)"
      and not ges, (z["Status"], ges))
ft.NUR_VERGLEICHEN = False

print("6) Schritt 369: aus den Ordner-Angaben genommenes Album kommt beim Lauf heraus")
tmp6 = tempfile.mkdtemp()
OA.ordner_angaben_speichern(tmp6, "", alben=["Test", "Dezember"])
OA.ordner_angaben_speichern(tmp6, "", alben=["Dezember"])
a6 = OA.ordner_angaben_lesen(tmp6)
check("Speichern merkt „Test“ als entfernt", a6["alben_entfernt"] == ["Test"] and a6["alben"] == ["Dezember"], a6)
OA.ordner_angaben_speichern(tmp6, "", alben=["Dezember", "test"])
check("wieder eingetragen: aus der Merkliste", OA.ordner_angaben_lesen(tmp6)["alben_entfernt"] == [])
OA.ordner_angaben_speichern(tmp6, "", alben=[])
check("alles entfernt: Datei bleibt mit Merkliste", OA.ordner_angaben_lesen(tmp6)["alben_entfernt"] == ["Dezember", "test"]
      and os.path.isfile(os.path.join(tmp6, OA.ORDNER_ANGABEN_DATEI)))
OA.ordner_angaben_cache_leeren()
w6 = OA.ordner_angaben_fuer_foto(os.path.join(tmp6, "a.jpg"))
check("wirksam: alben_weg", sorted(x.lower() for x in w6["alben_weg"]) == ["dezember", "test"], w6)
ft.GLEICHES_MODELL_UEBERSPRINGEN, ft.BEREITS_GETAGGTE_UEBERSPRINGEN = True, False
ft.BILD_ORDNER = tmp6
pfad6 = os.path.join(tmp6, "a.jpg")
schl6 = sys.modules["ft_protokoll"].protokoll_schluessel(pfad6)
m6 = {"SourceFile": pfad6, "Subject": ["Hund", "Test"], "TagsList": ["Album/Test"], "Description": "x"}
check("fehlt-Prüfung erkennt das herauszunehmende Album", ft.ordner_angaben_fehlen(m6, w6, ""))
ges6 = []
ft.analysiere_bild = lambda *a, **k: (_ for _ in ()).throw(AssertionError("KI gefragt"))
ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **k: ges6.append(plan)
kx6 = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {schl6: {"status": "done", "modell": "m", "subject": ["Hund"],
                                                                   "tagslist": []}},
       "protokoll_pfad": os.path.join(tmp6, ft.KI_PROTOKOLL_DATEI), "alt_csv": {}}
with contextlib.redirect_stdout(io.StringIO()):
    z6 = ft.verarbeite_bild(pfad6, m6, "m", "ANFRAGE", kx6, 1, 1)
check("übersprungenes Foto: Album herausgenommen, ohne KI",
      ges6 and "Album/Test" not in (ges6[0].get("tagslist") or []) and "Hund" in ges6[0]["subject"]
      and "Test" not in ges6[0]["subject"] and "Album entfernt" in z6["Hinweis"], (ges6, z6["Hinweis"]))
z6["Hinweis"] += "; Ordner-Angaben nachgetragen (ohne KI)"
with contextlib.redirect_stdout(io.StringIO()):
    ft.ordner_angaben_entfernt_nach_lauf({pfad6: m6}, [z6])
check("nach dem Lauf: Merkliste geleert (Foto wurde geschrieben)", OA.ordner_angaben_lesen(tmp6)["alben_entfernt"] == []
      and not os.path.isfile(os.path.join(tmp6, OA.ORDNER_ANGABEN_DATEI)))
OA.ordner_angaben_speichern(tmp6, "", alben=["Test"])
OA.ordner_angaben_speichern(tmp6, "", alben=[])
with contextlib.redirect_stdout(io.StringIO()):
    ft.ordner_angaben_entfernt_nach_lauf({pfad6: m6}, [dict(z6, Status="Übersprungen (zu dunkel)", Hinweis="")])
check("Foto nicht geschrieben: Merkliste bleibt", OA.ordner_angaben_lesen(tmp6)["alben_entfernt"] == ["Test"])

print("7) Schritt 424: auch Fotos, die die KI auslässt, bekommen die Ordner-Angaben")
BP = sys.modules["ft_bildpruefung"]
PF = sys.modules["ft_problemfotos"]
ft.GLEICHES_MODELL_UEBERSPRINGEN = ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False


def auslassen(antwort=("x", ["Bank"]), alt=None, alben=("November",), unscharf=False, vergleich=False, wenige=False):
    t7 = tempfile.mkdtemp()
    ft.BILD_ORDNER = t7
    OA.ordner_angaben_cache_leeren()
    if alben:
        OA.ordner_angaben_speichern(t7, "Ausflug", alben=list(alben))
    OA.ordner_angaben_cache_leeren()
    ges, p7 = [], os.path.join(t7, "a.jpg")
    ft.analysiere_bild = lambda *a, **k: (antwort[0], list(antwort[1]))
    ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **k: ges.append((b, plan, k))
    alt_pb, BP.pruefe_bild = BP.pruefe_bild, lambda p: {"art": "unscharf" if unscharf else None, "unscharf": False, "helligkeit": 150,
                                                        "streuung": 50, "schaerfe": 15}
    ft.PROBLEMBILDER_UEBERSPRINGEN, ft.NUR_VERGLEICHEN, ft.WENIGE_TAGS_SCHREIBEN = unscharf, vergleich, wenige
    s7 = sys.modules["ft_protokoll"].protokoll_schluessel(p7)
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {s7: alt} if alt else {},
          "protokoll_pfad": os.path.join(t7, ft.KI_PROTOKOLL_DATEI), "alt_csv": {}}
    m7 = {"SourceFile": p7, "Subject": list(alt["subject"]) if alt else []}
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            z = ft.verarbeite_bild(p7, m7, "m", "ANFRAGE", kx, 1, 1)
            ft.ordner_angaben_offen_nach_lauf({p7: m7}, [z])
    finally:
        BP.pruefe_bild = alt_pb
        ft.PROBLEMBILDER_UEBERSPRINGEN, ft.NUR_VERGLEICHEN, ft.WENIGE_TAGS_SCHREIBEN = False, False, True
    return z, ges, kx["protokoll"].get(s7, {}), out.getvalue(), OA.ordner_angaben_offen(t7)


art7 = next(k for k, v in BP.GRUND.items() if "unscharf" in v)
for name, arg, status in (
        ("zu wenige KI-Tags", {"antwort": ("x", ["Bank"])}, "Übersprungen (zu wenige KI-Tags: 1"),
        ("keine brauchbaren Tags", {"antwort": ("x", [])}, "Fehler KI: keine brauchbaren Tags")):
    z, ges, e, out, offen = auslassen(**arg)
    check(f"{name}: Album und fester Tag geschrieben, kein KI-Tag, keine Beschreibung", len(ges) == 1 and ges[0][0] == ""
          and "Album/November" in (ges[0][1].get("tagslist") or []) and "Ausflug" in ges[0][1]["subject"]
          and "Bank" not in ges[0][1]["subject"], ges)
    check("… Status bleibt, Hinweis sagt es, gilt nicht als getaggt", z["Status"].startswith(status)
          and "Ordner-Angaben nachgetragen" in z["Hinweis"] and not e.get("modell") and ges[0][2].get("marker_vorhanden"),
          (z["Status"], z["Hinweis"], e))
    check("… das gelbe „!“ verschwindet", offen is False, offen)
    check("… Ausgabe ohne Widerspruch", "nachgetragen" in out and "bleibt unverändert" not in out and out.count("[1/1]") == 1, out)
z, ges, e, out, offen = auslassen(alt={"status": "done", "modell": "m", "subject": ["Hund", "Wiese"], "tagslist": []})
check("frühere KI-Tags bleiben dabei im Foto", ges and {"Hund", "Wiese", "Ausflug"} <= set(ges[0][1]["subject"])
      and not ges[0][1]["entfernt"], ges)
z, ges, e, out, offen = auslassen(alben=())
check("ohne Ordner-Angaben wie bisher: nichts geschrieben, „Bild bleibt unverändert“", not ges and "bleibt unverändert" in out
      and "nachgetragen" not in z["Hinweis"], (ges, out))
z, ges, e, out, offen = auslassen(vergleich=True)
check("Vergleichsmodus schreibt nie", not ges and offen is True, (ges, offen))
BP_art, BP_alt = art7, BP.pruefe_bild
ft.PROBLEMBILDER_UEBERSPRINGEN = True
t8 = tempfile.mkdtemp(); ft.BILD_ORDNER = t8; p8 = os.path.join(t8, "a.jpg")
OA.ordner_angaben_speichern(t8, "", alben=["November"]); OA.ordner_angaben_cache_leeren()
ges8 = []
ft.analysiere_bild = lambda *a, **k: (_ for _ in ()).throw(AssertionError("KI gefragt"))
ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **k: ges8.append(plan)
_mt = BP.messwerte_text
try:
    BP.pruefe_bild, BP.messwerte_text = lambda p: {"art": BP_art, "unscharf": True}, lambda p: "Schärfe 15"
    with contextlib.redirect_stdout(io.StringIO()):
        z8 = ft.verarbeite_bild(p8, {"SourceFile": p8}, "m", "ANFRAGE", {"vokabular_map": {}, "hierarchie": {}, "protokoll": {},
                                "protokoll_pfad": os.path.join(t8, ft.KI_PROTOKOLL_DATEI), "alt_csv": {}}, 1, 1)
finally:
    BP.pruefe_bild, BP.messwerte_text, ft.PROBLEMBILDER_UEBERSPRINGEN = BP_alt, _mt, False
check("völlig unscharf: ohne KI übersprungen, Album trotzdem geschrieben", z8["Status"].startswith("Übersprungen (")
      and "unscharf" in z8["Status"] and ges8 and "Album/November" in ges8[0]["tagslist"] and z8["Hinweis"].startswith("Schärfe 15"),
      (z8["Status"], z8["Hinweis"], ges8))
check("… bleibt Problemfoto", BP.grund_zum_ansehen(z8), z8["Status"])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
