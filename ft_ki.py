"""Fotiqueta: KI-Anfrage an den KI-Server (LM Studio oder Ollama, Schritt 176), Antwort lesen, Modellwahl.

Teil des Kerns (Fotiqueta_kern.py) - seit Schritt 48 ein eigenes Modul. Einstellungen werden als E.NAME
gelesen, Funktionen anderer Module als ft_modul.name aufgerufen, damit Änderungen von Oberfläche und Tests
über den Kern (ft.NAME = ...) überall ankommen."""
import io
import os
import re
import json
import base64
from openai import OpenAI, BadRequestError
from PIL import Image, ImageOps
import ft_einstellungen as E
import ft_bibliotheken
import ft_tags


def erstelle_client():
    """KI-Verbindung aus den AKTUELLEN Einstellungen (LM_STUDIO_URL, KI_TIMEOUT)."""
    return OpenAI(base_url=E.LM_STUDIO_URL, api_key="lm-studio", timeout=E.KI_TIMEOUT, max_retries=1)


client = erstelle_client()   # wird zu Beginn jedes Laufs in main() neu erzeugt


# ----------------------------------------------------------------------------
# KI
# ----------------------------------------------------------------------------
def bild_zu_base64(pfad):
    """Kopie für die KI: dreht nach EXIF, verkleinert (außer MAX_BILDSEITE = 0) und kodiert als JPEG.
    Die Datei auf der Platte wird dabei nicht verändert."""
    with Image.open(pfad) as img:
        if E.MAX_BILDSEITE and E.MAX_BILDSEITE > 0:
            # Schritt 139: JPEG gleich verkleinert dekodieren (sehr große Fotos sonst ~600 MB RAM und langsam);
            # draft liefert mindestens die gewünschte Größe, thumbnail unten verkleinert genau
            try:
                img.draft("RGB", (2 * E.MAX_BILDSEITE, 2 * E.MAX_BILDSEITE))
            except (AttributeError, OSError, ValueError):
                pass
        img = ImageOps.exif_transpose(img)
        if img.mode != "RGB":
            img = img.convert("RGB")
        if E.MAX_BILDSEITE and E.MAX_BILDSEITE > 0:
            img.thumbnail((E.MAX_BILDSEITE, E.MAX_BILDSEITE))
        puffer = io.BytesIO()
        img.save(puffer, "JPEG", quality=88)
    return base64.b64encode(puffer.getvalue()).decode("ascii")


class BildFehler(Exception):
    """Die Bilddatei selbst ist nicht lesbar (zählt nicht als KI-Fehler)."""


def entferne_denktext(text):
    """
    Denkmodelle schreiben vor die Antwort einen Denktext, der selbst JSON-Entwürfe enthalten kann.
    Manche Vorlagen setzen das öffnende <think> schon in den Prompt - in der Antwort steht dann nur </think>.
    Daher zählt nur der Text nach dem LETZTEN </think>. Ein <think> ohne Ende = Denken abgebrochen.
    """
    text = text or ""
    if "</think>" in text:
        text = text.rsplit("</think>", 1)[1]
    # Schritt 200 (externe Prüfung): auch ein ZWEITER, abgeschnittener Denkblock nach dem ersten </think> - sonst kam nur
    # „kein JSON“ statt des Hinweises auf MAX_ANTWORT_TOKENS
    if "<think>" in text:
        raise ValueError("Denkvorgang nicht abgeschlossen (Antwort abgeschnitten?) - "
                         "MAX_ANTWORT_TOKENS oder KI_TIMEOUT erhöhen")
    return text


def tags_als_liste(wert):
    """'tags' kann je nach Modell Liste, Text ("Hund, Wiese") oder fehlerhaft sein - immer eine Liste daraus machen."""
    if wert is None:
        return []
    if isinstance(wert, str):
        return [t for t in re.split(r"[,;\n]", wert)]
    if isinstance(wert, list):
        ergebnis = []
        for t in wert:
            if isinstance(t, (str, int, float)) and not isinstance(t, bool):
                ergebnis.append(str(t))
        return ergebnis
    return []


