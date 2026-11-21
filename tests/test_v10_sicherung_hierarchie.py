# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, json, tempfile, importlib.util, contextlib, ntpath

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    m = types.ModuleType(name)
    for a in attrs:
        setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
    sys.modules[name] = m
pil = types.ModuleType("PIL"); pil.Image = types.ModuleType("PIL.Image"); pil.ImageOps = types.ModuleType("PIL.ImageOps")
sys.modules.update({"PIL": pil, "PIL.Image": pil.Image, "PIL.ImageOps": pil.ImageOps})
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft); ft.KI_MIN_TAGS = 0; ft.erstelle_client = lambda: ft.client
NS = types.SimpleNamespace
stumm = lambda: contextlib.redirect_stdout(io.StringIO())

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

print("1) Sicherungsziel nach vollem Pfad (Windows-Pfadlogik)")
S = r"C:\Users\Benutzer\Foto_tagger_Sicherung"
z = lambda p: ft.sicherungs_ziel(p, S, ntpath)
check("Laufwerk C:", z(r"C:\Users\Benutzer\OneDrive\Bilder\2026\IMG.jpg") == S + r"\C\Users\Benutzer\OneDrive\Bilder\2026\IMG.jpg", z(r"C:\Users\Benutzer\OneDrive\Bilder\2026\IMG.jpg"))
check("Laufwerk D:", z(r"D:\Fotos\IMG.jpg") == S + r"\D\Fotos\IMG.jpg")
check("Netzlaufwerk UNC", z(r"\\NAS\Fotos\2026\IMG.jpg") == S + r"\UNC\NAS\Fotos\2026\IMG.jpg", z(r"\\NAS\Fotos\2026\IMG.jpg"))
check("UNC mit Schrägstrichen", z("//NAS/Fotos/IMG.jpg") == S + r"\UNC\NAS\Fotos\IMG.jpg", z("//NAS/Fotos/IMG.jpg"))
check("2025 und 2026 getrennt", z(r"D:\Fotos\2025\IMG_0001.jpg") != z(r"D:\Fotos\2026\IMG_0001.jpg"))
check("Unabhängig vom BILD_ORDNER", (setattr(ft, "BILD_ORDNER", r"D:\Fotos") or z(r"D:\Fotos\2026\a.jpg")) ==
      (setattr(ft, "BILD_ORDNER", r"D:\Fotos\2026") or z(r"D:\Fotos\2026\a.jpg")))
check("Sicherungsordner auf Netzlaufwerk", ft.sicherungs_ziel(r"C:\a\b.jpg", r"\\NAS\Backup", ntpath) == r"\\NAS\Backup\C\a\b.jpg",
      ft.sicherungs_ziel(r"C:\a\b.jpg", r"\\NAS\Backup", ntpath))

print("2) Sicherung echt (Linux-Pfade): Kollision behoben")
basis = tempfile.mkdtemp()
for jahr, inhalt in (("2025", b"ORIGINAL-2025"), ("2026", b"ORIGINAL-2026")):
    os.makedirs(os.path.join(basis, jahr))
    open(os.path.join(basis, jahr, "IMG_0001.jpg"), "wb").write(inhalt)
ft.SICHERUNG_ORDNER = os.path.join(basis, "Sicherung")
for jahr in ("2025", "2026"):
    ft.BILD_ORDNER = os.path.join(basis, jahr)
    ft.sichere_original(os.path.join(basis, jahr, "IMG_0001.jpg"))
inhalte = sorted(open(os.path.join(w, d), "rb").read() for w, _, ds in os.walk(ft.SICHERUNG_ORDNER) for d in ds)
check("Beide Originale gesichert", inhalte == [b"ORIGINAL-2025", b"ORIGINAL-2026"], inhalte)
open(os.path.join(basis, "2026", "IMG_0001.jpg"), "wb").write(b"GETAGGT")
ft.BILD_ORDNER = basis
ft.sichere_original(os.path.join(basis, "2026", "IMG_0001.jpg"))   # Lauf auf Elternordner
check("Ordnerwechsel: erstes Original bleibt, keine Zweitsicherung",
      open(ft.sicherungs_ziel(os.path.join(basis, "2026", "IMG_0001.jpg")), "rb").read() == b"ORIGINAL-2026")

