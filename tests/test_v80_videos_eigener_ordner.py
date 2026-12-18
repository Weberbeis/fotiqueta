# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 377: „Ordner bereinigen“ - Videos in einen EIGENEN Ordner außerhalb des Bilderordners (VIDEO_ZIEL), mit
# derselben Unterordner-Struktur, ohne Zwischenordner „Videos“, auch über Laufwerksgrenzen (nachgestellt), Plan,
# Ausführen, Dateidatum, leere Ordner, Rückgängig, Prüfung des Zielordners.
# Schritt 378: dasselbe für „Ordnerstruktur bauen“ (EINSORTIEREN_VIDEO_ZIEL): Videos nach <Video-Ordner>\JJJJ\MM.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, errno, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())
basis = tempfile.mkdtemp()
db.PROTOKOLL_WURZEL = os.path.join(basis, "Protokolle")
ALT_ZEIT = 1_500_000_000                       # 14.07.2017 - Dateidatum, das erhalten bleiben muss

def ordner_mit(namen, eltern=None):
    o = tempfile.mkdtemp(dir=eltern or basis)
    for n in namen:
        p = os.path.join(o, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write("INHALT:" + n)
        os.utime(p, (ALT_ZEIT, ALT_ZEIT))
    return o

def bestand(o):
    erg = {}
    for w, _, dateien in os.walk(o):
        for d in dateien:
            p = os.path.join(w, d)
            with open(p, encoding="utf-8") as f:
                erg[os.path.relpath(p, o).replace(os.sep, "/")] = f.read()
    return erg

alt = (db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL, db.ERSETZEN_PAUSE)
db.ERSETZEN_PAUSE = 0
try:
    print("1) Zielordner prüfen (video_ziel_fehler)")
    bilder = os.path.join(basis, "Fotos")
    os.makedirs(bilder)
    check("Ordner neben dem Bilderordner ist erlaubt",
          db.video_ziel_fehler(bilder, os.path.join(basis, "Videos")) is None)
    check("leer / relativ -> kein_pfad",
          db.video_ziel_fehler(bilder, "") == "kein_pfad" and db.video_ziel_fehler(bilder, "Videos") == "kein_pfad")
    check("Laufwerk bzw. Wurzel allein -> kein_pfad", db.video_ziel_fehler(bilder, os.sep) == "kein_pfad")
    check("im Bilderordner -> im_bilderordner",
          db.video_ziel_fehler(bilder, os.path.join(bilder, "Videos")) == "im_bilderordner"
          and db.video_ziel_fehler(bilder, bilder) == "im_bilderordner")
    check("Groß-/Kleinschreibung zählt unter Windows nicht",
          os.name != "nt" or db.video_ziel_fehler(bilder, os.path.join(bilder.upper(), "Videos")) == "im_bilderordner")
    check("Ordner, der den Bilderordner enthält -> enthaelt_bilderordner",
          db.video_ziel_fehler(bilder, basis) == "enthaelt_bilderordner")
    check("„Fotos_Videos“ neben „Fotos“ ist kein Unterordner (nur gleicher Anfang)",
          db.video_ziel_fehler(bilder, bilder + "_Videos") is None)

    print("2) Plan: gleiche Unterordner, ohne Zwischenordner „Videos“, Live-Fotos bleiben")
    o = ordner_mit(["Urlaub/Film 1.mp4", "Urlaub/Bild.jpg", "2020/01/Videos/clip.MOV", "2020/01/a.jpg",
                    "lose.avi", "Live/IMG_4201.HEIC", "Live/IMG_4201.MOV", "Notiz.txt"])
    ziel = os.path.join(basis, "Videos_" + os.path.basename(o))
    db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL = True, ziel
    zeilen, _ = db.plane(o)
    neu = {z["Alt"]: z["Neu"] for z in zeilen}
    check("Video aus „Urlaub“ -> <Ziel>\\Urlaub (Name bereinigt)",
          neu.get("Film 1.mp4") == os.path.join(ziel, "Urlaub", "Film_1.mp4"), neu)
    check("Video aus „2020\\01\\Videos“ -> <Ziel>\\2020\\01 (kein doppeltes „Videos“)",
          neu.get("clip.MOV") == os.path.join(ziel, "2020", "01", "clip.MOV"), neu)
    check("Video direkt im Bilderordner -> direkt in den Video-Ordner", neu.get("lose.avi") == os.path.join(ziel, "lose.avi"), neu)
    check("Video eines Live-Fotos bleibt beim Foto", "IMG_4201.MOV" not in neu, neu)
    check("Fotos und andere Dateien werden nicht verschoben", "Bild.jpg" not in neu and "Notiz.txt" not in neu, neu)
    check("Zeilen gelten als verschoben und extern",
          all(db.ist_verschoben(z) and db.ist_extern(z) for z in zeilen if z["Alt"] in ("Film 1.mp4", "clip.MOV", "lose.avi")))
    check("Grund nennt den vollen Zielordner (fester deutscher Planwert)",
          any(z["Grund"].startswith("Video nach „" + os.path.join(ziel, "Urlaub") + "“") for z in zeilen), zeilen)
    check("extern_wurzel rechnet den Video-Ordner aus der Zeile zurück",
          {db.extern_wurzel(z, o) for z in zeilen if db.ist_extern(z)} == {os.path.abspath(ziel)},
          {db.extern_wurzel(z, o) for z in zeilen})
    with stumm() as _:
        pass
    aus = io.StringIO()
    with contextlib.redirect_stdout(aus):
        db.erstelle_plan(o)
    check("Zusammenfassung nennt den eigenen Video-Ordner", "eigenen Video-Ordner" in aus.getvalue() or
          "separate video folder" in aus.getvalue() or "carpeta de vídeos propia" in aus.getvalue(), aus.getvalue())

    print("3) Belegter Name im Video-Ordner: hochzählen, nie überschreiben")
    os.makedirs(os.path.join(ziel, "Urlaub"), exist_ok=True)
    with open(os.path.join(ziel, "Urlaub", "Film_1.mp4"), "w", encoding="utf-8") as f:
        f.write("SCHON DA")
    zeilen, _ = db.plane(o)
    neu = {z["Alt"]: z["Neu"] for z in zeilen}
    check("„Film_1.mp4“ belegt -> „Film_2.mp4“", neu.get("Film 1.mp4") == os.path.join(ziel, "Urlaub", "Film_2.mp4"), neu)
    os.remove(os.path.join(ziel, "Urlaub", "Film_1.mp4"))
    os.rmdir(os.path.join(ziel, "Urlaub"))
    os.rmdir(ziel)

    print("4) Ausführen und Rückgängig (gleiches Laufwerk)")
    vorher = bestand(o)
    with stumm():
        db.erstelle_plan(o)
        db.los(o)
    check("Videos liegen im Video-Ordner",
          bestand(ziel) == {"Urlaub/Film_1.mp4": "INHALT:Urlaub/Film 1.mp4", "2020/01/clip.MOV": "INHALT:2020/01/Videos/clip.MOV",
                            "lose.avi": "INHALT:lose.avi"}, bestand(ziel))
    check("Dateidatum bleibt erhalten (Programmregel)",
          int(os.path.getmtime(os.path.join(ziel, "Urlaub", "Film_1.mp4"))) == ALT_ZEIT)
    check("Live-Video und Fotos sind noch im Bilderordner",
          os.path.isfile(os.path.join(o, "Live", "IMG_4201.MOV")) and os.path.isfile(os.path.join(o, "Urlaub", "Bild.jpg")))
    check("Leer gewordener Ordner „2020\\01\\Videos“ entfernt, Ordner mit Fotos bleiben",
          not os.path.exists(os.path.join(o, "2020", "01", "Videos")) and os.path.isdir(os.path.join(o, "2020", "01"))
          and os.path.isdir(os.path.join(o, "Urlaub")))
    with stumm():
        db.zurueck(o)
    check("Rückgängig: alles wieder wie vorher (samt Ordner „Videos“)", bestand(o) == vorher, bestand(o))
    check("Rückgängig: Dateidatum bleibt", int(os.path.getmtime(os.path.join(o, "2020", "01", "Videos", "clip.MOV"))) == ALT_ZEIT)
    check("Rückgängig: leere Unterordner im Video-Ordner entfernt, der Video-Ordner selbst bleibt",
          os.path.isdir(ziel) and os.listdir(ziel) == [], os.listdir(ziel) if os.path.isdir(ziel) else None)

    print("5) Anderes Laufwerk (nachgestellt: os.rename meldet EXDEV)")
    o2 = ordner_mit(["Ferien/Film.mp4", "Ferien/Foto.jpg", "Nur Videos/a.mp4"])
    ziel2 = os.path.join(basis, "Laufwerk_E", "Videos")
    db.VIDEO_ZIEL = ziel2
    echt_rename = os.rename
    def rename_ueber_laufwerke(a, b):
        a_e = os.path.abspath(a).startswith(os.path.join(basis, "Laufwerk_E"))
        b_e = os.path.abspath(b).startswith(os.path.join(basis, "Laufwerk_E"))
        if a_e != b_e:
            raise OSError(errno.EXDEV, "Invalid cross-device link")
        return echt_rename(a, b)
    vorher2 = bestand(o2)
    db.os.rename = rename_ueber_laufwerke
    try:
        with stumm():
            db.erstelle_plan(o2)
            db.los(o2)
        check("Video über die Laufwerksgrenze kopiert und Original entfernt",
              bestand(ziel2) == {"Ferien/Film.mp4": "INHALT:Ferien/Film.mp4", "Nur Videos/a.mp4": "INHALT:Nur Videos/a.mp4"}
              and not os.path.exists(os.path.join(o2, "Ferien", "Film.mp4")), bestand(ziel2))
        check("Dateidatum bleibt auch über die Laufwerksgrenze", int(os.path.getmtime(os.path.join(ziel2, "Ferien", "Film.mp4"))) == ALT_ZEIT)
        check("keine Zwischendatei liegen geblieben",
              not any(n.endswith(".fotiqueta_tmp") for _, _, ds in os.walk(ziel2) for n in ds))
        check("Ordner, der nur Videos hatte, ist im Bilderordner entfernt",
              not os.path.exists(os.path.join(o2, "Nur Videos")) and os.path.isfile(os.path.join(o2, "Ferien", "Foto.jpg")))
        with stumm():
            db.zurueck(o2)
        check("Rückgängig über die Laufwerksgrenze: alles wie vorher", bestand(o2) == vorher2, bestand(o2))
        check("Rückgängig: Unterordner im Video-Ordner entfernt", os.path.isdir(ziel2) and os.listdir(ziel2) == [])

        # gesperrtes Original: Kopie wird wieder entfernt, Original bleibt
        o3 = ordner_mit(["x/Film.mp4"])
        db.VIDEO_ZIEL = os.path.join(basis, "Laufwerk_E", "V3")
        echt_remove = os.remove
        def remove_gesperrt(p):
            if os.path.abspath(p) == os.path.join(o3, "x", "Film.mp4"):
                raise PermissionError(13, "gesperrt")
            return echt_remove(p)
        db.os.remove = remove_gesperrt
        try:
            aus = io.StringIO()
            with contextlib.redirect_stdout(aus):
                db.erstelle_plan(o3)
                db.los(o3)
        finally:
            db.os.remove = echt_remove
        check("Gesperrtes Original: bleibt, die Kopie im Video-Ordner wird wieder entfernt",
              os.path.isfile(os.path.join(o3, "x", "Film.mp4"))
              and not os.path.exists(os.path.join(basis, "Laufwerk_E", "V3", "x", "Film.mp4")), aus.getvalue())
        check("… und als Fehler gemeldet", "Film.mp4" in aus.getvalue() and ("FEHLER" in aus.getvalue() or "ERROR" in aus.getvalue()),
              aus.getvalue())
    finally:
        db.os.rename = echt_rename

    print("6) Ungültiger Zielordner: kein Plan")
    o4 = ordner_mit(["a.mp4"])
    db.VIDEO_ZIEL = os.path.join(o4, "Videos")
    try:
        db.plane(o4)
        check("Ziel im Bilderordner wird abgelehnt", False, "kein Fehler")
    except ValueError as e:
        check("Ziel im Bilderordner wird abgelehnt (verständliche Meldung)", o4 in str(e), str(e))
    db.VIDEOS_VERSCHIEBEN = False
    zeilen, _ = db.plane(o4)
    check("Häkchen aus: VIDEO_ZIEL wirkt nicht (kein Fehler, nichts verschoben)", zeilen == [], zeilen)

    print("7) Ohne VIDEO_ZIEL wie bisher neben die Fotos")
    db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL = True, ""
    o5 = ordner_mit(["Sub/a.mp4", "Sub/Videos/b.mp4"])
    neu = {z["Alt"]: z["Neu"] for z in db.plane(o5)[0]}
    check("„Sub\\a.mp4“ -> „Videos\\a.mp4“ (relativ), „Sub\\Videos\\b.mp4“ bleibt",
          neu == {"a.mp4": os.path.join("Videos", "a.mp4")}, neu)
    print("8) Schritt 378: „Ordnerstruktur bauen“ in den eigenen Video-Ordner (JJJJ\\MM)")
    DATEN = {"a.jpg": "2023:03:25 10:00:00", "film.mp4": "2023:04:01 09:00:00", "IMG_4301.HEIC": "2023:03:25 11:00:00",
             "IMG_4301.MOV": "2023:03:25 11:00:00", "alt.mp4": "2021:07:04 12:00:00", "b.jpg": "2021:07:04 12:00:00"}
    def leser(pfade):
        return {os.path.normcase(os.path.abspath(p)): {"datum": DATEN.get(os.path.basename(p)), "serie": False,
                                                        "live": False} for p in pfade}
    alt_s = (db.DATUM_LESER, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL)
    db.DATUM_LESER = leser
    try:
        db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL = False, ""
        o6 = ordner_mit(["a.jpg", "film.mp4", "IMG_4301.HEIC", "IMG_4301.MOV", "2021/07/b.jpg", "2021/07/Videos/alt.mp4",
                         "Urlaub/x.mp4"])
        vz = os.path.join(basis, "Laufwerk_E", "Struktur_Videos")
        db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = "monat", True, vz
        with contextlib.redirect_stdout(io.StringIO()) as aus:
            plan = db.erstelle_einsortier_plan(o6)
        neu = {z["Alt"].replace(os.sep, "/"): z["Neu"] for z in plan}
        check("Lose Video -> <Video-Ordner>\\2023\\04 (voller Pfad, ohne „Videos“)",
              neu.get("film.mp4") == os.path.join(vz, "2023", "04", "film.mp4"), neu)
        check("Video aus „2021\\07\\Videos“ -> <Video-Ordner>\\2021\\07",
              neu.get("2021/07/Videos/alt.mp4") == os.path.join(vz, "2021", "07", "alt.mp4"), neu)
        check("Fotos wie bisher im Bilderordner, Live-Video beim Foto",
              neu.get("a.jpg") == os.path.join("2023", "03", "a.jpg")
              and neu.get("IMG_4301.MOV") == os.path.join("2023", "03", "IMG_4301.MOV"), neu)
        check("Ordner mit eigenem Namen bleibt unberührt (auch sein Video)", "Urlaub/x.mp4" not in neu, neu)
        check("Plan gilt weiter als Struktur-Plan (Grund „einsortiert nach“/„umgeordnet von“)", db.ist_struktur_plan(plan),
              [z["Grund"] for z in plan])
        check("Grund nennt den vollen Zielordner im Video-Ordner",
              any(z["Grund"] == "einsortiert nach " + os.path.join(vz, "2023", "04") for z in plan), [z["Grund"] for z in plan])
        check("Ausgabe nennt den eigenen Video-Ordner", vz in aus.getvalue() and ("eigenen Video-Ordner" in aus.getvalue()
              or "separate video folder" in aus.getvalue() or "carpeta de vídeos propia" in aus.getvalue()), aus.getvalue())
        check("extern_wurzel findet den Video-Ordner auch für Struktur-Zeilen",
              {db.extern_wurzel(z, o6) for z in plan if db.ist_extern(z)} == {os.path.abspath(vz)},
              {db.extern_wurzel(z, o6) for z in plan if db.ist_extern(z)})
        vorher6 = bestand(o6)
        db.os.rename = rename_ueber_laufwerke                     # Video-Ordner „auf einem anderen Laufwerk“
        try:
            with stumm():
                db.los(o6)
            check("Struktur gebaut: Videos im Video-Ordner nach Datum",
                  bestand(vz) == {"2023/04/film.mp4": "INHALT:film.mp4", "2021/07/alt.mp4": "INHALT:2021/07/Videos/alt.mp4"},
                  bestand(vz))
            check("Dateidatum bleibt", int(os.path.getmtime(os.path.join(vz, "2023", "04", "film.mp4"))) == ALT_ZEIT)
            check("leer gewordener Datums-Unterordner „2021\\07\\Videos“ entfernt",
                  not os.path.exists(os.path.join(o6, "2021", "07", "Videos")) and os.path.isfile(os.path.join(o6, "2021", "07", "b.jpg")))
            with stumm():
                db.zurueck(o6)
            check("Rückgängig: alles wieder wie vorher", bestand(o6) == vorher6, bestand(o6))
            check("Rückgängig: Datumsordner im Video-Ordner entfernt, Video-Ordner bleibt",
                  os.path.isdir(vz) and os.listdir(vz) == [], os.listdir(vz) if os.path.isdir(vz) else None)
        finally:
            db.os.rename = echt_rename
        db.EINSORTIEREN_VIDEO_ZIEL = os.path.join(o6, "V")
        try:
            db.plane_einsortieren(o6)
            check("Struktur: Ziel im Bilderordner wird abgelehnt", False, "kein Fehler")
        except ValueError as e:
            check("Struktur: Ziel im Bilderordner wird abgelehnt", o6 in str(e), str(e))
        db.EINSORTIEREN_VIDEOS = False
        check("„nicht anfassen“: EINSORTIEREN_VIDEO_ZIEL wirkt nicht",
              all(not db.ist_extern(z) for z in db.plane_einsortieren(o6)))
    finally:
        db.DATUM_LESER, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = alt_s
finally:
    db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL, db.ERSETZEN_PAUSE = alt

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
