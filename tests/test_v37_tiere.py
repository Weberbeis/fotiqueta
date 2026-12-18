# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 186: Haustiere wiedererkennen (ft_tiere) - Tiernamen aus Tags, Sichtbarkeit, Vorschläge/Gruppen/
# Entscheidungen mit künstlichen Fingerabdrücken, Lernsammlung, Suche über die Gesichter-Schnittstelle, echte Modelle
# (nur wenn im Ordner „modelle“ vorhanden) und Tiernamen per echtem ExifTool.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, shutil, tempfile, subprocess, importlib.util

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
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_tiere as T
import ft_gesichter as G
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


print("1) Einbindung und Tiernamen aus Tags")
check("Kern lädt ft_tiere mit (neu laden zusammen mit ft_gesichter)", "ft_tiere" in ft._MODULNAMEN and ft.ft_tiere is T)
check("ft_tiere bewusst nicht in der Fassade (Namen spiegeln ft_gesichter)", T not in ft._MODULE)
check("Fassade liefert weiter die Gesichter-Funktion", ft.verfuegbar is G.verfuegbar)
check("TierDaten erbt von OrdnerDaten, TierVorschlaege von Vorschlaege",
      issubclass(T.TierDaten, G.OrdnerDaten) and issubclass(T.TierVorschlaege, G.Vorschlaege))
check("Gesichter melden sich weiter als „Gesichter“", G.OrdnerDaten.WAS == "Gesichter" and T.TierDaten.WAS == "Tiere")
check("Elterntag „Haustiere“ (nicht „Tiere“ – dort stehen oft Tierarten)", E.TIERE_ELTERNTAG == "Haustiere")
check("Tierarten unter „Tiere“ sind keine Namen", T.namen_aus_tags(["Tiere/Hund", "Tiere/Karpfen"], ["Tiere|Hund"]) == [])
check("Name aus TagsList und HierarchicalSubject nur einmal",
      T.namen_aus_tags(["Urlaub", "Haustiere/Luna"], ["Haustiere|Luna", "Orte|Wien"]) == ["Luna"])
check("Mehrere Tiere, Reihenfolge wie gefunden",
      T.namen_aus_tags(["Haustiere/Luna", "Haustiere/Hunde/Rex"], None) == ["Luna", "Rex"])
check("Einzelwert statt Liste, fremde Zweige zählen nicht",
      T.namen_aus_tags("Haustiere/Luna", "Personen|Anna") == ["Luna"] and T.namen_aus_tags(["Tiere"], []) == [])
check("Leer bleibt leer", T.namen_aus_tags(None, "") == [])
E.TIERE_ELTERNTAG = "Lieblinge"
check("Elterntag einstellbar", T.namen_aus_tags(["Lieblinge/Luna", "Haustiere/X"], []) == ["Luna"])
E.TIERE_ELTERNTAG = "Haustiere"

print("2) Sichtbarkeit (Mindestgröße bezogen auf 1.600 px)")
check("100 px Tier im 1.600-px-Foto sichtbar", T.sichtbar(100, 1600))
check("100 px Tier im 4.000-px-Foto zu klein (entspricht 40 px)", not T.sichtbar(100, 4000))
check("Kleines Bild: anteilig", T.sichtbar(40, 800) and not T.sichtbar(30, 800))
check("Eigene Grenze", T.sichtbar(50, 1600, min_px=50) and not T.sichtbar(49, 1600, min_px=50))
check("Unbekannte Länge -> nicht sichtbar", not T.sichtbar(100, 0))

print("3) Vorschläge, Gruppen und Entscheidungen (künstliche Fingerabdrücke)")
rng = np.random.default_rng(11)
def einheit(v):
    return (v / np.linalg.norm(v)).astype(np.float32)
basis_vek = {n: einheit(rng.normal(size=T.DIM)) for n in ("Luna", "Rex", "Fremd", "Fremd2")}
def tier(n, rausch=0.6):
    return einheit(basis_vek[n] + rausch * rng.normal(size=T.DIM) / np.sqrt(T.DIM))
samml = {"v": [], "name": [], "pfad": [], "stand": {}}
for n in ("Luna", "Rex"):
    for i in range(5):
        samml["v"].append(tier(n)); samml["name"].append(n); samml["pfad"].append(f"X:\\alt\\{n}{i}.jpg")
T.speichere_sammlung(samml)
s = T.lade_sammlung()
check("Lernsammlung speichern/laden (384 Zahlen je Tier)", s["v"].shape == (10, 384) and list(s["name"][:1]) == ["Luna"])
check("Gesichter-Sammlung bleibt unberührt", len(G.lade_sammlung()["v"]) == 0)
ordner = tempfile.mkdtemp()
od = T.TierDaten(ordner)
check("Eigener Datenordner unter Fotiqueta\\Tiere", od.pfad.startswith(T.daten_ordner()) and
      os.path.basename(os.path.dirname(od.pfad)) == "Tiere")
def neu(rel, n, seite=400, vorh=""):
    i = od.naechste_id; od.naechste_id += 1
    od.g[i] = {"rel": rel, "v": tier(n), "box": np.array([10 + 60 * len(od.g), 10, 50, 50], np.float32),
               "seite": seite, "sicherheit": 0.6, "lang": 1600.0, "name": vorh, "groesse": (800, 600)}
    od.fotos.setdefault(rel, {"mtime": 0, "ids": []})["ids"].append(i)
    Image.new("RGB", (60, 60), (120, 90, 60)).save(od.ausschnitt_pfad(i))
    return i
c1, m1 = neu("f1.jpg", "Luna"), neu("f1.jpg", "Rex")
c2a, c2b = neu("f2.jpg", "Luna"), neu("f2.jpg", "Luna")            # zweimal „Luna“ auf einem Foto
x3, x4 = neu("f3.jpg", "Fremd"), neu("f4.jpg", "Fremd")
klein = neu("f5.jpg", "Luna", seite=20)
od.speichere()
vs = T.TierVorschlaege(od)
k = vs.pos
check("Vorschlag Luna sicher, Rex erkannt", (vs.p1[k[c1]], vs.stufe(k[c1]), vs.p1[k[m1]]) == ("Luna", "hoch", "Rex"),
      (vs.p1[k[c1]], vs.stufe(k[c1]), vs.s1[k[c1]], vs.s2[k[c1]]))
check("Regel „ein Name je Foto“ auch bei Tieren", [vs.p1[k[c2a]], vs.p1[k[c2b]]].count("Luna") == 1)
check("Zu kleines Tier ausgeblendet", vs.status(k[klein]) == "ausgeblendet")
check("Fremdes Tier bekommt keinen Vorschlag", vs.stufe(k[x3]) == "keine" and vs.stufe(k[x4]) == "keine",
      (vs.s1[k[x3]], vs.s1[k[x4]]))
gr = {sl[0]: (t, ks) for sl, t, ks in vs.gruppen()}
check("Fremde gleiche Tiere in „Unbekannt 1“", sorted(gr["u"][1]) == sorted([k[x3], k[x4]]), gr.get("u"))
check("Gruppe heißt „Kein Tier“ statt „Kein Gesicht“", gr["kein"][0] == "Kein Tier")
# Grenzen aus dem Blindtest: sicher 0,45 mit Abstand 0,15, prüfen ab 0,35
vs.s1[k[c1]], vs.s2[k[c1]] = 0.50, 0.40
check("Abstand unter 0,15 -> nur „bitte prüfen“", vs.stufe(k[c1]) == "mittel")
vs.s1[k[c1]], vs.s2[k[c1]] = 0.46, 0.30
check("0,46 mit Abstand 0,16 -> sicher", vs.stufe(k[c1]) == "hoch")
vs.s1[k[c1]] = 0.34
check("Unter 0,35 -> kein Vorschlag", vs.stufe(k[c1]) == "keine")
E.TIER_VORSCHLAEGE = 2; vs.einstellen()
check("Regler „großzügig“ senkt die Grenzen", (vs.sicher, vs.unsicher) == (0.40, 0.30))
E.TIER_VORSCHLAEGE = 0; vs.einstellen()
# Schritt 186 (Fehler in ft_gesichter.berechne): nur EIN bekannter Name -> vorher s2 = s1, nie „sicher“
od1 = T.TierDaten(tempfile.mkdtemp())
for rel in ("e1.jpg", "e2.jpg"):
    i = od1.naechste_id; od1.naechste_id += 1
    od1.g[i] = {"rel": rel, "v": tier("Luna"), "box": np.array([5, 5, 50, 50], np.float32), "seite": 400,
                "sicherheit": 0.6, "lang": 1600.0, "name": "", "groesse": (800, 600)}
    od1.fotos[rel] = {"mtime": 0, "ids": [i]}
nur_luna = {"v": [tier("Luna") for _ in range(3)], "name": ["Luna"] * 3, "pfad": ["X:\\c1.jpg", "X:\\c2.jpg", "X:\\c3.jpg"],
            "stand": {}}
vs1 = T.TierVorschlaege(od1, nur_luna)
# Schritt 199 (Nutzerentscheid 29.11.2026 nach der Code-Prüfung): mit nur EINEM gelernten Namen höchstens „bitte prüfen“
check("Schritt 199: nur ein bekanntes Tier – Vorschlag „bitte prüfen“, nie „sicher“",
      [vs1.stufe(x) for x in range(2)] == ["mittel", "mittel"] and list(vs1.p1) == ["Luna", "Luna"],
      (list(vs1.s1), list(vs1.s2)))
