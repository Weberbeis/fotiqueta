"""Fotiqueta: Inhaltsverzeichnis (Schritt 333) - was steht JETZT in den Fotos eines Ordners?

Nutzer 13.12.2026: die HTML-Datei auch als „Inhaltsverzeichnis“ verwenden - „ich würde es gerne in allen Läufen
möglich machen“, aber sauber getrennt von der Lauf-Übersicht, „dass sich die Funktionen und Beschreibungen für den
Benutzer nicht überschneiden“. Trennung nach der Frage, die beantwortet wird:
  - Lauf-Übersicht (ft_uebersicht): „Was hat dieser Lauf gemacht?“ - eine Datei je Lauf, ein Protokoll (vorher → nachher).
  - Inhaltsverzeichnis (dieses Modul): „Was steht jetzt in meinen Fotos?“ - EINE Datei je Ordner
    (_Fotiqueta_Inhaltsverzeichnis.html, bis Schritt 560 ohne „_“), wird bei jedem Erstellen ersetzt und ist dann wieder aktuell.

Quelle sind immer die Fotos selbst (nicht der CSV-Bericht): nur so stimmen Personen, Haustiere, Alben und Ort getrennt,
und nur so ist enthalten, was nach einem Lauf im Tag-Editor oder in den Problemfotos geändert wurde. Gelesen wird wie
im Tag-Editor (ft_tageditor.editor_lies_dateien: ExifTool in Paketen, abbrechbar).
Entsteht auf der Seite „Inhaltsverzeichnis“ (Schritt 560: gui_seite_verzeichnis, liest die Fotos) und im Tag-Editor (Knopf
„Inhaltsverzeichnis …“, ohne neues Lesen). Bis Schritt 560 auch am Ende jedes Laufs -
Nutzer 31.12.2026: „Zweimal fast die selbe Funktion verwirrt mehr, als es was bringt“; der Lauf ersetzte außerdem eine Datei
mit Vorschaubildern durch eine ohne. Mit Unterordnern bekommt auf Wunsch jeder Ordner seine eigene Datei, dazu
entsteht im gewählten Ordner eine Startseite mit Links („nicht in den Hauptordner mit 13544 Fotos“).

Sicherheit wie bei der Lauf-Übersicht: alles maskiert, kein JavaScript (Content-Security-Policy), relative Links.
Nur Logik, kein Fenster. Texte: sprachen\\<kürzel>\\verzeichnis.json.
"""
import hashlib
import json
import os
import re
from collections import Counter
from datetime import datetime
from urllib.parse import quote

import ft_exiftool
import ft_sprache
import ft_zahlen
import ft_tags
import ft_alben
import ft_tageditor
import ft_uebersicht


def _vz_text(*pfad, **werte):
    """Texte des Inhaltsverzeichnisses (sprachen\\<kürzel>\\verzeichnis.json)."""
    return ft_sprache.text("verzeichnis", *pfad, **werte)


# Schritt 561 (Nutzer 31.12.2026: „Dateien werden ohne ‚_Unterstrich‘ erzeugt. Ich hätte gerne einen Unterstrich“): steht so im
# Ordner oben. Den alten Namen erkennt Fotiqueta weiter; beim Schreiben ersetzt die neue Datei die alte.
VERZEICHNIS_DATEI = "_Fotiqueta_Inhaltsverzeichnis.html"    # eine je Ordner, fester Name (wird ersetzt)
VERZEICHNIS_DATEI_ALT = "Fotiqueta_Inhaltsverzeichnis.html"
VORSCHAU_BYTES = 14_000                                     # ungefähr je Foto mit Vorschaubild (für die Rückfrage)
ALLES_BILDER_HOECHSTENS = 1000                              # eine Datei für alles: darüber ohne Vorschaubilder (Riesendatei)
VERZEICHNIS_FASSUNG = 1                                     # erhöhen, wenn sich der Aufbau der Seite ändert (Stempel)
VERZEICHNIS_TAGS_OBEN = 60                                  # so viele häufigste Tags sofort, der Rest aufklappbar


