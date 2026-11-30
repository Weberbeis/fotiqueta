"""
Fotiqueta V26.11.30 (Nacharbeiten, neue Vorgaben nach Updates, einheitliche Optik; früher „Foto-Tagger“)
KI-Verschlagwortung mit LM Studio oder Ollama (lokal) + ExifTool + optionaler Ortsauflösung
+ konsistentem Tag-Vokabular (Bestand, Hauptkategorien & Synonyme) + lokaler Gesichts- und Haustiererkennung.

Version V26.11.30, freigegeben am 30.11.2026 (V26.11.20 = Schritt 1-25, V26.11.21 = Schritt 26-41, V26.11.22 = Schritt 42-46, V26.11.23 = Schritt 47-68, V26.11.24 = Schritt 69-123, V26.11.28 = Schritt 124-185, V26.11.29 = Schritt 186-202, V26.11.30 = Schritt 203-209).
Release-Notes: Release_Notes_Fotiqueta_V26.11.30.txt, Anleitung: Ordner Anleitung (Einstieg 00_Uebersicht.pdf)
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

VERSION = "26.11.30"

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
               'ft_verknuepfung', 'ft_ordnerangaben', 'ft_tageditor', 'ft_tiere', 'ft_sprache', 'ft_nacharbeiten')
for _n in _MODULNAMEN:
    sys.modules.pop(_n, None)
import ft_einstellungen as E
E.VERSION = VERSION   # die Versionsnummer steht für die Hilfsskripte im Kern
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
import ft_sprache        # Schritt 205: Texte aus sprachen\Texte_<kürzel>.json - nur als ft_sprache.NAME
import ft_nacharbeiten   # Schritt 205: ebenso nicht in _MODULE (Namen wie GRUPPEN gibt es schon) - ft_nacharbeiten.NAME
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
def verarbeite_bild(pfad, meta, modell, prompt_text, kontext, nr, gesamt):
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

    hat_inhalt = ft_tags.hat_sach_tags_oder_beschreibung(meta)   # Gesichter/Personen allein zählen nicht

    if E.NUR_ANALYSIEREN:
        status = "Vorhanden (Analyse)" if hat_inhalt else "Leer (Analyse)"
        print(f"{praefix} [{status} | ExifTool: {et_status}] {rel_pfad}")
        return fertig(status)

    if E.EXIFTOOL_MARKER_UEBERSPRINGEN and et_status == "Ja":
        print(f"{praefix} [Übersprungen (Marker)] {rel_pfad}")
        return fertig("Übersprungen (ExifTool-Marker vorhanden)")

    if E.BEREITS_GETAGGTE_UEBERSPRINGEN and hat_inhalt:
        print(f"{praefix} [Übersprungen (bereits getaggt / digiKam)] {rel_pfad}")
        return fertig("Übersprungen (bereits getaggt / digiKam)")

    if E.GLEICHES_MODELL_UEBERSPRINGEN and not E.NUR_VERGLEICHEN and modell:
        eintrag = kontext["protokoll"].get(schluessel)
        if isinstance(eintrag, dict) and eintrag.get("status") == "done" and \
                str(eintrag.get("modell") or "").lower() == str(modell).lower():
            print(f"{praefix} [Übersprungen (gleiches Modell)] {rel_pfad}")
            return fertig("Übersprungen (schon mit diesem Modell getaggt)")

    # Problembild-Erkennung vor der KI (Schritt 49): fast schwarz/weiß/einfarbig -> ohne KI überspringen (zählt nicht
    # als KI-Fehler); möglicherweise unscharf -> trotzdem taggen, nur Hinweis (und Liste am Laufende)
    pruefung = ft_bildpruefung.pruefe_bild(pfad) if (E.PROBLEMBILDER_UEBERSPRINGEN or E.UNSCHAERFE_HINWEIS) else None
    if pruefung and pruefung["art"] and E.PROBLEMBILDER_UEBERSPRINGEN:
        grund = ft_bildpruefung.GRUND[pruefung["art"]]
        print(f"{praefix} [Übersprungen ({grund})] {rel_pfad} - ohne KI, Bild bleibt unverändert")
        return fertig(f"Übersprungen ({grund})", Hinweis=ft_bildpruefung.messwerte_text(pruefung))
    if pruefung and pruefung["unscharf"] and E.UNSCHAERFE_HINWEIS:
        zeile["Hinweis"] = "; ".join(h for h in (ft_bildpruefung.unscharf_hinweis(pruefung), zeile["Hinweis"]) if h)

    ft_ki.LETZTES_ANTWORT_MODELL = None
    try:
        zusatz = (ft_ki.ordner_hinweis(pfad) + ft_ki.aufnahmezeit_hinweis(meta)          # Ordnername: Schritt 60
                  + ft_ki.kontext_hinweis(meta, ft_protokoll.hole_alte_ki(kontext, schluessel, meta)["subject"])
                  + ft_ordnerangaben.ordner_angaben_hinweis(angaben, mit_ort=not gps_str))   # Schritt 114
        beschreibung, ki_tags = ft_ki.analysiere_bild(pfad, modell, prompt_text + zusatz, vokabular_map)
    except ft_ki.BildFehler as e:
        print(f"{praefix} [Bild nicht lesbar] {rel_pfad}: {e}")
        return fertig(f"Fehler Bild: {e}")
    except Exception as e:
        print(f"{praefix} [Fehler bei KI-Analyse] {rel_pfad}: {e}")
        return fertig(f"Fehler KI: {e}")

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
                [t for t in ki_tags if t.lower() in {str(k).lower() for k in E.HAUPTKATEGORIEN}])
            beschreibung = beschreibung2
            ki_tags = list(dict.fromkeys(ki_tags2 + oberbegriffe))
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_ki.KATEGORIEN_HINWEIS_OK) if h)
        else:
            ft_tags.LETZTE_ANGLEICHUNGEN[:] = erste_angleichungen
            ft_ki.LETZTES_ANTWORT_MODELL = erstes_modell
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ft_ki.KATEGORIEN_HINWEIS_BLEIBT) if h)

    # Ins Protokoll und in die CSV kommt das Modell, das laut LM Studio TATSÄCHLICH geantwortet hat - LM Studio
    # leitet Anfragen an ein nicht passendes Modell (z. B. Embedding) still an ein anderes geladenes weiter.
    geantwortet = ft_ki.LETZTES_ANTWORT_MODELL
    if geantwortet and modell and geantwortet.lower() != str(modell).lower():
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], f"Geantwortet hat {geantwortet} (gewählt: {modell})") if h)
        if (modell, geantwortet) not in ft_ki.MODELL_ABWEICHUNG_GEMELDET:
            ft_ki.MODELL_ABWEICHUNG_GEMELDET.add((modell, geantwortet))
            print(f"[Warnung] Gewählt ist '{modell}', {ft_ki.ki_server_name()} hat aber mit '{geantwortet}' geantwortet - "
                  f"Protokoll und CSV vermerken '{geantwortet}'.")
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
    if angeglichen:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "An Bestand angeglichen: " + ", ".join(angeglichen)) if h)

    # Zu wenige brauchbare Tags = unbrauchbare Antwort: NICHTS schreiben (sonst würden frühere KI-Tags gelöscht)
    if E.KI_MAX_TAGS and len(ki_tags) > E.KI_MAX_TAGS:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"],
                                     f"{len(ki_tags) - E.KI_MAX_TAGS} weitere KI-Tags abgeschnitten (KI_MAX_TAGS)") if h)
        ki_tags = ki_tags[:E.KI_MAX_TAGS]
    zeile["KI_Antwort_Tags"] = ", ".join(ki_tags)
    if not ki_tags:
        # Gar nichts Brauchbares: das Modell arbeitet nicht richtig -> zählt für den Abbruch nach KI_MAX_FEHLER_FOLGE
        print(f"{praefix} [Fehler bei KI-Analyse] {rel_pfad}: keine brauchbaren Tags - Bild bleibt unverändert")
        return fertig("Fehler KI: keine brauchbaren Tags", Neu_Beschreibung=beschreibung)
    if len(ki_tags) + len(zu_viele) < E.KI_MIN_TAGS:
        # Wenige, aber vorhandene Tags: oft ein schlichtes Motiv oder Dokument - Bild bleibt unverändert, Lauf geht weiter
        print(f"{praefix} [Übersprungen (zu wenige KI-Tags)] {rel_pfad}: {len(ki_tags)} von mindestens "
              f"{E.KI_MIN_TAGS} ({', '.join(ki_tags)}) - Bild bleibt unverändert")
        return fertig(f"Übersprungen (zu wenige KI-Tags: {len(ki_tags)}, mindestens {E.KI_MIN_TAGS})",
                      Neu_Beschreibung=beschreibung)

    # Schritt 70: Anlass aus dem Ordnernamen ("Firmung_Max" -> "Firmung") als Tag für JEDES Foto des Ordners -
    # die KI nannte ihn sonst nur bei einem Teil der Fotos und griff zu "Ausflug"/"Fest". Zählt nicht für die Mindestzahl.
    ki_tags, anlass = ft_ki.anlass_aus_ordner(ki_tags, pfad)
    if anlass:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], f"Anlass aus Ordnername: {anlass}") if h)
    # Schritt 70: Rechtschreibung neuer Tags (Windows-Prüfung); bekannte Begriffe werden nicht geprüft
    bekannt = set(vokabular_map) | set(ft_tags.BESTAND) | {h.lower() for h in E.HAUPTKATEGORIEN} | \
        ft_bibliotheken.bekannte_woerter()                                   # Schritt 79: eigene Liste
    ki_tags, rs_hinweis = ft_rechtschreibung.pruefe_tags(ki_tags, beschreibung, bekannt)
    if rs_hinweis:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], rs_hinweis) if h)
    # Schritt 200 (externe Prüfung): „Unbekannte weglassen“ kann KI-Tags entfernen - die Mindestzahl gilt auch danach,
    # sonst wurden frühere KI-Tags ersetzt, ohne dass genug neue kamen (bei 0 sogar ganz ohne Ersatz gelöscht)
    rest = [t for t in ki_tags if not anlass or t.lower() != anlass.lower()]
    if not rest or len(rest) + len(zu_viele) < E.KI_MIN_TAGS:
        print(f"{praefix} [Übersprungen (zu wenige KI-Tags)] {rel_pfad}: nach der Rechtschreibprüfung {len(rest)} von "
              f"mindestens {E.KI_MIN_TAGS} - Bild bleibt unverändert")
        return fertig(f"Übersprungen (zu wenige KI-Tags: {len(rest)}, mindestens {E.KI_MIN_TAGS})",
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
    if not [t for t in ki_tags if not anlass or t.lower() != anlass.lower()]:
        # Schritt 200: alle KI-Tags fielen als Oberbegriff/Doppelung weg - nichts ersetzen (frühere KI-Tags bleiben)
        print(f"{praefix} [Übersprungen (zu wenige KI-Tags)] {rel_pfad}: nach dem Abgleich mit den vorhandenen Tags "
              f"bleibt kein neuer KI-Tag - Bild bleibt unverändert")
        return fertig(f"Übersprungen (zu wenige KI-Tags: 0, mindestens {E.KI_MIN_TAGS})", Neu_Beschreibung=beschreibung)

    # Ort erst nach erfolgreicher KI-Antwort abfragen (keine Anfragen für Bilder, die ohnehin scheitern)
    ortsdaten = ft_ort.ermittle_ortsdaten(lat, lon) if (E.GPS_ZU_ORT_AUFLOESEN and gps_str) else None
    if gps_str:                                                                  # Schritt 83
        zeile["Ortsdaten_Status"] = ("Ortsauflösung aus" if not E.GPS_ZU_ORT_AUFLOESEN else "Ort ermittelt" if ortsdaten
                                     else "abgeschaltet nach Fehlern" if ft_ort.geo_abgeschaltet
                                     else "kein Ort gefunden" if ft_ort.letzte_ursache == "kein Ort"   # Schritt 139
                                     else "ohne Ergebnis")
    elif ft_ordnerangaben.ordner_angaben_ort(angaben):
        # Schritt 114: Foto ohne GPS, aber der Ort steht in den Ordner-Angaben - geht nicht ins Internet, gilt daher
        # auch bei abgeschalteter Ortsauflösung. Echte Koordinaten haben immer Vorrang.
        ortsdaten = ft_ordnerangaben.ordner_angaben_ort(angaben)
        zeile["Ortsdaten_Status"] = ft_ort.ORT_AUS_ORDNER

    if ortsdaten:
        ki_tags += ft_tags.ort_tags(ortsdaten, vokabular_map)
    else:
        # Keine (neuen) Ortsdaten: früher gesetzte Ortstags nicht mit den alten KI-Tags wegwerfen
        behalten = ft_tags.behalte_ort_tags(meta, ft_protokoll.hole_alte_ki(kontext, schluessel, meta)["subject"], vokabular_map)
        ki_tags += behalten
        ort_hinweis = ""
        if E.GPS_ZU_ORT_AUFLOESEN and gps_str:
            ort_hinweis = ("Ortsauflösung: kein Ort gefunden" if zeile["Ortsdaten_Status"] == "kein Ort gefunden"
                           else "Ortsauflösung ohne Ergebnis") + (" - vorhandene Ortstags beibehalten" if behalten else "")
        elif behalten:
            ort_hinweis = "Ortsauflösung aus - vorhandene Ortstags beibehalten"
        if ort_hinweis:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ort_hinweis) if h)

    plan = ft_tags.plane_tags(meta, ki_tags, kontext, schluessel, feste=angaben["tags"])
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
    angepasst_info = f" (angepasst: {', '.join(plan['angepasst'])})" if plan.get("angepasst") else ""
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
        print(f"{praefix} [Vergleich] {rel_pfad} -> {beschreibung} [{zeile['KI_Antwort_Tags']}]"
              f"{angepasst_info}{ort_anzeige}")
        return fertig(
            "Vergleich", ortsdaten,
            Neu_Beschreibung=beschreibung,
            Gesamte_Bereinigte_Tags=tags_anzeige,
            KI_Tags_neu=", ".join(plan["ki_subject"]),
            KI_Tags_entfernt=", ".join(plan["entfernt"]),
            digiKam_TagsList_neu=", ".join(plan["ki_tagslist"]),
        )

    # Nichts zu ändern? Dann Datei nicht anfassen (kein MetadataDate, kein OneDrive-Upload).
    if E.UNVERAENDERTE_NICHT_SCHREIBEN and ft_tags.ist_unveraendert(plan, meta, beschreibung, vorhanden_fuer_schreiben,
                                                          ortsdaten, et_status):
        try:
            ft_protokoll.merke_ki_eintrag(kontext, schluessel, ft_protokoll.endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan,
                                                                       beschr_danach, modell))
        except OSError as e:   # unkritisch: die Datei bleibt ja unverändert, das alte Protokoll stimmt weiter
            print(f"{praefix} [Warnung] Protokoll nicht aktualisiert ({e})")
        print(f"{praefix} [Unverändert] {rel_pfad}{ort_anzeige}")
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
            print(f"{praefix} [Fehler Sicherung] {rel_pfad}: {e} - Bild wird nicht geschrieben")
            return fertig(f"Fehler Sicherung: {e}", ortsdaten)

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
        print(f"{praefix} [Fehler Protokoll] {rel_pfad}: {e} - Bild wird nicht geschrieben")
        return fertig(f"Fehler Protokoll: {e}", ortsdaten)

    try:
        ft_exiftool.schreibe_metadaten(pfad, beschreibung, plan, vorhanden_fuer_schreiben, ortsdaten,
                           marker_vorhanden=(et_status == "Ja"))
    except Exception as e:
        # Der pending-Eintrag bleibt absichtlich stehen (Obermenge, ungefährlich).
        # Die Lauf-Sicherung bleibt ebenfalls (Schritt 29): Nach einem Schreibfehler - vor allem nach einem
        # abgebrochenen ExifTool - ist nicht sicher, dass das Bild unverändert ist. "Lauf rückgängig" holt dann
        # den Stand vorher zurück; war das Bild doch unverändert, wird nur dieselbe Datei zurückkopiert.
        print(f"{praefix} [Fehler beim Schreiben] {rel_pfad}: {e}")
        return fertig(f"Fehler Schreiben: {e}", ortsdaten)

    fertig_eintrag = ft_protokoll.endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan, beschr_danach, modell)
    try:
        ft_protokoll.merke_ki_eintrag(kontext, schluessel, fertig_eintrag)
    except OSError as e:
        # Der pending-Eintrag deckt den Zustand weiterhin ab; im Speicher gilt der endgültige Stand.
        kontext["protokoll"][schluessel] = fertig_eintrag
        print(f"{praefix} [Warnung] Abschluss-Eintrag nicht ins Journal geschrieben ({e}) - pending-Eintrag bleibt gültig")

    entfernt_info = f" (ersetzt: {', '.join(plan['entfernt'])})" if plan["entfernt"] else ""
    print(f"{praefix} [Fertig] {rel_pfad} -> {beschreibung} [{tags_anzeige}]{entfernt_info}{angepasst_info}"
          f"{ort_anzeige}")
    return fertig(
        "Aktualisiert", ortsdaten,
        ExifTool_Marker_Details=et_details or f"Neu gesetzt: {E.MARKER}",
        Neu_Beschreibung=beschreibung if schreibt_beschr else "(unverändert)",
        Gesamte_Bereinigte_Tags=tags_anzeige,
        KI_Tags_neu=", ".join(plan["ki_subject"]),
        KI_Tags_entfernt=", ".join(plan["entfernt"]),
        digiKam_TagsList_neu=", ".join(plan["ki_tagslist"]),
    )


def speichere_csv_bericht(zeilen, ordner):
    if not zeilen:
        return
    art = "Vergleich" if E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN else "Auswertung"
    zusatz = ""
    if art == "Vergleich" and E.VERGLEICH_NAME:
        zusatz = "_" + re.sub(r'[\\/:*?"<>|\s]+', "_", E.VERGLEICH_NAME).strip("_")[:40]
    pfad = os.path.join(ordner, f"{E.BERICHT_VORSILBE}Tagging_{art}_{datetime.now():%Y-%m-%d_%H-%M-%S}{zusatz}.csv")
    with open(pfad, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=E.SPALTEN, delimiter=";")
        writer.writeheader()
        writer.writerows(zeilen)
    print("-" * 70)
    print(f"CSV-Auswertung gespeichert unter: {pfad}")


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
                spalten = list(leser.fieldnames or feste)
                for z in leser:
                    if z.get("Datei"):
                        zeilen_alt[z["Datei"]] = z
        except Exception as e:
            print(f"[Hinweis] Vergleichsübersicht nicht lesbar ({e}) - wird neu angelegt.")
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
            eintrag[spalte_tags] = f"({z['Status'][:80]})"
            eintrag[spalte_beschr] = ""
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        schreiber = csv.DictWriter(f, fieldnames=spalten, delimiter=";", extrasaction="ignore")
        schreiber.writeheader()
        for datei in sorted(zeilen_alt):
            schreiber.writerow(zeilen_alt[datei])
    try:
        os.replace(tmp, pfad)
        print(f"Vergleichsübersicht aktualisiert: {pfad}")
    except OSError:
        ersatz = pfad.replace(".csv", f"_{datetime.now():%Y-%m-%d_%H-%M-%S}.csv")
        os.replace(tmp, ersatz)
        print(f"[Hinweis] {os.path.basename(pfad)} ist gesperrt (in einem anderen Programm geöffnet?) - gespeichert als {ersatz}")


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
            raise RuntimeError("Fotiqueta läuft auf diesem PC bereits. Bitte warten Sie, bis der andere Lauf fertig ist.")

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


def gesichter_nach_lauf(zeilen):
    """Schritt 71: nach einem schreibenden Lauf die Gesichter der bearbeiteten Fotos suchen (Fenster „Gesichter“).
    Fehler hier stören den Lauf nie - die Tags sind schon geschrieben (im Vergleichsmodus wird nichts geschrieben)."""
    ok, grund = ft_gesichter.verfuegbar()
    if not ok:
        print(f"[Hinweis] Gesichtserkennung übersprungen: {grund}")
        return
    pfade = [z["Vollstaendiger_Pfad"] for z in zeilen
             if z.get("Vollstaendiger_Pfad") and not str(z.get("Status", "")).startswith("Fehler")]
    if not pfade:
        return
    try:
        z = ft_zahlen.zahl
        # Schritt 115: sofort sagen, was jetzt passiert - vorher kam erst am Ende eine Zeile (Nutzer sah nichts)
        dauer = len(pfade) * 0.3
        print(f"Gesichter suchen in {z(len(pfade))} bearbeiteten Foto(s) … "
              f"({'etwa ' + ft_zahlen.restzeit_text(dauer * 1.2).replace('noch ca. ', '') if dauer >= 60 else 'kurz'}"
              f", Stoppen möglich)")
        od = ft_gesichter.OrdnerDaten(E.BILD_ORDNER)
        n = od.suche(dateien=pfade, abbruch=lambda: E.ABBRUCH_ANGEFORDERT)
        offen, fotos = ft_gesichter.Vorschlaege(od).offen_zahl()
        print(f"Gesichter: {z(n)} Foto(s) untersucht – offen: {z(offen)} Gesichter in {z(fotos)} Fotos "
              f"(Fenster „Gesichter“)" if offen else f"Gesichter: {z(n)} Foto(s) untersucht – nichts offen.")
    except Exception as e:
        print(f"[Hinweis] Gesichtersuche nicht möglich ({e})"
              + (" - die Tags sind trotzdem geschrieben." if E.schreibt_dateien() else "."))


def tiere_im_lauf_suchen():
    """Schritt 187: Tiere nach dem Lauf suchen? Normaler (schreibender) Durchlauf mit TIERE_IM_LAUF; Schritt 189: im
    Vergleichsmodus nur zusätzlich mit TIERE_IM_VERGLEICH (wie die Gesichter: erst nach dem letzten Foto, die Suche
    schreibt nichts in die Fotos). Nie bei „Nur analysieren“."""
    if not E.TIERE_IM_LAUF:
        return False
    if E.schreibt_dateien():
        return True
    return bool(E.TIERE_IM_VERGLEICH and E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN)


def tiere_nach_lauf(zeilen):
    """Schritt 187: nach einem schreibenden Lauf die Tiere der bearbeiteten Fotos suchen (Seite „Haustiere“).
    Fehler hier stören den Lauf nie - die Tags sind schon geschrieben."""
    ok, grund = ft_tiere.verfuegbar()
    if not ok:
        print(f"[Hinweis] Tiersuche übersprungen: {grund}")
        return
    pfade = [z["Vollstaendiger_Pfad"] for z in zeilen
             if z.get("Vollstaendiger_Pfad") and not str(z.get("Status", "")).startswith("Fehler")]
    if not pfade:
        return
    try:
        z = ft_zahlen.zahl
        dauer = len(pfade) * 0.12
        print(f"Tiere suchen in {z(len(pfade))} bearbeiteten Foto(s) … "
              f"({'etwa ' + ft_zahlen.restzeit_text(dauer * 1.2).replace('noch ca. ', '') if dauer >= 60 else 'kurz'}"
              f", Stoppen möglich)")
        od = ft_tiere.TierDaten(E.BILD_ORDNER)
        n = od.suche(dateien=pfade, abbruch=lambda: E.ABBRUCH_ANGEFORDERT)
        offen, fotos = ft_tiere.TierVorschlaege(od).offen_zahl()
        print(f"Tiere: {z(n)} Foto(s) untersucht – offen: {z(offen)} Tiere in {z(fotos)} Fotos (Seite „Haustiere“)"
              if offen else f"Tiere: {z(n)} Foto(s) untersucht – nichts offen.")
    except Exception as e:
        print(f"[Hinweis] Tiersuche nicht möglich ({e})"
              + (" - die Tags sind trotzdem geschrieben." if E.schreibt_dateien() else "."))


def main():
    """Ein Lauf: Einstellungen frisch übernehmen, Grundprüfungen, Sperre gegen Doppelstart, dann der eigentliche Lauf."""
    E.ABBRUCH_ANGEFORDERT = False                     # ein Stopp aus einem früheren Lauf gilt nicht für diesen
    ft_ki.client = ft_ki.erstelle_client()                      # immer mit den aktuellen Einstellungen (URL, Timeout)
    ft_ort.geo_fehler_folge, ft_ort.geo_abgeschaltet = 0, False   # Ortsauflösung startet jeden Lauf frisch

    if E.NUR_ANALYSIEREN and E.NUR_VERGLEICHEN:
        print("[Hinweis] NUR_ANALYSIEREN und NUR_VERGLEICHEN sind beide an - es wird nur analysiert (ohne KI).")
    if E.schreibt_dateien() and E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER and \
            (liegt_in(E.SICHERUNG_ORDNER, E.BILD_ORDNER) or liegt_in(E.BILD_ORDNER, E.SICHERUNG_ORDNER)):
        print(f"[Abbruch] Sicherungsordner und Bilderordner überschneiden sich:\n"
              f"          Sicherung: {E.SICHERUNG_ORDNER}\n          Bilder:    {E.BILD_ORDNER}\n"
              f"          Die Sicherungen würden selbst getaggt. SICHERUNG_ORDNER außerhalb wählen.")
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
            print(f"[Abbruch] Doppelstart-Schutz konnte nicht eingerichtet werden ({e}).\n"
                  f"          Ohne ihn wird nichts geschrieben. Bitte den Temp-Ordner bzw. die Berechtigungen prüfen\n"
                  f"          (Sperrdatei: {E.SPERR_DATEI}).")
            return
        except RuntimeError as e:
            print(f"[Abbruch] {e}")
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
    print(f"Scanne Ordner inkl. Unterordner: {E.BILD_ORDNER} ...")
    ft_ordnerangaben.ordner_angaben_cache_leeren()                        # Schritt 114: Angaben frisch lesen
    for o, a in ft_ordnerangaben.ordner_angaben_liste(E.BILD_ORDNER):
        teile = ([f"Tags: {', '.join(a['tags'])}"] if a["tags"] else []) + \
            ([f"Ort: {ft_ordnerangaben.ordner_angaben_ort_text(a)}"] if ft_ordnerangaben.ordner_angaben_ort(a) else [])
        innen = os.path.normcase(os.path.abspath(o)).startswith(os.path.normcase(os.path.abspath(E.BILD_ORDNER)))
        print(f"Ordner-Angaben {os.path.relpath(o, E.BILD_ORDNER) if innen else o}: "
              + " | ".join(teile))
    try:
        alle_meta = ft_exiftool.lese_alle_metadaten(E.BILD_ORDNER)
    except RuntimeError as e:
        print(f"[Abbruch] {e}\n          ExifTool-Installation prüfen (Test: exiftool -ver).")
        return
    gesamt = len(alle_meta)
    if not gesamt:
        print(f"Keine Bilder ({', '.join(E.ENDUNGEN)}) gefunden in {E.BILD_ORDNER} - stimmt der Ordner?")
        return

    protokoll_pfad = os.path.join(E.BILD_ORDNER, E.KI_PROTOKOLL_DATEI)
    try:
        protokoll = ft_protokoll.lade_ki_protokoll(protokoll_pfad)
    except Exception as e:
        print(f"KI-Protokoll {protokoll_pfad} ist beschädigt ({e}). Abbruch, damit nichts doppelt getaggt wird.")
        return
    if os.path.exists(ft_protokoll.journal_pfad(protokoll_pfad)) and E.schreibt_dateien():
        print("Journal eines früheren (evtl. abgebrochenen) Laufs gefunden - wird ins Protokoll übernommen.")
        ft_protokoll.kompaktiere_ki_protokoll(protokoll, protokoll_pfad)
    weitere = ft_protokoll.lade_weitere_protokolle(protokoll, protokoll_pfad) if E.KI_TAGS_ERSETZEN else 0
    if weitere:
        print(f"KI-Protokolle aus Unter-/Elternordnern (frühere Läufe mit anderem Ordner): {ft_zahlen.zahl(weitere)} Einträge übernommen.")
    alt_csv = ft_protokoll.rekonstruiere_alte_ki_tags(E.BILD_ORDNER) if (E.ALTE_CSV_AUSWERTEN and E.KI_TAGS_ERSETZEN) else {}

    try:
        b_syn, b_unerw, b_info = ft_bibliotheken.lade_bibliotheken()
        if b_info["dateien"]:
            # Schritt 85: verständlich statt „(+ eigene: 0 / 8)“; eigene Synonyme = Feld + Eigene_Synonyme.txt
            z = ft_zahlen.zahl
            eigene_syn = len(ft_bibliotheken.eigene_synonyme())
            print(f"Bibliotheken: {len(b_info['dateien'])} Dateien – {z(len(b_syn))} Synonyme und Marken"
                  f"{f' + {z(eigene_syn)} eigene' if eigene_syn else ''}, "
                  f"{z(len(b_unerw))} unerwünschte Wörter"
                  f"{f' + {z(len(E.UNERWUENSCHTE_TAGS))} eigene' if E.UNERWUENSCHTE_TAGS else ''}, "
                  f"{z(b_info.get('bekannt', 0))} bekannte Wörter, {len(b_info['regeln'])} KI-Regeln"
                  f"{f' + {len(E.PROMPT_REGELN)} eigene' if E.PROMPT_REGELN else ''}")
        schutz = ft_bibliotheken.geschuetzte_tags()                         # Schritt 140
        if schutz:
            print(f"Schutzliste: {z(len(schutz))} geschützte Tag(s)/Zweig(e) – fallen beim Ersetzen nie weg")
        elif not E.SCHUTZLISTE_AKTIV and (b_info.get("geschuetzt") or E.GESCHUETZTE_TAGS):
            print("Schutzliste: abgeschaltet (Fotos taggen › Schlagwörter)")
    except OSError as e:
        ft_bibliotheken.lade_bibliotheken("")                         # eingebaute Listen
        print(f"[Hinweis] Bibliotheken nicht lesbar ({e}) - es gelten die eingebauten Listen.")
    if E.GPS_ZU_ORT_AUFLOESEN and not E.NUR_ANALYSIEREN:
        print(f"Ortsauflösung an - {E.OSM_QUELLENANGABE}")

    marker = sum(1 for m in alle_meta.values() if ft_exiftool.pruefe_exiftool_marker(m)[0] == "Ja")
    getaggt = sum(1 for m in alle_meta.values() if ft_tags.hat_sach_tags_oder_beschreibung(m))
    vokabular_liste = ft_tags.sammle_vokabular_aus_bestand(alle_meta)

    # Nachschlage-Map für exakte Schreibweise aus Hauptkategorien + bestehendem Bestand
    vokabular_map = {t.lower(): t for t in E.HAUPTKATEGORIEN}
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

    z = ft_zahlen.zahl
    alle_ersetzen = E.ALLE_TAGS_ERSETZEN and not E.NUR_ANALYSIEREN
    print(f"Bestandsaufnahme: {z(gesamt)} Bilder | Bereits getaggt (inkl. digiKam): {z(getaggt)} | "
          f"Fotiqueta-Marker: {z(marker)} | Offen: {z(gesamt - getaggt)}")
    if vokabular_liste:
        print(f"Vokabular-Vorlage aus digiKam-Bestand: {z(len(vokabular_liste))} Begriffe übernommen.")
    if E.KI_TAGS_ERSETZEN:
        ohne_info = sum(1 for p, m in alle_meta.items()
                        if ft_exiftool.pruefe_exiftool_marker(m)[0] == "Ja"
                        and ft_protokoll.protokoll_schluessel(p) not in protokoll and ft_protokoll.protokoll_schluessel(p) not in alt_csv)
        nur_csv = sum(1 for k in alt_csv if k not in protokoll)
        print(f"Gemerkte KI-Tags: {z(len(protokoll))} Bilder (Protokoll) + {z(nur_csv)} (aus alten CSVs rekonstruiert).")
        # Schritt 134: der Hinweis muss zur Einstellung passen - mit „Alle Tags ersetzen“ entfällt er (Zeile unten),
        # in einem Ordner ohne Vorgeschichte mit MARKER_OHNE_PROTOKOLL_ALS_KI werden die alten Tags ersetzt
        if ohne_info and not alle_ersetzen:
            if E.MARKER_OHNE_PROTOKOLL_ALS_KI and kontext["ohne_vorgeschichte"]:
                print(f"[Hinweis] {z(ohne_info)} Bilder mit Marker ohne bekannte KI-Tags – Ordner ohne Vorgeschichte "
                      f"(z. B. Kopie): ihre vorhandenen Sach-Tags gelten als frühere KI-Tags und werden ersetzt.")
            else:
                print(f"[Hinweis] {z(ohne_info)} Bilder mit Marker ohne bekannte KI-Tags – dort werden alte "
                      f"KI-Tags behalten und neue nur ergänzt.")
    if alle_ersetzen:
        print("Alle vorhandenen Tags ersetzen: an – vorhandene Sach-Tags werden durch die neuen KI-Tags ersetzt; "
              "Personen, Ortstags und feste Tags aus Ordner-Angaben bleiben."
              + (" Im Vergleichsmodus nur in der CSV." if E.NUR_VERGLEICHEN else ""))
    if E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN:
        print("VERGLEICHSMODUS: Die KI analysiert, Ergebnisse nur in CSV und Vergleichsübersicht - "
              "Bilder bleiben unverändert." + (f" Bezeichnung: {E.VERGLEICH_NAME}" if E.VERGLEICH_NAME else ""))
        if E.BEREITS_GETAGGTE_UEBERSPRINGEN or E.EXIFTOOL_MARKER_UEBERSPRINGEN:
            print("[Hinweis] Im Vergleichsmodus sind Überspringen-Schalter aktiv - bereits getaggte bzw. markierte "
                  "Bilder fehlen im Vergleich. Für einen vollständigen Vergleich beide auf False setzen.")
    elif E.SICHERUNG_ERSTELLEN and E.schreibt_dateien():
        if E.SICHERUNG_ORDNER:
            print(f"Sicherung aktiv: Der Stand vor diesem Lauf wird nach {os.path.join(E.SICHERUNG_ORDNER, ft_sicherung.LAEUFE_ORDNER)} "
                  f"kopiert - der Lauf lässt sich danach komplett zurücknehmen (Reiter 'Sicherungen').")
        else:
            print("Sicherung aktiv: Originale werden als *_original neben den Bildern abgelegt.")
    if not E.NUR_ANALYSIEREN and not (E.MAX_BILDSEITE and E.MAX_BILDSEITE > 0):
        print("[Hinweis] MAX_BILDSEITE = 0: Die Bilder gehen in Originalgröße an die KI. Das braucht sehr viel "
              "Context Length in LM Studio und Grafikspeicher - bei Fehlern wie 'context length' oder Abbrüchen "
              "MAX_BILDSEITE wieder auf z. B. 1536 oder 2048 setzen.")
    print("-" * 70)

    modell = None
    prompt_text = ft_ki.baue_prompt(vokabular_liste)
    if not E.NUR_ANALYSIEREN:
        try:
            modell = ft_ki.waehle_modell()
            ft_ki.MODELL_ABWEICHUNG_GEMELDET.clear()
            print(f"Modell: {modell}")
        except RuntimeError as e:
            print(f"[Abbruch] {e}")
            return
        except Exception as e:
            print(f"[Abbruch] {ft_ki.ki_server_name()} nicht erreichbar ({E.LM_STUDIO_URL}): {e}\n"
                  f"          {ki_server_hilfe()}")
            return

    zu_bearbeiten = sorted(alle_meta.items())
    if E.NUR_DATEIEN is not None:                 # Schritt 69: "Neu taggen" - nur die gewählten Fotos
        gewaehlt = {os.path.normcase(os.path.abspath(p)) for p in E.NUR_DATEIEN}
        zu_bearbeiten = [(p, m) for p, m in zu_bearbeiten if os.path.normcase(os.path.abspath(p)) in gewaehlt]
        print(f"NEU TAGGEN: {z(len(zu_bearbeiten))} ausgewählte Foto(s) - auch wenn sie schon getaggt sind.")
        if len(zu_bearbeiten) < len(gewaehlt):
            print(f"[Hinweis] {z(len(gewaehlt) - len(zu_bearbeiten))} ausgewählte Foto(s) nicht (mehr) im Bilderordner.")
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
            if E.ABBRUCH_ANGEFORDERT:
                print("Abbruch angefordert - Lauf wird beendet, bisheriger Stand wird gespeichert.")
                break
            try:
                zeile = verarbeite_bild(pfad, meta, modell, prompt_text, kontext, nr, gesamt_lauf)
                unerwartet_in_folge = 0
            except Exception as e:   # unerwarteter Fehler bei EINEM Bild beendet nicht den ganzen Lauf
                unerwartet_in_folge += 1
                print(f"[{z(nr)}/{z(gesamt_lauf)}] [Unerwarteter Fehler] {os.path.relpath(pfad, E.BILD_ORDNER)}: "
                      f"{type(e).__name__}: {e}")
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
                    print("10 unerwartete Fehler in Folge - Lauf wird beendet.")
                    break
                continue
            zeilen.append(zeile)
            status = zeile["Status"]
            if status.startswith("Fehler KI"):
                ki_fehler_folge += 1
                if E.KI_MAX_FEHLER_FOLGE and ki_fehler_folge >= E.KI_MAX_FEHLER_FOLGE:
                    print(f"[Abbruch] {ki_fehler_folge} KI-Fehler in Folge - {ft_ki.ki_server_name()}/Modell prüfen "
                          f"(letzter Fehler: {status}).")
                    break
            elif not status.startswith(("Übersprungen", "Fehler Bild", "Vorhanden", "Leer")):
                ki_fehler_folge = 0   # die KI hat geantwortet
            if status in ("Aktualisiert", "Vergleich"):
                bearbeitet += 1
                if E.PROBELAUF_ANZAHL and bearbeitet >= E.PROBELAUF_ANZAHL:
                    print(f"Probelauf beendet nach {z(bearbeitet)} Bildern.")
                    break
    except KeyboardInterrupt:
        print("\nAbgebrochen - bisheriger Stand wird gespeichert.")
    finally:
        if ft_sicherung.LAUF is not None and ft_sicherung.LAUF["angelegt"]:
            print(f"Lauf-Sicherung: {z(ft_sicherung.LAUF['anzahl'])} Bild(er) in {ft_sicherung.LAUF['ordner']}")
        ft_sicherung.beende_lauf_sicherung()
        ft_tags.BESTAND = {}                                   # gilt nur für diesen Lauf
        if E.schreibt_dateien() and (bearbeitet or os.path.exists(ft_protokoll.journal_pfad(protokoll_pfad))):
            try:
                ft_protokoll.kompaktiere_ki_protokoll(kontext["protokoll"], protokoll_pfad)
            except Exception as e:
                print(f"[Hinweis] Protokoll konnte nicht zusammengeführt werden ({e}). "
                      f"Das Journal bleibt erhalten und wird beim nächsten Start übernommen.")
        if zeilen:
            status_zaehler = Counter(z["Status"].split(":")[0].split(" (")[0] for z in zeilen)
            print("Ergebnis: " + ", ".join(f"{k}: {z(v)}" for k, v in status_zaehler.most_common()))
            if E.schreibt_dateien():
                # Schritt 54: Bestand nach dem Lauf ohne erneutes Einlesen - jedes "Aktualisiert" hat KI-Tags
                # geschrieben; neu getaggt sind die Bilder, die vorher weder Sach-Tags noch Beschreibung hatten.
                neu = sum(1 for z in zeilen if z["Status"] == "Aktualisiert"
                          and not ft_tags.hat_sach_tags_oder_beschreibung(alle_meta.get(z["Vollstaendiger_Pfad"]) or {}))
                print(f"Bestand nach dem Lauf: {z(gesamt)} Bilder | Bereits getaggt (inkl. digiKam): {z(getaggt + neu)} | "
                      f"Offen: {z(gesamt - getaggt - neu)}")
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
            rs = ft_rechtschreibung.zusammenfassung(zl.get("Hinweis", "") for zl in zeilen)   # Schritt 79
            if rs:
                print(rs)
            orte = ft_ort.zusammenfassung(zeilen)                 # Schritt 83
            if orte:
                print(orte)
            if ansehen:
                print(f"Bitte ansehen ({z(len(ansehen))}):")
                for eintrag in ansehen:
                    print("  " + eintrag)
            if weggelassen:
                print(f"({z(weggelassen)} bereits abgehakte(s) Foto(s) nicht aufgeführt - Fenster „Problemfotos“)")
            if gesichter_im_lauf_suchen() and not E.ABBRUCH_ANGEFORDERT:
                gesichter_nach_lauf(zeilen)                    # Schritt 71
            if tiere_im_lauf_suchen() and not E.ABBRUCH_ANGEFORDERT:
                tiere_nach_lauf(zeilen)                        # Schritt 187
        if E.CSV_EXPORTIEREN:
            speichere_csv_bericht(zeilen, E.BILD_ORDNER)
        if E.NUR_VERGLEICHEN and not E.NUR_ANALYSIEREN and zeilen and modell:
            try:
                aktualisiere_vergleich(zeilen, E.BILD_ORDNER, modell)
            except Exception as e:
                print(f"[Hinweis] Vergleichsübersicht konnte nicht geschrieben werden ({e}). "
                      f"Die Ergebnisse stehen in der CSV dieses Laufs.")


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
        eingabe = frage(f"Bilderordner (Enter = {vorschlag}): ")
        pfad = bereinige_pfad(eingabe) if eingabe else vorschlag
        if pfad and os.path.isdir(pfad):
            return pfad
        print(f"   Ordner nicht gefunden: {pfad}\n   Bitte erneut eingeben (Ordner ins Fenster ziehen geht auch).")


def ki_server_hilfe():
    """Schritt 176: was tun, wenn der KI-Server nicht antwortet - je nach gewähltem Server."""
    if E.KI_SERVER == "ollama":
        return ("Ollama starten (Symbol im Infobereich der Taskleiste) und ein Bild-Modell holen, z. B. "
                "„ollama pull qwen3-vl:8b-instruct“.")
    return "Server in LM Studio starten (Developer -> Status: Running) und Modell laden."


def frage_modell(vorschlag, modelle):
    std = 0
    for i, m in enumerate(modelle):
        if vorschlag and m.lower() == str(vorschlag).lower():
            std = i
    if len(modelle) == 1:
        print(f"Modell: {modelle[0]} (einziges verfügbares Modell)")
        return modelle[0]
    print(f"Verfügbare Modelle in {ft_ki.ki_server_name()} (nur Modelle mit Bildverständnis/Vision sind geeignet):")
    for i, m in enumerate(modelle, 1):
        print(f"  {i:>2}) {m}{'   <- Vorschlag' if i - 1 == std else ''}")
    while True:
        eingabe = frage(f"Modell-Nummer oder Name (Enter = {std + 1}): ")
        if not eingabe:
            return modelle[std]
        if eingabe.isdigit() and 1 <= int(eingabe) <= len(modelle):
            return modelle[int(eingabe) - 1]
        for m in modelle:
            if m.lower() == eingabe.lower():
                return m
        print("   Ungültige Auswahl.")


def start_auswahl(argv=None):
    """
    Legt BILD_ORDNER und MODELL für diesen Lauf fest. Reihenfolge:
    1. Parameter beim Aufruf  2. Abfrage im Fenster (BEIM_START_FRAGEN)  3. Werte aus den Einstellungen.
    Gibt (ok, interaktiv) zurück.
    """
    parser = argparse.ArgumentParser(description="Fotiqueta: KI-Verschlagwortung mit LM Studio und ExifTool")
    parser.add_argument("ordner", nargs="?", help="Bilderordner (ersetzt BILD_ORDNER)")
    parser.add_argument("--modell", "-m", help="Modellname aus LM Studio (ersetzt MODELL)")
    parser.add_argument("--ohne-fragen", action="store_true",
                        help="nichts abfragen, Parameter bzw. Einstellungen verwenden (z. B. für geplante Läufe)")
    parser.add_argument("--vergleich", nargs="?", const="", metavar="NAME",
                        help="Vergleichsmodus einschalten (Bilder bleiben unverändert); optional mit Bezeichnung, "
                             "z. B. --vergleich \"ohne Vorlage\"")
    args = parser.parse_args(argv)
    if args.vergleich is not None:
        E.NUR_VERGLEICHEN = True
        if args.vergleich.strip():
            E.VERGLEICH_NAME = args.vergleich.strip()
        print("Vergleichsmodus über Parameter eingeschaltet" +
              (f" - Bezeichnung: {E.VERGLEICH_NAME}" if E.VERGLEICH_NAME else "") + ".")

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
        print(f"[Abbruch] Bilderordner nicht gefunden: {ordner}")
        return False, interaktiv
    E.BILD_ORDNER = os.path.abspath(ordner)

    # --- Modell ---
    if args.modell:
        E.MODELL = args.modell.strip()
    elif interaktiv and not E.NUR_ANALYSIEREN:
        try:
            modelle = ft_ki.modell_liste()
        except Exception as e:
            print(f"[Abbruch] {ft_ki.ki_server_name()} nicht erreichbar ({E.LM_STUDIO_URL}): {e}\n"
                  f"          {ki_server_hilfe()}")
            return False, interaktiv
        if not modelle:
            print(f"[Abbruch] In {ft_ki.ki_server_name()} ist kein Modell mit Bildverständnis verfügbar.")
            return False, interaktiv
        E.MODELL = frage_modell(letzte.get("modell") or E.MODELL, modelle)

    if E.LETZTE_WAHL_MERKEN and interaktiv:
        speichere_letzte_wahl(E.BILD_ORDNER, E.MODELL)
    print("-" * 70)
    return True, interaktiv


if __name__ == "__main__":
    ok, interaktiv = start_auswahl()
    if ok:
        try:
            main()
        except FileNotFoundError as e:
            print(f"[Abbruch] Programm oder Datei nicht gefunden: {e}\n"
                  f"          Ist ExifTool installiert und im PATH? Test in der Eingabeaufforderung: exiftool -ver")
        except Exception:
            import traceback
            traceback.print_exc()
    if interaktiv:   # bei Doppelklick bleibt das Fenster offen, damit das Ergebnis lesbar ist
        frage("\nFertig - Enter zum Schließen.")
