"""Fotiqueta: Tag-Editor (Schritt 129) - Tags, Beschreibung und Ort vieler Fotos auf einmal bearbeiten.

Nutzer (24.11.2026): mit einem praktikablen Editor „ersparen wir uns jede Menge Arbeit mit der KI-Optimierung“;
Mehrfachauswahl + Ersetzen in allen Fotos eines Ordners = „großer Schritt vor digiKam“. Vorlage ist der erprobte
Prototyp `tag_editor_prototyp.py` (Werkzeuge).

Ablauf: Ordner einlesen (`editor_lies_ordner`, ein ExifTool-Aufruf über eine UTF-8-Argumentdatei, mit/ohne
Unterordner) -> Änderungen je Foto vormerken (`editor_tag_entfernen/hinzufuegen/ersetzen`, `editor_ort_setzen`,
`editor_beschreibung_setzen`; nichts wird dabei geschrieben) -> `editor_schreiben` liest jedes Foto frisch, berechnet
die neuen Felder (`editor_plan`) und schreibt mit Lauf-Sicherung (rückgängig im Reiter „Sicherungen“).

Regeln beim Schreiben:
- Subject, IPTC-Keywords, digiKam-TagsList, Lightroom-HierarchicalSubject (und, wenn vorhanden, LastKeywordXMP und
  CatalogSets) bleiben stimmig: entfernte Tags verschwinden überall, umbenannte behalten ihren Platz in der
  Hierarchie („Aktivität/Baum fällen“ -> „Aktivität/Linde fällen“), neue Tags kommen an den vorhandenen Platz im Ordner
  (z. B. „Tiere/Wels“), sonst oben in die Liste. Hierarchie-Felder werden nur gepflegt, wenn das Foto sie schon hat.
- Personen (Gesichtsnamen, Personen-Zweige) werden nie geändert, GPS-Koordinaten nie.
- Ort: XMP/IPTC City/State/Country; die Ortstags werden mit getauscht (alter Ortsname raus, neuer hinein).
- KI-Protokoll: In einem Foto, dessen Tags im Editor geändert wurden, gelten danach ALLE Tags als eigene Tags (die
  Listen der KI-Tags im Protokolleintrag werden geleert) - sonst nähme „Frühere KI-Tags ersetzen“ sie beim nächsten
  Lauf wieder heraus. Modell, Beschreibungen und feste Tags des Eintrags bleiben.
- Kein Fotiqueta-Marker: Änderungen im Editor sind eigene Änderungen wie in digiKam.

Teil des Kerns - Einstellungen als E.NAME, keine Importe des Kerns. Namen sind bewusst eindeutig (Kern-Fassade)."""
import os
import json
from datetime import datetime
import ft_einstellungen as E
import ft_exiftool
import ft_ort
import ft_sicherung
import ft_protokoll
import ft_tags
import ft_zahlen
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung
import ft_sprache                      # Schritt 214: Texte aus sprachen\<kürzel>\tageditor.json

EDITOR_ORT_FELDER = ("ort", "bundesland", "land")
EDITOR_LESEFELDER = (
    "-XMP:Subject", "-IPTC:Keywords", "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
    "-XMP-microsoft:LastKeywordXMP", "-XMP-mediapro:CatalogSets", "-XMP:RegionName", "-XMP:PersonInImage",
    "-XMP:Description", "-IPTC:Caption-Abstract",
    "-XMP:City", "-XMP:State", "-XMP:Country", "-IPTC:Province-State", "-IPTC:Country-PrimaryLocationName",
    "-GPSLatitude", "-GPSLongitude", "-XMP:HistorySoftwareAgent")
# Hierarchie-Felder: (ExifTool-Name zum Schreiben, Schlüssel im JSON, Trenner)
EDITOR_HIERARCHIE_FELDER = (("XMP:TagsList", "TagsList", "/"), ("XMP-lr:HierarchicalSubject", "HierarchicalSubject", "|"),
                            ("XMP-microsoft:LastKeywordXMP", "LastKeywordXMP", "/"),
                            ("XMP-mediapro:CatalogSets", "CatalogSets", "|"))
EDITOR_EINSTELLUNGS_DATEI = "tag_editor.json"   # Fenster-Einstellungen (Kachelgröße) in %APPDATA%\Fotiqueta


