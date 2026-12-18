# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 454 (Code-Durchsicht 17.12.2026, Schritte 442-453): „gesperrt“ ist nicht „leer“; Schlagwörter, die nur in IPTC stehen, lassen
# sich löschen; zwei Programme im selben Sicherungsordner.
import os, sys, json, tempfile, builtins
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
TE, SI, E, V, OA = (M[n] for n in ("ft_tageditor", "ft_sicherung", "ft_einstellungen", "ft_verknuepfung", "ft_ordnerangaben"))
import foto_backups as fb
import ft_nacharbeiten as N
tmp = tempfile.mkdtemp()
N.db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")                 # nie im Projektordner
bilder, sich = os.path.join(tmp, "Bilder"), os.path.join(tmp, "Sicherung")
os.makedirs(bilder)
echt = builtins.open


def datei(p, inhalt):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with echt(p, "w", encoding="utf-8") as f:
        f.write(inhalt)


def lies(p):
    with echt(p, encoding="utf-8") as f:
        return f.read()


class Gesperrt:
    """Diese Datei lässt sich nicht lesen (wie ein Virenscanner sie kurz festhält)."""

    def __init__(self, pfad):
        self.pfad = os.path.normcase(os.path.abspath(pfad))

    def __enter__(self):
        def zu(p, modus="r", *a, **k):
            if isinstance(p, str) and "w" not in modus and os.path.normcase(os.path.abspath(p)) == self.pfad:
                raise PermissionError(13, "gesperrt", p)
            return echt(p, modus, *a, **k)
        builtins.open = zu

    def __exit__(self, *_):
        builtins.open = echt


def versuche(f):
    try:
        return f()
    except OSError as ex:
        return ex


print("1) Tag-Editor: Schlagwörter, die nur in IPTC stehen")
foto = os.path.join(tmp, "a.jpg")


def plan(meta, **a):
    ae = TE.editor_aenderung_neu(); ae.update(a)
    return TE.editor_plan(dict({"SourceFile": foto}, **meta), ae)["listen"]


p = plan({"Keywords": ["Nur"]}, weg={"nur"})
check("das einzige Schlagwort lässt sich löschen", p == {"IPTC:Keywords": []}, p)
p = plan({"Keywords": ["Baum", "Nur"], "Subject": ["Baum"]}, weg={"nur"})
check("eines neben einem XMP-Schlagwort auch", p == {"IPTC:Keywords": ["Baum"]}, p)
p = plan({"Keywords": ["Alt"], "TagsList": ["Album/Alt"]}, alben_weg={"alt"})
check("Album heraus: auch sein Name in IPTC", p.get("IPTC:Keywords") == [] and p.get("XMP:TagsList") == [], p)
p = plan({"Keywords": ["Baum", "Alt"], "Subject": ["Baum"], "TagsList": ["Album/Alt"]}, alben_weg={"alt"})
check("... neben einem XMP-Schlagwort auch", p.get("IPTC:Keywords") == ["Baum"], p)
check("nichts zu ändern: nichts geschrieben", plan({"Keywords": ["Baum"], "Subject": ["Baum"]}, weg={"haus"}) == {}
      and plan({"Keywords": ["Baum"], "Subject": ["Baum"]}, neu=["Baum"]) == {})

print("2) Läufe zurücknehmen: ein neuerer Lauf ist gerade gesperrt")


def lauf(kennung, f, vorher, nachher):
    o = os.path.join(sich, SI.LAEUFE_ORDNER, kennung)
    z = SI.sicherungs_ziel(f, o)
    datei(z, vorher); datei(f, nachher)
    datei(os.path.join(o, "lauf.json"), json.dumps({"id": kennung, "ende": "x", "zurueckgenommen": None}))
    datei(os.path.join(o, "lauf.jsonl"), json.dumps({"original": f, "sicherung": os.path.relpath(z, o), "ohne_protokoll": True}) + "\n")
    return o


