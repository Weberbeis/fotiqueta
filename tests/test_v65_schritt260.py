# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 260 (Nutzer 05.12.2026): (1) KI-Server vor dem Start kurz prüfen - Hinweis „KI-Modell nicht erreichbar“ mit
# „Erneut prüfen“ / „Lauf abbrechen“ statt Meldung erst nach der Bestandsaufnahme; (2) „Ordnerstruktur bauen“ wahlweise
# nach JJJJ, JJJJ\MM (Vorgabe) oder JJJJ\MM\TT - Videos jeweils im Unterordner „Videos“, Rückgängig räumt alles auf.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, tempfile, importlib.util, contextlib, time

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
ft_ki = sys.modules["ft_ki"]
ft_sprache = sys.modules["ft_sprache"]

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def leer(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    open(pfad, "wb").close()


def anders(pfad):
    """Schritt 382: Datei mit eigenem Inhalt - ein gleichnamiges leeres Foto wäre sonst ein byte-gleiches Duplikat."""
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(b"schon vorher da")


print("1) ft_ki.ki_bereit")
alt_liste, alt_server, alt_modell = ft_ki.modell_liste, ft.KI_SERVER, ft.MODELL
aufrufe = []
try:
    ft.KI_SERVER = "lmstudio"
    ft.MODELL = "modell-a"

    def liste_ok(**k):
        aufrufe.append(k)
        return ["modell-a", "modell-b"]
    ft_ki.modell_liste = liste_ok
    check("Server da, Modell da -> None (bereit)", ft_ki.ki_bereit() is None)
    check("… kurz und ohne Wiederholung (timeout 5, versuche 0)", aufrufe and aufrufe[-1] == {"timeout": 5, "versuche": 0},
          aufrufe)

    class Verbindungsfehler(Exception):
        pass

    def liste_weg(**k):
        raise Verbindungsfehler("Connection error.")
    ft_ki.modell_liste = liste_weg
    r = ft_ki.ki_bereit()
    check("Server antwortet nicht -> ('nicht_erreichbar', Fehlertext)", r == ("nicht_erreichbar", "Connection error."), r)

    def liste_leer_fehler(**k):
        raise Verbindungsfehler()
    ft_ki.modell_liste = liste_leer_fehler
    r = ft_ki.ki_bereit()
    check("Fehler ohne Text -> Name des Fehlers statt leerem Text", r == ("nicht_erreichbar", "Verbindungsfehler"), r)

    ft_ki.modell_liste = lambda **k: ["anderes-modell"]
    r = ft_ki.ki_bereit()
    check("Server da, gewähltes Modell fehlt -> ('modell', Text mit Liste)", r and r[0] == "modell"
          and "modell-a" in r[1] and "anderes-modell" in r[1], r)
    ft_ki.modell_liste = lambda **k: []
    r = ft_ki.ki_bereit()
    check("Server da, kein Bildmodell -> ('modell', …)", r and r[0] == "modell", r)

    ft.MODELL = None
    ft_ki.modell_liste = lambda **k: ["m1", "m2"]
    zeilen = []
    alt_zeile = sys.modules["ft_ausgabe"].zeile
    sys.modules["ft_ausgabe"].zeile = lambda *a, **k: zeilen.append(a)
    try:
        check("MODELL leer, mehrere Modelle -> bereit, OHNE Hinweiszeile in der Ausgabe",
              ft_ki.ki_bereit() is None and not zeilen, zeilen)
        ft_ki.waehle_modell()
        check("… waehle_modell im Lauf meldet die Zeile weiterhin", len(zeilen) == 1, zeilen)
    finally:
        sys.modules["ft_ausgabe"].zeile = alt_zeile
    ft.KI_SERVER = "aus"
    r = ft_ki.ki_bereit()
    check("„Ohne KI“ -> ('modell', Text „ausgeschaltet“)", r and r[0] == "modell", r)
finally:
    ft_ki.modell_liste, ft.KI_SERVER, ft.MODELL = alt_liste, alt_server, alt_modell

print("1b) Schritt 262: Verbindungsfehler in der Programmsprache")
import openai
if hasattr(openai, "APIConnectionError") and hasattr(openai, "APITimeoutError"):
    try:                                   # openai 3.x bringt „httpx2“ mit, ältere Fassungen „httpx“
        import httpx2 as httpx
    except ImportError:
        import httpx
    anfrage = httpx.Request("GET", "http://127.0.0.1:1234/v1/models")
    t = ft_ki.verbindungsfehler_text
    check("APIConnectionError -> „keine Verbindung …“ statt „Connection error.“",
          t(openai.APIConnectionError(request=anfrage)).startswith("keine Verbindung"),
          t(openai.APIConnectionError(request=anfrage)))
    check("APITimeoutError -> „Zeitüberschreitung …“", t(openai.APITimeoutError(request=anfrage)).startswith("Zeitüberschreitung"))
    fehler404 = openai.NotFoundError("Not Found", response=httpx.Response(404, request=anfrage), body=None)
    check("HTTP 404 -> „der Server meldet Fehler 404 …/v1“", "Fehler 404" in t(fehler404) and "/v1" in t(fehler404), t(fehler404))
    check("TimeoutError/ConnectionRefusedError (ohne openai) ebenso", t(TimeoutError()).startswith("Zeitüberschreitung")
          and t(ConnectionRefusedError()).startswith("keine Verbindung"))
    check("Unbekannter Fehler behält seinen Text", t(ValueError("seltsam")) == "seltsam" and t(KeyError()) == "KeyError")
    alt_liste = ft_ki.modell_liste
    try:
        ft.KI_SERVER = "lmstudio"
        def weg(**k):
            raise openai.APIConnectionError(request=anfrage)
        ft_ki.modell_liste = weg
        r = ft_ki.ki_bereit()
        check("ki_bereit liefert den übersetzten Text", r and r[0] == "nicht_erreichbar" and r[1].startswith("keine Verbindung"), r)
    finally:
        ft_ki.modell_liste, ft.KI_SERVER = alt_liste, alt_server
    for s, anfang in (("en", "no connection"), ("es", "sin conexión")):
        mt = json.load(open(os.path.join(paket, "sprachen", s, "meldungen.json"), encoding="utf-8"))["ki"]
        check(f"{s}: Texte vorhanden", mt["fehler_verbindung"].startswith(anfang) and "{code}" in mt["fehler_status"]
              and mt["fehler_zeit"])
else:
    print("  (übersprungen: openai nicht installiert)")

print("2) Ordnerstruktur JJJJ / JJJJ\\MM / JJJJ\\MM\\TT")
check("Tiefen in fester Reihenfolge, Vorgabe Monat", db.EINSORTIEREN_TIEFEN == ("jahr", "monat", "tag")
      and db.EINSORTIEREN_TIEFE == "monat")
d = "2023:03:09 07:54:21"
check("einsortier_teil jahr", db.einsortier_teil(d, "jahr") == "2023")
check("einsortier_teil monat", db.einsortier_teil(d, "monat") == os.path.join("2023", "03"))
check("einsortier_teil tag", db.einsortier_teil(d, "tag") == os.path.join("2023", "03", "09"))
check("unbekannte Tiefe -> Monat (bisheriges Verhalten)", db.einsortier_teil(d, "woche") == os.path.join("2023", "03"))

DATEN = {"a.jpg": "2023:03:25 10:00:00", "b.jpg": "2022:12:31 23:59:59", "film.mp4": "2023:04:01 10:00:00",
         "img_4301.heic": "2023:03:25 11:00:00", "img_4301.mov": "2023:03:25 11:00:00",
         "c.jpg": "2016:06:18 10:00:00"}


def leser(pfade):
    return {os.path.normcase(os.path.abspath(p)): {"datum": DATEN.get(os.path.basename(p).lower()), "serie": False,
                                                    "live": False} for p in pfade}


alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS)
db.DATUM_LESER, db.PROTOKOLL_WURZEL = leser, tempfile.mkdtemp()
try:
    erwartet = {
        "jahr": {"a.jpg": ("2023",), "b.jpg": ("2022",), "film.mp4": ("2023", "Videos"),
                 "IMG_4301.HEIC": ("2023",), "IMG_4301.MOV": ("2023",)},
        "monat": {"a.jpg": ("2023", "03"), "b.jpg": ("2022", "12"), "film.mp4": ("2023", "04", "Videos"),
                  "IMG_4301.HEIC": ("2023", "03"), "IMG_4301.MOV": ("2023", "03")},
        "tag": {"a.jpg": ("2023", "03", "25"), "b.jpg": ("2022", "12", "31"), "film.mp4": ("2023", "04", "01", "Videos"),
                "IMG_4301.HEIC": ("2023", "03", "25"), "IMG_4301.MOV": ("2023", "03", "25")},
    }
    aufbau = {"jahr": "Jahr", "monat": "Jahr\\Monat", "tag": "Jahr\\Monat\\Tag"}
    for tiefe, soll in erwartet.items():
        w = tempfile.mkdtemp()
        for n in ("a.jpg", "b.jpg", "film.mp4", "IMG_4301.HEIC", "IMG_4301.MOV", "ohne.jpg", "notiz.txt"):
            leer(os.path.join(w, n))
        leer(os.path.join(w, "2016-06-18 Großglockner", "c.jpg"))
        db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS = tiefe, True
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            plan = db.erstelle_einsortier_plan(w)
        neu = {z["Alt"]: z["Neu"] for z in plan}
        check(f"{tiefe}: Ziele stimmen (Video nach …\\Videos, Live-Video beim Foto)",
              neu == {n: os.path.join(*t, n) for n, t in soll.items()}, neu)
        check(f"{tiefe}: Ausgabe nennt „{aufbau[tiefe]}“ und „{aufbau[tiefe]}\\Videos“",
              f"nach {aufbau[tiefe]}" in aus.getvalue() and f"„{aufbau[tiefe]}\\Videos“" in aus.getvalue(), aus.getvalue())
        check(f"{tiefe}: Grund im Plan nennt den Zielordner",
              all(z["Grund"].startswith("einsortiert nach " + os.path.dirname(z["Neu"]).replace(os.sep + "Videos", "")
                                        if z["Alt"] == "film.mp4" else "einsortiert nach " + os.path.dirname(z["Neu"]))
                  for z in plan), [z["Grund"] for z in plan])
        with contextlib.redirect_stdout(io.StringIO()):
            db.los(w)
        check(f"{tiefe}: verschoben", all(os.path.isfile(os.path.join(w, p)) for p in neu.values()),
              [p for p in neu.values() if not os.path.isfile(os.path.join(w, p))])
        check(f"{tiefe}: ohne Datum, andere Dateien und eigene Ordner bleiben",
              os.path.isfile(os.path.join(w, "ohne.jpg")) and os.path.isfile(os.path.join(w, "notiz.txt"))
              and os.path.isfile(os.path.join(w, "2016-06-18 Großglockner", "c.jpg")))
        with contextlib.redirect_stdout(io.StringIO()):
            db.zurueck(w)
        check(f"{tiefe}: Rückgängig - alles wieder lose, alle leeren Datumsordner entfernt",
              all(os.path.isfile(os.path.join(w, n)) for n in soll)
              and sorted(os.listdir(w)) == sorted(["a.jpg", "b.jpg", "film.mp4", "IMG_4301.HEIC", "IMG_4301.MOV",
                                                   "ohne.jpg", "notiz.txt", "2016-06-18 Großglockner"]
                                                  + [x for x in os.listdir(w) if x.startswith(("_", "Fotiqueta"))]),
              os.listdir(w))
    # Tag-Ordner: zwei Fotos am selben Tag mit gleichem Namen in verschiedenen Quellen gibt es nicht (nur lose
    # Dateien) - aber ein schon vorhandener Tagesordner mit gleichem Namen bekommt „_1“
    w = tempfile.mkdtemp()
    leer(os.path.join(w, "a.jpg"))
    anders(os.path.join(w, "2023", "03", "25", "a.jpg"))
    db.EINSORTIEREN_TIEFE = "tag"
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_einsortier_plan(w)
    check("tag: Name im vorhandenen Tagesordner belegt -> „_1“",
          [z["Neu"] for z in plan] == [os.path.join("2023", "03", "25", "a_1.jpg")], plan)
    # Videos „nicht anfassen“ gilt bei jeder Tiefe
    w = tempfile.mkdtemp()
    for n in ("a.jpg", "film.mp4"):
        leer(os.path.join(w, n))
    db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS = "jahr", False
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_einsortier_plan(w)
    check("jahr + Videos „nicht anfassen“: nur das Foto", [z["Alt"] for z in plan] == ["a.jpg"], plan)
    db.EINSORTIEREN_TIEFE = "unsinn"
    check("aufbau_text mit ungültigem Wert -> Monat", db.aufbau_text() == "Jahr\\Monat", db.aufbau_text())
