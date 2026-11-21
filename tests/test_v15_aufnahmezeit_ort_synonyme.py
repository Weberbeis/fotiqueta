# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft die Neuerungen aus v15: Aufnahmezeit an die KI, Ortsnamen-Vorsilben, erweiterte Synonyme,
# einmaliges Ergänzen der Synonyme in gespeicherten Oberflächen-Einstellungen, Probelauf-Restzeit.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, json, tempfile, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:            # nur fehlende Pakete durch Attrappen ersetzen
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("ft", SKRIPT)
ft = importlib.util.module_from_spec(spec); spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

print("1) Aufnahmezeit aus den Bilddaten")
check("DateTimeOriginal", ft.aufnahmezeit_text({"DateTimeOriginal": "2020:02:16 17:57:34"}) == "16.02.2020, 17:57 Uhr")
check("Ersatz: CreateDate", ft.aufnahmezeit_text({"CreateDate": "2020:02:15 07:33:07"}) == "15.02.2020, 07:33 Uhr")
check("Ersatz: XMP DateCreated mit T und Zeitzone",
      ft.aufnahmezeit_text({"DateCreated": "2021-07-04T09:05:00+02:00"}) == "04.07.2021, 09:05 Uhr")
check("Leeres Datum 0000:00:00 wird ignoriert", ft.aufnahmezeit_text({"DateTimeOriginal": "0000:00:00 00:00:00"}) == "")
check("Ohne Datum: leer", ft.aufnahmezeit_text({}) == "")
check("Nur Datum ohne Uhrzeit: leer (keine Tageszeit möglich)", ft.aufnahmezeit_text({"DateTimeOriginal": "2020:02:16"}) == "")

print("2) Hinweis für die KI")
ft.AUFNAHMEZEIT_AN_KI = True
h = ft.aufnahmezeit_hinweis({"DateTimeOriginal": "2020:02:16 17:57:34"})
check("Hinweis enthält die Zeit", "16.02.2020, 17:57 Uhr" in h, h)
check("Hinweis verbietet Jahreszeit-Ableitung", "KEINE Jahreszeit" in h)
check("Ohne Datum kein Hinweis", ft.aufnahmezeit_hinweis({}) == "")
ft.AUFNAHMEZEIT_AN_KI = False
check("Schalter aus: kein Hinweis", ft.aufnahmezeit_hinweis({"DateTimeOriginal": "2020:02:16 17:57:34"}) == "")

print("3) Hinweis landet am ENDE der Anfrage (Vergleichsmodus, nichts wird geschrieben)")
tmp = tempfile.mkdtemp()
foto = os.path.join(tmp, "a.jpg"); open(foto, "wb").write(b"x")
ft.BILD_ORDNER = tmp; ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = True; ft.PROBELAUF_ANZAHL = 0
ft.SPERR_DATEI = os.path.join(tmp, "t.lock"); ft.GPS_ZU_ORT_AUFLOESEN = False; ft.CSV_EXPORTIEREN = False
ft.waehle_modell = lambda: "m"
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): {"SourceFile": foto, "DateTimeOriginal": "2020:02:16 17:57:34"}}
gesehen = []
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: (gesehen.append(prompt), ("Sonnenuntergang.", ["Sonne", "Hügel", "Terrasse"]))[1]
for an in (True, False):
    ft.AUFNAHMEZEIT_AN_KI = an; gesehen.clear()
    with contextlib.redirect_stdout(io.StringIO()): ft.main()
    p = gesehen[0] if gesehen else ""
    basis = ft.baue_prompt([])
    if an:
        check("An: Prompt beginnt mit dem festen Teil (Zwischenspeicher bleibt nutzbar)", p.startswith(basis[:200]), p[:80])
        check("An: Zeit-Hinweis steht am Ende", p.rstrip().endswith("Jahreszeit ab.") and "17:57 Uhr" in p, p[-120:])
        check("Hinweis enthält keine abschreibbaren Beispielsätze", "Sonne tief am Morgen" not in p)
    else:
        check("Aus: kein Zeit-Hinweis im Prompt", "Aufnahmezeitpunkt" not in p)

