"""Fotiqueta: Inhaltsverzeichnis (Schritt 333) - was steht JETZT in den Fotos eines Ordners?

Nutzer 13.12.2026: die HTML-Datei auch als „Inhaltsverzeichnis“ verwenden - „ich würde es gerne in allen Läufen
möglich machen“, aber sauber getrennt von der Lauf-Übersicht, „dass sich die Funktionen und Beschreibungen für den
Benutzer nicht überschneiden“. Trennung nach der Frage, die beantwortet wird:
  - Lauf-Übersicht (ft_uebersicht): „Was hat dieser Lauf gemacht?“ - eine Datei je Lauf, ein Protokoll (vorher → nachher).
  - Inhaltsverzeichnis (dieses Modul): „Was steht jetzt in meinen Fotos?“ - EINE Datei je Ordner
    (Fotiqueta_Inhaltsverzeichnis.html), wird bei jedem Erstellen ersetzt und ist dann wieder aktuell.

Quelle sind immer die Fotos selbst (nicht der CSV-Bericht): nur so stimmen Personen, Haustiere, Alben und Ort getrennt,
und nur so ist enthalten, was nach einem Lauf im Tag-Editor oder in den Problemfotos geändert wurde. Gelesen wird wie
im Tag-Editor (ft_tageditor.editor_lies_dateien: ExifTool in Paketen, abbrechbar).
Entsteht am Ende jedes Laufs (Einstellung INHALTSVERZEICHNIS_ERSTELLEN, auch bei „Nur analysieren“ und Vergleichsläufen
- es liest ja nur) und jederzeit im Tag-Editor (Knopf „Inhaltsverzeichnis …“, ohne neues Lesen).

Sicherheit wie bei der Lauf-Übersicht: alles maskiert, kein JavaScript (Content-Security-Policy), relative Links.
Nur Logik, kein Fenster. Texte: sprachen\\<kürzel>\\verzeichnis.json.
"""
import os
from collections import Counter
from datetime import datetime

import ft_einstellungen as E
import ft_sprache
import ft_zahlen
import ft_ausgabe
import ft_exiftool
import ft_tags
import ft_alben
import ft_tageditor
import ft_uebersicht


def _vz_text(*pfad, **werte):
    """Texte des Inhaltsverzeichnisses (sprachen\\<kürzel>\\verzeichnis.json)."""
    return ft_sprache.text("verzeichnis", *pfad, **werte)


VERZEICHNIS_DATEI = "Fotiqueta_Inhaltsverzeichnis.html"     # eine je Ordner, fester Name (wird ersetzt)
VERZEICHNIS_TAGS_OBEN = 60                                  # so viele häufigste Tags sofort, der Rest aufklappbar


def verzeichnis_pfad(ordner):
    return os.path.join(os.path.abspath(ordner), VERZEICHNIS_DATEI)


# ---------------------------------------------------------------------------------------------------------------
# Auswertung
# ---------------------------------------------------------------------------------------------------------------
def _haustiere_von(meta):
    """Tiernamen aus dem Haustier-Zweig („Haustiere/Luna“) - im Tag-Editor sind es normale Tags."""
    namen = []
    for feld, trenner in (("TagsList", "/"), ("HierarchicalSubject", "|")):
        for pfad in ft_tags.als_liste((meta or {}).get(feld)):
            teile = [t.strip() for t in str(pfad).split(trenner)]
            if ft_tags.ist_tiere_pfad(teile) and teile[-1].lower() not in {n.lower() for n in namen}:
                namen.append(teile[-1])
    return namen


def verzeichnis_eintrag(info, wurzel):
    """Ein Foto: Inhalts-Tags (ohne Personen, Haustiere, Alben, Ortsnamen), Personen, Haustiere, Alben, Ort,
    Beschreibung. info = ft_tageditor.editor_info(meta)."""
    pfad = os.path.normpath(info["pfad"])
    rel = os.path.relpath(pfad, wurzel) if os.path.splitdrive(pfad)[0].lower() == \
        os.path.splitdrive(os.path.abspath(wurzel))[0].lower() else os.path.basename(pfad)
    if rel.startswith(".."):
        rel = os.path.basename(pfad)
    ort = info.get("ort") or {}
    orte = [ort[k] for k in ("ort", "bundesland", "land") if ort.get(k)]
    haustiere = _haustiere_von(info.get("meta"))
    weg = {t.lower() for t in orte + haustiere + list(info.get("personen") or [])}
    inhalt = [t for t in info.get("tags") or [] if t.lower() not in weg]
    return {
        "pfad": pfad, "rel": rel, "ordner": os.path.dirname(rel) or ".", "datei": os.path.basename(pfad),
        "inhalt": inhalt, "personen": list(info.get("personen") or []), "haustiere": haustiere,
        "alben": list(info.get("alben") or []), "orte": orte, "ort": ", ".join(orte),
        "beschreibung": (info.get("beschreibung") or "").strip(),
    }


