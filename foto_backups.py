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
import ft_sicherung
Z = ft_zahlen.zahl          # Tausenderpunkt in der Ausgabe (Schritt 66) - kurzer Name für die vielen Meldungen

ENDUNG_ORIGINAL = "_original"
TMP_ENDUNG = ".fotiqueta_tmp"
KI_PROTOKOLL = "Fotiqueta_KI_Tags.json"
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


def _eintrag(sicherung, original, lauf=ALTE_SICHERUNG, ki=None):
    try:
        st = os.stat(_lp(sicherung))
        groesse, zeit = st.st_size, datetime.fromtimestamp(st.st_mtime)
    except OSError:
        groesse, zeit = 0, None
    if original is None:
        status = STATUS_UNBEKANNT
    else:
        status = STATUS_DA if os.path.isfile(_lp(original)) else STATUS_FEHLT
    return {"sicherung": sicherung, "original": original, "groesse": groesse, "zeit": zeit, "status": status,
            "lauf": lauf, "ki": ki}


def laeufe_basis(sicherungs_ordner):
    return os.path.join(sicherungs_ordner, LAEUFE_ORDNER)


def lies_lauf(lauf_ordner):
    """Kopf und Bild-Einträge eines Laufs. Verworfene Bilder (Schreiben gescheitert) fallen heraus."""
    kopf = {}
    try:
        with open(os.path.join(lauf_ordner, "lauf.json"), encoding="utf-8") as f:
            kopf = json.load(f)
    except (OSError, ValueError):
        pass
    bilder = {}
    try:
        with open(os.path.join(lauf_ordner, "lauf.jsonl"), encoding="utf-8") as f:
            for zeile in f:
                zeile = zeile.strip()
                if not zeile:
                    continue
                try:
                    d = json.loads(zeile)
                except ValueError:
                    continue                      # abgebrochene letzte Zeile
                k = os.path.normcase(d.get("original", ""))
                if d.get("verworfen"):
                    bilder.pop(k, None)
                elif d.get("original") and d.get("sicherung"):
                    bilder[k] = d
    except OSError:
        pass
    kopf.setdefault("id", os.path.basename(lauf_ordner))
    return kopf, list(bilder.values())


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
                if passt(o):
                    ergebnis.append(_eintrag(s, o))
        for kopf, lauf_ordner, bilder in alle_laeufe(sicherungs_ordner):  # Sicherungen je Lauf
            for b in bilder:
                if passt(b["original"]):
                    ergebnis.append(_eintrag(os.path.join(lauf_ordner, b["sicherung"]), b["original"],
                                             lauf=kopf["id"], ki=b))
    elif bild_ordner and os.path.isdir(bild_ordner):
        for wurzel, _ordner, dateien in _walk(bild_ordner):
            for d in dateien:
                if d.lower().endswith(ENDUNG_ORIGINAL) and len(d) > len(ENDUNG_ORIGINAL):
                    s = os.path.join(wurzel, d)
                    ergebnis.append(_eintrag(s, s[:-len(ENDUNG_ORIGINAL)], lauf=NEBEN_DEM_BILD))
    ergebnis.sort(key=lambda e: (os.path.normcase(e["original"] or e["sicherung"]),
                                 "" if e["lauf"] == ALTE_SICHERUNG else e["lauf"]))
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
    return ergebnis


def laeufe(sicherungs_ordner, bild_ordner=None, nur_bilderordner=True):
    """Übersicht der Läufe für die Oberfläche, neuester zuerst."""
    alle = alle_laeufe(sicherungs_ordner)
    ergebnis = []
    for kopf, ordner, bilder in alle:
        if nur_bilderordner and bild_ordner and not any(liegt_unter(b["original"], bild_ordner) for b in bilder):
            continue
        groesse = 0
        for b in bilder:
            try:
                groesse += os.path.getsize(_lp(os.path.join(ordner, b["sicherung"])))
            except OSError:
                pass
        fehlen = sum(1 for b in bilder if not os.path.isfile(_lp(b["original"])))
        ergebnis.append({"id": kopf["id"], "ordner": ordner, "kopf": kopf, "bilder": bilder, "art": lauf_art(kopf),
                         "anzahl": len(bilder), "groesse": groesse, "fehlen": fehlen,
                         "zurueckgenommen": kopf.get("zurueckgenommen"),
                         "laeuft": kopf.get("ende") is None and not kopf.get("zurueckgenommen")})
    ergebnis.sort(key=lambda l: l["id"], reverse=True)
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


