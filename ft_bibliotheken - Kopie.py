"""Fotiqueta: Bibliotheken: Synonyme, Marken, unerwünschte Tags und KI-Regeln als Textdateien.

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import os
import re
import ft_einstellungen as E


# ---------------------------------------------------------------------------------------------------------------
# Bibliotheken (ab V26.11.20): Synonyme, Marken und unerwünschte Tags als Textdateien im Ordner BIBLIOTHEK_ORDNER.
#   Synonyme_Deutsch.txt, Marken.txt          eine Zeile pro Eintrag:  alt = neu
#   Unerwuenschte_Tags_Deutsch.txt            ein Wort pro Zeile (oder mit Komma getrennt)
#   Bekannte_Woerter_Deutsch.txt              ein Wort pro Zeile: gilt bei der Rechtschreibprüfung immer als richtig
#   Eigene_Synonyme.txt                       alt = neu, gilt GENAU SO geschrieben und hat Vorrang (wie das Feld)
#   KI_Regeln_Deutsch.txt                     eine Regel für die KI pro Zeile (Reihenfolge = Nummerierung im Prompt)
#   Jede weitere *.txt wird mitgelesen (Name beginnt mit "Unerwuenscht" -> unerwünschte Tags, mit "KI_Regeln" ->
#   Regeln für die KI, mit "Bekannt" -> bekannte Wörter (Schritt 79), mit "Eigene" -> eigene Synonyme
#   (Schritt 80), sonst Synonyme).
#   Zeilen mit # sind Kommentare. "# alt = neu" schaltet einen Eintrag ab - er wird bei Updates NICHT wieder ergänzt.
# Wirksam ist: Bibliotheken (alphabetisch) + eigene Einträge aus den Einstellungen (die haben Vorrang).
# ---------------------------------------------------------------------------------------------------------------
BIBLIOTHEK_STAND = 23                    # erhöhen, wenn neue eingebaute Einträge dazukommen (22: Schritt 122,
#                                          23: Umbau-Schritt 4 - „palms“, „palm tree(s)“ = Palme)


BIBLIOTHEK_SYNONYME = None               # aus den Dateien geladen (None = eingebaute Listen verwenden)


BIBLIOTHEK_UNERWUENSCHT = None


BIBLIOTHEK_BEKANNT = None               # Schritt 79: Wörter, die die Rechtschreibprüfung nie meldet


BIBLIOTHEK_EIGENE = None                # Schritt 80: eigene Synonyme aus Eigene_Synonyme*.txt (wie das Feld)


EIGENE_SYNONYME_DATEI = "Eigene_Synonyme.txt"


BIBLIOTHEK_KI_REGELN = None              # aus KI_Regeln*.txt geladen (None = EINGEBAUTE_KI_REGELN verwenden)


KI_REGELN_DATEI = "KI_Regeln_Deutsch.txt"


KI_REGELN_PRAEFIX = "ki_regeln"          # Dateien, deren Name so beginnt, enthalten Regeln (keine Synonyme)


KI_REGELN_KOPF = [
    "# Fotiqueta Bibliothek: Regeln für die KI (Deutsch)",
    "# Bibliothek-Stand: {stand}",
    "# Eine Regel pro Zeile. Die Regeln werden in dieser Reihenfolge nummeriert an die Anfrage an die KI gehängt.",
    "# Abschalten: ein # davor setzen (nicht löschen) - dann wird die Regel bei Updates nicht wieder ergänzt.",
    "# Neue Programmversionen ergänzen hier nur FEHLENDE Regeln; eigene Änderungen bleiben.",
    "# Andere Sprache: Datei kopieren (z. B. KI_Regeln_Englisch.txt), übersetzen und die Regeln hier abschalten.",
    "# Änderungen wirken ab dem nächsten Lauf. Eigene Regeln in der Oberfläche kommen am Ende dazu.",
    "",
]


STANDARD_BIBLIOTHEKEN = {
    "Synonyme_Deutsch.txt": ("synonyme", "Synonyme (Deutsch): Mehrzahl, Englisch, gleiche Bedeutung -> ein Begriff"),
    "Marken.txt": ("marken", "Marken in offizieller Schreibweise"),
    "Unerwuenschte_Tags_Deutsch.txt": ("unerwuenscht", "Unerwünschte Tags (Füllwörter ohne Suchwert)"),
    "Bekannte_Woerter_Deutsch.txt": ("bekannt", "Bekannte Wörter - gelten bei der Rechtschreibprüfung neuer Tags immer "
                                                "als richtig (Marken, Namen, Fachwörter, Mundart)"),
    EIGENE_SYNONYME_DATEI: ("eigene", "Eigene Synonyme - gelten GENAU SO geschrieben (auch Groß-/Kleinschreibung) und "
                                      "haben Vorrang vor allen anderen Bibliotheken; übernommen aus dem Feld "
                                      "„Eigene Synonyme“ oder hier selbst eingetragen"),
    E.GESCHUETZTE_DATEI: ("geschuetzt", "Geschützte Tags (Schutzliste) - fallen nie weg, auch nicht bei „ALLE "
                                        "vorhandenen Tags ersetzen“; ganze digiKam-Zweige als „Zweig/*“ (z. B. "
                                        "„Vereine/*“); auch per Rechtsklick „Tag schützen“ im Tag-Editor"),
}


BIBLIOTHEK_GESCHUETZT = None             # Schritt 140: Einträge aus Geschuetzte_Tags*.txt (klein)


def _eingebaut(art):
    if art == "synonyme":
        return dict(E.EINGEBAUTE_SYNONYME)
    if art == "marken":
        return dict(E.EINGEBAUTE_MARKEN)
    if art in ("bekannt", "eigene", "geschuetzt"):
        return {}                          # Schritt 79/80/140: anfangs leer - füllt der Nutzer
    return {w: None for w in sorted(E.EINGEBAUTE_UNERWUENSCHTE)}


def _bibliothek_zeile(k, v):
    return k if v is None else f"{k} = {v}"


def _lies_bibliothek(pfad):
    """(eintraege, bekannte_schluessel, stand). Auskommentierte Einträge zählen als bekannt (abgeschaltet)."""
    eintraege, bekannt, stand = {}, set(), 0
    with open(pfad, encoding="utf-8-sig") as f:
        for zeile in f:
            z = zeile.strip()
            m = re.match(r"#\s*Bibliothek-Stand:\s*(\d+)", z)
            if m:
                stand = int(m.group(1))
                continue
            aus = z.startswith("#")
            z = z.lstrip("#").strip()
            if aus:   # Schritt 108: Hinweis von schalte_bibliothek_eintraege_ab entfernen - sonst galt „# outdoor
                #   (abgeschaltet …)“ wegen der Leerzeichen als Kommentar und das Wort kam beim nächsten Update zurück
                z = re.sub(r"\s+\(abgeschaltet\b[^)]*\)\s*$", "", z)
            if not z or (aus and not re.search(r"\S\s*(=|->)\s*\S", z) and " " in z):
                continue                               # leere Zeile oder normaler Kommentartext
            if re.search(r"\s*(=|->)\s*", z):
                teile = re.split(r"\s*(?:=|->)\s*", z, maxsplit=1)
                if len(teile) == 2 and teile[0] and teile[1]:
                    bekannt.add(teile[0].lower())
                    if not aus:
                        eintraege[teile[0].lower()] = teile[1].strip()
            else:
                for w in [w.strip() for w in z.split(",") if w.strip()]:
                    bekannt.add(w.lower())
                    if not aus:
                        eintraege[w.lower()] = None
    return eintraege, bekannt, stand


def schreibe_standard_bibliotheken(ordner):
    """Legt die Standard-Bibliotheken an bzw. ergänzt bei neuerem Programmstand fehlende eingebaute Einträge.
    Geänderte und abgeschaltete (#) Einträge bleiben, wie sie sind."""
    os.makedirs(ordner, exist_ok=True)
    for name, (art, titel) in STANDARD_BIBLIOTHEKEN.items():
        pfad = os.path.join(ordner, name)
        eingebaut = _eingebaut(art)
        if not os.path.exists(pfad):
            kopf = [f"# Fotiqueta Bibliothek: {titel}",
                    f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}",
                    "# Eine Zeile pro Eintrag" + (": alt = neu" if art not in ("unerwuenscht", "bekannt", "geschuetzt")
                                                  else " (ein Wort)" if art != "geschuetzt" else " (ein Tag)") +
                    ". Groß-/Kleinschreibung links ist egal."]
            if art in ("bekannt", "eigene", "geschuetzt"):   # Schritt 84: nur eigene Einträge - Programm ergänzt nie
                kopf += ["# Ein # davor schaltet einen Eintrag ab, ohne ihn zu löschen.", ""]
            else:
                kopf += ["# Abschalten: ein # davor setzen (nicht löschen) - dann wird der Eintrag bei Updates nicht wieder ergänzt.",
                         "# Neue Programmversionen ergänzen hier nur FEHLENDE Einträge; eigene Änderungen bleiben.",
                         "# Weitere Bibliotheken: einfach eine weitere .txt-Datei in diesen Ordner legen.", ""]
            with open(pfad, "w", encoding="utf-8") as f:
                f.write("\n".join(kopf + [_bibliothek_zeile(k, v) for k, v in eingebaut.items()]) + "\n")
            continue
        _, bekannt, stand = _lies_bibliothek(pfad)
        if stand >= BIBLIOTHEK_STAND:
            continue
        neu = [_bibliothek_zeile(k, v) for k, v in eingebaut.items() if k not in bekannt]
        text = open(pfad, encoding="utf-8-sig").read()
        if re.search(r"#\s*Bibliothek-Stand:\s*\d+", text):
            text = re.sub(r"#\s*Bibliothek-Stand:\s*\d+", f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}", text, count=1)
        else:
            text = f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}\n" + text
        if neu:
            text = text.rstrip("\n") + f"\n\n# --- ergänzt mit Stand {BIBLIOTHEK_STAND} ---\n" + "\n".join(neu) + "\n"
        tmp = pfad + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, pfad)


