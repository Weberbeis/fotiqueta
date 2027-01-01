# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft "Einstellungen ▾" der Oberfläche mit ECHTEM Fenster: Sichern, Laden, automatische Sicherung vor dem
# Zurücksetzen - eigene Synonyme dürfen dabei nie verloren gehen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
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

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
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
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))

EIGEN = "meinboot = Segelboot\nlieblingscafe = Café"
pf = os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json")
os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["TAG_SYNONYME"].delete("1.0", "end"); app.vars["TAG_SYNONYME"].insert("1.0", EIGEN)
app.vars["BILD_ORDNER"].set(r"D:\Fotos")
fenster.update()

print("0) Seiten mit Rollbalken (Schritt 78; seit Schritt 151 Rollbereiche der neuen Seiten)")
app.root.geometry("1324x640+-4000+0"); app.root.deiconify(); app.root.update()   # kurz außerhalb des Bildschirms zeigen
app.zeige_reiter("Schlagwörter"); app.root.update()
app._teiler_anpassen(); app.root.update()
_r = app.roll_seiten["Schlagwörter"]
check("Jeder bisherige Reiter liegt in einem Rollbereich", set(app.roll_seiten) == set(gui.REITER)
      and all(app.roll_seiten[n].inhalt is app.seiten[n] for n in gui.REITER))
check("Zu kleines Fenster: Rollbalken bei 'Schlagwörter'", _r.rollbar(),
      (_r.cv.winfo_height(), _r.inhalt.winfo_reqheight()))
_r.cv.yview_moveto(1.0); app.root.update()
check("Ganz nach unten gerollt: letzte Zeile sichtbar", abs(_r.cv.yview()[1] - 1.0) < 0.001
      and _r.cv.canvasy(_r.cv.winfo_height()) >= _r.inhalt.winfo_reqheight() - 2, _r.cv.yview())
app.root.geometry("1324x1400+-4000+0"); app.zeige_reiter("Gesichter"); app.root.update()
app._teiler_anpassen(); app.root.update()
check("Seite, die passt: kein Rollbalken", not app.roll_seiten["Gesichter"].rollbar(),
      (app.roll_seiten["Gesichter"].cv.winfo_height(), app.seiten["Gesichter"].winfo_reqheight()))
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0b) Nutzer 27.11.2026: „es sollte ohne scrollen funktionieren“ - in der Startgröße kein Rollbalken")
app.passe_fenstergroesse(app.root)
_g0 = gui.lies_geometrie(app.root.geometry())
app.root.geometry(f"{_g0[0]}x{_g0[1]}+-4000+0"); app.root.deiconify(); app.root.update()
_rollt = []
for _ziel in [("taggen", u) for u in ("durchlauf", "ki", "tags", "meta")] + [
        (s, None) for s in ("gesichter", "haustiere", "tageditor", "alben", "verzeichnis", "sicherungen", "bereinigen",
                            "ordnerangaben", "system")]:                                      # Schritt 340: „Alben“
    app.zeige_seite(*_ziel); app.root.update(); app._teiler_anpassen(); app.root.update()
    for _n, _rb in app.roll_seiten.items():
        if _rb.winfo_ismapped() and _rb.rollbar():
            _rollt.append((_ziel, _n, _rb.inhalt.winfo_reqheight(), _rb.cv.winfo_height()))
check("Startgröße: kein Unterreiter und keine Seite braucht einen Rollbalken", not _rollt, (_g0, _rollt))
# Schritt 159 (Nutzer 27.11.2026: „Wie vermeiden wir übrig gebliebenen Platz?“)
_px10 = gui.gui_stil.px(10)
_hoechst = max(app.seiten[n].winfo_reqheight() for n in ("Fotos taggen", "KI-Einstellungen", "Schlagwörter",
                                                         "Metadaten schreiben"))
check("„Fotos taggen“: Optionen genau so hoch wie der höchste Unterreiter (Rest bekommt das Protokoll)",
      abs(app.unter_rahmen.winfo_height() - _hoechst - 2 * _px10) <= 2
      and app.taggen_unten.pack_info()["expand"] in (1, True, "1"),
      (app.unter_rahmen.winfo_height(), _hoechst))
_leer = []
for _s in ("gesichter", "bereinigen"):
    app.zeige_seite(_s); app.root.update(); app._werkzeug_platz(_s); app.root.update()
    _a, _u, _rb = app.werkzeug_teile[_s]
    _platz, _bedarf, _kopf, _mindest = app._werkzeug_masse(_s)
    _frei = _platz - _bedarf - _kopf
    if _frei >= 0 and abs(_rb.winfo_height() - _bedarf) > 2:
        _leer.append((_s, "Inhalt nicht so hoch wie nötig", _rb.winfo_height(), _bedarf))
    if _frei >= 0 and abs(_u.winfo_y() - (_rb.winfo_y() + _rb.winfo_height())) > _px10 + 2:
        _leer.append((_s, "Leiste „Protokoll“ nicht direkt unter dem Inhalt", _u.winfo_y(), _rb.winfo_y()
                      + _rb.winfo_height()))
    if not app.protokoll_offen[_s] and _frei >= _mindest:
        _leer.append((_s, "zu, obwohl Platz für das Protokoll frei", _frei, _mindest))
check("Werkzeug-Seiten: kein eingeklemmter leerer Streifen – Protokoll füllt den Platz oder steht direkt unter "
      "dem Inhalt", not _leer, _leer)
app.protokoll_umschalten("bereinigen", False, manuell=True); app.root.update(); app._werkzeug_platz("bereinigen")
check("Von Hand zugeklappt: die Automatik klappt nicht wieder auf", not app.protokoll_offen["bereinigen"])
app.protokoll_manuell.discard("bereinigen")
check("Fortschrittsbalken erst ab dem ersten Vorgang sichtbar („fetter grauer Balken“)",
      not app.balken.winfo_manager() and app.fortschritt_text.cget("text") == "Bereit.",
      (app.balken.winfo_manager(), app.fortschritt_text.cget("text")))
check("„KI & Kontext“: Regeln und Hauptkategorien nebeneinander",
      app.vars["PROMPT_REGELN"].master.grid_info()["column"] == 0
      and app.vars["HAUPTKATEGORIEN"].master.grid_info()["column"] == 1
      and app.vars["PROMPT_REGELN"].master.grid_info()["row"] == app.vars["HAUPTKATEGORIEN"].master.grid_info()["row"])
check("„Schlagwörter“: die drei eigenen Listen nebeneinander",
      [app.vars[k].grid_info()["column"] for k in ("UNERWUENSCHTE_TAGS", "TAG_SYNONYME", "GESCHUETZTE_TAGS")] == [0, 1, 2]
      and len({app.vars[k].master for k in ("UNERWUENSCHTE_TAGS", "TAG_SYNONYME", "GESCHUETZTE_TAGS")}) == 1)
_l = app.ki_feste_tags_link
check("„KI & Kontext“: Link „Ordner-Angaben“ steht im Satz (Nachbarn links und rechts)",
      len(_l.master.pack_slaves()) == 3 and _l.master.pack_slaves()[1] is _l
      and _l.master.grid_info()["sticky"] == "w", _l.master.pack_slaves())
_l.event_generate("<Button-1>"); app.root.update()
check("Klick auf den Link führt zum Unterreiter „Durchlauf“", app.aktiv_unter == "durchlauf")
check("Auswahllisten: eigener, großer Pfeil im Feldrahmen",
      "Fq.Combobox.downarrow" in str(gui.ttk.Style().layout("TCombobox")))
def _hat_hinweis(w):
    return bool(w.bind("<Enter>"))
_ohne = [(k, w.winfo_class(), str(w.cget("text")) if "text" in w.keys() else "")
         for k, (_u, ws) in app.feld_widgets.items() for w in ws if not _hat_hinweis(w)]
_ohne += [(k, "Label", l.cget("text")) for k, l in getattr(app, "pfad_beschriftungen", {}).items()
          if not _hat_hinweis(l)]
check("Nutzer 27.11.2026 („Info fehlt!“): jede Beschriftung und jedes Feld einer Einstellung hat einen Hinweis",
      not _ohne, _ohne)
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0a) Fenster: Größe, Lage und Reiter werden gemerkt (Schritt 82)")
app.root.geometry("1324x700+-4000+0"); app.root.deiconify(); app.root.update()
app.zeige_reiter("Gesichter"); app.root.update()
app.fenster_merken()
_merk = json.load(open(app.fenster_merker(), encoding="utf-8"))
check("Gemerkt: Reiter, Geometrie, nicht maximiert", _merk.get("reiter") == "Gesichter" and not _merk.get("maximiert")
      and gui.lies_geometrie(_merk.get("geometrie")) is not None, _merk)
app.zeige_reiter("Fotos taggen"); app.fenster_platzieren(); app.root.update()
_g = gui.lies_geometrie(app.root.geometry())
_ber = gui.arbeitsbereich(app.root)
check("Beim Platzieren: letzter Reiter zurück, Fenster im Arbeitsbereich",
      app._reiter_name() == "Gesichter" and _g[0] >= _ber[0] and _g[1] >= _ber[1], (app._reiter_name(), _g, _ber))
