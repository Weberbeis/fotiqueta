"""Problemfotos (Schritt 69): Fotos, die man sich ansehen sollte, dauerhaft merken - auch über mehrere Läufe.

Datei E.PROBLEMFOTOS_DATEI im Bilderordner (JSON):
  {"version": 1,
   "fotos":    {schlüssel: {"rel", "grund", "schaerfe", "zeit", "beschreibung", "tags", "modell"}},
   "geprueft": {schlüssel: grund}}
schlüssel = os.path.normcase(relativer Pfad). Je Foto gilt der neueste echte Befund: Ein Lauf, der das Foto wirklich
bearbeitet hat und keinen Grund mehr findet, löscht den Eintrag (samt Häkchen). Abgehakt gilt nur für denselben
Grund - kommt später ein anderer Grund, wird das Foto wieder gemeldet.
Fehlt die Datei, wird sie beim ersten Lesen aus den vorhandenen Auswertungs-Berichten aufgebaut (Läufe vor V69).
Liest und schreibt keine Fotos; nur die eigene Datei im Bilderordner.
"""
import csv
import glob
import json
import os
import re
from datetime import datetime

import ft_einstellungen as E
import ft_bildpruefung
import ft_ordnerangaben       # Schritt 425: ordner_angaben_nachgetragen
import ft_zahlen
import ft_ausgabe            # Schritt 235: Hinweise mit Kennung (Farbe)
import ft_sprache            # Schritt 213: Anzeigetexte aus sprachen\<kürzel>\problemfotos.json

# Diese Status sagen nichts über das Foto selbst (es wurde nicht angesehen) - sie ändern keinen früheren Befund.
NEUTRAL = ("Vorhanden (Analyse)", "Leer (Analyse)", "Übersprungen (ExifTool-Marker", "Übersprungen (bereits getaggt",
           "Übersprungen (schon mit diesem Modell")

# (Schlüssel, Überschrift in der Liste, Kurzname auf dem Filterknopf) in Anzeigereihenfolge - Schritt 213: die Texte
# kommen aus der Sprachdatei, die Schlüssel bleiben (gespeichert wird nur der Grund aus dem CSV-Bericht)
GRUPPEN = [(g, ft_sprache.text("problemfotos", "gruppen", g, "titel"), ft_sprache.text("problemfotos", "gruppen", g, "kurz"))
           for g in ("fehler", "ohne_ki", "wenig", "haupt", "unscharf")]
ZEIT_FORMAT = "%Y-%m-%d %H:%M:%S"
UNVERAENDERT = "(unverändert)"   # so steht es im Bericht, wenn ein Lauf die Beschreibung nicht geändert hat


def gruppe_von(grund):
    if grund.startswith("Fehler"):
        return "fehler"
    if "zu wenige KI-Tags" in grund:
        return "wenig"
    if grund.startswith("Übersprungen"):
        return "ohne_ki"
    if "Hauptkategorien" in grund:
        return "haupt"
    return "unscharf"


def schluessel(rel):
    return os.path.normcase(os.path.normpath(rel))


def datei_pfad(ordner):
    return os.path.join(ordner, E.PROBLEMFOTOS_DATEI)


def rel_aus_zeile(zeile):
    ordner = zeile.get("Ordner") or "."
    name = zeile.get("Dateiname") or ""
    return name if ordner == "." else os.path.join(ordner, name)


def ist_neutral(zeile):
    return (zeile.get("Status") or "").startswith(NEUTRAL)


