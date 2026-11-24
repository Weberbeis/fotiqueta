# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft "Einstellungen ▾" der Oberfläche mit ECHTEM Fenster: Sichern, Laden, automatische Sicherung vor dem
# Zurücksetzen - eigene Synonyme dürfen dabei nie verloren gehen.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, json, time, glob, tempfile, importlib.util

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

spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
gui.lade_modelle = lambda url: []
antworten = []
ja = [True]
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), ja[0])[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))

EIGEN = "meinboot = Segelboot\nlieblingscafe = Café"
pf = os.path.join(tmp, "Foto_tagger", "gui_einstellungen.json")
os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["TAG_SYNONYME"].delete("1.0", "end"); app.vars["TAG_SYNONYME"].insert("1.0", EIGEN)
app.vars["BILD_ORDNER"].set(r"D:\Fotos")
fenster.update()

print("0) Reiter mit Rollbalken (Schritt 78)")
app.root.geometry("1324x640+-4000+0"); app.root.deiconify(); app.root.update()   # kurz außerhalb des Bildschirms zeigen
app.reiter.select(gui.REITER.index("Schlagwörter")); app._reiter_gewechselt(app.reiter); app.root.update()
app._teiler_anpassen(); app.root.update()
_r = app.roll_seiten["Schlagwörter"]
check("Jeder Reiter liegt in einer RollSeite", set(app.roll_seiten) == set(gui.REITER)
      and all(app.roll_seiten[n].inhalt is app.seiten[n] for n in gui.REITER))
check("Zu kleines Fenster: Rollbalken bei 'Schlagwörter'", _r.rollbar(),
      (_r.canvas.winfo_height(), _r.inhalt.winfo_reqheight()))
_r.canvas.yview_moveto(1.0); app.root.update()
check("Ganz nach unten gerollt: letzte Zeile sichtbar", abs(_r.canvas.yview()[1] - 1.0) < 0.001
      and _r.canvas.canvasy(_r.canvas.winfo_height()) >= _r.inhalt.winfo_reqheight() - 2, _r.canvas.yview())
app.reiter.select(gui.REITER.index("Metadaten schreiben")); app._reiter_gewechselt(app.reiter); app.root.update()
app._teiler_anpassen(); app.root.update()
check("Reiter, der passt: kein Rollbalken", not app.roll_seiten["Metadaten schreiben"].rollbar())
app.reiter.select(0); app._reiter_gewechselt(app.reiter); app.root.withdraw(); app.root.update()

print("0a) Fenster: Größe, Lage und Reiter werden gemerkt (Schritt 82)")
app.root.geometry("1324x700+-4000+0"); app.root.deiconify(); app.root.update()
app.reiter.select(gui.REITER.index("Gesichter")); app.root.update()
app.fenster_merken()
_merk = json.load(open(app.fenster_merker(), encoding="utf-8"))
check("Gemerkt: Reiter, Geometrie, nicht maximiert", _merk.get("reiter") == "Gesichter" and not _merk.get("maximiert")
      and gui.lies_geometrie(_merk.get("geometrie")) is not None, _merk)
app.reiter.select(0); app.fenster_platzieren(); app.root.update()
_g = gui.lies_geometrie(app.root.geometry())
_ber = gui.arbeitsbereich(app.root)
check("Beim Platzieren: letzter Reiter zurück, Fenster im Arbeitsbereich",
      app._reiter_name() == "Gesichter" and _g[0] >= _ber[0] and _g[1] >= _ber[1], (app._reiter_name(), _g, _ber))
os.remove(app.fenster_merker())
app.reiter.select(0); app.root.withdraw(); app.root.update()

print("0c) Reiter „Gesichter“ hat eine eigene Ausgabe (Schritt 86)")
app.root.geometry("1324x900+-4000+0"); app.root.deiconify(); app.root.update()
app.reiter.select(0); app._reiter_gewechselt(app.reiter); app.root.update()
app.schreibe("Ergebnis: Aktualisiert: 6 (Testzeile Lauf)")
app.reiter.select(gui.REITER.index("Gesichter")); app._reiter_gewechselt(app.reiter); app.root.update()
check("Im Reiter „Gesichter“: Lauf-Ausgabe ausgeblendet, eigene Ausgabe leer sichtbar",
      app.log_gesichter.winfo_ismapped() and not app.log_lauf.winfo_ismapped()
      and app.log_gesichter.get("1.0", "end").strip() == "")
