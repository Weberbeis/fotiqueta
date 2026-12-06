# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 268 (externe Analyse 05.12.2026): (1) ft_zahlen.ersetze_sicher - Zwischendateien im Bilderordner mit
# Wiederholung bei PermissionError und ohne verwaiste .tmp (KI-Protokoll, Problemfotos, Ordner-Angaben, lauf.json);
# (2) ExifTool-Strukturen maskieren auch [ und {, AppliedToDimensions nur als ganze Zahlen; (3) chmod 0o600 (hebt nur den
# Schreibschutz auf - unter Windows setzt chmod keine Zugriffsrechte, Schritt 269).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, stat, tempfile, importlib.util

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
Z = sys.modules["ft_zahlen"]
FP = sys.modules["ft_problemfotos"]
PR = sys.modules["ft_protokoll"]
OA = sys.modules["ft_ordnerangaben"]
SI = sys.modules["ft_sicherung"]
GE = sys.modules["ft_gesichter"]

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


tmpdir = tempfile.mkdtemp()
echtes_replace = os.replace
alt_sleep = Z.time.sleep
Z.time.sleep = lambda s: None


def gesperrt(n):
    """os.replace, das die ersten n Male mit PermissionError (WinError 5) scheitert."""
    zaehler = {"n": 0}
    def ersatz(a, b):
        zaehler["n"] += 1
        if zaehler["n"] <= n:
            raise PermissionError(5, "Zugriff verweigert")
        return echtes_replace(a, b)
    return ersatz, zaehler


print("1) ft_zahlen.ersetze_sicher")
try:
    ziel = os.path.join(tmpdir, "a.json")
    open(ziel, "w").write("ALT")
    open(ziel + ".tmp", "w").write("NEU")
    os.replace, z = gesperrt(2)
    Z.ersetze_sicher(ziel + ".tmp", ziel)
    os.replace = echtes_replace
    check("zwei Sperren, dann ersetzt", open(ziel).read() == "NEU" and z["n"] == 3
          and not os.path.exists(ziel + ".tmp"), z)

    open(ziel + ".tmp", "w").write("NEU2")
    os.replace, z = gesperrt(99)
    try:
        Z.ersetze_sicher(ziel + ".tmp", ziel)
        fehler = None
    except PermissionError as e:
        fehler = e
    os.replace = echtes_replace
    check("dauerhaft gesperrt: Fehler weitergereicht, nach 6 Versuchen",
          fehler is not None and z["n"] == Z.ERSETZEN_VERSUCHE, (fehler, z))
    check("... alte Datei unverändert, keine verwaiste .tmp",
          open(ziel).read() == "NEU" and not os.path.exists(ziel + ".tmp"))

    open(ziel + ".tmp", "w").write("X")
    try:
        Z.ersetze_sicher(ziel + ".tmp", os.path.join(tmpdir, "fehlt", "b.json"))
        fehler = None
    except OSError as e:
        fehler = e
    check("anderer OSError (Ordner fehlt): sofort gemeldet, .tmp entfernt",
          isinstance(fehler, OSError) and not isinstance(fehler, PermissionError)
          and not os.path.exists(ziel + ".tmp"), fehler)
finally:
    os.replace = echtes_replace


print("2) Die vier Speicherstellen überstehen eine kurze Sperre")
try:
    ordner = os.path.join(tmpdir, "Bilder")
    os.makedirs(ordner)
    os.replace, z = gesperrt(1)
    FP.speichere(ordner, {"geprueft": {}, "x": 1})
    check("Problemfotos gespeichert", json.load(open(FP.datei_pfad(ordner), encoding="utf-8"))["x"] == 1
          and z["n"] == 2, z)

    os.replace, z = gesperrt(1)
    pp = os.path.join(ordner, "proto.json")
    PR.speichere_ki_protokoll({"a.jpg": {"tags": ["Anna"]}}, pp)
    check("KI-Protokoll gespeichert", json.load(open(pp, encoding="utf-8"))["a.jpg"]["tags"] == ["Anna"]
          and z["n"] == 2, z)

    os.replace, z = gesperrt(1)
    p = OA.ordner_angaben_speichern(ordner, ["Luna"], ort="Musterdorf")
    check("Ordner-Angaben gespeichert", p and json.load(open(p, encoding="utf-8"))["ort"] == "Musterdorf"
          and z["n"] == 2, z)

    lauf = os.path.join(tmpdir, "lauf")
    os.makedirs(lauf)
    alt_lauf = SI.LAUF
    SI.LAUF = {"id": "x", "ordner": lauf, "kopf": {"art": "Test"}, "anzahl": 0}
    try:
        os.replace, z = gesperrt(1)
        SI.lauf_kopf_speichern()
    finally:
        SI.LAUF = alt_lauf
    check("lauf.json gespeichert", json.load(open(os.path.join(lauf, "lauf.json"), encoding="utf-8"))["art"] == "Test"
          and z["n"] == 2, z)
    os.replace = echtes_replace
    check("keine .tmp übrig", not [n for d in (ordner, lauf) for n in os.listdir(d) if n.endswith(".tmp")])
finally:
    os.replace = echtes_replace
    Z.time.sleep = alt_sleep


print("3) ExifTool-Strukturen")
check("[ und { werden maskiert", GE._struktur("[Anna]{x}") == "|[Anna|]|{x|}", GE._struktur("[Anna]{x}"))
check(", | wie bisher", GE._struktur("a,b|c") == "a|,b||c")
check("normaler Name unverändert", GE._struktur("Anna Muster") == "Anna Muster")
check("Maße als Zahlen übernommen", GE._gueltige_masse({"W": "4000", "H": 3000}) == {"W": 4000, "H": 3000, "Unit": "pixel"})
for schlecht in ({"W": "1,2}", "H": 3}, {"W": 0, "H": 5}, {"W": None, "H": 3}, "kaputt", None, {}):
    check(f"ungültig {schlecht!r} -> leer (Rohmaße lesen)", GE._gueltige_masse(schlecht) == {})


print("4) Sicherung ohne Schreibschutz")
quelle = os.path.join(tmpdir, "foto.jpg")
open(quelle, "wb").write(b"JPEGDATEN")
os.chmod(quelle, stat.S_IREAD)
try:
    src = open(os.path.join(paket, "ft_sicherung.py"), encoding="utf-8").read()
    check("chmod 0o600 statt 0o666", "os.chmod(tmp, 0o600)" in src and "0o666" not in src)
    kopie = os.path.join(tmpdir, "kopie.jpg")
    import shutil
    shutil.copy2(quelle, kopie)
    os.chmod(kopie, 0o600)
    check("0o600 hebt unter Windows den Schreibschutz auf", os.access(kopie, os.W_OK))
finally:
    for p in (quelle, os.path.join(tmpdir, "kopie.jpg")):
        if os.path.exists(p):
            os.chmod(p, stat.S_IWRITE)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
