# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 501 (Nutzer 20.12.2026): (1) „Ordner prüfen“ zeigt die Duplikate, der Knopf daneben startete aber eine
# zweite Suche unter „Ordner bereinigen“ (mit Rückfrage „selber Ordner/über Ordner“ - „selber Ordner“ fand von 936 nur
# wenige). Jetzt „Duplikate ansehen …“: die gefundenen Paare gehen als Duplikate.csv (Herkunft „pruefen“) nach
# „Nacharbeiten“, das Fenster öffnet sich bei „Duplikate“, Schritt 1 des Assistenten übernimmt das Ergebnis. (2)
# „Nacharbeiten MUSS mit geschlossenem Ordnerbaum starten“ - alle Gruppen zu, nichts gewählt, rechts die Gruppen mit
# ihrer Zahl, der Papierkorb-Knopf erst nach Wahl einer Gruppe/eines Ordners.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, gc, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def lade(kuerzel, datei):
    with open(os.path.join(paket, "sprachen", kuerzel, datei + ".json"), encoding="utf-8-sig") as f:
        return json.load(f)

J = os.path.join
N = sys.modules["ft_nacharbeiten"]
import ft_pruefung as P
DBM = sys.modules["dateinamen_bereinigen"]
FXM = sys.modules["ft_exiftool"]
DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()
_alt_run = FXM.run_exiftool
FXM.run_exiftool = lambda a, **k: types.SimpleNamespace(stdout="[]", returncode=0)

print("1) Texte in allen drei Sprachen")
for k in ("de", "en", "es"):
    sp, na = lade(k, "seite_pruefen"), lade(k, "nacharbeiten")
    knopf = sp["knoepfe"]["duplikate"]
    check(f"{k}: Knopf heißt „ansehen“, nicht mehr „suchen“", knopf != {"de": "Duplikate suchen …", "en": "Find duplicates …",
          "es": "Buscar duplicados …"}[k] and knopf.endswith("…"), knopf)
    check(f"{k}: Meldungen „merken“ (mit {{fehler}}) und „keine_mehr“", "{fehler}" in sp["fehler"].get("merken", "")
          and sp["fehler"].get("keine_mehr"))
    check(f"{k}: Erklärungen für Foto und Video aus „Ordner prüfen“",
          na["warum"].get("duplikat_pruefen") and na["warum"].get("duplikat_pruefen_video")
          and sp["lauf"]["aufgabe"] in na["warum"]["duplikat_pruefen"])
    f = na["fenster"]
    check(f"{k}: Quellzeilen „Ordner prüfen“", "{zeit}" in f.get("quelle_pruefen", "")
          and "{zeit2}" in f.get("quelle_beide_pruefen", "") and sp["lauf"]["aufgabe"] in f["quelle_pruefen"])
    check(f"{k}: Hinweis der Startansicht", f.get("start_hinweis", "").strip())
check("de: Knopf „Duplikate ansehen …“", lade("de", "seite_pruefen")["knoepfe"]["duplikate"] == "Duplikate ansehen …")

print("2) Logik: Paare aus „Ordner prüfen“ als Liste für „Nacharbeiten“")
basis = tempfile.mkdtemp()
w = J(basis, "Fotos+Videos")
a, b, c = J(w, "Daniel"), J(w, "Kopie", "Daniel - Kopie"), J(w, "Videos")
for o in (a, b, c):
    os.makedirs(o)
Image.new("RGB", (40, 30), (10, 120, 200)).save(J(a, "DSC_1.jpg"))
Image.new("RGB", (40, 30), (200, 20, 10)).save(J(a, "DSC_2.jpg"))
for name in ("DSC_1.jpg", "DSC_2.jpg"):
    with open(J(a, name), "rb") as q, open(J(b, name), "wb") as z:
        z.write(q.read())
for p, inhalt in ((J(c, "VID_1.mp4"), b"V" * 3000), (J(b, "VID_1.mp4"), b"V" * 3000),
                  (J(c, "VID_2.mp4"), b"W" * 2000), (J(b, "VID_2.mp4"), b"W" * 2000), (J(c, "VID_3.mp4"), b"X" * 2000),
                  (J(a, "einmalig.jpg"), b"E" * 500)):
    with open(p, "wb") as f:
        f.write(inhalt)
