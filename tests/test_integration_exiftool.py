# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
"""
INTEGRATIONSTEST mit ECHTEM ExifTool (läuft auf deinem PC).

Erzeugt eigene kleine Testbilder (JPEG, PNG, WebP) in einem Temp-Ordner, lässt das Skript sie taggen und liest
danach mit ExifTool zurück, was WIRKLICH in den Dateien steht. LM Studio wird nicht gebraucht: die KI-Antwort ist
fest vorgegeben. Deine echten Fotos werden nicht angefasst.

Geprüft wird: Schlagwörter (XMP/IPTC), Komma-Tags, digiKam-TagsList, Lightroom-HierarchicalSubject, Personen,
Beschreibung, Marker (nur einmal), Dateidatum (-P), Sicherung, "Unverändert" beim zweiten Lauf, Ersetzen der
KI-Tags beim dritten Lauf, Vergleichsmodus ohne Änderung, Schreibfehler bei schreibgeschützter Datei.

Braucht: ExifTool (im PATH oder Umgebungsvariable FOTIQUETA_EXIFTOOL) und Pillow. Fehlt etwas: übersprungen.
"""
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, glob, json, time, stat, shutil, hashlib, tempfile, subprocess, importlib.util, contextlib


def ueberspringen(grund):
    print(f"ÜBERSPRUNGEN: {grund}")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)


EXIFTOOL = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool")
if not EXIFTOOL:
    ueberspringen("ExifTool nicht gefunden (nicht im PATH). Siehe Anleitung, Schritt 3.")
try:
    from PIL import Image
except ImportError:
    ueberspringen("Pillow ist nicht installiert (python -m pip install pillow).")

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:                      # nur fehlende Pakete durch Attrappen ersetzen
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)
ft.PROBLEMBILDER_UEBERSPRINGEN = False   # Testbilder sind einfarbig - Bildprüfung testet test_v26_bildpruefung.py
ft.GLEICHES_MODELL_UEBERSPRINGEN = False   # diese Tests taggen absichtlich mehrfach mit demselben Test-Modell
ft.EXIFTOOL = EXIFTOOL

try:
    version = subprocess.run([EXIFTOOL, "-ver"], capture_output=True, text=True, timeout=60).stdout.strip()
except Exception as e:
    ueberspringen(f"ExifTool startet nicht ({e}).")
print(f"ExifTool: {EXIFTOOL} (Version {version})")

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def info(text):
    print(f"  INFO  {text}")

MARKER = ft.MARKER
TAGS_LESEN = ["-XMP:Subject", "-IPTC:Keywords", "-XMP:TagsList", "-XMP-lr:HierarchicalSubject", "-XMP:Description",
              "-XMP-xmpMM:HistorySoftwareAgent", "-XMP:PersonInImage"]

def lies(pfad):
    """Was steht wirklich in der Datei? (über das Skript selbst: UTF-8-Argumentdatei)"""
    res = ft.run_exiftool(["-j"] + TAGS_LESEN + [pfad])
    try:
        return json.loads(res.stdout)[0]
    except Exception:
        return {"_fehler": (res.stdout or "") + (res.stderr or "")}

L = lambda m, k: set(ft.als_liste(m.get(k)))
hash_von = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

def letzter_bericht(ordner, art="Auswertung"):
    d = sorted(glob.glob(os.path.join(ordner, f"_Tagging_{art}_*.csv")), key=os.path.getmtime)
    if not d:
        return {}
    return {z["Dateiname"]: z for z in csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";")}

def entferne(pfad):
    def schreibbar_machen(funktion, p, _):
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD); funktion(p)
    shutil.rmtree(pfad, onerror=schreibbar_machen)

