# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 386: „Duplikate suchen …“ (Seite „Ordner bereinigen“, Schritt 2) - Fotos/Videos, die Byte für Byte gleich
# sind, nur im selben Ordner oder über Ordner hinweg; je Gruppe bleibt die Datei ohne Zähler/Kopie-Zusatz, die übrigen
# kommen nach Duplikate.csv und erscheinen in „Nacharbeiten“ (Gruppe „Duplikate“, Gegenstück daneben). Löscht nichts.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, json, shutil, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import ft_einstellungen as E
import dateinamen_bereinigen as db
import ft_nacharbeiten as N
import ft_ausgabe
import ft_sprache

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def datei(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

J = os.path.join
basis = tempfile.mkdtemp()
alt = (db.PROTOKOLL_WURZEL, ft_ausgabe.HOERER, db.DATUM_LESER)
db.PROTOKOLL_WURZEL = tempfile.mkdtemp()
zeilen = []
ft_ausgabe.HOERER = lambda text, kennung: zeilen.append((text, kennung))
try:
    w = J(basis, "Fotos")
    s = J(w, "Stadl")
    a = J(w, "Album")
    datei(J(s, "IMG_20170731_135258.jpg"), b"A" * 1000)
    datei(J(s, "IMG_20170731_135258_1.jpg"), b"A" * 1000)        # Paar mit Zähler
    datei(J(s, "Foto.jpg"), b"F" * 800)
    datei(J(s, "Foto - Kopie.jpg"), b"F" * 800)                   # Windows-Kopie
    datei(J(s, "Foto (2).jpg"), b"F" * 800)                       # dritte gleiche Datei
    datei(J(s, "gleich_gross.jpg"), b"G" * 1000)                  # gleiche Größe wie A, anderer Inhalt
    datei(J(s, "clip.mp4"), b"V" * 500); datei(J(s, "clip_1.mp4"), b"V" * 500)   # Video
    datei(J(s, "notiz.txt"), b"A" * 1000)                          # kein Foto/Video -> nie
    datei(J(s, "leer.jpg"), b""); datei(J(s, "leer_1.jpg"), b"")   # leere Dateien -> nie
    datei(J(s, "Bild (# Name clash 2026-01-16 abc #).jpg"), b"F" * 800)   # Konfliktkopie: eigene Gruppe
    datei(J(a, "IMG_20170731_135258.jpg"), b"A" * 1000)           # dasselbe Foto in einem anderen Ordner
    datei(J(w, "$RECYCLE.BIN", "x.jpg"), b"A" * 1000)              # Papierkorb -> nie

    print("1) Zähler und Reihenfolge")
    for n, soll in (("IMG_1234_1.jpg", True), ("IMG_1234.jpg", False), ("Foto - Kopie.jpg", True), ("Foto (2).jpg", True),
                    ("Foto copy.jpg", True), ("DSC_0123.jpg", False), ("Urlaub_2014.jpg", False)):
        check(f"Zusatz {n}: {soll}", N._hat_zusatz(n) == soll)
    check("es bleibt die Datei ohne Zusatz", sorted([J(s, "Foto (2).jpg"), J(s, "Foto.jpg"), J(s, "Foto - Kopie.jpg")],
                                                    key=N._behalten_reihenfolge)[0] == J(s, "Foto.jpg"))

    print("2) Nur im selben Ordner")
    ausgabe = io.StringIO()                                  # Zeilen ohne Kennung gehen an print
    with contextlib.redirect_stdout(ausgabe):
        erg = N.suche_duplikate(w, ueber_ordner=False)
    liste = db.lies(J(db.ablage(w), N.DUPLIKATE_DATEI))
    funde = {(os.path.basename(z["Ordner"]), z["Datei"]): z["Original"] for z in liste}
    check("4 Duplikate in 3 Gruppen", erg and erg["dateien"] == 4 and erg["gruppen"] == 3, erg)
    check("Zähler-Kopie zeigt auf das Original", funde.get(("Stadl", "IMG_20170731_135258_1.jpg")) == J("Stadl", "IMG_20170731_135258.jpg"), funde)
    check("Kopie und (2) zeigen auf Foto.jpg", funde.get(("Stadl", "Foto - Kopie.jpg")) == J("Stadl", "Foto.jpg")
          and funde.get(("Stadl", "Foto (2).jpg")) == J("Stadl", "Foto.jpg"), funde)
    check("Videos auch", funde.get(("Stadl", "clip_1.mp4")) == J("Stadl", "clip.mp4"), funde)
    check("gleiche Größe mit anderem Inhalt, txt, leere Dateien, Konfliktkopie, Papierkorb: nicht dabei",
          not any(d in ("gleich_gross.jpg", "notiz.txt", "leer.jpg", "leer_1.jpg", "x.jpg") or "Name clash" in d
                  for _, d in funde), funde)
    check("ohne „über Ordner“: Album nicht dabei", not any(o == "Album" for o, _ in funde), funde)
    check("Bytes zum Freimachen", erg["bytes"] == 1000 + 800 + 800 + 500, erg)
    check("nichts gelöscht", all(os.path.isfile(J(s, n)) for n in ("IMG_20170731_135258_1.jpg", "Foto - Kopie.jpg", "clip_1.mp4")))
    fz = [k for _, k in zeilen if k.get("was") == "duplikate"]
    check("Fortschritt mit nr/gesamt (Aufgaben-Zeile)", fz and fz[-1]["nr"] == fz[-1]["gesamt"] and fz[-1]["art"] == "aufgabe", fz)
    check("Ergebniszeile", any(k.get("art") == "ergebnis" for _, k in zeilen))
    soll = ft_sprache.text("nacharbeiten", "duplikate", "kandidaten", anzahl=erg["gesucht"], gesucht=str(erg["gesucht"]),
                           zahl="8")                         # Schritt 469: 3 + 3 gleich große Fotos, 2 Videos
    check("Zeile „… angesehen – davon werden N mögliche Duplikate verglichen“", soll in ausgabe.getvalue().splitlines(),
          ausgabe.getvalue()[:300])

    print("3) Nacharbeiten zeigt die Duplikate")
    e = {x["datei"]: x for x in N.lade_eintraege(w)}
    d1 = e.get("IMG_20170731_135258_1.jpg", {})
    check("Gruppe „Duplikate“ mit Gegenstück", d1.get("gruppe") == "duplikat" and d1.get("art") == "duplikat"
          and os.path.normcase(d1.get("original") or "") == os.path.normcase(J(s, "IMG_20170731_135258.jpg")), d1)
    check("Befund nennt die gleiche Datei", N.grund_anzeige(d1) == ft_sprache.text(
        "dateinamen_bereinigen", "uebrig", "duplikat_von", original=J("Stadl", "IMG_20170731_135258.jpg")), N.grund_anzeige(d1))
    st = N.stand(w)
    check("Schild zählt 4 Duplikate", st and st["gruppen"].get("duplikat") == 4, st)
    N.papierkorb([d1["pfad"]], papierkorb_funktion=os.remove)
    check("gelöscht -> fällt weg", "IMG_20170731_135258_1.jpg" not in {x["datei"] for x in N.lade_eintraege(w)})
    os.remove(J(s, "Foto.jpg"))                    # Gegenstück weg -> die Kopien sind keine Duplikate mehr
    rest = {x["datei"] for x in N.lade_eintraege(w)}
    check("Gegenstück gelöscht -> Kopien fallen weg (nicht beide löschen)", "Foto - Kopie.jpg" not in rest and "Foto (2).jpg" not in rest, rest)
    datei(J(s, "Foto.jpg"), b"F" * 800)

    print("4) Auch über Ordner hinweg")
    erg = N.suche_duplikate(w, ueber_ordner=True)
    funde = {(os.path.basename(z["Ordner"]), z["Datei"]): z["Original"] for z in db.lies(J(db.ablage(w), N.DUPLIKATE_DATEI))}
    check("dasselbe Foto in „Album“ gefunden (weniger tief bzw. alphabetisch bleibt)",
          funde.get(("Stadl", "IMG_20170731_135258.jpg")) == J("Album", "IMG_20170731_135258.jpg"), funde)
    check("neue Suche ersetzt die alte Liste", erg["dateien"] == len(funde) == 4, (erg, funde))

    print("5) Keine Duplikate")
    leer = J(basis, "Leer")
    datei(J(leer, "a.jpg"), b"1"); datei(J(leer, "b.jpg"), b"2")
    erg = N.suche_duplikate(leer)
    check("0 gefunden, 2 durchsucht", erg == {"gruppen": 0, "dateien": 0, "bytes": 0, "ueber_ordner": False, "gesucht": 2,
                                           "nur_online": 0}, erg)
    check("Abbruch liefert None", N.suche_duplikate(w, abbruch=lambda: True) is None and N.LETZTE_DUPLIKAT_SUCHE is None)

    print("6) Code-Review: nie beide Fassungen löschen, nur-online-Dateien nicht herunterladen")
    import contextlib as _cl
    db.DATUM_LESER = lambda ps: {os.path.normcase(os.path.abspath(p)): {"datum": "2026:11:18 12:00:00" if
                                 os.path.basename(p).lower() == "img_x.jpg" else None, "serie": False, "live": False} for p in ps}
    k = J(basis, "Kreis"); datei(J(k, "IMG_X.jpg"), b"X" * 400); datei(J(k, "2026", "11", "IMG_X.jpg"), b"X" * 400)
    with _cl.redirect_stdout(io.StringIO()):
        db.erstelle_einsortier_plan(k)                      # Struktur-Plan: IMG_X.jpg ist Duplikat von 2026\11\IMG_X.jpg
    N.suche_duplikate(k, ueber_ordner=True)                 # Suche: 2026\11\IMG_X.jpg ist Duplikat von IMG_X.jpg
    alle = N.lade_eintraege(k)
    check("beide Quellen melden je die andere Datei (der gefährliche Fall)", len(alle) == 2, [x["pfad"] for x in alle])
    erledigt, fehler = N.papierkorb_eintraege(alle, papierkorb_funktion=os.remove)
    uebrig = [f for _, _, fs in os.walk(k) for f in fs]
    check("Mehrfachauswahl „In den Papierkorb“: eine Fassung bleibt, die andere wird gemeldet",
          len(erledigt) == 1 and len(fehler) == 1 and uebrig == ["IMG_X.jpg"], (erledigt, fehler, uebrig))
    check("Struktur-Plan-Duplikat ohne Gegenstück erscheint nicht mehr", N.lade_eintraege(k) == [], N.lade_eintraege(k))
    db.DATUM_LESER = None
    m = J(basis, "Bearbeitet"); datei(J(m, "a.jpg"), b"M" * 300); datei(J(m, "a_1.jpg"), b"M" * 300)
    N.suche_duplikate(m)
    e1 = N.lade_eintraege(m)
    datei(J(m, "a.jpg"), b"N" * 300)                         # Gegenstück inzwischen bearbeitet (gleiche Größe)
    erledigt, fehler = N.papierkorb_eintraege(e1, papierkorb_funktion=os.remove)
    check("inzwischen nicht mehr gleich -> nicht gelöscht", not erledigt and fehler and os.path.isfile(J(m, "a_1.jpg")),
          (erledigt, fehler))
    alt_online = N._nur_online
    N._nur_online = lambda st: st.st_size == 300           # simuliert: diese Dateien liegen nur in der Cloud
    try:
        erg = N.suche_duplikate(m)
    finally:
        N._nur_online = alt_online
    check("nur-online-Dateien werden nicht gelesen und gezählt", erg["nur_online"] == 2 and erg["dateien"] == 0, erg)
    st_txt = ft_sprache.text("nacharbeiten", "duplikate", "nur_online", anzahl=2)
    check("... und im Protokoll genannt", any(t == st_txt for t, _ in zeilen), st_txt)

    print("7) Texte in allen Sprachen")
    for l in ("de", "en", "es"):
        with open(os.path.join(paket, "sprachen", l, "nacharbeiten.json"), encoding="utf-8-sig") as f:
            n = json.load(f)
        with open(os.path.join(paket, "sprachen", l, "seite_bereinigen.json"), encoding="utf-8-sig") as f:
            sb = json.load(f)
        check(f"{l}: alle neuen Texte da",
              len(n["gruppen"]["duplikat"]) == 2 and "{nr}" in n["duplikate"]["fortschritt"]
              and "{anzahl}" in n["duplikate"]["ergebnis"]["mehr"] and sb["knoepfe"]["duplikate"]["hinweis"]
              and sb["duplikate_frage"]["selber"] and sb["duplikate_frage"]["ueber"]
              and "{gesucht}" in sb["duplikate_ergebnis"]["keine"] and "{groesse}" in sb["duplikate_ergebnis"]["gefunden"]["mehr"]
              and "{anzahl}" in sb["duplikate_ergebnis"]["nur_online"]["mehr"] and sb["duplikate_ergebnis"]["ansehen"]["eins"]
              and "{datei}" in n["fehler"]["duplikat_nicht_mehr"] and "{anzahl}" in n["duplikate"]["nur_online"]["mehr"])
        f = sb["duplikate_frage"]             # Schritt 391: kurze Rückfrage - kein Fließtext, keine Klammern
        check(f"{l}: Rückfrage kurz und ohne Klammern",
              all(0 < len(f[k]) <= 80 and "(" not in f[k] and "\n" not in f[k]
                  for k in ("text", "nur_suche", "treffer", "selber_punkt", "kopien")), f)
        check(f"{l}: Rückfrage sagt, dass alle Unterordner durchsucht werden (Schritt 469)",
              f["kopien"].startswith(f["ueber"]) and f["selber_punkt"].startswith(f["selber"])
              and any(w in f["text"].lower() for w in ("unterordner", "subfolders", "subcarpetas")), f)
finally:
    db.PROTOKOLL_WURZEL, ft_ausgabe.HOERER, db.DATUM_LESER = alt
    shutil.rmtree(basis, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
