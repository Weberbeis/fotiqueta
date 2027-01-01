# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft die Neuerungen aus v15: Aufnahmezeit an die KI, Ortsnamen-Vorsilben, erweiterte Synonyme,
# einmaliges Ergänzen der Synonyme in gespeicherten Oberflächen-Einstellungen, Probelauf-Restzeit.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, glob, json, tempfile, importlib.util, contextlib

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

print("3b) Ordnernamen als Hinweis auf Anlass und Ort (Schritt 60)")
check("Standard: an", ft.ORDNERNAME_AN_KI is True)
for roh, soll in (("Kinder_Firmung_20190518", "Kinder Firmung 2019"), ("2016-06-18 Großglockner", "2016 Großglockner"),
                  ("2008_1224Weihnachten_Kinder_08", "2008 Weihnachten Kinder"), ("01-11-2014", ""),
                  ("100CANON", ""), ("Homag_Jänner_2020", "Homag Jänner 2020"), ("Urlaub.Zadar", "Urlaub Zadar")):
    check(f"Ordnername bereinigt: {roh!r} -> {soll!r}", ft.bereinige_ordnername(roh) == soll, ft.bereinige_ordnername(roh))
ob = os.path.join(tempfile.mkdtemp(), "Kinder")
ft.BILD_ORDNER = ob
b = ft.ordner_begriffe(os.path.join(ob, "Kinder_Firmung_20190518", "Bilder", "Messe", "a.jpg"))
check("Vom Bilderordner bis zum Foto, allgemeine Namen ('Bilder') weg", b == ["Kinder", "Kinder Firmung 2019", "Messe"], b)
b = ft.ordner_begriffe(os.path.join(ob, "DCIM", "100CANON", "a.jpg"))
check("Nur allgemeine Unterordner: nur der Bilderordner", b == ["Kinder"], b)
ft.BILD_ORDNER = os.path.join(tempfile.mkdtemp(), "Bilder")
check("Bilderordner 'Bilder', Foto direkt darin: kein Hinweis", ft.ordner_hinweis(os.path.join(ft.BILD_ORDNER, "a.jpg")) == "")
b = ft.ordner_begriffe(os.path.join(ft.BILD_ORDNER, "Reisen", "Europa", "2019", "Italien", "Rom", "Kolosseum", "a.jpg"))
check("Höchstens die letzten 4 Ordner, reine Zahlen fallen weg", b == ["Europa", "Italien", "Rom", "Kolosseum"], b)
ft.BILD_ORDNER = ob
h = ft.ordner_hinweis(os.path.join(ob, "Kinder_Firmung_20190518", "a.jpg"))
check("Hinweis nennt den Ordner und verbietet Personennamen/Jahreszahlen als Tag",
      '"Kinder / Kinder Firmung 2019"' in h and "keine Personennamen" in h and "Keine Jahreszahlen" in h, h)
ft.ORDNERNAME_AN_KI = False
check("Schalter aus: kein Hinweis", ft.ordner_hinweis(os.path.join(ob, "Kinder_Firmung_20190518", "a.jpg")) == "")
ft.ORDNERNAME_AN_KI = True
uo = os.path.join(ob, "Hochzeit_2025"); os.makedirs(uo)
foto2 = os.path.join(uo, "b.jpg"); open(foto2, "wb").write(b"x")
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto2): {"SourceFile": foto2, "DateTimeOriginal": "2025:07:04 15:00:00"}}
ft.SPERR_DATEI = os.path.join(ob, "t.lock"); ft.AUFNAHMEZEIT_AN_KI = True; gesehen.clear()
with contextlib.redirect_stdout(io.StringIO()): ft.main()
p = gesehen[0] if gesehen else ""
check("Lauf: Ordnerhinweis in der Anfrage, nach dem festen Teil und vor der Aufnahmezeit",
      '"Kinder / Hochzeit 2025"' in p and p.index("Hochzeit 2025") < p.index("Aufnahmezeitpunkt")
      and p.startswith(ft.baue_prompt([])[:200]), p[-500:])

