# Fotiqueta – der lokale Foto-Tagger

**Installations- und Bedienungsanleitung – Schritt für Schritt**

*Stand: Version V26.11.28*

> **Alles läuft lokal auf Ihrem Rechner.** Das ist der Hauptgrund, warum es Fotiqueta gibt: Kein Foto, keine
> Beschreibung und kein Tag verlässt den PC – es gibt keine Cloud, kein Konto und keine Gebühren.
> **Einzige Ausnahme:** Ist die Ortsauflösung eingeschaltet, werden die GPS-Koordinaten (nicht die Fotos) an
> OpenStreetMap geschickt, um den Ortsnamen zu erfahren. Wer das nicht möchte, schaltet sie ab.

## Die Teile der Anleitung

> **Hier anfangen:** Der [Schnelleinstieg](02_Schnelleinstieg.md) zeigt auf zwei Seiten den empfohlenen Ablauf beim
> ersten Start. Im Programm öffnen **„Hilfe zu dieser Seite ↗“** neben jedem Seitentitel und die Taste **F1** den
> passenden Teil.

| Teil | Inhalt |
|---|---|
| [01 Installation](01_Installation.md) | Was benötigt wird, Installation des fertigen Pakets, Programm selbst bauen. |
| [02 Schnelleinstieg](02_Schnelleinstieg.md) | Der erste Start in zehn Schritten – hier anfangen. |
| [03 Oberfläche](03_Oberflaeche.md) | Kopfbereich, Seitenleiste, Seiten und Unterreiter, Statuswerte, Fortschritt und Protokoll. |
| [04 Fotos taggen](04_Fotos_taggen.md) | Seite „Fotos taggen“, Unterreiter „Durchlauf“: Modus, Überspringen, Ortsdaten, Aktionsleiste, empfohlener Arbeitsablauf. |
| [05 Gesichter](05_Gesichter.md) | Namen aus digiKam lernen, Gesichter suchen und zuordnen, Datenschutz. |
| [06 Tag-Editor](06_Tag_Editor.md) | Tags vieler Fotos von Hand bearbeiten, Ort korrigieren, feste Tags & Ort je Ordner. |
| [07 Problemfotos](07_Problemfotos.md) | Fenster „Problemfotos“: verwackelte, dunkle oder sonst auffällige Fotos. |
| [08 Metadaten schreiben](08_Metadaten_schreiben.md) | Unterreiter „Metadaten“: vorhandene Metadaten behandeln, alle Tags ersetzen, Datei- und Norm-Optionen, Berichte, digiKam. |
| [09 Schlagwörter und Bibliotheken](09_Schlagwoerter.md) | Unterreiter „Schlagwörter“: Tag-Anzahl, Vokabular, Synonyme, Rechtschreibung, Schutzliste, Bibliotheken. |
| [10 KI & Kontext, Modelle, Technik](10_KI.md) | Unterreiter „KI & Kontext“, Seite „Technik & System“, Modellwahl und getestete Modelle. |
| [11 Sicherungen und Rückgängig](11_Sicherungen.md) | Immer gesichert: Läufe und einzelne Fotos wiederherstellen. |
| [12 Ordner bereinigen](12_Ordner_bereinigen.md) | Dateinamen bereinigen, nach Aufnahmedatum umbenennen, Videos, Ordnerstruktur `JJJJ\MM`, alte Berichte. |
| [13 digiKam](13_digiKam.md) | Zusammenspiel mit digiKam, Metadaten neu einlesen. |
| [14 Ergebnisse prüfen und Fehlerbehebung](14_Hilfe.md) | CSV-Berichte, das „Gedächtnis“ (Dateien, die bleiben müssen), Fehlerbehebung. |
| [15 Lizenz und Quellen](15_Lizenz.md) | Lizenz, Haftung, Fremdbausteine, Ortsdaten. |

## Wozu Fotiqueta da ist

Eine große Fotosammlung ist nur so gut wie ihre Suche. Wer Tausende Bilder hat, findet „den Hund am Strand“ nur dann
schnell wieder, wenn die Fotos **verschlagwortet** sind – also passende Stichwörter (Tags) und eine kurze Beschreibung
tragen. Von Hand ist das bei vielen Bildern kaum zu schaffen.

