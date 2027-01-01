# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 69: Fenster "Problemfotos" - gemerkte Befunde (ft_problemfotos), Aufbau aus alten Berichten, Abhaken,
# "Neu taggen" nur für gewählte Fotos (NUR_DATEIEN), abgehakte Fotos nicht mehr in "Bitte ansehen", echtes Fenster.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, glob, random, tempfile, importlib.util, contextlib, time

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
NS = types.SimpleNamespace

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

random.seed(3)
def muster(w=1000, h=750):
    img = Image.new("RGB", (w, h), (235, 230, 220)); d = ImageDraw.Draw(img)
    for _ in range(700):
        x, y = random.randrange(w), random.randrange(h)
        d.rectangle((x, y, x + random.randrange(4, 30), y + random.randrange(4, 30)),
                    fill=tuple(random.randrange(256) for _ in range(3)))
    return img

def zeile(datei, status, ordner=".", hinweis="", **mehr):
    z = {k: "" for k in ft.SPALTEN}
    z.update({"Status": status, "Ordner": ordner, "Dateiname": datei, "Hinweis": hinweis}, **mehr)
    return z

def bericht(ordner, name, zeilen):
    with open(os.path.join(ordner, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ft.SPALTEN, delimiter=";"); w.writeheader(); w.writerows(zeilen)

K = ft.schluessel
print("1) Befunde einarbeiten: neuester Befund gewinnt, neutrale Status ändern nichts")
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)"),
                         zeile("b.jpg", "Fehler KI: Zeitüberschreitung", ordner="Feier"),
                         zeile("c.jpg", "Aktualisiert"),
                         zeile("d.jpg", "Übersprungen (zu dunkel)", hinweis="Helligkeit 3, Streuung 2, Schärfe 1")],
                     "2026-11-20 10:00:00")
check("Drei Problemfotos gemerkt, gutes Foto nicht", sorted(d["fotos"]) == sorted([K("a.jpg"), K(r"Feier\b.jpg"), K("d.jpg")]),
      sorted(d["fotos"]))
check("Schärfe aus dem Hinweis gelesen", d["fotos"][K("a.jpg")]["schaerfe"] == 90, d["fotos"][K("a.jpg")])
check("Gruppen", [ft.gruppe_von(d["fotos"][k]["grund"]) for k in (K("a.jpg"), K(r"Feier\b.jpg"), K("d.jpg"))]
      == ["unscharf", "fehler", "ohne_ki"])
check("Weitere Gruppen", (ft.gruppe_von("Übersprungen (zu wenige KI-Tags: 2, mindestens 3)"),
                          ft.gruppe_von("KI nennt fast nur Hauptkategorien")) == ("wenig", "haupt"))
ft.abhaken(d, [K("a.jpg"), K(r"Feier\b.jpg")])
check("Abhaken merkt den Grund", ft.ist_abgehakt(d, K("a.jpg"), "möglicherweise unscharf")
      and ft.abgehakte_schluessel(d) == {K("a.jpg"), K(r"Feier\b.jpg")})
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Übersprungen (schon mit diesem Modell getaggt)"),
                         zeile("d.jpg", "Leer (Analyse)"),
                         zeile("b.jpg", "Aktualisiert", ordner="Feier",
                               hinweis="KI nennt fast nur Hauptkategorien (auch nach Nachfrage)")],
                     "2026-11-21 10:00:00")
check("Neutrale Status (übersprungen, Analyse) ändern keinen Befund", d["fotos"][K("a.jpg")]["zeit"] == "2026-11-20 10:00:00"
      and K("d.jpg") in d["fotos"])
check("Neuer Grund ersetzt den alten", d["fotos"][K(r"Feier\b.jpg")]["grund"] == "KI nennt fast nur Hauptkategorien")
check("Anderer Grund: Häkchen gilt nicht mehr (wird wieder gemeldet)", ft.abgehakte_schluessel(d) == {K("a.jpg")})
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Aktualisiert")], "2026-11-22 10:00:00")
check("Erneut bearbeitet und in Ordnung: Eintrag und Häkchen weg", K("a.jpg") not in d["fotos"]
      and K("a.jpg") not in d["geprueft"])
ft.abhaken(d, [K("d.jpg")]); ft.abhaken(d, [K("d.jpg")], an=False)
check("Häkchen zurücknehmen", not ft.abgehakte_schluessel(d))
ft.entferne(d, [K("d.jpg")])
check("Entfernen (Papierkorb)", K("d.jpg") not in d["fotos"])

print("2) Erster Aufruf ohne Datei: aus den vorhandenen Auswertungs-Berichten aufbauen")
o = tempfile.mkdtemp(); os.makedirs(os.path.join(o, "Feier"))
for n in ("a.jpg", "c.jpg", os.path.join("Feier", "b.jpg")):
    muster(200, 150).save(os.path.join(o, n))
bericht(o, "Tagging_Auswertung_2026-11-01_10-00-00.csv",           # alter Name ohne "_"
        [zeile("a.jpg", "Fehler KI: kaputt"), zeile("c.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 50, Grenze 180)")])