print("3c) Absicherung des Ordnerhinweises (Schritt 61)")
ft.BILD_ORDNER = ob; ft.ORDNERNAME_AN_KI = True
fp = os.path.join(ob, "Kinder_Firmung_20190518", "Messe", "a.jpg")
t, h = ft.pruefe_ordner_tags(["Kirche", "Kinder Firmung", "Firmung", "Priester"], fp)
check("Mehrteiliger Tag nur aus Ordnerwörtern fällt weg, 'Firmung' allein bleibt", t == ["Kirche", "Firmung", "Priester"]
      and "Ordnername-Tag weggelassen: Kinder Firmung" in h, (t, h))
t, h = ft.pruefe_ordner_tags(["Firmaung", "Kirche"], fp)
check("Tippfehler eines Ordnerworts (ab 7 Buchstaben) wird korrigiert", t == ["Firmung", "Kirche"]
      and "Firmaung -> Firmung" in h, (t, h))
t, h = ft.pruefe_ordner_tags(["Firmaung", "Firmung"], fp)
check("Korrektur ergibt keine Dublette", t == ["Firmung"], t)
t, h = ft.pruefe_ordner_tags(["Messer", "Rinder", "Weißer Hund"], fp)
check("Kurze Ordnerwörter (Messe, Kinder): keine Korrektur; Tags mit fremden Wörtern bleiben",
      t == ["Messer", "Rinder", "Weißer Hund"] and h == "", (t, h))
ft.ORDNERNAME_AN_KI = False
check("Ordnerhinweis aus: keine Änderung", ft.pruefe_ordner_tags(["Kinder Firmung"], fp) == (["Kinder Firmung"], ""))
ft.ORDNERNAME_AN_KI = True
ft.UNERWUENSCHTE_TAGS = {"kinder"}
r = ft.bereinige_ki_tags(["Kinder", "Kinder Firmung", "Kinderzimmer", "Kirche"], {})
check("Eigenes unerwünschtes Wort auch in mehrteiligen Tags, nicht in zusammengesetzten Wörtern",
      r == ["Kinderzimmer", "Kirche"], r)
ft.UNERWUENSCHTE_TAGS = set()
uo3 = os.path.join(ob, "Kinder_Firmung_2019"); os.makedirs(uo3)
foto3 = os.path.join(uo3, "c.jpg"); open(foto3, "wb").write(b"x")
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto3): {"SourceFile": foto3}}
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: ("Firmung in einer Kirche.", ["Kirche", "Kinder Firmung", "Firmaung", "Priester"])
ft.CSV_EXPORTIEREN = True
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Lauf: KI-Tags abgesichert, Hinweis in der CSV", zz.get("KI_Antwort_Tags") == "Kirche, Firmung, Priester"
      and "Ordnername-Tag weggelassen" in zz.get("Hinweis", "") and "Firmaung -> Firmung" in zz.get("Hinweis", ""), zz)
ft.CSV_EXPORTIEREN = False

print("3d) Höchstens 2 Hauptkategorien je Foto (Schritt 62)")
hk_vorher = list(ft.HAUPTKATEGORIEN)
ft.HAUPTKATEGORIEN = ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]
check("Standard: 2", ft.MAX_HAUPTKATEGORIEN == 2)
t, w = ft.begrenze_hauptkategorien(["Firmung", "Familie", "Kirche", "freunde", "Urlaub", "Kerze", "Geburtstag"])
check("Die ersten 2 bleiben (Groß-/Kleinschreibung egal), übrige Tags unberührt",
      t == ["Firmung", "Familie", "Kirche", "freunde", "Kerze"] and w == ["Urlaub", "Geburtstag"], (t, w))