def lauf_zeit_text(lauf_id):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)_(\d\d)-(\d\d)-(\d\d)", lauf_id or "")
    return f"{m.group(3)}.{m.group(2)}.{m.group(1)} {m.group(4)}:{m.group(5)}" if m else (lauf_id or "")


def spaetere_laeufe_mit_denselben_fotos(sicherungs_ordner, lauf_id):
    """Neuere, NICHT zurückgenommene Läufe, die Fotos dieses Laufs erneut geändert haben."""
    alle = alle_laeufe(sicherungs_ordner)
    eigene = next((set(os.path.normcase(b["original"]) for b in bilder) for k, o, bilder in alle if k["id"] == lauf_id),
                  set())
    return [k["id"] for k, o, bilder in alle
            if k["id"] > lauf_id and not k.get("zurueckgenommen")
            and eigene & {os.path.normcase(b["original"]) for b in bilder}]


def enthaelt_originale(sicherungs_ordner, lauf_id):
    """Anzahl Fotos, deren ÄLTESTE Sicherung in diesem Lauf liegt (keine Einmal-Sicherung, kein früherer Lauf)."""
    alle = alle_laeufe(sicherungs_ordner)
    frueher = set()
    for k, o, bilder in alle:
        if k["id"] >= lauf_id:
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
    ordner = [os.path.join(laeufe_basis(sicherungs_ordner), i) for i in lauf_ids]
    ordner = [o for o in ordner if os.path.isdir(o)]
    if not ordner:
        print("Nichts zu löschen.")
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
            print(f"[Hinweis] Papierkorb nicht möglich für {Z(len(rest))} Lauf/Läufe - nichts endgültig gelöscht.")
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
                print(f"[Fehler] {o}: {ex}")
    fotos = groesse = 0
    for o in ordner:
        if os.path.exists(_lp(o)):
            continue                                   # nicht gelöscht (Fehler oben gemeldet)
        n, g = umfang[o]
        fotos += n
        groesse += g
        print(f"   Lauf {lauf_zeit_text(os.path.basename(o))} gelöscht mit {anzahl_text(n, 'Foto', 'Fotos')} "
              f"({groesse_text(g)})")
    art = "endgültig gelöscht" if endgueltig else "in den Papierkorb verschoben"
    print(f"\nGelöscht: {Z(geloescht)} | Fehler: {Z(fehler)} | {anzahl_text(geloescht, 'Lauf', 'Läufe')} mit zusammen "
          f"{anzahl_text(fotos, 'Foto', 'Fotos')} ({groesse_text(groesse)}) {art}")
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
            return f"{Z(int(ganz))},{komma} {einheit}"          # 1.234,5 GB
        n /= 1024.0
    return ""


# ---------------------------------------------------------------------------------------------------------------
# Wiederherstellen
# ---------------------------------------------------------------------------------------------------------------
def _lade_protokoll(p):
    """KI-Protokoll inkl. Journal (wie Fotiqueta es lädt)."""
    daten = {}
    if os.path.isfile(_lp_lang(p)):                         # Schritt 200: lange Pfade (über 260 Zeichen)
        with open(_lp_lang(p), encoding="utf-8") as f:
            daten = json.load(f)
    if os.path.isfile(_lp_lang(p + ".journal")):
        with open(_lp_lang(p + ".journal"), encoding="utf-8") as f:
            for zeile in f:
                try:
                    e = json.loads(zeile)
                    daten[e["k"]] = e["e"]
                except (ValueError, KeyError, TypeError):
                    continue
    return daten


PROTOKOLL_VERSUCHE = 3                   # Schreibversuche je KI-Protokoll (OneDrive/Virenscanner sperren Dateien kurz)
PROTOKOLL_PAUSE = 1.0                    # Sekunden zwischen den Versuchen


