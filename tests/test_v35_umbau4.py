# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Umbau-Schritt 4 (Schritt 160): „ALLE vorhandenen Tags ersetzen“ nur mit Sicherungsordner, Tag-Editor zeigt GPS 0,0 als
# „ohne GPS“, Knopf „Geschützte in Bibliothek übernehmen“, Synonyme „palms“/„palm tree“, und beim Beenden bleibt nichts
# offen (eigene Fenster zu, laufende ExifTool-Prozesse beendet).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, subprocess, importlib.util, time, json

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
import ft_tageditor, ft_exiftool, gui_gesichter

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Tag-Editor: GPS 0,0 gilt als „ohne GPS“")
check("0, 0 = ohne GPS", not ft_tageditor._editor_hat_gps({"GPSLatitude": 0, "GPSLongitude": 0}))
check("0.0, 0.0 (Text) = ohne GPS", not ft_tageditor._editor_hat_gps({"GPSLatitude": "0.0", "GPSLongitude": "0.0"}))
check("Echte Koordinaten = mit GPS", ft_tageditor._editor_hat_gps({"GPSLatitude": 48.3, "GPSLongitude": 13.4}))
check("Fehlend = ohne GPS", not ft_tageditor._editor_hat_gps({}))
check("editor_info übernimmt das", ft_tageditor.editor_info({"GPSLatitude": 0, "GPSLongitude": 0})["gps"] is False)

print("2) Synonyme „palms“ und „palm tree“ = Palme (Bibliothek-Stand 23)")
check("palm/palms/palm tree(s) -> Palme", all(ft.EINGEBAUTE_SYNONYME.get(k) == "Palme"
                                            for k in ("palm", "palms", "palm tree", "palm trees")))
check("Bibliothek-Stand mindestens 23 (bestehende Bibliotheken bekommen die neuen Einträge)", ft.BIBLIOTHEK_STAND >= 23)

print("3) Beim Beenden: laufende ExifTool-Prozesse werden beendet")
proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
ft_exiftool.LAUFENDE.add(proc)
try:
    n = ft.beende_alle()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass
    check("beende_alle beendet laufende Prozesse", n >= 1 and proc.poll() is not None, (n, proc.poll()))
finally:
    ft_exiftool.LAUFENDE.discard(proc)
    if proc.poll() is None:
        proc.kill()
check("Nach einem normalen Aufruf ist keiner mehr gemerkt", not ft_exiftool.LAUFENDE, ft_exiftool.LAUFENDE)