# ------------------------------------------------------------------ Einlesen
def _editor_args_lesen(mit_unter):
    args = ["-j", "-n"] + ft_exiftool.JSONQ               # Schritt 199: Schlagwörter wie „24.10“ bleiben Text
    for e in E.ENDUNGEN:
        args += ["-ext", e.lstrip(".")]
    if mit_unter:
        args.append("-r")
    return args + list(EDITOR_LESEFELDER)


def _editor_json(res):
    fehler = [z.strip() for z in (res.stderr or "").splitlines()
              if z.strip().lower().startswith("error") or "can't locate" in z.lower()]
    if not (res.stdout or "").strip():
        if fehler:
            raise RuntimeError(ft_sprache.text("tageditor", "lesen", "exiftool", fehler=" | ".join(fehler[:3])))
        return []
    return ft_exiftool.json_laden(res.stdout)


def _editor_im_sicherungsordner(pfad):
    s = E.SICHERUNG_ORDNER
    if not s:
        return False
    s = os.path.normcase(os.path.abspath(s)).rstrip("\\/") + os.sep
    return os.path.normcase(os.path.abspath(pfad)).startswith(s)


def editor_lies_ordner(ordner, mit_unter=False, abbruch=None):
    """Liest alle Fotos des Ordners (mit_unter: auch Unterordner) in EINEM ExifTool-Aufruf -> {pfad: info}.
    Fotos im Sicherungsordner, versteckte Ordner und Dateien mit „_“ vorne bleiben weg."""
    res = ft_exiftool.run_exiftool(_editor_args_lesen(mit_unter) + [ordner], abbruch=abbruch)
    erg = {}
    basis = os.path.abspath(ordner)
    for meta in _editor_json(res):
        pfad = os.path.normpath(meta.get("SourceFile", ""))
        if not pfad.lower().endswith(E.ENDUNGEN) or os.path.basename(pfad).startswith("_"):
            continue
        rel = os.path.relpath(os.path.abspath(pfad), basis)
        if any(t.startswith(".") for t in rel.split(os.sep)[:-1]) or _editor_im_sicherungsordner(pfad):
            continue
        erg[pfad] = editor_info(meta)
    return erg


def editor_lies_foto(pfad):
    """Metadaten EINES Fotos frisch lesen (vor dem Schreiben - es könnte inzwischen z. B. in digiKam geändert sein)."""
    daten = _editor_json(ft_exiftool.run_exiftool(["-j", "-n"] + ft_exiftool.JSONQ + list(EDITOR_LESEFELDER) + [pfad],
                                                  timeout=E.EXIFTOOL_TIMEOUT_SCHREIBEN))
    if not daten:
        raise RuntimeError(ft_sprache.text("tageditor", "lesen", "foto"))
    return daten[0]


def _editor_hat_gps(meta):
    """GPS 0, 0 ist ein Platzhalter (Messenger/Apps) und zählt wie beim Taggen als „ohne GPS“ (Umbau-Schritt 4) - so
    bekommen auch diese Fotos den Ort aus „Feste Tags & Ort“ bzw. dem Tag-Editor."""
    lat, lon = meta.get("GPSLatitude"), meta.get("GPSLongitude")
    return lat not in (None, "") and lon not in (None, "") and not ft_ort.ist_gps_platzhalter(lat, lon)


