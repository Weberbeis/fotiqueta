# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 568 (Hinweis aus dem Albums-Chat): IPTC-Texte ohne Angabe des Zeichensatzes - Latin blieb beim Schreiben unlesbar
# stehen, UTF-8 wurde als „KÃ¶ln“ gelesen.
import os, sys, json, shutil, subprocess, tempfile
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


import numpy as np
import Fotiqueta_kern as ft
from PIL import Image
M = sys.modules
X, TE, G, TI, N, E = (M[n] for n in ("ft_exiftool", "ft_tageditor", "ft_gesichter", "ft_tiere", "ft_nacharbeiten", "ft_einstellungen"))
J = os.path.join

# ---- ohne ExifTool: Erkennen
L = X.iptc_texte_lesen
falsch = lambda t: t.encode("utf-8").decode("latin-1") if all(b < 0x80 or b > 0x9f for b in t.encode("utf-8")) else "".join(
    bytes([b]).decode("cp1252", "replace") if bytes([b]).decode("cp1252", "replace") != "\ufffd" else chr(b) for b in t.encode("utf-8"))
check("UTF-8 ohne Angabe: Schlagwörter und Beschreibung richtig", L({"Keywords": ["Dom", falsch("Brücke")], "Caption-Abstract": falsch("Grüße aus Köln")})
      == {"Keywords": ["Dom", "Brücke"], "Caption-Abstract": "Grüße aus Köln"})
check("Latin ohne Angabe bleibt, wie ExifTool es liest", L({"Keywords": ["Café", "Brücke"]}) == {"Keywords": ["Café", "Brücke"]})
check("„Café“ allein ist Latin, kein abgeschnittenes UTF-8", L({"Keywords": "Café"}) == {"Keywords": "Café"})
check("mit Angabe bleibt alles (auch roh mit „-n“), die Angabe selbst fällt weg",
      L({"Keywords": "Ã¼", "CodedCharacterSet": "UTF8"}) == {"Keywords": "Ã¼"} == L({"Keywords": "Ã¼", "CodedCharacterSet": "\x1b%G"}))
check("abgeschnittener Umlaut am Ende: der Rest wird richtig gelesen", L({"Keywords": [falsch("Köln")], "Caption-Abstract": falsch("Straß")[:-1] + "Ã"})
      ["Keywords"] == ["Köln"])
check("„Zoë“ in Latin neben UTF-8 bleibt „Zoë“", L({"Keywords": ["Zoë", "Café", falsch("Köln")]}) == {"Keywords": ["Zoë", "Café", "Köln"]})
lang = "A" * 63 + "ö"                                       # 65 Bytes, nach 64 abgeschnitten: „A…Ã“
check("an der Feldgrenze abgeschnitten (64 Bytes) neben UTF-8: ohne das halbe Zeichen", L({"Keywords": [falsch(lang)[:-1], falsch("Köln")]})
      == {"Keywords": ["A" * 63, "Köln"]})
check("… ohne weiteren UTF-8-Text bleibt es, wie es ist", L({"Keywords": ["A" * 63 + "é"]}) == {"Keywords": ["A" * 63 + "é"]})
check("abgeschnitten, aber davor ganze Umlaute: UTF-8", L({"Keywords": falsch("Müllöfen und Stör") + "Ã"}) == {"Keywords": "Müllöfen und Stör"})
check("XMP-Felder bleiben unberührt", L({"Subject": ["BrÃ¼cke"], "Description": "Ã¶"}) == {"Subject": ["BrÃ¼cke"], "Description": "Ã¶"})
check("Schlüssel mit Gruppe", L({"IPTC:Keywords": falsch("Köln"), "XMP-dc:Subject": falsch("Köln")}) == {"IPTC:Keywords": "Köln", "XMP-dc:Subject": falsch("Köln")})
check("leer und ohne IPTC", L({}) == {} and L({"SourceFile": "a.jpg"}) == {"SourceFile": "a.jpg"})
check("Zahlen bleiben Zahlen", L({"Keywords": [2020, falsch("Köln")]}) == {"Keywords": [2020, "Köln"]})

