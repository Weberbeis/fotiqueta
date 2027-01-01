# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 552 (Nutzer 30.12.2026: „‚anderer Name‘ funktioniert gerade nicht – warum?“): Rückfragen nie an einer minimierten Großansicht.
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
import numpy as np
ST = sys.modules["gui_stil"]
w = object.__new__(G.GesichterFenster); w.fenster = tk.Toplevel(root); w.fenster.geometry("900x600+20+20")
w.cv = tk.Canvas(w.fenster, takefocus=1); w.cv.pack(fill="both", expand=True); w.gross = None; w.T = G.GesichterFenster.T
w.vs = types.SimpleNamespace(personen=lambda: ["Anna", "Bert"], aehnlichste=lambda ks, n: [("Anna", 0.6)], setze=lambda ks, art, n=None: gesetzt.append((art, n)))
w.personenbild = lambda *a: None; w.ziele = lambda: [0]; w.gruppe = ("v", "Anna"); gesetzt = []
def warte(s=0.3):
    ende = time.time() + s
    while time.time() < ende: root.update(); time.sleep(0.01)
def grossansicht():
    w.gross = tk.Toplevel(w.fenster); w.gross.geometry("500x400+200+100"); w.gross_cv = tk.Canvas(w.gross, takefocus=1); w.gross_cv.pack(); warte()
def fokus(x):
    x.winfo_toplevel().lift(); x.focus_force(); warte()
fokus(w.cv); check("ohne Großansicht: das Fenster selbst", w.dialog_eltern() is w.fenster)
grossansicht(); fokus(w.gross_cv); check("in der Großansicht gearbeitet: an ihr", w.dialog_eltern() is w.gross)
fokus(w.cv); check("Großansicht offen, aber im Fenster geklickt: am Fenster", w.dialog_eltern() is w.fenster)
def auswahl(danach):
    """„Anderer Name“ wie per Klick; schaut nach 400 ms, ob die Auswahl zu sehen ist, dann danach(dlg)."""
    bild = {}
    def sehen():
        d = w._namen_dlg; bild.update(sichtbar=bool(d.winfo_viewable()), eltern=d.master, d=d); danach(d)
    w.fenster.after(400, sehen); w.nach_aktion = lambda ks: None; w.aktion("anders"); return bild
w.gross.withdraw() if root.tk.call("tk", "windowingsystem") == "x11" else w.gross.iconify()      # ohne Fensterverwaltung: versteckt
warte(); w.fenster.focus_force(); warte()
b = auswahl(lambda d: d.event_generate("<Escape>") or d.destroy())
check("Großansicht minimiert: Namensauswahl trotzdem zu sehen", b["sichtbar"] and b["eltern"] is w.fenster, b)
check("abgebrochen: kein Name gesetzt", gesetzt == [], gesetzt)
def zweimal(d):
    zweimal.erg = w.namen_waehlen([0]); zweimal.gleich = w._namen_dlg is d and d.winfo_exists(); d.destroy()
auswahl(zweimal); check("noch einmal gedrückt: kein zweites Auswahlfenster", zweimal.erg is None and zweimal.gleich)
gefragt = []; _echt = ST.namen_fragen; ST.namen_fragen = lambda eltern, *a, **k: gefragt.append(eltern) or None
w.aktion("neu"); check("„Neuer Name“ ebenso am Fenster", gefragt == [w.fenster]); ST.namen_fragen = _echt
del w.nach_aktion
w.ansicht, w.markiert, w.aktiv = [0, 1], {0}, 0
w.od = types.SimpleNamespace(rueck=[])                     # seit Schritt 579 fragt nach_aktion den letzten Schritt ab
for n in ("liste_fuellen", "zeichne_kacheln", "zeige_aktiv", "naechstes_foto_vorladen"): setattr(w, n, lambda: None)
w._aktion_in = w.dialog_eltern(); w.gross_cv.focus_set = lambda: gefragt.append("gross"); w.nach_aktion([0]); warte()
check("danach bleibt die Tastatur im Fenster", "gross" not in gefragt)
w.gross.deiconify(); warte(); w.ansicht, w._aktion_in = [0, 1], w.gross; w.nach_aktion([0])
check("in der Großansicht begonnen: dort geht es weiter", gefragt[-1] == "gross")
w.gross.destroy(); w.ansicht = [0, 1]; w.nach_aktion([0]); check("Großansicht inzwischen zu: kein Fehler", True)
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