medien = list(N._medien_dateien(w))
gleich, aehnlich = P.doppelte_finden(medien)
check("Prüfung findet 2 Fotos + 2 Videos doppelt (über Ordner hinweg)", len(gleich) == 4 and not aehnlich, gleich)
e = {"ordner": os.path.abspath(w), "gleich": gleich, "aehnlich": [], "medien": len(medien)}
n, angaben = P.pruefung_duplikate_uebernehmen(e)
check("4 Duplikate übernommen", n == 4, n)
check("Angaben für Schritt 1: Zahl, „über Ordner“, so viele verglichen",
      angaben["anzahl"] == 4 and angaben["ueber"] is True and angaben["gesucht"] == len(medien), angaben)
liste = DBM.lies(J(DBM.ablage(w), N.DUPLIKATE_DATEI))
check("Duplikate.csv: Spalte „Herkunft“ = pruefen, Art duplikat", len(liste) == 4
      and all(z["Herkunft"] == "pruefen" and z["Art"] == "duplikat" for z in liste), liste)
check("Grund in derselben Form wie bei „Duplikate suchen“", all(z["Grund"] == "Duplikat: identisch mit " + z["Original"]
                                                                for z in liste))
check("duplikate_herkunft = pruefen", N.duplikate_herkunft(w) == "pruefen")
ein = N.lade_eintraege(w)
check("Nacharbeiten liest 4 Einträge mit Herkunft „pruefen“", len(ein) == 4 and all(x["herkunft"] == "pruefen" for x in ein))
na = lade("de", "nacharbeiten")["warum"]
foto = next(x for x in ein if x["datei"].endswith(".jpg"))
vid = next(x for x in ein if x["datei"].endswith(".mp4"))
check("Erklärung „Ordner prüfen“ für Fotos", N.duplikat_warum(foto) == na["duplikat_pruefen"], N.duplikat_warum(foto))
check("Erklärung „Ordner prüfen“ für Videos", N.duplikat_warum(vid) == na["duplikat_pruefen_video"])
check("Herkunft „suche“ bleibt bei ihrem Text", N.duplikat_warum(dict(foto, herkunft="suche")) == na["duplikat_suche"])
st = N.stand(w)
check("Schild der Seite „Ordner bereinigen“ zählt 4 Duplikate", st and st["gruppen"] == {"duplikat": 4}, st)
# ein Paar, dessen Datei inzwischen fehlt, und eines mit sich selbst fallen weg
weg = J(basis, "gibt_es_nicht.jpg")
n2 = N.duplikate_uebernehmen(w, gleich + [(weg, J(a, "DSC_1.jpg")), (J(a, "DSC_1.jpg"), J(a, "DSC_1.jpg")), gleich[0]])
check("fehlende Datei, Paar mit sich selbst und doppelte Zeile fallen weg", n2 == 4, n2)
# Sicherheit: gelöscht wird nur, was JETZT noch gleich ist
ziel = next(x for x in ein if x["datei"] == "VID_2.mp4")
with open(ziel["pfad"], "ab") as f:
    f.write(b"neu")
geloescht = []
erledigt, fehler = N.papierkorb_eintraege([ziel], papierkorb_funktion=geloescht.append)
check("inzwischen geänderte Datei bleibt (erneuter Vergleich beim Löschen)", not geloescht and fehler, (geloescht, fehler))
# „Duplikate suchen“ schreibt seine Liste wie bisher - mit Herkunft „suche“
with contextlib.redirect_stdout(io.StringIO()):
    N.suche_duplikate(w, ueber_ordner=True)
check("nach „Duplikate suchen“: Herkunft suche", N.duplikate_herkunft(w) == "suche"
      and all(z["Herkunft"] == "suche" for z in DBM.lies(J(DBM.ablage(w), N.DUPLIKATE_DATEI))))
alt_liste = J(DBM.ablage(w), N.DUPLIKATE_DATEI)
DBM.schreibe(alt_liste, [{"Ordner": b, "Datei": "DSC_1.jpg", "Original": os.path.relpath(J(a, "DSC_1.jpg"), w),
                          "Grund": "x", "Art": "duplikat"}], ["Ordner", "Datei", "Original", "Grund", "Art"])
check("ältere Liste ohne Spalte „Herkunft“ gilt als „Duplikate suchen“", N.duplikate_herkunft(w) == "suche"
      and N.lade_eintraege(w)[0]["herkunft"] == "suche")
