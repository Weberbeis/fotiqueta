# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 383: Nacharbeiten - „In den Datumsordner verschieben“ für Fotos, deren Aufnahmedatum nicht zum Datumsordner
# passt. Ziel nach dem Aufbau des Ordners (JJJJ / JJJJ\MM / JJJJ\MM\TT, ggf. „Videos“), Ordner wird angelegt. Nennt
# der Dateiname ein anderes Datum, wird nie blind verschoben (Wahl; bei Mehrfachauswahl bleibt das Foto liegen).
# Byte-gleiche Datei am Ziel -> Papierkorb angeboten, gleicher Name mit anderem Inhalt -> „_1“. Rückgängig wie Umbenennen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, json, shutil, tempfile, contextlib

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

def plan(w):
    with contextlib.redirect_stdout(io.StringIO()):
        db.erstelle_einsortier_plan(w)
    return {e["datei"]: e for e in N.lade_eintraege(w)}

J = os.path.join
basis = tempfile.mkdtemp()
alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL)
db.DATUM_LESER, db.PROTOKOLL_WURZEL = leser, tempfile.mkdtemp()
db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = "monat", True, ""
try:
    print("1) Datum im Dateinamen")
    check("IMG_20200413_133031", N.name_datum("IMG_20200413_133031.jpg") == "2020-04-13")
    check("IMG-20180313-WA0001", N.name_datum("IMG-20180313-WA0001.jpg") == "2018-03-13")
    check("ohne Datum", N.name_datum("foto.jpg") == "" and N.name_datum("DSC01234.JPG") == "")
    check("keine Teilzahl / kein ungültiger Monat", N.name_datum("1202004131.jpg") == "" and N.name_datum("20201399.jpg") == "")

    w = J(basis, "Bilder")
    a, f = J(w, "2020", "04"), J(w, "2020", "02")
    for i in range(60):                                          # der Ordner 2020\04 passt im Ganzen
        datei(J(a, f"apr{i}.jpg"), bytes([i])); DATEN[f"apr{i}.jpg"] = "2020:04:05 10:00:00"
    DATEN.update({"img_20200223_101010.jpg": "2020:02:23 10:10:10", "img_20200413_133031.jpg": "2020:02:23 11:00:00",
                  "img_20200310_080000.jpg": "2020:02:24 11:00:00",
                  "foto.jpg": "2020:02:10 09:00:00", "live.heic": "2020:02:15 12:00:00", "live.mov": "2020:02:15 12:00:00",
                  "dup.jpg": "2020:02:11 08:00:00", "anders.jpg": "2020:02:12 08:00:00", "neu.jpg": "2020:03:12 08:00:00"})
    datei(J(a, "IMG_20200223_101010.jpg"), b"1")     # Name und Aufnahme: Februar -> eindeutig
    datei(J(a, "IMG_20200413_133031.jpg"), b"2")     # Name April (= hier), Aufnahme Februar -> Wahl
    datei(J(a, "IMG_20200310_080000.jpg"), b"2b")    # Name März, Aufnahme Februar -> Wahl zwischen zwei Zielen
    datei(J(a, "foto.jpg"), b"3")                    # ohne Datum im Namen -> eindeutig
    datei(J(a, "live.heic"), b"4"); datei(J(a, "live.mov"), b"5")   # Live-Foto: Video geht mit
    datei(J(a, "dup.jpg"), b"D" * 50); datei(J(f, "dup.jpg"), b"D" * 50)       # dasselbe schon am Ziel
    datei(J(a, "anders.jpg"), b"neu"); datei(J(f, "anders.jpg"), b"alt")       # gleicher Name, anderer Inhalt
    datei(J(a, "neu.jpg"), b"m")                     # Ziel 2020\03 gibt es noch nicht
    e = plan(w)
    print("2) Ziele")
    z, wid = N.datumsziele(w, e["foto.jpg"])
    check("ohne Namensdatum: ein Ziel nach Aufnahmedatum", not wid and [x["rel"] for x in z] == [J("2020", "02")]
          and z[0]["quelle"] == "aufnahme" and not z[0]["hier"], z)
    z, wid = N.datumsziele(w, e["IMG_20200223_101010.jpg"])
    check("Namensdatum im selben Ordner: kein Widerspruch", not wid and len(z) == 1, z)
    z, wid = N.datumsziele(w, e["IMG_20200413_133031.jpg"])
    check("Name nennt den jetzigen Ordner: Widerspruch, zweites Ziel „hier“",
          wid and z[1]["rel"] == J("2020", "04") and z[1]["hier"] and z[1]["quelle"] == "name", z)
    z, wid = N.datumsziele(w, e["IMG_20200310_080000.jpg"])
    check("Name nennt dritten Ordner: zwei mögliche Ziele", wid and [x["rel"] for x in z] == [J("2020", "02"), J("2020", "03")], z)
    check("eindeutiges Ziel nur ohne Widerspruch",
          N.eindeutiges_ziel(w, e["foto.jpg"]) == f and N.eindeutiges_ziel(w, e["IMG_20200413_133031.jpg"]) is None
          and N.eindeutiges_ziel(w, e["IMG_20200310_080000.jpg"]) is None)
    # Aufbau folgt dem Ordner: Tag und Videos
    t = {"ordner": J(w, "2019", "07", "14"), "datei": "x.jpg", "grund": "Aufnahmedatum passt nicht zum Ordner (2019-07-20)"}
    check("Tagesordner -> Tagesziel", N.datumsziele(w, t)[0][0]["rel"] == J("2019", "07", "20"))
    v = {"ordner": J(w, "2019", "07", "Videos"), "datei": "x.mp4", "grund": "Aufnahmedatum passt nicht zum Ordner (2019-08-01)"}
    check("Videos-Unterordner -> Videos im Zielmonat", N.datumsziele(w, v)[0][0]["rel"] == J("2019", "08", "Videos"))
    y = {"ordner": J(w, "2018"), "datei": "x.jpg", "grund": "Aufnahmedatum passt nicht zum Ordner (2017-01-01)"}
    check("Jahresordner -> Jahresziel", N.datumsziele(w, y)[0][0]["rel"] == "2017")

    print("3) Verschieben")
    auftraege = [(e[n], N.eindeutiges_ziel(w, e[n])) for n in ("foto.jpg", "live.heic", "dup.jpg", "anders.jpg", "neu.jpg")]
    erledigt, fehler, doppelt = N.in_datumsordner(w, auftraege)
    check("keine Fehler", not fehler, fehler)
    check("verschoben (Ordner 2020\\03 angelegt)", os.path.isfile(J(f, "foto.jpg")) and os.path.isfile(J(w, "2020", "03", "neu.jpg"))
          and not os.path.exists(J(a, "foto.jpg")))
    check("Live-Foto: Video ging mit", os.path.isfile(J(f, "live.heic")) and os.path.isfile(J(f, "live.mov"))
          and not os.path.exists(J(a, "live.mov")))
    check("gleicher Name, anderer Inhalt -> „_1“, das andere bleibt",
          open(J(f, "anders_1.jpg"), "rb").read() == b"neu" and open(J(f, "anders.jpg"), "rb").read() == b"alt")
    check("byte-gleich -> nicht verschoben, als doppelt gemeldet",
          [x["datei"] for x in doppelt] == ["dup.jpg"] and os.path.isfile(J(a, "dup.jpg")), doppelt)
    check("Rückgängig-Protokoll mit Ordnerpfad", any(r["Neu"] == J("2020", "02", "foto.jpg") and r["Alt"] == J("2020", "04", "foto.jpg")
                                                     for r in erledigt), erledigt)
    e2 = {x["datei"]: x for x in N.lade_eintraege(w)}
    check("verschobene Fotos stehen nicht mehr in der Liste", "foto.jpg" not in e2 and "neu.jpg" not in e2
          and "IMG_20200413_133031.jpg" in e2, sorted(e2))

    check("doppelt: mit Gegenstück am Ziel (für die Prüfung vor dem Papierkorb)",
          doppelt and doppelt[0].get("art") == "duplikat" and os.path.normcase(doppelt[0]["original"]) == os.path.normcase(J(f, "dup.jpg")),
          doppelt)
    # Code-Review 387: ein Video nimmt kein anderes Video gleichen Namens mit
    vo = J(w, "2020", "04", "Videos"); datei(J(vo, "clip.mp4"), b"v1"); datei(J(vo, "clip.mov"), b"v2")
    ev = {"ordner": vo, "datei": "clip.mp4", "pfad": J(vo, "clip.mp4"), "grund": "Aufnahmedatum passt nicht zum Ordner (2020-02-01)"}
    er, fe, _ = N.in_datumsordner(w, [(ev, J(w, "2020", "02", "Videos"))])
    check("Video: nur das Video selbst wird verschoben", os.path.isfile(J(w, "2020", "02", "Videos", "clip.mp4"))
          and os.path.isfile(J(vo, "clip.mov")) and len(er) == 1, (er, fe))
    with contextlib.redirect_stdout(io.StringIO()):
        db.zurueck(w)

    print("4) Letzte Änderung rückgängig")
    with contextlib.redirect_stdout(io.StringIO()):
        db.zurueck(w)
    check("alles wieder im alten Ordner", all(os.path.isfile(J(a, n)) for n in ("foto.jpg", "live.heic", "live.mov", "anders.jpg", "neu.jpg")))
    check("angelegter Ordner 2020\\03 wieder entfernt", not os.path.exists(J(w, "2020", "03")))
    check("Ziel unverändert", open(J(f, "anders.jpg"), "rb").read() == b"alt" and not os.path.exists(J(f, "anders_1.jpg")))

    print("5) Fenster „Nacharbeiten“")
    try:
        _pw = db.PROTOKOLL_WURZEL
        import tkinter as tk, types, gui_nacharbeiten as GN, gui_dialoge
        from tkinter import messagebox
        db.PROTOKOLL_WURZEL = _pw
        e = plan(w)
        root = tk.Tk(); root.withdraw()
        fenster = GN.NacharbeitenFenster(types.SimpleNamespace(root=root), w)
        def waehle(*namen):
            fenster.baum.selection_set([i for i, x in fenster.nach_id.items() if x["datei"] in namen])
            fenster.zeige(); root.update()
        def knopf():
            text = GN._fw("datumsordner", "text")
            return next((k for k in fenster.aktionen.winfo_children() if k.cget("text") == text), None)
        waehle("foto.jpg")
        inhalt = fenster.details.get("1.0", "end")
        k = knopf()
        check("Knopf „In den Datumsordner verschieben“ da und bedienbar", k is not None and k.aktiv, k)
        check("Ziel unter dem Befund genannt", GN._fw("ziel_titel") in inhalt and J("2020", "02") in inhalt
              and GN._fw("ziel_aufnahme", datum="2020-02-10") in inhalt, inhalt)
        waehle("IMG_20200413_133031.jpg")
        inhalt = fenster.details.get("1.0", "end")
        check("Widerspruch: beide Ziele und Hinweis", GN._fw("ziel_name", datum="2020-04-13") in inhalt
              and GN._fw("ziel_widerspruch") in inhalt and GN._fw("ziel_hier") in inhalt, inhalt)
        fragen = []
        alt_ync, alt_yn = messagebox.askyesnocancel, messagebox.askyesno
        try:
            # Wahl „Hier lassen“ -> bleibt, gilt als geprüft
            messagebox.askyesnocancel = lambda t, text, **k: (fragen.append(text), False)[1]
            waehle("IMG_20200413_133031.jpg"); fenster.in_datumsordner(); root.update()
            check("Widerspruch: es wird gefragt (nie blind)", fragen and GN._fw("wahl_kopf", datei="IMG_20200413_133031.jpg") in fragen[-1], fragen)
            check("„Hier lassen“: bleibt liegen und ist abgehakt", os.path.isfile(J(a, "IMG_20200413_133031.jpg"))
                  and N.schluessel(J(a, "IMG_20200413_133031.jpg")) in fenster.geprueft)
            # Wahl nach Dateiname (zweites Ziel 2020\03)
            messagebox.askyesnocancel = lambda t, text, **k: False
            waehle("IMG_20200310_080000.jpg"); fenster.in_datumsordner(); root.update()
            check("Wahl „nach Dateiname“ -> 2020\\03", os.path.isfile(J(w, "2020", "03", "IMG_20200310_080000.jpg")))
            # Abbrechen -> nichts
            messagebox.askyesnocancel = lambda t, text, **k: None
            # Mehrfachauswahl: eindeutige gehen, widersprüchliche bleiben; Rückfrage mit Übersicht
            messagebox.askyesno = lambda t, text, **k: (fragen.append(text), True)[1]
            fenster.geprueft.discard(N.schluessel(J(a, "IMG_20200413_133031.jpg"))); fenster.fuelle()
            waehle("foto.jpg", "IMG_20200223_101010.jpg", "IMG_20200413_133031.jpg")
            fenster.in_datumsordner(); root.update()
            check("Mehrfach: Übersicht nennt Ziele und die liegenbleibenden",
                  f"foto.jpg  →  {J('2020', '02')}" in fragen[-1]
                  and GN._fw("verschieben_bleiben", anzahl=1) in fragen[-1], fragen[-1])
            check("Mehrfach: eindeutige verschoben, widersprüchliches bleibt",
                  os.path.isfile(J(f, "foto.jpg")) and os.path.isfile(J(f, "IMG_20200223_101010.jpg"))
                  and os.path.isfile(J(a, "IMG_20200413_133031.jpg")))
            # byte-gleich: Papierkorb wird angeboten
            weg = []
            alt_pk = N.papierkorb
            N.papierkorb = lambda pfade, papierkorb_funktion=None: alt_pk(pfade, papierkorb_funktion=lambda p: (weg.append(p), os.remove(p)))
            try:
                waehle("dup.jpg"); fenster.in_datumsordner(); root.update()
            finally:
                N.papierkorb = alt_pk
            check("byte-gleich: Papierkorb angeboten und Kopie entfernt, Ziel bleibt",
                  GN._fw("doppelt_kopf", anzahl=1) in fragen[-1] and not os.path.exists(J(a, "dup.jpg"))
                  and os.path.isfile(J(f, "dup.jpg")), (fragen[-1], weg))
        finally:
            messagebox.askyesnocancel, messagebox.askyesno = alt_ync, alt_yn
        # andere Gründe: kein solcher Knopf
        fenster.fenster.destroy(); root.destroy()
    except tk.TclError as ex:
        print("  (übersprungen: keine Anzeige)", ex)

    print("6) Texte in allen Sprachen")
    schl = ("ziel_titel", "ziel_aufnahme", "ziel_name", "ziel_hier", "ziel_keins", "ziel_widerspruch", "wahl_kopf",
            "wahl_aufnahme", "wahl_name", "wahl_hier", "verschieben_kopf", "verschieben_ja", "verschieben_bleiben",
            "verschieben_keins", "doppelt_kopf")
    for l in ("de", "en", "es"):
        with open(os.path.join(paket, "sprachen", l, "nacharbeiten.json"), encoding="utf-8-sig") as fh:
            n = json.load(fh)
        fw = n["fenster"]
        check(f"{l}: alle neuen Texte da", all(fw.get(s) for s in schl) and fw["datumsordner"]["text"]
              and fw["datumsordner"]["hinweis"] and "{datum}" in fw["ziel_aufnahme"] and "{ordner}" in fw["wahl_hier"],
              [s for s in schl if not fw.get(s)])
finally:
    db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.EINSORTIEREN_TIEFE, db.EINSORTIEREN_VIDEOS, db.EINSORTIEREN_VIDEO_ZIEL = alt
    shutil.rmtree(basis, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
