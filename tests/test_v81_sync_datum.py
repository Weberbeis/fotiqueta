# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 380: In vom Nextcloud-/ownCloud-Client synchronisierten Ordnern (Journal „.sync_*.db“ im Ordner oder darüber)
# wird das Dateidatum nach dem Schreiben um 1 s angestoßen (gerade +1, ungerade -1), wenn die Größe gleich blieb -
# damit der Client auch diese Änderung hochlädt. Ändert sich die Größe, bleibt das Datum genau. Außerhalb solcher Ordner bleibt das Datum genau (Schritt 286, -P).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, types, shutil, tempfile, inspect

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import ft_einstellungen as E
import ft_exiftool as FX

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

basis = tempfile.mkdtemp()
GERADE = 1_558_174_466            # 18.05.2019 12:14:26 (gerade Sekunde)

def datei(ordner, name="IMG_1.jpg", zeit=GERADE, inhalt=b"x" * 100):
    os.makedirs(ordner, exist_ok=True)
    p = os.path.join(ordner, name)
    with open(p, "wb") as f:
        f.write(inhalt)
    os.utime(p, (zeit, zeit))
    return p

def sek(p):
    return os.stat(p).st_mtime_ns // 10 ** 9

print("1) Erkennung des synchronisierten Ordners")
nc = os.path.join(basis, "NextCloud")
os.makedirs(nc)
open(os.path.join(nc, ".sync_9af698a53894.db"), "wb").close()
tief = datei(os.path.join(nc, "Fotos+Videos", "Fotos", "2026", "12"))
frei = datei(os.path.join(basis, "Fotos", "2026"))
FX._sync_cache.clear()
check("Journal zwei Ebenen höher -> synchronisiert", FX.sync_ordner(tief) is True)
check("ohne Journal -> nicht synchronisiert", FX.sync_ordner(frei) is False)
alt_owncloud = os.path.join(basis, "ownCloud")
os.makedirs(alt_owncloud)
open(os.path.join(alt_owncloud, "._sync_abc.db"), "wb").close()
check("älterer Client („._sync_*.db“) erkannt", FX.sync_ordner(datei(os.path.join(alt_owncloud, "A"))) is True)
check("Ergebnis je Ordner gemerkt (auch für die Ordner dazwischen)",
      FX._sync_cache.get(os.path.normcase(os.path.join(nc, "Fotos+Videos"))) is True
      and FX._sync_cache.get(os.path.normcase(os.path.join(basis, "Fotos"))) is False)
andere = os.path.join(basis, "Andere")
os.makedirs(andere)
open(os.path.join(andere, ".sync_log.txt"), "wb").close()        # kein .db
check("„.sync_…“ ohne .db zählt nicht", FX.sync_ordner(datei(andere)) is False)

print("2) Datum anstoßen")
p = datei(os.path.join(basis, "anstossen"), zeit=GERADE)
check("gerade Sekunde -> +1", FX.datum_anstossen(p) == GERADE + 1 and sek(p) == GERADE + 1, sek(p))
check("ungerade Sekunde -> -1 (zurück, wandert nicht)", FX.datum_anstossen(p) == GERADE and sek(p) == GERADE, sek(p))
os.utime(p, ns=(GERADE * 10 ** 9, GERADE * 10 ** 9 + 250_000_000))
FX.datum_anstossen(p)
check("Nachkommastellen bleiben", os.stat(p).st_mtime_ns == (GERADE + 1) * 10 ** 9 + 250_000_000, os.stat(p).st_mtime_ns)
check("fehlende Datei -> None, kein Fehler", FX.datum_anstossen(os.path.join(basis, "gibts_nicht.jpg")) is None)

print("3) schreibe_mit_exiftool (ExifTool nachgestellt)")
class Res:
    def __init__(self, out): self.stdout, self.stderr, self.returncode = out, "", 0
_alt_run = FX.run_exiftool
antwort = ["    1 image files updated"]
wachsen = [0]                                   # Bytes, um die das nachgestellte „Schreiben“ die Datei verlängert
def _laeuft(args, **k):
    if wachsen[0]:
        st = os.stat(args[-1])
        with open(args[-1], "ab") as f:
            f.write(b"y" * wachsen[0])
        os.utime(args[-1], ns=(st.st_atime_ns, st.st_mtime_ns))          # wie -P
    return Res(antwort[0])