check("ohne Liste: Herkunft None", N.duplikate_herkunft(J(basis, "leer")) is None)

print("3) Fenster: „Ordner prüfen“ → „Nacharbeiten“")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as ex:
    print(f"Ohne Fenster: nur Teil 1 und 2 ({ex})")
    FXM.run_exiftool = _alt_run
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen"); sys.exit(1 if fail else 0)
gc.disable()                                      # Fallstrick Schritt 425: Tk-Schriften im Hintergrund-Thread
os.environ["APPDATA"] = tempfile.mkdtemp()
gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(("INFO", a[1] if len(a) > 1 else ""))
gui.messagebox.showwarning = lambda *a, **k: meldungen.append(("WARN", a[1] if len(a) > 1 else ""))
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1] if len(a) > 1 else ""))
fragen = []
sys.modules["gui_dialoge"].dreifach_frage = lambda *a, **k: (fragen.append(a), None)[1]
pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()
N2, P2, DB2 = sys.modules["ft_nacharbeiten"], sys.modules["ft_pruefung"], sys.modules["dateinamen_bereinigen"]
DB2.PROTOKOLL_WURZEL = DBM.PROTOKOLL_WURZEL
sys.modules["ft_exiftool"].run_exiftool = FXM.run_exiftool
# frischer Ordner: 2 doppelte Fotos (Ordner „Fotos“) und 3 doppelte Videos (Ordner „Videos“)
w2 = J(basis, "Zwei")
for o in ("Fotos", J("Fotos", "Kopie"), "Videos", J("Videos", "alt")):
    os.makedirs(J(w2, o))
for i in range(2):
    Image.new("RGB", (30, 20), (40 * i, 90, 160)).save(J(w2, "Fotos", f"IMG_{i}.jpg"))
    with open(J(w2, "Fotos", f"IMG_{i}.jpg"), "rb") as q, open(J(w2, "Fotos", "Kopie", f"IMG_{i}.jpg"), "wb") as z:
        z.write(q.read())
for i in range(3):
    for o in ("Videos", J("Videos", "alt")):
        with open(J(w2, o, f"V_{i}.mp4"), "wb") as f:
            f.write(bytes([60 + i]) * (700 + i))
m2 = list(N2._medien_dateien(w2))
g2, _ = P2.doppelte_finden(m2)
app.vars["BILD_ORDNER"].set(w2); fenster.update()
app.zeige_seite("pruefen"); fenster.update()
app.pruefung_ergebnis = {"ordner": os.path.abspath(w2), "gleich": g2, "aehnlich": [], "unterschiede": {}, "fotos": 4,
                         "nur_online": 0, "namen": 0, "namen_getaggt": 0, "ohne_gps": 0, "ohne_ort": 0,
                         "ohne_ort_ordner": [], "getaggt": 4, "medien": len(m2), "zeit": "14:06"}
app.pruefung_zeigen(); fenster.update()
kn = app.pruefung_knoepfe.get("doppelt")
check("Zeile „5 Dateien sind doppelt“ mit Knopf „Duplikate ansehen …“ (blau)",
      kn is not None and kn.cget("text") == "Duplikate ansehen …" and kn.art == "primaer",
      kn and (kn.cget("text"), kn.art))
_lauf = app.lauf.laeuft
app.lauf.laeuft = lambda: True
meldungen.clear()
app.pruefung_aktion("duplikate")
check("während eines Laufs: gelber Hinweis, keine Liste", meldungen and meldungen[0][0] == "WARN"
      and not os.path.isfile(J(DB2.ablage(w2, anlegen=False), N2.DUPLIKATE_DATEI)), meldungen)
