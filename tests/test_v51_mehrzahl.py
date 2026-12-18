# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 241 (Mehrsprachigkeit Phase 4): Einzahl/Mehrzahl an vorhandene Tags angleichen - nach den Regeln der Sprache
# der Tags (inhalt\<kürzel>\listen.json „mehrzahl“). Deutsch unverändert.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, importlib.util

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

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.BESTAND_ANGLEICHEN = True

print("1) Regeln je Sprache")
for k in ("de", "en", "es"):
    mz = IN.mehrzahl(k)
    check(f"{k}: Regeln vorhanden (Mehrzahl-Endung, Einzahl-Endung, Mindestlänge)", mz["regeln"]
          and all(len(r) == 3 and r[2] >= 3 for r in mz["regeln"]), mz)
check("Deutsch wie bisher (en 5, n 4, er 4, e 5, s 4; Umlaut, Verb, kein Dativ)",
      IN.mehrzahl("de") == {"regeln": [("en", "", 5), ("n", "", 4), ("er", "", 4), ("e", "", 5), ("s", "", 4)],
                            "umlaut": True, "verb_klein": True, "kein_dativ": True, "akzente_gleich": False})
check("Nur Spanisch übergeht Akzente, nur Deutsch kennt Umlaut/Verb/Dativ",
      IN.mehrzahl("es")["akzente_gleich"] and not IN.mehrzahl("en")["akzente_gleich"]
      and not any(IN.mehrzahl(k)[s] for k in ("en", "es") for s in ("umlaut", "verb_klein", "kein_dativ")))

print("2) Spanisch")
ft.TAG_SPRACHE = "es"
ft.BESTAND = {"árbol": "Árbol", "pez": "Pez", "camión": "Camión", "casa": "Casa", "flores": "Flores", "farol": "Farol",
              "noch": "Noch", "me": "Me"}
for wort, erwartet in {"Árboles": "Árbol", "Peces": "Pez", "Camiones": "Camión", "Casas": "Casa", "Faroles": "Farol",
                       "Noche": None, "Mes": None, "Casa": None}.items():
    check(f"Einzahl im Bestand: {wort} -> {erwartet}", ft.einzahl_im_bestand(wort) == erwartet, ft.einzahl_im_bestand(wort))
check("Mehrzahl im Bestand: Flor -> Flores", ft.mehrzahl_im_bestand("Flor") == "Flores", ft.mehrzahl_im_bestand("Flor"))
ft.BESTAND = {"peces": "Peces", "camiones": "Camiones"}
check("Mehrzahl im Bestand: Pez -> Peces, Camión -> Camiones (Akzent)",
      ft.mehrzahl_im_bestand("Pez") == "Peces" and ft.mehrzahl_im_bestand("Camión") == "Camiones",
      (ft.mehrzahl_im_bestand("Pez"), ft.mehrzahl_im_bestand("Camión")))
ft.BESTAND = {"farol": "Farol"}
del ft.LETZTE_ANGLEICHUNGEN[:]
check("Beim Bereinigen angewandt (Faroles -> Farol) und für die CSV gemerkt",
      ft.bereinige_ki_tags(["Faroles"], {}) == ["Farol"] and ft.LETZTE_ANGLEICHUNGEN == ["Faroles -> Farol"])
check("Paar im selben Foto erkannt (Flores/Flor, Camiones/Camión) - KI-Form fällt weg",
      ft.ist_formen_paar("Flores", "Flor") and ft.ist_formen_paar("Camiones", "Camión")
      and ft.entferne_formen_dubletten(["Faroles", "Mar"], ["Farol"]) == (["Mar"], ["Faroles"]))
check("Keine deutschen Endungen mehr im Spanischen (Noche ist nicht Mehrzahl von Noch)",
      not ft.ist_formen_paar("Noche", "Noch"))

print("3) Englisch")
ft.TAG_SPRACHE = "en"
ft.BESTAND = {"city": "City", "leaf": "Leaf", "box": "Box", "dog": "Dog", "knife": "Knife", "bus": "Bus", "gard": "Gard"}
for wort, erwartet in {"Cities": "City", "Leaves": "Leaf", "Boxes": "Box", "Dogs": "Dog", "Knives": "Knife",
                       "Buses": "Bus", "Garden": None}.items():
    check(f"Einzahl im Bestand: {wort} -> {erwartet}", ft.einzahl_im_bestand(wort) == erwartet, ft.einzahl_im_bestand(wort))
ft.BESTAND = {"puppies": "Puppies", "wolves": "Wolves"}
check("Mehrzahl im Bestand: Puppy -> Puppies, Wolf -> Wolves",
      ft.mehrzahl_im_bestand("Puppy") == "Puppies" and ft.mehrzahl_im_bestand("Wolf") == "Wolves",
      (ft.mehrzahl_im_bestand("Puppy"), ft.mehrzahl_im_bestand("Wolf")))
check("Kein Verb-Sonderfall im Englischen (kleines „fishes“ neben „Fish“ ist ein Paar)", ft.ist_formen_paar("fishes", "Fish"))