bericht(o, "_Tagging_Auswertung_2026-11-05_10-00-00.csv",
        [zeile("a.jpg", "Unverändert", hinweis="möglicherweise unscharf (Schärfe 120, Grenze 180)"),
         zeile("c.jpg", "Übersprungen (bereits getaggt / digiKam)"),
         zeile("x.jpg", "Fehler Bild: weg")])
bericht(o, "_Tagging_Vergleich_2026-11-06_10-00-00.csv", [zeile("b.jpg", "Fehler KI: x", ordner="Feier")])
d = ft.lade(o)
check("Neuester echter Befund je Foto", d["fotos"][K("a.jpg")]["grund"] == "möglicherweise unscharf"
      and d["fotos"][K("a.jpg")]["zeit"] == "2026-11-05 10:00:00", d["fotos"].get(K("a.jpg")))
check("'bereits getaggt' überschreibt den alten Befund nicht", d["fotos"][K("c.jpg")]["schaerfe"] == 50)
check("Schritt 126: Vergleichsberichte zählen mit (gekennzeichnet)",
      d["fotos"].get(K(r"Feier\b.jpg"), {}).get("vergleich") is True, d["fotos"].get(K(r"Feier\b.jpg")))
check("Nur Lesen: es entsteht keine Datei", not os.path.exists(ft.datei_pfad(o)))
e = ft.eintraege(d, o)
check("Nicht mehr vorhandene Fotos werden nicht angezeigt",
      sorted(x["rel"] for x in e) == sorted(["a.jpg", "c.jpg", os.path.join("Feier", "b.jpg")]), e)
_d2 = ft.leer()
ft.uebernehme_zeilen(_d2, [zeile("a.jpg", "Fehler Schreiben: gesperrt")], "2026-11-01 10:00:00")
ft.uebernehme_zeilen(_d2, [zeile("a.jpg", "Vergleich")], "2026-11-02 10:00:00", vergleich=True)
check("Schritt 126: Vergleich ohne Befund entfernt keinen früheren Befund", K("a.jpg") in _d2["fotos"])
ft.uebernehme_zeilen(_d2, [zeile("a.jpg", "Vergleich", hinweis="möglicherweise unscharf (Schärfe 161, Grenze 180)")],
                     "2026-11-03 10:00:00", vergleich=True)
check("Schritt 126: Vergleich mit Befund (unscharf) wird gemerkt",
      _d2["fotos"][K("a.jpg")]["grund"] == "möglicherweise unscharf" and _d2["fotos"][K("a.jpg")]["vergleich"])
check("Eintrag mit Pfad, Gruppe und abgehakt", e[0]["pfad"].startswith(o) and "gruppe" in e[0] and e[0]["abgehakt"] is False)
open(ft.datei_pfad(o), "w").write("{kaputt")
fehler = None
try:
    ft.lade(o)
except Exception as ex:
    fehler = ex
check("Beschädigte Datei: Fehler statt still leerer Liste", fehler is not None)
with contextlib.redirect_stdout(io.StringIO()) as aus:
    check("nach_lauf überschreibt eine beschädigte Datei nicht", ft.nach_lauf(o, [zeile("a.jpg", "Aktualisiert")]) is None
          and open(ft.datei_pfad(o)).read() == "{kaputt")
check("... und meldet es", "nicht lesbar" in aus.getvalue(), aus.getvalue())
os.remove(ft.datei_pfad(o))

print("2b) Beschreibung statt „(unverändert)“, Einträge fehlender Fotos werden nach dem Lauf entfernt")
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("u.jpg", "Unverändert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)",
                               Neu_Beschreibung="(unverändert)", Vorher_Beschreibung="Zwei Figuren an einer Wand.")],
                     "2026-11-23 10:00:00")
check("Unveränderte Beschreibung: die vorhandene wird gezeigt",
      d["fotos"][K("u.jpg")]["beschreibung"] == "Zwei Figuren an einer Wand.", d["fotos"][K("u.jpg")])
o2 = tempfile.mkdtemp()
for n in ("da.jpg", "u.jpg"):
    muster(200, 150).save(os.path.join(o2, n))
bericht(o2, "_Tagging_Auswertung_2026-11-23_10-00-00.csv",
        [zeile("u.jpg", "Unverändert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)",
               Neu_Beschreibung="(unverändert)", Vorher_Beschreibung="Zwei Figuren an einer Wand.")])
alt = {"version": 1, "geprueft": {K("weg.jpg"): "möglicherweise unscharf", K("nie.jpg"): "x"},
       "fotos": {K("u.jpg"): {"rel": "u.jpg", "grund": "möglicherweise unscharf", "schaerfe": 90, "zeit": "z",
                              "beschreibung": "(unverändert)", "tags": "", "modell": ""},
                 K("da.jpg"): {"rel": "da.jpg", "grund": "möglicherweise unscharf", "schaerfe": 80, "zeit": "z",
                               "beschreibung": "Da.", "tags": "", "modell": ""},
                 K("weg.jpg"): {"rel": "weg.jpg", "grund": "möglicherweise unscharf", "schaerfe": 70, "zeit": "z",
                                "beschreibung": "Weg.", "tags": "", "modell": ""}}}
