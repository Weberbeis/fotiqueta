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
import ft_gesichter                    # Gesichtserkennung (Schritt 71): Fenster „Gesichter“, Reiter „Gesichter“
import ft_tiere                        # Haustiere (Schritt 187): Start-Rückfrage nennt die Tiersuche
import ft_ordnerangaben                # Ordner-Angaben: feste Tags + Ort je Ordner (Schritt 114)


def bereinigen_vorschlag(ordner):
    """Schritt 99 (nur lesend): Wie viele NOCH NIE GETAGGTE Bild-/Videodateien würde „Ordner bereinigen“ umbenennen?
    Schritt 100: je Foto geprüft - es zählt nur, wer in keinem KI-Protokoll (im Ordner der Datei oder darüber) steht.
    Vorher galt der ganze Ordner als getaggt, sobald darüber irgendein KI-Protokoll lag (z. B. von einem Lauf über den
    Oberordner) - dann kam der Tipp nie. Ohne Inhaltsvergleich, damit die Rückfrage schnell kommt."""
    geladen, oberhalb = {}, {}

    def schluessel(o):                                     # KI-Protokoll eines Ordners: Menge der Schlüssel
        if o not in geladen:
            p = os.path.join(o, db.PROTOKOLL)
            try:
                with open(p, encoding="utf-8") as f:
                    daten = json.load(f)
                geladen[o] = {os.path.normcase(k) for k in (daten if isinstance(daten, dict) else {})}
            except (OSError, ValueError):
                geladen[o] = set()
        return geladen[o]

    def protokoll_ordner(o):                               # Ordner mit KI-Protokoll: o selbst und alle darüber
        if o not in oberhalb:
            oben = os.path.dirname(o)
            darueber = protokoll_ordner(oben) if oben != o else []
            oberhalb[o] = ([o] if os.path.isfile(os.path.join(o, db.PROTOKOLL)) else []) + darueber
        return oberhalb[o]

    try:
        anzahl = 0
        for wurzel, unterordner, dateien in os.walk(os.path.abspath(ordner)):
            unterordner[:] = [u for u in unterordner if not u.startswith(("$RECYCLE", "System Volume Information"))]
            for d in dateien:
                basis, ext = os.path.splitext(d)
                if ext.lower() not in db.BILD_VIDEO or db.SYNC_KONFLIKT.search(basis) \
                        or db.neuer_basisname(basis)[0] + ext == d:
                    continue
                voll = os.path.join(wurzel, d)
                if not any(os.path.normcase(os.path.relpath(voll, po)) in schluessel(po)
                           for po in protokoll_ordner(wurzel)):
                    anzahl += 1
        return anzahl
    except Exception:
        return 0


def lern_ergebnis(gelesen, zu_lernen, gesamt, personen):
    """Schritt 111: Ergebniszeile von „Namen lernen“ - nennt die WIRKLICH gelesenen Fotos (vorher stand beim Stoppen
    „3.135 Fotos neu gelesen“, obwohl kein Foto gelesen war)."""
    z = ft_zahlen.zahl
    text = f"Lernsammlung {z(gesamt)} Gesichter von {z(personen)} Personen"
    if zu_lernen is None:
        return text + " (gestoppt beim Einlesen der vorhandenen Namen – nichts geändert)."
    if gelesen < zu_lernen:
        return text + f" ({z(gelesen)} von {z(zu_lernen)} Fotos gelesen – gestoppt, beim nächsten Mal geht es weiter)."
    if not zu_lernen:
        return text + " (keine neuen oder geänderten Fotos)."
    return text + f" ({z(gelesen)} Fotos neu gelesen)."


def ordner_angaben_hinweis_start(ordner):
    """Schritt 114: Zeile für die Start-Rückfrage, wenn Ordner-Angaben gelten (sonst leer)."""
    try:
        liste = ft_ordnerangaben.ordner_angaben_liste(ordner)
    except OSError:
        return ""
    if not liste:
        return ""
    z = ft_zahlen.zahl
    if len(liste) == 1:
        a = liste[0][1]
        teile = ([f"feste Tags {', '.join(a['tags'])}"] if a["tags"] else []) + \
            ([f"Ort {ft_ordnerangaben.ordner_angaben_ort_text(a)}"] if ft_ordnerangaben.ordner_angaben_ort(a) else [])
        return "\nFeste Tags & Ort je Ordner: " + "; ".join(teile)
    return f"\nFeste Tags & Ort je Ordner: {z(len(liste))} Ordner mit festen Tags/Ort (Knopf „Feste Tags & Ort …“)"


