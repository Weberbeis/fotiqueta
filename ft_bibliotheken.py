"""Fotiqueta: Bibliotheken: Synonyme, Marken, unerwünschte Tags und KI-Regeln als Textdateien.

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import os
import re
import time
import zipfile
import ft_einstellungen as E
import ft_ausgabe                     # Schritt 235: Hinweise mit Kennung (Farbe)
import ft_sprache                     # Schritt 235: Hinweise in der Programmsprache
import ft_inhalt                      # Schritt 236: Dateinamen/Kommentare in der Sprache der Tags


# ---------------------------------------------------------------------------------------------------------------
# Bibliotheken (ab V26.11.20): Synonyme, Marken und unerwünschte Tags als Textdateien. Seit Schritt 236 (Phase 4) je
# Sprache der Tags ein Unterordner BIBLIOTHEK_ORDNER\de, \en, \es mit Dateinamen IN dieser Sprache (Nutzer 30.11.2026:
# „Unerwuenschte_Tags_Espanol.txt versteht keiner, der Spanisch spricht“) - Namen in inhalt\<kürzel>\bibliotheken.json:
#   Synonyme.txt, Marken.txt                  eine Zeile pro Eintrag:  alt = neu
#   Unerwuenschte_Tags.txt                    ein Wort pro Zeile (oder mit Komma getrennt)
#   Bekannte_Woerter.txt                      ein Wort pro Zeile: gilt bei der Rechtschreibprüfung immer als richtig
#   Eigene_Synonyme.txt                       alt = neu, gilt GENAU SO geschrieben und hat Vorrang (wie das Feld)
#   Geschuetzte_Tags.txt                      Schutzliste (Schritt 140)
#   KI_Regeln.txt                             eine Regel für die KI pro Zeile (Reihenfolge = Nummerierung im Prompt)
#   Jede weitere *.txt im Sprachordner wird mitgelesen; die Art erkennt Fotiqueta am Namensanfang der Sprache
#   („anfaenge“, z. B. „Unerwuenscht…“ / „Unwanted…“ / „Etiquetas_no_deseadas…“), sonst Synonyme.
#   Zeilen mit # sind Kommentare. "# alt = neu" schaltet einen Eintrag ab - er wird bei Updates NICHT wieder ergänzt.
# Es gilt NUR der Ordner der gewählten Tag-Sprache. Wirksam ist: Bibliotheken (alphabetisch) + eigene Einträge aus den
# Einstellungen (die haben Vorrang). Dateien direkt im BIBLIOTHEK_ORDNER (bis V26.11.30) ziehen einmal nach \de um.
# ---------------------------------------------------------------------------------------------------------------
BIBLIOTHEK_STAND = 26                    # erhöhen, wenn neue eingebaute Einträge dazukommen (22: Schritt 122,
#                                          23: Umbau-Schritt 4 - „palms“, „palm tree(s)“ = Palme; 24: Schritt 244 -
#                                          Marke „Milka“, en/es-Regel „mehrteilige Begriffe mit Leerzeichen“;
#                                          25: Schritt 246 - rund 600 Marken je Sprache; 26: Schritt 249 - Comfee,
#                                          Grundig, „de longhi“)


def _stand(sprache):
    """Stand der eingebauten Einträge (Schritt 237: in allen Tag-Sprachen derselbe - neue Einträge kommen bei einem
    höheren Stand in jeder Sprache dazu, soweit es sie dort gibt)."""
    return BIBLIOTHEK_STAND


ARTEN = ("synonyme", "marken", "unerwuenscht", "bekannt", "eigene", "geschuetzt")   # Standard-Bibliotheken (+ ki_regeln)


def _bt(*pfad, sprache=None, **werte):
    """Text aus inhalt\\<Tag-Sprache>\\bibliotheken.json."""
    return ft_inhalt.text("bibliotheken", *pfad, sprache=sprache, **werte)


def bibliothek_dateiname(art, sprache=None):
    """Schritt 236: Dateiname einer Standard-Bibliothek in der Tag-Sprache (z. B. „Etiquetas_protegidas.txt“)."""
    return _bt("dateien", art, sprache=sprache, ersatz=f"{art}.txt")


# Schritt 236: Programmtexte nennen die Bibliotheken als {bib_geschuetzt} … - eingesetzt wird der Name in der Tag-Sprache
ft_sprache.PLATZHALTER.update({f"bib_{a}": (lambda a=a: bibliothek_dateiname(a))
                               for a in ("synonyme", "marken", "unerwuenscht", "bekannt", "eigene", "geschuetzt",
                                         "ki_regeln")})


def bibliothek_sprach_ordner(ordner, sprache=None):
    """Schritt 236: Ordner der Bibliotheken einer Tag-Sprache (ordner\\de …). Zieht alte Dateien vorher um."""
    _umziehen(ordner)
    return os.path.join(ordner, sprache or ft_inhalt.sprache())


def bibliothek_datei(ordner, art, sprache=None):
    """Schritt 236: voller Pfad einer Standard-Bibliothek in der Tag-Sprache."""
    sprache = sprache or ft_inhalt.sprache()
    return os.path.join(bibliothek_sprach_ordner(ordner, sprache), bibliothek_dateiname(art, sprache))


def bibliothek_art(name, sprache=None):
    """Schritt 236: Art einer Bibliotheksdatei am Namensanfang ihrer Sprache - „ki_regeln“, „unerwuenscht“, „bekannt“,
    „eigene“, „geschuetzt“, sonst „synonyme“ (auch Marken und eigene Zusatzdateien)."""
    n = name.lower()
    anfaenge = ft_inhalt.eintrag("bibliotheken", "anfaenge", sprache=sprache) or {}
    for art in ("ki_regeln", "unerwuenscht", "bekannt", "eigene", "geschuetzt"):
        if any(n.startswith(str(a).lower()) for a in anfaenge.get(art) or ()):
            return art
    return "synonyme"


UMZUG_SICHERUNG = "Sicherung_vor_Sprachordnern_%Y-%m-%d_%H-%M-%S.zip"


def _umziehen(ordner):
    """Schritt 236: Bibliotheken, die noch direkt im Ordner liegen (bis V26.11.30, auch nach dem Import einer alten
    Umzugs-ZIP), EINMAL in den Ordner „de“ verschieben; „_Deutsch“ am Namensende fällt weg. Vorher wird der ganze
    Ordner als ZIP gesichert (Regel 7). Gibt den Pfad der Sicherung zurück, sonst None."""
    if not ordner:
        return None
    try:
        namen = sorted(n for n in os.listdir(ordner)
                       if n.lower().endswith(".txt") and os.path.isfile(os.path.join(ordner, n)))
    except OSError:
        return None
    if not namen:
        return None
    ziel = os.path.join(ordner, ft_inhalt.RUECKFALL)
    os.makedirs(ziel, exist_ok=True)
    sicherung = os.path.join(ordner, time.strftime(UMZUG_SICHERUNG))
    with zipfile.ZipFile(sicherung + ".tmp", "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for wurzel, _, dateien in os.walk(ordner):
            for d in sorted(dateien):
                if not d.lower().endswith((".zip", ".tmp")):
                    p = os.path.join(wurzel, d)
                    z.write(p, os.path.relpath(p, ordner))
    os.replace(sicherung + ".tmp", sicherung)
    belegt = set()
    for n in namen:                      # „Synonyme.txt“ steht sortiert vor „Synonyme_Deutsch.txt“ - kein Überschreiben
        neu = re.sub(r"_deutsch$", "", n[:-4], flags=re.IGNORECASE) + n[-4:]
        if neu.lower() in belegt:
            neu = n
        belegt.add(neu.lower())
        os.replace(os.path.join(ordner, n), os.path.join(ziel, neu))   # eine ältere Datei dort ist in der Sicherung
    ft_ausgabe.zeile(ft_sprache.text("meldungen", "hinweise", "bibliotheken_umgezogen", anzahl=len(namen), ordner=ziel,
                                     sicherung=os.path.basename(sicherung)), stufe="info")
    return sicherung


BIBLIOTHEK_SYNONYME = None               # aus den Dateien geladen (None = eingebaute Listen verwenden)


BIBLIOTHEK_UNERWUENSCHT = None


BIBLIOTHEK_BEKANNT = None               # Schritt 79: Wörter, die die Rechtschreibprüfung nie meldet


BIBLIOTHEK_EIGENE = None                # Schritt 80: eigene Synonyme aus Eigene_Synonyme*.txt (wie das Feld)


BIBLIOTHEK_KI_REGELN = None              # aus KI_Regeln*.txt geladen (None = EINGEBAUTE_KI_REGELN verwenden)


BIBLIOTHEK_GESCHUETZT = None             # Schritt 140: Einträge aus Geschuetzte_Tags*.txt (klein)


def _eingebaut(art, sprache=None):
    """Eingebaute Einträge einer Standard-Bibliothek. Schritt 236: Marken in jeder Sprache (Schreibweise ist überall
    gleich); Synonyme und unerwünschte Tags bisher nur Deutsch - die anderen Sprachen bekommen sie mit Schritt 239."""
    if art == "marken":
        return dict(ft_inhalt.liste("marken", sprache))    # Schritt 246: Marken je Tag-Sprache
    if art in ("bekannt", "eigene", "geschuetzt"):
        return {}                          # Schritt 79/80/140: anfangs leer - füllt der Nutzer
    if art == "synonyme":                  # Schritt 240: Liste der Tag-Sprache (inhalt\<kürzel>\listen.json)
        return dict(ft_inhalt.liste("synonyme", sprache))
    return {w: None for w in sorted(ft_inhalt.liste("unerwuenscht", sprache))}


def _eingebaute_regeln(sprache=None):
    """Eingebaute Regeln für die KI in der Tag-Sprache (Schritt 237: inhalt\\<kürzel>\\anfrage.json)."""
    return ft_inhalt.eingebaute_regeln(sprache)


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
    Geänderte und abgeschaltete (#) Einträge bleiben, wie sie sind. Schritt 236: im Ordner der Tag-Sprache
    (ordner\\de …), Dateinamen und Kommentarzeilen in dieser Sprache."""
    sprache = ft_inhalt.sprache()
    ordner = bibliothek_sprach_ordner(ordner, sprache)
    os.makedirs(ordner, exist_ok=True)
    soll = _stand(sprache)
    for art in ARTEN:
        pfad = os.path.join(ordner, bibliothek_dateiname(art, sprache))
        eingebaut = _eingebaut(art, sprache)
        if not os.path.exists(pfad):
            zeile = ("zeile_tag" if art == "geschuetzt" else "zeile_wort" if art in ("unerwuenscht", "bekannt")
                     else "zeile_paar")
            kopf = [_bt("kopf", "titel", titel=_bt("titel", art, sprache=sprache), sprache=sprache),
                    f"Bibliothek-Stand: {soll}", _bt("kopf", zeile, sprache=sprache)]
            # Schritt 84: Bekannte/Eigene/Geschützte haben nur eigene Einträge - das Programm ergänzt dort nie
            kopf += ft_inhalt.eintrag("bibliotheken", "kopf", "eigene" if art in ("bekannt", "eigene", "geschuetzt")
                                      else "standard", sprache=sprache) or []
            zeilen = [f"# {z}" for z in kopf] + [""]
            with open(pfad, "w", encoding="utf-8") as f:
                f.write("\n".join(zeilen + [_bibliothek_zeile(k, v) for k, v in eingebaut.items()]) + "\n")
            continue
        _, bekannt, stand = _lies_bibliothek(pfad)
        if stand >= soll:
            continue
        neu = [_bibliothek_zeile(k, v) for k, v in eingebaut.items() if k not in bekannt]
        text = open(pfad, encoding="utf-8-sig").read()
        if re.search(r"#\s*Bibliothek-Stand:\s*\d+", text):
            text = re.sub(r"#\s*Bibliothek-Stand:\s*\d+", f"# Bibliothek-Stand: {soll}", text, count=1)
        else:
            text = f"# Bibliothek-Stand: {soll}\n" + text
        if neu:
            text = (text.rstrip("\n") + f"\n\n# {_bt('vermerke', 'ergaenzt', stand=soll, sprache=sprache)}\n"
                    + "\n".join(neu) + "\n")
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


