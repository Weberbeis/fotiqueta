# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 388: externe Prüfung (Gemini, 15.12.2026, Paket 1 „Kern & Datenintegrität“) - die bestätigten Funde.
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
import ft_alben, ft_tags, ft_protokoll, ft_zahlen, ft_exiftool
import foto_backups as fb
import dateinamen_bereinigen as db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
try:
    print("1) Sicherungen: Server des Bilderordners der Seite gilt als bekannt (NAS vor dem ersten Lauf)")
    alt = (E.BILD_ORDNER, E.SICHERUNG_ORDNER)
    E.BILD_ORDNER, E.SICHERUNG_ORDNER = os.path.join(tmp, "Bilder"), os.path.join(tmp, "Sich")
    if os.name == "nt":                     # Netzwerkpfade (\\Server) gibt es nur unter Windows
        check("fremder Server ohne Angabe: nicht nachsehen", fb.darf_nachsehen(r"\\NAS\Fotos\a.jpg") is False)
        check("mit bild_ordner auf demselben Server: nachsehen", fb.darf_nachsehen(r"\\NAS\Fotos\a.jpg", None, r"\\NAS\Fotos"))
        check("anderer Server bleibt gesperrt", fb.darf_nachsehen(r"\\BOESE\x\a.jpg", None, r"\\NAS\Fotos") is False)
    import inspect
    check("wiederherstellen/laeufe_zuruecknehmen nehmen die Ordner der Seite an",
          "bild_ordner" in inspect.signature(fb.wiederherstellen).parameters
          and "sicherungs_ordner" in inspect.signature(fb.wiederherstellen).parameters
          and "bild_ordner" in inspect.signature(fb.laeufe_zuruecknehmen).parameters)
    E.BILD_ORDNER, E.SICHERUNG_ORDNER = alt

    print("2) Album aus LastKeywordXMP/CatalogSets entfernen (kein „Zombie-Album“)")
    meta = {"Subject": ["Urlaub", "Venezuela"], "TagsList": ["Album/Venezuela", "Urlaub"],
            "HierarchicalSubject": ["Album|Venezuela", "Urlaub"], "LastKeywordXMP": ["Album/Venezuela", "Urlaub"],
            "CatalogSets": ["Album|Venezuela"]}
    plan = {"subject": ["Urlaub", "Venezuela"], "tagslist": None, "hierarchicalsubject": None}
    ft_alben.plan_ergaenzen(plan, meta, [], weg=["Venezuela"])
    check("auch aus LastKeywordXMP und CatalogSets heraus",
          plan.get("lastkeywordxmp") == ["Urlaub"] and plan.get("catalogsets") == [], plan)
    meta2 = {"Subject": ["Urlaub"], "TagsList": ["Urlaub"]}
    plan2 = {"subject": ["Urlaub"], "tagslist": None, "hierarchicalsubject": None}
    ft_alben.plan_ergaenzen(plan2, meta2, ["Neu"])
    check("Felder, die das Foto nicht hat, werden nicht angelegt", "lastkeywordxmp" not in plan2 and "catalogsets" not in plan2, plan2)
    m3 = dict(meta, SourceFile="a.png")
    p3 = {"subject": ["Urlaub", "Venezuela"], "tagslist": meta["TagsList"], "hierarchicalsubject": meta["HierarchicalSubject"],
          "lastkeywordxmp": ["Urlaub"]}
    check("„unverändert“ sieht die Änderung in LastKeywordXMP", ft_tags.ist_unveraendert(p3, m3, "", "x", None, "Ja") is False)
    args = {}
    ft.SICHERUNG_ERSTELLEN = False
    alt_run = ft_exiftool.run_exiftool
    ft_exiftool.run_exiftool = lambda a, **k: args.update(a=a) or types.SimpleNamespace(stdout="1 image files updated",
                                                                                      stderr="", returncode=0)
    try:
        ft_exiftool.schreibe_metadaten(os.path.join(tmp, "a.jpg"), "", dict(plan, tagslist=["Urlaub"]), "x", None)
    except Exception as ex:
        args.setdefault("fehler", ex)
    finally:
        ft_exiftool.run_exiftool = alt_run
    a = args.get("a") or []
    check("ExifTool schreibt LastKeywordXMP und CatalogSets", "-XMP-microsoft:LastKeywordXMP=" in a
          and "-XMP-microsoft:LastKeywordXMP=Urlaub" in a and "-XMP-mediapro:CatalogSets=" in a, args)
    check("Einlesen im KI-Lauf fragt beide Felder ab",
          "-XMP-microsoft:LastKeywordXMP" in open(ft_exiftool.__file__, encoding="utf-8").read().split("def lese_alle_metadaten")[1][:1500])

    print("3) KI-Protokoll behält stehen gebliebene KI-Pfade (TagsList nicht ergänzen)")
    alt_e = (ft.KI_TAGS_ERSETZEN, ft.DIGIKAM_TAGSLIST_ERGAENZEN, ft.DIGIKAM_KI_ELTERNTAG)
    ft.KI_TAGS_ERSETZEN, ft.DIGIKAM_TAGSLIST_ERGAENZEN, ft.DIGIKAM_KI_ELTERNTAG = True, False, "KI-Tags"
    kontext = {"protokoll": {"a.jpg": {"subject": ["Fuchs"], "tagslist": ["KI-Tags/Fuchs"]}}, "alt_csv": {}, "hierarchie": {}}
    meta = {"Subject": ["Urlaub", "Fuchs"], "TagsList": ["Reisen/Urlaub", "KI-Tags/Fuchs"]}
    plan = ft.plane_tags(meta, ["Fuchs", "Igel"], kontext, "a.jpg", feste=["Fest"])
    eintrag = ft_protokoll.endgueltiger_eintrag(["Fuchs"], ["KI-Tags/Fuchs"], plan)
    check("Pfad bleibt in der TagsList und im Protokoll als KI-Pfad", "KI-Tags/Fuchs" in plan["tagslist"]
          and eintrag["tagslist"] == ["KI-Tags/Fuchs"], (plan["tagslist"], eintrag))
    check("nicht als „entfernt“ angezeigt, nicht als „neu“", "KI-Tags/Fuchs" not in plan["entfernt"]
          and plan["ki_tagslist"] == [], plan)
    ft.KI_TAGS_ERSETZEN, ft.DIGIKAM_TAGSLIST_ERGAENZEN, ft.DIGIKAM_KI_ELTERNTAG = alt_e

    print("4) Zurücknehmen: gesperrte lauf.json bricht nicht alles ab")
    gerufen = []
    alt_m = fb.markiere_zurueckgenommen
    fb.markiere_zurueckgenommen = lambda o: (gerufen.append(o), (_ for _ in ()).throw(PermissionError("gesperrt")))[1]
    sich = os.path.join(tmp, "S2")
    for lid in ("2026-01-01_10-00-00", "2026-01-02_10-00-00"):
        o = os.path.join(fb.laeufe_basis(sich), lid); os.makedirs(o)
        json.dump({"id": lid, "start": lid, "ende": lid}, open(os.path.join(o, "lauf.json"), "w"))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = fb.laeufe_zuruecknehmen(sich, ["2026-01-01_10-00-00", "2026-01-02_10-00-00"])
        check("beide Läufe versucht, Fehler gezählt statt Absturz", len(gerufen) == 2 and r[1] == 2, (gerufen, r))
    except Exception as ex:
        check("beide Läufe versucht, Fehler gezählt statt Absturz", False, ex)
    finally:
        fb.markiere_zurueckgenommen = alt_m

    print("5) ersetze_sicher: Inhalt vor dem Ersetzen auf der Platte; markiere_zurueckgenommen nutzt es")
    t, z = os.path.join(tmp, "x.tmp"), os.path.join(tmp, "x.json")
    open(t, "w").write("{}")
    ft_zahlen.ersetze_sicher(t, z)
    check("ersetzt", os.path.isfile(z) and not os.path.exists(t))
    check("markiere_zurueckgenommen über ersetze_sicher", "ft_zahlen.ersetze_sicher" in
          open(fb.__file__, encoding="utf-8").read().split("def markiere_zurueckgenommen")[1].split("def ")[0])

    print("6) verschiebe_sicher: Kopie zurück auch bei anderem Fehler als „gesperrt“")
    q, ziel = os.path.join(tmp, "q.jpg"), os.path.join(tmp, "anders", "q.jpg")
    os.makedirs(os.path.dirname(ziel)); open(q, "wb").write(b"Q" * 100)
    alt_b, alt_r = db.benenne_sicher, os.remove
    db.benenne_sicher = lambda a, n: (_ for _ in ()).throw(OSError(18, "Laufwerk"))
    alt_anders = db._anderes_laufwerk
    db._anderes_laufwerk = lambda e: True

    def entferne(p):
        if os.path.abspath(p) == os.path.abspath(q):
            raise OSError(5, "E/A-Fehler")
        alt_r(p)
    os.remove = entferne
    try:
        db.verschiebe_sicher(q, ziel)
        check("Fehler wird gemeldet", False)
    except OSError:
        check("Fehler wird gemeldet", True)
    finally:
        os.remove, db.benenne_sicher, db._anderes_laufwerk = alt_r, alt_b, alt_anders
    check("Quelle bleibt, Kopie am Ziel wieder entfernt (nie doppelt)", os.path.isfile(q) and not os.path.exists(ziel))

    print("7) CSV: Rechenausdrücke gelten als Formel, Zahlen/GPS nicht")
    for v, soll in (("-12.3, -45.6", "-12.3, -45.6"), ("12,5", "12,5"), ("-10+20", "'-10+20"), ("+1+1", "'+1+1")):
        check(f"„{v}“", ft_zahlen._schuetze_text(v) == soll and ft_zahlen._entschuetze_text(ft_zahlen._schuetze_text(v)) == v,
              ft_zahlen._schuetze_text(v))

    print("8) Vergleichs-CSV gesperrt: Ausweichname auch bei „.csv“ im Ordnernamen")
    kern = open(SKRIPT, encoding="utf-8").read()
    check("Ausweichname über splitext", 'os.path.splitext(pfad)[0] + f"_{datetime.now()' in kern
          and 'pfad.replace(".csv"' not in kern)

    print("9) Beenden wartet auf schreibende Fenster-Threads")
    g = open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8").read()
    check("programm_beenden wartet auf „fotiqueta_schreibt…“", "SCHREIB_THREAD" in g and "t.join(timeout=" in g)
    for datei, name in (("gui_alben.py", "fotiqueta_schreibt_alben"), ("gui_tageditor.py", "fotiqueta_schreibt_verzeichnis"),
                        ("gui_uebersicht.py", "fotiqueta_schreibt_uebersicht")):
        check(f"{datei}: Thread benannt", name in open(os.path.join(paket, datei), encoding="utf-8").read())
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