def parse_ki_antwort(text, vokabular_map):
    """
    Liest das erste gültige JSON-Objekt mit "tags" oder "beschreibung" aus der Antwort. Steht davor Text mit
    geschweiften Klammern (z. B. "Ich antworte im Format {...}:"), wird zur nächsten "{" weitergesucht.
    """
    text = entferne_denktext(text)
    if "{" not in text:
        raise ValueError(f"Kein JSON in Antwort: {text[:120]!r}")
    decoder = json.JSONDecoder()
    daten, letzter_fehler = None, None
    for treffer in re.finditer(r"\{", text):
        try:
            objekt, _ = decoder.raw_decode(text[treffer.start():])   # liest genau EIN JSON-Objekt ab dieser "{"
        except json.JSONDecodeError as e:
            letzter_fehler = e
            continue
        if isinstance(objekt, dict) and ("tags" in objekt or "beschreibung" in objekt):
            daten = objekt
            break
    if daten is None:
        grund = f" ({letzter_fehler})" if letzter_fehler else ""
        raise ValueError(f"Ungültiges JSON in Antwort: {text[:120]!r}{grund}")
    beschreibung = ft_tags.text_aus(daten.get("beschreibung"))
    if beschreibung:
        beschreibung = beschreibung[0].upper() + beschreibung[1:]
    return beschreibung, ft_tags.bereinige_ki_tags(tags_als_liste(daten.get("tags")), vokabular_map)


def hauptkategorien_satz():
    """Satz mit der Liste der Hauptkategorien in der Anfrage ('' ohne Liste). Eigene Funktion, damit die Nachfrage
    aus Schritt 67 ihn wieder herausnehmen kann."""
    if not E.HAUPTKATEGORIEN:
        return ""
    return f" Falls eindeutig passend, nimm 1-2 Oberbegriffe aus dieser Liste: {', '.join(E.HAUPTKATEGORIEN)}."


def nachfrage_prompt(prompt_text):
    """Schritt 67, Nachtrag: Anfrage für die Nachfrage - OHNE die Liste der Hauptkategorien (bei gleicher Anfrage
    schrieb das Modell sie bei Temperatur 0 wieder ab) und mit der Bitte um konkrete Tags am Ende."""
    satz = hauptkategorien_satz()
    return (prompt_text.replace(satz, "", 1) if satz else prompt_text) + KATEGORIEN_NACHFRAGE_TEXT


def baue_prompt(vokabular_liste):
    teile = [
        "Analysiere dieses Bild für die Verschlagwortung einer Fotosammlung. "
        "Antworte ausschließlich als gültiges JSON ohne Markdown. "
        "'beschreibung': ein kurzer, sachlicher deutscher Satz zum sichtbaren Bildinhalt - nur, was zu sehen ist; "
        "keine Bemerkungen darüber, was im Bild fehlt oder nicht zu sehen ist, und keine Angaben zum Foto selbst "
        "(Format, Aufnahme). "                                     # Schritt 64
        f"'tags': {E.TAG_ANZAHL} deutsche Stichwörter (Hauptmotiv, Objekte, Tiere, Umgebung), das Wichtigste zuerst, "
        "je 1-2 Wörter, Substantive und Eigennamen großgeschrieben, keine Verben. "
        "Keine allgemeinen Tags wie 'Bild' oder 'Foto'."
    ]
    regeln = ft_bibliotheken.ki_regeln()
    if regeln:
        teile.append(" Regeln: " + " ".join(f"({i}) {r}" for i, r in enumerate(regeln, 1)))
    teile.append(hauptkategorien_satz())
    if vokabular_liste:
        teile.append(
            f" Diese Schlagwörter gibt es schon in der Sammlung. Passt einer davon zum Bild, verwende genau diese "
            f"Schreibweise - übernimm aber keinen Begriff, nur weil er in der Liste steht: {', '.join(vokabular_liste)}."
        )
    return "".join(teile)