json.dump(alt, open(ft.datei_pfad(o2), "w", encoding="utf-8"))
d = ft.lade(o2)
check("Ältere Datei mit „(unverändert)“: Beschreibung aus dem Bericht nachgetragen",
      d["fotos"][K("u.jpg")]["beschreibung"] == "Zwei Figuren an einer Wand.", d["fotos"][K("u.jpg")])
d = ft.nach_lauf(o2, [], "2026-11-23 11:00:00")
gespeichert = json.load(open(ft.datei_pfad(o2), encoding="utf-8"))
check("Nach dem Lauf: Eintrag und Häkchen des fehlenden Fotos entfernt, vorhandene bleiben",
      sorted(gespeichert["fotos"]) == sorted([K("u.jpg"), K("da.jpg")]) and not gespeichert["geprueft"], gespeichert)
check("... und die nachgetragene Beschreibung ist gespeichert",
      gespeichert["fotos"][K("u.jpg")]["beschreibung"] == "Zwei Figuren an einer Wand.")
d = {"fotos": {K("weg.jpg"): {"rel": "weg.jpg"}}, "geprueft": {}}
check("Ordner nicht erreichbar: nichts entfernt",
      ft.entferne_fehlende(os.path.join(o2, "gibt_es_nicht"), d) == 0 and K("weg.jpg") in d["fotos"])

print("3) Ganzer Lauf: Befunde gemerkt, abgehakte nicht mehr gemeldet, Neu taggen nur für gewählte Fotos")
lauf = tempfile.mkdtemp(); bilder = {}
scharf_bild = muster(); wackel_bild = muster().filter(ImageFilter.GaussianBlur(2))
for n, img in (("gut1.jpg", scharf_bild), ("gut2.jpg", scharf_bild), ("wackel.jpg", wackel_bild)):
    q = os.path.join(lauf, n); img.save(q, quality=92); bilder[os.path.normpath(q)] = {"SourceFile": q}
ft.BILD_ORDNER = lauf; ft.GPS_ZU_ORT_AUFLOESEN = False; ft.SICHERUNG_ERSTELLEN = False; ft.KI_MIN_TAGS = 3
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = ft.GLEICHES_MODELL_UEBERSPRINGEN = False
ft.NUR_ANALYSIEREN = ft.NUR_VERGLEICHEN = False; ft.VERGLEICH_NAME = ""; ft.PROBELAUF_ANZAHL = 0
ft.SPERR_DATEI = os.path.join(tempfile.mkdtemp(), "t.lock")
ft.lese_alle_metadaten = lambda o: bilder
ft.waehle_modell = lambda: "modell-a"
ft.run_exiftool = lambda args, **k: NS(stdout="[]" if "-j" in args else "    1 image files updated", stderr="")
aufrufe = []
ft.analysiere_bild = lambda pfad, *a: aufrufe.append(os.path.basename(pfad)) or ("Beschreibung.", ["Eins", "Zwei", "Drei"])
def lauf_main():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        ft.main()
    return out.getvalue()
out = lauf_main()
d = json.load(open(ft.datei_pfad(lauf), encoding="utf-8")) if os.path.exists(ft.datei_pfad(lauf)) else {}
check("Schreibender Lauf legt die Datei an", list(d.get("fotos", {})) == [K("wackel.jpg")], d)
check("Liste 'Bitte ansehen (1)' wie bisher", "Bitte ansehen (1):" in out, out[-400:])
ft.abhaken(d, [K("wackel.jpg")]); ft.speichere(lauf, d)
time.sleep(1.1)                                                  # anderer Zeitstempel für den CSV-Bericht
out = lauf_main()
check("Abgehaktes Foto (gleicher Grund) nicht mehr in der Liste", "Bitte ansehen" not in out, out[-400:])
check("... Hinweis auf abgehakte Fotos", "1 bereits abgehaktes Foto nicht aufgeführt" in out, out[-400:])
check("... Häkchen bleibt erhalten", ft.abgehakte_schluessel(ft.lade(lauf)) == {K("wackel.jpg")})

aufrufe.clear()
ft.GLEICHES_MODELL_UEBERSPRINGEN = ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = True
ft.PROBLEMBILDER_UEBERSPRINGEN = True; ft.PROBELAUF_ANZAHL = 1
ft.NUR_DATEIEN = [os.path.join(lauf, "wackel.jpg"), os.path.join(lauf, "gut2.jpg"), os.path.join(lauf, "weg.jpg")]
out = lauf_main()
check("Neu taggen: nur die gewählten Fotos gehen an die KI (trotz Probelauf 1 und Überspringen)",
      sorted(aufrufe) == ["gut2.jpg", "wackel.jpg"], aufrufe)
