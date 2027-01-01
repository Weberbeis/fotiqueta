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
  (z. B. „Tiere/Thunfisch“), sonst oben in die Liste. Hierarchie-Felder werden nur gepflegt, wenn das Foto sie schon hat.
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
import ft_alben                        # Schritt 329: Alben („Album/Name“) zuordnen und entfernen
import ft_ordnerangaben                # Schritt 339: geltende Ordner-Angaben je Foto (eigene + geerbte)

EDITOR_ORT_FELDER = ("ort", "bundesland", "land")
EDITOR_LESEFELDER = (
    "-XMP:Subject", "-IPTC:Keywords", ft_exiftool.IPTC_ANGABE, "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
    "-XMP-microsoft:LastKeywordXMP", "-XMP-mediapro:CatalogSets", "-XMP:RegionName", "-XMP:PersonInImage",
    "-XMP:Description", "-IPTC:Caption-Abstract",
    "-XMP:City", "-XMP:State", "-XMP:Country", "-IPTC:Province-State", "-IPTC:Country-PrimaryLocationName",
    "-GPSLatitude", "-GPSLongitude", "-XMP:HistorySoftwareAgent")
# Hierarchie-Felder: (ExifTool-Name zum Schreiben, Schlüssel im JSON, Trenner)
EDITOR_HIERARCHIE_FELDER = (("XMP:TagsList", "TagsList", "/"), ("XMP-lr:HierarchicalSubject", "HierarchicalSubject", "|"),
                            ("XMP-microsoft:LastKeywordXMP", "LastKeywordXMP", "/"),
                            ("XMP-mediapro:CatalogSets", "CatalogSets", "|"))
EDITOR_EINSTELLUNGS_DATEI = "tag_editor.json"   # Fenster-Einstellungen (Kachelgröße) in %APPDATA%\Fotiqueta


# Schritt 532 (Nutzer 28.12.2026: „ich möchte ein Tagging von Claude oder ChatGPT … rückgängig“): Textfelder, in die andere
# Programme Titel, Beschreibung oder Schlagwörter schreiben - Fotiqueta selbst benutzt sie nicht. Name im JSON -> Felder zum
# Leeren. Herkunftsangaben (Content Credentials, DigitalSourceType, Software) gehören NICHT dazu und bleiben.
FREMDE_TEXTFELDER = {
    "Title": ("XMP-dc:Title",), "ObjectName": ("IPTC:ObjectName",), "Headline": ("XMP-photoshop:Headline", "IPTC:Headline"),
    "ImageDescription": ("IFD0:ImageDescription",), "UserComment": ("ExifIFD:UserComment",),
    "XPTitle": ("IFD0:XPTitle",), "XPSubject": ("IFD0:XPSubject",), "XPComment": ("IFD0:XPComment",),
    "XPKeywords": ("IFD0:XPKeywords",), "AltTextAccessibility": ("XMP-iptcCore:AltTextAccessibility",),
    "ExtDescrAccessibility": ("XMP-iptcCore:ExtDescrAccessibility",)}


def fremde_texte_von(meta):
    """Welche FREMDE_TEXTFELDER dieses Fotos Text tragen. Kameras füllen zwei davon selbst („OLYMPUS DIGITAL CAMERA“, technische
    Kommentare) - dort zählt nur, was wie ein Satz aussieht."""
    erg = []
    for feld in FREMDE_TEXTFELDER:
        text = ft_tags.text_aus(meta.get(feld)).strip()
        if text and (feld not in ("ImageDescription", "UserComment")
                     or (" " in text and any(z.islower() for z in text) and text[0] not in "{[<")):
            erg.append(feld)
    return erg


# ------------------------------------------------------------------ Einlesen
def _editor_args_lesen(mit_unter):
    # Schritt 472 (Nutzer 19.12.2026, „Ordner prüfen“ hing ab 2025\05 je 250 Fotos 10-14 s statt 1,3 s): neuere Handyfotos
    # tragen hinter dem Bild angehängte Daten (bewegte Fotos) - ExifTool liest ohne -fast bis zum Dateiende. Alle
    # EDITOR_LESEFELDER stehen vorne; gemessen an 500 Fotos des Nutzers: Ergebnis gleich, 13,3 s -> 2,3 s.
    args = ["-fast", "-j", "-n"] + ft_exiftool.JSONQ      # Schritt 199: Schlagwörter wie „24.10“ bleiben Text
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


EDITOR_PAKET = 250          # Schritt 301: Fotos je ExifTool-Aufruf beim Einlesen (Fortschritt, Abbrechen zwischendurch)


