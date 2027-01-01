# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 560: Seite „Inhaltsverzeichnis“ (unter „Alben“) - erstellen je Unterordner oder eine Datei für alles, vorhandene
# öffnen, aktualisieren, löschen (nur HTML-Dateien); Seitenleiste rückt bei wenig Höhe zusammen.
import os, sys, gc, json, time, tempfile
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


print("1) Logik")
o = anlegen("a.jpg", "Eins/b.jpg", "Eins/c.jpg", "Zwei/Tief/d.jpg")
st = V.verzeichnis_stand(o)
check("Stand: 4 Fotos in 3 Ordnern, noch keine Dateien", (st["fotos"], st["ordner"], st["dateien"]) == (4, 3, []), st)
e = V.verzeichnisse_erstellen([(o, "start", True)], o)
check("je Unterordner: 3 Dateien, keine im Ordner ohne Fotos", e["anzahl"] == 3 and da(o, ".", "Eins", "Zwei/Tief", "Zwei") == [True, True, True, False], e)
st = V.verzeichnis_stand(o)
check("Liste: Startseite zuerst, mit Art und Fotozahl", [(d["rel"].replace("\\", "/"), d["art"], d["fotos"], d["bilder"]) for d in st["dateien"]]
      == [(".", "start", 4, True), ("Eins", "ordner", 2, True), ("Zwei/Tief", "ordner", 1, True)], st)
check("Startseite: Unterordner oben mit Links", f'href="Zwei/Tief/{NAME}"' in html(o) and html(o).index("Unterordner") < html(o).index("Zusammenfassung"))
e = V.verzeichnisse_erstellen([(os.path.join(o, "Zwei", "Tief"), "ordner", False)], o)
check("einzeln aktualisiert: Link zur Startseite bleibt, ohne Bilder wie gewünscht", f'href="../../{NAME}"' in html(o, "Zwei", "Tief")
      and "data:image" not in html(o, "Zwei", "Tief"))
check("kein Link über den obersten Ordner hinaus", V.link_zur_startseite(o, o) == "" and V.link_zur_startseite(os.path.join(o, "Eins"), os.path.join(o, "Eins")) == "")
a = V.auftraege_aktualisieren(V.verzeichnis_stand(o)["dateien"])
check("Startseite markiert: Unterordner nicht doppelt", a == [(os.path.abspath(o), "start", True)], a)
grenze, V.ALLES_BILDER_HOECHSTENS = V.ALLES_BILDER_HOECHSTENS, 3
e = V.verzeichnisse_erstellen([(o, "alles", True)], o)
check("eine Datei für alles über der Grenze: ohne Vorschaubilder, gemeldet", e["ohne_bilder"] and e["anzahl"] == 1 and "data:image" not in html(o))
V.ALLES_BILDER_HOECHSTENS = grenze
e = V.verzeichnisse_erstellen([(o, "alles", True)], o)
check("… darunter mit", not e["ohne_bilder"] and "data:image" in html(o) and V.verzeichnis_kennung(os.path.join(o, NAME))["art"] == "alles")
alt = html(o).replace(html(o)[html(o).index('<meta name="fotiqueta"'):html(o).index("\n", html(o).index('<meta name="fotiqueta"'))], "").replace("<b>4</b>", "<b>13.544</b>", 1)
with open(os.path.join(o, NAME), "w", encoding="utf-8") as f:
    f.write(alt)
k = V.verzeichnis_kennung(os.path.join(o, NAME))
check("Datei vom früheren großen Lauf: Fotozahl gelesen, gilt als „ältere Fassung“", k == {"art": "", "fotos": 13544, "bilder": False}, k)
check("… wird als eine Datei für alles aktualisiert", V.auftraege_aktualisieren([dict(k, pfad=os.path.join(o, NAME))]) == [(o, "alles", False)])
check("Stoppen: None", V.verzeichnisse_erstellen([(o, "start", True)], o, abbruch=lambda: True) is None)
leer = tempfile.mkdtemp()
check("Ordner ohne Fotos: gemeldet, keine Datei", V.verzeichnisse_erstellen([(leer, "start", True)], leer)["fehler"] and not da(leer, ".")[0])
N = M.get("ft_nacharbeiten") or __import__("ft_nacharbeiten")
echt_online, N._nur_online = N._nur_online, lambda s: True
e = V.verzeichnisse_erstellen([(o, "alles", False)], o)
N._nur_online = echt_online
check("nur in der Cloud: nicht heruntergeladen, gezählt", e["cloud"] == 4 and e["fotos"] == 0, e)