check("... Fortschritt zählt nur die gewählten", "[2/2]" in out and "[3/" not in out, out[-600:])
check("... Hinweis auf fehlende Fotos", "1 ausgewähltes Foto nicht (mehr) im Bilderordner" in out, out)
check("... Schalter danach wieder wie eingestellt", (ft.GLEICHES_MODELL_UEBERSPRINGEN, ft.BEREITS_GETAGGTE_UEBERSPRINGEN,
      ft.EXIFTOOL_MARKER_UEBERSPRINGEN, ft.PROBLEMBILDER_UEBERSPRINGEN, ft.PROBELAUF_ANZAHL) == (True, True, True, True, 1))
check("... NUR_DATEIEN zurückgesetzt", ft.NUR_DATEIEN is None)
ft.GLEICHES_MODELL_UEBERSPRINGEN = ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.PROBELAUF_ANZAHL = 0

vorher = open(ft.datei_pfad(lauf), encoding="utf-8").read()
ft.NUR_VERGLEICHEN = True; time.sleep(1.1)
bilder_alt = dict(bilder)
q = os.path.join(lauf, "neu_wackel.jpg"); wackel_bild.save(q); bilder[os.path.normpath(q)] = {"SourceFile": q}
out = lauf_main()
_nach = ft.lade(lauf)["fotos"]
check("Schritt 126: Vergleichsmodus merkt neue Befunde (gekennzeichnet)",
      _nach.get(K("neu_wackel.jpg"), {}).get("vergleich") is True, list(_nach))
check("... frühere Befunde bleiben", all(k in _nach for k in json.loads(vorher)["fotos"]))
check("... Liste am Laufende trotzdem vollständig", "neu_wackel.jpg  -  möglicherweise unscharf" in out
      and "wackel.jpg  -  möglicherweise unscharf" in out, out[-400:])
ft.NUR_VERGLEICHEN = False; bilder.clear(); bilder.update(bilder_alt); os.remove(q)

print("4) Oberfläche: Knöpfe, Fenster, Abhaken, Papierkorb, Neu taggen")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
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
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen"); sys.exit(1 if fail else 0)
os.environ["APPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(("INFO", a[1] if len(a) > 1 else ""))
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: meldungen.append(("FEHLER", a[1] if len(a) > 1 else ""))
ja = [True]
gui.messagebox.askyesno = lambda *a, **k: (meldungen.append(("FRAGE", a[1] if len(a) > 1 else "")), ja[0])[1]
pf = os.path.join(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()
check("Knopf 'Problemfotos' in der Aktionsleiste von „Fotos taggen“ (Schritt 151)",
      app.problem_knopf.cget("text") == "Problemfotos" and app.problem_knopf.master is app.aktionsleiste)

o = tempfile.mkdtemp(); os.makedirs(os.path.join(o, "Feier"))
for n in ("a.jpg", "b.jpg", "c.jpg", os.path.join("Feier", "d.jpg")):
    muster(400, 300).save(os.path.join(o, n))
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("a.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 90, Grenze 180)",
                               Neu_Beschreibung="Ein Haus.", Gesamte_Bereinigte_Tags="Haus, Baum", Modell="m1"),
                         zeile("b.jpg", "Aktualisiert", hinweis="möglicherweise unscharf (Schärfe 1234, Grenze 9999)"),
                         zeile("c.jpg", "Fehler KI: Zeitüberschreitung"),
                         zeile("d.jpg", "Aktualisiert", ordner="Feier",
                               hinweis="KI nennt fast nur Hauptkategorien (auch nach Nachfrage)")],
                     "2026-11-23 05:49:00")
ft.abhaken(d, [K("c.jpg")])
ft.speichere(o, d)
app.vars["BILD_ORDNER"].set(o)
pfz = app.problemfotos_oeffnen()
pfz.fenster.withdraw(); pfz.fenster.update()
def texte(eltern=""):
    # Schritt 279: Baum Grund → Ordner → Datei - alle Zeilen in Reihenfolge
    aus = []
    for i in pfz.baum.get_children(eltern):
        aus += [pfz.baum.item(i, "text")] + texte(i)
    return aus
check("Fenster zeigt 3 offene Fotos, 1 abgehakt", pfz.info.cget("text") == "3 Fotos zum Ansehen, 1 abgehakt",
      pfz.info.cget("text"))
check("Gruppen mit Anzahl, abgehaktes Foto ausgeblendet", "Möglicherweise unscharf (2)" in texte()
      and "KI nennt fast nur Hauptkategorien (1)" in texte() and not any("c.jpg" in t for t in texte()), texte())
check("Filterknöpfe mit Anzahl, leere Gruppen gesperrt", pfz.filter_knoepfe["alle"].cget("text") == "Alle (3)"
      and pfz.filter_knoepfe["fehler"].cget("text") == "Fehler (0)"
      and str(pfz.filter_knoepfe["fehler"].cget("state")) == "disabled")
