# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 545 (Nutzer 30.12.2026: „Kann man bei der ‚großen Bildvorschau‘ auch einen Zoom einbauen“): Zoom beim Zuordnen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, json, time, tempfile

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)
J = os.path.join
try:
    import gc, importlib.util, tkinter as tk
    from PIL import Image
    gc.disable()
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})"); sys.exit(0)
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
M = sys.modules
E, EX, TE, TG, DB, PR = (M[n] for n in ("ft_einstellungen", "ft_exiftool", "ft_tageditor", "ft_tags", "dateinamen_bereinigen", "ft_protokoll"))
if not M["gui_system"].finde_exiftool("")[0]:
    print("ÜBERSPRUNGEN: ExifTool nicht gefunden"); sys.exit(0)
DB.PROTOKOLL_WURZEL = tempfile.mkdtemp()
m, antwort = [], [False]
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, _n=n, **k: m.append((_n, a[1])))
gui.messagebox.askyesno = lambda *a, **k: (m.append(("FRAGE", a[1])), antwort[0])[1]

import types
D, G, TE_ = (sys.modules[n] for n in ("gui_dialoge", "gui_gesichter", "gui_tageditor"))
Z = sys.modules["ft_zahlen"].ZoomAusschnitt
import numpy as np
from PIL import Image
print("1) Rechnung")
M4 = (800, 600, 4000, 2000)
z = Z(); f, x, y = z.lage(*M4)
check("Anfang: ganzes Bild, mittig", (round(f, 3), round(x), round(y)) == (0.2, 0, 100), (f, x, y))
punkt = lambda px, py: (lambda f, x, y: ((px - x) / f, (py - y) / f))(*z.lage(*M4))
vor = punkt(200, 300); z.zoomen(4, 200, 300, *M4); nach = punkt(200, 300)
check("der Punkt unter dem Mauszeiger bleibt", max(abs(a - b) for a, b in zip(vor, nach)) < 0.01, (vor, nach))
z.schieben(99999, 99999, *M4); f, x, y = z.lage(*M4); check("Ziehen endet am Bildrand", (round(x), round(y)) == (0, 0), (x, y))
z.schieben(-10, 0, *M4); check("… und danach sofort wieder zurück", round(z.lage(*M4)[1]) == -10)
z.hinzeigen(3800, 1800, 3900, 1900, *M4); f, x, y = z.lage(*M4)
check("Rechteck außerhalb wird sichtbar", x + 3900 * f <= 800.5 and y + 1900 * f <= 600.5 and x + 3800 * f >= 0)
for _ in range(30): z.zoomen(1.5, 0, 0, *M4)
check("höchstens achtfach", z.stufe == 8 and not z.zoomen(1.5, 0, 0, *M4))
for _ in range(30): z.zoomen(1 / 1.5, 0, 0, *M4)
check("nie kleiner als das ganze Bild", z.stufe == 1 and [round(v, 3) for v in z.lage(*M4)] == [0.2, 0, 100])
print("2) Fenster")
h = tempfile.mkdtemp(); namen = ("a.jpg", "a.jpg", "b.jpg")
for n in ("a.jpg", "b.jpg"): Image.effect_noise((6000, 4000), 60).convert("RGB").save(os.path.join(h, n), quality=70)
def fenster_bauen(eltern):
    w = object.__new__(G.GesichterFenster)
    w.fenster, w.gross, w.aktiv, w.vorschau_cache, w.T = eltern, None, 0, (None, None), {"einer": "Gesicht"}
    w.vs = types.SimpleNamespace(foto=np.array(namen), ids=["0", "1", "2"], status=lambda k: "", name_von=lambda k: "", stufe=lambda k: "keine")
    w.od = types.SimpleNamespace(voll=lambda r: os.path.join(h, r), g={str(i): {"groesse": (6000, 4000), "box": b} for i, b in
                                 enumerate(((300, 300, 400, 400), (5300, 3300, 400, 400), (2800, 1800, 400, 400)))})
    w.l_vorschlag = tk.Label(eltern, text="Kein Vorschlag"); w.knoepfe = {"ok": (tk.Label(eltern, text="Bestätigen   [Enter]"),)}
    w.taste = lambda e, fn: None
    w.gewaehlt = []; w.gross_klick = lambda e: w.gewaehlt.append((e.x, e.y))
    return w
