# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 512 (externe Prüfung von Fotiqueta Albums, 23.12.2026 - dieselben Stellen gibt es hier): (1) Verwerfen einer Lauf-Sicherung:
# erst der Vermerk, dann löschen; (2) Kopien fest auf der Platte (fsync), bevor sie ihren Namen bekommen bzw. das Foto
# ersetzen; (3) je Lauf zählt nur die erste Sicherung eines Fotos.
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
SI, E, Z = M["ft_sicherung"], M["ft_einstellungen"], M["ft_zahlen"]
import foto_backups as fb
tmp = tempfile.mkdtemp()
bilder, sich = os.path.join(tmp, "Bilder"), os.path.join(tmp, "Sicherung")
os.makedirs(bilder)
E.SICHERUNG_ORDNER, E.SICHERUNG_ERSTELLEN, E.BILD_ORDNER, SI.PLATZ_RESERVE = sich, True, bilder, 0
echt_fsync, echt_replace, echt_zeile, echt_remove = os.fsync, os.replace, SI._lauf_zeile, os.remove


def foto(name, inhalt=b"VORHER"):
    p = os.path.join(bilder, name)
    schreib(p, inhalt)
    return p


def schreib(p, inhalt):
    with open(p, "wb") as f:
        f.write(inhalt)


def lies(p):
    with open(p, "rb") as f:
        return f.read()


def sichere(p, ki=None):
    """Sichern -> None oder der Fehler."""
    try:
        SI.sichere_fuer_lauf(p, ki, None, None)
    except Exception as e:
        return e


def kopie(p):
    return SI.lang_pfad(SI.sicherungs_ziel(p, SI.LAUF["ordner"]))


def start():
    SI.starte_lauf_sicherung("Test", schreibt_immer=True)


def zurueck():
    """Lauf beenden und zurücknehmen -> (Fotos ok, Fehler, Läufe zurück)."""
    kennung = SI.LAUF["id"]
    SI.beende_lauf_sicherung()
    with contextlib.redirect_stdout(io.StringIO()):
        return fb.laeufe_zuruecknehmen(sich, [kennung], bilder)


def voll(*a, **k):
    raise OSError(errno.ENOSPC, "No space left on device")


print("1) Verwerfen: erst der Vermerk, dann löschen")
a, b = foto("a.jpg"), foto("b.jpg")
start()
check("beide gesichert", sichere(a) is None and sichere(b) is None and SI.LAUF["anzahl"] == 2)
reihe = []
SI._lauf_zeile = lambda d: (reihe.append(("vermerk", os.path.isfile(kopie(a)))), echt_zeile(d))
SI.verwirf_lauf_sicherung(a)
SI._lauf_zeile = echt_zeile
check("beim Vermerk liegt die Sicherung noch da", reihe == [("vermerk", True)], reihe)
check("... danach ist sie weg und zählt nicht mehr", not os.path.exists(kopie(a)) and SI.LAUF["anzahl"] == 1, SI.LAUF["anzahl"])
SI._lauf_zeile = voll
SI.verwirf_lauf_sicherung(b)
SI._lauf_zeile = echt_zeile
check("Vermerk scheitert (Platte voll): Sicherung bleibt, das Foto zählt weiter", os.path.isfile(kopie(b)) and SI.LAUF["anzahl"] == 1)
r = zurueck()
check("... der Lauf lässt sich ohne Fehler zurücknehmen", r == (1, 0, 1) and lies(b) == b"VORHER", r)

c = foto("c.jpg")
d = foto("d.jpg")
start(); sichere(c); sichere(d)


def gesperrt(p, *x, **k):
    if os.path.basename(p) == "c.jpg":
        raise PermissionError(errno.EACCES, "gesperrt")
    return echt_remove(p, *x, **k)


os.remove = gesperrt
try:
    SI.verwirf_lauf_sicherung(c)
finally:
    os.remove = echt_remove
