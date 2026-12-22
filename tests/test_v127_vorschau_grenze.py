# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 505: Tk hängt unter Windows ab ~4.500 gleichzeitig angezeigten Bildern und stürzt ab (Nutzer 22.12.2026:
# Tag-Editor mit 14.183 Fotos „mit Unterordnern“ -> „Fotiqueta.exe funktioniert nicht mehr“; ohne Fotiqueta
# nachgestellt). Tag-Editor und Fenster „Gesichter zuordnen“ halten jetzt nur die Bilder um den sichtbaren Teil
# (gui_stil.kachel_bereich) und geben weiter entfernte frei.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, time, queue, tempfile, threading, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

import gc
gc.disable()                          # Fallstrick Schritt 425 (Tk-Schriften im Hintergrund-Thread)
import gui_stil as S

print("1) kachel_bereich")
class Cv:
    def __init__(self, h, oben): self.h, self.oben = h, oben
    def winfo_height(self): return self.h
    def canvasy(self, y): return self.oben + y
check("oben, nur sichtbar: 4 Reihen à 5", S.kachel_bereich(Cv(600, 0), 166, 5, 3000, 0) == (0, 20), S.kachel_bereich(Cv(600, 0), 166, 5, 3000, 0))
v, b = S.kachel_bereich(Cv(600, 166 * 100), 166, 5, 3000, 1)
check("mitten, ±1 Bildschirm: um Reihe 100", 400 < v < 500 and 500 < b < 600 and b - v < 100, (v, b))
check("am Ende: bis zur letzten Kachel", S.kachel_bereich(Cv(600, 166 * 599), 166, 5, 3000, 1)[1] == 3000)
check("leere Liste", S.kachel_bereich(Cv(600, 0), 166, 5, 0, 2) == (0, 0))
v, b = S.kachel_bereich(Cv(20000, 10 * 1000), 10, 40, 100000, 2)
check("riesiges Fenster: höchstens VORSCHAU_HOECHSTENS", b - v <= S.VORSCHAU_HOECHSTENS and b > v, (v, b))
check("Obergrenze weit unter der Tk-Grenze (~4.500)", S.VORSCHAU_HOECHSTENS <= 2500)

try:
    import tkinter as tk
    root = tk.Tk(); root.geometry("820x640+0+0")
except Exception as e:
    root = None
    print(f"  (kein Fenster möglich: {e} - Teil übersprungen)")