def verzeichnis_pfad(ordner):
    return os.path.join(os.path.abspath(ordner), VERZEICHNIS_DATEI)


def vorhandenes_verzeichnis(ordner):
    """Pfad der Datei, die es im Ordner gibt - die neue, sonst eine mit dem alten Namen, sonst leer."""
    return next((p for p in (verzeichnis_pfad(ordner), os.path.join(os.path.abspath(ordner), VERZEICHNIS_DATEI_ALT))
                 if os.path.isfile(p)), "")


def fehler_grund(fehler):
    """Schritt 561: warum eine Datei nicht gespeichert wurde, in Worten - „[WinError 5]“ sagt niemandem etwas."""
    if isinstance(fehler, PermissionError):
        return _vz_text("gesperrt")
    return (fehler.strerror or str(fehler)) if isinstance(fehler, OSError) else str(fehler)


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
    """-> (Tabellenzeile, Vorschaubild fehlt nur gerade?)"""
    e = ft_uebersicht._e
    link = ft_uebersicht._link(f, wurzel)
    bild, spaeter = "", False
    if mit_vorschau:
        daten, spaeter = ft_uebersicht.vorschau_mit_grund(f["pfad"])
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
            f'<td class="spalte2">{"".join(teile)}</td></tr>', spaeter)


def _vz_link_liste(fotos, wurzel):
    e = ft_uebersicht._e
    return '<div class="liste">' + " · ".join(
        ft_uebersicht._a(ft_uebersicht._link(f, wurzel), e(f["rel"]))
        for f in sorted(fotos, key=lambda x: x["rel"].lower())) + "</div>"


def _vz_ordner_link(ordner):
    """Relativer Link zur Datei eines Unterordners („Urlaub 2026“ -> „Urlaub%202026/_Fotiqueta_Inhaltsverzeichnis.html“)."""
    return "/".join(quote(t) for t in ordner.replace("\\", "/").split("/") + [VERZEICHNIS_DATEI] if t)


def verzeichnis_stempel(daten, mit_vorschau=False, unterseiten=None, zurueck=""):
    """Schritt 561 (Nutzer 31.12.2026: „nur Ordner neu zu schreiben, in denen sich etwas geändert hat“): Prüfsumme über alles, was
    auf der Seite steht, außer der Uhrzeit. Steht derselbe Stempel in der vorhandenen Datei, ist sie aktuell - Nextcloud lädt sie
    nicht noch einmal hoch, und die Vorschaubilder werden nicht neu berechnet. Mit Bildern zählen auch Größe und Datum der Fotos."""
    fotos = []
    for f in sorted(daten["fotos"], key=lambda f: f["rel"]):
        bild = None
        if mit_vorschau and (unterseiten is None or f["ordner"] == "."):          # Startseite: Bilder nur von den eigenen Fotos
            try:
                st = os.stat(f["pfad"])
                bild = (st.st_size, int(st.st_mtime))
            except OSError:
                pass
        fotos.append([f[k] for k in ("rel", "inhalt", "personen", "haustiere", "alben", "ort", "beschreibung")] + [bild])
    alles = [VERZEICHNIS_FASSUNG, ft_sprache.SPRACHE, daten["wurzel"], bool(mit_vorschau), zurueck,
             None if unterseiten is None else sorted(unterseiten), fotos]
    return hashlib.sha256(json.dumps(alles, ensure_ascii=False).encode("utf-8", "replace")).hexdigest()[:16]