def editor_dateien(ordner, mit_unter=False, abbruch=None, fortschritt=None):
    """Schritt 301 (Nutzer 11.12.2026: ganzes Archiv mit Unterordnern - „ich warte und warte“, kein Zeichen, dass etwas
    geschieht): die Fotos erst nur ZÄHLEN (ohne ExifTool, schnell; OneDrive lädt dabei nichts herunter). Dieselben
    Regeln wie beim Einlesen: Bildendungen, keine Dateien mit „_“ vorne, keine versteckten Ordner, nicht der
    Sicherungsordner. fortschritt(anzahl) alle 500 Fotos; abbruch() -> ExifToolAbgebrochen."""
    basis = os.path.abspath(ordner)
    erg = []
    # Schritt 321 (Code-Prüfung): wie vor Schritt 301 - auch der Sicherungsordner SELBST (und alles darin) zählt nicht,
    # auch wenn er direkt geöffnet wird (vorher wurde nur geprüft, ob ein Ordner UNTER ihm liegt)
    if _editor_im_sicherungsordner(os.path.join(basis, "x")):
        return erg
    for wurzel, verz, dateien in os.walk(basis):
        if abbruch and abbruch():
            raise ft_exiftool.ExifToolAbgebrochen(ft_sprache.text("tageditor", "lese_abgebrochen"))
        # Schritt 493 (Code-Prüfung): auch Papierkorb und Systemordner eines Laufwerks auslassen
        verz[:] = sorted(v for v in verz if not v.startswith((".", "$RECYCLE", "System Volume Information"))
                         and not _editor_im_sicherungsordner(os.path.join(wurzel, v, "x"))
                         and not ft_zahlen.ist_verknuepfung(os.path.join(wurzel, v))) if mit_unter else []   # Schritt 504
        for d in sorted(dateien):
            if d.lower().endswith(E.ENDUNGEN) and not d.startswith("_"):
                erg.append(os.path.join(wurzel, d))
                if fortschritt and len(erg) % 500 == 0:
                    fortschritt(len(erg))
    return erg


def editor_anzahl_je_ordner(pfade, basis):
    """Schritt 303 (Nutzer 11.12.2026: „Wie viele gesamt und wie viele in welchen Ordnern?“): Fotos je Ordner MIT allen
    Unterordnern -> {normcase(ordner): anzahl}, für basis und jeden Ordner darunter, in dem Fotos liegen."""
    basis = os.path.normcase(os.path.abspath(basis))
    erg = {}
    for p in pfade:
        o = os.path.normcase(os.path.dirname(os.path.abspath(p)))
        while True:
            erg[o] = erg.get(o, 0) + 1
            if o == basis or len(o) <= len(basis):
                break
            o = os.path.dirname(o)
    return erg


def editor_lies_dateien(pfade, abbruch=None, fortschritt=None, paket=None, dazu=()):
    """Schritt 301: Metadaten der Fotos in Paketen lesen (je EDITOR_PAKET Fotos ein ExifTool-Aufruf über die
    Argumentdatei) -> {pfad: info}. fortschritt(gelesen, gesamt, teil) nach jedem Paket (teil = {pfad: info} dieses
    Pakets - der Tag-Editor zeigt die Fotos schon während des Lesens); abbruch() beendet ExifTool."""
    # Nachtrag (Nutzer-Bild 11.12.2026: lange „0 von 17.502“, während OneDrive die ersten 250 Fotos herunterlud):
    # erst kleine Pakete (20, 50, 100), damit die ersten Fotos und der Balken schnell kommen, dann EDITOR_PAKET
    groessen = [paket] if paket else [20, 50, 100, EDITOR_PAKET]
    erg = {}
    i = 0
    while i < len(pfade):
        paket = groessen.pop(0) if len(groessen) > 1 else groessen[0]
        if abbruch and abbruch():
            raise ft_exiftool.ExifToolAbgebrochen(ft_sprache.text("tageditor", "lese_abgebrochen"))
        res = ft_exiftool.run_exiftool(_editor_args_lesen(False) + ["-" + f for f in dazu] + list(pfade[i:i + paket]), abbruch=abbruch)
        teil = {}
        for meta in _editor_json(res):
            pfad = os.path.normpath(meta.get("SourceFile", ""))
            if pfad.lower().endswith(E.ENDUNGEN):
                teil[pfad] = editor_info(meta)
        erg.update(teil)
        i += paket
        if fortschritt:
            fortschritt(min(i, len(pfade)), len(pfade), teil)
    return erg


