"""Fotiqueta: Logik des Fensters „Nacharbeiten“ (Schritt 205) - ohne Oberfläche, testbar.

Liest, was „Ordner bereinigen“ übrig ließ (Konfliktkopien.csv, Nicht_umbenannt.csv im Protokollordner des
Bilderordners), vergleicht Konfliktkopie und Original und führt die Aktionen aus: Kopie löschen, Kopie statt Original
behalten, beide behalten, Serienbilder trotzdem nach Datum umbenennen, von Hand umbenennen, Papierkorb, abhaken.
Umbenennungen landen in einem Rückgängig-Protokoll von „Ordner bereinigen“ (dieselbe Form) - „Letzte Änderung
rückgängig“ nimmt sie zurück; KI-Protokoll und Problemfotos werden wie beim Umbenennen umgestellt. Gelöscht wird nur
in den Windows-Papierkorb.

Texte und Erkennungsmuster stehen in sprachen\\<kürzel>\\<modul>.json (ft_sprache; Dateien „konfliktkopien“ und
„nacharbeiten“) - Vorbereitung auf Mehrsprachigkeit (Regel 8). Entschieden wird an festen Schlüsseln (Spalte „Art“),
nie an Texten.
Vorlage: Prototyp Foto_tagger_Werkzeuge\\nacharbeiten_prototyp.py (vom Nutzer am 30.11.2026 erprobt).
"""
import os
import re
import json
import hashlib
from collections import defaultdict
from datetime import datetime
import dateinamen_bereinigen as db
import ft_exiftool
import ft_sprache
import ft_zahlen                      # Schritt 268: ersetze_sicher
try:
    from PIL import Image
except ImportError:                    # pragma: no cover
    Image = None

GRUPPEN = ("konflikt", "serie", "ohne_datum", "live", "anderes")     # Reihenfolge in der Liste
GEPRUEFT_DATEI = "Nacharbeiten_geprueft.json"                       # im Protokollordner des Bilderordners
UNWICHTIG = ("System:", "File:", "ExifTool:", "Composite:")
# Kennungen, die Sync-Programme und Apps beim Speichern neu setzen - sagen nichts über Foto oder Tags
TECHNISCH = re.compile(r"InstanceID|DocumentID|MetadataDate|C2PA|Cawg|Signature|Salt|jumbf|History|ModifyDate|"
                       r"Software|ProcessingSoftware|ExclusionsLength|MPImageStart", re.IGNORECASE)
# Prüfliste Kopie <-> Original: (Schlüssel, Tag-Namen ohne Gruppe)
PRUEFLISTE = (
    ("datum", re.compile(r"^(DateTimeOriginal|CreateDate|SubSecTimeOriginal|OffsetTimeOriginal)$")),
    ("tags", re.compile(r"^(Subject|Keywords|TagsList|HierarchicalSubject|LastKeywordXMP|CatalogSets)$")),
    ("beschreibung", re.compile(r"^(Description|Caption-Abstract|ImageDescription|Title|ObjectName|Headline)$")),
    ("ort", re.compile(r"^(GPS(Latitude|Longitude|Altitude|Position)|City|State|Country|Province-State|"
                       r"Country-PrimaryLocationName|Sub-location|Location)$")),
    ("personen", re.compile(r"^(RegionName|RegionPersonDisplayName|PersonInImage)$")),
    ("bewertung", re.compile(r"^(Rating|RatingPercent)$")),
)
TAG_FELDER = re.compile(r"^(Subject|Keywords)$")
_DATUM = re.compile(r"(\d{4}):(\d{2}):(\d{2}) (\d{2}):(\d{2}):(\d{2})")
_VERBOTEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


# ---------------------------------------------------------------------------------------------------------------
# Sprachdatei und Erkennung
# ---------------------------------------------------------------------------------------------------------------
def erkenne_konflikt(basis):
    """(Eintrag der Sprachdatei, Treffer) für einen Dateinamen ohne Endung - oder (None, None)."""
    for eintrag in ft_sprache.eintrag("konfliktkopien") or []:
        if not isinstance(eintrag, dict):
            continue
        try:
            m = re.search(eintrag.get("muster", ""), basis)
        except re.error:
            continue
        if m and eintrag.get("muster"):
            return eintrag, m
    return None, None


