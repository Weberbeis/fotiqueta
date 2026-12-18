# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritte 111-115 (Vorhaben vor der nächsten Freigabe): Stoppen beim Einlesen + Restzeit + Ergebniszeile (111),
# Ortsdaten eindeutig je Foto (112), eigene Synonyme auf vorhandene Tags (113), Ordner-Angaben (114), Ausgabe zeigt
# immer die laufende Aufgabe (115).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, time, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_zahlen, ft_ort, ft_ordnerangaben as OA, ft_exiftool, ft_tags
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Schritt 111: Restzeit eher zu hoch, nur sinken; „gleich fertig“; Tausenderpunkt")
uhr = ft_zahlen.Restzeit()
r1 = uhr.schaetze(100, 50, 3135)                      # 2 s je Foto -> 6.170 s roh, mit Aufschlag 7.404 s
check("Erste Schätzung mit 20 % Aufschlag", abs(r1 - 2 * 3085 * 1.2) < 1, r1)
r2 = uhr.schaetze(210, 100, 3135)                     # etwas langsamer (2,1 s) -> roh 7.648 s, bisher 7.294 s
check("Leicht langsamer: Schätzung steigt NICHT", r2 <= r1 - 100, (r1, r2))
r3 = uhr.schaetze(600, 150, 3135)                     # deutlich langsamer (4 s) -> roh 14.328 s > 1,25 x bisher
check("Deutlich langsamer: nach oben korrigiert", r3 > r2 * 1.25, (r2, r3))
# Schritt 182: wird es nach und nach langsamer, darf die Anzeige nicht unter die gemessene Schätzung fallen
uhr = ft_zahlen.Restzeit()
_t, _anz = 0.0, []
for _n in range(1, 45):                                 # Pakete werden langsamer: 4 s, 4,2 s, 4,4 s …
    _t += 4 + 0.2 * _n
    _anz.append((uhr.schaetze(_t, _n, 45), _t / _n * (45 - _n)))
check("Langsamer werdend: Anzeige nie unter der gemessenen Restzeit", all(a >= m - 0.01 for a, m in _anz),
      [(round(a), round(m)) for a, m in _anz if a < m - 0.01][:3])
check("„gleich fertig“ unter 1 min", ft_zahlen.restzeit_text(30) == "gleich fertig")
check("„noch ca. 14 min“", ft_zahlen.restzeit_text(14 * 60 + 10) == "noch ca. 14 min")
check("über 1 h: „noch ca. 1 h 20 min“", ft_zahlen.restzeit_text(80 * 60) == "noch ca. 1 h 20 min")
# Schritt 136: ab 60 min immer in Stunden, volle Stunden ohne „0 min“, nie „1 h 60 min“
check("minuten_text: 59 min / 1 h / 1 h 12 min / 2 h",
      [ft_zahlen.minuten_text(m) for m in (59, 60, 72, 120)] == ["59 min", "1 h", "1 h 12 min", "2 h"],
      [ft_zahlen.minuten_text(m) for m in (59, 60, 72, 120)])
check("Restzeit 59,6 min wird „noch ca. 1 h“ (nicht „60 min“)", ft_zahlen.restzeit_text(59.6 * 60) == "noch ca. 1 h",
      ft_zahlen.restzeit_text(59.6 * 60))
import inspect, ft_gesichter
quelle = inspect.getsource(ft_gesichter.lerne_bibliothek) + inspect.getsource(ft_gesichter.OrdnerDaten.suche)
check("Fortschritt „Gesichter lernen/suchen“ mit Tausenderpunkt (z(nr)/z(len))",
      "nr=z(nr), gesamt=z(len(zu_tun))" in quelle and "noch ca. {rest" not in quelle)     # Schritt 227: Sprachdatei

# Stoppen während des Einlesens: ExifTool-Attrappe, die lange braucht
if os.name == "nt":
    tmp = tempfile.mkdtemp()
    haenger = os.path.join(tmp, "haenger.bat")
    with open(haenger, "w") as f:
        f.write("@echo off\r\nping -n 30 127.0.0.1 >nul\r\n")
    alt_et, E.EXIFTOOL = E.EXIFTOOL, haenger
    start = time.time()
    try:
        ft_exiftool.run_exiftool(["-ver"], abbruch=lambda: time.time() - start > 1)
        ergebnis = "kein Abbruch"
    except ft_exiftool.ExifToolAbgebrochen:
        ergebnis = "abgebrochen"
    finally:
        E.EXIFTOOL = alt_et
    dauer = time.time() - start
    check("ExifTool wird beim Stoppen sofort beendet (nicht erst nach 30 s)", ergebnis == "abgebrochen" and dauer < 10,
          (ergebnis, round(dauer, 1)))

