"""Fotiqueta: Einstellungen der Oberfläche: Felder, Standardwerte, Laden, Speichern, Sichern.

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import re
import glob
import json
import time
import shutil
import zipfile
import Fotiqueta_kern as ft
import ft_zahlen                       # Tausenderpunkt in Meldungen (Schritt 175)
import ft_tiere                        # Schritt 192: Tier-Daten im Umzug (nicht in der Fassade des Kerns)
import ft_sprache                      # Schritt 217: Anzeigetexte (Mehrsprachigkeit, Regel 8)
import ft_inhalt                       # Schritt 236: Sprache der Tags
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen


TITEL = f"Fotiqueta – {ft_sprache.text('stil', 'untertitel')} V{ft.VERSION}"      # Schritt 228: Untertitel je Sprache


KEIN_FENSTER = 0x08000000 if os.name == "nt" else 0       # CREATE_NO_WINDOW


# ----------------------------------------------------------------------------------------------------------------
# Was die Oberfläche anzeigt: (Schlüssel, Typ, Beschriftung, Hilfetext, Reiter)
# ----------------------------------------------------------------------------------------------------------------
def _ei_text(*pfad, **werte):
    """Schritt 219 (Regel 8): Texte der Einstellungen (Datei sprachen\\<sprache>\\einstellungen.json)."""
    return ft_sprache.text("einstellungen", *pfad, **werte)


def _feld(k, typ, reiter):
    """(Schlüssel, Typ, Beschriftung, Hilfetext, Reiter) - die Texte aus der Sprachdatei."""
    return k, typ, _ei_text("felder", k, "text"), _ei_text("felder", k, "hinweis"), reiter


FELDER = [_feld(k, typ, reiter) for k, typ, reiter in (
    # Schritt 219 (Regel 8): Beschriftung und Hinweis stehen in sprachen\<sprache>\einstellungen.json („felder“).
    # SICHERUNG_ERSTELLEN ist KEINE Einstellung mehr: im Programm immer an (Nutzer 27.11.2026: „Nie ohne Sicherung“)
    ("BILD_ORDNER", "pfad", "oben"),
    ("MODELL", "modell", "oben"),
    ("NUR_ANALYSIEREN", "bool", "Fotos taggen"),
    ("NUR_VERGLEICHEN", "bool", "Fotos taggen"),
    ("VERGLEICH_NAME", "text", "Fotos taggen"),
    ("PROBELAUF_AKTIV", "bool", "Fotos taggen"),
    ("PROBELAUF_ANZAHL", "int", "Fotos taggen"),
    ("UEBERSICHT_ERSTELLEN", "bool", "Fotos taggen"),       # Schritt 328
    ("INHALTSVERZEICHNIS_ERSTELLEN", "bool", "Fotos taggen"),   # Schritt 333
    ("BEREITS_GETAGGTE_UEBERSPRINGEN", "bool", "Fotos taggen"),
    ("EXIFTOOL_MARKER_UEBERSPRINGEN", "bool", "Fotos taggen"),
    ("GLEICHES_MODELL_UEBERSPRINGEN", "bool", "Fotos taggen"),
    ("PROBLEMBILDER_UEBERSPRINGEN", "bool", "Fotos taggen"),
    ("UNSCHAERFE_HINWEIS", "bool", "Fotos taggen"),
    ("UNSCHAERFE_GRENZE", "int", "Fotos taggen"),
    ("GPS_ZU_ORT_AUFLOESEN", "bool", "Fotos taggen"),
    ("GPS_ORT_AN_KI", "bool", "Fotos taggen"),               # Schritt 418: Ort vor/nach der KI abfragen
    ("GEO_MAX_FEHLER", "int", "Fotos taggen"),
    ("ORTSNAMEN_VORSILBEN_ENTFERNEN", "liste", "Fotos taggen"),
    ("SICHERUNG_ORDNER", "pfad", "Sicherungen"),
    ("KI_TAGS_ERSETZEN", "bool", "Metadaten schreiben"),
    ("ALLE_TAGS_ERSETZEN", "bool", "Metadaten schreiben"),
    ("KI_BESCHREIBUNG_ERSETZEN", "bool", "Metadaten schreiben"),
    ("ALTE_CSV_AUSWERTEN", "bool", "Metadaten schreiben"),
    ("CSV_EXPORTIEREN", "bool", "Metadaten schreiben"),
    ("IPTC_NORMGERECHT", "bool", "Metadaten schreiben"),
    ("DIGIKAM_TAGSLIST_ERGAENZEN", "bool", "Metadaten schreiben"),
    ("DIGIKAM_KI_ELTERNTAG", "text", "Metadaten schreiben"),
    ("DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN", "bool", "Metadaten schreiben"),
    ("VORHANDENE_TAGS_ALS_VORLAGE", "bool", "Schlagwörter"),
    ("MAX_VORLAGE_TAGS", "int", "Schlagwörter"),
    ("TAG_ANZAHL", "text", "Schlagwörter"),
    ("HAUPTKATEGORIEN", "liste", "Schlagwörter"),
    ("UNERWUENSCHTE_TAGS", "menge", "Schlagwörter"),
    ("GESCHUETZTE_TAGS", "menge", "Schlagwörter"),
    ("SCHUTZLISTE_AKTIV", "bool", "Schlagwörter"),
    ("TAG_SYNONYME", "synonyme", "Schlagwörter"),
    ("BESTAND_ANGLEICHEN", "bool", "Schlagwörter"),
    ("OBERBEGRIFFE_WEGLASSEN", "bool", "Schlagwörter"),
    ("KI_SERVER", "text", "KI-Einstellungen"),
    ("LM_STUDIO_URL", "text", "KI-Einstellungen"),
    ("MAX_BILDSEITE", "int", "KI-Einstellungen"),
    ("AUFNAHMEZEIT_AN_KI", "bool", "KI-Einstellungen"),
    ("VORHANDENE_TAGS_ALS_KONTEXT", "bool", "Schlagwörter"),
    ("ORDNERNAME_AN_KI", "bool", "Schlagwörter"),
    ("TAG_SPRACHE", "text", "Schlagwörter"),                 # Schritt 236: Sprache der Tags („de“/„en“/„es“)
    ("TAGESZEIT_PRUEFEN", "bool", "KI-Einstellungen"),
    ("KI_MIN_TAGS", "int", "Schlagwörter"),
    ("KI_MAX_TAGS", "int", "Schlagwörter"),
    ("MAX_ANTWORT_TOKENS", "int", "KI-Einstellungen"),
    ("KI_TIMEOUT", "int", "KI-Einstellungen"),
    ("KI_TEMPERATUR", "float", "KI-Einstellungen"),
    ("KI_MAX_FEHLER_FOLGE", "int", "KI-Einstellungen"),
    ("PROMPT_REGELN", "zeilen", "KI-Einstellungen"),
    ("EXIFTOOL_ORDNER", "pfad", "KI-Einstellungen"),
    ("SPRACHE", "text", "KI-Einstellungen"),                 # Schritt 229: Programmsprache (gilt nach Neustart)
    ("TAG_SPRACHE_FOLGT", "bool", "KI-Einstellungen"),       # Schritt 250: Sprache der Tags = Programmsprache
    ("ANLASS_AUS_ORDNER", "bool", "Schlagwörter"),
    ("VERWANDTSCHAFT_ERLAUBEN", "bool", "Schlagwörter"),
    ("RECHTSCHREIBPRUEFUNG", "bool", "Schlagwörter"),
    ("UNBEKANNTE_TAGS_WEGLASSEN", "bool", "Schlagwörter"),
    ("UNERWUENSCHTE_AUS_VORHANDENEN", "bool", "Schlagwörter"),
    ("SYNONYME_AUF_VORHANDENE", "bool", "Schlagwörter"),
    ("MARKER_OHNE_PROTOKOLL_ALS_KI", "bool", "Metadaten schreiben"),
    ("GESICHTER_IM_LAUF", "bool", "Gesichter"),
    ("GESICHTER_IM_VERGLEICH", "bool", "Gesichter"),
    ("FOTO_BIBLIOTHEK", "pfad", "Gesichter"),
    ("GESICHT_MIN_PX", "int", "Gesichter"),
    ("GESICHT_MIN_SCHAERFE", "int", "Gesichter"),
    ("GESICHT_VORSCHLAEGE", "int", "Gesichter"),
    ("GESICHT_GRUPPIERUNG", "int", "Gesichter"),
    ("PERSONEN_ELTERNTAG", "text", "Gesichter"),
    ("TIERE_IM_LAUF", "bool", "Haustiere"),
    ("TIERE_IM_VERGLEICH", "bool", "Haustiere"),
    ("TIER_MIN_PX", "int", "Haustiere"),
    ("TIER_MIN_SCHAERFE", "int", "Haustiere"),
    ("TIER_VORSCHLAEGE", "int", "Haustiere"),
    ("TIER_GRUPPIERUNG", "int", "Haustiere"),
    ("TIERE_ELTERNTAG", "text", "Haustiere"),
)]


REITER = ["Fotos taggen", "Gesichter", "Haustiere", "Metadaten schreiben", "Schlagwörter", "KI-Einstellungen",
          "Ordner prüfen", "Sicherungen", "Ordner bereinigen"]  # Schritt 188: „Haustiere“                        # nach Arbeitsablauf (Schritt 51; "Ordner bereinigen" seit


                                                         # Schritt 63, vorher "Dateinamen bereinigen"; "Gesichter" 71,
                                                         # seit Schritt 90 direkt neben "Fotos taggen" - Nutzerwunsch)
# Start/Stopp nur unter den vier Einstellungs-Reitern. Schritt 98: NICHT auf der Seite „Gesichter“ - „Start“ dort startete
# den Tagging-Lauf, der Nutzer erwartete die Gesichtserkennung (der Reiter hat eigene Knöpfe).
MIT_STARTLEISTE = [r for r in REITER[:6] if r not in ("Gesichter", "Haustiere")]


NUR_GUI = {"PROBELAUF_AKTIV", "EXIFTOOL_ORDNER", "SPRACHE",   # Schritt 229: SPRACHE liest ft_sprache selbst
           "TAG_SPRACHE_FOLGT"}                                # Schritt 250: wirkt über TAG_SPRACHE (folgende_tag_sprache)


# Anzeigefilter im Reiter "Sicherungen" (Texte der Auswahlliste; Schritt 217: aus der Sprachdatei)
ANZEIGE_ALLE, ANZEIGE_MIT_FOTO, ANZEIGE_OHNE_FOTO = (ft_sprache.text("seite_sicherungen", "anzeige", k)
                                                     for k in ("alle", "mit_foto", "ohne_foto"))


# Schritt 217: Schlüssel der Ansicht (der Anzeigetext steht in seite_sicherungen.json „ansichten“)
ANSICHT_LAEUFE, ANSICHT_FOTOS = "laeufe", "fotos"


MINIMUM = {"PROBELAUF_ANZAHL": 1, "GEO_MAX_FEHLER": 0, "MAX_VORLAGE_TAGS": 0, "MAX_BILDSEITE": 0,
           "KI_MIN_TAGS": 0, "KI_MAX_TAGS": 0, "MAX_ANTWORT_TOKENS": 0, "KI_TIMEOUT": 10, "KI_MAX_FEHLER_FOLGE": 0,
           "UNSCHAERFE_GRENZE": 0, "GESICHT_MIN_PX": 40, "GESICHT_MIN_SCHAERFE": 0,
           "GESICHT_VORSCHLAEGE": -2, "GESICHT_GRUPPIERUNG": -2, "TIER_MIN_PX": 16, "TIER_MIN_SCHAERFE": 0, "TIER_VORSCHLAEGE": -2,
           "TIER_GRUPPIERUNG": -2}


MAXIMUM = {"GESICHT_VORSCHLAEGE": 2, "GESICHT_GRUPPIERUNG": 2, "TIER_VORSCHLAEGE": 2, "TIER_GRUPPIERUNG": 2}


BESCHRIFTUNG = {k: b for k, _, b, *_ in FELDER}


# ----------------------------------------------------------------------------------------------------------------
# Werte umwandeln, prüfen, übernehmen (ohne Fenster testbar)
# ----------------------------------------------------------------------------------------------------------------
def anzeige(typ, wert):
    """Python-Wert -> Anzeige in der Oberfläche."""
    if typ == "bool":
        return bool(wert)
    if wert is None:
        return ""
    if typ == "liste":
        return ", ".join(str(x) for x in wert)
    if typ == "menge":
        return ", ".join(sorted(str(x) for x in wert))
    if typ == "zeilen":
        return "\n".join(str(x) for x in wert)
    if typ == "synonyme":
        return "\n".join(f"{k} = {v}" for k, v in wert.items())
    return str(wert)


def standardwerte():
    """Werte aus Fotiqueta_kern.py (Stand beim Programmstart), dazu sichere Vorgaben der Oberfläche."""
    werte = {k: anzeige(typ, getattr(ft, k)) for k, typ, *_ in FELDER if k not in NUR_GUI}
    werte["PROBELAUF_AKTIV"] = True                       # beim ersten Start sicher: nur ein Probelauf
    werte["PROBELAUF_ANZAHL"] = str(ft.PROBELAUF_ANZAHL or 3)
    werte["EXIFTOOL_ORDNER"] = ""
    # Schritt 229: die gerade geltende Sprache - „Alle Einstellungen zurücksetzen“ wechselt sie so nicht still
    werte["SPRACHE"] = ft_sprache.SPRACHE
    # Schritt 250: Vorgabe AUS - bestehende Einstellungen (ohne den Schlüssel) behalten ihre eigene Tag-Sprache; beim
    # ersten Start schreibt ft_sprache.erststart das Häkchen gesetzt mit
    werte["TAG_SPRACHE_FOLGT"] = False
    # Schritt 239: Felder je Sprache der Tags - Vorgaben der anderen Sprachen (Hauptkategorien in ihrer Sprache)
    for s in ft_inhalt.verfuegbar():
        if s != ft_inhalt.RUECKFALL:
            for k in JE_TAG_SPRACHE:
                if k == "HAUPTKATEGORIEN":
                    werte[sprach_schluessel(k, s)] = ", ".join(
                        ft_inhalt.eintrag("anfrage", "hauptkategorien", sprache=s) or [])
                else:                                    # eigene Listen: anfangs leer
                    werte[sprach_schluessel(k, s)] = ""
    return werte


# Schritt 239 (Nutzer 30.11.2026: „Ja, getrennt“): diese Felder haben je Sprache der Tags einen eigenen Inhalt. In der
# Einstellungsdatei steht Deutsch wie bisher unter dem Schlüssel selbst, die anderen Sprachen als „SCHLÜSSEL@en“ usw.;
# die Oberfläche zeigt im Feld immer die gewählte Tag-Sprache. „Eigene Regeln“ gehören dazu (gehen an die KI).
JE_TAG_SPRACHE = ("HAUPTKATEGORIEN", "TAG_SYNONYME", "UNERWUENSCHTE_TAGS", "GESCHUETZTE_TAGS", "PROMPT_REGELN")


def sprach_schluessel(k, sprache):
    """Schlüssel in der Einstellungsdatei: Deutsch = k, sonst „k@en“, „k@es“."""
    return k if not sprache or sprache == ft_inhalt.RUECKFALL else f"{k}@{sprache}"


def fuer_tag_sprache(werte, sprache=None):
    """Werte (Form der Datei) -> Kopie, in der die Felder aus JE_TAG_SPRACHE den Inhalt der Tag-Sprache haben."""
    w = dict(werte)
    s = sprache or w.get("TAG_SPRACHE") or ft_inhalt.sprache()
    if s not in (ft_inhalt.verfuegbar() or [ft_inhalt.RUECKFALL]):
        # Schritt 254 (Code-Prüfung): unbekannte Tag-Sprache (Handänderung, Export einer späteren Version) - Felder
        # und Sprache passen sonst nicht zusammen (Inhalt „@fr“, angewendet als Deutsch)
        s = w["TAG_SPRACHE"] = ft_inhalt.RUECKFALL
    for k in JE_TAG_SPRACHE:
        sk = sprach_schluessel(k, s)
        w[k] = w[sk] if sk in w else STANDARD.get(sk, w.get(k, ""))
    return w


def sprach_werte(werte):
    """Alle sprachabhängigen Werte {„k“/„k@en“ …: Text} aus Werten in Dateiform (fehlende = Vorgabe)."""
    return {sprach_schluessel(k, s): werte.get(sprach_schluessel(k, s), STANDARD.get(sprach_schluessel(k, s), ""))
            for k in JE_TAG_SPRACHE for s in ft_inhalt.verfuegbar() or [ft_inhalt.RUECKFALL]}


def mit_sprach_werten(feld_werte, gemerkt):
    """Werte der Felder (Inhalt = gewählte Tag-Sprache) + gemerkte Werte der übrigen Sprachen -> Dateiform."""
    w = dict(feld_werte)
    s = w.get("TAG_SPRACHE") or ft_inhalt.sprache()
    alle = dict(gemerkt)
    for k in JE_TAG_SPRACHE:
        if k in feld_werte:
            alle[sprach_schluessel(k, s)] = feld_werte[k]
    w.update(alle)
    return w


def folgende_tag_sprache(werte):
    """Schritt 250 (Nutzer 01.12.2026): bei „Sprache der Tags folgt der Programmsprache“ die Programmsprache, die
    gerade gilt (ft_sprache.SPRACHE - eine neu gewählte gilt erst nach dem Neustart, dann für beide gleichzeitig);
    None, wenn das Häkchen aus ist oder es zur Programmsprache keine Tag-Sprache gibt (dann bleibt die bisherige)."""
    if werte.get("TAG_SPRACHE_FOLGT") is True and ft_sprache.SPRACHE in ft_inhalt.verfuegbar():
        return ft_sprache.SPRACHE
    return None


def gleiche_tag_sprache_an(werte):
    """Schritt 250: werte (direkt) - TAG_SPRACHE auf die Programmsprache setzen, wenn sie ihr folgt."""
    s = folgende_tag_sprache(werte)
    if s:
        werte["TAG_SPRACHE"] = s
    return werte


STANDARD = standardwerte()


def einlesen(schluessel, typ, wert):
    """Anzeige -> Python-Wert. Wirft ValueError mit verständlicher Meldung."""
    name = BESCHRIFTUNG[schluessel]
    if typ == "bool":
        return bool(wert)
    text = str(wert).strip()
    if typ == "int":
        try:
            zahl = int(text)
        except ValueError:
            raise ValueError(_ei_text("fehler", "keine_ganze_zahl", name=name, text=text))
        if zahl < MINIMUM.get(schluessel, 0):
            raise ValueError(_ei_text("fehler", "mindestens", name=name, wert=MINIMUM.get(schluessel, 0)))
        if schluessel in MAXIMUM and zahl > MAXIMUM[schluessel]:
            raise ValueError(_ei_text("fehler", "hoechstens", name=name, wert=MAXIMUM[schluessel]))
        if schluessel == "MAX_BILDSEITE" and 0 < zahl < 256:
            raise ValueError(_ei_text("fehler", "bildseite", name=name))
        return zahl
    if typ == "float":
        try:
            zahl = float(text.replace(",", "."))
        except ValueError:
            raise ValueError(_ei_text("fehler", "keine_zahl", name=name, text=text))
        if not 0 <= zahl <= 2:
            raise ValueError(_ei_text("fehler", "null_bis_zwei", name=name))
        return zahl
    if typ == "pfad":
        return os.path.abspath(os.path.expanduser(text.strip('"'))) if text else ""
    if typ == "modell":
        return text or None
    if typ in ("liste", "menge"):
        teile = [t.strip() for t in re.split(r"[,;\n]", text) if t.strip()]
        return list(dict.fromkeys(teile)) if typ == "liste" else {t.lower() for t in teile}
    if typ == "zeilen":
        return [z.strip() for z in text.splitlines() if z.strip()]
    if typ == "synonyme":
        ergebnis = {}
        for nr, zeile in enumerate(text.splitlines(), 1):
            if not zeile.strip():
                continue
            teile = re.split(r"\s*(?:=|->)\s*", zeile.strip(), maxsplit=1)
            if len(teile) != 2 or not teile[0] or not teile[1]:
                raise ValueError(_ei_text("fehler", "synonym_zeile", name=name, nr=nr, zeile=zeile.strip()))
            ergebnis[teile[0].lower()] = teile[1]
        return ergebnis
    return text


TAGEDITOR_PRUEFT = ("SICHERUNG_ORDNER", "EXIFTOOL_ORDNER")


def uebernehme_einstellungen(werte, pruefe=None):
    """Prüft alle Werte und setzt sie in Fotiqueta_kern. Gibt Fehlermeldungen zurück; bei Fehlern wird NICHTS
    übernommen. Schritt 137: `pruefe` (Schlüssel) - nur Fehler dieser Felder zählen; fehlerhafte andere Felder werden
    still übergangen (alter Wert bleibt). Für den Tag-Editor, der z. B. keinen gültigen Bilderordner braucht."""
    def zaehlt(k):
        return pruefe is None or k in pruefe
    datei_werte = dict(werte)
    werte = fuer_tag_sprache(gleiche_tag_sprache_an(dict(werte)))   # Schritt 239/250: Felder der geltenden Tag-Sprache
    fehler, neu = [], {}
    for k, typ, *_ in FELDER:
        if k == "PROBELAUF_ANZAHL" and not werte.get("PROBELAUF_AKTIV"):
            neu[k] = 0
            continue
        try:
            neu[k] = einlesen(k, typ, werte.get(k, STANDARD.get(k, "")))
        except ValueError as e:
            if zaehlt(k):
                fehler.append(str(e))
    ordner = neu.get("BILD_ORDNER", "")
    if not ordner or not os.path.isdir(ordner):
        if zaehlt("BILD_ORDNER"):
            fehler.append(_ei_text("fehler", "bilderordner", ordner=ordner or _ei_text("fehler", "leer")))
        else:
            neu.pop("BILD_ORDNER", None)
    if "TAG_SPRACHE" in neu and neu["TAG_SPRACHE"] not in ft_inhalt.verfuegbar():   # Schritt 236: nie eine fehlende
        neu["TAG_SPRACHE"] = ft_inhalt.RUECKFALL
    if isinstance(neu.get("GESCHUETZTE_TAGS"), set):
        # Schritt 254 (Code-Prüfung): geschützt werden VORHANDENE Tags - und die stehen in der Sprache, in der sie einmal
        # geschrieben wurden. Deshalb gelten die Felder ALLER Tag-Sprachen (nach einem Wechsel auf English fielen sonst
        # die deutschen geschützten Tags bei „ALLE vorhandenen Tags ersetzen“ weg)
        for s in ft_inhalt.verfuegbar():
            sk = sprach_schluessel("GESCHUETZTE_TAGS", s)
            if sk in datei_werte:
                try:
                    neu["GESCHUETZTE_TAGS"] |= einlesen("GESCHUETZTE_TAGS", "menge", datei_werte[sk])
                except (ValueError, TypeError):
                    pass
    if neu.get("KI_SERVER") not in ft.KI_SERVER_ARTEN:                # Schritt 176
        neu["KI_SERVER"] = STANDARD.get("KI_SERVER", "lmstudio")
    if neu.get("KI_SERVER") != "aus" and not str(neu.get("LM_STUDIO_URL", "")).startswith(("http://", "https://")):
        if zaehlt("LM_STUDIO_URL"):
            fehler.append(_ei_text("fehler", "adresse"))
        else:
            neu.pop("LM_STUDIO_URL", None)
    if not neu.get("TAG_ANZAHL"):
        if zaehlt("TAG_ANZAHL"):
            fehler.append(_ei_text("fehler", "tag_anzahl"))
        else:
            neu.pop("TAG_ANZAHL", None)
    # Schritt 199 (Code-Prüfung): Tier-Zweig nie leer (sonst „/Luna“, nie wieder erkannt) und ohne Leerzeichen am Rand
    teile = [t.strip() for t in re.split(r"[/|]", str(neu.get("TIERE_ELTERNTAG", ""))) if t.strip()]
    if "TIERE_ELTERNTAG" in neu:
        if teile:
            neu["TIERE_ELTERNTAG"] = "/".join(teile)
        elif zaehlt("TIERE_ELTERNTAG"):
            fehler.append(_ei_text("fehler", "tierzweig"))
        else:
            neu.pop("TIERE_ELTERNTAG", None)
    if neu.get("EXIFTOOL_ORDNER") and not os.path.isdir(neu["EXIFTOOL_ORDNER"]):
        if zaehlt("EXIFTOOL_ORDNER"):       # externe Prüfung 15.12.2026: wie die anderen Felder nur, wenn geprüft
            fehler.append(_ei_text("fehler", "exiftool", ordner=neu["EXIFTOOL_ORDNER"]))
        else:
            neu.pop("EXIFTOOL_ORDNER", None)
    if fehler:
        return fehler
    for k, wert in neu.items():
        if k not in NUR_GUI:
            setattr(ft, k, wert)
    ft.SICHERUNG_ERSTELLEN = True          # Nutzer 27.11.2026: „Nie ohne Sicherung“ - nicht abschaltbar
    return []


def einstellungs_datei():
    basis = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(basis, "Fotiqueta", "gui_einstellungen.json")


# Pläne und Rückgängig-Protokolle des Reiters "Dateinamen" pro Windows-Benutzer (immer beschreibbar, auch wenn die
# EXE in einem schreibgeschützten Ordner liegt)
db.PROTOKOLL_WURZEL = os.path.join(os.path.dirname(einstellungs_datei()), "Dateinamen_Protokolle")


# Bibliotheken (Synonyme, Marken, unerwünschte Tags) als bearbeitbare Textdateien pro Windows-Benutzer
ft.BIBLIOTHEK_ORDNER = os.path.join(os.path.dirname(einstellungs_datei()), "Bibliotheken")


SYNONYME_STAND = 24   # Version der eingebauten Listen. Ältere gespeicherte Einstellungen werden EINMAL ergänzt.


                      #   Ab 22: eingebaute Listen stehen in den Bibliotheken, die Felder enthalten nur Eigenes.
                      #   23: Temperatur-Standard 0.2 -> 0 (ein selbst gewählter anderer Wert bleibt).
                      #   24: Regeln für die KI stehen in der Bibliothek KI_Regeln_Deutsch.txt, das Feld enthält
                      #       nur noch eigene Regeln.
                      #   Erhöhen, wenn neue Einträge dazukommen (16: Marken-Schreibweisen, Ara, Papagei ...;
                      #   17: Airport, Galeria, Strasse; 18: Tierarten-Regel, Füllwörter, Bench/Cafe/Paare ...;
                      #   19: Grasfeld/Grasland -> Wiese; 20: Moos, Künstliche Intelligenz, Palette, Rohr, Lkw,
                      #   Regel "Dokument nur für Papier"; 21: Geschäfte, Werkstücke, Bretter, Lagerregale,
                      #   Werkshalle -> Werkhalle).


def ergaenze_menge(gespeichert_text, standard_text):
    """Unerwünschte Tags: gespeicherte behalten, fehlende eingebaute ergänzen."""
    teile = [t.strip() for t in re.split(r"[,;\n]", str(gespeichert_text)) if t.strip()]
    vorhanden = {t.lower() for t in teile}
    teile += [t.strip() for t in str(standard_text).split(",") if t.strip() and t.strip().lower() not in vorhanden]
    return ", ".join(teile)


def ergaenze_regeln(text, stand=0):
    """Neue eingebaute Regeln anhängen, wenn sie in den gespeicherten Regeln noch fehlen - jede nur für Einstellungen,
    die älter als die Regel sind (selbst gelöschte Regeln kommen danach nicht wieder)."""
    zeilen = [z for z in str(text).splitlines() if z.strip()]
    for r in ft.EINGEBAUTE_KI_REGELN:
        if stand < 18 and r.startswith("Tierarten nur nennen") and \
                not any(z.strip().startswith("Tierarten") for z in zeilen):
            zeilen.append(r)
        if stand < 20 and r.startswith("'Dokument' nur für") and not any("'Dokument' nur" in z for z in zeilen):
            zeilen.append(r)
    return "\n".join(zeilen)


# Regel aus v14/v15-Anfang, die Marken verbot. Steht sie unverändert in gespeicherten Einstellungen, wird sie durch
# die neuen Regeln ersetzt (Marken taggen, Orte/Namen von Bildschirmen weiter nicht). Eigene Regeln bleiben.
ALTE_MARKEN_REGEL = ("Keine Orte, Länder, Namen, Marken oder Daten aus abgebildeten Texten, Schildern, Bildschirmen "
                     "oder Fotos ableiten.")


# Erste v15-Fassung der Marken-Regel (erlaubte auch "eindeutig erkennbar" - führte zu geratenen Marken).
ERSTE_MARKEN_REGEL_V15 = ("Marken, Hersteller und Produktnamen (z. B. Samsung, Dacia, Nokia, Xiaomi, Philips) als Tag "
                          "in der offiziellen Schreibweise angeben, wenn Logo oder Schriftzug lesbar ist oder das "
                          "Produkt eindeutig erkennbar ist - nicht raten.")


def ersetze_alte_regeln(text):
    marke = [r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Marken, Hersteller")]
    neue = marke + [r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Keine Orte, Länder, Personennamen")]
    zeilen = []
    for z in str(text).splitlines():
        if z.strip() == ALTE_MARKEN_REGEL:
            zeilen += [r for r in neue if r not in zeilen]
        elif z.strip() == ERSTE_MARKEN_REGEL_V15:
            zeilen += [r for r in marke if r not in zeilen]
        else:
            zeilen.append(z)
    return "\n".join(zeilen)


def synonym_schluessel(zeile):
    teile = re.split(r"\s*(?:=|->)\s*", zeile.strip(), maxsplit=1)
    return teile[0].lower() if len(teile) == 2 and teile[0] and teile[1] else None


def ergaenze_synonyme(gespeichert_text, standard_text):
    """Gespeicherte Synonyme behalten (auch eigene Änderungen) und nur fehlende Einträge der neuen Liste anhängen."""
    zeilen = [z for z in str(gespeichert_text).splitlines() if z.strip()]
    vorhanden = {synonym_schluessel(z) for z in zeilen}
    neu = [z for z in str(standard_text).splitlines() if z.strip() and synonym_schluessel(z) not in vorhanden]
    return "\n".join(zeilen + neu)


# Eingebaute Einträge, die erst mit Stand 20/21 dazukamen - fehlen sie in älteren Einstellungen, wurden sie nicht
# gelöscht, sondern gab es sie damals noch nicht.
SYNONYME_SEIT = {
    20: {"moss", "künstlicheintelligenz", "kunstliche intelligenz", "ki", "paletten", "holzpaletten", "rohre",
         "baumstämme", "münzen", "dokumente", "lastwagen", "lastkraftwagen"},
    21: {"geschäfte", "werkstücke", "holzbretter", "bretter", "lagerregale", "regale", "werkshalle", "werkshallen",
         "werkhallen"},
}


def trenne_eigene_synonyme(text, stand):
    """Umstellung auf Bibliotheken (Stand 22): Aus der gespeicherten Gesamtliste bleiben nur EIGENE Einträge
    (neue oder geänderte). Gibt (eigene_text, abgeschaltete_schluessel) zurück - abgeschaltet = eingebaute Einträge,
    die der Nutzer früher gelöscht hatte (sie werden in der Bibliothek mit # abgeschaltet)."""
    eingebaut = {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}
    eigene, gespeichert = [], set()
    for z in str(text).splitlines():
        k = synonym_schluessel(z)
        if not k:
            continue
        gespeichert.add(k)
        wert = re.split(r"\s*(?:=|->)\s*", z.strip(), maxsplit=1)[1].strip()
        if eingebaut.get(k) != wert:
            eigene.append(z.strip())
    abgeschaltet = set()
    if stand >= 19 and gespeichert:
        spaeter = set().union(*(s for st, s in SYNONYME_SEIT.items() if st > stand))
        abgeschaltet = {k for k in eingebaut if k not in gespeichert and k not in spaeter}
    return "\n".join(eigene), abgeschaltet


def trenne_eigene_regeln(text, stand):
    """Umstellung auf die Regel-Bibliothek (Stand 24): Gibt (eigene_text, eingebaute_in_gespeicherter_reihenfolge,
    abgeschaltete) zurück. Abgeschaltet = eingebaute Regeln, die in gespeicherten Einstellungen ab Stand 18 fehlen
    (vom Nutzer gelöscht). Ältere Stände hatten andere Regeltexte - dort wird nichts abgeschaltet."""
    zeilen = [z.strip() for z in str(text).splitlines() if z.strip()]
    eingebaut = set(ft.EINGEBAUTE_KI_REGELN)
    eigene = [z for z in zeilen if z not in eingebaut]
    reihenfolge = [z for z in zeilen if z in eingebaut]
    abgeschaltet = [r for r in ft.EINGEBAUTE_KI_REGELN if r not in zeilen] if stand >= 18 else []
    return "\n".join(eigene), reihenfolge, abgeschaltet


def trenne_eigene_menge(text, stand):
    """Wie trenne_eigene_synonyme für die unerwünschten Tags."""
    teile = [t.strip() for t in re.split(r"[,;\n]", str(text)) if t.strip()]
    eigene = [t for t in teile if t.lower() not in ft.EINGEBAUTE_UNERWUENSCHTE]
    gespeichert = {t.lower() for t in teile}
    abgeschaltet = ({w for w in ft.EINGEBAUTE_UNERWUENSCHTE if w not in gespeichert}
                    if stand >= 18 and gespeichert else set())
    return ", ".join(eigene), abgeschaltet


LADE_FEHLER = ""      # Schritt 72: Meldung für die Oberfläche, wenn die Einstellungsdatei nicht lesbar war

# ---------- Schritt 206: neue Vorgaben bei Updates ----------
# Nutzer 30.11.2026: gespeicherte Werte haben immer Vorrang - eine verbesserte Programm-Vorgabe kam deshalb nie an
# (Vorsilben: gespeichert „Parroquia“, Vorgabe seit Schritt 199 „Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde“).
# Jetzt wird mit den Einstellungen gespeichert, welche Vorgaben dabei galten („_vorgaben“). Beim Laden je Feld:
#   Wert = frühere Vorgabe (nie selbst geändert)  -> neue Vorgabe still übernehmen (VORGABEN_UEBERNOMMEN)
#   Wert selbst geändert, Vorgabe inzwischen neu  -> Wert bleibt, einmal nachfragen (NEUE_VORGABEN)
# Persönliche Felder (Ordner, Modell) bleiben immer. Vorher wird automatisch gesichert (beim Programmstart).
VORGABEN_PERSOENLICH = {"BILD_ORDNER", "MODELL", "SICHERUNG_ORDNER", "FOTO_BIBLIOTHEK", "EXIFTOOL_ORDNER",
                        "TAG_SPRACHE"}                       # Schritt 236: Sprache der Tags = eigene Wahl
# Frühere Vorgaben für Einstellungen, die noch ohne „_vorgaben“ gespeichert wurden (vor Schritt 206). Ergänzen, wenn
# sich eine Vorgabe ändert, damit auch ältere Einstellungen sie bekommen.
FRUEHERE_VORGABEN = {
    "ORTSNAMEN_VORSILBEN_ENTFERNEN": ("Parroquia",),                  # bis Schritt 198
    "LM_STUDIO_URL": ("http://localhost:1234/v1",),                    # bis Schritt 132
}
VORGABEN_UEBERNOMMEN = []   # [(Schlüssel, bisheriger Wert, neue Vorgabe)] - still übernommen
NEUE_VORGABEN = []          # [(Schlüssel, eigener Wert, neue Vorgabe)] - Nutzer fragen


def _vorgabe_gleich(a, b):
    """Werte vergleichen, ohne dass Leerzeichen um Kommas oder Groß-/Kleinschreibung bei Wahr/Falsch zählen."""
    norm = lambda w: re.sub(r"\s*,\s*", ", ", str(w).strip()) if not isinstance(w, bool) else w
    return norm(a) == norm(b)


def gespeicherte_vorgaben():
    """Die Vorgaben, die beim Speichern mitgeschrieben werden."""
    return {k: v for k, v in STANDARD.items() if k not in NUR_GUI and k not in VORGABEN_PERSOENLICH}


def gleiche_vorgaben_ab(werte, gespeichert):
    """Schritt 206: neue Programm-Vorgaben in geladene Werte übernehmen (siehe oben). Füllt VORGABEN_UEBERNOMMEN und
    NEUE_VORGABEN; ändert werte direkt."""
    del VORGABEN_UEBERNOMMEN[:], NEUE_VORGABEN[:]
    alte = gespeichert.get("_vorgaben") if isinstance(gespeichert.get("_vorgaben"), dict) else {}
    for k, neu in gespeicherte_vorgaben().items():
        if k not in gespeichert or k not in werte:
            continue                                          # nie gespeichert: gilt ohnehin die Vorgabe
        # mitgespeicherte Vorgabe gilt allein; die Liste früherer Vorgaben nur für Einstellungen von vor Schritt 206
        # (sonst würde nach „Meine Werte behalten“ bei jedem Start wieder gefragt)
        frueher = [alte[k]] if k in alte else list(FRUEHERE_VORGABEN.get(k, ()))
        frueher = [f for f in frueher if not _vorgabe_gleich(f, neu)]
        if not frueher or _vorgabe_gleich(werte[k], neu):
            continue                                          # Vorgabe unverändert bzw. Wert schon neu
        if any(_vorgabe_gleich(werte[k], f) for f in frueher):
            VORGABEN_UEBERNOMMEN.append((k, werte[k], neu))
            werte[k] = neu
        else:
            NEUE_VORGABEN.append((k, werte[k], neu))


OFFENE_UMSTELLUNG = []      # Schritt 257: Bibliotheks-Umstellung einer geladenen, noch nicht bestätigten Datei


def uebernimm_offene_umstellung(werte):
    """Schritt 257: nach „Ja“ auf die Rückfrage - die zurückgehaltene Bibliotheks-Umstellung jetzt ausführen."""
    schritte, OFFENE_UMSTELLUNG[:] = list(OFFENE_UMSTELLUNG), []
    for schritt in schritte:
        try:
            schritt(werte)
        except Exception:                              # wie beim Laden: gelesene Werte bleiben gültig
            pass
    return werte


UNGELESEN = None                      # (Datei, Kopie): nicht gelesene Einstellungsdatei, die noch nicht aufbewahrt ist
LESE_VERSUCHE, LESE_PAUSE = 5, 0.2


def _lies_einstellungsdatei(datei):
    """Schritt 493: liest die Datei; ist sie nur kurz gesperrt (Virenscanner, Sicherungsprogramm), ein paar Mal neu
    versuchen statt gleich mit den Vorgaben zu starten."""
    for versuch in range(LESE_VERSUCHE):
        try:
            with open(datei, encoding="utf-8-sig") as f:
                return json.load(f)
        except PermissionError:
            if versuch == LESE_VERSUCHE - 1:
                raise
            time.sleep(LESE_PAUSE)


def lade_einstellungen(pfad=None, start=False, bibliotheken=True):
    """Gespeicherte Einstellungen (sonst Standardwerte). Schritt 72: Eine beschädigte Datei wird nicht mehr still
    übergangen - sie wird als „…defekt_DATUM.json“ aufbewahrt (sonst überschriebe das nächste Speichern sie) und
    LADE_FEHLER nennt den Grund; die Oberfläche zeigt ihn beim Start an. start=True (Programmstart): vor dem
    Übernehmen neuer Vorgaben automatisch sichern (Schritt 206). bibliotheken=False (Schritt 257): Bibliotheksdateien
    nicht anfassen, die nötige Umstellung bleibt in OFFENE_UMSTELLUNG (uebernimm_offene_umstellung)."""
    global LADE_FEHLER
    LADE_FEHLER = ""
    del VORGABEN_UEBERNOMMEN[:], NEUE_VORGABEN[:], OFFENE_UMSTELLUNG[:]
    umstellung = []
    werte = dict(STANDARD)
    global UNGELESEN
    datei = pfad or einstellungs_datei()
    try:
        gespeichert = _lies_einstellungsdatei(datei)
        if not isinstance(gespeichert, dict):
            raise ValueError("kein gültiger Inhalt")
    except FileNotFoundError:
        return werte                                        # erster Start
    except (OSError, ValueError, RecursionError) as e:      # Schritt 258: auch zu tief verschachtelt (Start brach ab)
        kopie = os.path.splitext(datei)[0] + time.strftime("_defekt_%Y-%m-%d_%H-%M-%S.json")
        try:
            shutil.copy2(datei, kopie)
            wo = _ei_text("laden", "aufbewahrt", pfad=kopie)
        except OSError:
            wo = _ei_text("laden", "liegt", pfad=datei)
            # Schritt 493 (Code-Prüfung): die Datei ist da, ließ sich aber weder lesen noch aufbewahren (kurz gesperrt) -
            # das Programm läuft jetzt mit den Vorgaben und hätte sie beim Beenden über die echten Einstellungen
            # geschrieben. Vor dem ersten Speichern wird die Kopie nachgeholt; gelingt auch das nicht, bleibt die Datei.
            if os.path.exists(datei):
                UNGELESEN = (os.path.normcase(os.path.abspath(datei)), kopie)
        LADE_FEHLER = _ei_text("laden", "nicht_lesbar", fehler=e, wo=wo)
        return werte
    try:
        for k, v in gespeichert.items():
            if k in werte and isinstance(v, type(werte[k])):
                werte[k] = v
            elif (k in werte and isinstance(werte[k], str) and isinstance(v, (int, float))
                  and not isinstance(v, bool)):
                # Schritt 175: Regler (IntVar) speichern Zahlen, die Vorgabe ist Text - vorher wurden „Vorschläge“ und
                # „Unbekannte gruppieren“ deshalb bei jedem Start/Import auf die Vorgabe zurückgesetzt
                werte[k] = str(v)
        stand = gespeichert.get("_synonyme_stand", 0)
        # Alter Standard 0.2 lieferte bei jedem Lauf andere Tags -> einmalig auf den neuen Standard 0 setzen
        if stand < 23 and str(werte.get("KI_TEMPERATUR", "")).replace(",", ".").strip() in ("0.2", "0.20"):
            werte["KI_TEMPERATUR"] = STANDARD["KI_TEMPERATUR"]
        # Umstellung auf Bibliotheken: Eingebautes steht ab jetzt in den Bibliotheksdateien, im Feld bleibt nur
        # Eigenes. Früher gelöschte eingebaute Einträge werden in der Bibliothek abgeschaltet (# davor).
        abgeschaltet = set()
        if stand < 22 and "TAG_SYNONYME" in gespeichert:
            werte["TAG_SYNONYME"], weg = trenne_eigene_synonyme(werte["TAG_SYNONYME"], stand)
            abgeschaltet |= weg
        if stand < 22 and "UNERWUENSCHTE_TAGS" in gespeichert:
            werte["UNERWUENSCHTE_TAGS"], weg = trenne_eigene_menge(werte["UNERWUENSCHTE_TAGS"], stand)
            abgeschaltet |= weg
        if abgeschaltet and ft.BIBLIOTHEK_ORDNER:
            def _abschalten(w, abgeschaltet=abgeschaltet):
                global LADE_FEHLER
                try:
                    ft.schreibe_standard_bibliotheken(ft.BIBLIOTHEK_ORDNER)
                    ft.schalte_bibliothek_eintraege_ab(ft.BIBLIOTHEK_ORDNER, abgeschaltet)
                except OSError as e:                   # Schritt 259: sagen, dass die Umstellung nicht ganz ging
                    LADE_FEHLER = _ei_text("laden", "umstellung", fehler=e)
            umstellung.append(_abschalten)
        if stand < 20 and "PROMPT_REGELN" in gespeichert:
            werte["PROMPT_REGELN"] = ergaenze_regeln(werte["PROMPT_REGELN"], stand)
        if "PROMPT_REGELN" in gespeichert:
            werte["PROMPT_REGELN"] = ersetze_alte_regeln(werte["PROMPT_REGELN"])
        # Umstellung auf die Regel-Bibliothek: eingebaute Regeln (in gespeicherter Reihenfolge) wandern in
        # KI_Regeln_Deutsch.txt, im Feld bleiben nur eigene Regeln. Der Prompt bleibt dadurch gleich.
        if stand < 24 and "PROMPT_REGELN" in gespeichert:
            eigene, reihenfolge, weg = trenne_eigene_regeln(werte["PROMPT_REGELN"], stand)
            if ft.BIBLIOTHEK_ORDNER:
                def _regeln(w, eigene=eigene, reihenfolge=reihenfolge, weg=weg):
                    global LADE_FEHLER
                    try:
                        ft.uebernimm_ki_regeln(ft.BIBLIOTHEK_ORDNER, reihenfolge, weg)
                        w["PROMPT_REGELN"] = eigene
                    except OSError as e:               # auch unlesbar (Schritt 259): Feld bleibt, wie es war
                        LADE_FEHLER = _ei_text("laden", "umstellung", fehler=e)
                umstellung.append(_regeln)
        # Schritt 257 (Sicherheit): Bibliotheken ändert erst, wer die Datei wirklich übernimmt - beim Laden einer
        # fremden Datei (bibliotheken=False) wartet die Umstellung in OFFENE_UMSTELLUNG auf die Rückfrage
        if bibliotheken:
            for schritt in umstellung:
                schritt(werte)
        else:
            OFFENE_UMSTELLUNG[:] = umstellung
        vorher = dict(werte)
        gleiche_vorgaben_ab(werte, gespeichert)        # Schritt 206
        if VORGABEN_UEBERNOMMEN and start:
            try:
                auto_sicherung(vorher, datei)
            except OSError:
                pass
    except Exception as e:                             # Umstellung alter Stände: gelesene Werte bleiben gültig
        LADE_FEHLER = _ei_text("laden", "umstellung", fehler=e)
    return gleiche_tag_sprache_an(werte)               # Schritt 250


def speichere_einstellungen(werte, pfad=None):
    global UNGELESEN
    try:
        pfad = pfad or einstellungs_datei()
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        # Schritt 493: eine beim Start nicht gelesene Einstellungsdatei nie ohne Kopie überschreiben (siehe
        # lade_einstellungen) - scheitert die Kopie wieder, wird diesmal nicht gespeichert
        if UNGELESEN and UNGELESEN[0] == os.path.normcase(os.path.abspath(pfad)):
            if os.path.exists(pfad):
                shutil.copy2(pfad, UNGELESEN[1])
            UNGELESEN = None
        # Schritt 200 (externe Prüfung): erst in eine Zwischendatei, dann ersetzen - ein Absturz mitten im Schreiben
        # hinterließ sonst eine leere/kaputte Einstellungsdatei
        tmp = f"{pfad}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(werte, _synonyme_stand=SYNONYME_STAND, _vorgaben=gespeicherte_vorgaben()), f,
                      ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())                       # Schritt 243: fest auf der Platte, bevor sie ersetzt
        for versuch in range(5):                       # OneDrive/Virenscanner sperren kurz
            try:
                os.replace(tmp, pfad)
                break
            except PermissionError:
                if versuch == 4:
                    raise
                time.sleep(0.2)
    except OSError:
        try:
            os.remove(tmp)
        except (OSError, NameError):
            pass


