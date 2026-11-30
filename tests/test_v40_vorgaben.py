# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 206: neue Vorgaben bei Updates - nie geänderte Werte bekommen die neue Vorgabe still (mit Sicherung),
# selbst geänderte bleiben und werden einmal erfragt; persönliche Felder bleiben immer; „_vorgaben“ wird gespeichert.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, glob, tempfile, importlib.util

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
os.environ["APPDATA"] = tempfile.mkdtemp()
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as ex:
    root = None
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
GE = sys.modules["gui_einstellungen"]

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

V = "ORTSNAMEN_VORSILBEN_ENTFERNEN"
NEU = GE.STANDARD[V]
def datei(inhalt):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "gui_einstellungen.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(inhalt, f)
    return p

print("1) Abgleich der Vorgaben")
check("Vorgabe der Vorsilben enthält Gemeinde & Co.", "Gemeinde" in NEU and "Marktgemeinde" in NEU, NEU)
w = dict(GE.STANDARD, **{V: "Parroquia"})
GE.gleiche_vorgaben_ab(w, {V: "Parroquia"})
check("Alte Datei, Wert = frühere Vorgabe „Parroquia“: neue Vorgabe still übernommen",
      w[V] == NEU and GE.VORGABEN_UEBERNOMMEN == [(V, "Parroquia", NEU)] and not GE.NEUE_VORGABEN,
      (w[V], GE.VORGABEN_UEBERNOMMEN))
w = dict(GE.STANDARD, **{V: "Parroquia, Comune"})
GE.gleiche_vorgaben_ab(w, {V: "Parroquia, Comune"})
check("Selbst geändert: Wert bleibt, wird erfragt", w[V] == "Parroquia, Comune"
      and GE.NEUE_VORGABEN == [(V, "Parroquia, Comune", NEU)], GE.NEUE_VORGABEN)
w = dict(GE.STANDARD, **{V: "Parroquia ,Gemeinde,Marktgemeinde,  Stadtgemeinde"})
GE.gleiche_vorgaben_ab(w, {V: w[V]})
check("Schon die neue Vorgabe (andere Leerzeichen): nichts zu tun", not GE.VORGABEN_UEBERNOMMEN and not GE.NEUE_VORGABEN)
w = dict(GE.STANDARD, KI_MAX_TOKENS="999")
GE.gleiche_vorgaben_ab(w, {"KI_MAX_TOKENS": "999"} if "KI_MAX_TOKENS" in GE.STANDARD else {})
check("Ohne gespeicherte Vorgaben und ohne frühere: eigener Wert bleibt, keine Frage",
      not GE.VORGABEN_UEBERNOMMEN and not GE.NEUE_VORGABEN)
k = next(k for k, v in GE.gespeicherte_vorgaben().items() if isinstance(v, str) and v and k != V)
w = dict(GE.STANDARD, **{k: "ALT"})
GE.gleiche_vorgaben_ab(w, {k: "ALT", "_vorgaben": {k: "ALT"}})
check(f"Gespeicherte Vorgabe „ALT“ geändert ({k}): Wert = alte Vorgabe -> neue", w[k] == GE.STANDARD[k]
      and GE.VORGABEN_UEBERNOMMEN, (k, w[k]))
w = dict(GE.STANDARD, **{k: "EIGEN"})
GE.gleiche_vorgaben_ab(w, {k: "EIGEN", "_vorgaben": {k: "ALT"}})
check("… selbst geändert: bleibt, wird erfragt", w[k] == "EIGEN" and GE.NEUE_VORGABEN)
w = dict(GE.STANDARD, BILD_ORDNER=r"D:\Fotos")
GE.gleiche_vorgaben_ab(w, {"BILD_ORDNER": r"D:\Fotos", "_vorgaben": {"BILD_ORDNER": r"C:\x"}})
check("Persönliche Felder (Bilderordner) nie angefasst", w["BILD_ORDNER"] == r"D:\Fotos"
      and not GE.NEUE_VORGABEN and "BILD_ORDNER" not in GE.gespeicherte_vorgaben())

