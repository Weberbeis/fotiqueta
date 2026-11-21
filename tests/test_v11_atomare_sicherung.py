# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, csv, tempfile, importlib.util, contextlib, shutil

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    m = types.ModuleType(name)
    for a in attrs:
        setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
    sys.modules[name] = m
pil = types.ModuleType("PIL"); pil.Image = types.ModuleType("PIL.Image"); pil.ImageOps = types.ModuleType("PIL.ImageOps")
sys.modules.update({"PIL": pil, "PIL.Image": pil.Image, "PIL.ImageOps": pil.ImageOps})
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)
NS = types.SimpleNamespace
stumm = lambda: contextlib.redirect_stdout(io.StringIO())

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def neues_bild(inhalt=b"\xff\xd8ORIGINAL" + bytes(range(256)) * 400):
    basis = tempfile.mkdtemp(); bild = os.path.join(basis, "IMG.jpg")
    open(bild, "wb").write(inhalt)
    ft.SICHERUNG_ORDNER = os.path.join(basis, "Sicherung"); ft.BILD_ORDNER = basis
    return basis, bild, inhalt

echt_copy2 = shutil.copy2

print("1) Atomare Sicherung")
basis, bild, inhalt = neues_bild()
def halb(src, dst, **k):
    open(dst, "wb").write(open(src, "rb").read()[:100]); raise OSError(28, "No space left on device")
ft.shutil.copy2 = halb
try: ft.sichere_original(bild); r = "kein Fehler"
except OSError: r = "OSError"
ft.shutil.copy2 = echt_copy2
ziel = ft.sicherungs_ziel(bild)
check("Abbruch beim Kopieren -> Fehler gemeldet", r == "OSError")
check("... keine Datei unter dem endgültigen Namen", not os.path.exists(ziel))
check("... temporäre Datei aufgeräumt", not os.path.exists(ziel + ".foto_tagger_tmp"))
ft.sichere_original(bild)
check("Nächster Lauf: vollständige Sicherung", open(ziel, "rb").read() == inhalt)

def kurz(src, dst, **k):   # Kopie ohne Fehlermeldung, aber zu kurz (z. B. defektes Netzlaufwerk)
    open(dst, "wb").write(open(src, "rb").read()[:50])
basis, bild, inhalt = neues_bild(); ziel = ft.sicherungs_ziel(bild)
ft.shutil.copy2 = kurz
try: ft.sichere_original(bild); r = "kein Fehler"
except OSError as e: r = str(e)
ft.shutil.copy2 = echt_copy2
check("Zu kurze Kopie ohne Fehlermeldung -> erkannt, nicht übernommen", "unvollständig" in r and not os.path.exists(ziel), r)

print("2) Halbe Sicherung aus v10 wird erkannt")
basis, bild, inhalt = neues_bild(); ziel = ft.sicherungs_ziel(bild)
os.makedirs(os.path.dirname(ziel)); open(ziel, "wb").write(inhalt[:3000])        # v10-Rest
with stumm() as out: ft.sichere_original(bild)
check("Teilkopie ersetzt", open(ziel, "rb").read() == inhalt and "Unvollständige Sicherung" in out.getvalue())

print("3) Gültige Sicherung bleibt unangetastet")
basis, bild, inhalt = neues_bild(); ziel = ft.sicherungs_ziel(bild)
ft.sichere_original(bild)
getaggt = inhalt[:2] + b"<XMP mit vielen Tags>" * 50 + inhalt[2:]                 # ExifTool schreibt vorne
open(bild, "wb").write(getaggt)
ft.sichere_original(bild)
check("Getaggtes (größeres) Bild: erste Sicherung bleibt", open(ziel, "rb").read() == inhalt)
open(bild, "wb").write(inhalt[:2] + b"kleiner")
ft.sichere_original(bild)
check("Kleineres Bild: Sicherung bleibt", open(ziel, "rb").read() == inhalt)
gelesen = {"n": 0}
echt_open = open
class ZaehlDatei:
    def __init__(s, f): s.f = f
    def read(s, n=-1): gelesen["n"] += 1; return s.f.read(n)
    def __enter__(s): return s
    def __exit__(s, *a): s.f.close()
open(bild, "wb").write(getaggt)
import builtins
builtins_open = builtins.open
ft_open = lambda p, m="r", *a, **k: ZaehlDatei(builtins_open(p, m, *a, **k)) if "b" in m else builtins_open(p, m, *a, **k)
ft.open = ft_open
ft.sichere_original(bild)
del ft.open
check("Vergleich bricht beim ersten Unterschied ab (liest nicht die ganze Datei)", gelesen["n"] <= 4, gelesen)

