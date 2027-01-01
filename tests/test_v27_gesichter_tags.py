# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 70 (Schlagwörter: Grundformen, feste unerwünschte Wörter, Anlass aus dem Ordner, Kopien, Unerwünschte aus
# vorhandenen Tags, Rechtschreibung) und Schritt 71 (Gesichtserkennung: Rahmen-Umrechnung, Vorschläge, Gruppen,
# Entscheidungen, Schreiben wie digiKam, Fenster „Gesichter“). Modelle werden für die Vorschläge nicht gebraucht
# (künstliche Fingerabdrücke); geschrieben wird mit echtem ExifTool in eigene Testbilder.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, shutil, tempfile, subprocess, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    import numpy as np
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: numpy/Pillow fehlen"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_gesichter as G
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Schritt 70: Grundformen, feste unerwünschte Wörter, Anlass aus dem Ordner")
ft.BESTAND = {"priestern": "Priestern", "lagerregal": "Lagerregal"}
check("'Priester' wird nicht zu 'Priestern' (Dativ)", ft.mehrzahl_im_bestand("Priester") is None)
# Schritt 96: kleines Verb im Bestand ist keine Mehrzahl (Ordner „Thunfisch“: 'Fisch' wurde zu 'fischen')
ft.BESTAND = {"fischen": "fischen", "thunfisch": "thunfisch", "zeitungen": "Zeitungen", "fisch": "Fisch"}
check("'Fisch' wird nicht zum Verb 'fischen' angeglichen", ft.mehrzahl_im_bestand("Fisch") is None)
check("Großgeschriebene Mehrzahl auf -en weiter: 'Zeitung' -> 'Zeitungen'", ft.mehrzahl_im_bestand("Zeitung") == "Zeitungen")
ft.BESTAND = {"fisch": "Fisch"}
check("Verb der KI 'fischen' wird nicht zu 'Fisch'", ft.einzahl_im_bestand("fischen") is None)
check("Mehrzahl der KI 'Fischen' (groß) -> 'Fisch' weiter", ft.einzahl_im_bestand("Fischen") == "Fisch")
ft.BESTAND = {"priestern": "Priestern", "lagerregal": "Lagerregal"}
check("'Lagerregale' -> 'Lagerregal' geht weiter", ft.einzahl_im_bestand("Lagerregale") == "Lagerregal")
ft.BESTAND = {}
weg = ft.unerwuenscht()
check("Verwandtschaft und 'Anlass' sind unerwünscht, 'Familie' nicht",
      {"mutter", "bruder", "oma", "anlass"} <= weg and "familie" not in weg)
# Schritt 133: 'Personen' und 'Berger' (nsfw-caption, Ordner Großglockner) - auch mit eigener Bibliothek
check("'Person', 'Personen' und 'Berger' sind immer unerwünscht",
      {"person", "personen", "berger"} <= weg and {"person", "personen", "berger"} <= set(E.IMMER_UNERWUENSCHT))
check("bereinige_ki_tags lässt 'Personen' und 'Berger' weg, 'Berg' bleibt",
      ft.bereinige_ki_tags(["Berger", "Schnee", "Personen", "Berg", "Holzbank"], {}) == ["Schnee", "Berg", "Holzbank"])
ft.VERWANDTSCHAFT_ERLAUBEN = True
check("Schalter VERWANDTSCHAFT_ERLAUBEN", "mutter" not in ft.unerwuenscht())
ft.VERWANDTSCHAFT_ERLAUBEN = False
check("bereinige_ki_tags lässt 'Mutter' und 'Anlass' weg",
      ft.bereinige_ki_tags(["Kirche", "Mutter", "Anlass", "Kerze"], {}) == ["Kirche", "Kerze"])
basis = tempfile.mkdtemp()
ft.BILD_ORDNER = os.path.join(basis, "Firmung_Max")
ft.ORDNERNAME_AN_KI = True; ft.ANLASS_AUS_ORDNER = True
foto = os.path.join(ft.BILD_ORDNER, "Messe", "a.jpg")
check("Anlässe aus 'Firmung_Max/Messe'", ft.anlaesse_im_ordner(foto) == ["Firmung", "Messe"], ft.anlaesse_im_ordner(foto))
tags, neu = ft.anlass_aus_ordner(["Ausflug", "Kirche", "Fest"], foto)
check("Anlass kommt vorne dazu, 'Ausflug'/'Fest' fallen weg", tags == ["Firmung", "Messe", "Kirche"] and neu, tags)
ft.BILD_ORDNER = os.path.join(basis, "Geburtstagsfeier_Oma_2020")
check("Anlass am Wortanfang ('Geburtstagsfeier')",
      ft.anlaesse_im_ordner(os.path.join(ft.BILD_ORDNER, "x.jpg")) == ["Geburtstag"])
ft.ANLASS_AUS_ORDNER = False
check("Schalter ANLASS_AUS_ORDNER aus", ft.anlass_aus_ordner(["Ausflug"], foto) == (["Ausflug"], ""))
ft.ANLASS_AUS_ORDNER = True

print("2) Schritt 70: Kopien ohne Vorgeschichte, Unerwünschte aus vorhandenen Tags")
meta = {"Subject": ["Priestern", "Mutter", "Kirche"], "Keywords": ["Priestern", "Mutter", "Kirche"],
        "TagsList": ["Priestern", "Mutter", "Kirche", "Personen/Anna Muster"], "RegionName": ["Anna Muster"],
        "HistorySoftwareAgent": ["ExifTool (Fotiqueta)"]}
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}, "ohne_vorgeschichte": True}
ft.MARKER_OHNE_PROTOKOLL_ALS_KI = True; ft.KI_TAGS_ERSETZEN = True
alt = ft.hole_alte_ki(kontext, "a.jpg", meta)
check("Kopie: vorhandene Sach-Tags gelten als frühere KI-Tags (ohne Personen)",
      sorted(alt["subject"]) == ["Kirche", "Mutter", "Priestern"], alt)
plan = ft.plane_tags(meta, ["Priester", "Kirche"], kontext, "a.jpg")
check("Kopie: alte KI-Tags werden ersetzt, Person bleibt",
      "Priestern" not in plan["subject"] and "Priester" in plan["subject"] and "Anna Muster" not in plan["entfernt"],
      plan)
kontext["ohne_vorgeschichte"] = False
check("Mit Vorgeschichte (Berichte da): nichts als KI-Tag erkannt", ft.hole_alte_ki(kontext, "a.jpg", meta)["subject"] == [])
ft.UNERWUENSCHTE_AUS_VORHANDENEN = True
ft.DIGIKAM_TAGSLIST_ERGAENZEN = False
plan = ft.plane_tags(meta, ["Kirche"], kontext, "a.jpg")
check("Unerwünschte aus vorhandenen Tags: 'Mutter' weg (Subject und TagsList), Person bleibt",
      "Mutter" not in plan["subject"] and plan["tagslist"] is not None and "Mutter" not in plan["tagslist"]
      and "Personen/Anna Muster" in plan["tagslist"], plan)
# Schritt 133: 'Personen' als Sach-Tag fällt weg, der digiKam-Zweig „Personen/…“ bleibt
meta_p = {"Subject": ["Personen", "Berger", "Kirche", "Anna Muster"], "Keywords": ["Personen", "Berger", "Kirche"],
          "TagsList": ["Personen", "Personen/Anna Muster", "Berger", "Kirche"], "RegionName": ["Anna Muster"]}
plan = ft.plane_tags(meta_p, ["Kirche"], kontext, "b.jpg")
check("Unerwünschte aus vorhandenen: 'Personen'/'Berger' weg, Person und Zweig „Personen/…“ bleiben",
      "Personen" not in plan["subject"] and "Berger" not in plan["subject"] and "Anna Muster" in plan["subject"]
      and plan["tagslist"] is not None and "Personen/Anna Muster" in plan["tagslist"]
      and "Berger" not in plan["tagslist"], plan)
ft.UNERWUENSCHTE_AUS_VORHANDENEN = False; ft.DIGIKAM_TAGSLIST_ERGAENZEN = True

