# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 139: kleine Fehlerbehebungen - 200-MP-Fotos (Pillow-Grenze, verkleinertes Dekodieren), GPS 0, 0 als
# Platzhalter und „kein Ort gefunden“ statt „keine Antwort“, Ergebniszeilen mit „Fehler: 0“ nicht rot, Einzahl/
# Mehrzahl desselben Worts nicht doppelt im Foto.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, base64, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_ki, ft_ort, ft_tags

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Sehr große Fotos (200 MP)")
check("Pillow-Grenze angehoben (> 200 MP)", (Image.MAX_IMAGE_PIXELS or 0) >= 300_000_000, Image.MAX_IMAGE_PIXELS)
d = tempfile.mkdtemp()
gross = os.path.join(d, "gross.jpg")
Image.new("RGB", (3000, 2000), (120, 90, 60)).save(gross, quality=60)
alt_grenze, alt_seite = Image.MAX_IMAGE_PIXELS, ft.MAX_BILDSEITE
try:
    Image.MAX_IMAGE_PIXELS = 2_000_000          # simuliert: Foto liegt weit über einer (alten) Grenze
    try:
        Image.open(gross).load()
        check("Testaufbau: alte Grenze würde abbrechen", False, "kein Fehler")
    except Image.DecompressionBombError:
        check("Testaufbau: alte Grenze würde abbrechen", True)
    Image.MAX_IMAGE_PIXELS = alt_grenze
    ft.MAX_BILDSEITE = 512
    daten = base64.b64decode(ft_ki.bild_zu_base64(gross))
    with Image.open(io.BytesIO(daten)) as b:
        check("KI-Kopie verkleinert (draft + thumbnail) auf 512 px", max(b.size) == 512, b.size)
finally:
    Image.MAX_IMAGE_PIXELS, ft.MAX_BILDSEITE = alt_grenze, alt_seite

print("2) GPS 0, 0 und „kein Ort gefunden“")
check("0, 0 ist Platzhalter", ft_ort.ist_gps_platzhalter(0, 0) and ft_ort.ist_gps_platzhalter("0.0", "-0.0"))
check("Echte Koordinaten sind kein Platzhalter", not ft_ort.ist_gps_platzhalter(48.3, 13.4)
      and not ft_ort.ist_gps_platzhalter(0.0, 13.4) and not ft_ort.ist_gps_platzhalter(None, None))


class _Geo:
    def __init__(self, antwort=None, fehler=None):
        self.antwort, self.fehler, self.anfragen = antwort, fehler, 0

    def reverse(self, *a, **k):
        self.anfragen += 1
        if self.fehler:
            raise self.fehler
        return self.antwort


alt_geo, alt_sleep = ft_ort.geolocator, ft_ort.time.sleep
ft_ort.time.sleep = lambda s: None
try:
    ft_ort.geo_cache.clear(); ft_ort.geo_abgeschaltet = False; ft_ort.geo_fehler_folge = 0
    ft_ort.geolocator = _Geo(antwort=None)
    check("Antwort ohne Ort -> None", ft_ort.ermittle_ortsdaten(10.5, -30.5) is None)
    check("… Ursache „kein Ort“", ft_ort.letzte_ursache == "kein Ort", ft_ort.letzte_ursache)
    ft_ort.ermittle_ortsdaten(10.5, -30.5)
    check("Aus dem Zwischenspeicher: weiter „kein Ort“", ft_ort.letzte_ursache == "kein Ort", ft_ort.letzte_ursache)
    ft_ort.geolocator = _Geo(fehler=RuntimeError("Zeitüberschreitung"))
    alt_out = sys.stdout; sys.stdout = io.StringIO()
    try:
        ft_ort.ermittle_ortsdaten(11.5, -31.5)
    finally:
        sys.stdout = alt_out
    check("Dienst antwortet nicht -> Ursache „keine Antwort“", ft_ort.letzte_ursache == "keine Antwort",
          ft_ort.letzte_ursache)
    check("Anzeige: kein Ort gefunden", "kennt hier keinen Ort" in ft_ort.ort_zusatz_anzeige("kein Ort gefunden", None))
    check("Anzeige: keine Antwort bleibt", "keine Antwort" in ft_ort.ort_zusatz_anzeige("ohne Ergebnis", None))
finally:
    ft_ort.geolocator, ft_ort.time.sleep = alt_geo, alt_sleep
    ft_ort.geo_cache.clear(); ft_ort.geo_abgeschaltet = False; ft_ort.geo_fehler_folge = 0

