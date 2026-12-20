# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 229 (Mehrsprachigkeit Phase 3): Feld „Sprache“ unter „Technik & System“, Sprache beim Start aus den
# Einstellungen, und JEDE Sprache passt ohne Rollbalken in die Startgröße (Regel 8: Layouts müssen ~30 % längere
# Texte vertragen). Schritt 278: dazu nichts abgeschnitten, Kopf-Felder mit Mindestbreite, Links in der ExifTool-Zeile.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, time, tempfile, importlib.util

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
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


import ft_sprache as SP

print("1) Sprache aus den Einstellungen (vor dem Laden der Oberfläche)")
tmp = tempfile.mkdtemp()
pf = os.path.join(tmp, "gui_einstellungen.json")
json.dump({"SPRACHE": "en"}, open(pf, "w", encoding="utf-8"))
check("Gespeicherte Sprache wird übernommen", SP.waehle_aus_einstellungen(pf) == "en" and SP.SPRACHE == "en")
json.dump({"SPRACHE": "xx"}, open(pf, "w", encoding="utf-8"))
check("Unbekannte Sprache: bisherige bleibt", SP.waehle_aus_einstellungen(pf) == "en")
SP.SPRACHE = "de"; SP.neu_laden()
check("Fehlende Datei: bisherige bleibt", SP.waehle_aus_einstellungen(os.path.join(tmp, "fehlt.json")) == "de")
check("Sprachnamen in ihrer eigenen Sprache", dict(SP.namen()).get("es") == "Español" and dict(SP.namen()).get("de") == "Deutsch")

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
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
SP = sys.modules["ft_sprache"]           # der Kern lädt seine Module frisch - danach gilt dieses ft_sprache


def lade_gui():
    """Oberfläche frisch laden (Fotiqueta.py lädt seine Module bei jedem Laden neu) - in der gerade gesetzten Sprache."""
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    g = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(g)
    g.lade_modelle = lambda url: []
    return g