# ---- Schritt 568: die Empfehlung im Fenster „Nacharbeiten“ nennt den Knopf so, wie er heißt
for sp in ("de", "en", "es"):
    with open(J(paket, "sprachen", sp, "nacharbeiten.json"), encoding="utf-8") as f:
        roh = f.read()
    knopf = next(z.split('": "', 1)[1].rstrip('",') for z in roh.splitlines() if z.strip().startswith('"text": "') and any(
        w in z for w in ("Trotzdem nach Datum", "Rename by date anyway", "Renombrar por fecha")))
    empfehlung = next(z for z in roh.splitlines() if "_1" in z and "_2" in z and any(w in z for w in ("Empfehlung", "Recommendation", "Recomendación")))
    check(f"Serienbilder ({sp}): Empfehlung nennt den Knopf „{knopf}“", knopf in empfehlung, empfehlung)

exiftool = shutil.which("exiftool") or E.EXIFTOOL
try:
    hat = subprocess.run([exiftool, "-ver"], capture_output=True, stdin=subprocess.DEVNULL).returncode == 0
except OSError:
    hat = False
if not hat:
    print("  (ExifTool nicht gefunden - der Rest wird übersprungen)")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

E.EXIFTOOL = exiftool
E.SICHERUNG_ERSTELLEN = False
tmp = tempfile.mkdtemp(prefix="v154_")
LANG = "Grüße aus Köln\nzweite Zeile"


def et(*args):
    p = J(tmp, "a.args")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(args))
    return subprocess.run([exiftool, "-charset", "utf8", "-charset", "filename=utf8", "-@", p], capture_output=True, stdin=subprocess.DEVNULL).stdout


def foto(name, satz, *felder, angabe=False):
    """satz: „Latin“ oder „UTF8“ - die Bytes in der Datei; angabe: CodedCharacterSet dazu"""
    p = J(tmp, name)
    Image.new("RGB", (400, 300), "teal").save(p)
    text = J(tmp, "caption.txt")
    with open(text, "w", encoding="utf-8", newline="") as f:
        f.write(LANG)
    et("-q", "-overwrite_original", "-charset", "iptc=" + satz, *(["-codedcharacterset=utf8"] if angabe else []),
       "-IPTC:Caption-Abstract<=" + text, *(felder or ("-IPTC:City=Köln", "-IPTC:ObjectName=Übersicht", "-IPTC:By-line=Jürgen", "-IPTC:By-line=Zoë",
                                                       "-IPTC:Keywords=Dom", "-IPTC:Keywords=Brücke")), p)
    return p


def lies(p):
    d = json.loads(et("-j", "-api", "StructFormat=JSONQ", "-IPTC:all", "-XMP:Subject", p))[0]
    return {k: v for k, v in d.items() if k not in ("SourceFile", "EnvelopeRecordVersion", "ApplicationRecordVersion")}


HEIL = {"CodedCharacterSet": "UTF8", "Caption-Abstract": LANG, "City": "Köln", "ObjectName": "Übersicht", "By-line": ["Jürgen", "Zoë"]}
heil = lambda p, **ab: {k: v for k, v in lies(p).items() if k in HEIL} == {**HEIL, **ab}
plan = {"subject": ["Dom", "Brücke", "Łódź"], "tagslist": None}

print("Alle vier Schreibwege")
g = {"groesse": (400, 300), "box": np.array([180, 105, 80, 90], np.float32)}
wege = {
    "Fotos taggen": lambda p: X.schreibe_metadaten(p, "", plan, "schon da", None),
    "Tag-Editor": lambda p: X.schreibe_mit_exiftool(TE.editor_args(p, {"listen": {"XMP:Subject": ["Dom"], "IPTC:Keywords": ["Dom", "Łódź"]},
                                                                      "beschreibung": None, "ort": None}), p),
    "Gesichter": lambda p: G._schreibe_foto(p, [(g, "Łucja")]),
    "Haustiere": lambda p: TI._schreibe_foto(p, [({**g, "tier": "hund"}, "Łatka")]),
}
for weg, tu in wege.items():
    for satz, angabe in (("Latin", False), ("UTF8", False), ("UTF8", True)):
        for endung in ("jpg", "png"):
            p = foto(f"{weg[:4]}_{satz}_{angabe}.{endung}", satz, angabe=angabe)
            tu(p)
            check(f"{weg}, {satz} {'mit' if angabe else 'ohne'} Angabe, {endung}: Beschreibung, Titel, Ort, Fotografen heil", heil(p), lies(p))
            kw = lies(p)["Keywords"]
            check("… Schlagwörter richtig, auch neue mit „Ł“", "Dom" in kw and any("Ł" in k for k in kw) and not any("Ã" in k or "\ufffd" in k for k in kw), kw)

