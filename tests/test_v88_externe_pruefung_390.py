# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 390: externe Prüfung (Gemini, 15.12.2026, Paket 3 „Oberfläche“ und Paket 4 „Bau, Lizenzen, Tests“)
# - die bestätigten Funde. Meist Quelltext-Prüfungen (die Oberfläche selbst prüfen test_v26_* und Co.).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, re, types, subprocess, tempfile, shutil

paket = os.path.dirname(os.path.abspath(SKRIPT))
hier = os.path.dirname(os.path.abspath(__file__))

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def lies(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()

print("1) Mausrad der Liste „Ordner-Angaben“ schaltet das Rad im übrigen Programm nicht mehr ab")
s = lies("gui_seite_einstellungen.py")
check("kein unbind_all mehr", "unbind_all(\"<MouseWheel>\")" not in s)
check("eigene Liste rollt selbst", "_eigenes_rollen = True" in s and "_rad_alle" in s)
st = lies("gui_stil.py")
check("Rollbereiche lassen sie in Ruhe", st.count("_eigenes_rollen") >= 2)

print("2) Mausrad-Schritte für Touchpads")
sys.path.insert(0, paket)
try:
    import gui_stil
    E = types.SimpleNamespace
    check("ein Rad-Klick nach unten = 1", gui_stil.rad_schritte(E(delta=-120)) == 1)
    check("ein Rad-Klick nach oben = -1", gui_stil.rad_schritte(E(delta=120)) == -1)
    check("kleiner Touchpad-Wert nach oben = -1", gui_stil.rad_schritte(E(delta=30)) == -1)
    check("kleiner Touchpad-Wert nach unten = 1", gui_stil.rad_schritte(E(delta=-30)) == 1)
    check("drei Klicks = 3", gui_stil.rad_schritte(E(delta=-360)) == 3)
except Exception as ex:                       # ohne Tk (z. B. ohne Anzeige) nur den Quelltext prüfen
    check("rad_schritte vorhanden", "def rad_schritte(e)" in st, ex)
for d in ("gui_tageditor.py", "gui_gesichter.py"):
    check(f"{d}: kein „-e.delta // 120“ mehr", "-e.delta // 120" not in lies(d))

print("3) Programmprüfung: Ergebnis im Hauptthread, Serverart wird mitgegeben, ExifTool im Lauf unverändert")
h = lies("gui_haupt.py")
teil = h[h.index("def pruefe_programme"):]
teil = teil[:teil.index("\n    def ", 10)]
check("Abholen per after", "def abholen" in teil and "root.after(100, abholen)" in teil)
check("Server an lade_modelle", "server=server" in teil)
check("ExifTool im Lauf nicht setzen", "setzen=not laeuft" in teil)
check("finde_exiftool kennt setzen", "def finde_exiftool(wunsch_ordner=\"\", setzen=True)" in lies("gui_system.py"))
check("gespeicherte Einstellungen beim Start übernommen", "uebernehme_einstellungen(self.werte(), pruefe=())" in h)

print("4) Schließen während der KI-Prüfung beim Start")
check("beendet das Programm nach der Prüfung", "self.root.after(50, self.beim_schliessen)" in lies("gui_lauf.py"))

print("5) ExifTool-Ordner nur prüfen, wenn er gefragt ist")
g = lies("gui_einstellungen.py")
check("EXIFTOOL_ORDNER hängt an zaehlt", 'zaehlt("EXIFTOOL_ORDNER")' in g)

print("6) Gesichter-Fenster übernimmt aktuelle Ordner vor dem Schreiben")
gg = lies("gui_gesichter.py")
teil = gg[gg.index("    def schreiben("):]
teil = teil[:teil.index("sicherung_teil(")]
check("uebernehme_einstellungen vor der Rückfrage", "uebernehme_einstellungen(" in teil and "TAGEDITOR_PRUEFT" in teil)

print("7) Rückfragen mit Sperre: Schritt-145-Schutz überall")
for d in ("gui_datenpflege.py", "gui_stil.py", "gui_tageditor.py", "gui_gesichter.py"):
    check(f"{d}: kein nacktes grab_set()", not re.search(r"\b(d|w|dlg)\.grab_set\(\)", lies(d)))

print("8) Kleinigkeiten der Oberfläche")
check("großes Bild: gelöschtes Foto bricht nicht ab", "except (OSError, ValueError):        # externe Prüfung" in gg)
check("Kontextmenü gibt die Maus frei", gg.count("menue.grab_release()") >= 1)
te = lies("gui_tageditor.py")
check("Kacheln erst nach dem Ziehen neu zeichnen", "def _breite_geaendert" in te and "after(120, self._zeichnen_jetzt)" in te)
check("andere Kachelgrößen werden freigegeben", "if k[1] == K}" in te)

print("9) Testpaket: Fehlercode eines Tests zählt")
tmp = tempfile.mkdtemp()
try:
    os.makedirs(os.path.join(tmp, "tests"))
    shutil.copy(os.path.join(hier, "alle_tests.py"), os.path.join(tmp, "tests", "alle_tests.py"))
    with open(os.path.join(tmp, "tests", "test_absturz.py"), "w", encoding="utf-8") as f:
        f.write('print("\\n3 bestanden, 0 fehlgeschlagen")\nimport sys; sys.exit(3)\n')
    with open(os.path.join(tmp, "Fotiqueta_kern.py"), "w", encoding="utf-8") as f:
        f.write("")
    env = {k: v for k, v in os.environ.items() if k != "FOTIQUETA_SKRIPT"}
    r = subprocess.run([sys.executable, os.path.join(tmp, "tests", "alle_tests.py")], capture_output=True, env=env,
                       timeout=120)
    aus = r.stdout.decode("utf-8", "replace")
    check("Gesamtergebnis mit Fehler", "3 bestanden, 1 fehlgeschlagen" in aus, aus[-300:])
    check("Rückgabewert 1", r.returncode == 1, r.returncode)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("10) EXE_erstellen.bat meldet Fehler und prüft alle Sprachen")
with open(os.path.join(paket, "EXE_erstellen.bat"), encoding="utf-8", errors="replace") as f:
    bat = f.read()
check("Fehlerende mit exit /b 1", bat.rstrip().endswith("exit /b 1"))
check("Sprachen de/en/es geprüft", "for %%s in (de en es) do if not exist \"sprachen\\%%s\\allgemein.json\"" in bat)
check("Tag-Sprachen de/en/es geprüft", "inhalt\\%%s\\bibliotheken.json" in bat)

print("11) Oberalbum aus den Ordner-Angaben genommen: Unteralben gehen mit (Entscheidung 15.12.2026)")
try:
    import ft_alben
    meta = {"TagsList": ["Album/Urlaub 2024", "Album/Urlaub 2024/Strand", "Natur/Meer"],
            "Subject": ["Urlaub 2024", "Strand", "Meer"]}
    neu = ft_alben.alben_listen(meta, weg=["Urlaub 2024"])
    tl = neu.get("XMP:TagsList", neu.get("TagsList", []))
    check("Unteralbum ist mit weg", not any("Urlaub 2024" in x for x in tl) and "Natur/Meer" in tl, neu)
except Exception as ex:
    check("alben_listen", False, ex)
with open(os.path.join(paket, "sprachen", "de", "seite_einstellungen.json"), encoding="utf-8") as f:
    check("Hinweis nennt die Unteralben", "(samt Unteralben)" in f.read())
check("kein „Unteralben bleiben“ mehr im Tag-Editor-Kern", "Unteralben bleiben" not in lies("ft_tageditor.py"))

print("12) Code-Review 390")
check("Programmprüfung legt das Ergebnis auch nach einem Fehler ab", "ergebnis[\"wert\"] = ((None, str(e)), [], e)" in h)
s = lies("gui_seite_einstellungen.py")
check("Mausrad der Liste je Tk-Wurzel angemeldet", "_oa_rad" in s and "_OA_RAD_ANGEMELDET" not in s)
check("über den Tag-Chips nicht doppelt", 'return "break"          # Code-Review 390' in s)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
