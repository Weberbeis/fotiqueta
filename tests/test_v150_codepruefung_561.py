# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 561: acht Funde der Code-Prüfung zur Seite „Inhaltsverzeichnis“ und der neue Dateiname mit „_“ vorne.
import os, sys, gc, json, time, tempfile, threading
import tkinter as tk
from tkinter import ttk
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
gc.disable()
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


import Fotiqueta_kern as ft
M = sys.modules
TE = M["ft_tageditor"]


def lies(pfade, abbruch=None, fortschritt=None, **k):
    if abbruch and abbruch():
        raise M["ft_exiftool"].ExifToolAbgebrochen("Stopp")
    if fortschritt:
        fortschritt(len(pfade), len(pfade), {})
    return {p: TE.editor_info({"SourceFile": p}) for p in pfade}


TE.editor_lies_dateien = lies
root = tk.Tk(); root.attributes("-alpha", 0.0)
_init = tk.Toplevel.__init__


def unsichtbar(self, *a, **k):
    _init(self, *a, **k)
    self.attributes("-alpha", 0.0)


tk.Toplevel.__init__ = unsichtbar
import Fotiqueta as gui
app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
root.update()

from PIL import Image
V, D, S_, SV = M["ft_verzeichnis"], M["gui_dialoge"], M["gui_system"], M["gui_seite_verzeichnis"]
db = M["dateinamen_bereinigen"]
NAME = V.VERZEICHNIS_DATEI


def warte(s):
    ende = time.time() + s
    while time.time() < ende:
        root.update(); time.sleep(0.02)


def fertig():
    warte(0.3)
    ende = time.time() + 30
    while (app.lauf.laeuft() or getattr(app, "nach_ende", None) or app.vz_stand is None) and time.time() < ende:
        warte(0.1)
    warte(0.5)