# ---------- Persönliche Einstellungen sichern / laden ----------
MAX_AUTO_SICHERUNGEN = 20


def auto_sicherungs_ordner(einstellungs_pfad=None):
    """Automatische Sicherungen liegen neben gui_einstellungen.json im Unterordner Einstellungs_Sicherungen."""
    return os.path.join(os.path.dirname(einstellungs_pfad or einstellungs_datei()), "Einstellungs_Sicherungen")


def exportiere_einstellungen(werte, pfad):
    """Schreibt alle Einstellungen (inkl. eigener Synonyme, unerwünschter Tags, KI-Regeln) in eine JSON-Datei.
    Wirft OSError, wenn das Schreiben scheitert."""
    os.makedirs(os.path.dirname(os.path.abspath(pfad)), exist_ok=True)
    daten = dict(werte, _synonyme_stand=SYNONYME_STAND, _fotiqueta=ft.VERSION, _vorgaben=gespeicherte_vorgaben(),
                 _gesichert=time.strftime("%Y-%m-%d %H:%M:%S"))
    with open(pfad, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    return pfad


def auto_sicherung(werte, einstellungs_pfad=None):
    """Sicherung mit Zeitstempel vor dem Zurücksetzen. Hält die letzten MAX_AUTO_SICHERUNGEN Dateien."""
    ordner = auto_sicherungs_ordner(einstellungs_pfad)
    stamm = time.strftime("Einstellungen_%Y-%m-%d_%H-%M-%S")
    pfad, n = os.path.join(ordner, stamm + ".json"), 0
    while os.path.exists(pfad):            # Schritt 143: zwei Sicherungen in derselben Sekunde überschrieben sich
        n += 1
        pfad = os.path.join(ordner, f"{stamm}_{n}.json")
    exportiere_einstellungen(werte, pfad)
    alte = sorted(glob.glob(os.path.join(ordner, "Einstellungen_*.json")))
    for p in alte[:-MAX_AUTO_SICHERUNGEN]:
        try:
            os.remove(p)
        except OSError:
            pass
    return pfad


def importiere_einstellungen(pfad):
    """Liest eine gesicherte Einstellungsdatei. Wirft ValueError mit verständlicher Meldung, wenn es keine ist."""
    try:
        with open(pfad, encoding="utf-8-sig") as f:
            gespeichert = json.load(f)
    except (OSError, ValueError, RecursionError) as e:      # Schritt 258: auch zu tief verschachtelt
        raise ValueError(_ei_text("laden", "datei_nicht_lesbar", fehler=e))
    if not isinstance(gespeichert, dict) or not any(k in STANDARD for k in gespeichert):
        raise ValueError(_ei_text("laden", "keine_einstellungen"))
    # gleiche Prüfung und Ergänzung wie beim Programmstart; Schritt 257: Bibliotheken erst nach der Rückfrage
    return lade_einstellungen(pfad, bibliotheken=False)


# ---------- Umzug auf einen neuen Rechner (Schritt 173) ----------
# Nutzer 28.11.2026: „Ich installiere Fotiqueta auf einem neuen Rechner und kann alles Nötige einfach importieren und
# genauso weitermachen.“ EINE ZIP-Datei mit Einstellungen, allen Bibliotheken, den Tag-Editor-Einstellungen und auf
# Wunsch den Gesichter-Daten. NICHT hinein (passt nur zum alten Rechner): Fensterposition, Desktop-Verknüpfung,
# Rückgängig-Protokolle von „Ordner bereinigen“, automatische Einstellungs-Sicherungen. Was mit den Fotos wandert
# (KI-Protokoll, feste Tags & Ort, Problemfotos), liegt in den Fotoordnern; die Lauf-Sicherungen sind meist zu groß.
UMZUG_KENNUNG = "fotiqueta_umzug.json"
UMZUG_EINSTELLUNGEN = "gui_einstellungen.json"
UMZUG_TAGEDITOR = "tag_editor.json"
UMZUG_PFADE = ("BILD_ORDNER", "SICHERUNG_ORDNER", "FOTO_BIBLIOTHEK", "EXIFTOOL_ORDNER")
# Schritt 175 (Code-Prüfung): nur diese Dateiarten werden eingespielt - eine untergeschobene Export-Datei konnte sonst
# z. B. eine „exiftool.exe“ in die Bibliotheken legen und per Einstellung beim nächsten Start ausführen lassen
UMZUG_ENDUNGEN = {"Bibliotheken": (".txt",), "Gesichter": (".npz", ".json", ".jpg"),
                  "Tiere": (".npz", ".json", ".jpg")}     # Schritt 192: Tier-Daten (immer dabei, nicht biometrisch)
# Nicht übernommen (gelten für DIESEN Rechner): ExifTool-Ordner (ein mitgebrachter Pfad könnte auf ein fremdes
# Programm zeigen); die KI-Adresse nur, wenn sie lokal ist (sonst gingen die Fotos an einen fremden Server)
UMZUG_NICHT_UEBERNEHMEN = ("EXIFTOOL_ORDNER",)
# Schritt 255 (Sicherheit): Ordner auf einem Netzwerkpfad (\\\\server\\…) erst nach einer Rückfrage übernehmen
UMZUG_NETZWERK = ("BILD_ORDNER", "SICHERUNG_ORDNER", "FOTO_BIBLIOTHEK")
UMZUG_MAX_VOR_IMPORT = 3              # automatische Sicherungen vor einem Import, die aufgehoben werden
UMZUG_MAX_BYTES = 4 * 2 ** 30         # Schritt 200: höchstens 4 GB entpackt (große Gesichter-Daten passen gut hinein)
UMZUG_STAGING = "_Import_Zwischenstand"
# Schritt 242 (externe Prüfung): beim Einspielen ersetzte Dateien liegen hier, bis alles geklappt hat (sonst zurück)
UMZUG_VORHER = "_Import_vorher"
UMZUG_MAX_EINTRAEGE = 200_000        # Schritt 242: höchstens so viele Einträge in einer Umzugs-ZIP


def _umzug_temp(n):
    """Halb geschriebene Dateien (…tmp, …tmp.npz, …import_tmp) - nie exportieren."""
    n = n.lower()
    return ".tmp" in n or n.endswith("_tmp") or "import_tmp" in n


def _umzug_dateien(ordner, praefix):
    """[(Name im ZIP, Pfad)] aller Dateien eines Ordners (ohne halb geschriebene Temp-Dateien)."""
    erg = []
    if ordner and os.path.isdir(ordner):
        for wurzel, ordner_namen, namen in os.walk(ordner):
            ordner_namen[:] = [o for o in ordner_namen if o != UMZUG_STAGING]
            for n in sorted(namen):
                if _umzug_temp(n):
                    continue
                p = os.path.join(wurzel, n)
                erg.append((praefix + os.path.relpath(p, ordner).replace(os.sep, "/"), p))
    return erg


def exportiere_alles(werte, ziel, mit_gesichter=False):
    """Schreibt die Umzugs-ZIP. Gibt {"bibliotheken": n, "gesichter": n, "tiere": n, "tag_editor": bool} zurück; wirft
    OSError. Schritt 192: die Tier-Daten (Lernsammlung, Funde je Ordner) kommen immer mit - keine biometrischen Daten.
    Schritt 175: scheitert das Schreiben, bleibt keine halbe „….tmp“ liegen (sie könnte Gesichter-Daten enthalten);
    Dateien mit Datum vor 1980 brechen nicht mehr ab (strict_timestamps=False)."""
    teile = _umzug_dateien(ft.BIBLIOTHEK_ORDNER, "Bibliotheken/")
    n_bib = len(teile)
    te = ft._editor_einstellungs_pfad()
    if os.path.isfile(te):
        teile.append((UMZUG_TAGEDITOR, te))
    ges = _umzug_dateien(ft.daten_ordner(), "Gesichter/") if mit_gesichter else []
    teile += ges
    tiere = _umzug_dateien(ft_tiere.daten_ordner(), "Tiere/")
    teile += tiere
    os.makedirs(os.path.dirname(os.path.abspath(ziel)), exist_ok=True)
    tmp = ziel + ".tmp"
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
            z.writestr(UMZUG_KENNUNG, json.dumps({"fotiqueta": ft.VERSION, "erstellt": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                  "mit_gesichter": bool(ges), "mit_tieren": bool(tiere)},
                                                 ensure_ascii=False, indent=1))
            z.writestr(UMZUG_EINSTELLUNGEN, json.dumps(dict(werte, _synonyme_stand=SYNONYME_STAND),
                                                       ensure_ascii=False, indent=1))
            for name, p in teile:
                z.write(p, name)
        os.replace(tmp, ziel)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    return {"bibliotheken": n_bib, "gesichter": len(ges), "tiere": len(tiere), "tag_editor": os.path.isfile(te)}


def lies_umzug(pfad):
    """Kopf einer Umzugs-ZIP ({"fotiqueta", "erstellt", "mit_gesichter"}). ValueError mit verständlicher Meldung -
    Schritt 175: auch für verschlüsselte, ungewöhnlich gepackte oder beschädigte Dateien (nicht nur OSError)."""
    try:
        with zipfile.ZipFile(pfad) as z:
            info = z.getinfo(UMZUG_KENNUNG)
            if info.file_size > 100_000:
                raise ValueError("Kennung zu groß")
            kopf = json.loads(z.read(UMZUG_KENNUNG).decode("utf-8-sig"))      # Schritt 258: auch mit BOM
            if UMZUG_EINSTELLUNGEN not in z.namelist() or not isinstance(kopf, dict):
                raise KeyError(UMZUG_EINSTELLUNGEN)
            # Schritt 199 (Code-Prüfung): ob Tier-Daten drin sind, steht im Inhalt (auch bei Exporten ohne Kennung) -
            # für die Rückfrage, die dann klar „ALLE Tier-Daten“ nennt
            kopf["mit_tieren"] = any(n.startswith("Tiere/") for n in z.namelist())
    except KeyError:
        raise ValueError(_ei_text("umzug", "kein_export"))
    except Exception as e:                    # BadZipFile, zlib.error, RuntimeError (Kennwort), NotImplementedError …
        raise ValueError(_ei_text("umzug", "nicht_lesbar", fehler=e))
    return kopf


def _umzug_ziel(name, einstellungs_pfad):
    """Pfad auf diesem Rechner für einen Namen in der ZIP - None für Unbekanntes, unsichere Namen (..) und fremde
    Dateiarten (Schritt 175: Bibliotheken nur .txt, Gesichter nur .npz/.json/.jpg)."""
    teile = name.split("/")
    if (not name or name.endswith("/") or name.startswith("/") or ":" in name or "\\" in name
            or any(t in ("", ".", "..") or t != t.strip(" .") for t in teile)):
        return None
    if name == UMZUG_EINSTELLUNGEN:
        return einstellungs_pfad
    if name == UMZUG_TAGEDITOR:
        return ft._editor_einstellungs_pfad()
    if len(teile) > 1 and teile[0] in UMZUG_ENDUNGEN and name.lower().endswith(UMZUG_ENDUNGEN[teile[0]]) \
            and not _umzug_temp(teile[-1]):
        if teile[0] == "Bibliotheken" and ft.BIBLIOTHEK_ORDNER:
            return os.path.join(ft.BIBLIOTHEK_ORDNER, *teile[1:])
        if teile[0] == "Gesichter":
            return os.path.join(ft.daten_ordner(), *teile[1:])
        if teile[0] == "Tiere":                           # Schritt 192
            return os.path.join(ft_tiere.daten_ordner(), *teile[1:])
    return None


def _ki_adresse_lokal(adresse):
    """Schritt 175: KI-Adresse auf diesem Rechner (localhost/127.x/::1)? Schritt 247 (externe Prüfung): echt zerlegen -
    vorher galten „http://127.evil.com“ und „http://127.0.0.1@evil.com“ als lokal (nur „beginnt mit 127.“ geprüft)."""
    from urllib.parse import urlparse
    import ipaddress
    try:
        u = urlparse(str(adresse or "").strip())
        host = u.hostname
        if u.scheme.lower() not in ("http", "https") or u.username or u.password or not host:
            return False
    except ValueError:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _netzwerk_schreibweise(t):
    """Schritt 255 (Code-Prüfung): alles, was mit zwei Schrägstrichen beginnt, gilt als Netzwerk - außer den lokalen
    Laufwerken „\\\\?\\C:\\“ und „\\\\.\\C:\\“; „\\??\\…“ (NT-Schreibweise) immer."""
    t = t.replace("/", "\\")
    if t.startswith("\\??\\"):
        return True
    return t.startswith("\\\\") and not re.match(r"\\\\[?.]\\[A-Za-z]:(\\|$)", t)


def ist_netzwerkpfad(wert):
    """Schritt 255: „\\\\server\\freigabe“ (auch mit „/“ oder in Anführungszeichen) - nicht auf diesem Rechner. Geprüft
    werden der Text und der Pfad, den `einlesen` daraus macht (vorher bereinigte erst einlesen „\\\\?\\\\UNC\\…“)."""
    t = str(wert or "").strip().strip('"').strip()
    if not t:
        return False
    try:
        voll = os.path.abspath(os.path.expanduser(t))
    except (ValueError, TypeError):
        return True
    return _netzwerk_schreibweise(t) or _netzwerk_schreibweise(voll)


def ist_eigene_sicherung(pfad, einstellungs_pfad=None):
    """Schritt 255 (Code-Prüfung): eine automatische Sicherung dieses Rechners (Ordner „Einstellungs_Sicherungen“) -
    sie bringt beim Laden alles zurück, auch ExifTool-Ordner, KI-Adresse und Netzwerkordner."""
    try:
        return os.path.normcase(os.path.dirname(os.path.abspath(pfad))) == os.path.normcase(
            os.path.abspath(auto_sicherungs_ordner(einstellungs_pfad)))
    except (ValueError, TypeError):
        return False


def schuetze_fremde_werte(neu, alt):
    """Schritt 255 (Sicherheit): gilt für „Alles importieren“ UND „Einstellungen laden“ - eine fremde Datei darf weder ein
    Programm unterschieben (ExifTool-Ordner) noch Fotos an einen fremden Rechner lenken (KI-Adresse, Netzwerkordner).
    Ändert neu; gibt (nicht_uebernommen [(Schlüssel, Wert)], netzwerk {Schlüssel: Wert, erst nach Rückfrage}) zurück."""
    nicht, netzwerk = [], {}

    def anders(k):
        return k in neu and str(neu[k]).strip() != str(alt.get(k, STANDARD.get(k, ""))).strip()

    def bisher(k):
        neu[k] = alt.get(k, STANDARD.get(k, ""))
    for k in UMZUG_NICHT_UEBERNEHMEN:
        if k in neu and not str(neu[k]).strip():
            continue                     # Schritt 255: leer = mitgeliefertes ExifTool, harmlos - wird übernommen
        if anders(k):
            nicht.append((k, neu[k]))
        bisher(k)
    if "LM_STUDIO_URL" not in neu:
        bisher("LM_STUDIO_URL")          # Schritt 255: fehlt die Adresse, bleibt die dieses Rechners
    elif anders("LM_STUDIO_URL") and not _ki_adresse_lokal(neu["LM_STUDIO_URL"]):
        nicht.append(("LM_STUDIO_URL", neu["LM_STUDIO_URL"]))
        bisher("LM_STUDIO_URL")
    for k in UMZUG_NETZWERK:
        if anders(k) and ist_netzwerkpfad(neu[k]):
            netzwerk[k] = str(neu[k])
            bisher(k)
    return nicht, netzwerk


def _vor_import_aufraeumen(ordner, behalten=UMZUG_MAX_VOR_IMPORT):
    alte = sorted(glob.glob(os.path.join(ordner, "Vor_Import_*.zip")))
    for p in alte[:-behalten] if behalten else alte:
        try:
            os.remove(p)
        except OSError:
            pass


def vor_import_mit_gesichtern(einstellungs_pfad=None):
    """Automatische Sicherungen vor einem Import, die Gesichter-Daten enthalten (Datenschutz: „Gesichter-Daten
    löschen“ entfernt sie mit)."""
    erg = []
    for p in glob.glob(os.path.join(auto_sicherungs_ordner(einstellungs_pfad), "Vor_Import_*.zip")):
        try:
            with zipfile.ZipFile(p) as z:
                if any(n.startswith("Gesichter/") for n in z.namelist()):
                    erg.append(p)
        except Exception:
            erg.append(p)                     # unlesbar: im Zweifel mitlöschen
    return erg


def importiere_alles(pfad, einstellungs_pfad=None):
    """Spielt eine Umzugs-ZIP ein. Schritt 175 (Code-Prüfung): zuerst wird ALLES geprüft und in einen Zwischenordner
    entpackt - eine beschädigte oder fremde Datei ändert dann nichts (ValueError). Erst danach: Sicherung des
    bisherigen Stands (Gesichter-Daten nur, wenn die ZIP welche mitbringt und sie also ersetzt werden), Gesichter
    ersetzen (kein Gemisch), Dateien an ihren Platz. ExifTool-Ordner und eine nicht lokale KI-Adresse werden nicht
    übernommen. Gibt (werte, info) zurück; info: {"sicherung", "fehlend": [(Schlüssel, Pfad)], "bibliotheken",
    "gesichter", "nicht_uebernommen": [(Schlüssel, Wert)]}. Wirft ValueError bzw. OSError."""
    einstellungs_pfad = einstellungs_pfad or einstellungs_datei()
    kopf = lies_umzug(pfad)
    basis = os.path.dirname(einstellungs_pfad)
    staging = os.path.join(basis, UMZUG_STAGING)
    shutil.rmtree(staging, ignore_errors=True)
    zaehler, plan = {"bibliotheken": 0, "gesichter": 0, "tiere": 0}, []
    try:
        # 1) prüfen und entpacken - noch nichts ersetzt
        try:
            with zipfile.ZipFile(pfad) as z:
                # Schritt 242 (externe Prüfung): auch die Zahl der Einträge begrenzen (sehr viele winzige Dateien)
                if len(z.infolist()) > UMZUG_MAX_EINTRAEGE:
                    raise ValueError(_ei_text("umzug", "zu_viele", anzahl=ft_zahlen.zahl(len(z.infolist())),
                                              grenze=ft_zahlen.zahl(UMZUG_MAX_EINTRAEGE)))
                # Schritt 200 (externe Prüfung): Größengrenze - eine manipulierte/defekte ZIP füllt sonst die Platte.
                # zipfile liest je Eintrag nie mehr als dessen angegebene Größe, die Summe genügt als Prüfung.
                gesamt = sum(i.file_size for i in z.infolist() if _umzug_ziel(i.filename, einstellungs_pfad))
                if gesamt > UMZUG_MAX_BYTES:
                    raise ValueError(_ei_text("umzug", "zu_gross", gesamt=ft_zahlen.zahl(gesamt // 2 ** 20),
                                              grenze=ft_zahlen.zahl(UMZUG_MAX_BYTES // 2 ** 20)))
                schon = set()
                for info in z.infolist():
                    ziel = _umzug_ziel(info.filename, einstellungs_pfad)
                    if ziel is None:
                        continue
                    # Schritt 247 (externe Prüfung): zwei Einträge, die unter Windows dieselbe Datei sind („a.txt“/
                    # „A.txt“) - nur der erste zählt (vorher scheiterte das Einspielen und alles wurde zurückgesetzt)
                    if os.path.normcase(ziel) in schon:
                        continue
                    schon.add(os.path.normcase(ziel))
                    zwischen = os.path.join(staging, *info.filename.split("/"))
                    os.makedirs(os.path.dirname(zwischen), exist_ok=True)
                    with z.open(info) as quelle, open(zwischen, "wb") as f:
                        shutil.copyfileobj(quelle, f)       # prüft dabei die CRC jedes Eintrags
                    plan.append((info.filename, zwischen, ziel))
        except (OSError, ValueError):                       # ValueError: Größengrenze (Meldung schon verständlich)
            raise
        except Exception as e:                # BadZipFile (CRC), zlib.error, EOFError, RuntimeError, …
            raise ValueError(_ei_text("umzug", "beschaedigt", fehler=e))
        einst = next((zw for n, zw, _ in plan if n == UMZUG_EINSTELLUNGEN), None)
        try:
            with open(einst, encoding="utf-8-sig") as f:
                neu = json.load(f)
            if not isinstance(neu, dict):
                raise ValueError("kein gültiger Inhalt")
        except (OSError, ValueError, TypeError, RecursionError) as e:      # Schritt 258: auch zu tief verschachtelt
            raise ValueError(_ei_text("umzug", "einstellungen_nicht_lesbar", fehler=e))
        alt = lade_einstellungen(einstellungs_pfad)
        # Schritt 255: gemeinsame Prüfung - nicht für die eigenen automatischen Sicherungen (Vor_Import_…zip)
        nicht_uebernommen, netzwerk = ([], {}) if ist_eigene_sicherung(pfad, einstellungs_pfad) \
            else schuetze_fremde_werte(neu, alt)
        with open(einst, "w", encoding="utf-8") as f:
            json.dump(neu, f, ensure_ascii=False, indent=1)
        # 2) Sicherung des bisherigen Stands - Gesichter-Daten nur, wenn sie ersetzt werden
        mit_ges = any(n.startswith("Gesichter/") for n, _, _ in plan)
        sich_ordner = auto_sicherungs_ordner(einstellungs_pfad)
        vorher = os.path.join(sich_ordner, time.strftime("Vor_Import_%Y-%m-%d_%H-%M-%S.zip"))
        exportiere_alles(alt, vorher, mit_gesichter=mit_ges)
        _vor_import_aufraeumen(sich_ordner)
        # 3) einspielen. Schritt 193 (Code-Prüfung): Gesichter- und Tier-Daten werden ersetzt (kein Gemisch), aber
        # erst BEISEITE gelegt (Ordner umbenannt) - klappt das für einen nicht (Datei in Benutzung), kommt alles zurück
        # und nichts ist geändert. Vorher waren die Gesichter-Daten schon gelöscht, wenn das Löschen der Tier-Daten
        # danach scheiterte.
        beiseite = []
        ersetzen = [(ft.daten_ordner(), "gesichter_in_benutzung")] if mit_ges else []
        if any(n.startswith("Tiere/") for n, _, _ in plan):
            ersetzen.append((ft_tiere.daten_ordner(), "tiere_in_benutzung"))
        def zurueck_legen():
            for a_o, o in reversed(beiseite):
                try:
                    shutil.rmtree(o, ignore_errors=True)        # halb eingespielte Daten weg
                    os.replace(a_o, o)
                except OSError:
                    pass
        for ordner, was in ersetzen:
            if not os.path.isdir(ordner):
                continue
            alt_ordner = ordner + ".vor_import"
            shutil.rmtree(alt_ordner, ignore_errors=True)
            # Schritt 199 (Code-Prüfung): mehrmals versuchen - eine Hintergrund-Auffrischung kann eine Datei kurz offen
            # halten (wie ft_gesichter.daten_ersetzen; vorher scheiterte der Import sofort)
            for versuch in range(ft.DATEN_ERSETZEN_VERSUCHE):
                try:
                    os.replace(ordner, alt_ordner)
                    beiseite.append((alt_ordner, ordner))
                    break
                except OSError:
                    if versuch < ft.DATEN_ERSETZEN_VERSUCHE - 1:
                        time.sleep(ft.DATEN_ERSETZEN_PAUSE)
                        continue
                    zurueck_legen()
                    raise OSError(_ei_text("umzug", was, vorher=vorher))
        # Schritt 242 (externe Prüfung): jede Datei, die ersetzt wird (Einstellungen, Bibliotheken, Tag-Editor), erst
        # beiseitelegen - scheitert eine spätere Datei, kommt ALLES zurück (vorher blieb ein Gemisch aus alt und neu)
        vorher_ordner = os.path.join(basis, UMZUG_VORHER)
        shutil.rmtree(vorher_ordner, ignore_errors=True)
        ersetzt = []                                       # [(ziel, beiseitegelegte alte Datei oder None)]

        def alles_zurueck():
            for ziel_d, alt_d in reversed(ersetzt):
                try:
                    if os.path.lexists(ziel_d):
                        os.remove(ziel_d)
                    if alt_d:
                        shutil.move(alt_d, ziel_d)
                except OSError:
                    pass
            try:
                os.rmdir(vorher_ordner)                # nur, wenn alles zurück ist (sonst bleibt es zum Nachsehen)
            except OSError:
                pass
            zurueck_legen()
        try:
            for nr, (name, zwischen, ziel) in enumerate(plan):
                os.makedirs(os.path.dirname(ziel), exist_ok=True)
                alt_d = None
                if os.path.isfile(ziel):
                    alt_d = os.path.join(vorher_ordner, str(nr))
                    os.makedirs(vorher_ordner, exist_ok=True)
                    shutil.move(ziel, alt_d)
                ersetzt.append((ziel, alt_d))
                try:
                    os.replace(zwischen, ziel)
                except OSError:
                    shutil.copy2(zwischen, ziel)      # anderes Laufwerk o. Ä.
                if name.startswith("Bibliotheken/"):
                    zaehler["bibliotheken"] += 1
                elif name.startswith("Gesichter/"):
                    zaehler["gesichter"] += 1
                elif name.startswith("Tiere/"):
                    zaehler["tiere"] += 1
        except OSError as e:
            # Schritt 199 (Code-Prüfung): scheitert das Einspielen (volle Platte …), kommen die beiseitegelegten
            # Gesichter-/Tier-Daten zurück - vorher blieb „….vor_import“ liegen und die Daten fehlten. Schritt 242: und
            # alle schon ersetzten Dateien
            alles_zurueck()
            raise OSError(_ei_text("umzug", "fehlgeschlagen", fehler=e, vorher=vorher))
        for alt_ordner, _ in beiseite:                     # erst jetzt die alten Daten weg (Stand liegt im Vor_Import)
            shutil.rmtree(alt_ordner, ignore_errors=True)
        shutil.rmtree(vorher_ordner, ignore_errors=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    werte = lade_einstellungen(einstellungs_pfad)          # gleiche Prüfung und Umstellung wie beim Programmstart
    return werte, dict(zaehler, sicherung=vorher, fehlend=fehlende_ordner(werte), version=kopf.get("fotiqueta", "?"),
                       nicht_uebernommen=nicht_uebernommen, netzwerk=netzwerk)


def fehlende_ordner(werte):
    """[(Schlüssel, Pfad)] der Ordner, die es auf diesem Rechner nicht gibt. Schritt 255: eigene Funktion - die
    Oberfläche ruft sie nach der Netzwerk-Rückfrage erneut auf (vorher galt die Liste vor der Antwort)."""
    fehlend = []
    for k in UMZUG_PFADE:
        try:
            p = einlesen(k, "pfad", str(werte.get(k, "")))
        except ValueError:
            p = str(werte.get(k, ""))
        if p and not os.path.isdir(p):
            fehlend.append((k, p))
    return fehlend
