"""Fotiqueta: Zahlen für die Anzeige (Schritt 66).

Ganze Zahlen ab 1000 bekommen in Ausgabe, Oberfläche und Rückfragen einen Tausenderpunkt (99.234 Bilder).
CSV-Berichte und andere Dateien bleiben bewusst ohne Punkt - Tabellenprogramme lesen "1.352" sonst als Kommazahl
oder Datum. Das Modul importiert nichts von Fotiqueta und darf daher auch von `foto_backups.py` und
`dateinamen_bereinigen.py` benutzt werden.
Schritt 210 (Mehrsprachigkeit): das Tausenderzeichen kommt aus der Sprachdatei (ft_sprache; de/es Punkt, en Komma).
"""
import os
import re
import time
import ft_sprache                      # nur Standardbibliothek, importiert nichts von Fotiqueta

# Schritt 268 (externe Analyse 05.12.2026): Zwischendateien in Bilder-/Sicherungsordnern (KI-Protokoll, Problemfotos,
# Ordner-Angaben, lauf.json) an ihren Platz schieben, auch wenn OneDrive/Virenscanner das Ziel kurz festhält.
ERSETZEN_VERSUCHE, ERSETZEN_PAUSE = 6, 0.5


def _entferne_still(pfad):
    try:
        os.remove(pfad)
    except OSError:
        pass


def datei_gesperrt(pfad, versuche=3, pause=0.15):
    """Schritt 454: True, wenn die Datei da ist, sich aber gerade nicht öffnen lässt (Virenscanner, Abgleich). Wer eine Datei
    liest, ergänzt und wieder schreibt, darf „gesperrt“ nicht wie „leer“ behandeln - der übrige Inhalt wäre weg."""
    for versuch in range(versuche):
        try:
            with open(pfad, "rb"):
                return False
        except FileNotFoundError:
            return False
        except OSError:
            if versuch < versuche - 1:
                time.sleep(pause)
    return True


def auf_platte(pfad, versuche=1, pause=0.15):
    """Schritt 512 (externe Prüfung 23.12.2026): fertig geschriebene Datei fest auf die Platte bringen (fsync), bevor sie eine
    andere ersetzt - sonst kann nach einem Stromausfall der Name stimmen, der Inhalt aber fehlen. Größe und Dateidatum
    bleiben. Windows verlangt dafür Schreibzugriff („rb+“) - eine schreibgeschützte Datei ergibt PermissionError.
    versuche: so oft öffnen, wenn sie gerade gesperrt ist (Virenscanner). Ein Fehler von fsync selbst gilt sofort."""
    for versuch in range(versuche):
        try:
            f = open(pfad, "rb+")
            break
        except PermissionError:
            if versuch >= versuche - 1:
                raise
            time.sleep(pause)
    with f:
        os.fsync(f.fileno())


def ersetze_sicher(tmp, ziel, versuche=None, pause=None, behalten=False):
    """Zwischendatei atomar an ihren Platz schieben; wiederholt kurz bei PermissionError (OneDrive/Virenscanner)
    und räumt die Zwischendatei im Fehlerfall auf (keine verwaiste .tmp im Fotoordner). Der Fehler wird weitergereicht.
    behalten (Schritt 564): tmp bleibt im Fehlerfall - wenn es eine echte Datei ist oder noch anders gebraucht wird."""
    weg = (lambda p: None) if behalten else _entferne_still
    versuche = ERSETZEN_VERSUCHE if versuche is None else versuche
    pause = ERSETZEN_PAUSE if pause is None else pause
    # externe Prüfung 15.12.2026: Inhalt erst auf die Platte bringen, dann ersetzen - bei Stromausfall/Absturz direkt
    # nach dem Ersetzen stand sonst womöglich eine leere Datei an der Stelle des Protokolls
    try:
        auf_platte(tmp)
    except OSError:
        pass
    for i in range(versuche):
        try:
            os.replace(tmp, ziel)
            return
        except PermissionError:
            if i >= versuche - 1:
                weg(tmp)
                raise
            time.sleep(pause)
        except OSError:
            weg(tmp)
            raise


