# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 428 (Nutzer 17.12.2026): nach „Rückgängig“ erscheint das gelbe „!“ wieder, wenn die Ordner-Angaben dadurch nicht
# mehr in den Fotos stehen - und nur dann. Ohne Fenster, ohne ExifTool (Metadaten vorgegeben).
import os, sys, json, tempfile
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
import Fotiqueta_kern as ft
OA, TE = sys.modules["ft_ordnerangaben"], sys.modules["ft_tageditor"]
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


b = os.path.join(tempfile.mkdtemp(), "Bilder")
u, v = os.path.join(b, "Reise"), os.path.join(b, "Garten")
os.makedirs(u); os.makedirs(v)
metas, gelesen = {}, []


def foto(ordner, name, **meta):
    p = os.path.join(ordner, name)
    with open(p, "wb") as d:
        d.write(b"x")
    metas[os.path.normpath(p)] = dict({"SourceFile": p}, **meta)
    return p


def lies(pfade, *a, **k):
    gelesen.extend(pfade)
    return {p: TE.editor_info(metas[p]) for p in pfade}


TE.editor_lies_dateien = lies


def offen(o):
    return OA.ordner_angaben_lesen(o).get("offen", [])


def alles_erledigt():
    for o in (b, u, v):
        OA.ordner_angaben_offen_erledigt(o)


leer = foto(u, "a.jpg")
voll = foto(u, "b.jpg", Subject=["Urlaub", "Sommer"], TagsList=["Album/Sommer", "Urlaub"])
anderswo = foto(v, "c.jpg")
check("ohne Ordner-Angaben: nichts offen, keine Datei, kein Foto gelesen",
      ft.ordner_angaben_offen_nach_ruecknahme([leer, anderswo]) == 0 and not gelesen
      and not os.path.exists(os.path.join(u, OA.ORDNER_ANGABEN_DATEI)), gelesen)
OA.ordner_angaben_speichern(b, [], alben=["Sommer"])
OA.ordner_angaben_speichern(u, ["Urlaub"])
alles_erledigt()
check("stehen die Angaben noch im Foto, bleibt alles erledigt",
      ft.ordner_angaben_offen_nach_ruecknahme([voll]) == 0 and not offen(b) and not offen(u), (offen(b), offen(u)))
n = ft.ordner_angaben_offen_nach_ruecknahme([leer, voll])
check("fehlen sie, ist es dort offen, woher sie stammen (Album: Oberordner, Tag: Unterordner)",
      n == 2 and offen(b) == ["alben"] and offen(u) == ["tags"], (n, offen(b), offen(u)))
check("gelbes „!“ für beide Ordner", OA.ordner_angaben_offen(b) and OA.ordner_angaben_offen(u))
a = OA.ordner_angaben_lesen(u)
check("die Angaben selbst bleiben unverändert", a["tags"] == ["Urlaub"] and OA.ordner_angaben_lesen(b)["alben"] == ["Sommer"], a)
alles_erledigt()
OA.ordner_angaben_speichern(v, [], "Musterdorf", "", "Österreich")
alles_erledigt()
mit_gps = foto(v, "d.jpg", GPSLatitude=48.2, GPSLongitude=14.3, Subject=["Sommer"], TagsList=["Album/Sommer"])
check("Ort: bei Fotos mit GPS nicht offen", ft.ordner_angaben_offen_nach_ruecknahme([mit_gps]) == 0, offen(v))
check("Ort: ohne GPS offen", ft.ordner_angaben_offen_nach_ruecknahme([anderswo]) == 2 and offen(v) == ["ort"], offen(v))
alles_erledigt()
gelesen.clear()
viele = [foto(v, f"v{i:04}.jpg") for i in range(1000)]
ft.ordner_angaben_offen_nach_ruecknahme(viele)
check("große Läufe: nach dem ersten Paket steht es fest, der Rest wird nicht gelesen", len(gelesen) == 200, len(gelesen))
with open(os.path.join(u, OA.ORDNER_ANGABEN_DATEI), "w", encoding="utf-8") as d:
    d.write("{kaputt")
ft.ordner_angaben_offen_nach_ruecknahme([leer])
check("eine beschädigte Datei wird nicht überschrieben", open(os.path.join(u, OA.ORDNER_ANGABEN_DATEI), encoding="utf-8").read() == "{kaputt")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
