"""Fotiqueta: Tags: vorhandene Tags, Personen, Vokabular, Bereinigen, Angleichen, Tag-Planung.

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import re
from collections import Counter, defaultdict
import ft_einstellungen as E
import ft_inhalt                       # Schritt 237: Hauptkategorien in der Sprache der Tags
import ft_exiftool
import ft_protokoll
import ft_rechtschreibung              # Schritt 395: Formen des Laufs nur angleichen, wenn das Wort stimmt
import ft_bibliotheken
import ft_alben                       # Schritt 329: Alben („Album/Name“) wie Personen geschützt


# ----------------------------------------------------------------------------
# Tags & Vokabular
# ----------------------------------------------------------------------------
def text_aus(wert):
    if wert is None:
        return ""
    if isinstance(wert, list):
        return " ".join(str(x) for x in wert).strip()
    return re.sub(r"\s+", " ", str(wert)).strip()


def als_liste(wert):
    """
    ExifTool-JSON liefert Listen, bei nur einem Eintrag aber einen String. Ein einzelner String ist EIN Eintrag
    und wird nie an Kommas zerschnitten ("Müller, Anna" bleibt ein Tag). Mehrere Einträge kommen als Liste.
    """
    if wert is None or wert == "":
        return []
    teile = wert if isinstance(wert, list) else [wert]
    return [str(t).strip() for t in teile if str(t).strip()]


PERSONEN_ZWEIGE = ("people", "personen", "person")   # oberste Tags der Personen-Hierarchie (digiKam/Lightroom)


def ist_personen_zweig(name):
    """Schritt 72: oberster Tag einer Personen-Hierarchie - die üblichen Namen UND der eingestellte Zweig, unter
    den die Gesichtserkennung schreibt (E.PERSONEN_ELTERNTAG, z. B. „Contacts“)."""
    low = str(name).strip().lower()
    return low in PERSONEN_ZWEIGE or (bool(E.PERSONEN_ELTERNTAG) and low == E.PERSONEN_ELTERNTAG.strip().lower())


def ist_tiere_zweig(name):
    """Schritt 187: oberster Tag der Tiernamen („Haustiere/Luna“, E.TIERE_ELTERNTAG) - Tiernamen sind wie Personen
    geschützt (nie ersetzt/entfernt, nie Vorlage für die KI)."""
    return bool(E.TIERE_ELTERNTAG) and str(name).strip().lower() == E.TIERE_ELTERNTAG.strip().lower()


def tiere_zweig_teile():
    """Schritt 199 (Code-Prüfung): der eingestellte Tier-Zweig als Liste, klein und ohne Leerzeichen - auch
    verschachtelt („Tiere/Haustiere“ -> ['tiere', 'haustiere']); leer, wenn nichts eingestellt ist."""
    return [x.strip().lower() for x in re.split(r"[/|]", str(E.TIERE_ELTERNTAG or "")) if x.strip()]


def ist_tiere_pfad(teile):
    """Schritt 199 (Code-Prüfung): liegt dieser Pfad (Liste der Teile) UNTER dem Tier-Zweig, mit einem Namen darunter?
    Vorher wurde nur der erste Teil verglichen - mit einem verschachtelten Zweig („Tiere/Haustiere“) wurden die
    geschriebenen Namen nie erkannt, und der Tag „Haustiere“ allein galt schon als Tiername."""
    w = tiere_zweig_teile()
    return (bool(w) and len(teile) > len(w) and [str(t).strip().lower() for t in teile[:len(w)]] == w
            and bool(str(teile[-1]).strip()))


def personennamen_von(meta, mit_tieren=True, mit_alben=True):
    """Alle Personennamen eines Bildes, klein geschrieben: Gesichter (RegionName/PersonInImage) UND Personen, die
    in digiKam ohne Gesichtsrahmen zugewiesen wurden - die stehen nur als 'People/Name' in der TagsList bzw. als
    'People|Name' in der Lightroom-Hierarchie. Die Anzahl der Personen pro Bild spielt keine Rolle.
    Schritt 187: dazu die Tiernamen („Haustiere/Luna“) - sie werden überall wie Personennamen geschützt.
    Schritt 193: mit_tieren=False für den Tag-Editor - dort sind Tiernamen normale, sichtbare Tags.
    Schritt 329: dazu die Album-Namen („Album/Italien 2024“) - geschützt und kein Inhalt für die KI; der Tag-Editor
    zeigt sie getrennt als Alben."""
    namen = {p.lower() for feld in ("RegionName", "PersonInImage") for p in als_liste(meta.get(feld))}
    if mit_alben:
        namen |= ft_alben.album_namen_klein(meta)
    for feld, trenner in (("TagsList", "/"), ("HierarchicalSubject", "|")):
        for pfad in als_liste(meta.get(feld)):
            teile = [t.strip() for t in pfad.split(trenner)]
            if len(teile) > 1 and (ist_personen_zweig(teile[0]) or (mit_tieren and ist_tiere_pfad(teile))) \
                    and teile[-1]:
                namen.add(teile[-1].lower())
    return namen


def hat_sach_tags_oder_beschreibung(meta):
    """True, wenn das Bild Sach-Tags oder eine Beschreibung hat. Reine Gesichter/Personen zählen nicht."""
    return bool(extrahiere_vorhandene_tags(meta, nur_sach_tags=True)
                or text_aus(meta.get("Description") or meta.get("Caption-Abstract")))


def extrahiere_vorhandene_tags(meta, nur_sach_tags=False):
    """
    Vorhandene XMP-/IPTC-/digiKam-Tags inkl. Personen. Hierarchien ('Tiere/Hund') -> nur 'Hund'.
    Wenn nur_sach_tags=True, werden Personen ignoriert: Gesichtsnamen (RegionName/PersonInImage) UND
    gleichnamige Einträge in Subject/Keywords/TagsList (digiKam legt Personen auch unter TagsList ab).
    (Nur für Anzeige, CSV und Vokabular – geschrieben wird über plane_tags.)
    """
    felder = ("Subject", "Keywords", "TagsList") if nur_sach_tags else (
        "Subject", "Keywords", "TagsList", "RegionName", "PersonInImage"
    )
    personen = personennamen_von(meta) if nur_sach_tags else set()
    tags = []
    for feld in felder:
        for t in als_liste(meta.get(feld)):
            if feld == "TagsList":
                t = t.split("/")[-1].strip()
            if t and t.lower() not in personen:
                tags.append(t)
    return list(dict.fromkeys(tags))


def sammle_vokabular_aus_bestand(alle_meta):
    """
    Sammelt die häufigsten bestehenden Sach-Tags aus der Sammlung (ohne Personennamen),
    damit die KI bestehende digiKam-Begriffe bevorzugt wiederverwendet.
    """
    if not E.VORHANDENE_TAGS_ALS_VORLAGE:
        return []

    personennamen = set()
    for meta in alle_meta.values():
        personennamen |= personennamen_von(meta)

    zaehler = Counter()
    schreibweisen = defaultdict(Counter)
    weg = ft_bibliotheken.unerwuenscht()
    for meta in alle_meta.values():
        for tag in extrahiere_vorhandene_tags(meta, nur_sach_tags=True):
            low = tag.lower()
            if low in personennamen or low in weg:
                continue
            zaehler[low] += 1
            schreibweisen[low][tag] += 1

    # Gibt es mehrere Schreibweisen (HOMAG / Homag), gilt die häufigste - nicht die zuerst gefundene
    return [schreibweisen[low].most_common(1)[0][0] for low, _ in zaehler.most_common(E.MAX_VORLAGE_TAGS)]


def sammle_bestand(alle_meta, kontext):
    """Alle EIGENEN Sach-Tags der Sammlung (klein -> häufigste Schreibweise) - ohne Personen und ohne frühere
    KI-Tags. Grundlage für die Angleichung von KI-Tags an vorhandene Begriffe (BESTAND_ANGLEICHEN)."""
    zaehler = defaultdict(Counter)
    for pfad, meta in alle_meta.items():
        personen = personennamen_von(meta)
        try:
            alte_ki = {t.lower() for t in ft_protokoll.hole_alte_ki(kontext, ft_protokoll.protokoll_schluessel(pfad), meta)["subject"]}
        except ValueError:
            alte_ki = set()
        for tag in extrahiere_vorhandene_tags(meta, nur_sach_tags=True):
            low = tag.lower()
            if low not in personen and low not in alte_ki:
                zaehler[low][tag] += 1
    return {low: c.most_common(1)[0][0] for low, c in zaehler.items()}


def sammle_hierarchie(alle_meta, mit_tieren=True):
    """Blattname -> häufigster vorhandener digiKam-Pfad (z. B. 'hund' -> 'Tiere/Hund'), ohne KI- und Personen-Tags.
    Schritt 199 (Code-Prüfung): mit_tieren=False für den Tag-Editor - dort sind Tiernamen normale Tags, ein dort
    ergänzter Tiername kommt so unter „Haustiere/…“ statt flach als eigener Wurzel-Tag."""
    pfade = defaultdict(Counter)
    for meta in alle_meta.values():
        personen = personennamen_von(meta, mit_tieren=mit_tieren)
        for p in als_liste(meta.get("TagsList")):
            if E.DIGIKAM_KI_ELTERNTAG and p.startswith(E.DIGIKAM_KI_ELTERNTAG + "/"):
                continue
            blatt = p.split("/")[-1].strip().lower()
            if blatt and blatt not in personen:
                pfade[blatt][p] += 1
    return {blatt: c.most_common(1)[0][0] for blatt, c in pfade.items()}


BESTAND = {}                             # alle vorhandenen Sach-Tags des Laufs: klein -> Schreibweise
# Schritt 289 (Nutzer 07.12.2026, „Marktstand“ 1× neben „Marktstände“ 3× im selben Lauf): KI-Tags, die im laufenden
# Lauf schon vergeben wurden (klein -> Schreibweise). Gilt NUR für die Einzahl/Mehrzahl-Angleichung - nicht als
# „bekanntes Wort“ für die Rechtschreibung (sonst verschwände der Hinweis zu „Netzoö“ ab dem zweiten Foto).
LAUF_FORMEN = {}


def merke_lauf_formen(tags):
    """Schritt 289: KI-Tags eines fertig geplanten Fotos merken - spätere Fotos desselben Laufs gleichen Einzahl/
    Mehrzahl daran an (die zuerst vergebene Form gewinnt). Vorhandene Tags (BESTAND) haben weiter Vorrang."""
    if not E.BESTAND_ANGLEICHEN:
        return
    for t in tags:
        t = (t or "").strip()
        if t and " " not in t:
            LAUF_FORMEN.setdefault(t.lower(), t)


def _vergleichs_bestand():
    """BESTAND und die Formen dieses Laufs - BESTAND gewinnt."""
    if not LAUF_FORMEN:
        return BESTAND
    return {**LAUF_FORMEN, **BESTAND}


def _falsche_lauf_form(tag, schl):
    """Schritt 395 (Nutzertest 16.12.2026, „Sandale“ -> „Sandal“): True, wenn die Form nur aus diesem Lauf stammt (von
    der KI), das Wörterbuch sie NICHT kennt, das Wort der KI aber schon - dann nicht angleichen. Eigene Tags (BESTAND)
    behalten Vorrang; ohne Rechtschreibprüfung bzw. Wörterbuch bleibt es beim Angleichen."""
    if schl in BESTAND or schl not in LAUF_FORMEN or not E.RECHTSCHREIBPRUEFUNG:
        return False
    return (ft_rechtschreibung.ist_richtig(LAUF_FORMEN[schl]) is False
            and ft_rechtschreibung.ist_richtig(tag) is True)


LETZTE_ANGLEICHUNGEN = []                # für den CSV-Hinweis: ["Lagerregale -> Lagerregal", ...]


def _ohne_umlaut(wort):
    """Letzten Umlaut zurücksetzen: 'bäum' -> 'baum', 'häus' -> 'haus' (Mehrzahl mit Umlaut)."""
    for i in range(len(wort) - 1, -1, -1):
        if wort[i] in "äöü":
            return wort[:i] + {"ä": "a", "ö": "o", "ü": "u"}[wort[i]] + wort[i + 1:]
    return wort


# Schritt 241: die Regeln stehen je Sprache der Tags in inhalt\<kürzel>\listen.json („mehrzahl“), Deutsch:
# (Endung, Mindestlänge der Einzahl) = en 5, n 4, er 4, e 5, s 4 - Mindestlängen verhindern Fehlgriffe wie Reise->Reis,
# Eisen->Eis, Rinde->Rind. Mehrzahl mit Umlaut (Bäume/Baum), „fischen“ neben „Fisch“ = Verb, kein Dativ „Priestern“.
# Spanisch z. B. „peces“ -> „pez“, „árboles“ -> „árbol“, Akzente beim Vergleich gleich („camiones“/„camión“).


_AKZENTE = str.maketrans("áéíóúàèìòùâêîôû", "aeiouaeiouaeiou")


_VOKALE = "aeiouáéíóúàèìòùâêîôû"


def _gleich(wort, mz):
    """Vergleichsform: mit „akzente_gleich“ ohne Akzente (ñ und ü bleiben).
    Schritt 254 (Code-Prüfung): nur bei Wörtern, die auf einen Mitlaut enden - dort fällt der Akzent in der Mehrzahl
    weg („camión“/„camiones“). Bei einem Selbstlaut am Ende trennt der Akzent die Bedeutung („papá“ ≠ „papa“, „mamá“
    ≠ „mama“) und bleibt in der Mehrzahl („papás“) - dann kein Angleichen."""
    if mz.get("akzente_gleich") and wort and wort[-1] not in _VOKALE:
        return wort.translate(_AKZENTE)
    return wort


def _im_bestand(kandidat, mz, bestand=None):
    """Schlüssel in BESTAND (bzw. bestand) zur Form kandidat (mit „akzente_gleich“ auch mit anderen Akzenten) - sonst
    None."""
    bestand = BESTAND if bestand is None else bestand
    if kandidat in bestand:
        return kandidat
    if mz.get("akzente_gleich"):
        ziel = _gleich(kandidat, mz)
        return next((k for k in bestand if _gleich(k, mz) == ziel), None)
    return None


def _einzahl_formen(low, mz=None, minimum_lose=None):
    """Mögliche Einzahl-Formen eines kleingeschriebenen Wortes nach den Regeln der Tag-Sprache (mit Mindestlängen).
    minimum_lose: feste Mindestlänge statt der Regel (Vergleich zweier Tags im selben Foto, Schritt 139)."""
    mz = mz or ft_inhalt.mehrzahl()
    for endung, einzahl, minimum in mz["regeln"]:
        if not low.endswith(endung):
            continue
        basis = low[:-len(endung)] + einzahl
        varianten = (basis, _ohne_umlaut(basis)) if mz.get("umlaut") else (basis,)
        for kandidat in dict.fromkeys(varianten):
            umlaut = kandidat != basis
            if minimum_lose is not None:
                if len(kandidat) >= minimum_lose:
                    yield kandidat
            elif len(kandidat) >= minimum or (umlaut and len(kandidat) >= 4):
                yield kandidat


def _verb_statt_mehrzahl(en_form, andere, mz=None):
    """Schritt 96: Eine KLEIN geschriebene Form auf -en/-n neben einem GROSS geschriebenen Hauptwort ist meist das
    Verb, nicht die Mehrzahl ('fischen' zu 'Fisch', 'spielen' zu 'Spiel') - dann nicht angleichen. Schritt 241: nur,
    wo die Sprache das kennt („verb_klein“, Deutsch)."""
    mz = mz or ft_inhalt.mehrzahl()
    return bool(mz.get("verb_klein")) and (en_form[:1].islower() and andere[:1].isupper()
                                           and en_form.lower().endswith("n"))


def einzahl_im_bestand(tag):
    """Liefert die im Bestand vorhandene Einzahl zu einer Mehrzahl ('Lagerregale' -> 'Lagerregal'), sonst None.
    Nur Begriffe, die es im Bestand schon gibt - es wird nichts Neues erfunden."""
    low = tag.lower()
    bestand = _vergleichs_bestand()                       # Schritt 289: auch Formen aus diesem Lauf
    if not bestand or low in bestand or " " in low:
        return None
    mz = ft_inhalt.mehrzahl()
    for kandidat in _einzahl_formen(low, mz):
        schl = _im_bestand(kandidat, mz, bestand)
        if schl and _gleich(schl, mz) != _gleich(low, mz) and not _verb_statt_mehrzahl(tag, bestand[schl], mz) \
                and not _falsche_lauf_form(tag, schl):
            return bestand[schl]
    return None


def mehrzahl_im_bestand(tag):
    """Umkehrung von einzahl_im_bestand: liefert die im Bestand vorhandene Mehrzahl zu einer Einzahl der KI
    ('Brett' -> 'Bretter', 'Palette' -> 'Paletten', 'Baum' -> 'Bäume'), sonst None. Es gelten dieselben Regeln
    und Mindestlängen (kein 'Reis' -> 'Reise', kein 'Eis' -> 'Eisen')."""
    low = tag.lower()
    bestand = _vergleichs_bestand()                       # Schritt 289: auch Formen aus diesem Lauf
    if not bestand or low in bestand or " " in low:
        return None
    mz = ft_inhalt.mehrzahl()
    for endung, einzahl, _ in mz["regeln"]:
        if einzahl and not low.endswith(einzahl):
            continue
        if mz.get("kein_dativ") and endung == "n" and not einzahl and low.endswith(("er", "el")):
            # Schritt 70: 'Priester' -> 'Priestern', 'Lehrer' -> 'Lehrern' wäre der Dativ, keine Grundform. Lieber nicht
            # angleichen (auch wenn so 'Schwester'/'Schwestern' getrennt bleiben) als eine gebeugte Form verbreiten.
            continue
        stamm0 = low[:-len(einzahl)] if einzahl else low
        staemme = [stamm0] + ([stamm0[:i] + {"a": "ä", "o": "ö", "u": "ü"}[stamm0[i]] + stamm0[i + 1:]
                               for i in range(len(stamm0) - 1, -1, -1) if stamm0[i] in "aou"]
                              if mz.get("umlaut") else [])
        for stamm in staemme:
            schl = _im_bestand(stamm + endung, mz, bestand)
            if (schl and _gleich(schl, mz) != _gleich(low, mz)
                    and _gleich(low, mz) in {_gleich(f, mz) for f in _einzahl_formen(schl, mz)}
                    and not _verb_statt_mehrzahl(bestand[schl], tag, mz)
                    and not _falsche_lauf_form(tag, schl)):
                return bestand[schl]
    return None


def wende_vokabular_an(tag, vokabular_map):
    """Normalisiert einen KI-Tag über Synonyme und gleicht ihn mit bestehenden Vokabular-Tags ab.
    Ein EIGENES Synonym (Oberfläche) gilt genau so, wie es eingetragen ist - auch gegen eine andere Groß-/Klein-
    schreibung in den vorhandenen Tags (z. B. 'homag = HOMAG', obwohl manche Fotos noch 'Homag' haben)."""
    low = tag.lower()
    eigene = ft_bibliotheken.eigene_synonyme()            # Schritt 80: Feld + Bibliothek Eigene_Synonyme.txt
    if low in eigene and eigene[low]:
        return eigene[low]
    syn = ft_bibliotheken.synonyme()
    if low in syn:
        tag = syn[low]
        low = tag.lower()
    if low in vokabular_map:
        return vokabular_map[low]
    if low in BESTAND:
        return BESTAND[low]
    if E.BESTAND_ANGLEICHEN:
        form = einzahl_im_bestand(tag) or mehrzahl_im_bestand(tag)
        if form:
            LETZTE_ANGLEICHUNGEN.append(f"{tag} -> {form}")
            return form
    return tag


FREMDE_SCHRIFT = re.compile(r"[^\u0000-ɏ‐-―]")   # alles außer lateinischer Schrift (inkl. Umlaute, é, ñ)


TYPO_ANFUEHRUNGSZEICHEN = "„“”‚‘’«»‹›"   # „ “ ” ‚ ‘ ’ « » ‹ ›


def normalisiere_schreibweise(t):
    """'FLUGZEUG' -> 'Flugzeug', 'TEILnehmer' -> 'Teilnehmer'. Abkürzungen bis 3 Buchstaben (LKW, USA, BMW) bleiben.
    Marken mit besonderer Schreibweise (IKEA, LEGO, iPhone) stellt danach die Synonymliste wieder her."""
    woerter = []
    for w in t.split(" "):
        if (w.isupper() and len(w) > 3) or re.fullmatch(r"[A-ZÄÖÜ]{2,}[a-zäöüß]+", w):
            w = w[0] + w[1:].lower()
        woerter.append(w)
    return " ".join(woerter)


_ABKUERZUNG = re.compile(r"(?<![^\W_])[A-ZÄÖÜ]{2,4}(?![^\W_])")
# Schritt 397: Text in Anführungszeichen ist eine Aufschrift („Schilder 'KULT' und 'TUI'“), keine Abkürzung
_AUFSCHRIFT = re.compile(r"„[^“”\"]*[“”\"]|“[^”]*”|\"[^\"]*\"|«[^»]*»|»[^«]*«|‚[^‘’]*[‘’]|(?<!\w)['‘’][^'‘’]*['‘’](?!\w)")


def abkuerzungen_aus(beschreibung):
    """Schritt 396 (Nutzertest 16.12.2026: Tag „Iptv“, in der Beschreibung „IPTV“): Abkürzungen der Beschreibung als
    {klein: GROSS} - 2 bis 4 Großbuchstaben außerhalb von Anführungszeichen (dort stehen Aufschriften: „STOP“), die das
    Wörterbuch als normales Wort NICHT kennt. Ohne Rechtschreibprüfung/Wörterbuch oder bei einer Beschreibung in
    Großbuchstaben: nichts."""
    if not E.RECHTSCHREIBPRUEFUNG:
        return {}
    text = _AUFSCHRIFT.sub(" ", beschreibung or "")
    if sum(c.isupper() for c in text) * 2 > sum(c.isalpha() for c in text):
        return {}
    return {w.lower(): w for w in dict.fromkeys(_ABKUERZUNG.findall(text))
            if ft_rechtschreibung.ist_richtig(w[0] + w[1:].lower()) is False
            and ft_rechtschreibung.ist_richtig(w.lower()) is False}


def schreibe_abkuerzungen(tag, abk):
    """„Iptv Box“ -> „IPTV Box“ (auch mit Bindestrich). Wörter aus Synonymen/Marken („Lidl“) bleiben; steht das Wort in
    anderer Schreibweise schon in diesem Lauf, gewinnt die erste (sonst zwei Tags, die sich nur so unterscheiden)."""
    if not abk:
        return tag
    syn = ft_bibliotheken.synonyme()

    def wort(m):
        low = m.group(0).lower()
        if low not in abk or low in syn:
            return m.group(0)
        if m.group(0) == abk[low]:                         # Schritt 397: von der KI schon richtig geschrieben („USB“)
            return m.group(0)
        return LAUF_FORMEN.get(low, abk[low])
    return re.sub(r"[^\W\d_]+", wort, tag)


def bereinige_ki_tags(tags, vokabular_map, beschreibung=""):
    """beschreibung (Schritt 396): die der KI zum selben Foto - ihre Abkürzungen („IPTV“) gelten auch für die Tags."""
    ergebnis = []
    abk = abkuerzungen_aus(beschreibung)
    weg = ft_bibliotheken.unerwuenscht()
    del LETZTE_ANGLEICHUNGEN[:]
    for t in tags:
        # auch typografische Anführungszeichen am Rand entfernen - sonst verwirft FREMDE_SCHRIFT den ganzen Tag.
        # Schritt 244: Unterstrich = Leerzeichen („Remote_control“ -> „Remote control“; englische Läufe, ~jeder 8. Tag)
        # Schritt 254 (Code-Prüfung): nicht bei einem vorhandenen Tag mit „_“ („Baum_fällt“ aus Vokabular/Kontext) -
        # sonst passte er nicht mehr zum Vokabular und kam als zweiter Tag „Baum fällt“ dazu
        roh = re.sub(r"\s+", " ", str(t)).strip(" .,;:#\"' -" + TYPO_ANFUEHRUNGSZEICHEN)
        if "_" in roh and (roh.lower() in vokabular_map or roh.lower() in BESTAND):
            t = roh
        else:
            t = re.sub(r"\s+", " ", str(t).replace("_", " ")).strip(" .,;:#\"' -" + TYPO_ANFUEHRUNGSZEICHEN)
        if len(t) < 2 or len(t) > 40 or t.lower() in weg:
            continue
        if FREMDE_SCHRIFT.search(t):          # z. B. chinesische Zeichen - als Tag unbrauchbar
            continue
        t = normalisiere_schreibweise(t)
        if t.islower():
            t = t[0].upper() + t[1:]
        t = schreibe_abkuerzungen(t, abk)
        vorher = len(LETZTE_ANGLEICHUNGEN)
        t = wende_vokabular_an(t, vokabular_map)
        # Schritt 61: unerwünschte Wörter auch in mehrteiligen Tags ('Kinder Firmung', wenn 'Kinder' unerwünscht ist)
        if t.lower() in weg or (" " in t and any(w in weg for w in t.lower().split())):
            del LETZTE_ANGLEICHUNGEN[vorher:]      # Schritt 261: weggelassener Tag - keine Angleichung melden
            continue
        ergebnis.append(t)
    return list(dict.fromkeys(ergebnis))


def begrenze_hauptkategorien(ki_tags):
    """Schritt 62: Höchstens MAX_HAUPTKATEGORIEN Begriffe aus HAUPTKATEGORIEN je Foto unter den KI-Tags - die ersten
    bleiben (die KI nennt das Wichtigste zuerst). Gibt (behaltene_tags, weggelassene_tags) zurück."""
    if not E.MAX_HAUPTKATEGORIEN or not ft_inhalt.hauptkategorien():
        return ki_tags, []
    kategorien = {str(k).lower() for k in ft_inhalt.hauptkategorien()}
    behalten, weg, anzahl = [], [], 0
    for t in ki_tags:
        if t.lower() in kategorien:
            anzahl += 1
            if anzahl > E.MAX_HAUPTKATEGORIEN:
                weg.append(t)
                continue
        behalten.append(t)
    return behalten, weg


KATEGORIEN_SCHABLONE_MIN = 4             # Schritt 67: ab so vielen Hauptkategorien in einer Antwort ...
KATEGORIEN_SCHABLONE_REST = 1            # ... und höchstens so vielen anderen Tags gilt sie als abgeschriebene Liste
                                         #   ("Familie, Freunde, Urlaub, Ausflug, Haus, Hecke" ist brauchbar)


def ist_kategorien_schablone(ki_tags):
    """Schritt 67: True, wenn die KI im Wesentlichen die Liste der Hauptkategorien abgeschrieben hat - z. B.
    'Familie, Freunde, Urlaub, Ausflug, Feier, Geburtstag' bei einem Gruppenfoto. Nach der Grenze aus Schritt 62
    blieben davon nur 'Familie, Freunde' ohne einen konkreten Tag."""
    if not ft_inhalt.hauptkategorien() or not ki_tags:
        return False
    kategorien = {str(k).lower() for k in ft_inhalt.hauptkategorien()}
    anzahl = sum(1 for t in ki_tags if t.lower() in kategorien)
    return anzahl >= KATEGORIEN_SCHABLONE_MIN and len(ki_tags) - anzahl <= KATEGORIEN_SCHABLONE_REST


def entferne_oberbegriffe(ki_tags, vorhandene):
    """
    Allgemeine KI-Tags weglassen, wenn ein genauerer Begriff schon da ist - in den eigenen Tags oder den KI-Tags:
      1. Liste OBERBEGRIFFE ("Fahrzeug" neben "Lkw", "Tiere" neben "Hund")
      2. zusammengesetzte Wörter: "Rohr" neben "Kanalrohr", "Holz" neben "Brennholz" (Oberbegriff mind. 4 Buchstaben,
         damit z. B. "Tor" neben "Traktor" oder "Hof" neben "Bahnhof" bleibt)
    Nur für KI-Sach-Tags gedacht (Ortstags kommen erst danach dazu - "Österreich" neben "Oberösterreich" bleibt).
    Gibt (behaltene_tags, weggelassene_tags) zurück.
    """
    if not E.OBERBEGRIFFE_WEGLASSEN:
        return list(ki_tags), []
    alle = {t.lower() for t in list(ki_tags) + list(vorhandene)}
    genauer = {k.lower(): {u.lower() for u in v} for k, v in ft_inhalt.liste("oberbegriffe").items()}   # Schritt 240: Tag-Sprache
    # Schritt 240: Regel 2 passt zum Deutschen (zusammengesetzte Wörter) - im Spanischen strich sie z. B. „Vela“ neben
    # „Novela“. Je Sprache in listen.json „zusammengesetzte_woerter“.
    komposita = (ft_inhalt.laden(ft_inhalt.sprache(), "listen") or {}).get("zusammengesetzte_woerter",
                                                                           ft_inhalt.sprache() == ft_inhalt.RUECKFALL)
    behalten, weg = [], []
    for t in ki_tags:
        low = t.lower()
        andere = alle - {low}
        if low in genauer and genauer[low] & andere:
            weg.append(t)
        elif komposita and len(low) >= 4 and " " not in low and any(
                a.endswith(low) and len(a) > len(low) + 2 and " " not in a for a in andere):
            weg.append(t)
        else:
            behalten.append(t)
    return behalten, weg


def _formen_lose(low):
    """Schritt 139: Einzahl-Kandidaten mit kurzer Mindestlänge (3) - nur für den Vergleich ZWEIER Tags im selben Foto
    ('Felsen'/'Fels', 'Berge'/'Berg', 'Bäume'/'Baum'). Fehlgriffe wie Eisen/Eis sind hier kaum möglich, weil beide
    Wörter zugleich am Foto stehen müssten. Schritt 241: nach den Regeln der Tag-Sprache."""
    yield from _einzahl_formen(low, minimum_lose=3)


def ist_formen_paar(a, b):
    """True, wenn a und b Einzahl und Mehrzahl desselben Worts sind ('Fels'/'Felsen', 'Pflanze'/'Pflanzen').
    Nicht bei mehrteiligen Tags und nicht, wenn die kleingeschriebene -n-Form eher das Verb ist ('fischen'/'Fisch')."""
    la, lb = a.lower(), b.lower()
    if la == lb or " " in la or " " in lb:
        return False
    mz = ft_inhalt.mehrzahl()
    ga, gb = _gleich(la, mz), _gleich(lb, mz)
    if ga in {_gleich(f, mz) for f in _formen_lose(lb)}:
        return not _verb_statt_mehrzahl(b, a, mz)
    if gb in {_gleich(f, mz) for f in _formen_lose(la)}:
        return not _verb_statt_mehrzahl(a, b, mz)
    return False


def entferne_formen_dubletten(ki_tags, vorhandene):
    """Schritt 139: KI-Tag weglassen, wenn das Foto dieselbe Sache schon in der anderen Form trägt (eigener Tag
    'Felsen', KI ergänzt 'Fels' - 118× in einem Vergleichslauf). Die vorhandene Schreibweise gewinnt; unter neuen
    KI-Tags gewinnt der erste. Gibt (behaltene_tags, weggelassene_tags) zurück. Gehört zum Häkchen „Einzahl/Mehrzahl
    an vorhandene Tags angleichen“ (BESTAND_ANGLEICHEN)."""
    if not E.BESTAND_ANGLEICHEN:
        return list(ki_tags), []
    behalten, weg = [], []
    for t in ki_tags:
        if any(ist_formen_paar(t, v) for v in list(vorhandene) + behalten):
            weg.append(t)
        else:
            behalten.append(t)
    return behalten, weg


def vereinige_tags(vorhandene, neue):
    """Vorhandene Tags bleiben unverändert (auch Groß-/Kleinschreibung), neue werden ohne Duplikate ergänzt."""
    gesamt = {}
    for t in list(vorhandene) + list(neue):
        gesamt.setdefault(t.lower(), t)
    return list(gesamt.values())


_SCHREIB_TRENNER = re.compile(r"[\s\-‐-―_]+")


def schreib_schluessel(tag):
    """Schritt 261: Vergleichsform ohne Groß-/Kleinschreibung, Leerzeichen, Bindestriche und Unterstriche -
    „Muster + Haus Zentrum“, „Muster+Haus-Zentrum“ und „muster+haus zentrum“ sind gleich."""
    return _SCHREIB_TRENNER.sub("", str(tag).lower())


def ohne_schreib_dubletten(neue, vorhandene):
    """Schritt 261: neue Tags weglassen, die es (in den vorhandenen oder unter den schon behaltenen neuen) nur in
    anderer Schreibweise mit Leerzeichen/Bindestrichen gibt. Der erste gewinnt, vorhandene immer."""
    gesehen = {schreib_schluessel(t) for t in vorhandene}
    erg = []
    for t in neue:
        k = schreib_schluessel(t)
        if k and k in gesehen:
            continue
        gesehen.add(k)
        erg.append(t)
    return erg


def als_hs_pfad(tagslist_pfad):
    """digiKam-TagsList-Pfad 'KI-Tags/Hund' -> Lightroom-HierarchicalSubject 'KI-Tags|Hund'."""
    return "|".join(teil.strip() for teil in str(tagslist_pfad).split("/"))


def geschuetzte_tags_im_foto(meta, alte_ki_tl):
    """Nie als alter KI-Tag entfernt (klein geschrieben): Personen und die Blätter der eigenen digiKam- UND
    Lightroom-Hierarchie (alles außer früheren KI-Pfaden)."""
    alte_ki_tl = set(alte_ki_tl)
    alte_ki_hs = {als_hs_pfad(p) for p in alte_ki_tl}
    return (personennamen_von(meta)
            | {p.split("/")[-1].strip().lower() for p in als_liste(meta.get("TagsList")) if p not in alte_ki_tl}
            | {h.split("|")[-1].strip().lower() for h in als_liste(meta.get("HierarchicalSubject")) if h not in alte_ki_hs})


def schutz_namen(schutz):
    """Schritt 140: Einzel-Tags der Schutzliste (ohne Zweig-Einträge „Zweig/*“)."""
    return {s for s in schutz if not s.endswith("/*")}


def pfad_geschuetzt(pfad, trenner, schutz):
    """Schritt 140: TagsList-/Hierarchie-Pfad geschützt? Blatt steht auf der Schutzliste oder der Pfad liegt in einem
    geschützten Zweig („Vereine/*“ schützt „Vereine/Feuerwehr“, auch „Vereine|Feuerwehr“)."""
    if not schutz:
        return False
    teile = [x.strip().lower() for x in str(pfad).split(trenner)]
    if teile[-1] in schutz:
        return True
    for s in schutz:
        if s.endswith("/*"):
            zweig = [x.strip() for x in s[:-2].split("/")]
            if len(teile) > len(zweig) and teile[:len(zweig)] == zweig:
                return True
    return False


def ort_tags_von(meta):
    """Schritt 124: Ortstags eines Fotos (klein): Ort/Bundesland/Land der Datei und Blätter der Zweige „Orte/…“."""
    orte = {v.lower() for v in ort_aus_datei(meta).values() if v}
    for feld, trenner in (("TagsList", "/"), ("HierarchicalSubject", "|")):
        for p in als_liste(meta.get(feld)):
            teile = [x.strip() for x in str(p).split(trenner)]
            if len(teile) > 1 and teile[0].lower() in E.ORT_ZWEIGE and teile[-1]:
                orte.add(teile[-1].lower())
    return orte


def bleibt_beim_ersetzen(pfad, trenner, personen, orte):
    """Schritt 124: bleibt dieser TagsList-/Hierarchie-Pfad bei „Alle Tags ersetzen“? Personen- und Orts-Zweige,
    Personennamen und Ortstags ja, alles andere nein."""
    teile = [x.strip() for x in str(pfad).split(trenner)]
    return (ist_personen_zweig(teile[0]) or ist_tiere_pfad(teile) or ft_alben.ist_album_pfad(teile)
            or (len(teile) > 1 and teile[0].lower() in E.ORT_ZWEIGE)
            or teile[-1].lower() in personen or teile[-1].lower() in orte)


def bleibende_eigene_tags(meta, alte_ki):
    """Subject/Keywords, die nach dem Lauf sicher im Bild bleiben: ohne frühere KI-Tags (die werden ersetzt), außer
    sie sind geschützt. Grundlage für 'allgemeine Begriffe weglassen' - sonst fiel z. B. ein neuer KI-Tag 'Fahrzeug'
    wegen eines alten KI-Tags 'Auto' weg, der im selben Schritt gelöscht wurde (beide verloren, Schritt 45)."""
    voll = ft_bibliotheken.geschuetzte_tags()                         # Schritt 140
    schutz = schutz_namen(voll) | {p.split(t)[-1].strip().lower() for f, t in (("TagsList", "/"),
                                   ("HierarchicalSubject", "|")) for p in als_liste(meta.get(f))
                                   if pfad_geschuetzt(p, t, voll)}
    if E.ALLE_TAGS_ERSETZEN:                              # Schritt 124: es bleiben nur Personen und Ortstags
        bleibt = personennamen_von(meta) | ort_tags_von(meta) | schutz
        return [t for t in als_liste(meta.get("Subject")) + als_liste(meta.get("Keywords")) if t.lower() in bleibt]
    alte_low = {t.lower() for t in alte_ki["subject"]}
    geschuetzt = geschuetzte_tags_im_foto(meta, alte_ki["tagslist"]) | schutz
    return [t for t in als_liste(meta.get("Subject")) + als_liste(meta.get("Keywords"))
            if t.lower() not in alte_low or t.lower() in geschuetzt]


def schlagwoerter_aus(subject, keywords):
    """Schritt 449: alle Schlagwörter eines Fotos - XMP Subject (voller Text) und dazu die IPTC-Keywords, die keine gekürzte
    Fassung davon sind. Manche Programme schreiben nur IPTC."""
    gekuerzt = {ft_exiftool.kuerze_bytes(t, E.IPTC_GRENZEN["Keywords"]).lower() for t in subject}
    return vereinige_tags(list(subject) + [k for k in keywords if k.lower() not in gekuerzt], [])


def plane_tags(meta, ki_tags, kontext, schluessel, feste=(), nur_ordner_angaben=False):
    """
    Berechnet die neuen Tag-Listen:
    - Subject/Keywords: bisherige Einträge minus früherer KI-Tags, plus neue KI-Tags.
      Geschützt (nie entfernt) werden Personennamen und alles, was der Nutzer in digiKam vergeben hat.
    - digiKam-TagsList (nur wenn vorhanden): bisherige Pfade minus frühere KI-Pfade, plus neue KI-Pfade.
    - feste (Schritt 114, Ordner-Angaben): kommen in jedes Foto und zählen als EIGENE Tags (nicht ki_subject, also
      nicht ins KI-Protokoll) - „Frühere KI-Tags ersetzen“ entfernt sie später nicht.
    - SYNONYME_AUF_VORHANDENE (Schritt 113): eigene Synonyme auch auf vorhandene Tags („thunfisch“ -> „Thunfisch“),
      Personen nie; auch die Blätter der digiKam-/Lightroom-Hierarchie (außer Personen-Zweigen).
    - nur_ordner_angaben (Schritt 375, externe Prüfung K2): übersprungenes Foto, dem nur Ordner-Angaben nachgetragen
      werden (Schritt 360) - vorhandene Tags bleiben ganz, wie sie sind: kein „Alle Tags ersetzen“, keine Unerwünschten-
      oder Synonym-Regel auf vorhandene Tags (sonst verlor ein übersprungenes Foto mit „Alle ersetzen“ seine Tags).
    """
    ersetzen_alle = E.ALLE_TAGS_ERSETZEN and not nur_ordner_angaben
    unerw_vorhanden = E.UNERWUENSCHTE_AUS_VORHANDENEN and not nur_ordner_angaben
    syn_vorhanden = E.SYNONYME_AUF_VORHANDENE and not nur_ordner_angaben
    alt = ft_protokoll.hole_alte_ki(kontext, schluessel, meta)
    alte_ki_subject = {t.lower() for t in alt["subject"]}
    alte_ki_tl = set(alt["tagslist"])

    personen = personennamen_von(meta)
    # Schritt 140: Schutzliste - diese Tags/Zweige fallen nie weg (frühere KI-Tags, Unerwünschte, „Alle ersetzen“)
    schutz = ft_bibliotheken.geschuetzte_tags()
    s_namen = schutz_namen(schutz)
    tagslist_alt = als_liste(meta.get("TagsList"))
    eigene_tl = [p for p in tagslist_alt if p not in alte_ki_tl or pfad_geschuetzt(p, "/", schutz)]

    # Lightroom-Hierarchie (Trenner "|"): eigene Einträge = alles außer früheren KI-Pfaden
    hs_alt = als_liste(meta.get("HierarchicalSubject"))
    # Blätter geschützter Zweige („Vereine/Feuerwehr“) gelten auch als Schlagwort geschützt (sonst bliebe der
    # TagsList-Pfad stehen, das Subject „Feuerwehr“ fiele aber weg)
    s_namen = s_namen | {p.split("/")[-1].strip().lower() for p in tagslist_alt if pfad_geschuetzt(p, "/", schutz)} \
        | {h.split("|")[-1].strip().lower() for h in hs_alt if pfad_geschuetzt(h, "|", schutz)}
    alte_ki_hs = {als_hs_pfad(p) for p in alte_ki_tl}
    eigene_hs = [h for h in hs_alt if h not in alte_ki_hs or pfad_geschuetzt(h, "|", schutz)]

    geschuetzt = geschuetzte_tags_im_foto(meta, alte_ki_tl) | s_namen

    # Basis = XMP-Subject (voller Text) + IPTC-Keywords, die keine gekürzte Fassung eines Subject-Eintrags sind
    subject = als_liste(meta.get("Subject"))
    gekuerzt = {ft_exiftool.kuerze_bytes(t, E.IPTC_GRENZEN["Keywords"]).lower() for t in subject}
    keywords = [k for k in als_liste(meta.get("Keywords")) if k.lower() not in gekuerzt]
    basis = vereinige_tags(subject + keywords, [])
    entfernt = [t for t in basis if t.lower() in alte_ki_subject and t.lower() not in geschuetzt]
    # Schritt 140: was ohne Schutzliste weggefallen wäre (für Hinweis/CSV)
    bewahrt = [t for t in basis if t.lower() in alte_ki_subject and t.lower() in s_namen]
    unerw_tl = []
    if unerw_vorhanden:
        # Schritt 70: unerwünschte Wörter auch aus vorhandenen Tags entfernen - Personen und digiKam-Personen-Zweige nie
        weg = ft_bibliotheken.unerwuenscht()
        entfernt += [t for t in basis if t.lower() in weg and t.lower() not in personen and t not in entfernt
                     and t.lower() not in s_namen]
        bewahrt += [t for t in basis if t.lower() in weg and t.lower() in s_namen and t not in bewahrt]

        def unerw_pfad(p, trenner):
            teile = [x.strip() for x in p.split(trenner)]
            return (teile[-1].lower() in weg and not ist_personen_zweig(teile[0]) and not ist_tiere_pfad(teile)
                    and not ft_alben.ist_album_pfad(teile) and not pfad_geschuetzt(p, trenner, schutz))
        unerw_tl = [p for p in eigene_tl if unerw_pfad(p, "/")]
        eigene_tl = [p for p in eigene_tl if p not in unerw_tl]
        eigene_hs = [h for h in eigene_hs if not unerw_pfad(h, "|")]
    if ersetzen_alle:
        # Schritt 124: alle vorhandenen Sach-Tags ersetzen - Personen und Ortstags bleiben (Schritt 140: und Geschützte)
        orte = ort_tags_von(meta)
        entfernt += [t for t in basis if t.lower() not in personen and t.lower() not in orte and t not in entfernt
                     and t.lower() not in s_namen]
        bewahrt += [t for t in basis if t.lower() in s_namen and t.lower() not in personen and t.lower() not in orte
                    and t not in bewahrt]
        alle_tl = [p for p in eigene_tl if not bleibt_beim_ersetzen(p, "/", personen, orte)
                   and not pfad_geschuetzt(p, "/", schutz)]
        unerw_tl += [p for p in alle_tl if p not in unerw_tl]
        eigene_tl = [p for p in eigene_tl if p not in alle_tl]
        eigene_hs = [h for h in eigene_hs if bleibt_beim_ersetzen(h, "|", personen, orte)
                     or pfad_geschuetzt(h, "|", schutz)]
    basis = [t for t in basis if t not in entfernt]

    # Schritt 113: eigene Synonyme auch auf vorhandene Tags anwenden (Personen und Personen-Zweige nie)
    angepasst, tl_geaendert = [], False
    if syn_vorhanden:
        syn = ft_bibliotheken.eigene_synonyme()

        def syn_ziel(t):
            z = syn.get(str(t).strip().lower())
            return z if z and z != t else None
        neu_basis = []
        for t in basis:
            z = syn_ziel(t) if t.lower() not in personen else None
            if z:
                angepasst.append(f"{t} → {z}")
            neu_basis.append(z or t)
        basis = vereinige_tags(neu_basis, [])

        def syn_pfad(p, trenner):
            teile = p.split(trenner)
            blatt = teile[-1].strip()
            z = syn_ziel(blatt)
            if z and not ist_personen_zweig(teile[0].strip()) and not ist_tiere_pfad(teile) \
                    and not ft_alben.ist_album_pfad([x.strip() for x in teile]):
                teile[-1] = teile[-1].replace(blatt, z)
                return trenner.join(teile)
            return p
        alt_tl, alt_hs = list(eigene_tl), list(eigene_hs)
        eigene_tl = vereinige_liste([syn_pfad(p, "/") for p in eigene_tl])
        eigene_hs = vereinige_liste([syn_pfad(h, "|") for h in eigene_hs])
        tl_geaendert = eigene_tl != alt_tl or eigene_hs != alt_hs
        for p, q in zip(alt_tl, [syn_pfad(p, "/") for p in alt_tl]):
            if p != q and f"{p.split('/')[-1]} → {q.split('/')[-1]}" not in angepasst:
                angepasst.append(f"{p.split('/')[-1]} → {q.split('/')[-1]}")

    # Schritt 114: feste Tags aus den Ordner-Angaben - als eigene Tags, nach dem Entfernen alter KI-Tags
    feste = [t for t in vereinige_tags([], feste) if t.lower() not in personen]
    feste_low = {t.lower() for t in feste}
    # Schritt 117: feste Tags, die ein früherer Lauf aus den Ordner-Angaben schrieb und die dort nicht mehr stehen,
    # wieder herausnehmen - NUR diese (eigene Tags aus digiKam kennt das Protokoll nicht und bleiben), Personen nie
    alt_feste, alt_feste_tl = ft_protokoll.alte_feste(kontext, schluessel)
    alt_feste_low = {t.lower() for t in alt_feste}
    # Schritt 200 (externe Prüfung): Tags der Schutzliste fallen auch hier nie weg
    weg_feste = {t for t in alt_feste_low if t not in feste_low and t not in personen and t not in s_namen}
    weg_feste_tl = []
    if weg_feste:
        entfernt += [t for t in basis if t.lower() in weg_feste]
        basis = [t for t in basis if t.lower() not in weg_feste]
        weg_feste_tl = [p for p in eigene_tl if p.split("/")[-1].strip().lower() in weg_feste
                        and (p in alt_feste_tl or (not alt_feste_tl and "/" not in p))
                        and not pfad_geschuetzt(p, "/", schutz)]
        weg_hs = {als_hs_pfad(p) for p in weg_feste_tl}
        eigene_tl = [p for p in eigene_tl if p not in weg_feste_tl]
        eigene_hs = [h for h in eigene_hs if h not in weg_hs]
    basis = vereinige_tags(basis, feste)
    feste_tl = []
    if feste and tagslist_alt:                           # digiKam liest die TagsList - feste Tags auch dort
        blaetter_eigen = {p.split("/")[-1].strip().lower() for p in eigene_tl}
        for t in feste:
            if t.lower() not in blaetter_eigen:
                pfad_tl = kontext["hierarchie"].get(t.lower()) if E.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN else None
                feste_tl.append(pfad_tl or t.replace("/", "-").replace("|", "-"))
        eigene_tl = vereinige_liste(eigene_tl, feste_tl)
        if hs_alt:
            eigene_hs = vereinige_liste(eigene_hs, [als_hs_pfad(p) for p in feste_tl])
    # Schritt 117: welche TagsList-Pfade zu festen Tags gehören (neu angelegte + früher angelegte, die bleiben)
    feste_tl_merken = vereinige_liste(
        feste_tl, [p for p in eigene_tl if p.split("/")[-1].strip().lower() in feste_low
                   and (p in alt_feste_tl or ("/" not in p and p.strip().lower() in alt_feste_low))])

    basis_low = {t.lower() for t in basis}
    # Schritt 261 (Lauf 05.12.2026): ein KI-Tag, der sich von einem vorhandenen (oder einem früheren KI-Tag dieses
    # Fotos) nur durch Leerzeichen/Bindestriche unterscheidet („A+B-C“ neben „A + B C“), kommt nicht dazu - die
    # vorhandene Schreibweise bleibt; eigene Tags untereinander werden nie zusammengelegt
    ki_neu = ohne_schreib_dubletten([t for t in vereinige_tags([], ki_tags) if t.lower() not in basis_low
                                     and t.lower() not in personen], basis)

    # Lightroom-Hierarchie wird nur gepflegt, wenn sie vorhanden ist UND die TagsList ergänzt wird
    tagslist_neu, ki_tl, hs_neu = None, [], None
    behalten_ki_tl = []
    if E.DIGIKAM_TAGSLIST_ERGAENZEN and tagslist_alt:
        blaetter = {p.split("/")[-1].strip().lower() for p in eigene_tl}
        blaetter |= {h.split("|")[-1].strip().lower() for h in eigene_hs}
        for t in ki_neu:
            if t.lower() in blaetter:
                continue
            pfad_tl = kontext["hierarchie"].get(t.lower()) if E.DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN else None
            if not pfad_tl:
                name = t.replace("/", "-").replace("|", "-")
                pfad_tl = f"{E.DIGIKAM_KI_ELTERNTAG}/{name}" if E.DIGIKAM_KI_ELTERNTAG else name
            if pfad_tl not in eigene_tl and pfad_tl not in ki_tl:
                ki_tl.append(pfad_tl)
        tagslist_neu = eigene_tl + ki_tl
        if hs_alt:
            hs_neu = vereinige_liste(eigene_hs, [als_hs_pfad(p) for p in ki_tl])
    elif tagslist_alt and (unerw_tl or tl_geaendert or feste_tl or weg_feste_tl
                           or (ersetzen_alle and any(p in alte_ki_tl for p in tagslist_alt))):
        # TagsList wird sonst nicht gepflegt - nur Unerwünschte raus, Synonyme (113) und feste Tags (114) hinein;
        # frühere KI-Pfade bleiben dann stehen (wie bisher)
        # Schritt 124: bei „Alle Tags ersetzen“ auch die früheren KI-Pfade heraus
        behalten_ki_tl = [p for p in tagslist_alt if p in alte_ki_tl and p not in unerw_tl and not ersetzen_alle]
        tagslist_neu = vereinige_liste(eigene_tl, behalten_ki_tl)
        # externe Prüfung 15.12.2026: die stehen gebliebenen früheren KI-Pfade bleiben KI-Pfade (fürs Protokoll) -
        # sonst schrieb es bei „KI-Tags ersetzen“ „tagslist: []“, und die Pfade galten danach als eigene Tags
        if hs_alt:
            # Schritt 120 (externe Analyse): frühere KI-Pfade auch in der Lightroom-Hierarchie stehen lassen - sonst
            # liefen TagsList und HierarchicalSubject auseinander (KI-Pfade fehlten nur in HierarchicalSubject)
            unerw_hs = {als_hs_pfad(p) for p in unerw_tl}
            hs_neu = vereinige_liste(eigene_hs, [h for h in hs_alt if h in alte_ki_hs and h not in unerw_hs
                                                 and not ersetzen_alle])

    if ersetzen_alle and hs_alt and not tagslist_alt and set(eigene_hs) != set(hs_alt):
        hs_neu = eigene_hs              # Schritt 124: nur Lightroom-Hierarchie (ohne TagsList) - sonst blieben die alten
    # Für Anzeige/CSV nur Tags, die wirklich verschwinden (nicht erneut von der KI vergeben). Schritt 425: auch nicht, was
    # als fester Tag der Ordner-Angaben bleibt - die Lauf-Übersicht zeigte ihn rot durchgestrichen, obwohl er im Foto steht
    bleibt_low = {t.lower() for t in basis + ki_neu}
    entfernt_anzeige = [t for t in entfernt if t.lower() not in bleibt_low]
    if tagslist_neu is not None:
        entfernt_anzeige += [p for p in tagslist_alt if (p in alte_ki_tl or p in unerw_tl) and p not in ki_tl
                             and p not in behalten_ki_tl]
    return {
        "subject": basis + ki_neu,
        "tagslist": tagslist_neu,
        "hierarchicalsubject": hs_neu,
        "ki_subject": ki_neu,
        "ki_tagslist": ki_tl,
        "ki_tagslist_behalten": behalten_ki_tl,   # externe Prüfung 15.12.2026: frühere KI-Pfade, die stehen bleiben
        "alt_ki_subject": list(alt["subject"]),   # für das absturzsichere Protokoll
        "alt_ki_tagslist": list(alt["tagslist"]),
        "entfernt": entfernt_anzeige,
        "angepasst": angepasst,                   # Schritt 113: „thunfisch → Thunfisch“
        "feste": feste,                           # Schritt 114: feste Tags aus den Ordner-Angaben
        "feste_tl": feste_tl_merken,              # Schritt 117: deren TagsList-Pfade (fürs Protokoll)
        "feste_weg": [t for t in entfernt if t.lower() in weg_feste],    # Schritt 117: herausgenommen
        "geschuetzt": bewahrt,                    # Schritt 140: blieb nur wegen der Schutzliste
    }


def vereinige_liste(*listen):
    """Mehrere Listen zusammenführen, Reihenfolge behalten, Duplikate (exakt) entfernen."""
    return list(dict.fromkeys(x for liste in listen for x in liste))


def ort_tags(ortsdaten, vokabular_map):
    """
    Ortsnamen als Tags. Bewusst OHNE Synonym-Liste (ein Ort "Rad" darf nicht zu "Fahrrad" werden);
    nur Leerraum bereinigen und die Schreibweise an bereits vorhandene Tags angleichen.
    """
    ergebnis = []
    for t in (ortsdaten.get("ort"), ortsdaten.get("bundesland"), ortsdaten.get("land")):
        t = re.sub(r"\s+", " ", str(t or "")).strip()
        if t and len(t) <= 40:
            ergebnis.append(vokabular_map.get(t.lower(), t))
    return list(dict.fromkeys(ergebnis))


def ort_aus_datei(meta):
    """Die Ortsfelder, die in der Datei stehen (XMP bevorzugt, IPTC nur bei Bundesland/Land als Ersatz)."""
    return {
        "ort": text_aus(meta.get("City")),
        "bundesland": text_aus(meta.get("State")) or text_aus(meta.get("Province-State")),
        "land": text_aus(meta.get("Country")) or text_aus(meta.get("Country-PrimaryLocationName")),
    }


def behalte_ort_tags(meta, alte_ki_subject, vokabular_map):
    """
    Die Ortsauflösung hat nichts geliefert: Früher gesetzte Ortstags bleiben erhalten, wenn sie zu den
    Ortsfeldern der Datei passen. Sonst würden sie beim Ersetzen der alten KI-Tags verschwinden.
    """
    alt_low = {t.lower() for t in alte_ki_subject}
    return [t for t in ort_tags(ort_aus_datei(meta), vokabular_map) if t.lower() in alt_low]


def ist_unveraendert(plan, meta, beschreibung, vorhandene_beschr, ortsdaten, et_status):
    """
    True, wenn ein Schreibvorgang nichts ändern würde. Dann bleibt die Datei unangetastet (kein neues
    MetadataDate, kein erneuter OneDrive-Upload). Listen werden als Mengen verglichen (Reihenfolge egal).
    """
    if et_status != "Ja":                                   # Marker fehlt -> muss gesetzt werden
        return False
    if set(plan["subject"]) != set(als_liste(meta.get("Subject"))):
        return False
    if ft_exiftool.iptc_moeglich(meta.get("SourceFile", "")) and \
            set(ft_exiftool.iptc_liste(plan["subject"])) != set(als_liste(meta.get("Keywords"))):
        return False
    if plan["tagslist"] is not None and set(plan["tagslist"]) != set(als_liste(meta.get("TagsList"))):
        return False
    if plan.get("hierarchicalsubject") is not None and \
            set(plan["hierarchicalsubject"]) != set(als_liste(meta.get("HierarchicalSubject"))):
        return False
    for schl, feld in (("lastkeywordxmp", "LastKeywordXMP"), ("catalogsets", "CatalogSets")):   # externe Prüfung 15.12.
        if plan.get(schl) is not None and set(plan[schl]) != set(als_liste(meta.get(feld))):
            return False
    if not vorhandene_beschr and beschreibung:              # neue Beschreibung würde geschrieben
        return False
    if ortsdaten:
        datei = ort_aus_datei(meta)
        for feld in ("ort", "bundesland", "land"):
            if ortsdaten.get(feld) and text_aus(ortsdaten[feld]) != datei[feld]:
                return False
    return True