# ----------------------------------------------------------------------------------------------------------------
# Schritt 150: Name bewusst lang - der Langpfad-Test unten braucht einen Sicherungspfad über 260 Zeichen (hing vorher
# zufällig an der Länge des Programmnamens: mit „Fotiqueta“ statt „Foto_tagger“ nur noch 256 Zeichen)
basis = tempfile.mkdtemp(prefix="Fotiqueta_Integrationstest_mit_langem_Pfad_")
bilder = os.path.join(basis, "Bilder"); os.makedirs(os.path.join(bilder, "2026"))
sicherung = os.path.join(basis, "Sicherung")
jpg, png, webp = (os.path.join(bilder, "2026", n) for n in ("test.jpg", "test.png", "test.webp"))
try:
    Image.new("RGB", (320, 240), (200, 60, 40)).save(jpg, "JPEG", quality=90)
    Image.new("RGB", (320, 240), (40, 160, 60)).save(png, "PNG")
    try:
        Image.new("RGB", (320, 240), (40, 60, 200)).save(webp, "WEBP")
    except Exception as e:
        info(f"WebP kann Pillow hier nicht schreiben ({e}) - WebP-Prüfungen entfallen")
        webp = None
    alle = [p for p in (jpg, png, webp) if p]

    # Vorhandene eigene Tags wie aus digiKam/Lightroom (nur im JPEG)
    res = ft.run_exiftool(["-overwrite_original", "-charset", "iptc=UTF8", "-codedcharacterset=utf8",
                           "-XMP:Subject=Urlaub2020", "-XMP:Subject=Müller, Anna",
                           "-IPTC:Keywords=Urlaub2020", "-IPTC:Keywords=Müller, Anna",
                           "-XMP:TagsList=Reisen/Urlaub2020", "-XMP-lr:HierarchicalSubject=Reisen|Urlaub2020",
                           "-XMP:PersonInImage=Anna Beispiel", jpg])
    check("Vorbereitung: eigene Tags ins JPEG geschrieben", "1 image files updated" in (res.stdout or ""), res.stdout + res.stderr)
    zeitpunkt = time.mktime((2020, 6, 1, 12, 0, 0, 0, 0, -1))
    for p in alle:
        os.utime(p, (zeitpunkt, zeitpunkt))
    original = {p: hash_von(p) for p in alle}

    ft.BILD_ORDNER = bilder
    ft.SICHERUNG_ERSTELLEN = True; ft.SICHERUNG_ORDNER = sicherung
    ft.GPS_ZU_ORT_AUFLOESEN = False; ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False; ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = False; ft.PROBELAUF_ANZAHL = 0
    ft.KI_TAGS_ERSETZEN = True; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True; ft.DIGIKAM_KI_ELTERNTAG = "KI-Tags"
    ft.SPERR_DATEI = os.path.join(basis, "test.lock")
    ft.waehle_modell = lambda: "test-modell"

    def lauf(beschreibung, tags, vergleich=False):
        ft.NUR_VERGLEICHEN = vergleich
        ft.analysiere_bild = lambda *a: (beschreibung, list(tags))
        time.sleep(1.1)                            # eigener Zeitstempel für den CSV-Bericht
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ft.main()
        return out.getvalue()

    # ------------------------------------------------------------------------------------------------------------
    print("1) Erster Lauf: taggen")
    out = lauf("Ein Testbild.", ["Igel", "Laub", "Garten"])
    bericht = letzter_bericht(bilder)
    for p in alle:
        check(f"{os.path.basename(p)}: Status Aktualisiert", bericht.get(os.path.basename(p), {}).get("Status") == "Aktualisiert",
              bericht.get(os.path.basename(p), {}).get("Status") or out[-300:])
    m = lies(jpg)
    check("JPEG: Schlagwörter (XMP) = eigene + KI", L(m, "Subject") == {"Urlaub2020", "Müller, Anna", "Igel", "Laub", "Garten"}, m.get("Subject"))
    check("JPEG: 'Müller, Anna' ist EIN Tag geblieben", "Müller, Anna" in L(m, "Subject") and "Anna" not in L(m, "Subject"))
    check("JPEG: IPTC-Keywords = dieselben Tags", L(m, "Keywords") == L(m, "Subject"), m.get("Keywords"))
    check("JPEG: digiKam-TagsList mit KI-Tags/...", L(m, "TagsList") == {"Reisen/Urlaub2020", "KI-Tags/Igel", "KI-Tags/Laub", "KI-Tags/Garten"}, m.get("TagsList"))
    check("JPEG: Lightroom-Hierarchie mit '|'", L(m, "HierarchicalSubject") == {"Reisen|Urlaub2020", "KI-Tags|Igel", "KI-Tags|Laub", "KI-Tags|Garten"}, m.get("HierarchicalSubject"))
    check("JPEG: Person unangetastet", L(m, "PersonInImage") == {"Anna Beispiel"}, m.get("PersonInImage"))
    check("JPEG: Beschreibung geschrieben", m.get("Description") == "Ein Testbild.", m.get("Description"))
    check("JPEG: Marker genau einmal", ft.als_liste(m.get("HistorySoftwareAgent")).count(MARKER) == 1, m.get("HistorySoftwareAgent"))
    for p in [x for x in (png, webp) if x]:
        mp = lies(p)
        check(f"{os.path.basename(p)}: Schlagwörter (XMP) = KI-Tags", L(mp, "Subject") == {"Igel", "Laub", "Garten"}, mp.get("Subject"))
        check(f"{os.path.basename(p)}: Marker genau einmal", ft.als_liste(mp.get("HistorySoftwareAgent")).count(MARKER) == 1, mp.get("HistorySoftwareAgent"))
    if webp:
        check("webp: kein IPTC geschrieben", not lies(webp).get("Keywords"), lies(webp).get("Keywords"))
    info(f"png: IPTC-Keywords in der Datei = {lies(png).get('Keywords')!r}")
    for p in alle:
        check(f"{os.path.basename(p)}: Dateidatum erhalten (-P)", abs(os.path.getmtime(p) - zeitpunkt) < 2,
              time.ctime(os.path.getmtime(p)))
    sys.path.insert(0, os.path.dirname(os.path.abspath(SKRIPT)))
    import foto_backups as fb
    laeufe1 = fb.alle_laeufe(sicherung)
    check("Lauf-Sicherung: genau ein Lauf angelegt", len(laeufe1) == 1, [k["id"] for k, o, b in laeufe1])
    lauf1_id = laeufe1[0][0]["id"] if laeufe1 else ""
    for p in alle:
        ziel = ft.lang_pfad(ft.sicherungs_ziel(p, os.path.join(sicherung, ft.LAEUFE_ORDNER, lauf1_id)))
        check(f"{os.path.basename(p)}: Lauf-Sicherung = Original vor dem Lauf", os.path.exists(ziel) and hash_von(ziel) == original[p])
    check("Keine zusätzliche Einmal-Sicherung (kein doppelter Speicher)",
          not os.path.exists(ft.lang_pfad(ft.sicherungs_ziel(jpg))))
    check("Pfad der Lauf-Sicherung ist hier länger als 260 Zeichen (Langpfad-Test)",
          len(ft.sicherungs_ziel(jpg, os.path.join(sicherung, ft.LAEUFE_ORDNER, lauf1_id))) > 260 or
          len(tempfile.gettempdir()) < 40, len(ft.sicherungs_ziel(jpg, os.path.join(sicherung, ft.LAEUFE_ORDNER, lauf1_id))))
    stand_nach_lauf1 = {p: hash_von(p) for p in alle}
    protokoll_pfad = os.path.join(bilder, ft.KI_PROTOKOLL_DATEI)
    protokoll_nach_lauf1 = json.load(open(protokoll_pfad, encoding="utf-8"))

    # ------------------------------------------------------------------------------------------------------------
    print("2) Zweiter Lauf mit derselben KI-Antwort: nichts darf geschrieben werden")
    stand = {p: hash_von(p) for p in alle}
    out = lauf("Ein Testbild.", ["Igel", "Laub", "Garten"])
    bericht = letzter_bericht(bilder)
    for p in alle:
        st = bericht.get(os.path.basename(p), {}).get("Status")
        hinweis = " (PNG-Metadaten werden bei jedem Lauf neu geschrieben - bitte melden)" if p == png else ""
        check(f"{os.path.basename(p)}: Status Unverändert{hinweis}", st == "Unverändert", st)
        check(f"{os.path.basename(p)}: Datei Byte für Byte gleich", hash_von(p) == stand[p])

    # ------------------------------------------------------------------------------------------------------------
    print("3) Dritter Lauf mit anderer KI-Antwort: nur die KI-Tags werden ersetzt")
    out = lauf("Ein anderes Bild.", ["Katze", "Sofa", "Decke"])
    m = lies(jpg)
    check("JPEG: alte KI-Tags ersetzt, eigene bleiben", L(m, "Subject") == {"Urlaub2020", "Müller, Anna", "Katze", "Sofa", "Decke"}, m.get("Subject"))
    check("JPEG: IPTC-Keywords ebenso", L(m, "Keywords") == L(m, "Subject"), m.get("Keywords"))
    check("JPEG: TagsList ersetzt", L(m, "TagsList") == {"Reisen/Urlaub2020", "KI-Tags/Katze", "KI-Tags/Sofa", "KI-Tags/Decke"}, m.get("TagsList"))
    check("JPEG: Hierarchie ersetzt", L(m, "HierarchicalSubject") == {"Reisen|Urlaub2020", "KI-Tags|Katze", "KI-Tags|Sofa", "KI-Tags|Decke"}, m.get("HierarchicalSubject"))
    check("JPEG: vorhandene Beschreibung nicht überschrieben", m.get("Description") == "Ein Testbild.", m.get("Description"))
    check("JPEG: Person weiterhin unangetastet", L(m, "PersonInImage") == {"Anna Beispiel"})
    for p in alle:
        mp = lies(p)
        check(f"{os.path.basename(p)}: Marker weiterhin genau einmal", ft.als_liste(mp.get("HistorySoftwareAgent")).count(MARKER) == 1, mp.get("HistorySoftwareAgent"))
        check(f"{os.path.basename(p)}: Dateidatum weiterhin erhalten", abs(os.path.getmtime(p) - zeitpunkt) < 2)
    laeufe3 = fb.alle_laeufe(sicherung)
    check("Zweiter Lauf (unverändert) legte keinen Lauf-Ordner an, dritter schon", len(laeufe3) == 2,
          [k["id"] for k, o, b in laeufe3])
    lauf3_id = laeufe3[-1][0]["id"] if len(laeufe3) == 2 else ""
    for p in alle:
        z3 = ft.lang_pfad(ft.sicherungs_ziel(p, os.path.join(sicherung, ft.LAEUFE_ORDNER, lauf3_id)))
        check(f"{os.path.basename(p)}: Sicherung des 3. Laufs = Stand nach Lauf 1", os.path.exists(z3) and hash_von(z3) == stand_nach_lauf1[p])
    check("Erster Lauf enthält die Originale aller Fotos", fb.enthaelt_originale(sicherung, lauf1_id) == len(alle))
    check("Lauf 1 kann nicht vor Lauf 3 zurückgenommen werden",
          fb.spaetere_laeufe_mit_denselben_fotos(sicherung, lauf1_id) == [lauf3_id])

    # ------------------------------------------------------------------------------------------------------------
    print("4) Vergleichsmodus: Bilder bleiben unverändert")
    stand = {p: hash_von(p) for p in alle}
    out = lauf("Vergleich.", ["Rose", "Beet", "Sonne"], vergleich=True)
    for p in alle:
        check(f"{os.path.basename(p)}: unverändert", hash_von(p) == stand[p])
    check("Vergleichsübersicht angelegt", os.path.exists(os.path.join(bilder, ft.VERGLEICH_DATEI)))
    check("Vergleichsmodus legt keinen Lauf-Ordner an", len(fb.alle_laeufe(sicherung)) == 2)
    ft.NUR_VERGLEICHEN = False

    # ------------------------------------------------------------------------------------------------------------
    print("4a) Gleiches Modell überspringen (Schalter an)")
    ft.GLEICHES_MODELL_UEBERSPRINGEN = True
    stand = {p: hash_von(p) for p in alle}
    laeufe_vorher = len(fb.alle_laeufe(sicherung))
    out = lauf("Noch eine Fassung.", ["Maus", "Keller", "Tisch"])
    bericht = letzter_bericht(bilder)
    for p in alle:
        st = bericht.get(os.path.basename(p), {}).get("Status", "")
        check(f"{os.path.basename(p)}: übersprungen (schon mit diesem Modell)", st.startswith("Übersprungen (schon mit"), st)
        check(f"{os.path.basename(p)}: Datei unverändert", hash_von(p) == stand[p])
    check("Kein neuer Lauf-Ordner", len(fb.alle_laeufe(sicherung)) == laeufe_vorher)
    ft.waehle_modell = lambda: "besseres-modell"
    out = lauf("Noch eine Fassung.", ["Maus", "Keller", "Tisch"])
    m = lies(jpg)
    check("Neues Modell taggt neu (KI-Tags ersetzt)", {"Maus", "Keller", "Tisch"} <= L(m, "Subject")
          and "Katze" not in L(m, "Subject"), m.get("Subject"))
    prot = json.load(open(protokoll_pfad, encoding="utf-8"))
    check("Protokoll merkt sich das neue Modell", all(v.get("modell") == "besseres-modell" for v in prot.values()), prot)
    # diesen Lauf wieder zurücknehmen, damit die folgenden Prüfungen den Stand nach Lauf 3 vorfinden
    neuester = fb.alle_laeufe(sicherung)[-1][0]["id"]
    with contextlib.redirect_stdout(io.StringIO()):
        fb.laeufe_zuruecknehmen(sicherung, [neuester])
        fb.laeufe_loeschen(sicherung, [neuester], endgueltig=True)
    check("Stand nach Lauf 3 wiederhergestellt", all(hash_von(p) == stand[p] for p in alle))
    ft.waehle_modell = lambda: "test-modell"
    ft.GLEICHES_MODELL_UEBERSPRINGEN = False

    # ------------------------------------------------------------------------------------------------------------
    print("4b) Läufe zurücknehmen (echte Dateien, echtes KI-Protokoll)")
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        r = fb.laeufe_zuruecknehmen(sicherung, [lauf1_id])
    check("Lauf 1 allein: abgelehnt, weil Lauf 3 dieselben Fotos änderte", r == (0, 1, 0) and "zuerst" in aus.getvalue(), (r, aus.getvalue()))
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        r = fb.laeufe_zuruecknehmen(sicherung, [lauf3_id])
    check("Lauf 3 zurückgenommen", r == (len(alle), 0, 1), (r, aus.getvalue()[-300:]))
    for p in alle:
        check(f"{os.path.basename(p)}: Stand nach Lauf 1 (Byte für Byte)", hash_von(p) == stand_nach_lauf1[p])
    m = lies(jpg)
    check("JPEG: wieder die KI-Tags aus Lauf 1", L(m, "Subject") == {"Urlaub2020", "Müller, Anna", "Igel", "Laub", "Garten"}, m.get("Subject"))
    prot = json.load(open(protokoll_pfad, encoding="utf-8"))
    check("KI-Protokoll wieder wie nach Lauf 1", {k: v.get("subject") for k, v in prot.items()} ==
          {k: v.get("subject") for k, v in protokoll_nach_lauf1.items()}, prot)
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        r = fb.laeufe_zuruecknehmen(sicherung, [lauf1_id])
    check("Danach Lauf 1 zurückgenommen", r == (len(alle), 0, 1), (r, aus.getvalue()[-300:]))
    for p in alle:
        check(f"{os.path.basename(p)}: wieder Original (Byte für Byte)", hash_von(p) == original[p])
        check(f"{os.path.basename(p)}: Dateidatum wie vorher", abs(os.path.getmtime(p) - zeitpunkt) < 2)
    prot = json.load(open(protokoll_pfad, encoding="utf-8"))
    check("KI-Protokoll: Einträge der Fotos entfernt (vor Lauf 1 gab es keine)",
          not any(k.endswith(("test.jpg", "test.png", "test.webp")) for k in prot), list(prot))
    check("Beide Läufe als zurückgenommen markiert", all(k.get("zurueckgenommen") for k, o, b in fb.alle_laeufe(sicherung)))
    with contextlib.redirect_stdout(io.StringIO()):
        r = fb.laeufe_loeschen(sicherung, [lauf1_id, lauf3_id], endgueltig=True)
    check("Läufe gelöscht", r == (2, 0, False) and fb.alle_laeufe(sicherung) == [], r)

    # ------------------------------------------------------------------------------------------------------------
    print("5) Schreibgeschützte Datei: Fehler wird erkannt, Datei bleibt unverändert")
    if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0:
        info("als Administrator (root) gestartet - Schreibschutz wirkt nicht, Prüfung entfällt")
    else:
        ordner2 = os.path.join(basis, "Schreibschutz"); os.makedirs(ordner2)
        gesperrt = os.path.join(ordner2, "gesperrt.jpg")
        Image.new("RGB", (64, 48), (90, 90, 90)).save(gesperrt, "JPEG")
        os.chmod(gesperrt, stat.S_IREAD)
        vorher = hash_von(gesperrt)
        ft.BILD_ORDNER = ordner2
        out = lauf("x", ["Grau", "Fläche", "Test"])
        st = letzter_bericht(ordner2).get("gesperrt.jpg", {}).get("Status", "")
        check("Status 'Fehler Schreiben'", st.startswith("Fehler Schreiben"), st or out[-300:])
        check("Datei unverändert", hash_von(gesperrt) == vorher)
        # lang_pfad: der Sicherungspfad enthält den Bildpfad noch einmal und wird im Testordner länger als 260 Zeichen
        gesichert = [ft.lang_pfad(os.path.join(o, b["sicherung"])) for k, o, bs in fb.alle_laeufe(sicherung) for b in bs
                     if os.path.normcase(b["original"]) == os.path.normcase(os.path.abspath(gesperrt))]
        check("Lauf-Sicherung bleibt nach Schreibfehler erhalten (Schritt 29)",
              len(gesichert) == 1 and os.path.isfile(gesichert[0]) and hash_von(gesichert[0]) == vorher,
              [(g, os.path.isfile(g), os.path.isfile(g) and hash_von(g) == vorher) for g in gesichert])
        os.chmod(gesperrt, stat.S_IWRITE | stat.S_IREAD)
    print("Schritt 472: Lesen mit -fast (Fotos mit angehängten Daten hinter dem Bild)")
    TE = sys.modules["ft_tageditor"]
    beweg = os.path.join(bilder, "bewegt.jpg")
    Image.new("RGB", (320, 240), (90, 90, 160)).save(beweg, "JPEG", quality=90)
    ft.run_exiftool(["-overwrite_original", "-charset", "iptc=UTF8", "-codedcharacterset=utf8", "-XMP:Subject=Hund",
                     "-IPTC:Keywords=Hund", "-XMP:Description=Ein Hund am Strand", "-XMP:City=Musterdorf",
                     "-GPSLatitude=47.5", "-GPSLatitudeRef=N", "-GPSLongitude=13.2", "-GPSLongitudeRef=E", beweg])
    with open(beweg, "ab") as f:                       # wie ein bewegtes Foto: kurzes „Video“ hinter dem Bild
        f.write(b"\x00\x00\x00\x18ftypmp42" + os.urandom(300000))
    check("Leseargumente mit -fast", TE._editor_args_lesen(False)[0] == "-fast")
    schnell = TE.editor_lies_dateien([beweg])
    alt_args = TE._editor_args_lesen
    TE._editor_args_lesen = lambda m: [a for a in alt_args(m) if a != "-fast"]
    try:
        langsam = TE.editor_lies_dateien([beweg])
    finally:
        TE._editor_args_lesen = alt_args
    a, b = list(schnell.values()), list(langsam.values())
    check("mit und ohne -fast dasselbe gelesen (Tags, Beschreibung, Ort, GPS)", a and a == b, (a, b))
    check("… und die Angaben sind da", a and "Hund" in str(a[0]) and "Musterdorf" in str(a[0])
          and "Ein Hund am Strand" in str(a[0]), a)
finally:
    try:
        entferne(basis)
    except Exception as e:
        info(f"Temp-Ordner konnte nicht gelöscht werden: {basis} ({e})")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