print("3) Schritt 70: Rechtschreibung (Windows-Prüfung)")
ft.RECHTSCHREIBPRUEFUNG = True
tags, hinweis = ft.pruefe_tags(["Getränkbecher", "Kirche"], "Jugendliche halten Getränkebecher.", set())
if ft.ist_richtig("Kirche") is None:
    print("  (Windows-Rechtschreibprüfung nicht verfügbar - Teil übersprungen)")
    check("Ohne Prüfung bleiben die Tags unverändert", tags == ["Getränkbecher", "Kirche"])
else:
    check("'Getränkbecher' -> 'Getränkebecher' (steht so in der Beschreibung)",
          tags == ["Getränkebecher", "Kirche"] and "Rechtschreibung" in hinweis, (tags, hinweis))
    tags, hinweis = ft.pruefe_tags(["Firibekleidung", "Kirche"], "", set())
    check("Unbekanntes Wort nur als Hinweis (nicht weggelassen)", "Firibekleidung" in tags and "Unbekannt" in hinweis)
    ft.UNBEKANNTE_TAGS_WEGLASSEN = True
    tags, _ = ft.pruefe_tags(["Firibekleidung", "Kirche"], "", set())
    check("Mit UNBEKANNTE_TAGS_WEGLASSEN fällt es weg", tags == ["Kirche"], tags)
    ft.UNBEKANNTE_TAGS_WEGLASSEN = False
    check("Bekannte Wörter werden nicht geprüft", ft.pruefe_tags(["Xyzfantasie"], "", {"xyzfantasie"})[0] == ["Xyzfantasie"])

print("4) Schritt 71: Rahmen-Umrechnung, Maskierung, Mindestbreite")
for o in (1, 3, 6, 8):
    b = np.array([120.0, 40.0, 50.0, 70.0])
    zur = G.mwg_zu_box(G.box_zu_mwg(b, 1000, 750, o), 1000, 750, o)
    check(f"Rahmen hin und zurück (Drehung {o})", np.allclose(zur, b, atol=0.1), zur)
check("Drehung 6: Rahmen bezieht sich auf das UNgedrehte Bild",
      G.box_zu_mwg(np.array([0, 0, 100, 200]), 1000, 2000, 6) == {"X": 0.05, "Y": 0.95, "W": 0.1, "H": 0.1},
      G.box_zu_mwg(np.array([0, 0, 100, 200]), 1000, 2000, 6))
check("ExifTool-Struktur: Komma, ], }, | maskiert", G._struktur("A, B]}|C") == "A|, B|]|}||C")
ft.GESICHT_MIN_PX = 80
check("Mindestbreite: 80 ab 1.600 px, kleine Bilder anteilig, nie unter 40",
      (G.mindestbreite(4000), G.mindestbreite(800), G.mindestbreite(300)) == (80, 40.0, 40.0))

print("5) Schritt 71: Vorschläge, Gruppen, Regel „ein Name je Foto“, Entscheidungen")
os.environ["APPDATA"] = tempfile.mkdtemp()
rng = np.random.default_rng(7)
def einheit(v):
    return (v / np.linalg.norm(v)).astype(np.float32)
basis_vek = {n: einheit(rng.normal(size=128)) for n in ("Anna", "Bert", "Clara", "Fremd")}
def gesicht(n, rausch=0.6):
    """Künstlicher Fingerabdruck: Grundvektor der Person + Rauschen (zwei Gesichter derselben Person ~0,7 ähnlich)."""
    return einheit(basis_vek[n] + rausch * rng.normal(size=128) / np.sqrt(128))
samml = {"v": [], "name": [], "pfad": [], "stand": {}}
for n in ("Anna", "Bert", "Clara"):
    for i in range(6):
        samml["v"].append(gesicht(n)); samml["name"].append(n); samml["pfad"].append(f"X:\\alt\\{n}{i}.jpg")
G.speichere_sammlung(samml)
ordner = tempfile.mkdtemp()
od = G.OrdnerDaten(ordner)
def neu(rel, n, breite=300, schaerfe=400, vorh=""):
    i = od.naechste_id; od.naechste_id += 1
    od.g[i] = {"rel": rel, "v": gesicht(n), "box": np.array([10 + 50 * len(od.g), 10, 40, 40], np.float32),
               "breite": breite, "schaerfe": schaerfe, "lang": 4000.0, "name": vorh, "groesse": (800, 600)}
    od.fotos.setdefault(rel, {"mtime": 0, "ids": []})["ids"].append(i)
    Image.new("RGB", (60, 60), (200, 150, 120)).save(od.ausschnitt_pfad(i))
    return i
a1, b1 = neu("f1.jpg", "Anna"), neu("f1.jpg", "Bert")
a2, x2 = neu("f2.jpg", "Anna"), neu("f2.jpg", "Fremd")
x3 = neu("f3.jpg", "Fremd")
a4a, a4b = neu("f4.jpg", "Anna"), neu("f4.jpg", "Anna")            # zweimal „Anna“ auf einem Foto
klein = neu("f5.jpg", "Clara", breite=50)
v5 = neu("f6.jpg", "Clara", vorh="Bert")                           # digiKam sagt Bert, sieht aber aus wie Clara
od.speichere()
vs = G.Vorschlaege(od)
k = vs.pos
check("Vorschlag Anna (sicher) und Bert", (vs.p1[k[a1]], vs.stufe(k[a1]), vs.p1[k[b1]]) == ("Anna", "hoch", "Bert"),
      (vs.p1[k[a1]], vs.stufe(k[a1])))
check("Regel „ein Name je Foto“: zweites Anna-Gesicht bekommt nicht auch Anna",
      [vs.p1[k[a4a]], vs.p1[k[a4b]]].count("Anna") == 1, (vs.p1[k[a4a]], vs.p1[k[a4b]]))
check("Zu kleines Gesicht ist ausgeblendet", vs.status(k[klein]) == "ausgeblendet")
gr = {s[0]: (t, ks) for s, t, ks in vs.gruppen()}
check("Unbekannte gleicher Person in einer Gruppe „Unbekannt 1“", sorted(gr["u"][1]) == sorted([k[x2], k[x3]]), gr.get("u"))
check("Vorhandener digiKam-Name im Verdacht: Gruppe „Prüfen“", k[v5] in gr["pruefen"][1], gr["pruefen"])
vs.setze([k[x2], k[x3]], "name", "Neu Person")
check("Neuer Name gilt sofort als Vorschlag-Grundlage", "Neu Person" in vs.personen())
vs.setze([k[b1]], "ignoriert")
check("Entscheidungen werden gespeichert", json.load(open(od.entsch_datei, encoding="utf-8"))["entsch"])
check("Rückgängig nimmt die letzte Entscheidung zurück", vs.rueckgaengig() and vs.status(k[b1]) is None)
n_offen, n_fotos = vs.offen_zahl()
check("Offen-Zahl ohne ausgeblendete/vorhandene", n_offen == 5 and n_fotos == 3, (n_offen, n_fotos))
od2 = G.OrdnerDaten(ordner)
check("Gesichter und Entscheidungen überstehen Neustart", len(od2.g) == len(od.g) and od2.entsch == od.entsch)

print("6) Schritt 71: Schreiben wie digiKam (echtes ExifTool)")
et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
if not os.path.isfile(et) and not shutil.which(et):
    print("  (ExifTool nicht gefunden - Teil übersprungen)")
