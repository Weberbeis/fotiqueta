"""
Sicherungen von Fotiqueta verwalten: auflisten, wiederherstellen, löschen (Reiter "Sicherungen verwalten").

Zwei Arten von Sicherungen gibt es:
  1. Sicherungsordner (Standard): das Original liegt unter seinem VOLLEN Pfad im Sicherungsordner
       C:\\Fotos\\2026\\a.jpg   ->  <Sicherungsordner>\\C\\Fotos\\2026\\a.jpg
       \\\\NAS\\Fotos\\a.jpg      ->  <Sicherungsordner>\\UNC\\NAS\\Fotos\\a.jpg
     Daraus lässt sich der Pfad des Originals eindeutig zurückrechnen.
  2. Kein Sicherungsordner eingestellt: "a.jpg_original" direkt neben dem Bild (ExifTool-Standard).

  3. Ab V26.11.20 je Lauf: <Sicherungsordner>\\Laeufe\\<JJJJ-MM-TT_hh-mm-ss>\\C\\Fotos\\2026\\a.jpg = Stand VOR
     diesem Lauf, dazu lauf.json (Kopf) und lauf.jsonl (je Bild: Original, KI-Protokoll-Eintrag vorher).
     "Lauf rückgängig" holt beides zurück - neuere Läufe mit denselben Fotos müssen vorher zurückgenommen werden.

Wiederherstellen kopiert die Sicherung über das Bild (Dateidatum bleibt). Bei einer alten Einmal-Sicherung werden
die KI-Tags des Bildes aus dem KI-Protokoll entfernt (Stand vor dem ersten Taggen), bei einer Lauf-Sicherung wird
der Protokoll-Eintrag von vor dem Lauf zurückgeschrieben. Die Sicherung bleibt erhalten.
Löschen verschiebt Sicherungen in den Windows-Papierkorb (wo das nicht geht, nur nach ausdrücklicher Rückfrage
endgültig) und entfernt danach leere Ordner im Sicherungsordner.
"""
import os
import re
import json
import time
import ntpath
import shutil
import ctypes
from datetime import datetime
import ft_zahlen
import ft_ausgabe                     # Schritt 211: Ausgabezeilen mit Kennung (nur Standardbibliothek)
import ft_einstellungen as E
import ft_sicherung
import ft_exiftool                     # Schritt 502: gemeinsame Schreibsperre mit Fotiqueta Albums
import ft_sprache                      # Schritt 224: Texte aus sprachen\<kürzel>\foto_backups.json (Regel 8)
Z = ft_zahlen.zahl          # Tausenderpunkt in der Ausgabe (Schritt 66) - kurzer Name für die vielen Meldungen


def _fb_text(*pfad, **werte):
    """Schritt 224 (Regel 8): Ausgabe beim Wiederherstellen und Löschen (sprachen\\<sprache>\\foto_backups.json)."""
    return ft_sprache.text("foto_backups", *pfad, **werte)


def _vorgang_zeile(vorgang, anzahl, fehler, rest):
    """„Wiederhergestellt: 5 | Fehler: 0 | …“ - Wörter aus texte.json (wie gui_texte.vorgang_ergebnis_text; dieses
    Modul importiert die Oberfläche nicht)."""
    trenner = ft_sprache.text("texte", "vorgang", "trenner")
    return (ft_sprache.text("texte", "vorgang", "wort_teil", wort=ft_sprache.text("texte", "vorgaenge", vorgang, "wort"),
                            anzahl=Z(anzahl)) + trenner
            + ft_sprache.text("texte", "vorgang", "fehler_teil", fehler=Z(fehler)) + trenner + rest)

ENDUNG_ORIGINAL = "_original"
TMP_ENDUNG = ".fotiqueta_tmp"
KI_PROTOKOLL = "_Fotiqueta_KI_Tags.json"         # Schritt 562: „_“ vorne; Läufe davor nennen den alten Namen
LAEUFE_ORDNER = "Laeufe"                 # wie Fotiqueta_kern.LAEUFE_ORDNER
LAUF_DATEIEN = {"lauf.json", "lauf.jsonl", "lauf.json.tmp"}
ALTE_SICHERUNG = "Einmal-Sicherung (vor V26.11.20)"
NEBEN_DEM_BILD = "*_original neben dem Bild"

def _lp(pfad):
    """Windows-Langpfad (\\\\?\\...) für Dateioperationen - Sicherungspfade werden oft länger als 260 Zeichen."""
    if os.name != "nt" or not pfad:
        return pfad
    p = os.path.abspath(pfad)
    if p.startswith("\\\\?\\"):
        return p
    return "\\\\?\\UNC\\" + p[2:] if p.startswith("\\\\") else "\\\\?\\" + p


def _lp_lang(pfad):
    """Schritt 200: Langpfad-Schreibweise nur für wirklich lange Pfade (KI-Protokolle liegen in den Fotoordnern, nicht
    im Sicherungsordner - meist kurz); kurze Pfade bleiben, wie sie sind."""
    return _lp(pfad) if pfad and len(os.path.abspath(pfad)) > 240 else pfad


def _kurz(pfad):
    """Langpfad-Präfix für Anzeige und Vergleiche wieder entfernen."""
    if pfad.startswith("\\\\?\\UNC\\"):
        return "\\\\" + pfad[8:]
    return pfad[4:] if pfad.startswith("\\\\?\\") else pfad


def _walk(ordner):
    """os.walk, das auch Ordner jenseits von 260 Zeichen findet; liefert normale Pfade."""
    for wurzel, unter, dateien in os.walk(_lp(ordner)):
        yield _kurz(wurzel), unter, dateien


STATUS_DA = "Original vorhanden"
STATUS_FEHLT = "Foto fehlt (gelöscht/verschoben)"
STATUS_UNBEKANNT = "Original unbekannt (vor v10)"


# ---------------------------------------------------------------------------------------------------------------
# Zuordnung Sicherung -> Original
# ---------------------------------------------------------------------------------------------------------------
def original_zu(sicherung, sicherungs_ordner):
    """Pfad des Originals zu einer Sicherung im Sicherungsordner - oder None (alte Ablage, nicht zuzuordnen)."""
    rel = os.path.relpath(os.path.abspath(sicherung), os.path.abspath(sicherungs_ordner))
    teile = [t for t in re.split(r"[\\/]+", rel) if t]
    if not teile or teile[0] == "..":
        return None
    if teile[0].upper() == "UNC" and len(teile) >= 4:            # UNC\Server\Freigabe\...\datei
        return "\\\\" + "\\".join(teile[1:])
    if len(teile[0]) == 1 and teile[0].isalpha() and len(teile) >= 2:
        return teile[0].upper() + ":\\" + "\\".join(teile[1:])
    return None


def liegt_unter(pfad, ordner):
    if not ordner:
        return True
    p, o = os.path.normcase(os.path.abspath(pfad)), os.path.normcase(os.path.abspath(ordner)).rstrip("\\/")
    return p == o or p.startswith(o + os.sep)


def _server(pfad):
    """„\\\\server\\freigabe“ eines Netzwerkpfads (klein geschrieben), sonst ''."""
    d = os.path.splitdrive(os.path.abspath(pfad))[0].replace("/", "\\")
    if d.upper().startswith("\\\\?\\UNC\\"):
        d = "\\\\" + d[8:]
    return os.path.normcase(d) if d.startswith("\\\\") else ""


