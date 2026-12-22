"""Fotiqueta: Texte für Meldungen, Zusammenfassungen und die Ausgabe (ohne Fenster testbar).

Teil der Oberfläche (Fotiqueta.py) - seit Schritt 149 ein eigenes Modul. Namen anderer Module werden
als gui_modul.NAME angesprochen (jeder Name steht in genau einem Modul), damit Änderungen von Tests über die
Startdatei (gui.NAME = ...) überall ankommen.
"""
import os
import re
import json
import Fotiqueta_kern as ft
import dateinamen_bereinigen as db     # Reiter "Ordner bereinigen": Dateinamen bereinigen, alte Berichte aufräumen
import ft_zahlen                       # Tausenderpunkt in der Anzeige (Schritt 66)
import ft_ausgabe                      # Schritt 211: Ausgabezeilen mit Kennung
import ft_gesichter                    # Gesichtserkennung (Schritt 71): Fenster „Gesichter“, Reiter „Gesichter“
import ft_tiere                        # Haustiere (Schritt 187): Start-Rückfrage nennt die Tiersuche
import ft_ordnerangaben                # Ordner-Angaben: feste Tags + Ort je Ordner (Schritt 114)
import ft_alben                        # Schritt 425: Anzeige der Album-Namen („Urlaub › Urlaub Strand“)
import ft_sprache                      # Schritt 221: Anzeigetexte (Mehrsprachigkeit, Regel 8)


def _tx_text(*pfad, **werte):
    """Schritt 221 (Regel 8): gemeinsame Texte der Oberfläche (Datei sprachen\\<sprache>\\texte.json)."""
    return ft_sprache.text("texte", *pfad, **werte)


def ergebnis_zeile(text):
    """„Ergebnis: …“ in der Sprache des Programms."""
    return _tx_text("ergebnis_zeile", text=text)


def bereinigen_vorschlag(ordner):
    """Anzahl aus bereinigen_zahlen: nur noch nie getaggte Dateien (Tipp vor dem Lauf, Seitenleiste)."""
    return bereinigen_zahlen(ordner)[0]


def bereinigen_zahlen(ordner):
    """Schritt 99 (nur lesend): Wie viele NOCH NIE GETAGGTE Bild-/Videodateien würde „Ordner bereinigen“ umbenennen?
    Schritt 100: je Foto geprüft - es zählt nur, wer in keinem KI-Protokoll (im Ordner der Datei oder darüber) steht.
    Vorher galt der ganze Ordner als getaggt, sobald darüber irgendein KI-Protokoll lag (z. B. von einem Lauf über den
    Oberordner) - dann kam der Tipp nie. Ohne Inhaltsvergleich, damit die Rückfrage schnell kommt.
    Schritt 441: -> (noch nie getaggt, schon getaggt) - „Ordner prüfen“ nennt beides."""
    geladen, oberhalb = {}, {}

    def schluessel(o):                                     # KI-Protokoll eines Ordners: Menge der Schlüssel
        if o not in geladen:
            p = os.path.join(o, db.PROTOKOLL)
            try:
                with open(p, encoding="utf-8-sig") as f:              # Schritt 259: auch mit BOM
                    daten = json.load(f)
                geladen[o] = {os.path.normcase(k) for k in (daten if isinstance(daten, dict) else {})}
            except (OSError, ValueError, RecursionError):
                geladen[o] = set()
        return geladen[o]

    def protokoll_ordner(o):                               # Ordner mit KI-Protokoll: o selbst und alle darüber
        if o not in oberhalb:
            oben = os.path.dirname(o)
            darueber = protokoll_ordner(oben) if oben != o else []
            oberhalb[o] = ([o] if os.path.isfile(os.path.join(o, db.PROTOKOLL)) else []) + darueber
        return oberhalb[o]

    try:
        anzahl = getaggt = 0
        for wurzel, unterordner, dateien in os.walk(os.path.abspath(ordner)):
            unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))
                              and not ft_zahlen.ist_verknuepfung(os.path.join(wurzel, u))]     # Schritt 504
            for d in dateien:
                basis, ext = os.path.splitext(d)
                if ext.lower() not in db.BILD_VIDEO or db.SYNC_KONFLIKT.search(basis) \
                        or db.neuer_basisname(basis)[0] + ext == d:
                    continue
                voll = os.path.join(wurzel, d)
                if not any(os.path.normcase(os.path.relpath(voll, po)) in schluessel(po)
                           for po in protokoll_ordner(wurzel)):
                    anzahl += 1
                else:
                    getaggt += 1
        return anzahl, getaggt
    except Exception:
        return 0, 0