else:
    ft.EXIFTOOL = et
    bilder = tempfile.mkdtemp()
    for n in ("s1.jpg", "s2.jpg"):
        Image.new("RGB", (800, 600), (90, 120, 160)).save(os.path.join(bilder, n))
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Urlaub", "-XMP:Subject=Urlaub",
                    "-IPTC:Keywords=Urlaub", os.path.join(bilder, "s1.jpg")], check=True)
    ft.SICHERUNG_ERSTELLEN = True; ft.SICHERUNG_ORDNER = tempfile.mkdtemp(); ft.BILD_ORDNER = bilder
    ft.PERSONEN_ELTERNTAG = "Personen"
    odw = G.OrdnerDaten(bilder)
    for rel, n, box in (("s1.jpg", "Anna", [100, 100, 80, 100]), ("s2.jpg", "Bert, Jr.", [300, 200, 60, 80])):
        i = odw.naechste_id; odw.naechste_id += 1
        odw.g[i] = {"rel": rel, "v": gesicht("Anna"), "box": np.array(box, np.float32), "breite": 200, "schaerfe": 300,
                    "lang": 800.0, "name": "", "groesse": (800, 600)}
        odw.fotos[rel] = {"mtime": 0, "ids": [i]}
        odw.entsch[i] = {"a": "name", "n": n}
    vsw = G.Vorschlaege(odw)
    with contextlib.redirect_stdout(io.StringIO()):
        ok_, fehler_ = G.schreibe_namen(odw, vsw)
    check("Zwei Fotos geschrieben, keine Fehler", (ok_, fehler_) == (2, 0), (ok_, fehler_))

    def lies(n):
        return json.loads(subprocess.run([et, "-j", "-n", "-struct", "-RegionInfo", "-RegionInfoMP", "-TagsList",
                                          "-HierarchicalSubject", "-LastKeywordXMP", "-CatalogSets", "-Subject",
                                          "-Keywords", os.path.join(bilder, n)], capture_output=True).stdout)[0]
    m1, m2 = lies("s1.jpg"), lies("s2.jpg")
    r1 = m1["RegionInfo"]["RegionList"][0]
    check("MWG-Gesichtsbereich mit Name, Typ und Position", r1["Name"] == "Anna" and r1["Type"] == "Face"
          and abs(r1["Area"]["X"] - 0.175) < 0.001 and abs(r1["Area"]["W"] - 0.1) < 0.001, r1)
    check("Microsoft-Gesichtsbereich", m1["RegionInfoMP"]["Regions"][0]["PersonDisplayName"] == "Anna")
    check("Personen-Tags wie digiKam, eigene Tags bleiben",
          "Personen/Anna" in m1["TagsList"] and "Urlaub" in m1["TagsList"]
          and "Personen|Anna" in m1["HierarchicalSubject"] and "Anna" in m1["Subject"] and "Anna" in m1["Keywords"]
          and "Personen/Anna" in m1["LastKeywordXMP"] and "Personen|Anna" in m1["CatalogSets"], m1)
    check("Komma im Namen bleibt erhalten", m2["RegionInfo"]["RegionList"][0]["Name"] == "Bert, Jr.", m2)
    check("Geschriebene Namen gelten danach als „vorhanden“, Entscheidungen leer",
          not odw.entsch and sorted(g["name"] for g in odw.g.values()) == ["Anna", "Bert, Jr."])
    check("Lernsammlung um die geschriebenen Gesichter ergänzt", "Bert, Jr." in set(G.lade_sammlung()["name"]))
    laeufe = os.path.join(ft.SICHERUNG_ORDNER, "Laeufe")
    check("Lauf-Sicherung angelegt (rückgängig im Reiter „Sicherungen“)",
          os.path.isdir(laeufe) and any(os.listdir(laeufe)))
    # Korrektur: vorhandenen Namen ändern -> alter Personen-Tag weg
    i = next(iter(odw.fotos["s1.jpg"]["ids"]))
    odw.entsch[i] = {"a": "name", "n": "Clara"}
    with contextlib.redirect_stdout(io.StringIO()):
        G.schreibe_namen(odw, G.Vorschlaege(odw))
    m1 = lies("s1.jpg")
    namen = [r["Name"] for r in m1["RegionInfo"]["RegionList"]]
    check("Korrektur: derselbe Rahmen heißt jetzt Clara, kein doppelter Rahmen", namen == ["Clara"], namen)
    check("Korrektur: 'Personen/Anna' und 'Anna' entfernt, 'Personen/Clara' da",
          "Personen/Anna" not in m1["TagsList"] and "Anna" not in m1["Subject"] and "Personen/Clara" in m1["TagsList"],
          m1)

    print("6b) Schritt 107: Sicherung beim Schreiben von Namen")
    import ft_exiftool as X
    echt_run = X.run_exiftool

    def neue_entsch(rel, name):
        odw.entsch[next(iter(odw.fotos[rel]["ids"]))] = {"a": "name", "n": name}

    def laeufe_liste():
        return sorted(os.listdir(laeufe)) if os.path.isdir(laeufe) else []

    def neuer_lauf(vorher):
        neu_l = [l for l in laeufe_liste() if l not in vorher]
        if len(neu_l) != 1:
            return None, [], {}
        lauf = os.path.join(laeufe, neu_l[0])
        zl = [json.loads(z) for z in open(os.path.join(lauf, "lauf.jsonl"), encoding="utf-8") if z.strip()]
        return lauf, zl, json.load(open(os.path.join(lauf, "lauf.json"), encoding="utf-8"))

    def schreiben_mit(attrappe=None):
        if attrappe:
            X.run_exiftool = attrappe
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return G.schreibe_namen(odw, G.Vorschlaege(odw))
        finally:
            X.run_exiftool = echt_run

    # (1) Modus „Nur analysieren“ im Reiter „Fotos taggen“ verhinderte die Lauf-Sicherung, geschrieben wurde trotzdem
    vorher = laeufe_liste()
    ft.NUR_ANALYSIEREN = True
    neue_entsch("s2.jpg", "Dora")
    try:
        ok_, fehler_ = schreiben_mit()
    finally:
        ft.NUR_ANALYSIEREN = False
    lauf, zl, kopf = neuer_lauf(vorher)
    check("Modus „Nur analysieren“: Namen trotzdem MIT Lauf-Sicherung geschrieben",
          (ok_, fehler_) == (1, 0) and lauf and len(zl) == 1, (ok_, fehler_, zl))
    ft.NUR_VERGLEICHEN = True
    vorher = laeufe_liste()
    neue_entsch("s2.jpg", "Dora Zwei")
    try:
        ok_, fehler_ = schreiben_mit()
    finally:
        ft.NUR_VERGLEICHEN = False
    check("Vergleichsmodus: ebenfalls mit Lauf-Sicherung", (ok_, fehler_) == (1, 0) and neuer_lauf(vorher)[0])

    # (2a + 2c) Zeitlimit beim Schreiben: Sicherung bleibt, „_exiftool_tmp“ wird aufgeräumt
    def haengt(args, timeout=None):
        if args and args[0] == "-j":                  # Lesen klappt
            return echt_run(args, timeout=timeout)
        open(args[-1] + "_exiftool_tmp", "wb").close()
        raise X.ExifToolZeitueberschreitung("Test: Zeitlimit")
    vorher = laeufe_liste()
    neue_entsch("s2.jpg", "Emil")
    ok_, fehler_ = schreiben_mit(haengt)
    lauf, zl, kopf = neuer_lauf(vorher)
    check("Zeitlimit beim Schreiben: Fehler gezählt, Sicherung bleibt (nicht verworfen)",
          fehler_ == 1 and lauf and len(zl) == 1 and not zl[0].get("verworfen")
          and os.path.isfile(os.path.join(lauf, zl[0]["sicherung"])) and kopf.get("anzahl") == 1, (fehler_, zl, kopf))
    check("Herkunft „Gesichter zuordnen“ im Kopf (Spalte „Art“, Schritt 161)", kopf.get("art") == ft.ART_GESICHTER, kopf)
    check("Zeitlimit: halbe Zwischendatei „_exiftool_tmp“ aufgeräumt",
          not os.path.exists(os.path.join(bilder, "s2.jpg_exiftool_tmp")))

    # (2b) Fehler schon beim Lesen des 2. Fotos: kein „verworfen“-Eintrag, Anzahl stimmt
    def s2_kaputt(args, timeout=None):
        if str(args[-1]).endswith("s2.jpg"):
            raise OSError("Test: Lesen gescheitert")
        return echt_run(args, timeout=timeout)
    vorher = laeufe_liste()
    neue_entsch("s1.jpg", "Anna")                      # s2 hat noch „Emil“ offen
    ok_, fehler_ = schreiben_mit(s2_kaputt)
    lauf, zl, kopf = neuer_lauf(vorher)
    check("Lesefehler beim 2. Foto: nur das 1. gesichert, kein „verworfen“, Anzahl 1",
          (ok_, fehler_) == (1, 1) and lauf and len(zl) == 1 and not any(z.get("verworfen") for z in zl)
          and kopf.get("anzahl") == 1, (ok_, fehler_, zl, kopf))

    # (2d) Sicherung an, aber kein Sicherungsordner: „…_original“ neben dem Foto (wie beim Taggen)
    ordner_alt, ft.SICHERUNG_ORDNER = ft.SICHERUNG_ORDNER, ""
    try:
        ok_, fehler_ = schreiben_mit()                 # schreibt das offene „Emil“ in s2
    finally:
        ft.SICHERUNG_ORDNER = ordner_alt
    check("Ohne Sicherungsordner: „s2.jpg_original“ neben dem Foto",
          (ok_, fehler_) == (1, 0) and os.path.isfile(os.path.join(bilder, "s2.jpg_original")), (ok_, fehler_))

