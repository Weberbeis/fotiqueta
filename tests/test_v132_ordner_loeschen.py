# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 522 (Nutzer 28.12.2026: „mir fehlt noch ‚gesamten Ordner löschen‘“): in „Nacharbeiten“ einen Ordner löschen, in
# dem ALLES doppelt ist - liegt noch etwas anderes darin, bleibt er. Originale bleiben immer.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, time, shutil, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db
import ft_nacharbeiten as N

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

J = os.path.join
def datei(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

basis = tempfile.mkdtemp()
print("1) Was liegt sonst noch im Ordner?")
o = J(basis, "L", "Videos")
for n in ("a.mp4", J("tief", "b.mp4"), "Thumbs.db"):
    datei(J(o, n), b"x")
ein = [{"pfad": J(o, "a.mp4")}, {"pfad": J(o, "tief", "b.mp4")}]
check("nur Duplikate und Thumbs.db: nichts anderes", N.ordner_andere_dateien(o, ein) == [], N.ordner_andere_dateien(o, ein))
check("nicht gemeldete Datei im Unterordner zählt", N.ordner_andere_dateien(o, ein[:1]) == [J("tief", "b.mp4")])
datei(J(o, "Notiz.txt"), b"n"); datei(J(o, "desktop.ini"), b"n")
check("auch Dateien, die kein Foto/Video sind", N.ordner_andere_dateien(o, ein) == ["desktop.ini", "Notiz.txt"],
      N.ordner_andere_dateien(o, ein))
check("Ordner mit Inhalt wird nie entfernt", not N.ordner_entfernen(J(basis, "L"), o) and os.path.isfile(J(o, "a.mp4")))
for n in ("a.mp4", J("tief", "b.mp4"), "Notiz.txt", "desktop.ini"):
    os.remove(J(o, n))
check("leer (samt Unterordner und Thumbs.db): weg", N.ordner_entfernen(J(basis, "L"), o) and not os.path.exists(o))
check("der Bilderordner selbst bleibt", not N.ordner_entfernen(J(basis, "L"), J(basis, "L")) and os.path.isdir(J(basis, "L")))

print("2) Fenster")
try:
    import gc, importlib.util, tkinter as tk
    gc.disable()                                              # Schritt 425
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    root = None
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
if root is not None:
    os.environ["APPDATA"] = tempfile.mkdtemp()
    spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
    ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
    gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.lade_modelle = lambda url: []
    NM, DBM = sys.modules["ft_nacharbeiten"], sys.modules["dateinamen_bereinigen"]
    DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()
    m, antwort, papierkorb = [], [True], []
    gui.messagebox.showinfo = lambda *a, **k: m.append(("INFO", a[1]))
    gui.messagebox.showwarning = lambda *a, **k: m.append(("WARN", a[1]))
    gui.messagebox.showerror = lambda *a, **k: m.append(("FEHLER", a[1]))
    gui.messagebox.askyesno = lambda *a, **k: (m.append(("FRAGE", a[1])), antwort[0])[1]
    DBM.in_papierkorb = lambda p: (papierkorb.append(p), os.remove(p))
    w = J(basis, "Bilder")
    for monat, bytes_ in (("01", b"A"), ("02", b"B"), ("03", b"C")):
        for i in range(2):
            datei(J(w, monat, f"V_{i}.mp4"), bytes_ * (900 + i))
            datei(J(w, monat, "Videos", f"V_{i}.mp4"), bytes_ * (900 + i))
    datei(J(w, "01", "f.jpg"), b"F" * 700); datei(J(w, "01", "Videos", "f.jpg"), b"F" * 700)
    datei(J(w, "02", "Videos", "nur_hier.mp4"), b"Z" * 333)
    with contextlib.redirect_stdout(io.StringIO()):
        NM.suche_duplikate(w, ueber_ordner=True)
    pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.vars["BILD_ORDNER"].set(w)
    nf = app.nacharbeiten_oeffnen(); nf.fenster.update()
    def warte():
        ende = time.time() + 30
        while getattr(nf, "_loescht", False) and time.time() < ende:
            nf.fenster.update(); time.sleep(0.05)
        nf.fenster.update()
    def loesche(monat):
        m.clear(); papierkorb.clear()
        i = next(i for i, k in nf.knoten.items() if k[1] and os.path.normcase(k[1]) == os.path.normcase(J(w, monat, "Videos"))
                 and k[0] == "duplikat_video")
        next(p for p in nf.menue_punkte(i) if p and p[0] == "Ordner löschen …")[1]()
        warte()

    antwort[0] = False
    loesche("01")
    check("Abbrechen: nichts passiert", not papierkorb and os.path.isdir(J(w, "01", "Videos")) and len(m) == 1, m)
    antwort[0] = True
    loesche("01")
    check("Rückfrage nennt Ordner und Zahl (Videos UND Foto)", "Diesen Ordner löschen?" in m[0][1]
          and J("01", "Videos") in m[0][1] and "Alle 3 Dateien" in m[0][1], m[:1])
    check("Dateien im Papierkorb, Ordner weg", len(papierkorb) == 3 and not os.path.exists(J(w, "01", "Videos")), papierkorb)
    check("Originale bleiben", all(os.path.isfile(J(w, "01", n)) for n in ("V_0.mp4", "V_1.mp4", "f.jpg")))
    check("Meldung blau: Ordner ist gelöscht", m[-1][0] == "INFO" and "Der Ordner ist gelöscht." in m[-1][1], m[-1])

    antwort[0] = False
    loesche("02")
    check("andere Datei darin: gesagt und genannt", "enthält noch 1 andere Datei" in m[0][1] and "nur_hier.mp4" in m[0][1], m)
    check("… nichts gelöscht", not papierkorb)
    antwort[0] = True
    loesche("02")
    check("„Nur die Duplikate“: Ordner und einmalige Datei bleiben", len(papierkorb) == 2
          and os.path.isfile(J(w, "02", "Videos", "nur_hier.mp4")), papierkorb)

    datei(J(w, "03", "V_1.mp4"), b"geaendert")                  # Original inzwischen anders -> die Kopie ist einmalig
    loesche("03")
    check("Original geändert: Kopie und Ordner bleiben, Fehler gemeldet", m[-1][0] == "FEHLER"
          and os.path.isfile(J(w, "03", "Videos", "V_1.mp4")), m)
    nf.schliessen()

    w2 = J(basis, "Zwei")
    datei(J(w2, "x.mp4"), b"Q" * 400); datei(J(w2, "Kopie von x.mp4"), b"Q" * 400)
    with contextlib.redirect_stdout(io.StringIO()):
        NM.suche_duplikate(w2, ueber_ordner=True)
    app.vars["BILD_ORDNER"].set(w2)
    nf = app.nacharbeiten_oeffnen(); nf.fenster.update()
    i = next(i for i, k in nf.knoten.items() if k[1])
    check("für den Bilderordner selbst kein „Ordner löschen“", "Ordner löschen …" not in [p and p[0] for p in nf.menue_punkte(i)])
    nf.schliessen()
shutil.rmtree(basis, ignore_errors=True)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