app._ausgabe_fuer("gesichter"); app.schreibe("Gesichter: 7 Foto(s) untersucht (Testzeile)")
app.reiter.select(0); app._reiter_gewechselt(app.reiter); app.root.update()
check("Zurück im Tagging-Reiter: Lauf-Ausgabe wieder da, Gesichter-Zeile nicht darin",
      app.log_lauf.winfo_ismapped() and "Testzeile Lauf" in app.log_lauf.get("1.0", "end")
      and "Testzeile)" not in app.log_lauf.get("1.0", "end"))
app.reiter.select(gui.REITER.index("Gesichter")); app._reiter_gewechselt(app.reiter); app.root.update()
check("Gesichter-Ausgabe bleibt beim Hin- und Herwechseln erhalten",
      "Gesichter: 7 Foto(s)" in app.log_gesichter.get("1.0", "end"))
check("Rollbalken folgt der sichtbaren Ausgabe", str(app.ausgabe_balken.cget("command")).endswith("yview")
      and app.log_gesichter.cget("yscrollcommand") != "")
# Schritt 95: „Ordner bereinigen“/„Sicherungen“ mit eigener Ausgabe und eigener Fortschrittszeile
app.reiter.select(0); app._reiter_gewechselt(app.reiter); app.root.update()
app.fortschritt_text.configure(text="Fertig nach 5 s. Ergebnis: Lauf (Testzeile)")
app.reiter.select(gui.REITER.index("Ordner bereinigen")); app._reiter_gewechselt(app.reiter); app.root.update()
app._ausgabe_fuer("werkzeuge"); app.schreibe("Umbenannt: 9 | Fehler: 0 (Testzeile Bereinigen)")
app.fortschritt_text.configure(text="Fertig nach 0 s.  Umbenannt: 9 | Fehler: 0"); app.balken.configure(value=100)
app.reiter.select(0); app._reiter_gewechselt(app.reiter); app.root.update()
check("Zurück aus „Ordner bereinigen“: Umbenennen-Meldungen unten weg, Lauf-Ausgabe und -Fortschritt wieder da",
      app.log_lauf.winfo_ismapped() and "Testzeile Bereinigen" not in app.log_lauf.get("1.0", "end")
      and "Testzeile Lauf" in app.log_lauf.get("1.0", "end")
      and app.fortschritt_text.cget("text") == "Fertig nach 5 s. Ergebnis: Lauf (Testzeile)",
      (app.fortschritt_text.cget("text"),))
app.reiter.select(gui.REITER.index("Sicherungen")); app._reiter_gewechselt(app.reiter); app.root.update()
check("„Sicherungen“ zeigt dieselbe Werkzeug-Ausgabe samt ihrer Fortschrittszeile",
      app.ausgaben["werkzeuge"].winfo_ismapped() and "Testzeile Bereinigen" in app.ausgaben["werkzeuge"].get("1.0", "end")
      and "Umbenannt: 9" in app.fortschritt_text.cget("text"), app.fortschritt_text.cget("text"))
app._ausgabe_fuer("lauf")
for _w in app.ausgaben.values():
    _w.configure(state="normal"); _w.delete("1.0", "end"); _w.configure(state="disabled")
app.reiter.select(0); app._reiter_gewechselt(app.reiter); app.root.withdraw(); app.root.update()

print("0b) Eigene Synonyme: kleines Feld, Knopf „In Bibliothek übernehmen“ (Schritt 80)")
_feld = app.vars["TAG_SYNONYME"]
_feld_vorher = _feld.get("1.0", "end-1c")
check("Feld 'Eigene Synonyme' ist zweizeilig", int(_feld.cget("height")) == 2, _feld.cget("height"))
_bib_alt, ft.BIBLIOTHEK_ORDNER = ft.BIBLIOTHEK_ORDNER, tempfile.mkdtemp()
_frage, _info, _fehler = gui.messagebox.askyesno, gui.messagebox.showinfo, gui.messagebox.showerror
_meldungen = []
gui.messagebox.askyesno = lambda *a, **k: True
gui.messagebox.showinfo = lambda *a, **k: _meldungen.append(a[1])
gui.messagebox.showerror = lambda *a, **k: _meldungen.append("FEHLER " + a[1])
try:
    _feld.delete("1.0", "end"); _feld.insert("1.0", "falsch ohne Gleichheitszeichen")
    check("Fehlerhafte Zeile: nichts übernommen, Feld bleibt", app.synonyme_in_bibliothek() is None
          and _feld.get("1.0", "end").strip() and _meldungen[-1].startswith("FEHLER"), _meldungen[-1:])
    _feld.delete("1.0", "end"); _feld.insert("1.0", "homag = HOMAG\nhunde = Hund")
    check("Übernehmen schreibt 2 Einträge und leert das Feld", app.synonyme_in_bibliothek() == 2
          and _feld.get("1.0", "end").strip() == "", _meldungen[-1:])
    _datei = open(os.path.join(ft.BIBLIOTHEK_ORDNER, "Eigene_Synonyme.txt"), encoding="utf-8").read()
    check("Einträge stehen in Eigene_Synonyme.txt", "homag = HOMAG" in _datei and "hunde = Hund" in _datei)
    check("Leeres Feld: nur Hinweis", app.synonyme_in_bibliothek() is None)