def aufnahmezeit_text(meta):
    """'16.02.2020, 17:57 Uhr' aus DateTimeOriginal / CreateDate / XMP:DateCreated - sonst ''."""
    for feld in ("DateTimeOriginal", "CreateDate", "DateCreated"):
        m = re.match(r"(\d{4})[:\-](\d{2})[:\-](\d{2})[ T](\d{2}):(\d{2})", str(meta.get(feld) or ""))
        if m and m.group(1) != "0000" and m.group(2) != "00":
            j, mo, t, h, mi = m.groups()
            return f"{t}.{mo}.{j}, {h}:{mi} Uhr"
    return ""


def aufnahmezeit_stunde(meta):
    """Stunde der Aufnahme (0-23) oder None."""
    m = re.search(r", (\d{2}):\d{2} Uhr$", aufnahmezeit_text(meta))
    return int(m.group(1)) if m else None


def pruefe_tageszeit(ki_tags, meta):
    """
    Macht Sonnenauf-/-untergang-Tags mit der Aufnahmezeit stimmig - gilt überall auf der Welt:
    vormittags geht keine Sonne unter, nachmittags keine auf, und zwischen 10 und 15 Uhr gibt es keines von beiden.
    Gibt (neue_tags, hinweis) zurück.
    """
    stunde = aufnahmezeit_stunde(meta)
    if not E.TAGESZEIT_PRUEFEN or stunde is None:
        return ki_tags, ""
    neu, geaendert = [], []
    for t in ki_tags:
        low = t.lower()
        if low not in ("sonnenaufgang", "sonnenuntergang"):
            neu.append(t)
        elif 10 <= stunde < 15:
            geaendert.append(f"{t} entfernt")
        elif stunde < 12 and low == "sonnenuntergang":
            neu.append("Sonnenaufgang"); geaendert.append("Sonnenuntergang -> Sonnenaufgang")
        elif stunde >= 12 and low == "sonnenaufgang":
            neu.append("Sonnenuntergang"); geaendert.append("Sonnenaufgang -> Sonnenuntergang")
        else:
            neu.append(t)
    if not geaendert:
        return ki_tags, ""
    return ft_tags.vereinige_tags([], neu), f"Tageszeit korrigiert ({stunde} Uhr): " + ", ".join(geaendert)


def kontext_tags(meta, alte_ki_subject):
    """Eigene Sach-Tags des Bildes für die KI: ohne Personen, ohne frühere KI-Tags, ohne Datums-Tags ('Mai 2019')."""
    personen = ft_tags.personennamen_von(meta)
    ki_eltern = (E.DIGIKAM_KI_ELTERNTAG + "/").lower() if E.DIGIKAM_KI_ELTERNTAG else None
    for p in ft_tags.als_liste(meta.get("TagsList")):
        teile = [t.strip() for t in str(p).split("/")]
        if ki_eltern and p.lower().startswith(ki_eltern):
            personen.add(teile[-1].lower())          # KI-Zweig der digiKam-Hierarchie auslassen (Personen: personennamen_von)
    alt = {str(t).lower() for t in alte_ki_subject}
    tags = [t for t in ft_tags.extrahiere_vorhandene_tags(meta, nur_sach_tags=True)
            if t.lower() not in personen and t.lower() not in alt and not re.search(r"\b(19|20)\d{2}\b", t)]
    return tags[:E.MAX_KONTEXT_TAGS] if E.MAX_KONTEXT_TAGS else tags