werte = [pfz.baum.item(i, "values") for i in pfz.nach_id]
check("Schritt 279: nur noch Spalte „Lauf vom“ (Datum deutsch), keine Spalte „Schärfe“",
      ("23.11.2026 05:49",) in [tuple(w) for w in werte] and tuple(pfz.baum["columns"]) == ("lauf",), werte)
check("Schritt 279: Ordner als eigene Zeile, darunter nur der Dateiname", "Feier" in texte() and "d.jpg" in texte()
      and not any("\\" in t for t in texte()), texte())
_s = pfz._schrift
check("Schritt 279: „Lauf vom“ so breit wie ihr Inhalt, Spalte „Foto“ nie schmaler als die längste Zeile",
      int(pfz.baum.column("lauf", "width")) >= _s.measure("23.11.2026 05:49")
      and int(pfz.baum.column("#0", "width")) >= max(_s.measure(t) for t in texte()), (
          pfz.baum.column("lauf", "width"), pfz.baum.column("#0", "width")))
_e = next(i for i, e in pfz.nach_id.items() if e.get("schaerfe") == 1234)
pfz.baum.selection_set(_e); pfz.fenster.update()
def _getaggt(tag):
    r = pfz.details.tag_ranges(tag)
    return "".join(pfz.details.get(r[i], r[i + 1]) for i in range(0, len(r), 2))
_E = pfz.nach_id[_e]
_vorher_gruppe = _E["gruppe"]; _E["gruppe"] = "wenig"; pfz.zeige()           # Schärfe als ZUSÄTZLICHE Angabe
check("Schritt 279 (Ampel): Grund rot, Schärfe grün mit Tausenderpunkt, wenn sie passt",
      str(pfz.grund_schild.cget("bg")) == gui.gui_stil.ROT_HELL and pfz.schaerfe.winfo_manager() == "pack"
      and pfz.schaerfe.text.cget("text") == "Schärfe: 1.234 (Grenze 180) – scharf genug"
      and str(pfz.schaerfe.cget("bg")) == gui.gui_stil.GRUEN_HELL, pfz.schaerfe.text.cget("text"))
_E["schaerfe"] = 90; pfz.zeige()
check("Schritt 279 (Ampel): zusätzliche Schwäche gelb (gelber Punkt, dunkle Schrift)",
      pfz.schaerfe.text.cget("text") == "Schärfe: 90 (Grenze 180) – möglicherweise unscharf"
      and str(pfz.schaerfe.cget("bg")) == gui.gui_stil.GELB_HELL and str(pfz.schaerfe.punkt.cget("fg")) == gui.gui_stil.GELB
      and str(pfz.schaerfe.text.cget("fg")) == gui.gui_stil.TEXT, pfz.schaerfe.text.cget("text"))
_vorher_vgl = _E.get("vergleich"); _E["vergleich"] = True; pfz.zeige()
check("Vergleichslauf: blaues Info-Schild unter der Vorschau, Spalte „Lauf vom“ nur mit Datum",
      pfz.vergleich_schild.winfo_manager() == "pack"
      and pfz.vergleich_schild.text.cget("text") == "Vergleichsmodus – das Foto wurde nicht verändert"
      and str(pfz.vergleich_schild.cget("bg")) == gui.gui_stil.AKZENT_HELL
      and "Vergleich" not in pfz._lauf_text(_E), pfz.vergleich_schild.text.cget("text"))
_E["vergleich"] = _vorher_vgl
_E["schaerfe"] = 1234; _E["gruppe"] = _vorher_gruppe
a_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "a.jpg")
pfz.baum.selection_set(a_id); pfz.fenster.update()
inhalt = pfz.details.get("1.0", "end")
_chips = [c for c in pfz.details.winfo_children() if isinstance(c, gui.gui_stil.TagChips)]
check("Vorschau: Name, Beschreibung, Tags, Modell (Grund im Schild)", all(s in inhalt for s in ("a.jpg",
      "Beschreibung: Ein Haus.", "Tags:", "Modell: m1")), inhalt)
check("Schritt 299: Tags als Chips in der Vorschau (Haus, Baum)", len(_chips) == 1
      and [e["text"] for e in _chips[0].eintraege()] == ["Haus", "Baum"], [c.eintraege() for c in _chips])
check("Schritt 279 (Ampel): Schärfe ist selbst der Grund - EIN rotes Schild mit Grund und Messwert, kein zweites",
      pfz.grund_schild.text.cget("text") == "möglicherweise unscharf – Schärfe: 90 (Grenze 180)"
      and str(pfz.grund_schild.cget("bg")) == gui.gui_stil.ROT_HELL and not pfz.schaerfe.winfo_manager(),
      pfz.grund_schild.text.cget("text"))
check("Doppelklick auf das Vorschaubild öffnet das Foto (wie in der Liste)",
      any("Double" in b for b in pfz.vorschau.bind()) and str(pfz.vorschau.cget("cursor")) == "hand2",
      pfz.vorschau.bind())
