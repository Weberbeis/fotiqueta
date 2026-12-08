# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 254: Code-Prüfung (max) über alles seit V26.11.30 - deutsche Fassung gespeicherter Fehler, Rückgängig-
# Protokoll robust, Unterstrich-Tags aus dem Vokabular, spanische Akzente, Umzug der Bibliotheken ohne Überschreiben,
# Schutzliste über alle Tag-Sprachen, unbekannte Tag-Sprache, „folgt der Programmsprache“, Einzahl/Mehrzahl-Texte.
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
tmp = tempfile.mkdtemp()
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db
import gui_einstellungen as GE
FS = sys.modules["ft_sprache"]
FB = sys.modules["ft_bibliotheken"]
T = sys.modules["ft_tags"]
N = sys.modules["ft_nacharbeiten"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def quelle(datei):
    return open(os.path.join(paket, datei), encoding="utf-8").read()


print("1) Gespeicherte Fehler immer deutsch")
alt_sprache = FS.SPRACHE
try:
    FS.SPRACHE = "en"
    innen = FS.Text("No JSON in the answer", "Kein JSON in Antwort")
    aussen = FS.mit_deutsch("meldungen", "ki", "abgeschnitten", tokens=2000, fehler=ValueError(innen))
    check("Verschachtelter Fehler: .de ganz deutsch", "Kein JSON in Antwort" in aussen.de
          and "No JSON" not in aussen.de and "No JSON" in str(aussen), (str(aussen), aussen.de))
    m = FS.mit_deutsch("kern", "start", "marker_ersetzen", anzahl=1234)
    check("anzahl: Anzeige mit englischem, .de mit deutschem Tausenderzeichen", "1,234" in str(m) and "1.234" in m.de,
          (str(m), m.de))
finally:
    FS.SPRACHE = alt_sprache
check("„Fehler Sicherung“ speichert die deutsche Fassung",
      'f"Fehler Sicherung: {ft_sprache.deutsch(e)}"' in quelle("Fotiqueta_kern.py"))

print("2) Einzahl/Mehrzahl in en/es")
try:
    FS.SPRACHE = "en"
    check("Tag-Editor: 1 error", FS.text("tageditor", "geschrieben_fehler", anzahl=1).startswith(", 1 error ("))
    check("Tag-Editor: 3 errors", FS.text("tageditor", "geschrieben_fehler", anzahl=3).startswith(", 3 errors ("))
    check("Kern: 1 picture", FS.text("kern", "start", "marker_behalten", anzahl=1).startswith("[Note] 1 picture with"))
    FS.SPRACHE = "es"
    check("Gesichter: 1 seleccionado", FS.text("gesichter", "markiert", anzahl=1) == "1 seleccionado")
    check("Problemfotos: 1 revisada", FS.text("problemfotos", "info_abgehakt", anzahl=1) == ", 1 revisada")
    check("Seite Gesichter: 1 pendiente", FS.text("seite_gesichter", "schild", "n_offen", anzahl=1) == "1 pendiente")
    check("Haustiere: 2 pendientes", FS.text("seite_haustiere", "schild", "n_offen", anzahl=2) == "2 pendientes")
finally:
    FS.SPRACHE = alt_sprache
check("Aufrufer geben die Zahl als Zahl (nicht als fertigen Text) weiter",
      "anzahl=z(fehler_)" not in quelle("gui_tageditor.py") and "anzahl=z(len(self.markiert))" not in quelle("gui_gesichter.py")
      and "anzahl=z(n_offen)" not in quelle("gui_seite_gesichter.py") + quelle("gui_tiere.py")
      and "anzahl=z(ohne_info)" not in quelle("Fotiqueta_kern.py"))

print("3) Rückgängig-Protokoll robust")
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")


def ordner_mit_plan(name, n=3):
    o = os.path.join(tmp, name)
    os.makedirs(o)
    namen = [f"IMG_{i:04d} (1).jpg" for i in range(n)]
    for x in namen:
        open(os.path.join(o, x), "w").write(x)
    json.dump({os.path.normcase(x): {"subject": [x]} for x in namen},
              open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), "w", encoding="utf-8"))
    db.schreibe(db.plan_datei(o), [{"Ordner": o, "Alt": x, "Neu": x.replace(" (1)", ""), "Grund": "", "Duplikat": ""}
                                   for x in namen], ["Ordner", "Alt", "Neu", "Grund", "Duplikat"])
    return o, namen