# „Namen lernen“: Stopp schon beim Einlesen -> Lernsammlung unverändert, ehrliche Ergebniszeile
alt_lr = ft_gesichter.lies_rahmen
def lies_abbruch(*a, **k):
    raise ft_exiftool.ExifToolAbgebrochen("Test")
ft_gesichter.lies_rahmen = lies_abbruch
try:
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        erg = ft_gesichter.lerne_bibliothek(tempfile.mkdtemp(), abbruch=lambda: True)
finally:
    ft_gesichter.lies_rahmen = alt_lr
check("Stopp beim Einlesen: nichts gelesen, zu_lernen unbekannt (None)", erg[:2] == (0, None), erg)
check("... Meldung „beim Einlesen der vorhandenen Namen“", "beim Einlesen der vorhandenen Namen" in aus.getvalue(),
      aus.getvalue())
try:
    import Fotiqueta as gui
except Exception as e:                                   # ohne tkinter
    gui = None
    print(f"  (Oberfläche nicht ladbar: {e} - GUI-Teile übersprungen)")
if gui:
    check("Ergebniszeile beim Stoppen: „0 von 3.135 Fotos gelesen – gestoppt“",
          "(0 von 3.135 Fotos gelesen – gestoppt" in gui.lern_ergebnis(0, 3135, 4721, 83), gui.lern_ergebnis(0, 3135, 4721, 83))
    check("Ergebniszeile vollständig: „3.135 Fotos neu gelesen“",
          gui.lern_ergebnis(3135, 3135, 4721, 83).endswith("(3.135 Fotos neu gelesen)."))
    check("Ergebniszeile Stopp beim Einlesen", "gestoppt beim Einlesen" in gui.lern_ergebnis(0, None, 31, 3))
    check("Ergebniszeile ohne neue Fotos", "keine neuen oder geänderten Fotos" in gui.lern_ergebnis(0, 0, 31, 3))

print("2) Schritt 112: Ortsdaten eindeutig je Foto")
check("Foto ohne GPS", ft_ort.ort_zusatz_anzeige("kein GPS im Foto", None) == " | Foto ohne GPS")
check("Ortsauflösung aus", ft_ort.ort_zusatz_anzeige("Ortsauflösung aus", None) == " | Ortsauflösung aus")
check("Keine Antwort", "keine Antwort von OpenStreetMap" in ft_ort.ort_zusatz_anzeige("ohne Ergebnis", None))
check("Nach Fehlern abgeschaltet", "nach Fehlern abgeschaltet" in ft_ort.ort_zusatz_anzeige("abgeschaltet nach Fehlern", None))
check("Ort gefunden", ft_ort.ort_zusatz_anzeige("Ort ermittelt", {"ort": "Seedorf", "bundesland": "OÖ",
                                                                  "land": "Österreich"}) == " | Ort: Seedorf, Österreich")
check("Ort aus Ordner-Angaben gekennzeichnet",
      ft_ort.ort_zusatz_anzeige(ft_ort.ORT_AUS_ORDNER, {"ort": "Seedorf", "bundesland": "", "land": "Österreich"})
      == " | Ort: Seedorf, Österreich (Ordner-Angaben)")
alt_gps, alt_ana = E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN = False, False
zl = [{"Status": "Aktualisiert", "GPS_Koordinaten": "", "Ortsdaten_Status": "kein GPS im Foto"}]
t = ft_ort.ort_zusammenfassung(zl)
check("Laufende: ohne GPS UND Option aus -> beides genannt", "ohne GPS in den Fotos" in t and "abgeschaltet" in t, t)
E.GPS_ZU_ORT_AUFLOESEN = True
check("Laufende: Option an -> „abgeschaltet“ nicht erwähnt", "abgeschaltet" not in ft_ort.ort_zusammenfassung(zl))
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN = alt_gps, alt_ana

print("3) Schritt 113: eigene Synonyme auch auf vorhandene Tags")
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
meta = {"Subject": ["fischen", "thunfisch", "Anna Muster"], "Keywords": ["fischen", "thunfisch", "Anna Muster"],
        "TagsList": ["Tiere/thunfisch", "fischen", "Personen/Anna Muster"], "RegionName": ["Anna Muster"]}
