# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 531 (Nutzer 28.12.2026): „Alte Berichte aufräumen …“ bei jedem Schritt erreichbar, dazu „Alle Fotiqueta-Dateien
# löschen …“ - alles, was Fotiqueta im Bilderordner angelegt hat, und nichts anderes.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, json, time, tempfile

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import importlib.util
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
db = sys.modules["dateinamen_bereinigen"]

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

J = os.path.join
VON_UNS = ["_Tagging_Auswertung_2026-03-01_10-00-00.csv", "Tagging_Auswertung_2026-01-01_10-00-00.csv",
           "_Tagging_Vergleich_2026-03-02_10-00-00_test.csv", "_Tagging_Auswertung_2026-03-01_10-00-00.html",
           "_Modellvergleich_Uebersicht.csv", "_Modellvergleich_Uebersicht_2026-03-03_10-00-00.csv",
           "_Fotiqueta_Inhaltsverzeichnis.html", "Fotiqueta_Inhaltsverzeichnis.html", "Fotiqueta_Inhaltsverzeichnis.html.tmp", "Fotiqueta_KI_Tags.json", "_Fotiqueta_KI_Tags.json", "_Fotiqueta_KI_Tags.json.journal", "_Fotiqueta_KI_Tags_alt.json",
           "Fotiqueta_KI_Tags.json.journal", "Fotiqueta_KI_Tags.json.journal.defekt", "Foto_tagger_KI_Tags.json",
           "_Fotiqueta_Problemfotos.json", "_Fotiqueta_Ordner.json", "_Fotiqueta_Ordner.json.defekt1"]
FREMD = ["a.jpg", "a.jpg_original", "clip.mp4", "Reise.csv", "Tagging_Notizen.html", "Fotiqueta_Album.jpg", "Fotiqueta.txt",
         "index.html", "Fotiqueta_Beispielfotos.zip", "Fotiqueta_KI_Tags.json.jpg", "mein_Fotiqueta_KI_Tags.json"]
print("1) Welche Dateien")
for n in VON_UNS:
    if not db.fotiqueta_art(n): check("erkannt: " + n, False)
check("alle eigenen Dateien erkannt", all(map(db.fotiqueta_art, VON_UNS)))
check("nichts Fremdes erkannt, auch keine Originalfotos „…_original“", not any(map(db.fotiqueta_art, FREMD)),
      [n for n in FREMD if db.fotiqueta_art(n)])
import ft_einstellungen as E, ft_ordnerangaben as OA, ft_verzeichnis as V
check("feste Namen aus dem Programm passen zu den Mustern", all(map(db.fotiqueta_art, (E.KI_PROTOKOLL_DATEI, E.PROBLEMFOTOS_DATEI,
      E.VERGLEICH_DATEI, E.VERGLEICH_DATEI_ALT, OA.ORDNER_ANGABEN_DATEI, V.VERZEICHNIS_DATEI))))
w = J(tempfile.mkdtemp(), "Bilder"); u, sich = J(w, "Urlaub"), J(w, "Sicherung")
for o in (u, sich): os.makedirs(o)
for o in (w, u):
    for n in VON_UNS + FREMD: open(J(o, n), "w").write("x")
open(J(sich, "Fotiqueta_KI_Tags.json"), "w").write("x")
check("mit Unterordnern, ohne den Sicherungsordner", len(db.fotiqueta_dateien(w, [sich])) == 2 * len(VON_UNS))

print("2) Seite „Ordner bereinigen“")
try:
    import gc, tkinter as tk
    gc.disable()
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    print(f"Ohne Fenster: nur Teil 1 ({ex})\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)
os.environ["APPDATA"] = tempfile.mkdtemp()
gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
DB = sys.modules["dateinamen_bereinigen"]; DB.PROTOKOLL_WURZEL = tempfile.mkdtemp()
DB.in_papierkorb = os.remove
m, antwort = [], [False]
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, _n=n, **k: m.append((_n, a[1])))
gui.messagebox.askyesno = lambda *a, **k: (m.append(("FRAGE", a[1])), antwort[0])[1]
pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
f = tk.Toplevel(root); app = gui.App(f, pf); f.geometry("1300x900+0+0")
app.vars["BILD_ORDNER"].set(w); app.vars["SICHERUNG_ORDNER"].set(sich)
def warte(sek=20):
    ende = time.time() + sek
    for _ in range(5): root.update(); time.sleep(0.02)
    while time.time() < ende and app.lauf.laeuft(): root.update(); time.sleep(0.02)
    for _ in range(25): root.update(); time.sleep(0.02)
app.zeige_seite("bereinigen"); warte()
sichtbar = []
for s in DB.ASSISTENT_SCHRITTE:
    app._ablauf_klick(s); root.update()
    sichtbar.append(bool(app.fotiqueta_dateien_knopf.winfo_ismapped()) and bool(app.berichte_knoepfe[0].winfo_ismapped()))
check("beide Knöpfe bei jedem Schritt zu sehen", all(sichtbar), sichtbar)
alle = lambda: sorted(J(o, d) for o, _, ds in os.walk(w) for d in ds)
vorher = alle()
app.fotiqueta_dateien_loeschen(); warte()
t = m[-1][1] if m else ""
check("Rückfrage nennt Zahl, Arten und Folgen", "38 Fotiqueta-Dateien" in t and "KI-Protokoll" in t and "Ordner-Angaben" in t
      and "Fotos und Videos bleiben" in t and "Sicherungen" in t, t)
check("Abbrechen: alles noch da", alle() == vorher)
antwort[0] = True; app.fotiqueta_dateien_loeschen(); warte()
check("danach sind nur die Dateien des Nutzers und die Sicherung da", alle() == sorted([J(o, n) for o in (w, u) for n in FREMD]
      + [J(sich, "Fotiqueta_KI_Tags.json")]), alle())
m.clear(); app.fotiqueta_dateien_loeschen(); warte()
check("nichts mehr da: Meldung statt Rückfrage", m and m[-1][0] == "showinfo", m)
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