def lern_ergebnis(gelesen, zu_lernen, gesamt, personen):
    """Schritt 111: Ergebniszeile von „Namen lernen“ - nennt die WIRKLICH gelesenen Fotos (vorher stand beim Stoppen
    „3.135 Fotos neu gelesen“, obwohl kein Foto gelesen war)."""
    z = ft_zahlen.zahl
    text = _tx_text("lern", "sammlung", gesichter=_tx_text("lern", "gesichter", anzahl=gesamt),
                    personen=_tx_text("lern", "personen", anzahl=personen))
    if zu_lernen is None:
        return text + _tx_text("lern", "gestoppt_einlesen")
    if gelesen < zu_lernen:
        return text + _tx_text("lern", "teilweise", gelesen=z(gelesen), zu_lernen=z(zu_lernen))
    if not zu_lernen:
        return text + _tx_text("lern", "keine")
    return text + _tx_text("lern", "neu", anzahl=gelesen)


def ordner_angaben_hinweis_start(ordner):
    """Schritt 114: Zeile für die Start-Rückfrage, wenn Ordner-Angaben gelten (sonst leer)."""
    try:
        liste = ft_ordnerangaben.ordner_angaben_liste(ordner)
    except OSError:
        return ""
    if not liste:
        return ""
    # Schritt 284: Eintrag der Häkchen-Liste - ohne Leerzeile davor
    if len(liste) == 1:
        a = liste[0][1]
        teile = ([_tx_text("ordner_angaben", "tags", tags=", ".join(a["tags"]))] if a["tags"] else []) + \
            ([_tx_text("ordner_angaben", "alben", alben=", ".join(ft_alben.album_anzeige_lang(k) for k in a["alben"]))]
             if a.get("alben") else []) + \
            ([_tx_text("ordner_angaben", "ort", ort=ft_ordnerangaben.ordner_angaben_ort_text(a))]
             if ft_ordnerangaben.ordner_angaben_ort(a) else []) + \
            ([_tx_text("ordner_angaben", "entfernt", alben=", ".join(                      # Schritt 394
                ft_alben.album_anzeige_lang(k) for k in a["alben_entfernt"]))] if a.get("alben_entfernt") else [])
        return _tx_text("ordner_angaben", "einer", teile="; ".join(teile)).strip()
    return _tx_text("ordner_angaben", "mehrere", anzahl=ft_zahlen.zahl(len(liste))).strip()


# Schritt 151, Nachtrag 2: ein Hinweistext für Knopf, Rahmen im Tag-Editor und Seite „Tag-Editor“
FESTE_TAGS_HINWEIS = _tx_text("feste_tags_hinweis")


def alle_tags_hinweis_start():
    """Schritt 124: deutliche Warnung in der Start-Rückfrage, wenn „ALLE vorhandenen Tags ersetzen“ an ist."""
    if not ft.ALLE_TAGS_ERSETZEN:
        return ""
    return _tx_text("alle_tags_start").strip()          # Schritt 284: eigener roter Kasten, ohne Leerzeilen davor


def _suche_frage(art, offen, gesamt, je_foto):
    """Schritt 128/188: Rückfrage vor dem Öffnen von „Gesichter zuordnen“ bzw. „Tiere zuordnen“ (art = Schlüssel)."""
    minuten = round(offen * je_foto / 60)                      # etwa 0,3 bzw. 0,12 s je Foto (Prozessor)
    dauer = (_tx_text("suche_frage", "kurz") if minuten < 1
             else _tx_text("suche_frage", "dauer", zeit=ft_zahlen.minuten_text(minuten)))
    satz = ft_sprache.eintrag("texte", "suche_frage", art)
    vorlage = (satz["eins"] if offen == 1 else satz["mehr"]) if ft_sprache.ist_mehrzahl_form(satz) else str(satz)
    # Schritt 285: ohne „Ja = … / Nein = …“ - die Knöpfe sind beschriftet (suche_frage_teile)
    return ft_sprache.fuellen(vorlage, offen=ft_zahlen.zahl(offen), dauer=dauer,
                              fotos=_tx_text("suche_frage", "fotos", anzahl=gesamt))


