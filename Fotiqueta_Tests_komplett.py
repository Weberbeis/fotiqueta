"""
Fotiqueta - ALLE Tests in EINER Datei (fuer Upload-Grenzen, z. B. höchstens 10 Dateien je Upload).
Gilt für die Version, die in Fotiqueta_kern.py (VERSION) steht - hier bewusst keine feste Nummer.

Aufruf (im selben Ordner liegen Fotiqueta_kern.py, die Module ft_*.py, Fotiqueta.py, foto_backups.py und
dateinamen_bereinigen.py - sonst fehlen die Tests der Oberfläche und der Sicherungen):
    python Fotiqueta_Tests_komplett.py
oder mit anderem Skript:
    python Fotiqueta_Tests_komplett.py C:\\Pfad\\zu\\Fotiqueta_kern.py

Die Datei enthaelt alle Dateien des Ordners "tests" (alle_tests.py und alle Testdateien, siehe DATEIEN unten)
unveraendert als Text. Beim Start
werden sie in einen temporaeren Ordner geschrieben und mit alle_tests.py ausgefuehrt - Ergebnis wie beim Ordner.
Keine echten Fotos werden veraendert; LM Studio wird nicht gebraucht. Der Integrationstest nutzt ein echtes
ExifTool, falls vorhanden (sonst "uebersprungen").
"""
import os
import sys
import shutil
import tempfile
import subprocess

DATEIEN = {}

# ====================================================================================================
# tests/alle_tests.py
# ====================================================================================================
DATEIEN['alle_tests.py'] = r'''"""
Testpaket fuer Fotiqueta - startet alle Tests und fasst das Ergebnis zusammen.

Aufruf (im Ordner, in dem Fotiqueta_kern.py liegt):
    python tests\\alle_tests.py
oder mit anderem Skript:
    python tests\\alle_tests.py C:\\Pfad\\zu\\Fotiqueta_kern.py

Die Tests brauchen KEIN LM Studio und arbeiten nur in temporaeren Ordnern - echte Fotos werden nie veraendert.
Ausnahme test_integration_exiftool.py: nutzt dein ECHTES ExifTool (und Pillow); fehlt es, wird er uebersprungen.
"""
import os
import re
import sys
import glob
import subprocess

hier = os.path.dirname(os.path.abspath(__file__))
skript = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.abspath(os.path.join(hier, "..", "Fotiqueta_kern.py"))
if not os.path.isfile(skript):
    print(f"Skript nicht gefunden: {skript}\nAufruf: python tests\\alle_tests.py [Pfad\\zu\\Fotiqueta_kern.py]")
    sys.exit(2)

# Eigener Temp-Ordner für die Tests: Die Sperre gegen Doppelstart (Fotiqueta.lock im Temp-Ordner) eines gerade
# laufenden Fotiqueta-Fensters stört die Tests dann nicht - und die Tests stören ihn nicht.
import tempfile
test_temp = tempfile.mkdtemp(prefix="Fotiqueta_Tests_temp_")
# Auch APPDATA umlenken: Tests der Oberfläche schreiben so nie in die echten Einstellungen oder Bibliotheken.
# Python sucht seine Benutzer-Pakete (pip "user installation") unter %APPDATA%\Python. Ist Python für alle Benutzer
# unter "C:\Program Files" installiert (schreibgeschützt), liegen die Pakete NUR dort – deshalb den echten Ordner per
# PYTHONUSERBASE festhalten, bevor APPDATA umgelenkt wird (Schritt 148, Python 3.14). Die Tests lesen dort nur.
import site
umgebung = dict(os.environ, FOTIQUETA_SKRIPT=skript, PYTHONIOENCODING="utf-8", PYTHONUTF8="1",
                TEMP=test_temp, TMP=test_temp, APPDATA=os.path.join(test_temp, "AppData"),
                PYTHONUSERBASE=os.environ.get("PYTHONUSERBASE") or site.getuserbase())
summe_ok = summe_fehler = 0
probleme = []
print(f"Teste: {skript}\n")
for datei in sorted(glob.glob(os.path.join(hier, "test_*.py"))):
    name = os.path.basename(datei)
    try:
        res = subprocess.run([sys.executable, datei], capture_output=True, env=umgebung, timeout=900)
        text = res.stdout.decode("utf-8", "replace") + res.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        text = "Zeitüberschreitung"
    m = re.search(r"(\d+) bestanden, (\d+) fehlgeschlagen", text)
    grund = re.search(r"ÜBERSPRUNGEN: (.*)", text)
    if grund:
        print(f"  {name:<40} übersprungen: {grund.group(1).strip()}")
        continue
    if m:
        ok, fehler = int(m.group(1)), int(m.group(2))
        summe_ok += ok
        summe_fehler += fehler
        print(f"  {name:<40} {ok:>3} bestanden, {fehler} fehlgeschlagen")
        if fehler:
            probleme.append((name, [z for z in text.splitlines() if "FAIL" in z]))
    else:
        summe_fehler += 1
        print(f"  {name:<40} ABGEBROCHEN")
        probleme.append((name, text.strip().splitlines()[-15:]))

print(f"\nGesamt: {summe_ok} bestanden, {summe_fehler} fehlgeschlagen")
for name, zeilen in probleme:
    print(f"\n--- {name} ---")
    print("\n".join(zeilen))
# Schritt 248 (externe Prüfung der Tests): den eigenen Temp-Ordner aufräumen - alle Testdateien legen ihre Ordner darin
# an (TEMP ist umgelenkt). Vorher blieb er bei jedem Lauf liegen (01.12.2026: 163 Ordner, 369 MB). Schlägt ein Test
# fehl, bleibt er zum Nachsehen stehen.
if summe_fehler:
    print(f"\nTestdaten zum Nachsehen: {test_temp}")
else:
    import shutil
    shutil.rmtree(test_temp, ignore_errors=True)
sys.exit(0 if not summe_fehler else 1)
'''

# ====================================================================================================
# tests/test_integration_exiftool.py
# ====================================================================================================
DATEIEN['test_integration_exiftool.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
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
    ft.DATEIDATUM_ERHALTEN = True; ft.UNVERAENDERTE_NICHT_SCHREIBEN = True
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
finally:
    try:
        entferne(basis)
    except Exception as e:
        info(f"Temp-Ordner konnte nicht gelöscht werden: {basis} ({e})")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v07_ki_tags_journal.py
# ====================================================================================================
DATEIEN['test_v07_ki_tags_journal.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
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

print("3b) Personen ohne Gesichtsrahmen (nur People/... in TagsList) und viele Personen pro Bild (Schritt 44)")
ohne_rahmen = {"TagsList": ["People/Erika Musterfrau", "Personen/Max Muster", "person/Kim"],
               "Subject": ["Erika Musterfrau", "Max Muster", "Kim"]}
check("Personen nur unter People/Personen/Person -> nicht getaggt", not ft.hat_sach_tags_oder_beschreibung(ohne_rahmen),
      ft.extrahiere_vorhandene_tags(ohne_rahmen, nur_sach_tags=True))
lr = {"HierarchicalSubject": ["People|Lena"], "Subject": ["Lena"]}
check("Lightroom-Personenzweig People|... -> nicht getaggt", not ft.hat_sach_tags_oder_beschreibung(lr))
gruppe = {"RegionName": ["Anna", "Ben", "Carla", "Dora", "Emil"], "PersonInImage": ["Anna", "Ben", "Carla", "Dora", "Emil"],
          "TagsList": ["People/Anna", "People/Ben", "People/Carla", "People/Dora", "People/Emil", "People/Familie/Fritz",
                       "Natur/Wiese"],
          "Subject": ["Anna", "Ben", "Carla", "Dora", "Emil", "Fritz", "Wiese"]}
check("6 Personen (eine ohne Rahmen, verschachtelt) + Sach-Tag -> nur 'Wiese'",
      ft.extrahiere_vorhandene_tags(gruppe, nur_sach_tags=True) == ["Wiese"], ft.extrahiere_vorhandene_tags(gruppe, nur_sach_tags=True))
check("personennamen_von kennt alle 6", ft.personennamen_von(gruppe) == {"anna", "ben", "carla", "dora", "emil", "fritz"},
      ft.personennamen_von(gruppe))
check("oberster Tag 'Personen' ohne Namen bleibt Sach-Tag", ft.hat_sach_tags_oder_beschreibung({"TagsList": ["Personen"]}))
_vorlage = ft.VORHANDENE_TAGS_ALS_VORLAGE; ft.VORHANDENE_TAGS_ALS_VORLAGE = True
vok = ft.sammle_vokabular_aus_bestand({"a.jpg": ohne_rahmen, "b.jpg": {"TagsList": ["Tiere/Hund"]}})
ft.VORHANDENE_TAGS_ALS_VORLAGE = _vorlage
check("Vorlage-Liste ohne Personen ohne Gesichtsrahmen", vok == ["Hund"], vok)
check("digiKam-Hierarchie ohne Personen", set(ft.sammle_hierarchie({"a.jpg": ohne_rahmen, "b.jpg": {"TagsList": ["Tiere/Hund"]}}))
      == {"hund"}, ft.sammle_hierarchie({"a.jpg": ohne_rahmen}))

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

pp2 = os.path.join(tmp, "Fotiqueta_KI_Tags.json")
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

print("9) Allgemeiner Begriff ersetzt einen alten, genaueren KI-Tag (Schritt 45, Fall aus echtem Lauf)")
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False
ft.OBERBEGRIFFE_WEGLASSEN = True
meta = {"Subject": ["Großglockner"], "Keywords": ["Großglockner"]}
neuer_lauf(meta, ["Berg", "Auto"])
check("Lauf 1: KI-Tag 'Auto' geschrieben", "Auto" in meta["Subject"], meta["Subject"])
z, _ = neuer_lauf(meta, ["Berg", "Schnee", "Fahrzeug"])
check("Lauf 2: alter KI-Tag 'Auto' weg, 'Fahrzeug' bleibt (vorher: beide weg)",
      "Fahrzeug" in meta["Subject"] and "Auto" not in meta["Subject"], (meta["Subject"], z["Hinweis"]))
z, _ = neuer_lauf(meta, ["Berg", "Auto", "Fahrzeug"])
check("Lauf 3: KI nennt beide -> genauerer bleibt, 'Fahrzeug' weggelassen",
      "Auto" in meta["Subject"] and "Fahrzeug" not in meta["Subject"], meta["Subject"])
meta = {"Subject": ["Lkw"], "Keywords": ["Lkw"]}
z, _ = neuer_lauf(meta, ["Fahrzeug", "Straße"])
check("Eigener genauer Tag bleibt Grund zum Weglassen", "Fahrzeug" not in meta["Subject"] and "Lkw" in meta["Subject"],
      meta["Subject"])
meta = {"Subject": ["Auto"], "Keywords": ["Auto"], "TagsList": ["Verkehr/Auto"]}
kx_prot = ft.lade_ki_protokoll(pp2)
kx_prot["img.jpg"] = {"subject": ["Auto"], "tagslist": [], "status": "done"}   # alter KI-Tag, aber auch eigener digiKam-Tag
ft.kompaktiere_ki_protokoll(kx_prot, pp2)
z, _ = neuer_lauf(meta, ["Fahrzeug", "Straße"])
check("Alter KI-Tag, der auch eigener digiKam-Tag ist, bleibt und zählt", "Auto" in meta["Subject"]
      and "Fahrzeug" not in meta["Subject"], meta["Subject"])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v08_ort_unveraendert.py
# ====================================================================================================
DATEIEN['test_v08_ort_unveraendert.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, csv, io, tempfile, importlib.util, contextlib, builtins
from types import SimpleNamespace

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
ORIG_MERKE, ORIG_ORT, ORIG_SLEEP = ft.merke_ki_eintrag, ft.ermittle_ortsdaten, ft.time.sleep

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print(f"  OK   {name}")
    else: fail += 1; print(f"  FAIL {name} {info}")

MARKER = ["ExifTool (Fotiqueta)"]

def szenario():
    """Frisches Verzeichnis + Grundeinstellungen."""
    tmp = tempfile.mkdtemp()
    ft.BILD_ORDNER = tmp
    ft.GPS_ZU_ORT_AUFLOESEN = False
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False
    ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.SICHERUNG_ERSTELLEN = False
    ft.KI_TAGS_ERSETZEN = True
    ft.UNVERAENDERTE_NICHT_SCHREIBEN = True
    ft.merke_ki_eintrag = ORIG_MERKE
    ft.ermittle_ortsdaten = ORIG_ORT
    ft.time.sleep = ORIG_SLEEP
    return tmp, os.path.join(tmp, "Fotiqueta_KI_Tags.json")

def lauf(tmp, pp, meta, ki_tags, ortsdaten=None, protokoll=None, beschreibung="Beschreibung", schreib="ok"):
    aufrufe = []
    ft.analysiere_bild = lambda *a, **k: (beschreibung, list(ki_tags))
    ft.ermittle_ortsdaten = lambda lat, lon: ortsdaten
    def fake(pfad, beschr, plan, vb, od, **_):
        aufrufe.append(plan)
        if schreib == "fehler": raise RuntimeError("x")
        meta["Subject"] = list(plan["subject"]); meta["Keywords"] = ft.iptc_liste(plan["subject"])
        if plan["tagslist"] is not None: meta["TagsList"] = list(plan["tagslist"])
        meta["HistorySoftwareAgent"] = list(MARKER)
        if schreib == "absturz": raise KeyboardInterrupt()
    ft.schreibe_metadaten = fake
    prot = protokoll if protokoll is not None else ft.lade_ki_protokoll(pp)
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": prot, "protokoll_pfad": pp, "alt_csv": {}}
    z = ft.verarbeite_bild(os.path.join(tmp, "img.jpg"), meta, "m", "p", kx, 1, 1)
    return z, kx, aufrufe

stumm = lambda: contextlib.redirect_stdout(io.StringIO())

print("1) Ortstags bleiben erhalten, wenn die Ortsauflösung nichts liefert")
tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020", "Hund", "Wels", "Oberösterreich", "Österreich"],
        "City": "Wels", "State": "Oberösterreich", "Country": "Österreich"}
prot = {"img.jpg": {"subject": ["Hund", "Wels", "Oberösterreich", "Österreich"], "tagslist": []}}
with stumm(): z, kx, _ = lauf(tmp, pp, meta, ["Katze"], ortsdaten=None, protokoll=prot)
check("Ortstags bleiben, Hund wird ersetzt", set(meta["Subject"]) == {"Urlaub2020", "Katze", "Wels", "Oberösterreich", "Österreich"}, meta["Subject"])
check("Ortstags weiter als KI-Tags im Protokoll", {"Wels", "Oberösterreich", "Österreich"} <= set(kx["protokoll"]["img.jpg"]["subject"]))
check("CSV-Spalte Ortsdaten_Status: kein GPS im Foto (Schritt 83)", z["Ortsdaten_Status"] == "kein GPS im Foto", z.get("Ortsdaten_Status"))

tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020", "Hund", "Wels"], "City": "Linz"}   # Datei sagt jetzt Linz, nicht Wels
prot = {"img.jpg": {"subject": ["Hund", "Wels"], "tagslist": []}}
with stumm(): lauf(tmp, pp, meta, ["Katze"], protokoll=prot)
check("Passt der Ort nicht mehr zur Datei, wird der alte Ortstag entfernt", "Wels" not in meta["Subject"], meta["Subject"])

tmp, pp = szenario()
meta = {"Subject": ["Wels", "Urlaub2020"], "City": "Wels"}            # Ortstag gehört dem Nutzer (nicht im Protokoll)
with stumm(): lauf(tmp, pp, meta, ["Katze"])
check("Eigener Ortstag bleibt, ohne Dopplung", meta["Subject"].count("Wels") == 1 and "Katze" in meta["Subject"], meta["Subject"])

tmp, pp = szenario()
ft.GPS_ZU_ORT_AUFLOESEN = True
meta = {"Subject": ["Hund", "Wels"], "City": "Wels", "GPSLatitude": 48.1, "GPSLongitude": 14.0}
prot = {"img.jpg": {"subject": ["Hund", "Wels"], "tagslist": []}}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Katze"], protokoll=prot)
check("CSV-Hinweis bei fehlender Ortsauflösung", "Ortsauflösung ohne Ergebnis" in z["Hinweis"] and "beibehalten" in z["Hinweis"], z["Hinweis"])
check("CSV-Spalte Ortsdaten_Status: ohne Ergebnis", z["Ortsdaten_Status"] == "ohne Ergebnis", z.get("Ortsdaten_Status"))

tmp, pp = szenario()
ft.GPS_ZU_ORT_AUFLOESEN = True
meta = {"Subject": ["Hund"], "GPSLatitude": 47.2, "GPSLongitude": 11.4}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Katze"], ortsdaten={"ort": "Rad", "bundesland": "Tirol", "land": "Österreich"})
check("Mit Ortsdaten: Ortstags kommen aus der Auflösung", {"Rad", "Tirol", "Österreich", "Katze"} <= set(meta["Subject"]), meta["Subject"])
check("CSV-Spalte Ortsdaten_Status: Ort ermittelt", z["Ortsdaten_Status"] == "Ort ermittelt", z.get("Ortsdaten_Status"))
ft.GPS_ZU_ORT_AUFLOESEN = False
meta = {"Subject": ["Hund"], "GPSLatitude": 47.2, "GPSLongitude": 11.4}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Katze"])
check("CSV-Spalte Ortsdaten_Status: Ortsauflösung aus", z["Ortsdaten_Status"] == "Ortsauflösung aus", z.get("Ortsdaten_Status"))
check("Spalte steht in der CSV direkt nach dem Land", ft.SPALTEN.index("Ortsdaten_Status") == ft.SPALTEN.index("Ermitteltes_Land") + 1)
ft.GPS_ZU_ORT_AUFLOESEN = True

print("2) Nominatim-Schutz (Circuit-Breaker)")
class GeocoderRateLimited(Exception): pass
ft.ermittle_ortsdaten = ORIG_ORT      # die echte Funktion testen (vorherige Szenarien haben sie ersetzt)
ft.time.sleep = lambda s: None
aufrufe = {"n": 0}
def reverse_down(*a, **k): aufrufe["n"] += 1; raise ConnectionError("down")
ft.geolocator = SimpleNamespace(reverse=reverse_down)
ft.geo_cache.clear(); ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False; ft.GEO_MAX_FEHLER = 3
with stumm():
    for i in range(3): ft.ermittle_ortsdaten(48 + i, 14)
check("3 Versuche pro Bild, nach 3 Bildern abgeschaltet", aufrufe["n"] == 9 and ft.geo_abgeschaltet, aufrufe)
n = aufrufe["n"]
with stumm(): r = ft.ermittle_ortsdaten(50, 15)
check("Danach keine Anfragen mehr", aufrufe["n"] == n and r is None)
aufrufe["n"] = 0
def reverse_429(*a, **k): aufrufe["n"] += 1; raise GeocoderRateLimited("429")
ft.geolocator = SimpleNamespace(reverse=reverse_429)
ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False
with stumm(): ft.ermittle_ortsdaten(48, 14)
check("Rate-Limit: kein Wiederholen (1 Anfrage)", aufrufe["n"] == 1, aufrufe)
state = {"gut": False}
def reverse_flaky(*a, **k):
    if not state["gut"]: raise ConnectionError("down")
    return SimpleNamespace(raw={"address": {"town": "Wels", "state": "Oberösterreich", "country": "Österreich"}})
ft.geolocator = SimpleNamespace(reverse=reverse_flaky)
ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False; ft.geo_cache.clear()
with stumm():
    ft.ermittle_ortsdaten(1, 1); ft.ermittle_ortsdaten(2, 2)      # 2 Bilder ohne Antwort
    state["gut"] = True
    r = ft.ermittle_ortsdaten(3, 3)                               # Erfolg setzt den Zähler zurück
    state["gut"] = False
    ft.ermittle_ortsdaten(4, 4); ft.ermittle_ortsdaten(5, 5)
check("Erfolg setzt Zähler zurück (nicht abgeschaltet nach 2+2 Fehlern)", r["ort"] == "Wels" and not ft.geo_abgeschaltet)
ft.GEO_MAX_FEHLER = 0; ft.geo_fehler_folge = 0; ft.geo_abgeschaltet = False
with stumm():
    for i in range(6): ft.ermittle_ortsdaten(10 + i, 20)
check("GEO_MAX_FEHLER = 0 schaltet nie ab", not ft.geo_abgeschaltet)
ft.GEO_MAX_FEHLER = 3; ft.geo_abgeschaltet = False; ft.geo_fehler_folge = 0; ft.time.sleep = ORIG_SLEEP

print("3) Journal-Fehler")
tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020"]}
def kaputt(kontext, schluessel, eintrag, versuche=3): raise OSError("Platte voll")
ft.merke_ki_eintrag = kaputt
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund"])
check("pending nicht speicherbar: kein Abbruch, Status 'Fehler Protokoll'", z["Status"].startswith("Fehler Protokoll"), z["Status"])
check("... und das Bild wurde NICHT geschrieben", auf == [] and meta["Subject"] == ["Urlaub2020"])

tmp, pp = szenario()
ft.time.sleep = lambda s: None
fehler = {"n": 2}
orig_fsync = os.fsync
def fsync_flaky(fd):
    if fehler["n"] > 0: fehler["n"] -= 1; raise PermissionError("gesperrt")
    return orig_fsync(fd)
os.fsync = fsync_flaky
kx = {"protokoll": {}, "protokoll_pfad": pp}
try: ft.merke_ki_eintrag(kx, "a.jpg", {"subject": ["X"], "tagslist": []})
finally: os.fsync = orig_fsync
check("Kurze Sperre: nach 2 Fehlschlägen klappt der 3. Versuch", kx["protokoll"].get("a.jpg", {}).get("subject") == ["X"])
fehler["n"] = 99; os.fsync = fsync_flaky
kx2 = {"protokoll": {}, "protokoll_pfad": pp}
try:
    ft.merke_ki_eintrag(kx2, "b.jpg", {"subject": ["Y"], "tagslist": []}); geworfen = False
except OSError: geworfen = True
finally: os.fsync = orig_fsync
check("Dauerhafter Fehler: OSError, Speicher unverändert", geworfen and "b.jpg" not in kx2["protokoll"])
ft.time.sleep = ORIG_SLEEP

tmp, pp = szenario()
with open(ft.journal_pfad(pp), "w", encoding="utf-8") as f: f.write('{"k": "kaputt", "e": {"subj')   # abgebrochene Zeile ohne Zeilenende
kx = {"protokoll": {}, "protokoll_pfad": pp}
ft.merke_ki_eintrag(kx, "c.jpg", {"subject": ["Z"], "tagslist": []})
d = ft.lade_ki_protokoll(pp)
check("Eintrag nach abgebrochener Zeile bleibt lesbar", d.get("c.jpg", {}).get("subject") == ["Z"] and "kaputt" not in d, d)

tmp, pp = szenario()
meta = {"Subject": ["Urlaub2020"]}
with stumm(): lauf(tmp, pp, meta, ["Hund", "Wiese"])            # Lauf 1 normal
zaehler = {"n": 0}
def merke_done_kaputt(kontext, schluessel, eintrag, versuche=3):
    zaehler["n"] += 1
    if eintrag.get("status") == "done": raise OSError("weg")
    return ORIG_MERKE(kontext, schluessel, eintrag, versuche)
ft.merke_ki_eintrag = merke_done_kaputt
with stumm(): z, kx, _ = lauf(tmp, pp, meta, ["Katze"])
check("Abschluss-Eintrag scheitert: Bild trotzdem 'Aktualisiert'", z["Status"] == "Aktualisiert", z["Status"])
check("... im Speicher steht der endgültige Stand", kx["protokoll"]["img.jpg"]["status"] == "done" and kx["protokoll"]["img.jpg"]["subject"] == ["Katze"])
ft.merke_ki_eintrag = ORIG_MERKE
prot_platte = ft.lade_ki_protokoll(pp)
check("... auf der Platte bleibt der pending-Eintrag (Obermenge)", prot_platte["img.jpg"]["status"] == "pending" and {"Hund", "Wiese", "Katze"} <= set(prot_platte["img.jpg"]["subject"]), prot_platte)
with stumm(): lauf(tmp, pp, meta, ["Igel"])
check("Nächster Lauf (Protokoll nur von der Platte): nichts klebt", meta["Subject"] == ["Urlaub2020", "Igel"], meta["Subject"])

print("4) Unveränderte Bilder werden nicht angefasst")
def basis_meta(**extra):
    m = {"Subject": ["Urlaub2020", "Hund", "Wiese"], "Keywords": ["Urlaub2020", "Hund", "Wiese"],
         "HistorySoftwareAgent": list(MARKER), "Description": "Vorhanden"}
    m.update(extra); return m
prot = lambda: {"img.jpg": {"subject": ["Hund", "Wiese"], "tagslist": []}}

tmp, pp = szenario(); meta = basis_meta()
with stumm(): z, kx, auf = lauf(tmp, pp, meta, ["Wiese", "Hund"], protokoll=prot())
check("Gleiche Tags in anderer Reihenfolge: 'Unverändert', nichts geschrieben", z["Status"] == "Unverändert" and auf == [], (z["Status"], len(auf)))
check("... Protokoll wird trotzdem fortgeschrieben", kx["protokoll"]["img.jpg"]["status"] == "done" and set(kx["protokoll"]["img.jpg"]["subject"]) == {"Hund", "Wiese"})

tmp, pp = szenario(); meta = basis_meta()
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund", "Fuchs"], protokoll=prot())
check("Andere Tags: wird geschrieben", z["Status"] == "Aktualisiert" and len(auf) == 1)

tmp, pp = szenario(); meta = basis_meta(); del meta["HistorySoftwareAgent"]
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=prot())
check("Marker fehlt: wird geschrieben (Marker muss gesetzt werden)", z["Status"] == "Aktualisiert")

tmp, pp = szenario(); meta = basis_meta(Description="")
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=prot(), beschreibung="Ein Hund")
check("Neue Beschreibung nötig: wird geschrieben", z["Status"] == "Aktualisiert")

tmp, pp = szenario(); meta = basis_meta()
ft.UNVERAENDERTE_NICHT_SCHREIBEN = False
with stumm(): z, _, auf = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=prot())
check("Schalter aus: wird immer geschrieben", z["Status"] == "Aktualisiert")
ft.UNVERAENDERTE_NICHT_SCHREIBEN = True

tmp, pp = szenario()
meta = basis_meta(TagsList=["Reisen/Italien", "KI-Tags/Hund", "KI-Tags/Wiese"])
p = {"img.jpg": {"subject": ["Hund", "Wiese"], "tagslist": ["KI-Tags/Hund", "KI-Tags/Wiese"]}}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=p)
check("Mit digiKam-TagsList: unverändert erkannt", z["Status"] == "Unverändert", z["Status"])

tmp, pp = szenario()
meta = basis_meta(City="Wels", State="Oberösterreich", Country="Österreich")
meta["Subject"] += ["Wels", "Oberösterreich", "Österreich"]; meta["Keywords"] += ["Wels", "Oberösterreich", "Österreich"]
p = {"img.jpg": {"subject": ["Hund", "Wiese", "Wels", "Oberösterreich", "Österreich"], "tagslist": []}}
od = {"ort": "Wels", "bundesland": "Oberösterreich", "land": "Österreich"}
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Hund", "Wiese"], ortsdaten=od, protokoll=p)
check("Gleicher Ort wie in der Datei: unverändert", z["Status"] == "Unverändert", z["Status"])
tmp, pp = szenario()
meta2 = dict(meta); meta2["City"] = "Linz"
with stumm(): z, _, _ = lauf(tmp, pp, meta2, ["Hund", "Wiese"], ortsdaten=od, protokoll=json.loads(json.dumps(p)))
check("Anderer Ort in der Datei: wird geschrieben", z["Status"] == "Aktualisiert", z["Status"])

tmp, pp = szenario()
lang = "Sehr" + "langer" * 14 + "Tag"                              # > 64 Bytes -> IPTC-Keyword wird gekürzt
meta = basis_meta(); meta["Subject"].append(lang); meta["Keywords"].append(ft.kuerze_bytes(lang, 64))
with stumm(): z, _, _ = lauf(tmp, pp, meta, ["Hund", "Wiese"], protokoll=prot())
check("Gekürzte IPTC-Keywords verursachen keinen Dauer-Schreibvorgang", z["Status"] == "Unverändert", z["Status"])

print("5) null im Protokoll")
for felder in ({"subject": None, "tagslist": None}, {"subject": ["Hund"], "tagslist": None}, {"subject": None, "tagslist": []}, "kaputt", None):
    tmp, pp = szenario(); meta = {"Subject": ["Hund"]}
    try:
        with stumm(): lauf(tmp, pp, meta, ["Katze"], protokoll={"img.jpg": felder}); res = "ok"
    except Exception as e:
        res = f"{type(e).__name__}: {e}"
    check(f"Eintrag {felder!r} -> kein Absturz", res == "ok", res)

print("6) Hauptschleife: ein Fehler beendet nicht den Lauf")
tmp, pp = szenario()
bilder = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": []} for i in range(12)}
bilder[os.path.join(tmp, "00.jpg")] = {"Subject": ["Hund"]}       # war schon getaggt (Schritt 54)
ft.lese_alle_metadaten = lambda o: bilder
ft.MODELL = "m"; ft.waehle_modell = lambda: "m"
def fake_verarbeite(pfad, meta, modell, prompt, kontext, nr, gesamt):
    if nr in (2, 3): raise RuntimeError("Bug bei diesem Bild")
    z = {k: "" for k in ft.SPALTEN}; z.update({"Status": "Aktualisiert", "Dateiname": os.path.basename(pfad), "Vollstaendiger_Pfad": pfad})
    return z
ft.verarbeite_bild = fake_verarbeite
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer): ft.main()
zeilen = list(csv.DictReader(open([os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".csv")][0], encoding="utf-8-sig"), delimiter=";"))
check("Alle 12 Bilder in der CSV, 2 mit Fehlerstatus", len(zeilen) == 12 and sum(z["Status"].startswith("Fehler unerwartet") for z in zeilen) == 2, len(zeilen))
check("CSV hat die Spalte 'Hinweis'", "Hinweis" in zeilen[0])
check("Zusammenfassung wird ausgegeben", "Ergebnis: Aktualisiert: 10" in puffer.getvalue(), puffer.getvalue()[-200:])
check("Bestand nach dem Lauf: 1 vorher + 9 neu getaggt, 2 offen (Schritt 54)",
      "Bestand nach dem Lauf: 12 Bilder | Bereits getaggt (inkl. digiKam): 10 | Offen: 2" in puffer.getvalue(),
      [z for z in puffer.getvalue().splitlines() if z.startswith("Bestand")])

tmp, pp = szenario()
bilder = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": []} for i in range(15)}
ft.lese_alle_metadaten = lambda o: bilder
def immer_fehler(*a, **k): raise RuntimeError("kaputt")
ft.verarbeite_bild = immer_fehler
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer): ft.main()
zeilen = list(csv.DictReader(open([os.path.join(tmp, f) for f in os.listdir(tmp) if f.endswith(".csv")][0], encoding="utf-8-sig"), delimiter=";"))
check("Nach 10 Fehlern in Folge endet der Lauf (nicht alle 15 durchlaufen)", len(zeilen) == 10 and "10 unerwartete Fehler" in puffer.getvalue(), len(zeilen))

print("7) Schritt 134: Hinweis zu Fotos mit Marker ohne Protokoll passt zur Einstellung")
ALT_134 = (ft.ALLE_TAGS_ERSETZEN, ft.MARKER_OHNE_PROTOKOLL_ALS_KI)
ft.verarbeite_bild = fake_verarbeite
def kopf(alle, marker_als_ki):
    tmp, pp = szenario()                       # Ordner ohne Protokoll und ohne Berichte (wie eine Kopie)
    bilder = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": ["Hund"], "HistorySoftwareAgent": list(MARKER)} for i in range(2)}
    ft.lese_alle_metadaten = lambda o: bilder
    ft.ALLE_TAGS_ERSETZEN, ft.MARKER_OHNE_PROTOKOLL_ALS_KI = alle, marker_als_ki
    puffer = io.StringIO()
    with contextlib.redirect_stdout(puffer): ft.main()
    return puffer.getvalue()
try:
    t = kopf(False, False)
    check("Ohne Optionen: „alte KI-Tags behalten, neue nur ergänzt“", "neue nur ergänzt" in t
          and "Alle vorhandenen Tags ersetzen" not in t, [z for z in t.splitlines() if "Hinweis" in z])
    t = kopf(False, True)
    check("Kopie + Marker als KI: „gelten als frühere KI-Tags und werden ersetzt“",
          "werden ersetzt" in t and "neue nur ergänzt" not in t, [z for z in t.splitlines() if "Hinweis" in z])
    t = kopf(True, False)
    check("Alle Tags ersetzen: eigene Zeile, kein falscher Hinweis",
          "Alle vorhandenen Tags ersetzen: an" in t and "Personen, Ortstags" in t and "neue nur ergänzt" not in t,
          [z for z in t.splitlines() if "Hinweis" in z or "Alle vorhandenen" in z])
finally:
    ft.ALLE_TAGS_ERSETZEN, ft.MARKER_OHNE_PROTOKOLL_ALS_KI = ALT_134

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v09_denkmodelle_ordnerwahl.py
# ====================================================================================================
DATEIEN['test_v09_denkmodelle_ordnerwahl.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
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
    ft.BILD_ORDNER = tmp; ft.SICHERUNG_ERSTELLEN = False; ft.GPS_ZU_ORT_AUFLOESEN = True
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False; ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False; ft.PROBELAUF_ANZAHL = 0
    meta = {os.path.join(tmp, f"{i:02d}.jpg"): {"Subject": [], "GPSLatitude": 48.0, "GPSLongitude": 14.0} for i in range(bilder)}
    ft.lese_alle_metadaten = lambda o: meta
    ft.waehle_modell = lambda: "m"
    ft.analysiere_bild = ki
    geo = {"n": 0}
    def g(lat, lon): geo["n"] += 1; return {"ort": "Wels", "bundesland": "OÖ", "land": "Österreich"}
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
ft.BILD_ORDNER = basis; ft.SICHERUNG_ERSTELLEN = False; ft.UNVERAENDERTE_NICHT_SCHREIBEN = True
ft.GPS_ZU_ORT_AUFLOESEN = False; ft.PROBELAUF_ANZAHL = 0
ft.ANLASS_AUS_ORDNER = False          # Schritt 70 würde "Urlaub" aus dem Ordnernamen ergänzen - hier geht es ums Ersetzen
ft.lese_alle_metadaten = lambda o: {os.path.normpath(bild): {"SourceFile": bild, "Subject": ["Urlaub2020", "Hund"], "Keywords": ["Urlaub2020", "Hund"],
                                                              "HistorySoftwareAgent": "ExifTool (Fotiqueta)"}}
ft.waehle_modell = lambda: "m"
ft.analysiere_bild = lambda *a: ("Ein Bild.", ["Katze"])
geschrieben = {}
def fake_et(args, **k):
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
ft.schreibe_metadaten("x.webp", "Ein Hund.", {"subject": ["Hund"], "tagslist": None}, "", {"ort": "Wels", "bundesland": "OÖ", "land": "AT"})
check("WebP: keine IPTC-Argumente", not any("IPTC" in a for a in args_log["a"]), [a for a in args_log["a"] if "IPTC" in a])
check("WebP: XMP-Ort und Beschreibung geschrieben", "-XMP:City=Wels" in args_log["a"] and "-XMP:Description=Ein Hund." in args_log["a"])
ft.schreibe_metadaten("x.jpg", "Ein Hund.", {"subject": ["Hund"], "tagslist": None}, "", {"ort": "Wels", "bundesland": "OÖ", "land": "AT"})
check("JPG: IPTC weiterhin geschrieben", "-IPTC:Keywords=Hund" in args_log["a"] and "-IPTC:City=Wels" in args_log["a"] and "-IPTC:Caption-Abstract=Ein Hund." in args_log["a"])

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
'''

# ====================================================================================================
# tests/test_v10_sicherung_hierarchie.py
# ====================================================================================================
DATEIEN['test_v10_sicherung_hierarchie.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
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
S = r"C:\Users\Benutzer\Fotiqueta_Sicherung"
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
               "HierarchicalSubject": list(reversed(plan["hierarchicalsubject"])), "HistorySoftwareAgent": "ExifTool (Fotiqueta)"}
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
'''

# ====================================================================================================
# tests/test_v11_atomare_sicherung.py
# ====================================================================================================
DATEIEN['test_v11_atomare_sicherung.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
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
check("... temporäre Datei aufgeräumt", not os.path.exists(ziel + ".fotiqueta_tmp"))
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
'''

# ====================================================================================================
# tests/test_v12_vergleich_grenzen.py
# ====================================================================================================
DATEIEN['test_v12_vergleich_grenzen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, glob, tempfile, importlib.util, contextlib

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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def ordner_mit_bildern(n=1, meta_extra=None):
    tmp = tempfile.mkdtemp()
    bilder = {}
    for i in range(n):
        p = os.path.join(tmp, f"{i:02d}.jpg"); open(p, "wb").write(b"\xff\xd8BILD" * 100)
        bilder[os.path.normpath(p)] = dict({"SourceFile": p, "Subject": ["Urlaub2020", "Hund", "Wiese"],
                                            "Keywords": ["Urlaub2020", "Hund", "Wiese"],
                                            "HistorySoftwareAgent": "ExifTool (Fotiqueta)"}, **(meta_extra or {}))
    return tmp, bilder

schreibvorgaenge = []
def fake_exiftool(args, **k):
    if "-j" in args: return NS(stdout="[]", stderr="")
    schreibvorgaenge.append(args); return NS(stdout="    1 image files updated", stderr="")

def lauf(tmp, bilder, ki, modus=None, protokoll=None, **einst):
    ft.BILD_ORDNER = tmp
    ft.NUR_ANALYSIEREN = modus == "analyse"; ft.NUR_VERGLEICHEN = modus == "vergleich"
    ft.SICHERUNG_ERSTELLEN = einst.pop("sicherung", False); ft.SICHERUNG_ORDNER = einst.pop("sicherung_ordner", os.path.join(tempfile.mkdtemp(), "S"))
    ft.GPS_ZU_ORT_AUFLOESEN = False; ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False; ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.PROBELAUF_ANZAHL = einst.pop("probelauf", 0); ft.UNVERAENDERTE_NICHT_SCHREIBEN = True
    ft.KI_MIN_TAGS = einst.pop("min_tags", 3); ft.KI_MAX_TAGS = einst.pop("max_tags", 10)
    if protokoll is not None:
        json.dump(protokoll, open(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI), "w", encoding="utf-8"))
    ft.lese_alle_metadaten = lambda o: bilder
    ft.waehle_modell = lambda: einst.get("modell", "modell-a")
    ft.analysiere_bild = ki
    ft.run_exiftool = fake_exiftool
    schreibvorgaenge.clear()
    puffer = io.StringIO()
    with contextlib.redirect_stdout(puffer): ft.main()
    return puffer.getvalue()

def csv_zeilen(tmp, art="Auswertung"):
    d = sorted(glob.glob(os.path.join(tmp, f"_Tagging_{art}_*.csv")))
    return list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";")) if d else []

print("1) Leere / zu kurze KI-Antwort")
tmp, bilder = ordner_mit_bildern(1)
prot = {"00.jpg": {"subject": ["Hund", "Wiese"], "tagslist": [], "status": "done", "zeit": "2026-11-18 20:00:00"}}
out = lauf(tmp, bilder, lambda *a: ("", []), protokoll=prot)
z = csv_zeilen(tmp)
check("Leere Antwort -> Fehler KI, nichts geschrieben", z[0]["Status"].startswith("Fehler KI: keine brauchbaren") and not schreibvorgaenge, (z[0]["Status"], schreibvorgaenge))
check("Frühere KI-Tags bleiben im Protokoll", json.load(open(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI)))["00.jpg"]["subject"] == ["Hund", "Wiese"])
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["Baum", "See"]))
check("2 Tags bei Minimum 3 -> Übersprungen, Bild unverändert", csv_zeilen(tmp)[0]["Status"].startswith("Übersprungen (zu wenige KI-Tags: 2") and not schreibvorgaenge)
tmp, bilder = ordner_mit_bildern(8)
out = lauf(tmp, bilder, lambda *a: ("x", []))
check("Leere Antworten zählen für den Abbruch nach 5", len(csv_zeilen(tmp)) == 5 and "5 KI-Fehler in Folge" in out, len(csv_zeilen(tmp)))
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["Baum", "See"]), min_tags=0)
check("KI_MIN_TAGS = 0 schaltet die Prüfung ab", csv_zeilen(tmp)[0]["Status"] == "Aktualisiert")

print("2) Höchstzahl")
tmp, bilder = ordner_mit_bildern(1)
viele = [f"Tag{i:02d}" for i in range(14)]
out = lauf(tmp, bilder, lambda *a: ("x", list(viele)))
z = csv_zeilen(tmp)[0]
check("14 Tags -> die ersten 10", z["KI_Antwort_Tags"] == ", ".join(viele[:10]), z["KI_Antwort_Tags"])
check("Hinweis auf abgeschnittene Tags", "4 weitere KI-Tags abgeschnitten" in z["Hinweis"], z["Hinweis"])
check("Spalten Modell + KI_Antwort_Tags gefüllt", z["Modell"] == "modell-a")

print("3) Vergleichsmodus")
tmp, bilder = ordner_mit_bildern(3)
journal = os.path.join(tmp, ft.KI_PROTOKOLL_DATEI + ".journal")
open(journal, "w").write("\n" + json.dumps({"k": "00.jpg", "e": {"subject": ["Hund"], "tagslist": []}}) + "\n")
journal_vorher = open(journal).read()
sich = os.path.join(tempfile.mkdtemp(), "S")
out = lauf(tmp, bilder, lambda p, *a: (f"Beschreibung A {os.path.basename(p)}", ["Hund", "Wiese", "Sonne", "Gras"]),
           modus="vergleich", sicherung=True, sicherung_ordner=sich, modell="modell-a")
check("Keine Schreibvorgänge an Bildern", not schreibvorgaenge, schreibvorgaenge[:1])
check("Keine Sicherung angelegt", not os.path.exists(sich))
check("Protokoll nicht angelegt, Journal unverändert", not os.path.exists(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI)) and open(journal).read() == journal_vorher)
z = csv_zeilen(tmp, "Vergleich")
check("CSV 'Tagging_Vergleich_*', Status Vergleich", len(z) == 3 and all(r["Status"] == "Vergleich" for r in z), [r["Status"] for r in z])
check("Zeigt, was entfernt würde (alte KI-Tags laut Journal)", "Hund" not in z[0]["KI_Tags_entfernt"] and z[0]["KI_Antwort_Tags"] == "Hund, Wiese, Sonne, Gras")
check("Beschreibung immer sichtbar", z[0]["Neu_Beschreibung"].startswith("Beschreibung A"))
uebersicht = os.path.join(tmp, ft.VERGLEICH_DATEI)
u = list(csv.DictReader(open(uebersicht, encoding="utf-8-sig"), delimiter=";"))
check("Übersicht: 3 Zeilen, Spalten für modell-a", len(u) == 3 and u[0]["modell-a | Tags"] == "Hund, Wiese, Sonne, Gras", u[0].keys())
zaehler = {"n": 0}
def ki_b(p, *a):
    zaehler["n"] += 1
    if zaehler["n"] == 2: raise ConnectionError("weg")
    return ("Beschreibung B", ["Hund", "Rasen", "Garten"])
out = lauf(tmp, bilder, ki_b, modus="vergleich", modell="modell-b")
u = list(csv.DictReader(open(uebersicht, encoding="utf-8-sig"), delimiter=";"))
check("Zweites Modell: neue Spalten, erste bleiben", u[0]["modell-a | Tags"] == "Hund, Wiese, Sonne, Gras" and u[0]["modell-b | Tags"] == "Hund, Rasen, Garten", list(u[0].keys()))
check("Fehler beim zweiten Modell sichtbar markiert", u[1]["modell-b | Tags"].startswith("(Fehler KI"), u[1]["modell-b | Tags"])
out = lauf(tmp, bilder, lambda *a: ("neu", ["Katze", "Sofa", "Decke"]), modus="vergleich", modell="modell-a")
u = list(csv.DictReader(open(uebersicht, encoding="utf-8-sig"), delimiter=";"))
check("Gleiches Modell erneut: Spalte ersetzt, keine Dopplung", u[0]["modell-a | Tags"] == "Katze, Sofa, Decke"
      and list(u[0].keys()).count("modell-a | Tags") == 1 and u[0]["modell-b | Tags"] == "Hund, Rasen, Garten")
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich", modell="modell-c", probelauf=2)
check("Probelauf zählt Vergleichszeilen", len(csv_zeilen(tmp, "Vergleich")) == 2, len(csv_zeilen(tmp, "Vergleich")))
os.remove(uebersicht); os.makedirs(uebersicht)      # gesperrt simulieren (Ziel nicht ersetzbar)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich", modell="modell-d")
check("Gesperrte Übersicht -> Kopie mit Zeitstempel", "gesperrt" in out and glob.glob(os.path.join(tmp, "_Modellvergleich_Uebersicht_*.csv")), out[-300:])

v = tempfile.mkdtemp()
neu_v, alt_v = os.path.join(v, ft.VERGLEICH_DATEI), os.path.join(v, ft.VERGLEICH_DATEI_ALT)
check("Neue Berichte beginnen mit '_' (Schritt 56)", ft.VERGLEICH_DATEI.startswith("_")
      and glob.glob(os.path.join(tmp, "_Tagging_Vergleich_*.csv")) and not glob.glob(os.path.join(tmp, "Tagging_*.csv")))
r1 = ft.vergleich_pfad(v); open(alt_v, "w").close(); r2 = ft.vergleich_pfad(v); open(neu_v, "w").close()
check("Übersicht: neuer Name; nur alte vorhanden -> alte weiterführen; beide -> neue", (r1, r2, ft.vergleich_pfad(v))
      == (neu_v, alt_v, neu_v), (r1, r2))

print("4) Analysemodus schreibfrei")
tmp, bilder = ordner_mit_bildern(1)
journal = os.path.join(tmp, ft.KI_PROTOKOLL_DATEI + ".journal")
open(journal, "w").write("\n" + json.dumps({"k": "00.jpg", "e": {"subject": ["X"], "tagslist": []}}) + "\n")
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="analyse")
check("Journal bleibt, kein Protokoll angelegt", os.path.exists(journal) and not os.path.exists(os.path.join(tmp, ft.KI_PROTOKOLL_DATEI)))

print("5) ExifTool-Lesefehler")
spec2 = importlib.util.spec_from_file_location("ft2", SKRIPT)
ft2 = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(ft2)
ft2.run_exiftool = lambda a, **k: NS(stdout="", stderr="Can't locate Image/ExifTool.pm in @INC")
try: ft2.lese_alle_metadaten(tempfile.mkdtemp()); r = "kein Fehler"
except RuntimeError as e: r = str(e)
check("ExifTool kaputt -> RuntimeError statt 0 Bilder", "konnte nicht lesen" in r, r)
ft2.run_exiftool = lambda a, **k: NS(stdout="", stderr="")
check("Leerer Ordner -> leeres Ergebnis", ft2.lese_alle_metadaten(tempfile.mkdtemp()) == {})
ft2.run_exiftool = lambda a, **k: NS(stdout='[{"SourceFile": "a.jpg"}]', stderr="Error: File format error - b.jpg")
with contextlib.redirect_stdout(io.StringIO()) as o: r = ft2.lese_alle_metadaten(tempfile.mkdtemp())
check("Teilfehler -> Hinweis, Rest wird gelesen", len(r) == 1 and "1 Lesefehler" in o.getvalue())
tmp = tempfile.mkdtemp()
ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False
ft.lese_alle_metadaten = lambda o: (_ for _ in ()).throw(RuntimeError("ExifTool konnte nicht lesen: X"))
with contextlib.redirect_stdout(io.StringIO()) as o: ft.main()
check("main: Abbruch mit Meldung, keine CSV", "[Abbruch] ExifTool konnte nicht lesen" in o.getvalue() and not glob.glob(os.path.join(tmp, "*.csv")))
ft.lese_alle_metadaten = lambda o: {}
with contextlib.redirect_stdout(io.StringIO()) as o: ft.main()
check("main: 0 Bilder -> klare Meldung", "Keine Bilder" in o.getvalue())

print("6) Sicherungsordner im Bilderordner")
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), sicherung=True, sicherung_ordner=os.path.join(tmp, "Sicherung"))
check("Sicherung im Bilderordner -> Abbruch", "überschneiden sich" in out and not schreibvorgaenge and not csv_zeilen(tmp))
aussen = tempfile.mkdtemp(); innen = os.path.join(aussen, "Bilder"); os.makedirs(innen)
out = lauf(innen, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), sicherung=True, sicherung_ordner=aussen)
check("Bilderordner im Sicherungsordner -> Abbruch", "überschneiden sich" in out)
check("Ähnlicher Name ist keine Überschneidung", not ft.liegt_in(tmp + "_Sicherung", tmp))
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich", sicherung=True, sicherung_ordner=os.path.join(tmp, "S"))
check("Im Vergleichsmodus kein Abbruch (es wird nichts gesichert)", "überschneiden" not in out and csv_zeilen(tmp, "Vergleich"))

print("7) Sperre gegen Doppelstart")
fremd = ft.LaufSperre(ft.SPERR_DATEI); fremd.erwerben()      # simuliert einen laufenden ersten Lauf
tmp, bilder = ordner_mit_bildern(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Zweiter Lauf bricht ab, solange der erste läuft", "läuft auf diesem PC bereits" in out and not schreibvorgaenge, out[-200:])
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]), modus="vergleich")
check("Vergleichsmodus braucht keine Sperre", "Vergleich" in out and "bereits" not in out)
fremd.freigeben()
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Nach Ende des ersten Laufs geht es wieder", "bereits" not in out and schreibvorgaenge)
out = lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Eigene Sperre wird nach dem Lauf freigegeben", "bereits" not in out)

print("8) Prompt")
ft.BIBLIOTHEK_KI_REGELN = []          # wie eine Regel-Bibliothek, in der alle Regeln abgeschaltet sind
ft.PROMPT_REGELN = ["Regel eins.", "Regel zwei."]
p = ft.baue_prompt(["Hund", "Wiese"])
check("Regeln nummeriert enthalten", "(1) Regel eins." in p and "(2) Regel zwei." in p)
check("Keine Verben, Vokabular nur wenn passend", "keine Verben" in p and "nur weil er in der Liste steht" in p)
ft.PROMPT_REGELN = []
check("Ohne Regeln kein 'Regeln:'", "Regeln:" not in ft.baue_prompt([]))
check("Beschreibung: nur Sichtbares, keine Bemerkungen über Fehlendes/das Foto (Schritt 64)",
      "nicht zu sehen ist" in ft.baue_prompt([]) and "keine Angaben zum Foto selbst" in ft.baue_prompt([]))
ft.BIBLIOTHEK_KI_REGELN = None
check("Ohne Bibliothek gelten die eingebauten Regeln", "(1) " + ft.EINGEBAUTE_KI_REGELN[0] in ft.baue_prompt([]))
check("Standard-Regeln vorhanden", len(importlib.util.module_from_spec(spec).__dict__) >= 0 and "Bildschirmen" in open(os.path.join(os.path.dirname(SKRIPT), "inhalt", "de", "anfrage.json"), encoding="utf-8").read())   # Schritt 237

print("9) Für die Oberfläche")
erzeugt = []
ft.OpenAI = lambda **k: erzeugt.append(k) or NS(with_options=lambda **o: NS(models=NS(list=lambda: NS(data=[NS(id="m")]))))
ft.LM_STUDIO_URL = "http://127.0.0.1:9999/v1"
check("modell_liste nutzt aktuelle Adresse", ft.modell_liste() == ["m"] and erzeugt[-1]["base_url"] == "http://127.0.0.1:9999/v1")
ft.geo_abgeschaltet, ft.geo_fehler_folge = True, 7
tmp, bilder = ordner_mit_bildern(1)
lauf(tmp, bilder, lambda *a: ("x", ["A1", "B2", "C3"]))
check("Ortsauflösung pro Lauf zurückgesetzt", ft.geo_abgeschaltet is False and ft.geo_fehler_folge == 0)

print("10) Standardwerte auf Genauigkeit")
frisch = importlib.util.module_from_spec(spec); spec.loader.exec_module(frisch)
check("MAX_BILDSEITE 1536, TAG_ANZAHL 4-6, MAX_VORLAGE_TAGS 40, KI_MIN_TAGS 3, KI_MAX_TAGS 10",
      (frisch.MAX_BILDSEITE, frisch.TAG_ANZAHL, frisch.MAX_VORLAGE_TAGS, frisch.KI_MIN_TAGS, frisch.KI_MAX_TAGS) == (1536, "4-6", 40, 3, 10))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v13_kleinkorrekturen.py
# ====================================================================================================
DATEIEN['test_v13_kleinkorrekturen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, glob, tempfile, importlib.util, contextlib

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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

geschrieben = []
def fake_exiftool(args, **k):
    if "-j" in args: return NS(stdout="[]", stderr="")
    geschrieben.append(args); return NS(stdout="    1 image files updated", stderr="")

def ordner(meta_extra=None, n=1):
    tmp = tempfile.mkdtemp(); bilder = {}
    for i in range(n):
        p = os.path.join(tmp, f"{i:02d}.jpg"); open(p, "wb").write(b"\xff\xd8BILD" * 50)
        bilder[os.path.normpath(p)] = dict({"SourceFile": p, "Subject": ["Urlaub2020"], "Keywords": ["Urlaub2020"]}, **(meta_extra or {}))
    return tmp, bilder

def lauf(tmp, bilder, ki, vergleich=False, name="", **einst):
    ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = vergleich; ft.VERGLEICH_NAME = name
    ft.SICHERUNG_ERSTELLEN = False; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.PROBELAUF_ANZAHL = 0
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = einst.get("skip", False); ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.KI_MIN_TAGS = 3; ft.KI_MAX_TAGS = 10; ft.UNVERAENDERTE_NICHT_SCHREIBEN = True
    ft.lese_alle_metadaten = lambda o: bilder
    ft.waehle_modell = lambda: einst.get("modell", "modell-a")
    ft.analysiere_bild = ki
    ft.run_exiftool = fake_exiftool
    geschrieben.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out): ft.main()
    return out.getvalue()

ki3 = lambda *a: ("Ein Bild.", ["Igel", "Laub", "Garten"])

print("1) Stopp-Signal wird pro Lauf zurückgesetzt")
tmp, bilder = ordner()
ft.ABBRUCH_ANGEFORDERT = True
out = lauf(tmp, bilder, ki3)
check("Alter Stopp blockiert den neuen Lauf nicht", "Abbruch angefordert" not in out and len(geschrieben) == 1, out[-200:])

print("2) Marker nur setzen, wenn er fehlt")
args_mit = []
ft.run_exiftool = lambda a, **k: args_mit.append(a) or NS(stdout="1 image files updated", stderr="")
ft.SICHERUNG_ERSTELLEN = False
ft.schreibe_metadaten("a.jpg", "", {"subject": ["Hund"], "tagslist": None}, "x", None)
ft.schreibe_metadaten("a.jpg", "", {"subject": ["Hund"], "tagslist": None}, "x", None, marker_vorhanden=True)
check("Ohne Marker: wird gesetzt", any("HistorySoftwareAgent" in a for a in args_mit[0]))
check("Mit Marker: Historie bleibt unberührt", not any("HistorySoftwareAgent" in a for a in args_mit[1]))
check("MetadataDate wird trotzdem aktualisiert", any(a.startswith("-XMP:MetadataDate=") for a in args_mit[1]))
tmp, bilder = ordner({"HistorySoftwareAgent": "ExifTool (Fotiqueta)"})
lauf(tmp, bilder, ki3)
check("Im Lauf: Bild mit Marker -> kein neuer Historieneintrag", geschrieben and not any("HistorySoftwareAgent" in a for a in geschrieben[0]))
tmp, bilder = ordner()
lauf(tmp, bilder, ki3)
check("Im Lauf: Bild ohne Marker -> Marker gesetzt", geschrieben and any("HistorySoftwareAgent+=" in a for a in geschrieben[0]))

print("3) KI-Tags/... ohne Protokoll gelten als frühere KI-Tags")
ft.KI_TAGS_ERSETZEN = True; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True; ft.DIGIKAM_KI_ELTERNTAG = "KI-Tags"
ft.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False
meta = {"Subject": ["Anna", "Fuchs", "Hund"], "TagsList": ["Personen/Anna", "KI-Tags/Fuchs", "Tiere/Hund"], "RegionName": "Anna"}
kx = {"protokoll": {}, "alt_csv": {}, "hierarchie": {}}
plan = ft.plane_tags(meta, ["Igel", "Laub", "Garten"], kx, "a.jpg")
check("TagsList: KI-Tags/Fuchs ersetzt, eigene bleiben", plan["tagslist"] == ["Personen/Anna", "Tiere/Hund", "KI-Tags/Igel", "KI-Tags/Laub", "KI-Tags/Garten"], plan["tagslist"])
check("Subject: Fuchs raus, Anna und Hund bleiben", plan["subject"] == ["Anna", "Hund", "Igel", "Laub", "Garten"], plan["subject"])
check("Absturzschutz kennt die alten KI-Tags", "KI-Tags/Fuchs" in plan["alt_ki_tagslist"] and "Fuchs" in plan["alt_ki_subject"])
kx2 = {"protokoll": {"a.jpg": {"subject": [], "tagslist": []}}, "alt_csv": {}, "hierarchie": {}}
plan2 = ft.plane_tags(meta, ["Igel", "Laub", "Garten"], kx2, "a.jpg")
check("Mit Protokoll gilt das Protokoll (kein Raten)", "KI-Tags/Fuchs" in plan2["tagslist"] and "Fuchs" in plan2["subject"])
ft.KI_TAGS_ERSETZEN = False
plan3 = ft.plane_tags(meta, ["Igel", "Laub", "Garten"], kx, "a.jpg")
check("KI_TAGS_ERSETZEN = False: nichts wird entfernt", "KI-Tags/Fuchs" in plan3["tagslist"] and "Fuchs" in plan3["subject"])
ft.KI_TAGS_ERSETZEN = True
meta_hs = dict(meta, HierarchicalSubject=["Personen|Anna", "KI-Tags|Fuchs", "Tiere|Hund"])
plan4 = ft.plane_tags(meta_hs, ["Igel", "Laub", "Garten"], kx, "a.jpg")
check("Lightroom-Hierarchie: KI-Tags|Fuchs ebenfalls ersetzt", "KI-Tags|Fuchs" not in plan4["hierarchicalsubject"] and "Tiere|Hund" in plan4["hierarchicalsubject"], plan4["hierarchicalsubject"])

print("4) Hinweis im Vergleichsmodus bei aktiven Überspringen-Schaltern")
tmp, bilder = ordner()
out = lauf(tmp, bilder, ki3, vergleich=True, skip=True)
check("Hinweis erscheint", "Überspringen-Schalter aktiv" in out)
out = lauf(tmp, bilder, ki3, vergleich=True, skip=False)
check("Ohne Schalter kein Hinweis", "Überspringen-Schalter" not in out)

print("5) VERGLEICH_NAME")
tmp, bilder = ordner(n=2)
lauf(tmp, bilder, ki3, vergleich=True)
lauf(tmp, bilder, lambda *a: ("B", ["Rose", "Beet", "Sonne"]), vergleich=True, name="ohne Vorlage")
u = list(csv.DictReader(open(os.path.join(tmp, ft.VERGLEICH_DATEI), encoding="utf-8-sig"), delimiter=";"))
check("Gleiches Modell, zwei Einstellungen nebeneinander",
      u[0]["modell-a | Tags"] == "Igel, Laub, Garten" and u[0]["modell-a (ohne Vorlage) | Tags"] == "Rose, Beet, Sonne", list(u[0].keys()))
check("CSV-Name trägt die Bezeichnung", glob.glob(os.path.join(tmp, "_Tagging_Vergleich_*_ohne_Vorlage.csv")))
check("Keine Schreibvorgänge im Vergleich", not geschrieben)

print("6) Parameter --vergleich")
o = tempfile.mkdtemp()
ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = ""
with contextlib.redirect_stdout(io.StringIO()): r = ft.start_auswahl([o, "--vergleich", "ohne Vorlage", "--ohne-fragen"])
check("--vergleich NAME: Modus an, Bezeichnung gesetzt", r[0] and ft.NUR_VERGLEICHEN and ft.VERGLEICH_NAME == "ohne Vorlage")
ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = "alt"
with contextlib.redirect_stdout(io.StringIO()): ft.start_auswahl([o, "--vergleich", "--ohne-fragen"])
check("--vergleich ohne Namen: Modus an, Bezeichnung aus Einstellungen", ft.NUR_VERGLEICHEN and ft.VERGLEICH_NAME == "alt")
ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = ""
with contextlib.redirect_stdout(io.StringIO()): ft.start_auswahl([o, "--ohne-fragen"])
check("Ohne Parameter bleibt der Modus aus", ft.NUR_VERGLEICHEN is False)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v14_bildgroesse.py
# ====================================================================================================
DATEIEN['test_v14_bildgroesse.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft mit ECHTEM Pillow, wie groß die Kopie für die KI ist (MAX_BILDSEITE) - und dass das Foto unverändert bleibt.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, base64, tempfile, importlib.util, contextlib, hashlib

try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow ist nicht installiert (python -m pip install pillow)")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:            # nur fehlende Pakete durch Attrappen ersetzen
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def ki_groesse(pfad):
    daten = base64.b64decode(ft.bild_zu_base64(pfad))
    return Image.open(io.BytesIO(daten)).size

tmp = tempfile.mkdtemp()
foto = os.path.join(tmp, "gross.jpg")
Image.new("RGB", (3000, 2000), (40, 120, 200)).save(foto, "JPEG", quality=95)
vorher = hashlib.sha256(open(foto, "rb").read()).hexdigest()

print("1) Kopie für die KI")
ft.MAX_BILDSEITE = 1536
check("MAX_BILDSEITE = 1536 -> 1536 x 1024", ki_groesse(foto) == (1536, 1024), ki_groesse(foto))
ft.MAX_BILDSEITE = 2048
check("MAX_BILDSEITE = 2048 -> 2048 x 1365", ki_groesse(foto) == (2048, 1365), ki_groesse(foto))
ft.MAX_BILDSEITE = 0
check("MAX_BILDSEITE = 0 -> Originalgröße 3000 x 2000", ki_groesse(foto) == (3000, 2000), ki_groesse(foto))
ft.MAX_BILDSEITE = 5000
check("Kleinere Bilder werden nie vergrößert", ki_groesse(foto) == (3000, 2000))

print("2) Das Foto auf der Platte")
check("Foto Byte für Byte unverändert", hashlib.sha256(open(foto, "rb").read()).hexdigest() == vorher)

print("3) Hinweis beim Start bei MAX_BILDSEITE = 0")
NS = types.SimpleNamespace
ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = True   # Vergleich: nichts wird geschrieben
ft.SPERR_DATEI = os.path.join(tmp, "t.lock"); ft.GPS_ZU_ORT_AUFLOESEN = False
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): {"SourceFile": foto}}
ft.waehle_modell = lambda: "m"
ft.analysiere_bild = lambda *a: ("x", ["Blau", "Fläche", "Test"])
for wert, erwartet in ((0, True), (1536, False)):
    ft.MAX_BILDSEITE = wert
    out = io.StringIO()
    with contextlib.redirect_stdout(out): ft.main()
    check(f"MAX_BILDSEITE = {wert}: Hinweis {'erscheint' if erwartet else 'erscheint nicht'}",
          ("MAX_BILDSEITE = 0" in out.getvalue()) == erwartet)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v14_korrekturen.py
# ====================================================================================================
DATEIEN['test_v14_korrekturen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, glob, tempfile, importlib.util, contextlib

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

geschrieben = []
def fake_exiftool(args, **k):
    if "-j" in args: return NS(stdout="[]", stderr="")
    geschrieben.append(args); return NS(stdout="    1 image files updated", stderr="")

def ordner(n=1, meta=None):
    tmp = tempfile.mkdtemp(); bilder = {}
    for i in range(n):
        p = os.path.join(tmp, f"{i:02d}.jpg"); open(p, "wb").write(b"\xff\xd8BILD")
        bilder[os.path.normpath(p)] = dict({"SourceFile": p, "Subject": ["Urlaub2020"]}, **(meta or {}))
    return tmp, bilder

def lauf(tmp, bilder, ki, vergleich=False, sperr_datei=None):
    ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = vergleich; ft.VERGLEICH_NAME = ""
    ft.SICHERUNG_ERSTELLEN = False; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.PROBELAUF_ANZAHL = 0
    ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False; ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
    ft.KI_MIN_TAGS = 3; ft.KI_MAX_TAGS = 10; ft.KI_MAX_FEHLER_FOLGE = 5
    ft.SPERR_DATEI = sperr_datei or os.path.join(tempfile.mkdtemp(), "t.lock")
    ft.lese_alle_metadaten = lambda o: bilder
    ft.waehle_modell = lambda: "modell-a"
    ft.analysiere_bild = ki
    ft.run_exiftool = fake_exiftool
    geschrieben.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out): ft.main()
    return out.getvalue()

def csv_status(tmp, art="Auswertung"):
    import csv
    d = sorted(glob.glob(os.path.join(tmp, f"_Tagging_{art}_*.csv")))
    return [z["Status"] for z in csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";")] if d else []

print("A) Ortstag unter KI-Tags/ bleibt ohne Protokoll erhalten (Fehler aus v13)")
ft.KI_TAGS_ERSETZEN = True; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True; ft.DIGIKAM_KI_ELTERNTAG = "KI-Tags"
ft.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.SICHERUNG_ERSTELLEN = False
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False; ft.KI_MIN_TAGS = 3
meta = {"Subject": ["Urlaub2020", "Fuchs", "Wels"], "TagsList": ["Reisen/Urlaub2020", "KI-Tags/Fuchs", "KI-Tags/Wels"], "City": "Wels"}
plan_merker = {}
def fake_schreibe(pfad, b, plan, vb, od, **k): plan_merker["p"] = plan
ft.schreibe_metadaten = fake_schreibe
ft.analysiere_bild = lambda *a: ("B", ["Igel", "Laub", "Garten"])
tmp = tempfile.mkdtemp(); ft.BILD_ORDNER = tmp
kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, "p.json"), "alt_csv": {}}
with stumm(): ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), meta, "m", "p", kx, 1, 1)
p = plan_merker["p"]
check("Wels bleibt in Subject", "Wels" in p["subject"] and "Fuchs" not in p["subject"], p["subject"])
check("KI-Tags/Wels bleibt in der TagsList, KI-Tags/Fuchs ersetzt", "KI-Tags/Wels" in p["tagslist"] and "KI-Tags/Fuchs" not in p["tagslist"], p["tagslist"])
kx_leer = {"protokoll": {}, "alt_csv": {}}   # frisch: der Lauf oben hat für a.jpg schon ein Protokoll angelegt
check("hole_alte_ki mit meta liefert KI-Tags-Pfade", ft.hole_alte_ki(kx_leer, "a.jpg", meta)["tagslist"] == ["KI-Tags/Fuchs", "KI-Tags/Wels"])
check("hole_alte_ki ohne meta wie bisher", ft.hole_alte_ki(kx_leer, "a.jpg")["tagslist"] == [])
check("Nach dem Lauf steht Wels als KI-Tag im Protokoll", "Wels" in kx["protokoll"]["a.jpg"]["subject"])
kx_p = dict(kx, protokoll={"a.jpg": {"subject": [], "tagslist": []}})
check("Mit Protokoll gilt nur das Protokoll", ft.hole_alte_ki(kx_p, "a.jpg", meta) == {"subject": [], "tagslist": []})
meta_ohne_ort = dict(meta, City="Linz")
kx2 = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, "p2.json"), "alt_csv": {}}
with stumm(): ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), meta_ohne_ort, "m", "p", kx2, 1, 1)
check("Passt der Ort nicht mehr zur Datei, wird der alte Ortstag ersetzt", "Wels" not in plan_merker["p"]["subject"], plan_merker["p"]["subject"])

print("B) Zu wenige KI-Tags")
spec2 = importlib.util.spec_from_file_location("ft2", SKRIPT)
ft = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(ft)
tmp, bilder = ordner(8)
out = lauf(tmp, bilder, lambda *a: ("Ein Dokument.", ["Dokument", "Text"]))
st = csv_status(tmp)
check("8 schlichte Bilder mit je 2 Tags: kein Abbruch", len(st) == 8 and "KI-Fehler in Folge" not in out, (len(st), out[-200:]))
check("Status 'Übersprungen (zu wenige KI-Tags ...)'", all(s.startswith("Übersprungen (zu wenige KI-Tags: 2") for s in st), st[:2])
check("Nichts geschrieben", not geschrieben)
tmp, bilder = ordner(8)
out = lauf(tmp, bilder, lambda *a: ("x", []))
check("Leere Antworten: Abbruch nach 5", len(csv_status(tmp)) == 5 and "5 KI-Fehler in Folge" in out)
tmp, bilder = ordner(1)
lauf(tmp, bilder, lambda *a: ("Ein Dokument.", ["Dokument"]), vergleich=True)
import csv
u = list(csv.DictReader(open(os.path.join(tmp, ft.VERGLEICH_DATEI), encoding="utf-8-sig"), delimiter=";"))
check("Vergleichsübersicht zeigt 'Übersprungen'", u[0]["modell-a | Tags"].startswith("(Übersprungen"), u[0]["modell-a | Tags"])

print("C) Sperrdatei nicht anlegbar")
tmp, bilder = ordner(1)
out = lauf(tmp, bilder, lambda *a: ("x", ["Igel", "Laub", "Garten"]), sperr_datei=tempfile.mkdtemp())   # Ordner statt Datei
check("Schreibender Lauf ohne Doppelstart-Schutz: klarer Abbruch, nichts geschrieben (Schritt 43)",
      "Doppelstart-Schutz konnte nicht eingerichtet werden" in out and len(geschrieben) == 0, out[-300:])
out = lauf(tmp, bilder, lambda *a: ("x", ["Igel", "Laub", "Garten"]), vergleich=True, sperr_datei=tempfile.mkdtemp())
check("Vergleichsmodus (schreibt keine Fotos) läuft ohne Sperre weiter",
      "Doppelstart-Schutz" not in out and "[Vergleich]" in out and len(geschrieben) == 0, out[-300:])
check("Keine falsche Meldung 'läuft bereits'", "läuft auf diesem PC bereits" not in out)

print("D) KI-Antwort mit Text und Klammern vor dem JSON")
vm = {}
check("Text mit {Platzhalter} vor dem JSON",
      ft.parse_ki_antwort('Format {beschreibung, tags}: {"beschreibung": "x", "tags": ["Hund", "Wiese", "Baum"]}', vm)[1] == ["Hund", "Wiese", "Baum"])
check("Fremdes JSON-Objekt davor wird übergangen",
      ft.parse_ki_antwort('{"hinweis": 1} {"beschreibung": "y", "tags": ["Igel", "Moos"]}', vm) == ("Y", ["Igel", "Moos"]))
# (Schritt 122: Beispielwort „Laub“ ersetzt - ist jetzt Synonym für „Blatt“)
check("Verschachtelt: inneres Objekt mit tags", ft.parse_ki_antwort('{"ergebnis": {"tags": ["Katze", "Sofa"]}}', vm)[1] == ["Katze", "Sofa"])
try: ft.parse_ki_antwort('{kaputt} und {"auch": "nichts"}', vm); r = "kein Fehler"
except ValueError as e: r = "ValueError"
check("Kein passendes Objekt -> sauberer Fehler", r == "ValueError")
check("Denkmodell weiterhin korrekt", ft.parse_ki_antwort('Entwurf {"tags": ["E"]}</think>{"beschreibung": "z", "tags": ["Rose", "Beet"]}', vm)[1] == ["Rose", "Beet"])

print("F) Sicherung eines schon bearbeiteten Bildes wird nie ersetzt")
basis = tempfile.mkdtemp(); bild = os.path.join(basis, "a.png")
original = b"\x89PNG-ORIGINAL" * 100
open(bild, "wb").write(original)
ft.SICHERUNG_ORDNER = os.path.join(basis, "Sicherung"); ft.BILD_ORDNER = basis
ft.sichere_original(bild)
open(bild, "wb").write(original + b"METADATEN-AM-ENDE")      # Format, das Metadaten hinten anhängt
ft.sichere_original(bild, bild_bearbeitet=True)
check("Mit Marker: Sicherung bleibt das Original", open(ft.sicherungs_ziel(bild), "rb").read() == original)
ziel = ft.sicherungs_ziel(bild)
open(ziel, "wb").write(original[:300])                        # halbe Kopie aus v10, Bild noch unbearbeitet
open(bild, "wb").write(original)
with stumm(): ft.sichere_original(bild, bild_bearbeitet=False)
check("Ohne Marker: halbe v10-Kopie wird weiterhin repariert", open(ziel, "rb").read() == original)

print("E) Rückgabewerte der Testdateien")
hier = os.path.dirname(os.path.abspath(__file__))
ohne = [os.path.basename(f) for f in glob.glob(os.path.join(hier, "test_*.py"))
        if "sys.exit(1 if fail else 0)" not in open(f, encoding="utf-8").read()]
check("Alle Testdateien setzen den Rückgabewert", not ohne, ohne)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v15_aufnahmezeit_ort_synonyme.py
# ====================================================================================================
DATEIEN['test_v15_aufnahmezeit_ort_synonyme.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft die Neuerungen aus v15: Aufnahmezeit an die KI, Ortsnamen-Vorsilben, erweiterte Synonyme,
# einmaliges Ergänzen der Synonyme in gespeicherten Oberflächen-Einstellungen, Probelauf-Restzeit.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, glob, json, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:            # nur fehlende Pakete durch Attrappen ersetzen
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

print("1) Aufnahmezeit aus den Bilddaten")
check("DateTimeOriginal", ft.aufnahmezeit_text({"DateTimeOriginal": "2020:02:16 17:57:34"}) == "16.02.2020, 17:57 Uhr")
check("Ersatz: CreateDate", ft.aufnahmezeit_text({"CreateDate": "2020:02:15 07:33:07"}) == "15.02.2020, 07:33 Uhr")
check("Ersatz: XMP DateCreated mit T und Zeitzone",
      ft.aufnahmezeit_text({"DateCreated": "2021-07-04T09:05:00+02:00"}) == "04.07.2021, 09:05 Uhr")
check("Leeres Datum 0000:00:00 wird ignoriert", ft.aufnahmezeit_text({"DateTimeOriginal": "0000:00:00 00:00:00"}) == "")
check("Ohne Datum: leer", ft.aufnahmezeit_text({}) == "")
check("Nur Datum ohne Uhrzeit: leer (keine Tageszeit möglich)", ft.aufnahmezeit_text({"DateTimeOriginal": "2020:02:16"}) == "")

print("2) Hinweis für die KI")
ft.AUFNAHMEZEIT_AN_KI = True
h = ft.aufnahmezeit_hinweis({"DateTimeOriginal": "2020:02:16 17:57:34"})
check("Hinweis enthält die Zeit", "16.02.2020, 17:57 Uhr" in h, h)
check("Hinweis verbietet Jahreszeit-Ableitung", "KEINE Jahreszeit" in h)
check("Ohne Datum kein Hinweis", ft.aufnahmezeit_hinweis({}) == "")
ft.AUFNAHMEZEIT_AN_KI = False
check("Schalter aus: kein Hinweis", ft.aufnahmezeit_hinweis({"DateTimeOriginal": "2020:02:16 17:57:34"}) == "")

print("3) Hinweis landet am ENDE der Anfrage (Vergleichsmodus, nichts wird geschrieben)")
tmp = tempfile.mkdtemp()
foto = os.path.join(tmp, "a.jpg"); open(foto, "wb").write(b"x")
ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = True; ft.PROBELAUF_ANZAHL = 0
ft.SPERR_DATEI = os.path.join(tmp, "t.lock"); ft.GPS_ZU_ORT_AUFLOESEN = False; ft.CSV_EXPORTIEREN = False
ft.waehle_modell = lambda: "m"
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): {"SourceFile": foto, "DateTimeOriginal": "2020:02:16 17:57:34"}}
gesehen = []
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: (gesehen.append(prompt), ("Sonnenuntergang.", ["Sonne", "Hügel", "Terrasse"]))[1]
for an in (True, False):
    ft.AUFNAHMEZEIT_AN_KI = an; gesehen.clear()
    with contextlib.redirect_stdout(io.StringIO()): ft.main()
    p = gesehen[0] if gesehen else ""
    basis = ft.baue_prompt([])
    if an:
        check("An: Prompt beginnt mit dem festen Teil (Zwischenspeicher bleibt nutzbar)", p.startswith(basis[:200]), p[:80])
        check("An: Zeit-Hinweis steht am Ende", p.rstrip().endswith("Jahreszeit ab.") and "17:57 Uhr" in p, p[-120:])
        check("Hinweis enthält keine abschreibbaren Beispielsätze", "Sonne tief am Morgen" not in p)
    else:
        check("Aus: kein Zeit-Hinweis im Prompt", "Aufnahmezeitpunkt" not in p)

print("3b) Ordnernamen als Hinweis auf Anlass und Ort (Schritt 60)")
check("Standard: an", ft.ORDNERNAME_AN_KI is True)
for roh, soll in (("Kinder_Firmung_20190518", "Kinder Firmung 2019"), ("2016-06-18 Großglockner", "2016 Großglockner"),
                  ("2008_1224Weihnachten_Kinder_08", "2008 Weihnachten Kinder"), ("01-11-2014", ""),
                  ("100CANON", ""), ("Homag_Jänner_2020", "Homag Jänner 2020"), ("Urlaub.Zadar", "Urlaub Zadar")):
    check(f"Ordnername bereinigt: {roh!r} -> {soll!r}", ft.bereinige_ordnername(roh) == soll, ft.bereinige_ordnername(roh))
ob = os.path.join(tempfile.mkdtemp(), "Kinder")
ft.BILD_ORDNER = ob
b = ft.ordner_begriffe(os.path.join(ob, "Kinder_Firmung_20190518", "Bilder", "Messe", "a.jpg"))
check("Vom Bilderordner bis zum Foto, allgemeine Namen ('Bilder') weg", b == ["Kinder", "Kinder Firmung 2019", "Messe"], b)
b = ft.ordner_begriffe(os.path.join(ob, "DCIM", "100CANON", "a.jpg"))
check("Nur allgemeine Unterordner: nur der Bilderordner", b == ["Kinder"], b)
ft.BILD_ORDNER = os.path.join(tempfile.mkdtemp(), "Bilder")
check("Bilderordner 'Bilder', Foto direkt darin: kein Hinweis", ft.ordner_hinweis(os.path.join(ft.BILD_ORDNER, "a.jpg")) == "")
b = ft.ordner_begriffe(os.path.join(ft.BILD_ORDNER, "Reisen", "Europa", "2019", "Italien", "Rom", "Kolosseum", "a.jpg"))
check("Höchstens die letzten 4 Ordner, reine Zahlen fallen weg", b == ["Europa", "Italien", "Rom", "Kolosseum"], b)
ft.BILD_ORDNER = ob
h = ft.ordner_hinweis(os.path.join(ob, "Kinder_Firmung_20190518", "a.jpg"))
check("Hinweis nennt den Ordner und verbietet Personennamen/Jahreszahlen als Tag",
      '"Kinder / Kinder Firmung 2019"' in h and "keine Personennamen" in h and "Keine Jahreszahlen" in h, h)
ft.ORDNERNAME_AN_KI = False
check("Schalter aus: kein Hinweis", ft.ordner_hinweis(os.path.join(ob, "Kinder_Firmung_20190518", "a.jpg")) == "")
ft.ORDNERNAME_AN_KI = True
uo = os.path.join(ob, "Hochzeit_2025"); os.makedirs(uo)
foto2 = os.path.join(uo, "b.jpg"); open(foto2, "wb").write(b"x")
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto2): {"SourceFile": foto2, "DateTimeOriginal": "2025:07:04 15:00:00"}}
ft.SPERR_DATEI = os.path.join(ob, "t.lock"); ft.AUFNAHMEZEIT_AN_KI = True; gesehen.clear()
with contextlib.redirect_stdout(io.StringIO()): ft.main()
p = gesehen[0] if gesehen else ""
check("Lauf: Ordnerhinweis in der Anfrage, nach dem festen Teil und vor der Aufnahmezeit",
      '"Kinder / Hochzeit 2025"' in p and p.index("Hochzeit 2025") < p.index("Aufnahmezeitpunkt")
      and p.startswith(ft.baue_prompt([])[:200]), p[-500:])

print("3c) Absicherung des Ordnerhinweises (Schritt 61)")
ft.BILD_ORDNER = ob; ft.ORDNERNAME_AN_KI = True
fp = os.path.join(ob, "Kinder_Firmung_20190518", "Messe", "a.jpg")
t, h = ft.pruefe_ordner_tags(["Kirche", "Kinder Firmung", "Firmung", "Priester"], fp)
check("Mehrteiliger Tag nur aus Ordnerwörtern fällt weg, 'Firmung' allein bleibt", t == ["Kirche", "Firmung", "Priester"]
      and "Ordnername-Tag weggelassen: Kinder Firmung" in h, (t, h))
t, h = ft.pruefe_ordner_tags(["Firmaung", "Kirche"], fp)
check("Tippfehler eines Ordnerworts (ab 7 Buchstaben) wird korrigiert", t == ["Firmung", "Kirche"]
      and "Firmaung -> Firmung" in h, (t, h))
t, h = ft.pruefe_ordner_tags(["Firmaung", "Firmung"], fp)
check("Korrektur ergibt keine Dublette", t == ["Firmung"], t)
t, h = ft.pruefe_ordner_tags(["Messer", "Rinder", "Weißer Hund"], fp)
check("Kurze Ordnerwörter (Messe, Kinder): keine Korrektur; Tags mit fremden Wörtern bleiben",
      t == ["Messer", "Rinder", "Weißer Hund"] and h == "", (t, h))
ft.ORDNERNAME_AN_KI = False
check("Ordnerhinweis aus: keine Änderung", ft.pruefe_ordner_tags(["Kinder Firmung"], fp) == (["Kinder Firmung"], ""))
ft.ORDNERNAME_AN_KI = True
ft.UNERWUENSCHTE_TAGS = {"kinder"}
r = ft.bereinige_ki_tags(["Kinder", "Kinder Firmung", "Kinderzimmer", "Kirche"], {})
check("Eigenes unerwünschtes Wort auch in mehrteiligen Tags, nicht in zusammengesetzten Wörtern",
      r == ["Kinderzimmer", "Kirche"], r)
ft.UNERWUENSCHTE_TAGS = set()
uo3 = os.path.join(ob, "Kinder_Firmung_2019"); os.makedirs(uo3)
foto3 = os.path.join(uo3, "c.jpg"); open(foto3, "wb").write(b"x")
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto3): {"SourceFile": foto3}}
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: ("Firmung in einer Kirche.", ["Kirche", "Kinder Firmung", "Firmaung", "Priester"])
ft.CSV_EXPORTIEREN = True
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Lauf: KI-Tags abgesichert, Hinweis in der CSV", zz.get("KI_Antwort_Tags") == "Kirche, Firmung, Priester"
      and "Ordnername-Tag weggelassen" in zz.get("Hinweis", "") and "Firmaung -> Firmung" in zz.get("Hinweis", ""), zz)
ft.CSV_EXPORTIEREN = False

print("3d) Höchstens 2 Hauptkategorien je Foto (Schritt 62)")
hk_vorher = list(ft.HAUPTKATEGORIEN)
ft.HAUPTKATEGORIEN = ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]
check("Standard: 2", ft.MAX_HAUPTKATEGORIEN == 2)
t, w = ft.begrenze_hauptkategorien(["Firmung", "Familie", "Kirche", "freunde", "Urlaub", "Kerze", "Geburtstag"])
check("Die ersten 2 bleiben (Groß-/Kleinschreibung egal), übrige Tags unberührt",
      t == ["Firmung", "Familie", "Kirche", "freunde", "Kerze"] and w == ["Urlaub", "Geburtstag"], (t, w))
ft.MAX_HAUPTKATEGORIEN = 0
check("0 = keine Grenze", ft.begrenze_hauptkategorien(["Familie", "Freunde", "Urlaub"]) == (["Familie", "Freunde", "Urlaub"], []))
ft.MAX_HAUPTKATEGORIEN = 2
foto4 = os.path.join(uo3, "d.jpg"); open(foto4, "wb").write(b"x")
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto4): {"SourceFile": foto4}}
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: ("Gruppe vor einem Haus.",
                                                         ["Familie", "Freunde", "Urlaub", "Ausflug", "Haus", "Hecke"])
ft.CSV_EXPORTIEREN = True
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Lauf: KI-Tags begrenzt, Hinweis in der CSV", zz.get("KI_Antwort_Tags") == "Familie, Freunde, Haus, Hecke"
      and "Hauptkategorien begrenzt (weggelassen: Urlaub, Ausflug)" in zz.get("Hinweis", ""), zz)
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: ("Festlich gekleidete Gruppe vor einem Haus.",
                                                         ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier"])
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Nur Hauptkategorien: 2 bleiben, Foto wird trotzdem getaggt (Mindestzahl zählt die KI-Antwort)",
      zz.get("Status") == "Vergleich" and zz.get("KI_Antwort_Tags") == "Familie, Freunde", zz)   # Test im Vergleichsmodus
check("Auch nach Nachfrage nur Hauptkategorien: Hinweis in der CSV",
      "KI nennt fast nur Hauptkategorien (auch nach Nachfrage)" in zz.get("Hinweis", ""), zz.get("Hinweis"))

print("3d) Abgeschriebene Hauptkategorien-Liste: einmal nachfragen (Schritt 67)")
check("Schablone: 6 Hauptkategorien", ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]))
check("Schablone: 4 Hauptkategorien + 1 anderer Tag", ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub", "Ausflug", "Haus"]))
check("Keine Schablone: 4 Hauptkategorien + 2 konkrete Tags",
      not ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub", "Ausflug", "Haus", "Hecke"]))
check("Keine Schablone: 3 Hauptkategorien", not ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub"]))
check("Keine Schablone: leer", not ft.ist_kategorien_schablone([]))
anfragen = []
def ki_schablone_dann_gut(pfad, modell, prompt, vmap):
    anfragen.append(prompt)
    if sys.modules["ft_inhalt"].anfrage("nachfrage") in prompt:
        return "Jugendliche mit Kerzen vor einem Haus.", ["Firmung", "Jugendliche", "Kerze", "Haus"]
    return "Gruppe vor einem Haus.", ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]
satz = ft.hauptkategorien_satz()
check("Nachfrage-Anfrage: ohne Hauptkategorien-Liste, mit Zusatz am Ende",
      satz and satz in ft.baue_prompt([]) and satz not in ft.nachfrage_prompt(ft.baue_prompt([]) + " Ordner X.")
      and ft.nachfrage_prompt(ft.baue_prompt([]) + " Ordner X.").endswith(" Ordner X." + sys.modules["ft_inhalt"].anfrage("nachfrage")))
ft.analysiere_bild = ki_schablone_dann_gut
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Nachfrage: zwei Anfragen, die zweite mit dem Zusatz und ohne die Liste",
      len(anfragen) == 2 and sys.modules["ft_inhalt"].anfrage("nachfrage") in anfragen[1] and sys.modules["ft_inhalt"].anfrage("nachfrage") not in anfragen[0]
      and satz in anfragen[0] and satz not in anfragen[1], len(anfragen))
check("Nachfrage erfolgreich: konkrete Tags der zweiten Antwort, die 2 Oberbegriffe der ersten hinten dran",
      zz.get("KI_Antwort_Tags") == "Firmung, Jugendliche, Kerze, Haus, Familie, Freunde"
      and zz.get("Neu_Beschreibung") == "Jugendliche mit Kerzen vor einem Haus.", zz)
check("Nachfrage erfolgreich: Hinweis 'Nachgefragt', nicht auf der Liste 'Bitte ansehen'",
      "Nachgefragt" in zz.get("Hinweis", "") and ft.grund_zum_ansehen(zz) is None, zz.get("Hinweis"))
def ki_nachfrage_fehler(pfad, modell, prompt, vmap):
    anfragen.append(prompt)
    if sys.modules["ft_inhalt"].anfrage("nachfrage") in prompt:
        raise RuntimeError("LM Studio weg")
    return "Gruppe vor einem Haus.", ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]
ft.analysiere_bild = ki_nachfrage_fehler
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Nachfrage scheitert: erste Antwort gilt, kein Fehler, auf der Liste 'Bitte ansehen'",
      zz.get("Status") == "Vergleich" and zz.get("KI_Antwort_Tags") == "Familie, Freunde"
      and ft.grund_zum_ansehen(zz) == "KI nennt fast nur Hauptkategorien", zz)
ft.KATEGORIEN_NACHFRAGE = False; anfragen.clear()
ft.analysiere_bild = ki_schablone_dann_gut
with contextlib.redirect_stdout(io.StringIO()): ft.main()
check("KATEGORIEN_NACHFRAGE = False: nur eine Anfrage", len(anfragen) == 1, len(anfragen))
ft.KATEGORIEN_NACHFRAGE = True
ft.CSV_EXPORTIEREN = False; ft.HAUPTKATEGORIEN = hk_vorher

print("4) Ortsnamen-Vorsilben")
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]
check("Parroquia San José -> San José", ft.bereinige_ortsname("Parroquia San José") == "San José")
check("Groß-/Kleinschreibung egal", ft.bereinige_ortsname("parroquia  San José") == "San José")
check("Nur ganzes Wort (Parroquiano bleibt)", ft.bereinige_ortsname("Parroquiano Sur") == "Parroquiano Sur")
check("Nur die Vorsilbe allein bleibt stehen", ft.bereinige_ortsname("Parroquia") == "Parroquia")
check("Andere Orte unverändert", ft.bereinige_ortsname("Hallbergmoos") == "Hallbergmoos")
_e_quelle = open(os.path.join(os.path.dirname(os.path.abspath(SKRIPT)), "ft_einstellungen.py"),
                 encoding="utf-8").read()                                  # Standard im Programm
check("Schritt 199: Standard enthält Gemeinde/Marktgemeinde/Stadtgemeinde",
      'ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia", "Gemeinde", "Marktgemeinde", "Stadtgemeinde"]' in _e_quelle)
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia", "Gemeinde", "Marktgemeinde", "Stadtgemeinde"]
check("Schritt 199: Marktgemeinde Musterdorf -> Musterdorf",
      ft.bereinige_ortsname("Marktgemeinde Musterdorf") == "Musterdorf")
check("Schritt 199: Gemeinde Beispielstadt -> Beispielstadt",
      ft.bereinige_ortsname("Gemeinde Beispielstadt") == "Beispielstadt")
check("Schritt 199: Gemeindeberg bleibt (nur ganzes Wort)", ft.bereinige_ortsname("Gemeindeberg") == "Gemeindeberg")
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = []
check("Liste leer: nichts entfernt", ft.bereinige_ortsname("Parroquia San José") == "Parroquia San José")
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]
class Ort:
    raw = {"address": {"suburb": "Parroquia San José", "state": "La Guaira", "country": "Venezuela"}}
ft.geolocator = types.SimpleNamespace(reverse=lambda *a, **k: Ort())
ft.time.sleep = lambda s: None
ft.geo_cache.clear(); ft.geo_abgeschaltet = False
o = ft.ermittle_ortsdaten(10.6, -67.03)
check("Ortsauflösung liefert bereinigten Ort", o and o["ort"] == "San José" and o["bundesland"] == "La Guaira", o)
check("Ortstags bereinigt", ft.ort_tags(o, {}) == ["San José", "La Guaira", "Venezuela"], ft.ort_tags(o, {}))

print("5) Erweiterte Synonyme")
eingebaut = {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}
check("Alle Synonym-Schlüssel kleingeschrieben", all(k == k.lower() for k in eingebaut),
      [k for k in eingebaut if k != k.lower()])
r = ft.bereinige_ki_tags(["Flugzeuge", "Smartphone", "Steeringwheel", "Katzendie", "Tarmac", "Durchgangsmagnet"], {})
check("Mehrzahl, Dubletten, Englisch, Kunstwörter", r == ["Flugzeug", "Handy", "Lenkrad", "Katze", "Vorfeld", "Metalldetektor"], r)
r = ft.bereinige_ki_tags(["Telefon", "Handy", "Selbstporträt", "Selfie"], {})
check("Gleiche Bedeutung fällt zusammen", r == ["Handy", "Selfie"], r)
# Schritt 122: „palmen = Palme“ ist jetzt ein Synonym (Bibliothek-Synonyme gehen vor) - Beispiel ohne Synonym
r = ft.bereinige_ki_tags(["Kakteen"], {"kakteen": "Kakteen"})
check("Begriffe aus dem Bestand bleiben (Kakteen nicht verändert)", r == ["Kakteen"], r)

print("5b) Tageszeit-Prüfung")
ft.TAGESZEIT_PRUEFEN = True
def tz(tags, zeit):
    return ft.pruefe_tageszeit(list(tags), {"DateTimeOriginal": zeit} if zeit else {})
r, h = tz(["Flugzeug", "Sonnenuntergang"], "2020:02:15 07:33:07")
check("07:33 Sonnenuntergang -> Sonnenaufgang", r == ["Flugzeug", "Sonnenaufgang"] and "07" not in h[:0], (r, h))
r, h = tz(["Strand", "Sonnenuntergang"], "2020:02:16 12:37:56")
check("12:37 Sonnenuntergang entfernt", r == ["Strand"] and "entfernt" in h, (r, h))
r, h = tz(["Banknote", "Sonnenaufgang"], "2020:02:16 10:42:06")
check("10:42 Sonnenaufgang entfernt", r == ["Banknote"], (r, h))
r, h = tz(["Hügel", "Sonnenaufgang"], "2020:02:16 17:57:34")
check("17:57 Sonnenaufgang -> Sonnenuntergang", r == ["Hügel", "Sonnenuntergang"], (r, h))
r, h = tz(["Hügel", "Sonnenuntergang"], "2020:02:16 17:57:34")
check("17:57 Sonnenuntergang bleibt (kein Hinweis)", r == ["Hügel", "Sonnenuntergang"] and h == "", (r, h))
r, h = tz(["Sonnenaufgang", "Sonnenuntergang"], "2020:02:16 06:35:07")
check("06:35 beide -> nur Sonnenaufgang", r == ["Sonnenaufgang"], (r, h))
r, h = tz(["Sonnenuntergang"], None)
check("Ohne Aufnahmezeit: nichts geändert", r == ["Sonnenuntergang"] and h == "")
ft.TAGESZEIT_PRUEFEN = False
r, h = tz(["Sonnenuntergang"], "2020:02:16 12:37:56")
check("Schalter aus: nichts geändert", r == ["Sonnenuntergang"])
ft.TAGESZEIT_PRUEFEN = True
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): {"SourceFile": foto, "DateTimeOriginal": "2020:02:16 12:37:56"}}
ft.analysiere_bild = lambda *a: ("Strand.", ["Strand", "Meer", "Personen", "Sonnenuntergang"])
zeilen = []
alt_csv = ft.speichere_csv_bericht
ft.speichere_csv_bericht = lambda z, o: zeilen.extend(z)
ft.CSV_EXPORTIEREN = True
with contextlib.redirect_stdout(io.StringIO()): ft.main()
ft.speichere_csv_bericht = alt_csv; ft.CSV_EXPORTIEREN = False
z = zeilen[0] if zeilen else {}
check("Im Lauf: Tag entfernt und Hinweis in der CSV", "Sonnenuntergang" not in z.get("KI_Antwort_Tags", "x")
      and "Tageszeit korrigiert" in z.get("Hinweis", ""), (z.get("KI_Antwort_Tags"), z.get("Hinweis")))

print("5c) Großbuchstaben, fremde Schriftzeichen, Marken")
r = ft.bereinige_ki_tags(["FLUGZEUG", "TEILnehmer", "LKW", "USA", "Flughafen Terminal"], {})
check("FLUGZEUG/TEILnehmer normal, Abkürzungen bleiben", r == ["Flugzeug", "Teilnehmer", "LKW", "USA", "Flughafen Terminal"], r)
r = ft.bereinige_ki_tags(["an哪er", "Strand", "Пляж", "Café", "Señor"], {})
check("Fremde Schrift verworfen, Umlaute/Akzente bleiben", r == ["Strand", "Café", "Señor"], r)
r = ft.bereinige_ki_tags(["„Sonnenuntergang“", "‚Hafen‘", "«Berg»", "“See”"], {})
check("Typografische Anführungszeichen am Rand entfernt statt Tag verworfen (Schritt 42)",
      r == ["Sonnenuntergang", "Hafen", "Berg", "See"], r)
r = ft.bereinige_ki_tags(["SAMSUNG", "Dacia", "NOKIA", "xiaomi", "PHILIPS"], {})
check("Marken normal geschrieben", r == ["Samsung", "Dacia", "Nokia", "Xiaomi", "Philips"], r)
r = ft.bereinige_ki_tags(["IKEA", "Lego", "iphone", "bmw", "Coca Cola", "Macaw", "WHATSAPP"], {})
check("Marken mit besonderer Schreibweise", r == ["IKEA", "LEGO", "iPhone", "BMW", "Coca-Cola", "Ara", "WhatsApp"], r)
regeln = " ".join(ft.EINGEBAUTE_KI_REGELN)
check("Regel: Marken taggen", "Marken, Hersteller und Produktnamen" in regeln and "Samsung" in regeln)
check("Regel: keine Orte/Namen von Bildschirmen", "Keine Orte, Länder, Personennamen" in regeln)
check("Alte Regel 'keine Marken' ist weg", "Namen, Marken oder Daten" not in regeln)
marken_regel = next((r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Marken, Hersteller")), "")
check("Marken nur bei lesbarem Schriftzug, kein Raten nach Bemalung", "NUR wenn der Name als Logo oder Schriftzug" in marken_regel
      and "eindeutig erkennbar" not in marken_regel and "Lackierung" in marken_regel, marken_regel)
r = ft.bereinige_ki_tags(["Airport", "Galeria", "Strasse"], {})
check("Airport/Galeria/Strasse eingedeutscht", r == ["Flughafen", "Galerie", "Straße"], r)
r = ft.bereinige_ki_tags(["Mann", "Outdoor", "Außenbereich", "Freiland", "Innen", "Bench", "Cafe", "Paare", "Küsse"], {})
check("Füllwörter weg, Bench/Cafe/Paare/Küsse vereinheitlicht", r == ["Mann", "Bank", "Café", "Paar", "Kuss"], r)
check("Regel: Tierarten nur bei Eindeutigkeit", any(x.startswith("Tierarten nur nennen") and "Fisch" in x
                                                   for x in ft.EINGEBAUTE_KI_REGELN))
class Ort2:
    raw = {"address": {"hamlet": "Einzelhof", "municipality": "Musterdorf am See", "state": "Salzburg",
                       "country": "Österreich"}}
ft.geolocator = types.SimpleNamespace(reverse=lambda *a, **k: Ort2())
ft.geo_cache.clear()
o2 = ft.ermittle_ortsdaten(47.38, 13.0)
check("Gemeinde vor Weiler", o2 and o2["ort"] == "Musterdorf am See", o2)
class Ort3:
    raw = {"address": {"village": "Hintermoos", "hamlet": "Krallerwinkl", "municipality": "Maria Alm", "state": "Salzburg",
                       "country": "Österreich"}}
ft.geolocator = types.SimpleNamespace(reverse=lambda *a, **k: Ort3())
ft.geo_cache.clear()
o3 = ft.ermittle_ortsdaten(47.4, 12.9)
check("Dorf bleibt vor Gemeinde (Hintermoos)", o3 and o3["ort"] == "Hintermoos", o3)

print("5d) Vorhandene Tags als Kontext")
ft.VORHANDENE_TAGS_ALS_KONTEXT = True; ft.MAX_KONTEXT_TAGS = 30
meta_w = {"Subject": ["Wels", "Waller", "Fisch", "Mai 2019", "Max Mustermann", "Aal", "Wiese"],
          "PersonInImage": "Max Mustermann",
          "TagsList": ["Tiere/Wels", "Personen/Erika Musterfrau", "KI-Tags/Grasfeld"]}
kt = ft.kontext_tags(meta_w, ["Aal"])
check("Kontext: eigene Tags ja, Person/Datum/alte KI-Tags nein", kt == ["Wels", "Waller", "Fisch", "Wiese"], kt)
h = ft.kontext_hinweis(meta_w, ["Aal"])
check("Kontext-Hinweis enthält Tags und 'widersprich ihnen nicht'", "Wels, Waller" in h and "widersprich" in h
      and "Aal" not in h and "Mustermann" not in h and "Musterfrau" not in h, h)
check("Ohne eigene Tags kein Hinweis", ft.kontext_hinweis({}, []) == "")
ft.MAX_KONTEXT_TAGS = 2
check("Höchstzahl wird eingehalten", ft.kontext_tags(meta_w, ["Aal"]) == ["Wels", "Waller"])
ft.MAX_KONTEXT_TAGS = 30
ft.VORHANDENE_TAGS_ALS_KONTEXT = False
check("Schalter aus: kein Hinweis", ft.kontext_hinweis(meta_w, []) == "")
ft.VORHANDENE_TAGS_ALS_KONTEXT = True
ft.AUFNAHMEZEIT_AN_KI = True
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): dict(meta_w, SourceFile=foto, DateTimeOriginal="2019:05:26 13:30:10")}
gesehen.clear()
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: (gesehen.append(prompt), ("Ein Mann mit Fisch.", ["Fisch", "Mann", "Wiese"]))[1]
with contextlib.redirect_stdout(io.StringIO()): ft.main()
p = gesehen[0] if gesehen else ""
check("Im Lauf: fester Teil vorne, dann Zeit, dann Kontext am Ende",
      p.startswith(ft.baue_prompt([])[:200]) and p.index("Aufnahmezeitpunkt") < p.index("Vorhandene Schlagwörter"), p[-200:])
r = ft.bereinige_ki_tags(["Grasfeld", "Grasland"], {})
check("Grasfeld/Grasland -> Wiese", r == ["Wiese"], r)

print("6) Oberfläche: neue Synonyme einmalig in gespeicherte Einstellungen übernehmen")
paket = os.path.dirname(os.path.abspath(SKRIPT))
gui_datei = os.path.join(paket, "Fotiqueta.py")
try:
    import tkinter  # noqa: F401
    gui_da = os.path.isfile(gui_datei)
except ImportError:
    gui_da = False
if not gui_da:
    print("  (Oberfläche/tkinter nicht vorhanden - Teil 6 und 7 entfallen)")
else:
    ft.AUFNAHMEZEIT_AN_KI = True   # Standard wie im Skript (Schritt 199: Vorsilben mit Gemeinde/Markt-/Stadtgemeinde)
    ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia", "Gemeinde", "Marktgemeinde", "Stadtgemeinde"]
    sys.modules["Fotiqueta_kern"] = ft
    sys.path.insert(0, paket)                       # dateinamen_bereinigen.py liegt neben der Oberfläche
    gspec = importlib.util.spec_from_file_location("gui", gui_datei)
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")   # nie in die echte Bibliothek schreiben
    pf = os.path.join(tempfile.mkdtemp(), "gui.json")
    alt = {"TAG_SYNONYME": "hunde = Hund\nmeins = Meins", "BILD_ORDNER": tmp}
    json.dump(alt, open(pf, "w", encoding="utf-8"))
    w = gui.lade_einstellungen(pf)
    zeilen = w["TAG_SYNONYME"].splitlines()
    check("Eigener Eintrag bleibt im Feld 'Eigene Synonyme'", zeilen == ["meins = Meins"], zeilen)
    syn, _, _ = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    check("Eingebaute Einträge stehen in der Bibliothek (smartphone = Handy)", syn.get("smartphone") == "Handy")
    gui.speichere_einstellungen(dict(w, TAG_SYNONYME="meins = Meins"), pf)
    w2 = gui.lade_einstellungen(pf)
    check("Nach dem Speichern: eigene Einträge unverändert", w2["TAG_SYNONYME"] == "meins = Meins", w2["TAG_SYNONYME"])
    check("Neue Felder haben Standardwerte", w2["AUFNAHMEZEIT_AN_KI"] is True
          and w2["ORTSNAMEN_VORSILBEN_ENTFERNEN"] == "Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde"
          and w2["TAGESZEIT_PRUEFEN"] is True, w2["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
    json.dump({"TAG_SYNONYME": "hunde = Hund", "_synonyme_stand": 15}, open(pf, "w", encoding="utf-8"))
    gui.lade_einstellungen(pf)
    check("Marken-Synonyme kommen aus der Bibliothek", ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[0].get("ikea") == "IKEA")
    def wirksame_regeln(feld):
        """Regeln, die im Prompt landen: Regel-Bibliothek + Feld 'Eigene Regeln'."""
        ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
        ft.PROMPT_REGELN = [z for z in feld.splitlines() if z.strip()]
        try:
            return ft.ki_regeln()
        finally:
            ft.PROMPT_REGELN = []
    alte = "Tagge nur, was eindeutig ist.\n" + gui.ALTE_MARKEN_REGEL + "\nMeine eigene Regel."
    json.dump({"PROMPT_REGELN": alte, "_synonyme_stand": 16}, open(pf, "w", encoding="utf-8"))
    feld = gui.lade_einstellungen(pf)["PROMPT_REGELN"]
    r = wirksame_regeln(feld)
    check("Gespeicherte alte Marken-Regel wird ersetzt", gui.ALTE_MARKEN_REGEL not in r
          and any(z.startswith("Marken, Hersteller") for z in r), r)
    check("Eigene Regeln bleiben erhalten (im Feld)", feld.splitlines() == ["Tagge nur, was eindeutig ist.",
                                                                           "Meine eigene Regel."], feld)
    erste = "Regel A\n" + gui.ERSTE_MARKEN_REGEL_V15 + "\nKeine Orte, Länder, Personennamen oder Daten aus abgebildeten " \
            "Texten, Schildern, Bildschirmen oder Fotos ableiten."
    json.dump({"PROMPT_REGELN": erste, "_synonyme_stand": 16}, open(pf, "w", encoding="utf-8"))
    w3 = gui.lade_einstellungen(pf)
    r = wirksame_regeln(w3["PROMPT_REGELN"])
    check("Erste v15-Marken-Regel wird durch die strengere ersetzt", gui.ERSTE_MARKEN_REGEL_V15 not in r
          and any("NUR wenn der Name" in z for z in r) and sum(z.startswith("Marken,") for z in r) == 1, r)
    check("Neue Synonyme (airport) wirken über die Bibliothek",
          ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[0].get("airport") == "Flughafen")
    json.dump({"PROMPT_REGELN": "Regel A\nMeine Regel", "UNERWUENSCHTE_TAGS": "bild, foto, meinwort",
               "_synonyme_stand": 17}, open(pf, "w", encoding="utf-8"))
    w4 = gui.lade_einstellungen(pf)
    r4 = wirksame_regeln(w4["PROMPT_REGELN"])
    check("Stand 17: Tierarten-Regel wirkt, eigene Regeln bleiben im Feld",
          any(z.startswith("Tierarten nur nennen") for z in r4) and "Meine Regel" in w4["PROMPT_REGELN"].splitlines(), r4)
    check("Unerwünschte Tags: im Feld bleibt nur das eigene Wort", w4["UNERWUENSCHTE_TAGS"] == "meinwort",
          w4["UNERWUENSCHTE_TAGS"])
    check("Füllwörter (outdoor, außenbereich) kommen aus der Bibliothek",
          {"outdoor", "außenbereich"} <= ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[1])
    gui.speichere_einstellungen(dict(w4, PROMPT_REGELN="Regel A"), pf)
    check("Nach dem Speichern: Feld bleibt, wie gespeichert",
          gui.lade_einstellungen(pf)["PROMPT_REGELN"] == "Regel A")
    check("Fenstertitel V26.12.01", gui.TITEL == "Fotiqueta – der lokale Foto-Tagger V26.12.01")

    print("7) Oberfläche: Restzeit beim Probelauf")
    # Schritt 211: die Oberfläche wertet die Kennung der Zeile aus (ft_ausgabe), nicht mehr den Text
    def bild(nr, gesamt, bearbeitet=False):
        return {"art": "bild", "nr": nr, "gesamt": gesamt, "bearbeitet": bearbeitet}
    bestand = lambda n: {"art": "bestand", "gesamt": n, "getaggt": 0, "offen": n}
    class W:
        def __init__(s): s.w = {}
        def configure(s, **k): s.w.update(k)
    uhr = [1000.0]
    gui.time.time = lambda: uhr[0]
    o = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                              erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.ft.PROBELAUF_ANZAHL = 100
    gui.App.aktualisiere_fortschritt(o, "Bestandsaufnahme: 1.352 Bilder", bestand(1352))
    for nr in range(1, 4):
        uhr[0] += 1; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Übersprungen (Marker)] a.jpg", bild(nr, 1352))
    for nr in range(4, 36):
        uhr[0] += 45; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Vergleich] b.jpg -> T [x]", bild(nr, 1352, True))
    t = o.fortschritt_text.w.get("text", "")
    check("Probelauf zählt nur analysierte Bilder (32 von 100)", t.startswith("Probelauf: 32 von 100"), t)
    check("Restzeit für 68 Bilder à 45 s = 51 min", "ca. 51 min" in t, t)
    check("Balken bis 100", o.balken.w.get("maximum") == 100 and o.balken.w.get("value") == 32, o.balken.w)
    check("Probelauf: Dauer je Bild (45 s) steht vor der Restzeit",
          "ca. 45 s je Bild  -  ca. 51 min verbleibend" in t, t)

    print("8) Oberfläche: Dauer je Bild im normalen Lauf")
    o2 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.ft.PROBELAUF_ANZAHL = 0
    gui.App.aktualisiere_fortschritt(o2, "Bestandsaufnahme: 26 Bilder", bestand(26))
    for nr in range(1, 13):
        uhr[0] += 4.2; gui.App.aktualisiere_fortschritt(o2, f"[{nr}/26] [Vergleich] b.jpg -> T [x]", bild(nr, 26, True))
    t2 = o2.fortschritt_text.w.get("text", "")
    check("Normaler Lauf: 'Bild 12 von 26  -  ca. 4,2 s je Bild  -  ca. 58 s verbleibend'",
          t2 == "Bild 12 von 26  -  ca. 4,2 s je Bild  -  ca. 58 s verbleibend", t2)
    # Schritt 136: Fall des Nutzers (1.866 Bilder, 3,9 s je Bild, 1.121 offen ≈ 72 min) -> „1 h 12 min“
    check("Restzeit über 60 min in Stunden: „1 h 12 min“ statt „72 min“",
          gui.zeit_text(72 * 60) == "1 h 12 min" and gui.zeit_text(45 * 60) == "45 min" and gui.zeit_text(75) == "75 s",
          (gui.zeit_text(72 * 60), gui.zeit_text(45 * 60), gui.zeit_text(75)))
    o3 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o3, "[1/26] [Vergleich] b.jpg -> T [x]", bild(1, 26, True))
    check("Beim ersten Bild noch keine Dauer (nur 'Bild 1 von 26')",
          o3.fortschritt_text.w.get("text") == "Bild 1 von 26", o3.fortschritt_text.w)
    check("Dauer je Bild: unter 10 s mit Komma", gui.dauer_je_bild_text(4.04) == "4,0 s", gui.dauer_je_bild_text(4.04))
    check("Dauer je Bild: ab 10 s ganze Sekunden", gui.dauer_je_bild_text(31.6) == "31 s", gui.dauer_je_bild_text(31.6))
    check("Dauer je Bild: ab 90 s in Minuten", gui.dauer_je_bild_text(150) == "2 min", gui.dauer_je_bild_text(150))

    print("9) Tausenderpunkt in der Anzeige (Schritt 66)")
    import ft_zahlen, foto_backups as fbk
    check("zahl: 999 / 1352 / 99234 / 1234567 / -2500",
          [ft_zahlen.zahl(x) for x in (999, 1352, 99234, 1234567, -2500)] == ["999", "1.352", "99.234", "1.234.567", "-2.500"])
    check("zahl: Text und Kommazahl bleiben, ganze float wird ganze Zahl",
          (ft_zahlen.zahl("abc"), ft_zahlen.zahl(2.5), ft_zahlen.zahl(3000.0)) == ("abc", "2.5", "3.000"))
    check("lies_zahl: mit und ohne Punkt", (ft_zahlen.lies_zahl("1.352"), ft_zahlen.lies_zahl("1352")) == (1352, 1352))
    check("Fortschritt aus der Kennung einer Bildzeile", gui.lese_fortschritt(bild(1200, 34527)) == (1200, 34527))
    check("Fortschritt aus der Kennung der Bestandsaufnahme (nicht „nach dem Lauf“)",
          gui.lese_fortschritt(bestand(34527)) == (None, 34527)
          and gui.lese_fortschritt(dict(bestand(34527), nach_lauf=True)) is None
          and gui.lese_fortschritt(None) is None and gui.lese_fortschritt({"art": "csv"}) is None)
    o4 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o4, "[1.200/34.527] [Fertig] a.jpg -> T [x]", bild(1200, 34527, True))
    check("Fortschrittszeile mit Tausenderpunkt", o4.fortschritt_text.w.get("text", "").startswith("Bild 1.200 von 34.527"),
          o4.fortschritt_text.w)
    gui.ft.PROBELAUF_ANZAHL = 2000
    o5 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o5, "[1.500/34.527] [Vergleich] a.jpg -> T [x]", bild(1500, 34527, True))
    check("Probelauf zählt auch Zeilen mit Tausenderpunkt",
          o5.fortschritt_text.w.get("text", "").startswith("Probelauf: 1 von 2.000 Bildern  (Bild 1.500 von 34.527"),
          o5.fortschritt_text.w)
    gui.ft.PROBELAUF_ANZAHL = 0
    text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Aktualisiert: 1.234, Fehler KI: 1.001", "fehler": 1001,
                                             "aktualisiert": 1234, "gesichert": 1234, "ansehen": 1500},
                                            "normal", True)
    check("Zusammenfassung: Fehler aus der Kennung -> Warnung, Zahlen mit Punkt",
          warnen and "Sicherung: 1.234 Fotos" in text and "Bitte ansehen: 1.500 Fotos" in text, text)
    check("Statuszeile übernimmt Punkte",
          gui.umbenennen_zusammenfassung("Umbenannt: 1.234 | Fehler: 0", {"art": "vorgang_ergebnis",
                                         "vorgang": "umbenennen", "anzahl": 1234, "fehler": 0})[1][0][0]
          == "Umbenannt: 1.234")
    check("Läufe-Text und Größe mit Punkt",
          (gui.laeufe_text(1200), fbk.groesse_text(1234.5 * 1024 ** 3), fbk.groesse_text(500))
          == ("1.200 Läufe", "1.234,5 GB", "500 Bytes"), (gui.laeufe_text(1200), fbk.groesse_text(1234.5 * 1024 ** 3)))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v15_dateinamen_reiter.py
# ====================================================================================================
DATEIEN['test_v15_dateinamen_reiter.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Dateinamen" der Oberfläche mit ECHTEM Fenster (tkinter): Plan, Umbenennen, Rückgängig, Sperre.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, csv, json, time, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
db = gui.db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
ordner = os.path.join(tmp, "Fotos"); os.makedirs(os.path.join(ordner, "2020"))
for n in ("IMG_20200216_124109 (1).jpg", "Urlaub 001.JPG", "IMG_20251004_175527 1.jpg", "IMG_20251004_175527_1.jpg",
          "IMG_Y (# Name clash 2026-01-13 abc #).jpg", "IMG_Y.jpg", "Rechnung (1).pdf"):
    open(os.path.join(ordner, "2020", n), "w").write(n)
json.dump({"2020\\img_20200216_124109 (1).jpg": {"subject": ["Hund"], "tagslist": []}},
          open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
gui.lade_modelle = lambda url: []                       # kein LM Studio nötig
antworten = []
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))

pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": ordner}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["BILD_ORDNER"].set(ordner)
_ende = time.time() + 2                                  # Programmprüfung beim Start abwarten
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)

def warte(sek=30):
    ende = time.time() + sek
    while time.time() < ende:
        fenster.update()
        if not app.lauf.laeuft() and app.lauf.q.empty() and not getattr(app, "nach_ende", None):
            for _ in range(5):
                fenster.update(); time.sleep(0.05)
            if not app.lauf.laeuft():
                return True
        time.sleep(0.05)
    return False

def log():
    return app.log.get("1.0", "end")

def namen():
    return sorted(os.listdir(os.path.join(ordner, "2020")))

print("1) Reiter vorhanden")
check("Reiter 'Ordner bereinigen' in der Liste", "Ordner bereinigen" in gui.REITER)
check("Fünf Knöpfe im Reiter (mit 'Protokollordner öffnen') + zwei für die Ordnerstruktur (Schritt 142)",
      len(app.dateinamen_knoepfe) == 7 and app.dateinamen_knoepfe[4].cget("text") == "Protokollordner öffnen"
      and [k.cget("text") for k in app.dateinamen_knoepfe[5:]] == ["Struktur-Plan erstellen", "Ordnerstruktur bauen"])
check("Schritt 105: Reihenfolge Plan erstellen, Plan öffnen, Plan ausführen, Rückgängig (ohne Nummern)",
      [k.cget("text") for k in app.dateinamen_knoepfe[:4]]
      == ["Plan erstellen", "Plan öffnen", "Plan ausführen", "Letzte Umbenennung rückgängig"],
      [k.cget("text") for k in app.dateinamen_knoepfe])
# Ausgabefenster muss in der Startgröße sichtbar sein (größere Reiter hatten es aus dem Fenster gedrückt)
fenster.deiconify(); fenster.update_idletasks()
_ende = time.time() + 1.5
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)
# Schritt 151: Protokoll unter „Fotos taggen“ 5 Zeilen (Nutzer 27.11.2026); mehr Platz mit „Optionen einklappen“
app.zeige_reiter("Fotos taggen"); fenster.update()
check("Ausgabefenster in Startgröße sichtbar (mind. 5 Zeilen)", app.log.winfo_ismapped()
      and app.log.winfo_height() >= 5 * gui.tkfont.Font(font=app.log.cget("font")).metrics("linespace"),
      f"{app.log.winfo_height()} px bei Fensterhöhe {fenster.winfo_height()}")
fenster.withdraw()

print("1b) Protokollordner öffnen (Schritt 57)")
geoeffnet = []
gui.oeffne = lambda p: geoeffnet.append(p)
antworten.clear(); app.dateinamen_protokolle_oeffnen()
check("Noch keine Protokolle: Hinweis, nichts geöffnet, nichts angelegt", not geoeffnet
      and any("noch keine Protokolle" in a for a in antworten) and not os.path.exists(db.PROTOKOLL_WURZEL), antworten)

print("1c) Schritt 158: Seite in Schritten 1-3 wie im Prototyp, Schritt 2 zeigt die übrig gebliebenen Dateien")
_titel = [w.titel for w in app.seiten["Ordner bereinigen"].winfo_children() if hasattr(w, "titel")]
check("Karten 1 Dateinamen, 2 Übrig gebliebene, 3 Ordnerstruktur, Rückgängig & Aufräumen",
      _titel == ["Dateinamen bereinigen", "Übrig gebliebene ansehen", "Ordnerstruktur bauen", "Rückgängig & Aufräumen"],
      _titel)
check("Hauptknöpfe blau: Plan erstellen, Struktur-Plan erstellen",
      [str(k.cget("style")) for k in app.dateinamen_knoepfe if k.cget("text") in ("Plan erstellen",
                                                                             "Struktur-Plan erstellen")]
      == ["Primaer.TButton", "Primaer.TButton"])
app.uebrig_zeigen()
check("Noch keine Liste: grauer Hinweis, kein Ordner angelegt", app.uebrig_stand() is None
      and "Noch keine Liste" in app.uebrig_schild.cget("text") and not os.path.exists(db.PROTOKOLL_WURZEL),
      app.uebrig_schild.cget("text"))
_ab = db.ablage(ordner)
# Schritt 205: gezählt werden nur noch vorhandene Dateien (nach Gruppe, Namen aus der Sprachdatei); alte Listen ohne
# Spalte „Art“ werden weiter verstanden
_uebrig_dateien = [os.path.join(ordner, f"_uebrig_{i}.jpg") for i in range(4)]
for _p in _uebrig_dateien:
    open(_p, "wb").close()
db.schreibe(os.path.join(_ab, "Nicht_umbenannt.csv"),
            [{"Ordner": ordner, "Datei": os.path.basename(p), "Grund": g} for p, g in
             zip(_uebrig_dateien, ["Serienbild", "Serienbild", "Live-Foto (IMG_1.MOV daneben)"])]
            + [{"Ordner": ordner, "Datei": "gibt_es_nicht.jpg", "Grund": "Serienbild"}], ["Ordner", "Datei", "Grund"])
app.uebrig_zeigen()
check("Liste mit 3 Dateien: oranges Schild mit Gründen (fehlende Datei zählt nicht)",
      app.uebrig_stand() == (3, {"serie": 2, "live": 1})
      and "3 Dateien übrig:  Serienbilder 2 · Live-Fotos 1" in app.uebrig_schild.cget("text")
      and app.uebrig_schild.cget("fg") == gui.WARN, (app.uebrig_stand(), app.uebrig_schild.cget("text")))
for _p in _uebrig_dateien:
    os.remove(_p)
db.schreibe(os.path.join(_ab, "Nicht_umbenannt.csv"), [], ["Ordner", "Datei", "Grund"])
app.uebrig_zeigen()
check("Leere Liste: grün „Nichts übrig“", "Nichts übrig" in app.uebrig_schild.cget("text")
      and app.uebrig_schild.cget("fg") == gui.GRUEN, app.uebrig_schild.cget("text"))
import shutil as _shu; _shu.rmtree(db.PROTOKOLL_WURZEL)
check("Zahl-Schild „Sicherungen“ zählt nur Läufe, die sich noch zurücknehmen lassen",
      gui.App.sicherungen_offen([{"zurueckgenommen": None, "laeuft": False}, {"zurueckgenommen": "2026-11-27 10:00"},
                                 {"laeuft": True}, {}]) == 2)

print("2) Plan erstellen - ändert nichts")
vorher = namen()
antworten.clear()
app.dateinamen_plan(); warte()
check("Plan im Protokollfenster angezeigt", "Umzubenennen: 3" in log(), log()[-400:])
check("Meldung mit Ergebnis nach dem Plan", any("Plan erstellt: 3" in a for a in antworten), antworten)
check("Sync-Konfliktkopie erwähnt", "Sync-Konfliktkopien" in log())
check("Dateien unverändert", namen() == vorher, namen())
check("Plan-Datei liegt im Protokoll-Ordner", os.path.isfile(db.plan_datei(ordner)))
geoeffnet.clear(); app.dateinamen_protokolle_oeffnen()
check("Protokollordner öffnen: Ordner dieses Bilderordners mit dem Plan", geoeffnet == [db.ablage(ordner)]
      and os.path.isfile(os.path.join(geoeffnet[0], "Umbenennungsplan.csv")), geoeffnet)
anderer = os.path.join(tmp, "Anderer"); os.makedirs(anderer)
app.vars["BILD_ORDNER"].set(anderer); geoeffnet.clear(); antworten.clear(); app.dateinamen_protokolle_oeffnen()
check("Anderer Ordner ohne Protokolle: gemeinsamer Ordner, kein leerer Unterordner angelegt",
      geoeffnet == [db.PROTOKOLL_WURZEL] and not os.path.exists(db.ablage(anderer, anlegen=False)), (geoeffnet, antworten))
app.vars["BILD_ORDNER"].set(ordner)

print("3) Umbenennen (Rückfrage bestätigt)")
# Schritt 93: zwei umzubenennende Fotos sind schon nach Gesichtern durchsucht, eines mit offener Entscheidung
_gd = os.path.join(gui.ft_gesichter.daten_ordner(), "ordner_" + gui.ft_gesichter.ordner_kennung(ordner))
os.makedirs(_gd, exist_ok=True)
json.dump({"fotos": {os.path.join("2020", "IMG_20200216_124109 (1).jpg"): {"mtime": 0, "ids": [1, 2]},
                     os.path.join("2020", "urlaub 001.jpg"): {"mtime": 0, "ids": [3]}}},
          open(os.path.join(_gd, "index.json"), "w", encoding="utf-8"))
json.dump({"entsch": {"2": {"a": "ignorieren"}}}, open(os.path.join(_gd, "entscheidungen.json"), "w", encoding="utf-8"))
check("Gesichter-Daten gezählt (auch Groß-/Kleinschreibung)", gui.ft_gesichter.betroffene_fotos(
    [os.path.join(ordner, "2020", n) for n in ("IMG_20200216_124109 (1).jpg", "Urlaub 001.JPG", "IMG_Y.jpg")]) == (2, 1))
antworten.clear()
app.dateinamen_umbenennen(); warte()
check("Rückfrage mit Anzahl gestellt", any("3 Dateien" in a for a in antworten), antworten)
check("Rückfrage warnt: Gesichter nicht berücksichtigt (2 Fotos, 1 mit offener Entscheidung)",
      any("ACHTUNG – Gesichter" in a and "2 dieser Fotos" in a and "Bei 1 Foto " in a for a in antworten), antworten)
import shutil as _sh; _sh.rmtree(_gd)
check("Ohne Gesichter-Daten kein Zusatz", gui.gesichter_hinweis_umbenennen(
    ordner, [{"Ordner": os.path.join(ordner, "2020"), "Alt": "IMG_Y.jpg", "Grund": ""}]) == "")
check("Umbenannt", namen() == sorted(["IMG_20200216_124109.jpg", "Urlaub_001.JPG", "IMG_20251004_175527_2.jpg",
                                       "IMG_20251004_175527_1.jpg", "IMG_Y (# Name clash 2026-01-13 abc #).jpg",
                                       "IMG_Y.jpg", "Rechnung (1).pdf"]), namen())
check("Ergebnis im Fenster", "Umbenannt: 3" in log(), log()[-300:])
check("Hinweis 'ohne Fehler abgeschlossen' vor der Zusammenfassung",
      "Umbenennen ohne Fehler abgeschlossen.\nUmbenannt: 3" in log(), log()[-300:])
_pos = app.log.search("Umbenannt: 3", "1.0")
_f = app.log.search("Fehler: 0", _pos)
_k = app.log.search("KI-Protokoll-Einträge", _pos)
check("Farben: Umbenannt grün, Fehler rot, Rest blau",
      "ok" in app.log.tag_names(_pos) and "fehler" in app.log.tag_names(_f) and "blau" in app.log.tag_names(_k),
      (app.log.tag_names(_pos), app.log.tag_names(_f), app.log.tag_names(_k)))
_t = gui.umbenennen_zusammenfassung("Umbenannt: 5 | Fehler: 2 | KI-Protokoll-Einträge umgestellt: 1",
                                    {"art": "vorgang_ergebnis", "vorgang": "umbenennen", "anzahl": 5, "fehler": 2,
                                     "rest": "KI-Protokoll-Einträge umgestellt: 1"})   # Schritt 211: Kennung
check("Mit Fehlern: roter Hinweis statt 'ohne Fehler'", _t and _t[0][0][1] == "fehler" and "2 Datei" in _t[0][0][0], _t)
check("Andere Zeilen unverändert", gui.umbenennen_zusammenfassung("Umzubenennen: 3 Bild-/Videodateien",
                                                                 {"art": "plan", "anzahl": 3}) is None
      and gui.umbenennen_zusammenfassung("Umbenannt: 5 | Fehler: 2") is None)   # ohne Kennung: kein Text-Raten
prot = json.load(open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), encoding="utf-8"))
check("KI-Protokoll umgestellt", "2020\\img_20200216_124109.jpg" in prot, list(prot))
check("Knöpfe danach wieder frei", all(str(k["state"]) == "normal" for k in app.dateinamen_knoepfe))

print("4) Sperre während eines Vorgangs")
app.lauf.thread = types.SimpleNamespace(is_alive=lambda: True)
antworten.clear()
app.dateinamen_plan()
check("Hinweis statt zweitem Vorgang", any("läuft gerade" in a for a in antworten), antworten)
app.lauf.thread = None

print("5) Rückgängig")
antworten.clear()
app.dateinamen_rueckgaengig(); warte()
check("Rückfrage gestellt", any("rückgängig" in a for a in antworten), antworten)
check("Alte Namen wiederhergestellt", namen() == vorher, namen())
prot = json.load(open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), encoding="utf-8"))
check("KI-Protokoll wiederhergestellt", "2020\\img_20200216_124109 (1).jpg" in prot, list(prot))
antworten.clear()
app.dateinamen_rueckgaengig()
check("Zweites Rückgängig: Hinweis, nichts zu tun", any("keine Umbenennung" in a for a in antworten), antworten)

print("6) Nichts zu tun")
for n in os.listdir(os.path.join(ordner, "2020")):
    os.remove(os.path.join(ordner, "2020", n))
open(os.path.join(ordner, "2020", "sauber.jpg"), "w").write("x")
antworten.clear()
app.dateinamen_umbenennen(); warte()
check("Meldung 'Nichts umzubenennen'", any("Nichts umzubenennen" in a for a in antworten), antworten)

print("7) CSV-Berichte von Fotiqueta bekommen ein '_' (Schritt 56)")
b = os.path.join(ordner, "2020")
for n in ("Tagging_Auswertung_2026-01-01_10-00-00.csv", "Tagging_Vergleich_2026-01-02_10-00-00_test.csv",
          "Modellvergleich_Uebersicht.csv", "Modellvergleich_Uebersicht_2026-01-03_10-00-00.csv",
          "Liste.csv", "Mein_Tagging_Auswertung_x.csv"):
    open(os.path.join(b, n), "w").write(n)
open(os.path.join(ordner, "Modellvergleich_Uebersicht.csv"), "w").write("alt")       # neue gibt es schon:
open(os.path.join(ordner, "_Modellvergleich_Uebersicht.csv"), "w").write("neu")      # -> nicht umbenennen
vorher = sorted(os.listdir(b))
check("Häkchen im Reiter, Standard an", app.berichte_voranstellen.get() is True)
check("Schritt 102: Häkchen „Videos verschieben“ vorhanden, Standard aus, wird an db übergeben",
      app.videos_verschieben.get() is False and (app.videos_verschieben.set(True), app._dateinamen_ordner(),
                                                 db.VIDEOS_VERSCHIEBEN)[2] is True)
app.videos_verschieben.set(False); app._dateinamen_ordner()
_u = gui.plan_umfang([{"Neu": "a.jpg"}, {"Neu": "..\\Videos\\x.avi"}, {"Neu": "..\\Videos\\y.ts"}])
check("Schritt 104: Planumfang nennt Umbenennen und Verschieben getrennt", "1 Datei wird umbenannt" in _u
      and "2 Videos werden in den Ordner „Videos“ VERSCHOBEN" in _u, _u)
app.berichte_voranstellen.set(False)
antworten.clear(); app.dateinamen_umbenennen(); warte()
check("Häkchen aus: Berichte bleiben", sorted(os.listdir(b)) == vorher and any("Nichts umzubenennen" in a for a in antworten),
      (os.listdir(b), antworten))
app.berichte_voranstellen.set(True)
antworten.clear(); app.dateinamen_plan(); warte()
check("Plan nennt die Berichte getrennt", "0 Bild-/Videodateien und 4 Berichte" in log(), log()[-500:])
check("Hinweis: Übersicht mit '_' gibt es schon", "_Modellvergleich_Uebersicht.csv“ gibt es schon" in log(), log()[-500:])
antworten.clear(); app.dateinamen_umbenennen(); warte()
check("Vier Berichte mit '_', andere CSV unverändert", sorted(os.listdir(b)) == sorted([
    "_Tagging_Auswertung_2026-01-01_10-00-00.csv", "_Tagging_Vergleich_2026-01-02_10-00-00_test.csv",
    "_Modellvergleich_Uebersicht.csv", "_Modellvergleich_Uebersicht_2026-01-03_10-00-00.csv",
    "Liste.csv", "Mein_Tagging_Auswertung_x.csv", "sauber.jpg"]), sorted(os.listdir(b)))
check("Bei Namensgleichheit nichts umbenannt", open(os.path.join(ordner, "Modellvergleich_Uebersicht.csv")).read() == "alt"
      and open(os.path.join(ordner, "_Modellvergleich_Uebersicht.csv")).read() == "neu")
check("Fotiqueta liest alte und neue Auswertungen", len(ft.alte_auswertungen(ordner)) == 1
      and ft.alte_auswertungen(ordner)[0].endswith("_Tagging_Auswertung_2026-01-01_10-00-00.csv"), ft.alte_auswertungen(ordner))
antworten.clear(); app.dateinamen_rueckgaengig(); warte()
check("Rückgängig stellt die alten Namen wieder her", sorted(os.listdir(b)) == vorher, sorted(os.listdir(b)))

print("8) Alte Berichte aufräumen (Schritt 63; Papierkorb ersetzt - der Test verschiebt nichts in den echten)")
check("Reiter heißt 'Ordner bereinigen', ganz rechts", gui.REITER[-1] == "Ordner bereinigen")
bo = os.path.join(tmp, "Berichte"); u = os.path.join(bo, "Urlaub"); os.makedirs(u)
def bericht(ordner, name, zeilen=()):
    with open(os.path.join(ordner, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Status", "Vollstaendiger_Pfad", "Gesamte_Bereinigte_Tags"], delimiter=";")
        w.writeheader(); w.writerows(zeilen)
foto_alt = os.path.join(u, "alt.jpg"); open(foto_alt, "w").write("x")       # Foto ohne Protokolleintrag
foto_neu = os.path.join(bo, "neu.jpg"); open(foto_neu, "w").write("x")      # Foto mit Protokolleintrag
json.dump({"neu.jpg": {"subject": ["Hund"]}}, open(os.path.join(bo, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
bericht(bo, "Tagging_Auswertung_2026-01-01_10-00-00.csv", [{"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_neu}])
bericht(bo, "_Tagging_Auswertung_2026-02-01_10-00-00.csv", [{"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_neu}])
bericht(bo, "_Tagging_Auswertung_2026-03-01_10-00-00.csv")
bericht(bo, "_Tagging_Vergleich_2026-03-02_10-00-00_test.csv")
bericht(bo, "_Modellvergleich_Uebersicht.csv"); bericht(bo, "_Modellvergleich_Uebersicht_2026-03-03_10-00-00.csv")
bericht(bo, "Liste.csv")
bericht(u, "Tagging_Auswertung_2025-01-01_10-00-00.csv", [{"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_alt}])
bericht(u, "_Tagging_Auswertung_2026-01-05_10-00-00.csv")
weg, bleibt = db.plane_berichte(bo)
weg_n = sorted(z["Datei"] for z in weg); bleibt_n = {z["Datei"]: z["Grund"] for z in bleibt}
check("Ältere Auswertungen (alter und neuer Name), Vergleichs-CSV und Übersicht-Kopie kommen weg",
      weg_n == sorted(["Tagging_Auswertung_2026-01-01_10-00-00.csv", "_Tagging_Auswertung_2026-02-01_10-00-00.csv",
                       "_Tagging_Vergleich_2026-03-02_10-00-00_test.csv",
                       "_Modellvergleich_Uebersicht_2026-03-03_10-00-00.csv"]), weg_n)
check("Neuester Bericht je Ordner bleibt; Übersicht, Protokoll und fremde CSV werden nicht angefasst",
      "_Tagging_Auswertung_2026-03-01_10-00-00.csv" in bleibt_n and "_Tagging_Auswertung_2026-01-05_10-00-00.csv" in bleibt_n
      and not any(n in weg_n + list(bleibt_n) for n in ("_Modellvergleich_Uebersicht.csv", "Liste.csv")), bleibt_n)
check("Älterer Bericht bleibt, solange er KI-Tags eines Fotos ohne Protokolleintrag enthält",
      "kein KI-Protokoll kennt" in bleibt_n.get("Tagging_Auswertung_2025-01-01_10-00-00.csv", ""), bleibt_n)
neu_mod = os.path.join(u, "_Tagging_Auswertung_2025-06-01_10-00-00.csv")
with open(neu_mod, "w", encoding="utf-8-sig", newline="") as f:              # Bericht ab V26.11.20 (Spalte Modell)
    w = csv.DictWriter(f, fieldnames=["Status", "Vollstaendiger_Pfad", "Modell"], delimiter=";")
    w.writeheader(); w.writerow({"Status": "Aktualisiert", "Vollstaendiger_Pfad": foto_alt, "Modell": "m"})
check("Bericht ab V26.11.20 mit Protokoll im Ordner darüber: nicht mehr geschützt (z. B. nach 'Lauf rückgängig')",
      "_Tagging_Auswertung_2025-06-01_10-00-00.csv" in [z["Datei"] for z in db.plane_berichte(bo)[0]])
os.remove(neu_mod)
os.remove(foto_alt)
check("... aber nicht mehr, wenn es das Foto nicht mehr gibt",
      "Tagging_Auswertung_2025-01-01_10-00-00.csv" in [z["Datei"] for z in db.plane_berichte(bo)[0]])
open(foto_alt, "w").write("x")
open(os.path.join(bo, "Fotiqueta_KI_Tags.json.journal"), "w").write("")
check("Offenes Journal: ältere Auswertungen bleiben (Inhalt des Protokolls unsicher)",
      not any(AUS in z["Datei"] for z in db.plane_berichte(bo)[0] for AUS in ("Auswertung",)), db.plane_berichte(bo)[0])
os.remove(os.path.join(bo, "Fotiqueta_KI_Tags.json.journal"))
papierkorb = []
db.in_papierkorb = lambda p: (papierkorb.append(os.path.basename(p)), os.remove(p))
app.vars["BILD_ORDNER"].set(bo); antworten.clear(); papierkorb.clear()
app.berichte_aufraeumen(); warte()
check("Oberfläche: Plan im Fenster, Rückfrage mit Anzahl, dann in den Papierkorb",
      any("4 alte Berichte" in a for a in antworten)   # Schritt 217: echte Mehrzahl
      and sorted(papierkorb) == weg_n, (papierkorb, antworten, log()[-400:]))
check("Abschlusszeile 'Gelöscht: 4 | Fehler: 0' und farbig ohne Fehler", "Löschen ohne Fehler abgeschlossen.\nGelöscht: 4" in log(),
      log()[-300:])
antworten.clear(); app.berichte_aufraeumen(); warte()
check("Danach: nichts mehr aufzuräumen", any("Keine alten Berichte" in a for a in antworten), antworten)
check("Knopf gesperrt/frei wie die anderen", all(str(k["state"]) == "normal" for k in app.berichte_knoepfe))
app.vars["BILD_ORDNER"].set(ordner)

fenster.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_beschreibung_ersetzen.py
# ====================================================================================================
DATEIEN['test_v26_beschreibung_ersetzen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft "Von Fotiqueta geschriebene Beschreibungen ersetzen" (KI_BESCHREIBUNG_ERSETZEN) mit ECHTEM ExifTool:
# eigene Beschreibungen bleiben immer, eigene Beschreibungen von Fotiqueta werden nur bei eingeschaltetem
# Schalter ersetzt, in digiKam geänderte gelten als eigene, alte Läufe werden über die CSV-Berichte erkannt.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, time, shutil, tempfile, subprocess, contextlib, importlib.util

try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow ist nicht installiert"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
ft.PROBLEMBILDER_UEBERSPRINGEN = False   # Testbilder sind einfarbig - Bildprüfung testet test_v26_bildpruefung.py
ft.GLEICHES_MODELL_UEBERSPRINGEN = False   # diese Tests taggen absichtlich mehrfach mit demselben Test-Modell

et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool")
if not et:
    print("ÜBERSPRUNGEN: ExifTool nicht gefunden"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
ft.EXIFTOOL = et

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def beschr(p):
    r = subprocess.run([et, "-j", "-charset", "utf8", "-XMP:Description", "-IPTC:Caption-Abstract", p],
                       capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout)[0]
    return d.get("Description"), d.get("Caption-Abstract")

def setze_beschr(p, text):
    subprocess.run([et, "-overwrite_original", "-charset", "iptc=UTF8", "-codedcharacterset=utf8",
                    f"-XMP:Description={text}", f"-IPTC:Caption-Abstract={text}", p], capture_output=True)

basis = tempfile.mkdtemp(prefix="FT_Beschr_")
bilder = os.path.join(basis, "Bilder"); os.makedirs(bilder)
eigen, ki, leer, digi = (os.path.join(bilder, n) for n in ("eigen.jpg", "ki.jpg", "leer.jpg", "digikam.jpg"))
for i, p in enumerate((eigen, ki, leer, digi)):
    Image.new("RGB", (64, 48), (40 * i, 90, 120)).save(p, "JPEG")
setze_beschr(eigen, "Meine eigene Beschreibung.")
ft.BILD_ORDNER = bilder; ft.SICHERUNG_ERSTELLEN = False; ft.SICHERUNG_ORDNER = ""
ft.GPS_ZU_ORT_AUFLOESEN = False; ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False; ft.PROBELAUF_ANZAHL = 0
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.SPERR_DATEI = os.path.join(basis, "t.lock"); ft.waehle_modell = lambda: "modell"; ft.CSV_EXPORTIEREN = True

def lauf(text, ersetzen):
    ft.KI_BESCHREIBUNG_ERSETZEN = ersetzen
    ft.analysiere_bild = lambda *a: (text, ["Igel", "Laub", "Garten"])
    time.sleep(1.1)
    with contextlib.redirect_stdout(io.StringIO()) as o:
        ft.main()
    return o.getvalue()

print("1) Erster Lauf (altes Modell)")
lauf("Alte Beschreibung.", False)
check("Eigene Beschreibung bleibt", beschr(eigen)[0] == "Meine eigene Beschreibung.")
check("Leeres Bild bekommt Beschreibung", beschr(ki)[0] == "Alte Beschreibung.")
prot = ft.lade_ki_protokoll(os.path.join(bilder, ft.KI_PROTOKOLL_DATEI))
check("Protokoll merkt sich die geschriebene Beschreibung", prot["ki.jpg"].get("beschreibungen") == ["Alte Beschreibung."],
      prot["ki.jpg"])
check("Eigene Beschreibung wird nicht als KI-Beschreibung gemerkt", not prot["eigen.jpg"].get("beschreibungen"),
      prot["eigen.jpg"])
setze_beschr(digi, "In digiKam selbst bearbeitet.")

print("2) Besseres Modell, Schalter AUS")
lauf("Neue, bessere Beschreibung.", False)
check("Nichts ersetzt (Standard)", beschr(ki)[0] == "Alte Beschreibung.")

print("3) Besseres Modell, Schalter AN")
lauf("Neue, bessere Beschreibung.", True)
check("KI-Beschreibung ersetzt (XMP)", beschr(ki)[0] == "Neue, bessere Beschreibung.", beschr(ki))
check("KI-Beschreibung ersetzt (IPTC)", beschr(ki)[1] == "Neue, bessere Beschreibung.", beschr(ki))
check("Eigene Beschreibung bleibt", beschr(eigen)[0] == "Meine eigene Beschreibung.")
check("In digiKam geänderte Beschreibung bleibt", beschr(digi)[0] == "In digiKam selbst bearbeitet.", beschr(digi))
prot = ft.lade_ki_protokoll(os.path.join(bilder, ft.KI_PROTOKOLL_DATEI))
check("Protokoll kennt jetzt die neue Fassung", prot["ki.jpg"].get("beschreibungen") == ["Neue, bessere Beschreibung."])
check("digiKam-Bild gilt nicht mehr als KI-Beschreibung", not prot["digikam.jpg"].get("beschreibungen"), prot["digikam.jpg"])
berichte = sorted(f for f in os.listdir(bilder) if f.startswith("_Tagging_Auswertung_"))
zeilen = {z["Dateiname"]: z for z in csv.DictReader(open(os.path.join(bilder, berichte[-1]), encoding="utf-8-sig"),
                                                       delimiter=";")}
check("CSV: Hinweis 'KI-Beschreibung ersetzt'", "KI-Beschreibung ersetzt" in zeilen["ki.jpg"]["Hinweis"], zeilen["ki.jpg"]["Hinweis"])
check("CSV: Neu_Beschreibung", zeilen["ki.jpg"]["Neu_Beschreibung"] == "Neue, bessere Beschreibung.")

print("4) Gleicher Text noch einmal: keine Änderung")
vorher = open(ki, "rb").read()
lauf("Neue, bessere Beschreibung.", True)
check("Bild Byte für Byte gleich (Unverändert)", open(ki, "rb").read() == vorher)

print("5) Alte Läufe ohne Protokoll-Eintrag: Erkennung über CSV-Bericht")
os.remove(os.path.join(bilder, ft.KI_PROTOKOLL_DATEI))
lauf("Dritte Fassung.", True)
check("Über CSV erkannt und ersetzt", beschr(ki)[0] == "Dritte Fassung.", beschr(ki))
check("Eigene weiterhin unangetastet", beschr(eigen)[0] == "Meine eigene Beschreibung.")

shutil.rmtree(basis, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_bibliotheken.py
# ====================================================================================================
DATEIEN['test_v26_bibliotheken.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft die Bibliotheken (Synonyme, Marken, unerwünschte Tags als Textdateien) und die Angleichung von
# KI-Mehrzahl an vorhandene eigene Tags (BESTAND_ANGLEICHEN).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, tempfile, contextlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
ordner = os.path.join(tmp, "Bibliotheken")

print("1) Standard-Bibliotheken anlegen und lesen")
syn, unerw, info = ft.lade_bibliotheken(ordner)
check("Sieben Dateien angelegt (inkl. KI-Regeln; Bekannte Wörter 79, Eigene Synonyme 80, Geschützte Tags 140)",
      sorted(info["dateien"]) == ["Bekannte_Woerter.txt", "Eigene_Synonyme.txt", "Geschuetzte_Tags.txt",
                                  "KI_Regeln.txt", "Marken.txt", "Synonyme.txt",
                                  "Unerwuenschte_Tags.txt"], info)
check("Alle eingebauten Synonyme und Marken enthalten",
      syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}, len(syn))
check("Alle unerwünschten Wörter enthalten", unerw == set(ft.EINGEBAUTE_UNERWUENSCHTE))
check("Wirkt beim Bereinigen", ft.bereinige_ki_tags(["Hunde", "ikea", "Outdoor"], {}) == ["Hund", "IKEA"])

print("2) Bearbeiten: ändern, abschalten, eigene Datei")
p = os.path.join(ordner, "de", "Synonyme.txt")          # Schritt 236: Ordner je Sprache der Tags
t = open(p, encoding="utf-8").read().replace("hunde = Hund", "hunde = Hündchen").replace("welpe = Hund", "# welpe = Hund")
open(p, "w", encoding="utf-8").write(t)
open(os.path.join(ordner, "de", "Synonyme_Englisch.txt"), "w", encoding="utf-8").write(
    "# Bibliothek von jemand anderem\ndog = Hund\ncar -> Auto\n")
open(os.path.join(ordner, "de", "Unerwuenschte_Tags_Extra.txt"), "w", encoding="utf-8").write("irgendwas, sonstiges\n")
syn, unerw, info = ft.lade_bibliotheken(ordner)
check("Geänderter Eintrag gilt", syn["hunde"] == "Hündchen")
check("Abgeschalteter Eintrag (#) gilt nicht", "welpe" not in syn)
check("Zusätzliche Bibliothek wird mitgelesen ('=' und '->')", syn.get("dog") == "Hund" and syn.get("car") == "Auto")
check("Zusätzliche unerwünschte Wörter", {"irgendwas", "sonstiges"} <= unerw)
check("Kommentarzeilen sind keine Einträge", not any(k.startswith("bibliothek") for k in syn))

print("3) Eigene Einträge haben Vorrang")
ft.TAG_SYNONYME = {"hunde": "Hund (eigen)"}; ft.UNERWUENSCHTE_TAGS = {"meinwort"}
check("Eigenes Synonym schlägt Bibliothek", ft.synonyme()["hunde"] == "Hund (eigen)")
check("Eigenes unerwünschtes Wort wirkt", "meinwort" in ft.unerwuenscht() and "outdoor" in ft.unerwuenscht())
ft.TAG_SYNONYME = {}; ft.UNERWUENSCHTE_TAGS = set()

print("4) Update: nur fehlende Einträge ergänzen, Abgeschaltetes bleibt aus")
alt_stand = ft.BIBLIOTHEK_STAND
ft.EINGEBAUTE_SYNONYME["neueswort"] = "Neues Wort"
ft.BIBLIOTHEK_STAND = alt_stand + 1
ft.schreibe_standard_bibliotheken(ordner)
syn, _, _ = ft.lade_bibliotheken(ordner)
text = open(p, encoding="utf-8").read()
check("Neuer eingebauter Eintrag ergänzt", syn.get("neueswort") == "Neues Wort")
check("Eigene Änderung bleibt", syn["hunde"] == "Hündchen")
check("Abgeschalteter Eintrag kommt nicht wieder", "welpe" not in syn and text.count("welpe = Hund") == 1)
check("Stand in der Datei erhöht", f"Bibliothek-Stand: {alt_stand + 1}" in text)
ft.schreibe_standard_bibliotheken(ordner)
check("Zweiter Aufruf ergänzt nichts doppelt", open(p, encoding="utf-8").read().count("neueswort") == 1)
del ft.EINGEBAUTE_SYNONYME["neueswort"]; ft.BIBLIOTHEK_STAND = alt_stand

print("5) Abschalten per Programm (früher gelöschte Einträge)")
ft.schalte_bibliothek_eintraege_ab(ordner, {"grasfeld", "outdoor"})
syn, unerw, _ = ft.lade_bibliotheken(ordner)
check("Synonym abgeschaltet", "grasfeld" not in syn)
check("Unerwünschtes Wort abgeschaltet", "outdoor" not in unerw)
# Schritt 108: beim nächsten Bibliotheks-Update kam das abgeschaltete Wort wieder aktiv dazu
alt_stand = ft.BIBLIOTHEK_STAND
ft.BIBLIOTHEK_STAND = alt_stand + 1
ft.schreibe_standard_bibliotheken(ordner)
ft.BIBLIOTHEK_STAND = alt_stand
syn, unerw, _ = ft.lade_bibliotheken(ordner)
_uz = [z.strip() for z in open(os.path.join(ordner, "de", "Unerwuenschte_Tags.txt"), encoding="utf-8-sig")]
check("Update: abgeschaltetes unerwünschtes Wort bleibt aus", "outdoor" not in unerw and "outdoor" not in _uz, unerw)
check("Update: abgeschaltetes Synonym bleibt aus", "grasfeld" not in syn)
check("Abgeschaltet-Hinweis: Zeile gilt als bekannt",
      "outdoor" in sys.modules["ft_bibliotheken"]._lies_bibliothek(os.path.join(ordner, "de", "Unerwuenschte_Tags.txt"))[1])

print("5b) Schritt 122: Einträge aus der Nutzer-Bibliothek im Programm")
_E = sys.modules["ft_einstellungen"]
check("Bibliothek-Stand mindestens 22", ft.BIBLIOTHEK_STAND >= 22, ft.BIBLIOTHEK_STAND)
check("„berger/bergen = Berg“ nicht mehr eingebaut", "berger" not in _E.EINGEBAUTE_SYNONYME
      and "bergen" not in _E.EINGEBAUTE_SYNONYME)
check("Neue Synonyme: dog -> Hund, backpack -> Rucksack, waller -> Waller, gardine -> Vorhang",
      _E.EINGEBAUTE_SYNONYME.get("dog") == "Hund" and _E.EINGEBAUTE_SYNONYME.get("backpack") == "Rucksack"
      and _E.EINGEBAUTE_SYNONYME.get("waller") == "Waller" and _E.EINGEBAUTE_SYNONYME.get("gardine") == "Vorhang")
check("Neue Marken: Stihl, Škoda, HOMAG", _E.EINGEBAUTE_MARKEN.get("stihl") == "Stihl"
      and _E.EINGEBAUTE_MARKEN.get("skoda") == "Škoda" and _E.EINGEBAUTE_MARKEN.get("homag") == "HOMAG")
check("„man“ wird NICHT zur Marke MAN", "man" not in _E.EINGEBAUTE_MARKEN and "man" not in _E.EINGEBAUTE_SYNONYME)
check("Neue unerwünschte Wörter: nahaufnahme, idyllisch", {"nahaufnahme", "idyllisch"} <= _E.EINGEBAUTE_UNERWUENSCHTE)
_neu = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
_s, _u, _ = ft.lade_bibliotheken(_neu)
check("Neuer Nutzer bekommt sie in den Dateien (über 450 Synonyme/Marken)", len(_s) > 450 and "dog" in _s, len(_s))
ft.lade_bibliotheken(ordner)

print("6) Ohne Bibliotheks-Ordner: eingebaute Listen")
ft.lade_bibliotheken("")
check("Eingebaute Synonyme aktiv", ft.synonyme().get("welpe") == "Hund" and "outdoor" in ft.unerwuenscht())

print("7) Mehrzahl an den eigenen Bestand angleichen")
ft.BESTAND = {"lagerregal": "Lagerregal", "reis": "Reis", "baum": "Baum", "eis": "Eis", "haus": "Haus",
              "brett": "Brett", "auto": "Auto", "rind": "Rind", "west": "West", "tanne": "Tanne", "kuh": "Kuh"}
faelle = {"Lagerregale": "Lagerregal", "Bäume": "Baum", "Häuser": "Haus", "Bretter": "Brett", "Autos": "Auto",
          "Tannen": "Tanne", "Reise": None, "Eisen": None, "Rinde": None, "Westen": None, "Kühe": None,
          "Holzbretter": None}
for wort, erwartet in faelle.items():
    check(f"{wort} -> {erwartet}", ft.einzahl_im_bestand(wort) == erwartet, ft.einzahl_im_bestand(wort))
ft.BESTAND_ANGLEICHEN = True
ft.BESTAND.update({"kiste": "Kiste", "hecke": "Hecke"})       # Schritt 122: „zäune“ ist jetzt ein Synonym
check("Testwörter stehen nicht in der Synonymliste", not {"kisten", "hecken"} & set(ft.synonyme()))
r = ft.bereinige_ki_tags(["Kisten", "Reise", "Hecken"], {})
check("Beim Bereinigen angewandt", r == ["Kiste", "Reise", "Hecke"], r)
check("Für den CSV-Hinweis gemerkt", ft.LETZTE_ANGLEICHUNGEN == ["Kisten -> Kiste", "Hecken -> Hecke"],
      ft.LETZTE_ANGLEICHUNGEN)
ft.BESTAND_ANGLEICHEN = False
check("Abschaltbar", ft.bereinige_ki_tags(["Kisten"], {}) == ["Kisten"])
ft.BESTAND_ANGLEICHEN = True
check("Schreibweise des Bestands gewinnt ('lagerregal' -> 'Lagerregal')",
      ft.bereinige_ki_tags(["lagerregal"], {}) == ["Lagerregal"])

print("7b) Umgekehrt: Einzahl der KI an vorhandene Mehrzahl angleichen")
ft.BESTAND = {"bretter": "Bretter", "paletten": "Paletten", "bäume": "Bäume", "häuser": "Häuser",
              "reise": "Reise", "eisen": "Eisen", "rinde": "Rinde", "westen": "Westen", "autos": "Autos",
              "holzbretter": "Holzbretter"}
faelle = {"Brett": "Bretter", "Palette": "Paletten", "Baum": "Bäume", "Haus": "Häuser", "Auto": "Autos",
          "Reis": None, "Eis": None, "Rind": None, "West": None, "Holz": None, "Bretter": None}
for wort, erwartet in faelle.items():
    check(f"{wort} -> {erwartet}", ft.mehrzahl_im_bestand(wort) == erwartet, ft.mehrzahl_im_bestand(wort))
del ft.LETZTE_ANGLEICHUNGEN[:]
r = ft.bereinige_ki_tags(["Brett", "Reis"], {})
check("Beim Bereinigen angewandt (Brett -> Bretter)", r == ["Bretter", "Reis"], r)
check("Für den CSV-Hinweis gemerkt", ft.LETZTE_ANGLEICHUNGEN == ["Brett -> Bretter"], ft.LETZTE_ANGLEICHUNGEN)
check("Synonym 'bretter = Brett' steht nicht über dem eigenen Bestand",
      ft.bereinige_ki_tags(["Bretter", "Paletten"], {}) == ["Bretter", "Paletten"],
      ft.bereinige_ki_tags(["Bretter", "Paletten"], {}))
ft.BESTAND = {"brett": "Brett", "bretter": "Bretter"}
check("Gibt es beide Formen, bleibt die KI-Form", ft.bereinige_ki_tags(["Brett"], {}) == ["Brett"])
ft.BESTAND_ANGLEICHEN = False
check("Abschaltbar (auch umgekehrt)", ft.bereinige_ki_tags(["Brett"], {}) == ["Brett"])
ft.BESTAND_ANGLEICHEN = True
ft.BESTAND = {}

print("8) Bestand = nur EIGENE Tags (frühere KI-Tags zählen nicht)")
meta = {"a.jpg": {"Subject": ["Lagerregal", "Geschäfte"], "SourceFile": "a.jpg"}}
ft.BILD_ORDNER = tmp
kontext = {"protokoll": {"a.jpg": {"subject": ["Geschäfte"]}}, "alt_csv": {}}
b = ft.sammle_bestand({os.path.join(tmp, "a.jpg"): meta["a.jpg"]}, kontext)
check("Eigener Tag im Bestand, alter KI-Tag nicht", b == {"lagerregal": "Lagerregal"}, b)

print("8b) Mehrere Schreibweisen (HOMAG / Homag)")
ft.VORHANDENE_TAGS_ALS_VORLAGE = True; ft.MAX_VORLAGE_TAGS = 50
metas = {f"{i}.jpg": {"Subject": ["Homag" if i < 2 else "HOMAG", "Typenschild"]} for i in range(5)}
v = ft.sammle_vokabular_aus_bestand(metas)
check("Vorlage nimmt die häufigste Schreibweise, nicht die zuerst gefundene", "HOMAG" in v and "Homag" not in v, v)
vmap = {t.lower(): t for t in v}
ft.BESTAND = {"homag": "Homag"}                       # z. B. nur alte Fotos im Lauf
check("Ohne eigenes Synonym gilt die Schreibweise der Vorlage", ft.bereinige_ki_tags(["Homag"], vmap) == ["HOMAG"])
ft.TAG_SYNONYME = {"homag": "HOMAG"}
check("Eigenes Synonym 'Homag = HOMAG' schlägt die Schreibweise im Bestand",
      ft.bereinige_ki_tags(["Homag", "homag"], {"homag": "Homag"}) == ["HOMAG"],
      ft.bereinige_ki_tags(["Homag", "homag"], {"homag": "Homag"}))
check("KI-Antwort 'HOMAG' (wird zuerst zu 'Homag' normalisiert) bleibt HOMAG",
      ft.bereinige_ki_tags(["HOMAG"], {"homag": "Homag"}) == ["HOMAG"])
ft.TAG_SYNONYME = {}
check("Eingebaute Synonyme: vorhandene Schreibweise hat weiter Vorrang ('Lkw')",
      ft.bereinige_ki_tags(["Lastwagen"], {"lkw": "Lkw"}) == ["Lkw"])
ft.BESTAND = {}

print("9) Regeln für die KI als Bibliothek (de\\KI_Regeln.txt)")
ordner2 = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
ft.PROMPT_REGELN = []
syn, _, info = ft.lade_bibliotheken(ordner2)
rp = os.path.join(ordner2, "de", "KI_Regeln.txt")
check("Datei angelegt, alle eingebauten Regeln aktiv", info["regeln"] == ft.EINGEBAUTE_KI_REGELN
      and info["regel_dateien"] == ["KI_Regeln.txt"], info["regeln"][:2])
check("Regeln werden nicht als Synonyme gelesen (Kommas, Klammern)", syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN})
check("Prompt unverändert gegenüber den eingebauten Regeln",
      all(f"({i}) {r}" in ft.baue_prompt([]) for i, r in enumerate(ft.EINGEBAUTE_KI_REGELN, 1)))
tier = next(r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Tierarten"))
t = open(rp, encoding="utf-8").read().replace(tier, "# " + tier) + "Sonnenaufgang -> nur bei sichtbarer Sonne = Regel A.\n"
open(rp, "w", encoding="utf-8").write(t)
open(os.path.join(ordner2, "de", "KI_Regeln_Englisch.txt"), "w", encoding="utf-8").write(
    "# Rules in English\nTag only what is clearly visible.\n")
_, _, info = ft.lade_bibliotheken(ordner2)
check("Abgeschaltete Regel (#) gilt nicht", tier not in info["regeln"] and tier not in ft.baue_prompt([]))
check("Eigene Zeile in der Datei gilt ('->' und '=' gehören zum Text)",
      "Sonnenaufgang -> nur bei sichtbarer Sonne = Regel A." in info["regeln"]
      and "sonnenaufgang" not in ft.synonyme())
check("Weitere Regel-Datei (andere Sprache) wird mitgelesen", "Tag only what is clearly visible." in info["regeln"]
      and info["regel_dateien"] == ["KI_Regeln.txt", "KI_Regeln_Englisch.txt"], info["regel_dateien"])
ft.PROMPT_REGELN = ["Meine Regel.", ft.EINGEBAUTE_KI_REGELN[0]]
r = ft.ki_regeln()
check("Eigene Regeln kommen am Ende dazu, doppelte nur einmal",
      r[-1] == "Meine Regel." and r.count(ft.EINGEBAUTE_KI_REGELN[0]) == 1, r[-3:])
ft.PROMPT_REGELN = []
alt_stand = ft.BIBLIOTHEK_STAND
ft.EINGEBAUTE_KI_REGELN.append("Neue eingebaute Regel.")
ft.BIBLIOTHEK_STAND = alt_stand + 1
_, _, info = ft.lade_bibliotheken(ordner2)
text = open(rp, encoding="utf-8").read()
check("Update ergänzt fehlende Regel, Abgeschaltetes bleibt aus", "Neue eingebaute Regel." in info["regeln"]
      and tier not in info["regeln"] and text.count(tier) == 1)
ft.lade_bibliotheken(ordner2)
check("Zweiter Aufruf ergänzt nichts doppelt", open(rp, encoding="utf-8").read().count("Neue eingebaute Regel.") == 1)
ft.EINGEBAUTE_KI_REGELN.pop(); ft.BIBLIOTHEK_STAND = alt_stand
ft.lade_bibliotheken("")
check("Ohne Bibliotheks-Ordner: eingebaute Regeln", ft.ki_regeln() == ft.EINGEBAUTE_KI_REGELN)

print("10) Oberfläche: gespeicherte Regeln wandern in die Bibliothek")
paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter  # noqa: F401
    gui_da = os.path.isfile(os.path.join(paket, "Fotiqueta.py"))
except ImportError:
    gui_da = False
if not gui_da:
    print("  (Oberfläche/tkinter nicht vorhanden - Teil 10 entfällt)")
else:
    sys.path.insert(0, paket)
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")   # nie in die echte Bibliothek
    pf = os.path.join(tempfile.mkdtemp(), "g.json")
    eb = ft.EINGEBAUTE_KI_REGELN
    gespeichert = [eb[1], eb[0], "Meine Regel."] + [r for r in eb[2:] if not r.startswith("Tierarten")]
    json.dump({"PROMPT_REGELN": "\n".join(gespeichert), "_synonyme_stand": 23}, open(pf, "w", encoding="utf-8"))
    w = gui.lade_einstellungen(pf)
    check("Im Feld bleibt nur die eigene Regel", w["PROMPT_REGELN"] == "Meine Regel.", w["PROMPT_REGELN"])
    _, _, info = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    erwartet = [r for r in gespeichert if r != "Meine Regel."]
    check("Bibliothek übernimmt die gespeicherte Reihenfolge (Prompt bleibt gleich)", info["regeln"] == erwartet,
          info["regeln"][:2])
    check("Selbst gelöschte Regel ist in der Bibliothek abgeschaltet", not any(r.startswith("Tierarten")
          for r in info["regeln"]) and "# Tierarten" in open(os.path.join(ft.BIBLIOTHEK_ORDNER, "de",
                                                                         "KI_Regeln.txt"), encoding="utf-8").read())
    ft.PROMPT_REGELN = gui.einlesen("PROMPT_REGELN", "zeilen", w["PROMPT_REGELN"])
    check("Wirksame Regeln = vorher gespeicherte Liste", ft.ki_regeln() == erwartet + ["Meine Regel."], ft.ki_regeln()[-2:])
    gui.speichere_einstellungen(w, pf)
    check("Nach dem Speichern: keine erneute Umstellung", gui.lade_einstellungen(pf)["PROMPT_REGELN"] == "Meine Regel.")
    check("Neuer Standard: Feld leer", gui.STANDARD["PROMPT_REGELN"] == "")
    ft.PROMPT_REGELN = []
    ft.BIBLIOTHEK_ORDNER = ""
    ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_bildpruefung.py
# ====================================================================================================
DATEIEN['test_v26_bildpruefung.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 49: Problembild-Erkennung (ft_bildpruefung) - fast schwarz/weiß/einfarbig, möglicherweise unscharf,
# Einbau in die Verarbeitung (ohne KI überspringen, Hinweis), kein Abbruch nach KI-Fehlern, Liste am Laufende.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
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
'''

# ====================================================================================================
# tests/test_v26_dateinamen_kollisionen.py
# ====================================================================================================
DATEIEN['test_v26_dateinamen_kollisionen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 42: Regeln und Namenskollisionen von dateinamen_bereinigen.py ohne Oberfläche - Windows-Sonderfälle
# (Groß-/Kleinschreibung), Zählerreihen (_9/_10/_99/_100), Sonderzeichen, nie überschreiben, Rückgängig.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())
basis = tempfile.mkdtemp()
db.PROTOKOLL_WURZEL = os.path.join(basis, "Protokolle")

def ordner_mit(namen):
    o = tempfile.mkdtemp(dir=basis)
    for n in namen:
        p = os.path.join(o, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write("INHALT:" + n)                   # Inhalt verrät den ursprünglichen Namen
    return o

def plan(o):
    zeilen, konflikte = db.plane(o)
    return {z["Alt"]: z["Neu"] for z in zeilen}, zeilen, konflikte

print("1) Regeln für einen Namen")
for alt, neu, text in [
        ("IMG_1234 (1) (1)", "IMG_1234", "mehrere Zähler entfernt"),
        ("Foto (Kopie)", "Foto_(Kopie)", "Klammer mit Text bleibt"),
        ("Urlaub   001", "Urlaub_001", "mehrere Leerzeichen -> ein _"),
        ("IMG__0815", "IMG_0815", "doppelte _ -> ein _"),
        ("_Foto_", "Foto", "_ am Rand entfällt"),
        ("IMG_20200218_170855 1", "IMG_20200218_170855_1", "Datum/Uhrzeit bleiben"),
        ("Grüße aus Wörthersee", "Grüße_aus_Wörthersee", "Umlaute und ß bleiben"),
        ("Anna & Max, 2020", "Anna_&_Max,_2020", "& und Komma bleiben"),
        ("2020.07.04 Hochzeit", "2020.07.04_Hochzeit", "Punkte im Namen bleiben"),
        ("(1)", "(1)", "nichts übrig -> alter Name bleibt"),
        ("Waller2-DSC_5536 - Kopie", "Waller2-DSC_5536-Kopie", "Schritt 101: ' - ' wird '-'"),
        ("Astrada - Like An Ocean", "Astrada-Like_An_Ocean", "Schritt 101: Leerzeichen um '-' fallen weg"),
        ("A -B- C", "A-B-C", "Schritt 101: auch einseitige Leerzeichen am '-'"),
        ("Bild_-_Kopie", "Bild_-_Kopie", "Schritt 101: schon bereinigtes '_-_' bleibt")]:
    check(f"{text}: '{alt}' -> '{neu}'", db.neuer_basisname(alt)[0] == neu, db.neuer_basisname(alt))

print("2) Was nicht angefasst wird")
o = ordner_mit(["Bericht (1).pdf", "Notiz 1.txt", "Unter Ordner (1)/Bild 1.JPG", "ok.jpg"])
p, _, _ = plan(o)
check("PDF und Text bleiben", "Bericht (1).pdf" not in p and "Notiz 1.txt" not in p, p)
check("Ordnername bleibt, Bild darin wird bereinigt, Endung .JPG bleibt", p == {"Bild 1.JPG": "Bild_1.JPG"}, p)

o = ordner_mit(["Ready__For_Love_.mpg"])
_, zeilen, _ = plan(o)
check("Schritt 204: nur „_“ bereinigt -> Grund nicht leer",
      [(z["Neu"], z["Grund"]) for z in zeilen] == [("Ready_For_Love.mpg", "„_“ bereinigt")], zeilen)

print("3) Groß-/Kleinschreibung (Windows unterscheidet sie bei Namen nicht)")
o = ordner_mit(["foto.jpg", "FOTO (2).JPG", "Foto (1).jpg"])
p, _, _ = plan(o)
check("'FOTO (2).JPG' kollidiert mit 'foto.jpg' -> 'FOTO_1.JPG'", p.get("FOTO (2).JPG") == "FOTO_1.JPG", p)
check("'Foto (1).jpg' kollidiert mit foto.jpg und FOTO_1.JPG -> 'Foto_2.jpg'", p.get("Foto (1).jpg") == "Foto_2.jpg", p)
check("Kein Ziel doppelt (ohne Groß-/Kleinschreibung)",
      len({n.lower() for n in p.values()}) == len(p), p)

print("4) Zählerreihen")
o = ordner_mit(["Bild_9.jpg", "Bild_10.jpg", "Bild_9 (1).jpg", "Serie_99.jpg", "Serie_100.jpg", "Serie_99 (1).jpg",
                "Jahr_2019.jpg", "Jahr_2019 (1).jpg"])
p, _, _ = plan(o)
check("Bild_9 belegt, Bild_10 belegt -> Bild_11", p.get("Bild_9 (1).jpg") == "Bild_11.jpg", p)
check("Serie_99 belegt, Serie_100 belegt -> Serie_101", p.get("Serie_99 (1).jpg") == "Serie_101.jpg", p)
check("Jahreszahl ist kein Zähler: Jahr_2019 belegt -> Jahr_2019_1", p.get("Jahr_2019 (1).jpg") == "Jahr_2019_1.jpg", p)

print("5) Mehrere Dateien wollen denselben Namen")
o = ordner_mit(["Foto (1).jpg", "Foto (2).jpg", "Foto (3).jpg"])
p, zeilen, _ = plan(o)
check("Erste bekommt 'Foto.jpg', die anderen werden hochgezählt",
      sorted(p.values()) == ["Foto.jpg", "Foto_1.jpg", "Foto_2.jpg"], p)
o2 = ordner_mit(["Doppelt.jpg"])
with open(os.path.join(o2, "Doppelt (1).jpg"), "w", encoding="utf-8") as f:
    f.write("INHALT:Doppelt.jpg")                    # bytegleich mit Doppelt.jpg
_, z2, _ = plan(o2)
check("Bytegleiches Duplikat wird im Plan gekennzeichnet", z2 and z2[0]["Duplikat"].startswith("identisch"), z2)

print("6) Sync-Konfliktkopien werden nicht umbenannt")
o = ordner_mit(["Foto.jpg", "Foto (# Name clash 2024-05-01 #).jpg"])
p, _, konflikte = plan(o)
check("Konfliktkopie nicht im Plan, aber aufgelistet", not p and len(konflikte) == 1, (p, konflikte))
# Schritt 203: Original schon in einem früheren Lauf bereinigt („Foto 1.jpg“ -> „Foto_1.jpg“)
o = ordner_mit(["Foto_1.jpg", "Foto 1 (# Name clash 2024-05-01 #).jpg", "Weg 2 (# Name clash 2024-05-01 #).jpg"])
with open(os.path.join(o, "Foto 1 (# Name clash 2024-05-01 #).jpg"), "w", encoding="utf-8") as f:
    f.write("INHALT:Foto_1.jpg")                     # bytegleich mit dem Original
p, _, konflikte = plan(o)
k = {z["Datei"]: z for z in konflikte}
z = k.get("Foto 1 (# Name clash 2024-05-01 #).jpg", {})
check("Schritt 203: Original unter dem bereinigten Namen gefunden und verglichen",
      z.get("Original") == "Foto_1.jpg" and z.get("Ergebnis", "").startswith("identisch"), konflikte)
check("Schritt 203: ohne Original weiter „Original fehlt“ (alter Name genannt)",
      k.get("Weg 2 (# Name clash 2024-05-01 #).jpg", {}).get("Ergebnis") == "Original fehlt"
      and k["Weg 2 (# Name clash 2024-05-01 #).jpg"]["Original"] == "Weg 2.jpg", konflikte)

print("7) Umbenennen und Rückgängig: nie überschreiben, alles zurück")
namen = ["foto.jpg", "FOTO (2).JPG", "Foto (1).jpg", "Bild_9.jpg", "Bild_10.jpg", "Bild_9 (1).jpg", "a b/c d (1).png"]
o = ordner_mit(namen)
def bestand(o):
    erg = {}
    for w, _, ns in os.walk(o):
        for n in ns:
            with open(os.path.join(w, n), encoding="utf-8") as f:
                erg[os.path.relpath(os.path.join(w, n), o)] = f.read()
    return erg
vorher = bestand(o)
with stumm():
    db.erstelle_plan(o)
    db.los(o)
nachher = bestand(o)
check("Gleich viele Dateien wie vorher - nichts überschrieben", len(nachher) == len(vorher), (vorher, nachher))
check("Jeder Inhalt ist noch genau einmal da", sorted(nachher.values()) == sorted(vorher.values()))
check("Ordner 'a b' bleibt, Datei darin bereinigt", os.path.isfile(os.path.join(o, "a b", "c_d.png")), nachher)
with stumm():
    db.zurueck(o)
check("Rückgängig: alle alten Namen und Inhalte zurück", bestand(o) == vorher, bestand(o))

print("8) Schritt 102 / Umbau-Schritt 4: Videos in einen Unterordner 'Videos' NEBEN ihren Fotos")
o = ordner_mit(["Foto 1.jpg", "Film 1.mp4", "Waller2 - JPG/clip (1).avi", "Waller2 - JPG/bild.jpg",
                "Tief/Unter/x.MOV", "Waller2 - JPG/Videos/clip.avi",       # 'clip.avi' gibt es im Ziel schon
                "Sub/dvd film.VOB", "Sub/aufnahme.ts",                       # Schritt 103: .VOB/.ts sind Videos
                "Live/IMG_4201.HEIC", "Live/IMG_4201.MOV"])                  # Live-Foto: Video bleibt beim Foto
vorher = bestand(o)
db.VIDEOS_VERSCHIEBEN = True
try:
    with stumm():
        db.erstelle_plan(o)
    _ausgabe = io.StringIO()
    with contextlib.redirect_stdout(_ausgabe):
        db.los(o)
    nachher = bestand(o)
    # Schritt 104: Abschluss nennt das Verschieben deutlich (Zahl in der Ergebniszeile + Zielordner)
    check("Ergebniszeile nennt 'davon Videos verschoben: 5' und „neben ihren Fotos“",
          "| davon Videos verschoben: 5 |" in _ausgabe.getvalue()
          and "5 Videos in einen Unterordner „Videos“ neben ihren Fotos verschoben" in _ausgabe.getvalue(),
          _ausgabe.getvalue())
    check("Jedes Video im Unterordner 'Videos' seines eigenen Ordners, Namen bereinigt",
          nachher.get(os.path.join("Videos", "Film_1.mp4")) == "INHALT:Film 1.mp4"
          and nachher.get(os.path.join("Tief", "Unter", "Videos", "x.MOV")) == "INHALT:Tief/Unter/x.MOV"
          and nachher.get(os.path.join("Sub", "Videos", "dvd_film.VOB")) == "INHALT:Sub/dvd film.VOB"
          and nachher.get(os.path.join("Sub", "Videos", "aufnahme.ts")) == "INHALT:Sub/aufnahme.ts", nachher)
    check("Name im Ziel belegt: hochgezählt, nichts überschrieben",
          nachher.get(os.path.join("Waller2 - JPG", "Videos", "clip_1.avi")) == "INHALT:Waller2 - JPG/clip (1).avi"
          and nachher.get(os.path.join("Waller2 - JPG", "Videos", "clip.avi")) == "INHALT:Waller2 - JPG/Videos/clip.avi",
          nachher)
    check("Live-Foto: das Video bleibt beim Foto", nachher.get(os.path.join("Live", "IMG_4201.MOV"))
          == "INHALT:Live/IMG_4201.MOV", nachher)
    check("Fotos bleiben an ihrem Ort (nur Name bereinigt)", "Foto_1.jpg" in nachher
          and os.path.join("Waller2 - JPG", "bild.jpg") in nachher and len(nachher) == len(vorher), nachher)
    _ausgabe = io.StringIO()
    with contextlib.redirect_stdout(_ausgabe):
        db.zurueck(o)
    check("Rückgängig: Videos zurück an den alten Ort, alle Inhalte wie vorher", bestand(o) == vorher, bestand(o))
    check("Rückgängig nennt die zurückgeholten Videos", "davon 5 Videos aus „Videos“" in _ausgabe.getvalue(),
          _ausgabe.getvalue())
    check("Rückgängig: leer gewordene Videos-Ordner entfernt, vorhandene bleiben",
          not os.path.exists(os.path.join(o, "Tief", "Unter", "Videos"))
          and not os.path.exists(os.path.join(o, "Videos")) and os.path.isdir(os.path.join(o, "Tief", "Unter"))
          and os.path.isdir(os.path.join(o, "Waller2 - JPG", "Videos")))
    db.VIDEOS_VERSCHIEBEN = False
    p, _, _ = plan(o)
    check("Häkchen aus: Videos bleiben im Ordner (nur Name bereinigt)", p.get("Film 1.mp4") == "Film_1.mp4", p)
    # Schritt 146: Video in einem Videos-UNTERordner (Struktur JJJJ\MM\Videos) bleibt, wo es ist
    o2 = ordner_mit(["2020-09-05 Feier/Videos/clip.mp4", "2023/03/Videos/film.mov", "2023/03/frei.mp4"])
    db.VIDEOS_VERSCHIEBEN = True
    with stumm():
        db.erstelle_plan(o2)
    neu = {z["Alt"]: z["Neu"] for z in db.lies(db.plan_datei(o2))}
    check("Schritt 146: Video in „…\\Videos“-Unterordner wird nicht verschoben",
          "clip.mp4" not in neu and "film.mov" not in neu, neu)
    check("Loses Video daneben kommt nach „2023\\03\\Videos“ (neben seine Fotos)",
          neu.get("frei.mp4") == os.path.join("Videos", "frei.mp4"), neu)
    check("Schritt 146: video_ziel None für Unterordner „Videos“ (auch klein geschrieben)",
          db.video_ziel(o2, os.path.join(o2, "2023", "03", "videos")) is None
          and db.video_ziel(o2, os.path.join(o2, "2023", "03")) is not None)
    db.VIDEOS_VERSCHIEBEN = False
finally:
    db.VIDEOS_VERSCHIEBEN = False

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_einstellungen_sichern.py
# ====================================================================================================
DATEIEN['test_v26_einstellungen_sichern.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft "Einstellungen ▾" der Oberfläche mit ECHTEM Fenster: Sichern, Laden, automatische Sicherung vor dem
# Zurücksetzen - eigene Synonyme dürfen dabei nie verloren gehen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, time, glob, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
gui.lade_modelle = lambda url: []
antworten = []
ja = [True]
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), ja[0])[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))

EIGEN = "meinboot = Segelboot\nlieblingscafe = Café"
pf = os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json")
os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["TAG_SYNONYME"].delete("1.0", "end"); app.vars["TAG_SYNONYME"].insert("1.0", EIGEN)
app.vars["BILD_ORDNER"].set(r"D:\Fotos")
fenster.update()

print("0) Seiten mit Rollbalken (Schritt 78; seit Schritt 151 Rollbereiche der neuen Seiten)")
app.root.geometry("1324x640+-4000+0"); app.root.deiconify(); app.root.update()   # kurz außerhalb des Bildschirms zeigen
app.zeige_reiter("Schlagwörter"); app.root.update()
app._teiler_anpassen(); app.root.update()
_r = app.roll_seiten["Schlagwörter"]
check("Jeder bisherige Reiter liegt in einem Rollbereich", set(app.roll_seiten) == set(gui.REITER)
      and all(app.roll_seiten[n].inhalt is app.seiten[n] for n in gui.REITER))
check("Zu kleines Fenster: Rollbalken bei 'Schlagwörter'", _r.rollbar(),
      (_r.cv.winfo_height(), _r.inhalt.winfo_reqheight()))
_r.cv.yview_moveto(1.0); app.root.update()
check("Ganz nach unten gerollt: letzte Zeile sichtbar", abs(_r.cv.yview()[1] - 1.0) < 0.001
      and _r.cv.canvasy(_r.cv.winfo_height()) >= _r.inhalt.winfo_reqheight() - 2, _r.cv.yview())
app.root.geometry("1324x1400+-4000+0"); app.zeige_reiter("Gesichter"); app.root.update()
app._teiler_anpassen(); app.root.update()
check("Seite, die passt: kein Rollbalken", not app.roll_seiten["Gesichter"].rollbar(),
      (app.roll_seiten["Gesichter"].cv.winfo_height(), app.seiten["Gesichter"].winfo_reqheight()))
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0b) Nutzer 27.11.2026: „es sollte ohne scrollen funktionieren“ - in der Startgröße kein Rollbalken")
app.passe_fenstergroesse(app.root)
_g0 = gui.lies_geometrie(app.root.geometry())
app.root.geometry(f"{_g0[0]}x{_g0[1]}+-4000+0"); app.root.deiconify(); app.root.update()
_rollt = []
for _ziel in [("taggen", u) for u in ("durchlauf", "ki", "tags", "meta")] + [
        (s, None) for s in ("gesichter", "haustiere", "tageditor", "sicherungen", "bereinigen", "system")]:
    app.zeige_seite(*_ziel); app.root.update(); app._teiler_anpassen(); app.root.update()
    for _n, _rb in app.roll_seiten.items():
        if _rb.winfo_ismapped() and _rb.rollbar():
            _rollt.append((_ziel, _n, _rb.inhalt.winfo_reqheight(), _rb.cv.winfo_height()))
check("Startgröße: kein Unterreiter und keine Seite braucht einen Rollbalken", not _rollt, (_g0, _rollt))
# Schritt 159 (Nutzer 27.11.2026: „Wie vermeiden wir übrig gebliebenen Platz?“)
_px10 = gui.gui_stil.px(10)
_hoechst = max(app.seiten[n].winfo_reqheight() for n in ("Fotos taggen", "KI-Einstellungen", "Schlagwörter",
                                                         "Metadaten schreiben"))
check("„Fotos taggen“: Optionen genau so hoch wie der höchste Unterreiter (Rest bekommt das Protokoll)",
      abs(app.unter_rahmen.winfo_height() - _hoechst - 2 * _px10) <= 2
      and app.taggen_unten.pack_info()["expand"] in (1, True, "1"),
      (app.unter_rahmen.winfo_height(), _hoechst))
_leer = []
for _s in ("gesichter", "bereinigen"):
    app.zeige_seite(_s); app.root.update(); app._werkzeug_platz(_s); app.root.update()
    _a, _u, _rb = app.werkzeug_teile[_s]
    _platz, _bedarf, _kopf, _mindest = app._werkzeug_masse(_s)
    _frei = _platz - _bedarf - _kopf
    if _frei >= 0 and abs(_rb.winfo_height() - _bedarf) > 2:
        _leer.append((_s, "Inhalt nicht so hoch wie nötig", _rb.winfo_height(), _bedarf))
    if _frei >= 0 and abs(_u.winfo_y() - (_rb.winfo_y() + _rb.winfo_height())) > _px10 + 2:
        _leer.append((_s, "Leiste „Protokoll“ nicht direkt unter dem Inhalt", _u.winfo_y(), _rb.winfo_y()
                      + _rb.winfo_height()))
    if not app.protokoll_offen[_s] and _frei >= _mindest:
        _leer.append((_s, "zu, obwohl Platz für das Protokoll frei", _frei, _mindest))
check("Werkzeug-Seiten: kein eingeklemmter leerer Streifen – Protokoll füllt den Platz oder steht direkt unter "
      "dem Inhalt", not _leer, _leer)
app.protokoll_umschalten("bereinigen", False, manuell=True); app.root.update(); app._werkzeug_platz("bereinigen")
check("Von Hand zugeklappt: die Automatik klappt nicht wieder auf", not app.protokoll_offen["bereinigen"])
app.protokoll_manuell.discard("bereinigen")
check("Fortschrittsbalken erst ab dem ersten Vorgang sichtbar („fetter grauer Balken“)",
      not app.balken.winfo_manager() and app.fortschritt_text.cget("text") == "Bereit.",
      (app.balken.winfo_manager(), app.fortschritt_text.cget("text")))
check("„KI & Kontext“: Regeln und Hauptkategorien nebeneinander",
      app.vars["PROMPT_REGELN"].master.grid_info()["column"] == 0
      and app.vars["HAUPTKATEGORIEN"].master.grid_info()["column"] == 1
      and app.vars["PROMPT_REGELN"].master.grid_info()["row"] == app.vars["HAUPTKATEGORIEN"].master.grid_info()["row"])
check("„Schlagwörter“: die drei eigenen Listen nebeneinander",
      [app.vars[k].grid_info()["column"] for k in ("UNERWUENSCHTE_TAGS", "TAG_SYNONYME", "GESCHUETZTE_TAGS")] == [0, 1, 2]
      and len({app.vars[k].master for k in ("UNERWUENSCHTE_TAGS", "TAG_SYNONYME", "GESCHUETZTE_TAGS")}) == 1)
_l = app.ki_feste_tags_link
check("„KI & Kontext“: Link „Feste Tags & Ort je Ordner“ steht im Satz (Nachbarn links und rechts)",
      len(_l.master.pack_slaves()) == 3 and _l.master.pack_slaves()[1] is _l
      and _l.master.grid_info()["sticky"] == "w", _l.master.pack_slaves())
_l.event_generate("<Button-1>"); app.root.update()
check("Klick auf den Link führt zum Unterreiter „Durchlauf“", app.aktiv_unter == "durchlauf")
check("Auswahllisten: eigener, großer Pfeil im Feldrahmen",
      "Fq.Combobox.downarrow" in str(gui.ttk.Style().layout("TCombobox")))
def _hat_hinweis(w):
    return bool(w.bind("<Enter>"))
_ohne = [(k, w.winfo_class(), str(w.cget("text")) if "text" in w.keys() else "")
         for k, (_u, ws) in app.feld_widgets.items() for w in ws if not _hat_hinweis(w)]
_ohne += [(k, "Label", l.cget("text")) for k, l in getattr(app, "pfad_beschriftungen", {}).items()
          if not _hat_hinweis(l)]
check("Nutzer 27.11.2026 („Info fehlt!“): jede Beschriftung und jedes Feld einer Einstellung hat einen Hinweis",
      not _ohne, _ohne)
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0a) Fenster: Größe, Lage und Reiter werden gemerkt (Schritt 82)")
app.root.geometry("1324x700+-4000+0"); app.root.deiconify(); app.root.update()
app.zeige_reiter("Gesichter"); app.root.update()
app.fenster_merken()
_merk = json.load(open(app.fenster_merker(), encoding="utf-8"))
check("Gemerkt: Reiter, Geometrie, nicht maximiert", _merk.get("reiter") == "Gesichter" and not _merk.get("maximiert")
      and gui.lies_geometrie(_merk.get("geometrie")) is not None, _merk)
app.zeige_reiter("Fotos taggen"); app.fenster_platzieren(); app.root.update()
_g = gui.lies_geometrie(app.root.geometry())
_ber = gui.arbeitsbereich(app.root)
check("Beim Platzieren: letzter Reiter zurück, Fenster im Arbeitsbereich",
      app._reiter_name() == "Gesichter" and _g[0] >= _ber[0] and _g[1] >= _ber[1], (app._reiter_name(), _g, _ber))
os.remove(app.fenster_merker())
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0c) Reiter „Gesichter“ hat eine eigene Ausgabe (Schritt 86)")
app.root.geometry("1324x900+-4000+0"); app.root.deiconify(); app.root.update()
app.zeige_reiter("Fotos taggen"); app.root.update()
app.schreibe("Ergebnis: Aktualisiert: 6 (Testzeile Lauf)")
app.zeige_reiter("Gesichter"); app.root.update()
# Schritt 159: anfangs zu – außer es ist unter dem Inhalt Platz frei, dann füllt es ihn von selbst
check("Schritt 151/159: Protokoll der Werkzeug-Seite zu („▸ Protokoll anzeigen“) oder bei freiem Platz offen",
      ("anzeigen" in app.protokoll_kopf["gesichter"].cget("text") and not app.log_gesichter.winfo_ismapped())
      or ("ausblenden" in app.protokoll_kopf["gesichter"].cget("text") and app.protokoll_offen["gesichter"]),
      app.protokoll_kopf["gesichter"].cget("text"))
app.protokoll_umschalten("gesichter", True); app.root.update()
check("Im Reiter „Gesichter“: Lauf-Ausgabe ausgeblendet, eigene Ausgabe leer sichtbar",
      app.log_gesichter.winfo_ismapped() and not app.log_lauf.winfo_ismapped()
      and app.log_gesichter.get("1.0", "end").strip() == "")
app._ausgabe_fuer("gesichter"); app.schreibe("Gesichter: 7 Foto(s) untersucht (Testzeile)")
app.zeige_reiter("Fotos taggen"); app.root.update()
check("Zurück im Tagging-Reiter: Lauf-Ausgabe wieder da, Gesichter-Zeile nicht darin",
      app.log_lauf.winfo_ismapped() and "Testzeile Lauf" in app.log_lauf.get("1.0", "end")
      and "Testzeile)" not in app.log_lauf.get("1.0", "end"))
app.zeige_reiter("Gesichter"); app.root.update()
check("Gesichter-Ausgabe bleibt beim Hin- und Herwechseln erhalten",
      "Gesichter: 7 Foto(s)" in app.log_gesichter.get("1.0", "end"))
check("Rollbalken folgt der sichtbaren Ausgabe", str(app.ausgabe_balken.cget("command")).endswith("yview")
      and app.log_gesichter.cget("yscrollcommand") != "")
# Schritt 95: „Ordner bereinigen“/„Sicherungen“ mit eigener Ausgabe und eigener Fortschrittszeile
app.zeige_reiter("Fotos taggen"); app.root.update()
app.fortschritt_text.configure(text="Fertig nach 5 s. Ergebnis: Lauf (Testzeile)")
app.zeige_reiter("Ordner bereinigen"); app.root.update()
app._ausgabe_fuer("werkzeuge"); app.schreibe("Umbenannt: 9 | Fehler: 0 (Testzeile Bereinigen)")
check("Schritt 151: eine Aufgabe klappt das Protokoll ihrer Seite auf", app.protokoll_offen["bereinigen"])
app.fortschritt_text.configure(text="Fertig nach 0 s.  Umbenannt: 9 | Fehler: 0"); app.balken.configure(value=100)
app.zeige_reiter("Fotos taggen"); app.root.update()
check("Zurück aus „Ordner bereinigen“: Umbenennen-Meldungen unten weg, Lauf-Ausgabe und -Fortschritt wieder da",
      app.log_lauf.winfo_ismapped() and "Testzeile Bereinigen" not in app.log_lauf.get("1.0", "end")
      and "Testzeile Lauf" in app.log_lauf.get("1.0", "end")
      and app.fortschritt_text.cget("text") == "Fertig nach 5 s. Ergebnis: Lauf (Testzeile)",
      (app.fortschritt_text.cget("text"),))
app.zeige_reiter("Sicherungen"); app.protokoll_umschalten("sicherungen", True); app.root.update()
check("„Sicherungen“ zeigt dieselbe Werkzeug-Ausgabe samt ihrer Fortschrittszeile",
      app.ausgaben["werkzeuge"].winfo_ismapped() and "Testzeile Bereinigen" in app.ausgaben["werkzeuge"].get("1.0", "end")
      and "Umbenannt: 9" in app.fortschritt_text.cget("text"), app.fortschritt_text.cget("text"))
app._ausgabe_fuer("lauf")
for _w in app.ausgaben.values():
    _w.configure(state="normal"); _w.delete("1.0", "end"); _w.configure(state="disabled")
app.zeige_reiter("Fotos taggen"); app.root.withdraw(); app.root.update()

print("0b) Eigene Synonyme: kleines Feld, Knopf „In Bibliothek übernehmen“ (Schritt 80)")
_feld = app.vars["TAG_SYNONYME"]
_feld_vorher = _feld.get("1.0", "end-1c")
check("Feld 'Eigene Synonyme' ist zweizeilig", int(_feld.cget("height")) == 2, _feld.cget("height"))
_bib_alt, ft.BIBLIOTHEK_ORDNER = ft.BIBLIOTHEK_ORDNER, tempfile.mkdtemp()
_frage, _info, _fehler = gui.messagebox.askyesno, gui.messagebox.showinfo, gui.messagebox.showerror
_meldungen = []
gui.messagebox.askyesno = lambda *a, **k: True
gui.messagebox.showinfo = lambda *a, **k: _meldungen.append(a[1])
gui.messagebox.showerror = lambda *a, **k: _meldungen.append("FEHLER " + a[1])
try:
    _feld.delete("1.0", "end"); _feld.insert("1.0", "falsch ohne Gleichheitszeichen")
    check("Fehlerhafte Zeile: nichts übernommen, Feld bleibt", app.synonyme_in_bibliothek() is None
          and _feld.get("1.0", "end").strip() and _meldungen[-1].startswith("FEHLER"), _meldungen[-1:])
    _feld.delete("1.0", "end"); _feld.insert("1.0", "homag = HOMAG\nhunde = Hund")
    check("Übernehmen schreibt 2 Einträge und leert das Feld", app.synonyme_in_bibliothek() == 2
          and _feld.get("1.0", "end").strip() == "", _meldungen[-1:])
    _datei = open(os.path.join(ft.BIBLIOTHEK_ORDNER, "de", "Eigene_Synonyme.txt"), encoding="utf-8").read()
    check("Einträge stehen in Eigene_Synonyme.txt", "homag = HOMAG" in _datei and "hunde = Hund" in _datei)
    check("Leeres Feld: nur Hinweis", app.synonyme_in_bibliothek() is None)
finally:
    gui.messagebox.askyesno, gui.messagebox.showinfo, gui.messagebox.showerror = _frage, _info, _fehler
    ft.BIBLIOTHEK_ORDNER = _bib_alt
    ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    _feld.delete("1.0", "end"); _feld.insert("1.0", _feld_vorher)        # spätere Prüfungen brauchen den Inhalt
    gui.speichere_einstellungen(app.werte(), app.einstellungs_pfad)

print("1) Programm-Knöpfe unter „Technik & System“ (vorher Menü „Einstellungen ▾“, Schritt 151)")
eintraege = list(app.programm_knoepfe)
check("Alles exportieren/importieren (Schritt 173), Sichern, Laden, Sicherungen öffnen, Bibliotheken (ab Schritt 51), "
      "Desktop-Verknüpfung (Schritt 75), Zurücksetzen vorhanden",
      eintraege == ["export", "import", "sichern", "laden", "auto", "bibliotheken", "verknuepfung", "zuruecksetzen"]
      # Schritt 220: Schlüssel statt Beschriftung - die Beschriftung kommt aus haupt.json
      and app.programm_knoepfe["export"].cget("text") == "Alles exportieren (für neuen Rechner) …", eintraege)
check("… „Zurücksetzen“ als Gefahren-Knopf (rot)", app.programm_knoepfe["zuruecksetzen"].art
      == "gefahr")

print("2) Einstellungen sichern (in Datei)")
ziel = os.path.join(tmp, "Export", "meine.json")
gui.filedialog.asksaveasfilename = lambda **k: ziel
antworten.clear(); app.einstellungen_sichern()
daten = json.load(open(ziel, encoding="utf-8"))
check("Datei enthält eigene Synonyme", daten.get("TAG_SYNONYME") == EIGEN, daten.get("TAG_SYNONYME"))
check("Datei enthält Version und Zeitpunkt", daten.get("_fotiqueta") == ft.VERSION and "_gesichert" in daten)
check("Bestätigung mit Pfad", any(ziel in a for a in antworten), antworten)

print("3) Zurücksetzen sichert vorher automatisch")
ja[0] = True; antworten.clear()
# Schritt 143: nur die NEUE Sicherung zählen - „In Bibliothek übernehmen“ oben legt schon eine an (vorher hing das
# Ergebnis davon ab, ob beide in dieselbe Sekunde fielen und sich überschrieben)
_vorher = set(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "*.json")))
app.standardwerte()
auto = sorted(set(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "Einstellungen_*.json"))) - _vorher)
check("Automatische Sicherung angelegt", len(auto) == 1, auto)
check("Sicherung enthält eigene Synonyme", auto and json.load(open(auto[0], encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
check("Synonyme danach auf Standard", app.werte()["TAG_SYNONYME"] == gui.STANDARD["TAG_SYNONYME"])
check("Bilderordner bleibt", app.werte()["BILD_ORDNER"] == r"D:\Fotos")
check("Meldung nennt die Sicherung", any("gesichert in" in a and auto[0] in a for a in antworten), antworten)
ja[0] = False; antworten.clear()
app.vars["TAG_SYNONYME"].insert("end", "\nnochwas = Test")
app.standardwerte()
check("Abbrechen: nichts zurückgesetzt, keine neue Sicherung", "nochwas = Test" in app.werte()["TAG_SYNONYME"]
      and len(set(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "*.json"))) - _vorher) == 1)
_s1 = gui.auto_sicherung(app.werte(), pf); _s2 = gui.auto_sicherung(app.werte(), pf)
check("Schritt 143: zwei Sicherungen in derselben Sekunde überschreiben sich nicht", _s1 != _s2
      and os.path.isfile(_s1) and os.path.isfile(_s2), (_s1, _s2))
ja[0] = True

print("4) Einstellungen laden")
app.vars["BILD_ORDNER"].set(r"E:\Andere")
antworten.clear()
check("Laden meldet Erfolg", app.einstellungen_laden(auto[0]) is True, antworten)
check("Eigene Synonyme wieder da", app.werte()["TAG_SYNONYME"] == EIGEN, app.werte()["TAG_SYNONYME"][:80])
check("Aktueller Bilderordner bleibt beim Laden", app.werte()["BILD_ORDNER"] == r"E:\Andere")
check("Geladenes sofort gespeichert", json.load(open(pf, encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
falsch = os.path.join(tmp, "falsch.json"); json.dump({"irgendwas": 1}, open(falsch, "w"))
antworten.clear()
check("Fremde Datei wird abgelehnt", app.einstellungen_laden(falsch) is False
      and any("keine Fotiqueta-Einstellungen" in a for a in antworten), antworten)
kaputt = os.path.join(tmp, "kaputt.json"); open(kaputt, "w").write("{nicht json")
antworten.clear()
check("Kaputte Datei wird abgelehnt", app.einstellungen_laden(kaputt) is False
      and any(a.startswith("FEHLER") for a in antworten), antworten)

print("5) Höchstzahl automatischer Sicherungen")
ordner = gui.auto_sicherungs_ordner(pf)
for i in range(gui.MAX_AUTO_SICHERUNGEN + 3):
    open(os.path.join(ordner, f"Einstellungen_2000-01-01_00-00-{i:02d}.json"), "w").write("{}")
gui.auto_sicherung(app.werte(), pf)
check(f"Höchstens {gui.MAX_AUTO_SICHERUNGEN} Sicherungen, die neueste bleibt",
      len(glob.glob(os.path.join(ordner, "Einstellungen_*.json"))) == gui.MAX_AUTO_SICHERUNGEN
      and not os.path.exists(os.path.join(ordner, "Einstellungen_2000-01-01_00-00-00.json")))

print("6) Neue Oberfläche (Schritt 51): Reiter nach Arbeitsablauf, Rahmen, Modus, Startleiste, Statuszeile")
check("Jedes Feld aus FELDER hat ein Eingabeelement", all(f[0] in app.vars for f in gui.FELDER),
      [f[0] for f in gui.FELDER if f[0] not in app.vars])
check("Jedes Feld gehört zu einem vorhandenen Reiter", all(f[4] in gui.REITER + ["oben"] for f in gui.FELDER),
      {f[4] for f in gui.FELDER} - set(gui.REITER + ["oben"]))
def rahmen(w):
    for k in w.winfo_children():
        yield from ([k] if isinstance(k, gui.ttk.LabelFrame) else []) + list(rahmen(k))
titel = [r.cget("text") for r in rahmen(app.seiten_flaeche)]
check("Beschriftete Rahmen wie im Prototyp (Schritt 152)", all(t in titel for t in (
    "Ablauf", "Welche Bilder überspringen?", "Feste Tags & Ort je Ordner (gilt auch für Unterordner)",
    "Ortsdaten (GPS & OpenStreetMap)", "Was die KI erfährt", "Inhaltliche Regeln für die KI", "Hauptkategorien",
    "Tag-Anzahl & Angleichen", "Prüfung", "Eigene Listen & Bibliotheken", "Tag-Hierarchie",  # 27.11.2026: ohne
    "Vorhandene Metadaten", "Datei, Norm & Bericht", "Alle vorhandenen Tags ersetzen",    #   scrollen, enger
    "Sicherungs-Einstellungen", "Gesicherte Läufe & einzelne Fotos verwalten",   # „Ordner bereinigen“: Schritt-
    "KI-Server & Modell-Parameter", "Pfade", "Programm")), titel)                  #   Karten (Schritt 158, test_v15)
def rahmen_von(feld):
    w = app.vars[feld] if not isinstance(app.vars[feld], gui.tk.Variable) else app.feld_widgets[feld][1][-1]
    while w is not None and not isinstance(w, gui.ttk.LabelFrame):
        w = w.master
    return w.cget("text") if w is not None else None
check("„KI & Kontext“ bündelt, was die KI erfährt (vorher auf drei Reiter verteilt)",
      {rahmen_von(k) for k in ("AUFNAHMEZEIT_AN_KI", "TAGESZEIT_PRUEFEN", "VORHANDENE_TAGS_ALS_KONTEXT",
                               "VORHANDENE_TAGS_ALS_VORLAGE", "ORDNERNAME_AN_KI")} == {"Was die KI erfährt"})
check("„Technik & System“: KI-Server, Adresse und Modell-Parameter", {rahmen_von(k) for k in (
      "LM_STUDIO_URL", "MAX_BILDSEITE", "KI_TEMPERATUR", "MAX_ANTWORT_TOKENS", "KI_TIMEOUT",
      "KI_MAX_FEHLER_FOLGE")} == {"KI-Server & Modell-Parameter"}
      and str(app.feld_widgets["LM_STUDIO_URL"][1][-1]).startswith(str(app.ansichten["system"])))
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
check("Modus 'normal' aus den Schaltern", app.modus.get() == "normal", app.modus.get())
app.seg_knoepfe["vergleich"].event_generate("<Button-1>"); app.root.update()
check("Modus-Umschalter „Vergleichsmodus“ setzt NUR_VERGLEICHEN (Schritt 151)", app.vars["NUR_VERGLEICHEN"].get() is True
      and app.vars["NUR_ANALYSIEREN"].get() is False and app.modus.get() == "vergleich")
_vn = [w for w in app.vergleich_name_zeile.winfo_children() if isinstance(w, gui.ttk.Entry)][0]
check("Vergleichsmodus: Feld „Bezeichnung“ bedienbar", not _vn.instate(["disabled"]))
app.vars["VERGLEICH_NAME"].set("Test-Bezeichnung"); app.setze_modus("normal"); app.root.update()
check("Normaler Durchlauf: Feld „Bezeichnung“ ausgegraut, Wert bleibt (Nutzer 27.11.2026)",
      _vn.instate(["disabled"]) and app.vars["VERGLEICH_NAME"].get() == "Test-Bezeichnung")
app.vars["VERGLEICH_NAME"].set(""); app.setze_modus("vergleich"); app.root.update()
check("… Umschalter zeigt den Modus (blau) und das Schild „Fotos bleiben unverändert“",
      app.seg_knoepfe["vergleich"].cget("bg") == gui.AKZENT and "unverändert" in app.sicherung_schild.cget("text"))
app.vars["NUR_ANALYSIEREN"].set(True); app.root.update()
check("Geladene Einstellung (NUR_ANALYSIEREN) wählt 'Nur analysieren'", app.modus.get() == "analyse"
      and app.seg_knoepfe["analyse"].cget("bg") == gui.AKZENT, app.modus.get())
app.setze_modus("normal"); app.root.update()
check("Nutzer 27.11.2026 „Nie ohne Sicherung“: kein Häkchen zum Abschalten, nicht in den Einstellungen",
      "SICHERUNG_ERSTELLEN" not in app.vars and all(f[0] != "SICHERUNG_ERSTELLEN" for f in gui.FELDER))
check("Normaler Durchlauf: immer grünes Schild „Sicherung aktiv“", "aktiv" in app.sicherung_schild.cget("text")
      and app.sicherung_schild.cget("fg") == gui.GRUEN, app.sicherung_schild.cget("text"))
gui.ft.SICHERUNG_ERSTELLEN = False
_fe = gui.uebernehme_einstellungen(app.werte(), pruefe=gui.TAGEDITOR_PRUEFT)   # Bilderordner D:\Fotos gibt es nicht
check("Übernehmen der Einstellungen schaltet die Sicherung immer ein", not _fe and gui.ft.SICHERUNG_ERSTELLEN is True, _fe)
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
# Schritt 152: Ausgrauen je Modus (vorsichtig: nur, was sicher nicht wirkt)
def grau(k):
    w = app.feld_widgets[k][1][-1]
    return (w.cget("fg") == gui.HELLGRAU) if isinstance(w, gui.tk.Text) else w.instate(["disabled"])
app.setze_modus("vergleich"); app.root.update()
check("Vergleichsmodus: „Datei & Norm“ ausgegraut (schreibt nichts in die Fotos)",
      all(grau(k) for k in ("UNVERAENDERTE_NICHT_SCHREIBEN", "DATEIDATUM_ERHALTEN", "IPTC_NORMGERECHT")))
check("… KI-Optionen und „Frühere KI-Tags ersetzen“ bleiben bedienbar (wirken auf den Vergleich)",
      not any(grau(k) for k in ("AUFNAHMEZEIT_AN_KI", "KI_TAGS_ERSETZEN", "ALLE_TAGS_ERSETZEN", "BESTAND_ANGLEICHEN")))
app.setze_modus("analyse"); app.root.update()
check("Nur analysieren: KI & Kontext, Schlagwörter, Metadaten und Probelauf ausgegraut",
      all(grau(k) for k in ("AUFNAHMEZEIT_AN_KI", "PROMPT_REGELN", "HAUPTKATEGORIEN", "KI_MIN_TAGS",
                            "UNERWUENSCHTE_TAGS", "KI_TAGS_ERSETZEN", "PROBELAUF_AKTIV", "PROBELAUF_ANZAHL")))
check("… CSV-Bericht, Überspringen und Ortsdaten bleiben bedienbar",
      not any(grau(k) for k in ("CSV_EXPORTIEREN", "GLEICHES_MODELL_UEBERSPRINGEN", "GPS_ZU_ORT_AUFLOESEN")))
check("… Hinweis „ausgegraute Optionen wirken in diesem Modus nicht“", "ausgegraut" in app.modus_info.cget("text"))
_st = gui.ttk.Style()
check("Ausgegraute Beschriftung behält den weißen Hintergrund (Nutzer 27.11.2026)",
      _st.lookup("TLabel", "background", ["disabled"]) == gui.KARTE
      and _st.lookup("TCheckbutton", "background", ["disabled"]) == gui.KARTE)
check("„verarbeiteten Bildern stoppen“ wird mit dem Probelauf grau", any(
      isinstance(w, gui.ttk.Label) and w.cget("text") == "verarbeiteten Bildern stoppen" and w.instate(["disabled"])
      for w in app.feld_widgets["PROBELAUF_ANZAHL"][1]))
app.setze_modus("normal"); app.root.update()
check("Normaler Durchlauf: alles wieder bedienbar (außer der Vergleichs-Bezeichnung), Werte unverändert",
      not any(grau(k) for k in app.feld_widgets if k != "VERGLEICH_NAME") and "ausgegraut" not in
      app.modus_info.cget("text") and app.vars["KI_MIN_TAGS"].get() != "")
# Schritt 152: „Hilfe zu dieser Seite“ + F1 -> passender Teil der Anleitung
_geoeffnet = []
_alt_oh = gui.oeffne_hilfe
gui.oeffne_hilfe = lambda teil: _geoeffnet.append(teil)
_hilfe_soll = (("taggen", "durchlauf", "04_Fotos_taggen"), ("taggen", "ki", "10_KI"),      # Schritt 168: neu nummeriert
               ("taggen", "tags", "09_Schlagwoerter"), ("taggen", "meta", "08_Metadaten_schreiben"),
               ("gesichter", None, "05_Gesichter"), ("tageditor", None, "06_Tag_Editor"),
               ("sicherungen", None, "11_Sicherungen"), ("bereinigen", None, "12_Ordner_bereinigen"))
for _seite, _unter, _soll in _hilfe_soll:
    app.zeige_seite(_seite, _unter); app.hilfe_oeffnen()
check("Hilfe-Link folgt Seite und Unterreiter (Tag-Editor: eigener Teil 06)",
      _geoeffnet == [s for _, _, s in _hilfe_soll], _geoeffnet)
check("Jede Seite hat den Link „Hilfe zu dieser Seite“", set(app.hilfe_links) == set(app.ansichten)
      and all("Hilfe" in l.cget("text") for l in app.hilfe_links.values()))
check("F1 ist im Hauptfenster belegt", bool(app.root.bind("<F1>")))
gui.oeffne_hilfe = _alt_oh
# Regler: modern, ganze Stufen, folgen der Variable (Nutzer 27.11.2026)
_rg = app.gesichter_regler["GESICHT_VORSCHLAEGE"]
check("Regler im modernen Stil", str(_rg.cget("style")) == "Fq.Horizontal.TScale")
_rg.set(1.4); app.root.update()
check("… rastet auf ganze Stufen ein", app.vars["GESICHT_VORSCHLAEGE"].get() == 1, app.vars["GESICHT_VORSCHLAEGE"].get())
app.vars["GESICHT_VORSCHLAEGE"].set(-2); app.root.update()
check("… „Standardwerte“ o. ä. bewegt den Knopf mit", abs(float(_rg.get()) + 2) < 0.01, _rg.get())
app.vars["GESICHT_VORSCHLAEGE"].set(0)
_x = [app.gesichter_regler[k].winfo_rootx() for k in ("GESICHT_VORSCHLAEGE", "GESICHT_GRUPPIERUNG")]
check("… beide Regler beginnen an derselben Stelle", _x[0] == _x[1] or not app.gesichter_regler[
      "GESICHT_VORSCHLAEGE"].winfo_ismapped(), _x)
# Schritt 155: Seite „Gesichter“ in drei Schritten mit Stand (Prototyp)
_basis = {"verfuegbar": True, "grund": "", "gelernt": 0, "personen": 0, "ordner": True, "dateien": 10,
          "nicht_durchsucht": 10, "offen": (0, 0), "bibliothek": True}
_k = app.gs_karten
app.gesichter_schritte_zeigen(dict(_basis, bibliothek=False))
check("Ohne Foto-Bibliothek: Schritt 1 gesperrt, 2 und 3 warten, Statuszeile „Foto-Bibliothek wählen“ (Nutzer 27.11.2026)",
      not _k["lernen"][5].aktiv and "Foto-Bibliothek" in _k["lernen"][3].cget("text")
      and _k["suchen"][3].cget("text") == "erst nach Schritt 1" and "Foto-Bibliothek wählen" in app.gs_weiter.cget("text"))
app.gesichter_schritte_zeigen(dict(_basis))
check("Ohne Schritt 1 keine Zahl in Schritt 2", _k["suchen"][3].cget("text") == "erst nach Schritt 1")
check("Nichts gelernt: Schritt 1 rot und als nächster blau umrahmt, Statuszeile „Weiter mit Schritt 1“",
      "nie gelernt" in _k["lernen"][3].cget("text") and _k["lernen"][3].cget("fg") == gui.ROT
      and int(_k["lernen"][0].cget("highlightthickness")) == 2 and "Schritt 1" in app.gs_weiter.cget("text"))
check("… Schritt 3 wartet (gesperrt)", not _k["zuordnen"][5].aktiv)
app.gesichter_schritte_zeigen(dict(_basis, gelernt=4721, personen=83))
check("Gelernt, Ordner nicht durchsucht: Schritt 2 ist der nächste („offen · 10 von 10 Fotos“)",
      _k["suchen"][3].cget("text") == "offen · 10 von 10 Fotos" and int(_k["suchen"][0].cget("highlightthickness")) == 2
      and "4.721" in _k["lernen"][3].cget("text"))
app.gesichter_schritte_zeigen(dict(_basis, gelernt=4721, personen=83, nicht_durchsucht=0, offen=(37, 21)))
check("Alles durchsucht: Schritt 3 „37 offen“, grüne Statuszeile mit „Jetzt zuordnen“",
      _k["zuordnen"][3].cget("text") == "37 offen" and app.gesichter_status.cget("fg") == gui.GRUEN
      and "37 Gesichter in 21 Fotos" in app.gesichter_status.cget("text") and "zuordnen" in app.gs_weiter.cget("text"))
check("… Zahl-Schild „37“ bei „Gesichter“ in der Seitenleiste", app.nav_zahl["gesichter"].cget("text") == "37"
      and bool(app.nav_zahl["gesichter"].winfo_manager()))
app.gesichter_schritte_zeigen(dict(_basis, gelernt=4721, personen=83, nicht_durchsucht=0))
check("Nichts offen: kein „Weiter“, Zahl-Schild weg", app.gs_weiter.cget("text") == ""
      and not app.nav_zahl["gesichter"].winfo_manager())
_gst = app.gesichter_stand(os.path.join(tempfile.mkdtemp(), "gibt_es_nicht"))
check("Stand ohne Bilderordner: kein Absturz, Ordner fehlt", _gst["ordner"] is False and _gst["dateien"] == 0)
app.setze_modus("analyse"); app.root.update()
check("Statuszeile unter „Durchlauf“: bei „Nur analysieren“ nie", "nie" in app.gesichter_zeile.cget("text"))
app.setze_modus("normal"); app.vars["GESICHTER_IM_LAUF"].set(True); app.root.update()
check("… normal + mitsuchen: „mitgesucht“", "mitgesucht" in app.gesichter_zeile.cget("text"))
app.vars["GESICHTER_IM_LAUF"].set(False); app.root.update()
check("… aus: „nicht mitgesucht“", "nicht" in app.gesichter_zeile.cget("text"))
check("Seitentitel im tiefen Blau, Rahmentitel im dunklen Blau",
      _st.lookup("Gruppe.TLabelframe.Label", "foreground") == gui.AKZENT_DUNKEL)
_fehlt = [t for t in set(gui.HILFE_TEILE.values()) if not gui.hilfe_pfad(t)]
check("Jeder verlinkte Teil der Anleitung liegt als PDF im Ordner „Anleitung“", not _fehlt, _fehlt)
app.zeige_seite("taggen", "durchlauf")
check("Start und Aktionen nur auf der Seite „Fotos taggen“ (nicht in den Werkzeugen, Schritt 98)",
      str(app.start_stopp.knopf).startswith(str(app.ansichten["taggen"]))
      and str(app.problem_knopf).startswith(str(app.ansichten["taggen"])))
check("Seitenleiste: Workflow, Werkzeuge, System in der Reihenfolge des Prototyps",
      list(app.nav) == ["taggen", "gesichter", "haustiere", "tageditor", "sicherungen", "bereinigen", "system"],
      list(app.nav))                                     # Schritt 188: „Haustiere“ nach „Gesichter“
# Start/Stopp als EIN Knopf (Nutzer 27.11.2026)
_k, _aufrufe = app.start_stopp.knopf, []
_alt_start, _alt_stopp, _alt_laeuft = app.starten, app.stoppen, app.lauf.laeuft
app.starten, app.stoppen = (lambda *a: _aufrufe.append("start")), (lambda: _aufrufe.append("stopp"))
check("Bereit: ein Knopf „▶ Start“", "Start" in _k.cget("text") and _k.art == "primaer" and _k.aktiv)
app.start_knopf.configure(state="disabled"); app.stopp_knopf.configure(state="normal")
check("Läuft: derselbe Knopf zeigt „■ Stoppen“ (rot)", "Stoppen" in _k.cget("text") and _k.art == "stopp")
_k.invoke()
check("… in der ersten Sekunde gesperrt (kein Stopp durch Doppelklick)", _aufrufe == [], _aufrufe)
app.start_stopp._gesperrt_bis = 0; app.start_stopp.zeigen(); _k.invoke()
check("… danach stoppt ein Klick den Lauf", _aufrufe == ["stopp"], _aufrufe)
app.lauf.laeuft = lambda: True; app.lauf.stopp_gewuenscht = True; app.stopp_knopf.configure(state="disabled")
check("Nach dem Klick: grau „Wird gestoppt …“ bis das Foto fertig ist", "gestoppt" in _k.cget("text") and not _k.aktiv)
app.lauf.laeuft, app.lauf.stopp_gewuenscht = _alt_laeuft, False
app.start_knopf.configure(state="normal"); _k.invoke()
check("Laufende: wieder „▶ Start“, Klick startet", "Start" in _k.cget("text") and _aufrufe == ["stopp", "start"], _aufrufe)
check("Stellvertreter melden ihren Zustand wie ttk-Knöpfe", app.start_knopf.cget("state") == "normal"
      and app.stopp_knopf.cget("state") == "disabled")
app.starten, app.stoppen = _alt_start, _alt_stopp
# Schritt 211: Statuszeile aus der Kennung der Zeile (ft_ausgabe), nicht aus dem Text
app.aktualisiere_statuszeile("Bestandsaufnahme: …", {"art": "bestand", "gesamt": 394, "getaggt": 212, "offen": 182})
app.aktualisiere_statuszeile("Modell: qwen3-vl-8b-instruct", {"art": "modell", "modell": "qwen3-vl-8b-instruct"})
app.aktualisiere_statuszeile("Bestandsaufnahme: 1 Bilder | Offen: 1")         # ohne Kennung: ändert nichts
check("Statuswerte aus der Bestandsaufnahme", [app.status_werte[k].cget("text").strip() for k in
      ("gesamt", "offen", "getaggt")] == ["394", "182", "212"])
app.aktualisiere_statuszeile("Bestand nach dem Lauf: …", {"art": "bestand", "nach_lauf": True, "gesamt": 394,
                                                          "getaggt": 229, "offen": 165})
check("Statuszeile am Laufende aus 'Bestand nach dem Lauf' (Schritt 54)", [app.status_werte[k].cget("text").strip()
      for k in ("gesamt", "offen", "getaggt")] == ["394", "165", "229"])
check("Einzahl/Mehrzahl statt 'Lauf/Läufe'", (gui.laeufe_text(1), gui.laeufe_text(3), gui.laeufe_text(2, dativ=True))
      == ("1 Lauf", "3 Läufe", "2 Läufen"))
werte_vorher = app.werte()
# Schritt 239: dazu die sprachabhängigen Felder der anderen Tag-Sprachen („HAUPTKATEGORIEN@en“ …)
_je = {gui.gui_einstellungen.sprach_schluessel(k, s) for k in gui.gui_einstellungen.JE_TAG_SPRACHE for s in ("en", "es")}
check("Werte der Oberfläche vollständig (Einstellungsschlüssel unverändert)",
      set(werte_vorher) == {f[0] for f in gui.FELDER} | _je, set(werte_vorher) ^ ({f[0] for f in gui.FELDER} | _je))

print("7) Schritt 52: Rückfrage zur Sicherung beim Start, Zusammenfassung am Laufende")
text, ohne = gui.sicherungs_hinweis_start(False, r"D:\Sicherung")
check("Ohne Sicherung: deutliche Warnung, Wiederherstellen NICHT möglich", ohne and "SICHERUNG IST AUS" in text
      and "NICHT möglich" in text, text)
text, ohne = gui.sicherungs_hinweis_start(True, r"D:\Sicherung")
check("Mit Sicherungsordner: Ort und 'rückgängig' genannt", not ohne and r"D:\Sicherung\Laeufe" in text
      and "rückgängig machen" in text, text)
text, ohne = gui.sicherungs_hinweis_start(True, "")
check("Sicherung ohne Ordner: *_original, einzelne Fotos", not ohne and "*_original" in text
      and "Einzelne Fotos" in text, text)
info = {"ergebnis": "Aktualisiert: 12, Übersprungen: 3, Fehler KI: 1", "fehler": 1, "aktualisiert": 12,
        "ansehen": 4, "gesichert": 12,
        "csv": r"D:\Fotos\Tagging_Auswertung_2026.csv"}
text, warnen = gui.zusammenfassung_lauf(info, "normal", True, "3 min")
check("Zusammenfassung: Dauer, Ergebnis, Bitte ansehen, Sicherung, CSV", all(s in text for s in (
    "Lauf beendet nach 3 min", "Aktualisiert: 12", "Bitte ansehen: 4 Fotos", "12 Fotos gesichert",
    "rückgängig machen", "Tagging_Auswertung_2026.csv")), text)
check("Fehler im Ergebnis -> Warnsymbol", warnen)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Aktualisiert: 5", "aktualisiert": 5}, "normal", False)
check("Ohne Sicherung: 'NICHT rückgängig' und Warnsymbol", warnen and "NICHT rückgängig" in text
      and "5 Fotos" in text, text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Vergleich: 19, Übersprungen: 2"}, "vergleich", False)
check("Vergleichsmodus: keine Fotos verändert, keine Warnung", not warnen and "keine Fotos verändert" in text, text)
text, _ = gui.zusammenfassung_lauf({"ergebnis": "Übersprungen: 7"}, "normal", True, gestoppt=True)
check("Nichts geändert, gestoppt", "kein Foto verändert" in text and "(gestoppt)" in text, text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Fehler KI: 5", "fehler": 5,
                                          "abbruch": "[Abbruch] 5 KI-Fehler in Folge - LM Studio/Modell prüfen"},
                                         "normal", True)
check("Abbruch erscheint in der Zusammenfassung", warnen and "[Abbruch]" in text, text)
_teile, _ = gui.zusammenfassung_teile({"ergebnis": "Aktualisiert: 2", "aktualisiert": 2, "ansehen": 3, "gesichert": 2,
                                       "rechtschreibung": "Rechtschreibung: 1 unbekanntes Wort", "csv": r"D:\x\T.csv"},
                                      "normal", True, "1 min")
check("Zusammenfassung gegliedert (27.11.2026): Arten je Abschnitt",
      [a for a, _t in _teile] == ["kopf", "ergebnis", "ansehen", "sicherung", "rechtschreibung", "csv"], _teile)
check("Gegliederter und einfacher Text sind gleich", "\n\n".join(t for _a, t in _teile)
      == gui.zusammenfassung_lauf({"ergebnis": "Aktualisiert: 2", "aktualisiert": 2, "ansehen": 3, "gesichert": 2,
                                   "rechtschreibung": "Rechtschreibung: 1 unbekanntes Wort", "csv": r"D:\x\T.csv"},
                                  "normal", True, "1 min")[0])
meldungen, geoeffnet = [], []
def dialog_attrappe(eltern, text, optionen, **k):
    meldungen.append(("WARNUNG" if k.get("symbol") == "warning" else "INFO", k.get("kopf", "") + "\n\n" + text,
                      [o[0] for o in optionen], k.get("fokus")))
    wahl = [o[1] for o in optionen if o[0] == "Bericht öffnen"]   # Knopf "Bericht öffnen" (Schritt 69: nicht mehr
    return wahl[0] if wahl else optionen[0][1]                    #   der erste - davor "Problemfotos ansehen")
gui.waehle_knopf = dialog_attrappe
gui.oeffne = lambda p: geoeffnet.append(p)
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1]))
app.lauf_info, app.lauf_modus, app.lauf_sicherung_an, app.aufgabe_art = {}, "normal", True, "lauf"
_csv = os.path.join(tmp_bericht := tempfile.mkdtemp(), "T.csv")
for z, k in [("Lauf-Sicherung: 2 Bild(er) in D:\\S\\Laeufe\\x", {"art": "gesichert", "anzahl": 2}),
             ("Ergebnis: Aktualisiert: 2, Übersprungen: 1", {"art": "ergebnis", "inhalt": "Aktualisiert: 2, Übersprungen: 1",
                                                            "zaehler": {"Aktualisiert": 2, "Übersprungen": 1},
                                                            "fehler": 0, "aktualisiert": 2}),
             ("Bitte ansehen (1):", {"art": "ansehen", "anzahl": 1}), ("  a.jpg  -  möglicherweise unscharf", None),
             ("Ergebnis: 3 Fotos untersucht", {"art": "ergebnis", "fehler": 0}),   # Aufgabe: nicht in die Zusammenfassung
             ("CSV-Auswertung gespeichert unter: " + _csv, {"art": "csv", "pfad": _csv})]:
    app.merke_laufzeile(z, k)   # Schritt 211: aus der Kennung
open(os.path.join(tmp_bericht, "T.csv"), "w").close()
app.start_zeit = time.time()
app.lauf_beendet()
for _ in range(20):
    app.root.update(); time.sleep(0.02)
check("Nach dem Lauf erscheint die Zusammenfassung (mit OK zu bestätigen)", len(meldungen) == 1
      and meldungen[0][0] == "INFO" and "2 Fotos gesichert" in meldungen[0][1]
      and "Bitte ansehen: 1 Foto " in meldungen[0][1], meldungen)
check("Knöpfe 'Problemfotos ansehen (1)', 'Bericht öffnen' und 'OK' (Problemfotos vorausgewählt, 27.11.2026)",
      meldungen and meldungen[0][2] == ["Problemfotos ansehen (1)", "Bericht öffnen", "OK"] and meldungen[0][3] == 0,
      meldungen)
check("'Bericht öffnen' öffnet den CSV-Bericht des Laufs", geoeffnet == [os.path.join(tmp_bericht, "T.csv")], geoeffnet)
meldungen.clear(); app.aufgabe_art = "aufgabe"; app.lauf_beendet()
for _ in range(10):
    app.root.update(); time.sleep(0.02)
check("Dateinamen-/Sicherungs-Aufgaben: keine Lauf-Zusammenfassung", not meldungen, meldungen)

print("8) Schritt 53: Nach dem Lauf herunterfahren (echter Befehl ersetzt - der Test fährt nichts herunter)")
befehle = []
gui.herunterfahren_planen = lambda s=gui.HERUNTERFAHREN_SEKUNDEN: befehle.append(("planen", s))
gui.herunterfahren_abbrechen = lambda: befehle.append(("abbrechen",))
check("Häkchen vorhanden, beim Start aus und nicht in den Einstellungen", app.herunterfahren.get() is False
      and "HERUNTERFAHREN" not in " ".join(app.werte()))
def lauf_ende(herunter, gestoppt=False):
    meldungen.clear(); befehle.clear()
    app.lauf_info = {"ergebnis": "Ergebnis: Aktualisiert: 3", "gesichert": 3}
    app.lauf_modus, app.lauf_sicherung_an, app.aufgabe_art = "normal", True, "lauf"
    app.herunterfahren.set(herunter); app.lauf_herunterfahren = herunter
    app.lauf.stopp_gewuenscht = gestoppt
    app.start_zeit = time.time()
    app.lauf_beendet()
    for _ in range(20):
        app.root.update(); time.sleep(0.02)
lauf_ende(True)
check("Normal beendet: Herunterfahren mit 120 s Vorwarnung geplant", befehle == [("planen", 120)], befehle)
check("... keine Zusammenfassung, die auf OK wartet", not meldungen, meldungen)
check("... Countdown-Fenster mit 'Herunterfahren abbrechen'", app.herunterfahren_fenster.winfo_exists()
      and app.herunterfahren_knopf.cget("text") == "Herunterfahren abbrechen")
check("... Häkchen danach wieder aus (gilt nur für einen Lauf)", app.herunterfahren.get() is False)
app.herunterfahren_knopf.invoke()
for _ in range(10):
    app.root.update(); time.sleep(0.02)
check("Abbrechen: 'shutdown /a', dann die Zusammenfassung", befehle == [("planen", 120), ("abbrechen",)]
      and len(meldungen) == 1, (befehle, meldungen))
lauf_ende(True, gestoppt=True)
check("Selbst gestoppt: NICHT herunterfahren, Zusammenfassung", not befehle and len(meldungen) == 1, (befehle, meldungen))
lauf_ende(False)
check("Ohne Häkchen: nicht herunterfahren", not befehle and len(meldungen) == 1, (befehle, meldungen))
app.lauf.stopp_gewuenscht = False

print("9) Schritt 151: Optionen einklappen (statt Trenner, Schritt 58), Einklappen beim Lauf")
def warte_kurz(n=15):
    for _ in range(n):
        app.root.update(); time.sleep(0.02)
fenster.deiconify(); app.root.geometry("1200x900"); warte_kurz(30)
app.zeige_reiter("Fotos taggen"); warte_kurz()
check("Ausgabe unter den Statuswerten sichtbar (5 Zeilen, Nutzer 27.11.2026)", app.log.winfo_ismapped()
      and app.log.winfo_height() >= 70, app.log.winfo_height())
log_vorher = app.log.winfo_height()
app.einklapp_knopf.invoke(); warte_kurz()
check("'Optionen einklappen': Unterreiter weg, Ausgabe größer, Knopftext wechselt", not app.einstellungen_sichtbar()
      and app.log.winfo_height() > log_vorher + 50 and "Ausklappen" in app.einklapp_knopf.cget("text")
      and app.einklapp_knopf.art == "primaer",                 # eingeklappt hervorgehoben (Nutzer 27.11.2026)
      (app.log.winfo_height(), log_vorher, app.einklapp_knopf.cget("text")))
check("… Modus-Umschalter bleibt sichtbar", app.seg_knoepfe["normal"].winfo_ismapped())
app.einklapp_knopf.invoke(); warte_kurz()
check("'Optionen einblenden': Unterreiter wieder da, Ausgabe wieder klein", app.einstellungen_sichtbar()
      and abs(app.log.winfo_height() - log_vorher) <= 4 and "Einklappen" in app.einklapp_knopf.cget("text")
      and app.einklapp_knopf.art == "sekundaer",
      (app.log.winfo_height(), log_vorher))
app.automatisch_eingeklappt = True; app.einstellungen_umschalten(False)        # so wie in starten()
lauf_ende(False)
check("Laufende: automatisch eingeklappte Reiter kommen zurück", app.einstellungen_sichtbar()
      and not app.automatisch_eingeklappt)
app.einstellungen_umschalten(False); lauf_ende(False)
check("Selbst ausgeblendet (nicht vom Start): bleibt nach dem Lauf ausgeblendet", not app.einstellungen_sichtbar())
app.einstellungen_umschalten(True)

fenster.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_foto_backups.py
# ====================================================================================================
DATEIEN['test_v26_foto_backups.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Sicherungen verwalten": Sicherungen finden (voller Pfad, UNC, *_original), wiederherstellen (inkl.
# KI-Protokoll) und löschen - Logik und ECHTES Fenster. Der echte Papierkorb wird dabei NICHT benutzt.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, time, ntpath, tempfile, contextlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
import foto_backups as fb

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())

print("1) Original zur Sicherung (Umkehrung von sicherungs_ziel)")
S = r"C:\Users\Benutzer\Fotiqueta_Sicherung"
for o in (r"C:\Users\Benutzer\Bilder\2026\IMG_0001.jpg", r"D:\Fotos\a b\Bild (1).png", r"\\NAS\Fotos\2025\x.webp"):
    s = ft.sicherungs_ziel(o, S, pm=ntpath)
    if os.name == "nt":
        check(f"Hin und zurück: {o}", fb.original_zu(s, S) == o, (s, fb.original_zu(s, S)))
check("Alte Ablage (ohne Laufwerk) = unbekannt", os.name != "nt" or fb.original_zu(S + r"\2026\IMG.jpg", S) is None)

# --- Testumgebung: echte Dateien, Sicherungen wie von Fotiqueta angelegt ---
tmp = tempfile.mkdtemp()
bilder = os.path.join(tmp, "Bilder"); andere = os.path.join(tmp, "Andere")
sicherung = os.path.join(tmp, "Sicherung")
for o in (os.path.join(bilder, "2026"), andere):
    os.makedirs(o)
ft.SICHERUNG_ORDNER = sicherung; ft.BILD_ORDNER = bilder
def foto(pfad, inhalt):
    open(pfad, "wb").write(inhalt); t = time.time() - 86400 * 400; os.utime(pfad, (t, t))
a = os.path.join(bilder, "2026", "a.jpg"); b = os.path.join(bilder, "b.jpg"); c = os.path.join(andere, "c.jpg")
for p in (a, b, c):
    foto(p, b"ORIGINAL-" + os.path.basename(p).encode())
    ft.sichere_original(p)
    with open(p, "ab") as f:
        f.write(b"-GETAGGT")                     # Foto nach dem Taggen
weg = os.path.join(bilder, "weg.jpg"); foto(weg, b"ORIGINAL-weg"); ft.sichere_original(weg); os.remove(weg)
json.dump({os.path.normcase(os.path.join("2026", "a.jpg")): {"subject": ["Hund"]},
           "b.jpg": {"subject": ["Katze"]}, "anderes.jpg": {"subject": ["X"]}},
          open(os.path.join(bilder, fb.KI_PROTOKOLL), "w", encoding="utf-8"))

print("2) Auflisten")
alle = fb.liste(sicherung, bilder, nur_bilderordner=False)
nur = fb.liste(sicherung, bilder, nur_bilderordner=True)
check("Alle 4 Sicherungen gefunden", len(alle) == 4, [e["original"] for e in alle])
check("Filter Bilderordner: 3 (ohne Andere\\c.jpg)", len(nur) == 3 and all(fb.liegt_unter(e["original"], bilder) for e in nur))
status = {os.path.basename(e["original"]): e["status"] for e in alle}
check("Status: vorhanden / fehlt", status.get("a.jpg") == fb.STATUS_DA and status.get("weg.jpg") == fb.STATUS_FEHLT, status)
check("Größe und Datum gelesen", all(e["groesse"] > 0 and e["zeit"] for e in alle))
open(ft.sicherungs_ziel(b) + fb.TMP_ENDUNG, "wb").write(b"x")
check("Halbe Kopien (.fotiqueta_tmp) werden nicht gelistet", len(fb.liste(sicherung, bilder, False)) == 4)
os.remove(ft.sicherungs_ziel(b) + fb.TMP_ENDUNG)
check("Fehlender Sicherungsordner: leere Liste", fb.liste(os.path.join(tmp, "gibtsnicht"), bilder) == [])
check("Größentext", fb.groesse_text(1536) == "1,5 KB" and fb.groesse_text(500) == "500 Bytes")

print("3) Wiederherstellen")
mtime_vorher = os.path.getmtime(ft.sicherungs_ziel(a))
with stumm() as aus:
    r = fb.wiederherstellen([e for e in nur if os.path.basename(e["original"]) in ("a.jpg", "b.jpg")])
check("Zwei wiederhergestellt, kein Fehler", r == (2, 0), r)
check("Inhalt wieder Original", open(a, "rb").read() == b"ORIGINAL-a.jpg" and open(b, "rb").read() == b"ORIGINAL-b.jpg")
check("Dateidatum des Originals zurück", abs(os.path.getmtime(a) - mtime_vorher) < 2)
check("Sicherung bleibt erhalten", os.path.isfile(ft.sicherungs_ziel(a)))
prot = json.load(open(os.path.join(bilder, fb.KI_PROTOKOLL), encoding="utf-8"))
check("KI-Protokoll: Einträge der Fotos entfernt, andere bleiben", list(prot) == ["anderes.jpg"], prot)
check("Zusammenfassung in der Ausgabe", "Wiederhergestellt: 2 | Fehler: 0" in aus.getvalue(), aus.getvalue()[-200:])
check("c.jpg (nicht markiert) unverändert", open(c, "rb").read().endswith(b"-GETAGGT"))

print("4) Löschen (endgültig - ohne echten Papierkorb)")
ziel_c = ft.sicherungs_ziel(c)
with stumm() as aus:
    r = fb.loeschen([e for e in alle if e["original"] == c], sicherung, endgueltig=True)
check("Eine Sicherung gelöscht", r == (1, 0, False) and not os.path.exists(ziel_c), r)
check("Leere Ordner im Sicherungsordner entfernt", not os.path.exists(os.path.dirname(ziel_c)))
check("Sicherungsordner selbst bleibt", os.path.isdir(sicherung))
check("Foto selbst bleibt", os.path.isfile(c))
fb_alt = fb.in_papierkorb
fb.in_papierkorb = lambda pfade: False
with stumm():
    r = fb.loeschen([e for e in alle if os.path.basename(e["original"]) == "weg.jpg"], sicherung)
check("Papierkorb nicht möglich: nichts gelöscht, Rückfrage nötig", r[2] is True and r[0] == 0
      and os.path.isfile([e for e in alle if os.path.basename(e["original"]) == "weg.jpg"][0]["sicherung"]), r)
fb.in_papierkorb = fb_alt

print("5) *_original neben den Bildern (kein Sicherungsordner)")
o2 = os.path.join(tmp, "Ohne"); os.makedirs(o2)
foto(os.path.join(o2, "x.jpg"), b"NEU"); foto(os.path.join(o2, "x.jpg_original"), b"ALT")
l2 = fb.liste("", o2)
check("*_original gefunden und zugeordnet", len(l2) == 1 and l2[0]["original"] == os.path.join(o2, "x.jpg"), l2)
with stumm():
    fb.wiederherstellen(l2)
check("*_original wiederhergestellt", open(os.path.join(o2, "x.jpg"), "rb").read() == b"ALT")

print("6) Reiter im echten Fenster")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"   (übersprungen: kein Fenster möglich - {e})")
    root = None
if root is not None:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.fb = fb
    gui.lade_modelle = lambda url: []
    antworten = []
    gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
    gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
    pf = os.path.join(tmp, "gui.json")
    json.dump({"BILD_ORDNER": bilder, "SICHERUNG_ORDNER": sicherung}, open(pf, "w", encoding="utf-8"))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.vars["BILD_ORDNER"].set(bilder); app.vars["SICHERUNG_ORDNER"].set(sicherung)
    app._abschluss_still = True          # Schritt 224: Abschlussfenster nicht zeigen, Inhalt steht in letzter_abschluss

    def warte(sek=20):
        ende = time.time() + sek
        while time.time() < ende:
            fenster.update()
            if not app.lauf.laeuft() and app.lauf.q.empty() and not getattr(app, "nach_ende", None):
                for _ in range(5):
                    fenster.update(); time.sleep(0.05)
                if not app.lauf.laeuft():
                    return
            time.sleep(0.05)

    check("Reiter nach Arbeitsablauf, 'Sicherungen' vor 'Ordner bereinigen' (ganz rechts; Schritt 51, "
          "'Gesichter' seit Schritt 71, ab Schritt 90 neben 'Fotos taggen'; 'Haustiere' seit Schritt 188)",
          gui.REITER == ["Fotos taggen", "Gesichter", "Haustiere", "Metadaten schreiben", "Schlagwörter",
                         "KI-Einstellungen", "Sicherungen", "Ordner bereinigen"], gui.REITER)
    import tkinter.font as _tf
    _reiter_schrift = _tf.Font(family=gui.REITER_SCHRIFT[0], size=gui.REITER_SCHRIFT[1])
    check("Ausgabe bricht lange Zeilen um, Folgezeilen eingerückt (Schritt 32)",
          app.log.cget("wrap") == "word" and int(app.log.tag_cget("umbruch", "lmargin2") or 0) > 0)
    app.schreibe("[1/1] [Fertig] x.jpg -> " + "lang " * 80)
    check("Neue Ausgabezeilen tragen die Einrückung", "umbruch" in app.log.tag_names("end-2l"), app.log.tag_names("end-2l"))
    check("Mindestbreite gemessen (Reiter und Kopfzeile passen)", app.mindestbreite() >= 900
          and app.mindestbreite() >= app.kopf_rahmen.winfo_reqwidth(), app.mindestbreite())
    _leiste = sum(_reiter_schrift.measure(n) + 32 for n in gui.REITER)    # Text + Innenabstand 2 x 14 + Rand
    check("Reiterleiste passt in die Mindestbreite des Fensters (Schritt 32)",
          _leiste + 20 <= app.mindestbreite(), (_leiste, app.mindestbreite()))
    check("Startansicht: Läufe", app.backup_ansicht.get() == gui.ANSICHT_LAEUFE)

    print("6b) Kopfbereich: ohne Überschrift, Links zu Anleitung, Release Notes und Update-Prüfung")
    def alle_texte(w):
        t = []
        try: t.append(str(w.cget("text")))
        except Exception: pass
        for k in w.winfo_children(): t += alle_texte(k)
        return t
    check("Keine Überschrift 'Was soll bearbeitet werden?'", not any("Was soll bearbeitet" in t for t in alle_texte(fenster)))
    check("Drei Links im Kopf", list(app.doku_links) == ["Nach Updates suchen", "Release Notes", "Anleitung"]
          or set(app.doku_links) == {"Anleitung", "Release Notes", "Nach Updates suchen"}, list(app.doku_links))
    geoeffnet = []
    alt_oeffne, alt_adresse, alt_ordner = gui.oeffne, gui.oeffne_adresse, gui.programm_ordner
    gui.oeffne = lambda p: geoeffnet.append(("datei", p))
    gui.oeffne_adresse = lambda a: geoeffnet.append(("web", a))
    prog = os.path.join(tmp, "Programm", "dist"); os.makedirs(prog)
    gui.programm_ordner = lambda: prog
    neben = os.path.join(prog, f"Anleitung_Fotiqueta_V{ft.VERSION}.pdf"); open(neben, "wb").write(b"%PDF")
    oben = os.path.join(tmp, "Programm", f"Release_Notes_Fotiqueta_V{ft.VERSION}.pdf"); open(oben, "wb").write(b"%PDF")
    check("Anleitung neben der EXE gefunden", gui.finde_dokument("Anleitung_Fotiqueta") == neben)
    check("Release Notes eine Ebene über der EXE (dist) gefunden", gui.finde_dokument("Release_Notes_Fotiqueta") == oben)
    # Schritt 77: Hinweise der Doku-Links nennen kein Dateiformat
    for _t in ("Anleitung", "Release Notes"):
        _h = app.doku_links[_t].hinweis.text
        check(f"Hinweis '{_t}' ohne Dateiformat", _h.startswith(f"{_t} öffnen") and "PDF" not in _h
              and "TXT" not in _h.upper().replace("TEXT", ""), _h)
    # Schritt 73: Release-Notes als Textdatei haben Vorrang vor einem alten PDF
    txt = os.path.join(prog, f"Release_Notes_Fotiqueta_V{ft.VERSION}.txt"); open(txt, "w").write("Release-Notes")
    check("Release Notes als TXT bevorzugt", gui.finde_dokument("Release_Notes_Fotiqueta") == txt)
    check("Anleitung bleibt PDF (TXT dort nicht gesucht)", not gui.finde_dokument("Anleitung_Fotiqueta").endswith(".txt"))
    check("GitHub-Ersatz der Release-Notes ist die TXT", gui.dokument_adresse("Release_Notes_Fotiqueta").endswith(".txt"))
    os.remove(txt)
    # Schritt 74: Programmsymbol
    gui.programm_ordner = alt_ordner
    sp = gui.symbol_pfad()
    check("Programmsymbol Fotiqueta.ico gefunden", sp is not None and sp.endswith("Fotiqueta.ico"), sp)
    if sp:
        from PIL import Image as _Bild
        with _Bild.open(sp) as _ico:
            _groessen = set(_ico.info.get("sizes", []))
        check("Symbol enthält 16 und 256 px", {(16, 16), (32, 32), (256, 256)} <= _groessen, _groessen)
    check("Hauptfenster hat das Symbol", os.name != "nt" or app.symbol == sp, app.symbol)
    gui.programm_ordner = lambda: prog
    check("Ohne Symboldatei: kein Absturz, Standardsymbol", gui.symbol_pfad() is None and gui.setze_symbol(root) is None)

    # Schritt 75: Desktop-Verknüpfung (Desktop und EXE nur im Testordner)
    if os.name == "nt":
        V = gui.ft_verknuepfung
        alt_desktop, alt_exe, alt_frage, alt_info = V.desktop_ordner, gui.programm_exe, gui.messagebox.askyesno, gui.messagebox.showinfo
        desk = os.path.join(tmp, "Desktop"); os.makedirs(desk)
        exe = os.path.join(tmp, "Neu", "Fotiqueta.exe"); os.makedirs(os.path.dirname(exe)); open(exe, "wb").close()
        alt_ort = os.path.join(tmp, "Alt", "Fotiqueta.exe"); os.makedirs(os.path.dirname(alt_ort)); open(alt_ort, "wb").close()
        lnk = os.path.join(desk, V.NAME)
        fragen, antwort = [], [True]
        V.desktop_ordner = lambda: desk
        gui.messagebox.askyesno = lambda *a, **k: (fragen.append(a[1]), antwort[0])[1]
        gui.messagebox.showinfo = lambda *a, **k: None
        try:
            if os.path.exists(app.verknuepfung_merker()):
                os.remove(app.verknuepfung_merker())
            V.schreibe_merker(app.verknuepfung_merker(), bereinigen_gefragt=True)   # Hinweis aus Schritt 91 unten
            gui.programm_exe = lambda: None
            app.verknuepfung_beim_start()
            check("Start aus Python: keine Rückfrage, keine Verknüpfung", not fragen and not os.path.exists(lnk))
            gui.programm_exe = lambda: exe
            app.verknuepfung_beim_start()
            check("Erster Start der EXE: eine Rückfrage, Ja legt die Verknüpfung an",
                  len(fragen) == 1 and V.gleicher_pfad(V.ziel_von(lnk), exe), (fragen, V.ziel_von(lnk)))
            app.verknuepfung_beim_start()
            check("Verknüpfung passt: keine weitere Rückfrage", len(fragen) == 1, fragen)
            os.remove(lnk)
            app.verknuepfung_beim_start()
            check("Selbst gelöscht: nicht erneut fragen", len(fragen) == 1 and not os.path.exists(lnk), fragen)
            V.lege_an(alt_ort, lnk)
            app.verknuepfung_beim_start()
            check("Zeigt auf alten Ort: Umstellen angeboten und umgestellt",
                  len(fragen) == 2 and "umgestellt" in fragen[-1] and V.gleicher_pfad(V.ziel_von(lnk), exe), fragen)
            V.lege_an(alt_ort, lnk); antwort[0] = False
            gui.programm_exe = lambda: os.path.join(tmp, "Neu2", "Fotiqueta.exe")
            app.verknuepfung_beim_start(); app.verknuepfung_beim_start()
            check("Umstellen abgelehnt: für diese EXE nur einmal gefragt",
                  len(fragen) == 3 and V.gleicher_pfad(V.ziel_von(lnk), alt_ort), fragen)
            gui.programm_exe = lambda: exe
            check("Menüpunkt legt die Verknüpfung an", app.verknuepfung_anlegen() == lnk
                  and V.gleicher_pfad(V.ziel_von(lnk), exe))
            gui.programm_exe = lambda: None
            check("Menüpunkt beim Start aus Python: nur Hinweis", app.verknuepfung_anlegen() is None)
            check("Desktop des Benutzers wird gefunden", alt_desktop() and os.path.isdir(alt_desktop()), alt_desktop())
            # Schritt 91: einmaliger Hinweis „Dateinamen vorher bereinigen?“ nach der Installation
            V.schreibe_merker(app.verknuepfung_merker(), bereinigen_gefragt=False)
            fragen.clear(); antwort[0] = True
            check("Start aus Python: kein Bereinigen-Hinweis", app.bereinigen_hinweis() is False and not fragen)
            gui.programm_exe = lambda: exe
            check("Erster Start der EXE: Hinweis, Ja wechselt zum Reiter „Ordner bereinigen“",
                  app.bereinigen_hinweis() is True and len(fragen) == 1 and "Dateinamen" in fragen[0]
                  and app._reiter_name() == "Ordner bereinigen", (fragen, app._reiter_name()))
            check("Danach nie wieder gefragt", app.bereinigen_hinweis() is False and len(fragen) == 1)
            # Schritt 94: nach der Installation kommt der Bereinigen-Tipp ALS ERSTES, dann die Verknüpfungsfrage
            os.remove(app.verknuepfung_merker())
            if os.path.exists(lnk):
                os.remove(lnk)
            fragen.clear(); antwort[0] = False
            app.verknuepfung_beim_start()
            check("Erster Start: zuerst Bereinigen-Tipp, danach Verknüpfungsfrage",
                  len(fragen) == 2 and "Dateinamen" in fragen[0] and "Verknüpfung" in fragen[1], fragen)
            app.zeige_reiter("Fotos taggen")
        finally:
            V.desktop_ordner, gui.programm_exe = alt_desktop, alt_exe
            gui.messagebox.askyesno, gui.messagebox.showinfo = alt_frage, alt_info
    app.doku_links["Anleitung"].aktion(None)
    check("Klick auf 'Anleitung' öffnet das PDF", geoeffnet[-1:] == [("datei", neben)], geoeffnet)
    os.remove(neben); geoeffnet.clear()
    gui.oeffne_dokument("Anleitung_Fotiqueta")
    check("PDF fehlt: Fassung auf GitHub im Browser", geoeffnet and geoeffnet[-1][0] == "web"
          and geoeffnet[-1][1].startswith(ft.PROJEKT_URL) and geoeffnet[-1][1].endswith(".md"), geoeffnet)
    check("Versionen vergleichen", gui.versions_tupel("v26.11.20") == (26, 11, 20) and gui.versions_tupel("x") is None)
    check("Neuere Version erkannt", gui.update_meldung("26.11.20", "v26.12.3")[0] is True)
    check("Gleiche Version = aktuell", gui.update_meldung("26.11.20", "v26.11.20") == (False, "Die installierte Version V26.11.20 ist aktuell."))
    check("Ältere Version online = aktuell", gui.update_meldung("26.12.01", "v26.11.20")[0] is False)
    alt_online = gui.neueste_version_online
    gui.neueste_version_online = lambda timeout=10: ("v99.1.1", ft.PROJEKT_URL + "/releases/tag/v99.1.1")
    antworten.clear(); geoeffnet.clear()
    app.nach_updates_suchen()
    ende = time.time() + 5
    while not antworten and time.time() < ende:
        fenster.update(); time.sleep(0.05)
    check("Update vorhanden: Rückfrage und Release-Seite geöffnet", any("neuere Version" in x for x in antworten)
          and geoeffnet == [("web", ft.PROJEKT_URL + "/releases/tag/v99.1.1")], (antworten, geoeffnet))
    def offline(timeout=10): raise OSError("keine Verbindung")
    gui.neueste_version_online = offline
    antworten.clear(); geoeffnet.clear()
    app.nach_updates_suchen()
    ende = time.time() + 5
    while not antworten and time.time() < ende:
        fenster.update(); time.sleep(0.05)
    check("Keine Verbindung: Hinweis, Release-Seite auf Wunsch", any("nicht erreichbar" in x for x in antworten)
          and geoeffnet == [("web", ft.PROJEKT_URL + "/releases")], (antworten, geoeffnet))
    gui.neueste_version_online, gui.oeffne, gui.oeffne_adresse, gui.programm_ordner = alt_online, alt_oeffne, alt_adresse, alt_ordner
    schrift = gui.tkfont.nametofont("TkDefaultFont")
    check("Spalte 'Lauf vom' breit genug für Datum und Uhrzeit (auch bei Windows-Skalierung)",
          int(app.lauf_baum.column("lauf", "width")) >= schrift.measure("20.11.2026 19:55") + 10,
          (app.lauf_baum.column("lauf", "width"), schrift.measure("20.11.2026 19:55")))
    check("Spalte 'Größe' breit genug für '552,9 MB'",
          int(app.lauf_baum.column("groesse", "width")) >= schrift.measure("552,9 MB") + 10)
    check("Spalte 'Status' (Läufe) breit genug für 'zurückgenommen am …' (Schritt 34)",
          int(app.lauf_baum.column("status", "width")) >= schrift.measure("zurückgenommen am 21.11.2026 06:20") + 10
          and int(app.lauf_baum.column("status", "width")) >= schrift.measure(gui.LAUF_STATUS_UNVOLLSTAENDIG) + 10)
    check("Spalte 'Status' (Einzelne Fotos) breit genug für alle Status",
          all(int(app.backup_baum.column("status", "width")) >= schrift.measure(s) + 10
              for s in (fb.STATUS_DA, fb.STATUS_FEHLT, fb.STATUS_UNBEKANNT)))
    check("Spalte 'Gesichert in' breit genug für 'Lauf vom …'",
          int(app.backup_baum.column("lauf", "width")) >= schrift.measure("Lauf vom 20.11.2026 19:55") + 10)
    check("Standard: 'Nur Fotos aus dem gewählten Bilderordner' ist aus", app.backup_nur_ordner.get() is False)
    app.backup_nur_ordner.set(True)
    app.backup_ansicht.set(gui.ANSICHT_FOTOS); app.backup_ansicht_wechseln(aktualisieren=False)
    e = app.backups_aktualisieren()
    check("Liste im Fenster: 3 Sicherungen (Bilderordner)", len(app.backup_baum.get_children()) == 3,
          len(app.backup_baum.get_children()))
    check("Info-Zeile mit Anzahl", "3 Sicherungen" in app.backup_info.cget("text"), app.backup_info.cget("text"))
    app.backup_nur_ordner.set(False); app.backups_aktualisieren()
    check("Filter aus: auch andere Ordner (3 = a, b, weg)", len(app.backup_baum.get_children()) == 3)
    app.backup_nur_ordner.set(True); app.backups_aktualisieren()

    with open(a, "ab") as f:
        f.write(b"-WIEDER-GETAGGT")
    iid_a = [i for i, x in app.backup_eintraege.items() if x["original"] == a][0]
    iid_weg = [i for i, x in app.backup_eintraege.items() if os.path.basename(x["original"]) == "weg.jpg"][0]
    app.backup_baum.selection_set([iid_a, iid_weg])
    antworten.clear(); app.backups_wiederherstellen(); warte()
    check("Rückfrage nennt Anzahl und übersprungene", any("1 Foto aus der Sicherung" in x and "übersprungen" in x for x in antworten),
          antworten)
    check("Foto wiederhergestellt", open(a, "rb").read() == b"ORIGINAL-a.jpg")
    check("Ergebnis farbig: 'Wiederherstellen ohne Fehler abgeschlossen.'",
          "Wiederherstellen ohne Fehler abgeschlossen." in app.log.get("1.0", "end"))

    fb_alt = fb.in_papierkorb
    fb.in_papierkorb = lambda pfade: False           # Papierkorb "geht nicht" -> Rückfrage endgültig
    app.backups_aktualisieren()
    app.backups_alle_markieren()
    antworten.clear(); app.backups_loeschen(); warte(); warte()
    fb.in_papierkorb = fb_alt
    check("Rückfrage Papierkorb + endgültig", any("Papierkorb" in x for x in antworten)
          and any("ENDGÜLTIG" in x for x in antworten), antworten)
    check("Alle Sicherungen des Bilderordners gelöscht", fb.liste(sicherung, bilder, True) == [])
    check("Liste danach leer", len(app.backup_baum.get_children()) == 0)
    check("Fotos selbst unverändert da", os.path.isfile(a) and os.path.isfile(b))

    app.lauf.thread = types.SimpleNamespace(is_alive=lambda: True)
    antworten.clear(); app.backups_loeschen()
    check("Sperre während eines Vorgangs", any("läuft gerade" in x for x in antworten), antworten)
    app.lauf.thread = None

    print("7) Läufe: zwei Läufe ändern dieselben Fotos - rückgängig in richtiger Reihenfolge")
    lb = os.path.join(tmp, "LaufBilder"); ls = os.path.join(tmp, "LaufSicherung"); os.makedirs(lb)
    p1, p2 = os.path.join(lb, "eins.jpg"), os.path.join(lb, "zwei.jpg")
    foto(p1, b"ORIG-1"); foto(p2, b"ORIG-2")
    prot = os.path.join(lb, fb.KI_PROTOKOLL)
    json.dump({"zwei.jpg": {"subject": ["Alt"], "status": "done"}}, open(prot, "w", encoding="utf-8"))
    ft.BILD_ORDNER = lb; ft.SICHERUNG_ORDNER = ls; ft.SICHERUNG_ERSTELLEN = True
    ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = False

    def simulierter_lauf(dateien, neu_tag):
        ft.starte_lauf_sicherung("test-modell")
        daten = json.load(open(prot, encoding="utf-8"))
        for p in dateien:
            k = os.path.basename(p)
            ft.sichere_fuer_lauf(p, daten.get(k), prot, k)
            with open(p, "ab") as f:
                f.write(b"+" + neu_tag.encode())
            daten[k] = {"subject": [neu_tag], "status": "done"}
        json.dump(daten, open(prot, "w", encoding="utf-8"))
        lid = ft.LAUF["id"]
        ft.beende_lauf_sicherung()
        time.sleep(1.1)
        return lid

    lauf_a = simulierter_lauf([p1, p2], "A")
    lauf_b = simulierter_lauf([p2], "B")
    app.vars["BILD_ORDNER"].set(lb); app.vars["SICHERUNG_ORDNER"].set(ls)
    app.backup_ansicht.set(gui.ANSICHT_LAEUFE); app.backup_ansicht_wechseln()
    zeilen = [app.lauf_baum.item(i, "values") for i in app.lauf_baum.get_children()]
    check("Zwei Läufe gelistet, neuester oben", len(zeilen) == 2 and zeilen[0][3] == "1" and zeilen[1][3] == "2", zeilen)
    check("Spalte 'Art' nennt die Herkunft (Schritt 161)", all(z[1] == ft.ART_TAGGEN for z in zeilen), zeilen)
    check("Herkunft steht im Kopf des Laufs", all(l["kopf"].get("art") == ft.ART_TAGGEN for l in app.lauf_eintraege.values()))
    check("Alte Läufe ohne 'art': aus dem Modell abgeleitet",
          fb.lauf_art({"modell": "Gesichter"}) == ft.ART_GESICHTER
          and fb.lauf_art({"modell": "Tag-Editor"}) == ft.ART_TAGEDITOR
          and fb.lauf_art({"modell": "qwen3-vl-8b"}) == ft.ART_TAGGEN and fb.lauf_art({}) == ft.ART_TAGGEN
          and fb.lauf_art({"art": ft.ART_NEU_TAGGEN, "modell": "x"}) == ft.ART_NEU_TAGGEN)
    iid_a = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_a][0]
    iid_b = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_b][0]
    knopf = app.markier_knoepfe[str(app.lauf_baum)]
    check("Knopf 'Alle markieren' auch bei den Läufen (Schritt 35)", knopf.cget("text") == gui.MARKIEREN_TEXT)
    app.alle_markieren_umschalten(app.lauf_baum)
    check("Erster Druck: alle Läufe markiert, Knopf heißt 'Auswahl aufheben'",
          set(app.lauf_baum.selection()) == set(app.lauf_baum.get_children()) and knopf.cget("text") == gui.AUFHEBEN_TEXT)
    app.alle_markieren_umschalten(app.lauf_baum)
    check("Zweiter Druck: Auswahl aufgehoben, Knopf wieder 'Alle markieren'",
          not app.lauf_baum.selection() and knopf.cget("text") == gui.MARKIEREN_TEXT)
    app.lauf_baum.selection_set([iid_a]); fenster.update()
    app.alle_markieren_umschalten(app.lauf_baum)
    check("Nur teilweise markiert: Druck markiert alle", set(app.lauf_baum.selection()) == set(app.lauf_baum.get_children()))
    # Einzelne abwählen per Klick (Schritt 36): Klick auf eine Zeile schaltet nur diese um
    app.zeige_reiter("Sicherungen")     # Schritt 78: Seite liegt in einer RollSeite
    fenster.deiconify(); fenster.update(); time.sleep(0.2); fenster.update()
    erste = app.lauf_baum.get_children()[0]
    bbox = app.lauf_baum.bbox(erste)
    app.lauf_baum.selection_set(app.lauf_baum.get_children()); fenster.update()   # Reiterwechsel lädt die Liste neu
    if bbox:
        ereignis = types.SimpleNamespace(x=bbox[0] + 5, y=bbox[1] + bbox[3] // 2, state=0)
        r = app.lauf_baum.klick(ereignis)
        check("Klick bei 'alle markiert' wählt nur diese Zeile ab", r == "break" and erste not in app.lauf_baum.selection()
              and len(app.lauf_baum.selection()) == len(app.lauf_baum.get_children()) - 1,
              (r, erste, app.lauf_baum.selection()))
        check("Knopf nach Abwählen wieder 'Alle markieren'", knopf.cget("text") == gui.MARKIEREN_TEXT or
              (fenster.update() or knopf.cget("text") == gui.MARKIEREN_TEXT))
        app.lauf_baum.klick(ereignis)
        check("Zweiter Klick markiert sie wieder", erste in app.lauf_baum.selection())
        check("Strg-Klick bleibt Standard (Handler greift nicht ein)",
              app.lauf_baum.klick(types.SimpleNamespace(x=ereignis.x, y=ereignis.y, state=4)) is None)
    else:
        check("Zeile sichtbar für Klicktest", False, "keine bbox")
    fenster.withdraw()
    app.backups_aktualisieren()
    check("Nach 'Liste aktualisieren': Knopf wieder 'Alle markieren'", knopf.cget("text") == gui.MARKIEREN_TEXT)
    iid_a = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_a][0]
    iid_b = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_b][0]
    app.lauf_baum.selection_set([iid_a])
    antworten.clear(); app.laeufe_rueckgaengig(); warte()
    check("Älterer Lauf allein: Hinweis auf neueren Lauf, nichts geändert",
          any("Neuere Läufe" in x for x in antworten) and open(p2, "rb").read() == b"ORIG-2+A+B", antworten)
    app.lauf_baum.selection_set([iid_a, iid_b])
    antworten.clear(); app.laeufe_rueckgaengig(); warte()
    check("Rückfrage nennt beide Läufe und Fotoanzahl", any("2 Läufe rückgängig" in x and "2 Fotos (3 Sicherungen)" in x
                                                              for x in antworten), antworten)
    check("Ohne Überschneidung nur die Fotoanzahl", gui.fotos_text_fuer_laeufe(
        [{"anzahl": 1, "bilder": [{"original": p1}]}, {"anzahl": 1, "bilder": [{"original": p2}]}]) == "2 Fotos")
    check("Fotos wieder im Ursprungszustand", open(p1, "rb").read() == b"ORIG-1" and open(p2, "rb").read() == b"ORIG-2")
    # Schritt 224 (Nutzer 30.11.2026: „es fehlt mir ein Fenster nach ENDE der Wiederherstellung“)
    _k, _ab = getattr(app, "letzter_abschluss", ("", []))
    check("Abschlussfenster nach „rückgängig machen“: Kopf, Fotos, Läufe, digiKam-Tipp",
          _k == "Läufe rückgängig gemacht" and ("ergebnis", "Zurückgesetzt: 3 Fotos") in _ab       # 3 Sicherungen in 2 Läufen
          and ("modus", "Läufe zurückgenommen: 2 von 2") in _ab and any(a == "sicherung" for a, _ in _ab), (_k, _ab))
    app.sicherungen_abschluss("rueckgaengig", 0, 34, laeufe=(0, 4))
    _k, _ab = app.letzter_abschluss
    check("Abschlussfenster mit Problemen: Kopf, Hinweis aufs Protokoll, Läufe bleiben, kein digiKam-Tipp",
          _k == "Rückgängig machen mit Problemen" and any(a == "ansehen" and "34 Fotos konnten nicht" in t for a, t in _ab)
          and any("rückgängig möglich" in t for _, t in _ab) and not any(a == "sicherung" for a, _ in _ab), (_k, _ab))
    app.sicherungen_abschluss("loeschen", 1, 0, was="geloescht_laeufe")
    check("Abschlussfenster nach dem Löschen: Einzahl, Papierkorb", app.letzter_abschluss[0] == "Löschen abgeschlossen"
          and ("ergebnis", "Gelöscht: 1 Lauf (in den Papierkorb)") in app.letzter_abschluss[1], app.letzter_abschluss)
    daten = json.load(open(prot, encoding="utf-8"))
    check("KI-Protokoll wie vor Lauf A (eins.jpg ohne Eintrag, zwei.jpg 'Alt')",
          "eins.jpg" not in daten and daten.get("zwei.jpg", {}).get("subject") == ["Alt"], daten)
    check("Ergebnis: 'Wiederherstellen ohne Fehler abgeschlossen.'",
          "Wiederherstellen ohne Fehler abgeschlossen." in app.log.get("1.0", "end"))
    zeilen = [app.lauf_baum.item(i, "values") for i in app.lauf_baum.get_children()]
    check("Beide Läufe als zurückgenommen angezeigt", all("zurückgenommen" in z[5] for z in zeilen), zeilen)

    print("7b) Einzelne Fotos: mehrere Sicherungen je Foto markiert -> älteste oder neueste wählen (Schritt 38)")
    S = lambda lauf, orig: {"lauf": lauf, "original": orig}
    liste_ = [S("2026-11-21_06-15-00", "a"), S("2026-11-21_06-08-00", "a"), S("2026-11-21_06-27-00", "a"),
              S("2026-11-21_06-15-00", "b"), S(fb.ALTE_SICHERUNG, "c"), S("2026-11-21_06-08-00", "c")]
    check("Mehrfach gesicherte Fotos gezählt", gui.mehrfach_gesicherte_fotos(liste_) == 2)
    alt_ = gui.eine_sicherung_je_foto(liste_, aelteste=True)
    neu_ = gui.eine_sicherung_je_foto(liste_, aelteste=False)
    check("Älteste je Foto (Einmal-Sicherung gilt als älteste)",
          sorted((e["original"], e["lauf"]) for e in alt_) ==
          [("a", "2026-11-21_06-08-00"), ("b", "2026-11-21_06-15-00"), ("c", fb.ALTE_SICHERUNG)], alt_)
    check("Neueste je Foto", sorted((e["original"], e["lauf"]) for e in neu_) ==
          [("a", "2026-11-21_06-27-00"), ("b", "2026-11-21_06-15-00"), ("c", "2026-11-21_06-08-00")], neu_)
    open(p2, "wb").write(b"SPAETER-GEAENDERT")
    app.backup_ansicht.set(gui.ANSICHT_FOTOS); app.backup_ansicht_wechseln()
    alt_frage = gui.waehle_knopf
    gefragt = []
    for wahl, erwartet in (("neu", b"ORIG-2+A"), ("alt", b"ORIG-2")):
        gui.waehle_knopf = lambda eltern, text, optionen, w=wahl: (gefragt.append((text, optionen)), w)[1]
        app.backups_aktualisieren(); app.backups_alle_markieren()
        gefragt.clear(); app.backups_wiederherstellen(); warte()
        check(f"Rückfrage nennt die Fotos mit mehreren Sicherungen ({wahl})",
              any("Für 1 Foto sind mehrere Sicherungen markiert" in t for t, o in gefragt), gefragt)
        check(f"{'Älteste' if wahl == 'alt' else 'Neueste'} Sicherung zurückgeholt", open(p2, "rb").read() == erwartet,
              open(p2, "rb").read())
    check("Knöpfe klar beschriftet statt Ja/Nein (Schritt 40)",
          gefragt and [b for b, w in gefragt[-1][1]] == ["Älteste Sicherung", "Neueste Sicherung", "Abbrechen"], gefragt)
    gui.waehle_knopf = lambda eltern, text, optionen: None
    open(p2, "wb").write(b"BLEIBT")
    app.backups_aktualisieren(); app.backups_alle_markieren(); app.backups_wiederherstellen(); warte()
    check("Abbrechen: nichts wiederhergestellt", open(p2, "rb").read() == b"BLEIBT")
    gui.waehle_knopf = alt_frage
    # Echter Dialog: Knopf drücken liefert dessen Wert, Esc/Schließen den Abbruch-Wert
    def notbremse():                              # falls etwas schiefgeht: Dialog nach 5 s schließen statt hängen
        try: gui.LETZTER_DIALOG[0].destroy()
        except Exception: pass
    fenster.after(300, lambda: gui.LETZTER_DIALOG[1][1].invoke())
    nb = fenster.after(5000, notbremse)
    check("Dialog: Knopf 'Neueste Sicherung' liefert 'neu'",
          gui.waehle_knopf(fenster, "Test", [("Älteste Sicherung", "alt"), ("Neueste Sicherung", "neu"),
                                              ("Abbrechen", None)]) == "neu")
    fenster.after_cancel(nb)
    fenster.after(300, lambda: gui.LETZTER_DIALOG[1][-1].invoke())       # Knopf "Abbrechen"
    nb = fenster.after(5000, notbremse)
    check("Dialog: Esc/Schließen = Abbrechen", gui.waehle_knopf(fenster, "Test", [("A", "a"), ("Abbrechen", None)]) is None)
    fenster.after_cancel(nb)
    open(p2, "wb").write(b"ORIG-2")
    app.backup_ansicht.set(gui.ANSICHT_LAEUFE); app.backup_ansicht_wechseln()

    print("8) Läufe löschen (ohne echten Papierkorb)")
    fb_alt = fb.in_papierkorb
    fb.in_papierkorb = lambda pfade: False
    app.lauf_baum.selection_set(app.lauf_baum.get_children())
    antworten.clear(); app.laeufe_loeschen(); warte(); warte()
    fb.in_papierkorb = fb_alt
    check("Rückfragen Löschen + endgültig", any("Sicherungen von 2 Läufen" in x for x in antworten)
          and any("ENDGÜLTIG" in x for x in antworten), antworten)
    check("Lauf-Ordner gelöscht, Liste leer", fb.alle_laeufe(ls) == [] and not app.lauf_baum.get_children())
    check("Fotos bleiben", os.path.isfile(p1) and os.path.isfile(p2))
    fenster.destroy(); root.destroy()

print("9) Schritt 131: Wiederherstellen wartet, wenn das Foto kurz gesperrt ist")
import tempfile as _tf
_d = _tf.mkdtemp()
_orig, _sich = os.path.join(_d, "foto.jpg"), os.path.join(_d, "sicherung.jpg")
open(_orig, "wb").write(b"NEU"); open(_sich, "wb").write(b"ALT-STAND")
_echt_replace, _pause = os.replace, fb.ERSETZEN_PAUSE
fb.ERSETZEN_PAUSE = 0
_versuche = []
def _gesperrt(n):
    def ersetze(a, b):
        _versuche.append(1)
        if len(_versuche) <= n:
            raise PermissionError(5, "Zugriff verweigert (Test)")
        return _echt_replace(a, b)
    return ersetze
try:
    os.replace = _gesperrt(2)
    fb._kopiere_zurueck(_sich, _orig)
    check("Zweimal gesperrt, dann frei: Foto zurückgeholt", open(_orig, "rb").read() == b"ALT-STAND"
          and len(_versuche) == 3, len(_versuche))
    open(_orig, "wb").write(b"NEU"); _versuche.clear()
    os.replace = _gesperrt(99)
    try:
        fb._kopiere_zurueck(_sich, _orig)
        _fehler = None
    except PermissionError as e:
        _fehler = e
    check("Dauerhaft gesperrt: Fehler nach allen Versuchen, Foto unverändert", _fehler is not None
          and len(_versuche) == fb.ERSETZEN_VERSUCHE and open(_orig, "rb").read() == b"NEU", len(_versuche))
    check("... keine Zwischendatei bleibt liegen", not os.path.exists(_orig + fb.TMP_ENDUNG))
finally:
    os.replace, fb.ERSETZEN_PAUSE = _echt_replace, _pause

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_problemfotos.py
# ====================================================================================================
DATEIEN['test_v26_problemfotos.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 69: Fenster "Problemfotos" - gemerkte Befunde (ft_problemfotos), Aufbau aus alten Berichten, Abhaken,
# "Neu taggen" nur für gewählte Fotos (NUR_DATEIEN), abgehakte Fotos nicht mehr in "Bitte ansehen", echtes Fenster.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, glob, random, tempfile, importlib.util, contextlib, time

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
NS = types.SimpleNamespace

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

random.seed(3)
def muster(w=1000, h=750):
    img = Image.new("RGB", (w, h), (235, 230, 220)); d = ImageDraw.Draw(img)
    for _ in range(700):
        x, y = random.randrange(w), random.randrange(h)
        d.rectangle((x, y, x + random.randrange(4, 30), y + random.randrange(4, 30)),
                    fill=tuple(random.randrange(256) for _ in range(3)))
    return img

def zeile(datei, status, ordner=".", hinweis="", **mehr):
    z = {k: "" for k in ft.SPALTEN}
    z.update({"Status": status, "Ordner": ordner, "Dateiname": datei, "Hinweis": hinweis}, **mehr)
    return z

def bericht(ordner, name, zeilen):
    with open(os.path.join(ordner, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ft.SPALTEN, delimiter=";"); w.writeheader(); w.writerows(zeilen)

K = ft.schluessel
print("1) Befunde einarbeiten: neuester Befund gewinnt, neutrale Status ändern nichts")
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)"),
                         zeile("b.jpg", "Fehler KI: Zeitüberschreitung", ordner="Feier"),
                         zeile("c.jpg", "Aktualisiert"),
                         zeile("d.jpg", "Übersprungen (zu dunkel)", hinweis="Helligkeit 3, Streuung 2, Schärfe 1")],
                     "2026-11-20 10:00:00")
check("Drei Problemfotos gemerkt, gutes Foto nicht", sorted(d["fotos"]) == sorted([K("a.jpg"), K(r"Feier\b.jpg"), K("d.jpg")]),
      sorted(d["fotos"]))
check("Schärfe aus dem Hinweis gelesen", d["fotos"][K("a.jpg")]["schaerfe"] == 90, d["fotos"][K("a.jpg")])
check("Gruppen", [ft.gruppe_von(d["fotos"][k]["grund"]) for k in (K("a.jpg"), K(r"Feier\b.jpg"), K("d.jpg"))]
      == ["unscharf", "fehler", "ohne_ki"])
check("Weitere Gruppen", (ft.gruppe_von("Übersprungen (zu wenige KI-Tags: 2, mindestens 3)"),
                          ft.gruppe_von("KI nennt fast nur Hauptkategorien")) == ("wenig", "haupt"))
ft.abhaken(d, [K("a.jpg"), K(r"Feier\b.jpg")])
check("Abhaken merkt den Grund", ft.ist_abgehakt(d, K("a.jpg"), "möglicherweise unscharf")
      and ft.abgehakte_schluessel(d) == {K("a.jpg"), K(r"Feier\b.jpg")})
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Übersprungen (schon mit diesem Modell getaggt)"),
                         zeile("d.jpg", "Leer (Analyse)"),
                         zeile("b.jpg", "Aktualisiert", ordner="Feier",
                               hinweis="KI nennt fast nur Hauptkategorien (auch nach Nachfrage)")],
                     "2026-11-21 10:00:00")
check("Neutrale Status (übersprungen, Analyse) ändern keinen Befund", d["fotos"][K("a.jpg")]["zeit"] == "2026-11-20 10:00:00"
      and K("d.jpg") in d["fotos"])
check("Neuer Grund ersetzt den alten", d["fotos"][K(r"Feier\b.jpg")]["grund"] == "KI nennt fast nur Hauptkategorien")
check("Anderer Grund: Häkchen gilt nicht mehr (wird wieder gemeldet)", ft.abgehakte_schluessel(d) == {K("a.jpg")})
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Aktualisiert")], "2026-11-22 10:00:00")
check("Erneut bearbeitet und in Ordnung: Eintrag und Häkchen weg", K("a.jpg") not in d["fotos"]
      and K("a.jpg") not in d["geprueft"])
ft.abhaken(d, [K("d.jpg")]); ft.abhaken(d, [K("d.jpg")], an=False)
check("Häkchen zurücknehmen", not ft.abgehakte_schluessel(d))
ft.entferne(d, [K("d.jpg")])
check("Entfernen (Papierkorb)", K("d.jpg") not in d["fotos"])

print("2) Erster Aufruf ohne Datei: aus den vorhandenen Auswertungs-Berichten aufbauen")
o = tempfile.mkdtemp(); os.makedirs(os.path.join(o, "Feier"))
for n in ("a.jpg", "c.jpg", os.path.join("Feier", "b.jpg")):
    muster(200, 150).save(os.path.join(o, n))
bericht(o, "Tagging_Auswertung_2026-11-01_10-00-00.csv",           # alter Name ohne "_"
        [zeile("a.jpg", "Fehler KI: kaputt"), zeile("c.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 50, Grenze 180)")])
bericht(o, "_Tagging_Auswertung_2026-11-05_10-00-00.csv",
        [zeile("a.jpg", "Unverändert", hinweis="möglicherweise unscharf (Schärfe 120, Grenze 180)"),
         zeile("c.jpg", "Übersprungen (bereits getaggt / digiKam)"),
         zeile("x.jpg", "Fehler Bild: weg")])
bericht(o, "_Tagging_Vergleich_2026-11-06_10-00-00.csv", [zeile("b.jpg", "Fehler KI: x", ordner="Feier")])
d = ft.lade(o)
check("Neuester echter Befund je Foto", d["fotos"][K("a.jpg")]["grund"] == "möglicherweise unscharf"
      and d["fotos"][K("a.jpg")]["zeit"] == "2026-11-05 10:00:00", d["fotos"].get(K("a.jpg")))
check("'bereits getaggt' überschreibt den alten Befund nicht", d["fotos"][K("c.jpg")]["schaerfe"] == 50)
check("Schritt 126: Vergleichsberichte zählen mit (gekennzeichnet)",
      d["fotos"].get(K(r"Feier\b.jpg"), {}).get("vergleich") is True, d["fotos"].get(K(r"Feier\b.jpg")))
check("Nur Lesen: es entsteht keine Datei", not os.path.exists(ft.datei_pfad(o)))
e = ft.eintraege(d, o)
check("Nicht mehr vorhandene Fotos werden nicht angezeigt",
      sorted(x["rel"] for x in e) == sorted(["a.jpg", "c.jpg", os.path.join("Feier", "b.jpg")]), e)
_d2 = ft.leer()
ft.uebernehme_zeilen(_d2, [zeile("a.jpg", "Fehler Schreiben: gesperrt")], "2026-11-01 10:00:00")
ft.uebernehme_zeilen(_d2, [zeile("a.jpg", "Vergleich")], "2026-11-02 10:00:00", vergleich=True)
check("Schritt 126: Vergleich ohne Befund entfernt keinen früheren Befund", K("a.jpg") in _d2["fotos"])
ft.uebernehme_zeilen(_d2, [zeile("a.jpg", "Vergleich", hinweis="möglicherweise unscharf (Schärfe 161, Grenze 180)")],
                     "2026-11-03 10:00:00", vergleich=True)
check("Schritt 126: Vergleich mit Befund (unscharf) wird gemerkt",
      _d2["fotos"][K("a.jpg")]["grund"] == "möglicherweise unscharf" and _d2["fotos"][K("a.jpg")]["vergleich"])
check("Eintrag mit Pfad, Gruppe und abgehakt", e[0]["pfad"].startswith(o) and "gruppe" in e[0] and e[0]["abgehakt"] is False)
open(ft.datei_pfad(o), "w").write("{kaputt")
fehler = None
try:
    ft.lade(o)
except Exception as ex:
    fehler = ex
check("Beschädigte Datei: Fehler statt still leerer Liste", fehler is not None)
with contextlib.redirect_stdout(io.StringIO()) as aus:
    check("nach_lauf überschreibt eine beschädigte Datei nicht", ft.nach_lauf(o, [zeile("a.jpg", "Aktualisiert")]) is None
          and open(ft.datei_pfad(o)).read() == "{kaputt")
check("... und meldet es", "nicht lesbar" in aus.getvalue(), aus.getvalue())
os.remove(ft.datei_pfad(o))

print("2b) Beschreibung statt „(unverändert)“, Einträge fehlender Fotos werden nach dem Lauf entfernt")
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("u.jpg", "Unverändert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)",
                               Neu_Beschreibung="(unverändert)", Vorher_Beschreibung="Zwei Figuren an einer Wand.")],
                     "2026-11-23 10:00:00")
check("Unveränderte Beschreibung: die vorhandene wird gezeigt",
      d["fotos"][K("u.jpg")]["beschreibung"] == "Zwei Figuren an einer Wand.", d["fotos"][K("u.jpg")])
o2 = tempfile.mkdtemp()
for n in ("da.jpg", "u.jpg"):
    muster(200, 150).save(os.path.join(o2, n))
bericht(o2, "_Tagging_Auswertung_2026-11-23_10-00-00.csv",
        [zeile("u.jpg", "Unverändert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)",
               Neu_Beschreibung="(unverändert)", Vorher_Beschreibung="Zwei Figuren an einer Wand.")])
alt = {"version": 1, "geprueft": {K("weg.jpg"): "möglicherweise unscharf", K("nie.jpg"): "x"},
       "fotos": {K("u.jpg"): {"rel": "u.jpg", "grund": "möglicherweise unscharf", "schaerfe": 90, "zeit": "z",
                              "beschreibung": "(unverändert)", "tags": "", "modell": ""},
                 K("da.jpg"): {"rel": "da.jpg", "grund": "möglicherweise unscharf", "schaerfe": 80, "zeit": "z",
                               "beschreibung": "Da.", "tags": "", "modell": ""},
                 K("weg.jpg"): {"rel": "weg.jpg", "grund": "möglicherweise unscharf", "schaerfe": 70, "zeit": "z",
                                "beschreibung": "Weg.", "tags": "", "modell": ""}}}
json.dump(alt, open(ft.datei_pfad(o2), "w", encoding="utf-8"))
d = ft.lade(o2)
check("Ältere Datei mit „(unverändert)“: Beschreibung aus dem Bericht nachgetragen",
      d["fotos"][K("u.jpg")]["beschreibung"] == "Zwei Figuren an einer Wand.", d["fotos"][K("u.jpg")])
d = ft.nach_lauf(o2, [], "2026-11-23 11:00:00")
gespeichert = json.load(open(ft.datei_pfad(o2), encoding="utf-8"))
check("Nach dem Lauf: Eintrag und Häkchen des fehlenden Fotos entfernt, vorhandene bleiben",
      sorted(gespeichert["fotos"]) == sorted([K("u.jpg"), K("da.jpg")]) and not gespeichert["geprueft"], gespeichert)
check("... und die nachgetragene Beschreibung ist gespeichert",
      gespeichert["fotos"][K("u.jpg")]["beschreibung"] == "Zwei Figuren an einer Wand.")
d = {"fotos": {K("weg.jpg"): {"rel": "weg.jpg"}}, "geprueft": {}}
check("Ordner nicht erreichbar: nichts entfernt",
      ft.entferne_fehlende(os.path.join(o2, "gibt_es_nicht"), d) == 0 and K("weg.jpg") in d["fotos"])

print("3) Ganzer Lauf: Befunde gemerkt, abgehakte nicht mehr gemeldet, Neu taggen nur für gewählte Fotos")
lauf = tempfile.mkdtemp(); bilder = {}
scharf_bild = muster(); wackel_bild = muster().filter(ImageFilter.GaussianBlur(2))
for n, img in (("gut1.jpg", scharf_bild), ("gut2.jpg", scharf_bild), ("wackel.jpg", wackel_bild)):
    q = os.path.join(lauf, n); img.save(q, quality=92); bilder[os.path.normpath(q)] = {"SourceFile": q}
ft.BILD_ORDNER = lauf; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.SICHERUNG_ERSTELLEN = False; ft.KI_MIN_TAGS = 3
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = ft.GLEICHES_MODELL_UEBERSPRINGEN = False
ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = ""; ft.PROBELAUF_ANZAHL = 0
ft.SPERR_DATEI = os.path.join(tempfile.mkdtemp(), "t.lock")
ft.lese_alle_metadaten = lambda o: bilder
ft.waehle_modell = lambda: "modell-a"
ft.run_exiftool = lambda args, **k: NS(stdout="[]" if "-j" in args else "    1 image files updated", stderr="")
aufrufe = []
ft.analysiere_bild = lambda pfad, *a: aufrufe.append(os.path.basename(pfad)) or ("Beschreibung.", ["Eins", "Zwei", "Drei"])
def lauf_main():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ft.main()
    return out.getvalue()
out = lauf_main()
d = json.load(open(ft.datei_pfad(lauf), encoding="utf-8")) if os.path.exists(ft.datei_pfad(lauf)) else {}
check("Schreibender Lauf legt die Datei an", list(d.get("fotos", {})) == [K("wackel.jpg")], d)
check("Liste 'Bitte ansehen (1)' wie bisher", "Bitte ansehen (1):" in out, out[-400:])
ft.abhaken(d, [K("wackel.jpg")]); ft.speichere(lauf, d)
time.sleep(1.1)                                                  # anderer Zeitstempel für den CSV-Bericht
out = lauf_main()
check("Abgehaktes Foto (gleicher Grund) nicht mehr in der Liste", "Bitte ansehen" not in out, out[-400:])
check("... Hinweis auf abgehakte Fotos", "1 bereits abgehaktes Foto nicht aufgeführt" in out, out[-400:])
check("... Häkchen bleibt erhalten", ft.abgehakte_schluessel(ft.lade(lauf)) == {K("wackel.jpg")})

aufrufe.clear()
ft.GLEICHES_MODELL_UEBERSPRINGEN = ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = True
ft.PROBLEMBILDER_UEBERSPRINGEN = True; ft.PROBELAUF_ANZAHL = 1
ft.NUR_DATEIEN = [os.path.join(lauf, "wackel.jpg"), os.path.join(lauf, "gut2.jpg"), os.path.join(lauf, "weg.jpg")]
out = lauf_main()
check("Neu taggen: nur die gewählten Fotos gehen an die KI (trotz Probelauf 1 und Überspringen)",
      sorted(aufrufe) == ["gut2.jpg", "wackel.jpg"], aufrufe)
check("... Fortschritt zählt nur die gewählten", "[2/2]" in out and "[3/" not in out, out[-600:])
check("... Hinweis auf fehlende Fotos", "1 ausgewähltes Foto nicht (mehr) im Bilderordner" in out, out)
check("... Schalter danach wieder wie eingestellt", (ft.GLEICHES_MODELL_UEBERSPRINGEN, ft.BEREITS_GETAGGTE_UEBERSPRINGEN,
      ft.EXIFTOOL_MARKER_UEBERSPRINGEN, ft.PROBLEMBILDER_UEBERSPRINGEN, ft.PROBELAUF_ANZAHL) == (True, True, True, True, 1))
check("... NUR_DATEIEN zurückgesetzt", ft.NUR_DATEIEN is None)
ft.GLEICHES_MODELL_UEBERSPRINGEN = ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.PROBELAUF_ANZAHL = 0

vorher = open(ft.datei_pfad(lauf), encoding="utf-8").read()
ft.NUR_VERGLEICHEN = True; time.sleep(1.1)
bilder_alt = dict(bilder)
q = os.path.join(lauf, "neu_wackel.jpg"); wackel_bild.save(q); bilder[os.path.normpath(q)] = {"SourceFile": q}
out = lauf_main()
_nach = ft.lade(lauf)["fotos"]
check("Schritt 126: Vergleichsmodus merkt neue Befunde (gekennzeichnet)",
      _nach.get(K("neu_wackel.jpg"), {}).get("vergleich") is True, list(_nach))
check("... frühere Befunde bleiben", all(k in _nach for k in json.loads(vorher)["fotos"]))
check("... Liste am Laufende trotzdem vollständig", "neu_wackel.jpg  -  möglicherweise unscharf" in out
      and "wackel.jpg  -  möglicherweise unscharf" in out, out[-400:])
ft.NUR_VERGLEICHEN = False; bilder.clear(); bilder.update(bilder_alt); os.remove(q)

print("4) Oberfläche: Knöpfe, Fenster, Abhaken, Papierkorb, Neu taggen")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen"); sys.exit(1 if fail else 0)
os.environ["APPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(("INFO", a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1] if len(a) > 1 else ""))
ja = [True]
gui.messagebox.askyesno = lambda *a, **k: (meldungen.append(("FRAGE", a[1] if len(a) > 1 else "")), ja[0])[1]
pf = os.path.join(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()
check("Knopf 'Problemfotos' in der Aktionsleiste von „Fotos taggen“ (Schritt 151)",
      app.problem_knopf.cget("text") == "Problemfotos" and app.problem_knopf.master is app.aktionsleiste)

o = tempfile.mkdtemp(); os.makedirs(os.path.join(o, "Feier"))
for n in ("a.jpg", "b.jpg", "c.jpg", os.path.join("Feier", "d.jpg")):
    muster(400, 300).save(os.path.join(o, n))
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)",
                               Neu_Beschreibung="Ein Haus.", Gesamte_Bereinigte_Tags="Haus, Baum", Modell="m1"),
                         zeile("b.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 1234, Grenze 9999)"),
                         zeile("c.jpg", "Fehler KI: Zeitüberschreitung"),
                         zeile("d.jpg", "Aktualisiert", ordner="Feier",
                               hinweis="KI nennt fast nur Hauptkategorien (auch nach Nachfrage)")],
                     "2026-11-23 05:49:00")
ft.abhaken(d, [K("c.jpg")])
ft.speichere(o, d)
app.vars["BILD_ORDNER"].set(o)
pfz = app.problemfotos_oeffnen()
pfz.fenster.withdraw(); pfz.fenster.update()
def texte():
    return [pfz.baum.item(i, "text") for i in pfz.baum.get_children()] + \
           [pfz.baum.item(k, "text") for i in pfz.baum.get_children() for k in pfz.baum.get_children(i)]
check("Fenster zeigt 3 offene Fotos, 1 abgehakt", pfz.info.cget("text") == "3 Fotos zum Ansehen, 1 abgehakt",
      pfz.info.cget("text"))
check("Gruppen mit Anzahl, abgehaktes Foto ausgeblendet", "Möglicherweise unscharf (2)" in texte()
      and "KI nennt fast nur Hauptkategorien (1)" in texte() and not any("c.jpg" in t for t in texte()), texte())
check("Filterknöpfe mit Anzahl, leere Gruppen gesperrt", pfz.filter_knoepfe["alle"].cget("text") == "Alle (3)"
      and pfz.filter_knoepfe["fehler"].cget("text") == "Fehler (0)"
      and str(pfz.filter_knoepfe["fehler"].cget("state")) == "disabled")
werte = [pfz.baum.item(i, "values") for i in pfz.nach_id]
check("Schärfe mit Tausenderpunkt, Datum deutsch", ("1.234", "23.11.2026 05:49") in [tuple(w) for w in werte], werte)
a_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "a.jpg")
pfz.baum.selection_set(a_id); pfz.fenster.update()
inhalt = pfz.details.get("1.0", "end")
check("Vorschau: Grund, Beschreibung, Tags, Modell", all(s in inhalt for s in ("a.jpg", "möglicherweise unscharf (Schärfe 90)",
      "Beschreibung: Ein Haus.", "Tags: Haus, Baum", "Modell: m1")), inhalt)
check("Vorschaubild geladen", pfz.bilder.get(os.path.join(o, "a.jpg")) is not None)
pfz.filter.set("haupt"); pfz.fuelle()
check("Filter: nur eine Gruppe", texte() == ["KI nennt fast nur Hauptkategorien (1)", r"Feier\d.jpg"], texte())
pfz.filter.set("alle"); pfz.wieder_einblenden.set(True); pfz.fuelle()
check("Abgehakte wieder einblenden: grau mit '✓ geprüft'", any(t == "c.jpg   ✓ geprüft" for t in texte())
      and pfz.filter_knoepfe["alle"].cget("text") == "Alle (4)", texte())
c_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "c.jpg")
check("... Zeile ist grau markiert", "abgehakt" in pfz.baum.item(c_id, "tags"))
pfz.baum.selection_set(c_id); pfz.abhaken()
check("Noch einmal abhaken nimmt das Häkchen zurück (gespeichert)", not ft.lade(o)["geprueft"])
a_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "a.jpg")
b_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "b.jpg")
pfz.baum.selection_set((a_id, b_id)); pfz.abhaken()
check("Mehrere abhaken (gespeichert)", set(ft.lade(o)["geprueft"]) == {K("a.jpg"), K("b.jpg")})
check("Auswahl bleibt nach dem Neuaufbau erhalten", sorted(e["rel"] for e in pfz.markierte()) == ["a.jpg", "b.jpg"])
pfz.wieder_einblenden.set(False); pfz.fuelle()
check("Ohne Einblenden verschwinden sie", not any(t.startswith(("a.jpg", "b.jpg")) for t in texte()), texte())

geloescht = []
gui.db.in_papierkorb = lambda p: geloescht.append(p) or os.remove(p)
c_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "c.jpg")
pfz.baum.selection_set(c_id); ja[0] = False; pfz.papierkorb()
check("Papierkorb: Rückfrage 'Nein' löscht nichts", not geloescht and os.path.exists(os.path.join(o, "c.jpg")))
ja[0] = True; pfz.baum.selection_set(c_id); pfz.papierkorb()
check("Papierkorb: Foto weg, Eintrag entfernt", geloescht == [os.path.join(o, "c.jpg")]
      and K("c.jpg") not in ft.lade(o)["fotos"] and not any("c.jpg" in t for t in texte()))
check("... Rückfrage nennt Anzahl und Datei", any(m[0] == "FRAGE" and "1 Foto in den Papierkorb" in m[1]
      and "c.jpg" in m[1] for m in meldungen), meldungen)

gestartet = []
alt_starten = app.starten
app.starten = lambda nur_dateien=None: gestartet.append(nur_dateien)
d_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == r"Feier\d.jpg")
pfz.baum.selection_set(d_id); pfz.neu_taggen()
check("Neu taggen startet einen Lauf nur mit dem markierten Foto", gestartet == [[os.path.join(o, "Feier", "d.jpg")]],
      gestartet)
app.starten = alt_starten

start_fragen, gestartet = [], []
gui.finde_exiftool = lambda w="": ("exiftool", "13.64")
gui.waehle_knopf = lambda eltern, text, optionen, **k: start_fragen.append(text) or optionen[0][1]
app.lauf.starte = lambda ziel=None: gestartet.append((ft.NUR_DATEIEN, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN))
app.vars["NUR_VERGLEICHEN"].set(True)
app.starten(nur_dateien=[os.path.join(o, "a.jpg")])
check("starten(nur_dateien): immer schreibender Lauf, nur diese Fotos",
      gestartet == [([os.path.join(o, "a.jpg")], False, False)], gestartet)
check("... Rückfrage nennt 'Neu taggen: 1 ausgewähltes Foto'", start_fragen and "Neu taggen: 1 ausgewähltes Foto"
      in start_fragen[-1], start_fragen)
app.vars["NUR_VERGLEICHEN"].set(False); gestartet.clear()
app.starten()
check("Normaler Start setzt NUR_DATEIEN zurück", gestartet and gestartet[-1][0] is None, gestartet)
# Schritt 99: neuer Ordner mit unsauberen Namen -> Tipp „Ordner bereinigen“ und Knopf „Zuerst Ordner bereinigen“
_ober = tempfile.mkdtemp()
_neu = os.path.join(_ober, "Unterordner"); os.makedirs(_neu)
for _n in ("Foto (1).jpg", "IMG 2.jpg", "sauber.jpg", "notiz (1).txt"):
    open(os.path.join(_neu, _n), "wb").close()
# Schritt 100: KI-Protokoll im OBERordner (Lauf über den Oberordner), das diese Fotos nicht kennt -> Tipp trotzdem
json.dump({os.path.join("anderer", "x.jpg"): {"subject": []}},
          open(os.path.join(_ober, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
check("bereinigen_vorschlag zählt nur unsaubere Bild-/Videonamen", gui.bereinigen_vorschlag(_neu) == 2,
      gui.bereinigen_vorschlag(_neu))
_alt_ordner = app.vars["BILD_ORDNER"].get()
app.vars["BILD_ORDNER"].set(_neu)
_knoepfe = []
gui.waehle_knopf = lambda eltern, text, opt, **k: (start_fragen.append(text), _knoepfe.append([b for b, _ in opt]))[0] \
    or "bereinigen"
start_fragen.clear(); gestartet.clear(); app.zeige_reiter("Fotos taggen")
app.starten()
check("Neuer Ordner (trotz KI-Protokoll im Oberordner): Tipp mit Anzahl in der Start-Rückfrage", start_fragen
      and "TIPP – VOR DEM ERSTEN TAGGEN: 2 noch nicht getaggte" in start_fragen[-1], start_fragen)
check("... Knöpfe Starten / Zuerst Ordner bereinigen / Abbrechen (erster je nach Sicherung)",
      _knoepfe and _knoepfe[-1][0] in ("Starten", gui.START_OHNE_SICHERUNG)
      and _knoepfe[-1][1:] == ["Zuerst Ordner bereinigen", "Abbrechen"], _knoepfe)
check("„Zuerst Ordner bereinigen“: kein Lauf, Wechsel zum Reiter", not gestartet
      and app._reiter_name() == "Ordner bereinigen", (gestartet, app._reiter_name()))
json.dump({os.path.join("Unterordner", "foto (1).jpg"): {"subject": []}},
          open(os.path.join(_ober, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
check("Getaggtes Foto (im Protokoll des Oberordners) zählt nicht mehr", gui.bereinigen_vorschlag(_neu) == 1,
      gui.bereinigen_vorschlag(_neu))
json.dump({"img 2.jpg": {"subject": []}}, open(os.path.join(_neu, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
check("Alle unsauberen Fotos getaggt (Protokolle im Ordner und darüber): kein Tipp", gui.bereinigen_vorschlag(_neu) == 0,
      gui.bereinigen_vorschlag(_neu))
app.vars["BILD_ORDNER"].set(_alt_ordner); app.zeige_reiter("Fotos taggen")
app.lauf_info, app.lauf_modus = {}, "normal"
gui.waehle_knopf = lambda *a, **k: None

zweites = app.problemfotos_oeffnen()
check("Zweiter Aufruf holt dasselbe Fenster nach vorne", zweites is pfz)
pfz.schliessen()
check("Schließen räumt auf", app.problem_fenster is None)
app.vars["BILD_ORDNER"].set(os.path.join(o, "gibtsnicht"))
meldungen.clear()
check("Nicht vorhandener Ordner: Hinweis statt Fenster", app.problemfotos_oeffnen() is None
      and meldungen and meldungen[0][0] == "INFO")

text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 2", "ansehen": 2}, "vergleich", True)
check("Zusammenfassung Vergleichsmodus: ohne Verweis auf das Fenster", "Problemfotos" not in text, text)
text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 2", "ansehen": 2}, "normal", True)
check("Zusammenfassung normal: Verweis auf 'Problemfotos ansehen'", "„Problemfotos ansehen“" in text, text)
optionen = []
gui.waehle_knopf = lambda eltern, text, opt, **k: optionen.append([o_[0] for o_ in opt]) or None
app.lauf_info, app.lauf_modus = {"ergebnis": "Ergebnis: Vergleich: 2", "ansehen": 2}, "vergleich"
app.zeige_zusammenfassung("1 min", False)
check("Vergleichsmodus: kein Knopf 'Problemfotos ansehen' (nichts gemerkt)", optionen == [["OK"]], optionen)
for k in ("UNSCHAERFE_GRENZE", "UNSCHAERFE_HINWEIS", "PROBLEMBILDER_UEBERSPRINGEN", "KI_MIN_TAGS", "HAUPTKATEGORIEN"):
    hilfe = next(f[3] for f in gui.FELDER if f[0] == k)
    check(f"Hinweistext {k} verweist auf das Fenster „Problemfotos“", "„Problemfotos“" in hilfe, hilfe)

print("5) Ordner bereinigen: Umbenennen stellt Problemfotos um, Aufräumen merkt sie vorher")
o = tempfile.mkdtemp(); os.makedirs(os.path.join(o, "Feier"))
for n in ("IMG (1).jpg", os.path.join("Feier", "DSC (2).jpg"), "gut.jpg"):
    muster(200, 150).save(os.path.join(o, n))
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("IMG (1).jpg", "Fehler KI: x"), zeile("DSC (2).jpg", "Fehler KI: y", ordner="Feier")],
                     "2026-11-23 06:00:00")
ft.abhaken(d, [K("IMG (1).jpg")]); ft.speichere(o, d)
db = gui.db
erledigt = [{"Ordner": o, "Alt": "IMG (1).jpg", "Neu": "IMG.jpg"},
            {"Ordner": os.path.join(o, "Feier"), "Alt": "DSC (2).jpg", "Neu": "DSC.jpg"}]
for z_ in erledigt:
    os.rename(os.path.join(z_["Ordner"], z_["Alt"]), os.path.join(z_["Ordner"], z_["Neu"]))
check("Umbenennen: zwei Einträge umgestellt", db.stelle_problemfotos_um(erledigt, o) == 2)
d = ft.lade(o)
check("... neue Schlüssel und Schreibweise, Häkchen mitgenommen", sorted(e["rel"] for e in d["fotos"].values())
      == ["Feier\\DSC.jpg", "IMG.jpg"] and ft.abgehakte_schluessel(d) == {K("IMG.jpg")}, d)
check("... Fotos weiter im Fenster sichtbar", len(ft.eintraege(d, o)) == 2)
zurueck = [{"Ordner": z_["Ordner"], "Alt": z_["Neu"], "Neu": z_["Alt"]} for z_ in erledigt]
check("Rückgängig stellt zurück", db.stelle_problemfotos_um(zurueck, o) == 2
      and K("IMG (1).jpg") in ft.lade(o)["fotos"] and K("IMG (1).jpg") in ft.lade(o)["geprueft"])
leer_ordner = tempfile.mkdtemp()
check("Ordner ohne Datei: nichts zu tun, kein Fehler", db.stelle_problemfotos_um(
      [{"Ordner": leer_ordner, "Alt": "a.jpg", "Neu": "b.jpg"}], leer_ordner) == 0
      and not os.path.exists(ft.datei_pfad(leer_ordner)))

o2 = tempfile.mkdtemp(); muster(200, 150).save(os.path.join(o2, "a.jpg"))
bericht(o2, "_Tagging_Auswertung_2026-11-01_10-00-00.csv", [zeile("a.jpg", "Fehler KI: alt")])
bericht(o2, "_Tagging_Auswertung_2026-11-02_10-00-00.csv", [zeile("b.jpg", "Aktualisiert")])
plan = db.plane_berichte(o2)[0]
with contextlib.redirect_stdout(io.StringIO()) as aus:
    gui.problemfotos_merken(plan)
check("Vor dem Aufräumen: Problemfotos aus den alten Berichten gemerkt", K("a.jpg") in ft.lade(o2)["fotos"]
      and os.path.exists(ft.datei_pfad(o2)) and "gemerkt (1)" in aus.getvalue(), aus.getvalue())
with contextlib.redirect_stdout(io.StringIO()):
    db.berichte_aufraeumen(o2, plan)
check("... nach dem Aufräumen weiter da", K("a.jpg") in ft.lade(o2)["fotos"]
      and not os.path.exists(os.path.join(o2, "_Tagging_Auswertung_2026-11-01_10-00-00.csv")))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_robustheit.py
# ====================================================================================================
DATEIEN['test_v26_robustheit.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 29 (Code-Review): KI-Protokollfehler beim Rückgängigmachen werden nicht verschluckt, ExifTool hat beim
# Schreiben ein Zeitlimit (samt Unterprozessen beendet), Schema-Fallback nur bei Schema-Fehlern.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, time, tempfile, contextlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
import foto_backups as fb

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())
tmp = tempfile.mkdtemp()
fb.PROTOKOLL_PAUSE = 0.01

print("1) KI-Protokoll beim Wiederherstellen: Fehler werden gemeldet, nicht verschluckt")
prot = os.path.join(tmp, fb.KI_PROTOKOLL)
json.dump({"a.jpg": {"subject": ["Neu"]}}, open(prot, "w", encoding="utf-8"))
echt_replace = fb.os.replace
versuche = []
def replace_gesperrt(q, z):
    if z == prot:
        versuche.append(1)
        raise PermissionError("Datei wird von einem anderen Prozess verwendet")
    return echt_replace(q, z)
fb.os.replace = replace_gesperrt
with stumm() as aus:
    r = fb._setze_ki_protokoll([(prot, "a.jpg", {"subject": ["Alt"]})])
fb.os.replace = echt_replace
check("Dauerhaft gesperrt: Protokoll als fehlgeschlagen gemeldet", r == (0, [prot]), r)
check("Mehrere Versuche", len(versuche) == fb.PROTOKOLL_VERSUCHE, len(versuche))
check("Fehlermeldung in der Ausgabe", "[Fehler] KI-Protokoll" in aus.getvalue(), aus.getvalue())
check("Keine Zwischendatei liegen geblieben", not os.path.exists(prot + fb.TMP_ENDUNG))
check("Protokoll unverändert", json.load(open(prot, encoding="utf-8"))["a.jpg"]["subject"] == ["Neu"])

versuche.clear()
def replace_kurz_gesperrt(q, z):
    if z == prot and not versuche:
        versuche.append(1)
        raise PermissionError("kurz gesperrt (OneDrive)")
    return echt_replace(q, z)
fb.os.replace = replace_kurz_gesperrt
with stumm():
    r = fb._setze_ki_protokoll([(prot, "a.jpg", {"subject": ["Alt"]})])
fb.os.replace = echt_replace
check("Kurz gesperrt: zweiter Versuch gelingt", r == (1, []) and
      json.load(open(prot, encoding="utf-8"))["a.jpg"]["subject"] == ["Alt"], r)

open(prot, "w", encoding="utf-8").write("{kaputt")
with stumm():
    r = fb._setze_ki_protokoll([(prot, "a.jpg", None)])
check("Unlesbares Protokoll: fehlgeschlagen, ohne Wiederholung", r == (0, [prot]), r)

print("2) Lauf zurücknehmen: ohne angepasstes Protokoll NICHT als zurückgenommen markiert")
bilder = os.path.join(tmp, "Bilder"); sich = os.path.join(tmp, "Sicherung"); os.makedirs(bilder)
foto = os.path.join(bilder, "eins.jpg"); open(foto, "wb").write(b"ORIG")
prot2 = os.path.join(bilder, fb.KI_PROTOKOLL)
json.dump({}, open(prot2, "w", encoding="utf-8"))
ft.BILD_ORDNER = bilder; ft.SICHERUNG_ORDNER = sich; ft.SICHERUNG_ERSTELLEN = True
ft.starte_lauf_sicherung("test-modell")
ft.sichere_fuer_lauf(foto, None, prot2, "eins.jpg")
open(foto, "ab").write(b"+KI")
json.dump({"eins.jpg": {"subject": ["KI"], "status": "done"}}, open(prot2, "w", encoding="utf-8"))
lauf_id = ft.LAUF["id"]; ft.beende_lauf_sicherung()
def replace_prot2(q, z):
    if z == prot2:
        raise PermissionError("gesperrt")
    return echt_replace(q, z)
fb.os.replace = replace_prot2
with stumm() as aus:
    r = fb.laeufe_zuruecknehmen(sich, [lauf_id])
fb.os.replace = echt_replace
kopf = fb.alle_laeufe(sich)[0][0]
check("Foto zurückgesetzt, aber als Fehler gezählt", open(foto, "rb").read() == b"ORIG" and r[1] >= 1, r)
check("Lauf NICHT als zurückgenommen markiert", not kopf.get("zurueckgenommen"), kopf)
check("Hinweis: Wiederherstellen wiederholen", "wiederholen" in aus.getvalue(), aus.getvalue()[-300:])
with stumm():
    r = fb.laeufe_zuruecknehmen(sich, [lauf_id])
kopf = fb.alle_laeufe(sich)[0][0]
check("Zweiter Versuch: Protokoll angepasst, Lauf zurückgenommen", r == (1, 0, 1) and kopf.get("zurueckgenommen")
      and "eins.jpg" not in json.load(open(prot2, encoding="utf-8")), (r, kopf))
check("Foto weiterhin Original", open(foto, "rb").read() == b"ORIG")

print("3) Schema-Fallback nur bei Schema-Fehlern")
def br(text):
    e = ft.BadRequestError.__new__(ft.BadRequestError)
    Exception.__init__(e, text)
    return e
check("'response_format' erkannt", ft.schema_nicht_unterstuetzt(br("'response_format.type' must be 'json_schema'")))
check("'json_schema' erkannt", ft.schema_nicht_unterstuetzt(br("json_schema is not supported")))
check("Bildfehler nicht als Schema-Fehler", not ft.schema_nicht_unterstuetzt(br("Model does not support image input")))
check("Unbekanntes Modell nicht als Schema-Fehler", not ft.schema_nicht_unterstuetzt(br("model 'xyz' not found")))

print("4) ExifTool-Zeitlimit")
check("Zeitlimit für das Schreiben gesetzt", isinstance(ft.EXIFTOOL_TIMEOUT_SCHREIBEN, (int, float))
      and 30 <= ft.EXIFTOOL_TIMEOUT_SCHREIBEN <= 600, ft.EXIFTOOL_TIMEOUT_SCHREIBEN)
import inspect
check("Einlesen ganzer Ordner ohne Zeitlimit", "timeout" not in inspect.getsource(ft.lese_alle_metadaten))
# Schritt 107: Zeitlimit + Aufräumen stehen in schreibe_mit_exiftool (auch fürs Schreiben der Gesichter-Namen)
check("Schreiben mit Zeitlimit", "schreibe_mit_exiftool(" in inspect.getsource(ft.schreibe_metadaten)
      and "timeout=E.EXIFTOOL_TIMEOUT_SCHREIBEN" in inspect.getsource(ft.schreibe_mit_exiftool))
check("Gesichter-Namen mit demselben Schreibweg",
      "ft_exiftool.schreibe_mit_exiftool(" in inspect.getsource(sys.modules["ft_gesichter"]._schreibe_foto))
if os.name == "nt":
    # Nachbildung von exiftool.exe: startet einen Unterprozess (wie perl.exe), der die Ausgabe offen hält
    haenger = os.path.join(tmp, "haenger.bat")
    open(haenger, "w", encoding="ascii").write(
        f'@"{sys.executable}" -c "import subprocess,sys,time; '
        f"subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']); time.sleep(120)\"\r\n")
    alt = ft.EXIFTOOL; ft.EXIFTOOL = haenger
    t0 = time.time()
    try:
        ft.run_exiftool(["-ver"], timeout=2); r = "kein Fehler"
    except ft.ExifToolZeitueberschreitung as e:
        r = str(e)
    dauer = time.time() - t0
    ft.EXIFTOOL = alt
    check("Hängendes ExifTool: Zeitüberschreitung gemeldet", "nicht geantwortet" in r, r)
    check("Samt Unterprozess beendet - kein Hängen an offenen Pipes", dauer < 20, round(dauer, 1))
    check("Zeitüberschreitung ist ein RuntimeError (zählt als Fehler Schreiben)",
          issubclass(ft.ExifToolZeitueberschreitung, RuntimeError))
    ok_bat = os.path.join(tmp, "ok.bat")
    open(ok_bat, "w", encoding="ascii").write("@echo 13.64\r\n")
    ft.EXIFTOOL = ok_bat
    res = ft.run_exiftool(["-ver"], timeout=30)
    ft.EXIFTOOL = alt
    check("Normaler Aufruf liefert Ausgabe und Rückgabecode", res.returncode == 0 and "13.64" in res.stdout,
          (res.returncode, res.stdout))
else:
    print("   (Prozess-Teil übersprungen: nur unter Windows)")

print("5) Zeitüberschreitung beim Schreiben: halbe ExifTool-Zwischendatei wird entfernt")
bild = os.path.join(tmp, "zeit.jpg"); open(bild, "wb").write(b"JPEG")
alt_run = ft.run_exiftool
def run_haengt(args, timeout=None):
    open(bild + "_exiftool_tmp", "wb").write(b"halb")
    raise ft.ExifToolZeitueberschreitung("ExifTool hat nach 120 s nicht geantwortet und wurde beendet")
ft.run_exiftool = run_haengt
ft.SICHERUNG_ERSTELLEN = False
try:
    ft.schreibe_metadaten(bild, "", {"subject": ["Test"], "tagslist": None}, [], None, marker_vorhanden=True)
    r = "kein Fehler"
except ft.ExifToolZeitueberschreitung as e:
    r = "Zeit"
ft.run_exiftool = alt_run
check("Fehler wird weitergegeben", r == "Zeit", r)
check("Zwischendatei entfernt", not os.path.exists(bild + "_exiftool_tmp"))
check("Bild selbst unverändert", open(bild, "rb").read() == b"JPEG")

print("6) Schreibfehler: Lauf-Sicherung wird nicht mehr verworfen")
quelle = inspect.getsource(ft.verarbeite_bild)
schreib_teil = quelle.split("schreibe_metadaten(", 1)[1].split("endgueltiger_eintrag(", 1)[0]
check("Nach Schreibfehler kein verwirf_lauf_sicherung", "verwirf_lauf_sicherung" not in schreib_teil)

print("7) Schritt 43: Journal beim Zurücksetzen des KI-Protokolls")
pj = os.path.join(tmp, "Journal", fb.KI_PROTOKOLL); os.makedirs(os.path.dirname(pj))
def protokoll_mit_journal():
    json.dump({"x": {"s": "ALT"}}, open(pj, "w", encoding="utf-8"))
    with open(pj + ".journal", "w", encoding="utf-8") as f:
        f.write(json.dumps({"k": "x", "e": {"s": "NEU"}}) + "\n")      # Stand NACH dem Lauf
protokoll_mit_journal()
check("Vorher: Journal hat Vorrang (NEU)", fb._lade_protokoll(pj)["x"]["s"] == "NEU")
echt_remove = fb.os.remove
def remove_gesperrt(p):
    if p == pj + ".journal":
        raise PermissionError("Journal gesperrt")
    return echt_remove(p)
fb.os.remove = remove_gesperrt
with stumm() as aus:
    r = fb._setze_ki_protokoll([(pj, "x", {"s": "ZURUECK"})])
fb.os.remove = echt_remove
check("Journal nicht löschbar: als Fehler gemeldet statt still übergangen", r == (0, [pj]), (r, aus.getvalue()))
with stumm():
    r = fb._setze_ki_protokoll([(pj, "x", {"s": "ZURUECK"})])
check("Erneuter Versuch: Journal weg, gewünschter Stand bleibt auch beim nächsten Laden",
      r == (1, []) and not os.path.exists(pj + ".journal") and fb._lade_protokoll(pj)["x"]["s"] == "ZURUECK",
      (r, fb._lade_protokoll(pj)))
# ganzer Lauf: bei gesperrtem Journal NICHT als zurückgenommen markiert
bj = os.path.join(tmp, "JournalLauf"); sj = os.path.join(tmp, "JournalSicherung"); os.makedirs(bj)
fj = os.path.join(bj, "j.jpg"); open(fj, "wb").write(b"ORIG")
pjl = os.path.join(bj, fb.KI_PROTOKOLL); json.dump({}, open(pjl, "w", encoding="utf-8"))
ft.BILD_ORDNER = bj; ft.SICHERUNG_ORDNER = sj; ft.SICHERUNG_ERSTELLEN = True
ft.starte_lauf_sicherung("test-modell"); ft.sichere_fuer_lauf(fj, None, pjl, "j.jpg")
open(fj, "ab").write(b"+KI")
with open(pjl + ".journal", "w", encoding="utf-8") as f:
    f.write(json.dumps({"k": "j.jpg", "e": {"subject": ["KI"], "status": "done"}}) + "\n")
lid = ft.LAUF["id"]; ft.beende_lauf_sicherung()
def remove_lauf(p):
    if p == pjl + ".journal":
        raise PermissionError("Journal gesperrt")
    return echt_remove(p)
fb.os.remove = remove_lauf
with stumm():
    r = fb.laeufe_zuruecknehmen(sj, [lid])
fb.os.remove = echt_remove
check("Lauf mit gesperrtem Journal: Fehler, NICHT als zurückgenommen markiert",
      r[1] >= 1 and not fb.alle_laeufe(sj)[0][0].get("zurueckgenommen"), r)
with stumm():
    r = fb.laeufe_zuruecknehmen(sj, [lid])
check("Zweiter Versuch: zurückgenommen, KI-Eintrag weg - auch nach erneutem Laden",
      r == (1, 0, 1) and "j.jpg" not in fb._lade_protokoll(pjl) and open(fj, "rb").read() == b"ORIG", r)

print("8) Schritt 43: Fotos mit Pfad über 260 Zeichen zurücknehmen")
if os.name == "nt":
    tief = os.path.join(tmp, "Lang", *(["Ordner_mit_einem_recht_langen_Namen_" + str(i) for i in range(7)]))
    lang_foto = os.path.join(tief, "Urlaubsfoto_mit_langem_Namen.jpg")
    check("Testpfad ist länger als 260 Zeichen", len(lang_foto) > 260, len(lang_foto))
    os.makedirs(ft.lang_pfad(tief), exist_ok=True)
    with open(ft.lang_pfad(lang_foto), "wb") as f:
        f.write(b"ORIGINAL-LANG")
    sl = os.path.join(tmp, "LangSicherung"); ft.BILD_ORDNER = os.path.join(tmp, "Lang"); ft.SICHERUNG_ORDNER = sl; ft.SICHERUNG_ERSTELLEN = True
    ft.starte_lauf_sicherung("test-modell"); ft.sichere_fuer_lauf(lang_foto, None, os.path.join(tmp, "Lang", fb.KI_PROTOKOLL), "x.jpg")
    with open(ft.lang_pfad(lang_foto), "ab") as f:
        f.write(b"+KI")
    lid = ft.LAUF["id"]; ft.beende_lauf_sicherung()
    uebersicht = fb.laeufe(sl, None, nur_bilderordner=False)
    check("Übersicht: Foto mit Langpfad gilt nicht als fehlend", uebersicht and uebersicht[0]["fehlen"] == 0, uebersicht)
    with stumm() as aus:
        r = fb.laeufe_zuruecknehmen(sl, [lid])
    with open(ft.lang_pfad(lang_foto), "rb") as f:
        inhalt = f.read()
    check("Langpfad-Foto zurückgesetzt (Byte für Byte)", r == (1, 0, 1) and inhalt == b"ORIGINAL-LANG", (r, inhalt, aus.getvalue()[-300:]))
    eintrag = [e for e in fb.liste(sl, None, nur_bilderordner=False) if e["original"] == os.path.abspath(lang_foto)]
    check("Einzelne Fotos: Status 'Original vorhanden' auch bei Langpfad", eintrag and eintrag[0]["status"] == fb.STATUS_DA, eintrag)
else:
    print("   (übersprungen: nur unter Windows)")

print("8b) Schritt 43: Lauf mit fehlendem Foto wird nicht als zurückgenommen markiert")
bf = os.path.join(tmp, "Fehlend"); sf = os.path.join(tmp, "FehlendSicherung"); os.makedirs(bf)
f1, f2 = os.path.join(bf, "da.jpg"), os.path.join(bf, "weg.jpg")
for p_ in (f1, f2):
    open(p_, "wb").write(b"ORIG")
ft.BILD_ORDNER = bf; ft.SICHERUNG_ORDNER = sf; ft.SICHERUNG_ERSTELLEN = True
ft.starte_lauf_sicherung("test-modell")
for p_ in (f1, f2):
    ft.sichere_fuer_lauf(p_, None, os.path.join(bf, fb.KI_PROTOKOLL), os.path.basename(p_))
    open(p_, "ab").write(b"+KI")
lid = ft.LAUF["id"]; ft.beende_lauf_sicherung()
os.remove(f2)                                       # Foto inzwischen gelöscht/verschoben
with stumm():
    r = fb.laeufe_zuruecknehmen(sf, [lid])
check("Vorhandenes Foto zurückgesetzt, fehlendes als Fehler", open(f1, "rb").read() == b"ORIG" and r[:2] == (1, 1), r)
check("Lauf NICHT als zurückgenommen markiert (vorher: doch markiert)",
      r[2] == 0 and not fb.alle_laeufe(sf)[0][0].get("zurueckgenommen"), r)

print("9) Schritt 43: Dateinamen-Rückgängig, wenn der alte Name inzwischen belegt ist")
import dateinamen_bereinigen as dnb
dnb.PROTOKOLL_WURZEL = os.path.join(tmp, "DnProtokolle")
dn = os.path.join(tmp, "Umbenennen"); os.makedirs(dn)
open(os.path.join(dn, "a b.jpg"), "w").write("FOTO-A")
pdn = os.path.join(dn, dnb.PROTOKOLL)
json.dump({"a b.jpg": {"subject": ["Hund"]}}, open(pdn, "w", encoding="utf-8"))
with stumm():
    dnb.erstelle_plan(dn); dnb.los(dn)
check("Umbenannt und Protokoll umgestellt", os.path.isfile(os.path.join(dn, "a_b.jpg"))
      and list(json.load(open(pdn, encoding="utf-8"))) == ["a_b.jpg"])
daten = json.load(open(pdn, encoding="utf-8")); daten["spaeter.jpg"] = {"subject": ["Katze"]}
json.dump(daten, open(pdn, "w", encoding="utf-8"))               # späterer Tagging-Lauf
open(os.path.join(dn, "a b.jpg"), "w").write("ANDERE-DATEI")      # alter Name jetzt von einer anderen Datei belegt
with stumm() as aus:
    dnb.zurueck(dn)
prot = json.load(open(pdn, encoding="utf-8"))
check("Belegter alter Name: Datei bleibt beim neuen Namen", open(os.path.join(dn, "a_b.jpg")).read() == "FOTO-A"
      and open(os.path.join(dn, "a b.jpg")).read() == "ANDERE-DATEI", aus.getvalue())
check("KI-Eintrag zeigt NICHT auf die fremde Datei, bleibt beim richtigen Foto",
      "a b.jpg" not in prot and prot.get("a_b.jpg") == {"subject": ["Hund"]}, prot)
check("Einträge späterer Läufe bleiben erhalten", prot.get("spaeter.jpg") == {"subject": ["Katze"]}, prot)
check("Rückgängig-Protokoll bleibt für einen späteren Versuch", dnb.letztes_log(dn) is not None)
os.remove(os.path.join(dn, "a b.jpg"))
with stumm():
    dnb.zurueck(dn)
prot = json.load(open(pdn, encoding="utf-8"))
check("Nach dem Freimachen: zurückbenannt, Eintrag mitgezogen, späterer Eintrag bleibt",
      open(os.path.join(dn, "a b.jpg")).read() == "FOTO-A" and prot.get("a b.jpg") == {"subject": ["Hund"]}
      and "a_b.jpg" not in prot and "spaeter.jpg" in prot, prot)
check("Danach nichts mehr zurückzunehmen", dnb.letztes_log(dn) is None)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_tag_qualitaet.py
# ====================================================================================================
DATEIEN['test_v26_tag_qualitaet.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft die Verbesserungen aus dem Lauf über einen bereits getaggten Bestand (V26.11.20): Synonyme (Moos,
# Künstliche Intelligenz, Palette, Rohr, Lkw), Regel "Dokument nur für Papier", allgemeine Begriffe weglassen,
# einmaliges Ergänzen in gespeicherten Oberflächen-Einstellungen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

print("1) Synonyme")
b = ft.bereinige_ki_tags(["Moss", "KünstlicheIntelligenz", "Paletten", "Rohre", "LASTWAGEN", "KI", "Münzen"], {})
check("Moss->Moos, KünstlicheIntelligenz->Künstliche Intelligenz, Paletten->Palette, Rohre->Rohr, Lastwagen->LKW",
      b[:5] == ["Moos", "Künstliche Intelligenz", "Palette", "Rohr", "LKW"], b)
check("KI -> Künstliche Intelligenz (ohne Dublette), Münzen -> Münze", b[5:] == ["Münze"], b)
check("Vorhandene Schreibweise hat Vorrang ('Lkw' im Bestand bleibt 'Lkw')",
      ft.bereinige_ki_tags(["Lastwagen", "LKW"], {"lkw": "Lkw"}) == ["Lkw"])

b = ft.bereinige_ki_tags(["Geschäfte", "Werkstücke", "Holzbretter", "Lagerregale", "Werkshalle", "Fahrgäste"], {})
check("Mehrzahl aus dem Lauf vereinheitlicht, Personengruppen bleiben",
      b == ["Geschäft", "Werkstück", "Holzbrett", "Lagerregal", "Werkhalle", "Fahrgäste"], b)
check("Werkhalle + Werkshalle = ein Tag", ft.bereinige_ki_tags(["Werkhalle", "Werkshalle"], {}) == ["Werkhalle"])

print("2) Regel 'Dokument nur für Papier'")
check("Regel in den KI-Regeln", any(r.startswith("'Dokument' nur für") for r in ft.EINGEBAUTE_KI_REGELN))
check("Regel steht im Prompt", "'Dokument' nur für abfotografiertes Papier" in ft.baue_prompt([]))

print("3) Allgemeine Begriffe weglassen")
ft.OBERBEGRIFFE_WEGLASSEN = True
behalten, weg = ft.entferne_oberbegriffe(["LKW", "Erdarbeiten", "Hof", "Fahrzeug"], ["Drainage"])
check("'Fahrzeug' neben 'LKW' weg", weg == ["Fahrzeug"] and behalten == ["LKW", "Erdarbeiten", "Hof"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Fahrzeug", "Erdarbeiten"], ["Lkw"])
check("'Fahrzeug' neben eigenem 'Lkw' weg", weg == ["Fahrzeug"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Rohr", "Rohrleitung", "Hof"], ["Kanalrohr", "Drainage"])
check("'Rohr' (Teil von Kanalrohr) und 'Rohrleitung' (Liste) weg", sorted(weg) == ["Rohr", "Rohrleitung"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Holz", "Motorsäge"], ["Brennholz"])
check("'Holz' neben eigenem 'Brennholz' weg", weg == ["Holz"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Tor", "Hof", "Wiese"], ["Traktor", "Bahnhof"])
check("Kurze Wörter bleiben ('Tor' neben 'Traktor', 'Hof' neben 'Bahnhof')", weg == [], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Fahrzeug", "Straße"], ["Hochzeit"])
check("Ohne genaueren Begriff bleibt 'Fahrzeug'", weg == [], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Tiere", "Hund"], [])
check("'Tiere' neben KI-Tag 'Hund' weg", weg == ["Tiere"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Künstliche Intelligenz", "Intelligenz"], [])
check("Mehrwort-Begriffe werden nicht zerlegt", weg == [], (behalten, weg))
ft.OBERBEGRIFFE_WEGLASSEN = False
check("Abschaltbar", ft.entferne_oberbegriffe(["Lkw", "Fahrzeug"], []) == (["Lkw", "Fahrzeug"], []))
ft.OBERBEGRIFFE_WEGLASSEN = True
check("Ortstags sind nicht betroffen (kommen erst danach dazu): 'Österreich' neben 'Oberösterreich' bleibt",
      ft.vereinige_tags(["Oberösterreich"], ["Österreich"]) == ["Oberösterreich", "Österreich"])

print("4) Oberfläche: gespeicherte Einstellungen werden einmalig ergänzt")
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
tmp = tempfile.mkdtemp()
ft.BIBLIOTHEK_ORDNER = os.path.join(tmp, "Bibliotheken")      # nie in die echte Bibliothek schreiben
pf = os.path.join(tmp, "g.json")
alt_regeln = "\n".join(r for r in ft.EINGEBAUTE_KI_REGELN if not r.startswith("'Dokument'"))
def wirksame_regeln(feld):
    """Regeln, die im Prompt landen: Regel-Bibliothek + Feld 'Eigene Regeln'."""
    ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    ft.PROMPT_REGELN = [z for z in feld.splitlines() if z.strip()]
    try:
        return ft.ki_regeln()
    finally:
        ft.PROMPT_REGELN = []
# gespeicherte Liste wie bei Stand 19: alle damaligen eingebauten Einträge, ohne "grasfeld" (vom Nutzer gelöscht),
# dazu ein eigener Eintrag
spaeter = set().union(*gui.SYNONYME_SEIT.values())
stand19 = [f"{k} = {v}" for k, v in {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}.items()
           if k not in spaeter and k != "grasfeld"] + ["meinwort = Mein Wort"]
json.dump({"TAG_SYNONYME": "\n".join(stand19), "PROMPT_REGELN": alt_regeln, "_synonyme_stand": 19},
          open(pf, "w", encoding="utf-8"))
w = gui.lade_einstellungen(pf)
check("Im Feld bleibt nur der eigene Eintrag", w["TAG_SYNONYME"] == "meinwort = Mein Wort", w["TAG_SYNONYME"][:120])
syn = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[0]
check("Neue Einträge (moss) wirken über die Bibliothek", syn.get("moss") == "Moos")
check("Früher gelöschter Eintrag (grasfeld) ist in der Bibliothek abgeschaltet", "grasfeld" not in syn
      and "# grasfeld = Wiese" in open(os.path.join(ft.BIBLIOTHEK_ORDNER, "de", "Synonyme.txt"), encoding="utf-8").read())
check("Regel 'Dokument' einmalig ergänzt", sum(r.startswith("'Dokument' nur für")
                                                for r in wirksame_regeln(w["PROMPT_REGELN"])) == 1)
ohne_tier = "\n".join(r for r in ft.EINGEBAUTE_KI_REGELN if not r.startswith("Tierarten"))
json.dump({"PROMPT_REGELN": ohne_tier, "_synonyme_stand": 19}, open(pf, "w", encoding="utf-8"))
w = gui.lade_einstellungen(pf)
check("Selbst gelöschte Tierarten-Regel kommt bei Stand 19 nicht wieder",
      not any("Tierarten" in r for r in wirksame_regeln(w["PROMPT_REGELN"])))
json.dump({"PROMPT_REGELN": "Nur meine Regel", "_synonyme_stand": gui.SYNONYME_STAND}, open(pf, "w", encoding="utf-8"))
check("Aktueller Stand: nichts ergänzt", gui.lade_einstellungen(pf)["PROMPT_REGELN"] == "Nur meine Regel")
check("Schalter in der Oberfläche", any(f[0] == "OBERBEGRIFFE_WEGLASSEN" for f in gui.FELDER)
      and gui.STANDARD["OBERBEGRIFFE_WEGLASSEN"] is True)

print("5) Temperatur und gleiches Modell")
check("Standard-Temperatur 0", ft.KI_TEMPERATUR == 0.0 and gui.STANDARD["KI_TEMPERATUR"] in ("0.0", "0"))
json.dump({"KI_TEMPERATUR": "0.2", "_synonyme_stand": 22}, open(pf, "w", encoding="utf-8"))
check("Gespeicherte 0.2 wird einmalig auf 0 gesetzt", gui.lade_einstellungen(pf)["KI_TEMPERATUR"] == gui.STANDARD["KI_TEMPERATUR"])
json.dump({"KI_TEMPERATUR": "0.5", "_synonyme_stand": 22}, open(pf, "w", encoding="utf-8"))
check("Selbst gewählter Wert (0.5) bleibt", gui.lade_einstellungen(pf)["KI_TEMPERATUR"] == "0.5")
json.dump({"KI_TEMPERATUR": "0.2", "_synonyme_stand": gui.SYNONYME_STAND}, open(pf, "w", encoding="utf-8"))
check("Nach der Umstellung bewusst gesetzte 0.2 bleibt", gui.lade_einstellungen(pf)["KI_TEMPERATUR"] == "0.2")
check("Schalter 'gleiches Modell' in der Oberfläche, Standard an",
      any(f[0] == "GLEICHES_MODELL_UEBERSPRINGEN" for f in gui.FELDER) and gui.STANDARD["GLEICHES_MODELL_UEBERSPRINGEN"] is True)
e = ft.endgueltiger_eintrag([], [], {"ki_subject": ["A"], "ki_tagslist": []}, None, "modell-x")
check("Protokoll merkt sich das Modell", e.get("modell") == "modell-x", e)

print("6) Modell: Embedding-Modelle aussortieren, antwortendes Modell vermerken")
NS = types.SimpleNamespace
check("Embedding erkannt", ft.ist_embedding_modell("text-embedding-nomic-embed-text-v1.5")
      and not ft.ist_embedding_modell("qwen3-vl-8b-instruct"))
alt_client = ft.erstelle_client
daten = [NS(id="qwen3-vl-8b-instruct"), NS(id="text-embedding-nomic-embed-text-v1.5"), NS(id="gemma-4-12b")]
ft.erstelle_client = lambda: NS(with_options=lambda **o: NS(models=NS(list=lambda: NS(data=daten))))
check("Modellliste ohne Embedding-Modell", ft.modell_liste() == ["qwen3-vl-8b-instruct", "gemma-4-12b"], ft.modell_liste())
alt_modell = ft.MODELL
ft.MODELL = "text-embedding-nomic-embed-text-v1.5"
try:
    ft.waehle_modell(); fehler = ""
except RuntimeError as ex:
    fehler = str(ex)
check("Gewähltes Embedding-Modell bricht mit klarer Meldung ab", "Embedding-Modell" in fehler, fehler)
ft.MODELL = alt_modell; ft.erstelle_client = alt_client

antwort_json = '{"beschreibung": "Ein Hund auf einer Wiese.", "tags": ["Hund", "Wiese", "Baum"]}'
alt_b64, alt_cl = ft.bild_zu_base64, getattr(ft, "client", None)
ft.bild_zu_base64 = lambda p: "AAAA"
ft.client = NS(chat=NS(completions=NS(create=lambda **k: NS(model="qwen3-vl-8b-instruct", choices=[
    NS(message=NS(content=antwort_json), finish_reason="stop")]))))
ft.analysiere_bild("x.jpg", "text-embedding-nomic-embed-text-v1.5", "Prompt", {})
check("analysiere_bild merkt sich das antwortende Modell", ft.LETZTES_ANTWORT_MODELL == "qwen3-vl-8b-instruct",
      ft.LETZTES_ANTWORT_MODELL)
ft.bild_zu_base64 = alt_b64; ft.client = alt_cl

import io, contextlib
alt_an, alt_vgl, alt_gps = ft.analysiere_bild, ft.NUR_VERGLEICHEN, ft.GPS_ZU_ORT_AUFLOESEN
def ki_mit_anderem_modell(pfad, modell, prompt, vmap):
    ft.LETZTES_ANTWORT_MODELL = "qwen3-vl-8b-instruct"
    return "Ein Hund.", ["Hund", "Wiese", "Baum"]
ft.analysiere_bild = ki_mit_anderem_modell
ft.NUR_VERGLEICHEN = True; ft.GPS_ZU_ORT_AUFLOESEN = False
ft.BILD_ORDNER = tmp; ft.MODELL_ABWEICHUNG_GEMELDET.clear()
kontext = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, "p.json"),
           "alt_csv": {}, "alt_csv_beschr": {}}
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    z1 = ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), {"SourceFile": "a.jpg"}, "text-embedding-x", "P", kontext, 1, 2)
    z2 = ft.verarbeite_bild(os.path.join(tmp, "b.jpg"), {"SourceFile": "b.jpg"}, "text-embedding-x", "P", kontext, 2, 2)
check("CSV vermerkt das antwortende Modell", z1["Modell"] == "qwen3-vl-8b-instruct", z1.get("Modell"))
check("Hinweis nennt gewähltes und antwortendes Modell",
      "Geantwortet hat qwen3-vl-8b-instruct (gewählt: text-embedding-x)" in z1["Hinweis"], z1["Hinweis"])
check("Warnung in der Ausgabe nur einmal je Lauf", puffer.getvalue().count("[Warnung] Gewählt ist") == 1,
      puffer.getvalue()[-300:])
def ki_gleiches_modell(pfad, modell, prompt, vmap):
    ft.LETZTES_ANTWORT_MODELL = modell
    return "Ein Hund.", ["Hund", "Wiese", "Baum"]
ft.analysiere_bild = ki_gleiches_modell
with contextlib.redirect_stdout(io.StringIO()):
    z3 = ft.verarbeite_bild(os.path.join(tmp, "c.jpg"), {"SourceFile": "c.jpg"}, "qwen3-vl-8b-instruct", "P", kontext, 1, 1)
check("Gleiches Modell: kein Hinweis", z3["Modell"] == "qwen3-vl-8b-instruct" and "Geantwortet" not in z3["Hinweis"], z3)
ft.analysiere_bild, ft.NUR_VERGLEICHEN, ft.GPS_ZU_ORT_AUFLOESEN = alt_an, alt_vgl, alt_gps

print("7) Veröffentlichung: Kennung gegenüber OpenStreetMap")
alt_url = ft.PROJEKT_URL
ft.PROJEKT_URL = ""
check("Kennung ohne Projektadresse", ft.programm_kennung() == f"Fotiqueta/{ft.VERSION}", ft.programm_kennung())
ft.PROJEKT_URL = "https://example.org/foto-tagger"
check("Kennung mit Projektadresse", ft.programm_kennung() == f"Fotiqueta/{ft.VERSION} (+https://example.org/foto-tagger)")
ft.PROJEKT_URL = alt_url
check("Quellenangabe OpenStreetMap vorhanden", "© OpenStreetMap-Mitwirkende" in ft.OSM_QUELLENANGABE)
check("Nominatim wird mit der Programmkennung angelegt",
      "Nominatim(user_agent=programm_kennung()" in open(os.path.join(os.path.dirname(SKRIPT), "ft_ort.py"), encoding="utf-8").read())
check("Projektadresse ist eine GitHub-Adresse ohne Mail", ft.PROJEKT_URL.startswith("https://github.com/")
      and "@" not in ft.programm_kennung(), ft.programm_kennung())

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v27_gesichter_tags.py
# ====================================================================================================
DATEIEN['test_v27_gesichter_tags.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 70 (Schlagwörter: Grundformen, feste unerwünschte Wörter, Anlass aus dem Ordner, Kopien, Unerwünschte aus
# vorhandenen Tags, Rechtschreibung) und Schritt 71 (Gesichtserkennung: Rahmen-Umrechnung, Vorschläge, Gruppen,
# Entscheidungen, Schreiben wie digiKam, Fenster „Gesichter“). Modelle werden für die Vorschläge nicht gebraucht
# (künstliche Fingerabdrücke); geschrieben wird mit echtem ExifTool in eigene Testbilder.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, shutil, tempfile, subprocess, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    import numpy as np
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: numpy/Pillow fehlen"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_gesichter as G
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Schritt 70: Grundformen, feste unerwünschte Wörter, Anlass aus dem Ordner")
ft.BESTAND = {"priestern": "Priestern", "lagerregal": "Lagerregal"}
check("'Priester' wird nicht zu 'Priestern' (Dativ)", ft.mehrzahl_im_bestand("Priester") is None)
# Schritt 96: kleines Verb im Bestand ist keine Mehrzahl (Ordner „Waller“: 'Fisch' wurde zu 'fischen')
ft.BESTAND = {"fischen": "fischen", "waller": "waller", "zeitungen": "Zeitungen", "fisch": "Fisch"}
check("'Fisch' wird nicht zum Verb 'fischen' angeglichen", ft.mehrzahl_im_bestand("Fisch") is None)
check("Großgeschriebene Mehrzahl auf -en weiter: 'Zeitung' -> 'Zeitungen'", ft.mehrzahl_im_bestand("Zeitung") == "Zeitungen")
ft.BESTAND = {"fisch": "Fisch"}
check("Verb der KI 'fischen' wird nicht zu 'Fisch'", ft.einzahl_im_bestand("fischen") is None)
check("Mehrzahl der KI 'Fischen' (groß) -> 'Fisch' weiter", ft.einzahl_im_bestand("Fischen") == "Fisch")
ft.BESTAND = {"priestern": "Priestern", "lagerregal": "Lagerregal"}
check("'Lagerregale' -> 'Lagerregal' geht weiter", ft.einzahl_im_bestand("Lagerregale") == "Lagerregal")
ft.BESTAND = {}
weg = ft.unerwuenscht()
check("Verwandtschaft und 'Anlass' sind unerwünscht, 'Familie' nicht",
      {"mutter", "bruder", "oma", "anlass"} <= weg and "familie" not in weg)
# Schritt 133: 'Personen' und 'Berger' (nsfw-caption, Ordner Großglockner) - auch mit eigener Bibliothek
check("'Person', 'Personen' und 'Berger' sind immer unerwünscht",
      {"person", "personen", "berger"} <= weg and {"person", "personen", "berger"} <= set(E.IMMER_UNERWUENSCHT))
check("bereinige_ki_tags lässt 'Personen' und 'Berger' weg, 'Berg' bleibt",
      ft.bereinige_ki_tags(["Berger", "Schnee", "Personen", "Berg", "Holzbank"], {}) == ["Schnee", "Berg", "Holzbank"])
ft.VERWANDTSCHAFT_ERLAUBEN = True
check("Schalter VERWANDTSCHAFT_ERLAUBEN", "mutter" not in ft.unerwuenscht())
ft.VERWANDTSCHAFT_ERLAUBEN = False
check("bereinige_ki_tags lässt 'Mutter' und 'Anlass' weg",
      ft.bereinige_ki_tags(["Kirche", "Mutter", "Anlass", "Kerze"], {}) == ["Kirche", "Kerze"])
basis = tempfile.mkdtemp()
ft.BILD_ORDNER = os.path.join(basis, "Firmung_Max")
ft.ORDNERNAME_AN_KI = True; ft.ANLASS_AUS_ORDNER = True
foto = os.path.join(ft.BILD_ORDNER, "Messe", "a.jpg")
check("Anlässe aus 'Firmung_Max/Messe'", ft.anlaesse_im_ordner(foto) == ["Firmung", "Messe"], ft.anlaesse_im_ordner(foto))
tags, neu = ft.anlass_aus_ordner(["Ausflug", "Kirche", "Fest"], foto)
check("Anlass kommt vorne dazu, 'Ausflug'/'Fest' fallen weg", tags == ["Firmung", "Messe", "Kirche"] and neu, tags)
ft.BILD_ORDNER = os.path.join(basis, "Geburtstagsfeier_Oma_2020")
check("Anlass am Wortanfang ('Geburtstagsfeier')",
      ft.anlaesse_im_ordner(os.path.join(ft.BILD_ORDNER, "x.jpg")) == ["Geburtstag"])
ft.ANLASS_AUS_ORDNER = False
check("Schalter ANLASS_AUS_ORDNER aus", ft.anlass_aus_ordner(["Ausflug"], foto) == (["Ausflug"], ""))
ft.ANLASS_AUS_ORDNER = True

print("2) Schritt 70: Kopien ohne Vorgeschichte, Unerwünschte aus vorhandenen Tags")
meta = {"Subject": ["Priestern", "Mutter", "Kirche"], "Keywords": ["Priestern", "Mutter", "Kirche"],
        "TagsList": ["Priestern", "Mutter", "Kirche", "Personen/Anna Muster"], "RegionName": ["Anna Muster"],
        "HistorySoftwareAgent": ["ExifTool (Fotiqueta)"]}
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}, "ohne_vorgeschichte": True}
ft.MARKER_OHNE_PROTOKOLL_ALS_KI = True; ft.KI_TAGS_ERSETZEN = True
alt = ft.hole_alte_ki(kontext, "a.jpg", meta)
check("Kopie: vorhandene Sach-Tags gelten als frühere KI-Tags (ohne Personen)",
      sorted(alt["subject"]) == ["Kirche", "Mutter", "Priestern"], alt)
plan = ft.plane_tags(meta, ["Priester", "Kirche"], kontext, "a.jpg")
check("Kopie: alte KI-Tags werden ersetzt, Person bleibt",
      "Priestern" not in plan["subject"] and "Priester" in plan["subject"] and "Anna Muster" not in plan["entfernt"],
      plan)
kontext["ohne_vorgeschichte"] = False
check("Mit Vorgeschichte (Berichte da): nichts als KI-Tag erkannt", ft.hole_alte_ki(kontext, "a.jpg", meta)["subject"] == [])
ft.UNERWUENSCHTE_AUS_VORHANDENEN = True
ft.DIGIKAM_TAGSLIST_ERGAENZEN = False
plan = ft.plane_tags(meta, ["Kirche"], kontext, "a.jpg")
check("Unerwünschte aus vorhandenen Tags: 'Mutter' weg (Subject und TagsList), Person bleibt",
      "Mutter" not in plan["subject"] and plan["tagslist"] is not None and "Mutter" not in plan["tagslist"]
      and "Personen/Anna Muster" in plan["tagslist"], plan)
# Schritt 133: 'Personen' als Sach-Tag fällt weg, der digiKam-Zweig „Personen/…“ bleibt
meta_p = {"Subject": ["Personen", "Berger", "Kirche", "Anna Muster"], "Keywords": ["Personen", "Berger", "Kirche"],
          "TagsList": ["Personen", "Personen/Anna Muster", "Berger", "Kirche"], "RegionName": ["Anna Muster"]}
plan = ft.plane_tags(meta_p, ["Kirche"], kontext, "b.jpg")
check("Unerwünschte aus vorhandenen: 'Personen'/'Berger' weg, Person und Zweig „Personen/…“ bleiben",
      "Personen" not in plan["subject"] and "Berger" not in plan["subject"] and "Anna Muster" in plan["subject"]
      and plan["tagslist"] is not None and "Personen/Anna Muster" in plan["tagslist"]
      and "Berger" not in plan["tagslist"], plan)
ft.UNERWUENSCHTE_AUS_VORHANDENEN = False; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True

print("3) Schritt 70: Rechtschreibung (Windows-Prüfung)")
ft.RECHTSCHREIBPRUEFUNG = True
tags, hinweis = ft.pruefe_tags(["Getränkbecher", "Kirche"], "Jugendliche halten Getränkebecher.", set())
if ft.ist_richtig("Kirche") is None:
    print("  (Windows-Rechtschreibprüfung nicht verfügbar - Teil übersprungen)")
    check("Ohne Prüfung bleiben die Tags unverändert", tags == ["Getränkbecher", "Kirche"])
else:
    check("'Getränkbecher' -> 'Getränkebecher' (steht so in der Beschreibung)",
          tags == ["Getränkebecher", "Kirche"] and "Rechtschreibung" in hinweis, (tags, hinweis))
    tags, hinweis = ft.pruefe_tags(["Firibekleidung", "Kirche"], "", set())
    check("Unbekanntes Wort nur als Hinweis (nicht weggelassen)", "Firibekleidung" in tags and "Unbekannt" in hinweis)
    ft.UNBEKANNTE_TAGS_WEGLASSEN = True
    tags, _ = ft.pruefe_tags(["Firibekleidung", "Kirche"], "", set())
    check("Mit UNBEKANNTE_TAGS_WEGLASSEN fällt es weg", tags == ["Kirche"], tags)
    ft.UNBEKANNTE_TAGS_WEGLASSEN = False
    check("Bekannte Wörter werden nicht geprüft", ft.pruefe_tags(["Xyzfantasie"], "", {"xyzfantasie"})[0] == ["Xyzfantasie"])

print("4) Schritt 71: Rahmen-Umrechnung, Maskierung, Mindestbreite")
for o in (1, 3, 6, 8):
    b = np.array([120.0, 40.0, 50.0, 70.0])
    zur = G.mwg_zu_box(G.box_zu_mwg(b, 1000, 750, o), 1000, 750, o)
    check(f"Rahmen hin und zurück (Drehung {o})", np.allclose(zur, b, atol=0.1), zur)
check("Drehung 6: Rahmen bezieht sich auf das UNgedrehte Bild",
      G.box_zu_mwg(np.array([0, 0, 100, 200]), 1000, 2000, 6) == {"X": 0.05, "Y": 0.95, "W": 0.1, "H": 0.1},
      G.box_zu_mwg(np.array([0, 0, 100, 200]), 1000, 2000, 6))
check("ExifTool-Struktur: Komma, ], }, | maskiert", G._struktur("A, B]}|C") == "A|, B|]|}||C")
ft.GESICHT_MIN_PX = 80
check("Mindestbreite: 80 ab 1.600 px, kleine Bilder anteilig, nie unter 40",
      (G.mindestbreite(4000), G.mindestbreite(800), G.mindestbreite(300)) == (80, 40.0, 40.0))

print("5) Schritt 71: Vorschläge, Gruppen, Regel „ein Name je Foto“, Entscheidungen")
os.environ["APPDATA"] = tempfile.mkdtemp()
rng = np.random.default_rng(7)
def einheit(v):
    return (v / np.linalg.norm(v)).astype(np.float32)
basis_vek = {n: einheit(rng.normal(size=128)) for n in ("Anna", "Bert", "Clara", "Fremd")}
def gesicht(n, rausch=0.6):
    """Künstlicher Fingerabdruck: Grundvektor der Person + Rauschen (zwei Gesichter derselben Person ~0,7 ähnlich)."""
    return einheit(basis_vek[n] + rausch * rng.normal(size=128) / np.sqrt(128))
samml = {"v": [], "name": [], "pfad": [], "stand": {}}
for n in ("Anna", "Bert", "Clara"):
    for i in range(6):
        samml["v"].append(gesicht(n)); samml["name"].append(n); samml["pfad"].append(f"X:\\alt\\{n}{i}.jpg")
G.speichere_sammlung(samml)
ordner = tempfile.mkdtemp()
od = G.OrdnerDaten(ordner)
def neu(rel, n, breite=300, schaerfe=400, vorh=""):
    i = od.naechste_id; od.naechste_id += 1
    od.g[i] = {"rel": rel, "v": gesicht(n), "box": np.array([10 + 50 * len(od.g), 10, 40, 40], np.float32),
               "breite": breite, "schaerfe": schaerfe, "lang": 4000.0, "name": vorh, "groesse": (800, 600)}
    od.fotos.setdefault(rel, {"mtime": 0, "ids": []})["ids"].append(i)
    Image.new("RGB", (60, 60), (200, 150, 120)).save(od.ausschnitt_pfad(i))
    return i
a1, b1 = neu("f1.jpg", "Anna"), neu("f1.jpg", "Bert")
a2, x2 = neu("f2.jpg", "Anna"), neu("f2.jpg", "Fremd")
x3 = neu("f3.jpg", "Fremd")
a4a, a4b = neu("f4.jpg", "Anna"), neu("f4.jpg", "Anna")            # zweimal „Anna“ auf einem Foto
klein = neu("f5.jpg", "Clara", breite=50)
v5 = neu("f6.jpg", "Clara", vorh="Bert")                           # digiKam sagt Bert, sieht aber aus wie Clara
od.speichere()
vs = G.Vorschlaege(od)
k = vs.pos
check("Vorschlag Anna (sicher) und Bert", (vs.p1[k[a1]], vs.stufe(k[a1]), vs.p1[k[b1]]) == ("Anna", "hoch", "Bert"),
      (vs.p1[k[a1]], vs.stufe(k[a1])))
check("Regel „ein Name je Foto“: zweites Anna-Gesicht bekommt nicht auch Anna",
      [vs.p1[k[a4a]], vs.p1[k[a4b]]].count("Anna") == 1, (vs.p1[k[a4a]], vs.p1[k[a4b]]))
check("Zu kleines Gesicht ist ausgeblendet", vs.status(k[klein]) == "ausgeblendet")
gr = {s[0]: (t, ks) for s, t, ks in vs.gruppen()}
check("Unbekannte gleicher Person in einer Gruppe „Unbekannt 1“", sorted(gr["u"][1]) == sorted([k[x2], k[x3]]), gr.get("u"))
check("Vorhandener digiKam-Name im Verdacht: Gruppe „Prüfen“", k[v5] in gr["pruefen"][1], gr["pruefen"])
vs.setze([k[x2], k[x3]], "name", "Neu Person")
check("Neuer Name gilt sofort als Vorschlag-Grundlage", "Neu Person" in vs.personen())
vs.setze([k[b1]], "ignoriert")
check("Entscheidungen werden gespeichert", json.load(open(od.entsch_datei, encoding="utf-8"))["entsch"])
check("Rückgängig nimmt die letzte Entscheidung zurück", vs.rueckgaengig() and vs.status(k[b1]) is None)
n_offen, n_fotos = vs.offen_zahl()
check("Offen-Zahl ohne ausgeblendete/vorhandene", n_offen == 5 and n_fotos == 3, (n_offen, n_fotos))
od2 = G.OrdnerDaten(ordner)
check("Gesichter und Entscheidungen überstehen Neustart", len(od2.g) == len(od.g) and od2.entsch == od.entsch)

print("6) Schritt 71: Schreiben wie digiKam (echtes ExifTool)")
et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
if not os.path.isfile(et) and not shutil.which(et):
    print("  (ExifTool nicht gefunden - Teil übersprungen)")
else:
    ft.EXIFTOOL = et
    bilder = tempfile.mkdtemp()
    for n in ("s1.jpg", "s2.jpg"):
        Image.new("RGB", (800, 600), (90, 120, 160)).save(os.path.join(bilder, n))
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Urlaub", "-XMP:Subject=Urlaub",
                    "-IPTC:Keywords=Urlaub", os.path.join(bilder, "s1.jpg")], check=True)
    ft.SICHERUNG_ERSTELLEN = True; ft.SICHERUNG_ORDNER = tempfile.mkdtemp(); ft.BILD_ORDNER = bilder
    ft.PERSONEN_ELTERNTAG = "Personen"
    odw = G.OrdnerDaten(bilder)
    for rel, n, box in (("s1.jpg", "Anna", [100, 100, 80, 100]), ("s2.jpg", "Bert, Jr.", [300, 200, 60, 80])):
        i = odw.naechste_id; odw.naechste_id += 1
        odw.g[i] = {"rel": rel, "v": gesicht("Anna"), "box": np.array(box, np.float32), "breite": 200, "schaerfe": 300,
                    "lang": 800.0, "name": "", "groesse": (800, 600)}
        odw.fotos[rel] = {"mtime": 0, "ids": [i]}
        odw.entsch[i] = {"a": "name", "n": n}
    vsw = G.Vorschlaege(odw)
    with contextlib.redirect_stdout(io.StringIO()):
        ok_, fehler_ = G.schreibe_namen(odw, vsw)
    check("Zwei Fotos geschrieben, keine Fehler", (ok_, fehler_) == (2, 0), (ok_, fehler_))

    def lies(n):
        return json.loads(subprocess.run([et, "-j", "-n", "-struct", "-RegionInfo", "-RegionInfoMP", "-TagsList",
                                          "-HierarchicalSubject", "-LastKeywordXMP", "-CatalogSets", "-Subject",
                                          "-Keywords", os.path.join(bilder, n)], capture_output=True).stdout)[0]
    m1, m2 = lies("s1.jpg"), lies("s2.jpg")
    r1 = m1["RegionInfo"]["RegionList"][0]
    check("MWG-Gesichtsbereich mit Name, Typ und Position", r1["Name"] == "Anna" and r1["Type"] == "Face"
          and abs(r1["Area"]["X"] - 0.175) < 0.001 and abs(r1["Area"]["W"] - 0.1) < 0.001, r1)
    check("Microsoft-Gesichtsbereich", m1["RegionInfoMP"]["Regions"][0]["PersonDisplayName"] == "Anna")
    check("Personen-Tags wie digiKam, eigene Tags bleiben",
          "Personen/Anna" in m1["TagsList"] and "Urlaub" in m1["TagsList"]
          and "Personen|Anna" in m1["HierarchicalSubject"] and "Anna" in m1["Subject"] and "Anna" in m1["Keywords"]
          and "Personen/Anna" in m1["LastKeywordXMP"] and "Personen|Anna" in m1["CatalogSets"], m1)
    check("Komma im Namen bleibt erhalten", m2["RegionInfo"]["RegionList"][0]["Name"] == "Bert, Jr.", m2)
    check("Geschriebene Namen gelten danach als „vorhanden“, Entscheidungen leer",
          not odw.entsch and sorted(g["name"] for g in odw.g.values()) == ["Anna", "Bert, Jr."])
    check("Lernsammlung um die geschriebenen Gesichter ergänzt", "Bert, Jr." in set(G.lade_sammlung()["name"]))
    laeufe = os.path.join(ft.SICHERUNG_ORDNER, "Laeufe")
    check("Lauf-Sicherung angelegt (rückgängig im Reiter „Sicherungen“)",
          os.path.isdir(laeufe) and any(os.listdir(laeufe)))
    # Korrektur: vorhandenen Namen ändern -> alter Personen-Tag weg
    i = next(iter(odw.fotos["s1.jpg"]["ids"]))
    odw.entsch[i] = {"a": "name", "n": "Clara"}
    with contextlib.redirect_stdout(io.StringIO()):
        G.schreibe_namen(odw, G.Vorschlaege(odw))
    m1 = lies("s1.jpg")
    namen = [r["Name"] for r in m1["RegionInfo"]["RegionList"]]
    check("Korrektur: derselbe Rahmen heißt jetzt Clara, kein doppelter Rahmen", namen == ["Clara"], namen)
    check("Korrektur: 'Personen/Anna' und 'Anna' entfernt, 'Personen/Clara' da",
          "Personen/Anna" not in m1["TagsList"] and "Anna" not in m1["Subject"] and "Personen/Clara" in m1["TagsList"],
          m1)

    print("6b) Schritt 107: Sicherung beim Schreiben von Namen")
    import ft_exiftool as X
    echt_run = X.run_exiftool

    def neue_entsch(rel, name):
        odw.entsch[next(iter(odw.fotos[rel]["ids"]))] = {"a": "name", "n": name}

    def laeufe_liste():
        return sorted(os.listdir(laeufe)) if os.path.isdir(laeufe) else []

    def neuer_lauf(vorher):
        neu_l = [l for l in laeufe_liste() if l not in vorher]
        if len(neu_l) != 1:
            return None, [], {}
        lauf = os.path.join(laeufe, neu_l[0])
        zl = [json.loads(z) for z in open(os.path.join(lauf, "lauf.jsonl"), encoding="utf-8") if z.strip()]
        return lauf, zl, json.load(open(os.path.join(lauf, "lauf.json"), encoding="utf-8"))

    def schreiben_mit(attrappe=None):
        if attrappe:
            X.run_exiftool = attrappe
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return G.schreibe_namen(odw, G.Vorschlaege(odw))
        finally:
            X.run_exiftool = echt_run

    # (1) Modus „Nur analysieren“ im Reiter „Fotos taggen“ verhinderte die Lauf-Sicherung, geschrieben wurde trotzdem
    vorher = laeufe_liste()
    ft.NUR_ANALYSIEREN = True
    neue_entsch("s2.jpg", "Dora")
    try:
        ok_, fehler_ = schreiben_mit()
    finally:
        ft.NUR_ANALYSIEREN = False
    lauf, zl, kopf = neuer_lauf(vorher)
    check("Modus „Nur analysieren“: Namen trotzdem MIT Lauf-Sicherung geschrieben",
          (ok_, fehler_) == (1, 0) and lauf and len(zl) == 1, (ok_, fehler_, zl))
    ft.NUR_VERGLEICHEN = True
    vorher = laeufe_liste()
    neue_entsch("s2.jpg", "Dora Zwei")
    try:
        ok_, fehler_ = schreiben_mit()
    finally:
        ft.NUR_VERGLEICHEN = False
    check("Vergleichsmodus: ebenfalls mit Lauf-Sicherung", (ok_, fehler_) == (1, 0) and neuer_lauf(vorher)[0])

    # (2a + 2c) Zeitlimit beim Schreiben: Sicherung bleibt, „_exiftool_tmp“ wird aufgeräumt
    def haengt(args, timeout=None):
        if args and args[0] == "-j":                  # Lesen klappt
            return echt_run(args, timeout=timeout)
        open(args[-1] + "_exiftool_tmp", "wb").close()
        raise X.ExifToolZeitueberschreitung("Test: Zeitlimit")
    vorher = laeufe_liste()
    neue_entsch("s2.jpg", "Emil")
    ok_, fehler_ = schreiben_mit(haengt)
    lauf, zl, kopf = neuer_lauf(vorher)
    check("Zeitlimit beim Schreiben: Fehler gezählt, Sicherung bleibt (nicht verworfen)",
          fehler_ == 1 and lauf and len(zl) == 1 and not zl[0].get("verworfen")
          and os.path.isfile(os.path.join(lauf, zl[0]["sicherung"])) and kopf.get("anzahl") == 1, (fehler_, zl, kopf))
    check("Herkunft „Gesichter zuordnen“ im Kopf (Spalte „Art“, Schritt 161)", kopf.get("art") == ft.ART_GESICHTER, kopf)
    check("Zeitlimit: halbe Zwischendatei „_exiftool_tmp“ aufgeräumt",
          not os.path.exists(os.path.join(bilder, "s2.jpg_exiftool_tmp")))

    # (2b) Fehler schon beim Lesen des 2. Fotos: kein „verworfen“-Eintrag, Anzahl stimmt
    def s2_kaputt(args, timeout=None):
        if str(args[-1]).endswith("s2.jpg"):
            raise OSError("Test: Lesen gescheitert")
        return echt_run(args, timeout=timeout)
    vorher = laeufe_liste()
    neue_entsch("s1.jpg", "Anna")                      # s2 hat noch „Emil“ offen
    ok_, fehler_ = schreiben_mit(s2_kaputt)
    lauf, zl, kopf = neuer_lauf(vorher)
    check("Lesefehler beim 2. Foto: nur das 1. gesichert, kein „verworfen“, Anzahl 1",
          (ok_, fehler_) == (1, 1) and lauf and len(zl) == 1 and not any(z.get("verworfen") for z in zl)
          and kopf.get("anzahl") == 1, (ok_, fehler_, zl, kopf))

    # (2d) Sicherung an, aber kein Sicherungsordner: „…_original“ neben dem Foto (wie beim Taggen)
    ordner_alt, ft.SICHERUNG_ORDNER = ft.SICHERUNG_ORDNER, ""
    try:
        ok_, fehler_ = schreiben_mit()                 # schreibt das offene „Emil“ in s2
    finally:
        ft.SICHERUNG_ORDNER = ordner_alt
    check("Ohne Sicherungsordner: „s2.jpg_original“ neben dem Foto",
          (ok_, fehler_) == (1, 0) and os.path.isfile(os.path.join(bilder, "s2.jpg_original")), (ok_, fehler_))

print("7) Schritt 71: Fenster „Gesichter“")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    root = None
    print(f"  (kein Fenster möglich: {e} - Teil übersprungen)")
if root:
    import Fotiqueta as gui
    app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
    app.vars["BILD_ORDNER"].set(ordner)
    ft.BILD_ORDNER = ordner
    for d in ("f1.jpg", "f2.jpg", "f3.jpg", "f4.jpg", "f5.jpg", "f6.jpg"):
        Image.new("RGB", (800, 600), (100, 100, 100)).save(os.path.join(ordner, d))
    f = gui.GesichterFenster(app, G.OrdnerDaten(ordner))
    root.update()
    titel = [t for s, t, ks in f.gruppen_liste if ks]
    check("Fenster zeigt Gruppen (Vorschläge, Prüfen, Bestätigt …)", "Anna" in titel and "Prüfen" in titel, titel)
    f.oeffne_gruppe(("v", "Anna")); f.alle_markieren()
    check("Knopf nennt den Namen", f.knoepfe["ok"][0].cget("text").startswith("Bestätigen: Anna"),
          f.knoepfe["ok"][0].cget("text"))
    f.aktion("ok")
    check("Bestätigt + Schreiben-Knopf zählt", "In Fotos schreiben (" in f.b_schreiben.cget("text")
          and len(f.vs.zu_schreiben()) >= 3, f.b_schreiben.cget("text"))
    check("Rückgängig-Knopf beschreibt die Aktion", "Anna bestätigt" in f.b_zurueck.cget("text"))
    f.rueckgaengig()
    check("Rückgängig im Fenster", "Anna bestätigt" not in f.b_zurueck.cget("text"))
    check("Schritt 119: sichtbarer Knopf „Schließen“ (mit derselben Rückfrage wie das Fensterkreuz)",
          f.b_schliessen.cget("text") == "Schließen" and f.b_schliessen.winfo_manager() == "pack")

    # Schritt 109: eigener Stopp-Knopf im Reiter „Gesichter“ (dort gibt es seit Schritt 98 keine Startleiste)
    import time as _t
    _sk = app.gesichter_stopp_knopf
    check("Reiter „Gesichter“: Stopp-Knopf vorhanden, ohne Aufgabe gesperrt und ausgeblendet (27.11.2026)",
          str(_sk.cget("state")) == "disabled" and not _sk.winfo_manager())
    def _bis_gestoppt():
        while not ft.ABBRUCH_ANGEFORDERT:
            _t.sleep(0.02)
    app._gesichter_aufgabe(_bis_gestoppt, "Test-Aufgabe")
    root.update()
    check("Während Lernen/Suchen sichtbar und bedienbar", str(_sk.cget("state")) == "normal" and _sk.winfo_manager())
    _sk.invoke()
    for _ in range(300):
        root.update(); _t.sleep(0.02)
        if not app.lauf.laeuft() and "Fertig" in app.fortschritt_text.cget("text"):
            break
    check("Stopp-Knopf hält die Aufgabe an und ist danach wieder gesperrt",
          not app.lauf.laeuft() and str(_sk.cget("state")) == "disabled" and not _sk.winfo_manager(),
          app.fortschritt_text.cget("text"))
    ft.ABBRUCH_ANGEFORDERT = False

    # Schritt 135: Gesichter auch im Vergleichsmodus (eigenes Häkchen, nie bei „Nur analysieren“)
    _alt135 = (ft.GESICHTER_IM_LAUF, ft.GESICHTER_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN)
    try:
        check("Standard: im Vergleichsmodus aus", _alt135[1] is False, _alt135[1])
        ft.GESICHTER_IM_LAUF, ft.NUR_ANALYSIEREN = True, False
        ft.NUR_VERGLEICHEN, ft.GESICHTER_IM_VERGLEICH = False, False
        check("Normaler Durchlauf: Gesichter werden gesucht", ft.gesichter_im_lauf_suchen())
        ft.NUR_VERGLEICHEN = True
        check("Vergleichsmodus ohne neues Häkchen: keine Suche (wie bisher)", not ft.gesichter_im_lauf_suchen())
        ft.GESICHTER_IM_VERGLEICH = True
        check("Vergleichsmodus mit „auch im Vergleichsmodus“: Suche", ft.gesichter_im_lauf_suchen())
        ft.NUR_ANALYSIEREN = True
        check("„Nur analysieren“: nie", not ft.gesichter_im_lauf_suchen())
        ft.NUR_ANALYSIEREN, ft.GESICHTER_IM_LAUF = False, False
        check("Hauptschalter aus: auch im Vergleich keine Suche", not ft.gesichter_im_lauf_suchen())
        check("Feld „auch im Vergleichsmodus“ im Reiter „Gesichter“",
              any(f[0] == "GESICHTER_IM_VERGLEICH" and f[4] == "Gesichter" for f in gui.FELDER)
              and "GESICHTER_IM_VERGLEICH" in app.vars)
    finally:
        ft.GESICHTER_IM_LAUF, ft.GESICHTER_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = _alt135

    # Schritt 110: Start-Rückfrage sagt, ob Gesichter mitgesucht werden
    _alt_gl, _alt_vf = ft.GESICHTER_IM_LAUF, G.verfuegbar
    try:
        ft.GESICHTER_IM_LAUF = False
        check("Start-Rückfrage: Gesichter aus", gui.gesichter_hinweis_start() == "Gesichter: werden nicht mitgesucht")
        ft.GESICHTER_IM_LAUF = True
        G.verfuegbar = lambda: (True, "")
        check("Start-Rückfrage: Gesichter werden mitgesucht, Namen erst nach Bestätigen",
              "mitgesucht" in gui.gesichter_hinweis_start() and "bestätigen" in gui.gesichter_hinweis_start())
        G.verfuegbar = lambda: (False, "Modell fehlt")
        check("Start-Rückfrage: nicht verfügbar mit Grund", "nicht verfügbar (Modell fehlt)" in gui.gesichter_hinweis_start())
    finally:
        ft.GESICHTER_IM_LAUF, G.verfuegbar = _alt_gl, _alt_vf

    # Schritt 87: im Dialog „Name zuweisen“ einen NEUEN Namen eintippen und mit Enter zuweisen
    def tippe(text):
        def los():
            dlg = [w for w in f.fenster.winfo_children() if isinstance(w, tk.Toplevel)
                   and w.title() == "Name zuweisen"]
            if not dlg:
                return root.after(50, los)
            ein = [w for w in dlg[0].winfo_children()[2].winfo_children() if w.winfo_class() == "TEntry"][0]
            ein.delete(0, "end"); ein.insert(0, text); root.update()
            ein.event_generate("<Return>")
        root.after(100, los)
    _k = f.vs.ids[:1] if hasattr(f.vs, "ids") else []
    tippe("  Neue   Person ")
    check("Neuer Name per Enter (Leerzeichen bereinigt)", f.namen_waehlen(_k) == "Neue Person")
    tippe("anna")
    check("Genau so geschriebene Person wird genommen (Groß-/Kleinschreibung egal)", f.namen_waehlen(_k) == "Anna")
    # Schritt 97: Knöpfe „Neu zuweisen“/„Zuweisen“ bleiben auch bei langem Namen ganz sichtbar
    _gemessen = []
    def messe():
        dlg = [w for w in f.fenster.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Name zuweisen"]
        if not dlg:
            return root.after(50, messe)
        ein = [w for w in dlg[0].winfo_children()[2].winfo_children() if w.winfo_class() == "TEntry"][0]
        ein.delete(0, "end"); ein.insert(0, "alter Mann mit Anna am Ufer beim Fischen " * 2); root.update()
        def alle(w):
            for c in w.winfo_children():
                yield c
                yield from alle(c)
        for b in alle(dlg[0]):
            if b.winfo_class() == "TButton" and b.winfo_ismapped():
                z = b.master
                _gemessen.append((b.cget("text"), b.winfo_width() >= b.winfo_reqwidth()
                                  and b.winfo_x() + b.winfo_width() <= z.winfo_width()))
        dlg[0].destroy()
    root.after(100, messe)
    f.namen_waehlen(_k)
    check("Langer Name: „Neu zuweisen“ und „Zuweisen“ ganz sichtbar",
          _gemessen and all(ok for _, ok in _gemessen) and any(t.startswith("Neu zuweisen") for t, _ in _gemessen), _gemessen)

    # Schritt 88: Schließen mit bestätigten, noch nicht geschriebenen Namen - Rückfrage in beide Richtungen
    _alt_wk, _fragen, _antwort = gui.waehle_knopf, [], ["spaeter"]
    gui.waehle_knopf = lambda eltern, text, *a, **k: (_fragen.append(text), _antwort[0])[1]
    try:
        f.oeffne_gruppe(("v", "Anna")); f.alle_markieren(); f.aktion("ok")
        _offen = len(f.vs.zu_schreiben())
        _antwort[0] = None; f.schliessen()
        check("Fenster schließen + Abbrechen: Rückfrage, Fenster bleibt offen",
              _offen > 0 and len(_fragen) == 1 and "NICHT in den Fotos" in _fragen[0] and f.fenster.winfo_exists())
        _geschrieben = []
        f.schreiben = lambda bestaetigt=False, danach_schliessen=False: (_geschrieben.append(
            (bestaetigt, danach_schliessen)), True)[1]
        _antwort[0] = "schreiben"; f.schliessen()
        check("„Jetzt schreiben“: schreibt ohne zweite Rückfrage und schließt danach", _geschrieben == [(True, True)])
        _antwort[0] = "spaeter"; f.schliessen()
        check("„Später“: Fenster zu, Entscheidungen bleiben gespeichert", not f.fenster.winfo_exists()
              and len(gui.GesichterFenster(app, G.OrdnerDaten(ordner)).vs.zu_schreiben()) == _offen)
        f2 = app.gesichter_fenster = gui.GesichterFenster(app, G.OrdnerDaten(ordner)); root.update()
        _antwort[0] = None; _fragen.clear()
        app.beim_schliessen()
        check("Fotiqueta schließen + Abbrechen: Rückfrage, Programm bleibt offen",
              len(_fragen) == 1 and "Fotiqueta" in _fragen[0] and root.winfo_exists() and f2.fenster.winfo_exists())
        f2.schreiben = lambda bestaetigt=False, danach_schliessen=False: True
        _antwort[0] = "schreiben"; app.beim_schliessen()
        check("Fotiqueta schließen + „Jetzt schreiben“: schließt erst nach dem Schreiben",
              app.schliessen_nach_ende and root.winfo_exists())
        app.schliessen_nach_ende = False
        f2.vs.rueckgaengig(); f2.fenster.destroy()
    finally:
        gui.waehle_knopf = _alt_wk
    for _w in root.winfo_children():
        if isinstance(_w, tk.Toplevel):
            _w.destroy()
    root.destroy()

print("8) Schritt 72: Befunde aus vier Code-Analysen")
import dateinamen_bereinigen as db
ordner = tempfile.mkdtemp()
for n in ("a (1).jpg", "b (1).jpg"):
    Image.new("RGB", (20, 20)).save(os.path.join(ordner, n))
with open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), "w", encoding="utf-8") as f:
    json.dump({"a (1).jpg": {"subject": ["Hund"], "tagslist": []}, "b (1).jpg": {"subject": ["Katze"], "tagslist": []}}, f)
aus = io.StringIO()
with contextlib.redirect_stdout(aus):
    db.los(ordner)                                    # noch kein Plan
check("los() ohne Plan: Meldung statt Absturz", "Kein Plan vorhanden" in aus.getvalue(), aus.getvalue())
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(ordner); db.los(ordner)
check("Umbenannt", sorted(x for x in os.listdir(ordner) if x.endswith(".jpg")) == ["a.jpg", "b.jpg"])
echt_rename = os.rename
def gesperrt(quelle, ziel):
    if os.path.basename(quelle) == "b.jpg":
        raise PermissionError("Datei gesperrt (Test)")
    return echt_rename(quelle, ziel)
os.rename = gesperrt
aus = io.StringIO()
try:
    with contextlib.redirect_stdout(aus):
        db.zurueck(ordner)
finally:
    os.rename = echt_rename
with open(os.path.join(ordner, "Fotiqueta_KI_Tags.json"), encoding="utf-8") as f:
    prot = json.load(f)
check("zurueck(): gesperrte Datei bricht nicht alles ab", os.path.exists(os.path.join(ordner, "a (1).jpg"))
      and os.path.exists(os.path.join(ordner, "b.jpg")), os.listdir(ordner))
check("zurueck(): KI-Protokoll für die zurückbenannte Datei umgestellt, gesperrte bleibt beim neuen Namen",
      "a (1).jpg" in prot and "b.jpg" in prot, prot)
with contextlib.redirect_stdout(io.StringIO()):
    db.zurueck(ordner)                                 # zweiter Versuch, jetzt frei
check("zurueck(): zweiter Versuch holt die übersprungene Datei nach",
      os.path.exists(os.path.join(ordner, "b (1).jpg")), os.listdir(ordner))
check("Konfliktmarker nicht gierig", db.SYNC_KONFLIKT.sub("", "Foo (# a #) bar (# b #)") == "Foo bar")
check("„(1).jpg“ wird nicht zu „.jpg“", db.neuer_basisname("(1)")[0] == "(1)")
ft.PERSONEN_ELTERNTAG = "Contacts"
check("Eingestellter Personen-Zweig gilt in der Tag-Logik",
      ft.personennamen_von({"TagsList": ["Contacts/Max Muster", "Urlaub"]}) == {"max muster"})
check("… und die üblichen Zweige weiterhin", ft.ist_personen_zweig("People") and not ft.ist_personen_zweig("Urlaub"))
ft.PERSONEN_ELTERNTAG = "Personen"
import Fotiqueta as gui
kaputt = os.path.join(tempfile.mkdtemp(), "gui_einstellungen.json")
with open(kaputt, "w", encoding="utf-8") as f:
    f.write("{ kaputt")
werte = gui.lade_einstellungen(kaputt)
kopien = [d for d in os.listdir(os.path.dirname(kaputt)) if "_defekt_" in d]
check("Beschädigte Einstellungen: Standardwerte, Meldung und aufbewahrte Kopie",
      werte == gui.STANDARD and "nicht gelesen" in gui.LADE_FEHLER and len(kopien) == 1, (gui.LADE_FEHLER, kopien))
check("Fehlende Einstellungsdatei (erster Start): keine Meldung",
      gui.lade_einstellungen(kaputt + ".fehlt") == gui.STANDARD and gui.LADE_FEHLER == "")
import ft_exiftool
echt_remove = os.remove
os.remove = lambda p: (_ for _ in ()).throw(PermissionError("gesperrt (Test)"))
try:
    try:
        ft_exiftool.run_exiftool(["-ver"])
        stoert = False
    except PermissionError:
        stoert = True
    except Exception:
        stoert = False                                 # ExifTool fehlt o. ä. - darum geht es hier nicht
finally:
    os.remove = echt_remove
check("run_exiftool: Aufräumen der Hilfsdatei verdeckt nichts", not stoert)

print("9) Schritt 79: Bibliothek „Bekannte Wörter“, Rechtschreibung am Laufende")
import ft_bibliotheken, ft_rechtschreibung
bib = tempfile.mkdtemp()
_syn, _unerw, _info = ft_bibliotheken.lade_bibliotheken(bib)
bek = os.path.join(bib, "de", "Bekannte_Woerter.txt")          # Schritt 236: Ordner je Tag-Sprache
check("Bibliothek „Bekannte_Woerter.txt“ wird angelegt (anfangs leer)",
      os.path.isfile(bek) and _info["bekannt"] == 0 and ft_bibliotheken.bekannte_woerter() == set(), _info)
with open(bek, "a", encoding="utf-8") as f:
    f.write("Huracan\nXyzfantasie, Firibekleidung\n# Abgeschaltet\n")
_syn, _unerw, _info = ft_bibliotheken.lade_bibliotheken(bib)
check("Eingetragene Wörter gelten als bekannt (klein, auch mit Komma)",
      ft_bibliotheken.bekannte_woerter() == {"huracan", "xyzfantasie", "firibekleidung"} and _info["bekannt"] == 3,
      ft_bibliotheken.bekannte_woerter())
check("Bekannte Wörter sind keine Synonyme/unerwünschten Wörter", "huracan" not in _syn and "huracan" not in _unerw)
if ft.ist_richtig("Kirche") is not None:
    _t, _h = ft.pruefe_tags(["Firibekleidung", "Kirche"], "", ft_bibliotheken.bekannte_woerter())
    check("Wort aus der Bibliothek wird nicht mehr gemeldet", _t == ["Firibekleidung", "Kirche"] and not _h, (_t, _h))
ft_bibliotheken.lade_bibliotheken("")                 # zurück auf die eingebauten Listen
_z = ft_rechtschreibung.zusammenfassung(["Rechtschreibung: Getränkbecher -> Getränkebecher",
                                         "Unbekanntes Wort: Firibekleidung; Rechtschreibung: Getränkbecher -> Getränkebecher",
                                         "zu dunkel", "", None, "Unbekanntes Wort: Firibekleidung, Huracan"])
check("Zusammenfassung zählt Korrekturen und unbekannte Wörter",
      _z.startswith("Rechtschreibung: 2 Tags korrigiert (Getränkbecher -> Getränkebecher (2x))")
      and "2 unbekannte Wörter: Firibekleidung (2x), Huracan" in _z
      and "Bekannte_Woerter.txt" in _z, _z)
check("Ohne Befunde keine Zeile", ft_rechtschreibung.zusammenfassung(["zu dunkel", ""]) == "")
_viele = ft_rechtschreibung.zusammenfassung([f"Unbekanntes Wort: Wort{i}" for i in range(15)])
check("Lange Liste wird gekürzt", "und 3 weitere" in _viele, _viele)
_text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 5", "rechtschreibung": _z}, "normal", True)
check("Zusammenfassung am Laufende zeigt die Rechtschreibung", _z in _text, _text)

print("10) Schritt 80: Eigene Synonyme in die Bibliothek übernehmen")
bib = tempfile.mkdtemp()
ft_bibliotheken.lade_bibliotheken(bib)
eig = os.path.join(bib, "de", "Eigene_Synonyme.txt")
check("Bibliothek „Eigene_Synonyme.txt“ wird angelegt (leer)", os.path.isfile(eig)
      and ft_bibliotheken.BIBLIOTHEK_EIGENE == {})
_kopf = open(eig, encoding="utf-8").read()
_kopf_syn = open(os.path.join(bib, "de", "Synonyme.txt"), encoding="utf-8").read()
check("Kopf der eigenen Bibliothek ohne Update-Sätze (Schritt 84)", "bei Updates" not in _kopf
      and "FEHLENDE" not in _kopf and "schaltet einen Eintrag ab" in _kopf and "bei Updates" in _kopf_syn)
with open(eig, "a", encoding="utf-8") as f:
    f.write("homag = Homag\nhunde = Hund\n")
_sich = os.path.join(tempfile.mkdtemp(), "Sicherung", "Eigene_Synonyme_vorher.txt")
_neu, _ers = ft_bibliotheken.uebernimm_eigene_synonyme(bib, {"homag": "HOMAG", "kfz": "Auto"}, _sich)
_inhalt = open(eig, encoding="utf-8").read()
check("Übernommen: 2 neu, 1 gleichnamiger ersetzt (mit # davor), Sicherung vorher",
      (_neu, _ers) == (2, 1) and "# homag = Homag   (ersetzt am" in _inhalt and "homag = HOMAG" in _inhalt
      and os.path.isfile(_sich) and "homag = Homag" in open(_sich, encoding="utf-8").read(), (_neu, _ers, _inhalt))
ft_bibliotheken.lade_bibliotheken(bib)
_alt_feld = dict(E.TAG_SYNONYME); E.TAG_SYNONYME = {}
check("Bibliothek wirkt wie das Feld (genau so geschrieben)",
      ft_bibliotheken.eigene_synonyme() == {"homag": "HOMAG", "hunde": "Hund", "kfz": "Auto"},
      ft_bibliotheken.eigene_synonyme())
import ft_tags
_alt_bestand = dict(ft_tags.BESTAND); ft_tags.BESTAND.clear(); ft_tags.BESTAND["homag"] = "Homag"
check("Eigenes Synonym aus der Bibliothek schlägt die Schreibweise im Bestand",
      ft_tags.wende_vokabular_an("homag", {}) == "HOMAG", ft_tags.wende_vokabular_an("homag", {}))
E.TAG_SYNONYME = {"homag": "HoMaG"}
check("Feld hat Vorrang vor der Bibliothek", ft_tags.wende_vokabular_an("homag", {}) == "HoMaG")
E.TAG_SYNONYME = _alt_feld; ft_tags.BESTAND.clear(); ft_tags.BESTAND.update(_alt_bestand)
ft_bibliotheken.lade_bibliotheken("")

print("11) Schritt 82: Fenster startet ganz sichtbar, letzte Ansicht gemerkt")
_ber, _rah = (0, 0, 1920, 1040), (16, 40)
check("Geometrie lesen (auch negative Lage)", gui.lies_geometrie("1324x900+10+20") == (1324, 900, 10, 20)
      and gui.lies_geometrie("800x600+-8+0") == (800, 600, -8, 0) and gui.lies_geometrie("unsinn") is None)
check("Zu hoch/zu tief: Fenster endet über der Taskleiste",
      gui.passende_geometrie(1324, 1400, 100, 300, _ber, _rah) == (1324, 1000, 100, 0))
check("Rechts hinaus: nach links geschoben", gui.passende_geometrie(1324, 800, 1500, 0, _ber, _rah)[2] == 1920 - 16 - 1324)
check("Passt: unverändert", gui.passende_geometrie(1000, 700, 300, 200, _ber, _rah) == (1000, 700, 300, 200))
_a = gui.arbeitsbereich()
check("Arbeitsbereich ermittelt", len(_a) == 4 and _a[2] > _a[0] and _a[3] > _a[1], _a)

print("12) Schritt 83: Ortsdaten-Zeile am Laufende")
import ft_ort
_alt = (E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN, ft_ort.geo_abgeschaltet)
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN, ft_ort.geo_abgeschaltet = True, False, False
_z = [{"Status": "Aktualisiert", "GPS_Koordinaten": "48.3, 13.4", "Ermittelter_Ort": "Grünau"},
      {"Status": "Aktualisiert", "GPS_Koordinaten": "48.3, 13.4", "Ermittelter_Ort": "", "Ermitteltes_Land": ""},
      {"Status": "Unverändert", "GPS_Koordinaten": ""},
      {"Status": "Übersprungen (völlig unscharf)", "GPS_Koordinaten": "48.3, 13.4"}]
check("Zählt nur bearbeitete Fotos", ft_ort.zusammenfassung(_z) ==
      "Ortsdaten: 2 von 3 bearbeiteten Fotos mit GPS-Koordinaten, davon 1 mit ermitteltem Ort.", ft_ort.zusammenfassung(_z))
_ohne = [{"Status": "Aktualisiert", "GPS_Koordinaten": ""}] * 51
check("Ohne GPS: erklärt, warum kein Ort kommt", "0 von 51" in ft_ort.zusammenfassung(_ohne)
      and "ohne GPS in den Fotos" in ft_ort.zusammenfassung(_ohne))
ft_ort.geo_abgeschaltet = True
check("Nach Fehlern abgeschaltet: wird gesagt", "nach Fehlern" in ft_ort.zusammenfassung(_z))
ft_ort.geo_abgeschaltet = False; E.GPS_ZU_ORT_AUFLOESEN = False
check("Ortsauflösung aus: wird gesagt", "abgeschaltet (Fotos taggen" in ft_ort.zusammenfassung(_z))
check("Nichts bearbeitet: keine Zeile", ft_ort.zusammenfassung(_z[3:]) == "")
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN, ft_ort.geo_abgeschaltet = _alt
_text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 2", "ortsdaten": "Ortsdaten: 2 von 3 …"}, "normal", True)
check("Zusammenfassung am Laufende zeigt die Ortsdaten", "Ortsdaten: 2 von 3" in _text)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v28_vorhaben.py
# ====================================================================================================
DATEIEN['test_v28_vorhaben.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritte 111-115 (Vorhaben vor der nächsten Freigabe): Stoppen beim Einlesen + Restzeit + Ergebniszeile (111),
# Ortsdaten eindeutig je Foto (112), eigene Synonyme auf vorhandene Tags (113), Ordner-Angaben (114), Ausgabe zeigt
# immer die laufende Aufgabe (115).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, time, tempfile, importlib.util, contextlib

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
import ft_zahlen, ft_ort, ft_ordnerangaben as OA, ft_exiftool, ft_tags
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Schritt 111: Restzeit eher zu hoch, nur sinken; „gleich fertig“; Tausenderpunkt")
uhr = ft_zahlen.Restzeit()
r1 = uhr.schaetze(100, 50, 3135)                      # 2 s je Foto -> 6.170 s roh, mit Aufschlag 7.404 s
check("Erste Schätzung mit 20 % Aufschlag", abs(r1 - 2 * 3085 * 1.2) < 1, r1)
r2 = uhr.schaetze(210, 100, 3135)                     # etwas langsamer (2,1 s) -> roh 7.648 s, bisher 7.294 s
check("Leicht langsamer: Schätzung steigt NICHT", r2 <= r1 - 100, (r1, r2))
r3 = uhr.schaetze(600, 150, 3135)                     # deutlich langsamer (4 s) -> roh 14.328 s > 1,25 x bisher
check("Deutlich langsamer: nach oben korrigiert", r3 > r2 * 1.25, (r2, r3))
# Schritt 182: wird es nach und nach langsamer, darf die Anzeige nicht unter die gemessene Schätzung fallen
uhr = ft_zahlen.Restzeit()
_t, _anz = 0.0, []
for _n in range(1, 45):                                 # Pakete werden langsamer: 4 s, 4,2 s, 4,4 s …
    _t += 4 + 0.2 * _n
    _anz.append((uhr.schaetze(_t, _n, 45), _t / _n * (45 - _n)))
check("Langsamer werdend: Anzeige nie unter der gemessenen Restzeit", all(a >= m - 0.01 for a, m in _anz),
      [(round(a), round(m)) for a, m in _anz if a < m - 0.01][:3])
check("„gleich fertig“ unter 1 min", ft_zahlen.restzeit_text(30) == "gleich fertig")
check("„noch ca. 14 min“", ft_zahlen.restzeit_text(14 * 60 + 10) == "noch ca. 14 min")
check("über 1 h: „noch ca. 1 h 20 min“", ft_zahlen.restzeit_text(80 * 60) == "noch ca. 1 h 20 min")
# Schritt 136: ab 60 min immer in Stunden, volle Stunden ohne „0 min“, nie „1 h 60 min“
check("minuten_text: 59 min / 1 h / 1 h 12 min / 2 h",
      [ft_zahlen.minuten_text(m) for m in (59, 60, 72, 120)] == ["59 min", "1 h", "1 h 12 min", "2 h"],
      [ft_zahlen.minuten_text(m) for m in (59, 60, 72, 120)])
check("Restzeit 59,6 min wird „noch ca. 1 h“ (nicht „60 min“)", ft_zahlen.restzeit_text(59.6 * 60) == "noch ca. 1 h",
      ft_zahlen.restzeit_text(59.6 * 60))
import inspect, ft_gesichter
quelle = inspect.getsource(ft_gesichter.lerne_bibliothek) + inspect.getsource(ft_gesichter.OrdnerDaten.suche)
check("Fortschritt „Gesichter lernen/suchen“ mit Tausenderpunkt (z(nr)/z(len))",
      "nr=z(nr), gesamt=z(len(zu_tun))" in quelle and "noch ca. {rest" not in quelle)     # Schritt 227: Sprachdatei

# Stoppen während des Einlesens: ExifTool-Attrappe, die lange braucht
if os.name == "nt":
    tmp = tempfile.mkdtemp()
    haenger = os.path.join(tmp, "haenger.bat")
    with open(haenger, "w") as f:
        f.write("@echo off\r\nping -n 30 127.0.0.1 >nul\r\n")
    alt_et, E.EXIFTOOL = E.EXIFTOOL, haenger
    start = time.time()
    try:
        ft_exiftool.run_exiftool(["-ver"], abbruch=lambda: time.time() - start > 1)
        ergebnis = "kein Abbruch"
    except ft_exiftool.ExifToolAbgebrochen:
        ergebnis = "abgebrochen"
    finally:
        E.EXIFTOOL = alt_et
    dauer = time.time() - start
    check("ExifTool wird beim Stoppen sofort beendet (nicht erst nach 30 s)", ergebnis == "abgebrochen" and dauer < 10,
          (ergebnis, round(dauer, 1)))

# „Namen lernen“: Stopp schon beim Einlesen -> Lernsammlung unverändert, ehrliche Ergebniszeile
alt_lr = ft_gesichter.lies_rahmen
def lies_abbruch(*a, **k):
    raise ft_exiftool.ExifToolAbgebrochen("Test")
ft_gesichter.lies_rahmen = lies_abbruch
try:
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        erg = ft_gesichter.lerne_bibliothek(tempfile.mkdtemp(), abbruch=lambda: True)
finally:
    ft_gesichter.lies_rahmen = alt_lr
check("Stopp beim Einlesen: nichts gelesen, zu_lernen unbekannt (None)", erg[:2] == (0, None), erg)
check("... Meldung „beim Einlesen der vorhandenen Namen“", "beim Einlesen der vorhandenen Namen" in aus.getvalue(),
      aus.getvalue())
try:
    import Fotiqueta as gui
except Exception as e:                                   # ohne tkinter
    gui = None
    print(f"  (Oberfläche nicht ladbar: {e} - GUI-Teile übersprungen)")
if gui:
    check("Ergebniszeile beim Stoppen: „0 von 3.135 Fotos gelesen – gestoppt“",
          "(0 von 3.135 Fotos gelesen – gestoppt" in gui.lern_ergebnis(0, 3135, 4721, 83), gui.lern_ergebnis(0, 3135, 4721, 83))
    check("Ergebniszeile vollständig: „3.135 Fotos neu gelesen“",
          gui.lern_ergebnis(3135, 3135, 4721, 83).endswith("(3.135 Fotos neu gelesen)."))
    check("Ergebniszeile Stopp beim Einlesen", "gestoppt beim Einlesen" in gui.lern_ergebnis(0, None, 31, 3))
    check("Ergebniszeile ohne neue Fotos", "keine neuen oder geänderten Fotos" in gui.lern_ergebnis(0, 0, 31, 3))

print("2) Schritt 112: Ortsdaten eindeutig je Foto")
check("Foto ohne GPS", ft_ort.ort_zusatz_anzeige("kein GPS im Foto", None) == " | Foto ohne GPS")
check("Ortsauflösung aus", ft_ort.ort_zusatz_anzeige("Ortsauflösung aus", None) == " | Ortsauflösung aus")
check("Keine Antwort", "keine Antwort von OpenStreetMap" in ft_ort.ort_zusatz_anzeige("ohne Ergebnis", None))
check("Nach Fehlern abgeschaltet", "nach Fehlern abgeschaltet" in ft_ort.ort_zusatz_anzeige("abgeschaltet nach Fehlern", None))
check("Ort gefunden", ft_ort.ort_zusatz_anzeige("Ort ermittelt", {"ort": "Grünau", "bundesland": "OÖ",
                                                                  "land": "Österreich"}) == " | Ort: Grünau, Österreich")
check("Ort aus Ordner-Angaben gekennzeichnet",
      ft_ort.ort_zusatz_anzeige(ft_ort.ORT_AUS_ORDNER, {"ort": "Grünau", "bundesland": "", "land": "Österreich"})
      == " | Ort: Grünau, Österreich (Ordner-Angaben)")
alt_gps, alt_ana = E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN = False, False
zl = [{"Status": "Aktualisiert", "GPS_Koordinaten": "", "Ortsdaten_Status": "kein GPS im Foto"}]
t = ft_ort.zusammenfassung(zl)
check("Laufende: ohne GPS UND Option aus -> beides genannt", "ohne GPS in den Fotos" in t and "abgeschaltet" in t, t)
E.GPS_ZU_ORT_AUFLOESEN = True
check("Laufende: Option an -> „abgeschaltet“ nicht erwähnt", "abgeschaltet" not in ft_ort.zusammenfassung(zl))
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN = alt_gps, alt_ana

print("3) Schritt 113: eigene Synonyme auch auf vorhandene Tags")
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
meta = {"Subject": ["fischen", "waller", "Anna Muster"], "Keywords": ["fischen", "waller", "Anna Muster"],
        "TagsList": ["Tiere/waller", "fischen", "Personen/Anna Muster"], "RegionName": ["Anna Muster"]}
alt_syn, alt_opt, alt_dk = dict(E.TAG_SYNONYME), E.SYNONYME_AUF_VORHANDENE, E.DIGIKAM_TAGSLIST_ERGAENZEN
E.TAG_SYNONYME = {"waller": "Waller", "anna muster": "Falsch"}
E.DIGIKAM_TAGSLIST_ERGAENZEN = True
E.SYNONYME_AUF_VORHANDENE = False
plan = ft_tags.plane_tags(meta, ["Fisch"], kontext, "a.jpg")
check("Option aus: „waller“ bleibt klein (wie bisher)", "waller" in plan["subject"] and not plan["angepasst"], plan)
E.SYNONYME_AUF_VORHANDENE = True
plan = ft_tags.plane_tags(meta, ["Fisch"], kontext, "a.jpg")
check("Option an: „waller“ -> „Waller“ in Subject", "Waller" in plan["subject"] and "waller" not in plan["subject"], plan)
check("... auch in der digiKam-TagsList („Tiere/Waller“)", plan["tagslist"] is not None and "Tiere/Waller" in plan["tagslist"]
      and "Tiere/waller" not in plan["tagslist"], plan["tagslist"])
check("... Personen bleiben unverändert", "Anna Muster" in plan["subject"] and "Personen/Anna Muster" in plan["tagslist"])
check("... Anzeige „waller → Waller“", "waller → Waller" in plan["angepasst"], plan["angepasst"])
check("... kein Eintrag bei „ersetzt“", "waller" not in plan["entfernt"], plan["entfernt"])
E.DIGIKAM_TAGSLIST_ERGAENZEN = False
plan = ft_tags.plane_tags(meta, ["Fisch"], kontext, "a.jpg")
check("TagsList wird auch ohne „TagsList ergänzen“ angepasst", plan["tagslist"] is not None
      and "Tiere/Waller" in plan["tagslist"], plan["tagslist"])
E.TAG_SYNONYME, E.SYNONYME_AUF_VORHANDENE, E.DIGIKAM_TAGSLIST_ERGAENZEN = alt_syn, alt_opt, alt_dk

print("4) Schritt 114: Ordner-Angaben")
wurzel = tempfile.mkdtemp()
unter = os.path.join(wurzel, "Wels Grünau 70 kg", "Fotos Zeitung")
os.makedirs(unter)
OA.ordner_angaben_speichern(os.path.join(wurzel, "Wels Grünau 70 kg"), "Wels, Fischen, wels",
                            "Grünau", "Oberösterreich", "Österreich")
OA.ordner_angaben_speichern(unter, "Zeitung")
a = OA.ordner_angaben_lesen(os.path.join(wurzel, "Wels Grünau 70 kg"))
check("Speichern/Lesen, doppelte Tags nur einmal", a["tags"] == ["Wels", "Fischen"] and a["ort"] == "Grünau", a)
f = OA.ordner_angaben_fuer_foto(os.path.join(unter, "x.jpg"))
check("Unterordner: eigene Tags gewinnen, Ort vom Oberordner geerbt",
      f["tags"] == ["Zeitung"] and f["ort"] == "Grünau" and f["land"] == "Österreich", f)
check("Ohne Angaben: leer", OA.ordner_angaben_fuer_foto(os.path.join(tempfile.mkdtemp(), "y.jpg"))["tags"] == [])
check("Liste für die Start-Rückfrage: 2 Ordner", len(OA.ordner_angaben_liste(wurzel)) == 2)
h = OA.ordner_angaben_hinweis(f)
check("KI-Hinweis nennt Tags und Ort", "Zeitung" in h and "Grünau" in h, h)
check("KI-Hinweis ohne Ort, wenn das Foto GPS hat", "Grünau" not in OA.ordner_angaben_hinweis(f, mit_ort=False))
OA.ordner_angaben_speichern(unter, "")
check("Alles leer -> Datei entfernt", not os.path.exists(os.path.join(unter, OA.ORDNER_ANGABEN_DATEI)))
# feste Tags im Plan: eigene Tags, nicht ins KI-Protokoll
meta = {"Subject": ["Ausflug"], "Keywords": ["Ausflug"], "TagsList": ["Ausflug"]}
E.DIGIKAM_TAGSLIST_ERGAENZEN = True
plan = ft_tags.plane_tags(meta, ["Karpfen", "Wels"], kontext, "a.jpg", feste=["Wels", "Fischen"])
check("Feste Tags im Foto", {"Wels", "Fischen"} <= set(plan["subject"]), plan["subject"])
check("... NICHT als KI-Tags (kommen nicht ins KI-Protokoll)", "Wels" not in plan["ki_subject"]
      and "Fischen" not in plan["ki_subject"] and "Karpfen" in plan["ki_subject"], plan["ki_subject"])
check("... auch in der digiKam-TagsList", "Wels" in plan["tagslist"] and "Fischen" in plan["tagslist"], plan["tagslist"])
E.DIGIKAM_TAGSLIST_ERGAENZEN = alt_dk

# ganzer Ablauf mit KI-Attrappe: Ort aus Ordner-Angaben für Foto ohne GPS, Hinweis an die KI
ordner = os.path.join(wurzel, "Wels Grünau 70 kg")
foto = os.path.join(ordner, "P1.jpg")
open(foto, "wb").close()
gesehen = {}
alt = (ft.analysiere_bild, ft.schreibe_metadaten, E.BILD_ORDNER, E.NUR_VERGLEICHEN, E.KI_MIN_TAGS,
       E.PROBLEMBILDER_UEBERSPRINGEN, E.UNSCHAERFE_HINWEIS, E.RECHTSCHREIBPRUEFUNG, E.GPS_ZU_ORT_AUFLOESEN,
       E.BEREITS_GETAGGTE_UEBERSPRINGEN, E.EXIFTOOL_MARKER_UEBERSPRINGEN, E.GLEICHES_MODELL_UEBERSPRINGEN)
def ki(pfad, modell, prompt, vok):
    gesehen["prompt"] = prompt
    return "Ein Mann hält einen großen Wels.", ["Karpfen", "Mann", "Gras"]
ft.analysiere_bild = ki
E.BILD_ORDNER, E.NUR_VERGLEICHEN, E.KI_MIN_TAGS = wurzel, True, 0
E.PROBLEMBILDER_UEBERSPRINGEN = E.UNSCHAERFE_HINWEIS = E.RECHTSCHREIBPRUEFUNG = False
E.GPS_ZU_ORT_AUFLOESEN = False                          # Ordner-Ort gilt trotzdem (geht nicht ins Internet)
E.BEREITS_GETAGGTE_UEBERSPRINGEN = E.EXIFTOOL_MARKER_UEBERSPRINGEN = E.GLEICHES_MODELL_UEBERSPRINGEN = False
OA.ordner_angaben_cache_leeren()
try:
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(wurzel, "p.json"),
          "alt_csv": {}, "alt_csv_beschr": {}}
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        z = ft.verarbeite_bild(foto, {"SourceFile": foto}, "m", "Anfrage", kx, 1, 1)
finally:
    (ft.analysiere_bild, ft.schreibe_metadaten, E.BILD_ORDNER, E.NUR_VERGLEICHEN, E.KI_MIN_TAGS,
     E.PROBLEMBILDER_UEBERSPRINGEN, E.UNSCHAERFE_HINWEIS, E.RECHTSCHREIBPRUEFUNG, E.GPS_ZU_ORT_AUFLOESEN,
     E.BEREITS_GETAGGTE_UEBERSPRINGEN, E.EXIFTOOL_MARKER_UEBERSPRINGEN, E.GLEICHES_MODELL_UEBERSPRINGEN) = alt
check("KI bekommt die Ordner-Angaben als Hinweis", "Wels" in gesehen.get("prompt", "")
      and "Grünau" in gesehen.get("prompt", ""), gesehen.get("prompt", "")[-300:])
check("Foto ohne GPS: Ort aus Ordner-Angaben (CSV-Status)", z["Ortsdaten_Status"] == ft_ort.ORT_AUS_ORDNER
      and z["Ermittelter_Ort"] == "Grünau", (z["Ortsdaten_Status"], z["Ermittelter_Ort"]))
check("Feste Tags „Wels, Fischen“ in den Tags", "Wels" in z["Gesamte_Bereinigte_Tags"]
      and "Fischen" in z["Gesamte_Bereinigte_Tags"], z["Gesamte_Bereinigte_Tags"])
check("Ausgabezeile: „| Ort: Grünau, Österreich (Ordner-Angaben)“",
      "| Ort: Grünau, Österreich (Ordner-Angaben)" in aus.getvalue(), aus.getvalue())
if gui:
    t = gui.ordner_angaben_hinweis_start(wurzel)
    check("Start-Rückfrage nennt feste Tags & Ort je Ordner", t.startswith("\nFeste Tags & Ort je Ordner:") and "Wels" in t, t)
    check("Start-Rückfrage ohne Angaben: nichts", gui.ordner_angaben_hinweis_start(tempfile.mkdtemp()) == "")

print("4b) Schritt 117: geänderte feste Tags werden nachgezogen")
import ft_protokoll
meta = {"Subject": ["Waller", "Max", "Ausflug", "Fischen", "Anna Muster"],
        "Keywords": ["Waller", "Max", "Ausflug", "Fischen", "Anna Muster"],
        "TagsList": ["Waller", "Max", "Ausflug", "Fischen", "Personen/Anna Muster"], "RegionName": ["Anna Muster"]}
kx = {"protokoll": {"a.jpg": {"subject": ["Ausflug"], "tagslist": ["Ausflug"], "status": "done",
                              "feste": ["Waller", "Max", "Anna Muster"], "feste_tl": ["Waller", "Max"]}},
      "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
E.DIGIKAM_TAGSLIST_ERGAENZEN = True
plan = ft_tags.plane_tags(meta, ["Ausflug", "Fisch"], kx, "a.jpg", feste=["Waller", "Moritz"])
check("„Max“ aus den Angaben genommen -> aus Subject entfernt", "Max" not in plan["subject"], plan["subject"])
check("... und aus der digiKam-TagsList", "Max" not in plan["tagslist"], plan["tagslist"])
check("Neuer fester Tag „Moritz“ dazu, „Waller“ bleibt", "Moritz" in plan["subject"] and "Waller" in plan["subject"])
check("Eigener Tag „Fischen“ (nie ein fester Tag) bleibt", "Fischen" in plan["subject"] and "Fischen" in plan["tagslist"])
check("Person bleibt, auch wenn sie früher als fester Tag eingetragen war", "Anna Muster" in plan["subject"])
check("Anzeige/Hinweis: feste_weg = Max", plan["feste_weg"] == ["Max"], plan["feste_weg"])
check("Protokoll merkt die aktuellen festen Tags und ihre TagsList-Pfade",
      plan["feste"] == ["Waller", "Moritz"] and {"Waller", "Moritz"} <= set(plan["feste_tl"]), (plan["feste"], plan["feste_tl"]))
eintrag = ft_protokoll.endgueltiger_eintrag([], [], plan)
check("Endgültiger Protokolleintrag enthält „feste“", eintrag.get("feste") == ["Waller", "Moritz"], eintrag)
plan = ft_tags.plane_tags(meta, ["Ausflug"], kx, "a.jpg", feste=[])
check("Ordner-Angabe ganz entfernt -> alle früheren festen Tags raus (außer Person)",
      "Waller" not in plan["subject"] and "Max" not in plan["subject"] and "Anna Muster" in plan["subject"], plan["subject"])
check("Ohne früheres Wissen bleibt alles (eigene Tags nie anfassen)",
      "Max" in ft_tags.plane_tags(meta, ["Ausflug"], {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {},
                                                         "hierarchie": {}}, "a.jpg", feste=[])["subject"])
E.DIGIKAM_TAGSLIST_ERGAENZEN = alt_dk
# Läufe vor Schritt 117: feste Tags nur im CSV-Hinweis -> werden daraus erkannt
csv_ordner = tempfile.mkdtemp()
alt_bo, E.BILD_ORDNER = E.BILD_ORDNER, csv_ordner
try:
    foto_pfad = os.path.join(csv_ordner, "Max Waller", "P1.JPG")
    with open(os.path.join(csv_ordner, "_Tagging_Auswertung_2026-11-24_10-00-00.csv"), "w", encoding="utf-8-sig") as f:
        f.write("Status;Vollstaendiger_Pfad;Hinweis;Gesamte_Bereinigte_Tags;Vorher_Tags_und_Personen\n")
        f.write(f'Aktualisiert;{foto_pfad};"Synonym auf vorhandene Tags: waller → Waller; Feste Tags aus Ordner-Angaben: '
                f'Waller, Max";Waller, Max;\n')           # wie csv.writer: Feld mit „;“ in Anführungszeichen
    alt_f = ft_protokoll.rekonstruiere_alte_feste(csv_ordner)
    sch = ft_protokoll.protokoll_schluessel(foto_pfad)
    check("Frühere feste Tags aus dem CSV-Hinweis erkannt", alt_f.get(sch) == ["Max", "Waller"], alt_f)
    kx2 = {"protokoll": {sch: {"subject": [], "tagslist": [], "status": "done"}}, "alt_feste": alt_f}
    check("... genutzt, wenn das Protokoll (alter Lauf) kein Feld „feste“ hat",
          ft_protokoll.alte_feste(kx2, sch)[0] == ["Max", "Waller"])
finally:
    E.BILD_ORDNER = alt_bo

print("4c) Schritt 120: Befunde der externen Analyse")
# (1) TagsList nicht gepflegt, aber Synonym ändert etwas: frühere KI-Pfade bleiben auch in HierarchicalSubject
meta = {"Subject": ["Hund", "waller"], "Keywords": ["Hund", "waller"], "TagsList": ["KI-Tags/Hund", "waller"],
        "HierarchicalSubject": ["KI-Tags|Hund", "waller"]}
kx = {"protokoll": {"a.jpg": {"subject": ["Hund"], "tagslist": ["KI-Tags/Hund"], "status": "done", "feste": []}},
      "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
alt_ers = E.KI_TAGS_ERSETZEN
E.KI_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN, E.SYNONYME_AUF_VORHANDENE = True, False, True
E.TAG_SYNONYME = {"waller": "Waller"}
try:
    plan = ft_tags.plane_tags(meta, ["Hund", "Fisch"], kx, "a.jpg")
finally:
    E.KI_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN, E.SYNONYME_AUF_VORHANDENE = alt_ers, alt_dk, alt_opt
    E.TAG_SYNONYME = alt_syn
check("TagsList behält den früheren KI-Pfad", plan["tagslist"] and "KI-Tags/Hund" in plan["tagslist"], plan["tagslist"])
check("HierarchicalSubject behält ihn ebenfalls (liefen vorher auseinander)",
      plan["hierarchicalsubject"] and "KI-Tags|Hund" in plan["hierarchicalsubject"]
      and "Waller" in plan["hierarchicalsubject"], plan["hierarchicalsubject"])
# (3) Stoppen beim „In Fotos schreiben“ wirkt vor dem nächsten Foto
class _OD:
    g = {1: {"rel": "a.jpg"}, 2: {"rel": "b.jpg"}}
    entsch = {1: {"n": "Anna"}, 2: {"n": "Bert"}}
    rueck = []
    def voll(self, rel): return os.path.join(tempfile.gettempdir(), rel)
    def speichere(self): pass
class _VS:
    def zu_schreiben(self): return [1, 2]
geschrieben = []
alt_sf = ft_gesichter._schreibe_foto
ft_gesichter._schreibe_foto = lambda *a, **k: geschrieben.append(a[0])
try:
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        erg = ft_gesichter.schreibe_namen(_OD(), _VS(), abbruch=lambda: True)
finally:
    ft_gesichter._schreibe_foto = alt_sf
check("Stopp vor dem ersten Foto: nichts geschrieben, Namen bleiben bestätigt",
      erg == (0, 0) and not geschrieben and _OD.entsch.get(1) == {"n": "Anna"}, (erg, geschrieben))
check("... Meldung „Schreiben gestoppt“", "Schreiben gestoppt" in aus.getvalue(), aus.getvalue())
# (2) Dialogtext passt zu Schritt 117
if gui:
    check("Entfernen-Rückfrage sagt, dass feste Tags beim nächsten Lauf entfernt werden",
          '"entfernen_frage"' in inspect.getsource(gui.App.ordner_angaben_oeffnen)       # Schritt 218: Sprachdatei
          and "Lauf über diese Fotos werden sie wieder entfernt"
          in __import__("ft_sprache").text("seite_einstellungen", "dialog", "entfernen_frage", ordner="x"))

print("5) Schritt 115: Gesichtersuche nach dem Taggen meldet sich sofort")
check("Startzeile „Gesichter suchen in … bearbeiteten Foto(s)“ im Kern",
      "gesichter_start" in inspect.getsource(ft.gesichter_nach_lauf)      # Schritt 225: Sprachdatei
      and "Gesichter suchen in 3 bearbeiteten Fotos" in __import__("ft_sprache").text(
          "kern", "suche", "gesichter_start", anzahl=3, dauer="kurz"))
if gui:
    try:
        import tkinter as tk
        root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
    except Exception as e:
        root = None
        print(f"  (kein Fenster möglich: {e})")
    if root:
        app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
        root.update()
        app.zeige_reiter("Fotos taggen")
        app._ausgabe_fuer("lauf")
        app.lauf.laeuft = lambda: True                     # so tun, als liefe ein Lauf
        app.zeige_reiter("Gesichter")
        root.update()
        check("Während eines Laufs zeigt der Reiter „Gesichter“ die Lauf-Ausgabe",
              app.ausgaben["lauf"].winfo_manager() and not app.ausgaben["gesichter"].winfo_manager())
        app.lauf.laeuft = lambda: False
        app._reiter_gewechselt()
        root.update()
        check("Ohne Lauf: eigene Ausgabe des Reiters „Gesichter“", app.ausgaben["gesichter"].winfo_manager()
              and not app.ausgaben["lauf"].winfo_manager())
        app.aktualisiere_fortschritt("Gesichter suchen: 25/234 Fotos, noch ca. 2 min",
                                     {"art": "aufgabe", "was": "gesichter_suchen", "nr": 25, "gesamt": 234})
        check("Fortschrittszeile zeigt „Gesichter suchen …“", app.fortschritt_text.cget("text").startswith("Gesichter suchen"))
        # Schritt 121: eigener Rahmen „Angaben zu Ordnern/Unterordnern“ (nicht mehr im Rahmen „Ortsdaten“)
        def alle_kinder(w):
            for c in w.winfo_children():
                yield c
                yield from alle_kinder(c)
        # Schritt 151, Nachtrag 2: heißt jetzt „Feste Tags & Ort je Ordner“ („Ordner-Angaben“ klang nach Ordnerwahl)
        rahmen = [w for w in alle_kinder(root) if w.winfo_class() == "TLabelframe"
                  and str(w.cget("text")).startswith("Feste Tags & Ort je Ordner (gilt auch für Unterordner)")]
        check("Rahmen „Feste Tags & Ort je Ordner (gilt auch für Unterordner)“ vorhanden", len(rahmen) == 1)
        check("... mit dem Knopf „Feste Tags & Ort …“ darin", rahmen and any(
            c.winfo_class() == "TButton" and c.cget("text") == "Feste Tags & Ort …" for c in alle_kinder(rahmen[0])))
        check("... Seite „Tag-Editor“: eigene Karte mit Knopf „Feste Tags & Ort …“",
              app.feste_tags_knopf.cget("text") == "Feste Tags & Ort …"
              and str(app.feste_tags_knopf).startswith(str(app.ansichten["tageditor"])))
        check("... nirgends mehr ein Knopf „Ordner-Angaben …“", not any(
            c.winfo_class() in ("TButton", "Label") and str(c.cget("text")) == "Ordner-Angaben …"
            for c in alle_kinder(root)))
        # Dialog Ordner-Angaben
        app.vars["BILD_ORDNER"].set(wurzel)
        app.ordner_angaben_oeffnen(); root.update()
        w = app.ordner_angaben_werte
        kn = app.ordner_angaben_knoepfe
        check("Dialog lädt die Angaben des Bilderordners (keine)", w["tags"].get() == "")
        check("Schritt 116: Dialog öffnet breit genug (Mindestbreite ≥ 760 px)",
              app.ordner_angaben_dialog.minsize()[0] >= 760, app.ordner_angaben_dialog.minsize())
        check("Schritt 116: „Entfernen“ gesperrt, solange nichts markiert ist",
              str(kn["entfernen"].cget("state")) == "disabled")
        w["ordner"].set(ordner); w["tags"].set("Wels, Waller")
        check("Schritt 116: ungespeicherte Eingabe wird erkannt", kn["geaendert"]())
        [b for b in app.ordner_angaben_dialog.winfo_children()[0].winfo_children()[-1].winfo_children()
         if b.cget("text") == "Speichern"][0].invoke()
        check("Dialog speichert", OA.ordner_angaben_lesen(ordner)["tags"] == ["Wels", "Waller"])
        check("... danach nichts mehr ungespeichert", not kn["geaendert"]())
        check("... gespeicherter Ordner in der Liste markiert, „Entfernen“ bedienbar",
              kn["liste"].curselection() and str(kn["entfernen"].cget("state")) == "normal")
        _alt_frage = gui.messagebox.askyesno
        gui.messagebox.askyesno = lambda *a, **k: True
        try:
            kn["entfernen"].invoke()
        finally:
            gui.messagebox.askyesno = _alt_frage
        check("„Markierte Angaben entfernen“ entfernt die Datei, Knopf wieder gesperrt",
              not os.path.exists(os.path.join(ordner, OA.ORDNER_ANGABEN_DATEI))
              and str(kn["entfernen"].cget("state")) == "disabled")
        OA.ordner_angaben_speichern(ordner, "Wels, Waller")
        app.ordner_angaben_info_zeigen()
        check("Anzeige neben dem Knopf", "Ordner mit festen Tags/Ort" in app.ordner_angaben_info.cget("text"),
              app.ordner_angaben_info.cget("text"))
        app.ordner_angaben_dialog.destroy()
        root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v29_alle_tags_ersetzen.py
# ====================================================================================================
DATEIEN['test_v29_alle_tags_ersetzen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 124: „ALLE vorhandenen Tags ersetzen“ (auch eigene und aus digiKam/Lightroom) - Personen und Ortstags
# bleiben, feste Tags der Ordner-Angaben kommen wieder hinein, kein Kontext an die KI, nur mit Sicherung.
# Dazu Schritt 124: Einzahl/Mehrzahl in der Rückfrage „… Namen in 1 Foto schreiben“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, importlib.util, inspect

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
import ft_tags, ft_ki
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


ALT = {k: getattr(E, k) for k in ("ALLE_TAGS_ERSETZEN", "DIGIKAM_TAGSLIST_ERGAENZEN", "KI_TAGS_ERSETZEN",
                                  "VORHANDENE_TAGS_ALS_KONTEXT")}
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
meta = {"Subject": ["Karpfen", "Urlaub", "Anna Muster", "Grünau"],
        "Keywords": ["Karpfen", "Urlaub", "Anna Muster", "Grünau"],
        "TagsList": ["Tiere/Karpfen", "Urlaub", "Personen/Anna Muster", "Orte/Grünau"],
        "HierarchicalSubject": ["Tiere|Karpfen", "Urlaub", "Personen|Anna Muster", "Orte|Grünau"],
        "RegionName": ["Anna Muster"], "City": "Grünau", "Country": "Österreich"}

try:
    print("1) Standard aus: eigene Tags bleiben (wie bisher)")
    E.ALLE_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN, E.KI_TAGS_ERSETZEN = False, True, True
    check("Standardwert der Einstellung ist aus", ALT["ALLE_TAGS_ERSETZEN"] is False)
    plan = ft_tags.plane_tags(meta, ["Wels", "Fluss"], kontext, "a.jpg")
    check("„Karpfen“ und „Urlaub“ bleiben", "Karpfen" in plan["subject"] and "Urlaub" in plan["subject"], plan["subject"])

    print("2) Option an, TagsList wird ergänzt")
    E.ALLE_TAGS_ERSETZEN = True
    plan = ft_tags.plane_tags(meta, ["Wels", "Fluss"], kontext, "a.jpg")
    s = plan["subject"]
    check("Eigene Sach-Tags weg", "Karpfen" not in s and "Urlaub" not in s, s)
    check("Neue KI-Tags drin", "Wels" in s and "Fluss" in s, s)
    check("Person bleibt", "Anna Muster" in s, s)
    check("Ortstag bleibt", "Grünau" in s, s)
    tl = plan["tagslist"] or []
    check("TagsList: „Tiere/Karpfen“ und „Urlaub“ weg", "Tiere/Karpfen" not in tl and "Urlaub" not in tl, tl)
    check("TagsList: Personen- und Orts-Zweig bleiben", "Personen/Anna Muster" in tl and "Orte/Grünau" in tl, tl)
    hs = plan["hierarchicalsubject"] or []
    check("Lightroom-Hierarchie: „Tiere|Karpfen“ weg, „Personen|…“ bleibt",
          "Tiere|Karpfen" not in hs and "Personen|Anna Muster" in hs, hs)
    check("Anzeige „ersetzt“ nennt Karpfen", "Karpfen" in plan["entfernt"], plan["entfernt"])

    print("3) Option an, TagsList wird NICHT ergänzt")
    E.DIGIKAM_TAGSLIST_ERGAENZEN = False
    plan = ft_tags.plane_tags(meta, ["Wels"], kontext, "a.jpg")
    tl = plan["tagslist"]
    check("TagsList trotzdem bereinigt (sonst liest digiKam die alten)", tl is not None and "Tiere/Karpfen" not in tl
          and "Personen/Anna Muster" in tl, tl)

    print("4) Feste Tags der Ordner-Angaben kommen wieder hinein")
    plan = ft_tags.plane_tags(meta, ["Wels"], kontext, "a.jpg", feste=["Urlaub"])
    check("Fester Tag „Urlaub“ bleibt", "Urlaub" in plan["subject"], plan["subject"])

    print("5) Nur Lightroom-Hierarchie (ohne TagsList)")
    m2 = {"Subject": ["Karpfen"], "HierarchicalSubject": ["Tiere|Karpfen", "Personen|Anna Muster"]}
    plan = ft_tags.plane_tags(m2, ["Wels"], kontext, "a.jpg")
    check("HierarchicalSubject ohne „Tiere|Karpfen“ geschrieben", plan["hierarchicalsubject"] == ["Personen|Anna Muster"],
          plan["hierarchicalsubject"])

    print("6) Kontext an die KI und „bleibende eigene Tags“")
    E.VORHANDENE_TAGS_ALS_KONTEXT = True
    check("Kein Kontext-Hinweis mit vorhandenen Tags", ft_ki.kontext_hinweis(meta, []) == "")
    E.ALLE_TAGS_ERSETZEN = False
    check("Ohne Option: Kontext wie bisher", "Karpfen" in ft_ki.kontext_hinweis(meta, []))
    E.ALLE_TAGS_ERSETZEN = True
    bl = ft_tags.bleibende_eigene_tags(meta, {"subject": [], "tagslist": []})
    check("Bleibend nur Person und Ort", set(bl) == {"Anna Muster", "Grünau"}, bl)
finally:
    for k, v in ALT.items():
        setattr(E, k, v)

print("7) Oberfläche: Häkchen, Warnung, Sicherungspflicht, Einzahl")
# Schritt 149: Die Oberfläche ist auf Fotiqueta.py + gui_*.py verteilt - alle zusammen durchsuchen
import glob as _glob, json
quelle = "\n".join(open(f, encoding="utf-8").read() for f in
                   [os.path.join(paket, "Fotiqueta.py")] + sorted(_glob.glob(os.path.join(paket, "gui_*.py"))))
check("Häkchen unter „Metadaten“ im eigenen Rahmen (Schritt 152)",
      '_se_text("gruppen", "alle_tags"), 1, "voll")' in quelle and 'self.feld(g, "ALLE_TAGS_ERSETZEN", 0, werte)' in quelle)
check("Start ohne Sicherung unmöglich (seit 27.11.2026: Sicherung immer an, nicht abschaltbar)",
      "ft.SICHERUNG_ERSTELLEN = True" in quelle and '"SICHERUNG_ERSTELLEN", "bool"' not in quelle
      and "START_OHNE_SICHERUNG if" not in quelle)
# Schritt 215: Einzahl/Mehrzahl über die Sprachdatei (gesichter.json „anzahl_fotos“)
check("Einzahl „Foto“ in der Schreib-Rückfrage", 'fotos=_gf_text("anzahl_fotos", anzahl=len(fotos))' in quelle
      and json.load(open(os.path.join(paket, "sprachen", "de", "gesichter.json"), encoding="utf-8"))
      ["anzahl_fotos"]["eins"] == "{anzahl} Foto")
try:
    import tkinter  # noqa: F401
    import Fotiqueta as gui
    E.ALLE_TAGS_ERSETZEN = True
    check("Start-Rückfrage warnt", "ALLE vorhandenen Tags" in gui.alle_tags_hinweis_start())
    E.ALLE_TAGS_ERSETZEN = False
    check("Ohne Option keine Warnung", gui.alle_tags_hinweis_start() == "")
    check("Feld in FELDER", any(f[0] == "ALLE_TAGS_ERSETZEN" for f in gui.FELDER))

    print("8) Schritt 125: Anleitung in Teilen (Ordner „Anleitung“, Einstieg 00_Uebersicht.pdf)")
    import tempfile
    tmp = tempfile.mkdtemp()
    prog = os.path.join(tmp, "Programm", "dist"); os.makedirs(prog)
    alt_ordner = gui.programm_ordner
    gui.programm_ordner = lambda: prog
    try:
        alt_pdf = os.path.join(prog, f"Anleitung_Fotiqueta_V{ft.VERSION}.pdf"); open(alt_pdf, "wb").write(b"%PDF")
        check("Ohne Ordner: alte Einzel-Anleitung als Ersatz", gui.finde_dokument("Anleitung_Fotiqueta") == alt_pdf)
        oben = os.path.join(tmp, "Programm", "Anleitung"); os.makedirs(oben)
        open(os.path.join(oben, "00_Uebersicht.pdf"), "wb").write(b"%PDF")
        check("Ordner eine Ebene über der EXE (dist) hat Vorrang",
              gui.finde_dokument("Anleitung_Fotiqueta") == os.path.join(oben, "00_Uebersicht.pdf"))
        neben = os.path.join(prog, "Anleitung"); os.makedirs(neben)
        open(os.path.join(neben, "00_Uebersicht.pdf"), "wb").write(b"%PDF")
        check("Ordner neben der EXE zuerst", gui.finde_dokument("Anleitung_Fotiqueta")
              == os.path.join(neben, "00_Uebersicht.pdf"))
        check("GitHub-Ersatz: Anleitung/00_Uebersicht.md",
              gui.dokument_adresse("Anleitung_Fotiqueta").endswith("/blob/main/Anleitung/de/00_Uebersicht.md"))
    finally:
        gui.programm_ordner = alt_ordner
    teile = os.path.join(paket, "Anleitung", "de")          # Schritt 252: deutsche Teile in „Anleitung\de“
    if os.path.isdir(teile):
        mds = sorted(f for f in os.listdir(teile) if f.endswith(".md"))
        # Schritt 168: eigener Teil 06 Tag-Editor, die Teile danach eine Nummer weiter
        # Doku-Runde 201: dazu die Einleitung als eigenes Dokument 00_Einleitung (neben 00_Uebersicht)
        check("Teile 00-15 als Markdown (00 = Übersicht + Einleitung), 06 = Tag-Editor",
              sorted({m[:2] for m in mds}) == [f"{i:02d}" for i in range(16)] and len(mds) == 17
              and "06_Tag_Editor.md" in mds and "00_Einleitung.md" in mds, mds)
        import re as _re
        kaputt = [(m, z) for m in mds for z in _re.findall(r"\]\(([\w.-]+\.md)\)",
                  open(os.path.join(teile, m), encoding="utf-8-sig").read()) if z not in mds]
        check("Alle Links zwischen den Teilen zeigen auf vorhandene Teile", not kaputt, kaputt)
        check("Keine alten Kapitelnummern mehr („Kapitel 4.3“)", not any(_re.search(r"Kapitel \d", open(
            os.path.join(teile, m), encoding="utf-8-sig").read()) for m in mds))
except ImportError as e:
    print("  (GUI nicht ladbar:", e, ")")
finally:
    E.ALLE_TAGS_ERSETZEN = ALT["ALLE_TAGS_ERSETZEN"]

print("9) Schritt 127: Modellliste nur Bildmodelle, Auffrischen beim Aufklappen")
class _M:
    def __init__(self, i): self.id = i
class _Client:
    def with_options(self, **k): _Client.opt = k; return self
    @property
    def models(self): return self
    def list(self): return types.SimpleNamespace(data=[_M(i) for i in ("bild-a", "text-b", "neu-c", "x-embed-1")])
_alt_c, _alt_t = ft_ki.erstelle_client, ft_ki.modell_typen
try:
    ft_ki.erstelle_client = lambda: _Client()
    ft_ki.modell_typen = lambda url=None: {"bild-a": "vlm", "text-b": "llm", "x-embed-1": "embeddings"}
    check("Reine Text-Modelle (llm) und Embeddings fallen weg, unbekannter Typ bleibt",
          ft_ki.modell_liste() == ["bild-a", "neu-c"], ft_ki.modell_liste())
    ft_ki.modell_typen = lambda url=None: {}
    check("Ohne Typ-Schnittstelle: wie bisher (nur Embeddings weg)",
          ft_ki.modell_liste() == ["bild-a", "text-b", "neu-c"])
    ft_ki.modell_liste(timeout=3, versuche=0)
    check("Kurze Wartezeit beim Aufklappen möglich", _Client.opt == {"timeout": 3, "max_retries": 0}, _Client.opt)
finally:
    ft_ki.erstelle_client, ft_ki.modell_typen = _alt_c, _alt_t
_alt_url = E.LM_STUDIO_URL
E.LM_STUDIO_URL = "http://127.0.0.1:9/v1"                   # niemand hört dort - darf nicht hängen oder werfen
check("Typ-Abfrage ohne Server: leer statt Fehler", ft_ki.modell_typen() == {})
E.LM_STUDIO_URL = _alt_url
check("Modellauswahl frischt beim Aufklappen auf (postcommand)", "postcommand=self.modelle_auffrischen" in quelle)

print("10) Schritt 128: Knopf „Gesichter“ fragt vor der Suche")
try:
    _f = gui.gesichter_suche_frage(1234, 3000)
    check("Frage nennt Anzahl mit Tausenderpunkt und Dauer", "1.234 von 3.000 Fotos" in _f and "ca. 6 min" in _f, _f)
    check("Frage erklärt Ja/Nein/Abbrechen", "Ja = " in _f and "Nein = " in _f and "Abbrechen = " in _f)
    check("Einzahl und kurze Dauer", "1 von 1 Foto im Bilderordner ist" in gui.gesichter_suche_frage(1, 1)
          and "unter 1 min" in gui.gesichter_suche_frage(1, 1), gui.gesichter_suche_frage(1, 1))
    import re as _re      # Schritt 149: Namen anderer Module stehen jetzt als gui_modul.NAME
    check("Knopf fragt statt still zu suchen",
          _re.search(r"askyesnocancel\((gui_\w+\.)?TITEL, (gui_\w+\.)?gesichter_suche_frage\(", quelle) is not None)
except NameError:
    print("  (GUI nicht geladen)")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v30_tageditor.py
# ====================================================================================================
DATEIEN['test_v30_tageditor.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 129: Tag-Editor (ft_tageditor) - Änderungen vormerken (Entfernen, Hinzufügen, Ersetzen auch nur der
# Schreibweise, Ort mit Ortstag-Tausch, Beschreibung), Felder stimmig berechnen (Subject/Keywords/TagsList/
# HierarchicalSubject, Personen und GPS nie), Schreiben mit echtem ExifTool samt Lauf-Sicherung, Rückgängig und
# KI-Protokoll (Tags gelten danach als eigene); dazu das Fenster „Tag-Editor“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, shutil, tempfile, subprocess, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_tageditor as T

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def info_von(meta):
    meta = dict(meta); meta.setdefault("SourceFile", "C:/x/a.jpg")
    return T.editor_info(meta)


print("1) Einlesen: Sach-Tags, Personen, Ort, GPS")
meta = {"SourceFile": "C:/x/a.jpg", "Subject": ["Baum fällen", "wels", "Anna Muster", "Musterdorf"],
        "Keywords": ["Baum fällen", "wels", "Anna Muster", "Musterdorf"],
        "TagsList": ["Aktivität/Baum fällen", "Tiere/wels", "Personen/Anna Muster", "Orte/Österreich/Musterdorf"],
        "HierarchicalSubject": ["Aktivität|Baum fällen", "Tiere|wels", "Personen|Anna Muster",
                                "Orte|Österreich|Musterdorf"],
        "RegionName": "Anna Muster", "City": "Musterdorf", "State": "Oberösterreich", "Country": "Österreich",
        "Description": "Ein Baum."}
info = info_von(meta)
check("Sach-Tags ohne Personen", info["tags"] == ["Baum fällen", "wels", "Musterdorf"], info["tags"])
check("Personen getrennt", info["personen"] == ["Anna Muster"], info["personen"])
check("Ort und Beschreibung", info["ort"]["ort"] == "Musterdorf" and info["beschreibung"] == "Ein Baum.")
check("Ohne GPS erkannt", info["gps"] is False)
check("Mit GPS erkannt", info_von(dict(meta, GPSLatitude=48.3, GPSLongitude=13.3))["gps"] is True)

print("2) Vormerken: Entfernen, Hinzufügen, Ersetzen")
a = T.editor_aenderung_neu()
check("Person lässt sich nicht entfernen", not T.editor_tag_entfernen(info, a, "Anna Muster") and T.editor_leer(a))
check("Personenname nicht als Sach-Tag", not T.editor_tag_hinzufuegen(info, a, "anna muster"))
T.editor_tag_entfernen(info, a, "Musterdorf")
check("Entfernt", "Musterdorf" not in T.editor_tags(info, a) and a["weg"] == {"musterdorf"})
T.editor_tag_hinzufuegen(info, a, "Musterdorf")
check("Wieder hinzugefügt (gleiche Schreibweise) hebt das Entfernen auf", T.editor_leer(a), a)
T.editor_tag_ersetzen(info, a, "wels", "Wels")
check("Nur Schreibweise: 'wels' -> 'Wels' (hebt sich nicht auf)",
      "Wels" in T.editor_tags(info, a) and "wels" not in T.editor_tags(info, a) and a["umbenannt"] == {"wels": "Wels"}, a)
T.editor_tag_ersetzen(info, a, "Wels", "wels")
check("Zurück auf die alte Schreibweise -> nichts mehr vorgemerkt", T.editor_leer(a), a)
T.editor_tag_ersetzen(info, a, "Baum fällen", "Linde fällen")
check("Ersetzen: alter weg, neuer da, Umbenennung gemerkt",
      T.editor_tags(info, a) == ["wels", "Musterdorf", "Linde fällen"] and a["umbenannt"] == {"baum fällen": "Linde fällen"}, a)
T.editor_tag_ersetzen(info, a, "Linde fällen", "Eiche fällen")
check("Kette: Baum -> Linde -> Eiche bleibt eine Umbenennung", a["umbenannt"] == {"baum fällen": "Eiche fällen"}
      and a["neu"] == ["Eiche fällen"], a)
T.editor_tag_ersetzen(info, a, "Eiche fällen", "wels")
check("Ersetzen durch vorhandenen Tag = zusammenführen (keine Umbenennung)",
      T.editor_tags(info, a) == ["wels", "Musterdorf"] and not a["umbenannt"], a)
check("Text der Änderung", T.editor_aenderung_text(info, a) == "− Baum fällen", T.editor_aenderung_text(info, a))

print("3) Ort mit Ortstag-Tausch, Beschreibung")
a = T.editor_aenderung_neu()
T.editor_ort_setzen(info, a, {"ort": "Anderdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
check("Ortstag umbenannt (Platz unter 'Orte/…' bleibt)", a["umbenannt"] == {"musterdorf": "Anderdorf"}
      and "Anderdorf" in T.editor_tags(info, a) and "Musterdorf" not in T.editor_tags(info, a), a)
check("Ort vorgemerkt", T.editor_ort(info, a)["ort"] == "Anderdorf")
T.editor_ort_setzen(info, a, {"ort": "Musterdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
check("Ort zurück -> nichts vorgemerkt", T.editor_leer(a), a)
T.editor_beschreibung_setzen(info, a, "Ein Baum.  ")
check("Gleiche Beschreibung -> nichts", T.editor_leer(a))
T.editor_beschreibung_setzen(info, a, "Eine Linde wird gefällt.")
check("Neue Beschreibung vorgemerkt", a["beschreibung"] == "Eine Linde wird gefällt.")

print("4) Felder berechnen")
a = T.editor_aenderung_neu()
T.editor_tag_ersetzen(info, a, "Baum fällen", "Linde fällen")
T.editor_tag_ersetzen(info, a, "wels", "Wels")
T.editor_tag_hinzufuegen(info, a, "Fisch")
T.editor_ort_setzen(info, a, {"ort": "Anderdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
plan = T.editor_plan(meta, a, {"fisch": "Tiere/Fisch"})
L = plan["listen"]
check("Subject: Umbenannte an ihrem Platz, Personen bleiben, nur geänderte Ortsfelder tauschen",
      L["XMP:Subject"] == ["Linde fällen", "Wels", "Anna Muster", "Anderdorf", "Fisch"], L.get("XMP:Subject"))
check("TagsList: Umbenennung behält Platz, neuer Tag an vorhandenen Platz, Person bleibt",
      L["XMP:TagsList"] == ["Aktivität/Linde fällen", "Tiere/Wels", "Personen/Anna Muster",
                            "Orte/Österreich/Anderdorf", "Tiere/Fisch"], L.get("XMP:TagsList"))
check("HierarchicalSubject gleich gepflegt",
      L["XMP-lr:HierarchicalSubject"] == ["Aktivität|Linde fällen", "Tiere|Wels", "Personen|Anna Muster",
                                          "Orte|Österreich|Anderdorf", "Tiere|Fisch"], L.get("XMP-lr:HierarchicalSubject"))
check("IPTC-Keywords wie Subject", L["IPTC:Keywords"] == L["XMP:Subject"])
check("Ort geändert, GPS nicht angefasst", plan["ort"]["ort"] == "Anderdorf"
      and not any("GPS" in x for x in T.editor_args("a.jpg", plan)))
a2 = T.editor_aenderung_neu(); T.editor_beschreibung_setzen(info, a2, "Neu.")
p2 = T.editor_plan(dict(meta, Keywords=["Nur IPTC"]), a2)
check("Nur Beschreibung: Tag-Felder bleiben unberührt", not p2["listen"] and p2["beschreibung"] == "Neu.", p2)
m3 = {"SourceFile": "C:/x/b.jpg", "Subject": ["Hund"]}
a3 = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(T.editor_info(m3), a3, "Wiese")
p3 = T.editor_plan(m3, a3)
check("Ohne TagsList im Foto wird keine angelegt", set(p3["listen"]) == {"XMP:Subject", "IPTC:Keywords"}, p3["listen"])
m4 = {"SourceFile": "C:/x/c.jpg", "Subject": ["Hund"], "TagsList": ["Hund"]}
a4 = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(T.editor_info(m4), a4, "Wiese/Feld")
check("Neuer Tag ohne vorhandenen Platz oben in die TagsList ('/' ersetzt)",
      T.editor_plan(m4, a4)["listen"]["XMP:TagsList"] == ["Hund", "Wiese-Feld"])
check("Neuer Protokolleintrag: alle Tags eigene, Modell bleibt",
      T.editor_neuer_eintrag({"subject": ["Hund"], "tagslist": ["KI-Tags/Hund"], "modell": "m", "feste": ["Wels", "X"]},
                             {"tags": ["Hund", "Wels"]}) | {"zeit": 0, "editor": 0}
      == {"subject": [], "tagslist": [], "modell": "m", "feste": ["Wels"], "zeit": 0, "editor": 0})

print("5) Schreiben mit echtem ExifTool, Sicherung, Rückgängig, KI-Protokoll")
et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
if not os.path.isfile(et) and not shutil.which(et):
    print("  (ExifTool nicht gefunden - Teil übersprungen)")
else:
    ft.EXIFTOOL = et

    def et_run(args):                                              # UTF-8-Argumentdatei (Umlaute in Tags/Pfaden)
        r = ft.run_exiftool(args)
        assert r.returncode == 0, r.stderr
    wurzel = tempfile.mkdtemp()
    bilder = os.path.join(wurzel, "Baum_fällt")                     # Umlaut im Pfad (Prototyp-Befund)
    os.makedirs(os.path.join(bilder, "Unter"))
    for n in ("a.jpg", "b.jpg", os.path.join("Unter", "c.jpg"), "_x.jpg"):
        Image.new("RGB", (64, 48), (90, 120, 160)).save(os.path.join(bilder, n))
    fa, fb_, fc = (os.path.join(bilder, n) for n in ("a.jpg", "b.jpg", os.path.join("Unter", "c.jpg")))
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Baum fällen", "-XMP:Subject=wels",
                    "-XMP:Subject=Anna Muster", "-XMP:Subject=Nachbarort", "-IPTC:Keywords=Baum fällen",
                    "-XMP:TagsList=Aktivität/Baum fällen", "-XMP:TagsList=KI-Tags/wels",
                    "-XMP:TagsList=Personen/Anna Muster", "-XMP:TagsList=KI-Tags/Nachbarort",
                    "-XMP-lr:HierarchicalSubject=Aktivität|Baum fällen", "-XMP:PersonInImage=Anna Muster",
                    "-XMP:City=Nachbarort", "-XMP:Country=Österreich", "-XMP:Description=Alt.",
                    "-GPSLatitude=48.3", "-GPSLatitudeRef=N", "-GPSLongitude=13.3", "-GPSLongitudeRef=E",
                    "-XMP:HistorySoftwareAgent=ExifTool (Fotiqueta)", fa])
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Hund", fb_])
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Katze", fc])
    prot = os.path.join(bilder, ft.KI_PROTOKOLL_DATEI)
    json.dump({"a.jpg": {"subject": ["wels", "Nachbarort"], "tagslist": ["KI-Tags/wels", "KI-Tags/Nachbarort"],
                         "status": "done", "modell": "m1", "zeit": "2026-11-01 10:00:00"}},
              open(prot, "w", encoding="utf-8"))
    ft.SICHERUNG_ERSTELLEN = True; ft.SICHERUNG_ORDNER = os.path.join(wurzel, "Sicherung"); ft.BILD_ORDNER = bilder
    ft.PERSONEN_ELTERNTAG = "Personen"
    infos = T.editor_lies_ordner(bilder)
    check("Einlesen ohne Unterordner, '_'-Dateien weg, Umlaut-Pfad geht",
          sorted(os.path.basename(p) for p in infos) == ["a.jpg", "b.jpg"], list(infos))
    alle = T.editor_lies_ordner(bilder, mit_unter=True)
    check("Mit Unterordnern", len(alle) == 3, list(alle))
    ia = infos[fa]
    check("Gelesen: Tags, Person, GPS", ia["tags"] == ["Baum fällen", "wels", "Nachbarort"]
          and ia["personen"] == ["Anna Muster"] and ia["gps"], ia)
    aend = {fa: T.editor_aenderung_neu(), fb_: T.editor_aenderung_neu()}
    T.editor_tag_ersetzen(ia, aend[fa], "Baum fällen", "Linde fällen")
    T.editor_tag_ersetzen(ia, aend[fa], "wels", "Wels")
    T.editor_ort_setzen(ia, aend[fa], {"ort": "Musterdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
    T.editor_beschreibung_setzen(ia, aend[fa], "Eine Linde wird gefällt.")
    T.editor_tag_hinzufuegen(infos[fb_], aend[fb_], "Wiese")
    vorher_a = open(fa, "rb").read()
    zeilen = []
    ok_, fehler_, fertig = T.editor_schreiben(bilder, aend, infos, fortschritt=zeilen.append)
    check("Zwei Fotos geschrieben, keine Fehler", (ok_, fehler_, len(fertig)) == (2, 0, 2), (ok_, fehler_, zeilen))
    check("Ausgabe mit Änderung", any("[Geschrieben] a.jpg" in z and "Baum fällen → Linde fällen" in z for z in zeilen), zeilen)
    m = T.editor_lies_foto(fa)
    L = lambda k: ft.als_liste(m.get(k))
    check("Subject im Foto (Bundesland neu -> neuer Ortstag)",
          L("Subject") == ["Linde fällen", "Wels", "Anna Muster", "Musterdorf", "Oberösterreich"], L("Subject"))
    check("IPTC-Keywords wie Subject", L("Keywords") == L("Subject"), L("Keywords"))
    check("TagsList stimmig (Platz behalten, Person bleibt, neuer Tag oben)",
          L("TagsList") == ["Aktivität/Linde fällen", "KI-Tags/Wels", "Personen/Anna Muster", "KI-Tags/Musterdorf",
                            "Oberösterreich"], L("TagsList"))
    check("HierarchicalSubject: Umbenennung, nur wirklich neuer Tag dazu", L("HierarchicalSubject") ==
          ["Aktivität|Linde fällen", "Oberösterreich"], L("HierarchicalSubject"))
    check("Ort und Beschreibung im Foto", m.get("City") == "Musterdorf" and m.get("State") == "Oberösterreich"
          and m.get("Description") == "Eine Linde wird gefällt.", m)
    check("GPS unverändert", abs(float(m.get("GPSLatitude")) - 48.3) < 0.001, m.get("GPSLatitude"))
    check("Personen-Gesichtsbereich unverändert", "anna muster" in ft.personennamen_von(m)
          and ft.als_liste(m.get("PersonInImage")) == ["Anna Muster"], m)
    e = ft.lade_ki_protokoll(prot)["a.jpg"]
    check("KI-Protokoll: Tags gelten jetzt als eigene, Modell bleibt", e["subject"] == [] and e["tagslist"] == []
          and e["modell"] == "m1" and e.get("editor"), e)
    check("Protokoll vorhanden: auch b.jpg bekommt einen Eintrag 'eigene Tags'",
          ft.lade_ki_protokoll(prot)["b.jpg"]["subject"] == [])
    # Schritt 137: kein offenes Journal mehr (blockierte sonst „Ordner bereinigen“ bis zum nächsten Tagging-Lauf)
    check("Journal nach dem Schreiben zusammengeführt, JSON enthält die Einträge",
          not os.path.exists(ft.journal_pfad(prot))
          and json.load(open(prot, encoding="utf-8"))["a.jpg"].get("editor")
          and json.load(open(prot, encoding="utf-8"))["b.jpg"]["subject"] == [], os.listdir(bilder))
    laeufe = os.path.join(ft.SICHERUNG_ORDNER, ft.LAEUFE_ORDNER)
    lauf = os.listdir(laeufe)
    kopf = json.load(open(os.path.join(laeufe, lauf[0], "lauf.json"), encoding="utf-8")) if lauf else {}
    check("Eigene Lauf-Sicherung „Tag-Editor“ mit Bilderordner", len(lauf) == 1 and kopf.get("modell") == "Tag-Editor"
          and kopf.get("bild_ordner") == bilder and kopf.get("anzahl") == 2, kopf)
    check("Herkunft „Tag-Editor“ im Kopf (Spalte „Art“, Schritt 161)", kopf.get("art") == ft.ART_TAGEDITOR, kopf)
    import foto_backups as fb
    check("Lauf erscheint im Reiter „Sicherungen“ für den Bilderordner",
          [l["id"] for l in fb.laeufe(ft.SICHERUNG_ORDNER, bilder)] == lauf)
    with contextlib.redirect_stdout(io.StringIO()):
        ergebnis = fb.laeufe_zuruecknehmen(ft.SICHERUNG_ORDNER, lauf)
    check("Rückgängig: 2 Fotos zurück, Lauf zurückgenommen", ergebnis == (2, 0, 1), ergebnis)
    check("Rückgängig: Foto wieder wie vorher", open(fa, "rb").read() == vorher_a)
    check("Rückgängig: Protokolleintrag wieder der alte", ft.lade_ki_protokoll(prot)["a.jpg"]["subject"]
          == ["wels", "Nachbarort"])
    # Stoppen vor dem ersten Foto: nichts geschrieben, Änderungen bleiben
    zeilen = []
    ok_, fehler_, fertig = T.editor_schreiben(bilder, {fb_: aend[fb_]}, infos, fortschritt=zeilen.append,
                                              abbruch=lambda: True)
    check("Stoppen: nichts geschrieben", (ok_, fehler_, fertig) == (0, 0, []) and "gestoppt" in zeilen[0], zeilen)
    # Foto ohne Protokoll, aber mit KI-Eltern-Tag -> neuer Eintrag im Ordner des Fotos
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Katze", "-XMP:TagsList=KI-Tags/Katze", fc])
    unter_prot = os.path.join(bilder, "Unter", ft.KI_PROTOKOLL_DATEI)
    os.replace(prot, prot + ".weg")
    ic = T.editor_lies_ordner(os.path.join(bilder, "Unter"))[fc]
    ac = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(ic, ac, "Sofa")
    T.editor_schreiben(os.path.join(bilder, "Unter"), {fc: ac}, {fc: ic}, fortschritt=lambda z: None)
    check("Kein Protokoll + KI-Eltern-Tag: neuer Eintrag 'eigene Tags'",
          ft.lade_ki_protokoll(unter_prot).get("c.jpg", {}).get("subject") == [], ft.lade_ki_protokoll(unter_prot))
    check("... TagsList: neuer Tag oben", ft.als_liste(T.editor_lies_foto(fc).get("TagsList")) == ["KI-Tags/Katze", "Sofa"])
    # Schreibfehler (Foto schreibgeschützt): Fehler gezählt, Sicherung bleibt nur, wenn ExifTool schrieb
    os.chmod(fb_, 0o444)
    try:
        ab = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(infos[fb_], ab, "Zaun")
        with contextlib.redirect_stdout(io.StringIO()):
            ok_, fehler_, fertig = T.editor_schreiben(bilder, {fb_: ab}, infos, fortschritt=lambda z: None)
        check("Schreibgeschütztes Foto: als Fehler gezählt", fehler_ == 1 and not fertig, (ok_, fehler_))
    finally:
        os.chmod(fb_, 0o666)

print("6) Fenster-Einstellung (Kachelgröße) wird gemerkt")
alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = tempfile.mkdtemp()
T.editor_einstellung_setzen("kachel", 160)
check("Kachelgröße gemerkt", T.editor_einstellung("kachel", 120) == 160)
check("Standard ohne Datei", T.editor_einstellung("gibtsnicht", 7) == 7)

print("7) Fenster „Tag-Editor“")
root = None
if os.path.isfile(et) or shutil.which(et):
    try:
        import tkinter as tk
        root = tk.Tk(); root.withdraw()
        root.attributes("-alpha", 0.0)                       # Testfenster unsichtbar (Nutzer, 23.11.2026)
        _tl_init = tk.Toplevel.__init__
        def _tl_unsichtbar(self, *a, **k):
            _tl_init(self, *a, **k)
            try:
                self.attributes("-alpha", 0.0)
            except tk.TclError:
                pass
        tk.Toplevel.__init__ = _tl_unsichtbar
    except Exception as e:
        root = None
        print(f"  (kein Fenster möglich: {e} - Teil übersprungen)")
if root:
    import time
    import Fotiqueta as gui
    from tkinter import messagebox
    app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
    fenster_ordner = os.path.join(tempfile.mkdtemp(), "Wels Ordner")
    os.makedirs(os.path.join(fenster_ordner, "Teil 2"))
    for n in ("w1.jpg", "w2.jpg", "w3.jpg", os.path.join("Teil 2", "w4.jpg")):
        Image.new("RGB", (300, 200), (40, 90, 140)).save(os.path.join(fenster_ordner, n))
    for n, tags in (("w1.jpg", ["Karpfen", "Fisch"]), ("w2.jpg", ["Karpfen"]), ("w3.jpg", ["Fisch"])):
        et_run(["-q", "-overwrite_original"] + [f"-XMP:Subject={t}" for t in tags] +
               [f"-XMP:TagsList=Tiere/{t}" for t in tags] + ["-XMP:City=Nachbarort", os.path.join(fenster_ordner, n)])
    app.vars["BILD_ORDNER"].set(fenster_ordner)
    app.vars["SICHERUNG_ORDNER"].set(os.path.join(wurzel, "Sicherung_GUI")) if "SICHERUNG_ORDNER" in app.vars else None
    os.environ["APPDATA"] = tempfile.mkdtemp()
    _alt = (messagebox.askyesno, messagebox.showinfo, gui.waehle_knopf)
    _fragen = []
    messagebox.askyesno = lambda *a, **k: (_fragen.append(a[1] if len(a) > 1 else k.get("message")), True)[1]
    messagebox.showinfo = lambda *a, **k: _fragen.append(a[1] if len(a) > 1 else k.get("message"))
    try:
        f = app.tageditor_oeffnen()

        def warten():
            ende = time.time() + 30
            while (f.liest or not f.fotos) and time.time() < ende:
                root.update(); time.sleep(0.05)
            root.update()
        warten()
        check("Fenster liest im Hintergrund ein (ohne Unterordner)", len(f.reihenfolge) == 3, f.reihenfolge)
        check("Kacheln auf EINEM Canvas", len(f.kachel_items) == 3 and not f.cv.winfo_children())
        # Schritt 152: Fenster im Design des Programms (Nutzer 27.11.2026)
        _texte = []
        def _alle_texte(w):
            for c in w.winfo_children():
                try:
                    _texte.append(str(c.cget("text")))
                except Exception:
                    pass
                _alle_texte(c)
        _alle_texte(f.kopf)
        check("Kopf wie im Hauptfenster: „Tag-Editor“ + „Fotiqueta“", "Tag-Editor" in _texte and "Fotiqueta" in _texte,
              _texte)
        f.fenster.update()
        _y, _h = f.fenster.winfo_rooty(), f.fenster.winfo_height()
        _ber = gui.arbeitsbereich_bei(f.fenster.winfo_rootx(), _y, f.fenster)
        check("Fenster startet im Arbeitsbereich, mit Abstand zur Taskleiste (Nutzer 27.11.2026)",
              _y + _h + gui.fensterrahmen()[1] // 4 < _ber[3], (_y, _h, _ber))
        _w = f.baum.get_children()[0]
        check("Ordnerbaum kräftiger: eigener Stil mit Ordnersymbol", str(f.baum.cget("style")) == "Ordner.Treeview"
              and bool(f.baum.item(_w, "image")))
        f.mit_unter.set(True); f.unter_umschalten(); warten()
        check("Mit Unterordnern", len(f.reihenfolge) == 4, f.reihenfolge)
        f.alle()
        werte = {f.tagliste.item(i, "text"): f.tagliste.set(i, "anzahl") for i in f.tagliste.get_children()}
        check("Tags der Auswahl mit Anzahl", werte.get("Karpfen") == "2 von 4" and werte.get("Fisch") == "2 von 4", werte)
        check("Ort verschieden", f.ort_vars["ort"].get() == gui.TAGEDITOR_VERSCHIEDEN, f.ort_vars["ort"].get())
        f.tagliste.selection_set("t:karpfen"); f.fenster.update()
        check("Schritt 152: gewählter Tag steht im Feld „Tag:“", f.neu_var.get() == "Karpfen", f.neu_var.get())
        _gefragt = []
        _alt_eingabe = gui.tageditor_eingabe
        gui.tageditor_eingabe = lambda eltern, frage, vorgabe="", vorschlaege=(): _gefragt.append(vorgabe) or None
        f.neu_var.set("Wels"); f.tag_ersetzen()
        check("… „Ersetzen …“ ist mit dem im Feld verbesserten Text vorbelegt", _gefragt == ["Wels"], _gefragt)
        f.neu_var.set("Karpfen"); f.tag_ersetzen()
        check("… unverändertes Feld: Vorgabe ist der alte Tag", _gefragt[-1] == "Karpfen", _gefragt)
        gui.tageditor_eingabe = _alt_eingabe
        f.tagliste.selection_set("t:karpfen", "t:fisch"); f.fenster.update()
        check("… mehrere gewählte Tags mit Komma", set(t.strip() for t in f.neu_var.get().split(",")) == {"Karpfen", "Fisch"},
              f.neu_var.get())
        f.tagliste.selection_set("t:karpfen"); f.neu_var.set("")
        f.tag_ersetzen("Wels")
        check("Ersetzen vorgemerkt (2 Fotos, grün markiert)", len(f.aenderung) == 2
              and "In ausgewählte Fotos schreiben (2)" == f.b_schreiben.cget("text"), f.b_schreiben.cget("text"))
        check("Schreiben-Knopf dunkelgrün, sobald etwas zu schreiben ist", f.b_schreiben.cget("bg") == gui.GRUEN,
              f.b_schreiben.cget("bg"))
        check("Vorschläge aus Ordner und Vokabular", "Fisch" in f.vokabular and len(f.vokabular) > 3)
        f.ort_vars["ort"].set("Musterdorf"); f.ort_setzen()
        check("Ort für alle vorgemerkt (Ortstag-Tausch)", len(f.aenderung) == 4
              and all(ft.editor_ort(f.fotos[p], f.aenderung[p])["ort"] == "Musterdorf" for p in f.reihenfolge))
        # Nachtrag 3: Fenster nicht hinter der Taskleiste
        _ab = gui.arbeitsbereich_bei
        try:
            gui.arbeitsbereich_bei = lambda x, y, w: (0, 0, 1600, 860)
            f.fenster.geometry("1200x700+100+400"); root.update()
            gui.fenster_im_arbeitsbereich(f.fenster); root.update()
            rb, rh = gui.fensterrahmen()
            check("Fenster wird in den Arbeitsbereich geschoben",
                  f.fenster.winfo_y() + f.fenster.winfo_height() + rh <= 860 + 2,
                  (f.fenster.winfo_y(), f.fenster.winfo_height(), rh))
            gui.fenster_mittig(f.fenster, None, 1500, 2000); root.update()
            check("Mittig öffnen: höchstens so hoch wie der Arbeitsbereich",
                  f.fenster.winfo_height() + rh <= 860 + 2 and f.fenster.winfo_y() >= 0, f.fenster.winfo_geometry())
        finally:
            gui.arbeitsbereich_bei = _ab
        # Ordnerwechsel mit ungeschriebenen Änderungen: Rückfrage
        _fragen.clear()
        messagebox.askyesno = lambda *a, **k: (_fragen.append(a[1]), False)[1]
        kind = f.baum.get_children(f.baum.get_children("")[0])[0]
        f.baum.selection_set(kind); root.update()
        check("Ordnerwechsel fragt nach, „Nein“ bleibt beim Ordner", _fragen and f.ordner == fenster_ordner
              and len(f.aenderung) == 4, _fragen)
        messagebox.askyesno = lambda *a, **k: (_fragen.append(a[1] if len(a) > 1 else ""), True)[1]
        # Schreiben (synchron statt im Hintergrund-Lauf)
        app.tageditor_aufgabe = lambda fn, titel, nach_ende=None: (fn(), nach_ende and nach_ende())
        with contextlib.redirect_stdout(io.StringIO()):
            f.alle(); f.schreiben()
        warten()
        check("Geschrieben: keine offenen Änderungen mehr", not f.aenderung, f.aenderung)
        m1 = T.editor_lies_foto(os.path.join(fenster_ordner, "w1.jpg"))
        check("Im Foto: Karpfen -> Wels (Platz in 'Tiere/' bleibt), Ort Musterdorf",
              ft.als_liste(m1.get("TagsList")) == ["Tiere/Wels", "Tiere/Fisch", "Musterdorf"]
              and m1.get("City") == "Musterdorf" and ft.als_liste(m1.get("Subject")) == ["Wels", "Fisch", "Musterdorf"],
              m1)
        check("Lauf-Sicherung im eingestellten Sicherungsordner",
              os.path.isdir(os.path.join(wurzel, "Sicherung_GUI", ft.LAEUFE_ORDNER)))
        check("Rückfrage nannte Sicherung und digiKam", any("Sicherung" in str(x) and "digiKam" in str(x) for x in _fragen))
        # Schließen mit ungeschriebener Änderung: Rückfrage mit Knöpfen
        f.auswahl = {f.reihenfolge[0]}; f.tag_hinzufuegen(["Angeln"])
        _wk = []
        gui.waehle_knopf = lambda *a, **k: (_wk.append(a[1]), None)[1]
        f.schliessen()
        check("Schließen + Abbrechen: Fenster bleibt", _wk and f.fenster.winfo_exists() and f.aenderung)
        gui.waehle_knopf = lambda *a, **k: "verwerfen"
        f.schliessen()
        check("Schließen + Verwerfen: Fenster zu", f.geschlossen)
        check("Knöpfe im Hauptfenster", app.tageditor_knopf.cget("text") == "Tag-Editor")
        # Nachtrag 2: Hinweis unten am Bildschirm kommt über das Element (nicht unter die Taskleiste)
        _ab = gui.arbeitsbereich_bei
        try:
            knopf = app.tageditor_knopf
            root.deiconify(); root.update()
            unten = knopf.winfo_rooty() + knopf.winfo_height() + 10          # Taskleiste direkt unter dem Knopf
            gui.arbeitsbereich_bei = lambda x, y, w: (0, 0, 3000, unten)
            h = gui.Hinweis(knopf, "Ein Hinweis\nmit\nmehreren\nZeilen")
            h.zeige(); root.update()
            check("Hinweis unten am Rand: über dem Knopf", h.fenster.winfo_rooty() + h.fenster.winfo_height()
                  <= knopf.winfo_rooty(), (h.fenster.winfo_rooty(), knopf.winfo_rooty()))
            h.verstecke()
            gui.arbeitsbereich_bei = lambda x, y, w: (0, 0, 3000, 5000)
            h.zeige(); root.update()
            check("Genug Platz: Hinweis wie bisher unter dem Knopf", h.fenster.winfo_rooty() > knopf.winfo_rooty())
            h.verstecke()
        finally:
            gui.arbeitsbereich_bei = _ab
            root.withdraw()
        # Schritt 130: Modellauswahl hängt beim Aufklappen nicht (LM Studio wird im Hintergrund gefragt)
        import ft_ki
        _ml = ft_ki.modell_liste
        try:
            gefragt = []
            def langsam(timeout=15, versuche=1, url=None, **k):
                gefragt.append(url); time.sleep(1.0); return ["bild-a", "bild-b"]
            ft_ki.modell_liste = langsam
            app.modell_box["values"] = ["alt"]
            t0 = time.time(); app.modelle_auffrischen(); dauer = time.time() - t0
            check("Aufklappen wartet nicht auf LM Studio", dauer < 0.3, dauer)
            check("... die bisherige Liste steht sofort da", list(app.modell_box["values"]) == ["alt"])
            ende = time.time() + 5
            while list(app.modell_box["values"]) != ["bild-a", "bild-b"] and time.time() < ende:
                root.update(); time.sleep(0.05)
            check("... frische Modelle kommen im Hintergrund nach (mit der Adresse aus dem Feld)",
                  list(app.modell_box["values"]) == ["bild-a", "bild-b"] and gefragt and gefragt[0], (app.modell_box["values"], gefragt))
            ft_ki.modell_liste = lambda **k: (_ for _ in ()).throw(OSError("aus"))
            app.modelle_auffrischen()
            for _ in range(10):
                root.update(); time.sleep(0.05)
            check("LM Studio aus: Liste bleibt stehen", list(app.modell_box["values"]) == ["bild-a", "bild-b"])
        finally:
            ft_ki.modell_liste = _ml
        l, o, r_, u = gui.arbeitsbereich_bei(10, 10, root)
        check("Arbeitsbereich des Bildschirms lesbar", r_ > l and u > o, (l, o, r_, u))
        f.fenster.update() if f.fenster.winfo_exists() else None
    finally:
        messagebox.askyesno, messagebox.showinfo, gui.waehle_knopf = _alt
    try:
        root.destroy()
    except Exception:
        pass

if alt_appdata is not None:
    os.environ["APPDATA"] = alt_appdata

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v31_korrekturen.py
# ====================================================================================================
DATEIEN['test_v31_korrekturen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 137: Fehlerbehebungen nach externen Code-Analysen - nur EIN Programmfenster je PC (eigene Programm-Sperre,
# zweiter Start holt das offene Fenster nach vorne und beendet sich).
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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


try:
    import tkinter  # noqa: F401
    import Fotiqueta as gui
except Exception as e:
    gui = None
    print(f"  (Oberfläche nicht ladbar: {e} - Teil übersprungen)")

print("1) Programm-Sperre: nur ein Fenster je PC")
check("Eigene Sperrdatei (nicht dieselbe wie die Lauf-Sperre)",
      os.path.normcase(ft.PROGRAMM_SPERR_DATEI) != os.path.normcase(ft.SPERR_DATEI), ft.PROGRAMM_SPERR_DATEI)
if gui:
    d = tempfile.mkdtemp()
    pfad = os.path.join(d, "Programm.lock")
    alt = gui.PROGRAMM_SPERRE
    try:
        check("Erster Start: Sperre gehalten", gui.programm_sperre_erwerben(pfad) == "ok")
        erste = gui.PROGRAMM_SPERRE
        check("Zweiter Start: 'läuft bereits'", gui.programm_sperre_erwerben(pfad) == "laeuft")
        check("Sperre des ersten Fensters bleibt gehalten", gui.PROGRAMM_SPERRE is erste and erste.datei is not None)
        lauf = ft.LaufSperre(os.path.join(d, "Lauf.lock"))
        try:
            lauf.erwerben()
            check("Lauf-Sperre im selben Programm weiter möglich", lauf.datei is not None)
        except Exception as e:
            check("Lauf-Sperre im selben Programm weiter möglich", False, e)
        finally:
            lauf.freigeben()
        erste.freigeben()
        check("Nach dem Beenden: neuer Start wieder möglich", gui.programm_sperre_erwerben(pfad) == "ok")
        gui.PROGRAMM_SPERRE.freigeben()
        check("Sperrdatei nicht anlegbar: Programm startet trotzdem ('unmoeglich')",
              gui.programm_sperre_erwerben(os.path.join(d, "fehlt", "x", "Programm.lock")) == "unmoeglich")
    finally:
        gui.PROGRAMM_SPERRE = alt

    print("2) Zweiter Start zeigt Hinweis und öffnet kein zweites Fenster")
    from tkinter import messagebox
    gesehen, gebaut = [], []
    _alt = (gui.programm_sperre_erwerben, gui.vorhandenes_fenster_zeigen, gui.hinweis_im_vordergrund, gui.App)
    try:
        gui.programm_sperre_erwerben = lambda pfad=None: "laeuft"
        gui.vorhandenes_fenster_zeigen = lambda: True
        gui.hinweis_im_vordergrund = lambda titel, text: gesehen.append(text)    # Schritt 147: immer im Vordergrund
        gui.App = lambda *a, **k: gebaut.append(1)
        try:
            gui.starte_gui()
            check("Kein zweites Hauptfenster", not gebaut, gebaut)
            check("Hinweis „bereits geöffnet“ + nach vorne geholt",
                  len(gesehen) == 1 and "bereits geöffnet" in gesehen[0] and "nach vorne" in gesehen[0], gesehen)
        except Exception as e:
            check("Zweiter Start ohne Fehler", False, e)
        gesehen.clear()
        gui.vorhandenes_fenster_zeigen = lambda: False
        try:
            gui.starte_gui()
            check("Fenster nicht gefunden: Hinweis auf die Taskleiste", gesehen and "Taskleiste" in gesehen[0], gesehen)
        except Exception as e:
            check("Zweiter Start ohne Fehler (Fenster nicht gefunden)", False, e)
    finally:
        gui.programm_sperre_erwerben, gui.vorhandenes_fenster_zeigen, gui.hinweis_im_vordergrund, gui.App = _alt
    import inspect
    _q = inspect.getsource(gui.hinweis_im_vordergrund)
    check("Schritt 147: Hinweis des zweiten Starts mit MB_TOPMOST (immer im Vordergrund)",
          "0x40000" in _q and "MessageBoxW" in _q)

print("3) Gesichter-Sicherung liest das KI-Protokoll samt offenem Journal")
import json
import ft_gesichter
import ft_protokoll
d3 = tempfile.mkdtemp()
foto = os.path.join(d3, "a.jpg")
open(foto, "wb").close()
prot = os.path.join(d3, ft.KI_PROTOKOLL_DATEI)
json.dump({"a.jpg": {"subject": ["alt"], "status": "done"}}, open(prot, "w", encoding="utf-8"))
ft_protokoll.merke_ki_eintrag({"protokoll_pfad": prot, "protokoll": {}}, "a.jpg", {"subject": [], "editor": "x"})
p, schl, eintrag = ft_gesichter._protokoll_fuer(foto)
check("Eintrag aus dem Journal (nicht der veraltete aus der JSON)",
      p == prot and schl == "a.jpg" and eintrag == {"subject": [], "editor": "x"}, (p, schl, eintrag))
os.remove(prot)
p, schl, eintrag = ft_gesichter._protokoll_fuer(foto)
check("Nur Journal (JSON fehlt): Protokoll trotzdem gefunden", p == prot and eintrag and eintrag.get("editor") == "x",
      (p, eintrag))

if gui:
    print("4) Tag-Editor prüft beim Schreiben nur, was er braucht")
    werte = dict(gui.STANDARD)
    werte["BILD_ORDNER"] = os.path.join(d3, "gibt_es_nicht")
    werte["EXIFTOOL_ORDNER"] = ""
    alt_ordner = ft.BILD_ORDNER
    check("Ohne Einschränkung: ungültiger Bilderordner ist ein Fehler",
          any("Bilderordner" in f for f in gui.uebernehme_einstellungen(werte)))
    fehler = gui.uebernehme_einstellungen(werte, pruefe=gui.TAGEDITOR_PRUEFT)
    check("Tag-Editor: ungültiger Bilderordner blockiert nicht", fehler == [], fehler)
    check("… und der Bilderordner bleibt unverändert", ft.BILD_ORDNER == alt_ordner, ft.BILD_ORDNER)
    werte["EXIFTOOL_ORDNER"] = os.path.join(d3, "kein_exiftool")
    check("Tag-Editor: ungültiger ExifTool-Ordner bleibt ein Fehler",
          any("ExifTool" in f for f in gui.uebernehme_einstellungen(werte, pruefe=gui.TAGEDITOR_PRUEFT)))

print("5) Feste Dateinamen stimmen überein")
import dateinamen_bereinigen as db
check("Problemfotos-Datei: dateinamen_bereinigen = ft_einstellungen", db.PROBLEMFOTOS == ft.PROBLEMFOTOS_DATEI,
      (db.PROBLEMFOTOS, ft.PROBLEMFOTOS_DATEI))
bat = open(os.path.join(paket, "EXE_erstellen.bat"), encoding="cp1252", errors="replace").read()
fehlend = [n[3:-3] for n in os.listdir(paket) if n.startswith("ft_") and n.endswith(".py")
           and n[3:-3] not in bat.split("for %%m in (")[1].split(")")[0].split()]
check("EXE_erstellen.bat prüft alle ft_-Module vorab", not fehlend, fehlend)

print("6) Schritt 145: Rückfrage am Laufende sperrt nicht aus, wenn das Fenster minimiert ist")
if gui:
    import tkinter as tk
    try:
        root = tk.Tk()
        root.geometry("300x200+100+100")
        root.update()
        root.iconify()
        root.update()
        dlg = tk.Toplevel(root)
        dlg.transient(root)
        tk.Label(dlg, text="Test").pack()
        root.update()
        gui.dialog_vorne_halten(dlg, root, takt=50)
        root.update()
        check("Minimiert: Rückfrage unsichtbar -> keine Sperre (Taskleiste kann wiederherstellen)",
              root.grab_current() is None, root.grab_current())
        root.deiconify()
        root.update()
        for _ in range(20):                              # Prüftakt laufen lassen
            root.after(60)
            root.update()
        check("Wiederhergestellt: Rückfrage sichtbar", bool(dlg.winfo_viewable()))
        check("… und sperrt jetzt das Hauptfenster", root.grab_current() is dlg, root.grab_current())
        dlg.destroy()
        root.update()
        check("Nach dem Schließen keine Sperre mehr", root.grab_current() is None)
        check("Taskleiste blinken: ohne Fenster-Handle kein Absturz", gui.taskleiste_blinken(root) in (True, False))
        root.destroy()
    except tk.TclError as e:
        print(f"  (keine Anzeige: {e} - Teil übersprungen)")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v32_kleine_fehler.py
# ====================================================================================================
DATEIEN['test_v32_kleine_fehler.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 139: kleine Fehlerbehebungen - 200-MP-Fotos (Pillow-Grenze, verkleinertes Dekodieren), GPS 0, 0 als
# Platzhalter und „kein Ort gefunden“ statt „keine Antwort“, Ergebniszeilen mit „Fehler: 0“ nicht rot, Einzahl/
# Mehrzahl desselben Worts nicht doppelt im Foto.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, base64, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_ki, ft_ort, ft_tags

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Sehr große Fotos (200 MP)")
check("Pillow-Grenze angehoben (> 200 MP)", (Image.MAX_IMAGE_PIXELS or 0) >= 300_000_000, Image.MAX_IMAGE_PIXELS)
d = tempfile.mkdtemp()
gross = os.path.join(d, "gross.jpg")
Image.new("RGB", (3000, 2000), (120, 90, 60)).save(gross, quality=60)
alt_grenze, alt_seite = Image.MAX_IMAGE_PIXELS, ft.MAX_BILDSEITE
try:
    Image.MAX_IMAGE_PIXELS = 2_000_000          # simuliert: Foto liegt weit über einer (alten) Grenze
    try:
        Image.open(gross).load()
        check("Testaufbau: alte Grenze würde abbrechen", False, "kein Fehler")
    except Image.DecompressionBombError:
        check("Testaufbau: alte Grenze würde abbrechen", True)
    Image.MAX_IMAGE_PIXELS = alt_grenze
    ft.MAX_BILDSEITE = 512
    daten = base64.b64decode(ft_ki.bild_zu_base64(gross))
    with Image.open(io.BytesIO(daten)) as b:
        check("KI-Kopie verkleinert (draft + thumbnail) auf 512 px", max(b.size) == 512, b.size)
finally:
    Image.MAX_IMAGE_PIXELS, ft.MAX_BILDSEITE = alt_grenze, alt_seite

print("2) GPS 0, 0 und „kein Ort gefunden“")
check("0, 0 ist Platzhalter", ft_ort.ist_gps_platzhalter(0, 0) and ft_ort.ist_gps_platzhalter("0.0", "-0.0"))
check("Echte Koordinaten sind kein Platzhalter", not ft_ort.ist_gps_platzhalter(48.3, 13.4)
      and not ft_ort.ist_gps_platzhalter(0.0, 13.4) and not ft_ort.ist_gps_platzhalter(None, None))


class _Geo:
    def __init__(self, antwort=None, fehler=None):
        self.antwort, self.fehler, self.anfragen = antwort, fehler, 0

    def reverse(self, *a, **k):
        self.anfragen += 1
        if self.fehler:
            raise self.fehler
        return self.antwort


alt_geo, alt_sleep = ft_ort.geolocator, ft_ort.time.sleep
ft_ort.time.sleep = lambda s: None
try:
    ft_ort.geo_cache.clear(); ft_ort.geo_abgeschaltet = False; ft_ort.geo_fehler_folge = 0
    ft_ort.geolocator = _Geo(antwort=None)
    check("Antwort ohne Ort -> None", ft_ort.ermittle_ortsdaten(10.5, -30.5) is None)
    check("… Ursache „kein Ort“", ft_ort.letzte_ursache == "kein Ort", ft_ort.letzte_ursache)
    ft_ort.ermittle_ortsdaten(10.5, -30.5)
    check("Aus dem Zwischenspeicher: weiter „kein Ort“", ft_ort.letzte_ursache == "kein Ort", ft_ort.letzte_ursache)
    ft_ort.geolocator = _Geo(fehler=RuntimeError("Zeitüberschreitung"))
    alt_out = sys.stdout; sys.stdout = io.StringIO()
    try:
        ft_ort.ermittle_ortsdaten(11.5, -31.5)
    finally:
        sys.stdout = alt_out
    check("Dienst antwortet nicht -> Ursache „keine Antwort“", ft_ort.letzte_ursache == "keine Antwort",
          ft_ort.letzte_ursache)
    check("Anzeige: kein Ort gefunden", "kennt hier keinen Ort" in ft_ort.ort_zusatz_anzeige("kein Ort gefunden", None))
    check("Anzeige: keine Antwort bleibt", "keine Antwort" in ft_ort.ort_zusatz_anzeige("ohne Ergebnis", None))
finally:
    ft_ort.geolocator, ft_ort.time.sleep = alt_geo, alt_sleep
    ft_ort.geo_cache.clear(); ft_ort.geo_abgeschaltet = False; ft_ort.geo_fehler_folge = 0

print("3) Einzahl/Mehrzahl nicht doppelt im selben Foto")
paare = [("Fels", "Felsen"), ("Pflanze", "Pflanzen"), ("Palme", "Palmen"), ("Berg", "Berge"), ("Blume", "Blumen"),
         ("Zelt", "Zelte"), ("Baum", "Bäume"), ("Nadelbaum", "Nadelbäume"), ("Haus", "Häuser")]
for a, b in paare:
    check(f"{a} / {b} ist ein Paar", ft_tags.ist_formen_paar(a, b) and ft_tags.ist_formen_paar(b, a))
for a, b in [("Fisch", "fischen"), ("Berg", "Burg"), ("Wald", "Waldweg"), ("Baum fällen", "Bäume"), ("Hof", "Hof")]:
    check(f"{a} / {b} ist KEIN Paar", not ft_tags.ist_formen_paar(a, b))
alt = ft.BESTAND_ANGLEICHEN
try:
    ft.BESTAND_ANGLEICHEN = True
    behalten, weg = ft_tags.entferne_formen_dubletten(["Fels", "Wald", "Pflanze", "Pflanzen", "Hund"], ["Felsen"])
    check("Eigener Tag gewinnt, unter KI-Tags der erste", behalten == ["Wald", "Pflanze", "Hund"]
          and weg == ["Fels", "Pflanzen"], (behalten, weg))
    ft.BESTAND_ANGLEICHEN = False
    behalten, weg = ft_tags.entferne_formen_dubletten(["Fels"], ["Felsen"])
    check("Häkchen „Einzahl/Mehrzahl angleichen“ aus: nichts weglassen", behalten == ["Fels"] and not weg)
finally:
    ft.BESTAND_ANGLEICHEN = alt

print("4) Ergebniszeilen: „Fehler: 0“ ist kein Fehler")
try:
    import tkinter  # noqa: F401
    import Fotiqueta as gui
except Exception as e:
    gui = None
    print(f"  (Oberfläche nicht ladbar: {e} - Teil übersprungen)")
if gui:
    check("Ohne Fehler: Einzahl, „ohne Fehler“", gui.schreib_ergebnis("Namen", 1, 0) ==
          "Ergebnis: Namen in 1 Foto geschrieben – ohne Fehler.", gui.schreib_ergebnis("Namen", 1, 0))
    check("Mehrzahl und Tausenderpunkt", gui.schreib_ergebnis("Änderungen", 1234, 2) ==
          "Ergebnis: Änderungen in 1.234 Fotos geschrieben, Fehler: 2", gui.schreib_ergebnis("Änderungen", 1234, 2))
    # Schritt 211: Farbe der Ergebniszeilen aus der Kennung (Anzahl Fehler), nicht aus dem Text
    E0, E2 = {"art": "ergebnis", "fehler": 0}, {"art": "ergebnis", "fehler": 2}
    check("„ohne Fehler“ grün", gui.farbe_fuer(gui.schreib_ergebnis("Namen", 2, 0), E0) == "ok")
    check("„Fehler: 0“ grün (auch mit dem Wort „Fehler“ im Text)",
          gui.farbe_fuer("Ergebnis: Namen geschrieben in 2 Fotos, Fehler: 0", E0) == "ok")
    check("„Fehler: 2“ rot", gui.farbe_fuer(gui.schreib_ergebnis("Namen", 2, 2), E2) == "fehler")
    check("Lauf-Ergebnis „Fehler KI: 1.001“ rot", gui.farbe_fuer("Ergebnis: Aktualisiert: 5, Fehler KI: 1.001",
                                                              {"art": "ergebnis", "fehler": 1001}) == "fehler")
    check("Lauf-Ergebnis ohne Fehler grün", gui.farbe_fuer("Ergebnis: Aktualisiert: 5, Übersprungen: 2", E0) == "ok")
    check("Stufe aus der Kennung gilt vor dem Text", gui.farbe_fuer("[3/9] [Fehler KI] a.jpg", {"stufe": "info"}) == "info"
          and gui.farbe_fuer("irgendwas", {"art": "bild", "stufe": "warnung"}) == "warnung")
    # Schritt 228 (Ende Phase 2): ohne Kennung kein Erkennen deutscher Wörter mehr - Fehlerzeilen tragen stufe="fehler";
    # rot ohne Kennung bleiben nur Python-Fehlermeldungen
    check("Fehlerzeilen mit Kennung rot, ohne Kennung kein Wort-Rückfall, Python-Fehler rot",
          gui.farbe_fuer("[3/9] [Fehler KI] a.jpg", {"art": "bild", "stufe": "fehler"}) == "fehler"
          and gui.farbe_fuer("[3/9] [Fehler KI] a.jpg") is None
          and gui.farbe_fuer("Traceback (most recent call last):") == "fehler"
          and gui.farbe_fuer("ValueError: kaputt") == "fehler")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v33_schutzliste.py
# ====================================================================================================
DATEIEN['test_v33_schutzliste.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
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
'''

# ====================================================================================================
# tests/test_v34_ordner_datum.py
# ====================================================================================================
DATEIEN['test_v34_ordner_datum.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 141/142: „Ordner bereinigen“ - reine Kameranamen nach Aufnahmedatum umbenennen (nur Einzelfotos jpg/jpeg/
# heic, keine Serien-/Live-Fotos, eigene Namen bleiben) und lose Fotos nach JJJJ\MM einsortieren (Videos nach
# Videos\JJJJ\MM, ohne Datum bleibt liegen, Ordner mit eigenem Namen unverändert); Ausführen und Rückgängig.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, tempfile, importlib.util, contextlib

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
import dateinamen_bereinigen as db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def leer(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    open(pfad, "wb").close()


DATEN = {}                                   # Dateiname (klein) -> (datum, serie, live)
def leser(pfade):
    erg = {}
    for p in pfade:
        d = DATEN.get(os.path.basename(p).lower(), (None, False, False))
        erg[os.path.normcase(os.path.abspath(p))] = {"datum": d[0], "serie": d[1], "live": d[2]}
    return erg


alt = (db.DATUM_LESER, db.NACH_DATUM_UMBENENNEN, db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN)
db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN = leser, tempfile.mkdtemp(), False
still = contextlib.redirect_stdout(io.StringIO())
try:
    print("1) Kameranamen erkennen")
    for n in ("IMG_4201", "img_4201", "DSC_1234", "DSC01234", "DSCF0042", "DSCN1234", "P1010001", "GOPR0012", "_MG_1234"):
        check(f"{n} ist ein Kameraname", db.KAMERA_NAME.fullmatch(n) is not None)
    for n in ("IMG_E4201", "IMG_20230319_075421", "Urlaub_Kreta_12", "Grossglockner_029", "IMG_4201_1", "IMG 4201"):
        check(f"{n} ist KEIN Kameraname", db.KAMERA_NAME.fullmatch(n) is None)

    print("2) Plan: nach Aufnahmedatum umbenennen")
    w = tempfile.mkdtemp()
    for n in ("IMG_4201.jpg", "IMG_4202.JPG", "IMG_4203.heic", "IMG_4204.jpg", "IMG_4204.MOV", "IMG_4205.jpg",
              "IMG_4206.jpg", "IMG_4207.jpg", "IMG_4208.jpg", "IMG_4209.png", "Urlaub_12.jpg",
              "IMG_20230319_075421.jpg"):
        leer(os.path.join(w, n))
    leer(os.path.join(w, "Sub", "DSC_0001.jpg"))
    DATEN.update({"img_4201.jpg": ("2023:03:19 07:54:21", False, False),     # gleiches Datum wie vorhandene Datei
                  "img_4202.jpg": ("2023:03:19 08:00:00", False, False),
                  "img_4203.heic": ("2023:03:20 10:11:12", False, False),
                  "img_4204.jpg": ("2023:03:21 10:00:00", False, False),     # Live-Foto (MOV daneben)
                  "img_4205.jpg": ("2023:03:21 11:00:00", True, False),      # Serienbild (BurstUUID)
                  "img_4206.jpg": ("2023:03:21 12:00:00", False, True),      # Live (ContentIdentifier)
                  "img_4207.jpg": ("2023:03:22 09:09:09", False, False),     # zwei in derselben Sekunde
                  "img_4208.jpg": ("2023:03:22 09:09:09", False, False),
                  "img_4209.png": ("2023:03:22 10:00:00", False, False),     # PNG: nicht dabei
                  "dsc_0001.jpg": ("2021:07:01 12:30:00", False, False)})
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        plan = db.erstelle_plan(w)
    neu = {z["Alt"]: z["Neu"] for z in plan}
    check("IMG_4202.JPG -> IMG_20230319_080000.JPG (Endung bleibt)", neu.get("IMG_4202.JPG") == "IMG_20230319_080000.JPG", neu)
    check("HEIC geht mit", neu.get("IMG_4203.heic") == "IMG_20230320_101112.heic", neu)
    check("Name schon belegt -> „_1“", neu.get("IMG_4201.jpg") == "IMG_20230319_075421_1.jpg", neu)
    check("Unterordner mit", neu.get("DSC_0001.jpg") == "IMG_20210701_123000.jpg", neu)
    check("Grund „nach Aufnahmedatum“", all(z["Grund"].startswith("nach Aufnahmedatum") for z in plan), plan)
    for n in ("IMG_4204.jpg", "IMG_4205.jpg", "IMG_4206.jpg", "IMG_4207.jpg", "IMG_4208.jpg", "IMG_4209.png",
              "Urlaub_12.jpg", "IMG_20230319_075421.jpg", "IMG_4204.MOV"):
        check(f"{n} bleibt unverändert", n not in neu)
    uebrig = {z["Datei"]: z["Grund"] for z in db.lies(db.uebrig_datei(w))}
    check("Liste: Live-Foto (MOV daneben)", uebrig.get("IMG_4204.jpg", "").startswith("Live-Foto"), uebrig)
    check("Liste: Serienbild", uebrig.get("IMG_4205.jpg") == "Serienbild", uebrig)
    check("Liste: Live-Foto (Kennung)", uebrig.get("IMG_4206.jpg") == "Live-Foto", uebrig)
    check("Liste: gleiche Sekunde = Serienbild", uebrig.get("IMG_4207.jpg", "").startswith("Serienbild (mehrere"), uebrig)
    check("Ausgabe nennt Anzahl und Liste", "Nach Aufnahmedatum umbenannt werden: 4" in aus.getvalue()
          and "Nicht nach Datum umbenannt: 5" in aus.getvalue(), aus.getvalue())
    DATEN["img_4202.jpg"] = (None, False, False)
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_plan(w)
    check("Ohne Aufnahmedatum: Name bleibt, steht in der Liste", "IMG_4202.JPG" not in {z["Alt"] for z in plan}
          and any(z["Grund"] == "kein Aufnahmedatum" for z in db.lies(db.uebrig_datei(w))))
    db.NACH_DATUM_UMBENENNEN = False
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_plan(w)
    check("Häkchen aus: keine Datum-Umbenennung", not plan, plan)
    check("Schritt 204: Häkchen aus: alte Liste „Nicht umbenannt“ entfernt", not os.path.exists(db.uebrig_datei(w)))

    print("3) Umbenennen ausführen und rückgängig")
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()):
        db.erstelle_plan(w)
        db.los(w)
    check("Umbenannt", os.path.isfile(os.path.join(w, "IMG_20230320_101112.heic"))
          and not os.path.exists(os.path.join(w, "IMG_4203.heic")))
    with contextlib.redirect_stdout(io.StringIO()):
        db.zurueck(w)
    check("Rückgängig: alter Name zurück", os.path.isfile(os.path.join(w, "IMG_4203.heic")))
    db.NACH_DATUM_UMBENENNEN = False

    print("4) Ordnerstruktur bauen (JJJJ\\MM)")
    w2 = tempfile.mkdtemp()
    for n in ("IMG_20230319_075421.jpg", "a.jpg", "b.jpg", "film.mp4", "ohne.jpg", "notiz.txt"):
        leer(os.path.join(w2, n))
    leer(os.path.join(w2, "2016-06-18 Großglockner", "c.jpg"))
    leer(os.path.join(w2, "2023", "03", "a.jpg"))                                 # Ziel schon belegt
    prot = os.path.join(w2, db.PROTOKOLL)
    json.dump({"a.jpg": {"subject": ["X"]}}, open(prot, "w", encoding="utf-8"))
    DATEN.update({"img_20230319_075421.jpg": ("2023:03:19 07:54:21", False, False),
                  "a.jpg": ("2023:03:25 10:00:00", False, False), "b.jpg": ("2022:12:31 23:59:59", False, False),
                  "film.mp4": ("2023:04:01 10:00:00", False, False), "c.jpg": ("2016:06:18 10:00:00", False, False)})
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        plan = db.erstelle_einsortier_plan(w2)
    neu = {z["Alt"]: z["Neu"] for z in plan}
    check("Foto nach 2023\\03", neu.get("IMG_20230319_075421.jpg") == os.path.join("2023", "03", "IMG_20230319_075421.jpg"), neu)
    check("Dezember nach 2022\\12", neu.get("b.jpg") == os.path.join("2022", "12", "b.jpg"), neu)
    check("Name im Ziel belegt -> „_1“", neu.get("a.jpg") == os.path.join("2023", "03", "a_1.jpg"), neu)
    check("Video nach 2023\\04\\Videos (bei den Fotos seines Monats)",
          neu.get("film.mp4") == os.path.join("2023", "04", "Videos", "film.mp4"), neu)
    check("Ausgabe nennt „Jahr\\Monat\\Videos“", "davon 1 Video nach „Jahr\\Monat\\Videos“" in aus.getvalue(),
          aus.getvalue())
    check("Ohne Datum bleibt liegen", "ohne.jpg" not in neu
          and any(z["Datei"] == "ohne.jpg" for z in db.lies(db.uebrig_datei(w2))))
    check("Andere Dateien und Ordner mit eigenem Namen bleiben", "notiz.txt" not in neu and "c.jpg" not in neu, neu)
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        db.los(w2)
    check("Verschoben", os.path.isfile(os.path.join(w2, "2022", "12", "b.jpg"))
          and os.path.isfile(os.path.join(w2, "2023", "04", "Videos", "film.mp4")))
    check("Ausgabe zählt Videos und einsortierte Fotos getrennt",
          "davon Videos verschoben: 1" in aus.getvalue() and "davon Fotos einsortiert: 3" in aus.getvalue(), aus.getvalue())
    k = json.load(open(prot, encoding="utf-8"))
    check("KI-Protokoll auf den neuen Pfad umgestellt", os.path.normcase(os.path.join("2023", "03", "a_1.jpg")) in k, k)
    with contextlib.redirect_stdout(io.StringIO()):
        db.zurueck(w2)
    check("Rückgängig: Fotos wieder lose", all(os.path.isfile(os.path.join(w2, n))
                                                 for n in ("a.jpg", "b.jpg", "film.mp4", "IMG_20230319_075421.jpg")))
    check("Leere Jahr-/Monats- und Videoordner entfernt", not os.path.exists(os.path.join(w2, "2022"))
          and not os.path.exists(os.path.join(w2, "2023", "04")))
    check("Vorher vorhandener Ordner mit Inhalt bleibt", os.path.isfile(os.path.join(w2, "2023", "03", "a.jpg")))
    check("KI-Protokoll zurückgestellt", "a.jpg" in json.load(open(prot, encoding="utf-8")))

    print("5) Umbau-Schritt 4: Live-Fotos beim Einsortieren nicht trennen, Videos „nicht anfassen“")
    w3 = tempfile.mkdtemp()
    for n in ("IMG_4301.HEIC", "IMG_4301.MOV", "IMG_4302.jpg", "IMG_4302.mov", "clip.mp4", "ohne.heic", "ohne.mov"):
        leer(os.path.join(w3, n))
    leer(os.path.join(w3, "2023", "05", "IMG_4302.jpg"))                       # Zielname des Fotos belegt
    DATEN.update({"img_4301.heic": ("2023:05:01 10:00:00", False, True),
                  "img_4301.mov": ("2023:05:01 08:00:00", False, False),          # Video-Zeit (UTC) anders
                  "img_4302.jpg": ("2023:05:02 10:00:00", False, False),
                  "img_4302.mov": ("2023:06:30 10:00:00", False, False),          # sogar anderer Monat
                  "clip.mp4": ("2023:05:03 10:00:00", False, False), "ohne.heic": (None, False, False),
                  "ohne.mov": ("2023:05:04 10:00:00", False, False)})
    with contextlib.redirect_stdout(io.StringIO()):
        neu = {z["Alt"]: z["Neu"] for z in db.erstelle_einsortier_plan(w3)}
    check("Live-Foto: Video im selben Monatsordner wie das Foto (nicht in „Videos“)",
          neu.get("IMG_4301.HEIC") == os.path.join("2023", "05", "IMG_4301.HEIC")
          and neu.get("IMG_4301.MOV") == os.path.join("2023", "05", "IMG_4301.MOV"), neu)
    check("Live-Foto: Video folgt dem Foto auch in anderen Monat und bekommt denselben Namen („_1“)",
          neu.get("IMG_4302.jpg") == os.path.join("2023", "05", "IMG_4302_1.jpg")
          and neu.get("IMG_4302.mov") == os.path.join("2023", "05", "IMG_4302_1.mov"), neu)
    check("Foto ohne Aufnahmedatum: sein Video bleibt auch liegen", "ohne.heic" not in neu and "ohne.mov" not in neu
          and any(z["Datei"] == "ohne.mov" and z["Grund"].startswith("Live-Foto")
                  for z in db.lies(db.uebrig_datei(w3))), neu)
    check("Loses Video weiterhin nach „Monat\\Videos“", neu.get("clip.mp4") == os.path.join("2023", "05", "Videos",
                                                                                          "clip.mp4"), neu)
    db.EINSORTIEREN_VIDEOS = False
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            neu = {z["Alt"]: z["Neu"] for z in db.erstelle_einsortier_plan(w3)}
    finally:
        db.EINSORTIEREN_VIDEOS = True
    check("„Videos: nicht anfassen“: loses Video bleibt, Video des Live-Fotos geht trotzdem mit",
          "clip.mp4" not in neu and neu.get("IMG_4301.MOV") == os.path.join("2023", "05", "IMG_4301.MOV"), neu)

    print("6) Umbau-Schritt 4: „Kameraname Kopie.jpg“ folgt seinem Original")
    w4 = tempfile.mkdtemp()
    for n in ("DSC08425.jpg", "DSC08425 - Kopie.jpg", "DSC08425 Kopie.JPG", "DSC08426.jpg", "DSC08426 - Kopie.jpg",
              "DSC08427 - Kopie.jpg", "Urlaub - Kopie.jpg"):
        leer(os.path.join(w4, n))
    DATEN.update({"dsc08425.jpg": ("2023:03:19 07:54:21", False, False),
                  "dsc08425 - kopie.jpg": ("2023:03:19 07:54:21", False, False),   # gleiche Sekunde: KEIN Serienbild
                  "dsc08425 kopie.jpg": ("2023:03:19 07:54:21", False, False),
                  "dsc08426.jpg": ("2023:03:20 10:00:00", True, False),            # Original ist Serienbild
                  "dsc08426 - kopie.jpg": ("2023:03:20 10:00:00", True, False),
                  "dsc08427 - kopie.jpg": ("2023:03:21 11:00:00", False, False)})  # Original fehlt
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()):
        neu = {z["Alt"]: z["Neu"] for z in db.erstelle_plan(w4)}
    db.NACH_DATUM_UMBENENNEN = False
    check("Original nach Datum, Kopien folgen mit „_Kopie“ (zweite „_Kopie_1“)",
          neu.get("DSC08425.jpg") == "IMG_20230319_075421.jpg"
          and neu.get("DSC08425 - Kopie.jpg") == "IMG_20230319_075421_Kopie.jpg"
          and neu.get("DSC08425 Kopie.JPG") == "IMG_20230319_075421_Kopie_1.JPG", neu)
    uebrig = {z["Datei"]: z["Grund"] for z in db.lies(db.uebrig_datei(w4))}
    check("Original wird nicht umbenannt (Serienbild): Kopie bleibt auch, mit Grund",
          neu.get("DSC08426 - Kopie.jpg") == "DSC08426-Kopie.jpg"          # nur die übliche Leerzeichen-Regel
          and uebrig.get("DSC08426 - Kopie.jpg", "").startswith("Kopie (Original"),
          (neu, uebrig))
    check("Kopie ohne Original: nach eigenem Aufnahmedatum mit „_Kopie“",
          neu.get("DSC08427 - Kopie.jpg") == "IMG_20230321_110000_Kopie.jpg", neu)
    check("Eigener Name mit „Kopie“ bleibt (nur Leerzeichen bereinigt)", neu.get("Urlaub - Kopie.jpg") == "Urlaub-Kopie.jpg",
          neu)

    print("7) Schritt 203: Kameraname mit Sync-Konfliktkopie daneben behält seinen Namen")
    w5 = tempfile.mkdtemp()
    for n in ("DSCF2986.JPG", "DSCF2986 (# Name clash 2026-01-16 abc #).JPG", "DSCF2986 - Kopie.JPG", "DSCF2987.JPG"):
        leer(os.path.join(w5, n))
    DATEN.update({"dscf2986.jpg": ("2017:07:27 17:03:11", False, False),
                  "dscf2986 - kopie.jpg": ("2017:07:27 17:03:11", False, False),
                  "dscf2987.jpg": ("2017:07:27 17:03:15", False, False)})
    db.NACH_DATUM_UMBENENNEN = True
    with contextlib.redirect_stdout(io.StringIO()):
        plan = db.erstelle_plan(w5)
    db.NACH_DATUM_UMBENENNEN = False
    neu = {z["Alt"]: z["Neu"] for z in plan}
    uebrig = {z["Datei"]: z["Grund"] for z in db.lies(db.uebrig_datei(w5))}
    check("Original mit Konfliktkopie bleibt, steht mit Grund in der Liste", "DSCF2986.JPG" not in neu
          and uebrig.get("DSCF2986.JPG", "").startswith("Konfliktkopie daneben"), (neu, uebrig))
    check("Seine „Kopie“ folgt ihm (bleibt bis auf die Leerzeichen-Regel)",
          neu.get("DSCF2986 - Kopie.JPG") == "DSCF2986-Kopie.JPG"
          and uebrig.get("DSCF2986 - Kopie.JPG", "").startswith("Kopie (Original"), (neu, uebrig))
    check("Konfliktkopie selbst bleibt, Foto ohne Konfliktkopie wird umbenannt",
          not any("Name clash" in a for a in neu) and neu.get("DSCF2987.JPG") == "IMG_20170727_170315.JPG", neu)
finally:
    db.DATUM_LESER, db.NACH_DATUM_UMBENENNEN, db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN = alt

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v35_umbau4.py
# ====================================================================================================
DATEIEN['test_v35_umbau4.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Umbau-Schritt 4 (Schritt 160): „ALLE vorhandenen Tags ersetzen“ nur mit Sicherungsordner, Tag-Editor zeigt GPS 0,0 als
# „ohne GPS“, Knopf „Geschützte in Bibliothek übernehmen“, Synonyme „palms“/„palm tree“, und beim Beenden bleibt nichts
# offen (eigene Fenster zu, laufende ExifTool-Prozesse beendet).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, subprocess, importlib.util, time, json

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
import ft_tageditor, ft_exiftool, gui_gesichter

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Tag-Editor: GPS 0,0 gilt als „ohne GPS“")
check("0, 0 = ohne GPS", not ft_tageditor._editor_hat_gps({"GPSLatitude": 0, "GPSLongitude": 0}))
check("0.0, 0.0 (Text) = ohne GPS", not ft_tageditor._editor_hat_gps({"GPSLatitude": "0.0", "GPSLongitude": "0.0"}))
check("Echte Koordinaten = mit GPS", ft_tageditor._editor_hat_gps({"GPSLatitude": 48.3, "GPSLongitude": 13.4}))
check("Fehlend = ohne GPS", not ft_tageditor._editor_hat_gps({}))
check("editor_info übernimmt das", ft_tageditor.editor_info({"GPSLatitude": 0, "GPSLongitude": 0})["gps"] is False)

print("2) Synonyme „palms“ und „palm tree“ = Palme (Bibliothek-Stand 23)")
check("palm/palms/palm tree(s) -> Palme", all(ft.EINGEBAUTE_SYNONYME.get(k) == "Palme"
                                            for k in ("palm", "palms", "palm tree", "palm trees")))
check("Bibliothek-Stand mindestens 23 (bestehende Bibliotheken bekommen die neuen Einträge)", ft.BIBLIOTHEK_STAND >= 23)

print("3) Beim Beenden: laufende ExifTool-Prozesse werden beendet")
proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
ft_exiftool.LAUFENDE.add(proc)
try:
    n = ft.beende_alle()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass
    check("beende_alle beendet laufende Prozesse", n >= 1 and proc.poll() is not None, (n, proc.poll()))
finally:
    ft_exiftool.LAUFENDE.discard(proc)
    if proc.poll() is None:
        proc.kill()
check("Nach einem normalen Aufruf ist keiner mehr gemerkt", not ft_exiftool.LAUFENDE, ft_exiftool.LAUFENDE)

# --- Oberfläche
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"Oberfläche ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
tmp = tempfile.mkdtemp()
gui.lade_modelle = lambda url: []
antworten = []
gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: antworten.append("FEHLER: " + (a[1] if len(a) > 1 else ""))
gui.messagebox.showwarning = lambda *a, **k: antworten.append("WARNUNG: " + (a[1] if len(a) > 1 else ""))
pf = os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json")
os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()

print("4) „ALLE vorhandenen Tags ersetzen“ nur mit Sicherungsordner")
_haken = app.feld_widgets["ALLE_TAGS_ERSETZEN"][1][-1]
app.vars["SICHERUNG_ORDNER"].set(""); fenster.update()
check("Ohne Sicherungsordner: Häkchen ausgegraut, roter Hinweis",
      _haken.instate(["disabled"]) and "Nur mit Sicherungsordner" in app.alle_tags_hinweis.cget("text")
      and str(app.alle_tags_hinweis.cget("foreground")) == gui.ROT, app.alle_tags_hinweis.cget("text"))
check("… die Modus-Zeile sagt dabei NICHT „wirken in diesem Modus nicht“",
      "wirken in diesem Modus nicht" not in app.modus_info.cget("text"), app.modus_info.cget("text"))
app.vars["SICHERUNG_ORDNER"].set(os.path.join(tmp, "Sicherung")); fenster.update()
check("Mit Sicherungsordner: Häkchen bedienbar, grauer Tipp", not _haken.instate(["disabled"])
      and "Start nur mit Sicherungsordner" in app.alle_tags_hinweis.cget("text"))
# Start-Prüfung: Häkchen an, Sicherungsordner leer -> kein Lauf, Rückfrage mit Weg zu „Sicherungen“
bilder = os.path.join(tmp, "Bilder"); os.makedirs(bilder)
app.vars["BILD_ORDNER"].set(bilder)
app.vars["ALLE_TAGS_ERSETZEN"].set(True)
app.vars["SICHERUNG_ORDNER"].set("")
app.setze_modus("normal")
gui.finde_exiftool = lambda ordner="": ("exiftool.exe", "13.64")
antworten.clear()
app.starten(); fenster.update()
check("Start ohne Sicherungsordner: abgelehnt, Rückfrage nennt den Grund, kein Lauf",
      not app.lauf.laeuft() and any("nur" in a and "Sicherungsordner" in a for a in antworten), antworten)
check("… und wechselt (Antwort „Ja“) zu „Sicherungen“", app.aktive_seite == "sicherungen", app.aktive_seite)
app.vars["ALLE_TAGS_ERSETZEN"].set(False)

print("5) „Geschützte in Bibliothek übernehmen“")
bib = os.path.join(tmp, "Bibliotheken"); os.makedirs(bib)
alt_bib = ft.BIBLIOTHEK_ORDNER
ft.BIBLIOTHEK_ORDNER = bib
try:
    check("Knopf „In Bibliothek übernehmen“ direkt unter dem Feld „Geschützte Tags“",
          app.geschuetzte_knopf.cget("text") == "In Bibliothek übernehmen"
          and app.geschuetzte_knopf.grid_info()["column"] == app.vars["GESCHUETZTE_TAGS"].grid_info()["column"]
          and app.synonyme_knopf.grid_info()["column"] == app.vars["TAG_SYNONYME"].grid_info()["column"])
    app.zeige_reiter("Schlagwörter")
    fenster.update()
    _rechts = lambda w: w.winfo_rootx() + w.winfo_width()
    _oeffnen = app.geschuetzte_knopf.master.grid_slaves(row=2, column=0)[0]      # Zeile „Bibliotheken: … [öffnen]“
    check("Alle drei Knöpfe der Karte rechtsbündig unter ihrem Feld (Nutzer: „das sollte gleich sein“)",
          all(abs(_rechts(k) - _rechts(app.vars[f])) <= 2 for k, f in
              ((app.synonyme_knopf, "TAG_SYNONYME"), (app.geschuetzte_knopf, "GESCHUETZTE_TAGS")))
          and abs(_rechts(_oeffnen) - _rechts(app.vars["UNERWUENSCHTE_TAGS"])) <= 2,
          [(_rechts(k), _rechts(app.vars[f])) for k, f in ((app.synonyme_knopf, "TAG_SYNONYME"),
                                                          (app.geschuetzte_knopf, "GESCHUETZTE_TAGS"))])
    app.vars["GESCHUETZTE_TAGS"].delete("1.0", "end")
    antworten.clear()
    check("Leeres Feld: nur Hinweis", app.geschuetzte_in_bibliothek() is None
          and any("nichts zum Übernehmen" in a for a in antworten), antworten)
    app.vars["GESCHUETZTE_TAGS"].insert("1.0", "Firmenfeier, Messe")
    n = app.geschuetzte_in_bibliothek()
    inhalt = open(os.path.join(bib, "de", "Geschuetzte_Tags.txt"), encoding="utf-8-sig").read()   # Schritt 236
    check("2 Tags übernommen, Feld leer", n == 2 and "Firmenfeier" in inhalt and "Messe" in inhalt
          and not app.vars["GESCHUETZTE_TAGS"].get("1.0", "end").strip(), (n, inhalt))
    app.vars["GESCHUETZTE_TAGS"].insert("1.0", "Messe, Dienstreise")
    antworten.clear()
    n = app.geschuetzte_in_bibliothek()
    check("Schon vorhandener Tag wird nicht doppelt eingetragen", n == 1
          and open(os.path.join(bib, "de", "Geschuetzte_Tags.txt"), encoding="utf-8-sig").read().lower().count("messe") == 1
          and any("(1 stand dort schon)" in a for a in antworten), antworten)
finally:
    ft.BIBLIOTHEK_ORDNER = alt_bib

print("5b) Tag-Editor: Fotos | Ordnerbaum | Bearbeiten (Nutzer: „Nebeneinander rechts“), Platz geht an die Fotos")
app.vars["BILD_ORDNER"].set(bilder)
app.tageditor_oeffnen(); fenster.update()
te = app.tageditor_fenster
pw = te.bereiche[0].master
_reihe = [str(p) for p in pw.panes()]
check("Reihenfolge der Bereiche: Ordnerbaum ganz links, Fotos, Bearbeiten (Schritt 177)",
      _reihe == [str(b) for b in te.bereiche] and str(te.baum).startswith(str(te.bereiche[0]))
      and str(te.b_schreiben).startswith(str(te.bereiche[2])), _reihe)
check("Nur der Fotobereich wächst (Gewichte 0/1/0)",
      [int(pw.pane(b, "weight")) for b in te.bereiche] == [0, 1, 0])
te.fenster.state("normal"); te.fenster.geometry("1000x620"); fenster.update(); fenster.update_idletasks()
_og, _bg = te.ort_rahmen, te.beschr.master
check("Kleines Fenster: „Ort der Auswahl“ und Beschreibung voll sichtbar, die Tagliste schrumpft (kein schwarzer Balken)",
      _og.winfo_height() >= _og.winfo_reqheight() and _bg.winfo_height() >= _bg.winfo_reqheight()
      and te.tags_rahmen.winfo_height() < te.tags_rahmen.winfo_reqheight(),
      (_og.winfo_height(), _og.winfo_reqheight(), te.tags_rahmen.winfo_height(), te.tags_rahmen.winfo_reqheight()))
check("Reihenfolge rechts: Tags über Beschreibung über Ort",
      te.tags_rahmen.winfo_y() < _bg.winfo_y() < _og.winfo_y())
# Schritt 169: MIT Vorschaubild (ein Foto markiert) - die Vorschau ist nur so hoch, wie Platz ist
_zeile = int(gui.ttk.Style().lookup("Ordner.Treeview", "rowheight") or 24)
for _geo in ("1000x620", "1300x820", "1500x1000"):
    te.fenster.geometry(_geo); fenster.update(); fenster.update_idletasks()
    _h = te._vorschau_hoehe()
    _bild = tk.PhotoImage(width=440, height=max(_h, 1))
    te.vorschau.configure(image=_bild if _h else ""); fenster.update(); fenster.update_idletasks()
    check(f"{_geo} mit Vorschau ({_h} px): Ort und Beschreibung voll, Vorschau höchstens {te.VORSCHAU[1]} px"
          + ("" if _geo == "1000x620" else ", Tagliste mindestens 3 Zeilen"),
          _og.winfo_height() >= _og.winfo_reqheight() and _bg.winfo_height() >= _bg.winfo_reqheight()
          and _h <= te.VORSCHAU[1] and (_geo == "1000x620" or te.tagliste.winfo_height() >= 3 * _zeile),
          (_h, _og.winfo_height(), _og.winfo_reqheight(), te.tagliste.winfo_height(), _zeile))
te.vorschau.configure(image="")
# Schritt 171: Tag-Editor schließen -> Hauptfenster kommt nach vorne (auch aus der Taskleiste)
fenster.iconify(); fenster.update()
te.zerstoeren(); fenster.update()
check("Tag-Editor geschlossen: Hauptfenster wiederhergestellt und vorne", fenster.state() == "normal"
      and not te.fenster.winfo_exists(), fenster.state())

print("5c) Zahl-Schild „Gesichter“ wird aufgefrischt (Schritt 162)")
_aufrufe = []
_alt_status = app.gesichter_status_zeigen
app.gesichter_status_zeigen = lambda **k: _aufrufe.append(k.get("erzwingen", False))
app.vars["BILD_ORDNER"].set(bilder + "x"); app.vars["BILD_ORDNER"].set(bilder)
_ende = time.time() + 1.5
while time.time() < _ende:                       # ganze Wartezeit zählen (Doppelte würden auffallen)
    fenster.update(); time.sleep(0.05)
check("Anderer Bilderordner: Stand neu ermittelt (einmal, nach kurzer Pause)", len(_aufrufe) == 1, _aufrufe)
_aufrufe.clear()
# Schritt 175: Tippen - nach einer kurzen Pause genau EINMAL (nicht erst beim Verlassen des Felds: ein Klick auf die
# eigenen Knöpfe verlässt es nicht, „Namen lernen“ blieb sonst gesperrt)
for _t in ("C", "C:", "C:\\", bilder):
    app.vars["BILD_ORDNER"].set(_t)
_ende = time.time() + 1.5
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)
check("Tippen im Feld Bilderordner: nach der Pause genau einmal aufgefrischt, ohne Verlassen des Felds",
      len(_aufrufe) == 1, _aufrufe)
_aufrufe.clear()
_fake_fenster = tk.Toplevel(fenster)
_fake = types.SimpleNamespace(fenster=_fake_fenster, app=app)
gui.GesichterFenster._bei_zerstoeren(_fake, types.SimpleNamespace(widget=_fake_fenster))
_ende = time.time() + 1
while time.time() < _ende and not _aufrufe:
    fenster.update(); time.sleep(0.05)
check("Fenster „Gesichter zuordnen“ geschlossen: Stand neu ermittelt (Daten geändert = erzwungen)",
      _aufrufe == [True], _aufrufe)
_aufrufe.clear()
gui.GesichterFenster._bei_zerstoeren(_fake, types.SimpleNamespace(widget=object()))
app.beendet = True
gui.GesichterFenster._bei_zerstoeren(_fake, types.SimpleNamespace(widget=_fake_fenster))
app.beendet = False
fenster.update(); time.sleep(0.3); fenster.update()
check("… nicht für Kind-Elemente und nicht beim Beenden", _aufrufe == [], _aufrufe)
_fake_fenster.destroy()
_aufrufe.clear()
app.lauf_beendet()
check("Am Ende jeder Aufgabe (auch „Ordner bereinigen“) wird der Stand ermittelt (Schritt 163)", _aufrufe == [True],
      _aufrufe)
app.gesichter_status_zeigen = _alt_status

print("5d) Kein Auffrischen während eines Laufs, ohne Gesichter-Daten nur auf der Seite „Gesichter“ (Schritt 163)")
import threading as _th
_halt = _th.Event()
app.lauf.thread = _th.Thread(target=_halt.wait, daemon=True); app.lauf.thread.start()
_thr = getattr(app, "_gs_thread", None)
app.gesichter_status_zeigen()
check("Während eines Laufs: nichts ermittelt", getattr(app, "_gs_thread", None) is _thr)
_halt.set(); app.lauf.thread.join(); app.lauf.thread = None
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "leer_appdata")
try:
    check("hat_daten: ohne Lernsammlung und Ordnerdaten False", not ft.hat_daten(bilder))
    app.zeige_seite("sicherungen"); fenster.update()
    app.setze_nav_zahl("gesichter", 5)
    _thr = getattr(app, "_gs_thread", None)
    app.gesichter_status_zeigen()
    check("Ohne Gesichter-Daten außerhalb der Seite: keine Berechnung, Schild aus",
          getattr(app, "_gs_thread", None) is _thr and not app.nav_zahl["gesichter"].winfo_manager())
    os.makedirs(os.path.dirname(ft.sammlung_pfad()), exist_ok=True)
    open(ft.sammlung_pfad(), "wb").close()
    check("hat_daten (Schritt 169): Lernsammlung allein zählt nicht – kein Durchsuchen ungesuchter Ordner",
          not ft.hat_daten(bilder))
    _idx = os.path.join(ft.daten_ordner(), "ordner_" + ft.ordner_kennung(bilder), "index.json")
    os.makedirs(os.path.dirname(_idx), exist_ok=True)
    open(_idx, "w").write("{}")
    check("hat_daten: mit Daten zu DIESEM Ordner True", ft.hat_daten(bilder) and not ft.hat_daten(bilder + "_anders"))
    # Schritt 175: höchstens EINE Ermittlung; gleiche Anfragen werden übergangen, eine erzwungene einmal nachgeholt
    _sperre = _th.Event(); _staende = []
    _alt_stand = gui.App.gesichter_stand
    gui.App.gesichter_stand = staticmethod(lambda o, b=None, abbruch=None: (_staende.append(o), _sperre.wait(5),
                                                                            {"verfuegbar": False, "grund": "Test"})[2])

    def _pumpen(sek):
        _e = time.time() + sek
        while time.time() < _e:
            fenster.update(); time.sleep(0.05)
    try:
        app._gs_fertig_zeit = 0
        app.gesichter_status_zeigen(); app.gesichter_status_zeigen(); app.gesichter_status_zeigen()
        time.sleep(0.2)
        check("Drei gleiche Anforderungen während einer Ermittlung: nur eine rechnet", len(_staende) == 1, _staende)
        _sperre.set(); _pumpen(0.8)
        check("… und danach nicht noch einmal (Seitenwechsel/Programmstart doppelt)", len(_staende) == 1, _staende)
        app.gesichter_status_zeigen()
        _pumpen(0.4)
        check("Gleiche Anfrage gleich danach (z. B. Seite wieder zeigen): übergangen", len(_staende) == 1, _staende)
        _sperre.clear()
        app.gesichter_status_zeigen(erzwingen=True)
        time.sleep(0.2)
        app.gesichter_status_zeigen(erzwingen=True)          # Daten geändert, während die Ermittlung läuft
        _sperre.set(); _pumpen(1.0)
        check("Erzwungen (Daten geändert): rechnet, eine weitere erzwungene wird genau einmal nachgeholt",
              len(_staende) == 3, _staende)
    finally:
        gui.App.gesichter_stand = _alt_stand
        _sperre.set()
    # Abbruch: eine überholte Ermittlung endet sofort ohne Ergebnis
    check("gesichter_stand bricht ab, wenn die Anfrage überholt ist", gui.App.gesichter_stand(
        bilder, None, abbruch=lambda: True) is None)
    app.vars["BILD_ORDNER"].set('"' + bilder + '"')
    check("Pfad in Anführungszeichen („Als Pfad kopieren“) wird wie bei Läufen gelesen",
          os.path.normcase(app._gs_pfad("BILD_ORDNER")) == os.path.normcase(os.path.abspath(bilder)))
    app.vars["BILD_ORDNER"].set(bilder)
finally:
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
# Programmstart: Stand wird von selbst ermittelt (nicht erst beim Besuch der Seite)
_start_aufrufe = []
_klassen_alt = gui.App.gesichter_status_zeigen
gui.App.gesichter_status_zeigen = lambda self, **k: _start_aufrufe.append(1)
try:
    _f2 = tk.Toplevel(root); _f2.withdraw()
    _app2 = gui.App(_f2, os.path.join(tmp, "zweit", "e.json"))
    _ende = time.time() + 2.5
    while time.time() < _ende:
        _f2.update(); time.sleep(0.05)
    check("Programmstart: Stand wird von selbst ermittelt – genau einmal (Schritt 169: kein Doppel)",
          len(_start_aufrufe) == 1, _start_aufrufe)
    _f2.destroy()
finally:
    gui.App.gesichter_status_zeigen = _klassen_alt

print("5e) Seitenleiste: echtes Zahnrad bei „Technik & System“ (Schritt 163, Nutzer: „zu sehr nach einer Blume“)")
_sym = app.nav["system"][1]
_f = gui.gui_stil.symbol_schrift(fenster, 12)
if _f:
    check("Zahnrad aus der Windows-Symbolschrift, gleiche Breite wie die anderen Symbole",
          _sym.cget("text") == gui.gui_stil.ZAHNRAD and _f[0] in str(_sym.cget("font"))
          and abs(_sym.winfo_reqwidth() - app.nav["sicherungen"][1].winfo_reqwidth()) <= 6,
          (_sym.cget("text"), _sym.cget("font"), _sym.winfo_reqwidth(), app.nav["sicherungen"][1].winfo_reqwidth()))
else:
    check("Ohne Symbolschrift: bisheriges Zeichen", _sym.cget("text") == "⚙")

print("5f) Symbol auch im Seitenkopf, Titel aller Seiten an derselben Stelle (Schritt 164)")
_seiten = [s[0] for s in gui.gui_stil.SEITEN]
check("Jede Seite hat ihr Symbol links im Kopf, gleich wie in der Seitenleiste",
      all(app.kopf_symbole[s].cget("text") == app.nav[s][1].cget("text") for s in _seiten),
      {s: (app.kopf_symbole[s].cget("text"), app.nav[s][1].cget("text")) for s in _seiten})
_xs = set()
fenster.deiconify(); fenster.update()               # Positionen rechnet Tk nur für abgebildete Fenster (alpha 0)
for s in _seiten:
    app.zeige_seite(s); fenster.update(); fenster.update_idletasks()
    _xs.add(app.kopf_symbole[s].master.grid_slaves(row=0, column=1)[0].winfo_x())
check("Titel beginnt auf allen Seiten an derselben Stelle", len(_xs) == 1, _xs)

print("5g) Knopf „Standard“ bei den Pfaden unter „Technik & System“ (Schritt 165)")
app.vars["SICHERUNG_ORDNER"].set(""); app.vars["EXIFTOOL_ORDNER"].set(r"D:\irgendwo")
app.standard_knoepfe["SICHERUNG_ORDNER"].invoke(); app.standard_knoepfe["EXIFTOOL_ORDNER"].invoke()
check("Sicherungsordner zurück auf die Vorgabe (Benutzerordner\\Fotiqueta_Sicherung), ExifTool-Ordner leer",
      app.vars["SICHERUNG_ORDNER"].get() == os.path.join(os.path.expanduser("~"), "Fotiqueta_Sicherung")
      and app.vars["EXIFTOOL_ORDNER"].get() == "", (app.vars["SICHERUNG_ORDNER"].get(), app.vars["EXIFTOOL_ORDNER"].get()))
fenster.update()
_bib = app.bibliothek_pfad_feld
check("Bibliotheken-Pfad: nur Anzeige, grau hinterlegt, kein „Standard“ (Schritt 172)",
      _bib.instate(["readonly"]) and "BIBLIOTHEK_ORDNER" not in app.standard_knoepfe
      and gui.ttk.Style().lookup("TEntry", "fieldbackground", ["readonly"]) == gui.gui_stil.NUR_LESEN_GRUND,
      gui.ttk.Style().lookup("TEntry", "fieldbackground", ["readonly"]))
check("… und „Alle Tags ersetzen“ ist damit wieder bedienbar",
      not app.feld_widgets["ALLE_TAGS_ERSETZEN"][1][-1].instate(["disabled"]))

print("5h) Gesichter-Daten: Laden schließt die Datei, Ersetzen wiederholt, Löschen meldet ehrlich (Schritt 169)")
import numpy as _np
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "appdata_5h")
try:
    _ord = os.path.join(tmp, "Gesichter_5h"); os.makedirs(_ord)
    _od = ft.OrdnerDaten(_ord)
    for _i in range(300):
        _od.g[_i] = {"rel": f"f{_i}.jpg", "v": _np.full(128, _i, _np.float32), "box": _np.zeros(4, _np.float32),
                     "breite": 90.0, "schaerfe": 150.0, "lang": 2000.0, "name": "", "groesse": (100, 100)}
    _od.speichere()
    _t0 = time.time(); _od2 = ft.OrdnerDaten(_ord); _dauer = time.time() - _t0
    check("300 Gesichter: alle gelesen, Werte richtig, schnell (Felder nur einmal gelesen)",
          len(_od2.g) == 300 and float(_od2.g[299]["v"][0]) == 299.0 and _dauer < 1.0, _dauer)
    _np.savez_compressed(_od2.daten_datei + ".x.npz", id=_np.arange(1))
    try:
        os.replace(_od2.daten_datei + ".x.npz", _od2.daten_datei)
        check("Nach dem Laden ist die Datei wieder frei (anderer Thread kann speichern)", True)
    except PermissionError as e:
        check("Nach dem Laden ist die Datei wieder frei (anderer Thread kann speichern)", False, e)
    _versuche = []
    _echt = os.replace
    def _kurz_gesperrt(a, b):
        _versuche.append(1)
        if len(_versuche) < 3:
            raise PermissionError(5, "Zugriff verweigert")
        return _echt(a, b)
    _alt_pause, ft.DATEN_ERSETZEN_PAUSE = ft.DATEN_ERSETZEN_PAUSE, 0.01
    os.replace = _kurz_gesperrt
    try:
        _od2.speichere_entscheidungen()
        check("Kurz gesperrte Datei: Ersetzen wird wiederholt statt abzubrechen", len(_versuche) == 3, _versuche)
    finally:
        os.replace = _echt
        ft.DATEN_ERSETZEN_PAUSE = _alt_pause
    _n, _uebrig = ft.loesche_lernsammlung()
    check("Löschen: Anzahl gelöscht, nichts übrig, Ordner weg",
          _n >= 3 and _uebrig == [] and not os.path.exists(ft.daten_ordner()), (_n, _uebrig))
finally:
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
_seiten_gezeigt = []
_fake_app = types.SimpleNamespace(zeige_seite=_seiten_gezeigt.append, root=types.SimpleNamespace(
    deiconify=lambda: None, lift=lambda: None))
gui.GesichterFenster.einstellungen(types.SimpleNamespace(app=_fake_app))
check("Fenster „Gesichter zuordnen“ › „Einstellungen …“ zeigt die Seite „Gesichter“", _seiten_gezeigt == ["gesichter"])

print("5i) „In Fotos schreiben“: Hauptfenster kommt nach vorne (Schritt 170)")
_ruf = []
_root_fake = types.SimpleNamespace(state=lambda: "iconic", deiconify=lambda: _ruf.append("deiconify"),
                                   lift=lambda: _ruf.append("lift"), focus_force=lambda: _ruf.append("fokus"))
_app_fake = types.SimpleNamespace(zeige_seite=lambda s: _ruf.append("seite:" + s), root=_root_fake, beendet=False)
gui.GesichterFenster.hauptfenster_zeigen(types.SimpleNamespace(app=_app_fake))
check("Minimiertes Hauptfenster: wiederhergestellt, vorne, Seite „Gesichter“ (Fortschritt sichtbar)",
      _ruf == ["seite:gesichter", "deiconify", "lift", "fokus"], _ruf)
_ruf.clear(); _app_fake.beendet = True
gui.GesichterFenster.hauptfenster_zeigen(types.SimpleNamespace(app=_app_fake))
check("… nicht beim Beenden des Programms", _ruf == [], _ruf)
# Schritt 171: auch beim normalen Schließen von „Gesichter zuordnen“ („Später“ bzw. nichts offen)
_ruf.clear(); _app_fake.beendet = False
_gf_fake = types.SimpleNamespace(app=_app_fake, gross=None, fenster=types.SimpleNamespace(destroy=lambda: _ruf.append("zu")),
                                 offene_namen_fragen=lambda beim: "spaeter")
_gf_fake.hauptfenster_zeigen = lambda seite="gesichter": gui.GesichterFenster.hauptfenster_zeigen(_gf_fake, seite)
gui.GesichterFenster.schliessen(_gf_fake)
check("„Gesichter zuordnen“ schließen: Fenster zu, dann Hauptfenster vorne – ohne Seitenwechsel (Schritt 175)",
      _ruf == ["zu", "deiconify", "lift", "fokus"], _ruf)
# Schritt 175: Seite nur wechseln, wenn die sichtbare keinen Fortschritt zeigt
_ruf.clear()
_app_fake.aktive_seite, _app_fake.ablagen = "taggen", {"taggen": object()}
gui.gui_dialoge.hauptfenster_zeigen(_app_fake, "gesichter")
check("Sichtbare Seite mit Fortschritt („Fotos taggen“): kein Seitenwechsel", "seite:gesichter" not in _ruf, _ruf)
_ruf.clear(); _app_fake.aktive_seite = "tageditor"
gui.gui_dialoge.hauptfenster_zeigen(_app_fake, "taggen")
check("Seite ohne Fortschritt („Tag-Editor“): Wechsel zu einer Seite mit Fortschritt", _ruf[:1] == ["seite:taggen"], _ruf)
# Esc im Fenster „Gesichter zuordnen“ geht über „Schließen“ (Rückfrage, Hauptfenster vorne)
_esc = []
_win = tk.Toplevel(fenster)
class _GFErsatz:
    def __getattr__(self, name):                          # alle übrigen Methoden: tun nichts
        return lambda *a, **k: None
_gf2 = _GFErsatz()
_gf2.fenster, _gf2.schliessen = _win, (lambda: _esc.append("schliessen"))
_gf2.tasten_binden = gui.GesichterFenster.tasten_binden.__get__(_gf2)
try:
    _gf2.tasten_binden(_win)
    _win.deiconify(); _win.focus_force(); _win.update()
    _win.event_generate("<KeyPress-Escape>", when="now"); fenster.update()
except Exception as _e:
    _esc.append(repr(_e))
check("Esc im Fenster „Gesichter zuordnen“ = „Schließen“", _esc == ["schliessen"] and _win.winfo_exists(), _esc)
_win.destroy()

print("5j) Umzug auf einen neuen Rechner: Alles exportieren / importieren (Schritt 173)")
import zipfile as _zf
_alt_appdata, _alt_bib = os.environ.get("APPDATA"), ft.BIBLIOTHEK_ORDNER
try:
    # „alter Rechner“
    os.environ["APPDATA"] = os.path.join(tmp, "rechner_alt")
    ft.BIBLIOTHEK_ORDNER = os.path.join(tmp, "rechner_alt", "Fotiqueta", "Bibliotheken")
    os.makedirs(ft.BIBLIOTHEK_ORDNER)
    open(os.path.join(ft.BIBLIOTHEK_ORDNER, "Eigene_Synonyme.txt"), "w", encoding="utf-8").write("waller = Wels\n")
    open(os.path.join(ft.BIBLIOTHEK_ORDNER, "Geschuetzte_Tags.txt"), "w", encoding="utf-8").write("Firmenfeier\n")
    os.makedirs(ft.daten_ordner()); open(ft.sammlung_pfad(), "wb").write(b"npz")
    open(ft._editor_einstellungs_pfad(), "w", encoding="utf-8").write('{"kachel": 240}')
    app.vars["TAG_ANZAHL"].set("7"); app.vars["BILD_ORDNER"].set(bilder)
    app.vars["FOTO_BIBLIOTHEK"].set(os.path.join(tmp, "gibt_es_nicht_mehr"))
    _sich5j = os.path.join(tmp, "Sicherung_5j"); os.makedirs(_sich5j, exist_ok=True)
    app.vars["SICHERUNG_ORDNER"].set(_sich5j)                 # unabhängig vom echten Benutzerprofil
    app.vars["GESICHT_VORSCHLAEGE"].set(1)                    # Regler (IntVar) - muss den Umzug überstehen
    _zip = os.path.join(tmp, "Fotiqueta_Export.zip")
    _info = app.alles_exportieren(pfad=_zip, mit_gesichter=True)
    with _zf.ZipFile(_zip) as _z:
        _namen = _z.namelist()
    check("Export: Einstellungen, Bibliotheken, Tag-Editor, Gesichter in EINER ZIP – nichts vom alten Rechner",
          {"fotiqueta_umzug.json", "gui_einstellungen.json", "tag_editor.json", "Bibliotheken/Eigene_Synonyme.txt",
           "Bibliotheken/Geschuetzte_Tags.txt", "Gesichter/sammlung.npz"} <= set(_namen)
          and not any("fenster" in n or "Protokolle" in n or "Einstellungs_Sicherungen" in n for n in _namen)
          and _info["bibliotheken"] == 2 and _info["gesichter"] == 1, _namen)
    _ohne = os.path.join(tmp, "ohne.zip")
    app.alles_exportieren(pfad=_ohne, mit_gesichter=False)
    with _zf.ZipFile(_ohne) as _z:
        check("Export ohne Gesichter-Daten enthält keine", not any(n.startswith("Gesichter/") for n in _z.namelist()))
    # „neuer Rechner“: leer, andere Werte
    os.environ["APPDATA"] = os.path.join(tmp, "rechner_neu")
    ft.BIBLIOTHEK_ORDNER = os.path.join(tmp, "rechner_neu", "Fotiqueta", "Bibliotheken")
    app.vars["TAG_ANZAHL"].set("3"); app.vars["GESICHT_VORSCHLAEGE"].set(0)
    # beschädigte Kopie (ein Byte im Inhalt verfälscht): nichts darf sich ändern
    _kaputt = os.path.join(tmp, "kaputt.zip")
    _roh = bytearray(open(_zip, "rb").read())
    with _zf.ZipFile(_zip) as _z:
        _inf = _z.getinfo("Bibliotheken/Eigene_Synonyme.txt")
    _start = _inf.header_offset + 30 + len(_inf.filename.encode("utf-8")) + len(_inf.extra)
    _roh[_start] ^= 0xFF
    open(_kaputt, "wb").write(bytes(_roh))
    os.makedirs(ft.daten_ordner(), exist_ok=True); open(ft.sammlung_pfad(), "wb").write(b"eigene")
    antworten.clear()
    check("Beschädigte Export-Datei: Import abgelehnt (Meldung), nichts geändert – eigene Gesichter-Daten bleiben",
          app.alles_importieren(pfad=_kaputt, bestaetigt=True) is None and open(ft.sammlung_pfad(), "rb").read() == b"eigene"
          and app.vars["TAG_ANZAHL"].get() == "3" and any("FEHLER" in a and "nichts geändert" in a for a in antworten),
          antworten[-1:])
    antworten.clear()
    _info = app.alles_importieren(pfad=_zip, bestaetigt=True)
    # Schritt 236: eine Export-Datei von V26.11.30 (Bibliotheken ohne Sprachordner) - beim Laden ziehen sie nach „de“
    ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    _de = os.path.join(ft.BIBLIOTHEK_ORDNER, "de")
    check("Import: Bibliotheken, Tag-Editor und Gesichter-Daten auf dem neuen Rechner, Einstellungen übernommen",
          _info and os.path.isfile(os.path.join(_de, "Eigene_Synonyme.txt"))
          and "Firmenfeier" in open(os.path.join(_de, "Geschuetzte_Tags.txt"), encoding="utf-8").read()
          and "waller = Wels" in open(os.path.join(_de, "Eigene_Synonyme.txt"), encoding="utf-8").read()
          and os.path.isfile(ft.sammlung_pfad()) and os.path.isfile(ft._editor_einstellungs_pfad())
          and app.vars["TAG_ANZAHL"].get() == "7",
          repr(open(os.path.join(_de, "Geschuetzte_Tags.txt"), encoding="utf-8").read()[:300]))
    check("Import nennt Ordner, die es hier nicht gibt (Foto-Bibliothek), und sichert vorher den bisherigen Stand",
          [k for k, _ in _info["fehlend"]] == ["FOTO_BIBLIOTHEK"] and os.path.isfile(_info["sicherung"])
          and any("Foto-Bibliothek" in a and "gibt es auf diesem Rechner nicht" in a for a in antworten),
          (_info["fehlend"], antworten[-1:]))
    check("Regler „Vorschläge“ übersteht den Umzug (vorher immer zurück auf die Vorgabe)",
          int(app.vars["GESICHT_VORSCHLAEGE"].get()) == 1, app.vars["GESICHT_VORSCHLAEGE"].get())
    # untergeschobene Datei: fremdes Programm und fremde Pfade/Adressen werden nicht übernommen
    _alt_exif = app.vars["EXIFTOOL_ORDNER"].get()
    _fremd = os.path.join(tmp, "fremd.zip")
    with _zf.ZipFile(_fremd, "w") as _z:
        _z.writestr("fotiqueta_umzug.json", "{}")
        _z.writestr("gui_einstellungen.json", json.dumps({"EXIFTOOL_ORDNER": "~\\AppData\\Roaming\\Fotiqueta\\Bibliotheken",
                                                          "LM_STUDIO_URL": "http://10.0.0.5:1234/v1", "TAG_ANZAHL": "5"}))
        _z.writestr("Bibliotheken/exiftool.exe", "MZ"); _z.writestr("Bibliotheken/Neue_Woerter.txt", "Wort\n")
    antworten.clear()
    _info2 = app.alles_importieren(pfad=_fremd, bestaetigt=True)
    check("Untergeschobene Datei: kein Programm in den Bibliotheken, ExifTool-Ordner und fremde KI-Adresse NICHT "
          "übernommen (und gemeldet), Textbibliothek schon",
          not os.path.exists(os.path.join(ft.BIBLIOTHEK_ORDNER, "exiftool.exe"))
          and any(os.path.isfile(os.path.join(ft.BIBLIOTHEK_ORDNER, *t)) for t in (("Neue_Woerter.txt",), ("de", "Neue_Woerter.txt")))
          and app.vars["EXIFTOOL_ORDNER"].get() == _alt_exif and "10.0.0.5" not in app.vars["LM_STUDIO_URL"].get()
          and app.vars["TAG_ANZAHL"].get() == "5"
          and {k for k, _ in _info2["nicht_uebernommen"]} == {"EXIFTOOL_ORDNER", "LM_STUDIO_URL"}
          and any("nicht übernommen" in a for a in antworten), (_info2, antworten[-1:]))
    # Datenschutz: Sicherungen vor dem Import - höchstens 3, Gesichter nur wenn ersetzt, „Löschen“ entfernt sie
    _sich = gui.gui_einstellungen.auto_sicherungs_ordner(app.einstellungs_pfad)
    _vor = sorted(n for n in os.listdir(_sich) if n.startswith("Vor_Import_"))
    check("Höchstens 3 Sicherungen vor einem Import werden aufgehoben", 1 <= len(_vor) <= 3, _vor)
    with _zf.ZipFile(os.path.join(_sich, _vor[-1])) as _z:
        check("Sicherung vor einem Import OHNE Gesichter-Daten enthält keine Gesichter-Daten",
              not any(n.startswith("Gesichter/") for n in _z.namelist()), _vor[-1])
    _mit = gui.gui_einstellungen.vor_import_mit_gesichtern(app.einstellungs_pfad)
    app.gesichter_daten_loeschen()
    check("„Gesichter-Daten löschen“ entfernt auch Sicherungen vor einem Import mit Gesichter-Daten",
          not any(os.path.exists(p) for p in _mit) and not gui.gui_einstellungen.vor_import_mit_gesichtern(
              app.einstellungs_pfad), _mit)
    # manipulierte ZIP: nichts außerhalb der Fotiqueta-Ordner schreiben
    _boese = os.path.join(tmp, "boese.zip")
    with _zf.ZipFile(_boese, "w") as _z:
        _z.writestr("fotiqueta_umzug.json", "{}"); _z.writestr("gui_einstellungen.json", "{}")
        _z.writestr("../ausserhalb.txt", "x"); _z.writestr("Bibliotheken/../../ausserhalb2.txt", "x")
        _z.writestr("C:/Windows/x.txt", "x"); _z.writestr("irgendwas.exe", "x")
    gui.gui_einstellungen.importiere_alles(_boese, app.einstellungs_pfad)
    check("Manipulierte ZIP („..“, Laufwerk, Fremdes): nichts außerhalb geschrieben",
          not os.path.exists(os.path.join(tmp, "ausserhalb.txt")) and not os.path.exists(
              os.path.join(tmp, "rechner_neu", "ausserhalb2.txt"))
          and not os.path.exists(os.path.join(os.path.dirname(app.einstellungs_pfad), "irgendwas.exe")))
    _keine = os.path.join(tmp, "keine.zip")
    with _zf.ZipFile(_keine, "w") as _z:
        _z.writestr("bild.jpg", "x")
    try:
        gui.gui_einstellungen.lies_umzug(_keine); _ok = False
    except ValueError:
        _ok = True
    check("Eine fremde ZIP wird als „kein Fotiqueta-Export“ abgelehnt", _ok)
    _liste = os.path.join(tmp, "liste.zip")
    with _zf.ZipFile(_liste, "w") as _z:
        _z.writestr("fotiqueta_umzug.json", "[]"); _z.writestr("gui_einstellungen.json", "{}")
    try:
        gui.gui_einstellungen.lies_umzug(_liste); _ok = False
    except ValueError:
        _ok = True
    check("Kennung ohne gültigen Inhalt: abgelehnt (keine stille Ausnahme)", _ok)
    # Export: Datei mit Datum vor 1980 bricht nicht ab; scheitert das Schreiben, bleibt keine halbe .tmp
    _alt_d = os.path.join(ft.BIBLIOTHEK_ORDNER, "Alt.txt"); open(_alt_d, "w").write("x")
    os.utime(_alt_d, (100000000, 100000000))                 # 1973
    _z1980 = os.path.join(tmp, "z1980.zip")
    gui.gui_einstellungen.exportiere_alles({}, _z1980)
    check("Export mit Datei von 1973: geht", _zf.is_zipfile(_z1980))
    _alt_write = _zf.ZipFile.write
    _zf.ZipFile.write = lambda *a, **k: (_ for _ in ()).throw(OSError("Datenträger voll"))
    try:
        gui.gui_einstellungen.exportiere_alles({}, os.path.join(tmp, "voll.zip")); _ok = False
    except OSError:
        _ok = True
    finally:
        _zf.ZipFile.write = _alt_write
    check("Export scheitert: Fehler gemeldet, keine halbe „….zip.tmp“ zurückgelassen",
          _ok and not os.path.exists(os.path.join(tmp, "voll.zip.tmp")) and not os.path.exists(os.path.join(tmp, "voll.zip")))
finally:
    ft.BIBLIOTHEK_ORDNER = _alt_bib
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
# Schritt 174: Vorschlag im Dateidialog ist der Ordner „Downloads“ (nicht „Dokumente“)
_dl = gui.gui_system.download_ordner()
_start_ordner = []
_alt_save, _alt_open = gui.filedialog.asksaveasfilename, gui.filedialog.askopenfilename
gui.filedialog.asksaveasfilename = lambda **k: (_start_ordner.append(k.get("initialdir")), "")[1]
gui.filedialog.askopenfilename = lambda **k: (_start_ordner.append(k.get("initialdir")), "")[1]
try:
    app.alles_exportieren(mit_gesichter=False); app.alles_importieren(); app.einstellungen_sichern()
finally:
    gui.filedialog.asksaveasfilename, gui.filedialog.askopenfilename = _alt_save, _alt_open
check("Export, Import und „Einstellungen sichern“ schlagen den Ordner „Downloads“ vor",
      os.path.isdir(_dl) and _start_ordner == [_dl, _dl, _dl], (_dl, _start_ordner))
check("Knöpfe „Alles exportieren …“ / „Alles importieren …“ unter „Technik & System › Programm“",
      "export" in app.programm_knoepfe and "import" in app.programm_knoepfe)       # Schritt 220: Schlüssel

print("5k) Schritt 179: Rückfragen nie außerhalb des Bildschirms (Fenster minimiert oder weit draußen)")
import gui_dialoge as _gd
_bereich = gui.gui_system.arbeitsbereich_bei(fenster.winfo_pointerx(), fenster.winfo_pointery(), fenster)
def _drin(x, y, d):
    l, o, r, u = gui.gui_system.arbeitsbereich_bei(x, y, d)
    return l <= x <= r - d.winfo_reqwidth() and o <= y <= u - d.winfo_reqheight()
_el = tk.Toplevel(fenster); _el.geometry("800x600+100+100"); _el.update()
_el.withdraw(); _el.update()                         # versteckt (wie minimiert): Platzhalter-Koordinaten
_d = tk.Toplevel(fenster); gui.ttk.Label(_d, text="Rückfrage " * 8).pack(); _d.update_idletasks()
_x, _y = _gd.dialog_platzieren(_d, _el)
check("Fenster versteckt/minimiert: Rückfrage mitten im Arbeitsbereich", _drin(_x, _y, _d), (_x, _y))
_el.deiconify(); _el.geometry("800x600+-21000+-21000"); _el.update()
_x, _y = _gd.dialog_platzieren(_d, _el)
check("Fenster weit außerhalb: Rückfrage in den Arbeitsbereich geschoben", _drin(_x, _y, _d), (_x, _y))
_el.geometry("800x600+150+120"); _el.update()
_x, _y = _gd.dialog_platzieren(_d, _el)
check("Fenster normal sichtbar: Rückfrage über dem Fenster (wie bisher)",
      _el.winfo_rootx() <= _x <= _el.winfo_rootx() + 800 and _el.winfo_rooty() <= _y <= _el.winfo_rooty() + 600, (_x, _y))
_d.destroy(); _el.destroy()
check("waehle_knopf und Namensauswahl nutzen die sichere Platzierung",
      "dialog_platzieren(d, eltern)" in open(os.path.join(paket, "gui_dialoge.py"), encoding="utf-8").read()
      and "fenster_mittig(dlg, self.fenster" in open(os.path.join(paket, "gui_gesichter.py"), encoding="utf-8").read())

print("5l) Schritt 180: Rückfrage beim Schließen holt ein minimiertes Fenster zurück")
_mf = tk.Toplevel(fenster); _mf.geometry("400x300+100+100"); _mf.update()
_mf.iconify(); _mf.update()
_gd.fenster_nach_vorne(_mf); _mf.update()
check("fenster_nach_vorne: minimiertes Fenster wieder normal sichtbar", _mf.state() == "normal", _mf.state())
_mf.destroy()
check("Gesichter zuordnen und Tag-Editor holen ihr Fenster vor der Rückfrage nach vorne",
      "gui_dialoge.fenster_nach_vorne(self.fenster)" in open(os.path.join(paket, "gui_gesichter.py"), encoding="utf-8").read()
      and "gui_dialoge.fenster_nach_vorne(self.fenster)" in open(os.path.join(paket, "gui_tageditor.py"), encoding="utf-8").read())

print("5m) Schritt 181: Einlesen der digiKam-Namen in Paketen mit Fortschritt und Restzeit")
import ft_gesichter as _fg
_aufrufe, _meld = [], []
_alt_run = _fg.ft_exiftool.run_exiftool
def _fake_run(args, **k):
    teil = [a for a in args if a.endswith(".jpg")]
    _aufrufe.append(len(teil))
    return types.SimpleNamespace(stdout=json.dumps([{"SourceFile": p, "Orientation": 1} for p in teil]), stderr="",
                                 returncode=0)
_fg.ft_exiftool.run_exiftool = _fake_run
try:
    _dat = [os.path.join("C:\\x", f"f{i}.jpg") for i in range(900)]
    _erg = _fg.lies_rahmen(None, _dat, fortschritt=_meld.append)
finally:
    _fg.ft_exiftool.run_exiftool = _alt_run
check("900 Fotos in Paketen zu 400 (3 Aufrufe), alle gelesen", _aufrufe == [400, 400, 100] and len(_erg) == 900,
      (_aufrufe, len(_erg)))
# Schritt 211: mit Kennung (Standard-Ausgabe über ft_ausgabe, Hörer wie in der Oberfläche)
import ft_ausgabe as _fa
_kenn = []
_fa.HOERER = lambda text, kennung: _kenn.append(kennung)
_fg.ft_exiftool.run_exiftool = _fake_run
try:
    _fg.lies_rahmen(None, _dat, fortschritt=print)
finally:
    _fg.ft_exiftool.run_exiftool, _fa.HOERER = _alt_run, None
check("Kennung der Fortschrittszeilen: Aufgabe, Teil „namen_einlesen“, Zahlen",
      [(k["art"], k["was"], k["teil"], k["nr"], k["gesamt"]) for k in _kenn]
      == [("aufgabe", "gesichter_suchen", "namen_einlesen", n, 900) for n in (400, 800, 900)], _kenn)
check("Fortschritt „Gesichter suchen – Namen aus den Fotos einlesen: 400/900 Fotos, …“ mit Restzeit, am Ende ohne",
      len(_meld) == 3 and _meld[0].startswith("Gesichter suchen – Namen aus den Fotos einlesen: 400/900 Fotos, ")
      and _meld[-1].endswith("900/900 Fotos"), _meld)
_meld.clear(); _fg.ft_exiftool.run_exiftool = _fake_run
try:
    _fg.lies_rahmen(None, _dat[:50], fortschritt=_meld.append)
finally:
    _fg.ft_exiftool.run_exiftool = _alt_run
check("Kleine Menge (ein Paket): keine Fortschrittszeile", _meld == [], _meld)
app.balken.configure(mode="indeterminate"); app.balken.start(15)
app.aktualisiere_fortschritt("Gesichter suchen – Namen aus digiKam einlesen: 2.400/17.788 Fotos, noch ca. 4 min",
                             {"art": "aufgabe", "was": "gesichter_suchen", "teil": "namen_einlesen", "nr": 2400,
                              "gesamt": 17788})
check("Balken zeigt den echten Stand (2.400 von 17.788)",
      str(app.balken.cget("mode")) == "determinate" and int(float(app.balken.cget("maximum"))) == 17788
      and int(float(app.balken.cget("value"))) == 2400, (app.balken.cget("mode"), app.balken.cget("value")))
# Schritt 195: „In Fotos schreiben“ (Aufgabe, Balken unbestimmt gestartet) - „[3/64] …“ zeigt den echten Stand,
# auch wenn ein Probelauf eingestellt ist (der gilt nur fürs Taggen)
_alt_art, _alt_probe = getattr(app, "aufgabe_art", None), ft.PROBELAUF_ANZAHL
app.aufgabe_art, ft.PROBELAUF_ANZAHL = "aufgabe", 3
app.balken.configure(mode="indeterminate", value=0, maximum=100); app.balken.start(15)
app.erstes_bild_zeit = None
app.aktualisiere_fortschritt("[3/64] [Namen geschrieben] a.jpg: Luna", {"art": "bild", "nr": 3, "gesamt": 64})
check("Schreiben: Balken bestimmt, 3 von 64, Text „Foto 3 von 64“ (kein „Probelauf“)",
      str(app.balken.cget("mode")) == "determinate" and int(float(app.balken.cget("maximum"))) == 64
      and int(float(app.balken.cget("value"))) == 3 and app.fortschritt_text.cget("text").startswith("Foto 3 von 64"),
      (app.balken.cget("mode"), app.balken.cget("maximum"), app.balken.cget("value"), app.fortschritt_text.cget("text")))
app.aufgabe_art, ft.PROBELAUF_ANZAHL = _alt_art, _alt_probe

print("5n) Schritt 183: Fortschrittszeilen ersetzen sich im Protokoll, Hinweise bleiben")
app.log.configure(state="normal"); app.log.delete("1.0", "end"); app.log.configure(state="disabled")
app.log.fortschritt_art = None
_A = lambda teil, nr=None: {"art": "aufgabe", "was": "gesichter_suchen", "teil": teil, "nr": nr, "gesamt": 900}
for _z, _k in [("Gesichter suchen – Namen aus digiKam einlesen (900 Fotos, Stoppen möglich) …", _A("start")),
               ("Gesichter suchen – Namen aus digiKam einlesen: 400/900 Fotos, noch ca. 1 min", _A("namen_einlesen", 400)),
               ("Gesichter suchen – Namen aus digiKam einlesen: 800/900 Fotos, gleich fertig", _A("namen_einlesen", 800)),
               ("Gesichter suchen – Namen aus digiKam einlesen: 900/900 Fotos", _A("namen_einlesen", 900)),
               ("Gesichter suchen: 25/900 Fotos, noch ca. 5 min", _A(None, 25)),
               ("[Hinweis] Gesichter nicht lesbar: a.jpg (kaputt)", None),
               ("Gesichter suchen: 50/900 Fotos, noch ca. 5 min", _A(None, 50)),
               ("Gesichter suchen: 75/900 Fotos, noch ca. 4 min", _A(None, 75)),
               ("Ergebnis: 900 Fotos untersucht, 12 Gesichter im Ordner.", {"art": "ergebnis", "fehler": 0})]:
    app.schreibe(_z, _k)
_zeilen = app.log.get("1.0", "end-1c").splitlines()
check("Je Phase eine Zeile mit dem letzten Stand, Hinweis und Ergebnis bleiben",
      _zeilen == ["Gesichter suchen – Namen aus digiKam einlesen (900 Fotos, Stoppen möglich) …",
                  "Gesichter suchen – Namen aus digiKam einlesen: 900/900 Fotos",
                  "Gesichter suchen: 25/900 Fotos, noch ca. 5 min",
                  "[Hinweis] Gesichter nicht lesbar: a.jpg (kaputt)",
                  "Gesichter suchen: 75/900 Fotos, noch ca. 4 min",
                  "Ergebnis: 900 Fotos untersucht, 12 Gesichter im Ordner."], _zeilen)
check("Ergebniszeilen eines Laufs ([1/3] [Fertig] …) bleiben einzeln",
      gui.gui_texte.fortschritt_art({"art": "bild", "nr": 1, "gesamt": 3}) is None
      and gui.gui_texte.fortschritt_art({"art": "aufgabe", "was": "gesichter_lernen", "teil": None})
      == ("gesichter_lernen", None) and gui.gui_texte.fortschritt_art(None) is None)

print("6) Beim Beenden: jedes eigene Fenster zu")
neben = tk.Toplevel(fenster)
app.alles_beenden()
check("Hauptfenster und eigene Fenster geschlossen", not neben.winfo_exists() and not fenster.winfo_exists())
check("starte_gui beendet den Prozess am Ende sicher (programm_beenden mit os._exit)",
      "programm_beenden()" in open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8").read()
      and "os._exit(0)" in open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8").read())

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v36_ki_server.py
# ====================================================================================================
DATEIEN['test_v36_ki_server.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 176: KI-Server wählbar – LM Studio, Ollama oder „Ohne KI“ (Nutzer 28.11.2026: „LM Studio/Ollama/ohne KI“).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, tempfile, importlib.util, time, json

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
import ft_ki

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Kern: Modellliste und Modellwahl je KI-Server")
ft.KI_SERVER = "aus"
check("Ohne KI: leere Modellliste, ohne den Server zu fragen", ft.modell_liste() == [])
try:
    ft.waehle_modell(); _r = ""
except RuntimeError as e:
    _r = str(e)
check("Ohne KI: Lauf mit KI bricht mit klarer Meldung ab", "ausgeschaltet" in _r and "Nur analysieren" in _r, _r)


class _Modell:
    def __init__(self, i): self.id = i


class _Client:
    def __init__(self, *a, **k): pass
    def with_options(self, **k): return self
    @property
    def models(self):
        return types.SimpleNamespace(list=lambda: types.SimpleNamespace(data=[_Modell("bild-a"), _Modell("text-b"),
                                                                               _Modell("nomic-embed")]))


_alt_openai, _alt_faeh = ft_ki.OpenAI, ft_ki.ollama_faehigkeiten
ft_ki.OpenAI = _Client
ft_ki.ollama_faehigkeiten = lambda m, url=None: {"bild-a": ["completion", "vision"], "text-b": ["completion"]}.get(m, [])
try:
    ft.KI_SERVER = "ollama"
    check("Ollama: nur Modelle mit Bildverständnis (vision), keine Embedding-Modelle",
          ft.modell_liste(url="http://127.0.0.1:11434/v1") == ["bild-a"], ft.modell_liste(url="http://127.0.0.1:11434/v1"))
    ft.KI_SERVER = "lmstudio"
    ft_ki.modell_typen = (lambda alt: (lambda url=None: {}))(ft_ki.modell_typen)
    check("LM Studio: wie bisher (Typen unbekannt = alle außer Embedding)",
          ft.modell_liste(url="http://127.0.0.1:1234/v1") == ["bild-a", "text-b"])
finally:
    ft_ki.OpenAI, ft_ki.ollama_faehigkeiten = _alt_openai, _alt_faeh
check("Ollama nicht erreichbar: Fähigkeiten leer (nichts wird gefiltert oder abgeschaltet)",
      ft_ki.ollama_faehigkeiten("x", url="http://127.0.0.1:9/v1") == [])
check("Servernamen für Meldungen", ft.ki_server_name("ollama") == "Ollama" and ft.ki_server_name("lmstudio") == "LM Studio"
      and ft.ki_server_name("aus") == "ohne KI")

print("2) Ollama: Denk-Modelle antworten ohne „Nachdenken“")
from PIL import Image
tmp = tempfile.mkdtemp()
bild = os.path.join(tmp, "a.jpg"); Image.new("RGB", (64, 48), (90, 120, 200)).save(bild)
aufrufe = []


class _Antwortclient:
    class chat:
        class completions:
            @staticmethod
            def create(**k):
                aufrufe.append(k)
                nachricht = types.SimpleNamespace(content=json.dumps({"beschreibung": "Ein Test.", "tags": ["Himmel"]}))
                return types.SimpleNamespace(model=k.get("model"), choices=[types.SimpleNamespace(message=nachricht,
                                                                                                  finish_reason="stop")])


_alt_client = ft_ki.client
ft_ki.client = _Antwortclient
ft_ki.ollama_faehigkeiten = lambda m, url=None: ["completion", "vision", "thinking"]
try:
    ft.KI_SERVER = "ollama"
    ft_ki.analysiere_bild(bild, "denk-modell", "Bitte taggen.", {})
    check("Ollama + Denk-Modell: reasoning_effort „none“ (Denken aus)",
          aufrufe[-1].get("extra_body") == {"reasoning_effort": "none"}, aufrufe[-1].get("extra_body"))
    ft_ki.ollama_faehigkeiten = lambda m, url=None: ["completion", "vision"]
    ft_ki.analysiere_bild(bild, "normal", "Bitte taggen.", {})
    check("Ollama + Modell ohne Denken: nichts zusätzlich", "extra_body" not in aufrufe[-1], aufrufe[-1].keys())
    ft.KI_SERVER = "lmstudio"
    ft_ki.analysiere_bild(bild, "lm", "Bitte taggen.", {})
    check("LM Studio: Anfrage unverändert", "extra_body" not in aufrufe[-1], aufrufe[-1].keys())
finally:
    ft_ki.client, ft_ki.ollama_faehigkeiten = _alt_client, _alt_faeh

print("3) Einstellungen: Prüfen und Speichern")
os.environ["APPDATA"] = os.path.join(tmp, "appdata")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"Oberfläche ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
ge = gui.gui_einstellungen
w = dict(ge.STANDARD); w["BILD_ORDNER"] = tmp
w["KI_SERVER"], w["LM_STUDIO_URL"] = "aus", ""
check("Ohne KI: leere Adresse ist kein Fehler", ge.uebernehme_einstellungen(w) == [] and ft.KI_SERVER == "aus",
      ge.uebernehme_einstellungen(w))
w["KI_SERVER"], w["LM_STUDIO_URL"] = "ollama", ""
check("Mit KI: Adresse muss stimmen", any("Adresse" in f for f in ge.uebernehme_einstellungen(w)))
w["KI_SERVER"], w["LM_STUDIO_URL"] = "unsinn", "http://127.0.0.1:1234/v1"
check("Unbekannter Wert: zurück auf LM Studio", ge.uebernehme_einstellungen(w) == [] and ft.KI_SERVER == "lmstudio")
_pf = os.path.join(tmp, "e.json")
w["KI_SERVER"] = "ollama"; ge.speichere_einstellungen(w, _pf)
check("KI-Server wird gespeichert und geladen", ge.lade_einstellungen(_pf)["KI_SERVER"] == "ollama")
check("Vorgabe: LM Studio", ge.STANDARD["KI_SERVER"] == "lmstudio", ge.STANDARD["KI_SERVER"])

print("4) Oberfläche: Wechsel des KI-Servers, „Ohne KI“ graut aus")
gui.lade_modelle = lambda url: []
antworten = []
gui.messagebox.showinfo = lambda *a, **k: antworten.append(a[1] if len(a) > 1 else "")
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json"))
fenster.update()
check("Auswahl unter „Technik & System“: LM Studio, Ollama, Ohne KI",
      set(app.ki_server_knoepfe) == {"lmstudio", "ollama", "aus"} and app.vars["KI_SERVER"].get() == "lmstudio")
app.vars["LM_STUDIO_URL"].set("http://127.0.0.1:1234/v1")
app.ki_server_knoepfe["ollama"].invoke(); fenster.update()
check("Wechsel zu Ollama: Standard-Adresse von Ollama vorgeschlagen",
      app.vars["LM_STUDIO_URL"].get() == "http://127.0.0.1:11434/v1", app.vars["LM_STUDIO_URL"].get())
app.vars["LM_STUDIO_URL"].set("http://127.0.0.1:5555/v1")
app.ki_server_knoepfe["lmstudio"].invoke(); fenster.update()
check("Eigene Adresse bleibt beim Wechsel stehen", app.vars["LM_STUDIO_URL"].get() == "http://127.0.0.1:5555/v1")
app.vars["LM_STUDIO_URL"].set("http://127.0.0.1:1234/v1")
app.setze_modus("normal"); fenster.update()
app.ki_server_knoepfe["aus"].invoke(); fenster.update()
check("Ohne KI: Modellauswahl ausgegraut, Kopf zeigt grau „KI aus“",
      str(app.modell_box.cget("state")) == "disabled" and "KI aus" in app.lm_status.cget("text"),
      (app.modell_box.cget("state"), app.lm_status.cget("text")))
check("Ohne KI: „Fotos taggen“ steht auf „Nur analysieren“", app.modus.get() == "analyse"
      and app.vars["NUR_ANALYSIEREN"].get() is True)
app.setze_modus("normal"); fenster.update()
check("Ohne KI: Normaler Durchlauf/Vergleichsmodus nicht wählbar (ausgegraut)", app.modus.get() == "analyse"
      and str(app.seg_knoepfe["normal"].cget("fg")) == gui.gui_stil.HELLGRAU
      and "KI ausgeschaltet" in app.modus_info.cget("text"), app.modus_info.cget("text"))
check("Ohne KI: Adresse und KI-Parameter ausgegraut",
      all(w.instate(["disabled"]) for k in app.KI_FELDER for w in app.feld_widgets[k][1] if hasattr(w, "instate")),
      [(k, str(w), w.state()) for k in app.KI_FELDER for w in app.feld_widgets[k][1]
       if hasattr(w, "instate") and not w.instate(["disabled"])])
antworten.clear()
app.starten(nur_dateien=[bild]); fenster.update()
check("Ohne KI: „Neu taggen“ (Problemfotos) startet nicht, sondern erklärt warum",
      not app.lauf.laeuft() and any("ausgeschaltet" in a for a in antworten), antworten)
app.pruefe_programme(); fenster.update(); time.sleep(0.3); fenster.update()
check("Ohne KI: „Prüfen“ meldet keinen Fehler, nur „KI aus“", "KI aus" in app.lm_status.cget("text"),
      app.lm_status.cget("text"))
app.ki_server_knoepfe["lmstudio"].invoke(); fenster.update()
app.setze_modus("normal"); fenster.update()
check("Zurück zu LM Studio: alles wieder bedienbar", str(app.modell_box.cget("state")) == "normal"
      and app.modus.get() == "normal" and not app.feld_widgets["LM_STUDIO_URL"][1][-1].instate(["disabled"]))
app.vars["KI_SERVER"].set("aus"); fenster.update(); fenster.update_idletasks(); fenster.update()
check("Auch beim Laden von Einstellungen (Wert gesetzt, nicht geklickt) wird ausgegraut",
      str(app.modell_box.cget("state")) == "disabled", app.modell_box.cget("state"))
app.vars["KI_SERVER"].set("lmstudio"); fenster.update()
app.alles_beenden()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v37_tiere.py
# ====================================================================================================
DATEIEN['test_v37_tiere.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 186: Haustiere wiedererkennen (ft_tiere) - Tiernamen aus Tags, Sichtbarkeit, Vorschläge/Gruppen/
# Entscheidungen mit künstlichen Fingerabdrücken, Lernsammlung, Suche über die Gesichter-Schnittstelle, echte Modelle
# (nur wenn im Ordner „modelle“ vorhanden) und Tiernamen per echtem ExifTool.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, shutil, tempfile, subprocess, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    import numpy as np
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: numpy/Pillow fehlen"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_tiere as T
import ft_gesichter as G
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Einbindung und Tiernamen aus Tags")
check("Kern lädt ft_tiere mit (neu laden zusammen mit ft_gesichter)", "ft_tiere" in ft._MODULNAMEN and ft.ft_tiere is T)
check("ft_tiere bewusst nicht in der Fassade (Namen spiegeln ft_gesichter)", T not in ft._MODULE)
check("Fassade liefert weiter die Gesichter-Funktion", ft.verfuegbar is G.verfuegbar)
check("TierDaten erbt von OrdnerDaten, TierVorschlaege von Vorschlaege",
      issubclass(T.TierDaten, G.OrdnerDaten) and issubclass(T.TierVorschlaege, G.Vorschlaege))
check("Gesichter melden sich weiter als „Gesichter“", G.OrdnerDaten.WAS == "Gesichter" and T.TierDaten.WAS == "Tiere")
check("Elterntag „Haustiere“ (nicht „Tiere“ – dort stehen oft Tierarten)", E.TIERE_ELTERNTAG == "Haustiere")
check("Tierarten unter „Tiere“ sind keine Namen", T.namen_aus_tags(["Tiere/Hund", "Tiere/Karpfen"], ["Tiere|Hund"]) == [])
check("Name aus TagsList und HierarchicalSubject nur einmal",
      T.namen_aus_tags(["Urlaub", "Haustiere/Luna"], ["Haustiere|Luna", "Orte|Wien"]) == ["Luna"])
check("Mehrere Tiere, Reihenfolge wie gefunden",
      T.namen_aus_tags(["Haustiere/Luna", "Haustiere/Hunde/Rex"], None) == ["Luna", "Rex"])
check("Einzelwert statt Liste, fremde Zweige zählen nicht",
      T.namen_aus_tags("Haustiere/Luna", "Personen|Anna") == ["Luna"] and T.namen_aus_tags(["Tiere"], []) == [])
check("Leer bleibt leer", T.namen_aus_tags(None, "") == [])
E.TIERE_ELTERNTAG = "Lieblinge"
check("Elterntag einstellbar", T.namen_aus_tags(["Lieblinge/Luna", "Haustiere/X"], []) == ["Luna"])
E.TIERE_ELTERNTAG = "Haustiere"

print("2) Sichtbarkeit (Mindestgröße bezogen auf 1.600 px)")
check("100 px Tier im 1.600-px-Foto sichtbar", T.sichtbar(100, 1600))
check("100 px Tier im 4.000-px-Foto zu klein (entspricht 40 px)", not T.sichtbar(100, 4000))
check("Kleines Bild: anteilig", T.sichtbar(40, 800) and not T.sichtbar(30, 800))
check("Eigene Grenze", T.sichtbar(50, 1600, min_px=50) and not T.sichtbar(49, 1600, min_px=50))
check("Unbekannte Länge -> nicht sichtbar", not T.sichtbar(100, 0))

print("3) Vorschläge, Gruppen und Entscheidungen (künstliche Fingerabdrücke)")
rng = np.random.default_rng(11)
def einheit(v):
    return (v / np.linalg.norm(v)).astype(np.float32)
basis_vek = {n: einheit(rng.normal(size=T.DIM)) for n in ("Luna", "Rex", "Fremd", "Fremd2")}
def tier(n, rausch=0.6):
    return einheit(basis_vek[n] + rausch * rng.normal(size=T.DIM) / np.sqrt(T.DIM))
samml = {"v": [], "name": [], "pfad": [], "stand": {}}
for n in ("Luna", "Rex"):
    for i in range(5):
        samml["v"].append(tier(n)); samml["name"].append(n); samml["pfad"].append(f"X:\\alt\\{n}{i}.jpg")
T.speichere_sammlung(samml)
s = T.lade_sammlung()
check("Lernsammlung speichern/laden (384 Zahlen je Tier)", s["v"].shape == (10, 384) and list(s["name"][:1]) == ["Luna"])
check("Gesichter-Sammlung bleibt unberührt", len(G.lade_sammlung()["v"]) == 0)
ordner = tempfile.mkdtemp()
od = T.TierDaten(ordner)
check("Eigener Datenordner unter Fotiqueta\\Tiere", od.pfad.startswith(T.daten_ordner()) and
      os.path.basename(os.path.dirname(od.pfad)) == "Tiere")
def neu(rel, n, seite=400, vorh=""):
    i = od.naechste_id; od.naechste_id += 1
    od.g[i] = {"rel": rel, "v": tier(n), "box": np.array([10 + 60 * len(od.g), 10, 50, 50], np.float32),
               "seite": seite, "sicherheit": 0.6, "lang": 1600.0, "name": vorh, "groesse": (800, 600)}
    od.fotos.setdefault(rel, {"mtime": 0, "ids": []})["ids"].append(i)
    Image.new("RGB", (60, 60), (120, 90, 60)).save(od.ausschnitt_pfad(i))
    return i
c1, m1 = neu("f1.jpg", "Luna"), neu("f1.jpg", "Rex")
c2a, c2b = neu("f2.jpg", "Luna"), neu("f2.jpg", "Luna")            # zweimal „Luna“ auf einem Foto
x3, x4 = neu("f3.jpg", "Fremd"), neu("f4.jpg", "Fremd")
klein = neu("f5.jpg", "Luna", seite=20)
od.speichere()
vs = T.TierVorschlaege(od)
k = vs.pos
check("Vorschlag Luna sicher, Rex erkannt", (vs.p1[k[c1]], vs.stufe(k[c1]), vs.p1[k[m1]]) == ("Luna", "hoch", "Rex"),
      (vs.p1[k[c1]], vs.stufe(k[c1]), vs.s1[k[c1]], vs.s2[k[c1]]))
check("Regel „ein Name je Foto“ auch bei Tieren", [vs.p1[k[c2a]], vs.p1[k[c2b]]].count("Luna") == 1)
check("Zu kleines Tier ausgeblendet", vs.status(k[klein]) == "ausgeblendet")
check("Fremdes Tier bekommt keinen Vorschlag", vs.stufe(k[x3]) == "keine" and vs.stufe(k[x4]) == "keine",
      (vs.s1[k[x3]], vs.s1[k[x4]]))
gr = {sl[0]: (t, ks) for sl, t, ks in vs.gruppen()}
check("Fremde gleiche Tiere in „Unbekannt 1“", sorted(gr["u"][1]) == sorted([k[x3], k[x4]]), gr.get("u"))
check("Gruppe heißt „Kein Tier“ statt „Kein Gesicht“", gr["kein"][0] == "Kein Tier")
# Grenzen aus dem Blindtest: sicher 0,45 mit Abstand 0,15, prüfen ab 0,35
vs.s1[k[c1]], vs.s2[k[c1]] = 0.50, 0.40
check("Abstand unter 0,15 -> nur „bitte prüfen“", vs.stufe(k[c1]) == "mittel")
vs.s1[k[c1]], vs.s2[k[c1]] = 0.46, 0.30
check("0,46 mit Abstand 0,16 -> sicher", vs.stufe(k[c1]) == "hoch")
vs.s1[k[c1]] = 0.34
check("Unter 0,35 -> kein Vorschlag", vs.stufe(k[c1]) == "keine")
E.TIER_VORSCHLAEGE = 2; vs.einstellen()
check("Regler „großzügig“ senkt die Grenzen", (vs.sicher, vs.unsicher) == (0.40, 0.30))
E.TIER_VORSCHLAEGE = 0; vs.einstellen()
# Schritt 186 (Fehler in ft_gesichter.berechne): nur EIN bekannter Name -> vorher s2 = s1, nie „sicher“
od1 = T.TierDaten(tempfile.mkdtemp())
for rel in ("e1.jpg", "e2.jpg"):
    i = od1.naechste_id; od1.naechste_id += 1
    od1.g[i] = {"rel": rel, "v": tier("Luna"), "box": np.array([5, 5, 50, 50], np.float32), "seite": 400,
                "sicherheit": 0.6, "lang": 1600.0, "name": "", "groesse": (800, 600)}
    od1.fotos[rel] = {"mtime": 0, "ids": [i]}
nur_luna = {"v": [tier("Luna") for _ in range(3)], "name": ["Luna"] * 3, "pfad": ["X:\\c1.jpg", "X:\\c2.jpg", "X:\\c3.jpg"],
            "stand": {}}
vs1 = T.TierVorschlaege(od1, nur_luna)
# Schritt 199 (Nutzerentscheid 29.11.2026 nach der Code-Prüfung): mit nur EINEM gelernten Namen höchstens „bitte prüfen“
check("Schritt 199: nur ein bekanntes Tier – Vorschlag „bitte prüfen“, nie „sicher“",
      [vs1.stufe(x) for x in range(2)] == ["mittel", "mittel"] and list(vs1.p1) == ["Luna", "Luna"],
      (list(vs1.s1), list(vs1.s2)))
check("… zweiter Vorschlag leer", list(vs1.p2) == ["", ""])
vs.setze([k[x3], k[x4]], "name", "Bello")
check("Neuer Tiername gilt sofort", "Bello" in vs.tiere())
vs.setze([k[m1]], "kein")
check("Rückgängig nimmt die letzte Entscheidung zurück", vs.rueckgaengig() and vs.status(k[m1]) is None)
check("Zu schreiben: die beiden „Bello“", sorted(vs.zu_schreiben()) == sorted([x3, x4]))
n_offen, n_fotos = vs.offen_zahl()
check("Offen-Zahl ohne ausgeblendete/benannte", (n_offen, n_fotos) == (4, 2), (n_offen, n_fotos))
od2 = T.TierDaten(ordner)
check("Tiere und Entscheidungen überstehen Neustart",
      len(od2.g) == len(od.g) and od2.entsch == od.entsch and od2.g[c1]["seite"] == 400.0
      and abs(od2.g[c1]["sicherheit"] - 0.6) < 1e-6)
check("hat_daten für den durchsuchten Ordner", T.hat_daten(ordner) and not T.hat_daten(tempfile.mkdtemp())
      and not T.hat_daten(""))
check("Gesichter-Daten wissen nichts vom Tier-Ordner", not G.hat_daten(ordner))

print("4) Suche über die Gesichter-Schnittstelle (Erkennung ersetzt)")
such = tempfile.mkdtemp()
for n in ("a.jpg", "b.jpg", "_c.jpg"):
    Image.new("RGB", (80, 60), (50, 60, 70)).save(os.path.join(such, n))
_alt_t, _alt_n = T.tiere_eines_fotos, T.lies_tiernamen
aufrufe = []
def falsche_tiere(pfad, namen=None):
    aufrufe.append((os.path.basename(pfad), namen))
    name = namen[0] if namen and len(namen) == 1 else ""
    return [{"v": tier("Luna"), "box": np.array([1, 1, 30, 30], np.float32), "seite": 30.0, "sicherheit": 0.7,
             "lang": 80.0, "name": name, "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (80, 60)}]
T.tiere_eines_fotos = falsche_tiere
T.lies_tiernamen = lambda dateien, abbruch=None, fortschritt=None, wofuer="", was="": {
    os.path.normcase(os.path.normpath(p)): {"pfad": p, "namen": ["Luna"] if p.endswith("a.jpg") else []}
    for p in dateien}
meldungen = []
try:
    ods = T.TierDaten(such)
    n = ods.suche(fortschritt=meldungen.append)
finally:
    T.tiere_eines_fotos, T.lies_tiernamen = _alt_t, _alt_n
check("Zwei Fotos untersucht („_“-Dateien nicht)", n == 2 and sorted(a[0] for a in aufrufe) == ["a.jpg", "b.jpg"], aufrufe)
check("Tiername aus den Tags kommt an", sorted(g["name"] for g in ods.g.values()) == ["", "Luna"])
check("Fortschritt sagt „Tiere suchen“", any(m.startswith("Tiere suchen: 2/2") for m in meldungen), meldungen)
check("Ausschnitte gespeichert", all(os.path.isfile(ods.ausschnitt_pfad(i)) for i in ods.g))
check("Unverändertes Foto wird nicht erneut untersucht", ods.suche(fortschritt=meldungen.append) == 0)

print("5) Lernsammlung ergänzen und löschen")
f = os.path.join(such, "a.jpg")
T.sammlung_ergaenzen([(f, "Luna", tier("Luna"))])
s = T.lade_sammlung()
check("Ergänzt um ein Tier samt Stand", len(s["v"]) == 11 and os.path.normcase(os.path.normpath(f)) in s["stand"])
geloescht, uebrig = T.loesche_lernsammlung()
check("Löschen entfernt alle Tier-Daten", geloescht > 0 and not uebrig and not os.path.exists(T.daten_ordner()),
      (geloescht, uebrig))
check("Danach leere Sammlung", len(T.lade_sammlung()["v"]) == 0)

print("6) Echte Modelle (Ordner „modelle“)")
bereit, grund = T.verfuegbar()
if not bereit:
    print(f"  (Modelle nicht verfügbar - Teil übersprungen: {grund})")
else:
    check("verfuegbar() mit Modellen", bereit and grund == "")
    leer = Image.new("RGB", (640, 480), (128, 128, 128))
    check("Graue Fläche: kein Tier", T.finde_tiere(leer) == [])
    bunt = Image.fromarray(rng.integers(0, 255, (300, 400, 3), dtype=np.uint8))
    v = T.fingerabdruck(bunt, np.array([20, 30, 200, 150], np.float32))
    check("Fingerabdruck: 384 Zahlen, Länge 1", v.shape == (384,) and abs(float(np.linalg.norm(v)) - 1) < 1e-4)
    gesp = bunt.transpose(Image.FLIP_LEFT_RIGHT)
    v2 = T.fingerabdruck(gesp, np.array([400 - 220, 30, 200, 150], np.float32))
    check("Gespiegeltes Tier hat (fast) denselben Fingerabdruck", float(v @ v2) > 0.98, float(v @ v2))
    p = os.path.join(tempfile.mkdtemp(), "leer.jpg")
    leer.save(p)
    check("tiere_eines_fotos auf leerem Foto", T.tiere_eines_fotos(p, ["Luna"]) == [])

print("7) Tiernamen per echtem ExifTool")
et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
if not os.path.isfile(et) and not shutil.which(et):
    print("  (ExifTool nicht gefunden - Teil übersprungen)")
else:
    ft.EXIFTOOL = et
    bilder = tempfile.mkdtemp()
    for n in ("a1.jpg", "b2.jpg"):
        Image.new("RGB", (120, 90), (90, 120, 160)).save(os.path.join(bilder, n))
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Haustiere/Luna", "-XMP:TagsList=Urlaub",
                    "-XMP-lr:HierarchicalSubject=Haustiere|Luna", os.path.join(bilder, "a1.jpg")], check=True)
    os.rename(os.path.join(bilder, "a1.jpg"), os.path.join(bilder, "ä1.jpg"))   # Umlaut erst danach (Lesen prüfen)
    erg = T.lies_tiernamen([os.path.join(bilder, n) for n in ("ä1.jpg", "b2.jpg")])
    werte = {os.path.basename(r["pfad"]): r["namen"] for r in erg.values()}
    check("Name aus dem Foto gelesen (auch mit Umlaut im Dateinamen)", werte.get("ä1.jpg") == ["Luna"], werte)
    check("Foto ohne Tiernamen: leere Liste", werte.get("b2.jpg") == [], werte)

    print("8) Schritt 187: Tiernamen schreiben (echtes ExifTool, Lauf-Sicherung)")
    import io, contextlib
    import foto_backups as fb
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Urlaub", "-XMP:Subject=Urlaub", "-IPTC:Keywords=Urlaub",
                    "-XMP:TagsList=Personen/Anna", os.path.join(bilder, "b2.jpg")], check=True)
    ft.SICHERUNG_ERSTELLEN = True; ft.SICHERUNG_ORDNER = tempfile.mkdtemp(); ft.BILD_ORDNER = bilder
    odw = T.TierDaten(bilder)
    for rel, n, vorh in (("b2.jpg", "Luna", ""), ("ä1.jpg", "Bello", "Luna")):    # ä1: Korrektur Luna -> Bello
        i = odw.naechste_id; odw.naechste_id += 1
        odw.g[i] = {"rel": rel, "v": tier("Luna"), "box": np.array([5, 5, 50, 50], np.float32), "seite": 300,
                    "sicherheit": 0.7, "lang": 1600.0, "name": vorh, "groesse": (120, 90)}
        odw.fotos[rel] = {"mtime": 0, "ids": [i]}
        odw.entsch[i] = {"a": "name", "n": n}
    meld = []
    ok_, fehler_ = T.schreibe_namen(odw, T.TierVorschlaege(odw), fortschritt=meld.append)
    check("Zwei Fotos geschrieben, keine Fehler", (ok_, fehler_) == (2, 0), (ok_, fehler_, meld))
    check("Meldung „[Tiernamen geschrieben]“", any("[Tiernamen geschrieben] b2.jpg: Luna" in m for m in meld), meld)

    def lies(n):
        return json.loads(subprocess.run([et, "-j", "-RegionInfo", "-TagsList", "-HierarchicalSubject",
                                          "-LastKeywordXMP", "-CatalogSets", "-Subject", "-Keywords",
                                          os.path.join(bilder, n)], capture_output=True, cwd=bilder).stdout)[0]
    m2 = lies("b2.jpg")
    def als(w):
        return w if isinstance(w, list) else ([w] if w else [])
    check("Tags „Haustiere/Luna“ wie digiKam, eigene Tags und Person bleiben",
          "Haustiere/Luna" in als(m2.get("TagsList")) and "Urlaub" in als(m2.get("TagsList"))
          and "Personen/Anna" in als(m2.get("TagsList")) and "Haustiere|Luna" in als(m2.get("HierarchicalSubject"))
          and "Luna" in als(m2.get("Subject")) and "Luna" in als(m2.get("Keywords"))
          and "Haustiere/Luna" in als(m2.get("LastKeywordXMP")) and "Haustiere|Luna" in als(m2.get("CatalogSets")), m2)
    check("Kein Rahmen geschrieben", "RegionInfo" not in m2, m2.get("RegionInfo"))
    os.rename(os.path.join(bilder, "ä1.jpg"), os.path.join(bilder, "a1.jpg"))
    m1 = lies("a1.jpg")
    os.rename(os.path.join(bilder, "a1.jpg"), os.path.join(bilder, "ä1.jpg"))
    check("Korrektur: „Haustiere/Luna“ und „Luna“ weg, „Haustiere/Bello“ da, „Urlaub“ bleibt",
          "Haustiere/Luna" not in als(m1.get("TagsList")) and "Haustiere|Luna" not in als(m1.get("HierarchicalSubject"))
          and "Haustiere/Bello" in als(m1.get("TagsList")) and "Urlaub" in als(m1.get("TagsList")), m1)
    check("Geschriebene Namen gelten danach als vorhanden, Entscheidungen leer",
          not odw.entsch and sorted(g["name"] for g in odw.g.values()) == ["Bello", "Luna"])
    check("Lernsammlung um die geschriebenen Tiere ergänzt", {"Bello", "Luna"} <= set(T.lade_sammlung()["name"]))
    laeufe = os.path.join(ft.SICHERUNG_ORDNER, "Laeufe")
    lauf = os.path.join(laeufe, sorted(os.listdir(laeufe))[-1]) if os.path.isdir(laeufe) and os.listdir(laeufe) else ""
    kopf = json.load(open(os.path.join(lauf, "lauf.json"), encoding="utf-8")) if lauf else {}
    check("Lauf-Sicherung mit Herkunft „Tiere zuordnen“", kopf.get("art") == ft.ART_TIERE and kopf.get("anzahl") == 2,
          kopf)
    check("Ältere Läufe ohne „art“: aus dem Modell abgeleitet", fb.lauf_art({"modell": "Tiere"}) == ft.ART_TIERE)
    with contextlib.redirect_stdout(io.StringIO()):
        check("Nichts bestätigt: nichts geschrieben", T.schreibe_namen(odw, T.TierVorschlaege(odw)) == (0, 0))

print("9) Schritt 187: Tiernamen sind geschützt wie Personen")
import ft_tags
meta = {"Subject": ["Luna", "Wiese", "Anna"], "Keywords": ["Luna", "Wiese"],
        "TagsList": ["Haustiere/Luna", "Wiese", "Personen/Anna"], "HierarchicalSubject": ["Haustiere|Luna", "Natur|Wiese"]}
check("Tiernamen zählen zu den geschützten Namen", {"luna", "anna"} <= ft_tags.personennamen_von(meta))
check("Zweig „Haustiere“ erkannt, „Tiere“ (Tierarten) nicht",
      ft_tags.ist_tiere_zweig("haustiere") and not ft_tags.ist_tiere_zweig("Tiere") and not ft_tags.ist_tiere_zweig("Natur"))
check("Tierart „Tiere/Hund“ bleibt NICHT bei „Alle Tags ersetzen“",
      not ft_tags.bleibt_beim_ersetzen("Tiere/Hund", "/", set(), set())
      and "hund" not in ft_tags.personennamen_von({"TagsList": ["Tiere/Hund"]}))
check("Bleibt bei „Alle Tags ersetzen“", ft_tags.bleibt_beim_ersetzen("Haustiere/Luna", "/", set(), set())
      and not ft_tags.bleibt_beim_ersetzen("Natur/Wiese", "/", set(), set()))
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
_alt_ers = ft.ALLE_TAGS_ERSETZEN
ft.ALLE_TAGS_ERSETZEN = True
try:
    plan = ft.plane_tags(meta, ["Hund", "Gras"], kontext, "x.jpg")
finally:
    ft.ALLE_TAGS_ERSETZEN = _alt_ers
check("„ALLE vorhandenen Tags ersetzen“: Luna bleibt, Wiese fällt weg",
      "Luna" in plan["subject"] and "Wiese" not in plan["subject"] and "Hund" in plan["subject"], plan["subject"])
check("… auch in der digiKam-Hierarchie", "Haustiere/Luna" in plan.get("tagslist", []) and
      "Haustiere|Luna" in plan.get("hierarchicalsubject", []), (plan.get("tagslist"), plan.get("hierarchicalsubject")))
check("Fotos nur mit Tiername gelten nicht als getaggt",
      not ft_tags.hat_sach_tags_oder_beschreibung({"Subject": ["Luna"], "TagsList": ["Haustiere/Luna"]}))

print("10) Schritt 187: Mitsuchen beim Taggen und Meldungen")
_alt = (ft.TIERE_IM_LAUF, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN)
try:
    ft.TIERE_IM_LAUF, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = True, False, False
    check("Normaler Durchlauf: Tiere werden mitgesucht", ft.tiere_im_lauf_suchen())
    ft.NUR_VERGLEICHEN = True
    check("Vergleichsmodus: nicht", not ft.tiere_im_lauf_suchen())
    ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = False, True
    check("Nur analysieren: nicht", not ft.tiere_im_lauf_suchen())
    ft.NUR_ANALYSIEREN, ft.TIERE_IM_LAUF = False, False
    check("Häkchen aus: nicht", not ft.tiere_im_lauf_suchen())
finally:
    ft.TIERE_IM_LAUF, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = _alt
check("Standard: Tiere gleich mitsuchen = an", E.TIERE_IM_LAUF is True)
# tiere_nach_lauf mit ersetzter Erkennung
ft.BILD_ORDNER = such
_alt_t, _alt_v = T.tiere_eines_fotos, T.verfuegbar
T.tiere_eines_fotos, T.verfuegbar = falsche_tiere, lambda: (True, "")
try:
    import io as _io, contextlib as _cl
    puffer = _io.StringIO()
    with _cl.redirect_stdout(puffer):
        ft.tiere_nach_lauf([{"Vollstaendiger_Pfad": os.path.join(such, "b.jpg"), "Status": "Fertig"},
                            {"Vollstaendiger_Pfad": os.path.join(such, "a.jpg"), "Status": "Fehler KI"}])
        T.verfuegbar = lambda: (False, "Modell fehlt: modelle\\x.onnx")
        ft.tiere_nach_lauf([{"Vollstaendiger_Pfad": os.path.join(such, "b.jpg"), "Status": "Fertig"}])
finally:
    T.tiere_eines_fotos, T.verfuegbar = _alt_t, _alt_v
aus = puffer.getvalue()
check("Nach dem Lauf: nur fehlerfreie Fotos durchsucht, Hinweis auf „Haustiere“",
      "Tiere suchen in 1 bearbeiteten Foto " in aus and "Tiere:" in aus, aus)
check("Ohne Modelle: Hinweis, kein Abbruch", "Tiersuche übersprungen: Modell fehlt" in aus, aus)
import gui_texte
check("Fortschrittszeilen der Tiere ersetzen sich im Protokoll",
      gui_texte.fortschritt_art({"art": "aufgabe", "was": "tiere_suchen", "teil": None}) == ("tiere_suchen", None)
      and gui_texte.fortschritt_art({"art": "aufgabe", "was": "tiere_lernen", "teil": "namen_einlesen"})
      == ("tiere_lernen", "namen_einlesen")
      and gui_texte.fortschritt_art({"art": "aufgabe", "was": "gesichter_suchen", "teil": None})
      != gui_texte.fortschritt_art({"art": "aufgabe", "was": "tiere_suchen", "teil": None}))
_alt_v = T.verfuegbar
try:
    T.verfuegbar = lambda: (True, "")
    ft.TIERE_IM_LAUF = True
    check("Start-Rückfrage nennt die Tiersuche", "unter „Haustiere“" in gui_texte.tiere_hinweis_start())
    ft.TIERE_IM_LAUF = False
    check("… und wenn sie aus ist", gui_texte.tiere_hinweis_start() == "Tiere: werden nicht mitgesucht")
finally:
    T.verfuegbar = _alt_v
    ft.TIERE_IM_LAUF = True

print("11) Schritt 188: Seite „Haustiere“ und Fenster „Tiere zuordnen“")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)                    # Testfenster unsichtbar
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    root = None
    print(f"  (kein Fenster möglich: {e} - Teil übersprungen)")
if root:
    import Fotiqueta as gui
    import gui_einstellungen as GE
    epfad = os.path.join(tempfile.mkdtemp(), "e.json")
    app = gui.App(root, epfad)
    check("Seitenleiste: „Haustiere“ direkt nach „Gesichter“",
          list(app.nav)[:3] == ["taggen", "gesichter", "haustiere"], list(app.nav))
    check("Einstellungen der Tiere haben Eingabeelemente",
          all(k in app.vars for k in ("TIERE_IM_LAUF", "TIER_MIN_PX", "TIER_VORSCHLAEGE", "TIER_GRUPPIERUNG",
                                      "TIERE_ELTERNTAG")))
    check("Standardwerte: mitsuchen an, Zweig „Haustiere“, Mindestgröße 64",
          app.vars["TIERE_IM_LAUF"].get() is True and app.vars["TIERE_ELTERNTAG"].get() == "Haustiere"
          and str(app.vars["TIER_MIN_PX"].get()) == "64")
    check("Hilfe-Link der Seite zeigt auf ein vorhandenes Kapitel", gui.gui_system.HILFE_TEILE[("haustiere", None)]
          == "05_Gesichter" and os.path.isfile(os.path.join(paket, "Anleitung", "de", "05_Gesichter.pdf")))
    # Speichern und Laden
    app.vars["TIERE_IM_LAUF"].set(False); app.vars["TIER_VORSCHLAEGE"].set(1); app.vars["TIER_MIN_PX"].set("80")
    GE.speichere_einstellungen(app.werte(), epfad)
    w = GE.lade_einstellungen(epfad)
    check("Einstellungen der Tiere werden gespeichert und geladen",
          w["TIERE_IM_LAUF"] is False and int(w["TIER_VORSCHLAEGE"]) == 1 and int(w["TIER_MIN_PX"]) == 80,
          {k: w.get(k) for k in ("TIERE_IM_LAUF", "TIER_VORSCHLAEGE", "TIER_MIN_PX")})
    check("Regler hat Grenzen -2 … 2", GE.MINIMUM["TIER_VORSCHLAEGE"] == -2 and GE.MAXIMUM["TIER_VORSCHLAEGE"] == 2)
    app.vars["TIERE_IM_LAUF"].set(True); app.vars["TIER_VORSCHLAEGE"].set(0); app.vars["TIER_MIN_PX"].set("64")
    # Stand der Schritte
    app.zeige_seite("haustiere"); root.update()
    app.tiere_schritte_zeigen({"verfuegbar": True, "ordner": True, "dateien": 10, "nicht_durchsucht": 4,
                               "offen": (0, 0), "gefunden": 0, "gelernt": 0, "namen": 0})
    check("Noch nicht durchsucht: Schritt 1 rot offen, Weiter mit Schritt 1",
          "offen · 4 von 10" in app.ts_karten["suchen"][3].cget("text") and "Schritt 1" in app.ts_weiter.cget("text"))
    app.tiere_schritte_zeigen({"verfuegbar": True, "ordner": True, "dateien": 10, "nicht_durchsucht": 0,
                               "offen": (7, 5), "gefunden": 9, "gelernt": 3, "namen": 1})
    check("Durchsucht, 7 offen: Schritt 2 „7 offen“, „Jetzt zuordnen“, Zahl-Schild 7",
          app.ts_karten["zuordnen"][3].cget("text") == "7 offen" and "zuordnen" in app.ts_weiter.cget("text")
          and app.nav_zahl["haustiere"].cget("text") == "7" and app.nav_zahl["haustiere"].winfo_manager())
    app.tiere_schritte_zeigen({"verfuegbar": False, "grund": "Modell fehlt"})
    check("Ohne Modelle: Hinweis statt Schritte", "nicht verfügbar: Modell fehlt" in app.tiere_status.cget("text")
          and not app.nav_zahl["haustiere"].winfo_manager())
    st = app.tiere_stand(ordner)
    check("Stand aus echten Daten (Ordner aus Teil 3)", st is not None and st["ordner"] and st["gefunden"] >= 0, st)
    # Fenster mit den künstlichen Tieren aus Teil 3
    T.speichere_sammlung(samml)
    os.makedirs(od.bilder, exist_ok=True)                # Teil 5 hat alle Tier-Daten gelöscht - wieder anlegen
    od.speichere()
    for i in od.g:
        Image.new("RGB", (60, 60), (120, 90, 60)).save(od.ausschnitt_pfad(i))
    for d in ("f1.jpg", "f2.jpg", "f3.jpg", "f4.jpg", "f5.jpg"):
        Image.new("RGB", (800, 600), (120, 110, 100)).save(os.path.join(ordner, d))
    ft.BILD_ORDNER = ordner
    f = gui.TiereFenster(app, T.TierDaten(ordner))
    root.update()
    check("Fenster heißt „Tiere zuordnen“ und nutzt die Tier-Vorschläge",
          f.fenster.title().startswith("Tiere zuordnen") and isinstance(f.vs, T.TierVorschlaege))
    check("Knöpfe für Tiere („Kein Tier“, Tierbild)", f.knoepfe["kein"][1] == "Kein Tier (Fehlerkennung)"
          and f.b_pbild.cget("text") == "Als Tierbild")
    titel = [t for s, t, ks in f.gruppen_liste if ks]
    check("Gruppen: Vorschlag Luna, Bestätigt Bello", "Luna" in titel and "Bestätigt" in titel, titel)
    check("Offen-Zeile spricht von Tieren", "Tier" in f.l_offen.cget("text"), f.l_offen.cget("text"))
    f.oeffne_gruppe(("v", "Luna")); f.alle_markieren(); f.aktion("ok")
    check("Bestätigen zählt im Schreiben-Knopf", len(f.vs.zu_schreiben()) >= 3, f.b_schreiben.cget("text"))
    _g0 = next(iter(f.od.g.values()))                  # Schritt 199: direkt prüfen (vorher bei leerer Vorschau immer wahr)
    check("Größe des Tiers in der Vorschau", f.groesse_text(_g0).startswith("Tier "), f.groesse_text(_g0))
    check("Schreibweg: ft_tiere (nur Tags)", f.namen_schreiben.__func__ is gui.TiereFenster.namen_schreiben)
    check("Tierbild in eigenem Ordner", f.bild_pfad("Luna").startswith(T.daten_ordner()))
    f.vs.rueckgaengig()
    _seiten = []
    app.zeige_seite("taggen")
    _alt_zs = app.zeige_seite
    app.zeige_seite = lambda s, unter=None: _seiten.append(s)
    f.einstellungen()
    app.zeige_seite = _alt_zs
    check("„Einstellungen …“ führt zur Seite „Haustiere“", _seiten == ["haustiere"], _seiten)
    f.fenster.destroy(); root.update()
    check("Gesichter-Fenster unverändert („Kein Gesicht“)", gui.GesichterFenster.T["kein"] == "Kein Gesicht (Fehlerkennung)"
          and gui.GesichterFenster.SEITE == "gesichter")
    check("Rückfrage-Text vor der Suche nennt Tiere", "nach Tieren durchsucht" in gui.gui_texte.tiere_suche_frage(5, 10))
    # Schritt 189: „… auch im Vergleichsmodus“ ausgegraut, solange „Tiere gleich mitsuchen“ aus ist
    _hk = [w for w in app.seiten["Haustiere"].winfo_children()]
    def _alle(w):
        yield w
        for c in w.winfo_children():
            yield from _alle(c)
    _vg = [w for w in _alle(app.seiten["Haustiere"]) if isinstance(w, gui.ttk.Checkbutton)
           and w.cget("text") == "auch im Vergleichsmodus"]
    app.vars["TIERE_IM_LAUF"].set(False); root.update()
    _aus = _vg and str(_vg[0].cget("state")) == "disabled"
    app.vars["TIERE_IM_LAUF"].set(True); root.update()
    check("Schritt 189: Häkchen „auch im Vergleichsmodus“, ausgegraut ohne „mitsuchen“, Standard aus",
          _aus and str(_vg[0].cget("state")) == "normal" and app.vars["TIERE_IM_VERGLEICH"].get() is False)
    check("Schritt 191: Feld „Mindestschärfe eines Tiers“, Standard 40",
          str(app.vars["TIER_MIN_SCHAERFE"].get()) == "40" and GE.MINIMUM["TIER_MIN_SCHAERFE"] == 0)
    # Schritt 193: Fortschrittszeile und Balken auch für die Tier-Phasen
    app.aktualisiere_fortschritt("Tiere suchen: 5/10 Fotos, noch ca. 1 min",
                                 {"art": "aufgabe", "was": "tiere_suchen", "nr": 5, "gesamt": 10})
    check("Schritt 193: „Tiere suchen: 5/10 Fotos“ in Fortschrittszeile und Balken",
          app.fortschritt_text.cget("text").startswith("Tiere suchen: 5/10")
          and float(app.balken.cget("value")) == 5 and float(app.balken.cget("maximum")) == 10)
    check("Schritt 193: Stopp-Knopf heißt „Stoppen“ (auch beim Lernen/Schreiben)",
          app.tiere_stopp_knopf.cget("text") == "Stoppen")
    root.destroy()

print("12) Schritte 189-192: Vergleichsmodus, „Vorhanden“ nach Namen, Mindestschärfe, Umzug")
_alt = (ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN)
try:
    ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = True, True, True, False
    check("189: Vergleichsmodus mit „auch im Vergleichsmodus“: Tiere werden gesucht", ft.tiere_im_lauf_suchen())
    ft.NUR_ANALYSIEREN = True
    check("189: … nie bei „Nur analysieren“", not ft.tiere_im_lauf_suchen())
    ft.NUR_ANALYSIEREN, ft.TIERE_IM_VERGLEICH = False, False
    check("189: ohne das Häkchen nicht im Vergleichsmodus", not ft.tiere_im_lauf_suchen())
    ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH = False, True
    check("189: wirkt nur mit „mitsuchen“", not ft.tiere_im_lauf_suchen())
finally:
    ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = _alt

# 190: je vorhandenem Namen eine Gruppe (Tiere und Gesichter)
odv = T.TierDaten(tempfile.mkdtemp())
for n, rel in (("Luna", "v1.jpg"), ("Luna", "v2.jpg"), ("bello", "v3.jpg"), ("Rex", "v4.jpg")):
    i = odv.naechste_id; odv.naechste_id += 1
    odv.g[i] = {"rel": rel, "v": tier("Luna" if n == "Luna" else "Rex"), "box": np.array([5, 5, 50, 50], np.float32),
                "seite": 400, "sicherheit": 0.6, "lang": 1600.0, "name": n, "groesse": (800, 600), "schaerfe": 300.0}
    odv.fotos[rel] = {"mtime": 0, "ids": [i]}
gr = [(s, t, len(ks)) for s, t, ks in T.TierVorschlaege(odv, samml).gruppen() if s[0] == "vorhanden"]
check("190: Tiere – je Name eine Gruppe, nach Namen sortiert (ohne Groß/Klein)",
      gr == [(("vorhanden", "bello"), "bello", 1), (("vorhanden", "Luna"), "Luna", 2),
             (("vorhanden", "Rex"), "Rex", 1)], gr)
odg = G.OrdnerDaten(tempfile.mkdtemp())
for n, rel in (("Anna", "p1.jpg"), ("Bert", "p2.jpg"), ("Anna", "p3.jpg")):
    i = odg.naechste_id; odg.naechste_id += 1
    odg.g[i] = {"rel": rel, "v": einheit(rng.normal(size=128)), "box": np.array([5, 5, 50, 50], np.float32),
                "breite": 200, "schaerfe": 300, "lang": 1600.0, "name": n, "groesse": (800, 600)}
    odg.fotos[rel] = {"mtime": 0, "ids": [i]}
_leer = {"v": np.zeros((0, 128), np.float32), "name": np.array([], dtype=str), "pfad": np.array([], dtype=str),
         "stand": {}}
grg = [(s, t, len(ks)) for s, t, ks in G.Vorschlaege(odg, _leer).gruppen() if s[0] == "vorhanden"]
check("190: Gesichter – ebenso je Person eine Gruppe",
      grg == [(("vorhanden", "Anna"), "Anna", 2), (("vorhanden", "Bert"), "Bert", 1)], grg)

# 191: Mindestschärfe
scharf = Image.new("RGB", (200, 200), "white")
_z = __import__("PIL.ImageDraw", fromlist=["Draw"]).Draw(scharf)
for x in range(0, 200, 10):
    for y in range(0, 200, 10):
        if (x + y) // 10 % 2:
            _z.rectangle([x, y, x + 9, y + 9], fill="black")
from PIL import ImageFilter
weich = scharf.filter(ImageFilter.GaussianBlur(12))
s1, s2 = T.tier_schaerfe(scharf, (0, 0, 200, 200)), T.tier_schaerfe(weich, (0, 0, 200, 200))
check("191: Schärfe – scharfes Muster deutlich über verwischtem", s1 > 10 * max(s2, 1) and s2 < 40, (s1, s2))
check("191: unter der Mindestschärfe ausgeblendet", not T.sichtbar(400, 1600, schaerfe=20, min_schaerfe=40)
      and T.sichtbar(400, 1600, schaerfe=46, min_schaerfe=40))
check("191: nicht gemessen (alte Daten, -1) zählt als scharf", T.sichtbar(400, 1600, schaerfe=-1, min_schaerfe=40)
      and T.sichtbar(400, 1600, schaerfe=None, min_schaerfe=40))
check("191: 0 = aus", T.sichtbar(400, 1600, schaerfe=1, min_schaerfe=0))
_alt_ms = E.TIER_MIN_SCHAERFE
E.TIER_MIN_SCHAERFE = 400
odv.g[min(odv.g)]["name"] = ""
check("191: wirkt in den Vorschlägen (Status „ausgeblendet“)",
      T.TierVorschlaege(odv, samml).status(0) == "ausgeblendet")
E.TIER_MIN_SCHAERFE = _alt_ms
odv.speichere()
check("191: Schärfe wird gespeichert", abs(T.TierDaten(odv.ordner).g[min(odv.g)]["schaerfe"] - 300.0) < 0.01)
# alte Daten (Version 1, ohne Schärfe): laden geht, Fotos werden neu untersucht
alt_ord = tempfile.mkdtemp()
oda = T.TierDaten(alt_ord)
np.savez_compressed(oda.daten_datei, id=np.array([0], np.int64), v=np.zeros((1, T.DIM), np.float32),
                    rel=np.array(["x.jpg"]), box=np.zeros((1, 4), np.float32),
                    info=np.array([[300, 0.6, 1600]], np.float32), name=np.array([""]),
                    groesse=np.array([[800, 600]], np.int32))
json.dump({"version": 1, "fotos": {"x.jpg": {"mtime": 123.0, "ids": [0]}}, "naechste_id": 1},
          open(oda.index_datei, "w", encoding="utf-8"))
oda = T.TierDaten(alt_ord)
check("191: alte Tier-Daten laden (Schärfe -1) und beim nächsten Suchen neu untersuchen",
      oda.g[0]["schaerfe"] == -1.0 and oda.fotos["x.jpg"]["mtime"] is None)

# 192: Umzug mit Tier-Daten
import gui_einstellungen as GE2
quelle_app = tempfile.mkdtemp()
os.environ["APPDATA"] = quelle_app
T.speichere_sammlung(samml)
zip_pfad = os.path.join(tempfile.mkdtemp(), "umzug.zip")
info = GE2.exportiere_alles(GE2.standardwerte(), zip_pfad)
import zipfile
with zipfile.ZipFile(zip_pfad) as zz:
    namen_zip = zz.namelist()
check("192: Export enthält die Tier-Daten (ohne Rückfrage, nicht biometrisch)",
      info["tiere"] >= 1 and "Tiere/sammlung.npz" in namen_zip and not any(n.startswith("Gesichter/") for n in namen_zip),
      (info, namen_zip))
ziel_app = tempfile.mkdtemp()
os.environ["APPDATA"] = ziel_app
T.speichere_sammlung({"v": [tier("Rex")], "name": ["Alt"], "pfad": ["X:\\alt.jpg"], "stand": {}})
epf = os.path.join(ziel_app, "Fotiqueta", "gui_einstellungen.json")
os.makedirs(os.path.dirname(epf), exist_ok=True)
werte_imp, info_imp = GE2.importiere_alles(zip_pfad, epf)
s_neu = T.lade_sammlung()
check("192: Import ersetzt die Tier-Daten (kein Gemisch)", info_imp["tiere"] >= 1 and "Alt" not in set(s_neu["name"])
      and {"Luna", "Rex"} <= set(s_neu["name"]), (info_imp.get("tiere"), set(s_neu["name"])))
with zipfile.ZipFile(info_imp["sicherung"]) as zz:
    check("192: vorheriger Stand samt alten Tier-Daten gesichert", "Tiere/sammlung.npz" in zz.namelist())
check("192: fremde Dateiarten unter „Tiere/“ werden nicht eingespielt",
      GE2._umzug_ziel("Tiere/boese.exe", epf) is None and GE2._umzug_ziel("Tiere/../x.npz", epf) is None
      and GE2._umzug_ziel("Tiere/ordner_1/tiere.npz", epf) is not None)
check("193: Import ersetzt die Tier-Daten ohne liegengebliebenen Beiseite-Ordner",
      not os.path.exists(T.daten_ordner() + ".vor_import"))

print("13) Schritt 193: Befunde der Code-Prüfung")
from PIL import ImageDraw
def gemischt(a, b):
    """Vektor mit Ähnlichkeit a zu e1 (Luna) und b zu e2 (Bello)."""
    rest = max(0.0, 1 - a * a - b * b) ** 0.5
    v = np.zeros(T.DIM, np.float32); v[0], v[1], v[2] = a, b, rest
    return v
e1, e2 = np.zeros(T.DIM, np.float32), np.zeros(T.DIM, np.float32); e1[0] = 1; e2[1] = 1
zwei = {"v": [e1, e2], "name": ["Luna", "Bello"], "pfad": ["X:\\l.jpg", "X:\\b.jpg"], "stand": {}}
os.environ["APPDATA"] = tempfile.mkdtemp()
odz = T.TierDaten(tempfile.mkdtemp())
for nr, vek in enumerate((gemischt(0.80, 0.30), gemischt(0.50, 0.49))):
    i = odz.naechste_id; odz.naechste_id += 1
    odz.g[i] = {"rel": "z.jpg", "v": vek, "box": np.array([10 + 200 * nr, 10, 150, 150], np.float32), "seite": 400,
                "sicherheit": 0.6, "lang": 1600.0, "name": "", "groesse": (800, 600), "schaerfe": 300.0}
    odz.fotos.setdefault("z.jpg", {"mtime": 0, "ids": []})["ids"].append(i)
vz = T.TierVorschlaege(odz, zwei)
check("Abstand: zweideutiger zweiter Fund im selben Foto wird nicht „sicher“ (Bello 0,49 / Luna 0,50)",
      vz.p1[1] == "Bello" and vz.stufe(1) != "hoch" and vz.p2[1] == "Luna", (vz.p1[1], vz.stufe(1), vz.p2[1], vz.s2[1]))
check("… der eindeutige erste bleibt „sicher Luna“", vz.p1[0] == "Luna" and vz.stufe(0) == "hoch")
# verdacht: vorhandener Name, der nicht gelernt ist -> kein „Prüfen“
odp = T.TierDaten(tempfile.mkdtemp())
odp.g[0] = {"rel": "p.jpg", "v": gemischt(0.1, 0.6), "box": np.array([1, 1, 90, 90], np.float32), "seite": 400,
            "sicherheit": 0.6, "lang": 1600.0, "name": "Luna", "groesse": (800, 600), "schaerfe": 300.0}
odp.fotos["p.jpg"] = {"mtime": 0, "ids": [0]}
nur_bello = {"v": [e2], "name": ["Bello"], "pfad": ["X:\\b.jpg"], "stand": {}}
vp = T.TierVorschlaege(odp, nur_bello)
gp = {s[0]: ks for s, t, ks in vp.gruppen()}
check("Nicht gelernter vorhandener Name landet nicht in „Prüfen“", vp.verdacht(0)[0] is False and not gp.get("pruefen"),
      vp.verdacht(0))
check("„Prüfen“ der Tiere mit dem Tier-Abstand", T.TierVorschlaege.PRUEF == T.ABSTAND)
# Rückgängig-Text der Tiere
vp.setze([0], "kein")
# Schritt 215: gespeichert werden Aktion/Anzahl, den Text baut rueck_text (Sprache)
check("Rückgängig-Text „kein Tier“ statt „kein Gesicht“", vp.rueck_text(odp.rueck[-1]) == "1× kein Tier"
      and odp.rueck[-1]["aktion"] == "kein" and "text" not in odp.rueck[-1], odp.rueck[-1])
# Namen beim Neu-Untersuchen erhalten
neu_ord = tempfile.mkdtemp()
Image.new("RGB", (80, 60)).save(os.path.join(neu_ord, "n.jpg"))
odn = T.TierDaten(neu_ord)
for i, (nm, x) in enumerate((("Luna", 0), ("", 40))):
    odn.g[i] = {"rel": "n.jpg", "v": e1, "box": np.array([x, 0, 30, 30], np.float32), "seite": 300, "sicherheit": 0.6,
                "lang": 1600.0, "name": nm, "groesse": (80, 60), "schaerfe": 300.0}
odn.fotos["n.jpg"] = {"mtime": None, "ids": [0, 1]}
odn.naechste_id = 2
_alt_t = T.tiere_eines_fotos
T.tiere_eines_fotos = lambda pfad, namen=None: [
    {"v": e1, "box": np.array([x, 0, 30, 30], np.float32), "seite": 300.0, "sicherheit": 0.7, "lang": 1600.0,
     "name": "", "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (80, 60), "schaerfe": 300.0} for x in (0, 40)]
try:
    odn.foto_aufnehmen(os.path.join(neu_ord, "n.jpg"), {"namen": ["Luna"]})
    namen_neu = sorted((float(g["box"][0]), g["name"]) for g in odn.g.values())
    check("Neu untersucht (2 Funde, 1 Tag): geschriebener Name bleibt am richtigen Tier",
          namen_neu == [(0.0, "Luna"), (40.0, "")], namen_neu)
    odn.foto_aufnehmen(os.path.join(neu_ord, "n.jpg"), {"namen": []})
    check("… aber nicht, wenn der Tag nicht mehr im Foto steht", all(not g["name"] for g in odn.g.values()))
finally:
    T.tiere_eines_fotos = _alt_t
# Schritt 199 (Code-Prüfung): braucht_suche wieder nur über das Datum - Metadaten-Schreiben mit -P (gleiches Datum,
# andere Größe) löst KEINE Neusuche aus; „Lauf rückgängig“ markiert die Fotos selbst (fotos_neu_untersuchen)
p_n = os.path.join(neu_ord, "n.jpg")
mt = os.path.getmtime(p_n)
odn.fotos["n.jpg"]["mtime"] = round(mt, 2)
odn.speichere()
check("Unverändert: keine neue Suche", not odn.braucht_suche(p_n))
with open(p_n, "ab") as fh:
    fh.write(b"0" * 100)
os.utime(p_n, (mt, mt))
check("199: gleiches Datum, andere Größe (Schreiben mit -P): keine Neusuche", not odn.braucht_suche(p_n))
check("199: fotos_neu_untersuchen markiert das Foto (Tier-Daten)",
      G.fotos_neu_untersuchen([p_n], T.daten_ordner()) == 1 and T.TierDaten(neu_ord).braucht_suche(p_n))
check("199: … in den Gesichter-Daten ohne diesen Ordner: nichts", G.fotos_neu_untersuchen([p_n]) == 0)
# Lernsammlung: Korrektur ersetzt, Bibliothek-Lernen löscht nichts Fremdes
ap = os.path.join(neu_ord, "n.jpg")
T.sammlung_ergaenzen([(ap, "Luna", e1)])
T.sammlung_ergaenzen([(ap, "Bello", e1)])
s_k = T.lade_sammlung()
check("Korrektur Luna -> Bello: derselbe Fingerabdruck nur noch unter Bello",
      [n for n, p in zip(s_k["name"], s_k["pfad"]) if os.path.normcase(p) == os.path.normcase(ap)] == ["Bello"],
      list(zip(s_k["name"], s_k["pfad"])))
bib = tempfile.mkdtemp()
for n in ("eins.jpg", "zwei.jpg"):
    Image.new("RGB", (80, 60)).save(os.path.join(bib, n))
T.sammlung_ergaenzen([(os.path.join(bib, "zwei.jpg"), "Luna", e1), (os.path.join(bib, "zwei.jpg"), "Bello", e2)])
_alt_n, _alt_t = T.lies_tiernamen, T.tiere_eines_fotos
T.lies_tiernamen = lambda dateien, abbruch=None, fortschritt=None, wofuer="", was="": {
    os.path.normcase(os.path.normpath(p)): {"pfad": p, "namen": (["Luna"] if p.endswith("eins.jpg") else ["Luna", "Bello"])}
    for p in dateien}
T.tiere_eines_fotos = lambda pfad, namen=None: [
    {"v": e1, "box": np.array([0, 0, 30, 30], np.float32), "seite": 300.0, "sicherheit": 0.7, "lang": 1600.0,
     "name": (namen[0] if namen and len(namen) == 1 else ""), "ausschnitt": Image.new("RGB", (30, 30)),
     "bildgroesse": (80, 60), "schaerfe": 300.0}]
try:
    T.lerne_bibliothek(bib, fortschritt=lambda t: None)
finally:
    T.lies_tiernamen, T.tiere_eines_fotos = _alt_n, _alt_t
s_l = T.lade_sammlung()
paare = sorted((os.path.basename(p), n) for n, p in zip(s_l["name"], s_l["pfad"]))
check("Bibliothek lernen: im Fenster Gelerntes (Foto außerhalb, Foto mit 2 Tieren) bleibt, neues kommt dazu",
      ("n.jpg", "Bello") in paare and ("zwei.jpg", "Luna") in paare and ("zwei.jpg", "Bello") in paare
      and ("eins.jpg", "Luna") in paare, paare)
# Schärfe kleiner Tiere nicht hochgerechnet
klein = Image.new("RGB", (100, 100), "white")
zk = ImageDraw.Draw(klein)
for x in range(0, 100, 5):
    for y in range(0, 100, 5):
        if (x + y) // 5 % 2:
            zk.rectangle([x, y, x + 4, y + 4], fill="black")
check("Kleines, scharfes Tier (100 px) gilt als scharf (nicht hochgerechnet)",
      T.tier_schaerfe(klein, (0, 0, 100, 100)) > 40, T.tier_schaerfe(klein, (0, 0, 100, 100)))
# Namen und Zweig
check("Zweig ohne Groß-/Kleinschreibung", T.namen_aus_tags(["haustiere/Luna"], [" HAUSTIERE |Rex"]) == ["Luna", "Rex"])
check("„/“ und „|“ im Namen werden ersetzt", T.sauberer_name(" Mia/Max |Moritz ") == "Mia-Max -Moritz")
# Tag-Editor zeigt Tiernamen
import ft_tageditor
info = ft_tageditor.editor_info({"SourceFile": "x.jpg", "Subject": ["Luna", "Wiese", "Anna"],
                                 "TagsList": ["Haustiere/Luna", "Wiese", "Personen/Anna"]})
check("Tag-Editor zeigt Tiernamen als Tag (Person nicht)", "Luna" in info["tags"] and "Anna" not in info["tags"],
      info["tags"])
check("… und lässt ihn entfernen", ft_tageditor.editor_tag_entfernen(info, ft_tageditor.editor_aenderung_neu(), "Luna"))
check("Für das Taggen bleiben Tiernamen geschützt",
      "luna" in ft_tags.personennamen_von({"TagsList": ["Haustiere/Luna"]}))
# Warnung vor dem Umbenennen nennt Tier-Daten
w_ord = tempfile.mkdtemp()
Image.new("RGB", (80, 60)).save(os.path.join(w_ord, "w.jpg"))
odw2 = T.TierDaten(w_ord)
odw2.g[0] = {"rel": "w.jpg", "v": e1, "box": np.array([0, 0, 30, 30], np.float32), "seite": 300, "sicherheit": 0.6,
             "lang": 1600.0, "name": "", "groesse": (80, 60), "schaerfe": 300.0}
odw2.fotos["w.jpg"] = {"mtime": 0, "ids": [0]}
odw2.entsch[0] = {"a": "kein"}
odw2.speichere()
import gui_texte as GT
hinweis = GT.gesichter_hinweis_umbenennen(w_ord, [{"Ordner": w_ord, "Alt": "w.jpg", "Grund": "Datum"}])
check("Umbenennen: Warnung nennt Tier-Daten und offene Entscheidungen",
      "Tiere" in hinweis and "Kein Tier" in hinweis, hinweis)
# Schreiben mit echtem ExifTool: Zahlen-Schlagwörter, kein Marker, Zweig-Schreibweise, sauberer Name
if os.path.isfile(et) or shutil.which(et):
    bz = tempfile.mkdtemp()
    pz = os.path.join(bz, "s.jpg")
    Image.new("RGB", (120, 90), (90, 120, 160)).save(pz)
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:Subject=24.10", "-XMP:Subject=true",
                    "-XMP:TagsList=haustiere/Alt", "-XMP:TagsList=24.10", pz], check=True)
    ft.SICHERUNG_ORDNER = tempfile.mkdtemp()
    ods = T.TierDaten(bz)
    ods.g[0] = {"rel": "s.jpg", "v": e1, "box": np.array([0, 0, 30, 30], np.float32), "seite": 300, "sicherheit": 0.6,
                "lang": 1600.0, "name": "Alt", "groesse": (120, 90), "schaerfe": 300.0}
    ods.fotos["s.jpg"] = {"mtime": 0, "ids": [0]}
    ods.entsch[0] = {"a": "name", "n": "Mia/Max"}
    with contextlib.redirect_stdout(io.StringIO()):
        T.schreibe_namen(ods, T.TierVorschlaege(ods, zwei), fortschritt=lambda t: None)
    m = json.loads(subprocess.run([et, "-j", "-api", "StructFormat=JSONQ", "-XMP:Subject", "-XMP:TagsList",
                                   "-XMP:HistorySoftwareAgent", pz], capture_output=True).stdout)[0]
    tl = m.get("TagsList") if isinstance(m.get("TagsList"), list) else [m.get("TagsList")]
    su = m.get("Subject") if isinstance(m.get("Subject"), list) else [m.get("Subject")]
    check("Zahlen-Schlagwörter bleiben unverändert („24.10“, „true“)", "24.10" in su and "true" in su
          and "24.10" in tl, (su, tl))
    check("Korrektur im klein geschriebenen Zweig: alter Name weg, Schreibweise des Zweigs behalten",
          "haustiere/Alt" not in tl and "haustiere/Mia-Max" in tl, tl)
    check("Kein Fotiqueta-Marker beim Schreiben von Tiernamen", "HistorySoftwareAgent" not in m, m)
    check("Name ohne „/“ im Fenster-Speicher", ods.g[0]["name"] == "Mia-Max", ods.g[0]["name"])

print("14) Schritt 194: Doppelfunde (ganzer Hund + Kopf)")
gross = np.array([[0, 0, 400, 300], [220, 100, 400, 300], [500, 0, 700, 200]], np.float32)   # x1,y1,x2,y2
behalten = T._nms(gross, np.array([0.8, 0.6, 0.5], np.float32))
check("Rahmen, der zu großen Teilen im besseren liegt, wird verworfen; ein anderes Tier daneben bleibt",
      sorted(behalten) == [0, 2], behalten)
behalten2 = T._nms(gross[[0, 2]], np.array([0.8, 0.7], np.float32))
check("Zwei getrennte Tiere bleiben beide", sorted(behalten2) == [0, 1], behalten2)
# Kein Ersatzname, wenn ein im Foto vergebener Name viel ähnlicher ist
drei = {"v": [e1, e2, np.eye(T.DIM, dtype=np.float32)[3]], "name": ["Luna", "Bello", "Rex"],
        "pfad": ["X:\\l.jpg", "X:\\b.jpg", "X:\\r.jpg"], "stand": {}}
def mit_rex(a, b, c):
    rest = max(0.0, 1 - a * a - b * b - c * c) ** 0.5
    v = np.zeros(T.DIM, np.float32); v[0], v[1], v[3], v[2] = a, b, c, rest
    return v
odd = T.TierDaten(tempfile.mkdtemp())
# Schritt 199 (Code-Prüfung): der Ersatzname „Rex“ liegt mit 0,40 ÜBER der Vorschlagsgrenze 0,35 - so prüft der Test
# wirklich die Doppelfund-Regel (vorher lag er mit 0,30 ohnehin darunter, der Test bestand auch ohne sie)
for i, (nm, vek) in enumerate((("Luna", mit_rex(0.95, 0.1, 0.2)), ("", mit_rex(0.91, 0.1, 0.40)))):
    odd.g[i] = {"rel": "d.jpg", "v": vek, "box": np.array([0 if i == 0 else 200, 0, 150, 150], np.float32),
                "seite": 400, "sicherheit": 0.6, "lang": 1600.0, "name": nm, "groesse": (800, 600), "schaerfe": 300.0}
    odd.fotos.setdefault("d.jpg", {"mtime": 0, "ids": []})["ids"].append(i)
vd = T.TierVorschlaege(odd, drei)
check("Ersatzname Rex läge über der Vorschlagsgrenze (Test prüft die Regel wirklich)",
      vd.P[1, list(vd.pnamen).index("Rex")] >= vd.unsicher, vd.P[1])
check("Doppelfund wie Luna (0,91, im Foto vergeben): kein Ersatzname „Rex“, sondern Hinweis",
      vd.stufe(1) == "keine" and vd.doppelt.get(1, ("",))[0] == "Luna", (vd.p1[1], vd.s1[1], vd.doppelt))
gl = [(s, ks) for s, t, ks in vd.gruppen()]               # Schritt 199: Liste statt dict (Schlüssel können sich doppeln)
check("… landet bei den Unbekannten, nicht unter einem Vorschlag",
      any(1 in ks for s, ks in gl if s[0] in ("e", "u")) and not any(1 in ks for s, ks in gl if s[0] == "v"), gl)
check("Gesichter: diese Regel ist aus (DOPPELT = None)", G.Vorschlaege.DOPPELT is None and T.TierVorschlaege.DOPPELT == 0.15)
check("Datenversion 3: Ordner werden einmal neu durchsucht (Namen bleiben, Schritt 193)", T.DATEN_VERSION == 3)

print("15) Schritt 199: Befunde der Code-Prüfung (max)")
import io, contextlib
import ft_tags as FT
# --- Tier-Zweig verschachtelt / „Haustiere“ allein / Tierarten
E.TIERE_ELTERNTAG = "Tiere/Haustiere"
check("Verschachtelter Zweig: Name wird erkannt",
      T.namen_aus_tags(["Tiere/Haustiere/Luna", "Tiere/Hund"], ["Tiere|Haustiere|Luna"]) == ["Luna"])
check("… und geschützt (personennamen_von, Alle Tags ersetzen)",
      "luna" in FT.personennamen_von({"TagsList": ["Tiere/Haustiere/Luna"]})
      and FT.bleibt_beim_ersetzen("Tiere/Haustiere/Luna", "/", set(), set())
      and not FT.bleibt_beim_ersetzen("Tiere/Hund", "/", set(), set()))
E.TIERE_ELTERNTAG = "Haustiere"
check("Der Tag „Haustiere“ allein ist kein Tiername und bleibt nicht beim Ersetzen",
      not FT.ist_tiere_pfad(["Haustiere"]) and not FT.bleibt_beim_ersetzen("Haustiere", "/", set(), set()))
E.TIERE_ELTERNTAG = ""
check("Leerer Zweig: nichts gilt als Tiername", T.namen_aus_tags(["/Luna"], ["|Luna"]) == [] and
      not FT.ist_tiere_pfad(["", "Luna"]))
E.TIERE_ELTERNTAG = "Haustiere"
import gui_einstellungen as GE3
_w = dict(GE3.standardwerte(), BILD_ORDNER=tempfile.mkdtemp(), TIERE_ELTERNTAG="  ")
check("Leerer Zweig wird beim Übernehmen abgelehnt",
      any("Tiernamen" in f for f in GE3.uebernehme_einstellungen(_w)))
_w["TIERE_ELTERNTAG"] = " Tiere / Haustiere "
check("… Leerzeichen am Rand werden bereinigt",
      GE3.uebernehme_einstellungen(_w) == [] and E.TIERE_ELTERNTAG == "Tiere/Haustiere", E.TIERE_ELTERNTAG)
_w["TIERE_ELTERNTAG"] = "Haustiere"; GE3.uebernehme_einstellungen(_w)
# --- Tag-Editor: Tiername kommt unter den Zweig
_meta = {"a.jpg": {"TagsList": ["Haustiere/Luna", "Natur/Wiese"]}, "b.jpg": {"TagsList": ["Urlaub"]}}
check("Tag-Editor-Hierarchie kennt den Tier-Pfad (luna -> Haustiere/Luna)",
      FT.sammle_hierarchie(_meta, mit_tieren=False).get("luna") == "Haustiere/Luna"
      and "luna" not in FT.sammle_hierarchie(_meta))
import ft_tageditor as TE
check("… auch über editor_hierarchie", TE.editor_hierarchie({p: {"meta": m} for p, m in _meta.items()}).get("luna")
      == "Haustiere/Luna")
# --- JSONQ-Werte wie früher, Textfelder bleiben Text
import ft_exiftool as FX
_d = FX.json_laden('[{"SourceFile": "x.jpg", "Subject": ["24.10", "true", "007"], "GPSLatitude": "48.25", '
                   '"Orientation": "6", "Description": "2023"}]')[0]
check("Schlagwörter bleiben Text („24.10“, „true“)", _d["Subject"] == ["24.10", "true", "007"], _d)
check("Zahlenfelder wieder als Zahl (GPS, Orientation), Beschreibung bleibt Text",
      _d["GPSLatitude"] == 48.25 and _d["Orientation"] == 6 and _d["Description"] == "2023", _d)
# --- Entscheidungen übertragen beim Neudurchsuchen
odu = T.TierDaten(tempfile.mkdtemp())
pu = os.path.join(odu.ordner, "u.jpg"); Image.new("RGB", (80, 60)).save(pu)
odu.g[0] = {"rel": "u.jpg", "v": e1, "box": np.array([0, 0, 400, 300], np.float32), "seite": 300, "sicherheit": 0.8,
            "lang": 1600.0, "name": "Luna", "groesse": (800, 600), "schaerfe": 300.0}           # ganzer Hund, benannt
odu.g[1] = {"rel": "u.jpg", "v": e1, "box": np.array([0, 0, 300, 200], np.float32), "seite": 200, "sicherheit": 0.5,
            "lang": 1600.0, "name": "", "groesse": (800, 600), "schaerfe": 300.0}   # Teil des Hundes darin (IoU 0,5)
odu.fotos["u.jpg"] = {"mtime": None, "ids": [0, 1]}; odu.naechste_id = 2
odu.entsch[1] = {"a": "kein"}
_alt_t = T.tiere_eines_fotos
T.tiere_eines_fotos = lambda pfad, namen=None: [
    {"v": e1, "box": np.array([0, 0, 400, 300], np.float32), "seite": 300.0, "sicherheit": 0.8, "lang": 1600.0,
     "name": "Luna", "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (800, 600), "schaerfe": 300.0}]
try:
    odu.foto_aufnehmen(pu, {"namen": ["Luna"]})
    neu_id = odu.fotos["u.jpg"]["ids"][0]
    check("Benannter Fund bekommt kein „kein Tier“ eines verworfenen Doppelfunds",
          odu.g[neu_id]["name"] == "Luna" and neu_id not in odu.entsch, (odu.g[neu_id]["name"], odu.entsch))
    odu.g[neu_id]["name"] = ""
    _kopf = max(odu.g) + 1
    odu.g[_kopf] = {"rel": "u.jpg", "v": e1, "box": np.array([300, 0, 100, 100], np.float32), "seite": 100,
                    "sicherheit": 0.5, "lang": 1600.0, "name": "", "groesse": (800, 600), "schaerfe": 300.0}
    odu.fotos["u.jpg"]["ids"].append(_kopf); odu.naechste_id = _kopf + 1
    odu.entsch[_kopf] = {"a": "name", "n": "Bello"}
    T.tiere_eines_fotos = lambda pfad, namen=None: [
        {"v": e1, "box": np.array([0, 0, 400, 300], np.float32), "seite": 300.0, "sicherheit": 0.8, "lang": 1600.0,
         "name": "", "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (800, 600), "schaerfe": 300.0}]
    odu.foto_aufnehmen(pu, {"namen": []})
    neu2 = odu.fotos["u.jpg"]["ids"][0]
    check("Bestätigter Name eines Kopfes geht auf den ganzen Hund über (statt verworfen)",
          odu.entsch.get(neu2) == {"a": "name", "n": "Bello"}, odu.entsch)
finally:
    T.tiere_eines_fotos = _alt_t
# --- Lernen vergisst umbenannte Namen (Foto mit zwei Namen)
os.environ["APPDATA"] = tempfile.mkdtemp()
_bib = tempfile.mkdtemp(); _pl = os.path.join(_bib, "l.jpg"); Image.new("RGB", (40, 30)).save(_pl)
T.speichere_sammlung({"v": [e1, e2], "name": ["Lunna", "Rex"], "pfad": [_pl, _pl], "stand": {}})
_alt_l = T.lies_tiernamen
T.lies_tiernamen = lambda dateien, **k: {os.path.normcase(os.path.normpath(_pl)): {"pfad": _pl, "namen": ["Luna", "Rex"]}}
try:
    with contextlib.redirect_stdout(io.StringIO()):
        T.lerne_bibliothek(_bib, fortschritt=lambda t: None)
finally:
    T.lies_tiernamen = _alt_l
check("Umbenannter Name („Lunna“ -> „Luna“) wird vergessen, der andere bleibt",
      list(T.lade_sammlung()["name"]) == ["Rex"], list(T.lade_sammlung()["name"]))
# --- Lauf und Fenster speichern dieselben Entscheidungen: nichts geht verloren
_ord = tempfile.mkdtemp()
lauf_od, fenster_od = T.TierDaten(_ord), T.TierDaten(_ord)
fenster_od.entsch[5] = {"a": "name", "n": "Luna"}; fenster_od.speichere_entscheidungen()
lauf_od.entsch[7] = {"a": "kein"}; lauf_od.speichere_entscheidungen()
check("Entscheidung aus dem Fenster überlebt das Speichern des Laufs", T.TierDaten(_ord).entsch ==
      {5: {"a": "name", "n": "Luna"}, 7: {"a": "kein"}}, T.TierDaten(_ord).entsch)
fenster_od.entsch.pop(5); fenster_od.speichere_entscheidungen()
check("… und eine Rücknahme im Fenster auch (der Lauf-Eintrag bleibt)", T.TierDaten(_ord).entsch == {7: {"a": "kein"}},
      T.TierDaten(_ord).entsch)
check("Zwischendateien je Thread verschieden", G.tmp_name("x") != "x.tmp" and G.tmp_name("x").endswith(".tmp"))
# --- „Prüfen (0)“ nicht zeigen; „behalten“ in der Namensgruppe
odb = T.TierDaten(tempfile.mkdtemp())
for i in range(2):
    odb.g[i] = {"rel": f"b{i}.jpg", "v": e1, "box": np.array([0, 0, 90, 90], np.float32), "seite": 400,
                "sicherheit": 0.6, "lang": 1600.0, "name": "Luna", "groesse": (800, 600), "schaerfe": 300.0}
    odb.fotos[f"b{i}.jpg"] = {"mtime": 0, "ids": [i]}
odb.entsch[1] = {"a": "behalten"}
_gb = [(s, ks) for s, t, ks in T.TierVorschlaege(odb, zwei).gruppen()]
check("Keine leere Gruppe „Prüfen“", not any(s == ("pruefen",) for s, ks in _gb), _gb)
check("Mit B behaltener Name steht in seiner Namensgruppe", (("vorhanden", "Luna"), [0, 1]) in _gb, _gb)
# --- Tausenderpunkt im Rückgängig-Text, ein gelernter Name: höchstens „bitte prüfen“ (auch Gesichter)
odr = T.TierDaten(tempfile.mkdtemp())
vr = T.TierVorschlaege(odr, zwei)
vr.ids = list(range(1234)); vr.pos = {i: i for i in vr.ids}; vr.berechne = lambda: None
vr.setze(list(range(1234)), "ignoriert")
check("Rückgängig-Text mit Tausenderpunkt", vr.rueck_text(odr.rueck[-1]) == "1.234× ignoriert", odr.rueck[-1])
check("Alter Rückgängig-Eintrag (fertiger Text) wird weiter gezeigt", vr.rueck_text({"text": "3× später", "alt": {}}) == "3× später")
# --- Löschen nimmt einen liegen gebliebenen „….vor_import“ mit
os.makedirs(T.daten_ordner() + ".vor_import", exist_ok=True)
open(os.path.join(T.daten_ordner() + ".vor_import", "x.json"), "w").close()
T.loesche_lernsammlung()
check("„Tier-Daten löschen“ entfernt auch „Tiere.vor_import“", not os.path.exists(T.daten_ordner() + ".vor_import"))
# --- Schreiben: Korrektur nimmt anderen Trägern den Namen nicht; fehlende TagsList mit Schlagwörtern angelegt
if os.path.isfile(et) or shutil.which(et):
    with contextlib.redirect_stdout(io.StringIO()):
        bz2 = tempfile.mkdtemp()
        for n in ("zw.jpg", "pm.jpg", "nt.jpg"):
            Image.new("RGB", (120, 90), (90, 120, 160)).save(os.path.join(bz2, n))
        subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Haustiere/Luna", "-XMP:Subject=Luna",
                        os.path.join(bz2, "zw.jpg")], check=True)
        subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Personen/Max", "-XMP:TagsList=Haustiere/Max",
                        "-XMP:Subject=Max", os.path.join(bz2, "pm.jpg")], check=True)
        subprocess.run([et, "-q", "-overwrite_original", "-XMP:Subject=Wiese", "-XMP:Subject=Hund",
                        os.path.join(bz2, "nt.jpg")], check=True)
        ft.SICHERUNG_ORDNER = tempfile.mkdtemp(); ft.BILD_ORDNER = bz2
        od9 = T.TierDaten(bz2)
        for i, (rel, vorh, neu) in enumerate((("zw.jpg", "Luna", "Rex"), ("zw.jpg", "Luna", None),
                                              ("pm.jpg", "Max", "Bello"), ("nt.jpg", "", "Luna"))):
            od9.g[i] = {"rel": rel, "v": e1, "box": np.array([5 + 50 * i, 5, 40, 40], np.float32), "seite": 300,
                        "sicherheit": 0.7, "lang": 1600.0, "name": vorh, "groesse": (120, 90)}
            od9.fotos.setdefault(rel, {"mtime": 0, "ids": []})["ids"].append(i)
            if neu:
                od9.entsch[i] = {"a": "name", "n": neu}
        T.schreibe_namen(od9, T.TierVorschlaege(od9, zwei), fortschritt=lambda t: None)

    def lies9(n):
        m = json.loads(subprocess.run([et, "-j", "-api", "StructFormat=JSONQ", "-TagsList", "-Subject",
                                       "-HierarchicalSubject", os.path.join(bz2, n)], capture_output=True).stdout)[0]
        return {k: (v if isinstance(v, list) else [v]) for k, v in m.items() if k != "SourceFile"}
    m9 = lies9("zw.jpg")
    check("Zwei Tiere „Luna“, eins zu „Rex“ korrigiert: „Luna“ bleibt für das andere",
          "Haustiere/Luna" in m9.get("TagsList", []) and "Haustiere/Rex" in m9.get("TagsList", [])
          and "Luna" in m9.get("Subject", []), m9)
    m9 = lies9("pm.jpg")
    check("Hund „Max“ zu „Bello“: die Person „Max“ behält ihr Schlagwort",
          "Max" in m9.get("Subject", []) and "Personen/Max" in m9.get("TagsList", [])
          and "Haustiere/Max" not in m9.get("TagsList", []), m9)
    m9 = lies9("nt.jpg")
    check("Foto ohne TagsList: angelegt mit den Schlagwörtern + Tiername",
          {"Wiese", "Hund", "Haustiere/Luna"} <= set(m9.get("TagsList", [])), m9)
else:
    print("  (ExifTool nicht gefunden - Schreib-Teil übersprungen)")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v38_externe_pruefung.py
# ====================================================================================================
DATEIEN['test_v38_externe_pruefung.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 200: Befunde externer Prüfungen (29.11.2026) - Zeilenumbrüche an ExifTool, KI-Mindestzahl nach der
# Nachbearbeitung, ungültige ExifTool-Ausgabe, Schutzliste bei alten festen Tags, Datum „00“, Umbenennen in Ketten,
# KI-Protokoll im Oberordner, Journal ohne Protokoll, verwaiste Ausschnitte, gespiegelte EXIF-Ausrichtungen,
# Denkblöcke, Einstellungen sicher speichern, ZIP-Größengrenze, Tag-Editor öffnen, „Prüfen“ ohne globale Adresse.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, io, csv, shutil, tempfile, subprocess, importlib.util, contextlib, zipfile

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
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
ft.KI_MIN_TAGS = 0
ft.GLEICHES_MODELL_UEBERSPRINGEN = False
import ft_exiftool as FX
import ft_tags as FT
import ft_ki as FK
import ft_tageditor as TE
import dateinamen_bereinigen as db
import foto_backups as fb

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print(f"  OK   {name}")
    else: fail += 1; print(f"  FAIL {name} {info}")
stumm = lambda: contextlib.redirect_stdout(io.StringIO())

et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
et_da = os.path.isfile(et) or bool(shutil.which(et))

print("1) Zeilenumbrüche an ExifTool werden zu Leerzeichen")
_gesehen = {}
_alt_popen = FX.subprocess.Popen
class _Attrappe:
    def __init__(self, befehl, **k):
        _gesehen["args"] = open(befehl[-1], encoding="utf-8").read().split("\n"); self.returncode = 0
    def communicate(self, timeout=None): return "", ""
    def poll(self): return 0
FX.subprocess.Popen = _Attrappe
try:
    FX.run_exiftool(["-XMP:Description=Zeile eins\r\nZeile zwei\nDrei", "C:\\x.jpg"])
finally:
    FX.subprocess.Popen = _alt_popen
check("Argumentdatei: eine Zeile je Argument, Umbruch -> Leerzeichen",
      _gesehen.get("args") == ["-XMP:Description=Zeile eins Zeile zwei Drei", "C:\\x.jpg"], _gesehen.get("args"))
a = TE.editor_aenderung_neu() if hasattr(TE, "editor_aenderung_neu") else {"beschreibung": None}
TE.editor_beschreibung_setzen({"beschreibung": "Alt"}, a, "Neu\nzweite Zeile")
check("Tag-Editor: Beschreibung mit Umbruch wird einzeilig vorgemerkt", a["beschreibung"] == "Neu zweite Zeile", a)
TE.editor_beschreibung_setzen({"beschreibung": "Schon\nzweizeilig"}, a, "Schon\nzweizeilig")
check("… eine unveränderte mehrzeilige Beschreibung gilt nicht als Änderung", a["beschreibung"] is None, a)
if et_da:
    ft.EXIFTOOL = et
    from PIL import Image
    p = os.path.join(tempfile.mkdtemp(), "b.jpg"); Image.new("RGB", (40, 30)).save(p)
    r = FX.run_exiftool(["-overwrite_original", "-XMP:Description=A\nB", p])
    m = json.loads(subprocess.run([et, "-j", "-XMP:Description", p], capture_output=True).stdout)[0]
    check("Echtes ExifTool: zweizeilige Beschreibung wird als „A B“ geschrieben", m.get("Description") == "A B", (m, r.stderr))

print("2) Ungültige ExifTool-Ausgabe beim Einlesen: sauberer Abbruch")
_alt_run = FX.run_exiftool
FX.run_exiftool = lambda args, **k: subprocess.CompletedProcess(args, 0, '[{"SourceFile": "x.jpg", "Subj', "")
try:
    try:
        FX.lese_alle_metadaten(tempfile.mkdtemp()); erg = "kein Fehler"
    except RuntimeError as e:
        erg = str(e)
finally:
    FX.run_exiftool = _alt_run
check("Abgeschnittenes JSON -> RuntimeError mit verständlicher Meldung", "unvollständige Daten" in erg, erg)

print("3) KI-Mindestzahl gilt auch nach der Rechtschreibprüfung")
MARKER = ["ExifTool (Fotiqueta)"]
def lauf(ki_tags, pruef):
    tmp = tempfile.mkdtemp()
    ft.BILD_ORDNER = tmp; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.BEREITS_GETAGGTE_UEBERSPRINGEN = False
    ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False; ft.SICHERUNG_ERSTELLEN = False; ft.KI_TAGS_ERSETZEN = True
    meta = {"Subject": ["Urlaub", "Hund"], "Keywords": ["Urlaub", "Hund"], "HistorySoftwareAgent": list(MARKER)}
    aufrufe = []
    ft.analysiere_bild = lambda *a, **k: ("Beschreibung", list(ki_tags))
    ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **_: aufrufe.append(plan)
    _alt_p = ft.ft_rechtschreibung.pruefe_tags
    ft.ft_rechtschreibung.pruefe_tags = pruef
    try:
        prot = {"img.jpg": {"subject": ["Hund"], "tagslist": []}}
        kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": prot, "protokoll_pfad": os.path.join(tmp, "p.json"),
              "alt_csv": {}}
        with stumm():
            z = ft.verarbeite_bild(os.path.join(tmp, "img.jpg"), meta, "m", "p", kx, 1, 1)
    finally:
        ft.ft_rechtschreibung.pruefe_tags = _alt_p
    return z, aufrufe
z, auf = lauf(["Xyzq", "Qwrt"], lambda tags, b, bek: ([], "Unbekannte weggelassen: Xyzq, Qwrt"))
check("Alle KI-Tags als unbekannt weggelassen: Foto bleibt unverändert (alter KI-Tag bleibt)",
      z["Status"].startswith("Übersprungen (zu wenige KI-Tags") and auf == [], (z["Status"], auf))
ft.KI_MIN_TAGS = 2
z, auf = lauf(["Katze", "Xyzq"], lambda tags, b, bek: (["Katze"], "Unbekannte weggelassen: Xyzq"))
check("Mindestzahl 2, nach der Prüfung nur 1: übersprungen", z["Status"].startswith("Übersprungen") and auf == [],
      (z["Status"], auf))
z, auf = lauf(["Katze", "Wiese"], lambda tags, b, bek: (list(tags), ""))
check("Genug KI-Tags: wird geschrieben", z["Status"] == "Aktualisiert" and len(auf) == 1, z["Status"])
ft.KI_MIN_TAGS = 0

print("4) Schutzliste gilt auch für früher feste Ordner-Tags")
bib = tempfile.mkdtemp(); ft.BIBLIOTHEK_ORDNER = bib
open(os.path.join(bib, "Geschuetzte_Tags.txt"), "w", encoding="utf-8").write("Wallerfang\n")
ft.SCHUTZLISTE_AKTIV = True
try:
    ft.lade_bibliotheken(bib)
except Exception:
    pass
meta = {"Subject": ["Wallerfang", "Wiese"], "Keywords": ["Wallerfang", "Wiese"]}
kontext = {"protokoll": {"x.jpg": {"subject": [], "tagslist": [], "feste": ["Wallerfang", "Wiese"]}},
           "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
plan = ft.plane_tags(meta, ["Hund"], kontext, "x.jpg", feste=[])
check("Früher fester, jetzt geschützter Tag bleibt; ungeschützter fällt weg",
      "Wallerfang" in plan["subject"] and "Wiese" not in plan["subject"], plan["subject"])

print("5) Datum mit Monat/Tag „00“ gilt als ohne Aufnahmedatum")
_alt_run = FX.run_exiftool
FX.run_exiftool = lambda args, **k: subprocess.CompletedProcess(args, 0, json.dumps([
    {"SourceFile": "C:/a.jpg", "DateTimeOriginal": "2020:00:00 00:00:00"},
    {"SourceFile": "C:/b.jpg", "DateTimeOriginal": "2020:13:05 10:00:00", "CreateDate": "2020:05:03 10:00:00"},
    {"SourceFile": "C:/c.jpg", "DateTimeOriginal": "2021:07:31 08:09:10"}]), "")
_alt_leser = db.DATUM_LESER; db.DATUM_LESER = None
try:
    d = db.lies_aufnahmedaten(["C:/a.jpg", "C:/b.jpg", "C:/c.jpg"])
finally:
    FX.run_exiftool = _alt_run; db.DATUM_LESER = _alt_leser
w = {os.path.basename(k): v["datum"] for k, v in d.items()}
check("„2020:00:00“ -> kein Datum", w.get("a.jpg") is None, w)
check("Monat 13 ungültig, CreateDate gültig -> CreateDate", w.get("b.jpg") == "2020:05:03 10:00:00", w)
check("Gültiges Datum bleibt", w.get("c.jpg") == "2021:07:31 08:09:10", w)

print("6) Umbenennen in einer Kette (Ziel ist der alte Name einer anderen Datei)")
db.PROTOKOLL_WURZEL = tempfile.mkdtemp()
wz = tempfile.mkdtemp()
for n, inhalt in (("IMG_0001.jpg", b"eins"), ("IMG_0001 (1).jpg", b"zwei")):
    open(os.path.join(wz, n), "wb").write(inhalt)
db.schreibe(db.plan_datei(wz), [
    {"Ordner": wz, "Alt": "IMG_0001 (1).jpg", "Neu": "IMG_0001.jpg", "Grund": "(n) entfernt", "Duplikat": ""},
    {"Ordner": wz, "Alt": "IMG_0001.jpg", "Neu": "IMG_20230319_075421.jpg", "Grund": "nach Aufnahmedatum",
     "Duplikat": ""}], ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
with stumm():
    db.los(wz)
check("Beide umbenannt, Inhalte richtig",
      open(os.path.join(wz, "IMG_20230319_075421.jpg"), "rb").read() == b"eins"
      and open(os.path.join(wz, "IMG_0001.jpg"), "rb").read() == b"zwei", sorted(os.listdir(wz)))
wk = tempfile.mkdtemp()                                   # Kreis A -> B, B -> A: ehrlich als Fehler
for n in ("A.jpg", "B.jpg"):
    open(os.path.join(wk, n), "wb").write(n.encode())
db.schreibe(db.plan_datei(wk), [{"Ordner": wk, "Alt": "A.jpg", "Neu": "B.jpg", "Grund": "", "Duplikat": ""},
                                {"Ordner": wk, "Alt": "B.jpg", "Neu": "A.jpg", "Grund": "", "Duplikat": ""}],
          ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    db.los(wk)
check("Kreis: nichts umbenannt, zwei Fehler gemeldet", open(os.path.join(wk, "A.jpg"), "rb").read() == b"A.jpg"
      and "Fehler: 2" in puffer.getvalue(), puffer.getvalue()[-300:])

print("7) KI-Protokoll im OBERordner wird beim Bereinigen eines Unterordners gefunden")
oben = tempfile.mkdtemp(); unten = os.path.join(oben, "2026"); os.makedirs(unten)
open(os.path.join(oben, db.PROTOKOLL), "w", encoding="utf-8").write(
    json.dumps({os.path.normcase(os.path.join("2026", "IMG_0002.jpg")): {"subject": ["Hund"], "tagslist": []}}))
check("finde_protokolle sucht über den gewählten Ordner hinaus",
      os.path.join(oben, db.PROTOKOLL) in db.finde_protokolle(unten, unten))
with stumm():
    db.stelle_protokolle_um([{"Ordner": unten, "Alt": "IMG_0002.jpg", "Neu": "IMG_20260101_120000.jpg"}], unten,
                            tempfile.mkdtemp())
daten = json.load(open(os.path.join(oben, db.PROTOKOLL), encoding="utf-8"))
check("… und stellt den Eintrag auf den neuen Namen um",
      os.path.normcase(os.path.join("2026", "IMG_20260101_120000.jpg")) in daten, list(daten))
ganz_oben = tempfile.mkdtemp(); mitte = os.path.join(ganz_oben, "Fotos"); tief = os.path.join(mitte, "2026")
os.makedirs(tief)
open(os.path.join(ganz_oben, db.PROTOKOLL), "w", encoding="utf-8").write("{kaputt")
open(os.path.join(mitte, db.PROTOKOLL), "w", encoding="utf-8").write(
    json.dumps({os.path.normcase(os.path.join("2026", "x.jpg")): {"subject": ["Hund"]}}))
with stumm():
    db.stelle_protokolle_um([{"Ordner": tief, "Alt": "x.jpg", "Neu": "y.jpg"}], tief, tempfile.mkdtemp())
check("Ein unlesbares Protokoll weiter oben blockiert das Umstellen der übrigen nicht",
      os.path.normcase(os.path.join("2026", "y.jpg")) in json.load(open(os.path.join(mitte, db.PROTOKOLL),
                                                                     encoding="utf-8")))

print("8) Einmal-Sicherung: auch ein allein stehendes Journal wird bereinigt")
oj = tempfile.mkdtemp(); fj = os.path.join(oj, "f.jpg"); open(fj, "wb").write(b"x")
pj = os.path.join(oj, fb.KI_PROTOKOLL)
open(pj + ".journal", "w", encoding="utf-8").write(json.dumps({"k": "f.jpg", "e": {"subject": ["Hund"]}}) + "\n")
aend = fb._alte_protokoll_aenderungen(fj)
check("Journal ohne Protokoll wird erkannt", any(p == pj for p, _, _ in aend), aend)
with stumm():
    n, fehler = fb._setze_ki_protokoll(aend)
check("… Eintrag entfernt, Journal weg", n == 1 and not fehler and not os.path.exists(pj + ".journal")
      and json.load(open(pj, encoding="utf-8")) == {}, (n, fehler))

print("9) Gesichter: verwaiste Ausschnitte, gespiegelte Ausrichtungen, Namen-Einlesen")
try:
    import numpy as np
    from PIL import Image, ImageOps
    import ft_gesichter as G
    gesichter_da = True
except ImportError:
    gesichter_da = False
    print("  (numpy/Pillow fehlen - Teil übersprungen)")
if gesichter_da:
    o9 = tempfile.mkdtemp(); f9 = os.path.join(o9, "weg.jpg"); open(f9, "wb").write(b"x")
    od = G.OrdnerDaten(o9)
    od.g[0] = {"rel": "weg.jpg", "v": np.zeros(128, np.float32), "box": np.array([0, 0, 1, 1], np.float32),
               "breite": 50, "schaerfe": 100, "lang": 1600, "name": "", "groesse": (10, 10)}
    od.fotos["weg.jpg"] = {"mtime": 0, "ids": [0]}
    Image.new("RGB", (10, 10)).save(od.ausschnitt_pfad(0))
    os.remove(f9)
    with stumm():
        od.suche()
    check("Gelöschtes Foto: Ausschnitt-Datei wird mit entfernt", not os.path.exists(od.ausschnitt_pfad(0)))
    # Ausrichtungen 1-8: Rahmen im ungedrehten Bild -> nach exif_transpose an der richtigen Stelle?
    W0, H0 = 200, 100
    area = {"X": 0.25, "Y": 0.3, "W": 0.1, "H": 0.2}                # Mitte, Breite/Höhe im UNgedrehten Bild
    alle_ok, fehler_o = True, []
    for o in range(1, 9):
        roh = Image.new("RGB", (W0, H0), (0, 0, 0))
        x0, y0 = int((area["X"] - area["W"] / 2) * W0), int((area["Y"] - area["H"] / 2) * H0)
        roh.paste((255, 0, 0), (x0, y0, x0 + int(area["W"] * W0), y0 + int(area["H"] * H0)))
        exif = roh.getexif(); exif[0x0112] = o
        pfo = os.path.join(o9, f"o{o}.jpg"); roh.save(pfo, exif=exif, quality=95)
        with Image.open(pfo) as b:
            gezeigt = ImageOps.exif_transpose(b).convert("RGB")
        W, H = gezeigt.size
        rot = np.argwhere(np.asarray(gezeigt)[:, :, 0] > 128)
        ist = (rot[:, 1].min(), rot[:, 0].min())                     # x, y links oben
        soll = G.mwg_zu_box(area, W, H, o)
        zurueck = G.box_zu_mwg(soll, W, H, o)
        if abs(ist[0] - soll[0]) > 3 or abs(ist[1] - soll[1]) > 3 or \
                any(abs(zurueck[k] - area[k]) > 1e-4 for k in area):
            alle_ok = False; fehler_o.append((o, ist, tuple(round(float(v)) for v in soll[:2]), zurueck))
    check("Alle 8 EXIF-Ausrichtungen (auch gespiegelt 2/4/5/7): Rahmen an der richtigen Stelle, Umkehrung stimmt",
          alle_ok, fehler_o)
    _alt_run = FX.run_exiftool
    FX.run_exiftool = lambda args, **k: subprocess.CompletedProcess(args, 0, '[{"SourceFile": "x.jpg", "Reg', "")
    try:
        try:
            G.lies_rahmen(None, ["x.jpg"]); erg = "kein Fehler"
        except RuntimeError as e:
            erg = str(e)
    finally:
        FX.run_exiftool = _alt_run
    check("Namen einlesen: abgeschnittene Ausgabe -> verständlicher Fehler", "unvollständige Daten" in erg, erg)

print("10) Denkmodelle: zweiter, abgeschnittener Denkblock")
try:
    FK.entferne_denktext("<think>a</think> {\"x\": 1} <think>noch mehr"); erg = "kein Fehler"
except ValueError as e:
    erg = str(e)
check("Zweites offenes <think> -> Hinweis auf MAX_ANTWORT_TOKENS", "MAX_ANTWORT_TOKENS" in erg, erg)
check("Normaler Fall unverändert", FK.entferne_denktext("<think>a</think>{\"tags\": []}") == "{\"tags\": []}")

print("11) Oberfläche: Einstellungen sicher speichern, ZIP-Grenze, Tag-Editor öffnen, Prüfen")
import gui_einstellungen as GE
import gui_system as GS
pf = os.path.join(tempfile.mkdtemp(), "gui.json")
GE.speichere_einstellungen({"BILD_ORDNER": "C:\\x"}, pf)
check("Einstellungen gespeichert, keine Zwischendatei liegt herum",
      json.load(open(pf, encoding="utf-8"))["BILD_ORDNER"] == "C:\\x"
      and not [d for d in os.listdir(os.path.dirname(pf)) if d.endswith(".tmp")])
check("Größengrenze für den Import gesetzt (4 GB)", GE.UMZUG_MAX_BYTES == 4 * 2 ** 30)
zp = os.path.join(tempfile.mkdtemp(), "gross.zip")
epf = os.path.join(tempfile.mkdtemp(), "gui_einstellungen.json")
with zipfile.ZipFile(zp, "w") as z:
    z.writestr(GE.UMZUG_KENNUNG, json.dumps({"fotiqueta": "x", "erstellt": "y"}))
    z.writestr(GE.UMZUG_EINSTELLUNGEN, json.dumps({}))
    z.writestr("Bibliotheken/a.txt", "x" * 2000)
_alt_max = GE.UMZUG_MAX_BYTES; GE.UMZUG_MAX_BYTES = 1000
try:
    try:
        GE.importiere_alles(zp, epf); erg = "kein Fehler"
    except ValueError as e:
        erg = str(e)
finally:
    GE.UMZUG_MAX_BYTES = _alt_max
check("Zu große ZIP: abgelehnt, „nichts geändert“", "zu groß" in erg and "nichts geändert" in erg, erg)
_alt_ml, _gesehen_url = ft.modell_liste, {}
ft.modell_liste = lambda **k: _gesehen_url.update(k) or ["m1"]
vorher = ft.LM_STUDIO_URL
try:
    erg = GS.lade_modelle("http://127.0.0.1:9999/v1")
finally:
    ft.modell_liste = _alt_ml
check("„Prüfen“: Adresse wird übergeben, nicht global umgestellt",
      erg == ["m1"] and _gesehen_url.get("url") == "http://127.0.0.1:9999/v1" and ft.LM_STUDIO_URL == vorher,
      (_gesehen_url, ft.LM_STUDIO_URL))
quelle = open(os.path.join(paket, "gui_haupt.py"), encoding="utf-8").read()
start = quelle.index("def tageditor_oeffnen")
check("Tag-Editor öffnen prüft nur, was er braucht (TAGEDITOR_PRUEFT)",
      "pruefe=gui_einstellungen.TAGEDITOR_PRUEFT" in quelle[start:start + 1500])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v39_nacharbeiten.py
# ====================================================================================================
DATEIEN['test_v39_nacharbeiten.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 205: Fenster „Nacharbeiten“ - Sprachdateien sprachen\Texte_<kürzel>.json (ft_sprache), Erkennung der
# Konfliktkopien (auch Nextcloud/Dropbox/Syncthing), Spalte „Art“ in den Listen, Vergleich Kopie <-> Original,
# Aktionen mit Rückgängig-Protokoll, Abhaken, Fenster und Knopf auf der Seite „Ordner bereinigen“.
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
try:
    from PIL import Image, ImageDraw
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_sprache as SP
import ft_nacharbeiten as N
import dateinamen_bereinigen as db
import ft_exiftool as FX

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

db.PROTOKOLL_WURZEL = tempfile.mkdtemp()
NS = types.SimpleNamespace

print("1) Sprachdateien (ft_sprache)")
check("Drei Sprachen vorhanden", SP.verfuegbar() == ["de", "en", "es"], SP.verfuegbar())
# Vollständigkeit, Schlüssel und Platzhalter aller Sprachdateien prüft seit Schritt 210 test_v41_sprachen.py
for kuerzel in ("en", "es"):
    check(f"{kuerzel}: Erkennungsmuster identisch mit de",
          [k["muster"] for k in SP.laden(kuerzel, "konfliktkopien")]
          == [k["muster"] for k in SP.laden("de", "konfliktkopien")])
check("Text mit Platzhaltern", SP.text("nacharbeiten", "warum", "serie", anzahl=2, wann="X").startswith("2 Fotos"))
check("Fehlender Text: Ersatz bzw. letzter Schlüssel", SP.text("gibt", "es", "nicht", ersatz="E") == "E"
      and SP.text("gibt", "nicht") == "nicht")
check("Falscher Platzhalter bricht nicht ab", SP.fuellen("a {x} b", y=1) == "a {x} b")
SP.SPRACHE = "es"
check("Spanisch gewählt: spanischer Text", SP.text("nacharbeiten", "warum", "live").startswith("A esta foto"))
SP.SPRACHE = "xx"
check("Unbekannte Sprache: Rückfall Deutsch", SP.text("nacharbeiten", "warum", "live").startswith("Zu diesem Foto"))
SP.SPRACHE = "de"

print("2) Konfliktkopien erkennen (Muster der Sprachdatei)")
for name, art, orig, datum in (
        ("IMG_1 (# Name clash 2026-01-13 uu6nikC #).jpg", "Namenskonflikt", "IMG_1.jpg", "13.01.2026"),
        ("IMG_1 (# Edit conflict 2026-11-17 0om42gC #).jpg", "Bearbeitungskonflikt", "IMG_1.jpg", "17.11.2026"),
        ("Foto (conflicted copy 2026-01-13 120000).jpg", "Nextcloud", "Foto.jpg", "13.01.2026"),
        ("Foto (Annas conflicted copy 2026-01-13).jpg", "Dropbox", "Foto.jpg", "13.01.2026"),
        ("Foto (Konfliktkopie von PC-Anna 2026-01-13).jpg", "Dropbox", "Foto.jpg", "13.01.2026"),
        ("Foto.sync-conflict-20260113-120000-ABCDEFG.jpg", "Syncthing", "Foto.jpg", "13.01.2026"),
        ("Foto (# irgendwas #).jpg", "Konfliktkopie", "Foto.jpg", "")):
    w = N.konflikt_warum(name)
    ist = (w[1] if w and w[0] == "Sync-Programm" else w[0]) if w else None
    check(f"{name} -> {art}, Original {orig}, Datum {datum or '-'}",
          ist == art and N.ohne_zusatz(name) == orig and w[4] == datum, (w, N.ohne_zusatz(name)))
for name in ("Foto (Kopie).jpg", "Urlaub-Anna.jpg", "Foto (1).jpg", "Konfliktkopie.jpg"):
    check(f"{name} ist KEINE Konfliktkopie", N.konflikt_warum(name) is None and not db.SYNC_KONFLIKT.search(
        os.path.splitext(name)[0]))
check("Erklärtext nennt Datum und Zusatz", "am 13.01.2026" in N.konflikt_warum(
    "IMG_1 (# Name clash 2026-01-13 abc #).jpg")[3] and "(# Name clash 2026-01-13 abc #)" in N.konflikt_warum(
    "IMG_1 (# Name clash 2026-01-13 abc #).jpg")[3])

print("3) „Ordner bereinigen“: alle Konfliktkopien gelistet, Spalte „Art“")
def bild(pfad, farbe=(200, 50, 50), groesse=(64, 48), text=None):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    img = Image.new("RGB", groesse, farbe)
    if text:
        ImageDraw.Draw(img).text((2, 2), text, fill=(255, 255, 255))
    img.save(pfad, "JPEG", quality=90)
w = tempfile.mkdtemp()
bild(os.path.join(w, "Foto.jpg"))
shutil.copy2(os.path.join(w, "Foto.jpg"), os.path.join(w, "Foto (conflicted copy 2026-01-13 120000).jpg"))
bild(os.path.join(w, "Foto.sync-conflict-20260113-120000-ABCDEFG.jpg"), text="x")
bild(os.path.join(w, "Weg (Annas conflicted copy 2026-01-13).jpg"))
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w)
k = {z["Datei"]: z for z in db.lies(db.konflikt_datei(w))}
check("Drei Konfliktkopien gelistet, nicht im Plan",
      len(k) == 3 and not any("conflict" in z["Alt"] for z in db.lies(db.plan_datei(w))), list(k))
check("Art identisch / abweichend / original_fehlt",
      k["Foto (conflicted copy 2026-01-13 120000).jpg"]["Art"] == "identisch"
      and k["Foto.sync-conflict-20260113-120000-ABCDEFG.jpg"]["Art"] == "abweichend"
      and k["Weg (Annas conflicted copy 2026-01-13).jpg"]["Art"] == "original_fehlt", k)
DATEN = {}
db.DATUM_LESER = lambda pfade: {os.path.normcase(os.path.abspath(p)): {
    "datum": DATEN.get(os.path.basename(p).lower()), "serie": False, "live": False} for p in pfade}
w2 = tempfile.mkdtemp()
for n in ("IMG_0001.jpg", "IMG_0002.jpg", "IMG_0003.jpg"):
    bild(os.path.join(w2, n), text=n)
DATEN.update({"img_0001.jpg": "2015:05:13 18:20:16", "img_0002.jpg": "2015:05:13 18:20:16"})
db.NACH_DATUM_UMBENENNEN = True
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w2)
db.NACH_DATUM_UMBENENNEN = False
u = {z["Datei"]: z for z in db.lies(db.uebrig_datei(w2))}
check("Nicht_umbenannt.csv mit Spalte „Art“ (serie, ohne_datum)",
      u["IMG_0001.jpg"]["Art"] == "serie" and u["IMG_0003.jpg"]["Art"] == "ohne_datum", u)

print("4) Einträge laden, Stand, Abhaken")
META = {}
_alt_run = FX.run_exiftool
def falsches_exiftool(args, **k):
    pfade = [a for a in args if os.path.isabs(a)]
    if "-G1" in args:
        return NS(stdout=json.dumps([dict(META.get(os.path.basename(p), {}), SourceFile=p) for p in pfade]),
                  returncode=0, stderr="")
    return NS(stdout=json.dumps([{"SourceFile": p, "DateTimeOriginal": DATEN.get(os.path.basename(p).lower(), ""),
                                  "SubSecTimeOriginal": {"img_0001.jpg": "50", "img_0002.jpg": "10"}.get(
                                      os.path.basename(p).lower(), "")} for p in pfade]), returncode=0, stderr="")
FX.run_exiftool = falsches_exiftool
e = N.lade_eintraege(w2)
check("Serie + ohne Datum geladen", sorted((x["gruppe"], x["datei"]) for x in e) ==
      [("ohne_datum", "IMG_0003.jpg"), ("serie", "IMG_0001.jpg"), ("serie", "IMG_0002.jpg")], e)
s = {x["datei"]: x for x in e}
check("Serie: Partner und Vorschlag nach Sekundenbruchteil (0002 vor 0001)",
      s["IMG_0002.jpg"]["vorschlag"] == "IMG_20150513_182016.jpg"
      and s["IMG_0001.jpg"]["vorschlag"] == "IMG_20150513_182016_1.jpg"
      and [p["datei"] for p in s["IMG_0001.jpg"]["partner"]] == ["IMG_0002.jpg"], s)
st = N.stand(w2)
check("Stand: 3 offen", st == {"offen": 3, "abgehakt": 0, "gruppen": {"serie": 2, "ohne_datum": 1}}, st)
N.speichere_geprueft(w2, {N.schluessel(os.path.join(w2, "IMG_0003.jpg"))})
check("Abgehakt zählt nicht mehr als offen, bleibt gespeichert",
      N.stand(w2)["offen"] == 2 and N.stand(w2)["abgehakt"] == 1 and len(N.lade_geprueft(w2)) == 1)
check("Ohne Listen: None", N.stand(tempfile.mkdtemp()) is None)
alte = tempfile.mkdtemp()
bild(os.path.join(alte, "a.jpg"))
db.schreibe(os.path.join(db.ablage(alte), "Nicht_umbenannt.csv"),
            [{"Ordner": alte, "Datei": "a.jpg", "Grund": "Live-Foto (Video gleichen Namens daneben)"}],
            ["Ordner", "Datei", "Grund"])
check("Alte Liste ohne „Art“ wird verstanden", N.lade_eintraege(alte)[0]["gruppe"] == "live")

print("5) Vergleich Kopie <-> Original")
v = tempfile.mkdtemp()
bild(os.path.join(v, "o.jpg"))
shutil.copy2(os.path.join(v, "o.jpg"), os.path.join(v, "gleich.jpg"))
with open(os.path.join(v, "o.jpg"), "rb") as f:
    roh = f.read()
with open(os.path.join(v, "meta.jpg"), "wb") as f:               # gleiche Bildpunkte, anderer Kommentar-Block
    f.write(roh[:2] + b"\xff\xfe\x00\x06test" + roh[2:])
bild(os.path.join(v, "anders.jpg"), farbe=(10, 200, 10))
bild(os.path.join(v, "klein.jpg"), groesse=(32, 24))
r = N.vergleiche(os.path.join(v, "gleich.jpg"), os.path.join(v, "o.jpg"))
check("Byte für Byte gleich: identisch", r["art"] == "identisch", r["art"])
META.update({"meta.jpg": {"XMP-xmpMM:InstanceID": "a", "XMP-dc:Subject": ["Haus"]},
             "o.jpg": {"XMP-xmpMM:InstanceID": "b", "XMP-dc:Subject": ["Haus"]}})
r = N.vergleiche(os.path.join(v, "meta.jpg"), os.path.join(v, "o.jpg"))
check("Nur interne Kennung anders: technisch", r["art"] == "technisch" and r["technisch"] == ["InstanceID"], r)
META["meta.jpg"] = {"XMP-xmpMM:InstanceID": "a", "XMP-dc:Subject": ["Haus", "Bucht"],
                    "XMP-dc:Description": "Festung"}
r = N.vergleiche(os.path.join(v, "meta.jpg"), os.path.join(v, "o.jpg"))
pr = {n: g for n, g, _ in r["pruefung"]}
check("Tags/Beschreibung anders: metadaten, Prüfliste, Tags nur in der Kopie",
      r["art"] == "metadaten" and pr["bild"] is True and pr["tags"] is False and pr["beschreibung"] is False
      and pr["personen"] is None and r["nur_a"] == ["Bucht"] and r["werte"]["beschreibung"] == (["Festung"], []), r)
check("Andere Bildpunkte: bild", N.vergleiche(os.path.join(v, "anders.jpg"), os.path.join(v, "o.jpg"))["art"] == "bild")
check("Andere Größe: groesse", N.vergleiche(os.path.join(v, "klein.jpg"), os.path.join(v, "o.jpg"))["art"] == "groesse")

print("6) Aktionen: Umbenennen mit Rückgängig, Kopie behalten, beide behalten, Serie, Namen prüfen")
a = tempfile.mkdtemp()
bild(os.path.join(a, "IMG_1.jpg"), text="o")
bild(os.path.join(a, "IMG_1 (# Name clash 2026-01-13 x #).jpg"), text="k")
bild(os.path.join(a, "IMG_2.jpg"))
with open(os.path.join(a, db.PROTOKOLL), "w", encoding="utf-8") as _f:        # Schlüssel wie im Programm (normcase)
    json.dump({os.path.normcase("IMG_2.jpg"): {"subject": ["X"]}}, _f)
erledigt, fehler = N.umbenennen(a, [(a, "IMG_2.jpg", "Garten.jpg")])
check("Umbenannt, Rückgängig-Protokoll geschrieben, KI-Protokoll umgestellt",
      erledigt and not fehler and os.path.isfile(os.path.join(a, "Garten.jpg")) and db.letztes_log(a)
      and os.path.normcase("Garten.jpg") in json.load(open(os.path.join(a, db.PROTOKOLL), encoding="utf-8")),
      (erledigt, fehler))
check("Nie überschreiben: Ziel vorhanden -> Fehler",
      N.umbenennen(a, [(a, "Garten.jpg", "IMG_1.jpg")])[1] and os.path.isfile(os.path.join(a, "Garten.jpg")))
with contextlib.redirect_stdout(io.StringIO()):
    db.zurueck(a)
check("„Letzte Umbenennung rückgängig“ holt den alten Namen zurück", os.path.isfile(os.path.join(a, "IMG_2.jpg"))
      and os.path.normcase("IMG_2.jpg") in json.load(open(os.path.join(a, db.PROTOKOLL), encoding="utf-8")))
korb = tempfile.mkdtemp()
weg = lambda p: shutil.move(p, os.path.join(korb, os.path.basename(p)))
eintrag = {"gruppe": "konflikt", "ordner": a, "datei": "IMG_1 (# Name clash 2026-01-13 x #).jpg",
           "pfad": os.path.join(a, "IMG_1 (# Name clash 2026-01-13 x #).jpg"), "original": os.path.join(a, "IMG_1.jpg")}
check("Beide behalten: Name des Originals mit „_1“", N.beide_name(eintrag) == "IMG_1_1.jpg", N.beide_name(eintrag))
erledigt, fehler = N.kopie_behalten(a, eintrag, papierkorb_funktion=weg)
check("Kopie behalten: Original im Papierkorb, Kopie trägt seinen Namen",
      not fehler and os.path.isfile(os.path.join(korb, "IMG_1.jpg")) and os.path.isfile(os.path.join(a, "IMG_1.jpg"))
      and not os.path.exists(eintrag["pfad"]), (erledigt, fehler))
def kaputt(p):
    raise OSError("gesperrt")
bild(eintrag["pfad"], text="k2")
erledigt, fehler = N.kopie_behalten(a, eintrag, papierkorb_funktion=kaputt)
check("Papierkorb schlägt fehl: nichts umbenannt", not erledigt and fehler and os.path.isfile(eintrag["pfad"]))
e = N.lade_eintraege(w2)
serie = next(x for x in e if x["datei"] == "IMG_0001.jpg")
erledigt, fehler = N.serie_umbenennen(w2, serie)
check("Serie trotzdem nach Datum umbenannt (beide Fotos)",
      not fehler and sorted(os.listdir(w2)) >= ["IMG_0003.jpg", "IMG_20150513_182016.jpg", "IMG_20150513_182016_1.jpg"]
      and not os.path.exists(os.path.join(w2, "IMG_0001.jpg")), (erledigt, fehler, os.listdir(w2)))
check("Danach fallen sie aus der Liste", [x["datei"] for x in N.lade_eintraege(w2)] == ["IMG_0003.jpg"])
for name, gut in (("Garten", True), ("", False), ("a:b", False), ("Foto.", False), ("x/y", False)):
    check(f"Name „{name}“ {'gültig' if gut else 'ungültig'}", (N.name_pruefen(name) == "") == gut)

print("7) Oberfläche: Knopf, Schild, Fenster, Aktionen")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    FX.run_exiftool = _alt_run
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen"); sys.exit(1 if fail else 0)
os.environ["APPDATA"] = tempfile.mkdtemp()
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
meldungen, ja = [], [True]
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(("INFO", a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1] if len(a) > 1 else ""))
gui.messagebox.askyesno = lambda *a, **k: (meldungen.append(("FRAGE", a[1] if len(a) > 1 else "")), ja[0])[1]
pf = os.path.join(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()
NM = sys.modules["ft_nacharbeiten"]
DBM = sys.modules["dateinamen_bereinigen"]
DBM.PROTOKOLL_WURZEL = db.PROTOKOLL_WURZEL
sys.modules["ft_exiftool"].run_exiftool = falsches_exiftool
check("Knopf „Nacharbeiten …“ in Schritt 2 (blau)", app.nacharbeiten_knopf.cget("text") == "Nacharbeiten …"
      and str(app.nacharbeiten_knopf.cget("style")) == "Primaer.TButton")
g = tempfile.mkdtemp()
bild(os.path.join(g, "IMG_5.jpg"))
shutil.copy2(os.path.join(g, "IMG_5.jpg"), os.path.join(g, "IMG_5 (# Name clash 2026-01-13 q #).jpg"))
bild(os.path.join(g, "ohne.jpg"), text="o")
with contextlib.redirect_stdout(io.StringIO()):
    DBM.erstelle_plan(g)
DBM.schreibe(DBM.uebrig_datei(g), [{"Ordner": g, "Datei": "ohne.jpg", "Grund": "kein Aufnahmedatum",
                                    "Art": "ohne_datum"}], DBM.UEBRIG_FELDER)
app.vars["BILD_ORDNER"].set(g)
app.uebrig_zeigen()
check("Schild zählt Konfliktkopie + übriges Foto", "2 Dateien übrig:  Konfliktkopien 1 · Ohne Datum 1"
      in app.uebrig_schild.cget("text"), app.uebrig_schild.cget("text"))
nf = app.nacharbeiten_oeffnen()
nf.fenster.withdraw(); nf.fenster.update()
check("Fenster zeigt 2 Dateien, Konfliktkopie zuerst gewählt", nf.info.cget("text") == "2 Dateien zum Nacharbeiten"
      and nf.markierte()[0]["gruppe"] == "konflikt", nf.info.cget("text"))
inhalt = nf.details.get("1.0", "end")
check("Befund identisch + Empfehlung + „Warum steht das hier?“", "identisch" in inhalt and "Empfehlung" in inhalt
      and "Warum steht das hier?" in inhalt, inhalt[:300])
check("Schilder: Konfliktkopie orange, Original grün",
      nf.titel[0].cget("text") == "Konfliktkopie" and nf.titel[0].cget("fg") == gui.WARN
      and nf.titel[1].cget("text") == "Original" and nf.titel[1].cget("fg") == gui.GRUEN)
check("Zusatz unter dem linken Bild", nf.zusatz[0].cget("text") == "Zusatz: (# Name clash 2026-01-13 q #)",
      nf.zusatz[0].cget("text"))
knoepfe = [k.cget("text") for k in nf.aktionen.winfo_children()]
check("Aktionen der Konfliktkopie", knoepfe[:3] == ["Kopie löschen", "Kopie statt Original behalten", "Beide behalten"],
      knoepfe)
_erste = nf.baum.selection()
_ordner_id = next(i for i, k in nf.knoten.items() if k[1])
nf.baum.selection_set(_ordner_id); nf.fenster.update(); nf.zeige()
_txt = nf.details.get("1.0", "end")
check("Klick auf einen Ordner: Übersicht statt leerer Fläche, Vorschau ausgeblendet",
      "Eine Datei links anklicken" in _txt and not nf.bild[0].winfo_manager()
      and [k.cget("text") for k in nf.aktionen.winfo_children()] == ["Ordner im Explorer öffnen"], _txt[:200])
_gruppe_id = next(i for i, k in nf.knoten.items() if not k[1])
nf.baum.selection_set(_gruppe_id); nf.fenster.update(); nf.zeige()
check("Klick auf eine Gruppe: Übersicht mit allen Dateien", "Konfliktkopien" in nf.details.get("1.0", "end")
      and "IMG_5.jpg" in nf.details.get("1.0", "end"))
nf.baum.selection_set(_erste); nf.fenster.update(); nf.zeige()
check("Wieder eine Datei: Vorschau sichtbar", bool(nf.bild[0].winfo_manager()))
geloescht = []
DBM.in_papierkorb = lambda p: (geloescht.append(p), os.remove(p))
meldungen.clear()
nf.kopie_loeschen()
check("Kopie löschen: Rückfrage, Papierkorb, Liste neu", any(m[0] == "FRAGE" for m in meldungen)
      and geloescht and not os.path.exists(os.path.join(g, "IMG_5 (# Name clash 2026-01-13 q #).jpg"))
      and nf.info.cget("text") == "1 Datei zum Nacharbeiten", (meldungen, nf.info.cget("text")))
check("Schild auf der Seite aufgefrischt", "1 Datei übrig" in app.uebrig_schild.cget("text"),
      app.uebrig_schild.cget("text"))
nf.abhaken()
check("Abhaken: nichts mehr offen, gespeichert", nf.info.cget("text").startswith("0 Dateien")
      and len(NM.lade_geprueft(g)) == 1 and "Nichts übrig" in app.uebrig_schild.cget("text"), nf.info.cget("text"))
zweites = app.nacharbeiten_oeffnen()
check("Zweites Öffnen holt dasselbe Fenster", zweites is nf)
nf.schliessen()
check("Schließen räumt auf", app.nacharbeiten_fenster is None)
meldungen.clear()
app.vars["BILD_ORDNER"].set(tempfile.mkdtemp())
check("Ordner ohne Listen: Hinweis statt Fenster", app.nacharbeiten_oeffnen() is None
      and any("noch nichts nachzuarbeiten" in m[1] for m in meldungen), meldungen)
FX.run_exiftool = _alt_run
sys.modules["ft_exiftool"].run_exiftool = _alt_run
root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v40_vorgaben.py
# ====================================================================================================
DATEIEN['test_v40_vorgaben.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 206: neue Vorgaben bei Updates - nie geänderte Werte bekommen die neue Vorgabe still (mit Sicherung),
# selbst geänderte bleiben und werden einmal erfragt; persönliche Felder bleiben immer; „_vorgaben“ wird gespeichert.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, glob, tempfile, importlib.util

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
os.environ["APPDATA"] = tempfile.mkdtemp()
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as ex:
    root = None
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
GE = sys.modules["gui_einstellungen"]

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

V = "ORTSNAMEN_VORSILBEN_ENTFERNEN"
NEU = GE.STANDARD[V]
def datei(inhalt):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "gui_einstellungen.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(inhalt, f)
    return p

print("1) Abgleich der Vorgaben")
check("Vorgabe der Vorsilben enthält Gemeinde & Co.", "Gemeinde" in NEU and "Marktgemeinde" in NEU, NEU)
w = dict(GE.STANDARD, **{V: "Parroquia"})
GE.gleiche_vorgaben_ab(w, {V: "Parroquia"})
check("Alte Datei, Wert = frühere Vorgabe „Parroquia“: neue Vorgabe still übernommen",
      w[V] == NEU and GE.VORGABEN_UEBERNOMMEN == [(V, "Parroquia", NEU)] and not GE.NEUE_VORGABEN,
      (w[V], GE.VORGABEN_UEBERNOMMEN))
w = dict(GE.STANDARD, **{V: "Parroquia, Comune"})
GE.gleiche_vorgaben_ab(w, {V: "Parroquia, Comune"})
check("Selbst geändert: Wert bleibt, wird erfragt", w[V] == "Parroquia, Comune"
      and GE.NEUE_VORGABEN == [(V, "Parroquia, Comune", NEU)], GE.NEUE_VORGABEN)
w = dict(GE.STANDARD, **{V: "Parroquia ,Gemeinde,Marktgemeinde,  Stadtgemeinde"})
GE.gleiche_vorgaben_ab(w, {V: w[V]})
check("Schon die neue Vorgabe (andere Leerzeichen): nichts zu tun", not GE.VORGABEN_UEBERNOMMEN and not GE.NEUE_VORGABEN)
w = dict(GE.STANDARD, KI_MAX_TOKENS="999")
GE.gleiche_vorgaben_ab(w, {"KI_MAX_TOKENS": "999"} if "KI_MAX_TOKENS" in GE.STANDARD else {})
check("Ohne gespeicherte Vorgaben und ohne frühere: eigener Wert bleibt, keine Frage",
      not GE.VORGABEN_UEBERNOMMEN and not GE.NEUE_VORGABEN)
k = next(k for k, v in GE.gespeicherte_vorgaben().items() if isinstance(v, str) and v and k != V)
w = dict(GE.STANDARD, **{k: "ALT"})
GE.gleiche_vorgaben_ab(w, {k: "ALT", "_vorgaben": {k: "ALT"}})
check(f"Gespeicherte Vorgabe „ALT“ geändert ({k}): Wert = alte Vorgabe -> neue", w[k] == GE.STANDARD[k]
      and GE.VORGABEN_UEBERNOMMEN, (k, w[k]))
w = dict(GE.STANDARD, **{k: "EIGEN"})
GE.gleiche_vorgaben_ab(w, {k: "EIGEN", "_vorgaben": {k: "ALT"}})
check("… selbst geändert: bleibt, wird erfragt", w[k] == "EIGEN" and GE.NEUE_VORGABEN)
w = dict(GE.STANDARD, BILD_ORDNER=r"D:\Fotos")
GE.gleiche_vorgaben_ab(w, {"BILD_ORDNER": r"D:\Fotos", "_vorgaben": {"BILD_ORDNER": r"C:\x"}})
check("Persönliche Felder (Bilderordner) nie angefasst", w["BILD_ORDNER"] == r"D:\Fotos"
      and not GE.NEUE_VORGABEN and "BILD_ORDNER" not in GE.gespeicherte_vorgaben())

print("2) Laden und Speichern")
p = datei({V: "Parroquia", "_synonyme_stand": GE.SYNONYME_STAND})
werte = GE.lade_einstellungen(p, start=True)
sich = glob.glob(os.path.join(GE.auto_sicherungs_ordner(p), "Einstellungen_*.json"))
check("Beim Start: übernommen und vorher gesichert (mit dem alten Wert)", werte[V] == NEU and len(sich) == 1
      and json.load(open(sich[0], encoding="utf-8"))[V] == "Parroquia", (werte[V], sich))
p2 = datei({V: "Parroquia"})
GE.lade_einstellungen(p2)
check("Ohne start (z. B. Import): übernommen, aber keine Sicherung daneben",
      not os.path.isdir(GE.auto_sicherungs_ordner(p2)))
GE.speichere_einstellungen(werte, p)
gesp = json.load(open(p, encoding="utf-8"))
check("Gespeichert mit „_vorgaben“ (ohne persönliche Felder)", gesp.get("_vorgaben", {}).get(V) == NEU
      and "BILD_ORDNER" not in gesp["_vorgaben"])
GE.lade_einstellungen(p, start=True)
check("Danach keine Meldung mehr", not GE.VORGABEN_UEBERNOMMEN and not GE.NEUE_VORGABEN)

print("3) Oberfläche: Meldung beim Start")
if root is None:
    print("ÜBERSPRUNGEN: kein Fenster möglich")
else:
    gui.lade_modelle = lambda url: []
    antworten, gefragt = [True], []
    gui.waehle_knopf = lambda eltern, text, optionen, **k: (gefragt.append((text, [o[0] for o in optionen],
                                                                             k.get("kopf"))), antworten[0])[1]
    import time as _time
    def starte(pfad):
        """App starten und warten, bis die Meldung (kurz nach dem Start) gekommen ist."""
        gefragt.clear()
        f = tk.Toplevel(root); f.withdraw()
        a = gui.App(f, pfad)
        ende = _time.time() + 5
        while not gefragt and _time.time() < ende:
            root.update(); _time.sleep(0.05)
        return a
    p3 = datei({V: "Parroquia, Comune", "_synonyme_stand": GE.SYNONYME_STAND,
                "LM_STUDIO_URL": "http://localhost:1234/v1"})
    app = starte(p3)
    check("Meldung kommt beim Start von selbst", len(gefragt) == 1, gefragt)
    text, knoepfe, kopf = gefragt[-1] if gefragt else ("", [], "")
    check("Meldung nennt beides (übernommen: Adresse; Frage: Vorsilben), Knöpfe übernehmen/behalten",
          "Vorsilben" in text and "localhost" in text and text.index("localhost") < text.index("Vorsilben")
          and knoepfe == ["Neue Vorgaben übernehmen", "Meine Werte behalten"] and kopf == "NEUE VORGABEN",
          (text, knoepfe, kopf))
    check("Adresse neu im Feld", app.vars["LM_STUDIO_URL"].get() == GE.STANDARD["LM_STUDIO_URL"])
    feld = app.vars[V]
    wert = feld.get("1.0", "end").strip() if isinstance(feld, tk.Text) else feld.get()
    check("„Übernehmen“: neue Vorgabe im Feld und gespeichert", wert == NEU
          and json.load(open(p3, encoding="utf-8"))[V] == NEU, wert)
    app2 = starte(p3)
    check("Nächster Start: keine Meldung mehr", not gefragt and app2.vorgaben_melden() is None)
    p4 = datei({V: "Parroquia, Comune", "_synonyme_stand": GE.SYNONYME_STAND})
    antworten[0] = False
    app3 = starte(p4)
    feld = app3.vars[V]
    wert = feld.get("1.0", "end").strip() if isinstance(feld, tk.Text) else feld.get()
    GE.lade_einstellungen(p4)
    check("„Meine Werte behalten“: Wert bleibt, gespeichert, nicht noch einmal gefragt",
          len(gefragt) == 1 and wert == "Parroquia, Comune"
          and json.load(open(p4, encoding="utf-8"))[V] == "Parroquia, Comune" and not GE.NEUE_VORGABEN, wert)
    root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v41_sprachen.py
# ====================================================================================================
DATEIEN['test_v41_sprachen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 210: Mehrsprachigkeit, Phase 0 - Sprachdateien modular (sprachen\<kürzel>\<modul>.json), Vollständigkeit,
# Platzhalter, Einzahl/Mehrzahl, Tausenderzeichen je Sprache, Rückfall auf Deutsch, Verweise im Code (Regel 8).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, re, json, glob, shutil, tempfile

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import ft_sprache as SP
import ft_zahlen

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

ECHT = SP.SPRACH_ORDNER
PLATZ = re.compile(r"\{(\w+)\}")


def blaetter(d, pfad=()):
    """Alle Texte einer Datei: {pfad: text} (Listen nach Index, Schlüssel mit „_“ = Anmerkung, ausgelassen)."""
    erg = {}
    if isinstance(d, dict):
        for k, v in d.items():
            if not str(k).startswith("_"):
                erg.update(blaetter(v, pfad + (k,)))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            erg.update(blaetter(v, pfad + (i,)))
    else:
        erg[pfad] = d
    return erg


print("1) Aufbau: ein Ordner je Sprache, eine Datei je Modul")
check("Drei Sprachen", SP.verfuegbar() == ["de", "en", "es"], SP.verfuegbar())
check("LIESMICH.txt für Übersetzer vorhanden", os.path.isfile(os.path.join(ECHT, "LIESMICH.txt")))
check("Keine alten Sammeldateien Texte_*.json mehr", not glob.glob(os.path.join(ECHT, "Texte_*.json")))
de_dateien = SP.bereiche("de")
check("Deutsch hat allgemein, konfliktkopien, nacharbeiten, einstellungen",
      {"allgemein", "konfliktkopien", "nacharbeiten", "einstellungen"} <= set(de_dateien), de_dateien)
for kuerzel in SP.verfuegbar():
    for b in SP.bereiche(kuerzel):
        check(f"{kuerzel}\\{b}.json ist gültiges JSON (UTF-8)", SP.laden(kuerzel, b) is not None)
        check(f"{kuerzel}\\{b}.json: Dateiname ohne Leer-/Sonderzeichen", re.fullmatch(r"[a-z0-9_]+", b), b)
    check(f"{kuerzel}: allgemein.json nennt Sprache und Tausenderzeichen",
          isinstance(SP.eintrag("allgemein", "sprache", sprache=kuerzel), str)
          and SP.laden(kuerzel, "allgemein").get("zahl_tausender") in (".", ",", " ", " ", " "))

print("2) Vollständigkeit, Platzhalter, Einzahl/Mehrzahl (je Datei gegen Deutsch)")
for kuerzel in [k for k in SP.verfuegbar() if k != "de"]:
    check(f"{kuerzel}: dieselben Dateien wie de", SP.bereiche(kuerzel) == de_dateien,
          sorted(set(SP.bereiche(kuerzel)) ^ set(de_dateien)))
    for b in de_dateien:
        de_t, an_t = blaetter(SP.laden("de", b)), blaetter(SP.laden(kuerzel, b) or {})
        fehlt, zuviel = set(de_t) - set(an_t), set(an_t) - set(de_t)
        check(f"{kuerzel}\\{b}: alle Texte aus de vorhanden", not fehlt, sorted(fehlt, key=str)[:5])
        check(f"{kuerzel}\\{b}: keine verwaisten Texte", not zuviel, sorted(zuviel, key=str)[:5])
        abw = [p for p in set(de_t) & set(an_t) if isinstance(de_t[p], str) and isinstance(an_t[p], str)
               and p[-1] != "muster" and sorted(PLATZ.findall(de_t[p])) != sorted(PLATZ.findall(an_t[p]))]
        check(f"{kuerzel}\\{b}: Platzhalter gleich wie de", not abw, abw[:5])
        leer = [p for p, t in an_t.items() if isinstance(t, str) and not t.strip() and de_t.get(p, "").strip()]
        check(f"{kuerzel}\\{b}: keine leeren Übersetzungen", not leer, leer[:5])
for kuerzel in SP.verfuegbar():
    for b in SP.bereiche(kuerzel):
        def formen(d, pfad=()):
            if isinstance(d, dict):
                if "eins" in d or "mehr" in d:
                    yield pfad, SP.ist_mehrzahl_form(d)
                for k, v in d.items():
                    yield from formen(v, pfad + (k,))
        kaputt = [p for p, gut in formen(SP.laden(kuerzel, b)) if not gut]
        check(f"{kuerzel}\\{b}: Einzahl/Mehrzahl immer mit „eins“ UND „mehr“", not kaputt, kaputt[:5])

print("3) Texte holen: Platzhalter, Mehrzahl, Rückfall")
probe = tempfile.mkdtemp()
for k, inhalt in {"de": {"allgemein": {"sprache": "Deutsch", "zahl_tausender": "."},
                         "probe": {"fotos": {"eins": "1 Foto geschrieben", "mehr": "{anzahl} Fotos geschrieben"},
                                   "nur_de": "nur deutsch", "gruss": "Hallo {name}"}},
                  "en": {"allgemein": {"sprache": "English", "zahl_tausender": ","},
                         "probe": {"fotos": {"eins": "1 photo written", "mehr": "{anzahl} photos written"},
                                   "gruss": "Hello {name}"}},
                  "es": {"allgemein": {"sprache": "Español", "zahl_tausender": "."}}}.items():
    os.makedirs(os.path.join(probe, k))
    for b, d in inhalt.items():
        with open(os.path.join(probe, k, b + ".json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
with open(os.path.join(probe, "en", "kaputt.json"), "w", encoding="utf-8") as f:
    f.write("{ kein json")
SP.SPRACH_ORDNER = probe; SP.neu_laden(); SP.SPRACHE = "de"
check("Einzahl", SP.text("probe", "fotos", anzahl=1) == "1 Foto geschrieben")
check("Mehrzahl mit Tausenderpunkt", SP.text("probe", "fotos", anzahl=1352) == "1.352 Fotos geschrieben",
      SP.text("probe", "fotos", anzahl=1352))
check("Mehrzahl bei 0", SP.text("probe", "fotos", anzahl=0) == "0 Fotos geschrieben")
check("ft_zahlen.zahl Deutsch: Punkt", ft_zahlen.zahl(34527) == "34.527" and ft_zahlen.zahl(999) == "999")
SP.SPRACHE = "en"
check("Englisch: Mehrzahl mit Komma", SP.text("probe", "fotos", anzahl=2500) == "2,500 photos written")
check("ft_zahlen.zahl Englisch: Komma", ft_zahlen.zahl(34527) == "34,527")
check("lies_zahl liest Punkt, Komma und ohne", (ft_zahlen.lies_zahl("1.352"), ft_zahlen.lies_zahl("1,352"),
                                               ft_zahlen.lies_zahl("1352")) == (1352,) * 3)
check("Platzhalter englisch", SP.text("probe", "gruss", name="Anna") == "Hello Anna")
check("Text fehlt in en: deutscher Text", SP.text("probe", "nur_de") == "nur deutsch")
check("Kaputte Datei: Deutsch bzw. Ersatz, kein Absturz", SP.text("kaputt", "x", ersatz="E") == "E")
SP.SPRACHE = "es"
check("Datei fehlt in es: deutscher Text", SP.text("probe", "fotos", anzahl=3) == "3 Fotos geschrieben")
check("Spanisch: Tausenderpunkt", ft_zahlen.zahl(1352) == "1.352")
SP.SPRACHE = "xx"
check("Unbekannte Sprache: Deutsch", SP.text("probe", "gruss", name="Anna") == "Hallo Anna"
      and ft_zahlen.zahl(1352) == "1.352")
check("Fehlende Datei überall: Ersatz bzw. letzter Schlüssel",
      SP.text("gibtsnicht", "a", ersatz="E") == "E" and SP.text("gibtsnicht", "b") == "b")
check("eintrag ohne Pfad: None", SP.eintrag() is None)
check("Falscher Platzhalter (Übersetzung) bricht nicht ab", SP.fuellen("a {x} b", y=1) == "a {x} b")
SP.SPRACHE = "de"; SP.SPRACH_ORDNER = ECHT; SP.neu_laden()
shutil.rmtree(probe, ignore_errors=True)
check("Zurück auf echte Dateien", SP.text("allgemein", "sprache") == "Deutsch")

print("4) Verweise im Code: jeder angefragte Bereich/Text existiert in de")
aufruf = re.compile(r"ft_sprache\.(?:text|eintrag|mit_deutsch)\(\s*((?:\"[^\"]+\"\s*,\s*)*\"[^\"]+\")")
gefunden = 0
for datei in glob.glob(os.path.join(paket, "*.py")):
    if os.path.basename(datei).startswith(("Fotiqueta_Tests", "ft_sprache")):
        continue
    with open(datei, encoding="utf-8") as f:
        code = f.read()
    for m in aufruf.finditer(code):
        pfad = re.findall(r"\"([^\"]+)\"", m.group(1))
        gefunden += 1
        check(f"{os.path.basename(datei)}: {'/'.join(pfad)} vorhanden",
              SP.eintrag(*pfad, sprache="de") is not None, pfad)
check("Verweise gefunden (Prüfung greift)", gefunden >= 3, gefunden)

# Schritt 214: auch die Hilfsfunktionen je Modul (def _te_text(*pfad, …): return ft_sprache.text("tageditor", *pfad …))
helfer_def = re.compile(r"def (_\w+)\(\*pfad[^)]*\):\s*(?:\"\"\"[\s\S]*?\"\"\"\s*)?return ft_sprache\.(?:text|mit_deutsch)\(\"(\w+)\", \*pfad")   # Schritt 235: auch mit_deutsch
gefunden_h, helfer_alle = 0, 0
for datei in glob.glob(os.path.join(paket, "*.py")):
    if os.path.basename(datei).startswith("Fotiqueta_Tests"):
        continue
    with open(datei, encoding="utf-8") as f:
        code = f.read()
    for name, bereich in helfer_def.findall(code):
        helfer_alle += 1
        for m in re.finditer(re.escape(name) + r"\(\s*((?:\"[^\"]+\"\s*,\s*)*\"[^\"]+\")", code):
            pfad = [bereich] + re.findall(r"\"([^\"]+)\"", m.group(1))
            gefunden_h += 1
            for k in ("de", "en", "es"):
                check(f"{os.path.basename(datei)}: {name}({'/'.join(pfad[1:])}) in {k}\\{bereich}.json",
                      SP.eintrag(*pfad, sprache=k) is not None and (k == "de" or SP._suche(SP.laden(k, bereich), pfad[1:])
                                                                     is not None), pfad)
check("Hilfsfunktionen erkannt (mindestens stil, system, problemfotos, tageditor)", helfer_alle >= 4, helfer_alle)
check("Aufrufe der Hilfsfunktionen geprüft", gefunden_h >= 50, gefunden_h)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v42_ausgabe.py
# ====================================================================================================
DATEIEN['test_v42_ausgabe.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 211: Mehrsprachigkeit, Phase 1 - Ausgabezeilen mit Kennung (ft_ausgabe). Die Oberfläche wertet die Kennung
# aus, nicht mehr den (später übersetzten) Text: Statuszeile, Fortschritt, Farben, Zusammenfassung (Regel 8).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, re, queue, contextlib, importlib.util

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
import ft_ausgabe as A
try:
    import gui_haupt, gui_texte
except Exception as e:                       # ohne tkinter/Pillow: nur der Teil ohne Oberfläche
    gui_haupt = gui_texte = None
    print("Hinweis: Oberflächen-Module nicht geladen:", e)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

print("1) ft_ausgabe: ohne Hörer wie print, mit Hörer Zeile + Kennung")
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    A.zeile("Modell: x", art="modell", modell="x")
    A.zeile("nur Text")
check("Ohne Hörer: einfache Ausgabe", puffer.getvalue() == "Modell: x\nnur Text\n", puffer.getvalue())
gehoert = []
A.HOERER = lambda text, kennung: gehoert.append((text, kennung))
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    A.zeile("Modell: x", art="modell", modell="x")
    A.zeile("Fehlerzeile", stufe="fehler")
    A.zeile("ohne Kennung")
check("Mit Hörer: Kennung mit Art und Werten", gehoert[0] == ("Modell: x", {"art": "modell", "modell": "x"}), gehoert)
check("Nur Stufe ist auch eine Kennung", gehoert[1] == ("Fehlerzeile", {"stufe": "fehler"}), gehoert)
check("Ohne Art/Stufe: normales print", puffer.getvalue() == "ohne Kennung\n" and len(gehoert) == 2)
gehoert.clear()
gesammelt = []
A.melde(print, "a", art="aufgabe", nr=1)
A.melde(A.zeile, "b", art="aufgabe", nr=2)
A.melde(gesammelt.append, "c", art="aufgabe", nr=3)
A.melde(None, "d", art="aufgabe")
check("melde: Standard (print/zeile) mit Kennung, eigene Funktion nur Text, None nichts",
      [g[0] for g in gehoert] == ["a", "b"] and gesammelt == ["c"], (gehoert, gesammelt))
A.HOERER = None

if gui_haupt:
    print("2) Oberfläche: Zeilen mit Kennung landen in derselben Queue, in der richtigen Reihenfolge")
    q = queue.Queue()
    s = gui_haupt.QueueSchreiber(q)
    s.write("erste ")
    s.mit_kennung("\nUmbenannt: 1 | Fehler: 0\n  Folgezeile", {"art": "vorgang_ergebnis", "stufe": "ok"})
    s.write("danach\n")
    eintraege = []
    while not q.empty():
        eintraege.append(q.get())
    check("Angefangene Zeile zuerst, Kennung an der ersten nicht leeren Zeile, Folgezeile nur mit Farbe",
          eintraege == [("zeile", "erste ", None), ("zeile", "", None),
                        ("zeile", "Umbenannt: 1 | Fehler: 0", {"art": "vorgang_ergebnis", "stufe": "ok"}),
                        ("zeile", "  Folgezeile", {"stufe": "ok"}), ("zeile", "danach", None)], eintraege)

    print("3) Oberfläche liest die Kennung, nicht den Text (übersetzter Text ändert nichts)")
    fremd = "Inventory: 394 pictures | Already tagged: 212 | Open: 182"      # z. B. englische Ausgabe
    check("Fortschritt aus der Kennung, Text egal",
          gui_texte.lese_fortschritt({"art": "bild", "nr": 7, "gesamt": 9}) == (7, 9)
          and gui_texte.lese_fortschritt({"art": "bestand", "gesamt": 394}) == (None, 394))
    check("Farbe aus der Kennung, auch bei fremdem Text",
          gui_texte.farbe_fuer("Result: updated 5, errors 2", {"art": "ergebnis", "fehler": 2}) == "fehler"
          and gui_texte.farbe_fuer("Result: updated 5, errors 0", {"art": "ergebnis", "fehler": 0}) == "ok"
          and gui_texte.farbe_fuer("[1/3] [Done] a.jpg", {"art": "bild", "stufe": "ok"}) == "ok")
    teile = gui_texte.umbenennen_zusammenfassung("Renamed: 3 | Errors: 0",
                                                 {"art": "vorgang_ergebnis", "vorgang": "wiederherstellen",
                                                  "anzahl": 3, "fehler": 0, "rest": "x"})
    check("Abschlusszeile aus der Kennung aufgeteilt", teile and teile[0][0][1] == "ok" and teile[1][0][0]
          == "Wiederhergestellt: 3", teile)
    check("vorgang_ergebnis_text baut die Zeile", gui_texte.vorgang_ergebnis_text("loeschen", 1234, 0, "y")
          == "Gelöscht: 1.234 | Fehler: 0 | y")
    info = {}
    o = types.SimpleNamespace(lauf_info=info)
    for text, kennung in [(fremd, {"art": "bestand", "gesamt": 394}),
                          ("Result: …", {"art": "ergebnis", "inhalt": "Updated: 2", "zaehler": {"Aktualisiert": 2},
                                         "fehler": 0, "aktualisiert": 2}),
                          ("Please check (3):", {"art": "ansehen", "anzahl": 3}),
                          ("Run backup: 2", {"art": "gesichert", "anzahl": 2}),
                          ("CSV saved: D:\\x\\T.csv", {"art": "csv", "pfad": "D:\\x\\T.csv"}),
                          ("[Abort] AI not reachable", {"art": "abbruch", "stufe": "fehler"}),
                          ("Ergebnis: Aktualisiert: 99", None)]:                       # ohne Kennung: wird ignoriert
        gui_haupt.App.merke_laufzeile(o, text, kennung)
    check("Zusammenfassung sammelt aus der Kennung (fremder Text, Zeile ohne Kennung ignoriert)",
          info == {"ergebnis": "Updated: 2", "fehler": 0, "aktualisiert": 2, "ansehen": 3, "gesichert": 2,
                   "csv": "D:\\x\\T.csv", "abbruch": "[Abort] AI not reachable"}, info)

print("4) Kein Auswerten deutscher Ausgabetexte mehr in der Oberfläche")
code = open(os.path.join(paket, "gui_haupt.py"), encoding="utf-8").read() + \
    open(os.path.join(paket, "gui_texte.py"), encoding="utf-8").read()
alt = [m for m in ("Bestandsaufnahme:", "Bestand nach dem Lauf:", "CSV-Auswertung gespeichert unter:",
                   "Bitte ansehen \\(", "Lauf-Sicherung: (", "(Fertig|Vergleich)", "Gesichter suchen\", \"Gesichter lernen",
                   "startswith(\"Ergebnis:\")", "startswith(\"Modell:\")", "Umbenannt|Wiederhergestellt|Gelöscht")
       if m in code]
check("Keine Text-Muster für Statuszeile, Fortschritt, Zusammenfassung, Abschlusszeilen", not alt, alt)
for datei in ("Fotiqueta_kern.py", "ft_gesichter.py", "ft_tiere.py", "ft_tageditor.py", "dateinamen_bereinigen.py",
              "foto_backups.py"):
    t = open(os.path.join(paket, datei), encoding="utf-8").read()
    check(f"{datei}: gibt Zeilen mit Kennung aus", "ft_ausgabe.zeile(" in t or "ft_ausgabe.melde(" in t)
kern = open(os.path.join(paket, "Fotiqueta_kern.py"), encoding="utf-8").read()
check("Kern: keine Bildzeile mehr per print", 'print(f"{praefix}' not in kern and "bild_zeile(" in kern)
check("Kern: alle [Abbruch]-Zeilen mit Kennung", 'print(f"[Abbruch]' not in kern and 'print("[Abbruch]' not in kern)

if gui_haupt:
    print("5) Schritt 212: umgestellte Module (gui_stil, gui_dialoge, gui_system) zeigen die gewählte Sprache")
    import importlib, json as _json, ft_sprache as SP, gui_stil, gui_dialoge, gui_system
    def datei(k, b):
        return _json.load(open(os.path.join(paket, "sprachen", k, b + ".json"), encoding="utf-8"))
    for k in ("de", "en", "es"):
        SP.SPRACHE = k
        importlib.reload(gui_stil); importlib.reload(gui_dialoge)
        st, sy = datei(k, "stil"), datei(k, "system")
        check(f"{k}: Seitentitel, Gruppen, Modi, Statuswerte aus stil.json",
              [s[2] for s in gui_stil.SEITEN] == [st["seiten"][s[0]]["titel"] for s in gui_stil.SEITEN]
              and gui_stil.GRUPPEN == st["gruppen"] and gui_stil.MODI[1][1] == st["modi"]["vergleich"]["titel"]
              and gui_stil.KPI[0][1] == st["kpi"]["gesamt"] and gui_stil.UNTERTITEL == st["untertitel"]
              and gui_stil.MARKIEREN_TEXT == st["alle_markieren"], [s[2] for s in gui_stil.SEITEN])
        check(f"{k}: Gruppen der Seitenleiste sind Schlüssel (Logik unabhängig vom Text)",
              {s[4] for s in gui_stil.SEITEN} == {"workflow", "werkzeuge", "system"})
        check(f"{k}: Update-Meldung und Dialogtext aus der Sprachdatei",
              gui_system.update_meldung("26.11.20", "v26.11.20")[1] == sy["update"]["aktuell"].format(installiert="26.11.20")
              and gui_dialoge.START_OHNE_SICHERUNG == datei(k, "dialoge")["start_ohne_sicherung"])
        # Schritt 213: Problemfotos (Gruppen in ft_problemfotos, Texte des Fensters, Datum je Sprache)
        import ft_problemfotos, gui_problemfotos
        importlib.reload(ft_problemfotos)
        pf = datei(k, "problemfotos")
        check(f"{k}: Problemfoto-Gruppen (Titel, Kurzname) aus problemfotos.json, Schlüssel unverändert",
              ft_problemfotos.GRUPPEN == [(g, pf["gruppen"][g]["titel"], pf["gruppen"][g]["kurz"])
                                          for g in ("fehler", "ohne_ki", "wenig", "haupt", "unscharf")])
        check(f"{k}: Fenstertexte mit Einzahl/Mehrzahl",
              gui_problemfotos._pf_text("info", anzahl=1) == pf["info"]["eins"].format(anzahl="1")
              and gui_problemfotos._pf_text("info", anzahl=1234) == pf["info"]["mehr"].format(anzahl=SP.zahl(1234))
              and gui_problemfotos._pf_text("papierkorb_frage", anzahl=1, namen="a.jpg")
              == pf["papierkorb_frage"]["eins"].format(namen="a.jpg"))
        check(f"{k}: Datum in der Schreibweise der Sprache",
              gui_problemfotos.ProblemFenster._zeit("2026-11-30 14:39:00")
              == {"de": "30.11.2026 14:39", "en": "30/11/2026 14:39", "es": "30/11/2026 14:39"}[k])
        # Schritt 214: Tag-Editor - Konstanten der Ortslisten und „Wert (Anzahl)“ mit dem Tausenderzeichen der Sprache
        import gui_tageditor
        importlib.reload(gui_tageditor)
        te = datei(k, "tageditor")
        wert = gui_tageditor._te_text("ort_wert", wert="Musterdorf", anzahl=SP.zahl(1234))
        check(f"{k}: Ortsliste „{wert}“ -> „Musterdorf“ (auch mit Tausenderzeichen der Sprache)",
              gui_tageditor.TAGEDITOR_ANZAHL_ZUSATZ.sub("", wert) == "Musterdorf"
              and gui_tageditor.TAGEDITOR_LEER == te["leer"] and gui_tageditor.TAGEDITOR_VERSCHIEDEN == te["verschieden"]
              and gui_tageditor.TAGEDITOR_ORT_NAMEN["land"] == te["ort_namen"]["land"]
              and [g for g, _ in gui_tageditor.TagEditorFenster.GROESSEN] == [te["groessen"][s] for s in ("klein", "mittel", "gross")],
              wert)
        # Schritt 215: Fenster „Gesichter/Tiere zuordnen“ - Texte je Art, Gruppentitel und Rückgängig in der Sprache
        import gui_gesichter, gui_tiere, ft_gesichter as _FG
        importlib.reload(gui_gesichter); importlib.reload(gui_tiere)
        ge = datei(k, "gesichter")
        check(f"{k}: T der Gesichter/Tiere aus gesichter.json",
              gui_gesichter.GesichterFenster.T["kein"] == ge["personen"]["kein"]
              and gui_tiere.TiereFenster.T["kein"] == ge["tiere"]["kein"]
              and gui_tiere.TiereFenster.T["titel"] == ge["tiere"]["titel"] and gui_tiere.TiereFenster.ART == "tiere")
        class _VS(_FG.Vorschlaege):
            def __init__(self):
                pass
        class _VT(_VS):
            ART = "tiere"
        vs_p, vs_t = _VS(), _VT()
        check(f"{k}: Gruppentitel je Art über Schlüssel („Kein Gesicht“/„Kein Tier“), Unbekannt mit Nummer",
              vs_p.art_text("gruppen", "kein") == ge["personen"]["gruppen"]["kein"]
              and vs_t.art_text("gruppen", "kein") == ge["tiere"]["gruppen"]["kein"]
              and vs_t.art_text("gruppen", "unbekannt", nr=2) == ge["gruppen"]["unbekannt"].format(nr=2))
        check(f"{k}: Rückgängig-Text erst beim Anzeigen gebaut (Sprache, Tausenderzeichen)",
              vs_t.rueck_text({"aktion": "kein", "anzahl": 1234, "alt": {}})
              == ge["rueck_aktion"].format(anzahl=SP.zahl(1234), aktion=ge["tiere"]["aktion"]["kein"])
              and vs_p.rueck_text({"aktion": "name", "namen": [["Anna", 3]], "alt": {}})
              == ge["rueck_name"].format(liste=ge["rueck_teil"].format(anzahl="3", name="Anna")))
        check(f"{k}: Ähnlichkeit mit dem Dezimalzeichen der Sprache",
              SP.dezimal(0.834) == {"de": "0,83", "en": "0.83", "es": "0,83"}[k])
        # Schritt 216: Seiten „Gesichter“ und „Haustiere“ - Schild- und Statustexte mit Einzahl/Mehrzahl je Sprache
        import gui_seite_gesichter as _SG
        sg, sh = datei(k, "seite_gesichter"), datei(k, "seite_haustiere")
        check(f"{k}: Seite „Gesichter“: Schild „erledigt · 1 Gesicht“ / Status mit Mehrzahl",
              _SG._sg_text("schild", "erledigt_gelernt", gesichter=_SG._sg_text("anzahl_gesichter", anzahl=1))
              == sg["schild"]["erledigt_gelernt"].format(gesichter=sg["anzahl_gesichter"]["eins"].format(anzahl="1"))
              and _SG._sg_text("anzahl_personen", anzahl=2500) == sg["anzahl_personen"]["mehr"].format(anzahl=SP.zahl(2500)))
        check(f"{k}: Seite „Haustiere“: Löschmeldung mit Einzahl",
              gui_tiere._sh_text("nicht_geloescht", anzahl=1, dateien=gui_tiere._sh_text("anzahl_dateien", anzahl=3),
                                 ordner="X")
              == sh["nicht_geloescht"]["eins"].format(dateien=sh["anzahl_dateien"]["mehr"].format(anzahl="3"), ordner="X"))
        # Schritt 217: „Sicherungen“ - gespeicherte Art/berechneter Status bleiben, angezeigt wird die Übersetzung
        import gui_seite_sicherungen as _SI, gui_seite_bereinigen as _SB, ft_sicherung as _FS, foto_backups as _FB
        si, sb = datei(k, "seite_sicherungen"), datei(k, "seite_bereinigen")
        check(f"{k}: Spalte „Art“ und Status übersetzt, Unbekanntes unverändert",
              _SI.art_text(_FS.ART_TAGEDITOR) == si["arten"]["tageditor"] and _SI.art_text("Eigenes") == "Eigenes"
              and _SI.status_text(_FB.STATUS_FEHLT) == si["status"]["fehlt"])
        check(f"{k}: „Ordner bereinigen“ mit Video-Ordner und Einzahl",
              _SB._sb_text("videos_meldung", anzahl=1, wo="X") == sb["videos_meldung"]["eins"].format(wo="X")
              and "{videos}" not in _SB._sb_text("videos_verschieben", "text"))
        # Schritt 218: Unterreiter „Fotos taggen“, „Technik & System“, Dialog „Feste Tags & Ort“
        import gui_seite_einstellungen as _SE
        se = datei(k, "seite_einstellungen")
        check(f"{k}: Technik & System: KI-Server-Beschriftung, Bibliotheks-Zeile mit Einzahl/Mehrzahl",
              _SE._se_text("ki_server", "aus") == se["ki_server"]["aus"]
              and _SE._se_text("bib", "regeln_n", anzahl=1) == se["bib"]["regeln_n"]["eins"]
              and _SE._se_text("geschuetzte", "schon", anzahl=2500)
              == se["geschuetzte"]["schon"]["mehr"].format(anzahl=SP.zahl(2500)))
        # Schritt 219: Beschriftungen/Hinweise aller Einstellungen und Prüfmeldungen aus der Sprachdatei
        import gui_einstellungen as _GE
        importlib.reload(_GE)
        ei = datei(k, "einstellungen")
        # Schritt 236: {bib_…} in Hinweisen = Dateiname der Bibliothek in der Sprache der Tags
        _bib = {n: (q() if callable(q) else q) for n, q in SP.PLATZHALTER.items()}
        check(f"{k}: Einstellungen: jede Beschriftung und jeder Hinweis aus der Datei",
              all(b == ei["felder"][s]["text"] and h == SP.fuellen(ei["felder"][s]["hinweis"], **_bib)
                  for s, _, b, h, _ in _GE.FELDER)
              and "{bib_" not in " ".join(h for *_, h, _ in _GE.FELDER)
              and _GE.BESCHRIFTUNG["KI_TIMEOUT"] == ei["felder"]["KI_TIMEOUT"]["text"])
        try:
            _GE.einlesen("KI_TIMEOUT", "int", "abc")
            meldung = ""
        except ValueError as e:
            meldung = str(e)
        check(f"{k}: Prüfmeldung in der Sprache",
              meldung == ei["fehler"]["keine_ganze_zahl"].format(name=ei["felder"]["KI_TIMEOUT"]["text"], text="abc"),
              meldung)
        # Schritt 220: Hauptfenster - Einzahl/Mehrzahl und ganze Sätze aus haupt.json
        import gui_haupt as _GH
        hp = datei(k, "haupt")
        check(f"{k}: Hauptfenster: Modell-Schild, Neu taggen und Import-Frage aus der Datei",
              _GH._hp_text("schild", "modelle", server="LM Studio", anzahl=1)
              == hp["schild"]["modelle"]["eins"].format(server="LM Studio")
              and _GH._hp_text("lauf", "neu_taggen", anzahl=2500)
              == hp["lauf"]["neu_taggen"]["mehr"].format(anzahl=SP.zahl(2500))
              and "{" not in _GH._hp_text("import", "frage", pfad="X", version="1", erstellt="2", gesichter="",
                                          tiere=""))
        # Schritt 221: gemeinsame Texte (gui_texte) - Zusammenfassung, Vorgangszeile, Suche-Frage
        import gui_texte as _GT
        tx = datei(k, "texte")
        teile, _w = _GT.zusammenfassung_teile({"ansehen": 1, "gesichert": 2500}, "normal", True, "3 min", True)
        check(f"{k}: Zusammenfassung am Laufende aus der Datei",
              teile[0][1] == tx["zusammenfassung"]["kopf"].format(nach=tx["zusammenfassung"]["nach"].format(dauer="3 min"),
                                                                    gestoppt=tx["zusammenfassung"]["gestoppt"])
              and dict(teile)["ansehen"] == tx["zusammenfassung"]["ansehen_normal"]["eins"]
              and dict(teile)["sicherung"] == tx["zusammenfassung"]["gesichert"]["mehr"].format(anzahl=SP.zahl(2500)))
        zeilen = _GT.umbenennen_zusammenfassung("", {"art": "vorgang_ergebnis", "vorgang": "loeschen", "anzahl": 3,
                                                      "fehler": 1})
        check(f"{k}: Vorgangszeile mit Verb und Einzahl aus der Datei",
              zeilen[0][0][0] == tx["vorgang"]["mit_fehler"]["eins"].format(
                  vorgang=tx["vorgaenge"]["loeschen"]["vorgang"], verb=tx["vorgaenge"]["loeschen"]["verb"])
              and "{" not in _GT.gesichter_suche_frage(1, 1) + _GT.tiere_suche_frage(5, 2500))
        # Schritt 222: Fenster „Nacharbeiten“ und Fehlermeldungen von ft_nacharbeiten
        import gui_nacharbeiten as _GN, ft_nacharbeiten as _FN
        na = datei(k, "nacharbeiten")
        check(f"{k}: Nacharbeiten: Namensprüfung und Papierkorb-Frage aus der Datei",
              _FN.name_pruefen("") == na["fehler"]["name_leer"]
              and _GN._fw("papierkorb_frage", anzahl=1, namen="a.jpg")
              == na["fenster"]["papierkorb_frage"]["eins"].format(namen="a.jpg"))
        # Schritt 223: Ausgabe von „Ordner bereinigen“ (CSV-Werte bleiben deutsch)
        import dateinamen_bereinigen as _DB
        dbt = datei(k, "dateinamen_bereinigen")
        check(f"{k}: Ordner bereinigen: Meldungen und Vorgangszeile aus der Datei",
              _DB._db_text("umzubenennen", anzahl=1) == dbt["umzubenennen"]["eins"]
              and _DB._vorgang_zeile("umbenennen", 2, 0, "x").startswith(
                  tx["vorgaenge"]["umbenennen"]["wort"] + ": 2"))
        # Schritt 224: Sicherungen wiederherstellen/löschen - Größe mit Dezimalzeichen der Sprache
        import foto_backups as _FB2
        fbt = datei(k, "foto_backups")
        check(f"{k}: Sicherungen: Zeile „zurückgesetzt“ mit Einzahl, Größe mit Dezimalzeichen der Sprache",
              _FB2._fb_text("zurueckgesetzt", anzahl=1) == fbt["zurueckgesetzt"]["eins"]
              and _FB2.groesse_text(1.5 * 1024 ** 2) == "1" + SP.eintrag("allgemein", "zahl_dezimal") + "5 MB")
        # Schritt 225: Ausgabe des Tagging-Laufs - CSV-Status bleibt deutsch, angezeigt in der Programmsprache
        import Fotiqueta_kern as _K
        kt = datei(k, "kern")
        check(f"{k}: Kern: CSV-Status übersetzt angezeigt, Unbekanntes unverändert, Probelauf mit Einzahl",
              _K.status_anzeige("Aktualisiert") == kt["status"]["Aktualisiert"]
              and _K.status_anzeige("Irgendwas") == "Irgendwas"
              and _K._kt_text("lauf", "probelauf", anzahl=1) == kt["lauf"]["probelauf"]["eins"])
        # Schritt 226: gespeicherte (deutsche) Gründe und Ortsstatus in der Programmsprache angezeigt
        import ft_bildpruefung as _BP, ft_ort as _OR
        bp, ot = datei(k, "bildpruefung"), datei(k, "ort")
        check(f"{k}: Gründe zum Ansehen und Ortszusatz übersetzt angezeigt (CSV-Werte bleiben deutsch)",
              _BP.grund_anzeige("Übersprungen (zu wenige KI-Tags: 2, mindestens 3)")
              == bp["zu_wenige"].format(anzahl="2", mindestens="3")
              and _BP.grund_anzeige("Übersprungen (zu dunkel)") == bp["uebersprungen"].format(grund=bp["gruende"]["dunkel"])
              and _BP.grund_anzeige("Fehler KI: Timeout").endswith(": Timeout")
              and _BP.grund_anzeige("Etwas anderes") == "Etwas anderes"
              and _OR.ort_zusatz_anzeige("kein GPS im Foto", None) == ot["zusatz"]["ohne_gps"])
        # Schritt 227: Restzeit, Fortschritt der Erkennung, Meldungen
        import ft_zahlen as _FZ, ft_ki as _FKI
        al, er, mt = datei(k, "allgemein"), datei(k, "erkennung"), datei(k, "meldungen")
        try:
            _FKI.parse_ki_antwort("nur Text", {})
            _ki = ""
        except ValueError as e:
            _ki = str(e)
        check(f"{k}: Restzeit, „gleich fertig“, KI-Fehlermeldung und Suche-Fortschritt aus der Datei",
              _FZ.restzeit_text(30) == al["gleich_fertig"] and _FZ.restzeit_text(600) == al["restzeit"].format(zeit="10 min")
              and _ki == mt["ki"]["kein_json"].format(text=repr("nur Text"))
              and "{" not in __import__("ft_gesichter")._er_text("suche_fortschritt", "tiere", nr="1", gesamt="2"))
    SP.SPRACHE = "de"
    importlib.reload(_GE)
    importlib.reload(gui_stil); importlib.reload(gui_dialoge); importlib.reload(ft_problemfotos)
    importlib.reload(gui_tageditor); importlib.reload(gui_gesichter); importlib.reload(gui_tiere)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v43_sprachwahl.py
# ====================================================================================================
DATEIEN['test_v43_sprachwahl.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 229 (Mehrsprachigkeit Phase 3): Feld „Sprache“ unter „Technik & System“, Sprache beim Start aus den
# Einstellungen, und JEDE Sprache passt ohne Rollbalken in die Startgröße (Regel 8: Layouts müssen ~30 % längere
# Texte vertragen).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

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
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


import ft_sprache as SP

print("1) Sprache aus den Einstellungen (vor dem Laden der Oberfläche)")
tmp = tempfile.mkdtemp()
pf = os.path.join(tmp, "gui_einstellungen.json")
json.dump({"SPRACHE": "en"}, open(pf, "w", encoding="utf-8"))
check("Gespeicherte Sprache wird übernommen", SP.waehle_aus_einstellungen(pf) == "en" and SP.SPRACHE == "en")
json.dump({"SPRACHE": "xx"}, open(pf, "w", encoding="utf-8"))
check("Unbekannte Sprache: bisherige bleibt", SP.waehle_aus_einstellungen(pf) == "en")
SP.SPRACHE = "de"; SP.neu_laden()
check("Fehlende Datei: bisherige bleibt", SP.waehle_aus_einstellungen(os.path.join(tmp, "fehlt.json")) == "de")
check("Sprachnamen in ihrer eigenen Sprache", dict(SP.namen()).get("es") == "Español" and dict(SP.namen()).get("de") == "Deutsch")

try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__

    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
SP = sys.modules["ft_sprache"]           # der Kern lädt seine Module frisch - danach gilt dieses ft_sprache


def lade_gui():
    """Oberfläche frisch laden (Fotiqueta.py lädt seine Module bei jedem Laden neu) - in der gerade gesetzten Sprache."""
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    g = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(g)
    g.lade_modelle = lambda url: []
    return g


print("2) Startgröße ohne Rollbalken - in jeder Sprache")
for k in ("de", "en", "es"):
    SP.SPRACHE = k; SP.neu_laden()
    gui = lade_gui()
    gui.messagebox.showinfo = lambda *a, **kw: None
    pfk = os.path.join(tmp, f"gui_{k}.json")
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pfk)
    # wie in test_v26 (0b): erst einmal groß zeigen, damit alle Seiten ausgemessen sind, dann die Startgröße bestimmen
    app.root.geometry("1324x1400+-4000+0"); app.root.deiconify(); app.root.update()
    for s in ("gesichter", "haustiere", "system", "taggen"):
        app.zeige_seite(s); app.root.update()
    app.root.withdraw(); app.root.update()
    app.passe_fenstergroesse(app.root)
    g0 = gui.lies_geometrie(app.root.geometry())
    app.root.geometry(f"{g0[0]}x{g0[1]}+-4000+0"); app.root.deiconify(); app.root.update()
    for _ in range(3):                    # Höhe der Unterreiter-Fläche passt sich nach dem ersten Zeichnen an
        app._optionen_hoehe_anpassen(); app.root.update()
    rollt = []
    for ziel in [("taggen", u) for u in ("durchlauf", "ki", "tags", "meta")] + [
            (s, None) for s in ("gesichter", "haustiere", "tageditor", "sicherungen", "bereinigen", "system")]:
        app.zeige_seite(*ziel); app.root.update(); app._teiler_anpassen(); app.root.update()
        for n, rb in app.roll_seiten.items():
            if rb.winfo_ismapped() and rb.rollbar():
                rollt.append((ziel, n, rb.inhalt.winfo_reqheight(), rb.cv.winfo_height()))
        if ziel[0] == "system":
            app.update_idletasks() if hasattr(app, "update_idletasks") else None
            # Schritt 229: auch in der Breite - die Zeile „Sprache“ und die Programm-Knöpfe dürfen nicht abgeschnitten sein
            breite_ok = app.sprache_box.winfo_ismapped() and app.sprache_box.winfo_rootx() + app.sprache_box.winfo_width() \
                <= app.root.winfo_rootx() + app.root.winfo_width()
    check(f"{k}: Startgröße – keine Seite braucht einen Rollbalken", not rollt, (g0, rollt))
    check(f"{k}: Feld „Sprache“ zeigt die gewählte Sprache", app.sprache_box.get() == dict(SP.namen())[k]
          and app.vars["SPRACHE"].get() == k and breite_ok, app.sprache_box.get())
    check(f"{k}: Seitentitel aus der Sprachdatei", any(
        w.cget("text") == SP.text("stil", "seiten", "system", "titel")
        for w in app.ansichten["system"].winfo_children()[0].winfo_children()[1].winfo_children()
        if isinstance(w, tk.Label)) if app.ansichten["system"].winfo_children() else True)
    # EXE-Test 30.11.2026: „Durchsuchen ...“ änderte sich in keiner Sprache - kein Knopf/Label darf in en/es noch einen
    # der bekannten deutschen Einzelwort-Texte zeigen
    def _alle(w):
        yield w
        for c in w.winfo_children():
            yield from _alle(c)
    _texte = set()
    for w in _alle(app.root):
        try:
            _texte.add(str(w.cget("text")))
        except tk.TclError:
            pass
    _deutsch = {"Durchsuchen ...", "Bereit.", "Prüfen", "Bilderordner", "KI-Modell"} if k != "de" else set()
    check(f"{k}: keine deutschen Knopf-/Feldtexte (Durchsuchen, Bereit …)", not (_texte & _deutsch)
          and SP.text("allgemein", "durchsuchen") in _texte, sorted(_texte & _deutsch))
    if k != "de":
        # alle deutschen Texte der Sprachdateien, deren Übersetzung anders lautet - keiner davon darf sichtbar sein
        def _blaetter(d, pfad=()):
            if isinstance(d, dict):
                for kk, v in d.items():
                    yield from _blaetter(v, pfad + (kk,))
            elif isinstance(d, str):
                yield pfad, d
        _de_texte = set()
        for _b in SP.bereiche("de"):
            _ue = SP.laden(k, _b) or {}
            for _p, _t in _blaetter(SP.laden("de", _b) or {}):
                _u = _ue
                for _s in _p:
                    _u = _u.get(_s) if isinstance(_u, dict) else None
                if isinstance(_u, str) and _u != _t and len(_t) > 2:
                    _de_texte.add(_t)
        check(f"{k}: kein sichtbarer Text ist noch ein deutscher Text aus den Sprachdateien",
              not (_texte & _de_texte), sorted(_texte & _de_texte)[:20])
    app.root.withdraw(); fenster.destroy()

print("3) Sprache wählen: gespeichert, Hinweis in der NEUEN Sprache, gilt erst nach dem Neustart")
SP.SPRACHE = "de"; SP.neu_laden()
gui = lade_gui()
meldungen = []
gui.messagebox.showinfo = lambda *a, **kw: meldungen.append(a[1] if len(a) > 1 else "")
pfw = os.path.join(tmp, "gui_wahl.json")
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pfw)
app.sprache_box.set("Español"); app.sprache_gewaehlt()
gespeichert = json.load(open(pfw, encoding="utf-8"))
check("Gewählte Sprache steht in den Einstellungen (Kürzel)", gespeichert.get("SPRACHE") == "es", gespeichert.get("SPRACHE"))
check("Hinweis kommt in der gewählten Sprache", meldungen and "Español" in meldungen[-1]
      and meldungen[-1].startswith(SP.eintrag("haupt", "sprache", "neustart", sprache="es")[:10]), meldungen)
check("Die laufende Sitzung bleibt in der bisherigen Sprache", SP.SPRACHE == "de")
check("Beim nächsten Start gilt die gewählte Sprache", SP.waehle_aus_einstellungen(pfw) == "es")
SP.SPRACHE = "de"; SP.neu_laden()
check("„Alle Einstellungen zurücksetzen“ behält die gerade geltende Sprache",
      gui.gui_einstellungen.standardwerte()["SPRACHE"] == "de")
fenster.destroy()

print("3b) Schritt 230: Sprachfrage beim ersten Start (noch keine Einstellungsdatei)")
SPx = sys.modules["ft_sprache"]
_neu = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
_gefragt = []
check("Erster Start: gefragt (Vorschlag = Windows-Sprache), Wahl gespeichert",
      SPx.erststart(_neu, frage=lambda v: (_gefragt.append(v), "en")[1]) == "en"
      and _gefragt and _gefragt[0] in SPx.verfuegbar()
      # Schritt 250: neu beginnende Nutzer bekommen „Sprache der Tags folgt der Programmsprache“ gesetzt
      and json.load(open(_neu, encoding="utf-8")) == {"SPRACHE": "en", "TAG_SPRACHE_FOLGT": True}, (_gefragt, os.path.exists(_neu)))
_gefragt.clear()
check("Einstellungen schon da: keine Frage", SPx.erststart(_neu, frage=lambda v: _gefragt.append(v) or "es") is None
      and not _gefragt and json.load(open(_neu, encoding="utf-8"))["SPRACHE"] == "en")
_neu2 = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
check("Unbekannte Antwort / Dialog-Fehler: Vorschlag gilt",
      SPx.erststart(_neu2, frage=lambda v: 1 / 0) == SPx.windows_sprache())
check("Windows-Sprache ist eine vorhandene Sprache", SPx.windows_sprache() in SPx.verfuegbar())
_gl = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
SPx.erststart(_gl, frage=lambda v: "es")
_lade = sys.modules.get("gui_einstellungen") or gui.gui_einstellungen
_w = gui.gui_einstellungen.lade_einstellungen(_gl)
check("Die nur mit der Sprache angelegte Einstellungsdatei lädt ohne Fehler (sonst Standardwerte)",
      not gui.gui_einstellungen.LADE_FEHLER and _w["SPRACHE"] == "es" and _w["KI_TIMEOUT"] == gui.gui_einstellungen.STANDARD["KI_TIMEOUT"],
      gui.gui_einstellungen.LADE_FEHLER)
src = open(os.path.join(paket, "Fotiqueta.py"), encoding="utf-8").read()
check("Fotiqueta.py fragt nur beim echten Start und VOR dem Laden des Kerns",
      src.index("_sp.erststart(frage=_sprache_dialog)") < src.index("import Fotiqueta_kern as ft")
      and 'if __name__ == "__main__":\n    import ft_sprache as _sp' in src.replace("\r\n", "\n"))

print("4) Start wie die EXE: gespeicherte Sprache gilt nach dem Laden von Kern UND Oberfläche (EXE-Test 30.11.2026:")
print("   „Die Sprache ändert sich nicht“ - der Kern lud ft_sprache frisch und begann wieder mit Deutsch)")
_alt_appdata = os.environ.get("APPDATA")
_appd = tempfile.mkdtemp()
os.makedirs(os.path.join(_appd, "Fotiqueta"))
json.dump({"SPRACHE": "es"}, open(os.path.join(_appd, "Fotiqueta", "gui_einstellungen.json"), "w", encoding="utf-8"))
os.environ["APPDATA"] = _appd
try:
    spec2 = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
    ft2 = importlib.util.module_from_spec(spec2); sys.modules["Fotiqueta_kern"] = ft2; spec2.loader.exec_module(ft2)
    SP2 = sys.modules["ft_sprache"]
    gui2 = lade_gui()
    check("Nach dem Laden des Kerns gilt die gespeicherte Sprache", SP2.SPRACHE == "es", SP2.SPRACHE)
    check("Die Oberfläche hat ihre Texte in dieser Sprache gelesen",
          gui2.gui_stil.UNTERTITEL == SP2.text("stil", "untertitel") != SP2.eintrag("stil", "untertitel", sprache="de")
          and gui2.gui_einstellungen.BESCHRIFTUNG["KI_TIMEOUT"] == SP2.text("einstellungen", "felder", "KI_TIMEOUT", "text"),
          gui2.gui_stil.UNTERTITEL)
finally:
    if _alt_appdata is None:
        os.environ.pop("APPDATA", None)
    else:
        os.environ["APPDATA"] = _alt_appdata
    sys.modules["ft_sprache"].SPRACHE = "de"; sys.modules["ft_sprache"].neu_laden()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v44_optimierungen.py
# ====================================================================================================
DATEIEN['test_v44_optimierungen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritte 231-233 (Optimierungen, Nutzer 30.11.2026): (1) Rechtschreib-Korrektur auch in der Beschreibung,
# (2) Vergleichsübersicht: ein Fehler überschreibt kein gutes Ergebnis, (4) Knopf „Tag-Editor“ im Fenster „Problemfotos“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, csv, tempfile, importlib.util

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
import ft_rechtschreibung as RS

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) Rechtschreib-Korrektur auch in der Beschreibung (Schritt 231)")
b, g = RS.korrigiere_beschreibung("Zwei Männer halten einen riesigen Waler. Der Waler wiegt 30 kg.", [("Waler", "Waller")])
check("Ganzes Wort überall ersetzt, Hinweis nennt die Korrektur",
      b == "Zwei Männer halten einen riesigen Waller. Der Waller wiegt 30 kg." and g == ["Waler -> Waller"], (b, g))
b, g = RS.korrigiere_beschreibung("Walerfang am See, ein waler am Haken", [("Waler", "Waller")])
check("Teil eines längeren Worts bleibt, Kleinschreibung am Wortanfang bleibt",
      b == "Walerfang am See, ein waller am Haken" and g, (b, g))
check("Ohne Korrekturen oder ohne Beschreibung unverändert",
      RS.korrigiere_beschreibung("Text", []) == ("Text", []) and RS.korrigiere_beschreibung("", [("a", "b")]) == ("", []))
alt = (ft.RECHTSCHREIBPRUEFUNG, RS.ist_richtig, RS.vorschlaege)
try:
    ft.RECHTSCHREIBPRUEFUNG = True
    RS.ist_richtig = lambda w: w.lower() != "waler"
    RS.vorschlaege = lambda w: ["Waller"]
    tags, hinweis = RS.pruefe_tags(["Waler", "Fisch"], "Ein riesiger Waler", bekannt={"waller"})
    check("pruefe_tags merkt sich die Korrektur für die Beschreibung",
          tags == ["Waller", "Fisch"] and RS.LETZTE_KORREKTUREN == [("Waler", "Waller")], (tags, RS.LETZTE_KORREKTUREN))
    RS.pruefe_tags(["Fisch"], "Ein Fisch", bekannt=set())
    check("… und vergisst sie beim nächsten Foto", RS.LETZTE_KORREKTUREN == [])
finally:
    ft.RECHTSCHREIBPRUEFUNG, RS.ist_richtig, RS.vorschlaege = alt
src = open(SKRIPT, encoding="utf-8").read()
check("Der Kern wendet sie direkt nach der Tag-Prüfung an und vermerkt es im CSV-Hinweis",
      src.index("ft_rechtschreibung.korrigiere_beschreibung(beschreibung)") > src.index("ft_rechtschreibung.pruefe_tags(")
      and '"Beschreibung korrigiert: "' in src)

print("2) Vergleichsübersicht: ein Fehler überschreibt kein gutes Ergebnis (Schritt 232)")
tmp = tempfile.mkdtemp()
alt_name = ft.VERGLEICH_NAME
ft.VERGLEICH_NAME = ""
try:
    gut = [{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Vergleich", "KI_Antwort_Tags": "Fisch, Waller",
            "Neu_Beschreibung": "Ein Waller."},
           {"Ordner": ".", "Dateiname": "b.jpg", "Status": "Fehler KI: Timeout"}]
    ft.aktualisiere_vergleich(gut, tmp, "modell-x")
    ft.aktualisiere_vergleich([{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Fehler KI: Error code: 400"},
                               {"Ordner": ".", "Dateiname": "b.jpg", "Status": "Fehler KI: Error code: 400"}],
                              tmp, "modell-x")
    zeilen = {z["Datei"]: z for z in csv.DictReader(open(ft.vergleich_pfad(tmp), encoding="utf-8-sig"), delimiter=";")}
    check("Gutes Ergebnis bleibt bei einem späteren Fehler stehen",
          zeilen["a.jpg"]["modell-x | Tags"] == "Fisch, Waller" and zeilen["a.jpg"]["modell-x | Beschreibung"] == "Ein Waller.",
          zeilen["a.jpg"])
    check("Ein früherer Fehler wird vom neuen Fehler ersetzt", zeilen["b.jpg"]["modell-x | Tags"] == "(Fehler KI: Error code: 400)",
          zeilen["b.jpg"])
    ft.aktualisiere_vergleich([{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Übersprungen (zu wenige KI-Tags: 1, mindestens 3)"}],
                              tmp, "modell-x")
    zeilen = {z["Datei"]: z for z in csv.DictReader(open(ft.vergleich_pfad(tmp), encoding="utf-8-sig"), delimiter=";")}
    check("„Übersprungen (zu wenige KI-Tags)“ ist eine echte Antwort und gilt",
          zeilen["a.jpg"]["modell-x | Tags"].startswith("(Übersprungen"), zeilen["a.jpg"])
finally:
    ft.VERGLEICH_NAME = alt_name

print("4) Knopf „Tag-Editor“ im Fenster „Problemfotos“ (Schritt 233)")
gsrc = open(os.path.join(paket, "gui_problemfotos.py"), encoding="utf-8").read()
check("Knopf da, mit Hinweis, öffnet den Tag-Editor mit Auswahl",
      'self.knoepfe["tageditor"] = b' in gsrc and "self.app.tageditor_oeffnen(ordner, auswahl=" in gsrc)
try:
    import tkinter as tk
    _root = tk.Tk(); _root.withdraw()
except Exception as e:
    _root = None
    print(f"  (Fenster-Teil übersprungen: {e})")
if _root is not None:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    aufrufe = []

    class _App:
        def tageditor_oeffnen(self, ordner=None, auswahl=None):
            aufrufe.append((ordner, auswahl))

    class _F:
        app = _App()
        markierte = lambda self: [{"pfad": os.path.join(tmp, "Unter", "x.jpg")}, {"pfad": os.path.join(tmp, "Unter", "y.jpg")},
                                  {"pfad": os.path.join(tmp, "Anders", "z.jpg")}]
    gui.gui_problemfotos.ProblemFenster.tageditor(_F())
    check("Ordner des ersten Fotos, nur dessen markierte Fotos vorausgewählt",
          aufrufe == [(os.path.join(tmp, "Unter"), [os.path.join(tmp, "Unter", "x.jpg"), os.path.join(tmp, "Unter", "y.jpg")])],
          aufrufe)
    import gui_tageditor as TE
    te = TE.TagEditorFenster.__new__(TE.TagEditorFenster)
    te.vorauswahl = {os.path.normcase(os.path.normpath(os.path.join(tmp, "Unter", "x.jpg")))}
    check("Tag-Editor übernimmt die Vorauswahl beim ersten Einlesen (Code)",
          "self._vorauswahl_jetzt, self.vorauswahl = getattr(self, \"vorauswahl\", set()), set()"
          in open(os.path.join(paket, "gui_tageditor.py"), encoding="utf-8").read())
    _root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v45_codepruefung.py
# ====================================================================================================
DATEIEN['test_v45_codepruefung.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 235: Befunde der tiefen Code-Prüfung (max) über die Schritte 210–234 – je Befund eine Prüfung.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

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
SP = sys.modules["ft_sprache"]                  # der Kern lädt ft_sprache frisch (CLAUDE.md, Schritt 229)
import ft_bildpruefung, ft_nacharbeiten, foto_backups

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def sprache(k):
    SP.SPRACHE = k
    SP.neu_laden()


def quelle(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


alt_sprache = SP.SPRACHE
try:
    print("1) Platzhalter {ersatz} wurde von text() verschluckt (Vergleichsübersicht gesperrt)")
    for k in ("de", "en", "es"):
        sprache(k)
        t = SP.text("kern", "vergleich_gesperrt", datei="a.csv", ausweich="b_2.csv")
        check(f"{k}: Datei und Ausweichdatei stehen im Text", "a.csv" in t and "b_2.csv" in t and "{" not in t, t)
    check("Kern übergibt ausweich=", "ausweich=ersatz" in quelle("Fotiqueta_kern.py"))

    print("2) Tausenderzeichen auch in Texten ohne Einzahl/Mehrzahl (Regel 3)")
    sprache("de")
    check("de: Problemfotos ansehen (1.234)", SP.text("haupt", "abschluss", "problemfotos", anzahl=1234).endswith("(1.234)"))
    sprache("en")
    check("en: View … (1,234)", SP.text("haupt", "abschluss", "problemfotos", anzahl=1234).endswith("(1,234)"))

    print("3) Einzahl/Mehrzahl ergänzt")
    sprache("en")
    check("en: 1 read error", "1 read error:" in SP.text("meldungen", "exiftool", "lesefehler", anzahl=1, beispiel="x"))
    check("en: 1 face in 1 photo", SP.text("kern", "suche", "gesichter_anzahl", anzahl=1) == "1 face"
          and SP.text("kern", "suche", "in_fotos", anzahl=1) == "1 photo")
    sprache("es")
    check("es: omitida / omitidas statt omitida(s)",
          SP.text("rechtschreibung", "weggelassen", anzahl=1) == " omitida"
          and SP.text("rechtschreibung", "weggelassen", anzahl=2) == " omitidas")

    print("4) Fehlertexte: angezeigt in der Programmsprache, gespeichert deutsch (CSV, Problemfotos)")
    sprache("en")
    t = SP.mit_deutsch("meldungen", "ki", "kein_json", text="'x'")
    check("Anzeige englisch, .de deutsch", str(t).startswith("No JSON") and t.de.startswith("Kein JSON"), (t, t.de))
    check("deutsch(Ausnahme) liefert die deutsche Fassung", SP.deutsch(ValueError(t)).startswith("Kein JSON"))
    check("+ verbindet beide Fassungen", (SP.Text("ExifTool: x") + t).de == "ExifTool: x" + t.de)
    check("unbekannte Ausnahme bleibt, wie sie ist", SP.deutsch(OSError("kaputt")) == "kaputt")
    q = quelle("Fotiqueta_kern.py")
    check("Kern speichert Fehler KI/Bild/Schreiben deutsch",
          'f"Fehler KI: {ft_sprache.deutsch(e)}"' in q and 'f"Fehler Bild: {ft_sprache.deutsch(e)}"' in q
          and 'f"Fehler Schreiben: {ft_sprache.deutsch(e)}"' in q)

    print("5) Liste „Bitte ansehen“ mit Farbe (Kennung)")
    sprache("de")
    zeilen = [{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Fehler KI: Kein JSON in Antwort: 'x'"},
              {"Ordner": "U", "Dateiname": "b.jpg", "Status": "Übersprungen (zu wenige KI-Tags: 1, mindestens 3)"}]
    liste = ft_bildpruefung.liste_zum_ansehen(zeilen, mit_stufe=True)
    check("Fehler rot, Übersprungen orange", [s for _, s in liste] == ["fehler", "warnung"], liste)
    check("ohne mit_stufe weiter nur Texte", ft_bildpruefung.liste_zum_ansehen(zeilen) == [t for t, _ in liste])
    q = quelle("Fotiqueta_kern.py")
    check("Schutzliste aus / Ortsdaten / Gesichter- und Tiersuche mit Kennung",
          '_kt_text("start", "schutzliste_aus"), stufe="warnung"' in q and 'art="ortsdaten", stufe=' in q
          and 'was="gesichter_suchen", teil="start"' in q and 'was="tiere_suchen", teil="start"' in q)
    rest = [d for d in ("ft_problemfotos.py", "ft_sicherung.py", "ft_bibliotheken.py", "ft_tageditor.py",
                        "ft_gesichter.py", "ft_tiere.py") if 'print(f"[Hinweis]' in quelle(d) or "[Geschrieben]" in quelle(d)
            or "[Fehler Schreiben]" in quelle(d) or "[Namen geschrieben]" in quelle(d)]
    check("keine deutschen [Hinweis]-/Schreibzeilen mehr im Code", not rest, rest)

    print("6) Anzeige in der Programmsprache: Nacharbeiten-Grund, Datum unter „Sicherungen“")
    sprache("en")
    check("Grund „kein Aufnahmedatum“ übersetzt",
          ft_nacharbeiten.grund_anzeige({"grund": "kein Aufnahmedatum", "art": "ohne_datum"}) != "kein Aufnahmedatum")
    g = ft_nacharbeiten.grund_anzeige({"grund": "Kopie (Original IMG_1.jpg wird nicht umbenannt)", "art": "kopie"})
    check("Kopie mit Original-Namen übersetzt", "IMG_1.jpg" in g and "wird" not in g, g)
    check("Unbekannter Grund bleibt", ft_nacharbeiten.grund_anzeige({"grund": "etwas", "art": ""}) == "etwas")
    check("Datum en: 30/11/2026 20:05", foto_backups.lauf_zeit_text("2026-11-30_20-05-09") == "30/11/2026 20:05")
    sprache("de")
    check("Datum de: 30.11.2026 20:05", foto_backups.lauf_zeit_text("2026-11-30_20-05-09") == "30.11.2026 20:05")

    print("7) Abschlussfenster: Fehler nach Art getrennt")
    foto_backups.wiederherstellen([{"original": "", "sicherung": "x.jpg"}], leise=True)
    check("Foto ohne Original zählt als Fotofehler", foto_backups.LETZTE_FEHLER == {"fotos": 1, "protokoll": 0, "laeufe": 0},
          foto_backups.LETZTE_FEHLER)
    q = quelle("gui_seite_sicherungen.py")
    check("Fenster nennt KI-Protokolle und blockierte Läufe eigens",
          'A("protokoll_nicht"' in q and 'A("laeufe_blockiert"' in q)

    print("8) Erststart überschreibt keine vorhandene Einstellungsdatei")
    tmp = tempfile.mkdtemp()
    pfad = os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json")

    def frage(vorschlag):                          # während der Dialog offen ist, speichert ein anderer Start
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "w", encoding="utf-8") as f:
            json.dump({"SPRACHE": "de", "BILD_ORDNER": "X:\\Fotos"}, f)
        return "en"
    SP.erststart(pfad, frage)
    with open(pfad, encoding="utf-8") as f:
        check("volle Einstellungen bleiben erhalten", json.load(f).get("BILD_ORDNER") == "X:\\Fotos")

    print("9) Oberfläche: Tag-Editor, Sprache beim Zurücksetzen, Fenstersuche")
    q = quelle("gui_haupt.py")
    check("offener Tag-Editor übernimmt Ordner/Auswahl", "f.zeige_ordner(ordner, auswahl)" in q)
    check("Zurücksetzen und Laden behalten die gewählte Sprache",
          q.count('["SPRACHE"] = self.vars["SPRACHE"].get()') == 2)
    q = quelle("Fotiqueta.py")
    check("zweiter Start sucht den Titel aller Sprachen", "fenstertitel_aller_sprachen()" in q)
    try:
        import tkinter as tk
        r = tk.Tk(); r.withdraw()
    except Exception as e:
        r = None
        print(f"  (Fenster-Teil übersprungen: {e})")
    if r is not None:
        gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
        gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
        titel = gui.fenstertitel_aller_sprachen()
        check("Titel in de, en und es", len(titel) >= 3 and all(t.startswith("Fotiqueta – ") for t in titel), titel)
        TE = sys.modules["gui_tageditor"]
        te = TE.TagEditorFenster.__new__(TE.TagEditorFenster)
        a, b = os.path.join(tmp, "a.jpg"), os.path.join(tmp, "b.jpg")
        te.fotos, te.liest, te.auswahl, te.aenderung = {a: {}, b: {}}, False, {a}, {}
        gerufen = []
        te.auswahl_geaendert = lambda: gerufen.append("auswahl")
        te.zeige_ordner(tmp, [b])
        check("gleicher Ordner: nur die Auswahl wechselt", te.auswahl == {b} and gerufen == ["auswahl"], te.auswahl)

        class _Baum:
            def get_children(self, *a): return ()
            def delete(self, *a): gerufen.append("delete")
        te.baum, te.start = _Baum(), tmp
        te.baum_fuellen = lambda: gerufen.append("baum")
        te.verwerfen_fragen = lambda: True
        anders = os.path.join(tmp, "anders")
        te.zeige_ordner(anders, [os.path.join(anders, "c.jpg")])
        check("anderer Ordner: Baum neu, Vorauswahl gesetzt",
              te.start == os.path.normpath(anders) and "baum" in gerufen
              and te.vorauswahl == {os.path.normcase(os.path.normpath(os.path.join(anders, "c.jpg")))}, te.vorauswahl)
        r.destroy()
finally:
    sprache(alt_sprache)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v46_tagsprache.py
# ====================================================================================================
DATEIEN['test_v46_tagsprache.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 236 (Mehrsprachigkeit Phase 4, Grundgerüst): Sprache der Tags (TAG_SPRACHE, getrennt von der
# Programmsprache), Inhaltsdaten in inhalt\<kürzel>\*.json, Bibliotheken je Sprache in BIBLIOTHEK_ORDNER\<kürzel> mit
# Dateinamen IN der Sprache, einmaliger Umzug der alten Bibliotheken nach „de“ (mit Sicherung).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, re, json, zipfile, tempfile, importlib.util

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
IN = sys.modules["ft_inhalt"]
SP = sys.modules["ft_sprache"]
B = sys.modules["ft_bibliotheken"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def schluessel(d, pfad=()):
    """Alle Wege zu Blättern (Texte/Listen) eines JSON-Inhalts."""
    if isinstance(d, dict):
        for k, v in d.items():
            yield from schluessel(v, pfad + (k,))
    else:
        yield pfad


SPRACHEN = ("de", "en", "es")
ft.TAG_SPRACHE = "de"

print("1) Inhaltssprachen und ihre Dateien")
check("Drei Tag-Sprachen: de, en, es (Nutzer 30.11.2026: „JA definitiv“)", IN.verfuegbar() == list(SPRACHEN), IN.verfuegbar())
check("Namen in der Sprache selbst", dict(IN.namen()) == {"de": "Deutsch", "en": "English", "es": "Español"}, IN.namen())
check("Vorgabe Deutsch", ft.TAG_SPRACHE == "de" and IN.sprache() == "de")
ft.TAG_SPRACHE = "xx"
check("Unbekannte Tag-Sprache: Deutsch", IN.sprache() == "de")
ft.TAG_SPRACHE = "de"
check("Getrennt von der Programmsprache (eigener Ordner „inhalt“, eigene Einstellung)",
      os.path.basename(IN.INHALT_ORDNER) == "inhalt" and IN.INHALT_ORDNER != SP.SPRACH_ORDNER)
for bereich in sorted(n[:-5] for n in os.listdir(os.path.join(IN.INHALT_ORDNER, "de")) if n.endswith(".json")):
    de = IN.laden("de", bereich)
    for k in ("en", "es"):
        andere = IN.laden(k, bereich)
        # Schritt 240: listen.json hat je Sprache eigene Einträge - dort zählen nur die Listen selbst
        _sk = (lambda d: sorted(d)) if bereich == "listen" else (lambda d: sorted(schluessel(d)))
        check(f"{k}/{bereich}.json: gleiche Schlüssel wie Deutsch", andere is not None and _sk(andere) == _sk(de),
              set(_sk(de)) ^ set(_sk(andere or {})))
        fehlt = []
        for p in schluessel(de):
            a, b = IN.eintrag(bereich, *p, sprache="de"), IN.eintrag(bereich, *p, sprache=k)
            if sorted(re.findall(r"\{(\w+)\}", json.dumps(a))) != sorted(re.findall(r"\{(\w+)\}", json.dumps(b))):
                fehlt.append(p)
        check(f"{k}/{bereich}.json: gleiche Platzhalter", not fehlt, fehlt)
for k in SPRACHEN:
    namen = [B.bibliothek_dateiname(a, k) for a in B.ARTEN + ("ki_regeln",)]
    check(f"{k}: sieben verschiedene Dateinamen, ohne Akzente, .txt", len(set(namen)) == 7
          and all(re.fullmatch(r"[A-Za-z_]+\.txt", n) for n in namen), namen)
    check(f"{k}: jede Datei wird an ihrem Namensanfang richtig erkannt",
          all(B.bibliothek_art(B.bibliothek_dateiname(a, k), k) == ("synonyme" if a == "marken" else a)
              for a in B.ARTEN + ("ki_regeln",)),
          [(a, B.bibliothek_art(B.bibliothek_dateiname(a, k), k)) for a in B.ARTEN + ("ki_regeln",)])
    check(f"{k}: „Bibliothek-Stand:“ (technische Kennung) unverändert im Kopf der KI-Regeln",
          "Bibliothek-Stand: {stand}" in IN.eintrag("bibliotheken", "ki_regeln_kopf", sprache=k))
check("Namen wie vereinbart (Nutzer 30.11.2026: „so einplanen“)",
      [B.bibliothek_dateiname("unerwuenscht", k) for k in SPRACHEN]
      == ["Unerwuenschte_Tags.txt", "Unwanted_Tags.txt", "Etiquetas_no_deseadas.txt"]
      and B.bibliothek_dateiname("ki_regeln", "es") == "Reglas_IA.txt"
      and B.bibliothek_dateiname("geschuetzt", "en") == "Protected_Tags.txt")
check("Zusatzdateien: Art am Namensanfang der Sprache",
      B.bibliothek_art("Etiquetas_no_deseadas_Pesca.txt", "es") == "unerwuenscht"
      and B.bibliothek_art("Unwanted_Fishing.txt", "en") == "unerwuenscht"
      and B.bibliothek_art("KI_Regeln_Englisch.txt", "de") == "ki_regeln"
      and B.bibliothek_art("Sinonimos_propios_2.txt", "es") == "eigene"
      and B.bibliothek_art("Sinonimos_Pesca.txt", "es") == "synonyme")

print("2) Umzug der alten Bibliotheken (bis V26.11.30 direkt im Ordner) nach „de“")
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken"); os.makedirs(bib)
_st = f"# Bibliothek-Stand: {B.BIBLIOTHEK_STAND}\n"          # aktueller Stand: nichts wird ergänzt
alt = {"Synonyme_Deutsch.txt": _st + "waller = Wels\n",
       "Unerwuenschte_Tags_Deutsch.txt": _st + "kescher\n",
       "KI_Regeln_Deutsch.txt": _st + "Meine Regel.\n",
       "Geschuetzte_Tags.txt": "Firmenfeier\n", "Eigene_Synonyme.txt": "rotauge = Rotauge\n",
       "Unerwuenschte_Tags_Angeln.txt": "blinker\n"}
for n, t in alt.items():
    open(os.path.join(bib, n), "w", encoding="utf-8").write(t)
gemeldet = []
_alt_zeile = sys.modules["ft_ausgabe"].zeile
sys.modules["ft_ausgabe"].zeile = lambda text, **k: gemeldet.append((text, k))
try:
    syn, unerw, info = ft.lade_bibliotheken(bib)
finally:
    sys.modules["ft_ausgabe"].zeile = _alt_zeile
de = os.path.join(bib, "de")
check("Alle Dateien liegen jetzt in „de“, „_Deutsch“ fällt weg, eigene Zusatzdatei wandert mit",
      {"Synonyme.txt", "Unerwuenschte_Tags.txt", "KI_Regeln.txt", "Geschuetzte_Tags.txt", "Eigene_Synonyme.txt",
       "Unerwuenschte_Tags_Angeln.txt"} <= set(os.listdir(de))
      and not [n for n in os.listdir(bib) if n.endswith(".txt")], (os.listdir(bib), os.listdir(de)))
sich = [n for n in os.listdir(bib) if n.startswith("Sicherung_vor_Sprachordnern_") and n.endswith(".zip")]
with zipfile.ZipFile(os.path.join(bib, sich[0])) as z:
    check("Vorher gesichert (Regel 7): ZIP mit allen alten Dateien, Inhalt gleich", len(sich) == 1
          and all(z.read(n).decode("utf-8").replace("\r\n", "\n") == t for n, t in alt.items()), sich)
check("Inhalte gelten weiter (Synonym, unerwünscht, Zusatzdatei, Regel, Schutzliste, eigene Synonyme)",
      syn.get("waller") == "Wels" and {"kescher", "blinker"} <= unerw and info["regeln"] == ["Meine Regel."]
      and ft.geschuetzte_tags() == {"firmenfeier"} and ft.eigene_synonyme().get("rotauge") == "Rotauge",
      (info["regeln"], ft.geschuetzte_tags()))
check("Hinweis im Protokoll (Anzahl, Ordner, Sicherung)", len(gemeldet) == 1 and de in gemeldet[0][0]
      and sich[0] in gemeldet[0][0] and SP.zahl(6) in gemeldet[0][0], gemeldet)
ft.lade_bibliotheken(bib)
check("Zweites Laden: kein zweiter Umzug, keine zweite Sicherung",
      len([n for n in os.listdir(bib) if n.endswith(".zip")]) == 1)
# alte Export-Datei importiert, „de“ gibt es schon: die importierte Datei gilt, die alte steht in der Sicherung
open(os.path.join(bib, "Eigene_Synonyme.txt"), "w", encoding="utf-8").write("barbe = Barbe\n")
open(os.path.join(bib, "Synonyme.txt"), "w", encoding="utf-8").write("a = B\n")
open(os.path.join(bib, "Synonyme_Deutsch.txt"), "w", encoding="utf-8").write("c = D\n")
ft.lade_bibliotheken(bib)
check("Nachzügler (Import einer alten Umzugs-ZIP): ersetzen die Datei in „de“",
      "barbe = Barbe" in open(os.path.join(de, "Eigene_Synonyme.txt"), encoding="utf-8").read()
      and ft.eigene_synonyme().get("barbe") == "Barbe")
check("Gleicher Zielname zweimal („Synonyme.txt“ + „Synonyme_Deutsch.txt“): nichts wird überschrieben",
      "a = B" in open(os.path.join(de, "Synonyme.txt"), encoding="utf-8").read()
      and "c = D" in open(os.path.join(de, "Synonyme_Deutsch.txt"), encoding="utf-8").read()
      and ft.synonyme().get("a") == "B" and ft.synonyme().get("c") == "D")
with zipfile.ZipFile(os.path.join(bib, sorted(n for n in os.listdir(bib) if n.endswith(".zip"))[-1])) as z:
    check("Die zweite Sicherung enthält auch den Ordner „de“ vorher", "de/Eigene_Synonyme.txt" in z.namelist()
          and "rotauge" in z.read("de/Eigene_Synonyme.txt").decode("utf-8"), z.namelist())

print("3) Deutsche Bibliotheken wie bisher (gleicher Inhalt und Kopf)")
neu = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
syn, unerw, info = ft.lade_bibliotheken(neu)
check("Neuer Nutzer: alles in „de“, eingebaute Listen und Regeln", sorted(info["dateien"]) == sorted(
      B.bibliothek_dateiname(a, "de") for a in B.ARTEN + ("ki_regeln",))
      and syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN} and info["regeln"] == ft.EINGEBAUTE_KI_REGELN
      and info["ordner"] == os.path.join(neu, "de") and os.listdir(neu) == ["de"], info["dateien"])
kopf = open(os.path.join(neu, "de", "Synonyme.txt"), encoding="utf-8").read().splitlines()[:7]
check("Kopf der Synonyme wortgleich wie bis V26.11.30", kopf == [
    "# Fotiqueta Bibliothek: Synonyme (Deutsch): Mehrzahl, Englisch, gleiche Bedeutung -> ein Begriff",
    f"# Bibliothek-Stand: {ft.BIBLIOTHEK_STAND}",
    "# Eine Zeile pro Eintrag: alt = neu. Groß-/Kleinschreibung links ist egal.",
    "# Abschalten: ein # davor setzen (nicht löschen) - dann wird der Eintrag bei Updates nicht wieder ergänzt.",
    "# Neue Programmversionen ergänzen hier nur FEHLENDE Einträge; eigene Änderungen bleiben.",
    "# Weitere Bibliotheken: einfach eine weitere .txt-Datei in diesen Ordner legen.", ""], kopf)
kopf = open(os.path.join(neu, "de", "Geschuetzte_Tags.txt"), encoding="utf-8").read().splitlines()[2:4]
check("Kopf der Schutzliste wie bisher", kopf == ["# Eine Zeile pro Eintrag (ein Tag). Groß-/Kleinschreibung links ist egal.",
                                                 "# Ein # davor schaltet einen Eintrag ab, ohne ihn zu löschen."], kopf)

print("4) Andere Tag-Sprache: eigener Ordner, eigene Namen, keine deutschen Listen")
ft.TAG_SPRACHE = "es"
syn, unerw, info = ft.lade_bibliotheken(neu)
es = os.path.join(neu, "es")
check("Ordner „es“ mit spanischen Dateinamen", sorted(os.listdir(es)) == sorted(
      B.bibliothek_dateiname(a, "es") for a in B.ARTEN + ("ki_regeln",)) and info["ordner"] == es, os.listdir(es))
check("Spanische Synonyme + Marken, spanische unerwünschte Wörter (240) und KI-Regeln (237)",
      syn == {**IN.liste("synonyme", "es"), **IN.liste("marken", "es")} and unerw == IN.liste("unerwuenscht", "es")
      and info["regeln"] == IN.eingebaute_regeln("es")
      and info["regeln"][0].startswith("Etiqueta solo"), (len(syn), len(unerw), info["regeln"][:1]))
check("Es gilt NUR der Ordner der Tag-Sprache (deutsche Bibliothek wirkt nicht)",
      "welpe" not in ft.synonyme() and "draußen" not in B.BIBLIOTHEK_UNERWUENSCHT)
txt = open(os.path.join(es, "Etiquetas_protegidas.txt"), encoding="utf-8").read()
check("Kopf auf Spanisch, Stand-Kennung technisch", txt.startswith("# Biblioteca de Fotiqueta: Etiquetas protegidas")
      and f"# Bibliothek-Stand: {ft.BIBLIOTHEK_STAND}" in txt and "Un # delante" in txt, txt[:200])
check("Schutz setzen schreibt in „Etiquetas_protegidas.txt“", B.setze_schutz(neu, "Boda")
      and "Boda" in open(os.path.join(es, "Etiquetas_protegidas.txt"), encoding="utf-8").read()
      and ft.geschuetzte_tags() == {"boda"})
check("Schutz aufheben: Vermerk auf Spanisch", B.setze_schutz(neu, "Boda", False)
      and "(protección quitada el " in open(os.path.join(es, "Etiquetas_protegidas.txt"), encoding="utf-8").read())
n, _ = B.uebernimm_eigene_synonyme(neu, {"perro": "Perro"})
check("Eigene Synonyme gehen in „Sinonimos_propios.txt“ (Vermerk auf Spanisch)", n == 1
      and "--- tomado de la ventana del programa el " in open(os.path.join(es, "Sinonimos_propios.txt"),
                                                            encoding="utf-8").read())
check("Programmtexte nennen den Dateinamen der Tag-Sprache ({bib_…})",
      "Palabras_conocidas.txt" in SP.text("rechtschreibung", "unbekannt", anzahl=2, liste="a", weggelassen="")
      and "{bib_" not in SP.text("einstellungen", "felder", "UNERWUENSCHTE_TAGS", "hinweis"))
ft.TAG_SPRACHE = "en"
check("… und in Englisch", "Known_Words.txt" in SP.text("rechtschreibung", "unbekannt", anzahl=1, liste="a",
                                                         weggelassen=""))
ft.TAG_SPRACHE = "de"
check("Zurück auf Deutsch: deutsche Bibliotheken wieder wirksam, „es“ bleibt liegen",
      ft.lade_bibliotheken(neu)[0].get("welpe") == "Hund" and os.path.isdir(es)
      and "Bekannte_Woerter.txt" in SP.text("rechtschreibung", "unbekannt", anzahl=1, liste="a", weggelassen=""))
ft.lade_bibliotheken("")

print("5) Einstellung TAG_SPRACHE")
ft.TAG_SPRACHE = "de"
pf = os.path.join(tempfile.mkdtemp(), "gui_einstellungen.json")
json.dump({"TAG_SPRACHE": "es"}, open(pf, "w", encoding="utf-8"))
check("Beim Laden des Kerns aus den Einstellungen gelesen", IN.waehle_aus_einstellungen(pf) == "es" and ft.TAG_SPRACHE == "es")
json.dump({"TAG_SPRACHE": "xx"}, open(pf, "w", encoding="utf-8"))
check("Unbekannte Sprache: bisherige bleibt", IN.waehle_aus_einstellungen(pf) == "es")
ft.TAG_SPRACHE = "de"
src = open(SKRIPT, encoding="utf-8").read()
check("Kern liest sie gleich nach den Einstellungen (vor den übrigen Modulen)",
      src.index("ft_inhalt.waehle_aus_einstellungen()") < src.index("import ft_bibliotheken")
      and "'ft_inhalt'" in src)
bat = open(os.path.join(paket, "EXE_erstellen.bat"), encoding="utf-8").read()
check("EXE-Bau nimmt den Ordner „inhalt“ mit und prüft ft_inhalt.py",
      '--add-data "%CD%\\inhalt;inhalt"' in bat and " inhalt) do " in bat and "inhalt\\de\\bibliotheken.json" in bat)

try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

print("6) Oberfläche: Auswahl „Sprache der Tags“ (seit Schritt 250 in der Reiterzeile)")
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
GE = gui.gui_einstellungen
check("Feld TAG_SPRACHE mit Beschriftung und Hinweis", "TAG_SPRACHE" in GE.BESCHRIFTUNG
      and GE.BESCHRIFTUNG["TAG_SPRACHE"] == SP.text("einstellungen", "felder", "TAG_SPRACHE", "text"))
check("Eigene Wahl - nie durch eine neue Programm-Vorgabe ersetzt", "TAG_SPRACHE" in GE.VORGABEN_PERSOENLICH)
w = dict(GE.STANDARD, BILD_ORDNER=tempfile.mkdtemp(), TAG_SPRACHE="xx")
check("Ungültige Tag-Sprache wird Deutsch", GE.uebernehme_einstellungen(w) == [] and ft.TAG_SPRACHE == "de")
w["TAG_SPRACHE"] = "en"
check("Gültige wird übernommen", GE.uebernehme_einstellungen(w) == [] and ft.TAG_SPRACHE == "en")
ft.TAG_SPRACHE = "de"
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(a[1] if len(a) > 1 else "")
alt_bib = ft.BIBLIOTHEK_ORDNER
ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
try:
    pfw = os.path.join(tempfile.mkdtemp(), "gui.json")
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pfw)
    check("Auswahl zeigt die Sprachen in ihrer eigenen Schreibweise, gewählt: Deutsch",
          tuple(app.tag_sprache_box.cget("values")) == ("Deutsch", "English", "Español")
          and app.tag_sprache_box.get() == "Deutsch" and app.vars["TAG_SPRACHE"].get() == "de")
    # Schritt 250: steht jetzt rechts in der Reiterzeile von „Fotos taggen“ (vorher im Unterreiter „KI & Kontext“)
    check("Steht in der Reiterzeile von „Fotos taggen“", app.tag_sprache_box.master.master is app.unter_tabs["ki"].master)
    app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
    gespeichert = json.load(open(pfw, encoding="utf-8"))
    check("Wahl wirkt sofort und wird gespeichert (Kürzel)", ft.TAG_SPRACHE == "es" and gespeichert.get("TAG_SPRACHE") == "es",
          gespeichert.get("TAG_SPRACHE"))
    check("Hinweis nennt Sprache und ihren Bibliotheksordner",
          meldungen and "Español" in meldungen[-1] and os.path.join(ft.BIBLIOTHEK_ORDNER, "es") in meldungen[-1], meldungen)
    check("Bibliotheken der neuen Sprache angelegt", os.path.isfile(os.path.join(ft.BIBLIOTHEK_ORDNER, "es", "Reglas_IA.txt")))
    check("Programmsprache bleibt unverändert", SP.SPRACHE == "de" and app.vars["SPRACHE"].get() == "de")
    fenster.destroy()
finally:
    ft.BIBLIOTHEK_ORDNER = alt_bib
    ft.TAG_SPRACHE = "de"
    ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v47_ki_anfrage.py
# ====================================================================================================
DATEIEN['test_v47_ki_anfrage.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 237 (Mehrsprachigkeit Phase 4): Anfrage an die KI und eingebaute KI-Regeln in der Sprache der Tags
# (inhalt\<kürzel>\anfrage.json). Deutsch bleibt Wort für Wort wie bisher.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
IN = sys.modules["ft_inhalt"]
OA = sys.modules["ft_ordnerangaben"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")
ft.PROMPT_REGELN = []
ft.TAG_ANZAHL = "4-6"

print("1) Deutsch: Anfrage wortgleich wie bis Schritt 236")
ALT_GRUND = (
    "Analysiere dieses Bild für die Verschlagwortung einer Fotosammlung. "
    "Antworte ausschließlich als gültiges JSON ohne Markdown. "
    "'beschreibung': ein kurzer, sachlicher deutscher Satz zum sichtbaren Bildinhalt - nur, was zu sehen ist; "
    "keine Bemerkungen darüber, was im Bild fehlt oder nicht zu sehen ist, und keine Angaben zum Foto selbst "
    "(Format, Aufnahme). "
    "'tags': 4-6 deutsche Stichwörter (Hauptmotiv, Objekte, Tiere, Umgebung), das Wichtigste zuerst, "
    "je 1-2 Wörter, Substantive und Eigennamen großgeschrieben, keine Verben. "
    "Keine allgemeinen Tags wie 'Bild' oder 'Foto'.")
ALT_KAT = ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag", "Natur", "Landschaft", "Tiere", "Pflanzen",
           "Essen", "Trinken", "Architektur", "Technik", "Fahrzeug", "Sport", "Dokument", "Alltag"]
check("Hauptkategorien unverändert (jetzt aus inhalt\\de\\anfrage.json)", ft.HAUPTKATEGORIEN == ALT_KAT, ft.HAUPTKATEGORIEN)
check("8 eingebaute Regeln, erste und Tierarten-Regel wie bisher", len(ft.EINGEBAUTE_KI_REGELN) == 8
      and ft.EINGEBAUTE_KI_REGELN[0] == "Tagge nur, was im Bild eindeutig zu sehen ist. Im Zweifel weglassen."
      and any(r.startswith("Tierarten nur nennen") for r in ft.EINGEBAUTE_KI_REGELN))
erwartet = (ALT_GRUND + " Regeln: " + " ".join(f"({i}) {r}" for i, r in enumerate(ft.EINGEBAUTE_KI_REGELN, 1))
            + f" Falls eindeutig passend, nimm 1-2 Oberbegriffe aus dieser Liste: {', '.join(ALT_KAT)}."
            + " Diese Schlagwörter gibt es schon in der Sammlung. Passt einer davon zum Bild, verwende genau diese "
              "Schreibweise - übernimm aber keinen Begriff, nur weil er in der Liste steht: Wels, Boot.")
check("Ganze Anfrage zeichengleich", ft.baue_prompt(["Wels", "Boot"]) == erwartet, ft.baue_prompt(["Wels", "Boot"])[:200])
meta = {"DateTimeOriginal": "2020:02:16 17:57:34"}
check("Uhrzeit wie bisher („16.02.2020, 17:57 Uhr“), Stunde 17",
      ft.aufnahmezeit_text(meta) == "16.02.2020, 17:57 Uhr" and ft.aufnahmezeit_stunde(meta) == 17)
check("Nachfrage wie bisher", ft.nachfrage_prompt(ft.baue_prompt([])).endswith(
    " Wichtig: Nenne als Tags nur konkrete, im Bild sichtbare Dinge, Personengruppen, Tätigkeiten und den Ort - "
    "keine allgemeinen Oberbegriffe wie Familie, Freunde, Feier oder Ausflug.")
      and "Falls eindeutig passend" not in ft.nachfrage_prompt(ft.baue_prompt([])))
check("Ordner-Angaben wie bisher", OA.ordner_angaben_hinweis({"tags": ["Waller"], "ort": "Musterdorf"}).startswith(
    "\nLaut Fotograf ist auf diesen Fotos zu sehen bzw. gehört dazu: Waller. Verwende diese Begriffe, wo sie zum Bild "
    "passen, auch in der Beschreibung."), OA.ordner_angaben_hinweis({"tags": ["Waller"], "ort": "Musterdorf"}))

print("2) Alle Sprachen gleich aufgebaut")
for k in ("de", "en", "es"):
    grund = IN.anfrage("grund", tag_anzahl="4-6") if k == ft.TAG_SPRACHE else IN.text("anfrage", "grund", sprache=k,
                                                                                          tag_anzahl="4-6")
    check(f"{k}: Feldnamen der JSON-Antwort bleiben 'beschreibung' und 'tags'",
          "'beschreibung':" in grund and "'tags': 4-6 " in grund, grund[:160])
    # Schritt 244: en/es eine Regel mehr („mehrteilige Begriffe mit Leerzeichen“)
    check(f"{k}: 8 (de) bzw. 9 Regeln, 18 Hauptkategorien", len(IN.eingebaute_regeln(k)) == (8 if k == "de" else 9)
          and len(IN.eintrag("anfrage", "hauptkategorien", sprache=k)) == 18)

print("3) Spanisch: ganze Anfrage auf Spanisch")
ft.TAG_SPRACHE = "es"
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
_, _, info = ft.lade_bibliotheken(bib)
p = ft.baue_prompt(["Barco"])
check("Grundtext, Regeln aus „Reglas_IA.txt“, spanische Hauptkategorien, Vokabular",
      p.startswith("Analiza esta imagen") and " Reglas: (1) Etiqueta solo lo que se ve" in p
      and "Familia, Amigos, Vacaciones" in p and p.endswith(": Barco.") and info["regel_dateien"] == ["Reglas_IA.txt"], p[:300])
check("Kein deutscher Satz mehr in der Anfrage", not any(w in p for w in ("Analysiere", "Regeln:", "Tagge", "Familie",
                                                                          "Schlagwörter", "deutsch")), p)
check("Uhrzeit spanisch, Stunde trotzdem erkannt", ft.aufnahmezeit_text(meta) == "16/02/2020, 17:57"
      and ft.aufnahmezeit_stunde(meta) == 17 and "Momento de la toma según la cámara: 16/02/2020, 17:57 (hora local)"
      in ft.aufnahmezeit_hinweis(meta))
ft.BILD_ORDNER = os.path.join(tempfile.mkdtemp(), "Fotos"); ft.ORDNERNAME_AN_KI = True
_h = ft.ordner_hinweis(os.path.join(ft.BILD_ORDNER, "Boda_Ana", "x.jpg"))
check("Ordnername-Hinweis spanisch", _h.startswith(" La foto está en la carpeta \"Boda Ana\""), _h)
check("Nachfrage spanisch, ohne Kategorien-Satz", ft.nachfrage_prompt(p).endswith(
    "ningún término general como familia, amigos, fiesta o excursión.") and "Familia, Amigos" not in ft.nachfrage_prompt(p))
check("Ordner-Angaben spanisch", "Según el fotógrafo" in OA.ordner_angaben_hinweis({"tags": ["Siluro"]})
      and "Lugar de la toma según el fotógrafo" in OA.ordner_angaben_hinweis({"tags": [], "ort": "Musterdorf"}))
ft.VORHANDENE_TAGS_ALS_KONTEXT = True; ft.ALLE_TAGS_ERSETZEN = False
check("Kontext-Hinweis spanisch", ft.kontext_hinweis({"Subject": ["Pesca"]}, []).startswith(
    " Palabras clave existentes de esta imagen"), ft.kontext_hinweis({"Subject": ["Pesca"]}, []))
check("Hauptkategorien auch beim Auszählen/Bereinigen spanisch", ft.ft_inhalt.hauptkategorien()[:2] == ["Familia", "Amigos"]
      if hasattr(ft, "ft_inhalt") else IN.hauptkategorien()[:2] == ["Familia", "Amigos"])
alt = list(ft.HAUPTKATEGORIEN)
ft.HAUPTKATEGORIEN = ["Pesca", "Barcos"]
check("Selbst geänderte Hauptkategorien gelten in jeder Sprache", IN.hauptkategorien() == ["Pesca", "Barcos"]
      and "lista: Pesca, Barcos." in ft.baue_prompt([]))
ft.HAUPTKATEGORIEN = []
check("Leere Liste: kein Kategorien-Satz", IN.hauptkategorien() == [] and "lista:" not in ft.baue_prompt([]))
ft.HAUPTKATEGORIEN = alt

print("4) Englisch")
ft.TAG_SPRACHE = "en"
_, _, info = ft.lade_bibliotheken(bib)
p = ft.baue_prompt([])
check("Englische Anfrage mit „AI_Rules.txt“ und englischen Kategorien", p.startswith("Analyse this picture")
      and " Rules: (1) Tag only what is clearly visible" in p and "Family, Friends, Holiday" in p
      and info["regel_dateien"] == ["AI_Rules.txt"], p[:200])
check("Uhrzeit englisch", ft.aufnahmezeit_text(meta) == "2020-02-16, 17:57" and ft.aufnahmezeit_stunde(meta) == 17)

print("5) Bestehende Regel-Datei einer Sprache bekommt die eingebauten Regeln (Stand)")
es = os.path.join(bib, "es", "Reglas_IA.txt")
open(es, "w", encoding="utf-8").write("# Bibliothek-Stand: 0\nMi regla.\n")
ft.TAG_SPRACHE = "es"
_, _, info = ft.lade_bibliotheken(bib)
check("Eigene Regel bleibt, eingebaute kommen dazu", info["regeln"][0] == "Mi regla." and len(info["regeln"]) == 10
      and "añadido con la versión" in open(es, encoding="utf-8").read(), info["regeln"][:2])

ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v48_ort_rechtschreibung.py
# ====================================================================================================
DATEIEN['test_v48_ort_rechtschreibung.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 238 (Mehrsprachigkeit Phase 4): Ortsnamen von OpenStreetMap und Rechtschreibprüfung in der Sprache der Tags.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, importlib.util
from types import SimpleNamespace

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
ORT = sys.modules["ft_ort"]
RS = sys.modules["ft_rechtschreibung"]
SP = sys.modules["ft_sprache"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) OpenStreetMap: Ortsnamen in der Sprache der Tags")
NAMEN = {"de": ("Wien", "Österreich"), "en": ("Vienna", "Austria"), "es": ("Viena", "Austria")}
anfragen = []


def reverse(koord, language=None, exactly_one=True):
    anfragen.append(language)
    ort, land = NAMEN[language]
    return SimpleNamespace(raw={"address": {"city": ort, "state": ort, "country": land}})


alt_geo, alt_sleep = ORT.geolocator, ORT.time.sleep
ORT.geolocator = SimpleNamespace(reverse=reverse)
ORT.time.sleep = lambda s: None
try:
    ORT.geo_cache.clear(); ORT.geo_abgeschaltet = False; ORT.geo_fehler_folge = 0
    erg = {}
    for k in ("de", "en", "es"):
        ft.TAG_SPRACHE = k
        erg[k] = ORT.ermittle_ortsdaten(48.2082, 16.3738)
    check("Anfrage je Tag-Sprache (de, en, es)", anfragen == ["de", "en", "es"], anfragen)
    check("Ortsnamen in der Sprache: Wien / Vienna / Viena", [erg[k]["ort"] for k in ("de", "en", "es")]
          == ["Wien", "Vienna", "Viena"] and erg["es"]["land"] == "Austria", erg)
    ft.TAG_SPRACHE = "en"
    check("Zwischenspeicher je Sprache (gleicher Ort, gleiche Sprache: keine neue Anfrage)",
          ORT.ermittle_ortsdaten(48.2082, 16.3738)["ort"] == "Vienna" and len(anfragen) == 3, anfragen)
    ft.TAG_SPRACHE = "xx"
    check("Unbekannte Tag-Sprache: Deutsch", ORT.osm_sprache() == "de")
finally:
    ORT.geolocator, ORT.time.sleep = alt_geo, alt_sleep
    ORT.geo_cache.clear()
    ft.TAG_SPRACHE = "de"

print("2) Rechtschreibung: Wörterbuch der Tag-Sprache")
check("Wörterbücher je Sprache (erstes installiertes gilt)", RS.woerterbuecher("de")[0] == "de-DE"
      and RS.woerterbuecher("en")[0] == "en-US" and RS.woerterbuecher("es")[0] == "es-ES"
      and "es-MX" in RS.woerterbuecher("es"))
check("Kein festes „de-DE“ mehr in den Einstellungen", not hasattr(sys.modules["ft_einstellungen"], "RECHTSCHREIBUNG_SPRACHE"))
for k in ("de", "en", "es"):
    t = SP.eintrag("rechtschreibung", "nicht_installiert", sprache=k)
    check(f"{k}: Hinweis „nicht installiert“ nennt den Weg in Windows", "{sprache}" in t and "›" in t, t)

meldungen = []
alt_zeile = sys.modules["ft_ausgabe"].zeile
sys.modules["ft_ausgabe"].zeile = lambda text, **k: meldungen.append(text)
try:
    RS.VERFUEGBAR.clear(); RS._cache.clear()
    ft.RECHTSCHREIBPRUEFUNG = True; ft.UNBEKANNTE_TAGS_WEGLASSEN = False
    ergebnis = {}
    for k in ("de", "en", "es"):
        ft.TAG_SPRACHE = k
        ergebnis[k] = (RS.woerterbuch(), RS.ist_richtig({"de": "Hund", "en": "dog", "es": "perro"}[k]))
        RS.ist_richtig("zzzqqq")                                         # zweiter Aufruf: kein zweiter Hinweis
    for k in ("de", "en", "es"):
        code, richtig = ergebnis[k]
        if code:
            check(f"{k}: Wörterbuch {code} installiert - prüft in der Sprache", code in RS.woerterbuecher(k)
                  and richtig is True, ergebnis[k])
        else:
            check(f"{k}: Wörterbuch nicht installiert - keine Prüfung, kein Absturz",
                  richtig is None and RS.VERFUEGBAR[k] is False, ergebnis[k])
    fehlend = [k for k in ("de", "en", "es") if not ergebnis[k][0]]
    check("Hinweis genau einmal je fehlender Sprache", len(meldungen) == len(fehlend)
          and all(any(RS.woerterbuecher(k)[0] in m for m in meldungen) for k in fehlend), meldungen)
    check("Zwischenspeicher getrennt je Sprache", all(isinstance(s, tuple) and len(s) == 2 for s in RS._cache))
    # fehlendes Wörterbuch: Tags bleiben, wie sie sind
    ft.TAG_SPRACHE = "es"
    RS.VERFUEGBAR["es"] = False
    check("Ohne Wörterbuch bleiben die Tags unverändert, kein Hinweis in der CSV",
          RS.pruefe_tags(["Perro", "Pescdo"], "Un perro pescado") == (["Perro", "Pescdo"], ""))
    # mit (nachgestelltem) Wörterbuch: Korrektur über die Beschreibung wie im Deutschen
    alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
    RS.ist_richtig = lambda w: w.lower() in {"perro", "pescado"}
    RS.vorschlaege = lambda w, anzahl=5: ["Pescado"] if w.lower() == "pescdo" else []
    try:
        tags, hinweis = RS.pruefe_tags(["Perro", "Pescdo"], "Un perro y un pescado grande")
        check("Spanisch: eindeutiger Tippfehler korrigiert (Pescdo -> Pescado)", tags == ["Perro", "Pescado"]
              and hinweis == "Rechtschreibung: Pescdo -> Pescado", (tags, hinweis))
    finally:
        RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs
finally:
    sys.modules["ft_ausgabe"].zeile = alt_zeile
    ft.TAG_SPRACHE = "de"
    RS.VERFUEGBAR.clear(); RS._cache.clear()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v49_felder_je_sprache.py
# ====================================================================================================
DATEIEN['test_v49_felder_je_sprache.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 239 (Mehrsprachigkeit Phase 4, Nutzer 30.11.2026: „Ja, getrennt“): Hauptkategorien, eigene Synonyme,
# unerwünschte und geschützte Tags und eigene Regeln haben je Sprache der Tags einen eigenen Inhalt.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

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

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
GE = gui.gui_einstellungen
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.askyesno = lambda *a, **k: True
ft.TAG_SPRACHE = "de"

print("1) Schlüssel und Vorgaben")
check("Fünf Felder je Tag-Sprache (inkl. eigener Regeln)", set(GE.JE_TAG_SPRACHE) == {
    "HAUPTKATEGORIEN", "TAG_SYNONYME", "UNERWUENSCHTE_TAGS", "GESCHUETZTE_TAGS", "PROMPT_REGELN"})
check("Deutsch unter dem bisherigen Schlüssel, sonst „@en“/„@es“", GE.sprach_schluessel("TAG_SYNONYME", "de") == "TAG_SYNONYME"
      and GE.sprach_schluessel("TAG_SYNONYME", "es") == "TAG_SYNONYME@es")
check("Vorgaben: Hauptkategorien in der Sprache, eigene Listen leer",
      GE.STANDARD["HAUPTKATEGORIEN@es"].startswith("Familia, Amigos") and GE.STANDARD["HAUPTKATEGORIEN@en"].startswith(
          "Family, Friends") and GE.STANDARD["HAUPTKATEGORIEN"].startswith("Familie, Freunde")
      and GE.STANDARD["TAG_SYNONYME@es"] == "" and GE.STANDARD["PROMPT_REGELN@en"] == "")

print("2) Speichern, Laden, Übernehmen")
tmp = tempfile.mkdtemp()
pf = os.path.join(tmp, "gui_einstellungen.json")
w = dict(GE.STANDARD, BILD_ORDNER=tmp, TAG_SPRACHE="de", TAG_SYNONYME="waller = Wels",
         **{"TAG_SYNONYME@es": "siluro = Siluro", "UNERWUENSCHTE_TAGS@es": "cosa", "HAUPTKATEGORIEN@es": "Pesca, Barcos",
            "PROMPT_REGELN@es": "Mi regla."})
GE.speichere_einstellungen(w, pf)
datei = json.load(open(pf, encoding="utf-8"))
check("Datei: Deutsch unter dem alten Schlüssel, Spanisch mit „@es“", datei["TAG_SYNONYME"] == "waller = Wels"
      and datei["TAG_SYNONYME@es"] == "siluro = Siluro")
geladen = GE.lade_einstellungen(pf)
check("Laden liest alle Sprachen", geladen["TAG_SYNONYME@es"] == "siluro = Siluro"
      and geladen["HAUPTKATEGORIEN@es"] == "Pesca, Barcos" and geladen["TAG_SYNONYME"] == "waller = Wels")
alt = os.path.join(tmp, "alt.json")
json.dump({"TAG_SYNONYME": "a = B", "HAUPTKATEGORIEN": "Fische"}, open(alt, "w", encoding="utf-8"))
g2 = GE.lade_einstellungen(alt)
check("Alte Datei (ohne „@“): Deutsch bleibt, andere Sprachen mit Vorgabe", g2["TAG_SYNONYME"] == "a = B"
      and g2["HAUPTKATEGORIEN"] == "Fische" and g2["HAUPTKATEGORIEN@es"].startswith("Familia") and g2["TAG_SYNONYME@es"] == "")
check("Übernehmen mit Deutsch: deutsche Felder", GE.uebernehme_einstellungen(geladen) == []
      and ft.TAG_SYNONYME == {"waller": "Wels"} and ft.HAUPTKATEGORIEN[0] == "Familie" and ft.PROMPT_REGELN == [])
geladen["TAG_SPRACHE"] = "es"
check("Übernehmen mit Spanisch: spanische Felder", GE.uebernehme_einstellungen(geladen) == []
      and ft.TAG_SYNONYME == {"siluro": "Siluro"} and ft.HAUPTKATEGORIEN == ["Pesca", "Barcos"]
      and ft.UNERWUENSCHTE_TAGS == {"cosa"} and ft.PROMPT_REGELN == ["Mi regla."], (ft.TAG_SYNONYME, ft.HAUPTKATEGORIEN))
check("Wirksame Hauptkategorien = eigene spanische Liste", sys.modules["ft_inhalt"].hauptkategorien() == ["Pesca", "Barcos"])
ft.TAG_SPRACHE = "de"

print("3) Oberfläche: Felder wechseln mit der Sprache der Tags")
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)


def feld(k):
    v = app.vars[k]
    return v.get("1.0", "end").strip() if isinstance(v, tk.Text) else v.get()


check("Start mit Deutsch: deutsche Inhalte im Feld", feld("TAG_SYNONYME") == "waller = Wels"
      and feld("HAUPTKATEGORIEN").startswith("Familie"))
app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
check("Auf Spanisch umgeschaltet: spanische Inhalte", feld("TAG_SYNONYME") == "siluro = Siluro"
      and feld("HAUPTKATEGORIEN") == "Pesca, Barcos" and feld("PROMPT_REGELN") == "Mi regla."
      and feld("UNERWUENSCHTE_TAGS") == "cosa", (feld("TAG_SYNONYME"), feld("HAUPTKATEGORIEN")))
app.vars["GESCHUETZTE_TAGS"].delete("1.0", "end"); app.vars["GESCHUETZTE_TAGS"].insert("1.0", "Boda")
app.tag_sprache_box.set("English"); app.tag_sprache_gewaehlt()
check("Englisch: Vorgaben (englische Kategorien, leere eigene Listen)", feld("HAUPTKATEGORIEN").startswith("Family")
      and feld("TAG_SYNONYME") == "" and feld("GESCHUETZTE_TAGS") == "")
app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
check("Zurück auf Spanisch: eben Eingetipptes ist noch da", feld("GESCHUETZTE_TAGS") == "Boda")
app.tag_sprache_box.set("Deutsch"); app.tag_sprache_gewaehlt()
check("Zurück auf Deutsch: deutsche Inhalte unverändert", feld("TAG_SYNONYME") == "waller = Wels"
      and feld("GESCHUETZTE_TAGS") == "")
datei = json.load(open(pf, encoding="utf-8"))
check("Gespeichert: alle Sprachen in der Datei", datei["TAG_SPRACHE"] == "de" and datei["GESCHUETZTE_TAGS@es"] == "Boda"
      and datei["TAG_SYNONYME"] == "waller = Wels" and datei["HAUPTKATEGORIEN@en"].startswith("Family"), datei.get("GESCHUETZTE_TAGS@es"))
app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
check("Lauf übernimmt die Felder der gewählten Sprache", GE.uebernehme_einstellungen(app.werte()) == []
      and ft.GESCHUETZTE_TAGS == {"boda"} and ft.TAG_SYNONYME == {"siluro": "Siluro"})
app.standardwerte()
check("„Alle Einstellungen zurücksetzen“: Tag-Sprache bleibt, Felder mit Vorgabe der Sprache",
      app.vars["TAG_SPRACHE"].get() == "es" and feld("HAUPTKATEGORIEN").startswith("Familia")
      and feld("TAG_SYNONYME") == "" and ft.TAG_SPRACHE == "es")
fenster.destroy()

print("4) Neustart mit gespeicherter Tag-Sprache")
w2 = dict(GE.STANDARD, BILD_ORDNER=tmp, TAG_SPRACHE="es", TAG_SYNONYME="waller = Wels",
          **{"TAG_SYNONYME@es": "siluro = Siluro"})
pf2 = os.path.join(tmp, "g2.json")
GE.speichere_einstellungen(w2, pf2)
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf2)
check("Felder zeigen gleich die gespeicherte Tag-Sprache", feld("TAG_SYNONYME") == "siluro = Siluro"
      and app.werte()["TAG_SYNONYME"] == "waller = Wels" and app.werte()["TAG_SYNONYME@es"] == "siluro = Siluro")
fenster.destroy()
ft.TAG_SPRACHE = "de"
ft.TAG_SYNONYME = {}; ft.UNERWUENSCHTE_TAGS = set(); ft.GESCHUETZTE_TAGS = set(); ft.PROMPT_REGELN = []

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v50_listen.py
# ====================================================================================================
DATEIEN['test_v50_listen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 240 (Mehrsprachigkeit Phase 4): eingebaute Listen in der Sprache der Tags (inhalt\<kürzel>\listen.json) -
# Synonyme, unerwünschte Tags, Oberbegriffe, Anlässe, Verwandtschaft, Tageszeit-Wörter. Deutsch unverändert.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
IN = sys.modules["ft_inhalt"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.UNERWUENSCHTE_TAGS = set(); ft.BESTAND = {}

print("1) Deutsch unverändert (jetzt aus inhalt\\de\\listen.json)")
check("Umfang wie bis Schritt 239", (len(ft.EINGEBAUTE_SYNONYME), len(ft.EINGEBAUTE_UNERWUENSCHTE), len(ft.OBERBEGRIFFE),
                                    len(ft.ANLAESSE), len(ft.ANLASS_ERSATZ), len(ft.IMMER_UNERWUENSCHT),
                                    len(ft.VERWANDTSCHAFT)) == (419, 51, 6, 40, 7, 8, 42))
check("Stichproben", ft.EINGEBAUTE_SYNONYME["welpe"] == "Hund" and ft.EINGEBAUTE_SYNONYME["dog"] == "Hund"
      and "outdoor" in ft.EINGEBAUTE_UNERWUENSCHTE and ft.ANLAESSE["firmung"] == "Firmung" and "Lkw" in ft.OBERBEGRIFFE["Fahrzeug"]
      and "mutter" in ft.VERWANDTSCHAFT and "berger" in ft.IMMER_UNERWUENSCHT)
src = open(os.path.join(os.path.dirname(SKRIPT), "ft_einstellungen.py"), encoding="utf-8").read()
check("Kein deutscher Listentext mehr im Code", '"haushund"' not in src and '"schwiegermutter"' not in src
      and '"Erstkommunion"' not in src)
check("Deutsch: Liste = Einstellung (Tests ändern sie dort)", IN.liste("synonyme") is ft.EINGEBAUTE_SYNONYME)
check("Tageszeit-Wörter Deutsch", IN.tageszeit() == ("Sonnenaufgang", "Sonnenuntergang"))

print("2) Englisch und Spanisch: eigene Listen, gleich aufgebaut")
hk = {"en": {k.lower() for k in IN.eintrag("anfrage", "hauptkategorien", sprache="en")} | {"pipeline"},
      "es": {k.lower() for k in IN.eintrag("anfrage", "hauptkategorien", sprache="es")} | {"tubería"}}
deutsche_ziele = set(ft.EINGEBAUTE_SYNONYME.values()) - set(ft.EINGEBAUTE_MARKEN.values())
for k in ("en", "es"):
    syn = IN.liste("synonyme", k)
    check(f"{k}: über 100 Synonyme, Schlüssel klein, kein Eintrag zeigt auf sich selbst", len(syn) > 100
          and all(s == s.lower() and s != v.lower() for s, v in syn.items()), len(syn))
    check(f"{k}: keine deutschen Zielwörter (Hund, Baum, Auto …)", not ({"Hund", "Baum", "Kirche", "Wald"} & set(syn.values())))
    check(f"{k}: unerwünschte Wörter, Verwandtschaft, Anlässe vorhanden", len(IN.liste("unerwuenscht", k)) > 30
          and len(IN.liste("verwandtschaft", k)) > 30 and len(IN.liste("anlaesse", k)) >= 15)
    check(f"{k}: Anlässe sind einzelne Wörter (der Ordnername wird wortweise verglichen)",
          all(" " not in a for a in IN.liste("anlaesse", k).values()))
    check(f"{k}: Oberbegriffe passen zu den Hauptkategorien der Sprache",
          {o.lower() for o in IN.liste("oberbegriffe", k)} <= hk[k], set(IN.liste("oberbegriffe", k)))
    check(f"{k}: Synonyme zeigen nie auf ein unerwünschtes Wort, außer auf „Personen/People“",
          not [v for v in syn.values() if v.lower() in IN.liste("unerwuenscht", k)], k)
check("Spanisch: Wörter verschiedener Länder werden nicht angeglichen (coche/carro/auto, móvil/celular)",
      IN.liste("synonyme", "es").get("carros") == "Carro" and IN.liste("synonyme", "es").get("autos") == "Auto"
      and "celular" not in IN.liste("synonyme", "es") and "móvil" not in IN.liste("synonyme", "es"))

print("3) Spanisch im Ablauf")
ft.TAG_SPRACHE = "es"
ft.lade_bibliotheken("")
r = ft.bereinige_ki_tags(["Perros", "Imagen", "Madre", "Playas", "Coches"], {})
check("Synonyme, unerwünschte Wörter und Verwandtschaft greifen", r == ["Perro", "Playa", "Coche"], r)
check("Oberbegriff fällt neben genauerem Tag weg (Vehículo neben Camión)",
      ft.entferne_oberbegriffe(["Vehículo", "Camión"], []) == (["Camión"], ["Vehículo"]))
check("Keine Regel für zusammengesetzte Wörter im Spanischen (Vela neben Novela bleibt)",
      ft.entferne_oberbegriffe(["Vela", "Novela"], [])[0] == ["Vela", "Novela"])
ft.BILD_ORDNER = os.path.join(tempfile.mkdtemp(), "Fotos"); ft.ORDNERNAME_AN_KI = True; ft.ANLASS_AUS_ORDNER = True
tags, neu = ft.anlass_aus_ordner(["Fiesta", "Pastel"], os.path.join(ft.BILD_ORDNER, "Boda_Ana", "x.jpg"))
check("Anlass aus dem Ordnernamen („Boda“), allgemeines „Fiesta“ fällt weg", tags == ["Boda", "Pastel"] and neu == "Boda",
      (tags, neu))
ft.TAGESZEIT_PRUEFEN = True
t, h = ft.pruefe_tageszeit(["Atardecer", "Mar"], {"DateTimeOriginal": "2024:05:01 08:30:00"})
check("Tageszeit-Prüfung mit spanischen Tags (8:30 Uhr: Atardecer -> Amanecer)", t == ["Amanecer", "Mar"]
      and "Atardecer -> Amanecer" in h, (t, h))
check("Rechtschreibung: Hauptkategorien der Sprache gelten als bekannt (kein Deutsch)",
      "familia" in {x.lower() for x in IN.hauptkategorien()})
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
syn, unerw, _ = ft.lade_bibliotheken(bib)
txt = open(os.path.join(bib, "es", "Sinonimos.txt"), encoding="utf-8").read()
check("„Sinonimos.txt“ und „Etiquetas_no_deseadas.txt“ bekommen die spanischen Listen",
      "perros = Perro" in txt and syn.get("perros") == "Perro" and "imagen" in unerw and "welpe" not in syn)
ft.lade_bibliotheken("")

print("4) Englisch im Ablauf")
ft.TAG_SPRACHE = "en"
r = ft.bereinige_ki_tags(["Dogs", "Photo", "Grandma", "Lorry"], {})
check("Englische Listen greifen", r == ["Dog", "Truck"], r)
t, _ = ft.pruefe_tageszeit(["Sunrise"], {"DateTimeOriginal": "2024:05:01 19:30:00"})
check("Tageszeit englisch (19:30 Uhr: Sunrise -> Sunset)", t == ["Sunset"], t)
check("Oberbegriff englisch (Animals neben Dog)", ft.entferne_oberbegriffe(["Animals", "Dog"], [])[1] == ["Animals"])

print("5) Deutsch weiter mit zusammengesetzten Wörtern")
ft.TAG_SPRACHE = "de"
check("„Rohr“ neben „Kanalrohr“ fällt weiter weg", ft.entferne_oberbegriffe(["Rohr", "Kanalrohr"], [])[1] == ["Rohr"])
ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v51_mehrzahl.py
# ====================================================================================================
DATEIEN['test_v51_mehrzahl.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 241 (Mehrsprachigkeit Phase 4): Einzahl/Mehrzahl an vorhandene Tags angleichen - nach den Regeln der Sprache
# der Tags (inhalt\<kürzel>\listen.json „mehrzahl“). Deutsch unverändert.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
IN = sys.modules["ft_inhalt"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.BESTAND_ANGLEICHEN = True

print("1) Regeln je Sprache")
for k in ("de", "en", "es"):
    mz = IN.mehrzahl(k)
    check(f"{k}: Regeln vorhanden (Mehrzahl-Endung, Einzahl-Endung, Mindestlänge)", mz["regeln"]
          and all(len(r) == 3 and r[2] >= 3 for r in mz["regeln"]), mz)
check("Deutsch wie bisher (en 5, n 4, er 4, e 5, s 4; Umlaut, Verb, kein Dativ)",
      IN.mehrzahl("de") == {"regeln": [("en", "", 5), ("n", "", 4), ("er", "", 4), ("e", "", 5), ("s", "", 4)],
                            "umlaut": True, "verb_klein": True, "kein_dativ": True, "akzente_gleich": False})
check("Nur Spanisch übergeht Akzente, nur Deutsch kennt Umlaut/Verb/Dativ",
      IN.mehrzahl("es")["akzente_gleich"] and not IN.mehrzahl("en")["akzente_gleich"]
      and not any(IN.mehrzahl(k)[s] for k in ("en", "es") for s in ("umlaut", "verb_klein", "kein_dativ")))

print("2) Spanisch")
ft.TAG_SPRACHE = "es"
ft.BESTAND = {"árbol": "Árbol", "pez": "Pez", "camión": "Camión", "casa": "Casa", "flores": "Flores", "farol": "Farol",
              "noch": "Noch", "me": "Me"}
for wort, erwartet in {"Árboles": "Árbol", "Peces": "Pez", "Camiones": "Camión", "Casas": "Casa", "Faroles": "Farol",
                       "Noche": None, "Mes": None, "Casa": None}.items():
    check(f"Einzahl im Bestand: {wort} -> {erwartet}", ft.einzahl_im_bestand(wort) == erwartet, ft.einzahl_im_bestand(wort))
check("Mehrzahl im Bestand: Flor -> Flores", ft.mehrzahl_im_bestand("Flor") == "Flores", ft.mehrzahl_im_bestand("Flor"))
ft.BESTAND = {"peces": "Peces", "camiones": "Camiones"}
check("Mehrzahl im Bestand: Pez -> Peces, Camión -> Camiones (Akzent)",
      ft.mehrzahl_im_bestand("Pez") == "Peces" and ft.mehrzahl_im_bestand("Camión") == "Camiones",
      (ft.mehrzahl_im_bestand("Pez"), ft.mehrzahl_im_bestand("Camión")))
ft.BESTAND = {"farol": "Farol"}
del ft.LETZTE_ANGLEICHUNGEN[:]
check("Beim Bereinigen angewandt (Faroles -> Farol) und für die CSV gemerkt",
      ft.bereinige_ki_tags(["Faroles"], {}) == ["Farol"] and ft.LETZTE_ANGLEICHUNGEN == ["Faroles -> Farol"])
check("Paar im selben Foto erkannt (Flores/Flor, Camiones/Camión) - KI-Form fällt weg",
      ft.ist_formen_paar("Flores", "Flor") and ft.ist_formen_paar("Camiones", "Camión")
      and ft.entferne_formen_dubletten(["Faroles", "Mar"], ["Farol"]) == (["Mar"], ["Faroles"]))
check("Keine deutschen Endungen mehr im Spanischen (Noche ist nicht Mehrzahl von Noch)",
      not ft.ist_formen_paar("Noche", "Noch"))

print("3) Englisch")
ft.TAG_SPRACHE = "en"
ft.BESTAND = {"city": "City", "leaf": "Leaf", "box": "Box", "dog": "Dog", "knife": "Knife", "bus": "Bus", "gard": "Gard"}
for wort, erwartet in {"Cities": "City", "Leaves": "Leaf", "Boxes": "Box", "Dogs": "Dog", "Knives": "Knife",
                       "Buses": "Bus", "Garden": None}.items():
    check(f"Einzahl im Bestand: {wort} -> {erwartet}", ft.einzahl_im_bestand(wort) == erwartet, ft.einzahl_im_bestand(wort))
ft.BESTAND = {"puppies": "Puppies", "wolves": "Wolves"}
check("Mehrzahl im Bestand: Puppy -> Puppies, Wolf -> Wolves",
      ft.mehrzahl_im_bestand("Puppy") == "Puppies" and ft.mehrzahl_im_bestand("Wolf") == "Wolves",
      (ft.mehrzahl_im_bestand("Puppy"), ft.mehrzahl_im_bestand("Wolf")))
check("Kein Verb-Sonderfall im Englischen (kleines „fishes“ neben „Fish“ ist ein Paar)", ft.ist_formen_paar("fishes", "Fish"))

print("4) Deutsch unverändert")
ft.TAG_SPRACHE = "de"
ft.BESTAND = {"lagerregal": "Lagerregal", "baum": "Baum", "fisch": "Fisch", "priester": "Priester"}
check("Lagerregale -> Lagerregal, Bäume -> Baum, Reise bleibt", ft.einzahl_im_bestand("Lagerregale") == "Lagerregal"
      and ft.einzahl_im_bestand("Bäume") == "Baum" and ft.einzahl_im_bestand("Reise") is None)
check("„fischen“ bleibt Verb, kein Paar mit „Fisch“", not ft.ist_formen_paar("fischen", "Fisch")
      and ft.einzahl_im_bestand("fischen") is None)
ft.BESTAND = {"priestern": "Priestern"}
check("Kein Dativ „Priestern“", ft.mehrzahl_im_bestand("Priester") is None)
ft.BESTAND = {}

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v52_externe_pruefung_2.py
# ====================================================================================================
DATEIEN['test_v52_externe_pruefung_2.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 242: Befunde einer externen Code-Prüfung (30.11.2026, am Code nachgeprüft) - Import einer Umzugs-ZIP ganz
# rückgängig bei einem Fehler, höchstens 200.000 Einträge, Pixelgrenze 300 Mio., Sicherung erkennt Änderungen des
# Fotos während des Kopierens.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, shutil, tempfile, importlib.util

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
tmp = tempfile.mkdtemp()
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")          # nie in die echten Daten
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
S = sys.modules["ft_sicherung"]
import gui_einstellungen as GE

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def lies(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def schreibe(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


print("1) Pixelgrenze")
from PIL import Image
check("300 Mio. Pixel (Abbruch erst ab dem Doppelten - 200-MP-Fotos gehen)", ft.MAX_BILDPIXEL == 300_000_000
      and Image.MAX_IMAGE_PIXELS == 300_000_000 and 2 * Image.MAX_IMAGE_PIXELS > 16320 * 12240)

print("2) Sicherung: Änderung des Fotos während des Kopierens")
quelle = os.path.join(tmp, "foto.jpg")
schreibe(quelle, "A" * 5000)
ziel = os.path.join(tmp, "kopie.tmp")
S.KOPIER_PAUSE = 0
S.kopiere_geprueft(quelle, ziel)
check("Normale Kopie: vollständig", lies(ziel) == "A" * 5000)
alt_copy = S.shutil.copy2
aufrufe = []


def kopie_aendert(immer):
    def kopie(q, z, *a, **k):
        aufrufe.append(1)
        alt_copy(q, z)
        if immer or len(aufrufe) == 1:                 # „anderes Programm“ ändert das Foto bei gleicher Größe
            schreibe(q, ("B" if len(aufrufe) % 2 else "C") * 5000)
            st = os.stat(q)
            os.utime(q, ns=(st.st_atime_ns, st.st_mtime_ns + 10 ** 9 * len(aufrufe)))
    return kopie


try:
    aufrufe.clear(); S.shutil.copy2 = kopie_aendert(immer=False)
    S.kopiere_geprueft(quelle, ziel)
    check("Einmal geändert: zweiter Versuch, Kopie = neuer Stand", len(aufrufe) == 2 and lies(ziel) == lies(quelle), aufrufe)
    aufrufe.clear(); S.shutil.copy2 = kopie_aendert(immer=True)
    try:
        S.kopiere_geprueft(quelle, ziel); fehler = None
    except OSError as e:
        fehler = str(e)
    check("Ändert sich ständig: nach 3 Versuchen Fehler (Foto wird nicht geschrieben)", fehler and len(aufrufe) == 3
          and "OneDrive" in fehler, (fehler, aufrufe))
    S.shutil.copy2 = lambda q, z, *a, **k: schreibe(z, "A" * 10)
    try:
        S.kopiere_geprueft(quelle, ziel); fehler = None
    except OSError as e:
        fehler = str(e)
    check("Abgeschnittene Kopie (Foto unverändert): „unvollständig“ wie bisher", fehler and "10" in fehler, fehler)
finally:
    S.shutil.copy2 = alt_copy
src = lies(os.path.join(paket, "ft_sicherung.py"))
check("Beide Sicherungen nutzen die geprüfte Kopie", src.count("kopiere_geprueft(") >= 3)

print("3) Umzugs-ZIP: bei einem Fehler kommt ALLES zurück")
basis = os.path.join(tmp, "AppData", "Fotiqueta")
pf = os.path.join(basis, "gui_einstellungen.json")
ft.BIBLIOTHEK_ORDNER = os.path.join(basis, "Bibliotheken")
te = ft._editor_einstellungs_pfad()
bib = os.path.join(ft.BIBLIOTHEK_ORDNER, "de", "Eigene_Synonyme.txt")
# neuer Stand -> Export
schreibe(pf, json.dumps(dict(GE.STANDARD, TAG_ANZAHL="7")))
schreibe(bib, "neu = Neu\n")
schreibe(te, '{"kachel": 240}')
zp = os.path.join(tmp, "Export.zip")
GE.exportiere_alles(dict(GE.STANDARD, TAG_ANZAHL="7"), zp)
# alter Stand auf „diesem“ Rechner
schreibe(pf, json.dumps(dict(GE.STANDARD, TAG_ANZAHL="3")))
schreibe(bib, "alt = Alt\n")
schreibe(te, '{"kachel": 120}')
vorher = {p: lies(p) for p in (pf, bib, te)}
alt_replace = GE.os.replace
alt_copy2 = GE.shutil.copy2


def scheitert_bei_tageditor(funktion):
    def f(q, z, *a, **k):
        if str(z).endswith("tag_editor.json") and str(q).find(GE.UMZUG_STAGING) >= 0:
            raise OSError("Datenträger voll (Test)")
        return funktion(q, z, *a, **k)
    return f


try:
    GE.os.replace = scheitert_bei_tageditor(alt_replace)
    GE.shutil.copy2 = scheitert_bei_tageditor(alt_copy2)
    try:
        GE.importiere_alles(zp, pf); fehler = None
    except OSError as e:
        fehler = str(e)
finally:
    GE.os.replace, GE.shutil.copy2 = alt_replace, alt_copy2
check("Einspielen scheitert an der Tag-Editor-Datei (nach Einstellungen und Bibliothek)", fehler and "voll" in fehler, fehler)
check("Einstellungen, Bibliothek und Tag-Editor wieder genau wie vorher", {p: lies(p) for p in vorher} == vorher,
      {os.path.basename(p): lies(p)[:40] for p in vorher})
check("Meldung sagt: alles wie vorher, Sicherung liegt zusätzlich bereit", fehler and "Vor_Import_" in fehler)
check("Keine Reste (Zwischenstand, beiseitegelegte Dateien)",
      not os.path.exists(os.path.join(basis, GE.UMZUG_STAGING)) and not os.path.exists(os.path.join(basis, GE.UMZUG_VORHER)))
werte, info = GE.importiere_alles(zp, pf)
check("Ohne Fehler: neuer Stand komplett übernommen, nichts beiseitegelegt übrig",
      werte["TAG_ANZAHL"] == "7" and "neu = Neu" in lies(bib) and "240" in lies(te)
      and not os.path.exists(os.path.join(basis, GE.UMZUG_VORHER)), (werte["TAG_ANZAHL"], lies(bib)))

print("4) Umzugs-ZIP: höchstens 200.000 Einträge")
check("Grenze 200.000", GE.UMZUG_MAX_EINTRAEGE == 200_000)
schreibe(pf, json.dumps(dict(GE.STANDARD, TAG_ANZAHL="3")))
alt_grenze = GE.UMZUG_MAX_EINTRAEGE
GE.UMZUG_MAX_EINTRAEGE = 2
try:
    GE.importiere_alles(zp, pf); fehler = None
except ValueError as e:
    fehler = str(e)
finally:
    GE.UMZUG_MAX_EINTRAEGE = alt_grenze
check("Zu viele Einträge: abgelehnt, nichts geändert", fehler and "2" in fehler
      and json.loads(lies(pf))["TAG_ANZAHL"] == "3", fehler)

if _alt_appdata is None:
    os.environ.pop("APPDATA", None)
else:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v53_rueckgaengig_sofort.py
# ====================================================================================================
DATEIEN['test_v53_rueckgaengig_sofort.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 243 (externe Prüfung, R1/R10): jede Umbenennung steht SOFORT im Rückgängig-Protokoll (vorher nur alle 100
# Dateien bzw. erst am Ende) - nach einem Absturz mitten im Vorgang nimmt „Letzte Umbenennung rückgängig“ alles zurück.
# Einstellungen und CSV-Dateien werden fest auf die Platte geschrieben, bevor sie die alte Datei ersetzen.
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
import dateinamen_bereinigen as db
NA = sys.modules["ft_nacharbeiten"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


tmp = tempfile.mkdtemp()
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
alt_rename = os.rename


def absturz_bei(nummer):
    """os.rename, das beim n-ten Aufruf den Prozess „abbricht“ (KeyboardInterrupt wie Strg+C/Beenden)."""
    zaehler = [0]

    def rename(a, b):
        zaehler[0] += 1
        if zaehler[0] == nummer:
            raise KeyboardInterrupt("Absturz (Test)")
        return alt_rename(a, b)
    return rename


print("1) Protokollzeile sofort und lesbar")
log = os.path.join(tmp, "Rueckgaengig_test.csv")
db.log_zeile(log, {"Ordner": "C:\\x", "Neu": "b.jpg", "Alt": "a.jpg"})
db.log_zeile(log, {"Ordner": "C:\\x", "Neu": "d.jpg", "Alt": "c.jpg"})
check("Kopfzeile einmal, beide Zeilen lesbar", db.lies(log) == [{"Ordner": "C:\\x", "Neu": "b.jpg", "Alt": "a.jpg"},
                                                              {"Ordner": "C:\\x", "Neu": "d.jpg", "Alt": "c.jpg"}])
src = open(os.path.join(paket, "dateinamen_bereinigen.py"), encoding="utf-8").read()
check("Nicht mehr „alle 100 Dateien“", "nr % 100" not in src and src.count("os.fsync(") >= 2)

print("2) „Ordner bereinigen“: Absturz mitten im Umbenennen")
ordner = os.path.join(tmp, "Fotos")
os.makedirs(ordner)
namen = [f"IMG_{i:04d} (1).jpg" for i in range(5)]
for n in namen:
    open(os.path.join(ordner, n), "w").write(n)
plan = [{"Ordner": ordner, "Alt": n, "Neu": n.replace(" (1)", ""), "Grund": "Test", "Duplikat": ""} for n in namen]
db.schreibe(db.plan_datei(ordner), plan, ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
db.os.rename = absturz_bei(4)
try:
    db.los(ordner); abbruch = False
except KeyboardInterrupt:
    abbruch = True
finally:
    db.os.rename = alt_rename
umbenannt = sorted(n for n in os.listdir(ordner) if " (1)" not in n)
log = db.letztes_log(ordner)
check("Abbruch nach 3 Umbenennungen", abbruch and len(umbenannt) == 3, umbenannt)
check("Rückgängig-Protokoll kennt genau diese 3 (vorher: keine)", log and len(db.lies(log)) == 3
      and sorted(z["Neu"] for z in db.lies(log)) == umbenannt, log and db.lies(log))
db.zurueck(ordner)
check("„Letzte Umbenennung rückgängig“ stellt alle alten Namen wieder her", sorted(os.listdir(ordner)) == sorted(namen),
      os.listdir(ordner))

print("3) „Nacharbeiten“: Absturz nach der ersten von zwei Umbenennungen")
o2 = os.path.join(tmp, "Serie")
os.makedirs(o2)
for n in ("A.jpg", "B.jpg"):
    open(os.path.join(o2, n), "w").write(n)
NA.os.rename = absturz_bei(2)
try:
    NA.umbenennen(o2, [(o2, "A.jpg", "A_neu.jpg"), (o2, "B.jpg", "B_neu.jpg")]); abbruch = False
except KeyboardInterrupt:
    abbruch = True
finally:
    NA.os.rename = alt_rename
log = db.letztes_log(o2)
check("Erste Umbenennung steht schon im Protokoll", abbruch and log and db.lies(log) == [
    {"Ordner": o2, "Neu": "A_neu.jpg", "Alt": "A.jpg"}], log and db.lies(log))
db.zurueck(o2)
check("Rückgängig: A.jpg wieder da", sorted(os.listdir(o2)) == ["A.jpg", "B.jpg"], os.listdir(o2))
erledigt, fehler = NA.umbenennen(o2, [(o2, "A.jpg", "A_neu.jpg"), (o2, "B.jpg", "B_neu.jpg")])
log = db.letztes_log(o2)
check("Ohne Absturz: beide umbenannt und im Protokoll", len(erledigt) == 2 and not fehler and len(db.lies(log)) == 2)
leer = os.path.join(tmp, "Leer")
os.makedirs(leer)
check("Nichts umbenannt: kein Protokoll", NA.umbenennen(leer, [(leer, "fehlt.jpg", "x.jpg")])[0] == []
      and db.letztes_log(leer) is None)

print("4) Fest auf die Platte")
ge = open(os.path.join(paket, "gui_einstellungen.py"), encoding="utf-8").read()
start = ge.index("def speichere_einstellungen")
check("Einstellungen: fsync vor dem Ersetzen", "os.fsync(f.fileno())" in ge[start:ge.index("def ", start + 10)])
p = os.path.join(tmp, "plan.csv")
db.schreibe(p, [{"a": "1"}], ["a"])
check("CSV über Zwischendatei, keine Reste", db.lies(p) == [{"a": "1"}]
      and not [n for n in os.listdir(tmp) if n.endswith(".tmp")])

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v54_tags_schreibweise.py
# ====================================================================================================
DATEIEN['test_v54_tags_schreibweise.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 244 (EXE-Test Tag-Sprache English/Español, 01.12.2026): Unterstrich in Tags = Leerzeichen, en/es-Regel
# „mehrteilige Begriffe mit Leerzeichen“, Hinweis „vorhandene Schlagwörter können anderssprachig sein“, Wörterbuch je
# Lauf neu suchen, Rechtschreibkorrektur nur über GANZE Wörter („Milka“ wurde zu „Milk“), Marke „Milka“.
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
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
IN = sys.modules["ft_inhalt"]
RS = sys.modules["ft_rechtschreibung"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.BESTAND = {}

print("1) Unterstrich = Leerzeichen")
ft.TAG_SPRACHE = "en"
r = ft.bereinige_ki_tags(["Remote_control", "Fish_wall_decorations", "_Dog_"], {})
check("„Remote_control“ -> „Remote control“ (auch mehrere, auch am Rand)", r == ["Remote control", "Fish wall decorations",
                                                                                "Dog"], r)
ft.TAG_SPRACHE = "de"
check("Auch im Deutschen", ft.bereinige_ki_tags(["Holz_Stapel"], {}) == ["Holz Stapel"])

print("2) Anfrage Englisch/Spanisch")
for k, wort in (("en", "another language"), ("es", "otro idioma")):
    regeln = IN.eingebaute_regeln(k)
    check(f"{k}: Regel „mehrteilige Begriffe mit Leerzeichen“ als letzte Regel", len(regeln) == 9
          and ("space" in regeln[-1] or "espacio" in regeln[-1]), regeln[-1])
    check(f"{k}: Kontext- und Vokabular-Satz sagen „kann anderssprachig sein - antworte in der Tag-Sprache“",
          wort in IN.text("anfrage", "kontext", sprache=k) and wort in IN.text("anfrage", "vokabular", sprache=k))
    check(f"{k}: Vokabular-Liste steht weiter am Ende", IN.text("anfrage", "vokabular", sprache=k, liste="X").endswith(": X."))
check("Deutsch unverändert: 8 Regeln, kein neuer Satz", len(IN.eingebaute_regeln("de")) == 8
      and "Sprache" not in IN.text("anfrage", "kontext", sprache="de"))
ft.TAG_SPRACHE = "en"
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
os.makedirs(os.path.join(bib, "en"))
open(os.path.join(bib, "en", "AI_Rules.txt"), "w", encoding="utf-8").write(
    "# Bibliothek-Stand: 23\n" + "\n".join(IN.eingebaute_regeln("en")[:8]) + "\n")
_, _, info = ft.lade_bibliotheken(bib)
check("Bestehende „AI_Rules.txt“ (Stand 23) bekommt die neue Regel", ft.BIBLIOTHEK_STAND >= 24
      and info["regeln"] == IN.eingebaute_regeln("en"), len(info["regeln"]))
check("Marke „Milka“ eingebaut und in der Markendatei", ft.EINGEBAUTE_MARKEN.get("milka") == "Milka"
      and "milka = Milka" in open(os.path.join(bib, "en", "Brands.txt"), encoding="utf-8").read())
ft.lade_bibliotheken("")

print("3) Wörterbuch je Lauf neu suchen")
RS.VERFUEGBAR.clear(); RS.VERFUEGBAR.update({"en": False, "de": "de-DE"})
RS.neu_suchen()
check("„kein Wörterbuch“ wird vergessen, ein gefundenes bleibt", RS.VERFUEGBAR == {"de": "de-DE"}, RS.VERFUEGBAR)
src = open(SKRIPT, encoding="utf-8").read()
check("Jeder Lauf sucht neu (main)", src.index("ft_rechtschreibung.neu_suchen()") < src.index("def lauf(") if "def lauf(" in src
      else "ft_rechtschreibung.neu_suchen()" in src[src.index("def main"):src.index("def main") + 600])
RS.VERFUEGBAR.clear()

print("4) Rechtschreibkorrektur nur über ganze Wörter")
check("Ganzes Wort", RS._als_wort("milk", "a glass of milk.") and not RS._als_wort("milk", "a milka advent calendar")
      and not RS._als_wort("pale", "sobre palets de madera") and RS._als_wort("Dog", "a dog sleeps"))
alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
RS.ist_richtig = lambda w: w.lower() in {"milk", "dog", "pale"}
RS.vorschlaege = lambda w, anzahl=5: {"milka": ["Milk"], "palet": ["Pale"], "doog": ["Dog"]}.get(w.lower(), [])
try:
    ft.RECHTSCHREIBPRUEFUNG = True; ft.UNBEKANNTE_TAGS_WEGLASSEN = False
    tags, h = RS.pruefe_tags(["Milka", "Advent"], "A Milka Advent calendar on a stovetop.")
    check("„Milka“ bleibt (war: „Milka -> Milk“ in Tag und Beschreibung)", tags == ["Milka", "Advent"]
          and "Milk" not in h.replace("Milka", ""), (tags, h))
    tags, h = RS.pruefe_tags(["Palet"], "Ventanas sobre palets de madera.")
    check("„Palet“ bleibt (war: „Palet -> Pale“)", tags == ["Palet"], (tags, h))
    tags, h = RS.pruefe_tags(["Doog"], "A dog sleeps on the sofa.")
    check("Echter Tippfehler wird weiter korrigiert („Doog“ -> „Dog“)", tags == ["Dog"] and "Doog -> Dog" in h, (tags, h))
    tags, h = RS.pruefe_tags(["Milka"], "A Milka box.", bekannt={"milka"})
    check("Bekannte Wörter (z. B. Marken) werden gar nicht geprüft", tags == ["Milka"] and h == "", (tags, h))
finally:
    RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs
check("Lauf: Ziele der Synonyme und Marken gelten als bekannt (Kern)",
      "ft_bibliotheken.synonyme().values()" in src)
ft.TAG_SPRACHE = "de"

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v55_woerter_trennen.py
# ====================================================================================================
DATEIEN['test_v55_woerter_trennen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 245 (EXE-Test 01.12.2026, Tag-Sprache English): zusammengeschriebene Begriffe („Cardboardboxes“, „CoffeeTable“)
# über den Vorschlag des Wörterbuchs trennen - nur bei genau denselben Buchstaben und nur in Sprachen ohne
# zusammengesetzte Wörter (nicht Deutsch).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
RS = sys.modules["ft_rechtschreibung"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


VORSCHLAEGE = {"cardboardboxes": ["Cardboard boxes"], "coffeetable": ["Coffee Table", "Coffeetables"],
               "handtruck": ["Hand truck"], "milka": ["Milk", "Mil ka"], "getränkbecher": ["Getränk Becher"],
               "fotiqua": ["Photique"], "mesacentro": ["Mesa centro"], "cardbord": ["Cardboard"]}
RICHTIG = {"cardboard", "boxes", "coffee", "table", "hand", "truck", "milk", "mil", "mesa", "centro", "getränk", "becher"}
alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
RS.ist_richtig = lambda w: w.lower() in RICHTIG
RS.vorschlaege = lambda w, anzahl=5: VORSCHLAEGE.get(w.lower(), [])
ft.RECHTSCHREIBPRUEFUNG = True; ft.UNBEKANNTE_TAGS_WEGLASSEN = False
try:
    print("1) Gleiche Buchstaben")
    check("„Cardboard boxes“ = „Cardboardboxes“, „Coffee Table“ = „CoffeeTable“",
          RS._gleiche_buchstaben("Cardboard boxes", "Cardboardboxes") and RS._gleiche_buchstaben("Coffee Table", "CoffeeTable"))
    check("Nie „Milk“ = „Milka“, nie „Cardboard“ = „Cardbord“",
          not RS._gleiche_buchstaben("Milk", "Milka") and not RS._gleiche_buchstaben("Cardboard", "Cardbord"))

    print("2) Englisch: trennen")
    ft.TAG_SPRACHE = "en"
    tags, h = RS.pruefe_tags(["Cardboardboxes", "CoffeeTable", "Handtruck", "Dog"], "A dog next to boxes.")
    check("Getrennt nach dem Vorschlag des Wörterbuchs", tags == ["Cardboard boxes", "Coffee Table", "Hand truck", "Dog"], tags)
    check("Steht als Korrektur im Hinweis und gilt auch für die Beschreibung",
          "Cardboardboxes -> Cardboard boxes" in h and ("Handtruck", "Hand truck") in RS.LETZTE_KORREKTUREN, h)
    tags, h = RS.pruefe_tags(["Milka", "Fotiqua"], "A Milka box.")
    check("Andere Buchstaben: nie getrennt/ersetzt (Milka, Fotiqua bleiben, gemeldet)", tags == ["Milka", "Fotiqua"]
          and "Unbekanntes Wort: Milka, Fotiqua" in h, (tags, h))
    VORSCHLAEGE["digikam"] = ["Digi Kam"]
    tags, _ = RS.pruefe_tags(["DigiKam"], "")
    check("Teilwort kein Wort / zu kurz: nicht zerlegt („Mil ka“, „Digi Kam“)", tags == ["DigiKam"], tags)
    tags, h = RS.pruefe_tags(["Milka"], "", bekannt={"milka"})
    check("Bekannte Marke wird gar nicht geprüft", tags == ["Milka"] and h == "")

    print("3) Spanisch: ebenfalls")
    ft.TAG_SPRACHE = "es"
    tags, _ = RS.pruefe_tags(["Mesacentro"], "")
    check("„Mesacentro“ -> „Mesa centro“", tags == ["Mesa centro"], tags)

    print("4) Deutsch: zusammengesetzte Wörter bleiben")
    ft.TAG_SPRACHE = "de"
    tags, h = RS.pruefe_tags(["Getränkbecher"], "Ein Tisch.")
    check("„Getränkbecher“ wird NICHT in „Getränk Becher“ getrennt (nur gemeldet)", tags == ["Getränkbecher"]
          and "Unbekanntes Wort: Getränkbecher" in h, (tags, h))
finally:
    RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs
    ft.TAG_SPRACHE = "de"

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v56_marken.py
# ====================================================================================================
DATEIEN['test_v56_marken.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 246 (Nutzer 01.12.2026, Vorschlag des Nutzers): rund 600 Marken je Sprache der Tags in
# inhalt\<kürzel>\listen.json „marken“ - ohne Einträge, die in der Sprache ein normales Wort sind und mehr als den
# Anfangsbuchstaben ändern würden (de „krone = KRONE“, en „roller = ROLLER“ …).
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
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
IN = sys.modules["ft_inhalt"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.BESTAND = {}

print("1) Listen je Sprache")
M = {k: IN.liste("marken", k) for k in ("de", "en", "es")}
for k, m in M.items():
    check(f"{k}: rund 600 Marken, Schlüssel klein, nicht zugleich Synonym", len(m) > 550
          and all(s == s.lower() for s in m) and not set(m) & set(IN.liste("synonyme", k)), len(m))
    check(f"{k}: „tegut“ ohne Auslassungszeichen, Milka/IKEA/HOMAG dabei", m.get("tegut") == "tegut"
          and m.get("milka") == "Milka" and m.get("ikea") == "IKEA" and m.get("homag") == "HOMAG")
    check(f"{k}: kein „mercedes“ (Vorname) und kein „omega“, aber „mercedes benz“",
          "mercedes" not in m and "omega" not in m and m.get("mercedes benz") == "Mercedes-Benz")
check("Deutsch ohne Krone, Jura, Zwilling, Amazone - „spar“ bleibt (SPAR)",
      not {"krone", "jura", "zwilling", "amazone"} & set(M["de"]) and M["de"].get("spar") == "SPAR")
check("Englisch ohne roller, apple, spar (normale Wörter)", not {"roller", "apple", "spar"} & set(M["en"]))
check("Spanisch mit lateinamerikanischen Marken", M["es"].get("harina pan") == "Harina P.A.N."
      and M["es"].get("mercado libre") == "Mercado Libre")
check("Deutsch: Liste = Einstellung, nicht mehr im Code", M["de"] is ft.EINGEBAUTE_MARKEN
      and '"ikea": "IKEA"' not in open(os.path.join(os.path.dirname(SKRIPT), "ft_einstellungen.py"), encoding="utf-8").read())
check("Bibliotheks-Stand 25", ft.BIBLIOTHEK_STAND >= 25)

for k, m in M.items():                                 # Schritt 249 (Nutzer 01.12.2026)
    check(f"{k}: Comfee, Grundig, „de longhi“ ergänzt", m.get("comfee") == "Comfee" and m.get("grundig") == "Grundig"
          and m.get("de longhi") == "De'Longhi")
check("Bibliotheks-Stand 26 (bestehende Dateien bekommen die drei Marken)", ft.BIBLIOTHEK_STAND >= 26)
RS = sys.modules["ft_rechtschreibung"]
alt_ir, alt_vs = RS.ist_richtig, RS.vorschlaege
RS.ist_richtig = lambda w: w.lower() in {"coffee"}
RS.vorschlaege = lambda w, anzahl=5: ["Coffee"] if w.lower() == "comfee" else []
try:
    ft.RECHTSCHREIBPRUEFUNG = True
    bekannt = {v.lower() for v in M["en"].values()}
    tags, h = RS.pruefe_tags(["Comfee"], "A Comfee coffee machine.", bekannt)
    check("Marke „Comfee“ wird nie zu „Coffee“ (englisches Wörterbuch schlägt das vor)", tags == ["Comfee"] and h == "",
          (tags, h))
finally:
    RS.ist_richtig, RS.vorschlaege = alt_ir, alt_vs

print("2) Wirkung auf Tags")
ft.TAG_SPRACHE = "de"
r = ft.bereinige_ki_tags(["krone", "spar", "xbox", "zwilling"], {})
check("Deutsch: „Krone“, „Zwilling“ normal, „SPAR“, „Xbox“", r == ["Krone", "SPAR", "Xbox", "Zwilling"], r)
ft.TAG_SPRACHE = "en"
r = ft.bereinige_ki_tags(["roller", "ikea", "playmobil", "krone"], {})
check("Englisch: „Roller“ normal, „IKEA“, „PLAYMOBIL“, „KRONE“ (Landmaschinen)", r == ["Roller", "IKEA", "PLAYMOBIL", "KRONE"], r)

print("3) Bibliotheksdateien")
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
os.makedirs(os.path.join(bib, "en"))
open(os.path.join(bib, "en", "Brands.txt"), "w", encoding="utf-8").write(
    "# Bibliothek-Stand: 24\nikea = IKEA\napple = Apple\nmeinemarke = MeineMarke\n")
syn, _, _ = ft.lade_bibliotheken(bib)
txt = open(os.path.join(bib, "en", "Brands.txt"), encoding="utf-8").read()
check("Bestehende Datei (Stand 24): fehlende Marken ergänzt, eigene Einträge bleiben", "xbox = Xbox" in txt
      and "meinemarke = MeineMarke" in txt and "apple = Apple" in txt and txt.count("ikea = IKEA") == 1
      and syn.get("xbox") == "Xbox", txt[:200])
ft.TAG_SPRACHE = "es"
syn, _, _ = ft.lade_bibliotheken(bib)
check("Neue „Marcas.txt“ mit den spanischen Marken", syn.get("harina pan") == "Harina P.A.N."
      and "harina pan = Harina P.A.N." in open(os.path.join(bib, "es", "Marcas.txt"), encoding="utf-8").read())
ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v57_externe_pruefung_3.py
# ====================================================================================================
DATEIEN['test_v57_externe_pruefung_3.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 247: dritte externe Code-Prüfung (01.12.2026, am Code nachgeprüft) - lokale KI-Adresse echt prüfen,
# „Letzte Umbenennung rückgängig“ abbruchsicher (ohne Raten über vorhandene Dateien), Gesichter/Tiere speichern
# Löschungen, Sperre für Entscheidungen, Rechtschreibprüfer freigeben, doppelte Namen in einer Umzugs-ZIP, Update-Link
# und Adressart.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, zipfile, tempfile, importlib.util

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
tmp = tempfile.mkdtemp()
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db
import gui_einstellungen as GE
G = sys.modules["ft_gesichter"]
RS = sys.modules["ft_rechtschreibung"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) Lokale KI-Adresse")
for adr in ("http://127.0.0.1:1234/v1", "http://localhost:11434/v1", "http://[::1]:1234/v1", "https://127.5.5.5/v1",
            "  http://LOCALHOST:1234/v1 "):
    check(f"lokal: {adr.strip()}", GE._ki_adresse_lokal(adr))
for adr in ("http://127.evil.com/v1", "http://127.0.0.1@evil.com/v1", "http://user:pw@localhost/v1",
            "http://10.0.0.5:1234/v1", "file:///C:/x", "ftp://127.0.0.1/", "", None, "http://[::2]/v1"):
    check(f"NICHT lokal: {adr!r}", not GE._ki_adresse_lokal(adr))

print("2) „Letzte Umbenennung rückgängig“ abbruchsicher")
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
alt_rename = os.rename


def ordner_mit_protokoll(name, n=4):
    o = os.path.join(tmp, name)
    os.makedirs(o)
    namen = [f"IMG_{i:04d} (1).jpg" for i in range(n)]
    for x in namen:
        open(os.path.join(o, x), "w").write(x)
    json.dump({os.path.normcase(x): {"subject": [x]} for x in namen},
              open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), "w", encoding="utf-8"))
    db.schreibe(db.plan_datei(o), [{"Ordner": o, "Alt": x, "Neu": x.replace(" (1)", ""), "Grund": "", "Duplikat": ""}
                                   for x in namen], ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    db.los(o)
    return o, namen


def protokoll(o):
    return set(json.load(open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), encoding="utf-8")))


def absturz_bei(nummer):
    zaehler = [0]

    def rename(a, b):
        zaehler[0] += 1
        if zaehler[0] == nummer:
            raise KeyboardInterrupt("Absturz (Test)")
        return alt_rename(a, b)
    return rename


o, namen = ordner_mit_protokoll("A")
alle_alt = {os.path.normcase(x) for x in namen}
check("Ausgangslage: umbenannt, Protokoll auf neuen Namen", protokoll(o) == {os.path.normcase(x.replace(" (1)", ""))
                                                                          for x in namen})
db.os.rename = absturz_bei(3)
try:
    db.zurueck(o); abbruch = False
except KeyboardInterrupt:
    abbruch = True
finally:
    db.os.rename = alt_rename
zurueck = {n for n in os.listdir(o) if " (1)" in n}
check("Abbruch nach 2 Rückbenennungen", abbruch and len(zurueck) == 2, sorted(os.listdir(o)))
check("KI-Protokoll für genau diese 2 schon umgestellt (vorher: für keine)",
      {os.path.normcase(n) for n in zurueck} <= protokoll(o) and len(protokoll(o) & alle_alt) == 2, protokoll(o))
log = db.letztes_log(o)
check("Rest (2) bleibt im Rückgängig-Protokoll, keine Begleitdatei übrig", log and len(db.lies(log)) == 2
      and not [n for n in os.listdir(db.ablage(o)) if n.endswith("_laufend.csv")], log and db.lies(log))
db.zurueck(o)
check("Zweiter Versuch: alles zurück, Protokoll komplett auf alten Namen", sorted(n for n in os.listdir(o)
      if n.endswith(".jpg")) == sorted(namen) and protokoll(o) == alle_alt, protokoll(o))

# Stromausfall: Datei schon zurückbenannt und in der Begleitdatei, Protokoll noch nicht umgestellt
o, namen = ordner_mit_protokoll("B")
log = db.letztes_log(o)
erster = db.lies(log)[-1]                               # zurück wird von hinten begonnen
alt_rename(os.path.join(o, erster["Neu"]), os.path.join(o, erster["Alt"]))
db.log_zeile(log[:-4] + "_laufend.csv", erster)
db.zurueck(o)
check("Nach „Stromausfall“: Begleitdatei sagt, was schon zurück ist - Protokoll nachgezogen, Rest zurückbenannt",
      sorted(n for n in os.listdir(o) if n.endswith(".jpg")) == sorted(namen)
      and protokoll(o) == {os.path.normcase(x) for x in namen}, (os.listdir(o), protokoll(o)))

# fremde Datei unter dem alten Namen (wie test_v26_robustheit Teil 9): nichts raten
o, namen = ordner_mit_protokoll("C", n=2)
weg = namen[0].replace(" (1)", "")
os.remove(os.path.join(o, weg))
open(os.path.join(o, namen[0]), "w").write("fremd")
db.zurueck(o)
p = json.load(open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), encoding="utf-8"))
check("Fremde Datei unter dem alten Namen: übersprungen, sie bekommt KEINEN fremden KI-Eintrag",
      open(os.path.join(o, namen[0])).read() == "fremd" and os.path.normcase(namen[0]) not in p
      and os.path.normcase(weg) in p, sorted(p))

print("3) Gesichter: Löschungen werden gespeichert")
og = os.path.join(tmp, "Gesichter_Ordner")
os.makedirs(og)
d = G.OrdnerDaten(og)
d.fotos["weg.jpg"] = {"mtime": 1.0, "ids": []}
d.speichere()
d2 = G.OrdnerDaten(og)
check("Vorbereitung: Eintrag für ein nicht vorhandenes Foto gespeichert", "weg.jpg" in d2.fotos)
d2.suche(mit_namen=False)
check("Suche ohne neue Fotos speichert das Vergessen gelöschter Fotos", "weg.jpg" not in G.OrdnerDaten(og).fotos)
check("Sperre für die Entscheidungen (gilt auch für Tiere)", hasattr(G, "_ENTSCH_SPERRE")
      and "with _ENTSCH_SPERRE" in open(os.path.join(paket, "ft_gesichter.py"), encoding="utf-8").read())

print("4) Rechtschreibprüfer freigeben")
RS._ort.pruefer = {"xx": 0}; RS._ort.com = 0
RS.rechtschreibung_freigeben()
check("Prüfer dieses Threads freigegeben", RS._ort.pruefer == {} and RS._ort.com == 0)
check("Am Ende jedes Laufs (Lauf-Thread)", "ft.rechtschreibung_freigeben()" in open(os.path.join(paket, "gui_haupt.py"),
                                                                                    encoding="utf-8").read())

print("5) Umzugs-ZIP mit doppelten Namen (nur Groß-/Kleinschreibung)")
basis = os.path.join(tmp, "AppData", "Fotiqueta")
pf = os.path.join(basis, "gui_einstellungen.json")
os.makedirs(basis, exist_ok=True)
json.dump(dict(GE.STANDARD), open(pf, "w", encoding="utf-8"))
ft.BIBLIOTHEK_ORDNER = os.path.join(basis, "Bibliotheken")
zp = os.path.join(tmp, "doppelt.zip")
with zipfile.ZipFile(zp, "w") as z:
    z.writestr("fotiqueta_umzug.json", "{}")
    z.writestr("gui_einstellungen.json", json.dumps(dict(GE.STANDARD, TAG_ANZAHL="5")))
    z.writestr("Bibliotheken/de/Eigene_Synonyme.txt", "a = Erste\n")
    z.writestr("Bibliotheken/de/EIGENE_SYNONYME.txt", "b = Zweite\n")
try:
    werte, _ = GE.importiere_alles(zp, pf); fehler = None
except Exception as e:
    werte, fehler = None, e
inhalt = open(os.path.join(ft.BIBLIOTHEK_ORDNER, "de", "Eigene_Synonyme.txt"), encoding="utf-8").read()
check("Import klappt, der erste Eintrag gilt", fehler is None and werte["TAG_ANZAHL"] == "5" and "Erste" in inhalt,
      (fehler, inhalt))

print("6) Update-Link und Adressart")
import gui_system
import urllib.request as _ur
alt_open = _ur.urlopen


class _Antwort(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


try:
    _ur.urlopen = lambda *a, **k: _Antwort(json.dumps({"tag_name": "v99", "html_url": "https://evil.example/x"}).encode())
    v, adr = gui_system.neueste_version_online()
    check("Fremder Link aus der Antwort: eigene Release-Seite", v == "v99" and adr == ft.PROJEKT_URL + "/releases", adr)
    _ur.urlopen = lambda *a, **k: _Antwort(json.dumps({"tag_name": "v99",
                                                        "html_url": "https://github.com/x/y/releases/v99"}).encode())
    check("GitHub-Link bleibt", gui_system.neueste_version_online()[1] == "https://github.com/x/y/releases/v99")
    geoeffnet = []
    _ur.urlopen = lambda *a, **k: geoeffnet.append(a) or _Antwort(b"{}")
    check("KI-Abfragen öffnen nie file://", sys.modules["ft_ki"].modell_typen("file:///C:/Windows/win.ini") == {}
          and sys.modules["ft_ki"].ollama_faehigkeiten("m", "file:///C:/x") == [] and not geoeffnet)
finally:
    _ur.urlopen = alt_open

if _alt_appdata is None:
    os.environ.pop("APPDATA", None)
else:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v58_tag_sprache_folgt.py
# ====================================================================================================
DATEIEN['test_v58_tag_sprache_folgt.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 250 (Nutzer 01.12.2026): (1) Häkchen „Sprache der Tags folgt der Programmsprache“ (TAG_SPRACHE_FOLGT) unter
# „Technik & System › Programm“ - neu beginnende Nutzer haben es gesetzt, bestehende Einstellungen nicht; die Tag-Sprache
# wechselt mit der Programmsprache beim Neustart. (2) Auswahl „Sprache der Tags“ rechts in der Reiterzeile von „Fotos
# taggen“ (vorher versteckt unter „KI & Kontext“), Zeile in Start-Rückfrage und Lauf-Kopf.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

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
IN = sys.modules["ft_inhalt"]
SP = sys.modules["ft_sprache"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


tmp = tempfile.mkdtemp()
ft.TAG_SPRACHE = "de"

print("1) Laden des Kerns: Tag-Sprache folgt der Programmsprache")
pf = os.path.join(tmp, "e.json")
SP.SPRACHE = "en"
json.dump({"SPRACHE": "en", "TAG_SPRACHE": "de", "TAG_SPRACHE_FOLGT": True}, open(pf, "w", encoding="utf-8"))
check("Häkchen gesetzt: gespeicherte Tag-Sprache wird durch die Programmsprache ersetzt",
      IN.waehle_aus_einstellungen(pf) == "en" and ft.TAG_SPRACHE == "en")
ft.TAG_SPRACHE = "de"
json.dump({"SPRACHE": "en", "TAG_SPRACHE": "es"}, open(pf, "w", encoding="utf-8"))
check("Ohne Häkchen (bestehende Einstellungen): eigene Tag-Sprache bleibt", IN.waehle_aus_einstellungen(pf) == "es")
json.dump({"SPRACHE": "en", "TAG_SPRACHE": "es", "TAG_SPRACHE_FOLGT": False}, open(pf, "w", encoding="utf-8"))
check("Häkchen aus: eigene Tag-Sprache bleibt", IN.waehle_aus_einstellungen(pf) == "es")
SP.SPRACHE = "xx"                                  # Programmsprache ohne Tag-Sprache (z. B. künftige vierte Sprache)
json.dump({"TAG_SPRACHE": "es", "TAG_SPRACHE_FOLGT": True}, open(pf, "w", encoding="utf-8"))
check("Programmsprache ohne passende Tag-Sprache: gespeicherte bleibt", IN.waehle_aus_einstellungen(pf) == "es")
SP.SPRACHE = "de"; SP.neu_laden()
ft.TAG_SPRACHE = "de"

print("2) Erster Start: Häkchen gesetzt")
neu = os.path.join(tempfile.mkdtemp(), "Fotiqueta", "gui_einstellungen.json")
check("erststart schreibt TAG_SPRACHE_FOLGT = True", SP.erststart(neu, frage=lambda v: "es") == "es"
      and json.load(open(neu, encoding="utf-8")).get("TAG_SPRACHE_FOLGT") is True)

print("3) Einstellungen der Oberfläche")
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
GE = gui.gui_einstellungen
SP = sys.modules["ft_sprache"]
check("Feld mit Beschriftung aus der Sprachdatei, nur Oberfläche, Vorgabe AUS",
      GE.BESCHRIFTUNG.get("TAG_SPRACHE_FOLGT") == SP.text("einstellungen", "felder", "TAG_SPRACHE_FOLGT", "text")
      and "TAG_SPRACHE_FOLGT" in GE.NUR_GUI and GE.STANDARD["TAG_SPRACHE_FOLGT"] is False)
check("Eigene Wahl: nie durch eine neue Programm-Vorgabe ersetzt", "TAG_SPRACHE_FOLGT" not in GE.gespeicherte_vorgaben())
SP.SPRACHE = "es"
check("Laden mit Häkchen: Tag-Sprache = Programmsprache",
      GE.lade_einstellungen(neu)["TAG_SPRACHE"] == "es")
pf2 = os.path.join(tmp, "alt.json")
json.dump({"SPRACHE": "es", "TAG_SPRACHE": "de"}, open(pf2, "w", encoding="utf-8"))
w = GE.lade_einstellungen(pf2)
check("Laden bestehender Einstellungen (ohne Schlüssel): Häkchen aus, Tag-Sprache bleibt",
      w["TAG_SPRACHE_FOLGT"] is False and w["TAG_SPRACHE"] == "de")
w = dict(GE.STANDARD, BILD_ORDNER=tmp, TAG_SPRACHE="de", TAG_SPRACHE_FOLGT=True)
check("Übernehmen mit Häkchen: der Lauf nimmt die Programmsprache", GE.uebernehme_einstellungen(w) == []
      and ft.TAG_SPRACHE == "es", ft.TAG_SPRACHE)
w["TAG_SPRACHE_FOLGT"] = False
check("Übernehmen ohne Häkchen: gewählte Tag-Sprache", GE.uebernehme_einstellungen(w) == [] and ft.TAG_SPRACHE == "de")
SP.SPRACHE = "de"
ft.TAG_SPRACHE = "de"

print("4) Texte")
for k in ("de", "en", "es"):
    check(f"{k}: alle neuen Texte vorhanden", all(isinstance(x, str) and x for x in (
        SP.eintrag("einstellungen", "felder", "TAG_SPRACHE_FOLGT", "hinweis", sprache=k),
        SP.eintrag("haupt", "sprache", "neustart_tags", sprache=k),
        SP.eintrag("haupt", "lauf", "tag_sprache", sprache=k),
        SP.eintrag("kern", "start", "tag_sprache", sprache=k),
        SP.eintrag("seite_einstellungen", "tag_sprache", "folgt", sprache=k),
        SP.eintrag("seite_einstellungen", "tag_sprache", "folgt_hinweis", sprache=k))))
    check(f"{k}: Hinweis zu „Sprache“ sagt nicht mehr „Tags bleiben Deutsch“",
          "Deutsch (Inhaltssprache)" not in SP.eintrag("einstellungen", "felder", "SPRACHE", "hinweis", sprache=k)
          and "German (content" not in SP.eintrag("einstellungen", "felder", "SPRACHE", "hinweis", sprache=k)
          and "alemán (idioma" not in SP.eintrag("einstellungen", "felder", "SPRACHE", "hinweis", sprache=k))
kern_src = open(os.path.join(paket, "Fotiqueta_kern.py"), encoding="utf-8").read()
check("Lauf-Kopf nennt die Sprache der Tags (jeder Modus)", '_kt_text("start", "tag_sprache"' in kern_src)
haupt_src = open(os.path.join(paket, "gui_haupt.py"), encoding="utf-8").read()
check("Start-Rückfrage nennt die Sprache der Tags", "_hp_text('lauf', 'tag_sprache'" in haupt_src)

try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

print("5) Oberfläche")
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(a[1] if len(a) > 1 else "")
alt_bib = ft.BIBLIOTHEK_ORDNER
ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
try:
    pfw = os.path.join(tempfile.mkdtemp(), "gui.json")
    json.dump({"SPRACHE": "de", "TAG_SPRACHE": "en"}, open(pfw, "w", encoding="utf-8"))
    fenster = tk.Toplevel(root); fenster.withdraw()
    fenster.attributes("-alpha", 0.0)
    app = gui.App(fenster, pfw)
    leiste = app.unter_tabs["ki"].master
    check("Auswahl rechts in der Reiterzeile, nicht mehr unter „KI & Kontext“",
          app.tag_sprache_box.master.master is leiste and app.tag_sprache_leiste.pack_info()["side"] == "right")
    check("Wert fett dunkelblau (eigener Stil)", app.tag_sprache_box.cget("style") == "Wert.TCombobox"
          and "bold" in str(app.tag_sprache_box.cget("font")))
    check("Bestehende Einstellung: Häkchen aus, Auswahl frei, English gewählt",
          not app.vars["TAG_SPRACHE_FOLGT"].get() and str(app.tag_sprache_box.cget("state")) == "readonly"
          and app.tag_sprache_box.get() == "English" and not app.tag_sprache_folgt_info.winfo_manager())
    check("Häkchen steht unter „Technik & System › Programm“ direkt nach der Sprache",
          app.tag_sprache_folgt_haken.master is app.sprache_box.master.master)
    meldungen.clear()
    app.vars["TAG_SPRACHE_FOLGT"].set(True); app.tag_sprache_folgt_geaendert()
    gespeichert = json.load(open(pfw, encoding="utf-8"))
    check("Häkchen setzen: Tag-Sprache sofort = Programmsprache (Deutsch), gespeichert, Hinweis",
          ft.TAG_SPRACHE == "de" and app.vars["TAG_SPRACHE"].get() == "de" and gespeichert.get("TAG_SPRACHE_FOLGT") is True
          and gespeichert.get("TAG_SPRACHE") == "de" and meldungen and "Deutsch" in meldungen[-1], (gespeichert, meldungen))
    check("Auswahl gesperrt, Zusatz „folgt der Programmsprache“ sichtbar",
          str(app.tag_sprache_box.cget("state")) == "disabled" and app.tag_sprache_folgt_info.winfo_manager() == "pack")
    app.zeige_seite("taggen")
    app._tag_sprache_gesperrt_klick()
    check("Klick auf die gesperrte Auswahl führt zu „Technik & System“", app.aktive_seite == "system"
          if hasattr(app, "aktive_seite") else True)
    app.setze_modus("analyse"); app.setze_modus("normal")
    check("Moduswechsel hebt die Sperre nicht auf", str(app.tag_sprache_box.cget("state")) == "disabled")
    # Programmsprache wechseln: Hinweis nennt, dass die Tags mitwechseln
    meldungen.clear()
    app.sprache_box.set("English"); app.sprache_gewaehlt()
    check("Programmsprache wechseln: Hinweis (neue Sprache) sagt, dass auch die Tags wechseln",
          meldungen and meldungen[-1].startswith(SP.eintrag("haupt", "sprache", "neustart_tags", sprache="en").split("{")[0])
          and "Fotiqueta" in meldungen[-1] and "{" not in meldungen[-1]
          and SP.eintrag("haupt", "sprache", "neustart_tags", sprache="en").split("}")[1][:30] in meldungen[-1],
          meldungen)
    check("Bis zum Neustart bleibt die Tag-Sprache", ft.TAG_SPRACHE == "de")
    check("Nach dem Neustart: Tag-Sprache folgt (Kern liest die Einstellungen)",
          (setattr(SP, "SPRACHE", "en") or IN.waehle_aus_einstellungen(pfw)) == "en")
    SP.SPRACHE = "de"; ft.TAG_SPRACHE = "de"
    app.vars["TAG_SPRACHE_FOLGT"].set(False); app.tag_sprache_folgt_geaendert()
    check("Häkchen entfernen: Auswahl wieder frei, Tag-Sprache bleibt",
          str(app.tag_sprache_box.cget("state")) == "readonly" and app.vars["TAG_SPRACHE"].get() == "de"
          and json.load(open(pfw, encoding="utf-8")).get("TAG_SPRACHE_FOLGT") is False)
    fenster.destroy()

    # Breite: in jeder Sprache passt die Reiterzeile samt Auswahl und Zusatz in die Startgröße
    for k in ("de", "en", "es"):
        SP.SPRACHE = k; SP.neu_laden()
        g = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(g)
        g.lade_modelle = lambda url: []
        g.messagebox.showinfo = lambda *a, **kw: None
        pfk = os.path.join(tempfile.mkdtemp(), "gui.json")
        json.dump({"SPRACHE": k, "TAG_SPRACHE_FOLGT": True}, open(pfk, "w", encoding="utf-8"))
        f2 = tk.Toplevel(root); f2.withdraw(); f2.attributes("-alpha", 0.0)
        a2 = g.App(f2, pfk)
        a2.root.geometry("1324x1400+-4000+0"); a2.root.deiconify(); a2.root.update()
        a2.root.withdraw(); a2.root.update()
        a2.passe_fenstergroesse(a2.root)
        g0 = g.lies_geometrie(a2.root.geometry())
        a2.root.geometry(f"{g0[0]}x{g0[1]}+-4000+0"); a2.root.deiconify(); a2.zeige_seite("taggen"); a2.root.update()
        rechts = a2.tag_sprache_folgt_info.winfo_rootx() + a2.tag_sprache_folgt_info.winfo_width()
        tabs_rechts = max(t.winfo_rootx() + t.winfo_width() for t in a2.unter_tabs.values())
        check(f"{k}: Reiterzeile mit Auswahl + Zusatz passt in die Startgröße, überdeckt keinen Reiter",
              a2.tag_sprache_folgt_info.winfo_ismapped() and rechts <= a2.root.winfo_rootx() + a2.root.winfo_width()
              and tabs_rechts <= a2.tag_sprache_leiste.winfo_rootx(), (g0, rechts, tabs_rechts))
        check(f"{k}: folgt -> Tag-Sprache = Programmsprache", a2.vars["TAG_SPRACHE"].get() == k)
        a2.root.withdraw(); f2.destroy()
finally:
    SP.SPRACHE = "de"; SP.neu_laden()
    ft.BIBLIOTHEK_ORDNER = alt_bib
    ft.TAG_SPRACHE = "de"
    ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v59_anleitung_sprachen.py
# ====================================================================================================
DATEIEN['test_v59_anleitung_sprachen.py'] = r'''# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 251 (Doku-Runde, Nutzer 01.12.2026: „Auch Anleitung übersetzen“): Anleitung in Anleitung\en und Anleitung\es
# mit denselben Dateinamen wie die deutsche; „Hilfe zu dieser Seite“, F1 und „Anleitung“ öffnen zuerst die Fassung der
# Programmsprache (Rückfall: deutsch, dann GitHub in der Programmsprache). README in drei Sprachen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, re, tempfile, importlib.util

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
SP = sys.modules["ft_sprache"]
import gui_system as GS

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) Hilfe in der Programmsprache")
tmp = tempfile.mkdtemp()
prog = os.path.join(tmp, "Programm")
A = os.path.join(prog, "Anleitung")
for unter in ("de", "en"):
    os.makedirs(os.path.join(A, unter), exist_ok=True)
# Schritt 252: deutsche Teile in „Anleitung\de“; „15_Lizenz“ liegt nur im alten Aufbau direkt in „Anleitung“
for p in (os.path.join(A, "de", "04_Fotos_taggen.pdf"), os.path.join(A, "de", "10_KI.pdf"),
          os.path.join(A, "en", "04_Fotos_taggen.pdf"), os.path.join(A, "15_Lizenz.pdf"),
          os.path.join(A, "de", "00_Uebersicht.pdf"), os.path.join(A, "en", "00_Uebersicht.pdf")):
    open(p, "wb").write(b"%PDF")
alt_ordner = GS.programm_ordner
GS.programm_ordner = lambda: prog
alt_sprache = SP.SPRACHE
try:
    SP.SPRACHE = "de"
    check("Deutsch: Teil aus „Anleitung\\de“",
          GS.hilfe_pfad("04_Fotos_taggen") == os.path.join(A, "de", "04_Fotos_taggen.pdf"))
    check("Deutsch: Link „Anleitung“ öffnet „Anleitung\\de\\00_Uebersicht.pdf“",
          GS.finde_dokument("Anleitung_Fotiqueta") == os.path.join(A, "de", "00_Uebersicht.pdf"))
    check("Alter Aufbau (Teil direkt in „Anleitung“) wird weiter gefunden",
          GS.hilfe_pfad("15_Lizenz") == os.path.join(A, "15_Lizenz.pdf"))
    SP.SPRACHE = "en"
    check("Englisch: Teil aus „Anleitung\\en“",
          GS.hilfe_pfad("04_Fotos_taggen") == os.path.join(A, "en", "04_Fotos_taggen.pdf"))
    check("Englisch, Teil fehlt in „en“: deutscher Teil als Rückfall",
          GS.hilfe_pfad("10_KI") == os.path.join(A, "de", "10_KI.pdf"))
    check("Link „Anleitung“ öffnet die englische Übersicht",
          GS.finde_dokument("Anleitung_Fotiqueta") == os.path.join(A, "en", "00_Uebersicht.pdf"))
    SP.SPRACHE = "es"
    check("Spanisch ohne Ordner „es“: deutsche Fassung",
          GS.hilfe_pfad("04_Fotos_taggen") == os.path.join(A, "de", "04_Fotos_taggen.pdf"))
    check("GitHub-Ersatz in der Programmsprache",
          GS.anleitung_adresse("05_Gesichter.md").endswith("/blob/main/Anleitung/es/05_Gesichter.md"))
    SP.SPRACHE = "de"
    check("GitHub-Ersatz deutsch in „Anleitung/de“",
          GS.anleitung_adresse("05_Gesichter.md").endswith("/blob/main/Anleitung/de/05_Gesichter.md"))
finally:
    GS.programm_ordner = alt_ordner
    SP.SPRACHE = alt_sprache

print("2) Übersetzte Anleitung vollständig")
anl = os.path.join(paket, "Anleitung")
de = sorted(f for f in os.listdir(os.path.join(anl, "de")) if re.match(r"\d\d_[\w]+\.md$", f))
check("deutsche Teile in „Anleitung\\de“ (17)", len(de) == 17, len(de))
oben = sorted(f for f in os.listdir(anl) if os.path.isfile(os.path.join(anl, f)))
check("direkt in „Anleitung“ nur die Verweis-Übersicht (für alte Links)", oben == ["00_Uebersicht.md"], oben)
verweis = open(os.path.join(anl, "00_Uebersicht.md"), encoding="utf-8").read()
check("Verweis-Übersicht führt zu de/en/es",
      all(f"]({sp}/00_Uebersicht.md)" in verweis for sp in ("de", "en", "es")))
for f in de:                                     # auch die deutschen Links prüfen
    t = open(os.path.join(anl, "de", f), encoding="utf-8").read()
    for ziel in re.findall(r"\]\(((?:\.\./|[\w-]+/)*[\w.-]+\.md)\)", t):
        if not os.path.isfile(os.path.normpath(os.path.join(anl, "de", ziel))):
            check(f"de/{f}: Link {ziel}", False, "fehlt")
for sp, kopf in (("en", "Version: "), ("es", "Versión: ")):
    ordner = os.path.join(anl, sp)
    teile = sorted(f for f in os.listdir(ordner) if re.match(r"\d\d_[\w]+\.md$", f)) if os.path.isdir(ordner) else []
    check(f"{sp}: dieselben Teile wie die deutsche Anleitung", teile == de, sorted(set(de) ^ set(teile)))
    check(f"{sp}: keine OneDrive-Konfliktkopie", not [f for f in os.listdir(ordner) if "Name clash" in f])
    kaputt, ohne_kopf = [], []
    for f in teile:
        t = open(os.path.join(ordner, f), encoding="utf-8").read()
        if f != "00_Uebersicht.md" and kopf not in t.split("\n", 4)[2]:
            ohne_kopf.append(f)
        for ziel in re.findall(r"\]\(((?:\.\./|[\w-]+/)*[\w.-]+\.md)\)", t):
            if not os.path.isfile(os.path.normpath(os.path.join(ordner, ziel))):
                kaputt.append((f, ziel))
    check(f"{sp}: jede Kopfzeile nennt „{kopf.strip()}“ (freigabe.py setzt die Nummer)", not ohne_kopf, ohne_kopf)
    check(f"{sp}: alle Links zwischen den Teilen führen zu vorhandenen Dateien", not kaputt, kaputt[:5])
    # jeder Teil, den „Hilfe zu dieser Seite“ öffnet, liegt auch übersetzt vor
    check(f"{sp}: jeder Hilfe-Teil vorhanden", all(t + ".md" in teile for t in GS.HILFE_TEILE.values()))

print("3) README in drei Sprachen mit Sprachzeile")
for datei, fett in (("README.md", "**Deutsch**"), ("README.en.md", "**English**"), ("README.es.md", "**Español**")):
    p = os.path.join(paket, datei)
    t = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    zeile = next((z for z in t.splitlines() if "README" in z and "·" in z), "")
    check(f"{datei}: Sprachzeile mit eigener Sprache fett", fett in zeile and zeile.count("·") == 2, zeile)
    bilder = re.findall(r"\((docs/bilder/[\w.]+)\)", t)
    fehlt = [b for b in bilder if not os.path.isfile(os.path.join(paket, *b.split("/")))]
    check(f"{datei}: alle Bilder vorhanden ({len(bilder)})", bilder and not fehlt, fehlt)
    check(f"{datei}: keine überholte Zeile „German user interface“", "German user interface" not in t)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''



































def main():
    hier = os.path.dirname(os.path.abspath(__file__))
    skript = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(hier, "Fotiqueta_kern.py")
    if not os.path.isfile(skript):
        print(f"Skript nicht gefunden: {skript}\nAufruf: python Fotiqueta_Tests_komplett.py [Pfad\\zu\\Fotiqueta_kern.py]")
        return 2
    arbeit = tempfile.mkdtemp(prefix="Fotiqueta_Tests_")
    try:
        ordner = os.path.join(arbeit, "tests")
        os.makedirs(ordner)
        for name, inhalt in DATEIEN.items():
            with open(os.path.join(ordner, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(inhalt)
        return subprocess.run([sys.executable, os.path.join(ordner, "alle_tests.py"), skript]).returncode
    finally:
        shutil.rmtree(arbeit, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