check("… zweiter Vorschlag leer", list(vs1.p2) == ["", ""])
vs.setze([k[x3], k[x4]], "name", "Bello")
check("Neuer Tiername gilt sofort", "Bello" in vs.tiere())
vs.setze([k[m1]], "kein")
check("Rückgängig nimmt die letzte Entscheidung zurück", vs.rueckgaengig() and vs.status(k[m1]) is None)
check("Zu schreiben: die beiden „Bello“", sorted(vs.zu_schreiben()) == sorted([x3, x4]))
n_offen, n_fotos = vs.offen_zahl()
check("Offen-Zahl ohne ausgeblendete/benannte", (n_offen, n_fotos) == (4, 2), (n_offen, n_fotos))
od2 = T.TierDaten(ordner)
check("Tiere und Entscheidungen überstehen Neustart",
      len(od2.g) == len(od.g) and od2.entsch == od.entsch and od2.g[c1]["seite"] == 400.0
      and abs(od2.g[c1]["sicherheit"] - 0.6) < 1e-6)
check("hat_daten für den durchsuchten Ordner", T.hat_daten(ordner) and not T.hat_daten(tempfile.mkdtemp())
      and not T.hat_daten(""))
check("Gesichter-Daten wissen nichts vom Tier-Ordner", not G.hat_daten(ordner))

print("4) Suche über die Gesichter-Schnittstelle (Erkennung ersetzt)")
such = tempfile.mkdtemp()
for n in ("a.jpg", "b.jpg", "_c.jpg"):
    Image.new("RGB", (80, 60), (50, 60, 70)).save(os.path.join(such, n))
_alt_t, _alt_n = T.tiere_eines_fotos, T.lies_tiernamen
aufrufe = []
def falsche_tiere(pfad, namen=None):
    aufrufe.append((os.path.basename(pfad), namen))
    name = namen[0] if namen and len(namen) == 1 else ""
    return [{"v": tier("Luna"), "box": np.array([1, 1, 30, 30], np.float32), "seite": 30.0, "sicherheit": 0.7,
             "lang": 80.0, "name": name, "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (80, 60)}]
T.tiere_eines_fotos = falsche_tiere
T.lies_tiernamen = lambda dateien, abbruch=None, fortschritt=None, wofuer="", was="": {
    os.path.normcase(os.path.normpath(p)): {"pfad": p, "namen": ["Luna"] if p.endswith("a.jpg") else []}
    for p in dateien}
meldungen = []
try:
    ods = T.TierDaten(such)
    n = ods.suche(fortschritt=meldungen.append)
finally:
    T.tiere_eines_fotos, T.lies_tiernamen = _alt_t, _alt_n
check("Zwei Fotos untersucht („_“-Dateien nicht)", n == 2 and sorted(a[0] for a in aufrufe) == ["a.jpg", "b.jpg"], aufrufe)
check("Tiername aus den Tags kommt an", sorted(g["name"] for g in ods.g.values()) == ["", "Luna"])
check("Fortschritt sagt „Tiere suchen“", any(m.startswith("Tiere suchen: 2/2") for m in meldungen), meldungen)
check("Ausschnitte gespeichert", all(os.path.isfile(ods.ausschnitt_pfad(i)) for i in ods.g))
check("Unverändertes Foto wird nicht erneut untersucht", ods.suche(fortschritt=meldungen.append) == 0)
# Schritt 413 (externe Prüfung): Datendatei beim Zwischenspeichern gesperrt - die Suche läuft weiter
viele = tempfile.mkdtemp()
for i in range(60):
    open(os.path.join(viele, f"f{i:03}.jpg"), "wb").close()
T.tiere_eines_fotos = falsche_tiere
T.lies_tiernamen = lambda dateien, **k: {os.path.normcase(os.path.normpath(p)): {"pfad": p, "namen": ["Luna"]} for p in dateien}
try:
    odz, versuche_z = T.TierDaten(viele), []
    _speichern = odz.speichere
    def _gesperrt():
        versuche_z.append(1)
        if len(versuche_z) == 1:
            raise PermissionError(13, "gesperrt")
        _speichern()
    odz.speichere = _gesperrt
    n = odz.suche(fortschritt=lambda t: None)
    check("Zwischenspeichern gesperrt: alle 60 Fotos untersucht und am Ende gespeichert",
          n == 60 and len(versuche_z) == 3 and len(T.TierDaten(viele).g) == 60, (n, len(versuche_z)))
    odz.fotos.clear(); odz.g.clear()
    odz.speichere = lambda: (_ for _ in ()).throw(PermissionError(13, "gesperrt"))
    try:
        odz.suche(fortschritt=lambda t: None); gemeldet = False
    except PermissionError:
        gemeldet = True
    check("… am Ende immer noch gesperrt: wird weiter gemeldet", gemeldet)
    # Lernen: alle 500 Fotos zwischenspeichern wie bei den Gesichtern
    for i in range(60, 510):
        open(os.path.join(viele, f"f{i:03}.jpg"), "wb").close()
    _sp, staende = T.speichere_sammlung, []
    T.speichere_sammlung = lambda s: staende.append(len(s["stand"]))
    try:
        T.lerne_bibliothek(viele, fortschritt=lambda t: None)
    finally:
        T.speichere_sammlung = _sp
    check("Tiere lernen: nach 500 Fotos zwischengespeichert, am Ende alles", staende == [500, 510], staende)
finally:
    T.tiere_eines_fotos, T.lies_tiernamen = _alt_t, _alt_n

print("5) Lernsammlung ergänzen und löschen")
f = os.path.join(such, "a.jpg")
T.sammlung_ergaenzen([(f, "Luna", tier("Luna"))])
s = T.lade_sammlung()
check("Ergänzt um ein Tier samt Stand", len(s["v"]) == 11 and os.path.normcase(os.path.normpath(f)) in s["stand"])
geloescht, uebrig = T.loesche_lernsammlung()
check("Löschen entfernt alle Tier-Daten", geloescht > 0 and not uebrig and not os.path.exists(T.daten_ordner()),
      (geloescht, uebrig))
check("Danach leere Sammlung", len(T.lade_sammlung()["v"]) == 0)

print("6) Echte Modelle (Ordner „modelle“)")
bereit, grund = T.verfuegbar()
if not bereit:
    print(f"  (Modelle nicht verfügbar - Teil übersprungen: {grund})")
else:
    check("verfuegbar() mit Modellen", bereit and grund == "")
    leer = Image.new("RGB", (640, 480), (128, 128, 128))
    check("Graue Fläche: kein Tier", T.finde_tiere(leer) == [])
    bunt = Image.fromarray(rng.integers(0, 255, (300, 400, 3), dtype=np.uint8))
    v = T.fingerabdruck(bunt, np.array([20, 30, 200, 150], np.float32))
    check("Fingerabdruck: 384 Zahlen, Länge 1", v.shape == (384,) and abs(float(np.linalg.norm(v)) - 1) < 1e-4)
    gesp = bunt.transpose(Image.FLIP_LEFT_RIGHT)
    v2 = T.fingerabdruck(gesp, np.array([400 - 220, 30, 200, 150], np.float32))
    check("Gespiegeltes Tier hat (fast) denselben Fingerabdruck", float(v @ v2) > 0.98, float(v @ v2))
    p = os.path.join(tempfile.mkdtemp(), "leer.jpg")
    leer.save(p)
    check("tiere_eines_fotos auf leerem Foto", T.tiere_eines_fotos(p, ["Luna"]) == [])

print("7) Tiernamen per echtem ExifTool")
et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
if not os.path.isfile(et) and not shutil.which(et):
    print("  (ExifTool nicht gefunden - Teil übersprungen)")
else:
    ft.EXIFTOOL = et
    bilder = tempfile.mkdtemp()
    for n in ("a1.jpg", "b2.jpg"):
        Image.new("RGB", (120, 90), (90, 120, 160)).save(os.path.join(bilder, n))
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Haustiere/Luna", "-XMP:TagsList=Urlaub",
                    "-XMP-lr:HierarchicalSubject=Haustiere|Luna", os.path.join(bilder, "a1.jpg")], check=True)
    os.rename(os.path.join(bilder, "a1.jpg"), os.path.join(bilder, "ä1.jpg"))   # Umlaut erst danach (Lesen prüfen)
    erg = T.lies_tiernamen([os.path.join(bilder, n) for n in ("ä1.jpg", "b2.jpg")])
    werte = {os.path.basename(r["pfad"]): r["namen"] for r in erg.values()}
    check("Name aus dem Foto gelesen (auch mit Umlaut im Dateinamen)", werte.get("ä1.jpg") == ["Luna"], werte)
    check("Foto ohne Tiernamen: leere Liste", werte.get("b2.jpg") == [], werte)

    print("8) Schritt 187: Tiernamen schreiben (echtes ExifTool, Lauf-Sicherung)")
    import io, contextlib
    import foto_backups as fb
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Urlaub", "-XMP:Subject=Urlaub", "-IPTC:Keywords=Urlaub",
                    "-XMP:TagsList=Personen/Anna", os.path.join(bilder, "b2.jpg")], check=True)
    ft.SICHERUNG_ERSTELLEN = True; ft.SICHERUNG_ORDNER = tempfile.mkdtemp(); ft.BILD_ORDNER = bilder
    odw = T.TierDaten(bilder)
    for rel, n, vorh in (("b2.jpg", "Luna", ""), ("ä1.jpg", "Bello", "Luna")):    # ä1: Korrektur Luna -> Bello
        i = odw.naechste_id; odw.naechste_id += 1
        odw.g[i] = {"rel": rel, "v": tier("Luna"), "box": np.array([5, 5, 50, 50], np.float32), "seite": 300,
                    "sicherheit": 0.7, "lang": 1600.0, "name": vorh, "groesse": (120, 90)}
        odw.fotos[rel] = {"mtime": 0, "ids": [i]}
        odw.entsch[i] = {"a": "name", "n": n}
    meld = []
    ok_, fehler_ = T.schreibe_namen(odw, T.TierVorschlaege(odw), fortschritt=meld.append)
    check("Zwei Fotos geschrieben, keine Fehler", (ok_, fehler_) == (2, 0), (ok_, fehler_, meld))
    check("Meldung „[Tiernamen geschrieben]“", any("[Tiernamen geschrieben] b2.jpg: Luna" in m for m in meld), meld)

    def lies(n):
        return json.loads(subprocess.run([et, "-j", "-RegionInfo", "-TagsList", "-HierarchicalSubject",
                                          "-LastKeywordXMP", "-CatalogSets", "-Subject", "-Keywords",
                                          os.path.join(bilder, n)], capture_output=True, cwd=bilder).stdout)[0]
    m2 = lies("b2.jpg")
    def als(w):
        return w if isinstance(w, list) else ([w] if w else [])
    check("Tags „Haustiere/Luna“ wie digiKam, eigene Tags und Person bleiben",
          "Haustiere/Luna" in als(m2.get("TagsList")) and "Urlaub" in als(m2.get("TagsList"))
          and "Personen/Anna" in als(m2.get("TagsList")) and "Haustiere|Luna" in als(m2.get("HierarchicalSubject"))
          and "Luna" in als(m2.get("Subject")) and "Luna" in als(m2.get("Keywords"))
          and "Haustiere/Luna" in als(m2.get("LastKeywordXMP")) and "Haustiere|Luna" in als(m2.get("CatalogSets")), m2)
    check("Kein Rahmen geschrieben", "RegionInfo" not in m2, m2.get("RegionInfo"))
    os.rename(os.path.join(bilder, "ä1.jpg"), os.path.join(bilder, "a1.jpg"))
    m1 = lies("a1.jpg")
    os.rename(os.path.join(bilder, "a1.jpg"), os.path.join(bilder, "ä1.jpg"))
    check("Korrektur: „Haustiere/Luna“ und „Luna“ weg, „Haustiere/Bello“ da, „Urlaub“ bleibt",
          "Haustiere/Luna" not in als(m1.get("TagsList")) and "Haustiere|Luna" not in als(m1.get("HierarchicalSubject"))
          and "Haustiere/Bello" in als(m1.get("TagsList")) and "Urlaub" in als(m1.get("TagsList")), m1)
    check("Geschriebene Namen gelten danach als vorhanden, Entscheidungen leer",
          not odw.entsch and sorted(g["name"] for g in odw.g.values()) == ["Bello", "Luna"])
    check("Lernsammlung um die geschriebenen Tiere ergänzt", {"Bello", "Luna"} <= set(T.lade_sammlung()["name"]))
    laeufe = os.path.join(ft.SICHERUNG_ORDNER, "Laeufe")
    lauf = os.path.join(laeufe, sorted(os.listdir(laeufe))[-1]) if os.path.isdir(laeufe) and os.listdir(laeufe) else ""
    kopf = json.load(open(os.path.join(lauf, "lauf.json"), encoding="utf-8")) if lauf else {}
    check("Lauf-Sicherung mit Herkunft „Tiere zuordnen“", kopf.get("art") == ft.ART_TIERE and kopf.get("anzahl") == 2,
          kopf)
    check("Ältere Läufe ohne „art“: aus dem Modell abgeleitet", fb.lauf_art({"modell": "Tiere"}) == ft.ART_TIERE)
    with contextlib.redirect_stdout(io.StringIO()):
        check("Nichts bestätigt: nichts geschrieben", T.schreibe_namen(odw, T.TierVorschlaege(odw)) == (0, 0))

