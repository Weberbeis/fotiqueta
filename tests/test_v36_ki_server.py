# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 176: KI-Server wählbar – LM Studio, Ollama oder „Ohne KI“ (Nutzer 28.11.2026: „LM Studio/Ollama/ohne KI“).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, importlib.util, time, json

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
import ft_ki

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Kern: Modellliste und Modellwahl je KI-Server")
ft.KI_SERVER = "aus"
check("Ohne KI: leere Modellliste, ohne den Server zu fragen", ft.modell_liste() == [])
try:
    ft.waehle_modell(); _r = ""
except RuntimeError as e:
    _r = str(e)
check("Ohne KI: Lauf mit KI bricht mit klarer Meldung ab", "ausgeschaltet" in _r and "Nur analysieren" in _r, _r)


class _Modell:
    def __init__(self, i): self.id = i


class _Client:
    def __init__(self, *a, **k): pass
    def with_options(self, **k): return self
    @property
    def models(self):
        return types.SimpleNamespace(list=lambda: types.SimpleNamespace(data=[_Modell("bild-a"), _Modell("text-b"),
                                                                               _Modell("nomic-embed")]))


_alt_openai, _alt_faeh = ft_ki.OpenAI, ft_ki.ollama_faehigkeiten
ft_ki.OpenAI = _Client
ft_ki.ollama_faehigkeiten = lambda m, url=None: {"bild-a": ["completion", "vision"], "text-b": ["completion"]}.get(m, [])
try:
    ft.KI_SERVER = "ollama"
    check("Ollama: nur Modelle mit Bildverständnis (vision), keine Embedding-Modelle",
          ft.modell_liste(url="http://127.0.0.1:11434/v1") == ["bild-a"], ft.modell_liste(url="http://127.0.0.1:11434/v1"))
    ft.KI_SERVER = "lmstudio"
    ft_ki.modell_typen = (lambda alt: (lambda url=None: {}))(ft_ki.modell_typen)
    check("LM Studio: wie bisher (Typen unbekannt = alle außer Embedding)",
          ft.modell_liste(url="http://127.0.0.1:1234/v1") == ["bild-a", "text-b"])
finally:
    ft_ki.OpenAI, ft_ki.ollama_faehigkeiten = _alt_openai, _alt_faeh
check("Ollama nicht erreichbar: Fähigkeiten leer (nichts wird gefiltert oder abgeschaltet)",
      ft_ki.ollama_faehigkeiten("x", url="http://127.0.0.1:9/v1") == [])
check("Servernamen für Meldungen", ft.ki_server_name("ollama") == "Ollama" and ft.ki_server_name("lmstudio") == "LM Studio"
      and ft.ki_server_name("aus") == "ohne KI")

print("2) Ollama: Denk-Modelle antworten ohne „Nachdenken“")
from PIL import Image
tmp = tempfile.mkdtemp()
bild = os.path.join(tmp, "a.jpg"); Image.new("RGB", (64, 48), (90, 120, 200)).save(bild)
aufrufe = []


class _Antwortclient:
    class chat:
        class completions:
            @staticmethod
            def create(**k):
                aufrufe.append(k)
                nachricht = types.SimpleNamespace(content=json.dumps({"beschreibung": "Ein Test.", "tags": ["Himmel"]}))
                return types.SimpleNamespace(model=k.get("model"), choices=[types.SimpleNamespace(message=nachricht,
                                                                                                  finish_reason="stop")])


_alt_client = ft_ki.client
ft_ki.client = _Antwortclient
ft_ki.ollama_faehigkeiten = lambda m, url=None: ["completion", "vision", "thinking"]
try:
    ft.KI_SERVER = "ollama"
    ft_ki.analysiere_bild(bild, "denk-modell", "Bitte taggen.", {})
    check("Ollama + Denk-Modell: reasoning_effort „none“ (Denken aus)",
          aufrufe[-1].get("extra_body") == {"reasoning_effort": "none"}, aufrufe[-1].get("extra_body"))
    ft_ki.ollama_faehigkeiten = lambda m, url=None: ["completion", "vision"]
    ft_ki.analysiere_bild(bild, "normal", "Bitte taggen.", {})
    check("Ollama + Modell ohne Denken: nichts zusätzlich", "extra_body" not in aufrufe[-1], aufrufe[-1].keys())
    ft.KI_SERVER = "lmstudio"
    ft_ki.analysiere_bild(bild, "lm", "Bitte taggen.", {})
    check("LM Studio: Anfrage unverändert", "extra_body" not in aufrufe[-1], aufrufe[-1].keys())
finally:
    ft_ki.client, ft_ki.ollama_faehigkeiten = _alt_client, _alt_faeh

print("3) Einstellungen: Prüfen und Speichern")
os.environ["APPDATA"] = os.path.join(tmp, "appdata")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"Oberfläche ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
ge = gui.gui_einstellungen
w = dict(ge.STANDARD); w["BILD_ORDNER"] = tmp
w["KI_SERVER"], w["LM_STUDIO_URL"] = "aus", ""
check("Ohne KI: leere Adresse ist kein Fehler", ge.uebernehme_einstellungen(w) == [] and ft.KI_SERVER == "aus",
      ge.uebernehme_einstellungen(w))
