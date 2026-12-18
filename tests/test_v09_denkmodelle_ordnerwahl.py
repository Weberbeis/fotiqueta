# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, tempfile, importlib.util, contextlib, builtins

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    m = types.ModuleType(name)
    for a in attrs:
        setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
    sys.modules[name] = m
pil = types.ModuleType("PIL"); pil.Image = types.ModuleType("PIL.Image"); pil.ImageOps = types.ModuleType("PIL.ImageOps")
sys.modules.update({"PIL": pil, "PIL.Image": pil.Image, "PIL.ImageOps": pil.ImageOps})
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft); ft.KI_MIN_TAGS = 0; ft.erstelle_client = lambda: ft.client

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())
vm = {}
NS = types.SimpleNamespace

print("1) Antwort lesen (Denkmodelle, Tags als Text)")
a = ('Okay, ich koennte {"beschreibung": "Entwurf", "tags": ["Entwurf"]} ausgeben.\n</think>\n'
     '{"beschreibung": "Ein Hund liegt auf einer Wiese.", "tags": ["Hund", "Wiese", "Sommer"]}')
check("Denktext ohne <think>: echte Antwort", ft.parse_ki_antwort(a, vm) == ("Ein Hund liegt auf einer Wiese.", ["Hund", "Wiese", "Sommer"]), ft.parse_ki_antwort(a, vm))
a2 = '<think>a</think>{"beschreibung":"x","tags":["Y1"]}<think>b</think>{"beschreibung":"Ende","tags":["Baum"]}'
check("Mehrere Denkblöcke: nach letztem </think>", ft.parse_ki_antwort(a2, vm)[0] == "Ende")
try:
    ft.parse_ki_antwort('<think>Ich plane {"beschreibung": "Entwurf", "tags": ["E"]}', vm); r = "kein Fehler"
except ValueError as e:
    r = str(e)
check("Abgebrochenes Denken = Fehler statt Entwurf", "Denkvorgang" in r, r)
check("Tags als Text werden geteilt", ft.parse_ki_antwort('{"beschreibung":"x","tags":"Hund, Wiese; Baum"}', vm)[1] == ["Hund", "Wiese", "Baum"],
      ft.parse_ki_antwort('{"beschreibung":"x","tags":"Hund, Wiese; Baum"}', vm))
check("Einzelzeichen-Tags verworfen", ft.parse_ki_antwort('{"beschreibung":"x","tags":["H","Hund","7"]}', vm)[1] == ["Hund"])
check("Unsinnige Tag-Typen ignoriert", ft.parse_ki_antwort('{"beschreibung":"x","tags":[{"a":1}, true, "Katze", null]}', vm)[1] == ["Katze"])
check("Normale Antwort unverändert", ft.parse_ki_antwort('{"beschreibung":"ein See.","tags":["See","Berg"]}', vm) == ("Ein See.", ["See", "Berg"]))
try: ft.parse_ki_antwort(None, vm); r = "kein Fehler"
except ValueError as e: r = "ValueError"
check("Leere Antwort (None) = sauberer Fehler", r == "ValueError", r)

print("2) KI-Aufruf: Grenzen, Abschneiden, Fallback, Bildfehler")
aufrufe = []
class FakeCompletions:
    def __init__(s, antworten): s.antworten = antworten
    def create(s, **kw):
        aufrufe.append(kw)
        r = s.antworten.pop(0)
        if isinstance(r, Exception): raise r
        return r
def antwort(text, reason="stop"):
    return NS(choices=[NS(message=NS(content=text), finish_reason=reason)])
ft.bild_zu_base64 = lambda p: "AAAA"
ft.client = NS(chat=NS(completions=FakeCompletions([antwort('{"beschreibung":"x","tags":["Hund"]}')])))
ft.analysiere_bild("a.jpg", "m", "p", vm)
check("max_tokens und Temperatur werden übergeben", aufrufe[-1].get("max_tokens") == ft.MAX_ANTWORT_TOKENS and aufrufe[-1]["temperature"] == ft.KI_TEMPERATUR, aufrufe[-1].keys())
check("JSON-Schema wird angefragt", "response_format" in aufrufe[-1])
def bad_request(text):
    e = ft.BadRequestError.__new__(ft.BadRequestError)
    Exception.__init__(e, text)                # echtes openai verlangt sonst response/body - für den Test unnötig
    return e
