# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 544 (Nutzer 30.12.2026: „Es sollte die gewählte Einstellung IMMER beibehalten werden“): Optionen von „Ordner bereinigen“.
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

import json
DB.PROTOKOLL_WURZEL = tempfile.mkdtemp()
b = tempfile.mkdtemp(); A, B, C = (J(b, "Archiv", *x) for x in (("Fotos", "Eigene"), ("Fotos",), ()))
os.makedirs(A); V = J(b, "Archiv", "Videos")
def stand(ordner, zeit, **o):
    DB.assistent_schreibe(ordner, dict(DB.assistent_lies(ordner), optionen=o)); os.utime(DB.assistent_datei(ordner), (zeit, zeit))
def neu():
    global f, app
    f = tk.Toplevel(root); app = gui.App(f, pf); app.vars["BILD_ORDNER"].set(A); app.zeige_seite("bereinigen"); root.update()
zu = lambda: f.withdraw()                                    # wie Neustart: eine zweite, frische Oberfläche
lies = lambda: app.ablauf_optionen_lesen()
pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf), exist_ok=True)
print("1) Übernahme der bisherigen Wahl je Ordner")
check("ohne alles: Vorgabe", DB.optionen_lies() == {})
eigen = {"nach_datum": True, "voranstellen": False, "tiefe": "tag", "videos": "eigener", "video_ziel": V, "leere": False}
stand(A, 1000, **eigen); stand(C, 2000, videos="eigener", video_ziel=""); stand(B, 3000, videos="monat", video_ziel="")
check("selbst gewählter Video-Ordner geht vor neuerer Vorgabe", DB.optionen_lies() == eigen, DB.optionen_lies())
open(J(DB.ablage(J(b, "x")), "Assistent.json"), "w").write("kaputt"); check("unlesbarer Stand stört nicht", DB.optionen_lies() == eigen)
neu(); check("Seite zeigt sie", lies() == eigen, lies())
print("2) gilt für jeden Bilderordner")
for o in (B, C, A, J(b, "gibtsnicht")):
    app.vars["BILD_ORDNER"].set(o); root.update()
    check(f"nach Wechsel zu {os.path.basename(o)} unverändert", lies() == eigen and app.video_ziel_wert() == V, lies())
app.vars["BILD_ORDNER"].set(B); root.update()
check("Video-Ordner aktiv angezeigt", str(app.video_ziel_knopf["state"]) == "normal" and app.video_ziel_hinweis.text == V)
print("3) sofort gemerkt, auch nach Neustart und „Neu beginnen“")
app.einsortier_tiefe.set("jahr"); app.nach_datum.set(False); root.update()
soll = dict(eigen, tiefe="jahr", nach_datum=False)
check("ohne „Weiter“ gespeichert", json.load(open(DB.optionen_datei(), encoding="utf-8")) == soll)
app.ablauf_neu(); root.update(); check("„Neu beginnen“ behält sie", lies() == soll, lies())
zu(); neu(); check("nach Neustart", lies() == soll, lies())
print("4) „im eigenen Video-Ordner“ ohne gewählten Ordner")
app.videos_einsortieren.set("monat"); app.video_ziel.set(""); app.vars["BILD_ORDNER"].set(B); root.update()
app.videos_einsortieren.set("eigener"); app._videos_gewaehlt()
app.vars["BILD_ORDNER"].set(A); root.update()
check("der gezeigte Ordner bleibt auch im Unterordner derselbe", app.video_ziel_wert() == V, app.video_ziel_wert())
app.vars["BILD_ORDNER"].set(C); root.update()
check("liegt er im Bilderordner: Meldung statt stiller Änderung", not app._video_ziel_ok(app.video_ziel_wert()) and m and app.video_ziel_wert() == V, m)
print("5) Videos nie unbemerkt verschieben")
o = J(b, "Lose"); os.makedirs(o)
for n in ("IMG_20200501_101010.jpg", "VID_20200502_101010.mp4", "VID_20200503_101010.mp4"): open(J(o, n), "wb").write(n.encode() * 50)
app.vars["BILD_ORDNER"].set(o); root.update(); fragen = []
DB.DATUM_LESER = lambda pf: {os.path.normcase(os.path.abspath(p)): {"datum": "2020:05:02 10:10:10", "serie": False, "live": False} for p in pf}
app._bereinigen_frage = lambda art, ordner, teile: fragen.append(teile)
def anwenden(wahl):
    fragen.clear(); app.videos_einsortieren.set(wahl); app.einsortieren_ausfuehren(); ende = time.time() + 30; ruhig = 0
    while time.time() < ende and ruhig < 25: root.update(); time.sleep(0.02); ruhig = 0 if app.lauf.laeuft() else ruhig + 1
    return [t for a, t in fragen[0] if a == "ansehen" and t], " ".join(str(t) for _, t in fragen[0])
gelb, _ = anwenden("monat")
check("„bei den Fotos“: gelber Hinweis mit Zahl und eigenem Video-Ordner", len(gelb) == 1 and "2 Videos" in gelb[0] and V in gelb[0], gelb)
gelb, alles = anwenden("eigener"); check("eigener Ordner: Ziel genannt, kein gelber Hinweis", not gelb and V in alles, (gelb, alles))
gelb, alles = anwenden("nicht"); check("„nicht anfassen“: keine Videos", not gelb and "Video" not in alles, alles)
check("nur gefragt - nichts verschoben", len(os.listdir(o)) >= 3 and os.path.isfile(J(o, "VID_20200502_101010.mp4")))
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
