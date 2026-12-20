# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 466 (Nutzer 18.12.2026: „Bei ‚Ordnerstruktur bauen‘ noch ‚leere Ordner löschen‘ als zusätzliche Option? Also
# bereits vorher vorhandene leere Ordner noch berücksichtigen zum Löschen“): „Ordnerstruktur bauen“ löscht danach alle
# leeren Ordner im Bilderordner (auch vorher schon leere, auch mit eigenem Namen; nur Thumbs.db zählt nicht
# als Inhalt), nennt sie vorher im Plan, meldet nicht gelöschte und legt sie beim Rückgängigmachen wieder an.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, types, json, gc, tempfile, importlib.util, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db
import ft_ausgabe

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

DATEN = {}
def leser(pfade):
    return {os.path.normcase(os.path.abspath(p)): {"datum": DATEN.get(os.path.basename(p).lower()), "serie": False,
                                                    "live": False} for p in pfade}

def datei(pfad, inhalt=b"x"):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

J = os.path.join
zeilen_aus = []
alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL,
       db.LEERE_ORDNER_LOESCHEN, ft_ausgabe.HOERER)
db.DATUM_LESER, db.PROTOKOLL_WURZEL = leser, tempfile.mkdtemp()
db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = "monat", True, ""
ft_ausgabe.HOERER = lambda text, kennung: zeilen_aus.append((text, kennung))

def aufbau():
    w = J(tempfile.mkdtemp(), "Fotos")
    DATEN.update({"img_1.jpg": "2020:05:01 10:00:00", "img_2.jpg": "2021:06:02 11:00:00"})
    datei(J(w, "IMG_1.jpg"), b"1" * 100)                         # lose -> 2020\05
    datei(J(w, "Ausflug", "IMG_2.jpg"), b"2" * 100)              # Ordner mit eigenem Namen: bleibt (Inhalt)
    os.makedirs(J(w, "Party"))                                     # schon vorher leer (eigener Name)
    os.makedirs(J(w, "2018", "11"))                                # leere Datumsordner-Kette
    datei(J(w, "Supremos", "Thumbs.db"))                           # nur Windows-Cache
    datei(J(w, "Alt", "Videos", "Unter", "Thumbs.db"))             # verschachtelt, nur Cache
    datei(J(w, "Eigene Bilder", "desktop.ini"), b"[.ShellClassInfo]")   # Code-Prüfung 468: Anzeigename -> Inhalt
    datei(J(w, "Notizen", "liste.txt"))                            # andere Datei -> nicht leer
    datei(J(w, "Angaben", "_Fotiqueta_Ordner.json"), b"{}")        # Ordner-Angaben -> nicht leer
    os.makedirs(J(w, ".versteckt"))                                # versteckt -> nie
    os.makedirs(J(w, "Mit_Verstecktem", ".sync"))                  # enthält Verstecktes -> bleibt
    os.makedirs(J(w, "2020"))                                      # leer, aber der Plan legt etwas hinein
    return w

print("1) Plan: welche Ordner sind danach leer?")
w = aufbau()
with contextlib.redirect_stdout(io.StringIO()) as aus:
    plan = db.erstelle_einsortier_plan(w)
leere = db.lies_leere_ordner_plan(w)
soll = {"Party", J("2018", "11"), "2018", "Supremos", J("Alt", "Videos", "Unter"), J("Alt", "Videos"), "Alt"}
check("Plan sortiert IMG_1 nach 2020\\05", [z["Neu"] for z in plan] == [J("2020", "05", "IMG_1.jpg")], plan)
check("leere Ordner im Plan: vorher leer, nur Cache, verschachtelt", set(leere) == soll, sorted(leere))
check("tiefste zuerst", leere.index(J("2018", "11")) < leere.index("2018")
      and leere.index(J("Alt", "Videos", "Unter")) < leere.index("Alt"), leere)
for n in ("Ausflug", "Notizen", "Angaben", ".versteckt", "Mit_Verstecktem", "2020", "Eigene Bilder"):
    check(f"bleibt: {n}", n not in leere)
