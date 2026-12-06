# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Dateinamen" der Oberfläche mit ECHTEM Fenster (tkinter): Plan, Umbenennen, Rückgängig, Sperre.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, csv, json, time, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
db = gui.db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
ordner = os.path.join(tmp, "Fotos"); os.makedirs(os.path.join(ordner, "2020"))
for n in ("IMG_20200216_124109 (1).jpg", "Urlaub 001.JPG", "IMG_20251004_175527 1.jpg", "IMG_20251004_175527_1.jpg",
          "IMG_Y (# Name clash 2026-01-13 abc #).jpg", "IMG_Y.jpg", "Rechnung (1).pdf"):
    open(os.path.join(ordner, "2020", n), "w").write(n)
json.dump({"2020\\img_20200216_124109 (1).jpg": {"subject": ["Hund"], "tagslist": []}},
          open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
gui.lade_modelle = lambda url: []                       # kein LM Studio nötig
antworten = []
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))

pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": ordner}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["BILD_ORDNER"].set(ordner)
_ende = time.time() + 2                                  # Programmprüfung beim Start abwarten
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)

def warte(sek=30):
    ende = time.time() + sek
    while time.time() < ende:
        fenster.update()
        if not app.lauf.laeuft() and app.lauf.q.empty() and not getattr(app, "nach_ende", None):
            for _ in range(5):
                fenster.update(); time.sleep(0.05)
            if not app.lauf.laeuft():
                return True
        time.sleep(0.05)
    return False

def log():
    return app.log.get("1.0", "end")

def namen():
    return sorted(os.listdir(os.path.join(ordner, "2020")))

print("1) Reiter vorhanden")
check("Reiter 'Ordner bereinigen' in der Liste", "Ordner bereinigen" in gui.REITER)
check("Fünf Knöpfe im Reiter (mit 'Protokollordner öffnen') + drei für die Ordnerstruktur (Schritt 142, 263)",
      len(app.dateinamen_knoepfe) == 8 and app.dateinamen_knoepfe[4].cget("text") == "Protokollordner öffnen"
      and [k.cget("text") for k in app.dateinamen_knoepfe[5:]] == ["Struktur-Plan erstellen", "Plan öffnen",
                                                                    "Ordnerstruktur bauen"])
check("Schritt 105: Reihenfolge Plan erstellen, Plan öffnen, Plan ausführen, Rückgängig (ohne Nummern)",
      [k.cget("text") for k in app.dateinamen_knoepfe[:4]]
      == ["Plan erstellen", "Plan öffnen", "Plan ausführen", "Letzte Änderung rückgängig"],
      [k.cget("text") for k in app.dateinamen_knoepfe])
# Ausgabefenster muss in der Startgröße sichtbar sein (größere Reiter hatten es aus dem Fenster gedrückt)
fenster.deiconify(); fenster.update_idletasks()
_ende = time.time() + 1.5
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)
# Schritt 151: Protokoll unter „Fotos taggen“ 5 Zeilen (Nutzer 27.11.2026); mehr Platz mit „Optionen einklappen“
app.zeige_reiter("Fotos taggen"); fenster.update()
check("Ausgabefenster in Startgröße sichtbar (mind. 5 Zeilen)", app.log.winfo_ismapped()
      and app.log.winfo_height() >= 5 * gui.tkfont.Font(font=app.log.cget("font")).metrics("linespace"),
      f"{app.log.winfo_height()} px bei Fensterhöhe {fenster.winfo_height()}")
fenster.withdraw()

print("1b) Protokollordner öffnen (Schritt 57)")
geoeffnet = []
gui.oeffne = lambda p: geoeffnet.append(p)
antworten.clear(); app.dateinamen_protokolle_oeffnen()
check("Noch keine Protokolle: Hinweis, nichts geöffnet, nichts angelegt", not geoeffnet
      and any("noch keine Protokolle" in a for a in antworten) and not os.path.exists(db.PROTOKOLL_WURZEL), antworten)

