# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 515 (Funde F1-F5 der Code-Prüfung des ganzen Programms, Schritt 514):
# F1 „Sicherungen“: eine gelöschte einzelne Sicherung hält den Lauf nicht mehr offen und steht nicht mehr mit „0 Bytes“ da.
# F2 „Ordner bereinigen“: Rückgängig hängt nicht mehr an einer gelöschten Datei fest; liegt an beiden Orten dieselbe
#    Datei (Absturz beim Zurückholen), wird die Kopie am neuen Platz entfernt.
# F3 Das KI-Protokoll wird nach einem Abbruch von „Anwenden“ nachgezogen (Merker neben dem Rückgängig-Protokoll).
# F4 Scheitert beim Rückgängig das Umstellen des KI-Protokolls, zieht der nächste Klick es nach.
# F5 Lauf-Start: gesperrtes KI-Protokoll beim Übernehmen eines Journals -> Meldung statt Fehlertext.
import contextlib, io, json, os, sys, tempfile, time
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
SI, E, PR, FX, FZ = M["ft_sicherung"], M["ft_einstellungen"], M["ft_protokoll"], M["ft_exiftool"], M["ft_zahlen"]
import dateinamen_bereinigen as db
import foto_backups as fb
tmp = tempfile.mkdtemp()
db.ERSETZEN_PAUSE = 0
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")
db.VIDEOS_VERSCHIEBEN = db.NACH_DATUM_UMBENENNEN = False
J, K = os.path.join, os.path.normcase


def schreib(p, inhalt):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(inhalt)
    return p


def lies(p):
    with open(p, "rb") as f:
        return f.read()


def still(funktion, *a, **k):
    aus = io.StringIO()
    with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(aus):
        r = funktion(*a, **k)
    return r, aus.getvalue()


class Strom(BaseException):
    """wie Strom weg: kein except Exception fängt das ab"""


# ---------------------------------------------------------------------------------------------------------------
print("F1) Sicherungen: eine einzelne Sicherung wurde gelöscht")
bilder = J(tmp, "F1", "Bilder")
E.SICHERUNG_ORDNER, E.SICHERUNG_ERSTELLEN, E.BILD_ORDNER, SI.PLATZ_RESERVE = J(tmp, "F1", "Sicherung"), True, bilder, 0
S = E.SICHERUNG_ORDNER


def lauf(namen, inhalt):
    SI.starte_lauf_sicherung("Test", schreibt_immer=True)
    for n in namen:
        SI.sichere_fuer_lauf(J(bilder, n), None, None, None)
        schreib(J(bilder, n), inhalt)
    kennung = SI.LAUF["id"]
    SI.beende_lauf_sicherung()
    return kennung


def sicherungen(kennung, name):
    return [e for e in fb.liste(S, bilder, False) if e["lauf"] == kennung and e["original"].endswith(name)]


def stand(kennung):
    return next(l for l in fb.laeufe(S, bilder) if l["id"] == kennung)


for n in ("a.jpg", "b.jpg"):
    schreib(J(bilder, n), b"0")
A = lauf(["a.jpg", "b.jpg"], b"1")
B = lauf(["a.jpg", "b.jpg"], b"2")
still(fb.loeschen, sicherungen(B, "a.jpg"), S, endgueltig=True)          # Ansicht „Fotos“: Sicherung von a aus Lauf B
check("Ansicht „Fotos“: kein Eintrag ohne Datei mehr", not sicherungen(B, "a.jpg")
      and all(e["zeit"] is not None for e in fb.liste(S, bilder, False)), fb.liste(S, bilder, False))
check("... die übrigen Sicherungen stehen weiter da", len(sicherungen(B, "b.jpg")) == 1 and len(sicherungen(A, "a.jpg")) == 1)
check("Lauf B zählt nur noch 1 Foto, Lauf A weiter 2", stand(B)["anzahl"] == 1 and stand(A)["anzahl"] == 2,
      (stand(B)["anzahl"], stand(A)["anzahl"]))