print("9) Schritt 187: Tiernamen sind geschützt wie Personen")
import ft_tags
meta = {"Subject": ["Luna", "Wiese", "Anna"], "Keywords": ["Luna", "Wiese"],
        "TagsList": ["Haustiere/Luna", "Wiese", "Personen/Anna"], "HierarchicalSubject": ["Haustiere|Luna", "Natur|Wiese"]}
check("Tiernamen zählen zu den geschützten Namen", {"luna", "anna"} <= ft_tags.personennamen_von(meta))
check("Zweig „Haustiere“ erkannt, „Tiere“ (Tierarten) nicht",
      ft_tags.ist_tiere_zweig("haustiere") and not ft_tags.ist_tiere_zweig("Tiere") and not ft_tags.ist_tiere_zweig("Natur"))
check("Tierart „Tiere/Hund“ bleibt NICHT bei „Alle Tags ersetzen“",
      not ft_tags.bleibt_beim_ersetzen("Tiere/Hund", "/", set(), set())
      and "hund" not in ft_tags.personennamen_von({"TagsList": ["Tiere/Hund"]}))
check("Bleibt bei „Alle Tags ersetzen“", ft_tags.bleibt_beim_ersetzen("Haustiere/Luna", "/", set(), set())
      and not ft_tags.bleibt_beim_ersetzen("Natur/Wiese", "/", set(), set()))
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
_alt_ers = ft.ALLE_TAGS_ERSETZEN
ft.ALLE_TAGS_ERSETZEN = True
try:
    plan = ft.plane_tags(meta, ["Hund", "Gras"], kontext, "x.jpg")
finally:
    ft.ALLE_TAGS_ERSETZEN = _alt_ers
check("„ALLE vorhandenen Tags ersetzen“: Luna bleibt, Wiese fällt weg",
      "Luna" in plan["subject"] and "Wiese" not in plan["subject"] and "Hund" in plan["subject"], plan["subject"])
check("… auch in der digiKam-Hierarchie", "Haustiere/Luna" in plan.get("tagslist", []) and
      "Haustiere|Luna" in plan.get("hierarchicalsubject", []), (plan.get("tagslist"), plan.get("hierarchicalsubject")))
check("Fotos nur mit Tiername gelten nicht als getaggt",
      not ft_tags.hat_sach_tags_oder_beschreibung({"Subject": ["Luna"], "TagsList": ["Haustiere/Luna"]}))

print("10) Schritt 187: Mitsuchen beim Taggen und Meldungen")
_alt = (ft.TIERE_IM_LAUF, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN)
try:
    ft.TIERE_IM_LAUF, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = True, False, False
    check("Normaler Durchlauf: Tiere werden mitgesucht", ft.tiere_im_lauf_suchen())
    ft.NUR_VERGLEICHEN = True
    check("Vergleichsmodus: nicht", not ft.tiere_im_lauf_suchen())
    ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = False, True
    check("Nur analysieren: nicht", not ft.tiere_im_lauf_suchen())
    ft.NUR_ANALYSIEREN, ft.TIERE_IM_LAUF = False, False
    check("Häkchen aus: nicht", not ft.tiere_im_lauf_suchen())
finally:
    ft.TIERE_IM_LAUF, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = _alt
check("Standard: Tiere gleich mitsuchen = an", E.TIERE_IM_LAUF is True)
# tiere_nach_lauf mit ersetzter Erkennung
ft.BILD_ORDNER = such
_alt_t, _alt_v = T.tiere_eines_fotos, T.verfuegbar
T.tiere_eines_fotos, T.verfuegbar = falsche_tiere, lambda: (True, "")
try:
    import io as _io, contextlib as _cl
    puffer = _io.StringIO()
    with _cl.redirect_stdout(puffer):
        ft.tiere_nach_lauf([{"Vollstaendiger_Pfad": os.path.join(such, "b.jpg"), "Status": "Fertig"},
                            {"Vollstaendiger_Pfad": os.path.join(such, "a.jpg"), "Status": "Fehler KI"}])
        T.verfuegbar = lambda: (False, "Modell fehlt: modelle\\x.onnx")
        ft.tiere_nach_lauf([{"Vollstaendiger_Pfad": os.path.join(such, "b.jpg"), "Status": "Fertig"}])
finally:
    T.tiere_eines_fotos, T.verfuegbar = _alt_t, _alt_v
aus = puffer.getvalue()
check("Nach dem Lauf: nur fehlerfreie Fotos durchsucht, Hinweis auf „Haustiere“",
      "Tiere suchen in 1 bearbeiteten Foto " in aus and "Tiere:" in aus, aus)
check("Ohne Modelle: Hinweis, kein Abbruch", "Tiersuche übersprungen: Modell fehlt" in aus, aus)
import gui_texte
check("Fortschrittszeilen der Tiere ersetzen sich im Protokoll",
      gui_texte.fortschritt_art({"art": "aufgabe", "was": "tiere_suchen", "teil": None}) == ("tiere_suchen", None)
      and gui_texte.fortschritt_art({"art": "aufgabe", "was": "tiere_lernen", "teil": "namen_einlesen"})
      == ("tiere_lernen", "namen_einlesen")
      and gui_texte.fortschritt_art({"art": "aufgabe", "was": "gesichter_suchen", "teil": None})
      != gui_texte.fortschritt_art({"art": "aufgabe", "was": "tiere_suchen", "teil": None}))
_alt_v = T.verfuegbar
try:
    T.verfuegbar = lambda: (True, "")
    ft.TIERE_IM_LAUF = True
    check("Start-Rückfrage nennt die Tiersuche", gui_texte.tiere_hinweis_start() == (True, "Tiere mitsuchen"))
    ft.TIERE_IM_LAUF = False
    check("… und wenn sie aus ist", gui_texte.tiere_hinweis_start() == (False, "Tiere mitsuchen"))
finally:
    T.verfuegbar = _alt_v
    ft.TIERE_IM_LAUF = True