def eintrag_aus_zeile(zeile, zeit):
    """Eintrag für die Datei - oder None, wenn das Foto keinen Grund zum Ansehen hat."""
    grund = ft_bildpruefung.grund_zum_ansehen(zeile)
    if not grund:
        return None
    m = re.search(r"Schärfe (\d+)", zeile.get("Hinweis") or "")
    beschreibung = (zeile.get("Neu_Beschreibung") or "").strip()
    if not beschreibung or beschreibung == UNVERAENDERT:      # Beschreibung blieb: die vorhandene zeigen
        beschreibung = (zeile.get("Vorher_Beschreibung") or "").strip()
    # Schritt 425: hat die KI das Foto ausgelassen und es bekam nur die Ordner-Angaben, interessiert hier weiter ihre
    # Antwort (seit Schritt 424 stand dort nur noch das Album)
    tags = (zeile.get("KI_Antwort_Tags") if ft_ordnerangaben.ordner_angaben_nachgetragen(zeile) else "") \
        or zeile.get("Gesamte_Bereinigte_Tags") or zeile.get("KI_Antwort_Tags") or ""
    return {"rel": rel_aus_zeile(zeile), "grund": grund, "schaerfe": int(m.group(1)) if m else None,
            "zeit": zeit, "beschreibung": beschreibung, "tags": tags,
            "modell": zeile.get("Modell") or ""}


def leer():
    return {"version": 1, "fotos": {}, "geprueft": {}}


def uebernehme_zeilen(daten, zeilen, zeit, vergleich=False):
    """Befunde eines Laufs (CSV-Zeilen) einarbeiten: neuester Befund gewinnt. Gibt die Zahl der Änderungen zurück.
    Schritt 126: vergleich=True (Vergleichslauf) - Befunde kommen dazu (Kennzeichen „vergleich“), entfernt wird aber
    nichts: ein Vergleich schreibt nicht, kann also z. B. einen Schreibfehler nicht als behoben bestätigen."""
    geaendert = 0
    for z in zeilen:
        if not z.get("Dateiname") or ist_neutral(z):
            continue
        k = schluessel(rel_aus_zeile(z))
        neu = eintrag_aus_zeile(z, zeit)
        if neu:
            if vergleich:
                neu["vergleich"] = True
            daten["fotos"][k] = neu
            geaendert += 1
        elif vergleich:
            continue
        elif k in daten["fotos"]:
            del daten["fotos"][k]                       # erneut bearbeitet und jetzt in Ordnung
            daten["geprueft"].pop(k, None)
            geaendert += 1
    return geaendert


def berichtszeit(pfad):
    m = re.search(r"(\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2})", os.path.basename(pfad))
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d_%H-%M-%S").strftime(ZEIT_FORMAT)
        except ValueError:                    # Schritt 257: unmögliches Datum im Namen (verändert) - Dateidatum nehmen
            pass
    try:
        return datetime.fromtimestamp(os.path.getmtime(pfad)).strftime(ZEIT_FORMAT)
    except (OSError, ValueError, OverflowError):
        return ""


def aus_berichten(ordner):
    """Daten aus allen Auswertungs-Berichten im Ordner (nicht Unterordner), alt -> neu eingearbeitet.
    Seit Schritt 126 auch Vergleichsberichte (Befunde kommen dazu, entfernen nichts - siehe uebernehme_zeilen)."""
    daten = leer()
    berichte = set()
    for muster in ("_Tagging_Auswertung_*.csv", "Tagging_Auswertung_*.csv", "_Tagging_Vergleich_*.csv",
                   "Tagging_Vergleich_*.csv"):
        berichte.update(glob.glob(os.path.join(glob.escape(ordner), muster)))
    for b in sorted(berichte, key=berichtszeit):
        try:
            with open(b, encoding="utf-8-sig", errors="replace", newline="") as f:
                uebernehme_zeilen(daten, list(ft_zahlen.csv_zeilen(csv.DictReader(f, delimiter=";"))), berichtszeit(b),
                                  vergleich="Tagging_Vergleich_" in os.path.basename(b))
        except Exception as e:
            ft_ausgabe.zeile(ft_sprache.text("meldungen", "hinweise", "bericht", datei=os.path.basename(b), fehler=e),
                             stufe="warnung")
    return daten


