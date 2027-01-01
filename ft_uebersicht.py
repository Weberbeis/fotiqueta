"""Fotiqueta: Lauf-Übersicht (Schritt 328) - gut lesbare Zusammenfassung eines Tagging-Laufs.

Nutzer 13.12.2026: „am Ende von einem Lauf eine gut lesbare Übersicht, welche Tags in den Fotos geschrieben wurden –
eine Vorher/Nachher-Spaltenansicht“, dazu „am Anfang die Problemfotos und eine kurze Zusammenfassung über alle Bilder“
und die Beschreibung vorher/nachher.

Quelle ist der CSV-Bericht des Laufs (_Tagging_Auswertung_….csv / _Tagging_Vergleich_….csv) - er enthält je Foto den
Stand vorher und nachher. Daraus entstehen
  - die Daten für das Fenster „Lauf-Übersicht“ (gui_uebersicht, mit Vorschau und „Im Tag-Editor öffnen“) und
  - eine eigenständige HTML-Datei neben dem Bericht (gleicher Name, Endung .html) zum Aufheben, Drucken oder als PDF.
Eine Datei je Lauf, im Ordner, in dem der Lauf gestartet wurde (dort liegt auch der CSV-Bericht); innen nach
Unterordnern gegliedert.

Sicherheit: Tags und Beschreibungen können aus fremden Fotos stammen - in der HTML-Datei wird ALLES maskiert, sie
enthält kein JavaScript und verbietet es zusätzlich per Content-Security-Policy. Links auf Fotos sind relativ zur
HTML-Datei (bleiben gültig, wenn der Ordner umzieht oder das NAS anders verbunden ist).

Nur Logik, kein Fenster - ohne Oberfläche testbar. Texte: sprachen\\<kürzel>\\uebersicht.json. CSV-Werte (Status,
Spaltennamen) bleiben fest deutsch (Regel 8).
"""
import os
import re
import csv
import html
import base64
import io
from collections import Counter
from datetime import datetime
from urllib.parse import quote

import ft_sprache
import ft_zahlen
import ft_bildpruefung
import ft_ordnerangaben                 # Schritt 425: ordner_angaben_nachgetragen
import ft_problemfotos


def _ue_text(*pfad, **werte):
    """Texte der Lauf-Übersicht (sprachen\\<kürzel>\\uebersicht.json)."""
    return ft_sprache.text("uebersicht", *pfad, **werte)


# Berichte und Übersichten eines Laufs: gleicher Name, nur die Endung unterscheidet sich
LAUF_BERICHT = re.compile(r"_?Tagging_(Auswertung|Vergleich)_(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)(.*)\.csv", re.IGNORECASE)
LAUF_UEBERSICHT = re.compile(r"_?Tagging_(Auswertung|Vergleich)_(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)(.*)\.html",
                             re.IGNORECASE)
UNVERAENDERT_BESCHR = "(unverändert)"         # so steht es im Bericht, wenn die Beschreibung blieb
# Vorschaubilder in der HTML-Datei (nur auf Wunsch): längste Kante und JPEG-Qualität
VORSCHAU_KANTE = 240
VORSCHAU_QUALITAET = 70
# Anzeige-Reihenfolge der Arten (Filter im Fenster, Zählung in der Zusammenfassung)
ARTEN = ("geaendert", "vorschlag", "unveraendert", "uebersprungen", "fehler", "analyse")


# ---------------------------------------------------------------------------------------------------------------
# Dateien
# ---------------------------------------------------------------------------------------------------------------
def uebersicht_pfad(csv_pfad):
    """Pfad der HTML-Übersicht zu einem CSV-Bericht (gleicher Name, Endung .html)."""
    return os.path.splitext(csv_pfad)[0] + ".html"


def laeufe_im_ordner(ordner):
    """CSV-Berichte von Läufen in diesem Ordner (nicht in Unterordnern), neuester zuerst: [(Zeit 'JJJJ-MM-TT_hh-mm-ss',
    Art, Pfad)]."""
    try:
        namen = os.listdir(ordner)
    except OSError:
        return []
    laeufe = []
    for d in namen:
        m = LAUF_BERICHT.fullmatch(d)
        if m and os.path.isfile(os.path.join(ordner, d)):
            laeufe.append((m.group(2), m.group(1).capitalize(), os.path.join(ordner, d)))
    laeufe.sort(key=lambda x: (x[0], x[2]), reverse=True)
    return laeufe


def neuester_lauf(ordner):
    laeufe = laeufe_im_ordner(ordner)
    return laeufe[0][2] if laeufe else None


