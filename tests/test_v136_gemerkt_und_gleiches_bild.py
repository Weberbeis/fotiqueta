# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 529 (Nutzer 28.12.2026: „ich muss immer wieder neu suchen - warum?“): „Ordner prüfen“ merkt sich das Ergebnis,
# die Zahlen links passen zusammen. Schritt 530 („was machen wir mit den 144 Fotos?“): Gruppe „Gleiches Bild“ in
# „Nacharbeiten“, beim Behalten auf Wunsch „Vorhandene Tags löschen“ (ohne GPS). Mit echtem ExifTool.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, json, time, shutil, tempfile, contextlib

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

J = os.path.join
try:
    import gc, importlib.util, tkinter as tk
    from PIL import Image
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
M = sys.modules
N, DB, P, TE, E, EX = (M[n] for n in ("ft_nacharbeiten", "dateinamen_bereinigen", "ft_pruefung", "ft_tageditor",
                                      "ft_einstellungen", "ft_exiftool"))
if not M["gui_system"].finde_exiftool("")[0]:
    print("ÜBERSPRUNGEN: ExifTool nicht gefunden")
    sys.exit(0)
DB.PROTOKOLL_WURZEL = tempfile.mkdtemp()
m, antwort, tut = [], [True], [None]
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, _n=n, **k: m.append((_n, a[1])))
def frage(*a, **k):
    if tut[0]: tut[0]()
    m.append(("FRAGE", a[1])); return antwort[0]
gui.messagebox.askyesno = frage
DB.in_papierkorb = os.remove

w = J(tempfile.mkdtemp(), "Bilder"); os.makedirs(J(w, "Kopie"))
nr = [0]
def bild(pfad):
    nr[0] += 1
    Image.effect_noise((60, 40), 40 + nr[0]).convert("RGB").save(pfad, quality=90)
def zwilling(name, a=(), b=(), name_b=None):
    """Zwei Fotos mit gleichem Bild: w\\name mit Angaben a, w\\Kopie\\name_b mit Angaben b."""
    x, y = J(w, name), J(w, "Kopie", name_b or name)
    bild(x); shutil.copy(x, y)
    for p, args in ((x, a), (y, b)):
        if args:
            EX.run_exiftool(["-overwrite_original", "-m", "-codedcharacterset=utf8"] + list(args) + [p])
    return x, y
GPS = ("-GPSLatitude=48.2", "-GPSLatitudeRef=N", "-GPSLongitude=14.3", "-GPSLongitudeRef=E")
# 1: die Kopie hat mehr -> sie soll bleiben, obwohl der Name des anderen kürzer ist
v1, v1k = zwilling("voll.jpg", ["-XMP:Subject=Torte"], ["-XMP:Subject=Torte", "-XMP:Subject=Kerze", "-XMP:Description=Ein Fest", *GPS],
                   "voll_lang.jpg")
# 2: jedes hat etwas Eigenes
v2, v2k = zwilling("eigen.jpg", ["-XMP:Subject=Hund"], ["-XMP:Subject=Katze"])
# 3: zum Tags-Löschen: Tags, Beschreibung, GPS, Ort, Album, Person, Haustier
v3, v3k = zwilling("neu.jpg", ["-XMP:Subject=Wiese", "-XMP:Subject=Rex", "-XMP:Subject=Fest", "-IPTC:Keywords=Wiese", "-XMP:TagsList=Natur/Wiese",
                               "-XMP:TagsList=Haustiere/Rex", "-XMP:TagsList=Album/Fest", "-XMP:Description=Eine Wiese",
                               "-XMP:City=Musterdorf", "-XMP:PersonInImage=Luna", "-DateTimeOriginal=2020:01:02 03:04:05", *GPS],
                   ["-XMP:Subject=Wiese"])
# 4: Byte für Byte gleich
bild(J(w, "dop.jpg")); shutil.copy(J(w, "dop.jpg"), J(w, "Kopie", "dop.jpg"))

pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
sich = tempfile.mkdtemp()
json.dump({"BILD_ORDNER": w, "SICHERUNG_ORDNER": sich}, open(pf, "w", encoding="utf-8"))
def neue_app():
    f = tk.Toplevel(root); f.withdraw()
    a = gui.App(f, pf); a.vars["BILD_ORDNER"].set(w); a.vars["SICHERUNG_ORDNER"].set(sich)
    return a
def warte(bed, sek=60):
    ende = time.time() + sek
    while time.time() < ende and not bed():
        root.update(); time.sleep(0.02)
    for _ in range(10):
        root.update(); time.sleep(0.02)
app = neue_app(); warte(lambda: False, 0.2)

print("1) Prüfen: Listen und Ergebnis sind sofort gemerkt")
check("vorher nichts gemerkt", app.pruefung_ergebnis is None)
app.pruefung_starten(); warte(lambda: "ordner" in (app.pruefung_ergebnis or {}))
e = app.pruefung_ergebnis
check("1 doppelt, 3 mit gleichem Bild", (len(e["gleich"]), len(e["aehnlich"])) == (1, 3), e)
bleibt = {a: b for a, b in e["aehnlich"]}
check("die Fassung mit mehr Angaben bleibt, nicht die mit dem kürzeren Namen", bleibt.get(v1) == v1k, bleibt)
check("„vollständig“ nur, wo nichts verloren geht", sorted(e["vollstaendig"]) == sorted([v1, v3k]), e["vollstaendig"])
st = N.stand(w)
check("Zahl bei „Ordner bereinigen“ ohne weiteren Klick da", st["gruppen"] == {"duplikat": 1, "aehnlich": 3}, st)
l = app.nav_zahl["pruefen"]
check("„Ordner prüfen“ zeigt „!“ mit den offenen Punkten", l.cget("text") == "!" and "gleiches Bild" in l.hinweis.text, l.hinweis.text)
warte(lambda: app.nav_zahl["bereinigen"].winfo_manager() and app.nav_zahl["bereinigen"].hinweis.text, 10)
h = app.nav_zahl["bereinigen"]
check("Hinweis an der Zahl erklärt sie", "1 Duplikate" in h.hinweis.text and "3 Gleiches Bild" in h.hinweis.text, h.hinweis.text)
check("… und die Teile ergeben die Zahl", sum(int(z.split()[0]) for z in h.hinweis.text.splitlines()) == int(h.cget("text")),
      (h.cget("text"), h.hinweis.text))

check("Schritt 1 von „Ordner bereinigen“ gilt als gesucht", DB.assistent_lies(w)["erledigt"].get("duplikate", {}).get("anzahl") == 1,
      DB.assistent_lies(w))

print("2) Nach dem Neustart steht das Ergebnis noch da")
app2 = neue_app(); warte(lambda: app2.pruefung_ergebnis, 5)
check("Ergebnis wieder da, nicht veraltet", app2.pruefung_ergebnis and len(app2.pruefung_ergebnis["aehnlich"]) == 3
      and not app2.pruefung_ergebnis.get("veraltet") and not app2.pruefung_ergebnis.get("nachgezogen"), app2.pruefung_ergebnis)
check("heute: nur Uhrzeit; an einem anderen Tag mit Datum", app2._pruefung_wann(e).startswith("Geprüft um")
      and "28.12.2025" in app2._pruefung_wann(dict(e, datum="2025-12-28")), app2._pruefung_wann(dict(e, datum="2025-12-28")))
datei = J(DB.ablage(w), P.PRUEFUNG_DATEI); inhalt = open(datei, encoding="utf-8").read()
for kaputt in ("", "[]", "{", '{"ordner": 5}', json.dumps({"ordner": w, "zeit": "1:1", "datum": "x"})):
    open(datei, "w", encoding="utf-8").write(kaputt)
    if P.pruefung_gemerkt(w) is not None: check("beschädigte Datei", False, kaputt); break
