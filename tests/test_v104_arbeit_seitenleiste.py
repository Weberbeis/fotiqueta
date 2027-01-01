# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 442 (Nutzer 17.12.2026: „Während die Daten … geschrieben werden, sollte da kein grüner Haken angezeigt werden“):
# blaues „…“ in der Seitenleiste, wo gerade gearbeitet wird; danach wieder der Stand.
import os, sys, gc, json, time, tempfile, importlib.util
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
gc.disable()
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


import Fotiqueta_kern
M = sys.modules
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as ex:
    print(f"ÜBERSPRUNGEN: ohne Fenster ({ex})")
    sys.exit(0)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, **k: None)
M["gui_system"].finde_exiftool = lambda *a, **k: ("exiftool", "13.66")
tmp = tempfile.mkdtemp()
b = os.path.join(tmp, "Bilder"); os.makedirs(b)
with open(os.path.join(tmp, "gui.json"), "w", encoding="utf-8") as f:
    json.dump({"BILD_ORDNER": b}, f)
w = tk.Toplevel(root); w.withdraw()
app = gui.App(w, os.path.join(tmp, "gui.json"))
S = M["gui_stil"]


def warte(bed, sek=15):
    ende = time.time() + sek
    while time.time() < ende:
        root.update(); time.sleep(0.02)
        if bed():
            return True
    return False


def schild(schl):
    l = app.nav_zahl[schl]
    return l.cget("text") if l.winfo_manager() else ""


fertig = []


def arbeit():
    while not fertig:
        time.sleep(0.01)


warte(lambda: not getattr(app, "_wf_laeuft", False), 5)
app.workflow_stand_pruefen = lambda *a: None             # Stand hier von Hand setzen
app.vars["SICHERUNG_ORDNER"].set(tempfile.mkdtemp())     # Schritt 538: sonst zählt der echte Sicherungsordner mit (Windows-Lauf)
app.alben_liste_zeigen = lambda *a, **k: None            # Schritt 491: späte Alben-Liste setzt sonst „alben“ (Windows-Lauf)
for ausgabe, seite, eintrag in (("gesichter", "gesichter", "gesichter"), ("tiere", "haustiere", "haustiere"),
                                ("pruefen", "pruefen", "pruefen"), ("werkzeuge", "sicherungen", "sicherungen"),
                                ("werkzeuge", "taggen", "taggen")):
    app.zeige_seite(seite); root.update()
    app.setze_nav_zahl("alben", 7)
    app.setze_nav_zahl(eintrag, 0, erledigt=True)
    fertig.clear()
    app._starte_aufgabe(arbeit, "Test", ausgabe=ausgabe); root.update()
    waehrend = (schild(eintrag), str(app.nav_zahl[eintrag].cget("fg")), bool(app.nav_zahl[eintrag].hinweis.text), schild("alben"))
    app.setze_nav_zahl(eintrag, 12)                      # neuer Stand während der Arbeit: gemerkt, noch nicht gezeigt
    bleibt = schild(eintrag)
    fertig.append(1); sys.stdout = sys.__stdout__
    warte(lambda: app.nav_arbeit is None)
    sys.stdout = sys.__stdout__
    check(f"{eintrag}: blaues „…“ während der Arbeit, andere Einträge unverändert", waehrend == ("…", S.AKZENT, True, "7"), waehrend)
    check(f"{eintrag}: danach der neueste Stand", bleibt == "…" and app.nav_stand[eintrag] is not None
          and schild(eintrag) != "…" and not app.nav_zahl[eintrag].hinweis.text, (bleibt, schild(eintrag)))
app.zeige_seite("sicherungen"); root.update(); fertig.clear()
app._starte_aufgabe(arbeit, "Test"); app.zeige_seite("taggen"); root.update()
erg = app.nav_arbeit
fertig.append(1); warte(lambda: app.nav_arbeit is None); sys.stdout = sys.__stdout__
check("Seite wechselt gleich nach dem Start (In die Fotos schreiben …): „…“ bei der neuen Seite", erg == "taggen", erg)
print("Schritt 444: Statuswerte beim Schreiben ohne KI wie beim Taggen")
A = M["ft_ausgabe"]
app.status_werte["gesamt"].configure(text="–")
rand = lambda: str(app.kpi_kacheln["rest"][0].cget("highlightbackground"))
fertig.clear()


def schreiben():
    for nr in (1, 2, 3):
        A.zeile(f"[{nr}/1.349] x", art="bild", nr=nr, gesamt=1349)
    arbeit()


app._starte_aufgabe(schreiben, "Test")
warte(lambda: app.status_werte["noch"].cget("text") == "1.346")
waehrend = (app.status_werte["gesamt"].cget("text"), rand())
fertig.append(1); warte(lambda: app.nav_arbeit is None); sys.stdout = sys.__stdout__
check("„Bilder gesamt“ und blaue Kästchen", waehrend == ("1.349", S.KPI_LAUF_RAND), waehrend)
check("danach ruhig und wieder der vorige Stand", (app.status_werte["gesamt"].cget("text"), rand()) == ("–", S.RAND),
      (app.status_werte["gesamt"].cget("text"), rand()))
w.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
