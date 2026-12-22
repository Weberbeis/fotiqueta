# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 504 (externe Prüfung, Gemini 21.12.2026): (1) os.walk steigt unter Windows in Junctions hinab (am PC geprüft)
# - „Dateinamen bereinigen“, Berichte aufräumen, Übersichten löschen, der Tag-Editor (mit Unterordnern) und die
# Protokoll-Suche liefen damit in Ordner außerhalb des Bilderordners. Jetzt lassen alle diese Durchgänge Verknüpfungen
# und Junctions aus (ft_zahlen.ist_verknuepfung). (2) Meldungen: ein Apostroph in „can't“/„don't“ zählte als
# Anführungszeichen - englische Meldungen bekamen den ganzen Satz als Überschrift.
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
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

J = os.path.join
Z = sys.modules["ft_zahlen"]
DBM = sys.modules["dateinamen_bereinigen"]
TE = sys.modules["ft_tageditor"]
UE = sys.modules["ft_uebersicht"]
DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()

print("\n[1] Junction im Bilderordner")
basis = tempfile.mkdtemp()
bilder, aussen = J(basis, "Bilder"), J(basis, "Aussen")
os.makedirs(J(bilder, "Echt")); os.makedirs(aussen)
for o in (J(bilder, "Echt"), aussen):
    for n in ("foto.jpg", "Tagging_Auswertung_2026-01-01_10-00-00.csv", "Tagging_Auswertung_2026-01-02_10-00-00.csv",
              "Tagging_Auswertung_2026-01-01_10-00-00.html", "Tagging_Auswertung_2026-01-02_10-00-00.html"):
        open(J(o, n), "wb").write(b"\xff\xd8\xff\xd9" if n.endswith(".jpg") else b"x")
link = J(bilder, "Verknuepft")
echt_junction = False
if os.name == "nt":
    import _winapi
    _winapi.CreateJunction(aussen, link)
    echt_junction = True
else:                                        # Linux: echter Ordner, als Junction ausgegeben (os.walk folgt dort)
    import shutil
    shutil.copytree(aussen, link)
    _alt = getattr(os.path, "isjunction", None)
    os.path.isjunction = lambda p, _a=_alt: os.path.basename(os.path.normpath(p)) == "Verknuepft" or bool(_a and _a(p))
check("Junction erkannt", Z.ist_verknuepfung(link) and not Z.ist_verknuepfung(J(bilder, "Echt")))
check("ohne Schutz steigt os.walk hinein (Voraussetzung)",
      any("Verknuepft" in w for w, _, _ in os.walk(bilder)), "echte Junction" if echt_junction else "Linux")

def drin(liste):
    return [x for x in liste if "Verknuepft" in str(x)]

erg = TE.editor_dateien(bilder, mit_unter=True)
check("Tag-Editor: Fotos aus dem echten Unterordner", any("Echt" in p for p in erg), erg)
check("Tag-Editor: nichts aus der Junction", not drin(erg), drin(erg))
loeschen, behalten = DBM.plane_berichte(bilder)
check("Berichte: echter Unterordner geplant", any("Echt" in z["Ordner"] for z in loeschen + behalten))
check("Berichte: nichts aus der Junction", not drin([z["Ordner"] for z in loeschen + behalten]))
zeilen, konflikte = DBM.plane(bilder)
check("Dateinamen bereinigen: nichts aus der Junction", not drin([z["Ordner"] for z in zeilen + konflikte]),
      drin([z["Ordner"] for z in zeilen + konflikte]))
check("Dateinamen bereinigen: echter Unterordner geplant", any("Echt" in z["Ordner"] for z in zeilen + konflikte))
weg, bleiben = UE.plane_uebersichten_loeschen(bilder)
check("Übersichten löschen: echter Unterordner", any("Echt" in str(x) for x in weg + bleiben), weg + bleiben)
check("Übersichten löschen: nichts aus der Junction", not drin(weg + bleiben), drin(weg + bleiben))
DBM.datum_umbenennungen(bilder)
check("Datum-Umbenennung läuft ohne Fehler", True)
DBM.einsortier_stand(bilder)
check("Einsortier-Stand läuft ohne Fehler", True)
check("Dateien außerhalb unverändert", sorted(os.listdir(aussen)) == sorted(os.listdir(J(bilder, "Echt"))))

print("\n[1b] KI-Lauf: ExifTool liest die Junction nicht mit")
FX = sys.modules["ft_exiftool"]
check("Junctions gefunden", Z.verknuepfte_unterordner(bilder) == [os.path.abspath(link)], Z.verknuepfte_unterordner(bilder))
gesehen = {}
class _Res:
    returncode = 0; stderr = ""
def _falsch(args, **k):                 # wie ExifTool ohne Ausschluss: liefert auch das Foto hinter der Junction
    gesehen["args"] = list(args)
    r = _Res()
    r.stdout = json.dumps([{"SourceFile": J(bilder, "Echt", "foto.jpg").replace("\\", "/")},
                           {"SourceFile": J(link, "foto.jpg").replace("\\", "/")}])
    return r
_alt_run = FX.run_exiftool
FX.run_exiftool = _falsch
try:
    erg = FX.lese_alle_metadaten(bilder)
finally:
    FX.run_exiftool = _alt_run
a = gesehen.get("args", [])
check("Aufruf schließt die Junction mit vollem Pfad und „/“ aus",
      any(a[i] == "-i" and a[i + 1] == os.path.abspath(link).replace("\\", "/") for i in range(len(a) - 1)), a[:12])
check("Ergebnis: Foto aus dem echten Ordner bleibt", any("Echt" in k for k in erg), list(erg))
check("Ergebnis: Foto hinter der Junction verworfen", not drin(erg), list(erg))
if echt_junction:                        # am PC: echtes ExifTool
    try:
        erg = FX.lese_alle_metadaten(bilder)
        check("echtes ExifTool: nur das eigene Foto", any("Echt" in k for k in erg) and not drin(erg), list(erg))
    except Exception as e:
        check("echtes ExifTool lief", False, e)
if echt_junction:
    os.rmdir(link)

print("\n[2] Überschrift von Meldungen mit Apostroph")
import tkinter as tk
try:
    r = tk.Tk(); r.withdraw()
except tk.TclError:
    r = None
import gui_dialoge as D
k, rest = D.meldung_teilen("The folder can't be read. Please check the path and try again later.")
check("„can't“ trennt die Überschrift ab", k == "The folder can't be read" and rest.startswith("Please"), (k, rest))
k, rest = D.meldung_teilen("Nothing to do: the photos don't have tags yet in this folder. Choose another folder.")
check("„don't“ nach dem Doppelpunkt", k == "Nothing to do", (k, rest))
k, rest = D.meldung_teilen("Datei 'abc fehlt. Weiter geht es dann mit dem nächsten Foto im Ordner.")
check("offenes Anführungszeichen: nicht mitten darin teilen", rest == "" or "'" not in k or k.count("'") % 2 == 0, (k, rest))
k, rest = D.meldung_teilen("Datei 'a b' fehlt. Weiter.")
check("echte einfache Anführungszeichen bleiben ganz", k == "Datei 'a b' fehlt", (k, rest))
check("„l'été“ (Französisch/Spanisch-Wort) zählt nicht", D._APOSTROPH_IM_WORT.sub("", "l'été 'x'").count("'") == 2)
if r:
    r.destroy()

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
