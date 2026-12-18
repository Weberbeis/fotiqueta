# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 328 (Nutzer 13.12.2026): Lauf-Übersicht - Vorher/Nachher je Foto, Zusammenfassung, Problemfotos; HTML neben
# dem CSV-Bericht (maskiert, ohne Skript), ein- und ausschaltbar, Aufräumen „ältere“ oder „alle“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, re, time, tempfile, importlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec)
sys.modules["Fotiqueta_kern"] = ft
spec.loader.exec_module(ft)
sys.path.insert(0, paket)
U = sys.modules["ft_uebersicht"]
E = sys.modules["ft_einstellungen"]
S = sys.modules["ft_sprache"]
tmp = tempfile.mkdtemp()


def quelltext(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


def zeile(**w):
    z = {k: "" for k in E.SPALTEN}
    z.update(w)
    return z


ordner = os.path.join(tmp, "Fotos")
os.makedirs(os.path.join(ordner, "Urlaub 2026"))
zeilen = [
    zeile(Zeitpunkt="2026-12-13 06:00:00", Ordner=".", Dateiname="a.jpg", Status="Aktualisiert",
          Vorher_Tags_und_Personen="Urlaub, Luna, Baum", Vorher_Beschreibung="",
          Gesamte_Bereinigte_Tags="Urlaub, Hund, See, Steg, Musterdorf", KI_Tags_entfernt="Baum",
          Neu_Beschreibung="Ein Hund am See.", Modell="qwen3-vl-8b", Ermittelter_Ort="Musterdorf",
          Vollstaendiger_Pfad=os.path.join(ordner, "a.jpg")),
    zeile(Zeitpunkt="2026-12-13 06:00:05", Ordner="Urlaub 2026", Dateiname="b c.jpg", Status="Aktualisiert",
          Vorher_Tags_und_Personen="", Vorher_Beschreibung="eigene",
          Gesamte_Bereinigte_Tags="Hund, <script>alert(1)</script>", Neu_Beschreibung="(unverändert)",
          Modell="qwen3-vl-8b", Hinweis="möglicherweise unscharf (Schärfe 12, Grenze 40)",
          Vollstaendiger_Pfad=os.path.join(ordner, "Urlaub 2026", "b c.jpg")),
    zeile(Zeitpunkt="2026-12-13 06:00:09", Ordner=".", Dateiname="c.jpg", Status="Unverändert",
          Vorher_Tags_und_Personen="Hund", Gesamte_Bereinigte_Tags="Hund"),
    zeile(Zeitpunkt="2026-12-13 06:00:10", Ordner=".", Dateiname="d.jpg",
          Status="Übersprungen (bereits getaggt / digiKam)", Vorher_Tags_und_Personen="Thunfisch"),
    zeile(Zeitpunkt="2026-12-13 06:12:10", Ordner=".", Dateiname="e.jpg", Status="Fehler KI: Zeitüberschreitung",
          Vorher_Beschreibung="<img src=x onerror=alert(1)>"),
]

print("1) Bericht und Übersicht am Laufende (Kern)")
check("Einstellung UEBERSICHT_ERSTELLEN gibt es, Standard an", getattr(E, "UEBERSICHT_ERSTELLEN", None) is True)
alt_vn, alt_va = E.NUR_VERGLEICHEN, E.NUR_ANALYSIEREN
E.NUR_VERGLEICHEN = E.NUR_ANALYSIEREN = False
zeilen_aus = []
alt_zeile = ft.ft_ausgabe.zeile if hasattr(ft, "ft_ausgabe") else None
A = sys.modules["ft_ausgabe"]
gemerkt = A.zeile


def merke(text, **k):
    zeilen_aus.append((text, k))
    return gemerkt(text, **k)


A.zeile = merke
try:
    csv_pfad = ft.speichere_csv_bericht(zeilen, ordner)
    check("speichere_csv_bericht gibt den Pfad zurück", csv_pfad and os.path.isfile(csv_pfad), csv_pfad)
    html_pfad = ft.speichere_uebersicht(csv_pfad)
finally:
    A.zeile = gemerkt
    E.NUR_VERGLEICHEN, E.NUR_ANALYSIEREN = alt_vn, alt_va
check("HTML liegt neben dem Bericht (gleicher Name, .html)", html_pfad == os.path.splitext(csv_pfad)[0] + ".html"
      and os.path.isfile(html_pfad), html_pfad)
check("Ausgabezeile mit Kennung art=uebersicht und csv", any(k.get("art") == "uebersicht" and k.get("csv") == csv_pfad
                                                             for _, k in zeilen_aus), zeilen_aus[-2:])
kern = quelltext("Fotiqueta_kern.py")
check("Kern schreibt die Übersicht nur mit CSV, eingeschaltet und nicht im Analysemodus",
      "if csv_pfad and E.UEBERSICHT_ERSTELLEN and not E.NUR_ANALYSIEREN:" in kern)
check("Fehler beim Schreiben stört den Lauf nicht (Warnung)", "uebersicht_fehler" in kern)

print("2) Auswertung: vorher/nachher, neu/entfernt, Problemfotos, Zusammenfassung")
d = U.lade_lauf(csv_pfad)
f = {x["datei"]: x for x in d["fotos"]}
a = f["a.jpg"]
check("a: neu = Hund, See, Steg, Musterdorf", a["neu"] == ["Hund", "See", "Steg", "Musterdorf"], a["neu"])
check("a: entfernt = Baum (aus KI_Tags_entfernt)", a["weg"] == ["Baum"], a["weg"])
check("a: Person aus „vorher“ bleibt nachher stehen", "Luna" in a["nachher"] and "Baum" not in a["nachher"], a["nachher"])
check("a: Beschreibung neu", a["beschr_nachher"] == "Ein Hund am See." and a["beschr_geaendert"])
check("a: Ort", a["ort"] == "Musterdorf", a["ort"])
b = f["b c.jpg"]
check("b: „(unverändert)“ = Beschreibung bleibt", b["beschr_nachher"] == "eigene" and not b["beschr_geaendert"])
check("b: unscharf = Problemfoto (Hinweis)", bool(b["problem"]) and b["problem_stufe"] == "warnung", b["problem"])
check("b: Unterordner", b["ordner"] == "Urlaub 2026" and b["rel"] == os.path.join("Urlaub 2026", "b c.jpg"))
check("c: unverändert ohne neue Tags", f["c.jpg"]["art"] == "unveraendert" and not f["c.jpg"]["neu"])
check("d: übersprungen - nachher wie vorher", f["d.jpg"]["art"] == "uebersprungen"
      and f["d.jpg"]["nachher"] == ["Thunfisch"])
check("e: Fehler = Problemfoto rot", f["e.jpg"]["art"] == "fehler" and f["e.jpg"]["problem_stufe"] == "fehler")
check("Problemfotos: b und e", sorted(x["datei"] for x in d["problemfotos"]) == ["b c.jpg", "e.jpg"])
check("Häufigste neue Tags: Hund 2×", d["tags"][0] == ("Hund", 2), d["tags"][:3])
check("Ortstags getrennt vom Inhalt (Schritt 330)", ("Musterdorf", 1) in d["orte"]
      and "Musterdorf" not in [t for t, _ in d["tags"]], (d["orte"], d["tags"]))
check("Zählung je Art", d["arten"]["geaendert"] == 2 and d["arten"]["fehler"] == 1, dict(d["arten"]))
check("Dauer aus erstem/letztem Zeitpunkt", U.dauer_text(d) == "12 min", U.dauer_text(d))
zf = {s: w for s, _, w in U.zusammenfassung_zeilen(d)}
check("Zusammenfassung: Fotos, Problemfotos, Tags", zf.get("fotos") == "5" and zf.get("problemfotos") == "2"
      and "tags" in zf, zf)
check("Gruppierung: Lauf-Ordner zuerst", [o for o, _ in U.nach_ordnern(d["fotos"])] == [".", "Urlaub 2026"])

print("3) HTML: maskiert, ohne Skript, relative Links")
with open(html_pfad, encoding="utf-8") as fh:
    h = fh.read()
check("kein <script> und kein onerror aus fremden Tags/Beschreibungen", "<script" not in h.lower()
      and "<img src=x" not in h.lower(), re.findall(r"<script[^>]*>", h)[:2])
check("Tag maskiert sichtbar", "&lt;script&gt;alert(1)&lt;/script&gt;" in h)
check("Content-Security-Policy verbietet Skripte", "default-src 'none'" in h and "script-src" not in h)
check("relativer Link mit Leerzeichen kodiert", 'href="Urlaub%202026/b%20c.jpg"' in h, re.findall(r'href="[^"]*b%20c[^"]*"', h))
check("Abschnitte: Zusammenfassung, Problemfotos, Vorher/Nachher",
      all(S.text("uebersicht", "html", k) in h for k in ("zusammenfassung", "je_foto")))
check("Neue Tags grün markiert, entfernte durchgestrichen", 'class="chip neu">Hund' in h and 'class="chip weg">Baum' in h)
check("Zusammenfassung: häufigste Tags im normalen Tag-Design (Schritt 331)",
      '<span class="chip">Hund<span class="zahl">' in h, h[:0])
check("Sprungliste bei mehreren Ordnern", 'href="#o1"' in h)

print("4) Vorschaubilder (nur auf Wunsch)")
try:
    from PIL import Image
    Image.new("RGB", (3000, 2000), (90, 140, 200)).save(os.path.join(ordner, "a.jpg"), quality=90)
    daten_url = U.vorschau_daten(os.path.join(ordner, "a.jpg"))
    check("Vorschau als data:image/jpeg", daten_url.startswith("data:image/jpeg;base64,"))
    mit = U.html_text(d, mit_vorschau=True)
    check("HTML mit Vorschau enthält das Bild", daten_url in mit)
    print(f"  INFO Vorschaubild (einfarbig, {U.VORSCHAU_KANTE} px): {len(daten_url) // 1024} KB in der HTML-Datei")
except ImportError:
    print("  INFO Pillow fehlt - Vorschau nicht geprüft")
check("ohne Vorschau keine data:-Bilder", "data:image" not in U.html_text(d, mit_vorschau=False))
check("fehlendes Foto: keine Vorschau, kein Fehler", U.vorschau_daten(os.path.join(ordner, "gibts_nicht.jpg")) == "")

print("5) Läufe im Ordner, Aufräumen „ältere“/„alle“")
unter = os.path.join(ordner, "Urlaub 2026")
for o, stempel in ((ordner, "2026-12-01_10-00-00"), (ordner, "2026-11-01_10-00-00"), (unter, "2026-12-05_09-00-00")):
    with open(os.path.join(o, f"_Tagging_Auswertung_{stempel}.html"), "w", encoding="utf-8") as fh:
        fh.write("<html></html>")
with open(os.path.join(ordner, "eigene_seite.html"), "w", encoding="utf-8") as fh:
    fh.write("x")
aeltere, bleiben = U.plane_uebersichten_loeschen(ordner, nur_aeltere=True)
check("ältere: je Ordner bleibt die neueste", sorted(os.path.basename(p) for p in aeltere)
      == ["_Tagging_Auswertung_2026-11-01_10-00-00.html", "_Tagging_Auswertung_2026-12-01_10-00-00.html"], aeltere)
check("neueste bleibt (Lauf-Ordner: die von heute, Unterordner: die einzige)",
      sorted(os.path.basename(p) for p in bleiben) == sorted(
          [os.path.basename(html_pfad), "_Tagging_Auswertung_2026-12-05_09-00-00.html"]), bleiben)
alle, nichts = U.plane_uebersichten_loeschen(ordner, nur_aeltere=False)
check("alle: 4 Übersichten, fremde HTML-Dateien nie", len(alle) == 4 and not nichts
      and not any(p.endswith("eigene_seite.html") for p in alle), alle)
check("CSV-Berichte sind nie dabei", not any(p.endswith(".csv") for p in alle))
laeufe = U.laeufe_im_ordner(ordner)
check("Läufe im Ordner: der CSV-Bericht, neuester zuerst", [p for _, _, p in laeufe] == [csv_pfad], laeufe)

print("6) Oberfläche (Quelltext): Häkchen, Knöpfe, Fenster, Aufräumen")
check("Einstellung im Reiter „Durchlauf“ (Ablauf)", '("UEBERSICHT_ERSTELLEN", "bool", "Fotos taggen")'
      in quelltext("gui_einstellungen.py") and 'self.kurzfeld(hz, "UEBERSICHT_ERSTELLEN"' in quelltext("gui_seite_einstellungen.py"))   # Schritt 333: eine Zeile
check("Start-Rückfrage nennt die Lauf-Übersicht", '_feld_text("UEBERSICHT_ERSTELLEN")' in quelltext("gui_texte.py"))
check("Im Analysemodus ausgegraut", 'aus.add("UEBERSICHT_ERSTELLEN")' in quelltext("gui_seite_taggen.py"))
check("Knopf „Lauf-Übersicht“ auf der Seite „Fotos taggen“", "self.lauf_uebersicht_oeffnen" in quelltext("gui_seite_taggen.py"))
check("Meldung am Laufende: „Übersicht ansehen“", '"abschluss", "uebersicht"' in quelltext("gui_lauf.py"))
_gl = quelltext("gui_lauf.py")
check("Schritt 334/401: Fenster aus der Meldung öffnen und nach vorne holen (die Meldung tritt zurück: test_v94)",
      'lambda: self.abschluss_fenster_oeffnen("uebersicht", bericht)' in _gl
      and "gui_dialoge.werkzeug_vorne(fenster)" in _gl
      and 'self.abschluss_fenster_oeffnen("uebersicht", lauf["csv"])' in _gl)
gu = quelltext("gui_uebersicht.py")
check("Fenster: Tag-Editor, Foto öffnen, Explorer, Browser, CSV", all(f'("{k}"' in gu or f'"{k}", self.' in gu
                                                                      for k in ("tageditor", "oeffnen", "explorer", "browser", "csv")))
check("Fenster öffnet über dem Hauptfenster (Regel 9)", "gui_dialoge.ueber_hauptfenster(" in gu)
check("„Alte Berichte aufräumen“ fragt „ältere“ oder „alle“", '"knopf_aeltere"' in quelltext("gui_seite_bereinigen.py")
      and '"knopf_alle"' in quelltext("gui_seite_bereinigen.py"))

print("6b) Lauf über Nacht (Schritt 332): beim nächsten Start einmal fragen")
from datetime import datetime as _dt
os.environ["APPDATA"] = os.path.join(tmp, "AppData")
U.merke_lauf_vor_herunterfahren(csv_pfad, _dt(2026, 12, 13, 3, 12))
l1 = U.hole_lauf_nach_herunterfahren()
check("gemerkt: Bericht und Zeit", l1 == {"csv": os.path.abspath(csv_pfad), "ende": "2026-12-13 03:12:00",
                                         "zusammenfassung": None}, l1)
check("nur EINMAL (Merkdatei danach weg)", U.hole_lauf_nach_herunterfahren() is None)
U.merke_lauf_vor_herunterfahren(csv_pfad)
U.vergiss_lauf_vor_herunterfahren()
check("Herunterfahren abgebrochen: nicht fragen", U.hole_lauf_nach_herunterfahren() is None)
U.merke_lauf_vor_herunterfahren(os.path.join(tmp, "weg.csv"))
check("Bericht nicht mehr da: nicht fragen", U.hole_lauf_nach_herunterfahren() is None)
U.merke_lauf_vor_herunterfahren(None)
check("ohne CSV-Bericht: nichts gemerkt", U.hole_lauf_nach_herunterfahren() is None)
# Schritt 336: die ganze Zusammenfassung am Laufende mit merken (auch ohne CSV-Bericht)
_zf = {"info": {"ergebnis": "Aktualisiert: 322", "ansehen": 19, "fehler": 1, "aktualisiert": 322, "csv": csv_pfad,
                "gesichert": 322, "fremd": object()}, "modus": "normal", "sicherung_an": True, "dauer": "34 min",
       "gestoppt": False, "ordner": tmp}
U.merke_lauf_vor_herunterfahren(csv_pfad, _dt(2026, 12, 13, 9, 11), zusammenfassung=_zf)
l2 = U.hole_lauf_nach_herunterfahren()
z2 = (l2 or {}).get("zusammenfassung") or {}
check("Schritt 336: Zusammenfassung gemerkt (Ergebnis, Problemfotos, Dauer, Ordner)",
      z2.get("info", {}).get("ansehen") == 19 and z2.get("dauer") == "34 min" and z2.get("ordner") == tmp
      and z2.get("modus") == "normal", l2)
check("… nur Texte/Zahlen (kein fremdes Objekt in der Merkdatei)", "fremd" not in z2.get("info", {}))
_zf["info"] = {"ergebnis": "Aktualisiert: 2", "ansehen": 1}
U.merke_lauf_vor_herunterfahren(None, zusammenfassung=_zf)
l3 = U.hole_lauf_nach_herunterfahren()
check("… auch ohne CSV-Bericht (dann ohne „Übersicht ansehen“)", l3 and l3["csv"] == "" and l3["zusammenfassung"], l3)
_zf["info"] = {"ergebnis": "x", "csv": os.path.join(tmp, "weg.csv")}
U.merke_lauf_vor_herunterfahren(os.path.join(tmp, "weg.csv"), zusammenfassung=_zf)
l4 = U.hole_lauf_nach_herunterfahren()
check("… Bericht inzwischen gelöscht: Zusammenfassung ja, Knopf „Übersicht“ nein",
      l4 and l4["csv"] == "" and "csv" not in l4["zusammenfassung"]["info"], l4)
check("Oberfläche: dieselbe Zusammenfassung wie am Laufende, mit Vorspann und Ordner des Laufs",
      "self.zeige_zusammenfassung(z[\"dauer\"], z[\"gestoppt\"], gemerkt=z, vorspann=vorspann)" in quelltext("gui_lauf.py")
      and "def problemfotos_oeffnen(self, ordner=None)" in quelltext("gui_haupt.py"))
j = _dt(2026, 12, 13, 8, 0)
check("„heute Nacht um 03:12“", U.wann_text("2026-12-13 03:12:00", j) == "heute Nacht um 03:12",
      U.wann_text("2026-12-13 03:12:00", j))
check("„gestern um 23:40“", U.wann_text("2026-12-12 23:40:00", j) == "gestern um 23:40")
check("„heute um 07:30“", U.wann_text("2026-12-13 07:30:00", j) == "heute um 07:30")
check("älter: mit Datum", U.wann_text("2026-12-10 22:10:00", j).startswith("am 10.12.2026"), U.wann_text("2026-12-10 22:10:00", j))
gl = quelltext("gui_lauf.py")
check("Oberfläche: merken beim Herunterfahren, vergessen beim Abbrechen, Frage beim Start",
      "merke_lauf_vor_herunterfahren" in gl and "vergiss_lauf_vor_herunterfahren" in gl
      and "self.nacht_lauf_melden" in quelltext("gui_haupt.py"))

print("7) Texte in de/en/es")
for sprache in ("en", "es"):
    S.SPRACHE = sprache
    t = U.status_text("Übersprungen (bereits getaggt / digiKam)")
    check(f"{sprache}: Grund übersetzt", "getaggt" not in t and t, t)
S.SPRACHE = "de"

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