def lies_bericht(csv_pfad):
    """Zeilen eines CSV-Berichts (ohne den Formel-Schutz, wie geschrieben). Trenner ; (ältere Berichte auch ,)."""
    with open(csv_pfad, encoding="utf-8-sig", errors="replace", newline="") as f:
        kopf = f.readline()
        f.seek(0)
        leser = csv.DictReader(f, delimiter=";" if kopf.count(";") >= kopf.count(",") else ",")
        if leser.fieldnames:
            leser.fieldnames = [ft_zahlen.csv_text_zurueck(s) if isinstance(s, str) else s for s in leser.fieldnames]
        return list(ft_zahlen.csv_zeilen(leser))


# ---------------------------------------------------------------------------------------------------------------
# Auswertung
# ---------------------------------------------------------------------------------------------------------------
def _liste(text):
    return [t.strip() for t in (text or "").split(",") if t.strip()]


def _ohne_doppelte(tags):
    gesehen, aus = set(), []
    for t in tags:
        if t.lower() not in gesehen:
            gesehen.add(t.lower())
            aus.append(t)
    return aus


def status_kurz(status):
    """„Übersprungen (…)“ → „Übersprungen“, „Fehler KI: …“ → „Fehler KI“ (wie die Zählung am Laufende)."""
    return (status or "").split(":")[0].split(" (")[0].strip()


def art_von(status):
    kurz = status_kurz(status)
    if kurz == "Aktualisiert":
        return "geaendert"
    if kurz == "Vergleich":
        return "vorschlag"
    if kurz == "Unverändert":
        return "unveraendert"
    if kurz.startswith("Fehler"):
        return "fehler"
    if kurz in ("Vorhanden", "Leer"):
        return "analyse"
    return "uebersprungen"


def status_text(status):
    """Status eines Fotos in der Programmsprache - Gründe übersprungener Fotos ebenfalls übersetzt."""
    status = status or ""
    m = re.fullmatch(r"Übersprungen \((.*)\)", status, re.S)
    if m:
        bekannt = ft_sprache.eintrag("uebersicht", "uebersprungen_gruende") or {}
        if isinstance(bekannt, dict) and isinstance(bekannt.get(m.group(1)), str):
            return _ue_text("uebersprungen_mit", grund=bekannt[m.group(1)])
        return ft_bildpruefung.grund_anzeige(status)
    if status.startswith("Fehler"):
        return ft_bildpruefung.grund_anzeige(status)
    return ft_sprache.text("kern", "status", status_kurz(status), ersatz=status)


def foto_eintrag(zeile, wurzel):
    """Ein Foto des Berichts: Tags/Beschreibung vorher und nachher, was dazukam, was wegfiel, Problemgrund."""
    status = (zeile.get("Status") or "").strip()
    art = art_von(status)
    ordner_rel = (zeile.get("Ordner") or ".").strip() or "."
    datei = zeile.get("Dateiname") or ""
    rel = datei if ordner_rel == "." else os.path.join(ordner_rel, datei)
    # Schritt 375 (externe Prüfung, K1): der Bericht liegt im Fotoordner und kann von Fremden stammen - nie dem Feld
    # „Vollstaendiger_Pfad“ trauen; nur ein Foto INNERHALB des Ordners (wie Schritt 255), sonst kein Pfad (kein Öffnen,
    # keine Vorschau, kein Link, kein Kontakt zu fremden Servern)
    pfad = ft_problemfotos.foto_im_ordner(wurzel, rel) or ""
    vorher = _ohne_doppelte(_liste(zeile.get("Vorher_Tags_und_Personen")))
    beschr_vorher = (zeile.get("Vorher_Beschreibung") or "").strip()
    neu, weg = [], []
    nachher, beschr_nachher = list(vorher), beschr_vorher
    # Schritt 425 (Code-Durchsicht): übersprungene/ausgelassene Fotos, die der Lauf mit den Ordner-Angaben ergänzt hat
    # (Schritte 360/424), standen hier als unverändert - Album und feste Tags fehlten unter „Nachher“
    nachgetragen = ft_ordnerangaben.ordner_angaben_nachgetragen(zeile)
    if art in ("geaendert", "vorschlag", "unveraendert") or nachgetragen:
        gesamt = _ohne_doppelte(_liste(zeile.get("Gesamte_Bereinigte_Tags")))
        vorher_klein = {t.lower() for t in vorher}
        # entfernt: was der Lauf ausdrücklich herausnahm (alte KI-Tags, nicht mehr gültige feste Tags) - Personen und
        # TagsList-Blätter aus „vorher“ bleiben so stehen, wie sie waren
        weg_klein = {t.lower() for t in _liste(zeile.get("KI_Tags_entfernt"))}
        weg = [t for t in vorher if t.lower() in weg_klein]
        neu = [t for t in gesamt if t.lower() not in vorher_klein]
        nachher = [t for t in vorher if t.lower() not in weg_klein] + neu
        if art in ("geaendert", "vorschlag"):
            nb = (zeile.get("Neu_Beschreibung") or "").strip()
            if nb and nb != UNVERAENDERT_BESCHR:
                beschr_nachher = nb
    grund = ft_bildpruefung.grund_zum_ansehen(zeile)
    return {
        "rel": rel, "pfad": pfad, "ordner": ordner_rel, "datei": datei,
        "status": status, "status_anzeige": status_text(status), "art": art,
        "nachgetragen": _ue_text("nachgetragen") if nachgetragen else "",
        "vorher": vorher, "nachher": nachher, "neu": neu, "weg": weg,
        "beschr_vorher": beschr_vorher, "beschr_nachher": beschr_nachher,
        "beschr_geaendert": beschr_nachher != beschr_vorher,
        "orte_klein": {str(t).strip().lower() for t in (zeile.get("Ermittelter_Ort"), zeile.get("Ermitteltes_Bundesland"),
                                                        zeile.get("Ermitteltes_Land")) if t and str(t).strip()},
        "ort": ", ".join(t for t in (zeile.get("Ermittelter_Ort"), zeile.get("Ermitteltes_Bundesland"),
                                     zeile.get("Ermitteltes_Land")) if t),
        "modell": zeile.get("Modell") or "",
        "zeit": zeile.get("Zeitpunkt") or "",
        "problem": ft_bildpruefung.grund_anzeige(grund) if grund else "",
        "problem_gruppe": ft_problemfotos.gruppe_von(grund) if grund else "",
        "problem_stufe": ("fehler" if grund.startswith("Fehler") else "warnung") if grund else "",
    }