app.lauf.laeuft = _lauf
meldungen.clear()
app.pruefung_aktion("duplikate")
fenster.update()
nf = getattr(app, "nacharbeiten_fenster", None)
check("Klick: keine Rückfrage „selber Ordner/über Ordner“, keine zweite Suche", not fragen and not meldungen, (fragen, meldungen))
check("… „Nacharbeiten“ ist offen", nf is not None and nf.fenster.winfo_exists())
if nf is not None:
    nf.fenster.withdraw(); nf.fenster.update()
    check("… Seite „Ordner prüfen“ bleibt die aktive Seite", app.aktive_seite == "pruefen", app.aktive_seite)
    check("… Filter „Duplikate“ gewählt", nf.filter.get() == "duplikat", nf.filter.get())
    check("Quellzeile nennt „Ordner prüfen“", nf.quelle.cget("text").startswith("Aus „Ordner prüfen“"), nf.quelle.cget("text"))
    check("Kopf: 5 Dateien", nf.info.cget("text") == "5 Dateien zum Nacharbeiten", nf.info.cget("text"))
    stamm = nf.baum.get_children("")
    texte = [nf.baum.item(i, "text") for i in stamm]
    check("zwei Gruppen „Doppelte Fotos (2)“ und „Doppelte Videos (3)“",
          texte == ["Doppelte Fotos – gleich wie eine andere Datei (2)", "Doppelte Videos – gleich wie eine andere Datei (3)"],
          texte)
    check("alle Gruppen ZUGEKLAPPT", not any(nf.baum.item(i, "open") for i in stamm),
          [nf.baum.item(i, "open") for i in stamm])
    check("nichts gewählt", not nf.baum.selection(), nf.baum.selection())
    rechts = nf.details.get("1.0", "end")
    check("rechts: Kopfzahl und beide Gruppen mit ihrer Zahl", "5 Dateien zum Nacharbeiten" in rechts
          and all(t in rechts for t in texte), rechts[:300])
    check("rechts: Hinweis zum Aufklappen", lade("de", "nacharbeiten")["fenster"]["start_hinweis"].strip() in rechts)
    check("kein Papierkorb-Knopf, solange nichts gewählt (Schritt 526: nur „Anleitung öffnen“)",
          [k.cget("text") for k in nf.aktionen.winfo_children()] == ["Anleitung öffnen"],
          [k.cget("text") for k in nf.aktionen.winfo_children()])
    check("keine Vorschau", not nf.bild[0].winfo_manager())
    # Schritt 526 (Nutzer 28.12.2026: „rechts fehlt auch eine Erklärung“)
    check("rechts: je Gruppe Ordner und frei werdender Platz", rechts.count("werden frei") == 2 and "Ordner" in rechts, rechts)
    check("rechts: Erklärung und was zu tun ist, für Fotos und Videos", "Diese Fotos gibt es noch ein zweites Mal" in rechts
          and "Diese Videos gibt es noch ein zweites Mal" in rechts and rechts.count("Was tun?") == 2, rechts)
    nf.gruppe_oeffnen(stamm[0]); nf.fenster.update()
    check("Klick auf eine Überschrift öffnet und wählt die Gruppe", nf.baum.selection() == (stamm[0],) and nf.baum.item(stamm[0], "open"))
    # Schritt 527: angeklickte Gruppe mit Infotext, nach dem Zuklappen wieder die Startansicht
    def zu(i):                                               # wie ttk beim Klick auf das Dreieck
        nf.baum.item(i, open=False); nf.baum.focus(i); nf.baum.event_generate("<<TreeviewClose>>"); nf.fenster.update()
    text = lambda: nf.details.get("1.0", "end")
    check("Gruppe angeklickt: Infotext über der Dateiliste", "Was tun?" in text() and "werden frei" in text() and ".jpg" in text(), text())
    zu(stamm[0])
    check("Gruppe zugeklappt: nichts gewählt, wieder alle Gruppen erklärt", not nf.baum.selection()
          and text().count("Was tun?") == 2 and "5 Dateien zum Nacharbeiten" in text(), text())
    datei_id = next(i for i, x in nf.nach_id.items() if x["datei"].endswith(".jpg"))
    nf.baum.item(stamm[0], open=True); nf.baum.selection_set(datei_id); nf.fenster.update()
    zu(nf.baum.parent(datei_id))
    check("nur Unterordner zugeklappt: Auswahl bleibt", nf.baum.selection() == (datei_id,))
    zu(stamm[1])
    check("andere Gruppe zugeklappt: Auswahl bleibt", nf.baum.selection() == (datei_id,))
    zu(stamm[0])
    check("Gruppe mit gewählter Datei zugeklappt: Startansicht, keine Vorschau", not nf.baum.selection()
          and text().count("Was tun?") == 2 and not nf.bild[0].winfo_manager())
    alle_e, nf.eintraege = nf.eintraege, []
    nf.fuelle(); nf.fenster.update()
    check("nichts offen: grünes Schild statt leerer Fläche", "Hier ist nichts zu tun" in nf.details.get("1.0", "end"))
    nf.eintraege = alle_e; nf.offene_gruppen.clear(); nf.fuelle(); nf.fenster.update()
    stamm = nf.baum.get_children("")
    for sp in ("de", "en", "es"):
        st = lade(sp, "nacharbeiten")["fenster"]["start"]
        soll = set(N2.GRUPPEN) | {"duplikat_video"}
        check(f"{sp}: Erklärung für jede Gruppe", set(st["was"]) == soll and set(st["tun"]) == soll, soll ^ set(st["was"]))
    ein2 = N2.lade_eintraege(w2)
    check("Einträge stammen aus „Ordner prüfen“", ein2 and all(x["herkunft"] == "pruefen" for x in ein2))
    # Gruppe „Doppelte Videos“ anklicken: Knopf mit genau ihrer Zahl
    nf.baum.selection_set(stamm[1]); nf.fenster.update(); nf.zeige()
    knoepfe = [k.cget("text") for k in nf.aktionen.winfo_children()]
    check("Gruppe „Doppelte Videos“ gewählt: „Alle 3 Duplikate in den Papierkorb …“", knoepfe == [
          "Alle 3 Duplikate in den Papierkorb …"], knoepfe)
    # aufgeklappte Gruppe bleibt beim Neu-Füllen offen, die andere bleibt zu
    nf.baum.item(stamm[1], open=True)
    nf.fuelle()
    stamm = nf.baum.get_children("")
    check("aufgeklappte Gruppe bleibt beim Neu-Füllen offen, die andere zu",
          [bool(nf.baum.item(i, "open")) for i in stamm] == [False, True], [nf.baum.item(i, "open") for i in stamm])
    # eine Datei der zugeklappten Fotogruppe gewählt (z. B. nach Abhaken): ihre Gruppe geht auf
    datei_id = next(i for i, x in nf.nach_id.items() if x["datei"].endswith(".jpg"))
    nf.baum.selection_set(datei_id); nf.fenster.update()
    nf.fuelle()
    stamm = nf.baum.get_children("")
    check("gewählte Datei bleibt gewählt und sichtbar (ihre Gruppe geht auf)",
          len(nf.markierte()) == 1 and nf.markierte()[0]["datei"].endswith(".jpg") and nf.baum.item(stamm[0], "open"),
          (nf.markierte(), [nf.baum.item(i, "open") for i in stamm]))
    check("Datei gewählt: Erklärung „Ordner prüfen“", lade("de", "nacharbeiten")["warum"]["duplikat_pruefen"]
          in nf.details.get("1.0", "end"))
    nf.schliessen()
    # neu geöffnet: wieder alles zu
    nf = app.nacharbeiten_oeffnen()
    nf.fenster.withdraw(); nf.fenster.update()
    check("neu geöffnetes Fenster: wieder alle Gruppen zu, nichts gewählt",
          not any(nf.baum.item(i, "open") for i in nf.baum.get_children("")) and not nf.baum.selection())
    nf.schliessen()
