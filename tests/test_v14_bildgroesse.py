# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft mit ECHTEM Pillow, wie groß die Kopie für die KI ist (MAX_BILDSEITE) - und dass das Foto unverändert bleibt.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, base64, tempfile, importlib.util, contextlib, hashlib

try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow ist nicht installiert (python -m pip install pillow)")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:            # nur fehlende Pakete durch Attrappen ersetzen
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def ki_groesse(pfad):
    daten = base64.b64decode(ft.bild_zu_base64(pfad))
    return Image.open(io.BytesIO(daten)).size

tmp = tempfile.mkdtemp()
foto = os.path.join(tmp, "gross.jpg")
Image.new("RGB", (3000, 2000), (40, 120, 200)).save(foto, "JPEG", quality=95)
vorher = hashlib.sha256(open(foto, "rb").read()).hexdigest()

print("1) Kopie für die KI")
ft.MAX_BILDSEITE = 1536
check("MAX_BILDSEITE = 1536 -> 1536 x 1024", ki_groesse(foto) == (1536, 1024), ki_groesse(foto))
ft.MAX_BILDSEITE = 2048
check("MAX_BILDSEITE = 2048 -> 2048 x 1365", ki_groesse(foto) == (2048, 1365), ki_groesse(foto))
ft.MAX_BILDSEITE = 0
check("MAX_BILDSEITE = 0 -> Originalgröße 3000 x 2000", ki_groesse(foto) == (3000, 2000), ki_groesse(foto))
ft.MAX_BILDSEITE = 5000
check("Kleinere Bilder werden nie vergrößert", ki_groesse(foto) == (3000, 2000))

print("2) Das Foto auf der Platte")
check("Foto Byte für Byte unverändert", hashlib.sha256(open(foto, "rb").read()).hexdigest() == vorher)

print("3) Hinweis beim Start bei MAX_BILDSEITE = 0")
NS = types.SimpleNamespace
ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = True   # Vergleich: nichts wird geschrieben
ft.SPERR_DATEI = os.path.join(tmp, "t.lock"); ft.GPS_ZU_ORT_AUFLOESEN = False
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): {"SourceFile": foto}}
ft.waehle_modell = lambda: "m"
ft.analysiere_bild = lambda *a: ("x", ["Blau", "Fläche", "Test"])
for wert, erwartet in ((0, True), (1536, False)):
    ft.MAX_BILDSEITE = wert
    out = io.StringIO()
    with contextlib.redirect_stdout(out): ft.main()
    check(f"MAX_BILDSEITE = {wert}: Hinweis {'erscheint' if erwartet else 'erscheint nicht'}",
          ("MAX_BILDSEITE = 0" in out.getvalue()) == erwartet)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