def darf_nachsehen(pfad, sicherungs_ordner=None, bild_ordner=None):
    """Schritt 255 (Sicherheit): ein Foto auf einem Netzwerkpfad nur nachsehen, wenn es auf demselben Server liegt wie
    Bilderordner, Foto-Bibliothek oder Sicherungsordner - schon das Nachsehen auf einem fremden Server kann Windows
    dazu bringen, Anmeldedaten dorthin zu schicken (ein Eintrag im Sicherungsordner genügte dafür beim Start)."""
    try:
        s = _server(pfad)
        if not s:
            return True
        # Externe Prüfung 15.12.2026: auch der Bilderordner der Seite (bild_ordner) - bis zum ersten Lauf stehen in
        # E noch die Standardwerte, ein Foto auf \\NAS galt dann als „fehlt“/„Ordner fehlt“
        bekannt = {_server(x) for x in (E.BILD_ORDNER, getattr(E, "FOTO_BIBLIOTHEK", ""), E.SICHERUNG_ORDNER,
                                        sicherungs_ordner, bild_ordner) if x}
    except (ValueError, TypeError):
        return False
    return s in bekannt


def _eintrag(sicherung, original, lauf=ALTE_SICHERUNG, ki=None, sicherungs_ordner=None, ordnung=None, bild_ordner=None):
    try:
        st = os.stat(_lp(sicherung))
        groesse, zeit = st.st_size, datetime.fromtimestamp(st.st_mtime)
    except (OSError, ValueError):
        groesse, zeit = 0, None
    if original is None:
        status = STATUS_UNBEKANNT
    else:
        status = (STATUS_DA if darf_nachsehen(original, sicherungs_ordner, bild_ordner) and os.path.isfile(_lp(original))
                  else STATUS_FEHLT)
    return {"sicherung": sicherung, "original": original, "groesse": groesse, "zeit": zeit, "status": status,
            "lauf": lauf, "ki": ki, "ordnung": ordnung or lauf}


def sicherung_geloescht(lauf_ordner, b, listen=None):
    """Schritt 515 (Code-Prüfung 514, F1): die Sicherung dieses Eintrags gibt es nicht mehr - in der Ansicht „Fotos“ oder
    von Hand gelöscht; ihr Ordner ist lesbar und enthält sie nicht. Ist der Sicherungsordner nur gerade nicht erreichbar,
    gilt das NICHT (ft_zahlen.wirklich_weg). Vorher blieb das Foto im Lauf stehen: die Ansicht zeigte es mit „0 Bytes“,
    „Rückgängig“ meldete jedes Mal einen Fehler, der Lauf galt nie als zurückgenommen und sperrte ältere Läufe derselben
    Fotos. listen: Merker für die Ordnerinhalte eines Durchgangs. Die Lauf-Dateien bleiben, wie sie sind."""
    try:
        pfad = _lp(os.path.join(lauf_ordner, b["sicherung"]))
        try:
            os.stat(pfad)
            return False                              # die Sicherung ist da
        except FileNotFoundError:
            pass
        return ft_zahlen.wirklich_weg(pfad, listen)   # fehlt sie nur, weil der Ordner nicht erreichbar ist?
    except (OSError, ValueError, TypeError, KeyError):
        return False


def laeufe_basis(sicherungs_ordner):
    return os.path.join(sicherungs_ordner, LAEUFE_ORDNER)


def ist_bild(pfad):
    """Schritt 255 (Sicherheit): nur Fotos werden gesichert - also wird auch nur über Fotos zurückgeschrieben."""
    return (isinstance(pfad, str) and "\0" not in pfad and pfad.lower().endswith(E.ENDUNGEN)
            and ":" not in os.path.splitdrive(pfad)[1])


def _eintrag_gueltig(d, lauf_ordner):
    """Schritt 255 (Sicherheit): Der Sicherungsordner kann auf einem Netzlaufwerk liegen, in das auch andere schreiben.
    Gültig ist ein Eintrag nur, wenn er ein Foto nennt und die Sicherung genau an ihrem Platz IM Lauf-Ordner liegt -
    vorher ließ sich damit jede Datei überschreiben. Das KI-Protokoll prüft _protokoll_gueltig."""
    o, s = d.get("original"), d.get("sicherung")
    if not ist_bild(o) or not os.path.isabs(o) or not isinstance(s, str) or "\0" in s:
        return False
    try:
        soll = ft_sicherung.sicherungs_ziel(o, lauf_ordner)
        norm = lambda x: os.path.normcase(os.path.abspath(x))
        return norm(soll) == norm(os.path.join(lauf_ordner, s))
    except (RuntimeError, ValueError):
        return False


def _protokoll_gueltig(d):
    """Schritt 255 (Code-Prüfung): KI-Protokoll eines Eintrags - eine Datei mit vollem Pfad in einem Ordner über dem
    Foto, Schlüssel = Pfad des Fotos von dort aus, Stand vorher ein Objekt. Sonst wird nur das Protokoll übergangen
    (das Foto bleibt wiederherstellbar - z. B. Läufe von V26.11.20 bis V26.11.24 mit „Foto_tagger_KI_Tags.json“)."""
    o, p, s, vorher = d.get("original"), d.get("protokoll"), d.get("schluessel"), d.get("ki_vorher")
    if not p:
        return True
    if not (isinstance(p, str) and "\0" not in p and os.path.isabs(p) and os.path.basename(p) in (KI_PROTOKOLL, ft_zahlen.KI_DATEI_ALT)
            and isinstance(s, str) and (vorher is None or isinstance(vorher, dict))):
        return False
    try:
        ordner = os.path.dirname(os.path.abspath(p))
        return liegt_unter(o, ordner) and os.path.normcase(s) == os.path.normcase(
            os.path.relpath(os.path.abspath(o), ordner))
    except ValueError:
        return False


def _kennung_gueltig(lauf_id):
    """Nur ein einfacher Ordnername (kein Pfad, kein „..“) - sonst träfe „Löschen“ fremde Ordner."""
    return isinstance(lauf_id, str) and lauf_id.strip(" .") != "" and not re.search(r"[\\/:\0]", lauf_id)


