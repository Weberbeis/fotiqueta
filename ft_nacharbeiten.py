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
import difflib
import os
import re
import json
import csv                            # Schritt 479: Papierkorb-Protokoll
import hashlib
from collections import defaultdict
from datetime import datetime
import dateinamen_bereinigen as db
import ft_exiftool
import ft_sprache
import ft_zahlen                      # Schritt 268: ersetze_sicher
import ft_ausgabe                     # Schritt 386: Fortschritt der Duplikat-Suche
import time
import foto_backups                    # Schritt 411: Größe lesbar (KB/MB/GB)
import ft_einstellungen as E          # Schritt 486: Pause (E.pause_abwarten)
try:
    from PIL import Image
except ImportError:                    # pragma: no cover
    Image = None

GRUPPEN = ("konflikt", "duplikat", "aehnlich", "serie", "ohne_datum", "live", "anderes")     # Reihenfolge in der Liste
DUPLIKATE_DATEI = "Duplikate.csv"     # Schritt 386: Ergebnis von „Duplikate suchen“ (im Protokollordner)
# Schritt 501: Spalte „Herkunft“ - „suche“ („Duplikate suchen“) oder „pruefen“ („Ordner prüfen“); ältere Listen ohne
# die Spalte stammen aus „Duplikate suchen“. Fester Schlüssel, nie übersetzt.
DUPLIKATE_FELDER = ["Ordner", "Datei", "Original", "Grund", "Art", "Herkunft"]
# Schritt 530: gleiches Bild, andere Tags/Angaben (aus „Ordner prüfen“). „Original“ = die Fassung, die bleiben soll;
# „Vollstaendig“ = ja: sie enthält alles, was die andere hat. Werte fest deutsch, nie übersetzt.
AEHNLICH_DATEI = "Gleiches_Bild.csv"
AEHNLICH_FELDER = ["Ordner", "Datei", "Original", "Vollstaendig", "Art"]
PAAR_ARTEN = ("duplikat", "aehnlich")
GEPRUEFT_DATEI = "Nacharbeiten_geprueft.json"                       # im Protokollordner des Bilderordners
UNWICHTIG = ("System:", "File:", "ExifTool:", "Composite:")
# Kennungen, die Sync-Programme und Apps beim Speichern neu setzen - sagen nichts über Foto oder Tags
TECHNISCH = re.compile(r"InstanceID|DocumentID|MetadataDate|C2PA|Cawg|Signature|Salt|jumbf|History|ModifyDate|"
                       r"Software|ProcessingSoftware|ExclusionsLength|MPImageStart", re.IGNORECASE)
# Prüfliste Kopie <-> Original: (Schlüssel, Tag-Namen ohne Gruppe)
PRUEFLISTE = (
    ("datum", re.compile(r"^(DateTimeOriginal|CreateDate|SubSecTimeOriginal|OffsetTimeOriginal)$")),
    ("tags", re.compile(r"^(Subject|Keywords|XPKeywords|TagsList|HierarchicalSubject|LastKeywordXMP|CatalogSets)$")),
    ("beschreibung", re.compile(r"^(Description|Caption-Abstract|ImageDescription|Title|ObjectName|Headline|UserComment|"
                                r"XPTitle|XPSubject|XPComment|AltTextAccessibility|ExtDescrAccessibility)$")),
    ("ort", re.compile(r"^(GPS(Latitude|Longitude|Altitude|Position)|City|State|Country|Province-State|"
                       r"Country-PrimaryLocationName|Sub-location|Location)$")),
    ("personen", re.compile(r"^(RegionName|RegionPersonDisplayName|PersonInImage)$")),
    ("bewertung", re.compile(r"^(Rating|RatingPercent|Label|ColorLabel|PickLabel)$")),
    # Schritt 540: in „Gleiches Bild“ nur gezeigt, wenn verschieden
    ("drehung", re.compile(r"^Orientation$")),
    ("kamera", re.compile(r"^(Make|Model|LensModel|ExposureTime|FNumber|ISO|FocalLength)$")),
    ("urheber", re.compile(r"^(Artist|Creator|Copyright|Rights)$")),
    ("farbprofil", re.compile(r"^ProfileDescription$")),
)
DREHUNG = {"Horizontal (normal)": "0°", "Rotate 90 CW": "90°", "Rotate 180": "180°", "Rotate 270 CW": "270°"}
TAG_FELDER = re.compile(r"^(Subject|Keywords|XPKeywords)$")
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
    original = duplikat_von(grund) if art == "duplikat" else ""
    if original:                                     # Schritt 382: „Duplikat – gleich wie 2026\11\IMG_1.jpg“
        return ft_sprache.text("dateinamen_bereinigen", "uebrig", "duplikat_von", original=original, ersatz=grund)
    if art:
        text = ft_sprache.text("dateinamen_bereinigen", "uebrig", "arten", art, ersatz=grund)
        datum = datum_aus_grund(grund)
        # Schritt 269 (Code-Prüfung): das Aufnahmedatum steht nur im (deutschen) Grund - in der Anzeige mitnennen
        return f"{text} ({datum})" if art == "datum_ordner" and datum and datum not in text else text
    return grund


def duplikat_von(grund):
    """Schritt 382: Pfad der gleichen Datei aus „Duplikat: identisch mit <Pfad>“ (relativ zum Bilderordner oder - im
    eigenen Video-Ordner - vollständig); sonst leer."""
    m = re.fullmatch(r"Duplikat: identisch mit (.+)", grund or "")
    return m.group(1) if m else ""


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
    # Schritt 386: Duplikate (Struktur-Plan, „Duplikate suchen“) als eigene Gruppe - vorher unter „Sonstige“
    return art if art in ("serie", "ohne_datum", "live", "duplikat") else "anderes"


def ist_video(pfad):
    """Schritt 465: Video (Endung aus dateinamen_bereinigen.VIDEO)?"""
    return os.path.splitext(pfad or "")[1].lower() in db.VIDEO


def anzeige_gruppe(e):
    """Schritt 465 (Nutzer 18.12.2026: „zwischen Fotos und Videos klar unterscheiden“): Gruppe in der Liste - Duplikate
    getrennt nach Fotos („duplikat“) und Videos („duplikat_video“). Filter, Schild und Spalte „Art“ bleiben „duplikat“."""
    return "duplikat_video" if e.get("gruppe") == "duplikat" and ist_video(e.get("pfad")) else e.get("gruppe")


def duplikat_warum(e):
    """Schritt 465: „Warum steht das hier?“ eines Duplikats je Herkunft und Art - „Ordnerstruktur bauen“ (Schritt 382)
    oder „Duplikate suchen“ (Schritt 386, herkunft „suche“) bzw. „Ordner prüfen“ (Schritt 501, „pruefen“), Foto oder Video. Vorher galt für alle der Text von
    „Ordnerstruktur bauen“ und sprach auch bei Videos von „Foto“."""
    schl = "duplikat" + {"suche": "_suche", "pruefen": "_pruefen"}.get(e.get("herkunft"), "") \
        + ("_video" if ist_video(e.get("pfad")) else "")
    return warum(schl) or warum("duplikat")