Fotiqueta erledigt das automatisch: Ein **KI-Modell, das Bilder verstehen kann**, schaut sich jedes Foto an und
schlägt Stichwörter und eine kurze deutsche Beschreibung vor. Fotiqueta prüft und bereinigt diese Vorschläge und
schreibt sie **direkt in die Bilddatei** (Standardfelder XMP und IPTC). Damit sind die Tags in digiKam, in der
Windows-Suche und in vielen Bildbetrachtern sichtbar – und bleiben beim Kopieren erhalten.

Rund um das Taggen gibt es Werkzeuge: Die **Gesichtserkennung** lernt aus den Namen, die Sie in digiKam vergeben
haben, und schlägt dieselben Personen in neuen Fotos vor. Der **Tag-Editor** ändert Tags und Ort vieler Fotos auf
einmal von Hand; mit **festen Tags & Ort je Ordner** geben Sie einem Ordner Anlass, Tierart oder Aufnahmeort mit.
Das Fenster **„Problemfotos“** sammelt verwackelte, schwarze oder sonst auffällige Aufnahmen, **„Ordner bereinigen“**
räumt Namen wie `IMG_1234 (1).jpg` auf und sortiert nach Jahr/Monat, und unter **„Sicherungen“** lässt sich jeder Lauf
rückgängig machen.

### Was es genau macht

| Schritt | Was passiert |
|---|---|
| 1 Bestandsaufnahme | Alle Fotos (JPG, PNG, WebP) im gewählten Ordner und allen Unterordnern werden eingelesen – mit vorhandenen Tags, Beschreibung, Personen, Aufnahmezeit und GPS-Position. |
| 2 KI-Analyse | Eine verkleinerte Kopie jedes Fotos geht an das KI-Modell auf Ihrem Rechner. Mitgeschickt werden die Aufnahmezeit (für die Tageszeit), die vorhandenen eigenen Tags und der Ordnername (damit die KI ergänzt statt rät). |
| 3 Bereinigen | Füllwörter fliegen raus, Begriffe werden vereinheitlicht („Hunde“ → „Hund“), Marken bekommen ihre offizielle Schreibweise, allgemeine Begriffe neben genaueren werden weggelassen („Fahrzeug“ neben „LKW“), Einzahl/Mehrzahl und Schreibweise werden an Ihre eigenen Tags angeglichen, unbekannte Wörter gemeldet. |
| 4 Ort | Hat das Foto GPS-Daten, werden Ort, Bundesland und Land ermittelt und als Tags ergänzt (optional, OpenStreetMap). Fotos ohne GPS bekommen auf Wunsch den Ort aus den festen Angaben des Ordners. |
| 5 Sichern und schreiben | Vor dem Schreiben wird der bisherige Stand des Fotos gesichert – immer, je Lauf. Dann werden Tags, Beschreibung und Ortsfelder geschrieben. Das Änderungsdatum der Datei bleibt erhalten. |
| 6 Merken und Bericht | Ein Protokoll merkt sich, welche Tags von der KI stammen und mit welchem Modell – so können sie später gezielt ersetzt werden. Am Ende entsteht ein Bericht als CSV-Datei. |
| 7 Gesichter (optional) | Nach dem Taggen werden die Gesichter der bearbeiteten Fotos gesucht. Namen kommen erst in die Fotos, wenn Sie sie unter „Gesichter zuordnen“ bestätigen und schreiben ([Gesichter](05_Gesichter.md)). |

### Was dabei geschützt ist

| Bleibt erhalten | Wird ergänzt oder ersetzt |
|---|---|
| Ihre eigenen Tags und alle digiKam-Tags (Ausnahmen rechts) | neue KI-Tags und Ortsnamen |
| Personennamen – geändert nur, wenn Sie es unter „Gesichter zuordnen“ bestätigen | eine Beschreibung, wo noch keine ist |
| eigene Beschreibungen | auf Wunsch: eine früher von Fotiqueta geschriebene Beschreibung |
| geschützte Tags (Schutzliste), auch beim Ersetzen | bei einem erneuten Lauf: nur die früher von der KI gesetzten Tags |
| Bildinhalt und Qualität | nur auf Ihren ausdrücklichen Wunsch auch eigene Tags: „ALLE vorhandenen Tags ersetzen“, „Unerwünschte auch aus vorhandenen Tags“, Änderungen im Tag-Editor |
| das Änderungsdatum der Datei | feste Tags je Ordner, die ein Lauf geschrieben hat: entfernt der nächste Lauf, sobald sie nicht mehr in den Angaben stehen |