print("3) Einzahl/Mehrzahl nicht doppelt im selben Foto")
paare = [("Fels", "Felsen"), ("Pflanze", "Pflanzen"), ("Palme", "Palmen"), ("Berg", "Berge"), ("Blume", "Blumen"),
         ("Zelt", "Zelte"), ("Baum", "Bäume"), ("Nadelbaum", "Nadelbäume"), ("Haus", "Häuser")]
for a, b in paare:
    check(f"{a} / {b} ist ein Paar", ft_tags.ist_formen_paar(a, b) and ft_tags.ist_formen_paar(b, a))
for a, b in [("Fisch", "fischen"), ("Berg", "Burg"), ("Wald", "Waldweg"), ("Baum fällen", "Bäume"), ("Hof", "Hof")]:
    check(f"{a} / {b} ist KEIN Paar", not ft_tags.ist_formen_paar(a, b))
alt = ft.BESTAND_ANGLEICHEN
try:
    ft.BESTAND_ANGLEICHEN = True
    behalten, weg = ft_tags.entferne_formen_dubletten(["Fels", "Wald", "Pflanze", "Pflanzen", "Hund"], ["Felsen"])
    check("Eigener Tag gewinnt, unter KI-Tags der erste", behalten == ["Wald", "Pflanze", "Hund"]
          and weg == ["Fels", "Pflanzen"], (behalten, weg))
    ft.BESTAND_ANGLEICHEN = False
    behalten, weg = ft_tags.entferne_formen_dubletten(["Fels"], ["Felsen"])
    check("Häkchen „Einzahl/Mehrzahl angleichen“ aus: nichts weglassen", behalten == ["Fels"] and not weg)
finally:
    ft.BESTAND_ANGLEICHEN = alt

print("4) Ergebniszeilen: „Fehler: 0“ ist kein Fehler")
try:
    import tkinter  # noqa: F401
    import Fotiqueta as gui
except Exception as e:
    gui = None
    print(f"  (Oberfläche nicht ladbar: {e} - Teil übersprungen)")
if gui:
    check("Ohne Fehler: Einzahl, „ohne Fehler“", gui.schreib_ergebnis("Namen", 1, 0) ==
          "Ergebnis: Namen in 1 Foto geschrieben – ohne Fehler.", gui.schreib_ergebnis("Namen", 1, 0))
    check("Mehrzahl und Tausenderpunkt", gui.schreib_ergebnis("Änderungen", 1234, 2) ==
          "Ergebnis: Änderungen in 1.234 Fotos geschrieben, Fehler: 2", gui.schreib_ergebnis("Änderungen", 1234, 2))
    # Schritt 211: Farbe der Ergebniszeilen aus der Kennung (Anzahl Fehler), nicht aus dem Text
    E0, E2 = {"art": "ergebnis", "fehler": 0}, {"art": "ergebnis", "fehler": 2}
    check("„ohne Fehler“ grün", gui.farbe_fuer(gui.schreib_ergebnis("Namen", 2, 0), E0) == "ok")
    check("„Fehler: 0“ grün (auch mit dem Wort „Fehler“ im Text)",
          gui.farbe_fuer("Ergebnis: Namen geschrieben in 2 Fotos, Fehler: 0", E0) == "ok")
    check("„Fehler: 2“ rot", gui.farbe_fuer(gui.schreib_ergebnis("Namen", 2, 2), E2) == "fehler")
    check("Lauf-Ergebnis „Fehler KI: 1.001“ rot", gui.farbe_fuer("Ergebnis: Aktualisiert: 5, Fehler KI: 1.001",
                                                              {"art": "ergebnis", "fehler": 1001}) == "fehler")
    check("Lauf-Ergebnis ohne Fehler grün", gui.farbe_fuer("Ergebnis: Aktualisiert: 5, Übersprungen: 2", E0) == "ok")
    check("Stufe aus der Kennung gilt vor dem Text", gui.farbe_fuer("[3/9] [Fehler KI] a.jpg", {"stufe": "info"}) == "info"
          and gui.farbe_fuer("irgendwas", {"art": "bild", "stufe": "warnung"}) == "warnung")
    # Schritt 228 (Ende Phase 2): ohne Kennung kein Erkennen deutscher Wörter mehr - Fehlerzeilen tragen stufe="fehler";
    # rot ohne Kennung bleiben nur Python-Fehlermeldungen
    check("Fehlerzeilen mit Kennung rot, ohne Kennung kein Wort-Rückfall, Python-Fehler rot",
          gui.farbe_fuer("[3/9] [Fehler KI] a.jpg", {"art": "bild", "stufe": "fehler"}) == "fehler"
          and gui.farbe_fuer("[3/9] [Fehler KI] a.jpg") is None
          and gui.farbe_fuer("Traceback (most recent call last):") == "fehler"
          and gui.farbe_fuer("ValueError: kaputt") == "fehler")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
