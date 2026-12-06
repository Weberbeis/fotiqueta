# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 261 (Lauf 05.12.2026, 143 Fotos): (1) Tageszeit nachts nicht „korrigieren“ (Wandbild mit Sonnenuntergang um
# 0 Uhr wurde „Sonnenaufgang“); (2) KI-Tag in anderer Schreibweise mit Leerzeichen/Bindestrichen neben einem vorhandenen
# Tag kommt nicht dazu; (3) Hinweis „An Bestand angeglichen“ nur für Tags, die auch bleiben.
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
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
ft_tags = sys.modules["ft_tags"]

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Tageszeit nur zwischen 4 und 22 Uhr korrigieren")
ft.TAGESZEIT_PRUEFEN = True
def tz(tags, zeit):
    return ft.pruefe_tageszeit(list(tags), {"DateTimeOriginal": zeit})
for zeit in ("2026:11:22 00:47:44", "2026:11:22 03:59:00", "2026:11:22 22:00:00", "2026:11:22 23:30:00"):
    r, h = tz(["Sonnenuntergang", "Meer", "Wandbild"], zeit)
    check(f"{zeit[11:16]}: Sonnenuntergang bleibt, kein Hinweis", r == ["Sonnenuntergang", "Meer", "Wandbild"] and h == "",
          (r, h))
    r, h = tz(["Sonnenaufgang"], zeit)
    check(f"{zeit[11:16]}: Sonnenaufgang bleibt", r == ["Sonnenaufgang"] and h == "", (r, h))
r, h = tz(["Sonnenuntergang"], "2026:11:22 04:00:00")
check("04:00: wie bisher Sonnenuntergang -> Sonnenaufgang", r == ["Sonnenaufgang"] and "4 Uhr" in h, (r, h))
r, h = tz(["Sonnenaufgang"], "2026:11:22 21:59:00")
check("21:59: wie bisher Sonnenaufgang -> Sonnenuntergang", r == ["Sonnenuntergang"], (r, h))
r, h = tz(["Sonnenaufgang"], "2026:11:22 12:00:00")
check("12:00: wie bisher entfernt", r == [], (r, h))

print("2) Schreibweisen-Dubletten")
k = ft_tags.schreib_schluessel
check("Schlüssel gleich trotz Leerzeichen/Bindestrich/Unterstrich/Groß-klein",
      k("Muster + Haus Zentrum") == k("Muster+Haus-Zentrum") == k("muster+haus_zentrum") == k("Muster+Haus–Zentrum"))
check("Andere Wörter bleiben verschieden", k("Holztisch") != k("Holz") and k("Tabaktrafik") == k("Tabak-Trafik"))
check("ohne_schreib_dubletten: vorhandene Schreibweise gewinnt",
      ft_tags.ohne_schreib_dubletten(["Muster+Haus-Zentrum", "Dokument"], ["Muster + Haus Zentrum"]) == ["Dokument"])
check("… unter neuen KI-Tags gewinnt der erste",
      ft_tags.ohne_schreib_dubletten(["Tabak-Trafik", "Karton", "Tabaktrafik"], []) == ["Tabak-Trafik", "Karton"])

kontext = {"protokoll": {}, "alt_csv": {}, "hierarchie": {}}
meta = {"SourceFile": "a.jpg", "Subject": ["Dokument", "Muster + Haus Zentrum", "Arztbesuch"]}
plan = ft.plane_tags(meta, ["Muster+Haus-Zentrum", "Dokument", "Brief"], kontext, "a.jpg")
check("plane_tags: „Muster+Haus-Zentrum“ kommt neben „Muster + Haus Zentrum“ nicht dazu",
      plan["subject"] == ["Dokument", "Muster + Haus Zentrum", "Arztbesuch", "Brief"] and plan["ki_subject"] == ["Brief"], plan)
meta2 = {"SourceFile": "b.jpg", "Subject": ["E Bike", "E-Bike"]}
plan2 = ft.plane_tags(meta2, ["Wald"], kontext, "b.jpg")
check("plane_tags: eigene Tags untereinander werden NIE zusammengelegt",
      plan2["subject"] == ["E Bike", "E-Bike", "Wald"], plan2)
meta3 = {"SourceFile": "c.jpg", "Subject": ["Wald"], "TagsList": ["Natur/Wald"]}
alt_tl = ft.DIGIKAM_TAGSLIST_ERGAENZEN
ft.DIGIKAM_TAGSLIST_ERGAENZEN = True
try:
    plan3 = ft.plane_tags(meta3, ["Tabak-Trafik", "Tabaktrafik"], kontext, "c.jpg")
finally:
    ft.DIGIKAM_TAGSLIST_ERGAENZEN = alt_tl
check("plane_tags: auch in der digiKam-TagsList nur eine Schreibweise",
      plan3["ki_subject"] == ["Tabak-Trafik"] and sum("Tabak" in p for p in plan3["tagslist"]) == 1, plan3)

print("3) Hinweis „An Bestand angeglichen“")
weg = sys.modules["ft_bibliotheken"].unerwuenscht()
check("Voraussetzung: „Person“ ist ein unerwünschter Tag", "person" in weg)
alt_bestand, alt_angl = dict(ft_tags.BESTAND), ft.BESTAND_ANGLEICHEN
try:
    ft.BESTAND_ANGLEICHEN = True
    ft_tags.BESTAND.clear()
    ft_tags.BESTAND.update({"person": "Person", "gläser": "Gläser"})
    r = ft.bereinige_ki_tags(["Personen", "Einkaufszentrum"], {})
    check("„Personen“ -> „Person“ (unerwünscht): Tag weg UND keine Angleichung gemeldet",
          r == ["Einkaufszentrum"] and not ft_tags.LETZTE_ANGLEICHUNGEN, (r, ft_tags.LETZTE_ANGLEICHUNGEN))
    r = ft.bereinige_ki_tags(["Glas", "Holz"], {})
    check("Angleichung, deren Tag bleibt, wird weiter gemeldet",
          r == ["Gläser", "Holz"] and ft_tags.LETZTE_ANGLEICHUNGEN == ["Glas -> Gläser"], (r, ft_tags.LETZTE_ANGLEICHUNGEN))
finally:
    ft_tags.BESTAND.clear(); ft_tags.BESTAND.update(alt_bestand)
    ft.BESTAND_ANGLEICHEN = alt_angl

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