def _lies_ki_regeln(pfad):
    """(aktive_regeln, bekannte_regeln, stand) einer Regel-Bibliothek. Jede Zeile ist eine Regel - Kommas, '=' und
    '->' gehören zum Text. '# Regel' ist abgeschaltet, zählt aber als bekannt (wird bei Updates nicht ergänzt)."""
    aktiv, bekannt, stand = [], set(), 0
    with open(pfad, encoding="utf-8-sig") as f:
        for zeile in f:
            z = zeile.strip()
            m = re.match(r"#\s*Bibliothek-Stand:\s*(\d+)", z)
            if m:
                stand = int(m.group(1))
            elif z.startswith("#"):
                bekannt.add(z.lstrip("#").strip())
            elif z:
                bekannt.add(z)
                if z not in aktiv:
                    aktiv.append(z)
    return aktiv, bekannt, stand


def _schreibe_atomar(pfad, text):
    with open(pfad + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(pfad + ".tmp", pfad)


def schreibe_ki_regeln(ordner, reihenfolge=None, abgeschaltet=()):
    """Legt KI_Regeln_Deutsch.txt an (Reihenfolge: zuerst 'reihenfolge', dann die übrigen eingebauten Regeln;
    'abgeschaltet' mit # davor) bzw. ergänzt bei neuerem Programmstand fehlende eingebaute Regeln."""
    os.makedirs(ordner, exist_ok=True)
    pfad = os.path.join(ordner, KI_REGELN_DATEI)
    abgeschaltet = set(abgeschaltet)
    if not os.path.exists(pfad):
        regeln = [r for r in (reihenfolge or []) if r in E.EINGEBAUTE_KI_REGELN]
        regeln += [r for r in E.EINGEBAUTE_KI_REGELN if r not in regeln]
        zeilen = [k.format(stand=BIBLIOTHEK_STAND) for k in KI_REGELN_KOPF]
        zeilen += [f"# {r}" if r in abgeschaltet else r for r in regeln]
        _schreibe_atomar(pfad, "\n".join(zeilen) + "\n")
        return
    _, bekannt, stand = _lies_ki_regeln(pfad)
    if stand >= BIBLIOTHEK_STAND:
        return
    text = open(pfad, encoding="utf-8-sig").read()
    if re.search(r"#\s*Bibliothek-Stand:\s*\d+", text):
        text = re.sub(r"#\s*Bibliothek-Stand:\s*\d+", f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}", text, count=1)
    else:
        text = f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}\n" + text
    neu = [r for r in E.EINGEBAUTE_KI_REGELN if r not in bekannt]
    if neu:
        text = text.rstrip("\n") + f"\n\n# --- ergänzt mit Stand {BIBLIOTHEK_STAND} ---\n" + "\n".join(neu) + "\n"
    _schreibe_atomar(pfad, text)