print("3) Sicherung schlägt fehl -> Bild wird nicht geschrieben")
geschrieben = {"n": 0}
ft.run_exiftool = lambda a, **k: geschrieben.update(n=geschrieben["n"] + 1) or NS(stdout="1 image files updated", stderr="")
ft.SICHERUNG_ERSTELLEN = True
ft.SICHERUNG_ORDNER = os.path.join(basis, "datei_statt_ordner")
open(ft.SICHERUNG_ORDNER, "w").write("x")       # Sicherungsordner ist eine Datei -> Kopieren scheitert
try:
    ft.schreibe_metadaten(os.path.join(basis, "2025", "IMG_0001.jpg"), "B", {"subject": ["Hund"], "tagslist": None}, "", None); r = "kein Fehler"
except Exception as e:
    r = type(e).__name__
check("Fehler gemeldet und ExifTool NICHT gestartet", r != "kein Fehler" and geschrieben["n"] == 0, (r, geschrieben))

print("4) Nur Journal im Unterordner")
b2 = tempfile.mkdtemp(); u = os.path.join(b2, "2026"); os.makedirs(u)
with open(os.path.join(u, ft.KI_PROTOKOLL_DATEI + ".journal"), "w", encoding="utf-8") as f:
    f.write("\n" + json.dumps({"k": "a.jpg", "e": {"subject": ["Fuchs"], "tagslist": [], "zeit": "2026-11-01 10:00:00"}}) + "\n")
ft.BILD_ORDNER = b2; prot = {}
with stumm(): n = ft.lade_weitere_protokolle(prot, os.path.join(b2, ft.KI_PROTOKOLL_DATEI))
check("Journal übernommen", prot.get(ft.protokoll_schluessel(os.path.join(u, "a.jpg")), {}).get("subject") == ["Fuchs"], prot)
check("Journal unverändert liegen gelassen", os.path.exists(os.path.join(u, ft.KI_PROTOKOLL_DATEI + ".journal"))
      and not os.path.exists(os.path.join(u, ft.KI_PROTOKOLL_DATEI)))

print("5) Modellliste mit kurzem Timeout")
optionen = {}
def with_options(**k): optionen.update(k); return NS(models=NS(list=lambda: NS(data=[NS(id="a")])))
ft.client = NS(with_options=with_options)
check("Timeout 15 s für Modellliste", ft.modell_liste() == ["a"] and optionen.get("timeout") == 15, optionen)

print("6) HierarchicalSubject mit '|'")
ft.KI_TAGS_ERSETZEN = True; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True; ft.DIGIKAM_KI_ELTERNTAG = "KI-Tags"
ft.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False
kontext = {"protokoll": {"a.jpg": {"subject": ["Fuchs"], "tagslist": ["KI-Tags/Fuchs"]}}, "alt_csv": {}, "hierarchie": {}}
meta = {"Subject": ["Anna", "Fuchs", "Urlaub"], "TagsList": ["Personen/Anna", "KI-Tags/Fuchs", "Reisen/Urlaub"],
        "HierarchicalSubject": ["Personen|Anna", "KI-Tags|Fuchs", "Reisen|Urlaub", "Tiere|Katze"], "RegionName": "Anna"}
plan = ft.plane_tags(meta, ["Igel"], kontext, "a.jpg")
check("TagsList: Fuchs raus, Igel rein", plan["tagslist"] == ["Personen/Anna", "Reisen/Urlaub", "KI-Tags/Igel"], plan["tagslist"])
check("HierarchicalSubject: eigene bleiben mit '|', KI ersetzt",
      plan["hierarchicalsubject"] == ["Personen|Anna", "Reisen|Urlaub", "Tiere|Katze", "KI-Tags|Igel"], plan["hierarchicalsubject"])
args = {}
ft.SICHERUNG_ERSTELLEN = False
ft.run_exiftool = lambda a, **k: args.update(a=a) or NS(stdout="1 image files updated", stderr="")
ft.schreibe_metadaten("a.jpg", "", plan, "x", None)
hs_args = [a for a in args["a"] if "HierarchicalSubject" in a]
check("ExifTool schreibt HierarchicalSubject", hs_args == ["-XMP-lr:HierarchicalSubject=", "-XMP-lr:HierarchicalSubject=Personen|Anna",
      "-XMP-lr:HierarchicalSubject=Reisen|Urlaub", "-XMP-lr:HierarchicalSubject=Tiere|Katze", "-XMP-lr:HierarchicalSubject=KI-Tags|Igel"], hs_args)