print("1c) Schritt 158: Seite in Schritten 1-3 wie im Prototyp, Schritt 2 zeigt die übrig gebliebenen Dateien")
_titel = [w.titel for w in app.seiten["Ordner bereinigen"].winfo_children() if hasattr(w, "titel")]
check("Karten 1 Dateinamen, 2 Übrig gebliebene, 3 Ordnerstruktur, Rückgängig & Aufräumen",
      _titel == ["Dateinamen bereinigen", "Übrig gebliebene ansehen", "Ordnerstruktur bauen", "Rückgängig & Aufräumen"],
      _titel)
check("Hauptknöpfe blau: Plan erstellen, Struktur-Plan erstellen",
      [str(k.cget("style")) for k in app.dateinamen_knoepfe if k.cget("text") in ("Plan erstellen",
                                                                             "Struktur-Plan erstellen")]
      == ["Primaer.TButton", "Primaer.TButton"])
app.uebrig_zeigen()
check("Noch keine Liste: grauer Hinweis, kein Ordner angelegt", app.uebrig_stand() is None
      and "Noch keine Liste" in app.uebrig_schild.cget("text") and not os.path.exists(db.PROTOKOLL_WURZEL),
      app.uebrig_schild.cget("text"))
_ab = db.ablage(ordner)
# Schritt 205: gezählt werden nur noch vorhandene Dateien (nach Gruppe, Namen aus der Sprachdatei); alte Listen ohne
# Spalte „Art“ werden weiter verstanden
_uebrig_dateien = [os.path.join(ordner, f"_uebrig_{i}.jpg") for i in range(4)]
for _p in _uebrig_dateien:
    open(_p, "wb").close()
db.schreibe(os.path.join(_ab, "Nicht_umbenannt.csv"),
            [{"Ordner": ordner, "Datei": os.path.basename(p), "Grund": g} for p, g in
             zip(_uebrig_dateien, ["Serienbild", "Serienbild", "Live-Foto (IMG_1.MOV daneben)"])]
            + [{"Ordner": ordner, "Datei": "gibt_es_nicht.jpg", "Grund": "Serienbild"}], ["Ordner", "Datei", "Grund"])
app.uebrig_zeigen()
check("Liste mit 3 Dateien: oranges Schild mit Gründen (fehlende Datei zählt nicht)",
      app.uebrig_stand() == (3, {"serie": 2, "live": 1})
      and "3 Dateien übrig:  Serienbilder 2 · Live-Fotos 1" in app.uebrig_schild.cget("text")
      and app.uebrig_schild.cget("fg") == gui.WARN, (app.uebrig_stand(), app.uebrig_schild.cget("text")))
for _p in _uebrig_dateien:
    os.remove(_p)
db.schreibe(os.path.join(_ab, "Nicht_umbenannt.csv"), [], ["Ordner", "Datei", "Grund"])
app.uebrig_zeigen()
check("Leere Liste: grün „Nichts übrig“", "Nichts übrig" in app.uebrig_schild.cget("text")
      and app.uebrig_schild.cget("fg") == gui.GRUEN, app.uebrig_schild.cget("text"))
import shutil as _shu; _shu.rmtree(db.PROTOKOLL_WURZEL)
check("Zahl-Schild „Sicherungen“ zählt nur Läufe, die sich noch zurücknehmen lassen",
      gui.App.sicherungen_offen([{"zurueckgenommen": None, "laeuft": False}, {"zurueckgenommen": "2026-11-27 10:00"},
                                 {"laeuft": True}, {}]) == 2)

print("2) Plan erstellen - ändert nichts")
vorher = namen()
antworten.clear()
app.dateinamen_plan(); warte()
check("Plan im Protokollfenster angezeigt", "Umzubenennen: 3" in log(), log()[-400:])
check("Meldung mit Ergebnis nach dem Plan", any("Plan erstellt: 3" in a for a in antworten), antworten)
check("Sync-Konfliktkopie erwähnt", "Sync-Konfliktkopien" in log())
check("Dateien unverändert", namen() == vorher, namen())
check("Plan-Datei liegt im Protokoll-Ordner", os.path.isfile(db.plan_datei(ordner)))
geoeffnet.clear(); app.dateinamen_protokolle_oeffnen()
check("Protokollordner öffnen: Ordner dieses Bilderordners mit dem Plan", geoeffnet == [db.ablage(ordner)]
      and os.path.isfile(os.path.join(geoeffnet[0], "Umbenennungsplan.csv")), geoeffnet)