finally:
    gui.messagebox.askyesno, gui.messagebox.showinfo, gui.messagebox.showerror = _frage, _info, _fehler
    ft.BIBLIOTHEK_ORDNER = _bib_alt
    ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    _feld.delete("1.0", "end"); _feld.insert("1.0", _feld_vorher)        # spätere Prüfungen brauchen den Inhalt
    gui.speichere_einstellungen(app.werte(), app.einstellungs_pfad)

print("1) Menü 'Einstellungen' oben im Fenster")
eintraege = [app.einstellungs_menue.entrycget(i, "label") for i in range(app.einstellungs_menue.index("end") + 1)
             if app.einstellungs_menue.type(i) == "command"]
check("Sichern, Laden, Sicherungen öffnen, Bibliotheken (ab Schritt 51), Desktop-Verknüpfung (Schritt 75), "
      "Zurücksetzen vorhanden",
      eintraege == ["Einstellungen sichern …", "Einstellungen laden …", "Automatische Sicherungen öffnen",
                    "Bibliotheken öffnen", "Desktop-Verknüpfung anlegen", "Alle Einstellungen zurücksetzen …"], eintraege)

print("2) Einstellungen sichern (in Datei)")
ziel = os.path.join(tmp, "Export", "meine.json")
gui.filedialog.asksaveasfilename = lambda **k: ziel
antworten.clear(); app.einstellungen_sichern()
daten = json.load(open(ziel, encoding="utf-8"))
check("Datei enthält eigene Synonyme", daten.get("TAG_SYNONYME") == EIGEN, daten.get("TAG_SYNONYME"))
check("Datei enthält Version und Zeitpunkt", daten.get("_foto_tagger") == ft.VERSION and "_gesichert" in daten)
check("Bestätigung mit Pfad", any(ziel in a for a in antworten), antworten)