def uebernimm_ki_regeln(ordner, gespeicherte_regeln, abgeschaltet=()):
    """Umstellung der Oberfläche auf die Regel-Bibliothek: Gibt es die Datei noch nicht, übernimmt sie die
    eingebauten Regeln in der gespeicherten Reihenfolge (der Prompt bleibt gleich). 'abgeschaltet' = eingebaute
    Regeln, die der Nutzer gelöscht hatte - sie bekommen ein # davor."""
    pfad = os.path.join(ordner, KI_REGELN_DATEI)
    if not os.path.exists(pfad):
        schreibe_ki_regeln(ordner, gespeicherte_regeln, abgeschaltet)
        return
    abgeschaltet = set(abgeschaltet)
    if not abgeschaltet:
        return
    zeilen = open(pfad, encoding="utf-8-sig").read().splitlines()
    neu = [f"# {z.strip()}" if z.strip() in abgeschaltet else z for z in zeilen]
    if neu != zeilen:
        _schreibe_atomar(pfad, "\n".join(neu) + "\n")


def ki_regeln():
    """Wirksame Regeln für die KI: Bibliothek (oder eingebaute Liste) + eigene Regeln (doppelte nur einmal)."""
    basis = BIBLIOTHEK_KI_REGELN if BIBLIOTHEK_KI_REGELN is not None else E.EINGEBAUTE_KI_REGELN
    return list(dict.fromkeys(r.strip() for r in [*basis, *E.PROMPT_REGELN] if r and r.strip()))


