# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 205: Fenster „Nacharbeiten“ - Sprachdateien sprachen\Texte_<kürzel>.json (ft_sprache), Erkennung der
# Konfliktkopien (auch Nextcloud/Dropbox/Syncthing), Spalte „Art“ in den Listen, Vergleich Kopie <-> Original,
# Aktionen mit Rückgängig-Protokoll, Abhaken, Fenster und Knopf auf der Seite „Ordner bereinigen“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, shutil, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image, ImageDraw
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_sprache as SP
import ft_nacharbeiten as N
import dateinamen_bereinigen as db
import ft_exiftool as FX

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

db.PROTOKOLL_WURZEL = tempfile.mkdtemp()
NS = types.SimpleNamespace

print("1) Sprachdateien (ft_sprache)")
check("Drei Sprachen vorhanden", SP.verfuegbar() == ["de", "en", "es"], SP.verfuegbar())
# Vollständigkeit, Schlüssel und Platzhalter aller Sprachdateien prüft seit Schritt 210 test_v41_sprachen.py
for kuerzel in ("en", "es"):
    check(f"{kuerzel}: Erkennungsmuster identisch mit de",
          [k["muster"] for k in SP.laden(kuerzel, "konfliktkopien")]
          == [k["muster"] for k in SP.laden("de", "konfliktkopien")])
check("Text mit Platzhaltern", SP.text("nacharbeiten", "warum", "serie", anzahl=2, wann="X").startswith("2 Fotos"))
check("Fehlender Text: Ersatz bzw. letzter Schlüssel", SP.text("gibt", "es", "nicht", ersatz="E") == "E"
      and SP.text("gibt", "nicht") == "nicht")
check("Falscher Platzhalter bricht nicht ab", SP.fuellen("a {x} b", y=1) == "a {x} b")
SP.SPRACHE = "es"
check("Spanisch gewählt: spanischer Text", SP.text("nacharbeiten", "warum", "live").startswith("A esta foto"))
SP.SPRACHE = "xx"
check("Unbekannte Sprache: Rückfall Deutsch", SP.text("nacharbeiten", "warum", "live").startswith("Zu diesem Foto"))
SP.SPRACHE = "de"

print("2) Konfliktkopien erkennen (Muster der Sprachdatei)")
for name, art, orig, datum in (
        ("IMG_1 (# Name clash 2026-01-13 uu6nikC #).jpg", "Namenskonflikt", "IMG_1.jpg", "13.01.2026"),
        ("IMG_1 (# Edit conflict 2026-11-17 0om42gC #).jpg", "Bearbeitungskonflikt", "IMG_1.jpg", "17.11.2026"),
        ("Foto (conflicted copy 2026-01-13 120000).jpg", "Nextcloud", "Foto.jpg", "13.01.2026"),
        ("Foto (Annas conflicted copy 2026-01-13).jpg", "Dropbox", "Foto.jpg", "13.01.2026"),
        ("Foto (Konfliktkopie von PC-Anna 2026-01-13).jpg", "Dropbox", "Foto.jpg", "13.01.2026"),
        ("Foto.sync-conflict-20260113-120000-ABCDEFG.jpg", "Syncthing", "Foto.jpg", "13.01.2026"),
        ("Foto (# irgendwas #).jpg", "Konfliktkopie", "Foto.jpg", "")):
    w = N.konflikt_warum(name)
    ist = (w[1] if w and w[0] == "Sync-Programm" else w[0]) if w else None
    check(f"{name} -> {art}, Original {orig}, Datum {datum or '-'}",
          ist == art and N.ohne_zusatz(name) == orig and w[4] == datum, (w, N.ohne_zusatz(name)))
for name in ("Foto (Kopie).jpg", "Urlaub-Anna.jpg", "Foto (1).jpg", "Konfliktkopie.jpg"):
    check(f"{name} ist KEINE Konfliktkopie", N.konflikt_warum(name) is None and not db.SYNC_KONFLIKT.search(
        os.path.splitext(name)[0]))
check("Erklärtext nennt Datum und Zusatz", "am 13.01.2026" in N.konflikt_warum(
    "IMG_1 (# Name clash 2026-01-13 abc #).jpg")[3] and "(# Name clash 2026-01-13 abc #)" in N.konflikt_warum(
    "IMG_1 (# Name clash 2026-01-13 abc #).jpg")[3])