def lauf_aus_name(csv_pfad):
    """(Art 'Auswertung'/'Vergleich', Zeit 'JJJJ-MM-TT hh:mm:ss' oder '')."""
    m = LAUF_BERICHT.fullmatch(os.path.basename(csv_pfad))
    if not m:
        return "Auswertung", ""
    try:
        zeit = datetime.strptime(m.group(2), "%Y-%m-%d_%H-%M-%S").strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        zeit = ""
    return m.group(1).capitalize(), zeit


def auswerten(zeilen, csv_pfad):
    """Alles für Fenster und HTML: Fotos, Zahlen, häufigste neue Tags, Problemfotos."""
    wurzel = os.path.dirname(os.path.abspath(csv_pfad))
    art, zeit = lauf_aus_name(csv_pfad)
    fotos = [foto_eintrag(z, wurzel) for z in zeilen if z.get("Dateiname")]
    zeiten = sorted(f["zeit"] for f in fotos if f["zeit"])
    if zeiten:
        zeit = zeiten[0]
    arten = Counter(f["art"] for f in fotos)
    # Schritt 330 (Nutzer 13.12.2026: „die häufigsten Tags sind fast nur Orte … wenig aufschlussreich“): Ortstags (Ort,
    # Bundesland, Land des Fotos) getrennt von den Inhalts-Tags zählen
    tag_zaehler, ort_zaehler, schreibweise = Counter(), Counter(), {}
    for f in fotos:
        if f["art"] in ("geaendert", "vorschlag") or f["nachgetragen"]:
            for t in f["neu"]:
                schreibweise.setdefault(t.lower(), t)
                (ort_zaehler if t.lower() in f["orte_klein"] else tag_zaehler)[t.lower()] += 1

    def liste(zaehler):
        return [(schreibweise[k], n) for k, n in sorted(zaehler.items(), key=lambda x: (-x[1], x[0]))]
    return {
        "csv": os.path.abspath(csv_pfad), "wurzel": wurzel, "art": art, "zeit": zeit,
        "ende": zeiten[-1] if zeiten else "",
        "modelle": sorted({f["modell"] for f in fotos if f["modell"]}),
        "fotos": fotos, "arten": arten,
        "tags": liste(tag_zaehler),                   # Inhalt (ohne Ortstags)
        "orte": liste(ort_zaehler),
        "neue_tags": sum(len(f["neu"]) for f in fotos if f["art"] in ("geaendert", "vorschlag") or f["nachgetragen"]),
        "weg_tags": sum(len(f["weg"]) for f in fotos if f["art"] in ("geaendert", "vorschlag") or f["nachgetragen"]),
        "beschreibungen": sum(1 for f in fotos if f["art"] in ("geaendert", "vorschlag") and f["beschr_geaendert"]),
        "problemfotos": [f for f in fotos if f["problem"]],
    }


