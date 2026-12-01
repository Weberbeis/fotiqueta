# Fotiqueta – Einleitung

*Teil 00 der Anleitung · Stand: Version V26.12.01 · zurück zur [Übersicht](00_Uebersicht.md) · weiter mit dem [Schnelleinstieg](02_Schnelleinstieg.md)*

## Wozu Fotiqueta da ist

Eine große Fotosammlung ist nur so gut wie ihre Suche. Wer Tausende Bilder hat, findet „den Hund am Strand“ nur dann
schnell wieder, wenn die Fotos **verschlagwortet** sind – also passende Stichwörter (Tags) und eine kurze Beschreibung
tragen. Von Hand ist das bei vielen Bildern kaum zu schaffen.

Fotiqueta erledigt das automatisch: Ein **KI-Modell, das Bilder verstehen kann**, schaut sich jedes Foto an und
schlägt Stichwörter und eine kurze Beschreibung vor. Fotiqueta prüft und bereinigt diese Vorschläge und
schreibt sie **direkt in die Bilddatei** (Standardfelder XMP und IPTC). Damit sind die Tags in jeder Fotoverwaltung
(z. B. digiKam oder Lightroom), in der Windows-Suche und in vielen Bildbetrachtern sichtbar – und bleiben beim
Kopieren erhalten.

Rund um das Taggen deckt Fotiqueta die übrige Arbeit an einer Fotosammlung gleich mit ab: Die **Gesichtserkennung**
lernt aus schon benannten Gesichtern und schlägt dieselben Personen in neuen Fotos vor; ebenso erkennt Fotiqueta
**Ihre Hunde und Katzen** wieder. Der **Tag-Editor** ändert Tags und Ort vieler Fotos auf einmal von Hand; mit
**festen Tags & Ort je Ordner** geben Sie einem Ordner Anlass, Tierart oder Aufnahmeort mit. Das Fenster
**„Problemfotos“** sammelt verwackelte, schwarze oder sonst auffällige Aufnahmen, **„Ordner bereinigen“** räumt Namen
wie `IMG_1234 (1).jpg` auf und sortiert nach Jahr/Monat, und unter **„Sicherungen“** lässt sich jeder Lauf rückgängig
machen.

**Drei Sprachen:** Fotiqueta spricht **Deutsch, Englisch und Spanisch**. Beim ersten Start fragt es nach der
Programmsprache (Oberfläche und Meldungen). Davon getrennt wählen Sie die **Sprache der Tags** – in ihr schreibt die KI
Tags und Beschreibungen, und in ihr kommen Ortsnamen, Rechtschreibprüfung und Bibliotheken. So kann man z. B. mit
englischer Oberfläche deutsch taggen ([KI & Kontext](10_KI.md), „Sprache der Tags“).

> **Auch ohne lokale KI nutzbar – eingeschränkt.** Wer (noch) kein KI-Modell auf dem Rechner hat, stellt unter
> „Technik & System“ den KI-Server auf **„ohne KI“**. Dann fällt nur das automatische Verschlagworten weg. Weiter
> funktionieren: Gesichter erkennen und benennen, Haustiere wiedererkennen, der Tag-Editor, feste Tags & Ort je Ordner,
> Ordner bereinigen, Sicherungen und die Bestandsaufnahme („Nur analysieren“). Die Gesichts- und Tiererkennung bringt
> eigene kleine Modelle mit und braucht keinen KI-Server ([KI & Kontext](10_KI.md)).

### Was es genau macht

| Schritt | Was passiert |
|---|---|
| 1 Bestandsaufnahme | Alle Fotos (JPG, PNG, WebP) im gewählten Ordner und allen Unterordnern werden eingelesen – mit vorhandenen Tags, Beschreibung, Personen, Aufnahmezeit und GPS-Position. |
| 2 KI-Analyse | Eine verkleinerte Kopie jedes Fotos geht an das KI-Modell auf Ihrem Rechner. Mitgeschickt werden die Aufnahmezeit (für die Tageszeit), die vorhandenen eigenen Tags und der Ordnername (damit die KI ergänzt statt rät). |
| 3 Bereinigen | Füllwörter fliegen raus, Begriffe werden vereinheitlicht („Hunde“ → „Hund“), Marken bekommen ihre offizielle Schreibweise, allgemeine Begriffe neben genaueren werden weggelassen („Fahrzeug“ neben „LKW“), Einzahl/Mehrzahl und Schreibweise werden an Ihre eigenen Tags angeglichen, unbekannte Wörter gemeldet. |
| 4 Ort | Hat das Foto GPS-Daten, werden Ort, Bundesland und Land ermittelt und als Tags ergänzt (optional, OpenStreetMap). Fotos ohne GPS bekommen auf Wunsch den Ort aus den festen Angaben des Ordners. |
| 5 Sichern und schreiben | Vor dem Schreiben wird der bisherige Stand des Fotos gesichert – immer, je Lauf. Dann werden Tags, Beschreibung und Ortsfelder geschrieben. Das Änderungsdatum der Datei bleibt erhalten. |
| 6 Merken und Bericht | Ein Protokoll merkt sich, welche Tags von der KI stammen und mit welchem Modell – so können sie später gezielt ersetzt werden. Am Ende entsteht ein Bericht als CSV-Datei. |
| 7 Gesichter und Tiere (optional) | Nach dem Taggen werden die Gesichter und die Haustiere der bearbeiteten Fotos gesucht. Namen kommen erst in die Fotos, wenn Sie sie unter „Gesichter zuordnen“ bzw. „Tiere zuordnen“ bestätigen und schreiben ([Gesichter & Haustiere](05_Gesichter.md)). |

### Was dabei geschützt ist

| Bleibt erhalten | Wird ergänzt oder ersetzt |
|---|---|
| Ihre eigenen Tags, auch aus anderen Fotoprogrammen (Ausnahmen rechts) | neue KI-Tags und Ortsnamen |
| Personen- und Tiernamen – geändert nur, wenn Sie es unter „Gesichter zuordnen“ bzw. „Tiere zuordnen“ bestätigen | eine Beschreibung, wo noch keine ist |
| eigene Beschreibungen | auf Wunsch: eine früher von Fotiqueta geschriebene Beschreibung |
| geschützte Tags (Schutzliste), auch beim Ersetzen | bei einem erneuten Lauf: nur die früher von der KI gesetzten Tags |
| Bildinhalt und Qualität | nur auf Ihren ausdrücklichen Wunsch auch eigene Tags: „ALLE vorhandenen Tags ersetzen“, „Unerwünschte auch aus vorhandenen Tags“, Änderungen im Tag-Editor |
| das Änderungsdatum der Datei | feste Tags je Ordner, die ein Lauf geschrieben hat: entfernt der nächste Lauf, sobald sie nicht mehr in den Angaben stehen |

---