def suche_frage_teile(art, satz):
    """Schritt 285 (Nutzer 07.12.2026): Überschrift, Abschnitte und Knöpfe der Frage vor „Gesichter/Tiere zuordnen“ -
    (kopf, abschnitte, knopf_suchen, knopf_oeffnen)."""
    return (_tx_text("suche_frage", "kopf", art), [("info", satz), ("klein", _tx_text("suche_frage", "ohne"))],
            _tx_text("suche_frage", "suchen"), _tx_text("suche_frage", "oeffnen"))


def gesichter_suche_frage(offen, gesamt):
    """Schritt 128: Rückfrage vor dem Öffnen des Fensters „Gesichter“, wenn Fotos noch nicht durchsucht sind."""
    return _suche_frage("gesichter", offen, gesamt, 0.3)


def tiere_suche_frage(offen, gesamt):
    """Schritt 188: Rückfrage vor dem Öffnen des Fensters „Tiere zuordnen“, wenn Fotos noch nicht durchsucht sind."""
    return _suche_frage("tiere", offen, gesamt, 0.12)


def gesichter_hinweis_start():
    """Schritt 110/284: Eintrag der Start-Rückfrage (nur schreibende Läufe) - (an, Text): werden Gesichter mitgesucht?"""
    if not ft.GESICHTER_IM_LAUF:
        return False, _tx_text("gesichter_start", "text")
    ok, grund = ft_gesichter.verfuegbar()
    if not ok:
        return False, _tx_text("gesichter_start", "nicht_verfuegbar", grund=grund)
    return True, _tx_text("gesichter_start", "text")


def tiere_hinweis_start():
    """Schritt 187/284: Eintrag der Start-Rückfrage (nur schreibende Läufe) - (an, Text): werden Tiere mitgesucht?"""
    if not ft.TIERE_IM_LAUF:
        return False, _tx_text("tiere_start", "text")
    ok, grund = ft_tiere.verfuegbar()
    if not ok:
        return False, _tx_text("tiere_start", "nicht_verfuegbar", grund=grund)
    return True, _tx_text("tiere_start", "text")


def kurzer_pfad(pfad, teile=3):
    """Schritt 284: nur die letzten Ordner eines Pfads („…\\Foto-Test\\2026\\12“) - der volle steht im Hinweis."""
    stuecke = [s for s in re.split(r"[\\/]+", str(pfad or "")) if s]
    if len(stuecke) <= teile + 1:
        return str(pfad or "")
    return "…\\" + "\\".join(stuecke[-teile:])


START_IMMER = ("KI_TAGS_ERSETZEN", "KI_BESCHREIBUNG_ERSETZEN", "UNERWUENSCHTE_AUS_VORHANDENEN", "SYNONYME_AUF_VORHANDENE")
START_WENN_ABWEICHEND = ("BEREITS_GETAGGTE_UEBERSPRINGEN", "EXIFTOOL_MARKER_UEBERSPRINGEN",
                         "GLEICHES_MODELL_UEBERSPRINGEN", "PROBLEMBILDER_UEBERSPRINGEN")


def _feld_text(k):
    """Beschriftung einer Einstellung wie auf den Seiten (sprachen\\<k>\\einstellungen.json)."""
    return ft_sprache.text("einstellungen", "felder", k, "text")


