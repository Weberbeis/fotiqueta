"""Fotiqueta: KI-Protokoll (welche Tags hat die KI gesetzt?), Journal, alte CSV-Berichte.

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import os
import ft_sprache                      # Schritt 227: Meldungen aus sprachen\<kürzel>\
import ft_ausgabe                     # Schritt 228: Hinweise mit Kennung (Farbe) statt Wort-Erkennung
import re
import csv
import glob
import json
import time
from collections import defaultdict
from datetime import datetime
import ft_einstellungen as E
import ft_exiftool
import ft_zahlen
import ft_tags
import ft_ordnerangaben               # Schritt 425: ordner_angaben_nachgetragen


# ----------------------------------------------------------------------------
# KI-Protokoll (welche Tags hat die KI gesetzt?)
# ----------------------------------------------------------------------------
def _mt_text(*pfad, **werte):
    """Schritt 227 (Regel 8): Fehler- und Hinweismeldungen (sprachen\\<sprache>\\meldungen.json)."""
    return ft_sprache.text("meldungen", *pfad, **werte)


def protokoll_schluessel(pfad):
    return os.path.normcase(os.path.relpath(os.path.normpath(pfad), E.BILD_ORDNER))


def journal_pfad(pfad):
    return pfad + ".journal"


_VERWORFEN = {}       # Schritt 259: Protokolle, deren Journal beschädigte (nicht nur abgebrochene) Zeilen hatte


def lade_ki_protokoll(pfad):
    """Lädt das Protokoll und spielt das Journal (Änderungen seit der letzten Zusammenführung) darüber ab."""
    daten = {}
    _VERWORFEN.pop(os.path.normcase(os.path.abspath(pfad)), None)
    if os.path.exists(pfad):
        # Schritt 258: „utf-8-sig“ liest auch eine Datei, die ein Editor mit BOM gespeichert hat; eine zu tief
        # verschachtelte Datei (RecursionError) gilt wie jede andere unlesbare Datei als ValueError - alle Aufrufer
        # (Lauf, Rückgängig, Tag-Editor, Gesichter, Ordner bereinigen) fangen genau das ab.
        try:
            with open(pfad, encoding="utf-8-sig") as f:
                daten = json.load(f)
        except RecursionError:
            raise ValueError(_mt_text("protokoll", "keine_tabelle")) from None
        # Schritt 257: eine Datei mit anderem Inhalt (Liste, Zahl …) nicht still als leer nehmen - das nächste
        # Zusammenführen würde sie sonst überschreiben. Der Lauf bricht mit dieser Meldung ab (Kern „protokoll_kaputt“).
        # Schritt 259 (Code-Prüfung): auch „lesbar, aber zu tief“ - json.dump bräche sonst erst beim Speichern ab
        if not isinstance(daten, dict) or ft_zahlen.zu_tief(daten):
            raise ValueError(_mt_text("protokoll", "keine_tabelle"))
    if os.path.exists(journal_pfad(pfad)):
        # Schritt 258: binär lesen und jede Zeile streng dekodieren - eine kaputte Zeile fällt ganz weg, statt mit
        # Ersatzzeichen (U+FFFD) im Schlüssel einen falschen Eintrag anzulegen.
        with open(journal_pfad(pfad), "rb") as f:
            for roh in f:
                try:
                    zeile = roh.decode("utf-8-sig").strip()
                except UnicodeDecodeError:
                    _VERWORFEN[os.path.normcase(os.path.abspath(pfad))] = True
                    continue
                if not zeile:
                    continue
                try:
                    eintrag = json.loads(zeile)
                    # Schritt 257: nur Text-Schlüssel; Schritt 259: nicht zu tief verschachtelt
                    if isinstance(eintrag["k"], str) and eintrag["k"] and not ft_zahlen.zu_tief(eintrag["e"]):
                        daten[eintrag["k"]] = eintrag["e"]
                # Schritt 259: ValueError statt nur JSONDecodeError - eine Zahl mit über 4.300 Ziffern (int-Grenze)
                # machte sonst das ganze Protokoll unlesbar statt nur diese Zeile
                except (ValueError, KeyError, TypeError, RecursionError):
                    continue  # unvollständige letzte Zeile nach einem Abbruch: ExifTool lief dafür nie
    return daten


def speichere_ki_protokoll(daten, pfad):
    """Atomar speichern: bei Abbruch bleibt immer eine gültige Datei zurück."""
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    ft_zahlen.ersetze_sicher(tmp, pfad)       # Schritt 268: OneDrive hält kurz fest


def kompaktiere_ki_protokoll(daten, pfad):
    """Schreibt das komplette Protokoll und räumt das Journal weg (nochmaliges Abspielen wäre harmlos)."""
    speichere_ki_protokoll(daten, pfad)
    try:
        # Schritt 259 (Code-Prüfung): hatte das Journal beschädigte Zeilen (kaputtes UTF-8), bleibt es als
        # „….journal.defekt“ liegen, statt mit diesen Einträgen still zu verschwinden
        if _VERWORFEN.pop(os.path.normcase(os.path.abspath(pfad)), None):
            os.replace(journal_pfad(pfad), journal_pfad(pfad) + ".defekt")
        else:
            # externe Prüfung 15.12.2026: kurz gesperrt (Sync/Virenscanner) -> erneut; bleibt es liegen, wird es beim
            # nächsten Laden nur noch einmal (harmlos) abgespielt
            for versuch in range(ft_zahlen.ERSETZEN_VERSUCHE):
                try:
                    os.remove(journal_pfad(pfad))
                    break
                except PermissionError:
                    if versuch == ft_zahlen.ERSETZEN_VERSUCHE - 1:
                        break
                    time.sleep(ft_zahlen.ERSETZEN_PAUSE)
    except FileNotFoundError:
        pass


def merke_ki_eintrag(kontext, schluessel, eintrag, versuche=3):
    """
    Hängt einen Eintrag ans Journal an (klein und sofort auf der Platte) und merkt ihn danach im Speicher.
    Bei Dateifehlern (z. B. OneDrive hält die Datei kurz gesperrt) wird mehrmals kurz wiederholt, danach
    wird der OSError weitergegeben - der Speicher bleibt dann unverändert.
    Die führende Leerzeile trennt eine eventuell abgebrochene Zeile eines früheren Versuchs sauber ab
    (leere Zeilen und kaputte Zeilen werden beim Laden ignoriert).
    """
    zeile = "\n" + json.dumps({"k": schluessel, "e": eintrag}, ensure_ascii=False) + "\n"
    letzter_fehler = None
    for versuch in range(versuche):
        try:
            with open(journal_pfad(kontext["protokoll_pfad"]), "a", encoding="utf-8") as f:
                f.write(zeile)
                f.flush()
                os.fsync(f.fileno())
            kontext["protokoll"][schluessel] = eintrag
            return
        except OSError as e:
            letzter_fehler = e
            time.sleep(0.3 * (versuch + 1))
    raise letzter_fehler


def protokoll_listen(eintrag):
    """(subject, tagslist) eines Protokolleintrags - immer Listen, auch bei null, fehlenden Feldern oder Unsinn."""
    if not isinstance(eintrag, dict):
        return [], []
    return ([str(t) for t in (eintrag.get("subject") or [])],
            [str(t) for t in (eintrag.get("tagslist") or [])])


def hole_alte_ki(kontext, schluessel, meta=None):
    """
    Bisherige KI-Tags eines Bildes. Leer, wenn nicht ersetzt wird.
    1. Protokolleintrag vorhanden: genau dieser.
    2. Sonst: aus alten CSVs rekonstruiert, dazu (wenn meta übergeben) alles unter dem KI-Eltern-Tag in der
       digiKam-TagsList - dieser Eltern-Tag gehört ausschließlich dem Skript (z. B. nach Verlust der Protokolldatei).
    Alle Stellen (Ortstags behalten, Tag-Planung) rufen DIESE Funktion auf und arbeiten so mit denselben Daten.
    """
    if not E.KI_TAGS_ERSETZEN:
        return {"subject": [], "tagslist": []}
    eintrag = kontext["protokoll"].get(schluessel)
    if eintrag is not None:
        subject, tagslist = protokoll_listen(eintrag)
        return {"subject": subject, "tagslist": tagslist}
    subject = [str(t) for t in (kontext["alt_csv"].get(schluessel) or [])]
    tagslist = []
    if meta is not None and E.DIGIKAM_KI_ELTERNTAG:
        ki_pfade = [p for p in ft_tags.als_liste(meta.get("TagsList")) if p.startswith(E.DIGIKAM_KI_ELTERNTAG + "/")]
        if ki_pfade:
            subject = ft_tags.vereinige_liste(subject, [p.split("/")[-1].strip() for p in ki_pfade])
            tagslist = list(ki_pfade)
    if not subject and meta is not None and marker_ohne_protokoll(meta, kontext):
        # Schritt 70: Kopie eines Ordners - Fotiqueta hat das Foto schon bearbeitet (Marker), aber hier gibt es
        # weder Protokoll noch alte CSV: die vorhandenen Sach-Tags stammen dann (fast sicher) von einer früheren KI.
        subject = ft_tags.extrahiere_vorhandene_tags(meta, nur_sach_tags=True)
        klein = {t.lower() for t in subject}
        tagslist = [p for p in ft_tags.als_liste(meta.get("TagsList")) if p.split("/")[-1].strip().lower() in klein]
    return {"subject": subject, "tagslist": tagslist}


def marker_ohne_protokoll(meta, kontext):
    """Schritt 70: True, wenn das Foto Fotiqueta-Marker trägt, der Ordner KEINE Vorgeschichte hat (weder
    Protokoll noch alte Berichte - typisch für eine Kopie) und MARKER_OHNE_PROTOKOLL_ALS_KI gilt. Fehlt nur die
    Protokolldatei, die Berichte sind aber da, entscheiden wie bisher die Berichte (eigene Inhalte bleiben geschützt)."""
    return bool(E.MARKER_OHNE_PROTOKOLL_ALS_KI and kontext.get("ohne_vorgeschichte")
                and any(E.MARKER in str(x) for x in ft_tags.als_liste(meta.get("HistorySoftwareAgent"))))


FESTE_HINWEIS = "Feste Tags aus Ordner-Angaben: "        # Schritt 114/117: so steht es in der CSV-Spalte „Hinweis“


def alte_feste(kontext, schluessel):
    """Schritt 117: feste Tags aus Ordner-Angaben, die ein früherer Lauf in dieses Foto geschrieben hat -
    (subject, tagslist). Aus dem Protokoll (Felder „feste“/„feste_tl“), sonst aus früheren CSV-Berichten (Läufe vor
    Schritt 117 haben sie nur dort als Hinweis vermerkt). Unabhängig von „Frühere KI-Tags ersetzen“."""
    eintrag = kontext["protokoll"].get(schluessel)
    if isinstance(eintrag, dict) and "feste" in eintrag:
        return ([str(t) for t in (eintrag.get("feste") or [])], [str(t) for t in (eintrag.get("feste_tl") or [])])
    return list(kontext.get("alt_feste", {}).get(schluessel, [])), []


def _csv_foto_pfad(z, csv_ordner):
    """Schritt 375 (externe Prüfung H5, wie Schritt 257 für Protokolle): Pfad eines Fotos aus einem früheren Bericht -
    nur INNERHALB des Ordners, in dem der Bericht liegt. Ein Bericht in einem (geteilten) Unterordner konnte sonst über
    „Vollstaendiger_Pfad“ Fotos in Nachbarordnern als „früher von der KI getaggt“ ausgeben - ihre eigenen Tags wären
    beim nächsten Lauf herausgefallen. Steht der volle Pfad woanders (Ordner umgezogen), gilt „Ordner“ + „Dateiname“
    relativ zum Bericht. None = unbrauchbar."""
    basis = os.path.normcase(os.path.abspath(csv_ordner)).rstrip("\\/") + os.sep
    voll = z.get("Vollstaendiger_Pfad")
    if isinstance(voll, str) and voll and "\0" not in voll:
        try:
            if os.path.normcase(os.path.abspath(voll)).startswith(basis):
                return voll
        except (ValueError, OSError):
            pass
    datei = z.get("Dateiname")
    if not isinstance(datei, str) or not datei:
        return None
    rel = _im_ordner(os.path.join(z.get("Ordner") or ".", datei), ".")
    return os.path.join(csv_ordner, rel) if rel else None


def rekonstruiere_alte_feste(ordner):
    """Schritt 117: feste Tags je Foto aus dem CSV-Hinweis „Feste Tags aus Ordner-Angaben: …“ früherer Berichte."""
    ergebnis = defaultdict(set)
    for datei in alte_auswertungen(ordner):
        csv_ordner = os.path.dirname(datei)
        try:
            with open(datei, encoding="utf-8-sig", errors="replace", newline="") as f:
                kopf = f.readline()
                f.seek(0)
                trenner = ";" if kopf.count(";") >= kopf.count(",") else ","
                for z in ft_zahlen.csv_zeilen(csv.DictReader(f, delimiter=trenner)):
                    hinweis = z.get("Hinweis") or ""
                    if FESTE_HINWEIS not in hinweis:
                        continue
                    # Schritt 425: auch übersprungene/ausgelassene Fotos, die nur die Ordner-Angaben bekamen (360/424)
                    if (z.get("Status") or "").strip() not in ("Aktualisiert", "Unverändert") \
                            and not ft_ordnerangaben.ordner_angaben_nachgetragen(z):
                        continue
                    pfad = _csv_foto_pfad(z, csv_ordner)                  # Schritt 375
                    if not pfad:
                        continue
                    try:
                        schluessel = protokoll_schluessel(pfad)
                    except ValueError:
                        continue
                    teil = hinweis.split(FESTE_HINWEIS, 1)[1].split("; ")[0]
                    ergebnis[schluessel] |= {t.strip() for t in teil.split(",") if t.strip()}
        except Exception as e:
            ft_ausgabe.zeile(_mt_text("protokoll", "alte_auswertung", datei=os.path.basename(datei), fehler=e), stufe="warnung")
    return {k: sorted(v) for k, v in ergebnis.items()}


def endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan, beschreibungen=None, modell=None):
    """Protokolleintrag nach erfolgreichem Lauf: nur die neuen KI-Tags - oder, wenn nichts entfernt wird, auch die alten.
    beschreibungen = von Fotiqueta geschriebene Beschreibung(en), die jetzt in der Datei stehen (für
    KI_BESCHREIBUNG_ERSETZEN); leer = die Beschreibung im Bild ist eine eigene oder es gibt keine."""
    if E.KI_TAGS_ERSETZEN:
        subject, tagslist = plan["ki_subject"], ft_tags.vereinige_liste(plan["ki_tagslist"],
                                                                       plan.get("ki_tagslist_behalten") or [])
    else:  # nichts wird entfernt -> alte KI-Tags bleiben in der Datei und müssen weiter bekannt sein
        subject = ft_tags.vereinige_liste(vorher_subject, plan["ki_subject"])
        tagslist = ft_tags.vereinige_liste(vorher_tagslist, plan["ki_tagslist"])
    eintrag = {"subject": list(subject), "tagslist": list(tagslist),
               "zeit": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "status": "done"}
    if beschreibungen:
        eintrag["beschreibungen"] = list(dict.fromkeys(b for b in beschreibungen if b))
    if modell:
        eintrag["modell"] = modell                   # für GLEICHES_MODELL_UEBERSPRINGEN
    # Schritt 117: feste Tags aus Ordner-Angaben merken - fallen sie später aus den Angaben, werden sie entfernt.
    # Das Feld steht immer da (auch leer), damit ein späterer Lauf weiß: es gibt keine festen Tags mehr.
    eintrag["feste"] = list(plan.get("feste") or [])
    if plan.get("feste_tl"):
        eintrag["feste_tl"] = list(plan["feste_tl"])
    return eintrag


def uebergeordnete_ordner(ordner):
    """Alle Ordner oberhalb von ordner (nächster zuerst), bis zum Laufwerk."""
    ergebnis = []
    aktuell = os.path.abspath(ordner)
    while True:
        eltern = os.path.dirname(aktuell)
        if not eltern or eltern == aktuell:
            return ergebnis
        ergebnis.append(eltern)
        aktuell = eltern


def neuerer_eintrag(a, b):
    """Von zwei Protokolleinträgen den neueren (Feld 'zeit'); bei Gleichstand/fehlender Zeit gilt a."""
    za = a.get("zeit", "") if isinstance(a, dict) else ""
    zb = b.get("zeit", "") if isinstance(b, dict) else ""
    return b if str(zb) > str(za) else a


def protokoll_umbenennen(ordner):
    """Schritt 562: KI-Protokoll mit altem Namen auf den neuen („_“ vorne) umstellen, der Inhalt bleibt. -> Pfad, der ab jetzt gilt.
    Gibt es beide (ein anderer PC hat noch eine ältere Version), je Foto der neuere Eintrag; die alte Datei bleibt als
    „_Fotiqueta_KI_Tags_alt.json“ liegen. Ist etwas gesperrt oder unlesbar, bleibt alles, wie es ist."""
    neu, alt = (os.path.join(ordner, n) for n in (ft_zahlen.KI_DATEI_NEU, ft_zahlen.KI_DATEI_ALT))
    weg = os.path.join(ordner, "_Fotiqueta_KI_Tags_alt.json")
    da = ft_zahlen.ki_dateien(ordner)
    if alt not in da:
        return neu
    try:
        if neu in da:
            daten = lade_ki_protokoll(neu)
            for k, eintrag in lade_ki_protokoll(alt).items():
                daten[k] = neuerer_eintrag(daten[k], eintrag) if k in daten else eintrag
            kompaktiere_ki_protokoll(daten, neu)
            if os.path.exists(alt):
                ft_zahlen.ersetze_sicher(alt, weg, behalten=True)
            if os.path.exists(journal_pfad(alt)):
                # Schritt 566: beschädigte Zeilen aufheben wie kompaktiere_ki_protokoll (Schritt 259)
                if _VERWORFEN.pop(os.path.normcase(os.path.abspath(alt)), None):
                    os.replace(journal_pfad(alt), journal_pfad(weg) + ".defekt")
                else:
                    os.remove(journal_pfad(alt))
        else:                                        # erst die Datei, dann das Journal: bricht es dazwischen ab, führt der
            for a, n in ((alt, neu), (journal_pfad(alt), journal_pfad(neu))):         # nächste Start beides zusammen
                if os.path.exists(a):
                    ft_zahlen.ersetze_sicher(a, n, behalten=True)      # Schritt 566: kurz gesperrt - wiederholen
    except (OSError, ValueError) as e:
        # Schritt 566: gilt schon die neue Datei, blieb nur ein Rest liegen - das ist nicht „nicht umbenannt“
        ft_ausgabe.zeile(_mt_text("protokoll", "umbenennen" if ft_zahlen.ki_datei(ordner) == alt else "umbenennen_rest",
                                  pfad=alt, fehler=e), stufe="warnung")
    return ft_zahlen.ki_datei(ordner)


def _im_ordner(schluessel, ordner):
    """Schritt 257 (Sicherheit): Schlüssel aus einem fremden Protokoll nur, wenn er innerhalb des Ordners dieses
    Protokolls bleibt (relativ zum Bilderordner). Ein Schlüssel wie „..\\anderes.jpg“ in einem Unterordner hätte sonst
    Einträge anderer Fotos überschrieben. Rückgabe: bereinigter Schlüssel oder None."""
    if not isinstance(schluessel, str) or not schluessel or "\0" in schluessel:
        return None
    # Schritt 258 (Code-Prüfung): „\\x.jpg“ (vom Laufwerk aus) gilt seit Python 3.13 nicht mehr als absolut
    if os.path.isabs(schluessel) or os.path.splitdrive(schluessel)[0] or schluessel[0] in "\\/":
        return None
    k = os.path.normcase(os.path.normpath(schluessel))
    o = os.path.normcase(os.path.normpath(ordner))
    if k == os.curdir or k == os.pardir or k.startswith(os.pardir + os.sep):
        return None
    if o != os.curdir and not k.startswith(o + os.sep):
        return None
    return k


def lade_weitere_protokolle(protokoll, protokoll_pfad):
    """
    Liest KI-Protokolle aus Unterordnern und übergeordneten Ordnern (frühere Läufe mit anderem BILD_ORDNER)
    und rechnet ihre Schlüssel auf den aktuellen BILD_ORDNER um. Gibt die Anzahl übernommener Einträge zurück.
    Diese Dateien werden nur gelesen, nie verändert.
    """
    basis = os.path.abspath(E.BILD_ORDNER)
    eigenes = os.path.normcase(os.path.abspath(protokoll_pfad))
    gefunden = []   # (pfad, umrechnung)

    for wurzel, unter, dateien in os.walk(basis):
        # externe Prüfung 15.12.2026: keine Verknüpfungen/Junctions auf andere Ordner (wie Schritt 269/375)
        unter[:] = [u for u in unter if not os.path.islink(os.path.join(wurzel, u))
                    and not (hasattr(os.path, "isjunction") and os.path.isjunction(os.path.join(wurzel, u)))]
        for name in (ft_zahlen.KI_DATEI_NEU, ft_zahlen.KI_DATEI_ALT):                # Schritt 562: beide Namen
            if name not in dateien and journal_pfad(name) not in dateien:
                continue
            pfad = os.path.join(wurzel, name)
            if os.path.normcase(os.path.abspath(pfad)) == eigenes:
                continue
            praefix = os.path.relpath(wurzel, basis)
            gefunden.append((pfad, lambda k, p=praefix: _im_ordner(os.path.join(p, k), p)))

    for eltern in uebergeordnete_ordner(basis):
        for pfad in ft_zahlen.ki_dateien(eltern):
            praefix = os.path.normcase(os.path.relpath(basis, eltern)) + os.sep
            gefunden.append((pfad, lambda k, p=praefix: _im_ordner(os.path.normcase(k)[len(p):], ".")
                             if os.path.normcase(k).startswith(p) else None))

    uebernommen = 0
    for pfad, umrechnen in gefunden:
        try:
            fremd = lade_ki_protokoll(pfad)
        except Exception as e:
            ft_ausgabe.zeile(_mt_text("protokoll", "nicht_lesbar", pfad=pfad, fehler=e), stufe="warnung")
            continue
        for k, eintrag in fremd.items():
            neu_k = umrechnen(k)
            if not neu_k:
                continue
            if neu_k in protokoll:
                besser = neuerer_eintrag(protokoll[neu_k], eintrag)
                if besser is not protokoll[neu_k]:
                    protokoll[neu_k] = besser
                    uebernommen += 1
            else:
                protokoll[neu_k] = eintrag
                uebernommen += 1
    return uebernommen


AUSWERTUNG_MUSTER = ("Tagging_Auswertung_*.csv", "_Tagging_Auswertung_*.csv")   # alter und neuer Name (Schritt 56)


def alte_auswertungen(ordner):
    """CSV-Auswertungen früherer Läufe: im Ordner, in allen Unterordnern und in den übergeordneten Ordnern."""
    dateien = []
    for muster in AUSWERTUNG_MUSTER:
        dateien += glob.glob(os.path.join(glob.escape(ordner), "**", muster), recursive=True)
        for eltern in uebergeordnete_ordner(ordner):
            dateien += glob.glob(os.path.join(glob.escape(eltern), muster))
    return sorted(set(dateien))


def rekonstruiere_alte_ki_tags(ordner):
    """
    Liest frühere CSV-Auswertungen und ermittelt pro Bild, welche Tags damals von der KI kamen:
    v3-v6: Gesamte_Bereinigte_Tags minus Vorher_Tags_und_Personen
    v2:    Spalte Neu_Hinzugefuegte_Tags direkt
    Gesucht wird im Ordner, in allen Unterordnern und in den übergeordneten Ordnern.
    """
    ergebnis = defaultdict(set)
    for datei in alte_auswertungen(ordner):
        csv_ordner = os.path.dirname(datei)
        try:
            with open(datei, encoding="utf-8-sig", errors="replace", newline="") as f:
                kopf = f.readline()
                f.seek(0)
                trenner = ";" if kopf.count(";") >= kopf.count(",") else ","
                for z in ft_zahlen.csv_zeilen(csv.DictReader(f, delimiter=trenner)):
                    if (z.get("Status") or "").strip() != "Aktualisiert":
                        continue
                    gesamt = z.get("Gesamte_Bereinigte_Tags")
                    nur_neu = z.get("Neu_Hinzugefuegte_Tags")
                    if not gesamt and not nur_neu:
                        continue
                    pfad = _csv_foto_pfad(z, csv_ordner)                  # Schritt 375
                    if not pfad:
                        continue
                    try:
                        schluessel = protokoll_schluessel(pfad)
                    except ValueError:
                        continue   # Windows: Pfad auf anderem Laufwerk als BILD_ORDNER (z. B. umgezogener Ordner)
                    if gesamt:
                        vorher = {t.strip().lower() for t in (z.get("Vorher_Tags_und_Personen") or "").split(",")}
                    else:
                        gesamt, vorher = nur_neu, set()
                    for t in gesamt.split(","):
                        t = t.strip()
                        if t and t.lower() not in vorher:
                            ergebnis[schluessel].add(t)
        except Exception as e:
            ft_ausgabe.zeile(_mt_text("protokoll", "alte_auswertung", datei=os.path.basename(datei), fehler=e), stufe="warnung")
    return {k: sorted(v) for k, v in ergebnis.items()}


def rekonstruiere_alte_ki_beschreibungen(ordner):
    """Beschreibungen, die frühere Läufe geschrieben haben (Spalte Neu_Beschreibung der CSV-Berichte, Status
    'Aktualisiert'). Pro Bild alle bekannten Fassungen - für KI_BESCHREIBUNG_ERSETZEN, wenn das Protokoll sie
    noch nicht kennt (Läufe vor V26.11.20)."""
    ergebnis = defaultdict(set)
    for datei in alte_auswertungen(ordner):
        csv_ordner = os.path.dirname(datei)
        try:
            with open(datei, encoding="utf-8-sig", errors="replace", newline="") as f:
                kopf = f.readline()
                f.seek(0)
                trenner = ";" if kopf.count(";") >= kopf.count(",") else ","
                for z in ft_zahlen.csv_zeilen(csv.DictReader(f, delimiter=trenner)):
                    b = (z.get("Neu_Beschreibung") or "").strip()
                    if (z.get("Status") or "").strip() != "Aktualisiert" or not b or b == "(unverändert)":
                        continue
                    pfad = _csv_foto_pfad(z, csv_ordner)                  # Schritt 375
                    if not pfad:
                        continue
                    try:
                        ergebnis[protokoll_schluessel(pfad)].add(b)
                    except (ValueError, TypeError):
                        continue
        except Exception:
            continue
    return {k: sorted(v) for k, v in ergebnis.items()}


def _beschr_norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().rstrip(".").casefold()


def bekannte_ki_beschreibungen(kontext, schluessel):
    """Alle Beschreibungen, von denen bekannt ist, dass Fotiqueta sie für dieses Bild geschrieben hat."""
    eintrag = kontext["protokoll"].get(schluessel)
    bekannt = list(eintrag.get("beschreibungen") or []) if isinstance(eintrag, dict) else []
    bekannt += kontext.get("alt_csv_beschr", {}).get(schluessel, [])
    return [b for b in bekannt if b]


def beschreibung_ersetzbar(vorhandene, neue, kontext, schluessel, meta=None):
    """True, wenn die vorhandene Beschreibung von Fotiqueta stammt (unverändert) und durch eine ANDERE neue
    ersetzt werden soll. Eigene oder in digiKam geänderte Beschreibungen sind nie ersetzbar."""
    if not (E.KI_BESCHREIBUNG_ERSETZEN and vorhandene and neue):
        return False
    if _beschr_norm(vorhandene) == _beschr_norm(neue):
        return False                                   # gleicher Text -> nichts zu tun
    if meta is not None and schluessel not in kontext["protokoll"] and not bekannte_ki_beschreibungen(kontext, schluessel) \
            and marker_ohne_protokoll(meta, kontext):
        return True                                    # Schritt 70: Kopie ohne Protokoll, Foto trägt den Marker
    v = _beschr_norm(vorhandene)
    return any(_beschr_norm(b) == v or ft_exiftool.kuerze_bytes(b, E.IPTC_GRENZEN["Caption-Abstract"]).strip() == vorhandene.strip()
               for b in bekannte_ki_beschreibungen(kontext, schluessel))