LAUF_KENNUNG = re.compile(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d(?:_\d+)?\Z")
KOPF_TEXTE = ("zurueckgenommen", "art", "ende", "start", "bild_ordner", "modell", "version")
_LAUF_CACHE = {}           # Schritt 255: Ordner -> (Stand der Dateien, Kopf, Bilder) - die Prüfung kostet Zeit


def _lies_lauf_datei(lauf_ordner):
    """Schritt 453: Im selben Ordner liegen auch Läufe anderer Programme („Nextcloud-Alben“: im Kopf zusätzlich „vorgang“ und
    „angaben“, je Foto „ohne_protokoll“). Unbekannte Angaben werden mitgelesen und beim Zurücknehmen wieder mitgeschrieben.
    Ist eine der Dateien da, aber gerade nicht lesbar (gesperrt), steht der Grund in kopf["_unlesbar"]."""
    kopf, unlesbar = {}, None
    try:
        with open(os.path.join(lauf_ordner, "lauf.json"), encoding="utf-8-sig", errors="replace") as f:   # 259: BOM
            kopf = json.load(f)
    except FileNotFoundError:
        pass
    except OSError as e:
        unlesbar = e
    except (ValueError, RecursionError):
        pass
    if not isinstance(kopf, dict):
        kopf = {}
    # Schritt 255 (Code-Prüfung): falsche Typen (z. B. "zurueckgenommen": 5, "art": [...]) brachen die Seite ab
    for k in KOPF_TEXTE:
        if k in kopf and not isinstance(kopf[k], str):
            kopf[k] = str(kopf[k]) if kopf[k] else None
    bilder, ungueltig = {}, 0
    try:
        # Schritt 255: errors="replace" - eine beim Absturz mitten in einem Umlaut abgeschnittene Zeile brach sonst
        # das Lesen ALLER Läufe ab
        with open(os.path.join(lauf_ordner, "lauf.jsonl"), encoding="utf-8", errors="replace") as f:
            for zeile in f:
                zeile = zeile.strip()
                if not zeile:
                    continue
                try:
                    d = json.loads(zeile)
                except (ValueError, RecursionError):
                    continue                      # abgebrochene letzte Zeile
                if not isinstance(d, dict) or not isinstance(d.get("original", ""), str):
                    ungueltig += 1
                    continue
                k = os.path.normcase(d.get("original", ""))
                if d.get("verworfen"):
                    bilder.pop(k, None)
                elif d.get("original") and d.get("sicherung"):
                    if not _eintrag_gueltig(d, lauf_ordner):
                        ungueltig += 1
                    elif _protokoll_gueltig(d):
                        bilder[k] = d
                    else:
                        bilder[k] = dict(d, protokoll=None, ohne_protokoll=True)
    except FileNotFoundError:
        pass
    except OSError as e:
        unlesbar = e
    # Schritt 255 (Sicherheit): Kennung = Ordnername, nie der Text aus der Datei („..\\..\\Bilder“ löschte fremde Ordner);
    # die Reihenfolge folgt aber der gespeicherten Kennung (umbenannte oder kopierte Lauf-Ordner bleiben an ihrem Platz)
    gespeichert = kopf.get("id")
    kopf["id"] = os.path.basename(os.path.abspath(lauf_ordner))
    kopf["ordnung"] = gespeichert if isinstance(gespeichert, str) and LAUF_KENNUNG.match(gespeichert) else kopf["id"]
    kopf["_ungueltig"] = ungueltig
    if unlesbar:
        kopf["_unlesbar"] = str(unlesbar)
    return kopf, list(bilder.values())


def lies_lauf(lauf_ordner):
    """Kopf und Bild-Einträge eines Laufs. Verworfene Bilder (Schreiben gescheitert) fallen heraus. Schritt 255: das
    Ergebnis wird je Lauf gemerkt, solange sich lauf.json und lauf.jsonl nicht ändern."""
    stand = []
    for n in ("lauf.json", "lauf.jsonl"):
        try:
            st = os.stat(os.path.join(lauf_ordner, n))
            stand.append((st.st_size, st.st_mtime_ns))
        except (OSError, ValueError):
            stand.append(None)
    schluessel = os.path.normcase(os.path.abspath(lauf_ordner))
    stand = (tuple(stand), tuple(E.ENDUNGEN))
    treffer = _LAUF_CACHE.get(schluessel)
    if not treffer or treffer[0] != stand:
        treffer = (stand,) + _lies_lauf_datei(lauf_ordner)
        if not treffer[1].get("_unlesbar"):       # Schritt 453: kurz gesperrt - beim nächsten Mal neu lesen
            _LAUF_CACHE[schluessel] = treffer
    return dict(treffer[1]), [dict(b) for b in treffer[2]]


def liste(sicherungs_ordner, bild_ordner=None, nur_bilderordner=True):
    """
    Alle Sicherungen als Liste von dicts (sicherung, original, groesse, zeit, status, lauf, ki), sortiert nach
    Original und Lauf. sicherungs_ordner leer -> "*_original"-Dateien im Bilderordner.
    nur_bilderordner=True -> nur Sicherungen, deren Original im gewählten Bilderordner (inkl. Unterordner) liegt.
    """
    ergebnis = []
    if sicherungs_ordner:
        if not os.path.isdir(sicherungs_ordner):
            return []
        passt = lambda o: not (nur_bilderordner and bild_ordner and (o is None or not liegt_unter(o, bild_ordner)))
        for wurzel, ordner, dateien in _walk(sicherungs_ordner):          # alte Einmal-Sicherungen
            if os.path.normcase(wurzel) == os.path.normcase(os.path.abspath(sicherungs_ordner)):
                ordner[:] = [o for o in ordner if o != LAEUFE_ORDNER]
            for d in dateien:
                if d.endswith(TMP_ENDUNG):
                    continue
                s = os.path.join(wurzel, d)
                o = original_zu(s, sicherungs_ordner)
                if o is not None and not ist_bild(o):       # Schritt 255: nie über andere Dateien zurückschreiben
                    o = None
                if passt(o):
                    ergebnis.append(_eintrag(s, o, sicherungs_ordner=sicherungs_ordner, bild_ordner=bild_ordner))
        weg = {}                                                          # Schritt 515: Ordnerinhalte dieses Durchgangs
        for kopf, lauf_ordner, bilder in alle_laeufe(sicherungs_ordner):  # Sicherungen je Lauf
            for b in bilder:
                if passt(b["original"]):
                    e = _eintrag(os.path.join(lauf_ordner, b["sicherung"]), b["original"],
                                 lauf=kopf["id"], ki=b, sicherungs_ordner=sicherungs_ordner,
                                 ordnung=kopf["ordnung"], bild_ordner=bild_ordner)
                    if e["zeit"] is None and sicherung_geloescht(lauf_ordner, b, weg):
                        continue                  # Schritt 515: gelöschte Sicherung - kein Eintrag mit „0 Bytes“ mehr
                    ergebnis.append(e)
    elif bild_ordner and os.path.isdir(bild_ordner):
        for wurzel, _ordner, dateien in _walk(bild_ordner):
            for d in dateien:
                if d.lower().endswith(ENDUNG_ORIGINAL) and ist_bild(d[:-len(ENDUNG_ORIGINAL)]):
                    s = os.path.join(wurzel, d)
                    ergebnis.append(_eintrag(s, s[:-len(ENDUNG_ORIGINAL)], lauf=NEBEN_DEM_BILD))
    ergebnis.sort(key=lambda e: (os.path.normcase(e["original"] or e["sicherung"]),
                                 "" if e["lauf"] == ALTE_SICHERUNG else e["ordnung"]))
    return ergebnis


def alle_laeufe(sicherungs_ordner):
    """[(kopf, lauf_ordner, bilder)] aller Läufe, ältester zuerst."""
    basis = laeufe_basis(sicherungs_ordner)
    if not sicherungs_ordner or not os.path.isdir(basis):
        return []
    ergebnis = []
    for name in sorted(os.listdir(basis)):
        ordner = os.path.join(basis, name)
        if os.path.isdir(ordner):
            kopf, bilder = lies_lauf(ordner)
            ergebnis.append((kopf, ordner, bilder))
    ergebnis.sort(key=lambda t: (t[0]["ordnung"], t[0]["id"]))      # Schritt 255: nach gespeicherter Kennung
    return ergebnis


def laeufe(sicherungs_ordner, bild_ordner=None, nur_bilderordner=True):
    """Übersicht der Läufe für die Oberfläche, neuester zuerst."""
    alle = alle_laeufe(sicherungs_ordner)
    ergebnis = []
    weg = {}                                                 # Schritt 515: Ordnerinhalte dieses Durchgangs
    for kopf, ordner, bilder in alle:
        if nur_bilderordner and bild_ordner and not any(liegt_unter(b["original"], bild_ordner) for b in bilder):
            continue
        groesse, da = 0, []
        for b in bilder:
            try:
                groesse += os.path.getsize(_lp(os.path.join(ordner, b["sicherung"])))
            except (OSError, ValueError):
                if sicherung_geloescht(ordner, b, weg):      # Schritt 515: zählt nicht mehr zum Lauf
                    continue
            da.append(b)
        bilder = da
        fehlen = sum(1 for b in bilder if not (darf_nachsehen(b["original"], sicherungs_ordner, bild_ordner)
                                               and os.path.isfile(_lp(b["original"]))))
        ergebnis.append({"id": kopf["id"], "ordner": ordner, "kopf": kopf, "bilder": bilder, "art": lauf_art(kopf),
                         "anzahl": len(bilder), "groesse": groesse, "fehlen": fehlen,
                         "zurueckgenommen": kopf.get("zurueckgenommen"),
                         "laeuft": kopf.get("ende") is None and not kopf.get("zurueckgenommen")})
    ergebnis.sort(key=lambda l: (l["kopf"]["ordnung"], l["id"]), reverse=True)
    return ergebnis


def lauf_art(kopf):
    """Herkunft eines Laufs für die Spalte „Art“ (Nutzer 28.11.2026). Läufe vor diesem Stand haben kein "art" im
    Kopf - dann aus "modell" ableiten (Gesichter und Tag-Editor tragen dort ihren Namen, sonst steht das KI-Modell)."""
    art = kopf.get("art")
    if art:
        return art
    modell = kopf.get("modell") or ""
    if modell == ft_sicherung.MODELL_GESICHTER:
        return ft_sicherung.ART_GESICHTER
    if modell == ft_sicherung.MODELL_TAGEDITOR:
        return ft_sicherung.ART_TAGEDITOR
    if modell == ft_sicherung.MODELL_TIERE:
        return ft_sicherung.ART_TIERE
    return ft_sicherung.ART_TAGGEN


# Schritt 456 (Nutzer 18.12.2026): Hat „Fotiqueta Albums“ beim Umbenennen eines Albums auch den Namen in Nextcloud oder in den
# Ordner-Angaben geändert (im Kopf „nextcloud“ bzw. „angaben“), nimmt nur dieses Programm den Lauf ganz zurück - hier gingen
# allein die Fotos zurück, Nextcloud und Ordner-Angaben behielten den neuen Namen.
NUR_DORT_ANGABEN = ("nextcloud", "angaben")
PROGRAMM_NAMEN = {ft_sicherung.ART_ALBUMS: "Fotiqueta Albums"}


def nur_dort_zuruecknehmen(kopf):
    """Schritt 456: Name des Programms, in dem dieser Lauf zurückzunehmen ist - oder None (Fotiqueta nimmt ihn selbst zurück)."""
    if not any(isinstance(kopf.get(k), dict) and kopf[k] for k in NUR_DORT_ANGABEN):
        return None
    art = kopf.get("art")
    return PROGRAMM_NAMEN.get(art) or (art if isinstance(art, str) and art.strip() else PROGRAMM_NAMEN[ft_sicherung.ART_ALBUMS])


def nur_dort_laeufe(sicherungs_ordner):
    """Schritt 456: {Kennung: Programm} der Läufe, die nur ihr eigenes Programm ganz zurücknimmt."""
    return {k["id"]: p for k, _o, _b in alle_laeufe(sicherungs_ordner) if (p := nur_dort_zuruecknehmen(k))}


def lauf_zeit_text(lauf_id):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)_(\d\d)-(\d\d)-(\d\d)", lauf_id or "")
    # Schritt 235 (Code-Prüfung): Schreibweise der Sprache - wie im Fenster „Problemfotos“ (en: 30/11/2026 20:00)
    return ft_sprache.datum_zeit(*m.groups()[:5]) if m else (lauf_id or "")