def schreibe_ki_regeln(ordner, reihenfolge=None, abgeschaltet=(), sprache=None):
    """Legt die Regel-Bibliothek der Tag-Sprache an (KI_Regeln.txt / AI_Rules.txt / Reglas_IA.txt; Reihenfolge: zuerst
    'reihenfolge', dann die übrigen eingebauten Regeln; 'abgeschaltet' mit # davor) bzw. ergänzt bei neuerem
    Programmstand fehlende eingebaute Regeln."""
    sprache = sprache or ft_inhalt.sprache()
    ordner = bibliothek_sprach_ordner(ordner, sprache)
    os.makedirs(ordner, exist_ok=True)
    pfad = os.path.join(ordner, bibliothek_dateiname("ki_regeln", sprache))
    abgeschaltet = set(abgeschaltet)
    eingebaut, soll = _eingebaute_regeln(sprache), _stand(sprache)
    if not os.path.exists(pfad):
        regeln = [r for r in (reihenfolge or []) if r in eingebaut]
        regeln += [r for r in eingebaut if r not in regeln]
        kopf = ft_inhalt.eintrag("bibliotheken", "ki_regeln_kopf", sprache=sprache) or []
        zeilen = ["# " + ft_sprache.fuellen(k, stand=soll) for k in kopf] + [""]
        zeilen += [f"# {r}" if r in abgeschaltet else r for r in regeln]
        _schreibe_atomar(pfad, "\n".join(zeilen) + "\n")
        return
    _, bekannt, stand = _lies_ki_regeln(pfad)
    if stand >= soll:
        return
    text = open(pfad, encoding="utf-8-sig").read()
    if re.search(r"#\s*Bibliothek-Stand:\s*\d+", text):
        text = re.sub(r"#\s*Bibliothek-Stand:\s*\d+", f"# Bibliothek-Stand: {soll}", text, count=1)
    else:
        text = f"# Bibliothek-Stand: {soll}\n" + text
    neu = [r for r in eingebaut if r not in bekannt]
    if neu:
        text = (text.rstrip("\n") + f"\n\n# {_bt('vermerke', 'ergaenzt', stand=soll, sprache=sprache)}\n"
                + "\n".join(neu) + "\n")
    _schreibe_atomar(pfad, text)