# --- Oberfläche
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
except Exception as e:
    print(f"Oberfläche ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
tmp = tempfile.mkdtemp()
gui.lade_modelle = lambda url: []
antworten = []
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showwarning = lambda *a, **k: antworten.append("WARNUNG: " + (a[1] if len(a) > 1 else ""))
pf = os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json")
os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()

print("4) „ALLE vorhandenen Tags ersetzen“ nur mit Sicherungsordner")
_haken = app.feld_widgets["ALLE_TAGS_ERSETZEN"][1][-1]
app.vars["SICHERUNG_ORDNER"].set(""); fenster.update()
check("Ohne Sicherungsordner: Häkchen ausgegraut, roter Hinweis",
      _haken.instate(["disabled"]) and "Nur mit Sicherungsordner" in app.alle_tags_hinweis.cget("text")
      and str(app.alle_tags_hinweis.cget("foreground")) == gui.ROT, app.alle_tags_hinweis.cget("text"))
check("… die Modus-Zeile sagt dabei NICHT „wirken in diesem Modus nicht“",
      "wirken in diesem Modus nicht" not in app.modus_info.cget("text"), app.modus_info.cget("text"))
app.vars["SICHERUNG_ORDNER"].set(os.path.join(tmp, "Sicherung")); fenster.update()
check("Mit Sicherungsordner: Häkchen bedienbar, grauer Tipp", not _haken.instate(["disabled"])
      and "Start nur mit Sicherungsordner" in app.alle_tags_hinweis.cget("text"))
# Start-Prüfung: Häkchen an, Sicherungsordner leer -> kein Lauf, Rückfrage mit Weg zu „Sicherungen“
bilder = os.path.join(tmp, "Bilder"); os.makedirs(bilder)
app.vars["BILD_ORDNER"].set(bilder)
app.vars["ALLE_TAGS_ERSETZEN"].set(True)
app.vars["SICHERUNG_ORDNER"].set("")
app.setze_modus("normal")
gui.finde_exiftool = lambda ordner="": ("exiftool.exe", "13.64")
antworten.clear()
app.starten(); fenster.update()
check("Start ohne Sicherungsordner: abgelehnt, Rückfrage nennt den Grund, kein Lauf",
      not app.lauf.laeuft() and any("nur" in a and "Sicherungsordner" in a for a in antworten), antworten)
check("… und wechselt (Antwort „Ja“) zu „Sicherungen“", app.aktive_seite == "sicherungen", app.aktive_seite)
app.vars["ALLE_TAGS_ERSETZEN"].set(False)

print("5) „Geschützte in Bibliothek übernehmen“")
bib = os.path.join(tmp, "Bibliotheken"); os.makedirs(bib)
alt_bib = ft.BIBLIOTHEK_ORDNER
ft.BIBLIOTHEK_ORDNER = bib
try:
    check("Knopf „In Bibliothek übernehmen“ direkt unter dem Feld „Geschützte Tags“",
          app.geschuetzte_knopf.cget("text") == "In Bibliothek übernehmen"
          and app.geschuetzte_knopf.master.grid_info()["column"] == app.vars["GESCHUETZTE_TAGS"].grid_info()["column"]
          and app.synonyme_knopf.master.grid_info()["column"] == app.vars["TAG_SYNONYME"].grid_info()["column"])
    app.zeige_reiter("Schlagwörter")
    fenster.update()
    _rechts = lambda w: w.winfo_rootx() + w.winfo_width()
    # Schritt 267: unter JEDEM Feld „Datei öffnen“ + „In Bibliothek übernehmen“ rechtsbündig, „Bibliotheken: …
    # [Bibliotheken öffnen]“ darunter über die ganze Breite
    _paare = ((app.unerwuenschte_knopf, "UNERWUENSCHTE_TAGS", "unerwuenscht"),
              (app.synonyme_knopf, "TAG_SYNONYME", "eigene"), (app.geschuetzte_knopf, "GESCHUETZTE_TAGS", "geschuetzt"))
    check("Alle drei „In Bibliothek übernehmen“ rechtsbündig unter ihrem Feld (Nutzer: „das sollte gleich sein“)",
          all(abs(_rechts(k) - _rechts(app.vars[f])) <= 2 for k, f, _a in _paare)
          and all(k.cget("text") == "In Bibliothek übernehmen" for k, _f, _a in _paare),
          [(_rechts(k), _rechts(app.vars[f])) for k, f, _a in _paare])
    check("„Datei öffnen“ links daneben in derselben Zeile, unter jedem Feld",
          all(app.datei_knoepfe[a].cget("text") == "Datei öffnen"
              and app.datei_knoepfe[a].winfo_rooty() == k.winfo_rooty()
              and _rechts(app.datei_knoepfe[a]) < k.winfo_rootx() for k, _f, a in _paare))
    _karte = app.geschuetzte_knopf.master.master
    _kopf = _karte.bibliotheks_kopf
    check("„Bibliotheken: … [Bibliotheken öffnen]“ rechts in der Titelzeile der Karte (passt in die Startgröße)",
          _kopf.oeffnen_knopf.cget("text") == "Bibliotheken öffnen"
          and abs(_rechts(_kopf.oeffnen_knopf) - _rechts(app.vars["GESCHUETZTE_TAGS"])) <= 4
          and _kopf.oeffnen_knopf.winfo_rooty() < app.vars["UNERWUENSCHTE_TAGS"].winfo_rooty()
          and _kopf.winfo_children()[0].cget("text") == _karte.cget("text"),
          (_rechts(_kopf.oeffnen_knopf), _rechts(app.vars["GESCHUETZTE_TAGS"])))
    _geoeffnet = []
    _alt_oeffne = sys.modules["gui_system"].oeffne
    sys.modules["gui_system"].oeffne = _geoeffnet.append
    try:
        for a, name in (("unerwuenscht", "Unerwuenschte_Tags.txt"), ("eigene", "Eigene_Synonyme.txt"),
                        ("geschuetzt", "Geschuetzte_Tags.txt")):
            app.datei_knoepfe[a].invoke()
            check(f"„Datei öffnen“ öffnet {name} der Tag-Sprache (vorher angelegt)",
                  _geoeffnet and _geoeffnet[-1] == os.path.join(bib, "de", name) and os.path.isfile(_geoeffnet[-1]),
                  _geoeffnet)
    finally:
        sys.modules["gui_system"].oeffne = _alt_oeffne
    app.vars["UNERWUENSCHTE_TAGS"].delete("1.0", "end")
    app.vars["UNERWUENSCHTE_TAGS"].insert("1.0", "Alter, Datenverarbeitung")
    antworten.clear()
    n = app.unerwuenschte_in_bibliothek()
    inhalt = open(os.path.join(bib, "de", "Unerwuenschte_Tags.txt"), encoding="utf-8-sig").read()
    check("Unerwünschte: 2 Tags in die Bibliothek, Feld leer, Rückfrage nennt die Datei",
          n == 2 and "\nAlter\n" in inhalt and "\nDatenverarbeitung\n" in inhalt
          and not app.vars["UNERWUENSCHTE_TAGS"].get("1.0", "end").strip()
          and any("Unerwuenschte_Tags.txt" in a for a in antworten), (n, antworten))
    check("… und wirkt sofort (ohne Neustart)", "alter" in ft.unerwuenscht() and "datenverarbeitung" in ft.unerwuenscht())
    app.vars["UNERWUENSCHTE_TAGS"].insert("1.0", "alter, Wasserwesen")
    antworten.clear()
    n = app.unerwuenschte_in_bibliothek()
    check("Unerwünschte: schon vorhandener Tag nicht doppelt", n == 1 and open(
        os.path.join(bib, "de", "Unerwuenschte_Tags.txt"), encoding="utf-8-sig").read().lower().count("\nalter\n") == 1
          and any("(1 stand dort schon)" in a for a in antworten), antworten)

    print("5a) Schritt 267: KI-Regeln – „Datei öffnen“ + „In Bibliothek übernehmen“ wie unter „Schlagwörter“")
    app.zeige_reiter("KI-Einstellungen")
    fenster.update()
    check("Regeln: beide Knöpfe rechtsbündig unter dem Feld, „Bibliotheken öffnen“ darunter",
          app.regeln_knopf.cget("text") == "In Bibliothek übernehmen"
          and abs(_rechts(app.regeln_knopf) - _rechts(app.vars["PROMPT_REGELN"])) <= 2
          and app.datei_knoepfe["ki_regeln"].winfo_rooty() == app.regeln_knopf.winfo_rooty()
          and app.regeln_knopf.master.master.bibliotheks_kopf.oeffnen_knopf.winfo_ismapped(),
          (_rechts(app.regeln_knopf), _rechts(app.vars["PROMPT_REGELN"])))
    sys.modules["gui_system"].oeffne = _geoeffnet.append
    try:
        app.datei_knoepfe["ki_regeln"].invoke()
    finally:
        sys.modules["gui_system"].oeffne = _alt_oeffne
    check("„Datei öffnen“ öffnet KI_Regeln.txt (vorher angelegt)",
          _geoeffnet[-1] == os.path.join(bib, "de", "KI_Regeln.txt") and os.path.isfile(_geoeffnet[-1]), _geoeffnet)
    app.vars["PROMPT_REGELN"].delete("1.0", "end")
    app.vars["PROMPT_REGELN"].insert("1.0", "Keine Altersangaben, auch nicht bei Tieren\nMarken nur, wenn lesbar, z. B. Logo")
    antworten.clear()
    n = app.regeln_in_bibliothek()
    inhalt = open(os.path.join(bib, "de", "KI_Regeln.txt"), encoding="utf-8-sig").read()
    check("Regeln: 2 Zeilen übernommen (Kommas bleiben in der Regel), Feld leer",
          n == 2 and "\nKeine Altersangaben, auch nicht bei Tieren\n" in inhalt
          and "\nMarken nur, wenn lesbar, z. B. Logo\n" in inhalt
          and not app.vars["PROMPT_REGELN"].get("1.0", "end").strip(), (n, antworten))
    check("… und gehen sofort an die KI", "Keine Altersangaben, auch nicht bei Tieren" in ft.ki_regeln())
    app.vars["PROMPT_REGELN"].insert("1.0", "Keine Altersangaben, auch nicht bei Tieren")
    antworten.clear()
    check("Regeln: schon vorhandene nicht doppelt", app.regeln_in_bibliothek() == 0
          and open(os.path.join(bib, "de", "KI_Regeln.txt"), encoding="utf-8-sig").read().count("Keine Altersangaben") == 1
          and any("(1 stand dort schon)" in a for a in antworten), antworten)
    app.zeige_reiter("Schlagwörter")
    app.vars["GESCHUETZTE_TAGS"].delete("1.0", "end")
    antworten.clear()
    check("Leeres Feld: nur Hinweis", app.geschuetzte_in_bibliothek() is None
          and any("nichts zum Übernehmen" in a for a in antworten), antworten)
    app.vars["GESCHUETZTE_TAGS"].insert("1.0", "Firmenfeier, Messe")
    n = app.geschuetzte_in_bibliothek()
    inhalt = open(os.path.join(bib, "de", "Geschuetzte_Tags.txt"), encoding="utf-8-sig").read()   # Schritt 236
    check("2 Tags übernommen, Feld leer", n == 2 and "Firmenfeier" in inhalt and "Messe" in inhalt
          and not app.vars["GESCHUETZTE_TAGS"].get("1.0", "end").strip(), (n, inhalt))
    app.vars["GESCHUETZTE_TAGS"].insert("1.0", "Messe, Dienstreise")
    antworten.clear()
    n = app.geschuetzte_in_bibliothek()
    check("Schon vorhandener Tag wird nicht doppelt eingetragen", n == 1
          and open(os.path.join(bib, "de", "Geschuetzte_Tags.txt"), encoding="utf-8-sig").read().lower().count("messe") == 1
          and any("(1 stand dort schon)" in a for a in antworten), antworten)
finally:
    ft.BIBLIOTHEK_ORDNER = alt_bib

print("5b) Tag-Editor: Fotos | Ordnerbaum | Bearbeiten (Nutzer: „Nebeneinander rechts“), Platz geht an die Fotos")
app.vars["BILD_ORDNER"].set(bilder)
app.tageditor_oeffnen(); fenster.update()
te = app.tageditor_fenster
pw = te.bereiche[0].master
_reihe = [str(p) for p in pw.panes()]
check("Reihenfolge der Bereiche: Ordnerbaum ganz links, Fotos, Bearbeiten (Schritt 177)",
      _reihe == [str(b) for b in te.bereiche] and str(te.baum).startswith(str(te.bereiche[0]))
      and str(te.b_schreiben).startswith(str(te.bereiche[2])), _reihe)
check("Nur der Fotobereich wächst (Gewichte 0/1/0)",
      [int(pw.pane(b, "weight")) for b in te.bereiche] == [0, 1, 0])
te.fenster.state("normal"); te.fenster.geometry("1000x620"); fenster.update(); fenster.update_idletasks()
_og, _bg = te.ort_rahmen, te.beschr.master
check("Kleines Fenster: „Ort der Auswahl“ und Beschreibung voll sichtbar, die Tagliste schrumpft (kein schwarzer Balken)",
      _og.winfo_height() >= _og.winfo_reqheight() and _bg.winfo_height() >= _bg.winfo_reqheight()
      and te.tags_rahmen.winfo_height() < te.tags_rahmen.winfo_reqheight(),
      (_og.winfo_height(), _og.winfo_reqheight(), te.tags_rahmen.winfo_height(), te.tags_rahmen.winfo_reqheight()))
check("Reihenfolge rechts: Tags über Beschreibung über Ort",
      te.tags_rahmen.winfo_y() < _bg.winfo_y() < _og.winfo_y())
# Schritt 169: MIT Vorschaubild (ein Foto markiert) - die Vorschau ist nur so hoch, wie Platz ist
_zeile = te.tag_chips.zeile                 # Schritt 298: Tags als Chips - eine Chip-Zeile
for _geo in ("1000x620", "1300x820", "1500x1000"):
    te.fenster.geometry(_geo); fenster.update(); fenster.update_idletasks()
    _h = te._vorschau_hoehe()
    _bild = tk.PhotoImage(width=440, height=max(_h, 1))
    te.vorschau.configure(image=_bild if _h else ""); fenster.update(); fenster.update_idletasks()
    check(f"{_geo} mit Vorschau ({_h} px): Ort und Beschreibung voll, Vorschau höchstens {te.VORSCHAU[1]} px"
          + ("" if _geo == "1000x620" else ", Tags mindestens 3 Zeilen"),
          _og.winfo_height() >= _og.winfo_reqheight() and _bg.winfo_height() >= _bg.winfo_reqheight()
          and _h <= te.VORSCHAU[1] and (_geo == "1000x620" or te.tag_chips.winfo_height() >= 3 * _zeile),
          (_h, _og.winfo_height(), _og.winfo_reqheight(), te.tag_chips.winfo_height(), _zeile))
te.vorschau.configure(image="")
# Schritt 171: Tag-Editor schließen -> Hauptfenster kommt nach vorne (auch aus der Taskleiste)
fenster.iconify(); fenster.update()
te.zerstoeren(); fenster.update()
check("Tag-Editor geschlossen: Hauptfenster wiederhergestellt und vorne", fenster.state() == "normal"
      and not te.fenster.winfo_exists(), fenster.state())

print("5c) Zahl-Schild „Gesichter“ wird aufgefrischt (Schritt 162)")
_aufrufe = []
_alt_status = app.gesichter_status_zeigen
app.gesichter_status_zeigen = lambda **k: _aufrufe.append(k.get("erzwingen", False))
app.vars["BILD_ORDNER"].set(bilder + "x"); app.vars["BILD_ORDNER"].set(bilder)
_ende = time.time() + 1.5
while time.time() < _ende:                       # ganze Wartezeit zählen (Doppelte würden auffallen)
    fenster.update(); time.sleep(0.05)
check("Anderer Bilderordner: Stand neu ermittelt (einmal, nach kurzer Pause)", len(_aufrufe) == 1, _aufrufe)
_aufrufe.clear()
# Schritt 175: Tippen - nach einer kurzen Pause genau EINMAL (nicht erst beim Verlassen des Felds: ein Klick auf die
# eigenen Knöpfe verlässt es nicht, „Namen lernen“ blieb sonst gesperrt)
for _t in ("C", "C:", "C:\\", bilder):
    app.vars["BILD_ORDNER"].set(_t)
_ende = time.time() + 1.5
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)
check("Tippen im Feld Bilderordner: nach der Pause genau einmal aufgefrischt, ohne Verlassen des Felds",
      len(_aufrufe) == 1, _aufrufe)
