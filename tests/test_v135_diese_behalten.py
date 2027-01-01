# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 528 (Nutzer 28.12.2026: „Wenn ich lieber ‚Urlaub_IMG_2041.jpg‘ behalten will, weil ich es so benannt habe?“):
# „Diese behalten …“ unter beiden Vorschauen, „Duplikat behalten, Original löschen …“ im Rechtsklick-Menü.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, time, shutil, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db
import ft_nacharbeiten as N

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

J = os.path.join
def datei(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

basis = tempfile.mkdtemp()
try:
    import gc, importlib.util, tkinter as tk
    gc.disable()                                              # Schritt 425
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    sys.exit(0)
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
NM, DBM = sys.modules["ft_nacharbeiten"], sys.modules["dateinamen_bereinigen"]
DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()
m, antwort = [], [True]
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, _n=n, **k: m.append((_n, a[1])))
gui.messagebox.askyesno = lambda *a, **k: (m.append(("FRAGE", a[1])), antwort[0])[1]
DBM.in_papierkorb = os.remove
pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)

def oeffne(name, dateien):
    w = J(basis, name)
    for p, inhalt in dateien.items():
        datei(J(w, *p.split("/")), inhalt)
    with contextlib.redirect_stdout(io.StringIO()):
        NM.suche_duplikate(w, ueber_ordner=True)
    app.vars["BILD_ORDNER"].set(w)
    nf = app.nacharbeiten_oeffnen(); nf.neu_laden(w); nf.fenster.update()
    m.clear()
    return w, nf
def waehle(nf, *namen):
    nf.baum.selection_set([i for i, e in nf.nach_id.items() if e["pfad"].replace(os.sep, "/").endswith(namen)]); nf.fenster.update()
def warte(nf):
    ende = time.time() + 30
    while getattr(nf, "_loescht", False) and time.time() < ende:
        nf.fenster.update(); time.sleep(0.03)
    nf.fenster.update()
sichtbar = lambda nf: [bool(b.winfo_manager()) for b in nf.behalten_knopf]

print("1) Eine Datei: das selbst benannte Foto behalten")
w, nf = oeffne("Eins", {"IMG_2041.jpg": b"A" * 700, "Urlaub_IMG_2041.jpg": b"A" * 700})
check("nichts gewählt: kein „Diese behalten“", sichtbar(nf) == [False, False])
waehle(nf, "Urlaub_IMG_2041.jpg")
check("Knopf unter beiden Vorschauen", sichtbar(nf) == [True, True])
antwort[0] = False; nf.behalten_knopf[0].invoke()
frage = m[-1][1]
check("Rückfrage zeigt, was bleibt und was wegkommt", "Bleibt: Urlaub_IMG_2041.jpg" in frage.replace("(Bilderordner)" + os.sep, "")
      and "Papierkorb: IMG_2041.jpg" in frage.replace("(Bilderordner)" + os.sep, ""), frage)
check("Abbrechen: beide noch da", sorted(os.listdir(w)) == ["IMG_2041.jpg", "Urlaub_IMG_2041.jpg"])
antwort[0] = True; nf.behalten_knopf[0].invoke(); nf.fenster.update()
check("links „Diese behalten“: Urlaub_… bleibt, das Original ist weg", os.listdir(w) == ["Urlaub_IMG_2041.jpg"], os.listdir(w))
check("danach nichts mehr offen, keine Fehlermeldung", not nf.eintraege and not any(x[0] == "showerror" for x in m), m)
listen = [n for n in os.listdir(DBM.ablage(w)) if n.startswith("Papierkorb_")]
inhalt = open(J(DBM.ablage(w), listen[0]), encoding="utf-8-sig").read() if listen else ""
check("Protokoll nennt das gelöschte Original und die behaltene Datei", ";IMG_2041.jpg;" in inhalt and "Urlaub_IMG_2041.jpg" in inhalt, inhalt)

print("2) Rechts „Diese behalten“ = wie bisher")
w, nf = oeffne("Zwei", {"a.jpg": b"B" * 700, "lang_a.jpg": b"B" * 700})
waehle(nf, "lang_a.jpg"); nf.behalten_knopf[1].invoke(); nf.fenster.update()
check("das Original bleibt", os.listdir(w) == ["a.jpg"], os.listdir(w))

