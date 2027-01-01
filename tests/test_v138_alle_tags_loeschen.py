# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 532 (Nutzer 28.12.2026: „‚vorhandene Tags löschen‘ in rot, was alle Fotos von vorhandenen Tags befreit“):
# „Ordner bereinigen“ → „Vorhandene Tags löschen …“. Mit echtem ExifTool.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, json, time, tempfile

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
    gc.disable()
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})"); sys.exit(0)
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
M = sys.modules
E, EX, TE, TG, DB, PR = (M[n] for n in ("ft_einstellungen", "ft_exiftool", "ft_tageditor", "ft_tags", "dateinamen_bereinigen", "ft_protokoll"))
if not M["gui_system"].finde_exiftool("")[0]:
    print("ÜBERSPRUNGEN: ExifTool nicht gefunden"); sys.exit(0)
DB.PROTOKOLL_WURZEL = tempfile.mkdtemp()
m, antwort = [], [False]
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, _n=n, **k: m.append((_n, a[1])))
gui.messagebox.askyesno = lambda *a, **k: (m.append(("FRAGE", a[1])), antwort[0])[1]

w = J(tempfile.mkdtemp(), "Bilder"); u, sich = J(w, "Urlaub"), J(w, "Sicherung")
for o in (u, sich): os.makedirs(o)
HERKUNFT = "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
def foto(p, *args):
    Image.effect_noise((60, 40), 50).convert("RGB").save(p)
    if args: EX.run_exiftool(["-overwrite_original", "-m"] + list(args) + [p])
    return p
a = foto(J(w, "a.jpg"), "-XMP:Subject=Wiese", "-XMP:Subject=Eigenes", "-IPTC:Keywords=Wiese", "-XMP:Description=Eine Wiese",
         "-GPSLatitude=48.2", "-GPSLatitudeRef=N", "-GPSLongitude=14.3", "-GPSLongitudeRef=E", "-XMP:PersonInImage=Luna",
         f"-XMP:HistorySoftwareAgent={E.MARKER}", "-XMP:HistorySoftwareAgent=Anderes Programm",
         f"-XMP-iptcExt:DigitalSourceType={HERKUNFT}")
b = foto(J(u, "b.jpg"), "-XMP:Description=Nur Text", f"-XMP:HistorySoftwareAgent={E.MARKER}")
fremd = foto(J(w, "fremd.jpg"), "-XMP:Title=Titel", "-IPTC:ObjectName=Titel", "-IPTC:Headline=Kopf", "-XPKeywords=Hund;Wiese",
             "-XPComment=Von einem anderen Programm", "-EXIF:ImageDescription=Ein Hund auf der Wiese", "-EXIF:UserComment=Ein Hund liegt da",
             "-EXIF:Software=Kamera 1.0", "-XMP-iptcCore:AltTextAccessibility=Hund", "-DateTimeOriginal=2020:01:02 03:04:05")
kamera = foto(J(w, "kamera.jpg"), "-EXIF:ImageDescription=OLYMPUS DIGITAL CAMERA", "-EXIF:UserComment=FNumber")
c = foto(J(w, "c.jpg"))                                                      # ohne Tags
s = foto(J(sich, "s.jpg"), "-XMP:Subject=Wiese")                            # liegt im Sicherungsordner
json.dump({"a.jpg": {"status": "done", "modell": "testmodell", "subject": ["Wiese"], "tagslist": []}},
          open(J(w, E.KI_PROTOKOLL_DATEI), "w", encoding="utf-8"))
vorher = {p: open(p, "rb").read() for p in (a, b, c, s, fremd, kamera)}
unveraendert = lambda *p: all(open(x, "rb").read() == vorher[x] for x in p)

pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
f = tk.Toplevel(root); app = gui.App(f, pf); f.geometry("1300x900+0+0")
app.vars["BILD_ORDNER"].set(w); app.vars["SICHERUNG_ORDNER"].set(sich); app.zeige_seite("bereinigen")
def warte(sek=60):
    ende = time.time() + sek
    for _ in range(5): root.update(); time.sleep(0.02)
    ruhig = 0                                       # nach dem Suchen startet gleich die zweite Aufgabe
    while time.time() < ende and ruhig < 25:
        root.update(); time.sleep(0.02); ruhig = 0 if app.lauf.laeuft() else ruhig + 1
warte()
print("1) Erst zählen, dann fragen")
check("Knopf rot und zu sehen", app.tags_loeschen_knopf.winfo_ismapped() and app.tags_loeschen_knopf.cget("style") == "Gefahr.TButton")
_k = (app.berichte_knoepfe[0], app.tags_loeschen_knopf, app.fotiqueta_dateien_knopf)          # Schritt 536: eine Zeile
check("Eine Zeile: Alte Berichte, Tags, zuletzt Fotiqueta-Dateien", _k[0].winfo_x() < _k[1].winfo_x() < _k[2].winfo_x()
      and len({x.winfo_y() for x in _k}) == 1, [(x.winfo_x(), x.winfo_y()) for x in _k])