def schalte_bibliothek_eintraege_ab(ordner, schluessel):
    """Setzt in den Standard-Bibliotheken ein # vor die Einträge mit diesen Schlüsseln (z. B. früher gelöschte
    eingebaute Synonyme). Sie bleiben sichtbar und werden bei Updates nicht wieder aktiv."""
    schluessel = {s.lower() for s in schluessel}
    for name in STANDARD_BIBLIOTHEKEN:
        pfad = os.path.join(ordner, name)
        if not os.path.isfile(pfad):
            continue
        zeilen, geaendert = [], False
        with open(pfad, encoding="utf-8-sig") as f:
            for zeile in f.read().splitlines():
                z = zeile.strip()
                k = re.split(r"\s*(?:=|->)\s*", z, maxsplit=1)[0].lower() if z and not z.startswith("#") else None
                if k in schluessel:
                    zeilen.append(f"# {z}   (abgeschaltet - war in deinen Einstellungen gelöscht)")
                    geaendert = True
                else:
                    zeilen.append(zeile)
        if geaendert:
            with open(pfad + ".tmp", "w", encoding="utf-8") as f:
                f.write("\n".join(zeilen) + "\n")
            os.replace(pfad + ".tmp", pfad)


def lade_bibliotheken(ordner=None):
    """Liest alle *.txt im Bibliotheks-Ordner. Gibt (synonyme, unerwuenscht, info) zurück und setzt die globalen
    Bibliotheks-Listen. info: {"dateien": [...], "regeln": [...], "regel_dateien": [...]}. Ohne Ordner: eingebaute
    Listen."""
    global BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN, BIBLIOTHEK_BEKANNT, BIBLIOTHEK_EIGENE
    global BIBLIOTHEK_GESCHUETZT
    ordner = E.BIBLIOTHEK_ORDNER if ordner is None else ordner
    if not ordner:
        BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN, BIBLIOTHEK_BEKANNT = None, None, None, None
        BIBLIOTHEK_EIGENE = BIBLIOTHEK_GESCHUETZT = None
        return ({**E.EINGEBAUTE_SYNONYME, **E.EINGEBAUTE_MARKEN}, set(E.EINGEBAUTE_UNERWUENSCHTE),
                {"dateien": [], "regeln": list(E.EINGEBAUTE_KI_REGELN), "regel_dateien": [], "bekannt": 0, "eigene": 0})
    schreibe_standard_bibliotheken(ordner)
    schreibe_ki_regeln(ordner)
    syn, unerw, regeln, dateien, regel_dateien, bekannt, eigene = {}, set(), [], [], [], set(), {}
    geschuetzt = set()
    for name in sorted(os.listdir(ordner)):
        pfad = os.path.join(ordner, name)
        if not name.lower().endswith(".txt") or not os.path.isfile(pfad):
            continue
        try:
            if name.lower().startswith(KI_REGELN_PRAEFIX):
                aktiv, _, _ = _lies_ki_regeln(pfad)
                regeln += [r for r in aktiv if r not in regeln]
                regel_dateien.append(name)
            else:
                eintraege, _, _ = _lies_bibliothek(pfad)
                if name.lower().startswith("unerwuenscht"):
                    unerw |= set(eintraege)
                elif name.lower().startswith("bekannt"):
                    bekannt |= set(eintraege)
                elif name.lower().startswith("eigene"):
                    eigene.update({k: v for k, v in eintraege.items() if v})
                elif name.lower().startswith("geschuetzt"):          # Schritt 140: Schutzliste
                    geschuetzt |= {k for k, v in eintraege.items() if v is None}
                else:
                    syn.update({k: v for k, v in eintraege.items() if v})
        except (OSError, UnicodeDecodeError) as e:
            print(f"[Hinweis] Bibliothek {name} nicht lesbar ({e}) - wird übersprungen.")
            continue
        dateien.append(name)
    BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN, BIBLIOTHEK_BEKANNT = syn, unerw, regeln, bekannt
    BIBLIOTHEK_EIGENE = eigene
    BIBLIOTHEK_GESCHUETZT = geschuetzt
    return syn, unerw, {"dateien": dateien, "regeln": regeln, "regel_dateien": regel_dateien, "bekannt": len(bekannt),
                        "eigene": len(eigene), "geschuetzt": len(geschuetzt)}