def datum_von(treffer):
    """Datum aus dem Namenszusatz als 13.01.2026 (Muster liefern JJJJ-MM-TT oder JJJJMMTT) - oder ''."""
    d = re.sub(r"\D", "", (treffer.groupdict().get("datum") or "") if treffer else "")
    return f"{d[6:8]}.{d[4:6]}.{d[:4]}" if len(d) == 8 else ""


def am_text(treffer):
    d = datum_von(treffer)
    return ft_sprache.text("allgemein", "am", ersatz=" am {datum}", datum=d) if d else ""


def _fehler_text(*pfad, **werte):
    """Schritt 222 (Regel 8): Fehlermeldungen (nacharbeiten.json, Abschnitt „fehler“)."""
    return ft_sprache.text("nacharbeiten", "fehler", *pfad, **werte)


def warum(schluessel, **werte):
    """Erklärtext „Warum steht das hier?“ aus der Sprachdatei (leer, wenn er fehlt)."""
    return ft_sprache.text("nacharbeiten", "warum", schluessel, ersatz="", **werte)


def grund_anzeige(eintrag):
    """Schritt 235 (Code-Prüfung, Regel 8): Grund aus Nicht_umbenannt.csv (bleibt deutsch) in der Programmsprache -
    über die Art (Schlüssel); „Kopie (Original … wird nicht umbenannt)“ mit dem Namen des Originals."""
    grund, art = eintrag.get("grund", ""), eintrag.get("art", "")
    m = re.fullmatch(r"Kopie \(Original (.+) wird nicht umbenannt\)", grund)
    if m:
        return ft_sprache.text("dateinamen_bereinigen", "uebrig", "kopie_original", original=m.group(1), ersatz=grund)
    if art:
        text = ft_sprache.text("dateinamen_bereinigen", "uebrig", "arten", art, ersatz=grund)
        datum = datum_aus_grund(grund)
        # Schritt 269 (Code-Prüfung): das Aufnahmedatum steht nur im (deutschen) Grund - in der Anzeige mitnennen
        return f"{text} ({datum})" if art == "datum_ordner" and datum and datum not in text else text
    return grund


def datum_aus_grund(grund):
    """Schritt 269: „… (2026-11-06)“ aus dem gespeicherten Grund (Art „datum_ordner“) - sonst leer."""
    m = re.search(r"\((\d{4}-\d\d-\d\d)\)", grund or "")
    return m.group(1) if m else ""


def konflikt_warum(datei):
    """(Programm, Art, Zusatz, Erklärtext) einer Konfliktkopie - oder None."""
    eintrag, m = erkenne_konflikt(os.path.splitext(datei)[0])
    if not eintrag:
        return None
    zusatz = m.group(0).strip()
    text = ft_sprache.fuellen(eintrag.get("warum", ""), am=am_text(m), zusatz=zusatz)
    return eintrag.get("programm", ""), eintrag.get("art", ""), zusatz, text, datum_von(m)


def ohne_zusatz(datei):
    """Dateiname ohne den Zusatz der Konfliktkopie („IMG_1 (# Name clash … #).jpg“ -> „IMG_1.jpg“)."""
    basis, ext = os.path.splitext(datei)
    _, m = erkenne_konflikt(basis)
    return (basis[:m.start()] + basis[m.end():]).strip() + ext if m else datei


# ---------------------------------------------------------------------------------------------------------------
# Einträge laden
# ---------------------------------------------------------------------------------------------------------------
def _art_aus_grund(grund):
    """Nur für Listen von vor Schritt 205 (ohne Spalte „Art“)."""
    for anfang, art in (("Serienbild", "serie"), ("kein Aufnahmedatum", "ohne_datum"), ("Live-Foto", "live"),
                        ("Kopie (Original", "kopie"), ("Konfliktkopie daneben", "konflikt_daneben")):
        if grund.startswith(anfang):
            return art
    return "anderes"