def wirklich_weg(pfad, listen=None):
    """Schritt 493 (Code-Prüfung): True, wenn die Datei fehlt UND ihr nächster vorhandener Elternordner lesbar ist und sie bzw. ihren
    Unterordner nicht (mehr) enthält - also gelöscht oder verschoben. False, wenn der Ordner gerade nicht lesbar ist
    oder der Unterordner zwar aufgeführt, aber nicht erreichbar ist (getrenntes Laufwerk, Sperre). listen: Merker für
    die Ordnerinhalte eines Durchgangs."""
    listen = {} if listen is None else listen
    p = os.path.abspath(pfad)
    while True:
        eltern = os.path.dirname(p)
        if eltern == p:
            return False
        if os.path.isdir(eltern):
            if eltern not in listen:
                try:
                    listen[eltern] = {n.lower() for n in os.listdir(eltern)}
                except OSError:
                    listen[eltern] = None
            namen = listen[eltern]
            return namen is not None and os.path.basename(p).lower() not in namen
        p = eltern


def ist_verknuepfung(pfad):
    """Schritt 504: Verknüpfung oder Junction (Windows) auf einen anderen Ordner? os.walk steigt in Junctions hinab
    (am PC geprüft, 21.12.2026) - wer einen Bilderordner durchläuft, lässt sie damit aus."""
    try:
        return os.path.islink(pfad) or (hasattr(os.path, "isjunction") and os.path.isjunction(pfad))
    except (OSError, ValueError):
        return True


def verknuepfte_unterordner(wurzel, auslassen=()):
    """Schritt 504: alle Verknüpfungen/Junctions unter wurzel (volle Pfade) - ohne in sie hinabzusteigen. auslassen:
    Ordnernamen, die gar nicht durchsucht werden (Papierkorb, System)."""
    erg = []
    for ordner, unter, _ in os.walk(wurzel):
        behalten = []
        for u in unter:
            if u in auslassen:
                continue
            p = os.path.join(ordner, u)
            if ist_verknuepfung(p):
                erg.append(os.path.abspath(p))
            else:
                behalten.append(u)
        unter[:] = behalten
    return erg


def zahl(n):
    """Ganze Zahl mit Tausenderzeichen der Sprache: 1352 -> '1.352', -2500 -> '-2.500', 999 -> '999'.
    Anderes bleibt, wie es ist."""
    return ft_sprache.zahl(n)


def lies_zahl(text):
    """Gegenstück für Ausgabezeilen (nur ganze Zahlen): '1.352', '1,352' oder '1352' -> 1352."""
    return int(re.sub(r"[.,\s  ]", "", str(text)))