alt_syn, alt_opt, alt_dk = dict(E.TAG_SYNONYME), E.SYNONYME_AUF_VORHANDENE, E.DIGIKAM_TAGSLIST_ERGAENZEN
E.TAG_SYNONYME = {"thunfisch": "Thunfisch", "anna muster": "Falsch"}
E.DIGIKAM_TAGSLIST_ERGAENZEN = True
E.SYNONYME_AUF_VORHANDENE = False
plan = ft_tags.plane_tags(meta, ["Fisch"], kontext, "a.jpg")
check("Option aus: „thunfisch“ bleibt klein (wie bisher)", "thunfisch" in plan["subject"] and not plan["angepasst"], plan)
E.SYNONYME_AUF_VORHANDENE = True
plan = ft_tags.plane_tags(meta, ["Fisch"], kontext, "a.jpg")
check("Option an: „thunfisch“ -> „Thunfisch“ in Subject", "Thunfisch" in plan["subject"] and "thunfisch" not in plan["subject"], plan)
check("... auch in der digiKam-TagsList („Tiere/Thunfisch“)", plan["tagslist"] is not None and "Tiere/Thunfisch" in plan["tagslist"]
      and "Tiere/thunfisch" not in plan["tagslist"], plan["tagslist"])
check("... Personen bleiben unverändert", "Anna Muster" in plan["subject"] and "Personen/Anna Muster" in plan["tagslist"])
check("... Anzeige „thunfisch → Thunfisch“", "thunfisch → Thunfisch" in plan["angepasst"], plan["angepasst"])
check("... kein Eintrag bei „ersetzt“", "thunfisch" not in plan["entfernt"], plan["entfernt"])
E.DIGIKAM_TAGSLIST_ERGAENZEN = False
plan = ft_tags.plane_tags(meta, ["Fisch"], kontext, "a.jpg")
check("TagsList wird auch ohne „TagsList ergänzen“ angepasst", plan["tagslist"] is not None
      and "Tiere/Thunfisch" in plan["tagslist"], plan["tagslist"])
E.TAG_SYNONYME, E.SYNONYME_AUF_VORHANDENE, E.DIGIKAM_TAGSLIST_ERGAENZEN = alt_syn, alt_opt, alt_dk

print("4) Schritt 114: Ordner-Angaben")
wurzel = tempfile.mkdtemp()
unter = os.path.join(wurzel, "Forelle Seedorf 70 kg", "Fotos Zeitung")
os.makedirs(unter)
OA.ordner_angaben_speichern(os.path.join(wurzel, "Forelle Seedorf 70 kg"), "Forelle, Fischen, forelle",
                            "Seedorf", "Oberösterreich", "Österreich")
OA.ordner_angaben_speichern(unter, "Zeitung")
a = OA.ordner_angaben_lesen(os.path.join(wurzel, "Forelle Seedorf 70 kg"))
check("Speichern/Lesen, doppelte Tags nur einmal", a["tags"] == ["Forelle", "Fischen"] and a["ort"] == "Seedorf", a)
f = OA.ordner_angaben_fuer_foto(os.path.join(unter, "x.jpg"))
check("Unterordner: eigene Tags gewinnen, Ort vom Oberordner geerbt",
      f["tags"] == ["Zeitung"] and f["ort"] == "Seedorf" and f["land"] == "Österreich", f)
check("Ohne Angaben: leer", OA.ordner_angaben_fuer_foto(os.path.join(tempfile.mkdtemp(), "y.jpg"))["tags"] == [])
check("Liste für die Start-Rückfrage: 2 Ordner", len(OA.ordner_angaben_liste(wurzel)) == 2)
h = OA.ordner_angaben_hinweis(f)
check("KI-Hinweis nennt Tags und Ort", "Zeitung" in h and "Seedorf" in h, h)
check("KI-Hinweis ohne Ort, wenn das Foto GPS hat", "Seedorf" not in OA.ordner_angaben_hinweis(f, mit_ort=False))
OA.ordner_angaben_speichern(unter, "")
check("Alles leer -> Datei entfernt", not os.path.exists(os.path.join(unter, OA.ORDNER_ANGABEN_DATEI)))
# feste Tags im Plan: eigene Tags, nicht ins KI-Protokoll
meta = {"Subject": ["Ausflug"], "Keywords": ["Ausflug"], "TagsList": ["Ausflug"]}
E.DIGIKAM_TAGSLIST_ERGAENZEN = True
plan = ft_tags.plane_tags(meta, ["Karpfen", "Forelle"], kontext, "a.jpg", feste=["Forelle", "Fischen"])
check("Feste Tags im Foto", {"Forelle", "Fischen"} <= set(plan["subject"]), plan["subject"])
check("... NICHT als KI-Tags (kommen nicht ins KI-Protokoll)", "Forelle" not in plan["ki_subject"]
      and "Fischen" not in plan["ki_subject"] and "Karpfen" in plan["ki_subject"], plan["ki_subject"])