def spaetere_laeufe_mit_denselben_fotos(sicherungs_ordner, lauf_id):
    """Neuere, NICHT zurückgenommene Läufe, die Fotos dieses Laufs erneut geändert haben."""
    alle = alle_laeufe(sicherungs_ordner)
    eigen = next((k for k, o, bilder in alle if k["id"] == lauf_id), {"ordnung": lauf_id})
    eigene = next((set(os.path.normcase(b["original"]) for b in bilder) for k, o, bilder in alle if k["id"] == lauf_id),
                  set())
    # Schritt 255: „neuer“ nach der gespeicherten Kennung - eine Kopie desselben Laufs ist nicht neuer
    return [k["id"] for k, o, bilder in alle
            if k["ordnung"] > eigen["ordnung"] and not k.get("zurueckgenommen")
            and eigene & {os.path.normcase(b["original"]) for b in bilder}]


def enthaelt_originale(sicherungs_ordner, lauf_id):
    """Anzahl Fotos, deren ÄLTESTE Sicherung in diesem Lauf liegt (keine Einmal-Sicherung, kein früherer Lauf)."""
    alle = alle_laeufe(sicherungs_ordner)
    eigen = next((k for k, o, bilder in alle if k["id"] == lauf_id), {"ordnung": lauf_id})
    frueher = set()
    for k, o, bilder in alle:
        if (k["ordnung"], k["id"]) >= (eigen["ordnung"], lauf_id):
            continue
        frueher |= {os.path.normcase(b["original"]) for b in bilder}
    anzahl = 0
    for k, o, bilder in alle:
        if k["id"] != lauf_id:
            continue
        for b in bilder:
            if os.path.normcase(b["original"]) in frueher:
                continue
            alt = alte_sicherung_zu(b["original"], sicherungs_ordner)
            if not (alt and os.path.isfile(_lp(alt))):
                anzahl += 1
    return anzahl


def alte_sicherung_zu(original, sicherungs_ordner):
    """Pfad der Einmal-Sicherung (vor V26.11.20) zu einem Foto - gleiche Ablage wie Fotiqueta_kern.sicherungs_ziel."""
    laufwerk, rest = ntpath.splitdrive(original)
    if laufwerk.startswith(("\\\\", "//")):
        teile = ["UNC"] + [t for t in re.split(r"[\\/]+", laufwerk) if t]
    else:
        teile = [t for t in re.split(r"[\\/:]+", laufwerk) if t]
    teile += [t for t in re.split(r"[\\/]+", rest) if t and t != ".."]
    return os.path.join(sicherungs_ordner, *teile) if teile else None