print("3) „Ordner bereinigen“: alle Konfliktkopien gelistet, Spalte „Art“")
def bild(pfad, farbe=(200, 50, 50), groesse=(64, 48), text=None):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    img = Image.new("RGB", groesse, farbe)
    if text:
        ImageDraw.Draw(img).text((2, 2), text, fill=(255, 255, 255))
    img.save(pfad, "JPEG", quality=90)
w = tempfile.mkdtemp()
bild(os.path.join(w, "Foto.jpg"))
shutil.copy2(os.path.join(w, "Foto.jpg"), os.path.join(w, "Foto (conflicted copy 2026-01-13 120000).jpg"))
bild(os.path.join(w, "Foto.sync-conflict-20260113-120000-ABCDEFG.jpg"), text="x")
bild(os.path.join(w, "Weg (Annas conflicted copy 2026-01-13).jpg"))
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w)
k = {z["Datei"]: z for z in db.lies(db.konflikt_datei(w))}
check("Drei Konfliktkopien gelistet, nicht im Plan",
      len(k) == 3 and not any("conflict" in z["Alt"] for z in db.lies(db.plan_datei(w))), list(k))
check("Art identisch / abweichend / original_fehlt",
      k["Foto (conflicted copy 2026-01-13 120000).jpg"]["Art"] == "identisch"
      and k["Foto.sync-conflict-20260113-120000-ABCDEFG.jpg"]["Art"] == "abweichend"
      and k["Weg (Annas conflicted copy 2026-01-13).jpg"]["Art"] == "original_fehlt", k)
DATEN = {}
db.DATUM_LESER = lambda pfade: {os.path.normcase(os.path.abspath(p)): {
    "datum": DATEN.get(os.path.basename(p).lower()), "serie": False, "live": False} for p in pfade}
w2 = tempfile.mkdtemp()
for n in ("IMG_0001.jpg", "IMG_0002.jpg", "IMG_0003.jpg"):
    bild(os.path.join(w2, n), text=n)
DATEN.update({"img_0001.jpg": "2015:05:13 18:20:16", "img_0002.jpg": "2015:05:13 18:20:16"})
db.NACH_DATUM_UMBENENNEN = True
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(w2)
db.NACH_DATUM_UMBENENNEN = False
u = {z["Datei"]: z for z in db.lies(db.uebrig_datei(w2))}
check("Nicht_umbenannt.csv mit Spalte „Art“ (serie, ohne_datum)",
      u["IMG_0001.jpg"]["Art"] == "serie" and u["IMG_0003.jpg"]["Art"] == "ohne_datum", u)

print("4) Einträge laden, Stand, Abhaken")
META = {}
_alt_run = FX.run_exiftool
def falsches_exiftool(args, **k):
    pfade = [a for a in args if os.path.isabs(a)]
    if "-G1" in args:
        return NS(stdout=json.dumps([dict(META.get(os.path.basename(p), {}), SourceFile=p) for p in pfade]),
                  returncode=0, stderr="")
    return NS(stdout=json.dumps([{"SourceFile": p, "DateTimeOriginal": DATEN.get(os.path.basename(p).lower(), ""),
                                  "SubSecTimeOriginal": {"img_0001.jpg": "50", "img_0002.jpg": "10"}.get(
                                      os.path.basename(p).lower(), "")} for p in pfade]), returncode=0, stderr="")
FX.run_exiftool = falsches_exiftool
e = N.lade_eintraege(w2)
check("Serie + ohne Datum geladen", sorted((x["gruppe"], x["datei"]) for x in e) ==
      [("ohne_datum", "IMG_0003.jpg"), ("serie", "IMG_0001.jpg"), ("serie", "IMG_0002.jpg")], e)
s = {x["datei"]: x for x in e}
check("Serie: Partner und Vorschlag nach Sekundenbruchteil (0002 vor 0001)",
      s["IMG_0002.jpg"]["vorschlag"] == "IMG_20150513_182016.jpg"
      and s["IMG_0001.jpg"]["vorschlag"] == "IMG_20150513_182016_1.jpg"
      and [p["datei"] for p in s["IMG_0001.jpg"]["partner"]] == ["IMG_0002.jpg"], s)