ft.client = NS(chat=NS(completions=FakeCompletions([bad_request("'response_format.type' must be 'json_schema'"), antwort('{"beschreibung":"x","tags":["Hund"]}')])))
check("Fallback ohne Schema funktioniert, mit max_tokens", ft.analysiere_bild("a.jpg", "m", "p", vm)[1] == ["Hund"] and "response_format" not in aufrufe[-1] and "max_tokens" in aufrufe[-1])
anzahl_vorher = len(aufrufe)
ft.client = NS(chat=NS(completions=FakeCompletions([bad_request("Model does not support images"), antwort('{"beschreibung":"x","tags":["Hund"]}')])))
try: ft.analysiere_bild("a.jpg", "m", "p", vm); r = "kein Fehler"
except ft.BadRequestError as e: r = str(e)
check("Anderer BadRequest: kein zweiter Versuch, Ursache sichtbar (Schritt 29)",
      "support images" in r and len(aufrufe) == anzahl_vorher + 1, (r, len(aufrufe) - anzahl_vorher))
ft.client = NS(chat=NS(completions=FakeCompletions([antwort("<think>lange Überlegung", "length")])))
try: ft.analysiere_bild("a.jpg", "m", "p", vm); r = ""
except ValueError as e: r = str(e)
check("Abgeschnitten -> Hinweis MAX_ANTWORT_TOKENS", "MAX_ANTWORT_TOKENS" in r, r)
def kaputt(p): raise OSError("cannot identify image file")
ft.bild_zu_base64 = kaputt
try: ft.analysiere_bild("a.jpg", "m", "p", vm); r = None
except ft.BildFehler as e: r = "BildFehler"
check("Defektes Bild -> BildFehler", r == "BildFehler", r)
src = open(os.path.join(os.path.dirname(SKRIPT), "ft_ki.py"), encoding="utf-8").read()   # seit Schritt 48 im Modul ft_ki
check("Client mit timeout und max_retries=1", "timeout=E.KI_TIMEOUT, max_retries=1" in src)

print("3) Modellprüfung")
def setze_modelle(liste):
    ft.client = NS(models=NS(list=lambda: NS(data=[NS(id=i) for i in liste])))
    ft.client.with_options = lambda **k: ft.client
setze_modelle(["deepseek-v4-pro-qwen3.5-9b-mtp", "text-embedding-nomic"])
ft.MODELL = "qwen2.5-vl-7b-instruct"
try: ft.waehle_modell(); r = ""
except RuntimeError as e: r = str(e)
check("Falscher Name -> Abbruch mit Liste", "deepseek-v4-pro-qwen3.5-9b-mtp" in r and "nicht verfügbar" in r, r)
ft.MODELL = "DeepSeek-V4-Pro-Qwen3.5-9B-MTP"
check("Groß-/Kleinschreibung egal, liefert exakte ID", ft.waehle_modell() == "deepseek-v4-pro-qwen3.5-9b-mtp")
ft.MODELL = None
with stumm(): check("MODELL=None -> erstes", ft.waehle_modell() == "deepseek-v4-pro-qwen3.5-9b-mtp")
setze_modelle([])
try: ft.waehle_modell(); r = ""
except RuntimeError as e: r = str(e)
check("Kein Modell -> Abbruch", "kein Modell" in r, r)

print("4) Hauptschleife: Abbruch nach KI-Fehlern, Bildfehler zählen nicht, Ort erst nach KI")
def main_lauf(bilder, ki):
    tmp = tempfile.mkdtemp()
    ft.BILD_ORDNER = tmp; ft.SICHERUNG_ERSTELLEN = False; ft.GPS_ZU_ORT_AUFLOESEN = True; ft.GPS_ORT_AN_KI = False   # Schritt 418: „nach der KI“ - nur dort keine Abfrage für gescheiterte Bilder
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False; ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False; ft.PROBELAUF_ANZAHL = 0
    meta = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": [], "GPSLatitude": 48.0, "GPSLongitude": 14.0} for i in range(bilder)}
    ft.lese_alle_metadaten = lambda o: meta
    ft.waehle_modell = lambda: "m"
    ft.analysiere_bild = ki
    geo = {"n": 0}
    def g(lat, lon): geo["n"] += 1; return {"ort": "Musterstadt", "bundesland": "OÖ", "land": "Österreich"}
    ft.ermittle_ortsdaten = g
    ft.run_exiftool = lambda args, **k: NS(stdout="    1 image files updated", stderr="")
    with stumm(): ft.main()
    datei = [os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".csv")][0]
    return list(csv.DictReader(open(datei, encoding="utf-8-sig"), delimiter=";")), geo["n"]