def laeufe_loeschen(sicherungs_ordner, lauf_ids, endgueltig=False):
    """Ganze Läufe löschen (Papierkorb). Gibt (geloescht, fehler, papierkorb_ging_nicht) zurück."""
    ordner = [os.path.join(laeufe_basis(sicherungs_ordner), i) for i in lauf_ids if _kennung_gueltig(i)]
    ordner = [o for o in ordner if os.path.isdir(o)]
    if not ordner:
        print(_fb_text("nichts_loeschen"))
        return 0, 0, False
    # Umfang VOR dem Löschen ermitteln (Fotos und Größe je Lauf) - für die Ausgabe
    umfang = {}
    for o in ordner:
        _, bilder = lies_lauf(o)
        groesse = 0
        for b in bilder:
            try:
                groesse += os.path.getsize(_lp(os.path.join(o, b["sicherung"])))
            except OSError:
                pass
        umfang[o] = (len(bilder), groesse)
    if not endgueltig:
        if not in_papierkorb(ordner):
            rest = [o for o in ordner if os.path.exists(o)]
            ft_ausgabe.zeile(_fb_text("papierkorb_laeufe", anzahl=len(rest)), stufe="warnung")
            return len(ordner) - len(rest), 0, True
        geloescht, fehler = len(ordner), 0
    else:
        geloescht = fehler = 0
        for o in ordner:
            try:
                shutil.rmtree(_lp(o))
                geloescht += 1
            except OSError as ex:
                fehler += 1
                ft_ausgabe.zeile(_fb_text("fehler_zeile", pfad=o, fehler=ex), stufe="fehler")
    fotos = groesse = 0
    for o in ordner:
        if os.path.exists(_lp(o)):
            continue                                   # nicht gelöscht (Fehler oben gemeldet)
        n, g = umfang[o]
        fotos += n
        groesse += g
        print(_fb_text("lauf_geloescht", zeit=lauf_zeit_text(os.path.basename(o)), fotos=_fb_text("fotos", anzahl=n),
                       groesse=groesse_text(g)))
    art = _fb_text("endgueltig" if endgueltig else "papierkorb")
    rest = _fb_text("rest_laeufe", laeufe=_fb_text("laeufe", anzahl=geloescht), fotos=_fb_text("fotos", anzahl=fotos),
                    groesse=groesse_text(groesse), art=art)
    ft_ausgabe.zeile("\n" + _vorgang_zeile("loeschen", geloescht, fehler, rest), art="vorgang_ergebnis",
                     vorgang="loeschen", anzahl=geloescht, fehler=fehler, rest=rest)      # Schritt 211: Kennung
    return geloescht, fehler, False


def anzahl_text(n, einzahl, mehrzahl):
    """34527 -> '34527 Fotos', 1 -> '1 Foto' (ohne Tausenderpunkt)."""
    return f"{Z(n)} " + (einzahl if n == 1 else mehrzahl)


def groesse_text(n):
    for einheit in ("Bytes", "KB", "MB", "GB"):
        if n < 1024 or einheit == "GB":
            if einheit == "Bytes":
                return f"{Z(int(n))} {einheit}"
            ganz, komma = f"{n:.1f}".split(".")
            dezimal = ft_sprache.eintrag("allgemein", "zahl_dezimal")     # Schritt 224: Dezimalzeichen der Sprache
            return f"{Z(int(ganz))}{dezimal if isinstance(dezimal, str) else ','}{komma} {einheit}"   # 1.234,5 GB
        n /= 1024.0
    return ""


# ---------------------------------------------------------------------------------------------------------------
# Wiederherstellen
# ---------------------------------------------------------------------------------------------------------------
def _lade_protokoll(p):
    """KI-Protokoll inkl. Journal - Schritt 258: GENAU der Leser von Fotiqueta (ft_protokoll.lade_ki_protokoll), damit
    eine Liste/Zahl statt einer Tabelle, BOM, kaputte Journalzeilen oder zu tiefe Verschachtelung hier genauso
    behandelt werden (ValueError = unlesbar → Meldung, das Protokoll wird NICHT überschrieben). Vorher eigener Leser:
    eine Liste im Protokoll ergab nach dem Wiederherstellen der Fotos einen unbehandelten Absturz."""
    import ft_protokoll                                    # erst hier: foto_backups bleibt ohne ExifTool-Module ladbar
    return ft_protokoll.lade_ki_protokoll(_lp_lang(p))     # Schritt 200: lange Pfade (über 260 Zeichen)


PROTOKOLL_VERSUCHE = 3                   # Schreibversuche je KI-Protokoll (OneDrive/Virenscanner sperren Dateien kurz)
PROTOKOLL_PAUSE = 1.0                    # Sekunden zwischen den Versuchen


def _setze_ki_protokoll(aenderungen):
    """aenderungen: [(protokoll_pfad, schluessel, eintrag_oder_None)]. None = Eintrag entfernen.
    Schreibt jedes Protokoll einmal atomar und übernimmt dabei ein vorhandenes Journal.
    Gibt (Anzahl geänderter Einträge, Liste der Protokolle, die NICHT angepasst werden konnten) zurück - ein Fehler
    wird nicht verschluckt, damit ein Lauf dann nicht als "zurückgenommen" gilt (Schritt 29)."""
    nach_protokoll = {}
    for p, k, wert in aenderungen:
        # Schritt 562: die Datei kann seit dem Lauf umbenannt sein (oder nach dem Rückgängig wieder den alten Namen haben)
        # Schritt 566: liegen beide Namen nebeneinander, in beiden - sonst holte das Zusammenführen beim nächsten Lauf den Eintrag zurück
        for q in ft_zahlen.ki_dateien(os.path.dirname(p), _lp_lang) or [ft_zahlen.ki_datei(os.path.dirname(p), _lp_lang)]:
            nach_protokoll.setdefault(q, []).append((k, wert))
    je_ordner, fehlgeschlagen = {}, []                     # Ordner -> geänderte Einträge (zwei Dateien zählen einmal)
    for p, liste_ in nach_protokoll.items():
        # Schritt 200 (externe Prüfung): auch ein allein stehendes Journal (erster Lauf abgestürzt) zählt
        if not os.path.isfile(_lp_lang(p)) and not os.path.isfile(_lp_lang(p + ".journal")) \
                and all(w is None for _, w in liste_):
            continue
        for versuch in range(1, PROTOKOLL_VERSUCHE + 1):
            tmp = p + TMP_ENDUNG
            try:
                daten = _lade_protokoll(p)
                anzahl = 0
                for k, wert in liste_:
                    if wert is None:
                        if daten.pop(k, None) is not None:
                            anzahl += 1
                    elif daten.get(k) != wert:
                        daten[k] = wert
                        anzahl += 1
                with open(_lp_lang(tmp), "w", encoding="utf-8") as f:
                    json.dump(daten, f, ensure_ascii=False, indent=1)
                # Schritt 513: erst fest auf die Platte, dann ersetzen - gleich danach verschwindet das Journal, und nach einem
                # Stromausfall wäre sonst beides weg. Ein Versuch: diese Schleife wiederholt selbst
                ft_zahlen.ersetze_sicher(_lp_lang(tmp), _lp_lang(p), versuche=1)
                # Das Journal MUSS weg (Schritt 43): Es enthält den Stand NACH dem Lauf und hat beim Laden Vorrang
                # vor der JSON-Datei - bliebe es liegen, käme beim nächsten Start der alte Stand zurück. Scheitert
                # das Löschen, gilt die Anpassung als fehlgeschlagen (neuer Versuch bzw. Fehlermeldung); ein
                # späterer Versuch liest JSON + Journal erneut und setzt den gewünschten Stand wieder darüber.
                if os.path.isfile(_lp_lang(p + ".journal")):
                    os.remove(_lp_lang(p + ".journal"))
                o = os.path.normcase(os.path.dirname(p))
                je_ordner[o] = max(je_ordner.get(o, 0), anzahl)
                break
            except ValueError as e:                # Protokoll unlesbar - ein neuer Versuch hilft nicht
                if os.path.basename(p) == ft_zahlen.KI_DATEI_ALT and os.path.join(os.path.dirname(p), KI_PROTOKOLL) in nach_protokoll:
                    break                          # Schritt 566: es gilt die neue; die unlesbare alte wird nie übernommen
                ft_ausgabe.zeile(_fb_text("protokoll_fehler", pfad=p, fehler=e), stufe="fehler")
                fehlgeschlagen.append(p)
                break
            except OSError as e:
                if os.path.exists(_lp_lang(tmp)):
                    try:
                        os.remove(_lp_lang(tmp))
                    except OSError:
                        pass
                if versuch < PROTOKOLL_VERSUCHE:
                    time.sleep(PROTOKOLL_PAUSE)
                    continue
                ft_ausgabe.zeile(_fb_text("protokoll_fehler", pfad=p, fehler=e), stufe="fehler")
                fehlgeschlagen.append(p)
    return sum(je_ordner.values()), fehlgeschlagen