def editor_info(meta):
    """Was der Editor von einem Foto zeigt: Sach-Tags (ohne Personen), Personen, Beschreibung, Ort, GPS ja/nein."""
    pfad = os.path.normpath(meta.get("SourceFile", ""))
    # Schritt 193 (Code-Prüfung): Tiernamen („Haustiere/…“) sind hier normale Tags - seit Schritt 187 zählten sie als
    # Personen, wurden aus den Tags gefiltert, aber nirgends gezeigt (unsichtbar, nicht korrigierbar)
    personen_low = ft_tags.personennamen_von(meta, mit_tieren=False)
    subject = ft_tags.als_liste(meta.get("Subject"))
    gekuerzt = {ft_exiftool.kuerze_bytes(t, E.IPTC_GRENZEN["Keywords"]).lower() for t in subject}
    kandidaten = subject + [k for k in ft_tags.als_liste(meta.get("Keywords")) if k.lower() not in gekuerzt]
    for _, feld, tr in EDITOR_HIERARCHIE_FELDER[:2]:
        for p in ft_tags.als_liste(meta.get(feld)):
            teile = [x.strip() for x in p.split(tr)]
            if not ft_tags.ist_personen_zweig(teile[0]):
                kandidaten.append(teile[-1])
    tags = []
    for t in kandidaten:
        low = t.lower()
        if t and low not in personen_low and not ft_tags.ist_personen_zweig(t) and \
                low not in {x.lower() for x in tags}:
            tags.append(t)
    personen = []
    for t in ft_tags.als_liste(meta.get("RegionName")) + ft_tags.als_liste(meta.get("PersonInImage")):
        if t.lower() not in {x.lower() for x in personen}:
            personen.append(t)
    for _, feld, tr in EDITOR_HIERARCHIE_FELDER[:2]:
        for p in ft_tags.als_liste(meta.get(feld)):
            teile = [x.strip() for x in p.split(tr)]
            if len(teile) > 1 and ft_tags.ist_personen_zweig(teile[0]) and teile[-1] and \
                    teile[-1].lower() not in {x.lower() for x in personen}:
                personen.append(teile[-1])
    return {"pfad": pfad, "name": os.path.basename(pfad), "tags": tags,
            "personen": sorted(personen, key=str.lower),
            "beschreibung": ft_tags.text_aus(meta.get("Description")) or ft_tags.text_aus(meta.get("Caption-Abstract")),
            "ort": ft_tags.ort_aus_datei(meta), "gps": _editor_hat_gps(meta), "meta": meta}


def editor_hierarchie(infos):
    """Blatt -> häufigster vorhandener Pfad im eingelesenen Ordner (ohne KI- und Personen-Zweige), für neue Tags."""
    return ft_tags.sammle_hierarchie({p: i["meta"] for p, i in infos.items()}, mit_tieren=False)


# ------------------------------------------------------------------ Änderungen vormerken (schreibt nichts)
def editor_aenderung_neu():
    """Vorgemerkte Änderung eines Fotos. weg: Tags (klein) heraus; neu: Tags hinein; umbenannt: alt (klein) -> neu
    (damit der Platz in der Hierarchie bleibt); beschreibung/ort: None = unverändert."""
    return {"weg": set(), "neu": [], "umbenannt": {}, "beschreibung": None, "ort": None}


def editor_leer(a):
    return not a or (not a["weg"] and not a["neu"] and not a["umbenannt"] and a["beschreibung"] is None
                     and a["ort"] is None)


def editor_tags(info, a):
    """Wirksame Tags eines Fotos: gelesen + vorgemerkte Änderungen."""
    a = a or editor_aenderung_neu()
    t = [x for x in info["tags"] if x.lower() not in a["weg"]]
    for n in a["neu"]:
        if n.lower() not in {x.lower() for x in t}:
            t.append(n)
    return t


def _editor_personen(info):
    return {p.lower() for p in info["personen"]} | ft_tags.personennamen_von(info["meta"], mit_tieren=False)


def _editor_sauber(tag):
    return " ".join(str(tag or "").split())


def editor_tag_entfernen(info, a, tag):
    """Tag aus dem Foto nehmen (vorgemerkt). Personen nie. Gibt True zurück, wenn sich etwas geändert hat."""
    low = _editor_sauber(tag).lower()
    if not low or low in _editor_personen(info) or low not in {x.lower() for x in editor_tags(info, a)}:
        return False
    a["neu"] = [x for x in a["neu"] if x.lower() != low]
    for k in [k for k, v in a["umbenannt"].items() if v.lower() == low]:
        del a["umbenannt"][k]                         # Ziel einer Umbenennung wieder weg -> alter Tag bleibt entfernt
    if low in {x.lower() for x in info["tags"]}:
        a["weg"].add(low)
    return True


def editor_tag_hinzufuegen(info, a, tag):
    """Tag ins Foto (vorgemerkt). Schon vorhanden (ohne Groß-/Kleinschreibung) -> nichts. Personennamen nicht."""
    tag = _editor_sauber(tag)
    low = tag.lower()
    if not tag or low in _editor_personen(info) or low in {x.lower() for x in editor_tags(info, a)}:
        return False
    original = {x.lower(): x for x in info["tags"]}
    if original.get(low) == tag:
        a["weg"].discard(low)                         # genau so stand er schon im Foto - Entfernen zurücknehmen
    else:
        a["neu"].append(tag)
    return True