def verzeichnis_html(daten, mit_vorschau=False, fortschritt=None, unterseiten=None, zurueck=""):
    """Das Inhaltsverzeichnis als eigenständige HTML-Seite (ohne Skript, ohne Nachladen aus dem Internet).
    Schritt 560: unterseiten = Startseite - Ordner (relativ), die eine eigene Datei haben: hier nur verlinkt, ausführlich
    stehen nur die Fotos, die direkt im Ordner liegen. zurueck = Link einer Unterseite zu ihrer Startseite."""
    e, z = ft_uebersicht._e, ft_zahlen.zahl
    wurzel = daten["wurzel"]
    # Schritt 560: was die Datei ist - daraus liest „Vorhandene Inhaltsverzeichnisse“ Fotozahl und Art
    art = "start" if unterseiten is not None else "alles" if any(f["ordner"] != "." for f in daten["fotos"]) else "ordner"
    stempel = verzeichnis_stempel(daten, mit_vorschau, unterseiten, zurueck)
    titel = _vz_text("titel", ordner=os.path.basename(wurzel.rstrip("\\/")) or wurzel)
    teile = [
        "<!DOCTYPE html>",
        f'<html lang="{e(ft_sprache.SPRACHE)}"><head><meta charset="utf-8">',
        f'<meta name="fotiqueta" content="art={art};fotos={len(daten["fotos"])};bilder={int(bool(mit_vorschau))};'
        f'stempel={stempel}">',
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; "
        "img-src data:\">",
        f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(titel)}</title>',
        f"<style>{ft_uebersicht._CSS}{_VZ_CSS}</style></head><body><div class=\"seite\">",
        f'<div class="kopf"><h1>{e(titel)}</h1>',
        f'<div class="klein">{e(_vz_text("ordner", ordner=wurzel))}</div>',
        f'<div class="klein">{e(_vz_text("stand", zeit=ft_uebersicht.zeit_anzeige(daten["zeit"])))}</div>'
        + (f'<div class="klein">{ft_uebersicht._a(zurueck, e(_vz_text("zurueck")))}</div>' if zurueck else "") + "</div>",
    ]
    if unterseiten is not None:                       # Startseite: zuerst die Unterordner mit Links (dafür öffnet man sie)
        teile.append(f'<div class="karte"><h2>{e(_vz_text("unterordner"))}</h2><table><tr><th>{e(_vz_text("spalte_ordner"))}</th>'
                     f'<th>{e(_vz_text("zf", "fotos"))}</th><th>{e(_vz_text("zf", "ohne_tags"))}</th></tr>')
        for o, fs in ft_uebersicht.nach_ordnern(daten["fotos"]):
            if o != ".":
                name = ft_uebersicht._a(_vz_ordner_link(o) if o in unterseiten else "", e(o))
                ohne = sum(1 for f in fs if not f["inhalt"])
                teile.append(f'<tr><td>{name}</td><td>{e(z(len(fs)))}</td><td>{e(z(ohne)) if ohne else ""}</td></tr>')
        teile.append("</table></div>")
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
    if unterseiten is not None:                       # Startseite: die Unterordner stehen oben, hier nur die eigenen Fotos
        gruppen = [g for g in gruppen if g[0] == "."]
    if unterseiten is not None and not gruppen:
        teile.append(f'<div class="klein">{e(_vz_text("fuss"))}</div></div></body></html>')
        return "\n".join(teile)
    teile.append(f'<div class="karte"><h2>{e(_vz_text("je_foto"))}</h2>')
    if len(gruppen) > 1:
        teile.append('<div class="klein">' + " · ".join(
            f'<a href="#o{i}">{e(_vz_text("hauptordner") if o == "." else o)}</a> ({e(z(len(fs)))})'
            for i, (o, fs) in enumerate(gruppen)) + "</div>")
    nr, gesamt = 0, sum(len(fs) for _, fs in gruppen)
    for i, (o, fs) in enumerate(gruppen):
        teile.append(f'<h3 id="o{i}">{e(_vz_text("hauptordner") if o == "." else o)}'
                     f' <span class="klein">({e(z(len(fs)))})</span></h3>')
        teile.append(f'<table><tr><th>{e(_vz_text("spalte_foto"))}</th><th>{e(_vz_text("spalte_inhalt"))}</th></tr>')
        for f in fs:
            zeile, spaeter = _vz_foto_zeile(f, wurzel, mit_vorschau)
            teile.append(zeile)
            if spaeter:                               # Foto gerade gesperrt: nächstes Mal neu (Schritt 566: nicht bei beschädigten)
                teile[2] = teile[2].replace(f"stempel={stempel}", "stempel=")
            nr += 1
            if fortschritt:                           # Schritt 561: auch ohne Vorschaubilder, sonst wirkte „Stoppen“ nicht
                fortschritt(nr, gesamt)
        teile.append("</table>")
    teile.append("</div>")
    teile.append(f'<div class="klein">{e(_vz_text("fuss"))}</div>')
    teile.append("</div></body></html>")
    return "\n".join(teile)


