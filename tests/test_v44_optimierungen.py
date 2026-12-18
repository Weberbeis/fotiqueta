# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritte 231-233 (Optimierungen, Nutzer 30.11.2026): (1) Rechtschreib-Korrektur auch in der Beschreibung,
# (2) Vergleichsübersicht: ein Fehler überschreibt kein gutes Ergebnis, (4) Knopf „Tag-Editor“ im Fenster „Problemfotos“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, csv, tempfile, importlib.util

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
import ft_rechtschreibung as RS

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) Rechtschreib-Korrektur auch in der Beschreibung (Schritt 231)")
b, g = RS.korrigiere_beschreibung("Zwei Männer halten einen riesigen Thunfich. Der Thunfich wiegt 30 kg.", [("Thunfich", "Thunfisch")])
check("Ganzes Wort überall ersetzt, Hinweis nennt die Korrektur",
      b == "Zwei Männer halten einen riesigen Thunfisch. Der Thunfisch wiegt 30 kg." and g == ["Thunfich -> Thunfisch"], (b, g))
b, g = RS.korrigiere_beschreibung("Thunfichfang am See, ein thunfich am Haken", [("Thunfich", "Thunfisch")])
check("Teil eines längeren Worts bleibt, Kleinschreibung am Wortanfang bleibt",
      b == "Thunfichfang am See, ein thunfisch am Haken" and g, (b, g))
check("Ohne Korrekturen oder ohne Beschreibung unverändert",
      RS.korrigiere_beschreibung("Text", []) == ("Text", []) and RS.korrigiere_beschreibung("", [("a", "b")]) == ("", []))
alt = (ft.RECHTSCHREIBPRUEFUNG, RS.ist_richtig, RS.vorschlaege)
try:
    ft.RECHTSCHREIBPRUEFUNG = True
    RS.ist_richtig = lambda w: w.lower() != "thunfich"
    RS.vorschlaege = lambda w: ["Thunfisch"]
    tags, hinweis = RS.pruefe_tags(["Thunfich", "Fisch"], "Ein riesiger Thunfich", bekannt={"thunfisch"})
    check("pruefe_tags merkt sich die Korrektur für die Beschreibung",
          tags == ["Thunfisch", "Fisch"] and RS.LETZTE_KORREKTUREN == [("Thunfich", "Thunfisch")], (tags, RS.LETZTE_KORREKTUREN))
    RS.pruefe_tags(["Fisch"], "Ein Fisch", bekannt=set())
    check("… und vergisst sie beim nächsten Foto", RS.LETZTE_KORREKTUREN == [])
finally:
    ft.RECHTSCHREIBPRUEFUNG, RS.ist_richtig, RS.vorschlaege = alt
src = open(SKRIPT, encoding="utf-8").read()
check("Der Kern wendet sie direkt nach der Tag-Prüfung an und vermerkt es im CSV-Hinweis",
      src.index("ft_rechtschreibung.korrigiere_beschreibung(beschreibung)") > src.index("ft_rechtschreibung.pruefe_tags(")
      and '"Beschreibung korrigiert: "' in src)

print("2) Vergleichsübersicht: ein Fehler überschreibt kein gutes Ergebnis (Schritt 232)")
tmp = tempfile.mkdtemp()
alt_name = ft.VERGLEICH_NAME
ft.VERGLEICH_NAME = ""
try:
    gut = [{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Vergleich", "KI_Antwort_Tags": "Fisch, Thunfisch",
            "Neu_Beschreibung": "Ein Thunfisch."},
           {"Ordner": ".", "Dateiname": "b.jpg", "Status": "Fehler KI: Timeout"}]
    ft.aktualisiere_vergleich(gut, tmp, "modell-x")
    ft.aktualisiere_vergleich([{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Fehler KI: Error code: 400"},
                               {"Ordner": ".", "Dateiname": "b.jpg", "Status": "Fehler KI: Error code: 400"}],
                              tmp, "modell-x")
    zeilen = {z["Datei"]: z for z in csv.DictReader(open(ft.vergleich_pfad(tmp), encoding="utf-8-sig"), delimiter=";")}
    check("Gutes Ergebnis bleibt bei einem späteren Fehler stehen",
          zeilen["a.jpg"]["modell-x | Tags"] == "Fisch, Thunfisch" and zeilen["a.jpg"]["modell-x | Beschreibung"] == "Ein Thunfisch.",
          zeilen["a.jpg"])
    check("Ein früherer Fehler wird vom neuen Fehler ersetzt", zeilen["b.jpg"]["modell-x | Tags"] == "(Fehler KI: Error code: 400)",
          zeilen["b.jpg"])
    ft.aktualisiere_vergleich([{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Übersprungen (zu wenige KI-Tags: 1, mindestens 3)"}],
                              tmp, "modell-x")
    zeilen = {z["Datei"]: z for z in csv.DictReader(open(ft.vergleich_pfad(tmp), encoding="utf-8-sig"), delimiter=";")}
    check("„Übersprungen (zu wenige KI-Tags)“ ist eine echte Antwort und gilt",
          zeilen["a.jpg"]["modell-x | Tags"].startswith("(Übersprungen"), zeilen["a.jpg"])
finally:
    ft.VERGLEICH_NAME = alt_name

print("4) Knopf „Tag-Editor“ im Fenster „Problemfotos“ (Schritt 233)")
gsrc = open(os.path.join(paket, "gui_problemfotos.py"), encoding="utf-8").read()
check("Knopf da, mit Hinweis, öffnet den Tag-Editor mit Auswahl",
      'self.knoepfe["tageditor"] = b' in gsrc and "self.app.tageditor_oeffnen(ordner, auswahl=" in gsrc)
try:
    import tkinter as tk
    _root = tk.Tk(); _root.withdraw()
except Exception as e:
    _root = None
    print(f"  (Fenster-Teil übersprungen: {e})")
if _root is not None:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    aufrufe = []

    class _App:
        def tageditor_oeffnen(self, ordner=None, auswahl=None):
            aufrufe.append((ordner, auswahl))

    class _F:
        app = _App()
        markierte = lambda self: [{"pfad": os.path.join(tmp, "Unter", "x.jpg")}, {"pfad": os.path.join(tmp, "Unter", "y.jpg")},
                                  {"pfad": os.path.join(tmp, "Anders", "z.jpg")}]
    gui.gui_problemfotos.ProblemFenster.tageditor(_F())
    check("Ordner des ersten Fotos, nur dessen markierte Fotos vorausgewählt",
          aufrufe == [(os.path.join(tmp, "Unter"), [os.path.join(tmp, "Unter", "x.jpg"), os.path.join(tmp, "Unter", "y.jpg")])],
          aufrufe)
    import gui_tageditor as TE
    te = TE.TagEditorFenster.__new__(TE.TagEditorFenster)
    te.vorauswahl = {os.path.normcase(os.path.normpath(os.path.join(tmp, "Unter", "x.jpg")))}
    check("Tag-Editor übernimmt die Vorauswahl beim ersten Einlesen (Code)",
          "self._vorauswahl_jetzt, self.vorauswahl = getattr(self, \"vorauswahl\", set()), set()"
          in open(os.path.join(paket, "gui_tageditor.py"), encoding="utf-8").read())
    _root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
