# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 229 (Mehrsprachigkeit Phase 3): Feld „Sprache“ unter „Technik & System“, Sprache beim Start aus den
# Einstellungen, und JEDE Sprache passt ohne Rollbalken in die Startgröße (Regel 8: Layouts müssen ~30 % längere
# Texte vertragen).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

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
for k in ("de", "en", "es"):
    SP.SPRACHE = k; SP.neu_laden()
    gui = lade_gui()
    gui.messagebox.showinfo = lambda *a, **kw: None
    pfk = os.path.join(tmp, f"gui_{k}.json")
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pfk)
    # wie in test_v26 (0b): erst einmal groß zeigen, damit alle Seiten ausgemessen sind, dann die Startgröße bestimmen
    app.root.geometry("1324x1400+-4000+0"); app.root.deiconify(); app.root.update()
    for s in ("gesichter", "haustiere", "system", "taggen"):
        app.zeige_seite(s); app.root.update()
    app.root.withdraw(); app.root.update()
    app.passe_fenstergroesse(app.root)
    g0 = gui.lies_geometrie(app.root.geometry())
    app.root.geometry(f"{g0[0]}x{g0[1]}+-4000+0"); app.root.deiconify(); app.root.update()
    for _ in range(3):                    # Höhe der Unterreiter-Fläche passt sich nach dem ersten Zeichnen an
        app._optionen_hoehe_anpassen(); app.root.update()
    rollt = []
    for ziel in [("taggen", u) for u in ("durchlauf", "ki", "tags", "meta")] + [
            (s, None) for s in ("gesichter", "haustiere", "tageditor", "sicherungen", "bereinigen", "system")]:
        app.zeige_seite(*ziel); app.root.update(); app._teiler_anpassen(); app.root.update()
        for n, rb in app.roll_seiten.items():
            if rb.winfo_ismapped() and rb.rollbar():
                rollt.append((ziel, n, rb.inhalt.winfo_reqheight(), rb.cv.winfo_height()))
        if ziel[0] == "system":
            app.update_idletasks() if hasattr(app, "update_idletasks") else None
            # Schritt 229: auch in der Breite - die Zeile „Sprache“ und die Programm-Knöpfe dürfen nicht abgeschnitten sein
            breite_ok = app.sprache_box.winfo_ismapped() and app.sprache_box.winfo_rootx() + app.sprache_box.winfo_width() \
                <= app.root.winfo_rootx() + app.root.winfo_width()
    check(f"{k}: Startgröße – keine Seite braucht einen Rollbalken", not rollt, (g0, rollt))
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
    _deutsch = {"Durchsuchen ...", "Bereit.", "Prüfen", "Bilderordner", "KI-Modell"} if k != "de" else set()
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

print("3) Sprache wählen: gespeichert, Hinweis in der NEUEN Sprache, gilt erst nach dem Neustart")
SP.SPRACHE = "de"; SP.neu_laden()
gui = lade_gui()
meldungen = []
gui.messagebox.showinfo = lambda *a, **kw: meldungen.append(a[1] if len(a) > 1 else "")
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