st = N.stand(w2)
check("Stand: 3 offen", st == {"offen": 3, "abgehakt": 0, "gruppen": {"serie": 2, "ohne_datum": 1}}, st)
N.speichere_geprueft(w2, {N.schluessel(os.path.join(w2, "IMG_0003.jpg"))})
check("Abgehakt zählt nicht mehr als offen, bleibt gespeichert",
      N.stand(w2)["offen"] == 2 and N.stand(w2)["abgehakt"] == 1 and len(N.lade_geprueft(w2)) == 1)
check("Ohne Listen: None", N.stand(tempfile.mkdtemp()) is None)
alte = tempfile.mkdtemp()
bild(os.path.join(alte, "a.jpg"))
db.schreibe(os.path.join(db.ablage(alte), "Nicht_umbenannt.csv"),
            [{"Ordner": alte, "Datei": "a.jpg", "Grund": "Live-Foto (Video gleichen Namens daneben)"}],
            ["Ordner", "Datei", "Grund"])
check("Alte Liste ohne „Art“ wird verstanden", N.lade_eintraege(alte)[0]["gruppe"] == "live")

print("5) Vergleich Kopie <-> Original")
v = tempfile.mkdtemp()
bild(os.path.join(v, "o.jpg"))
shutil.copy2(os.path.join(v, "o.jpg"), os.path.join(v, "gleich.jpg"))
with open(os.path.join(v, "o.jpg"), "rb") as f:
    roh = f.read()
with open(os.path.join(v, "meta.jpg"), "wb") as f:               # gleiche Bildpunkte, anderer Kommentar-Block
    f.write(roh[:2] + b"\xff\xfe\x00\x06test" + roh[2:])
bild(os.path.join(v, "anders.jpg"), farbe=(10, 200, 10))
bild(os.path.join(v, "klein.jpg"), groesse=(32, 24))
r = N.vergleiche(os.path.join(v, "gleich.jpg"), os.path.join(v, "o.jpg"))
check("Byte für Byte gleich: identisch", r["art"] == "identisch", r["art"])
META.update({"meta.jpg": {"XMP-xmpMM:InstanceID": "a", "XMP-dc:Subject": ["Haus"]},
             "o.jpg": {"XMP-xmpMM:InstanceID": "b", "XMP-dc:Subject": ["Haus"]}})
r = N.vergleiche(os.path.join(v, "meta.jpg"), os.path.join(v, "o.jpg"))
check("Nur interne Kennung anders: technisch", r["art"] == "technisch" and r["technisch"] == ["InstanceID"], r)
META["meta.jpg"] = {"XMP-xmpMM:InstanceID": "a", "XMP-dc:Subject": ["Haus", "Bucht"],
                    "XMP-dc:Description": "Festung"}
r = N.vergleiche(os.path.join(v, "meta.jpg"), os.path.join(v, "o.jpg"))
pr = {n: g for n, g, _ in r["pruefung"]}
check("Tags/Beschreibung anders: metadaten, Prüfliste, Tags nur in der Kopie",
      r["art"] == "metadaten" and pr["bild"] is True and pr["tags"] is False and pr["beschreibung"] is False
      and pr["personen"] is None and r["nur_a"] == ["Bucht"] and r["werte"]["beschreibung"] == (["Festung"], []), r)
check("Andere Bildpunkte: bild", N.vergleiche(os.path.join(v, "anders.jpg"), os.path.join(v, "o.jpg"))["art"] == "bild")
check("Andere Größe: groesse", N.vergleiche(os.path.join(v, "klein.jpg"), os.path.join(v, "o.jpg"))["art"] == "groesse")

print("6) Aktionen: Umbenennen mit Rückgängig, Kopie behalten, beide behalten, Serie, Namen prüfen")
a = tempfile.mkdtemp()
bild(os.path.join(a, "IMG_1.jpg"), text="o")
bild(os.path.join(a, "IMG_1 (# Name clash 2026-01-13 x #).jpg"), text="k")
bild(os.path.join(a, "IMG_2.jpg"))
with open(os.path.join(a, db.PROTOKOLL), "w", encoding="utf-8") as _f:        # Schlüssel wie im Programm (normcase)
    json.dump({os.path.normcase("IMG_2.jpg"): {"subject": ["X"]}}, _f)