# Schritt 151, Nachtrag 2: ein Hinweistext für Knopf, Rahmen im Tag-Editor und Seite „Tag-Editor“
FESTE_TAGS_HINWEIS = ("Für einen Ordner – und alle seine Unterordner – festlegen, was in JEDES Foto kommt: feste Tags "
                      "(z. B. „Wels“, „Hochzeit Anna“) und den Aufnahmeort für Fotos ohne GPS (Ort, Bundesland, "
                      "Land). Beides gilt bei jedem späteren Lauf und geht auch als Hinweis an die KI – sie erkennt "
                      "dann z. B. den Wels statt „Karpfen“. Es wird KEIN anderer Ordner gewählt: Gemeint ist der "
                      "Bilderordner oben oder einer seiner Unterordner. Gespeichert als kleine Datei "
                      "„_Fotiqueta_Ordner.json“ im jeweiligen Ordner.")


def alle_tags_hinweis_start():
    """Schritt 124: deutliche Warnung in der Start-Rückfrage, wenn „ALLE vorhandenen Tags ersetzen“ an ist."""
    if not ft.ALLE_TAGS_ERSETZEN:
        return ""
    return ("\n\nACHTUNG – ALLE vorhandenen Tags werden ersetzt: auch Ihre eigenen und die aus digiKam/Lightroom. "
            "Es bleiben nur Personen und Ortstags. Danach in digiKam „Metadaten aus Dateien neu einlesen“.")


def gesichter_suche_frage(offen, gesamt):
    """Schritt 128: Rückfrage vor dem Öffnen des Fensters „Gesichter“, wenn Fotos noch nicht durchsucht sind."""
    z = ft_zahlen.zahl
    minuten = round(offen * 0.3 / 60)                          # etwa 0,3 s je Foto (Prozessor)
    dauer = "unter 1 min" if minuten < 1 else "ca. " + ft_zahlen.minuten_text(minuten)
    return (f"{z(offen)} von {z(gesamt)} {'Foto' if gesamt == 1 else 'Fotos'} im Bilderordner "
            f"{'ist' if offen == 1 else 'sind'} noch nicht nach Gesichtern durchsucht (Dauer: {dauer}).\n\n"
            "Ja = jetzt suchen und das Fenster danach öffnen\n"
            "Nein = sofort öffnen (diese Fotos fehlen dann im Fenster)\n"
            "Abbrechen = nichts tun")


def tiere_suche_frage(offen, gesamt):
    """Schritt 188: Rückfrage vor dem Öffnen des Fensters „Tiere zuordnen“, wenn Fotos noch nicht durchsucht sind."""
    z = ft_zahlen.zahl
    minuten = round(offen * 0.12 / 60)                         # etwa 0,12 s je Foto (Prozessor)
    dauer = "unter 1 min" if minuten < 1 else "ca. " + ft_zahlen.minuten_text(minuten)
    return (f"{z(offen)} von {z(gesamt)} {'Foto' if gesamt == 1 else 'Fotos'} im Bilderordner "
            f"{'ist' if offen == 1 else 'sind'} noch nicht nach Tieren durchsucht (Dauer: {dauer}).\n\n"
            "Ja = jetzt suchen und das Fenster danach öffnen\n"
            "Nein = sofort öffnen (diese Fotos fehlen dann im Fenster)\n"
            "Abbrechen = nichts tun")


def gesichter_hinweis_start():
    """Schritt 110: Zeile für die Start-Rückfrage (nur schreibende Läufe) - werden Gesichter mitgesucht?"""
    if not ft.GESICHTER_IM_LAUF:
        return "Gesichter: werden nicht mitgesucht"
    ok, grund = ft_gesichter.verfuegbar()
    if not ok:
        return f"Gesichter: werden nicht gesucht – Gesichtserkennung nicht verfügbar ({grund})"
    return ("Gesichter: werden nach dem Taggen mitgesucht (Namen kommen erst in die Fotos, wenn Sie sie im "
            "Fenster „Gesichter“ bestätigen und schreiben)")


def tiere_hinweis_start():
    """Schritt 187: Zeile für die Start-Rückfrage (nur schreibende Läufe) - werden Tiere mitgesucht?"""
    if not ft.TIERE_IM_LAUF:
        return "Tiere: werden nicht mitgesucht"
    ok, grund = ft_tiere.verfuegbar()
    if not ok:
        return f"Tiere: werden nicht gesucht – Tiererkennung nicht verfügbar ({grund})"
    return ("Tiere: werden nach dem Taggen mitgesucht (Namen kommen erst in die Fotos, wenn Sie sie unter "
            "„Haustiere“ bestätigen und schreiben)")