def start_abschnitte(sicherung_text, ordner, sprache, umfang=None, probelauf=None, herunterfahren=False, tipp=""):
    """Schritt 284 (Nutzer 07.12.2026: „zuviel an Informationen … eine einfache Liste mit kleinen Haken“): Inhalt der
    Start-Rückfrage als Abschnitte für gui_dialoge.waehle_knopf. Ohne Modell (steht oben im Fenster), ohne
    Sicherungsordner und ohne Erklärungen in Klammern; Warnungen als farbige Kästen."""
    teile = [("info", sicherung_text), ("ordner", (_tx_text("start", "ordner", ordner=kurzer_pfad(ordner)), ordner))]
    if umfang:
        teile.append(("info", umfang))
    punkte = ([(True, probelauf)] if probelauf else []) + [
        (bool(ft.GPS_ZU_ORT_AUFLOESEN), _tx_text("start", "ort")),
        gesichter_hinweis_start(), tiere_hinweis_start()]
    # Schritt 285, Nachtrag 3 (Nutzer 07.12.2026: „Sollten hier nicht ALLE relevanten Optionen erwähnt werden?“):
    # immer, was vorhandene Inhalte ändert (das Dateidatum bleibt seit Schritt 286 immer erhalten - keine Option mehr);
    # nur bei Abweichung vom Standard, was man an den Dateien bzw. an der Auswahl der Fotos merkt. Beschriftung wie
    # im Programm (einstellungen.json), keine reine Technik (IPTC-Kürzung, KI-Parameter)
    punkte += [(bool(getattr(ft, k)), _feld_text(k)) for k in START_IMMER]
    punkte.append((bool(ft.ALLE_TAGS_ERSETZEN), _tx_text("start", "alle_tags")))
    import gui_einstellungen                    # erst hier: Vorgaben der Oberfläche
    punkte += [(bool(getattr(ft, k)), _feld_text(k)) for k in START_WENN_ABWEICHEND
               if bool(getattr(ft, k)) != bool(gui_einstellungen.STANDARD.get(k))]
    # Schritt 328 (Nutzer 13.12.2026, Bild der Start-Rückfrage): ob am Ende eine Lauf-Übersicht entsteht - nur mit
    # CSV-Bericht; ein Analyselauf schreibt keine
    if not ft.NUR_ANALYSIEREN:
        punkte.append((bool(ft.UEBERSICHT_ERSTELLEN and ft.CSV_EXPORTIEREN), _feld_text("UEBERSICHT_ERSTELLEN")))
    # Schritt 333: das Inhaltsverzeichnis entsteht in allen Modi (liest die Fotos am Ende)
    punkte.append((bool(ft.INHALTSVERZEICHNIS_ERSTELLEN), _feld_text("INHALTSVERZEICHNIS_ERSTELLEN")))
    feste = ordner_angaben_hinweis_start(ordner)
    if feste:
        punkte.append((True, feste))
    if herunterfahren:
        punkte.append((True, _tx_text("start", "herunterfahren")))
    teile.append(("punkte", punkte))
    teile.append(("sprache", _tx_text("start", "sprache", sprache=sprache)))
    warnung = alle_tags_hinweis_start()
    if warnung:
        teile.append(("fehler", warnung))
    if tipp:
        teile.append(("tipp", tipp))
    return teile


def start_text(teile):
    """Schritt 284: dieselben Abschnitte als einfacher Text (Ersatz und für Tests)."""
    zeilen = []
    for art, t in teile:
        if art == "ordner":
            zeilen.append(t[0])
        elif art == "punkte":
            zeilen += [("✓ " if an else "– ") + e for an, e in t]
        else:
            zeilen.append(t)
    return "\n".join(zeilen)


def sicherungs_hinweis_start(sicherung_an, sicherung_ordner):
    """Absatz zur Sicherung für die Rückfrage vor einem schreibenden Lauf: (Text, ohne_sicherung). Die erste Zeile ist
    die Überschrift. Ohne Sicherung muss klar sein, dass sich NICHTS wiederherstellen lässt (Schritt 52)."""
    if not sicherung_an:
        return _tx_text("sicherung_start", "aus"), True
    if not sicherung_ordner:
        return _tx_text("sicherung_start", "neben"), False
    return _tx_text("sicherung_start", "an"), False          # Schritt 284: ohne Pfad (steht unter „Sicherungen“)


