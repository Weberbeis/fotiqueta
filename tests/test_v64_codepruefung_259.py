# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 259: die 15 Befunde der Code-Prüfung (max) nach Schritt 258 - alte Schreibweise nur für das geprüfte Feld,
# unlesbare Bibliotheken (eingebaute Einträge, Schutzliste, Umstellung), zu tiefes JSON, Journal, BOM, CSV-Schutz mit
# Leerzeichen, Zahlen als feste Tags, Berichte mit gleicher Zeit.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, csv, io, tempfile, importlib.util, contextlib, stat, random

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
tmp = os.path.realpath(tempfile.mkdtemp())
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db
import gui_einstellungen as GE
Z = sys.modules["ft_zahlen"]
P = sys.modules["ft_protokoll"]
OA = sys.modules["ft_ordnerangaben"]
E = sys.modules["ft_einstellungen"]
B = sys.modules["ft_bibliotheken"]
X = sys.modules["ft_exiftool"]
import ft_tageditor as TE
import ft_gesichter as G
import ft_problemfotos as PF
import ft_verknuepfung as V
import ft_inhalt

ok = fail = 0
TIEF = "[" * 1500 + "]" * 1500                  # lesbar, aber json.dump schreibt es nicht mehr


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def datei(pfad, inhalt="x", kodierung="utf-8"):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    if isinstance(inhalt, bytes):
        with open(pfad, "wb") as f:
            f.write(inhalt)
    else:
        with open(pfad, "w", encoding=kodierung) as f:
            f.write(inhalt)
    return pfad