r, aus = still(fb.laeufe_zuruecknehmen, S, [B], bilder)
check("Lauf B zurück: 1 Foto, kein Fehler, als zurückgenommen vermerkt", r == (1, 0, 1) and stand(B)["zurueckgenommen"], (r, aus))
check("... b auf dem Stand vor B, a bleibt, wie es ist", lies(J(bilder, "b.jpg")) == b"1" and lies(J(bilder, "a.jpg")) == b"2")
check("... gemeldet: Sicherung gelöscht, 1 ohne Sicherung", "Sicherung gelöscht" in aus and "1 ohne Sicherung" in aus, aus)
r, aus = still(fb.laeufe_zuruecknehmen, S, [A], bilder)
check("der ältere Lauf A ist nicht mehr gesperrt: beide Fotos auf dem Ausgangsstand",
      r == (2, 0, 1) and lies(J(bilder, "a.jpg")) == b"0" and lies(J(bilder, "b.jpg")) == b"0", (r, aus))

schreib(J(bilder, "c.jpg"), b"0")
C = lauf(["c.jpg"], b"1")
os.remove(sicherungen(C, "c.jpg")[0]["sicherung"])
echt_weg = FZ.wirklich_weg
FZ.wirklich_weg = lambda *a, **k: False                                   # Sicherungsordner gerade nicht erreichbar
try:
    check("nicht erreichbar ist NICHT gelöscht: Eintrag bleibt stehen", len(sicherungen(C, "c.jpg")) == 1 and stand(C)["anzahl"] == 1)
    r, aus = still(fb.laeufe_zuruecknehmen, S, [C], bilder)
    check("... Zurücknehmen meldet den Fehler, der Lauf bleibt offen", r[1] == 1 and r[2] == 0 and not stand(C)["zurueckgenommen"], (r, aus))
finally:
    FZ.wirklich_weg = echt_weg
r, aus = still(fb.laeufe_zuruecknehmen, S, [C], bilder)
check("wirklich gelöscht: 0 Fotos, kein Fehler, Lauf erledigt", r == (0, 0, 1) and lies(J(bilder, "c.jpg")) == b"1", (r, aus))

schreib(J(bilder, "d.jpg"), b"0")
D = lauf(["d.jpg"], b"1")
os.remove(sicherungen(D, "d.jpg")[0]["sicherung"])
os.remove(J(bilder, "d.jpg"))
r, aus = still(fb.laeufe_zuruecknehmen, S, [D], bilder)
check("Sicherung gelöscht UND Foto weg: kein Fehler (nichts zurückzusetzen)", r == (0, 0, 1), (r, aus))
check("sicherung_geloescht: vorhandene Sicherung = False, unbrauchbarer Eintrag = False",
      not fb.sicherung_geloescht(stand(A)["ordner"], stand(A)["bilder"][0]) and not fb.sicherung_geloescht(S, {}))


# ---------------------------------------------------------------------------------------------------------------
def welt(name, dateien):
    """Bilderordner mit Dateien „x  1.jpg“ (zwei Leerzeichen -> werden umbenannt) und KI-Protokoll dazu."""
    w = J(tmp, name)
    for n in dateien:
        schreib(J(w, n), b"FOTO " + n.encode())
    with open(J(w, db.PROTOKOLL), "w", encoding="utf-8") as f:
        json.dump({K(n): {"subject": [n]} for n in dateien}, f)
    return w


def protokoll(w):
    with open(J(w, db.PROTOKOLL), encoding="utf-8") as f:
        return json.load(f)


def offene(w):
    return sorted(f for f in os.listdir(db.ablage(w)) if f.startswith("Rueckgaengig_") and f.endswith(".csv")
                  and "_zurueckgenommen" not in f and not f.endswith("_laufend.csv"))


def merker(w):
    return sorted(f for f in os.listdir(db.ablage(w)) if f.endswith(db.MERKER_ENDUNG))


def fotos(w):
    return sorted(n for n in os.listdir(w) if n.endswith(".jpg"))


def umbenennen(w):
    still(db.erstelle_plan, w)
    return still(db.los, w)[1]