def video_laenge(pfad):
    """Schritt 465: Länge eines Videos in Sekunden (ExifTool „Duration“ als Zahl) - oder None (kein ExifTool, kein Wert)."""
    try:
        r = ft_exiftool.run_exiftool(["-j", "-q", "-q", "-n", "-Duration", pfad], timeout=30)
        wert = json.loads(r.stdout or "[]")[0].get("Duration")
        return float(wert) if wert not in (None, "") else None
    except Exception:
        return None


def video_laenge_text(sek):
    """Schritt 465: Länge wie auf jedem Abspielgerät - „0:07“, „12:34“, „1:02:03“."""
    s = int(round(sek))
    h, rest = divmod(s, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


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


def lade_geprueft_sicher(wurzel):
    """Schritt 454: wie lade_geprueft, aber OSError, wenn die Datei da und gerade nicht lesbar ist (kurz gesperrt) - das
    nächste „Geprüft“ hätte sonst alle früheren Häkchen überschrieben."""
    pfad = geprueft_pfad(wurzel)
    if ft_zahlen.datei_gesperrt(pfad):
        with open(pfad, "rb"):                              # wirft den eigentlichen Grund
            pass
    return lade_geprueft(wurzel)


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
    if not any(os.path.isfile(os.path.join(ablage, n)) for n in ("Konfliktkopien.csv", "Nicht_umbenannt.csv",
                                                                 DUPLIKATE_DATEI, AEHNLICH_DATEI)):
        return None
    paare = [("konflikt", os.path.join(z["Ordner"], z["Datei"]))
             for z in lies_csv(os.path.join(ablage, "Konfliktkopien.csv"))
             if z.get("Art") != "bericht" and not (not z.get("Art") and z.get("Ergebnis", "").startswith("Bericht"))]
    paare += [(gruppe_von(z.get("Art") or _art_aus_grund(z.get("Grund", ""))), os.path.join(z["Ordner"], z["Datei"]))
              for z in lies_csv(os.path.join(ablage, "Nicht_umbenannt.csv"))]
    paare += [("duplikat", e["pfad"]) for e in _duplikat_eintraege(wurzel, ablage)]      # Schritt 386
    paare += [("aehnlich", e["pfad"]) for e in _aehnlich_eintraege(wurzel, ablage)]      # Schritt 530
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
        if art == "duplikat" and duplikat_von(z.get("Grund", "")):              # Schritt 382: die gleiche Datei
            eintraege[-1]["original"] = os.path.join(os.path.abspath(wurzel), duplikat_von(z.get("Grund", "")))
            # Code-Review 386: ohne Gegenstück kein Duplikat mehr (wie bei Duplikate.csv) - sonst bot das Fenster an,
            # auch die letzte Fassung zu löschen
            if not os.path.isfile(eintraege[-1]["original"]):
                eintraege.pop()
    eintraege += _duplikat_eintraege(wurzel, ablage)                                # Schritt 386
    eintraege += _aehnlich_eintraege(wurzel, ablage)                                # Schritt 530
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
        gruppe, _, feld = k.rpartition(":")
        if gruppe != "IFD1" and muster.match(feld):            # IFD1: Angaben der kleinen Vorschau
            v = str(v).split(";") if feld == "XPKeywords" else v
            erg += [str(x).strip() for x in (v if isinstance(v, list) else [v])]
    return sorted(set(x for x in erg if x))


def _md5(pfad):
    h = hashlib.md5()
    with open(pfad, "rb") as f:
        for teil in iter(lambda: f.read(1 << 20), b""):
            h.update(teil)
    return h.hexdigest()


def _pixel_md5(bild, zeilen=256):
    """MD5 der Bildpunkte, streifenweise (wenig zusätzlicher Speicher)."""
    h = hashlib.md5()
    breite, hoehe = bild.size
    for y in range(0, hoehe, zeilen):
        h.update(bild.crop((0, y, breite, min(hoehe, y + zeilen))).tobytes())
    return h.digest()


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
                    # externe Prüfung 15.12.2026: gleiche Farbart vorausgesetzt und in Streifen gehasht - tobytes() des
                    # ganzen Bildes kostete bei zwei 200-MP-Fotos zusätzlich über 1 GB Speicher
                    pixel = a.size == b.size and a.mode == b.mode and _pixel_md5(a) == _pixel_md5(b)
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
        a, b = (ft_exiftool.iptc_texte_lesen(m) for m in json.loads(r.stdout or "[]"))          # Schritt 568
    except Exception:
        return erg
    for name, muster in PRUEFLISTE:
        wa, wb = _werte(a, muster), _werte(b, muster)
        if name == "drehung" and (wa or wb):                     # fehlt die Angabe, zeigt jedes Programm das Bild ungedreht
            wa, wb = ([DREHUNG.get(w, w) for w in x] or ["0°"] for x in (wa, wb))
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


def papierkorb_eintraege(eintraege, papierkorb_funktion=None, fortschritt=None, abbruch=None):
    """Code-Review 386: Papierkorb für markierte Einträge des Fensters. Ein Duplikat wird nur gelöscht, wenn sein
    Gegenstück JETZT noch da und Byte für Byte gleich ist - der Reihe nach geprüft. Sonst konnte eine Mehrfachauswahl
    beide Fassungen löschen (Struktur-Plan meldet X als Duplikat von Y, „Duplikate suchen … über Ordner hinweg“ Y als
    Duplikat von X) oder eine inzwischen bearbeitete Datei. Rückgabe (erledigt, fehler).
    Schritt 479: fortschritt(fertig, gesamt) nach jeder Datei, abbruch() -> True hält vor der nächsten an."""
    erledigt, fehler = [], []
    # Schritt 530: „nur_vollstaendig“ - die Angaben beider Fotos jetzt frisch lesen, nicht der Liste glauben
    # (Schritt 540: paketweise kurz vorher statt alle am Anfang - „Anhalten“ wirkt auch beim Lesen, der Balken bewegt sich)
    streng = [e for e in eintraege if e.get("art") == "aehnlich" and e.get("nur_vollstaendig")]
    frisch, gelesen, streng_nr = {}, 0, -1
    for nr, e in enumerate(eintraege):
        ist_streng = e.get("art") == "aehnlich" and bool(e.get("nur_vollstaendig"))
        streng_nr += ist_streng
        if abbruch and abbruch():
            break
        if fortschritt:
            fortschritt(nr, len(eintraege))
        orig = e.get("original") if e.get("art") in PAAR_ARTEN else None
        vergleich = bild_gleich if e.get("art") == "aehnlich" else db.gleich
        if orig:
            try:
                # Schritt 493 (Code-Prüfung): nie, wenn „Duplikat“ und Gegenstück DIESELBE Datei sind (von Hand
                # geänderte Duplikate.csv, zwei Schreibweisen desselben Pfads) - sonst wäre die einzige Fassung weg
                gleich = (os.path.isfile(orig) and os.path.isfile(e["pfad"])
                          and schluessel(e["pfad"]) != schluessel(orig) and not os.path.samefile(e["pfad"], orig)
                          and vergleich(e["pfad"], orig))
            except OSError:
                gleich = False
            if not gleich:
                fehler.append(_fehler_text("aehnlich_nicht_mehr" if e.get("art") == "aehnlich" else "duplikat_nicht_mehr",
                                           datei=e["datei"]))
                continue
            while ist_streng and gelesen <= streng_nr:
                paket, gelesen = streng[gelesen:gelesen + ANGABEN_PAKET], gelesen + ANGABEN_PAKET
                try:
                    frisch.update(angaben_lesen([p for x in paket for p in (x["pfad"], x["original"])], abbruch))
                except ft_exiftool.ExifToolAbgebrochen:
                    return erledigt, fehler
            if e.get("nur_vollstaendig") and not enthaelt_alles(frisch.get(schluessel(orig)), frisch.get(schluessel(e["pfad"]))):
                fehler.append(_fehler_text("aehnlich_mehr_angaben", datei=e["datei"]))
                continue
        er, fe = papierkorb([e["pfad"]], papierkorb_funktion)
        erledigt += er
        fehler += fe
    return erledigt, fehler


PAPIERKORB_PROTOKOLL = "Papierkorb_{zeit}.csv"       # Schritt 479: im Protokollordner des Bilderordners


def papierkorb_protokoll(wurzel, eintraege, erledigt):
    """Schritt 479 (Nutzer 19.12.2026: „da muss es doch Berichte geben“): was „Nacharbeiten“ in den Papierkorb gelegt
    hat - je Datei Ordner, Datei, Gegenstück (das blieb) und Zeit. Spalten fest deutsch wie alle CSVs. Rückgabe: Pfad
    oder None (nichts gelöscht / nicht schreibbar - das Löschen selbst ist dann schon geschehen)."""
    weg = {schluessel(p) for p in erledigt}
    zeilen = [e for e in eintraege if schluessel(e["pfad"]) in weg]
    if not zeilen:
        return None
    jetzt = datetime.now()
    ablage = db.ablage(wurzel)
    pfad = os.path.join(ablage, PAPIERKORB_PROTOKOLL.format(zeit=f"{jetzt:%Y-%m-%d_%H-%M-%S}"))
    nr = 1
    while os.path.exists(pfad):
        nr += 1
        pfad = os.path.join(ablage, PAPIERKORB_PROTOKOLL.format(zeit=f"{jetzt:%Y-%m-%d_%H-%M-%S}_{nr}"))
    try:
        with open(pfad, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Ordner", "Datei", "Gegenstueck", "Zeit"])
            for e in zeilen:
                w.writerow([e["ordner"], e["datei"], e.get("original") or "", f"{jetzt:%Y-%m-%d %H:%M:%S}"])
    except OSError:
        return None
    return pfad


def pfad_baum(eigen, anderer="", hoechstens=6):
    """Ordnerpfad als Zeilen eines Baums: [(Ebene, Name, abweichend)]. Schritt 520 (Nutzer 28.12.2026: „ich kann das
    Duplikat im Explorer nicht finden“ - beide hießen gleich, nur „…\\Videos“ am Ende war anders): was im anderen Pfad nicht
    vorkommt, ist abweichend; ohne Gegenstück oder im selben Ordner nichts. Schritt 536 (Nutzer 29.12.2026: „als vertikaler
    Baum … besser lesbar“): untereinander, höchstens so viele Zeilen - oben fehlende Ebenen stehen als „…“, bei beiden Pfaden
    gleich viele, damit gleiche Ebenen nebeneinander stehen."""
    a, b = ([x for x in p.split(os.sep) if x] for p in (eigen, anderer or ""))
    # Schritt 537: Ebene für Ebene vergleichen - ein zusätzlicher Ordner in der Mitte („Reise\\Videos\\Filme“ gegen
    # „Reise\\Filme“) ist die einzige Abweichung, nicht auch alles darunter
    gleich = set()
    for x in difflib.SequenceMatcher(None, *([os.path.normcase(y) for y in z] for z in (a, b)), autojunk=False).get_matching_blocks():
        gleich.update(range(x.a, x.a + x.size))
    zeilen = [(name, bool(b) and k not in gleich) for k, name in enumerate(a)]
    weg = max(len(a), len(b)) - hoechstens
    if weg > 0:                                                # „…“ braucht selbst eine Zeile
        zeilen = [("…", False)] + zeilen[min(weg + 1, len(zeilen) - 1):]
    return [(k, name, ab) for k, (name, ab) in enumerate(zeilen)]


def name_kuerzen(name, passt):
    """Zu langen Ordnernamen hinten mit „…“ kürzen; passt(text) sagt, ob er in die Breite passt."""
    kurz = name
    while len(kurz) > 2 and not passt(kurz):
        kurz = kurz[:-2].rstrip() + "…"
    return kurz


def originale_ordner(eintraege):
    """Schritt 520: Ordner, in denen die Gegenstücke dieser Duplikate liegen - [(ordner, Zahl der Originale)], die mit
    den meisten zuerst. Ein Original mit mehreren Kopien zählt einmal."""
    je_ordner, gesehen = {}, set()
    for e in eintraege:
        o = e.get("original") if e.get("art") in PAAR_ARTEN else None
        if not o or schluessel(o) in gesehen:
            continue
        gesehen.add(schluessel(o))
        ordner = os.path.dirname(os.path.normpath(o))
        eintrag = je_ordner.setdefault(os.path.normcase(ordner), [ordner, 0])
        eintrag[1] += 1
    return sorted((tuple(x) for x in je_ordner.values()), key=lambda x: (-x[1], x[0].lower()))


def ordner_andere_dateien(ordner, eintraege):
    """Schritt 522 („Ordner löschen“): was samt Unterordnern sonst noch in ordner liegt - alles außer den Dateien von
    eintraege und reinen Cache-Dateien (Thumbs.db), relativ zu ordner. Nur wenn das leer ist, darf der Ordner weg.
    Verknüpfungen und nicht lesbare Unterordner zählen als Inhalt (lieber stehen lassen)."""
    weg = {schluessel(e["pfad"]) for e in eintraege}
    andere = []

    def verknuepft(p):
        return os.path.islink(p) or (hasattr(os.path, "isjunction") and os.path.isjunction(p))
    for hier, unter, dateien in os.walk(ordner, onerror=lambda f: andere.append(f.filename or ordner)):
        for u in list(unter):
            if verknuepft(os.path.join(hier, u)):
                andere.append(os.path.join(hier, u))
                unter.remove(u)
        for d in dateien:
            p = os.path.join(hier, d)
            if d.lower() not in db.NUR_CACHE and schluessel(p) not in weg:
                andere.append(p)
    return sorted((os.path.relpath(p, ordner) for p in andere), key=str.lower)


def leere_ordner_entfernen(wurzel, geloescht):
    """Schritt 523: Ordner, die durch das Löschen dieser Dateien leer wurden, entfernen - von ihrem Ordner aufwärts, nie den
    Bilderordner und nie einen mit Inhalt (db.loesche_leere_ordner). Rückgabe: gelöschte Ordner."""
    liste = set()
    for p in geloescht:
        try:
            rel = os.path.relpath(os.path.dirname(p), wurzel)
        except ValueError:                                  # anderes Laufwerk
            continue
        while rel and rel != "." and not rel.startswith(".."):
            liste.add(rel)
            rel = os.path.dirname(rel)
    return db.loesche_leere_ordner(wurzel, liste)[0]


def ordner_entfernen(wurzel, ordner):
    """Schritt 522: den geleerten ordner samt leeren Unterordnern löschen - nie einen mit Inhalt, nie den Bilderordner
    selbst (db.loesche_leere_ordner). True, wenn er weg ist."""
    liste = [os.path.relpath(hier, wurzel) for hier, _, _ in os.walk(ordner)]
    db.loesche_leere_ordner(wurzel, liste)
    return not os.path.isdir(ordner)


def papierkorb_groesse(eintraege):
    """Schritt 479: Bytes, die das Löschen frei macht (nur noch vorhandene Dateien)."""
    summe = 0
    for e in eintraege:
        try:
            summe += os.path.getsize(e["pfad"])
        except OSError:
            pass
    return summe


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


# ---------------------------------------------------------------------------------------------------------------
# Schritt 383: „In den Datumsordner verschieben“ (Befund „Aufnahmedatum passt nicht zum Ordner“)
# ---------------------------------------------------------------------------------------------------------------
# Datum im Dateinamen: JJJJMMTT (IMG_20200413_133031, IMG-20180313-WA0001, WP_20160206_004) - nur 19xx/20xx mit
# gültigem Monat und Tag, nicht Teil einer längeren Zahl
NAME_DATUM = re.compile(r"(?<!\d)((?:19|20)\d\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)")
_TIEFE_NACH_TEILEN = {1: "jahr", 2: "monat", 3: "tag"}


def name_datum(datei):
    """„2020-04-13“ aus dem Dateinamen - oder ''."""
    m = NAME_DATUM.search(os.path.splitext(os.path.basename(datei))[0])
    if not m:
        return ""
    try:                               # externe Prüfung 15.12.2026: nur Tage, die es gibt (kein 31.02.)
        datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return ""
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"


def datumsziele(wurzel, eintrag):
    """Mögliche Zielordner eines Fotos mit Befund „Aufnahmedatum passt nicht zum Ordner“: nach Aufnahmedatum und -
    falls der Dateiname ein anderes Datum trägt - nach Dateiname. Der Aufbau (JJJJ / JJJJ\\MM / JJJJ\\MM\\TT, ggf.
    „…\\Videos“) folgt dem Ordner, in dem das Foto liegt. Schritt 398: ist der Bilderordner selbst „2026\\12“, nur Ziele
    darin (außerhalb des Bilderordners wird nichts verschoben). Rückgabe (ziele, widerspruch); jedes Ziel
    {"quelle": "aufnahme"|"name", "datum": "JJJJ-MM-TT", "rel": relativer Ordner, "ordner": absolut, "hier": bool}."""
    wurzel = os.path.abspath(wurzel)
    ordner = os.path.abspath(eintrag["ordner"])
    teile = [t for t in os.path.relpath(ordner, wurzel).split(os.sep) if t not in ("", ".")]
    video = bool(teile) and teile[-1].lower() == db.VIDEO_ORDNER.lower()
    datumsteile = teile[:-1] if video else teile
    vor = db.wurzel_datum(wurzel)
    if vor and all(t.isdigit() and len(t) == 2 for t in datumsteile):
        datumsteile = list(vor) + datumsteile
    tiefe = (_TIEFE_NACH_TEILEN.get(len(datumsteile)) if datumsteile and all(t.isdigit() for t in datumsteile)
             else None) or db.EINSORTIEREN_TIEFE

    def ziel(datum):
        rel = db.einsortier_teil(datum.replace("-", ":") + " 00:00:00", tiefe)
        if vor:
            rel = db.teil_in_wurzel(rel, vor)
            if rel is None:
                return None
        return os.path.join(rel, db.VIDEO_ORDNER) if video else rel
    ziele = []
    for quelle, datum in (("aufnahme", datum_aus_grund(eintrag.get("grund", ""))), ("name", name_datum(eintrag["datei"]))):
        if datum:
            rel = ziel(datum)
            if rel is None:
                continue
            voll = os.path.join(wurzel, rel) if rel else wurzel
            # Schritt 425: derselbe Ordner ist kein Widerspruch - verglichen wurde mit der Anzeige („2026\\12“), die vom
            # Ziel abweicht, wenn der Bilderordner selbst der Datumsordner ist
            if ziele and os.path.normcase(voll) == os.path.normcase(ziele[0]["ordner"]):
                continue
            ziele.append({"quelle": quelle, "datum": datum, "rel": rel or os.path.join(*vor), "ordner": voll,
                          "hier": os.path.normcase(voll) == os.path.normcase(ordner)})
    widerspruch = len(ziele) > 1
    return ziele, widerspruch


def eindeutiges_ziel(wurzel, eintrag):
    """Zielordner (absolut), wenn ohne Rückfrage klar: nur das Aufnahmedatum zählt (Dateiname ohne Datum oder mit
    demselben Ordner) und das Foto liegt noch nicht dort - sonst None."""
    ziele, widerspruch = datumsziele(wurzel, eintrag)
    if widerspruch or not ziele or ziele[0]["quelle"] != "aufnahme" or ziele[0]["hier"]:
        return None
    return ziele[0]["ordner"]


def in_datumsordner(wurzel, auftraege):
    """Verschiebt [(eintrag, zielordner)] - mit dem Video eines Live-Fotos (gleicher Name daneben) - in den Zielordner
    (wird angelegt). Gleicher Name am Ziel: ist die Datei dort Byte für Byte gleich, wird nicht verschoben (Rückgabe
    „doppelt“ - die Oberfläche bietet den Papierkorb an), sonst „_1“. Protokoll wie beim Umbenennen (Rückgängig,
    KI-Protokoll und Problemfotos werden umgestellt). Rückgabe (erledigt, fehler, doppelt)."""
    wurzel = os.path.abspath(wurzel)
    liste, fehler, doppelt, belegt = [], [], [], {}
    for e, zielordner in auftraege:
        quelle = e["pfad"]
        basis, ext = os.path.splitext(e["datei"])
        if zielordner not in belegt:
            try:
                belegt[zielordner] = {n.lower(): n for n in os.listdir(zielordner)}
            except OSError:
                belegt[zielordner] = {}
        da = belegt[zielordner]
        gleichnamig = da.get((basis + ext).lower())
        if gleichnamig and os.path.isfile(os.path.join(zielordner, gleichnamig)) \
                and db.gleich(quelle, os.path.join(zielordner, gleichnamig)):
            # Code-Review 387: als Duplikat mit Gegenstück - der Papierkorb prüft vor dem Löschen noch einmal
            doppelt.append(dict(e, art="duplikat", original=os.path.join(zielordner, gleichnamig)))
            continue
        neu = db.naechster_name(basis, ext, set(da)) if (basis + ext).lower() in da else basis + ext
        da[neu.lower()] = neu
        try:
            os.makedirs(zielordner, exist_ok=True)
        except OSError as ex:
            fehler.append(f"{e['datei']}: {ex.strerror or ex}")
            continue
        liste.append((wurzel, os.path.relpath(quelle, wurzel), os.path.relpath(os.path.join(zielordner, neu), wurzel)))
        try:                                                # Live-Foto: das Video geht mit (gleicher Name)
            # Code-Review 387: nur zu einem FOTO gehört ein Live-Video - ein Video nahm sonst ein anderes Video
            # gleichen Namens mit (clip.mp4 + clip.mov)
            partner = [] if ext.lower() in db.VIDEO else [
                d for d in os.listdir(e["ordner"]) if os.path.splitext(d)[0].lower() == basis.lower()
                and os.path.splitext(d)[1].lower() in db.VIDEO and d.lower() != e["datei"].lower()]
        except OSError:
            partner = []
        for v in partner:
            vneu = os.path.splitext(neu)[0] + os.path.splitext(v)[1]
            if vneu.lower() in da:
                fehler.append(_fehler_text("gibt_es_schon", name=vneu))
                continue
            da[vneu.lower()] = vneu
            liste.append((wurzel, os.path.relpath(os.path.join(e["ordner"], v), wurzel),
                          os.path.relpath(os.path.join(zielordner, vneu), wurzel)))
    erledigt, f2 = umbenennen(wurzel, liste) if liste else ([], [])
    return erledigt, fehler + f2, doppelt


# ---------------------------------------------------------------------------------------------------------------
# Schritt 386: „Duplikate suchen“ (Nutzer 15.12.2026: in Stadl_Sanierung lagen 8 Paare X.jpg / X_1.jpg, Byte für Byte
# gleich - Fotiqueta fand Duplikate bisher nur beim Einsortieren)
# ---------------------------------------------------------------------------------------------------------------
# Zähler/Kopie-Zusatz am Namensende: „_1“, „ 2“, „-3“, „ (1)“, „_Kopie“, „ - Kopie (2)“, „ copy“, „ copia“ … - wer ihn
# trägt, gilt in einer Gruppe gleicher Dateien als die Kopie
_ZUSATZ = re.compile(r"(?:[ _-]\d{1,3}|\s?\(\d{1,3}\)|[ _-]?(?:-\s)?(?:kopie|copy|copia)(?:\s?\(?\d{0,3}\)?)?)$",
                     re.IGNORECASE)
LETZTE_DUPLIKAT_SUCHE = None          # {"gruppen", "dateien", "bytes", "ueber_ordner", "gesucht", "nur_online"}


def _hat_zusatz(datei):
    return bool(_ZUSATZ.search(os.path.splitext(datei)[0]))


def _behalten_reihenfolge(pfad):
    """Welche Datei einer Gruppe bleibt (die kleinste): ohne Zähler/Kopie-Zusatz, kürzerer Name, weniger tief, dann
    alphabetisch - so bleibt „IMG_1.jpg“ vor „IMG_1_1.jpg“, „Foto.jpg“ vor „Foto - Kopie.jpg“."""
    datei = os.path.basename(pfad)
    return (_hat_zusatz(datei), len(os.path.splitext(datei)[0]), pfad.count(os.sep), pfad.lower())


def bleibt_weil(kopie, original):
    """Schritt 523 (Nutzer 28.12.2026: „Was wird als ‚original‘ und was als ‚Kopie‘ definiert?“): welche Regel von
    _behalten_reihenfolge entschieden hat - „zusatz“, „name“, „ordner“ oder „alphabet“. None, wenn die Reihenfolge nicht
    dazu passt (Datei inzwischen umbenannt)."""
    a, b = _behalten_reihenfolge(original), _behalten_reihenfolge(kopie)
    if a >= b:
        return None
    return next(name for name, x, y in zip(("zusatz", "name", "ordner", "alphabet"), a, b) if x != y)


def gemeinsamer_grund(eintraege):
    """Schritt 523: die Regel, wenn sie für alle Duplikate dieselbe ist - sonst None. Duplikate aus „Ordnerstruktur
    bauen“ haben keine (dort bleibt die Datei im Zielordner)."""
    gruende = {bleibt_weil(e["pfad"], e["original"]) if e.get("herkunft") in ("suche", "pruefen") and e.get("original")
               and e.get("art") != "aehnlich" else None for e in eintraege}
    return gruende.pop() if len(gruende) == 1 else None


# Windows: Datei liegt nur in der Cloud (OneDrive/Nextcloud „nur online“) - Lesen würde sie erst herunterladen
_NUR_ONLINE = 0x00400000 | 0x00040000 | 0x00001000      # RECALL_ON_DATA_ACCESS | RECALL_ON_OPEN | OFFLINE


def _nur_online(st):
    return bool(getattr(st, "st_file_attributes", 0) & _NUR_ONLINE)


def _medien_dateien(wurzel):
    """Alle Fotos/Videos unter wurzel (ohne Papierkorb, Systemordner, versteckte Ordner, Verknüpfungen; ohne
    Sync-Konfliktkopien - die klärt die eigene Gruppe „Konfliktkopien“)."""
    for ordner, unter, dateien in os.walk(wurzel):
        unter[:] = sorted(u for u in unter if not u.startswith(("$RECYCLE", "System Volume Information", "."))
                          and not os.path.islink(os.path.join(ordner, u))
                          and not (hasattr(os.path, "isjunction") and os.path.isjunction(os.path.join(ordner, u))))
        for d in sorted(dateien):
            if os.path.splitext(d)[1].lower() in db.BILD_VIDEO and not db.SYNC_KONFLIKT.search(d):
                pfad = os.path.join(ordner, d)
                if not os.path.islink(pfad):
                    yield pfad


def suche_duplikate(wurzel, ueber_ordner=False, abbruch=None):
    """Sucht Fotos/Videos, die gleich sind (die Schreibzeit der Tags zählt nicht, Schritt 447) - nur im selben Ordner oder (ueber_ordner) im ganzen
    Bilderordner. Erst nach Größe vorsortiert, nur gleich große werden gelesen (MD5). Je Gruppe bleibt eine Datei (siehe
    _behalten_reihenfolge), die anderen kommen nach Duplikate.csv (Art „duplikat“, Grund „Duplikat: identisch mit
    <Pfad relativ zum Bilderordner>“) und erscheinen in „Nacharbeiten“ mit der gleichen Datei daneben. Löscht nichts.
    abbruch: Funktion, die True liefert, wenn gestoppt werden soll. Rückgabe wie LETZTE_DUPLIKAT_SUCHE."""
    global LETZTE_DUPLIKAT_SUCHE
    LETZTE_DUPLIKAT_SUCHE = None
    wurzel = os.path.abspath(wurzel)
    z = ft_zahlen.zahl
    ft_ausgabe.zeile(_fehler_text_d("ordner", ordner=wurzel))
    nach_groesse = defaultdict(list)
    gesucht = online = 0
    for pfad in _medien_dateien(wurzel):
        E.pause_abwarten()               # Schritt 486
        if abbruch and abbruch():        # Schritt 469: auch beim ersten Durchgang (auf einem NAS dauert schon der)
            ft_ausgabe.zeile(_fehler_text_d("abgebrochen"), stufe="warnung")
            return None
        try:
            st = os.stat(pfad)
        except OSError:
            continue
        groesse = st.st_size
        gesucht += 1
        if _nur_online(st):
            online += 1                  # Code-Review 386: nicht herunterladen (2.186 Platzhalter im Nextcloud-Ordner)
            continue
        if groesse:
            nach_groesse[(os.path.dirname(pfad) if not ueber_ordner else "", groesse)].append(pfad)
    kandidaten = [p for liste in nach_groesse.values() if len(liste) > 1 for p in liste]
    if kandidaten:                       # Schritt 469: warum weniger verglichen als angesehen werden
        ft_ausgabe.zeile(_fehler_text_d("kandidaten", anzahl=gesucht, gesucht=z(gesucht), zahl=z(len(kandidaten))))
    gesamt_bytes = sum(k[1] * len(v) for k, v in nach_groesse.items() if len(v) > 1)
    nach_inhalt, fertig_bytes, start, uhr = defaultdict(list), 0, time.time(), ft_zahlen.Restzeit()
    letzte = 0.0                                          # Zeit der letzten Fortschrittszeile (höchstens 2 je Sekunde)
    for nr, pfad in enumerate(kandidaten, 1):
        start += E.pause_abwarten()                       # Schritt 486: ❚❚ Pause zählt nicht zur Restzeit
        if abbruch and abbruch():
            ft_ausgabe.zeile(_fehler_text_d("abgebrochen"), stufe="warnung")
            LETZTE_DUPLIKAT_SUCHE = None
            return None
        try:
            groesse = os.path.getsize(pfad)
            inhalt = db.inhalt_md5(pfad)                  # Schritt 447: ohne die Schreibzeit der Tags
        except OSError:
            continue
        nach_inhalt[(os.path.dirname(pfad) if not ueber_ordner else "", groesse, inhalt)].append(pfad)
        fertig_bytes += groesse
        text = _fehler_text_d("fortschritt", nr=z(nr), gesamt=z(len(kandidaten)))
        if nr < len(kandidaten) and gesamt_bytes:
            text += " · " + ft_zahlen.restzeit_text(uhr.schaetze(time.time() - start, fertig_bytes, gesamt_bytes))
        if nr < len(kandidaten) and time.time() - letzte >= 0.5:
            letzte = time.time()
            ft_ausgabe.zeile(text, art="aufgabe", was="duplikate", teil="vergleichen", nr=nr, gesamt=len(kandidaten))
    if kandidaten:                       # Code-Review 386: Schlusszeile auch, wenn die letzte Datei nicht lesbar war
        ft_ausgabe.zeile(_fehler_text_d("fortschritt", nr=z(len(kandidaten)), gesamt=z(len(kandidaten))), art="aufgabe",
                         was="duplikate", teil="vergleichen", nr=len(kandidaten), gesamt=len(kandidaten))
    zeilen, gruppen, frei = [], 0, 0
    for (_, groesse, _), liste in sorted(nach_inhalt.items(), key=lambda kv: min(kv[1]).lower()):
        if len(liste) < 2:
            continue
        liste.sort(key=_behalten_reihenfolge)
        behalten, rest = liste[0], liste[1:]
        gruppen += 1
        frei += groesse * len(rest)
        for p in rest:
            zeilen.append(_duplikat_zeile(wurzel, p, behalten, "suche"))
    db.schreibe(os.path.join(db.ablage(wurzel), DUPLIKATE_DATEI), zeilen, DUPLIKATE_FELDER)
    LETZTE_DUPLIKAT_SUCHE = {"gruppen": gruppen, "dateien": len(zeilen), "bytes": frei, "ueber_ordner": ueber_ordner,
                             "gesucht": gesucht, "nur_online": online}
    ft_ausgabe.zeile(_fehler_text_d("ergebnis", anzahl=len(zeilen), gruppen=z(gruppen), gesucht=z(gesucht),
                                    groesse=foto_backups.groesse_text(frei)), art="ergebnis")
    for zl in zeilen[:200]:
        ft_ausgabe.zeile(f"  {os.path.relpath(os.path.join(zl['Ordner'], zl['Datei']), wurzel)}  =  {zl['Original']}")
    if len(zeilen) > 200:
        ft_ausgabe.zeile(_fehler_text_d("weitere", anzahl=z(len(zeilen) - 200)))
    if online:
        ft_ausgabe.zeile(_fehler_text_d("nur_online", anzahl=online), stufe="warnung")
    return LETZTE_DUPLIKAT_SUCHE


def _duplikat_zeile(wurzel, pfad, behalten, herkunft):
    """Eine Zeile von Duplikate.csv: pfad ist doppelt, behalten bleibt (Pfad relativ zum Bilderordner)."""
    rel = os.path.relpath(behalten, wurzel)
    return {"Ordner": os.path.dirname(pfad), "Datei": os.path.basename(pfad), "Original": rel,
            "Grund": f"Duplikat: identisch mit {rel}", "Art": "duplikat", "Herkunft": herkunft}


def duplikate_uebernehmen(wurzel, paare):
    """Schritt 501 (Nutzer 20.12.2026: „Sollte das nicht sofort auf ‚Nacharbeiten‘ springen?“): die gleichen Dateien,
    die „Ordner prüfen“ gefunden hat (Paare (Datei, die Datei, die bleibt) - über alle Ordner, ohne Schreibzeit wie
    „Duplikate suchen … über Ordner hinweg“), als Duplikate.csv übernehmen - ohne zweite Suche. Paare, bei denen eine
    der beiden Dateien inzwischen fehlt, fallen weg. Gelöscht wird weiter nur nach erneutem Vergleich
    (papierkorb_eintraege). Rückgabe: Anzahl der übernommenen Duplikate. Löscht nichts."""
    wurzel = os.path.abspath(wurzel)
    zeilen, gesehen = [], set()
    for p, behalten in paare:
        k = schluessel(p)
        if k in gesehen or k == schluessel(behalten) or not (os.path.isfile(p) and os.path.isfile(behalten)):
            continue
        gesehen.add(k)
        zeilen.append(_duplikat_zeile(wurzel, os.path.abspath(p), os.path.abspath(behalten), "pruefen"))
    db.schreibe(os.path.join(db.ablage(wurzel), DUPLIKATE_DATEI), zeilen, DUPLIKATE_FELDER)
    return len(zeilen)


def duplikate_herkunft(wurzel):
    """Schritt 501: woher die Duplikat-Liste stammt - „pruefen“, „suche“ oder None (keine Liste)."""
    pfad = os.path.join(db.ablage(wurzel, anlegen=False), DUPLIKATE_DATEI)
    if not os.path.isfile(pfad):
        return None
    zeilen = lies_csv(pfad)
    return "pruefen" if zeilen and zeilen[0].get("Herkunft") == "pruefen" else "suche"


def _fehler_text_d(*pfad, **werte):
    """Texte der Duplikat-Suche (Abschnitt „duplikate“ in nacharbeiten.json)."""
    return ft_sprache.text("nacharbeiten", "duplikate", *pfad, **werte)


def getauscht(eintraege):
    """Schritt 528 (Nutzer 28.12.2026: „Wenn ich lieber ‚Urlaub_IMG_2041.jpg‘ behalten will?“): dieselben Paare mit
    vertauschten Rollen - das Original kommt weg, das Duplikat bleibt. Ein Original mit mehreren Duplikaten nur einmal.
    Damit gelten Prüfung vor dem Löschen, Protokoll und Papierkorb unverändert (papierkorb_eintraege)."""
    erg, gesehen = [], set()
    for e in eintraege:
        o = e.get("original")
        if e.get("art") not in PAAR_ARTEN or not o or schluessel(o) in gesehen:
            continue
        gesehen.add(schluessel(o))
        o = os.path.normpath(o)
        erg.append({"gruppe": e["art"], "art": e["art"], "ordner": os.path.dirname(o), "datei": os.path.basename(o),
                    "pfad": o, "original": e["pfad"], "herkunft": e.get("herkunft", "")})
    return erg


def duplikate_umhaengen(wurzel, behalten, erledigt):
    """Schritt 528: nach getauschtem Löschen Duplikate.csv nachziehen. behalten["original"]: {Schlüssel des
    Originals: Datei, die bleibt}, behalten["dateien"]: Schlüssel aller bewusst behaltenen Dateien - sie fallen aus der
    Liste. Weitere Duplikate desselben Originals gelten jetzt als Duplikat der behaltenen Datei - sonst verschwänden sie
    bis zur nächsten Prüfung."""
    weg = {schluessel(p) for p in erledigt}
    neu_fuer = {k: v for k, v in behalten["original"].items() if k in weg}
    if not neu_fuer:
        return
    ablage = db.ablage(wurzel, anlegen=False)
    # Schritt 530: dieselbe Umstellung in der Liste „gleiches Bild“ - ob die neue Fassung alles enthält, ist offen
    zeilen, geaendert = [], False
    for z in lies_csv(os.path.join(ablage, AEHNLICH_DATEI)):
        if not z.get("Ordner") or not z.get("Datei") or not z.get("Original"):
            continue
        o = schluessel(os.path.join(os.path.abspath(wurzel), z["Original"]))
        if o in neu_fuer:
            geaendert = True
            if schluessel(os.path.join(z["Ordner"], z["Datei"])) in behalten["dateien"]:
                continue
            z = dict(z, Original=os.path.relpath(neu_fuer[o], os.path.abspath(wurzel)), Vollstaendig="nein")
        zeilen.append(z)
    if geaendert:
        try:
            db.schreibe(os.path.join(ablage, AEHNLICH_DATEI), zeilen, AEHNLICH_FELDER)
        except OSError:
            pass
    if behalten.get("art") == "aehnlich":
        return
    pfad = os.path.join(ablage, DUPLIKATE_DATEI)
    zeilen = []
    for z in lies_csv(pfad):
        if not z.get("Ordner") or not z.get("Datei") or not z.get("Original"):
            continue
        datei = os.path.join(z["Ordner"], z["Datei"])
        o = schluessel(os.path.join(os.path.abspath(wurzel), z["Original"]))
        if o in neu_fuer:
            if schluessel(datei) in behalten["dateien"]:
                continue
            z = _duplikat_zeile(os.path.abspath(wurzel), datei, neu_fuer[o], z.get("Herkunft") or "suche")
        zeilen.append(z)
    try:
        db.schreibe(pfad, zeilen, DUPLIKATE_FELDER)
    except OSError:
        pass                            # Liste gerade offen - die Einträge ohne Original fallen beim Einlesen weg


def _duplikat_eintraege(wurzel, ablage):
    """Einträge aus Duplikate.csv - nur solange die Datei UND ihr Gegenstück noch da sind (sonst ist es kein Duplikat
    mehr: wer das Gegenstück löscht, behält die Kopie als einzige Fassung)."""
    erg = []
    for z in lies_csv(os.path.join(ablage, DUPLIKATE_DATEI)):
        if not z.get("Ordner") or not z.get("Datei") or not z.get("Original"):
            continue
        original = os.path.join(os.path.abspath(wurzel), z["Original"])
        if not os.path.isfile(original):
            continue
        erg.append({"gruppe": "duplikat", "art": "duplikat", "ordner": z["Ordner"], "datei": z["Datei"],
                    "pfad": os.path.join(z["Ordner"], z["Datei"]), "grund": z.get("Grund", ""), "original": original,
                    # Schritt 465: eigene Erklärung je Herkunft; Schritt 501: auch aus „Ordner prüfen“
                    "herkunft": "pruefen" if z.get("Herkunft") == "pruefen" else "suche"})
    return erg


# ---------------------------------------------------------------------------------------------------------------
# Schritt 530 (Nutzer 28.12.2026: „was machen wir mit den 144 Fotos?“): gleiches Bild, andere Tags oder Angaben
# ---------------------------------------------------------------------------------------------------------------
# Was beim Löschen verloren ginge: je Bereich die Felder (ohne Gruppe). „aufnahme“: ein Messenger-Bild hat keine Kameradaten.
# Schritt 540 (Code-Prüfung): Drehung, Windows-Felder, Höhe, Farbmarkierung, Alternativtext, Belichtung und Farbprofil fehlten -
# ein Foto, das nur dort mehr enthielt, galt als überflüssig.
ANGABEN_FELDER = {
    "datum": ("DateTimeOriginal", "CreateDate", "SubSecTimeOriginal", "OffsetTimeOriginal"),
    "tags": ("Subject", "Keywords", "XPKeywords"),
    "zweige": ("TagsList", "HierarchicalSubject", "LastKeywordXMP", "CatalogSets"),
    "beschreibung": ("Description", "Caption-Abstract", "ImageDescription", "UserComment", "Title", "ObjectName", "Headline",
                     "XPTitle", "XPSubject", "XPComment", "AltTextAccessibility", "ExtDescrAccessibility"),
    "gps": ("GPSLatitude", "GPSLongitude", "GPSLatitudeRef", "GPSLongitudeRef", "GPSAltitude", "GPSImgDirection",
            "GPSDateStamp", "GPSTimeStamp"),
    "ort": ("City", "State", "Country", "Province-State", "Country-PrimaryLocationName", "Sub-location", "Location"),
    "personen": ("RegionName", "RegionPersonDisplayName", "PersonInImage"),
    "bewertung": ("Rating", "RatingPercent", "Label", "ColorLabel", "PickLabel"),
    "aufnahme": ("Make", "Model", "LensModel", "ExposureTime", "FNumber", "ISO", "FocalLength", "Artist", "Creator", "Copyright",
                 "Rights"),
    "farbprofil": ("ProfileDescription",),
    "drehung": ("Orientation",),                             # steht immer da (fehlt = 1): nur gleich gedreht ist „enthalten“
    "warnung": ("Warning",),                                 # beschädigte Angaben: vielleicht nicht alles gelesen
}
ANGABEN_PAKET = 50                                           # Schritt 540: so viele Paare je ExifTool-Aufruf vor dem Löschen
_ANGABEN_BEREICH = {feld: bereich for bereich, felder in ANGABEN_FELDER.items() for feld in felder}


def angaben_lesen(pfade, abbruch=None):
    """Tags und Angaben dieser Fotos -> {Schlüssel: {Bereich: Menge der Werte}}. Was ExifTool nicht lesen konnte, fehlt."""
    erg, pfade = {}, list(dict.fromkeys(pfade))
    for i in range(0, len(pfade), 200):
        r = ft_exiftool.run_exiftool(["-fast", "-j", "-n", "-G1", "-a", "-s", "-q", "-q", "-Error", ft_exiftool.IPTC_ANGABE]
                                     + ["-" + f for f in _ANGABEN_BEREICH]
                                     + pfade[i:i + 200], abbruch=abbruch)
        try:
            liste = ft_exiftool.json_laden(r.stdout or "[]")
        except ValueError:
            continue
        for m in liste:
            je = {b: set() for b in ANGABEN_FELDER}
            if "ExifTool:Error" in m:                        # nicht lesbar
                continue
            for k, v in m.items():
                gruppe, _, feld = k.rpartition(":")
                if feld not in _ANGABEN_BEREICH or gruppe in ("Composite", "IFD1"):          # IFD1: die kleine Vorschau
                    continue
                bereich = _ANGABEN_BEREICH[feld]
                if feld == "XPKeywords":
                    v = str(v).split(";")
                for w in v if isinstance(v, list) else [v]:
                    w = " ".join(str(w).split()).lower().replace("|", "/")
                    if feld in ("DateTimeOriginal", "CreateDate"):
                        w = w[:19]                           # XMP hängt Bruchteile und Zeitzone an
                    if w and not (w == "0" and bereich in ("bewertung", "drehung")) and not (bereich == "warnung"
                                                                                                  and w.startswith("[minor]")):
                        je[bereich].add(w)
            je["drehung"] = je["drehung"] or {"1"}
            erg[schluessel(m["SourceFile"])] = je
    return erg


def enthaelt_alles(bleibt, weg):
    """Hat das Foto, das bleibt, jede Angabe des anderen? Im Zweifel (nicht lesbar) nein."""
    return bool(bleibt) and bool(weg) and all(weg[b] <= bleibt[b] for b in ANGABEN_FELDER)


def aehnlich_ordnen(paare, angaben):
    """Je Gruppe gleicher Bilder die Fassung mit den meisten Angaben behalten statt der mit dem kürzeren Namen.
    paare [(Datei, bleibt)] -> ([(Datei, bleibt)], [Dateien, deren Gegenstück alles enthält])."""
    gruppen = defaultdict(list)
    for p, bleibt in paare:
        gruppen[bleibt].append(p)
    neu, voll = [], []
    for bleibt, andere in gruppen.items():
        alle = [bleibt] + andere
        a = {p: angaben.get(schluessel(p)) for p in alle}
        if all(a.values()):
            zaehlt = lambda p: [w for b, w in a[p].items() if b != "warnung"]
            bleibt = min(alle, key=lambda p: (-sum(enthaelt_alles(a[p], a[q]) for q in alle),
                                              -sum(bool(w) for w in zaehlt(p)), -sum(len(w) for w in zaehlt(p)),
                                              _behalten_reihenfolge(p)))
        for p in alle:
            if p != bleibt:
                neu.append((p, bleibt))
                if enthaelt_alles(a[bleibt], a[p]):
                    voll.append(p)
    return sorted(neu), sorted(voll)


def bild_gleich(a, b):
    """Dasselbe JPEG-Bild? Verglichen wird nur der Bildteil - Tags und andere Angaben dürfen verschieden sein."""
    def teil(pfad):
        ab = db.jpeg_bilddaten_ab(pfad) if pfad.lower().endswith(db.JPEG_ENDUNGEN) else None
        if not ab:
            return None
        with open(pfad, "rb") as f:
            f.seek(ab)
            h = hashlib.md5()
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        return h.digest()
    try:
        erste = teil(a)
        return erste is not None and erste == teil(b)
    except OSError:
        return False


def aehnlich_uebernehmen(wurzel, paare, vollstaendig=()):
    """Funde von „Ordner prüfen“ als Gleiches_Bild.csv für „Nacharbeiten“ - Rückgabe: Anzahl. Löscht nichts."""
    wurzel, voll, zeilen = os.path.abspath(wurzel), {schluessel(p) for p in vollstaendig}, []
    for p, bleibt in paare:
        if schluessel(p) != schluessel(bleibt) and os.path.isfile(p) and os.path.isfile(bleibt):
            p = os.path.abspath(p)
            zeilen.append({"Ordner": os.path.dirname(p), "Datei": os.path.basename(p),
                           "Original": os.path.relpath(os.path.abspath(bleibt), wurzel),
                           "Vollstaendig": "ja" if schluessel(p) in voll else "nein", "Art": "aehnlich"})
    db.schreibe(os.path.join(db.ablage(wurzel), AEHNLICH_DATEI), zeilen, AEHNLICH_FELDER)
    return len(zeilen)


def _aehnlich_eintraege(wurzel, ablage):
    """Einträge aus Gleiches_Bild.csv, solange beide Fotos noch da sind."""
    erg = []
    for z in lies_csv(os.path.join(ablage, AEHNLICH_DATEI)):
        if not z.get("Ordner") or not z.get("Datei") or not z.get("Original"):
            continue
        original = os.path.normpath(os.path.join(os.path.abspath(wurzel), z["Original"]))
        if os.path.isfile(original):
            erg.append({"gruppe": "aehnlich", "art": "aehnlich", "ordner": z["Ordner"], "datei": z["Datei"],
                        "pfad": os.path.join(z["Ordner"], z["Datei"]), "grund": "", "original": original,
                        "vollstaendig": z.get("Vollstaendig") == "ja", "herkunft": "pruefen"})
    return erg


def offene_paare(wurzel):
    """Schritt 529: was von den Funden aus „Ordner prüfen“ noch offen ist (beide Dateien da, nicht abgehakt), für die
    Zahlen dort -> {"gleich": [(Datei, bleibt)] oder None (keine Liste aus der Prüfung), "aehnlich": …, "vollstaendig": […],
    "geprueft": Schlüssel der abgehakten Dateien, "abgehakt": [Schlüssel der abgehakten in diesen Listen]}."""
    ablage, geprueft = db.ablage(wurzel, anlegen=False), lade_geprueft(wurzel)

    def offen(eintraege):
        return [e for e in eintraege if schluessel(e["pfad"]) not in geprueft and os.path.isfile(e["pfad"])]
    dup, aehn = os.path.join(ablage, DUPLIKATE_DATEI), os.path.join(ablage, AEHNLICH_DATEI)
    aus_pruefung = os.path.isfile(dup) and all(z.get("Herkunft") == "pruefen" for z in lies_csv(dup))
    d_alle, a_alle = _duplikat_eintraege(wurzel, ablage) if aus_pruefung else [], _aehnlich_eintraege(wurzel, ablage)
    ae = offen(a_alle)
    paar = lambda e: (e["pfad"], os.path.normpath(e["original"]))
    return {"gleich": [paar(e) for e in offen(d_alle)] if aus_pruefung else None,
            "abgehakt": [schluessel(e["pfad"]) for e in d_alle + a_alle if schluessel(e["pfad"]) in geprueft],
            "aehnlich": [paar(e) for e in ae] if os.path.isfile(aehn) else None,
            "vollstaendig": [e["pfad"] for e in ae if e["vollstaendig"]], "geprueft": geprueft}
