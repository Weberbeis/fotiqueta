"""Fotiqueta: Zahlen für die Anzeige (Schritt 66).

Ganze Zahlen ab 1000 bekommen in Ausgabe, Oberfläche und Rückfragen einen Tausenderpunkt (99.234 Bilder).
CSV-Berichte und andere Dateien bleiben bewusst ohne Punkt - Tabellenprogramme lesen "1.352" sonst als Kommazahl
oder Datum. Das Modul importiert nichts von Fotiqueta und darf daher auch von `foto_backups.py` und
`dateinamen_bereinigen.py` benutzt werden.
Schritt 210 (Mehrsprachigkeit): das Tausenderzeichen kommt aus der Sprachdatei (ft_sprache; de/es Punkt, en Komma).
"""
import re
import ft_sprache                      # nur Standardbibliothek, importiert nichts von Fotiqueta


def zahl(n):
    """Ganze Zahl mit Tausenderzeichen der Sprache: 1352 -> '1.352', -2500 -> '-2.500', 999 -> '999'.
    Anderes bleibt, wie es ist."""
    return ft_sprache.zahl(n)


def lies_zahl(text):
    """Gegenstück für Ausgabezeilen (nur ganze Zahlen): '1.352', '1,352' oder '1352' -> 1352."""
    return int(re.sub(r"[.,\s  ]", "", str(text)))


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
