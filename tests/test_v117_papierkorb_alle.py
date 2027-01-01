# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 479 (Nutzer 19.12.2026: „das muss einfacher gehen – mit wenigen Klicks“): in „Nacharbeiten“ alle offenen
# Duplikate einer Gruppe oder eines Ordners auf einmal in den Papierkorb - Gegenstück bleibt (je Datei geprüft),
# Fortschritt/Anhalten, Liste Papierkorb_<Zeit>.csv im Protokollordner.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, csv, json, shutil, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db
import ft_nacharbeiten as N
import ft_ausgabe
import ft_sprache

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def datei(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

J = os.path.join
basis = tempfile.mkdtemp()
alt = (db.PROTOKOLL_WURZEL, ft_ausgabe.HOERER)
db.PROTOKOLL_WURZEL = tempfile.mkdtemp()
ft_ausgabe.HOERER = lambda text, kennung: None
try:
    w = J(basis, "Fotos+Videos")
    m = J(w, "Videos", "2023", "02")
    for i in range(5):                                   # Video im Monatsordner und gleich im Unterordner „Videos“
        datei(J(m, f"VID_{i}.mp4"), bytes([65 + i]) * (1000 + i))
        datei(J(m, "Videos", f"VID_{i}.mp4"), bytes([65 + i]) * (1000 + i))
    datei(J(w, "Fotos", "a.jpg"), b"F" * 700)
    datei(J(w, "Fotos", "Kopie", "a.jpg"), b"F" * 700)
    with contextlib.redirect_stdout(io.StringIO()):
        N.suche_duplikate(w, ueber_ordner=True)
    e = [x for x in N.lade_eintraege(w) if x["art"] == "duplikat"]
    check("6 Duplikate gefunden", len(e) == 6, len(e))
    videos = [x for x in e if N.anzeige_gruppe(x) == "duplikat_video"]
    check("5 davon Videos", len(videos) == 5, len(videos))

    print("1) Größe und Fortschritt")
    check("Größe = Summe der Kopien", N.papierkorb_groesse(videos) == sum(1000 + i for i in range(5)))
    schritte = []
    weg = []
    erledigt, fehler = N.papierkorb_eintraege(videos, papierkorb_funktion=lambda p: (weg.append(p), os.remove(p)),
                                              fortschritt=lambda i, n: schritte.append((i, n)))
    check("alle 5 gelöscht", len(erledigt) == 5 and not fehler, (erledigt, fehler))
    check("Fortschritt je Datei", schritte == [(i, 5) for i in range(5)], schritte)
    check("Gegenstücke bleiben", all(os.path.isfile(x["original"]) for x in videos))

    print("2) Liste im Protokollordner")
    pfad = N.papierkorb_protokoll(w, videos, erledigt)
    check("Liste geschrieben", pfad and os.path.isfile(pfad), pfad)
    check("im Protokollordner, Name Papierkorb_…", pfad and os.path.dirname(pfad) == db.ablage(w)
          and os.path.basename(pfad).startswith("Papierkorb_") and pfad.endswith(".csv"), pfad)
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        zeilen = list(csv.reader(f, delimiter=";"))
    check("Spalten fest deutsch", zeilen[0] == ["Ordner", "Datei", "Gegenstueck", "Zeit"], zeilen[0])
    check("5 Zeilen mit Gegenstück", len(zeilen) == 6 and all(z[2] for z in zeilen[1:]), zeilen)
    zweite = N.papierkorb_protokoll(w, videos, erledigt)
    check("zweite Liste in derselben Sekunde überschreibt nicht", zweite != pfad and os.path.isfile(zweite), zweite)
    check("nichts gelöscht -> keine Liste", N.papierkorb_protokoll(w, videos, []) is None)

    print("3) Anhalten")
    rest = [x for x in N.lade_eintraege(w) if x["art"] == "duplikat"]
    check("übrig: das Foto", len(rest) == 1, len(rest))
    datei(J(w, "Fotos", "Kopie2", "a.jpg"), b"F" * 700)
    with contextlib.redirect_stdout(io.StringIO()):
        N.suche_duplikate(w, ueber_ordner=True)
    rest = [x for x in N.lade_eintraege(w) if x["art"] == "duplikat"]
    erledigt, fehler = N.papierkorb_eintraege(rest, papierkorb_funktion=os.remove, abbruch=lambda: True)
    check("sofort angehalten: nichts gelöscht", erledigt == [] and fehler == [], (erledigt, fehler))
    n = {"i": 0}
    def nach_einem():
        n["i"] += 1
        return n["i"] > 1
    erledigt, fehler = N.papierkorb_eintraege(rest, papierkorb_funktion=os.remove, abbruch=nach_einem)
    check("nach einer Datei angehalten", len(erledigt) == 1 and not fehler, (erledigt, fehler))
    check("Original bleibt", os.path.isfile(J(w, "Fotos", "a.jpg")))

    print("4) Oberfläche: Texte und Knopf")
    for sp in ("de", "en", "es"):
        d = json.load(open(J(paket, "sprachen", sp, "nacharbeiten.json"), encoding="utf-8"))["fenster"]
        for k in ("alle_hinweis", "alle_papierkorb", "alle_frage", "alle_laeuft", "anhalten", "angehalten",
                  "fertig_papierkorb", "fertig_liste", "erst_warten"):
            check(f"{sp}: Text {k}", k in d)
        check(f"{sp}: Knopf mit Anzahl", "{anzahl}" in d["alle_papierkorb"]["text"]["mehr"])
    quelle = open(J(paket, "gui_nacharbeiten.py"), encoding="utf-8").read()
    check("Knopf nur bei Duplikat-Gruppen", 'if gruppe not in ("duplikat", "duplikat_video"):' in quelle)
    check("Knopf in Gefahr-Farbe", 'lambda: self.alle_in_papierkorb(offen), art="gefahr"' in quelle)
    check("im Hintergrund mit Anhalten", "threading.Thread(target=arbeit" in quelle and 'art="stopp"' in quelle)
    check("auch einzelnes Löschen schreibt die Liste", quelle.count("N.papierkorb_protokoll(") == 3)

    print("5) Fenster: Ordner anklicken, Knopf, Strg+A, Hintergrund")
    try:
        import gc, importlib.util, tkinter as tk
        gc.disable()                                          # Schritt 425: kein Aufräumen im Hintergrund-Thread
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
        meldungen = []
        gui.messagebox.showinfo = lambda *a, **k: meldungen.append(("INFO", a[1] if len(a) > 1 else ""))
        gui.messagebox.showwarning = lambda *a, **k: meldungen.append(("WARN", a[1] if len(a) > 1 else ""))
        gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1] if len(a) > 1 else ""))
        gui.messagebox.askyesno = lambda *a, **k: (meldungen.append(("FRAGE", a[1] if len(a) > 1 else "")), True)[1]
        pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
        fenster = tk.Toplevel(root); fenster.withdraw()
        app = gui.App(fenster, pf)
        NM, DBM = sys.modules["ft_nacharbeiten"], sys.modules["dateinamen_bereinigen"]
        DBM.PROTOKOLL_WURZEL = db.PROTOKOLL_WURZEL
        geloescht = []
        DBM.in_papierkorb = lambda p: (geloescht.append(p), os.remove(p))
        w2 = J(basis, "Zwei")
        m2 = J(w2, "Videos", "2024", "07")
        for i in range(25):
            datei(J(m2, f"V_{i}.mp4"), bytes([40 + i]) * (500 + i))
            datei(J(m2, "Videos", f"V_{i}.mp4"), bytes([40 + i]) * (500 + i))
        datei(J(w2, "Fotos", "einmalig.jpg"), b"E" * 300)
        with contextlib.redirect_stdout(io.StringIO()):
            NM.suche_duplikate(w2, ueber_ordner=True)
        app.vars["BILD_ORDNER"].set(w2)
        nf = app.nacharbeiten_oeffnen()
        nf.fenster.withdraw(); nf.fenster.update()
        check("Fenster: 25 Duplikate", nf.info.cget("text").startswith("25 "), nf.info.cget("text"))
        ordner_id = next(i for i, k in nf.knoten.items() if k[1] and k[1].endswith("Videos"))
        nf.baum.selection_set(ordner_id); nf.fenster.update(); nf.zeige()
        knoepfe = {k.cget("text"): k for k in nf.aktionen.winfo_children()}
        check("Ordner angeklickt: roter Knopf „Alle 25 Duplikate in den Papierkorb …“",
              "Alle 25 Duplikate in den Papierkorb …" in knoepfe
              and knoepfe["Alle 25 Duplikate in den Papierkorb …"].art == "gefahr", list(knoepfe))
        check("„Ordner im Explorer öffnen“ steht beim Ordner statt unten (Schritt 520)",
              "Ordner im Explorer öffnen" not in knoepfe
              and nf.pfad_knopf[0].cget("text") == "Ordner im Explorer öffnen", list(knoepfe))
        nf.baum.selection_set(ordner_id); nf.alle_markieren()
        check("Strg+A: alle 25 Dateien des Ordners markiert", len(nf.markierte()) == 25, len(nf.markierte()))
        nf.baum.selection_set(next(iter(nf.nach_id))); nf.alle_markieren()
        check("Strg+A auf einer Datei: alle ihres Ordners", len(nf.markierte()) == 25, len(nf.markierte()))
        nf.baum.selection_set(ordner_id); nf.zeige(); nf.fenster.update()
        check("Strg+A ist im Textfeld rechts und im Fenster belegt", "_strg_a" in nf.details.bind("<Control-a>")
              and "_strg_a" in nf.fenster.bind("<Control-A>"), nf.details.bind("<Control-a>"))
        check("… und bricht die Text-Markierung ab", nf._strg_a() == "break")
        check("Strg+A im Textfeld rechts: markiert die Dateien links, nicht den Text",
              len(nf.markierte()) == 25 and not nf.details.tag_ranges("sel"), (len(nf.markierte()), nf.details.tag_ranges("sel")))
        nf.baum.selection_set(ordner_id); nf.zeige(); nf.fenster.update()
        knoepfe = {k.cget("text"): k for k in nf.aktionen.winfo_children()}
        meldungen.clear()
        knoepfe["Alle 25 Duplikate in den Papierkorb …"].invoke()
        check("Rückfrage kam", any(m[0] == "FRAGE" and "25 Duplikate in den Papierkorb?" in m[1] for m in meldungen),
              meldungen)
        check("während des Löschens: Knopf „Anhalten“", [k.cget("text") for k in nf.aktionen.winfo_children() if hasattr(k, "befehl")]
              == ["Anhalten"], nf.aktionen.winfo_children())
        nf.schliessen()
        check("Schließen während des Löschens: nur Hinweis", app.nacharbeiten_fenster is nf
              and any(m[0] == "WARN" for m in meldungen))
        import time
        ende = time.time() + 30
        while getattr(nf, "_loescht", False) and time.time() < ende:
            nf.fenster.update(); time.sleep(0.05)
        rest = len([x for x in geloescht if "Videos" + os.sep + "V_" in x])
        check("angehalten (Schließen fordert „Anhalten“ an) oder fertig", not nf._loescht and rest <= 25, rest)
        check("Originale im Monatsordner alle da", all(os.path.isfile(J(m2, f"V_{i}.mp4")) for i in range(25)))
        check("einmaliges Foto unberührt", os.path.isfile(J(w2, "Fotos", "einmalig.jpg")))
        listen = [n for n in os.listdir(DBM.ablage(w2)) if n.startswith("Papierkorb_")]
        check("Liste im Protokollordner", (len(listen) == 1) == bool(rest), (listen, rest))
        # noch einmal ohne Unterbrechung
        meldungen.clear()
        nf.neu_laden(); nf.fenster.update()
        offen = [e for e in nf.eintraege if e["art"] == "duplikat" and os.path.isfile(e["pfad"])]
        if offen:
            nf.alle_in_papierkorb(offen)
            ende = time.time() + 30
            while getattr(nf, "_loescht", False) and time.time() < ende:
                nf.fenster.update(); time.sleep(0.05)
        check("am Ende alle 25 Kopien weg", not any(os.path.isfile(J(m2, "Videos", f"V_{i}.mp4")) for i in range(25)))
        check("Fertig-Meldung blau mit Liste", not offen or any(m[0] == "INFO" and "Papierkorb" in m[1]
                                                                 and "Liste im Protokollordner" in m[1]
                                                                 for m in meldungen), meldungen)
        nf.schliessen()
        check("danach schließt das Fenster", app.nacharbeiten_fenster is None)
finally:
    db.PROTOKOLL_WURZEL, ft_ausgabe.HOERER = alt
    shutil.rmtree(basis, ignore_errors=True)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