check("Bilderordner selbst nie", "." not in leere and "" not in leere)
check("Planausgabe nennt die Ordner", "leere Ordner gelöscht" in aus.getvalue() + " ".join(t for t, k in zeilen_aus)
      and any("Party" in l for l in aus.getvalue().splitlines()), aus.getvalue()[-600:])

print("2) Durch den Plan leer werdender Ordner mit eigenem Namen")
w2 = J(tempfile.mkdtemp(), "Fotos")
DATEN["img_9.jpg"] = "2019:02:03 10:00:00"
datei(J(w2, "IMG_9.jpg"))
datei(J(w2, "Datum", "2019", "02", "IMG_8.jpg"))                  # wird gleich wieder voll
with contextlib.redirect_stdout(io.StringIO()):
    plan2 = db.erstelle_einsortier_plan(w2)
check("kein leerer Ordner, wenn alles Inhalt hat", db.lies_leere_ordner_plan(w2) == [], db.lies_leere_ordner_plan(w2))
z_fake = [{"Ordner": w2, "Alt": J("Datum", "2019", "02", "IMG_8.jpg"), "Neu": J("2019", "02", "IMG_8.jpg")}]
check("plane_leere_ordner: Ordner, aus dem der Plan alles wegverschiebt, wird leer",
      set(db.plane_leere_ordner(w2, z_fake)) == {"Datum", J("Datum", "2019"), J("Datum", "2019", "02")},
      db.plane_leere_ordner(w2, z_fake))

vz = J(w2, "Meine_Videos")
os.makedirs(vz)
db.EINSORTIEREN_VIDEO_ZIEL = vz
check("eigener Video-Ordner im Bilderordner bleibt, auch leer", "Meine_Videos" not in db.plane_leere_ordner(w2, []))
db.EINSORTIEREN_VIDEO_ZIEL = ""
check("… sonst wäre er leer", "Meine_Videos" in db.plane_leere_ordner(w2, []))

print("3) Ausführen und Rückgängig")
zeilen_aus.clear()
with contextlib.redirect_stdout(io.StringIO()) as aus:
    db.los(w)
geblieben = [r for r in soll if os.path.isdir(J(w, r))]
check("alle geplanten leeren Ordner gelöscht (samt Cache-Dateien)", not geblieben, geblieben)
check("Foto einsortiert", os.path.isfile(J(w, "2020", "05", "IMG_1.jpg")))
for n in ("Ausflug", "Notizen", "Angaben", ".versteckt", "Mit_Verstecktem"):
    check(f"unverändert: {n}", os.path.isdir(J(w, n)))
check("Ergebnis meldet gelöschte Ordner", any("7 leere Ordner gelöscht" in t for t, k in zeilen_aus),
      [t for t, k in zeilen_aus])
log = db.letztes_log(w)
check("Liste der gelöschten Ordner neben dem Rückgängig-Protokoll", log and os.path.isfile(db.leere_ordner_log(log)))
check("Plan-Liste verbraucht", not os.path.isfile(db.leere_ordner_plan_datei(w)))
with contextlib.redirect_stdout(io.StringIO()) as aus:
    db.zurueck(w)
fehlt = [r for r in soll if not os.path.isdir(J(w, r))]
check("Rückgängig legt die Ordner wieder an", not fehlt, fehlt)
check("… ohne die Cache-Dateien", not os.listdir(J(w, "Supremos")))
check("Foto wieder an seinem Platz", os.path.isfile(J(w, "IMG_1.jpg")) and not os.path.isdir(J(w, "2020", "05")))
check("Meldung „wieder angelegt“", "7 gelöschte leere Ordner wieder angelegt" in aus.getvalue(), aus.getvalue()[-400:])
check("Liste als zurückgenommen abgelegt", log and not os.path.isfile(db.leere_ordner_log(log))
      and os.path.isfile(db.leere_ordner_log(log)[:-4] + "_zurueckgenommen.csv"))