print("7) Schritt 71: Fenster „Gesichter“")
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
except Exception as e:
    root = None
    print(f"  (kein Fenster möglich: {e} - Teil übersprungen)")
if root:
    import Fotiqueta as gui
    app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
    app.vars["BILD_ORDNER"].set(ordner)
    ft.BILD_ORDNER = ordner
    for d in ("f1.jpg", "f2.jpg", "f3.jpg", "f4.jpg", "f5.jpg", "f6.jpg"):
        Image.new("RGB", (800, 600), (100, 100, 100)).save(os.path.join(ordner, d))
    f = gui.GesichterFenster(app, G.OrdnerDaten(ordner))
    root.update()
    titel = [t for s, t, ks in f.gruppen_liste if ks]
    check("Fenster zeigt Gruppen (Vorschläge, Prüfen, Bestätigt …)", "Anna" in titel and "Prüfen" in titel, titel)
    # Schritt 546 (Nutzer 30.12.2026: „Die Buttons rechts springen – je nach Textlänge – hoch und runter“)
    def _hoehen(foto="a.jpg", vorschlag="Kein Vorschlag"):
        f.l_foto.configure(text=foto); f.l_vorschlag.configure(text=vorschlag); root.update()
        return [b[0].winfo_rooty() - f.fenster.winfo_rooty() for b in f.knoepfe.values()]
    f.fenster.state("normal"); f.fenster.geometry("1400x900+0+0"); root.update()
    f.oeffne_gruppe(("v", "Anna")); kurz = _hoehen(); lang = _hoehen("Langer Ordnername " * 20, "Vorschlag: Anna " * 12)
    check("Knöpfe rechts: gleiche Stelle bei kurzem und langem Text", kurz == lang and len(set(kurz)) == 8, (kurz, lang))
    _grau = f.knoepfe["behalten"][0].instate(["disabled"])
    f.oeffne_gruppe(("pruefen",)); check("… und in der Gruppe „Prüfen“ („behalten“ sonst grau)", _hoehen() == kurz and _grau
          and f.knoepfe["behalten"][0].instate(["!disabled"]), (kurz, _hoehen(), f.gruppe))
    for _h in (780, 700, 640):                             # Windows-Lauf 30.12.2026: langer Text verdrängte die unterste Zeile
        f.fenster.geometry(f"1400x{_h}+0+0"); root.update(); _a = _hoehen(); _b = _hoehen("Langer Ordnername " * 30, "Vorschlag: Anna " * 20)
        check(f"… auch bei {_h} px Fensterhöhe, Datenschutz-Zeile bleibt", _a == _b and f.l_datenschutz.winfo_rooty() + f.l_datenschutz.winfo_height()
              <= f.fenster.winfo_rooty() + f.fenster.winfo_height() and f.l_datenschutz.winfo_height() > 15, (_a, _b))
    f.fenster.geometry("1400x900+0+0"); root.update(); _hoehen(vorschlag="Kein Vorschlag (am ähnlichsten: Clara -0,12, zu unsicher) " * 2)
    check("Schritt 558: Text rechts bricht nach dem wirklichen Platz um", f.l_vorschlag.winfo_reqwidth() <= f.vorschau.winfo_width()
          and f.l_vorschlag.winfo_width() >= f.l_vorschlag.winfo_reqwidth(), (f.l_vorschlag.winfo_reqwidth(), f.vorschau.winfo_width()))
    f.fenster.geometry("1400x640+0+0"); root.update()
    _u = f.b_zurueck.winfo_rooty()
    check("niedriges Fenster: alle Knöpfe ganz zu sehen", all(b[0].winfo_ismapped() and b[0].winfo_height() >= 20
          and b[0].winfo_rooty() + b[0].winfo_height() <= _u for b in f.knoepfe.values()), [(b[0].winfo_rooty(), b[0].winfo_height()) for b in f.knoepfe.values()] + [_u])
    # Schritt 548 (Nutzer 30.12.2026: „Wie finde ich jetzt den 2. Namen am schnellsten?“)
    f.fenster.geometry("1400x900+0+0"); root.update(); f.oeffne_gruppe(("v", "Anna")); f.alle_markieren(); root.update()
    check("nur ein Name in der Gruppe: kein Link", f.l_andere.cget("text") == "" and f.andere_namen() == [])
    _k = f.ansicht[-1]; _p1 = f.vs.p1[_k]; f.vs.p1[_k] = "Bert"            # wie nach weiterem Lernen: Vorschlag geändert
    f.liste_fuellen(); f.zeichne_kacheln(); root.update()
    check("Vorschlag geändert: Link nennt den Namen, Gruppe bleibt stehen", f.l_andere.cget("text") == "1 anderer Name: Bert – anzeigen"
          and len(f.ansicht) == 3, f.l_andere.cget("text"))
    _neu = [f.cv.itemcget(i, "text") for i in f.cv.find_all() if f.cv.type(i) == "text"]
    check("… Bild mit „neu“ und anderem Namen", "neu · anderer Name" in _neu and "Bert" in _neu, _neu)
    def _rahmen(k):                                          # (Farbe, sitzt genau um das Bild?)
        r = f._rahmen_items.get(k)
        if not r or not r["rahmen"] or f.cv.itemcget(r["rahmen"], "state") != "normal": return None
        x0, y0, x1, y1 = f.cv.bbox(f._bild_items[k]); a, d = f.cv.coords(r["rahmen"]), r["dicke"]
        return f.cv.itemcget(r["rahmen"], "fill"), max(abs(p - q) for p, q in zip(a, (x0 - d, y0 - d, x1 + d, y1 + d))) <= 1
    root.update()
    check("Schritt 550: anderer Name - dicker roter Rahmen genau um das Bild, auch markiert", _k in f.markiert and _rahmen(_k) == (f.TYPEN["anders"][0], True)
          and f._rahmen_items[_k]["dicke"] == 5, _rahmen(_k))
    check("… „sicher“ ohne Rahmen", [_rahmen(k) for k in f.ansicht if k != _k] == [None, None])
    def _schild(k):                                          # (Farbe, Zahl, sitzt in der linken oberen Ecke?)
        r = f._rahmen_items[k]; g, z = r["schild"]; x0, y0, _, _ = f.cv.bbox(f._bild_items[k]); a = f.cv.coords(g); b = f.cv.bbox(z)
        return f.cv.itemcget(g, "fill"), f.cv.itemcget(z, "text"), abs(a[0] - x0 + r["dicke"]) <= 1 and abs(a[1] - y0 + r["dicke"]) <= 1 \
            and a[0] < b[0] and a[1] <= b[1] and b[2] < a[2] and b[3] <= a[3] and f.cv.itemcget(z, "state") == "normal"
    _komma = sys.modules["ft_sprache"].dezimal
    check("Schritt 551: Schild mit Ähnlichkeit links oben im Bild, Farbe je Typ", all(_schild(k) == (f.TYPEN[t][0], _komma(f.vs.s1[k]), True)
          for k, t in [(_k, "anders")] + [(k, "sicher") for k in f.ansicht if k != _k]), [_schild(k) for k in f.ansicht])
    check("… darunter Name und Status", {"Anna", "sicher"} <= set(_neu), _neu)
    check("… Bildgrößen eine Stufe größer, Mittel voreingestellt", [g for _, g in f.GROESSEN] == [120, 160, 220] and f.kgr.get() == 160)
    def _hell(c):
        r = [x / 65535 for x in f.cv.winfo_rgb(c)]; r = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in r]
        return 0.2126 * r[0] + 0.7152 * r[1] + 0.0722 * r[2]
    def _kontrast(a, b): a, b = sorted((_hell(a), _hell(b)), reverse=True); return (a + 0.05) / (b + 0.05)
    _typ = [f.kachel_typ(_k, c, a) for c, a in ((f.GRUEN, False), (f.WARNFARBE, False), (f.GRAU, False), (f.GRUEN, True))]
    check("… Typ je Farbsinn", _typ == ["sicher", "pruefen", "unbekannt", "anders"], _typ)
    _k45 = {(n, g): round(_kontrast(t[1], g), 1) for n, t in f.TYPEN.items() for g in ("white", "#e3edfa", "#d6e6fb")}
    check("… farbige Schrift gut lesbar (4,5:1), auch auf markierten Kacheln", min(_k45.values()) >= 4.5, _k45)
    f.aktiv = f.ansicht[0]; f.l_andere.event_generate("<Button-1>"); root.update()
    check("… Klick springt hin, Markierung bleibt", f.aktiv == _k and len(f.markiert) == 3, (f.aktiv, _k, f.markiert))
    f.markiere_aktiv(); root.update()
    check("… Leertaste nimmt es heraus: Knopf wieder mit einem Namen", f.knoepfe["ok"][0].cget("text").startswith("Bestätigen: Anna (2)"),
          f.knoepfe["ok"][0].cget("text"))
    f.vs.stufe, _st = (lambda k, _alt=f.vs.stufe: "mittel" if k == f.ansicht[0] else _alt(k)), f.vs.stufe
    f.zeichne_kacheln(); root.update()
    check("… „bitte prüfen“ mit gelbem Rahmen", _rahmen(f.ansicht[0]) == (f.TYPEN["pruefen"][0], True), _rahmen(f.ansicht[0]))
    del f.vs.stufe
    # Schritt 553 (Nutzer 30.12.2026: „‚Sichere markieren‘ einbauen“)
    f.alle_markieren(); f.vs.stufe = lambda k, _alt=f.vs.stufe: "mittel" if k == f.ansicht[0] else _alt(k)
    f.zeichne_kacheln(); root.update()
    check("Knopf „Sichere markieren“ nennt die Zahl", f.b_sichere.cget("text") == "Sichere markieren (1)", f.b_sichere.cget("text"))
    _reihe = f.b_sichere.master.pack_slaves(); _x = _reihe[1].winfo_x()          # Schritt 563
    check("„Sichere markieren“ steht vor „Alle markieren“", _reihe[0] is f.b_sichere and "Alle markieren" in _reihe[1].cget("text"))
    f.b_sichere.configure(text="Sichere markieren (123)"); root.update()
    check("andere Zahl: die Knöpfe daneben wandern nicht", _reihe[1].winfo_x() == _x, (_x, _reihe[1].winfo_x()))
    f.b_sichere.configure(text="Sichere markieren (1)")
    f.b_sichere.invoke(); root.update()
    check("… markiert nur die grünen - nicht „bitte prüfen“, nicht den anderen Namen", f.markiert == {f.ansicht[1]} and f.ansicht[2] == _k
          and f.aktiv == f.ansicht[1], (f.markiert, f.ansicht, _k))
    check("… Bestätigen gilt genau für diese", f.ziele() == [f.ansicht[1]] and f.knoepfe["ok"][0].cget("text").startswith("Bestätigen: Anna "))
    del f.vs.stufe
    f.oeffne_gruppe(("pruefen",)); root.update()
    check("… ohne sichere: grau, kein Klick", f.b_sichere.instate(["disabled"]) and f.b_sichere.cget("text") == "Sichere markieren" and f.sichere_markieren() is None and not f.markiert)
    if root.tk.call("tk", "windowingsystem") == "win32":       # Startgröße mit der echten Schrift (hier sonst nur eine Ersatzschrift)
        _b = min(gui.gui_stil.px(1380), root.winfo_screenwidth()); f.fenster.geometry(f"{_b}x{gui.gui_stil.px(700)}+0+0"); root.update()
        _eng = [w for z in f.b_sichere.master.master.winfo_children()[:3] for w in z.winfo_children() if w.winfo_ismapped()
                and w.winfo_rootx() + w.winfo_width() > z.winfo_rootx() + z.winfo_width() + 1 or w.winfo_ismapped() and w.winfo_width() < w.winfo_reqwidth()]
        check(f"… Zeilen über den Bildern passen bei {_b} px", not _eng, [w.cget("text") for w in _eng])
    f.oeffne_gruppe(("v", "Anna")); f.ansicht = f.ansicht + ([_k] if _k not in f.ansicht else []); f.zeichne_kacheln(); root.update()
    f.fenster.geometry("1400x900+0+0"); root.update()
    f.alle_markieren(); root.update(); _ok, _tip = f.knoepfe["ok"][0], f.knoepfe["ok"][3]
    check("Knopf nennt zwei Namen", "2 Namen" in _ok.cget("text"), _ok.cget("text"))
    import time as _t0
    _ok.event_generate("<Enter>"); _e = _t0.time() + 1.2
    while _t0.time() < _e: root.update(); _t0.sleep(0.02)
    _w = _tip.fenster.winfo_children()[0].cget("text") if _tip.fenster else None
    check("Hinweis auf „Bestätigen“ erscheint und nennt beide", _w and "2× Anna" in _w and "1× Bert" in _w, _w)
    _ok.event_generate("<Leave>"); root.update()
    _punkt = repr(("v", "Bert")); f.baum.selection_set(_punkt); root.update()
    check("andere Gruppe angeklickt: das Gesicht liegt jetzt dort", f.gruppe == ("v", "Bert") and _k in f.ansicht, (f.gruppe, f.ansicht))
    f.baum.selection_set(repr(("v", "Anna"))); root.update()
    check("zurück: Gruppe neu aufgebaut, ohne das andere Gesicht", f.gruppe == ("v", "Anna") and len(f.ansicht) == 2 and _k not in f.ansicht)
    f.vs.p1[_k] = _p1; f.liste_fuellen(); f.oeffne_gruppe(("v", "Anna"))
    _b = f.b_zurueck; _m = lambda b, t: gui.tkfont.Font(root=f.fenster, font=gui.ttk.Style(f.fenster).lookup(str(b.cget("style")) or "TButton", "font") or "TkDefaultFont").measure(t)
    _l = f.passender_text(_b, ["Rückgängig: 12× Maximiliane Beispielfamilie-Musterfrau bestätigt und noch viel mehr Text dazu"], "Strg+Z")
    check("langer Knopftext: gekürzt, Taste bleibt ganz", _l.endswith("…   [Strg+Z]") and _m(_b, _l) <= _b.winfo_width() - 20, _l)
    check("kurzer Knopftext unverändert", f.passender_text(_b, ["Kurz"], "O") == "Kurz   [O]")
    f.oeffne_gruppe(("v", "Anna")); f.alle_markieren()
    check("Knopf nennt den Namen", f.knoepfe["ok"][0].cget("text").startswith("Bestätigen: Anna"),
          f.knoepfe["ok"][0].cget("text"))
    f.aktion("ok")
    check("Bestätigt + Schreiben-Knopf zählt", "In Fotos schreiben (" in f.b_schreiben.cget("text")
          and len(f.vs.zu_schreiben()) >= 3, f.b_schreiben.cget("text"))
    check("Rückgängig-Knopf beschreibt die Aktion", "Anna bestätigt" in f.b_zurueck.cget("text"))
    f.rueckgaengig()
    check("Rückgängig im Fenster", "Anna bestätigt" not in f.b_zurueck.cget("text"))
    check("Schritt 119: sichtbarer Knopf „Schließen“ (mit derselben Rückfrage wie das Fensterkreuz)",
          f.b_schliessen.cget("text") == "Schließen" and f.b_schliessen.winfo_manager() == "pack")

    # Schritt 109: eigener Stopp-Knopf im Reiter „Gesichter“ (dort gibt es seit Schritt 98 keine Startleiste); Schritt 486:
    # er steht mit „⏸ Pause“ in einer eigenen Zeile - sichtbar ist die Zeile
    import time as _t
    _sk = app.gesichter_stopp_knopf
    check("Reiter „Gesichter“: Stopp-Knopf vorhanden, ohne Aufgabe gesperrt und ausgeblendet (27.11.2026)",
          str(_sk.cget("state")) == "disabled" and not _sk.master.winfo_manager())
    def _bis_gestoppt():
        while not ft.ABBRUCH_ANGEFORDERT:
            _t.sleep(0.02)
    app._gesichter_aufgabe(_bis_gestoppt, "Test-Aufgabe")
    root.update()
    check("Während Lernen/Suchen sichtbar und bedienbar", str(_sk.cget("state")) == "normal" and _sk.master.winfo_manager())
    _sk.invoke()
    for _ in range(300):
        root.update(); _t.sleep(0.02)
        if not app.lauf.laeuft() and "Fertig" in app.fortschritt_text.cget("text"):
            break
    check("Stopp-Knopf hält die Aufgabe an und ist danach wieder gesperrt",
          not app.lauf.laeuft() and str(_sk.cget("state")) == "disabled" and not _sk.master.winfo_manager(),
          app.fortschritt_text.cget("text"))
    ft.ABBRUCH_ANGEFORDERT = False

    # Schritt 547 (Nutzer 30.12.2026: „Es steht ‚Lernen/Suchen stoppen‘, obwohl nur Namen in die Fotos geschrieben werden“)
    _aus, _E = sys.modules["ft_ausgabe"], sys.modules["ft_einstellungen"]
    _nr = [0]
    def _schreibt():
        for n in range(1, 400):
            _E.pause_abwarten()
            if ft.ABBRUCH_ANGEFORDERT:
                break
            _nr[0] = n; _aus.zeile(f"[{n}/9000] x", art="bild", nr=n, gesamt=9000); _t.sleep(0.05)
    f.aufgabe(_schreibt, "Namen schreiben")
    _ende = _t.time() + 5
    while _t.time() < _ende: root.update(); _t.sleep(0.02)
    # während der Aufgabe gehört die Ausgabe dem Protokoll - geprüft wird danach
    _k, _z = (_sk.cget("text"), app.gesichter_pause_knopf.winfo_manager(), app.aufgabe_pausierbar), app.fortschritt_text.cget("text")
    app.gesichter_pause_knopf.invoke(); _t.sleep(0.4); _bei = _nr[0]; _t.sleep(0.5)
    _danach = _nr[0]
    _sk.invoke(); _ende = _t.time() + 5
    while _t.time() < _ende and app.lauf.laeuft(): root.update(); _t.sleep(0.02)
    for _ in range(20): root.update(); _t.sleep(0.02)
    check("Namen schreiben: Knopf heißt nur „Stoppen“, daneben „Pause“", _k == ("Stoppen", "pack", True), _k)
    check("… Zeile mit Restzeit", _z.startswith("Foto ") and "noch ca." in _z, _z)
    check("… Pause hält an", _danach == _bei and _bei > 10, (_bei, _danach))
    check("… Stoppen auch aus der Pause", not app.lauf.laeuft() and _nr[0] <= _bei + 1)
    ft.ABBRUCH_ANGEFORDERT = False
    import inspect as _in
    check("… beide Schreibschleifen kennen die Pause", all("E.pause_abwarten()" in _in.getsource(sys.modules[m].schreibe_namen)
          for m in ("ft_gesichter", "ft_tiere")))

    # Schritt 135: Gesichter auch im Vergleichsmodus (eigenes Häkchen, nie bei „Nur analysieren“)
    _alt135 = (ft.GESICHTER_IM_LAUF, ft.GESICHTER_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN)
    try:
        check("Standard: im Vergleichsmodus aus", _alt135[1] is False, _alt135[1])
        ft.GESICHTER_IM_LAUF, ft.NUR_ANALYSIEREN = True, False
        ft.NUR_VERGLEICHEN, ft.GESICHTER_IM_VERGLEICH = False, False
        check("Normaler Durchlauf: Gesichter werden gesucht", ft.gesichter_im_lauf_suchen())
        ft.NUR_VERGLEICHEN = True
        check("Vergleichsmodus ohne neues Häkchen: keine Suche (wie bisher)", not ft.gesichter_im_lauf_suchen())
        ft.GESICHTER_IM_VERGLEICH = True
        check("Vergleichsmodus mit „auch im Vergleichsmodus“: Suche", ft.gesichter_im_lauf_suchen())
        ft.NUR_ANALYSIEREN = True
        check("„Nur analysieren“: nie", not ft.gesichter_im_lauf_suchen())
        ft.NUR_ANALYSIEREN, ft.GESICHTER_IM_LAUF = False, False
        check("Hauptschalter aus: auch im Vergleich keine Suche", not ft.gesichter_im_lauf_suchen())
        check("Feld „auch im Vergleichsmodus“ im Reiter „Gesichter“",
              any(f[0] == "GESICHTER_IM_VERGLEICH" and f[4] == "Gesichter" for f in gui.FELDER)
              and "GESICHTER_IM_VERGLEICH" in app.vars)
    finally:
        ft.GESICHTER_IM_LAUF, ft.GESICHTER_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = _alt135

    # Schritt 110: Start-Rückfrage sagt, ob Gesichter mitgesucht werden
    _alt_gl, _alt_vf = ft.GESICHTER_IM_LAUF, G.verfuegbar
    try:
        ft.GESICHTER_IM_LAUF = False
        check("Start-Rückfrage: Gesichter aus", gui.gesichter_hinweis_start() == (False, "Gesichter mitsuchen"))
        ft.GESICHTER_IM_LAUF = True
        G.verfuegbar = lambda: (True, "")
        check("Start-Rückfrage: Gesichter werden mitgesucht (Schritt 284: Haken in der Liste)",
              gui.gesichter_hinweis_start() == (True, "Gesichter mitsuchen"))
        G.verfuegbar = lambda: (False, "Modell fehlt")
        check("Start-Rückfrage: nicht verfügbar mit Grund", "nicht verfügbar (Modell fehlt)" in gui.gesichter_hinweis_start()[1]
              and gui.gesichter_hinweis_start()[0] is False)
    finally:
        ft.GESICHTER_IM_LAUF, G.verfuegbar = _alt_gl, _alt_vf

    # Schritt 87: im Dialog „Name zuweisen“ einen NEUEN Namen eintippen und mit Enter zuweisen
    def tippe(text):
        def los():
            dlg = [w for w in f.fenster.winfo_children() if isinstance(w, tk.Toplevel)
                   and w.title() == "Name zuweisen"]
            if not dlg:
                return root.after(50, los)
            ein = [w for w in dlg[0].winfo_children()[2].winfo_children() if w.winfo_class() == "TEntry"][0]
            ein.delete(0, "end"); ein.insert(0, text); root.update()
            ein.event_generate("<Return>")
        root.after(100, los)
    _k = f.vs.ids[:1] if hasattr(f.vs, "ids") else []
    tippe("  Neue   Person ")
    check("Neuer Name per Enter (Leerzeichen bereinigt)", f.namen_waehlen(_k) == "Neue Person")
    tippe("anna")
    check("Genau so geschriebene Person wird genommen (Groß-/Kleinschreibung egal)", f.namen_waehlen(_k) == "Anna")
    # Schritt 97: Knöpfe „Neu zuweisen“/„Zuweisen“ bleiben auch bei langem Namen ganz sichtbar
    _gemessen = []
    def messe():
        dlg = [w for w in f.fenster.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == "Name zuweisen"]
        if not dlg:
            return root.after(50, messe)
        ein = [w for w in dlg[0].winfo_children()[2].winfo_children() if w.winfo_class() == "TEntry"][0]
        ein.delete(0, "end"); ein.insert(0, "alter Mann mit Anna am Ufer beim Fischen " * 2); root.update()
        def alle(w):
            for c in w.winfo_children():
                yield c
                yield from alle(c)
        for b in alle(dlg[0]):
            if b.winfo_class() == "TButton" and b.winfo_ismapped():
                z = b.master
                _gemessen.append((b.cget("text"), b.winfo_width() >= b.winfo_reqwidth()
                                  and b.winfo_x() + b.winfo_width() <= z.winfo_width()))
        dlg[0].destroy()
    root.after(100, messe)
    f.namen_waehlen(_k)
    check("Langer Name: „Neu zuweisen“ und „Zuweisen“ ganz sichtbar",
          _gemessen and all(ok for _, ok in _gemessen) and any(t.startswith("Neu zuweisen") for t, _ in _gemessen), _gemessen)

    # Schritt 88: Schließen mit bestätigten, noch nicht geschriebenen Namen - Rückfrage in beide Richtungen
    _alt_wk, _fragen, _antwort = gui.waehle_knopf, [], ["spaeter"]
    gui.waehle_knopf = lambda eltern, text, *a, **k: (_fragen.append(text), _antwort[0])[1]
    try:
        f.oeffne_gruppe(("v", "Anna")); f.alle_markieren(); f.aktion("ok")
        _offen = len(f.vs.zu_schreiben())
        _antwort[0] = None; f.schliessen()
        check("Fenster schließen + Abbrechen: Rückfrage, Fenster bleibt offen",
              _offen > 0 and len(_fragen) == 1 and "NICHT in den Fotos" in _fragen[0] and f.fenster.winfo_exists())
        _geschrieben = []
        f.schreiben = lambda bestaetigt=False, danach_schliessen=False: (_geschrieben.append(
            (bestaetigt, danach_schliessen)), True)[1]
        _antwort[0] = "schreiben"; f.schliessen()
        check("„Jetzt schreiben“: schreibt ohne zweite Rückfrage und schließt danach", _geschrieben == [(True, True)])
        _antwort[0] = "spaeter"; f.schliessen()
        check("„Später“: Fenster zu, Entscheidungen bleiben gespeichert", not f.fenster.winfo_exists()
              and len(gui.GesichterFenster(app, G.OrdnerDaten(ordner)).vs.zu_schreiben()) == _offen)
        f2 = app.gesichter_fenster = gui.GesichterFenster(app, G.OrdnerDaten(ordner)); root.update()
        _antwort[0] = None; _fragen.clear()
        app.beim_schliessen()
        check("Fotiqueta schließen + Abbrechen: Rückfrage, Programm bleibt offen",
              len(_fragen) == 1 and "Fotiqueta" in _fragen[0] and root.winfo_exists() and f2.fenster.winfo_exists())
        f2.schreiben = lambda bestaetigt=False, danach_schliessen=False: True
        _antwort[0] = "schreiben"; app.beim_schliessen()
        check("Fotiqueta schließen + „Jetzt schreiben“: schließt erst nach dem Schreiben",
              app.schliessen_nach_ende and root.winfo_exists())
        app.schliessen_nach_ende = False
        f2.vs.rueckgaengig(); f2.fenster.destroy()
    finally:
        gui.waehle_knopf = _alt_wk
    for _w in root.winfo_children():
        if isinstance(_w, tk.Toplevel):
            _w.destroy()
    root.destroy()

