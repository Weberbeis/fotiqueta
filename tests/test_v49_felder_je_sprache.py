# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 239 (Mehrsprachigkeit Phase 4, Nutzer 30.11.2026: „Ja, getrennt“): Hauptkategorien, eigene Synonyme,
# unerwünschte und geschützte Tags und eigene Regeln haben je Sprache der Tags einen eigenen Inhalt.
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
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
GE = gui.gui_einstellungen
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.askyesno = lambda *a, **k: True
ft.TAG_SPRACHE = "de"

print("1) Schlüssel und Vorgaben")
check("Fünf Felder je Tag-Sprache (inkl. eigener Regeln)", set(GE.JE_TAG_SPRACHE) == {
    "HAUPTKATEGORIEN", "TAG_SYNONYME", "UNERWUENSCHTE_TAGS", "GESCHUETZTE_TAGS", "PROMPT_REGELN"})
check("Deutsch unter dem bisherigen Schlüssel, sonst „@en“/„@es“", GE.sprach_schluessel("TAG_SYNONYME", "de") == "TAG_SYNONYME"
      and GE.sprach_schluessel("TAG_SYNONYME", "es") == "TAG_SYNONYME@es")
check("Vorgaben: Hauptkategorien in der Sprache, eigene Listen leer",
      GE.STANDARD["HAUPTKATEGORIEN@es"].startswith("Familia, Amigos") and GE.STANDARD["HAUPTKATEGORIEN@en"].startswith(
          "Family, Friends") and GE.STANDARD["HAUPTKATEGORIEN"].startswith("Familie, Freunde")
      and GE.STANDARD["TAG_SYNONYME@es"] == "" and GE.STANDARD["PROMPT_REGELN@en"] == "")

print("2) Speichern, Laden, Übernehmen")
tmp = tempfile.mkdtemp()
pf = os.path.join(tmp, "gui_einstellungen.json")
w = dict(GE.STANDARD, BILD_ORDNER=tmp, TAG_SPRACHE="de", TAG_SYNONYME="tuna = Thunfisch",
         **{"TAG_SYNONYME@es": "atún = Atún", "UNERWUENSCHTE_TAGS@es": "cosa", "HAUPTKATEGORIEN@es": "Pesca, Barcos",
            "PROMPT_REGELN@es": "Mi regla."})
GE.speichere_einstellungen(w, pf)
datei = json.load(open(pf, encoding="utf-8"))
check("Datei: Deutsch unter dem alten Schlüssel, Spanisch mit „@es“", datei["TAG_SYNONYME"] == "tuna = Thunfisch"
      and datei["TAG_SYNONYME@es"] == "atún = Atún")
geladen = GE.lade_einstellungen(pf)
check("Laden liest alle Sprachen", geladen["TAG_SYNONYME@es"] == "atún = Atún"
      and geladen["HAUPTKATEGORIEN@es"] == "Pesca, Barcos" and geladen["TAG_SYNONYME"] == "tuna = Thunfisch")
alt = os.path.join(tmp, "alt.json")
json.dump({"TAG_SYNONYME": "a = B", "HAUPTKATEGORIEN": "Fische"}, open(alt, "w", encoding="utf-8"))
g2 = GE.lade_einstellungen(alt)
check("Alte Datei (ohne „@“): Deutsch bleibt, andere Sprachen mit Vorgabe", g2["TAG_SYNONYME"] == "a = B"
      and g2["HAUPTKATEGORIEN"] == "Fische" and g2["HAUPTKATEGORIEN@es"].startswith("Familia") and g2["TAG_SYNONYME@es"] == "")
check("Übernehmen mit Deutsch: deutsche Felder", GE.uebernehme_einstellungen(geladen) == []
      and ft.TAG_SYNONYME == {"tuna": "Thunfisch"} and ft.HAUPTKATEGORIEN[0] == "Familie" and ft.PROMPT_REGELN == [])
geladen["TAG_SPRACHE"] = "es"
check("Übernehmen mit Spanisch: spanische Felder", GE.uebernehme_einstellungen(geladen) == []
      and ft.TAG_SYNONYME == {"atún": "Atún"} and ft.HAUPTKATEGORIEN == ["Pesca", "Barcos"]
      and ft.UNERWUENSCHTE_TAGS == {"cosa"} and ft.PROMPT_REGELN == ["Mi regla."], (ft.TAG_SYNONYME, ft.HAUPTKATEGORIEN))