print("2) Laden und Speichern")
p = datei({V: "Parroquia", "_synonyme_stand": GE.SYNONYME_STAND})
werte = GE.lade_einstellungen(p, start=True)
sich = glob.glob(os.path.join(GE.auto_sicherungs_ordner(p), "Einstellungen_*.json"))
check("Beim Start: übernommen und vorher gesichert (mit dem alten Wert)", werte[V] == NEU and len(sich) == 1
      and json.load(open(sich[0], encoding="utf-8"))[V] == "Parroquia", (werte[V], sich))
p2 = datei({V: "Parroquia"})
GE.lade_einstellungen(p2)
check("Ohne start (z. B. Import): übernommen, aber keine Sicherung daneben",
      not os.path.isdir(GE.auto_sicherungs_ordner(p2)))
GE.speichere_einstellungen(werte, p)
gesp = json.load(open(p, encoding="utf-8"))
check("Gespeichert mit „_vorgaben“ (ohne persönliche Felder)", gesp.get("_vorgaben", {}).get(V) == NEU
      and "BILD_ORDNER" not in gesp["_vorgaben"])
GE.lade_einstellungen(p, start=True)
check("Danach keine Meldung mehr", not GE.VORGABEN_UEBERNOMMEN and not GE.NEUE_VORGABEN)

print("3) Oberfläche: Meldung beim Start")
if root is None:
    print("ÜBERSPRUNGEN: kein Fenster möglich")
else:
    gui.lade_modelle = lambda url: []
    antworten, gefragt = [True], []
    gui.waehle_knopf = lambda eltern, text, optionen, **k: (gefragt.append((text, [o[0] for o in optionen],
                                                                             k.get("kopf"))), antworten[0])[1]
    import time as _time
    def starte(pfad):
        """App starten und warten, bis die Meldung (kurz nach dem Start) gekommen ist."""
        gefragt.clear()
        f = tk.Toplevel(root); f.withdraw()
        a = gui.App(f, pfad)
        ende = _time.time() + 5
        while not gefragt and _time.time() < ende:
            root.update(); _time.sleep(0.05)
        return a
    p3 = datei({V: "Parroquia, Comune", "_synonyme_stand": GE.SYNONYME_STAND,
                "LM_STUDIO_URL": "http://localhost:1234/v1"})
    app = starte(p3)
    check("Meldung kommt beim Start von selbst", len(gefragt) == 1, gefragt)
    text, knoepfe, kopf = gefragt[-1] if gefragt else ("", [], "")
    check("Meldung nennt beides (übernommen: Adresse; Frage: Vorsilben), Knöpfe übernehmen/behalten",
          "Vorsilben" in text and "localhost" in text and text.index("localhost") < text.index("Vorsilben")
          and knoepfe == ["Neue Vorgaben übernehmen", "Meine Werte behalten"] and kopf == "NEUE VORGABEN",
          (text, knoepfe, kopf))
    check("Adresse neu im Feld", app.vars["LM_STUDIO_URL"].get() == GE.STANDARD["LM_STUDIO_URL"])
    feld = app.vars[V]
    wert = feld.get("1.0", "end").strip() if isinstance(feld, tk.Text) else feld.get()
    check("„Übernehmen“: neue Vorgabe im Feld und gespeichert", wert == NEU
          and json.load(open(p3, encoding="utf-8"))[V] == NEU, wert)
    app2 = starte(p3)
    check("Nächster Start: keine Meldung mehr", not gefragt and app2.vorgaben_melden() is None)
    p4 = datei({V: "Parroquia, Comune", "_synonyme_stand": GE.SYNONYME_STAND})
    antworten[0] = False
    app3 = starte(p4)
    feld = app3.vars[V]
    wert = feld.get("1.0", "end").strip() if isinstance(feld, tk.Text) else feld.get()
    GE.lade_einstellungen(p4)
    check("„Meine Werte behalten“: Wert bleibt, gespeichert, nicht noch einmal gefragt",
          len(gefragt) == 1 and wert == "Parroquia, Comune"
          and json.load(open(p4, encoding="utf-8"))[V] == "Parroquia, Comune" and not GE.NEUE_VORGABEN, wert)
    root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