def verzeichnis_daten(infos, wurzel, zeit=None):
    """Alles für die HTML-Datei aus {pfad: editor_info}: Fotos, Zahlen, Häufigkeiten."""
    wurzel = os.path.abspath(wurzel)
    fotos = [verzeichnis_eintrag(i, wurzel) for i in infos.values()]
    zaehler = {k: Counter() for k in ("tags", "personen", "haustiere", "alben", "orte")}
    schreibweise = {}
    for f in fotos:
        for k, werte in (("tags", f["inhalt"]), ("personen", f["personen"]), ("haustiere", f["haustiere"]),
                         ("orte", f["orte"])):
            for w in {x.lower(): x for x in reversed(werte)}.values():   # extern 15.12.: „Hund“+„hund“ einmal
                schreibweise.setdefault((k, w.lower()), w)
                zaehler[k][w.lower()] += 1
        # Schritt 375 (externe Prüfung M5): wie das Fenster „Alben“ (ft_alben.alben_im_bestand) - Schreibweisen
        # zusammen, ein Foto im Unteralbum zählt auch beim übergeordneten Album
        im_foto = set()
        for a in f["alben"]:
            ebenen = ft_alben.album_ebenen(a)
            for i in range(1, len(ebenen) + 1):
                teil = "/".join(ebenen[:i])
                schreibweise.setdefault(("alben", teil.lower()), teil)
                if teil.lower() not in im_foto:
                    im_foto.add(teil.lower())
                    zaehler["alben"][teil.lower()] += 1

    def liste(k):
        namen = (lambda s: ft_alben.album_anzeige_lang(schreibweise[(k, s)])) if k == "alben" \
            else (lambda s: schreibweise[(k, s)])
        return [(namen(s), n, s) for s, n in sorted(zaehler[k].items(), key=lambda x: (-x[1], namen(x[0]).lower()))]
    return {
        "wurzel": wurzel, "zeit": zeit or datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "fotos": fotos,
        "tags": liste("tags"), "personen": liste("personen"), "haustiere": liste("haustiere"),
        "alben": sorted(liste("alben"), key=lambda x: x[0].lower()), "orte": liste("orte"),
        "ohne_tags": sorted((f for f in fotos if not f["inhalt"]), key=lambda f: f["rel"].lower()),
        "ohne_beschreibung": sum(1 for f in fotos if not f["beschreibung"]),
    }


def verzeichnis_zusammenfassung(daten):
    """[(Schlüssel, Bezeichnung, Wert)] - Personen, Haustiere, Alben, Orte nur, wenn es welche gibt."""
    z = ft_zahlen.zahl
    n = len(daten["fotos"])
    zeilen = [("fotos", _vz_text("zf", "fotos"), z(n)),
              ("mit_tags", _vz_text("zf", "mit_tags"), z(n - len(daten["ohne_tags"]))),
              ("ohne_tags", _vz_text("zf", "ohne_tags"), z(len(daten["ohne_tags"]))),
              ("ohne_beschreibung", _vz_text("zf", "ohne_beschreibung"), z(daten["ohne_beschreibung"])),
              ("tags", _vz_text("zf", "tags"), z(len(daten["tags"])))]
    for k in ("personen", "haustiere", "alben", "orte"):
        if daten[k]:
            zeilen.append((k, _vz_text("zf", k), z(len(daten[k]))))
    return zeilen


# ---------------------------------------------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------------------------------------------
_VZ_CSS = """
.zeile{color:#3b4659;font-size:12.5px;margin-top:4px}
.zeile b{color:#667085;font-weight:600}
.liste a{white-space:nowrap}
.spalte2{width:78%}
"""


