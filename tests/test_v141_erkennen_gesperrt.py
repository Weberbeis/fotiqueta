# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 542 (Nutzer 30.12.2026: „‚Tiere suchen‘ ist aktiv, obwohl ‚Gesichter suchen‘ läuft“).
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

pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf), exist_ok=True)
f = tk.Toplevel(root); app = gui.App(f, pf); f.geometry("1300x900+0+0")
app.vars["BILD_ORDNER"].set(tempfile.mkdtemp())
def warte(sek=20):
    ende, ruhig = time.time() + sek, 0
    while time.time() < ende and ruhig < 60: root.update(); time.sleep(0.02); ruhig = 0 if app.lauf.laeuft() else ruhig + 1
app.zeige_seite("haustiere"); warte()
GS = {"verfuegbar": True, "gelernt": 9, "personen": 3, "ordner": True, "bibliothek": True, "dateien": 50, "nicht_durchsucht": 0, "offen": (4, 2)}
TS = {"verfuegbar": True, "gelernt": 0, "namen": 0, "ordner": True, "dateien": 9790, "nicht_durchsucht": 8, "offen": (0, 0), "gefunden": 0}
app.gesichter_status_zeigen = app.tiere_status_zeigen = lambda *a, **k: None
app.gesichter_schritte_zeigen(GS); app.tiere_schritte_zeigen(TS); root.update()
aktiv = lambda: ({n: k[5].aktiv for n, k in app.gs_karten.items()}, {n: k[5].aktiv for n, k in app.ts_karten.items()})
tt = lambda: [str(b["state"]) for b in (app.gs_loeschen_knopf, app.ts_lernen_knopf, app.ts_loeschen_knopf)]
frei = aktiv()
check("vorher: „Tiere suchen“ möglich, rote Zahl", frei[1]["suchen"] and "9.790" in app.tiere_status.cget("text"))
halt = [False]
def lange():
    while not halt[0]: time.sleep(0.02)
app._starte_aufgabe(lange, "x", ausgabe="gesichter"); root.update()
check("während der Aufgabe: alle Schritte beider Seiten gesperrt", not any(v for d in aktiv() for v in d.values()), aktiv())
check("auch „lernen“ und „löschen“", tt() == ["disabled"] * 3, tt())
check("keine alte Zahl, kein „Weiter“, dafür der Grund", "9.790" not in app.tiere_status.cget("text") + app.ts_karten["suchen"][3].cget("text")
      and "läuft gerade" in app.tiere_status.cget("text") and not app.ts_weiter.cget("text") and app._ts_weiter_aktion is None, app.tiere_status.cget("text"))
app.ts_karten["suchen"][5].invoke(); check("Klick bewirkt nichts, keine Meldung", not m, m)
app.tiere_schritte_zeigen(TS); root.update()
check("ein verspätetes Ergebnis hebt die Sperre nicht auf", not any(aktiv()[1].values()) and "9.790" not in app.tiere_status.cget("text"))
halt[0] = True; warte()
check("danach alles wie vorher", aktiv() == frei and tt() == ["normal"] * 3 and app._ts_weiter_aktion is not None, (aktiv(), tt()))
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
