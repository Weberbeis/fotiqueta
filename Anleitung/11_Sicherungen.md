# Fotiqueta – Sicherungen und Rückgängig

*Teil 11 der Anleitung · Stand: Version V26.11.29 · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Sicherungen“

**Fotiqueta sichert immer.** Bevor ein Foto geändert wird, kommt sein bisheriger Stand in den Sicherungsordner –
**je Lauf** in einen eigenen Ordner, samt KI-Protokoll. Das gilt für jeden Weg, auf dem Fotiqueta schreibt: Fotos
taggen, Problemfotos neu taggen, Gesichter zuordnen, Tiere zuordnen und den Tag-Editor. Ein Abschalten gibt es nicht.

**Sicherungs-Einstellungen:** Der *Sicherungsordner* ist mit `Fotiqueta_Sicherung` in Ihrem Benutzerordner
vorbelegt (derselbe Wert wie unter „Technik & System“). Wählen Sie einen Ordner **außerhalb von OneDrive** und außerhalb
des Bilderordners. Die Sicherungen sind so groß wie die geänderten Fotos.

**Gesicherte Läufe & einzelne Fotos verwalten:**

| Ansicht | Knöpfe | Wirkung |
|---|---|---|
| **Läufe** | **Markierte Läufe rückgängig machen** | Setzt die Fotos auf den Stand **vor** dem Lauf zurück – **samt KI-Protokoll**. Mehrere Läufe werden automatisch in der richtigen Reihenfolge zurückgenommen (neuester zuerst), schon zurückgenommene übersprungen. Gesperrt, wenn ein späterer, nicht markierter Lauf dieselben Fotos geändert hat. Die Rückfrage nennt die Zahl der betroffenen Fotos, z. B. „6 Foto(s) (9 Sicherungen)“, wenn mehrere Läufe dieselben Fotos geändert haben. |
| | Markierte Läufe löschen | Sicherungen in den Papierkorb (mit Anzahl Fotos und Größe). |
| **Einzelne Fotos** | **Markierte wiederherstellen** | Kopiert die Sicherung über das Foto; die Sicherung bleibt. Sind für ein Foto mehrere Sicherungen markiert, fragt Fotiqueta: **Älteste Sicherung** (Stand vor dem ersten Lauf – meist das Original), **Neueste Sicherung** (Stand vor dem letzten Lauf) oder **Abbrechen**. Kurz gesperrte Fotos (z. B. von OneDrive) werden bis zu sechsmal neu versucht. |
| | Markierte löschen | Einzelne Sicherungen in den Papierkorb. |
| beide | Alle markieren | Markiert alle Einträge. Sind schon alle markiert, heißt der Knopf **Auswahl aufheben**. |
| | Liste aktualisieren, Sicherungsordner öffnen | |

Die Liste der Läufe zeigt **Lauf vom**, **Art**, **Bilderordner**, **Fotos**, **Größe** und **Status** („rückgängig
möglich“, „zurückgenommen am …“, grau; „unvollständig“ bei einem abgebrochenen Lauf; „N Foto(s) fehlen“, wenn Fotos
inzwischen gelöscht oder verschoben wurden). Die **Art** sagt, woher der Lauf stammt:

| Art | Entstanden durch |
|---|---|
| Fotos taggen | einen normalen Durchlauf |
| Problemfotos neu taggen | „Neu taggen“ im Fenster „Problemfotos“ |
| Gesichter zuordnen | „In Fotos schreiben“ im Fenster „Gesichter zuordnen“ |
| Tiere zuordnen | „In Fotos schreiben“ im Fenster „Tiere zuordnen“ |
| Tag-Editor | „In ausgewählte Fotos schreiben“ im Tag-Editor |

Das Zahl-Schild bei „Sicherungen“ in der Seitenleiste nennt die Läufe, die sich noch rückgängig machen lassen.

**Markieren:** Ein Klick markiert einen Eintrag oder hebt die Markierung wieder auf – so lassen sich nach
*Alle markieren* einzelne Einträge abwählen. Umschalt-Klick markiert einen Bereich, Strg+A alle.

**Sicher gegen Teilerfolge:** Lässt sich beim Zurücknehmen das KI-Protokoll nicht schreiben (z. B. weil OneDrive
die Datei gerade synchronisiert), versucht es Fotiqueta dreimal. Gelingt es nicht, meldet es einen Fehler, und der
Lauf gilt **nicht** als zurückgenommen – einfach noch einmal zurücknehmen.

Filter: **Nur Fotos aus dem gewählten Bilderordner** (Standard: aus – es werden alle Sicherungen gezeigt) und
**Anzeigen: Alle / Nur mit Foto / Nur ohne Foto (verwaist)** – verwaist heißt: das Foto wurde gelöscht, verschoben
oder umbenannt. Das „?“ daneben erklärt die Ansichten.

## Rückgängig machen

- **Ganzer Lauf:** Seite „Sicherungen“ → Ansicht **Läufe** → Lauf markieren → **Markierte Läufe rückgängig machen**.
  Fotos und KI-Protokoll werden auf den Stand vor dem Lauf gesetzt – auch nach dem Tag-Editor oder nach „Gesichter
  zuordnen“ bzw. „Tiere zuordnen“.
- **Einzelne Fotos:** Ansicht **Einzelne Fotos** → **Markierte wiederherstellen**. Hat ein Foto mehrere Sicherungen
  (aus mehreren Läufen), wählen Sie **Älteste Sicherung** (meist das Original) oder **Neueste Sicherung**. Tipp:
  *Alle markieren*, dann die Fotos anklicken, die bleiben sollen, wie sie sind.
- **Nur die KI-Tags in der Fotoverwaltung:** In digiKam z. B. den Eltern-Tag „KI-Tags“ löschen und die Metadaten
  schreiben lassen.
- **Danach in der Fotoverwaltung:** die Metadaten neu einlesen ([digiKam & andere Fotoprogramme](13_digiKam.md)).
- Nach „Lauf rückgängig“ werden die zurückgesetzten Fotos unter „Gesichter“ und „Haustiere“ beim nächsten Suchen neu
  untersucht – so passen die gespeicherten Namen wieder zur Datei.
- **Platz freigeben:** Wenn alles passt, alte Läufe mit **Markierte Läufe löschen** in den Papierkorb verschieben.

---