os.remove(app.fenster_merker())
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0c) Reiter „Gesichter“ hat eine eigene Ausgabe (Schritt 86)")
app.root.geometry("1324x900+-4000+0"); app.root.deiconify(); app.root.update()
app.zeige_reiter("Fotos taggen"); app.root.update()
app.schreibe("Ergebnis: Aktualisiert: 6 (Testzeile Lauf)")
app.zeige_reiter("Gesichter"); app.root.update()
# Schritt 159: anfangs zu – außer es ist unter dem Inhalt Platz frei, dann füllt es ihn von selbst
check("Schritt 151/159: Protokoll der Werkzeug-Seite zu („▸ Protokoll anzeigen“) oder bei freiem Platz offen",
      ("anzeigen" in app.protokoll_kopf["gesichter"].cget("text") and not app.log_gesichter.winfo_ismapped())
      or ("ausblenden" in app.protokoll_kopf["gesichter"].cget("text") and app.protokoll_offen["gesichter"]),
      app.protokoll_kopf["gesichter"].cget("text"))
app.protokoll_umschalten("gesichter", True); app.root.update()
check("Im Reiter „Gesichter“: Lauf-Ausgabe ausgeblendet, eigene Ausgabe leer sichtbar",
      app.log_gesichter.winfo_ismapped() and not app.log_lauf.winfo_ismapped()
      and app.log_gesichter.get("1.0", "end").strip() == "")
app._ausgabe_fuer("gesichter"); app.schreibe("Gesichter: 7 Foto(s) untersucht (Testzeile)")
app.zeige_reiter("Fotos taggen"); app.root.update()
check("Zurück im Tagging-Reiter: Lauf-Ausgabe wieder da, Gesichter-Zeile nicht darin",
      app.log_lauf.winfo_ismapped() and "Testzeile Lauf" in app.log_lauf.get("1.0", "end")
      and "Testzeile)" not in app.log_lauf.get("1.0", "end"))
app.zeige_reiter("Gesichter"); app.root.update()
check("Gesichter-Ausgabe bleibt beim Hin- und Herwechseln erhalten",
      "Gesichter: 7 Foto(s)" in app.log_gesichter.get("1.0", "end"))
check("Rollbalken folgt der sichtbaren Ausgabe", str(app.ausgabe_balken.cget("command")).endswith("yview")
      and app.log_gesichter.cget("yscrollcommand") != "")
# Schritt 95: „Ordner bereinigen“/„Sicherungen“ mit eigener Ausgabe und eigener Fortschrittszeile
app.zeige_reiter("Fotos taggen"); app.root.update()
app.fortschritt_text.configure(text="Fertig nach 5 s. Ergebnis: Lauf (Testzeile)")
app.zeige_reiter("Ordner bereinigen"); app.root.update()
app._ausgabe_fuer("werkzeuge"); app.schreibe("Umbenannt: 9 | Fehler: 0 (Testzeile Bereinigen)")
check("Schritt 151: eine Aufgabe klappt das Protokoll ihrer Seite auf", app.protokoll_offen["bereinigen"])
app.fortschritt_text.configure(text="Fertig nach 0 s.  Umbenannt: 9 | Fehler: 0"); app.balken.configure(value=100)
app.zeige_reiter("Fotos taggen"); app.root.update()
check("Zurück aus „Ordner bereinigen“: Umbenennen-Meldungen unten weg, Lauf-Ausgabe und -Fortschritt wieder da",
      app.log_lauf.winfo_ismapped() and "Testzeile Bereinigen" not in app.log_lauf.get("1.0", "end")
      and "Testzeile Lauf" in app.log_lauf.get("1.0", "end")
      and app.fortschritt_text.cget("text") == "Fertig nach 5 s. Ergebnis: Lauf (Testzeile)",
      (app.fortschritt_text.cget("text"),))
app.zeige_reiter("Sicherungen"); app.protokoll_umschalten("sicherungen", True); app.root.update()
check("„Sicherungen“ zeigt dieselbe Werkzeug-Ausgabe samt ihrer Fortschrittszeile",
      app.ausgaben["werkzeuge"].winfo_ismapped() and "Testzeile Bereinigen" in app.ausgaben["werkzeuge"].get("1.0", "end")
      and "Umbenannt: 9" in app.fortschritt_text.cget("text"), app.fortschritt_text.cget("text"))
app._ausgabe_fuer("lauf")
for _w in app.ausgaben.values():
    _w.configure(state="normal"); _w.delete("1.0", "end"); _w.configure(state="disabled")
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0b) Eigene Synonyme: kleines Feld, Knopf „In Bibliothek übernehmen“ (Schritt 80)")
_feld = app.vars["TAG_SYNONYME"]
_feld_vorher = _feld.get("1.0", "end-1c")
check("Feld 'Eigene Synonyme' ist zweizeilig", int(_feld.cget("height")) == 2, _feld.cget("height"))
_bib_alt, ft.BIBLIOTHEK_ORDNER = ft.BIBLIOTHEK_ORDNER, tempfile.mkdtemp()
_frage, _info, _fehler = gui.messagebox.askyesno, gui.messagebox.showinfo, gui.messagebox.showerror
_meldungen = []
gui.messagebox.askyesno = lambda *a, **k: True
gui.messagebox.showinfo = lambda *a, **k: _meldungen.append(a[1])
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: _meldungen.append("FEHLER " + a[1])
try:
    _feld.delete("1.0", "end"); _feld.insert("1.0", "falsch ohne Gleichheitszeichen")
    check("Fehlerhafte Zeile: nichts übernommen, Feld bleibt", app.synonyme_in_bibliothek() is None
          and _feld.get("1.0", "end").strip() and _meldungen[-1].startswith("FEHLER"), _meldungen[-1:])
    _feld.delete("1.0", "end"); _feld.insert("1.0", "homag = HOMAG\nhunde = Hund")
    check("Übernehmen schreibt 2 Einträge und leert das Feld", app.synonyme_in_bibliothek() == 2
          and _feld.get("1.0", "end").strip() == "", _meldungen[-1:])
    _datei = open(os.path.join(ft.BIBLIOTHEK_ORDNER, "de", "Eigene_Synonyme.txt"), encoding="utf-8").read()
    check("Einträge stehen in Eigene_Synonyme.txt", "homag = HOMAG" in _datei and "hunde = Hund" in _datei)
    check("Leeres Feld: nur Hinweis", app.synonyme_in_bibliothek() is None)
finally:
    gui.messagebox.askyesno, gui.messagebox.showinfo, gui.messagebox.showerror = _frage, _info, _fehler
    gui.messagebox.showwarning = gui.messagebox.showinfo
    ft.BIBLIOTHEK_ORDNER = _bib_alt
    ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    _feld.delete("1.0", "end"); _feld.insert("1.0", _feld_vorher)        # spätere Prüfungen brauchen den Inhalt
    gui.speichere_einstellungen(app.werte(), app.einstellungs_pfad)

print("1) Programm-Knöpfe unter „Technik & System“ (vorher Menü „Einstellungen ▾“, Schritt 151)")
eintraege = list(app.programm_knoepfe)
check("Alles exportieren/importieren (Schritt 173), Sichern, Laden, Sicherungen öffnen, Desktop-Verknüpfung "
      "(Schritt 75), Zurücksetzen, Beispielfotos (Schritt 296) vorhanden - „Bibliotheken öffnen“ nur noch bei „Pfade“ (495)",
      sorted(eintraege) == sorted(["export", "import", "sichern", "laden", "auto", "beispiel_holen", "beispiel_loeschen",
                                   "verknuepfung_startmenue", "verknuepfung_desktop", "albums", "zuruecksetzen"])
      # Schritt 220: Schlüssel statt Beschriftung - die Beschriftung kommt aus haupt.json
      and app.programm_knoepfe["export"].cget("text") == "Alles exportieren …", eintraege)
# Schritt 495 (Nutzer 20.12.2026: „Mir gefällt die Seite nicht … Buttons in verschachtelter Anordnung“): je Thema eine Karte
check("… je Thema eine eigene Karte mit Überschrift (Schritt 495)", {k: g.cget("text") for k, g in app.programm_gruppen.items()}
      == {"sprache": "Sprache", "starten": "Fotiqueta starten", "umzug": "Auf einen neuen Rechner umziehen",
          "einstellungen": "Einstellungen sichern", "beispielfotos": "Beispielfotos", "albums": "Fotiqueta Albums",
          "zuruecksetzen": "Zurücksetzen"},
      {k: g.cget("text") for k, g in getattr(app, "programm_gruppen", {}).items()})
check("… jeder Knopf steht in der Karte seines Themas", all(
      str(app.programm_knoepfe[k]).startswith(str(app.programm_gruppen[g]) + ".") for g, ks in (
          ("starten", ("verknuepfung_startmenue", "verknuepfung_desktop")), ("umzug", ("export", "import")),
          ("einstellungen", ("sichern", "laden", "auto")), ("beispielfotos", ("beispiel_holen", "beispiel_loeschen")),
          ("albums", ("albums",)), ("zuruecksetzen", ("zuruecksetzen",))) for k in ks))
check("… „Zurücksetzen“: weiße Karte wie die anderen, nur der Knopf ist rot (Schritt 516)",
      app.programm_knoepfe["zuruecksetzen"].art == "stopp"
      and str(app.programm_gruppen["zuruecksetzen"].cget("style")) == "Gruppe.TLabelframe")