def sicherungs_hinweis_start(sicherung_an, sicherung_ordner):
    """Absatz zur Sicherung für die Rückfrage vor einem schreibenden Lauf: (Text, ohne_sicherung).
    Ohne Sicherung muss klar sein, dass sich NICHTS wiederherstellen lässt (Schritt 52, Wunsch des Nutzers)."""
    if not sicherung_an:
        return ("ACHTUNG – SICHERUNG IST AUS!\n"
                "Die Fotos werden direkt verändert. Ein Wiederherstellen ist danach NICHT möglich – weder einzelne "
                "Fotos noch der ganze Lauf.\n"
                "Zum Einschalten: „Sicherungen“ → „Originale vor dem Ändern sichern“.", True)
    if not sicherung_ordner:
        return ("SICHERUNG IST AN (als Kopie neben jedem Foto)\n"
                "Gesichert wird als „*_original“ neben jedem Foto. Einzelne Fotos lassen sich unter „Sicherungen“ "
                "(Ansicht „Einzelne Fotos“) zurücksetzen; ein ganzer Lauf lässt sich so nicht zurücknehmen. "
                "Empfehlung: einen Sicherungsordner angeben.", False)
    return (f"SICHERUNG IST AN\n"
            f"Der Stand jedes Fotos vor der Änderung wird gesichert in:\n"
            f"{os.path.join(sicherung_ordner, 'Laeufe')}\n"
            f"Der ganze Lauf lässt sich danach unter „Sicherungen“ rückgängig machen (Fotos und KI-Protokoll).",
            False)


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
    teile = [("kopf", f"Lauf beendet{' nach ' + dauer if dauer else ''}{' (gestoppt)' if gestoppt else ''}.")]
    ergebnis = (info.get("ergebnis") or "").replace("Ergebnis:", "").strip()
    teile.append(("ergebnis", "Ergebnis: " + (ergebnis or "keine Fotos bearbeitet")))
    zahlen = [(art.strip(), ft_zahlen.lies_zahl(n)) for art, n in re.findall(r"([^,:]+):\s*(\d[\d.]*)", ergebnis)]
    fehler = sum(n for art, n in zahlen if art.startswith("Fehler"))
    geaendert = sum(n for art, n in zahlen if art == "Aktualisiert")
    warnen = bool(fehler or info.get("abbruch"))
    if info.get("abbruch"):
        teile.append(("abbruch", info["abbruch"].strip()))
    if info.get("ansehen"):
        teile.append(("ansehen", f"Bitte ansehen: {ft_zahlen.zahl(info['ansehen'])} Foto(s) – mit Vorschau unter "
                                 f"„Problemfotos ansehen“, die Liste mit Grund steht auch am Ende der Ausgabe."
                      if modus == "normal" else
                      f"Bitte ansehen: {ft_zahlen.zahl(info['ansehen'])} Foto(s) – die Liste mit Grund steht am Ende "
                      f"der Ausgabe."))
    if modus == "analyse":
        teile.append(("modus", "Nur analysiert – es wurden keine Fotos verändert."))
    elif modus == "vergleich":
        teile.append(("modus", "Vergleichsmodus – es wurden keine Fotos verändert. Ergebnisse: „Bericht öffnen“ und "
                               "„Vergleich öffnen“."))
    elif not geaendert and not info.get("gesichert"):
        teile.append(("modus", "Es wurde kein Foto verändert."))
    elif info.get("gesichert"):
        teile.append(("sicherung", f"Sicherung: {ft_zahlen.zahl(info['gesichert'])} Foto(s) gesichert. Der Lauf lässt "
                                   f"sich unter „Sicherungen“ rückgängig machen."))
    elif not sicherung_an:
        warnen = True
        teile.append(("sicherung_warn", f"Sicherung war AUS – die Änderungen an {ft_zahlen.zahl(geaendert)} Foto(s) "
                                        f"lassen sich NICHT rückgängig machen."))
    else:
        teile.append(("sicherung", "Sicherung: als „*_original“ neben den Fotos – einzelne Fotos lassen sich unter "
                                   "„Sicherungen“ (Ansicht „Einzelne Fotos“) zurücksetzen."))
    if info.get("ortsdaten"):                                         # Schritt 83
        teile.append(("ort", info["ortsdaten"]))
    if info.get("rechtschreibung"):                                   # Schritt 79
        teile.append(("rechtschreibung", info["rechtschreibung"]))
    if info.get("csv"):
        teile.append(("csv", "CSV-Bericht: " + os.path.basename(info["csv"])))
    return teile, warnen


