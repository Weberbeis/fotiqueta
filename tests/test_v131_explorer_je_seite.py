# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 520 (Nutzer 28.12.2026: „ich kann das Duplikat im Explorer nicht finden“): in „Nacharbeiten“ steht unter jeder
# Vorschau der Ordner (abweichender Teil hervorgehoben) mit eigenem Explorer-Knopf, ebenso beim Klick auf einen ganzen
# Ordner („Dieser Ordner“ / „Originale“); Rechtsklick-Menü für Dateien und Ordner.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, json, shutil, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db
import ft_nacharbeiten as N

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

J, S = os.path.join, os.sep
def datei(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

print("1) Pfade als Baum, vergleichen und kürzen")
a, b = J("Videos", "2016 Berge", "Videos"), J("Videos", "2016 Berge")
check("Duplikat eine Ebene tiefer", N.pfad_baum(a, b) == [(0, "Videos", False), (1, "2016 Berge", False), (2, "Videos", True)], N.pfad_baum(a, b))
check("Original: nichts abweichend", N.pfad_baum(b, a) == [(0, "Videos", False), (1, "2016 Berge", False)], N.pfad_baum(b, a))
check("Unterschied in der Mitte", [x[2] for x in N.pfad_baum(J("A", "x", "C"), J("A", "y", "C"))] == [False, True, False])
tief = N.pfad_baum(J("Videos", "Reise", "Videos", "Filme", "2014"), J("Videos", "Reise", "Filme", "2014"))
check("zusätzlicher Ordner in der Mitte: nur er hervorgehoben (Schritt 537)", [x[1] for x in tief if x[2]] == ["Videos"] and tief[2][2]
      and len(tief) == 5 and not any(x[2] for x in N.pfad_baum(J("Videos", "Reise", "Filme", "2014"), J("Videos", "Reise", "Videos", "Filme", "2014"))), tief)
check("ganz verschieden", N.pfad_baum("Alt", "Neu") == [(0, "Alt", True)])
check("ähnlicher Name ist kein gemeinsamer Ordner", N.pfad_baum(J("A", "Foto2"), J("A", "Foto"))[1] == (1, "Foto2", True))
check("gleicher Ordner / kein Gegenstück", not any(x[2] for x in N.pfad_baum(a, a) + N.pfad_baum(a, "")))
lang, kurz = J("A", "B", "C", "D", "E", "F"), J("A", "B", "C", "D", "E")
z1, z2 = N.pfad_baum(lang, kurz, 4), N.pfad_baum(kurz, lang, 4)
check("tief: höchstens so viele Zeilen wie verlangt, oben „…“", [x[1] for x in z1] == ["…", "D", "E", "F"] and z1[-1][2], z1)
check("… gleiche Ebenen nebeneinander", [x[1] for x in z2] == ["…", "D", "E"], z2)
g = N.name_kuerzen("x" * 100, lambda t: len(t) <= 20)
check("langer Name wird gekürzt", len(g) == 20 and g.endswith("…"), g)
check("nichts passt: kein Hängen", N.name_kuerzen(a, lambda t: False) and N.name_kuerzen("Kurz", lambda t: True) == "Kurz")

print("2) Ordner der Originale")
def e(o, art="duplikat"): return {"art": art, "original": o}
z = N.originale_ordner([e(J("a", "1.jpg")), e(J("b", "1.jpg")), e(J("b", "2.jpg")), e(J("b", "2.jpg")),
                        e(J("c", "9.jpg"), "abweichend"), e(None)])
check("nach Zahl sortiert, Original nur einmal, nur Duplikate", z == [("b", 2), ("a", 1)], z)
check("ohne Duplikate leer", N.originale_ordner([{"art": "serie"}]) == [])

print("3) Texte")
for sp in ("de", "en", "es"):
    d = json.load(open(J(paket, "sprachen", sp, "nacharbeiten.json"), encoding="utf-8"))["fenster"]
    fehlt = [k for k in ("original_im_explorer", "originale_oeffnen", "dieser_ordner", "originale", "doppelte_fotos",
                         "doppelte_videos", "originale_zahl", "in_ordnern", "originale_liegen", "weitere_ordner",
                         "fotos_hier", "videos_hier", "dateien_hier", "ordner_weg") if k not in d]
    check(f"{sp}: alle Texte da", not fehlt, fehlt)

print("4) Fenster")
try:
    import gc, importlib.util, tkinter as tk
    gc.disable()                                              # Schritt 425
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    root = None
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
if root is not None:
    basis = tempfile.mkdtemp()
    os.environ["APPDATA"] = tempfile.mkdtemp()
    spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
    ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
    gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.lade_modelle = lambda url: []
    NM, DBM = sys.modules["ft_nacharbeiten"], sys.modules["dateinamen_bereinigen"]
    DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()
    meldungen, gezeigt, geoeffnet = [], [], []
    gui.messagebox.showwarning = lambda *a, **k: meldungen.append(a[1])
    sys.modules["gui_problemfotos"].im_explorer_zeigen = lambda p: gezeigt.append([os.path.normpath(x) for x in p])
    sys.modules["gui_system"].oeffne = lambda p: geoeffnet.append(os.path.normpath(p))
    w = J(basis, "Bilder")
    for nr, name in enumerate(("2016 Berge", "2020 Garten")):
        for i in range(3):
            for unter in ("", "Videos"):
                datei(J(w, "Videos", name, unter, f"C_{i}.mp4"), bytes([65 + i + 5 * nr]) * (900 + i))
    datei(J(w, "Fotos", "a.jpg"), b"F" * 700)
    datei(J(w, "Fotos", "Kopie", "a.jpg"), b"F" * 700)
    with contextlib.redirect_stdout(io.StringIO()):
        NM.suche_duplikate(w, ueber_ordner=True)
    pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.vars["BILD_ORDNER"].set(w)
    nf = app.nacharbeiten_oeffnen(); nf.fenster.update()
    sichtbar = lambda x: bool(x.winfo_manager())
    check("Start: keine Pfade und Knöpfe", not any(sichtbar(k) for k in nf.pfad_knopf + nf.pfad_zeile))

    berge = J(w, "Videos", "2016 Berge")
    zeile = next(i for i, x in nf.nach_id.items() if x["pfad"].startswith(J(berge, "Videos")))
    e0 = nf.nach_id[zeile]
    nf.baum.selection_set(zeile); nf.fenster.update()
    ebenen = lambda i: [t.cget("text") for t in nf.pfad_teile[i] if t.zeile.winfo_manager()]
    fett = lambda i: [t.cget("text") for t in nf.pfad_teile[i] if t.zeile.winfo_manager() and "bold" in str(t.cget("font"))]
    check("Datei: Ordner als Baum links, „Videos“ hervorgehoben", ebenen(0) == ["Videos", "2016 Berge", "Videos"]
          and fett(0) == ["Videos"], (ebenen(0), fett(0)))
    check("Original: Baum ohne Hervorhebung", ebenen(1) == ["Videos", "2016 Berge"] and not fett(1), (ebenen(1), fett(1)))
    check("… ohne Hintergrund, je Ebene Ordnersymbol, dunkle Schrift, eingerückt (Schritt 536)",
          str(nf.pfad_zeile[0].cget("bg")) == str(nf.pfad_zeile[0].master.cget("bg"))
          and nf.pfad_teile[0][0].cget("fg") == sys.modules["gui_stil"].TEXT
          and all(t.zeile.symbol.winfo_manager() and t.zeile.symbol.cget("image") for t in nf.pfad_teile[0][:3])
          and nf.pfad_teile[0][0].winfo_rootx() < nf.pfad_teile[0][1].winfo_rootx() < nf.pfad_teile[0][2].winfo_rootx())
    hoch = nf._rechts.winfo_height
    nf._rechts.winfo_height = lambda: 440; klein = nf._mass()
    nf._rechts.winfo_height = lambda: 5000; gross = nf._mass(); nf._rechts.winfo_height = hoch
    check("niedriges Fenster: kleinere Vorschau, sonst volle Höhe", klein[1] < gross[1] and klein[0] == gross[0], (klein, gross))
    check("voller Pfad als Hinweis", nf.pfad_hinweis[0][0].text == J(berge, "Videos"), nf.pfad_hinweis[0][0].text)
    nf.pfad_knopf[0].invoke(); nf.pfad_knopf[1].invoke()
    check("Knopf links zeigt das Duplikat, rechts das Original", gezeigt == [[e0["pfad"]], [e0["original"]]], gezeigt)
    texte = [p and p[0] for p in nf.menue_punkte(zeile)]
    check("Rechtsklick Datei", texte == ["Öffnen", None, "Im Explorer zeigen", "Original im Explorer zeigen", None,
                                          "Als geprüft abhaken", "In den Papierkorb",
                                          "Duplikat behalten, Original löschen …", None, "Hilfe"], texte)
    gezeigt.clear()
    nf.menue_punkte(zeile)[2][1](); nf.menue_punkte(zeile)[3][1](); nf.menue_punkte(zeile)[0][1]()
    check("… Explorer mit Datei bzw. Original, Öffnen", gezeigt == [[e0["pfad"]], [e0["original"]]]
          and geoeffnet == [e0["pfad"]], (gezeigt, geoeffnet))

    ordner_id = nf.baum.parent(zeile)
    nf.baum.selection_set(ordner_id); nf.fenster.update()
    check("Ordner: „Dieser Ordner“ und „Originale“", [t.cget("text") for t in nf.titel] == ["Dieser Ordner", "Originale"])
    check("… mit Anzahl", [u.cget("text") for u in nf.unter] == ["3 doppelte Videos", "3 Originale"],
          [u.cget("text") for u in nf.unter])
    check("… Doppelklick auf das Symbol öffnet nichts", nf.seiten == [None, None])
    geoeffnet.clear(); nf.pfad_knopf[0].invoke(); nf.pfad_knopf[1].invoke()
    check("… Knöpfe öffnen beide Ordner", geoeffnet == [J(berge, "Videos"), berge], geoeffnet)
    texte = [p and p[0] for p in nf.menue_punkte(ordner_id)]
    check("Rechtsklick Ordner", texte == ["Ordner im Explorer öffnen", "Ordner der Originale öffnen", None,
                                           "Alle 3 Duplikate in den Papierkorb …",
                                           "3 Duplikate behalten, Originale löschen …", "Ordner löschen …", None, "Hilfe"], texte)

    ober = nf.baum.parent(ordner_id)
    nf.baum.selection_set(ober); nf.fenster.update()
    check("Oberordner: Originale in 2 Ordnern, rechts kein Knopf", nf.unter[1].cget("text") == "6 Originale\nin 2 Ordnern"
          and sichtbar(nf.pfad_knopf[0]) and not sichtbar(nf.pfad_knopf[1]), nf.unter[1].cget("text"))
    inhalt = nf.details.get("1.0", "end")
    check("… beide Ordner als Liste", "2016 Berge   (3)" in inhalt and "2020 Garten   (3)" in inhalt, inhalt)
    check("… anklickbar", all(nf.details.tag_bind(f"ordner_{n}", "<Button-1>", None) for n in range(2)))
    texte = [p and p[0] for p in nf.menue_punkte(ober)]
    check("… im Menü kein „Ordner der Originale“", "Ordner der Originale öffnen" not in texte, texte)
    gruppe = nf.baum.parent(ober)
    nf.baum.selection_set(gruppe); nf.fenster.update()
    check("Gruppe: keine Ordnerseiten", not any(sichtbar(k) for k in nf.pfad_knopf))
    check("Rechtsklick Gruppe: Papierkorb und Hilfe", [p and p[0] for p in nf.menue_punkte(gruppe)]
          == ["Alle 6 Duplikate in den Papierkorb …", None, "Hilfe"], nf.menue_punkte(gruppe))

    nf.baum.selection_set(zeile); nf.fenster.update()
    check("zurück zur Datei: Reihenfolge und Text wie vorher", nf.unter[0].grid_info()["row"] == 3
          and nf.pfad_zeile[0].grid_info()["row"] == 5 and nf.pfad_knopf[0].cget("text") == "Im Explorer zeigen")
    geoeffnet.clear(); nf.ordner_oeffnen(J(w, "gibt es nicht"))
    check("Ordner weg: gelber Hinweis statt Fehler", len(meldungen) == 1 and not geoeffnet, meldungen)
    nf._loescht = True
    ereignis = type("E", (), {"y": 5, "x_root": 0, "y_root": 0})()
    nf.rechtsklick(ereignis)
    check("während des Löschens kein Menü", getattr(nf, "_menue", None) is None)
    nf._loescht = False
    nf.schliessen()
    shutil.rmtree(basis, ignore_errors=True)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