print("2) Startgröße ohne Rollbalken - in jeder Sprache")
mindestbreiten = {}
for k in ("de", "en", "es"):
    SP.SPRACHE = k; SP.neu_laden()
    gui = lade_gui()
    gui.messagebox.showinfo = lambda *a, **kw: None
    gui.messagebox.showwarning = gui.messagebox.showinfo
    pfk = os.path.join(tmp, f"gui_{k}.json")
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pfk)
    # wie in test_v26 (0b): erst einmal groß zeigen, damit alle Seiten ausgemessen sind, dann die Startgröße bestimmen
    app.root.geometry("1324x1400+-4000+0"); app.root.deiconify(); app.root.update()
    for s in ("gesichter", "haustiere", "system", "taggen"):
        app.zeige_seite(s); app.root.update()
    app.root.geometry("2600x1400+-4000+0"); app.root.update()
    mb_breit = app.mindestbreite()
    app.root.geometry("1000x1400+-4000+0"); app.root.update()
    mb_schmal = app.mindestbreite()
    # EXE-Test 07.12.2026: maximiertes Fenster → Mindestbreite = Bildschirmbreite (Bibliotheks-Titelzeile maß die
    # aktuelle Kartenbreite mit). Die Mindestbreite darf nicht von der aktuellen Fenstergröße abhängen und passt in die
    # Ziel MINDESTBREITE_ZIEL (1280 bei 100 %; lange Erklärungen brechen um, umbruch_folgt)
    check(f"{k}: Mindestbreite unabhängig von der aktuellen Fensterbreite", abs(mb_breit - mb_schmal) <= 4,
          (mb_breit, mb_schmal))
    def _breiteste_texte(w, aus=None):
        """Diagnose: die breitesten Texte (Beschriftung, Häkchen, Knopf) einer Seite."""
        aus = [] if aus is None else aus
        try:
            t = str(w.cget("text")).strip()
            if t:
                aus.append((w.winfo_reqwidth(), t[:50]))
        except tk.TclError:
            pass
        for c in w.winfo_children():
            _breiteste_texte(c, aus)
        return aus
    _seiten = sorted(((rb.inhalt.winfo_reqwidth(), n) for n, rb in app.roll_seiten.items()), reverse=True)
    _ziel = gui.gui_stil.px(gui.gui_haupt.MINDESTBREITE_ZIEL)
    mindestbreiten[k] = round(mb_schmal * 1000 / gui.gui_stil.px(1000))     # umgerechnet auf 100 %
    check(f"{k}: Mindestbreite höchstens {gui.gui_haupt.MINDESTBREITE_ZIEL} (bei 100 %)", mb_schmal <= _ziel,
          (mb_schmal, _ziel, _seiten[:4], [(n, sorted(_breiteste_texte(app.roll_seiten[n].inhalt),
                                                                       reverse=True)[:5]) for _, n in _seiten[:2]]))
    app.root.withdraw(); app.root.update()
    app.passe_fenstergroesse(app.root)
    g0 = gui.lies_geometrie(app.root.geometry())
    app.root.geometry(f"{g0[0]}x{g0[1]}+-4000+0"); app.root.deiconify(); app.root.update()
    for _ in range(3):                    # Höhe der Unterreiter-Fläche passt sich nach dem ersten Zeichnen an
        app._optionen_hoehe_anpassen(); app.root.update()
    rollt = []
    # Schritt 278: lange Statusanzeige (KI-Server nicht erreichbar) wie im echten Betrieb - darf den Kopf nicht stören
    app._schild(app.lm_status, SP.text("haupt", "schild", "nicht_erreichbar", server="LM Studio"), "fehler")
    app.root.update()
    abgeschnitten = []
    # Schritt 427: Zahl-Schilder der Seitenleiste mit fester Zahl prüfen - vorher hing es davon ab, wie viele Sicherungen
    # auf diesem PC liegen (bis 9 ging es, ab 10 war die Zahl im Spanischen abgeschnitten)
    _zu_schmal = []
    # Schritt 498 (Windows 20.12.2026: dreimal „Haustiere“ zu schmal): die Seiten ermitteln ihren Stand im Hintergrund
    # und setzen danach selbst ihre Zahl (z. B. „Haustiere“ = offene Tiere) - mitten in die Prüfung hinein. Während der
    # Prüfung gelten nur die Zahlen des Tests.
    _echt_zahl, _vom_test = app.setze_nav_zahl, [False]
    app.setze_nav_zahl = lambda *a, **k: _echt_zahl(*a, **k) if _vom_test[0] else None
    def _test_zahl(*a):
        _vom_test[0] = True
        try:
            _echt_zahl(*a)
        finally:
            _vom_test[0] = False
    for _schl in [s for s in app.nav_zahl if s != "system"]:          # „Technik & System“ bekommt nie eine Zahl
        app.zeige_seite(_schl)
        # „Sicherungen“ zählt Läufe (bis 3 Stellen), alle anderen zählen Fotos (Schritt 428: bis 34.527)
        for _zahl in (7, 19, 188) + (() if _schl in ("sicherungen", "pruefen") else (34527,)):
            _test_zahl(_schl, _zahl); app.root.update()
            _l, _t = app.nav_zahl[_schl], app.nav[_schl][2]
            # Schritt 497/498: das Schild ist nach einem update() manchmal noch nicht neu vermessen (Windows 20.12.2026:
            # es/7 „Ordner-Angaben“ Breite 1; en/19 „Haustiere“ noch die Breite der vorigen Zahl) - bis zu 2 s
            # nachzeichnen lassen; bleibt es zu schmal, ist es ein echter Fehler
            _bis = time.time() + 2.0                   # höchstens 2 s - unter Last zeichnet Windows später
            while time.time() < _bis:
                if _l.winfo_width() >= _l.winfo_reqwidth() and _t.winfo_width() >= _t.winfo_reqwidth():
                    break
                app.root.update_idletasks(); app.root.update(); time.sleep(0.05)
            if _l.winfo_width() < _l.winfo_reqwidth() or _t.winfo_width() < _t.winfo_reqwidth():
                _zu_schmal.append((_schl, _zahl, _l.winfo_width(), _l.winfo_reqwidth(), _t.winfo_width(), _t.winfo_reqwidth()))
        _test_zahl(_schl, 19)
    app.setze_nav_zahl = _echt_zahl
    check(f"{k}: Seitenleiste – Zahl-Schild (Fotos bis 34.527, Läufe bis 188) neben jedem Titel ganz zu sehen", not _zu_schmal, _zu_schmal)

    # Schritt 430: „Ordner prüfen“ mit einem vollen Ergebnis (alle Punkte offen) muss ohne Scrollen passen
    _o = os.path.join(tmp, "Bilder")
    _p = [(os.path.join(_o, f"IMG_{i}_1.jpg"), os.path.join(_o, f"IMG_{i}.jpg")) for i in range(9)]
    app.pruefung_ergebnis = {"ordner": _o, "fotos": 34527, "nur_online": 12, "namen": 1250, "gleich": _p, "aehnlich": _p,
                             "ohne_gps": 9000, "ohne_ort": 8000, "getaggt": 5, "zeit": "13:20",
                             "ohne_ort_ordner": [("2017/Urlaub in den Bergen", 4000), ("2018", 3000), ("2019", 500), ("2020", 500)]}
    app.pruefung_zeigen()

    def _abgeschnitten(ziel):
        """Schritt 278: sichtbare Beschriftungen, Häkchen und Knöpfe, die schmaler sind als ihr Text (ohne Umbruch)."""
        def _alle_w(w):
            yield w
            for c in w.winfo_children():
                yield from _alle_w(c)
        for w in _alle_w(app.root):
            if w.winfo_class() not in ("Label", "TLabel", "Checkbutton", "TCheckbutton", "Radiobutton",
                                       "TRadiobutton", "Button", "TButton") or not w.winfo_ismapped():
                continue
            try:
                text = str(w.cget("text")).strip()
                umbruch = str(w.cget("wraplength")) not in ("", "0")
            except tk.TclError:
                continue
            if text and not umbruch and w.winfo_width() + 2 < w.winfo_reqwidth():
                abgeschnitten.append((ziel, text[:60], w.winfo_width(), w.winfo_reqwidth()))
    for ziel in [("taggen", u) for u in ("durchlauf", "ki", "tags", "meta")] + [
            (s, None) for s in ("gesichter", "haustiere", "tageditor", "sicherungen", "bereinigen", "pruefen", "system")]:
        app.zeige_seite(*ziel); app.root.update(); app._teiler_anpassen(); app.root.update()
        _abgeschnitten(ziel)
        for n, rb in app.roll_seiten.items():
            if rb.winfo_ismapped() and rb.rollbar():
                rollt.append((ziel, n, rb.inhalt.winfo_reqheight(), rb.cv.winfo_height()))
        if ziel[0] == "system":
            app.update_idletasks() if hasattr(app, "update_idletasks") else None
            # Schritt 229: auch in der Breite - die Zeile „Sprache“ und die Programm-Knöpfe dürfen nicht abgeschnitten sein
            breite_ok = app.sprache_box.winfo_ismapped() and app.sprache_box.winfo_rootx() + app.sprache_box.winfo_width() \
                <= app.root.winfo_rootx() + app.root.winfo_width()
    check(f"{k}: Startgröße – keine Seite braucht einen Rollbalken", not rollt, (g0, rollt))
    # Schritt 278: in jeder Sprache ist in der Startgröße kein Text abgeschnitten (spanisch „diccionario de W…“,
    # Kopf-Felder „C:\Us“), und die Felder Bilderordner/KI-Modell behalten ihre Mindestbreite
    check(f"{k}: Startgröße – keine Beschriftung, kein Häkchen, kein Knopf abgeschnitten", not abgeschnitten,
          (g0, abgeschnitten[:8]))
    _min = gui.gui_stil.px(gui.gui_haupt.KOPF_FELD_MINDESTBREITE) - 12
    check(f"{k}: Kopf-Felder Bilderordner und KI-Modell nicht zusammengedrückt (auch bei langer Statusanzeige)",
          app.modell_box.winfo_width() >= _min, (app.modell_box.winfo_width(), _min))
    check(f"{k}: Links (Anleitung, Neuigkeiten, Updates) in der Zeile der ExifTool-Anzeige",
          abs(app.kopf_links.winfo_rooty() - app.et_status.winfo_rooty()) < gui.gui_stil.px(16)
          and app.kopf_links.winfo_rooty() < app.lm_status.winfo_rooty()        # Schritt 480: ExifTool + Links oben,
          and app.et_status.winfo_rooty() < app.modell_box.winfo_rooty() - gui.gui_stil.px(8)  # KI-Schild unten neben
          and abs(app.lm_status.winfo_rooty() - app.modell_box.winfo_rooty()) < gui.gui_stil.px(16),  # dem KI-Modell
          (app.kopf_links.winfo_rooty(), app.et_status.winfo_rooty(), app.lm_status.winfo_rooty()))
    check(f"{k}: Feld „Sprache“ zeigt die gewählte Sprache", app.sprache_box.get() == dict(SP.namen())[k]
          and app.vars["SPRACHE"].get() == k and breite_ok, app.sprache_box.get())
    check(f"{k}: Seitentitel aus der Sprachdatei", any(
        w.cget("text") == SP.text("stil", "seiten", "system", "titel")
        for w in app.ansichten["system"].winfo_children()[0].winfo_children()[1].winfo_children()
        if isinstance(w, tk.Label)) if app.ansichten["system"].winfo_children() else True)
    # EXE-Test 30.11.2026: „Durchsuchen ...“ änderte sich in keiner Sprache - kein Knopf/Label darf in en/es noch einen
    # der bekannten deutschen Einzelwort-Texte zeigen
    def _alle(w):
        yield w
        for c in w.winfo_children():
            yield from _alle(c)
    _texte = set()
    for w in _alle(app.root):
        try:
            _texte.add(str(w.cget("text")))
        except tk.TclError:
            pass
    _deutsch = {"Durchsuchen ...", "Bereit.", "Auswählen …", "Bilderordner", "KI-Modell"} if k != "de" else set()
    check(f"{k}: keine deutschen Knopf-/Feldtexte (Durchsuchen, Bereit …)", not (_texte & _deutsch)
          and SP.text("allgemein", "durchsuchen") in _texte, sorted(_texte & _deutsch))
    if k != "de":
        # alle deutschen Texte der Sprachdateien, deren Übersetzung anders lautet - keiner davon darf sichtbar sein
        def _blaetter(d, pfad=()):
            if isinstance(d, dict):
                for kk, v in d.items():
                    yield from _blaetter(v, pfad + (kk,))
            elif isinstance(d, str):
                yield pfad, d
        _de_texte = set()
        for _b in SP.bereiche("de"):
            _ue = SP.laden(k, _b) or {}
            for _p, _t in _blaetter(SP.laden("de", _b) or {}):
                _u = _ue
                for _s in _p:
                    _u = _u.get(_s) if isinstance(_u, dict) else None
                if isinstance(_u, str) and _u != _t and len(_t) > 2:
                    _de_texte.add(_t)
        check(f"{k}: kein sichtbarer Text ist noch ein deutscher Text aus den Sprachdateien",
              not (_texte & _de_texte), sorted(_texte & _de_texte)[:20])
    app.root.withdraw(); fenster.destroy()