# Schritt 495 (Nutzer 20.12.2026: „Und Fotiqueta Albums installieren“): Karte „Fotiqueta Albums“
_VK = sys.modules["ft_verknuepfung"]
_echt_exe, _echt_adr, _echt_oe = _VK.albums_exe, gui.oeffne_adresse, gui.oeffne
_geoeffnet = []
gui.oeffne_adresse = lambda a: _geoeffnet.append(("adresse", a))
gui.oeffne = lambda p: _geoeffnet.append(("datei", p))
try:
    _VK.albums_exe = lambda ordner=None: None
    app.albums_knopf_zeigen()
    check("Fotiqueta Albums fehlt: Knopf „Installieren …“", app.programm_knoepfe["albums"].cget("text") == "Installieren …")
    app.albums_klick()
    check("... öffnet die Download-Seite auf GitHub",
          _geoeffnet == [("adresse", "https://github.com/Weberbeis/fotiqueta-albums/releases")], _geoeffnet)
    _VK.albums_exe = lambda ordner=None: r"C:\Programme\Fotiqueta Albums\Fotiqueta-Albums.exe"
    app.albums_knopf_zeigen()
    check("Fotiqueta Albums da: Knopf „Öffnen“", app.programm_knoepfe["albums"].cget("text") == "Öffnen")
    del _geoeffnet[:]
    app.albums_klick()
    check("... startet die EXE", _geoeffnet == [("datei", r"C:\Programme\Fotiqueta Albums\Fotiqueta-Albums.exe")], _geoeffnet)
finally:
    _VK.albums_exe, gui.oeffne_adresse, gui.oeffne = _echt_exe, _echt_adr, _echt_oe
    app.albums_knopf_zeigen()
_ad = tempfile.mkdtemp()
check("albums_exe: ohne Verknüpfung nichts gefunden", _VK.albums_exe(_ad) is None)
_hs = __import__("ft_sprache").eintrag("haupt", "programm")
check("… alte Zeilen „Neuer Rechner:/Sonstiges:“ und der Satz über das zweite Fenster entfernt",
      not any(k in _hs for k in ("gruppe_sonstiges", "ein_fenster", "bibliotheken")))

print("2) Einstellungen sichern (in Datei)")
ziel = os.path.join(tmp, "Export", "meine.json")
gui.filedialog.asksaveasfilename = lambda **k: ziel
antworten.clear(); app.einstellungen_sichern()
daten = json.load(open(ziel, encoding="utf-8"))
check("Datei enthält eigene Synonyme", daten.get("TAG_SYNONYME") == EIGEN, daten.get("TAG_SYNONYME"))
check("Datei enthält Version und Zeitpunkt", daten.get("_fotiqueta") == ft.VERSION and "_gesichert" in daten)
check("Bestätigung mit Pfad", any(ziel in a for a in antworten), antworten)

print("3) Zurücksetzen sichert vorher automatisch")
ja[0] = True; antworten.clear()
# Schritt 143: nur die NEUE Sicherung zählen - „In Bibliothek übernehmen“ oben legt schon eine an (vorher hing das
# Ergebnis davon ab, ob beide in dieselbe Sekunde fielen und sich überschrieben)
_vorher = set(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "*.json")))
app.standardwerte()
auto = sorted(set(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "Einstellungen_*.json"))) - _vorher)
check("Automatische Sicherung angelegt", len(auto) == 1, auto)
check("Sicherung enthält eigene Synonyme", auto and json.load(open(auto[0], encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
check("Synonyme danach auf Standard", app.werte()["TAG_SYNONYME"] == gui.STANDARD["TAG_SYNONYME"])
check("Bilderordner bleibt", app.werte()["BILD_ORDNER"] == r"D:\Fotos")
check("Meldung nennt die Sicherung", any("gesichert in" in a and auto[0] in a for a in antworten), antworten)
ja[0] = False; antworten.clear()
app.vars["TAG_SYNONYME"].insert("end", "\nnochwas = Test")
app.standardwerte()
check("Abbrechen: nichts zurückgesetzt, keine neue Sicherung", "nochwas = Test" in app.werte()["TAG_SYNONYME"]
      and len(set(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "*.json"))) - _vorher) == 1)
_s1 = gui.auto_sicherung(app.werte(), pf); _s2 = gui.auto_sicherung(app.werte(), pf)
check("Schritt 143: zwei Sicherungen in derselben Sekunde überschreiben sich nicht", _s1 != _s2
      and os.path.isfile(_s1) and os.path.isfile(_s2), (_s1, _s2))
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
      and any("keine Fotiqueta-Einstellungen" in a for a in antworten), antworten)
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
titel = [r.cget("text") for r in rahmen(app.seiten_flaeche)]
check("Beschriftete Rahmen wie im Prototyp (Schritt 152)", all(t in titel for t in (
    "Ablauf", "Welche Bilder überspringen?", "Ordner-Angaben (gelten auch für Unterordner)",
    "Ortsdaten (GPS & OpenStreetMap)", "Was die KI erfährt", "Inhaltliche Regeln für die KI", "Hauptkategorien",
    "Tag-Anzahl & Angleichen", "Prüfung", "Eigene Listen & Bibliotheken", "Tag-Hierarchie",  # 27.11.2026: ohne
    "Vorhandene Metadaten", "Datei, Norm & Bericht", "Alle vorhandenen Tags ersetzen",    #   scrollen, enger
    "Sicherungs-Einstellungen", "Gesicherte Läufe & einzelne Fotos verwalten",   # „Ordner bereinigen“: Schritt-
    "KI-Server & Modell-Parameter", "Pfade", "Sprache", "Zurücksetzen")), titel)   # Schritt 495: Karten statt „Programm“                  #   Karten (Schritt 158, test_v15)
def rahmen_von(feld):
    w = app.vars[feld] if not isinstance(app.vars[feld], gui.tk.Variable) else app.feld_widgets[feld][1][-1]
    while w is not None and not isinstance(w, gui.ttk.LabelFrame):
        w = w.master
    return w.cget("text") if w is not None else None
check("„KI & Kontext“ bündelt, was die KI erfährt (vorher auf drei Reiter verteilt)",
      {rahmen_von(k) for k in ("AUFNAHMEZEIT_AN_KI", "TAGESZEIT_PRUEFEN", "VORHANDENE_TAGS_ALS_KONTEXT",
                               "VORHANDENE_TAGS_ALS_VORLAGE", "ORDNERNAME_AN_KI")} == {"Was die KI erfährt"})
check("„Technik & System“: KI-Server, Adresse und Modell-Parameter", {rahmen_von(k) for k in (
      "LM_STUDIO_URL", "MAX_BILDSEITE", "KI_TEMPERATUR", "MAX_ANTWORT_TOKENS", "KI_TIMEOUT",
      "KI_MAX_FEHLER_FOLGE")} == {"KI-Server & Modell-Parameter"}
      and str(app.feld_widgets["LM_STUDIO_URL"][1][-1]).startswith(str(app.ansichten["system"])))
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
check("Modus 'normal' aus den Schaltern", app.modus.get() == "normal", app.modus.get())
app.seg_knoepfe["vergleich"].event_generate("<Button-1>"); app.root.update()
check("Modus-Umschalter „Vergleichsmodus“ setzt NUR_VERGLEICHEN (Schritt 151)", app.vars["NUR_VERGLEICHEN"].get() is True
      and app.vars["NUR_ANALYSIEREN"].get() is False and app.modus.get() == "vergleich")
_vn = [w for w in app.vergleich_name_zeile.winfo_children() if isinstance(w, gui.ttk.Entry)][0]
check("Vergleichsmodus: Feld „Bezeichnung“ bedienbar", not _vn.instate(["disabled"]))
app.vars["VERGLEICH_NAME"].set("Test-Bezeichnung"); app.setze_modus("normal"); app.root.update()
check("Normaler Durchlauf: Feld „Bezeichnung“ ausgegraut, Wert bleibt (Nutzer 27.11.2026)",
      _vn.instate(["disabled"]) and app.vars["VERGLEICH_NAME"].get() == "Test-Bezeichnung")
app.vars["VERGLEICH_NAME"].set(""); app.setze_modus("vergleich"); app.root.update()
check("… Umschalter zeigt den Modus (blau) und das Schild „Fotos bleiben unverändert“",
      app.seg_knoepfe["vergleich"].cget("bg") == gui.AKZENT and "unverändert" in app.sicherung_schild.cget("text"))
app.vars["NUR_ANALYSIEREN"].set(True); app.root.update()
check("Geladene Einstellung (NUR_ANALYSIEREN) wählt 'Nur analysieren'", app.modus.get() == "analyse"
      and app.seg_knoepfe["analyse"].cget("bg") == gui.AKZENT, app.modus.get())
app.setze_modus("normal"); app.root.update()
check("Nutzer 27.11.2026 „Nie ohne Sicherung“: kein Häkchen zum Abschalten, nicht in den Einstellungen",
      "SICHERUNG_ERSTELLEN" not in app.vars and all(f[0] != "SICHERUNG_ERSTELLEN" for f in gui.FELDER))
check("Normaler Durchlauf: immer grünes Schild „Sicherung aktiv“", "aktiv" in app.sicherung_schild.cget("text")
      and app.sicherung_schild.cget("fg") == gui.GRUEN, app.sicherung_schild.cget("text"))
gui.ft.SICHERUNG_ERSTELLEN = False
_fe = gui.uebernehme_einstellungen(app.werte(), pruefe=gui.TAGEDITOR_PRUEFT)   # Bilderordner D:\Fotos gibt es nicht
check("Übernehmen der Einstellungen schaltet die Sicherung immer ein", not _fe and gui.ft.SICHERUNG_ERSTELLEN is True, _fe)
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
_ohne = sorted({k for ks in gui.MODUS_AUS.values() for k in ks} - set(app.feld_widgets))
check("Schritt 281: jede Einstellung in MODUS_AUS hat Elemente zum Ausgrauen (sonst wirkt der Eintrag still nicht)",
      not _ohne, _ohne)