else:
    check("beschädigte Datei: wie nie geprüft", True)
open(datei, "w", encoding="utf-8").write(inhalt)
check("anderer Ordner: nichts", P.pruefung_gemerkt(J(w, "Kopie")) is None)

print("3) Gleiches Bild vergleichen")
app.pruefung_aktion("paare_vergleichen")
nf = app.nacharbeiten_fenster; nf.fenster.update()
check("„Vergleichen …“ öffnet „Nacharbeiten“ bei dieser Gruppe", nf.filter.get() == "aehnlich" and len(nf.nach_id) == 3)
def waehle(pfad):
    nf.baum.selection_set([i for i, x in nf.nach_id.items() if x["pfad"] == pfad]); nf.fenster.update()
waehle(v1); text = nf.details.get("1.0", "end")
check("rechts steht der Vorschlag, der Unterschied darunter", nf.seiten == [v1, v1k] and "alles" in text and "nur rechts" in text, text)
check("Knöpfe unter beiden Vorschauen", all(b.winfo_manager() for b in nf.behalten_knopf) and bool(nf.beide_knopf.winfo_manager()))
eigen = next(x for x in nf.eintraege if N.schluessel(x["pfad"]) in (N.schluessel(v2), N.schluessel(v2k)))
waehle(eigen["pfad"])
check("beide haben Eigenes: Hinweis statt Empfehlung", "Bitte vergleichen" in nf.details.get("1.0", "end"))

waehle(v1); _rf, knopf = M["gui_dialoge"].rueckfrage, []
M["gui_dialoge"].rueckfrage = lambda eltern, kopf, abschnitte, ja, *a, **k: knopf.append(ja)
nf.behalten_knopf[1].invoke(); M["gui_dialoge"].rueckfrage = _rf
check("Knopf sagt „Behalten …“, nicht „In den Papierkorb“", knopf == ["Behalten und die andere löschen"], knopf)

print("4) Gesammelt nur, wo nichts verloren geht")
nf.baum.selection_set(list(nf.nach_id)); nf.fenster.update(); m.clear(); antwort[0] = False; nf.papierkorb()
check("Strg+A und Entf: 2 Fotos, 1 bleibt", m and "2 Fotos" in m[-1][1] and "1 weiteres Foto bleibt" in m[-1][1], m)
check("abgebrochen: nichts gelöscht", all(map(os.path.isfile, (v1, v1k, v2, v2k, v3, v3k))))
EX.run_exiftool(["-overwrite_original", "-XMP:Subject+=Neu", v1])        # inzwischen von Hand ergänzt
x1 = next(x for x in nf.eintraege if x["pfad"] == v1)
er, fe = N.papierkorb_eintraege([dict(x1, nur_vollstaendig=True)])
check("inzwischen eigene Angaben: wird nicht gelöscht", not er and fe and os.path.isfile(v1), (er, fe))
fremd = J(w, "fremd.jpg"); bild(fremd)
er, fe = N.papierkorb_eintraege([dict(x1, original=fremd)])
check("anderes Bild als Gegenstück: wird nicht gelöscht", not er and fe and os.path.isfile(v1), (er, fe))
er, fe = N.papierkorb_eintraege([dict(x1, original=v1)])
check("dieselbe Datei als Gegenstück: wird nicht gelöscht", not er and fe and os.path.isfile(v1), (er, fe))
os.remove(fremd)

print("5) Behalten und vorhandene Tags löschen")
prot = J(w, E.KI_PROTOKOLL_DATEI)
json.dump({"neu.jpg": {"status": "done", "modell": "testmodell", "subject": ["Wiese"], "tagslist": ["Natur/Wiese"]}},
          open(prot, "w", encoding="utf-8"))
vorher = open(v3, "rb").read(); zeit3 = os.path.getmtime(v3)
waehle(v3k); m.clear(); antwort[0] = True; tut[0] = lambda: nf.neu_taggen.set(True)
nf.behalten_knopf[1].invoke(); nf.fenster.update(); tut[0] = None
check("Rückfrage nennt das Foto, dessen Tags gelöscht werden (das bleibt), und dass GPS bleibt",
      "Tags im Foto, das bleibt, löschen: neu.jpg" in m[0][1] and "GPS" in m[0][1], m)
