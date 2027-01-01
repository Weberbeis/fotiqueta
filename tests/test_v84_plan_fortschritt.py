# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 384: Struktur-Plan / Dateinamen-Plan - beim Lesen der Aufnahmedaten Fortschritt „Aufnahmedaten lesen: 600 von
# 1.800 Dateien · noch ca. 3 min“ (Aufgaben-Zeile mit nr/gesamt: Balken mit echtem Stand, im Protokoll EINE Zeile).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, json, shutil, tempfile, contextlib, subprocess

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import ft_einstellungen as E
import dateinamen_bereinigen as db
import ft_exiftool
import ft_ausgabe
import ft_sprache
import ft_zahlen
import gui_texte
ft_exiftool = sys.modules["ft_exiftool"]      # das Laden der Oberfläche lädt ft_exiftool neu

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

aufrufe, zeilen = [], []
def falsch_exiftool(args, timeout=None, abbruch=None):
    dateien = [a for a in args if os.path.isabs(str(a))]
    aufrufe.append(len(dateien))
    daten = [{"SourceFile": p, "DateTimeOriginal": "2024:05:0%d 10:00:00" % (1 + n % 9)} for n, p in enumerate(dateien)]
    return subprocess.CompletedProcess(["exiftool"], 0, json.dumps(daten), "")

basis = tempfile.mkdtemp()
alt = (db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.LESE_PAKET, ft_exiftool.run_exiftool, ft_ausgabe.HOERER)
db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.LESE_PAKET = None, tempfile.mkdtemp(), 3
ft_exiftool.run_exiftool = falsch_exiftool
ft_ausgabe.HOERER = lambda text, kennung: zeilen.append((text, kennung))
try:
    print("1) Lesen in Paketen mit Fortschritt")
    pfade = []
    for i in range(7):
        p = os.path.join(basis, f"f{i}.jpg")
        open(p, "wb").write(b"x")
        pfade.append(p)
    erg = db.lies_aufnahmedaten(pfade)
    check("Pakete zu LESE_PAKET Dateien", aufrufe == [3, 3, 1], aufrufe)
    check("alle Daten gelesen", len(erg) == 7 and all(v["datum"] for v in erg.values()), erg)
    fz = [(t, k) for t, k in zeilen if k.get("was") == "aufnahmedaten"]
    check("je Paket eine Fortschrittszeile mit nr/gesamt", [(k["nr"], k["gesamt"]) for _, k in fz] == [(3, 7), (6, 7), (7, 7)], fz)
    check("als Aufgabe gekennzeichnet (Balken mit echtem Stand)", all(k.get("art") == "aufgabe" for _, k in fz))
    check("Text „Aufnahmedaten lesen: 3 von 7 Dateien“",
          fz[0][0].startswith(ft_sprache.text("dateinamen_bereinigen", "daten_lesen", nr="3", gesamt="7")), fz[0][0])
    check("Restzeit unterwegs, nicht in der letzten Zeile",
          " · " in fz[0][0] and " · " in fz[1][0] and " · " not in fz[2][0], [t for t, _ in fz])
    check("im Protokoll ersetzen sich die Zeilen (eine Art)",
          len({gui_texte.fortschritt_art(k) for _, k in fz}) == 1 and gui_texte.fortschritt_art(fz[0][1]) is not None)
    vorne = ft_sprache.text("allgemein", "restzeit", zeit="§").split("§")[0]
    check("Restzeit-Text wie überall („noch ca. …“ / „gleich fertig“)",
          all(t.split(" · ")[1] == ft_sprache.text("allgemein", "gleich_fertig") or t.split(" · ")[1].startswith(vorne)
              for t, _ in fz[:2]), [t for t, _ in fz])

    print("2) Wenige Dateien: keine Fortschrittszeile")
    zeilen.clear(); aufrufe.clear()
    db._AUFNAHMEDATEN.clear()                              # Schritt 541: sonst gemerkt, kein Aufruf
    db.lies_aufnahmedaten(pfade[:3])
    check("ein Aufruf, keine Zeile", aufrufe == [3] and not zeilen, (aufrufe, zeilen))

    print("3) Struktur-Plan meldet den Fortschritt")
    zeilen.clear(); aufrufe.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        db._AUFNAHMEDATEN.clear()
        db.erstelle_einsortier_plan(basis)
    fz = [k for _, k in zeilen if k.get("was") == "aufnahmedaten"]
    check("Struktur-Plan: Fortschritt bis 7 von 7", fz and fz[-1]["nr"] == 7 and fz[-1]["gesamt"] == 7, zeilen)

    print("4) Texte in allen Sprachen")
    for l in ("de", "en", "es"):
        with open(os.path.join(paket, "sprachen", l, "dateinamen_bereinigen.json"), encoding="utf-8-sig") as f:
            d = json.load(f)
        check(f"{l}: daten_lesen mit {{nr}} und {{gesamt}}", "{nr}" in d.get("daten_lesen", "") and "{gesamt}" in d["daten_lesen"])
finally:
    db.DATUM_LESER, db.PROTOKOLL_WURZEL, db.LESE_PAKET, ft_exiftool.run_exiftool, ft_ausgabe.HOERER = alt
    shutil.rmtree(basis, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