def verzeichnis_schreiben(daten, mit_vorschau=False, fortschritt=None, unterseiten=None, zurueck=""):
    """_Fotiqueta_Inhaltsverzeichnis.html in den Ordner schreiben (vorhandene ersetzen, sicher über .tmp)."""
    ziel = verzeichnis_pfad(daten["wurzel"])
    text = verzeichnis_html(daten, mit_vorschau=mit_vorschau, fortschritt=fortschritt, unterseiten=unterseiten, zurueck=zurueck)
    tmp = ziel + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    ft_zahlen.ersetze_sicher(tmp, ziel)
    _alten_namen_entfernen(daten["wurzel"])
    return ziel


def _alten_namen_entfernen(ordner):
    """Dieselbe Übersicht unter dem Namen von vor Schritt 561 (ohne „_“) - sonst lägen beide nebeneinander."""
    try:
        os.remove(os.path.join(ordner, VERZEICHNIS_DATEI_ALT))
    except OSError:
        pass


def verzeichnis_aktualisieren(daten, mit_vorschau=False, fortschritt=None, unterseiten=None, zurueck=""):
    """Wie verzeichnis_schreiben, aber nur, wenn sich etwas geändert hat (verzeichnis_stempel). -> (Pfad, geschrieben?)"""
    ziel = verzeichnis_pfad(daten["wurzel"])
    if os.path.isfile(ziel) and verzeichnis_kennung(ziel, laden=True).get("stempel") \
            == verzeichnis_stempel(daten, mit_vorschau, unterseiten, zurueck):
        if fortschritt:
            n = len(daten["fotos"]) if unterseiten is None else 0
            fortschritt(n, n)
        _alten_namen_entfernen(daten["wurzel"])
        return ziel, False
    return verzeichnis_schreiben(daten, mit_vorschau=mit_vorschau, fortschritt=fortschritt, unterseiten=unterseiten,
                                 zurueck=zurueck), True


def verzeichnis_ordner(pfade, wurzel):
    """Schritt 560: {Ordner relativ („.“ = wurzel): [Pfade]} - jeder Ordner, in dem direkt Fotos liegen."""
    wurzel = os.path.abspath(wurzel)
    aus = {}
    for p in pfade:
        aus.setdefault(os.path.relpath(os.path.dirname(os.path.abspath(p)), wurzel), []).append(p)
    return aus