def ki_tot(*a): raise ConnectionError("Connection refused")
z, n = main_lauf(20, ki_tot)
check("Nach 5 KI-Fehlern in Folge Abbruch", len(z) == 5, len(z))
check("Keine Ortsabfragen für gescheiterte Bilder", n == 0, n)
zaehler = {"i": 0}
def ki_bild_kaputt(pfad, *a):
    zaehler["i"] += 1
    if zaehler["i"] <= 8: raise ft.BildFehler("defekt")
    return "Ein Bild.", ["Hund"]
z, n = main_lauf(10, ki_bild_kaputt)
check("8 defekte Bilder in Folge brechen NICHT ab", len(z) == 10 and sum(r["Status"].startswith("Fehler Bild") for r in z) == 8, [r["Status"][:12] for r in z])
check("Ort nur für erfolgreiche Bilder abgefragt", n == 2, n)
zaehler["i"] = 0
def ki_wechsel(pfad, *a):
    zaehler["i"] += 1
    if zaehler["i"] % 2: raise ConnectionError("x")
    return "Ein Bild.", ["Hund"]
z, n = main_lauf(12, ki_wechsel)
check("Einzelne KI-Fehler zwischendurch brechen nicht ab", len(z) == 12, len(z))

print("5) Gedächtnis unabhängig vom Ordner")
basis = tempfile.mkdtemp(); unter = os.path.join(basis, "2026", "Urlaub"); os.makedirs(unter)
bild = os.path.join(unter, "a.jpg")
# Protokoll aus früherem Lauf auf 2026
p2026 = os.path.join(basis, "2026", ft.KI_PROTOKOLL_DATEI)
json.dump({os.path.normcase(os.path.join("Urlaub", "a.jpg")): {"subject": ["Hund"], "tagslist": [], "zeit": "2026-01-01 10:00:00", "status": "done"}},
          open(p2026, "w", encoding="utf-8"))