print("2) Seite")
oeffnet, S_.oeffne = [], lambda p: oeffnet.append(p)
S_.finde_exiftool = lambda *a, **k: ("exiftool", "13")
o = anlegen("a.jpg", "Eins/b.jpg", "Zwei/c.jpg")
app.vars["BILD_ORDNER"].set(o)
warte(0.3)
app.zeige_seite("verzeichnis")
fertig()
check("Menü: nach „Alben“, mit Symbol", list(app.nav).index("verzeichnis") == list(app.nav).index("alben") + 1 and app.nav["verzeichnis"][1].cget("text"))
check("Umfang: Fotos, Ordner, Größe", "3 Fotos" in app.vz_umfang.cget("text") and "3 Ordner" in app.vz_umfang.cget("text"), app.vz_umfang.cget("text"))
kn = app.vz_listen_knoepfe
check("noch nichts da: Knöpfe der Liste grau, „Erstellen“ frei", not any(x.aktiv for x in kn.values()) and app.vz_erstellen_knopf.aktiv)
app.vz_erstellen()
fertig()
check("Erstellen: je Ordner eine Datei, Startseite geöffnet", da(o, ".", "Eins", "Zwei") == [True] * 3 and oeffnet == [os.path.join(os.path.abspath(o), NAME)], oeffnet)
check("Liste gefüllt", len(app.vz_baum.get_children()) == 3 and "Startseite" in str(app.vz_baum.item(app.vz_baum.get_children()[0], "values")))
check("nichts markiert: Öffnen und Aktualisieren grau, Löschen frei", [kn[x].aktiv for x in ("oeffnen", "aktualisieren", "loeschen")] == [False, False, True])
app.vz_baum.selection_set(app.vz_baum.get_children()[1]); warte(0.2)
check("eine markiert: alle frei", all(x.aktiv for x in kn.values()))
os.utime(os.path.join(o, "Eins", NAME), (1, 1))
Image.new("RGB", (61, 41), "red").save(os.path.join(o, "Eins", "b.jpg"))          # Schritt 561: nur Geändertes wird neu geschrieben
app.vz_aktualisieren()
fertig()
check("Aktualisieren: nur die markierte neu, Markierung bleibt", os.path.getmtime(os.path.join(o, "Eins", NAME)) > 1000 and len(app.vz_baum.selection()) == 1)
weg, gefragt, frage_echt = [], [], D.rueckfrage


def papierkorb(p):
    weg.append(p)
    os.remove(p)


papierkorb_echt, db.in_papierkorb = db.in_papierkorb, papierkorb
D.rueckfrage = lambda *a, **k: gefragt.append((a[1], str(a[2]))) or False
app.vz_loeschen(); warte(0.3)
check("Löschen fragt; Abbrechen löscht nichts", len(gefragt) == 1 and "1 HTML-Datei" in gefragt[0][0] and not weg)
check("… und sagt, was bleibt", "Ordner, Fotos und Tags bleiben" in gefragt[0][1], gefragt)
D.rueckfrage = lambda *a, **k: gefragt.append((a[1], "")) or True
app.vz_loeschen()
fertig()
check("nur die markierte HTML-Datei weg", weg == [os.path.join(os.path.abspath(o), "Eins", NAME)] and da(o, ".", "Eins", "Zwei") == [True, False, True], weg)
app.vz_baum.selection_set(()); warte(0.2)
app.vz_loeschen()
fertig()
D.rueckfrage = frage_echt
check("ohne Markierung alle; Fotos und Ordner bleiben", "2 HTML-Dateien" in gefragt[-1][0] and da(o, ".", "Zwei") == [False, False]
      and all(os.path.isfile(os.path.join(o, *n.split("/"))) for n in ("a.jpg", "Eins/b.jpg", "Zwei/c.jpg")), gefragt)
