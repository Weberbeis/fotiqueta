# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 238 (Mehrsprachigkeit Phase 4): Ortsnamen von OpenStreetMap und Rechtschreibprüfung in der Sprache der Tags.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, importlib.util
from types import SimpleNamespace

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
ORT = sys.modules["ft_ort"]
RS = sys.modules["ft_rechtschreibung"]
SP = sys.modules["ft_sprache"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) OpenStreetMap: Ortsnamen in der Sprache der Tags")
NAMEN = {"de": ("Wien", "Österreich"), "en": ("Vienna", "Austria"), "es": ("Viena", "Austria")}
anfragen = []


def reverse(koord, language=None, exactly_one=True):
    anfragen.append(language)
    ort, land = NAMEN[language]
    return SimpleNamespace(raw={"address": {"city": ort, "state": ort, "country": land}})


alt_geo, alt_sleep = ORT.geolocator, ORT.time.sleep
ORT.geolocator = SimpleNamespace(reverse=reverse)
ORT.time.sleep = lambda s: None
try:
    ORT.geo_cache.clear(); ORT.geo_abgeschaltet = False; ORT.geo_fehler_folge = 0
    erg = {}
    for k in ("de", "en", "es"):
        ft.TAG_SPRACHE = k
        erg[k] = ORT.ermittle_ortsdaten(48.2082, 16.3738)
    check("Anfrage je Tag-Sprache (de, en, es)", anfragen == ["de", "en", "es"], anfragen)
    check("Ortsnamen in der Sprache: Wien / Vienna / Viena", [erg[k]["ort"] for k in ("de", "en", "es")]
          == ["Wien", "Vienna", "Viena"] and erg["es"]["land"] == "Austria", erg)
    ft.TAG_SPRACHE = "en"
    check("Zwischenspeicher je Sprache (gleicher Ort, gleiche Sprache: keine neue Anfrage)",
          ORT.ermittle_ortsdaten(48.2082, 16.3738)["ort"] == "Vienna" and len(anfragen) == 3, anfragen)
    ft.TAG_SPRACHE = "xx"
    check("Unbekannte Tag-Sprache: Deutsch", ORT.osm_sprache() == "de")
finally:
    ORT.geolocator, ORT.time.sleep = alt_geo, alt_sleep
    ORT.geo_cache.clear()
    ft.TAG_SPRACHE = "de"

print("2) Rechtschreibung: Wörterbuch der Tag-Sprache")
check("Wörterbücher je Sprache (erstes installiertes gilt)", RS.woerterbuecher("de")[0] == "de-DE"
      and RS.woerterbuecher("en")[0] == "en-US" and RS.woerterbuecher("es")[0] == "es-ES"
      and "es-MX" in RS.woerterbuecher("es"))
check("Kein festes „de-DE“ mehr in den Einstellungen", not hasattr(sys.modules["ft_einstellungen"], "RECHTSCHREIBUNG_SPRACHE"))
for k in ("de", "en", "es"):
    t = SP.eintrag("rechtschreibung", "nicht_installiert", sprache=k)
    check(f"{k}: Hinweis „nicht installiert“ nennt den Weg in Windows", "{sprache}" in t and "›" in t, t)

meldungen = []
alt_zeile = sys.modules["ft_ausgabe"].zeile
sys.modules["ft_ausgabe"].zeile = lambda text, **k: meldungen.append(text)
try:
    RS.VERFUEGBAR.clear(); RS._cache.clear()
    ft.RECHTSCHREIBPRUEFUNG = True; ft.UNBEKANNTE_TAGS_WEGLASSEN = False
    ergebnis = {}
    for k in ("de", "en", "es"):
        ft.TAG_SPRACHE = k
        ergebnis[k] = (RS.woerterbuch(), RS.ist_richtig({"de": "Hund", "en": "dog", "es": "perro"}[k]))
        RS.ist_richtig("zzzqqq")                                         # zweiter Aufruf: kein zweiter Hinweis
    for k in ("de", "en", "es"):
        code, richtig = ergebnis[k]
        if code:
            check(f"{k}: Wörterbuch {code} installiert - prüft in der Sprache", code in RS.woerterbuecher(k)
                  and richtig is True, ergebnis[k])
        else:
            check(f"{k}: Wörterbuch nicht installiert - keine Prüfung, kein Absturz",
                  richtig is None and RS.VERFUEGBAR[k] is False, ergebnis[k])
    fehlend = [k for k in ("de", "en", "es") if not ergebnis[k][0]]
    check("Hinweis genau einmal je fehlender Sprache", len(meldungen) == len(fehlend)
          and all(any(RS.woerterbuecher(k)[0] in m for m in meldungen) for k in fehlend), meldungen)
    check("Zwischenspeicher getrennt je Sprache", all(isinstance(s, tuple) and len(s) == 2 for s in RS._cache))
    # fehlendes Wörterbuch: Tags bleiben, wie sie sind
    ft.TAG_SPRACHE = "es"
    RS.VERFUEGBAR["es"] = False
    check("Ohne Wörterbuch bleiben die Tags unverändert, kein Hinweis in der CSV",
          RS.pruefe_tags(["Perro", "Pescdo"], "Un perro pescado") == (["Perro", "Pescdo"], ""))
    # mit (nachgestelltem) Wörterbuch: Korrektur über die Beschreibung wie im Deutschen
    alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
    RS.ist_richtig = lambda w: w.lower() in {"perro", "pescado"}
    RS.vorschlaege = lambda w, anzahl=5: ["Pescado"] if w.lower() == "pescdo" else []
    try:
        tags, hinweis = RS.pruefe_tags(["Perro", "Pescdo"], "Un perro y un pescado grande")
        check("Spanisch: eindeutiger Tippfehler korrigiert (Pescdo -> Pescado)", tags == ["Perro", "Pescado"]
              and hinweis == "Rechtschreibung: Pescdo -> Pescado", (tags, hinweis))
    finally:
        RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs
finally:
    sys.modules["ft_ausgabe"].zeile = alt_zeile
    ft.TAG_SPRACHE = "de"
    RS.VERFUEGBAR.clear(); RS._cache.clear()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
