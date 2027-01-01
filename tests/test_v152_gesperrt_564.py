# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 564 (externe Prüfung 31.12.2026): kurz gesperrte Dateien - wiederholen statt aufgeben, nie etwas Echtes löschen.
import os, sys, json, glob, shutil, tempfile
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


import Fotiqueta_kern as ft
M = sys.modules
E, Z, TE, B, BF, S = (M[n] for n in ("ft_einstellungen", "ft_zahlen", "ft_tageditor", "ft_bibliotheken", "ft_beispielfotos", "ft_sicherung"))
J, temp, _replace = os.path.join, tempfile.mkdtemp(), os.replace
Z.ERSETZEN_PAUSE = 0.01


def schreib(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def lies(p):
    with open(p, encoding="utf-8-sig") as f:
        return f.read()


class Sperre:
    """os.replace scheitert die ersten n Male wie bei einer gesperrten Datei."""
    def __init__(self, n):
        self.n = n

    def __enter__(self):
        os.replace = self.ersetze
        return self

    def ersetze(self, a, b):
        self.n -= 1
        if self.n >= 0:
            raise PermissionError(13, "gesperrt")
        return _replace(a, b)

    def __exit__(self, *_):
        os.replace = _replace


print("== ersetze_sicher")
a, b = J(temp, "a.txt"), J(temp, "b.txt")
schreib(a, "neu")
for behalten in (True, False):
    with Sperre(99):
        try:
            Z.ersetze_sicher(a, b, behalten=behalten)
            fehler = False
        except PermissionError:
            fehler = True
    check(f"behalten={behalten}: Fehler gemeldet, Quelle {'bleibt' if behalten else 'aufgeräumt'}", fehler and os.path.exists(a) == behalten)

print("== Vergleichsübersicht")
zeile = {"Dateiname": "a.jpg", "Ordner": ".", "Status": "Vergleich", "KI_Antwort_Tags": "Hund", "Neu_Beschreibung": "x"}
for n, erwartet in ((2, 1), (6, 2)):
    o = J(temp, f"v{n}"); os.makedirs(o)
    alt = E.BILD_ORDNER
    E.BILD_ORDNER = o
    try:
        ft.aktualisiere_vergleich([zeile], o, "Testmodell")
        with Sperre(n):
            ft.aktualisiere_vergleich([zeile], o, "Testmodell")
    finally:
        E.BILD_ORDNER = alt
    d = os.listdir(o)
    check(f"{n}-mal gesperrt: {erwartet} Datei(en), keine .tmp", len(d) == erwartet and not [x for x in d if x.endswith(".tmp")], d)

print("== Tag-Editor-Einstellung")
_pfad = TE._editor_einstellungs_pfad
TE._editor_einstellungs_pfad = lambda: J(temp, "te", "einst.json")
TE.editor_einstellung_setzen("a", 1)
with Sperre(2):
    TE.editor_einstellung_setzen("b", 2)
check("kurz gesperrt: beide Werte gespeichert", json.loads(lies(J(temp, "te", "einst.json"))) == {"a": 1, "b": 2} and len(os.listdir(J(temp, "te"))) == 1)
TE._editor_einstellungs_pfad = _pfad

print("== Bibliotheken")
o = J(temp, "bib")
schreib(J(o, "Eigene.txt"), "eins\n")
with Sperre(2):
    B._umziehen(o)
check("Umzug: kurz gesperrt - trotzdem umgezogen", lies(J(o, "de", "Eigene.txt")) == "eins\n" and not os.path.exists(J(o, "Eigene.txt")))
o = J(temp, "bib2")
schreib(J(o, "Eigene.txt"), "eins\n")
_z = B.ft_zahlen.ersetze_sicher
B.ft_zahlen.ersetze_sicher = lambda t, z, **k: _replace(t, z) if t.endswith(".tmp") else _z(t, z, **k)
try:
    with Sperre(99):
        B._umziehen(o)
except OSError:
    pass
finally:
    B.ft_zahlen.ersetze_sicher = _z
check("Umzug: dauerhaft gesperrt - die Bibliothek bleibt, wo sie ist", lies(J(o, "Eigene.txt")) == "eins\n")

print("== Beispielfotos neu laden")


def entpacken(zip_pfad, basis):
    schreib(J(basis, BF.ORDNER_NAME, "neu.jpg"), "neu")
    return J(basis, BF.ORDNER_NAME), 1


merk = BF.herunterladen, BF.entpacken, BF.loeschen
BF.herunterladen, BF.entpacken, BF.loeschen = (lambda *a, **k: None), entpacken, (lambda o, **k: shutil.rmtree(o))
for n in (0, 2, 99):
    o = J(temp, f"bf{n}")
    schreib(J(BF.ziel_ordner(o), "alt.jpg"), "alt")
    with Sperre(n):
        BF.holen(basis=o, ersetzen=True)
    check(f"{n}-mal gesperrt: die neuen Fotos sind da, nichts Verstecktes übrig",
          os.listdir(BF.ziel_ordner(o)) == ["neu.jpg"] and len(os.listdir(o)) == 1, os.listdir(o))
BF.herunterladen, BF.entpacken, BF.loeschen = merk

print("== Sicherung außerhalb eines Laufs")
foto = J(temp, "Fotos", "a.jpg")
schreib(foto, "Bild"); os.chmod(foto, 0o444)
alt, E.SICHERUNG_ORDNER = E.SICHERUNG_ORDNER, J(temp, "Sich")
geschrieben = []
_ap = Z.auf_platte
Z.auf_platte = lambda p, **k: (geschrieben.append(p), _ap(p, **k))[1]
try:
    S.sichere_original(foto)
    ziel = S.sicherungs_ziel(foto)
    check("auch von einem schreibgeschützten Foto, fest auf der Platte", len(geschrieben) == 1 and lies(ziel) == "Bild"
          and os.path.getmtime(ziel) == os.path.getmtime(foto))
finally:
    E.SICHERUNG_ORDNER, Z.auf_platte = alt, _ap
    os.chmod(foto, 0o644)

shutil.rmtree(temp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