anderer = os.path.join(tmp, "Anderer"); os.makedirs(anderer)
app.vars["BILD_ORDNER"].set(anderer); geoeffnet.clear(); antworten.clear(); app.dateinamen_protokolle_oeffnen()
check("Anderer Ordner ohne Protokolle: gemeinsamer Ordner, kein leerer Unterordner angelegt",
      geoeffnet == [db.PROTOKOLL_WURZEL] and not os.path.exists(db.ablage(anderer, anlegen=False)), (geoeffnet, antworten))
app.vars["BILD_ORDNER"].set(ordner)

print("3) Umbenennen (Rückfrage bestätigt)")
# Schritt 93: zwei umzubenennende Fotos sind schon nach Gesichtern durchsucht, eines mit offener Entscheidung
_gd = os.path.join(gui.ft_gesichter.daten_ordner(), "ordner_" + gui.ft_gesichter.ordner_kennung(ordner))
os.makedirs(_gd, exist_ok=True)
json.dump({"fotos": {os.path.join("2020", "IMG_20200216_124109 (1).jpg"): {"mtime": 0, "ids": [1, 2]},
                     os.path.join("2020", "urlaub 001.jpg"): {"mtime": 0, "ids": [3]}}},
          open(os.path.join(_gd, "index.json"), "w", encoding="utf-8"))
json.dump({"entsch": {"2": {"a": "ignorieren"}}}, open(os.path.join(_gd, "entscheidungen.json"), "w", encoding="utf-8"))
check("Gesichter-Daten gezählt (auch Groß-/Kleinschreibung)", gui.ft_gesichter.betroffene_fotos(
    [os.path.join(ordner, "2020", n) for n in ("IMG_20200216_124109 (1).jpg", "Urlaub 001.JPG", "IMG_Y.jpg")]) == (2, 1))
antworten.clear()
app.dateinamen_umbenennen(); warte()
check("Rückfrage mit Anzahl gestellt", any("3 Dateien" in a for a in antworten), antworten)
check("Rückfrage warnt: Gesichter nicht berücksichtigt (2 Fotos, 1 mit offener Entscheidung)",
      any("ACHTUNG – Gesichter" in a and "2 dieser Fotos" in a and "Bei 1 Foto " in a for a in antworten), antworten)
import shutil as _sh; _sh.rmtree(_gd)
check("Ohne Gesichter-Daten kein Zusatz", gui.gesichter_hinweis_umbenennen(
    ordner, [{"Ordner": os.path.join(ordner, "2020"), "Alt": "IMG_Y.jpg", "Grund": ""}]) == "")
check("Umbenannt", namen() == sorted(["IMG_20200216_124109.jpg", "Urlaub_001.JPG", "IMG_20251004_175527_2.jpg",
                                       "IMG_20251004_175527_1.jpg", "IMG_Y (# Name clash 2026-01-13 abc #).jpg",
                                       "IMG_Y.jpg", "Rechnung (1).pdf"]), namen())
check("Ergebnis im Fenster", "Umbenannt: 3" in log(), log()[-300:])
check("Hinweis 'ohne Fehler abgeschlossen' vor der Zusammenfassung",
      "Umbenennen ohne Fehler abgeschlossen.\nUmbenannt: 3" in log(), log()[-300:])
_pos = app.log.search("Umbenannt: 3", "1.0")
_f = app.log.search("Fehler: 0", _pos)
_k = app.log.search("KI-Protokoll-Einträge", _pos)
check("Farben: Umbenannt grün, Fehler rot, Rest blau",
      "ok" in app.log.tag_names(_pos) and "fehler" in app.log.tag_names(_f) and "blau" in app.log.tag_names(_k),
      (app.log.tag_names(_pos), app.log.tag_names(_f), app.log.tag_names(_k)))