def editor_tag_ersetzen(info, a, alt, neu):
    """Tag umbenennen (vorgemerkt) - auch nur die Schreibweise („wels“ -> „Wels“). Der neue Name kommt an den Platz
    des alten in der Hierarchie. Gibt True zurück, wenn sich etwas geändert hat."""
    alt, neu = _editor_sauber(alt), _editor_sauber(neu)
    alt_low, neu_low = alt.lower(), neu.lower()
    wirksam = {x.lower(): x for x in editor_tags(info, a)}
    if not alt or not neu or alt_low not in wirksam or wirksam[alt_low] == neu or \
            alt_low in _editor_personen(info) or neu_low in _editor_personen(info):
        return False
    original = {x.lower(): x for x in info["tags"]}
    # Quellen der Umbenennung: der Tag im Foto selbst oder (Kette a -> b -> c) die ursprünglichen Tags von b
    quellen = [k for k, v in a["umbenannt"].items() if v.lower() == alt_low]
    if alt_low in original:
        quellen.append(alt_low)
    if neu_low == alt_low:                             # nur die Schreibweise
        a["neu"] = [x for x in a["neu"] if x.lower() != alt_low]
        if original.get(alt_low) == neu:
            a["weg"].discard(alt_low)
            a["umbenannt"].pop(alt_low, None)
        else:
            if alt_low in original:
                a["weg"].add(alt_low)
                a["umbenannt"][alt_low] = neu
            a["neu"].append(neu)
        return True
    ziel_vorhanden = neu_low in wirksam               # neuer Name steht schon im Foto -> nur zusammenführen
    editor_tag_entfernen(info, a, alt)
    editor_tag_hinzufuegen(info, a, neu)
    for q in quellen:
        if ziel_vorhanden or original.get(q, "").lower() == neu_low or q == neu_low:
            a["umbenannt"].pop(q, None)
        else:
            a["umbenannt"][q] = neu
    return True


def editor_ort(info, a):
    """Wirksamer Ort (gelesen oder vorgemerkt): {"ort", "bundesland", "land"}."""
    return dict((a or {}).get("ort") or info["ort"])


def editor_ort_setzen(info, a, ort):
    """Ort vormerken und die Ortstags mit tauschen: alter Ortsname heraus (bzw. umbenannt, damit er seinen Platz
    z. B. unter „Orte/…“ behält), neuer hinein. Leere Felder löschen den Wert."""
    ort = {k: _editor_sauber((ort or {}).get(k, "")) for k in EDITOR_ORT_FELDER}
    alt = editor_ort(info, a)
    gelesen = {k: info["ort"].get(k, "") for k in EDITOR_ORT_FELDER}
    original_low = {x.lower() for x in info["tags"]}
    neu_low = {v.lower() for v in ort.values() if v}
    for k in EDITOR_ORT_FELDER:
        v_alt, v_neu = alt.get(k, ""), ort[k]
        if v_alt.lower() == v_neu.lower():
            continue                                   # Feld unverändert -> seine Tags bleiben, wie sie sind
        # Zurück auf den Wert der Datei, der dort gar kein Tag war -> auch keinen Tag anlegen
        als_tag = bool(v_neu) and not (v_neu.lower() == gelesen[k].lower() and v_neu.lower() not in original_low)
        wirksam = {x.lower() for x in editor_tags(info, a)}
        if v_alt and v_alt.lower() in wirksam and v_alt.lower() not in neu_low:
            if als_tag and v_neu.lower() not in wirksam:
                editor_tag_ersetzen(info, a, v_alt, v_neu)
            else:
                editor_tag_entfernen(info, a, v_alt)
        if als_tag:
            editor_tag_hinzufuegen(info, a, v_neu)
    a["ort"] = None if ort == gelesen else ort
    return True


def editor_beschreibung_setzen(info, a, text):
    # Schritt 200: Zeilenumbrüche werden zu Leerzeichen (Nutzerentscheid) - so zeigt auch die Änderungsliste, was
    # geschrieben wird (ft_exiftool.run_exiftool tut dasselbe zur Sicherheit für jedes Argument)
    roh = str(text or "")
    text = " ".join(roh.split()) if ("\n" in roh or "\r" in roh) else roh.strip()
    vorher = (info["beschreibung"] or "").strip()
    # eine schon mehrzeilige Beschreibung im Foto, die nicht angefasst wurde, gilt nicht als Änderung
    a["beschreibung"] = None if text == vorher or text == " ".join(vorher.split()) else text
    return True