def lade(ordner):
    """Daten aus der Datei; fehlt sie, aus den Berichten. Eine beschädigte Datei wird nicht überschrieben."""
    pfad = datei_pfad(ordner)
    if not os.path.exists(pfad):
        return aus_berichten(ordner)
    # Schritt 259 (Code-Prüfung): zu tief verschachtelt (beim Lesen oder erst beim Speichern) = beschädigt
    try:
        with open(pfad, encoding="utf-8-sig") as f:
            daten = json.load(f)
    except RecursionError:
        daten = None
    if not isinstance(daten, dict) or ft_zahlen.zu_tief(daten):
        raise ValueError(ft_sprache.text("problemfotos", "unerwarteter_inhalt"))      # erscheint im Fenster
    daten.setdefault("fotos", {})
    daten.setdefault("geprueft", {})
    # Schritt 255 (Code-Prüfung): falsche Grundform = beschädigt -> nicht überschreiben (Meldung, Datei bleibt); einzelne
    # unbrauchbare Einträge bleiben in der Datei und werden nur in der Anzeige übergangen (eintraege)
    if not isinstance(daten["fotos"], dict) or not isinstance(daten["geprueft"], dict):
        raise ValueError(ft_sprache.text("problemfotos", "unerwarteter_inhalt"))
    _repariere_beschreibungen(ordner, daten)
    return daten


def _repariere_beschreibungen(ordner, daten):
    """Ältere Dateien (vor Schritt 69, Nachtrag 4) speicherten „(unverändert)“ statt der vorhandenen Beschreibung -
    aus den Berichten nachtragen, sonst leer lassen. Gibt die Zahl der reparierten Einträge zurück."""
    alt = [k for k, e in daten["fotos"].items() if isinstance(e, dict) and e.get("beschreibung") == UNVERAENDERT]
    if not alt:
        return 0
    aus_bericht = aus_berichten(ordner)["fotos"]
    for k in alt:
        b = aus_bericht.get(k, {}).get("beschreibung", "")
        daten["fotos"][k]["beschreibung"] = "" if b == UNVERAENDERT else b
    return len(alt)


def foto_im_ordner(ordner, rel):
    """Schritt 255 (Sicherheit): voller Pfad eines Eintrags - None, wenn er kein Foto INNERHALB des Bilderordners nennt.
    Die Datei liegt im Fotoordner und kann von Fremden stammen: ein Eintrag wie „\\\\server\\x.exe“ oder „..\\x.exe“ ließ
    sich sonst per Doppelklick starten (und schon das Nachsehen hätte Kontakt zum fremden Server aufgenommen)."""
    if not isinstance(rel, str) or not rel or ":" in rel or "\0" in rel or rel[0] in "\\/":   # \0: externe Prüfung
        return None
    teile = re.split(r"[\\/]+", rel)
    if any(t.strip(" .") == "" and t != "." for t in teile) or not rel.lower().endswith(E.ENDUNGEN):
        return None
    return os.path.join(ordner, rel)


def _foto_da(ordner, eintrag):
    pfad = foto_im_ordner(ordner, eintrag.get("rel")) if isinstance(eintrag, dict) else None
    return pfad if pfad and os.path.isfile(pfad) else None


def entferne_fehlende(ordner, daten):
    """Einträge (samt Häkchen) für Fotos entfernen, die es im Ordner nicht mehr gibt. Gibt ihre Zahl zurück.
    Ist der Ordner selbst nicht erreichbar (z. B. Laufwerk getrennt), wird nichts entfernt."""
    if not os.path.isdir(ordner):
        return 0
    # Schritt 255: nur Einträge, die ein Foto im Ordner nennen, das es nicht mehr gibt - unbrauchbare bleiben stehen
    # Schritt 493 (Code-Prüfung): nur, wenn das Foto WIRKLICH weg ist - ein Unterordner, der gerade nicht erreichbar ist,
    # behält seine Einträge und Haken (ft_zahlen.wirklich_weg)
    listen = {}
    weg = [k for k, e in daten["fotos"].items() if isinstance(e, dict) and not _foto_da(ordner, e)
           and foto_im_ordner(ordner, e.get("rel")) is not None
           and ft_zahlen.wirklich_weg(foto_im_ordner(ordner, e.get("rel")), listen)]
    for k in weg:
        del daten["fotos"][k]
        daten["geprueft"].pop(k, None)
    for k in [k for k in daten["geprueft"] if k not in daten["fotos"]]:
        del daten["geprueft"][k]
    return len(weg)