ft.MAX_HAUPTKATEGORIEN = 0
check("0 = keine Grenze", ft.begrenze_hauptkategorien(["Familie", "Freunde", "Urlaub"]) == (["Familie", "Freunde", "Urlaub"], []))
ft.MAX_HAUPTKATEGORIEN = 2
foto4 = os.path.join(uo3, "d.jpg"); open(foto4, "wb").write(b"x")
ft.lese_alle_metadaten = lambda o: {os.path.normpath(foto4): {"SourceFile": foto4}}
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: ("Gruppe vor einem Haus.",
                                                         ["Familie", "Freunde", "Urlaub", "Ausflug", "Haus", "Hecke"])
ft.CSV_EXPORTIEREN = True
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Lauf: KI-Tags begrenzt, Hinweis in der CSV", zz.get("KI_Antwort_Tags") == "Familie, Freunde, Haus, Hecke"
      and "Hauptkategorien begrenzt (weggelassen: Urlaub, Ausflug)" in zz.get("Hinweis", ""), zz)
ft.analysiere_bild = lambda pfad, modell, prompt, vmap: ("Festlich gekleidete Gruppe vor einem Haus.",
                                                         ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier"])
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Nur Hauptkategorien: 2 bleiben, Foto wird trotzdem getaggt (Mindestzahl zählt die KI-Antwort)",
      zz.get("Status") == "Vergleich" and zz.get("KI_Antwort_Tags") == "Familie, Freunde", zz)   # Test im Vergleichsmodus
check("Auch nach Nachfrage nur Hauptkategorien: Hinweis in der CSV",
      "KI nennt fast nur Hauptkategorien (auch nach Nachfrage)" in zz.get("Hinweis", ""), zz.get("Hinweis"))

print("3d) Abgeschriebene Hauptkategorien-Liste: einmal nachfragen (Schritt 67)")
check("Schablone: 6 Hauptkategorien", ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]))
check("Schablone: 4 Hauptkategorien + 1 anderer Tag", ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub", "Ausflug", "Haus"]))
check("Keine Schablone: 4 Hauptkategorien + 2 konkrete Tags",
      not ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub", "Ausflug", "Haus", "Hecke"]))
check("Keine Schablone: 3 Hauptkategorien", not ft.ist_kategorien_schablone(["Familie", "Freunde", "Urlaub"]))
check("Keine Schablone: leer", not ft.ist_kategorien_schablone([]))
anfragen = []
def ki_schablone_dann_gut(pfad, modell, prompt, vmap):
    anfragen.append(prompt)
    if sys.modules["ft_inhalt"].anfrage("nachfrage") in prompt:
        return "Jugendliche mit Kerzen vor einem Haus.", ["Firmung", "Jugendliche", "Kerze", "Haus"]
    return "Gruppe vor einem Haus.", ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]
satz = ft.hauptkategorien_satz()
check("Nachfrage-Anfrage: ohne Hauptkategorien-Liste, mit Zusatz am Ende",
      satz and satz in ft.baue_prompt([]) and satz not in ft.nachfrage_prompt(ft.baue_prompt([]) + " Ordner X.")
      and ft.nachfrage_prompt(ft.baue_prompt([]) + " Ordner X.").endswith(" Ordner X." + sys.modules["ft_inhalt"].anfrage("nachfrage")))
ft.analysiere_bild = ki_schablone_dann_gut
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Nachfrage: zwei Anfragen, die zweite mit dem Zusatz und ohne die Liste",
      len(anfragen) == 2 and sys.modules["ft_inhalt"].anfrage("nachfrage") in anfragen[1] and sys.modules["ft_inhalt"].anfrage("nachfrage") not in anfragen[0]
      and satz in anfragen[0] and satz not in anfragen[1], len(anfragen))