stand = DB2.assistent_lies(w2)
d = stand["erledigt"].get("duplikate") or {}
check("Assistent Schritt 1: Ergebnis aus „Ordner prüfen“ übernommen (5, über Ordner hinweg)",
      d.get("anzahl") == 5 and d.get("ueber") is True and d.get("aus_pruefung"), stand)
check("… der Assistent bleibt bei Schritt 1 (nicht weitergeschaltet)", stand["schritt"] == DB2.ASSISTENT_SCHRITTE[0], stand)
# alle doppelten Dateien inzwischen weg: Ergebnis veraltet, blaue Meldung, keine leere Liste
for x in N2.lade_eintraege(w2):
    os.remove(x["pfad"])
app.pruefung_ergebnis = dict(app.pruefung_ergebnis, veraltet=False)
meldungen.clear()
app.pruefung_aktion("duplikate")
check("alle schon weg: blaue Meldung, Ergebnis veraltet", meldungen and meldungen[0][0] == "INFO"
      and app.pruefung_ergebnis.get("veraltet"), (meldungen, app.pruefung_ergebnis.get("veraltet")))
sys.modules["ft_exiftool"].run_exiftool = _alt_run
FXM.run_exiftool = _alt_run
try:
    fenster.destroy(); root.destroy()
except tk.TclError:
    pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