erledigt, fehler = N.umbenennen(a, [(a, "IMG_2.jpg", "Garten.jpg")])
check("Umbenannt, Rückgängig-Protokoll geschrieben, KI-Protokoll umgestellt",
      erledigt and not fehler and os.path.isfile(os.path.join(a, "Garten.jpg")) and db.letztes_log(a)
      and os.path.normcase("Garten.jpg") in json.load(open(os.path.join(a, db.PROTOKOLL), encoding="utf-8")),
      (erledigt, fehler))
check("Nie überschreiben: Ziel vorhanden -> Fehler",
      N.umbenennen(a, [(a, "Garten.jpg", "IMG_1.jpg")])[1] and os.path.isfile(os.path.join(a, "Garten.jpg")))
with contextlib.redirect_stdout(io.StringIO()):
    db.zurueck(a)
check("„Letzte Änderung rückgängig“ holt den alten Namen zurück", os.path.isfile(os.path.join(a, "IMG_2.jpg"))
      and os.path.normcase("IMG_2.jpg") in json.load(open(os.path.join(a, db.PROTOKOLL), encoding="utf-8")))
korb = tempfile.mkdtemp()
weg = lambda p: shutil.move(p, os.path.join(korb, os.path.basename(p)))
eintrag = {"gruppe": "konflikt", "ordner": a, "datei": "IMG_1 (# Name clash 2026-01-13 x #).jpg",
           "pfad": os.path.join(a, "IMG_1 (# Name clash 2026-01-13 x #).jpg"), "original": os.path.join(a, "IMG_1.jpg")}
check("Beide behalten: Name des Originals mit „_1“", N.beide_name(eintrag) == "IMG_1_1.jpg", N.beide_name(eintrag))
erledigt, fehler = N.kopie_behalten(a, eintrag, papierkorb_funktion=weg)
check("Kopie behalten: Original im Papierkorb, Kopie trägt seinen Namen",
      not fehler and os.path.isfile(os.path.join(korb, "IMG_1.jpg")) and os.path.isfile(os.path.join(a, "IMG_1.jpg"))
      and not os.path.exists(eintrag["pfad"]), (erledigt, fehler))
def kaputt(p):
    raise OSError("gesperrt")
bild(eintrag["pfad"], text="k2")
erledigt, fehler = N.kopie_behalten(a, eintrag, papierkorb_funktion=kaputt)
check("Papierkorb schlägt fehl: nichts umbenannt", not erledigt and fehler and os.path.isfile(eintrag["pfad"]))
e = N.lade_eintraege(w2)
serie = next(x for x in e if x["datei"] == "IMG_0001.jpg")
erledigt, fehler = N.serie_umbenennen(w2, serie)
check("Serie trotzdem nach Datum umbenannt (beide Fotos)",
      not fehler and sorted(os.listdir(w2)) >= ["IMG_0003.jpg", "IMG_20150513_182016.jpg", "IMG_20150513_182016_1.jpg"]
      and not os.path.exists(os.path.join(w2, "IMG_0001.jpg")), (erledigt, fehler, os.listdir(w2)))
check("Danach fallen sie aus der Liste", [x["datei"] for x in N.lade_eintraege(w2)] == ["IMG_0003.jpg"])
for name, gut in (("Garten", True), ("", False), ("a:b", False), ("Foto.", False), ("x/y", False)):
    check(f"Name „{name}“ {'gültig' if gut else 'ungültig'}", (N.name_pruefen(name) == "") == gut)