print("4) Ortsnamen-Vorsilben")
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]
check("Parroquia San José -> San José", ft.bereinige_ortsname("Parroquia San José") == "San José")
check("Groß-/Kleinschreibung egal", ft.bereinige_ortsname("parroquia  San José") == "San José")
check("Nur ganzes Wort (Parroquiano bleibt)", ft.bereinige_ortsname("Parroquiano Sur") == "Parroquiano Sur")
check("Nur die Vorsilbe allein bleibt stehen", ft.bereinige_ortsname("Parroquia") == "Parroquia")
check("Andere Orte unverändert", ft.bereinige_ortsname("Hallbergmoos") == "Hallbergmoos")
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = []
check("Liste leer: nichts entfernt", ft.bereinige_ortsname("Parroquia San José") == "Parroquia San José")
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]
class Ort:
    raw = {"address": {"suburb": "Parroquia San José", "state": "La Guaira", "country": "Venezuela"}}
ft.geolocator = types.SimpleNamespace(reverse=lambda *a, **k: Ort())
ft.time.sleep = lambda s: None
ft.geo_cache.clear(); ft.geo_abgeschaltet = False
o = ft.ermittle_ortsdaten(10.6, -67.03)
check("Ortsauflösung liefert bereinigten Ort", o and o["ort"] == "San José" and o["bundesland"] == "La Guaira", o)
check("Ortstags bereinigt", ft.ort_tags(o, {}) == ["San José", "La Guaira", "Venezuela"], ft.ort_tags(o, {}))

print("5) Erweiterte Synonyme")
eingebaut = {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}
check("Alle Synonym-Schlüssel kleingeschrieben", all(k == k.lower() for k in eingebaut),
      [k for k in eingebaut if k != k.lower()])
r = ft.bereinige_ki_tags(["Flugzeuge", "Smartphone", "Steeringwheel", "Katzendie", "Tarmac", "Durchgangsmagnet"], {})
check("Mehrzahl, Dubletten, Englisch, Kunstwörter", r == ["Flugzeug", "Handy", "Lenkrad", "Katze", "Vorfeld", "Metalldetektor"], r)
r = ft.bereinige_ki_tags(["Telefon", "Handy", "Selbstporträt", "Selfie"], {})
check("Gleiche Bedeutung fällt zusammen", r == ["Handy", "Selfie"], r)
r = ft.bereinige_ki_tags(["Palmen"], {"palmen": "Palmen"})
check("Begriffe aus dem Bestand bleiben (Palmen nicht verändert)", r == ["Palmen"], r)

print("5b) Tageszeit-Prüfung")
ft.TAGESZEIT_PRUEFEN = True
def tz(tags, zeit):
    return ft.pruefe_tageszeit(list(tags), {"DateTimeOriginal": zeit} if zeit else {})
