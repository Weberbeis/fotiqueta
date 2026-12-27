"""
Fotiqueta V26.12.27 (Deutsch, Englisch, Spanisch: Oberfläche, Sprache der Tags, Anleitung; früher „Foto-Tagger“)
KI-Verschlagwortung mit LM Studio oder Ollama (lokal) + ExifTool + optionaler Ortsauflösung
+ konsistentem Tag-Vokabular (Bestand, Hauptkategorien & Synonyme) + lokaler Gesichts- und Haustiererkennung.

Version V26.12.27, freigegeben am 27.12.2026 (V26.11.20 = Schritt 1-25, V26.11.21 = Schritt 26-41, V26.11.22 = Schritt 42-46, V26.11.23 = Schritt 47-68, V26.11.24 = Schritt 69-123, V26.11.28 = Schritt 124-185, V26.11.29 = Schritt 186-202, V26.11.30 = Schritt 203-209, V26.12.01 = Schritt 210-253, V26.12.06 = Schritt 254-271, V26.12.08 = Schritt 272-294, V26.12.18 = Schritt 295-461, V26.12.20 = Schritt 462-498, V26.12.22 = Schritt 499-507, V26.12.27 = Schritt 508-518).
Anleitung: Ordner Anleitung/de, /en, /es (Einstieg 00_Uebersicht.pdf, Release-Notes Release_Notes.pdf)
(Quelltexte der PDFs: gleichnamige .md-Dateien)

Entwicklungsverlauf (intern, wird nicht veröffentlicht): Entwicklungsverlauf.md

Benötigt:  pip install openai pillow geopy numpy onnxruntime   (feste Versionen für den Bau: requirements-build.txt)
"""
import os
import re
import sys
import argparse
import csv
import json
from collections import Counter
from datetime import datetime
import gc
import types
import time as _time                  # Schritt 484: Warten in der Pause

VERSION = "26.12.27"

# --- Module des Kerns (seit Schritt 48) --------------------------------------------------------------------------
# Der Kern ist auf Module verteilt: ft_einstellungen, ft_exiftool, ft_sicherung, ft_protokoll, ft_bibliotheken, ft_tags, ft_ort, ft_ki,
# ft_bildpruefung (ab Schritt 49).
# Oberfläche und Tests sprechen weiterhin nur den Kern an (ft.KI_MIN_TAGS = 0, ft.run_exiftool = Attrappe, ft.X lesen).
# Damit das überall ankommt, ist der Kern eine "Fassade":
#   - Lesen (ft.NAME): Steht NAME nicht im Kern selbst, wird er im zuständigen Modul gelesen - immer der aktuelle Wert.
#   - Setzen (ft.NAME = Wert): wird in jedes Modul geschrieben, in dem NAME steht. Steht er nirgends (z. B. ft.open in
#     einem Test), in alle Module - genau wie früher, als alles in einer Datei stand. Löschen (del ft.NAME) ebenso.
# In den Modulen selbst steht jeder Name nur einmal: Einstellungen werden als E.NAME gelesen, Funktionen anderer Module
# als ft_modul.name aufgerufen. Bei jedem Laden des Kerns werden die Module frisch geladen (eigener Zustand je Kern).
_HIER = os.path.dirname(os.path.abspath(__file__))
if _HIER not in sys.path:
    sys.path.insert(0, _HIER)
_MODULNAMEN = ('ft_einstellungen', 'ft_exiftool', 'ft_sicherung', 'ft_protokoll', 'ft_bibliotheken', 'ft_tags', 'ft_ort', 'ft_ki',
               'ft_bildpruefung', 'ft_zahlen', 'ft_problemfotos', 'ft_rechtschreibung', 'ft_gesichter',
               'ft_verknuepfung', 'ft_ordnerangaben', 'ft_tageditor', 'ft_tiere', 'ft_sprache', 'ft_nacharbeiten',
               'ft_ausgabe', 'ft_inhalt', 'ft_beispielfotos', 'ft_uebersicht', 'ft_alben',
               'ft_verzeichnis', 'ft_pruefung')
for _n in _MODULNAMEN:
    sys.modules.pop(_n, None)
# Schritt 229, Nachtrag (EXE-Test: „Die Sprache ändert sich nicht“): die Programmsprache GLEICH NACH dem Neuladen
# lesen - vorher stand das in Fotiqueta.py vor dem Laden des Kerns, und das frisch geladene ft_sprache begann wieder
# mit Deutsch. Alle folgenden Module (und die Oberfläche) lesen ihre Texte danach in der gewählten Sprache.
import ft_sprache
ft_sprache.waehle_aus_einstellungen()
import ft_einstellungen as E
E.VERSION = VERSION   # die Versionsnummer steht für die Hilfsskripte im Kern
import ft_inhalt        # Schritt 236: Sprache der Tags (inhalt\<kürzel>\…) - nur als ft_inhalt.NAME (nicht in _MODULE)
ft_inhalt.waehle_aus_einstellungen()
import ft_exiftool
import ft_sicherung
import ft_protokoll
import ft_bibliotheken
import ft_tags
import ft_ort
import ft_ki
import ft_bildpruefung
import ft_zahlen
import ft_problemfotos
import ft_rechtschreibung
import ft_gesichter
import ft_verknuepfung
import ft_ordnerangaben
import ft_tageditor
import ft_tiere   # Schritt 186: bewusst NICHT in _MODULE - seine Namen spiegeln ft_gesichter (verfuegbar, ABSTAND …);
#                   nur als ft_tiere.NAME ansprechen. In _MODULNAMEN, damit es mit ft_gesichter neu geladen wird.
import ft_sprache        # Schritt 205: Texte aus sprachen\<kürzel>\<modul>.json - nur als ft_sprache.NAME
import ft_ausgabe       # Schritt 211: Ausgabezeilen mit Kennung - nur als ft_ausgabe.NAME (nicht in _MODULE)
import ft_nacharbeiten   # Schritt 205: ebenso nicht in _MODULE (Namen wie GRUPPEN gibt es schon) - ft_nacharbeiten.NAME
import ft_beispielfotos  # Schritt 296: Beispielfotos holen/löschen - nicht in _MODULE, nur ft_beispielfotos.NAME
import ft_uebersicht    # Schritt 328: Lauf-Übersicht (HTML) - nicht in _MODULE, nur ft_uebersicht.NAME
import ft_verzeichnis   # Schritt 333: Inhaltsverzeichnis (HTML je Ordner) - nicht in _MODULE
import ft_alben         # Schritt 329: Alben als Tags („Album/Name“) - nicht in _MODULE, nur ft_alben.NAME
_MODULE = (E, ft_exiftool, ft_sicherung, ft_protokoll, ft_bibliotheken, ft_tags, ft_ort, ft_ki, ft_bildpruefung,
           ft_zahlen, ft_problemfotos, ft_rechtschreibung, ft_gesichter, ft_verknuepfung, ft_ordnerangaben,
           ft_tageditor)


def __getattr__(name):
    """ft.NAME lesen, wenn NAME in einem Modul steht (PEP 562)."""
    for m in _MODULE:
        if name in m.__dict__:
            return m.__dict__[name]
    raise AttributeError(f"Fotiqueta_kern hat kein Attribut {name!r}")


class _Fassade(types.ModuleType):
    """ft.NAME = Wert / del ft.NAME an die Module weitergeben (siehe oben)."""
    def __setattr__(self, name, wert):
        ziele = [m for m in _MODULE if name in m.__dict__]
        if name in self.__dict__ or not ziele:
            super().__setattr__(name, wert)
        for m in ziele or _MODULE:
            setattr(m, name, wert)

    def __delattr__(self, name):
        gefunden = name in self.__dict__
        if gefunden:
            super().__delattr__(name)
        for m in _MODULE:
            if name in m.__dict__:
                delattr(m, name)
                gefunden = True
        if not gefunden:
            raise AttributeError(name)


def _eigenes_modul():
    """Das Modulobjekt dieses Kerns (Tests laden ihn auch unter anderem Namen, ohne Eintrag in sys.modules)."""
    for o in gc.get_referrers(globals()):
        if isinstance(o, types.ModuleType) and o.__dict__ is globals():
            return o
    raise RuntimeError("Modulobjekt des Kerns nicht gefunden")


_eigenes_modul().__class__ = _Fassade


# ----------------------------------------------------------------------------
# Verarbeitung
# ----------------------------------------------------------------------------
def _kt_text(*pfad, **werte):
    """Schritt 225 (Regel 8): Ausgabe des Tagging-Laufs (sprachen\\<sprache>\\kern.json). Die CSV-Werte (Status,
    Hinweis, Ortsdaten_Status) bleiben deutsch - sie werden über status_anzeige angezeigt."""
    return ft_sprache.text("kern", *pfad, **werte)


def status_anzeige(status):
    """Anzeige eines CSV-Status („Fehler KI“, „Übersprungen“ …) in der Programmsprache; Unbekanntes bleibt."""
    return ft_sprache.text("kern", "status", status, ersatz=status)


def ordner_angaben_fehlen(meta, angaben, gps_str):
    """Schritt 360: Fehlt dem Foto etwas aus den Ordner-Angaben? (fester Tag, Album, bei Fotos ohne GPS der Ort)"""
    angaben = angaben or {}
    da = {t.lower() for t in ft_tags.extrahiere_vorhandene_tags(meta)}
    if any(str(t).lower() not in da for t in angaben.get("tags", [])):
        return True
    alben = {str(k).lower() for k in ft_alben.alben_von(meta)}
    if any(ft_alben.album_schluessel(n).lower() not in alben for n in angaben.get("alben", [])):
        return True
    # Schritt 369: herausgenommenes Album noch drin
    if ft_alben.alben_weg_im_foto(meta, angaben.get("alben_weg"), angaben.get("alben")):
        return True
    ort = ft_ordnerangaben.ordner_angaben_ort(angaben)
    if ort and not gps_str:
        datei = ft_tags.ort_aus_datei(meta)
        return any(ort.get(f) and ft_tags.text_aus(ort[f]) != datei[f] for f in ("ort", "bundesland", "land"))
    return False


def ordner_angaben_offen_nach_ruecknahme(pfade):
    """Schritt 428 (Nutzer 17.12.2026): nach „Rückgängig“ bzw. „Wiederherstellen“ die Fotos lesen - fehlen ihnen jetzt die
    Ordner-Angaben, beim Ordner, von dem sie stammen, als offen merken (gelbes „!“). Es zählt, was wirklich im Foto steht:
    nimmt man nur Namen aus „Gesichter“ zurück, bleibt alles erledigt. -> Anzahl Ordner, in denen etwas offen ist."""
    ft_ordnerangaben.ordner_angaben_cache_leeren()
    gefunden = {}                                              # Ordner -> Felder

    def zu_pruefen(p):
        """[(Feld, Ordner der Angabe, nur diese Angabe)] - ohne das, was schon als offen feststeht."""
        a = ft_ordnerangaben.ordner_angaben_fuer_foto(p)
        erg = [("alben", o, {"alben": [n]}) for n, o in zip(a["alben"], a["quelle_alben"])]
        if a["tags"]:
            erg.append(("tags", a["quelle_tags"], {"tags": a["tags"]}))
        if ft_ordnerangaben.ordner_angaben_ort(a):
            erg.append(("ort", a["quelle_ort"], {k: a[k] for k in ft_ordnerangaben.ORDNER_ANGABEN_FELDER}))
        return [(f, o, d) for f, o, d in erg if f not in gefunden.get(o, ())]
    offen = sorted({os.path.normpath(p) for p in pfade if os.path.isfile(p)})
    while offen:                                               # in Paketen: meist steht nach dem ersten alles fest
        offen = [p for p in offen if zu_pruefen(p)]
        paket, offen = offen[:200], offen[200:]
        for p, info in (ft_tageditor.editor_lies_dateien(paket, paket=200) if paket else {}).items():
            meta = info["meta"]
            for feld, ordner, angaben in zu_pruefen(p):
                if ordner_angaben_fehlen(meta, angaben, _gps_vorhanden(meta)):
                    gefunden.setdefault(ordner, set()).add(feld)
    for ordner, felder in gefunden.items():
        try:
            ft_ordnerangaben.ordner_angaben_als_offen_merken(ordner, felder)
        except OSError:                                        # Ordner nicht beschreibbar: dann ohne Merkmal
            pass
    return len(gefunden)


def nur_ordner_angaben_im_foto(meta, angaben):
    """Schritt 425 (Code-Durchsicht): Hat das Foto außer festen Tags und Ort der Ordner-Angaben nichts, was als getaggt
    zählt? Seit Schritt 424 bekommen auch Fotos die Angaben, die die KI nicht taggen konnte, und „In die Fotos schreiben …“
    geht schon vor dem ersten Lauf - mit „Alle bereits getaggten Bilder überspringen“ hätte die KI sie nie (mehr) gesehen."""
    namen = [str(t) for t in (angaben or {}).get("tags", [])]
    namen += [angaben[k] for k in ft_ordnerangaben.ORDNER_ANGABEN_FELDER if (angaben or {}).get(k)]
    if not namen or ft_tags.text_aus(meta.get("Description") or meta.get("Caption-Abstract")):
        return False
    erlaubt = {v.lower() for n in namen for v in (n, n.replace("/", "-").replace("|", "-"),
                                                  ft_exiftool.kuerze_bytes(n, E.IPTC_GRENZEN["Keywords"]))}
    return all(t.lower() in erlaubt for t in ft_tags.extrahiere_vorhandene_tags(meta, nur_sach_tags=True))


def _gps_vorhanden(meta):
    """Hat das Foto brauchbare GPS-Daten? (0, 0 ist ein Platzhalter) - dann gilt der Ort der Ordner-Angaben nicht."""
    lat, lon = meta.get("GPSLatitude"), meta.get("GPSLongitude")
    return lat is not None and lon is not None and not ft_ort.ist_gps_platzhalter(lat, lon)