check("Wirksame Hauptkategorien = eigene spanische Liste", sys.modules["ft_inhalt"].hauptkategorien() == ["Pesca", "Barcos"])
ft.TAG_SPRACHE = "de"

print("3) Oberfläche: Felder wechseln mit der Sprache der Tags")
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)


def feld(k):
    v = app.vars[k]
    return v.get("1.0", "end").strip() if isinstance(v, tk.Text) else v.get()


check("Start mit Deutsch: deutsche Inhalte im Feld", feld("TAG_SYNONYME") == "tuna = Thunfisch"
      and feld("HAUPTKATEGORIEN").startswith("Familie"))
app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
check("Auf Spanisch umgeschaltet: spanische Inhalte", feld("TAG_SYNONYME") == "atún = Atún"
      and feld("HAUPTKATEGORIEN") == "Pesca, Barcos" and feld("PROMPT_REGELN") == "Mi regla."
      and feld("UNERWUENSCHTE_TAGS") == "cosa", (feld("TAG_SYNONYME"), feld("HAUPTKATEGORIEN")))
app.vars["GESCHUETZTE_TAGS"].delete("1.0", "end"); app.vars["GESCHUETZTE_TAGS"].insert("1.0", "Boda")
app.tag_sprache_box.set("English"); app.tag_sprache_gewaehlt()
check("Englisch: Vorgaben (englische Kategorien, leere eigene Listen)", feld("HAUPTKATEGORIEN").startswith("Family")
      and feld("TAG_SYNONYME") == "" and feld("GESCHUETZTE_TAGS") == "")
app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
check("Zurück auf Spanisch: eben Eingetipptes ist noch da", feld("GESCHUETZTE_TAGS") == "Boda")
app.tag_sprache_box.set("Deutsch"); app.tag_sprache_gewaehlt()
check("Zurück auf Deutsch: deutsche Inhalte unverändert", feld("TAG_SYNONYME") == "tuna = Thunfisch"
      and feld("GESCHUETZTE_TAGS") == "")
datei = json.load(open(pf, encoding="utf-8"))
check("Gespeichert: alle Sprachen in der Datei", datei["TAG_SPRACHE"] == "de" and datei["GESCHUETZTE_TAGS@es"] == "Boda"
      and datei["TAG_SYNONYME"] == "tuna = Thunfisch" and datei["HAUPTKATEGORIEN@en"].startswith("Family"), datei.get("GESCHUETZTE_TAGS@es"))
app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
check("Lauf übernimmt die Felder der gewählten Sprache", GE.uebernehme_einstellungen(app.werte()) == []
      and ft.GESCHUETZTE_TAGS == {"boda"} and ft.TAG_SYNONYME == {"atún": "Atún"})
app.standardwerte()
check("„Alle Einstellungen zurücksetzen“: Tag-Sprache bleibt, Felder mit Vorgabe der Sprache",
      app.vars["TAG_SPRACHE"].get() == "es" and feld("HAUPTKATEGORIEN").startswith("Familia")
      and feld("TAG_SYNONYME") == "" and ft.TAG_SPRACHE == "es")
fenster.destroy()

print("4) Neustart mit gespeicherter Tag-Sprache")
w2 = dict(GE.STANDARD, BILD_ORDNER=tmp, TAG_SPRACHE="es", TAG_SYNONYME="tuna = Thunfisch",
          **{"TAG_SYNONYME@es": "atún = Atún"})
pf2 = os.path.join(tmp, "g2.json")
GE.speichere_einstellungen(w2, pf2)
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf2)
check("Felder zeigen gleich die gespeicherte Tag-Sprache", feld("TAG_SYNONYME") == "atún = Atún"
      and app.werte()["TAG_SYNONYME"] == "tuna = Thunfisch" and app.werte()["TAG_SYNONYME@es"] == "atún = Atún")
fenster.destroy()
ft.TAG_SPRACHE = "de"
ft.TAG_SYNONYME = {}; ft.UNERWUENSCHTE_TAGS = set(); ft.GESCHUETZTE_TAGS = set(); ft.PROMPT_REGELN = []

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