def _alte_protokoll_aenderungen(original):
    """Einmal-Sicherung: Einträge des Bildes in allen KI-Protokollen der Elternordner entfernen."""
    aenderungen = []
    ordner = os.path.dirname(os.path.abspath(original))
    while True:
        p = ft_zahlen.ki_datei(ordner, _lp_lang)
        if os.path.isfile(_lp_lang(p)) or os.path.isfile(_lp_lang(p + ".journal")):   # Schritt 200: auch nur ein Journal
            aenderungen.append((p, os.path.normcase(os.path.relpath(original, ordner)), None))
        eltern = os.path.dirname(ordner)
        if eltern == ordner:
            return aenderungen
        ordner = eltern


ERSETZEN_VERSUCHE = 6                   # Schritt 131: Versuche, das Foto durch die Sicherung zu ersetzen
ERSETZEN_PAUSE = 1.0                    # Sekunden vor dem 2. Versuch, danach jeweils länger (1, 2, 3 … s)


def _kopiere_zurueck(sicherung, original):
    """Schritt 131: Ist das Foto gerade gesperrt (OneDrive lädt hoch, Bildbetrachter/digiKam hat es offen – Windows:
    „Zugriff verweigert“ bzw. „wird von einem anderen Prozess verwendet“), wird das Ersetzen mehrmals mit kurzer Pause
    wiederholt, statt sofort als Fehler zu gelten (Nutzer: 4 von 114 großen Fotos in einem OneDrive-Ordner)."""
    tmp = _lp(original) + TMP_ENDUNG
    try:
        shutil.copy2(_lp(sicherung), tmp)
        if os.path.getsize(tmp) != os.path.getsize(_lp(sicherung)):
            raise OSError(_fb_text("kopie_unvollstaendig"))
        # Schritt 512: Inhalt auf die Platte, bevor er das Foto ersetzt (Stromausfall). Nach bestem Bemühen - manche
        # Netzlaufwerke können es nicht, und das Zurücknehmen geht vor
        try:
            ft_zahlen.auf_platte(tmp)
        except OSError:
            pass
        for versuch in range(1, ERSETZEN_VERSUCHE + 1):
            try:
                with ft_exiftool.schreib_sperre():          # Schritt 502: nicht, während Fotiqueta Albums schreibt
                    os.replace(tmp, _lp(original))
                break
            except PermissionError:
                if versuch == ERSETZEN_VERSUCHE:
                    raise
                time.sleep(ERSETZEN_PAUSE * versuch)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def _erkennung_neu_untersuchen(pfade):
    """Schritt 199 (Code-Prüfung): wiederhergestellte Fotos in den Gesichter- und Tier-Daten als „neu untersuchen“
    markieren - das Wiederherstellen behält das Änderungsdatum, die gespeicherten Namen passten sonst nicht mehr zur
    Datei (z. B. Tiername „Luna“ zurückgenommen, die Daten sagten weiter „Luna“). Darf das Wiederherstellen nie
    stören."""
    try:
        import ft_gesichter
        import ft_tiere
        ft_gesichter.fotos_neu_untersuchen(pfade)
        ft_gesichter.fotos_neu_untersuchen(pfade, ft_tiere.daten_ordner())
    except Exception as ex:                           # noqa: BLE001 - nur ein Hinweis
        ft_ausgabe.zeile(_fb_text("erkennung_hinweis", fehler=ex), stufe="warnung")


LETZTE_FEHLER = {"fotos": 0, "protokoll": 0, "laeufe": 0}   # Schritt 235: Fehler des letzten Vorgangs nach Art
GESTOPPT = False         # Schritt 513: der letzte Vorgang hörte auf, weil beim Warten auf Fotiqueta Albums gestoppt wurde


def wiederherstellen(eintraege, leise=False, sicherungs_ordner=None, bild_ordner=None):
    """Sicherungen über die Bilder kopieren und das KI-Protokoll passend zurücksetzen.
    Gibt (ok, fehler) zurück und schreibt einen Bericht in die Ausgabe. leise=True: nur Fehlerzeilen, keine
    Zusammenfassung (für das Zurücknehmen ganzer Läufe)."""
    global GESTOPPT
    GESTOPPT = False
    ok, fehler, aenderungen = 0, 0, []
    zurueck = []
    gesamt = len(eintraege)
    for nr, e in enumerate(eintraege, 1):
        o, s = e["original"], e["sicherung"]
        if not o:
            ft_ausgabe.zeile(_fb_text("bild", "original_unbekannt", nr=Z(nr), gesamt=Z(gesamt), pfad=s), art="bild", nr=nr,
                             gesamt=gesamt, stufe="warnung")
            fehler += 1
            continue
        if not (darf_nachsehen(o, sicherungs_ordner, bild_ordner) and os.path.isdir(_lp(os.path.dirname(o)))):
            ft_ausgabe.zeile(_fb_text("bild", "ordner_fehlt", nr=Z(nr), gesamt=Z(gesamt), pfad=o), art="bild", nr=nr,
                             gesamt=gesamt, stufe="fehler")
            fehler += 1
            continue
        try:
            _kopiere_zurueck(s, o)
            ok += 1
            zurueck.append(o)
            ki = e.get("ki")
            if ki and ki.get("protokoll"):          # Lauf-Sicherung: Eintrag von vor dem Lauf zurück
                aenderungen.append((ki["protokoll"], ki["schluessel"], ki.get("ki_vorher")))
            elif ki and ki.get("ohne_protokoll"):   # Schritt 255: Protokoll-Angabe ungültig - nur das Foto zurück
                pass
            else:                                   # Einmal-Sicherung: Stand vor dem ersten Taggen
                aenderungen += _alte_protokoll_aenderungen(o)
            if not leise:
                ft_ausgabe.zeile(_fb_text("bild", "ok", nr=Z(nr), gesamt=Z(gesamt), pfad=o), art="bild", nr=nr, gesamt=gesamt,
                                 stufe="ok")
        except OSError as ex:
            fehler += 1
            ft_ausgabe.zeile(_fb_text("bild", "fehler", nr=Z(nr), gesamt=Z(gesamt), pfad=o, fehler=ex), art="bild", nr=nr, gesamt=gesamt,
                             stufe="fehler")
        except ft_exiftool.WartenAufAlbumsGestoppt as ex:
            # Schritt 513: gestoppt (Programm wird geschlossen), während Albums schreibt - aufhören, aber für die schon
            # zurückgeholten Fotos unten das KI-Protokoll anpassen. Vorher brach alles mit einem Fehlertext ab. Der Rest
            # zählt als Fehler, damit der Lauf nicht als zurückgenommen gilt
            GESTOPPT = True
            fehler += gesamt - nr + 1
            ft_ausgabe.zeile(_fb_text("bild", "fehler", nr=Z(nr), gesamt=Z(gesamt), pfad=o, fehler=ex), art="bild", nr=nr, gesamt=gesamt,
                             stufe="fehler")
            break
    if zurueck:
        _erkennung_neu_untersuchen(zurueck)
    protokoll, protokoll_fehler = _setze_ki_protokoll(aenderungen) if aenderungen else (0, [])
    # Schritt 235 (Code-Prüfung): Fehler getrennt merken - das Abschlussfenster nannte sonst KI-Protokolle als Fotos
    global LETZTE_FEHLER
    LETZTE_FEHLER = {"fotos": fehler, "protokoll": len(protokoll_fehler), "laeufe": 0}
    if protokoll_fehler:
        # Fotos sind zurück, das KI-Protokoll nicht: als Fehler zählen, damit der Lauf NICHT als "zurückgenommen"
        # markiert wird. Ein erneutes Zurücknehmen ist gefahrlos (die Fotos werden nur noch einmal gleich kopiert).
        fehler += len(protokoll_fehler)
        ft_ausgabe.zeile(_fb_text("protokoll_nicht"), stufe="fehler")
    if leise:
        return ok, fehler
    rest = _fb_text("eintraege_angepasst", anzahl=Z(protokoll))
    ft_ausgabe.zeile("\n" + _vorgang_zeile("wiederherstellen", ok, fehler, rest), art="vorgang_ergebnis",
                     vorgang="wiederherstellen", anzahl=ok, fehler=fehler, rest=rest)
    if ok:
        print(_fb_text("tipp"))
    return ok, fehler


