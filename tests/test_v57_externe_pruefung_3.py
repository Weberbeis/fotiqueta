# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 247: dritte externe Code-Prüfung (01.12.2026, am Code nachgeprüft) - lokale KI-Adresse echt prüfen,
# „Letzte Umbenennung rückgängig“ abbruchsicher (ohne Raten über vorhandene Dateien), Gesichter/Tiere speichern
# Löschungen, Sperre für Entscheidungen, Rechtschreibprüfer freigeben, doppelte Namen in einer Umzugs-ZIP, Update-Link
# und Adressart.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, zipfile, tempfile, importlib.util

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
tmp = tempfile.mkdtemp()
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db
import gui_einstellungen as GE
G = sys.modules["ft_gesichter"]
RS = sys.modules["ft_rechtschreibung"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) Lokale KI-Adresse")
for adr in ("http://127.0.0.1:1234/v1", "http://localhost:11434/v1", "http://[::1]:1234/v1", "https://127.5.5.5/v1",
            "  http://LOCALHOST:1234/v1 "):
    check(f"lokal: {adr.strip()}", GE._ki_adresse_lokal(adr))
for adr in ("http://127.evil.com/v1", "http://127.0.0.1@evil.com/v1", "http://user:pw@localhost/v1",
            "http://10.0.0.5:1234/v1", "file:///C:/x", "ftp://127.0.0.1/", "", None, "http://[::2]/v1"):
    check(f"NICHT lokal: {adr!r}", not GE._ki_adresse_lokal(adr))

print("2) „Letzte Umbenennung rückgängig“ abbruchsicher")
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
alt_rename = os.rename


def ordner_mit_protokoll(name, n=4):
    o = os.path.join(tmp, name)
    os.makedirs(o)
    namen = [f"IMG_{i:04d} (1).jpg" for i in range(n)]
    for x in namen:
        open(os.path.join(o, x), "w").write(x)
    json.dump({os.path.normcase(x): {"subject": [x]} for x in namen},
              open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), "w", encoding="utf-8"))
    db.schreibe(db.plan_datei(o), [{"Ordner": o, "Alt": x, "Neu": x.replace(" (1)", ""), "Grund": "", "Duplikat": ""}
                                   for x in namen], ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    db.los(o)
    return o, namen


def protokoll(o):
    return set(json.load(open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), encoding="utf-8")))


def absturz_bei(nummer):
    zaehler = [0]

    def rename(a, b):
        zaehler[0] += 1
        if zaehler[0] == nummer:
            raise KeyboardInterrupt("Absturz (Test)")
        return alt_rename(a, b)
    return rename


o, namen = ordner_mit_protokoll("A")
alle_alt = {os.path.normcase(x) for x in namen}
check("Ausgangslage: umbenannt, Protokoll auf neuen Namen", protokoll(o) == {os.path.normcase(x.replace(" (1)", ""))
                                                                          for x in namen})
db.os.rename = absturz_bei(3)
try:
    db.zurueck(o); abbruch = False
except KeyboardInterrupt:
    abbruch = True
finally:
    db.os.rename = alt_rename
zurueck = {n for n in os.listdir(o) if " (1)" in n}
check("Abbruch nach 2 Rückbenennungen", abbruch and len(zurueck) == 2, sorted(os.listdir(o)))
check("KI-Protokoll für genau diese 2 schon umgestellt (vorher: für keine)",
      {os.path.normcase(n) for n in zurueck} <= protokoll(o) and len(protokoll(o) & alle_alt) == 2, protokoll(o))
log = db.letztes_log(o)
check("Rest (2) bleibt im Rückgängig-Protokoll, keine Begleitdatei übrig", log and len(db.lies(log)) == 2
      and not [n for n in os.listdir(db.ablage(o)) if n.endswith("_laufend.csv")], log and db.lies(log))
db.zurueck(o)
check("Zweiter Versuch: alles zurück, Protokoll komplett auf alten Namen", sorted(n for n in os.listdir(o)
      if n.endswith(".jpg")) == sorted(namen) and protokoll(o) == alle_alt, protokoll(o))

# Stromausfall: Datei schon zurückbenannt und in der Begleitdatei, Protokoll noch nicht umgestellt
o, namen = ordner_mit_protokoll("B")
log = db.letztes_log(o)
erster = db.lies(log)[-1]                               # zurück wird von hinten begonnen
alt_rename(os.path.join(o, erster["Neu"]), os.path.join(o, erster["Alt"]))
db.log_zeile(log[:-4] + "_laufend.csv", erster)
db.zurueck(o)
check("Nach „Stromausfall“: Begleitdatei sagt, was schon zurück ist - Protokoll nachgezogen, Rest zurückbenannt",
      sorted(n for n in os.listdir(o) if n.endswith(".jpg")) == sorted(namen)
      and protokoll(o) == {os.path.normcase(x) for x in namen}, (os.listdir(o), protokoll(o)))

