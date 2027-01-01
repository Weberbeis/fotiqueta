# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 468 (Nutzer 19.12.2026: „Prozess … Checkliste … am Ende ‚Rückgängig‘ und ‚Berichte löschen‘“ - „Übersichtlich,
# verständlich und mit klarem Ablauf!“): „Ordner bereinigen“ als Assistent. Stand je Bilderordner in Assistent.json,
# „Alles rückgängig“ nimmt die Läufe des Durchgangs zurück (neuester zuerst), die Oberfläche zeigt immer nur einen Schritt.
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
alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL)
db.DATUM_LESER, db.PROTOKOLL_WURZEL = leser, tempfile.mkdtemp()
db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = "monat", True, ""

print("1) Stand lesen und schreiben")
w = J(tempfile.mkdtemp(), "Fotos")
DATEN.update({"img_1.jpg": "2020:05:01 10:00:00", "foto_2.jpg": "2021:06:02 11:00:00", "neu_3.jpg": "2022:01:01 10:00:00"})
datei(J(w, "IMG 1 (1).jpg"), b"1")
datei(J(w, "foto 2.jpg"), b"2")
os.makedirs(J(w, "Leer"))
s = db.assistent_lies(w)
check("ohne Datei: Anfang bei „duplikate“", s["schritt"] == "duplikate" and s["erledigt"] == {} and s["logs"] == [])
check("Lesen legt keinen Protokollordner an", not os.path.isdir(db.ablage(w, anlegen=False)))
s = db.assistent_erledigt(w, "duplikate", {"anzahl": 0}, weiter=False)
check("erledigt ohne weiter: Schritt bleibt", s["schritt"] == "duplikate" and s["erledigt"]["duplikate"] == {"anzahl": 0})
s = db.assistent_erledigt(w, "duplikate", {"anzahl": 0})
check("erledigt mit weiter: nächster Schritt", db.assistent_lies(w)["schritt"] == "namen")
with open(db.assistent_datei(w), "w", encoding="utf-8") as f:
    f.write('{"schritt": "quatsch", "logs": ["../böse.csv", "Rueckgaengig_x.csv"], "erledigt": []}')
s = db.assistent_lies(w)
check("kaputter Stand: unbekannter Schritt -> Anfang, Pfade mit Ordnern verworfen", s["schritt"] == "duplikate"
      and s["logs"] == ["Rueckgaengig_x.csv"] and s["erledigt"] == {}, s)
with open(db.assistent_datei(w), "w", encoding="utf-8") as f:
    f.write("kein json")
check("unlesbarer Stand: Anfang", db.assistent_lies(w)["schritt"] == "duplikate")
db.assistent_neu(w)
check("Neu beginnen löscht den Stand", not os.path.isfile(db.assistent_datei(w)))
db.assistent_erledigt(w, "duplikate", {"anzahl": 0})
check("assistent_naechster: nach „ende“ bleibt „ende“", db.assistent_naechster("ende") == "ende"
      and db.assistent_naechster("uebrig") == "ende")

print("2) Zwei Läufe, dann „Alles rückgängig“")
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w)
    vorher = db.letztes_log(w)
    db.los(w)
log1, n1, l1 = db.assistent_ergebnis(w, vorher)
check("Ergebnis Umbenennen: neues Protokoll, 2 Dateien", log1 and n1 == 2 and l1 == 0, (log1, n1, l1))
check("ohne neuen Lauf: kein Ergebnis", db.assistent_ergebnis(w, db.letztes_log(w)) == (None, 0, 0))
db.assistent_erledigt(w, "namen", {"dateien": n1}, log=log1)
import time; time.sleep(1.1)                                # Protokolle tragen die Sekunde im Namen
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_einsortier_plan(w)
    vorher = db.letztes_log(w)
    db.los(w)