def zusammenfassung_lauf(info, modus, sicherung_an, dauer="", gestoppt=False):
    """Text der Meldung am Ende eines Tagging-Laufs (muss mit OK bestätigt werden): (Titelzeile + Text, warnen).
    info: aus der Ausgabe gesammelt - ergebnis ('Ergebnis: …'), ansehen (Anzahl), gesichert (Anzahl Fotos),
    abbruch (Zeile), csv (Pfad). modus: 'normal', 'vergleich' oder 'analyse'."""
    teile, warnen = zusammenfassung_teile(info, modus, sicherung_an, dauer, gestoppt)
    return "\n\n".join(t for _, t in teile), warnen


def zusammenfassung_teile(info, modus, sicherung_an, dauer="", gestoppt=False):
    """Wie zusammenfassung_lauf, aber als Abschnitte [(art, text)] - der Dialog gestaltet sie je Art (Nutzer
    27.11.2026: „KEINER liest alles, wenn es nur EINFÄRBIGER Text ist“, Problemfotos gingen unter). Arten: kopf,
    ergebnis, abbruch, ansehen, modus, sicherung, sicherung_warn, ort, rechtschreibung, csv."""
    Z = "zusammenfassung"
    # Schritt 288 (Nutzer 07.12.2026, gestoppt nach 6 s): gestoppt, bevor ein Foto fertig war - nur sagen, dass nichts
    # verändert wurde (kein Modus-Satz, kein Verweis auf Berichte, die es nicht gibt)
    if gestoppt and not (info.get("ergebnis") or "").strip() and not any(
            info.get(k) for k in ("abbruch", "fehler", "aktualisiert", "ansehen", "gesichert")):
        return [("kopf", _tx_text(Z, "gestoppt_kopf", nach=_tx_text(Z, "nach", dauer=dauer) if dauer else "")),
                ("info", _tx_text(Z, "gestoppt_leer"))], False
    nach = _tx_text(Z, "nach", dauer=dauer) if dauer else ""
    # Schritt 288, Nachtrag (Nutzer 07.12.2026: „Grafik nicht wirklich gleich“): gestoppt immer „Lauf gestoppt nach …“
    teile = [("kopf", _tx_text(Z, "gestoppt_kopf", nach=nach) if gestoppt
              else _tx_text(Z, "kopf", nach=nach, gestoppt=""))]
    # Schritt 211: info["ergebnis"] ist nur noch Anzeigetext (ohne „Ergebnis:“ - aus der Kennung der Zeile); Fehler
    # und geänderte Fotos kommen als Zahlen (info["fehler"], info["aktualisiert"]) statt aus dem Text gelesen
    ergebnis = (info.get("ergebnis") or "").strip()
    teile.append(("ergebnis", ergebnis if ergebnis and info.get("ergebnis_ganz")
                  else _tx_text(Z, "ergebnis", text=ergebnis or _tx_text(Z, "keine"))))
    fehler = int(info.get("fehler") or 0)
    # Schritt 425 (Code-Durchsicht): auch Fotos, die ohne KI nur die Ordner-Angaben bekamen, sind verändert - sonst hieß
    # es „Es wurde kein Foto verändert“
    nachgetragen = int(info.get("nachgetragen") or 0)
    geaendert = int(info.get("aktualisiert") or 0) + nachgetragen
    warnen = bool(fehler or info.get("abbruch"))
    # Schritt 279 (Ampel, Nutzer 07.12.2026): rot = Fehler, gelb = bitte ansehen, grün = ohne Fehler abgeschlossen
    ansehen = int(info.get("ansehen") or 0)
    if not fehler and not ansehen and not info.get("abbruch") and not gestoppt:
        teile.append(("ok", _tx_text(Z, "ohne_fehler")))
    if nachgetragen:
        teile.append(("nachgetragen", _tx_text(Z, "nachgetragen", anzahl=nachgetragen)))
    if info.get("abbruch"):
        teile.append(("abbruch", info["abbruch"].strip()))
    if fehler:                                    # Fehler stehen auch in „Bitte ansehen“ - dort nur der Rest
        teile.append(("fehler", _tx_text(Z, "fehler", anzahl=fehler)))
        ansehen = max(0, ansehen - fehler)
    if ansehen:
        teile.append(("ansehen", _tx_text(Z, "ansehen_normal" if modus == "normal" else "ansehen",
                                          anzahl=ansehen)))
    if modus == "analyse":
        teile.append(("modus", _tx_text(Z, "analyse")))
    elif modus == "vergleich":
        teile.append(("modus", _tx_text(Z, "vergleich")))
    elif not geaendert and not info.get("gesichert"):
        teile.append(("modus", _tx_text(Z, "nichts")))
    elif info.get("gesichert"):
        teile.append(("sicherung", _tx_text(Z, "gesichert", anzahl=info["gesichert"])))
    elif not sicherung_an:
        warnen = True
        teile.append(("sicherung_warn", _tx_text(Z, "sicherung_aus", anzahl=geaendert)))
    else:
        teile.append(("sicherung", _tx_text(Z, "neben")))
    if info.get("ortsdaten"):                                         # Schritt 83
        teile.append(("ort", info["ortsdaten"]))
    if info.get("rechtschreibung"):                                   # Schritt 79
        teile.append(("rechtschreibung", info["rechtschreibung"]))
    if info.get("csv"):
        teile.append(("csv", _tx_text(Z, "csv", datei=os.path.basename(info["csv"]))))
    return teile, warnen


