# Fotiqueta – Metadaten schreiben

*Teil 08 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Unterreiter „Metadaten“

Unter „Fotos taggen › Metadaten“ legen Sie fest, **was** in die Fotos geschrieben wird und wie mit dem umgegangen wird,
was schon drinsteht.

| Rahmen | Einstellung | Wirkung / Empfehlung |
|---|---|---|
| Vorhandene Metadaten | Frühere KI-Tags ersetzen statt anhäufen | Bei einem neuen Lauf werden nur die früheren KI-Tags ausgetauscht; Ihre eigenen bleiben. **Empfehlung: an.** |
| | Von Fotiqueta geschriebene Beschreibungen ersetzen | Für den Wechsel auf ein besseres Modell ([KI & Kontext, Modelle, Technik](10_KI.md)). Eigene oder in einem anderen Programm geänderte Beschreibungen bleiben immer. |
| | Alte KI-Tags aus früheren CSV-Berichten erkennen | Für Fotos, die vor dem KI-Protokoll getaggt wurden. |
| | Kopierte Ordner: frühere Fotiqueta-Inhalte als KI-Inhalte behandeln | Standard: an. Trägt ein Foto den Fotiqueta-Marker, aber im Ordner gibt es kein KI-Protokoll (z. B. eine Kopie), gelten die vorhandenen Sach-Tags und eine früher geschriebene Beschreibung als frühere KI-Inhalte und werden ersetzt. Eigene Tags, die nach dem früheren Lauf dazukamen, würden dabei mit ersetzt – die Sicherung greift. Personen bleiben immer. |
| Datei, Norm & Bericht | IPTC-Werte normgerecht kürzen (XMP behält den vollen Text) | IPTC erlaubt nur begrenzte Längen. |
| | CSV-Bericht im Bilderordner speichern | `_Tagging_Auswertung_DATUM.csv`, im Vergleichsmodus `_Tagging_Vergleich_DATUM.csv` ([Ergebnisse prüfen und Fehlerbehebung](14_Hilfe.md)). |
| Alle vorhandenen Tags ersetzen | **ALLE vorhandenen Tags ersetzen (auch eigene)** | Standard: aus. **Vorsicht:** Alle Sach-Tags eines Fotos werden durch die neuen KI-Tags ersetzt – auch selbst vergebene und die Tag-Hierarchie (TagsList, Lightroom). Es bleiben nur **Personen**, **Tiernamen** („Haustiere/…“), **Ortstags** (Ort, Bundesland, Land, Zweig „Orte/…“) und **geschützte Tags** (Schutzliste); feste Tags je Ordner kommen wieder hinein. Nur mit Sicherungsordner – siehe unten. |
| Tag-Hierarchie | KI-Tags auch in die Tag-Hierarchie eintragen | Die Hierarchie-Felder TagsList (liest z. B. digiKam) und HierarchicalSubject (liest z. B. Lightroom). Nur bei Fotos, die schon eine Tag-Hierarchie haben. |
| | Eltern-Tag | KI-Tags erscheinen in der Hierarchie darunter, z. B. „KI-Tags/Hund“ – leicht zu finden und gesammelt zu löschen. |
| | Vorhandene Tag-Hierarchie nutzen | Statt „KI-Tags/Hund“ ein vorhandener Pfad wie „Tiere/Hund“. |

Aufnahmedatum und Änderungsdatum der Dateien bleiben **immer** unverändert, und Fotos, an denen sich nichts ändert,
werden nie neu geschrieben (schont NAS und Cloud-Speicher) – dafür gibt es keine Einstellung.

**Einzige Ausnahme – Nextcloud:** Der Nextcloud-Client lädt eine geänderte Datei nur hoch, wenn sich ihre Größe oder ihr
Änderungsdatum geändert hat. Bleibt ein Foto nach dem Schreiben gleich groß (z. B. ein Tag gegen einen gleich langen
getauscht), verschiebt Fotiqueta in Ordnern, die der Nextcloud-Client synchronisiert, das Änderungsdatum deshalb um
**eine Sekunde** – abwechselnd vor und zurück, es bleibt also immer beim ursprünglichen Datum. Das Aufnahmedatum im
Foto ändert sich nie.

Personen bearbeiten Sie unter „Gesichter“; nach dem Schreiben in Ihrer Fotoverwaltung die Metadaten neu einlesen
([Ihre Fotoverwaltung](13_digiKam.md)).

### Was geschrieben wird

| Inhalt | Felder |
|---|---|
| Tags | XMP `dc:Subject`, IPTC `Keywords`; je nach Foto und Einstellung auch die Hierarchie-Felder `TagsList` (digiKam, mit Eltern-Tag) und `HierarchicalSubject` (Lightroom) |
| Beschreibung | XMP `dc:Description`, IPTC `Caption-Abstract` – nur, wo noch keine eigene Beschreibung steht |
| Ort | XMP/IPTC Ort, Bundesland, Land samt Ortstags (die GPS-Koordinaten selbst ändert Fotiqueta nie) |
| Marker | „ExifTool (Fotiqueta)“ in der Bearbeitungshistorie (XMP) – daran erkennt Fotiqueta später seine eigenen Fotos; er wird nur einmal gesetzt |

## Alle Tags ersetzen

Gedacht für Sammlungen, deren alte Tags (auch aus anderen Programmen) nicht mehr stimmen. So gehen Sie am besten vor:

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
6. In Ihrer Fotoverwaltung danach die **Metadaten neu einlesen** (digiKam: „Metadaten aus Dateien neu einlesen“) –
   sonst zeigt sie weiter die alten Tags aus ihrer Datenbank.

Solange das Häkchen an ist, gehen die vorhandenen Tags **nicht** als Kontext an die KI (sonst würde sie die falschen
wiederholen). Auch Tags, die Sie vorher im Tag-Editor gesetzt haben, fallen weg – außer Schutzliste und feste Tags je
Ordner. Beschreibungen ersetzt es nicht – dafür gilt das Häkchen „Von Fotiqueta geschriebene Beschreibungen ersetzen“.
Passt das Ergebnis nicht, lässt sich der Lauf unter „Sicherungen“ rückgängig machen.

---