log2, n2, l2 = db.assistent_ergebnis(w, vorher)
check("Ergebnis Ordnerstruktur: 2 Dateien, 1 leerer Ordner", log2 and log2 != log1 and n2 == 2 and l2 == 1, (log2, n2, l2))
db.assistent_erledigt(w, "struktur", {"dateien": n2, "leer": l2}, log=log2)
check("Stand merkt beide Läufe", db.assistent_lies(w)["logs"] == [log1, log2])
check("Fotos einsortiert", os.path.isfile(J(w, "2020", "05", "IMG_1.jpg")) and not os.path.isdir(J(w, "Leer")))
with contextlib.redirect_stdout(io.StringIO()) as aus:
    fertig = db.assistent_alles_zurueck(w)
check("Alles rückgängig: beide Läufe zurück, Namen wie am Anfang", fertig and os.path.isfile(J(w, "IMG 1 (1).jpg"))
      and os.path.isfile(J(w, "foto 2.jpg")) and os.path.isdir(J(w, "Leer")), sorted(os.listdir(w)))
s = db.assistent_lies(w)
check("danach: keine Läufe, Schritt „namen“, Duplikate bleiben erledigt", s["logs"] == [] and s["schritt"] == "namen"
      and "duplikate" in s["erledigt"] and "namen" not in s["erledigt"] and "struktur" not in s["erledigt"], s)
check("Meldung „Alle Änderungen … zurückgenommen“", "zurückgenommen" in aus.getvalue(), aus.getvalue()[-300:])

print("3) Späterer Lauf im selben Durchgang (z. B. Umbenennen in „Nacharbeiten“): wird mit zurückgenommen")
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w)
    vorher = db.letztes_log(w)
    db.los(w)
log3, _n, _l = db.assistent_ergebnis(w, vorher)
db.assistent_erledigt(w, "namen", {"dateien": _n}, log=log3)
time.sleep(1.1)
datei(J(w, "neu 3.jpg"), b"3")
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w)
    db.los(w)                                               # eigener Lauf mit eigenem Protokoll (wie „Nacharbeiten“)
check("2. Code-Prüfung: offene Läufe des Durchgangs zählen den späteren mit", len(db.assistent_offene_laeufe(w)) == 2,
      db.assistent_offene_laeufe(w))
with contextlib.redirect_stdout(io.StringIO()):
    fertig = db.assistent_alles_zurueck(w)
check("… „Alles rückgängig“ nimmt beide zurück (neuester zuerst)", fertig and os.path.isfile(J(w, "neu 3.jpg"))
      and os.path.isfile(J(w, "IMG 1 (1).jpg")) and db.assistent_offene_laeufe(w) == [], sorted(os.listdir(w)))
check("… ältere Läufe vor dem Durchgang bleiben unberührt (keine im Stand -> keine offenen)",
      db.assistent_lies(w)["logs"] == [])
os.remove(J(w, "neu 3.jpg"))
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w); vorher = db.letztes_log(w); db.los(w)
log4 = db.assistent_ergebnis(w, vorher)[0]
db.assistent_erledigt(w, "namen", {"dateien": 1}, log=log4)
with contextlib.redirect_stdout(io.StringIO()):
    db.zurueck(w)                                           # schon einzeln zurückgenommen
    fertig = db.assistent_alles_zurueck(w)
check("schon einzeln zurückgenommener Lauf wird übergangen", fertig and db.assistent_lies(w)["logs"] == [])

print("3b) Einzeln zurückgenommen, Rückgängig ohne Fortschritt")
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w); vorher = db.letztes_log(w); db.los(w)
log5 = db.assistent_ergebnis(w, vorher)[0]
db.assistent_erledigt(w, "namen", {"dateien": 1}, log=log5)
check("erledigt merkt sein Protokoll", db.assistent_lies(w)["erledigt"]["namen"].get("log") == log5)
_z = db.zurueck
db.zurueck = lambda wurzel: None                            # Rückgängig, das nichts zurückholt (Datei belegt)
try:
    with contextlib.redirect_stdout(io.StringIO()):
        fertig = db.assistent_alles_zurueck(w)
finally:
    db.zurueck = _z
check("Rückgängig ohne Fortschritt: bricht ab statt endlos", fertig is False and db.assistent_lies(w)["logs"] == [log5])
with contextlib.redirect_stdout(io.StringIO()):
    db.zurueck(w)                                           # „Letzte Änderung rückgängig“
