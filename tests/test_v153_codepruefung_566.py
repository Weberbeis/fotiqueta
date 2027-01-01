# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 566: fünf Funde der Code-Prüfung zu 561–565 (Inhaltsverzeichnis aktualisieren, KI-Protokoll unter zwei Namen).
import os, sys, gc, json, tempfile
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
gc.disable()
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


import Fotiqueta_kern as ft
from PIL import Image
M = sys.modules
TE, V, U, FP, Z = (M[n] for n in ("ft_tageditor", "ft_verzeichnis", "ft_uebersicht", "ft_protokoll", "ft_zahlen"))
import dateinamen_bereinigen as db
import foto_backups as fb
J, NAME, ALT = os.path.join, V.VERZEICHNIS_DATEI, V.VERZEICHNIS_DATEI_ALT
KI_NEU, KI_ALT = Z.KI_DATEI_NEU, Z.KI_DATEI_ALT
Z.ERSETZEN_PAUSE = 0.01


def lies(pfade, abbruch=None, fortschritt=None, **k):
    return {p: TE.editor_info({"SourceFile": p}) for p in pfade}


TE.editor_lies_dateien = lies


def bild(*teile):
    p = J(*teile)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.new("RGB", (60, 40), "red").save(p)
    return p


def schreib(p, d):
    with open(p, "w", encoding="utf-8") as f:
        f.write(d if isinstance(d, str) else json.dumps(d))


def liesj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def stand(o):
    return {d["rel"].replace("\\", "/"): (d["art"], d["fotos"]) for d in V.verzeichnis_stand(o)["dateien"]}


def aktualisieren(o, nur=None):
    d = [x for x in V.verzeichnis_stand(o)["dateien"] if nur is None or x["rel"] in nur]
    return V.verzeichnisse_erstellen(V.auftraege_aktualisieren(d), o)


print("1) Startseite und Dateien darunter aktualisieren")
for art in ("alles", "start"):
    o = tempfile.mkdtemp()
    for r in ("x.jpg", "Fotos/A/a.jpg", "Fotos/B/b.jpg"):
        bild(o, *r.split("/"))
    V.verzeichnisse_erstellen([(J(o, "Fotos"), art, True)], o)
    V.verzeichnisse_erstellen([(o, "start", True)], o)
    aktualisieren(o)
    bild(o, "Fotos", "A", "neu.jpg")
    e = aktualisieren(o)
    check(f"„{art}“ in einem Ordner ohne eigene Fotos wird mit aktualisiert",
          stand(o) == {".": ("start", 4), "Fotos": (art, 3), "Fotos/A": ("ordner", 2), "Fotos/B": ("ordner", 1)} and not e["fehler"], (stand(o), e))
    check("… geschrieben: die zwei Übersichten und Ordner A", e["anzahl"] == 3, e)
    e = aktualisieren(o)
    check("… noch einmal: alles unverändert (nichts schreibt abwechselnd)", e["anzahl"] == 0 and not e["fehler"], e)
    seite = open(J(o, "Fotos", "A", NAME), encoding="utf-8").read()
    check("… der Link in Ordner A führt weiter zur obersten Startseite", f'href="../../{NAME}"' in seite)
os.remove(J(o, "Fotos", "B", "b.jpg"))
e = aktualisieren(o)
check("Ordner inzwischen ohne Fotos: gemeldet statt still übergangen", [os.path.basename(x) for x, _ in e["fehler"]] == ["B"], e["fehler"])
bild(o, "Fotos", "direkt.jpg")
a = V.auftraege_aktualisieren([d for d in V.verzeichnis_stand(o)["dateien"] if d["rel"] in (".", "Fotos")])
check("mit eigenen Fotos: die Startseite schreibt ihn mit, kein zweiter Auftrag", [x[1] for x in a] == ["start"], a)

print("2) Beschädigtes Foto")
o = tempfile.mkdtemp()
bild(o, "gut.jpg")
with open(bild(o, "halb.jpg"), "rb") as f:
    daten = f.read()
