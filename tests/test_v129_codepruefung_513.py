# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 513 (Funde der Code-Prüfung nach Schritt 512): (A) Verschieben auf ein anderes Laufwerk: Kopie fest auf der Platte, bevor das
# Original gelöscht wird; (B) Stoppen, während Fotiqueta Albums schreibt, bricht das Zurücknehmen nicht mehr mit einem
# Fehlertext ab, und ein alter Stopp gilt nicht für die nächste Aufgabe; (C) KI-Protokoll beim Zurücknehmen: ebenso
# erst auf die Platte, dann das Journal löschen.
import contextlib, errno, io, json, os, stat, sys, tempfile
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


import Fotiqueta_kern
M = sys.modules
SI, E, FX = M["ft_sicherung"], M["ft_einstellungen"], M["ft_exiftool"]
import dateinamen_bereinigen as db
import foto_backups as fb
tmp = tempfile.mkdtemp()
echt = {"rename": os.rename, "remove": os.remove, "fsync": os.fsync, "replace": os.replace}
db.ERSETZEN_PAUSE = 0


def schreib(p, inhalt):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(inhalt)
    return p


def lies(p):
    with open(p, "rb") as f:
        return f.read()


print("A) Verschieben auf ein anderes Laufwerk")
spur = []


def verschiebe(name, fsync=None, remove=None, schutz=False):
    """film von „Laufwerk 1“ nach „Laufwerk 2“ -> (Quelle, Ziel, Fehler)"""
    q, z = schreib(os.path.join(tmp, "L1", name), b"FILM" * 1000), os.path.join(tmp, "L2", name)
    os.makedirs(os.path.dirname(z), exist_ok=True)
    os.utime(q, (1_600_000_000, 1_600_000_000))
    if schutz:
        os.chmod(q, stat.S_IREAD)
    spur.clear()

    def rename(a, b):
        if a == q:
            raise OSError(errno.EXDEV, "anderes Laufwerk")
        spur.append("umbenennen")
        echt["rename"](a, b)

    def entferne(p, *a, **k):
        if p == q:
            spur.append("Original löschen")
            if remove:
                return remove(p)
        if not os.stat(p).st_mode & stat.S_IWRITE:           # wie Windows: Schreibgeschütztes lässt sich nicht löschen
            raise PermissionError(errno.EACCES, "Zugriff verweigert", p)
        return echt["remove"](p, *a, **k)

    def fest(nr):
        spur.append("fsync")
        return (fsync or echt["fsync"])(nr)
    os.rename, os.remove, os.fsync = rename, entferne, fest
    try:
        db.verschiebe_sicher(q, z)
        fehler = None
    except OSError as e:
        fehler = e
    finally:
        os.rename, os.remove, os.fsync = echt["rename"], echt["remove"], echt["fsync"]
    return q, z, fehler


def kein_fsync(nr):
    raise OSError(errno.EIO, "Eingabe-/Ausgabefehler")


def weg_trotz_fehler(p):
    echt["remove"](p)
    raise OSError(errno.EIO, "Netzlaufwerk weg")


q, z, f = verschiebe("a.mp4")
check("fest auf der Platte, dann der Name, dann erst das Original löschen", f is None
      and spur == ["fsync", "umbenennen", "Original löschen"], (f, spur))
check("... Datei angekommen, Dateidatum gleich, nichts doppelt", lies(z) == b"FILM" * 1000 and not os.path.exists(q)
      and int(os.path.getmtime(z)) == 1_600_000_000 and os.listdir(os.path.dirname(z)) == ["a.mp4"], os.listdir(os.path.dirname(z)))
q, z, f = verschiebe("b.mp4", fsync=kein_fsync)
check("Laufwerk schreibt nicht fest: Original bleibt, keine Kopie, keine Zwischendatei", f is not None and lies(q) == b"FILM" * 1000
      and os.listdir(os.path.dirname(z)) == ["a.mp4"] and "Original löschen" not in spur, (f, spur, os.listdir(os.path.dirname(z))))
check("... die Meldung sagt, was los ist", str(f) == db._db_text("kopie_nicht_fest", fehler="[Errno 5] Eingabe-/Ausgabefehler"), f)
q, z, f = verschiebe("c.mp4", remove=weg_trotz_fehler)
check("Original trotz Fehlermeldung schon gelöscht: die Kopie bleibt (einzige Fassung)", f is not None
      and not os.path.exists(q) and lies(z) == b"FILM" * 1000, f)
q, z, f = verschiebe("d.mp4", schutz=True)
check("schreibgeschützt, Original nicht löschbar: Original bleibt, Kopie wieder weg (nie doppelt)", isinstance(f, PermissionError)
      and os.path.isfile(q) and not os.path.exists(z) and not [n for n in os.listdir(os.path.dirname(z)) if "tmp" in n],
      (f, os.listdir(os.path.dirname(z))))
os.chmod(q, stat.S_IREAD | stat.S_IWRITE)