check("Vorschaubild geladen", any(k[0] == os.path.join(o, "a.jpg") and v is not None for k, v in pfz.bilder.items()))
# Schritt 279 (Nutzer: Fenster kleiner gezogen - Knöpfe abgeschnitten, Liste nur ein Streifen)
_kn = pfz.knoepfe["oeffnen"].master
check("Schritt 279: Mindestgröße gemessen - die ganze Knopfleiste passt hinein",
      pfz.fenster.minsize()[0] >= _kn.winfo_reqwidth(), (pfz.fenster.minsize(), _kn.winfo_reqwidth()))
pfz._rechts.winfo_width = lambda: 300
check("Schritt 279: Vorschau wird bei wenig Platz kleiner (Seitenverhältnis bleibt)",
      pfz._mass()[0] < pfz.VORSCHAU[0] and abs(pfz._mass()[1] / pfz._mass()[0] - pfz.VORSCHAU[1] / pfz.VORSCHAU[0]) < 0.02,
      pfz._mass())
del pfz._rechts.winfo_width
pfz.filter.set("haupt"); pfz.fuelle()
check("Filter: nur eine Gruppe", texte() == ["KI nennt fast nur Hauptkategorien (1)", "Feier", "d.jpg"], texte())
pfz.filter.set("alle"); pfz.wieder_einblenden.set(True); pfz.fuelle()
check("Abgehakte wieder einblenden: grau mit '✓ geprüft'", any(t == "c.jpg   ✓ geprüft" for t in texte())
      and pfz.filter_knoepfe["alle"].cget("text") == "Alle (4)", texte())
c_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "c.jpg")
check("... Zeile ist grau markiert", "abgehakt" in pfz.baum.item(c_id, "tags"))
pfz.baum.selection_set(c_id); pfz.abhaken()
check("Noch einmal abhaken nimmt das Häkchen zurück (gespeichert)", not ft.lade(o)["geprueft"])
a_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "a.jpg")
b_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "b.jpg")
pfz.baum.selection_set((a_id, b_id)); pfz.abhaken()
check("Mehrere abhaken (gespeichert)", set(ft.lade(o)["geprueft"]) == {K("a.jpg"), K("b.jpg")})
check("Auswahl bleibt nach dem Neuaufbau erhalten", sorted(e["rel"] for e in pfz.markierte()) == ["a.jpg", "b.jpg"])
pfz.wieder_einblenden.set(False); pfz.fuelle()
check("Ohne Einblenden verschwinden sie", not any(t.startswith(("a.jpg", "b.jpg")) for t in texte()), texte())

geloescht = []
gui.db.in_papierkorb = lambda p: geloescht.append(p) or os.remove(p)
c_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == "c.jpg")
pfz.baum.selection_set(c_id); ja[0] = False; pfz.papierkorb()
check("Papierkorb: Rückfrage 'Nein' löscht nichts", not geloescht and os.path.exists(os.path.join(o, "c.jpg")))
ja[0] = True; pfz.baum.selection_set(c_id); pfz.papierkorb()
check("Papierkorb: Foto weg, Eintrag entfernt", geloescht == [os.path.join(o, "c.jpg")]
      and K("c.jpg") not in ft.lade(o)["fotos"] and not any("c.jpg" in t for t in texte()))
check("... Rückfrage nennt Anzahl und Datei", any(m[0] == "FRAGE" and "1 Foto in den Papierkorb" in m[1]
      and "c.jpg" in m[1] for m in meldungen), meldungen)

gestartet = []
alt_starten = app.starten
app.starten = lambda nur_dateien=None: gestartet.append(nur_dateien)
d_id = next(i for i, e in pfz.nach_id.items() if e["rel"] == r"Feier\d.jpg")
pfz.baum.selection_set(d_id); pfz.neu_taggen()
check("Neu taggen startet einen Lauf nur mit dem markierten Foto", gestartet == [[os.path.join(o, "Feier", "d.jpg")]],
      gestartet)
app.starten = alt_starten

start_fragen, gestartet = [], []
ft.ki_bereit = lambda **k: None           # Schritt 260: KI-Server „antwortet“ (sonst echte Verbindung)
gui.finde_exiftool = lambda w="": ("exiftool", "13.64")
gui.waehle_knopf = lambda eltern, text, optionen, **k: start_fragen.append(text) or optionen[0][1]
app.lauf.starte = lambda ziel=None: gestartet.append((ft.NUR_DATEIEN, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN))
app.vars["NUR_VERGLEICHEN"].set(True)
app.starten(nur_dateien=[os.path.join(o, "a.jpg")])
check("starten(nur_dateien): immer schreibender Lauf, nur diese Fotos",
      gestartet == [([os.path.join(o, "a.jpg")], False, False)], gestartet)
check("... Rückfrage nennt 'Neu taggen: 1 ausgewähltes Foto'", start_fragen and "Neu taggen: 1 ausgewähltes Foto"
      in start_fragen[-1], start_fragen)
