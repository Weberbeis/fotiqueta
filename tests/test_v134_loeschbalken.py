# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 525 (Nutzer 28.12.2026: „Fortschrittsbalken beim Löschen vieler Duplikate fehlt“): grüner Balken und Restzeit
# neben „Anhalten“, nur während des Löschens; ein Klick in die Liste nimmt sie nicht weg.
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
import ft_sprache
for sp in ("de", "en", "es"):
    zeichen = ft_sprache.text("allgemein", "zahl_tausender", _sprache=sp)
    t = ft_sprache.text("nacharbeiten", "fenster", "alle_laeuft", _sprache=sp, anzahl=1045, gesamt="x")
    check(f"{sp}: ab 1.000 mit Tausenderzeichen", f"1{zeichen}045" in t, t)

try:
    import gc, importlib.util, tkinter as tk
    from tkinter import ttk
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
    m = []
    for n in ("showinfo", "showwarning", "showerror"):
        setattr(gui.messagebox, n, lambda *a, _n=n, **k: m.append((_n, a[1])))
    gui.messagebox.askyesno = lambda *a, **k: True
    DBM.in_papierkorb = lambda p: (time.sleep(0.15), os.remove(p))
    w = J(basis, "Bilder")
    for i in range(24):
        datei(J(w, "2020", f"V_{i:02}.mp4"), bytes([65 + i]) * (900 + i))
        datei(J(w, "2020", "Videos", f"V_{i:02}.mp4"), bytes([65 + i]) * (900 + i))
    with contextlib.redirect_stdout(io.StringIO()):
        NM.suche_duplikate(w, ueber_ordner=True)
    pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.vars["BILD_ORDNER"].set(w)
    nf = app.nacharbeiten_oeffnen(); nf.fenster.update()
    nf.RESTZEIT_AB = 0
    balken = lambda: [x for x in nf.aktionen.winfo_children() if isinstance(x, ttk.Progressbar)]
    texte = lambda: [x.cget("text") for x in nf.aktionen.winfo_children() if hasattr(x, "befehl")]
    check("vorher kein Balken", not balken())

    alle = [e for e in nf.eintraege if e["art"] == "duplikat"]
    nf.alle_in_papierkorb(alle[:12]); nf.fenster.update()
    b = balken()
    check("beim Löschen: Balken neben „Anhalten“", len(b) == 1 and bool(b[0].winfo_manager()) and texte() == ["Anhalten"], texte())
    check("grün wie im Hauptfenster, bis zur Zahl der Dateien", str(b[0].cget("style")) == "Fort.Horizontal.TProgressbar"
          and float(b[0].cget("maximum")) == 12)
    werte, reste = [], set()
    ende, geklickt = time.time() + 30, False
    while nf._loescht and time.time() < ende:
        nf.fenster.update(); time.sleep(0.03)
        if nf._loescht and nf.loesch_balken.winfo_exists():
            werte.append(float(nf.loesch_balken.cget("value"))); reste.add(nf.loesch_rest.cget("text"))
            if len(werte) > 15 and not geklickt:             # andere Zeile anklicken: Knopf und Balken bleiben
                geklickt = True
                nf.baum.selection_set(next(i for i, k in nf.knoten.items() if k[1])); nf.fenster.update()
                check("Klick in die Liste: „Anhalten“ und Balken bleiben", texte() == ["Anhalten"] and len(balken()) == 1, texte())
    check("Wert steigt und fällt nie", werte == sorted(werte) and werte[-1] > werte[0] and len(set(werte)) >= 4, sorted(set(werte)))
    check("Restzeit daneben", "gleich fertig" in reste, reste)
    check("Kopfzeile zählt mit gleichen Zahlen", geklickt and werte[-1] <= 12)
    check("danach weg, alle 12 gelöscht", not balken() and "Anhalten" not in texte() and sum(os.path.isfile(e["pfad"]) for e in alle) == 12)

    m.clear()
    rest = [e for e in nf.eintraege if e["art"] == "duplikat"]
    nf.alle_in_papierkorb(rest)
    ende = time.time() + 30
    while nf.loesch_balken.cget("value") in (0, 0.0, "0") and time.time() < ende:
        nf.fenster.update(); time.sleep(0.03)
    next(x for x in nf.aktionen.winfo_children() if hasattr(x, "befehl")).invoke()
    while nf._loescht and time.time() < ende:
        nf.fenster.update(); time.sleep(0.03)
    check("nach „Anhalten“: Balken weg, Rest noch da", not balken() and 0 < sum(os.path.isfile(e["pfad"]) for e in rest) < 12
          and m and m[-1][0] == "showwarning", m)
    nf.schliessen()
shutil.rmtree(basis, ignore_errors=True)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
