# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, json, tempfile, importlib.util

# --- Fremdbibliotheken stubben (nicht installiert / nicht nötig für die Logik) ---
for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    m = types.ModuleType(name)
    for a in attrs:
        setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
    sys.modules[name] = m
pil = types.ModuleType("PIL"); pil.Image = types.ModuleType("PIL.Image"); pil.ImageOps = types.ModuleType("PIL.ImageOps")
sys.modules.update({"PIL": pil, "PIL.Image": pil.Image, "PIL.ImageOps": pil.ImageOps})

spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft); ft.KI_MIN_TAGS = 0
ft.GLEICHES_MODELL_UEBERSPRINGEN = False   # diese Tests taggen absichtlich mehrfach mit demselben Test-Modell

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print(f"  OK   {name}")
    else: fail += 1; print(f"  FAIL {name} {info}")

class R:  # Ersatz für subprocess-Ergebnis
    def __init__(s, out="", err=""): s.stdout, s.stderr = out, err

print("1) ExifTool-Erfolgscheck")
def wirft(res):
    try: ft.pruefe_exiftool_ergebnis(res); return None
    except RuntimeError as e: return str(e)
check("1 updated = Erfolg", wirft(R("    1 image files updated\n")) is None)
check("1 unchanged = Erfolg", wirft(R("    1 image files unchanged\n")) is None)
fehler = wirft(R("    0 image files updated\n    1 files weren't updated due to errors\n", "Error: File not found - x.jpg\n"))
check("0 updated + Fehler wird erkannt (v6 hätte das durchgewunken)", fehler is not None and "File not found" in fehler, fehler)
check("0 updated ohne Fehlertext wird erkannt", wirft(R("    0 image files updated\n")) is not None)
check("leere Ausgabe wird erkannt", wirft(R("", "")) is not None)
h = wirft(R("    0 image files updated\n", "Error: '/x/a.jpg_original' already exists - /x/a.jpg\n"))
check("Hinweis bei bestehender _original-Datei", h is not None and "SICHERUNG_ORDNER" in h)
v6_alt = "image files updated" in "    0 image files updated\n    1 files weren't updated due to errors"
check("Beleg: alter Check hätte bei 0 updated 'Erfolg' gemeldet", v6_alt)

print("2) Kein Komma-Split")
check("einzelner String bleibt EIN Eintrag", ft.als_liste("Müller, Anna") == ["Müller, Anna"])
check("Liste bleibt Liste", ft.als_liste(["Hund", "Müller, Anna"]) == ["Hund", "Müller, Anna"])
check("Zahl (ExifTool -j liefert 2023 als int)", ft.als_liste(2023) == ["2023"])
check("leer/None", ft.als_liste(None) == [] and ft.als_liste("") == [])

print("3) Gesichter zählen nicht als 'getaggt'")
nur_gesicht = {"RegionName": ["Anna"], "PersonInImage": "Anna"}
digikam_person = {"RegionName": ["Anna"], "TagsList": ["People/Anna"]}
mit_sach = {"RegionName": ["Anna"], "TagsList": ["People/Anna", "Natur/Wiese"]}
check("nur RegionName -> nicht getaggt", not ft.hat_sach_tags_oder_beschreibung(nur_gesicht))
check("Person nur in TagsList (digiKam) -> nicht getaggt", not ft.hat_sach_tags_oder_beschreibung(digikam_person))
check("Person + Sach-Tag -> getaggt", ft.hat_sach_tags_oder_beschreibung(mit_sach))
check("Sach-Tags ohne Person", ft.extrahiere_vorhandene_tags(mit_sach, nur_sach_tags=True) == ["Wiese"])
check("nur Beschreibung -> getaggt", ft.hat_sach_tags_oder_beschreibung({"Description": "Ein Hund"}))
check("Anzeige-Variante enthält weiter Personen", "Anna" in ft.extrahiere_vorhandene_tags(mit_sach))