_aufrufe.clear()
_fake_fenster = tk.Toplevel(fenster)
_fake = types.SimpleNamespace(fenster=_fake_fenster, app=app)
gui.GesichterFenster._bei_zerstoeren(_fake, types.SimpleNamespace(widget=_fake_fenster))
_ende = time.time() + 1
while time.time() < _ende and not _aufrufe:
    fenster.update(); time.sleep(0.05)
check("Fenster „Gesichter zuordnen“ geschlossen: Stand neu ermittelt (Daten geändert = erzwungen)",
      _aufrufe == [True], _aufrufe)
_aufrufe.clear()
gui.GesichterFenster._bei_zerstoeren(_fake, types.SimpleNamespace(widget=object()))
app.beendet = True
gui.GesichterFenster._bei_zerstoeren(_fake, types.SimpleNamespace(widget=_fake_fenster))
app.beendet = False
fenster.update(); time.sleep(0.3); fenster.update()
check("… nicht für Kind-Elemente und nicht beim Beenden", _aufrufe == [], _aufrufe)
_fake_fenster.destroy()
_aufrufe.clear()
app.lauf_beendet()
check("Am Ende jeder Aufgabe (auch „Ordner bereinigen“) wird der Stand ermittelt (Schritt 163)", _aufrufe == [True],
      _aufrufe)
app.gesichter_status_zeigen = _alt_status

print("5d) Kein Auffrischen während eines Laufs, ohne Gesichter-Daten nur auf der Seite „Gesichter“ (Schritt 163)")
import threading as _th
_halt = _th.Event()
app.lauf.thread = _th.Thread(target=_halt.wait, daemon=True); app.lauf.thread.start()
_thr = getattr(app, "_gs_thread", None)
app.gesichter_status_zeigen()
check("Während eines Laufs: nichts ermittelt", getattr(app, "_gs_thread", None) is _thr)
_halt.set(); app.lauf.thread.join(); app.lauf.thread = None
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "leer_appdata")
try:
    check("hat_daten: ohne Lernsammlung und Ordnerdaten False", not ft.hat_daten(bilder))
    app.zeige_seite("sicherungen"); fenster.update()
    app.setze_nav_zahl("gesichter", 5)
    _thr = getattr(app, "_gs_thread", None)
    app.gesichter_status_zeigen()
    check("Ohne Gesichter-Daten außerhalb der Seite: keine Berechnung, Schild aus",
          getattr(app, "_gs_thread", None) is _thr and not app.nav_zahl["gesichter"].winfo_manager())
    os.makedirs(os.path.dirname(ft.sammlung_pfad()), exist_ok=True)
    open(ft.sammlung_pfad(), "wb").close()
    check("hat_daten (Schritt 169): Lernsammlung allein zählt nicht – kein Durchsuchen ungesuchter Ordner",
          not ft.hat_daten(bilder))
    _idx = os.path.join(ft.daten_ordner(), "ordner_" + ft.ordner_kennung(bilder), "index.json")
    os.makedirs(os.path.dirname(_idx), exist_ok=True)
    open(_idx, "w").write("{}")
    check("hat_daten: mit Daten zu DIESEM Ordner True", ft.hat_daten(bilder) and not ft.hat_daten(bilder + "_anders"))
    # Schritt 175: höchstens EINE Ermittlung; gleiche Anfragen werden übergangen, eine erzwungene einmal nachgeholt
    _sperre = _th.Event(); _staende = []
    _alt_stand = gui.App.gesichter_stand
    gui.App.gesichter_stand = staticmethod(lambda o, b=None, abbruch=None: (_staende.append(o), _sperre.wait(5),
                                                                            {"verfuegbar": False, "grund": "Test"})[2])

    def _pumpen(sek):
        _e = time.time() + sek
        while time.time() < _e:
            fenster.update(); time.sleep(0.05)
    try:
        app._gs_fertig_zeit = 0
        app.gesichter_status_zeigen(); app.gesichter_status_zeigen(); app.gesichter_status_zeigen()
        time.sleep(0.2)
        check("Drei gleiche Anforderungen während einer Ermittlung: nur eine rechnet", len(_staende) == 1, _staende)
        _sperre.set(); _pumpen(0.8)
        check("… und danach nicht noch einmal (Seitenwechsel/Programmstart doppelt)", len(_staende) == 1, _staende)
        app.gesichter_status_zeigen()
        _pumpen(0.4)
        check("Gleiche Anfrage gleich danach (z. B. Seite wieder zeigen): übergangen", len(_staende) == 1, _staende)
        _sperre.clear()
        app.gesichter_status_zeigen(erzwingen=True)
        time.sleep(0.2)
        app.gesichter_status_zeigen(erzwingen=True)          # Daten geändert, während die Ermittlung läuft
        _sperre.set(); _pumpen(1.0)
        check("Erzwungen (Daten geändert): rechnet, eine weitere erzwungene wird genau einmal nachgeholt",
              len(_staende) == 3, _staende)
    finally:
        gui.App.gesichter_stand = _alt_stand
        _sperre.set()
    # Abbruch: eine überholte Ermittlung endet sofort ohne Ergebnis
    check("gesichter_stand bricht ab, wenn die Anfrage überholt ist", gui.App.gesichter_stand(
        bilder, None, abbruch=lambda: True) is None)
    app.vars["BILD_ORDNER"].set('"' + bilder + '"')
    check("Pfad in Anführungszeichen („Als Pfad kopieren“) wird wie bei Läufen gelesen",
          os.path.normcase(app._gs_pfad("BILD_ORDNER")) == os.path.normcase(os.path.abspath(bilder)))
    app.vars["BILD_ORDNER"].set(bilder)
