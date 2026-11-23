# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Schritt 49: Problembild-Erkennung (ft_bildpruefung) - fast schwarz/weiß/einfarbig, möglicherweise unscharf,
# Einbau in die Verarbeitung (ohne KI überspringen, Hinweis), kein Abbruch nach KI-Fehlern, Liste am Laufende.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, csv, glob, random, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    m = types.ModuleType(name)
    for a in attrs:
        setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
    sys.modules[name] = m
try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); sys.exit(0)
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)
NS = types.SimpleNamespace

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
random.seed(7)
def bild(name, img):
    p = os.path.join(tmp, name); img.save(p, "JPEG", quality=92); return p

def muster(w=1200, h=900, hintergrund=(235, 230, 220)):
    """Scharfes Motiv: viele kleine Rechtecke und Linien (Kanten überall)."""
    img = Image.new("RGB", (w, h), hintergrund); d = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = random.randrange(w), random.randrange(h)
        d.rectangle((x, y, x + random.randrange(4, 30), y + random.randrange(4, 30)),
                    fill=tuple(random.randrange(256) for _ in range(3)))
    return img

def rauschen(img, staerke):
    px = img.load()
    for _ in range(img.size[0] * img.size[1] // 20):
        x, y = random.randrange(img.size[0]), random.randrange(img.size[1])
        r, g, b = px[x, y]; v = random.randint(-staerke, staerke)
        px[x, y] = (max(0, min(255, r + v)), max(0, min(255, g + v)), max(0, min(255, b + v)))
    return img

print("1) Messung an erzeugten Bildern")
schwarz = bild("schwarz.jpg", rauschen(Image.new("RGB", (1200, 900), (6, 6, 8)), 6))
weiss = bild("weiss.jpg", rauschen(Image.new("RGB", (1200, 900), (250, 250, 248)), 4))
grau = bild("grau.jpg", Image.new("RGB", (1200, 900), (128, 120, 110)))
nacht = Image.new("RGB", (1200, 900), (4, 4, 6)); d = ImageDraw.Draw(nacht)
for _ in range(60):
    x, y = random.randrange(1200), random.randrange(900); d.ellipse((x, y, x + 14, y + 14), fill=(255, 230, 160))
nacht = bild("nacht.jpg", nacht)
scharf = bild("scharf.jpg", muster())
unscharf = bild("unscharf.jpg", muster().filter(ImageFilter.GaussianBlur(2)))           # Schärfe um 65
voellig = bild("voellig_unscharf.jpg", muster().filter(ImageFilter.GaussianBlur(8)))    # Schärfe unter 20
wand = Image.new("RGB", (1600, 1200), (232, 226, 210))
wand.paste(muster(380, 300, (232, 226, 210)), (300, 250)); wand.paste(muster(380, 300, (232, 226, 210)), (900, 650))
wand = bild("motiv_vor_wand.jpg", wand)
klein = bild("klein.jpg", muster(20, 16))
kaputt = os.path.join(tmp, "kaputt.jpg"); open(kaputt, "wb").write(b"\xff\xd8kein Bild")

p = {n: ft.pruefe_bild(f) for n, f in [("schwarz", schwarz), ("weiss", weiss), ("grau", grau), ("nacht", nacht),
                                        ("scharf", scharf), ("unscharf", unscharf), ("wand", wand), ("klein", klein),
                                        ("voellig", voellig)]}
check("Fast schwarz -> 'dunkel'", p["schwarz"]["art"] == "dunkel", p["schwarz"])
check("Fast weiß -> 'hell'", p["weiss"]["art"] == "hell", p["weiss"])
check("Einfarbig grau -> 'einfarbig'", p["grau"]["art"] == "einfarbig", p["grau"])
check("Nachtaufnahme mit Lichtern ist kein Problembild", p["nacht"]["art"] is None, p["nacht"])
check("Scharfes Motiv: kein Problem, nicht unscharf", p["scharf"]["art"] is None and not p["scharf"]["unscharf"], p["scharf"])
check("Leicht weichgezeichnet -> möglicherweise unscharf (kein Problembild)", p["unscharf"]["unscharf"]
      and p["unscharf"]["art"] is None, p["unscharf"])
check("Stark weichgezeichnet -> 'völlig unscharf' (Problembild)", p["voellig"]["art"] == "voellig_unscharf"
      and not p["voellig"]["unscharf"], p["voellig"])
alt_v = ft.VOELLIG_UNSCHARF_GRENZE; ft.VOELLIG_UNSCHARF_GRENZE = 0
check("Grenze 'völlig unscharf' 0 = aus (dann nur Hinweis)", ft.pruefe_bild(voellig)["art"] is None
      and ft.pruefe_bild(voellig)["unscharf"])
ft.VOELLIG_UNSCHARF_GRENZE = alt_v
check("Scharfes Motiv vor glatter Wand gilt NICHT als unscharf", not p["wand"]["unscharf"], p["wand"])
check("Schärfe: scharf deutlich über unscharf", p["scharf"]["schaerfe"] > 5 * p["unscharf"]["schaerfe"],
      (p["scharf"]["schaerfe"], p["unscharf"]["schaerfe"]))
check("Winziges Bild: kein Absturz", p["klein"] is not None)
check("Nicht lesbare Datei -> kein Urteil (None)", ft.pruefe_bild(kaputt) is None)
check("Fehlende Datei -> kein Urteil (None)", ft.pruefe_bild(os.path.join(tmp, "gibtsnicht.jpg")) is None)
check("Problembild ist nie zusätzlich 'unscharf'", not p["schwarz"]["unscharf"] and not p["grau"]["unscharf"])
alt = ft.UNSCHAERFE_GRENZE; ft.UNSCHAERFE_GRENZE = 0
check("Grenze 0 = Unschärfe-Prüfung aus", not ft.pruefe_bild(unscharf)["unscharf"])
ft.UNSCHAERFE_GRENZE = 100000
check("Grenze einstellbar (sehr hoch -> auch scharfes Bild gemeldet)", ft.pruefe_bild(scharf)["unscharf"])
ft.UNSCHAERFE_GRENZE = alt
check("Standardwerte", (ft.PROBLEMBILDER_UEBERSPRINGEN, ft.UNSCHAERFE_HINWEIS, ft.UNSCHAERFE_GRENZE,
                        ft.VOELLIG_UNSCHARF_GRENZE) == (True, True, 180, 20))

print("2) Einbau in die Verarbeitung")
ft.BILD_ORDNER = tmp; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.SICHERUNG_ERSTELLEN = False; ft.KI_MIN_TAGS = 3
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False; ft.GLEICHES_MODELL_UEBERSPRINGEN = False
ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = True        # Vergleichsmodus: nichts wird geschrieben
aufrufe = []
ft.analysiere_bild = lambda pfad, *a: aufrufe.append(os.path.basename(pfad)) or ("Beschreibung.", ["Eins", "Zwei", "Drei"])
kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, "p.json"), "alt_csv": {}}
def verarbeite(pfad):
    with contextlib.redirect_stdout(io.StringIO()):
        return ft.verarbeite_bild(pfad, {"SourceFile": pfad}, "m", "p", kx, 1, 1)
