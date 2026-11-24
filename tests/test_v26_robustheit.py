# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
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