def lade_lauf(csv_pfad):
    return auswerten(lies_bericht(csv_pfad), csv_pfad)


def zeit_anzeige(zeit):
    """'2026-12-13 06:00:12' → Datum/Uhrzeit in der Schreibweise der Sprache."""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})[ _T](\d{2})[:-](\d{2})", zeit or "")
    return ft_sprache.datum_zeit(*m.groups()) if m else (zeit or "")


def dauer_text(daten):
    """Dauer des Laufs aus erstem und letztem Zeitpunkt („12 min“) - leer, wenn nicht bestimmbar."""
    try:
        a = datetime.strptime(daten["zeit"], "%Y-%m-%d %H:%M:%S")
        b = datetime.strptime(daten["ende"], "%Y-%m-%d %H:%M:%S")
    except (KeyError, ValueError):
        return ""
    return ft_zahlen.minuten_text(max(1, round((b - a).total_seconds() / 60))) if b > a else ""


def zusammenfassung_zeilen(daten):
    """Kurze Zusammenfassung über alle Bilder als [(Schlüssel, Bezeichnung, Wert)] - für Fenster und HTML gleich.
    Schlüssel: 'fotos', eine Art aus ARTEN, 'tags', 'beschreibungen', 'problemfotos', 'modell', 'dauer'."""
    z = ft_zahlen.zahl
    a = daten["arten"]
    zeilen = [("fotos", _ue_text("zf", "fotos"), z(len(daten["fotos"])))]
    for art in ARTEN:
        if a.get(art):
            zeilen.append((art, _ue_text("arten", art), z(a[art])))
    if daten["neue_tags"] or daten["weg_tags"]:
        zeilen.append(("tags", _ue_text("zf", "tags"), _ue_text("zf", "tags_wert", neu=z(daten["neue_tags"]),
                                                               weg=z(daten["weg_tags"]))))
    if daten["beschreibungen"]:
        zeilen.append(("beschreibungen", _ue_text("zf", "beschreibungen"), z(daten["beschreibungen"])))
    zeilen.append(("problemfotos", _ue_text("zf", "problemfotos"), z(len(daten["problemfotos"]))))
    if daten["modelle"]:
        zeilen.append(("modell", _ue_text("zf", "modell"), ", ".join(daten["modelle"])))
    dauer = dauer_text(daten)
    if dauer:
        zeilen.append(("dauer", _ue_text("zf", "dauer"), dauer))
    return zeilen


def nach_ordnern(fotos):
    """[(Ordner relativ, [Fotos])] - Fotos direkt im Lauf-Ordner zuerst, sonst alphabetisch."""
    gruppen = {}
    for f in fotos:
        gruppen.setdefault(f["ordner"], []).append(f)
    reihenfolge = sorted(gruppen, key=lambda o: ("" if o == "." else "1" + o.lower()))
    return [(o, sorted(gruppen[o], key=lambda f: f["datei"].lower())) for o in reihenfolge]


# ---------------------------------------------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------------------------------------------
_CSS = """
body{font-family:"Segoe UI",Arial,sans-serif;color:#1d2433;background:#f3f5f9;margin:0;font-size:14px}
.seite{max-width:1180px;margin:0 auto;padding:20px}
.kopf{background:#fff;border:1px solid #e2e6ee;border-radius:8px;padding:16px 20px;margin-bottom:16px}
h1{color:#1f4b8f;font-size:22px;margin:0 0 4px}
h2{color:#204b87;font-size:17px;margin:22px 0 8px}
h3{color:#204b87;font-size:15px;margin:18px 0 6px}
.klein{color:#667085;font-size:12px}
.karte{background:#fff;border:1px solid #e2e6ee;border-radius:8px;padding:12px 16px;margin-bottom:12px}
table{border-collapse:collapse;width:100%}
th{text-align:left;color:#667085;font-weight:600;font-size:12px;border-bottom:1px solid #e2e6ee;padding:6px 8px}
td{vertical-align:top;border-bottom:1px solid #eef1f6;padding:8px}
.zf td{border:0;padding:3px 12px 3px 0}
.zf td:first-child{color:#667085}
.chip{display:inline-block;border-radius:11px;padding:1px 9px;margin:2px 3px 2px 0;font-size:12.5px;
 background:#e7eefa;color:#204b87}
.chip.neu{background:#166534;color:#fff}
.chip.weg{background:#fde8e8;color:#c62828;text-decoration:line-through}
.zahl{font-size:11px;margin-left:5px;opacity:.8}
.beschr{color:#3b4659;font-size:13px;margin-top:6px}
.beschr.neu{color:#166534}
.status{font-size:12px;border-radius:10px;padding:1px 8px;white-space:nowrap}
.s-geaendert{background:#e7f6ec;color:#166534}.s-vorschlag{background:#e7eefa;color:#204b87}
.s-unveraendert{background:#f1f3f6;color:#667085}.s-uebersprungen{background:#fdf6d3;color:#1d2433}
.s-fehler{background:#fde8e8;color:#c62828}.s-analyse{background:#f1f3f6;color:#667085}
.problem{border-left:4px solid #d4a106}.problem.rot{border-left-color:#c62828}
a{color:#2a5ea8}
img.vs{max-width:160px;max-height:160px;border-radius:4px;display:block;margin-bottom:4px}
.foto{width:22%}.spalte{width:39%}
details summary{cursor:pointer;color:#204b87;font-weight:600;margin:8px 0}
@media print{body{background:#fff}.seite{padding:0}.karte,.kopf{border:0}details{display:block}}
"""