db.assistent_abgleichen(w)
s = db.assistent_lies(w)
check("Abgleich: zurückgenommener Lauf -> Schritt wieder offen", s["logs"] == [] and "namen" not in s["erledigt"]
      and s["schritt"] == "namen", s)

print("3c) Liste leerer Ordner nicht schreibbar: los läuft zu Ende")
w8 = J(tempfile.mkdtemp(), "Fotos")
DATEN["img_8.jpg"] = "2019:03:04 10:00:00"
datei(J(w8, "IMG_8.jpg"), b"8")
os.makedirs(J(w8, "Leer"))
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_einsortier_plan(w8)
_lz = db.log_zeile
def kaputt(pfad, zeile, felder=db.RUECK_FELDER):
    if "Leere_Ordner_" in os.path.basename(pfad):
        raise OSError(28, "Platte voll")
    return _lz(pfad, zeile, felder)
_sch = db.schreibe
def kaputt2(pfad, zeilen, felder):
    if "Leere_Ordner_" in os.path.basename(pfad) and zeilen:
        raise OSError(28, "Platte voll")
    return _sch(pfad, zeilen, felder)
db.log_zeile, db.schreibe = kaputt, kaputt2
zeilen8 = []
_h8, ft_ausgabe.HOERER = ft_ausgabe.HOERER, lambda text, k: zeilen8.append((text, k))
try:
    with contextlib.redirect_stdout(io.StringIO()) as aus8:
        db.los(w8)
finally:
    db.log_zeile, db.schreibe = _lz, _sch
    ft_ausgabe.HOERER = _h8
check("2. Code-Prüfung: Schreibfehler der Ordnerliste -> Warnung, Ergebniszeile trotzdem, Plan verworfen",
      any(k.get("art") == "vorgang_ergebnis" for t_, k in zeilen8) and any("nicht schreiben" in t_ for t_, k in zeilen8)
      and not os.path.isfile(db.leere_ordner_plan_datei(w8)) and os.path.isfile(J(w8, "2019", "03", "IMG_8.jpg")),
      ([t_ for t_, k in zeilen8], aus8.getvalue()[-300:]))
check("… Ergebnis für den Assistenten (Dateien, Fehler, leere Ordner)", db.LETZTES_ERGEBNIS
      and db.LETZTES_ERGEBNIS["dateien"] == 1 and db.LETZTES_ERGEBNIS["fehler"] == 0 and db.LETZTES_ERGEBNIS["leer"] == 1,
      db.LETZTES_ERGEBNIS)

print("4) Texte in drei Sprachen")
for k in ("de", "en", "es"):
    with open(J(paket, "sprachen", k, "seite_bereinigen.json"), encoding="utf-8-sig") as f:
        d = json.load(f)
    a = d["assistent"]
    check(f"{k}: alle Schritte mit kurz/titel/text, Knöpfe, Ergebnis",
          all(a[s].get("kurz") and a[s].get("titel") and a[s].get("text") for s in db.ASSISTENT_SCHRITTE)
          and all(a["knoepfe"].get(x) for x in ("zurueck", "weiter", "anwenden", "ueberspringen", "alles", "neu", "taggen"))
          and d["fragen"]["alles"].get("knopf"))
    with open(J(paket, "sprachen", k, "dateinamen_bereinigen.json"), encoding="utf-8-sig") as f:
        m = json.load(f)["assistent"]
    check(f"{k}: Meldungen von „Alles rückgängig“", all(m.get(x) for x in ("nicht_ganz", "alles_zurueck")))