def _vz_chips(eintraege, grenze=None):
    """Chips mit Anzahl: [(Name, Anzahl, Schlüssel)]."""
    e = ft_uebersicht._e
    return "".join(f'<span class="chip">{e(name)}<span class="zahl">{e(ft_zahlen.zahl(n))}</span></span>'
                   for name, n, _ in (eintraege[:grenze] if grenze else eintraege))


def _vz_foto_zeile(f, wurzel, mit_vorschau):
    e = ft_uebersicht._e
    link = ft_uebersicht._link(f, wurzel)
    bild = ""
    if mit_vorschau:
        daten = ft_uebersicht.vorschau_daten(f["pfad"])
        if daten:
            bild = ft_uebersicht._a(link, f'<img class="vs" src="{daten}" alt="">')
    teile = [ft_uebersicht._chips(f["inhalt"])]
    for k, werte in (("personen", f["personen"]), ("haustiere", f["haustiere"]),
                     ("alben", [ft_alben.album_anzeige_lang(a) for a in f["alben"]])):
        if werte:
            teile.append(f'<div class="zeile"><b>{e(_vz_text("zeile", k))}</b> {e(", ".join(werte))}</div>')
    if f["ort"]:
        teile.append(f'<div class="zeile"><b>{e(_vz_text("zeile", "ort"))}</b> {e(f["ort"])}</div>')
    if f["beschreibung"]:
        teile.append(f'<div class="beschr">{e(f["beschreibung"])}</div>')
    return (f'<tr><td class="foto">{bild}{ft_uebersicht._a(link, e(f["datei"]))}</td>'
            f'<td class="spalte2">{"".join(teile)}</td></tr>')


def _vz_link_liste(fotos, wurzel):
    e = ft_uebersicht._e
    return '<div class="liste">' + " · ".join(
        ft_uebersicht._a(ft_uebersicht._link(f, wurzel), e(f["rel"]))
        for f in sorted(fotos, key=lambda x: x["rel"].lower())) + "</div>"


def verzeichnis_html(daten, mit_vorschau=False, fortschritt=None):
    """Das Inhaltsverzeichnis als eigenständige HTML-Seite (ohne Skript, ohne Nachladen aus dem Internet)."""
    e, z = ft_uebersicht._e, ft_zahlen.zahl
    wurzel = daten["wurzel"]
    titel = _vz_text("titel", ordner=os.path.basename(wurzel.rstrip("\\/")) or wurzel)
    teile = [
        "<!DOCTYPE html>",
        f'<html lang="{e(ft_sprache.SPRACHE)}"><head><meta charset="utf-8">',
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; "
        "img-src data:\">",
        f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(titel)}</title>',
        f"<style>{ft_uebersicht._CSS}{_VZ_CSS}</style></head><body><div class=\"seite\">",
        f'<div class="kopf"><h1>{e(titel)}</h1>',
        f'<div class="klein">{e(_vz_text("ordner", ordner=wurzel))}</div>',
        f'<div class="klein">{e(_vz_text("stand", zeit=ft_uebersicht.zeit_anzeige(daten["zeit"])))}</div></div>',
    ]
    # 1) Zusammenfassung mit Alben, Personen, Haustieren, Orten und den häufigsten Tags
    teile.append(f'<div class="karte"><h2>{e(_vz_text("zusammenfassung"))}</h2><table class="zf">')
    for _, name, wert in verzeichnis_zusammenfassung(daten):
        teile.append(f"<tr><td>{e(name)}</td><td><b>{e(wert)}</b></td></tr>")
    teile.append("</table>")
    for k in ("alben", "personen", "haustiere", "orte"):
        if daten[k]:
            teile.append(f'<h3>{e(_vz_text("abschnitt", k, anzahl=z(len(daten[k]))))}</h3><div>'
                         f"{_vz_chips(daten[k])}</div>")
    if daten["tags"]:
        teile.append(f'<h3>{e(_vz_text("abschnitt", "tags", anzahl=z(len(daten["tags"]))))}</h3><div>'
                     f'{_vz_chips(daten["tags"], VERZEICHNIS_TAGS_OBEN)}</div>')
        if len(daten["tags"]) > VERZEICHNIS_TAGS_OBEN:
            teile.append(f'<details><summary>{e(_vz_text("abschnitt", "alle_tags", anzahl=z(len(daten["tags"]))))}'
                         f'</summary><div>{_vz_chips(daten["tags"][VERZEICHNIS_TAGS_OBEN:])}</div></details>')
    teile.append("</div>")
    # 2) Fotos je Album (aufklappbar) - das eigentliche „Verzeichnis“ der Alben
    if daten["alben"]:
        teile.append(f'<div class="karte"><h2>{e(_vz_text("alben_fotos"))}</h2>')
        for name, n, schl in daten["alben"]:
            fotos = [f for f in daten["fotos"] if ft_alben.ist_im_album(f["alben"], schl)]   # Schritt 375: samt Unteralben
            teile.append(f"<details><summary>{e(name)} ({e(z(n))})</summary>{_vz_link_liste(fotos, wurzel)}</details>")
        teile.append("</div>")
    # 3) Fotos ohne Tags
    teile.append(f'<div class="karte"><h2>{e(_vz_text("ohne_tags", anzahl=z(len(daten["ohne_tags"]))))}</h2>')
    if daten["ohne_tags"]:
        teile.append(_vz_link_liste(daten["ohne_tags"], wurzel))
    else:
        teile.append(f'<div class="klein">{e(_vz_text("alle_mit_tags"))}</div>')
    teile.append("</div>")
    # 4) je Ordner: jedes Foto mit Tags, Personen, Haustieren, Alben, Ort, Beschreibung
    gruppen = ft_uebersicht.nach_ordnern(daten["fotos"])
    teile.append(f'<div class="karte"><h2>{e(_vz_text("je_foto"))}</h2>')
    if len(gruppen) > 1:
        teile.append('<div class="klein">' + " · ".join(
            f'<a href="#o{i}">{e(_vz_text("hauptordner") if o == "." else o)}</a> ({e(z(len(fs)))})'
            for i, (o, fs) in enumerate(gruppen)) + "</div>")
    nr, gesamt = 0, len(daten["fotos"])
    for i, (o, fs) in enumerate(gruppen):
        teile.append(f'<h3 id="o{i}">{e(_vz_text("hauptordner") if o == "." else o)}'
                     f' <span class="klein">({e(z(len(fs)))})</span></h3>')
        teile.append(f'<table><tr><th>{e(_vz_text("spalte_foto"))}</th><th>{e(_vz_text("spalte_inhalt"))}</th></tr>')
        for f in fs:
            teile.append(_vz_foto_zeile(f, wurzel, mit_vorschau))
            nr += 1
            if fortschritt and mit_vorschau:
                fortschritt(nr, gesamt)
        teile.append("</table>")
    teile.append("</div>")
    teile.append(f'<div class="klein">{e(_vz_text("fuss"))}</div>')
    teile.append("</div></body></html>")
    return "\n".join(teile)


