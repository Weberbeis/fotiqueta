# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 523 (Nutzer 28.12.2026): „Nacharbeiten“ - Hilfe im Rechtsklick-Menü, Begründung, warum das Original bleibt,
# Originale in der Rückfrage getrennt genannt, leer gewordene Ordner weg; „Ordner prüfen“ zeigt Duplikate auch in
# Ordnern nur mit Videos.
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
print("1) Welche Datei bleibt - und warum")
v = J("Videos", "2020", "01")
for name, kopie, original, soll in (
        ("Ordner weniger tief", J(v, "Videos", "a.mp4"), J(v, "a.mp4"), "ordner"),
        ("ohne Zusatz", J(v, "a_1.jpg"), J(v, "Videos", "a.jpg"), "zusatz"),
        ("kürzerer Name", J(v, "Urlaub.jpg"), J(v, "x", "Url.jpg"), "name"),
        ("Alphabet", J("B", "a.jpg"), J("A", "a.jpg"), "alphabet"),
        ("passt nicht zur Regel", J(v, "a.jpg"), J(v, "a_1.jpg"), None),
        ("dieselbe Datei", J(v, "a.jpg"), J(v, "a.jpg"), None)):
    check(name, N.bleibt_weil(kopie, original) == soll, N.bleibt_weil(kopie, original))
    check(f"… gleich entschieden wie bei der Suche ({name})", soll is None
          or sorted([kopie, original], key=N._behalten_reihenfolge)[0] == original)
def e(k, o, h="pruefen"): return {"pfad": k, "original": o, "herkunft": h, "art": "duplikat"}
tief, zusatz = e(J(v, "Videos", "a.mp4"), J(v, "a.mp4")), e(J(v, "b_1.jpg"), J(v, "b.jpg"))
check("alle mit derselben Regel", N.gemeinsamer_grund([tief, tief]) == "ordner")
check("verschiedene Regeln: keine Aussage", N.gemeinsamer_grund([tief, zusatz]) is None)
check("aus „Ordnerstruktur bauen“: keine Aussage", N.gemeinsamer_grund([dict(tief, herkunft="")]) is None)

print("2) Leer gewordene Ordner")
w = J(basis, "L")
for p in (J("A", "Videos", "x.mp4"), J("A", "x.mp4"), J("B", "tief", "y.mp4"), J("C", "z.mp4"), J("C", "Notiz.txt")):
    datei(J(w, p), b"1")
os.makedirs(J(w, "Schon_leer"))
weg = [J(w, "A", "Videos", "x.mp4"), J(w, "B", "tief", "y.mp4"), J(w, "C", "z.mp4")]
for p in weg:
    os.remove(p)
geloescht = N.leere_ordner_entfernen(w, weg)
check("geleerte Ordner weg, auch der Elternordner", len(geloescht) == 3 and not os.path.exists(J(w, "B")), geloescht)
check("Ordner mit Inhalt bleiben", os.path.isfile(J(w, "A", "x.mp4")) and os.path.isfile(J(w, "C", "Notiz.txt")))
check("schon vorher leere Ordner bleiben", os.path.isdir(J(w, "Schon_leer")))
datei(J(basis, "M", "a.mp4"), b"1"); os.remove(J(basis, "M", "a.mp4"))
check("der Bilderordner selbst bleibt", N.leere_ordner_entfernen(J(basis, "M"), [J(basis, "M", "a.mp4")]) == []
      and os.path.isdir(J(basis, "M")))
check("nichts gelöscht: nichts zu tun", N.leere_ordner_entfernen(w, []) == [])