check("... auch in der digiKam-TagsList", "Forelle" in plan["tagslist"] and "Fischen" in plan["tagslist"], plan["tagslist"])
E.DIGIKAM_TAGSLIST_ERGAENZEN = alt_dk

# ganzer Ablauf mit KI-Attrappe: Ort aus Ordner-Angaben für Foto ohne GPS, Hinweis an die KI
ordner = os.path.join(wurzel, "Forelle Seedorf 70 kg")
foto = os.path.join(ordner, "P1.jpg")
open(foto, "wb").close()
gesehen = {}
alt = (ft.analysiere_bild, ft.schreibe_metadaten, E.BILD_ORDNER, E.NUR_VERGLEICHEN, E.KI_MIN_TAGS,
       E.PROBLEMBILDER_UEBERSPRINGEN, E.UNSCHAERFE_HINWEIS, E.RECHTSCHREIBPRUEFUNG, E.GPS_ZU_ORT_AUFLOESEN,
       E.BEREITS_GETAGGTE_UEBERSPRINGEN, E.EXIFTOOL_MARKER_UEBERSPRINGEN, E.GLEICHES_MODELL_UEBERSPRINGEN)
def ki(pfad, modell, prompt, vok):
    gesehen["prompt"] = prompt
    return "Ein Mann hält eine große Forelle.", ["Karpfen", "Mann", "Gras"]
ft.analysiere_bild = ki
E.BILD_ORDNER, E.NUR_VERGLEICHEN, E.KI_MIN_TAGS = wurzel, True, 0
E.PROBLEMBILDER_UEBERSPRINGEN = E.UNSCHAERFE_HINWEIS = E.RECHTSCHREIBPRUEFUNG = False
E.GPS_ZU_ORT_AUFLOESEN = False                          # Ordner-Ort gilt trotzdem (geht nicht ins Internet)
E.BEREITS_GETAGGTE_UEBERSPRINGEN = E.EXIFTOOL_MARKER_UEBERSPRINGEN = E.GLEICHES_MODELL_UEBERSPRINGEN = False
OA.ordner_angaben_cache_leeren()
try:
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(wurzel, "p.json"),
          "alt_csv": {}, "alt_csv_beschr": {}}
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        z = ft.verarbeite_bild(foto, {"SourceFile": foto}, "m", "Anfrage", kx, 1, 1)
finally:
    (ft.analysiere_bild, ft.schreibe_metadaten, E.BILD_ORDNER, E.NUR_VERGLEICHEN, E.KI_MIN_TAGS,
     E.PROBLEMBILDER_UEBERSPRINGEN, E.UNSCHAERFE_HINWEIS, E.RECHTSCHREIBPRUEFUNG, E.GPS_ZU_ORT_AUFLOESEN,
     E.BEREITS_GETAGGTE_UEBERSPRINGEN, E.EXIFTOOL_MARKER_UEBERSPRINGEN, E.GLEICHES_MODELL_UEBERSPRINGEN) = alt
check("KI bekommt die Ordner-Angaben als Hinweis", "Forelle" in gesehen.get("prompt", "")
      and "Seedorf" in gesehen.get("prompt", ""), gesehen.get("prompt", "")[-300:])
check("Foto ohne GPS: Ort aus Ordner-Angaben (CSV-Status)", z["Ortsdaten_Status"] == ft_ort.ORT_AUS_ORDNER
      and z["Ermittelter_Ort"] == "Seedorf", (z["Ortsdaten_Status"], z["Ermittelter_Ort"]))
check("Feste Tags „Forelle, Fischen“ in den Tags", "Forelle" in z["Gesamte_Bereinigte_Tags"]
      and "Fischen" in z["Gesamte_Bereinigte_Tags"], z["Gesamte_Bereinigte_Tags"])