finally:
    db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS = alt

print("3) Texte in allen Sprachen")
for s in ("de", "en", "es"):
    pfad = os.path.join(paket, "sprachen", s)
    sb = json.load(open(os.path.join(pfad, "seite_bereinigen.json"), encoding="utf-8"))
    dbt = json.load(open(os.path.join(pfad, "dateinamen_bereinigen.json"), encoding="utf-8"))
    ha = json.load(open(os.path.join(pfad, "haupt.json"), encoding="utf-8"))
    check(f"{s}: drei Auswahlen „Ordner“ mit Text und Hinweis",
          all(sb["aufbau"][t]["text"] and sb["aufbau"][t]["hinweis"] for t in db.EINSORTIEREN_TIEFEN) and sb["aufbau_label"])
    check(f"{s}: Auswahltexte zeigen 1, 2, 3 Ebenen", [sb["aufbau"][t]["text"].count("\\") for t in db.EINSORTIEREN_TIEFEN]
          == [0, 1, 2], [sb["aufbau"][t]["text"] for t in db.EINSORTIEREN_TIEFEN])
    check(f"{s}: Ausgabe-Aufbau für alle Tiefen", all(dbt["aufbau"][t] for t in db.EINSORTIEREN_TIEFEN))
    check(f"{s}: Ausgabe/Meldung nennen {{aufbau}} statt fest „Monat“",
          all("{aufbau}" in dbt[k][f] for k in ("einsortieren", "einsortieren_videos") for f in ("eins", "mehr"))
          and all("{aufbau}" in sb["einsortieren_text"][f] for f in ("eins", "mehr")))
    check(f"{s}: KI-Hinweis mit Platzhaltern", all(p in ha["lauf"]["ki_nicht_erreichbar"]
                                                   for p in ("{server}", "{adresse}", "{hilfe}", "{fehler}"))
          and "{fehler}" in ha["lauf"]["ki_modell"] and ha["lauf"]["erneut_pruefen"] and ha["lauf"]["abbrechen"])