# Schritt 278 (Nutzer 07.12.2026: „immer bei den Tests mit ausgeben, ob sich was verändert hat“): gemessene
# Mindestbreite je Sprache als INFO (alle_tests.py zeigt sie immer) - mit dem Wert des letzten Laufs zum Vergleich
_mb_datei = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_mindestbreite_letzter_lauf.json")
try:
    with open(_mb_datei, encoding="utf-8") as _f:
        _vorher = json.load(_f)
except (OSError, ValueError):
    _vorher = {}
for _k, _w in mindestbreiten.items():
    _alt = _vorher.get(_k)
    if not isinstance(_alt, int):
        _vergleich = "erster Messwert"
    elif _alt == _w:
        _vergleich = "unverändert"
    else:
        _vergleich = f"VERÄNDERT, vorher {_alt} ({_w - _alt:+d})"
    print(f"  INFO Mindestbreite {_k}: {_w} px bei 100 % (Ziel höchstens {gui.gui_haupt.MINDESTBREITE_ZIEL}) – {_vergleich}")
try:
    with open(_mb_datei, "w", encoding="utf-8", newline="") as _f:
        json.dump(mindestbreiten, _f)
except OSError:
    pass

print("3) Sprache wählen: gespeichert, Hinweis in der NEUEN Sprache, gilt erst nach dem Neustart")
SP.SPRACHE = "de"; SP.neu_laden()
gui = lade_gui()
meldungen = []
gui.messagebox.showinfo = lambda *a, **kw: meldungen.append(a[1] if len(a) > 1 else "")
gui.messagebox.showwarning = gui.messagebox.showinfo
pfw = os.path.join(tmp, "gui_wahl.json")
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pfw)
app.sprache_box.set("Español"); app.sprache_gewaehlt()
gespeichert = json.load(open(pfw, encoding="utf-8"))
check("Gewählte Sprache steht in den Einstellungen (Kürzel)", gespeichert.get("SPRACHE") == "es", gespeichert.get("SPRACHE"))
check("Hinweis kommt in der gewählten Sprache", meldungen and "Español" in meldungen[-1]
      and meldungen[-1].startswith(SP.eintrag("haupt", "sprache", "neustart", sprache="es")[:10]), meldungen)