check("Nachfrage erfolgreich: konkrete Tags der zweiten Antwort, die 2 Oberbegriffe der ersten hinten dran",
      zz.get("KI_Antwort_Tags") == "Firmung, Jugendliche, Kerze, Haus, Familie, Freunde"
      and zz.get("Neu_Beschreibung") == "Jugendliche mit Kerzen vor einem Haus.", zz)
check("Nachfrage erfolgreich: Hinweis 'Nachgefragt', nicht auf der Liste 'Bitte ansehen'",
      "Nachgefragt" in zz.get("Hinweis", "") and ft.grund_zum_ansehen(zz) is None, zz.get("Hinweis"))
def ki_nachfrage_fehler(pfad, modell, prompt, vmap):
    anfragen.append(prompt)
    if sys.modules["ft_inhalt"].anfrage("nachfrage") in prompt:
        raise RuntimeError("LM Studio weg")
    return "Gruppe vor einem Haus.", ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag"]
ft.analysiere_bild = ki_nachfrage_fehler
for f in glob.glob(os.path.join(ob, "_Tagging_*.csv")): os.remove(f)
with contextlib.redirect_stdout(io.StringIO()): ft.main()
d = sorted(glob.glob(os.path.join(ob, "_Tagging_*.csv")))
zz = list(csv.DictReader(open(d[-1], encoding="utf-8-sig"), delimiter=";"))[0] if d else {}
check("Nachfrage scheitert: erste Antwort gilt, kein Fehler, auf der Liste 'Bitte ansehen'",
      zz.get("Status") == "Vergleich" and zz.get("KI_Antwort_Tags") == "Familie, Freunde"
      and ft.grund_zum_ansehen(zz) == "KI nennt fast nur Hauptkategorien", zz)
ft.KATEGORIEN_NACHFRAGE = False; anfragen.clear()
ft.analysiere_bild = ki_schablone_dann_gut
with contextlib.redirect_stdout(io.StringIO()): ft.main()
check("KATEGORIEN_NACHFRAGE = False: nur eine Anfrage", len(anfragen) == 1, len(anfragen))
ft.KATEGORIEN_NACHFRAGE = True
ft.CSV_EXPORTIEREN = False; ft.HAUPTKATEGORIEN = hk_vorher

print("4) Ortsnamen-Vorsilben")
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]
check("Parroquia San José -> San José", ft.bereinige_ortsname("Parroquia San José") == "San José")
check("Groß-/Kleinschreibung egal", ft.bereinige_ortsname("parroquia  San José") == "San José")
check("Nur ganzes Wort (Parroquiano bleibt)", ft.bereinige_ortsname("Parroquiano Sur") == "Parroquiano Sur")
check("Nur die Vorsilbe allein bleibt stehen", ft.bereinige_ortsname("Parroquia") == "Parroquia")
check("Andere Orte unverändert", ft.bereinige_ortsname("Hallbergmoos") == "Hallbergmoos")
_e_quelle = open(os.path.join(os.path.dirname(os.path.abspath(SKRIPT)), "ft_einstellungen.py"),
                 encoding="utf-8").read()                                  # Standard im Programm
check("Schritt 199: Standard enthält Gemeinde/Marktgemeinde/Stadtgemeinde",
      'ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia", "Gemeinde", "Marktgemeinde", "Stadtgemeinde"]' in _e_quelle)
ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia", "Gemeinde", "Marktgemeinde", "Stadtgemeinde"]
check("Schritt 199: Marktgemeinde Musterdorf -> Musterdorf",
      ft.bereinige_ortsname("Marktgemeinde Musterdorf") == "Musterdorf")
check("Schritt 199: Gemeinde Beispielstadt -> Beispielstadt",
      ft.bereinige_ortsname("Gemeinde Beispielstadt") == "Beispielstadt")