def kontext_hinweis(meta, alte_ki_subject):
    """Zusatz am ENDE der Anfrage: vorhandene eigene Tags gelten als richtig, die KI ergänzt nur."""
    if not E.VORHANDENE_TAGS_ALS_KONTEXT or E.ALLE_TAGS_ERSETZEN:   # Schritt 124: sonst wiederholt die KI die alten
        return ""
    tags = kontext_tags(meta, alte_ki_subject)
    if not tags:
        return ""
    return (" Vorhandene Schlagwörter dieses Bildes (vom Besitzer vergeben, gelten als richtig): " + ", ".join(tags)
            + ". Ergänze nur fehlende Begriffe und widersprich ihnen nicht (z. B. keine andere Tierart).")


# Schritt 60: Ordnernamen als Hinweis auf Anlass und Ort ("Kinder_Firmung_20190518" -> "Kinder Firmung 2019")
ORDNER_ALLGEMEIN = {
    "bilder", "fotos", "foto", "photos", "photo", "pictures", "picture", "images", "image", "dcim", "camera", "kamera",
    "handy", "export", "exporte", "neu", "neuer ordner", "new folder", "diverse", "diverses", "sonstiges", "sonstige",
    "temp", "tmp", "download", "downloads", "whatsapp", "whatsapp images", "screenshots", "screenshot", "onedrive",
    "desktop", "dokumente", "documents", "eigene aufnahmen", "eigene bilder", "meine bilder", "videos", "video",
    "camera roll", "kamerarolle", "upload", "uploads", "sicherung", "backup", "alt", "neue", "unsortiert",
}


def bereinige_ordnername(name):
    """Ordnername lesbar machen: '_', '-', '.' -> Leerzeichen; Datum -> Jahr; andere Zahlen und Kamera-Ordner
    ('100CANON') weg. Ohne Buchstaben: ''."""
    t = re.sub(r"[_\-.,]+", " ", str(name))
    t = re.sub(r"(?<=\d)(?=[^\W\d])|(?<=[^\W\d])(?=\d)", " ", t)          # '1224Weihnachten' -> '1224 Weihnachten'
    t = re.sub(r"\b((?:19|20)\d{2})(?:\s?\d{2}){1,2}\b", r"\1", t)          # 20190518 / 2016 06 18 -> Jahr
    t = re.sub(r"\b\d{1,2}\s\d{1,2}\s((?:19|20)\d{2})\b", r"\1", t)          # 01 11 2014 -> 2014
    t = re.sub(r"\b\d{3}\s?[A-Z]{3,}\b", " ", t)                             # 100 CANON, 101APPLE
    t = re.sub(r"\b(?!(?:19|20)\d{2}\b)\d+\b", " ", t)                       # übrige Zahlen
    t = re.sub(r"\s+", " ", t).strip()
    return t if re.search(r"[^\W\d]", t) else ""


def ordner_begriffe(pfad):
    """Bereinigte Ordnernamen vom Bilderordner bis zum Ordner des Fotos (höchstens die letzten 4, ohne allgemeine
    Namen wie 'Bilder' oder 'DCIM', ohne Wiederholungen)."""
    ordner = os.path.dirname(os.path.abspath(pfad))
    basis = os.path.abspath(E.BILD_ORDNER) if E.BILD_ORDNER else ordner
    try:
        rel = os.path.relpath(ordner, basis)
    except ValueError:                                     # anderes Laufwerk
        rel = "."
    teile = [os.path.basename(basis.rstrip("\\/"))]
    if rel not in (".", "") and not rel.startswith(".."):
        teile += rel.split(os.sep)
    begriffe = []
    for t in teile:
        b = bereinige_ordnername(t)
        if b and b.lower() not in ORDNER_ALLGEMEIN and b.lower() not in (x.lower() for x in begriffe):
            begriffe.append(b)
    return begriffe[-4:]