def editor_aenderung_text(info, a):
    """Kurzer Text für Rückfrage und Ausgabe: „+ Wels; − Karpfen; Ort Musterdorf; Beschreibung neu“."""
    original = {t.lower(): t for t in info["tags"]}
    umb = a["umbenannt"]
    weg = sorted(original.get(t, t) for t in a["weg"] if t not in umb)
    neu_aus_umb = {v.lower() for v in umb.values()}
    teile = [f"{original.get(k, k)} → {v}" for k, v in sorted(umb.items())]
    neu = [t for t in a["neu"] if t.lower() not in neu_aus_umb]
    if neu:
        teile.append("+ " + ", ".join(neu))
    if weg:
        teile.append("− " + ", ".join(weg))
    if a["ort"] is not None:
        ort = ", ".join(v for v in a["ort"].values() if v)
        teile.append(ft_sprache.text("tageditor", "aenderung", "ort", ort=ort) if ort
                     else ft_sprache.text("tageditor", "aenderung", "ort_geloescht"))
    if a["beschreibung"] is not None:
        teile.append(ft_sprache.text("tageditor", "aenderung", "beschr_neu" if a["beschreibung"] else "beschr_geloescht"))
    return "; ".join(teile)


# ------------------------------------------------------------------ Felder berechnen
def editor_plan(meta, a, hierarchie=None):
    """Neue Feldinhalte aus den aktuellen Metadaten und der vorgemerkten Änderung.
    {"listen": {ExifTool-Feld: [werte]} (nur geänderte), "beschreibung": str|None, "ort": {...}|None,
     "tags_geaendert": bool, "tags": [alle Sach-Tags danach]}"""
    hierarchie = hierarchie or {}
    personen = ft_tags.personennamen_von(meta, mit_tieren=False)     # Schritt 193: Tiernamen hier bearbeitbar
    weg = {w for w in a["weg"] if w not in personen}
    umb = {k: v for k, v in a["umbenannt"].items() if k not in personen}
    neu = [t for t in a["neu"] if t.lower() not in personen]
    listen = {}
    tag_aenderung = bool(weg or umb or neu)       # nur Beschreibung/Ort -> Tag-Felder gar nicht anfassen

    # Subject (voller Text) + IPTC-Keywords, die keine gekürzte Fassung eines Subject-Eintrags sind
    subject = ft_tags.als_liste(meta.get("Subject"))
    gekuerzt = {ft_exiftool.kuerze_bytes(t, E.IPTC_GRENZEN["Keywords"]).lower() for t in subject}
    keywords = ft_tags.als_liste(meta.get("Keywords"))
    basis = ft_tags.vereinige_tags(subject + [k for k in keywords if k.lower() not in gekuerzt], [])
    # umbenannte Tags an ihrem alten Platz, danach die wirklich neuen
    subject_neu = ft_tags.vereinige_tags([umb.get(t.lower(), t) for t in basis
                                          if t.lower() not in weg or t.lower() in umb], neu) if tag_aenderung else subject
    if subject_neu != subject:
        listen["XMP:Subject"] = subject_neu
        if ft_exiftool.iptc_moeglich(meta.get("SourceFile", "")):
            kw_neu = ft_exiftool.iptc_liste(subject_neu)
            if kw_neu != keywords:
                listen["IPTC:Keywords"] = kw_neu

    def teil_neu(teil):
        s = teil.strip()
        return umb.get(s.lower(), s) if s.lower() in umb else teil

    def pfad_neu(p, tr):
        teile = p.split(tr)
        blatt = teile[-1].strip().lower()
        if ft_tags.ist_personen_zweig(teile[0]) or blatt in personen:
            return p
        if blatt in weg and blatt not in umb:
            return None
        return tr.join(teil_neu(t) for t in teile)

    for feld, schl, tr in EDITOR_HIERARCHIE_FELDER:
        alt = ft_tags.als_liste(meta.get(schl))
        if not alt or not tag_aenderung:
            continue                                   # Hierarchie-Felder nur pflegen, wenn das Foto sie hat
        neu_liste = ft_tags.vereinige_liste([q for q in (pfad_neu(p, tr) for p in alt) if q])
        blaetter = {q.split(tr)[-1].strip().lower() for q in neu_liste}
        umb_ziele = {v.lower() for v in umb.values()}
        for t in neu:
            # Umbenennungen nur über den Pfad (hatte das Feld den alten Tag nicht, bekommt es auch den neuen nicht)
            if t.lower() in blaetter or t.lower() in umb_ziele:
                continue
            pfad_tl = hierarchie.get(t.lower()) or t.replace("/", "-").replace("|", "-")
            q = ft_tags.als_hs_pfad(pfad_tl) if tr == "|" else pfad_tl
            neu_liste.append(q)
            blaetter.add(t.lower())
        if neu_liste != alt:
            listen[feld] = neu_liste

    beschreibung = None
    if a["beschreibung"] is not None:
        vorher = ft_tags.text_aus(meta.get("Description")) or ft_tags.text_aus(meta.get("Caption-Abstract"))
        if a["beschreibung"].strip() != vorher.strip():
            beschreibung = a["beschreibung"].strip()
    ort = None
    if a["ort"] is not None and {k: a["ort"].get(k, "") for k in EDITOR_ORT_FELDER} != ft_tags.ort_aus_datei(meta):
        ort = {k: a["ort"].get(k, "") for k in EDITOR_ORT_FELDER}
    return {"listen": listen, "beschreibung": beschreibung, "ort": ort, "tags_geaendert": bool(listen),
            "tags": [t for t in subject_neu if t.lower() not in personen]}