def gruppe_von(art):
    return art if art in ("serie", "ohne_datum", "live") else "anderes"


def lies_csv(pfad):
    try:
        return db.lies(pfad) if os.path.isfile(pfad) else []
    except (OSError, ValueError):
        return []


def geprueft_pfad(wurzel):
    return os.path.join(db.ablage(wurzel), GEPRUEFT_DATEI)


def lade_geprueft(wurzel):
    try:
        with open(geprueft_pfad(wurzel), encoding="utf-8-sig") as f:
            daten = json.load(f)
        return {x for x in daten if isinstance(x, str)} if isinstance(daten, list) else set()   # Schritt 257
    except (OSError, ValueError, TypeError, RecursionError):
        return set()


def speichere_geprueft(wurzel, menge):
    pfad = geprueft_pfad(wurzel)
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(sorted(menge), f, ensure_ascii=False, indent=1)
    ft_zahlen.ersetze_sicher(tmp, pfad)       # Schritt 268: einheitlich (Virenscanner kann kurz festhalten)


def schluessel(pfad):
    return os.path.normcase(os.path.abspath(pfad))


def stand(wurzel):
    """Für das Schild auf der Seite (ohne ExifTool, schnell): {"offen": n, "abgehakt": n, "gruppen": {gruppe: n}}
    nur noch vorhandener Dateien - oder None, wenn es noch keine Listen gibt."""
    ablage = db.ablage(wurzel, anlegen=False)
    if not any(os.path.isfile(os.path.join(ablage, n)) for n in ("Konfliktkopien.csv", "Nicht_umbenannt.csv")):
        return None
    paare = [("konflikt", os.path.join(z["Ordner"], z["Datei"]))
             for z in lies_csv(os.path.join(ablage, "Konfliktkopien.csv"))
             if z.get("Art") != "bericht" and not (not z.get("Art") and z.get("Ergebnis", "").startswith("Bericht"))]
    paare += [(gruppe_von(z.get("Art") or _art_aus_grund(z.get("Grund", ""))), os.path.join(z["Ordner"], z["Datei"]))
              for z in lies_csv(os.path.join(ablage, "Nicht_umbenannt.csv"))]
    geprueft = lade_geprueft(wurzel)
    erg, gesehen = {"offen": 0, "abgehakt": 0, "gruppen": {}}, set()
    for gruppe, pfad in paare:
        k = schluessel(pfad)
        if k in gesehen or not os.path.isfile(pfad):
            continue
        gesehen.add(k)
        if k in geprueft:
            erg["abgehakt"] += 1
        else:
            erg["offen"] += 1
            erg["gruppen"][gruppe] = erg["gruppen"].get(gruppe, 0) + 1
    return erg


def lade_eintraege(wurzel):
    """Alle Einträge zum Nacharbeiten (Konfliktkopien zuerst). Dateien, die es nicht mehr gibt, fallen weg.
    Jeder Eintrag: gruppe, art, ordner, datei, pfad, grund (+ original | partner, datum, subsek, vorschlag)."""
    ablage = db.ablage(wurzel, anlegen=False)
    eintraege = []
    for z in lies_csv(os.path.join(ablage, "Konfliktkopien.csv")):
        if z.get("Art") == "bericht" or (not z.get("Art") and z.get("Ergebnis", "").startswith("Bericht")):
            continue
        eintraege.append({"gruppe": "konflikt", "art": z.get("Art") or "abweichend", "ordner": z["Ordner"],
                          "datei": z["Datei"], "pfad": os.path.join(z["Ordner"], z["Datei"]),
                          "grund": z.get("Ergebnis", ""),
                          "original": os.path.join(z["Ordner"], z["Original"]) if z.get("Original") else None})
    for z in lies_csv(os.path.join(ablage, "Nicht_umbenannt.csv")):
        art = z.get("Art") or _art_aus_grund(z.get("Grund", ""))
        eintraege.append({"gruppe": gruppe_von(art), "art": art, "ordner": z["Ordner"], "datei": z["Datei"],
                          "pfad": os.path.join(z["Ordner"], z["Datei"]), "grund": z.get("Grund", "")})
    gesehen, erg = set(), []
    for e in eintraege:
        k = schluessel(e["pfad"])
        if k not in gesehen and os.path.isfile(e["pfad"]):
            gesehen.add(k)
            erg.append(e)
    serien_vorbereiten([e for e in erg if e["gruppe"] == "serie"])
    return erg


