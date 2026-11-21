# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Dateinamen" der Oberfläche mit ECHTEM Fenster (tkinter): Plan, Umbenennen, Rückgängig, Sperre.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, json, time, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
db = gui.db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
ordner = os.path.join(tmp, "Fotos"); os.makedirs(os.path.join(ordner, "2020"))
for n in ("IMG_20200216_124109 (1).jpg", "Urlaub 001.JPG", "IMG_20251004_175527 1.jpg", "IMG_20251004_175527_1.jpg",
          "IMG_Y (# Name clash 2026-01-13 abc #).jpg", "IMG_Y.jpg", "Rechnung (1).pdf"):
    open(os.path.join(ordner, "2020", n), "w").write(n)
json.dump({"2020\\img_20200216_124109 (1).jpg": {"subject": ["Hund"], "tagslist": []}},
          open(os.path.join(ordner, "Foto_tagger_KI_Tags.json"), "w", encoding="utf-8"))
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
gui.lade_modelle = lambda url: []                       # kein LM Studio nötig
antworten = []
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))

pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": ordner}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["BILD_ORDNER"].set(ordner)
_ende = time.time() + 2                                  # Programmprüfung beim Start abwarten
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)

def warte(sek=30):
    ende = time.time() + sek
    while time.time() < ende:
        fenster.update()
        if not app.lauf.laeuft() and app.lauf.q.empty() and not getattr(app, "nach_ende", None):
            for _ in range(5):
                fenster.update(); time.sleep(0.05)
            if not app.lauf.laeuft():
                return True
        time.sleep(0.05)
    return False

def log():
    return app.log.get("1.0", "end")

def namen():
    return sorted(os.listdir(os.path.join(ordner, "2020")))

print("1) Reiter vorhanden")
check("Reiter 'Dateinamen bereinigen' in der Liste", "Dateinamen bereinigen" in gui.REITER)
check("Vier Knöpfe im Reiter", len(app.dateinamen_knoepfe) == 4)
# Ausgabefenster muss in der Startgröße sichtbar sein (größere Reiter hatten es aus dem Fenster gedrückt)
fenster.deiconify(); fenster.update_idletasks()
_ende = time.time() + 1.5
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)
check("Ausgabefenster in Startgröße sichtbar (mind. 100 Pixel)", app.log.winfo_height() >= 100,
      f"{app.log.winfo_height()} px bei Fensterhöhe {fenster.winfo_height()}")
fenster.withdraw()

print("2) Plan erstellen - ändert nichts")
vorher = namen()
antworten.clear()
app.dateinamen_plan(); warte()
check("Plan im Protokollfenster angezeigt", "Umzubenennen: 3" in log(), log()[-400:])
check("Meldung mit Ergebnis nach dem Plan", any("Plan erstellt: 3" in a for a in antworten), antworten)
check("Sync-Konfliktkopie erwähnt", "Sync-Konfliktkopien" in log())
check("Dateien unverändert", namen() == vorher, namen())
check("Plan-Datei liegt im Protokoll-Ordner", os.path.isfile(db.plan_datei(ordner)))

print("3) Umbenennen (Rückfrage bestätigt)")
antworten.clear()
app.dateinamen_umbenennen(); warte()
check("Rückfrage mit Anzahl gestellt", any("3 Bild-/Videodateien" in a for a in antworten), antworten)
check("Umbenannt", namen() == sorted(["IMG_20200216_124109.jpg", "Urlaub_001.JPG", "IMG_20251004_175527_2.jpg",
                                       "IMG_20251004_175527_1.jpg", "IMG_Y (# Name clash 2026-01-13 abc #).jpg",
                                       "IMG_Y.jpg", "Rechnung (1).pdf"]), namen())
check("Ergebnis im Fenster", "Umbenannt: 3" in log(), log()[-300:])
check("Hinweis 'ohne Fehler abgeschlossen' vor der Zusammenfassung",
      "Umbenennen ohne Fehler abgeschlossen.\nUmbenannt: 3" in log(), log()[-300:])
_pos = app.log.search("Umbenannt: 3", "1.0")
_f = app.log.search("Fehler: 0", _pos)
_k = app.log.search("KI-Protokoll-Einträge", _pos)
check("Farben: Umbenannt grün, Fehler rot, Rest blau",
      "ok" in app.log.tag_names(_pos) and "fehler" in app.log.tag_names(_f) and "blau" in app.log.tag_names(_k),
      (app.log.tag_names(_pos), app.log.tag_names(_f), app.log.tag_names(_k)))
_t = gui.umbenennen_zusammenfassung("Umbenannt: 5 | Fehler: 2 | KI-Protokoll-Einträge umgestellt: 1")
check("Mit Fehlern: roter Hinweis statt 'ohne Fehler'", _t and _t[0][0][1] == "fehler" and "2 Datei" in _t[0][0][0], _t)
check("Andere Zeilen unverändert", gui.umbenennen_zusammenfassung("Umzubenennen: 3 Bild-/Videodateien") is None)
prot = json.load(open(os.path.join(ordner, "Foto_tagger_KI_Tags.json"), encoding="utf-8"))
check("KI-Protokoll umgestellt", "2020\\img_20200216_124109.jpg" in prot, list(prot))
check("Knöpfe danach wieder frei", all(str(k["state"]) == "normal" for k in app.dateinamen_knoepfe))

print("4) Sperre während eines Vorgangs")
app.lauf.thread = types.SimpleNamespace(is_alive=lambda: True)
antworten.clear()
app.dateinamen_plan()
check("Hinweis statt zweitem Vorgang", any("läuft gerade" in a for a in antworten), antworten)
app.lauf.thread = None

print("5) Rückgängig")
antworten.clear()
app.dateinamen_rueckgaengig(); warte()
check("Rückfrage gestellt", any("rückgängig" in a for a in antworten), antworten)
check("Alte Namen wiederhergestellt", namen() == vorher, namen())
prot = json.load(open(os.path.join(ordner, "Foto_tagger_KI_Tags.json"), encoding="utf-8"))
check("KI-Protokoll wiederhergestellt", "2020\\img_20200216_124109 (1).jpg" in prot, list(prot))
antworten.clear()
app.dateinamen_rueckgaengig()
check("Zweites Rückgängig: Hinweis, nichts zu tun", any("keine Umbenennung" in a for a in antworten), antworten)

print("6) Nichts zu tun")
for n in os.listdir(os.path.join(ordner, "2020")):
    os.remove(os.path.join(ordner, "2020", n))
open(os.path.join(ordner, "2020", "sauber.jpg"), "w").write("x")
antworten.clear()
app.dateinamen_umbenennen(); warte()
check("Meldung 'Nichts umzubenennen'", any("Nichts umzubenennen" in a for a in antworten), antworten)

fenster.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