# Schritt 255 (Sicherheit): Text, den eine Tabellenkalkulation als Formel ausführen würde (ein Tag „=…“ aus einem
# fremden Foto). In CSV-Dateien steht davor ein „'“; beim Lesen fällt es wieder weg (Pläne und Berichte liest das
# Programm selbst). Reine Zahlen („-12.3, 45.6“) bleiben, wie sie sind.
# Schritt 259 (Code-Prüfung): auch mit Leerzeichen davor („ =1+1“) - manche Programme kürzen sie vor dem Auswerten
_CSV_FORMEL = re.compile(r"'*[  ]*[=+\-@\t\r]")
# externe Prüfung 15.12.2026: nur echte Zahlen bzw. Zahlenpaare (GPS „-12.3, -45.6“) - „+1+1“ oder „-10+20“ rechnete
# die Tabellenkalkulation sonst als Formel aus
_CSV_ZAHL = re.compile(r"\s*[-+]?\d+(?:[.,]\d+)?(?:\s*,\s*[-+]?\d+(?:[.,]\d+)?)?\s*\Z")
# Schritt 257: auch nach einem Komma - die Dateien trennen mit „;“, ein Text mit Komma steht darum ohne Anführungszeichen
# in der Datei; eine Tabellenkalkulation, die an Kommas trennt, machte aus „Hund,=HYPERLINK(…)“ eine Formelzelle.
# Umkehrbar wie am Anfang: vor jede Folge von „'“ + Formelzeichen nach einem Komma kommt genau ein „'“ dazu.
# Schritt 258 (Code-Prüfung): ebenso nach einem Zeilenumbruch - eine Zelle mit Umbruch beginnt in manchen Programmen
# beim Einlesen eine neue Zeile, deren erstes Feld dann eine Formel wäre. Vorausschau statt Gruppe, damit ein Zeichen
# zugleich Trenner und Formelzeichen sein kann („\r“) und trotzdem jede Stelle genau ein „'“ bekommt.
_CSV_NACH_KOMMA = re.compile(r"([,\r\n][ \u00a0]*)(?='*[=+\-@\t\r])")
_CSV_NACH_KOMMA_ZURUECK = re.compile(r"([,\r\n][ \u00a0]*)'(?='*[=+\-@\t\r])")


def _schuetze_text(v):
    if _CSV_ZAHL.match(v):                       # reine Zahlen („-12.3, -45.6“) bleiben, wie sie sind
        return v
    v = _CSV_NACH_KOMMA.sub(r"\1'", v)
    return "'" + v if _CSV_FORMEL.match(v) else v


def _entschuetze_text(v):
    if v[:1] == "'" and _CSV_FORMEL.match(v):
        v = v[1:]
    return _CSV_NACH_KOMMA_ZURUECK.sub(r"\1", v)


def csv_text_zurueck(v):
    """Schritt 258: ein einzelner Text ohne den Schutz (z. B. ein Spaltenname der Kopfzeile)."""
    return _entschuetze_text(v)


def csv_schutz(zeile):
    """Zeile (dict) für csv.DictWriter: Texte, die mit einem Formelzeichen beginnen oder nach einem Komma eines
    enthalten, entschärft."""
    return {k: _schuetze_text(v) if isinstance(v, str) else v for k, v in zeile.items()}


def csv_zeilen(leser):
    """Zeilen eines csv.DictReader ohne den Schutz von csv_schutz - genau der ursprüngliche Text."""
    for zeile in leser:
        yield {k: _entschuetze_text(v) if isinstance(v, str) else v for k, v in zeile.items()}


JSON_TIEFE = 64


def zu_tief(wert, grenze=JSON_TIEFE):
    """Schritt 259 (Code-Prüfung): True, wenn gelesenes JSON tiefer als grenze verschachtelt ist. json.load liest bis
    etwa Tiefe 20.000, json.dump schreibt aber nur bis etwa 1.000 (RecursionError) - so eine Datei ließ sich laden
    und brach erst beim Speichern ab (z. B. nach dem Zurückkopieren der Fotos). Ohne Rekursion geprüft."""
    stapel = [(wert, 1)]
    while stapel:
        w, tiefe = stapel.pop()
        if isinstance(w, dict):
            kinder = w.values()
        elif isinstance(w, list):
            kinder = w
        else:
            continue
        if tiefe > grenze:
            return True
        stapel.extend((k, tiefe + 1) for k in kinder if isinstance(k, (dict, list)))
    return False