print("11) Schritt 188: Seite „Haustiere“ und Fenster „Tiere zuordnen“")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)                    # Testfenster unsichtbar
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
    import gui_einstellungen as GE
    epfad = os.path.join(tempfile.mkdtemp(), "e.json")
    app = gui.App(root, epfad)
    check("Seitenleiste: „Haustiere“ direkt nach „Gesichter“",
          list(app.nav)[list(app.nav).index("gesichter") + 1] == "haustiere", list(app.nav))    # Schritt 318
    check("Einstellungen der Tiere haben Eingabeelemente",
          all(k in app.vars for k in ("TIERE_IM_LAUF", "TIER_MIN_PX", "TIER_VORSCHLAEGE", "TIER_GRUPPIERUNG",
                                      "TIERE_ELTERNTAG")))
    check("Standardwerte: mitsuchen an, Zweig „Haustiere“, Mindestgröße 64",
          app.vars["TIERE_IM_LAUF"].get() is True and app.vars["TIERE_ELTERNTAG"].get() == "Haustiere"
          and str(app.vars["TIER_MIN_PX"].get()) == "64")
    check("Hilfe-Link der Seite zeigt auf ein vorhandenes Kapitel", gui.gui_system.HILFE_TEILE[("haustiere", None)]
          == "05_Gesichter" and os.path.isfile(os.path.join(paket, "Anleitung", "de", "05_Gesichter.pdf")))
    # Speichern und Laden
    app.vars["TIERE_IM_LAUF"].set(False); app.vars["TIER_VORSCHLAEGE"].set(1); app.vars["TIER_MIN_PX"].set("80")
    GE.speichere_einstellungen(app.werte(), epfad)
    w = GE.lade_einstellungen(epfad)
    check("Einstellungen der Tiere werden gespeichert und geladen",
          w["TIERE_IM_LAUF"] is False and int(w["TIER_VORSCHLAEGE"]) == 1 and int(w["TIER_MIN_PX"]) == 80,
          {k: w.get(k) for k in ("TIERE_IM_LAUF", "TIER_VORSCHLAEGE", "TIER_MIN_PX")})
    check("Regler hat Grenzen -2 … 2", GE.MINIMUM["TIER_VORSCHLAEGE"] == -2 and GE.MAXIMUM["TIER_VORSCHLAEGE"] == 2)
    app.vars["TIERE_IM_LAUF"].set(True); app.vars["TIER_VORSCHLAEGE"].set(0); app.vars["TIER_MIN_PX"].set("64")
    # Stand der Schritte
    app.zeige_seite("haustiere"); root.update()
    app.tiere_schritte_zeigen({"verfuegbar": True, "ordner": True, "dateien": 10, "nicht_durchsucht": 4,
                               "offen": (0, 0), "gefunden": 0, "gelernt": 0, "namen": 0})
    check("Noch nicht durchsucht: Schritt 1 rot offen, Weiter mit Schritt 1",
          "offen · 4 von 10" in app.ts_karten["suchen"][3].cget("text") and "Schritt 1" in app.ts_weiter.cget("text"))
    app.tiere_schritte_zeigen({"verfuegbar": True, "ordner": True, "dateien": 10, "nicht_durchsucht": 0,
                               "offen": (7, 5), "gefunden": 9, "gelernt": 3, "namen": 1})
    check("Durchsucht, 7 offen: Schritt 2 „7 offen“, „Jetzt zuordnen“, Zahl-Schild 7",
          app.ts_karten["zuordnen"][3].cget("text") == "7 offen" and "zuordnen" in app.ts_weiter.cget("text")
          and app.nav_zahl["haustiere"].cget("text") == "7" and app.nav_zahl["haustiere"].winfo_manager())
    app.tiere_schritte_zeigen({"verfuegbar": False, "grund": "Modell fehlt"})
    check("Ohne Modelle: Hinweis statt Schritte", "nicht verfügbar: Modell fehlt" in app.tiere_status.cget("text")
          and not app.nav_zahl["haustiere"].winfo_manager())
    st = app.tiere_stand(ordner)
    check("Stand aus echten Daten (Ordner aus Teil 3)", st is not None and st["ordner"] and st["gefunden"] >= 0, st)
    # Fenster mit den künstlichen Tieren aus Teil 3
    T.speichere_sammlung(samml)
    os.makedirs(od.bilder, exist_ok=True)                # Teil 5 hat alle Tier-Daten gelöscht - wieder anlegen
    od.speichere()
    for i in od.g:
        Image.new("RGB", (60, 60), (120, 90, 60)).save(od.ausschnitt_pfad(i))
    for d in ("f1.jpg", "f2.jpg", "f3.jpg", "f4.jpg", "f5.jpg"):
        Image.new("RGB", (800, 600), (120, 110, 100)).save(os.path.join(ordner, d))
    ft.BILD_ORDNER = ordner
    f = gui.TiereFenster(app, T.TierDaten(ordner))
    root.update()
    check("Fenster heißt „Tiere zuordnen“ und nutzt die Tier-Vorschläge",
          f.fenster.title().startswith("Tiere zuordnen") and isinstance(f.vs, T.TierVorschlaege))
    check("Knöpfe für Tiere („Kein Tier“, Tierbild)", f.knoepfe["kein"][1] == "Kein Tier (Fehlerkennung)"
          and f.b_pbild.cget("text") == "Als Tierbild")
    titel = [t for s, t, ks in f.gruppen_liste if ks]
    check("Gruppen: Vorschlag Luna, Bestätigt Bello", "Luna" in titel and "Bestätigt" in titel, titel)
    check("Offen-Zeile spricht von Tieren", "Tier" in f.l_offen.cget("text"), f.l_offen.cget("text"))
    f.oeffne_gruppe(("v", "Luna")); f.alle_markieren(); f.aktion("ok")
    check("Bestätigen zählt im Schreiben-Knopf", len(f.vs.zu_schreiben()) >= 3, f.b_schreiben.cget("text"))
    _g0 = next(iter(f.od.g.values()))                  # Schritt 199: direkt prüfen (vorher bei leerer Vorschau immer wahr)
    check("Größe des Tiers in der Vorschau", f.groesse_text(_g0).startswith("Tier "), f.groesse_text(_g0))
    check("Schreibweg: ft_tiere (nur Tags)", f.namen_schreiben.__func__ is gui.TiereFenster.namen_schreiben)
    check("Tierbild in eigenem Ordner", f.bild_pfad("Luna").startswith(T.daten_ordner()))
    f.vs.rueckgaengig()
    _seiten = []
    app.zeige_seite("taggen")
    _alt_zs = app.zeige_seite
    app.zeige_seite = lambda s, unter=None: _seiten.append(s)
    f.einstellungen()
    app.zeige_seite = _alt_zs
    check("„Einstellungen …“ führt zur Seite „Haustiere“", _seiten == ["haustiere"], _seiten)
    f.fenster.destroy(); root.update()
    check("Gesichter-Fenster unverändert („Kein Gesicht“)", gui.GesichterFenster.T["kein"] == "Kein Gesicht (Fehlerkennung)"
          and gui.GesichterFenster.SEITE == "gesichter")
    check("Rückfrage-Text vor der Suche nennt Tiere", "nach Tieren durchsucht" in gui.gui_texte.tiere_suche_frage(5, 10))
    # Schritt 189: „… auch im Vergleichsmodus“ ausgegraut, solange „Tiere gleich mitsuchen“ aus ist
    _hk = [w for w in app.seiten["Haustiere"].winfo_children()]
    def _alle(w):
        yield w
        for c in w.winfo_children():
            yield from _alle(c)
    _vg = [w for w in _alle(app.seiten["Haustiere"]) if isinstance(w, gui.ttk.Checkbutton)
           and w.cget("text") == "auch im Vergleichsmodus"]
    app.vars["TIERE_IM_LAUF"].set(False); root.update()
    _aus = _vg and str(_vg[0].cget("state")) == "disabled"
    app.vars["TIERE_IM_LAUF"].set(True); root.update()
    check("Schritt 189: Häkchen „auch im Vergleichsmodus“, ausgegraut ohne „mitsuchen“, Standard aus",
          _aus and str(_vg[0].cget("state")) == "normal" and app.vars["TIERE_IM_VERGLEICH"].get() is False)
    check("Schritt 191: Feld „Mindestschärfe eines Tiers“, Standard 40",
          str(app.vars["TIER_MIN_SCHAERFE"].get()) == "40" and GE.MINIMUM["TIER_MIN_SCHAERFE"] == 0)
    # Schritt 193: Fortschrittszeile und Balken auch für die Tier-Phasen
    app.aktualisiere_fortschritt("Tiere suchen: 5/10 Fotos, noch ca. 1 min",
                                 {"art": "aufgabe", "was": "tiere_suchen", "nr": 5, "gesamt": 10})
    check("Schritt 193: „Tiere suchen: 5/10 Fotos“ in Fortschrittszeile und Balken",
          app.fortschritt_text.cget("text").startswith("Tiere suchen: 5/10")
          and float(app.balken.cget("value")) == 5 and float(app.balken.cget("maximum")) == 10)
    check("Schritt 193: Stopp-Knopf heißt „Stoppen“ (auch beim Lernen/Schreiben)",
          app.tiere_stopp_knopf.cget("text") == "Stoppen")
    root.destroy()

print("12) Schritte 189-192: Vergleichsmodus, „Vorhanden“ nach Namen, Mindestschärfe, Umzug")
_alt = (ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN)
try:
    ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = True, True, True, False
    check("189: Vergleichsmodus mit „auch im Vergleichsmodus“: Tiere werden gesucht", ft.tiere_im_lauf_suchen())
    ft.NUR_ANALYSIEREN = True
    check("189: … nie bei „Nur analysieren“", not ft.tiere_im_lauf_suchen())
    ft.NUR_ANALYSIEREN, ft.TIERE_IM_VERGLEICH = False, False
    check("189: ohne das Häkchen nicht im Vergleichsmodus", not ft.tiere_im_lauf_suchen())
    ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH = False, True
    check("189: wirkt nur mit „mitsuchen“", not ft.tiere_im_lauf_suchen())
finally:
    ft.TIERE_IM_LAUF, ft.TIERE_IM_VERGLEICH, ft.NUR_VERGLEICHEN, ft.NUR_ANALYSIEREN = _alt