print("3) Zurücksetzen sichert vorher automatisch")
ja[0] = True; antworten.clear()
app.standardwerte()
auto = sorted(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "Einstellungen_*.json")))
check("Automatische Sicherung angelegt", len(auto) == 1, auto)
check("Sicherung enthält eigene Synonyme", auto and json.load(open(auto[0], encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
check("Synonyme danach auf Standard", app.werte()["TAG_SYNONYME"] == gui.STANDARD["TAG_SYNONYME"])
check("Bilderordner bleibt", app.werte()["BILD_ORDNER"] == r"D:\Fotos")
check("Meldung nennt die Sicherung", any("gesichert in" in a and auto[0] in a for a in antworten), antworten)
ja[0] = False; antworten.clear()
app.vars["TAG_SYNONYME"].insert("end", "\nnochwas = Test")
app.standardwerte()
check("Abbrechen: nichts zurückgesetzt, keine neue Sicherung", "nochwas = Test" in app.werte()["TAG_SYNONYME"]
      and len(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "*.json"))) == 1)
ja[0] = True

print("4) Einstellungen laden")
app.vars["BILD_ORDNER"].set(r"E:\Andere")
antworten.clear()
check("Laden meldet Erfolg", app.einstellungen_laden(auto[0]) is True, antworten)
check("Eigene Synonyme wieder da", app.werte()["TAG_SYNONYME"] == EIGEN, app.werte()["TAG_SYNONYME"][:80])
check("Aktueller Bilderordner bleibt beim Laden", app.werte()["BILD_ORDNER"] == r"E:\Andere")
check("Geladenes sofort gespeichert", json.load(open(pf, encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
falsch = os.path.join(tmp, "falsch.json"); json.dump({"irgendwas": 1}, open(falsch, "w"))
antworten.clear()
check("Fremde Datei wird abgelehnt", app.einstellungen_laden(falsch) is False
      and any("keine Foto_tagger-Einstellungen" in a for a in antworten), antworten)
kaputt = os.path.join(tmp, "kaputt.json"); open(kaputt, "w").write("{nicht json")
antworten.clear()
check("Kaputte Datei wird abgelehnt", app.einstellungen_laden(kaputt) is False
      and any(a.startswith("FEHLER") for a in antworten), antworten)

print("5) Höchstzahl automatischer Sicherungen")
ordner = gui.auto_sicherungs_ordner(pf)
for i in range(gui.MAX_AUTO_SICHERUNGEN + 3):
    open(os.path.join(ordner, f"Einstellungen_2000-01-01_00-00-{i:02d}.json"), "w").write("{}")
gui.auto_sicherung(app.werte(), pf)
check(f"Höchstens {gui.MAX_AUTO_SICHERUNGEN} Sicherungen, die neueste bleibt",
      len(glob.glob(os.path.join(ordner, "Einstellungen_*.json"))) == gui.MAX_AUTO_SICHERUNGEN
      and not os.path.exists(os.path.join(ordner, "Einstellungen_2000-01-01_00-00-00.json")))

print("6) Neue Oberfläche (Schritt 51): Reiter nach Arbeitsablauf, Rahmen, Modus, Startleiste, Statuszeile")
check("Jedes Feld aus FELDER hat ein Eingabeelement", all(f[0] in app.vars for f in gui.FELDER),
      [f[0] for f in gui.FELDER if f[0] not in app.vars])
check("Jedes Feld gehört zu einem vorhandenen Reiter", all(f[4] in gui.REITER + ["oben"] for f in gui.FELDER),
      {f[4] for f in gui.FELDER} - set(gui.REITER + ["oben"]))
def rahmen(w):
    for k in w.winfo_children():
        yield from ([k] if isinstance(k, gui.ttk.LabelFrame) else []) + list(rahmen(k))
titel = [r.cget("text") for r in rahmen(app.reiter)]
check("Beschriftete Rahmen wie im Entwurf", all(t in titel for t in (
    "Modus & Umfang", "Welche Bilder überspringen?", "Ortsdaten (GPS & OpenStreetMap)", "Vorhandene Metadaten behandeln",
    "Datei- & Norm-Optionen", "Berichte", "Tag-Anzahl & Kontext", "Vokabular & eigene Listen", "digiKam-Integration",
    "Verbindung & Bildvorbereitung", "Inhaltliche KI-Regeln", "Modell-Parameter & Technik", "Sicherungs-Einstellungen",
    "Gesicherte Läufe & einzelne Fotos verwalten", "Dateinamen bereinigen", "Alte Berichte aufräumen")), titel)
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
check("Modus 'normal' aus den Schaltern", app.modus.get() == "normal", app.modus.get())
app.modus.set("vergleich"); app.root.update()
for w in rahmen(app.reiter):
    for k in w.winfo_children():
        if isinstance(k, gui.ttk.Radiobutton) and str(k.cget("value")) == "vergleich":
            k.invoke()
check("Auswahlknopf Vergleichsmodus setzt NUR_VERGLEICHEN", app.vars["NUR_VERGLEICHEN"].get() is True
      and app.vars["NUR_ANALYSIEREN"].get() is False)
app.vars["NUR_ANALYSIEREN"].set(True)
check("Geladene Einstellung (NUR_ANALYSIEREN) wählt 'Nur analysieren'", app.modus.get() == "analyse", app.modus.get())
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
sichtbar = {}
for i, name in enumerate(gui.REITER):
    app.reiter.select(i); app._startleiste_zeigen()
    sichtbar[name] = bool(app.start_leiste.winfo_manager())
check("Startleiste nur unter den vier Einstellungs-Reitern (nicht „Gesichter“, Schritt 98)",
      sichtbar == {n: n in gui.MIT_STARTLEISTE for n in gui.REITER}
      and gui.MIT_STARTLEISTE == ["Fotos taggen", "Metadaten schreiben", "Schlagwörter", "KI-Einstellungen"]
      and not sichtbar["Gesichter"], sichtbar)
app.aktualisiere_statuszeile("Bestandsaufnahme: 394 Bilder | Bereits getaggt (inkl. digiKam): 212 | Foto_tagger-Marker: 0 | Offen: 182")
app.aktualisiere_statuszeile("Modell: qwen3-vl-8b-instruct")
check("Statuszeile aus Bestandsaufnahme und Modell", [app.status_werte[k].cget("text").strip() for k in
      ("gesamt", "offen", "getaggt", "modell")] == ["394", "182", "212", "qwen3-vl-8b-instruct"])
app.aktualisiere_statuszeile("Bestand nach dem Lauf: 394 Bilder | Bereits getaggt (inkl. digiKam): 229 | Offen: 165")
check("Statuszeile am Laufende aus 'Bestand nach dem Lauf' (Schritt 54)", [app.status_werte[k].cget("text").strip()
      for k in ("gesamt", "offen", "getaggt")] == ["394", "165", "229"])
check("Einzahl/Mehrzahl statt 'Lauf/Läufe'", (gui.laeufe_text(1), gui.laeufe_text(3), gui.laeufe_text(2, dativ=True))
      == ("1 Lauf", "3 Läufe", "2 Läufen"))
werte_vorher = app.werte()
check("Werte der Oberfläche vollständig (Einstellungsschlüssel unverändert)",
      set(werte_vorher) == {f[0] for f in gui.FELDER}, set(werte_vorher) ^ {f[0] for f in gui.FELDER})

print("7) Schritt 52: Rückfrage zur Sicherung beim Start, Zusammenfassung am Laufende")
text, ohne = gui.sicherungs_hinweis_start(False, r"D:\Sicherung")
check("Ohne Sicherung: deutliche Warnung, Wiederherstellen NICHT möglich", ohne and "SICHERUNG IST AUS" in text
      and "NICHT möglich" in text, text)
text, ohne = gui.sicherungs_hinweis_start(True, r"D:\Sicherung")
check("Mit Sicherungsordner: Ort und 'rückgängig' genannt", not ohne and r"D:\Sicherung\Laeufe" in text
      and "rückgängig machen" in text, text)
text, ohne = gui.sicherungs_hinweis_start(True, "")
check("Sicherung ohne Ordner: *_original, einzelne Fotos", not ohne and "*_original" in text
      and "Einzelne Fotos" in text, text)
info = {"ergebnis": "Ergebnis: Aktualisiert: 12, Übersprungen: 3, Fehler KI: 1", "ansehen": 4, "gesichert": 12,
        "csv": r"D:\Fotos\Tagging_Auswertung_2026.csv"}
text, warnen = gui.zusammenfassung_lauf(info, "normal", True, "3 min")
check("Zusammenfassung: Dauer, Ergebnis, Bitte ansehen, Sicherung, CSV", all(s in text for s in (
    "Lauf beendet nach 3 min", "Aktualisiert: 12", "Bitte ansehen: 4 Foto(s)", "12 Foto(s) gesichert",
    "rückgängig machen", "Tagging_Auswertung_2026.csv")), text)
check("Fehler im Ergebnis -> Warnsymbol", warnen)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 5"}, "normal", False)
check("Ohne Sicherung: 'NICHT rückgängig' und Warnsymbol", warnen and "NICHT rückgängig" in text
      and "5 Foto(s)" in text, text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Vergleich: 19, Übersprungen: 2"}, "vergleich", False)
check("Vergleichsmodus: keine Fotos verändert, keine Warnung", not warnen and "keine Fotos verändert" in text, text)
text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Übersprungen: 7"}, "normal", True, gestoppt=True)
check("Nichts geändert, gestoppt", "kein Foto verändert" in text and "(gestoppt)" in text, text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Fehler KI: 5",
                                          "abbruch": "[Abbruch] 5 KI-Fehler in Folge - LM Studio/Modell prüfen"},
                                         "normal", True)
check("Abbruch erscheint in der Zusammenfassung", warnen and "[Abbruch]" in text, text)
meldungen, geoeffnet = [], []
def dialog_attrappe(eltern, text, optionen, **k):
    meldungen.append(("WARNUNG" if k.get("symbol") == "warning" else "INFO", k.get("kopf", "") + "\n\n" + text,
                      [o[0] for o in optionen], k.get("fokus")))
    wahl = [o[1] for o in optionen if o[0] == "Bericht öffnen"]   # Knopf "Bericht öffnen" (Schritt 69: nicht mehr
    return wahl[0] if wahl else optionen[0][1]                    #   der erste - davor "Problemfotos ansehen")
gui.waehle_knopf = dialog_attrappe
gui.oeffne = lambda p: geoeffnet.append(p)
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1]))
app.lauf_info, app.lauf_modus, app.lauf_sicherung_an, app.aufgabe_art = {}, "normal", True, "lauf"
for z in ["Lauf-Sicherung: 2 Bild(er) in D:\\S\\Laeufe\\x", "Ergebnis: Aktualisiert: 2, Übersprungen: 1",
          "Bitte ansehen (1):", "  a.jpg  -  möglicherweise unscharf",
          "CSV-Auswertung gespeichert unter: " + os.path.join(tmp_bericht := tempfile.mkdtemp(), "T.csv")]:
    app.merke_laufzeile(z)
open(os.path.join(tmp_bericht, "T.csv"), "w").close()
app.start_zeit = time.time()
app.lauf_beendet()
for _ in range(20):
    app.root.update(); time.sleep(0.02)
check("Nach dem Lauf erscheint die Zusammenfassung (mit OK zu bestätigen)", len(meldungen) == 1
      and meldungen[0][0] == "INFO" and "2 Foto(s) gesichert" in meldungen[0][1]
      and "Bitte ansehen: 1 Foto(s)" in meldungen[0][1], meldungen)
check("Knöpfe 'Problemfotos ansehen', 'Bericht öffnen' und 'OK' (OK vorausgewählt)", meldungen
      and meldungen[0][2] == ["Problemfotos ansehen", "Bericht öffnen", "OK"] and meldungen[0][3] == 2, meldungen)
check("'Bericht öffnen' öffnet den CSV-Bericht des Laufs", geoeffnet == [os.path.join(tmp_bericht, "T.csv")], geoeffnet)
meldungen.clear(); app.aufgabe_art = "aufgabe"; app.lauf_beendet()
for _ in range(10):
    app.root.update(); time.sleep(0.02)
check("Dateinamen-/Sicherungs-Aufgaben: keine Lauf-Zusammenfassung", not meldungen, meldungen)

print("8) Schritt 53: Nach dem Lauf herunterfahren (echter Befehl ersetzt - der Test fährt nichts herunter)")
befehle = []
gui.herunterfahren_planen = lambda s=gui.HERUNTERFAHREN_SEKUNDEN: befehle.append(("planen", s))
gui.herunterfahren_abbrechen = lambda: befehle.append(("abbrechen",))
check("Häkchen vorhanden, beim Start aus und nicht in den Einstellungen", app.herunterfahren.get() is False
      and "HERUNTERFAHREN" not in " ".join(app.werte()))
def lauf_ende(herunter, gestoppt=False):
    meldungen.clear(); befehle.clear()
    app.lauf_info = {"ergebnis": "Ergebnis: Aktualisiert: 3", "gesichert": 3}
    app.lauf_modus, app.lauf_sicherung_an, app.aufgabe_art = "normal", True, "lauf"
    app.herunterfahren.set(herunter); app.lauf_herunterfahren = herunter
    app.lauf.stopp_gewuenscht = gestoppt
    app.start_zeit = time.time()
    app.lauf_beendet()
    for _ in range(20):
        app.root.update(); time.sleep(0.02)
lauf_ende(True)
check("Normal beendet: Herunterfahren mit 120 s Vorwarnung geplant", befehle == [("planen", 120)], befehle)
check("... keine Zusammenfassung, die auf OK wartet", not meldungen, meldungen)
check("... Countdown-Fenster mit 'Herunterfahren abbrechen'", app.herunterfahren_fenster.winfo_exists()
      and app.herunterfahren_knopf.cget("text") == "Herunterfahren abbrechen")
check("... Häkchen danach wieder aus (gilt nur für einen Lauf)", app.herunterfahren.get() is False)
app.herunterfahren_knopf.invoke()
for _ in range(10):
    app.root.update(); time.sleep(0.02)
check("Abbrechen: 'shutdown /a', dann die Zusammenfassung", befehle == [("planen", 120), ("abbrechen",)]
      and len(meldungen) == 1, (befehle, meldungen))
lauf_ende(True, gestoppt=True)
check("Selbst gestoppt: NICHT herunterfahren, Zusammenfassung", not befehle and len(meldungen) == 1, (befehle, meldungen))
lauf_ende(False)
check("Ohne Häkchen: nicht herunterfahren", not befehle and len(meldungen) == 1, (befehle, meldungen))
app.lauf.stopp_gewuenscht = False

print("9) Schritt 58: Trenner zwischen Reitern und Ausgabe, Einklappen beim Lauf")
def warte_kurz(n=15):
    for _ in range(n):
        app.root.update(); time.sleep(0.02)
fenster.deiconify(); app.root.geometry("1200x900"); warte_kurz(30)
app.reiter.select(0); app._reiter_gewechselt(app.reiter); warte_kurz()
y_fotos, soll_fotos = app.teiler.sash_coord(0)[1], app._teiler_soll()
app.reiter.select(gui.REITER.index("Metadaten schreiben")); app._reiter_gewechselt(app.reiter); warte_kurz()
y_dn, soll_dn = app.teiler.sash_coord(0)[1], app._teiler_soll()
check("Oberer Teil so hoch wie der gewählte Reiter (je Reiter verschieden, kürzer als der höchste)",
      abs(y_fotos - soll_fotos) <= 3 and abs(y_dn - soll_dn) <= 3 and y_dn != y_fotos
      and y_fotos < app.reiter.winfo_reqheight(), (y_fotos, soll_fotos, y_dn, soll_dn, app.reiter.winfo_reqheight()))
check("Ausgabe bekommt den Platz unter dem Reiter", app.log.winfo_height() > 100, app.log.winfo_height())
check("Kein Doppelpfeil-Mauszeiger auf der ganzen Fläche (nur am Trenner)", str(app.teiler.cget("cursor")) == ""
      and str(app.teiler.cget("sashcursor")) != "", (app.teiler.cget("cursor"), app.teiler.cget("sashcursor")))
_y = app.teiler.sash_coord(0)[1] + 3
app.teiler.event_generate("<Motion>", x=200, y=_y); app.root.update()
_ueber = str(app.teiler.cget("cursor"))
app.log.event_generate("<Motion>", x=20, y=20); app.root.update()
check("Doppelpfeil über dem Trenner; Mausbewegung in der Ausgabe setzt ihn zurück (ohne 'Leave', Nachtrag 3)",
      _ueber != "" and str(app.teiler.cget("cursor")) == "", (_ueber, app.teiler.cget("cursor")))
app.reiter.select(0); app._reiter_gewechselt(app.reiter); warte_kurz()
app.teiler.sash_place(0, 0, 150); warte_kurz(); app._teiler_gezogen()
app.reiter.select(1); app._reiter_gewechselt(app.reiter); warte_kurz()
app.reiter.select(0); app._reiter_gewechselt(app.reiter); warte_kurz()
check("Gezogene Höhe wird je Reiter gemerkt", abs(app.teiler.sash_coord(0)[1] - 150) <= 2, app.teiler.sash_coord(0))
log_vorher = app.log.winfo_height()
app.einklapp_knopf.invoke(); warte_kurz()
check("'Einstellungen ausblenden': Reiter weg, Ausgabe größer, Knopftext wechselt", not app.einstellungen_sichtbar()
      and app.log.winfo_height() > log_vorher + 50 and "einblenden" in app.einklapp_knopf.cget("text"),
      (app.log.winfo_height(), log_vorher, app.einklapp_knopf.cget("text")))
app.einklapp_knopf.invoke(); warte_kurz()
check("'Einstellungen einblenden': Reiter wieder da, gemerkte Höhe", app.einstellungen_sichtbar()
      and abs(app.teiler.sash_coord(0)[1] - 150) <= 2 and "ausblenden" in app.einklapp_knopf.cget("text"),
      app.teiler.sash_coord(0))
app.automatisch_eingeklappt = True; app.einstellungen_umschalten(False)        # so wie in starten()
lauf_ende(False)
check("Laufende: automatisch eingeklappte Reiter kommen zurück", app.einstellungen_sichtbar()
      and not app.automatisch_eingeklappt)
app.einstellungen_umschalten(False); lauf_ende(False)
check("Selbst ausgeblendet (nicht vom Start): bleibt nach dem Lauf ausgeblendet", not app.einstellungen_sichtbar())
app.einstellungen_umschalten(True)

fenster.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