def _e(text):
    return html.escape(str(text or ""), quote=True)


def _a(link, inhalt):
    """Externe Prüfung 15.12.2026: Verweis nur mit Ziel - ohne (anderes Laufwerk, außerhalb) reiner Text statt
    href="" (lud die Seite neu). inhalt ist schon HTML."""
    return f'<a href="{_e(link)}">{inhalt}</a>' if link else inhalt


def _link(f, wurzel):
    """Relativer Link von der HTML-Datei (im Lauf-Ordner) zum Foto - gültig auch nach einem Umzug des Ordners."""
    if not f["pfad"]:                       # Schritt 375: kein geprüftes Foto im Ordner - kein Link
        return ""
    try:
        rel = os.path.relpath(f["pfad"], wurzel)
    except ValueError:                      # anderes Laufwerk
        return ""
    if rel.startswith(".."):
        return ""
    return "/".join(quote(teil) for teil in re.split(r"[\\/]+", rel) if teil)


def _chips(tags, klasse=""):
    if not tags:
        return '<span class="klein">–</span>'
    return "".join(f'<span class="chip {klasse}">{_e(t)}</span>' for t in tags)


def _nachher_chips(f):
    neu = {t.lower() for t in f["neu"]}
    teile = [f'<span class="chip{" neu" if t.lower() in neu else ""}">{_e(t)}</span>' for t in f["nachher"]]
    teile += [f'<span class="chip weg">{_e(t)}</span>' for t in f["weg"]]
    return "".join(teile) or '<span class="klein">–</span>'


def vorschau_daten(pfad, kante=VORSCHAU_KANTE):
    """Kleines Vorschaubild als data:-Adresse (JPEG) - oder '' (kein Pillow, kein Bild, Fehler)."""
    return vorschau_mit_grund(pfad, kante)[0]


def vorschau_mit_grund(pfad, kante=VORSCHAU_KANTE):
    """Schritt 566: (Vorschaubild, später noch einmal?). Kam nur gerade nichts von der Platte (gesperrt, Laufwerk weg, wenig Speicher),
    lohnt ein neuer Versuch; ein beschädigtes Foto ergibt dagegen nie ein Bild - Pillow meldet das ohne Fehlernummer."""
    try:
        from PIL import Image, ImageOps
        with Image.open(pfad) as roh:
            bild = ImageOps.exif_transpose(roh)
            bild.thumbnail((kante, kante))
            if bild.mode not in ("RGB", "L"):
                bild = bild.convert("RGB")
            puffer = io.BytesIO()
            bild.save(puffer, "JPEG", quality=VORSCHAU_QUALITAET)
        return "data:image/jpeg;base64," + base64.b64encode(puffer.getvalue()).decode("ascii"), False
    except Exception as e:
        return "", isinstance(e, MemoryError) or isinstance(e, OSError) and e.errno is not None