# 190: je vorhandenem Namen eine Gruppe (Tiere und Gesichter)
odv = T.TierDaten(tempfile.mkdtemp())
for n, rel in (("Luna", "v1.jpg"), ("Luna", "v2.jpg"), ("bello", "v3.jpg"), ("Rex", "v4.jpg")):
    i = odv.naechste_id; odv.naechste_id += 1
    odv.g[i] = {"rel": rel, "v": tier("Luna" if n == "Luna" else "Rex"), "box": np.array([5, 5, 50, 50], np.float32),
                "seite": 400, "sicherheit": 0.6, "lang": 1600.0, "name": n, "groesse": (800, 600), "schaerfe": 300.0}
    odv.fotos[rel] = {"mtime": 0, "ids": [i]}
gr = [(s, t, len(ks)) for s, t, ks in T.TierVorschlaege(odv, samml).gruppen() if s[0] == "vorhanden"]
check("190: Tiere – je Name eine Gruppe, nach Namen sortiert (ohne Groß/Klein)",
      gr == [(("vorhanden", "bello"), "bello", 1), (("vorhanden", "Luna"), "Luna", 2),
             (("vorhanden", "Rex"), "Rex", 1)], gr)
odg = G.OrdnerDaten(tempfile.mkdtemp())
for n, rel in (("Anna", "p1.jpg"), ("Bert", "p2.jpg"), ("Anna", "p3.jpg")):
    i = odg.naechste_id; odg.naechste_id += 1
    odg.g[i] = {"rel": rel, "v": einheit(rng.normal(size=128)), "box": np.array([5, 5, 50, 50], np.float32),
                "breite": 200, "schaerfe": 300, "lang": 1600.0, "name": n, "groesse": (800, 600)}
    odg.fotos[rel] = {"mtime": 0, "ids": [i]}
_leer = {"v": np.zeros((0, 128), np.float32), "name": np.array([], dtype=str), "pfad": np.array([], dtype=str),
         "stand": {}}
grg = [(s, t, len(ks)) for s, t, ks in G.Vorschlaege(odg, _leer).gruppen() if s[0] == "vorhanden"]
check("190: Gesichter – ebenso je Person eine Gruppe",
      grg == [(("vorhanden", "Anna"), "Anna", 2), (("vorhanden", "Bert"), "Bert", 1)], grg)

# 191: Mindestschärfe
scharf = Image.new("RGB", (200, 200), "white")
_z = __import__("PIL.ImageDraw", fromlist=["Draw"]).Draw(scharf)
for x in range(0, 200, 10):
    for y in range(0, 200, 10):
        if (x + y) // 10 % 2:
            _z.rectangle([x, y, x + 9, y + 9], fill="black")
from PIL import ImageFilter
weich = scharf.filter(ImageFilter.GaussianBlur(12))
s1, s2 = T.tier_schaerfe(scharf, (0, 0, 200, 200)), T.tier_schaerfe(weich, (0, 0, 200, 200))
check("191: Schärfe – scharfes Muster deutlich über verwischtem", s1 > 10 * max(s2, 1) and s2 < 40, (s1, s2))
check("191: unter der Mindestschärfe ausgeblendet", not T.sichtbar(400, 1600, schaerfe=20, min_schaerfe=40)
      and T.sichtbar(400, 1600, schaerfe=46, min_schaerfe=40))
check("191: nicht gemessen (alte Daten, -1) zählt als scharf", T.sichtbar(400, 1600, schaerfe=-1, min_schaerfe=40)
      and T.sichtbar(400, 1600, schaerfe=None, min_schaerfe=40))
check("191: 0 = aus", T.sichtbar(400, 1600, schaerfe=1, min_schaerfe=0))
_alt_ms = E.TIER_MIN_SCHAERFE
E.TIER_MIN_SCHAERFE = 400
odv.g[min(odv.g)]["name"] = ""
check("191: wirkt in den Vorschlägen (Status „ausgeblendet“)",
      T.TierVorschlaege(odv, samml).status(0) == "ausgeblendet")
E.TIER_MIN_SCHAERFE = _alt_ms
odv.speichere()
check("191: Schärfe wird gespeichert", abs(T.TierDaten(odv.ordner).g[min(odv.g)]["schaerfe"] - 300.0) < 0.01)
# alte Daten (Version 1, ohne Schärfe): laden geht, Fotos werden neu untersucht
alt_ord = tempfile.mkdtemp()
oda = T.TierDaten(alt_ord)
np.savez_compressed(oda.daten_datei, id=np.array([0], np.int64), v=np.zeros((1, T.DIM), np.float32),
                    rel=np.array(["x.jpg"]), box=np.zeros((1, 4), np.float32),
                    info=np.array([[300, 0.6, 1600]], np.float32), name=np.array([""]),
                    groesse=np.array([[800, 600]], np.int32))
json.dump({"version": 1, "fotos": {"x.jpg": {"mtime": 123.0, "ids": [0]}}, "naechste_id": 1},
          open(oda.index_datei, "w", encoding="utf-8"))
oda = T.TierDaten(alt_ord)
check("191: alte Tier-Daten laden (Schärfe -1) und beim nächsten Suchen neu untersuchen",
      oda.g[0]["schaerfe"] == -1.0 and oda.fotos["x.jpg"]["mtime"] is None)

# 192: Umzug mit Tier-Daten
import gui_einstellungen as GE2
quelle_app = tempfile.mkdtemp()
os.environ["APPDATA"] = quelle_app
T.speichere_sammlung(samml)
zip_pfad = os.path.join(tempfile.mkdtemp(), "umzug.zip")
info = GE2.exportiere_alles(GE2.standardwerte(), zip_pfad)
import zipfile
with zipfile.ZipFile(zip_pfad) as zz:
    namen_zip = zz.namelist()
check("192: Export enthält die Tier-Daten (ohne Rückfrage, nicht biometrisch)",
      info["tiere"] >= 1 and "Tiere/sammlung.npz" in namen_zip and not any(n.startswith("Gesichter/") for n in namen_zip),
      (info, namen_zip))
ziel_app = tempfile.mkdtemp()
os.environ["APPDATA"] = ziel_app
T.speichere_sammlung({"v": [tier("Rex")], "name": ["Alt"], "pfad": ["X:\\alt.jpg"], "stand": {}})
epf = os.path.join(ziel_app, "Fotiqueta", "gui_einstellungen.json")
os.makedirs(os.path.dirname(epf), exist_ok=True)
werte_imp, info_imp = GE2.importiere_alles(zip_pfad, epf)
s_neu = T.lade_sammlung()
check("192: Import ersetzt die Tier-Daten (kein Gemisch)", info_imp["tiere"] >= 1 and "Alt" not in set(s_neu["name"])
      and {"Luna", "Rex"} <= set(s_neu["name"]), (info_imp.get("tiere"), set(s_neu["name"])))
with zipfile.ZipFile(info_imp["sicherung"]) as zz:
    check("192: vorheriger Stand samt alten Tier-Daten gesichert", "Tiere/sammlung.npz" in zz.namelist())
check("192: fremde Dateiarten unter „Tiere/“ werden nicht eingespielt",
      GE2._umzug_ziel("Tiere/boese.exe", epf) is None and GE2._umzug_ziel("Tiere/../x.npz", epf) is None
      and GE2._umzug_ziel("Tiere/ordner_1/tiere.npz", epf) is not None)
check("193: Import ersetzt die Tier-Daten ohne liegengebliebenen Beiseite-Ordner",
      not os.path.exists(T.daten_ordner() + ".vor_import"))

print("13) Schritt 193: Befunde der Code-Prüfung")
from PIL import ImageDraw
def gemischt(a, b):
    """Vektor mit Ähnlichkeit a zu e1 (Luna) und b zu e2 (Bello)."""
    rest = max(0.0, 1 - a * a - b * b) ** 0.5
    v = np.zeros(T.DIM, np.float32); v[0], v[1], v[2] = a, b, rest
    return v
e1, e2 = np.zeros(T.DIM, np.float32), np.zeros(T.DIM, np.float32); e1[0] = 1; e2[1] = 1
zwei = {"v": [e1, e2], "name": ["Luna", "Bello"], "pfad": ["X:\\l.jpg", "X:\\b.jpg"], "stand": {}}
os.environ["APPDATA"] = tempfile.mkdtemp()
odz = T.TierDaten(tempfile.mkdtemp())
for nr, vek in enumerate((gemischt(0.80, 0.30), gemischt(0.50, 0.49))):
    i = odz.naechste_id; odz.naechste_id += 1
    odz.g[i] = {"rel": "z.jpg", "v": vek, "box": np.array([10 + 200 * nr, 10, 150, 150], np.float32), "seite": 400,
                "sicherheit": 0.6, "lang": 1600.0, "name": "", "groesse": (800, 600), "schaerfe": 300.0}
    odz.fotos.setdefault("z.jpg", {"mtime": 0, "ids": []})["ids"].append(i)
vz = T.TierVorschlaege(odz, zwei)
check("Abstand: zweideutiger zweiter Fund im selben Foto wird nicht „sicher“ (Bello 0,49 / Luna 0,50)",
      vz.p1[1] == "Bello" and vz.stufe(1) != "hoch" and vz.p2[1] == "Luna", (vz.p1[1], vz.stufe(1), vz.p2[1], vz.s2[1]))
check("… der eindeutige erste bleibt „sicher Luna“", vz.p1[0] == "Luna" and vz.stufe(0) == "hoch")
# verdacht: vorhandener Name, der nicht gelernt ist -> kein „Prüfen“
odp = T.TierDaten(tempfile.mkdtemp())
odp.g[0] = {"rel": "p.jpg", "v": gemischt(0.1, 0.6), "box": np.array([1, 1, 90, 90], np.float32), "seite": 400,
            "sicherheit": 0.6, "lang": 1600.0, "name": "Luna", "groesse": (800, 600), "schaerfe": 300.0}