def _schon_getaggt(pfad, meta):
    """Schritt 433: zählt das Foto unter „Mit Tags“? Nur der Ort bzw. feste Tags aus den Ordner-Angaben zählen nicht - wie
    beim Überspringen (425) und in „Ordner prüfen“ (430)."""
    return bool(ft_tags.hat_sach_tags_oder_beschreibung(meta)
                and not nur_ordner_angaben_im_foto(meta, ft_ordnerangaben.ordner_angaben_fuer_foto(pfad)))


def _angaben_wie_beim_start(start, ordner, angaben, ohne):
    """Schritt 402: Sind die Angaben noch die vom Start des Laufs? ohne = Merkliste, die der Lauf selbst pflegt."""
    if start is None:
        return True
    alt = start.get(ordner)
    return alt is not None and {k: v for k, v in alt.items() if k != ohne} == {k: v for k, v in angaben.items() if k != ohne}


def _geschrieben_im_lauf(zeile):
    """Hat der Lauf dieses Foto geschrieben - getaggt oder (ohne KI) mit den Ordner-Angaben?"""
    return zeile.get("Status") == "Aktualisiert" or ft_ordnerangaben.ordner_angaben_nachgetragen(zeile)


def _fotos_nach_lauf(alle_meta, zeilen):
    """Schritt 425: [(Pfad, normierter Pfad, Metadaten vor dem Lauf, im Lauf geschrieben?)] - einmal für alle Ordner (bei
    17.000 Fotos und vielen Ordnern mit Angaben dauerte das Normieren je Ordner Sekunden)."""
    def norm(p):
        return os.path.normcase(os.path.abspath(p))
    fertig = {norm(z["Vollstaendiger_Pfad"]) for z in zeilen if z.get("Vollstaendiger_Pfad") and _geschrieben_im_lauf(z)}
    return [(p, pn, m, pn in fertig) for p, pn, m in ((p, norm(p), m) for p, m in alle_meta.items())]


def ordner_angaben_offen_nach_lauf(alle_meta, zeilen, start=None):
    """Schritt 402: Nach dem Lauf das Merkmal „noch nicht in den Fotos“ eines Ordners löschen, wenn jedem Foto darunter
    vorher nichts fehlte oder der Lauf es geschrieben hat. start: siehe ordner_angaben_entfernt_nach_lauf."""
    basis = os.path.normcase(os.path.abspath(E.BILD_ORDNER))
    fotos = None
    for o, a in ft_ordnerangaben.ordner_angaben_liste(E.BILD_ORDNER):
        on = os.path.normcase(os.path.abspath(o))
        if not (a.get("offen") or ft_ordnerangaben.ordner_angaben_stand(o) is False) \
                or not ft_ordnerangaben.ordner_angaben_liegt_unter(on, basis) \
                or not _angaben_wie_beim_start(start, on, a, "alben_entfernt"):
            continue
        fotos = _fotos_nach_lauf(alle_meta, zeilen) if fotos is None else fotos
        offen = False
        for p, pn, m, geschrieben in fotos:
            if geschrieben or not ft_ordnerangaben.ordner_angaben_liegt_unter(pn, on):
                continue
            if ordner_angaben_fehlen(m, ft_ordnerangaben.ordner_angaben_fuer_foto(p), _gps_vorhanden(m)):
                offen = True
                break
        if not offen:
            try:
                ft_ordnerangaben.ordner_angaben_offen_erledigt(o)
            except OSError:
                pass


def ordner_angaben_entfernt_nach_lauf(alle_meta, zeilen, start=None):
    """Schritt 369: Nach dem Lauf die Merkliste „herausgenommene Alben“ eines Ordners leeren, wenn kein Foto darunter
    sie mehr trägt - jedes Foto, das eines hatte, wurde in diesem Lauf geschrieben. Nur für Ordner im Bilderordner
    (der Lauf sah alle ihre Fotos); sonst bleibt die Liste für den nächsten Lauf bzw. „In die Fotos schreiben …“.
    Schritt 402: start = {Ordner: Angaben beim Start des Laufs} - was während des Laufs geändert wurde, bleibt offen:
    die schon vorher geschriebenen Fotos haben es nicht bekommen."""
    basis = os.path.normcase(os.path.abspath(E.BILD_ORDNER))
    fotos = None
    for o, a in ft_ordnerangaben.ordner_angaben_liste(E.BILD_ORDNER):
        on = os.path.normcase(os.path.abspath(o))
        if not a.get("alben_entfernt") or not ft_ordnerangaben.ordner_angaben_liegt_unter(on, basis):   # Schritt 375
            continue
        if not _angaben_wie_beim_start(start, on, a, "offen"):
            continue
        weg = {k.lower() for k in a["alben_entfernt"]}
        fotos = _fotos_nach_lauf(alle_meta, zeilen) if fotos is None else fotos
        offen = False
        for p, pn, m, geschrieben in fotos:
            if geschrieben or pn == on or not ft_ordnerangaben.ordner_angaben_liegt_unter(pn, on):
                continue
            wirksam = ft_ordnerangaben.ordner_angaben_fuer_foto(p)
            noch = [w for w in wirksam.get("alben_weg", []) if w.lower() in weg]
            if ft_alben.alben_weg_im_foto(m, noch, wirksam.get("alben")):
                offen = True
                break
        if not offen:
            try:
                ft_ordnerangaben.ordner_angaben_entfernt_erledigt(o)
            except OSError:
                pass