print("7) Oberfläche: Knopf, Schild, Fenster, Aktionen")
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
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    FX.run_exiftool = _alt_run
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen"); sys.exit(1 if fail else 0)
os.environ["APPDATA"] = tempfile.mkdtemp()
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
meldungen, ja = [], [True]
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(("INFO", a[1] if len(a) > 1 else ""))
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1] if len(a) > 1 else ""))
gui.messagebox.askyesno = lambda *a, **k: (meldungen.append(("FRAGE", a[1] if len(a) > 1 else "")), ja[0])[1]
pf = os.path.join(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()
NM = sys.modules["ft_nacharbeiten"]
DBM = sys.modules["dateinamen_bereinigen"]
DBM.PROTOKOLL_WURZEL = db.PROTOKOLL_WURZEL
sys.modules["ft_exiftool"].run_exiftool = falsches_exiftool
check("Knopf „Nacharbeiten …“ in Schritt „Übriggebliebene ansehen“", app.nacharbeiten_knopf.cget("text") == "Nacharbeiten …")
g = tempfile.mkdtemp()
bild(os.path.join(g, "IMG_5.jpg"))
shutil.copy2(os.path.join(g, "IMG_5.jpg"), os.path.join(g, "IMG_5 (# Name clash 2026-01-13 q #).jpg"))
bild(os.path.join(g, "ohne.jpg"), text="o")
with contextlib.redirect_stdout(io.StringIO()):
    DBM.erstelle_plan(g)
DBM.schreibe(DBM.uebrig_datei(g), [{"Ordner": g, "Datei": "ohne.jpg", "Grund": "kein Aufnahmedatum",
                                    "Art": "ohne_datum"}], DBM.UEBRIG_FELDER)
app.vars["BILD_ORDNER"].set(g)
app.uebrig_zeigen()
check("Schild zählt Konfliktkopie + übriges Foto", "2 Dateien übrig:  Konfliktkopien 1 · Ohne Datum 1"
      in app.uebrig_schild.cget("text"), app.uebrig_schild.cget("text"))
check("Schritt 468: solange etwas offen ist, ist „Nacharbeiten …“ der blaue Knopf",
      str(app.nacharbeiten_knopf.cget("style")) == "Primaer.TButton")
nf = app.nacharbeiten_oeffnen()
nf.fenster.withdraw(); nf.fenster.update()
# Schritt 501: das Fenster startet mit zugeklappten Gruppen und ohne Auswahl - die Konfliktkopie (erste Gruppe) wählen
check("Fenster zeigt 2 Dateien, Gruppen zu, nichts gewählt", nf.info.cget("text") == "2 Dateien zum Nacharbeiten"
      and not nf.baum.selection() and not any(nf.baum.item(i, "open") for i in nf.baum.get_children("")), nf.info.cget("text"))
nf.baum.selection_set(next(i for i, e in nf.nach_id.items() if e["gruppe"] == "konflikt")); nf.fenster.update(); nf.zeige()
check("Konfliktkopie gewählt", nf.markierte() and nf.markierte()[0]["gruppe"] == "konflikt")
inhalt = nf.details.get("1.0", "end")
check("Befund identisch + Empfehlung + „Warum steht das hier?“", "identisch" in inhalt and "Empfehlung" in inhalt
      and "Warum steht das hier?" in inhalt, inhalt[:300])
check("Schilder: Konfliktkopie gelb (dunkle Schrift, Schritt 279), Original grün",
      nf.titel[0].cget("text") == "Konfliktkopie" and nf.titel[0].cget("bg") == gui.gui_stil.GELB_HELL
      and nf.titel[1].cget("text") == "Original" and nf.titel[1].cget("fg") == gui.GRUEN)
check("Zusatz unter dem linken Bild", nf.zusatz[0].cget("text") == "Zusatz: (# Name clash 2026-01-13 q #)",
      nf.zusatz[0].cget("text"))
_r = nf.details.tag_ranges("schild_gruen")
check("Schritt 279: Befund „identisch“ als grünes Schild, ohne ✓/✗ neben dem Punkt",
      _r and "identisch" in nf.details.get(_r[0], _r[1]) and not nf.details.get(_r[0], _r[1]).startswith(("✓", "✗")),
      [nf.details.get(_r[i], _r[i + 1]) for i in range(0, len(_r), 2)])
knoepfe = [k.cget("text") for k in nf.aktionen.winfo_children()]
check("Schritt 279: Mindestgröße gemessen - die ganze Knopfleiste passt hinein",
      nf.fenster.minsize()[0] >= nf._unten.winfo_reqwidth(), (nf.fenster.minsize(), nf._unten.winfo_reqwidth()))
check("Aktionen der Konfliktkopie", knoepfe[:3] == ["Kopie löschen", "Kopie statt Original behalten", "Beide behalten"],
      knoepfe)
# Schritt 299: abweichende Tags als Chips (nur in der Kopie / nur im Original), je Seite eine Zeile
_v = {"pruefung": [("tags", False, None)], "nur_a": ["Bucht"], "nur_b": ["Strand", "Meer"], "werte": {}}
nf.details.configure(state="normal"); nf.pruefliste(nf.details, _v, ("tags",)); nf.fenster.update()
_c = [c for c in nf.details.winfo_children() if isinstance(c, gui.gui_stil.TagChips)]
check("Schritt 299: abweichende Tags als Chips", [[e["text"] for e in c.eintraege()] for c in _c]
      == [["Bucht"], ["Strand", "Meer"]], [c.eintraege() for c in _c])
nf.zeige()
check("… beim nächsten Anzeigen wieder freigegeben", not nf.details.winfo_children(), nf.details.winfo_children())
_erste = nf.baum.selection()
_ordner_id = next(i for i, k in nf.knoten.items() if k[1])
nf.baum.selection_set(_ordner_id); nf.fenster.update(); nf.zeige()
_txt = nf.details.get("1.0", "end")
# Schritt 520: der Ordner steht mit Pfad und eigenem Knopf oben statt des Knopfs in der Leiste unten
check("Klick auf einen Ordner: Übersicht statt leerer Fläche, nur „Dieser Ordner“ mit Explorer-Knopf",
      "Eine Datei links anklicken" in _txt and nf.titel[0].cget("text") == "Dieser Ordner"
      and nf.pfad_knopf[0].winfo_manager() and nf.pfad_knopf[0].cget("text") == "Ordner im Explorer öffnen"
      and not nf.titel[1].winfo_manager() and not nf.aktionen.winfo_children(), _txt[:200])
_gruppe_id = next(i for i, k in nf.knoten.items() if not k[1])
nf.baum.selection_set(_gruppe_id); nf.fenster.update(); nf.zeige()
check("Klick auf eine Gruppe: Übersicht mit allen Dateien", "Konfliktkopien" in nf.details.get("1.0", "end")
      and "IMG_5.jpg" in nf.details.get("1.0", "end"))
nf.baum.selection_set(_erste); nf.fenster.update(); nf.zeige()
check("Wieder eine Datei: Vorschau sichtbar", bool(nf.bild[0].winfo_manager()))
geloescht = []
DBM.in_papierkorb = lambda p: (geloescht.append(p), os.remove(p))
meldungen.clear()
nf.kopie_loeschen()
check("Kopie löschen: Rückfrage, Papierkorb, Liste neu", any(m[0] == "FRAGE" for m in meldungen)
      and geloescht and not os.path.exists(os.path.join(g, "IMG_5 (# Name clash 2026-01-13 q #).jpg"))
      and nf.info.cget("text") == "1 Datei zum Nacharbeiten", (meldungen, nf.info.cget("text")))
check("Schild auf der Seite aufgefrischt", "1 Datei übrig" in app.uebrig_schild.cget("text"),
      app.uebrig_schild.cget("text"))
check("Schritt 501: nach dem Löschen ist nichts von selbst gewählt", not nf.baum.selection(), nf.baum.selection())
nf.baum.selection_set(next(iter(nf.nach_id))); nf.fenster.update(); nf.zeige()
nf.abhaken()
check("Abhaken: nichts mehr offen, gespeichert", nf.info.cget("text").startswith("0 Dateien")
      and len(NM.lade_geprueft(g)) == 1 and "Nichts übrig" in app.uebrig_schild.cget("text"), nf.info.cget("text"))
zweites = app.nacharbeiten_oeffnen()
check("Zweites Öffnen holt dasselbe Fenster", zweites is nf)
nf.schliessen()
check("Schließen räumt auf", app.nacharbeiten_fenster is None)
meldungen.clear()
app.vars["BILD_ORDNER"].set(tempfile.mkdtemp())
check("Ordner ohne Listen: Hinweis statt Fenster", app.nacharbeiten_oeffnen() is None
      and any("noch nichts nachzuarbeiten" in m[1] for m in meldungen), meldungen)
FX.run_exiftool = _alt_run
sys.modules["ft_exiftool"].run_exiftool = _alt_run
root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