r, h = tz(["Flugzeug", "Sonnenuntergang"], "2020:02:15 07:33:07")
check("07:33 Sonnenuntergang -> Sonnenaufgang", r == ["Flugzeug", "Sonnenaufgang"] and "07" not in h[:0], (r, h))
r, h = tz(["Strand", "Sonnenuntergang"], "2020:02:16 12:37:56")
check("12:37 Sonnenuntergang entfernt", r == ["Strand"] and "entfernt" in h, (r, h))
r, h = tz(["Banknote", "Sonnenaufgang"], "2020:02:16 10:42:06")
check("10:42 Sonnenaufgang entfernt", r == ["Banknote"], (r, h))
r, h = tz(["Hügel", "Sonnenaufgang"], "2020:02:16 17:57:34")
check("17:57 Sonnenaufgang -> Sonnenuntergang", r == ["Hügel", "Sonnenuntergang"], (r, h))
r, h = tz(["Hügel", "Sonnenuntergang"], "2020:02:16 17:57:34")
check("17:57 Sonnenuntergang bleibt (kein Hinweis)", r == ["Hügel", "Sonnenuntergang"] and h == "", (r, h))
r, h = tz(["Sonnenaufgang", "Sonnenuntergang"], "2020:02:16 06:35:07")
check("06:35 beide -> nur Sonnenaufgang", r == ["Sonnenaufgang"], (r, h))
r, h = tz(["Sonnenuntergang"], None)
check("Ohne Aufnahmezeit: nichts geändert", r == ["Sonnenuntergang"] and h == "")
ft.TAGESZEIT_PRUEFEN = False
r, h = tz(["Sonnenuntergang"], "2020:02:16 12:37:56")
check("Schalter aus: nichts geändert", r == ["Sonnenuntergang"])
ft.TAGESZEIT_PRUEFEN = True
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): {"SourceFile": foto, "DateTimeOriginal": "2020:02:16 12:37:56"}}
ft.analysiere_bild = lambda *a: ("Strand.", ["Strand", "Meer", "Personen", "Sonnenuntergang"])
zeilen = []
alt_csv = ft.speichere_csv_bericht
ft.speichere_csv_bericht = lambda z, o: zeilen.extend(z)
ft.CSV_EXPORTIEREN = True
with contextlib.redirect_stdout(io.StringIO()): ft.main()
ft.speichere_csv_bericht = alt_csv; ft.CSV_EXPORTIEREN = False
z = zeilen[0] if zeilen else {}
check("Im Lauf: Tag entfernt und Hinweis in der CSV", "Sonnenuntergang" not in z.get("KI_Antwort_Tags", "x")
      and "Tageszeit korrigiert" in z.get("Hinweis", ""), (z.get("KI_Antwort_Tags"), z.get("Hinweis")))

print("5c) Großbuchstaben, fremde Schriftzeichen, Marken")
r = ft.bereinige_ki_tags(["FLUGZEUG", "TEILnehmer", "LKW", "USA", "Flughafen Terminal"], {})
check("FLUGZEUG/TEILnehmer normal, Abkürzungen bleiben", r == ["Flugzeug", "Teilnehmer", "LKW", "USA", "Flughafen Terminal"], r)
r = ft.bereinige_ki_tags(["an哪er", "Strand", "Пляж", "Café", "Señor"], {})
check("Fremde Schrift verworfen, Umlaute/Akzente bleiben", r == ["Strand", "Café", "Señor"], r)
r = ft.bereinige_ki_tags(["„Sonnenuntergang“", "‚Hafen‘", "«Berg»", "“See”"], {})
check("Typografische Anführungszeichen am Rand entfernt statt Tag verworfen (Schritt 42)",
      r == ["Sonnenuntergang", "Hafen", "Berg", "See"], r)