# Schritt 152: Ausgrauen je Modus (vorsichtig: nur, was sicher nicht wirkt)
def grau(k):
    if k not in app.feld_widgets:
        return False
    w = app.feld_widgets[k][1][-1]
    return (w.cget("fg") == gui.HELLGRAU) if isinstance(w, gui.tk.Text) else w.instate(["disabled"])
app.setze_modus("vergleich"); app.root.update()
check("Vergleichsmodus: „Datei & Norm“ ausgegraut (schreibt nichts in die Fotos)",
      grau("IPTC_NORMGERECHT"))
check("Schritt 281: Vergleichsmodus – „Schon mit diesem KI-Modell getaggte überspringen“ ausgegraut (wirkt dort nicht)",
      grau("GLEICHES_MODELL_UEBERSPRINGEN") and not grau("BEREITS_GETAGGTE_UEBERSPRINGEN")
      and not grau("EXIFTOOL_MARKER_UEBERSPRINGEN") and not grau("PROBLEMBILDER_UEBERSPRINGEN"))
check("… KI-Optionen und „Frühere KI-Tags ersetzen“ bleiben bedienbar (wirken auf den Vergleich)",
      not any(grau(k) for k in ("AUFNAHMEZEIT_AN_KI", "KI_TAGS_ERSETZEN", "ALLE_TAGS_ERSETZEN", "BESTAND_ANGLEICHEN")))
app.setze_modus("analyse"); app.root.update()
check("Nur analysieren: KI & Kontext, Schlagwörter, Metadaten und Probelauf ausgegraut",
      all(grau(k) for k in ("AUFNAHMEZEIT_AN_KI", "PROMPT_REGELN", "HAUPTKATEGORIEN", "KI_MIN_TAGS",
                            "UNERWUENSCHTE_TAGS", "KI_TAGS_ERSETZEN", "PROBELAUF_AKTIV", "PROBELAUF_ANZAHL")))
check("… CSV-Bericht bleibt bedienbar", not grau("CSV_EXPORTIEREN"))
check("Schritt 281: … Überspringen, Schärfe-Grenze und Ortsdaten ausgegraut (Nur analysieren liest nur Metadaten)",
      all(grau(k) for k in ("GLEICHES_MODELL_UEBERSPRINGEN", "BEREITS_GETAGGTE_UEBERSPRINGEN", "EXIFTOOL_MARKER_UEBERSPRINGEN",
                            "PROBLEMBILDER_UEBERSPRINGEN", "UNSCHAERFE_HINWEIS", "UNSCHAERFE_GRENZE",
                            "GPS_ZU_ORT_AUFLOESEN", "GEO_MAX_FEHLER", "ORTSNAMEN_VORSILBEN_ENTFERNEN")))
check("… Hinweis „ausgegraute Optionen wirken in diesem Modus nicht“", "ausgegraut" in app.modus_info.cget("text"))
_st = gui.ttk.Style()
check("Ausgegraute Beschriftung behält den weißen Hintergrund (Nutzer 27.11.2026)",
      _st.lookup("TLabel", "background", ["disabled"]) == gui.KARTE
      and _st.lookup("TCheckbutton", "background", ["disabled"]) == gui.KARTE)
check("„verarbeiteten Bildern stoppen“ wird mit dem Probelauf grau", any(
      isinstance(w, gui.ttk.Label) and w.cget("text") == "verarbeiteten Bildern stoppen" and w.instate(["disabled"])
      for w in app.feld_widgets["PROBELAUF_ANZAHL"][1]))
app.setze_modus("normal"); app.root.update()
check("Normaler Durchlauf: alles wieder bedienbar (außer der Vergleichs-Bezeichnung), Werte unverändert",
      not any(grau(k) for k in app.feld_widgets if k != "VERGLEICH_NAME") and "ausgegraut" not in
      app.modus_info.cget("text") and app.vars["KI_MIN_TAGS"].get() != "")
# Schritt 152: „Hilfe zu dieser Seite“ + F1 -> passender Teil der Anleitung
_geoeffnet = []
_alt_oh = gui.oeffne_hilfe
gui.oeffne_hilfe = lambda teil: _geoeffnet.append(teil)
_hilfe_soll = (("taggen", "durchlauf", "04_Fotos_taggen"), ("taggen", "ki", "10_KI"),      # Schritt 168: neu nummeriert
               ("taggen", "tags", "09_Schlagwoerter"), ("taggen", "meta", "08_Metadaten_schreiben"),
               ("gesichter", None, "05_Gesichter"), ("tageditor", None, "06_Tag_Editor"),
               ("sicherungen", None, "11_Sicherungen"), ("bereinigen", None, "12_Ordner_bereinigen"),
               ("ordnerangaben", None, "06_Tag_Editor"),                     # Schritt 307
               ("pruefen", None, "12_Ordner_bereinigen"),                    # Schritt 430
               ("verzeichnis", None, "18_Inhaltsverzeichnis"),               # Schritt 560
               ("alben", None, "17_Alben"))                                  # Schritt 340, 376: eigener Teil
for _seite, _unter, _soll in _hilfe_soll:
    app.zeige_seite(_seite, _unter); app.hilfe_oeffnen()
check("Hilfe-Link folgt Seite und Unterreiter (Tag-Editor: eigener Teil 06)",
      _geoeffnet == [s for _, _, s in _hilfe_soll], _geoeffnet)
check("Jede Seite hat den Link „Hilfe zu dieser Seite“", set(app.hilfe_links) == set(app.ansichten)
      and all("Hilfe" in l.cget("text") for l in app.hilfe_links.values()))
check("F1 ist im Hauptfenster belegt", bool(app.root.bind("<F1>")))
gui.oeffne_hilfe = _alt_oh
# Regler: modern, ganze Stufen, folgen der Variable (Nutzer 27.11.2026)
_rg = app.gesichter_regler["GESICHT_VORSCHLAEGE"]
check("Regler im modernen Stil", str(_rg.cget("style")) == "Fq.Horizontal.TScale")
_rg.set(1.4); app.root.update()
check("… rastet auf ganze Stufen ein", app.vars["GESICHT_VORSCHLAEGE"].get() == 1, app.vars["GESICHT_VORSCHLAEGE"].get())
app.vars["GESICHT_VORSCHLAEGE"].set(-2); app.root.update()
check("… „Standardwerte“ o. ä. bewegt den Knopf mit", abs(float(_rg.get()) + 2) < 0.01, _rg.get())
app.vars["GESICHT_VORSCHLAEGE"].set(0)
_x = [app.gesichter_regler[k].winfo_rootx() for k in ("GESICHT_VORSCHLAEGE", "GESICHT_GRUPPIERUNG")]
check("… beide Regler beginnen an derselben Stelle", _x[0] == _x[1] or not app.gesichter_regler[
      "GESICHT_VORSCHLAEGE"].winfo_ismapped(), _x)
# Schritt 155: Seite „Gesichter“ in drei Schritten mit Stand (Prototyp)
_basis = {"verfuegbar": True, "grund": "", "gelernt": 0, "personen": 0, "ordner": True, "dateien": 10,
          "nicht_durchsucht": 10, "offen": (0, 0), "bibliothek": True}
_k = app.gs_karten
app.gesichter_schritte_zeigen(dict(_basis, bibliothek=False))
check("Ohne Foto-Bibliothek: Schritt 1 gesperrt, 2 und 3 warten, Statuszeile „Foto-Bibliothek wählen“ (Nutzer 27.11.2026)",
      not _k["lernen"][5].aktiv and "Foto-Bibliothek" in _k["lernen"][3].cget("text")
      and _k["suchen"][3].cget("text") == "erst nach Schritt 1" and "Foto-Bibliothek wählen" in app.gs_weiter.cget("text"))
app.gesichter_schritte_zeigen(dict(_basis))
check("Ohne Schritt 1 keine Zahl in Schritt 2", _k["suchen"][3].cget("text") == "erst nach Schritt 1")
check("Nichts gelernt: Schritt 1 rot und als nächster blau umrahmt, Statuszeile „Weiter mit Schritt 1“",
      "nie gelernt" in _k["lernen"][3].cget("text") and _k["lernen"][3].cget("fg") == gui.ROT
      and int(_k["lernen"][0].cget("highlightthickness")) == 2 and "Schritt 1" in app.gs_weiter.cget("text"))
check("… Schritt 3 wartet (gesperrt)", not _k["zuordnen"][5].aktiv)
app.gesichter_schritte_zeigen(dict(_basis, gelernt=4721, personen=83))
check("Gelernt, Ordner nicht durchsucht: Schritt 2 ist der nächste („offen · 10 von 10 Fotos“)",
      _k["suchen"][3].cget("text") == "offen · 10 von 10 Fotos" and int(_k["suchen"][0].cget("highlightthickness")) == 2
      and "4.721" in _k["lernen"][3].cget("text"))
app.gesichter_schritte_zeigen(dict(_basis, gelernt=4721, personen=83, nicht_durchsucht=0, offen=(37, 21)))
check("Alles durchsucht: Schritt 3 „37 offen“, grüne Statuszeile mit „Jetzt zuordnen“",
      _k["zuordnen"][3].cget("text") == "37 offen" and app.gesichter_status.cget("fg") == gui.GRUEN
      and "37 Gesichter in 21 Fotos" in app.gesichter_status.cget("text") and "zuordnen" in app.gs_weiter.cget("text"))