with open(J(o, "halb.jpg"), "wb") as f:
    f.write(daten[:len(daten) // 2])
schreib(J(o, "kein_bild.jpg"), "Text")
machen = lambda: (lambda e: (e["anzahl"], e["unveraendert"]))(V.verzeichnisse_erstellen([(o, "ordner", True)], o))
check("kein Vorschaubild, kein neuer Versuch", U.vorschau_mit_grund(J(o, "kein_bild.jpg")) == ("", False) and U.vorschau_mit_grund(J(o, "gut.jpg"))[0])
check("der Ordner wird nicht jedes Mal neu geschrieben", [machen(), machen()] == [(1, 0), (0, 1)])
bild(o, "kein_bild.jpg")
check("Foto ersetzt: neu geschrieben", [machen(), machen()] == [(1, 0), (0, 1)])
_open = Image.open


def gesperrt(p, *a, **k):
    if str(p).endswith("gut.jpg"):
        raise PermissionError(13, "gesperrt")
    return _open(p, *a, **k)


os.remove(J(o, NAME))
Image.open = gesperrt
try:
    erst = machen(), machen()
finally:
    Image.open = _open
check("nur gesperrt: beim nächsten Mal nachgeholt", erst == ((1, 0), (1, 0)) and [machen(), machen()] == [(1, 0), (0, 1)], erst)

print("3) Rückgängig, wenn beide KI-Protokolle da sind")
ein = lambda tag, zeit: {"ki_tags": [tag], "zeit": zeit}
for wert, soll in ((None, {}), (ein("vorher", "2026-01-01"), {"a.jpg": ein("vorher", "2026-01-01")})):
    o = tempfile.mkdtemp()
    for n in (KI_NEU, KI_ALT):
        schreib(J(o, n), {"a.jpg": ein("nachher", "2026-05-01")})
    erg = fb._setze_ki_protokoll([(J(o, KI_NEU), "a.jpg", wert)])
    check(f"{'gelöscht' if wert is None else 'zurückgesetzt'}: zählt einmal, kommt beim nächsten Lauf nicht wieder",
          erg == (1, []) and FP.lade_ki_protokoll(FP.protokoll_umbenennen(o)) == soll, (erg, soll))
o = tempfile.mkdtemp()
schreib(J(o, KI_NEU), {"a.jpg": ein("nachher", "2026-05-01")})
schreib(J(o, KI_ALT), "{kaputt")
erg = fb._setze_ki_protokoll([(J(o, KI_ALT), "a.jpg", None)])
check("die alte unlesbar: hält das Zurücknehmen nicht auf, bleibt liegen", erg == (1, []) and liesj(J(o, KI_NEU)) == {}
      and open(J(o, KI_ALT)).read() == "{kaputt", erg)
o = tempfile.mkdtemp()
schreib(J(o, KI_ALT), "{kaputt")
check("nur die alte, unlesbar: weiter ein Fehler", fb._setze_ki_protokoll([(J(o, KI_ALT), "a.jpg", None)]) == (0, [J(o, KI_ALT)]))

print("4) Zusammenführen")
o = tempfile.mkdtemp()
schreib(J(o, KI_NEU), {"a.jpg": ein("a", "1")})
schreib(J(o, KI_ALT), {"b.jpg": ein("b", "1")})
with open(J(o, KI_ALT) + ".journal", "wb") as f:
    f.write(b'\n' + json.dumps({"k": "c.jpg", "e": ein("c", "2")}).encode() + b'\n\xff\xfe{"k":"d"}\n')
FP.protokoll_umbenennen(o)
reste = sorted(set(os.listdir(o)) - {KI_NEU})
check("beschädigte Zeilen bleiben als „.defekt“", set(liesj(J(o, KI_NEU))) == {"a.jpg", "b.jpg", "c.jpg"}
      and reste == ["_Fotiqueta_KI_Tags_alt.json", "_Fotiqueta_KI_Tags_alt.json.journal.defekt"], reste)
check("… gehören zu „Alle Fotiqueta-Dateien löschen“", all(db.fotiqueta_art(n) == "ki" for n in reste) if hasattr(db, "fotiqueta_art") else
      all(__import__("re").fullmatch(db.FOTIQUETA_DATEIEN["ki"], n) for n in reste))
zeilen, _zeile, _replace = [], FP.ft_ausgabe.zeile, os.replace
FP.ft_ausgabe.zeile = lambda t, **k: zeilen.append(t)


def zu(muster, mal):
    n = [0]

    def ersetze(a, b):
        if str(a).endswith(muster):
            n[0] += 1
            if n[0] <= mal:
                raise PermissionError(13, "gesperrt")
        return _replace(a, b)
    return ersetze


try:
    for muster, mal, soll, gilt, text in ((KI_ALT, 2, [KI_NEU, KI_NEU + ".journal"], KI_NEU, None),
                                          (".journal", 99, sorted([KI_NEU, KI_ALT + ".journal"]), KI_NEU, "noch nicht ganz übernommen"),
                                          (KI_ALT, 99, [KI_ALT, KI_ALT + ".journal"], KI_ALT, "der alte Name gilt weiter")):
        o = tempfile.mkdtemp()
        schreib(J(o, KI_ALT), {"b.jpg": ein("b", "1")})
        schreib(J(o, KI_ALT) + ".journal", json.dumps({"k": "c.jpg", "e": ein("c", "2")}) + "\n")
        zeilen.clear()
        os.replace = zu(muster, mal)
        p = FP.protokoll_umbenennen(o)
        os.replace = _replace
        check(f"{muster} {mal}-mal gesperrt: Dateien und Meldung stimmen", sorted(os.listdir(o)) == soll and p == J(o, gilt)
              and (not zeilen if text is None else len(zeilen) == 1 and text in zeilen[0]), (os.listdir(o), zeilen))
        check("… danach alles da", set(FP.lade_ki_protokoll(FP.protokoll_umbenennen(o))) == {"b.jpg", "c.jpg"})
finally:
    os.replace, FP.ft_ausgabe.zeile = _replace, _zeile

print("5) Rückfrage „HTML-Dateien löschen“")
import gui_dialoge as D
import gui_seite_verzeichnis as SV
texte = []
_frage = D.rueckfrage
D.rueckfrage = lambda root, kopf, teile, *a, **k: texte.append(next(t for art, t in teile if art == "info")) or False


class Seite(SV.SeiteVerzeichnis):
    root = None
    lauf = type("L", (), {"laeuft": staticmethod(lambda: False)})()

    def __init__(self, *namen):
        self.dateien = [{"pfad": J(tempfile.gettempdir(), str(i), n)} for i, n in enumerate(namen)]

    def _vz_markierte(self):
        return self.dateien

    def vz_ordner(self):
        return tempfile.gettempdir()


try:
    for namen in ((NAME, NAME), (ALT,), (NAME, ALT)):
        Seite(*namen).vz_loeschen()
finally:
    D.rueckfrage = _frage
check("nennt genau die Namen, die gelöscht werden", len(texte) == 3 and f"„{NAME}“" in texte[0] and f"„{ALT}“" not in texte[0]
      and f"„{ALT}“" in texte[1] and f"„{NAME}“" not in texte[1] and f"„{NAME}“" in texte[2] and f"„{ALT}“" in texte[2], texte)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
