# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 394 (Nutzertest 16.12.2026): „0 Modelle“, aber das alte Modell stand noch zur Auswahl - das Feld zeigt nur
# Modelle, die der Server hat; die Wahl geht dabei nicht verloren. Dazu: Start-Rückfrage nennt „Album entfernen“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, csv, json, time, tempfile, importlib.util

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
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
db = gui.db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

import shutil
M = sys.modules
K, OA = M["ft_ki"], M["ft_ordnerangaben"]
tmp = tempfile.mkdtemp()

print("1) passendes_modell")
P = K.passendes_modell
check("bisheriges Modell bleibt (Groß-/Kleinschreibung egal)", P("Bild-A", "", ["x", "bild-a"]) == "Bild-A")
check("ohne Modelle leer", P("alt", "frueher", []) == "")
check("früheres Modell kommt zurück", P("", "alt", ["neu", "Alt"]) == "Alt")
check("sonst das erste", P("alt", "", ["neu", "neu2"]) == "neu")

print("2) Hauptfenster")
gui.lade_modelle = lambda url: []
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: print("showerror", a[1:])
pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": tmp, "MODELL": "alt-vl"}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)

def warte(sek):
    ende = time.time() + sek
    while time.time() < ende:
        fenster.update(); time.sleep(0.03)
warte(1.5)
app.pruefe_programme = lambda *a, **k: None                  # ab hier kommen die Antworten nur vom Test
app.vars["KI_SERVER"].set("lmstudio")
et = ("exiftool", "13")
feld = lambda: app.vars["MODELL"].get()
app._modell_frueher, app._modell_geleert = "", False
app.vars["MODELL"].set("alt-vl")
app.zeige_status(et, [], OSError("aus"))
check("Schritt 407: Server nicht erreichbar - Feld und Liste leer", feld() == "" and not app.modell_box["values"], feld())
check("... gespeichert bleibt die Wahl", app.werte()["MODELL"] == "alt-vl", app.werte()["MODELL"])
app.zeige_status(et, [], OSError("aus"))
check("... auch nach dem zweiten Versuch", app.werte()["MODELL"] == "alt-vl")
app.zeige_status(et, ["anderes", "alt-vl"], None)
check("... Server wieder da: Wahl steht wieder im Feld", feld() == "alt-vl", feld())
app.zeige_status(et, [], OSError("aus"))
app.modell_nach_pruefung()
check("... Prüfung beim Start erfolgreich: gemerktes Modell wieder im Feld", feld() == "alt-vl"
      and "verbunden" in app.lm_status.cget("text"), (feld(), app.lm_status.cget("text")))
app.zeige_status(et, [], OSError("aus"))
app.zeige_status(et, [], None)
check("erreichbar mit 0 Modellen: Feld und Liste leer", feld() == "" and not app.modell_box["values"], (feld(), app.modell_box["values"]))
check("... gespeichert wird weiter die Wahl des Nutzers", app.werte()["MODELL"] == "alt-vl")
app.zeige_status(et, [], None)
check("... auch nach der zweiten Antwort", app.werte()["MODELL"] == "alt-vl")
app.zeige_status(et, ["neu-vl", "neu-2"], None)
check("Modelle da: erstes gewählt", feld() == "neu-vl" and app.werte()["MODELL"] == "neu-vl")
app.zeige_status(et, ["anderes", "Alt-VL"], None)
check("zurück zum alten Server: altes Modell wieder gewählt", feld() == "Alt-VL", feld())
app.zeige_status(et, ["neu-vl", "neu-2"], None)
check("... und wieder hin", feld() == "neu-vl", feld())
app.vars["MODELL"].set("")
check("selbst geleertes Feld bleibt leer gespeichert", app.werte()["MODELL"] == "")

print("3) Aufklappen der Liste")
alt = K.modell_liste
try:
    app.vars["MODELL"].set("neu-vl")
    K.modell_liste = lambda **k: (_ for _ in ()).throw(OSError("aus"))
    app.modelle_auffrischen(); warte(0.5)
    check("Schritt 407: nicht erreichbar - Liste und Feld leer, Schild rot, Wahl gemerkt", not app.modell_box["values"]
          and feld() == "" and "nicht erreichbar" in app.lm_status.cget("text") and app.werte()["MODELL"] == "neu-vl",
          (app.modell_box["values"], feld(), app.werte()["MODELL"]))
    K.modell_liste = lambda **k: []
    app.modelle_auffrischen(); warte(0.5)
    check("erreichbar ohne Modelle: beides leer", not app.modell_box["values"] and feld() == "", (app.modell_box["values"], feld()))
    # Schritt 397 (Code-Review): danach sind wieder Modelle da - das Feld blieb leer
    K.modell_liste = lambda **k: ["anderes", "neu-vl"]
    app.modelle_auffrischen(); warte(0.5)
    check("Modelle wieder da: gemerkte Wahl steht wieder im Feld", feld() == "neu-vl" and app.werte()["MODELL"] == "neu-vl", feld())
    app.vars["MODELL"].set("eigenes")
    app.modelle_auffrischen(); warte(0.5)
    check("ohne vorheriges Leeren bleibt ein eingetippter Name", feld() == "eigenes", feld())
finally:
    K.modell_liste = alt

print("4) Start-Rückfrage: nur herausgenommenes Album")
o = os.path.join(tmp, "Fotos"); os.makedirs(o)
OA.ordner_angaben_speichern(o, [], alben=["Dezember 2026"])
OA.ordner_angaben_speichern(o, [], alben=[])
t = gui.ordner_angaben_hinweis_start(o)
check("Zeile hat Inhalt", t == "Ordner-Angaben: Album entfernen: Dezember 2026", t)

try:
    fenster.destroy(); root.destroy()
except tk.TclError:
    pass
shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
