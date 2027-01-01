"""Fotiqueta: „Ordner prüfen“ (Schritt 430) - was ist vor dem Taggen zu tun? Nur lesend.

Nutzer 17.12.2026: „Ich habe erst im Nachhinein beim Taggen gemerkt, dass keines der Fotos GPS Infos hatte … Also
Dateinamen, Tags, doppelte Fotos und GPS Daten VOR dem Lauf auslesen und eine Empfehlung abgeben.“

ordner_pruefen() liefert nur Zahlen und Listen (ohne Oberfläche testbar), pruefung_punkte() macht daraus die Zeilen der
Seite „Ordner prüfen“ in der Reihenfolge der Arbeit (gui_seite_pruefen zeigt sie an). Ändert nie etwas; Dateien, die nur
in der Cloud liegen, werden nicht geöffnet (Öffnen würde sie herunterladen).
"""
import os
import json
import time
import hashlib
from collections import defaultdict
import dateinamen_bereinigen as db
import ft_ausgabe
import ft_exiftool
import ft_nacharbeiten
import ft_ordnerangaben
import ft_sprache
import ft_tageditor
import ft_tags
import ft_zahlen

PRUEFUNG_WAS = "ordner_pruefen"              # Kennung der Fortschrittszeilen
PRUEFUNG_DATEI = "Pruefung.json"            # Schritt 529: letztes Ergebnis, im Protokollordner des Bilderordners
PRUEFUNG_PHASEN = 3                          # Dateien ansehen, Doppelte vergleichen, Fotos lesen - EIN Balken (426/441)


def _op_text(*pfad, **werte):
    """Texte der Prüfung (sprachen\\<kürzel>\\seite_pruefen.json)."""
    return ft_sprache.text("seite_pruefen", *pfad, **werte)


# ------------------------------------------------------------------ gleiches Bild, auch mit anderen Tags
def _pruefsummen(pfad, ab):
    """(Prüfsumme der ganzen Datei ohne Schreibzeit, Prüfsumme nur des Bildes ab Stelle ab) - in einem Durchgang."""
    with open(pfad, "rb") as f:
        ganz = hashlib.md5(db.ohne_schreibzeit(f.read(ab)))        # Schritt 447: Kopf mit den Tags
        bild = hashlib.md5()
        for block in iter(lambda: f.read(1 << 20), b""):
            ganz.update(block)
            bild.update(block)
    return ganz.hexdigest(), bild.hexdigest()


def doppelte_finden(pfade, abbruch=None, fortschritt=None, ansehen=None):
    """-> (gleich, aehnlich): Listen [(Datei, die Datei, die bleiben würde)]. gleich = bis auf die Schreibzeit (447), aehnlich = dasselbe
    JPEG-Bild mit anderen Tags. Gelesen wird nur, wo die Größe des Bildteils übereinstimmt. ansehen(nr, gesamt): Stand
    beim ersten Durchgang (jede Datei kurz öffnen - dauert auf einem NAS), fortschritt beim Vergleichen -
    Schritt 481: fortschritt(nr, gesamt, gelesene_bytes, alle_bytes), die Restzeit richtet sich nach den Bytes (ein
    großes Video dauert hundertmal so lang wie ein Foto)."""
    gruppen = defaultdict(list)
    for nr, p in enumerate(pfade, 1):
        if abbruch and abbruch():
            raise ft_exiftool.ExifToolAbgebrochen(_op_text("gestoppt"))
        if ansehen:
            ansehen(nr, len(pfade))
        try:
            groesse = os.path.getsize(p)
            ab = db.jpeg_bilddaten_ab(p) if p.lower().endswith(db.JPEG_ENDUNGEN) else None
        except OSError:
            continue
        if groesse:
            gruppen[("bild", groesse - ab) if ab else ("datei", groesse)].append((p, ab or 0, groesse))
    kandidaten = [k for liste in gruppen.values() if len(liste) > 1 for k in liste]
    nach_bild = defaultdict(list)
    alle_bytes, fertig_bytes = sum(k[2] for k in kandidaten), 0
    for nr, (p, ab, groesse) in enumerate(kandidaten, 1):
        if abbruch and abbruch():
            raise ft_exiftool.ExifToolAbgebrochen(_op_text("gestoppt"))
        try:
            ganz, bild = _pruefsummen(p, ab)
        except OSError:
            continue
        nach_bild[bild].append((p, ganz))
        fertig_bytes += groesse
        if fortschritt:
            fortschritt(nr, len(kandidaten), fertig_bytes, alle_bytes)
    gleich, aehnlich = [], []
    for liste in nach_bild.values():
        liste.sort(key=lambda e: ft_nacharbeiten._behalten_reihenfolge(e[0]))
        erste = {}                                          # Prüfsumme der Datei -> die Datei, die bleibt
        for p, ganz in liste:
            if ganz in erste:
                gleich.append((p, erste[ganz]))
            else:
                if erste:
                    aehnlich.append((p, liste[0][0]))
                erste[ganz] = p
    return sorted(gleich), sorted(aehnlich)