print("Felder, die selbst geschrieben werden")
p = foto("eigene.jpg", "Latin")
X.schreibe_metadaten(p, "Neuer Satz mit ß", plan, "", {"ort": "Łódź", "bundesland": "", "land": ""})
d = lies(p)
check("neue Beschreibung und neuer Ort gelten, der Titel wird mitgenommen", (d["Caption-Abstract"], d["City"], d["ObjectName"]) == ("Neuer Satz mit ß", "Łódź", "Übersicht"), d)
p = foto("leeren.jpg", "Latin")
X.schreibe_mit_exiftool(TE.editor_args(p, {"listen": {}, "beschreibung": "", "ort": {"ort": "", "bundesland": "", "land": ""}, "texte_weg": ["ObjectName"]}), p)
d = lies(p)
check("geleerte Felder kommen nicht zurück, der Rest (Schlagwörter, Fotografen) bleibt lesbar",
      not {"Caption-Abstract", "City", "ObjectName"} & set(d) and d["Keywords"] == ["Dom", "Brücke"] and d["By-line"] == ["Jürgen", "Zoë"], d)
p = foto("nur_xmp.jpg", "Latin")
X.schreibe_mit_exiftool(TE.editor_args(p, {"listen": {"XMP:TagsList": ["KI-Tags/Dom"]}, "beschreibung": None, "ort": None}), p)
check("auch wenn gar kein IPTC-Feld geschrieben wird", heil(p) and lies(p)["Keywords"] == ["Dom", "Brücke"], lies(p))
p = foto("gemischt.jpg", "Latin", "-IPTC:City=Köln")
et("-q", "-overwrite_original", "-charset", "iptc=UTF8", "-IPTC:ObjectName=Übersicht", p)
X.schreibe_metadaten(p, "", plan, "da", None)
d = lies(p)
check("Latin und UTF-8 in einem Foto: beides stimmt danach", (d["City"], d["ObjectName"], d["Caption-Abstract"]) == ("Köln", "Übersicht", LANG), d)

print("Latin und UTF-8 in derselben Liste (zweiter Hinweis aus dem Albums-Chat)")


def liste_gemischt(name, dazu=()):
    """Schlagwörter „Dom“, „Müll“ (Latin), „Köln“ (UTF-8) in einem Foto ohne Angabe"""
    p = foto(name, "Latin", "-IPTC:Keywords=Dom", "-IPTC:Keywords=Müll", "-IPTC:By-line=Zoë", *dazu)
    et("-q", "-overwrite_original", "-charset", "iptc=UTF8", "-IPTC:Keywords+=Köln", "-IPTC:By-line+=Jürgen", p)
    return p


for endung in ("jpg", "png"):
    p = liste_gemischt("liste1." + endung, ("-IPTC:City=Graz",))
    check(f"{endung}: Einlesen je Eintrag richtig", TE.editor_lies_foto(p)["Keywords"] == ["Dom", "Müll", "Köln"], TE.editor_lies_foto(p))
    X.schreibe_mit_exiftool(TE.editor_args(p, {"listen": {"XMP:TagsList": ["KI-Tags/Dom"]}, "beschreibung": None, "ort": None}), p)
    d = lies(p)
    check(f"{endung}: nur XMP geschrieben - Schlagwörter, Fotografen, Beschreibung und Ort heil", (d["Keywords"], d["By-line"], d["Caption-Abstract"], d["City"])
          == (["Dom", "Müll", "Köln"], ["Zoë", "Jürgen"], LANG, "Graz"), d)
    p = liste_gemischt("liste2." + endung)
    G._schreibe_foto(p, [(g, "Łucja")])
    d = lies(p)
    check(f"{endung}: Name dazu - alte Schlagwörter richtig, nichts doppelt", d["Keywords"] == ["Dom", "Müll", "Köln", "Łucja"] == d["Subject"] and d["By-line"] == ["Zoë", "Jürgen"], d)