check("… Zahl-Schild „37“ bei „Gesichter“ in der Seitenleiste", app.nav_zahl["gesichter"].cget("text") == "37"
      and bool(app.nav_zahl["gesichter"].winfo_manager()))
app.gesichter_schritte_zeigen(dict(_basis, gelernt=4721, personen=83, nicht_durchsucht=0))
check("Nichts offen: kein „Weiter“, statt der Zahl ein grünes ✓ (Schritt 308)", app.gs_weiter.cget("text") == ""
      and app.nav_zahl["gesichter"].cget("text") == "✓" and bool(app.nav_zahl["gesichter"].winfo_manager()))
_gst = app.gesichter_stand(os.path.join(tempfile.mkdtemp(), "gibt_es_nicht"))
check("Stand ohne Bilderordner: kein Absturz, Ordner fehlt", _gst["ordner"] is False and _gst["dateien"] == 0)
# Schritt 403: ein Häkchen statt der Statuszeile - dasselbe wie auf der Seite „Gesichter“
_gh = app.gesichter_haken
_hu = [w for w in _gh.master.master.winfo_children() if w.winfo_manager() == "grid"
       and int(w.grid_info()["row"]) > int(_gh.master.grid_info()["row"])]
_th, _tz = app.mitsuchen["TIERE_IM_LAUF"]
check("Schritt 403/405: unter dem Gesichter-Häkchen die Haustiere, ganz unten „Rechner herunterfahren“", len(_hu) == 2
      and _th.master in _hu and [str(w.cget("variable")) for w in _hu if w is not _th.master] == [str(app.herunterfahren)]
      and int(_th.master.grid_info()["row"]) < int(next(w for w in _hu if w is not _th.master).grid_info()["row"]), _hu)
_tk = app.feld_widgets["TIERE_IM_LAUF"][1]
check("Schritt 405: Haustiere - dieselbe Variable und derselbe Text wie auf der Seite „Haustiere“", len(_tk) == 1
      and str(_tk[0].cget("variable")) == str(_th.cget("variable")) and _tk[0].cget("text") == _th.cget("text"))
_tv = (app.vars["TIERE_IM_LAUF"].get(), app.vars["TIERE_IM_VERGLEICH"].get())
app.setze_modus("vergleich"); app.vars["TIERE_IM_LAUF"].set(True); app.vars["TIERE_IM_VERGLEICH"].set(False); app.root.update()
check("… Vergleichsmodus: Zusatz nennt „Haustiere“", "„Haustiere“" in _tz.cget("text"), _tz.cget("text"))
app.vars["TIERE_IM_LAUF"].set(_tv[0]); app.vars["TIERE_IM_VERGLEICH"].set(_tv[1])
app.setze_modus("analyse"); app.root.update()
check("Häkchen „Gesichter“ unter „Durchlauf“: bei „Nur analysieren“ ausgegraut", str(_gh.cget("state")) == "disabled")
app.setze_modus("normal"); app.vars["GESICHTER_IM_LAUF"].set(True); app.root.update()
check("… normal: bedienbar, ohne Zusatz", str(_gh.cget("state")) == "normal" and app.gesichter_zeile.cget("text") == "")
_gk = [w for w in app.feld_widgets["GESICHTER_IM_LAUF"][1] if w is not _gh]
check("… dieselbe Variable wie auf der Seite „Gesichter“", len(_gk) == 1 and str(_gk[0].cget("variable"))
      == str(_gh.cget("variable")) == str(app.vars["GESICHTER_IM_LAUF"]) and _gk[0].cget("text") == _gh.cget("text"))
_gh.invoke(); app.root.update()
check("… Klick schaltet die Einstellung aus", not app.vars["GESICHTER_IM_LAUF"].get() and app.werte()["GESICHTER_IM_LAUF"] in (False, 0))
_gk[0].invoke(); app.root.update()
check("… und dort wieder an", "selected" in _gh.state())
_gv = app.vars["GESICHTER_IM_VERGLEICH"].get()
app.setze_modus("vergleich"); app.vars["GESICHTER_IM_VERGLEICH"].set(False); app.root.update()
check("… Vergleichsmodus ohne „auch im Vergleichsmodus“: Zusatz sagt es", "nicht im Vergleichsmodus" in app.gesichter_zeile.cget("text"))
app.vars["GESICHTER_IM_VERGLEICH"].set(True); app.root.update()
check("… mit: kein Zusatz", app.gesichter_zeile.cget("text") == "")
app.vars["GESICHTER_IM_VERGLEICH"].set(_gv); app.setze_modus("normal"); app.vars["GESICHTER_IM_LAUF"].set(False); app.root.update()
check("Seitentitel im tiefen Blau, Rahmentitel im dunklen Blau",
      _st.lookup("Gruppe.TLabelframe.Label", "foreground") == gui.AKZENT_DUNKEL)
_fehlt = [t for t in set(gui.HILFE_TEILE.values()) if not gui.hilfe_pfad(t)]
check("Jeder verlinkte Teil der Anleitung liegt als PDF im Ordner „Anleitung“", not _fehlt, _fehlt)
app.zeige_seite("taggen", "durchlauf")
check("Start und Aktionen nur auf der Seite „Fotos taggen“ (nicht in den Werkzeugen, Schritt 98)",
      str(app.start_stopp.knopf).startswith(str(app.ansichten["taggen"]))
      and str(app.problem_knopf).startswith(str(app.ansichten["taggen"])))
check("Seitenleiste: Workflow in der Reihenfolge der Arbeit, dann Werkzeuge und System (Schritt 307)",
      list(app.nav) == ["pruefen", "bereinigen", "ordnerangaben", "taggen", "gesichter", "haustiere", "tageditor", "alben",
                        "verzeichnis", "sicherungen", "system"], list(app.nav))       # Schritt 188: „Haustiere“; 340: „Alben“
# Start/Stopp (Nutzer 27.11.2026 ein Knopf; Schritt 484: links Start/Pause, rechts immer Stoppen)
_k, _s, _aufrufe = app.start_stopp.knopf, app.start_stopp.stopp_anzeige, []
_alt_start, _alt_stopp, _alt_laeuft = app.starten, app.stoppen, app.lauf.laeuft
_alt_pause = app.pause_umschalten
app.starten, app.stoppen = (lambda *a: _aufrufe.append("start")), (lambda: _aufrufe.append("stopp"))
app.pause_umschalten = lambda: _aufrufe.append("pause")
check("Bereit: „▶ Start“, „■ Stoppen“ grau daneben", "Start" in _k.cget("text") and _k.art == "primaer" and _k.aktiv
      and "Stoppen" in _s.cget("text") and not _s.aktiv)
app.aufgabe_pausierbar = True                            # Schritt 492
app.start_knopf.configure(state="disabled"); app.stopp_knopf.configure(state="normal")
check("Läuft: links „⏸ Pause“, rechts „■ Stoppen“ (rot, bedienbar)", "Pause" in _k.cget("text") and _s.art == "stopp" and _s.aktiv)
_k.invoke()
check("… in der ersten Sekunde gesperrt (kein Pausieren durch Doppelklick)", _aufrufe == [], _aufrufe)
app.start_stopp._gesperrt_bis = 0; app.start_stopp.zeigen(); _k.invoke()
check("… danach pausiert ein Klick links", _aufrufe == ["pause"], _aufrufe)
_s.invoke()
check("… und ein Klick rechts stoppt den Lauf", _aufrufe == ["pause", "stopp"], _aufrufe)
app.lauf.laeuft = lambda: True; app.lauf.stopp_gewuenscht = True; app.stopp_knopf.configure(state="disabled")
check("Nach dem Stopp: rechts grau „Wird gestoppt …“ bis das Foto fertig ist", "gestoppt" in _s.cget("text") and not _s.aktiv
      and not _k.aktiv)
app.lauf.laeuft, app.lauf.stopp_gewuenscht = _alt_laeuft, False
app.start_knopf.configure(state="normal"); _k.invoke()
check("Laufende: wieder „▶ Start“, Klick startet", "Start" in _k.cget("text") and _aufrufe == ["pause", "stopp", "start"], _aufrufe)
app.pause_umschalten = _alt_pause
check("Stellvertreter melden ihren Zustand wie ttk-Knöpfe", app.start_knopf.cget("state") == "normal"
      and app.stopp_knopf.cget("state") == "disabled")
app.starten, app.stoppen = _alt_start, _alt_stopp
# Schritt 211: Statuszeile aus der Kennung der Zeile (ft_ausgabe), nicht aus dem Text
app.aktualisiere_statuszeile("Bestandsaufnahme: …", {"art": "bestand", "gesamt": 394, "getaggt": 212, "offen": 182})
app.aktualisiere_statuszeile("Modell: qwen3-vl-8b-instruct", {"art": "modell", "modell": "qwen3-vl-8b-instruct"})
app.aktualisiere_statuszeile("Bestandsaufnahme: 1 Bilder | Offen: 1")         # ohne Kennung: ändert nichts
check("Statuswerte aus der Bestandsaufnahme", [app.status_werte[k].cget("text").strip() for k in
      ("gesamt", "offen", "getaggt")] == ["394", "182", "212"])
app.aktualisiere_statuszeile("Bestand nach dem Lauf: …", {"art": "bestand", "nach_lauf": True, "gesamt": 394,
                                                          "getaggt": 229, "offen": 165})
check("Statuszeile am Laufende aus 'Bestand nach dem Lauf' (Schritt 54)", [app.status_werte[k].cget("text").strip()
      for k in ("gesamt", "offen", "getaggt")] == ["394", "165", "229"])