print("4) Ortsnamen ohne Synonyme")
vm = {"österreich": "Österreich"}
o = ft.ort_tags({"ort": "Rad", "bundesland": "Oberösterreich", "land": "österreich"}, vm)
check("'Rad' bleibt 'Rad' (nicht 'Fahrrad')", o[0] == "Rad", o)
check("Schreibweise an Bestand angeglichen", o[2] == "Österreich", o)
check("leere Teile werden ignoriert", ft.ort_tags({"ort": "", "bundesland": None, "land": "Italien"}, {}) == ["Italien"])
check("Kontrast: bereinige_ki_tags würde 'Rad' zerstören", ft.bereinige_ki_tags(["Rad"], {}) == ["Fahrrad"])

print("5) KI-Antwort lesen")
b, t = ft.parse_ki_antwort('Hier: {"beschreibung":"hund auf wiese","tags":["hund","Foto","Wiese"]} und {"x":1}', {})
check("mehrere JSON-Blöcke: nur der erste", b == "Hund auf wiese" and t == ["Hund", "Wiese"], (b, t))
b, t = ft.parse_ki_antwort('<think>{"a":1}</think>```json\n{"beschreibung":"a","tags":["sonnig"]}\n```', {})
check("think-Block + Markdown", t == ["Sonnenschein"], t)
try: ft.parse_ki_antwort("kein json", {}); check("Fehler bei fehlendem JSON", False)
except ValueError: check("Fehler bei fehlendem JSON", True)

print("6) Protokoll-Journal")
tmp = tempfile.mkdtemp()
pp = os.path.join(tmp, "prot.json")
ctx = {"protokoll": {}, "protokoll_pfad": pp}
ft.merke_ki_eintrag(ctx, "a.jpg", {"subject": ["X"], "tagslist": []})
ft.merke_ki_eintrag(ctx, "b.jpg", {"subject": ["Y"], "tagslist": []})
ft.merke_ki_eintrag(ctx, "a.jpg", {"subject": ["X2"], "tagslist": []})
with open(ft.journal_pfad(pp), "a", encoding="utf-8") as f: f.write('{"k": "c.jpg", "e": {"subj')  # abgebrochene Zeile
d = ft.lade_ki_protokoll(pp)
check("Replay: späterer Eintrag überschreibt", d["a.jpg"]["subject"] == ["X2"] and d["b.jpg"]["subject"] == ["Y"])
check("abgebrochene letzte Zeile wird ignoriert", "c.jpg" not in d)
ft.kompaktiere_ki_protokoll(d, pp)
check("Kompaktieren: Journal weg, JSON gültig", not os.path.exists(ft.journal_pfad(pp)) and json.load(open(pp, encoding="utf-8")) == d)

print("7) Gesamtablauf mit simuliertem ExifTool")
ft.BILD_ORDNER = tmp
ft.GPS_ZU_ORT_AUFLOESEN = False
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False
ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.SICHERUNG_ERSTELLEN = False
ft.KI_TAGS_ERSETZEN = True

def neuer_lauf(meta, ki_tags, schreib_verhalten="ok"):
    """Ein Bild durch verarbeite_bild schicken; 'meta' ist der simulierte Dateizustand."""
    ft.analysiere_bild = lambda *a, **k: ("Beschreibung", list(ki_tags))
    def fake_schreibe(pfad, beschreibung, plan, vorhandene_beschr, ortsdaten, **_):
        if schreib_verhalten == "fehler":
            raise RuntimeError("ExifTool-Fehler")
        meta["Subject"] = list(plan["subject"]); meta["Keywords"] = ft.iptc_liste(plan["subject"])
        if plan["tagslist"] is not None: meta["TagsList"] = list(plan["tagslist"])
        if schreib_verhalten == "absturz":
            raise KeyboardInterrupt()   # Datei ist geschrieben, Protokoll noch nicht fertig
    ft.schreibe_metadaten = fake_schreibe
    prot = ft.lade_ki_protokoll(pp2)
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": prot, "protokoll_pfad": pp2, "alt_csv": {}}
    z = ft.verarbeite_bild(os.path.join(tmp, "img.jpg"), meta, "m", "p", kx, 1, 1)
    return z, kx

