# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 269 (Code-Prüfung max über die Schritte 260-268): Start während der KI-Prüfung gesperrt (Lauf.reserviert) und
# Prüfung höchstens KI_PRUEFUNG_HOECHSTENS Sekunden; „In Bibliothek übernehmen“ lässt Einträge mit „#“, „=“, „->“, „,“
# im Feld; KI-Protokoll und Problemfotos ziehen beim Umordnen ins nächste Protokoll/die nächste Liste über dem NEUEN Ort
# (auch neu angelegt), Empfänger zuerst; teilweises Rückgängig sammelt alle zurückgeholten Dateien; spaeter_zurueckgeholt
# über den vollen Pfad und ohne die eigene Sammeldatei; Datumsordner mit „Feste Tags & Ort“ bleiben; keine Junctions;
# Laufwerkswurzel in entferne_leere_ordner; Grund des leeren Plans im Hintergrund; Rückfrage nennt umgeordnete Dateien;
# „Nacharbeiten“ erklärt „datum_ordner“ mit Datum; beide_behalten mit bestätigtem Namen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, tempfile, importlib.util, contextlib, time, threading, shutil

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db
ft_sprache = sys.modules["ft_sprache"]

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


J = os.path.join


def leer(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    open(pfad, "wb").close()


def json_schreiben(pfad, daten):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(daten, f)


def json_lesen(pfad):
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


def still(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        erg = f(*a, **k)
    return erg, aus.getvalue()


alt_db = (db.PROTOKOLL_WURZEL, db.ERSETZEN_PAUSE, db.DATUM_LESER, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS)
db.PROTOKOLL_WURZEL, db.ERSETZEN_PAUSE = tempfile.mkdtemp(), 0
try:
    print("1) KI-Protokoll zieht ins Protokoll über dem neuen Ort (auch neu angelegt) und zurück")
    w = tempfile.mkdtemp()
    p06 = J(w, "2026", "11", "06", db.PROTOKOLL)
    json_schreiben(p06, {"x.jpg": {"ki": ["Baum"]}, "y.jpg": {"ki": ["Haus"]}})
    z = [{"Ordner": w, "Alt": J("2026", "11", "06", "x.jpg"), "Neu": J("2026", "11", "x.jpg")}]
    n = db.stelle_protokolle_um(z, w, tempfile.mkdtemp())
    wurzel_p = J(w, db.PROTOKOLL)
    check("kein Protokoll über dem neuen Ort: neues im Bilderordner, Eintrag dorthin", n == 1
          and os.path.isfile(wurzel_p) and json_lesen(wurzel_p) == {os.path.normcase(J("2026", "11", "x.jpg")): {"ki": ["Baum"]}},
          (n, os.path.isfile(wurzel_p) and json_lesen(wurzel_p)))
    check("… aus dem Unterordner-Protokoll entfernt, der Rest bleibt", json_lesen(p06) == {"y.jpg": {"ki": ["Haus"]}},
          json_lesen(p06))
    zurueck = [{"Ordner": w, "Alt": J("2026", "11", "x.jpg"), "Neu": J("2026", "11", "06", "x.jpg")}]
    db.stelle_protokolle_um(zurueck, w, tempfile.mkdtemp())
    check("Rückgängig: Eintrag wieder im nächsten Protokoll (06), oben entfernt",
          json_lesen(p06) == {"x.jpg": {"ki": ["Baum"]}, "y.jpg": {"ki": ["Haus"]}} and json_lesen(wurzel_p) == {},
          (json_lesen(p06), json_lesen(wurzel_p)))

    print("2) Doppelte Einträge (Ober- und Unterordner) und veralteter Zielschlüssel")
    w = tempfile.mkdtemp()
    p11, pw = J(w, "2026", "11", db.PROTOKOLL), J(w, db.PROTOKOLL)
    json_schreiben(p11, {os.path.normcase(J("06", "x.jpg")): {"ki": ["neu"]}, "x.jpg": {"ki": ["veraltet"]}})
    json_schreiben(pw, {os.path.normcase(J("2026", "11", "06", "x.jpg")): {"ki": ["alt-oben"]}})
    db.stelle_protokolle_um([{"Ordner": w, "Alt": J("2026", "11", "06", "x.jpg"), "Neu": J("2026", "11", "x.jpg")}],
                            w, tempfile.mkdtemp())
    check("nächstes Protokoll gewinnt, veralteter Zielschlüssel überschrieben",
          json_lesen(p11) == {"x.jpg": {"ki": ["neu"]}}, json_lesen(p11))
    check("… alter Schlüssel auch im Oberordner-Protokoll entfernt", json_lesen(pw) == {}, json_lesen(pw))

    print("3) Unlesbares Protokoll am Ziel wird nie überschrieben")
    w = tempfile.mkdtemp()
    p06 = J(w, "2026", "11", "06", db.PROTOKOLL)
    json_schreiben(p06, {"x.jpg": {"ki": ["Baum"]}})
    with open(J(w, db.PROTOKOLL), "w", encoding="utf-8") as f:
        f.write("{kaputt")
    _, aus = still(db.stelle_protokolle_um, [{"Ordner": w, "Alt": J("2026", "11", "06", "x.jpg"),
                                              "Neu": J("2026", "11", "x.jpg")}], w, tempfile.mkdtemp())
    check("kaputte Datei bleibt, Eintrag bleibt in der Quelle",
          open(J(w, db.PROTOKOLL), encoding="utf-8").read() == "{kaputt" and json_lesen(p06) == {"x.jpg": {"ki": ["Baum"]}},
          json_lesen(p06))

    print("4) Problemfotos ziehen in die nächste Liste über dem neuen Ort")
    w = tempfile.mkdtemp()
    l06 = J(w, "2026", "11", "06", db.PROBLEMFOTOS)
    json_schreiben(l06, {"version": 1, "fotos": {"x.jpg": {"rel": "x.jpg", "grund": "unscharf"}},
                         "geprueft": {"x.jpg": "unscharf"}})
    n = db.stelle_problemfotos_um([{"Ordner": w, "Alt": J("2026", "11", "06", "x.jpg"), "Neu": J("2026", "11", "x.jpg")}], w)
    lw = J(w, db.PROBLEMFOTOS)
    k = os.path.normcase(J("2026", "11", "x.jpg"))
    d = json_lesen(lw) if os.path.isfile(lw) else {}
    check("neue Liste im Bilderordner mit Eintrag, rel und Häkchen", n == 1 and d.get("fotos", {}).get(k, {}).get("rel")
          == J("2026", "11", "x.jpg") and d.get("geprueft", {}).get(k) == "unscharf", (n, d))
    check("… aus der alten Liste entfernt", json_lesen(l06)["fotos"] == {} and json_lesen(l06)["geprueft"] == {},
          json_lesen(l06))
    db.stelle_problemfotos_um([{"Ordner": w, "Alt": J("2026", "11", "x.jpg"), "Neu": J("2026", "11", "06", "x.jpg")}], w)
    check("Rückgängig: wieder in der Liste von 06", "x.jpg" in json_lesen(l06)["fotos"] and json_lesen(lw)["fotos"] == {},
          (json_lesen(l06), json_lesen(lw)))

    print("5) Teilweises Rückgängig sammelt alle zurückgeholten Dateien")
    w = tempfile.mkdtemp()
    ab = db.ablage(w)
    log = J(ab, "Rueckgaengig_2026-12-05_10-00-00.csv")
    a = {"Ordner": w, "Neu": J("2026", "a.jpg"), "Alt": "a.jpg"}
    b = {"Ordner": w, "Neu": J("2026", "b.jpg"), "Alt": "b.jpg"}
    db.schreibe(log, [a, b], db.RUECK_FELDER)
    gedreht = lambda r: {"Ordner": r["Ordner"], "Alt": r["Neu"], "Neu": r["Alt"]}
    still(db._zurueck_protokolle, log, w, [gedreht(a)], [b])
    gesammelt = log[:-4] + "_zurueckgenommen.csv"
    check("1. Versuch: Rest bleibt im Protokoll, a in der Sammeldatei",
          [r["Alt"] for r in db.lies(log)] == ["b.jpg"] and [r["Alt"] for r in db.lies(gesammelt)] == ["a.jpg"])
    still(db._zurueck_protokolle, log, w, [gedreht(b)], [])
    check("2. Versuch: Protokoll weg, Sammeldatei enthält a UND b", not os.path.exists(log)
          and sorted(r["Alt"] for r in db.lies(gesammelt)) == ["a.jpg", "b.jpg"],
          os.path.isfile(gesammelt) and db.lies(gesammelt))
    check("letztes_log findet das erledigte Protokoll nicht mehr", db.letztes_log(w) is None, db.letztes_log(w))

    print("6) spaeter_zurueckgeholt: voller Pfad, nur echte Rückholungen, nie die eigene Sammeldatei")
    w = tempfile.mkdtemp()
    ab = tempfile.mkdtemp()
    eigen = J(ab, "Rueckgaengig_2026-12-05_10-00-00.csv")
    db.schreibe(eigen[:-4] + "_zurueckgenommen.csv", [{"Ordner": w, "Neu": J("2026", "e.jpg"), "Alt": "e.jpg"}],
                db.RUECK_FELDER)
    leer(J(w, "2026", "da.jpg"))
    db.schreibe(J(ab, "Rueckgaengig_2026-12-05_11-00-00_zurueckgenommen.csv"),
                [{"Ordner": J(w, "2026"), "Neu": J("11", "x.jpg"), "Alt": "x.jpg"},
                 {"Ordner": J(w, "2026"), "Neu": "da.jpg", "Alt": "weg.jpg"}], db.RUECK_FELDER)
    sp = db.spaeter_zurueckgeholt(eigen)
    check("anderer Ordner-Teil, gleiche Datei: erkannt", os.path.normcase(J(w, "2026", "x.jpg")) in sp, sp)
    check("eigene Sammeldatei zählt nicht", os.path.normcase(J(w, "e.jpg")) not in sp, sp)
    check("Datei liegt noch am neuen Ort -> keine Rückholung", os.path.normcase(J(w, "2026", "weg.jpg")) not in sp, sp)

    print("7) Datumsordner mit „Feste Tags & Ort“ bleibt beim Umordnen")
    DATEN = {"a.jpg": "2026:11:06 10:00:00", "b.jpg": "2026:11:06 11:00:00", "c.jpg": "2026:11:07 10:00:00"}
    db.DATUM_LESER = lambda pfade: {os.path.normcase(os.path.abspath(p)): {"datum": DATEN.get(os.path.basename(p).lower()),
                                    "serie": False, "live": False} for p in pfade}
    w = tempfile.mkdtemp()
    for p in ("2026\\11\\06\\a.jpg", "2026\\11\\06\\b.jpg", "2026\\11\\07\\c.jpg"):
        leer(J(w, p))
    json_schreiben(J(w, "2026", "11", "06", db.ORDNER_ANGABEN), {"tags": ["Hochzeit"]})
    db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS = "monat", True
    plan, aus = still(db.erstelle_einsortier_plan, w)
    alt = {z["Alt"] for z in plan}
    check("Fotos aus 06 (mit Angaben) bleiben, 07 wird umgeordnet", alt == {J("2026", "11", "07", "c.jpg")}, alt)
    check("Ausgabe nennt den Ordner mit „Feste Tags & Ort“", J("2026", "11", "06") in aus and "Feste Tags & Ort" in aus
          and any(d.get("angaben") for d in db.LETZTE_DATUM_ORDNER), (aus, db.LETZTE_DATUM_ORDNER))

    print("8) Junctions werden nicht als Datumsordner gelesen")
    w, fremd = tempfile.mkdtemp(), tempfile.mkdtemp()
    leer(J(fremd, "f.jpg"))
    try:
        import _winapi
        _winapi.CreateJunction(fremd, J(w, "2026"))
        gemacht = True
    except Exception as e:
        gemacht = False
        print("  (übersprungen: keine Junction -", e, ")")
    if gemacht:
        check("„2026“ als Junction ist kein Datumsordner", not db.datum_ordner(w), db.datum_ordner(w))
        os.rmdir(J(w, "2026"))                       # nur die Verknüpfung entfernen

    print("9) entferne_leere_ordner mit Laufwerkswurzel als Bilderordner")
    t = tempfile.mkdtemp()
    os.makedirs(J(t, "a", "b"))
    db.entferne_leere_ordner(J(t, "a", "b"), os.path.splitdrive(t)[0] + os.sep)
    check("leere Ordner unter „X:\\“ werden entfernt", not os.path.exists(J(t, "a")), os.path.exists(J(t, "a")))

    print("10) Grund des leeren Plans im Hintergrund ermittelt")
    w = tempfile.mkdtemp()
    leer(J(w, "Urlaub", "u.jpg"))
    plan, _ = still(db.erstelle_einsortier_plan, w)
    st = db.LETZTE_EINSORTIER_STAND
    check("leerer Plan: Stand mit Ordner gemerkt", not plan and st and os.path.normcase(st[0]) == os.path.normcase(w)
          and st[1]["unterordner"] == 1, st)
    leer(J(w, "lose.jpg"))
    DATEN["lose.jpg"] = "2025:01:02 10:00:00"
    plan, _ = still(db.erstelle_einsortier_plan, w)
    check("nicht leerer Plan: kein alter Stand", plan and db.LETZTE_EINSORTIER_STAND is None, db.LETZTE_EINSORTIER_STAND)

    print("11) db.ersetze_sicher nutzt ft_zahlen (räumt die .tmp auf)")
    t = tempfile.mkdtemp()
    with open(J(t, "a.tmp"), "w") as f:
        f.write("x")
    try:
        db.ersetze_sicher(J(t, "a.tmp"), J(t, "fehlt", "a.json"))
        fehler = None
    except OSError as e:
        fehler = e
    check("Fehler gemeldet, keine verwaiste .tmp", fehler is not None and not os.path.exists(J(t, "a.tmp")), fehler)
finally:
    db.PROTOKOLL_WURZEL, db.ERSETZEN_PAUSE, db.DATUM_LESER, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS = alt_db

print("12) Bibliothek: ungeeignete Einträge werden nicht übernommen")
B = sys.modules["ft_bibliotheken"]
o = tempfile.mkdtemp()
check("ungeeigneter_eintrag", B.ungeeigneter_eintrag("a=b", "unerwuenscht") and B.ungeeigneter_eintrag("a -> b", "geschuetzt")
      and B.ungeeigneter_eintrag("a, b", "unerwuenscht") and B.ungeeigneter_eintrag("#x", "ki_regeln")
      and not B.ungeeigneter_eintrag("Fotos: a, b = c", "ki_regeln") and not B.ungeeigneter_eintrag("Baum", "unerwuenscht"))
check("trage_unerwuenscht_ein lehnt „a=b“ ab", B.trage_unerwuenscht_ein(o, "a=b") is False)
check("setze_schutz lehnt „#x“ ab", B.setze_schutz(o, "#x") is False)
check("trage_ki_regel_ein lehnt „# Regel“ ab", B.trage_ki_regel_ein(o, "# Regel") is False)
r1 = B.trage_ki_regel_ein(o, "Fische  immer, auch kleine, als Fisch")
r2 = B.trage_ki_regel_ein(o, "Fische immer, auch kleine, als Fisch")
check("Regel mit Kommas eingetragen, doppelte (Leerzeichen) nicht noch einmal", r1 is True and r2 is False, (r1, r2))

print("13) Nacharbeiten: Datum zum Grund „datum_ordner“, beide_behalten mit bestätigtem Namen")
N = sys.modules.get("ft_nacharbeiten") or importlib.import_module("ft_nacharbeiten")
g = N.grund_anzeige({"art": "datum_ordner", "grund": "Aufnahmedatum passt nicht zum Ordner (2026-11-06)"})
check("Anzeige nennt das Datum", "2026-11-06" in g, g)
check("warum.datum_ordner mit Datum", "2026-11-06" in N.warum("datum_ordner", datum="2026-11-06"))
gesehen = []
alt_umb = N.umbenennen
N.umbenennen = lambda wurzel, liste: gesehen.append(liste) or (1, [])
try:
    N.beide_behalten("W", {"ordner": "O", "datei": "k.jpg"}, "bestaetigt.jpg")
finally:
    N.umbenennen = alt_umb
check("beide_behalten nimmt den bestätigten Namen", gesehen == [[("O", "k.jpg", "bestaetigt.jpg")]], gesehen)

print("14) Kern: Angleichungs-Hinweis erst nach dem Abschneiden auf KI_MAX_TAGS")
src = open(SKRIPT, encoding="utf-8").read()
check("Reihenfolge im Kern", src.index("ki_tags = ki_tags[:E.KI_MAX_TAGS]") < src.index("bleibt = {t.lower() for t in ki_tags}"))

print("15) Texte in allen Sprachen")
for s in ("de", "en", "es"):
    def lade(datei):
        with open(J(paket, "sprachen", s, datei + ".json"), encoding="utf-8") as f:
            return json.load(f)
    dbt, sb, na, se = lade("dateinamen_bereinigen"), lade("seite_bereinigen"), lade("nacharbeiten"), lade("seite_einstellungen")
    check(f"{s}: neue Texte mit Platzhaltern",
          "{ordner}" in dbt["datum_ordner_angaben"] and "{anzahl}" in sb["struktur_umgeordnet"]["mehr"]
          and sb["struktur_umgeordnet"]["eins"] and "{datum}" in na["warum"]["datum_ordner"]
          and "{liste}" in se["nicht_uebernommen"]["mehr"] and "{liste}" in se["nicht_uebernommen"]["eins"]
          and "{ordner}" in sb["fragen"]["ordner"] and sb["fragen"]["struktur"]["kopf"])     # Schritt 285
    tx = lade("texte")["umbenennen"]
    check(f"{s}: „alle aus Datumsordnern“ ohne Zahl, Gesichter-Hinweis fürs Verschieben",
          sb["struktur_umgeordnet_alle"] and "{anzahl}" not in sb["struktur_umgeordnet_alle"]
          and "{anzahl}" in tx["gesichter_verschoben"]["mehr"] and tx["gesichter_verschoben"]["eins"]
          and tx["gesichter_verschoben"]["mehr"] != tx["gesichter"]["mehr"])
gt_src = open(J(paket, "gui_seite_bereinigen.py"), encoding="utf-8").read()
check("Rückfrage: „alle“-Text bei umgeordnet == Plan, Gesichter-Hinweis mit verschieben=True",
      "umgeordnet == len(plan)" in gt_src and "gesichter_hinweis_umbenennen(ordner, plan, verschieben=True)" in gt_src)

print("16) Lauf: Vormerkung zählt als „läuft“, nie zwei Arbeiter")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
except Exception as e:
    root = None
    print("  (übersprungen: kein Tk -", e, ")")
if root is not None:
    import gui_haupt, gui_dialoge, gui_lauf      # Schritt 275: Lauf in gui_lauf
    L = gui_lauf.Lauf()
    check("frisch: läuft nicht", not L.laeuft())
    L.reserviert = True
    check("vorgemerkt: läuft", L.laeuft())
    halt = threading.Event()
    L.starte(lambda: halt.wait(5))
    check("starte hebt die Vormerkung auf", L.reserviert is False and L.laeuft())
    try:
        L.starte(lambda: None)
        doppelt = False
    except RuntimeError:
        doppelt = True
    check("zweiter Start, solange der erste arbeitet -> Fehler", doppelt)
    halt.set(); L.thread.join(5)

    print("17) KI-Prüfung hängt -> nach KI_PRUEFUNG_HOECHSTENS „nicht erreichbar“")
    ft_ki = sys.modules["ft_ki"]

    class Stub:
        KI_PRUEFUNG_HOECHSTENS = 0.3
    app = Stub()
    app.root = root
    app.fortschritt_text = tk.Label(root, text="Bereit.")
    app.start_knopf = tk.Button(root, text="Start")
    texte = []
    alt_bereit, alt_knopf = ft_ki.ki_bereit, gui_dialoge.waehle_knopf
    try:
        ft_ki.ki_bereit = lambda **k: time.sleep(3)
        gui_dialoge.waehle_knopf = lambda eltern, text, optionen, **k: texte.append(text) or False
        t0 = time.time()
        r = gui_haupt.App._ki_bereit_pruefen(app)
        dauer = time.time() - t0
        zeit_text = ft_sprache.text("meldungen", "ki", "fehler_zeit")
        check("abgebrochen nach ~0,3 s, Hinweis mit Zeitüberschreitung", r is False and dauer < 2.5
              and texte and zeit_text in texte[-1], (r, dauer, texte))
    finally:
        ft_ki.ki_bereit, gui_dialoge.waehle_knopf = alt_bereit, alt_knopf
    root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
