# Fotiqueta – Metadaten schreiben

*Teil 08 der Anleitung · Stand: Version V26.11.28 · zurück zur [Übersicht](00_Uebersicht.md)*

## Unterreiter „Metadaten“

Unter „Fotos taggen › Metadaten“ legen Sie fest, **was** in die Fotos geschrieben wird und wie mit dem umgegangen wird,
was schon drinsteht.

| Rahmen | Einstellung | Wirkung / Empfehlung |
|---|---|---|
| Vorhandene Metadaten | Frühere KI-Tags ersetzen statt anhäufen | Bei einem neuen Lauf werden nur die früheren KI-Tags ausgetauscht; Ihre eigenen bleiben. **Empfehlung: an.** |
| | Von Fotiqueta geschriebene Beschreibungen ersetzen | Für den Wechsel auf ein besseres Modell ([KI & Kontext, Modelle, Technik](10_KI.md)). Eigene oder in digiKam geänderte Beschreibungen bleiben immer. |
| | Alte KI-Tags aus früheren CSV-Berichten erkennen | Für Fotos, die vor dem KI-Protokoll getaggt wurden. |
| | Kopierte Ordner: frühere Fotiqueta-Inhalte als KI-Inhalte behandeln | Standard: an. Trägt ein Foto den Fotiqueta-Marker, aber im Ordner gibt es kein KI-Protokoll (z. B. eine Kopie), gelten die vorhandenen Sach-Tags und eine früher geschriebene Beschreibung als frühere KI-Inhalte und werden ersetzt. Eigene Tags, die nach dem früheren Lauf dazukamen, würden dabei mit ersetzt – die Sicherung greift. Personen bleiben immer. |
| Datei, Norm & Bericht | Unveränderte Bilder nicht neu schreiben | Schont OneDrive – kein erneuter Upload. |
| | Änderungsdatum der Dateien erhalten | Sortierung nach Datum bleibt. |
| | IPTC-Werte normgerecht kürzen (XMP behält den vollen Text) | IPTC erlaubt nur begrenzte Längen. |
| | CSV-Bericht im Bilderordner speichern | `_Tagging_Auswertung_DATUM.csv`, im Vergleichsmodus `_Tagging_Vergleich_DATUM.csv` ([Ergebnisse prüfen und Fehlerbehebung](14_Hilfe.md)). |
| Alle vorhandenen Tags ersetzen | **ALLE vorhandenen Tags ersetzen (auch eigene und aus digiKam)** | Standard: aus. **Vorsicht:** Alle Sach-Tags eines Fotos werden durch die neuen KI-Tags ersetzt – auch selbst vergebene und die digiKam-/Lightroom-Hierarchie. Es bleiben nur **Personen**, **Ortstags** (Ort, Bundesland, Land, Zweig „Orte/…“) und **geschützte Tags** (Schutzliste); feste Tags je Ordner kommen wieder hinein. Nur mit Sicherungsordner – siehe unten. |
| digiKam | KI-Tags auch in die digiKam-TagsList eintragen | Nur bei Fotos, die schon eine digiKam-TagsList haben. |
| | Eltern-Tag | KI-Tags erscheinen in digiKam darunter, z. B. „KI-Tags/Hund“ – leicht zu finden und gesammelt zu löschen. |
| | Vorhandene digiKam-Hierarchie nutzen | Statt „KI-Tags/Hund“ ein vorhandener Pfad wie „Tiere/Hund“. |

Personen bearbeiten Sie unter „Gesichter“; nach dem Schreiben in digiKam „Metadaten aus Dateien neu einlesen“
([digiKam](13_digiKam.md)).

### Was geschrieben wird

| Inhalt | Felder |
|---|---|
| Tags | XMP `dc:Subject`, IPTC `Keywords`; je nach Foto und Einstellung auch digiKam `TagsList` (mit Eltern-Tag) und Lightroom `HierarchicalSubject` |
| Beschreibung | XMP `dc:Description`, IPTC `Caption-Abstract` – nur, wo noch keine eigene Beschreibung steht |
| Ort | XMP/IPTC Ort, Bundesland, Land samt Ortstags (die GPS-Koordinaten selbst ändert Fotiqueta nie) |
| Marker | „ExifTool (Fotiqueta)“ in der Bearbeitungshistorie (XMP) – daran erkennt Fotiqueta später seine eigenen Fotos; er wird nur einmal gesetzt |

## Alle Tags ersetzen

Gedacht für Sammlungen, deren alte Tags (auch aus digiKam) nicht mehr stimmen. So gehen Sie am besten vor:

1. Tags, die die KI nicht sehen kann (Anlass wie „Firmenfeier“, „Dienstreise“, Vereine), vorher in die
   **Schutzliste** eintragen ([Schlagwörter und Bibliotheken](09_Schlagwoerter.md)) – sonst fallen sie weg.
2. Eine **Kopie** eines kleinen Ordners wählen und das Häkchen einschalten.
3. Im **Vergleichsmodus** laufen lassen – der Bericht zeigt, was wegfiele und was neu käme. Die Fotos bleiben dabei
   unverändert.
4. Unter „Durchlauf“ **„Schon mit diesem KI-Modell getaggte Bilder überspringen“** und **„Alle bereits getaggten
   Bilder überspringen“** ausschalten – sonst werden schon getaggte Fotos gar nicht bearbeitet.
5. Dann den **normalen Durchlauf** starten. Ohne **Sicherungsordner** ist das Häkchen ausgegraut und der Lauf startet
   nicht – nur so lässt sich der ganze Lauf unter „Sicherungen“ zurücknehmen. Die Start-Rückfrage nennt das Häkchen
   ausdrücklich.
6. In digiKam danach **„Metadaten aus Dateien neu einlesen“** – sonst zeigt digiKam weiter die alten Tags aus seiner
   Datenbank.

Solange das Häkchen an ist, gehen die vorhandenen Tags **nicht** als Kontext an die KI (sonst würde sie die falschen
wiederholen). Auch Tags, die Sie vorher im Tag-Editor gesetzt haben, fallen weg – außer Schutzliste und feste Tags je
Ordner. Beschreibungen ersetzt es nicht – dafür gilt das Häkchen „Von Fotiqueta geschriebene Beschreibungen ersetzen“.
Passt das Ergebnis nicht, lässt sich der Lauf unter „Sicherungen“ rückgängig machen.

---