# Schritt 418: „vor der KI / nach der KI“ bei den Ortsdaten - grau, wenn keine Ortsnamen geholt werden
_w418 = lambda: [str(w.cget("state")) == "disabled" or w.instate(["disabled"]) for w in app.feld_widgets["GPS_ORT_AN_KI"][1]]
app.setze_modus("normal"); app.vars["GPS_ZU_ORT_AUFLOESEN"].set(True); fenster.update(); _a418 = _w418()
app.vars["GPS_ZU_ORT_AUFLOESEN"].set(False); fenster.update(); _b418 = _w418()
check("„GPS verwenden“ aus: auch die Felder darunter grau, die Wahl nicht mehr blau (Schritt 419)",
      all(w.instate(["disabled"]) for k in ("ORTSNAMEN_VORSILBEN_ENTFERNEN", "GEO_MAX_FEHLER") for w in app.feld_widgets[k][1])
      and gui.ttk.Style().lookup("Filter.Toolbutton", "background", ["disabled", "selected"]) == gui.gui_stil.SEG_GRUND)
app.vars["GPS_ZU_ORT_AUFLOESEN"].set(True); fenster.update()
check("Umschalter „vor/nach der KI“: zwei Knöpfe, nur mit Ortsauflösung bedienbar", _a418 == [False, False]
      and _b418 == [True, True], (_a418, _b418))
# Schritt 422: beide Beschriftungen haben auch fett (gewählt) Platz, nichts wird abgeschnitten
import tkinter.font as _tkf
_fett = _tkf.Font(font=(gui.gui_stil.SCHRIFT, 9, "bold"))
_pad = 2 * gui.gui_stil.px(12)
_eng = []
for _an in (True, False):
    app.vars["GPS_ORT_AN_KI"].set(_an); fenster.update()
    _eng += [(w.cget("text"), w.winfo_reqwidth() - _pad, _fett.measure(w.cget("text"))) for w in app.feld_widgets["GPS_ORT_AN_KI"][1]]
app.vars["GPS_ORT_AN_KI"].set(True); fenster.update()
check("„vor der KI | nach der KI“: fett nicht abgeschnitten", all(da >= noetig for _, da, noetig in _eng), _eng)
# Schritt 416: was sich im Lauf ändert, ist währenddessen hervorgehoben
_kf = lambda: {k: str(f.cget("bg")) for k, (f, _l, _t) in app.kpi_kacheln.items()}
_ruhig, _hoehe = _kf(), app.kpi_kacheln["noch"][0].winfo_reqheight()
app.kpi_hervorheben(True); _laut = _kf()
check("Im Lauf: nur „Noch zu tun“, „Restzeit“, „je Bild“ hervorgehoben", {k for k in _laut if _laut[k] != _ruhig[k]}
      == {"noch", "rest", "je"} and app.kpi_kacheln["noch"][0].winfo_reqheight() == _hoehe, (_ruhig, _laut))
app.kpi_hervorheben(False)
check("Danach wieder ruhig", _kf() == _ruhig)
# Schritt 417: „Noch zu tun“ leuchtet bei jedem Foto kurz grün
app._kpi_noch(5); check("Ohne Lauf kein Aufleuchten", _kf() == _ruhig)
app.kpi_hervorheben(True); app._kpi_blink_zeit = 0; app._kpi_noch(4); _gr = _kf()
check("Foto fertig: nur „Noch zu tun“ grün", {k for k in _gr if _gr[k] != _laut[k]} == {"noch"}
      and app.status_werte["noch"].cget("text") == "4", _gr)
_bis = time.time() + 5
while _kf() != _laut and time.time() < _bis:
    fenster.update(); time.sleep(0.02)
check("… und gleich wieder blau", _kf() == _laut, _kf())
app._kpi_noch(3); check("Viele Fotos in einer Sekunde: kein Flackern", _kf() == _laut)
app._kpi_blink_zeit = 0; app._kpi_noch(2); app.kpi_hervorheben(False); _bis = time.time() + 0.8
while time.time() < _bis:
    fenster.update(); time.sleep(0.02)
check("Laufende während des Aufleuchtens: bleibt ruhig", _kf() == _ruhig, _kf())
app.status_werte["noch"].configure(text="–")
check("Einzahl/Mehrzahl statt 'Lauf/Läufe'", (gui.laeufe_text(1), gui.laeufe_text(3), gui.laeufe_text(2, dativ=True))
      == ("1 Lauf", "3 Läufe", "2 Läufen"))
werte_vorher = app.werte()
# Schritt 239: dazu die sprachabhängigen Felder der anderen Tag-Sprachen („HAUPTKATEGORIEN@en“ …)
_je = {gui.gui_einstellungen.sprach_schluessel(k, s) for k in gui.gui_einstellungen.JE_TAG_SPRACHE for s in ("en", "es")}
check("Werte der Oberfläche vollständig (Einstellungsschlüssel unverändert)",
      set(werte_vorher) == {f[0] for f in gui.FELDER} | _je, set(werte_vorher) ^ ({f[0] for f in gui.FELDER} | _je))

print("7) Schritt 52: Rückfrage zur Sicherung beim Start, Zusammenfassung am Laufende")
text, ohne = gui.sicherungs_hinweis_start(False, r"D:\Sicherung")
check("Ohne Sicherung: deutliche Warnung, Wiederherstellen NICHT möglich", ohne and "SICHERUNG IST AUS" in text
      and "NICHT möglich" in text, text)
text, ohne = gui.sicherungs_hinweis_start(True, r"D:\Sicherung")
check("Mit Sicherungsordner: 'rückgängig' genannt, ohne Pfad (Schritt 284: steht unter „Sicherungen“)", not ohne
      and "rückgängig machen" in text and "D:\\Sicherung" not in text, text)
# Schritt 284 (Nutzer 07.12.2026): Start-Rückfrage kurz - Ordner gekürzt, Liste mit Haken, Warnungen als Kasten
_T = sys.modules["gui_texte"]
check("Pfad gekürzt auf die letzten drei Ordner", _T.kurzer_pfad(r"C:\Users\x\OneDrive\Desktop\Foto-Test\2026\12\01")
      == "…\\2026\\12\\01" and _T.kurzer_pfad(r"D:\Fotos\2026") == r"D:\Fotos\2026")
_alt284 = (gui.ft.GPS_ZU_ORT_AUFLOESEN, gui.ft.ALLE_TAGS_ERSETZEN, gui.ft.GESICHTER_IM_LAUF, gui.ft.TIERE_IM_LAUF)
gui.ft.GPS_ZU_ORT_AUFLOESEN, gui.ft.ALLE_TAGS_ERSETZEN, gui.ft.GESICHTER_IM_LAUF, gui.ft.TIERE_IM_LAUF = True, True, False, False
_ab = _T.start_abschnitte("Jeder Lauf …", r"C:\a\b\c\d\e", "Deutsch", probelauf="Probelauf: höchstens 3 Bilder",
                          herunterfahren=True, tipp="TIPP")
_arten = [a for a, _ in _ab]
_pk = dict((t, an) for an, t in dict(_ab)["punkte"])
check("Abschnitte: Sicherung, Ordner (kurz + voll), Liste, Sprache, roter Kasten, gelber Tipp",
      _arten == ["info", "ordner", "punkte", "sprache", "fehler", "tipp"]
      and dict(_ab)["ordner"] == ("Ordner: …\\c\\d\\e", r"C:\a\b\c\d\e"), _ab)
check("Liste: ✓ Ort, ✓ Alle Tags, – Gesichter, – Tiere, ✓ Probelauf und Herunterfahren",
      _pk.get("Ortsnamen aus GPS") is True and _pk.get("Alle Tags ersetzen") is True
      and _pk.get("Gesichter mitsuchen") is False and _pk.get("Tiere mitsuchen") is False
      and _pk.get("Probelauf: höchstens 3 Bilder") is True and _pk.get("Am Ende den Rechner herunterfahren") is True, _pk)
# Schritt 285, Nachtrag 3: Ersetzen-Optionen und Änderungsdatum immer, Überspringen nur wenn vom Standard abweichend
_alt285 = {k: getattr(gui.ft, k) for k in _T.START_IMMER + _T.START_WENN_ABWEICHEND}
for _k in _T.START_WENN_ABWEICHEND:
    setattr(gui.ft, _k, gui.gui_einstellungen.STANDARD.get(_k))
gui.ft.KI_BESCHREIBUNG_ERSETZEN = False
gui.ft.BEREITS_GETAGGTE_UEBERSPRINGEN = not gui.gui_einstellungen.STANDARD.get("BEREITS_GETAGGTE_UEBERSPRINGEN")
_pk2 = dict((t, an) for an, t in dict(_T.start_abschnitte("x", r"C:\a", "Deutsch"))["punkte"])
_ft = lambda k: sys.modules["ft_sprache"].text("einstellungen", "felder", k, "text")
check("Nachtrag 3: Ersetzen-Optionen immer in der Liste (aus = –)",
      all(_ft(k) in _pk2 for k in _T.START_IMMER) and _pk2[_ft("KI_BESCHREIBUNG_ERSETZEN")] is False, _pk2)
