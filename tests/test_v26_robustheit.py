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
check("Schreiben mit Zeitlimit", "timeout=EXIFTOOL_TIMEOUT_SCHREIBEN" in inspect.getsource(ft.schreibe_metadaten))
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

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
