# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 244 (EXE-Test Tag-Sprache English/Español, 01.12.2026): Unterstrich in Tags = Leerzeichen, en/es-Regel
# „mehrteilige Begriffe mit Leerzeichen“, Hinweis „vorhandene Schlagwörter können anderssprachig sein“, Wörterbuch je
# Lauf neu suchen, Rechtschreibkorrektur nur über GANZE Wörter („Milka“ wurde zu „Milk“), Marke „Milka“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, importlib.util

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
IN = sys.modules["ft_inhalt"]
RS = sys.modules["ft_rechtschreibung"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.BESTAND = {}

print("1) Unterstrich = Leerzeichen")
ft.TAG_SPRACHE = "en"
r = ft.bereinige_ki_tags(["Remote_control", "Fish_wall_decorations", "_Dog_"], {})
check("„Remote_control“ -> „Remote control“ (auch mehrere, auch am Rand)", r == ["Remote control", "Fish wall decorations",
                                                                                "Dog"], r)
ft.TAG_SPRACHE = "de"
check("Auch im Deutschen", ft.bereinige_ki_tags(["Holz_Stapel"], {}) == ["Holz Stapel"])

print("2) Anfrage Englisch/Spanisch")
for k, wort in (("en", "another language"), ("es", "otro idioma")):
    regeln = IN.eingebaute_regeln(k)
    check(f"{k}: Regel „mehrteilige Begriffe mit Leerzeichen“ als letzte Regel", len(regeln) == 9
          and ("space" in regeln[-1] or "espacio" in regeln[-1]), regeln[-1])
    check(f"{k}: Kontext- und Vokabular-Satz sagen „kann anderssprachig sein - antworte in der Tag-Sprache“",
          wort in IN.text("anfrage", "kontext", sprache=k) and wort in IN.text("anfrage", "vokabular", sprache=k))
    check(f"{k}: Vokabular-Liste steht weiter am Ende", IN.text("anfrage", "vokabular", sprache=k, liste="X").endswith(": X."))
check("Deutsch unverändert: 8 Regeln, kein neuer Satz", len(IN.eingebaute_regeln("de")) == 8
      and "Sprache" not in IN.text("anfrage", "kontext", sprache="de"))
ft.TAG_SPRACHE = "en"
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
os.makedirs(os.path.join(bib, "en"))
open(os.path.join(bib, "en", "AI_Rules.txt"), "w", encoding="utf-8").write(
    "# Bibliothek-Stand: 23\n" + "\n".join(IN.eingebaute_regeln("en")[:8]) + "\n")
_, _, info = ft.lade_bibliotheken(bib)
check("Bestehende „AI_Rules.txt“ (Stand 23) bekommt die neue Regel", ft.BIBLIOTHEK_STAND >= 24
      and info["regeln"] == IN.eingebaute_regeln("en"), len(info["regeln"]))
check("Marke „Milka“ eingebaut und in der Markendatei", ft.EINGEBAUTE_MARKEN.get("milka") == "Milka"
      and "milka = Milka" in open(os.path.join(bib, "en", "Brands.txt"), encoding="utf-8").read())
ft.lade_bibliotheken("")

print("3) Wörterbuch je Lauf neu suchen")
RS.VERFUEGBAR.clear(); RS.VERFUEGBAR.update({"en": False, "de": "de-DE"})
RS.neu_suchen()
check("„kein Wörterbuch“ wird vergessen, ein gefundenes bleibt", RS.VERFUEGBAR == {"de": "de-DE"}, RS.VERFUEGBAR)
src = open(SKRIPT, encoding="utf-8").read()
check("Jeder Lauf sucht neu (main)", src.index("ft_rechtschreibung.neu_suchen()") < src.index("def lauf(") if "def lauf(" in src
      else "ft_rechtschreibung.neu_suchen()" in src[src.index("def main"):src.index("def main") + 600])
RS.VERFUEGBAR.clear()

print("4) Rechtschreibkorrektur nur über ganze Wörter")
check("Ganzes Wort", RS._als_wort("milk", "a glass of milk.") and not RS._als_wort("milk", "a milka advent calendar")
      and not RS._als_wort("pale", "sobre palets de madera") and RS._als_wort("Dog", "a dog sleeps"))
alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
RS.ist_richtig = lambda w: w.lower() in {"milk", "dog", "pale"}
RS.vorschlaege = lambda w, anzahl=5: {"milka": ["Milk"], "palet": ["Pale"], "doog": ["Dog"]}.get(w.lower(), [])
try:
    ft.RECHTSCHREIBPRUEFUNG = True; ft.UNBEKANNTE_TAGS_WEGLASSEN = False
    tags, h = RS.pruefe_tags(["Milka", "Advent"], "A Milka Advent calendar on a stovetop.")
    check("„Milka“ bleibt (war: „Milka -> Milk“ in Tag und Beschreibung)", tags == ["Milka", "Advent"]
          and "Milk" not in h.replace("Milka", ""), (tags, h))
    tags, h = RS.pruefe_tags(["Palet"], "Ventanas sobre palets de madera.")
    check("„Palet“ bleibt (war: „Palet -> Pale“)", tags == ["Palet"], (tags, h))
    tags, h = RS.pruefe_tags(["Doog"], "A dog sleeps on the sofa.")
    check("Echter Tippfehler wird weiter korrigiert („Doog“ -> „Dog“)", tags == ["Dog"] and "Doog -> Dog" in h, (tags, h))
    tags, h = RS.pruefe_tags(["Milka"], "A Milka box.", bekannt={"milka"})
    check("Bekannte Wörter (z. B. Marken) werden gar nicht geprüft", tags == ["Milka"] and h == "", (tags, h))
finally:
    RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs
check("Lauf: Ziele der Synonyme und Marken gelten als bekannt (Kern)",
      "ft_bibliotheken.synonyme().values()" in src)
ft.TAG_SPRACHE = "de"

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
