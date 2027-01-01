"""Fotiqueta: Sicherung der Fotos je Lauf (Stand vor dem Schreiben).

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import os
import ft_sprache                      # Schritt 227: Meldungen aus sprachen\<kürzel>\
import ft_ausgabe                     # Schritt 228: Hinweise mit Kennung (Farbe) statt Wort-Erkennung
import re
import json
import errno
import shutil
from datetime import datetime
import ft_einstellungen as E
import ft_zahlen                      # Schritt 268: ersetze_sicher


def _mt_text(*pfad, **werte):
    """Schritt 227 (Regel 8): Fehler- und Hinweismeldungen (sprachen\\<sprache>\\meldungen.json)."""
    return ft_sprache.mit_deutsch("meldungen", *pfad, **werte)       # Schritt 235: deutsche Fassung für CSV/Grund


def sicherungs_ziel(pfad, sicherung=None, pm=os.path):
    """
    Ziel der Sicherung aus dem VOLLEN Pfad (eindeutig, egal welcher BILD_ORDNER gewählt ist):
      C:\\Fotos\\2026\\a.jpg       -> <Sicherung>\\C\\Fotos\\2026\\a.jpg
      \\\\NAS\\Fotos\\2026\\a.jpg    -> <Sicherung>\\UNC\\NAS\\Fotos\\2026\\a.jpg
    pm = Pfadmodul (nur für Tests mit ntpath). Wirft RuntimeError, wenn das Ziel nicht sicher im Sicherungsordner läge.
    """
    sicherung = pm.abspath(sicherung if sicherung is not None else E.SICHERUNG_ORDNER)
    voll = pm.abspath(pfad)
    laufwerk, rest = pm.splitdrive(voll)
    teile = [t for t in re.split(r"[\\/:]+", laufwerk) if t]
    if laufwerk.startswith(("\\\\", "//")):
        teile = ["UNC"] + teile
    teile += [t for t in re.split(r"[\\/]+", rest) if t and t != ".."]
    ziel = pm.join(sicherung, *teile)
    norm = pm.normcase
    if (not teile or norm(ziel) == norm(voll)
            or not norm(ziel).startswith(norm(sicherung).rstrip("\\/") + pm.sep)):
        raise RuntimeError(_mt_text("sicherung", "unsicher", ziel=ziel))
    return ziel


def ist_teilkopie(sicherung, pfad, block=65536):
    """
    True, wenn die Sicherung nur der abgeschnittene ANFANG des (noch unveränderten) Bildes ist - also eine
    abgebrochene Kopie. Eine echte Sicherung eines später getaggten Bildes unterscheidet sich schon in den ersten
    Bytes (ExifTool schreibt die Metadaten vorne in die Datei), der Vergleich endet dann sofort.
    """
    groesse_s, groesse_p = os.path.getsize(sicherung), os.path.getsize(pfad)
    if groesse_s >= groesse_p:
        return False
    with open(sicherung, "rb") as fs, open(pfad, "rb") as fp:
        while True:
            a = fs.read(block)
            if not a:
                return True               # ganze Sicherung = Anfang des Bildes
            if fp.read(len(a)) != a:
                return False


KOPIER_VERSUCHE = 3          # Schritt 242: so oft kopieren, wenn sich das Foto währenddessen ändert
KOPIER_PAUSE = 0.5           # Sekunden zwischen den Versuchen


def _stand(pfad):
    s = os.stat(pfad)
    return s.st_size, s.st_mtime_ns


def kopiere_geprueft(quelle, tmp):
    """Schritt 242 (externe Prüfung): Kopie für eine Sicherung. Vorher wurde nur die Größe verglichen - ändert ein
    anderes Programm (OneDrive, Bildbearbeitung) das Foto WÄHREND des Kopierens bei gleicher Größe, wäre die Sicherung
    ein Gemisch gewesen. Jetzt: Größe und Änderungszeit vor und nach dem Kopieren gleich und die Kopie vollständig -
    sonst erneut kopieren; nach KOPIER_VERSUCHE Versuchen OSError (dann wird das Foto nicht geschrieben)."""
    import time
    for versuch in range(KOPIER_VERSUCHE):
        vorher = _stand(quelle)
        shutil.copy2(quelle, tmp)
        nachher = _stand(quelle)
        if os.path.getsize(tmp) != nachher[0] and vorher == nachher:
            raise OSError(_mt_text("sicherung", "unvollstaendig", kopiert=os.path.getsize(tmp), gesamt=nachher[0]))
        if vorher == nachher:
            return
        if versuch < KOPIER_VERSUCHE - 1:
            time.sleep(KOPIER_PAUSE)
    raise OSError(_mt_text("sicherung", "geaendert", pfad=quelle))


# Schritt 393 (Nutzer 16.12.2026: großes Archiv auf NAS/Cloud, die Sicherung passt nicht auf den Rechner - „Was
# passiert?“): Vorher scheiterte jedes weitere Foto einzeln, die KI rechnete umsonst weiter, und das Laufwerk war voll.
# Jetzt stoppt jedes Schreiben, sobald weniger als PLATZ_RESERVE frei bliebe; vor dem Lauf warnt die Start-Rückfrage.
PLATZ_RESERVE = 2 * 1024 ** 3
_PLATZ_WINFEHLER = (112, 39)                                # ERROR_DISK_FULL, ERROR_HANDLE_DISK_FULL
_NUR_CLOUD = 0x00400000 | 0x00040000 | 0x00001000           # RECALL_ON_DATA_ACCESS | RECALL_ON_OPEN | OFFLINE


class SicherungPlatzFehlt(OSError):
    """Kein Platz mehr für die Sicherung - das Foto wird nicht geschrieben, der Aufrufer beendet den Vorgang."""


def platz_text(n):
    import foto_backups                       # erst hier: foto_backups importiert dieses Modul
    return foto_backups.groesse_text(n)


def freier_platz(ordner):
    """Freie Bytes auf dem Laufwerk des Ordners (er muss noch nicht existieren); None, wenn nicht feststellbar."""
    o = os.path.abspath(ordner)
    while not os.path.isdir(o):
        oben = os.path.dirname(o)
        if oben == o:
            return None
        o = oben
    try:
        return shutil.disk_usage(o).free
    except OSError:
        return None


def _platz_fehlt(ordner):
    frei = freier_platz(ordner)
    return SicherungPlatzFehlt(_mt_text("sicherung", "kein_platz", ordner=E.SICHERUNG_ORDNER,
                                        frei=platz_text(frei or 0), reserve=platz_text(PLATZ_RESERVE)))


def platz_schaetzung(ordner, ziel, dateien=None, hoechstens=0, abbruch=None):
    """Reicht der Platz für die Sicherung? Höchstfall: jedes Foto wird geändert und einmal kopiert. Fotos, die nur
    online liegen, zählen doppelt, wenn sie beim Lesen auf dasselbe Laufwerk geladen werden. dateien: nur diese Fotos;
    hoechstens: Probelauf (die größten zählen). abbruch(): True = aufhören (dann ist „braucht“ eine Untergrenze).
    {"braucht", "frei", "reicht", "ganz"} - frei None = nicht feststellbar (dann gilt „reicht“)."""
    gleich = os.path.splitdrive(os.path.abspath(ordner))[0].lower() == os.path.splitdrive(os.path.abspath(ziel))[0].lower()
    sich = os.path.normcase(lang_pfad(os.path.abspath(ziel)))
    groessen, ganz = [], True

    def dazu(st):
        online = bool(getattr(st, "st_file_attributes", 0) & _NUR_CLOUD)
        groessen.append(st.st_size * (2 if online and gleich else 1))

    if dateien is not None:
        for d in dateien:
            if abbruch and abbruch():
                ganz = False
                break
            try:
                dazu(os.stat(lang_pfad(d)))
            except OSError:
                pass
    else:
        offen = [os.path.abspath(ordner)]
        while offen:
            if abbruch and abbruch():
                ganz = False
                break
            try:
                with os.scandir(lang_pfad(offen.pop())) as eintraege:      # Größen kommen mit der Liste (auch am NAS)
                    for e in eintraege:
                        try:
                            if e.is_dir(follow_symlinks=False):
                                weg = e.name.startswith((".", "$RECYCLE", "System Volume Information"))
                                junction = hasattr(e, "is_junction") and e.is_junction()
                                if not weg and not junction and os.path.normcase(e.path) != sich:
                                    offen.append(e.path)
                            elif e.name.lower().endswith(E.ENDUNGEN):
                                dazu(e.stat(follow_symlinks=False))
                        except OSError:
                            continue
            except OSError:
                continue
    if hoechstens:
        groessen = sorted(groessen, reverse=True)[:hoechstens]
    braucht, frei = sum(groessen), freier_platz(ziel)
    return {"braucht": braucht, "frei": frei, "ganz": ganz,
            "reicht": frei is None or braucht + (PLATZ_RESERVE if braucht else 0) <= frei}


def sichere_original(pfad, bild_bearbeitet=False):
    """
    Kopiert das Bild vor der ersten Änderung in den Sicherungsordner (vorhandene Sicherung bleibt).
    Atomar: erst in eine temporäre Datei, Größe prüfen, dann umbenennen - eine abgebrochene Kopie trägt nie den
    endgültigen Namen. Schlägt die Sicherung fehl, wird eine Exception geworfen und das Bild NICHT geschrieben.
    bild_bearbeitet=True (Fotiqueta-Marker im Bild): Eine vorhandene Sicherung wird NIE ersetzt - das Bild ist
    schon verändert, die Sicherung ist das Original. (Eine halbe Kopie aus v10 kann nur bei einem noch
    unbearbeiteten Bild entstehen; nur dann wird sie repariert.)
    """
    ziel = lang_pfad(sicherungs_ziel(pfad))
    lp = lang_pfad(pfad)          # Schritt 200 (externe Prüfung): auch die QUELLE mit langem Pfad (über 260 Zeichen)
    if os.path.exists(ziel):
        if bild_bearbeitet or not ist_teilkopie(ziel, lp):
            return                        # gültige Sicherung vorhanden - das allererste Original bleibt
        ft_ausgabe.zeile(_mt_text("sicherung", "teilkopie", ziel=ziel), stufe="warnung")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    tmp = ziel + ".fotiqueta_tmp"
    try:
        kopiere_geprueft(lp, tmp)                  # Schritt 242: auch gegen Änderungen während des Kopierens
        os.chmod(tmp, 0o600)                       # Schritt 564: wie _sichere_fuer_lauf - ohne Schreibschutz, fest auf die Platte
        ft_zahlen.auf_platte(tmp, versuche=3)
        os.replace(tmp, ziel)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


# ---------------------------------------------------------------------------------------------------------------
# Sicherung JE LAUF (ab V26.11.20): Vor jedem Schreiben wird der aktuelle Stand des Bildes in den Ordner des Laufs
# kopiert -> jeder Lauf lässt sich exakt zurücknehmen (Reiter "Sicherungen").
#   <SICHERUNG_ORDNER>\Laeufe\<JJJJ-MM-TT_hh-mm-ss>\C\Fotos\2026\a.jpg    (voller Pfad wie bisher)
#   <SICHERUNG_ORDNER>\Laeufe\<...>\lauf.json      Kopf: Start, Ende, Bilderordner, Modell, Version
#   <SICHERUNG_ORDNER>\Laeufe\<...>\lauf.jsonl     je Bild eine Zeile: Original, KI-Protokoll-Eintrag VORHER
# Schritt 453: FORMAT UND AUFBAU NICHT ÄNDERN - auch „Nextcloud-Alben“ (eigenes Programm) legt hier Läufe ab und liest unsere:
# art "Nextcloud-Alben", im Kopf zusätzlich "vorgang"/"angaben", je Bild "ohne_protokoll" (KI-Protokoll nicht anfassen).
# Die erste Lauf-Sicherung eines Bildes ist sein Original. Sicherungen aus älteren Versionen (direkt unter
# SICHERUNG_ORDNER\C\...) bleiben gültig und werden weiter angezeigt.
# ---------------------------------------------------------------------------------------------------------------
LAEUFE_ORDNER = "Laeufe"


LAUF = None          # während eines schreibenden Laufs: {"id", "ordner", "kopf", "anzahl", "fotos"}

# Herkunft eines Laufs (Nutzer 28.11.2026: „woher die Sicherung kommt“) - steht im Kopf als "art" und in der
# Spalte „Art“ unter „Sicherungen“. Ältere Läufe ohne "art": foto_backups.lauf_art leitet sie aus "modell" ab.
ART_TAGGEN = "Fotos taggen"
ART_NEU_TAGGEN = "Problemfotos neu taggen"
ART_GESICHTER = "Gesichter zuordnen"
ART_TAGEDITOR = "Tag-Editor"
ART_ORDNERANGABEN = "Ordner-Angaben"   # Schritt 396: aus dem Fenster „Ordner-Angaben“ in die Fotos geschrieben
ART_TIERE = "Tiere zuordnen"         # Schritt 187
ART_ALBUMS = "Nextcloud-Alben"       # Schritt 456: Läufe des eigenständigen Programms „Fotiqueta Albums“ (dort festgelegt)
# Was Gesichter und Tag-Editor als "modell" in den Kopf schreiben (Schritt 163: an EINER Stelle - lauf_art erkennt
# daran auch ältere Läufe ohne "art")
MODELL_GESICHTER = "Gesichter"
MODELL_TAGEDITOR = "Tag-Editor"
MODELL_TIERE = "Tiere"


def lang_pfad(pfad):
    """Windows: Pfad in Langpfad-Schreibweise (\\\\?\\...) für Dateioperationen - Sicherungen enthalten den vollen
    Pfad des Fotos noch einmal und werden sonst bei tiefen Ordnern länger als 260 Zeichen (WinError 206)."""
    if os.name != "nt" or not pfad:
        return pfad
    p = os.path.abspath(pfad)
    if p.startswith("\\\\?\\"):
        return p
    if p.startswith("\\\\"):
        return "\\\\?\\UNC\\" + p[2:]
    return "\\\\?\\" + p


def lauf_kopf_speichern():
    tmp = os.path.join(LAUF["ordner"], "lauf.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(LAUF["kopf"], f, ensure_ascii=False, indent=1)
    ft_zahlen.ersetze_sicher(tmp, os.path.join(LAUF["ordner"], "lauf.json"))   # Schritt 268


def starte_lauf_sicherung(modell, schreibt_immer=False, art=None):
    """Legt die Kennung des Laufs fest. Der Ordner entsteht erst beim ersten geänderten Bild.
    schreibt_immer=True (Schritt 107): Aufrufer schreibt auf jeden Fall in die Fotos (z. B. Gesichter-Namen) -
    dann zählt der Modus im Reiter „Fotos taggen“ (Vergleich / Nur analysieren) nicht.
    art: Herkunft des Laufs (ART_…), Standard ART_TAGGEN."""
    global LAUF
    LAUF = None
    if not ((schreibt_immer or E.schreibt_dateien()) and E.SICHERUNG_ERSTELLEN and E.SICHERUNG_ORDNER):
        return
    kennung = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    basis = os.path.join(E.SICHERUNG_ORDNER, LAEUFE_ORDNER)
    ordner, n = os.path.join(basis, kennung), 1
    while os.path.exists(ordner):
        n += 1
        ordner = os.path.join(basis, f"{kennung}_{n}")
    LAUF = {"id": os.path.basename(ordner), "ordner": ordner, "anzahl": 0, "angelegt": False, "fotos": {},
            "kopf": {"id": os.path.basename(ordner), "start": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                     "ende": None, "bild_ordner": E.BILD_ORDNER, "modell": modell, "art": art or ART_TAGGEN,
                     "version": E.VERSION,
                     "zurueckgenommen": None}}


def beende_lauf_sicherung():
    global LAUF
    if LAUF and LAUF["angelegt"]:
        LAUF["kopf"]["ende"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        LAUF["kopf"]["anzahl"] = LAUF["anzahl"]
        try:
            lauf_kopf_speichern()
        except OSError as e:
            ft_ausgabe.zeile(_mt_text("hinweise", "sicherung_abschluss", fehler=e), stufe="warnung")   # Schritt 235
    LAUF = None


def _lauf_zeile(daten):
    with open(os.path.join(LAUF["ordner"], "lauf.jsonl"), "a", encoding="utf-8") as f:
        f.write("\n" + json.dumps(daten, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def sichere_fuer_lauf(pfad, ki_vorher, protokoll_pfad, schluessel):
    """Stand VOR diesem Lauf sichern (atomar). Wirft eine Exception, wenn das nicht gelingt - dann wird das Bild
    NICHT geschrieben. Schritt 393: SicherungPlatzFehlt, wenn danach weniger als PLATZ_RESERVE frei wäre oder das
    Laufwerk voll ist - der Aufrufer hört dann auf (LAUF["platz_fehlt"] trägt die Meldung)."""
    frei = freier_platz(LAUF["ordner"])
    try:
        groesse = os.path.getsize(lang_pfad(pfad))
    except OSError:
        groesse = 0                                         # die Kopie selbst meldet den Fehler
    try:
        if frei is not None and frei - groesse < PLATZ_RESERVE:
            raise _platz_fehlt(LAUF["ordner"])
        _sichere_fuer_lauf(pfad, ki_vorher, protokoll_pfad, schluessel)
    except OSError as e:
        voll = e.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)) or \
            getattr(e, "winerror", None) in _PLATZ_WINFEHLER
        if not isinstance(e, SicherungPlatzFehlt) and not voll:
            raise
        if voll:
            e = _platz_fehlt(LAUF["ordner"])
        LAUF["platz_fehlt"] = str(e)
        raise e


def _lauf_ordner_anlegen():
    """Schritt 454: Der Ordner entsteht erst beim ersten Foto. Hat inzwischen ein anderes Programm („Nextcloud-Alben“) einen
    Lauf mit derselben Sekunde angelegt, bekommt unserer eine Nummer - sonst schrieben beide in dieselbe lauf.json."""
    if LAUF.get("eigener_ordner"):                           # schon angelegt, nur der Kopf scheiterte
        return
    stamm, n = re.sub(r"(_\d\d-\d\d-\d\d)_\d+$", r"\1", LAUF["ordner"]), 1
    while True:
        try:
            os.makedirs(LAUF["ordner"])
            break
        except FileExistsError:
            n += 1
            LAUF["ordner"] = f"{stamm}_{n}"
    LAUF["id"] = LAUF["kopf"]["id"] = os.path.basename(LAUF["ordner"])
    LAUF["eigener_ordner"] = True


def _sichere_fuer_lauf(pfad, ki_vorher, protokoll_pfad, schluessel):
    if not LAUF["angelegt"]:
        _lauf_ordner_anlegen()
        lauf_kopf_speichern()
        LAUF["angelegt"] = True
    ziel = sicherungs_ziel(pfad, LAUF["ordner"])
    lz = lang_pfad(ziel)
    # Schritt 512: je Lauf zählt nur die ERSTE Sicherung eines Fotos - eine zweite hielte den schon geänderten Stand fest.
    # LAUF["fotos"]: {Foto: True = Sicherung darf verworfen werden}; nach dem zweiten Aufruf False, weil das Foto dann
    # schon geändert sein kann. Kommt im normalen Ablauf nicht vor (jeder Lauf geht jedes Foto einmal durch).
    fotos, foto = LAUF.setdefault("fotos", {}), os.path.normcase(os.path.abspath(pfad))
    schon_gesichert = foto in fotos
    if schon_gesichert:
        fotos[foto] = False
        if os.path.isfile(lz):
            return
    os.makedirs(os.path.dirname(lz), exist_ok=True)
    tmp = lz + ".fotiqueta_tmp"
    try:
        kopiere_geprueft(lang_pfad(pfad), tmp)     # Schritt 242: auch gegen Änderungen während des Kopierens
        os.chmod(tmp, 0o600)                      # Schreibschutz des Bildes nicht übernehmen (unter Windows wirkt chmod nur auf diesen Schreibschutz - Rechte setzt es nicht)
        # Schritt 512: Pflicht wie beim Protokoll des Laufs (_lauf_zeile) - gleich danach wird das Foto geändert. Erst nach
        # chmod: eine schreibgeschützte Kopie lässt sich nicht zum Schreiben öffnen
        ft_zahlen.auf_platte(tmp, versuche=3)
        os.replace(tmp, lz)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    _lauf_zeile({"original": os.path.abspath(pfad), "sicherung": os.path.relpath(ziel, LAUF["ordner"]),
                 "protokoll": protokoll_pfad, "schluessel": schluessel, "ki_vorher": ki_vorher})
    if not schon_gesichert:
        fotos[foto] = True
        LAUF["anzahl"] += 1


def verwirf_lauf_sicherung(pfad):
    """Schreiben ist gescheitert, das Bild ist unverändert -> seine Lauf-Sicherung wird nicht gebraucht.
    Schritt 512: erst der Vermerk, dann löschen - scheitert der Vermerk (Platte voll), bleibt die Sicherung einfach liegen.
    Vorher stand das Foto dann ohne Sicherung im Lauf, und „Zurücknehmen“ meldete jedes Mal einen Fehler."""
    try:
        fotos, foto = LAUF.get("fotos", {}), os.path.normcase(os.path.abspath(pfad))
        if not fotos.get(foto):           # nicht (mehr) gesichert oder schon einmal geändert - Sicherung nicht anfassen
            return
        ziel = lang_pfad(sicherungs_ziel(pfad, LAUF["ordner"]))
        _lauf_zeile({"original": os.path.abspath(pfad), "verworfen": True})
        del fotos[foto]
        LAUF["anzahl"] -= 1
        if os.path.exists(ziel):
            os.remove(ziel)
    except (OSError, RuntimeError):
        pass