print("3) Original mit mehreren Duplikaten")
w, nf = oeffne("Drei", {"a.jpg": b"C" * 700, "bb.jpg": b"C" * 700, "ccc.jpg": b"C" * 700})
waehle(nf, "ccc.jpg"); nf.behalten_knopf[0].invoke(); nf.fenster.update()
check("nur das Original ist weg", sorted(os.listdir(w)) == ["bb.jpg", "ccc.jpg"], os.listdir(w))
check("das zweite Duplikat bleibt in der Liste - jetzt gleich wie die behaltene Datei", [(e["datei"], os.path.basename(e["original"]))
      for e in nf.eintraege] == [("bb.jpg", "ccc.jpg")], nf.eintraege)
waehle(nf, "bb.jpg"); nf.behalten_knopf[1].invoke(); nf.fenster.update()
check("auch das lässt sich danach löschen, die behaltene Datei bleibt", os.listdir(w) == ["ccc.jpg"], os.listdir(w))
w, nf = oeffne("Vier", {"a.jpg": b"D" * 700, "bb.jpg": b"D" * 700, "ccc.jpg": b"D" * 700})
waehle(nf, "bb.jpg", "ccc.jpg"); nf.duplikate_behalten(nf.markierte()); warte(nf)
check("beide Duplikate markiert: beide bleiben, Original einmal gelöscht", sorted(os.listdir(w)) == ["bb.jpg", "ccc.jpg"]
      and not nf.eintraege, (os.listdir(w), nf.eintraege))

print("4) Ganzer Ordner")
dateien = {}
for i in range(4):
    dateien[f"Kamera/tief/IMG_{i}00{i}.jpg"] = dateien[f"Sortiert/Urlaub Kreta {i}.jpg"] = bytes([70 + i]) * 800
w, nf = oeffne("Fuenf", dateien)
ordner_id = next(i for i, k in nf.knoten.items() if k[1] and k[1].endswith("Sortiert"))
nf.baum.selection_set(ordner_id); nf.fenster.update()
check("Ordner: keine Knöpfe je Datei", sichtbar(nf) == [False, False])
punkt = next(p for p in nf.menue_punkte(ordner_id) if p and p[0] == "4 Duplikate behalten, Originale löschen …")
punkt[1](); warte(nf)
check("alle benannten Fotos bleiben, die Kamera-Namen sind weg", len(os.listdir(J(w, "Sortiert"))) == 4 and not os.path.exists(J(w, "Kamera")),
      os.listdir(w))
gruppe = nf.baum.get_children("")
check("nichts mehr offen", not gruppe)

print("5) Sicherheit")
w, nf = oeffne("Sechs", {"a.jpg": b"E" * 700, "lang_a.jpg": b"E" * 700})
waehle(nf, "lang_a.jpg")
datei(J(w, "lang_a.jpg"), b"anders")                          # Duplikat inzwischen bearbeitet
nf.behalten_knopf[0].invoke(); nf.fenster.update()
check("Dateien nicht mehr gleich: nichts gelöscht, Fehler gemeldet", sorted(os.listdir(w)) == ["a.jpg", "lang_a.jpg"]
      and m[-1][0] == "showerror", m[-1])
print("6) Beide behalten")
w, nf = oeffne("Sieben", {"a.jpg": b"G" * 700, "lang_a.jpg": b"G" * 700, "b.jpg": b"H" * 800, "lang_b.jpg": b"H" * 800})
mitte = lambda: bool(nf.beide_knopf.winfo_manager())
check("nichts gewählt: kein Knopf in der Mitte", not mitte())
waehle(nf, "lang_a.jpg")
check("bei einem Duplikat: „Beide behalten“ in der Mitte", mitte() and nf.beide_knopf.cget("text") == "Beide behalten")
nf.beide_knopf.invoke(); nf.fenster.update()
check("nichts gelöscht, keine Rückfrage", len(os.listdir(w)) == 4 and not m, (os.listdir(w), m))
check("das Paar ist abgehakt und nicht mehr in der Liste", [e["datei"] for e in nf.nach_id.values()] == ["lang_b.jpg"])
nf.neu_laden(w); nf.fenster.update()
check("bleibt nach „Neu einlesen“ abgehakt", [e["datei"] for e in nf.nach_id.values()] == ["lang_b.jpg"])
with contextlib.redirect_stdout(io.StringIO()):
    NM.suche_duplikate(w, ueber_ordner=True)
