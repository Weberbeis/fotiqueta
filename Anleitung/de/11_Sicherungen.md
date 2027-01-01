# Fotiqueta – Sicherungen und Rückgängig

*Teil 11 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Sicherungen“

**Fotiqueta sichert immer.** Bevor ein Foto geändert wird, kommt sein bisheriger Stand in den Sicherungsordner –
**je Lauf** in einen eigenen Ordner, samt KI-Protokoll. Das gilt für jeden Weg, auf dem Fotiqueta schreibt: Fotos
taggen, Problemfotos neu taggen, Gesichter zuordnen, Tiere zuordnen, Ordner-Angaben und den Tag-Editor. Ein Abschalten
gibt es nicht.

**Sicherungs-Einstellungen:** Der *Sicherungsordner* ist mit `Fotiqueta_Sicherung` in Ihrem Benutzerordner
vorbelegt (derselbe Wert wie unter „Technik & System“). Am besten legen Sie ihn auf ein **anderes Laufwerk** mit viel freiem Platz: Die
Sicherungen sind so groß wie die geänderten Fotos. Er muss außerhalb des Bilderordners liegen und gehört nicht in einen
synchronisierten Ordner (Nextcloud, OneDrive …), sonst werden die Sicherungen mit hochgeladen.

**Reicht der Platz?** Vor einem schreibenden Lauf vergleicht Fotiqueta die Größe der Fotos mit dem freien Platz im
Sicherungsordner. Reicht er nicht, kommt die Meldung „Zu wenig Platz für die Sicherung“: **Anderen Sicherungsordner wählen
…**, **Trotzdem weiter** oder **Abbrechen**. Wird es während des Laufs knapp (weniger als 2 GB frei), hört Fotiqueta von
selbst auf – schon geschriebene Fotos bleiben gültig, die übrigen unverändert. Das gilt auch für Tag-Editor,
Ordner-Angaben, Gesichter und Tiere.

**Wie viel Platz ist belegt?** Die Zeile unter der Liste nennt den Platz der angezeigten Sicherungen und den freien Platz auf
dem Laufwerk, z. B. „4 Läufe: 2,7 GB belegt, 310,0 GB frei auf dem Laufwerk“.

**Anderer Sicherungsordner:** Schon vorhandene Sicherungen ziehen nicht mit um. Sie bleiben im alten Ordner und erscheinen
wieder, sobald Sie ihn erneut einstellen.

**Gesicherte Läufe & einzelne Fotos verwalten:**

| Ansicht | Knöpfe | Wirkung |
|---|---|---|
| **Läufe** | **Markierte Läufe rückgängig machen** | Setzt die Fotos auf den Stand **vor** dem Lauf zurück – **samt KI-Protokoll**. Mehrere Läufe werden automatisch in der richtigen Reihenfolge zurückgenommen (neuester zuerst), schon zurückgenommene übersprungen. Gesperrt, wenn ein späterer, nicht markierter Lauf dieselben Fotos geändert hat. Die Rückfrage nennt die Zahl der betroffenen Fotos, z. B. „6 Fotos (9 Sicherungen)“, wenn mehrere Läufe dieselben Fotos geändert haben, und je Lauf Zeit und Art. |
| | Markierte Läufe löschen | Sicherungen in den Papierkorb (mit Anzahl Fotos und Größe). |
| **Einzelne Fotos** | **Markierte wiederherstellen** | Kopiert die Sicherung über das Foto; die Sicherung bleibt. Sind für ein Foto mehrere Sicherungen markiert, fragt Fotiqueta: **Älteste Sicherung** (Stand vor dem ersten Lauf – meist das Original), **Neueste Sicherung** (Stand vor dem letzten Lauf) oder **Abbrechen**. Kurz gesperrte Fotos (z. B. von OneDrive) werden bis zu sechsmal neu versucht. |
| | Markierte löschen | Einzelne Sicherungen in den Papierkorb. Der Lauf lässt sich danach trotzdem zurücknehmen: Fotos ohne Sicherung bleiben, wie sie sind, und werden gemeldet. |
| beide | Alle markieren | Markiert alle Einträge. Sind schon alle markiert, heißt der Knopf **Auswahl aufheben**. |
| | Liste aktualisieren, Sicherungsordner öffnen | |

Die Liste der Läufe zeigt **Lauf vom**, **Art**, **Bilderordner**, **Fotos**, **Größe** und **Status** („rückgängig
möglich“, „zurückgenommen am …“, grau; „unvollständig“ bei einem abgebrochenen Lauf; „N Fotos fehlen“, wenn Fotos
inzwischen gelöscht oder verschoben wurden). Die **Art** sagt, woher der Lauf stammt:

| Art | Entstanden durch |
|---|---|
| Fotos taggen | einen normalen Durchlauf |
| Problemfotos neu taggen | „Neu taggen“ im Fenster „Problemfotos“ |
| Gesichter zuordnen | „In Fotos schreiben“ im Fenster „Gesichter zuordnen“ |
| Tiere zuordnen | „In Fotos schreiben“ im Fenster „Tiere zuordnen“ |
| Tag-Editor | „In ausgewählte Fotos schreiben“ im Tag-Editor |
| Ordner-Angaben | „In die Fotos schreiben …“ im Fenster „Ordner-Angaben“ |
| Fotiqueta Albums | das eigenständige Programm [Fotiqueta Albums](17_Alben.md), wenn es denselben Sicherungsordner nutzt. Hat es dabei ein Album umbenannt – auch in Nextcloud oder in den Ordner-Angaben –, nimmt nur Fotiqueta Albums den Lauf ganz zurück. Fotiqueta lehnt ihn dann mit einem Hinweis ab; einzelne Fotos daraus lassen sich weiter wiederherstellen, Nextcloud und die Ordner-Angaben behalten dabei aber den neuen Namen. |

Die graue Zahl bei „Sicherungen“ in der Seitenleiste nennt die Läufe, die sich noch rückgängig machen lassen – sie ist
keine offene Aufgabe. Öffnen Sie die Seite, während etwas läuft, steht in der leeren Liste „Die Liste wird nach der
laufenden Aufgabe eingelesen.“; danach füllt sie sich von selbst.

**Markieren:** Ein Klick markiert einen Eintrag oder hebt die Markierung wieder auf – so lassen sich nach
*Alle markieren* einzelne Einträge abwählen. Umschalt-Klick markiert einen Bereich, Strg+A alle.

**Sicher gegen Teilerfolge:** Lässt sich beim Zurücknehmen das KI-Protokoll nicht schreiben (z. B. weil ein
Sync-Programm die Datei gerade synchronisiert), versucht es Fotiqueta dreimal. Gelingt es nicht, meldet es einen Fehler, und der
Lauf gilt **nicht** als zurückgenommen – einfach noch einmal zurücknehmen. Dasselbe gilt, wenn die Angaben eines Laufs gerade gesperrt sind: Fotiqueta meldet es
und ändert nichts, auch nicht an älteren Läufen.

Filter: **Nur Fotos aus dem gewählten Bilderordner** (Standard: aus – es werden alle Sicherungen gezeigt) und
**Anzeigen: Alle / Nur mit Foto / Nur ohne Foto (verwaist)** – verwaist heißt: das Foto wurde gelöscht, verschoben
oder umbenannt. Das „?“ daneben erklärt die Ansichten.

## Rückgängig machen

- **Ganzer Lauf:** Seite „Sicherungen“ → Ansicht **Läufe** → Lauf markieren → **Markierte Läufe rückgängig machen**.
  Fotos und KI-Protokoll werden auf den Stand vor dem Lauf gesetzt – auch nach dem Tag-Editor oder nach „Gesichter
  zuordnen“ bzw. „Tiere zuordnen“. Gespeicherte Ordner-Angaben bleiben dabei stehen: Die Meldung nennt sie, denn der
  nächste Lauf schreibt sie wieder in die Fotos. Fehlen sie jetzt in den Fotos, erinnert in der Seitenleiste ein gelbes
  **!** daran.
- **Einzelne Fotos:** Ansicht **Einzelne Fotos** → **Markierte wiederherstellen**. Hat ein Foto mehrere Sicherungen
  (aus mehreren Läufen), wählen Sie **Älteste Sicherung** (meist das Original) oder **Neueste Sicherung**. Tipp:
  *Alle markieren*, dann die Fotos anklicken, die bleiben sollen, wie sie sind.
- **Nur die KI-Tags in der Fotoverwaltung:** In digiKam z. B. den Eltern-Tag „KI-Tags“ löschen und die Metadaten
  schreiben lassen.
- **Danach in der Fotoverwaltung:** die Metadaten neu einlesen ([Ihre Fotoverwaltung](13_digiKam.md)).
- Nach „Lauf rückgängig“ werden die zurückgesetzten Fotos unter „Gesichter“ und „Haustiere“ beim nächsten Suchen neu
  untersucht – so passen die gespeicherten Namen wieder zur Datei.
- **Platz freigeben:** Wenn alles passt, alte Läufe mit **Markierte Läufe löschen** in den Papierkorb verschieben.

---