b = os.path.join(bilder, "b.jpg")
A, B = "2026-12-01_10-00-00", "2026-12-02_10-00-00"
lauf(A, b, "0", "1"); o_b = lauf(B, b, "1", "2")
with Gesperrt(os.path.join(o_b, "lauf.jsonl")):
    r = fb.laeufe_zuruecknehmen(sich, [A, B], bilder)
check("keiner wird zurückgenommen, beide als Fehler gemeldet", r == (0, 2, 0) and lies(b) == "2", (r, lies(b)))
r = fb.laeufe_zuruecknehmen(sich, [A, B], bilder)
check("danach richtig bis zum ältesten Stand", r[2] == 2 and lies(b) == "0", (r, lies(b)))

print("3) Zwei Programme, dieselbe Sekunde")
alt = (E.SICHERUNG_ORDNER, E.SICHERUNG_ERSTELLEN, SI.PLATZ_RESERVE)
E.SICHERUNG_ORDNER, E.SICHERUNG_ERSTELLEN, SI.PLATZ_RESERVE = sich, True, 0
try:
    SI.starte_lauf_sicherung("Test", schreibt_immer=True)
    fremd = SI.LAUF["ordner"]
    datei(os.path.join(fremd, "lauf.json"), '{"art": "Nextcloud-Alben"}')
    for n in ("c.jpg", "d.jpg"):
        datei(os.path.join(bilder, n), n)
        SI.sichere_fuer_lauf(os.path.join(bilder, n), None, None, None)
    eigen = SI.LAUF["ordner"]
    SI.beende_lauf_sicherung()
finally:
    E.SICHERUNG_ORDNER, E.SICHERUNG_ERSTELLEN, SI.PLATZ_RESERVE = alt
check("fremder Lauf unberührt", lies(os.path.join(fremd, "lauf.json")) == '{"art": "Nextcloud-Alben"}' and os.listdir(fremd) == ["lauf.json"],
      os.listdir(fremd))
kopf, liste = fb.lies_lauf(eigen)
check("eigener Lauf im eigenen Ordner, Kennung passt", eigen == fremd + "_2" and kopf["id"] == kopf["ordnung"] == os.path.basename(eigen)
      and len(liste) == 2, (eigen, kopf))

print("4) Gesperrte Dateien werden nicht überschrieben")
pfad = TE._editor_einstellungs_pfad()
vorher = lies(pfad) if os.path.isfile(pfad) else None
datei(pfad, '{"a": 1, "b": 2}')
with Gesperrt(pfad):
    TE.editor_einstellung_setzen("a", 5)
check("Einstellungen des Tag-Editors", json.loads(lies(pfad)) == {"a": 1, "b": 2}, lies(pfad))
TE.editor_einstellung_setzen("a", 5)
check("... danach geht es", json.loads(lies(pfad)) == {"a": 5, "b": 2}, lies(pfad))
os.remove(pfad)
if vorher is not None:
    datei(pfad, vorher)
m = os.path.join(tmp, "merker.json"); datei(m, '{"gefragt": true}')
with Gesperrt(m):
    V.schreibe_merker(m, startmenue_gefragt=True)
check("gemerkte Antworten zu den Verknüpfungen", json.loads(lies(m)) == {"gefragt": True}, lies(m))
OA.ordner_angaben_speichern(bilder, ["Baum"], alben=["Neu"])
o = os.path.join(bilder, OA.ORDNER_ANGABEN_DATEI); inhalt = lies(o)
with Gesperrt(o):
    r = versuche(lambda: OA.ordner_angaben_speichern(bilder, ["Haus"]))
check("Ordner-Angaben: Fehler statt Überschreiben", isinstance(r, OSError) and lies(o) == inhalt, r)
g = N.geprueft_pfad(bilder); datei(g, '["x"]')
with Gesperrt(g):
    r = versuche(lambda: N.lade_geprueft_sicher(bilder))
check("Nacharbeiten: Häkchen „Geprüft“ nicht als leer gelesen", isinstance(r, OSError) and N.lade_geprueft_sicher(bilder) == {"x"}, r)
os.remove(g)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