print("8) Schritt 72: Befunde aus vier Code-Analysen")
import dateinamen_bereinigen as db
ordner = tempfile.mkdtemp()
for n in ("a (1).jpg", "b (1).jpg"):
    Image.new("RGB", (20, 20)).save(os.path.join(ordner, n))
with open(os.path.join(ordner, "_Fotiqueta_KI_Tags.json"), "w", encoding="utf-8") as f:
    json.dump({"a (1).jpg": {"subject": ["Hund"], "tagslist": []}, "b (1).jpg": {"subject": ["Katze"], "tagslist": []}}, f)
aus = io.StringIO()
with contextlib.redirect_stdout(aus):
    db.los(ordner)                                    # noch kein Plan
check("los() ohne Plan: Meldung statt Absturz", "Kein Plan vorhanden" in aus.getvalue(), aus.getvalue())
with contextlib.redirect_stdout(io.StringIO()):
    db.erstelle_plan(ordner); db.los(ordner)
check("Umbenannt", sorted(x for x in os.listdir(ordner) if x.endswith(".jpg")) == ["a.jpg", "b.jpg"])
echt_rename = os.rename
def gesperrt(quelle, ziel):
    if os.path.basename(quelle) == "b.jpg":
        raise PermissionError("Datei gesperrt (Test)")
    return echt_rename(quelle, ziel)