def laeufe_text(n, dativ=False):
    """'1 Lauf' / '3 Läufe' (Dativ: '3 Läufen') statt 'Lauf/Läufe'."""
    t = ft_zahlen.zahl(n)
    return f"{t} Lauf" if n == 1 else f"{t} Läufen" if dativ else f"{t} Läufe"


def fotos_text_fuer_laeufe(laeufe):
    """'6 Foto(s) (9 Sicherungen)': Haben mehrere Läufe dieselben Fotos geändert, zählt jedes Foto nur einmal -
    die Summe der Sicherungen steht in Klammern. Ohne Überschneidung nur '9 Foto(s)'."""
    sicherungen = sum(l["anzahl"] for l in laeufe)
    verschieden = len({os.path.normcase(os.path.abspath(b["original"])) for l in laeufe for b in l.get("bilder", [])
                       if b.get("original")}) or sicherungen
    if verschieden < sicherungen:
        return f"{ft_zahlen.zahl(verschieden)} Foto(s) ({ft_zahlen.zahl(sicherungen)} Sicherungen)"
    return f"{ft_zahlen.zahl(sicherungen)} Foto(s)"


_FORTSCHRITT_ART = re.compile(r"^((?:Gesichter|Tiere) (?:suchen|lernen)"
                              r"(?: – (?:Namen aus den Fotos|Namen aus digiKam|Tiernamen) einlesen)?): "
                              r"\d[\d.]*/\d[\d.]* Fotos")


def fortschritt_art(zeile):
    """Schritt 183: Art einer reinen Fortschrittszeile („Gesichter suchen“, „Gesichter lernen – Namen aus digiKam
    einlesen“ …) - oder None. Solche Zeilen ersetzen im Protokoll die vorige Zeile derselben Art."""
    m = _FORTSCHRITT_ART.match(str(zeile).strip())
    return m.group(1) if m else None


def lese_fortschritt(zeile):
    """(nummer, gesamt) aus '[12/1.340] ...', (None, gesamt) aus der Bestandsaufnahme, sonst None.
    Zahlen mit oder ohne Tausenderpunkt (seit Schritt 66 mit)."""
    m = re.match(r"\[(\d[\d.]*)/(\d[\d.]*)\]", zeile)
    if m:
        return ft_zahlen.lies_zahl(m.group(1)), ft_zahlen.lies_zahl(m.group(2))
    m = re.match(r"Bestandsaufnahme: (\d[\d.]*) Bilder", zeile)
    if m:
        return None, ft_zahlen.lies_zahl(m.group(1))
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
        return f"{sekunden:.1f} s".replace(".", ",")
    return zeit_text(sekunden)


def schreib_ergebnis(was, ok, fehler):
    """Schritt 139: Ergebniszeile nach dem Schreiben (Gesichter, Tag-Editor) - richtige Einzahl, Tausenderpunkt und
    „ohne Fehler“ statt „Fehler: 0“ (die Zeile wirkte sonst wie ein Fehler)."""
    z = ft_zahlen.zahl
    text = f"Ergebnis: {was} in {z(ok)} {'Foto' if ok == 1 else 'Fotos'} geschrieben"
    return text + (" – ohne Fehler." if not fehler else f", Fehler: {z(fehler)}")


def farbe_fuer(zeile):
    # Schritt 139: Ergebniszeilen nur rot, wenn wirklich ein Fehler gezählt wurde („Fehler: 0“, „Fehler KI: 0“ sind
    # kein Fehler) - vorher machte schon das Wort „Fehler“ die ganze Zeile rot
    if zeile.lstrip().startswith("Ergebnis:"):
        zahlen = re.findall(r"Fehler[^:|,]*:\s*(\d[\d.]*)", zeile)
        return "fehler" if any(ft_zahlen.lies_zahl(n) for n in zahlen) else "ok"
    if re.search(r"Fehler|\[Abbruch\]|Traceback|Error", zeile):
        return "fehler"
    if re.search(r"Warnung|Hinweis|Übersprungen|abgeschaltet", zeile):
        return "warnung"
    if "[Fertig]" in zeile or "[Vergleich]" in zeile or zeile.startswith("Ergebnis:"):
        return "ok"
    if "[Unverändert]" in zeile:
        return "info"
    if "[Wiederhergestellt]" in zeile:
        return "ok"
    return None