r = ft.bereinige_ki_tags(["SAMSUNG", "Dacia", "NOKIA", "xiaomi", "PHILIPS"], {})
check("Marken normal geschrieben", r == ["Samsung", "Dacia", "Nokia", "Xiaomi", "Philips"], r)
r = ft.bereinige_ki_tags(["IKEA", "Lego", "iphone", "bmw", "Coca Cola", "Macaw", "WHATSAPP"], {})
check("Marken mit besonderer Schreibweise", r == ["IKEA", "LEGO", "iPhone", "BMW", "Coca-Cola", "Ara", "WhatsApp"], r)
regeln = " ".join(ft.EINGEBAUTE_KI_REGELN)
check("Regel: Marken taggen", "Marken, Hersteller und Produktnamen" in regeln and "Samsung" in regeln)
check("Regel: keine Orte/Namen von Bildschirmen", "Keine Orte, Länder, Personennamen" in regeln)
check("Alte Regel 'keine Marken' ist weg", "Namen, Marken oder Daten" not in regeln)
marken_regel = next((r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Marken, Hersteller")), "")
check("Marken nur bei lesbarem Schriftzug, kein Raten nach Bemalung", "NUR wenn der Name als Logo oder Schriftzug" in marken_regel
      and "eindeutig erkennbar" not in marken_regel and "Lackierung" in marken_regel, marken_regel)
r = ft.bereinige_ki_tags(["Airport", "Galeria", "Strasse"], {})
check("Airport/Galeria/Strasse eingedeutscht", r == ["Flughafen", "Galerie", "Straße"], r)
r = ft.bereinige_ki_tags(["Mann", "Outdoor", "Außenbereich", "Freiland", "Innen", "Bench", "Cafe", "Paare", "Küsse"], {})
check("Füllwörter weg, Bench/Cafe/Paare/Küsse vereinheitlicht", r == ["Mann", "Bank", "Café", "Paar", "Kuss"], r)
check("Regel: Tierarten nur bei Eindeutigkeit", any(x.startswith("Tierarten nur nennen") and "Fisch" in x
                                                   for x in ft.EINGEBAUTE_KI_REGELN))
class Ort2:
    raw = {"address": {"hamlet": "Einzelhof", "municipality": "Musterdorf am See", "state": "Salzburg",
                       "country": "Österreich"}}
ft.geolocator = types.SimpleNamespace(reverse=lambda *a, **k: Ort2())
ft.geo_cache.clear()
o2 = ft.ermittle_ortsdaten(47.38, 13.0)
check("Gemeinde vor Weiler", o2 and o2["ort"] == "Musterdorf am See", o2)
class Ort3:
    raw = {"address": {"village": "Hintermoos", "hamlet": "Krallerwinkl", "municipality": "Maria Alm", "state": "Salzburg",
                       "country": "Österreich"}}
ft.geolocator = types.SimpleNamespace(reverse=lambda *a, **k: Ort3())
ft.geo_cache.clear()
o3 = ft.ermittle_ortsdaten(47.4, 12.9)
check("Dorf bleibt vor Gemeinde (Hintermoos)", o3 and o3["ort"] == "Hintermoos", o3)

print("5d) Vorhandene Tags als Kontext")
ft.VORHANDENE_TAGS_ALS_KONTEXT = True; ft.MAX_KONTEXT_TAGS = 30
meta_w = {"Subject": ["Wels", "Waller", "Fisch", "Mai 2019", "Max Mustermann", "Aal", "Wiese"],
          "PersonInImage": "Max Mustermann",
          "TagsList": ["Tiere/Wels", "Personen/Erika Musterfrau", "KI-Tags/Grasfeld"]}
kt = ft.kontext_tags(meta_w, ["Aal"])
check("Kontext: eigene Tags ja, Person/Datum/alte KI-Tags nein", kt == ["Wels", "Waller", "Fisch", "Wiese"], kt)
h = ft.kontext_hinweis(meta_w, ["Aal"])
check("Kontext-Hinweis enthält Tags und 'widersprich ihnen nicht'", "Wels, Waller" in h and "widersprich" in h
      and "Aal" not in h and "Mustermann" not in h and "Musterfrau" not in h, h)
check("Ohne eigene Tags kein Hinweis", ft.kontext_hinweis({}, []) == "")
ft.MAX_KONTEXT_TAGS = 2
check("Höchstzahl wird eingehalten", ft.kontext_tags(meta_w, ["Aal"]) == ["Wels", "Waller"])
ft.MAX_KONTEXT_TAGS = 30
ft.VORHANDENE_TAGS_ALS_KONTEXT = False
check("Schalter aus: kein Hinweis", ft.kontext_hinweis(meta_w, []) == "")
ft.VORHANDENE_TAGS_ALS_KONTEXT = True
ft.AUFNAHMEZEIT_AN_KI = True
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto): dict(meta_w, SourceFile=foto, DateTimeOriginal="2019:05:26 13:30:10")}
gesehen.clear()
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: (gesehen.append(prompt), ("Ein Mann mit Fisch.", ["Fisch", "Mann", "Wiese"]))[1]
with contextlib.redirect_stdout(io.StringIO()): ft.main()
p = gesehen[0] if gesehen else ""
check("Im Lauf: fester Teil vorne, dann Zeit, dann Kontext am Ende",
      p.startswith(ft.baue_prompt([])[:200]) and p.index("Aufnahmezeitpunkt") < p.index("Vorhandene Schlagwörter"), p[-200:])
