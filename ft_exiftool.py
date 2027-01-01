"""Fotiqueta: ExifTool aufrufen, Metadaten lesen und schreiben, IPTC-Grenzen.

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import os
import sys
import ft_sprache                    # Schritt 227: Meldungen aus sprachen\<kürzel>\
import ft_ausgabe                     # Schritt 228: Hinweise mit Kennung (Farbe) statt Wort-Erkennung
import re
import codecs
import json
import tempfile
import subprocess
import threading
import time
from datetime import datetime
import ft_einstellungen as E
import ft_sicherung
import ft_tags
import ft_zahlen                      # Schritt 504: Junctions auslassen
import uebergabe                      # Schritt 502: gemeinsame Schreibsperre mit Fotiqueta Albums


# ----------------------------------------------------------------------------
# ExifTool
# ----------------------------------------------------------------------------
class ExifToolZeitueberschreitung(RuntimeError):
    """ExifTool hat innerhalb des Zeitlimits nicht geantwortet und wurde beendet."""


class ExifToolAbgebrochen(RuntimeError):
    """Schritt 111: Der Nutzer hat gestoppt - ExifTool wurde beendet (z. B. beim Einlesen einer ganzen Bibliothek)."""


def _mt_text(*pfad, **werte):
    """Schritt 227 (Regel 8): Fehler- und Hinweismeldungen (sprachen\\<sprache>\\meldungen.json)."""
    return ft_sprache.mit_deutsch("meldungen", *pfad, **werte)       # Schritt 235: deutsche Fassung für CSV/Grund


def programm_pfad(name):
    """Schritt 257 (Sicherheit): voller Pfad eines Programms, das nur mit Namen genannt ist („taskkill“, „exiftool“).
    Windows sucht einen bloßen Namen sonst auch im AKTUELLEN Ordner - eine gleichnamige fremde Datei dort (z. B. in
    einem Fotoordner) liefe dann statt des echten Programms. Gesucht wird in System32, dann nur in absoluten
    PATH-Einträgen; nichts gefunden -> der Name bleibt (Fehlermeldung wie bisher).
    Schritt 258 (Code-Prüfung): Endungen aus PATHEXT (wie Windows und shutil.which, also auch .bat/.cmd), der
    Programmordner wird vor PATH durchsucht (wie Windows es für die EXE selbst tut), und wird nichts gefunden, kommt
    der Pfad im Programmordner zurück statt des bloßen Namens - sonst suchte Windows doch wieder im aktuellen Ordner.
    Schritt 259 (Code-Prüfung): doch nur .exe/.com - CreateProcess startet .py/.vbs/.js nicht (eine solche Datei in einem
    früheren PATH-Ordner verdeckte die echte exiftool.exe), und .bat/.cmd liefen über cmd.exe, das „&“ und „^“ in den
    Argumenten (z. B. im TEMP-Pfad) als Befehlszeichen liest."""
    name = str(name or "")
    if not name or os.path.dirname(name):
        return name
    if os.name != "nt" or os.path.splitext(name)[1]:
        endungen = ("",)
    else:
        endungen = (".exe", ".com")
    if getattr(sys, "frozen", False):
        programm = os.path.dirname(os.path.abspath(sys.executable))
    else:
        programm = os.path.dirname(os.path.abspath(__file__))
    ordner_liste = []
    if os.name == "nt":
        ordner_liste.append(os.path.join(os.environ.get("SystemRoot") or r"C:\Windows", "System32"))
    ordner_liste.append(programm)
    for ordner in os.environ.get("PATH", "").split(os.pathsep):
        ordner = ordner.strip().strip('"')
        if ordner and os.path.isabs(ordner):
            ordner_liste.append(ordner)
    for ordner in ordner_liste:
        for e in endungen:
            if os.path.isfile(os.path.join(ordner, name + e)):
                return os.path.join(ordner, name + e)
    if os.name != "nt":
        return name                                        # dort sucht execvp nie im aktuellen Ordner
    return os.path.join(programm, name if endungen == ("",) else name + ".exe")


def _beende_prozessbaum(proc):
    """Beendet ExifTool samt Unterprozessen: exiftool.exe startet unter Windows ein eigenes perl.exe - ein
    einfaches kill() ließe das weiterlaufen und die Ausgabe-Pipes offen (dann hinge das Warten darauf)."""
    if os.name == "nt":
        try:
            subprocess.run([programm_pfad("taskkill"), "/F", "/T", "/PID", str(proc.pid)], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        proc.kill()
    except OSError:
        pass


LAUFENDE = set()            # gerade laufende ExifTool-Prozesse (für beende_alle beim Programmende)
_LAUFENDE_LOCK = threading.Lock()


def beende_alle():
    """Beim Beenden von Fotiqueta (Nutzer 27.11.2026: „Ein Programm kann offen bleiben, obwohl es beendet wird“):
    alle noch laufenden ExifTool-Prozesse samt perl.exe beenden - sonst liefen sie unsichtbar weiter (z. B. beim
    Einlesen einer ganzen Foto-Bibliothek). Gibt die Anzahl zurück."""
    with _LAUFENDE_LOCK:
        procs = list(LAUFENDE)
    for proc in procs:
        if proc.poll() is None:
            _beende_prozessbaum(proc)
    return len(procs)


def run_exiftool(args, timeout=None, abbruch=None):
    """Startet ExifTool über eine UTF-8-Argumentdatei (sicher bei Umlauten in Pfaden und Tags).
    timeout: Sekunden (None = unbegrenzt, z. B. für das Einlesen ganzer Ordner). Bei Überschreitung wird ExifTool
    beendet und ExifToolZeitueberschreitung geworfen.
    abbruch (Schritt 111): Funktion, die alle 0,5 s gefragt wird; liefert sie True, wird ExifTool beendet und
    ExifToolAbgebrochen geworfen (Stoppen beim Einlesen der digiKam-Namen dauerte sonst bis zu 5 min)."""
    # Schritt 200 (externe Prüfung): in der Argumentdatei ist jede Zeile ein eigenes Argument - ein Zeilenumbruch in
    # einem Wert (z. B. zweizeilige Beschreibung im Tag-Editor) brach ExifTool ab bzw. wurde zu weiteren Argumenten.
    # Nutzerentscheid 29.11.2026: Zeilenumbrüche werden zu Leerzeichen (die Beschreibung steht dann in einer Zeile).
    args = [re.sub(r"[ \t]*[\r\n]+[ \t]*", " ", str(a)) for a in args]
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".args", delete=False) as tmp:
        tmp_pfad = tmp.name                      # externe Prüfung 15.12.2026: vor dem Schreiben merken (Platte voll)
        try:
            tmp.write("\n".join(args))
        except BaseException:
            tmp.close()
            try:
                os.remove(tmp_pfad)
            except OSError:
                pass
            raise
    befehl = [programm_pfad(E.EXIFTOOL), "-charset", "utf8", "-charset", "filename=utf8", "-@", tmp_pfad]
    proc = None
    try:
        proc = subprocess.Popen(
            befehl, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore",
            stdin=subprocess.DEVNULL,                                   # nötig, wenn ohne Konsole gestartet (EXE)
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),   # Windows: kein schwarzes Fenster je Aufruf
        )
        with _LAUFENDE_LOCK:
            LAUFENDE.add(proc)
        def beenden():
            _beende_prozessbaum(proc)
            try:
                proc.communicate(timeout=30)
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass
        if abbruch is None:
            try:
                stdout, stderr = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                beenden()
                raise ExifToolZeitueberschreitung(_mt_text("exiftool", "zeit", sekunden=timeout))
        else:                                    # Schritt 111: in kurzen Abständen nach dem Stopp-Wunsch fragen
            ende = None if timeout is None else time.time() + timeout
            while True:
                try:
                    stdout, stderr = proc.communicate(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    if abbruch():
                        beenden()
                        raise ExifToolAbgebrochen(_mt_text("exiftool", "abgebrochen"))
                    if ende is not None and time.time() > ende:
                        beenden()
                        raise ExifToolZeitueberschreitung(
                            _mt_text("exiftool", "zeit", sekunden=timeout))
        return subprocess.CompletedProcess(befehl, proc.returncode, stdout, stderr)
    finally:
        if proc is not None:
            with _LAUFENDE_LOCK:
                LAUFENDE.discard(proc)
        try:                                     # Schritt 72: darf die eigentliche Meldung (z. B. Zeitüberschreitung)
            os.remove(tmp_pfad)                  # nicht verdecken
        except OSError:
            pass


# Schritt 199 (Code-Prüfung): Felder mit freiem Text - sie kommen per „-api StructFormat=JSONQ“ immer als Text.
# Ohne JSONQ las ExifTool Schlagwörter wie „24.10“ oder „true“ als Zahl bzw. Wahrheitswert (24.1, True), und jeder
# KI-Lauf/Tag-Editor schrieb sie verändert zurück. Alle übrigen Felder werden wieder wie früher umgewandelt.
TEXT_FELDER = {"Subject", "Keywords", "TagsList", "HierarchicalSubject", "LastKeywordXMP", "CatalogSets",
               "RegionName", "PersonInImage", "Description", "Caption-Abstract", "Title", "ObjectName",
               "City", "State", "Country", "Province-State", "Country-PrimaryLocationName", "Sub-location",
               "CreatorTool", "Software", "HistorySoftwareAgent", "SourceFile"}
JSONQ = ["-api", "StructFormat=JSONQ"]
_ZAHL = re.compile(r"^-?(0|[1-9]\d{0,14})(\.\d{1,16})?([eE][-+]?\d{1,3})?$")


def _wie_frueher(wert):
    """Ein per JSONQ als Text gelieferter Wert so, wie ExifTool ihn ohne JSONQ geliefert hätte (Zahl/Wahrheitswert)."""
    if isinstance(wert, list):
        return [_wie_frueher(w) for w in wert]
    if isinstance(wert, str):
        if wert in ("true", "false"):
            return wert == "true"
        if _ZAHL.match(wert):
            try:
                return int(wert) if re.fullmatch(r"-?\d+", wert) else float(wert)
            except ValueError:
                return wert
    return wert


# Schritt 568 (Hinweis aus dem Albums-Chat, 31.12.2026): IPTC-Texte ohne Angabe des Zeichensatzes (CodedCharacterSet) sind Latin
# oder UTF-8 - manche Programme lassen die Angabe weg. ExifTool nimmt Latin an.
IPTC_ANGABE = "-IPTC:CodedCharacterSet"                      # beim Lesen von IPTC-Texten immer mitlesen (iptc_texte_lesen)
IPTC_LAENGEN = (32, 64, 128, 256, 2000)                     # Feldgrenzen in Bytes, an denen Programme Texte abschneiden
IPTC_NUR = ("Keywords", "Caption-Abstract", "ObjectName", "Province-State", "Country-PrimaryLocationName", "Sub-location")


def _als_utf8(text):
    """IPTC-Text, den ExifTool als Latin gelesen hat, aus denselben Bytes als UTF-8 -> (Text, ganz?, gekürzt?); ganz=False: das
    letzte Zeichen ist abgeschnitten; gekürzt: genau an einer Feldgrenze von IPTC. (None, False, False): es ist kein UTF-8."""
    try:
        roh = b"".join(z.encode("latin-1") if ord(z) < 256 else z.encode("cp1252") for z in text)
        kurz = codecs.getincrementaldecoder("utf-8")().decode(roh)
        return kurz, len(kurz.encode("utf-8")) == len(roh), len(roh) in IPTC_LAENGEN
    except UnicodeError:
        return None, False, False


def _iptc_utf8(texte):
    """{Text: richtig gelesener Text} für alle Texte eines Fotos, die in Wahrheit UTF-8 sind. Ein abgeschnittenes Zeichen am Ende
    zählt nur, wenn davor ganze Umlaute stehen, oder an einer Feldgrenze, wenn ein anderer Text UTF-8 ist - „Café“ und „Zoë“ in Latin
    sehen sonst genauso aus."""
    gelesen = {t: _als_utf8(t) for t in texte if not t.isascii()}
    sicher = any(ganz for _, ganz, _ in gelesen.values())
    return {t: neu for t, (neu, ganz, gekuerzt) in gelesen.items()
            if neu is not None and (ganz or not neu.isascii() or (sicher and gekuerzt))}


def _hat_utf8_angabe(wert):
    return str(wert) in ("UTF8", "\x1b%G")                   # mit „-n“ kommt die Angabe roh


def iptc_texte_lesen(eintrag):
    """Schritt 568: UTF-8 ohne Angabe wurde als „KÃ¶ln“ gelesen - und so als Tag weitergeschrieben. Berichtigt die IPTC-Texte eines
    JSON-Eintrags von ExifTool (Schlüssel „Keywords“ oder mit Gruppe „IPTC:Keywords“)."""
    angabe = eintrag.pop("CodedCharacterSet", None) or eintrag.get("IPTC:CodedCharacterSet")
    if _hat_utf8_angabe(angabe):
        return eintrag
    felder = [k for k in eintrag if k in IPTC_NUR or (k.startswith("IPTC:") and k != "IPTC:CodedCharacterSet")]
    texte = [t for k in felder for t in (eintrag[k] if isinstance(eintrag[k], list) else [eintrag[k]]) if isinstance(t, str)]
    neu = _iptc_utf8(texte)
    for k in felder if neu else ():
        w = eintrag[k]
        eintrag[k] = [neu.get(t, t) if isinstance(t, str) else t for t in w] if isinstance(w, list) else (
            neu.get(w, w) if isinstance(w, str) else w)
    return eintrag


def json_laden(text):
    """JSON einer Ausgabe mit JSONQ lesen: Textfelder (TEXT_FELDER) bleiben Text, alle anderen wie ohne JSONQ."""
    daten = json.loads(text)
    for eintrag in daten if isinstance(daten, list) else []:
        if isinstance(eintrag, dict):
            iptc_texte_lesen(eintrag)
            for k in list(eintrag):
                if k.split(":")[-1] not in TEXT_FELDER:
                    eintrag[k] = _wie_frueher(eintrag[k])
    return daten


SYSTEM_ORDNER = ("$RECYCLE.BIN", "$Recycle.Bin", "System Volume Information")


def _unter_verknuepfung(pfad, verknuepft):
    """Schritt 504: liegt pfad unter einem der Ordner (Junction/Verknüpfung)?"""
    p = os.path.normcase(os.path.abspath(pfad))
    return any(p.startswith(os.path.normcase(v).rstrip("\\/") + os.sep) for v in verknuepft)


def lese_alle_metadaten(ordner):
    """Liest Metadaten, digiKam-Felder, GPS und Marker aller Bilder in einem Durchlauf."""
    # Schritt 375 (externe Prüfung H1, wie Schritt 269 in „Ordner bereinigen“): Verknüpfungen auf andere Ordner nicht
    # mitlesen - ein verlinkter Ordner zöge sonst Fotos von anderswo in den Lauf
    # Schritt 493 (Code-Prüfung): Papierkorb und Systemordner des Laufwerks nie mitlesen - ist der Bilderordner ein
    # ganzes Laufwerk, kamen sonst gelöschte Fotos aus „$RECYCLE.BIN“ in den Lauf (alle anderen Durchgänge lassen
    # diese Ordner schon aus)
    # Schritt 504: ExifTool steigt trotz „-i SYMLINKS“ in Junctions hinab (am PC geprüft, 21.12.2026) - jede einzeln mit
    # vollem Pfad und „/“ ausschließen (nur so greift „-i“), und was trotzdem kommt, unten verwerfen
    verknuepft = ft_zahlen.verknuepfte_unterordner(ordner, auslassen=SYSTEM_ORDNER)
    args = (["-r", "-i", "SYMLINKS"] + [x for o in SYSTEM_ORDNER for x in ("-i", o)]
            + [x for v in verknuepft for x in ("-i", v.replace("\\", "/"))] + ["-j", "-n"] + JSONQ)
    for e in E.ENDUNGEN:
        args += ["-ext", e.lstrip(".")]
    args += [
        "-XMP:Subject", "-IPTC:Keywords", IPTC_ANGABE, "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
        # externe Prüfung 15.12.2026: auch diese Album-Felder (Tag-Editor, Windows) - ein per Lauf entferntes Album
        # blieb sonst darin stehen und tauchte im Inhaltsverzeichnis wieder auf
        "-XMP-microsoft:LastKeywordXMP", "-XMP-mediapro:CatalogSets",
        "-XMP:RegionName", "-XMP:PersonInImage",
        "-XMP:Description", "-IPTC:Caption-Abstract",
        "-GPSLatitude", "-GPSLongitude",
        "-EXIF:DateTimeOriginal", "-EXIF:CreateDate", "-XMP:DateCreated",   # Aufnahmezeit für die KI (v15)
        # Ortsfelder: XMP (voller Text, Schlüssel City/State/Country) und IPTC-Felder mit eigenem Namen
        "-XMP:City", "-XMP:State", "-XMP:Country", "-IPTC:Province-State", "-IPTC:Country-PrimaryLocationName",
        "-XMP:CreatorTool", "-EXIF:Software", "-XMP:HistorySoftwareAgent",
        ordner,
    ]
    res = run_exiftool(args)
    fehler = [z.strip() for z in (res.stderr or "").splitlines()
              if z.strip().lower().startswith("error") or "can't locate" in z.lower()]
    if not (res.stdout or "").strip():
        if fehler:   # ExifTool selbst ist kaputt (z. B. exiftool_files fehlt) - NICHT als "0 Bilder" ausgeben
            raise RuntimeError(_mt_text("exiftool", "nicht_lesen", fehler=" | ".join(fehler[:3])))
        return {}
    if fehler:
        ft_ausgabe.zeile(_mt_text("exiftool", "lesefehler", anzahl=len(fehler), beispiel=fehler[0]), stufe="warnung")
    ergebnis = {}
    try:
        daten = json_laden(res.stdout)
    except ValueError as e:
        # Schritt 200 (externe Prüfung): abgeschnittene Ausgabe (ExifTool mittendrin abgebrochen) - sauberer Abbruch des
        # Laufs („[Abbruch] …“) statt eines Absturzes
        raise RuntimeError(_mt_text("exiftool", "unvollstaendig", fehler=e))
    for eintrag in daten:
        src = eintrag.get("SourceFile", "")
        if src.lower().endswith(E.ENDUNGEN) and not _unter_verknuepfung(src, verknuepft):
            ergebnis[os.path.normpath(src)] = eintrag
    return ergebnis


def pruefe_exiftool_ergebnis(res):
    """
    Wertet die Zusammenfassung von ExifTool aus. Wichtig: "0 image files updated" enthält ebenfalls den Text
    "image files updated" – deshalb wird die ZAHL gelesen. Erfolg = mindestens 1 Bild aktualisiert oder unverändert.
    """
    text = f"{res.stdout or ''}\n{res.stderr or ''}"

    def zahl(muster):
        treffer = re.search(muster, text)
        return int(treffer.group(1)) if treffer else 0

    if zahl(r"(\d+)\s+image files updated") + zahl(r"(\d+)\s+image files unchanged") >= 1:
        return
    zeilen = [z.strip() for z in text.splitlines()
              if z.strip().lower().startswith(("error", "warning")) or "weren't updated" in z]
    meldung = ft_sprache.Text(" | ".join(zeilen) or text.strip()) or _mt_text("exiftool", "keine_ausgabe")
    if "already exists" in meldung:
        meldung += _mt_text("exiftool", "original_da")
    raise RuntimeError(meldung)


def kuerze_bytes(text, max_bytes):
    """Kürzt Text auf max_bytes UTF-8-Bytes, ohne ein Zeichen (z. B. Umlaut) zu zerschneiden."""
    roh = str(text).encode("utf-8")
    if len(roh) <= max_bytes:
        return str(text)
    return roh[:max_bytes].decode("utf-8", errors="ignore").rstrip(" ,;-")


def iptc_wert(feld, text):
    if not E.IPTC_NORMGERECHT:
        return text
    return kuerze_bytes(text, E.IPTC_GRENZEN[feld])


def iptc_liste(werte):
    """Keywords für IPTC: jeden Eintrag kürzen, dabei entstehende Doppelte entfernen."""
    return ft_tags.vereinige_tags([], [iptc_wert("Keywords", w) for w in werte if iptc_wert("Keywords", w)])


def iptc_moeglich(pfad):
    """False für Formate, in die kein IPTC geschrieben wird (siehe OHNE_IPTC)."""
    return not str(pfad).lower().endswith(E.OHNE_IPTC)


def listen_args(tag, werte):
    """Leert ein Listenfeld und schreibt jeden Wert einzeln (sicher auch bei Kommas im Tag)."""
    return [f"-{tag}="] + [f"-{tag}={w}" for w in werte]


def schreibe_metadaten(pfad, beschreibung, plan, vorhandene_beschr, ortsdaten, marker_vorhanden=False):
    """Schreibt Tags, Beschreibung, Ortsdaten und (falls noch nicht vorhanden) den Marker; prüft den ExifTool-Erfolg."""
    jetzt = datetime.now().strftime("%Y:%m:%d %H:%M:%S")

    args = ["-m", "-charset", "iptc=UTF8", "-codedcharacterset=utf8"]
    if E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER:
        if ft_sicherung.LAUF is None:                          # außerhalb eines Laufs (Einzelaufruf): Sicherung wie bisher
            ft_sicherung.sichere_original(pfad, bild_bearbeitet=marker_vorhanden)
        # im Lauf hat verarbeite_bild den Stand vorher schon in den Lauf-Ordner gesichert
        args.append("-overwrite_original")
    elif not E.SICHERUNG_ERSTELLEN:
        args.append("-overwrite_original")
    args.insert(0, "-P")              # Schritt 286 (Nutzer 07.12.2026): Dateidatum NIE ändern - keine Option mehr
    mit_iptc = iptc_moeglich(pfad)

    args += listen_args("XMP:Subject", plan["subject"])
    if mit_iptc:
        args += listen_args("IPTC:Keywords", iptc_liste(plan["subject"]))
    if plan["tagslist"] is not None:
        args += listen_args("XMP:TagsList", plan["tagslist"])
    if plan.get("hierarchicalsubject") is not None:
        args += listen_args("XMP-lr:HierarchicalSubject", plan["hierarchicalsubject"])
    # externe Prüfung 15.12.2026: nur gesetzt, wenn ein Album dazukommt/wegfällt und das Foto das Feld schon hat
    if plan.get("lastkeywordxmp") is not None:
        args += listen_args("XMP-microsoft:LastKeywordXMP", plan["lastkeywordxmp"])
    if plan.get("catalogsets") is not None:
        args += listen_args("XMP-mediapro:CatalogSets", plan["catalogsets"])
    if not marker_vorhanden:   # nur einmal setzen - sonst wächst die Bearbeitungshistorie (xmpMM:History) mit jedem Lauf
        args += [f"-XMP:HistorySoftwareAgent-={E.MARKER}", f"-XMP:HistorySoftwareAgent+={E.MARKER}"]
    args.append(f"-XMP:MetadataDate={jetzt}")

    if not vorhandene_beschr and beschreibung:
        args.append(f"-XMP:Description={beschreibung}")
        if mit_iptc:
            args.append(f"-IPTC:Caption-Abstract={iptc_wert('Caption-Abstract', beschreibung)}")

    if ortsdaten:
        if ortsdaten.get("ort"):
            args.append(f"-XMP:City={ortsdaten['ort']}")
            if mit_iptc:
                args.append(f"-IPTC:City={iptc_wert('City', ortsdaten['ort'])}")
        if ortsdaten.get("bundesland"):
            args.append(f"-XMP:State={ortsdaten['bundesland']}")
            if mit_iptc:
                args.append(f"-IPTC:Province-State={iptc_wert('Province-State', ortsdaten['bundesland'])}")
        if ortsdaten.get("land"):
            args.append(f"-XMP:Country={ortsdaten['land']}")
            if mit_iptc:
                args.append(f"-IPTC:Country-PrimaryLocationName="
                            f"{iptc_wert('Country-PrimaryLocationName', ortsdaten['land'])}")

    args.append(pfad)
    schreibe_mit_exiftool(args, pfad)


# Schritt 380 (Nutzer 15.12.2026, Nextcloud-Test): Der Nextcloud-Client lädt eine geänderte Datei NUR hoch, wenn sich
# Größe oder Dateidatum geändert haben. Fotiqueta schreibt mit -P (Dateidatum bleibt, Schritt 286) - ein Tag gegen einen
# gleich langen getauscht ändert also gar nichts davon, und die Änderung kam nie am Server an (gemessen: nur die
# Datei-ID im Client-Journal neu, Prüfsumme alt). In synchronisierten Ordnern wird das Dateidatum deshalb - NUR wenn
# die Größe gleich geblieben ist - um 1 Sekunde „angestoßen“: gerade Sekunde +1, ungerade -1. Es bleibt höchstens
# 1 s neben dem Aufnahmedatum und wandert nie weiter; ändert sich die Größe, bleibt das Datum genau (-P).
SYNC_DATUM_ANSTOSSEN = True
SYNC_JOURNAL_MUSTER = ("._sync_", ".sync_")      # Nextcloud-/ownCloud-Client: „.sync_<id>.db“ (älter „._sync_…“)
_sync_cache = {}
_sync_cache_zeit = [0.0]
SYNC_CACHE_SEKUNDEN = 300        # externe Prüfung 15.12.2026: nicht bis zum Programmende merken (Ordner neu verbunden)


def _hat_sync_journal(ordner):
    try:
        namen = os.listdir(ordner)
    except OSError:
        return False
    return any(n.lower().startswith(SYNC_JOURNAL_MUSTER) and n.lower().endswith(".db") for n in namen)


def sync_ordner(pfad):
    """True, wenn das Foto in einem vom Nextcloud-/ownCloud-Client synchronisierten Ordner liegt: in diesem Ordner
    oder einem darüber liegt das Client-Journal „.sync_*.db“. Je Ordner gemerkt (ein Lauf schreibt tausende Fotos)."""
    if time.time() - _sync_cache_zeit[0] > SYNC_CACHE_SEKUNDEN:
        _sync_cache.clear()
        _sync_cache_zeit[0] = time.time()
    ordner = os.path.dirname(os.path.abspath(pfad))
    gesehen = []
    erg = False
    while True:
        schluessel = os.path.normcase(ordner)
        if schluessel in _sync_cache:
            erg = _sync_cache[schluessel]
            break
        gesehen.append(schluessel)
        if _hat_sync_journal(ordner):
            erg = True
            break
        eltern = os.path.dirname(ordner)
        if not eltern or eltern == ordner:
            break
        ordner = eltern
    for s in gesehen:
        _sync_cache[s] = erg
    return erg


def datum_anstossen(pfad):
    """Dateidatum um 1 s verschieben (gerade Sekunde +1, ungerade -1; Nachkommastellen bleiben). Gibt das neue Datum
    (Sekunden) zurück, None bei einem Fehler - dann bleibt das Datum, wie es war (das Schreiben selbst gelang ja)."""
    try:
        lang = ft_sicherung.lang_pfad(pfad)      # externe Prüfung 15.12.2026: auch Pfade über 260 Zeichen
        st = os.stat(lang)
        sek, rest = divmod(st.st_mtime_ns, 10 ** 9)
        neu = sek + 1 if sek % 2 == 0 else sek - 1
        os.utime(lang, ns=(st.st_atime_ns, neu * 10 ** 9 + rest))
        return neu
    except OSError:
        return None


def _bilder_aktualisiert(res):
    treffer = re.search(r"(\d+)\s+image files updated", f"{res.stdout or ''}\n{res.stderr or ''}")
    return int(treffer.group(1)) if treffer else 0


class WartenAufAlbumsGestoppt(RuntimeError):
    """Schritt 502: Stopp, während Fotiqueta Albums gerade in die Fotos schrieb - dieses Foto blieb unverändert."""

    def __init__(self, *args):
        super().__init__(*(args or (_mt_text("exiftool", "warten_gestoppt"),)))


def schreib_sperre():
    """Schritt 502: Sperre, die Fotiqueta und Fotiqueta Albums beim Schreiben von Tags teilen (uebergabe.Schreibsperre,
    benanntes Mutex). Schreibt Albums gerade, wartet Fotiqueta (Meldung einmal je Foto); Stoppen bricht das Warten ab."""
    return uebergabe.Schreibsperre(warten=lambda: ft_ausgabe.zeile(_mt_text("exiftool", "warten_albums"), stufe="info"),
                                   stopp=lambda: E.ABBRUCH_ANGEFORDERT, abbruch=WartenAufAlbumsGestoppt)


def _iptc_ansehen(pfad):
    """Schritt 568: Könnte dieses Foto IPTC-Texte ohne Angabe des Zeichensatzes tragen? Nur ein Blick auf den Dateikopf - fast
    alle Fotos haben kein IPTC oder schon die Angabe, und ein zusätzlicher ExifTool-Aufruf je Foto kostete Zeit."""
    try:
        with open(ft_sicherung.lang_pfad(pfad), "rb") as f:
            kopf = f.read(8)
            if kopf[:2] == b"\xff\xd8":                       # JPEG: IPTC steht im Abschnitt APP13
                f.seek(2)
                teile = []
                while True:
                    m = f.read(2)
                    while len(m) == 2 and m[0] == 0xff and m[1] == 0xff:             # Füllbytes
                        m = m[1:] + f.read(1)
                    if len(m) < 2 or m[0] != 0xff or m[1] in (0xda, 0xd9):
                        break
                    laenge = int.from_bytes(f.read(2), "big") - 2
                    if laenge < 0:
                        break
                    if m[1] == 0xed:
                        teile.append(f.read(laenge))
                    else:
                        f.seek(laenge, os.SEEK_CUR)
                daten = b"".join(teile)
                return b"\x1c\x02" in daten and b"\x1c\x01\x5a\x00\x03\x1b%G" not in daten
            if kopf == b"\x89PNG\r\n\x1a\n":                   # PNG: als gepackter Text - ob mit Angabe, sieht erst ExifTool
                while True:
                    b = f.read(8)
                    if len(b) < 8:
                        return False
                    laenge = int.from_bytes(b[:4], "big")
                    if b[4:] in (b"tEXt", b"zTXt", b"iTXt"):
                        name = f.read(min(laenge, 40)).lower()
                        if name.startswith(b"raw profile type") and any(n in name for n in (b"iptc", b"app13", b"8bim")):
                            return True
                        laenge -= min(laenge, 40)
                    f.seek(laenge + 4, os.SEEK_CUR)
    except OSError:
        pass                                                 # das Schreiben meldet den Fehler selbst
    return False


def _iptc_latin_mitnehmen(args, pfad):
    """Schritt 568: Fotiqueta schreibt IPTC als UTF-8 samt Angabe. Alte Texte in Latin (Beschreibung, Titel, Ort) blieben dabei
    Byte für Byte stehen - aus „Grüße aus Köln“ wurde „Gr?ße aus K?ln“. Sie werden jetzt im selben Schreibvorgang umgeschrieben
    (-tagsfromfile @, Zeilenumbrüche bleiben). Was ohnehin neu geschrieben wird, bleibt außen vor. -> args"""
    if "iptc=UTF8" not in args or not iptc_moeglich(pfad) or not _iptc_ansehen(pfad):
        return args
    res = run_exiftool(["-j", "-s", "-G0"] + JSONQ + ["-IPTC:all", pfad], timeout=E.EXIFTOOL_TIMEOUT_SCHREIBEN)
    try:
        meta = json.loads(res.stdout)[0]
    except (ValueError, IndexError, TypeError) as e:          # nicht blind schreiben: dabei gingen Texte verloren
        raise RuntimeError(_mt_text("exiftool", "unvollstaendig", fehler=e))
    if _hat_utf8_angabe(meta.get("IPTC:CodedCharacterSet")):
        return args
    texte = {k: [t for t in (w if isinstance(w, list) else [w]) if isinstance(t, str) and not t.isascii()]
             for k, w in meta.items() if k.startswith("IPTC:") and k != "IPTC:CodedCharacterSet"}
    utf8 = _iptc_utf8([t for w in texte.values() for t in w])
    neu = {a[1:].split("=")[0].rstrip("+-").lower() for a in args if a.lower().startswith("-iptc:")}
    alt = [k for k, w in texte.items() if any(t not in utf8 for t in w) and k.lower() not in neu]
    if not alt:
        return args
    # Listenfeld mit Latin UND UTF-8 („Müll“ und „Köln“): Kopieren zerstörte die UTF-8-Einträge - mit den richtigen Werten neu
    listen = [k for k in alt if any(t in utf8 for t in texte[k])]
    kopieren = [k for k in alt if k not in listen]
    neue = [a for k in listen for a in listen_args(k, [utf8.get(t, t) if isinstance(t, str) else t for t in meta[k]])]
    i = args.index("iptc=UTF8")
    return (args[:i] + ["iptc=Latin"] + (["-tagsfromfile", "@"] + ["-" + k for k in kopieren] if kopieren else []) + neue + args[i + 1:])


def schreibe_mit_exiftool(args, pfad):
    """Schreibaufruf (args enden mit pfad) mit Zeitlimit und Erfolgsprüfung. Auch für Gesichter (Schritt 107).
    Schritt 380: in synchronisierten Ordnern bei gleicher Größe danach das Dateidatum um 1 s anstoßen (siehe
    SYNC_DATUM_ANSTOSSEN). Schritt 502: unter der gemeinsamen Schreibsperre mit Fotiqueta Albums (schreib_sperre)."""
    with schreib_sperre():
        try:
            groesse_vorher = os.path.getsize(ft_sicherung.lang_pfad(pfad))     # externe Prüfung 15.12.2026: Langpfade
        except OSError:
            groesse_vorher = None
        args = _iptc_latin_mitnehmen(args, pfad)              # Schritt 568: alte IPTC-Texte ohne Angabe des Zeichensatzes
        try:
            res = run_exiftool(args, timeout=E.EXIFTOOL_TIMEOUT_SCHREIBEN)
        except ExifToolZeitueberschreitung:
            # ExifTool schreibt erst in "<bild>_exiftool_tmp" und ersetzt dann das Bild. Wurde es mittendrin beendet,
            # bleibt die halbe Zwischendatei liegen - und ließe jeden weiteren Schreibversuch dieses Bildes scheitern.
            rest = ft_sicherung.lang_pfad(pfad) + "_exiftool_tmp"
            if os.path.exists(rest):
                try:
                    os.remove(rest)
                except OSError:
                    pass
            raise
        pruefe_exiftool_ergebnis(res)
        # nur wenn ExifTool die Datei wirklich neu geschrieben hat („unchanged“ = Inhalt gleich, nichts hochzuladen) und
        # die Größe gleich blieb (sonst erkennt der Client die Änderung an der Größe)
        if SYNC_DATUM_ANSTOSSEN and _bilder_aktualisiert(res) and sync_ordner(pfad):
            try:
                gleich = groesse_vorher is not None and os.path.getsize(ft_sicherung.lang_pfad(pfad)) == groesse_vorher
            except OSError:
                gleich = False
            if gleich:
                datum_anstossen(pfad)


def pruefe_exiftool_marker(meta):
    """Nur der eigene Fotiqueta-Marker zählt (MetadataDate setzen auch digiKam, Lightroom & Co.)."""
    history = meta.get("HistorySoftwareAgent")
    if history:
        h = ", ".join(str(x) for x in history) if isinstance(history, list) else str(history)
        if "fotiqueta" in h.lower():
            return "Ja", h
    return "Nein", ""