app.vars["NUR_VERGLEICHEN"].set(False); gestartet.clear()
app.starten()
check("Normaler Start setzt NUR_DATEIEN zurück", gestartet and gestartet[-1][0] is None, gestartet)
# Schritt 260: KI-Server nicht erreichbar -> Hinweis VOR der Start-Rückfrage, „Lauf abbrechen“ startet nichts
_ki_fragen = []
ft.ki_bereit = lambda **k: ("nicht_erreichbar", "Connection error.")
_alt_knopf = gui.waehle_knopf
gui.waehle_knopf = lambda eltern, text, optionen, **k: _ki_fragen.append((k.get("kopf"), text)) or optionen[-1][1]
gestartet.clear()
app.starten(nur_dateien=[os.path.join(o, "a.jpg")])
check("KI nicht erreichbar: Hinweis kommt, „Lauf abbrechen“ startet keinen Lauf, NUR_DATEIEN zurückgesetzt",
      not gestartet and ft.NUR_DATEIEN is None and len(_ki_fragen) == 1
      and _ki_fragen[0][0] == "KI-Modell nicht erreichbar", (gestartet, _ki_fragen))
_ki_fragen.clear()
app.vars["NUR_ANALYSIEREN"].set(True)
app.starten()
check("„Nur analysieren“ braucht keine KI: keine Prüfung, Lauf startet", gestartet and not _ki_fragen, (gestartet, _ki_fragen))
app.vars["NUR_ANALYSIEREN"].set(False); gestartet.clear()
ft.ki_bereit = lambda **k: None
gui.waehle_knopf = _alt_knopf
# Schritt 99: neuer Ordner mit unsauberen Namen -> Tipp „Ordner bereinigen“ und Knopf „Zuerst Ordner bereinigen“
_ober = tempfile.mkdtemp()
_neu = os.path.join(_ober, "Unterordner"); os.makedirs(_neu)
for _n in ("Foto (1).jpg", "IMG 2.jpg", "sauber.jpg", "notiz (1).txt"):
    open(os.path.join(_neu, _n), "wb").close()