class ZoomAusschnitt:
    """Schritt 545 (Nutzer 30.12.2026: „Kann man bei der ‚großen Bildvorschau‘ auch einen Zoom einbauen“): Zoomstufe (1 = ganzes
    Bild) und Bildmitte (0..1) einer Großansicht. fw, fh = Fläche; bw, bh = Bildgröße."""
    HOECHSTENS = 8.0

    def __init__(self):
        self.ganz()

    def ganz(self):
        self.stufe, self.mx, self.my = 1.0, 0.5, 0.5

    def lage(self, fw, fh, bw, bh):
        """(Faktor, x, y): Vergrößerung und linke obere Bildecke auf der Fläche; am Rand bleibt nie unnötig etwas leer."""
        f = min(fw / bw, fh / bh) * self.stufe
        ecke = []
        for flaeche, bild, mitte in ((fw, bw * f, self.mx), (fh, bh * f, self.my)):
            ecke.append((flaeche - bild) / 2 if bild <= flaeche else min(0.0, max(flaeche - bild, flaeche / 2 - mitte * bild)))
        self.mx, self.my = (fw / 2 - ecke[0]) / (bw * f), (fh / 2 - ecke[1]) / (bh * f)
        return f, ecke[0], ecke[1]

    def zoomen(self, faktor, x, y, fw, fh, bw, bh):
        """Größer/kleiner, der Bildpunkt unter (x, y) bleibt dort. Rückgabe: hat sich etwas geändert?"""
        f, ox, oy = self.lage(fw, fh, bw, bh)
        neu = min(self.HOECHSTENS, max(1.0, self.stufe * faktor))
        neu = 1.0 if neu < 1.01 else neu
        if neu == self.stufe:
            return False
        px, py = (x - ox) / f, (y - oy) / f
        f *= neu / self.stufe
        self.stufe = neu
        self.mx, self.my = (px + (fw / 2 - x) / f) / bw, (py + (fh / 2 - y) / f) / bh
        self.lage(fw, fh, bw, bh)
        return True

    def schieben(self, dx, dy, fw, fh, bw, bh):
        f, _, _ = self.lage(fw, fh, bw, bh)
        self.mx -= dx / (bw * f)
        self.my -= dy / (bh * f)
        self.lage(fw, fh, bw, bh)

    def hinzeigen(self, x0, y0, x1, y1, fw, fh, bw, bh):
        """Rechteck (Bildpunkte) in die Mitte holen, wenn es nicht ganz zu sehen ist."""
        f, ox, oy = self.lage(fw, fh, bw, bh)
        if ox + x0 * f < 0 or oy + y0 * f < 0 or ox + x1 * f > fw or oy + y1 * f > fh:
            self.mx, self.my = (x0 + x1) / 2 / bw, (y0 + y1) / 2 / bh


class Restzeit:
    """Schritt 111 (Nutzerwunsch 24.11.2026): Restzeit, die im Zweifel ZU HOCH liegt und dann nur sinkt - eine Zeit,
    die schneller sinkt als angekündigt, beruhigt; eine steigende nicht. Aufschlag 20 %; nach oben korrigiert wird nur,
    wenn die neue Schätzung um mehr als 25 % über der bisherigen (um die vergangene Zeit verminderten) liegt."""
    AUFSCHLAG = 1.2
    NACH_OBEN_AB = 1.25

    def __init__(self):
        self.wert = None            # zuletzt angezeigte Restzeit (s)
        self.bei = None             # vergangene Zeit (s) bei dieser Anzeige

    def schaetze(self, vergangen, fertig, gesamt):
        """vergangen = Sekunden seit Start, fertig/gesamt = Anzahl. Gibt die Restzeit in Sekunden zurück."""
        if fertig <= 0 or gesamt <= fertig:
            return 0.0
        roh = vergangen / fertig * (gesamt - fertig) * self.AUFSCHLAG
        if self.wert is None:
            neu = roh
        else:
            bisher = max(0.0, self.wert - (vergangen - self.bei))
            neu = roh if roh > bisher * self.NACH_OBEN_AB else min(roh, bisher)
            # Schritt 182 (Nutzer 28.11.2026: „Zeit kann nicht stimmen“ - minutenlang „noch ca. 1 min“): wird es
            # langsamer, zählte die Anzeige trotzdem weiter herunter und lag weit unter der Wirklichkeit. Nie unter der
            # gemessenen Schätzung ohne Aufschlag.
            neu = max(neu, roh / self.AUFSCHLAG)
        self.wert, self.bei = neu, vergangen
        return neu


