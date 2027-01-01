# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 579: „Ignorieren“ in „Gesichter/Tiere zuordnen“ - nur Betroffenes neu rechnen, Rückmeldung, wartende Klicks verwerfen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, gc, json, time, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
import numpy as np
from PIL import Image

paket = os.path.dirname(os.path.abspath(SKRIPT))
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
import ft_gesichter as G

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

r = np.random.default_rng(7)
PERSONEN = ["Anna", "Bert", "Clara", "David", "Emil"]
ZENTRUM = r.normal(size=(len(PERSONEN) + 6, 128)); ZENTRUM /= np.linalg.norm(ZENTRUM, axis=1)[:, None]
def vektor(wer):
    v = ZENTRUM[wer] + r.normal(size=128) * 0.07
    return (v / np.linalg.norm(v)).astype(np.float32)

tmp = tempfile.mkdtemp(); ordner = os.path.join(tmp, "Fotos"); os.makedirs(ordner)
ANZAHL, FOTOS = 240, 90
for f_ in range(FOTOS):
    Image.new("RGB", (400, 300), (90, 120, 150)).save(os.path.join(ordner, f"f{f_:03d}.jpg"))
od = G.OrdnerDaten(ordner)
for i in range(ANZAHL):
    wer = int(r.integers(0, len(ZENTRUM)))
    od.g[i] = {"rel": f"f{int(r.integers(0, FOTOS)):03d}.jpg", "v": vektor(wer), "box": np.array([20, 20, 120, 120], np.float32), "breite": 300.0,
               "schaerfe": 500.0, "lang": 400.0, "groesse": (400, 300), "name": PERSONEN[wer] if wer < len(PERSONEN) and i % 5 == 0 else ""}
    Image.new("RGB", (120, 120), (200, 150, 120)).save(od.ausschnitt_pfad(i))
gelernt = [k % len(PERSONEN) for k in range(40)]
sammlung = {"v": np.array([vektor(k) for k in gelernt]), "name": np.array([PERSONEN[k] for k in gelernt]), "stand": {},
            "pfad": np.array([od.voll(f"f{k:03d}.jpg") if k < 5 else f"/anderswo/{k}.jpg" for k in range(40)])}

print("1) Nur Betroffenes neu rechnen - Ergebnis wie bei einer ganzen Berechnung")
def stand(vs):
    return ([(str(a), str(b), round(float(c), 4), round(float(d), 4)) for a, b, c, d in zip(vs.p1, vs.p2, vs.s1, vs.s2)],
            vs.gruppen(), vs.offen_zahl(), {k: v[0] for k, v in vs.doppelt.items()})
vs = G.Vorschlaege(od, sammlung); anders = []
for schritt in range(60):
    art = ("ignoriert", "name", "kein", "spaeter", "offen", "zurueck", "neu", "behalten")[int(r.integers(8))]
    ks = [int(k) for k in r.choice(ANZAHL, int(r.integers(1, 5)), replace=False)]
    if art == "zurueck": vs.rueckgaengig()
    elif art == "neu": vs.setze(ks, "name", f"Neu {schritt % 7}")
    elif art == "name": vs.setze(ks, "name", {k: str(vs.p1[k]) for k in ks})
    else: vs.setze(ks, art)
    if stand(vs) != stand(G.Vorschlaege(od, sammlung)):
        anders.append((schritt, art))
check("60 zufällige Entscheidungen: jedes Mal gleich", not anders, anders)
vs.DOPPELT = 0.1; vs._stand = None; vs.berechne()
for k in range(0, 60, 7): vs.setze([k], ("ignoriert", "offen")[k % 2])
zwei = G.Vorschlaege(od, sammlung); zwei.DOPPELT = 0.1; zwei._stand = None; zwei.berechne()
check("… auch mit „doppelt erkannt“ (Tiere)", stand(vs) == stand(zwei) and vs.doppelt, vs.doppelt)
od.entsch.clear(); od.rueck.clear(); od.speichere_entscheidungen()
vs = G.Vorschlaege(od, sammlung); P = vs.P
k = next(k for k in range(ANZAHL) if vs.status(k) is None and vs.stufe(k) != "keine")
vs.setze([k], "ignoriert")
check("Ignorieren: die Ähnlichkeiten bleiben stehen (keine neue Berechnung)", vs.P is P)
vs.setze([k], "name", "Anna")
check("Bestätigen: der Name lernt dazu", vs.P is not P and vs.name_von(k) == "Anna")
E = sys.modules["ft_einstellungen"]; vorher = E.GESICHT_VORSCHLAEGE
E.GESICHT_VORSCHLAEGE = -2; vs.einstellen(); streng = stand(vs)[0]; frisch = stand(G.Vorschlaege(od, sammlung))[0]
E.GESICHT_VORSCHLAEGE = vorher; vs.einstellen()
check("andere Grenzen: alles neu", streng == frisch)
od.entsch.clear(); od.rueck.clear(); od.speichere_entscheidungen()
leer = G.Vorschlaege(od, {"v": np.zeros((0, 128)), "name": [], "pfad": []})
leer.setze([1], "ignoriert"); leer.setze([2], "name", "Erste"); erster = stand(leer) == stand(G.Vorschlaege(od, {"v": np.zeros((0, 128)), "name": [], "pfad": []}))
leer.rueckgaengig()
check("noch nichts gelernt: erster Name und zurück", erster and not len(leer.pnamen) and leer.status(1) == "ignoriert")
od.entsch.clear(); od.rueck.clear(); od.speichere_entscheidungen()