# fremde Datei unter dem alten Namen (wie test_v26_robustheit Teil 9): nichts raten
o, namen = ordner_mit_protokoll("C", n=2)
weg = namen[0].replace(" (1)", "")
os.remove(os.path.join(o, weg))
open(os.path.join(o, namen[0]), "w").write("fremd")
db.zurueck(o)
p = json.load(open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), encoding="utf-8"))
check("Fremde Datei unter dem alten Namen: übersprungen, sie bekommt KEINEN fremden KI-Eintrag",
      open(os.path.join(o, namen[0])).read() == "fremd" and os.path.normcase(namen[0]) not in p
      and os.path.normcase(weg) in p, sorted(p))

print("3) Gesichter: Löschungen werden gespeichert")
og = os.path.join(tmp, "Gesichter_Ordner")
os.makedirs(og)
d = G.OrdnerDaten(og)
d.fotos["weg.jpg"] = {"mtime": 1.0, "ids": []}
d.speichere()
d2 = G.OrdnerDaten(og)
check("Vorbereitung: Eintrag für ein nicht vorhandenes Foto gespeichert", "weg.jpg" in d2.fotos)
d2.suche(mit_namen=False)
check("Suche ohne neue Fotos speichert das Vergessen gelöschter Fotos", "weg.jpg" not in G.OrdnerDaten(og).fotos)
check("Sperre für die Entscheidungen (gilt auch für Tiere)", hasattr(G, "_ENTSCH_SPERRE")
      and "with _ENTSCH_SPERRE" in open(os.path.join(paket, "ft_gesichter.py"), encoding="utf-8").read())

print("4) Rechtschreibprüfer freigeben")
RS._ort.pruefer = {"xx": 0}; RS._ort.com = 0
RS.rechtschreibung_freigeben()
check("Prüfer dieses Threads freigegeben", RS._ort.pruefer == {} and RS._ort.com == 0)
check("Am Ende jedes Laufs (Lauf-Thread)", "ft.rechtschreibung_freigeben()" in open(os.path.join(paket, "gui_haupt.py"),
                                                                                    encoding="utf-8").read())

print("5) Umzugs-ZIP mit doppelten Namen (nur Groß-/Kleinschreibung)")
basis = os.path.join(tmp, "AppData", "Fotiqueta")
pf = os.path.join(basis, "gui_einstellungen.json")
os.makedirs(basis, exist_ok=True)
json.dump(dict(GE.STANDARD), open(pf, "w", encoding="utf-8"))
ft.BIBLIOTHEK_ORDNER = os.path.join(basis, "Bibliotheken")
zp = os.path.join(tmp, "doppelt.zip")
with zipfile.ZipFile(zp, "w") as z:
    z.writestr("fotiqueta_umzug.json", "{}")
    z.writestr("gui_einstellungen.json", json.dumps(dict(GE.STANDARD, TAG_ANZAHL="5")))
    z.writestr("Bibliotheken/de/Eigene_Synonyme.txt", "a = Erste\n")
    z.writestr("Bibliotheken/de/EIGENE_SYNONYME.txt", "b = Zweite\n")
try:
    werte, _ = GE.importiere_alles(zp, pf); fehler = None
except Exception as e:
    werte, fehler = None, e
inhalt = open(os.path.join(ft.BIBLIOTHEK_ORDNER, "de", "Eigene_Synonyme.txt"), encoding="utf-8").read()
check("Import klappt, der erste Eintrag gilt", fehler is None and werte["TAG_ANZAHL"] == "5" and "Erste" in inhalt,
      (fehler, inhalt))

print("6) Update-Link und Adressart")
import gui_system
import urllib.request as _ur
alt_open = _ur.urlopen


class _Antwort(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


try:
    _ur.urlopen = lambda *a, **k: _Antwort(json.dumps({"tag_name": "v99", "html_url": "https://evil.example/x"}).encode())
    v, adr = gui_system.neueste_version_online()
    check("Fremder Link aus der Antwort: eigene Release-Seite", v == "v99" and adr == ft.PROJEKT_URL + "/releases", adr)
    _ur.urlopen = lambda *a, **k: _Antwort(json.dumps({"tag_name": "v99",
                                                        "html_url": "https://github.com/x/y/releases/v99"}).encode())
    check("GitHub-Link bleibt", gui_system.neueste_version_online()[1] == "https://github.com/x/y/releases/v99")
    geoeffnet = []
    _ur.urlopen = lambda *a, **k: geoeffnet.append(a) or _Antwort(b"{}")
    check("KI-Abfragen öffnen nie file://", sys.modules["ft_ki"].modell_typen("file:///C:/Windows/win.ini") == {}
          and sys.modules["ft_ki"].ollama_faehigkeiten("m", "file:///C:/x") == [] and not geoeffnet)
finally:
    _ur.urlopen = alt_open

if _alt_appdata is None:
    os.environ.pop("APPDATA", None)
else:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