def verzeichnis_schreiben(daten, mit_vorschau=False, fortschritt=None):
    """Fotiqueta_Inhaltsverzeichnis.html in den Ordner schreiben (vorhandene ersetzen, sicher über .tmp)."""
    ziel = verzeichnis_pfad(daten["wurzel"])
    text = verzeichnis_html(daten, mit_vorschau=mit_vorschau, fortschritt=fortschritt)
    tmp = ziel + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    ft_zahlen.ersetze_sicher(tmp, ziel)
    return ziel


def verzeichnis_nach_lauf(pfade, wurzel, abbruch=None):
    """Am Laufende (Kern): die Fotos des Laufs frisch lesen und das Inhaltsverzeichnis ohne Vorschaubilder schreiben.
    Ein Fehler stört den Lauf nicht; nach einem Abbruch entsteht keins. Pfad oder None."""
    if not pfade or (abbruch and abbruch()):
        return None
    ft_ausgabe.zeile(_vz_text("lauf", "erstellt", anzahl=ft_zahlen.zahl(len(pfade))))
    try:
        infos = ft_tageditor.editor_lies_dateien(list(pfade), abbruch=abbruch)
        if not infos:                  # nichts lesbar (ExifTool lieferte nichts): ein vorhandenes nicht leer überschreiben
            ft_ausgabe.zeile(_vz_text("lauf", "nichts_gelesen"), stufe="warnung")
            return None
        pfad = verzeichnis_schreiben(verzeichnis_daten(infos, wurzel))
    except ft_exiftool.ExifToolAbgebrochen:
        return None
    except Exception as e:
        ft_ausgabe.zeile(_vz_text("lauf", "fehler", fehler=e), stufe="warnung")
        return None
    ft_ausgabe.zeile(_vz_text("lauf", "gespeichert", pfad=pfad), art="verzeichnis", pfad=pfad)
    return pfad