print("F2) Rückgängig hängt nicht mehr an einer gelöschten Datei fest")
w = welt("F2a", ["a  1.jpg", "b  2.jpg"])
umbenennen(w)                                                              # Schritt 1: a_1, b_2
time.sleep(1.1)                                                           # Protokollname nach Sekunden
schreib(J(w, "c  3.jpg"), b"FOTO c")
umbenennen(w)                                                              # Schritt 2: c_3
check("zwei offene Rückgängig-Protokolle", len(offene(w)) == 2 and fotos(w) == ["a_1.jpg", "b_2.jpg", "c_3.jpg"], (offene(w), fotos(w)))
os.remove(J(w, "c_3.jpg"))                                                # der Nutzer löscht die umbenannte Datei
_, aus = still(db.zurueck, w)
check("Schritt 2: Datei fehlt -> Eintrag fällt aus dem Protokoll, Protokoll erledigt",
      len(offene(w)) == 1 and "Datei fehlt" in aus and "gibt es am neuen Platz nicht mehr" in aus, (offene(w), aus))
check("... kein Hinweis „alten Namen freimachen“", "Freimachen" not in aus, aus)
_, aus = still(db.zurueck, w)
check("Schritt 1 lässt sich danach zurücknehmen (vorher für immer gesperrt)",
      fotos(w) == ["a  1.jpg", "b  2.jpg"] and not offene(w), (fotos(w), offene(w), aus))
check("... KI-Protokoll wieder bei den alten Namen", {K("a  1.jpg"), K("b  2.jpg")} <= set(protokoll(w)), sorted(protokoll(w)))

w = welt("F2b", ["x  1.jpg"])
umbenennen(w)
os.remove(J(w, "x_1.jpg"))
schreib(J(w, "x  1.jpg"), b"FREMD")                                       # fremde Datei unter dem alten Namen
_, aus = still(db.zurueck, w)
check("fremde Datei am alten Platz: nichts zurückzuholen, Protokoll erledigt, Datei unberührt",
      not offene(w) and lies(J(w, "x  1.jpg")) == b"FREMD" and "Datei fehlt" in aus, (offene(w), aus))
check("... KI-Eintrag zeigt NICHT auf die fremde Datei", K("x  1.jpg") not in protokoll(w) and K("x_1.jpg") in protokoll(w),
      sorted(protokoll(w)))

w = welt("F2c", ["y  1.jpg"])
umbenennen(w)
os.remove(J(w, "y_1.jpg"))
FZ.wirklich_weg = lambda *a, **k: False                                   # Laufwerk gerade nicht erreichbar
try:
    _, aus = still(db.zurueck, w)
finally:
    FZ.wirklich_weg = echt_weg
check("nicht erreichbar ist NICHT weg: Eintrag bleibt für einen späteren Versuch",
      len(offene(w)) == 1 and "gibt es am neuen Platz nicht mehr" not in aus, (offene(w), aus))

w = welt("F2d", ["z  1.jpg"])
umbenennen(w)
schreib(J(w, "z  1.jpg"), lies(J(w, "z_1.jpg")))                          # Absturz beim Zurückholen: an beiden Orten
_, aus = still(db.zurueck, w)
check("dieselbe Datei an beiden Orten: Kopie am neuen Platz entfernt = zurückgeholt",
      fotos(w) == ["z  1.jpg"] and not offene(w) and "übersprungen" not in aus, (fotos(w), offene(w), aus))
check("... Inhalt unverändert, KI-Eintrag wieder beim alten Namen",
      lies(J(w, "z  1.jpg")) == b"FOTO z  1.jpg" and K("z  1.jpg") in protokoll(w) and K("z_1.jpg") not in protokoll(w))

w = welt("F2e", ["v  1.jpg"])
umbenennen(w)
schreib(J(w, "v  1.jpg"), b"ANDERE DATEI!")                                # gleiche Länge, anderer Inhalt
_, aus = still(db.zurueck, w)
check("verschiedene Dateien an beiden Orten: wie bisher beide behalten, Protokoll bleibt",
      fotos(w) == ["v  1.jpg", "v_1.jpg"] and len(offene(w)) == 1 and "alter Name inzwischen belegt" in aus, (fotos(w), aus))
