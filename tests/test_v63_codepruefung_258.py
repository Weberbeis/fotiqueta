# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 258: die 15 Befunde der Code-Prüfung (max) nach Schritt 257 - Protokoll-Leser beim Rückgängig, Journal,
# BOM, programm_pfad, Berichtsnamen, CSV nach Zeilenumbruch, Schlüssel „\x“, Ordner-Angaben, alte Pläne,
# Bibliotheken in anderer Kodierung, Problemfotos/Berichte-Aufräumen, Kopfzeile der Vergleichsübersicht.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, csv, io, tempfile, importlib.util, time, contextlib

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
tmp = os.path.realpath(tempfile.mkdtemp())
_alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = os.path.join(tmp, "AppData")
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db
import foto_backups as fb
import gui_einstellungen as GE
Z = sys.modules["ft_zahlen"]
P = sys.modules["ft_protokoll"]
OA = sys.modules["ft_ordnerangaben"]
E = sys.modules["ft_einstellungen"]
SP = sys.modules["ft_sprache"]
X = sys.modules["ft_exiftool"]
B = sys.modules["ft_bibliotheken"]

ok = fail = 0
TIEF = "[" * 100000


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def datei(pfad, inhalt="x", kodierung="utf-8"):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    if isinstance(inhalt, bytes):
        with open(pfad, "wb") as f:
            f.write(inhalt)
    else:
        with open(pfad, "w", encoding=kodierung) as f:
            f.write(inhalt)
    return pfad


def roh(pfad):
    with open(pfad, "rb") as f:
        return f.read()