os.rename = gesperrt
aus = io.StringIO()
try:
    with contextlib.redirect_stdout(aus):
        db.zurueck(ordner)
finally:
    os.rename = echt_rename
with open(os.path.join(ordner, "_Fotiqueta_KI_Tags.json"), encoding="utf-8") as f:
    prot = json.load(f)
check("zurueck(): gesperrte Datei bricht nicht alles ab", os.path.exists(os.path.join(ordner, "a (1).jpg"))
      and os.path.exists(os.path.join(ordner, "b.jpg")), os.listdir(ordner))
check("zurueck(): KI-Protokoll für die zurückbenannte Datei umgestellt, gesperrte bleibt beim neuen Namen",
      "a (1).jpg" in prot and "b.jpg" in prot, prot)
with contextlib.redirect_stdout(io.StringIO()):
    db.zurueck(ordner)                                 # zweiter Versuch, jetzt frei
check("zurueck(): zweiter Versuch holt die übersprungene Datei nach",
      os.path.exists(os.path.join(ordner, "b (1).jpg")), os.listdir(ordner))
check("Konfliktmarker nicht gierig", db.SYNC_KONFLIKT.sub("", "Foo (# a #) bar (# b #)") == "Foo bar")
check("„(1).jpg“ wird nicht zu „.jpg“", db.neuer_basisname("(1)")[0] == "(1)")
ft.PERSONEN_ELTERNTAG = "Contacts"
check("Eingestellter Personen-Zweig gilt in der Tag-Logik",
      ft.personennamen_von({"TagsList": ["Contacts/Max Muster", "Urlaub"]}) == {"max muster"})