print("5) Oberfläche")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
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
    pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    fenster.update()
    DBS = sys.modules["dateinamen_bereinigen"]
    DBS.PROTOKOLL_WURZEL, DBS.DATUM_LESER = tempfile.mkdtemp(), leser
    w5 = J(tempfile.mkdtemp(), "Fotos")
    datei(J(w5, "a (1).jpg"))
    app.vars["BILD_ORDNER"].set(w5)
    sichtbar = lambda: [s for s, t in app.ablauf_tafeln.items() if t.winfo_manager()]
    check("neuer Ordner: Schritt 1, nur eine Tafel", app.ablauf_schritt == "duplikate" and sichtbar() == ["duplikate"])
    check("Zurück in Schritt 1 grau", str(app.ablauf_unten["duplikate"][0].cget("state")) == "disabled")
    app._dup_sucht = True                                     # Schritt 469: Kasten während der Suche
    app.ablauf_aktualisieren()
    check("während der Suche: „Wird gesucht …“", app.ablauf_duplikate_text.cget("text") == "Wird gesucht …",
          app.ablauf_duplikate_text.cget("text"))
    app._duplikate_stopp_zeigen(True)
    check("während der Suche: „■ Stoppen“ sichtbar und frei", app.duplikate_stopp_knopf.winfo_manager() == "pack"
          and str(app.duplikate_stopp_knopf.cget("state")) == "normal"
          and app.duplikate_stopp_knopf.cget("style") == "Stopp.TButton")
    app._duplikate_stoppen()
    kern = sys.modules["Fotiqueta_kern"]
    check("Stoppen setzt das Stopp-Signal und sperrt den Knopf", kern.ABBRUCH_ANGEFORDERT
          and str(app.duplikate_stopp_knopf.cget("state")) == "disabled")
    kern.ABBRUCH_ANGEFORDERT, app.lauf.stopp_gewuenscht = False, False
    sys.modules["ft_nacharbeiten"].LETZTE_DUPLIKAT_SUCHE = None   # wie nach einem Abbruch
    app._duplikate_meldung(w5)
    check("nach Abbruch: wieder „Noch nicht gesucht.“", app.ablauf_duplikate_text.cget("text") == "Noch nicht gesucht."
          and not app._dup_sucht, app.ablauf_duplikate_text.cget("text"))
    check("nach dem Ende: „Stoppen“ wieder weg", not app.duplikate_stopp_knopf.winfo_manager())
    app.ablauf_weiter("duplikate")
    check("Weiter ohne Suche: übersprungen, Schritt 2", app.ablauf_schritt == "namen"
          and DBS.assistent_lies(w5)["erledigt"]["duplikate"] == {"uebersprungen": True}
          and app.ablauf_zeilen["duplikate"][4].cget("text") == "übersprungen")
    check("Checkliste: ✓ erledigt, ▶ jetzt, ○ offen", [z[1].cget("text") for z in app.ablauf_zeilen.values()]
          == ["✓", "▶", "○", "○", "○"])
    S_ = sys.modules["gui_stil"]
    titel_farbe = lambda s_: str(app.ablauf_zeilen[s_][3].cget("fg")).lower()
    check("Schritt 473: spätere Schritte grau, ohne Hand-Mauszeiger, mit Hinweis",
          all(titel_farbe(s_) == S_.HELLGRAU.lower() and str(app.ablauf_zeilen[s_][0].cget("cursor")) == "arrow"
              for s_ in ("struktur", "uebrig", "ende"))
          and app.ablauf_hinweise["ende"].text == "Erst Schritt 2 „Dateinamen bereinigen“ abschließen oder überspringen.",
          ([titel_farbe(s_) for s_ in ("struktur", "uebrig", "ende")], app.ablauf_hinweise["ende"].text))
    app._ablauf_klick("ende")
    check("… Klick auf „Abschluss“ tut nichts", app.ablauf_schritt == "namen")
    blau_ = lambda k: str(k.cget("style")) == "Primaer.TButton"
    stand_ = DBS.assistent_lies(w5); alt_dup = dict(stand_["erledigt"]["duplikate"])
    stand_["erledigt"]["duplikate"] = {"anzahl": 3, "ueber": True}; DBS.assistent_schreibe(w5, stand_)
    app._ablauf_uebrig = (3, {"duplikat": 3})
    app.ablauf_aktualisieren()
    check("Schritt 477: gefundene Duplikate offen – „Nacharbeiten …“ blau, „Weiter →“ nicht",
          blau_(app.duplikate_knoepfe[1]) and not blau_(app.ablauf_unten["duplikate"][3]))
    app._ablauf_uebrig = (0, {})
    app.ablauf_aktualisieren()
    check("… in „Nacharbeiten“ erledigt – wieder „Weiter →“ blau", blau_(app.ablauf_unten["duplikate"][3])
          and not blau_(app.duplikate_knoepfe[1]))
    stand_ = DBS.assistent_lies(w5); stand_["erledigt"]["duplikate"] = alt_dup; DBS.assistent_schreibe(w5, stand_)
    app._ablauf_uebrig = None; app.ablauf_aktualisieren()
    app._ablauf_klick("duplikate")
    check("… zurück geht immer", app.ablauf_schritt == "duplikate" and app.ablauf_hinweise["duplikate"].text == "")
    app._ablauf_klick("namen")
    check("… und der erste offene Schritt ist anklickbar", app.ablauf_schritt == "namen"
          and str(app.ablauf_zeilen["namen"][0].cget("cursor")) == "hand2")
    check("Plan-Kasten ohne Plan: Hinweis, „Plan erstellen“ blau, „Anwenden“ grau",
          "Noch kein Plan" in app.ablauf_plan_texte["namen"].cget("text")
          and str(app.ablauf_unten["namen"][1].cget("style")) == "Primaer.TButton"
          and str(app.ablauf_unten["namen"][3].cget("state")) == "disabled")
    app._plan_gescheitert = False
    with contextlib.redirect_stdout(io.StringIO()):
        DBS.erstelle_plan(w5)
    app._plan_stand = ("namen", app.plan_auswahl("namen"))
    app.plan_zustand()
    check("mit Plan: Kasten nennt den Umfang, „Anwenden“ blau und frei",
          "1 Datei wird umbenannt" in app.ablauf_plan_texte["namen"].cget("text")
          and str(app.ablauf_unten["namen"][3].cget("style")) == "Primaer.TButton"
          and str(app.ablauf_unten["namen"][3].cget("state")) == "normal"
          and app.ablauf_zeilen["namen"][4].cget("text") == "Plan erstellt – noch nicht angewendet",
          app.ablauf_plan_texte["namen"].cget("text"))
    check("Schritt 476: mit Plan – blaues ●, „noch nichts geändert“, Knopf „Anwenden und weiter →“",
          app.ablauf_plan_schilder["namen"].punkt.cget("text") == "●"
          and "noch nichts geändert" in app.ablauf_plan_schilder["namen"].weiter.cget("text")
          and app.ablauf_unten["namen"][3].cget("text") == "Anwenden und weiter →")
    vorher = DBS.letztes_log(w5)
    with contextlib.redirect_stdout(io.StringIO()):
        DBS.los(w5)
    w7 = J(tempfile.mkdtemp(), "Anderer"); os.makedirs(w7)
    app.vars["BILD_ORDNER"].set(w7)                          # Ordner gewechselt, während die Aufgabe lief
    app.ablauf_angewendet("namen", w5, vorher)
    check("Code-Prüfung: Ergebnis landet beim Ordner der Aufgabe, nicht beim neu gewählten",
          len(DBS.assistent_lies(w5)["logs"]) == 1 and not os.path.isfile(J(DBS.ablage(w7, anlegen=False), "Assistent.json"))
          and app.ablauf_schritt == "duplikate")
    app.vars["BILD_ORDNER"].set(w5)
    check("nach dem Anwenden: erledigt mit Anzahl, weiter zu Schritt 3", app.ablauf_schritt == "struktur"
          and app.ablauf_zeilen["namen"][4].cget("text") == "1 Datei umbenannt" and len(DBS.assistent_lies(w5)["logs"]) == 1)
    # leerer Struktur-Plan: „Anwenden und weiter“ frei, Kasten „Nichts zu tun“
    app._plan_stand, app._plan_leer = None, ("struktur", app.plan_auswahl("struktur"))
    app.plan_zustand()
    check("Code-Prüfung: leerer Plan -> „Anwenden und weiter“ frei und blau, Kasten „Nichts zu tun.“",
          str(app.ablauf_unten["struktur"][3].cget("state")) == "normal"
          and str(app.ablauf_unten["struktur"][3].cget("style")) == "Primaer.TButton"
          and app.ablauf_plan_texte["struktur"].cget("text") == "Nichts zu tun.")
    S_ = sys.modules["gui_stil"]
    sch = app.ablauf_plan_schilder["struktur"]
    check("Schritt 476: leerer Plan – grünes Schild mit ✓ und nächstem Schritt, Knopf heißt „Weiter →“",
          str(sch.cget("bg")).lower() == S_.GRUEN_HELL.lower() and sch.punkt.cget("text") == "✓"
          and "„Weiter →“" in sch.weiter.cget("text") and app.ablauf_unten["struktur"][3].cget("text") == "Weiter →",
          (sch.cget("bg"), sch.weiter.cget("text"), app.ablauf_unten["struktur"][3].cget("text")))
    app._schild_setzen(sch, "gut", "Erster Absatz.\n\nZweiter Absatz.", "Weiter mit X.")
    check("Schritt 476: langer Grund – nur der erste Absatz fett, der Rest normal darunter",
          sch.text.cget("text") == "Erster Absatz." and sch.weiter.cget("text") == "Zweiter Absatz.\n\nWeiter mit X.",
          (sch.text.cget("text"), sch.weiter.cget("text")))
    app.plan_zustand()
    gi = lambda w: int(w.grid_info()["column"])
    zk_, pk_, ue_, hk_ = app.ablauf_unten["struktur"]
    check("Schritt 476/478: unten links „Zurück“ und „Anwenden und weiter“, „Überspringen“ rechts",
          (gi(zk_), gi(hk_), gi(ue_)) == (0, 1, 3), (gi(zk_), gi(hk_), gi(ue_)))
    _k = pk_
    while _k is not None and _k is not app.ablauf_tafeln["struktur"].unten and _k is not app.ablauf_tafeln["struktur"].innen:
        _k = _k.master
    check("Schritt 478: „Plan erstellen“ oben im Plan-Kasten, nicht in der Knopfreihe unten",
          _k is app.ablauf_tafeln["struktur"].innen)
    app._plan_leer_grund = "Nichts einzusortieren – Testgrund."     # Schritt 471: der Grund steht im Kasten
    app.plan_zustand()
    check("Schritt 471: leerer Struktur-Plan – der Grund steht im Plan-Kasten",
          app.ablauf_plan_texte["struktur"].cget("text") == "Nichts einzusortieren – Testgrund.")
    GB = sys.modules["gui_seite_bereinigen"]
    gezeigt = []
    alt_info, alt_wahl = GB.messagebox.showinfo, GB.gui_dialoge.waehle_knopf
    GB.messagebox.showinfo = lambda *a, **k: gezeigt.append(a)
    GB.gui_dialoge.waehle_knopf = lambda *a, **k: gezeigt.append(a)
    try:
        app._plan_gescheitert = False
        app._plan_meldung(w5)
        app._einsortieren_meldung(w5, fragen=False)
    finally:
        GB.messagebox.showinfo, GB.gui_dialoge.waehle_knopf = alt_info, alt_wahl
    check("Schritt 471: nach „Plan erstellen“ keine Meldung im Assistenten (Kasten sagt es)", not gezeigt, gezeigt)
    # Schritt 471: „Plan öffnen“ beim Struktur-Plan - nur leere Ordner -> deren Liste, sonst Plan und Liste
    GS = sys.modules["gui_system"]
    geoeffnet, alt_oeffne = [], GS.oeffne
    GS.oeffne = lambda p_: geoeffnet.append(os.path.basename(p_))
    try:
        DBS.schreibe(DBS.plan_datei(w5), [], ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
        DBS.schreibe(DBS.leere_ordner_plan_datei(w5), [{"Ordner": "Leer1"}], DBS.LEERE_ORDNER_FELDER)
        app._plan_stand = ("struktur", app.plan_auswahl("struktur"))
        app.dateinamen_plan_oeffnen()
        check("Plan öffnen, nur leere Ordner: öffnet deren Liste", geoeffnet == [DBS.LEERE_ORDNER_PLAN], geoeffnet)
        app._plan_stand = ("namen", app.plan_auswahl("namen")); geoeffnet.clear()
        app.dateinamen_plan_oeffnen()
        check("… beim Umbenennen-Plan nur der Plan", geoeffnet == [os.path.basename(DBS.plan_datei(w5))], geoeffnet)
    finally:
        GS.oeffne = alt_oeffne
        for d_ in (DBS.leere_ordner_plan_datei(w5),):
            if os.path.isfile(d_):
                os.remove(d_)
        app._plan_stand = None
    app._plan_leer = app._plan_leer_grund = None; app.plan_zustand()
    app.ablauf_zurueck("struktur")
    app.ablauf_ueberspringen("namen")
    check("2. Code-Prüfung: Überspringen eines erledigten Schritts behält das Ergebnis",
          DBS.assistent_lies(w5)["erledigt"]["namen"].get("dateien") == 1 and app.ablauf_schritt == "struktur")
    app.ablauf_zurueck("struktur")
    check("Zurück: Schritt 2 wieder sichtbar (Ergebnis bleibt)", sichtbar() == ["namen"]
          and DBS.assistent_lies(w5)["schritt"] == "namen")
    app.ablauf_zeigen("uebrig")
    check("Klick in der Checkliste springt direkt", sichtbar() == ["uebrig"])
    blau = lambda k: str(k.cget("style")) == "Primaer.TButton"
    check("2. Code-Prüfung: nur ein blauer Knopf (Übriggebliebene: nichts offen -> „Weiter“)",
          blau(app.ablauf_unten["uebrig"][3]) != blau(app.nacharbeiten_knopf)
          and blau(app.ablauf_unten["duplikate"][3]) != blau(app.duplikate_knoepfe[0]))
    app.ablauf_ueberspringen("uebrig")
    check("Überspringen: Abschluss", app.ablauf_schritt == "ende" and sichtbar() == ["ende"])
    check("Abschluss nennt das Ergebnis", app.ablauf_ergebnis["namen"].cget("text") == "1 Datei umbenannt"
          and app.ablauf_ergebnis["duplikate"].cget("text") == "übersprungen")
    # Lauf mit Fehlern (nachgestellt: Protokoll mit 1 Eintrag, los() meldet 1 Fehler): Schritt bleibt, gelbes „!“
    vorher = DBS.letztes_log(w5)
    fake = J(DBS.ablage(w5), "Rueckgaengig_2099-01-01_00-00-00.csv")
    DBS.schreibe(fake, [{"Ordner": w5, "Alt": "x.jpg", "Neu": "y.jpg"}], DBS.RUECK_FELDER)
    DBS.LETZTES_ERGEBNIS = {"wurzel": os.path.abspath(w5), "dateien": 1, "fehler": 1, "leer": 0, "leer_nicht": 0}
    app.ablauf_zeigen("namen")
    app.ablauf_angewendet("namen", w5, vorher)
    check("… Schritt bleibt", app.ablauf_schritt == "namen")
    _info = app.ablauf_zeilen["namen"][4].cget("text")
    app.ablauf_zeigen("ende")
    check("2. Code-Prüfung: Lauf mit Fehlern -> blieb bei Schritt 2, Satz nennt die Fehler, in der Liste gelbes „!“",
          "1 Fehler" in _info and app.ablauf_zeilen["namen"][1].cget("text") == "!", (_info, app.ablauf_zeilen["namen"][1].cget("text")))
    os.remove(fake)
    DBS.assistent_abgleichen(w5)                             # nachgestellten Lauf wieder aus dem Stand nehmen
    DBS.assistent_erledigt(w5, "namen", {"dateien": 1}, log=os.path.basename(vorher), weiter=False)
    app.ablauf_zeigen("ende")
    S_ = sys.modules["gui_stil"]
    zeichen = {k: (w.cget("text"), str(w.cget("fg")).lower()) for k, w in app.ablauf_ergebnis_zeichen.items()}
    check("Schritt 474: Abschluss – Kopfzeile mit Summe, ✓ grün und fett bei Geändertem",
          app.ablauf_ergebnis_kopf.cget("text") == "1 Datei geändert, 0 Fehler"
          and zeichen["namen"] == ("✓", S_.GRUEN.lower()) and "bold" in str(app.ablauf_ergebnis["namen"].cget("font")),
          (app.ablauf_ergebnis_kopf.cget("text"), zeichen))
    check("… übersprungen: graues „–“, normale Schrift", zeichen["duplikate"] == ("–", S_.GRAU.lower())
          and "bold" not in str(app.ablauf_ergebnis["duplikate"].cget("font")), zeichen)
    art = app.ablauf_ergebnis_art
    check("… Fehler gelbes „!“, gefundene Duplikate blaues „●“, nichts zu tun „–“",
          art("namen", {"dateien": 2, "fehler": 1})[0] == "!" and art("duplikate", {"anzahl": 3})[:2] == ("●", S_.AKZENT)
          and art("struktur", {"nichts": True})[0] == "–" and art("leer", {"leer": 2})[0] == "✓")
    app.einsortier_tiefe.set("jahr"); app.leere_ordner_loeschen.set(False)
    app._ablauf_merken("uebrig", {"offen": 0})
    w6 = J(tempfile.mkdtemp(), "Fotos2"); os.makedirs(w6)
    app.vars["BILD_ORDNER"].set(w6)
    check("anderer Ordner: eigener Stand (Anfang)", app.ablauf_schritt == "duplikate")
    app.einsortier_tiefe.set("monat"); app.leere_ordner_loeschen.set(True)
    app.vars["BILD_ORDNER"].set(w5)
    check("zurück zum ersten Ordner: Schritt wieder da; Optionen bleiben wie gewählt (Schritt 544)", app.ablauf_schritt == "ende"
          and app.einsortier_tiefe.get() == "monat" and app.leere_ordner_loeschen.get() is True,
          (app.ablauf_schritt, app.einsortier_tiefe.get()))
    app.einsortier_tiefe.set("jahr"); app.leere_ordner_loeschen.set(False); app.ablauf_aktualisieren()
    check("Optionen links folgen der Auswahl", "Ordner: JJJJ" in app.ablauf_optionen.cget("text")
          and "– Leere Ordner löschen" in app.ablauf_optionen.cget("text"), app.ablauf_optionen.cget("text"))
    gestartet = []
    app._starte_aufgabe = lambda f, titel, nach_ende=None, **k: (gestartet.append(titel), f(), nach_ende and nach_ende())
    app._bereinigen_frage = lambda art, ordner, teile: (gestartet.append(art), True)[1]
    with contextlib.redirect_stdout(io.StringIO()):
        app.ablauf_alles_zurueck()
    check("„Alles rückgängig …“: fragt, nimmt zurück, Schritt 2", "alles" in gestartet and os.path.isfile(J(w5, "a (1).jpg"))
          and app.ablauf_schritt == "namen", (gestartet, sorted(os.listdir(w5))))
    meldungen.clear()
    app.ablauf_alles_zurueck()
    check("nichts mehr zurückzunehmen: Hinweis", any("nichts geändert" in m for m in meldungen), meldungen)
    app.setze_dateinamen_knoepfe("disabled")
    e, k = app.pfad_felder["BILD_ORDNER"]
    check("Schritt 468: während eines Laufs Bilderordner gesperrt (Feld und „Durchsuchen …“)",
          str(e.cget("state")) == "readonly" and str(k.cget("state")) == "disabled")
    app.setze_dateinamen_knoepfe("normal")
    check("… danach wieder frei", str(e.cget("state")) == "normal" and str(k.cget("state")) == "normal")
    app.ablauf_neu()
    check("Neu beginnen: Schritt 1", app.ablauf_schritt == "duplikate" and not os.path.isfile(DBS.assistent_datei(w5)))
    app._dateinamen_ordner()
    app.videos_einsortieren.set("eigener"); app._dateinamen_ordner()
    check("Umbenennen verschiebt nie Videos (auch bei „eigener Video-Ordner“)", DBS.VIDEOS_VERSCHIEBEN is False
          and DBS.VIDEO_ZIEL == "" and DBS.EINSORTIEREN_VIDEO_ZIEL)
    app.videos_einsortieren.set("monat")
    root.destroy()

(db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL) = alt
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