check("… unter „Zurück / Weiter / Überspringen“", app.ablauf_unten["duplikate"][0].winfo_rooty() < app.aufraeumen_zeile.winfo_rooty())
app.alle_tags_loeschen(); root.update()
check("während es läuft: „Stoppen“ neben der Statuszeile, auf derselben Seite", app.status_knoepfe.winfo_manager()
      and app.status_stopp.winfo_manager() and app.aktive_seite == "bereinigen")
warte(); t = m[-1][1]
check("Rückfrage: 3 Fotos, auch eigene Tags, was bleibt, Sicherung", "3 Fotos" in t and "von Ihnen selbst" in t and "ChatGPT" in t and "GPS" in t
      and "Sicherungen" in t, t)
check("Abbrechen: nichts geändert, Knopf wieder da", unveraendert(a, b, c, s) and app.tags_loeschen_knopf.winfo_manager())

D = M["gui_dialoge"]; _ask, gesehen = gui.messagebox.askyesno, []
gui.messagebox.askyesno = D._ASKYESNO                 # einmal das echte Fenster ansehen
def ansehen():
    d, knoepfe = D.LETZTER_DIALOG
    gesehen.append(([str(k.cget("style")) for k in knoepfe], d.focus_get() is knoepfe[1])); d.destroy()
for oeffnen in (app.alle_tags_loeschen, app.fotiqueta_dateien_loeschen):
    D.LETZTER_DIALOG = None
    def warten():
        ansehen() if getattr(D, "LETZTER_DIALOG", None) else root.after(100, warten)
    root.after(100, warten); oeffnen(); warte()
gui.messagebox.askyesno = _ask
check("Schritt 533: in beiden Abfragen ist der Löschen-Knopf rot, „Abbrechen“ nicht",
      [g[0] for g in gesehen] == [["Gefahr.TButton", "TButton"]] * 2, gesehen)
check("… und es wurde nichts geändert", unveraendert(a, b, c, s))

print("2) Löschen")
antwort[0] = True; m.clear(); app.alle_tags_loeschen(); warte()
check("danach ist „Stoppen“ weg, die Seite dieselbe", not app.status_knoepfe.winfo_manager() and app.aktive_seite == "bereinigen")
check("Meldung am Ende", m and m[-1][0] == "showinfo" and "3 Fotos" in m[-1][1], m)
info = {p: TE.editor_lies_foto(p) for p in (a, b)}
check("keine Tags, keine Beschreibung mehr", not any(TG.hat_sach_tags_oder_beschreibung(i) for i in info.values()), info)
roh = json.loads(EX.run_exiftool(["-j", "-n", "-GPSLatitude", "-GPSLongitude", "-PersonInImage", "-DigitalSourceType",
                                  "-HistorySoftwareAgent", a]).stdout)[0]
check("GPS und Person bleiben", abs(roh.get("GPSLatitude", 0) - 48.2) < 1e-6 and abs(roh.get("GPSLongitude", 0) - 14.3) < 1e-6
      and roh.get("PersonInImage") == "Luna", roh)
check("der Vermerk von Fotiqueta ist weg, der eines anderen Programms bleibt", roh.get("HistorySoftwareAgent") == "Anderes Programm", roh)
check("Kennzeichnung „mit KI erzeugt“ bleibt", "trainedAlgorithmicMedia" in str(roh.get("DigitalSourceType")), roh)
rest = EX.run_exiftool(["-a", "-G1", "-s", "-IPTC:all", "-XMP:all", "-EXIF:all", fremd]).stdout
check("Titel, Kommentar und Windows-Felder anderer Programme sind auch leer", not any(x in rest for x in ("Hund", "Titel", "Kopf", "Von einem")), rest)
check("Kamera und Aufnahmedatum bleiben", "Kamera 1.0" in rest and "2020:01:02" in rest, rest)
check("Standardtext der Kamera zählt nicht als Tag", unveraendert(kamera))
check("Foto ohne Tags und Sicherungsordner unberührt", unveraendert(c, s))
prot = PR.lade_ki_protokoll(J(w, E.KI_PROTOKOLL_DATEI))
check("KI-Protokoll: nicht mehr „mit diesem Modell getaggt“", not prot["a.jpg"].get("modell"), prot)
check("kein neues KI-Protokoll im Unterordner", not os.path.exists(J(u, E.KI_PROTOKOLL_DATEI)))
kopien = [J(o, d) for o, _, ds in os.walk(sich) for d in ds if d.endswith(".jpg")]
check("beide Fotos vorher gesichert", all(any(open(k, "rb").read() == vorher[p] for k in kopien) for p in (a, b)), kopien)

