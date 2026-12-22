# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 494 (Nutzer 19.12.2026 zur Code-Prüfung: „Kann man das ändern“): B9 - beim Verschieben in den Videos-Ordner
# wird ein dort schon liegendes gleiches Video erkannt (bleibt liegen, steht als Duplikat in der Liste für
# „Nacharbeiten“) statt als „…_1“ daneben zu landen; dazu ungenutzte Importe und Variablen entfernt.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, json, shutil, tempfile

_os.environ["APPDATA"] = tempfile.mkdtemp()
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db
import ft_nacharbeiten as N

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

h = tempfile.mkdtemp()
merk = (db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL, db.NACH_DATUM_UMBENENNEN)
try:
    db.PROTOKOLL_WURZEL = os.path.join(h, "protokolle")
    db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL, db.NACH_DATUM_UMBENENNEN = True, "", False
    w = os.path.join(h, "Bilder"); v = os.path.join(w, db.VIDEO_ORDNER); os.makedirs(v)
    def datei(ordner, name, inhalt):
        with open(os.path.join(ordner, name), "wb") as f:
            f.write(inhalt)
    datei(w, "gleich.mp4", b"A" * 5000); datei(v, "gleich.mp4", b"A" * 5000)
    datei(w, "anders.mp4", b"B" * 5000); datei(v, "anders.mp4", b"C" * 5000)
    datei(w, "neu.mp4", b"D" * 100)
    print("1) Plan")
    zeilen = db.erstelle_plan(w)
    plan = {z["Alt"]: z["Neu"] for z in zeilen}
    check("gleiches Video im Videos-Ordner: wird nicht verschoben", "gleich.mp4" not in plan, plan)
    check("anderes Video gleichen Namens: bekommt wie bisher „_1“",
          plan.get("anders.mp4") == os.path.join(db.VIDEO_ORDNER, "anders_1.mp4"), plan)
    check("neues Video: wird verschoben", plan.get("neu.mp4") == os.path.join(db.VIDEO_ORDNER, "neu.mp4"), plan)
    uebrig = [z for z in db.LETZTE_UEBRIG if z["Datei"] == "gleich.mp4"]
    check("... steht als Duplikat mit Fundort in der Liste", len(uebrig) == 1 and uebrig[0]["Art"] == "duplikat"
          and uebrig[0]["Grund"] == "Duplikat: identisch mit " + os.path.join(db.VIDEO_ORDNER, "gleich.mp4"), uebrig)
    check("Liste „Nicht_umbenannt.csv“ geschrieben (auch ohne Umbenennen nach Datum)", os.path.isfile(db.uebrig_datei(w)))
    print("2) Nacharbeiten")
    e = [x for x in N.lade_eintraege(w) if x["datei"] == "gleich.mp4"]
    check("Eintrag in der Gruppe Duplikate, Gegenstück im Videos-Ordner", len(e) == 1 and e[0]["gruppe"] == "duplikat"
          and os.path.normcase(e[0].get("original") or "") == os.path.normcase(os.path.join(v, "gleich.mp4")), e)
    print("3) Plan ohne Duplikat: keine alte Liste bleibt stehen")
    os.remove(os.path.join(w, "gleich.mp4"))
    db.erstelle_plan(w)
    check("Liste entfernt", not os.path.isfile(db.uebrig_datei(w)) and not db.LETZTE_UEBRIG)
    print("4) Texte und Aufräumen")
    for l in ("de", "en", "es"):
        with open(os.path.join(paket, "sprachen", l, "dateinamen_bereinigen.json"), encoding="utf-8-sig") as f:
            check(f"{l}: Text „verschoben“ vorhanden", bool(json.load(f)["uebrig"].get("verschoben")))
    q = lambda n: open(os.path.join(paket, n), encoding="utf-8").read()
    # Schritt 504: ft_exiftool braucht ft_zahlen wieder (Junctions auslassen) - dann muss es auch genutzt werden
    fx = q("ft_exiftool.py")
    check("ungenutzte Importe entfernt", ("\nimport ft_zahlen" not in fx or "ft_zahlen." in fx)
          and "import ft_einstellungen as E" not in q("ft_verzeichnis.py") and "\nimport gui_dialoge" not in q("gui_seite_pruefen.py"))
finally:
    db.PROTOKOLL_WURZEL, db.VIDEOS_VERSCHIEBEN, db.VIDEO_ZIEL, db.NACH_DATUM_UMBENENNEN = merk
    shutil.rmtree(h, ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
