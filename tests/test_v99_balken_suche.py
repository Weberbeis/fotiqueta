# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 426 (Nutzer 17.12.2026: Fortschrittsbalken am Ende bei Gesichter- und Tiersuche unruhig): die Suchen nach dem
# Lauf füllen den Balken einmal gemeinsam, ohne Sprung zurück; gemeldet wird mehrmals je Sekunde statt alle 25 Fotos.
import os, sys, time, types, gc, tempfile
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


gc.disable()
import Fotiqueta_kern as ft
M = sys.modules
GE, TI, AU, E = M["ft_gesichter"], M["ft_tiere"], M["ft_ausgabe"], M["ft_einstellungen"]

print("1) echte Suche mit langsamer Erkennung, 36 Fotos, Gesichter und Tiere")
ordner = tempfile.mkdtemp()
pfade = []
for i in range(36):
    pfade.append(os.path.join(ordner, f"f{i:02}.jpg"))
    with open(pfade[-1], "wb") as d:
        d.write(b"x")
zeilen = [{"Vollstaendiger_Pfad": p, "Status": "Fertig"} for p in pfade]
gemerkt = []


class Leer:
    def __init__(self, od): pass
    def offen_zahl(self): return 0, 0


for m, kl, vo in ((GE, "OrdnerDaten", "Vorschlaege"), (TI, "TierDaten", "TierVorschlaege")):
    k = getattr(m, kl)
    m.verfuegbar = lambda: (True, "")
    k.__init__ = lambda s, o: s.__dict__.update(ordner=o, fotos={}, g={}, entsch={})
    k.braucht_suche = lambda s, p: True
    k.lies_namen = lambda s, d, a, f: {}
    k.foto_aufnehmen = lambda s, p, r: time.sleep(0.03)
    k.speichere = lambda s: gemerkt.append("gespeichert")
    setattr(m, vo, Leer)
GE.SUCHE_MELDEN_S = 0.0
E.BILD_ORDNER, E.ABBRUCH_ANGEFORDERT = ordner, False
AU.HOERER = lambda t, k: gemerkt.append((t, k))
ft.gesichter_nach_lauf(zeilen, (0, 2))
ft.tiere_nach_lauf(zeilen, (1, 2))
AU.HOERER = None
alle = [e for e in gemerkt if isinstance(e, tuple)]
nrn = [k["nr"] for _, k in alle if k.get("was") == "gesichter_suchen" and "nr" in k]
check("jedes Foto gemeldet statt nur 25 und 36", nrn == list(range(1, 37)), nrn)
check("zwischengespeichert nur alle 25 Fotos und am Ende", gemerkt.count("gespeichert") == 4, gemerkt.count("gespeichert"))
check("Startzeilen mit Phase", [k["phase"] for _, k in alle if k.get("phase")] == [(0, 2), (1, 2)])
texte = []
GE.OrdnerDaten(ordner).suche(pfade, fortschritt=texte.append)
check("ohne Oberfläche weiter alle 25 Fotos", len(texte) == 2, texte)

print("2) Balken in der echten Oberfläche")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
except Exception as e:
    print(f"Ohne Fenster: nur Teil 1 ({e})")
    root = None
if root:
    import gui_lauf

    class B:
        def __init__(s): s.w = {"mode": "determinate", "value": 36, "maximum": 36}
        def configure(s, **k): s.w.update(k); s.werte.append(float(s.w["value"]) / float(s.w["maximum"]))
        werte = []
        def cget(s, n): return s.w[n]
        def stop(s): pass
        def grid(s): pass
        def winfo_manager(s): return "grid"
    att = types.SimpleNamespace(balken=B(), fortschritt_text=tk.Label(root), such_phase=None, aufgabe_art="lauf",
                                lauf=types.SimpleNamespace(stopp_gewuenscht=False))
    for t, k in alle:
        gui_lauf.LaufSteuerung.aktualisiere_fortschritt(att, t, k)
    w = att.balken.werte
    check("Balken beginnt einmal neu und läuft nie zurück", w[0] == 0 and w == sorted(w), w)
    check("keine Sprünge (größter Schritt unter 3 %)", max(b - a for a, b in zip(w, w[1:])) < 0.03)
    check("nach Gesichtern halb, am Ende voll", 0.5 in w and w[-1] == 1)
    vor = len(w)
    gui_lauf.LaufSteuerung.aktualisiere_fortschritt(att, "Namen", {"art": "aufgabe", "was": "tiere_suchen",
                                                                  "teil": "namen_einlesen", "nr": 1, "gesamt": 900})
    check("Namen einlesen bewegt den gemeinsamen Balken nicht", len(w) == vor)
    att.such_phase = None
    gui_lauf.LaufSteuerung.aktualisiere_fortschritt(att, "x", {"art": "aufgabe", "was": "tiere_suchen", "nr": 5, "gesamt": 10})
    check("Suche von der Seite aus: Balken wie bisher", w[-1] == 0.5, w[-1])
    root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