print("3) Noch einmal, Platz, Stoppen")
m.clear(); app.alle_tags_loeschen(); warte()
check("nichts mehr da: Meldung", m and m[-1][0] == "showinfo" and "Kein Foto" in m[-1][1], m)
for p in (a, b): open(p, "wb").write(vorher[p])
_fp = M["ft_sicherung"].freier_platz; M["ft_sicherung"].freier_platz = lambda o: 1024
antwort[0] = False; m.clear(); app.alle_tags_loeschen(); warte(); M["ft_sicherung"].freier_platz = _fp
check("wenig Platz: die Rückfrage sagt es", m and "frei sind nur" in m[-1][1], m)
antwort[0] = True; m.clear(); app.alle_tags_loeschen(); root.update()
check("Pause und Stoppen links vor dem Text, der Balken darüber über die ganze Breite", app.status_knoepfe.winfo_x()
      < app.fortschritt_text.winfo_x() and app.balken.grid_info()["columnspan"] == 2)
ende = time.time() + 30                                 # sobald gelöscht wird: Pause, 1 s warten, fortsetzen
while time.time() < ende and not (app.lauf.laeuft() and any(x[0] == "FRAGE" for x in m)): root.update(); time.sleep(0.005)
check("„Pause“ steht links neben „Stoppen“", app.status_pause.winfo_manager() and "Pause" in app.status_pause.cget("text"))
app.status_pause.invoke(); root.update()
for _ in range(50): root.update(); time.sleep(0.02)
check("in der Pause: „Fortsetzen“, es läuft noch, Fotos noch nicht alle fertig", app.lauf.laeuft() and "Fortsetzen" in
      app.status_pause.cget("text") and any(TG.hat_sach_tags_oder_beschreibung(TE.editor_lies_foto(p)) for p in (a, b)))
app.status_pause.invoke(); warte()
check("danach fertig gelöscht", not any(TG.hat_sach_tags_oder_beschreibung(TE.editor_lies_foto(p)) for p in (a, b))
      and m[-1][0] == "showinfo", m)
for p in (a, b): open(p, "wb").write(vorher[p])
antwort[0] = False
m.clear(); app.alle_tags_loeschen(); app.status_stopp.invoke(); warte()
check("Stoppen beim Suchen: keine Rückfrage, nichts geändert", not any(x[0] == "FRAGE" for x in m) and unveraendert(a, b, c), m)
check("danach wieder bedienbar", app.tags_loeschen_knopf.winfo_manager() and str(app.tags_loeschen_knopf["state"]) == "normal")
app._starte_aufgabe(lambda: time.sleep(0.2), "x"); app.aufgabe_mit_stopp()
app.erstes_bild_zeit = time.time() - 10
app.aktualisiere_fortschritt("", {"art": "bild", "nr": 11, "gesamt": 101})
check("Statuszeile mit Restzeit", "11" in app.fortschritt_text.cget("text") and "·" in app.fortschritt_text.cget("text"),
      app.fortschritt_text.cget("text"))
warte()
print("4) Fotiqueta-Dateien: Stand und Stoppen")
liste = [{"Ordner": w, "Datei": f"_Tagging_Auswertung_{i}.csv", "Grund": "berichte"} for i in range(5)]
for x in liste: open(J(w, x["Datei"]), "w").close()
stand, weg = [], []
_z, DB.ft_ausgabe.zeile = DB.ft_ausgabe.zeile, lambda t, **k: stand.append((t, k))
_pk, DB.in_papierkorb = DB.in_papierkorb, weg.append
DB.berichte_aufraeumen(w, liste, abbruch=lambda: len(weg) >= 3)
DB.ft_ausgabe.zeile, DB.in_papierkorb = _z, _pk
check("„1 von 5“ in der Statuszeile", "1 von 5" in stand[0][0] and (stand[0][1]["nr"], stand[0][1]["gesamt"]) == (1, 5), stand[:1])
check("„Stoppen“ hält vor der nächsten Datei an", len(weg) == 3, weg)
print("5) „Sicherungen“ während einer Aufgabe (Schritt 538, Nutzer 29.12.2026: „Warum steht bei ‚Sicherungen‘ ein 1 daneben?“)")
warte(); z = app.nav_zahl["sicherungen"]
n = app.sicherungen_offen(M["foto_backups"].laeufe(sich, None, nur_bilderordner=False))
for _ in range(100):
    if z.cget("text") == str(n): break
    root.update(); time.sleep(0.05)
check("Zahl nach der Aufgabe von selbst aktuell, grau, mit Erklärung", n and z.cget("text") == str(n) and "rückgängig" in z.hinweis.text
      and str(z.cget("fg")) == M["gui_stil"].GRAU, (n, z.cget("text"), z.hinweis.text))
app.lauf_baum.delete(*app.lauf_baum.get_children())
halt = [False]
def lange():
    while not halt[0]: time.sleep(0.02)
app._starte_aufgabe(lange, "x"); app.zeige_seite("sicherungen"); root.update()
check("Liste leer: sagt, warum", app.warten_hinweis.winfo_manager() == "place" and "laufenden Aufgabe" in app.warten_hinweis.cget("text"))
halt[0] = True; warte()
check("… und füllt sich danach von selbst", len(app.lauf_baum.get_children()) >= n and not app.warten_hinweis.winfo_manager(),
      (len(app.lauf_baum.get_children()), n))
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