finally:
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
# Programmstart: Stand wird von selbst ermittelt (nicht erst beim Besuch der Seite)
_start_aufrufe = []
_klassen_alt = gui.App.gesichter_status_zeigen
gui.App.gesichter_status_zeigen = lambda self, **k: _start_aufrufe.append(1)
try:
    _f2 = tk.Toplevel(root); _f2.withdraw()
    _app2 = gui.App(_f2, os.path.join(tmp, "zweit", "e.json"))
    _ende = time.time() + 2.5
    while time.time() < _ende:
        _f2.update(); time.sleep(0.05)
    check("Programmstart: Stand wird von selbst ermittelt – genau einmal (Schritt 169: kein Doppel)",
          len(_start_aufrufe) == 1, _start_aufrufe)
    _f2.destroy()
finally:
    gui.App.gesichter_status_zeigen = _klassen_alt

print("5e) Seitenleiste: echtes Zahnrad bei „Technik & System“ (Schritt 163, Nutzer: „zu sehr nach einer Blume“)")
_sym = app.nav["system"][1]
_f = gui.gui_stil.symbol_schrift(fenster, 12)
if _f:
    check("Zahnrad aus der Windows-Symbolschrift, gleiche Breite wie die anderen Symbole",
          _sym.cget("text") == gui.gui_stil.ZAHNRAD and _f[0] in str(_sym.cget("font"))
          and abs(_sym.winfo_reqwidth() - app.nav["sicherungen"][1].winfo_reqwidth()) <= 6,
          (_sym.cget("text"), _sym.cget("font"), _sym.winfo_reqwidth(), app.nav["sicherungen"][1].winfo_reqwidth()))
else:
    check("Ohne Symbolschrift: bisheriges Zeichen", _sym.cget("text") == "⚙")

print("5f) Symbol auch im Seitenkopf, Titel aller Seiten an derselben Stelle (Schritt 164)")
_seiten = [s[0] for s in gui.gui_stil.SEITEN]
check("Jede Seite hat ihr Symbol links im Kopf, gleich wie in der Seitenleiste",
      all(app.kopf_symbole[s].cget("text") == app.nav[s][1].cget("text") for s in _seiten),
      {s: (app.kopf_symbole[s].cget("text"), app.nav[s][1].cget("text")) for s in _seiten})
_xs = set()
fenster.deiconify(); fenster.update()               # Positionen rechnet Tk nur für abgebildete Fenster (alpha 0)
for s in _seiten:
    app.zeige_seite(s); fenster.update(); fenster.update_idletasks()
    _xs.add(app.kopf_symbole[s].master.grid_slaves(row=0, column=1)[0].winfo_x())
check("Titel beginnt auf allen Seiten an derselben Stelle", len(_xs) == 1, _xs)

print("5g) Knopf „Standard“ bei den Pfaden unter „Technik & System“ (Schritt 165)")
app.vars["SICHERUNG_ORDNER"].set(""); app.vars["EXIFTOOL_ORDNER"].set(r"D:\irgendwo")
app.standard_knoepfe["SICHERUNG_ORDNER"].invoke(); app.standard_knoepfe["EXIFTOOL_ORDNER"].invoke()
check("Sicherungsordner zurück auf die Vorgabe (Benutzerordner\\Fotiqueta_Sicherung), ExifTool-Ordner leer",
      app.vars["SICHERUNG_ORDNER"].get() == os.path.join(os.path.expanduser("~"), "Fotiqueta_Sicherung")
      and app.vars["EXIFTOOL_ORDNER"].get() == "", (app.vars["SICHERUNG_ORDNER"].get(), app.vars["EXIFTOOL_ORDNER"].get()))
fenster.update()
_bib = app.bibliothek_pfad_feld
check("Bibliotheken-Pfad: nur Anzeige, grau hinterlegt, kein „Standard“ (Schritt 172)",
      _bib.instate(["readonly"]) and "BIBLIOTHEK_ORDNER" not in app.standard_knoepfe
      and gui.ttk.Style().lookup("TEntry", "fieldbackground", ["readonly"]) == gui.gui_stil.NUR_LESEN_GRUND,
      gui.ttk.Style().lookup("TEntry", "fieldbackground", ["readonly"]))
check("… und „Alle Tags ersetzen“ ist damit wieder bedienbar",
      not app.feld_widgets["ALLE_TAGS_ERSETZEN"][1][-1].instate(["disabled"]))