def still(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


print("1) Alte Schreibweise: nur das geprüfte Feld, nie das geschützte andere")
w = os.path.join(tmp, "plan_neu")
datei(os.path.join(w, "_-Strand.jpg"))
datei(os.path.join(w, "(1) -Urlaub.jpg"))
still(db.erstelle_plan, w)
plan = db.lies(db.plan_datei(w))
check("Plan: Neu ohne „'“ gelesen", sorted(z["Neu"] for z in plan) == ["-Strand.jpg", "-Urlaub.jpg"], plan)
check("alte_schreibweise lässt den frischen Plan unverändert",
      [z["Neu"] for z in db.alte_schreibweise(db.plan_datei(w), db.lies(db.plan_datei(w)), "Alt")]
      == [z["Neu"] for z in plan])
still(db.los, w)
namen = sorted(n for n in os.listdir(w) if n.endswith(".jpg"))
check("Umbenannt ohne Apostroph", namen == ["-Strand.jpg", "-Urlaub.jpg"], namen)
# Rückgängig nach „Ordnerstruktur bauen“: Neu (ungeschützt) liegt auf der Platte, Alt ist geschützt
w2 = os.path.join(tmp, "einsortiert")
datei(os.path.join(w2, "2023", "03", "-foto.jpg"))
log = os.path.join(tmp, "rueck.csv")
db.schreibe(log, [{"Ordner": w2, "Neu": os.path.join("2023", "03", "-foto.jpg"), "Alt": "-foto.jpg"}], db.RUECK_FELDER)
check("Rückgängig-Protokoll: Alt bleibt „-foto.jpg“", db.alte_schreibweise(log, db.lies(log))[0]["Alt"] == "-foto.jpg",
      db.alte_schreibweise(log, db.lies(log)))
# Altes Protokoll (vor 255, ohne Schutz): wörtlicher Name gilt weiter
w3 = os.path.join(tmp, "alt255")
datei(os.path.join(w3, "'=neu.jpg"))
alt_log = os.path.join(tmp, "alt255.csv")
with open(alt_log, "w", encoding="utf-8-sig", newline="") as f:
    s = csv.DictWriter(f, fieldnames=db.RUECK_FELDER, delimiter=";")
    s.writeheader()
    s.writerow({"Ordner": w3, "Neu": "'=neu.jpg", "Alt": "'=alt.jpg"})
z = db.alte_schreibweise(alt_log, db.lies(alt_log))[0]
check("Altes Protokoll: ganze Zeile wörtlich", (z["Neu"], z["Alt"]) == ("'=neu.jpg", "'=alt.jpg"), z)

print("2) programm_pfad: nur .exe/.com")
alt_path, alt_ext = os.environ.get("PATH", ""), os.environ.get("PATHEXT")
try:
    a, b = os.path.join(tmp, "p1"), os.path.join(tmp, "p2")
    for n in ("fq_probe259.py", "fq_probe259.vbs", "fq_probe259.bat", "fq_probe259.cmd"):
        datei(os.path.join(a, n))
    datei(os.path.join(b, "fq_probe259.exe"))
    os.environ["PATH"], os.environ["PATHEXT"] = a + os.pathsep + b, ".COM;.EXE;.BAT;.CMD;.VBS;.JS;.PY"
    check(".exe gewinnt gegen Skripte davor", os.path.normcase(X.programm_pfad("fq_probe259"))
          == os.path.normcase(os.path.join(b, "fq_probe259.exe")), X.programm_pfad("fq_probe259"))
    os.environ["PATH"] = a
    check("Nur ein Skript: voller .exe-Pfad im Programmordner (nicht das Skript)",
          X.programm_pfad("fq_probe259").lower().endswith(".exe")
          and os.path.dirname(X.programm_pfad("fq_probe259")) != a, X.programm_pfad("fq_probe259"))
finally:
    os.environ["PATH"] = alt_path
    if alt_ext is None:
        os.environ.pop("PATHEXT", None)
    else:
        os.environ["PATHEXT"] = alt_ext

print("3) Unlesbare Bibliotheken: eingebaute Einträge, Hinweis einmal, Schutzliste gemeldet")
alt_ts, alt_bo, alt_sa = E.TAG_SPRACHE, E.BIBLIOTHEK_ORDNER, E.SCHUTZLISTE_AKTIV
E.TAG_SPRACHE, E.SCHUTZLISTE_AKTIV = "de", True
bib = os.path.join(tmp, "Bib")
de = B.bibliothek_sprach_ordner(bib, "de")
still(B.lade_bibliotheken, bib)                                # legt alle Dateien an
ansi = "# Bibliothek-Stand: 1\nf\xfcr B\xe4ume\n".encode("cp1252")
datei(os.path.join(de, B.bibliothek_dateiname("ki_regeln", "de")), ansi)
datei(os.path.join(de, B.bibliothek_dateiname("synonyme", "de")), "# Bibliothek-Stand: 1\nGr\xf6\xdfe = X\n".encode("cp1252"))
datei(os.path.join(de, B.bibliothek_dateiname("geschuetzt", "de")), "# Bibliothek-Stand: 1\nJ\xe4nner 2020\n".encode("cp1252"))
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    syn, unerw, info = B.lade_bibliotheken(bib)
ausgabe = puffer.getvalue()
check("KI-Regeln: eingebaute gelten", B.ki_regeln()[:len(ft_inhalt.eingebaute_regeln("de"))] == ft_inhalt.eingebaute_regeln("de")
      and len(ft_inhalt.eingebaute_regeln("de")) > 0, B.ki_regeln())
check("Synonyme: eingebaute gelten", len(syn) >= len(ft_inhalt.liste("synonyme", "de")) > 100, len(syn))
check("Schutzliste unlesbar gemeldet", info.get("schutz_unlesbar") and info["schutz_unlesbar"][0]
      == B.bibliothek_dateiname("geschuetzt", "de"), info.get("schutz_unlesbar"))
check("Hinweis je Datei nur einmal", ausgabe.count(B.bibliothek_dateiname("ki_regeln", "de")) == 1, ausgabe)
eigene = datei(os.path.join(de, B.bibliothek_dateiname("eigene", "de")), "B\xe4ume = Baum\n".encode("cp1252"))
for name, f in (("In Bibliothek übernehmen", lambda: B.uebernimm_eigene_synonyme(bib, {"a": "b"})),
                ("Tag schützen", lambda: B.setze_schutz(bib, "Feuerwehr"))):
    try:
        still(f)
        check(f"{name}: meldet unlesbar", False)
    except OSError as e:
        check(f"{name}: meldet unlesbar (OSError)", isinstance(e, B.BibliothekUnlesbar), repr(e))
    except Exception as e:                              # noqa: BLE001
        check(f"{name}: meldet unlesbar (OSError)", False, repr(e))
# Umstellung alter Einstellungen: Feld bleibt, Hinweis kommt
try:
    E.BIBLIOTHEK_ORDNER = bib
    regeln = list(E.EINGEBAUTE_KI_REGELN)
    e_alt = datei(os.path.join(tmp, "e_alt.json"), json.dumps({"_synonyme_stand": 20,
                                                                "PROMPT_REGELN": "\n".join(regeln[1:] + ["Eigene Regel."])}))
    werte = still(GE.lade_einstellungen, e_alt)
    check("Umstellung gescheitert: Feld bleibt vollständig", regeln[1] in werte["PROMPT_REGELN"]
          and "Eigene Regel." in werte["PROMPT_REGELN"], werte["PROMPT_REGELN"])
    check("… mit Hinweis", bool(GE.LADE_FEHLER), GE.LADE_FEHLER)
finally:
    E.BIBLIOTHEK_ORDNER = alt_bo
# Gesperrte Bibliothek mit altem Stand: gilt weiter, die übrigen auch
bib2 = os.path.join(tmp, "Bib2")
still(B.lade_bibliotheken, bib2)
de2 = B.bibliothek_sprach_ordner(bib2, "de")
schutz = datei(os.path.join(de2, B.bibliothek_dateiname("geschuetzt", "de")), "# Bibliothek-Stand: 1\nFeuerwehr\n")
syn_datei = os.path.join(de2, B.bibliothek_dateiname("synonyme", "de"))
with open(syn_datei, encoding="utf-8") as f:
    syn_text = f.read()
import re as _re
datei(syn_datei, _re.sub(r"Bibliothek-Stand: \d+", "Bibliothek-Stand: 1", syn_text) + "tuna = Thunfisch\n")
os.chmod(syn_datei, stat.S_IREAD)
try:
    with contextlib.redirect_stdout(io.StringIO()):
        syn2, _, info2 = B.lade_bibliotheken(bib2)
    check("Schreibgeschützt: Datei gilt mit altem Inhalt", syn2.get("tuna") == "Thunfisch", syn2.get("tuna"))
    check("Schutzliste geladen (nicht alles verworfen)", "feuerwehr" in B.geschuetzte_tags(), B.geschuetzte_tags())
finally:
    os.chmod(syn_datei, stat.S_IREAD | stat.S_IWRITE)
datei(os.path.join(de2, B.bibliothek_dateiname("unerwuenscht", "de")), "# Bibliothek-Stand: " + "9" * 5000 + "\nxyz\n")
try:
    _, unerw2, _ = still(B.lade_bibliotheken, bib2)
    check("Riesige Standnummer: kein Absturz", "xyz" in unerw2)
except Exception as e:                                  # noqa: BLE001
    check("Riesige Standnummer: kein Absturz", False, repr(e))
still(B.lade_bibliotheken, "")
E.TAG_SPRACHE, E.SCHUTZLISTE_AKTIV = alt_ts, alt_sa

print("4) Zu tiefes JSON gilt beim Laden als unlesbar")
check("zu_tief", Z.zu_tief(json.loads(TIEF)) and not Z.zu_tief({"a": [{"b": [1]}]}) and not Z.zu_tief("x"))
p = datei(os.path.join(tmp, "p_tief", E.KI_PROTOKOLL_DATEI), json.dumps({"a.jpg": json.loads(TIEF)}))
try:
    P.lade_ki_protokoll(p)
    check("KI-Protokoll Tiefe 1.500: ValueError", False)
except ValueError:
    check("KI-Protokoll Tiefe 1.500: ValueError", True)
pj = os.path.join(tmp, "p_j", E.KI_PROTOKOLL_DATEI)
datei(P.journal_pfad(pj), ('{"k": "a.jpg", "e": ' + "1" * 5000 + '}\n{"k": "b.jpg", "e": ' + TIEF + '}\n'
                           '{"k": "c.jpg", "e": 3}\n'))
try:
    check("Journal: riesige Zahl / zu tief nur diese Zeilen verworfen", P.lade_ki_protokoll(pj) == {"c.jpg": 3})
except Exception as e:                                  # noqa: BLE001
    check("Journal: riesige Zahl / zu tief nur diese Zeilen verworfen", False, repr(e))
pd = os.path.join(tmp, "p_d", E.KI_PROTOKOLL_DATEI)
datei(P.journal_pfad(pd), b'{"k": "a\xff.jpg", "e": 1}\n{"k": "c.jpg", "e": 3}\n')
P.kompaktiere_ki_protokoll(P.lade_ki_protokoll(pd), pd)
check("Beschädigtes Journal bleibt als .defekt", os.path.isfile(P.journal_pfad(pd) + ".defekt")
      and not os.path.exists(P.journal_pfad(pd)), os.listdir(os.path.dirname(pd)))
pn = os.path.join(tmp, "p_n", E.KI_PROTOKOLL_DATEI)
datei(P.journal_pfad(pn), '{"k": "c.jpg", "e": 3}\n{"k": "d.jpg"')
P.kompaktiere_ki_protokoll(P.lade_ki_protokoll(pn), pn)
check("Nur abgebrochene letzte Zeile: Journal weg, keine .defekt", os.listdir(os.path.dirname(pn)) == [E.KI_PROTOKOLL_DATEI],
      os.listdir(os.path.dirname(pn)))
datei(TE._editor_einstellungs_pfad(), json.dumps({"kachel": json.loads(TIEF)}))
check("Tag-Editor-Einstellungen zu tief: Standard", TE.editor_einstellung("kachel", 120) == 120)
TE.editor_einstellung_setzen("kachel", 180)
check("… danach wieder speicherbar", TE.editor_einstellung("kachel") == 180)
datei(TE._editor_einstellungs_pfad(), "[" * 30000)
check("Tag-Editor-Einstellungen RecursionError: Standard", TE.editor_einstellung("kachel", 120) == 120)
gj = datei(os.path.join(tmp, "g", "index.json"), json.dumps({"fotos": json.loads(TIEF)}))
for inhalt, name in ((json.dumps({"fotos": json.loads(TIEF)}), "zu tief"), ("[" * 30000, "RecursionError"),
                     ("[1]", "keine Tabelle")):
    datei(gj, inhalt)
    try:
        G._lies_json(gj)
        check(f"Gesichter-Daten {name}: ValueError", False)
    except ValueError:
        check(f"Gesichter-Daten {name}: ValueError", True)
    except Exception as e:                              # noqa: BLE001
        check(f"Gesichter-Daten {name}: ValueError", False, repr(e))
po = os.path.join(tmp, "pf")
datei(PF.datei_pfad(po), json.dumps({"fotos": {"a.jpg": json.loads(TIEF)}, "geprueft": {}}))
try:
    PF.lade(po)
    check("Problemfotos zu tief: ValueError", False)
except ValueError:
    check("Problemfotos zu tief: ValueError", True)
w4 = os.path.join(tmp, "bereinigen_tief")
datei(os.path.join(w4, "neu.jpg"))
prot = datei(os.path.join(w4, E.KI_PROTOKOLL_DATEI), json.dumps({"alt.jpg": json.loads(TIEF)}))
try:
    n = still(db.stelle_protokolle_um, [{"Ordner": w4, "Alt": "alt.jpg", "Neu": "neu.jpg"}], w4, os.path.join(tmp, "s4"))
    check("Ordner bereinigen: zu tiefes Protokoll übersprungen", n == 0)
except Exception as e:                                  # noqa: BLE001
    check("Ordner bereinigen: zu tiefes Protokoll übersprungen", False, repr(e))

print("5) BOM überall")
m = datei(os.path.join(tmp, "merker.json"), json.dumps({"a": 1}), "utf-8-sig")
check("Merker der Verknüpfung mit BOM", V.lies_merker(m) == {"a": 1})

print("6) CSV-Schutz: Leerzeichen am Zellanfang")
s = Z.csv_schutz({"a": " =1+1", "b": " @x", "c": " -12", "d": "' =x"})
check("Geschützt", s["a"] == "' =1+1" and s["b"] == "' @x" and s["d"] == "'' =x", s)
check("Zahl mit Leerzeichen bleibt", s["c"] == " -12", s)
zeichen = ["'", " ", " ", "=", "+", "-", "@", "\t", "\r", "\n", ",", "a", "1"]
rnd = random.Random(259)
fehler = []
for _ in range(60000):
    v = "".join(rnd.choice(zeichen) for _ in range(rnd.randint(0, 7)))
    geschuetzt = Z.csv_schutz({"x": v})["x"]
    zurueck = next(Z.csv_zeilen([{"x": geschuetzt}]))["x"]
    if zurueck != v or (not Z._CSV_ZAHL.match(v) and Z._CSV_FORMEL.match(geschuetzt) and geschuetzt[:1] != "'"):
        fehler.append((v, geschuetzt, zurueck))
check("Rundreise (60.000 Zufallstexte)", not fehler, fehler[:5])

print("7) Ordner-Angaben: Zahlen als Text")
check("Zahlen", OA._saubere_tags([2024, 1.0, 2.5, True, None, float("nan"), "Luna"]) == ["2024", "1", "2.5", "Luna"],
      OA._saubere_tags([2024, 1.0, 2.5, True, None, float("nan"), "Luna"]))

print("8) Berichte mit gleicher Zeit: Original gilt als neuer")
bo = os.path.join(tmp, "berichte")
original = "_Tagging_Auswertung_2026-12-01_10-00-00.csv"
kopie = "_Tagging_Auswertung_2026-12-01_10-00-00 - Kopie.csv"
for n in (original, kopie):
    datei(os.path.join(bo, n))
for reihenfolge in ([original, kopie], [kopie, original]):
    check(f"Neuester = Original ({reihenfolge[0][-12:]} zuerst)",
          sorted(reihenfolge, key=lambda d: db._berichts_zeit(bo, d))[-1] == original)

if _alt_appdata is not None:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