check("Löschen scheitert: Datei bleibt liegen, das Foto ist trotzdem aus dem Lauf", os.path.isfile(kopie(c))
      and SI.LAUF["anzahl"] == 1 and [os.path.basename(x["original"]) for x in fb.lies_lauf(SI.LAUF["ordner"])[1]] == ["d.jpg"])
r = zurueck()
check("... Zurücknehmen ohne Fehler", r == (1, 0, 1), r)

print("2) Kopie fest auf der Platte, bevor sie ihren Namen bekommt")
spur = []


def spur_fsync(nr):
    spur.append("fsync")
    return echt_fsync(nr)


def spur_replace(von, nach):
    spur.append(os.path.basename(nach))
    return echt_replace(von, nach)


e = foto("e.jpg")
start()
os.fsync, os.replace = spur_fsync, spur_replace
try:
    fehler = sichere(e)
finally:
    os.fsync, os.replace = echt_fsync, echt_replace
i = spur.index("e.jpg") if "e.jpg" in spur else 0
check("Sichern: fsync direkt vor dem Umbenennen", fehler is None and i > 0 and spur[i - 1] == "fsync", (fehler, spur))
schreib(e, b"NACHHER")
os.utime(kopie(e), (1_600_000_000, 1_600_000_000))
spur.clear()
os.fsync, os.replace = spur_fsync, spur_replace
try:
    r = zurueck()
finally:
    os.fsync, os.replace = echt_fsync, echt_replace
i = spur.index("e.jpg") if "e.jpg" in spur else 0
check("Zurücknehmen: ebenso", r == (1, 0, 1) and lies(e) == b"VORHER" and i > 0 and spur[i - 1] == "fsync", (r, spur))
check("... das Dateidatum bleibt das der Sicherung", int(os.path.getmtime(e)) == 1_600_000_000, os.path.getmtime(e))


def kein_fsync(nr):
    raise OSError(errno.EIO, "Eingabe-/Ausgabefehler")


g, h = foto("g.jpg"), foto("h.jpg")
start(); sichere(h)                                        # Lauf ist angelegt, danach scheitert nur noch die Kopie
os.fsync = kein_fsync
try:
    fehler = sichere(g)
finally:
    os.fsync = echt_fsync
check("Sichern ist Pflicht: Fehler -> Ausnahme, das Foto wird nicht geschrieben", isinstance(fehler, OSError)
      and not SI.LAUF.get("platz_fehlt"), fehler)
check("... keine Kopie, keine Zwischendatei, kein Eintrag", os.listdir(os.path.dirname(kopie(g))) == ["h.jpg"]
      and SI.LAUF["anzahl"] == 1 and len(fb.lies_lauf(SI.LAUF["ordner"])[1]) == 1, os.listdir(os.path.dirname(kopie(g))))
os.fsync = voll
try:
    fehler = sichere(g)
finally:
    os.fsync = echt_fsync
check("Laufwerk voll erst beim fsync -> SicherungPlatzFehlt (der Lauf hört auf)", isinstance(fehler, SI.SicherungPlatzFehlt), fehler)
check("danach geht es wieder", sichere(g) is None and SI.LAUF["anzahl"] == 2)
schreib(g, b"NACHHER")
os.fsync = kein_fsync
try:
    fb._kopiere_zurueck(kopie(g), g); fehler = None
except OSError as ex:
    fehler = ex
finally:
    os.fsync = echt_fsync
check("Zurückspielen nach bestem Bemühen: Laufwerk ohne fsync -> Foto kommt trotzdem zurück", fehler is None
      and lies(g) == b"VORHER" and not os.path.exists(g + fb.TMP_ENDUNG), fehler)
SI.beende_lauf_sicherung()

s = foto("schutz.jpg")
os.chmod(s, stat.S_IREAD)
start()
fehler = sichere(s)
check("schreibgeschütztes Foto lässt sich sichern", fehler is None and lies(kopie(s)) == b"VORHER", fehler)
os.chmod(s, stat.S_IREAD | stat.S_IWRITE)
SI.beende_lauf_sicherung()