def uebernimm_ki_regeln(ordner, gespeicherte_regeln, abgeschaltet=()):
    """Umstellung der Oberfläche auf die Regel-Bibliothek: Gibt es die Datei noch nicht, übernimmt sie die
    eingebauten Regeln in der gespeicherten Reihenfolge (der Prompt bleibt gleich). 'abgeschaltet' = eingebaute
    Regeln, die der Nutzer gelöscht hatte - sie bekommen ein # davor. Alte Einstellungen = deutsche Regeln."""
    pfad = bibliothek_datei(ordner, "ki_regeln", ft_inhalt.RUECKFALL)
    if not os.path.exists(pfad):
        schreibe_ki_regeln(ordner, gespeicherte_regeln, abgeschaltet, sprache=ft_inhalt.RUECKFALL)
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
    basis = BIBLIOTHEK_KI_REGELN if BIBLIOTHEK_KI_REGELN is not None else _eingebaute_regeln()
    return list(dict.fromkeys(r.strip() for r in [*basis, *E.PROMPT_REGELN] if r and r.strip()))


def schalte_bibliothek_eintraege_ab(ordner, schluessel):
    """Setzt in den Standard-Bibliotheken ein # vor die Einträge mit diesen Schlüsseln (z. B. früher gelöschte
    eingebaute Synonyme). Sie bleiben sichtbar und werden bei Updates nicht wieder aktiv. Alte Einstellungen = Deutsch."""
    schluessel = {s.lower() for s in schluessel}
    for art in ARTEN:
        pfad = bibliothek_datei(ordner, art, ft_inhalt.RUECKFALL)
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
    """Liest alle *.txt im Ordner der Tag-Sprache (ordner\\de …, Schritt 236). Gibt (synonyme, unerwuenscht, info)
    zurück und setzt die globalen Bibliotheks-Listen. info: {"dateien": [...], "regeln": [...], "regel_dateien": [...],
    "ordner": Sprachordner}. Ohne Ordner: eingebaute Listen."""
    global BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN, BIBLIOTHEK_BEKANNT, BIBLIOTHEK_EIGENE
    global BIBLIOTHEK_GESCHUETZT
    ordner = E.BIBLIOTHEK_ORDNER if ordner is None else ordner
    if not ordner:
        BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN, BIBLIOTHEK_BEKANNT = None, None, None, None
        BIBLIOTHEK_EIGENE = BIBLIOTHEK_GESCHUETZT = None
        return ({**ft_inhalt.liste("synonyme"), **ft_inhalt.liste("marken")}, set(ft_inhalt.liste("unerwuenscht")),
                {"dateien": [], "regeln": _eingebaute_regeln(), "regel_dateien": [], "bekannt": 0, "eigene": 0})
    sprache = ft_inhalt.sprache()
    schreibe_standard_bibliotheken(ordner)
    schreibe_ki_regeln(ordner)
    ordner = bibliothek_sprach_ordner(ordner, sprache)
    syn, unerw, regeln, dateien, regel_dateien, bekannt, eigene = {}, set(), [], [], [], set(), {}
    geschuetzt = set()
    for name in sorted(os.listdir(ordner)):
        pfad = os.path.join(ordner, name)
        if not name.lower().endswith(".txt") or not os.path.isfile(pfad):
            continue
        art = bibliothek_art(name, sprache)
        try:
            if art == "ki_regeln":
                aktiv, _, _ = _lies_ki_regeln(pfad)
                regeln += [r for r in aktiv if r not in regeln]
                regel_dateien.append(name)
            else:
                eintraege, _, _ = _lies_bibliothek(pfad)
                if art == "unerwuenscht":
                    unerw |= set(eintraege)
                elif art == "bekannt":
                    bekannt |= set(eintraege)
                elif art == "eigene":
                    eigene.update({k: v for k, v in eintraege.items() if v})
                elif art == "geschuetzt":          # Schritt 140: Schutzliste
                    geschuetzt |= {k for k, v in eintraege.items() if v is None}
                else:
                    syn.update({k: v for k, v in eintraege.items() if v})
        except (OSError, UnicodeDecodeError) as e:
            ft_ausgabe.zeile(ft_sprache.text("meldungen", "hinweise", "bibliothek", name=name, fehler=e), stufe="warnung")
            continue
        dateien.append(name)
    BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN, BIBLIOTHEK_BEKANNT = syn, unerw, regeln, bekannt
    BIBLIOTHEK_EIGENE = eigene
    BIBLIOTHEK_GESCHUETZT = geschuetzt
    return syn, unerw, {"dateien": dateien, "regeln": regeln, "regel_dateien": regel_dateien, "bekannt": len(bekannt),
                        "eigene": len(eigene), "geschuetzt": len(geschuetzt), "ordner": ordner}