def anlegen(*namen):
    o = tempfile.mkdtemp()
    for n in namen:
        p = os.path.join(o, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        Image.new("RGB", (60, 40), "blue").save(p)
    return o


def html(*teile):
    with open(os.path.join(*teile, NAME), encoding="utf-8") as f:
        return f.read()


def da(o, *ordner):
    return [os.path.isfile(os.path.join(o, *u.split("/"), NAME)) for u in ordner]



J, ALT = os.path.join, V.VERZEICHNIS_DATEI_ALT
oeffnet, S_.oeffne = [], lambda p: oeffnet.append(p)
S_.finde_exiftool = lambda *a, **k: ("exiftool", "13")
MB, meldungen = SV.messagebox, []
MB.showwarning = lambda t, x, **k: meldungen.append(x)
MB.showerror = lambda t, x, **k: meldungen.append("FEHLER " + x)

print("1) Name mit „_“ vorne")
check("neuer Name; beide Namen gelten als Fotiqueta-Datei", NAME == "_Fotiqueta_Inhaltsverzeichnis.html" and ALT == NAME[1:]
      and db.fotiqueta_art(NAME) == db.fotiqueta_art(ALT) == "verzeichnis" and {NAME.lower(), ALT.lower()} == db.VERZEICHNIS_NAMEN)
o = anlegen("a.jpg", "Eins/b.jpg")
V.verzeichnisse_erstellen([(o, "start", False)], o)
for u in (".", "Eins"):
    os.replace(J(o, u, NAME), J(o, u, ALT))
st = V.verzeichnis_stand(o)["dateien"]
check("alte Namen stehen in der Liste", [(d["rel"], d["art"], os.path.basename(d["pfad"])) for d in st] == [(".", "start", ALT), ("Eins", "ordner", ALT)], st)
check("„Inhalt“ öffnet auch die alte Datei", V.vorhandenes_verzeichnis(o) == J(os.path.abspath(o), ALT) and V.vorhandenes_verzeichnis(J(o, "nix")) == "")
V.verzeichnisse_erstellen(V.auftraege_aktualisieren(st[1:]), o)
check("Aktualisieren ersetzt die alte durch die neue; Link zur (alten) Startseite stimmt", sorted(os.listdir(J(o, "Eins"))) == [NAME, "b.jpg"]
      and f'href="../{ALT}"' in html(o, "Eins"), os.listdir(J(o, "Eins")))
open(J(o, "Eins", ALT), "w").close()
check("beide Namen in einem Ordner: ein Auftrag", len(V.auftraege_aktualisieren(V.verzeichnis_stand(o)["dateien"][1:])) == 1)
V.verzeichnisse_erstellen([(o, "start", False)], o)
check("neu erstellt: keine alte Datei übrig, Links mit neuem Namen", not [n for _, _, fs in os.walk(o) for n in fs if n == ALT]
      and f'href="Eins/{NAME}"' in html(o) and f'href="../{NAME}"' in html(o, "Eins"))

print("2) Leere Ordner: ein Inhaltsverzeichnis zählt nicht als Inhalt")
NB = __import__("ft_nacharbeiten")
o = anlegen("a.jpg", "Leer/b.jpg", "Voll/c.jpg", "2026/11/05/d.jpg")
V.verzeichnisse_erstellen([(o, "start", False)], o)
check("„Ordner löschen“: nichts anderes darin", NB.ordner_andere_dateien(J(o, "Leer"), [{"pfad": J(o, "Leer", "b.jpg")}]) == [])
os.remove(J(o, "Leer", "b.jpg"))
plan = [{"Ordner": o, "Alt": J("2026", "11", "05", "d.jpg"), "Neu": J("2026", "11", "d.jpg")}]
check("im Plan: der leere und der durch den Plan geleerte Ordner", sorted(db.plane_leere_ordner(o, plan)) == [J("2026", "11", "05"), "Leer"],
      db.plane_leere_ordner(o, plan))
weg, nicht = db.loesche_leere_ordner(o, ["Leer", "Voll"])
check("gelöscht wird nur der leere", [os.path.basename(p) for p in weg] == ["Leer"] and os.path.isfile(J(o, "Voll", "c.jpg")) and os.path.isfile(J(o, "Voll", NAME)), (weg, nicht))
os.remove(J(o, "2026", "11", "05", "d.jpg"))
db.entferne_leere_ordner(J(o, "2026", "11", "05"), o, nur_datum=True)
check("Datumsordner nach dem Verschieben: weg", not os.path.exists(J(o, "2026")), os.listdir(o))
os.makedirs(J(o, "2025", "01")); open(J(o, "2025", "01", NAME), "w").close(); open(J(o, "2025", "01", "Notiz.txt"), "w").close()
db.entferne_leere_ordner(J(o, "2025", "01"), o, nur_datum=True)
check("mit anderem Inhalt bleibt alles", sorted(os.listdir(J(o, "2025", "01"))) == ["Notiz.txt", NAME])

print("3) Startseite gesperrt")
o = anlegen("a.jpg", "Eins/b.jpg", "Zwei/c.jpg")
echt = V.verzeichnis_schreiben


def gesperrt(daten, **k):
    if k.get("unterseiten") is not None:
        raise PermissionError(13, "Zugriff verweigert")
    return echt(daten, **k)


V.verzeichnis_schreiben = gesperrt
e = V.verzeichnisse_erstellen([(o, "start", True)], o)
check("die übrigen zählen", e["anzahl"] == 2 and e["bytes"] > 0 and e["pfade"] == [] and e["fehler"][0][0] == os.path.abspath(o), e)
app.vars["BILD_ORDNER"].set(o); warte(0.8); app.zeige_seite("verzeichnis"); fertig()
app.vz_erstellen(); fertig()
V.verzeichnis_schreiben = echt
check("Meldung nennt den Grund in Worten, nichts wird geöffnet", len(meldungen) == 1 and "gesperrt" in meldungen[0] and "Errno" not in meldungen[0]
      and not oeffnet, (meldungen, oeffnet))
check("Ergebniszeile: 2 Dateien", "2 Dateien waren schon aktuell" in app.fortschritt_text.cget("text"), app.fortschritt_text.cget("text"))

print("4) Lesen scheitert: verständliche Meldung")
meldungen.clear()


def kaputt(*a, **k):
    raise RuntimeError("ExifTool antwortet nicht")


TE.editor_lies_dateien = kaputt
app.vz_erstellen(); fertig()
TE.editor_lies_dateien = lies
log = app.ausgaben["verzeichnis"].get("1.0", "end")
check("Meldung und Protokoll ohne Python-Text", len(meldungen) == 1 and meldungen[0].startswith("FEHLER ") and "ExifTool antwortet nicht" in meldungen[0]
      and "Traceback" not in log and "ExifTool antwortet nicht" in log and "0/1" not in log, (meldungen, log))

print("5) Seite geöffnet, während etwas anderes läuft")
halt = threading.Event()
app.zeige_seite("bereinigen")
app._starte_aufgabe(lambda: halt.wait(20), "Test")
warte(0.3)
app.zeige_seite("verzeichnis"); warte(1.2)
check("Zahlen und Liste kommen trotzdem, „Erstellen“ grau", "3 Fotos" in app.vz_umfang.cget("text") and not app.vz_erstellen_knopf.aktiv, app.vz_umfang.cget("text"))
halt.set(); fertig()
check("danach „Erstellen“ wieder frei", app.vz_erstellen_knopf.aktiv)

print("6) Bilderordner von Hand tippen")
gesucht, echt_stand = [], V.verzeichnis_stand
V.verzeichnis_stand = lambda ordner, **k: gesucht.append(ordner) or echt_stand(ordner, **k)
for i in range(1, len(o) + 1):
    app.vars["BILD_ORDNER"].set(o[:i]); warte(0.02)
warte(1.2)
V.verzeichnis_stand = echt_stand
check("nur eine Suche, im fertigen Ordner", gesucht == [o], gesucht)
try:
    V.verzeichnis_stand(o, abbruch=lambda: True)
    check("überholte Suche hört auf", False)
except M["ft_exiftool"].ExifToolAbgebrochen:
    check("überholte Suche hört auf", True)

langsam = threading.Event()
V.verzeichnis_stand = lambda ordner, **k: langsam.wait(5) and {"fotos": 99, "ordner": 9, "dateien": []}
app.vz_suchen(); warte(0.2)
app.zeige_seite("alben"); app.vars["BILD_ORDNER"].set(anlegen("x.jpg")); warte(0.2)
langsam.set(); warte(0.6)
V.verzeichnis_stand = echt_stand
check("Ergebnis des vorigen Ordners wird verworfen", app.vz_stand is None, app.vz_stand)
app.vars["BILD_ORDNER"].set(o); app.zeige_seite("verzeichnis"); warte(0.8); fertig()

print("7) Nur in der Cloud")
import builtins
V.verzeichnisse_erstellen([(o, "start", False)], o)
online, N = [], M.get("ft_nacharbeiten") or NB
echt_online, echt_open = N._nur_online, builtins.open


def auf(p, *a, **k):
    if str(p).endswith(NAME):
        online.append(str(p))
    return echt_open(p, *a, **k)


N._nur_online, builtins.open = (lambda s: True), auf
try:
    st = V.verzeichnis_stand(o)["dateien"]
    check("Liste öffnet keine Datei (das lüde sie herunter)", not online and {d["art"] for d in st} == {"cloud"}, online)
    check("beim Aktualisieren wird nachgesehen", V.auftraege_aktualisieren(st) == [(os.path.abspath(o), "start", False)] and online)
finally:
    N._nur_online, builtins.open = echt_online, echt_open

print("8) Stoppen auch ohne Vorschaubilder; Datum je Sprache; Tag-Editor behält den Link")
infos = lies([J(o, n) for n in ("a.jpg", J("Eins", "b.jpg"), J("Zwei", "c.jpg"))])
check("Stoppen wirkt beim Schreiben", V.verzeichnisse_schreiben(infos, o, abbruch=lambda: True, mit_vorschau=False) is None)
SP = M["ft_sprache"]
SP.SPRACHE = "en"
app.vz_zeigen(); app.vz_suchen(); fertig()
zeit = app.vz_baum.item(app.vz_baum.get_children()[0], "values")[3]
SP.SPRACHE = "de"
check("englisch: 31/12/2026 statt 31.12.2026", zeit.count("/") == 2 and "." not in zeit, zeit)
ft.BILD_ORDNER = o
te = gui.TagEditorFenster(app, J(o, "Eins"))
warte(1.5)
echt_wahl, D.waehle_knopf = D.waehle_knopf, lambda *a, **k: "mit"
te.verzeichnis_erstellen(); warte(1.5)
D.waehle_knopf = echt_wahl
check("Tag-Editor im Unterordner: Link zur Startseite bleibt", f'href="../{NAME}"' in html(o, "Eins") and "data:image" in html(o, "Eins"))
check("kein Suchen über den Bilderordner hinaus", V.link_zur_startseite(o, J(o, "Eins")) == "")
te.geschlossen = True
te.fenster.destroy()

print("9) Nur schreiben, was sich geändert hat")
o = anlegen("a.jpg", "Eins/b.jpg", "Zwei/c.jpg")
stand = lambda: {u: open(J(o, u, NAME), "rb").read() for u in (".", "Eins", "Zwei")}
neu = lambda bilder=True: (lambda e: (e["anzahl"], e["unveraendert"]))(V.verzeichnisse_erstellen([(o, "start", bilder)], o))
check("erstes Mal: alle", neu() == (3, 0))
vorher, gerechnet, echt_bild = stand(), [], M["ft_uebersicht"].vorschau_mit_grund
M["ft_uebersicht"].vorschau_mit_grund = lambda p, *a: gerechnet.append(p) or echt_bild(p, *a)
check("noch einmal: nichts neu geschrieben, keine Vorschaubilder gerechnet", neu() == (0, 3) and stand() == vorher and not gerechnet, gerechnet)
Image.new("RGB", (300, 200), "red").save(J(o, "Eins", "b.jpg"))
check("ein Foto bearbeitet: nur sein Ordner (die Startseite zeigt es nicht)", neu() == (1, 2)
      and stand()["Zwei"] == vorher["Zwei"] and stand()["Eins"] != vorher["Eins"], gerechnet)
echt_info = TE.editor_info
TE.editor_info = lambda meta: dict(echt_info(meta), beschreibung="Neu") if meta["SourceFile"].endswith("c.jpg") else echt_info(meta)
check("Beschreibung geändert: Ordner und Startseite", neu() == (2, 1) and "Neu" in html(o, "Zwei"))
TE.editor_info = echt_info
check("andere Art (ohne Bilder): alle neu", neu(False) == (3, 0) and neu(False) == (0, 3))
M["ft_uebersicht"].vorschau_mit_grund = lambda p, *a: ("", True) if p.endswith("c.jpg") else echt_bild(p, *a)
neu()
M["ft_uebersicht"].vorschau_mit_grund = echt_bild
check("Vorschaubild fehlte (Foto gerade gesperrt): beim nächsten Mal nachgeholt", neu() == (1, 2) and "data:image" in html(o, "Zwei"))
SP.SPRACHE = "es"
check("andere Sprache: alle neu", neu() == (3, 0))
SP.SPRACHE = "de"
neu()
app.vars["BILD_ORDNER"].set(o); warte(0.8); fertig()
app.vz_art.set("start"); app.vz_bilder.set(True); oeffnet.clear()
app.vz_erstellen(); fertig()
check("Seite: „3 Dateien waren schon aktuell“, Startseite öffnet sich trotzdem", "3 Dateien waren schon aktuell" in app.fortschritt_text.cget("text")
      and oeffnet == [J(os.path.abspath(o), NAME)], (app.fortschritt_text.cget("text"), oeffnet))
root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