# ------------------------------------------------------------------ Prüfung
def ordner_pruefen(ordner, namen_zaehlen=None, nur_angaben=None, abbruch=None):
    """Den Bilderordner samt Unterordnern prüfen -> dict mit Zahlen und Listen (siehe unten).
    namen_zaehlen(ordner) = Dateinamen, die „Ordner bereinigen“ ändern würde: Anzahl oder (noch nicht, schon getaggt); nur_angaben(meta, angaben) = hat das Foto nur
    die Ordner-Angaben (zählt dann nicht als getaggt). Beides kommt vom Aufrufer (andere Module)."""
    z = ft_zahlen.zahl
    ordner = os.path.abspath(ordner)
    letzte = [0.0]
    teil = {"nr": 0, "start": time.time(), "uhr": ft_zahlen.Restzeit()}

    def start(phase, schl):
        letzte[0] = 0.0
        teil.update(nr=phase, start=time.time(), uhr=ft_zahlen.Restzeit())   # Schritt 469: Restzeit je Teil
        ft_ausgabe.zeile(_op_text("lauf", schl), art="aufgabe", was=PRUEFUNG_WAS, teil="start", phase=(phase, PRUEFUNG_PHASEN))

    def stand(schl, nr, gesamt, b_fertig=None, b_gesamt=None):
        jetzt = time.time()
        if nr < gesamt and jetzt - letzte[0] < 0.25:
            return
        letzte[0] = jetzt
        text = _op_text("lauf", schl + "_stand", nr=z(nr), gesamt=z(gesamt))
        # Schritt 469 (Nutzer 19.12.2026: „bei Ordner prüfen gibt es keine Restzeit“): Teil x von 3 und die Restzeit
        # dieses Teils (die Teile dauern sehr verschieden - eine Zeit für alles wäre geraten)
        if nr < gesamt:
            text += " · " + _op_text("lauf", "teil", nr=teil["nr"] + 1, gesamt=PRUEFUNG_PHASEN)
            if jetzt - teil["start"] >= 3:
                # Schritt 481 (Nutzer 19.12.2026: „wieder ‚ewiges‘ gleich fertig“): beim Vergleichen nach Bytes - nach
                # Anzahl sagten 700 kleine Fotos „gleich fertig“, obwohl noch die großen Videos kamen
                fertig, alle = (b_fertig, b_gesamt) if b_gesamt else (nr, gesamt)
                text += " · " + ft_zahlen.restzeit_text(teil["uhr"].schaetze(jetzt - teil["start"], fertig, alle))
        ft_ausgabe.zeile(text, art="aufgabe", was=PRUEFUNG_WAS, teil=None, nr=nr, gesamt=gesamt)

    if abbruch is not None:                                 # Schritt 483: Zeit einer Pause zählt nicht zur Restzeit
        frage = abbruch

        def abbruch():
            t0 = time.time()
            antwort = frage()
            dauer = time.time() - t0
            if dauer > 0.5:                                  # hat gewartet (Pause) - die Uhr des Teils rückt mit
                teil["start"] += dauer
                teil["uhr"] = ft_zahlen.Restzeit()
            return antwort

    def ansehen(nr, gesamt):                                # Schritt 441: auf einem NAS stand hier lange nichts
        stand("dateien", nr, gesamt)
        if nr == gesamt:
            start(1, "doppelte")
    start(0, "dateien")
    namen = namen_zaehlen(ordner) if namen_zaehlen else 0
    namen, namen_getaggt = namen if isinstance(namen, tuple) else (namen, 0)

    def lokal(p):
        try:
            return not ft_nacharbeiten._nur_online(os.stat(p))
        except OSError:
            return False
    sicherung = ft_tageditor._editor_im_sicherungsordner
    medien = [p for p in ft_nacharbeiten._medien_dateien(ordner) if not sicherung(p)]
    fotos = ft_tageditor.editor_dateien(ordner, mit_unter=True, abbruch=abbruch)
    vergleichen = [p for p in medien if lokal(p)]
    gleich, aehnlich = doppelte_finden(vergleichen, abbruch,
                                       lambda n, g, bf, bg: stand("doppelte", n, g, bf, bg), ansehen)
    start(2, "fotos")
    hier = [p for p in fotos if lokal(p)]
    ft_ordnerangaben.ordner_angaben_cache_leeren()
    infos = ft_tageditor.editor_lies_dateien(hier, abbruch, lambda n, g, _teil: stand("fotos", n, g))
    ohne_gps = ohne_ort = getaggt = 0
    je_ordner = defaultdict(int)
    for p, info in infos.items():
        angaben = ft_ordnerangaben.ordner_angaben_fuer_foto(p)
        if ft_tags.hat_sach_tags_oder_beschreibung(info["meta"]) and not (nur_angaben and nur_angaben(info["meta"], angaben)):
            getaggt += 1
        if not info["gps"]:
            ohne_gps += 1
            if not any((info["ort"] or {}).values()) and not ft_ordnerangaben.ordner_angaben_ort(angaben):
                ohne_ort += 1
                je_ordner[os.path.relpath(os.path.dirname(p), ordner)] += 1
    je_pfad = {os.path.normcase(os.path.normpath(p)): i for p, i in infos.items()}
    info_von = lambda p: je_pfad.get(os.path.normcase(os.path.normpath(p)))
    voll = []
    if aehnlich:                                            # Schritt 530: die Fassung mit den meisten Angaben bleibt
        try:
            aehnlich, voll = ft_nacharbeiten.aehnlich_ordnen(
                aehnlich, ft_nacharbeiten.angaben_lesen([p for paar in aehnlich for p in paar], abbruch))
        except ft_exiftool.ExifToolAbgebrochen:
            raise
        except Exception:                                   # nicht lesbar: Reihenfolge nach dem Namen, nichts „vollständig“
            pass
    unterschiede = {a: paar_unterschiede(info_von(a), info_von(b)) for a, b in aehnlich}
    return {"ordner": ordner, "unterschiede": unterschiede, "fotos": len(infos), "nur_online": len(fotos) - len(hier), "namen": namen,
            "medien": len(medien),                  # Schritt 501: so viele Fotos/Videos wurden auf Doppelte verglichen
            "verglichen": len(vergleichen),         # Schritt 523, Nachtrag: ohne Dateien, die nur in der Cloud liegen
            "namen_getaggt": namen_getaggt,
            "gleich": gleich, "aehnlich": aehnlich, "vollstaendig": voll, "ohne_gps": ohne_gps, "ohne_ort": ohne_ort,
            "ohne_ort_ordner": sorted(je_ordner.items(), key=lambda e: (-e[1], e[0].lower())), "getaggt": getaggt}


