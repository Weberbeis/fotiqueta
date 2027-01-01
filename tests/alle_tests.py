"""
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
# Schritt 318: Ausgaben mit Zeichen außerhalb der Konsolen-Codepage (z. B. „●“ aus einem Schild) brachen die
# Zusammenfassung ab - jetzt ersetzt statt Abbruch
try:
    sys.stdout.reconfigure(errors="replace")
except (AttributeError, ValueError):
    pass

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
infos = []          # Zeilen „  INFO …“ der Tests (Schritt 278: z. B. Mindestbreite je Sprache) - immer zeigen
print(f"Teste: {skript}\n")
for datei in sorted(glob.glob(os.path.join(hier, "test_*.py"))):
    name = os.path.basename(datei)
    try:
        res = subprocess.run([sys.executable, datei], capture_output=True, env=umgebung, timeout=900)
        text = res.stdout.decode("utf-8", "replace") + res.stderr.decode("utf-8", "replace")
        rc = res.returncode
    except subprocess.TimeoutExpired:
        text = "Zeitüberschreitung"
        rc = None
    infos += [(name, z.strip()[5:].strip()) for z in text.splitlines() if z.startswith("  INFO")]
    m = re.search(r"(\d+) bestanden, (\d+) fehlgeschlagen", text)
    grund = re.search(r"ÜBERSPRUNGEN: (.*)", text)
    if grund:
        print(f"  {name:<40} übersprungen: {grund.group(1).strip()}")
        continue
    if m:
        ok, fehler = int(m.group(1)), int(m.group(2))
        # externe Prüfung 15.12.2026: Ende mit Fehlercode trotz „0 fehlgeschlagen“ (z. B. Absturz nach der
        # Zusammenfassung oder in einem Aufräum-Schritt) zählt jetzt als Fehler - vorher galt der Test als bestanden
        if rc not in (0, None) and not fehler:
            fehler = 1
            text += f"\nFAIL: Test endete mit Fehlercode {rc}"
        summe_ok += ok
        summe_fehler += fehler
        print(f"  {name:<40} {ok:>3} bestanden, {fehler} fehlgeschlagen")
        if fehler:
            probleme.append((name, [z for z in text.splitlines() if "FAIL" in z]))
    else:
        summe_fehler += 1
        print(f"  {name:<40} ABGEBROCHEN")
        probleme.append((name, text.strip().splitlines()[-15:] + [f"(Ende mit Code {rc}, {len(text)} Zeichen Ausgabe)"]))

print(f"\nGesamt: {summe_ok} bestanden, {summe_fehler} fehlgeschlagen")
if infos:
    print("\nZur Info:")
    for name, zeile in infos:
        print(f"  {zeile}   ({name})")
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