print("Kein zusätzlicher ExifTool-Aufruf, wo nichts zu tun ist")
aufrufe, echt = [], X.run_exiftool
X.run_exiftool = lambda a, **k: (aufrufe.append(1), echt(a, **k))[1]
try:
    ohne = J(tmp, "ohne.jpg")
    Image.new("RGB", (40, 30)).save(ohne)
    for p, n, was in ((ohne, 1, "Foto ohne IPTC"), (foto("mit.jpg", "UTF8", angabe=True), 1, "IPTC mit Angabe"), (foto("lat.jpg", "Latin"), 2, "Latin ohne Angabe")):
        aufrufe.clear()
        X.schreibe_metadaten(p, "", plan, "da", None)
        check(f"{was}: {n} Aufruf(e)", len(aufrufe) == n, len(aufrufe))
    p = foto("kaputt.jpg", "Latin")
    vorher = open(p, "rb").read()
    X.run_exiftool = lambda a, **k: subprocess.CompletedProcess(a, 0, "", "") if "-IPTC:all" in a else echt(a, **k)
    try:
        X.schreibe_metadaten(p, "", plan, "da", None)
        check("Prüfung liefert nichts: Foto wird nicht blind geschrieben", False)
    except RuntimeError:
        check("Prüfung liefert nichts: Foto wird nicht blind geschrieben", open(p, "rb").read() == vorher)
finally:
    X.run_exiftool = echt
for name, inhalt in (("leer.jpg", b""), ("kurz.jpg", b"\xff\xd8\xff"), ("null.jpg", b"\xff\xd8\xff\xed\x00\x00"), ("kurz.png", b"\x89PNG\r\n\x1a\n\x00\x00")):
    with open(J(tmp, name), "wb") as f:
        f.write(inhalt)
    check(f"beschädigter Dateikopf ({name}): kein Absturz", X._iptc_ansehen(J(tmp, name)) is False)
check("fehlende Datei: kein Absturz", X._iptc_ansehen(J(tmp, "gibtsnicht.jpg")) is False)

print("Lesen")
o = J(tmp, "lesen")
os.makedirs(o)
for satz in ("Latin", "UTF8"):
    shutil.move(foto(satz + ".jpg", satz), J(o, satz + ".jpg"))
meta = {os.path.basename(k): v for k, v in X.lese_alle_metadaten(o).items()}
check("Einlesen für den Lauf: beide gleich", all(m["Keywords"] == ["Dom", "Brücke"] and m["Caption-Abstract"].startswith("Grüße aus Köln") for m in meta.values())
      and len(meta) == 2, meta)
check("Die Angabe taucht nicht als eigenes Feld auf", not any("CodedCharacterSet" in m for m in meta.values()))
check("Tag-Editor: beide gleich", all(TE.editor_lies_foto(J(o, s + ".jpg"))["Keywords"] == ["Dom", "Brücke"] for s in ("Latin", "UTF8")))
a = N.angaben_lesen([J(o, "Latin.jpg"), J(o, "UTF8.jpg")])
check("Nacharbeiten: gleiche Texte gelten als gleich", len(a) == 2 and len({json.dumps({b: sorted(w) for b, w in v.items()}, sort_keys=True) for v in a.values()}) == 1, a)
b = N.vergleiche(J(o, "Latin.jpg"), J(o, "UTF8.jpg")) if hasattr(N, "vergleiche") else None
if b:
    check("Bildvergleich: keine Unterschiede in den Tags", not b["nur_a"] and not b["nur_b"], (b["nur_a"], b["nur_b"]))

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