# a) jetzt Lauf auf Elternordner basis
ft.BILD_ORDNER = basis
prot = {}
with stumm(): n = ft.lade_weitere_protokolle(prot, os.path.join(basis, ft.KI_PROTOKOLL_DATEI))
check("Protokoll aus Unterordner wird umgerechnet", prot.get(ft.protokoll_schluessel(bild), {}).get("subject") == ["Hund"], prot)
# b) Lauf auf tieferem Ordner Urlaub
ft.BILD_ORDNER = unter
prot = {}
with stumm(): ft.lade_weitere_protokolle(prot, os.path.join(unter, ft.KI_PROTOKOLL_DATEI))
check("Protokoll aus Elternordner wird umgerechnet", prot.get(ft.protokoll_schluessel(bild), {}).get("subject") == ["Hund"], prot)
# c) neuerer Eintrag gewinnt
ft.BILD_ORDNER = basis
prot = {ft.protokoll_schluessel(bild): {"subject": ["Alt"], "tagslist": [], "zeit": "2025-01-01 00:00:00"}}
with stumm(): ft.lade_weitere_protokolle(prot, os.path.join(basis, ft.KI_PROTOKOLL_DATEI))
check("Neuerer Eintrag gewinnt", prot[ft.protokoll_schluessel(bild)]["subject"] == ["Hund"])
prot = {ft.protokoll_schluessel(bild): {"subject": ["Neu"], "tagslist": [], "zeit": "2026-06-01 00:00:00"}}
with stumm(): ft.lade_weitere_protokolle(prot, os.path.join(basis, ft.KI_PROTOKOLL_DATEI))
check("Älterer fremder Eintrag überschreibt nicht", prot[ft.protokoll_schluessel(bild)]["subject"] == ["Neu"])
# d) fremde Protokolle werden nicht verändert
vorher = open(p2026, encoding="utf-8").read()
check("Fremdes Protokoll bleibt unverändert", open(p2026, encoding="utf-8").read() == vorher)
# e) CSV im Unterordner und im Elternordner
with open(os.path.join(basis, "2026", "Tagging_Auswertung_2025-05-01_10-00-00.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["Status", "Ordner", "Dateiname", "Gesamte_Bereinigte_Tags", "Vorher_Tags_und_Personen"], delimiter=";")
    w.writeheader(); w.writerow({"Status": "Aktualisiert", "Ordner": "Urlaub", "Dateiname": "a.jpg", "Gesamte_Bereinigte_Tags": "Urlaub2020, Fuchs", "Vorher_Tags_und_Personen": "Urlaub2020"})
ft.BILD_ORDNER = basis
with stumm(): r = ft.rekonstruiere_alte_ki_tags(basis)
check("CSV aus Unterordner (relativer Pfad zum CSV-Ordner)", r.get(ft.protokoll_schluessel(bild)) == ["Fuchs"], r)
ft.BILD_ORDNER = unter
with stumm(): r = ft.rekonstruiere_alte_ki_tags(unter)
check("CSV aus Elternordner", r.get(ft.protokoll_schluessel(bild)) == ["Fuchs"], r)

# f) Integration: Lauf auf Elternordner ersetzt alte KI-Tags statt sie anzuhäufen
ft.BILD_ORDNER = basis; ft.SICHERUNG_ERSTELLEN = False
ft.GPS_ZU_ORT_AUFLOESEN = False; ft.PROBELAUF_ANZAHL = 0
ft.ANLASS_AUS_ORDNER = False          # Schritt 70 würde "Urlaub" aus dem Ordnernamen ergänzen - hier geht es ums Ersetzen
ft.lese_alle_metadaten = lambda o: {os.path.normpath(bild): {"SourceFile": bild, "Subject": ["Urlaub2020", "Hund"], "Keywords": ["Urlaub2020", "Hund"],
                                                              "HistorySoftwareAgent": "ExifTool (Fotiqueta)"}}
ft.waehle_modell = lambda: "m"
ft.analysiere_bild = lambda *a: ("Ein Bild.", ["Katze"])
geschrieben = {}
def fake_et(args, **k):
    if "-j" in args:       # Schritt 333: am Laufende liest das Inhaltsverzeichnis die Fotos - kein Schreibaufruf
        return NS(stdout="[]", stderr="")
    geschrieben["subject"] = [a.split("=", 1)[1] for a in args if a.startswith("-XMP:Subject=") and a != "-XMP:Subject="]
    return NS(stdout="    1 image files updated", stderr="")
ft.run_exiftool = fake_et
with stumm(): ft.main()
check("Ordnerwechsel: Hund ersetzt, Urlaub2020 bleibt", geschrieben.get("subject") == ["Urlaub2020", "Katze"], geschrieben)

print("6) WebP ohne IPTC")
plan = {"subject": ["Hund"], "tagslist": None}
check("WebP kann 'Unverändert' sein", ft.ist_unveraendert(plan, {"SourceFile": "x.webp", "Subject": "Hund"}, "", "Alt", None, "Ja"))
check("JPG ohne Keywords wird weiter geschrieben", not ft.ist_unveraendert(plan, {"SourceFile": "x.jpg", "Subject": "Hund"}, "", "Alt", None, "Ja"))
ft.SICHERUNG_ERSTELLEN = False
args_log = {}
def et_log(args, **k): args_log["a"] = args; return NS(stdout="1 image files updated", stderr="")
ft.run_exiftool = et_log
ft.schreibe_metadaten("x.webp", "Ein Hund.", {"subject": ["Hund"], "tagslist": None}, "", {"ort": "Musterstadt", "bundesland": "OÖ", "land": "AT"})
check("WebP: keine IPTC-Argumente", not any("IPTC" in a for a in args_log["a"]), [a for a in args_log["a"] if "IPTC" in a])
check("WebP: XMP-Ort und Beschreibung geschrieben", "-XMP:City=Musterstadt" in args_log["a"] and "-XMP:Description=Ein Hund." in args_log["a"])
ft.schreibe_metadaten("x.jpg", "Ein Hund.", {"subject": ["Hund"], "tagslist": None}, "", {"ort": "Musterstadt", "bundesland": "OÖ", "land": "AT"})
check("JPG: IPTC weiterhin geschrieben", "-IPTC:Keywords=Hund" in args_log["a"] and "-IPTC:City=Musterstadt" in args_log["a"] and "-IPTC:Caption-Abstract=Ein Hund." in args_log["a"])

print("7) Ordner und Modell variabel")
# Schritt 143: stdin für diesen Abschnitt ausdrücklich OHNE Terminal (interaktiv() setzt sein eigenes). Unter Windows
# meldet auch eine umgeleitete Eingabe (NUL, Konsole) isatty() = True - dann liefen die Aufrufe „ohne Terminal“
# interaktiv, speicherten eine andere „letzte Wahl“ und störten die folgenden Prüfungen (die 3 „bekannten Fehlschläge“).
_alt_stdin_7 = sys.stdin
sys.stdin = io.StringIO("")
tmpw = tempfile.mkdtemp(); ft.LETZTE_WAHL_DATEI = os.path.join(tmpw, "letzte.json")
ordner_a = tempfile.mkdtemp(); ordner_b = tempfile.mkdtemp()
ft.BILD_ORDNER = ordner_a; ft.MODELL = "qwen2.5-vl-7b-instruct"; ft.NUR_ANALYSIEREN = False
with stumm(): r = ft.start_auswahl([ordner_b, "--modell", "mein-modell"])
check("Parameter: Ordner + Modell übernommen", r[0] and ft.BILD_ORDNER == ordner_b and ft.MODELL == "mein-modell", (r, ft.BILD_ORDNER, ft.MODELL))
with stumm(): r = ft.start_auswahl(['"' + ordner_a + '"', "--ohne-fragen"])
check("Anführungszeichen im Pfad werden entfernt", r[0] and ft.BILD_ORDNER == ordner_a)
with stumm(): r = ft.start_auswahl(["/gibt/es/nicht"])
check("Fehlender Ordner -> Abbruch", r[0] is False)
ft.BILD_ORDNER = ordner_a; ft.MODELL = "qwen2.5-vl-7b-instruct"
with stumm(): r = ft.start_auswahl([])   # stdin ist hier kein Terminal -> keine Fragen
check("Ohne Terminal: keine Abfrage, Einstellungen gelten", r == (True, False) and ft.BILD_ORDNER == ordner_a and ft.MODELL == "qwen2.5-vl-7b-instruct")

# interaktiv simulieren
class TTY(io.StringIO):
    def isatty(self): return True
def interaktiv(eingaben, modelle):
    setze_modelle(modelle)
    alt_stdin, alt_input = sys.stdin, builtins.input
    sys.stdin = TTY(); it = iter(eingaben)
    builtins.input = lambda prompt="": next(it)
    puffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(puffer): r = ft.start_auswahl([])
    finally:
        sys.stdin, builtins.input = alt_stdin, alt_input
    return r, puffer.getvalue()
ft.BILD_ORDNER = ordner_a; ft.MODELL = "qwen2.5-vl-7b-instruct"
r, out = interaktiv(["", "2"], ["deepseek-v4-pro-qwen3.5-9b-mtp", "qwen2.5-vl-7b-instruct", "text-embedding"])
check("Enter = Ordner-Vorschlag, Modell per Nummer", r == (True, True) and ft.BILD_ORDNER == ordner_a and ft.MODELL == "qwen2.5-vl-7b-instruct", (r, ft.MODELL))
check("Vorschlag markiert MODELL aus Einstellungen", "qwen2.5-vl-7b-instruct   <- Vorschlag" in out, out)
r, out = interaktiv(["/falsch", '"' + ordner_b + '"', "deepseek-v4-pro-qwen3.5-9b-mtp"], ["deepseek-v4-pro-qwen3.5-9b-mtp", "qwen2.5-vl-7b-instruct"])
check("Falscher Ordner -> erneut fragen; gezogener Pfad mit Anführungszeichen; Modell per Name",
      ft.BILD_ORDNER == ordner_b and ft.MODELL == "deepseek-v4-pro-qwen3.5-9b-mtp" and "nicht gefunden" in out, (ft.BILD_ORDNER, ft.MODELL, out))
ft.BILD_ORDNER = ordner_a; ft.MODELL = "qwen2.5-vl-7b-instruct"
r, out = interaktiv(["", ""], ["deepseek-v4-pro-qwen3.5-9b-mtp", "qwen2.5-vl-7b-instruct"])
check("Letzte Wahl wird vorgeschlagen (Ordner b, deepseek)", ft.BILD_ORDNER == ordner_b and ft.MODELL == "deepseek-v4-pro-qwen3.5-9b-mtp", (ft.BILD_ORDNER, ft.MODELL))
r, out = interaktiv(["", "9", "1"], ["a-modell", "b-modell"])
check("Ungültige Nummer -> erneut fragen", ft.MODELL == "a-modell" and "Ungültige" in out)
r, out = interaktiv([""], ["einzig-vl"])
check("Nur ein Modell -> ohne Frage gewählt", ft.MODELL == "einzig-vl" and "einziges" in out)
def kein_server(): raise ConnectionError("refused")
alt_stdin, alt_input = sys.stdin, builtins.input
sys.stdin = TTY(); builtins.input = lambda p="": ""
ft.client = NS(models=NS(list=kein_server)); ft.client.with_options = lambda **k: ft.client
with stumm(): r = ft.start_auswahl([])
sys.stdin, builtins.input = alt_stdin, alt_input
check("Server aus -> Abbruch mit Hinweis", r == (False, True))
ft.NUR_ANALYSIEREN = True
alt_stdin, alt_input = sys.stdin, builtins.input
sys.stdin = TTY(); builtins.input = lambda p="": ""
with stumm(): r = ft.start_auswahl([])
sys.stdin, builtins.input = alt_stdin, alt_input
check("Analysemodus braucht kein LM Studio", r[0] is True)
ft.NUR_ANALYSIEREN = False
sys.stdin = _alt_stdin_7

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
