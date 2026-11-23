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