def markiere_zurueckgenommen(lauf_ordner):
    p = os.path.join(lauf_ordner, "lauf.json")
    kopf, _ = lies_lauf(lauf_ordner)
    if kopf.get("_unlesbar"):                         # Schritt 453: sonst überschriebe ein fast leerer Kopf alle Angaben
        raise OSError(kopf["_unlesbar"])
    kopf.pop("_ungueltig", None)
    kopf["id"] = kopf.pop("ordnung", kopf["id"])      # gespeicherte Kennung bleibt erhalten
    kopf["zurueckgenommen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(kopf, f, ensure_ascii=False, indent=1)
    # externe Prüfung 15.12.2026: kurz gesperrt (Sync/Virenscanner) -> erneut versuchen, .tmp nie liegen lassen
    ft_zahlen.ersetze_sicher(p + ".tmp", p)


def laeufe_zuruecknehmen(sicherungs_ordner, lauf_ids, bild_ordner=None):
    """Läufe exakt zurücknehmen (neuester zuerst): Bilder auf den Stand VOR dem Lauf, KI-Protokoll ebenso.
    Ein Lauf wird nur zurückgenommen, wenn kein neuerer, noch gültiger Lauf dieselben Fotos geändert hat."""
    global LETZTE_FEHLER
    gesamt_ok = gesamt_fehler = zurueck = 0
    teile = {"fotos": 0, "protokoll": 0, "laeufe": 0}
    ordnung = {k["id"]: k["ordnung"] for k, _o, _b in alle_laeufe(sicherungs_ordner)}
    for lauf_id in sorted((i for i in lauf_ids if _kennung_gueltig(i)), key=lambda i: (ordnung.get(i, i), i),
                          reverse=True):
        ordner = os.path.join(laeufe_basis(sicherungs_ordner), lauf_id)
        kopf, bilder = lies_lauf(ordner)
        if kopf.get("_unlesbar"):                     # Schritt 453: ohne Bilderliste gälte der Lauf sonst als zurückgenommen
            ft_ausgabe.zeile(_fb_text("fehler_zeile", pfad=ordner, fehler=kopf["_unlesbar"]), stufe="fehler")
            gesamt_fehler += 1
            teile["laeufe"] += 1
            continue
        if kopf.get("zurueckgenommen"):
            print(_fb_text("schon_zurueck", zeit=lauf_zeit_text(lauf_id)))
            continue
        programm = nur_dort_zuruecknehmen(kopf)
        if programm:                                  # Schritt 456: nur dort ganz zurück (auch Nextcloud/Ordner-Angaben)
            ft_ausgabe.zeile(_fb_text("nur_dort", zeit=lauf_zeit_text(lauf_id), programm=programm), stufe="fehler")
            gesamt_fehler += 1
            teile["laeufe"] += 1
            continue
        # Schritt 454: ein neuerer Lauf, der gerade nicht lesbar ist, könnte dieselben Fotos geändert haben - dann nicht
        # daran vorbei zurücknehmen (die Fotos landeten sonst am Ende auf dem falschen Stand)
        gesperrt = next(((o, k) for k, o, _b in alle_laeufe(sicherungs_ordner)
                         if k.get("_unlesbar") and k["ordnung"] > kopf["ordnung"]), None)
        if gesperrt:
            ft_ausgabe.zeile(_fb_text("fehler_zeile", pfad=gesperrt[0], fehler=gesperrt[1]["_unlesbar"]), stufe="fehler")
            gesamt_fehler += 1
            teile["laeufe"] += 1
            continue
        spaeter = spaetere_laeufe_mit_denselben_fotos(sicherungs_ordner, lauf_id)
        if spaeter:
            ft_ausgabe.zeile(_fb_text("neuere", zeit=lauf_zeit_text(lauf_id),
                                      liste=", ".join(lauf_zeit_text(s) for s in spaeter)), stufe="fehler")
            gesamt_fehler += 1
            teile["laeufe"] += 1
            continue
        print(_fb_text("lauf_start", zeit=lauf_zeit_text(lauf_id), anzahl=len(bilder)))
        eintraege, fehlend, ohne, weg = [], 0, 0, {}
        # Schritt 255: ungültige Einträge melden, aber nicht als Fehler zählen - sie lassen sich nie wiederherstellen,
        # der Lauf bliebe sonst für immer offen und sperrte alle älteren Läufe derselben Fotos
        if kopf.get("_ungueltig"):
            ft_ausgabe.zeile(_fb_text("ungueltig", anzahl=kopf["_ungueltig"]), stufe="warnung")
        for b in bilder:
            # Schritt 515 (Code-Prüfung 514, F1): die Sicherung dieses Fotos wurde gelöscht - es lässt sich nie mehr
            # zurücksetzen. Melden, aber nicht als Fehler zählen (wie ungültige Einträge, Schritt 255): sonst bliebe der
            # Lauf für immer offen und sperrte alle älteren Läufe derselben Fotos. Zuerst geprüft - ohne Sicherung ist es
            # gleich, ob das Foto noch an seinem Ort liegt
            if sicherung_geloescht(ordner, b, weg):
                ft_ausgabe.zeile(_fb_text("sicherung_weg", pfad=b["original"]), stufe="warnung")
                ohne += 1
                continue
            if not (darf_nachsehen(b["original"], sicherungs_ordner, bild_ordner) and os.path.isfile(_lp(b["original"]))):
                ft_ausgabe.zeile(_fb_text("nicht_am_ort", pfad=b["original"]), stufe="warnung")
                fehlend += 1
                continue
            eintraege.append({"original": b["original"], "sicherung": os.path.join(ordner, b["sicherung"]), "ki": b})
        LETZTE_FEHLER = {"fotos": 0, "protokoll": 0, "laeufe": 0}
        ok, fehler = wiederherstellen(eintraege, leise=True, sicherungs_ordner=sicherungs_ordner, bild_ordner=bild_ordner)
        teile["fotos"] += LETZTE_FEHLER["fotos"] + fehlend
        teile["protokoll"] += LETZTE_FEHLER["protokoll"]
        fehler += fehlend                         # Schritt 43: übersprungene Fotos zählen für die Markierung mit
        gesamt_ok += ok
        gesamt_fehler += fehler
        ft_ausgabe.zeile(_fb_text("zurueckgesetzt", anzahl=ok) + (_fb_text("ohne_sicherung", anzahl=Z(ohne)) if ohne else "")
                         + (_fb_text("fehler_anzahl", anzahl=Z(fehler)) if fehler else ""),
                         stufe="warnung" if fehler or ohne else None)
        # Nur vollständig zurückgenommene Läufe markieren - sonst gälten übersprungene Fotos als zurückgesetzt
        # und ältere Läufe derselben Fotos würden freigegeben.
        if not fehler:
            try:
                markiere_zurueckgenommen(ordner)
                zurueck += 1
            except OSError as ex:            # externe Prüfung 15.12.2026: nicht alle weiteren Läufe abbrechen
                ft_ausgabe.zeile(_fb_text("fehler_zeile", pfad=os.path.join(ordner, "lauf.json"), fehler=ex), stufe="fehler")
                gesamt_fehler += 1
                teile["laeufe"] += 1
        if GESTOPPT:                              # Schritt 513: die übrigen Läufe nicht mehr anfangen
            break
    LETZTE_FEHLER = teile
    rest = _fb_text("laeufe_zurueck", anzahl=Z(zurueck))
    ft_ausgabe.zeile("\n" + _vorgang_zeile("wiederherstellen", gesamt_ok, gesamt_fehler, rest),
                     art="vorgang_ergebnis", vorgang="wiederherstellen", anzahl=gesamt_ok, fehler=gesamt_fehler,
                     rest=rest)
    if gesamt_ok:
        print(_fb_text("tipp_laeufe"))
    return gesamt_ok, gesamt_fehler, zurueck




# ---------------------------------------------------------------------------------------------------------------
# Löschen
# ---------------------------------------------------------------------------------------------------------------
def in_papierkorb(pfade):
    """Verschiebt Dateien in den Windows-Papierkorb. True bei Erfolg. Nur Windows."""
    if os.name != "nt" or not pfade:
        return False

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", ctypes.c_void_p), ("wFunc", ctypes.c_uint), ("pFrom", ctypes.c_wchar_p),
                    ("pTo", ctypes.c_wchar_p), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", ctypes.c_int),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", ctypes.c_wchar_p)]
    # Schritt 321 (Code-Prüfung): FOF_WANTNUKEWARNING - ohne löschte Windows auf Laufwerken ohne Papierkorb (z. B.
    # Netzwerkfreigabe) still endgültig und meldete Erfolg; die versprochene Rückfrage („Papierkorb geht nicht -
    # endgültig löschen?“) kam nie. Jetzt fragt Windows; Nein = abgebrochen -> papierkorb_ging_nicht wie gedacht
    FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI, FOF_WANTNUKEWARNING = \
        3, 0x4, 0x10, 0x40, 0x400, 0x4000
    op = SHFILEOPSTRUCTW(None, FO_DELETE, "\0".join(os.path.abspath(p) for p in pfade) + "\0\0", None,
                         FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI | FOF_WANTNUKEWARNING,
                         0, None, None)
    ergebnis = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    return ergebnis == 0 and not op.fAnyOperationsAborted and not any(os.path.exists(_lp(p)) for p in pfade)


