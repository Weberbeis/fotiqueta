# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 401 (Nutzer 16.12.2026): Knöpfe, die nur etwas öffnen („Inhaltsverzeichnis“, „Plan öffnen“ …), schließen die
# Meldung nicht mehr. Öffnen sie ein eigenes Fenster, tritt die Meldung zurück und kommt danach wieder.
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
D, GL = M["gui_dialoge"], M["gui_lauf"]
tmp = tempfile.mkdtemp()

gui.lade_modelle = lambda url: []
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: print("showerror", a[1:])
pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": tmp}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.root.geometry("1300x900+-4000+0"); app.root.deiconify()


def ablauf(zeigen, *schritte):
    """zeigen() öffnet die Meldung; schritte laufen nacheinander (Funktion(dialog, knöpfe)), je mit etwas Abstand."""
    fehler, rest, fertig = [], list(schritte), []

    def weiter():
        if fertig:                                   # Meldung schon zu - nicht in die nächste hineinfunken
            return
        d, knoepfe = D.LETZTER_DIALOG
        if rest:
            try:
                rest.pop(0)(d, knoepfe)
            except Exception as e:
                fehler.append(repr(e)); d.destroy(); return
            app.root.after(900, weiter)
        elif d.winfo_exists():
            fehler.append("Meldung noch offen"); d.destroy()
    D.LETZTER_DIALOG = None
    app.root.after(500, weiter)
    erg = zeigen()
    fertig.append(1)
    return erg, fehler


stand = {}
def merke(name):
    return lambda d, k: stand.__setitem__(name, (bool(d.winfo_exists()), d.state() if d.winfo_exists() else None))


def drueck(i):
    return lambda d, k: k[i].invoke()


print("1) Öffnen lässt die Meldung stehen")
offen = []
frage = lambda **kw: D.waehle_knopf(app.root, "Text", [("Öffnen", "auf"), ("OK", None)], kopf="Fertig", symbol="information",
                                    oeffnen={"auf": lambda: offen.append(1)}, **kw)
erg, fehler = ablauf(frage, drueck(0), merke("nach"), drueck(0), drueck(1))
check("zweimal geöffnet, Meldung blieb, OK schließt", offen == [1, 1] and stand["nach"] == (True, "normal") and erg is None
      and not fehler, (offen, stand, erg, fehler))
erg, fehler = ablauf(lambda: D.waehle_knopf(app.root, "Text", [("Ja", 1), ("Nein", 0)]), drueck(0))
check("gewöhnlicher Knopf schließt wie bisher", erg == 1 and not fehler, (erg, fehler))

print("2) Eigenes Fenster: Meldung tritt zurück und kommt wieder")
eigen = {}


def eigenes():
    eigen["f"] = types.SimpleNamespace(fenster=tk.Toplevel(app.root))
    eigen["f"].fenster.geometry("400x300+-4000+0")
    return eigen["f"]


def mit_eigenem(**kw):
    return D.waehle_knopf(app.root, "Text", [("Fenster", "f"), ("OK", None)], oeffnen={"f": eigenes}, **kw)


erg, fehler = ablauf(mit_eigenem, drueck(0), merke("waehrend"),
                     lambda d, k: stand.__setitem__("sperre", app.root.grab_current()),
                     lambda d, k: eigen["f"].fenster.destroy(), merke("danach"), drueck(1))
check("solange es offen ist: Meldung versteckt, nichts gesperrt", stand["waehrend"] == (True, "withdrawn")
      and stand["sperre"] is None, stand)
check("danach wieder da", stand["danach"] == (True, "normal") and not fehler, (stand, fehler))
laeuft = [False]
erg, fehler = ablauf(lambda: mit_eigenem(vorbei=lambda: laeuft[0]), drueck(0), lambda d, k: laeuft.__setitem__(0, True))
check("inzwischen neuer Lauf: Meldung schließt sich selbst, das Fenster bleibt", not D.LETZTER_DIALOG[0].winfo_exists()
      and eigen["f"].fenster.winfo_exists() and not fehler, fehler)
eigen["f"].fenster.destroy()

print("3) Meldung am Laufende")
open(os.path.join(tmp, "b.csv"), "w").close()
open(app.inhaltsverzeichnis_pfad(tmp), "w").close()
geoeffnet = []
app.inhaltsverzeichnis_oeffnen = lambda o=None: geoeffnet.append(("verzeichnis", o)) or True
app.abschluss_fenster_oeffnen = lambda w, b=None, o=None: geoeffnet.append((w, o)) or eigenes()
M["ft_einstellungen"].BILD_ORDNER = tmp
app.lauf_info = {"ergebnis": "Ergebnis: Aktualisiert: 2", "ansehen": 2, "csv": os.path.join(tmp, "b.csv")}
app.lauf_modus, app.lauf_sicherung_an = "normal", True
erg, fehler = ablauf(lambda: app.zeige_zusammenfassung("1 min", False),
                     lambda d, k: stand.__setitem__("anzahl", len(k)), drueck(2), merke("verzeichnis"),
                     drueck(1), merke("uebersicht"), lambda d, k: eigen["f"].fenster.destroy(), merke("wieder"), drueck(3))