FX.run_exiftool = _laeuft
p_nc = datei(os.path.join(nc, "Fotos+Videos", "Fotos", "Test"), zeit=GERADE)
p_frei = datei(os.path.join(basis, "Fotos", "Test"), zeit=GERADE)
FX.schreibe_mit_exiftool(["-P", p_nc], p_nc)
FX.schreibe_mit_exiftool(["-P", p_frei], p_frei)
check("synchronisierter Ordner: Datum um 1 s angestoßen", sek(p_nc) == GERADE + 1, sek(p_nc))
check("sonst: Datum bleibt genau (Schritt 286)", sek(p_frei) == GERADE, sek(p_frei))
antwort[0] = "    0 image files updated\n    1 image files unchanged"
FX.schreibe_mit_exiftool(["-P", p_nc], p_nc)
check("„unchanged“ (nichts geschrieben) -> Datum bleibt", sek(p_nc) == GERADE + 1, sek(p_nc))
FX.SYNC_DATUM_ANSTOSSEN = False
antwort[0] = "    1 image files updated"
FX.schreibe_mit_exiftool(["-P", p_nc], p_nc)
check("abgeschaltet -> Datum bleibt", sek(p_nc) == GERADE + 1, sek(p_nc))
FX.SYNC_DATUM_ANSTOSSEN = True
antwort[0] = "Error: Datei gesperrt\n    0 image files updated"
try:
    FX.schreibe_mit_exiftool(["-P", p_nc], p_nc); fehler = None
except RuntimeError as e:
    fehler = str(e)
check("Schreibfehler -> Fehler wie bisher, Datum unberührt", fehler and sek(p_nc) == GERADE + 1, (fehler, sek(p_nc)))
antwort[0] = "    1 image files updated"
wachsen[0] = 50
p_gr = datei(os.path.join(nc, "Fotos+Videos", "Fotos", "Groesse"), zeit=GERADE)
FX.schreibe_mit_exiftool(["-P", p_gr], p_gr)
check("Größe geändert -> Datum bleibt genau (Client erkennt die Größe)", sek(p_gr) == GERADE, sek(p_gr))
wachsen[0] = 0
FX.run_exiftool = _alt_run

print("4) Alle Schreibwege gehen über schreibe_mit_exiftool")
quellen = {m: open(os.path.join(paket, m + ".py"), encoding="utf-8").read() for m in ("ft_tageditor", "ft_gesichter", "ft_tiere")}
check("Taggen (schreibe_metadaten)", "schreibe_mit_exiftool(" in inspect.getsource(FX.schreibe_metadaten))
check("Tag-Editor, Gesichter, Haustiere", all("ft_exiftool.schreibe_mit_exiftool(" in q for q in quellen.values()))

print("5) Echter Fall mit ExifTool: Tag gegen gleich langen tauschen")
et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool")
try:
    from PIL import Image
except ImportError:
    Image = None
if not et or not Image:
    print("  (übersprungen: ExifTool oder Pillow fehlt)")
else:
    E.EXIFTOOL = et
    FX._sync_cache.clear()
    o = os.path.join(nc, "Fotos+Videos", "Fotos", "Echt")
    os.makedirs(o)
    bild = os.path.join(o, "IMG_20190518_121426.jpg")
    Image.new("RGB", (32, 24), (200, 120, 40)).save(bild, "JPEG")
    FX.schreibe_mit_exiftool(["-P", "-m", "-overwrite_original", "-XMP:Subject=Essen", bild], bild)
    os.utime(bild, (GERADE, GERADE))
    groesse = os.path.getsize(bild)
    with open(bild, "rb") as f:
        vorher = f.read()
    FX.schreibe_mit_exiftool(["-P", "-m", "-overwrite_original", "-XMP:Subject=Speis", bild], bild)
    with open(bild, "rb") as f:
        nachher = f.read()
    check("Inhalt anders, Größe gleich (der kritische Fall)", vorher != nachher and os.path.getsize(bild) == groesse,
          (groesse, os.path.getsize(bild)))
    check("Dateidatum um genau 1 s verschoben -> Nextcloud erkennt die Änderung", sek(bild) == GERADE + 1, sek(bild))
    FX.schreibe_mit_exiftool(["-P", "-m", "-overwrite_original", "-XMP:Subject=Essen", bild], bild)
    check("nächstes Schreiben: wieder zurück aufs Aufnahmedatum", sek(bild) == GERADE, sek(bild))
    frei_o = os.path.join(basis, "Fotos", "Echt")
    os.makedirs(frei_o)
    bild2 = os.path.join(frei_o, "IMG_2.jpg")
    Image.new("RGB", (32, 24), (40, 120, 200)).save(bild2, "JPEG")
    os.utime(bild2, (GERADE, GERADE))
    FX.schreibe_mit_exiftool(["-P", "-m", "-overwrite_original", "-XMP:Subject=Speis", bild2], bild2)
    FX.schreibe_mit_exiftool(["-P", "-m", "-overwrite_original", "-XMP:Subject=Essen", bild2], bild2)
    check("ohne Nextcloud: Dateidatum bleibt genau (-P), auch bei gleicher Größe", sek(bild2) == GERADE, sek(bild2))
    FX.schreibe_mit_exiftool(["-P", "-m", "-overwrite_original", "-XMP:Subject=Essen", "-XMP:Description=Neu", bild], bild)
    check("Nextcloud, Größe ändert sich: Dateidatum bleibt genau", sek(bild) == GERADE, sek(bild))

shutil.rmtree(basis, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