if root:
    import gui_tageditor as G
    ordner = tempfile.mkdtemp()
    pfade = []
    for n in range(1500):
        p = os.path.join(ordner, f"f{n:05d}.jpg")
        Image.new("RGB", (60, 40), (n % 255, 90, 140)).save(p)
        pfade.append(p)
    open(os.path.join(ordner, "kaputt.jpg"), "wb").write(b"kein Bild")
    pfade.append(os.path.join(ordner, "kaputt.jpg"))

    class Stub(G.TagEditorFenster):
        def __init__(self):
            import tkinter.font as tkf
            self.fenster = root
            self.cv = tk.Canvas(root, width=800, height=600, highlightthickness=0)
            self.cv.pack()
            self.cv.configure(yscrollcommand=lambda a, b: self.vorschau_spaeter())
            self.kgr, self.geschlossen, self.ordner = tk.IntVar(value=120), False, ordner
            self.kachel_pos, self.kachel_items, self.gefaerbt, self.bilder = {}, {}, {}, {}
            self._kachel_liste, self._vorschau_halten, self._vorschau_kaputt, self._vorschau_nach = [], set(), set(), None
            self.thumb_q, self.lese_q, self.zaehl_q = queue.Queue(), queue.Queue(), queue.Queue()
            self.thumb_gen = self.lese_nr = self.zaehl_nr = 0
            self._thumb_lock, self._thumb_warte = threading.Lock(), None
            self.namen_schrift = tkf.Font(root, family="Segoe UI", size=9)
            root.update()

    f = Stub()
    K = 120
    kw, kh = max(K, 90) + 16, K + 46
    f.spalten = sp = max(1, (800 - 10) // kw)
    for n, p in enumerate(pfade):
        f._kachel_malen(p, n, K, kw, kh, sp)
    reihen = (len(pfade) + sp - 1) // sp
    f.cv.configure(scrollregion=(0, 0, 790, reihen * kh + 10))
    root.update()

    def pumpen(sek=8):
        ende = time.time() + sek
        while time.time() < ende:
            root.update(); f._abholen_jetzt()
            w = f._thumb_warte
            if f.thumb_q.empty() and (w is None or not w["laeuft"]) and f._vorschau_nach is None:
                time.sleep(0.2); root.update(); f._abholen_jetzt()
                if f.thumb_q.empty():
                    break
            time.sleep(0.02)

    print("2) Tag-Editor: nur um den sichtbaren Teil")
    f.thumb_gen += 1
    f.vorschau_auffrischen(); pumpen()
    sichtbar = pfade[:sp * 3]
    check("sichtbare Kacheln haben ihr Bild", all((p, K) in f.bilder and f.cv.itemcget(f.kachel_items[p][1], "image")
                                                  for p in sichtbar), len(f.bilder))
    check(f"bei {len(pfade)} Fotos nur wenige Bilder geladen", 0 < len(f.bilder) < 200, len(f.bilder))
    check("Fotos weit unten noch nicht geladen", not any(p == pfade[-10] for p, _ in f.bilder))
    print("3) ans Ende rollen")
    f.cv.yview_moveto(1.0); root.update(); pumpen()
    check("unten geladen", (pfade[-10], K) in f.bilder and bool(f.cv.itemcget(f.kachel_items[pfade[-10]][1], "image")))
    check("oben wieder freigegeben (Bild und Anzeige)", (pfade[0], K) not in f.bilder
          and not f.cv.itemcget(f.kachel_items[pfade[0]][1], "image"))
    check("Zahl bleibt klein", len(f.bilder) < 200, len(f.bilder))
    check("kaputtes Foto gemerkt, nicht bei jedem Rollen erneut", pfade[-1] in f._vorschau_kaputt)
    print("4) zurück nach oben: neu geladen")
    f.cv.yview_moveto(0.0); root.update(); pumpen()
    check("oben wieder da", (pfade[0], K) in f.bilder and bool(f.cv.itemcget(f.kachel_items[pfade[0]][1], "image")))
    check("unten freigegeben", (pfade[-10], K) not in f.bilder)
    print("5) Größe gewechselt: Bilder der alten Größe weg")
    f.kgr.set(180)
    f.vorschau_auffrischen()
    check("keine Bilder der alten Größe", all(k[1] == 180 for k in f.bilder), {k[1] for k in f.bilder})
    f.kgr.set(120)
    print("6) Bild aus der Warteschlange, das inzwischen weggerollt ist, wird nicht angezeigt")
    f._vorschau_halten = {pfade[0]}
    f.thumb_q.put((pfade[700], K, f.thumb_gen, Image.new("RGB", (10, 10))))
    f._abholen_jetzt()
    check("verworfen", (pfade[700], K) not in f.bilder)
    f.geschlossen = True
    f.cv.destroy()

    print("7) Fenster „Gesichter zuordnen“: dasselbe")
    import gui_gesichter as GG
    aus = tempfile.mkdtemp()
    for n in range(1200):
        Image.new("RGB", (40, 40), (n % 255, 100, 60)).save(os.path.join(aus, f"{n}.jpg"))

    class GStub(GG.GesichterFenster):
        def __init__(self):
            self.cv = tk.Canvas(root, width=800, height=600, highlightthickness=0)
            self.cv.pack()
            self.cv.configure(yscrollcommand=lambda a, b: self.gesichter_vorschau_spaeter())
            self.kgr = tk.IntVar(value=120)
            self.bilder, self.ansicht, self.spalten = {}, list(range(1200)), 6
            self.od = types.SimpleNamespace(ausschnitt_pfad=lambda i: os.path.join(aus, f"{i}.jpg"))
            self.vs = types.SimpleNamespace(ids=list(range(1200)))
            Kg = 120
            kw, kh = max(Kg, 100) + 20, Kg + 58
            self._bild_items = {k: self.cv.create_image(6 + (k % 6) * kw, 6 + (k // 6) * kh) for k in self.ansicht}
            self.cv.configure(scrollregion=(0, 0, 790, (1200 // 6 + 1) * kh))
            root.update()

    g = GStub()
    g.gesichter_vorschau()
    check("Gruppe mit 1.200 Gesichtern: nur wenige Bilder", 0 < len(g.bilder) < 200, len(g.bilder))
    check("erste Kachel hat ihr Bild", bool(g.cv.itemcget(g._bild_items[0], "image")))
    g.cv.yview_moveto(1.0); root.update(); time.sleep(0.15); root.update()
    check("nach dem Rollen: unten geladen, oben frei", (1199, 120) in g.bilder and (0, 120) not in g.bilder
          and not g.cv.itemcget(g._bild_items[0], "image"), len(g.bilder))
    root.destroy()

print("8) Quelltext: kein Laden aller Bilder mehr")
q = open(os.path.join(paket, "gui_gesichter.py"), encoding="utf-8").read()
z = q[q.index("def zeichne_kacheln"):q.index("def gesichter_vorschau_spaeter")]
check("Gesichter: zeichne_kacheln öffnet keine Bilddateien", "Image.open" not in z)
q = open(os.path.join(paket, "gui_tageditor.py"), encoding="utf-8").read()
z = q[q.index("    def kacheln_zeichnen"):q.index("    def _kachel_malen")]
check("Tag-Editor: kacheln_zeichnen startet keinen Lader für alle", "_thumbs_laden" not in z and "vorschau_auffrischen" in z)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
