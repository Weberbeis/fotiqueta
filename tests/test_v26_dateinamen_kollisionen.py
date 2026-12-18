# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 42: Regeln und Namenskollisionen von dateinamen_bereinigen.py ohne Oberfläche - Windows-Sonderfälle
# (Groß-/Kleinschreibung), Zählerreihen (_9/_10/_99/_100), Sonderzeichen, nie überschreiben, Rückgängig.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, tempfile, contextlib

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

def ordner_mit(namen):
    o = tempfile.mkdtemp(dir=basis)
    for n in namen:
        p = os.path.join(o, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write("INHALT:" + n)                   # Inhalt verrät den ursprünglichen Namen
    return o

def plan(o):
    zeilen, konflikte = db.plane(o)
    return {z["Alt"]: z["Neu"] for z in zeilen}, zeilen, konflikte

print("1) Regeln für einen Namen")
for alt, neu, text in [
        ("IMG_1234 (1) (1)", "IMG_1234", "mehrere Zähler entfernt"),
        ("Foto (Kopie)", "Foto_(Kopie)", "Klammer mit Text bleibt"),
        ("Urlaub   001", "Urlaub_001", "mehrere Leerzeichen -> ein _"),
        ("IMG__0815", "IMG_0815", "doppelte _ -> ein _"),
        ("_Foto_", "Foto", "_ am Rand entfällt"),
        ("IMG_20200218_170855 1", "IMG_20200218_170855_1", "Datum/Uhrzeit bleiben"),
        ("Grüße aus Wörthersee", "Grüße_aus_Wörthersee", "Umlaute und ß bleiben"),
        ("Anna & Max, 2020", "Anna_&_Max,_2020", "& und Komma bleiben"),
        ("2020.07.04 Hochzeit", "2020.07.04_Hochzeit", "Punkte im Namen bleiben"),
        ("(1)", "(1)", "nichts übrig -> alter Name bleibt"),
        ("Thunfisch2-DSC_5536 - Kopie", "Thunfisch2-DSC_5536-Kopie", "Schritt 101: ' - ' wird '-'"),
        ("Astrada - Like An Ocean", "Astrada-Like_An_Ocean", "Schritt 101: Leerzeichen um '-' fallen weg"),
        ("A -B- C", "A-B-C", "Schritt 101: auch einseitige Leerzeichen am '-'"),
        ("Bild_-_Kopie", "Bild_-_Kopie", "Schritt 101: schon bereinigtes '_-_' bleibt")]:
    check(f"{text}: '{alt}' -> '{neu}'", db.neuer_basisname(alt)[0] == neu, db.neuer_basisname(alt))

print("2) Was nicht angefasst wird")
o = ordner_mit(["Bericht (1).pdf", "Notiz 1.txt", "Unter Ordner (1)/Bild 1.JPG", "ok.jpg"])
p, _, _ = plan(o)
check("PDF und Text bleiben", "Bericht (1).pdf" not in p and "Notiz 1.txt" not in p, p)
check("Ordnername bleibt, Bild darin wird bereinigt, Endung .JPG bleibt", p == {"Bild 1.JPG": "Bild_1.JPG"}, p)

o = ordner_mit(["Ready__For_Love_.mpg"])
_, zeilen, _ = plan(o)
check("Schritt 204: nur „_“ bereinigt -> Grund nicht leer",
      [(z["Neu"], z["Grund"]) for z in zeilen] == [("Ready_For_Love.mpg", "„_“ bereinigt")], zeilen)

print("3) Groß-/Kleinschreibung (Windows unterscheidet sie bei Namen nicht)")
o = ordner_mit(["foto.jpg", "FOTO (2).JPG", "Foto (1).jpg"])
p, _, _ = plan(o)
check("'FOTO (2).JPG' kollidiert mit 'foto.jpg' -> 'FOTO_1.JPG'", p.get("FOTO (2).JPG") == "FOTO_1.JPG", p)
check("'Foto (1).jpg' kollidiert mit foto.jpg und FOTO_1.JPG -> 'Foto_2.jpg'", p.get("Foto (1).jpg") == "Foto_2.jpg", p)
check("Kein Ziel doppelt (ohne Groß-/Kleinschreibung)",
      len({n.lower() for n in p.values()}) == len(p), p)

print("4) Zählerreihen")
o = ordner_mit(["Bild_9.jpg", "Bild_10.jpg", "Bild_9 (1).jpg", "Serie_99.jpg", "Serie_100.jpg", "Serie_99 (1).jpg",
                "Jahr_2019.jpg", "Jahr_2019 (1).jpg"])
p, _, _ = plan(o)
check("Bild_9 belegt, Bild_10 belegt -> Bild_11", p.get("Bild_9 (1).jpg") == "Bild_11.jpg", p)
check("Serie_99 belegt, Serie_100 belegt -> Serie_101", p.get("Serie_99 (1).jpg") == "Serie_101.jpg", p)
check("Jahreszahl ist kein Zähler: Jahr_2019 belegt -> Jahr_2019_1", p.get("Jahr_2019 (1).jpg") == "Jahr_2019_1.jpg", p)

print("5) Mehrere Dateien wollen denselben Namen")
o = ordner_mit(["Foto (1).jpg", "Foto (2).jpg", "Foto (3).jpg"])
p, zeilen, _ = plan(o)
check("Erste bekommt 'Foto.jpg', die anderen werden hochgezählt",
      sorted(p.values()) == ["Foto.jpg", "Foto_1.jpg", "Foto_2.jpg"], p)
o2 = ordner_mit(["Doppelt.jpg"])
with open(os.path.join(o2, "Doppelt (1).jpg"), "w", encoding="utf-8") as f:
    f.write("INHALT:Doppelt.jpg")                    # bytegleich mit Doppelt.jpg
_, z2, _ = plan(o2)
check("Bytegleiches Duplikat wird im Plan gekennzeichnet", z2 and z2[0]["Duplikat"].startswith("identisch"), z2)

print("6) Sync-Konfliktkopien werden nicht umbenannt")
o = ordner_mit(["Foto.jpg", "Foto (# Name clash 2024-05-01 #).jpg"])
p, _, konflikte = plan(o)
check("Konfliktkopie nicht im Plan, aber aufgelistet", not p and len(konflikte) == 1, (p, konflikte))
# Schritt 203: Original schon in einem früheren Lauf bereinigt („Foto 1.jpg“ -> „Foto_1.jpg“)
o = ordner_mit(["Foto_1.jpg", "Foto 1 (# Name clash 2024-05-01 #).jpg", "Weg 2 (# Name clash 2024-05-01 #).jpg"])
with open(os.path.join(o, "Foto 1 (# Name clash 2024-05-01 #).jpg"), "w", encoding="utf-8") as f:
    f.write("INHALT:Foto_1.jpg")                     # bytegleich mit dem Original
p, _, konflikte = plan(o)
k = {z["Datei"]: z for z in konflikte}
z = k.get("Foto 1 (# Name clash 2024-05-01 #).jpg", {})
check("Schritt 203: Original unter dem bereinigten Namen gefunden und verglichen",
      z.get("Original") == "Foto_1.jpg" and z.get("Ergebnis", "").startswith("identisch"), konflikte)
check("Schritt 203: ohne Original weiter „Original fehlt“ (alter Name genannt)",
      k.get("Weg 2 (# Name clash 2024-05-01 #).jpg", {}).get("Ergebnis") == "Original fehlt"
      and k["Weg 2 (# Name clash 2024-05-01 #).jpg"]["Original"] == "Weg 2.jpg", konflikte)

print("7) Umbenennen und Rückgängig: nie überschreiben, alles zurück")
namen = ["foto.jpg", "FOTO (2).JPG", "Foto (1).jpg", "Bild_9.jpg", "Bild_10.jpg", "Bild_9 (1).jpg", "a b/c d (1).png"]
o = ordner_mit(namen)
def bestand(o):
    erg = {}
    for w, _, ns in os.walk(o):
        for n in ns:
            with open(os.path.join(w, n), encoding="utf-8") as f:
                erg[os.path.relpath(os.path.join(w, n), o)] = f.read()
    return erg
vorher = bestand(o)
with stumm():
    db.erstelle_plan(o)
    db.los(o)
nachher = bestand(o)
check("Gleich viele Dateien wie vorher - nichts überschrieben", len(nachher) == len(vorher), (vorher, nachher))
check("Jeder Inhalt ist noch genau einmal da", sorted(nachher.values()) == sorted(vorher.values()))
check("Ordner 'a b' bleibt, Datei darin bereinigt", os.path.isfile(os.path.join(o, "a b", "c_d.png")), nachher)
with stumm():
    db.zurueck(o)
check("Rückgängig: alle alten Namen und Inhalte zurück", bestand(o) == vorher, bestand(o))

print("8) Schritt 102 / Umbau-Schritt 4: Videos in einen Unterordner 'Videos' NEBEN ihren Fotos")
o = ordner_mit(["Foto 1.jpg", "Film 1.mp4", "Thunfisch2 - JPG/clip (1).avi", "Thunfisch2 - JPG/bild.jpg",
                "Tief/Unter/x.MOV", "Thunfisch2 - JPG/Videos/clip.avi",       # 'clip.avi' gibt es im Ziel schon
                "Sub/dvd film.VOB", "Sub/aufnahme.ts",                       # Schritt 103: .VOB/.ts sind Videos
                "Live/IMG_4201.HEIC", "Live/IMG_4201.MOV"])                  # Live-Foto: Video bleibt beim Foto
vorher = bestand(o)
db.VIDEOS_VERSCHIEBEN = True
try:
    with stumm():
        db.erstelle_plan(o)
    _ausgabe = io.StringIO()
    with contextlib.redirect_stdout(_ausgabe):
        db.los(o)
    nachher = bestand(o)
    # Schritt 104: Abschluss nennt das Verschieben deutlich (Zahl in der Ergebniszeile + Zielordner)
    check("Ergebniszeile nennt 'davon Videos verschoben: 5' und „neben ihren Fotos“",
          "| davon Videos verschoben: 5 |" in _ausgabe.getvalue()
          and "5 Videos in einen Unterordner „Videos“ neben ihren Fotos verschoben" in _ausgabe.getvalue(),
          _ausgabe.getvalue())
    check("Jedes Video im Unterordner 'Videos' seines eigenen Ordners, Namen bereinigt",
          nachher.get(os.path.join("Videos", "Film_1.mp4")) == "INHALT:Film 1.mp4"
          and nachher.get(os.path.join("Tief", "Unter", "Videos", "x.MOV")) == "INHALT:Tief/Unter/x.MOV"
          and nachher.get(os.path.join("Sub", "Videos", "dvd_film.VOB")) == "INHALT:Sub/dvd film.VOB"
          and nachher.get(os.path.join("Sub", "Videos", "aufnahme.ts")) == "INHALT:Sub/aufnahme.ts", nachher)
    check("Name im Ziel belegt: hochgezählt, nichts überschrieben",
          nachher.get(os.path.join("Thunfisch2 - JPG", "Videos", "clip_1.avi")) == "INHALT:Thunfisch2 - JPG/clip (1).avi"
          and nachher.get(os.path.join("Thunfisch2 - JPG", "Videos", "clip.avi")) == "INHALT:Thunfisch2 - JPG/Videos/clip.avi",
          nachher)
    check("Live-Foto: das Video bleibt beim Foto", nachher.get(os.path.join("Live", "IMG_4201.MOV"))
          == "INHALT:Live/IMG_4201.MOV", nachher)
    check("Fotos bleiben an ihrem Ort (nur Name bereinigt)", "Foto_1.jpg" in nachher
          and os.path.join("Thunfisch2 - JPG", "bild.jpg") in nachher and len(nachher) == len(vorher), nachher)
    _ausgabe = io.StringIO()
    with contextlib.redirect_stdout(_ausgabe):
        db.zurueck(o)
    check("Rückgängig: Videos zurück an den alten Ort, alle Inhalte wie vorher", bestand(o) == vorher, bestand(o))
    check("Rückgängig nennt die zurückgeholten Videos", "davon 5 Videos an ihren alten Ort" in _ausgabe.getvalue(),   # Schritt 264
          _ausgabe.getvalue())
    check("Rückgängig: leer gewordene Videos-Ordner entfernt, vorhandene bleiben",
          not os.path.exists(os.path.join(o, "Tief", "Unter", "Videos"))
          and not os.path.exists(os.path.join(o, "Videos")) and os.path.isdir(os.path.join(o, "Tief", "Unter"))
          and os.path.isdir(os.path.join(o, "Thunfisch2 - JPG", "Videos")))
    db.VIDEOS_VERSCHIEBEN = False
    p, _, _ = plan(o)
    check("Häkchen aus: Videos bleiben im Ordner (nur Name bereinigt)", p.get("Film 1.mp4") == "Film_1.mp4", p)
    # Schritt 146: Video in einem Videos-UNTERordner (Struktur JJJJ\MM\Videos) bleibt, wo es ist
    o2 = ordner_mit(["2020-09-05 Feier/Videos/clip.mp4", "2023/03/Videos/film.mov", "2023/03/frei.mp4"])
    db.VIDEOS_VERSCHIEBEN = True
    with stumm():
        db.erstelle_plan(o2)
    neu = {z["Alt"]: z["Neu"] for z in db.lies(db.plan_datei(o2))}
    check("Schritt 146: Video in „…\\Videos“-Unterordner wird nicht verschoben",
          "clip.mp4" not in neu and "film.mov" not in neu, neu)
    check("Loses Video daneben kommt nach „2023\\03\\Videos“ (neben seine Fotos)",
          neu.get("frei.mp4") == os.path.join("Videos", "frei.mp4"), neu)
    check("Schritt 146: video_ziel None für Unterordner „Videos“ (auch klein geschrieben)",
          db.video_ziel(o2, os.path.join(o2, "2023", "03", "videos")) is None
          and db.video_ziel(o2, os.path.join(o2, "2023", "03")) is not None)
    db.VIDEOS_VERSCHIEBEN = False
finally:
    db.VIDEOS_VERSCHIEBEN = False

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