z = verarbeite(schwarz)
check("Schwarzes Bild: 'Übersprungen (zu dunkel)'", z["Status"] == "Übersprungen (zu dunkel)", z["Status"])
check("Schwarzes Bild: KI wird nicht gefragt", "schwarz.jpg" not in aufrufe, aufrufe)
check("Messwerte im Hinweis", "Helligkeit" in z["Hinweis"] and "Streuung" in z["Hinweis"], z["Hinweis"])
z = verarbeite(weiss)
check("Weißes Bild: 'Übersprungen (zu hell)'", z["Status"] == "Übersprungen (zu hell)", z["Status"])
z = verarbeite(voellig)
check("Völlig unscharfes Bild: 'Übersprungen (völlig unscharf)', ohne KI",
      z["Status"] == "Übersprungen (völlig unscharf)" and "voellig_unscharf.jpg" not in aufrufe, z["Status"])
z = verarbeite(unscharf)
check("Unscharfes Bild wird trotzdem getaggt", z["Status"] == "Vergleich" and "unscharf.jpg" in aufrufe, z["Status"])
check("... mit Hinweis 'möglicherweise unscharf' und Wert", "möglicherweise unscharf (Schärfe" in z["Hinweis"], z["Hinweis"])
z = verarbeite(scharf)
check("Scharfes Bild: kein Hinweis", "unscharf" not in z["Hinweis"], z["Hinweis"])
ft.LETZTES_ANTWORT_MODELL = None
ft.analysiere_bild = lambda pfad, *a: (setattr(ft, "LETZTES_ANTWORT_MODELL", "anderes") or aufrufe.append(1)
                                       or ("B.", ["Eins", "Zwei", "Drei"]))
z = verarbeite(unscharf)
check("Hinweis 'unscharf' bleibt neben 'Geantwortet hat ...' erhalten", "möglicherweise unscharf" in z["Hinweis"]
      and "Geantwortet hat anderes" in z["Hinweis"], z["Hinweis"])