# Schritt 328: Lauf-Übersicht in der Liste - ✓ mit CSV-Bericht, – ohne; im Analysemodus gar nicht
_alt328 = (gui.ft.UEBERSICHT_ERSTELLEN, gui.ft.CSV_EXPORTIEREN, gui.ft.NUR_ANALYSIEREN)
gui.ft.UEBERSICHT_ERSTELLEN, gui.ft.CSV_EXPORTIEREN, gui.ft.NUR_ANALYSIEREN = True, True, False
_p_an = dict((t, an) for an, t in dict(_T.start_abschnitte("x", r"C:\a", "Deutsch"))["punkte"])
gui.ft.CSV_EXPORTIEREN = False
_p_ohne = dict((t, an) for an, t in dict(_T.start_abschnitte("x", r"C:\a", "Deutsch"))["punkte"])
gui.ft.NUR_ANALYSIEREN = True
_p_ana = dict((t, an) for an, t in dict(_T.start_abschnitte("x", r"C:\a", "Deutsch"))["punkte"])
gui.ft.UEBERSICHT_ERSTELLEN, gui.ft.CSV_EXPORTIEREN, gui.ft.NUR_ANALYSIEREN = _alt328
check("Schritt 328: Start-Rückfrage nennt die Lauf-Übersicht (✓ / – ohne CSV / nicht bei Analyse)",
      _p_an.get(_ft("UEBERSICHT_ERSTELLEN")) is True and _p_ohne.get(_ft("UEBERSICHT_ERSTELLEN")) is False
      and _ft("UEBERSICHT_ERSTELLEN") not in _p_ana, (_p_an, _p_ohne))
# Schritt 286 (Nutzer 07.12.2026: „Wir sollten das ursprüngliche Datum NIEMALS ändern“): keine Option mehr, immer -P
_quellen = {m: open(os.path.join(os.path.dirname(gui.__file__), m + ".py"), encoding="utf-8").read()
            for m in ("ft_exiftool", "ft_gesichter", "ft_tiere", "ft_tageditor", "ft_einstellungen")}
check("Schritt 286: Dateidatum immer erhalten - keine Einstellung, jeder Schreibweg mit -P",
      all(f[0] not in ("DATEIDATUM_ERHALTEN", "UNVERAENDERTE_NICHT_SCHREIBEN") for f in gui.FELDER)
      and "DATEIDATUM_ERHALTEN" not in gui.gui_einstellungen.STANDARD
      and all("DATEIDATUM_ERHALTEN" not in q.replace("# Schritt 286: DATEIDATUM_ERHALTEN entfällt", "") for q in _quellen.values())
      and all('args.insert(0, "-P")' in _quellen[m] for m in ("ft_exiftool", "ft_gesichter", "ft_tiere", "ft_tageditor")))
check("… Überspringen nur bei Abweichung vom Standard, IPTC nie",
      _ft("BEREITS_GETAGGTE_UEBERSPRINGEN") in _pk2 and _ft("GLEICHES_MODELL_UEBERSPRINGEN") not in _pk2
      and _ft("IPTC_NORMGERECHT") not in _pk2, _pk2)
for _k, _v in _alt285.items():
    setattr(gui.ft, _k, _v)
check("Kein Modell, keine Klammer-Erklärung zu OpenStreetMap mehr", "OpenStreetMap" not in _T.start_text(_ab)
      and "Modell" not in _T.start_text(_ab))
gui.ft.GPS_ZU_ORT_AUFLOESEN, gui.ft.ALLE_TAGS_ERSETZEN, gui.ft.GESICHTER_IM_LAUF, gui.ft.TIERE_IM_LAUF = _alt284
text, ohne = gui.sicherungs_hinweis_start(True, "")
check("Sicherung ohne Ordner: *_original, einzelne Fotos", not ohne and "*_original" in text
      and "Einzelne Fotos" in text, text)
info = {"ergebnis": "Aktualisiert: 12, Übersprungen: 3, Fehler KI: 1", "fehler": 1, "aktualisiert": 12,
        "ansehen": 4, "gesichert": 12,
        "csv": r"D:\Fotos\Tagging_Auswertung_2026.csv"}
text, warnen = gui.zusammenfassung_lauf(info, "normal", True, "3 min")
check("Zusammenfassung: Dauer, Ergebnis, Bitte ansehen, Sicherung, CSV", all(s in text for s in (
    "Lauf beendet nach 3 min", "Aktualisiert: 12", "1 Foto mit Fehler", "Bitte ansehen: 3 Fotos", "12 Fotos gesichert",
    "rückgängig machen", "Tagging_Auswertung_2026.csv")), text)
check("Fehler im Ergebnis -> Warnsymbol", warnen)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Aktualisiert: 5", "aktualisiert": 5}, "normal", False)
check("Ohne Sicherung: 'NICHT rückgängig' und Warnsymbol", warnen and "NICHT rückgängig" in text
      and "5 Fotos" in text, text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Vergleich: 19, Übersprungen: 2"}, "vergleich", False)
_tg, _ = gui.zusammenfassung_lauf({"ergebnis": "Verglichen: 10 Fotos", "ergebnis_ganz": True}, "vergleich", False)
check("Schritt 405: „Verglichen: 10 Fotos“ ohne „Ergebnis:“", "Verglichen: 10 Fotos" in _tg and "Ergebnis:" not in _tg, _tg)
check("… Text des Kerns, Einzahl/Mehrzahl", ft._kt_text("ergebnis_verglichen", anzahl=10) == "Verglichen: 10 Fotos"
      and ft._kt_text("ergebnis_verglichen", anzahl=1) == "Verglichen: 1 Foto")
check("Vergleichsmodus: keine Fotos verändert, keine Warnung", not warnen and "keine Fotos verändert" in text, text)
text, _ = gui.zusammenfassung_lauf({"ergebnis": "Übersprungen: 7"}, "normal", True, gestoppt=True)
check("Nichts geändert, gestoppt", "kein Foto verändert" in text and text.startswith("Lauf gestoppt"), text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Fehler KI: 5", "fehler": 5,
                                          "abbruch": "[Abbruch] 5 KI-Fehler in Folge - LM Studio/Modell prüfen"},
                                         "normal", True)
check("Abbruch erscheint in der Zusammenfassung", warnen and "[Abbruch]" in text, text)
_teile, _ = gui.zusammenfassung_teile({"ergebnis": "Aktualisiert: 2", "aktualisiert": 2, "ansehen": 3, "gesichert": 2,
                                       "rechtschreibung": "Rechtschreibung: 1 unbekanntes Wort", "csv": r"D:\x\T.csv"},
                                      "normal", True, "1 min")
check("Zusammenfassung gegliedert (27.11.2026): Arten je Abschnitt",
      [a for a, _t in _teile] == ["kopf", "ergebnis", "ansehen", "sicherung", "rechtschreibung", "csv"], _teile)
check("Gegliederter und einfacher Text sind gleich", "\n\n".join(t for _a, t in _teile)
      == gui.zusammenfassung_lauf({"ergebnis": "Aktualisiert: 2", "aktualisiert": 2, "ansehen": 3, "gesichert": 2,
                                   "rechtschreibung": "Rechtschreibung: 1 unbekanntes Wort", "csv": r"D:\x\T.csv"},
                                  "normal", True, "1 min")[0])
# Schritt 281, Nachtrag 3 (Nutzer 07.12.2026): Symbol und Überschrift folgen der Ampel
check("Ampel: Fehler/Abbruch rot, ansehen/Rechtschreibung gelb, gestoppt blau, sonst grün",
      sys.modules["gui_texte"].ampel_stufe([("fehler", "")]) == "rot" and sys.modules["gui_texte"].ampel_stufe([("abbruch", ""), ("ansehen", "")]) == "rot"
      and sys.modules["gui_texte"].ampel_stufe(_teile) == "gelb" and sys.modules["gui_texte"].ampel_stufe([("rechtschreibung", "")]) == "gelb"
      and sys.modules["gui_texte"].ampel_stufe([("ergebnis", "")], gestoppt=True) == "info"
      and sys.modules["gui_texte"].ampel_stufe([("ansehen", "")], gestoppt=True) == "gelb" and sys.modules["gui_texte"].ampel_stufe([("ok", ""), ("csv", "")]) == "gruen")
# Schritt 288 (Nutzer 07.12.2026): gestoppt, bevor ein Foto bearbeitet wurde -> kurze blaue Info
_leer, _ = gui.zusammenfassung_teile({}, "vergleich", True, "6 s", gestoppt=True)
check("Gestoppt ohne bearbeitetes Foto: Kopf „Lauf gestoppt nach …“ + eine Info, Ampel blau",
      [a for a, _t in _leer] == ["kopf", "info"] and "6 s" in _leer[0][1]
      and sys.modules["gui_texte"].ampel_stufe(_leer, gestoppt=True) == "info", _leer)
_vgl, _ = gui.zusammenfassung_teile({"ergebnis": "Verglichen: 3"}, "vergleich", True, "1 min")
check("Vergleichsmodus: Info ohne Verweis auf „Bericht öffnen“ (eigener Knopf „Vergleich öffnen“)",
      not any("Bericht öffnen" in t for _a, t in _vgl), _vgl)
_sym = [sys.modules["gui_dialoge"]._ampel_symbol(app.root, st) for st in ("rot", "gelb", "gruen")]
check("Ampel-Symbol: Kreis in der Ampelfarbe, „!“ bzw. Häkchen",
      [c.itemcget(c.find_all()[0], "fill") for c in _sym] == [sys.modules["gui_stil"].ROT, sys.modules["gui_stil"].GELB, sys.modules["gui_stil"].GRUEN]
      and [c.itemcget(c.find_all()[1], "text") for c in _sym] == ["!", "!", "✓"])