def verzeichnisse_schreiben(infos, wurzel, fortschritt=None, abbruch=None, mit_vorschau=True, zurueck="", nur_start=False):
    """Schritt 560: je Ordner eine Datei, zuletzt die Startseite in wurzel (Zusammenfassung über alles,
    Links zu den Ordnern, die eigenen Fotos). Ein Ordner, in den sich nicht schreiben lässt, hält die übrigen nicht auf;
    ist es die Startseite („.“), ist „pfad“ leer und die übrigen zählen trotzdem (Schritt 561).
    nur_start (Schritt 566): die Dateien der Unterordner bleiben, wie sie sind - eine Startseite weiter oben hat sie eben geschrieben.
    -> {"pfad": Startseite, "anzahl": geschriebene Dateien, "unveraendert": Dateien, "bytes": der geschriebenen,
    "fehler": [(Ordner, Fehler)]}, None nach einem Abbruch."""
    wurzel = os.path.abspath(wurzel)
    gruppen = verzeichnis_ordner(infos, wurzel)
    zeit = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    gesamt, vorher = len(infos), 0
    da, fehler, groesse, anzahl = set(), [], 0, 0          # da = Ordner mit aktueller Datei (die Startseite verlinkt sie)

    def melden(nr, _):
        if abbruch and abbruch():
            raise _Abbruch
        if fortschritt:
            fortschritt(vorher + nr, gesamt)
    try:
        if nur_start:
            da = {o for o in gruppen if o != "." and os.path.isfile(verzeichnis_pfad(os.path.join(wurzel, o)))}
        for o in sorted((o for o in gruppen if o != "." and not nur_start), key=str.lower):
            tiefe = len(o.replace("\\", "/").split("/"))
            daten = verzeichnis_daten({p: infos[p] for p in gruppen[o]}, os.path.join(wurzel, o), zeit=zeit)
            try:
                pfad, neu = verzeichnis_aktualisieren(daten, mit_vorschau=mit_vorschau, fortschritt=melden,
                                                      zurueck="../" * tiefe + VERZEICHNIS_DATEI)
                da.add(o)
                if neu:
                    anzahl, groesse = anzahl + 1, groesse + os.path.getsize(pfad)
            except OSError as e:
                fehler.append((o, e))
            vorher += len(gruppen[o])
        start = ""
        try:
            start, neu = verzeichnis_aktualisieren(verzeichnis_daten(infos, wurzel, zeit=zeit), mit_vorschau=mit_vorschau,
                                                   fortschritt=melden, unterseiten=da, zurueck=zurueck)
            if neu:
                anzahl, groesse = anzahl + 1, groesse + os.path.getsize(start)
        except OSError as e:
            fehler.append((".", e))
    except _Abbruch:
        return None
    return {"pfad": start, "anzahl": anzahl, "unveraendert": (0 if nur_start else len(da)) + bool(start) - anzahl, "bytes": groesse, "fehler": fehler}


class _Abbruch(Exception):
    """Tag-Editor geschlossen oder „Stoppen“: aufhören (fertige Dateien bleiben, sie sind vollständig)."""


# ---------------------------------------------------------------------------------------------------------------
# Seite „Inhaltsverzeichnis“ (Schritt 560)
# ---------------------------------------------------------------------------------------------------------------
_KENNUNG = re.compile(r'<meta name="fotiqueta" content="art=(\w+);fotos=(\d+);bilder=(\d)(?:;stempel=(\w*))?">')
_FOTOS_ALT = re.compile(r'<table class="zf">\s*<tr><td>[^<]*</td><td><b>([\d.,\s]+)</b>')


def verzeichnis_kennung(pfad, laden=False):
    """Was in einer vorhandenen Datei steht: {"art": start | alles | ordner | "", "fotos": Zahl oder None, "bilder": bool}.
    Schritt 561: liegt sie nur in der Cloud, ist die Art „cloud“ - schon ein Blick hinein würde sie herunterladen (laden=True:
    trotzdem lesen, wenn der Nutzer mit genau dieser Datei arbeitet). Dateien von vor Schritt 560 haben keine Kennung - die Fotozahl steht dort in der ersten Zeile der Zusammenfassung."""
    import ft_nacharbeiten
    try:
        if not laden and ft_nacharbeiten._nur_online(os.stat(pfad)):
            return {"art": "cloud", "fotos": None, "bilder": False}
        with open(pfad, encoding="utf-8", errors="replace") as f:
            anfang = f.read(20000)
    except OSError:
        return {"art": "", "fotos": None, "bilder": False}
    m = _KENNUNG.search(anfang)
    if m:
        return {"art": m.group(1), "fotos": int(m.group(2)), "bilder": m.group(3) == "1", "stempel": m.group(4) or ""}
    m = _FOTOS_ALT.search(anfang)
    return {"art": "", "fotos": int(re.sub(r"\D", "", m.group(1))) if m else None, "bilder": False}