def ampel_stufe(teile, gestoppt=False):
    """Schritt 281, Nachtrag 3 (Nutzer 07.12.2026): Symbol und Überschrift der Zusammenfassung folgen der Ampel -
    rot = Fehler/Abbruch, gelb = bitte ansehen oder Rechtschreibung, blau = gestoppt, grün = ohne Fehler abgeschlossen."""
    arten = {art for art, _ in teile}
    if arten & {"fehler", "abbruch", "sicherung_warn"}:
        return "rot"
    if arten & {"ansehen", "rechtschreibung"}:
        return "gelb"
    # Schritt 288, Nachtrag (Nutzer 07.12.2026: „gestoppt immer blau“): Stoppen ist keine Warnung, nur Information
    return "info" if gestoppt else "gruen"


def laeufe_text(n, dativ=False):
    """'1 Lauf' / '3 Läufe' (Dativ: '3 Läufen') statt 'Lauf/Läufe'."""
    return _tx_text("laeufe_dativ" if dativ else "laeufe", anzahl=n)


def fotos_text_fuer_laeufe(laeufe):
    """'6 Fotos (9 Sicherungen)': Haben mehrere Läufe dieselben Fotos geändert, zählt jedes Foto nur einmal -
    die Summe der Sicherungen steht in Klammern. Ohne Überschneidung nur '9 Fotos'."""
    sicherungen = sum(l["anzahl"] for l in laeufe)
    verschieden = len({os.path.normcase(os.path.abspath(b["original"])) for l in laeufe for b in l.get("bilder", [])
                       if b.get("original")}) or sicherungen
    if verschieden < sicherungen:
        return _tx_text("fotos_sicherungen", fotos=_tx_text("fotos", anzahl=verschieden),
                        sicherungen=ft_zahlen.zahl(sicherungen))
    return _tx_text("fotos", anzahl=sicherungen)


def fortschritt_art(kennung):
    """Schritt 183: Art einer reinen Fortschrittszeile (z. B. ("gesichter_lernen", "namen_einlesen")) - oder None.
    Solche Zeilen ersetzen im Protokoll die vorige Zeile derselben Art. Seit Schritt 211 aus der Kennung der Zeile
    (ft_ausgabe), nicht mehr aus dem Text."""
    if isinstance(kennung, dict) and kennung.get("art") == "aufgabe":
        return kennung.get("was"), kennung.get("teil")
    return None


def lese_fortschritt(kennung):
    """(nummer, gesamt) aus einer Bild-Zeile („[12/1.340] …“), (None, gesamt) aus der Bestandsaufnahme vor dem Lauf,
    sonst None. Seit Schritt 211 aus der Kennung der Zeile (ft_ausgabe)."""
    if not isinstance(kennung, dict):
        return None
    if kennung.get("art") == "bild":
        return kennung.get("nr"), kennung.get("gesamt")
    if kennung.get("art") == "bestand" and not kennung.get("nach_lauf"):
        return None, kennung.get("gesamt")
    return None


