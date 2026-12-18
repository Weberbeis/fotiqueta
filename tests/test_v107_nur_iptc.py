# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 449 (Nutzer 17.12.2026, Datenverlust): Fotos, deren Schlagwörter nur in IPTC:Keywords stehen (kein XMP Subject), verloren
# sie, wenn man sie nur in ein Album legte (Tag-Editor, „In die Fotos schreiben …“).
import os, sys, json, tempfile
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
TE, T, EX, E = M["ft_tageditor"], M["ft_tags"], M["ft_exiftool"], M["ft_einstellungen"]
foto = os.path.join(tempfile.mkdtemp(), "a.jpg")
from PIL import Image
Image.new("RGB", (200, 150), (90, 120, 90)).save(foto)


def plan(meta, **a):
    ae = TE.editor_aenderung_neu(); ae.update(a)
    return TE.editor_plan(dict({"SourceFile": foto}, **meta), ae)["listen"]


def alle_da(listen, *tags):
    return all(t in listen.get(f, []) for f in ("XMP:Subject", "IPTC:Keywords") for t in tags)


print("1) Tag-Editor und „In die Fotos schreiben …“")
p = plan({"Keywords": ["Nur IPTC", "Garten"]}, alben_neu=["Neu"])
check("Album dazu: IPTC-Schlagwörter bleiben, auch in den neuen XMP-Feldern", alle_da(p, "Nur IPTC", "Garten", "Neu")
      and p["XMP:TagsList"] == ["Nur IPTC", "Garten", "Album/Neu"], p)
p = plan({"Keywords": ["Nur IPTC", "Baum"], "Subject": ["Baum"]}, alben_neu=["Neu"])
check("teils XMP, teils IPTC: beide bleiben, nichts doppelt", p["XMP:Subject"] == ["Baum", "Nur IPTC", "Neu"] == p["IPTC:Keywords"], p)
p = plan({"Keywords": ["Nur IPTC"]}, alben_neu=["Neu"], neu=["Haus"])
check("Album und neuer Tag zusammen", alle_da(p, "Nur IPTC", "Haus", "Neu"), p)
p = plan({"Keywords": ["Nur IPTC", "Weg"]}, alben_neu=["Neu"], weg={"weg"})
check("gelöschter Tag kommt nicht zurück", alle_da(p, "Nur IPTC", "Neu") and "Weg" not in p["XMP:Subject"] + p["IPTC:Keywords"], p)
p = plan({"Keywords": ["Nur IPTC", "Alt"], "TagsList": ["Album/Alt"]}, alben_weg={"alt"})
check("Album heraus: die übrigen bleiben", p["XMP:Subject"] == ["Nur IPTC"] == p["IPTC:Keywords"], p)
lang = "Ein sehr langes Schlagwort, das in IPTC nach vierundsechzig Zeichen abgeschnitten wird"
kurz = EX.kuerze_bytes(lang, E.IPTC_GRENZEN["Keywords"])
p = plan({"Keywords": [kurz], "Subject": [lang]}, alben_neu=["Neu"])
check("gekürzte Fassung gilt nicht als eigenes Schlagwort", p["XMP:Subject"] == [lang, "Neu"], p)
check("nur Ort: Schlagwörter werden nicht angefasst", plan({"Keywords": ["Nur IPTC"]}, ort={"ort": "Musterdorf"}) == {})

print("2) Gesichter und Haustiere")
for modul, neu, name in (("ft_tiere", [({}, "Luna")], "Luna"),
                         ("ft_gesichter", [({"groesse": (200, 150), "box": (20, 20, 60, 60)}, "Rex")], "Rex")):
    geschrieben = []
    m = M[modul]
    alt = (EX.run_exiftool, EX.schreibe_mit_exiftool, E.SICHERUNG_ERSTELLEN)
    EX.run_exiftool = lambda a, **k: type("R", (), {"stdout": json.dumps([{"Keywords": ["Nur IPTC"]}]), "stderr": ""})()
    EX.schreibe_mit_exiftool = lambda a, p, **k: geschrieben.extend(a)
    E.SICHERUNG_ERSTELLEN = False
    try:
        m._schreibe_foto(foto, neu)
    finally:
        EX.run_exiftool, EX.schreibe_mit_exiftool, E.SICHERUNG_ERSTELLEN = alt
    check(f"{modul}: „Nur IPTC“ steht neben „{name}“ in Subject, Keywords und TagsList",
          all(any(a.startswith(f"-{f}") and a.endswith("=Nur IPTC") for a in geschrieben)
              for f in ("XMP:Subject", "IPTC:Keywords", "XMP:TagsList")), [a for a in geschrieben if "IPTC" in a or "Subject" in a])
check("schlagwoerter_aus: ohne Doppelte, ohne gekürzte", T.schlagwoerter_aus(["Baum", lang], ["baum", kurz, "Haus"]) == ["Baum", lang, "Haus"])
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