check("Schritt 199: Gemeindeberg bleibt (nur ganzes Wort)", ft.bereinige_ortsname("Gemeindeberg") == "Gemeindeberg")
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
# Schritt 122: „palmen = Palme“ ist jetzt ein Synonym (Bibliothek-Synonyme gehen vor) - Beispiel ohne Synonym
r = ft.bereinige_ki_tags(["Kakteen"], {"kakteen": "Kakteen"})
check("Begriffe aus dem Bestand bleiben (Kakteen nicht verändert)", r == ["Kakteen"], r)

print("5b) Tageszeit-Prüfung")
ft.TAGESZEIT_PRUEFEN = True
def tz(tags, zeit):
    return ft.pruefe_tageszeit(list(tags), {"DateTimeOriginal": zeit} if zeit else {})
r, h = tz(["Flugzeug", "Sonnenuntergang"], "2020:02:15 07:33:07")
check("07:33 Sonnenuntergang -> Sonnenaufgang", r == ["Flugzeug", "Sonnenaufgang"] and "Sonnenaufgang" in str(h), (r, h))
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
meta_w = {"Subject": ["Forelle", "Thunfisch", "Fisch", "Mai 2019", "Max Mustermann", "Aal", "Wiese"],
          "PersonInImage": "Max Mustermann",
          "TagsList": ["Tiere/Forelle", "Personen/Erika Musterfrau", "KI-Tags/Grasfeld"]}
kt = ft.kontext_tags(meta_w, ["Aal"])
check("Kontext: eigene Tags ja, Person/Datum/alte KI-Tags nein", kt == ["Forelle", "Thunfisch", "Fisch", "Wiese"], kt)
h = ft.kontext_hinweis(meta_w, ["Aal"])
check("Kontext-Hinweis enthält Tags und 'widersprich ihnen nicht'", "Forelle, Thunfisch" in h and "widersprich" in h
      and "Aal" not in h and "Mustermann" not in h and "Musterfrau" not in h, h)
check("Ohne eigene Tags kein Hinweis", ft.kontext_hinweis({}, []) == "")
ft.MAX_KONTEXT_TAGS = 2
check("Höchstzahl wird eingehalten", ft.kontext_tags(meta_w, ["Aal"]) == ["Forelle", "Thunfisch"])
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
gui_datei = os.path.join(paket, "Fotiqueta.py")
try:
    import tkinter  # noqa: F401
    gui_da = os.path.isfile(gui_datei)
except ImportError:
    gui_da = False
if not gui_da:
    print("  (Oberfläche/tkinter nicht vorhanden - Teil 6 und 7 entfallen)")