import builtins
echt_open, versuche = builtins.open, []


def kurz_gesperrt(n):
    def oeffne(p, modus="r", *x, **k):
        if modus == "rb+":
            versuche.append(1)
            if len(versuche) <= n:
                raise PermissionError(errno.EACCES, "gesperrt")
        return echt_open(p, modus, *x, **k)
    return oeffne


v = foto("v.jpg")
for n, soll in ((2, True), (99, False)):
    versuche.clear()
    builtins.open = kurz_gesperrt(n)
    try:
        Z.auf_platte(v, versuche=3, pause=0); geht = True
    except PermissionError:
        geht = False
    finally:
        builtins.open = echt_open
    check(f"auf_platte: {'kurz' if soll else 'dauerhaft'} gesperrt (Virenscanner) -> {'geht' if soll else 'Fehler'}",
          geht is soll and len(versuche) == 3, versuche)

print("3) Je Lauf nur die erste Sicherung")
k = foto("k.jpg")
start()
sichere(k, {"subject": ["alt"]})
schreib(k, b"GEAENDERT")
fehler = sichere(k, {"subject": ["neu"]})
eintraege = fb.lies_lauf(SI.LAUF["ordner"])[1]
check("zweiter Aufruf: Sicherung und Protokoll-Stand von vor dem Lauf bleiben", fehler is None and lies(kopie(k)) == b"VORHER"
      and len(eintraege) == 1 and eintraege[0]["ki_vorher"] == {"subject": ["alt"]}, eintraege)
check("... das Foto zählt einmal", SI.LAUF["anzahl"] == 1, SI.LAUF["anzahl"])
SI.verwirf_lauf_sicherung(k)
check("... Verwerfen danach lässt sie stehen (das Foto ist schon geändert)", os.path.isfile(kopie(k)) and SI.LAUF["anzahl"] == 1)
r = zurueck()
check("... Zurücknehmen bringt den Stand vor dem Lauf", r == (1, 0, 1) and lies(k) == b"VORHER", (r, lies(k)))

m, n = foto("m.jpg"), foto("n.jpg")
start(); sichere(n); sichere(m)
SI.verwirf_lauf_sicherung(m); SI.verwirf_lauf_sicherung(m)
check("zweimal verworfen zählt einmal", SI.LAUF["anzahl"] == 1, SI.LAUF["anzahl"])
SI.verwirf_lauf_sicherung(os.path.join(bilder, "nie_gesichert.jpg"))
check("nie gesichert: Verwerfen tut nichts", SI.LAUF["anzahl"] == 1, SI.LAUF["anzahl"])
check("nach dem Verwerfen neu gesichert", sichere(m) is None and os.path.isfile(kopie(m)) and SI.LAUF["anzahl"] == 2)
schreib(m, b"GEAENDERT")
echt_remove(kopie(n)); schreib(n, b"ZWISCHENSTAND")
check("Sicherung von außen gelöscht: nie ohne Sicherung weiterschreiben", sichere(n) is None and lies(kopie(n)) == b"ZWISCHENSTAND"
      and SI.LAUF["anzahl"] == 2, SI.LAUF["anzahl"])
with open(os.path.join(SI.LAUF["ordner"], "lauf.jsonl"), encoding="utf-8") as f:
    zeilen = [json.loads(z) for z in f if z.strip()]
check("Format der Läufe unverändert", all(set(z) in ({"original", "sicherung", "protokoll", "schluessel", "ki_vorher"},
                                                    {"original", "verworfen"}) for z in zeilen), zeilen)
lauf_ordner = SI.LAUF["ordner"]
r = zurueck()
check("... Zurücknehmen: beide zurück", r == (2, 0, 1) and lies(m) == b"VORHER", (r, lies(m)))
with open(os.path.join(lauf_ordner, "lauf.json"), encoding="utf-8") as f:
    kopf = json.load(f)
check("die Merkliste steht nicht im Kopf des Laufs", "fotos" not in kopf, kopf)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