check("die andere Fassung ist weg, keine Fehlermeldung", not os.path.isfile(v3k) and os.path.isfile(v3) and len(m) == 1, m)
meta = json.loads(EX.run_exiftool(["-j", "-n", "-a", "-Subject", "-Keywords", "-TagsList", "-Description", "-Caption-Abstract", "-City",
                                   "-PersonInImage", "-GPSLatitude", "-GPSLongitude", "-DateTimeOriginal", v3]).stdout)[0]
alles = json.dumps(meta, ensure_ascii=False)
check("Tags und Beschreibung sind weg", "Wiese" not in alles, meta)
check("GPS-Koordinaten bleiben", abs(meta.get("GPSLatitude", 0) - 48.2) < 1e-6 and abs(meta.get("GPSLongitude", 0) - 14.3) < 1e-6, meta)
check("Ort, Aufnahmedatum, Person, Haustier und Album bleiben", meta.get("City") == "Musterdorf" and "2020:01:02" in alles
      and "Luna" in alles and "Haustiere/Rex" in alles and "Album/Fest" in alles, meta)
gelesen = M["ft_tageditor"].editor_lies_foto(v3)
check("ein Lauf sieht das Foto als ungetaggt", not M["ft_tags"].hat_sach_tags_oder_beschreibung(gelesen))
eintrag = M["ft_protokoll"].lade_ki_protokoll(prot)["neu.jpg"]
check("… und überspringt es nicht als „schon mit diesem Modell getaggt“", not eintrag.get("modell"), eintrag)
check("Dateidatum erhalten", abs(os.path.getmtime(v3) - zeit3) <= 1.1)
gesichert = [J(o, d) for o, _, ds in os.walk(sich) for d in ds if d.endswith(".jpg")]
check("Sicherung mit der alten Fassung", any(open(p, "rb").read() == vorher for p in gesichert), gesichert)

print("6) „Ordner prüfen“ läuft mit")
nf.NACH_SPRUNG = 0                              # Schritt 540: der Test klickt schneller, als jemand hinsehen kann
e = app.pruefung_ergebnis
check("Zahl nachgeführt, ohne „bitte erneut prüfen“", len(e["aehnlich"]) == 2 and not e.get("veraltet") and e["nachgezogen"], e)
waehle(v1); nf.neu_taggen.set(False); antwort[0] = True; nf.behalten_knopf[0].invoke(); nf.fenster.update()
check("„Diese behalten“ links: das Foto mit weniger Angaben bleibt", os.path.isfile(v1) and not os.path.isfile(v1k))
check("ohne Haken bleiben die Tags", "Torte" in EX.run_exiftool(["-Subject", v1]).stdout)
waehle(eigen["pfad"]); nf.beide_knopf.invoke(); nf.fenster.update()
check("„Beide behalten“ hakt ab", not app.pruefung_ergebnis["aehnlich"] and N.stand(w)["gruppen"] == {"duplikat": 1}, N.stand(w))
nf.filter.set("duplikat"); nf.fuelle(); waehle(J(w, "Kopie", "dop.jpg")); nf.beide_knopf.invoke(); nf.fenster.update()
pk = P.pruefung_punkte(app.pruefung_ergebnis)[0]
check("alles abgehakt: nicht „Keine doppelten“, sondern abgehakt", pk["stufe"] == "info" and "abgehakt" in pk["titel"], pk)
app3 = neue_app(); warte(lambda: app3.pruefung_ergebnis, 5)
check("auch das ist nach dem Neustart noch so", app3.pruefung_ergebnis and not app3.pruefung_ergebnis["gleich"], app3.pruefung_ergebnis)
try:
    root.destroy()
except tk.TclError:
    pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