def synonyme():
    """Wirksame Synonyme: Bibliotheken (oder eingebaute Listen) + eigene Einträge (Vorrang)."""
    basis = BIBLIOTHEK_SYNONYME if BIBLIOTHEK_SYNONYME is not None else {**E.EINGEBAUTE_SYNONYME, **E.EINGEBAUTE_MARKEN}
    return {**basis, **eigene_synonyme()}


def eigene_synonyme():
    """Schritt 80: eigene Synonyme = Bibliothek Eigene_Synonyme*.txt + Feld „Eigene Synonyme“ (Feld hat Vorrang).
    Sie gelten genau so geschrieben - auch gegen eine andere Schreibweise in den vorhandenen Tags."""
    return {**(BIBLIOTHEK_EIGENE or {}), **{k.lower(): v for k, v in E.TAG_SYNONYME.items()}}


def uebernimm_eigene_synonyme(ordner, eintraege, sicherung=None):
    """Schritt 80: Einträge {alt: neu} aus dem Feld in Eigene_Synonyme.txt schreiben. Gleiche Schlüssel, die dort
    schon aktiv stehen, bekommen ein # davor (ersetzt). sicherung = Pfad für eine Kopie der Datei vorher.
    Gibt (neu, ersetzt) zurück."""
    import shutil
    import time
    schreibe_standard_bibliotheken(ordner)
    pfad = os.path.join(ordner, EIGENE_SYNONYME_DATEI)
    if sicherung:
        os.makedirs(os.path.dirname(sicherung), exist_ok=True)
        shutil.copy2(pfad, sicherung)
    schluessel = {k.lower() for k in eintraege}
    zeilen, ersetzt = [], 0
    with open(pfad, encoding="utf-8-sig") as f:
        for zeile in f.read().splitlines():
            z = zeile.strip()
            k = re.split(r"\s*(?:=|->)\s*", z, maxsplit=1)[0].lower() if z and not z.startswith("#") else None
            if k in schluessel:
                zeilen.append(f"# {z}   (ersetzt am {time.strftime('%d.%m.%Y')})")
                ersetzt += 1
            else:
                zeilen.append(zeile)
    zeilen += [f"# --- übernommen aus der Oberfläche am {time.strftime('%d.%m.%Y %H:%M')} ---"]
    zeilen += [f"{k} = {v}" for k, v in eintraege.items()]
    _schreibe_atomar(pfad, "\n".join(zeilen) + "\n")
    return len(eintraege), ersetzt