def _setze_ki_protokoll(aenderungen):
    """aenderungen: [(protokoll_pfad, schluessel, eintrag_oder_None)]. None = Eintrag entfernen.
    Schreibt jedes Protokoll einmal atomar und übernimmt dabei ein vorhandenes Journal.
    Gibt (Anzahl geänderter Einträge, Liste der Protokolle, die NICHT angepasst werden konnten) zurück - ein Fehler
    wird nicht verschluckt, damit ein Lauf dann nicht als "zurückgenommen" gilt (Schritt 29)."""
    nach_protokoll = {}
    for p, k, wert in aenderungen:
        nach_protokoll.setdefault(p, []).append((k, wert))
    geaendert, fehlgeschlagen = 0, []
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
                os.replace(_lp_lang(tmp), _lp_lang(p))
                # Das Journal MUSS weg (Schritt 43): Es enthält den Stand NACH dem Lauf und hat beim Laden Vorrang
                # vor der JSON-Datei - bliebe es liegen, käme beim nächsten Start der alte Stand zurück. Scheitert
                # das Löschen, gilt die Anpassung als fehlgeschlagen (neuer Versuch bzw. Fehlermeldung); ein
                # späterer Versuch liest JSON + Journal erneut und setzt den gewünschten Stand wieder darüber.
                if os.path.isfile(_lp_lang(p + ".journal")):
                    os.remove(_lp_lang(p + ".journal"))
                geaendert += anzahl
                break
            except ValueError as e:                # Protokoll unlesbar - ein neuer Versuch hilft nicht
                print(f"[Fehler] KI-Protokoll {p} konnte nicht angepasst werden ({e}).")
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
                print(f"[Fehler] KI-Protokoll {p} konnte nicht angepasst werden ({e}).")
                fehlgeschlagen.append(p)
    return geaendert, fehlgeschlagen


def _alte_protokoll_aenderungen(original):
    """Einmal-Sicherung: Einträge des Bildes in allen KI-Protokollen der Elternordner entfernen."""
    aenderungen = []
    ordner = os.path.dirname(os.path.abspath(original))
    while True:
        p = os.path.join(ordner, KI_PROTOKOLL)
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
            raise OSError("Kopie unvollständig")
        for versuch in range(1, ERSETZEN_VERSUCHE + 1):
            try:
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
        print(f"[Hinweis] Gesichter-/Tier-Daten nicht angepasst ({ex}) - ggf. dort neu suchen.")


def wiederherstellen(eintraege, leise=False):
    """Sicherungen über die Bilder kopieren und das KI-Protokoll passend zurücksetzen.
    Gibt (ok, fehler) zurück und schreibt einen Bericht in die Ausgabe. leise=True: nur Fehlerzeilen, keine
    Zusammenfassung (für das Zurücknehmen ganzer Läufe)."""
    ok, fehler, aenderungen = 0, 0, []
    zurueck = []
    gesamt = len(eintraege)
    for nr, e in enumerate(eintraege, 1):
        o, s = e["original"], e["sicherung"]
        if not o:
            print(f"[{Z(nr)}/{Z(gesamt)}] [Übersprungen] {s}: Original unbekannt")
            fehler += 1
            continue
        if not os.path.isdir(_lp(os.path.dirname(o))):
            print(f"[{Z(nr)}/{Z(gesamt)}] [Fehler] {o}: Ordner existiert nicht mehr")
            fehler += 1
            continue
        try:
            _kopiere_zurueck(s, o)
            ok += 1
            zurueck.append(o)
            ki = e.get("ki")
            if ki and ki.get("protokoll"):          # Lauf-Sicherung: Eintrag von vor dem Lauf zurück
                aenderungen.append((ki["protokoll"], ki["schluessel"], ki.get("ki_vorher")))
            else:                                   # Einmal-Sicherung: Stand vor dem ersten Taggen
                aenderungen += _alte_protokoll_aenderungen(o)
            if not leise:
                print(f"[{Z(nr)}/{Z(gesamt)}] [Wiederhergestellt] {o}")
        except OSError as ex:
            fehler += 1
            print(f"[{Z(nr)}/{Z(gesamt)}] [Fehler] {o}: {ex}")
    if zurueck:
        _erkennung_neu_untersuchen(zurueck)
    protokoll, protokoll_fehler = _setze_ki_protokoll(aenderungen) if aenderungen else (0, [])
    if protokoll_fehler:
        # Fotos sind zurück, das KI-Protokoll nicht: als Fehler zählen, damit der Lauf NICHT als "zurückgenommen"
        # markiert wird. Ein erneutes Zurücknehmen ist gefahrlos (die Fotos werden nur noch einmal gleich kopiert).
        fehler += len(protokoll_fehler)
        print("[Fehler] Die Fotos sind wiederhergestellt, aber das KI-Protokoll nicht - bitte Wiederherstellen "
              "wiederholen (z. B. wenn OneDrive die Datei gerade synchronisiert).")
    if leise:
        return ok, fehler
    print(f"\nWiederhergestellt: {Z(ok)} | Fehler: {Z(fehler)} | KI-Protokoll-Einträge angepasst: {Z(protokoll)}")
    if ok:
        print("Tipp: In digiKam die Metadaten dieser Bilder neu einlesen. Die Sicherungen bleiben erhalten.")
    return ok, fehler