_t = gui.umbenennen_zusammenfassung("Umbenannt: 5 | Fehler: 2 | KI-Protokoll-Einträge umgestellt: 1",
                                    {"art": "vorgang_ergebnis", "vorgang": "umbenennen", "anzahl": 5, "fehler": 2,
                                     "rest": "KI-Protokoll-Einträge umgestellt: 1"})   # Schritt 211: Kennung
check("Mit Fehlern: roter Hinweis statt 'ohne Fehler'", _t and _t[0][0][1] == "fehler" and "2 Datei" in _t[0][0][0], _t)
check("Andere Zeilen unverändert", gui.umbenennen_zusammenfassung("Umzubenennen: 3 Bild-/Videodateien",
                                                                 {"art": "plan", "anzahl": 3}) is None
      and gui.umbenennen_zusammenfassung("Umbenannt: 5 | Fehler: 2") is None)   # ohne Kennung: kein Text-Raten
prot = json.load(open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), encoding="utf-8"))
check("KI-Protokoll umgestellt", "2020\\img_20200216_124109.jpg" in prot, list(prot))
check("Knöpfe danach wieder frei", all(str(k["state"]) == "normal" for k in app.dateinamen_knoepfe))

print("4) Sperre während eines Vorgangs")
app.lauf.thread = types.SimpleNamespace(is_alive=lambda: True)
antworten.clear()
app.dateinamen_plan()
check("Hinweis statt zweitem Vorgang", any("läuft gerade" in a for a in antworten), antworten)
app.lauf.thread = None

print("5) Rückgängig")
antworten.clear()
app.dateinamen_rueckgaengig(); warte()
check("Rückfrage gestellt", any("rückgängig" in a for a in antworten), antworten)
check("Alte Namen wiederhergestellt", namen() == vorher, namen())
prot = json.load(open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), encoding="utf-8"))
check("KI-Protokoll wiederhergestellt", "2020\\img_20200216_124109 (1).jpg" in prot, list(prot))
antworten.clear()
app.dateinamen_rueckgaengig()
check("Zweites Rückgängig: Hinweis, nichts zu tun", any("keine Änderung" in a for a in antworten), antworten)

print("6) Nichts zu tun")
for n in os.listdir(os.path.join(ordner, "2020")):
    os.remove(os.path.join(ordner, "2020", n))
open(os.path.join(ordner, "2020", "sauber.jpg"), "w").write("x")
antworten.clear()
app.dateinamen_umbenennen(); warte()
check("Meldung 'Nichts umzubenennen'", any("Nichts umzubenennen" in a for a in antworten), antworten)

print("7) CSV-Berichte von Fotiqueta bekommen ein '_' (Schritt 56)")
b = os.path.join(ordner, "2020")
for n in ("Tagging_Auswertung_2026-01-01_10-00-00.csv", "Tagging_Vergleich_2026-01-02_10-00-00_test.csv",
          "Modellvergleich_Uebersicht.csv", "Modellvergleich_Uebersicht_2026-01-03_10-00-00.csv",
          "Liste.csv", "Mein_Tagging_Auswertung_x.csv"):
    open(os.path.join(b, n), "w").write(n)
open(os.path.join(ordner, "Modellvergleich_Uebersicht.csv"), "w").write("alt")       # neue gibt es schon:
open(os.path.join(ordner, "_Modellvergleich_Uebersicht.csv"), "w").write("neu")      # -> nicht umbenennen
vorher = sorted(os.listdir(b))
check("Häkchen im Reiter, Standard an", app.berichte_voranstellen.get() is True)
check("Schritt 102: Häkchen „Videos verschieben“ vorhanden, Standard aus, wird an db übergeben",
      app.videos_verschieben.get() is False and (app.videos_verschieben.set(True), app._dateinamen_ordner(),
                                                 db.VIDEOS_VERSCHIEBEN)[2] is True)
app.videos_verschieben.set(False); app._dateinamen_ordner()
_u = gui.plan_umfang([{"Neu": "a.jpg"}, {"Neu": "..\\Videos\\x.avi"}, {"Neu": "..\\Videos\\y.ts"}])
check("Schritt 104: Planumfang nennt Umbenennen und Verschieben getrennt", "1 Datei wird umbenannt" in _u
      and "2 Videos werden in den Ordner „Videos“ VERSCHOBEN" in _u, _u)