anderer = anlegen("x.jpg")
app.vz_ordner_setzen(anderer); fertig()
check("anderer Ordner: Bilderordner bleibt, „Zurück“ zu sehen", app.vz_stand["fotos"] == 1 and app.vars["BILD_ORDNER"].get() == o and app.vz_zurueck_knopf.winfo_manager())
app.vz_ordner_setzen(""); fertig()
check("zurück zum Bilderordner", app.vz_ordner() == o and not app.vz_zurueck_knopf.winfo_manager())
grenze, V.ALLES_BILDER_HOECHSTENS = V.ALLES_BILDER_HOECHSTENS, 2
app.vz_art.set("alles"); warte(0.2)
check("„Eine Datei für alles“ mit zu vielen Fotos: Häkchen grau, mit Grund", app.vz_bilder_haken.instate(["disabled"]) and "2 Fotos" in app.vz_bilder_grund.cget("text"))
V.ALLES_BILDER_HOECHSTENS = grenze
gemerkt = M["ft_verknuepfung"].lies_merker(app.fenster_merker()).get("verzeichnis")
check("die Wahl wird gemerkt", gemerkt == {"art": "alles", "bilder": True}, gemerkt)
app.zeige_seite("tageditor"); root.update()
check("„Tags bearbeiten“ nennt das Inhaltsverzeichnis", any("Inhaltsverzeichnis erstellen" in str(w.cget("text")) for w in
      (lambda f: f(f, app.ansichten["tageditor"]))(lambda f, w: [w] + [x for c in w.winfo_children() for x in f(f, c)]) if "text" in w.keys()))

print("2b) Papierkorb: Windows verweigert den Zugriff (Code 120)")
p = os.path.join(o, "a.jpg")
echt_name, echt_einmal, os.name = os.name, db._papierkorb_einmal, "nt"
db.in_papierkorb = papierkorb_echt
try:
    versuche = []
    db._papierkorb_einmal = lambda x: (versuche.append(os.stat(x).st_mode & 0o200), (120, False))[1]
    meldung = ""
    os.chmod(p, 0o444)
    try:
        db.in_papierkorb(p)
    except OSError as e:
        meldung = str(e)
    check("schreibgeschützt: zweiter Versuch ohne Schreibschutz, danach wie vorher", len(versuche) == 2 and not versuche[0] and versuche[1]
          and not os.stat(p).st_mode & 0o200, versuche)
    check("der Grund steht in Worten da", "gesperrt" in meldung and "Entf" in meldung and "120" in meldung, meldung)
    os.chmod(p, 0o644)
    versuche.clear()
    try:
        db.in_papierkorb(p)
    except OSError:
        pass
    check("nicht schreibgeschützt: nur ein Versuch", len(versuche) == 1, versuche)
finally:
    os.name, db._papierkorb_einmal = echt_name, echt_einmal

print("3) Seitenleiste bei wenig Höhe")
_, sl, _u = app.nav_leiste
app.nav_hoehe_anpassen(2000); normal = app.nav_bedarf(0); root.update_idletasks()
check("genug Höhe: normale Abstände, Bedarf richtig gerechnet", app.nav_enge == 0 and sl.winfo_reqheight() == normal, (sl.winfo_reqheight(), normal))
app.nav_hoehe_anpassen(normal - 1); root.update_idletasks()
check("zu wenig: enger, passt", app.nav_enge == 1 and sl.winfo_reqheight() <= normal - 1, (normal, sl.winfo_reqheight()))
app.nav_hoehe_anpassen(normal); root.update_idletasks()
check("wieder genug: wie vorher", app.nav_enge == 0 and sl.winfo_reqheight() == normal, (normal, sl.winfo_reqheight()))
root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