def ordner_hinweis(pfad):
    """Zusatz am ENDE der Anfrage: Ordnernamen als Hinweis auf Anlass und Ort - ohne Personennamen in Tags."""
    if not E.ORDNERNAME_AN_KI:
        return ""
    begriffe = ordner_begriffe(pfad)
    if not begriffe:
        return ""
    return (f" Das Foto liegt im Ordner \"{' / '.join(begriffe)}\" (vom Besitzer benannt). Nutze den Ordnernamen nur, "
            "um Ereignis und Ort einzuordnen; passt ein Ereignis oder Ort daraus zum Bild, darf er ein Tag sein. "
            "Ordnernamen enthalten oft Vornamen: Verwende keine Personennamen als Tag und nenne sie nicht in der "
            "Beschreibung. Keine Jahreszahlen als Tag.")


# Schritt 67: Zusatz am ENDE der Anfrage, wenn die erste Antwort nur die Hauptkategorien-Liste wiederholt hat.
KATEGORIEN_NACHFRAGE_TEXT = (
    " Wichtig: Nenne als Tags nur konkrete, im Bild sichtbare Dinge, Personengruppen, Tätigkeiten und den Ort - "
    "keine allgemeinen Oberbegriffe wie Familie, Freunde, Feier oder Ausflug.")
KATEGORIEN_HINWEIS_OK = "Nachgefragt: erste KI-Antwort nannte fast nur Hauptkategorien"
KATEGORIEN_HINWEIS_BLEIBT = "KI nennt fast nur Hauptkategorien (auch nach Nachfrage)"


