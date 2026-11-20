# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft "Einstellungen ▾" der Oberfläche mit ECHTEM Fenster: Sichern, Laden, automatische Sicherung vor dem
# Zurücksetzen - eigene Synonyme dürfen dabei nie verloren gehen.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, json, time, glob, tempfile, importlib.util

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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
gui.lade_modelle = lambda url: []
antworten = []
ja = [True]
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), ja[0])[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))

EIGEN = "meinboot = Segelboot\nlieblingscafe = Café"
pf = os.path.join(tmp, "Foto_tagger", "gui_einstellungen.json")
os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["TAG_SYNONYME"].delete("1.0", "end"); app.vars["TAG_SYNONYME"].insert("1.0", EIGEN)
app.vars["BILD_ORDNER"].set(r"D:\Fotos")
fenster.update()

print("1) Menü 'Einstellungen' oben im Fenster")
eintraege = [app.einstellungs_menue.entrycget(i, "label") for i in range(app.einstellungs_menue.index("end") + 1)
             if app.einstellungs_menue.type(i) == "command"]
check("Sichern, Laden, Sicherungen öffnen, Zurücksetzen vorhanden",
      eintraege == ["Einstellungen sichern …", "Einstellungen laden …", "Automatische Sicherungen öffnen",
                    "Alle Einstellungen zurücksetzen …"], eintraege)

print("2) Einstellungen sichern (in Datei)")
ziel = os.path.join(tmp, "Export", "meine.json")
gui.filedialog.asksaveasfilename = lambda **k: ziel
antworten.clear(); app.einstellungen_sichern()
daten = json.load(open(ziel, encoding="utf-8"))
check("Datei enthält eigene Synonyme", daten.get("TAG_SYNONYME") == EIGEN, daten.get("TAG_SYNONYME"))
check("Datei enthält Version und Zeitpunkt", daten.get("_foto_tagger") == ft.VERSION and "_gesichert" in daten)
check("Bestätigung mit Pfad", any(ziel in a for a in antworten), antworten)

print("3) Zurücksetzen sichert vorher automatisch")
ja[0] = True; antworten.clear()
app.standardwerte()
auto = sorted(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "Einstellungen_*.json")))
check("Automatische Sicherung angelegt", len(auto) == 1, auto)
check("Sicherung enthält eigene Synonyme", auto and json.load(open(auto[0], encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
check("Synonyme danach auf Standard", app.werte()["TAG_SYNONYME"] == gui.STANDARD["TAG_SYNONYME"])
check("Bilderordner bleibt", app.werte()["BILD_ORDNER"] == r"D:\Fotos")
check("Meldung nennt die Sicherung", any("gesichert in" in a and auto[0] in a for a in antworten), antworten)
ja[0] = False; antworten.clear()
app.vars["TAG_SYNONYME"].insert("end", "\nnochwas = Test")
app.standardwerte()
check("Abbrechen: nichts zurückgesetzt, keine neue Sicherung", "nochwas = Test" in app.werte()["TAG_SYNONYME"]
      and len(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "*.json"))) == 1)
ja[0] = True

print("4) Einstellungen laden")
app.vars["BILD_ORDNER"].set(r"E:\Andere")
antworten.clear()
check("Laden meldet Erfolg", app.einstellungen_laden(auto[0]) is True, antworten)
check("Eigene Synonyme wieder da", app.werte()["TAG_SYNONYME"] == EIGEN, app.werte()["TAG_SYNONYME"][:80])
check("Aktueller Bilderordner bleibt beim Laden", app.werte()["BILD_ORDNER"] == r"E:\Andere")
check("Geladenes sofort gespeichert", json.load(open(pf, encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
falsch = os.path.join(tmp, "falsch.json"); json.dump({"irgendwas": 1}, open(falsch, "w"))
antworten.clear()
check("Fremde Datei wird abgelehnt", app.einstellungen_laden(falsch) is False
      and any("keine Foto_tagger-Einstellungen" in a for a in antworten), antworten)
kaputt = os.path.join(tmp, "kaputt.json"); open(kaputt, "w").write("{nicht json")
antworten.clear()
check("Kaputte Datei wird abgelehnt", app.einstellungen_laden(kaputt) is False
      and any(a.startswith("FEHLER") for a in antworten), antworten)

print("5) Höchstzahl automatischer Sicherungen")
ordner = gui.auto_sicherungs_ordner(pf)
for i in range(gui.MAX_AUTO_SICHERUNGEN + 3):
    open(os.path.join(ordner, f"Einstellungen_2000-01-01_00-00-{i:02d}.json"), "w").write("{}")
gui.auto_sicherung(app.werte(), pf)
check(f"Höchstens {gui.MAX_AUTO_SICHERUNGEN} Sicherungen, die neueste bleibt",
      len(glob.glob(os.path.join(ordner, "Einstellungen_*.json"))) == gui.MAX_AUTO_SICHERUNGEN
      and not os.path.exists(os.path.join(ordner, "Einstellungen_2000-01-01_00-00-00.json")))

fenster.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
