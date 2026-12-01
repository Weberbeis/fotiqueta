# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 140: Schutzliste - Bibliothek Geschuetzte_Tags.txt + Feld + Häkchen; geschützte Tags/Zweige bleiben bei
# „ALLE vorhandenen Tags ersetzen“, „Frühere KI-Tags ersetzen“ und „Unerwünschte auch aus vorhandenen Tags“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, importlib.util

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
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_tags, ft_bibliotheken
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


ALT = {k: getattr(E, k) for k in ("ALLE_TAGS_ERSETZEN", "DIGIKAM_TAGSLIST_ERGAENZEN", "KI_TAGS_ERSETZEN",
                                  "UNERWUENSCHTE_AUS_VORHANDENEN", "SCHUTZLISTE_AKTIV", "GESCHUETZTE_TAGS",
                                  "BIBLIOTHEK_ORDNER", "UNERWUENSCHTE_TAGS")}
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
meta = {"Subject": ["Feuerwehr", "Firmenfeier", "Baum", "Anna Muster"],
        "Keywords": ["Feuerwehr", "Firmenfeier", "Baum", "Anna Muster"],
        "TagsList": ["Vereine/Feuerwehr", "Firmenfeier", "KI-Tags/Baum", "Personen/Anna Muster"],
        "HierarchicalSubject": ["Vereine|Feuerwehr", "Firmenfeier", "Personen|Anna Muster"],
        "RegionName": ["Anna Muster"]}
try:
    bib = tempfile.mkdtemp()
    E.BIBLIOTHEK_ORDNER = bib
    print("1) Bibliothek und Feld")
    ft_bibliotheken.lade_bibliotheken(bib)
    pfad = os.path.join(bib, "de", "Geschuetzte_Tags.txt")          # Schritt 236: Ordner je Tag-Sprache
    check("Geschuetzte_Tags.txt wird angelegt (leer)", os.path.isfile(pfad) and not ft_bibliotheken.geschuetzte_tags())
    check("Standard: Schutzliste aktiv", ALT["SCHUTZLISTE_AKTIV"] is True)
    check("Tag schützen trägt ein", ft_bibliotheken.setze_schutz(bib, "Firmenfeier") and
          "firmenfeier" in ft_bibliotheken.geschuetzte_tags())
    check("Doppelt schützen ändert nichts", not ft_bibliotheken.setze_schutz(bib, "firmenfeier"))
    ft_bibliotheken.setze_schutz(bib, "Vereine/*")
    _, _, info = ft_bibliotheken.lade_bibliotheken(bib)
    check("Nach dem Neuladen: 2 Einträge", info["geschuetzt"] == 2 and
          ft_bibliotheken.geschuetzte_tags() == {"firmenfeier", "vereine/*"}, ft_bibliotheken.geschuetzte_tags())
    E.GESCHUETZTE_TAGS = {"messe"}
    check("Feld kommt dazu", "messe" in ft_bibliotheken.geschuetzte_tags())
    E.GESCHUETZTE_TAGS = set()

    print("2) „ALLE vorhandenen Tags ersetzen“")
    E.ALLE_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN, E.KI_TAGS_ERSETZEN = True, True, True
    E.SCHUTZLISTE_AKTIV = True
    plan = ft_tags.plane_tags(meta, ["Wiese"], kontext, "a.jpg")
    s, tl = plan["subject"], plan["tagslist"] or []
    check("Geschützter Tag bleibt", "Firmenfeier" in s, s)
    check("Tag im geschützten Zweig bleibt (Vereine/*)", "Vereine/Feuerwehr" in tl, tl)
    check("… auch als Schlagwort „Feuerwehr“", "Feuerwehr" in s, s)
    check("Ungeschützter Tag fällt weg", "Baum" not in s, s)
    check("Person bleibt, KI-Tag dazu", "Anna Muster" in s and "Wiese" in s, s)
    check("Hinweis „geschützt“ nennt Firmenfeier", "Firmenfeier" in plan["geschuetzt"], plan["geschuetzt"])
    check("Lightroom-Hierarchie: geschützter Zweig bleibt", "Vereine|Feuerwehr" in (plan["hierarchicalsubject"] or []),
          plan["hierarchicalsubject"])
    E.SCHUTZLISTE_AKTIV = False
    plan = ft_tags.plane_tags(meta, ["Wiese"], kontext, "a.jpg")
    check("Häkchen aus: Verhalten wie früher (Firmenfeier weg)", "Firmenfeier" not in plan["subject"]
          and not plan["geschuetzt"], plan["subject"])
    E.SCHUTZLISTE_AKTIV = True

    print("3) „Frühere KI-Tags ersetzen“")
    E.ALLE_TAGS_ERSETZEN = False
    k2 = {"protokoll": {"a.jpg": {"subject": ["Firmenfeier", "Baum"], "tagslist": ["Firmenfeier", "KI-Tags/Baum"],
                                  "status": "done"}}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
    plan = ft_tags.plane_tags(meta, ["Wiese"], k2, "a.jpg")
    check("Früherer KI-Tag auf der Schutzliste bleibt", "Firmenfeier" in plan["subject"]
          and "Firmenfeier" in (plan["tagslist"] or []), (plan["subject"], plan["tagslist"]))
    check("Anderer früherer KI-Tag wird ersetzt", "Baum" not in plan["subject"], plan["subject"])

    print("4) „Unerwünschte auch aus vorhandenen Tags“")
    E.UNERWUENSCHTE_AUS_VORHANDENEN = True
    E.UNERWUENSCHTE_TAGS = {"firmenfeier", "baum"}
    plan = ft_tags.plane_tags(meta, ["Wiese"], kontext, "a.jpg")
    check("Geschützt schlägt unerwünscht", "Firmenfeier" in plan["subject"] and "Baum" not in plan["subject"],
          plan["subject"])

    print("5) Hilfsfunktionen")
    sch = {"firmenfeier", "vereine/*"}
    check("Zweig schützt nur darunter", ft_tags.pfad_geschuetzt("Vereine/Feuerwehr", "/", sch)
          and not ft_tags.pfad_geschuetzt("Vereine", "/", sch) and ft_tags.pfad_geschuetzt("Vereine|Musik", "|", sch))
    check("Blatt geschützt", ft_tags.pfad_geschuetzt("Feste/Firmenfeier", "/", sch))
    check("Schutz aufheben schaltet ab", ft_bibliotheken.setze_schutz(bib, "Firmenfeier", False)
          and "firmenfeier" not in ft_bibliotheken.geschuetzte_tags() and "# Firmenfeier" in open(pfad, encoding="utf-8").read())
finally:
    for k, v in ALT.items():
        setattr(E, k, v)
    ft_bibliotheken.lade_bibliotheken(None)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