def pruefung_duplikate_uebernehmen(e):
    """Schritt 501 (Nutzer 20.12.2026: „Sollte das nicht sofort auf ‚Nacharbeiten‘ springen?“): die gleichen Dateien
    dieses Prüfergebnisses für „Nacharbeiten“ übernehmen (Duplikate.csv, Herkunft „pruefen“) statt sie mit „Duplikate
    suchen“ ein zweites Mal zu suchen - die Prüfung vergleicht schon über alle Ordner. Rückgabe (Anzahl, Angaben für
    Schritt 1 des Assistenten „Ordner bereinigen“). Erst beim Klick geschrieben: „Ordner prüfen“ selbst ändert nichts."""
    # Schritt 529: steht die Liste schon da (gleich nach der Prüfung geschrieben), gilt sie - samt „Diese behalten“
    offen = ft_nacharbeiten.offene_paare(e["ordner"])["gleich"] if e.get("uebernommen") else None
    n = len(offen) if offen else ft_nacharbeiten.duplikate_uebernehmen(e["ordner"], e.get("gleich") or [])
    return n, {"anzahl": n, "ueber": True, "gesucht": e.get("medien", 0), "online": 0, "aus_pruefung": True}


def pruefung_abschliessen(e):
    """Schritt 529 (Nutzer 28.12.2026: „ich muss immer wieder neu suchen - warum?“): gleich nach der Prüfung die Listen für
    „Nacharbeiten“ schreiben (die Zahl bei „Ordner bereinigen“ stimmt damit sofort) und das Ergebnis merken. In den Fotos
    ändert sich nichts. OSError, wenn der Protokollordner nicht beschreibbar ist."""
    ft_nacharbeiten.duplikate_uebernehmen(e["ordner"], e["gleich"])
    ft_nacharbeiten.aehnlich_uebernehmen(e["ordner"], e["aehnlich"], e.get("vollstaendig") or ())
    e = dict(pruefung_nachziehen(dict(e, uebernommen=True)), nachgezogen=False)
    pruefung_merken(e)
    return e