def zeit_text(sekunden):
    sekunden = int(sekunden)
    if sekunden < 90:
        return f"{sekunden} s"
    # Schritt 136: ab 60 min in Stunden („1 h 12 min“ statt „72 min“; Nutzer: wirkte künstlich)
    return ft_zahlen.minuten_text(round(sekunden / 60))


def dauer_je_bild_text(sekunden):
    """Durchschnittliche Dauer je Bild für die Fortschrittszeile: unter 10 s mit einer Nachkommastelle (4,2 s)."""
    if sekunden < 10:
        return f"{ft_sprache.dezimal(sekunden, 1)} s"
    return zeit_text(sekunden)


def schreib_ergebnis(was, ok, fehler):
    """Schritt 139: Ergebniszeile nach dem Schreiben (Gesichter, Tag-Editor) - richtige Einzahl, Tausenderpunkt und
    „ohne Fehler“ statt „Fehler: 0“ (die Zeile wirkte sonst wie ein Fehler)."""
    text = _tx_text("schreib", "ergebnis", was=was, anzahl=ok)
    return text + (_tx_text("schreib", "ohne_fehler") if not fehler
                   else _tx_text("schreib", "fehler", fehler=ft_zahlen.zahl(fehler)))


def melde_schreib_ergebnis(was, ok, fehler):
    """Schritt 211: Ergebniszeile nach dem Schreiben ausgeben - mit Kennung (Farbe rot nur bei Fehlern)."""
    ft_ausgabe.zeile(schreib_ergebnis(was, ok, fehler), art="ergebnis", fehler=fehler)


def farbe_fuer(zeile, kennung=None):
    """Farbe einer Ausgabezeile. Schritt 211: aus der Kennung (ft_ausgabe: „stufe“; Ergebniszeilen rot nur, wenn
    wirklich Fehler gezählt wurden - Schritt 139). Schritt 228 (Ende Phase 2): kein Erkennen deutscher Wörter mehr -
    ohne Kennung nur noch Python-Fehlermeldungen (Traceback, …Error), die in jeder Sprache gleich aussehen."""
    if isinstance(kennung, dict):
        if kennung.get("art") in ("ergebnis", "vorgang_ergebnis") and "stufe" not in kennung:
            return "fehler" if kennung.get("fehler") else "ok"
        if kennung.get("stufe"):
            return kennung["stufe"]
    if re.search(r"Traceback|\b\w*(Error|Exception)\b", zeile):
        return "fehler"
    return None


def plan_umfang(plan):
    """Schritt 104: Umfang eines Umbenennungsplans in Worten - Verschieben von Videos ausdrücklich genannt."""
    videos = sum(1 for z in plan if db.ist_verschoben(z))
    rest = len(plan) - videos
    teile = []
    if rest:
        teile.append(_tx_text("plan", "dateien", anzahl=rest))
    if videos:
        # Schritt 377: eigener Video-Ordner außerhalb des Bilderordners - dessen Pfad nennen
        extern = any(db.ist_extern(z) for z in plan if db.ist_verschoben(z)) and db.VIDEO_ZIEL
        teile.append(_tx_text("plan", "videos", anzahl=videos, ordner=db.VIDEO_ZIEL if extern else db.VIDEO_ORDNER))
    return ", ".join(teile) + "."