print("4) Nichts einzusortieren, aber leere Ordner")
w3 = J(tempfile.mkdtemp(), "Fotos")
datei(J(w3, "Ausflug", "a.jpg"))
os.makedirs(J(w3, "Leer1"))
datei(J(w3, "Leer2", "Thumbs.db"))
with contextlib.redirect_stdout(io.StringIO()):
    plan3 = db.erstelle_einsortier_plan(w3)
check("Plan leer, Liste nicht", plan3 == [] and set(db.lies_leere_ordner_plan(w3)) == {"Leer1", "Leer2"})
zeilen_aus.clear()
with contextlib.redirect_stdout(io.StringIO()):
    db.los(w3)
check("leere Ordner trotzdem gelöscht", not os.path.exists(J(w3, "Leer1")) and not os.path.exists(J(w3, "Leer2")))
check("nicht „Nichts umzubenennen“", not any(k.get("art") == "plan" and k.get("anzahl") == 0 for t, k in zeilen_aus),
      zeilen_aus)
check("Rückgängig-Protokoll angelegt (auch ohne Dateien)", db.letztes_log(w3) is not None)
with contextlib.redirect_stdout(io.StringIO()):
    db.zurueck(w3)
check("Rückgängig: beide wieder da", os.path.isdir(J(w3, "Leer1")) and os.path.isdir(J(w3, "Leer2")))
check("danach nichts mehr zurückzunehmen", db.letztes_log(w3) is None)

print("5) Schalter aus, Plan von Schritt 1, inzwischen nicht mehr leer, gesperrt")
w4 = J(tempfile.mkdtemp(), "Fotos")
datei(J(w4, "x.jpg"))
os.makedirs(J(w4, "Leer"))
db.LEERE_ORDNER_LOESCHEN = False
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_einsortier_plan(w4)
check("Schalter aus: keine Liste", db.lies_leere_ordner_plan(w4) == [])
db.LEERE_ORDNER_LOESCHEN = True
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_einsortier_plan(w4)
check("Schalter an: Liste", db.lies_leere_ordner_plan(w4) == ["Leer"])
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w4)
check("Plan von „Dateinamen bereinigen“ verwirft die Liste", db.lies_leere_ordner_plan(w4) == [])
os.makedirs(J(w4, "Voll"))
weg, nicht = db.loesche_leere_ordner(w4, ["Leer", "Voll", "gibt_es_nicht", ".."])
check("loesche_leere_ordner: leere gelöscht, Unsinn übergangen", sorted(os.path.basename(p) for p in weg) == ["Leer", "Voll"],
      weg)
datei(J(w4, "Voll", "neu.jpg"))
weg, nicht = db.loesche_leere_ordner(w4, ["Voll"])
check("inzwischen nicht mehr leer: nicht gelöscht, gemeldet", not weg and [os.path.basename(p) for p in nicht] == ["Voll"]
      and os.path.isfile(J(w4, "Voll", "neu.jpg")))
check("nie außerhalb des Bilderordners", os.path.isdir(os.path.dirname(w4)))
os.makedirs(J(w4, "Gesperrt"))
_rmdir = os.rmdir
def gesperrt(p, *a, **k):
    if os.path.basename(p) == "Gesperrt":
        raise PermissionError(32, "gesperrt")
    return _rmdir(p, *a, **k)
os.rmdir = gesperrt
_chmod = os.chmod
os.chmod = lambda *a, **k: None
try:
    weg, nicht = db.loesche_leere_ordner(w4, ["Gesperrt"])
finally:
    os.rmdir, os.chmod = _rmdir, _chmod
check("gesperrter Ordner: nicht gelöscht, gemeldet, kein Abbruch", not weg and [os.path.basename(p) for p in nicht]
      == ["Gesperrt"] and os.path.isdir(J(w4, "Gesperrt")))

print("6) Texte in drei Sprachen")
for k in ("de", "en", "es"):
    with open(J(paket, "sprachen", k, "dateinamen_bereinigen.json"), encoding="utf-8-sig") as f:
        d = json.load(f)["leere_ordner"]
    with open(J(paket, "sprachen", k, "seite_bereinigen.json"), encoding="utf-8-sig") as f:
        s = json.load(f)["leere_ordner"]
    check(f"{k}: alle Texte", all(d.get(x) for x in ("plan", "weitere", "geloescht", "nicht_geloescht", "zurueck",
                                                     "nicht_angelegt"))
          and all(s.get(x) for x in ("text", "hinweis", "dazu", "nur")))