def serien_vorbereiten(serie):
    """Serienbilder: Partner derselben Sekunde und Namensvorschläge IMG_JJJJMMTT_hhmmss[_1 …] (ein ExifTool-Aufruf;
    Reihenfolge nach Sekundenbruchteil, sonst nach Dateiname)."""
    if not serie:
        return
    try:
        r = ft_exiftool.run_exiftool(["-j", "-q", "-q", "-DateTimeOriginal", "-SubSecTimeOriginal"]
                                     + [e["pfad"] for e in serie], timeout=120)
        info = {schluessel(m["SourceFile"]): m for m in json.loads(r.stdout or "[]")}
    except Exception:
        info = {}
    paare = defaultdict(list)
    for e in serie:
        m = info.get(schluessel(e["pfad"]), {})
        e["datum"] = str(m.get("DateTimeOriginal") or "")
        e["subsek"] = str(m.get("SubSecTimeOriginal") or "")
        paare[(os.path.normcase(e["ordner"]), e["datum"])].append(e)
    for teil in paare.values():
        teil.sort(key=lambda x: (x["subsek"].zfill(3), x["datei"].lower()))
        t = _DATUM.match(teil[0]["datum"])
        basis = f"IMG_{''.join(t.groups()[:3])}_{''.join(t.groups()[3:])}" if t else None
        try:
            belegt = {d.lower() for d in os.listdir(teil[0]["ordner"])} - {x["datei"].lower() for x in teil}
        except OSError:
            belegt = set()
        for x in teil:
            x["partner"] = [y for y in teil if y is not x]
            x["vorschlag"] = None
            if basis:
                neu = db.naechster_name(basis, os.path.splitext(x["datei"])[1], belegt)
                belegt.add(neu.lower())
                x["vorschlag"] = neu


# ---------------------------------------------------------------------------------------------------------------
# Vergleich Kopie <-> Original (oder zweier Serienbilder)
# ---------------------------------------------------------------------------------------------------------------
def _werte(daten, muster):
    erg = []
    for k, v in daten.items():
        if muster.match(k.split(":", 1)[-1]):
            erg += [str(x).strip() for x in (v if isinstance(v, list) else [v])]
    return sorted(set(x for x in erg if x))


def _md5(pfad):
    h = hashlib.md5()
    with open(pfad, "rb") as f:
        for teil in iter(lambda: f.read(1 << 20), b""):
            h.update(teil)
    return h.hexdigest()