def _foto_zeile(f, wurzel, mit_vorschau):
    link = _link(f, wurzel)
    bild = ""
    if mit_vorschau:
        daten = vorschau_daten(f["pfad"])
        if daten:
            bild = _a(link, f'<img class="vs" src="{daten}" alt="">')
    klasse = ' class="problem rot"' if f["problem_stufe"] == "fehler" else ' class="problem"' if f["problem"] else ""
    status = f'<span class="status s-{f["art"]}">{_e(f["status_anzeige"])}</span>'
    problem = f'<div class="beschr">{_e(f["problem"])}</div>' if f["problem"] else ""
    ort = f'<div class="klein">{_e(_ue_text("ort", ort=f["ort"]))}</div>' if f["ort"] else ""
    nachgetragen = f'<div class="klein">{_e(f["nachgetragen"])}</div>' if f["nachgetragen"] else ""
    beschr_v = f'<div class="beschr">{_e(f["beschr_vorher"])}</div>' if f["beschr_vorher"] else ""
    if f["beschr_nachher"] and f["beschr_geaendert"]:
        beschr_n = f'<div class="beschr neu">{_e(f["beschr_nachher"])}</div>'
    elif f["beschr_nachher"]:
        beschr_n = f'<div class="beschr">{_e(f["beschr_nachher"])}</div>'
    else:
        beschr_n = ""
    return (f'<tr{klasse}><td class="foto">{bild}{_a(link, _e(f["datei"]))}<br>{status}{nachgetragen}{problem}{ort}</td>'
            f'<td class="spalte">{_chips(f["vorher"])}{beschr_v}</td>'
            f'<td class="spalte">{_nachher_chips(f)}{beschr_n}</td></tr>')


def html_text(daten, mit_vorschau=False, fortschritt=None):
    """Die ganze Übersicht als eigenständige HTML-Seite (ohne Skript, ohne Nachladen aus dem Internet).
    fortschritt(nr, gesamt): Rückmeldung beim Erzeugen der Vorschaubilder."""
    z = ft_zahlen.zahl
    wurzel = daten["wurzel"]
    vorschlag = daten["art"] == "Vergleich"
    titel = _ue_text("html", "titel", zeit=zeit_anzeige(daten["zeit"]))
    teile = [
        "<!DOCTYPE html>",
        f'<html lang="{_e(ft_sprache.SPRACHE)}"><head><meta charset="utf-8">',
        # kein Skript, keine fremden Adressen: nur eingebettete Stile und Bilder (data:) bzw. Fotos per Link
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; "
        "img-src data:\">",
        f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{_e(titel)}</title>',
        f"<style>{_CSS}</style></head><body><div class=\"seite\">",
        f'<div class="kopf"><h1>{_e(titel)}</h1>',
        f'<div class="klein">{_e(_ue_text("html", "ordner", ordner=wurzel))}</div>',
    ]
    if vorschlag:
        teile.append(f'<div class="klein">{_e(_ue_text("html", "vergleich_hinweis"))}</div>')
    teile.append("</div>")
    # 1) Zusammenfassung
    teile.append(f'<div class="karte"><h2>{_e(_ue_text("html", "zusammenfassung"))}</h2><table class="zf">')
    for _, name, wert in zusammenfassung_zeilen(daten):
        teile.append(f"<tr><td>{_e(name)}</td><td><b>{_e(wert)}</b></td></tr>")
    teile.append("</table>")
    if daten["tags"]:
        teile.append(f'<h3>{_e(_ue_text("html", "haeufigste", anzahl=len(daten["tags"])))}</h3><div>')
        teile += [f'<span class="chip">{_e(t)}<span class="zahl">{_e(z(n))}</span></span>'
                  for t, n in daten["tags"][:60]]
        teile.append("</div>")
        if len(daten["tags"]) > 60:
            teile.append(f'<details><summary>{_e(_ue_text("html", "alle_tags", anzahl=len(daten["tags"])))}'
                         "</summary><div>")
            teile += [f'<span class="chip">{_e(t)}<span class="zahl">{_e(z(n))}</span></span>'
                      for t, n in daten["tags"][60:]]
            teile.append("</div></details>")
    if daten.get("orte"):                                     # Schritt 330: Orte getrennt vom Inhalt
        teile.append(f'<h3>{_e(_ue_text("html", "orte", anzahl=len(daten["orte"])))}</h3><div>')
        teile += [f'<span class="chip">{_e(t)}<span class="zahl">{_e(z(n))}</span></span>' for t, n in daten["orte"][:40]]
        teile.append("</div>")
    teile.append("</div>")
    # 2) Problemfotos
    teile.append(f'<div class="karte"><h2>{_e(_ue_text("html", "problemfotos", anzahl=len(daten["problemfotos"])))}</h2>')
    if daten["problemfotos"]:
        teile.append("<table>")
        for f in sorted(daten["problemfotos"], key=lambda x: (x["problem_stufe"] != "fehler", x["rel"].lower())):
            farbe = "#c62828" if f["problem_stufe"] == "fehler" else "#1d2433"
            teile.append(f'<tr><td class="foto">{_a(_link(f, wurzel), _e(f["rel"]))}</td>'
                         f'<td style="color:{farbe}">{_e(f["problem"])}</td></tr>')
        teile.append("</table>")
    else:
        teile.append(f'<div class="klein">{_e(_ue_text("html", "keine_problemfotos"))}</div>')
    teile.append("</div>")
    # 3) Vorher/Nachher je Ordner
    gruppen = nach_ordnern(daten["fotos"])
    teile.append(f'<div class="karte"><h2>{_e(_ue_text("html", "je_foto"))}</h2>')
    if len(gruppen) > 1:
        teile.append('<div class="klein">' + " · ".join(
            f'<a href="#o{i}">{_e(_ue_text("html", "hauptordner") if o == "." else o)}</a> ({_e(z(len(fs)))})'
            for i, (o, fs) in enumerate(gruppen)) + "</div>")
    nr, gesamt = 0, len(daten["fotos"])
    kopf_nachher = _ue_text("html", "spalte_vorschlag" if vorschlag else "spalte_nachher")
    for i, (o, fs) in enumerate(gruppen):
        teile.append(f'<h3 id="o{i}">{_e(_ue_text("html", "hauptordner") if o == "." else o)}'
                     f' <span class="klein">({_e(z(len(fs)))})</span></h3>')
        teile.append(f'<table><tr><th>{_e(_ue_text("html", "spalte_foto"))}</th>'
                     f'<th>{_e(_ue_text("html", "spalte_vorher"))}</th><th>{_e(kopf_nachher)}</th></tr>')
        for f in fs:
            teile.append(_foto_zeile(f, wurzel, mit_vorschau))
            nr += 1
            if fortschritt and mit_vorschau:
                fortschritt(nr, gesamt)
        teile.append("</table>")
    teile.append("</div>")
    teile.append(f'<div class="klein">{_e(_ue_text("html", "fuss", bericht=os.path.basename(daten["csv"])))}</div>')
    teile.append("</div></body></html>")
    return "\n".join(teile)