def editor_plan_leer(plan):
    return not plan["listen"] and plan["beschreibung"] is None and plan["ort"] is None


def editor_args(pfad, plan):
    """ExifTool-Argumente zum Schreiben (enden mit pfad). Sicherung: wie beim Gesichter-Schreiben (Schritt 107)."""
    args = ["-m", "-charset", "iptc=UTF8", "-codedcharacterset=utf8"]
    if not (E.SICHERUNG_ERSTELLEN and not E.SICHERUNG_ORDNER):
        args.append("-overwrite_original")
    args.insert(0, "-P")              # Schritt 286 (Nutzer 07.12.2026): Dateidatum NIE ändern - keine Option mehr
    mit_iptc = ft_exiftool.iptc_moeglich(pfad)
    for feld, werte in plan["listen"].items():
        if feld.startswith("IPTC:") and not mit_iptc:
            continue
        args += ft_exiftool.listen_args(feld, werte)
    if plan["beschreibung"] is not None:
        b = plan["beschreibung"]
        args.append(f"-XMP:Description={b}")
        if mit_iptc:
            args.append(f"-IPTC:Caption-Abstract={ft_exiftool.iptc_wert('Caption-Abstract', b) if b else ''}")
    if plan["ort"] is not None:
        o = plan["ort"]
        for xmp, iptc, k in (("XMP:City", "IPTC:City", "ort"), ("XMP:State", "IPTC:Province-State", "bundesland"),
                             ("XMP:Country", "IPTC:Country-PrimaryLocationName", "land")):
            args.append(f"-{xmp}={o[k]}")
            if mit_iptc:
                args.append(f"-{iptc}={ft_exiftool.iptc_wert(iptc.split(':')[1], o[k]) if o[k] else ''}")
    args.append(f"-XMP:MetadataDate={datetime.now().strftime('%Y:%m:%d %H:%M:%S')}")
    args.append(pfad)
    return args


# ------------------------------------------------------------------ KI-Protokoll
def editor_protokoll_fuer(pfad, cache=None):
    """(Protokolldatei, Schlüssel, Eintrag) für ein Foto - nächstes Protokoll in den Elternordnern (inkl. Journal).
    Ohne Protokoll: (None, None, None). Schritt 137: mit `cache` ({Protokolldatei: Daten}) wird jedes Protokoll nur
    einmal gelesen (vorher je Foto neu - bei großen Protokollen und vielen Fotos spürbar)."""
    ordner = os.path.dirname(os.path.abspath(pfad))
    while True:
        p = os.path.join(ordner, E.KI_PROTOKOLL_DATEI)
        if (cache is not None and p in cache) or os.path.isfile(p) or os.path.isfile(ft_protokoll.journal_pfad(p)):
            schl = os.path.normcase(os.path.relpath(os.path.abspath(pfad), ordner))
            try:
                if cache is None:
                    daten = ft_protokoll.lade_ki_protokoll(p)
                else:
                    if p not in cache:
                        cache[p] = ft_protokoll.lade_ki_protokoll(p)
                    daten = cache[p]
                eintrag = daten.get(schl)
            except (OSError, ValueError):
                eintrag = None
            return p, schl, eintrag
        eltern = os.path.dirname(ordner)
        if eltern == ordner:
            return None, None, None
        ordner = eltern