print("B) Stoppen, während Fotiqueta Albums schreibt")
bilder, sich = os.path.join(tmp, "Bilder"), os.path.join(tmp, "Sicherung")
os.makedirs(bilder)
E.SICHERUNG_ORDNER, E.SICHERUNG_ERSTELLEN, E.BILD_ORDNER, SI.PLATZ_RESERVE = sich, True, bilder, 0
prot = os.path.join(bilder, E.KI_PROTOKOLL_DATEI)


def lauf(namen):
    SI.starte_lauf_sicherung("Test", schreibt_immer=True)
    for n in namen:
        p = schreib(os.path.join(bilder, n), b"VORHER")
        SI.sichere_fuer_lauf(p, {"subject": ["vorher"]}, prot, n)
        schreib(p, b"NACHHER")
    kennung = SI.LAUF["id"]
    SI.beende_lauf_sicherung()
    return kennung


def protokoll():
    with open(prot, encoding="utf-8") as f:
        return {k: v["subject"][0] for k, v in json.load(f).items()}


def zurueck(laeufe):
    aus = io.StringIO()
    with contextlib.redirect_stdout(aus):
        return fb.laeufe_zuruecknehmen(sich, laeufe, bilder), aus.getvalue()


alt, neu = lauf(["x.jpg"]), lauf(["a.jpg", "b.jpg", "c.jpg"])
schreib(prot, json.dumps({n: {"subject": ["nachher"]} for n in ("a.jpg", "b.jpg", "c.jpg", "x.jpg")}).encode())
echte_sperre, gerufen = FX.schreib_sperre, []


def sperre():
    gerufen.append(1)
    if len(gerufen) >= 2:
        raise FX.WartenAufAlbumsGestoppt()
    return echte_sperre()


FX.schreib_sperre = sperre
try:
    r, aus = zurueck([alt, neu])
except RuntimeError as e:
    r, aus = e, ""
finally:
    FX.schreib_sperre = echte_sperre
stand = [lies(os.path.join(bilder, n)) for n in ("a.jpg", "b.jpg", "c.jpg", "x.jpg")]
check("kein Absturz: 1 Foto zurück, 2 nicht, kein Lauf zurückgenommen", r == (1, 2, 0), r)
check("... Fotos und KI-Protokoll passen zusammen", stand == [b"VORHER"] + [b"NACHHER"] * 3
      and protokoll() == {"a.jpg": "vorher", "b.jpg": "nachher", "c.jpg": "nachher", "x.jpg": "nachher"}, (stand, protokoll()))
check("... der ältere Lauf wird nicht mehr angefangen", len(gerufen) == 2, len(gerufen))
check("... Grund steht in der Ausgabe, Fehler stimmen fürs Abschlussfenster", "b.jpg" in aus and "Albums" in aus
      and fb.LETZTE_FEHLER == {"fotos": 2, "protokoll": 0, "laeufe": 0}, (fb.LETZTE_FEHLER, aus))
r, aus = zurueck([alt, neu])
check("erneutes Zurücknehmen holt alles", r == (4, 0, 2) and set(protokoll().values()) == {"vorher"}
      and all(lies(os.path.join(bilder, n)) == b"VORHER" for n in ("a.jpg", "b.jpg", "c.jpg", "x.jpg")), (r, protokoll()))

try:
    import gui_lauf
except ImportError as e:
    gui_lauf = None
    print(f"  (ohne Oberfläche: {e})")
if gui_lauf:
    gesehen = []
    l = gui_lauf.Lauf()
    l.stoppe()
    check("Stopp gesetzt", E.ABBRUCH_ANGEFORDERT is True)
    l.starte(lambda: gesehen.append(E.ABBRUCH_ANGEFORDERT))
    l.thread.join(10)
    check("alter Stopp gilt nicht für die nächste Aufgabe", gesehen == [False], gesehen)
    E.ABBRUCH_ANGEFORDERT = False

print("C) KI-Protokoll beim Zurücknehmen")
schreib(prot + ".journal", b"")
spur.clear()


def ersetze(a, b):
    spur.append("ersetzen")
    return echt["replace"](a, b)


def entferne(p, *a, **k):
    if str(p).endswith(".journal"):
        spur.append("Journal löschen")
    return echt["remove"](p, *a, **k)


def fest(nr):
    spur.append("fsync")
    return echt["fsync"](nr)


os.replace, os.remove, os.fsync = ersetze, entferne, fest
try:
    r = fb._setze_ki_protokoll([(prot, "a.jpg", {"subject": ["neu"]})])
finally:
    os.replace, os.remove, os.fsync = echt["replace"], echt["remove"], echt["fsync"]
check("fest auf der Platte, dann ersetzen, dann das Journal löschen", spur == ["fsync", "ersetzen", "Journal löschen"], spur)
check("... Eintrag gesetzt, keine Zwischendatei", r == (1, []) and protokoll()["a.jpg"] == "neu"
      and not [n for n in os.listdir(bilder) if n.endswith(fb.TMP_ENDUNG)], (r, os.listdir(bilder)))

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