def schreibe_html(daten, ziel=None, mit_vorschau=False, fortschritt=None):
    """HTML-Übersicht schreiben (Standard: neben dem CSV-Bericht). Sicher ersetzt (erst .tmp, dann umbenennen) -
    OneDrive/NAS-Sperren wie bei anderen Dateien. Gibt den Pfad zurück."""
    ziel = ziel or uebersicht_pfad(daten["csv"])
    text = html_text(daten, mit_vorschau=mit_vorschau, fortschritt=fortschritt)
    tmp = ziel + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    ft_zahlen.ersetze_sicher(tmp, ziel)
    return ziel


def uebersicht_nach_lauf(csv_pfad):
    """Am Laufende (Kern): HTML-Übersicht ohne Vorschaubilder neben den Bericht schreiben. Pfad oder None."""
    return schreibe_html(lade_lauf(csv_pfad))


# ---------------------------------------------------------------------------------------------------------------
# Aufräumen (Seite „Ordner bereinigen“ → „Rückgängig & Aufräumen“)
# ---------------------------------------------------------------------------------------------------------------
def plane_uebersichten_loeschen(wurzel, nur_aeltere=True):
    """Übersichten im Ordner und allen Unterordnern, die gelöscht werden sollen: [Pfad]. nur_aeltere: je Ordner bleibt
    die neueste. Liefert (zu_loeschen, bleiben)."""
    loeschen, bleiben = [], []
    for ordner, unterordner, dateien in os.walk(wurzel):
        unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))
                          and not ft_zahlen.ist_verknuepfung(os.path.join(ordner, u))]     # Schritt 504
        hier = sorted(((LAUF_UEBERSICHT.fullmatch(d).group(2), d) for d in dateien if LAUF_UEBERSICHT.fullmatch(d)),
                      reverse=True)
        for i, (_, d) in enumerate(hier):
            (bleiben if (nur_aeltere and i == 0) else loeschen).append(os.path.join(ordner, d))
    return sorted(loeschen), sorted(bleiben)


# ---------------------------------------------------------------------------------------------------------------
# Lauf über Nacht (Schritt 332): Rechner nach dem Lauf heruntergefahren → beim nächsten Start einmal nachfragen
# ---------------------------------------------------------------------------------------------------------------
NACHT_DATEI = "letzter_lauf_heruntergefahren.json"     # in %APPDATA%\Fotiqueta


def _nacht_pfad():
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Fotiqueta", NACHT_DATEI)