check("… und die üblichen Zweige weiterhin", ft.ist_personen_zweig("People") and not ft.ist_personen_zweig("Urlaub"))
ft.PERSONEN_ELTERNTAG = "Personen"
import Fotiqueta as gui
kaputt = os.path.join(tempfile.mkdtemp(), "gui_einstellungen.json")
with open(kaputt, "w", encoding="utf-8") as f:
    f.write("{ kaputt")
werte = gui.lade_einstellungen(kaputt)
kopien = [d for d in os.listdir(os.path.dirname(kaputt)) if "_defekt_" in d]
check("Beschädigte Einstellungen: Standardwerte, Meldung und aufbewahrte Kopie",
      werte == gui.STANDARD and "nicht gelesen" in gui.LADE_FEHLER and len(kopien) == 1, (gui.LADE_FEHLER, kopien))
check("Fehlende Einstellungsdatei (erster Start): keine Meldung",
      gui.lade_einstellungen(kaputt + ".fehlt") == gui.STANDARD and gui.LADE_FEHLER == "")
import ft_exiftool
echt_remove = os.remove
os.remove = lambda p: (_ for _ in ()).throw(PermissionError("gesperrt (Test)"))
try:
    try:
        ft_exiftool.run_exiftool(["-ver"])
        stoert = False
    except PermissionError:
        stoert = True
    except Exception:
        stoert = False                                 # ExifTool fehlt o. ä. - darum geht es hier nicht
finally:
    os.remove = echt_remove
check("run_exiftool: Aufräumen der Hilfsdatei verdeckt nichts", not stoert)

print("9) Schritt 79: Bibliothek „Bekannte Wörter“, Rechtschreibung am Laufende")
import ft_bibliotheken, ft_rechtschreibung
bib = tempfile.mkdtemp()
_syn, _unerw, _info = ft_bibliotheken.lade_bibliotheken(bib)
bek = os.path.join(bib, "de", "Bekannte_Woerter.txt")          # Schritt 236: Ordner je Tag-Sprache
check("Bibliothek „Bekannte_Woerter.txt“ wird angelegt (anfangs leer)",
      os.path.isfile(bek) and _info["bekannt"] == 0 and ft_bibliotheken.bekannte_woerter() == set(), _info)
with open(bek, "a", encoding="utf-8") as f:
    f.write("Huracan\nXyzfantasie, Firibekleidung\n# Abgeschaltet\n")
_syn, _unerw, _info = ft_bibliotheken.lade_bibliotheken(bib)
check("Eingetragene Wörter gelten als bekannt (klein, auch mit Komma)",
      ft_bibliotheken.bekannte_woerter() == {"huracan", "xyzfantasie", "firibekleidung"} and _info["bekannt"] == 3,
      ft_bibliotheken.bekannte_woerter())