print("5h) Gesichter-Daten: Laden schließt die Datei, Ersetzen wiederholt, Löschen meldet ehrlich (Schritt 169)")
import numpy as _np
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "appdata_5h")
try:
    _ord = os.path.join(tmp, "Gesichter_5h"); os.makedirs(_ord)
    _od = ft.OrdnerDaten(_ord)
    for _i in range(300):
        _od.g[_i] = {"rel": f"f{_i}.jpg", "v": _np.full(128, _i, _np.float32), "box": _np.zeros(4, _np.float32),
                     "breite": 90.0, "schaerfe": 150.0, "lang": 2000.0, "name": "", "groesse": (100, 100)}
    _od.speichere()
    _t0 = time.time(); _od2 = ft.OrdnerDaten(_ord); _dauer = time.time() - _t0
    check("300 Gesichter: alle gelesen, Werte richtig, schnell (Felder nur einmal gelesen)",
          len(_od2.g) == 300 and float(_od2.g[299]["v"][0]) == 299.0 and _dauer < 1.0, _dauer)
    _np.savez_compressed(_od2.daten_datei + ".x.npz", id=_np.arange(1))
    try:
        os.replace(_od2.daten_datei + ".x.npz", _od2.daten_datei)
        check("Nach dem Laden ist die Datei wieder frei (anderer Thread kann speichern)", True)
    except PermissionError as e:
        check("Nach dem Laden ist die Datei wieder frei (anderer Thread kann speichern)", False, e)
    _versuche = []
    _echt = os.replace
    def _kurz_gesperrt(a, b):
        _versuche.append(1)
        if len(_versuche) < 3:
            raise PermissionError(5, "Zugriff verweigert")
        return _echt(a, b)
    _alt_pause, ft.DATEN_ERSETZEN_PAUSE = ft.DATEN_ERSETZEN_PAUSE, 0.01
    os.replace = _kurz_gesperrt
    try:
        _od2.speichere_entscheidungen()
        check("Kurz gesperrte Datei: Ersetzen wird wiederholt statt abzubrechen", len(_versuche) == 3, _versuche)
    finally:
        os.replace = _echt
        ft.DATEN_ERSETZEN_PAUSE = _alt_pause
    _n, _uebrig = ft.loesche_lernsammlung()
    check("Löschen: Anzahl gelöscht, nichts übrig, Ordner weg",
          _n >= 3 and _uebrig == [] and not os.path.exists(ft.daten_ordner()), (_n, _uebrig))
finally:
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
_seiten_gezeigt = []
_fake_app = types.SimpleNamespace(zeige_seite=_seiten_gezeigt.append, root=types.SimpleNamespace(
    deiconify=lambda: None, lift=lambda: None))
gui.GesichterFenster.einstellungen(types.SimpleNamespace(app=_fake_app))
check("Fenster „Gesichter zuordnen“ › „Einstellungen …“ zeigt die Seite „Gesichter“", _seiten_gezeigt == ["gesichter"])

print("5i) „In Fotos schreiben“: Hauptfenster kommt nach vorne (Schritt 170)")
_ruf = []
_root_fake = types.SimpleNamespace(state=lambda: "iconic", deiconify=lambda: _ruf.append("deiconify"),
                                   lift=lambda: _ruf.append("lift"), focus_force=lambda: _ruf.append("fokus"))
_app_fake = types.SimpleNamespace(zeige_seite=lambda s: _ruf.append("seite:" + s), root=_root_fake, beendet=False)
gui.GesichterFenster.hauptfenster_zeigen(types.SimpleNamespace(app=_app_fake))
check("Minimiertes Hauptfenster: wiederhergestellt, vorne, Seite „Gesichter“ (Fortschritt sichtbar)",
      _ruf == ["seite:gesichter", "deiconify", "lift", "fokus"], _ruf)
_ruf.clear(); _app_fake.beendet = True
gui.GesichterFenster.hauptfenster_zeigen(types.SimpleNamespace(app=_app_fake))
check("… nicht beim Beenden des Programms", _ruf == [], _ruf)
# Schritt 171: auch beim normalen Schließen von „Gesichter zuordnen“ („Später“ bzw. nichts offen)
_ruf.clear(); _app_fake.beendet = False
_gf_fake = types.SimpleNamespace(app=_app_fake, gross=None, fenster=types.SimpleNamespace(destroy=lambda: _ruf.append("zu")),
                                 offene_namen_fragen=lambda beim: "spaeter")
_gf_fake.hauptfenster_zeigen = lambda seite="gesichter": gui.GesichterFenster.hauptfenster_zeigen(_gf_fake, seite)
gui.GesichterFenster.schliessen(_gf_fake)
check("„Gesichter zuordnen“ schließen: Fenster zu, dann Hauptfenster vorne – ohne Seitenwechsel (Schritt 175)",
      _ruf == ["zu", "deiconify", "lift", "fokus"], _ruf)
# Schritt 175: Seite nur wechseln, wenn die sichtbare keinen Fortschritt zeigt
_ruf.clear()
_app_fake.aktive_seite, _app_fake.ablagen = "taggen", {"taggen": object()}
gui.gui_dialoge.hauptfenster_zeigen(_app_fake, "gesichter")
check("Sichtbare Seite mit Fortschritt („Fotos taggen“): kein Seitenwechsel", "seite:gesichter" not in _ruf, _ruf)
_ruf.clear(); _app_fake.aktive_seite = "tageditor"
gui.gui_dialoge.hauptfenster_zeigen(_app_fake, "taggen")
check("Seite ohne Fortschritt („Tag-Editor“): Wechsel zu einer Seite mit Fortschritt", _ruf[:1] == ["seite:taggen"], _ruf)
# Esc im Fenster „Gesichter zuordnen“ geht über „Schließen“ (Rückfrage, Hauptfenster vorne)
_esc = []
_win = tk.Toplevel(fenster)
class _GFErsatz:
    def __getattr__(self, name):                          # alle übrigen Methoden: tun nichts
        return lambda *a, **k: None
_gf2 = _GFErsatz()
_gf2.fenster, _gf2.schliessen = _win, (lambda: _esc.append("schliessen"))
_gf2.tasten_binden = gui.GesichterFenster.tasten_binden.__get__(_gf2)
try:
    _gf2.tasten_binden(_win)
    _win.deiconify(); _win.focus_force(); _win.update()
    _win.event_generate("<KeyPress-Escape>", when="now"); fenster.update()
except Exception as _e:
    _esc.append(repr(_e))
check("Esc im Fenster „Gesichter zuordnen“ = „Schließen“", _esc == ["schliessen"] and _win.winfo_exists(), _esc)
_win.destroy()