def plan_umfang(plan):
    """Schritt 104: Umfang eines Umbenennungsplans in Worten - Verschieben von Videos ausdrücklich genannt."""
    videos = sum(1 for z in plan if db.ist_verschoben(z))
    rest = len(plan) - videos
    teile = []
    if rest:
        teile.append(f"{ft_zahlen.zahl(rest)} Datei(en) werden umbenannt")
    if videos:
        teile.append(f"{ft_zahlen.zahl(videos)} Video(s) werden in den Ordner „{db.VIDEO_ORDNER}“ VERSCHOBEN "
                     f"(Unterordner-Struktur bleibt)")
    return ", ".join(teile) + "."


def gesichter_hinweis_umbenennen(ordner, plan):
    """Schritt 93: Zusatz für die Rückfrage vor dem Umbenennen, wenn umzubenennende Fotos schon Gesichter-Daten
    haben (die hängen am Dateinamen und werden NICHT umgestellt - bewusst, Bereinigen gehört an den Anfang)."""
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
    tiere = ""
    if t_daten:
        tiere = (f"\n\nACHTUNG – Tiere: {ft_zahlen.zahl(t_daten)} dieser Fotos wurden schon nach Tieren durchsucht und "
                 f"werden danach neu durchsucht.")
        if t_entsch:
            tiere += (f" Bei {ft_zahlen.zahl(t_entsch)} Foto(s) gehen Entscheidungen verloren, die noch nicht in die "
                      f"Fotos geschrieben sind (bestätigte Namen, Ignorieren, Kein Tier, Später) – vorher unter "
                      f"„Haustiere“ › „Tiere zuordnen“ „In Fotos schreiben“.")
        tiere += " Schon geschriebene Tiernamen bleiben erhalten."
    if not mit_daten:
        return tiere
    text = (f"\n\nACHTUNG – Gesichter können dabei nicht berücksichtigt werden: {ft_zahlen.zahl(mit_daten)} dieser "
            f"Fotos wurden schon nach Gesichtern durchsucht. Nach dem Umbenennen gelten sie als neue Fotos und werden "
            f"neu durchsucht.")
    if mit_entsch:
        text += (f" Bei {ft_zahlen.zahl(mit_entsch)} Foto(s) gehen Entscheidungen verloren, die noch nicht in die "
                 f"Fotos geschrieben sind (bestätigte Namen, Ignorieren, Kein Gesicht, Später) – vorher im Fenster "
                 f"„Gesichter“ „In Fotos schreiben“.")
    return text + " Schon geschriebene Namen bleiben erhalten." + tiere


def umbenennen_zusammenfassung(zeile):
    """Abschlusszeile des Reiters "Dateinamen" farbig aufteilen, statt sie wegen des Worts "Fehler" ganz rot zu
    zeigen. Liefert Zeilen aus (Text, Farbe)-Stücken - oder None, wenn es nicht diese Zeile ist."""
    m = re.match(r"\s*(Umbenannt|Wiederhergestellt|Gelöscht): (\d[\d.]*) \| Fehler: (\d[\d.]*)(.*)$", zeile)
    if not m:
        return None
    wort, anzahl, fehler, rest = m.group(1), m.group(2), ft_zahlen.lies_zahl(m.group(3)), m.group(4)
    vorgang, verb = {"Umbenannt": ("Umbenennen", "umbenannt"),
                     "Wiederhergestellt": ("Wiederherstellen", "wiederhergestellt"),
                     "Gelöscht": ("Löschen", "gelöscht")}[wort]
    if fehler == 0:
        hinweis = [(f"{vorgang} ohne Fehler abgeschlossen.", "ok")]
    else:
        hinweis = [(f"{vorgang} abgeschlossen - {ft_zahlen.zahl(fehler)} Datei(en) konnten nicht {verb} werden "
                    f"(Gründe stehen oben).", "fehler")]
    zahlen = [(f"{wort}: {anzahl}", "ok"), (" | ", None), (f"Fehler: {ft_zahlen.zahl(fehler)}", "fehler")]
    if rest.strip():
        zahlen += [(" | ", None), (rest.strip(" |"), "blau")]
    return [hinweis, zahlen]
