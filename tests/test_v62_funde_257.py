# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 257: die fünf vorgemerkten Funde aus Schritt 255 - Formelschutz auch nach Kommas, „..“ in fremden
# KI-Protokollen, beschädigte Ordner-Angaben/Protokolle/Berichtsnamen, Bibliotheken erst nach der Rückfrage,
# Einzahl der Netzwerk-Rückfrage.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, csv, io, tempfile, importlib.util, time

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
tmp = os.path.realpath(tempfile.mkdtemp())
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db
import gui_einstellungen as GE
import gui_haupt as GH
import gui_datenpflege as GD           # Schritt 275: Einstellungen laden/Netzwerk-Rückfrage dort
Z = sys.modules["ft_zahlen"]
P = sys.modules["ft_protokoll"]
OA = sys.modules["ft_ordnerangaben"]
PF = sys.modules["ft_problemfotos"]
NA = sys.modules["ft_nacharbeiten"]
E = sys.modules["ft_einstellungen"]
SP = sys.modules["ft_sprache"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def datei(pfad, inhalt="x"):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(inhalt)
    return pfad


print("1) CSV: Formelzeichen auch nach einem Komma entschärft, Rückweg genau")
proben = ["Hund,=HYPERLINK(\"x\")", "Hund, +1", "a,-b", "a, @SUM(1)", "Wiese,\t=1", "a,'=x", "a, ''-x", "=1,=2",
          "Hund, Katze", "-5", "1,5", "-1,5", "a,", ",", "Tag,-", "", "'", "a,\u00a0=x", "Text mit ;Semikolon,=x"]
for v in proben:
    geschuetzt = Z.csv_schutz({"T": v})["T"]
    # keine Zelle eines Programms, das am Komma trennt, beginnt mit einem Formelzeichen (Leerzeichen zählen nicht)
    zellen = geschuetzt.split(",")
    gefaehrlich = [z for z in zellen if z.lstrip(" \u00a0")[:1] in ("=", "+", "-", "@", "\t", "\r")
                   and not Z._CSV_ZAHL.match(z.strip())]
    zurueck = next(Z.csv_zeilen([{"T": geschuetzt}]))["T"]
    check(f"Rückweg genau: {v!r}", zurueck == v, (geschuetzt, zurueck))
    if v not in ("-5", "1,5", "-1,5", "Tag,-"):
        check(f"Keine Formel nach dem Trennen: {v!r}", not gefaehrlich, (geschuetzt, gefaehrlich))
check("Zahlen bleiben unverändert", Z.csv_schutz({"a": "-5", "b": "1,5", "c": 3})
      == {"a": "-5", "b": "1,5", "c": 3})
puffer = io.StringIO()
w = csv.DictWriter(puffer, fieldnames=["T"], delimiter=";")
w.writeheader()
for v in proben:
    w.writerow(Z.csv_schutz({"T": v}))
puffer.seek(0)
gelesen = [z["T"] for z in Z.csv_zeilen(csv.DictReader(puffer, delimiter=";"))]
check("Ganze CSV-Datei: Rückweg genau", gelesen == proben, gelesen)

print("2) Fremde KI-Protokolle: Schlüssel bleiben im eigenen Ordner")
check("Normaler Schlüssel", P._im_ordner(os.path.join("Unter", "a.jpg"), "Unter") == os.path.normcase(os.path.join("Unter", "a.jpg")))
for k in ("Unter\\..", "Unter\\.", "Unter", "..\\x.jpg", "Unter\\..\\x.jpg", "Unter\\..\\..\\x", "Unter\\a\\..\\..\\x",
          "C:\\x.jpg", "\\\\server\\a\\b.jpg", "C:x.jpg", "Unter\\a\0b", "", 5, None, "Anders\\x.jpg", "Unterx\\a.jpg"):
    check(f"Abgelehnt: {k!r}", P._im_ordner(k, "Unter") is None)
check("Wurzel '.': relativer Schlüssel geht", P._im_ordner("a.jpg", ".") == "a.jpg")
check("Wurzel '.': '..' abgelehnt", P._im_ordner(os.path.join("..", "a.jpg"), ".") is None)

bo = os.path.join(tmp, "Wurzel", "Bilder")
os.makedirs(os.path.join(bo, "Unter"))
E.BILD_ORDNER = bo
eintrag = {"subject": ["Fremd"], "tagslist": [], "status": "done", "zeit": "2099-01-01 00:00:00"}
datei(os.path.join(bo, "Unter", E.KI_PROTOKOLL_DATEI), json.dumps({
    "gut.jpg": eintrag, "..\\haupt.jpg": eintrag, "..\\..\\weit.jpg": eintrag, "C:\\x.jpg": eintrag}))
datei(os.path.join(tmp, "Wurzel", E.KI_PROTOKOLL_DATEI), json.dumps({
    "bilder\\oben.jpg": eintrag, "bilder\\..\\raus.jpg": eintrag, "anders\\x.jpg": eintrag, "bilder\\": eintrag}))
eigen = {"haupt.jpg": {"subject": ["Eigen"], "tagslist": [], "status": "done", "zeit": "2026-01-01 00:00:00"}}
P.lade_weitere_protokolle(eigen, os.path.join(bo, E.KI_PROTOKOLL_DATEI))
check("Eigener Eintrag nicht überschrieben", eigen["haupt.jpg"]["subject"] == ["Eigen"], eigen)
check("Nur gültige Schlüssel übernommen", set(eigen) == {"haupt.jpg", os.path.normcase(os.path.join("unter", "gut.jpg")),
                                                          "oben.jpg"}, sorted(eigen))

print("3) Beschädigte Dateien")
kaputt = datei(os.path.join(tmp, "prot_liste", E.KI_PROTOKOLL_DATEI), json.dumps(["a", "b"]))
try:
    P.lade_ki_protokoll(kaputt)
    check("Protokoll als Liste: Fehler gemeldet", False)
except ValueError as e:
    check("Protokoll als Liste: Fehler gemeldet", "Tabelle" in str(e) or "table" in str(e) or "tabla" in str(e), e)
with open(kaputt, encoding="utf-8") as f:
    check("Kaputte Datei bleibt unverändert", json.load(f) == ["a", "b"])
datei(P.journal_pfad(os.path.join(tmp, "prot_j", E.KI_PROTOKOLL_DATEI)),
      '{"k": 5, "e": 1}\n{"k": "", "e": 1}\n{"k": "a.jpg", "e": {"subject": []}}\n' + "[" * 100000 + "\n{\"k\"")
check("Journal: nur Text-Schlüssel, tiefe Verschachtelung übersprungen",
      P.lade_ki_protokoll(os.path.join(tmp, "prot_j", E.KI_PROTOKOLL_DATEI)) == {"a.jpg": {"subject": []}})

leer = {"tags": [], "ort": "", "bundesland": "", "land": "", "alben": [], "alben_entfernt": []}   # Schritt 329/369
for name, inhalt in (("liste", "[1, 2]"), ("zahl", "5"), ("tief", "[" * 100000), ("kaputt", "{")):
    o = os.path.join(tmp, "oa_" + name)
    datei(os.path.join(o, OA.ORDNER_ANGABEN_DATEI), inhalt)
    a = OA.ordner_angaben_lesen(o)
    check(f"Ordner-Angaben {name}: wie keine - aber als unlesbar gekennzeichnet (Schritt 425)",
          {k: v for k, v in a.items() if k != "unlesbar"} == leer and a.get("unlesbar"), a)
o = os.path.join(tmp, "oa_felder")
datei(os.path.join(o, OA.ORDNER_ANGABEN_DATEI), json.dumps({"tags": 5, "ort": ["x"], "bundesland": 3, "land": " Musterland "}))
check("Ordner-Angaben falsche Feldtypen", OA.ordner_angaben_lesen(o) == dict(leer, land="Musterland"), OA.ordner_angaben_lesen(o))
datei(os.path.join(o, OA.ORDNER_ANGABEN_DATEI), json.dumps({"tags": ["Luna", 7, "luna"], "ort": "Musterdorf"}))
check("Ordner-Angaben gültig", OA.ordner_angaben_lesen(o) == dict(leer, tags=["Luna", "7"], ort="Musterdorf"))   # 259: Zahl = Text
OA.ordner_angaben_cache_leeren()
check("Foto unter kaputten Angaben", OA.ordner_angaben_fuer_foto(os.path.join(tmp, "oa_liste", "a.jpg"))["tags"] == [])

for name, inhalt, soll in (("liste_gemischt", json.dumps(["a.jpg", 5, None, "b.jpg"]), {"a.jpg", "b.jpg"}),
                           ("objekt", json.dumps({"a": 1}), set()), ("tief", "[" * 100000, set())):
    w = os.path.join(tmp, "na_" + name)
    datei(NA.geprueft_pfad(w), inhalt)
    check(f"Nacharbeiten geprüft: {name}", NA.lade_geprueft(w) == soll, NA.lade_geprueft(w))

b = datei(os.path.join(tmp, "berichte", "_Tagging_Auswertung_2026-13-45_99-99-99.csv"), "x")
os.utime(b, (time.mktime((2026, 3, 4, 5, 6, 7, 0, 0, -1)),) * 2)
check("Unmögliches Datum im Berichtsnamen: Dateidatum", PF.berichtszeit(b).startswith("2026-03-04")
      or "04.03.2026" in PF.berichtszeit(b), PF.berichtszeit(b))
check("Fehlende Datei ohne gültigen Namen: leer", PF.berichtszeit(os.path.join(tmp, "fehlt.csv")) == "")

bo2 = os.path.join(tmp, "berichte2")
alt_b = datei(os.path.join(bo2, "_Tagging_Auswertung_zzz.csv"), "x")
os.utime(alt_b, (time.mktime((2020, 1, 1, 0, 0, 0, 0, 0, -1)),) * 2)
datei(os.path.join(bo2, "_Tagging_Auswertung_2026-12-01_10-00-00.csv"), "x")
datei(os.path.join(bo2, "Tagging_Auswertung_2026-11-01_10-00-00.csv"), "x")
loeschen, behalten = db.plane_berichte(bo2)
neuester = [x["Datei"] for x in behalten if x["Grund"] == db._ba_text("neuester")]
check("Bericht „zzz“ gilt nicht als neuester", neuester == ["_Tagging_Auswertung_2026-12-01_10-00-00.csv"], (loeschen, behalten))

print("4) Fremde Einstellungsdatei: Bibliotheken erst nach der Rückfrage")
aufrufe = []
_alt = {n: getattr(ft, n) for n in ("schreibe_standard_bibliotheken", "schalte_bibliothek_eintraege_ab", "uebernimm_ki_regeln")}
_alt_bib = ft.BIBLIOTHEK_ORDNER
try:
    ft.BIBLIOTHEK_ORDNER = os.path.join(tmp, "Bib")
    ft.schreibe_standard_bibliotheken = lambda o: aufrufe.append("standard")
    ft.schalte_bibliothek_eintraege_ab = lambda o, w: aufrufe.append("abschalten")
    ft.uebernimm_ki_regeln = lambda o, r, w: aufrufe.append("regeln")
    alt_datei = {"_synonyme_stand": 0, "TAG_SYNONYME": "", "UNERWUENSCHTE_TAGS": "", "PROMPT_REGELN": "Meine Regel.",
                 "KI_TEMPERATUR": "0"}
    fremd = datei(os.path.join(tmp, "fremd_alt.json"), json.dumps(alt_datei))
    werte = GE.importiere_einstellungen(fremd)
    check("Laden allein schreibt keine Bibliothek", aufrufe == [], aufrufe)
    check("Umstellung wartet", len(GE.OFFENE_UMSTELLUNG) >= 1, GE.OFFENE_UMSTELLUNG)
    GE.uebernimm_offene_umstellung(werte)
    check("Nach „Ja“: Bibliothek umgestellt", "regeln" in aufrufe and not GE.OFFENE_UMSTELLUNG, aufrufe)
    # Programmstart (eigene Datei) stellt wie bisher sofort um
    aufrufe.clear()
    GE.lade_einstellungen(fremd)
    check("Eigene Datei: sofort wie bisher", "regeln" in aufrufe and not GE.OFFENE_UMSTELLUNG, aufrufe)

    class App(GH.App):
        def __init__(self, werte):
            self._w, self.vars, self.einstellungs_pfad = dict(werte), {}, os.path.join(tmp, "AppData", "e.json")
            for k in ("BILD_ORDNER", "MODELL"):
                self.vars[k] = types.SimpleNamespace(get=lambda k=k: self._w[k])

        def werte(self):
            return dict(self._w)

        def setze_werte(self, w):
            self._w = dict(w)

    alt_mb = GD.messagebox
    try:
        for antwort in (False, True):
            aufrufe.clear()
            fragen = []
            GD.messagebox = types.SimpleNamespace(
                askyesno=lambda t, text, **k: fragen.append(text) or antwort,
                showinfo=lambda *a, **k: None, showwarning=lambda *a, **k: None, showerror=lambda *a, **k: None)
            erg = App(dict(GE.STANDARD)).einstellungen_laden(fremd)
            check(f"Einstellungen laden, Antwort {antwort}: Bibliothek nur bei Ja",
                  erg is antwort and (("regeln" in aufrufe) == antwort) and not GE.OFFENE_UMSTELLUNG, (erg, aufrufe))
    finally:
        GD.messagebox = alt_mb
finally:
    for n, f in _alt.items():
        setattr(ft, n, f)
    ft.BIBLIOTHEK_ORDNER = _alt_bib

print("5) Netzwerk-Rückfrage in Einzahl und Mehrzahl")
for sprache in ("de", "en", "es"):
    eins = SP.text("haupt", "import", "netzwerk_frage", anzahl=1, liste="X", _sprache=sprache)
    mehr = SP.text("haupt", "import", "netzwerk_frage", anzahl=2, liste="X", _sprache=sprache)
    check(f"{sprache}: zwei verschiedene Formen", eins != mehr and "X" in eins and "X" in mehr, (eins, mehr))
fragen = []
alt_mb = GD.messagebox
try:
    GD.messagebox = types.SimpleNamespace(askyesno=lambda t, text, **k: fragen.append(text) or False)
    GH.App.netzwerk_fragen(None, {}, {"SICHERUNG_ORDNER": "\\\\nas\\s"})
    GH.App.netzwerk_fragen(None, {}, {"SICHERUNG_ORDNER": "\\\\nas\\s", "FOTO_BIBLIOTHEK": "\\\\nas\\f"})
finally:
    GD.messagebox = alt_mb
check("Rückfrage nutzt die passende Form", len(fragen) == 2 and fragen[0] != fragen[1]
      and fragen[0].split("\n")[0] != fragen[1].split("\n")[0], fragen)

if _alt_appdata is not None:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