def editor_lies_ordner(ordner, mit_unter=False, abbruch=None, fortschritt=None):
    """Liest alle Fotos des Ordners (mit_unter: auch Unterordner) -> {pfad: info}. Fotos im Sicherungsordner,
    versteckte Ordner und Dateien mit „_“ vorne bleiben weg. Seit Schritt 301 erst zählen, dann in Paketen lesen
    (vorher EIN ExifTool-Aufruf für alles - ohne jede Rückmeldung)."""
    return editor_lies_dateien(editor_dateien(ordner, mit_unter, abbruch), abbruch, fortschritt)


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
    return {"pfad": pfad, "name": os.path.basename(pfad), "tags": tags, "alben": ft_alben.alben_von(meta),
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
    return {"weg": set(), "neu": [], "umbenannt": {}, "beschreibung": None, "ort": None,
            "alben_neu": [], "alben_weg": set()}


def editor_leer(a):
    return not a or (not a["weg"] and not a["neu"] and not a["umbenannt"] and a["beschreibung"] is None
                     and a["ort"] is None and not a.get("alben_neu") and not a.get("alben_weg")
                     and not a.get("marker_weg") and not a.get("texte_weg"))


# ------------------------------------------------------------------ Alben (Schritt 329)
def editor_alben(info, a):
    """Wirksame Alben eines Fotos: gelesen + vorgemerkte Änderungen."""
    a = a or {}
    weg = a.get("alben_weg") or set()
    erg = [n for n in info.get("alben", []) if n.lower() not in weg]
    for n in a.get("alben_neu") or []:
        if n.lower() not in {x.lower() for x in erg}:
            erg.append(n)
    return erg


def editor_album_hinzufuegen(info, a, name):
    """Foto in ein Album oder Unteralbum (vorgemerkt; „Venezuela/2019“ → „Venezuela/Venezuela 2019“). Gibt True zurück,
    wenn sich etwas geändert hat."""
    name = ft_alben.album_schluessel(name)
    low = name.lower()
    if not name or low in {x.lower() for x in editor_alben(info, a)}:
        return False
    a.setdefault("alben_neu", [])
    a.setdefault("alben_weg", set())
    if low in {x.lower() for x in info.get("alben", [])}:
        a["alben_weg"].discard(low)                 # stand schon im Foto - Entfernen zurücknehmen
    else:
        a["alben_neu"].append(name)
    return True


def editor_album_umbenennen(info, a, alt, neu):
    """Schritt 364: Album (samt Unteralben) im Foto umbenennen (vorgemerkt). True = etwas geändert."""
    alte = [k for k in editor_alben(info, a) if ft_alben.album_umbenannt(k, alt, neu) is not None]
    neue = [ft_alben.album_umbenannt(k, alt, neu) for k in alte]
    if not alte or [k.lower() for k in alte] == [k.lower() for k in neue]:
        return False
    editor_album_entfernen(info, a, alt)
    for k in neue:
        editor_album_hinzufuegen(info, a, k)
    return True


def editor_album_entfernen(info, a, name):
    """Foto aus einem Album nehmen - samt seinen Unteralben (vorgemerkt). Gibt True zurück, wenn sich etwas geändert hat."""
    formen = ft_alben.album_schreibweisen(name)          # Schritt 425: auch „Urlaub/Strand“ aus einem anderen Programm

    def betroffen(k):
        return any(k.lower() == f or k.lower().startswith(f + "/") for f in formen)
    if not any(betroffen(x) for x in editor_alben(info, a)):
        return False
    a.setdefault("alben_neu", [])
    a.setdefault("alben_weg", set())
    a["alben_neu"] = [x for x in a["alben_neu"] if not betroffen(x)]
    a["alben_weg"] |= {x.lower() for x in info.get("alben", []) if betroffen(x)}
    return True


def editor_alben_chips(auswahl):
    """Alben der markierten Fotos als Chips (wie editor_chips): schl „a:“ bzw. „aw:“ + Name klein, Text mit dem Namen
    des Zweigs („Album: Italien 2024“), art voll/teil/neu bzw. weg."""
    n = len(auswahl)
    zaehl, schreib, neu_low, weg_low, original = {}, {}, set(), set(), {}
    for info, a in auswahl:
        for t in editor_alben(info, a):
            zaehl[t.lower()] = zaehl.get(t.lower(), 0) + 1
            schreib.setdefault(t.lower(), t)
        neu_low |= {t.lower() for t in (a or {}).get("alben_neu", [])}
        weg_low |= set((a or {}).get("alben_weg", set()))
        for t in info.get("alben", []):
            original.setdefault(t.lower(), t)
    z, zweig = ft_zahlen.zahl, ft_alben.album_zweig()
    chips = []
    for k in sorted(zaehl, key=lambda k: (-zaehl[k], k)):
        chips.append({"schl": "a:" + k, "text": f"{zweig}: {ft_alben.album_anzeige(schreib[k])}", "fett": False,
                      "art": "neu" if k in neu_low else ("voll" if zaehl[k] == n else "teil"),
                      "zusatz": f"{z(zaehl[k])}/{z(n)}" if n > 1 and zaehl[k] < n else ""})
    for k in sorted(weg_low - set(zaehl)):
        chips.append({"schl": "aw:" + k, "text": f"{zweig}: {ft_alben.album_anzeige(original.get(k, k))}", "art": "weg",
                      "fett": False,
                      "zusatz": ""})
    return chips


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


# ------------------------------------------------------------------ Ordner-Angaben im Tag-Editor (Schritt 338)
def editor_oa_geaendert(gespeichert, tags, alben, ort):
    """Stehen in den Feldern andere Ordner-Angaben als gespeichert? (Knopf „Angaben speichern“ hervorheben bzw.
    ausgrauen) gespeichert = ft_ordnerangaben.ordner_angaben_lesen(ordner)."""
    def norm(liste):
        return [_editor_sauber(t).lower() for t in liste if _editor_sauber(t)]
    alben_neu = [ft_alben.album_schluessel(n).lower() for n in alben if ft_alben.album_schluessel(n)]
    return (norm(tags) != norm(gespeichert.get("tags", [])) or alben_neu != [n.lower() for n in gespeichert.get("alben", [])]
            or any(_editor_sauber((ort or {}).get(k)) != (gespeichert.get(k) or "") for k in EDITOR_ORT_FELDER))


def editor_oa_offen(infos, aenderung, pfade, tags, alben, ort):
    """Würde „In alle Fotos …“ in diesen Fotos etwas ändern? (fehlender fester Tag oder Album, bei Fotos ohne GPS
    ein anderer Ort - vorgemerkte Änderungen zählen mit) - sonst wird der Knopf ausgegraut."""
    tl = [_editor_sauber(t).lower() for t in tags if _editor_sauber(t)]
    al = [ft_alben.album_schluessel(n).lower() for n in alben if ft_alben.album_schluessel(n)]
    ow = {k: _editor_sauber(v) for k, v in (ort or {}).items() if _editor_sauber(v)}
    for p in pfade:
        info = infos.get(p)
        if not info:
            continue
        a = aenderung.get(p)
        if tl:
            da = {x.lower() for x in editor_tags(info, a)}
            fehlt = [t for t in tl if t not in da]
            if fehlt and any(t not in _editor_personen(info) for t in fehlt):
                return True
        if al and any(n not in {x.lower() for x in editor_alben(info, a)} for n in al):
            return True
        if ow and not info.get("gps"):
            o = editor_ort(info, a)
            if any((o.get(k) or "") != v for k, v in ow.items()):
                return True
    return False


def editor_oa_wirksam(pfade, ordner, eigene):
    """Schritt 339: je Foto die Ordner-Angaben, die für es gelten - so, als wären die Felder (eigene, noch nicht
    gespeichert) für „ordner“ schon gespeichert: eigene + geerbte Alben, Tags/Ort der nächsten Angabe; ein Unterordner
    mit eigenen Angaben behält seine. {pfad: angaben} (je Ordner nur einmal berechnet)."""
    je_ordner, erg = {}, {}
    for p in pfade:
        o = os.path.dirname(os.path.abspath(p))
        if o not in je_ordner:
            je_ordner[o] = ft_ordnerangaben.ordner_angaben_fuer_foto(os.path.join(o, "x.jpg"), ersatz={ordner: eigene})
        erg[p] = je_ordner[o]
    return erg


def editor_oa_betroffen(infos, aenderung, wirksam):
    """Fotos, in die „In alle Fotos …“ etwas schreiben würde (in der Reihenfolge von wirksam)."""
    return [p for p, w in wirksam.items()
            if editor_oa_offen(infos, aenderung, [p], w.get("tags", []), w.get("alben", []),
                               {k: w.get(k, "") for k in EDITOR_ORT_FELDER})
            or (infos.get(p) and ft_alben.alben_herauszunehmen(                  # Schritt 369: noch herauszunehmen
                editor_alben(infos[p], aenderung.get(p)), w.get("alben_weg"), w.get("alben")))]


def editor_oa_vormerken(info, a, w):
    """Die für das Foto geltenden Ordner-Angaben vormerken: feste Tags, Alben; den Ort nur ohne GPS (leere Felder
    lassen den vorhandenen Wert)."""
    for t in w.get("tags", []):
        editor_tag_hinzufuegen(info, a, t)
    for n in w.get("alben", []):
        editor_album_hinzufuegen(info, a, n)
    if any(w.get(k) for k in EDITOR_ORT_FELDER) and not info.get("gps"):
        eigen = editor_ort(info, a)
        editor_ort_setzen(info, a, {k: (w.get(k) or eigen.get(k, "")) for k in EDITOR_ORT_FELDER})


def editor_oa_entfernt(vorher, nachher):
    """Schritt 357 (Nutzer 13.12.2026: Album „Dezember“ aus den Ordner-Angaben gelöscht, „In die Fotos schreiben“ –
    „Nichts zu schreiben“, das Album blieb in den Fotos): welche Alben und festen Tags aus den Ordner-Angaben genommen
    wurden -> (alben, tags). Der Ort wird nie herausgenommen (er kann aus dem GPS oder von Hand stammen)."""
    vorher, nachher = vorher or {}, nachher or {}
    neu_a = {ft_alben.album_schluessel(n).lower() for n in nachher.get("alben", [])}
    neu_t = {_editor_sauber(t).lower() for t in nachher.get("tags", [])}
    alben = [n for n in vorher.get("alben", []) if ft_alben.album_schluessel(n).lower() not in neu_a]
    tags = [t for t in vorher.get("tags", []) if _editor_sauber(t).lower() not in neu_t]
    return alben, tags


def editor_oa_vereint(*angaben):
    """Schritt 358 (Nutzer-Bild 13.12.2026: „Dezember“ wieder eingetragen, gespeichert, entfernt, „In die Fotos
    schreiben“ – wieder „Nichts zu schreiben“): was seit dem Laden irgendwann in den Ordner-Angaben stand (beim Laden,
    vor jedem Speichern) -> {"alben": [...], "tags": [...]} ohne Doppelte (Groß-/Kleinschreibung egal)."""
    erg = {"alben": [], "tags": []}
    for a in angaben:
        for k in erg:
            for x in (a or {}).get(k, []):
                if str(x).lower() not in {y.lower() for y in erg[k]}:
                    erg[k].append(str(x))
    return erg


def editor_oa_herausnehmen(info, a, w, alben, tags):
    """Herausgenommene Alben/feste Tags aus dem Foto nehmen (vorgemerkt) - nur, was die für das Foto geltenden
    Ordner-Angaben (w, z. B. von weiter oben) nicht weiter verlangen. Unteralben gehen mit (wie im Lauf, Schritt 369;
    Entscheidung Nutzer 15.12.2026 - ein verbliebenes „Urlaub/Strand“ zeigte das Foto in jeder Fotoverwaltung weiter
    unter „Urlaub“). Schritt 425: auch, wenn das Foto nur das Unteralbum trägt; ein Unteralbum, das eine Ordner-Angabe
    weiter verlangt, bleibt; dazu, was in einem Unter- oder Oberordner herausgenommen ist (w „alben_weg“ - vorher stand
    „In 1 Foto schreiben“, geschrieben wurde nichts, und das gelbe „!“ blieb). True = etwas geändert."""
    w = w or {}
    bleibt_a = {ft_alben.album_schluessel(n).lower() for n in w.get("alben", [])}
    bleibt_t = {_editor_sauber(t).lower() for t in w.get("tags", [])}
    geaendert = False
    for n in list(alben) + list(w.get("alben_weg") or []):
        n = ft_alben.album_schluessel(n)
        raus = set() if not n or n.lower() in bleibt_a else \
            {x.lower() for x in ft_alben.alben_herauszunehmen(editor_alben(info, a), [n], bleibt_a)}
        if raus:
            a["alben_neu"] = [x for x in a.get("alben_neu") or [] if x.lower() not in raus]
            a["alben_weg"] = set(a.get("alben_weg") or ()) | {x.lower() for x in info.get("alben", []) if x.lower() in raus}
            geaendert = True
    for t in tags:
        if _editor_sauber(t).lower() not in bleibt_t and editor_tag_entfernen(info, a, t):
            geaendert = True
    return geaendert


def editor_oa_heraus_betroffen(infos, wirksam, alben, tags):
    """Fotos, aus denen „In die Fotos schreiben …“ herausgenommene Alben/feste Tags entfernen würde."""
    return [p for p, w in wirksam.items() if infos.get(p) and (alben or tags or (w or {}).get("alben_weg"))
            and editor_oa_herausnehmen(infos[p], editor_aenderung_neu(), w, alben, tags)]


def editor_oa_weg_namen(infos, wirksam, alben):
    """Schritt 425: alle Alben, die „In die Fotos schreiben …“ herausnimmt, für die Rückfrage: die in diesem Ordner
    herausgenommenen und die aus Unter- oder Oberordnern, soweit sie noch in Fotos stehen."""
    erg = list(alben)
    for p, w in wirksam.items():
        for n in (w or {}).get("alben_weg") or []:
            if n.lower() not in {x.lower() for x in erg} and infos.get(p) and ft_alben.alben_herauszunehmen(
                    infos[p].get("alben", []), [n], w.get("alben")):
                erg.append(n)
    return erg


def editor_alle_gelesen(infos, gesamt):
    """Schritt 392/425: Sind wirklich alle Fotos (gesamt) gelesen? Nur dann gilt „steht in allen Fotos“ bzw. „in keinem
    Foto mehr“ - und die Merkliste „herausgenommene Alben“ ist erledigt."""
    return len(infos) >= gesamt and all(infos.values())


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
    """Tag umbenennen (vorgemerkt) - auch nur die Schreibweise („thunfisch“ -> „Thunfisch“). Der neue Name kommt an den Platz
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


def editor_chips(auswahl, geschuetzt=()):
    """Schritt 298: Tags der markierten Fotos als Chips für die Anzeige (gui_stil.TagChips).
    auswahl: [(info, änderung oder None)] der markierten Fotos. Reihenfolge: die häufigsten zuerst, dann nach Namen;
    danach vorgemerkt entfernte Tags (art „weg“) und Personen (art „person“, werden hier nie geändert).
    art: „voll“ = in allen markierten Fotos, „teil“ = nur in einigen (zusatz „2/3“), „neu“ = vorgemerkt hinzugefügt;
    fett = geschützter Tag (Schutzliste). schl: „t:“/„w:“/„p:“ + Tag klein (wie früher die Zeilen der Tagliste)."""
    n = len(auswahl)
    zaehl, schreib, neu_low, weg_low, original, personen = {}, {}, set(), set(), {}, {}
    for info, a in auswahl:
        for t in editor_tags(info, a):
            zaehl[t.lower()] = zaehl.get(t.lower(), 0) + 1
            schreib.setdefault(t.lower(), t)
        neu_low |= {t.lower() for t in (a or {}).get("neu", [])}
        weg_low |= set((a or {}).get("weg", set()))
        for t in info["tags"]:
            original.setdefault(t.lower(), t)
        for x in info["personen"]:
            personen.setdefault(x.lower(), x)
    schutz = {str(t).lower() for t in geschuetzt}
    z = ft_zahlen.zahl
    chips = []
    for k in sorted(zaehl, key=lambda k: (-zaehl[k], k)):
        art = "neu" if k in neu_low else ("voll" if zaehl[k] == n else "teil")
        chips.append({"schl": "t:" + k, "text": schreib[k], "art": art, "fett": k in schutz,
                      "zusatz": f"{z(zaehl[k])}/{z(n)}" if n > 1 and zaehl[k] < n else ""})
    for k in sorted(weg_low - set(zaehl)):
        chips.append({"schl": "w:" + k, "text": original.get(k, k), "art": "weg", "fett": False, "zusatz": ""})
    for k in sorted(personen):
        chips.append({"schl": "p:" + k, "text": personen[k], "art": "person", "fett": False, "zusatz": ""})
    return chips


def editor_ort_zeile(auswahl):
    """Schritt 298: Ort der markierten Fotos als eine Zeile („Musterdorf, Bayern, Deutschland“).
    Rückgabe (text, verschieden): text "" = kein Ort eingetragen; verschieden = die Fotos haben unterschiedliche Orte
    (text ist dann leer, die Einzelheiten zeigt die Oberfläche)."""
    orte = {tuple(editor_ort(info, a).get(k, "") or "" for k in EDITOR_ORT_FELDER) for info, a in auswahl}
    if len(orte) != 1:
        return "", len(orte) > 1
    return ", ".join(w for w in next(iter(orte)) if w), False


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
    """Kurzer Text für Rückfrage und Ausgabe: „+ Thunfisch; − Karpfen; Ort Musterdorf; Beschreibung neu“."""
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
    if a.get("alben_neu"):                                                       # Schritt 329
        teile.append(ft_sprache.text("tageditor", "aenderung", "album_neu",
                                     alben=", ".join(ft_alben.album_anzeige(k) for k in a["alben_neu"])))
    if a.get("alben_weg"):
        original = {t.lower(): t for t in info.get("alben", [])}
        teile.append(ft_sprache.text("tageditor", "aenderung", "album_weg",
                                     alben=", ".join(ft_alben.album_anzeige(original.get(t, t))
                                                     for t in sorted(a["alben_weg"]))))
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
    # Schritt 454: auch wenn sich nur IPTC ändert - ein Schlagwort, das allein dort stand, ließ sich sonst nicht löschen
    if tag_aenderung and (subject_neu != subject or subject_neu != basis):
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
    tags_geaendert = bool(listen)
    # Schritt 329: Alben auf die geplanten Tag-Felder setzen - zählt NICHT als Tag-Änderung (frühere KI-Tags bleiben
    # KI-Tags; nur ein Album ins Foto zu legen, soll „Frühere KI-Tags ersetzen“ nicht aushebeln)
    if a.get("alben_neu") or a.get("alben_weg"):
        # Schritt 425: „alben_weg“ nennt jedes Album einzeln (auch die Unteralben) - was dort nicht steht, bleibt. Vorher
        # nahm „Urlaub“ ein Unteralbum mit, das die Vorschau als bleibend zeigte.
        weg_alben = a.get("alben_weg") or set()
        # Schritt 449 (Datenverlust): Schlagwörter, die nur in IPTC stehen, gehören dazu. Ohne Tag-Änderung bekam alben_listen
        # nur das XMP Subject, und IPTC:Keywords wurde daraus neu gebildet - „Nur IPTC“ war weg, nur das Album blieb.
        alben = ft_alben.alben_listen(meta, dazu=a.get("alben_neu") or [], weg=weg_alben,
                                      basis={"XMP:Subject": subject_neu if tag_aenderung else basis, **listen},
                                      bleibt=[k for k in ft_alben.alben_von(meta) if k.lower() not in weg_alben])
        if "XMP:Subject" in alben:
            if alben["XMP:Subject"] != listen.get("XMP:Subject", subject):
                listen["XMP:Subject"] = alben["XMP:Subject"]
            if ft_exiftool.iptc_moeglich(meta.get("SourceFile", "")):      # Schritt 454: auch wenn nur IPTC den Namen trug
                kw_neu = ft_exiftool.iptc_liste(alben["XMP:Subject"])
                if kw_neu != keywords:
                    listen["IPTC:Keywords"] = kw_neu
                else:                          # externe Prüfung 15.12.2026: kein veralteter Stand aus der Tag-Änderung
                    listen.pop("IPTC:Keywords", None)
        for feld, werte in alben.items():
            if feld != "XMP:Subject":
                listen[feld] = werte
    return {"listen": listen, "beschreibung": beschreibung, "ort": ort, "tags_geaendert": tags_geaendert,
            "tags": [t for t in subject_neu if t.lower() not in personen], "marker_weg": bool(a.get("marker_weg")),
            "texte_weg": list(a.get("texte_weg") or ())}


def editor_plan_leer(plan):
    return not plan["listen"] and plan["beschreibung"] is None and plan["ort"] is None and not plan.get("marker_weg") \
        and not plan.get("texte_weg")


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
    for name in plan.get("texte_weg") or ():
        args += [f"-{feld}=" for feld in FREMDE_TEXTFELDER[name] if mit_iptc or not feld.startswith("IPTC:")]
    if plan.get("marker_weg"):                       # Schritt 532: nur Fotiquetas eigenen Vermerk, fremde Verläufe bleiben
        args.append(f"-XMP:HistorySoftwareAgent-={E.MARKER}")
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
        p = ft_zahlen.ki_datei(ordner)
        if cache is not None and not os.path.isfile(p):       # eben angelegtes Protokoll steht erst im Merker
            p = next((c for c in (os.path.join(ordner, n) for n in (ft_zahlen.KI_DATEI_NEU, ft_zahlen.KI_DATEI_ALT)) if c in cache), p)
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
        # externe Prüfung 15.12.2026: ebenso die TagsList-Pfade der gelöschten festen Tags
        if neu.get("feste_tl"):
            feste_klein = {str(t).lower() for t in neu["feste"]}
            neu["feste_tl"] = [p for p in neu["feste_tl"] if str(p).split("/")[-1].strip().lower() in feste_klein]
    return neu


def editor_oa_eintrag(eintrag, plan, meta, feste):
    """Schritt 425 (Code-Durchsicht): Protokolleintrag nach „In die Fotos schreiben …“ - wie im Lauf: frühere KI-Tags bleiben
    KI-Tags, die festen Tags der Ordner-Angaben sind als solche gemerkt (samt TagsList-Pfad; fallen sie später aus den
    Angaben, nimmt der Lauf sie heraus). Vorher galten danach ALLE Tags des Fotos als eigene: „Frühere KI-Tags ersetzen“
    wirkte nicht mehr, die Tags des alten Modells blieben neben denen des neuen stehen."""
    neu = dict(eintrag) if isinstance(eintrag, dict) else {"subject": [], "tagslist": [], "status": "done"}
    neu["zeit"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    da = {t.lower() for t in plan["tags"]}
    neu["feste"] = ft_tags.vereinige_tags([], [t for t in list(neu.get("feste") or []) + list(feste or [])
                                               if str(t).lower() in da])
    # neue Ortstags zählen wie im Lauf zu den ersetzbaren: ändert sich der Ort in den Angaben, tauscht sie der nächste Lauf
    orte = {str(v).lower() for v in (plan["ort"] or {}).values() if v} - {t.lower() for t in neu["feste"]}
    hatte = {t.lower() for t in ft_tags.als_liste(meta.get("Subject")) + ft_tags.als_liste(meta.get("Keywords"))}
    neu["subject"] = ft_tags.vereinige_liste(neu.get("subject") or [], [t for t in plan["tags"] if t.lower() in orte - hatte])
    pfade_neu = plan["listen"].get("XMP:TagsList")
    if pfade_neu is not None:
        vorher, klein = set(ft_tags.als_liste(meta.get("TagsList"))), {t.lower() for t in neu["feste"]}

        def blatt(p):
            return p.split("/")[-1].strip().lower()
        pfade = [p for p in pfade_neu if blatt(p) in klein and (p in (neu.get("feste_tl") or []) or p not in vorher)]
        neu.pop("feste_tl", None)
        if pfade:
            neu["feste_tl"] = pfade
        neu["tagslist"] = ft_tags.vereinige_liste(neu.get("tagslist") or [],
                                                  [p for p in pfade_neu if blatt(p) in orte and p not in vorher])
    return neu


# ------------------------------------------------------------------ Schreiben
def editor_schreiben(ordner, aenderungen, infos=None, fortschritt=print, abbruch=lambda: E.ABBRUCH_ANGEFORDERT,
                     art=None, feste=None):
    """Schreibt die vorgemerkten Änderungen {pfad: aenderung} in die Fotos - mit Lauf-Sicherung (eigener Eintrag
    „Tag-Editor“ im Reiter „Sicherungen“, rückgängig machbar). „Stoppen“ wirkt vor dem nächsten Foto.
    art (Schritt 396): Herkunft für die Spalte „Art“, z. B. ft_sicherung.ART_ORDNERANGABEN; Standard „Tag-Editor“.
    feste (Schritt 425): {Pfad: feste Tags der Ordner-Angaben} - „In die Fotos schreiben …“, siehe editor_oa_eintrag.
    Gibt (ok, fehler, geschriebene_pfade) zurück; geschriebene Fotos haben danach keine offenen Änderungen mehr."""
    pfade = sorted((p for p, a in aenderungen.items() if not editor_leer(a)), key=lambda p: p.lower())
    if not pfade:
        return 0, 0, []
    hierarchie = editor_hierarchie(infos) if infos else {}
    ft_sicherung.starte_lauf_sicherung(ft_sicherung.MODELL_TAGEDITOR, schreibt_immer=True,
                                       art=art or ft_sicherung.ART_TAGEDITOR)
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
                if feste is not None:              # Schritt 425: Foto mit Marker, aber ohne Eintrag (Kopie) - so lassen
                    eintrag_schreiben = plan["tags_geaendert"] and p_pfad is not None and (
                        isinstance(eintrag, dict) or not editor_braucht_eintrag(meta))
                if plan.get("marker_weg"):         # Schritt 532: Tags geleert - kein neuer Eintrag für Fotos, die keinen haben
                    eintrag_schreiben = eintrag_schreiben and isinstance(eintrag, dict)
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
                                                      schl, editor_neuer_eintrag(eintrag, plan) if feste is None else
                                                      editor_oa_eintrag(eintrag, plan, meta, feste.get(pfad)))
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
                if isinstance(e, ft_sicherung.SicherungPlatzFehlt):      # Schritt 393: die übrigen gar nicht versuchen
                    fehler += len(pfade) - nr
                    break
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


def tags_vorhanden(ordner, abbruch=None, fortschritt=None):
    """Schritt 532: Fotos im Bilderordner samt Unterordnern, die Tags oder eine Beschreibung haben -> ({Pfad: info}, Zahl
    aller Fotos, Zahl der Fotos nur in der Cloud - die werden nicht heruntergeladen)."""
    import ft_nacharbeiten
    alle = editor_dateien(ordner, mit_unter=True, abbruch=abbruch)
    hier = []
    for p in alle:
        try:
            if not ft_nacharbeiten._nur_online(os.stat(p)):
                hier.append(p)
        except OSError:
            pass
    infos = editor_lies_dateien(hier, abbruch, lambda n, g, _teil: fortschritt(n, g) if fortschritt else None,
                                dazu=FREMDE_TEXTFELDER)
    return {p: i for p, i in infos.items() if ft_tags.hat_sach_tags_oder_beschreibung(i["meta"]) or fremde_texte_von(i["meta"])}, len(alle), len(alle) - len(hier)


def editor_tags_leeren(ordner, pfade, fortschritt=print, abbruch=lambda: E.ABBRUCH_ANGEFORDERT, gelesen=None):
    """Schritt 530 (Nutzer 28.12.2026: „‚Vorhandene Tags löschen‘. Damit es neu getaggt werden kann“ – „natürlich ohne
    GPS-Koordinaten“): Tags und Beschreibung entfernen - mit Lauf-Sicherung, rückgängig machbar. GPS, Ort, Aufnahmedatum,
    Alben, Personen und Haustiere bleiben. Im KI-Protokoll fällt das Modell weg, sonst übersprünge der nächste Lauf das
    Foto als „schon mit diesem Modell getaggt“. -> (ok, fehler)
    Schritt 540: „Stoppen“ wirkt schon beim Einlesen (dann (0, 0), nichts geändert); gelesen(nr, gesamt) nach jedem Paket."""
    try:
        infos = editor_lies_dateien(pfade, abbruch, lambda n, g, _teil: gelesen(n, g) if gelesen else None, dazu=FREMDE_TEXTFELDER)
    except ft_exiftool.ExifToolAbgebrochen:
        return 0, 0
    aenderungen, fehlt = {}, len(pfade) - len(infos)
    for p, info in infos.items():
        a, bleibt = editor_aenderung_neu(), ft_tags.personennamen_von(info["meta"])        # samt Tieren und Alben
        for tag in info["tags"]:
            if tag.lower() not in bleibt:
                editor_tag_entfernen(info, a, tag)
        editor_beschreibung_setzen(info, a, "")
        a["texte_weg"] = fremde_texte_von(info["meta"])
        a["marker_weg"] = any(E.MARKER in str(x) for x in ft_tags.als_liste(info["meta"].get("HistorySoftwareAgent")))
        aenderungen[p] = a
    _, fehler, fertig = editor_schreiben(ordner, aenderungen, infos, fortschritt, abbruch)
    fertig = set(fertig) | {p for p, a in aenderungen.items() if editor_leer(a)}
    protokolle, beruehrt = {}, set()
    for p in sorted(fertig):
        p_pfad, schl, eintrag = editor_protokoll_fuer(p, protokolle)
        if isinstance(eintrag, dict) and eintrag.get("modell"):
            neu = {k: v for k, v in eintrag.items() if k != "modell"}
            ft_protokoll.merke_ki_eintrag({"protokoll_pfad": p_pfad, "protokoll": protokolle[p_pfad]}, schl, neu)
            beruehrt.add(p_pfad)
    for p in sorted(beruehrt):
        try:
            ft_protokoll.kompaktiere_ki_protokoll(protokolle[p], p)
        except OSError:
            pass                                    # gerade gesperrt: das Journal bleibt und gilt weiter
    return len(fertig), fehler + fehlt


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
    if ft_zahlen.datei_gesperrt(p):                  # Schritt 454: sonst gingen alle übrigen Einstellungen verloren
        return
    d = _lies_editor_einstellungen()
    d[schluessel] = wert
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        ft_zahlen.ersetze_sicher(p + ".tmp", p)           # Schritt 564: kurz gesperrt - wiederholen
    except OSError:
        pass