def entferne_leere_ordner(start, grenze):
    """Leere Ordner von start aufwärts bis (ausschließlich) grenze entfernen."""
    if not grenze:
        return
    ordner = os.path.abspath(start)
    while liegt_unter(ordner, grenze) and os.path.normcase(ordner) != os.path.normcase(os.path.abspath(grenze)):
        try:
            os.rmdir(_lp(ordner))                # klappt nur, wenn leer
        except OSError:
            return
        ordner = os.path.dirname(ordner)


def loeschen(eintraege, sicherungs_ordner, endgueltig=False, block=200):
    """
    Sicherungen löschen. endgueltig=False: Papierkorb (Wiederherstellen über den Papierkorb möglich).
    Gibt (geloescht, fehler, papierkorb_ging_nicht) zurück. Klappt der Papierkorb nicht (z. B. Netzlaufwerk),
    wird NICHTS endgültig gelöscht und papierkorb_ging_nicht=True - die Oberfläche fragt dann nach.
    """
    pfade = [e["sicherung"] for e in eintraege if os.path.isfile(_lp(e["sicherung"]))]
    groessen = {}
    for p in pfade:
        try:
            groessen[p] = os.path.getsize(_lp(p))
        except OSError:
            groessen[p] = 0
    geloescht = fehler = 0
    gesamt = len(pfade)
    for i in range(0, gesamt, block):
        teil = pfade[i:i + block]
        if not endgueltig:
            if not in_papierkorb(teil):
                rest = [p for p in teil if os.path.exists(_lp(p))]
                geloescht += len(teil) - len(rest)
                ft_ausgabe.zeile(_fb_text("papierkorb_dateien", anzahl=len(rest)), stufe="warnung")
                return geloescht, fehler, True
            geloescht += len(teil)
        else:
            for p in teil:
                try:
                    os.remove(_lp(p))
                    geloescht += 1
                except OSError as ex:
                    fehler += 1
                    ft_ausgabe.zeile(_fb_text("fehler_zeile", pfad=p, fehler=ex), stufe="fehler")
        ft_ausgabe.zeile(_fb_text("bild", "geloescht", nr=Z(min(i + block, gesamt)), gesamt=Z(gesamt)), art="bild",
                         nr=min(i + block, gesamt), gesamt=gesamt)
    for ordner in sorted({os.path.dirname(p) for p in pfade}, key=len, reverse=True):
        entferne_leere_ordner(ordner, sicherungs_ordner)
    art = _fb_text("endgueltig" if endgueltig else "papierkorb")
    frei = sum(g for p, g in groessen.items() if not os.path.exists(_lp(p)))
    rest = _fb_text("rest_sicherungen", sicherungen=_fb_text("sicherungen", anzahl=geloescht),
                    groesse=groesse_text(frei), art=art)
    ft_ausgabe.zeile("\n" + _vorgang_zeile("loeschen", geloescht, fehler, rest), art="vorgang_ergebnis",
                     vorgang="loeschen", anzahl=geloescht, fehler=fehler, rest=rest)
    return geloescht, fehler, False
