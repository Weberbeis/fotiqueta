# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 543 (Nutzer 30.12.2026: „dass die Detailansicht nicht in den Vordergrund kommt, wenn man ein anderes Bild öffnen möchte“).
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
eltern = tk.Toplevel(root); eltern.geometry("700x500+20+20")
def warte(s=0.6):
    ende = time.time() + s
    while time.time() < ende: root.update(); time.sleep(0.01)
oben = lambda f: not int(root.tk.call("wm", "stackorder", f._w, "isbelow", eltern._w))
def pruefe(name, oeffnen, fenster):
    warte(0.2); oeffnen(); warte(); f = fenster()
    check(f"{name}: neu geöffnet, vorne", f.winfo_exists() and oben(f))
    eltern.lift(); eltern.focus_force(); warte(0.2)
    check(f"{name}: liegt jetzt dahinter", not oben(f))
    oeffnen(); warte()
    check(f"{name}: anderes Foto - dasselbe Fenster kommt nach vorne", fenster() is f and oben(f))
    eltern.lift(); warte(0.2); oeffnen()
    eltern.after(30, lambda: (eltern.lift(), eltern.focus_force())); warte()       # so schiebt Windows das Fenster nach dem Klick wieder vor
    check(f"{name}: vom Fenster darunter verdeckt - kommt trotzdem nach vorne", oben(f))
    eltern.lift(); f.focus_force(); warte(0.1); f.lift = lambda *a: None; oeffnen(); del f.lift; warte()
    check(f"{name}: Fokus ja, aber verdeckt - auch dann", oben(f))
    rufe, _echt = [], f.deiconify
    f.state = lambda *a: "normal" if rufe else "iconic"; f.deiconify = lambda: (rufe.append(1), _echt())
    oeffnen(); check(f"{name}: minimiert - wird wiederhergestellt", rufe == [1], rufe); del f.state, f.deiconify
    f.destroy(); warte()

nf = types.SimpleNamespace(aktiv=0, gross=None, fenster=eltern, gross_zeichnen=lambda: None, gross_klick=lambda e: None, tasten_binden=lambda w: None)
pruefe("Gesichter/Haustiere zuordnen", lambda: G.GesichterFenster.grossansicht(nf), lambda: nf.gross)
te = types.SimpleNamespace(gross=None, fenster=eltern, ordner=os.getcwd(), gross_laden=lambda: None, gross_blaettern=lambda n: None)
pruefe("Tag-Editor", lambda: TE_.TagEditorFenster.gross_zeigen(te, os.path.join(os.getcwd(), "x.jpg")), lambda: te.gross)
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