def speichere(ordner, daten):
    pfad = datei_pfad(ordner)
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    ft_zahlen.ersetze_sicher(tmp, pfad)       # Schritt 268: OneDrive hält kurz fest


def nach_lauf(ordner, zeilen, zeit=None, vergleich=False):
    """Am Ende eines schreibenden Laufs oder (Schritt 126) eines Vergleichslaufs: Befunde merken. Gibt die geladenen
    Daten zurück (oder None bei Fehler)."""
    zeit = zeit or datetime.now().strftime(ZEIT_FORMAT)
    try:
        daten = lade(ordner)
    except Exception as e:
        ft_ausgabe.zeile(ft_sprache.text("meldungen", "hinweise", "problemfotos_lesen", datei=E.PROBLEMFOTOS_DATEI,
                                         fehler=e), stufe="warnung")
        return None
    geaendert = uebernehme_zeilen(daten, zeilen, zeit, vergleich=vergleich)
    geaendert += entferne_fehlende(ordner, daten)
    if geaendert or not os.path.exists(datei_pfad(ordner)):
        try:
            speichere(ordner, daten)
        except OSError as e:
            ft_ausgabe.zeile(ft_sprache.text("meldungen", "hinweise", "problemfotos_speichern",
                                             datei=E.PROBLEMFOTOS_DATEI, fehler=e), stufe="warnung")
    return daten


def ist_abgehakt(daten, k, grund):
    return daten.get("geprueft", {}).get(k) == grund


def abgehakte_schluessel(daten):
    return {k for k, e in daten["fotos"].items() if isinstance(e, dict) and ist_abgehakt(daten, k, e.get("grund"))}


def eintraege(daten, ordner):
    """Liste der Fotos zum Anzeigen (nur noch vorhandene): je Eintrag Kopie mit 'schluessel', 'pfad', 'gruppe',
    'abgehakt'."""
    liste = []
    for k, e in daten["fotos"].items():
        if not isinstance(e, dict) or not isinstance(e.get("grund"), str):
            continue                                       # Schritt 255: unbrauchbarer Eintrag
        pfad = _foto_da(ordner, e)                         # Schritt 255: nur Fotos innerhalb des Ordners
        if not pfad:
            continue
        # Schritt 255 (Code-Prüfung): das Fenster braucht Texte - fehlendes „zeit“ oder Zahlen brachen es sonst ab
        texte = {s: e[s] if isinstance(e.get(s), str) else "" for s in ("zeit", "beschreibung", "tags", "modell")}
        schaerfe = e.get("schaerfe") if isinstance(e.get("schaerfe"), int) and not isinstance(e.get("schaerfe"), bool) \
            else None
        liste.append(dict(e, **texte, schaerfe=schaerfe, schluessel=k, pfad=pfad, gruppe=gruppe_von(e["grund"]),
                          abgehakt=ist_abgehakt(daten, k, e["grund"])))
    return liste


def offene_vom_letzten_lauf(ordner, nur=None):
    """Schritt 429: Schlüssel der Fotos, die der letzte Lauf über diesen Ordner gemeldet hat und die noch offen sind (nicht
    abgehakt, nicht gelöscht). nur: von diesen Schlüsseln die noch offenen. None, wenn die Datei nicht lesbar ist."""
    try:
        offen = [e for e in eintraege(lade(ordner), ordner) if not e["abgehakt"]]
    except (OSError, ValueError):
        return None
    if nur is None:
        letzte = max((e["zeit"] for e in offen), default="")
        return {e["schluessel"] for e in offen if e["zeit"] == letzte}
    return {e["schluessel"] for e in offen} & set(nur)


def abhaken(daten, schluessel_liste, an=True):
    for k in schluessel_liste:
        if an and k in daten["fotos"]:
            daten["geprueft"][k] = daten["fotos"][k]["grund"]
        else:
            daten["geprueft"].pop(k, None)


def entferne(daten, schluessel_liste):
    for k in schluessel_liste:
        daten["fotos"].pop(k, None)
        daten["geprueft"].pop(k, None)