check("Ausgabezeile: „| Ort: Seedorf, Österreich (Ordner-Angaben)“",
      "| Ort: Seedorf, Österreich (Ordner-Angaben)" in aus.getvalue(), aus.getvalue())
if gui:
    t = gui.ordner_angaben_hinweis_start(wurzel)
    check("Start-Rückfrage nennt die Ordner-Angaben", t.startswith("Ordner-Angaben:") and "Forelle" in t, t)
    check("Start-Rückfrage ohne Angaben: nichts", gui.ordner_angaben_hinweis_start(tempfile.mkdtemp()) == "")

print("4b) Schritt 117: geänderte feste Tags werden nachgezogen")
import ft_protokoll
meta = {"Subject": ["Thunfisch", "Max", "Ausflug", "Fischen", "Anna Muster"],
        "Keywords": ["Thunfisch", "Max", "Ausflug", "Fischen", "Anna Muster"],
        "TagsList": ["Thunfisch", "Max", "Ausflug", "Fischen", "Personen/Anna Muster"], "RegionName": ["Anna Muster"]}
kx = {"protokoll": {"a.jpg": {"subject": ["Ausflug"], "tagslist": ["Ausflug"], "status": "done",
                              "feste": ["Thunfisch", "Max", "Anna Muster"], "feste_tl": ["Thunfisch", "Max"]}},
      "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
E.DIGIKAM_TAGSLIST_ERGAENZEN = True
plan = ft_tags.plane_tags(meta, ["Ausflug", "Fisch"], kx, "a.jpg", feste=["Thunfisch", "Moritz"])
check("„Max“ aus den Angaben genommen -> aus Subject entfernt", "Max" not in plan["subject"], plan["subject"])
check("... und aus der digiKam-TagsList", "Max" not in plan["tagslist"], plan["tagslist"])
check("Neuer fester Tag „Moritz“ dazu, „Thunfisch“ bleibt", "Moritz" in plan["subject"] and "Thunfisch" in plan["subject"])
check("Eigener Tag „Fischen“ (nie ein fester Tag) bleibt", "Fischen" in plan["subject"] and "Fischen" in plan["tagslist"])
check("Person bleibt, auch wenn sie früher als fester Tag eingetragen war", "Anna Muster" in plan["subject"])
check("Anzeige/Hinweis: feste_weg = Max", plan["feste_weg"] == ["Max"], plan["feste_weg"])
check("Protokoll merkt die aktuellen festen Tags und ihre TagsList-Pfade",
      plan["feste"] == ["Thunfisch", "Moritz"] and {"Thunfisch", "Moritz"} <= set(plan["feste_tl"]), (plan["feste"], plan["feste_tl"]))
eintrag = ft_protokoll.endgueltiger_eintrag([], [], plan)
check("Endgültiger Protokolleintrag enthält „feste“", eintrag.get("feste") == ["Thunfisch", "Moritz"], eintrag)
plan = ft_tags.plane_tags(meta, ["Ausflug"], kx, "a.jpg", feste=[])
check("Ordner-Angabe ganz entfernt -> alle früheren festen Tags raus (außer Person)",
      "Thunfisch" not in plan["subject"] and "Max" not in plan["subject"] and "Anna Muster" in plan["subject"], plan["subject"])
check("Ohne früheres Wissen bleibt alles (eigene Tags nie anfassen)",
      "Max" in ft_tags.plane_tags(meta, ["Ausflug"], {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {},
                                                         "hierarchie": {}}, "a.jpg", feste=[])["subject"])
E.DIGIKAM_TAGSLIST_ERGAENZEN = alt_dk
# Läufe vor Schritt 117: feste Tags nur im CSV-Hinweis -> werden daraus erkannt
csv_ordner = tempfile.mkdtemp()
alt_bo, E.BILD_ORDNER = E.BILD_ORDNER, csv_ordner
try:
    foto_pfad = os.path.join(csv_ordner, "Max Fischer", "P1.JPG")
    with open(os.path.join(csv_ordner, "_Tagging_Auswertung_2026-11-24_10-00-00.csv"), "w", encoding="utf-8-sig") as f:
        f.write("Status;Vollstaendiger_Pfad;Hinweis;Gesamte_Bereinigte_Tags;Vorher_Tags_und_Personen\n")
        f.write(f'Aktualisiert;{foto_pfad};"Synonym auf vorhandene Tags: thunfisch → Thunfisch; Feste Tags aus Ordner-Angaben: '
                f'Thunfisch, Max";Thunfisch, Max;\n')           # wie csv.writer: Feld mit „;“ in Anführungszeichen
    alt_f = ft_protokoll.rekonstruiere_alte_feste(csv_ordner)
    sch = ft_protokoll.protokoll_schluessel(foto_pfad)
    check("Frühere feste Tags aus dem CSV-Hinweis erkannt", alt_f.get(sch) == ["Max", "Thunfisch"], alt_f)
    kx2 = {"protokoll": {sch: {"subject": [], "tagslist": [], "status": "done"}}, "alt_feste": alt_f}
    check("... genutzt, wenn das Protokoll (alter Lauf) kein Feld „feste“ hat",
          ft_protokoll.alte_feste(kx2, sch)[0] == ["Max", "Thunfisch"])
finally:
    E.BILD_ORDNER = alt_bo

print("4c) Schritt 120: Befunde der externen Analyse")
# (1) TagsList nicht gepflegt, aber Synonym ändert etwas: frühere KI-Pfade bleiben auch in HierarchicalSubject
meta = {"Subject": ["Hund", "thunfisch"], "Keywords": ["Hund", "thunfisch"], "TagsList": ["KI-Tags/Hund", "thunfisch"],
        "HierarchicalSubject": ["KI-Tags|Hund", "thunfisch"]}
kx = {"protokoll": {"a.jpg": {"subject": ["Hund"], "tagslist": ["KI-Tags/Hund"], "status": "done", "feste": []}},
      "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
alt_ers = E.KI_TAGS_ERSETZEN
E.KI_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN, E.SYNONYME_AUF_VORHANDENE = True, False, True
E.TAG_SYNONYME = {"thunfisch": "Thunfisch"}
try:
    plan = ft_tags.plane_tags(meta, ["Hund", "Fisch"], kx, "a.jpg")
finally:
    E.KI_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN, E.SYNONYME_AUF_VORHANDENE = alt_ers, alt_dk, alt_opt
    E.TAG_SYNONYME = alt_syn
check("TagsList behält den früheren KI-Pfad", plan["tagslist"] and "KI-Tags/Hund" in plan["tagslist"], plan["tagslist"])
check("HierarchicalSubject behält ihn ebenfalls (liefen vorher auseinander)",
      plan["hierarchicalsubject"] and "KI-Tags|Hund" in plan["hierarchicalsubject"]
      and "Thunfisch" in plan["hierarchicalsubject"], plan["hierarchicalsubject"])
# (3) Stoppen beim „In Fotos schreiben“ wirkt vor dem nächsten Foto
class _OD:
    g = {1: {"rel": "a.jpg"}, 2: {"rel": "b.jpg"}}
    entsch = {1: {"n": "Anna"}, 2: {"n": "Bert"}}
    rueck = []
    def voll(self, rel): return os.path.join(tempfile.gettempdir(), rel)
    def speichere(self): pass
class _VS:
    def zu_schreiben(self): return [1, 2]
geschrieben = []
alt_sf = ft_gesichter._schreibe_foto
ft_gesichter._schreibe_foto = lambda *a, **k: geschrieben.append(a[0])
try:
    with contextlib.redirect_stdout(io.StringIO()) as aus:
        erg = ft_gesichter.schreibe_namen(_OD(), _VS(), abbruch=lambda: True)
finally:
    ft_gesichter._schreibe_foto = alt_sf
check("Stopp vor dem ersten Foto: nichts geschrieben, Namen bleiben bestätigt",
      erg == (0, 0) and not geschrieben and _OD.entsch.get(1) == {"n": "Anna"}, (erg, geschrieben))
check("... Meldung „Schreiben gestoppt“", "Schreiben gestoppt" in aus.getvalue(), aus.getvalue())
# (2) Dialogtext passt zu Schritt 117
if gui:
    check("Entfernen-Rückfrage sagt, dass feste Tags beim nächsten Lauf entfernt werden",
          '"entfernen_frage"' in inspect.getsource(gui.App.ordner_angaben_fenster)        # Schritt 307: eigenes Fenster
          and "Lauf über diese Fotos werden sie wieder entfernt"
          in __import__("ft_sprache").text("seite_einstellungen", "dialog", "entfernen_frage", ordner="x"))

print("5) Schritt 115: Gesichtersuche nach dem Taggen meldet sich sofort")
check("Startzeile „Gesichter suchen in … bearbeiteten Foto(s)“ im Kern",
      "gesichter_start" in inspect.getsource(ft.gesichter_nach_lauf)      # Schritt 225: Sprachdatei
      and "Gesichter suchen in 3 bearbeiteten Fotos" in __import__("ft_sprache").text(
          "kern", "suche", "gesichter_start", anzahl=3, dauer="kurz"))
if gui:
    try:
        import tkinter as tk
        root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
    except Exception as e:
        root = None
        print(f"  (kein Fenster möglich: {e})")
    if root:
        app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
        root.update()
        app.zeige_reiter("Fotos taggen")
        app._ausgabe_fuer("lauf")
        app.lauf.laeuft = lambda: True                     # so tun, als liefe ein Lauf
        app.zeige_reiter("Gesichter")
        root.update()
        check("Während eines Laufs zeigt der Reiter „Gesichter“ die Lauf-Ausgabe",
              app.ausgaben["lauf"].winfo_manager() and not app.ausgaben["gesichter"].winfo_manager())
        app.lauf.laeuft = lambda: False
        app._reiter_gewechselt()
        root.update()
        check("Ohne Lauf: eigene Ausgabe des Reiters „Gesichter“", app.ausgaben["gesichter"].winfo_manager()
              and not app.ausgaben["lauf"].winfo_manager())
        app.aktualisiere_fortschritt("Gesichter suchen: 25/234 Fotos, noch ca. 2 min",
                                     {"art": "aufgabe", "was": "gesichter_suchen", "nr": 25, "gesamt": 234})
        check("Fortschrittszeile zeigt „Gesichter suchen …“", app.fortschritt_text.cget("text").startswith("Gesichter suchen"))
        # Schritt 121: eigener Rahmen „Angaben zu Ordnern/Unterordnern“ (nicht mehr im Rahmen „Ortsdaten“)
        def alle_kinder(w):
            for c in w.winfo_children():
                yield c
                yield from alle_kinder(c)
        # Schritt 316 (Nutzer 11.12.2026): einheitlich „Ordner-Angaben“ (seit Schritt 151 hieß es „Feste Tags & Ort je Ordner“)
        rahmen = [w for w in alle_kinder(root) if w.winfo_class() == "TLabelframe"
                  and str(w.cget("text")).startswith("Ordner-Angaben (gelten auch für Unterordner)")]
        check("Rahmen „Ordner-Angaben (gelten auch für Unterordner)“ vorhanden", len(rahmen) == 1)
        check("... mit dem Knopf „Ordner-Angaben …“ darin", rahmen and any(
            c.winfo_class() == "TButton" and c.cget("text") == "Ordner-Angaben …" for c in alle_kinder(rahmen[0])))
        check("Schritt 307: eigene Seite „Ordner-Angaben“ im Workflow, gleich nach „Ordner bereinigen“",
              list(app.nav)[:3] == ["pruefen", "bereinigen", "ordnerangaben"] and "ordnerangaben" in app.ansichten,
              list(app.nav))
        # Dialog Ordner-Angaben
        app.vars["BILD_ORDNER"].set(wurzel)
        app.ordner_angaben_oeffnen(); root.update()
        w = app.ordner_angaben_werte
        kn = app.ordner_angaben_knoepfe
        check("Dialog lädt die Angaben des Bilderordners (keine)", w["tags"].get() == "")
        check("Schritt 307: „Ordner-Angaben …“ öffnet das eigene Fenster (Baum, Angaben, Übersicht) für den Bilderordner",
              app.ordner_angaben_dialog.winfo_class() == "Toplevel" and w["ordner"].get() == wurzel,
              (app.ordner_angaben_dialog.winfo_class(), w["ordner"].get()))
        _bm = app.ordner_angaben_baum
        _wk = _bm.get_children("")
        _kinder = [_bm.item(k, "text") for k in _bm.get_children(_wk[0])] if _wk else []
        _bilder = {_bm.item(k, "text"): str(_bm.item(k, "image")[0]) if _bm.item(k, "image") else ""
                   for k in _bm.get_children(_wk[0])} if _wk else {}
        _grau = str(gui.gui_stil.ordner_symbol(punkt="gelb"))        # Schritt 402: gespeichert, noch nicht geschrieben
        check("Nachtrag 307/Schritt 355/402: Ordnerbaum links, Ordner mit eigenen Angaben mit Punkt im Symbol (gelb = "
              "noch nicht in den Fotos), kein „●“ mehr im Namen", len(_wk) == 1
              and any(t.startswith("Forelle Seedorf 70 kg") and _bilder.get(t) == _grau for t in _kinder)
              and not any(t.endswith("●") for t in _kinder), (_kinder, _bilder, _grau))
        check("Schritt 116: „Entfernen“ gesperrt, solange nichts markiert ist",
              str(kn["entfernen"].cget("state")) == "disabled")
        w["ordner"].set(ordner); w["tags"].set("Forelle, Thunfisch")
        check("Schritt 116: ungespeicherte Eingabe wird erkannt", kn["geaendert"]())
        # Schritt 299: feste Tags als Chips mit ×, darunter ein Feld für neue Tags
        _te = [c for c in alle_kinder(app.ordner_angaben_dialog) if isinstance(c, gui.gui_stil.TagEingabe)
               and c.var is w["tags"]]                       # Schritt 329: daneben das Feld „Alben“
        check("Schritt 299: feste Tags als Chips", len(_te) == 1
              and [e["text"] for e in _te[0].chips.eintraege()] == ["Forelle", "Thunfisch"],
              [c.chips.eintraege() for c in _te])
        _te[0].feld_var.set("Karpfen"); _te[0].uebernehmen()
        check("… getippter Tag kommt dazu", w["tags"].get() == "Forelle, Thunfisch, Karpfen", w["tags"].get())
        _te[0]._weg(["karpfen"])
        check("… × entfernt ihn wieder", w["tags"].get() == "Forelle, Thunfisch", w["tags"].get())
        check("Schritt 304: hellblaue Eingabefelder",
              any(c.winfo_class() == "TEntry" and str(c.cget("style")) == "Eingabe.TEntry"
                  for c in alle_kinder(app.ordner_angaben_dialog)))
        # Schritt 304: Dialog im Stil des Tag-Editors (Kopf, Karten) - den Knopf „Speichern“ überall suchen
        # Schritt 342: danach die Frage „Jetzt schon in die Fotos schreiben?“ - hier „Später“
        _alt_frage = gui.messagebox.askyesno
        _fragen = []
        gui.messagebox.askyesno = lambda *a, **k: _fragen.append(a) or False
        root.update()                 # Schritt 338: „Speichern“ wird nach der Eingabe (after_idle) erst aktiv
        try:
            [b for b in alle_kinder(app.ordner_angaben_dialog)
             if b.winfo_class() == "TButton" and b.cget("text") == "Speichern"][0].invoke()
        finally:
            gui.messagebox.askyesno = _alt_frage
        check("Dialog speichert", OA.ordner_angaben_lesen(ordner)["tags"] == ["Forelle", "Thunfisch"])
        check("Schritt 342: danach die Frage „Jetzt schon in die Fotos schreiben?“", len(_fragen) == 1
              and "Jetzt schon" in str(_fragen[0]), _fragen)
        check("… Knopf „In die Fotos schreiben …“ im Fenster",
              any(b.winfo_class() == "TButton" and b.cget("text") == "In die Fotos schreiben …"
                  for b in alle_kinder(app.ordner_angaben_dialog)))
        check("... danach nichts mehr ungespeichert", not kn["geaendert"]())
        check("... gespeicherter Ordner in der Liste markiert, „Entfernen“ bedienbar",
              kn["liste"].curselection() and str(kn["entfernen"].cget("state")) == "normal")
        _alt_frage = gui.messagebox.askyesno
        gui.messagebox.askyesno = lambda *a, **k: True
        try:
            kn["entfernen"].invoke()
        finally:
            gui.messagebox.askyesno = _alt_frage
        check("„Markierte Angaben entfernen“ entfernt die Datei, Knopf wieder gesperrt",
              not os.path.exists(os.path.join(ordner, OA.ORDNER_ANGABEN_DATEI))
              and str(kn["entfernen"].cget("state")) == "disabled")
        OA.ordner_angaben_speichern(ordner, "Forelle, Thunfisch")
        app.ordner_angaben_info_zeigen()
        check("Anzeige neben dem Knopf", "Ordner mit Angaben" in app.ordner_angaben_info.cget("text"),
              app.ordner_angaben_info.cget("text"))
        app.ordner_angaben_dialog.destroy()
        root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