print("5j) Umzug auf einen neuen Rechner: Alles exportieren / importieren (Schritt 173)")
import zipfile as _zf
_alt_appdata, _alt_bib = os.environ.get("APPDATA"), ft.BIBLIOTHEK_ORDNER
try:
    # „alter Rechner“
    os.environ["APPDATA"] = os.path.join(tmp, "rechner_alt")
    ft.BIBLIOTHEK_ORDNER = os.path.join(tmp, "rechner_alt", "Fotiqueta", "Bibliotheken")
    os.makedirs(ft.BIBLIOTHEK_ORDNER)
    open(os.path.join(ft.BIBLIOTHEK_ORDNER, "Eigene_Synonyme.txt"), "w", encoding="utf-8").write("tuna = Thunfisch\n")
    open(os.path.join(ft.BIBLIOTHEK_ORDNER, "Geschuetzte_Tags.txt"), "w", encoding="utf-8").write("Firmenfeier\n")
    os.makedirs(ft.daten_ordner()); open(ft.sammlung_pfad(), "wb").write(b"npz")
    open(ft._editor_einstellungs_pfad(), "w", encoding="utf-8").write('{"kachel": 240}')
    app.vars["TAG_ANZAHL"].set("7"); app.vars["BILD_ORDNER"].set(bilder)
    app.vars["FOTO_BIBLIOTHEK"].set(os.path.join(tmp, "gibt_es_nicht_mehr"))
    _sich5j = os.path.join(tmp, "Sicherung_5j"); os.makedirs(_sich5j, exist_ok=True)
    app.vars["SICHERUNG_ORDNER"].set(_sich5j)                 # unabhängig vom echten Benutzerprofil
    app.vars["GESICHT_VORSCHLAEGE"].set(1)                    # Regler (IntVar) - muss den Umzug überstehen
    _zip = os.path.join(tmp, "Fotiqueta_Export.zip")
    _info = app.alles_exportieren(pfad=_zip, mit_gesichter=True)
    with _zf.ZipFile(_zip) as _z:
        _namen = _z.namelist()
    check("Export: Einstellungen, Bibliotheken, Tag-Editor, Gesichter in EINER ZIP – nichts vom alten Rechner",
          {"fotiqueta_umzug.json", "gui_einstellungen.json", "tag_editor.json", "Bibliotheken/Eigene_Synonyme.txt",
           "Bibliotheken/Geschuetzte_Tags.txt", "Gesichter/sammlung.npz"} <= set(_namen)
          and not any("fenster" in n or "Protokolle" in n or "Einstellungs_Sicherungen" in n for n in _namen)
          and _info["bibliotheken"] == 2 and _info["gesichter"] == 1, _namen)
    _ohne = os.path.join(tmp, "ohne.zip")
    app.alles_exportieren(pfad=_ohne, mit_gesichter=False)
    with _zf.ZipFile(_ohne) as _z:
        check("Export ohne Gesichter-Daten enthält keine", not any(n.startswith("Gesichter/") for n in _z.namelist()))
    # „neuer Rechner“: leer, andere Werte
    os.environ["APPDATA"] = os.path.join(tmp, "rechner_neu")
    ft.BIBLIOTHEK_ORDNER = os.path.join(tmp, "rechner_neu", "Fotiqueta", "Bibliotheken")
    app.vars["TAG_ANZAHL"].set("3"); app.vars["GESICHT_VORSCHLAEGE"].set(0)
    # beschädigte Kopie (ein Byte im Inhalt verfälscht): nichts darf sich ändern
    _kaputt = os.path.join(tmp, "kaputt.zip")
    _roh = bytearray(open(_zip, "rb").read())
    with _zf.ZipFile(_zip) as _z:
        _inf = _z.getinfo("Bibliotheken/Eigene_Synonyme.txt")
    _start = _inf.header_offset + 30 + len(_inf.filename.encode("utf-8")) + len(_inf.extra)
    _roh[_start] ^= 0xFF
    open(_kaputt, "wb").write(bytes(_roh))
    os.makedirs(ft.daten_ordner(), exist_ok=True); open(ft.sammlung_pfad(), "wb").write(b"eigene")
    antworten.clear()
    check("Beschädigte Export-Datei: Import abgelehnt (Meldung), nichts geändert – eigene Gesichter-Daten bleiben",
          app.alles_importieren(pfad=_kaputt, bestaetigt=True) is None and open(ft.sammlung_pfad(), "rb").read() == b"eigene"
          and app.vars["TAG_ANZAHL"].get() == "3" and any("FEHLER" in a and "nichts geändert" in a for a in antworten),
          antworten[-1:])
    antworten.clear()
    _info = app.alles_importieren(pfad=_zip, bestaetigt=True)
    # Schritt 236: eine Export-Datei von V26.11.30 (Bibliotheken ohne Sprachordner) - beim Laden ziehen sie nach „de“
    ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    _de = os.path.join(ft.BIBLIOTHEK_ORDNER, "de")
    check("Import: Bibliotheken, Tag-Editor und Gesichter-Daten auf dem neuen Rechner, Einstellungen übernommen",
          _info and os.path.isfile(os.path.join(_de, "Eigene_Synonyme.txt"))
          and "Firmenfeier" in open(os.path.join(_de, "Geschuetzte_Tags.txt"), encoding="utf-8").read()
          and "tuna = Thunfisch" in open(os.path.join(_de, "Eigene_Synonyme.txt"), encoding="utf-8").read()
          and os.path.isfile(ft.sammlung_pfad()) and os.path.isfile(ft._editor_einstellungs_pfad())
          and app.vars["TAG_ANZAHL"].get() == "7",
          repr(open(os.path.join(_de, "Geschuetzte_Tags.txt"), encoding="utf-8").read()[:300]))
    check("Import nennt Ordner, die es hier nicht gibt (Foto-Bibliothek), und sichert vorher den bisherigen Stand",
          [k for k, _ in _info["fehlend"]] == ["FOTO_BIBLIOTHEK"] and os.path.isfile(_info["sicherung"])
          and any("Foto-Bibliothek" in a and "gibt es auf diesem Rechner nicht" in a for a in antworten),
          (_info["fehlend"], antworten[-1:]))
    check("Regler „Vorschläge“ übersteht den Umzug (vorher immer zurück auf die Vorgabe)",
          int(app.vars["GESICHT_VORSCHLAEGE"].get()) == 1, app.vars["GESICHT_VORSCHLAEGE"].get())
    # untergeschobene Datei: fremdes Programm und fremde Pfade/Adressen werden nicht übernommen
    _alt_exif = app.vars["EXIFTOOL_ORDNER"].get()
    _fremd = os.path.join(tmp, "fremd.zip")
    with _zf.ZipFile(_fremd, "w") as _z:
        _z.writestr("fotiqueta_umzug.json", "{}")
        _z.writestr("gui_einstellungen.json", json.dumps({"EXIFTOOL_ORDNER": "~\\AppData\\Roaming\\Fotiqueta\\Bibliotheken",
                                                          "LM_STUDIO_URL": "http://10.0.0.5:1234/v1", "TAG_ANZAHL": "5"}))
        _z.writestr("Bibliotheken/exiftool.exe", "MZ"); _z.writestr("Bibliotheken/Neue_Woerter.txt", "Wort\n")
    antworten.clear()
    _info2 = app.alles_importieren(pfad=_fremd, bestaetigt=True)
    check("Untergeschobene Datei: kein Programm in den Bibliotheken, ExifTool-Ordner und fremde KI-Adresse NICHT "
          "übernommen (und gemeldet), Textbibliothek schon",
          not os.path.exists(os.path.join(ft.BIBLIOTHEK_ORDNER, "exiftool.exe"))
          and any(os.path.isfile(os.path.join(ft.BIBLIOTHEK_ORDNER, *t)) for t in (("Neue_Woerter.txt",), ("de", "Neue_Woerter.txt")))
          and app.vars["EXIFTOOL_ORDNER"].get() == _alt_exif and "10.0.0.5" not in app.vars["LM_STUDIO_URL"].get()
          and app.vars["TAG_ANZAHL"].get() == "5"
          and {k for k, _ in _info2["nicht_uebernommen"]} == {"EXIFTOOL_ORDNER", "LM_STUDIO_URL"}
          and any("nicht übernommen" in a for a in antworten), (_info2, antworten[-1:]))
    # Datenschutz: Sicherungen vor dem Import - höchstens 3, Gesichter nur wenn ersetzt, „Löschen“ entfernt sie
    _sich = gui.gui_einstellungen.auto_sicherungs_ordner(app.einstellungs_pfad)
    _vor = sorted(n for n in os.listdir(_sich) if n.startswith("Vor_Import_"))
    check("Höchstens 3 Sicherungen vor einem Import werden aufgehoben", 1 <= len(_vor) <= 3, _vor)
    with _zf.ZipFile(os.path.join(_sich, _vor[-1])) as _z:
        check("Sicherung vor einem Import OHNE Gesichter-Daten enthält keine Gesichter-Daten",
              not any(n.startswith("Gesichter/") for n in _z.namelist()), _vor[-1])
    _mit = gui.gui_einstellungen.vor_import_mit_gesichtern(app.einstellungs_pfad)
    app.gesichter_daten_loeschen()
    check("„Gesichter-Daten löschen“ entfernt auch Sicherungen vor einem Import mit Gesichter-Daten",
          not any(os.path.exists(p) for p in _mit) and not gui.gui_einstellungen.vor_import_mit_gesichtern(
              app.einstellungs_pfad), _mit)
    # manipulierte ZIP: nichts außerhalb der Fotiqueta-Ordner schreiben
    _boese = os.path.join(tmp, "boese.zip")
    with _zf.ZipFile(_boese, "w") as _z:
        _z.writestr("fotiqueta_umzug.json", "{}"); _z.writestr("gui_einstellungen.json", "{}")
        _z.writestr("../ausserhalb.txt", "x"); _z.writestr("Bibliotheken/../../ausserhalb2.txt", "x")
        _z.writestr("C:/Windows/x.txt", "x"); _z.writestr("irgendwas.exe", "x")
    gui.gui_einstellungen.importiere_alles(_boese, app.einstellungs_pfad)
    check("Manipulierte ZIP („..“, Laufwerk, Fremdes): nichts außerhalb geschrieben",
          not os.path.exists(os.path.join(tmp, "ausserhalb.txt")) and not os.path.exists(
              os.path.join(tmp, "rechner_neu", "ausserhalb2.txt"))
          and not os.path.exists(os.path.join(os.path.dirname(app.einstellungs_pfad), "irgendwas.exe")))
    _keine = os.path.join(tmp, "keine.zip")
    with _zf.ZipFile(_keine, "w") as _z:
        _z.writestr("bild.jpg", "x")
    try:
        gui.gui_einstellungen.lies_umzug(_keine); _ok = False
    except ValueError:
        _ok = True
    check("Eine fremde ZIP wird als „kein Fotiqueta-Export“ abgelehnt", _ok)
    _liste = os.path.join(tmp, "liste.zip")
    with _zf.ZipFile(_liste, "w") as _z:
        _z.writestr("fotiqueta_umzug.json", "[]"); _z.writestr("gui_einstellungen.json", "{}")
    try:
        gui.gui_einstellungen.lies_umzug(_liste); _ok = False
    except ValueError:
        _ok = True
    check("Kennung ohne gültigen Inhalt: abgelehnt (keine stille Ausnahme)", _ok)
    # Export: Datei mit Datum vor 1980 bricht nicht ab; scheitert das Schreiben, bleibt keine halbe .tmp
    _alt_d = os.path.join(ft.BIBLIOTHEK_ORDNER, "Alt.txt"); open(_alt_d, "w").write("x")
    os.utime(_alt_d, (100000000, 100000000))                 # 1973
    _z1980 = os.path.join(tmp, "z1980.zip")
    gui.gui_einstellungen.exportiere_alles({}, _z1980)
    check("Export mit Datei von 1973: geht", _zf.is_zipfile(_z1980))
    _alt_write = _zf.ZipFile.write
    _zf.ZipFile.write = lambda *a, **k: (_ for _ in ()).throw(OSError("Datenträger voll"))
    try:
        gui.gui_einstellungen.exportiere_alles({}, os.path.join(tmp, "voll.zip")); _ok = False
    except OSError:
        _ok = True
    finally:
        _zf.ZipFile.write = _alt_write
    check("Export scheitert: Fehler gemeldet, keine halbe „….zip.tmp“ zurückgelassen",
          _ok and not os.path.exists(os.path.join(tmp, "voll.zip.tmp")) and not os.path.exists(os.path.join(tmp, "voll.zip")))