print("4) Oberfläche: Hinweis vor dem Start")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
except Exception as e:
    root = None
    print("  (übersprungen: kein Tk -", e, ")")
if root is not None:
    import gui_haupt, gui_dialoge
    texte, antworten = [], []

    class Stub:
        pass
    app = Stub()
    app.root = root
    app.fortschritt_text = tk.Label(root, text="Bereit.")
    app.start_knopf = tk.Button(root, text="Start")
    nach_pruefung = []
    app.modell_nach_pruefung = lambda: nach_pruefung.append(1)        # Schritt 407: gemerktes Modell wieder zeigen
    alt_bereit, alt_knopf, alt_server = ft_ki.ki_bereit, gui_dialoge.waehle_knopf, ft.KI_SERVER
    try:
        ft.KI_SERVER = "lmstudio"
        ft_ki.ki_bereit = lambda **k: None
        check("Server bereit -> True, kein Hinweis", gui_haupt.App._ki_bereit_pruefen(app) is True)
        check("Schritt 407: danach wird das gemerkte Modell gezeigt", nach_pruefung == [1], nach_pruefung)
        check("… Statuszeile und Startknopf wiederhergestellt", app.fortschritt_text.cget("text") == "Bereit."
              and str(app.start_knopf.cget("state")) == "normal")

        ft_ki.ki_bereit = lambda **k: ("nicht_erreichbar", "Connection error.")

        def knopf(eltern, text, optionen, **k):
            texte.append((text, k, optionen))
            return antworten.pop(0)
        gui_dialoge.waehle_knopf = knopf
        antworten[:] = [False]
        check("Nicht erreichbar + „Lauf abbrechen“ -> False", gui_haupt.App._ki_bereit_pruefen(app) is False)
        text, k, optionen = texte[-1]
        check("Hinweis: Kopf „KI-Modell nicht erreichbar“, Server, Adresse, Hilfe, Fehler",
              k.get("kopf") == "KI-Modell nicht erreichbar" and "LM Studio" in text and ft.LM_STUDIO_URL in text
              and "Connection error." in text and "Developer" in text, (k, text))
        check("Knöpfe „Erneut prüfen“ / „Lauf abbrechen“, Abbrechen vorgewählt und letzter (Esc)",
              [b for b, _ in optionen] == ["Erneut prüfen", "Lauf abbrechen"] and optionen[-1][1] is False
              and k.get("fokus") == 1, (optionen, k))
        folge = [("nicht_erreichbar", "Connection error."), None]
        ft_ki.ki_bereit = lambda **k: folge.pop(0)
        antworten[:] = ["nochmal"]
        check("„Erneut prüfen“, dann erreichbar -> True", gui_haupt.App._ki_bereit_pruefen(app) is True and not folge)
        ft_ki.ki_bereit = lambda **k: ("modell", "Modell 'x' ist in LM Studio nicht verfügbar.")
        antworten[:] = [False]
        gui_haupt.App._ki_bereit_pruefen(app)
        check("Modell fehlt: eigener Kopf „KI-Modell nicht verfügbar“ mit dem Fehlertext",
              texte[-1][1].get("kopf") == "KI-Modell nicht verfügbar" and "Modell 'x'" in texte[-1][0], texte[-1])
        ft_ki.ki_bereit = lambda **k: ("nicht_erreichbar", "x" * 1000)
        antworten[:] = [False]
        gui_haupt.App._ki_bereit_pruefen(app)
        check("Sehr langer Fehlertext wird gekürzt", "x" * 300 + " …" in texte[-1][0] and "x" * 301 not in texte[-1][0])

        def haengt(**k):
            time.sleep(0.4)
            return None
        ft_ki.ki_bereit = haengt
        gesehen = []
        root.after(150, lambda: gesehen.append((app.fortschritt_text.cget("text"), str(app.start_knopf.cget("state")))))
        start = time.time()
        r = gui_haupt.App._ki_bereit_pruefen(app)
        check("Langsamer Server: Fenster bleibt bedienbar, zeigt „LM Studio wird geprüft …“, Start gesperrt",
              r is True and gesehen == [("LM Studio wird geprüft …", "disabled")] and time.time() - start >= 0.35, gesehen)

        def wirft(**k):
            raise ValueError("kaputt")
        ft_ki.ki_bereit = wirft
        antworten[:] = [False]
        check("Unerwarteter Fehler in der Prüfung -> Hinweis statt Absturz",
              gui_haupt.App._ki_bereit_pruefen(app) is False and "kaputt" in texte[-1][0])
    finally:
        ft_ki.ki_bereit, gui_dialoge.waehle_knopf, ft.KI_SERVER = alt_bereit, alt_knopf, alt_server
        root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
