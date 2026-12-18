# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 398 (Nutzertest 16.12.2026): Bilderordner ist selbst ein Datumsordner („…\2026\12“) - „Ordnerstruktur bauen“
# legte „2026\12\2026\12“ darin an. Jetzt liegen die Fotos schon richtig; feiner geht es darunter weiter („16“).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, stat, tempfile, importlib.util, contextlib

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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def leer(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    open(pfad, "wb").close()


DATEN = {}                           # Dateiname (klein) -> Aufnahmedatum


def leser(pfade):
    return {os.path.normcase(os.path.abspath(p)): {"datum": DATEN.get(os.path.basename(p).lower()), "serie": False,
                                                    "live": False} for p in pfade}


def still(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        erg = f(*a)
    return erg, aus.getvalue()


def dateien(w):
    """Alle Fotos/Videos relativ zu w (ohne Protokolle/Berichte)."""
    erg = set()
    for o, _, ds in os.walk(w):
        for d in ds:
            if os.path.splitext(d)[1].lower() in db.BILD_VIDEO:
                erg.add(os.path.relpath(os.path.join(o, d), w))
    return erg


alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.ERSETZEN_PAUSE)
db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.ERSETZEN_PAUSE = leser, tempfile.mkdtemp(), 0
J = os.path.join
try:
    import json
    import time
    import ft_nacharbeiten as N
    DATEN.update({"a.jpg": "2026:12:16 10:00:00", "b.jpg": "2026:12:05 10:00:00", "fremd.jpg": "2023:05:01 10:00:00",
                  "film.mp4": "2026:12:16 12:00:00", "nov.jpg": "2026:11:03 12:00:00"})

    def bau(*teile, dateien_=()):
        w = J(tempfile.mkdtemp(), *teile)
        os.makedirs(w)
        for d in dateien_:
            leer(J(w, d))
        return w

    def plan(w, tiefe="monat", videos=True):
        db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS = tiefe, videos
        p, aus = still(db.erstelle_einsortier_plan, w)
        return {z["Alt"]: z["Neu"] for z in p}, aus

    print("1) Erkennen")
    for teile, soll in ((("2026", "12"), ("2026", "12")), (("2026",), ("2026",)), (("2026", "12", "16"), ("2026", "12", "16")),
                        (("2026", "13"), ()), (("2026", "Urlaub"), ()), (("Fotos", "12"), ()), (("2026-12",), ())):
        check(f"{os.sep.join(teile)} -> {soll}", db.wurzel_datum(J(tempfile.gettempdir(), *teile)) == soll)

    print("2) Bilderordner 2026/12")
    w = bau("2026", "12", dateien_=("a.jpg", "b.jpg", "fremd.jpg", "ohne.jpg"))
    p, aus = plan(w)
    check("Jahr/Monat: nichts zu verschieben", p == {}, p)
    u = {x["Datei"]: x["Art"] for x in db.LETZTE_UEBRIG}
    check("anderes Datum und ohne Datum stehen unter Nacharbeiten", u == {"fremd.jpg": "datum_ordner", "ohne.jpg": "ohne_datum"}, u)
    stand = db.einsortier_stand(w)
    check("Stand nennt den Datumsordner", stand.get("wurzel_datum") == J("2026", "12") and stand["lose"] == 4, stand)
    p, _ = plan(w, "jahr")
    check("gröberer Aufbau: bleibt", p == {}, p)
    p, _ = plan(w, "tag")
    check("Jahr/Monat/Tag: Tagesordner direkt darin", p == {"a.jpg": J("16", "a.jpg"), "b.jpg": J("05", "b.jpg")}, p)
    still(db.los, w)
    check("… ausgeführt", dateien(w) == {J("16", "a.jpg"), J("05", "b.jpg"), "fremd.jpg", "ohne.jpg"}, dateien(w))
    p, _ = plan(w, "monat")
    check("… und zurück auf Jahr/Monat: wieder in den Ordner selbst", p == {J("16", "a.jpg"): "a.jpg", J("05", "b.jpg"): "b.jpg"}, p)
    time.sleep(1.1)                  # eigenes Rückgängig-Protokoll (Name = Sekunde)
    still(db.los, w)
    check("… ausgeführt, leere Tagesordner weg", dateien(w) == {"a.jpg", "b.jpg", "fremd.jpg", "ohne.jpg"}
          and not os.path.isdir(J(w, "16")) and not os.path.isdir(J(w, "05")), dateien(w))
    still(db.zurueck, w)
    check("… rückgängig", J("16", "a.jpg") in dateien(w), dateien(w))

    print("3) Videos")
    w = bau("2026", "12", dateien_=("a.jpg", "film.mp4"))
    p, _ = plan(w)
    check("Video in den Unterordner „Videos“", p == {"film.mp4": J("Videos", "film.mp4")}, p)
    still(db.los, w); p, _ = plan(w)
    check("… liegt dort richtig", p == {} and J("Videos", "film.mp4") in dateien(w), (p, dateien(w)))
    ext = tempfile.mkdtemp(); db.EINSORTIEREN_VIDEO_ZIEL = ext
    w = bau("2026", "12", dateien_=("film.mp4",)); p, _ = plan(w)
    db.EINSORTIEREN_VIDEO_ZIEL = ""
    check("eigener Video-Ordner: dort weiter Jahr/Monat", p == {"film.mp4": J(ext, "2026", "12", "film.mp4")}, p)

    print("4) Schon doppelt verschachtelt und Bilderordner 2026")
    w = bau("2026", "12", dateien_=(J("2026", "12", "a.jpg"), J("2023", "05", "fremd.jpg")))
    p, _ = plan(w)
    check("2026/12/2026/12 wird aufgelöst, 2023/05 darin bleibt", p == {J("2026", "12", "a.jpg"): "a.jpg"}, p)
    w = bau("2026", dateien_=("a.jpg", "nov.jpg", "fremd.jpg", J("12", "b.jpg")))
    p, _ = plan(w)
    check("Bilderordner 2026: Monatsordner direkt darin", p == {"a.jpg": J("12", "a.jpg"), "nov.jpg": J("11", "nov.jpg")}, p)
    w = bau("Sammlung", dateien_=("a.jpg",))
    p, _ = plan(w)
    check("gewöhnlicher Bilderordner wie bisher", p == {"a.jpg": J("2026", "12", "a.jpg")}, p)

    print("5) Nacharbeiten: Ziel")
    w = bau("2026", "12", dateien_=("fremd.jpg",))
    e = {"ordner": w, "datei": "fremd.jpg", "grund": "Aufnahmedatum passt nicht zum Ordner (2023-05-01)", "art": "datum_ordner"}
    check("außerhalb des Bilderordners: kein Ziel", N.datumsziele(w, e) == ([], False) and N.eindeutiges_ziel(w, e) is None, N.datumsziele(w, e))
    w = bau("2026", dateien_=(J("12", "nov.jpg"),))
    e = {"ordner": J(w, "12"), "datei": "nov.jpg", "grund": "Aufnahmedatum passt nicht zum Ordner (2026-11-03)", "art": "datum_ordner"}
    check("Bilderordner 2026: Nachbarmonat", N.eindeutiges_ziel(w, e) == J(w, "11"), N.datumsziele(w, e))

    print("6) Meldung nach „Struktur-Plan erstellen“ (Schritt 399)")
    import gui_seite_bereinigen as GB
    gezeigt = []
    alt_wahl, GB.gui_dialoge.waehle_knopf = GB.gui_dialoge.waehle_knopf, lambda eltern, text, optionen, **k: gezeigt.append(
        (text, optionen, k)) or antwort[0]
    antwort, geoeffnet = [None], []
    seite = types.SimpleNamespace(root=None, dateinamen_plan_oeffnen=lambda: geoeffnet.append(1))

    def meldung(w, tiefe, videos=True):
        plan(w, tiefe, videos)
        GB.SeiteBereinigen._einsortieren_meldung(seite, w, fragen=False)
        return gezeigt[-1][0]
    try:
        w = bau("2026", "12", dateien_=("a.jpg", "b.jpg"))
        t = meldung(w, "tag")
        check("nennt die echten Ziele", "2 Dateien kommen in Unterordner von „" + J("2026", "12") + "“ (2): 05, 16" in t
              and "Jahr" not in t, t)
        check("„noch nichts verschoben“ und Verweis auf Plan/Protokoll", "– Es wurde noch nichts verschoben." in t
              and "„Plan öffnen“ oder im Protokoll" in t, t)
        check("OK vorgewählt, „Plan öffnen“ daneben", [o[0] for o in gezeigt[-1][1]] == ["Plan öffnen", "OK"]
              and gezeigt[-1][2]["fokus"] == 1 and not geoeffnet, gezeigt[-1][1:])
        gezeigt[-1][2]["oeffnen"]["plan"]()
        check("„Plan öffnen“ öffnet den Plan", geoeffnet == [1])
        still(db.los, w)
        t = meldung(w, "monat")
        check("zurück in den Ordner selbst", "2 Dateien kommen direkt in „" + J("2026", "12") + "“." in t
              and "✓ Alle stammen aus vorhandenen Datumsordnern" in t, t)
        t = meldung(bau("2026", "12", dateien_=("b.jpg",)), "tag")
        check("Einzahl", "1 Datei kommt in den Unterordner 05 von „" in t, t)
        t = meldung(bau("Sammlung", dateien_=("a.jpg", "fremd.jpg")), "monat")
        check("gewöhnlicher Bilderordner wie bisher", "2 Dateien werden in Ordner nach „Jahr\\Monat“ verschoben (2023, 2026)." in t, t)
    finally:
        GB.gui_dialoge.waehle_knopf = alt_wahl

    print("7) Rollbalken nur bei Bedarf, Kartenrand (Schritt 399)")
    try:
        import tkinter as tk
        from tkinter import ttk
        root = tk.Tk(); root.attributes("-alpha", 0.0); root.geometry("300x200+-4000+0")
    except Exception as e:
        print(f"  ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    else:
        import gui_stil as S
        f = tk.Frame(root); f.pack(fill="both", expand=True)
        baum = ttk.Treeview(f, show="tree")
        sb = ttk.Scrollbar(f, orient="vertical", command=baum.yview)
        baum.configure(yscrollcommand=S.rollbalken_bei_bedarf(sb, vor=baum))
        baum.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        baum.insert("", "end", iid="a", text="12"); root.update(); root.update()
        check("ein Ordner: kein Rollbalken", not sb.winfo_ismapped())
        for i in range(60):
            baum.insert("", "end", text=str(i))
        root.update(); root.update()
        check("viele Ordner: Rollbalken rechts neben dem Baum", sb.winfo_ismapped() and sb.winfo_width() > 5
              and sb.winfo_x() >= baum.winfo_x() + baum.winfo_width(), (sb.winfo_x(), sb.winfo_width(), baum.winfo_width()))
        for i in baum.get_children()[1:]:
            baum.delete(i)
        root.update(); root.update()
        check("wieder wenige: wieder weg", not sb.winfo_ismapped())
        check("Kartenrand bleibt hell, wenn der Cursor darin steht",
              str(S.karte(root).cget("highlightcolor")) == S.RAND == str(S.karte_bereich(root).cget("highlightcolor")))
        root.destroy()
    for modul in ("gui_seite_einstellungen.py", "gui_tageditor.py"):
        check(f"{modul}: Ordnerbaum nutzt es", "rollbalken_bei_bedarf(" in open(J(paket, modul), encoding="utf-8").read())

    print("8) Texte")
    for s in ("de", "en", "es"):
        t = json.load(open(J(paket, "sprachen", s, "seite_bereinigen.json"), encoding="utf-8"))
        check(f"{s}: Grund genannt, Verweis auf das Protokoll", "{ordner}" in t["nichts_einzusortieren"]["ist_datumsordner"]
              and all(x in t["einsortieren_unter"][f] for f in ("eins", "mehr") for x in ("{ordner}", "{liste}"))
              and set(t["struktur_erstellt"]) == {"kopf", "nichts_geaendert", "einzelheiten"}
              and not any(x in json.dumps(t, ensure_ascii=False) for x in ("Ausgabefenster", "output window", "ventana de salida")))
finally:
    db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.ERSETZEN_PAUSE = alt
    db.EINSORTIEREN_VIDEO_ZIEL = ""

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