check("Kein '/' in HierarchicalSubject", not any("/" in a for a in hs_args))

meta2 = dict(meta); del meta2["HierarchicalSubject"]
plan2 = ft.plane_tags(meta2, ["Igel"], kontext, "a.jpg")
check("Ohne HierarchicalSubject im Bild: Feld wird nicht angelegt", plan2["hierarchicalsubject"] is None)
ft.schreibe_metadaten("a.jpg", "", plan2, "x", None)
check("... und nicht geschrieben", not any("HierarchicalSubject" in a for a in args["a"]))

meta3 = {"Subject": ["Fuchs"], "HierarchicalSubject": ["KI-Tags|Fuchs"]}   # keine TagsList
plan3 = ft.plane_tags(meta3, ["Igel"], kontext, "a.jpg")
check("Ohne TagsList: HierarchicalSubject unangetastet", plan3["hierarchicalsubject"] is None)

ft.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = True
kontext_h = dict(kontext, hierarchie={"igel": "Tiere/Wildtiere/Igel"})
plan4 = ft.plane_tags(meta, ["Igel"], kontext_h, "a.jpg")
check("Bestehende Hierarchie: 'Tiere|Wildtiere|Igel'", "Tiere|Wildtiere|Igel" in plan4["hierarchicalsubject"], plan4["hierarchicalsubject"])
ft.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False

meta5 = dict(meta, HierarchicalSubject=["Personen|Anna", "Reisen|Urlaub", "Tiere|Hund"])
plan5 = ft.plane_tags(meta5, ["Hund"], {"protokoll": {}, "alt_csv": {}, "hierarchie": {}}, "a.jpg")
check("KI-Tag, der als eigener Hierarchie-Tag existiert, kommt nicht doppelt", "KI-Tags|Hund" not in plan5["hierarchicalsubject"]
      and "KI-Tags/Hund" not in plan5["tagslist"], (plan5["tagslist"], plan5["hierarchicalsubject"]))

print("7) Unverändert-Prüfung mit HierarchicalSubject")
meta_fertig = {"SourceFile": "a.jpg", "Subject": plan["subject"], "Keywords": ft.iptc_liste(plan["subject"]), "TagsList": plan["tagslist"],
               "HierarchicalSubject": list(reversed(plan["hierarchicalsubject"])), "HistorySoftwareAgent": "ExifTool (Foto_tagger)"}
check("Gleich (Reihenfolge egal) -> unverändert", ft.ist_unveraendert(plan, meta_fertig, "", "x", None, "Ja"))
meta_alt = dict(meta_fertig, HierarchicalSubject=plan["hierarchicalsubject"] + ["KI-Tags|Fuchs"])
check("Alter KI-Pfad noch drin -> wird geschrieben", not ft.ist_unveraendert(plan, meta_alt, "", "x", None, "Ja"))

print("8) Absturz zwischen Journal und Schreiben: nichts klebt in HierarchicalSubject")
pending = {"a.jpg": {"subject": ["Fuchs", "Igel"], "tagslist": ["KI-Tags/Fuchs", "KI-Tags/Igel"], "status": "pending"}}
meta_crash = dict(meta, HierarchicalSubject=["Personen|Anna", "KI-Tags|Fuchs", "KI-Tags|Igel", "Reisen|Urlaub"],
                  TagsList=["Personen/Anna", "KI-Tags/Fuchs", "KI-Tags/Igel", "Reisen/Urlaub"])
plan6 = ft.plane_tags(meta_crash, ["Reh"], {"protokoll": pending, "alt_csv": {}, "hierarchie": {}}, "a.jpg")
check("Fuchs und Igel entfernt, Reh neu", plan6["hierarchicalsubject"] == ["Personen|Anna", "Reisen|Urlaub", "KI-Tags|Reh"], plan6["hierarchicalsubject"])

print("9) Lesen: HierarchicalSubject wird bei ExifTool angefragt")
gelesen = {}
ft.run_exiftool = lambda a, **k: gelesen.update(a=a) or NS(stdout="[]", stderr="")
ft.lese_alle_metadaten(tempfile.mkdtemp())
check("-XMP-lr:HierarchicalSubject im Leseaufruf", "-XMP-lr:HierarchicalSubject" in gelesen["a"])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