p = schreib(J(tmp, "gleich", "eins.jpg"), b"12345")
q = schreib(J(tmp, "gleich", "zwei.jpg"), b"12345")
r3 = schreib(J(tmp, "gleich", "drei.jpg"), b"12346")
check("_byte_gleich: gleicher Inhalt ja, anderer Inhalt nein, dieselbe Datei NIE (sonst würde die einzige gelöscht)",
      db._byte_gleich(p, q) and not db._byte_gleich(p, r3) and not db._byte_gleich(p, p)
      and not db._byte_gleich(p, J(tmp, "gleich", "fehlt.jpg")))


# ---------------------------------------------------------------------------------------------------------------
print("F3) KI-Protokoll nach einem Abbruch von „Anwenden“ nachziehen")
echt_vs = db.verschiebe_sicher


def abbruch_nach(w, anzahl):
    """Plan erstellen, anwenden - nach `anzahl` Dateien endet das Programm (wie Strom weg)."""
    still(db.erstelle_plan, w)
    n = [0]

    def vs(a, b):
        if n[0] == anzahl:
            raise Strom()
        n[0] += 1
        return echt_vs(a, b)
    db.verschiebe_sicher = vs
    try:
        still(db.los, w)
    except Strom:
        pass
    finally:
        db.verschiebe_sicher = echt_vs


NAMEN = ["a  1.jpg", "b  2.jpg", "c  3.jpg"]
w = welt("F3a", NAMEN)
abbruch_nach(w, 2)
umbenannt = [n for n in fotos(w) if "  " not in n]
check("Abbruch nach 2 Dateien: Merker liegt, KI-Protokoll noch bei den alten Namen",
      len(umbenannt) == 2 and len(merker(w)) == 1 and set(protokoll(w)) == {K(n) for n in NAMEN}, (fotos(w), merker(w)))
n, aus = still(db.protokolle_nachholen, w)
check("Nachholen: 2 Einträge umgestellt, Merker weg, gemeldet",
      n == 2 and not merker(w) and "nachgezogen: 2" in aus, (n, merker(w), aus))
check("... jedes Foto hat wieder seinen Eintrag, keiner ohne Foto", set(protokoll(w)) == {K(n) for n in fotos(w)},
      (sorted(protokoll(w)), fotos(w)))
check("... Inhalt der Einträge unverändert", all(protokoll(w)[K(n)]["subject"] == [n.replace("_", "  ")] for n in umbenannt),
      protokoll(w))
check("... KI-Protokoll vorher gesichert", any(f.endswith("_nachgeholt") for f in os.listdir(db.ablage(w))), os.listdir(db.ablage(w)))
check("zweiter Aufruf: nichts mehr zu tun", still(db.protokolle_nachholen, w)[0] == 0)

w = welt("F3b", NAMEN)
abbruch_nach(w, 1)
_, aus = still(db.erstelle_plan, w)                                        # der Nutzer macht einfach weiter
check("„Plan erstellen“ zieht nach", "nachgezogen: 1" in aus and not merker(w), aus)
still(db.los, w)
check("... nach dem zweiten Anwenden: alle umbenannt, Protokoll passt, kein Merker",
      fotos(w) == ["a_1.jpg", "b_2.jpg", "c_3.jpg"] and set(protokoll(w)) == {K(n) for n in fotos(w)} and not merker(w),
      (fotos(w), sorted(protokoll(w)), merker(w)))

w = welt("F3c", NAMEN)
abbruch_nach(w, 2)
d = protokoll(w)
d[K("a_1.jpg")] = {"subject": ["neu getaggt"]}                             # inzwischen neu getaggt
with open(J(w, db.PROTOKOLL), "w", encoding="utf-8") as f:
    json.dump(d, f)
still(db.protokolle_nachholen, w)
check("neuerer Eintrag unter dem neuen Namen bleibt, der alte fällt weg",
      protokoll(w)[K("a_1.jpg")]["subject"] == ["neu getaggt"] and K("a  1.jpg") not in protokoll(w), protokoll(w))