pp2 = os.path.join(tmp, "Foto_tagger_KI_Tags.json")
meta = {"Subject": ["Urlaub2020", "Müller, Anna"], "Keywords": ["Urlaub2020", "Müller, Anna"],
        "TagsList": ["Reisen/Italien"], "RegionName": ["Anna"]}
z, kx = neuer_lauf(meta, ["Hund", "Wiese"])
check("Lauf 1: Status Aktualisiert", z["Status"] == "Aktualisiert", z["Status"])
check("Lauf 1: eigene Tags (mit Komma) bleiben ganz", "Müller, Anna" in meta["Subject"] and "Urlaub2020" in meta["Subject"], meta["Subject"])
check("Lauf 1: KI-Tags ergänzt", {"Hund", "Wiese"} <= set(meta["Subject"]))
check("Lauf 1: TagsList ergänzt", meta["TagsList"] == ["Reisen/Italien", "KI-Tags/Hund", "KI-Tags/Wiese"], meta["TagsList"])
check("Lauf 1: Protokoll 'done'", kx["protokoll"]["img.jpg"]["status"] == "done" and kx["protokoll"]["img.jpg"]["subject"] == ["Hund", "Wiese"])

z, kx = neuer_lauf(meta, ["Katze"])
check("Lauf 2: alte KI-Tags ersetzt, eigene bleiben", meta["Subject"] == ["Urlaub2020", "Müller, Anna", "Katze"], meta["Subject"])
check("Lauf 2: TagsList ersetzt", meta["TagsList"] == ["Reisen/Italien", "KI-Tags/Katze"], meta["TagsList"])

# Absturz NACH dem Schreiben, VOR dem endgültigen Protokolleintrag
try:
    neuer_lauf(meta, ["Fuchs", "Wald"], "absturz")
    check("Absturz wird simuliert", False)
except KeyboardInterrupt:
    check("Absturz wird simuliert", True)
check("Datei enthält die neuen Tags schon", {"Fuchs", "Wald"} <= set(meta["Subject"]))
prot = ft.lade_ki_protokoll(pp2)
check("Protokoll kennt trotzdem alte UND neue KI-Tags (pending)",
      prot["img.jpg"]["status"] == "pending" and {"Katze", "Fuchs", "Wald"} <= set(prot["img.jpg"]["subject"]), prot["img.jpg"])
z, kx = neuer_lauf(meta, ["Igel"])
check("Nächster Lauf: nichts klebt (Katze, Fuchs, Wald weg)", meta["Subject"] == ["Urlaub2020", "Müller, Anna", "Igel"], meta["Subject"])
check("Nächster Lauf: TagsList sauber", meta["TagsList"] == ["Reisen/Italien", "KI-Tags/Igel"], meta["TagsList"])

# Schreibfehler: Datei unverändert, danach ganz normaler Lauf
vorher_subject = list(meta["Subject"])
z, kx = neuer_lauf(meta, ["Reh"], "fehler")
check("Schreibfehler: Status Fehler, Datei unverändert", z["Status"].startswith("Fehler Schreiben") and meta["Subject"] == vorher_subject)
z, kx = neuer_lauf(meta, ["Reh"])
check("Nach Schreibfehler: Lauf klappt, Igel ersetzt", meta["Subject"] == ["Urlaub2020", "Müller, Anna", "Reh"], meta["Subject"])

print("8) Skip-Logik")
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = True
z, _ = neuer_lauf({"RegionName": ["Anna"], "TagsList": ["People/Anna"]}, ["Hund"])
check("Bild nur mit Gesicht wird NICHT übersprungen", z["Status"] == "Aktualisiert", z["Status"])
z, _ = neuer_lauf({"Subject": ["Hund"], "Keywords": ["Hund"]}, ["Katze"])
check("Bild mit Sach-Tag wird übersprungen", z["Status"].startswith("Übersprungen"), z["Status"])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
