"""Foto-Tagger: Zahlen für die Anzeige (Schritt 66).

Ganze Zahlen ab 1000 bekommen in Ausgabe, Oberfläche und Rückfragen einen Tausenderpunkt (99.234 Bilder).
CSV-Berichte und andere Dateien bleiben bewusst ohne Punkt - Tabellenprogramme lesen "1.352" sonst als Kommazahl
oder Datum. Das Modul importiert nichts vom Foto-Tagger und darf daher auch von `foto_backups.py` und
`dateinamen_bereinigen.py` benutzt werden.
"""
import re


def zahl(n):
    """Ganze Zahl mit Tausenderpunkt: 1352 -> '1.352', -2500 -> '-2.500', 999 -> '999'. Anderes bleibt, wie es ist."""
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    if isinstance(n, bool) or not isinstance(n, int):
        return str(n)
    return f"{n:,}".replace(",", ".")


def lies_zahl(text):
    """Gegenstück für Ausgabezeilen: '1.352' oder '1352' -> 1352."""
    return int(re.sub(r"[.\s]", "", str(text)))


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
        self.wert, self.bei = neu, vergangen
        return neu


def restzeit_text(sekunden):
    """'gleich fertig' unter 1 min, sonst 'noch ca. 14 min' bzw. 'noch ca. 1 h 20 min' (Schritt 111)."""
    if sekunden < 60:
        return "gleich fertig"
    minuten = int(round(sekunden / 60))
    if minuten < 60:
        return f"noch ca. {minuten} min"
    return f"noch ca. {zahl(minuten // 60)} h {minuten % 60} min"
