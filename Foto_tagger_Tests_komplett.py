"""
Foto_tagger - ALLE Tests in EINER Datei (fuer Upload-Grenzen, z. B. max. 10 Dateien bei Gemini).
Gilt für die Version, die in Foto_tagger_kern.py (VERSION) steht - hier bewusst keine feste Nummer.

Aufruf (im selben Ordner liegen Foto_tagger_kern.py, die Module ft_*.py, Foto_tagger_GUI.py, foto_backups.py und
dateinamen_bereinigen.py - sonst fehlen die Tests der Oberfläche und der Sicherungen):
    python Foto_tagger_Tests_komplett.py
oder mit anderem Skript:
    python Foto_tagger_Tests_komplett.py C:\\Pfad\\zu\\Foto_tagger_kern.py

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
Testpaket fuer Foto_tagger - startet alle Tests und fasst das Ergebnis zusammen.

Aufruf (im Ordner, in dem Foto_tagger_kern.py liegt):
    python tests\\alle_tests.py
oder mit anderem Skript:
    python tests\\alle_tests.py C:\\Pfad\\zu\\Foto_tagger_kern.py

Die Tests brauchen KEIN LM Studio und arbeiten nur in temporaeren Ordnern - echte Fotos werden nie veraendert.
Ausnahme test_integration_exiftool.py: nutzt dein ECHTES ExifTool (und Pillow); fehlt es, wird er uebersprungen.
"""
import os
import re
import sys
import glob
import subprocess

hier = os.path.dirname(os.path.abspath(__file__))
skript = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.abspath(os.path.join(hier, "..", "Foto_tagger_kern.py"))
if not os.path.isfile(skript):
    print(f"Skript nicht gefunden: {skript}\nAufruf: python tests\\alle_tests.py [Pfad\\zu\\Foto_tagger_kern.py]")
    sys.exit(2)

# Eigener Temp-Ordner für die Tests: Die Sperre gegen Doppelstart (Foto_tagger.lock im Temp-Ordner) eines gerade
# laufenden Foto-Taggers stört die Tests dann nicht - und die Tests stören ihn nicht.
import tempfile
test_temp = tempfile.mkdtemp(prefix="Foto_tagger_Tests_temp_")
# Auch APPDATA umlenken: Tests der Oberfläche schreiben so nie in die echten Einstellungen oder Bibliotheken.
umgebung = dict(os.environ, FOTO_TAGGER_SKRIPT=skript, PYTHONIOENCODING="utf-8", PYTHONUTF8="1",
                TEMP=test_temp, TMP=test_temp, APPDATA=os.path.join(test_temp, "AppData"))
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
sys.exit(0 if not summe_fehler else 1)
'''

# ====================================================================================================
# tests/test_integration_exiftool.py
# ====================================================================================================
DATEIEN['test_integration_exiftool.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
"""
INTEGRATIONSTEST mit ECHTEM ExifTool (läuft auf deinem PC).

Erzeugt eigene kleine Testbilder (JPEG, PNG, WebP) in einem Temp-Ordner, lässt das Skript sie taggen und liest
danach mit ExifTool zurück, was WIRKLICH in den Dateien steht. LM Studio wird nicht gebraucht: die KI-Antwort ist
fest vorgegeben. Deine echten Fotos werden nicht angefasst.

Geprüft wird: Schlagwörter (XMP/IPTC), Komma-Tags, digiKam-TagsList, Lightroom-HierarchicalSubject, Personen,
Beschreibung, Marker (nur einmal), Dateidatum (-P), Sicherung, "Unverändert" beim zweiten Lauf, Ersetzen der
KI-Tags beim dritten Lauf, Vergleichsmodus ohne Änderung, Schreibfehler bei schreibgeschützter Datei.

Braucht: ExifTool (im PATH oder Umgebungsvariable FOTO_TAGGER_EXIFTOOL) und Pillow. Fehlt etwas: übersprungen.
"""
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, csv, glob, json, time, stat, shutil, hashlib, tempfile, subprocess, importlib.util, contextlib


def ueberspringen(grund):
    print(f"ÜBERSPRUNGEN: {grund}")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)


EXIFTOOL = os.environ.get("FOTO_TAGGER_EXIFTOOL") or shutil.which("exiftool")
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
basis = tempfile.mkdtemp(prefix="Foto_tagger_Integrationstest_")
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
DATEIEN['test_v07_ki_tags_journal.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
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
DATEIEN['test_v08_ort_unveraendert.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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

MARKER = ["ExifTool (Foto_tagger)"]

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
    return tmp, os.path.join(tmp, "Foto_tagger_KI_Tags.json")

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

tmp, pp = szenario()
ft.GPS_ZU_ORT_AUFLOESEN = True
meta = {"Subject": ["Hund"], "GPSLatitude": 47.2, "GPSLongitude": 11.4}
with stumm(): lauf(tmp, pp, meta, ["Katze"], ortsdaten={"ort": "Rad", "bundesland": "Tirol", "land": "Österreich"})
check("Mit Ortsdaten: Ortstags kommen aus der Auflösung", {"Rad", "Tirol", "Österreich", "Katze"} <= set(meta["Subject"]), meta["Subject"])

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

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v09_denkmodelle_ordnerwahl.py
# ====================================================================================================
DATEIEN['test_v09_denkmodelle_ordnerwahl.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
ft.lese_alle_metadaten = lambda o: {os.path.normpath(bild): {"SourceFile": bild, "Subject": ["Urlaub2020", "Hund"], "Keywords": ["Urlaub2020", "Hund"],
                                                              "HistorySoftwareAgent": "ExifTool (Foto_tagger)"}}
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

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v10_sicherung_hierarchie.py
# ====================================================================================================
DATEIEN['test_v10_sicherung_hierarchie.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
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
'''