def still(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


print("1) Rückgängig: KI-Protokoll wie im Lauf gelesen (Liste, BOM, Verschachtelung)")
liste = datei(os.path.join(tmp, "fb_liste", E.KI_PROTOKOLL_DATEI), json.dumps(["a", "b"]))
vorher = roh(liste)
try:
    erg = still(fb._setze_ki_protokoll, [(liste, "a.jpg", None)])
except Exception as e:                                  # noqa: BLE001
    erg = e
check("Liste: kein Absturz, als fehlgeschlagen gemeldet", erg == (0, [liste]), erg)
check("Liste: Datei unverändert", roh(liste) == vorher)
tief = datei(os.path.join(tmp, "fb_tief", E.KI_PROTOKOLL_DATEI), TIEF)
try:
    erg = still(fb._setze_ki_protokoll, [(tief, "a.jpg", {"subject": ["x"]})])
except Exception as e:                                  # noqa: BLE001
    erg = e
check("Zu tief verschachtelt: fehlgeschlagen statt Absturz", erg == (0, [tief]), erg)
bom = datei(os.path.join(tmp, "fb_bom", E.KI_PROTOKOLL_DATEI), json.dumps({"a.jpg": {"subject": ["x"]}}), "utf-8-sig")
erg = still(fb._setze_ki_protokoll, [(bom, "a.jpg", None)])
check("Mit BOM: gelesen und angepasst", erg == (1, []), erg)
with open(bom, encoding="utf-8") as f:
    check("Mit BOM: Eintrag entfernt", json.load(f) == {})

print("2) KI-Protokoll: BOM, Verschachtelung, kaputte Journalzeilen")
p = datei(os.path.join(tmp, "p_bom", E.KI_PROTOKOLL_DATEI), json.dumps({"a.jpg": 1}), "utf-8-sig")
check("BOM wird gelesen", P.lade_ki_protokoll(p) == {"a.jpg": 1})
p = datei(os.path.join(tmp, "p_tief", E.KI_PROTOKOLL_DATEI), TIEF)
try:
    P.lade_ki_protokoll(p)
    check("Zu tief: ValueError", False)
except ValueError:
    check("Zu tief: ValueError", True)
except RecursionError as e:
    check("Zu tief: ValueError", False, e)
p = os.path.join(tmp, "p_j", E.KI_PROTOKOLL_DATEI)
datei(P.journal_pfad(p), b'{"k": "a\xff.jpg", "e": 1}\n\xef\xbb\xbf{"k": "b.jpg", "e": 2}\n{"k": "c.jpg", "e": 3}\n')
check("Journal: kaputte Zeile fällt weg, kein Ersatzzeichen", P.lade_ki_protokoll(p) == {"b.jpg": 2, "c.jpg": 3},
      P.lade_ki_protokoll(p))

print("3) programm_pfad: PATHEXT, Programmordner, nie der bloße Name")
alt_path, alt_ext = os.environ.get("PATH", ""), os.environ.get("PATHEXT")
try:
    bat_ordner = os.path.join(tmp, "pfad_bat")
    datei(os.path.join(bat_ordner, "fotiqueta_probe.bat"), "@echo off\n")
    os.environ["PATH"] = bat_ordner + os.pathsep + "relativ\\ordner"
    os.environ["PATHEXT"] = ".COM;.EXE;.BAT;.CMD;.VBS;.PY"
    # Schritt 259: .bat/.py/.vbs werden nicht genommen (CreateProcess bzw. cmd.exe) - eine spätere .exe gewinnt
    exe_ordner = os.path.join(tmp, "pfad_exe")
    datei(os.path.join(bat_ordner, "fotiqueta_probe.py"), "x")
    datei(os.path.join(bat_ordner, "fotiqueta_probe.vbs"), "x")
    datei(os.path.join(exe_ordner, "fotiqueta_probe.exe"), "x")
    os.environ["PATH"] = bat_ordner + os.pathsep + "relativ\\ordner" + os.pathsep + exe_ordner
    check("259: .bat/.py/.vbs verdecken die .exe nicht", os.path.normcase(X.programm_pfad("fotiqueta_probe"))
          == os.path.normcase(os.path.join(exe_ordner, "fotiqueta_probe.exe")), X.programm_pfad("fotiqueta_probe"))
    fehlt = X.programm_pfad("fotiqueta_gibt_es_nicht")
    check("Nicht gefunden: voller Pfad im Programmordner", os.path.isabs(fehlt)
          and os.path.normcase(os.path.dirname(fehlt)) == os.path.normcase(paket) and fehlt.lower().endswith(".exe"),
          fehlt)
    check("taskkill aus System32", os.path.basename(os.path.dirname(X.programm_pfad("taskkill"))).lower() == "system32",
          X.programm_pfad("taskkill"))
    # Schritt 259: Programmordner über eine nachgestellte EXE im Temp-Ordner (nichts im Projektordner anlegen)
    prog_ordner = os.path.join(tmp, "programm")
    datei(os.path.join(prog_ordner, "_fotiqueta_probe_258.exe"), "x")
    datei(os.path.join(exe_ordner, "_fotiqueta_probe_258.exe"), "x")
    alt_frozen, alt_exe = getattr(sys, "frozen", None), sys.executable
    try:
        sys.frozen, sys.executable = True, os.path.join(prog_ordner, "Fotiqueta.exe")
        os.environ["PATH"] = exe_ordner
        check("Programmordner vor PATH", os.path.normcase(X.programm_pfad("_fotiqueta_probe_258"))
              == os.path.normcase(os.path.join(prog_ordner, "_fotiqueta_probe_258.exe")),
              X.programm_pfad("_fotiqueta_probe_258"))
    finally:
        sys.executable = alt_exe
        if alt_frozen is None:
            del sys.frozen
        else:
            sys.frozen = alt_frozen
    check("Name mit Pfad bleibt", X.programm_pfad("C:\\x\\y.exe") == "C:\\x\\y.exe")
finally:
    os.environ["PATH"] = alt_path
    if alt_ext is None:
        os.environ.pop("PATHEXT", None)
    else:
        os.environ["PATHEXT"] = alt_ext

print("4) Berichtsnamen mit Zusatz nach dem Datum")
bo = os.path.join(tmp, "berichte")
kopie = datei(os.path.join(bo, "_Tagging_Auswertung_2026-11-01_10-00-00 - Kopie.csv"))
neu = datei(os.path.join(bo, "_Tagging_Auswertung_2026-12-01_10-00-00.csv"))
os.utime(neu, (time.mktime((2020, 1, 1, 0, 0, 0, 0, 0, -1)),) * 2)
check("Zeit aus dem Namensanfang", db._berichts_zeit(bo, os.path.basename(kopie))[0] == "2026-11-01_10-00-00",
      db._berichts_zeit(bo, os.path.basename(kopie)))
loeschen, behalten = db.plane_berichte(bo)
neuester = [x["Datei"] for x in behalten if x["Grund"] == db._ba_text("neuester")]
check("Kopie gilt nicht als neuester Bericht", neuester == [os.path.basename(neu)], (loeschen, behalten))

print("5) CSV: Formelzeichen auch nach einem Zeilenumbruch entschärft")
for v in ("Zeile 1\n=HYPERLINK(1)", "a\r\n+1", "a\n @x", "a\r=1", "\n=x", "a\n'=x", "Zeile\nnormal", "a,\n-b"):
    g = Z.csv_schutz({"T": v})["T"]
    check(f"Rückweg genau: {v!r}", next(Z.csv_zeilen([{"T": g}]))["T"] == v, g)
    gefaehrlich = [s for s in g.replace("\r", "\n").replace(",", "\n").split("\n")
                   if s.lstrip(" \u00a0")[:1] in ("=", "+", "-", "@", "\t")]
    check(f"Keine Formel am Zeilenanfang: {v!r}", not gefaehrlich, (g, gefaehrlich))
check("Kopfzeile: Text zurück", Z.csv_text_zurueck(Z.csv_schutz({"a": "=x | Tags"})["a"]) == "=x | Tags")

print("6) Fremde Protokolle: Schlüssel vom Laufwerk aus abgelehnt")
for k in ("\\x.jpg", "/x.jpg", "\\Unter\\x.jpg"):
    check(f"Abgelehnt: {k!r}", P._im_ordner(k, ".") is None and P._im_ordner(k, "Unter") is None)

print("7) Ordner-Angaben: nur Texte als Tags, beschädigte Datei wird aufbewahrt")
check("Nur Texte (259: Zahlen als Text)", OA._saubere_tags(["Luna", 7, ["x"], None, True, "Anna"]) == ["Luna", "7", "Anna"])
o = os.path.join(tmp, "oa_defekt")
kaputt = datei(os.path.join(o, OA.ORDNER_ANGABEN_DATEI), "[1, 2")
OA.ordner_angaben_speichern(o, ["Luna"])
check("Beschädigte Datei als .defekt aufbewahrt", os.path.isfile(kaputt + ".defekt")
      and roh(kaputt + ".defekt") == b"[1, 2", os.listdir(o))
check("Neue Angaben geschrieben", OA.ordner_angaben_lesen(o)["tags"] == ["Luna"])
datei(kaputt, "5")
OA.ordner_angaben_speichern(o, [])
check("Auch vor dem Entfernen aufbewahrt (zweite Nummer)", os.path.isfile(kaputt + ".defekt2")
      and not os.path.isfile(kaputt), os.listdir(o))
OA.ordner_angaben_speichern(o, ["Anna"])
OA.ordner_angaben_speichern(o, ["Luna"])
check("Gültige Datei wird nicht aufbewahrt", not os.path.isfile(kaputt + ".defekt3"), os.listdir(o))

print("8) Alter Plan (vor Schritt 257) mit „,'=“ im Namen")
w = os.path.join(tmp, "plan_alt")
datei(os.path.join(w, "a,'=b.jpg"))
plan = os.path.join(tmp, "plan_alt.csv")
with open(plan, "w", encoding="utf-8-sig", newline="") as f:
    s = csv.DictWriter(f, fieldnames=["Ordner", "Alt", "Neu", "Grund"], delimiter=";")
    s.writeheader()
    s.writerow({"Ordner": w, "Alt": "a,'=b.jpg", "Neu": "b.jpg", "Grund": "x"})
gelesen = db.alte_schreibweise(plan, db.lies(plan), "Alt")
check("Name, der wirklich auf der Platte steht", gelesen[0]["Alt"] == "a,'=b.jpg", gelesen)
os.remove(os.path.join(w, "a,'=b.jpg"))
datei(os.path.join(w, "a,=b.jpg"))
check("Fehlt der wörtliche Name, bleibt der gelesene", db.alte_schreibweise(plan, db.lies(plan), "Alt")[0]["Alt"] == "a,=b.jpg")

print("9) Bibliotheken in anderer Kodierung verhindern den Start nicht")
bib = os.path.join(tmp, "Bib")
ordner_de = B.bibliothek_sprach_ordner(bib, "de")
ansi = datei(os.path.join(ordner_de, B.bibliothek_dateiname("synonyme", "de")),
             "# Bibliothek-Stand: 1\nGr\xf6\xdfe = Gr\xf6\xdfe\n".encode("cp1252"))
utf16 = datei(os.path.join(ordner_de, B.bibliothek_dateiname("ki_regeln", "de")),
              "# Bibliothek-Stand: 1\nRegel\n".encode("utf-16"))
vorher = (roh(ansi), roh(utf16))
for name, f in (("Standard-Bibliotheken", lambda: B.schreibe_standard_bibliotheken(bib)),
                ("KI-Regeln", lambda: B.schreibe_ki_regeln(bib, sprache="de")),
                ("Abschalten", lambda: B.schalte_bibliothek_eintraege_ab(bib, ["größe"])),
                ("Regeln übernehmen", lambda: B.uebernimm_ki_regeln(bib, [], ["Regel"]))):
    try:
        still(f)
        check(f"{name}: kein Absturz", True)
    except OSError as e:          # Schritt 259: Umstellung meldet „unlesbar“ als OSError (Aufrufer: Hinweis)
        check(f"{name}: kein Absturz", isinstance(e, B.BibliothekUnlesbar), repr(e))
    except Exception as e:                              # noqa: BLE001
        check(f"{name}: kein Absturz", False, repr(e))
check("Dateien in anderer Kodierung unverändert", (roh(ansi), roh(utf16)) == vorher)

print("10) Ordner bereinigen: unlesbare Protokolle/Problemfotos")
w = os.path.join(tmp, "bereinigen")
datei(os.path.join(w, "neu.jpg"))
prot = datei(os.path.join(w, E.KI_PROTOKOLL_DATEI), TIEF)
erledigt = [{"Ordner": w, "Alt": "alt.jpg", "Neu": "neu.jpg"}]
try:
    n = still(db.stelle_protokolle_um, erledigt, w, os.path.join(tmp, "bereinigen_sich"))
    check("Zu tiefes Protokoll: übersprungen", n == 0 and roh(prot) == TIEF.encode(), n)
except Exception as e:                                  # noqa: BLE001
    check("Zu tiefes Protokoll: übersprungen", False, repr(e))
os.remove(prot)
for inhalt in ({"fotos": [1, 2], "geprueft": "x"}, {"fotos": {"alt.jpg": "Text"}, "geprueft": {}}):
    pf = datei(os.path.join(w, db.PROBLEMFOTOS), json.dumps(inhalt))
    try:
        still(db.stelle_problemfotos_um, erledigt, w)
        check(f"Problemfotos {str(inhalt)[:30]}: kein Absturz", True)
    except Exception as e:                              # noqa: BLE001
        check(f"Problemfotos {str(inhalt)[:30]}: kein Absturz", False, repr(e))
os.remove(pf)
w2 = os.path.join(tmp, "aufraeumen")
datei(os.path.join(w2, E.KI_PROTOKOLL_DATEI), json.dumps(["a"]))
try:
    db._protokolle_oberhalb(w2)
    check("Protokoll ohne Tabelle: unlesbar", False)
except ValueError:
    check("Protokoll ohne Tabelle: unlesbar", True)
bericht = datei(os.path.join(w2, "_Tagging_Auswertung_2026-01-01_00-00-00.csv"), "Datei;Neu_Tags\nx.jpg;a\n")
check("Bericht bleibt dann stehen", bool(db._wird_noch_gebraucht(bericht)), db._wird_noch_gebraucht(bericht))

print("11) Vergleichsübersicht: Kopfzeile mit Modellnamen geschützt")
vo = os.path.join(tmp, "vergleich")
os.makedirs(vo)
alt_name = E.VERGLEICH_NAME
try:
    E.VERGLEICH_NAME = ""
    zeile = {"Dateiname": "a.jpg", "Ordner": ".", "Status": "Vergleich", "KI_Antwort_Tags": "Hund",
             "Neu_Beschreibung": "Ein Hund"}
    for _ in range(2):
        still(ft.aktualisiere_vergleich, [zeile], vo, "=boese")
    pfad = ft.vergleich_pfad(vo)
    with open(pfad, encoding="utf-8-sig") as f:
        kopf = f.readline()
    check("Kopfzeile ohne Formelzelle", ";=boese" not in kopf and ";'=boese | Tags" in kopf, kopf)
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        spalten = csv.DictReader(f, delimiter=";").fieldnames
    check("Zweiter Lauf: Spalten nicht doppelt", len(spalten) == 5, spalten)
finally:
    E.VERGLEICH_NAME = alt_name

print("12) Einstellungen: BOM und zu tiefe Verschachtelung")
e_bom = datei(os.path.join(tmp, "e_bom.json"), json.dumps({"SPRACHE": "en"}), "utf-8-sig")
GE.lade_einstellungen(e_bom)
check("Einstellungen mit BOM: kein Ladefehler", GE.LADE_FEHLER == "", GE.LADE_FEHLER)
e_tief = datei(os.path.join(tmp, "e_tief.json"), TIEF)
try:
    werte = GE.lade_einstellungen(e_tief)
    check("Zu tief: Standardwerte + Hinweis", werte == dict(GE.STANDARD) and GE.LADE_FEHLER, GE.LADE_FEHLER)
except RecursionError as e:
    check("Zu tief: Standardwerte + Hinweis", False, repr(e))
try:
    GE.importiere_einstellungen(e_tief)
    check("Import zu tief: verständlicher Fehler", False)
except ValueError:
    check("Import zu tief: verständlicher Fehler", True)
alt_sprache = SP.SPRACHE
try:
    check("Programmsprache aus zu tiefer Datei: kein Absturz", SP.waehle_aus_einstellungen(e_tief) == alt_sprache)
    check("Programmsprache mit BOM gelesen", SP.waehle_aus_einstellungen(e_bom) == "en")
finally:
    SP.SPRACHE = alt_sprache
    SP.neu_laden()

if _alt_appdata is not None:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