def verarbeite_bild(pfad, meta, modell, prompt_text, kontext, nr, gesamt, ausgelassen=None):
    """Ein Foto des Laufs bearbeiten -> CSV-Zeile. ausgelassen (Schritt 424): (Status, Ausgabetext, Stufe) eines Fotos, das die
    KI nicht taggen konnte - es bekommt dann nur noch die Ordner-Angaben (zweiter Durchgang, siehe auslassen)."""
    vokabular_map = kontext["vokabular_map"]
    rel_pfad = os.path.relpath(pfad, E.BILD_ORDNER)
    schluessel = ft_protokoll.protokoll_schluessel(pfad)
    vorhandene_tags = ft_tags.extrahiere_vorhandene_tags(meta)
    vorhandene_beschr = ft_tags.text_aus(meta.get("Description") or meta.get("Caption-Abstract"))
    et_status, et_details = ft_exiftool.pruefe_exiftool_marker(meta)
    lat, lon = meta.get("GPSLatitude"), meta.get("GPSLongitude")
    gps_platzhalter = lat is not None and lon is not None and ft_ort.ist_gps_platzhalter(lat, lon)   # Schritt 139
    if gps_platzhalter:
        lat = lon = None                                   # GPS 0, 0 = Platzhalter: wie ein Foto ohne GPS behandeln
    gps_str = f"{lat}, {lon}" if (lat is not None and lon is not None) else ""
    praefix = f"[{ft_zahlen.zahl(nr)}/{ft_zahlen.zahl(gesamt)}]"

    def bild_zeile(text, stufe=None, bearbeitet=False):
        """Schritt 211: Zeile zu diesem Bild mit Kennung (Fortschritt, Farbe, Probelauf zählt „bearbeitet“)."""
        ft_ausgabe.zeile(f"{praefix} {text}", art="bild", nr=nr, gesamt=gesamt, bearbeitet=bearbeitet, stufe=stufe)
    angaben = ft_ordnerangaben.ordner_angaben_fuer_foto(pfad)             # Schritt 114: feste Tags + Ort je Ordner

    zeile = {
        "Zeitpunkt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Bereits_mit_ExifTool_bearbeitet": et_status,
        "ExifTool_Marker_Details": et_details,
        "Ordner": os.path.dirname(rel_pfad) or ".",
        "Dateiname": os.path.basename(pfad),
        "Vorher_Beschreibung": vorhandene_beschr,
        "Vorher_Tags_und_Personen": ", ".join(vorhandene_tags),
        "Neu_Beschreibung": "", "Gesamte_Bereinigte_Tags": "",
        "KI_Tags_neu": "", "KI_Tags_entfernt": "", "digiKam_TagsList_neu": "",
        "GPS_Koordinaten": gps_str,
        "Ermittelter_Ort": "", "Ermitteltes_Bundesland": "", "Ermitteltes_Land": "",
        # Schritt 83: warum (k)ein Ort ermittelt wurde - leere Ortsspalten sahen sonst wie ein Fehler aus
        "Ortsdaten_Status": "nicht abgefragt" if gps_str else "kein GPS im Foto",
        "Vollstaendiger_Pfad": pfad, "Hinweis": "GPS 0, 0 (Platzhalter) ignoriert" if gps_platzhalter else "",
        "Modell": modell or "", "KI_Antwort_Tags": "",
    }

    def fertig(status, ortsdaten=None, **extra):
        zeile["Status"] = status
        if ortsdaten:
            zeile["Ermittelter_Ort"] = ortsdaten["ort"]
            zeile["Ermitteltes_Bundesland"] = ortsdaten["bundesland"]
            zeile["Ermitteltes_Land"] = ortsdaten["land"]
        zeile.update(extra)
        return zeile

    def ort_aus_gps():
        """Ort zu den Koordinaten (None, wenn aus oder nicht gefunden); Grund in Ortsdaten_Status (Schritt 83)."""
        daten = ft_ort.ermittle_ortsdaten(lat, lon) if E.GPS_ZU_ORT_AUFLOESEN else None
        zeile["Ortsdaten_Status"] = ("Ortsauflösung aus" if not E.GPS_ZU_ORT_AUFLOESEN else "Ort ermittelt" if daten
                                     else "abgeschaltet nach Fehlern" if ft_ort.geo_abgeschaltet
                                     else "kein Ort gefunden" if ft_ort.letzte_ursache == "kein Ort"   # Schritt 139
                                     else "ohne Ergebnis")
        return daten

    def auslassen(status, text, stufe="warnung", **extra):
        """Schritt 424 (Nutzertest 16.12.2026: Album „November“ fehlte in 3 von 145 Fotos, das gelbe „!“ blieb auch nach dem
        nächsten Lauf): die KI kann dieses Foto nicht taggen (unscharf, zu wenige Tags) - Album, feste Tags und Ort aus den
        Ordner-Angaben gelten aber für den ganzen Ordner und werden trotzdem geschrieben, ohne KI-Tags und Beschreibung."""
        if E.NUR_VERGLEICHEN or not ordner_angaben_fehlen(meta, angaben, gps_str):
            bild_zeile(_kt_text("bild", "bleibt", grund=text), stufe=stufe)
            return fertig(status, ortsdaten, **extra)        # Schritt 425: mit „vor der KI“ ist der Ort schon ermittelt
        z = verarbeite_bild(pfad, meta, modell, prompt_text, kontext, nr, gesamt, ausgelassen=(status, text, stufe))
        hinweise = [h for t in (extra.get("Hinweis", zeile["Hinweis"]), z["Hinweis"]) for h in t.split("; ") if h]
        z["Hinweis"] = "; ".join(dict.fromkeys(hinweise))               # Schritt 425: nichts doppelt („GPS 0, 0 …“)
        z["KI_Antwort_Tags"], z["Modell"] = zeile["KI_Antwort_Tags"], zeile["Modell"]
        # Schritt 425: was die KI gesagt hat, bleibt im Bericht und in „Problemfotos“ zu sehen (wie ohne Ordner-Angaben)
        if extra.get("Neu_Beschreibung"):
            z["Neu_Beschreibung"] = extra["Neu_Beschreibung"]
        if ortsdaten and not z["Ermittelter_Ort"]:
            z.update(Ortsdaten_Status=zeile["Ortsdaten_Status"], Ermittelter_Ort=ortsdaten["ort"],
                     Ermitteltes_Bundesland=ortsdaten["bundesland"], Ermitteltes_Land=ortsdaten["land"])
        return z

    hat_inhalt = ft_tags.hat_sach_tags_oder_beschreibung(meta)   # Gesichter/Personen allein zählen nicht

    if E.NUR_ANALYSIEREN:
        status = "Vorhanden (Analyse)" if hat_inhalt else "Leer (Analyse)"
        bild_zeile(_kt_text("bild", "analyse_vorhanden" if hat_inhalt else "analyse_leer", marker=et_status, pfad=rel_pfad))
        return fertig(status)

    if angaben.get("unlesbar") and not E.NUR_VERGLEICHEN:
        # Schritt 425 (Code-Durchsicht): die Datei mit den Ordner-Angaben ist da, aber (z. B. während OneDrive/Nextcloud sie
        # festhält) nicht zu lesen. Als „keine Angaben“ nahm der Lauf die festen Tags heraus - lieber dieses Foto auslassen
        datei = os.path.join(os.path.basename(os.path.dirname(angaben["unlesbar"])), os.path.basename(angaben["unlesbar"]))
        bild_zeile(_kt_text("bild", "angaben_unlesbar", pfad=rel_pfad, datei=datei), stufe="fehler")
        return fertig(f"Fehler Bild: Ordner-Angaben nicht lesbar ({datei})")

    if E.EXIFTOOL_MARKER_UEBERSPRINGEN and not ausgelassen and et_status == "Ja":
        bild_zeile(_kt_text("bild", "marker", pfad=rel_pfad), stufe="warnung")
        return fertig("Übersprungen (ExifTool-Marker vorhanden)")

    # Schritt 360 (Nutzer 13.12.2026, Variante A: „Gilt ab dem nächsten Lauf“ soll stimmen): übersprungene Fotos
    # bekommen trotzdem die Ordner-Angaben (feste Tags, Alben, Ort ohne GPS) - ohne KI, nur wenn etwas fehlt; die
    # KI-Tags und die Beschreibung bleiben, wie sie sind. Ohne fehlende Angaben bleibt das Foto unberührt.
    oa_nachtragen, ortsdaten = None, None
    if ausgelassen:
        oa_nachtragen, oa_text, oa_stufe = ausgelassen
    elif E.BEREITS_GETAGGTE_UEBERSPRINGEN and hat_inhalt and not nur_ordner_angaben_im_foto(meta, angaben):
        if E.NUR_VERGLEICHEN or not ordner_angaben_fehlen(meta, angaben, gps_str):
            bild_zeile(_kt_text("bild", "getaggt", pfad=rel_pfad), stufe="warnung")
            return fertig("Übersprungen (bereits getaggt / digiKam)")
        oa_nachtragen, oa_text, oa_stufe = ("Übersprungen (bereits getaggt / digiKam)",
                                            _kt_text("bild", "getaggt", pfad=rel_pfad), "warnung")

    if oa_nachtragen is None and E.GLEICHES_MODELL_UEBERSPRINGEN and not E.NUR_VERGLEICHEN and modell:
        eintrag = kontext["protokoll"].get(schluessel)
        if isinstance(eintrag, dict) and eintrag.get("status") == "done" and \
                str(eintrag.get("modell") or "").lower() == str(modell).lower():
            if not ordner_angaben_fehlen(meta, angaben, gps_str):
                bild_zeile(_kt_text("bild", "modell", pfad=rel_pfad), stufe="warnung")
                return fertig("Übersprungen (schon mit diesem Modell getaggt)")
            oa_nachtragen, oa_text, oa_stufe = ("Übersprungen (schon mit diesem Modell getaggt)",
                                                _kt_text("bild", "modell", pfad=rel_pfad), "warnung")

    if oa_nachtragen:                     # Schritt 360: ohne KI - bisherige KI-Tags bleiben, keine neue Beschreibung
        beschreibung = ""
        # Schritt 375 (externe Prüfung K2): nur die früheren KI-Tags, die noch im Foto stehen - ein inzwischen von Hand
        # gelöschter KI-Tag käme sonst beim Nachtragen zurück
        im_foto = {str(t).strip().lower() for t in ft_tags.als_liste(meta.get("Subject")) + ft_tags.als_liste(meta.get("Keywords"))}
        ki_tags = [str(t) for t in ft_protokoll.hole_alte_ki(kontext, schluessel, meta)["subject"]
                   if str(t).strip().lower() in im_foto]
        alt = kontext["protokoll"].get(schluessel)
        modell = alt.get("modell") if isinstance(alt, dict) else None      # nie als „mit diesem Modell getaggt“ merken
    else:
        # Problembild-Erkennung vor der KI (Schritt 49): fast schwarz/weiß/einfarbig -> ohne KI überspringen (zählt nicht
        # als KI-Fehler); möglicherweise unscharf -> trotzdem taggen, nur Hinweis (und Liste am Laufende)
        pruefung = ft_bildpruefung.pruefe_bild(pfad) if (E.PROBLEMBILDER_UEBERSPRINGEN or E.UNSCHAERFE_HINWEIS) else None
        if pruefung and pruefung["art"] and E.PROBLEMBILDER_UEBERSPRINGEN:
            grund = ft_bildpruefung.GRUND[pruefung["art"]]
            return auslassen(f"Übersprungen ({grund})",
                             _kt_text("bild", "problem", grund=ft_bildpruefung.grund_text(pruefung["art"]), pfad=rel_pfad),
                             Hinweis=ft_bildpruefung.messwerte_text(pruefung))
        if pruefung and pruefung["unscharf"] and E.UNSCHAERFE_HINWEIS:
            zeile["Hinweis"] = "; ".join(h for h in (ft_bildpruefung.unscharf_hinweis(pruefung), zeile["Hinweis"]) if h)

        # Schritt 418 (Nutzer 16.12.2026): Ort VOR der KI-Anfrage - er geht als Hinweis mit (Umschalter „Ort abfragen“)
        if gps_str and E.GPS_ORT_AN_KI:
            ortsdaten = ort_aus_gps()

        ft_ki.LETZTES_ANTWORT_MODELL = None
        try:
            zusatz = (ft_ki.ordner_hinweis(pfad) + ft_ki.gps_ort_hinweis(ortsdaten)          # Ordnername: Schritt 60
                      + ft_ki.aufnahmezeit_hinweis(meta)
                      + ft_ki.kontext_hinweis(meta, ft_protokoll.hole_alte_ki(kontext, schluessel, meta)["subject"])
                      + ft_ordnerangaben.ordner_angaben_hinweis(angaben, mit_ort=not gps_str))   # Schritt 114
            beschreibung, ki_tags = ft_ki.analysiere_bild(pfad, modell, prompt_text + zusatz, vokabular_map)
        except ft_ki.BildFehler as e:
            bild_zeile(_kt_text("bild", "bild_fehler", pfad=rel_pfad, fehler=e), stufe="fehler")
            return fertig(f"Fehler Bild: {ft_sprache.deutsch(e)}", ortsdaten)
        except Exception as e:
            bild_zeile(_kt_text("bild", "ki_fehler", pfad=rel_pfad, fehler=e), stufe="fehler")
            # Schritt 235 (Code-Prüfung, Regel 8): im CSV-Status/Problemfotos-Grund immer die deutsche Fassung
            return fertig(f"Fehler KI: {ft_sprache.deutsch(e)}", ortsdaten)

        # Schritt 67: Hat die KI nur die Hauptkategorien-Liste abgeschrieben, einmal nachfragen - OHNE die Liste in der
        # Anfrage (sonst schreibt sie sie bei Temperatur 0 wieder ab). Besser ist die zweite Antwort nur, wenn sie keine
        # Schablone mehr ist; die ersten Oberbegriffe der ersten Antwort kommen hinten dazu. Sonst gilt die erste Antwort.
        if E.KATEGORIEN_NACHFRAGE and ft_tags.ist_kategorien_schablone(ki_tags):
            erste_angleichungen = list(ft_tags.LETZTE_ANGLEICHUNGEN)
            erstes_modell = ft_ki.LETZTES_ANTWORT_MODELL
            try:
                beschreibung2, ki_tags2 = ft_ki.analysiere_bild(pfad, modell, ft_ki.nachfrage_prompt(prompt_text + zusatz),
                                                                vokabular_map)
            except Exception:
                ki_tags2 = None                       # Nachfrage gescheitert: die erste Antwort gilt
            if ki_tags2 and not ft_tags.ist_kategorien_schablone(ki_tags2):
                oberbegriffe, _ = ft_tags.begrenze_hauptkategorien(
                    [t for t in ki_tags if t.lower() in {str(k).lower() for k in ft_inhalt.hauptkategorien()}])
                beschreibung = beschreibung2
                ki_tags = list(dict.fromkeys(ki_tags2 + oberbegriffe))
                zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_ki.KATEGORIEN_HINWEIS_OK) if h)
            else:
                ft_tags.LETZTE_ANGLEICHUNGEN[:] = erste_angleichungen
                ft_ki.LETZTES_ANTWORT_MODELL = erstes_modell
                zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_ki.KATEGORIEN_HINWEIS_BLEIBT) if h)

        # Schritt 330 (Nutzer 13.12.2026): zu wenige Tags (aber nicht keine) - einmal nachfragen; neue Tags kommen hinten
        # dazu, die erste Beschreibung bleibt (sie war meist gut)
        if E.WENIGE_TAGS_NACHFRAGE and E.KI_MIN_TAGS and 0 < len(ki_tags) < E.KI_MIN_TAGS:
            erste_angleichungen = list(ft_tags.LETZTE_ANGLEICHUNGEN)
            erstes_modell = ft_ki.LETZTES_ANTWORT_MODELL
            try:
                beschreibung2, ki_tags2 = ft_ki.analysiere_bild(pfad, modell, ft_ki.wenige_nachfrage_prompt(prompt_text + zusatz),
                                                                vokabular_map)
            except Exception:
                beschreibung2, ki_tags2 = "", None               # Nachfrage gescheitert: die erste Antwort gilt
            dazu = [t for t in (ki_tags2 or []) if t.lower() not in {x.lower() for x in ki_tags}]
            ft_tags.LETZTE_ANGLEICHUNGEN[:] = erste_angleichungen + [a for a in ft_tags.LETZTE_ANGLEICHUNGEN
                                                                     if a not in erste_angleichungen] if dazu \
                else erste_angleichungen
            ft_ki.LETZTES_ANTWORT_MODELL = ft_ki.LETZTES_ANTWORT_MODELL if dazu else erstes_modell
            if dazu:
                ki_tags = ki_tags + dazu
                beschreibung = beschreibung or beschreibung2
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_ki.WENIGE_HINWEIS_OK if len(ki_tags) >= E.KI_MIN_TAGS
                                                     else ft_ki.WENIGE_HINWEIS_BLEIBT) if h)

        # Ins Protokoll und in die CSV kommt das Modell, das laut LM Studio TATSÄCHLICH geantwortet hat - LM Studio
        # leitet Anfragen an ein nicht passendes Modell (z. B. Embedding) still an ein anderes geladenes weiter.
        geantwortet = ft_ki.LETZTES_ANTWORT_MODELL
        if geantwortet and modell and geantwortet.lower() != str(modell).lower():
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], f"Geantwortet hat {geantwortet} (gewählt: {modell})") if h)
            if (modell, geantwortet) not in ft_ki.MODELL_ABWEICHUNG_GEMELDET:
                ft_ki.MODELL_ABWEICHUNG_GEMELDET.add((modell, geantwortet))
                ft_ausgabe.zeile(_kt_text("modell_warnung", gewaehlt=modell, server=ft_ki.ki_server_name(), antwort=geantwortet),
                                 stufe="warnung")
            modell = geantwortet
            zeile["Modell"] = geantwortet

        angeglichen = list(dict.fromkeys(ft_tags.LETZTE_ANGLEICHUNGEN))     # aus bereinige_ki_tags dieses Bildes
        ki_tags, zeit_hinweis = ft_ki.pruefe_tageszeit(ki_tags, meta)
        if zeit_hinweis:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], zeit_hinweis) if h)
        ki_tags, ordner_hinweis = ft_ki.pruefe_ordner_tags(ki_tags, pfad)           # Schritt 61
        if ordner_hinweis:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ordner_hinweis) if h)
        # Schritt 62: Die Mindestzahl misst, ob die KI eine brauchbare Antwort gab - darum zählen die wegen der Grenze
        # weggelassenen Hauptkategorien dafür mit (sonst blieben Fotos mit guter Beschreibung ganz ungetaggt)
        ki_tags, zu_viele = ft_tags.begrenze_hauptkategorien(ki_tags)
        if zu_viele:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"],
                                         f"Hauptkategorien begrenzt (weggelassen: {', '.join(zu_viele)})") if h)
        # Zu wenige brauchbare Tags = unbrauchbare Antwort: NICHTS schreiben (sonst würden frühere KI-Tags gelöscht)
        if E.KI_MAX_TAGS and len(ki_tags) > E.KI_MAX_TAGS:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"],
                                         f"{len(ki_tags) - E.KI_MAX_TAGS} weitere KI-Tags abgeschnitten (KI_MAX_TAGS)") if h)
            ki_tags = ki_tags[:E.KI_MAX_TAGS]
        # Schritt 261 (Lauf 05.12.2026): nur Angleichungen nennen, deren Tag auch bleibt - „Personen -> Person“ stand im
        # Hinweis, obwohl „Person“ als unerwünschter Tag gar nicht ins Foto kam. Schritt 269 (Code-Prüfung): erst NACH dem
        # Abschneiden auf KI_MAX_TAGS (sonst nannte der Hinweis auch abgeschnittene Tags)
        bleibt = {t.lower() for t in ki_tags}
        angeglichen = [a for a in angeglichen if a.rsplit(" -> ", 1)[-1].lower() in bleibt]
        if angeglichen:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "An Bestand angeglichen: " + ", ".join(angeglichen)) if h)
        zeile["KI_Antwort_Tags"] = ", ".join(ki_tags)
        if not ki_tags:
            # Gar nichts Brauchbares: das Modell arbeitet nicht richtig -> zählt für den Abbruch nach KI_MAX_FEHLER_FOLGE
            return auslassen("Fehler KI: keine brauchbaren Tags", _kt_text("bild", "keine_tags", pfad=rel_pfad), "fehler",
                             Neu_Beschreibung=beschreibung)
        # Schritt 330: zu wenige, aber vorhandene Tags trotzdem schreiben (Problemfoto) - nur ohne frühere KI-Tags, die sonst
        # durch weniger neue ersetzt würden
        wenige_schreiben = E.WENIGE_TAGS_SCHREIBEN and not ft_protokoll.hole_alte_ki(kontext, schluessel, meta)["subject"]
        if len(ki_tags) + len(zu_viele) < E.KI_MIN_TAGS and wenige_schreiben:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_bildpruefung.wenige_hinweis(
                len(ki_tags) + len(zu_viele), E.KI_MIN_TAGS)) if h)
        elif len(ki_tags) + len(zu_viele) < E.KI_MIN_TAGS:
            # Wenige, aber vorhandene Tags: oft ein schlichtes Motiv oder Dokument - Bild bleibt unverändert, Lauf geht weiter
            return auslassen(f"Übersprungen (zu wenige KI-Tags: {len(ki_tags)}, mindestens {E.KI_MIN_TAGS})",
                             _kt_text("bild", "zu_wenige", pfad=rel_pfad, anzahl=len(ki_tags), mindestens=E.KI_MIN_TAGS,
                                      tags=", ".join(ki_tags)), Neu_Beschreibung=beschreibung)

        # Schritt 70: Anlass aus dem Ordnernamen ("Firmung_Max" -> "Firmung") als Tag für JEDES Foto des Ordners -
        # die KI nannte ihn sonst nur bei einem Teil der Fotos und griff zu "Ausflug"/"Fest". Zählt nicht für die Mindestzahl.
        ki_tags, anlass = ft_ki.anlass_aus_ordner(ki_tags, pfad)
        # Schritt 412 (externe Prüfung): es können mehrere sein („Firmung, Messe“) - keiner zählt als KI-Tag
        anlaesse = {a.strip().lower() for a in anlass.split(",") if a.strip()}
        if anlass:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], f"Anlass aus Ordnername: {anlass}") if h)
        # Schritt 70: Rechtschreibung neuer Tags (Windows-Prüfung); bekannte Begriffe werden nicht geprüft
        bekannt = set(vokabular_map) | set(ft_tags.BESTAND) | {h.lower() for h in ft_inhalt.hauptkategorien()} | \
            ft_bibliotheken.bekannte_woerter() | \
            {v.lower() for v in ft_bibliotheken.synonyme().values()}   # Schritt 79: eigene Liste; Schritt 244: Ziele der
        #                                                                Synonyme/Marken (auch Marken.txt) gelten als richtig
        ki_tags, rs_hinweis = ft_rechtschreibung.pruefe_tags(ki_tags, beschreibung, bekannt)
        # Schritt 231 (Optimierung 1, Nutzer 30.11.2026): ein eindeutig korrigierter Tag („Thunfich“ -> „Thunfisch“) wird auch in
        # der Beschreibung ersetzt (ganzes Wort) - vorher blieb dort „hält einen riesigen Thunfich“ stehen
        beschreibung, rs_beschr = ft_rechtschreibung.korrigiere_beschreibung(beschreibung)
        if rs_beschr:
            rs_hinweis = "; ".join(h for h in (rs_hinweis, "Beschreibung korrigiert: " + ", ".join(rs_beschr)) if h)
        if rs_hinweis:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], rs_hinweis) if h)
        # Schritt 200 (externe Prüfung): „Unbekannte weglassen“ kann KI-Tags entfernen - die Mindestzahl gilt auch danach,
        # sonst wurden frühere KI-Tags ersetzt, ohne dass genug neue kamen (bei 0 sogar ganz ohne Ersatz gelöscht)
        rest = [t for t in ki_tags if t.lower() not in anlaesse]
        if rest and len(rest) + len(zu_viele) < E.KI_MIN_TAGS and wenige_schreiben:
            if ft_bildpruefung.WENIGE_TEXT not in zeile["Hinweis"]:                  # Schritt 330
                zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_bildpruefung.wenige_hinweis(
                    len(rest) + len(zu_viele), E.KI_MIN_TAGS)) if h)
        elif not rest or len(rest) + len(zu_viele) < E.KI_MIN_TAGS:
            return auslassen(f"Übersprungen (zu wenige KI-Tags: {len(rest)}, mindestens {E.KI_MIN_TAGS})",
                             _kt_text("bild", "zu_wenige_rs", pfad=rel_pfad, anzahl=len(rest), mindestens=E.KI_MIN_TAGS),
                             Neu_Beschreibung=beschreibung)

        # Allgemeine Begriffe weglassen, wenn ein genauerer schon da ist ("Fahrzeug" neben "Lkw") - vor den Ortstags
        # Verglichen wird nur mit Tags, die bleiben - nicht mit alten KI-Tags, die gleich ersetzt werden
        eigene_sach_tags = ft_tags.bleibende_eigene_tags(meta, ft_protokoll.hole_alte_ki(kontext, schluessel, meta))
        ki_tags, weggelassen = ft_tags.entferne_oberbegriffe(ki_tags, eigene_sach_tags)
        if weggelassen:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"],
                                         "Allgemeine Begriffe weggelassen: " + ", ".join(weggelassen)) if h)
        # Schritt 139: keine Einzahl neben der Mehrzahl im selben Foto ('Fels' neben eigenem 'Felsen')
        ki_tags, doppelt = ft_tags.entferne_formen_dubletten(ki_tags, eigene_sach_tags)
        if doppelt:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"],
                                         "Doppelt (Einzahl/Mehrzahl) weggelassen: " + ", ".join(doppelt)) if h)
        if not [t for t in ki_tags if t.lower() not in anlaesse]:
            # Schritt 200: alle KI-Tags fielen als Oberbegriff/Doppelung weg - nichts ersetzen (frühere KI-Tags bleiben)
            return auslassen(f"Übersprungen (zu wenige KI-Tags: 0, mindestens {E.KI_MIN_TAGS})",
                             _kt_text("bild", "zu_wenige_abgleich", pfad=rel_pfad), Neu_Beschreibung=beschreibung)

    # „nach der KI“: erst nach erfolgreicher Antwort fragen (keine Anfragen für Bilder, die ohnehin scheitern). Beim
    # Nachtragen ohne KI (Schritt 360) gar nicht - vorhandene Ortstags bleiben (unten), kein Hinweis
    if gps_str:
        if not E.GPS_ORT_AN_KI and not oa_nachtragen:
            ortsdaten = ort_aus_gps()
    elif ft_ordnerangaben.ordner_angaben_ort(angaben):
        # Schritt 114: Foto ohne GPS, aber der Ort steht in den Ordner-Angaben - geht nicht ins Internet, gilt daher
        # auch bei abgeschalteter Ortsauflösung. Echte Koordinaten haben immer Vorrang.
        ortsdaten = ft_ordnerangaben.ordner_angaben_ort(angaben)
        zeile["Ortsdaten_Status"] = ft_ort.ORT_AUS_ORDNER

    sach_ki = {t.lower() for t in ki_tags}                       # Schritt 291: ohne die Ortstags, die gleich dazukommen
    if ortsdaten:
        orte = ft_tags.ort_tags(ortsdaten, vokabular_map)
        sach_ki -= {t.lower() for t in orte}         # Schritt 425: seit Schritt 418 kennt die KI den Ort und nennt ihn selbst
        ki_tags += orte
    else:
        # Keine (neuen) Ortsdaten: früher gesetzte Ortstags nicht mit den alten KI-Tags wegwerfen
        behalten = ft_tags.behalte_ort_tags(meta, ft_protokoll.hole_alte_ki(kontext, schluessel, meta)["subject"], vokabular_map)
        ki_tags += behalten
        ort_hinweis = ""
        if oa_nachtragen:
            pass                                                         # Schritt 360: Ort wurde nicht gefragt
        elif E.GPS_ZU_ORT_AUFLOESEN and gps_str:
            ort_hinweis = ("Ortsauflösung: kein Ort gefunden" if zeile["Ortsdaten_Status"] == "kein Ort gefunden"
                           else "Ortsauflösung ohne Ergebnis") + (" - vorhandene Ortstags beibehalten" if behalten else "")
        elif behalten:
            ort_hinweis = "Ortsauflösung aus - vorhandene Ortstags beibehalten"
        if ort_hinweis:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ort_hinweis) if h)

    plan = ft_tags.plane_tags(meta, ki_tags, kontext, schluessel, feste=angaben["tags"],
                              nur_ordner_angaben=bool(oa_nachtragen))      # Schritt 375 (K2): Vorhandenes bleibt
    # Schritt 329: Alben aus den Ordner-Angaben („Album/Name“) - wie feste Tags eigene, geschützte Tags
    # Schritt 369: aus den Ordner-Angaben genommene Alben kommen heraus (nur, was keine Angabe weiter verlangt)
    alben_raus = ft_alben.alben_weg_im_foto(meta, angaben.get("alben_weg"), angaben.get("alben"))
    vor_alben = list(plan["subject"])
    alben_neu = ft_alben.plan_ergaenzen(plan, meta, angaben.get("alben"), weg=angaben.get("alben_weg"))
    if alben_neu:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "Album aus Ordner-Angaben: "
                                                 + ", ".join(alben_neu)) if h)
    if alben_raus:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "Album entfernt (nicht mehr in den Ordner-Angaben): "
                                                 + ", ".join(alben_raus)) if h)
    # Schritt 425: Schlagwörter herausgenommener Alben - für die Spalte „entfernt“ (Lauf-Übersicht: rot durchgestrichen)
    danach = {t.lower() for t in plan["subject"]}
    entfernt_csv = ", ".join(dict.fromkeys(plan["entfernt"] + [t for t in vor_alben if t.lower() not in danach]))
    # Schritt 289: spätere Fotos gleichen daran an. Schritt 291 (Code-Prüfung): nur Sach-Tags der KI - ein Ortsname
    # wie „Linden“ würde sonst einen späteren KI-Tag „Linde“ zu „Linden“ machen
    ft_tags.merke_lauf_formen([t for t in plan["ki_subject"] if t.lower() in sach_ki])
    if plan.get("angepasst"):                                                   # Schritt 113
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "Synonym auf vorhandene Tags: "
                                                 + ", ".join(plan["angepasst"])) if h)
    if plan.get("feste"):                                                       # Schritt 114
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "Feste Tags aus Ordner-Angaben: "
                                                 + ", ".join(plan["feste"])) if h)
    if plan.get("geschuetzt"):                                                  # Schritt 140
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "Geschützt (Schutzliste): "
                                                 + ", ".join(plan["geschuetzt"])) if h)
    if plan.get("feste_weg"):                                                   # Schritt 117
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "Feste Tags entfernt (nicht mehr in den "
                                                 "Ordner-Angaben): " + ", ".join(plan["feste_weg"])) if h)
    ort_anzeige = ft_ort.ort_zusatz_anzeige(zeile["Ortsdaten_Status"], ortsdaten)    # Schritt 112
    angepasst_info = _kt_text("bild", "angepasst", tags=", ".join(plan["angepasst"])) if plan.get("angepasst") else ""
    vorher_subject, vorher_tagslist = ft_protokoll.protokoll_listen(kontext["protokoll"].get(schluessel))

    # Beschreibung: eine eigene bleibt immer. Eine von Fotiqueta geschriebene (seitdem unverändert) wird ersetzt,
    # wenn KI_BESCHREIBUNG_ERSETZEN an ist - "vorhanden" gilt dann für das Schreiben als leer.
    ki_beschr_alt = vorhandene_beschr and any(ft_protokoll._beschr_norm(b) == ft_protokoll._beschr_norm(vorhandene_beschr)
                                              for b in ft_protokoll.bekannte_ki_beschreibungen(kontext, schluessel))
    beschr_ersetzen = ft_protokoll.beschreibung_ersetzbar(vorhandene_beschr, beschreibung, kontext, schluessel, meta)
    vorhanden_fuer_schreiben = "" if beschr_ersetzen else vorhandene_beschr
    schreibt_beschr = bool(beschreibung and not vorhanden_fuer_schreiben)
    beschr_danach = [beschreibung] if schreibt_beschr else ([vorhandene_beschr] if ki_beschr_alt else [])
    if beschr_ersetzen:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "KI-Beschreibung ersetzt") if h)

    tags_anzeige = ", ".join(plan["subject"])

    # Vergleichsmodus: zeigen, was geschrieben WÜRDE - Bild, Protokoll und Sicherung bleiben unberührt
    if E.NUR_VERGLEICHEN:
        bild_zeile(_kt_text("bild", "vergleich", pfad=rel_pfad, beschreibung=beschreibung, tags=zeile["KI_Antwort_Tags"],
                            zusatz=angepasst_info + ort_anzeige), stufe="ok", bearbeitet=True)
        return fertig(
            "Vergleich", ortsdaten,
            Neu_Beschreibung=beschreibung,
            Gesamte_Bereinigte_Tags=tags_anzeige,
            KI_Tags_neu=", ".join(plan["ki_subject"]),
            KI_Tags_entfernt=entfernt_csv,
            digiKam_TagsList_neu=", ".join(plan["ki_tagslist"]),
        )

    # Nichts zu ändern? Dann Datei nicht anfassen (kein MetadataDate, kein OneDrive-Upload). Schritt 287: feste Regel,
    # keine Einstellung mehr (Nutzer 07.12.2026)
    if ft_tags.ist_unveraendert(plan, meta, beschreibung, vorhanden_fuer_schreiben,
                                ortsdaten, "Ja" if oa_nachtragen else et_status):   # Schritt 375: Marker kommt nicht
        try:
            ft_protokoll.merke_ki_eintrag(kontext, schluessel, ft_protokoll.endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan,
                                                                       beschr_danach, modell))
        except OSError as e:   # unkritisch: die Datei bleibt ja unverändert, das alte Protokoll stimmt weiter
            bild_zeile(_kt_text("bild", "protokoll_warnung", fehler=e), stufe="warnung")
        if oa_nachtragen:                   # Schritt 360: nichts geändert - bleibt einfach übersprungen
            bild_zeile(_kt_text("bild", "bleibt", grund=oa_text) if ausgelassen else oa_text, stufe=oa_stufe)
            return fertig(oa_nachtragen)
        bild_zeile(_kt_text("bild", "unveraendert", pfad=rel_pfad, zusatz=ort_anzeige), stufe="info")
        return fertig(
            "Unverändert", ortsdaten,
            Gesamte_Bereinigte_Tags=tags_anzeige,
            KI_Tags_neu=", ".join(plan["ki_subject"]),
        )

    # Absturzsicher: VOR dem Schreiben alles merken, was jetzt als KI-Tag in die Datei kommen KÖNNTE
    # (bisherige KI-Tags + neue). Bricht der Lauf mitten im Schreiben ab, werden beim nächsten Lauf beide
    # entfernt statt als "eigene" Tags zu kleben. Tags, die gar nicht in der Datei stehen, schaden nicht.
    if ft_sicherung.LAUF is not None:
        # Stand VOR diesem Lauf sichern - samt KI-Protokoll-Eintrag, damit "Lauf rückgängig" beides zurückholt
        try:
            ft_sicherung.sichere_fuer_lauf(pfad, kontext["protokoll"].get(schluessel), kontext["protokoll_pfad"], schluessel)
        except Exception as e:
            bild_zeile(_kt_text("bild", "fehler_sicherung", pfad=rel_pfad, fehler=e), stufe="fehler")
            return fertig(f"Fehler Sicherung: {ft_sprache.deutsch(e)}", ortsdaten)   # Schritt 254: deutsch speichern

    pending = {
        "subject": ft_tags.vereinige_liste(vorher_subject, plan["alt_ki_subject"], plan["ki_subject"]),
        "tagslist": ft_tags.vereinige_liste(vorher_tagslist, plan["alt_ki_tagslist"], plan["ki_tagslist"]),
        "zeit": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "pending",
    }
    # Schritt 117: feste Tags (alt + neu) auch im pending-Eintrag - bricht der Lauf ab, sind beide Fassungen bekannt
    alt_feste, alt_feste_tl = ft_protokoll.alte_feste(kontext, schluessel)
    pending["feste"] = ft_tags.vereinige_liste(alt_feste, plan.get("feste") or [])
    if alt_feste_tl or plan.get("feste_tl"):
        pending["feste_tl"] = ft_tags.vereinige_liste(alt_feste_tl, plan.get("feste_tl") or [])
    # Beide Fassungen merken (alte KI-Beschreibung + neue): Bricht der Lauf beim Schreiben ab, ist die Beschreibung
    # im Bild weiterhin als "von Fotiqueta" erkennbar - egal, welche von beiden drinsteht.
    pending_beschr = ([vorhandene_beschr] if ki_beschr_alt else []) + ([beschreibung] if schreibt_beschr else [])
    if pending_beschr:
        pending["beschreibungen"] = list(dict.fromkeys(pending_beschr))
    try:
        ft_protokoll.merke_ki_eintrag(kontext, schluessel, pending)
    except OSError as e:
        # Ohne gesichertes Journal gibt es keine Absturzsicherung -> dieses Bild NICHT schreiben, Lauf geht weiter.
        if ft_sicherung.LAUF is not None:
            ft_sicherung.verwirf_lauf_sicherung(pfad)
        bild_zeile(_kt_text("bild", "fehler_protokoll", pfad=rel_pfad, fehler=e), stufe="fehler")
        return fertig(f"Fehler Protokoll: {ft_sprache.deutsch(e)}", ortsdaten)

    try:
        # Schritt 375 (K2): Ordner-Angaben ohne KI nachgetragen - kein Fotiqueta-Marker (die KI lief nicht; mit Marker
        # und ohne Protokoll hielte ein späterer Lauf die eigenen Tags für KI-Tags), wie Tag-Editor/Gesichter/Tiere
        ft_exiftool.schreibe_metadaten(pfad, beschreibung, plan, vorhanden_fuer_schreiben, ortsdaten,
                           marker_vorhanden=(et_status == "Ja") or bool(oa_nachtragen))
    except Exception as e:
        # Der pending-Eintrag bleibt absichtlich stehen (Obermenge, ungefährlich).
        # Die Lauf-Sicherung bleibt ebenfalls (Schritt 29): Nach einem Schreibfehler - vor allem nach einem
        # abgebrochenen ExifTool - ist nicht sicher, dass das Bild unverändert ist. "Lauf rückgängig" holt dann
        # den Stand vorher zurück; war das Bild doch unverändert, wird nur dieselbe Datei zurückkopiert.
        bild_zeile(_kt_text("bild", "fehler_schreiben", pfad=rel_pfad, fehler=e), stufe="fehler")
        return fertig(f"Fehler Schreiben: {ft_sprache.deutsch(e)}", ortsdaten)

    fertig_eintrag = ft_protokoll.endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan, beschr_danach, modell)
    try:
        ft_protokoll.merke_ki_eintrag(kontext, schluessel, fertig_eintrag)
    except OSError as e:
        # Der pending-Eintrag deckt den Zustand weiterhin ab; im Speicher gilt der endgültige Stand.
        kontext["protokoll"][schluessel] = fertig_eintrag
        bild_zeile(_kt_text("bild", "journal_warnung", fehler=e), stufe="warnung")

    if oa_nachtragen:                       # Schritt 360: Status bleibt „Übersprungen (…)“, Hinweis sagt, was dazukam
        bild_zeile(_kt_text("bild", "oa_nachgetragen", grund=oa_text), stufe="ok" if not ausgelassen else "warnung")
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_ordnerangaben.ORDNER_ANGABEN_NACHGETRAGEN
                                                 + " (ohne KI)") if h)
        return fertig(oa_nachtragen, ortsdaten, ExifTool_Marker_Details=et_details,       # Schritt 375: kein Marker
                      Neu_Beschreibung="(unverändert)", Gesamte_Bereinigte_Tags=tags_anzeige,
                      KI_Tags_entfernt=entfernt_csv)
    entfernt_info = _kt_text("bild", "ersetzt", tags=", ".join(plan["entfernt"])) if plan["entfernt"] else ""
    bild_zeile(_kt_text("bild", "fertig", pfad=rel_pfad, beschreibung=beschreibung, tags=tags_anzeige,
                        zusatz=entfernt_info + angepasst_info + ort_anzeige), stufe="ok", bearbeitet=True)
    return fertig(
        "Aktualisiert", ortsdaten,
        ExifTool_Marker_Details=et_details or f"Neu gesetzt: {E.MARKER}",
        Neu_Beschreibung=beschreibung if schreibt_beschr else "(unverändert)",
        Gesamte_Bereinigte_Tags=tags_anzeige,
        KI_Tags_neu=", ".join(plan["ki_subject"]),
        KI_Tags_entfernt=entfernt_csv,
        digiKam_TagsList_neu=", ".join(plan["ki_tagslist"]),
    )