def verzeichnis_stand(ordner, abbruch=None):
    """Für die Seite: wie viele Fotos in wie vielen Ordnern liegen und welche Inhaltsverzeichnisse es schon gibt - ohne die
    Fotos zu lesen. abbruch() -> ExifToolAbgebrochen (Schritt 561: eine überholte Suche läuft nicht weiter).
    -> {"fotos", "ordner", "dateien": [{"rel", "pfad", "zeit", "art", "fotos", "bilder"}]}; Startseite zuerst."""
    wurzel = os.path.abspath(ordner)
    je_ordner = verzeichnis_ordner(ft_tageditor.editor_dateien(wurzel, mit_unter=True, abbruch=abbruch), wurzel)
    dateien = []
    for o, verz, namen in os.walk(wurzel):
        if abbruch and abbruch():
            raise ft_exiftool.ExifToolAbgebrochen("")
        verz[:] = [v for v in verz if not v.startswith((".", "$RECYCLE", "System Volume Information"))
                   and not ft_zahlen.ist_verknuepfung(os.path.join(o, v))]
        for name in (n for n in (VERZEICHNIS_DATEI, VERZEICHNIS_DATEI_ALT) if n in namen):
            p = os.path.join(o, name)
            try:
                zeit = os.path.getmtime(p)
            except OSError:
                continue
            dateien.append(dict(verzeichnis_kennung(p), rel=os.path.relpath(o, wurzel), pfad=p, zeit=zeit))
    dateien.sort(key=lambda d: (d["rel"] != ".", d["rel"].lower()))
    return {"fotos": sum(len(p) for p in je_ordner.values()), "ordner": len(je_ordner), "dateien": dateien}


def link_zur_startseite(ordner, oberster):
    """Liegt in einem übergeordneten Ordner (bis oberster) eine Startseite, der Link dorthin - sonst leer. So behält eine
    einzeln aktualisierte Datei ihren Weg zurück."""
    o, oberster, hoch = os.path.abspath(ordner), os.path.normcase(os.path.abspath(oberster)), ""
    if not os.path.normcase(o).startswith(oberster.rstrip(os.sep) + os.sep):       # nicht darunter: nichts absuchen
        return ""
    while os.path.normcase(o) != oberster and os.path.dirname(o) != o:
        o, hoch = os.path.dirname(o), hoch + "../"
        p = vorhandenes_verzeichnis(o)
        if p and verzeichnis_kennung(p, laden=True)["art"] == "start":
            return hoch + os.path.basename(p)
    return ""


def auftraege_aktualisieren(dateien):
    """Markierte vorhandene Dateien -> Aufträge (Ordner, art, bilder) in ihrer bisherigen Art. Ist eine Startseite dabei,
    sind die Ordner darunter schon enthalten - aber nur die, in denen selbst Fotos liegen. Schritt 566: eine Datei „alles“ oder eine
    Startseite in einem Ordner, der nur Unterordner hat, schrieb sie nicht mit, und sie blieb still auf dem alten Stand; jetzt ein
    eigener Auftrag (Startseite: art „startseite“ = nur sie selbst). Dateien ohne Kennung (vor Schritt 560) galten für alle Unterordner."""
    dateien = [dict(d, **verzeichnis_kennung(d["pfad"], laden=True)) if d["art"] == "cloud" else d for d in dateien]
    starts = [os.path.normcase(os.path.dirname(d["pfad"])).rstrip(os.sep) + os.sep for d in dateien if d["art"] == "start"]
    erg = {}                                         # je Ordner ein Auftrag, auch wenn dort die Datei mit altem Namen liegt
    for d in dateien:
        o = os.path.dirname(d["pfad"])
        darunter = any(os.path.normcase(o).startswith(s) for s in starts)
        if not darunter or not ft_tageditor.editor_dateien(o, mit_unter=False):
            art = "startseite" if darunter and d["art"] == "start" else d["art"] or "alles"
            erg.setdefault(os.path.normcase(o), (o, art, d["bilder"]))
    return list(erg.values())


