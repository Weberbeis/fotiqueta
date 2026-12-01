# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 243 (externe Prüfung, R1/R10): jede Umbenennung steht SOFORT im Rückgängig-Protokoll (vorher nur alle 100
# Dateien bzw. erst am Ende) - nach einem Absturz mitten im Vorgang nimmt „Letzte Umbenennung rückgängig“ alles zurück.
# Einstellungen und CSV-Dateien werden fest auf die Platte geschrieben, bevor sie die alte Datei ersetzen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, importlib.util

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
NA = sys.modules["ft_nacharbeiten"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


tmp = tempfile.mkdtemp()
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
alt_rename = os.rename


def absturz_bei(nummer):
    """os.rename, das beim n-ten Aufruf den Prozess „abbricht“ (KeyboardInterrupt wie Strg+C/Beenden)."""
    zaehler = [0]

    def rename(a, b):
        zaehler[0] += 1
        if zaehler[0] == nummer:
            raise KeyboardInterrupt("Absturz (Test)")
        return alt_rename(a, b)
    return rename


print("1) Protokollzeile sofort und lesbar")
log = os.path.join(tmp, "Rueckgaengig_test.csv")
db.log_zeile(log, {"Ordner": "C:\\x", "Neu": "b.jpg", "Alt": "a.jpg"})
db.log_zeile(log, {"Ordner": "C:\\x", "Neu": "d.jpg", "Alt": "c.jpg"})
check("Kopfzeile einmal, beide Zeilen lesbar", db.lies(log) == [{"Ordner": "C:\\x", "Neu": "b.jpg", "Alt": "a.jpg"},
                                                              {"Ordner": "C:\\x", "Neu": "d.jpg", "Alt": "c.jpg"}])
src = open(os.path.join(paket, "dateinamen_bereinigen.py"), encoding="utf-8").read()
check("Nicht mehr „alle 100 Dateien“", "nr % 100" not in src and src.count("os.fsync(") >= 2)

print("2) „Ordner bereinigen“: Absturz mitten im Umbenennen")
ordner = os.path.join(tmp, "Fotos")
os.makedirs(ordner)
namen = [f"IMG_{i:04d} (1).jpg" for i in range(5)]
for n in namen:
    open(os.path.join(ordner, n), "w").write(n)
plan = [{"Ordner": ordner, "Alt": n, "Neu": n.replace(" (1)", ""), "Grund": "Test", "Duplikat": ""} for n in namen]
db.schreibe(db.plan_datei(ordner), plan, ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
db.os.rename = absturz_bei(4)
try:
    db.los(ordner); abbruch = False
except KeyboardInterrupt:
    abbruch = True
finally:
    db.os.rename = alt_rename
umbenannt = sorted(n for n in os.listdir(ordner) if " (1)" not in n)
log = db.letztes_log(ordner)
check("Abbruch nach 3 Umbenennungen", abbruch and len(umbenannt) == 3, umbenannt)
check("Rückgängig-Protokoll kennt genau diese 3 (vorher: keine)", log and len(db.lies(log)) == 3
      and sorted(z["Neu"] for z in db.lies(log)) == umbenannt, log and db.lies(log))
db.zurueck(ordner)
check("„Letzte Umbenennung rückgängig“ stellt alle alten Namen wieder her", sorted(os.listdir(ordner)) == sorted(namen),
      os.listdir(ordner))

print("3) „Nacharbeiten“: Absturz nach der ersten von zwei Umbenennungen")
o2 = os.path.join(tmp, "Serie")
os.makedirs(o2)
for n in ("A.jpg", "B.jpg"):
    open(os.path.join(o2, n), "w").write(n)
NA.os.rename = absturz_bei(2)
try:
    NA.umbenennen(o2, [(o2, "A.jpg", "A_neu.jpg"), (o2, "B.jpg", "B_neu.jpg")]); abbruch = False
except KeyboardInterrupt:
    abbruch = True
finally:
    NA.os.rename = alt_rename
log = db.letztes_log(o2)
check("Erste Umbenennung steht schon im Protokoll", abbruch and log and db.lies(log) == [
    {"Ordner": o2, "Neu": "A_neu.jpg", "Alt": "A.jpg"}], log and db.lies(log))
db.zurueck(o2)
check("Rückgängig: A.jpg wieder da", sorted(os.listdir(o2)) == ["A.jpg", "B.jpg"], os.listdir(o2))
erledigt, fehler = NA.umbenennen(o2, [(o2, "A.jpg", "A_neu.jpg"), (o2, "B.jpg", "B_neu.jpg")])
log = db.letztes_log(o2)
check("Ohne Absturz: beide umbenannt und im Protokoll", len(erledigt) == 2 and not fehler and len(db.lies(log)) == 2)
leer = os.path.join(tmp, "Leer")
os.makedirs(leer)
check("Nichts umbenannt: kein Protokoll", NA.umbenennen(leer, [(leer, "fehlt.jpg", "x.jpg")])[0] == []
      and db.letztes_log(leer) is None)

print("4) Fest auf die Platte")
ge = open(os.path.join(paket, "gui_einstellungen.py"), encoding="utf-8").read()
start = ge.index("def speichere_einstellungen")
check("Einstellungen: fsync vor dem Ersetzen", "os.fsync(f.fileno())" in ge[start:ge.index("def ", start + 10)])
p = os.path.join(tmp, "plan.csv")
db.schreibe(p, [{"a": "1"}], ["a"])
check("CSV über Zwischendatei, keine Reste", db.lies(p) == [{"a": "1"}]
      and not [n for n in os.listdir(tmp) if n.endswith(".tmp")])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