odp.fotos["p.jpg"] = {"mtime": 0, "ids": [0]}
nur_bello = {"v": [e2], "name": ["Bello"], "pfad": ["X:\\b.jpg"], "stand": {}}
vp = T.TierVorschlaege(odp, nur_bello)
gp = {s[0]: ks for s, t, ks in vp.gruppen()}
check("Nicht gelernter vorhandener Name landet nicht in „Prüfen“", vp.verdacht(0)[0] is False and not gp.get("pruefen"),
      vp.verdacht(0))
check("„Prüfen“ der Tiere mit dem Tier-Abstand", T.TierVorschlaege.PRUEF == T.ABSTAND)
# Rückgängig-Text der Tiere
vp.setze([0], "kein")
# Schritt 215: gespeichert werden Aktion/Anzahl, den Text baut rueck_text (Sprache)
check("Rückgängig-Text „kein Tier“ statt „kein Gesicht“", vp.rueck_text(odp.rueck[-1]) == "1× kein Tier"
      and odp.rueck[-1]["aktion"] == "kein" and "text" not in odp.rueck[-1], odp.rueck[-1])
# Namen beim Neu-Untersuchen erhalten
neu_ord = tempfile.mkdtemp()
Image.new("RGB", (80, 60)).save(os.path.join(neu_ord, "n.jpg"))
odn = T.TierDaten(neu_ord)
for i, (nm, x) in enumerate((("Luna", 0), ("", 40))):
    odn.g[i] = {"rel": "n.jpg", "v": e1, "box": np.array([x, 0, 30, 30], np.float32), "seite": 300, "sicherheit": 0.6,
                "lang": 1600.0, "name": nm, "groesse": (80, 60), "schaerfe": 300.0}
