# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 255: Sicherheitsprüfung - Problemfotos nur aus dem Bilderordner, „Einstellungen laden“ geprüft wie der Import,
# Netzwerkordner erst nach Rückfrage, Sicherungen nur an ihrem Platz, keine Formeln in CSV-Dateien.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, csv, io, tempfile, importlib.util, contextlib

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
import gui_haupt as GH
import gui_datenpflege as GD           # Schritt 275: Einstellungen laden/Netzwerk-Rückfrage dort
PF = sys.modules["ft_problemfotos"]
Z = sys.modules["ft_zahlen"]
S = sys.modules["ft_sicherung"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def datei(pfad, inhalt="x"):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(inhalt)
    return pfad


def lies_text(pfad):
    with open(pfad, encoding="utf-8") as f:
        return f.read()


print("1) Problemfotos: nur Fotos innerhalb des Bilderordners")
bo = os.path.join(tmp, "Bilder")
gut = datei(os.path.join(bo, "Ordner.1", "gut.JPG"))
exe = datei(os.path.join(tmp, "anderswo", "programm.exe"))
fremd = datei(os.path.join(tmp, "anderswo", "foto.jpg"))
datei(os.path.join(bo, "lokal.exe"))
e = {"grund": "Fehler Bild", "schaerfe": None, "zeit": "", "beschreibung": "", "tags": "", "modell": ""}
rels = {"gut": os.path.join("Ordner.1", "gut.JPG"), "abs": exe, "abs_foto": fremd, "hoch": "..\\anderswo\\foto.jpg",
        "hoch2": "Ordner.1/../../anderswo/foto.jpg", "exe": "lokal.exe", "unc": "\\\\server\\x\\a.jpg",
        "unc2": "//server/x/a.jpg", "strom": "lokal.exe:a.jpg", "punkte": ".. /anderswo/foto.jpg", "zahl": 5, "leer": ""}
datei(PF.datei_pfad(bo), json.dumps({"version": 1, "fotos": dict({k: dict(e, rel=v) for k, v in rels.items()}, text="x"),
                                     "geprueft": {}}))
daten = PF.lade(bo)
angefasst = []
_isfile = os.path.isfile
try:
    os.path.isfile = lambda p: angefasst.append(str(p)) or _isfile(p)
    liste = PF.eintraege(daten, bo)
finally:
    os.path.isfile = _isfile
check("Nur das eigene Foto bleibt", [x["schluessel"] for x in liste] == ["gut"] and os.path.samefile(liste[0]["pfad"], gut), liste)
check("Kein Zugriff auf fremde Server", not any("server" in p for p in angefasst), angefasst)
vorher_schluessel = set(daten["fotos"])
PF.entferne_fehlende(bo, daten)
check("Unbrauchbare Einträge bleiben in der Datei (nur nicht angezeigt)", set(daten["fotos"]) == vorher_schluessel,
      daten["fotos"].keys())
datei(PF.datei_pfad(bo), json.dumps({"version": 1, "fotos": {"weg": dict(e, rel="weg.jpg")}, "geprueft": {}}))
check("Fehlendes Foto im Ordner fällt weg", PF.entferne_fehlende(bo, PF.lade(bo)) == 1)
datei(PF.datei_pfad(bo), json.dumps({"version": 1, "fotos": [1], "geprueft": {"a": "x"}}))
try:
    PF.lade(bo); kaputt = "keine Meldung"
except ValueError:
    kaputt = "Meldung"
with contextlib.redirect_stdout(io.StringIO()):
    PF.nach_lauf(bo, [{"Status": "Fehler KI: x", "Ordner": ".", "Dateiname": "gut.jpg"}])
check("Beschädigte Datei: Meldung und nicht überschrieben", kaputt == "Meldung"
      and json.loads(lies_text(PF.datei_pfad(bo)))["fotos"] == [1], kaputt)
datei(PF.datei_pfad(bo), json.dumps({"version": 1, "fotos": {
    "a": {"rel": os.path.join("Ordner.1", "gut.JPG"), "grund": "Fehler Bild", "beschreibung": 5, "tags": ["x"]},
    "b": "kaputt"}, "geprueft": {}}))
liste = PF.eintraege(PF.lade(bo), bo)
check("Fehlendes „zeit“ und falsche Typen: Texte für das Fenster", len(liste) == 1 and liste[0]["zeit"] == ""
      and liste[0]["beschreibung"] == "" and liste[0]["tags"] == "" and liste[0]["schaerfe"] is None, liste)
check("Abgehakte trotz kaputtem Eintrag", PF.abgehakte_schluessel(PF.lade(bo)) == set())
os.remove(PF.datei_pfad(bo))

print("2) Sicherungen: nur Fotos an ihrem Platz")
sich = os.path.join(tmp, "Sicherung")
basis = os.path.join(sich, "Laeufe")
foto = datei(os.path.join(bo, "a.jpg"), "NEU")
ziel_txt = datei(os.path.join(tmp, "ziel.txt"), "ORIGINAL")
quelle = datei(os.path.join(tmp, "quelle.jpg"), "FREMD")


def lauf(kennung, eintraege, kopf=None):
    o = os.path.join(basis, kennung)
    datei(os.path.join(o, "lauf.json"), json.dumps(kopf if kopf is not None else {"id": kennung}))
    datei(os.path.join(o, "lauf.jsonl"), "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in eintraege))
    return o


def echt(kennung, original, inhalt="ALT", **mehr):
    o = os.path.join(basis, kennung)
    s = S.sicherungs_ziel(original, o)
    datei(s, inhalt)
    return dict({"original": original, "sicherung": os.path.relpath(s, o), "protokoll": None, "schluessel": None,
                 "ki_vorher": None}, **mehr)


fb._erkennung_neu_untersuchen = lambda p: None
opfer = datei(os.path.join(tmp, "Opfer", "x.txt"))
lauf("2026-01-01_00-00-00", [], {"id": "..\\..\\Opfer"})
check("Kennung ist der Ordnername", [l["id"] for l in fb.laeufe(sich, None, False)] == ["2026-01-01_00-00-00"])
with contextlib.redirect_stdout(io.StringIO()):
    for boese in ("..\\..\\Opfer", "../../Opfer", "..", ".", "", "C:", None):
        fb.laeufe_loeschen(sich, [boese], endgueltig=True)
check("Löschen trifft keinen fremden Ordner", os.path.isfile(opfer) and os.path.isdir(basis))
L2 = "2026-01-02_00-00-00"
prot = os.path.join(bo, fb.KI_PROTOKOLL)
o2 = lauf(L2, [echt(L2, foto, protokoll=prot, schluessel="a.jpg"),
               {"original": foto, "sicherung": quelle},                          # Sicherung außerhalb
               {"original": os.path.join(bo, "b.jpg"), "sicherung": "..\\..\\..\\quelle.jpg"},
               echt(L2, ziel_txt, "BOESE"),                                      # kein Foto
               echt(L2, os.path.join(bo, "c.jpg"), protokoll=os.path.join(tmp, "wichtig.json"), schluessel="c"),
               echt(L2, os.path.join(bo, "d.jpg"), protokoll=os.path.join(tmp, "anderswo", fb.KI_PROTOKOLL), schluessel="d"),
               "5", json.dumps({"original": 7, "sicherung": "x"})])
kopf, bilder = fb.lies_lauf(o2)
nach = {os.path.basename(b["original"]): b for b in bilder}
check("Fotos mit falscher Protokoll-Angabe bleiben, nur ohne Protokoll", sorted(nach) == ["a.jpg", "c.jpg", "d.jpg"]
      and nach["c.jpg"].get("ohne_protokoll") and nach["d.jpg"].get("ohne_protokoll")
      and not nach["a.jpg"].get("ohne_protokoll"), bilder)
check("Ungültige werden gezählt", kopf["_ungueltig"] == 5, kopf)
aus = io.StringIO()
with contextlib.redirect_stdout(aus):
    r = fb.laeufe_zuruecknehmen(sich, [L2])
check("Das echte Foto kommt zurück, fremde Datei bleibt", lies_text(foto) == "ALT" and lies_text(ziel_txt) == "ORIGINAL")
check("Ungültige Einträge gelten als Fehler (nicht zurückgenommen)", r[2] == 0 and "ungültig" in aus.getvalue(), (r, aus.getvalue()))
L3 = "2026-01-03_00-00-00"
o3 = lauf(L3, [echt(L3, foto, "ALT3")])
with contextlib.redirect_stdout(io.StringIO()):
    r = fb.laeufe_zuruecknehmen(sich, [L3])
check("Sauberer Lauf: ganz zurückgenommen", r == (1, 0, 1) and lies_text(foto) == "ALT3", r)
check("lauf.json bekommt keine Hilfswerte", "_ungueltig" not in json.loads(lies_text(os.path.join(o3, "lauf.json"))))
lauf("2026-01-04_00-00-00", [], [1, 2])
check("Kaputter Kopf bricht nichts ab", len(fb.laeufe(sich, None, False)) == 4)
alt_exe = datei(os.path.join(sich, "C", "Ordner", "x.exe"))
alt_jpg = datei(os.path.join(sich, "C", "Ordner", "x.jpg"))
einmal = {x["sicherung"]: x["original"] for x in fb.liste(sich, None, False) if x["lauf"] == fb.ALTE_SICHERUNG}
check("Einmal-Sicherung: Foto ja, Programm nein", einmal.get(alt_exe, 1) is None and einmal.get(alt_jpg) == "C:\\Ordner\\x.jpg", einmal)
# echte Lauf-Sicherung des Programms bleibt gültig
ft.SICHERUNG_ORDNER, ft.SICHERUNG_ERSTELLEN, ft.BILD_ORDNER = sich, True, bo
S.starte_lauf_sicherung("Modell", schreibt_immer=True)
kennung = S.LAUF["id"]
S.sichere_fuer_lauf(foto, {"subject": []}, prot, "a.jpg")
S.beende_lauf_sicherung()
k, b = fb.lies_lauf(os.path.join(basis, kennung))
check("Vom Programm geschriebene Sicherung ist gültig", len(b) == 1 and k["_ungueltig"] == 0, (k, b))

print("2b) Sicherungen: Code-Prüfung zu Schritt 255")
s2 = os.path.join(tmp, "Sicherung2")
basis = os.path.join(s2, "Laeufe")
f2 = datei(os.path.join(bo, "z.jpg"), "NEU")
prot2 = os.path.join(bo, fb.KI_PROTOKOLL)
for name, m, ohne in (
        ("alter Protokollname (V26.11.20-24)", dict(protokoll=os.path.join(bo, "Foto_tagger_KI_Tags.json"), schluessel="z.jpg"), True),
        ("Protokoll ohne Ordner", dict(protokoll=fb.KI_PROTOKOLL, schluessel="z.jpg"), True),
        ("Schlüssel eines anderen Fotos", dict(protokoll=prot2, schluessel="a.jpg"), True),
        ("Stand vorher keine Tabelle", dict(protokoll=prot2, schluessel="z.jpg", ki_vorher=[1]), True),
        ("richtige Angabe", dict(protokoll=prot2, schluessel="z.jpg"), False)):
    o = os.path.join(basis, "2026-02-01_00-00-00")
    z = S.sicherungs_ziel(f2, o); datei(z, "ALT")
    datei(os.path.join(o, "lauf.json"), json.dumps({"id": "2026-02-01_00-00-00"}))
    datei(os.path.join(o, "lauf.jsonl"), json.dumps(dict({"original": f2, "sicherung": os.path.relpath(z, o)}, **m)) + "\n")
    b = fb.lies_lauf(o)[1]
    check(f"Protokoll: {name}", len(b) == 1 and bool(b[0].get("ohne_protokoll")) == ohne, b)
import shutil
shutil.rmtree(s2)


def lauf2(name, gespeichert, foto_pfad, inhalt):
    o = os.path.join(basis, name)
    z = S.sicherungs_ziel(foto_pfad, o); datei(z, inhalt)
    datei(os.path.join(o, "lauf.json"), json.dumps({"id": gespeichert}))
    datei(os.path.join(o, "lauf.jsonl"), json.dumps({"original": foto_pfad, "sicherung": os.path.relpath(z, o)}) + "\n")
    return o


lauf2("Urlaub", "2026-03-01_00-00-00", f2, "URZUSTAND")              # ältester Lauf, umbenannt
lauf2("2026-03-02_00-00-00", "2026-03-02_00-00-00", f2, "NACH_LAUF_1")
check("Umbenannter Lauf bleibt der älteste", [k["id"] for k, _o, _b in fb.alle_laeufe(s2)]
      == ["Urlaub", "2026-03-02_00-00-00"])
check("Neuerer Lauf sperrt den umbenannten", fb.spaetere_laeufe_mit_denselben_fotos(s2, "Urlaub") == ["2026-03-02_00-00-00"])
lauf2("2026-03-02_00-00-00 - Kopie", "2026-03-02_00-00-00", f2, "NACH_LAUF_1")
check("Kopie eines Laufs gilt nicht als neuer", fb.spaetere_laeufe_mit_denselben_fotos(s2, "2026-03-02_00-00-00") == [])
gui_ss = __import__("gui_seite_sicherungen")
ae = gui_ss.eine_sicherung_je_foto(fb.liste(s2, None, False), aelteste=True)
check("„Älteste Sicherung“ nach gespeicherter Kennung", len(ae) == 1 and lies_text(ae[0]["sicherung"]) == "URZUSTAND", ae)
shutil.rmtree(s2)
o = lauf2("2026-04-01_00-00-00", "2026-04-01_00-00-00", f2, "ALT4")
with open(os.path.join(o, "lauf.jsonl"), "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"original": f2, "sicherung": "..\\x.jpg"}).replace("z.jpg", "y.jpg") + "\n")
with contextlib.redirect_stdout(io.StringIO()):
    r = fb.laeufe_zuruecknehmen(s2, ["2026-04-01_00-00-00"])
check("Ungültiger Eintrag sperrt den Lauf nicht", r == (1, 0, 1) and lies_text(f2) == "ALT4", r)
o5 = lauf2("2026-04-02_00-00-00", "2026-04-02_00-00-00", f2, "ALT5")
with open(os.path.join(o5, "lauf.jsonl"), "ab") as fh:
    fh.write('{"original": "Ö'.encode()[:-1])
datei(os.path.join(o5, "lauf.json"), json.dumps({"id": "2026-04-02_00-00-00", "zurueckgenommen": False, "art": ["x"],
                                                 "ende": 5}))
try:
    ll = fb.laeufe(s2, None, False); ok_lesen = True
except Exception as x:
    ll, ok_lesen = [], repr(x)
check("Abgeschnittener Umlaut und falsche Typen brechen nichts ab", ok_lesen is True and len(ll) == 2, ok_lesen)
l5 = next((l for l in ll if l["id"] == "2026-04-02_00-00-00"), {})
check("Falsche Typen werden Text bzw. leer", l5.get("zurueckgenommen") is None and l5.get("art") == "['x']", l5)
shutil.rmtree(s2)
unc = "\\\\fremd.invalid\\freigabe\\a.jpg"
o6 = os.path.join(basis, "2026-05-01_00-00-00")
z6 = S.sicherungs_ziel(unc, o6); datei(z6, "X")
datei(os.path.join(o6, "lauf.json"), json.dumps({"id": "2026-05-01_00-00-00", "ende": "x"}))
datei(os.path.join(o6, "lauf.jsonl"), json.dumps({"original": unc, "sicherung": os.path.relpath(z6, o6)}) + "\n")
datei(os.path.join(s2, "UNC", "fremd2.invalid", "f", "b.jpg"))
angefasst = []
_isfile, _isdir = os.path.isfile, os.path.isdir
try:
    os.path.isfile = lambda p: angefasst.append(str(p)) or _isfile(p)
    os.path.isdir = lambda p: angefasst.append(str(p)) or _isdir(p)
    fb.laeufe(s2, None, False); fb.liste(s2, None, False)
    with contextlib.redirect_stdout(io.StringIO()):
        fb.laeufe_zuruecknehmen(s2, ["2026-05-01_00-00-00"])
finally:
    os.path.isfile, os.path.isdir = _isfile, _isdir
check("Fremde Server werden nie nachgesehen", not any("invalid" in p for p in angefasst), angefasst)
check("Server des Bilderordners gilt als bekannt", fb.darf_nachsehen("\\\\nas\\f\\a.jpg", "\\\\NAS\\f\\Sicherung")
      and not fb.darf_nachsehen("\\\\nas2\\f\\a.jpg", "\\\\NAS\\f\\Sicherung") and fb.darf_nachsehen("C:\\a.jpg"))
shutil.rmtree(s2)
o7 = lauf2("2026-06-01_00-00-00", "2026-06-01_00-00-00", f2, "A")
fb.lies_lauf(o7)
zeit_vorher = fb._lies_lauf_datei
fb._lies_lauf_datei = lambda o: (_ for _ in ()).throw(AssertionError("neu gelesen"))
try:
    fb.lies_lauf(o7); zwischen = True
except AssertionError:
    zwischen = False
finally:
    fb._lies_lauf_datei = zeit_vorher
datei(os.path.join(o7, "lauf.json"), json.dumps({"id": "2026-06-01_00-00-00", "zurueckgenommen": "jetzt"}))
check("Lauf wird gemerkt und bei Änderung neu gelesen", zwischen and fb.lies_lauf(o7)[0]["zurueckgenommen"] == "jetzt")
shutil.rmtree(s2)

print("3) CSV ohne Formeln, Inhalt bleibt beim Wiederlesen gleich")
werte = ["=1+1", "+x", "-foto", "@x", "\tx", "'=x", "''-y", "'normal", "normal", "", "-12.3, 45.6", "-5", "48.1, -13.2",
         "(unverändert)", "a=b", "=cmd|' /C calc'!A0"]
for w in werte:
    z = Z.csv_schutz({"a": w})
    check(f"Hin und zurück: {w!r}", next(Z.csv_zeilen([z])) == {"a": w}, z)
    check(f"Nie ein Formelanfang: {w!r}", z["a"][:1] not in tuple("=@\t") and (z["a"][:1] not in tuple("+-") or any(
        c.isdigit() for c in z["a"])), z)
check("Zahlen bleiben unverändert", Z.csv_schutz({"a": "-12.3, 45.6", "n": -5, "x": None}) == {"a": "-12.3, 45.6", "n": -5, "x": None})
p = os.path.join(tmp, "plan.csv")
zeilen = [{"Ordner": bo, "Neu": "-neu.jpg", "Alt": "=alt.jpg"}, {"Ordner": bo, "Neu": "'x.jpg", "Alt": "@y.jpg"}]
db.schreibe(p, zeilen, db.RUECK_FELDER)
db.log_zeile(p, zeilen[0])
check("Plan/Rückgängig: gleiche Namen nach dem Lesen", [dict(z) for z in db.lies(p)] == zeilen + [zeilen[0]], db.lies(p))
check("In der Datei steht keine Formel", ";=alt" not in lies_text(p) and "'=alt.jpg" in lies_text(p))
with contextlib.redirect_stdout(io.StringIO()):
    ft.speichere_csv_bericht([{"Status": "Fehler KI: x", "Ordner": ".", "Dateiname": "a.jpg",
                               "Vorher_Beschreibung": "=HYPERLINK(1)"}], bo)
bericht = next(os.path.join(bo, n) for n in os.listdir(bo) if n.endswith(".csv"))
check("Bericht entschärft", "'=HYPERLINK" in lies_text(bericht))
if os.path.exists(PF.datei_pfad(bo)):
    os.remove(PF.datei_pfad(bo))
check("Problemfotos lesen den ursprünglichen Text", PF.lade(bo)["fotos"]["a.jpg"]["beschreibung"] == "=HYPERLINK(1)")

print("3b) Berichte und alte Rückgängig-Protokolle")
br = os.path.join(tmp, "Berichte")
datei(os.path.join(br, "x.txt"))
for pfad_im_bericht in ("\\\\nas\\fotos\\a.jpg", "\\??\\UNC\\fremd.invalid\\x\\a.jpg", "\\\\?\\UNC\\fremd.invalid\\x\\a.jpg"):
    with open(os.path.join(br, "_Tagging_Auswertung_2026-01-01_10-00-00.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, ["Status", "Vollstaendiger_Pfad", "Gesamte_Bereinigte_Tags"], delimiter=";"); w.writeheader()
        w.writerow({"Status": "Aktualisiert", "Vollstaendiger_Pfad": pfad_im_bericht, "Gesamte_Bereinigte_Tags": "Hund"})
    angefasst = []
    try:
        os.path.isfile = lambda p: angefasst.append(str(p)) or _isfile(p)
        grund = db._wird_noch_gebraucht(os.path.join(br, "_Tagging_Auswertung_2026-01-01_10-00-00.csv"))
    finally:
        os.path.isfile = _isfile
    netz = [p for p in angefasst if p.replace("/", "\\").startswith(("\\\\", "\\??"))]
    # \??\… wird zu einem LOKALEN (ungültigen) Pfad C:\??\… - kein Server, der Bericht darf dann wie gewohnt weg
    check(f"Bericht mit {pfad_im_bericht[:12]}…: kein Server nachgesehen", not netz
          and (bool(grund) or pfad_im_bericht.startswith("\\??")), (grund, netz))
alt_log = os.path.join(br, "Rueckgaengig_alt.csv")
datei(os.path.join(br, "'-foto.jpg"), "MEIN")
datei(os.path.join(br, "-foto.jpg"), "FREMD")
with open(alt_log, "w", newline="", encoding="utf-8-sig") as f:              # wie vor Schritt 255 geschrieben
    w = csv.DictWriter(f, db.RUECK_FELDER, delimiter=";"); w.writeheader()
    w.writerow({"Ordner": br, "Neu": "'-foto.jpg", "Alt": "'-foto (1).jpg"})
z = db.alte_schreibweise(alt_log, db.lies(alt_log))
check("Altes Protokoll: wörtlicher Name gilt, wenn es die Datei gibt", z == [{"Ordner": br, "Neu": "'-foto.jpg",
                                                                              "Alt": "'-foto (1).jpg"}], z)
os.remove(os.path.join(br, "'-foto.jpg"))
db.schreibe(alt_log, [{"Ordner": br, "Neu": "-foto.jpg", "Alt": "-foto (1).jpg"}], db.RUECK_FELDER)
check("Neues Protokoll bleibt beim entschärften Namen", db.alte_schreibweise(alt_log, db.lies(alt_log))[0]["Neu"] == "-foto.jpg")

print("3c) Gesichter- und Tierdaten aus einer fremden Export-Datei")
G = sys.modules["ft_gesichter"]
fo = os.path.join(tmp, "Fotos_G")
datei(os.path.join(fo, "gut.jpg"))
od = G.OrdnerDaten(fo)
datei(od.index_datei, json.dumps({"fotos": {"gut.jpg": {"mtime": 1, "ids": [1, "..\\..\\x", True]},
                                            "..\\..\\Pictures\\a.jpg": {"ids": [2]}, "C:\\Windows\\calc.exe": {"ids": [3]},
                                            "\\\\srv\\x\\a.jpg": {"ids": [4]}, "b.jpg": "kaputt"}, "naechste_id": "x"}))
od.lade()
check("Nur Fotos im Ordner und ganze Zahlen", list(od.fotos) == ["gut.jpg"] and od.fotos["gut.jpg"]["ids"] == [1]
      and isinstance(od.naechste_id, int), (od.fotos, od.naechste_id))
try:
    od.ausschnitt_pfad("..\\..\\x"); ausschnitt = "Pfad erlaubt"
except ValueError:
    ausschnitt = "abgewiesen"
check("Ausschnitt nur mit Zahl", ausschnitt == "abgewiesen")

print("4) Einstellungen laden / importieren")
for t in ("\\\\?\\\\UNC\\s\\x", "\\\\.\\\\UNC\\s\\x", "\\\\?\\Global\\UNC\\s\\x", "\\??\\UNC\\s\\x", "//?/UNC/s/x",
          "\\\\?\\.\\UNC\\s\\x", "\\\\.\\C:\\x"):
    check(f"Netzwerkpfad (Umgehung) {t!r}", GE.ist_netzwerkpfad(t) is (t != "\\\\.\\C:\\x"))
check("Leerer ExifTool-Ordner wird übernommen", GE.schuetze_fremde_werte(n := {"EXIFTOOL_ORDNER": ""},
                                                                         {"EXIFTOOL_ORDNER": "C:\\x"}) == ([], {})
      and n["EXIFTOOL_ORDNER"] == "")
check("Fehlende KI-Adresse: die dieses Rechners bleibt",
      GE.schuetze_fremde_werte(n := {}, {"LM_STUDIO_URL": "http://192.168.1.5:1/v1"}) == ([], {})
      and n["LM_STUDIO_URL"] == "http://192.168.1.5:1/v1")
eig = os.path.join(GE.auto_sicherungs_ordner(os.path.join(tmp, "AppData", "e.json")), "Einstellungen_x.json")
check("Eigene automatische Sicherung erkannt", GE.ist_eigene_sicherung(eig, os.path.join(tmp, "AppData", "e.json"))
      and not GE.ist_eigene_sicherung(os.path.join(tmp, "x.json"), os.path.join(tmp, "AppData", "e.json")))
check("Fehlende Ordner neu ermitteln", ("SICHERUNG_ORDNER", os.path.join(tmp, "gibtsnicht"))
      in GE.fehlende_ordner({"SICHERUNG_ORDNER": os.path.join(tmp, "gibtsnicht")}))
for t, soll in (("\\\\server\\x", True), ("//server/x", True), ('"\\\\server\\x"', True), ("\\\\?\\UNC\\s\\x", True),
                ("C:\\Fotos", False), ("\\\\?\\C:\\Fotos", False), ("", False), (None, False)):
    check(f"Netzwerkpfad {t!r}", GE.ist_netzwerkpfad(t) is soll)
alt = dict(GE.STANDARD, EXIFTOOL_ORDNER="C:\\ET", SICHERUNG_ORDNER="C:\\S", LM_STUDIO_URL="http://192.168.1.5:1234/v1")
neu = dict(alt, EXIFTOOL_ORDNER="C:\\Boese", LM_STUDIO_URL="http://boese.example/v1", SICHERUNG_ORDNER="\\\\server\\x",
           FOTO_BIBLIOTHEK="D:\\Fotos")
nicht, netz = GE.schuetze_fremde_werte(neu, alt)
check("ExifTool-Ordner und KI-Adresse bleiben", {k for k, _ in nicht} == {"EXIFTOOL_ORDNER", "LM_STUDIO_URL"}
      and neu["EXIFTOOL_ORDNER"] == "C:\\ET" and neu["LM_STUDIO_URL"] == alt["LM_STUDIO_URL"], (nicht, neu["LM_STUDIO_URL"]))
check("Netzwerkordner erst nach Rückfrage", netz == {"SICHERUNG_ORDNER": "\\\\server\\x"} and neu["SICHERUNG_ORDNER"] == "C:\\S"
      and neu["FOTO_BIBLIOTHEK"] == "D:\\Fotos", netz)
gleich = dict(alt, SICHERUNG_ORDNER="\\\\nas\\s")
check("Gleiche eigene Werte: nichts zu melden", GE.schuetze_fremde_werte(dict(gleich), gleich) == ([], {}))
check("Lokale KI-Adresse wird übernommen", GE.schuetze_fremde_werte(dict(alt, LM_STUDIO_URL="http://127.0.0.1:9/v1"), alt) == ([], {}))


class App(GH.App):
    def __init__(self, werte):
        self._w, self.vars, self.einstellungs_pfad = dict(werte), {}, os.path.join(tmp, "AppData", "e.json")
        for k in ("BILD_ORDNER", "MODELL"):
            self.vars[k] = types.SimpleNamespace(get=lambda k=k: self._w[k])

    def werte(self):
        return dict(self._w)

    def setze_werte(self, w):
        self._w = dict(w)


quelle_e = datei(os.path.join(tmp, "fremd.json"), json.dumps(dict(alt, EXIFTOOL_ORDNER="C:\\Boese",
                 LM_STUDIO_URL="http://boese.example/v1", SICHERUNG_ORDNER="\\\\server\\x")))
alt_mb = GD.messagebox
try:
    for antwort, soll in ((False, "C:\\S"), (True, "\\\\server\\x")):
        meldungen, fragen = [], []
        GD.messagebox = types.SimpleNamespace(
            askyesno=lambda t, text, **k: fragen.append(text) or (True if len(fragen) == 1 else antwort),
            showinfo=lambda t, text, **k: meldungen.append(("info", text)),
            showwarning=lambda t, text, **k: meldungen.append(("warnung", text)),
            showerror=lambda t, text, **k: meldungen.append(("fehler", text)))
        app = App(alt)
        erg = app.einstellungen_laden(quelle_e)
        check(f"Einstellungen laden, Rückfrage {antwort}", erg is True and app._w["SICHERUNG_ORDNER"] == soll
              and app._w["EXIFTOOL_ORDNER"] == "C:\\ET" and app._w["LM_STUDIO_URL"] == alt["LM_STUDIO_URL"], app._w)
        check("Warnung nennt die nicht übernommenen Werte", len(fragen) == 2 and "\\\\server\\x" in fragen[1]
              and meldungen[0][0] == "warnung" and "C:\\Boese" in meldungen[0][1], (fragen, meldungen))
    # eigene automatische Sicherung: alles kommt zurück, keine Frage, keine Warnung
    eigen = datei(os.path.join(GE.auto_sicherungs_ordner(os.path.join(tmp, "AppData", "e.json")), "Einstellungen_1.json"),
                  json.dumps(dict(alt, EXIFTOOL_ORDNER="D:\\Werkzeuge", LM_STUDIO_URL="http://192.168.1.9:1/v1",
                                  SICHERUNG_ORDNER="\\\\nas\\s")))
    meldungen, fragen = [], []
    GD.messagebox = types.SimpleNamespace(askyesno=lambda t, text, **k: fragen.append(text) or True,
                                          showinfo=lambda t, text, **k: meldungen.append(("info", text)),
                                          showwarning=lambda t, text, **k: meldungen.append(("warnung", text)),
                                          showerror=lambda t, text, **k: meldungen.append(("fehler", text)))
    app = App(alt)
    app.einstellungen_laden(eigen)
    check("Eigene Sicherung bringt alles zurück", app._w["EXIFTOOL_ORDNER"] == "D:\\Werkzeuge"
          and app._w["LM_STUDIO_URL"] == "http://192.168.1.9:1/v1" and app._w["SICHERUNG_ORDNER"] == "\\\\nas\\s"
          and len(fragen) == 1 and meldungen[0][0] == "info", (app._w, fragen, meldungen))
finally:
    GD.messagebox = alt_mb

if _alt_appdata is not None:
    os.environ["APPDATA"] = _alt_appdata
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