check("Die laufende Sitzung bleibt in der bisherigen Sprache", SP.SPRACHE == "de")
check("Beim nächsten Start gilt die gewählte Sprache", SP.waehle_aus_einstellungen(pfw) == "es")
SP.SPRACHE = "de"; SP.neu_laden()
check("„Alle Einstellungen zurücksetzen“ behält die gerade geltende Sprache",
      gui.gui_einstellungen.standardwerte()["SPRACHE"] == "de")
fenster.destroy()

print("3b) Schritt 230: Sprachfrage beim ersten Start (noch keine Einstellungsdatei)")
SPx = sys.modules["ft_sprache"]
_neu = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
_gefragt = []
check("Erster Start: gefragt (Vorschlag = Windows-Sprache), Wahl gespeichert",
      SPx.erststart(_neu, frage=lambda v: (_gefragt.append(v), "en")[1]) == "en"
      and _gefragt and _gefragt[0] in SPx.verfuegbar()
      # Schritt 250: neu beginnende Nutzer bekommen „Sprache der Tags folgt der Programmsprache“ gesetzt
      and json.load(open(_neu, encoding="utf-8")) == {"SPRACHE": "en", "TAG_SPRACHE_FOLGT": True}, (_gefragt, os.path.exists(_neu)))
_gefragt.clear()
check("Einstellungen schon da: keine Frage", SPx.erststart(_neu, frage=lambda v: _gefragt.append(v) or "es") is None
      and not _gefragt and json.load(open(_neu, encoding="utf-8"))["SPRACHE"] == "en")
