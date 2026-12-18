# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft "Von Fotiqueta geschriebene Beschreibungen ersetzen" (KI_BESCHREIBUNG_ERSETZEN) mit ECHTEM ExifTool:
# eigene Beschreibungen bleiben immer, eigene Beschreibungen von Fotiqueta werden nur bei eingeschaltetem
# Schalter ersetzt, in digiKam geänderte gelten als eigene, alte Läufe werden über die CSV-Berichte erkannt.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, time, shutil, tempfile, subprocess, contextlib, importlib.util

try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow ist nicht installiert"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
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
ft.PROBLEMBILDER_UEBERSPRINGEN = False   # Testbilder sind einfarbig - Bildprüfung testet test_v26_bildpruefung.py
ft.GLEICHES_MODELL_UEBERSPRINGEN = False   # diese Tests taggen absichtlich mehrfach mit demselben Test-Modell

et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool")
if not et:
    print("ÜBERSPRUNGEN: ExifTool nicht gefunden"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
ft.EXIFTOOL = et

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def beschr(p):
    r = subprocess.run([et, "-j", "-charset", "utf8", "-XMP:Description", "-IPTC:Caption-Abstract", p],
                       capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout)[0]
    return d.get("Description"), d.get("Caption-Abstract")

def setze_beschr(p, text):
    subprocess.run([et, "-overwrite_original", "-charset", "iptc=UTF8", "-codedcharacterset=utf8",
                    f"-XMP:Description={text}", f"-IPTC:Caption-Abstract={text}", p], capture_output=True)

basis = tempfile.mkdtemp(prefix="FT_Beschr_")
bilder = os.path.join(basis, "Bilder"); os.makedirs(bilder)
eigen, ki, leer, digi = (os.path.join(bilder, n) for n in ("eigen.jpg", "ki.jpg", "leer.jpg", "digikam.jpg"))
for i, p in enumerate((eigen, ki, leer, digi)):
    Image.new("RGB", (64, 48), (40 * i, 90, 120)).save(p, "JPEG")
setze_beschr(eigen, "Meine eigene Beschreibung.")
ft.BILD_ORDNER = bilder; ft.SICHERUNG_ERSTELLEN = False; ft.SICHERUNG_ORDNER = ""
ft.GPS_ZU_ORT_AUFLOESEN = False; ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False; ft.PROBELAUF_ANZAHL = 0
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.SPERR_DATEI = os.path.join(basis, "t.lock"); ft.waehle_modell = lambda: "modell"; ft.CSV_EXPORTIEREN = True

def lauf(text, ersetzen):
    ft.KI_BESCHREIBUNG_ERSETZEN = ersetzen
    ft.analysiere_bild = lambda *a: (text, ["Igel", "Laub", "Garten"])
    time.sleep(1.1)
    with contextlib.redirect_stdout(io.StringIO()) as o:
        ft.main()
    return o.getvalue()

print("1) Erster Lauf (altes Modell)")
lauf("Alte Beschreibung.", False)
check("Eigene Beschreibung bleibt", beschr(eigen)[0] == "Meine eigene Beschreibung.")
check("Leeres Bild bekommt Beschreibung", beschr(ki)[0] == "Alte Beschreibung.")
prot = ft.lade_ki_protokoll(os.path.join(bilder, ft.KI_PROTOKOLL_DATEI))
check("Protokoll merkt sich die geschriebene Beschreibung", prot["ki.jpg"].get("beschreibungen") == ["Alte Beschreibung."],
      prot["ki.jpg"])
check("Eigene Beschreibung wird nicht als KI-Beschreibung gemerkt", not prot["eigen.jpg"].get("beschreibungen"),
      prot["eigen.jpg"])
setze_beschr(digi, "In digiKam selbst bearbeitet.")

print("2) Besseres Modell, Schalter AUS")
lauf("Neue, bessere Beschreibung.", False)
check("Nichts ersetzt (Standard)", beschr(ki)[0] == "Alte Beschreibung.")

print("3) Besseres Modell, Schalter AN")
lauf("Neue, bessere Beschreibung.", True)
check("KI-Beschreibung ersetzt (XMP)", beschr(ki)[0] == "Neue, bessere Beschreibung.", beschr(ki))
check("KI-Beschreibung ersetzt (IPTC)", beschr(ki)[1] == "Neue, bessere Beschreibung.", beschr(ki))
check("Eigene Beschreibung bleibt", beschr(eigen)[0] == "Meine eigene Beschreibung.")
check("In digiKam geänderte Beschreibung bleibt", beschr(digi)[0] == "In digiKam selbst bearbeitet.", beschr(digi))
prot = ft.lade_ki_protokoll(os.path.join(bilder, ft.KI_PROTOKOLL_DATEI))
check("Protokoll kennt jetzt die neue Fassung", prot["ki.jpg"].get("beschreibungen") == ["Neue, bessere Beschreibung."])
check("digiKam-Bild gilt nicht mehr als KI-Beschreibung", not prot["digikam.jpg"].get("beschreibungen"), prot["digikam.jpg"])
berichte = sorted(f for f in os.listdir(bilder) if f.startswith("_Tagging_Auswertung_")
                  and f.endswith(".csv"))                # Schritt 328: daneben die Lauf-Übersicht (.html)
zeilen = {z["Dateiname"]: z for z in csv.DictReader(open(os.path.join(bilder, berichte[-1]), encoding="utf-8-sig"),
                                                       delimiter=";")}
check("CSV: Hinweis 'KI-Beschreibung ersetzt'", "KI-Beschreibung ersetzt" in zeilen["ki.jpg"]["Hinweis"], zeilen["ki.jpg"]["Hinweis"])
check("CSV: Neu_Beschreibung", zeilen["ki.jpg"]["Neu_Beschreibung"] == "Neue, bessere Beschreibung.")

print("4) Gleicher Text noch einmal: keine Änderung")
vorher = open(ki, "rb").read()
lauf("Neue, bessere Beschreibung.", True)
check("Bild Byte für Byte gleich (Unverändert)", open(ki, "rb").read() == vorher)

print("5) Alte Läufe ohne Protokoll-Eintrag: Erkennung über CSV-Bericht")
os.remove(os.path.join(bilder, ft.KI_PROTOKOLL_DATEI))
lauf("Dritte Fassung.", True)
check("Über CSV erkannt und ersetzt", beschr(ki)[0] == "Dritte Fassung.", beschr(ki))
check("Eigene weiterhin unangetastet", beschr(eigen)[0] == "Meine eigene Beschreibung.")

shutil.rmtree(basis, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