else:
    ft.AUFNAHMEZEIT_AN_KI = True   # Standard wie im Skript (Schritt 199: Vorsilben mit Gemeinde/Markt-/Stadtgemeinde)
    ft.ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia", "Gemeinde", "Marktgemeinde", "Stadtgemeinde"]
    sys.modules["Fotiqueta_kern"] = ft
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
    check("Neue Felder haben Standardwerte", w2["AUFNAHMEZEIT_AN_KI"] is True
          and w2["ORTSNAMEN_VORSILBEN_ENTFERNEN"] == "Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde"
          and w2["TAGESZEIT_PRUEFEN"] is True, w2["ORTSNAMEN_VORSILBEN_ENTFERNEN"])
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
    check("Fenstertitel V27.01.01", gui.TITEL == "Fotiqueta – der lokale Foto-Tagger V27.01.01")

    print("7) Oberfläche: Restzeit beim Probelauf")
    # Schritt 211: die Oberfläche wertet die Kennung der Zeile aus (ft_ausgabe), nicht mehr den Text
    def bild(nr, gesamt, bearbeitet=False):
        return {"art": "bild", "nr": nr, "gesamt": gesamt, "bearbeitet": bearbeitet}
    bestand = lambda n: {"art": "bestand", "gesamt": n, "getaggt": 0, "offen": n}
    class W:
        def __init__(s): s.w = {}
        def configure(s, **k): s.w.update(k)
    uhr = [1000.0]
    gui.time.time = lambda: uhr[0]
    kacheln = lambda: {k: W() for k in ("rest", "je", "noch")}
    o = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                              erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None, status_werte=kacheln())
    gui.ft.PROBELAUF_ANZAHL = 100
    gui.App.aktualisiere_fortschritt(o, "Bestandsaufnahme: 1.352 Bilder", bestand(1352))
    for nr in range(1, 4):
        uhr[0] += 1; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Übersprungen (Marker)] a.jpg", bild(nr, 1352))
    for nr in range(4, 36):
        uhr[0] += 45; gui.App.aktualisiere_fortschritt(o, f"[{nr}/1352] [Vergleich] b.jpg -> T [x]", bild(nr, 1352, True))
    t = o.fortschritt_text.w.get("text", "")
    kw = {k: v.w.get("text") for k, v in o.status_werte.items()}
    check("Probelauf zählt nur analysierte Bilder (32 von 100)", t.startswith("Probelauf: 32 von 100"), t)
    check("Schritt 363: Restzeit für 68 Bilder à 45 s = 51 min in der Kachel, nicht mehr in der Zeile",
          "51 min" in str(kw["rest"]) and "verbleibend" not in t, (kw, t))
    check("Balken bis 100", o.balken.w.get("maximum") == 100 and o.balken.w.get("value") == 32, o.balken.w)
    check("Probelauf: Kacheln „je Bild“ 45 s und „Noch zu tun“ 68", kw["je"] == "45 s" and kw["noch"] == "68", kw)

    print("8) Oberfläche: Dauer je Bild im normalen Lauf")
    o2 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None, status_werte=kacheln())
    gui.ft.PROBELAUF_ANZAHL = 0
    gui.App.aktualisiere_fortschritt(o2, "Bestandsaufnahme: 26 Bilder", bestand(26))
    for nr in range(1, 13):
        uhr[0] += 4.2; gui.App.aktualisiere_fortschritt(o2, f"[{nr}/26] [Vergleich] b.jpg -> T [x]", bild(nr, 26, True))
    t2 = o2.fortschritt_text.w.get("text", "")
    kw2 = {k: v.w.get("text") for k, v in o2.status_werte.items()}
    check("Schritt 363: Zeile nur 'Bild 12 von 26', Kacheln 4,2 s je Bild, ~ 58 s, noch 14",
          t2 == "Bild 12 von 26" and kw2["je"] == "4,2 s" and "58 s" in str(kw2["rest"]) and kw2["noch"] == "14",
          (t2, kw2))
    # Schritt 136: Fall des Nutzers (1.866 Bilder, 3,9 s je Bild, 1.121 offen ≈ 72 min) -> „1 h 12 min“
    check("Restzeit über 60 min in Stunden: „1 h 12 min“ statt „72 min“",
          gui.zeit_text(72 * 60) == "1 h 12 min" and gui.zeit_text(45 * 60) == "45 min" and gui.zeit_text(75) == "75 s",
          (gui.zeit_text(72 * 60), gui.zeit_text(45 * 60), gui.zeit_text(75)))
    o3 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o3, "[1/26] [Vergleich] b.jpg -> T [x]", bild(1, 26, True))
    check("Beim ersten Bild noch keine Dauer (nur 'Bild 1 von 26')",
          o3.fortschritt_text.w.get("text") == "Bild 1 von 26", o3.fortschritt_text.w)
    check("Dauer je Bild: unter 10 s mit Komma", gui.dauer_je_bild_text(4.04) == "4,0 s", gui.dauer_je_bild_text(4.04))
    check("Dauer je Bild: ab 10 s ganze Sekunden", gui.dauer_je_bild_text(31.6) == "31 s", gui.dauer_je_bild_text(31.6))
    check("Dauer je Bild: ab 90 s in Minuten", gui.dauer_je_bild_text(150) == "2 min", gui.dauer_je_bild_text(150))

    print("9) Tausenderpunkt in der Anzeige (Schritt 66)")
    import ft_zahlen, foto_backups as fbk
    check("zahl: 999 / 1352 / 99234 / 1234567 / -2500",
          [ft_zahlen.zahl(x) for x in (999, 1352, 99234, 1234567, -2500)] == ["999", "1.352", "99.234", "1.234.567", "-2.500"])
    check("zahl: Text und Kommazahl bleiben, ganze float wird ganze Zahl",
          (ft_zahlen.zahl("abc"), ft_zahlen.zahl(2.5), ft_zahlen.zahl(3000.0)) == ("abc", "2.5", "3.000"))
    check("lies_zahl: mit und ohne Punkt", (ft_zahlen.lies_zahl("1.352"), ft_zahlen.lies_zahl("1352")) == (1352, 1352))
    check("Fortschritt aus der Kennung einer Bildzeile", gui.lese_fortschritt(bild(1200, 34527)) == (1200, 34527))
    check("Fortschritt aus der Kennung der Bestandsaufnahme (nicht „nach dem Lauf“)",
          gui.lese_fortschritt(bestand(34527)) == (None, 34527)
          and gui.lese_fortschritt(dict(bestand(34527), nach_lauf=True)) is None
          and gui.lese_fortschritt(None) is None and gui.lese_fortschritt({"art": "csv"}) is None)
    o4 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o4, "[1.200/34.527] [Fertig] a.jpg -> T [x]", bild(1200, 34527, True))
    check("Fortschrittszeile mit Tausenderpunkt", o4.fortschritt_text.w.get("text", "").startswith("Bild 1.200 von 34.527"),
          o4.fortschritt_text.w)
    gui.ft.PROBELAUF_ANZAHL = 2000
    o5 = types.SimpleNamespace(balken=W(), fortschritt_text=W(), lauf=types.SimpleNamespace(stopp_gewuenscht=False),
                               erstes_bild_zeit=None, bearbeitet=0, erster_treffer_zeit=None)
    gui.App.aktualisiere_fortschritt(o5, "[1.500/34.527] [Vergleich] a.jpg -> T [x]", bild(1500, 34527, True))
    check("Probelauf zählt auch Zeilen mit Tausenderpunkt",
          o5.fortschritt_text.w.get("text", "").startswith("Probelauf: 1 von 2.000 Bildern  (Bild 1.500 von 34.527"),
          o5.fortschritt_text.w)
    gui.ft.PROBELAUF_ANZAHL = 0
    text, warnen = gui.zusammenfassung_lauf({"ergebnis": "Aktualisiert: 1.234, Fehler KI: 1.001", "fehler": 1001,
                                             "aktualisiert": 1234, "gesichert": 1234, "ansehen": 1500},
                                            "normal", True)
    check("Zusammenfassung: Fehler aus der Kennung -> Warnung, Zahlen mit Punkt",
          warnen and "Sicherung: 1.234 Fotos" in text and "1.001 Fotos mit Fehler" in text
          and "Bitte ansehen: 499 Fotos" in text, text)       # Schritt 279: Fehler eigener roter Kasten, „ansehen“ = Rest
    check("Statuszeile übernimmt Punkte",
          gui.umbenennen_zusammenfassung("Umbenannt: 1.234 | Fehler: 0", {"art": "vorgang_ergebnis",
                                         "vorgang": "umbenennen", "anzahl": 1234, "fehler": 0})[1][0][0]
          == "Umbenannt: 1.234")
    check("Läufe-Text und Größe mit Punkt",
          (gui.laeufe_text(1200), fbk.groesse_text(1234.5 * 1024 ** 3), fbk.groesse_text(500))
          == ("1.200 Läufe", "1.234,5 GB", "500 Bytes"), (gui.laeufe_text(1200), fbk.groesse_text(1234.5 * 1024 ** 3)))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
