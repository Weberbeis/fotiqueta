# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 541 (Nutzer 30.12.2026: „aber ‚Aufnahmedaten lesen‘ macht er jetzt zum 2. Mal?“): „Anwenden“ liest nur Neues und Geändertes.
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

import shutil
w = J(tempfile.mkdtemp(), "Bilder"); os.makedirs(J(w, "2020", "05")); os.makedirs(J(w, "leer1")); os.makedirs(J(w, "leer2"))
rufe, _run = [], EX.run_exiftool
def zaehle(args, *a, **k):
    if "-BurstUUID" in args: rufe.append([os.path.basename(x) for x in args if str(x).endswith(".jpg")])
    return _run(args, *a, **k)
EX.run_exiftool = zaehle
bilder = [J(w, "2020", "05", f"IMG_{i}.jpg") for i in range(6)]
for i, p in enumerate(bilder):
    Image.new("RGB", (40, 30), (i, 0, 0)).save(p); _run(["-overwrite_original", f"-DateTimeOriginal=2020:05:0{i + 1} 10:00:00", p])
DB.LESE_PAKET = 4
print("1) Lesen")
erst = DB.lies_aufnahmedaten(bilder)
check("beim ersten Mal alle, in Paketen", [len(r) for r in rufe] == [4, 2] and len(erst) == 6, rufe)
rufe.clear(); check("zweites Mal: gleiches Ergebnis ohne ExifTool", DB.lies_aufnahmedaten(bilder) == erst and rufe == [], rufe)
_run(["-overwrite_original", "-DateTimeOriginal=2021:07:08 10:00:00", bilder[2]])
neu = J(w, "2020", "05", "neu.jpg"); shutil.copy(bilder[0], neu)
d = DB.lies_aufnahmedaten(bilder + [neu])
check("nur die geänderte und die neue Datei", rufe == [["IMG_2.jpg", "neu.jpg"]] and len(d) == 7, rufe)
check("geändertes Datum gilt", d[os.path.normcase(bilder[2])]["datum"].startswith("2021:07:08"), d)
z = os.stat(bilder[1]); _run(["-overwrite_original", "-P", "-DateTimeOriginal=2020:09:02 10:00:00", bilder[1]])
os.utime(bilder[1], ns=(z.st_atime_ns, z.st_mtime_ns)); rufe.clear(); d = DB.lies_aufnahmedaten(bilder)
check("gleiche Größe und Zeit, aber neu geschrieben: trotzdem gelesen", os.path.getsize(bilder[1]) == z.st_size
      and rufe == [["IMG_1.jpg"]] and d[os.path.normcase(bilder[1])]["datum"].startswith("2020:09"), rufe)
d[os.path.normcase(bilder[0])]["datum"] = "x"
check("Ergebnis ist eine Kopie, der Merker bleibt heil", DB.lies_aufnahmedaten(bilder[:1])[os.path.normcase(bilder[0])]["datum"] != "x")
os.remove(neu); check("gelöschte Datei: kein altes Ergebnis", DB.lies_aufnahmedaten([neu]) == {})
def abbruch(args, *a, **k):
    if len(rufe) >= 1: raise EX.ExifToolAbgebrochen("x")
    return zaehle(args, *a, **k)
DB._AUFNAHMEDATEN.clear(); rufe.clear(); EX.run_exiftool = abbruch
try: DB.lies_aufnahmedaten(bilder)
except EX.ExifToolAbgebrochen: pass
EX.run_exiftool = zaehle; rufe.clear(); DB.lies_aufnahmedaten(bilder)
check("nach „Stoppen“ geht es dort weiter", [len(r) for r in rufe] == [2], rufe)

print("2) Seite: Plan erstellen, dann Anwenden")
_run(["-overwrite_original", "-DateTimeOriginal=2020:05:03 10:00:00", bilder[2]]); _run(["-overwrite_original", "-DateTimeOriginal=2020:05:02 10:00:00", bilder[1]])
pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf), exist_ok=True)
f = tk.Toplevel(root); app = gui.App(f, pf); f.geometry("1300x900+0+0")
app.vars["BILD_ORDNER"].set(w); app.zeige_seite("bereinigen")
texte = []
def schild_text():
    s = app.ablauf_plan_schilder["struktur"]; t = []
    def g(x):
        try: t.append(str(x.cget("text")))
        except tk.TclError: pass
        for k in x.winfo_children(): g(k)
    g(s); return " ".join(t)
def warte(sek=60):
    ende, ruhig = time.time() + sek, 0
    while time.time() < ende and ruhig < 25:
        root.update(); texte.append(schild_text()); time.sleep(0.02); ruhig = 0 if app.lauf.laeuft() else ruhig + 1
warte(); app.ablauf_zeigen("struktur"); root.update()
DB._AUFNAHMEDATEN.clear(); rufe.clear(); texte.clear(); app.einsortieren_plan(); warte()
check("Plan erstellen liest alle", sum(len(r) for r in rufe) == 6 and "2 leere" in schild_text(), (rufe, schild_text()))
check("dabei nicht „vor dem Anwenden“", not any("vor dem Anwenden" in t for t in texte), set(texte))
rufe.clear(); texte.clear(); m.clear(); antwort[0] = False; app.einsortieren_ausfuehren(); texte.append(schild_text()); warte()   # gleich lesen: ein schneller PC ist sofort fertig
check("Anwenden liest nichts noch einmal, die Rückfrage kommt", rufe == [] and any(x[0] == "FRAGE" for x in m), (rufe, m))
check("solange steht da, was passiert, nie „Noch kein Plan“", any("vor dem Anwenden" in t for t in texte) and not any("Noch kein Plan" in t for t in texte), set(texte))
check("abgebrochen: Ordner noch da, der Plan gilt weiter", os.path.isdir(J(w, "leer1")) and "2 leere" in schild_text(), schild_text())
antwort[0] = True; app.einsortieren_ausfuehren(); warte()
check("bestätigt: leere Ordner weg, Fotos unverändert, nichts neu gelesen", not os.path.exists(J(w, "leer1")) and not os.path.exists(J(w, "leer2"))
      and all(os.path.isfile(p) for p in bilder) and rufe == [], rufe)
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