def vergleiche(a_pfad, b_pfad):
    """Befund a (Kopie) <-> b (Original):
    art        identisch | technisch (nur interne Kennungen anders) | metadaten | groesse | bild
    pruefung   [(Schlüssel, gleich True/False/None=in beiden leer, Zusatz)] - Schlüssel: bild, masse, bytes + PRUEFLISTE
    werte      {Schlüssel: (Werte a, Werte b)}, nur_a/nur_b: Tags nur in a bzw. b, technisch: Feldnamen,
    neuer      'a' oder 'b' (zuletzt geändert)."""
    erg = {"pruefung": [], "werte": {}, "nur_a": [], "nur_b": [], "technisch": [], "wichtig": []}
    erg["neuer"] = "a" if os.path.getmtime(a_pfad) > os.path.getmtime(b_pfad) else "b"
    bytes_a, bytes_b = os.path.getsize(a_pfad), os.path.getsize(b_pfad)
    bytegleich = bytes_a == bytes_b and _md5(a_pfad) == _md5(b_pfad)
    masse, pixel = None, bytegleich
    if Image is not None:
        try:
            with Image.open(a_pfad) as a, Image.open(b_pfad) as b:
                masse = (a.size, b.size)
                if not bytegleich:
                    pixel = a.size == b.size and hashlib.md5(a.tobytes()).digest() == hashlib.md5(b.tobytes()).digest()
        except Exception:
            pass
    erg["art"] = ("identisch" if bytegleich else "metadaten" if pixel
                  else "groesse" if masse and masse[0] != masse[1] else "bild")
    erg["pruefung"] += [("bild", pixel, ""),
                        ("masse", bool(masse) and masse[0] == masse[1],
                         f"{masse[0][0]}×{masse[0][1]} / {masse[1][0]}×{masse[1][1]}" if masse else ""),
                        ("bytes", bytes_a == bytes_b, (bytes_a, bytes_b))]
    try:
        r = ft_exiftool.run_exiftool(["-j", "-G1", "-a", "-s", "-q", "-q", a_pfad, b_pfad], timeout=60)
        a, b = json.loads(r.stdout or "[]")
    except Exception:
        return erg
    for name, muster in PRUEFLISTE:
        wa, wb = _werte(a, muster), _werte(b, muster)
        erg["pruefung"].append((name, None if not wa and not wb else wa == wb, ""))
        erg["werte"][name] = (wa, wb)
    ta, tb = set(_werte(a, TAG_FELDER)), set(_werte(b, TAG_FELDER))
    erg["nur_a"], erg["nur_b"] = sorted(ta - tb), sorted(tb - ta)
    for k in sorted(set(a) | set(b)):
        if k == "SourceFile" or k.startswith(UNWICHTIG) or "Thumbnail" in k or "PreviewImage" in k:
            continue
        if a.get(k) != b.get(k):
            feld = k.split(":", 1)[-1]
            (erg["technisch"] if TECHNISCH.search(feld) else erg["wichtig"]).append(feld)
    inhaltlich_gleich = all(g is not False for n, g, _ in erg["pruefung"] if n not in ("bytes",))
    if erg["art"] == "metadaten" and not erg["wichtig"] and inhaltlich_gleich:
        erg["art"] = "technisch"
    return erg


# ---------------------------------------------------------------------------------------------------------------
# Aktionen
# ---------------------------------------------------------------------------------------------------------------
def name_pruefen(name):
    """Fehlertext für einen ungültigen Dateinamen - oder '' (gültig)."""
    if not name or not name.strip(" ."):
        return _fehler_text("name_leer")
    if _VERBOTEN.search(name):
        return _fehler_text("name_zeichen")
    if name.rstrip(" .") != name:
        return _fehler_text("name_ende")
    return ""


def umbenennen(wurzel, liste):
    """Benennt [(ordner, alt, neu)] um - nie überschreibend - und schreibt ein Rückgängig-Protokoll von „Ordner
    bereinigen“ (Rueckgaengig_<Zeit>.csv, „Letzte Änderung rückgängig“). KI-Protokoll und Problemfotos werden
    umgestellt. Rückgabe (erledigt, fehler)."""
    erledigt, fehler = [], []
    zeit = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log = None
    log_nachholen = False
    for ordner, alt, neu in liste:
        a, n = os.path.join(ordner, alt), os.path.join(ordner, neu)
        try:
            if not os.path.isfile(a):
                raise FileNotFoundError(_fehler_text("datei_fehlt"))
            if os.path.exists(n) and schluessel(n) != schluessel(a):
                raise FileExistsError(_fehler_text("gibt_es_schon", name=neu))
            if log is None:                                 # Name des Protokolls vor der ersten Umbenennung
                log = os.path.join(db.ablage(wurzel), f"Rueckgaengig_{zeit}.csv")
                nr = 1
                while os.path.exists(log):                 # zwei Aktionen in derselben Sekunde
                    log = os.path.join(db.ablage(wurzel), f"Rueckgaengig_{zeit}_{nr}.csv")
                    nr += 1
            db.benenne_sicher(a, n)                         # überschreibt nie; gesperrt: erneut (Schritt 266)
            eintrag = {"Ordner": ordner, "Neu": neu, "Alt": alt}
            erledigt.append(eintrag)
            # Schritt 243 (externe Prüfung): sofort ins Rückgängig-Protokoll (vorher erst nach allen Umbenennungen).
            # Schritt 254 (Code-Prüfung): scheitert nur das Anhängen, ist die Datei trotzdem umbenannt - kein Fehler
            # der Datei, das ganze Protokoll wird unten aus „erledigt“ neu geschrieben
            try:
                db.log_zeile(log, eintrag)
            except OSError:
                log_nachholen = True
        except OSError as e:
            fehler.append(f"{alt}: {e.strerror or e}")
    if erledigt and log_nachholen:
        try:
            db.schreibe(log, erledigt, db.RUECK_FELDER)
        except OSError as e:
            fehler.append(f"{os.path.basename(log)}: {e.strerror or e}")
    if erledigt:
        try:
            db.stelle_protokolle_um(erledigt, wurzel,
                                    os.path.join(db.ablage(wurzel), f"KI_Protokoll_Sicherung_{zeit}_Nacharbeiten"))
        except Exception as e:
            fehler.append(_fehler_text("ki_protokoll", fehler=e))
        try:
            db.stelle_problemfotos_um(erledigt, wurzel)
        except Exception as e:
            fehler.append(_fehler_text("problemfotos", fehler=e))
    return erledigt, fehler