def protokoll(o):
    return set(json.load(open(os.path.join(o, ft.KI_PROTOKOLL_DATEI), encoding="utf-8")))


def kaputt(*a, **k):
    raise PermissionError("gesperrt (Test)")


alt_log_zeile = db.log_zeile
o, namen = ordner_mit_plan("A")
db.log_zeile = kaputt
try:
    db.los(o)
finally:
    db.log_zeile = alt_log_zeile
log = db.letztes_log(o)
check("Anhängen scheitert: alle umbenannt, Protokoll trotzdem vollständig",
      sorted(n for n in os.listdir(o) if n.endswith(".jpg")) == sorted(x.replace(" (1)", "") for x in namen)
      and log and len(db.lies(log)) == 3, log and db.lies(log))
db.log_zeile = kaputt
try:
    db.zurueck(o)
finally:
    db.log_zeile = alt_log_zeile
check("Begleitdatei gesperrt: trotzdem alles zurück, Protokoll komplett umgestellt, nichts bleibt offen",
      sorted(n for n in os.listdir(o) if n.endswith(".jpg")) == sorted(namen)
      and protokoll(o) == {os.path.normcase(x) for x in namen} and not db.letztes_log(o), os.listdir(db.ablage(o)))

o, namen = ordner_mit_plan("B")
db.los(o)
log = db.letztes_log(o)
laufend = log[:-4] + "_laufend.csv"
erster = db.lies(log)[-1]
os.rename(os.path.join(o, erster["Neu"]), os.path.join(o, erster["Alt"]))
db.log_zeile(laufend, erster)
with open(laufend, "a", encoding="utf-8", newline="") as f:
    f.write(o + ";halb")                                 # Absturz mitten in der Zeile
db.zurueck(o)
check("Halb geschriebene Zeile in der Begleitdatei: verworfen, alles zurück und umgestellt",
      sorted(n for n in os.listdir(o) if n.endswith(".jpg")) == sorted(namen)
      and protokoll(o) == {os.path.normcase(x) for x in namen}, (os.listdir(o), protokoll(o)))
leer = os.path.join(tmp, "leer.csv")
open(leer, "w").close()
db.log_zeile(leer, {"Ordner": "o", "Neu": "n", "Alt": "a"})
check("Leere Datei bekommt die Kopfzeile", db.lies(leer) == [{"Ordner": "o", "Neu": "n", "Alt": "a"}], db.lies(leer))

o = os.path.join(tmp, "Nacharbeiten")
os.makedirs(o)
open(os.path.join(o, "x.jpg"), "w").write("x")
db.log_zeile = kaputt
try:
    erledigt, fehler = N.umbenennen(o, [(o, "x.jpg", "y.jpg")])
finally:
    db.log_zeile = alt_log_zeile
log = db.letztes_log(o)
check("Nacharbeiten: Anhängen scheitert - kein Datei-Fehler, Protokoll nachgeschrieben",
      len(erledigt) == 1 and not fehler and log and db.lies(log)[0]["Neu"] == "y.jpg", (erledigt, fehler, log))

print("4) Tags: Unterstrich aus dem Vokabular, spanische Akzente")
erg = T.bereinige_ki_tags(["Baum_fällt", "Remote_control"], {"baum_fällt": "Baum_fällt"})
check("„Baum_fällt“ aus dem Vokabular bleibt, „Remote_control“ wird „Remote control“",
      "Baum_fällt" in erg and "Baum fällt" not in erg and "Remote control" in erg, erg)
alt_bestand, alt_ts = dict(T.BESTAND), ft.TAG_SPRACHE
try:
    ft.TAG_SPRACHE = "es"
    T.BESTAND.clear(); T.BESTAND.update({"papá": "Papá", "camión": "Camión"})
    check("„Papas“ (Kartoffeln) wird nicht zu „Papá“", T.einzahl_im_bestand("Papas") is None, T.einzahl_im_bestand("Papas"))
    check("„Camiones“ findet weiter „Camión“", T.einzahl_im_bestand("Camiones") == "Camión", T.einzahl_im_bestand("Camiones"))
    check("Papá/Papas sind kein Formenpaar", not T.ist_formen_paar("Papá", "Papas"))
