# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 382: „Ordnerstruktur bauen“ erkennt Duplikate - liegt im Zielordner schon dieselbe Datei (Byte für Byte),
# wird nicht verschoben (vorher „_1“ daneben), sondern zum Nacharbeiten gemeldet (Art „duplikat“, mit der gleichen
# Datei als Gegenstück). Gleicher Name, anderer Inhalt: weiter „_1“ wie bisher.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, csv, json, shutil, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import ft_einstellungen as E
import dateinamen_bereinigen as db
import ft_nacharbeiten as N
import ft_sprache

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

DATEN = {}
def leser(pfade):
    return {os.path.normcase(os.path.abspath(p)): {"datum": DATEN.get(os.path.basename(p).lower()), "serie": False,
                                                    "live": False} for p in pfade}

def datei(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

basis = tempfile.mkdtemp()
alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL)
db.DATUM_LESER, db.PROTOKOLL_WURZEL = leser, tempfile.mkdtemp()
db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = "monat", True, ""
try:
    w = os.path.join(basis, "Eigene_Aufnahmen")
    m11 = os.path.join(w, "2026", "11")
    DATEN.update({"img_a.jpg": "2026:11:18 12:27:15", "img_b.jpg": "2026:11:18 12:27:19",
                  "img_c.jpg": "2026:11:18 12:27:20", "img_live.heic": "2026:11:23 17:56:15",
                  "img_live.mov": "2026:11:23 17:56:15", "img_live2.heic": "2026:11:23 18:00:00",
                  "img_live2.mov": "2026:11:23 18:00:00", "clip.mp4": "2026:11:24 08:55:04"})
    # schon einsortiert
    datei(os.path.join(m11, "IMG_A.jpg"), b"A" * 500)              # Duplikat (Name in anderer Schreibweise)
    datei(os.path.join(m11, "IMG_B.jpg"), b"B-alt" * 100)          # gleicher Name, anderer Inhalt
    datei(os.path.join(m11, "IMG_LIVE.heic"), b"L" * 300)          # Live-Foto: Foto + Video schon da
    datei(os.path.join(m11, "IMG_LIVE.mov"), b"V" * 300)
    datei(os.path.join(m11, "IMG_LIVE2.heic"), b"M" * 300)         # Live-Foto: nur das Foto schon da
    datei(os.path.join(m11, "Videos", "clip.mp4"), b"C" * 700)     # Video schon im Videos-Unterordner
    # lose im Bilderordner
    datei(os.path.join(w, "img_a.jpg"), b"A" * 500)
    datei(os.path.join(w, "IMG_B.jpg"), b"B-neu" * 100)
    datei(os.path.join(w, "IMG_C.jpg"), b"C-neu")
    datei(os.path.join(w, "IMG_LIVE.heic"), b"L" * 300)
    datei(os.path.join(w, "IMG_LIVE.mov"), b"V" * 300)
    datei(os.path.join(w, "IMG_LIVE2.heic"), b"M" * 300)
    datei(os.path.join(w, "IMG_LIVE2.mov"), b"W" * 300)
    datei(os.path.join(w, "clip.mp4"), b"C" * 700)

    print("1) Plan")
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        plan = db.erstelle_einsortier_plan(w)
    neu = {z["Alt"]: z["Neu"] for z in plan}
    uebrig = {z["Datei"]: z for z in db.LETZTE_UEBRIG}
    check("byte-gleiche Datei wird nicht verschoben (auch bei anderer Groß-/Kleinschreibung)",
          "img_a.jpg" not in neu and uebrig.get("img_a.jpg", {}).get("Art") == "duplikat", (neu, uebrig))
    check("Grund nennt die gleiche Datei (relativ zum Bilderordner)",
          uebrig["img_a.jpg"]["Grund"] == "Duplikat: identisch mit " + os.path.join("2026", "11", "IMG_A.jpg"),
          uebrig["img_a.jpg"]["Grund"])
    check("gleicher Name, anderer Inhalt -> wie bisher „_1“", neu.get("IMG_B.jpg") == os.path.join("2026", "11", "IMG_B_1.jpg"), neu)
    check("ohne Gegenstück -> normal einsortiert", neu.get("IMG_C.jpg") == os.path.join("2026", "11", "IMG_C.jpg"), neu)
    check("Live-Foto ganz doppelt: Foto und Video bleiben, beide als Duplikat gemeldet",
          "IMG_LIVE.heic" not in neu and "IMG_LIVE.mov" not in neu
          and uebrig.get("IMG_LIVE.heic", {}).get("Art") == "duplikat" and uebrig.get("IMG_LIVE.mov", {}).get("Art") == "duplikat",
          (neu, uebrig))
    check("Live-Foto: Foto doppelt, Video nicht -> Video bleibt beim Foto (nicht allein verschoben)",
          "IMG_LIVE2.mov" not in neu and uebrig.get("IMG_LIVE2.mov", {}).get("Art") == "live"
          and uebrig.get("IMG_LIVE2.heic", {}).get("Art") == "duplikat", (neu, uebrig))
    check("Video, das schon gleich in „2026\\11\\Videos“ liegt -> Duplikat",
          "clip.mp4" not in neu and uebrig.get("clip.mp4", {}).get("Art") == "duplikat", (neu, uebrig))
    text = aus.getvalue()
    check("Ausgabe nennt die 5 Duplikate (Live-Video, das beim Foto bleibt, nicht mitgezählt)",
          ft_sprache.text("dateinamen_bereinigen", "einsortieren_duplikate", anzahl=5) in text, text)

    print("2) Ausführen verschiebt keine Duplikate")
    with contextlib.redirect_stdout(io.StringIO()):
        db.los(w)
    check("Duplikate liegen noch lose da, Gegenstücke unverändert",
          os.path.isfile(os.path.join(w, "img_a.jpg")) and os.path.isfile(os.path.join(w, "clip.mp4"))
          and open(os.path.join(m11, "IMG_A.jpg"), "rb").read() == b"A" * 500)
    check("die anderen wurden einsortiert",
          os.path.isfile(os.path.join(m11, "IMG_B_1.jpg")) and os.path.isfile(os.path.join(m11, "IMG_C.jpg"))
          and not os.path.exists(os.path.join(m11, "img_a_1.jpg")))

    print("3) Nacharbeiten")
    e = {x["datei"]: x for x in N.lade_eintraege(w)}
    a = e.get("img_a.jpg", {})
    check("Duplikat erscheint in der Gruppe „Duplikate“ (Schritt 386; vorher „Sonstige“)",
          a.get("gruppe") == "duplikat" and a.get("art") == "duplikat", a)
    check("mit der gleichen Datei als Gegenstück", os.path.normcase(a.get("original") or "") ==
          os.path.normcase(os.path.join(m11, "IMG_A.jpg")), a)
    check("Befund in der Programmsprache nennt die gleiche Datei",
          N.grund_anzeige(a) == ft_sprache.text("dateinamen_bereinigen", "uebrig", "duplikat_von",
                                                original=os.path.join("2026", "11", "IMG_A.jpg")), N.grund_anzeige(a))
    check("Erklärtext „Warum steht das hier?“ vorhanden", N.warum("duplikat").startswith("Dieselbe Datei liegt schon"))
    print("3b) Fenster „Nacharbeiten“: das Gegenstück steht rechts daneben")
    try:
        _pw = db.PROTOKOLL_WURZEL
        import tkinter as tk, types, gui_nacharbeiten as GN
        db.PROTOKOLL_WURZEL = _pw                      # das Laden der Oberfläche setzt die Einstellungen neu
        root = tk.Tk(); root.withdraw()
        fenster = GN.NacharbeitenFenster(types.SimpleNamespace(root=root), w)
        knoten = [i for i, e in fenster.nach_id.items() if e["datei"] == "img_a.jpg"]
        fenster.baum.selection_set(knoten); fenster.zeige(); root.update()
        check("rechts das Gegenstück (grün), links das Duplikat",
              os.path.normcase(fenster.seiten[1] or "") == os.path.normcase(os.path.join(m11, "IMG_A.jpg"))
              and os.path.normcase(fenster.seiten[0] or "") == os.path.normcase(a["pfad"]), fenster.seiten)
        ohne = [i for i, e in fenster.nach_id.items() if e["datei"] == "IMG_LIVE2.mov"]
        fenster.baum.selection_set(ohne); fenster.zeige(); root.update()
        check("andere Gründe: rechte Seite bleibt leer (wie bisher)", fenster.seiten[1] is None, fenster.seiten)
        fenster.fenster.destroy(); root.destroy()
    except tk.TclError as e:
        print("  (übersprungen: keine Anzeige)", e)
    weg = N.papierkorb([a["pfad"]], papierkorb_funktion=os.remove)
    check("Duplikat lässt sich in den Papierkorb legen (Gegenstück bleibt)",
          not os.path.exists(a["pfad"]) and os.path.isfile(os.path.join(m11, "IMG_A.jpg")), weg)

    print("4) Texte in allen Sprachen")
    for l in ("de", "en", "es"):
        with open(os.path.join(paket, "sprachen", l, "dateinamen_bereinigen.json"), encoding="utf-8-sig") as f:
            d = json.load(f)
        with open(os.path.join(paket, "sprachen", l, "nacharbeiten.json"), encoding="utf-8-sig") as f:
            n = json.load(f)
        check(f"{l}: alle neuen Texte da", d["uebrig"]["arten"].get("duplikat") and "{original}" in d["uebrig"]["duplikat_von"]
              and "{anzahl}" in d["einsortieren_duplikate"]["mehr"] and n["warum"].get("duplikat"))
finally:
    db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = alt
    shutil.rmtree(basis, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