def ordner_teile(rel):
    """Schritt 279: relativer Ordnerpfad -> Tupel seiner Teile ('2026\\11\\23' -> ('2026', '11', '23'); '' -> ())."""
    return tuple(t for t in re.split(r"[\\/]", rel or "") if t and t != ".")


def ordner_baum(ordner):
    """Schritt 279 (Nutzer 07.12.2026: „Ordner einzeln als echten Stamm“): aus relativen Ordnerpfaden (Teile-Tupel,
    siehe ordner_teile) einen Baum für die Listen „Problemfotos“ und „Nacharbeiten“. Ergebnis: Liste von
    (anzeige, teile, kinder), nach Namen sortiert. Eine Ebene ohne eigene Einträge mit nur EINEM Unterordner wird mit
    diesem zusammengefasst („2026\\11“, wie „compact folders“) - die Einrückung bleibt klein, die Gliederung stimmt.
    Die Wurzel () selbst ist kein Knoten (ihre Einträge hängt der Aufrufer direkt an)."""
    eigen, wurzel = set(ordner), {}
    for teile in eigen:
        knoten = wurzel
        for t in teile:
            knoten = knoten.setdefault(t, {})

    def bauen(knoten, pfad):
        aus = []
        for name in sorted(knoten, key=lambda n: (n.lower(), n)):
            teile, kinder, anzeige = pfad + (name,), knoten[name], [name]
            while teile not in eigen and len(kinder) == 1:
                (unter, kinder), = kinder.items()
                teile += (unter,)
                anzeige.append(unter)
            aus.append((os.sep.join(anzeige), teile, bauen(kinder, teile)))
        return aus
    return bauen(wurzel, ())


def minuten_text(minuten):
    """Schritt 136: '14 min', ab 60 min in Stunden: '1 h 12 min', '2 h' (nie '72 min' oder '1 h 60 min')."""
    minuten = int(minuten)
    if minuten < 60:
        return f"{minuten} min"
    h, m = divmod(minuten, 60)
    return f"{zahl(h)} h {m} min" if m else f"{zahl(h)} h"


def restzeit_text(sekunden):
    """'gleich fertig' unter 1 min, sonst 'noch ca. 14 min' bzw. 'noch ca. 1 h 20 min' (Schritt 111)."""
    if sekunden < 60:
        return ft_sprache.text("allgemein", "gleich_fertig")                       # Schritt 227: Sprachdatei
    return ft_sprache.text("allgemein", "restzeit", zeit=minuten_text(round(sekunden / 60)))


# Schritt 562 (Nutzer 31.12.2026: „Für alle Dateien, damit sie am Anfang stehen“): das KI-Protokoll heißt jetzt mit „_“ vorne.
# Der alte Name gilt weiter, bis die Datei umbenannt ist (Laufbeginn oder „Dateinamen bereinigen“) - gelesen wird immer die, die da ist.
KI_DATEI_NEU = "_Fotiqueta_KI_Tags.json"         # muss zu ft_einstellungen.KI_PROTOKOLL_DATEI passen (test_v151)
KI_DATEI_ALT = "Fotiqueta_KI_Tags.json"


def ki_dateien(ordner, lang=str):
    """Vorhandene KI-Protokolle im Ordner (auch, wenn nur das Journal da ist) - die mit dem neuen Namen zuerst."""
    pfade = [os.path.join(ordner, n) for n in (KI_DATEI_NEU, KI_DATEI_ALT)]
    return [p for p in pfade if os.path.isfile(lang(p)) or os.path.isfile(lang(p + ".journal"))]


def ki_datei(ordner, lang=str):
    """Das KI-Protokoll des Ordners; gibt es noch keines, der Pfad für ein neues."""
    return (ki_dateien(ordner, lang) or [os.path.join(ordner, KI_DATEI_NEU)])[0]