def pruefung_nachziehen(e):
    """Schritt 529: Doppelte nach Löschen/Abhaken in „Nacharbeiten“ nachführen statt „bitte erneut prüfen“."""
    st = ft_nacharbeiten.offene_paare(e["ordner"])

    def noch_da(paare):
        return [(a, b) for a, b in paare if ft_nacharbeiten.schluessel(a) not in st["geprueft"]
                and os.path.isfile(a) and os.path.isfile(b)]
    uebernommen = e.get("uebernommen")
    neu = {k: st[k] if uebernommen and st[k] is not None else noch_da(e[k]) for k in ("gleich", "aehnlich")}
    if all(sorted(neu[k]) == sorted(tuple(p) for p in e[k]) for k in neu):
        return e
    # Schritt 540 (Code-Prüfung): die Dateien merken statt nur zu zählen - sonst wuchs die Zahl bei jedem Zurücknehmen weiter
    alt = e.get("abgehakt_dateien") if "abgehakt_dateien" in e else st["abgehakt"] if e.get("abgehakt") else ()
    dazu = [ft_nacharbeiten.schluessel(a) for k in neu for a, _ in e[k]]
    abgehakt = sorted(p for p in {*alt, *dazu} if p in st["geprueft"] and os.path.isfile(p))
    return dict(e, **neu, vollstaendig=st["vollstaendig"], nachgezogen=True, abgehakt=len(abgehakt), abgehakt_dateien=abgehakt)


def _pruefung_pfad(ordner, anlegen=False):
    return os.path.join(db.ablage(ordner, anlegen=anlegen), PRUEFUNG_DATEI)


def pruefung_merken(e):
    """Ergebnis für den nächsten Start speichern (erst Hilfsdatei, dann ersetzen)."""
    pfad = _pruefung_pfad(e["ordner"], anlegen=True)
    with open(pfad + ".tmp", "w", encoding="utf-8", newline="") as f:
        json.dump(e, f, ensure_ascii=False)
    ft_zahlen.ersetze_sicher(pfad + ".tmp", pfad)