# ====================================================================================================
# tests/test_v11_atomare_sicherung.py
# ====================================================================================================
DATEIEN['test_v11_atomare_sicherung.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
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
'''

# ====================================================================================================
# tests/test_v12_vergleich_grenzen.py
# ====================================================================================================
DATEIEN['test_v12_vergleich_grenzen.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
                                            "HistorySoftwareAgent": "ExifTool (Foto_tagger)"}, **(meta_extra or {}))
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
check("Standard-Regeln vorhanden", len(importlib.util.module_from_spec(spec).__dict__) >= 0 and "Bildschirmen" in open(os.path.join(os.path.dirname(SKRIPT), "ft_einstellungen.py"), encoding="utf-8").read())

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
DATEIEN['test_v13_kleinkorrekturen.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
tmp, bilder = ordner({"HistorySoftwareAgent": "ExifTool (Foto_tagger)"})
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
DATEIEN['test_v14_bildgroesse.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft mit ECHTEM Pillow, wie groß die Kopie für die KI ist (MAX_BILDSEITE) - und dass das Foto unverändert bleibt.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
DATEIEN['test_v14_korrekturen.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
      ft.parse_ki_antwort('{"hinweis": 1} {"beschreibung": "y", "tags": ["Igel", "Laub"]}', vm) == ("Y", ["Igel", "Laub"]))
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
DATEIEN['test_v15_aufnahmezeit_ort_synonyme.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft die Neuerungen aus v15: Aufnahmezeit an die KI, Ortsnamen-Vorsilben, erweiterte Synonyme,
# einmaliges Ergänzen der Synonyme in gespeicherten Oberflächen-Einstellungen, Probelauf-Restzeit.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
    if ft.KATEGORIEN_NACHFRAGE_TEXT in prompt:
        return "Jugendliche mit Kerzen vor einem Haus.", ["Firmung", "Jugendliche", "Kerze", "Haus"]
    return "Gruppe vor einem Haus.", ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]
satz = ft.hauptkategorien_satz()
check("Nachfrage-Anfrage: ohne Hauptkategorien-Liste, mit Zusatz am Ende",
      satz and satz in ft.baue_prompt([]) and satz not in ft.nachfrage_prompt(ft.baue_prompt([]) + " Ordner X.")
      and ft.nachfrage_prompt(ft.baue_prompt([]) + " Ordner X.").endswith(" Ordner X." + ft.KATEGORIEN_NACHFRAGE_TEXT))
ft.analysiere_bild = ki_schablone_dann_gut
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Nachfrage: zwei Anfragen, die zweite mit dem Zusatz und ohne die Liste",
      len(anfragen) == 2 and ft.KATEGORIEN_NACHFRAGE_TEXT in anfragen[1] and ft.KATEGORIEN_NACHFRAGE_TEXT not in anfragen[0]
      and satz in anfragen[0] and satz not in anfragen[1], len(anfragen))
check("Nachfrage erfolgreich: konkrete Tags der zweiten Antwort, die 2 Oberbegriffe der ersten hinten dran",
      zz.get("KI_Antwort_Tags") == "Firmung, Jugendliche, Kerze, Haus, Familie, Freunde"
      and zz.get("Neu_Beschreibung") == "Jugendliche mit Kerzen vor einem Haus.", zz)
check("Nachfrage erfolgreich: Hinweis 'Nachgefragt', nicht auf der Liste 'Bitte ansehen'",
      "Nachgefragt" in zz.get("Hinweis", "") and ft.grund_zum_ansehen(zz) is None, zz.get("Hinweis"))
def ki_nachfrage_fehler(pfad, modell, prompt, vmap):
    anfragen.append(prompt)
    if ft.KATEGORIEN_NACHFRAGE_TEXT in prompt:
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
r = ft.bereinige_ki_tags(["Palmen"], {"palmen": "Palmen"})
check("Begriffe aus dem Bestand bleiben (Palmen nicht verändert)", r == ["Palmen"], r)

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
gui_datei = os.path.join(paket, "Foto_tagger_GUI.py")
try:
    import tkinter  # noqa: F401
    gui_da = os.path.isfile(gui_datei)
except ImportError:
    gui_da = False
if not gui_da:
    print("  (Oberfläche/tkinter nicht vorhanden - Teil 6 und 7 entfallen)")
else:
    ft.AUFNAHMEZEIT_AN_KI = True; ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]   # Standard wie im Skript
    sys.modules["Foto_tagger_kern"] = ft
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
    check("Neue Felder haben Standardwerte", w2["AUFNAHMEZEIT_AN_KI"] is True and w2["ORTSNAMEN_VORSILBEN_ENTFERNEN"] == "Parroquia"
          and w2["TAGESZEIT_PRUEFEN"] is True)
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
    check("Fenstertitel V26.11.23", gui.TITEL == "Foto_tagger V26.11.23")

    print("7) Oberfläche: Restzeit beim Probelauf")
    class W:
        def __init__(s): s.w = {}
        def configure(s, **k): s.w.update(k)
    uhr = [1000.0]
    gui.time.time = lambda: uhr[0]
    o = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                              erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.ft.PROBELAUF_ANZAHL = 100
    gui.App.aktualisiere_fortschritt(o, "Bestandsaufnahme: 1352 Bilder")
    for nr in range(1, 4):
        uhr[0] += 1; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Übersprungen (Marker)] a.jpg")
    for nr in range(4, 36):
        uhr[0] += 45; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Vergleich] b.jpg -> T [x]")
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
    gui.App.aktualisiere_fortschritt(o2, "Bestandsaufnahme: 26 Bilder")
    for nr in range(1, 13):
        uhr[0] += 4.2; gui.App.aktualisiere_fortschritt(o2, f"[{nr}/26] [Vergleich] b.jpg -> T [x]")
    t2 = o2.fortschritt_text.w.get("text", "")
    check("Normaler Lauf: 'Bild 12 von 26  -  ca. 4,2 s je Bild  -  ca. 58 s verbleibend'",
          t2 == "Bild 12 von 26  -  ca. 4,2 s je Bild  -  ca. 58 s verbleibend", t2)
    o3 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o3, "[1/26] [Vergleich] b.jpg -> T [x]")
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
    check("Fortschritt liest '[1.200/34.527]'", gui.lese_fortschritt("[1.200/34.527] [Fertig] a.jpg") == (1200, 34527))
    check("Fortschritt liest 'Bestandsaufnahme: 34.527 Bilder'",
          gui.lese_fortschritt("Bestandsaufnahme: 34.527 Bilder | Offen: 3") == (None, 34527))
    o4 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o4, "[1.200/34.527] [Fertig] a.jpg -> T [x]")
    check("Fortschrittszeile mit Tausenderpunkt", o4.fortschritt_text.w.get("text", "").startswith("Bild 1.200 von 34.527"),
          o4.fortschritt_text.w)
    gui.ft.PROBELAUF_ANZAHL = 2000
    o5 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o5, "[1.500/34.527] [Vergleich] a.jpg -> T [x]")
    check("Probelauf zählt auch Zeilen mit Tausenderpunkt",
          o5.fortschritt_text.w.get("text", "").startswith("Probelauf: 1 von 2.000 Bildern  (Bild 1.500 von 34.527"),
          o5.fortschritt_text.w)
    gui.ft.PROBELAUF_ANZAHL = 0
    text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 1.234, Fehler KI: 1.001",
                                             "gesichert": 1234, "ansehen": 1500}, "normal", True)
    check("Zusammenfassung liest Zahlen mit Punkt (Fehler 1.001 -> Warnung) und zeigt Punkte",
          warnen and "Sicherung: 1.234 Foto(s)" in text and "Bitte ansehen: 1.500 Foto(s)" in text, text)
    check("Statuszeile übernimmt Punkte",
          gui.umbenennen_zusammenfassung("Umbenannt: 1.234 | Fehler: 0")[1][0][0] == "Umbenannt: 1.234")
    check("Läufe-Text und Größe mit Punkt",
          (gui.laeufe_text(1200), fbk.groesse_text(1234.5 * 1024 ** 3), fbk.groesse_text(500))
          == ("1.200 Läufe", "1.234,5 GB", "500 Bytes"), (gui.laeufe_text(1200), fbk.groesse_text(1234.5 * 1024 ** 3)))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v15_dateinamen_reiter.py
# ====================================================================================================
DATEIEN['test_v15_dateinamen_reiter.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Dateinamen" der Oberfläche mit ECHTEM Fenster (tkinter): Plan, Umbenennen, Rückgängig, Sperre.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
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
          open(os.path.join(ordner, "Foto_tagger_KI_Tags.json"), "w", encoding="utf-8"))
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
check("Fünf Knöpfe im Reiter (mit 'Protokollordner öffnen')", len(app.dateinamen_knoepfe) == 5
      and app.dateinamen_knoepfe[-1].cget("text") == "Protokollordner öffnen")
# Ausgabefenster muss in der Startgröße sichtbar sein (größere Reiter hatten es aus dem Fenster gedrückt)
fenster.deiconify(); fenster.update_idletasks()
_ende = time.time() + 1.5
while time.time() < _ende:
    fenster.update(); time.sleep(0.05)
check("Ausgabefenster in Startgröße sichtbar (mind. 100 Pixel)", app.log.winfo_height() >= 100,
      f"{app.log.winfo_height()} px bei Fensterhöhe {fenster.winfo_height()}")
fenster.withdraw()

print("1b) Protokollordner öffnen (Schritt 57)")
geoeffnet = []
gui.oeffne = lambda p: geoeffnet.append(p)
antworten.clear(); app.dateinamen_protokolle_oeffnen()
check("Noch keine Protokolle: Hinweis, nichts geöffnet, nichts angelegt", not geoeffnet
      and any("noch keine Protokolle" in a for a in antworten) and not os.path.exists(db.PROTOKOLL_WURZEL), antworten)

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
antworten.clear()
app.dateinamen_umbenennen(); warte()
check("Rückfrage mit Anzahl gestellt", any("3 Datei(en)" in a for a in antworten), antworten)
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
_t = gui.umbenennen_zusammenfassung("Umbenannt: 5 | Fehler: 2 | KI-Protokoll-Einträge umgestellt: 1")
check("Mit Fehlern: roter Hinweis statt 'ohne Fehler'", _t and _t[0][0][1] == "fehler" and "2 Datei" in _t[0][0][0], _t)
check("Andere Zeilen unverändert", gui.umbenennen_zusammenfassung("Umzubenennen: 3 Bild-/Videodateien") is None)
prot = json.load(open(os.path.join(ordner, "Foto_tagger_KI_Tags.json"), encoding="utf-8"))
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
prot = json.load(open(os.path.join(ordner, "Foto_tagger_KI_Tags.json"), encoding="utf-8"))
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

print("7) CSV-Berichte des Foto-Taggers bekommen ein '_' (Schritt 56)")
b = os.path.join(ordner, "2020")
for n in ("Tagging_Auswertung_2026-01-01_10-00-00.csv", "Tagging_Vergleich_2026-01-02_10-00-00_test.csv",
          "Modellvergleich_Uebersicht.csv", "Modellvergleich_Uebersicht_2026-01-03_10-00-00.csv",
          "Liste.csv", "Mein_Tagging_Auswertung_x.csv"):
    open(os.path.join(b, n), "w").write(n)
open(os.path.join(ordner, "Modellvergleich_Uebersicht.csv"), "w").write("alt")       # neue gibt es schon:
open(os.path.join(ordner, "_Modellvergleich_Uebersicht.csv"), "w").write("neu")      # -> nicht umbenennen
vorher = sorted(os.listdir(b))
check("Häkchen im Reiter, Standard an", app.berichte_voranstellen.get() is True)
app.berichte_voranstellen.set(False)
antworten.clear(); app.dateinamen_umbenennen(); warte()
check("Häkchen aus: Berichte bleiben", sorted(os.listdir(b)) == vorher and any("Nichts umzubenennen" in a for a in antworten),
      (os.listdir(b), antworten))
app.berichte_voranstellen.set(True)
antworten.clear(); app.dateinamen_plan(); warte()
check("Plan nennt die Berichte getrennt", "0 Bild-/Videodateien und 4 Bericht(e)" in log(), log()[-500:])
check("Hinweis: Übersicht mit '_' gibt es schon", "_Modellvergleich_Uebersicht.csv“ gibt es schon" in log(), log()[-500:])
antworten.clear(); app.dateinamen_umbenennen(); warte()
check("Vier Berichte mit '_', andere CSV unverändert", sorted(os.listdir(b)) == sorted([
    "_Tagging_Auswertung_2026-01-01_10-00-00.csv", "_Tagging_Vergleich_2026-01-02_10-00-00_test.csv",
    "_Modellvergleich_Uebersicht.csv", "_Modellvergleich_Uebersicht_2026-01-03_10-00-00.csv",
    "Liste.csv", "Mein_Tagging_Auswertung_x.csv", "sauber.jpg"]), sorted(os.listdir(b)))
check("Bei Namensgleichheit nichts umbenannt", open(os.path.join(ordner, "Modellvergleich_Uebersicht.csv")).read() == "alt"
      and open(os.path.join(ordner, "_Modellvergleich_Uebersicht.csv")).read() == "neu")
check("Foto-Tagger liest alte und neue Auswertungen", len(ft.alte_auswertungen(ordner)) == 1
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
json.dump({"neu.jpg": {"subject": ["Hund"]}}, open(os.path.join(bo, "Foto_tagger_KI_Tags.json"), "w", encoding="utf-8"))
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
open(os.path.join(bo, "Foto_tagger_KI_Tags.json.journal"), "w").write("")
check("Offenes Journal: ältere Auswertungen bleiben (Inhalt des Protokolls unsicher)",
      not any(AUS in z["Datei"] for z in db.plane_berichte(bo)[0] for AUS in ("Auswertung",)), db.plane_berichte(bo)[0])
os.remove(os.path.join(bo, "Foto_tagger_KI_Tags.json.journal"))
papierkorb = []
db.in_papierkorb = lambda p: (papierkorb.append(os.path.basename(p)), os.remove(p))
app.vars["BILD_ORDNER"].set(bo); antworten.clear(); papierkorb.clear()
app.berichte_aufraeumen(); warte()
check("Oberfläche: Plan im Fenster, Rückfrage mit Anzahl, dann in den Papierkorb",
      any("4 alte(n) Bericht(e)" in a for a in antworten)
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
DATEIEN['test_v26_beschreibung_ersetzen.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft "Vom Foto-Tagger geschriebene Beschreibungen ersetzen" (KI_BESCHREIBUNG_ERSETZEN) mit ECHTEM ExifTool:
# eigene Beschreibungen bleiben immer, eigene Beschreibungen des Foto-Taggers werden nur bei eingeschaltetem
# Schalter ersetzt, in digiKam geänderte gelten als eigene, alte Läufe werden über die CSV-Berichte erkannt.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
ft.PROBLEMBILDER_UEBERSPRINGEN = False   # Testbilder sind einfarbig - Bildprüfung testet test_v26_bildpruefung.py
ft.GLEICHES_MODELL_UEBERSPRINGEN = False   # diese Tests taggen absichtlich mehrfach mit demselben Test-Modell

et = os.environ.get("FOTO_TAGGER_EXIFTOOL") or shutil.which("exiftool")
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
DATEIEN['test_v26_bibliotheken.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft die Bibliotheken (Synonyme, Marken, unerwünschte Tags als Textdateien) und die Angleichung von
# KI-Mehrzahl an vorhandene eigene Tags (BESTAND_ANGLEICHEN).
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, json, tempfile, contextlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
ordner = os.path.join(tmp, "Bibliotheken")

print("1) Standard-Bibliotheken anlegen und lesen")
syn, unerw, info = ft.lade_bibliotheken(ordner)
check("Vier Dateien angelegt (inkl. KI-Regeln)", sorted(info["dateien"]) == [
    "KI_Regeln_Deutsch.txt", "Marken.txt", "Synonyme_Deutsch.txt", "Unerwuenschte_Tags_Deutsch.txt"], info)
check("Alle eingebauten Synonyme und Marken enthalten",
      syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}, len(syn))
check("Alle unerwünschten Wörter enthalten", unerw == set(ft.EINGEBAUTE_UNERWUENSCHTE))
check("Wirkt beim Bereinigen", ft.bereinige_ki_tags(["Hunde", "ikea", "Outdoor"], {}) == ["Hund", "IKEA"])

print("2) Bearbeiten: ändern, abschalten, eigene Datei")
p = os.path.join(ordner, "Synonyme_Deutsch.txt")
t = open(p, encoding="utf-8").read().replace("hunde = Hund", "hunde = Hündchen").replace("welpe = Hund", "# welpe = Hund")
open(p, "w", encoding="utf-8").write(t)
open(os.path.join(ordner, "Synonyme_Englisch.txt"), "w", encoding="utf-8").write(
    "# Bibliothek von jemand anderem\ndog = Hund\ncar -> Auto\n")
open(os.path.join(ordner, "Unerwuenschte_Tags_Extra.txt"), "w", encoding="utf-8").write("irgendwas, sonstiges\n")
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
ft.BESTAND.update({"kiste": "Kiste", "zaun": "Zaun"})
check("Testwörter stehen nicht in der Synonymliste", not {"kisten", "zäune"} & set(ft.synonyme()))
r = ft.bereinige_ki_tags(["Kisten", "Reise", "Zäune"], {})
check("Beim Bereinigen angewandt", r == ["Kiste", "Reise", "Zaun"], r)
check("Für den CSV-Hinweis gemerkt", ft.LETZTE_ANGLEICHUNGEN == ["Kisten -> Kiste", "Zäune -> Zaun"],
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

print("9) Regeln für die KI als Bibliothek (KI_Regeln_Deutsch.txt)")
ordner2 = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
ft.PROMPT_REGELN = []
syn, _, info = ft.lade_bibliotheken(ordner2)
rp = os.path.join(ordner2, "KI_Regeln_Deutsch.txt")
check("Datei angelegt, alle eingebauten Regeln aktiv", info["regeln"] == ft.EINGEBAUTE_KI_REGELN
      and info["regel_dateien"] == ["KI_Regeln_Deutsch.txt"], info["regeln"][:2])
check("Regeln werden nicht als Synonyme gelesen (Kommas, Klammern)", syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN})
check("Prompt unverändert gegenüber den eingebauten Regeln",
      all(f"({i}) {r}" in ft.baue_prompt([]) for i, r in enumerate(ft.EINGEBAUTE_KI_REGELN, 1)))
tier = next(r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Tierarten"))
t = open(rp, encoding="utf-8").read().replace(tier, "# " + tier) + "Sonnenaufgang -> nur bei sichtbarer Sonne = Regel A.\n"
open(rp, "w", encoding="utf-8").write(t)
open(os.path.join(ordner2, "KI_Regeln_Englisch.txt"), "w", encoding="utf-8").write(
    "# Rules in English\nTag only what is clearly visible.\n")
_, _, info = ft.lade_bibliotheken(ordner2)
check("Abgeschaltete Regel (#) gilt nicht", tier not in info["regeln"] and tier not in ft.baue_prompt([]))
check("Eigene Zeile in der Datei gilt ('->' und '=' gehören zum Text)",
      "Sonnenaufgang -> nur bei sichtbarer Sonne = Regel A." in info["regeln"]
      and "sonnenaufgang" not in ft.synonyme())
check("Weitere Regel-Datei (andere Sprache) wird mitgelesen", "Tag only what is clearly visible." in info["regeln"]
      and info["regel_dateien"] == ["KI_Regeln_Deutsch.txt", "KI_Regeln_Englisch.txt"], info["regel_dateien"])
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
    gui_da = os.path.isfile(os.path.join(paket, "Foto_tagger_GUI.py"))
except ImportError:
    gui_da = False
if not gui_da:
    print("  (Oberfläche/tkinter nicht vorhanden - Teil 10 entfällt)")
else:
    sys.path.insert(0, paket)
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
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
          for r in info["regeln"]) and "# Tierarten" in open(os.path.join(ft.BIBLIOTHEK_ORDNER,
                                                                         "KI_Regeln_Deutsch.txt"), encoding="utf-8").read())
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
DATEIEN['test_v26_bildpruefung.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Schritt 49: Problembild-Erkennung (ft_bildpruefung) - fast schwarz/weiß/einfarbig, möglicherweise unscharf,
# Einbau in die Verarbeitung (ohne KI überspringen, Hinweis), kein Abbruch nach KI-Fehlern, Liste am Laufende.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
DATEIEN['test_v26_dateinamen_kollisionen.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Schritt 42: Regeln und Namenskollisionen von dateinamen_bereinigen.py ohne Oberfläche - Windows-Sonderfälle
# (Groß-/Kleinschreibung), Zählerreihen (_9/_10/_99/_100), Sonderzeichen, nie überschreiben, Rückgängig.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
        ("(1)", "(1)", "nichts übrig -> alter Name bleibt")]:
    check(f"{text}: '{alt}' -> '{neu}'", db.neuer_basisname(alt)[0] == neu, db.neuer_basisname(alt))

print("2) Was nicht angefasst wird")
o = ordner_mit(["Bericht (1).pdf", "Notiz 1.txt", "Unter Ordner (1)/Bild 1.JPG", "ok.jpg"])
p, _, _ = plan(o)
check("PDF und Text bleiben", "Bericht (1).pdf" not in p and "Notiz 1.txt" not in p, p)
check("Ordnername bleibt, Bild darin wird bereinigt, Endung .JPG bleibt", p == {"Bild 1.JPG": "Bild_1.JPG"}, p)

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

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_einstellungen_sichern.py
# ====================================================================================================
DATEIEN['test_v26_einstellungen_sichern.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft "Einstellungen ▾" der Oberfläche mit ECHTEM Fenster: Sichern, Laden, automatische Sicherung vor dem
# Zurücksetzen - eigene Synonyme dürfen dabei nie verloren gehen.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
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
pf = os.path.join(tmp, "Foto_tagger", "gui_einstellungen.json")
os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["TAG_SYNONYME"].delete("1.0", "end"); app.vars["TAG_SYNONYME"].insert("1.0", EIGEN)
app.vars["BILD_ORDNER"].set(r"D:\Fotos")
fenster.update()

print("1) Menü 'Einstellungen' oben im Fenster")
eintraege = [app.einstellungs_menue.entrycget(i, "label") for i in range(app.einstellungs_menue.index("end") + 1)
             if app.einstellungs_menue.type(i) == "command"]
check("Sichern, Laden, Sicherungen öffnen, Bibliotheken (ab Schritt 51), Zurücksetzen vorhanden",
      eintraege == ["Einstellungen sichern …", "Einstellungen laden …", "Automatische Sicherungen öffnen",
                    "Bibliotheken öffnen", "Alle Einstellungen zurücksetzen …"], eintraege)

print("2) Einstellungen sichern (in Datei)")
ziel = os.path.join(tmp, "Export", "meine.json")
gui.filedialog.asksaveasfilename = lambda **k: ziel
antworten.clear(); app.einstellungen_sichern()
daten = json.load(open(ziel, encoding="utf-8"))
check("Datei enthält eigene Synonyme", daten.get("TAG_SYNONYME") == EIGEN, daten.get("TAG_SYNONYME"))
check("Datei enthält Version und Zeitpunkt", daten.get("_foto_tagger") == ft.VERSION and "_gesichert" in daten)
check("Bestätigung mit Pfad", any(ziel in a for a in antworten), antworten)

print("3) Zurücksetzen sichert vorher automatisch")
ja[0] = True; antworten.clear()
app.standardwerte()
auto = sorted(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "Einstellungen_*.json")))
check("Automatische Sicherung angelegt", len(auto) == 1, auto)
check("Sicherung enthält eigene Synonyme", auto and json.load(open(auto[0], encoding="utf-8"))["TAG_SYNONYME"] == EIGEN)
check("Synonyme danach auf Standard", app.werte()["TAG_SYNONYME"] == gui.STANDARD["TAG_SYNONYME"])
check("Bilderordner bleibt", app.werte()["BILD_ORDNER"] == r"D:\Fotos")
check("Meldung nennt die Sicherung", any("gesichert in" in a and auto[0] in a for a in antworten), antworten)
ja[0] = False; antworten.clear()
app.vars["TAG_SYNONYME"].insert("end", "\nnochwas = Test")
app.standardwerte()
check("Abbrechen: nichts zurückgesetzt, keine neue Sicherung", "nochwas = Test" in app.werte()["TAG_SYNONYME"]
      and len(glob.glob(os.path.join(gui.auto_sicherungs_ordner(pf), "*.json"))) == 1)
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
      and any("keine Foto_tagger-Einstellungen" in a for a in antworten), antworten)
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
titel = [r.cget("text") for r in rahmen(app.reiter)]
check("Beschriftete Rahmen wie im Entwurf", all(t in titel for t in (
    "Modus & Umfang", "Welche Bilder überspringen?", "Ortsdaten (GPS & OpenStreetMap)", "Vorhandene Metadaten behandeln",
    "Datei- & Norm-Optionen", "Berichte", "Tag-Anzahl & Kontext", "Vokabular & eigene Listen", "digiKam-Integration",
    "Verbindung & Bildvorbereitung", "Inhaltliche KI-Regeln", "Modell-Parameter & Technik", "Sicherungs-Einstellungen",
    "Gesicherte Läufe & einzelne Fotos verwalten", "Dateinamen bereinigen", "Alte Berichte aufräumen")), titel)
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
check("Modus 'normal' aus den Schaltern", app.modus.get() == "normal", app.modus.get())
app.modus.set("vergleich"); app.root.update()
for w in rahmen(app.reiter):
    for k in w.winfo_children():
        if isinstance(k, gui.ttk.Radiobutton) and str(k.cget("value")) == "vergleich":
            k.invoke()
check("Auswahlknopf Vergleichsmodus setzt NUR_VERGLEICHEN", app.vars["NUR_VERGLEICHEN"].get() is True
      and app.vars["NUR_ANALYSIEREN"].get() is False)
app.vars["NUR_ANALYSIEREN"].set(True)
check("Geladene Einstellung (NUR_ANALYSIEREN) wählt 'Nur analysieren'", app.modus.get() == "analyse", app.modus.get())
app.vars["NUR_ANALYSIEREN"].set(False); app.vars["NUR_VERGLEICHEN"].set(False)
sichtbar = {}
for i, name in enumerate(gui.REITER):
    app.reiter.select(i); app._startleiste_zeigen()
    sichtbar[name] = bool(app.start_leiste.winfo_manager())
check("Startleiste nur unter den vier Einstellungs-Reitern", sichtbar == {n: n in gui.MIT_STARTLEISTE for n in gui.REITER}
      and gui.MIT_STARTLEISTE == gui.REITER[:4], sichtbar)
app.aktualisiere_statuszeile("Bestandsaufnahme: 394 Bilder | Bereits getaggt (inkl. digiKam): 212 | Foto_tagger-Marker: 0 | Offen: 182")
app.aktualisiere_statuszeile("Modell: qwen3-vl-8b-instruct")
check("Statuszeile aus Bestandsaufnahme und Modell", [app.status_werte[k].cget("text").strip() for k in
      ("gesamt", "offen", "getaggt", "modell")] == ["394", "182", "212", "qwen3-vl-8b-instruct"])
app.aktualisiere_statuszeile("Bestand nach dem Lauf: 394 Bilder | Bereits getaggt (inkl. digiKam): 229 | Offen: 165")
check("Statuszeile am Laufende aus 'Bestand nach dem Lauf' (Schritt 54)", [app.status_werte[k].cget("text").strip()
      for k in ("gesamt", "offen", "getaggt")] == ["394", "165", "229"])
check("Einzahl/Mehrzahl statt 'Lauf/Läufe'", (gui.laeufe_text(1), gui.laeufe_text(3), gui.laeufe_text(2, dativ=True))
      == ("1 Lauf", "3 Läufe", "2 Läufen"))
werte_vorher = app.werte()
check("Werte der Oberfläche vollständig (Einstellungsschlüssel unverändert)",
      set(werte_vorher) == {f[0] for f in gui.FELDER}, set(werte_vorher) ^ {f[0] for f in gui.FELDER})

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
info = {"ergebnis": "Ergebnis: Aktualisiert: 12, Übersprungen: 3, Fehler KI: 1", "ansehen": 4, "gesichert": 12,
        "csv": r"D:\Fotos\Tagging_Auswertung_2026.csv"}
text, warnen = gui.zusammenfassung_lauf(info, "normal", True, "3 min")
check("Zusammenfassung: Dauer, Ergebnis, Bitte ansehen, Sicherung, CSV", all(s in text for s in (
    "Lauf beendet nach 3 min", "Aktualisiert: 12", "Bitte ansehen: 4 Foto(s)", "12 Foto(s) gesichert",
    "rückgängig machen", "Tagging_Auswertung_2026.csv")), text)
check("Fehler im Ergebnis -> Warnsymbol", warnen)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 5"}, "normal", False)
check("Ohne Sicherung: 'NICHT rückgängig' und Warnsymbol", warnen and "NICHT rückgängig" in text
      and "5 Foto(s)" in text, text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Vergleich: 19, Übersprungen: 2"}, "vergleich", False)
check("Vergleichsmodus: keine Fotos verändert, keine Warnung", not warnen and "keine Fotos verändert" in text, text)
text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Übersprungen: 7"}, "normal", True, gestoppt=True)
check("Nichts geändert, gestoppt", "kein Foto verändert" in text and "(gestoppt)" in text, text)
text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Fehler KI: 5",
                                          "abbruch": "[Abbruch] 5 KI-Fehler in Folge - LM Studio/Modell prüfen"},
                                         "normal", True)
check("Abbruch erscheint in der Zusammenfassung", warnen and "[Abbruch]" in text, text)
meldungen, geoeffnet = [], []
def dialog_attrappe(eltern, text, optionen, **k):
    meldungen.append(("WARNUNG" if k.get("symbol") == "warning" else "INFO", k.get("kopf", "") + "\n\n" + text,
                      [o[0] for o in optionen], k.get("fokus")))
    return optionen[0][1]                                   # erster Knopf: "Bericht öffnen"
gui.waehle_knopf = dialog_attrappe
gui.oeffne = lambda p: geoeffnet.append(p)
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1]))
app.lauf_info, app.lauf_modus, app.lauf_sicherung_an, app.aufgabe_art = {}, "normal", True, "lauf"
for z in ["Lauf-Sicherung: 2 Bild(er) in D:\\S\\Laeufe\\x", "Ergebnis: Aktualisiert: 2, Übersprungen: 1",
          "Bitte ansehen (1):", "  a.jpg  -  möglicherweise unscharf",
          "CSV-Auswertung gespeichert unter: " + os.path.join(tmp_bericht := tempfile.mkdtemp(), "T.csv")]:
    app.merke_laufzeile(z)
open(os.path.join(tmp_bericht, "T.csv"), "w").close()
app.start_zeit = time.time()
app.lauf_beendet()
for _ in range(20):
    app.root.update(); time.sleep(0.02)
check("Nach dem Lauf erscheint die Zusammenfassung (mit OK zu bestätigen)", len(meldungen) == 1
      and meldungen[0][0] == "INFO" and "2 Foto(s) gesichert" in meldungen[0][1]
      and "Bitte ansehen: 1 Foto(s)" in meldungen[0][1], meldungen)
check("Knöpfe 'Bericht öffnen' und 'OK' (OK vorausgewählt)", meldungen and meldungen[0][2] == ["Bericht öffnen", "OK"]
      and meldungen[0][3] == 1, meldungen)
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

print("9) Schritt 58: Trenner zwischen Reitern und Ausgabe, Einklappen beim Lauf")
def warte_kurz(n=15):
    for _ in range(n):
        app.root.update(); time.sleep(0.02)
fenster.deiconify(); app.root.geometry("1200x900"); warte_kurz(30)
app.reiter.select(0); app._reiter_gewechselt(app.reiter); warte_kurz()
y_fotos, soll_fotos = app.teiler.sash_coord(0)[1], app._teiler_soll()
app.reiter.select(gui.REITER.index("Metadaten schreiben")); app._reiter_gewechselt(app.reiter); warte_kurz()
y_dn, soll_dn = app.teiler.sash_coord(0)[1], app._teiler_soll()
check("Oberer Teil so hoch wie der gewählte Reiter (je Reiter verschieden, kürzer als der höchste)",
      abs(y_fotos - soll_fotos) <= 3 and abs(y_dn - soll_dn) <= 3 and y_dn != y_fotos
      and y_fotos < app.reiter.winfo_reqheight(), (y_fotos, soll_fotos, y_dn, soll_dn, app.reiter.winfo_reqheight()))
check("Ausgabe bekommt den Platz unter dem Reiter", app.log.winfo_height() > 100, app.log.winfo_height())
check("Kein Doppelpfeil-Mauszeiger auf der ganzen Fläche (nur am Trenner)", str(app.teiler.cget("cursor")) == ""
      and str(app.teiler.cget("sashcursor")) != "", (app.teiler.cget("cursor"), app.teiler.cget("sashcursor")))
_y = app.teiler.sash_coord(0)[1] + 3
app.teiler.event_generate("<Motion>", x=200, y=_y); app.root.update()
_ueber = str(app.teiler.cget("cursor"))
app.log.event_generate("<Motion>", x=20, y=20); app.root.update()
check("Doppelpfeil über dem Trenner; Mausbewegung in der Ausgabe setzt ihn zurück (ohne 'Leave', Nachtrag 3)",
      _ueber != "" and str(app.teiler.cget("cursor")) == "", (_ueber, app.teiler.cget("cursor")))
app.reiter.select(0); app._reiter_gewechselt(app.reiter); warte_kurz()
app.teiler.sash_place(0, 0, 150); warte_kurz(); app._teiler_gezogen()
app.reiter.select(1); app._reiter_gewechselt(app.reiter); warte_kurz()
app.reiter.select(0); app._reiter_gewechselt(app.reiter); warte_kurz()
check("Gezogene Höhe wird je Reiter gemerkt", abs(app.teiler.sash_coord(0)[1] - 150) <= 2, app.teiler.sash_coord(0))
log_vorher = app.log.winfo_height()
app.einklapp_knopf.invoke(); warte_kurz()
check("'Einstellungen ausblenden': Reiter weg, Ausgabe größer, Knopftext wechselt", not app.einstellungen_sichtbar()
      and app.log.winfo_height() > log_vorher + 50 and "einblenden" in app.einklapp_knopf.cget("text"),
      (app.log.winfo_height(), log_vorher, app.einklapp_knopf.cget("text")))
app.einklapp_knopf.invoke(); warte_kurz()
check("'Einstellungen einblenden': Reiter wieder da, gemerkte Höhe", app.einstellungen_sichtbar()
      and abs(app.teiler.sash_coord(0)[1] - 150) <= 2 and "ausblenden" in app.einklapp_knopf.cget("text"),
      app.teiler.sash_coord(0))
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
DATEIEN['test_v26_foto_backups.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Sicherungen verwalten": Sicherungen finden (voller Pfad, UNC, *_original), wiederherstellen (inkl.
# KI-Protokoll) und löschen - Logik und ECHTES Fenster. Der echte Papierkorb wird dabei NICHT benutzt.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
import foto_backups as fb

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())

print("1) Original zur Sicherung (Umkehrung von sicherungs_ziel)")
S = r"C:\Users\Benutzer\Foto_tagger_Sicherung"
for o in (r"C:\Users\Benutzer\Bilder\2026\IMG_0001.jpg", r"D:\Fotos\a b\Bild (1).png", r"\\NAS\Fotos\2025\x.webp"):
    s = ft.sicherungs_ziel(o, S, pm=ntpath)
    if os.name == "nt":
        check(f"Hin und zurück: {o}", fb.original_zu(s, S) == o, (s, fb.original_zu(s, S)))
check("Alte Ablage (ohne Laufwerk) = unbekannt", os.name != "nt" or fb.original_zu(S + r"\2026\IMG.jpg", S) is None)

# --- Testumgebung: echte Dateien, Sicherungen wie vom Foto-Tagger angelegt ---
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
check("Halbe Kopien (.foto_tagger_tmp) werden nicht gelistet", len(fb.liste(sicherung, bilder, False)) == 4)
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
except Exception as e:
    print(f"   (übersprungen: kein Fenster möglich - {e})")
    root = None
if root is not None:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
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

    check("Reiter nach Arbeitsablauf, 'Sicherungen' vor 'Ordner bereinigen' (ganz rechts; Schritt 51)",
          gui.REITER == ["Fotos taggen", "Metadaten schreiben", "Schlagwörter", "KI-Einstellungen", "Sicherungen",
                         "Ordner bereinigen"], gui.REITER)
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
    neben = os.path.join(prog, f"Anleitung_Foto_tagger_V{ft.VERSION}.pdf"); open(neben, "wb").write(b"%PDF")
    oben = os.path.join(tmp, "Programm", f"Release_Notes_Foto_tagger_V{ft.VERSION}.pdf"); open(oben, "wb").write(b"%PDF")
    check("Anleitung neben der EXE gefunden", gui.finde_dokument("Anleitung_Foto_tagger") == neben)
    check("Release Notes eine Ebene über der EXE (dist) gefunden", gui.finde_dokument("Release_Notes_Foto_tagger") == oben)
    app.doku_links["Anleitung"].aktion(None)
    check("Klick auf 'Anleitung' öffnet das PDF", geoeffnet[-1:] == [("datei", neben)], geoeffnet)
    os.remove(neben); geoeffnet.clear()
    gui.oeffne_dokument("Anleitung_Foto_tagger")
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
    check("Info-Zeile mit Anzahl", "3 Sicherung(en)" in app.backup_info.cget("text"), app.backup_info.cget("text"))
    app.backup_nur_ordner.set(False); app.backups_aktualisieren()
    check("Filter aus: auch andere Ordner (3 = a, b, weg)", len(app.backup_baum.get_children()) == 3)
    app.backup_nur_ordner.set(True); app.backups_aktualisieren()

    with open(a, "ab") as f:
        f.write(b"-WIEDER-GETAGGT")
    iid_a = [i for i, x in app.backup_eintraege.items() if x["original"] == a][0]
    iid_weg = [i for i, x in app.backup_eintraege.items() if os.path.basename(x["original"]) == "weg.jpg"][0]
    app.backup_baum.selection_set([iid_a, iid_weg])
    antworten.clear(); app.backups_wiederherstellen(); warte()
    check("Rückfrage nennt Anzahl und übersprungene", any("1 Foto(s)" in x and "übersprungen" in x for x in antworten),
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
    check("Zwei Läufe gelistet, neuester oben", len(zeilen) == 2 and zeilen[0][2] == "1" and zeilen[1][2] == "2", zeilen)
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
    app.backup_seite.master.select(app.backup_seite)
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
    check("Rückfrage nennt beide Läufe und Fotoanzahl", any("2 Läufe rückgängig" in x and "2 Foto(s) (3 Sicherungen)" in x
                                                              for x in antworten), antworten)
    check("Ohne Überschneidung nur die Fotoanzahl", gui.fotos_text_fuer_laeufe(
        [{"anzahl": 1, "bilder": [{"original": p1}]}, {"anzahl": 1, "bilder": [{"original": p2}]}]) == "2 Foto(s)")
    check("Fotos wieder im Ursprungszustand", open(p1, "rb").read() == b"ORIG-1" and open(p2, "rb").read() == b"ORIG-2")
    daten = json.load(open(prot, encoding="utf-8"))
    check("KI-Protokoll wie vor Lauf A (eins.jpg ohne Eintrag, zwei.jpg 'Alt')",
          "eins.jpg" not in daten and daten.get("zwei.jpg", {}).get("subject") == ["Alt"], daten)
    check("Ergebnis: 'Wiederherstellen ohne Fehler abgeschlossen.'",
          "Wiederherstellen ohne Fehler abgeschlossen." in app.log.get("1.0", "end"))
    zeilen = [app.lauf_baum.item(i, "values") for i in app.lauf_baum.get_children()]
    check("Beide Läufe als zurückgenommen angezeigt", all("zurückgenommen" in z[4] for z in zeilen), zeilen)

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
              any("Für 1 Foto(s) sind mehrere Sicherungen markiert" in t for t, o in gefragt), gefragt)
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

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''

# ====================================================================================================
# tests/test_v26_robustheit.py
# ====================================================================================================
DATEIEN['test_v26_robustheit.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Schritt 29 (Code-Review): KI-Protokollfehler beim Rückgängigmachen werden nicht verschluckt, ExifTool hat beim
# Schreiben ein Zeitlimit (samt Unterprozessen beendet), Schema-Fallback nur bei Schema-Fehlern.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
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
spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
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
check("Schreiben mit Zeitlimit", "timeout=E.EXIFTOOL_TIMEOUT_SCHREIBEN" in inspect.getsource(ft.schreibe_metadaten))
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
DATEIEN['test_v26_tag_qualitaet.py'] = r'''# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft die Verbesserungen aus dem Lauf über einen bereits getaggten Bestand (V26.11.20): Synonyme (Moos,
# Künstliche Intelligenz, Palette, Rohr, Lkw), Regel "Dokument nur für Papier", allgemeine Begriffe weglassen,
# einmaliges Ergänzen in gespeicherten Oberflächen-Einstellungen.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, json, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)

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
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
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
      and "# grasfeld = Wiese" in open(os.path.join(ft.BIBLIOTHEK_ORDNER, "Synonyme_Deutsch.txt"), encoding="utf-8").read())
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
check("Kennung ohne Projektadresse", ft.programm_kennung() == f"Foto-Tagger/{ft.VERSION}", ft.programm_kennung())
ft.PROJEKT_URL = "https://example.org/foto-tagger"
check("Kennung mit Projektadresse", ft.programm_kennung() == f"Foto-Tagger/{ft.VERSION} (+https://example.org/foto-tagger)")
ft.PROJEKT_URL = alt_url
check("Quellenangabe OpenStreetMap vorhanden", "© OpenStreetMap-Mitwirkende" in ft.OSM_QUELLENANGABE)
check("Nominatim wird mit der Programmkennung angelegt",
      "Nominatim(user_agent=programm_kennung()" in open(os.path.join(os.path.dirname(SKRIPT), "ft_ort.py"), encoding="utf-8").read())
check("Projektadresse ist eine GitHub-Adresse ohne Mail", ft.PROJEKT_URL.startswith("https://github.com/")
      and "@" not in ft.programm_kennung(), ft.programm_kennung())

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
'''


def main():
    hier = os.path.dirname(os.path.abspath(__file__))
    skript = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(hier, "Foto_tagger_kern.py")
    if not os.path.isfile(skript):
        print(f"Skript nicht gefunden: {skript}\nAufruf: python Foto_tagger_Tests_komplett.py [Pfad\\zu\\Foto_tagger_kern.py]")
        return 2
    arbeit = tempfile.mkdtemp(prefix="Foto_tagger_Tests_")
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