odn.fotos["n.jpg"] = {"mtime": None, "ids": [0, 1]}
odn.naechste_id = 2
_alt_t = T.tiere_eines_fotos
T.tiere_eines_fotos = lambda pfad, namen=None: [
    {"v": e1, "box": np.array([x, 0, 30, 30], np.float32), "seite": 300.0, "sicherheit": 0.7, "lang": 1600.0,
     "name": "", "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (80, 60), "schaerfe": 300.0} for x in (0, 40)]
try:
    odn.foto_aufnehmen(os.path.join(neu_ord, "n.jpg"), {"namen": ["Luna"]})
    namen_neu = sorted((float(g["box"][0]), g["name"]) for g in odn.g.values())
    check("Neu untersucht (2 Funde, 1 Tag): geschriebener Name bleibt am richtigen Tier",
          namen_neu == [(0.0, "Luna"), (40.0, "")], namen_neu)
    odn.foto_aufnehmen(os.path.join(neu_ord, "n.jpg"), {"namen": []})
    check("… aber nicht, wenn der Tag nicht mehr im Foto steht", all(not g["name"] for g in odn.g.values()))
finally:
    T.tiere_eines_fotos = _alt_t
# Schritt 199 (Code-Prüfung): braucht_suche wieder nur über das Datum - Metadaten-Schreiben mit -P (gleiches Datum,
# andere Größe) löst KEINE Neusuche aus; „Lauf rückgängig“ markiert die Fotos selbst (fotos_neu_untersuchen)
p_n = os.path.join(neu_ord, "n.jpg")
mt = os.path.getmtime(p_n)
odn.fotos["n.jpg"]["mtime"] = round(mt, 2)
odn.speichere()
check("Unverändert: keine neue Suche", not odn.braucht_suche(p_n))
with open(p_n, "ab") as fh:
    fh.write(b"0" * 100)
os.utime(p_n, (mt, mt))
check("199: gleiches Datum, andere Größe (Schreiben mit -P): keine Neusuche", not odn.braucht_suche(p_n))
check("199: fotos_neu_untersuchen markiert das Foto (Tier-Daten)",
      G.fotos_neu_untersuchen([p_n], T.daten_ordner()) == 1 and T.TierDaten(neu_ord).braucht_suche(p_n))
check("199: … in den Gesichter-Daten ohne diesen Ordner: nichts", G.fotos_neu_untersuchen([p_n]) == 0)
# Lernsammlung: Korrektur ersetzt, Bibliothek-Lernen löscht nichts Fremdes
ap = os.path.join(neu_ord, "n.jpg")
T.sammlung_ergaenzen([(ap, "Luna", e1)])
T.sammlung_ergaenzen([(ap, "Bello", e1)])
s_k = T.lade_sammlung()
check("Korrektur Luna -> Bello: derselbe Fingerabdruck nur noch unter Bello",
      [n for n, p in zip(s_k["name"], s_k["pfad"]) if os.path.normcase(p) == os.path.normcase(ap)] == ["Bello"],
      list(zip(s_k["name"], s_k["pfad"])))
bib = tempfile.mkdtemp()
for n in ("eins.jpg", "zwei.jpg"):
    Image.new("RGB", (80, 60)).save(os.path.join(bib, n))
T.sammlung_ergaenzen([(os.path.join(bib, "zwei.jpg"), "Luna", e1), (os.path.join(bib, "zwei.jpg"), "Bello", e2)])
_alt_n, _alt_t = T.lies_tiernamen, T.tiere_eines_fotos
T.lies_tiernamen = lambda dateien, abbruch=None, fortschritt=None, wofuer="", was="": {
    os.path.normcase(os.path.normpath(p)): {"pfad": p, "namen": (["Luna"] if p.endswith("eins.jpg") else ["Luna", "Bello"])}
    for p in dateien}
T.tiere_eines_fotos = lambda pfad, namen=None: [
    {"v": e1, "box": np.array([0, 0, 30, 30], np.float32), "seite": 300.0, "sicherheit": 0.7, "lang": 1600.0,
     "name": (namen[0] if namen and len(namen) == 1 else ""), "ausschnitt": Image.new("RGB", (30, 30)),
     "bildgroesse": (80, 60), "schaerfe": 300.0}]
try:
    T.lerne_bibliothek(bib, fortschritt=lambda t: None)
finally:
    T.lies_tiernamen, T.tiere_eines_fotos = _alt_n, _alt_t
s_l = T.lade_sammlung()
paare = sorted((os.path.basename(p), n) for n, p in zip(s_l["name"], s_l["pfad"]))
check("Bibliothek lernen: im Fenster Gelerntes (Foto außerhalb, Foto mit 2 Tieren) bleibt, neues kommt dazu",
      ("n.jpg", "Bello") in paare and ("zwei.jpg", "Luna") in paare and ("zwei.jpg", "Bello") in paare
      and ("eins.jpg", "Luna") in paare, paare)
# Schärfe kleiner Tiere nicht hochgerechnet
klein = Image.new("RGB", (100, 100), "white")
zk = ImageDraw.Draw(klein)
for x in range(0, 100, 5):
    for y in range(0, 100, 5):
        if (x + y) // 5 % 2:
            zk.rectangle([x, y, x + 4, y + 4], fill="black")
check("Kleines, scharfes Tier (100 px) gilt als scharf (nicht hochgerechnet)",
      T.tier_schaerfe(klein, (0, 0, 100, 100)) > 40, T.tier_schaerfe(klein, (0, 0, 100, 100)))
# Namen und Zweig
check("Zweig ohne Groß-/Kleinschreibung", T.namen_aus_tags(["haustiere/Luna"], [" HAUSTIERE |Rex"]) == ["Luna", "Rex"])
check("„/“ und „|“ im Namen werden ersetzt", T.sauberer_name(" Mia/Max |Moritz ") == "Mia-Max -Moritz")
# Tag-Editor zeigt Tiernamen
import ft_tageditor
info = ft_tageditor.editor_info({"SourceFile": "x.jpg", "Subject": ["Luna", "Wiese", "Anna"],
                                 "TagsList": ["Haustiere/Luna", "Wiese", "Personen/Anna"]})
check("Tag-Editor zeigt Tiernamen als Tag (Person nicht)", "Luna" in info["tags"] and "Anna" not in info["tags"],
      info["tags"])
check("… und lässt ihn entfernen", ft_tageditor.editor_tag_entfernen(info, ft_tageditor.editor_aenderung_neu(), "Luna"))
check("Für das Taggen bleiben Tiernamen geschützt",
      "luna" in ft_tags.personennamen_von({"TagsList": ["Haustiere/Luna"]}))
# Warnung vor dem Umbenennen nennt Tier-Daten
w_ord = tempfile.mkdtemp()
Image.new("RGB", (80, 60)).save(os.path.join(w_ord, "w.jpg"))
odw2 = T.TierDaten(w_ord)
odw2.g[0] = {"rel": "w.jpg", "v": e1, "box": np.array([0, 0, 30, 30], np.float32), "seite": 300, "sicherheit": 0.6,
             "lang": 1600.0, "name": "", "groesse": (80, 60), "schaerfe": 300.0}
odw2.fotos["w.jpg"] = {"mtime": 0, "ids": [0]}
odw2.entsch[0] = {"a": "kein"}
odw2.speichere()
import gui_texte as GT
hinweis = GT.gesichter_hinweis_umbenennen(w_ord, [{"Ordner": w_ord, "Alt": "w.jpg", "Grund": "Datum"}])
check("Umbenennen: Warnung nennt Tier-Daten und offene Entscheidungen",
      "Tiere" in hinweis and "Kein Tier" in hinweis, hinweis)
# Schreiben mit echtem ExifTool: Zahlen-Schlagwörter, kein Marker, Zweig-Schreibweise, sauberer Name
if os.path.isfile(et) or shutil.which(et):
    bz = tempfile.mkdtemp()
    pz = os.path.join(bz, "s.jpg")
    Image.new("RGB", (120, 90), (90, 120, 160)).save(pz)
    subprocess.run([et, "-q", "-overwrite_original", "-XMP:Subject=24.10", "-XMP:Subject=true",
                    "-XMP:TagsList=haustiere/Alt", "-XMP:TagsList=24.10", pz], check=True)
    ft.SICHERUNG_ORDNER = tempfile.mkdtemp()
    ods = T.TierDaten(bz)
    ods.g[0] = {"rel": "s.jpg", "v": e1, "box": np.array([0, 0, 30, 30], np.float32), "seite": 300, "sicherheit": 0.6,
                "lang": 1600.0, "name": "Alt", "groesse": (120, 90), "schaerfe": 300.0}
    ods.fotos["s.jpg"] = {"mtime": 0, "ids": [0]}
    ods.entsch[0] = {"a": "name", "n": "Mia/Max"}
    with contextlib.redirect_stdout(io.StringIO()):
        T.schreibe_namen(ods, T.TierVorschlaege(ods, zwei), fortschritt=lambda t: None)
    m = json.loads(subprocess.run([et, "-j", "-api", "StructFormat=JSONQ", "-XMP:Subject", "-XMP:TagsList",
                                   "-XMP:HistorySoftwareAgent", pz], capture_output=True).stdout)[0]
    tl = m.get("TagsList") if isinstance(m.get("TagsList"), list) else [m.get("TagsList")]
    su = m.get("Subject") if isinstance(m.get("Subject"), list) else [m.get("Subject")]
    check("Zahlen-Schlagwörter bleiben unverändert („24.10“, „true“)", "24.10" in su and "true" in su
          and "24.10" in tl, (su, tl))
    check("Korrektur im klein geschriebenen Zweig: alter Name weg, Schreibweise des Zweigs behalten",
          "haustiere/Alt" not in tl and "haustiere/Mia-Max" in tl, tl)
    check("Kein Fotiqueta-Marker beim Schreiben von Tiernamen", "HistorySoftwareAgent" not in m, m)
    check("Name ohne „/“ im Fenster-Speicher", ods.g[0]["name"] == "Mia-Max", ods.g[0]["name"])

print("14) Schritt 194: Doppelfunde (ganzer Hund + Kopf)")
gross = np.array([[0, 0, 400, 300], [220, 100, 400, 300], [500, 0, 700, 200]], np.float32)   # x1,y1,x2,y2
behalten = T._nms(gross, np.array([0.8, 0.6, 0.5], np.float32))
check("Rahmen, der zu großen Teilen im besseren liegt, wird verworfen; ein anderes Tier daneben bleibt",
      sorted(behalten) == [0, 2], behalten)
behalten2 = T._nms(gross[[0, 2]], np.array([0.8, 0.7], np.float32))
check("Zwei getrennte Tiere bleiben beide", sorted(behalten2) == [0, 1], behalten2)
# Kein Ersatzname, wenn ein im Foto vergebener Name viel ähnlicher ist
drei = {"v": [e1, e2, np.eye(T.DIM, dtype=np.float32)[3]], "name": ["Luna", "Bello", "Rex"],
        "pfad": ["X:\\l.jpg", "X:\\b.jpg", "X:\\r.jpg"], "stand": {}}
def mit_rex(a, b, c):
    rest = max(0.0, 1 - a * a - b * b - c * c) ** 0.5
    v = np.zeros(T.DIM, np.float32); v[0], v[1], v[3], v[2] = a, b, c, rest
    return v
odd = T.TierDaten(tempfile.mkdtemp())
# Schritt 199 (Code-Prüfung): der Ersatzname „Rex“ liegt mit 0,40 ÜBER der Vorschlagsgrenze 0,35 - so prüft der Test
# wirklich die Doppelfund-Regel (vorher lag er mit 0,30 ohnehin darunter, der Test bestand auch ohne sie)
for i, (nm, vek) in enumerate((("Luna", mit_rex(0.95, 0.1, 0.2)), ("", mit_rex(0.91, 0.1, 0.40)))):
    odd.g[i] = {"rel": "d.jpg", "v": vek, "box": np.array([0 if i == 0 else 200, 0, 150, 150], np.float32),
                "seite": 400, "sicherheit": 0.6, "lang": 1600.0, "name": nm, "groesse": (800, 600), "schaerfe": 300.0}
    odd.fotos.setdefault("d.jpg", {"mtime": 0, "ids": []})["ids"].append(i)
vd = T.TierVorschlaege(odd, drei)
check("Ersatzname Rex läge über der Vorschlagsgrenze (Test prüft die Regel wirklich)",
      vd.P[1, list(vd.pnamen).index("Rex")] >= vd.unsicher, vd.P[1])
check("Doppelfund wie Luna (0,91, im Foto vergeben): kein Ersatzname „Rex“, sondern Hinweis",
      vd.stufe(1) == "keine" and vd.doppelt.get(1, ("",))[0] == "Luna", (vd.p1[1], vd.s1[1], vd.doppelt))
gl = [(s, ks) for s, t, ks in vd.gruppen()]               # Schritt 199: Liste statt dict (Schlüssel können sich doppeln)
check("… landet bei den Unbekannten, nicht unter einem Vorschlag",
      any(1 in ks for s, ks in gl if s[0] in ("e", "u")) and not any(1 in ks for s, ks in gl if s[0] == "v"), gl)
check("Gesichter: diese Regel ist aus (DOPPELT = None)", G.Vorschlaege.DOPPELT is None and T.TierVorschlaege.DOPPELT == 0.15)
check("Datenversion 3: Ordner werden einmal neu durchsucht (Namen bleiben, Schritt 193)", T.DATEN_VERSION == 3)

print("15) Schritt 199: Befunde der Code-Prüfung (max)")
import io, contextlib
import ft_tags as FT
# --- Tier-Zweig verschachtelt / „Haustiere“ allein / Tierarten
E.TIERE_ELTERNTAG = "Tiere/Haustiere"
check("Verschachtelter Zweig: Name wird erkannt",
      T.namen_aus_tags(["Tiere/Haustiere/Luna", "Tiere/Hund"], ["Tiere|Haustiere|Luna"]) == ["Luna"])
check("… und geschützt (personennamen_von, Alle Tags ersetzen)",
      "luna" in FT.personennamen_von({"TagsList": ["Tiere/Haustiere/Luna"]})
      and FT.bleibt_beim_ersetzen("Tiere/Haustiere/Luna", "/", set(), set())
      and not FT.bleibt_beim_ersetzen("Tiere/Hund", "/", set(), set()))
E.TIERE_ELTERNTAG = "Haustiere"
check("Der Tag „Haustiere“ allein ist kein Tiername und bleibt nicht beim Ersetzen",
      not FT.ist_tiere_pfad(["Haustiere"]) and not FT.bleibt_beim_ersetzen("Haustiere", "/", set(), set()))
E.TIERE_ELTERNTAG = ""
check("Leerer Zweig: nichts gilt als Tiername", T.namen_aus_tags(["/Luna"], ["|Luna"]) == [] and
      not FT.ist_tiere_pfad(["", "Luna"]))
E.TIERE_ELTERNTAG = "Haustiere"
import gui_einstellungen as GE3
_w = dict(GE3.standardwerte(), BILD_ORDNER=tempfile.mkdtemp(), TIERE_ELTERNTAG="  ")
check("Leerer Zweig wird beim Übernehmen abgelehnt",
      any("Tiernamen" in f for f in GE3.uebernehme_einstellungen(_w)))
_w["TIERE_ELTERNTAG"] = " Tiere / Haustiere "
check("… Leerzeichen am Rand werden bereinigt",
      GE3.uebernehme_einstellungen(_w) == [] and E.TIERE_ELTERNTAG == "Tiere/Haustiere", E.TIERE_ELTERNTAG)
_w["TIERE_ELTERNTAG"] = "Haustiere"; GE3.uebernehme_einstellungen(_w)
# --- Tag-Editor: Tiername kommt unter den Zweig
_meta = {"a.jpg": {"TagsList": ["Haustiere/Luna", "Natur/Wiese"]}, "b.jpg": {"TagsList": ["Urlaub"]}}
check("Tag-Editor-Hierarchie kennt den Tier-Pfad (luna -> Haustiere/Luna)",
      FT.sammle_hierarchie(_meta, mit_tieren=False).get("luna") == "Haustiere/Luna"
      and "luna" not in FT.sammle_hierarchie(_meta))
import ft_tageditor as TE
check("… auch über editor_hierarchie", TE.editor_hierarchie({p: {"meta": m} for p, m in _meta.items()}).get("luna")
      == "Haustiere/Luna")
# --- JSONQ-Werte wie früher, Textfelder bleiben Text
import ft_exiftool as FX
_d = FX.json_laden('[{"SourceFile": "x.jpg", "Subject": ["24.10", "true", "007"], "GPSLatitude": "48.25", '
                   '"Orientation": "6", "Description": "2023"}]')[0]
check("Schlagwörter bleiben Text („24.10“, „true“)", _d["Subject"] == ["24.10", "true", "007"], _d)
check("Zahlenfelder wieder als Zahl (GPS, Orientation), Beschreibung bleibt Text",
      _d["GPSLatitude"] == 48.25 and _d["Orientation"] == 6 and _d["Description"] == "2023", _d)
# --- Entscheidungen übertragen beim Neudurchsuchen
odu = T.TierDaten(tempfile.mkdtemp())
pu = os.path.join(odu.ordner, "u.jpg"); Image.new("RGB", (80, 60)).save(pu)
odu.g[0] = {"rel": "u.jpg", "v": e1, "box": np.array([0, 0, 400, 300], np.float32), "seite": 300, "sicherheit": 0.8,
            "lang": 1600.0, "name": "Luna", "groesse": (800, 600), "schaerfe": 300.0}           # ganzer Hund, benannt
odu.g[1] = {"rel": "u.jpg", "v": e1, "box": np.array([0, 0, 300, 200], np.float32), "seite": 200, "sicherheit": 0.5,
            "lang": 1600.0, "name": "", "groesse": (800, 600), "schaerfe": 300.0}   # Teil des Hundes darin (IoU 0,5)
odu.fotos["u.jpg"] = {"mtime": None, "ids": [0, 1]}; odu.naechste_id = 2
odu.entsch[1] = {"a": "kein"}
_alt_t = T.tiere_eines_fotos
T.tiere_eines_fotos = lambda pfad, namen=None: [
    {"v": e1, "box": np.array([0, 0, 400, 300], np.float32), "seite": 300.0, "sicherheit": 0.8, "lang": 1600.0,
     "name": "Luna", "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (800, 600), "schaerfe": 300.0}]
try:
    odu.foto_aufnehmen(pu, {"namen": ["Luna"]})
    neu_id = odu.fotos["u.jpg"]["ids"][0]
    check("Benannter Fund bekommt kein „kein Tier“ eines verworfenen Doppelfunds",
          odu.g[neu_id]["name"] == "Luna" and neu_id not in odu.entsch, (odu.g[neu_id]["name"], odu.entsch))
    odu.g[neu_id]["name"] = ""
    _kopf = max(odu.g) + 1
    odu.g[_kopf] = {"rel": "u.jpg", "v": e1, "box": np.array([300, 0, 100, 100], np.float32), "seite": 100,
                    "sicherheit": 0.5, "lang": 1600.0, "name": "", "groesse": (800, 600), "schaerfe": 300.0}
    odu.fotos["u.jpg"]["ids"].append(_kopf); odu.naechste_id = _kopf + 1
    odu.entsch[_kopf] = {"a": "name", "n": "Bello"}
    T.tiere_eines_fotos = lambda pfad, namen=None: [
        {"v": e1, "box": np.array([0, 0, 400, 300], np.float32), "seite": 300.0, "sicherheit": 0.8, "lang": 1600.0,
         "name": "", "ausschnitt": Image.new("RGB", (30, 30)), "bildgroesse": (800, 600), "schaerfe": 300.0}]
    odu.foto_aufnehmen(pu, {"namen": []})
    neu2 = odu.fotos["u.jpg"]["ids"][0]
    check("Bestätigter Name eines Kopfes geht auf den ganzen Hund über (statt verworfen)",
          odu.entsch.get(neu2) == {"a": "name", "n": "Bello"}, odu.entsch)
finally:
    T.tiere_eines_fotos = _alt_t
# --- Lernen vergisst umbenannte Namen (Foto mit zwei Namen)
os.environ["APPDATA"] = tempfile.mkdtemp()
_bib = tempfile.mkdtemp(); _pl = os.path.join(_bib, "l.jpg"); Image.new("RGB", (40, 30)).save(_pl)
T.speichere_sammlung({"v": [e1, e2], "name": ["Lunna", "Rex"], "pfad": [_pl, _pl], "stand": {}})
_alt_l = T.lies_tiernamen
T.lies_tiernamen = lambda dateien, **k: {os.path.normcase(os.path.normpath(_pl)): {"pfad": _pl, "namen": ["Luna", "Rex"]}}
try:
    with contextlib.redirect_stdout(io.StringIO()):
        T.lerne_bibliothek(_bib, fortschritt=lambda t: None)
finally:
    T.lies_tiernamen = _alt_l
check("Umbenannter Name („Lunna“ -> „Luna“) wird vergessen, der andere bleibt",
      list(T.lade_sammlung()["name"]) == ["Rex"], list(T.lade_sammlung()["name"]))
# --- Lauf und Fenster speichern dieselben Entscheidungen: nichts geht verloren
_ord = tempfile.mkdtemp()
lauf_od, fenster_od = T.TierDaten(_ord), T.TierDaten(_ord)
fenster_od.entsch[5] = {"a": "name", "n": "Luna"}; fenster_od.speichere_entscheidungen()
lauf_od.entsch[7] = {"a": "kein"}; lauf_od.speichere_entscheidungen()
check("Entscheidung aus dem Fenster überlebt das Speichern des Laufs", T.TierDaten(_ord).entsch ==
      {5: {"a": "name", "n": "Luna"}, 7: {"a": "kein"}}, T.TierDaten(_ord).entsch)
fenster_od.entsch.pop(5); fenster_od.speichere_entscheidungen()
check("… und eine Rücknahme im Fenster auch (der Lauf-Eintrag bleibt)", T.TierDaten(_ord).entsch == {7: {"a": "kein"}},
      T.TierDaten(_ord).entsch)
check("Zwischendateien je Thread verschieden", G.tmp_name("x") != "x.tmp" and G.tmp_name("x").endswith(".tmp"))
# --- „Prüfen (0)“ nicht zeigen; „behalten“ in der Namensgruppe
odb = T.TierDaten(tempfile.mkdtemp())
for i in range(2):
    odb.g[i] = {"rel": f"b{i}.jpg", "v": e1, "box": np.array([0, 0, 90, 90], np.float32), "seite": 400,
                "sicherheit": 0.6, "lang": 1600.0, "name": "Luna", "groesse": (800, 600), "schaerfe": 300.0}
    odb.fotos[f"b{i}.jpg"] = {"mtime": 0, "ids": [i]}
odb.entsch[1] = {"a": "behalten"}
_gb = [(s, ks) for s, t, ks in T.TierVorschlaege(odb, zwei).gruppen()]
check("Keine leere Gruppe „Prüfen“", not any(s == ("pruefen",) for s, ks in _gb), _gb)
check("Mit B behaltener Name steht in seiner Namensgruppe", (("vorhanden", "Luna"), [0, 1]) in _gb, _gb)
# --- Tausenderpunkt im Rückgängig-Text, ein gelernter Name: höchstens „bitte prüfen“ (auch Gesichter)
odr = T.TierDaten(tempfile.mkdtemp())
vr = T.TierVorschlaege(odr, zwei)
vr.ids = list(range(1234)); vr.pos = {i: i for i in vr.ids}; vr.berechne = lambda: None
vr.setze(list(range(1234)), "ignoriert")
check("Rückgängig-Text mit Tausenderpunkt", vr.rueck_text(odr.rueck[-1]) == "1.234× ignoriert", odr.rueck[-1])
check("Alter Rückgängig-Eintrag (fertiger Text) wird weiter gezeigt", vr.rueck_text({"text": "3× später", "alt": {}}) == "3× später")
# --- Löschen nimmt einen liegen gebliebenen „….vor_import“ mit
os.makedirs(T.daten_ordner() + ".vor_import", exist_ok=True)
open(os.path.join(T.daten_ordner() + ".vor_import", "x.json"), "w").close()
T.loesche_lernsammlung()
check("„Tier-Daten löschen“ entfernt auch „Tiere.vor_import“", not os.path.exists(T.daten_ordner() + ".vor_import"))
# --- Schreiben: Korrektur nimmt anderen Trägern den Namen nicht; fehlende TagsList mit Schlagwörtern angelegt
if os.path.isfile(et) or shutil.which(et):
    with contextlib.redirect_stdout(io.StringIO()):
        bz2 = tempfile.mkdtemp()
        for n in ("zw.jpg", "pm.jpg", "nt.jpg"):
            Image.new("RGB", (120, 90), (90, 120, 160)).save(os.path.join(bz2, n))
        subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Haustiere/Luna", "-XMP:Subject=Luna",
                        os.path.join(bz2, "zw.jpg")], check=True)
        subprocess.run([et, "-q", "-overwrite_original", "-XMP:TagsList=Personen/Max", "-XMP:TagsList=Haustiere/Max",
                        "-XMP:Subject=Max", os.path.join(bz2, "pm.jpg")], check=True)
        subprocess.run([et, "-q", "-overwrite_original", "-XMP:Subject=Wiese", "-XMP:Subject=Hund",
                        os.path.join(bz2, "nt.jpg")], check=True)
        ft.SICHERUNG_ORDNER = tempfile.mkdtemp(); ft.BILD_ORDNER = bz2
        od9 = T.TierDaten(bz2)
        for i, (rel, vorh, neu) in enumerate((("zw.jpg", "Luna", "Rex"), ("zw.jpg", "Luna", None),
                                              ("pm.jpg", "Max", "Bello"), ("nt.jpg", "", "Luna"))):
            od9.g[i] = {"rel": rel, "v": e1, "box": np.array([5 + 50 * i, 5, 40, 40], np.float32), "seite": 300,
                        "sicherheit": 0.7, "lang": 1600.0, "name": vorh, "groesse": (120, 90)}
            od9.fotos.setdefault(rel, {"mtime": 0, "ids": []})["ids"].append(i)
            if neu:
                od9.entsch[i] = {"a": "name", "n": neu}
        T.schreibe_namen(od9, T.TierVorschlaege(od9, zwei), fortschritt=lambda t: None)

    def lies9(n):
        m = json.loads(subprocess.run([et, "-j", "-api", "StructFormat=JSONQ", "-TagsList", "-Subject",
                                       "-HierarchicalSubject", os.path.join(bz2, n)], capture_output=True).stdout)[0]
        return {k: (v if isinstance(v, list) else [v]) for k, v in m.items() if k != "SourceFile"}
    m9 = lies9("zw.jpg")
    check("Zwei Tiere „Luna“, eins zu „Rex“ korrigiert: „Luna“ bleibt für das andere",
          "Haustiere/Luna" in m9.get("TagsList", []) and "Haustiere/Rex" in m9.get("TagsList", [])
          and "Luna" in m9.get("Subject", []), m9)
    m9 = lies9("pm.jpg")
    check("Hund „Max“ zu „Bello“: die Person „Max“ behält ihr Schlagwort",
          "Max" in m9.get("Subject", []) and "Personen/Max" in m9.get("TagsList", [])
          and "Haustiere/Max" not in m9.get("TagsList", []), m9)
    m9 = lies9("nt.jpg")
    check("Foto ohne TagsList: angelegt mit den Schlagwörtern + Tiername",
          {"Wiese", "Hund", "Haustiere/Luna"} <= set(m9.get("TagsList", [])), m9)
else:
    print("  (ExifTool nicht gefunden - Schreib-Teil übersprungen)")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