print("4) Deutsch unverändert")
ft.TAG_SPRACHE = "de"
ft.BESTAND = {"lagerregal": "Lagerregal", "baum": "Baum", "fisch": "Fisch", "priester": "Priester"}
check("Lagerregale -> Lagerregal, Bäume -> Baum, Reise bleibt", ft.einzahl_im_bestand("Lagerregale") == "Lagerregal"
      and ft.einzahl_im_bestand("Bäume") == "Baum" and ft.einzahl_im_bestand("Reise") is None)
check("„fischen“ bleibt Verb, kein Paar mit „Fisch“", not ft.ist_formen_paar("fischen", "Fisch")
      and ft.einzahl_im_bestand("fischen") is None)
ft.BESTAND = {"priestern": "Priestern"}
check("Kein Dativ „Priestern“", ft.mehrzahl_im_bestand("Priester") is None)
ft.BESTAND = {}

print("5) Schritt 289: Formen aus demselben Lauf (Nutzer 07.12.2026: „Marktstand“ 1× neben „Marktstände“ 3×)")
ft.LAUF_FORMEN = {}
ft.merke_lauf_formen(["Einkaufszentrum", "Marktstände", "Ried im Innkreis"])
check("Spätere „Marktstand“ -> „Marktstände“ (zuerst vergebene Form)", ft.mehrzahl_im_bestand("Marktstand") == "Marktstände",
      ft.mehrzahl_im_bestand("Marktstand"))
check("Tags mit Leerzeichen werden nicht gemerkt", "ried im innkreis" not in ft.LAUF_FORMEN, ft.LAUF_FORMEN)
ft.LAUF_FORMEN = {}
ft.merke_lauf_formen(["Marktstand"])
check("Umgekehrt: „Marktstände“ -> „Marktstand“", ft.einzahl_im_bestand("Marktstände") == "Marktstand",
      ft.einzahl_im_bestand("Marktstände"))
ft.merke_lauf_formen(["MARKTSTAND"])
check("Zuerst gemerkte Schreibweise bleibt", ft.LAUF_FORMEN.get("marktstand") == "Marktstand", ft.LAUF_FORMEN)
ft.LAUF_FORMEN = {"marktstände": "MARKTSTÄNDE"}
ft.BESTAND = {"marktstände": "Marktstände"}
check("Vorhandene Tags haben Vorrang vor Formen des Laufs", ft.mehrzahl_im_bestand("Marktstand") == "Marktstände",
      ft.mehrzahl_im_bestand("Marktstand"))
ft.BESTAND = {}
ft.BESTAND_ANGLEICHEN = False
ft.LAUF_FORMEN = {}
ft.merke_lauf_formen(["Marktstände"])
check("Häkchen „angleichen“ aus: nichts gemerkt", not ft.LAUF_FORMEN, ft.LAUF_FORMEN)
ft.BESTAND_ANGLEICHEN = True
ft.LAUF_FORMEN = {}
check("Kern setzt die Formen je Lauf zurück und merkt sie nach der Planung",
      "ft_tags.LAUF_FORMEN = {}" in open(SKRIPT, encoding="utf-8").read()
      and "ft_tags.merke_lauf_formen([t for t in plan[\"ki_subject\"] if t.lower() in sach_ki])" in open(SKRIPT, encoding="utf-8").read()
      and open(SKRIPT, encoding="utf-8").read().index("sach_ki = {") < open(SKRIPT, encoding="utf-8").read().index("ft_tags.ort_tags(ortsdaten"))

print("6) Schritt 395: nie von einem richtigen Wort zu einem unbekannten aus demselben Lauf („Sandale“ -> „Sandal“)")
RS = sys.modules["ft_rechtschreibung"]
alt_richtig = RS.ist_richtig
woerter = {"Sandale": True, "Sandal": False, "Marktstand": True, "Marktstände": True, "Xyzform": False, "Xyzforme": False}
try:
    RS.ist_richtig = lambda w: woerter.get(w)
    ft.RECHTSCHREIBPRUEFUNG = True
    ft.BESTAND = {}; ft.LAUF_FORMEN = {"sandal": "Sandal"}
    check("„Sandale“ bleibt", ft.einzahl_im_bestand("Sandale") is None, ft.einzahl_im_bestand("Sandale"))
    ft.LAUF_FORMEN = {"sandale": "Sandale"}
    check("„Sandal“ -> „Sandale“ weiter", ft.mehrzahl_im_bestand("Sandal") == "Sandale", ft.mehrzahl_im_bestand("Sandal"))
    ft.LAUF_FORMEN = {"marktstände": "Marktstände"}
    check("beide richtig: weiter angleichen", ft.mehrzahl_im_bestand("Marktstand") == "Marktstände")
    ft.LAUF_FORMEN = {"xyzform": "Xyzform"}
    check("beide unbekannt: weiter angleichen", ft.einzahl_im_bestand("Xyzforme") == "Xyzform")
    ft.LAUF_FORMEN = {}; ft.BESTAND = {"sandal": "Sandal"}
    check("eigene Tags behalten Vorrang", ft.einzahl_im_bestand("Sandale") == "Sandal")
    ft.BESTAND = {}; ft.LAUF_FORMEN = {"sandal": "Sandal"}; RS.ist_richtig = lambda w: None
    check("ohne Wörterbuch wie bisher", ft.einzahl_im_bestand("Sandale") == "Sandal")
finally:
    RS.ist_richtig = alt_richtig
    ft.BESTAND = {}; ft.LAUF_FORMEN = {}

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