_neu2 = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
check("Unbekannte Antwort / Dialog-Fehler: Vorschlag gilt",
      SPx.erststart(_neu2, frage=lambda v: 1 / 0) == SPx.windows_sprache())
check("Windows-Sprache ist eine vorhandene Sprache", SPx.windows_sprache() in SPx.verfuegbar())
_gl = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
SPx.erststart(_gl, frage=lambda v: "es")
_lade = sys.modules.get("gui_einstellungen") or gui.gui_einstellungen
_w = gui.gui_einstellungen.lade_einstellungen(_gl)
check("Die nur mit der Sprache angelegte Einstellungsdatei lädt ohne Fehler (sonst Standardwerte)",
      not gui.gui_einstellungen.LADE_FEHLER and _w["SPRACHE"] == "es" and _w["KI_TIMEOUT"] == gui.gui_einstellungen.STANDARD["KI_TIMEOUT"],
      gui.gui_einstellungen.LADE_FEHLER)
src = open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8").read()
check("Fotiqueta.py fragt nur beim echten Start und VOR dem Laden des Kerns",
      src.index("_sp.erststart(frage=_sprache_dialog)") < src.index("import Fotiqueta_kern as ft")
      and 'if __name__ == "__main__":\n    import ft_sprache as _sp' in src.replace("\r\n", "\n"))

print("4) Start wie die EXE: gespeicherte Sprache gilt nach dem Laden von Kern UND Oberfläche (EXE-Test 30.11.2026:")
print("   „Die Sprache ändert sich nicht“ - der Kern lud ft_sprache frisch und begann wieder mit Deutsch)")
_alt_appdata = os.environ.get("APPDATA")
_appd = tempfile.mkdtemp()
os.makedirs(os.path.join(_appd, "Fotiqueta"))
json.dump({"SPRACHE": "es"}, open(os.path.join(_appd, "Fotiqueta", "gui_einstellungen.json"), "w", encoding="utf-8"))
os.environ["APPDATA"] = _appd
try:
    spec2 = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
    ft2 = importlib.util.module_from_spec(spec2); sys.modules["Fotiqueta_kern"] = ft2; spec2.loader.exec_module(ft2)
    SP2 = sys.modules["ft_sprache"]
    gui2 = lade_gui()
    check("Nach dem Laden des Kerns gilt die gespeicherte Sprache", SP2.SPRACHE == "es", SP2.SPRACHE)
    check("Die Oberfläche hat ihre Texte in dieser Sprache gelesen",
          gui2.gui_stil.UNTERTITEL == SP2.text("stil", "untertitel") != SP2.eintrag("stil", "untertitel", sprache="de")
          and gui2.gui_einstellungen.BESCHRIFTUNG["KI_TIMEOUT"] == SP2.text("einstellungen", "felder", "KI_TIMEOUT", "text"),
          gui2.gui_stil.UNTERTITEL)
finally:
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
    sys.modules["ft_sprache"].SPRACHE = "de"; sys.modules["ft_sprache"].neu_laden()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