print("3) Fenster")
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
    NM, DBM, P = (sys.modules[n] for n in ("ft_nacharbeiten", "dateinamen_bereinigen", "ft_pruefung"))
    DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()
    m, antwort, hilfe = [], [False], []
    gui.messagebox.showinfo = lambda *a, **k: m.append(("INFO", a[1]))
    gui.messagebox.showwarning = lambda *a, **k: m.append(("WARN", a[1]))
    gui.messagebox.showerror = lambda *a, **k: m.append(("FEHLER", a[1]))
    gui.messagebox.askyesno = lambda *a, **k: (m.append(("FRAGE", a[1])), antwort[0])[1]
    sys.modules["gui_system"].oeffne_hilfe = lambda teil: hilfe.append(teil)
    DBM.in_papierkorb = os.remove
    w = J(basis, "Bilder")
    for monat, b in (("01", b"A"), ("02", b"B")):
        for i in range(2):
            datei(J(w, "2020", monat, f"V_{i}.mp4"), b * (900 + i))
            datei(J(w, "2020", monat, "Videos", f"V_{i}.mp4"), b * (900 + i))
    datei(J(w, "2020", "nur_hier.mp4"), b"Z" * 333)
    with contextlib.redirect_stdout(io.StringIO()):
        NM.suche_duplikate(w, ueber_ordner=True)
    pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.vars["BILD_ORDNER"].set(w)
    nf = app.nacharbeiten_oeffnen(); nf.fenster.update()
    zeile = next(iter(nf.nach_id))
    nf.baum.selection_set(zeile); nf.fenster.update()
    text = nf.details.get("1.0", "end")
    check("Datei: Grund steht dabei", "Warum bleibt das Original?" in text and "weniger tiefen Ordner" in text, text)
    jahr = next(i for i, k in nf.knoten.items() if k[1] and k[1].endswith("2020"))
    nf.baum.selection_set(jahr); nf.fenster.update()
    text = nf.details.get("1.0", "end")
    check("Ordner: Grund für alle", "Warum bleiben die Originale?" in text and "weniger tiefen Ordnern" in text, text)

    for i, was in ((zeile, "Datei"), (jahr, "Ordner")):
        nf.baum.selection_set(i); nf.fenster.update()
        punkte = nf.menue_punkte(i)
        m.clear(); punkte[-1][1]()
        check(f"Hilfe ({was}): Regeln und jeder Menüpunkt erklärt", "3. die im weniger tiefen Ordner" in m[0][1]
              and all(p[0] in m[0][1] and p[3] and p[3] in m[0][1] for p in punkte[:-2] if p), m)
    check("Schließen öffnet nichts", hilfe == [])
    antwort[0] = True; nf.menue_punkte(jahr)[-1][1]()
    check("„Anleitung öffnen“ zeigt Teil 12", hilfe == ["12_Ordner_bereinigen"], hilfe)
    m.clear(); nf.menue_hilfe([("Öffnen", "x")], False)
    check("ohne Duplikat keine Duplikat-Regeln", "Alphabet" not in m[0][1], m)

    antwort[0] = False; m.clear()
    nf.ordner_loeschen(J(w, "2020"))
    check("Rückfrage trennt Originale und weitere Dateien", "4 Originale bleiben" in m[0][1] and "1 weitere Datei bleibt" in m[0][1]
          and "nur_hier.mp4" in m[0][1] and "V_0.mp4" not in m[0][1], m)
    antwort[0] = True; m.clear()
    nf.ordner_loeschen(J(w, "2020"))
    ende = time.time() + 30
    while getattr(nf, "_loescht", False) and time.time() < ende:
        nf.fenster.update(); time.sleep(0.05)
    check("danach sind die leeren „Videos“-Ordner weg", not any(os.path.exists(J(w, "2020", x, "Videos")) for x in ("01", "02")))
    check("… Originale und einmalige Datei da", all(os.path.isfile(J(w, "2020", x, f"V_{i}.mp4")) for x in ("01", "02")
                                                    for i in range(2)) and os.path.isfile(J(w, "2020", "nur_hier.mp4")))
    check("… und es steht in der Meldung", "2 leer gewordene Ordner wurden gelöscht." in m[-1][1], m[-1])
    nf.schliessen()

    print("4) „Ordner prüfen“ in Ordnern nur mit Videos")
    leer = {"ordner": w, "fotos": 0, "nur_online": 0, "gleich": [], "aehnlich": [], "namen": 0, "namen_getaggt": 0, "ohne_ort": 0,
            "ohne_gps": 0, "getaggt": 0, "ohne_ort_ordner": [], "medien": 0, "verglichen": 0}
    paar = [(J(w, "Videos", "a.mp4"), J(w, "a.mp4"))]
    pk = P.pruefung_punkte(dict(leer, gleich=paar, medien=2))
    check("Duplikate werden gezeigt, mit Knopf", [p["schl"] for p in pk] == ["doppelt", "fotos"] and pk[0]["aktion"] == "duplikate", pk)
    check("… und empfohlen", P.pruefung_empfehlung(pk)[1] == "offen")
    check("keine Duplikate: grün", [(p["schl"], p["stufe"]) for p in P.pruefung_punkte(dict(leer, medien=2, verglichen=2))]
          == [("doppelt", "ok"), ("fotos", "info")])
    check("nur Dateien in der Cloud: nichts verglichen, also kein grünes „Keine doppelten …“",
          [p["schl"] for p in P.pruefung_punkte(dict(leer, medien=3, nur_online=3))] == ["online"])
    check("ganz leerer Ordner wie bisher", [p["schl"] for p in P.pruefung_punkte(leer)] == ["fotos"])
    app.pruefung_ergebnis = dict(leer, gleich=paar, medien=2, zeit="18:00", unterschiede={})
    app.pruefung_zeigen(); fenster.update()
    check("Knopf „Duplikate ansehen …“ auf der Seite", "doppelt" in app.pruefung_knoepfe)
shutil.rmtree(basis, ignore_errors=True)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