finally:
    T.BESTAND.clear(); T.BESTAND.update(alt_bestand)
    ft.TAG_SPRACHE = alt_ts

print("5) Umzug der Bibliotheken")
bo = os.path.join(tmp, "Bib")
os.makedirs(bo)
open(os.path.join(bo, "y.txt"), "w", encoding="utf-8").write("y = Spaeter\n")
del FB.UMZUG_MELDUNGEN[:]
FB.bibliothek_sprach_ordner(bo, "de")
check("Meldung wartet auf die Oberfläche (kein Hörer)", len(FB.UMZUG_MELDUNGEN) == 1, FB.UMZUG_MELDUNGEN)
open(os.path.join(bo, "z.txt"), "w").write("a = b\n")
FB.bibliothek_sprach_ordner(bo, "de")
open(os.path.join(bo, "w.txt"), "w").write("a = b\n")
FB.bibliothek_sprach_ordner(bo, "de")
check("Mehrere Umzüge kurz hintereinander: jede Sicherung bleibt",
      len([n for n in os.listdir(bo) if n.endswith(".zip")]) == 3, os.listdir(bo))
check("Oberfläche holt die Meldung ins Protokoll", "UMZUG_MELDUNGEN" in quelle("gui_lauf.py"))     # Schritt 275

print("6) Schutzliste über alle Tag-Sprachen")
so = os.path.join(tmp, "Schutz")
os.makedirs(os.path.join(so, "de"))
open(os.path.join(so, "de", FB.bibliothek_dateiname("geschuetzt", "de")), "w", encoding="utf-8").write("Firmenfeier\n")
alt_akt = ft.SCHUTZLISTE_AKTIV
try:
    ft.TAG_SPRACHE, ft.SCHUTZLISTE_AKTIV = "en", True
    FB.lade_bibliotheken(so)
    check("Tag-Sprache English: deutsche Bibliotheks-Schutzliste gilt weiter", "firmenfeier" in FB.geschuetzte_tags(),
          FB.geschuetzte_tags())
    fehler = GE.uebernehme_einstellungen(dict(GE.STANDARD, BILD_ORDNER=tmp, TAG_SPRACHE="en", GESCHUETZTE_TAGS="Messe",
                                              **{"GESCHUETZTE_TAGS@en": "Fair"}), pruefe=())
    check("Felder aller Tag-Sprachen zählen zur Schutzliste", not fehler and {"messe", "fair"} <= set(ft.GESCHUETZTE_TAGS),
          (fehler, ft.GESCHUETZTE_TAGS))
finally:
    ft.TAG_SPRACHE, ft.SCHUTZLISTE_AKTIV = alt_ts, alt_akt

print("7) Tag-Sprache in der Oberfläche")
w = GE.fuer_tag_sprache({"TAG_SPRACHE": "fr", "HAUPTKATEGORIEN@fr": "x"})
check("Unbekannte Tag-Sprache -> Deutsch, Felder passen dazu", w["TAG_SPRACHE"] == "de" and w["HAUPTKATEGORIEN"] != "x", w)
se, hp = quelle("gui_seite_einstellungen.py"), quelle("gui_seite_system.py") + quelle("gui_datenpflege.py")   # Schritt 275
check("Während eines Laufs gesperrt (Auswahl und Häkchen)", "def tag_sprache_im_lauf_gesperrt" in se
      and "self.tag_sprache_im_lauf_gesperrt()" in se and "self.tag_sprache_im_lauf_gesperrt()" in hp)
check("Nach dem Wechsel gelten die Felder der neuen Sprache sofort", "uebernehme_einstellungen(self.werte(), pruefe=())" in se)
check("„Alles importieren“ behält die Sprachen dieses Rechners", hp.count('("SPRACHE", "TAG_SPRACHE", "TAG_SPRACHE_FOLGT")') >= 1)
check("Neue Vorgaben je Tag-Sprache landen in ihrer Sprache", "self.sprach_werte[k] = neu" in hp)
for k in ("de", "en", "es"):
    t = json.load(open(os.path.join(paket, "sprachen", k, "seite_einstellungen.json"), encoding="utf-8-sig"))
    check(f"Hinweis „während eines Laufs“ in {k}", bool(t["tag_sprache"].get("waehrend_lauf")))

if _alt_appdata is None:
    os.environ.pop("APPDATA", None)
else:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