def unerwuenscht():
    """Wirksame unerwünschte Tags: Bibliotheken (oder eingebaute Liste) + eigene."""
    basis = BIBLIOTHEK_UNERWUENSCHT if BIBLIOTHEK_UNERWUENSCHT is not None else E.EINGEBAUTE_UNERWUENSCHTE
    feste = set(E.IMMER_UNERWUENSCHT) | (set() if E.VERWANDTSCHAFT_ERLAUBEN else set(E.VERWANDTSCHAFT))   # Schritt 70
    return set(basis) | feste | {t.lower() for t in E.UNERWUENSCHTE_TAGS}


def geschuetzte_tags():
    """Schritt 140: wirksame Schutzliste (klein geschrieben) - Bibliothek Geschuetzte_Tags*.txt + Feld; leer, wenn das
    Häkchen „Schutzliste aktiv“ aus ist. Einträge „Zweig/*“ schützen einen ganzen digiKam-/Lightroom-Zweig."""
    if not E.SCHUTZLISTE_AKTIV:
        return set()
    return {str(t).strip().lower() for t in set(BIBLIOTHEK_GESCHUETZT or ()) | set(E.GESCHUETZTE_TAGS or ())
            if str(t).strip()}


def setze_schutz(ordner, tag, schuetzen=True):
    """Schritt 140: Tag in Geschuetzte_Tags.txt eintragen (schuetzen) bzw. dort abschalten (# davor). Gibt True zurück,
    wenn sich die Datei geändert hat. Lädt danach die Schutzliste neu."""
    global BIBLIOTHEK_GESCHUETZT
    import time
    tag = str(tag).strip()
    if not tag or not ordner:
        return False
    schreibe_standard_bibliotheken(ordner)
    pfad = os.path.join(ordner, E.GESCHUETZTE_DATEI)
    eintraege, _, _ = _lies_bibliothek(pfad)
    zeilen = open(pfad, encoding="utf-8-sig").read().splitlines()
    if schuetzen:
        if tag.lower() in eintraege:
            return False
        zeilen.append(tag)
    else:
        neu, geaendert = [], False
        for z in zeilen:
            if z.strip() and not z.strip().startswith("#") and z.strip().lower() == tag.lower():
                neu.append(f"# {z.strip()}   (Schutz aufgehoben am {time.strftime('%d.%m.%Y')})")
                geaendert = True
            else:
                neu.append(z)
        if not geaendert:
            return False
        zeilen = neu
    _schreibe_atomar(pfad, "\n".join(zeilen) + "\n")
    BIBLIOTHEK_GESCHUETZT = set(_lies_bibliothek(pfad)[0])
    return True


def bekannte_woerter():
    """Schritt 79: Wörter aus Bekannte_Woerter*.txt (klein geschrieben) - die Rechtschreibprüfung meldet sie nie."""
    return set(BIBLIOTHEK_BEKANNT or ())