def verzeichnisse_erstellen(auftraege, oberster, lesen=None, schreiben=None, abbruch=None):
    """Aufträge [(Ordner, art, bilder)] ausführen: erst alle Fotos lesen, dann schreiben. art: „start“ = je Unterordner eine
    Datei und hier die Startseite, „startseite“ = nur diese, „alles“ = eine Datei samt Unterordnern, „ordner“ = nur dieser Ordner. Fotos nur in der Cloud
    werden nicht heruntergeladen. lesen/schreiben(nr, gesamt) melden den Stand.
    -> {"pfade", "anzahl", "unveraendert", "bytes", "fehler", "fotos", "cloud", "ohne_bilder"}, None nach „Stoppen“."""
    import ft_nacharbeiten
    erg = {"pfade": [], "anzahl": 0, "unveraendert": 0, "bytes": 0, "fehler": [], "fotos": 0, "cloud": 0, "ohne_bilder": False}
    try:
        je_auftrag, alle = [], {}
        for o, art, _ in auftraege:
            pfade = []
            for p in ft_tageditor.editor_dateien(o, mit_unter=art != "ordner", abbruch=abbruch):
                try:
                    online = ft_nacharbeiten._nur_online(os.stat(p))
                except OSError:
                    continue
                if online:
                    erg["cloud"] += 1
                else:
                    pfade.append(os.path.normpath(p))
            je_auftrag.append(pfade)
            alle.update(dict.fromkeys(pfade))
        infos = ft_tageditor.editor_lies_dateien(list(alle), abbruch, lambda n, g, _t: lesen(n, g) if lesen else None)
        gesamt, vorher = sum(len(p) for p in je_auftrag), 0

        def melden(nr, _gesamt):
            if abbruch and abbruch():
                raise _Abbruch
            if schreiben:
                schreiben(vorher + nr, gesamt)
        for (o, art, bilder), pfade in zip(auftraege, je_auftrag):
            teil = {p: infos[p] for p in pfade if p in infos}
            if not teil:
                erg["fehler"].append((o, _vz_text("keine_fotos")))
                continue
            zurueck = link_zur_startseite(o, oberster)
            if abbruch and abbruch():
                raise _Abbruch
            try:
                if art in ("start", "startseite") and set(verzeichnis_ordner(teil, o)) != {"."}:
                    e = verzeichnisse_schreiben(teil, o, melden, abbruch, mit_vorschau=bilder, zurueck=zurueck,
                                                nur_start=art == "startseite")
                    if e is None:
                        raise _Abbruch
                    erg["fehler"] += [(os.path.normpath(os.path.join(o, u)), f) for u, f in e["fehler"]]
                    pfad, anzahl, groesse = e["pfad"], e["anzahl"], e["bytes"]
                    erg["unveraendert"] += e["unveraendert"]
                else:
                    mit = bilder and (art != "alles" or len(teil) <= ALLES_BILDER_HOECHSTENS)
                    erg["ohne_bilder"] |= bilder and not mit
                    pfad, neu = verzeichnis_aktualisieren(verzeichnis_daten(teil, o), mit_vorschau=mit, fortschritt=melden,
                                                          zurueck=zurueck)
                    anzahl, groesse = (1, os.path.getsize(pfad)) if neu else (0, 0)
                    erg["unveraendert"] += not neu
            except OSError as e:
                erg["fehler"].append((o, e))
                continue
            finally:
                vorher += len(pfade)
            if pfad:
                erg["pfade"].append(pfad)
            erg["anzahl"] += anzahl
            erg["bytes"] += groesse
            erg["fotos"] += len(teil)
    except (_Abbruch, ft_exiftool.ExifToolAbgebrochen):
        return None
    return erg