def _ein_buchstabe_anders(a, b):
    """True, wenn a und b sich um genau einen Buchstaben unterscheiden (eingefügt, gelöscht oder ersetzt)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    kurz, lang = (a, b) if len(a) < len(b) else (b, a)
    return any(lang[:i] + lang[i + 1:] == kurz for i in range(len(lang)))


def pruefe_ordner_tags(ki_tags, pfad):
    """Schritt 61: Absicherung des Ordnerhinweises (manche Modelle halten sich nicht an die Anweisung):
    1. Mehrteilige KI-Tags nur aus Wörtern der Ordnernamen ('Kinder Firmung') fallen weg - meist Vorname + Anlass;
       der Anlass allein ('Firmung') bleibt.
    2. Weicht ein einteiliger KI-Tag nur um einen Buchstaben von einem Ordnerwort ab ('Firmaung'), gilt die
       Schreibweise des Ordners - nur bei Ordnerwörtern ab 7 Buchstaben, sonst würde z. B. aus 'Messer' 'Messe'
       oder aus 'Rinder' 'Kinder'.
    Gibt (neue_tags, hinweis) zurück."""
    if not E.ORDNERNAME_AN_KI or not ki_tags:
        return ki_tags, ""
    woerter = {}
    for b in ordner_begriffe(pfad):
        for w in b.split():
            if re.fullmatch(r"[^\W\d_]{2,}", w):
                woerter.setdefault(w.lower(), w[0].upper() + w[1:])
    if not woerter:
        return ki_tags, ""
    neu, weg, korrigiert = [], [], []
    for t in ki_tags:
        teile = t.lower().split()
        if len(teile) >= 2 and all(x in woerter for x in teile):
            weg.append(t)
            continue
        if len(teile) == 1 and teile[0] not in woerter and len(teile[0]) >= 6:
            treffer = [w for w in woerter if len(w) >= 7 and _ein_buchstabe_anders(teile[0], w)]
            if len(treffer) == 1:
                korrigiert.append(f"{t} -> {woerter[treffer[0]]}")
                t = woerter[treffer[0]]
        neu.append(t)
    hinweise = ([f"Ordnername-Tag weggelassen: {', '.join(weg)}"] if weg else []) + \
               ([f"Schreibweise wie im Ordner: {', '.join(korrigiert)}"] if korrigiert else [])
    return (list(dict.fromkeys(neu)) if hinweise else ki_tags), "; ".join(hinweise)


def anlaesse_im_ordner(pfad):
    """Schritt 70: Anlässe (E.ANLAESSE), die als Wort in den Ordnernamen vorkommen - vom obersten Ordner zum Foto
    ('Firmung_Max/Messe' -> ['Firmung', 'Messe']), höchstens zwei. Auch zusammengesetzt am Wortanfang
    ('Geburtstagsfeier' -> 'Geburtstag'), nie mitten im Wort."""
    gefunden = []
    for b in ordner_begriffe(pfad):
        for w in b.split():
            low = w.lower()
            for a in sorted(E.ANLAESSE, key=len, reverse=True):
                if low == a or (low.startswith(a) and len(low) - len(a) >= 3):
                    if E.ANLAESSE[a] not in gefunden:
                        gefunden.append(E.ANLAESSE[a])
                    break
    return gefunden[:2]


def anlass_aus_ordner(ki_tags, pfad):
    """Fehlen Anlässe aus dem Ordnernamen unter den KI-Tags, kommen sie vorne dazu; allgemeine Ersatzbegriffe der KI
    (E.ANLASS_ERSATZ, z. B. 'Ausflug', 'Fest') fallen dann weg. Gibt (tags, 'hinzugefügte Anlässe'|'') zurück."""
    if not (E.ORDNERNAME_AN_KI and E.ANLASS_AUS_ORDNER):
        return ki_tags, ""
    anlaesse = anlaesse_im_ordner(pfad)
    if not anlaesse:
        return ki_tags, ""
    klein = {a.lower() for a in anlaesse}
    rest = [t for t in ki_tags if t.lower() not in E.ANLASS_ERSATZ or t.lower() in klein]
    vorhanden = {t.lower() for t in ki_tags}
    neu = [a for a in anlaesse if a.lower() not in vorhanden]
    return list(dict.fromkeys(neu + rest)), ", ".join(neu)


def aufnahmezeit_hinweis(meta):
    """Zusatz am ENDE der Anfrage (der gleichbleibende Teil davor kann von LM Studio zwischengespeichert werden)."""
    if not E.AUFNAHMEZEIT_AN_KI:
        return ""
    zeit = aufnahmezeit_text(meta)
    if not zeit:
        return ""
    # Bewusst ohne Beispielsätze - manche Modelle schreiben Formulierungen aus der Anfrage wörtlich ab.
    return (f" Aufnahmezeitpunkt laut Kamera: {zeit} (Ortszeit). Er dient nur dazu, die Tageszeit richtig "
            "einzuordnen. Sonnenaufgang oder Sonnenuntergang nur angeben, wenn die Sonne im Bild zu sehen ist oder "
            "tief am Horizont steht - vormittags nie Sonnenuntergang, nachmittags nie Sonnenaufgang. "
            "Erwähne die Uhrzeit nicht und leite daraus KEINE Jahreszeit ab.")


def analysiere_bild(pfad, modell, prompt_text, vokabular_map):
    try:
        b64 = bild_zu_base64(pfad)
    except Exception as e:
        raise BildFehler(f"{type(e).__name__}: {e}") from e
    nachrichten = [{
        "role": "user",
        "content": [
            {"type": "text", "text": prompt_text},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
        ],
    }]
    parameter = {"model": modell, "messages": nachrichten, "temperature": E.KI_TEMPERATUR}
    if E.MAX_ANTWORT_TOKENS:
        parameter["max_tokens"] = E.MAX_ANTWORT_TOKENS
    if E.KI_SERVER == "ollama" and "thinking" in ollama_faehigkeiten(modell):
        # Schritt 176: Denk-Modelle bei Ollama ohne „Nachdenken“ - sonst Tausende Tokens je Foto (erprobt: nach 6.000
        # Tokens abgeschnitten, ohne Antwort). Ollama: reasoning_effort "none" = Denken aus (OpenAI-Schnittstelle).
        parameter["extra_body"] = {"reasoning_effort": "none"}
    try:
        antwort = client.chat.completions.create(response_format=E.ANTWORT_SCHEMA, **parameter)
    except BadRequestError as e:
        if not schema_nicht_unterstuetzt(e):
            raise                                 # andere Ursache (Modell, Bild, Parameter) sichtbar lassen
        antwort = client.chat.completions.create(**parameter)
    global LETZTES_ANTWORT_MODELL
    LETZTES_ANTWORT_MODELL = str(getattr(antwort, "model", "") or "").strip() or None
    wahl = antwort.choices[0]
    try:
        return parse_ki_antwort(wahl.message.content, vokabular_map)
    except ValueError as e:
        if getattr(wahl, "finish_reason", None) == "length":
            raise ValueError(f"Antwort nach {E.MAX_ANTWORT_TOKENS} Tokens abgeschnitten - "
                             f"MAX_ANTWORT_TOKENS erhöhen ({e})") from e
        raise


SCHEMA_FEHLER_WOERTER = ("response_format", "json_schema", "schema", "structured output", "grammar")


def schema_nicht_unterstuetzt(fehler):
    """True, wenn ein BadRequest erkennbar am vorgegebenen Antwortformat (JSON-Schema) liegt - nur dann wird ohne
    Schema wiederholt. Andere Ursachen (falsches Modell, kein Bildinput, ungültige Parameter) bleiben sichtbar."""
    teile = [str(fehler), getattr(fehler, "message", None), getattr(fehler, "body", None)]
    text = " ".join(str(t) for t in teile if t).lower()
    return any(w in text for w in SCHEMA_FEHLER_WOERTER)


LETZTES_ANTWORT_MODELL = None            # Modell, das laut LM Studio die letzte Antwort geliefert hat


MODELL_ABWEICHUNG_GEMELDET = set()       # (gewählt, geantwortet) - Warnung nur einmal je Lauf


def ist_embedding_modell(modell_id):
    """Embedding-Modelle (z. B. text-embedding-nomic-embed-text-v1.5) erzeugen nur Zahlenvektoren und können keine
    Bilder beschreiben. LM Studio leitet Anfragen an sie still an ein anderes geladenes Modell weiter."""
    return "embed" in str(modell_id or "").lower()


def modell_typen(url=None):
    """Schritt 127: Modell-Typen laut LM Studios eigener Schnittstelle (/api/v0/models): {id: "vlm"|"llm"|
    "embeddings"}. Leer, wenn es die Schnittstelle nicht gibt (anderer Server, ältere LM-Studio-Version) - dann wird
    nicht nach Typ gefiltert. url: andere Adresse als E.LM_STUDIO_URL (Oberfläche, im Hintergrund)."""
    import json
    import urllib.request
    basis = re.sub(r"/v1/?$", "", str(url or E.LM_STUDIO_URL or "").rstrip("/"))
    try:
        with urllib.request.urlopen(basis + "/api/v0/models", timeout=3) as r:
            daten = json.loads(r.read().decode("utf-8", "replace"))
        return {str(m.get("id")): str(m.get("type") or "") for m in daten.get("data", []) if m.get("id")}
    except Exception:
        return {}


def ki_server_name(art=None):
    """Schritt 176: „LM Studio“, „Ollama“ bzw. „ohne KI“ - für Meldungen."""
    return E.KI_SERVER_NAMEN.get(art or E.KI_SERVER, "KI-Server")


_OLLAMA_FAEHIGKEITEN = {}                # (Basisadresse, Modell) -> [„vision“, „thinking“, …]; je Programmlauf gemerkt


def ollama_faehigkeiten(modell, url=None):
    """Schritt 176: Fähigkeiten eines Ollama-Modells laut /api/show („vision“ = versteht Bilder, „thinking“ = denkt
    vor der Antwort). Leer, wenn Ollama nicht antwortet - dann wird nichts gefiltert bzw. nichts abgeschaltet."""
    import urllib.request
    basis = re.sub(r"/v1/?$", "", str(url or E.LM_STUDIO_URL or "").rstrip("/"))
    schluessel = (basis, str(modell))
    if schluessel not in _OLLAMA_FAEHIGKEITEN:
        try:
            anfrage = urllib.request.Request(basis + "/api/show", data=json.dumps({"model": str(modell)}).encode(),
                                             headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(anfrage, timeout=5) as r:
                daten = json.loads(r.read().decode("utf-8", "replace"))
            _OLLAMA_FAEHIGKEITEN[schluessel] = [str(f) for f in (daten.get("capabilities") or [])]
        except Exception:
            return []
    return _OLLAMA_FAEHIGKEITEN[schluessel]


def modell_liste(timeout=15, versuche=1, url=None, server=None):
    """Verfügbare Modelle auf dem KI-Server - mit kurzem Timeout (Server aus: sofort Fehler; Server hängt: nach 15 s).
    Embedding-Modelle werden weggelassen (können keine Bilder beschreiben). Schritt 127: bei LM Studio auch Modelle, die
    es ausdrücklich als reine Text-Modelle („llm“) führt - unbekannter Typ bleibt drin. Schritt 176: bei Ollama nur
    Modelle mit „vision“ (laut /api/show); „ohne KI“: leere Liste, ohne zu fragen.
    url (Schritt 130): eigene Adresse, ohne E.LM_STUDIO_URL zu ändern - sicher im Hintergrund-Thread."""
    server = server or E.KI_SERVER
    if server == "aus":
        return []
    typen = modell_typen(url) if server == "lmstudio" else {}
    client = OpenAI(base_url=url, api_key="lm-studio", timeout=timeout, max_retries=versuche) if url else \
        erstelle_client().with_options(timeout=timeout, max_retries=versuche)
    namen = [m.id for m in client.models.list().data
             if not ist_embedding_modell(m.id) and typen.get(m.id, "vlm") == "vlm"]
    if server == "ollama":
        namen = [n for n in namen if not (f := ollama_faehigkeiten(n, url)) or "vision" in f]
    return namen


def waehle_modell():
    """
    Fragt den KI-Server nach den verfügbaren Modellen. MODELL gesetzt: Name muss darunter sein (Groß-/Kleinschreibung
    egal), sonst Abbruch mit Liste. MODELL = None: erstes Modell. Wirft RuntimeError bei jedem Problem.
    """
    name = ki_server_name()
    if E.KI_SERVER == "aus":
        raise RuntimeError("Die KI ist ausgeschaltet (Technik & System › KI-Server: „Ohne KI“). Ohne KI geht nur "
                           "„Nur analysieren“.")
    if E.MODELL and ist_embedding_modell(E.MODELL):
        raise RuntimeError(f"'{E.MODELL}' ist ein Embedding-Modell und kann keine Bilder beschreiben - {name} würde "
                           "die Anfragen still an ein anderes Modell weitergeben. Bitte ein Bild-Modell (Vision) "
                           "wählen, z. B. qwen3-vl-8b-nsfw-caption-v4.5.")
    modelle = modell_liste()
    if not modelle:
        raise RuntimeError(f"In {name} ist kein Modell mit Bildverständnis verfügbar."
                           + (" (Ollama: z. B. „ollama pull qwen3-vl:8b-instruct“.)" if E.KI_SERVER == "ollama" else ""))
    if not E.MODELL:
        if len(modelle) > 1:
            print(f"[Hinweis] Mehrere Modelle verfügbar, verwende das erste: {modelle[0]} "
                  f"(andere: {', '.join(modelle[1:])})")
        return modelle[0]
    for m in modelle:
        if m.lower() == E.MODELL.lower():
            return m
    raise RuntimeError(f"Modell '{E.MODELL}' ist in {name} nicht verfügbar. "
                       f"Verfügbar: {', '.join(modelle)} -> oben unter „KI-Modell“ eines davon wählen.")