nf.neu_laden(w); nf.fenster.update()
check("und auch nach einer neuen Suche", [e["datei"] for e in nf.nach_id.values()] == ["lang_b.jpg"])
nf.wieder.set(True); nf.fuelle(); waehle(nf, "lang_a.jpg")
check("wieder eingeblendet: schon geprüft, kein „Beide behalten“, aber „Diese behalten …“", not mitte() and sichtbar(nf) == [True, True])
gruppe = nf.baum.get_children("")[0]
nf.baum.selection_set(gruppe); nf.fenster.update()
check("„Alle … in den Papierkorb“ lässt das abgehakte Paar aus", len(nf.offene_duplikate("duplikat", nf.eintraege)) == 1 and not mitte())
nf.wieder.set(False)
print("7) Danach ist gleich das nächste Foto gewählt (Schritt 539, Nutzer 29.12.2026: „Man ‚fliegt‘ aus dem Ordnerbaum“)")
w, nf = oeffne("Acht", {**{f"{o}/IMG_{k}.jpg": f"{o}{k}".encode() * 200 for o in ("A", "B") for k in (1, 2, 3)},
                        **{f"Kopien/{o}/x_IMG_{k}.jpg": f"{o}{k}".encode() * 200 for o in ("A", "B") for k in (1, 2, 3)},
                        "v.mp4": b"V" * 900, "Kopien/v_kopie.mp4": b"V" * 900})
nf.NACH_SPRUNG = 0                                         # Schritt 540: hier wird schneller geklickt, als jemand hinsehen kann
gewaehlt = lambda: [nf.nach_id[i]["pfad"][len(w) + 1:].replace(os.sep, "/") for i in nf.baum.selection() if i in nf.nach_id]
waehle(nf, "Kopien/A/x_IMG_2.jpg"); antwort[0] = False; nf.behalten_knopf[1].invoke(); nf.fenster.update()
check("abgebrochen: Auswahl bleibt", gewaehlt() == ["Kopien/A/x_IMG_2.jpg"], gewaehlt())
antwort[0] = True; nf.behalten_knopf[1].invoke(); nf.fenster.update()
check("„Diese behalten“: das nächste ist gewählt und rechts zu sehen", gewaehlt() == ["Kopien/A/x_IMG_3.jpg"]
      and str(nf.seiten[0]).endswith("x_IMG_3.jpg") and sichtbar(nf) == [True, True], (gewaehlt(), nf.seiten))
nf.beide_knopf.invoke(); nf.fenster.update()
check("„Beide behalten“: weiter im nächsten Ordner", gewaehlt() == ["Kopien/B/x_IMG_1.jpg"], gewaehlt())
nf.behalten_knopf[0].invoke(); nf.fenster.update()
check("die andere Seite behalten: ebenso", gewaehlt() == ["Kopien/B/x_IMG_2.jpg"], gewaehlt())
nf.abhaken(); nf.fenster.update(); nf.papierkorb(); nf.fenster.update()
check("nach dem letzten: das übersprungene davor", gewaehlt() == ["Kopien/A/x_IMG_1.jpg"], gewaehlt())
nf.behalten_knopf[1].invoke(); nf.fenster.update()
check("Gruppe fertig: Übersicht, die Videos klappen nicht von selbst auf", not gewaehlt()
      and [e["datei"] for e in nf.nach_id.values()] == ["v_kopie.mp4"] and not nf.baum.item(nf.baum.get_children("")[0], "open"),
      ([e["datei"] for e in nf.nach_id.values()], [(nf.baum.item(i, "text"), nf.baum.item(i, "open")) for i in nf.baum.get_children("")], nf.offene_gruppen))
nf.schliessen()
shutil.rmtree(basis, ignore_errors=True)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