ft.analysiere_bild = lambda pfad, *a: aufrufe.append(os.path.basename(pfad)) or ("Beschreibung.", ["Eins", "Zwei", "Drei"])
ft.PROBLEMBILDER_UEBERSPRINGEN = False; ft.UNSCHAERFE_HINWEIS = False; aufrufe.clear()
z = verarbeite(schwarz)
check("Ausgeschaltet: schwarzes Bild geht an die KI", "schwarz.jpg" in aufrufe and z["Status"] == "Vergleich", z["Status"])
z = verarbeite(unscharf)
check("Ausgeschaltet: kein Unschärfe-Hinweis", "unscharf" not in z["Hinweis"], z["Hinweis"])
ft.PROBLEMBILDER_UEBERSPRINGEN = True; ft.UNSCHAERFE_HINWEIS = True
z = verarbeite(kaputt)
check("Nicht prüfbare Datei: normaler Weg zur KI", "kaputt.jpg" in aufrufe, aufrufe)

print("3) Ganzer Lauf: 6 schwarze Bilder in Folge - kein Abbruch, Liste am Laufende")
lauf_ordner = tempfile.mkdtemp(); bilder = {}
for i in range(6):
    q = os.path.join(lauf_ordner, f"tasche_{i}.jpg"); Image.open(schwarz).save(q)
    bilder[os.path.normpath(q)] = {"SourceFile": q}
q = os.path.join(lauf_ordner, "unterordner"); os.makedirs(q); q = os.path.join(q, "wackel.jpg"); Image.open(unscharf).save(q)
bilder[os.path.normpath(q)] = {"SourceFile": q}
q = os.path.join(lauf_ordner, "gut.jpg"); Image.open(scharf).save(q); bilder[os.path.normpath(q)] = {"SourceFile": q}
ft.BILD_ORDNER = lauf_ordner; ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = ""; ft.PROBELAUF_ANZAHL = 0
ft.KI_MAX_FEHLER_FOLGE = 5; ft.SPERR_DATEI = os.path.join(tempfile.mkdtemp(), "t.lock")
ft.lese_alle_metadaten = lambda o: bilder
ft.waehle_modell = lambda: "modell-a"
ft.run_exiftool = lambda args, **k: NS(stdout="[]" if "-j" in args else "    1 image files updated", stderr="")
aufrufe.clear()
out = io.StringIO()
with contextlib.redirect_stdout(out):
    ft.main()
out = out.getvalue()
check("Kein Abbruch nach KI-Fehlern", "KI-Fehler in Folge" not in out, out[-300:])
check("Die beiden echten Bilder gingen an die KI", sorted(aufrufe) == ["gut.jpg", "wackel.jpg"], aufrufe)
d = sorted(glob.glob(os.path.join(lauf_ordner, "_Tagging_Auswertung_*.csv")))
st = [r["Status"] for r in csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";")] if d else []
check("CSV: 6x 'Übersprungen (zu dunkel)'", st.count("Übersprungen (zu dunkel)") == 6, st)
check("Liste 'Bitte ansehen (7)' am Laufende", "Bitte ansehen (7):" in out, out[-600:])
check("... mit Unterordner und Grund", "unterordner\\wackel.jpg  -  möglicherweise unscharf" in out, out[-600:])
check("... schwarze Bilder mit Grund", "tasche_0.jpg  -  Übersprungen (zu dunkel)" in out)
check("... gutes Bild nicht in der Liste", "gut.jpg  -" not in out)

print("4) Liste: welche Zeilen hinein gehören")
zeilen = [{"Status": "Fehler KI: keine brauchbaren Tags", "Ordner": ".", "Dateiname": "a.jpg"},
          {"Status": "Fehler Bild: kaputt", "Ordner": "x", "Dateiname": "b.jpg"},
          {"Status": "Übersprungen (zu wenige KI-Tags: 2, mindestens 3)", "Ordner": ".", "Dateiname": "c.jpg"},
          {"Status": "Übersprungen (einfarbig)", "Ordner": ".", "Dateiname": "d.jpg"},
          {"Status": "Übersprungen (völlig unscharf)", "Ordner": ".", "Dateiname": "d2.jpg"},
          {"Status": "Aktualisiert", "Ordner": ".", "Dateiname": "e.jpg", "Hinweis": "möglicherweise unscharf (Schärfe 90, Grenze 180)"},
          {"Status": "Aktualisiert", "Ordner": ".", "Dateiname": "f.jpg", "Hinweis": "KI-Beschreibung ersetzt"},
          {"Status": "Übersprungen (schon mit diesem Modell getaggt)", "Ordner": ".", "Dateiname": "g.jpg"},
          {"Status": "Unverändert", "Ordner": ".", "Dateiname": "h.jpg"},
          {"Status": "Fehler Schreiben: " + "x" * 200, "Ordner": ".", "Dateiname": "i.jpg"}]
liste = ft.liste_zum_ansehen(zeilen)
check("Fehler, zu wenige Tags, Problembild, unscharf: drin", [l.split("  -  ")[0] for l in liste] ==
      ["a.jpg", "x\\b.jpg", "c.jpg", "d.jpg", "d2.jpg", "e.jpg", "i.jpg"], liste)
check("Lange Fehlertexte gekürzt", len(liste[-1]) < 120, liste[-1])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