print("7) Oberfläche: Häkchen in „Ordnerstruktur bauen“")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    root = None
if root is not None:
    gc.disable()
    for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
        try:
            __import__(name)
        except ImportError:
            m = types.ModuleType(name)
            for a in attrs:
                setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
            sys.modules[name] = m
    spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
    ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
    os.environ["APPDATA"] = tempfile.mkdtemp()
    gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.lade_modelle = lambda url: []
    meldungen = []
    gui.messagebox.showinfo = lambda *a, **k: meldungen.append(a[1] if len(a) > 1 else "")
    gui.messagebox.showwarning = gui.messagebox.showinfo
    gui.messagebox.showerror = gui.messagebox.showinfo
    pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    fenster.update()
    DBS = sys.modules["dateinamen_bereinigen"]
    DBS.PROTOKOLL_WURZEL, DBS.DATUM_LESER = db.PROTOKOLL_WURZEL, leser
    check("Häkchen „Leere Ordner löschen“ da, Standard an", app.leere_ordner_loeschen.get() is True)
    w5 = aufbau()
    app.vars["BILD_ORDNER"].set(w5)
    a1 = app.plan_auswahl("struktur")
    app.leere_ordner_loeschen.set(False)
    check("Häkchen gehört zur Auswahl des Struktur-Plans (Plan veraltet bei Änderung)", app.plan_auswahl("struktur") != a1)
    app.leere_ordner_loeschen.set(True)
    app._dateinamen_ordner()
    check("Oberfläche gibt den Schalter weiter", DBS.LEERE_ORDNER_LOESCHEN is True)
    fragen = []
    knoepfe = []
    gui.gui_dialoge.rueckfrage = lambda eltern, kopf, abschnitte, knopf, **k: (fragen.append(abschnitte),
                                                                              knoepfe.append(knopf), False)[2]
    with contextlib.redirect_stdout(io.StringIO()):
        DBS.erstelle_einsortier_plan(w5)
    app._plan_gescheitert = False
    app._einsortieren_meldung(w5, fragen=True)
    text = json.dumps(fragen, ensure_ascii=False)
    check("Rückfrage nennt die leeren Ordner", "7 leere Ordner gelöscht" in text and "Party" in text, text[:500])
    check("Schritt 467: grünes Schild nennt leere Ordner (nicht nur Datumsordner)", "Leere Ordner werden entfernt" in text
          and knoepfe[-1] == "Einsortieren", (text[-300:], knoepfe))
    w6 = J(tempfile.mkdtemp(), "Fotos")
    datei(J(w6, "Ausflug", "a.jpg"))
    os.makedirs(J(w6, "Leer1"))
    with contextlib.redirect_stdout(io.StringIO()):
        DBS.erstelle_einsortier_plan(w6)
    fragen.clear()
    app._einsortieren_meldung(w6, fragen=True)
    text = json.dumps(fragen, ensure_ascii=False)
    check("nur leere Ordner: Rückfrage mit klarem Satz (Schritt 475, nicht „Nichts einzusortieren – aber …“)",
          "1 leerer Ordner wird gelöscht – Fotos und Videos werden nicht verschoben." in text
          and "Nichts einzusortieren" not in text, (text[:300], meldungen[-1:]))
    check("Schritt 475: Ordner als Liste (eigener Abschnitt, nicht Fließtext)",
          ["ordnerliste", ["Leer1"]] in [list(a) for a in fragen[-1]], fragen[-1])
    check("Schritt 467: nur leere Ordner -> Knopf „Löschen“", knoepfe[-1] == "Löschen", knoepfe)
    root.destroy()

(db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL,
 db.LEERE_ORDNER_LOESCHEN, ft_ausgabe.HOERER) = alt
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