# Schritt 100: KI-Protokoll im OBERordner (Lauf über den Oberordner), das diese Fotos nicht kennt -> Tipp trotzdem
json.dump({os.path.join("anderer", "x.jpg"): {"subject": []}},
          open(os.path.join(_ober, "_Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
check("bereinigen_vorschlag zählt nur unsaubere Bild-/Videonamen", gui.bereinigen_vorschlag(_neu) == 2,
      gui.bereinigen_vorschlag(_neu))
_alt_ordner = app.vars["BILD_ORDNER"].get()
app.vars["BILD_ORDNER"].set(_neu)
_knoepfe = []
gui.waehle_knopf = lambda eltern, text, opt, **k: (start_fragen.append(text), _knoepfe.append([b for b, _ in opt]))[0] \
    or "bereinigen"
start_fragen.clear(); gestartet.clear(); app.zeige_reiter("Fotos taggen")
app.starten()
check("Neuer Ordner (trotz KI-Protokoll im Oberordner): Tipp mit Anzahl in der Start-Rückfrage", start_fragen
      and "2 noch nicht getaggte Dateien haben" in start_fragen[-1], start_fragen)
check("... Knöpfe Starten / Zuerst Ordner bereinigen / Abbrechen (erster je nach Sicherung)",
      _knoepfe and _knoepfe[-1][0] in ("Starten", gui.START_OHNE_SICHERUNG)
      and _knoepfe[-1][1:] == ["Zuerst Ordner bereinigen", "Abbrechen"], _knoepfe)
check("„Zuerst Ordner bereinigen“: kein Lauf, Wechsel zum Reiter", not gestartet
      and app._reiter_name() == "Ordner bereinigen", (gestartet, app._reiter_name()))
json.dump({os.path.join("Unterordner", "foto (1).jpg"): {"subject": []}},
          open(os.path.join(_ober, "_Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
check("Getaggtes Foto (im Protokoll des Oberordners) zählt nicht mehr", gui.bereinigen_vorschlag(_neu) == 1,
      gui.bereinigen_vorschlag(_neu))
json.dump({"img 2.jpg": {"subject": []}}, open(os.path.join(_neu, "_Fotiqueta_KI_Tags.json"), "w", encoding="utf-8"))
check("Alle unsauberen Fotos getaggt (Protokolle im Ordner und darüber): kein Tipp", gui.bereinigen_vorschlag(_neu) == 0,
      gui.bereinigen_vorschlag(_neu))
app.vars["BILD_ORDNER"].set(_alt_ordner); app.zeige_reiter("Fotos taggen")
app.lauf_info, app.lauf_modus = {}, "normal"
gui.waehle_knopf = lambda *a, **k: None

zweites = app.problemfotos_oeffnen()
check("Zweiter Aufruf holt dasselbe Fenster nach vorne", zweites is pfz)
pfz.schliessen()
check("Schließen räumt auf", app.problem_fenster is None)
app.vars["BILD_ORDNER"].set(os.path.join(o, "gibtsnicht"))
meldungen.clear()
check("Nicht vorhandener Ordner: Hinweis statt Fenster", app.problemfotos_oeffnen() is None
      and meldungen and meldungen[0][0] == "INFO")

text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 2", "ansehen": 2}, "vergleich", True)
check("Zusammenfassung Vergleichsmodus: ohne Verweis auf das Fenster", "Problemfotos" not in text, text)
text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 2", "ansehen": 2}, "normal", True)
check("Zusammenfassung normal: Verweis auf 'Problemfotos ansehen'", "„Problemfotos ansehen“" in text, text)
optionen = []
gui.waehle_knopf = lambda eltern, text, opt, **k: optionen.append([o_[0] for o_ in opt]) or None
app.lauf_info, app.lauf_modus = {"ergebnis": "Ergebnis: Vergleich: 2", "ansehen": 2}, "vergleich"
app.zeige_zusammenfassung("1 min", False)
check("Vergleichsmodus: kein Knopf 'Problemfotos ansehen' (nichts gemerkt)", optionen == [["OK"]], optionen)
for k in ("UNSCHAERFE_GRENZE", "UNSCHAERFE_HINWEIS", "PROBLEMBILDER_UEBERSPRINGEN", "KI_MIN_TAGS", "HAUPTKATEGORIEN"):
    hilfe = next(f[3] for f in gui.FELDER if f[0] == k)
    check(f"Hinweistext {k} verweist auf das Fenster „Problemfotos“", "„Problemfotos“" in hilfe, hilfe)

print("5) Ordner bereinigen: Umbenennen stellt Problemfotos um, Aufräumen merkt sie vorher")
o = tempfile.mkdtemp(); os.makedirs(os.path.join(o, "Feier"))
for n in ("IMG (1).jpg", os.path.join("Feier", "DSC (2).jpg"), "gut.jpg"):
    muster(200, 150).save(os.path.join(o, n))
d = ft.leer()
ft.uebernehme_zeilen(d, [zeile("IMG (1).jpg", "Fehler KI: x"), zeile("DSC (2).jpg", "Fehler KI: y", ordner="Feier")],
                     "2026-11-23 06:00:00")
ft.abhaken(d, [K("IMG (1).jpg")]); ft.speichere(o, d)
db = gui.db
erledigt = [{"Ordner": o, "Alt": "IMG (1).jpg", "Neu": "IMG.jpg"},
            {"Ordner": os.path.join(o, "Feier"), "Alt": "DSC (2).jpg", "Neu": "DSC.jpg"}]
for z_ in erledigt:
    os.rename(os.path.join(z_["Ordner"], z_["Alt"]), os.path.join(z_["Ordner"], z_["Neu"]))
check("Umbenennen: zwei Einträge umgestellt", db.stelle_problemfotos_um(erledigt, o) == 2)
d = ft.lade(o)
check("... neue Schlüssel und Schreibweise, Häkchen mitgenommen", sorted(e["rel"] for e in d["fotos"].values())
      == ["Feier\\DSC.jpg", "IMG.jpg"] and ft.abgehakte_schluessel(d) == {K("IMG.jpg")}, d)
check("... Fotos weiter im Fenster sichtbar", len(ft.eintraege(d, o)) == 2)
zurueck = [{"Ordner": z_["Ordner"], "Alt": z_["Neu"], "Neu": z_["Alt"]} for z_ in erledigt]
check("Rückgängig stellt zurück", db.stelle_problemfotos_um(zurueck, o) == 2
      and K("IMG (1).jpg") in ft.lade(o)["fotos"] and K("IMG (1).jpg") in ft.lade(o)["geprueft"])
leer_ordner = tempfile.mkdtemp()
check("Ordner ohne Datei: nichts zu tun, kein Fehler", db.stelle_problemfotos_um(
      [{"Ordner": leer_ordner, "Alt": "a.jpg", "Neu": "b.jpg"}], leer_ordner) == 0
      and not os.path.exists(ft.datei_pfad(leer_ordner)))

o2 = tempfile.mkdtemp(); muster(200, 150).save(os.path.join(o2, "a.jpg"))
bericht(o2, "_Tagging_Auswertung_2026-11-01_10-00-00.csv", [zeile("a.jpg", "Fehler KI: alt")])
bericht(o2, "_Tagging_Auswertung_2026-11-02_10-00-00.csv", [zeile("b.jpg", "Aktualisiert")])
plan = db.plane_berichte(o2)[0]
with contextlib.redirect_stdout(io.StringIO()) as aus:
    gui.problemfotos_merken(plan)
check("Vor dem Aufräumen: Problemfotos aus den alten Berichten gemerkt", K("a.jpg") in ft.lade(o2)["fotos"]
      and os.path.exists(ft.datei_pfad(o2)) and "gemerkt (1)" in aus.getvalue(), aus.getvalue())
with contextlib.redirect_stdout(io.StringIO()):
    db.berichte_aufraeumen(o2, plan)
check("... nach dem Aufräumen weiter da", K("a.jpg") in ft.lade(o2)["fotos"]
      and not os.path.exists(os.path.join(o2, "_Tagging_Auswertung_2026-11-01_10-00-00.csv")))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
