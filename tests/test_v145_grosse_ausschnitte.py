# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 551 (Nutzer 30.12.2026: „das neue ‚groß‘ wird entsprechend größer“): größere Ausschnitte für „Groß“.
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
FG = sys.modules["ft_gesichter"]
import numpy as np
from PIL import Image
print("1) Ausschnitt schneiden")
h = tempfile.mkdtemp(); foto = os.path.join(h, "a.jpg")
bild = Image.effect_noise((6000, 4000), 90).convert("RGB"); bild.paste((250, 0, 0), (3000, 2000, 3150, 2200)); bild.save(foto, quality=92)
klein, f0 = FG.lade_bild(foto); masse = klein.size
box = tuple(v / f0 for v in (3000, 2000, 150, 200))
ziel = os.path.join(h, "g.jpg")
check("aus dem Foto, 240 Punkte", FG.schneide_gross(foto, box, masse, ziel) and max(Image.open(ziel).size) == 240)
p = np.asarray(Image.open(ziel).convert("RGB")).astype(int); rot = (p[..., 0] > 180) & (p[..., 1] < 90)
ys, xs = np.nonzero(rot); H, W = rot.shape
check("richtige Stelle: Gesicht mittig, Rand rundherum", abs(xs.mean() - W / 2) < 6 and abs(ys.mean() - H / 2) < 6 and abs((ys.max() - ys.min()) / H - 200 / 320) < 0.05, (xs.mean(), ys.mean(), W, H))
check("keine Hilfsdatei übrig", not os.path.exists(ziel + ".tmp"))
check("Foto inzwischen anders zugeschnitten: nein", FG.schneide_gross(foto, box, (masse[1], masse[0]), os.path.join(h, "x.jpg")) is False and not os.path.exists(os.path.join(h, "x.jpg")))
check("Foto fehlt: nein, kein Abbruch", FG.schneide_gross(os.path.join(h, "weg.jpg"), box, masse, ziel) is False)
print("2) Dateien je Gesicht")
os.environ["APPDATA"] = tempfile.mkdtemp()
od = FG.OrdnerDaten(h); od.fotos = {"a.jpg": {"mtime": 1.0, "ids": [0, 1, 2]}}
for i in range(3):
    od.g[i] = {"rel": "a.jpg" if i < 2 else "weg.jpg", "v": np.zeros(4, np.float32), "box": np.array(box, np.float32), "breite": 150.0, "schaerfe": 200.0, "lang": 6000.0, "name": "", "groesse": masse}
    Image.new("RGB", (128, 170), (0, 0, 250)).save(od.ausschnitt_pfad(i))
check("ohne großen Ausschnitt: der kleine", od.ausschnitt_datei(0, 220) == od.ausschnitt_pfad(0))
Image.new("RGB", (180, 240)).save(od.gross_pfad(0))
check("mit: für „Groß“ der große, sonst der kleine", od.ausschnitt_datei(0, 220) == od.gross_pfad(0) and od.ausschnitt_datei(0, 160) == od.ausschnitt_pfad(0))
os.utime(od.gross_pfad(0), (1, 1)); check("veralteter großer zählt nicht", od.ausschnitt_datei(0, 220) == od.ausschnitt_pfad(0))
od.ausschnitt_entfernen(0); check("Entfernen löscht beide", not os.path.exists(od.gross_pfad(0)) and not os.path.exists(od.ausschnitt_pfad(0)))
Image.new("RGB", (128, 170), (0, 0, 250)).save(od.ausschnitt_pfad(0))
od.ausschnitt_entfernen(0); check("… auch ohne großen", not os.path.exists(od.ausschnitt_pfad(0)))
Image.new("RGB", (128, 170), (0, 0, 250)).save(od.ausschnitt_pfad(0))
print("3) Fenster: erst der kleine, dann der große")
w = object.__new__(G.GesichterFenster); w.fenster = tk.Toplevel(root); w.fenster.geometry("900x500+20+20")
w.cv = tk.Canvas(w.fenster, bg="white"); w.cv.pack(fill="both", expand=True); w.kgr = tk.IntVar(value=160)
import queue
w._gross_liste, w._gross_fertig, w._gross_faden, w._gross_ohne = [], queue.Queue(), None, set()
w.ansicht, w.gruppe, w.markiert, w.aktiv, w.vorher, w.bilder, w.od = [0, 1, 2], ("v", "Anna"), set(), None, {}, {}, od
w.vs = types.SimpleNamespace(p1=["Anna"] * 3, s1=[0.7] * 3, ids=[0, 1, 2], stufe=lambda k: "hoch", status=lambda k: None)
w.knoepfe_beschriften = lambda: None
def warte(s=0.3):
    ende = time.time() + s
    while time.time() < ende: root.update(); time.sleep(0.01)
warte(); w.zeichne_kacheln(); warte()
check("Mittel: nichts wird nachgeschnitten", not any(os.path.exists(od.gross_pfad(i)) for i in range(3)))
rufe, _echt = [], FG.schneide_gross
FG.schneide_gross = lambda *a: (rufe.append(a[3]), time.sleep(0.2), _echt(*a))[2]
w.kgr.set(220); t0 = time.time(); w.zeichne_kacheln(); dauer = time.time() - t0
erst = dict(w.bilder)
check("Groß: sofort gezeichnet (kleiner Ausschnitt), Oberfläche wartet nicht", dauer < 0.2 * 2 and erst[(0, 220)].height() == 220, dauer)
warte(3)
check("danach der große aus dem Foto", os.path.exists(od.gross_pfad(0)) and os.path.exists(od.gross_pfad(1)) and w.bilder[(0, 220)] is not erst[(0, 220)]
      and w.cv.itemcget(w._bild_items[0], "image") == str(w.bilder[(0, 220)]))
r = w._rahmen_items[0]; x0, y0, _, _ = w.cv.bbox(w._bild_items[0]); a = w.cv.coords(r["schild"][0])
check("Schild sitzt am neuen Bild", abs(a[0] - x0) <= 1 and abs(a[1] - y0) <= 1, (a, x0, y0))
check("Foto fehlt: der kleine bleibt", w.bilder[(2, 220)] is erst[(2, 220)] and not os.path.exists(od.gross_pfad(2)))
n = len(rufe); w.bilder.clear(); w.zeichne_kacheln(); warte(0.8)
check("noch einmal zeigen: nichts wird neu geschnitten", len(rufe) == n == 3, (n, len(rufe)))
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