r = ft.bereinige_ki_tags(["Grasfeld", "Grasland"], {})
check("Grasfeld/Grasland -> Wiese", r == ["Wiese"], r)

print("6) Oberfläche: neue Synonyme einmalig in gespeicherte Einstellungen übernehmen")
paket = os.path.dirname(os.path.abspath(SKRIPT))
gui_datei = os.path.join(paket, "Foto_tagger_GUI.py")
try:
    import tkinter  # noqa: F401
    gui_da = os.path.isfile(gui_datei)
except ImportError:
    gui_da = False
if not gui_da:
    print("  (Oberfläche/tkinter nicht vorhanden - Teil 6 und 7 entfallen)")
else:
    ft.AUFNAHMEZEIT_AN_KI = True; ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]   # Standard wie im Skript
    sys.modules["Foto_tagger_kern"] = ft
    sys.path.insert(0, paket)                       # dateinamen_bereinigen.py liegt neben der Oberfläche
    gspec = importlib.util.spec_from_file_location("gui", gui_datei)
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")   # nie in die echte Bibliothek schreiben
    pf = os.path.join(tempfile.mkdtemp(), "gui.json")
    alt = {"TAG_SYNONYME": "hunde = Hund\nmeins = Meins", "BILD_ORDNER": tmp}
    json.dump(alt, open(pf, "w", encoding="utf-8"))
    w = gui.lade_einstellungen(pf)
    zeilen = w["TAG_SYNONYME"].splitlines()
    check("Eigener Eintrag bleibt im Feld 'Eigene Synonyme'", zeilen == ["meins = Meins"], zeilen)
    syn, _, _ = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    check("Eingebaute Einträge stehen in der Bibliothek (smartphone = Handy)", syn.get("smartphone") == "Handy")
    gui.speichere_einstellungen(dict(w, TAG_SYNONYME="meins = Meins"), pf)
    w2 = gui.lade_einstellungen(pf)
    check("Nach dem Speichern: eigene Einträge unverändert", w2["TAG_SYNONYME"] == "meins = Meins", w2["TAG_SYNONYME"])
    check("Neue Felder haben Standardwerte", w2["AUFNAHMEZEIT_AN_KI"] is True and w2["ORTSNAMEN_VORSILBEN_ENTFERNEN"] == "Parroquia"
          and w2["TAGESZEIT_PRUEFEN"] is True)
    json.dump({"TAG_SYNONYME": "hunde = Hund", "_synonyme_stand": 15}, open(pf, "w", encoding="utf-8"))
    gui.lade_einstellungen(pf)
    check("Marken-Synonyme kommen aus der Bibliothek", ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[0].get("ikea") == "IKEA")
    def wirksame_regeln(feld):
        """Regeln, die im Prompt landen: Regel-Bibliothek + Feld 'Eigene Regeln'."""
        ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
        ft.PROMPT_REGELN = [z for z in feld.splitlines() if z.strip()]
        try:
            return ft.ki_regeln()
        finally:
            ft.PROMPT_REGELN = []
    alte = "Tagge nur, was eindeutig ist.\n" + gui.ALTE_MARKEN_REGEL + "\nMeine eigene Regel."
    json.dump({"PROMPT_REGELN": alte, "_synonyme_stand": 16}, open(pf, "w", encoding="utf-8"))
    feld = gui.lade_einstellungen(pf)["PROMPT_REGELN"]
    r = wirksame_regeln(feld)
    check("Gespeicherte alte Marken-Regel wird ersetzt", gui.ALTE_MARKEN_REGEL not in r
          and any(z.startswith("Marken, Hersteller") for z in r), r)
    check("Eigene Regeln bleiben erhalten (im Feld)", feld.splitlines() == ["Tagge nur, was eindeutig ist.",
                                                                           "Meine eigene Regel."], feld)
    erste = "Regel A\n" + gui.ERSTE_MARKEN_REGEL_V15 + "\nKeine Orte, Länder, Personennamen oder Daten aus abgebildeten " \
            "Texten, Schildern, Bildschirmen oder Fotos ableiten."
    json.dump({"PROMPT_REGELN": erste, "_synonyme_stand": 16}, open(pf, "w", encoding="utf-8"))
    w3 = gui.lade_einstellungen(pf)
    r = wirksame_regeln(w3["PROMPT_REGELN"])
    check("Erste v15-Marken-Regel wird durch die strengere ersetzt", gui.ERSTE_MARKEN_REGEL_V15 not in r
          and any("NUR wenn der Name" in z for z in r) and sum(z.startswith("Marken,") for z in r) == 1, r)
    check("Neue Synonyme (airport) wirken über die Bibliothek",
          ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[0].get("airport") == "Flughafen")
    json.dump({"PROMPT_REGELN": "Regel A\nMeine Regel", "UNERWUENSCHTE_TAGS": "bild, foto, meinwort",
               "_synonyme_stand": 17}, open(pf, "w", encoding="utf-8"))
    w4 = gui.lade_einstellungen(pf)
    r4 = wirksame_regeln(w4["PROMPT_REGELN"])
    check("Stand 17: Tierarten-Regel wirkt, eigene Regeln bleiben im Feld",
          any(z.startswith("Tierarten nur nennen") for z in r4) and "Meine Regel" in w4["PROMPT_REGELN"].splitlines(), r4)
    check("Unerwünschte Tags: im Feld bleibt nur das eigene Wort", w4["UNERWUENSCHTE_TAGS"] == "meinwort",
          w4["UNERWUENSCHTE_TAGS"])
    check("Füllwörter (outdoor, außenbereich) kommen aus der Bibliothek",
          {"outdoor", "außenbereich"} <= ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[1])
    gui.speichere_einstellungen(dict(w4, PROMPT_REGELN="Regel A"), pf)
    check("Nach dem Speichern: Feld bleibt, wie gespeichert",
          gui.lade_einstellungen(pf)["PROMPT_REGELN"] == "Regel A")
    check("Fenstertitel V26.11.22", gui.TITEL == "Foto_tagger V26.11.22")

    print("7) Oberfläche: Restzeit beim Probelauf")
    class W:
        def __init__(s): s.w = {}
        def configure(s, **k): s.w.update(k)
    uhr = [1000.0]
    gui.time.time = lambda: uhr[0]
    o = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                              erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.ft.PROBELAUF_ANZAHL = 100
    gui.App.aktualisiere_fortschritt(o, "Bestandsaufnahme: 1352 Bilder")
    for nr in range(1, 4):
        uhr[0] += 1; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Übersprungen (Marker)] a.jpg")
    for nr in range(4, 36):
        uhr[0] += 45; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Vergleich] b.jpg -> T [x]")
    t = o.fortschritt_text.w.get("text", "")
    check("Probelauf zählt nur analysierte Bilder (32 von 100)", t.startswith("Probelauf: 32 von 100"), t)
    check("Restzeit für 68 Bilder à 45 s = 51 min", "ca. 51 min" in t, t)
    check("Balken bis 100", o.balken.w.get("maximum") == 100 and o.balken.w.get("value") == 32, o.balken.w)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