eltern = tk.Toplevel(root); eltern.geometry("300x200+20+20")
w = fenster_bauen(eltern); w.grossansicht()
def warte(s=0.4):
    ende = time.time() + s
    while time.time() < ende: root.update(); time.sleep(0.01)
warte(1); cv, kn = w.gross_cv, w.gross_knoepfe; W, H = cv.winfo_width(), cv.winfo_height()
aus = lambda s: kn[s].instate(["disabled"])
check("Anfang: 100 %, „−“ und „Ganzes Bild“ grau, „+“ nicht", kn["stufe"]["text"] == "100 %" and aus("kleiner") and aus("ganz") and not aus("groesser"))
check("ganzes Bild: volle Auflösung noch nicht geladen", w.gross_voll is None)
cv.event_generate("<Motion>", x=100, y=100)
for _ in range(6): cv.event_generate("<MouseWheel>", x=100, y=100, delta=120)
warte(); check("Mausrad nach vorne vergrößert", 3.7 < w.gross_zoom.stufe < 3.9 and kn["stufe"]["text"] == "381 %", kn["stufe"]["text"])
check("nur der sichtbare Teil wird gezeichnet", w.gross_bild.width() <= W and w.gross_bild.height() <= H)
check("hineingezoomt: volle Auflösung", not (w.gross_zoom.lage(*w.gross_mass)[0] > 1) or w.gross_voll[1].width == 6000)
cv.event_generate("<Button-1>", x=400, y=300)
for n in range(1, 6): cv.event_generate("<B1-Motion>", x=400 - 20 * n, y=300)
x1 = w.gross_zoom.lage(*w.gross_mass)[1]; cv.event_generate("<ButtonRelease-1>", x=300, y=300); warte()
check("Ziehen verschiebt und wählt nichts aus", x1 < -50 and not w.gewaehlt, (x1, w.gewaehlt))
cv.event_generate("<Button-1>", x=200, y=200); cv.event_generate("<B1-Motion>", x=202, y=201); cv.event_generate("<ButtonRelease-1>", x=202, y=201)
check("Klick (auch leicht verwackelt) wählt weiterhin", w.gewaehlt == [(202, 201)], w.gewaehlt)
stufe = w.gross_zoom.stufe; w.aktiv = 1; w.gross_zeichnen()
_, fx0, fy0, fx1, fy1 = next(t for t in w.gross_flaechen if t[0] == 1)
check("anderes Gesicht im selben Foto: Zoom bleibt, Gesicht ist zu sehen", w.gross_zoom.stufe == stufe and 0 <= fx0 and fx1 <= W and 0 <= fy0 and fy1 <= H, (fx0, fy0, fx1, fy1, W, H))
for _ in range(9): kn["groesser"].invoke()
warte(); check("Knopf „+“ bis zum Ende, dann grau", kn["stufe"]["text"] == "800 %" and aus("groesser"), kn["stufe"]["text"])
check("ganz nah: aus der vollen Auflösung", w.gross_voll and w.gross_voll[1].width == 6000)
w.gross.focus_force(); warte(0.2); w.gross.event_generate("<Key-minus>"); warte(); check("Taste −", kn["stufe"]["text"] == "533 %", kn["stufe"]["text"])
w.gross.event_generate("<Key-0>"); warte(); check("Taste 0: ganzes Bild", kn["stufe"]["text"] == "100 %")
w.gross.event_generate("<Key-plus>"); warte(); check("Taste +", kn["stufe"]["text"] == "150 %")
w.aktiv = 2; w.gross_zeichnen(); check("anderes Foto: wieder ganz", kn["stufe"]["text"] == "100 %" and w.gross_voll is None)
w.aktiv = None; w.gross_zeichnen(); kn["groesser"].invoke(); warte(0.1); check("Gruppe erledigt: Zoom ohne Bild stört nicht", True)
w.gross.destroy(); warte(0.1); w.gross_zoomen(2); check("geschlossen: Speicher frei", w.gross is None and w.gross_voll is None)
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