finally:
    ft.BIBLIOTHEK_ORDNER = _alt_bib
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
# Schritt 174: Vorschlag im Dateidialog ist der Ordner „Downloads“ (nicht „Dokumente“)
_dl = gui.gui_system.download_ordner()
_start_ordner = []
_alt_save, _alt_open = gui.filedialog.asksaveasfilename, gui.filedialog.askopenfilename
gui.filedialog.asksaveasfilename = lambda **k: (_start_ordner.append(k.get("initialdir")), "")[1]
gui.filedialog.askopenfilename = lambda **k: (_start_ordner.append(k.get("initialdir")), "")[1]
try:
    app.alles_exportieren(mit_gesichter=False); app.alles_importieren(); app.einstellungen_sichern()
    app.einstellungen_laden()                    # Schritt 256: auch „Einstellungen laden“
finally:
    gui.filedialog.asksaveasfilename, gui.filedialog.askopenfilename = _alt_save, _alt_open
check("Export, Import, „Einstellungen sichern“ und „… laden“ schlagen den Ordner „Downloads“ vor",
      os.path.isdir(_dl) and _start_ordner == [_dl, _dl, _dl, _dl], (_dl, _start_ordner))
check("Knöpfe „Alles exportieren …“ / „Alles importieren …“ unter „Technik & System › Programm“",
      "export" in app.programm_knoepfe and "import" in app.programm_knoepfe)       # Schritt 220: Schlüssel

print("5k) Schritt 179: Rückfragen nie außerhalb des Bildschirms (Fenster minimiert oder weit draußen)")
import gui_dialoge as _gd
_bereich = gui.gui_system.arbeitsbereich_bei(fenster.winfo_pointerx(), fenster.winfo_pointery(), fenster)
def _drin(x, y, d):
    l, o, r, u = gui.gui_system.arbeitsbereich_bei(x, y, d)
    return l <= x <= r - d.winfo_reqwidth() and o <= y <= u - d.winfo_reqheight()
_el = tk.Toplevel(fenster); _el.geometry("800x600+100+100"); _el.update()
_el.withdraw(); _el.update()                         # versteckt (wie minimiert): Platzhalter-Koordinaten
_d = tk.Toplevel(fenster); gui.ttk.Label(_d, text="Rückfrage " * 8).pack(); _d.update_idletasks()
_x, _y = _gd.dialog_platzieren(_d, _el)
check("Fenster versteckt/minimiert: Rückfrage mitten im Arbeitsbereich", _drin(_x, _y, _d), (_x, _y))
_el.deiconify(); _el.geometry("800x600+-21000+-21000"); _el.update()
_x, _y = _gd.dialog_platzieren(_d, _el)
check("Fenster weit außerhalb: Rückfrage in den Arbeitsbereich geschoben", _drin(_x, _y, _d), (_x, _y))
_el.geometry("800x600+150+120"); _el.update()
_x, _y = _gd.dialog_platzieren(_d, _el)
check("Fenster normal sichtbar: Rückfrage über dem Fenster (wie bisher)",
      _el.winfo_rootx() <= _x <= _el.winfo_rootx() + 800 and _el.winfo_rooty() <= _y <= _el.winfo_rooty() + 600, (_x, _y))
_d.destroy(); _el.destroy()
check("waehle_knopf und Namensauswahl nutzen die sichere Platzierung",
      "dialog_platzieren(d, eltern)" in open(os.path.join(paket, "gui_dialoge.py"), encoding="utf-8").read()
      and "fenster_mittig(dlg, self.fenster" in open(os.path.join(paket, "gui_gesichter.py"), encoding="utf-8").read())

print("5l) Schritt 180: Rückfrage beim Schließen holt ein minimiertes Fenster zurück")
_mf = tk.Toplevel(fenster); _mf.geometry("400x300+100+100"); _mf.update()
_mf.iconify(); _mf.update()
_gd.fenster_nach_vorne(_mf); _mf.update()
check("fenster_nach_vorne: minimiertes Fenster wieder normal sichtbar", _mf.state() == "normal", _mf.state())
_mf.destroy()
check("Gesichter zuordnen und Tag-Editor holen ihr Fenster vor der Rückfrage nach vorne",
      "gui_dialoge.fenster_nach_vorne(self.fenster)" in open(os.path.join(paket, "gui_gesichter.py"), encoding="utf-8").read()
      and "gui_dialoge.fenster_nach_vorne(self.fenster)" in open(os.path.join(paket, "gui_tageditor.py"), encoding="utf-8").read())