def _nacht_zusammenfassung(z):
    """Schritt 336: nur, was die Zusammenfassung am Laufende braucht - Texte und Zahlen, nichts anderes."""
    if not isinstance(z, dict):
        return None
    info = z.get("info") if isinstance(z.get("info"), dict) else {}
    # Schritt 425: „ergebnis_ganz“ (Schritt 405) mitnehmen - sonst hieß es morgens „Ergebnis: Verglichen: 10 Fotos“
    info = {str(k): v for k, v in info.items()
            if isinstance(v, (str, int)) and (not isinstance(v, bool) or k == "ergebnis_ganz")}
    modus = z.get("modus") if z.get("modus") in ("normal", "vergleich", "analyse") else "normal"
    return {"info": info, "modus": modus, "sicherung_an": bool(z.get("sicherung_an", True)),
            "dauer": str(z.get("dauer") or ""), "gestoppt": bool(z.get("gestoppt")),
            "ordner": str(z.get("ordner") or "")}


def merke_lauf_vor_herunterfahren(csv_pfad, ende=None, zusammenfassung=None):
    """Kurz vor dem geplanten Herunterfahren: welcher Lauf wann fertig wurde (Bericht + Zeit) und - Schritt 336 - die
    ganze Zusammenfassung am Laufende (Ergebnis, Sicherung, „Bitte ansehen“ …), damit der nächste Start sie so zeigen
    kann, wie sie sonst am Laufende kommt. Fehler sind egal - dann fragt der nächste Start eben nicht."""
    z = _nacht_zusammenfassung(zusammenfassung)
    if not csv_pfad and not z:
        return
    try:
        import json
        os.makedirs(os.path.dirname(_nacht_pfad()), exist_ok=True)
        with open(_nacht_pfad(), "w", encoding="utf-8") as f:
            json.dump({"csv": os.path.abspath(csv_pfad) if csv_pfad else "",
                       "ende": (ende or datetime.now()).strftime("%Y-%m-%d %H:%M:%S"),
                       "zusammenfassung": z}, f, ensure_ascii=False)
    except OSError:
        pass


def vergiss_lauf_vor_herunterfahren():
    """Herunterfahren abgebrochen (dann sitzt jemand davor und sieht die Zusammenfassung) - nicht mehr nachfragen."""
    try:
        os.remove(_nacht_pfad())
    except OSError:
        pass


def hole_lauf_nach_herunterfahren():
    """Beim Start: {"csv", "ende", "zusammenfassung"} des Laufs vor dem Herunterfahren - EINMALIG (die Merkdatei wird
    gelöscht); None, wenn es keinen gibt oder sie unlesbar ist. Schritt 336: mit Zusammenfassung auch ohne Bericht
    (CSV aus) - csv ist dann "" (fehlt der Bericht inzwischen, ebenfalls ""); ohne Zusammenfassung (Merkdatei einer
    älteren Fassung) nur mit vorhandenem Bericht."""
    pfad = _nacht_pfad()
    if not os.path.isfile(pfad):
        return None
    try:
        import json
        with open(pfad, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError, RecursionError):
        d = None
    vergiss_lauf_vor_herunterfahren()
    if not isinstance(d, dict):
        return None
    csv_pfad = d["csv"] if isinstance(d.get("csv"), str) and d["csv"] and os.path.isfile(d["csv"]) else ""
    z = _nacht_zusammenfassung(d.get("zusammenfassung"))
    if not csv_pfad and not z:
        return None
    try:
        datetime.strptime(str(d.get("ende")), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    if z and z["info"].get("csv") and not csv_pfad:
        z["info"].pop("csv")                     # Bericht inzwischen gelöscht: kein Knopf „Übersicht ansehen“
    return {"csv": csv_pfad, "ende": d["ende"], "zusammenfassung": z}


def wann_text(ende, jetzt=None):
    """„heute Nacht um 03:12“, „heute um 14:05“, „gestern um 23:40“, sonst „am 11.12.2026 um 22:10“ (je Sprache)."""
    e = datetime.strptime(ende, "%Y-%m-%d %H:%M:%S")
    jetzt = jetzt or datetime.now()
    uhr = e.strftime("%H:%M")
    tage = (jetzt.date() - e.date()).days
    if tage == 0:
        return _ue_text("nacht", "heute_nacht" if e.hour < 6 else "heute", uhr=uhr)
    if tage == 1:
        return _ue_text("nacht", "gestern", uhr=uhr)
    return _ue_text("nacht", "am", datum=ft_sprache.datum_zeit(e.strftime("%Y"), e.strftime("%m"), e.strftime("%d"),
                                                              e.strftime("%H"), e.strftime("%M")))
