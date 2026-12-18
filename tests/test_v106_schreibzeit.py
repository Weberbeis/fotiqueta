# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 447 (Nutzer 17.12.2026: „selbes Foto mit den selben Tags, es ist eindeutig ein Duplikat“): zwei gleiche Dateien, in die
# nacheinander dasselbe Album geschrieben wurde, unterscheiden sich nur im Zeitstempel - sie bleiben Duplikate.
import os, sys, tempfile, shutil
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
import ft_pruefung as P
import ft_nacharbeiten as N
import dateinamen_bereinigen as db
tmp = tempfile.mkdtemp()
b = os.path.join(tmp, "Bilder"); os.makedirs(b)
db.PROTOKOLL_WURZEL = os.path.join(tmp, "Protokolle")


def jpeg(name, zeit, tag="Baum", bild=b"A" * 5000, form="element"):
    xmp = (f"<xmp:MetadataDate>{zeit}</xmp:MetadataDate>" if form == "element" else f'<x xmp:MetadataDate="{zeit}"/>') + f"<t>{tag}</t>"
    block = xmp.encode()
    p = os.path.join(b, name)
    with open(p, "wb") as f:
        f.write(b"\xff\xd8\xff\xe1" + (len(block) + 2).to_bytes(2, "big") + block + b"\xff\xda" + bild + b"\xff\xd9")
    return p


a = jpeg("IMG_1.jpg", "2026-12-17T17:46:45+01:00")
c = jpeg("IMG_1_1.jpg", "2026-12-17T17:46:46+01:00")
check("nur die Schreibzeit verschieden: dieselbe Datei", db.gleich(a, c))
check("„Ordner prüfen“: doppelt, nicht „andere Tags“", P.doppelte_finden([a, c]) == ([(c, a)], []), P.doppelte_finden([a, c]))
erg = N.suche_duplikate(b)
eintraege = N.lade_eintraege(b)
check("„Duplikate suchen“ findet es", erg and erg["dateien"] == 1 and [e["datei"] for e in eintraege] == ["IMG_1_1.jpg"], (erg, eintraege))
weg = []
check("und es kann in den Papierkorb", N.papierkorb_eintraege(eintraege, papierkorb_funktion=lambda p: (weg.append(p), os.remove(p)))[1] == []
      and weg == [c] and os.path.isfile(a), weg)
c = jpeg("IMG_1_1.jpg", "2026-12-17T17:46:46+01:00", tag="Haus")
check("anderer Tag gleicher Länge: kein Duplikat, aber gleiches Bild", not db.gleich(a, c) and P.doppelte_finden([a, c]) == ([], [(c, a)]),
      P.doppelte_finden([a, c]))
c = jpeg("IMG_1_1.jpg", "2026-12-17T17:46:46+01:00", bild=b"A" * 4999 + b"B")
check("anderes Bild: nie gleich", not db.gleich(a, c) and P.doppelte_finden([a, c]) == ([], []))
x, y = jpeg("x.jpg", "2026-12-17T17:46:45Z", form="attribut"), jpeg("y.jpg", "2026-12-17T17:46:59Z", form="attribut")
check("Zeitstempel als Attribut geschrieben", db.gleich(x, y))
bild = b"<xmp:MetadataDate>2026-12-17T17:46:4"
x, y = jpeg("x.jpg", "2026-12-17T17:46:45Z", bild=bild + b"5Z"), jpeg("y.jpg", "2026-12-17T17:46:45Z", bild=bild + b"6Z")
check("im Bildteil wird nichts ausgelassen", not db.gleich(x, y))
v, w = os.path.join(b, "v.mp4"), os.path.join(b, "w.mp4")
for p, t in ((v, b"MetadataDate>2026-12-17T17:46:45Z"), (w, b"MetadataDate>2026-12-17T17:46:46Z")):
    with open(p, "wb") as f:
        f.write(t)
check("andere Formate: weiter Byte für Byte", not db.gleich(v, w))
with open(x, "wb") as f:
    f.write(b"\xff\xd8kaputt")
shutil.copyfile(x, y)
check("beschädigte JPEG-Dateien: Byte für Byte", db.gleich(x, y))
print("Schritt 448: die Meldung sagt, was wirklich verschieden ist")
foto = dict(tags=["Baum"], alben=["Reise"], personen=[], beschreibung="Ein Baum.", ort={"ort": "Musterdorf"}, gps=False)
u = lambda **k: P.paar_unterschiede(foto, dict(foto, **k))
check("Tags, Alben, Beschreibung, Ort, GPS einzeln erkannt", (u(tags=["Haus"]), u(alben=[]), u(beschreibung=""), u(ort=None), u(gps=True))
      == (["tags"], ["alben"], ["beschreibung"], ["ort"], ["gps"]))
check("Groß/klein und Reihenfolge sind kein Unterschied", P.paar_unterschiede(dict(foto, tags=["a", "B"]), dict(foto, tags=["b", "A"])) == ["sonstiges"])
check("nichts Bekanntes verschieden: keine Behauptung über Tags", u() == ["sonstiges"] and P.paar_unterschiede(None, foto) == ["sonstiges"])
import ft_tageditor as TE
a, c = jpeg("p.jpg", "2026-12-17T17:46:45Z", tag="Baum", bild=b"P" * 900), jpeg("p_1.jpg", "2026-12-17T17:46:45Z", tag="Haus", bild=b"P" * 900)
TE.editor_lies_dateien = lambda pfade, abbruch=None, fortschritt=None, **k: {
    p: TE.editor_info({"SourceFile": p, "Subject": ["Haus"] if p.endswith("p_1.jpg") else ["Baum"]}) for p in pfade}
pk = next(x for x in P.pruefung_punkte(P.ordner_pruefen(b)) if x["schl"] == "aehnlich")
check("Zeile in „Ordner prüfen“", "nur andere Tags" not in pk["titel"] and "p_1.jpg  =  p.jpg · verschieden: Tags" in pk["text"], pk)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