def pruefung_gemerkt(ordner):
    """Das gemerkte Ergebnis dieses Bilderordners, Doppelte auf dem heutigen Stand - None, wenn keines da oder unlesbar."""
    try:
        with open(_pruefung_pfad(ordner), encoding="utf-8") as f:
            e = json.load(f)
        if ft_nacharbeiten.schluessel(e["ordner"]) != ft_nacharbeiten.schluessel(ordner) or not e["zeit"] or not e["datum"]:
            return None
        for k in ("gleich", "aehnlich", "ohne_ort_ordner"):
            e[k] = [(a, b) for a, b in e[k]]
        pruefung_punkte(e)                                  # fehlt ein Feld, gilt die Datei nicht
        return pruefung_nachziehen(e)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError):
        return None


def paar_fotos(paare, hoechstens=50):
    """Schritt 446: alle Fotos dieser Paare, jedes einmal, Kopie und Gegenstück nebeneinander."""
    return list(dict.fromkeys(p for paar in paare[:hoechstens] for p in paar))


def gemeinsamer_ordner(pfade):
    """Der Ordner, in dem alle liegen (samt Unterordnern)."""
    ordner = {os.path.dirname(p) for p in pfade}
    return ordner.pop() if len(ordner) == 1 else os.path.commonpath(list(ordner))


def paar_unterschiede(a, b):
    """Schritt 448 (Nutzer 17.12.2026: „dann war die Meldung mit den verschiedenen Tags aber auch irreführend“): was bei zwei
    Fotos mit gleichem Bild wirklich verschieden ist -> Schlüssel; ["sonstiges"], wenn es keine der bekannten Angaben ist."""
    if not a or not b:
        return ["sonstiges"]
    menge = lambda i, k: {str(t).lower() for t in i.get(k) or ()}
    erg = [k for k in ("tags", "alben", "personen") if menge(a, k) != menge(b, k)]
    erg += [k for k in ("beschreibung", "ort", "gps") if (a.get(k) or None) != (b.get(k) or None)]
    return erg or ["sonstiges"]


def _paare_text(paare, ordner, hoechstens=3, unterschiede=None):
    """„a.jpg = b.jpg“ je Zeile, gekürzt; unterschiede {a: Schlüssel} (Schritt 448) -> „… · verschieden: Tags, Ort“."""
    def zusatz(a):
        u = (unterschiede or {}).get(a)
        return " · " + _op_text("verschieden", liste=", ".join(_op_text("unterschied", k) for k in u)) if u else ""
    teile = [f"{os.path.relpath(a, ordner)}  =  {os.path.relpath(b, ordner)}{zusatz(a)}" for a, b in paare[:hoechstens]]
    if len(paare) > hoechstens:
        teile.append(_op_text("weitere", anzahl=len(paare) - hoechstens))
    return "\n".join(teile)