def speichere_csv_bericht(zeilen, ordner):
    """CSV-Bericht des Laufs schreiben; gibt den Pfad zurück (None ohne Zeilen oder wenn es nicht ging)."""
    if not zeilen:
        return None
    art = "Vergleich" if E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN else "Auswertung"
    zusatz = ""
    if art == "Vergleich" and E.VERGLEICH_NAME:
        zusatz = "_" + re.sub(r'[\\/:*?"<>|\s]+', "_", E.VERGLEICH_NAME).strip("_")[:40]
    pfad = os.path.join(ordner, f"{E.BERICHT_VORSILBE}Tagging_{art}_{datetime.now():%Y-%m-%d_%H-%M-%S}{zusatz}.csv")
    # Schritt 412 (externe Prüfung): über eine Zwischendatei (kein halber Bericht), und ein Fehler (NAS kurz weg, Platte
    # voll) bricht das Laufende nicht ab - Inhaltsverzeichnis und Vergleichsübersicht kommen danach noch
    tmp = pfad + ".tmp"
    try:
        with open(tmp, mode="w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=E.SPALTEN, delimiter=";")
            writer.writeheader()
            writer.writerows(ft_zahlen.csv_schutz(z) for z in zeilen)     # Schritt 255: keine Formeln
        ft_zahlen.ersetze_sicher(tmp, pfad)
    except OSError as e:
        ft_zahlen._entferne_still(tmp)
        ft_ausgabe.zeile(_kt_text("csv_fehler", fehler=e), stufe="warnung")
        return None
    print("-" * 70)
    ft_ausgabe.zeile(_kt_text("csv", pfad=pfad), art="csv", pfad=pfad)
    return pfad


def speichere_uebersicht(csv_pfad):
    """Schritt 328: Lauf-Übersicht (HTML) neben den CSV-Bericht - ein Fehler hier stört den Lauf nicht."""
    try:
        pfad = ft_uebersicht.uebersicht_nach_lauf(csv_pfad)
    except Exception as e:
        ft_ausgabe.zeile(_kt_text("uebersicht_fehler", fehler=e), stufe="warnung")
        return None
    ft_ausgabe.zeile(_kt_text("uebersicht", pfad=pfad), art="uebersicht", pfad=pfad, csv=csv_pfad)
    return pfad


def vergleich_pfad(ordner):
    """Pfad der Vergleichsübersicht: der neue Name mit "_" - außer es gibt nur die alte Datei ohne "_", dann wird
    diese weitergeführt (Schritt 56; vorhandene Dateien werden nie selbst umbenannt)."""
    neu = os.path.join(ordner, E.VERGLEICH_DATEI)
    alt = os.path.join(ordner, E.VERGLEICH_DATEI_ALT)
    return alt if not os.path.exists(neu) and os.path.exists(alt) else neu


def aktualisiere_vergleich(zeilen, ordner, modell):
    """
    Führt die Vergleichsübersicht: eine Zeile pro Bild, je Modell zwei Spalten (Tags, Beschreibung).
    Ein neuer Lauf mit demselben Modell ersetzt dessen Spalten, andere Modelle bleiben stehen.
    Ist die Datei gesperrt (z. B. in einer Tabellenkalkulation geöffnet), wird eine Kopie mit Zeitstempel geschrieben.
    """
    pfad = vergleich_pfad(ordner)
    feste = ["Datei", "Vorher_Tags_und_Personen", "Ort"]
    name = f"{modell} ({E.VERGLEICH_NAME})" if E.VERGLEICH_NAME else modell
    spalte_tags, spalte_beschr = f"{name} | Tags", f"{name} | Beschreibung"
    zeilen_alt, spalten = {}, list(feste)
    if os.path.exists(pfad):
        try:
            with open(pfad, encoding="utf-8-sig", newline="") as f:
                leser = csv.DictReader(f, delimiter=";")
                # Schritt 258 (Code-Prüfung): die Kopfzeile trägt Modellnamen und ist darum geschützt wie die Zeilen
                # (siehe unten) - hier wieder ohne den Schutz, damit die Spalten zu den Namen passen
                if leser.fieldnames:
                    leser.fieldnames = [ft_zahlen.csv_text_zurueck(s) if isinstance(s, str) else s
                                        for s in leser.fieldnames]
                spalten = list(leser.fieldnames or feste)
                for z in ft_zahlen.csv_zeilen(leser):
                    if z.get("Datei"):
                        zeilen_alt[z["Datei"]] = z
        except Exception as e:
            ft_ausgabe.zeile(_kt_text("vergleich_unlesbar", fehler=e), stufe="warnung")
            zeilen_alt, spalten = {}, list(feste)
    for s in (spalte_tags, spalte_beschr):
        if s not in spalten:
            spalten.append(s)
    for z in zeilen:
        if not z.get("Dateiname"):
            continue
        datei = os.path.join(z.get("Ordner") or ".", z["Dateiname"]) if z.get("Ordner") not in (None, "", ".") \
            else z["Dateiname"]
        eintrag = zeilen_alt.setdefault(datei, {"Datei": datei})
        eintrag["Vorher_Tags_und_Personen"] = z.get("Vorher_Tags_und_Personen", "")
        ort = ", ".join(x for x in (z.get("Ermittelter_Ort"), z.get("Ermitteltes_Land")) if x)
        if ort:
            eintrag["Ort"] = ort
        if z.get("Status") == "Vergleich":
            eintrag[spalte_tags] = z.get("KI_Antwort_Tags", "")
            eintrag[spalte_beschr] = z.get("Neu_Beschreibung", "")
        elif str(z.get("Status", "")).startswith(("Fehler", "Übersprungen")):
            # Schritt 232 (Optimierung 2, Nutzer 30.11.2026): ein FEHLER (z. B. „Fehler KI: Error code: 400“ beim
            # Neuladen des Modells) überschreibt kein früheres gutes Ergebnis desselben Modells für dieses Foto -
            # vorher galt stur der neueste Lauf. „Übersprungen (zu wenige KI-Tags …)“ ist eine echte Antwort und gilt.
            bisher = str(eintrag.get(spalte_tags) or "")
            if str(z.get("Status", "")).startswith("Fehler") and bisher and not bisher.startswith("("):
                continue
            eintrag[spalte_tags] = f"({z['Status'][:80]})"
            eintrag[spalte_beschr] = ""
    tmp = pfad + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
            schreiber = csv.DictWriter(f, fieldnames=spalten, delimiter=";", extrasaction="ignore")
            # Schritt 258 (Code-Prüfung): Kopfzeile geschützt - ein Modellname wie „=…“ wäre sonst eine Formelzelle
            schreiber.writerow(ft_zahlen.csv_schutz({s: s for s in spalten}))
            for datei in sorted(zeilen_alt):
                schreiber.writerow(ft_zahlen.csv_schutz(zeilen_alt[datei]))
    except OSError:
        ft_zahlen._entferne_still(tmp)                       # Schritt 412: keine .tmp im Bilderordner zurücklassen
        raise
    try:
        os.replace(tmp, pfad)
        print(_kt_text("vergleich_ok", pfad=pfad))
    except OSError:
        ersatz = os.path.splitext(pfad)[0] + f"_{datetime.now():%Y-%m-%d_%H-%M-%S}.csv"   # externe Prüfung 15.12.2026
        ft_zahlen.ersetze_sicher(tmp, ersatz)                # Schritt 412: räumt die .tmp auf, wenn auch das scheitert
        ft_ausgabe.zeile(_kt_text("vergleich_gesperrt", datei=os.path.basename(pfad), ausweich=ersatz), stufe="warnung")


def liegt_in(innen, aussen):
    """True, wenn Ordner innen gleich aussen ist oder darin liegt."""
    i = os.path.normcase(os.path.abspath(innen))
    a = os.path.normcase(os.path.abspath(aussen)).rstrip("\\/")
    return i == a or i.startswith(a + os.sep)


class SperreNichtMoeglich(Exception):
    """Die Sperrdatei ließ sich nicht anlegen - der Lauf geht ohne Doppelstart-Schutz weiter."""


class LaufSperre:
    """Verhindert zwei gleichzeitige Läufe auf diesem PC. Die Sperre endet automatisch, wenn das Programm endet
    (auch bei Absturz) - es bleibt keine 'hängende' Sperre zurück."""

    def __init__(self, pfad):
        self.pfad, self.datei = pfad, None

    def erwerben(self):
        try:
            self.datei = open(self.pfad, "a+")
        except OSError as e:   # Sperrdatei nicht anlegbar (Rechte, Temp-Ordner) - das heißt NICHT "läuft bereits"
            self.datei = None
            raise SperreNichtMoeglich(str(e)) from e
        try:
            if os.name == "nt":
                import msvcrt
                self.datei.seek(0)
                msvcrt.locking(self.datei.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.datei.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.datei.close()
            self.datei = None
            raise RuntimeError(_kt_text("laeuft_schon"))

    def freigeben(self):
        if not self.datei:
            return
        try:
            if os.name == "nt":
                import msvcrt
                self.datei.seek(0)
                msvcrt.locking(self.datei.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.datei.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        self.datei.close()
        self.datei = None


def gesichter_im_lauf_suchen():
    """Schritt 135: Gesichter nach dem Lauf suchen? Normaler Durchlauf mit GESICHTER_IM_LAUF; im Vergleichsmodus nur
    zusätzlich mit GESICHTER_IM_VERGLEICH (erst nach dem letzten Foto - die Zeit je Foto bleibt unverfälscht; die
    Suche schreibt nichts in die Fotos). Nie bei „Nur analysieren“."""
    if not E.GESICHTER_IM_LAUF:
        return False
    if E.schreibt_dateien():
        return True
    return bool(E.GESICHTER_IM_VERGLEICH and E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN)


def _suche_dauer(sekunden):
    """„etwa 4 min“ bzw. „kurz“ für die Startzeile der Gesichter-/Tiersuche (Restzeit eher zu hoch, Schritt 111)."""
    if sekunden < 60:
        return _kt_text("suche", "kurz")
    return _kt_text("suche", "etwa", zeit=ft_zahlen.minuten_text(max(1, round(sekunden * 1.2 / 60))))


def gesichter_nach_lauf(zeilen, phase=(0, 1)):
    """Schritt 71: nach einem schreibenden Lauf die Gesichter der bearbeiteten Fotos suchen (Fenster „Gesichter“).
    Fehler hier stören den Lauf nie - die Tags sind schon geschrieben (im Vergleichsmodus wird nichts geschrieben)."""
    ok, grund = ft_gesichter.verfuegbar()
    if not ok:
        ft_ausgabe.zeile(_kt_text("suche", "gesichter_aus", grund=grund), stufe="warnung")
        return
    pfade = [z["Vollstaendiger_Pfad"] for z in zeilen
             if z.get("Vollstaendiger_Pfad") and not str(z.get("Status", "")).startswith("Fehler")]
    if not pfade:
        return
    try:
        # Schritt 115: sofort sagen, was jetzt passiert - vorher kam erst am Ende eine Zeile (Nutzer sah nichts)
        dauer = len(pfade) * 0.3
        # Schritt 235 (Code-Prüfung): als Aufgabe gekennzeichnet - sonst blieb die Fortschrittszeile beim letzten Bild
        ft_ausgabe.zeile(_kt_text("suche", "gesichter_start", anzahl=len(pfade), dauer=_suche_dauer(dauer)),
                         art="aufgabe", was="gesichter_suchen", teil="start", phase=phase)
        od = ft_gesichter.OrdnerDaten(E.BILD_ORDNER)
        n = od.suche(dateien=pfade, abbruch=lambda: E.ABBRUCH_ANGEFORDERT)
        offen, fotos = ft_gesichter.Vorschlaege(od).offen_zahl()
        untersucht = _kt_text("suche", "untersucht", anzahl=n)
        print(_kt_text("suche", "gesichter_offen", fotos=untersucht, offen=_kt_text("suche", "gesichter_anzahl", anzahl=offen),
                       in_fotos=_kt_text("suche", "in_fotos", anzahl=fotos)) if offen
              else _kt_text("suche", "gesichter_nichts", fotos=untersucht))
    except Exception as e:
        ft_ausgabe.zeile(_kt_text("suche", "gesichter_fehler", fehler=e,
                                  zusatz=_kt_text("suche", "trotzdem" if E.schreibt_dateien() else "punkt")), stufe="warnung")


def tiere_im_lauf_suchen():
    """Schritt 187: Tiere nach dem Lauf suchen? Normaler (schreibender) Durchlauf mit TIERE_IM_LAUF; Schritt 189: im
    Vergleichsmodus nur zusätzlich mit TIERE_IM_VERGLEICH (wie die Gesichter: erst nach dem letzten Foto, die Suche
    schreibt nichts in die Fotos). Nie bei „Nur analysieren“."""
    if not E.TIERE_IM_LAUF:
        return False
    if E.schreibt_dateien():
        return True
    return bool(E.TIERE_IM_VERGLEICH and E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN)


def tiere_nach_lauf(zeilen, phase=(0, 1)):
    """Schritt 187: nach einem schreibenden Lauf die Tiere der bearbeiteten Fotos suchen (Seite „Haustiere“).
    Fehler hier stören den Lauf nie - die Tags sind schon geschrieben."""
    ok, grund = ft_tiere.verfuegbar()
    if not ok:
        ft_ausgabe.zeile(_kt_text("suche", "tiere_aus", grund=grund), stufe="warnung")
        return
    pfade = [z["Vollstaendiger_Pfad"] for z in zeilen
             if z.get("Vollstaendiger_Pfad") and not str(z.get("Status", "")).startswith("Fehler")]
    if not pfade:
        return
    try:
        dauer = len(pfade) * 0.12
        ft_ausgabe.zeile(_kt_text("suche", "tiere_start", anzahl=len(pfade), dauer=_suche_dauer(dauer)),
                         art="aufgabe", was="tiere_suchen", teil="start", phase=phase)
        od = ft_tiere.TierDaten(E.BILD_ORDNER)
        n = od.suche(dateien=pfade, abbruch=lambda: E.ABBRUCH_ANGEFORDERT)
        offen, fotos = ft_tiere.TierVorschlaege(od).offen_zahl()
        untersucht = _kt_text("suche", "untersucht", anzahl=n)
        print(_kt_text("suche", "tiere_offen", fotos=untersucht, offen=_kt_text("suche", "tiere_anzahl", anzahl=offen),
                      in_fotos=_kt_text("suche", "in_fotos", anzahl=fotos)) if offen
              else _kt_text("suche", "tiere_nichts", fotos=untersucht))
    except Exception as e:
        ft_ausgabe.zeile(_kt_text("suche", "tiere_fehler", fehler=e,
                                  zusatz=_kt_text("suche", "trotzdem" if E.schreibt_dateien() else "punkt")), stufe="warnung")


def main():
    """Ein Lauf: Einstellungen frisch übernehmen, Grundprüfungen, Sperre gegen Doppelstart, dann der eigentliche Lauf."""
    E.ABBRUCH_ANGEFORDERT = False                     # ein Stopp aus einem früheren Lauf gilt nicht für diesen
    E.LAUF_PAUSE = False                              # Schritt 484: ebenso eine alte Pause
    ft_rechtschreibung.neu_suchen()                   # Schritt 244: ein inzwischen installiertes Wörterbuch gilt
    ft_ki.client = ft_ki.erstelle_client()                      # immer mit den aktuellen Einstellungen (URL, Timeout)
    ft_ort.geo_fehler_folge, ft_ort.geo_abgeschaltet = 0, False   # Ortsauflösung startet jeden Lauf frisch

    if E.NUR_ANALYSIEREN and E.NUR_VERGLEICHEN:
        ft_ausgabe.zeile(_kt_text("start", "beide"), stufe="warnung")
    if E.schreibt_dateien() and E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER and \
            (liegt_in(E.SICHERUNG_ORDNER, E.BILD_ORDNER) or liegt_in(E.BILD_ORDNER, E.SICHERUNG_ORDNER)):
        ft_ausgabe.zeile(_kt_text("start", "ueberschneidung", sicherung=E.SICHERUNG_ORDNER, bilder=E.BILD_ORDNER),
                         art="abbruch", stufe="fehler")
        return
    sperre = None
    if E.schreibt_dateien():
        sperre = LaufSperre(E.SPERR_DATEI)
        try:
            sperre.erwerben()
        except SperreNichtMoeglich as e:
            # Schritt 43: Ohne Sperre könnten zwei Läufe gleichzeitig dieselben Fotos, Sicherungen und das
            # KI-Protokoll schreiben - das ist gefährlicher als ein abgebrochener Lauf. Analysieren und
            # Vergleichsmodus (schreiben keine Fotos) brauchen keine Sperre und laufen weiter.
            ft_ausgabe.zeile(_kt_text("start", "sperre", fehler=e, datei=E.SPERR_DATEI), art="abbruch", stufe="fehler")
            return
        except RuntimeError as e:
            ft_ausgabe.zeile(_kt_text("start", "abbruch", fehler=e), art="abbruch", stufe="fehler")
            return
    # Schritt 69: "Neu taggen" aus dem Fenster Problemfotos - nur die gewählten Fotos, auch wenn sie schon getaggt
    # sind; Überspringen-Schalter und Probelauf gelten dafür nicht (danach wieder wie eingestellt).
    erzwungen = {}
    if E.NUR_DATEIEN is not None:
        for name in ERZWUNGEN_AUS:
            erzwungen[name] = getattr(E, name)
            setattr(E, name, 0 if name == "PROBELAUF_ANZAHL" else False)
    try:
        _lauf()
    finally:
        for name, wert in erzwungen.items():
            setattr(E, name, wert)
        E.NUR_DATEIEN = None
        if sperre:
            sperre.freigeben()


ERZWUNGEN_AUS = ("EXIFTOOL_MARKER_UEBERSPRINGEN", "BEREITS_GETAGGTE_UEBERSPRINGEN", "GLEICHES_MODELL_UEBERSPRINGEN",
                 "PROBLEMBILDER_UEBERSPRINGEN", "PROBELAUF_ANZAHL")


def _lauf():
    print(_kt_text("start", "scanne", ordner=E.BILD_ORDNER))
    ft_ordnerangaben.ordner_angaben_cache_leeren()                        # Schritt 114: Angaben frisch lesen
    angaben_start = {}                                                    # Schritt 402: Stand beim Start
    for o, a in ft_ordnerangaben.ordner_angaben_liste(E.BILD_ORDNER):
        if a.get("unlesbar"):
            # Schritt 425: wie bei der Schutzliste (Schritt 259) - ein schreibender Lauf startet dann nicht
            schreibt = E.schreibt_dateien()
            ft_ausgabe.zeile(_kt_text("start", "angaben_unlesbar" if schreibt else "angaben_unlesbar_vergleich",
                                      ordner=os.path.basename(o.rstrip("\\/")) or o, fehler=a["unlesbar"]),
                             art="abbruch" if schreibt else None, stufe="fehler" if schreibt else "warnung")
            if schreibt:
                return
            continue
        angaben_start[os.path.normcase(os.path.abspath(o))] = a
        # Schritt 361 (Nutzer 13.12.2026: „Ordner-Angaben 12:“ ohne Inhalt – „fehlt hier was?“): auch die Alben
        teile = ([_kt_text("start", "angaben_tags", tags=", ".join(a["tags"]))] if a["tags"] else []) + \
            ([_kt_text("start", "angaben_alben", alben=", ".join(ft_alben.album_anzeige_lang(k) for k in a["alben"]))]
             if a.get("alben") else []) + \
            ([_kt_text("start", "angaben_ort", ort=ft_ordnerangaben.ordner_angaben_ort_text(a))]
             if ft_ordnerangaben.ordner_angaben_ort(a) else []) + \
            ([_kt_text("start", "angaben_entfernt", alben=", ".join(ft_alben.album_anzeige_lang(k)
                                                                   for k in a["alben_entfernt"]))]
             if a.get("alben_entfernt") else [])                 # Schritt 369
        innen = liegt_in(o, E.BILD_ORDNER)                   # Schritt 412: „Fotos_alt“ liegt nicht in „Fotos“
        rel = os.path.relpath(o, E.BILD_ORDNER) if innen else o
        print(_kt_text("start", "angaben", ordner=_kt_text("start", "angaben_bilderordner") if rel == "." else rel,
                       teile=" | ".join(teile)))
    try:
        alle_meta = ft_exiftool.lese_alle_metadaten(E.BILD_ORDNER)
    except RuntimeError as e:
        ft_ausgabe.zeile(_kt_text("start", "exiftool", fehler=e), art="abbruch", stufe="fehler")
        return
    gesamt = len(alle_meta)
    if not gesamt:
        print(_kt_text("start", "keine_bilder", endungen=", ".join(E.ENDUNGEN), ordner=E.BILD_ORDNER))
        return

    protokoll_pfad = os.path.join(E.BILD_ORDNER, E.KI_PROTOKOLL_DATEI)
    try:
        protokoll = ft_protokoll.lade_ki_protokoll(protokoll_pfad)
    except Exception as e:
        ft_ausgabe.zeile(_kt_text("start", "protokoll_kaputt", pfad=protokoll_pfad, fehler=e), art="abbruch", stufe="fehler")
        return
    if os.path.exists(ft_protokoll.journal_pfad(protokoll_pfad)) and E.schreibt_dateien():
        print(_kt_text("start", "journal"))
        # Schritt 515 (Code-Prüfung 514, F5): ist das Protokoll gerade gesperrt (Synchronisierung) oder die Platte voll,
        # endete der Start mit einem Python-Fehlertext - jetzt mit einer Meldung; die Fotos sind noch unberührt
        try:
            ft_protokoll.kompaktiere_ki_protokoll(protokoll, protokoll_pfad)
        except OSError as e:
            ft_ausgabe.zeile(_kt_text("start", "journal_fehler", pfad=protokoll_pfad, fehler=e), art="abbruch", stufe="fehler")
            return
    if E.schreibt_dateien():
        # Schritt 515 (F3): was „Ordner bereinigen“ nach einem Abbruch nicht mehr ins KI-Protokoll schreiben konnte, vor
        # dem Lauf nachziehen - sonst gälten die umbenannten Fotos als neu und ihre früheren KI-Tags als eigene
        try:
            import dateinamen_bereinigen
            nachgeholt = dateinamen_bereinigen.protokolle_nachholen(E.BILD_ORDNER)
        except Exception as e:
            nachgeholt = 0
            ft_ausgabe.zeile(_kt_text("start", "nachholen_fehler", fehler=e), stufe="warnung")
        if nachgeholt:
            try:
                protokoll = ft_protokoll.lade_ki_protokoll(protokoll_pfad)
            except Exception as e:
                ft_ausgabe.zeile(_kt_text("start", "protokoll_kaputt", pfad=protokoll_pfad, fehler=e), art="abbruch",
                                 stufe="fehler")
                return
    weitere = ft_protokoll.lade_weitere_protokolle(protokoll, protokoll_pfad) if E.KI_TAGS_ERSETZEN else 0
    if weitere:
        print(_kt_text("start", "weitere_protokolle", anzahl=ft_zahlen.zahl(weitere)))
    alt_csv = ft_protokoll.rekonstruiere_alte_ki_tags(E.BILD_ORDNER) if (E.ALTE_CSV_AUSWERTEN and E.KI_TAGS_ERSETZEN) else {}

    try:
        b_syn, b_unerw, b_info = ft_bibliotheken.lade_bibliotheken()
        # Schritt 259 (Code-Prüfung): eine unlesbare Schutzliste (z. B. als ANSI gespeichert) - ohne sie fielen beim
        # Ersetzen genau die geschützten Tags weg. Ein schreibender Lauf startet dann nicht.
        if b_info.get("schutz_unlesbar") and E.SCHUTZLISTE_AKTIV and E.schreibt_dateien():
            name, fehler = b_info["schutz_unlesbar"]
            ft_ausgabe.zeile(_kt_text("start", "schutzliste_unlesbar", name=name, fehler=fehler), art="abbruch",
                             stufe="fehler")
            return
        if b_info["dateien"]:
            # Schritt 85: verständlich statt „(+ eigene: 0 / 8)“; eigene Synonyme = Feld + Eigene_Synonyme.txt
            z = ft_zahlen.zahl
            eigene_syn = len(ft_bibliotheken.eigene_synonyme())
            eigene = lambda n: _kt_text("start", "eigene", anzahl=z(n)) if n else ""
            print(_kt_text("start", "bibliotheken", dateien=z(len(b_info["dateien"])), synonyme=z(len(b_syn)),
                           eigene_syn=eigene(eigene_syn), unerwuenscht=z(len(b_unerw)),
                           eigene_unerw=eigene(len(E.UNERWUENSCHTE_TAGS)), bekannt=z(b_info.get("bekannt", 0)),
                           regeln=z(len(b_info["regeln"])), eigene_regeln=eigene(len(E.PROMPT_REGELN))))
        schutz = ft_bibliotheken.geschuetzte_tags()                         # Schritt 140
        if schutz:
            print(_kt_text("start", "schutzliste", anzahl=len(schutz)))
        elif not E.SCHUTZLISTE_AKTIV and (b_info.get("geschuetzt") or E.GESCHUETZTE_TAGS):
            ft_ausgabe.zeile(_kt_text("start", "schutzliste_aus"), stufe="warnung")    # Schritt 235: wieder orange
    except OSError as e:
        ft_bibliotheken.lade_bibliotheken("")                         # eingebaute Listen
        ft_ausgabe.zeile(_kt_text("start", "bibliotheken_fehler", fehler=e), stufe="warnung")
    if E.GPS_ZU_ORT_AUFLOESEN and not E.NUR_ANALYSIEREN:
        print(_kt_text("start", "ort_an", quelle=ft_sprache.text("meldungen", "osm")))

    marker = sum(1 for m in alle_meta.values() if ft_exiftool.pruefe_exiftool_marker(m)[0] == "Ja")
    getaggt = sum(1 for p, m in alle_meta.items() if _schon_getaggt(p, m))
    vokabular_liste = ft_tags.sammle_vokabular_aus_bestand(alle_meta)

    # Nachschlage-Map für exakte Schreibweise aus Hauptkategorien + bestehendem Bestand
    vokabular_map = {t.lower(): t for t in ft_inhalt.hauptkategorien()}
    for t in vokabular_liste:
        vokabular_map.setdefault(t.lower(), t)

    kontext = {
        "vokabular_map": vokabular_map,
        "hierarchie": ft_tags.sammle_hierarchie(alle_meta),
        "protokoll": protokoll,
        "protokoll_pfad": protokoll_pfad,
        "alt_csv": alt_csv,
        "alt_csv_beschr": (ft_protokoll.rekonstruiere_alte_ki_beschreibungen(E.BILD_ORDNER)
                           if (E.ALTE_CSV_AUSWERTEN and E.KI_BESCHREIBUNG_ERSETZEN) else {}),
        "alt_feste": ft_protokoll.rekonstruiere_alte_feste(E.BILD_ORDNER),          # Schritt 117
    }
    # Schritt 70: Ordner ohne jede Vorgeschichte (kein Protokoll, keine alten Berichte) - z. B. eine Kopie. Nur dann
    # gelten Inhalte von Fotos mit Fotiqueta-Marker als frühere KI-Inhalte (MARKER_OHNE_PROTOKOLL_ALS_KI).
    kontext["ohne_vorgeschichte"] = not protokoll and not alt_csv and not kontext["alt_csv_beschr"] \
        and not list(ft_protokoll.alte_auswertungen(E.BILD_ORDNER))
    ft_tags.BESTAND = ft_tags.sammle_bestand(alle_meta, kontext) if E.BESTAND_ANGLEICHEN else {}
    ft_tags.LAUF_FORMEN = {}                                    # Schritt 289: Formen dieses Laufs, neu je Lauf

    z = ft_zahlen.zahl
    alle_ersetzen = E.ALLE_TAGS_ERSETZEN and not E.NUR_ANALYSIEREN
    ft_ausgabe.zeile(_kt_text("start", "bestand", gesamt=z(gesamt), getaggt=z(getaggt), marker=z(marker),
                              offen=z(gesamt - getaggt)),
                     art="bestand", gesamt=gesamt, getaggt=getaggt, offen=gesamt - getaggt)
    # Schritt 250: Sprache der Tags in jedem Lauf nennen (auch Vergleich/Analyse - dort gibt es keine Start-Rückfrage)
    print(_kt_text("start", "tag_sprache", sprache=dict(ft_inhalt.namen()).get(ft_inhalt.sprache(), ft_inhalt.sprache())))
    if vokabular_liste:
        print(_kt_text("start", "vokabular", anzahl=z(len(vokabular_liste))))
    if E.KI_TAGS_ERSETZEN:
        ohne_info = sum(1 for p, m in alle_meta.items()
                        if ft_exiftool.pruefe_exiftool_marker(m)[0] == "Ja"
                        and ft_protokoll.protokoll_schluessel(p) not in protokoll and ft_protokoll.protokoll_schluessel(p) not in alt_csv)
        nur_csv = sum(1 for k in alt_csv if k not in protokoll)
        print(_kt_text("start", "gemerkt", protokoll=z(len(protokoll)), csv=z(nur_csv)))
        # Schritt 134: der Hinweis muss zur Einstellung passen - mit „Alle Tags ersetzen“ entfällt er (Zeile unten),
        # in einem Ordner ohne Vorgeschichte mit MARKER_OHNE_PROTOKOLL_ALS_KI werden die alten Tags ersetzt
        if ohne_info and not alle_ersetzen:
            if E.MARKER_OHNE_PROTOKOLL_ALS_KI and kontext["ohne_vorgeschichte"]:
                ft_ausgabe.zeile(_kt_text("start", "marker_ersetzen", anzahl=ohne_info), stufe="warnung")
            else:
                ft_ausgabe.zeile(_kt_text("start", "marker_behalten", anzahl=ohne_info), stufe="warnung")
    if alle_ersetzen:
        print(_kt_text("start", "alle_ersetzen") + (_kt_text("start", "nur_csv") if E.NUR_VERGLEICHEN else ""))
    if E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN:
        print(_kt_text("start", "vergleichsmodus")
              + (_kt_text("start", "bezeichnung", name=E.VERGLEICH_NAME) if E.VERGLEICH_NAME else ""))
        if E.BEREITS_GETAGGTE_UEBERSPRINGEN or E.EXIFTOOL_MARKER_UEBERSPRINGEN:
            ft_ausgabe.zeile(_kt_text("start", "vergleich_ueberspringen"), stufe="warnung")
    elif E.SICHERUNG_ERSTELLEN and E.schreibt_dateien():
        if E.SICHERUNG_ORDNER:
            print(_kt_text("start", "sicherung_ordner", ordner=os.path.join(E.SICHERUNG_ORDNER, ft_sicherung.LAEUFE_ORDNER)))
        else:
            print(_kt_text("start", "sicherung_neben"))
    if not E.NUR_ANALYSIEREN and not (E.MAX_BILDSEITE and E.MAX_BILDSEITE > 0):
        ft_ausgabe.zeile(_kt_text("start", "bildseite_null"), stufe="warnung")
    print("-" * 70)

    modell = None
    prompt_text = ft_ki.baue_prompt(vokabular_liste)
    if not E.NUR_ANALYSIEREN:
        try:
            modell = ft_ki.waehle_modell()
            ft_ki.MODELL_ABWEICHUNG_GEMELDET.clear()
            ft_ausgabe.zeile(_kt_text("start", "modell", modell=modell), art="modell", modell=modell)
        except RuntimeError as e:
            ft_ausgabe.zeile(_kt_text("start", "abbruch", fehler=e), art="abbruch", stufe="fehler")
            return
        except Exception as e:
            ft_ausgabe.zeile(_kt_text("start", "nicht_erreichbar", server=ft_ki.ki_server_name(), adresse=E.LM_STUDIO_URL,
                                      fehler=e, hilfe=ki_server_hilfe()), art="abbruch", stufe="fehler")
            return

    zu_bearbeiten = sorted(alle_meta.items())
    if E.NUR_DATEIEN is not None:                 # Schritt 69: "Neu taggen" - nur die gewählten Fotos
        gewaehlt = {os.path.normcase(os.path.abspath(p)) for p in E.NUR_DATEIEN}
        zu_bearbeiten = [(p, m) for p, m in zu_bearbeiten if os.path.normcase(os.path.abspath(p)) in gewaehlt]
        print(_kt_text("start", "neu_taggen", anzahl=len(zu_bearbeiten)))
        if len(zu_bearbeiten) < len(gewaehlt):
            ft_ausgabe.zeile(_kt_text("start", "nicht_mehr_da", anzahl=len(gewaehlt) - len(zu_bearbeiten)), stufe="warnung")
        gesamt_lauf = len(zu_bearbeiten)
    else:
        gesamt_lauf = gesamt
    zeilen = []
    bearbeitet = 0
    unerwartet_in_folge = 0
    ki_fehler_folge = 0
    ft_sicherung.starte_lauf_sicherung(modell, art=ft_sicherung.ART_NEU_TAGGEN if E.NUR_DATEIEN is not None
                                       else ft_sicherung.ART_TAGGEN)
    try:
        for nr, (pfad, meta) in enumerate(zu_bearbeiten, 1):
            while E.LAUF_PAUSE and not E.ABBRUCH_ANGEFORDERT:     # Schritt 484: ❚❚ Pause vor dem nächsten Bild
                _time.sleep(0.2)
            if E.ABBRUCH_ANGEFORDERT:
                print(_kt_text("lauf", "abbruch_angefordert"))
                break
            try:
                zeile = verarbeite_bild(pfad, meta, modell, prompt_text, kontext, nr, gesamt_lauf)
                unerwartet_in_folge = 0
            except Exception as e:   # unerwarteter Fehler bei EINEM Bild beendet nicht den ganzen Lauf
                unerwartet_in_folge += 1
                ft_ausgabe.zeile(_kt_text("bild", "unerwartet", nr=z(nr), gesamt=z(gesamt_lauf),
                                          pfad=os.path.relpath(pfad, E.BILD_ORDNER), fehler=f"{type(e).__name__}: {e}"),
                                 art="bild", nr=nr, gesamt=gesamt_lauf, stufe="fehler")
                zeile = {k: "" for k in E.SPALTEN}
                zeile.update({
                    "Zeitpunkt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Status": f"Fehler unerwartet: {type(e).__name__}: {e}",
                    "Ordner": os.path.dirname(os.path.relpath(pfad, E.BILD_ORDNER)) or ".",
                    "Dateiname": os.path.basename(pfad),
                    "Vollstaendiger_Pfad": pfad,
                })
                zeilen.append(zeile)
                if unerwartet_in_folge >= 10:
                    ft_ausgabe.zeile(_kt_text("lauf", "zehn_fehler"), art="abbruch",
                                     stufe="fehler")
                    break
                continue
            zeilen.append(zeile)
            status = zeile["Status"]
            if ft_sicherung.LAUF is not None and ft_sicherung.LAUF.get("platz_fehlt"):
                # Schritt 393: kein Platz mehr für Sicherungen - aufhören, statt die KI umsonst weiterrechnen zu lassen
                ft_ausgabe.zeile(ft_sicherung.LAUF["platz_fehlt"], art="abbruch", stufe="fehler")
                break
            if status.startswith("Fehler KI"):
                ki_fehler_folge += 1
                if E.KI_MAX_FEHLER_FOLGE and ki_fehler_folge >= E.KI_MAX_FEHLER_FOLGE:
                    ft_ausgabe.zeile(_kt_text("lauf", "ki_fehler_folge", anzahl=z(ki_fehler_folge),
                                              server=ft_ki.ki_server_name(), fehler=status), art="abbruch", stufe="fehler")
                    break
            elif not status.startswith(("Übersprungen", "Fehler Bild", "Vorhanden", "Leer")):
                ki_fehler_folge = 0   # die KI hat geantwortet
            if status in ("Aktualisiert", "Vergleich"):
                bearbeitet += 1
                if E.PROBELAUF_ANZAHL and bearbeitet >= E.PROBELAUF_ANZAHL:
                    print(_kt_text("lauf", "probelauf", anzahl=bearbeitet))
                    break
    except KeyboardInterrupt:
        print(_kt_text("lauf", "abgebrochen"))
    finally:
        if ft_sicherung.LAUF is not None and ft_sicherung.LAUF["angelegt"]:
            ft_ausgabe.zeile(_kt_text("lauf", "sicherung", anzahl=ft_sicherung.LAUF["anzahl"], ordner=ft_sicherung.LAUF["ordner"]),
                             art="gesichert", anzahl=ft_sicherung.LAUF["anzahl"])
        ft_sicherung.beende_lauf_sicherung()
        ft_tags.BESTAND = {}                                   # gilt nur für diesen Lauf
        if E.schreibt_dateien() and (bearbeitet or os.path.exists(ft_protokoll.journal_pfad(protokoll_pfad))):
            try:
                ft_protokoll.kompaktiere_ki_protokoll(kontext["protokoll"], protokoll_pfad)
            except Exception as e:
                ft_ausgabe.zeile(_kt_text("lauf", "kompaktieren", fehler=e), stufe="warnung")
        if zeilen:
            status_zaehler = Counter(z["Status"].split(":")[0].split(" (")[0] for z in zeilen)
            # Schritt 211: Kennung mit den Zahlen - die Schlüssel sind die festen CSV-Status (Regel 8)
            # Schritt 225: angezeigt wird der Status in der Programmsprache (status_anzeige), gezählt nach CSV-Status
            inhalt = ", ".join(_kt_text("ergebnis_teil", status=status_anzeige(k), anzahl=z(v))
                               for k, v in status_zaehler.most_common())
            # Schritt 405: reiner Vergleichslauf - „Verglichen: 10 Fotos“ statt „Ergebnis: Vergleich: 10“
            nur_verglichen = set(status_zaehler) == {"Vergleich"}
            text = _kt_text("ergebnis", inhalt=inhalt)
            if nur_verglichen:
                inhalt = text = _kt_text("ergebnis_verglichen", anzahl=status_zaehler["Vergleich"])
            ft_ausgabe.zeile(text, art="ergebnis", inhalt=inhalt, ganz=nur_verglichen, zaehler=dict(status_zaehler),
                             fehler=sum(v for k, v in status_zaehler.items() if k.startswith("Fehler")),
                             aktualisiert=status_zaehler.get("Aktualisiert", 0),
                             nachgetragen=sum(1 for zl in zeilen if ft_ordnerangaben.ordner_angaben_nachgetragen(zl)))
            if E.schreibt_dateien():
                # Schritt 54: Bestand nach dem Lauf ohne erneutes Einlesen - jedes "Aktualisiert" hat KI-Tags
                # geschrieben; neu getaggt sind die Bilder, die vorher weder Sach-Tags noch Beschreibung hatten.
                # Schritt 433: Fotos, die ohne KI nur die Ordner-Angaben bekamen, bleiben „ohne Tags“ (anders als 425)
                neu = sum(1 for zl in zeilen if zl["Status"] == "Aktualisiert" and not _schon_getaggt(
                    zl["Vollstaendiger_Pfad"], alle_meta.get(zl["Vollstaendiger_Pfad"]) or {}))
                ft_ausgabe.zeile(_kt_text("lauf", "bestand_nach", gesamt=z(gesamt), getaggt=z(getaggt + neu),
                                          offen=z(gesamt - getaggt - neu)), art="bestand",
                                 nach_lauf=True, gesamt=gesamt, getaggt=getaggt + neu, offen=gesamt - getaggt - neu)
            if E.schreibt_dateien() and not E.ABBRUCH_ANGEFORDERT:
                ordner_angaben_offen_nach_lauf(alle_meta, zeilen, angaben_start)         # Schritt 402
                ordner_angaben_entfernt_nach_lauf(alle_meta, zeilen, angaben_start)      # Schritt 369
            # Schritt 69: Befunde schreibender Läufe für das Fenster "Problemfotos" merken; dort abgehakte Fotos
            # (gleicher Grund) erscheinen nicht mehr in der Liste
            # Schritt 126: auch Vergleichsläufe (sonst meldete die Ausgabe „Bitte ansehen (1)“, das Fenster aber nichts)
            daten = (ft_problemfotos.nach_lauf(E.BILD_ORDNER, zeilen, vergleich=E.NUR_VERGLEICHEN)
                     if E.schreibt_dateien() or E.NUR_VERGLEICHEN else None)
            abgehakt = ft_problemfotos.abgehakte_schluessel(daten) if daten else set()
            zu_melden = [z for z in zeilen
                         if ft_problemfotos.schluessel(ft_problemfotos.rel_aus_zeile(z)) not in abgehakt]
            ansehen = ft_bildpruefung.liste_zum_ansehen(zu_melden)       # Schritt 49: Liste am Laufende
            weggelassen = len(ft_bildpruefung.liste_zum_ansehen(zeilen)) - len(ansehen)
            rs = ft_rechtschreibung.rechtschreib_zusammenfassung(zl.get("Hinweis", "") for zl in zeilen)   # Schritt 79
            if rs:
                ft_ausgabe.zeile(rs, art="rechtschreibung")
            orte = ft_ort.ort_zusammenfassung(zeilen)                 # Schritt 83
            if orte:
                # Schritt 235 (Code-Prüfung): abgeschaltete Ortsauflösung wieder orange (früher am Wort erkannt)
                ft_ausgabe.zeile(orte, art="ortsdaten", stufe="warnung" if (not E.GPS_ZU_ORT_AUFLOESEN
                                                                           or ft_ort.geo_abgeschaltet) else None)
            if ansehen:
                ft_ausgabe.zeile(_kt_text("lauf", "ansehen", anzahl=z(len(ansehen))), art="ansehen", anzahl=len(ansehen))
                for eintrag, stufe in ft_bildpruefung.liste_zum_ansehen(zu_melden, mit_stufe=True):
                    ft_ausgabe.zeile("  " + eintrag, stufe=stufe)
            if weggelassen:
                print(_kt_text("lauf", "abgehakt", anzahl=weggelassen))
            if gesichter_im_lauf_suchen() and not E.ABBRUCH_ANGEFORDERT:
                # Schritt 426: beide Suchen teilen sich EINEN Durchgang des Balkens
                gesichter_nach_lauf(zeilen, (0, 2 if tiere_im_lauf_suchen() else 1))     # Schritt 71
            if tiere_im_lauf_suchen() and not E.ABBRUCH_ANGEFORDERT:
                tiere_nach_lauf(zeilen, (1, 2) if gesichter_im_lauf_suchen() else (0, 1))      # Schritt 187
        if E.CSV_EXPORTIEREN:
            csv_pfad = speichere_csv_bericht(zeilen, E.BILD_ORDNER)
            if csv_pfad and E.UEBERSICHT_ERSTELLEN and not E.NUR_ANALYSIEREN:
                speichere_uebersicht(csv_pfad)
        # Schritt 333 (Nutzer 13.12.2026): Inhaltsverzeichnis „was steht jetzt in den Fotos“ - in allen Modi, liest die Fotos
        # des Laufs frisch (auch Änderungen außerhalb des Laufs); nach einem Abbruch nicht
        if zeilen and E.INHALTSVERZEICHNIS_ERSTELLEN and not E.ABBRUCH_ANGEFORDERT:
            ft_verzeichnis.verzeichnis_nach_lauf(sorted(alle_meta), E.BILD_ORDNER, abbruch=lambda: E.ABBRUCH_ANGEFORDERT)
        if E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN and zeilen and modell:
            try:
                aktualisiere_vergleich(zeilen, E.BILD_ORDNER, modell)
            except Exception as e:
                ft_ausgabe.zeile(_kt_text("vergleich_fehler", fehler=e), stufe="warnung")


# ----------------------------------------------------------------------------
# Start: Ordner und Modell wählen (Parameter > Abfrage > Einstellungen oben)
# ----------------------------------------------------------------------------
LETZTE_WAHL_DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Fotiqueta_letzte_Wahl.json")


def lade_letzte_wahl():
    try:
        with open(LETZTE_WAHL_DATEI, encoding="utf-8") as f:
            daten = json.load(f)
        return daten if isinstance(daten, dict) else {}
    except Exception:
        return {}


def speichere_letzte_wahl(ordner, modell):
    try:
        with open(LETZTE_WAHL_DATEI, "w", encoding="utf-8") as f:
            json.dump({"ordner": ordner, "modell": modell}, f, ensure_ascii=False, indent=1)
    except OSError:
        pass   # unwichtig: nur ein Vorschlag für den nächsten Start


def frage(text):
    try:
        return input(text).strip()
    except EOFError:
        return ""


def bereinige_pfad(text):
    """Pfad aus Eingabe/Parameter: Leerraum und Anführungszeichen weg (beim Hineinziehen ins Fenster), ~ auflösen."""
    text = str(text or "").strip().strip('"').strip("'").strip()
    return os.path.abspath(os.path.expanduser(text)) if text else ""


def frage_ordner(vorschlag):
    while True:
        eingabe = frage(_kt_text("befehlszeile", "ordner_frage", vorschlag=vorschlag))
        pfad = bereinige_pfad(eingabe) if eingabe else vorschlag
        if pfad and os.path.isdir(pfad):
            return pfad
        print(_kt_text("befehlszeile", "ordner_fehlt", pfad=pfad))


def ki_server_hilfe():
    """Schritt 176: was tun, wenn der KI-Server nicht antwortet - je nach gewähltem Server."""
    if E.KI_SERVER == "ollama":
        return _kt_text("befehlszeile", "hilfe_ollama")
    return _kt_text("befehlszeile", "hilfe_lmstudio")


def frage_modell(vorschlag, modelle):
    std = 0
    for i, m in enumerate(modelle):
        if vorschlag and m.lower() == str(vorschlag).lower():
            std = i
    if len(modelle) == 1:
        print(_kt_text("befehlszeile", "einziges", modell=modelle[0]))
        return modelle[0]
    print(_kt_text("befehlszeile", "verfuegbar", server=ft_ki.ki_server_name()))
    for i, m in enumerate(modelle, 1):
        print(f"  {i:>2}) {m}{_kt_text('befehlszeile', 'vorschlag') if i - 1 == std else ''}")
    while True:
        eingabe = frage(_kt_text("befehlszeile", "modell_frage", nr=std + 1))
        if not eingabe:
            return modelle[std]
        if eingabe.isdigit() and 1 <= int(eingabe) <= len(modelle):
            return modelle[int(eingabe) - 1]
        for m in modelle:
            if m.lower() == eingabe.lower():
                return m
        print(_kt_text("befehlszeile", "ungueltig"))


def start_auswahl(argv=None):
    """
    Legt BILD_ORDNER und MODELL für diesen Lauf fest. Reihenfolge:
    1. Parameter beim Aufruf  2. Abfrage im Fenster (BEIM_START_FRAGEN)  3. Werte aus den Einstellungen.
    Gibt (ok, interaktiv) zurück.
    """
    parser = argparse.ArgumentParser(description=_kt_text("befehlszeile", "beschreibung"))
    parser.add_argument("ordner", nargs="?", help=_kt_text("befehlszeile", "hilfe_ordner"))
    parser.add_argument("--modell", "-m", help=_kt_text("befehlszeile", "hilfe_modell"))
    parser.add_argument("--ohne-fragen", action="store_true",
                        help=_kt_text("befehlszeile", "hilfe_ohne_fragen"))
    parser.add_argument("--vergleich", nargs="?", const="", metavar="NAME",
                        help=_kt_text("befehlszeile", "hilfe_vergleich"))
    args = parser.parse_args(argv)
    if args.vergleich is not None:
        E.NUR_VERGLEICHEN = True
        if args.vergleich.strip():
            E.VERGLEICH_NAME = args.vergleich.strip()
        print(_kt_text("befehlszeile", "vergleich_an",
                       name=_kt_text("befehlszeile", "vergleich_name", name=E.VERGLEICH_NAME) if E.VERGLEICH_NAME else ""))

    interaktiv = bool(E.BEIM_START_FRAGEN and not args.ohne_fragen and sys.stdin is not None and sys.stdin.isatty())
    letzte = lade_letzte_wahl() if (E.LETZTE_WAHL_MERKEN and interaktiv) else {}

    # --- Ordner ---
    if args.ordner:
        ordner = bereinige_pfad(args.ordner)
    elif interaktiv:
        vorschlag = letzte.get("ordner") if os.path.isdir(str(letzte.get("ordner") or "")) else E.BILD_ORDNER
        ordner = frage_ordner(vorschlag)
    else:
        ordner = E.BILD_ORDNER
    if not os.path.isdir(ordner):
        ft_ausgabe.zeile(_kt_text("befehlszeile", "kein_ordner", ordner=ordner), art="abbruch", stufe="fehler")
        return False, interaktiv
    E.BILD_ORDNER = os.path.abspath(ordner)

    # --- Modell ---
    if args.modell:
        E.MODELL = args.modell.strip()
    elif interaktiv and not E.NUR_ANALYSIEREN:
        try:
            modelle = ft_ki.modell_liste()
        except Exception as e:
            ft_ausgabe.zeile(_kt_text("start", "nicht_erreichbar", server=ft_ki.ki_server_name(), adresse=E.LM_STUDIO_URL,
                                      fehler=e, hilfe=ki_server_hilfe()), art="abbruch", stufe="fehler")
            return False, interaktiv
        if not modelle:
            ft_ausgabe.zeile(_kt_text("befehlszeile", "kein_modell", server=ft_ki.ki_server_name()), art="abbruch", stufe="fehler")
            return False, interaktiv
        E.MODELL = frage_modell(letzte.get("modell") or E.MODELL, modelle)

    if E.LETZTE_WAHL_MERKEN and interaktiv:
        speichere_letzte_wahl(E.BILD_ORDNER, E.MODELL)
    print("-" * 70)
    return True, interaktiv


if __name__ == "__main__":
    ok, interaktiv = start_auswahl()               # Sprache: beim Laden gelesen (Schritt 229)
    if ok:
        try:
            main()
        except FileNotFoundError as e:
            ft_ausgabe.zeile(_kt_text("befehlszeile", "nicht_gefunden", fehler=e), art="abbruch", stufe="fehler")
        except Exception:
            import traceback
            traceback.print_exc()
    if interaktiv:   # bei Doppelklick bleibt das Fenster offen, damit das Ergebnis lesbar ist
        frage(_kt_text("befehlszeile", "fertig"))
