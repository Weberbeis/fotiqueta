# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 245 (EXE-Test 01.12.2026, Tag-Sprache English): zusammengeschriebene Begriffe („Cardboardboxes“, „CoffeeTable“)
# über den Vorschlag des Wörterbuchs trennen - nur bei genau denselben Buchstaben und nur in Sprachen ohne
# zusammengesetzte Wörter (nicht Deutsch).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, importlib.util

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
RS = sys.modules["ft_rechtschreibung"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


VORSCHLAEGE = {"cardboardboxes": ["Cardboard boxes"], "coffeetable": ["Coffee Table", "Coffeetables"],
               "handtruck": ["Hand truck"], "milka": ["Milk", "Mil ka"], "getränkbecher": ["Getränk Becher"],
               "fotiqua": ["Photique"], "mesacentro": ["Mesa centro"], "cardbord": ["Cardboard"]}
RICHTIG = {"cardboard", "boxes", "coffee", "table", "hand", "truck", "milk", "mil", "mesa", "centro", "getränk", "becher"}
alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
RS.ist_richtig = lambda w: w.lower() in RICHTIG
RS.vorschlaege = lambda w, anzahl=5: VORSCHLAEGE.get(w.lower(), [])
ft.RECHTSCHREIBPRUEFUNG = True; ft.UNBEKANNTE_TAGS_WEGLASSEN = False
try:
    print("1) Gleiche Buchstaben")
    check("„Cardboard boxes“ = „Cardboardboxes“, „Coffee Table“ = „CoffeeTable“",
          RS._gleiche_buchstaben("Cardboard boxes", "Cardboardboxes") and RS._gleiche_buchstaben("Coffee Table", "CoffeeTable"))
    check("Nie „Milk“ = „Milka“, nie „Cardboard“ = „Cardbord“",
          not RS._gleiche_buchstaben("Milk", "Milka") and not RS._gleiche_buchstaben("Cardboard", "Cardbord"))

    print("2) Englisch: trennen")
    ft.TAG_SPRACHE = "en"
    tags, h = RS.pruefe_tags(["Cardboardboxes", "CoffeeTable", "Handtruck", "Dog"], "A dog next to boxes.")
    check("Getrennt nach dem Vorschlag des Wörterbuchs", tags == ["Cardboard boxes", "Coffee Table", "Hand truck", "Dog"], tags)
    check("Steht als Korrektur im Hinweis und gilt auch für die Beschreibung",
          "Cardboardboxes -> Cardboard boxes" in h and ("Handtruck", "Hand truck") in RS.LETZTE_KORREKTUREN, h)
    tags, h = RS.pruefe_tags(["Milka", "Fotiqua"], "A Milka box.")
    check("Andere Buchstaben: nie getrennt/ersetzt (Milka, Fotiqua bleiben, gemeldet)", tags == ["Milka", "Fotiqua"]
          and "Unbekanntes Wort: Milka, Fotiqua" in h, (tags, h))
    VORSCHLAEGE["digikam"] = ["Digi Kam"]
    tags, _ = RS.pruefe_tags(["DigiKam"], "")
    check("Teilwort kein Wort / zu kurz: nicht zerlegt („Mil ka“, „Digi Kam“)", tags == ["DigiKam"], tags)
    tags, h = RS.pruefe_tags(["Milka"], "", bekannt={"milka"})
    check("Bekannte Marke wird gar nicht geprüft", tags == ["Milka"] and h == "")

    print("3) Spanisch: ebenfalls")
    ft.TAG_SPRACHE = "es"
    tags, _ = RS.pruefe_tags(["Mesacentro"], "")
    check("„Mesacentro“ -> „Mesa centro“", tags == ["Mesa centro"], tags)

    print("4) Deutsch: zusammengesetzte Wörter bleiben")
    ft.TAG_SPRACHE = "de"
    tags, h = RS.pruefe_tags(["Getränkbecher"], "Ein Tisch.")
    check("„Getränkbecher“ wird NICHT in „Getränk Becher“ getrennt (nur gemeldet)", tags == ["Getränkbecher"]
          and "Unbekanntes Wort: Getränkbecher" in h, (tags, h))
finally:
    RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs
    ft.TAG_SPRACHE = "de"

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