print("5m) Schritt 181: Einlesen der digiKam-Namen in Paketen mit Fortschritt und Restzeit")
import ft_gesichter as _fg
_aufrufe, _meld = [], []
_alt_run = _fg.ft_exiftool.run_exiftool
def _fake_run(args, **k):
    teil = [a for a in args if a.endswith(".jpg")]
    _aufrufe.append(len(teil))
    return types.SimpleNamespace(stdout=json.dumps([{"SourceFile": p, "Orientation": 1} for p in teil]), stderr="",
                                 returncode=0)
_fg.ft_exiftool.run_exiftool = _fake_run
try:
    _dat = [os.path.join("C:\\x", f"f{i}.jpg") for i in range(900)]
    _erg = _fg.lies_rahmen(None, _dat, fortschritt=_meld.append)
finally:
    _fg.ft_exiftool.run_exiftool = _alt_run
check("900 Fotos in Paketen zu 400 (3 Aufrufe), alle gelesen", _aufrufe == [400, 400, 100] and len(_erg) == 900,
      (_aufrufe, len(_erg)))
# Schritt 211: mit Kennung (Standard-Ausgabe über ft_ausgabe, Hörer wie in der Oberfläche)
import ft_ausgabe as _fa
_kenn = []
_fa.HOERER = lambda text, kennung: _kenn.append(kennung)
_fg.ft_exiftool.run_exiftool = _fake_run
try:
    _fg.lies_rahmen(None, _dat, fortschritt=print)
finally:
    _fg.ft_exiftool.run_exiftool, _fa.HOERER = _alt_run, None
check("Kennung der Fortschrittszeilen: Aufgabe, Teil „namen_einlesen“, Zahlen",
      [(k["art"], k["was"], k["teil"], k["nr"], k["gesamt"]) for k in _kenn]
      == [("aufgabe", "gesichter_suchen", "namen_einlesen", n, 900) for n in (400, 800, 900)], _kenn)
check("Fortschritt „Gesichter suchen – Namen aus den Fotos einlesen: 400/900 Fotos, …“ mit Restzeit, am Ende ohne",
      len(_meld) == 3 and _meld[0].startswith("Gesichter suchen – Namen aus den Fotos einlesen: 400/900 Fotos, ")
      and _meld[-1].endswith("900/900 Fotos"), _meld)
_meld.clear(); _fg.ft_exiftool.run_exiftool = _fake_run
try:
    _fg.lies_rahmen(None, _dat[:50], fortschritt=_meld.append)
finally:
    _fg.ft_exiftool.run_exiftool = _alt_run
check("Kleine Menge (ein Paket): keine Fortschrittszeile", _meld == [], _meld)
app.balken.configure(mode="indeterminate"); app.balken.start(15)
app.aktualisiere_fortschritt("Gesichter suchen – Namen aus digiKam einlesen: 2.400/17.788 Fotos, noch ca. 4 min",
                             {"art": "aufgabe", "was": "gesichter_suchen", "teil": "namen_einlesen", "nr": 2400,
                              "gesamt": 17788})
check("Balken zeigt den echten Stand (2.400 von 17.788)",
      str(app.balken.cget("mode")) == "determinate" and int(float(app.balken.cget("maximum"))) == 17788
      and int(float(app.balken.cget("value"))) == 2400, (app.balken.cget("mode"), app.balken.cget("value")))
# Schritt 195: „In Fotos schreiben“ (Aufgabe, Balken unbestimmt gestartet) - „[3/64] …“ zeigt den echten Stand,
# auch wenn ein Probelauf eingestellt ist (der gilt nur fürs Taggen)
_alt_art, _alt_probe = getattr(app, "aufgabe_art", None), ft.PROBELAUF_ANZAHL
app.aufgabe_art, ft.PROBELAUF_ANZAHL = "aufgabe", 3
app.balken.configure(mode="indeterminate", value=0, maximum=100); app.balken.start(15)
app.erstes_bild_zeit = None
app.aktualisiere_fortschritt("[3/64] [Namen geschrieben] a.jpg: Luna", {"art": "bild", "nr": 3, "gesamt": 64})
check("Schreiben: Balken bestimmt, 3 von 64, Text „Foto 3 von 64“ (kein „Probelauf“)",
      str(app.balken.cget("mode")) == "determinate" and int(float(app.balken.cget("maximum"))) == 64
      and int(float(app.balken.cget("value"))) == 3 and app.fortschritt_text.cget("text").startswith("Foto 3 von 64"),
      (app.balken.cget("mode"), app.balken.cget("maximum"), app.balken.cget("value"), app.fortschritt_text.cget("text")))
app.aufgabe_art, ft.PROBELAUF_ANZAHL = _alt_art, _alt_probe

print("5n) Schritt 183: Fortschrittszeilen ersetzen sich im Protokoll, Hinweise bleiben")
app.log.configure(state="normal"); app.log.delete("1.0", "end"); app.log.configure(state="disabled")
app.log.fortschritt_art = None
_A = lambda teil, nr=None: {"art": "aufgabe", "was": "gesichter_suchen", "teil": teil, "nr": nr, "gesamt": 900}
for _z, _k in [("Gesichter suchen – Namen aus digiKam einlesen (900 Fotos, Stoppen möglich) …", _A("start")),
               ("Gesichter suchen – Namen aus digiKam einlesen: 400/900 Fotos, noch ca. 1 min", _A("namen_einlesen", 400)),
               ("Gesichter suchen – Namen aus digiKam einlesen: 800/900 Fotos, gleich fertig", _A("namen_einlesen", 800)),
               ("Gesichter suchen – Namen aus digiKam einlesen: 900/900 Fotos", _A("namen_einlesen", 900)),
               ("Gesichter suchen: 25/900 Fotos, noch ca. 5 min", _A(None, 25)),
               ("[Hinweis] Gesichter nicht lesbar: a.jpg (kaputt)", None),
               ("Gesichter suchen: 50/900 Fotos, noch ca. 5 min", _A(None, 50)),
               ("Gesichter suchen: 75/900 Fotos, noch ca. 4 min", _A(None, 75)),
               ("Ergebnis: 900 Fotos untersucht, 12 Gesichter im Ordner.", {"art": "ergebnis", "fehler": 0})]:
    app.schreibe(_z, _k)
_zeilen = app.log.get("1.0", "end-1c").splitlines()
check("Je Phase eine Zeile mit dem letzten Stand, Hinweis und Ergebnis bleiben",
      _zeilen == ["Gesichter suchen – Namen aus digiKam einlesen (900 Fotos, Stoppen möglich) …",
                  "Gesichter suchen – Namen aus digiKam einlesen: 900/900 Fotos",
                  "Gesichter suchen: 25/900 Fotos, noch ca. 5 min",
                  "[Hinweis] Gesichter nicht lesbar: a.jpg (kaputt)",
                  "Gesichter suchen: 75/900 Fotos, noch ca. 4 min",
                  "Ergebnis: 900 Fotos untersucht, 12 Gesichter im Ordner."], _zeilen)
check("Ergebniszeilen eines Laufs ([1/3] [Fertig] …) bleiben einzeln",
      gui.gui_texte.fortschritt_art({"art": "bild", "nr": 1, "gesamt": 3}) is None
      and gui.gui_texte.fortschritt_art({"art": "aufgabe", "was": "gesichter_lernen", "teil": None})
      == ("gesichter_lernen", None) and gui.gui_texte.fortschritt_art(None) is None)

print("6) Beim Beenden: jedes eigene Fenster zu")
neben = tk.Toplevel(fenster)
app.alles_beenden()
check("Hauptfenster und eigene Fenster geschlossen", not neben.winfo_exists() and not fenster.winfo_exists())
check("starte_gui beendet den Prozess am Ende sicher (programm_beenden mit os._exit)",
      "programm_beenden()" in open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8").read()
      and "os._exit(0)" in open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8").read())

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