check("Bekannte Wörter sind keine Synonyme/unerwünschten Wörter", "huracan" not in _syn and "huracan" not in _unerw)
if ft.ist_richtig("Kirche") is not None:
    _t, _h = ft.pruefe_tags(["Firibekleidung", "Kirche"], "", ft_bibliotheken.bekannte_woerter())
    check("Wort aus der Bibliothek wird nicht mehr gemeldet", _t == ["Firibekleidung", "Kirche"] and not _h, (_t, _h))
ft_bibliotheken.lade_bibliotheken("")                 # zurück auf die eingebauten Listen
_z = ft_rechtschreibung.rechtschreib_zusammenfassung(["Rechtschreibung: Getränkbecher -> Getränkebecher",
                                         "Unbekanntes Wort: Firibekleidung; Rechtschreibung: Getränkbecher -> Getränkebecher",
                                         "zu dunkel", "", None, "Unbekanntes Wort: Firibekleidung, Huracan"])
check("Zusammenfassung zählt Korrekturen und unbekannte Wörter",
      _z.startswith("Rechtschreibung: 2 Tags korrigiert (Getränkbecher -> Getränkebecher (2x))")
      and "2 unbekannte Wörter: Firibekleidung (2x), Huracan" in _z
      and "Bekannte_Woerter.txt" in _z, _z)
check("Ohne Befunde keine Zeile", ft_rechtschreibung.rechtschreib_zusammenfassung(["zu dunkel", ""]) == "")
_viele = ft_rechtschreibung.rechtschreib_zusammenfassung([f"Unbekanntes Wort: Wort{i}" for i in range(15)])
check("Lange Liste wird gekürzt", "und 3 weitere" in _viele, _viele)
_text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 5", "rechtschreibung": _z}, "normal", True)
check("Zusammenfassung am Laufende zeigt die Rechtschreibung", _z in _text, _text)

print("10) Schritt 80: Eigene Synonyme in die Bibliothek übernehmen")
bib = tempfile.mkdtemp()
ft_bibliotheken.lade_bibliotheken(bib)
eig = os.path.join(bib, "de", "Eigene_Synonyme.txt")
check("Bibliothek „Eigene_Synonyme.txt“ wird angelegt (leer)", os.path.isfile(eig)
      and ft_bibliotheken.BIBLIOTHEK_EIGENE == {})
_kopf = open(eig, encoding="utf-8").read()
_kopf_syn = open(os.path.join(bib, "de", "Synonyme.txt"), encoding="utf-8").read()
check("Kopf der eigenen Bibliothek ohne Update-Sätze (Schritt 84)", "bei Updates" not in _kopf
      and "FEHLENDE" not in _kopf and "schaltet einen Eintrag ab" in _kopf and "bei Updates" in _kopf_syn)
with open(eig, "a", encoding="utf-8") as f:
    f.write("homag = Homag\nhunde = Hund\n")
_sich = os.path.join(tempfile.mkdtemp(), "Sicherung", "Eigene_Synonyme_vorher.txt")
_neu, _ers = ft_bibliotheken.uebernimm_eigene_synonyme(bib, {"homag": "HOMAG", "kfz": "Auto"}, _sich)
_inhalt = open(eig, encoding="utf-8").read()
check("Übernommen: 2 neu, 1 gleichnamiger ersetzt (mit # davor), Sicherung vorher",
      (_neu, _ers) == (2, 1) and "# homag = Homag   (ersetzt am" in _inhalt and "homag = HOMAG" in _inhalt
      and os.path.isfile(_sich) and "homag = Homag" in open(_sich, encoding="utf-8").read(), (_neu, _ers, _inhalt))
ft_bibliotheken.lade_bibliotheken(bib)
_alt_feld = dict(E.TAG_SYNONYME); E.TAG_SYNONYME = {}
check("Bibliothek wirkt wie das Feld (genau so geschrieben)",
      ft_bibliotheken.eigene_synonyme() == {"homag": "HOMAG", "hunde": "Hund", "kfz": "Auto"},
      ft_bibliotheken.eigene_synonyme())
import ft_tags
_alt_bestand = dict(ft_tags.BESTAND); ft_tags.BESTAND.clear(); ft_tags.BESTAND["homag"] = "Homag"
check("Eigenes Synonym aus der Bibliothek schlägt die Schreibweise im Bestand",
      ft_tags.wende_vokabular_an("homag", {}) == "HOMAG", ft_tags.wende_vokabular_an("homag", {}))
E.TAG_SYNONYME = {"homag": "HoMaG"}
check("Feld hat Vorrang vor der Bibliothek", ft_tags.wende_vokabular_an("homag", {}) == "HoMaG")
E.TAG_SYNONYME = _alt_feld; ft_tags.BESTAND.clear(); ft_tags.BESTAND.update(_alt_bestand)
ft_bibliotheken.lade_bibliotheken("")

print("11) Schritt 82: Fenster startet ganz sichtbar, letzte Ansicht gemerkt")
_ber, _rah = (0, 0, 1920, 1040), (16, 40)
check("Geometrie lesen (auch negative Lage)", gui.lies_geometrie("1324x900+10+20") == (1324, 900, 10, 20)
      and gui.lies_geometrie("800x600+-8+0") == (800, 600, -8, 0) and gui.lies_geometrie("unsinn") is None)
check("Zu hoch/zu tief: Fenster endet über der Taskleiste",
      gui.passende_geometrie(1324, 1400, 100, 300, _ber, _rah) == (1324, 1000, 100, 0))
check("Rechts hinaus: nach links geschoben", gui.passende_geometrie(1324, 800, 1500, 0, _ber, _rah)[2] == 1920 - 16 - 1324)
check("Passt: unverändert", gui.passende_geometrie(1000, 700, 300, 200, _ber, _rah) == (1000, 700, 300, 200))
_a = gui.arbeitsbereich()
check("Arbeitsbereich ermittelt", len(_a) == 4 and _a[2] > _a[0] and _a[3] > _a[1], _a)

print("12) Schritt 83: Ortsdaten-Zeile am Laufende")
import ft_ort
_alt = (E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN, ft_ort.geo_abgeschaltet)
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN, ft_ort.geo_abgeschaltet = True, False, False
_z = [{"Status": "Aktualisiert", "GPS_Koordinaten": "48.3, 13.4", "Ermittelter_Ort": "Grünau"},
      {"Status": "Aktualisiert", "GPS_Koordinaten": "48.3, 13.4", "Ermittelter_Ort": "", "Ermitteltes_Land": ""},
      {"Status": "Unverändert", "GPS_Koordinaten": ""},
      {"Status": "Übersprungen (völlig unscharf)", "GPS_Koordinaten": "48.3, 13.4"}]
check("Zählt nur bearbeitete Fotos", ft_ort.ort_zusammenfassung(_z) ==
      "Ortsdaten: 2 von 3 bearbeiteten Fotos mit GPS-Koordinaten, davon 1 mit ermitteltem Ort.", ft_ort.ort_zusammenfassung(_z))
_ohne = [{"Status": "Aktualisiert", "GPS_Koordinaten": ""}] * 51
check("Ohne GPS: erklärt, warum kein Ort kommt", "0 von 51" in ft_ort.ort_zusammenfassung(_ohne)
      and "ohne GPS in den Fotos" in ft_ort.ort_zusammenfassung(_ohne))
ft_ort.geo_abgeschaltet = True
check("Nach Fehlern abgeschaltet: wird gesagt", "nach Fehlern" in ft_ort.ort_zusammenfassung(_z))
ft_ort.geo_abgeschaltet = False; E.GPS_ZU_ORT_AUFLOESEN = False
check("Ortsauflösung aus: wird gesagt", "abgeschaltet (Fotos taggen" in ft_ort.ort_zusammenfassung(_z))
check("Nichts bearbeitet: keine Zeile", ft_ort.ort_zusammenfassung(_z[3:]) == "")
E.GPS_ZU_ORT_AUFLOESEN, E.NUR_ANALYSIEREN, ft_ort.geo_abgeschaltet = _alt
_text, _ = gui.zusammenfassung_lauf({"ergebnis": "Ergebnis: Aktualisiert: 2", "ortsdaten": "Ortsdaten: 2 von 3 …"}, "normal", True)
check("Zusammenfassung am Laufende zeigt die Ortsdaten", "Ortsdaten: 2 von 3" in _text)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