app.berichte_voranstellen.set(False)
antworten.clear(); app.dateinamen_umbenennen(); warte()
check("Häkchen aus: Berichte bleiben", sorted(os.listdir(b)) == vorher and any("Nichts umzubenennen" in a for a in antworten),
      (os.listdir(b), antworten))
app.berichte_voranstellen.set(True)
antworten.clear(); app.dateinamen_plan(); warte()
check("Plan nennt die Berichte getrennt", "0 Bild-/Videodateien und 4 Berichte" in log(), log()[-500:])
check("Hinweis: Übersicht mit '_' gibt es schon", "_Modellvergleich_Uebersicht.csv“ gibt es schon" in log(), log()[-500:])
antworten.clear(); app.dateinamen_umbenennen(); warte()
check("Vier Berichte mit '_', andere CSV unverändert", sorted(os.listdir(b)) == sorted([
    "_Tagging_Auswertung_2026-01-01_10-00-00.csv", "_Tagging_Vergleich_2026-01-02_10-00-00_test.csv",
    "_Modellvergleich_Uebersicht.csv", "_Modellvergleich_Uebersicht_2026-01-03_10-00-00.csv",
    "Liste.csv", "Mein_Tagging_Auswertung_x.csv", "sauber.jpg"]), sorted(os.listdir(b)))
check("Bei Namensgleichheit nichts umbenannt", open(os.path.join(ordner, "Modellvergleich_Uebersicht.csv")).read() == "alt"
      and open(os.path.join(ordner, "_Modellvergleich_Uebersicht.csv")).read() == "neu")
check("Fotiqueta liest alte und neue Auswertungen", len(ft.alte_auswertungen(ordner)) == 1
      and ft.alte_auswertungen(ordner)[0].endswith("_Tagging_Auswertung_2026-01-01_10-00-00.csv"), ft.alte_auswertungen(ordner))
antworten.clear(); app.dateinamen_rueckgaengig(); warte()
check("Rückgängig stellt die alten Namen wieder her", sorted(os.listdir(b)) == vorher, sorted(os.listdir(b)))