w["KI_SERVER"], w["LM_STUDIO_URL"] = "ollama", ""
check("Mit KI: Adresse muss stimmen", any("Adresse" in f for f in ge.uebernehme_einstellungen(w)))
w["KI_SERVER"], w["LM_STUDIO_URL"] = "unsinn", "http://127.0.0.1:1234/v1"
check("Unbekannter Wert: zurück auf LM Studio", ge.uebernehme_einstellungen(w) == [] and ft.KI_SERVER == "lmstudio")
_pf = os.path.join(tmp, "e.json")
w["KI_SERVER"] = "ollama"; ge.speichere_einstellungen(w, _pf)
check("KI-Server wird gespeichert und geladen", ge.lade_einstellungen(_pf)["KI_SERVER"] == "ollama")
check("Vorgabe: LM Studio", ge.STANDARD["KI_SERVER"] == "lmstudio", ge.STANDARD["KI_SERVER"])

print("4) Oberfläche: Wechsel des KI-Servers, „Ohne KI“ graut aus")
gui.lade_modelle = lambda url: []
antworten = []
gui.messagebox.showinfo = lambda *a, **k: antworten.append(a[1] if len(a) > 1 else "")
gui.messagebox.showwarning = gui.messagebox.showinfo
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json"))
fenster.update()
check("Auswahl unter „Technik & System“: LM Studio, Ollama, Ohne KI",
      set(app.ki_server_knoepfe) == {"lmstudio", "ollama", "aus"} and app.vars["KI_SERVER"].get() == "lmstudio")
app.vars["LM_STUDIO_URL"].set("http://127.0.0.1:1234/v1")
app.ki_server_knoepfe["ollama"].invoke(); fenster.update()
check("Wechsel zu Ollama: Standard-Adresse von Ollama vorgeschlagen",
      app.vars["LM_STUDIO_URL"].get() == "http://127.0.0.1:11434/v1", app.vars["LM_STUDIO_URL"].get())
app.vars["LM_STUDIO_URL"].set("http://127.0.0.1:5555/v1")
app.ki_server_knoepfe["lmstudio"].invoke(); fenster.update()
check("Eigene Adresse bleibt beim Wechsel stehen", app.vars["LM_STUDIO_URL"].get() == "http://127.0.0.1:5555/v1")
app.vars["LM_STUDIO_URL"].set("http://127.0.0.1:1234/v1")
app.setze_modus("normal"); fenster.update()
app.ki_server_knoepfe["aus"].invoke(); fenster.update()
# Schritt 313/317: Schild „Ohne KI – einschalten mit ‚Auswählen …‘“, Modellauswahl ausgeblendet, Hinweis an ihrer Stelle
check("Ohne KI: Modellauswahl ausgegraut und ausgeblendet, Kopf zeigt grau „Ohne KI“",
      str(app.modell_box.cget("state")) == "disabled" and not app.modell_box.winfo_manager()
      and bool(app.modell_aus_hinweis.winfo_manager()) and "Ohne KI" in app.lm_status.cget("text"),
      (app.modell_box.cget("state"), app.lm_status.cget("text")))
check("Ohne KI: „Fotos taggen“ steht auf „Nur analysieren“", app.modus.get() == "analyse"
      and app.vars["NUR_ANALYSIEREN"].get() is True)
app.setze_modus("normal"); fenster.update()
check("Ohne KI: Normaler Durchlauf/Vergleichsmodus nicht wählbar (ausgegraut)", app.modus.get() == "analyse"
      and str(app.seg_knoepfe["normal"].cget("fg")) == gui.gui_stil.HELLGRAU
      and "KI ausgeschaltet" in app.modus_info.cget("text"), app.modus_info.cget("text"))
check("Ohne KI: Adresse und KI-Parameter ausgegraut",
      all(w.instate(["disabled"]) for k in app.KI_FELDER for w in app.feld_widgets[k][1] if hasattr(w, "instate")),
      [(k, str(w), w.state()) for k in app.KI_FELDER for w in app.feld_widgets[k][1]
       if hasattr(w, "instate") and not w.instate(["disabled"])])
antworten.clear()
app.starten(nur_dateien=[bild]); fenster.update()
check("Ohne KI: „Neu taggen“ (Problemfotos) startet nicht, sondern erklärt warum",
      not app.lauf.laeuft() and any("ausgeschaltet" in a for a in antworten), antworten)
app.pruefe_programme(); fenster.update(); time.sleep(0.3); fenster.update()
check("Ohne KI: neues Prüfen meldet keinen Fehler, nur „Ohne KI“", "Ohne KI" in app.lm_status.cget("text"),
      app.lm_status.cget("text"))
app.ki_server_knoepfe["lmstudio"].invoke(); fenster.update()
check("Mit KI wieder: Modellauswahl sichtbar, Hinweis weg", bool(app.modell_box.winfo_manager())
      and not app.modell_aus_hinweis.winfo_manager())
app.setze_modus("normal"); fenster.update()
check("Zurück zu LM Studio: alles wieder bedienbar", str(app.modell_box.cget("state")) == "normal"
      and app.modus.get() == "normal" and not app.feld_widgets["LM_STUDIO_URL"][1][-1].instate(["disabled"]))
app.vars["KI_SERVER"].set("aus"); fenster.update(); fenster.update_idletasks(); fenster.update()
check("Auch beim Laden von Einstellungen (Wert gesetzt, nicht geklickt) wird ausgegraut",
      str(app.modell_box.cget("state")) == "disabled", app.modell_box.cget("state"))
app.vars["KI_SERVER"].set("lmstudio"); fenster.update()
app.alles_beenden()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