w = welt("F3d", NAMEN)
abbruch_nach(w, 2)
schreib(J(w, db.PROTOKOLL + ".journal"), b"{}\n")                         # KI-Lauf noch nicht abgeschlossen
n, _ = still(db.protokolle_nachholen, w)
check("Journal eines KI-Laufs liegt daneben: Merker wartet, nichts geändert",
      n == 0 and len(merker(w)) == 1 and set(protokoll(w)) == {K(x) for x in NAMEN}, (n, merker(w)))
os.remove(J(w, db.PROTOKOLL + ".journal"))
os.rename(J(w, "a_1.jpg"), J(w, "a  1.jpg"))                              # von Hand zurückbenannt
n, _ = still(db.protokolle_nachholen, w)
check("von Hand zurückbenannt: dieser Eintrag bleibt, nur der noch umbenannte wird umgestellt",
      n == 1 and K("a  1.jpg") in protokoll(w) and K("b_2.jpg") in protokoll(w) and not merker(w), (n, sorted(protokoll(w))))

w = welt("F3e", NAMEN)
abbruch_nach(w, 2)
still(db.zurueck, w)                                                       # statt weiterzumachen: Rückgängig
check("Rückgängig nach dem Abbruch: alte Namen, Protokoll passt, Merker weg",
      fotos(w) == sorted(NAMEN) and set(protokoll(w)) == {K(x) for x in NAMEN} and not merker(w) and not offene(w),
      (fotos(w), merker(w), offene(w)))

w = welt("F3f", NAMEN)
umbenennen(w)
check("gewöhnlicher Lauf: kein Merker bleibt liegen", not merker(w) and set(protokoll(w)) == {K(n) for n in fotos(w)}, merker(w))

w = welt("F3g", NAMEN)
still(db.erstelle_plan, w)
echt_um = db.stelle_protokolle_um
db.stelle_protokolle_um = lambda *a, **k: (_ for _ in ()).throw(PermissionError(13, "gesperrt"))
try:
    _, aus = still(db.los, w)
finally:
    db.stelle_protokolle_um = echt_um
check("KI-Protokoll beim Anwenden gesperrt: Meldung nennt das Nachholen, Merker bleibt",
      "KI-Protokoll unverändert" in aus and "nachgezogen" in aus and len(merker(w)) == 1, (aus, merker(w)))
_, aus = still(db.erstelle_plan, w)
check("... der nächste Plan zieht nach", not merker(w) and set(protokoll(w)) == {K(n) for n in fotos(w)}, (aus, sorted(protokoll(w))))

print("F3) ... und vor dem KI-Lauf")


class Halt(Exception):
    """der Lauf ist an der Stelle nach dem Protokoll angekommen"""


def kern_lauf(w, halt=True):
    """_lauf() bis hinter das Laden des KI-Protokolls -> (Ausgabe, Protokoll im Speicher oder None, Fehler)."""
    gesehen = {}

    def weitere(protokoll_, pfad):
        gesehen["protokoll"] = dict(protokoll_)
        raise Halt()
    alt = (FX.lese_alle_metadaten, PR.lade_weitere_protokolle, E.BILD_ORDNER, E.KI_TAGS_ERSETZEN)
    FX.lese_alle_metadaten = lambda ordner: [{"SourceFile": J(w, n)} for n in fotos(w)]
    PR.lade_weitere_protokolle, E.BILD_ORDNER, E.KI_TAGS_ERSETZEN = weitere, w, True
    aus, fehler = io.StringIO(), None
    try:
        with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(aus):
            Fotiqueta_kern._lauf()
    except Halt:
        pass
    except Exception as e:                                                # das darf nicht mehr vorkommen
        fehler = e
    finally:
        FX.lese_alle_metadaten, PR.lade_weitere_protokolle, E.BILD_ORDNER, E.KI_TAGS_ERSETZEN = alt
    return aus.getvalue(), gesehen.get("protokoll"), fehler


