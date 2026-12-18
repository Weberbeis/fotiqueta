"""Fotiqueta: Ausgabezeilen mit Kennung (Schritt 211, Mehrsprachigkeit Phase 1 - Regel 8).

Die Oberfläche las früher die AUSGABETEXTE des Laufs („Bestandsaufnahme: …“, „Ergebnis: …“, „[Fertig]“ …), um
Statuszeile, Fortschritt, Farben und die Zusammenfassung zu füllen - übersetzt man die Texte, ginge das kaputt. Jetzt
bekommt jede Zeile, die die Oberfläche auswertet, eine Kennung mit (Art + Zahlen/Werte). Der Text ist nur noch für
die Anzeige; ausgewertet wird die Kennung.

    ft_ausgabe.zeile("Modell: qwen", art="modell", modell="qwen")
    ft_ausgabe.zeile(text, art="bild", nr=3, gesamt=70, bearbeitet=True, stufe="ok")

Ohne Hörer (Befehlszeile, Tests) ist zeile() einfach print(). Die Oberfläche setzt während eines Laufs HOERER =
Funktion(text, kennung) und bekommt Zeile und Kennung zusammen (gleiche Reihenfolge wie die übrige Ausgabe).

Arten (art) und Werte:
    bestand          gesamt, getaggt, offen (Bestandsaufnahme und „Bestand nach dem Lauf“)
    modell           modell
    bild             nr, gesamt, bearbeitet (True = geändert bzw. im Vergleich analysiert; zählt im Probelauf)
    aufgabe          was ("gesichter_suchen", "gesichter_lernen", "tiere_suchen", "tiere_lernen"), teil (z. B.
                     "namen_einlesen" oder None), nr, gesamt - Fortschritt; Zeilen gleicher was+teil ersetzen sich;
                     phase (nr, anzahl) in der Startzeile: Suchen nach dem Lauf teilen sich den Balken (Schritt 426)
    ergebnis         fehler (Anzahl), zaehler (nur Tagging-Lauf: {CSV-Status: Anzahl}), aktualisiert,
                     nachgetragen (Anzahl: ohne KI nur mit den Ordner-Angaben ergänzt)
    vorgang_ergebnis vorgang ("umbenennen", "einsortieren", "wiederherstellen", "loeschen"), anzahl, fehler, rest (Anzeigetext)
    csv              pfad
    ortsdaten, rechtschreibung   (nur Text für die Zusammenfassung)
    abbruch          (Text)
    ansehen          anzahl (Problemfotos)
    gesichert        anzahl (Lauf-Sicherung)
stufe (Farbe): "ok", "warnung", "fehler", "info" - unabhängig von der Art.

Nur Standardbibliothek; importiert nichts von Fotiqueta.
"""

HOERER = None          # Funktion(text, kennung) der Oberfläche während eines Laufs, sonst None


def zeile(text, art=None, stufe=None, **werte):
    """Zeile ausgeben (wie print) - mit Kennung, wenn ein Hörer da ist."""
    hoerer = HOERER
    if hoerer is None or (art is None and stufe is None):
        print(text)
        return
    kennung = dict(werte)
    if art is not None:
        kennung["art"] = art
    if stufe is not None:
        kennung["stufe"] = stufe
    hoerer(str(text), kennung)


def melde(fortschritt, text, **kennung):
    """Für Funktionen mit Parameter fortschritt=print: Standard (print/zeile) -> mit Kennung, eine eigene Funktion
    (Tests, Aufrufer) bekommt wie bisher nur den Text."""
    if fortschritt is print or fortschritt is zeile:
        zeile(text, **kennung)
    elif fortschritt is not None:
        fortschritt(text)