print("4) Ganzer Schreibweg: Sicherung scheitert -> ExifTool wird nicht gestartet")
basis, bild, inhalt = neues_bild()
ft.SICHERUNG_ERSTELLEN = True
aufrufe = {"n": 0}
ft.run_exiftool = lambda a, **k: aufrufe.update(n=aufrufe["n"] + 1) or NS(stdout="1 image files updated", stderr="")
ft.shutil.copy2 = halb
try: ft.schreibe_metadaten(bild, "B", {"subject": ["Hund"], "tagslist": None}, "", None); r = "kein Fehler"
except OSError: r = "OSError"
ft.shutil.copy2 = echt_copy2
check("Kein Schreibversuch ohne Sicherung", r == "OSError" and aufrufe["n"] == 0, (r, aufrufe))

print("5) Lightroom-Schlagwörter geschützt")
kontext = {"protokoll": {"a.jpg": {"subject": ["Hund"], "tagslist": []}}, "alt_csv": {}, "hierarchie": {}}
meta = {"Subject": ["Hund", "Urlaub"], "HierarchicalSubject": ["Tiere|Hund", "Reisen|Urlaub"]}
plan = ft.plane_tags(meta, ["Katze"], kontext, "a.jpg")
check("'Hund' bleibt (steht als eigener Lightroom-Eintrag)", plan["subject"] == ["Hund", "Urlaub", "Katze"], plan["subject"])
meta2 = {"Subject": ["Hund", "Urlaub"], "HierarchicalSubject": ["Reisen|Urlaub"]}
check("Ohne Lightroom-Eintrag wird alter KI-Tag weiter ersetzt", ft.plane_tags(meta2, ["Katze"], kontext, "a.jpg")["subject"] == ["Urlaub", "Katze"])
kontext_tl = {"protokoll": {"a.jpg": {"subject": ["Fuchs"], "tagslist": ["KI-Tags/Fuchs"]}}, "alt_csv": {}, "hierarchie": {}}
meta3 = {"Subject": ["Fuchs"], "TagsList": ["KI-Tags/Fuchs"], "HierarchicalSubject": ["KI-Tags|Fuchs"]}
plan3 = ft.plane_tags(meta3, ["Igel"], kontext_tl, "a.jpg")
check("Früherer KI-Pfad in der Hierarchie schützt NICHT (wird ersetzt)",
      plan3["subject"] == ["Igel"] and plan3["hierarchicalsubject"] == ["KI-Tags|Igel"], (plan3["subject"], plan3["hierarchicalsubject"]))

print("6) Alte CSV mit Pfad auf anderem Laufwerk")
basis, bild, _ = neues_bild()
csvdatei = os.path.join(basis, "Tagging_Auswertung_2024-01-01_10-00-00.csv")
with open(csvdatei, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["Status", "Vollstaendiger_Pfad", "Gesamte_Bereinigte_Tags", "Vorher_Tags_und_Personen"], delimiter=";")
    w.writeheader()
    w.writerow({"Status": "Aktualisiert", "Vollstaendiger_Pfad": "FREMDES_LAUFWERK", "Gesamte_Bereinigte_Tags": "X", "Vorher_Tags_und_Personen": ""})
    w.writerow({"Status": "Aktualisiert", "Vollstaendiger_Pfad": bild, "Gesamte_Bereinigte_Tags": "Fuchs", "Vorher_Tags_und_Personen": ""})
echt_ps = ft.protokoll_schluessel
def ps(p):
    if p == "FREMDES_LAUFWERK": raise ValueError("path is on mount 'D:', start on mount 'C:'")
    return echt_ps(p)
ft.protokoll_schluessel = ps
with stumm(): r = ft.rekonstruiere_alte_ki_tags(basis)
ft.protokoll_schluessel = echt_ps
check("Fremde Zeile übersprungen, gültige Zeile danach gelesen", r == {ft.protokoll_schluessel(bild): ["Fuchs"]}, r)

print("7) KI-Verbindung wird pro Lauf mit aktuellen Einstellungen erzeugt")
erzeugt = []
ft.OpenAI = lambda **k: erzeugt.append(k) or NS(kw=k)
basis, bild, _ = neues_bild()
ft.lese_alle_metadaten = lambda o: {}
ft.waehle_modell = lambda: "m"
ft.LM_STUDIO_URL = "http://127.0.0.1:5555/v1"; ft.KI_TIMEOUT = 42
with stumm(): ft.main()
check("main() nutzt neue URL und Timeout", erzeugt and erzeugt[-1]["base_url"] == "http://127.0.0.1:5555/v1"
      and erzeugt[-1]["timeout"] == 42 and ft.client.kw["base_url"] == "http://127.0.0.1:5555/v1", erzeugt[-1:])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