def editor_braucht_eintrag(meta):
    """Ohne Protokolleintrag hielte ein späterer Lauf diese Tags für KI-Tags: Pfade unter dem KI-Eltern-Tag oder
    Fotiqueta-Marker (Kopie eines Ordners, Schritt 70)."""
    if E.DIGIKAM_KI_ELTERNTAG and any(p.startswith(E.DIGIKAM_KI_ELTERNTAG + "/")
                                      for p in ft_tags.als_liste(meta.get("TagsList"))):
        return True
    return any(E.MARKER in str(x) for x in ft_tags.als_liste(meta.get("HistorySoftwareAgent")))


def editor_neuer_eintrag(eintrag, plan):
    """Protokolleintrag nach dem Schreiben: alle Tags des Fotos gelten jetzt als eigene (KI-Listen leer)."""
    neu = dict(eintrag) if isinstance(eintrag, dict) else {"status": "done"}
    jetzt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    neu["subject"], neu["tagslist"], neu["zeit"], neu["editor"] = [], [], jetzt, jetzt
    if neu.get("feste"):
        bleibt = {t.lower() for t in plan["tags"]}
        neu["feste"] = [t for t in neu["feste"] if str(t).lower() in bleibt]
    return neu


# ------------------------------------------------------------------ Schreiben
def editor_schreiben(ordner, aenderungen, infos=None, fortschritt=print, abbruch=lambda: E.ABBRUCH_ANGEFORDERT):
    """Schreibt die vorgemerkten Änderungen {pfad: aenderung} in die Fotos - mit Lauf-Sicherung (eigener Eintrag
    „Tag-Editor“ im Reiter „Sicherungen“, rückgängig machbar). „Stoppen“ wirkt vor dem nächsten Foto.
    Gibt (ok, fehler, geschriebene_pfade) zurück; geschriebene Fotos haben danach keine offenen Änderungen mehr."""
    pfade = sorted((p for p, a in aenderungen.items() if not editor_leer(a)), key=lambda p: p.lower())
    if not pfade:
        return 0, 0, []
    hierarchie = editor_hierarchie(infos) if infos else {}
    ft_sicherung.starte_lauf_sicherung(ft_sicherung.MODELL_TAGEDITOR, schreibt_immer=True,
                                       art=ft_sicherung.ART_TAGEDITOR)
    if ft_sicherung.LAUF:
        ft_sicherung.LAUF["kopf"]["bild_ordner"] = ordner
    ok = fehler = 0
    fertig = []
    z = ft_zahlen.zahl
    basis = os.path.abspath(ordner)
    protokolle, beruehrt = {}, set()         # Schritt 137: je Protokoll einmal lesen, am Ende zusammenführen
    try:
        for nr, pfad in enumerate(pfade, 1):
            if abbruch():
                fortschritt(ft_sprache.text("tageditor", "gestoppt", ok=z(ok), rest=z(len(pfade) - nr + 1)))
                break
            rel = os.path.relpath(os.path.abspath(pfad), basis)
            stand = {"gesichert": False, "schreibt": False}
            try:
                meta = editor_lies_foto(pfad)
                a = aenderungen[pfad]
                plan = editor_plan(meta, a, hierarchie)
                if editor_plan_leer(plan):
                    fertig.append(pfad)
                    ok += 1
                    ft_ausgabe.melde(fortschritt, ft_sprache.text("tageditor", "zeile", "unveraendert", nr=z(nr),
                                     gesamt=z(len(pfade)), pfad=rel), art="bild", nr=nr, gesamt=len(pfade), stufe="info")
                    continue
                p_pfad, schl, eintrag = editor_protokoll_fuer(pfad, protokolle)
                eintrag_schreiben = plan["tags_geaendert"] and (p_pfad is not None or editor_braucht_eintrag(meta))
                if p_pfad is None:                     # neues Protokoll im Ordner des Fotos (nur wenn nötig)
                    p_pfad = os.path.join(os.path.dirname(os.path.abspath(pfad)), E.KI_PROTOKOLL_DATEI)
                    schl = os.path.normcase(os.path.basename(pfad))
                args = editor_args(pfad, plan)
                if E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER:
                    if ft_sicherung.LAUF is None:      # nie still ohne die versprochene Sicherung schreiben
                        raise RuntimeError(ft_sprache.text("tageditor", "sicherung_nicht_bereit"))
                    ft_sicherung.sichere_fuer_lauf(pfad, eintrag, p_pfad, schl)
                    stand["gesichert"] = True
                stand["schreibt"] = True
                ft_exiftool.schreibe_mit_exiftool(args, pfad)
                text = editor_aenderung_text(infos[pfad], a) if infos and pfad in infos else ""
                stufe = None
                if eintrag_schreiben:
                    try:
                        if p_pfad not in protokolle:
                            protokolle[p_pfad] = ft_protokoll.lade_ki_protokoll(p_pfad)
                        ft_protokoll.merke_ki_eintrag({"protokoll_pfad": p_pfad, "protokoll": protokolle[p_pfad]},
                                                      schl, editor_neuer_eintrag(eintrag, plan))
                        beruehrt.add(p_pfad)
                    except (OSError, ValueError) as e:
                        text += ft_sprache.text("tageditor", "ki_protokoll_hinweis", fehler=e)
                        stufe = "warnung"                  # Schritt 235: Hinweis wieder orange
                fertig.append(pfad)
                ok += 1
                ft_ausgabe.melde(fortschritt, ft_sprache.text("tageditor", "zeile", "geschrieben_mit" if text else
                                 "geschrieben", nr=z(nr), gesamt=z(len(pfade)), pfad=rel, text=text),
                                 art="bild", nr=nr, gesamt=len(pfade), stufe=stufe)
            except Exception as e:
                fehler += 1
                if stand["gesichert"] and not stand["schreibt"] and ft_sicherung.LAUF:
                    ft_sicherung.verwirf_lauf_sicherung(pfad)
                ft_ausgabe.melde(fortschritt, ft_sprache.text("tageditor", "zeile", "fehler", nr=z(nr),
                                 gesamt=z(len(pfade)), pfad=rel, fehler=e),
                                 art="bild", nr=nr, gesamt=len(pfade), stufe="fehler")
    finally:
        ft_sicherung.beende_lauf_sicherung()
        # Schritt 137: Journal gleich zusammenführen - ein offenes Journal hielt sonst „Ordner bereinigen“ (KI-Protokoll
        # beim Umbenennen umstellen, alte Berichte aufräumen) bis zum nächsten normalen Tagging-Lauf auf
        for p in sorted(beruehrt):
            try:
                ft_protokoll.kompaktiere_ki_protokoll(protokolle[p], p)
            except OSError as e:               # z. B. OneDrive sperrt kurz: Journal bleibt, nichts geht verloren
                ft_ausgabe.melde(fortschritt, ft_sprache.text("tageditor", "zusammenfuehren", pfad=p, fehler=e),
                                 stufe="warnung")             # Schritt 235: übersetzt und orange
    return ok, fehler, fertig


# ------------------------------------------------------------------ Fenster-Einstellungen
def _editor_einstellungs_pfad():
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Fotiqueta", EDITOR_EINSTELLUNGS_DATEI)


def _lies_editor_einstellungen():
    """Schritt 259 (Code-Prüfung): zu tief verschachtelt (RecursionError beim Lesen bzw. später beim Speichern) gilt wie
    eine unlesbare Datei - sonst öffnete der Tag-Editor nach einem Import nie mehr."""
    try:
        with open(_editor_einstellungs_pfad(), encoding="utf-8-sig") as f:
            d = json.load(f)
    except (OSError, ValueError, RecursionError):
        return {}
    return d if isinstance(d, dict) and not ft_zahlen.zu_tief(d) else {}


def editor_einstellung(schluessel, standard=None):
    return _lies_editor_einstellungen().get(schluessel, standard)


def editor_einstellung_setzen(schluessel, wert):
    p = _editor_einstellungs_pfad()
    d = _lies_editor_einstellungen()
    d[schluessel] = wert
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(p + ".tmp", p)
    except OSError:
        pass
