# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 246 (Nutzer 01.12.2026, Vorschlag des Nutzers): rund 600 Marken je Sprache der Tags in
# inhalt\<kürzel>\listen.json „marken“ - ohne Einträge, die in der Sprache ein normales Wort sind und mehr als den
# Anfangsbuchstaben ändern würden (de „krone = KRONE“, en „roller = ROLLER“ …).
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

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.BESTAND = {}

print("1) Listen je Sprache")
M = {k: IN.liste("marken", k) for k in ("de", "en", "es")}
for k, m in M.items():
    check(f"{k}: rund 600 Marken, Schlüssel klein, nicht zugleich Synonym", len(m) > 550
          and all(s == s.lower() for s in m) and not set(m) & set(IN.liste("synonyme", k)), len(m))
    check(f"{k}: „tegut“ ohne Auslassungszeichen, Milka/IKEA/HOMAG dabei", m.get("tegut") == "tegut"
          and m.get("milka") == "Milka" and m.get("ikea") == "IKEA" and m.get("homag") == "HOMAG")
    check(f"{k}: kein „mercedes“ (Vorname) und kein „omega“, aber „mercedes benz“",
          "mercedes" not in m and "omega" not in m and m.get("mercedes benz") == "Mercedes-Benz")
check("Deutsch ohne Krone, Jura, Zwilling, Amazone - „spar“ bleibt (SPAR)",
      not {"krone", "jura", "zwilling", "amazone"} & set(M["de"]) and M["de"].get("spar") == "SPAR")
check("Englisch ohne roller, apple, spar (normale Wörter)", not {"roller", "apple", "spar"} & set(M["en"]))
check("Spanisch mit lateinamerikanischen Marken", M["es"].get("harina pan") == "Harina P.A.N."
      and M["es"].get("mercado libre") == "Mercado Libre")
check("Deutsch: Liste = Einstellung, nicht mehr im Code", M["de"] is ft.EINGEBAUTE_MARKEN
      and '"ikea": "IKEA"' not in open(os.path.join(os.path.dirname(SKRIPT), "ft_einstellungen.py"), encoding="utf-8").read())
check("Bibliotheks-Stand 25", ft.BIBLIOTHEK_STAND >= 25)

for k, m in M.items():                                 # Schritt 249 (Nutzer 01.12.2026)
    check(f"{k}: Comfee, Grundig, „de longhi“ ergänzt", m.get("comfee") == "Comfee" and m.get("grundig") == "Grundig"
          and m.get("de longhi") == "De'Longhi")
check("Bibliotheks-Stand 26 (bestehende Dateien bekommen die drei Marken)", ft.BIBLIOTHEK_STAND >= 26)
RS = sys.modules["ft_rechtschreibung"]
alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
RS.ist_richtig = lambda w: w.lower() in {"coffee"}
RS.vorschlaege = lambda w, anzahl=5: ["Coffee"] if w.lower() == "comfee" else []
try:
    ft.RECHTSCHREIBPRUEFUNG = True
    bekannt = {v.lower() for v in M["en"].values()}
    tags, h = RS.pruefe_tags(["Comfee"], "A Comfee coffee machine.", bekannt)
    check("Marke „Comfee“ wird nie zu „Coffee“ (englisches Wörterbuch schlägt das vor)", tags == ["Comfee"] and h == "",
          (tags, h))
finally:
    RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs

print("2) Wirkung auf Tags")
ft.TAG_SPRACHE = "de"
r = ft.bereinige_ki_tags(["krone", "spar", "xbox", "zwilling"], {})
check("Deutsch: „Krone“, „Zwilling“ normal, „SPAR“, „Xbox“", r == ["Krone", "SPAR", "Xbox", "Zwilling"], r)
ft.TAG_SPRACHE = "en"
r = ft.bereinige_ki_tags(["roller", "ikea", "playmobil", "krone"], {})
check("Englisch: „Roller“ normal, „IKEA“, „PLAYMOBIL“, „KRONE“ (Landmaschinen)", r == ["Roller", "IKEA", "PLAYMOBIL", "KRONE"], r)

print("3) Bibliotheksdateien")
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
os.makedirs(os.path.join(bib, "en"))
open(os.path.join(bib, "en", "Brands.txt"), "w", encoding="utf-8").write(
    "# Bibliothek-Stand: 24\nikea = IKEA\napple = Apple\nmeinemarke = MeineMarke\n")
syn, _, _ = ft.lade_bibliotheken(bib)
txt = open(os.path.join(bib, "en", "Brands.txt"), encoding="utf-8").read()
check("Bestehende Datei (Stand 24): fehlende Marken ergänzt, eigene Einträge bleiben", "xbox = Xbox" in txt
      and "meinemarke = MeineMarke" in txt and "apple = Apple" in txt and txt.count("ikea = IKEA") == 1
      and syn.get("xbox") == "Xbox", txt[:200])
ft.TAG_SPRACHE = "es"
syn, _, _ = ft.lade_bibliotheken(bib)
check("Neue „Marcas.txt“ mit den spanischen Marken", syn.get("harina pan") == "Harina P.A.N."
      and "harina pan = Harina P.A.N." in open(os.path.join(bib, "es", "Marcas.txt"), encoding="utf-8").read())
ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