def synonyme():
    """Wirksame Synonyme: Bibliotheken (oder eingebaute Listen) + eigene Einträge (Vorrang)."""
    basis = BIBLIOTHEK_SYNONYME if BIBLIOTHEK_SYNONYME is not None else {**ft_inhalt.liste("synonyme"),
                                                                          **ft_inhalt.liste("marken")}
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
    schreibe_standard_bibliotheken(ordner)
    sprache = ft_inhalt.sprache()
    pfad = bibliothek_datei(ordner, "eigene", sprache)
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
                zeilen.append(f"# {z}   {_vermerk('ersetzt', sprache)}")
                ersetzt += 1
            else:
                zeilen.append(zeile)
    zeilen += [f"# {_vermerk('uebernommen', sprache, mit_zeit=True)}"]
    zeilen += [f"{k} = {v}" for k, v in eintraege.items()]
    _schreibe_atomar(pfad, "\n".join(zeilen) + "\n")
    return len(eintraege), ersetzt


def _vermerk(art, sprache, mit_zeit=False):
    """Schritt 236: Vermerk mit Datum in einer Bibliothek („(ersetzt am 30.11.2026)“) in der Tag-Sprache."""
    form = _bt("vermerke", "datum_zeit" if mit_zeit else "datum", sprache=sprache,
               ersatz="%d.%m.%Y %H:%M" if mit_zeit else "%d.%m.%Y")
    return _bt("vermerke", art, datum=time.strftime(form), sprache=sprache)


def unerwuenscht():
    """Wirksame unerwünschte Tags: Bibliotheken (oder eingebaute Liste) + eigene."""
    basis = BIBLIOTHEK_UNERWUENSCHT if BIBLIOTHEK_UNERWUENSCHT is not None else ft_inhalt.liste("unerwuenscht")
    # Schritt 70 (seit 240 in der Sprache der Tags): Wörter aus der Anfrage und geratene Verwandtschaft
    feste = set(ft_inhalt.liste("immer_unerwuenscht")) | (set() if E.VERWANDTSCHAFT_ERLAUBEN
                                                          else set(ft_inhalt.liste("verwandtschaft")))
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
    tag = str(tag).strip()
    if not tag or not ordner:
        return False
    schreibe_standard_bibliotheken(ordner)
    sprache = ft_inhalt.sprache()
    pfad = bibliothek_datei(ordner, "geschuetzt", sprache)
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
                neu.append(f"# {z.strip()}   {_vermerk('schutz_aufgehoben', sprache)}")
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