check("Problemfotos, Übersicht, Inhaltsverzeichnis, OK", stand["anzahl"] == 4, stand)
check("„Inhaltsverzeichnis“: Meldung bleibt", stand["verzeichnis"] == (True, "normal"), stand)
check("„Übersicht ansehen“: tritt zurück und kommt wieder", stand["uebersicht"] == (True, "withdrawn")
      and stand["wieder"] == (True, "normal"), stand)
check("alles geöffnet, erst OK schließt", [g[0] for g in geoeffnet] == ["verzeichnis", "uebersicht"] and erg is None
      and not fehler, (geoeffnet, erg, fehler))

print("3b) Schritt 429: nach „Problemfotos ansehen“ zieht die Meldung mit")
PF = M["ft_problemfotos"]
probl = []
for i in range(4):
    open(os.path.join(tmp, f"p{i}.jpg"), "wb").close()
    probl.append({"Dateiname": f"p{i}.jpg", "Ordner": ".", "Status": "Aktualisiert", "Hinweis": "möglicherweise unscharf (Schärfe 12)"})
daten = PF.nach_lauf(tmp, probl[:1], zeit="2026-12-01 08:00")          # älterer Lauf, noch offen - zählt hier nicht
daten = PF.nach_lauf(tmp, probl[1:], zeit="2026-12-17 12:40")
gemeldet = PF.offene_vom_letzten_lauf(tmp)
check("nur die Fotos dieses Laufs", gemeldet == {"p1.jpg", "p2.jpg", "p3.jpg"}, gemeldet)
app.lauf_info = {"ergebnis": "Ergebnis: Aktualisiert: 9", "ansehen": 3, "csv": os.path.join(tmp, "b.csv")}


def lies(name):
    def tu(d, k):
        texte, farben = [], []

        def alle(w):
            for c in w.winfo_children():
                if hasattr(c, "ampel"):
                    farben.append(c.ampel)
                if c.winfo_class() in ("Label", "TLabel"):
                    texte.append(str(c.cget("text")))
                alle(c)
        alle(d)
        stand[name] = ([str(x.cget("text")) for x in k], [i for i, x in enumerate(k) if str(x.cget("style")) == "Primaer.TButton"],
                       farben, " | ".join(texte))
    return tu


def haken(*namen):
    def tu(d, k):
        PF.abhaken(daten, namen); PF.speichere(tmp, daten); eigen["f"].fenster.destroy()
    return tu


erg, fehler = ablauf(lambda: app.zeige_zusammenfassung("1 min", False), lies("vor"), drueck(0), haken("p1.jpg"), lies("teil"),
                     drueck(0), haken("p2.jpg", "p3.jpg"), lies("alle"), lambda d, k: k[-1].invoke())
check("vorher: „Problemfotos ansehen (3)“ blau, Symbol gelb", stand["vor"][0][0].endswith("(3)") and stand["vor"][1] == [0]
      and stand["vor"][2] == ["gelb"], (stand.get("vor"), fehler))
check("eines abgehakt: noch (2), jetzt ist OK blau", stand["teil"][0][0].endswith("(2)") and stand["teil"][1] == [3]
      and "2 Fotos" in stand["teil"][3], stand.get("teil"))
check("alle abgehakt: Knopf und gelber Kasten weg, grün, OK blau", len(stand["alle"][0]) == 3 and stand["alle"][1] == [2]
      and stand["alle"][2] == ["gruen"] and "Bitte ansehen" not in stand["alle"][3], stand.get("alle"))
check("OK schließt", erg is None and not fehler, fehler)

print("4) Auch die übrigen Meldungen mit „Öffnen“")
for modul, anzahl in (("gui_alben.py", 1), ("gui_datenpflege.py", 1), ("gui_seite_bereinigen.py", 2), ("gui_lauf.py", 1)):
    q = open(os.path.join(paket, modul), encoding="utf-8").read()
    check(f"{modul}: {anzahl}", q.count("oeffnen={") == anzahl, q.count("oeffnen={"))

try:
    fenster.destroy(); root.destroy()
except tk.TclError:
    pass
shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