def markiere_zurueckgenommen(lauf_ordner):
    p = os.path.join(lauf_ordner, "lauf.json")
    kopf, _ = lies_lauf(lauf_ordner)
    kopf["zurueckgenommen"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(kopf, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def laeufe_zuruecknehmen(sicherungs_ordner, lauf_ids):
    """Läufe exakt zurücknehmen (neuester zuerst): Bilder auf den Stand VOR dem Lauf, KI-Protokoll ebenso.
    Ein Lauf wird nur zurückgenommen, wenn kein neuerer, noch gültiger Lauf dieselben Fotos geändert hat."""
    gesamt_ok = gesamt_fehler = zurueck = 0
    for lauf_id in sorted(lauf_ids, reverse=True):
        ordner = os.path.join(laeufe_basis(sicherungs_ordner), lauf_id)
        kopf, bilder = lies_lauf(ordner)
        if kopf.get("zurueckgenommen"):
            print(f"Lauf {lauf_zeit_text(lauf_id)}: wurde schon zurückgenommen - übersprungen.")
            continue
        spaeter = spaetere_laeufe_mit_denselben_fotos(sicherungs_ordner, lauf_id)
        if spaeter:
            print(f"[Fehler] Lauf {lauf_zeit_text(lauf_id)}: Neuere Läufe haben dieselben Fotos geändert - bitte "
                  f"zuerst diese zurücknehmen: {', '.join(lauf_zeit_text(s) for s in spaeter)}")
            gesamt_fehler += 1
            continue
        print(f"Lauf {lauf_zeit_text(lauf_id)} ({Z(len(bilder))} Fotos) wird zurückgenommen ...")
        eintraege, fehlend = [], 0
        for b in bilder:
            if not os.path.isfile(_lp(b["original"])):
                print(f"   [Übersprungen] {b['original']}: Foto nicht mehr an diesem Ort")
                fehlend += 1
                continue
            eintraege.append({"original": b["original"], "sicherung": os.path.join(ordner, b["sicherung"]), "ki": b})
        ok, fehler = wiederherstellen(eintraege, leise=True)
        fehler += fehlend                         # Schritt 43: übersprungene Fotos zählen für die Markierung mit
        gesamt_ok += ok
        gesamt_fehler += fehler
        print(f"   {Z(ok)} Foto(s) zurückgesetzt" + (f", {Z(fehler)} Fehler" if fehler else ""))
        # Nur vollständig zurückgenommene Läufe markieren - sonst gälten übersprungene Fotos als zurückgesetzt
        # und ältere Läufe derselben Fotos würden freigegeben.
        if not fehler:
            markiere_zurueckgenommen(ordner)
            zurueck += 1
    print(f"\nWiederhergestellt: {Z(gesamt_ok)} | Fehler: {Z(gesamt_fehler)} | Läufe zurückgenommen: {Z(zurueck)}")
    if gesamt_ok:
        print("Tipp: In digiKam die Metadaten dieser Bilder neu einlesen. Die Lauf-Sicherungen bleiben erhalten.")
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
    FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI = 3, 0x4, 0x10, 0x40, 0x400
    op = SHFILEOPSTRUCTW(None, FO_DELETE, "\0".join(os.path.abspath(p) for p in pfade) + "\0\0", None,
                         FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI, 0, None, None)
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
                print(f"[Hinweis] Papierkorb nicht möglich für {Z(len(rest))} Datei(en) - nichts endgültig gelöscht.")
                return geloescht, fehler, True
            geloescht += len(teil)
        else:
            for p in teil:
                try:
                    os.remove(_lp(p))
                    geloescht += 1
                except OSError as ex:
                    fehler += 1
                    print(f"[Fehler] {p}: {ex}")
        print(f"[{Z(min(i + block, gesamt))}/{Z(gesamt)}] Sicherungen gelöscht")
    for ordner in sorted({os.path.dirname(p) for p in pfade}, key=len, reverse=True):
        entferne_leere_ordner(ordner, sicherungs_ordner)
    art = "endgültig gelöscht" if endgueltig else "in den Papierkorb verschoben"
    frei = sum(g for p, g in groessen.items() if not os.path.exists(_lp(p)))
    print(f"\nGelöscht: {Z(geloescht)} | Fehler: {Z(fehler)} | "
          f"{anzahl_text(geloescht, 'Foto-Sicherung', 'Foto-Sicherungen')} ({groesse_text(frei)}) {art}")
    return geloescht, fehler, False