print("2) Fenster: Rückmeldung und wartende Klicks")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    root = None
    print(f"  (kein Fenster möglich: {e} - Teil übersprungen)")
if root:
    gc.disable()                                               # siehe CLAUDE.md: Tk-Schriften nie in einem Hintergrund-Faden aufräumen
    G.speichere_sammlung(sammlung)
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json")); app.vars["BILD_ORDNER"].set(ordner); ft.BILD_ORDNER = ordner
    f = gui.GesichterFenster(app, od); f.fenster.geometry("1400x900+0+0"); root.update()
    text = lambda *p, **w: sys.modules["ft_sprache"].text("gesichter", *p, **w)
    f.oeffne_gruppe(max((g for g in f.gruppen_liste if g[0][0] == "v"), key=lambda g: len(g[2]))[0]); root.update()
    n, gesehen, echt = len(f.ansicht), [], f.vs.setze
    def merken(*a, **k):
        gesehen.append((f.l_info.cget("text"), str(f.fenster.cget("cursor")))); echt(*a, **k)
    f.vs.setze = merken
    erstes, zweites, drittes = f.ansicht[:3]
    f.knoepfe["ignoriert"][0].invoke()
    check("während der Klick arbeitet: „Wird übernommen …“ und Warte-Zeiger", gesehen == [(text("uebernehme"), "watch")], gesehen)
    check("danach steht da, was geschehen ist", f.l_info.cget("text") == "✓ " + f.vs.rueck_text(od.rueck[-1]) and "1" in f.l_info.cget("text"), f.l_info.cget("text"))
    check("… Zeiger wieder normal, nächstes Gesicht aktiv", str(f.fenster.cget("cursor")) == "" and f.aktiv == zweites and len(f.ansicht) == n - 1)
    root.update()
    check("schneller Klick: auch der nächste zählt", (f.knoepfe["ignoriert"][0].invoke(), f.vs.status(zweites))[1] == "ignoriert")
    def langsam(*a, **k):                                      # in der Wartezeit noch dreimal geklickt und zweimal „I“ gedrückt
        for _ in range(3): f.fenster.after(0, f.knoepfe["ignoriert"][0].invoke)
        for _ in range(2): f.cv.event_generate("<KeyPress-i>", when="tail")
        time.sleep(f.WARTEN_AB + 0.1); echt(*a, **k)
    f.vs.setze = langsam; m = len(f.ansicht); r_ = len(od.rueck)
    f.knoepfe["ignoriert"][0].invoke(); f.vs.setze = merken; root.update()
    check("langsam: fünf weitere Klicks treffen kein anderes Gesicht", f.vs.status(drittes) == "ignoriert" and len(f.ansicht) == m - 1 and len(od.rueck) == r_ + 1,
          (m, len(f.ansicht), len(od.rueck) - r_))
    f.knoepfe["ignoriert"][0].invoke()
    check("… danach geht es normal weiter", len(f.ansicht) == m - 2)
    f.markiert = set(f.ansicht[:2]); f.zeichne_kacheln()
    check("Markierung geht vor der Meldung", f.l_info.cget("text") == text("markiert", anzahl=2), f.l_info.cget("text"))
    f.auswahl_aufheben(); f.meldung("x", bleibt=30); ende = time.time() + 3
    while time.time() < ende and f.l_info.cget("text"): root.update(); time.sleep(0.01)
    check("die Meldung verschwindet von selbst", f.l_info.cget("text") == "")
    f.rueckgaengig(); root.update()
    check("Rückgängig: Meldung und Gesicht wieder da", f.l_info.cget("text").startswith("✓ ") and len(f.ansicht) == m - 1, (f.l_info.cget("text"), len(f.ansicht)))
    def kaputt(*a, **k): raise OSError("Platte voll")
    f.vs.setze = kaputt
    try: f.aktion("ignoriert"); gemeldet = False
    except OSError: gemeldet = True
    f.vs.setze = merken
    check("Fehler beim Speichern: gemeldet, das Fenster bleibt bedienbar", gemeldet and not f._beschaeftigt and str(f.fenster.cget("cursor")) == "" and f.l_info.cget("text") == "")

    print("3) Nächstes Foto im Hintergrund")
    m_ = len(f.ansicht); f.aktion("ignoriert"); f._vorladen[0].join()
    pfad = od.voll(str(f.vs.foto[f.ansicht[f.ansicht.index(f.aktiv) + 1]])); geladen, lade = [], G.lade_bild
    vorgeladen = f._vorladen[1]["pfad"]
    sys.modules["ft_gesichter"].lade_bild = lambda p, voll=False: (geladen.append(p), lade(p, voll))[1]
    bild = f.foto_laden(vorgeladen)
    sys.modules["ft_gesichter"].lade_bild = lade
    check("das Foto nach dem nächsten Klick ist schon gelesen", not geladen and bild.size == (400, 300) and len(f.ansicht) == m_ - 1, geladen)
    check("… und die Zeilen rechts nutzen die ganze Spalte", f.l_vorschlag.pack_info()["fill"] == "x" and f.l_foto.pack_info()["fill"] == "x")
    f.fenster.destroy(); root.update(); root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