def pruefung_punkte(e, ohne_ki=False):
    """Zeilen des Ergebnisses in der Reihenfolge der Arbeit: {"schl", "stufe" (offen/ok/info), "titel", "text",
    "aktion" (Schlüssel des Knopfs oder None), "ziel"}."""
    punkte = []

    def punkt(schl, stufe, text="", aktion=None, ziel=None, **werte):
        punkte.append({"schl": schl, "stufe": stufe, "titel": _op_text("punkte", schl, stufe, **werte), "text": text,
                       "aktion": aktion, "ziel": ziel})
    if not e["fotos"]:
        # Schritt 523: nur Videos im Ordner - gefundene Duplikate und Namen fehlten hier, da stand nur „Keine Fotos …“
        if e["gleich"]:
            punkt("doppelt", "offen", _paare_text(e["gleich"], e["ordner"]), "duplikate", anzahl=len(e["gleich"]))
        elif e.get("abgehakt"):
            punkt("doppelt", "info", anzahl=e["abgehakt"])
        elif e.get("verglichen"):                           # nur, wenn wirklich etwas verglichen wurde (Cloud-Dateien)
            punkt("doppelt", "ok")
        if e["namen"]:
            punkt("namen", "offen", aktion="bereinigen", anzahl=e["namen"])
        if e["nur_online"]:                                 # Schritt 441: hier stand „Keine Fotos in diesem Ordner gefunden“
            punkt("online", "info", anzahl=e["nur_online"])
        else:
            punkt("fotos", "info")
        return punkte
    n = len(e["gleich"])
    if n:
        punkt("doppelt", "offen", _paare_text(e["gleich"], e["ordner"]), "duplikate", anzahl=n)
    elif not e["aehnlich"]:
        if e.get("abgehakt"):                               # Schritt 529: „keine“ stimmte nicht, sie sind nur abgehakt
            punkt("doppelt", "info", anzahl=e["abgehakt"])
        else:
            punkt("doppelt", "ok")
    if e["aehnlich"]:
        punkt("aehnlich", "offen", _paare_text(e["aehnlich"], e["ordner"], unterschiede=e.get("unterschiede")),
              "paare_vergleichen", anzahl=len(e["aehnlich"]))
        # Schritt 530: verglichen und gelöscht wird in „Nacharbeiten“, der Tag-Editor bleibt als zweiter Knopf
        punkte[-1]["zweite"] = ("paar_ansehen", paar_fotos(e["aehnlich"]))
    namen_getaggt = e.get("namen_getaggt", 0)
    if e["namen"]:
        punkt("namen", "offen", _op_text("namen_dazu", anzahl=namen_getaggt) if namen_getaggt else "", "bereinigen",
              anzahl=e["namen"])
    elif namen_getaggt:                                     # Schritt 441: hier stand „Dateinamen sind in Ordnung“
        punkt("namen", "info", aktion="bereinigen", anzahl=namen_getaggt)
    else:
        punkt("namen", "ok")
    if e["ohne_ort"]:
        liste = e["ohne_ort_ordner"]
        text = ""
        if len(liste) > 1:
            teile = [f"{_op_text('dieser') if o == '.' else o} ({ft_zahlen.zahl(a)})" for o, a in liste[:3]]
            text = " · ".join(teile) + (" · " + _op_text("weitere_ordner", anzahl=len(liste) - 3) if len(liste) > 3 else "")
        # Schritt 434 (Nutzer 17.12.2026: „Werden dann die vorhandenen GPS Daten überschrieben?“)
        text = "\n".join(t for t in (_op_text("ort_hinweis"), text) if t)
        punkt("ort", "offen", text, "angaben", os.path.normpath(os.path.join(e["ordner"], liste[0][0])),
              anzahl=e["ohne_ort"], gesamt=ft_zahlen.zahl(e["fotos"]))
    else:
        punkt("ort", "ok")
    offen = e["fotos"] - e["getaggt"]
    if offen:
        punkt("tags", "info", aktion=None if ohne_ki else "taggen", anzahl=offen, gesamt=ft_zahlen.zahl(e["fotos"]))
    else:
        punkt("tags", "ok")
    if e["nur_online"]:
        punkt("online", "info", anzahl=e["nur_online"])
    return punkte


def pruefung_empfehlung(punkte):
    """Ein Satz: was zuerst, was danach. -> (Text, "offen"/"ok")."""
    schritte = [_op_text("empfehlung", "schritt", p["schl"]) for p in punkte if p["stufe"] == "offen"]
    schritte = list(dict.fromkeys(schritte))             # „Doppelte löschen“ nur einmal (gleich und gleiches Bild)
    if not schritte:
        offen = any(p["schl"] == "tags" and p["stufe"] == "info" for p in punkte)
        return _op_text("empfehlung", "taggen" if offen else "fertig"), "ok"
    danach = any(p["schl"] == "tags" and p["stufe"] == "info" for p in punkte)
    kette = schritte + ([_op_text("empfehlung", "schritt", "tags")] if danach else [])
    if len(kette) == 1:
        return _op_text("empfehlung", "allein", a=kette[0]), "offen"
    return _op_text("empfehlung", "kette", a=kette[0], rest=_op_text("empfehlung", "dann").join(kette[1:])), "offen"