print("8) Alte Berichte aufräumen (Schritt 63; Papierkorb ersetzt - der Test verschiebt nichts in den echten)")
check("Reiter heißt 'Ordner bereinigen', ganz rechts", gui.REITER[-1] == "Ordner bereinigen")
bo = os.path.join(tmp, "Berichte"); u = os.path.join(bo, "Urlaub"); os.makedirs(u)
def bericht(ordner, name, zeilen=()):
    with open(os.path.join(ordner, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Status", "Vollstaendiger_Pfad", "Gesamte_Bereinigte_Tags"], delimiter=";")
        w.writeheader(); w.writerows(zeilen)
foto_alt = os.path.join(u, "alt.jpg"); open(foto_alt, "w").write("x")       # Foto ohne Protokolleintrag
foto_neu = os.path.join(bo, "neu.jpg"); open(foto_neu, "w").write("x")      # Foto mit Protokolleintrag
json.dump({"neu.jpg": {"subject": ["Hund"]}}, open(os.path.join(bo, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
bericht(bo, "Tagging_Auswertung_2026-01-01_10-00-00.csv", [{"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_neu}])
bericht(bo, "_Tagging_Auswertung_2026-02-01_10-00-00.csv", [{"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_neu}])
bericht(bo, "_Tagging_Auswertung_2026-03-01_10-00-00.csv")
bericht(bo, "_Tagging_Vergleich_2026-03-02_10-00-00_test.csv")
bericht(bo, "_Modellvergleich_Uebersicht.csv"); bericht(bo, "_Modellvergleich_Uebersicht_2026-03-03_10-00-00.csv")
bericht(bo, "Liste.csv")
bericht(u, "Tagging_Auswertung_2025-01-01_10-00-00.csv", [{"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_alt}])
bericht(u, "_Tagging_Auswertung_2026-01-05_10-00-00.csv")
weg, bleibt = db.plane_berichte(bo)
weg_n = sorted(z["Datei"] for z in weg); bleibt_n = {z["Datei"]: z["Grund"] for z in bleibt}
check("Ältere Auswertungen (alter und neuer Name), Vergleichs-CSV und Übersicht-Kopie kommen weg",
      weg_n == sorted(["Tagging_Auswertung_2026-01-01_10-00-00.csv", "_Tagging_Auswertung_2026-02-01_10-00-00.csv",
                       "_Tagging_Vergleich_2026-03-02_10-00-00_test.csv",
                       "_Modellvergleich_Uebersicht_2026-03-03_10-00-00.csv"]), weg_n)
check("Neuester Bericht je Ordner bleibt; Übersicht, Protokoll und fremde CSV werden nicht angefasst",
      "_Tagging_Auswertung_2026-03-01_10-00-00.csv" in bleibt_n and "_Tagging_Auswertung_2026-01-05_10-00-00.csv" in bleibt_n
      and not any(n in weg_n + list(bleibt_n) for n in ("_Modellvergleich_Uebersicht.csv", "Liste.csv")), bleibt_n)
check("Älterer Bericht bleibt, solange er KI-Tags eines Fotos ohne Protokolleintrag enthält",
      "kein KI-Protokoll kennt" in bleibt_n.get("Tagging_Auswertung_2025-01-01_10-00-00.csv", ""), bleibt_n)
neu_mod = os.path.join(u, "_Tagging_Auswertung_2025-06-01_10-00-00.csv")
with open(neu_mod, "w", encoding="utf-8-sig", newline="") as f:              # Bericht ab V26.11.20 (Spalte Modell)
    w = csv.DictWriter(f, fieldnames=["Status", "Vollstaendiger_Pfad", "Modell"], delimiter=";")
    w.writeheader(); w.writerow({"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_alt, "Modell": "m"})
check("Bericht ab V26.11.20 mit Protokoll im Ordner darüber: nicht mehr geschützt (z. B. nach 'Lauf rückgängig')",
      "_Tagging_Auswertung_2025-06-01_10-00-00.csv" in [z["Datei"] for z in db.plane_berichte(bo)[0]])
os.remove(neu_mod)
os.remove(foto_alt)
check("... aber nicht mehr, wenn es das Foto nicht mehr gibt",
      "Tagging_Auswertung_2025-01-01_10-00-00.csv" in [z["Datei"] for z in db.plane_berichte(bo)[0]])
open(foto_alt, "w").write("x")
open(os.path.join(bo, "Fotiqueta_KI_Tags.json.journal"), "w").write("")
check("Offenes Journal: ältere Auswertungen bleiben (Inhalt des Protokolls unsicher)",
      not any(AUS in z["Datei"] for z in db.plane_berichte(bo)[0] for AUS in ("Auswertung",)), db.plane_berichte(bo)[0])
os.remove(os.path.join(bo, "Fotiqueta_KI_Tags.json.journal"))
papierkorb = []
db.in_papierkorb = lambda p: (papierkorb.append(os.path.basename(p)), os.remove(p))
app.vars["BILD_ORDNER"].set(bo); antworten.clear(); papierkorb.clear()
app.berichte_aufraeumen(); warte()
check("Oberfläche: Plan im Fenster, Rückfrage mit Anzahl, dann in den Papierkorb",
      any("4 alte Berichte" in a for a in antworten)   # Schritt 217: echte Mehrzahl
      and sorted(papierkorb) == weg_n, (papierkorb, antworten, log()[-400:]))
check("Abschlusszeile 'Gelöscht: 4 | Fehler: 0' und farbig ohne Fehler", "Löschen ohne Fehler abgeschlossen.\nGelöscht: 4" in log(),
      log()[-300:])
antworten.clear(); app.berichte_aufraeumen(); warte()
check("Danach: nichts mehr aufzuräumen", any("Keine alten Berichte" in a for a in antworten), antworten)
check("Knopf gesperrt/frei wie die anderen", all(str(k["state"]) == "normal" for k in app.berichte_knoepfe))
app.vars["BILD_ORDNER"].set(ordner)

fenster.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