_gd = sys.modules["gui_dialoge"]
check("Nachtrag 4: Rückfrage mit grüner Überschrift -> grünes Häkchen, Warnung rot, Frage blau, Hinweis blau",
      _gd.symbol_stufe("question", _gd.gui_system.OK_GRUEN) == "gruen" and _gd.symbol_stufe("warning") == "rot"
      and _gd.symbol_stufe("question") == "frage" and _gd.symbol_stufe("information") == "info"
      and _gd.symbol_stufe("ampel_gelb", _gd.gui_system.OK_GRUEN) == "gelb")
# Schritt 285: Rückfragen im Stil der Start-Rückfrage
check("Schritt 285: Sicherungs-Satz grün mit Ordner, blau ohne Ordner, rot ohne Sicherung",
      _gd.sicherung_teil(True, r"D:\S")[1] == _gd.gui_system.OK_GRUEN and _gd.sicherung_teil(True, "")[1] == _gd.REITER_FARBE
      and _gd.sicherung_teil(False, "")[1] == _gd.gui_system.WARN_ROT and "Sicherungen" in _gd.sicherung_teil(True, "x")[0])
check("Schritt 285: Text der Rückfrage für Attrappen enthält Überschrift, Ordner, Änderungen und Haken",
      _gd.abschnitte_text("Kopf?", [("ordner", ("Ordner: …\\a", "C:\\a")), ("aenderungen", [("a.jpg", "+ Thunfisch")]),
                                    ("punkte", [(True, "X")]), ("klein", "k")])
      == "Kopf?\n\nOrdner: …\\a\n\na.jpg: + Thunfisch\n\n✓ X\n\nk")
for _c in _sym:
    _c.destroy()
meldungen, geoeffnet = [], []
def dialog_attrappe(eltern, text, optionen, **k):
    meldungen.append(("WARNUNG" if k.get("symbol") == "warning" else "INFO", k.get("kopf", "") + "\n\n" + text,
                      [o[0] for o in optionen], k.get("fokus"), k.get("symbol")))
    wahl = [o[1] for o in optionen if o[0] == "Übersicht ansehen"]   # Schritt 328: vorher "Bericht öffnen" (Schritt 69: nicht mehr
    if wahl and wahl[0] in (k.get("oeffnen") or {}):              # Schritt 401: öffnet nur, die Meldung bleibt stehen
        k["oeffnen"][wahl[0]]()
        return None
    return wahl[0] if wahl else optionen[0][1]                    #   der erste - davor "Problemfotos ansehen")
gui.waehle_knopf = dialog_attrappe
gui.oeffne = lambda p: geoeffnet.append(p)
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1]))
app.lauf_info, app.lauf_modus, app.lauf_sicherung_an, app.aufgabe_art = {}, "normal", True, "lauf"
_csv = os.path.join(tmp_bericht := tempfile.mkdtemp(), "T.csv")
for z, k in [("Lauf-Sicherung: 2 Bild(er) in D:\\S\\Laeufe\\x", {"art": "gesichert", "anzahl": 2}),
             ("Ergebnis: Aktualisiert: 2, Übersprungen: 1", {"art": "ergebnis", "inhalt": "Aktualisiert: 2, Übersprungen: 1",
                                                            "zaehler": {"Aktualisiert": 2, "Übersprungen": 1},
                                                            "fehler": 0, "aktualisiert": 2}),
             ("Bitte ansehen (1):", {"art": "ansehen", "anzahl": 1}), ("  a.jpg  -  möglicherweise unscharf", None),
             ("Ergebnis: 3 Fotos untersucht", {"art": "ergebnis", "fehler": 0}),   # Aufgabe: nicht in die Zusammenfassung
             ("CSV-Auswertung gespeichert unter: " + _csv, {"art": "csv", "pfad": _csv})]:
    app.merke_laufzeile(z, k)   # Schritt 211: aus der Kennung
open(os.path.join(tmp_bericht, "T.csv"), "w").close()
app.lauf_uebersicht_oeffnen = lambda p=None: geoeffnet.append(p)      # Schritt 328: Fenster „Lauf-Übersicht“
app.start_zeit = time.time()
app.lauf_beendet()
for _ in range(20):
    app.root.update(); time.sleep(0.02)
check("Nach dem Lauf erscheint die Zusammenfassung (mit OK zu bestätigen)", len(meldungen) == 1
      and meldungen[0][0] == "INFO" and "2 Fotos gesichert" in meldungen[0][1]
      and "Bitte ansehen: 1 Foto " in meldungen[0][1], meldungen)
check("… mit „Bitte ansehen“ gelbes Ampel-Symbol (Schritt 281)", meldungen and meldungen[0][4] == "ampel_gelb", meldungen)
check("Knöpfe 'Problemfotos ansehen (1)', 'Übersicht ansehen' und 'OK' (Problemfotos vorausgewählt, 27.11.2026)",
      meldungen and meldungen[0][2] == ["Problemfotos ansehen (1)", "Übersicht ansehen", "OK"] and meldungen[0][3] == 0,
      meldungen)
check("'Übersicht ansehen' öffnet die Lauf-Übersicht dieses Berichts (Schritt 328)",
      geoeffnet == [os.path.join(tmp_bericht, "T.csv")], geoeffnet)
del app.lauf_uebersicht_oeffnen
meldungen.clear(); app.aufgabe_art = "aufgabe"; app.lauf_beendet()
for _ in range(10):
    app.root.update(); time.sleep(0.02)
check("Dateinamen-/Sicherungs-Aufgaben: keine Lauf-Zusammenfassung", not meldungen, meldungen)

print("8) Schritt 53: Nach dem Lauf herunterfahren (echter Befehl ersetzt - der Test fährt nichts herunter)")
# Schritt 417: die einmalige Prüfung 2,5 s nach dem Programmstart (nacht_lauf_melden) erst vorbeigehen lassen - sonst
# meldet sie je nach Tempo den hier nachgestellten Lauf
_bis = time.time() + 2.8
while time.time() < _bis:
    app.root.update(); time.sleep(0.02)
meldungen.clear()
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
# Schritt 288, Nachtrag (Nutzer 07.12.2026): nach der Meldung unten wieder „Bereit.“, Balken weg
check("... danach Status geleert: „Bereit.“, kein Balken", app.fortschritt_text.cget("text") == "Bereit."
      and not app.balken.winfo_manager(), (app.fortschritt_text.cget("text"), app.balken.winfo_manager()))
lauf_ende(False)
check("Ohne Häkchen: nicht herunterfahren", not befehle and len(meldungen) == 1, (befehle, meldungen))
app.lauf.stopp_gewuenscht = False
# Schritt 288, Nachtrag 2 (Nutzer 07.12.2026): anderer Bilderordner -> Zahlen „–“, Ausgabe des Laufs leer
_alt_ordner = app.vars["BILD_ORDNER"].get()
app.status_ordner = _alt_ordner
app.status_werte["gesamt"].configure(text="145")
_lw = app.ausgaben["lauf"]; _lw.configure(state="normal"); _lw.insert("end", "Scanne Ordner ...\n"); _lw.configure(state="disabled")
app.vars["BILD_ORDNER"].set(_alt_ordner.upper()); app.root.update()
check("Gleicher Ordner (nur anders geschrieben): Zahlen und Ausgabe bleiben",
      app.status_werte["gesamt"].cget("text") == "145" and "Scanne" in _lw.get("1.0", "end"))
app.vars["BILD_ORDNER"].set(r"E:\Ganz\Anders"); app.root.update()
check("Anderer Bilderordner: Zahlen „–“, Ausgabe leer, „Bereit.“",
      all(l.cget("text") == "–" for l in app.status_werte.values()) and not _lw.get("1.0", "end").strip()
      and app.fortschritt_text.cget("text") == "Bereit.", [l.cget("text") for l in app.status_werte.values()])
app.vars["BILD_ORDNER"].set(_alt_ordner); app.root.update()

print("9) Schritt 151: Optionen einklappen (statt Trenner, Schritt 58), Einklappen beim Lauf")
def warte_kurz(n=15):
    for _ in range(n):
        app.root.update(); time.sleep(0.02)
fenster.deiconify(); app.root.geometry("1200x900"); warte_kurz(30)
app.zeige_reiter("Fotos taggen"); warte_kurz()
check("Ausgabe unter den Statuswerten sichtbar (5 Zeilen, Nutzer 27.11.2026)", app.log.winfo_ismapped()
      and app.log.winfo_height() >= 70, app.log.winfo_height())
log_vorher = app.log.winfo_height()
app.einklapp_knopf.invoke(); warte_kurz()
check("'Optionen einklappen': Unterreiter weg, Ausgabe größer, Knopftext wechselt", not app.einstellungen_sichtbar()
      and app.log.winfo_height() > log_vorher + 50 and "Ausklappen" in app.einklapp_knopf.cget("text")
      and app.einklapp_knopf.art == "primaer",                 # eingeklappt hervorgehoben (Nutzer 27.11.2026)
      (app.log.winfo_height(), log_vorher, app.einklapp_knopf.cget("text")))
check("… Modus-Umschalter bleibt sichtbar", app.seg_knoepfe["normal"].winfo_ismapped())
app.einklapp_knopf.invoke(); warte_kurz()
check("'Optionen einblenden': Unterreiter wieder da, Ausgabe wieder klein", app.einstellungen_sichtbar()
      and abs(app.log.winfo_height() - log_vorher) <= 4 and "Einklappen" in app.einklapp_knopf.cget("text")
      and app.einklapp_knopf.art == "sekundaer",
      (app.log.winfo_height(), log_vorher))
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