E.NUR_ANALYSIEREN = E.NUR_VERGLEICHEN = False
w = welt("F3h", NAMEN)
abbruch_nach(w, 2)
E.NUR_VERGLEICHEN = True
aus, im_speicher, fehler = kern_lauf(w)
E.NUR_VERGLEICHEN = False
check("Vergleichslauf schreibt nichts: Merker bleibt, Protokoll unverändert",
      fehler is None and len(merker(w)) == 1 and set(protokoll(w)) == {K(x) for x in NAMEN}, (fehler, merker(w)))
aus, im_speicher, fehler = kern_lauf(w)
check("KI-Lauf zieht vor dem Start nach und arbeitet mit dem neuen Stand",
      fehler is None and not merker(w) and im_speicher is not None and set(im_speicher) == {K(n) for n in fotos(w)}
      and "nachgezogen: 2" in aus, (fehler, merker(w), im_speicher and sorted(im_speicher), aus))


# ---------------------------------------------------------------------------------------------------------------
print("F4) Rückgängig: KI-Protokoll gesperrt -> der nächste Klick zieht nach")
w = welt("F4", NAMEN)
umbenennen(w)
db.stelle_protokolle_um = lambda *a, **k: (_ for _ in ()).throw(PermissionError(13, "gesperrt"))
try:
    _, aus = still(db.zurueck, w)
finally:
    db.stelle_protokolle_um = echt_um
laufend = [f for f in os.listdir(db.ablage(w)) if f.endswith("_laufend.csv")]
check("Dateien zurück, Fehler gemeldet, Hinweis „noch einmal rückgängig“",
      fotos(w) == sorted(NAMEN) and "KI-Protokoll nicht angepasst" in aus and "noch einmal rückgängig" in aus, (fotos(w), aus))
check("... Rückgängig-Protokoll bleibt, Begleitdatei nennt alle 3 Dateien, KI-Protokoll noch bei den neuen Namen",
      len(offene(w)) == 1 and len(laufend) == 1 and len(db.lies(J(db.ablage(w), laufend[0]))) == 3
      and set(protokoll(w)) == {K(n.replace("  ", "_")) for n in NAMEN}, (offene(w), laufend, sorted(protokoll(w))))
_, aus = still(db.zurueck, w)
check("zweiter Klick: KI-Protokoll nachgezogen, Protokoll und Begleitdatei erledigt",
      set(protokoll(w)) == {K(x) for x in NAMEN} and not offene(w)
      and not [f for f in os.listdir(db.ablage(w)) if f.endswith("_laufend.csv")] and "übersprungen" not in aus,
      (sorted(protokoll(w)), offene(w), aus))
check("... Dateien unverändert an ihrem alten Platz", fotos(w) == sorted(NAMEN) and "3 von 3" in aus, (fotos(w), aus))


# ---------------------------------------------------------------------------------------------------------------
print("F5) Lauf-Start: KI-Protokoll gesperrt, während ein altes Journal übernommen wird")
w = welt("F5", ["a.jpg"])
schreib(PR.journal_pfad(J(w, db.PROTOKOLL)), b"")
echt_komp = PR.kompaktiere_ki_protokoll
PR.kompaktiere_ki_protokoll = lambda *a, **k: (_ for _ in ()).throw(PermissionError(13, "Zugriff verweigert"))
try:
    aus, im_speicher, fehler = kern_lauf(w)
finally:
    PR.kompaktiere_ki_protokoll = echt_komp
check("Meldung statt Fehlertext, der Lauf beginnt nicht",
      fehler is None and im_speicher is None and "lässt sich gerade nicht schreiben" in aus and "Traceback" not in aus,
      (fehler, aus))
check("... Foto und Journal unberührt", lies(J(w, "a.jpg")) == b"FOTO a.jpg" and os.path.exists(PR.journal_pfad(J(w, db.PROTOKOLL))))
aus, im_speicher, fehler = kern_lauf(w)
check("ohne Sperre: Journal übernommen, der Lauf geht weiter", fehler is None and im_speicher is not None
      and not os.path.exists(PR.journal_pfad(J(w, db.PROTOKOLL))), (fehler, aus))

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
