# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 389: externe Prüfung (Gemini, 15.12.2026, Paket 2 „KI, Medien, Gesichter, Tiere, Alben, Nacharbeiten, Tags“)
# - die bestätigten Funde.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, shutil, tempfile, importlib.util, contextlib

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
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)
import ft_einstellungen as E
import ft_gesichter, ft_tiere, ft_nacharbeiten as N, ft_alben, ft_bibliotheken, ft_problemfotos, ft_tageditor, ft_ki
import ft_ort, ft_uebersicht, ft_exiftool
import dateinamen_bereinigen as db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
try:
    print("1) Gesichter: Personen-Tags wie bei den Tieren")
    erfasst = {}
    meta = {"RegionInfo": {"RegionList": [{"Area": {"X": 0.5, "Y": 0.5, "W": 0.2, "H": 0.2, "Unit": "normalized"},
                                           "Name": "Anna", "Type": "Face"}],
                           "AppliedToDimensions": {"W": 100, "H": 100, "Unit": "pixel"}},
            "Orientation": 1, "TagsList": ["people/Anna", "Pflanzen/Rose"],
            "HierarchicalSubject": ["People|Anna"], "Subject": ["Anna", "Rose", "luna"]}
    alt_run, alt_schreibe = ft_exiftool.run_exiftool, ft_exiftool.schreibe_mit_exiftool
    alt_e = (E.PERSONEN_ELTERNTAG, E.SICHERUNG_ERSTELLEN)
    ft_exiftool.run_exiftool = lambda a, **k: types.SimpleNamespace(stdout=json.dumps([meta]), stderr="", returncode=0)
    ft_exiftool.schreibe_mit_exiftool = lambda args, pfad: erfasst.update(args=args)
    E.PERSONEN_ELTERNTAG, E.SICHERUNG_ERSTELLEN = "Familie/Personen", False
    g = {"groesse": (100, 100), "box": __import__("numpy").array([40, 40, 20, 20], dtype=float)}
    try:
        ft_gesichter._schreibe_foto(os.path.join(tmp, "a.jpg"), [(g, "Luna")])
    finally:
        ft_exiftool.run_exiftool, ft_exiftool.schreibe_mit_exiftool = alt_run, alt_schreibe
        E.PERSONEN_ELTERNTAG, E.SICHERUNG_ERSTELLEN = alt_e
    args = erfasst.get("args") or []
    hs = [a for a in args if a.startswith("-XMP-lr:HierarchicalSubject=") and a != "-XMP-lr:HierarchicalSubject="]
    tl = [a for a in args if a.startswith("-XMP:TagsList=") and a != "-XMP:TagsList="]
    su = [a for a in args if a.startswith("-XMP:Subject=") and a != "-XMP:Subject="]
    check("verschachtelter Elterntag in „|“-Feldern mit „|“", "-XMP-lr:HierarchicalSubject=Familie|Personen|Luna" in hs, hs)
    check("alter Name unter „People/…“ entfernt (jeder Personen-Zweig)", not any("Anna" in a for a in tl + hs), (tl, hs))
    check("Sach-Tag „Pflanzen/Rose“ bleibt", "-XMP:TagsList=Pflanzen/Rose" in tl, tl)
    check("„luna“ schon da: kein zweites „Luna“ in Subject", sum(1 for a in su if a.lower().endswith("=luna")) == 1, su)
    erfasst.clear()
    meta["RegionInfo"]["RegionList"][0]["Name"] = "Rose"
    meta["TagsList"] = ["Personen/Rose", "Pflanzen/Rose"]
    meta["Subject"] = ["Rose"]
    ft_exiftool.run_exiftool = lambda a, **k: types.SimpleNamespace(stdout=json.dumps([meta]), stderr="", returncode=0)
    ft_exiftool.schreibe_mit_exiftool = lambda args, pfad: erfasst.update(args=args)
    E.SICHERUNG_ERSTELLEN = False
    try:
        ft_gesichter._schreibe_foto(os.path.join(tmp, "a.jpg"), [(g, "Anna|B")])
    finally:
        ft_exiftool.run_exiftool, ft_exiftool.schreibe_mit_exiftool = alt_run, alt_schreibe
        E.SICHERUNG_ERSTELLEN = alt_e[1]
    args = erfasst.get("args") or []
    check("Person „Rose“ umbenannt: Schlagwort „Rose“ bleibt wegen „Pflanzen/Rose“", "-XMP:Subject=Rose" in args, args)
    check("„|“ im Namen wird im Pfad zu „-“", "-XMP:TagsList=Personen/Anna-B" in args, [a for a in args if "TagsList=" in a])

    print("2) Dateisuche für Gesichter/Tiere: ohne .dtrash, Sicherungsordner, „_“")
    b = os.path.join(tmp, "Bib")
    for rel in ("a.jpg", ".dtrash/x.jpg", "Sich/s.jpg", "U/b.JPG", "_bericht.jpg", "$RECYCLE.BIN/r.jpg"):
        p = os.path.join(b, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b"x")
    alt_s = E.SICHERUNG_ORDNER
    E.SICHERUNG_ORDNER = os.path.join(b, "Sich")
    try:
        gef = sorted(os.path.relpath(p, b) for p in ft_gesichter.bilder_unter(b))
    finally:
        E.SICHERUNG_ORDNER = alt_s
    check("nur a.jpg und U/b.JPG", set(gef) == {"a.jpg", os.path.join("U", "b.JPG")}, gef)
    check("Abbruch liefert None", ft_gesichter.bilder_unter(b, abbruch=lambda: True) is None)

    print("3) Gesichter: entartete Merkmalspunkte")
    try:
        ft_gesichter.ausrichten(None, [[5, 5]] * 5)
        check("ValueError statt Abbruch des ganzen Fotos", False)
    except ValueError:
        check("ValueError statt Abbruch des ganzen Fotos", True)

    print("4) Nacharbeiten: Bildvergleich in Streifen, gleiche Farbart")
    from PIL import Image
    a1, a2, a3 = (os.path.join(tmp, n) for n in ("p1.png", "p2.png", "p3.png"))
    Image.new("RGB", (300, 600), (10, 20, 30)).save(a1)
    Image.new("RGB", (300, 600), (10, 20, 30)).save(a2, compress_level=1)
    Image.new("L", (300, 600), 20).save(a3)
    check("gleiche Bildpunkte trotz anderer Datei", N.vergleiche(a1, a2)["art"] in ("metadaten", "technisch"), N.vergleiche(a1, a2)["art"])
    check("andere Farbart: nicht „gleich“", dict((k, g) for k, g, _ in N.vergleiche(a1, a3)["pruefung"])["bild"] is False)

    print("5) Datum im Namen: nur Tage, die es gibt")
    check("31.02. -> kein Datum", N.name_datum("IMG_20200231_101010.jpg") == "")
    check("29.02.2020 gilt", N.name_datum("IMG_20200229_101010.jpg") == "2020-02-29")
    check("EXIF „2021:02:29“ gilt nicht", db._tag_gibt_es(db._DATUM.match("2021:02:29 10:00:00")) is False)

    print("6) Album-Export: Inhalt statt Größe, ganze Dateien, XMP einmal")
    q = os.path.join(tmp, "Q"); z = os.path.join(tmp, "Z"); os.makedirs(q)
    open(os.path.join(q, "f.jpg"), "wb").write(b"A" * 100)
    open(os.path.join(q, "f.xmp"), "w").write("x")
    erg = ft_alben.album_exportieren([os.path.join(q, "f.jpg")], z, "Test")
    open(os.path.join(q, "f.jpg"), "wb").write(b"B" * 100)            # gleiche Größe, anderer Inhalt
    erg2 = ft_alben.album_exportieren([os.path.join(q, "f.jpg")], z, "Test")
    namen = sorted(os.listdir(erg["ziel"]))
    check("gleich große, andere Datei wird nicht als „schon da“ übersprungen", erg2["kopiert"] == 1 and "f_2.jpg" in namen, (erg2, namen))
    check("keine Zwischendateien liegen", not any(n.endswith(".fotiqueta_tmp") for n in namen), namen)
    check("Begleitdatei nur einmal gezählt", len(ft_alben._begleitdateien(os.path.join(q, "f.jpg"))) == 1)

    print("7) Problemfotos: Nullbyte im Eintrag")
    check("kein Absturz, kein Foto", ft_problemfotos.foto_im_ordner(tmp, "a\0.jpg") is None)

    print("8) Bibliothek: Tag aus einer Komma-Zeile abschalten")
    bo = os.path.join(tmp, "Bib2")
    ft_bibliotheken.schreibe_standard_bibliotheken(bo)
    pfad = ft_bibliotheken.bibliothek_datei(bo, "geschuetzt", ft_bibliotheken.ft_inhalt.sprache())
    with open(pfad, "a", encoding="utf-8") as f:
        f.write("\nFirmenfeier, Messe\n")
    check("abgeschaltet", ft_bibliotheken.setze_schutz(bo, "Messe", schuetzen=False) is True)
    eintraege = ft_bibliotheken._lies_bibliothek(pfad)[0]
    check("Messe aus, Firmenfeier bleibt geschützt", "messe" not in eintraege and "firmenfeier" in eintraege, sorted(eintraege)[:20])

    print("9) Tag-Editor: Protokoll ohne Pfade gelöschter fester Tags")
    neu = ft_tageditor.editor_neuer_eintrag({"feste": ["Fest", "Weg"], "feste_tl": ["Fest", "Ordner/Weg"]}, {"tags": ["Fest"]})
    check("feste_tl folgt feste", neu["feste"] == ["Fest"] and neu["feste_tl"] == ["Fest"], neu)

    print("10) KI: transparente PNG auf Weiß")
    pp = os.path.join(tmp, "t.png")
    Image.new("RGBA", (40, 40), (0, 0, 0, 0)).save(pp)
    import base64
    alt_m = E.MAX_BILDSEITE
    E.MAX_BILDSEITE = 0
    try:
        bild = Image.open(io.BytesIO(base64.b64decode(ft_ki.bild_zu_base64(pp)))).convert("RGB")
    finally:
        E.MAX_BILDSEITE = alt_m
    check("Hintergrund weiß statt schwarz", min(bild.getpixel((20, 20))) > 240, bild.getpixel((20, 20)))

    print("11) OSM: nur die Restzeit warten")
    check("Abstand mit Zeitstempel", hasattr(ft_ort, "_letzte_anfrage") and ft_ort.OSM_ABSTAND >= 1.0)

    print("12) HTML: kein leerer Verweis")
    check("ohne Ziel reiner Text", ft_uebersicht._a("", "x") == "x" and ft_uebersicht._a("a.jpg", "x") == '<a href="a.jpg">x</a>')
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