def gesichter_hinweis_umbenennen(ordner, plan, verschieben=False):
    """Schritt 93: Zusatz für die Rückfrage vor dem Umbenennen, wenn umzubenennende Fotos schon Gesichter-Daten
    haben (die hängen am Dateinamen und werden NICHT umgestellt - bewusst, Bereinigen gehört an den Anfang).
    Schritt 269 (Nutzer 05.12.2026): verschieben = „Ordnerstruktur bauen“ - dann „Nach dem Verschieben“."""
    fotos = [os.path.join(z["Ordner"], z["Alt"]) for z in plan
             if z.get("Alt") and not (z.get("Grund") or "").startswith("Bericht")]
    try:
        mit_daten, mit_entsch = ft_gesichter.betroffene_fotos(fotos)
    except Exception:
        mit_daten = mit_entsch = 0
    # Schritt 193 (Code-Prüfung): auch die Tier-Daten hängen am Dateinamen (Bestätigt, Ignoriert, Kein Tier, Später)
    try:
        t_daten, t_entsch = ft_gesichter.betroffene_fotos(fotos, basis=ft_tiere.daten_ordner())
    except Exception:
        t_daten = t_entsch = 0
    U = "umbenennen"
    tiere = ""
    if t_daten:
        tiere = _tx_text(U, "tiere", anzahl=t_daten)
        if t_entsch:
            tiere += _tx_text(U, "tiere_entsch", anzahl=t_entsch)
        tiere += _tx_text(U, "tiere_ende")
    if not mit_daten:
        return tiere
    text = _tx_text(U, "gesichter_verschoben" if verschieben else "gesichter", anzahl=mit_daten)
    if mit_entsch:
        text += _tx_text(U, "gesichter_entsch", anzahl=mit_entsch)
    return text + _tx_text(U, "gesichter_ende") + tiere


# Schritt 221: Schlüssel der Vorgänge; Wort, Vorgang und Verb stehen in texte.json („vorgaenge“)
_VORGAENGE = ("umbenennen", "einsortieren", "wiederherstellen", "loeschen")     # einsortieren: Schritt 265


def _vorgang(vorgang, teil):
    return _tx_text("vorgaenge", vorgang, teil)


def vorgang_ergebnis_text(vorgang, anzahl, fehler, rest=""):
    """Schritt 211: Abschlusszeile von Umbenennen/Wiederherstellen/Löschen („Umbenannt: 5 | Fehler: 0 | …“) - der
    Text für die Ausgabe; die Kennung dazu baut der Aufrufer (ft_ausgabe, art="vorgang_ergebnis")."""
    trenner = _tx_text("vorgang", "trenner")
    return (_tx_text("vorgang", "wort_teil", wort=_vorgang(vorgang, "wort"), anzahl=ft_zahlen.zahl(anzahl)) + trenner
            + _tx_text("vorgang", "fehler_teil", fehler=ft_zahlen.zahl(fehler)) + (trenner + rest if rest else ""))


def umbenennen_zusammenfassung(zeile, kennung=None):
    """Abschlusszeile von Umbenennen/Wiederherstellen/Löschen farbig aufteilen, statt sie wegen des Worts „Fehler“
    ganz rot zu zeigen. Liefert Zeilen aus (Text, Farbe)-Stücken - oder None, wenn es nicht diese Zeile ist.
    Seit Schritt 211 aus der Kennung der Zeile (art="vorgang_ergebnis"), nicht mehr aus dem Text."""
    if not isinstance(kennung, dict) or kennung.get("art") != "vorgang_ergebnis" \
            or kennung.get("vorgang") not in _VORGAENGE:
        return None
    v = kennung["vorgang"]
    wort, vorgang, verb = _vorgang(v, "wort"), _vorgang(v, "vorgang"), _vorgang(v, "verb")
    anzahl, fehler, rest = ft_zahlen.zahl(kennung.get("anzahl", 0)), int(kennung.get("fehler") or 0), \
        str(kennung.get("rest") or "")
    if fehler == 0:
        hinweis = [(_tx_text("vorgang", "ohne_fehler", vorgang=vorgang), "ok")]
    else:
        hinweis = [(_tx_text("vorgang", "mit_fehler", vorgang=vorgang, verb=verb, anzahl=fehler), "fehler")]
    trenner = _tx_text("vorgang", "trenner")
    zahlen = [(_tx_text("vorgang", "wort_teil", wort=wort, anzahl=anzahl), "ok"), (trenner, None),
              (_tx_text("vorgang", "fehler_teil", fehler=ft_zahlen.zahl(fehler)), "fehler")]
    if rest.strip():
        zahlen += [(trenner, None), (rest.strip(" |"), "blau")]
    return [hinweis, zahlen]
