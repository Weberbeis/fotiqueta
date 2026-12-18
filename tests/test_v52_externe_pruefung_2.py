# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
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
# Schritt 275: Änderungszeit fortlaufend steigend - Windows stempelt Schreibzeiten nur alle ~16 ms; auf einem schnellen
# Rechner (GitHub) fielen zwei Schreibvorgänge in denselben Takt, „Schreibzeit + 1 s“ war dann zweimal gleich
zeit = [os.stat(quelle).st_mtime_ns]


def kopie_aendert(immer):
    def kopie(q, z, *a, **k):
        aufrufe.append(1)
        alt_copy(q, z)
        if immer or len(aufrufe) == 1:                 # „anderes Programm“ ändert das Foto bei gleicher Größe
            schreibe(q, ("B" if len(aufrufe) % 2 else "C") * 5000)
            st = os.stat(q)
            zeit[0] = max(zeit[0], st.st_mtime_ns) + 10 ** 9
            os.utime(q, ns=(st.st_atime_ns, zeit[0]))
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
          and "Sync-Programm" in fehler, (fehler, aufrufe))   # Schritt 302: ohne Markennamen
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
