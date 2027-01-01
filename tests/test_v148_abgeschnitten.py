# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 558: im Tag-Editor (Startgröße) ist über und unter den Bildern nichts abgeschnitten, in jeder Sprache; „Gesichter
# zuordnen“: der Text rechts bricht nach dem wirklichen Platz um.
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
TE.editor_lies_dateien = lambda pfade, abbruch=None, fortschritt=None, **k: {p: TE.editor_info({"SourceFile": p}) for p in pfade}
root = tk.Tk(); root.attributes("-alpha", 0.0)
_init = tk.Toplevel.__init__


def unsichtbar(self, *a, **k):
    _init(self, *a, **k)
    self.attributes("-alpha", 0.0)


tk.Toplevel.__init__ = unsichtbar
import Fotiqueta as gui
app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
root.update()
ordner = tempfile.mkdtemp()
with open(os.path.join(ordner, "a.jpg"), "wb") as f:
    f.write(b"\xff\xd8\xff\xda" + b"A" * 50 + b"\xff\xd9")


def warte(s):
    ende = time.time() + s
    while time.time() < ende:
        root.update(); time.sleep(0.02)


print("1) Tag-Editor in der Startgröße")
te = gui.TagEditorFenster(app, ordner)
warte(1.5)
for sp in ("de", "en", "es"):
    with open(os.path.join(paket, "sprachen", sp, "tageditor.json"), encoding="utf-8") as d:
        t = json.load(d)
    kopf, markieren = te.kopf_zeilen
    haken = [w for w in kopf.winfo_children() if isinstance(w, ttk.Checkbutton)]
    groessen = [w for w in kopf.winfo_children() if isinstance(w, ttk.Radiobutton)]      # Groß, Mittel, Klein
    knoepfe = list(markieren.winfo_children())
    for w, text in zip(haken + groessen + knoepfe, [t["mit_unter"]] + [t["groessen"][s] for s in ("gross", "mittel", "klein")]
                       + [t["alle_markieren"], t["auswahl_aufheben"]]):
        w.configure(text=text)
    te.l_tasten.configure(text=t["tasten_mitte"])
    warte(0.3)
    zu_schmal = [(str(w.cget("text")), w.winfo_width(), w.winfo_reqwidth()) for w in haken + groessen + knoepfe + [te.l_tasten]
                 if w.winfo_width() < w.winfo_reqwidth() or not w.winfo_ismapped()]
    check(f"{sp}: Unterordner, Bildgröße, Markieren und Hinweiszeile ganz zu sehen", len(haken) == 1 and len(groessen) == 3
          and len(knoepfe) == 2 and not zu_schmal, zu_schmal)
    check(f"{sp}: Hinweiszeile auch in der Höhe ganz", te.l_tasten.winfo_height() >= te.l_tasten.winfo_reqheight(),
          (te.l_tasten.winfo_height(), te.l_tasten.winfo_reqheight()))
    check(f"{sp}: Hinweiszeile kurz genug für eine Zeile", len(t["tasten_mitte"]) <= 95, len(t["tasten_mitte"]))
check("rechts: „Fotos in der Mitte anklicken …“ ganz zu sehen", te.vorschau_text.winfo_width() >= te.vorschau_text.winfo_reqwidth()
      and te.vorschau_text.winfo_reqwidth() <= te.bereiche[2].winfo_width() - 20, (te.vorschau_text.winfo_reqwidth(), te.bereiche[2].winfo_width()))
te.geschlossen = True
te.fenster.destroy()

print("1b) Schritt 560: Inhaltsverzeichnis mit Unterordnern - Rückfrage, Dateien je Ordner")
from PIL import Image
G_D, G_S = M["gui_dialoge"], M["gui_system"]
haupt = tempfile.mkdtemp()
for n in ("a.jpg", "Eins/b.jpg", "Zwei/c.jpg"):
    os.makedirs(os.path.dirname(os.path.join(haupt, n)), exist_ok=True)
    Image.new("RGB", (60, 40), "blue").save(os.path.join(haupt, n))
te = gui.TagEditorFenster(app, haupt)
te.mit_unter.set(True); te.unter_umschalten()
warte(2)
gefragt, geoeffnet, wahl_echt, oeffne_echt = [], [], G_D.waehle_knopf, G_S.oeffne
G_S.oeffne = lambda p: geoeffnet.append(p)
name = "_Fotiqueta_Inhaltsverzeichnis.html"
wo = [os.path.join(haupt, o, name) for o in ("", "Eins", "Zwei")]
try:
    G_D.waehle_knopf = lambda *a, **k: gefragt.append(k["abschnitte"]) or "ohne"
    te.verzeichnis_erstellen()
    warte(1.5)
    check("ohne Vorschaubilder: eine Datei hier", [os.path.isfile(p) for p in wo] == [True, False, False]
          and geoeffnet == [os.path.abspath(wo[0])], geoeffnet)
    text = " ".join(str(t) for _, t in gefragt[0])
    check("Rückfrage nennt 3 Dateien und die Startseite", "3 Dateien" in text and "Startseite" in text, text)
    G_D.waehle_knopf = lambda *a, **k: "mit"
    te.verzeichnis_erstellen()
    warte(2)
    check("mit Vorschaubildern: je Ordner eine Datei, die Startseite öffnet sich", all(os.path.isfile(p) for p in wo)
          and len(geoeffnet) == 2 and geoeffnet[1] == os.path.abspath(wo[0]), geoeffnet)
    check("Status nennt die Zahl der Dateien", "3 Dateien" in te.status.cget("text"), te.status.cget("text"))
finally:
    G_D.waehle_knopf, G_S.oeffne = wahl_echt, oeffne_echt
te.geschlossen = True
te.fenster.destroy()

print("2) Gesichter zuordnen: Umbruch rechts")
G = M["gui_gesichter"]
w = object.__new__(G.GesichterFenster)
w.l_foto, w.l_vorschlag = ttk.Label(root), ttk.Label(root, text="Kein Vorschlag (am ähnlichsten: Clara -0,12, zu unsicher) " * 2)
for breite in (430, 300, 600):
    w.umbruch_rechts(breite)
    root.update_idletasks()
    check(f"{breite} px: Text nicht breiter als der Platz", w.l_vorschlag.winfo_reqwidth() <= breite, w.l_vorschlag.winfo_reqwidth())
root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