def papierkorb(pfade, papierkorb_funktion=None):
    """Dateien in den Windows-Papierkorb (wiederherstellbar). Rückgabe (erledigt, fehler)."""
    weg = papierkorb_funktion or db.in_papierkorb
    erledigt, fehler = [], []
    for p in pfade:
        try:
            weg(p)
            erledigt.append(p)
        except Exception as e:
            fehler.append(f"{os.path.basename(p)}: {e}")
    return erledigt, fehler


def kopie_behalten(wurzel, eintrag, papierkorb_funktion=None):
    """Original in den Papierkorb, Konfliktkopie bekommt seinen Namen. Fehlt das Original, nur umbenennen."""
    orig = eintrag.get("original")
    ziel = os.path.basename(orig) if orig else ohne_zusatz(eintrag["datei"])
    fehler = []
    if orig and os.path.isfile(orig):
        _, fehler = papierkorb([orig], papierkorb_funktion)
        if fehler:
            return [], fehler                               # Original noch da: nichts umbenennen
    erledigt, f2 = umbenennen(wurzel, [(eintrag["ordner"], eintrag["datei"], ziel)])
    return erledigt, fehler + f2


def beide_name(eintrag):
    """Neuer Name der Konfliktkopie bei „Beide behalten“: Name des Originals mit „_1“, „_2“ … angehängt (bewusst nicht
    db.naechster_name - der hielte „IMG_1“ für einen Zähler und machte „IMG_2“ daraus, ein anderes Foto)."""
    basis, ext = os.path.splitext(os.path.basename(eintrag.get("original") or ohne_zusatz(eintrag["datei"])))
    try:
        belegt = {d.lower() for d in os.listdir(eintrag["ordner"])}
    except OSError:
        belegt = set()
    n = 1
    while f"{basis}_{n}{ext}".lower() in belegt:
        n += 1
    return f"{basis}_{n}{ext}"


def beide_behalten(wurzel, eintrag, neu=None):
    """Schritt 269 (Code-Prüfung): neu = der in der Rückfrage bestätigte Name (sonst neu berechnet - hätte sich
    zwischen Rückfrage und Klick ein Name belegt, bekäme die Kopie einen anderen als den bestätigten)."""
    return umbenennen(wurzel, [(eintrag["ordner"], eintrag["datei"], neu or beide_name(eintrag))])


def serie_umbenennen(wurzel, eintrag):
    """Alle Fotos dieser Sekunde nach dem Vorschlag umbenennen (neu berechnet - die Lage kann sich geändert haben)."""
    gruppe = [eintrag] + list(eintrag.get("partner") or [])
    serien_vorbereiten(gruppe)
    liste = [(x["ordner"], x["datei"], x["vorschlag"]) for x in gruppe if x.get("vorschlag") and x["vorschlag"] != x["datei"]]
    return umbenennen(wurzel, liste)
