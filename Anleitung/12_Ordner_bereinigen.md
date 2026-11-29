# Fotiqueta – Ordner bereinigen

*Teil 12 der Anleitung · Stand: Version V26.11.29 · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Ordner bereinigen“

Am besten **vor** dem ersten Taggen und vor der Gesichter- und Tiersuche: erst die Namen aufräumen, dann ansehen, was übrig
bleibt, zuletzt die Ordnerstruktur bauen. Jeder Schritt erstellt erst einen **Plan** (verändert nichts) und führt ihn
dann nach einer Rückfrage aus; alles lässt sich rückgängig machen. Beim ersten Start und vor dem Taggen eines neuen
Ordners mit unsauberen Namen erinnert Fotiqueta daran. Haben Fotos schon Gesichter- oder Tier-Daten, warnt es
vor dem Umbenennen. Die Seite hat unten ein eigenes Protokoll; die „?“ an den Schritten erklären sie kurz.

> **Tipp:** Beim ersten Mal an einer **Kopie** des Ordners ausprobieren.

### Schritt 1 – Dateinamen bereinigen

Räumt die Namen von **Bild- und Videodateien** auf – im Bilderordner samt Unterordnern (JPG, PNG, HEIC, WebP, TIFF,
RAW-Formate wie DNG/CR2/CR3/NEF/ARW, Videos wie MP4, MOV, AVI, MKV, MPG, VOB, TS, FLV, WebM u. a.). **Ordnernamen,
andere Dateien (PDF, Dokumente …) und die Dateiendung bleiben unverändert** – `.JPG` bleibt `.JPG`.

| Regel | Beispiel |
|---|---|
| Zähler „(Zahl)“ werden entfernt – auch mehrfach. Nur Klammern mit reinen Ziffern. | `IMG_1234 (1) (1).jpg` → `IMG_1234.jpg` |
| Klammern mit Text bleiben | `Foto (Kopie).jpg` → `Foto_(Kopie).jpg` |
| Leerzeichen (auch mehrere) werden zu einem „_“ | `Urlaub   001.JPG` → `Urlaub_001.JPG` |
| Leerzeichen um einen Bindestrich fallen weg | `Foto - Kopie.jpg` → `Foto-Kopie.jpg` |
| Doppelte „_“ werden zu einem, „_“ am Anfang und Ende entfallen | `IMG__0815.jpg` → `IMG_0815.jpg` |
| Ziffern, Datum und Uhrzeit bleiben | `IMG_20200218_170855 1.jpg` → `IMG_20200218_170855_1.jpg` |
| Gibt es den Namen schon, wird hochgezählt – **nie überschrieben** | `Foto (1).jpg` → `Foto_1.jpg`, ist der belegt → `Foto_2.jpg` |
| Sync-Konfliktkopien `(# … #)` werden nicht umbenannt, nur aufgelistet | mit Vergleich: identisch = löschbar, abweichend = von Hand prüfen, Original fehlt |

**Sonderzeichen:** Außer Leerzeichen und den Zählern bleibt alles, wie es ist – Umlaute, ß, Akzente, `&`, `,`,
`'`, `+`, `-`, `.`, `!` und Klammern mit Text. Beispiel: `Grüße aus Wörthersee.jpg` → `Grüße_aus_Wörthersee.jpg`.
Für Windows, OneDrive und Fotoverwaltungen ist das kein Problem.

Zwei Häkchen erweitern Schritt 1:

| Häkchen | Wirkung |
|---|---|
| **Reine Kameranamen nach Aufnahmedatum** | `IMG_4201.jpg` → `IMG_20230319_075421.jpg` (wie bei Android-Fotos). Nur Namen, die **ganz** aus einer Kameranummer bestehen (`IMG_1234`, `DSC_1234`, `DSCF1234`, `P1010001` …) – eigene Namen wie `Urlaub_Kreta_12` bleiben. Nur Einzelfotos (JPG, JPEG, HEIC); **Serienbilder** (mehrere Fotos in derselben Sekunde) und **Live-Fotos** (Video gleichen Namens daneben) bleiben, ebenso Fotos ohne Aufnahmedatum. Eine **Kopie** folgt ihrem Original: `DSC08425 - Kopie.jpg` wird zu `IMG_…_Kopie.jpg`. |
| **Videos in einen Unterordner „Videos“ neben ihren Fotos verschieben** | `Urlaub\clip.mp4` → `Urlaub\Videos\clip.mp4`. Videos, die schon in einem Ordner „Videos“ liegen, und Videos von Live-Fotos bleiben stehen. Plan, Rückfrage und Ergebnis nennen das Verschieben ausdrücklich. |

**Neue CSV-Berichte** beginnen mit „_“ (`_Tagging_Auswertung_…`, `_Tagging_Vergleich_…`,
`_Modellvergleich_Uebersicht.csv`) und stehen im Explorer bei Sortierung nach Name vor den Fotos. Ältere Berichte ohne
„_“ benennt Schritt 1 mit um, solange unten **„Alte CSV-Berichte mit „_“ vorne benennen“** angehakt ist (Standard).

Knöpfe: **Plan erstellen** (verändert nichts, meldet die Anzahl), **Plan öffnen** (CSV mit altem und neuem Namen, Grund
und – wenn ein Name schon vergeben war – ob beide Dateien **bytegleich** sind), **Plan ausführen** (mit Rückfrage).
Das KI-Protokoll und die Liste der Problemfotos werden automatisch auf die neuen Namen umgestellt (vorher gesichert) –
auch die in Oberordnern, wenn Sie früher über einen höheren Ordner getaggt haben und jetzt nur einen Unterordner
bereinigen. Umbenennungen, deren Ziel gerade erst frei wird (z. B. `IMG_0001 (1).jpg` → `IMG_0001.jpg`, während
`IMG_0001.jpg` nach Datum umbenannt wird), gelingen unabhängig von der Reihenfolge.

### Schritt 2 – Übrig gebliebene ansehen

Nach „Plan erstellen“ (Schritt 1) bzw. „Struktur-Plan erstellen“ (Schritt 3) zeigt Schritt 2, was **nicht**
automatisch umbenannt oder einsortiert wird und warum: **Serienbilder**, **Live-Fotos**, **Fotos ohne
Aufnahmedatum** (auch ein unmögliches Datum wie Monat oder Tag „00“ von Kameras mit falscher Uhr), Kopien, deren
Original bleibt. **Liste öffnen** öffnet sie als CSV – zum Nachbearbeiten von Hand.

### Schritt 3 – Ordnerstruktur bauen

Sortiert **lose** Fotos und Videos direkt im Bilderordner nach `JJJJ\MM` – in den Monat ihrer Aufnahme. Ordner mit
eigenem Namen (z. B. „2016-06-18 Ausflug“) und ihr Inhalt bleiben unverändert. Ohne Aufnahmedatum bleibt die Datei
liegen (das Dateidatum wird bewusst nicht genommen) und steht in der Liste von Schritt 2. Schon richtig einsortierte
Fotos werden nicht angefasst.

| Videos | Wirkung |
|---|---|
| **beim Monat (JJJJ\MM\Videos)** (Vorgabe) | Das Video kommt zu den Fotos seines Monats, in deren Unterordner „Videos“. |
| **nicht anfassen** | Videos bleiben liegen. |

Das Video eines **Live-Fotos** bleibt in beiden Fällen immer beim Foto (gleicher Ordner, gleicher Name).

Knöpfe: **Struktur-Plan erstellen** (verändert nichts), **Ordnerstruktur bauen** (mit Rückfrage).

### Rückgängig & Aufräumen

**Letzte Umbenennung rückgängig** nimmt die letzte Ausführung von Schritt 1 oder Schritt 3 zurück, samt verschobener
Videos; leer gewordene Ordner werden entfernt. Ist ein alter Name inzwischen von einer anderen Datei belegt, bleibt
das Foto beim neuen Namen – samt seinem Eintrag im KI-Protokoll, damit die Tags nie einer fremden Datei zugeordnet
werden. Nach dem Freimachen des Namens einfach erneut drücken.

**Protokollordner öffnen** zeigt im Explorer den Ordner dieses Bilderordners mit Plan, `Konfliktkopien.csv` und allen
Rückgängig-Protokollen, auch älterer Umbenennungen; er liegt unter
`%APPDATA%\Fotiqueta\Dateinamen_Protokolle\<Ordnername>_<Kennung>`.

**Alte Berichte aufräumen …:** Nach mehreren Läufen oder Modellvergleichen sammeln sich viele CSV-Berichte im
Bilderordner. Der Knopf sucht im Bilderordner und allen Unterordnern und zeigt erst einen Plan mit Grund im
Protokoll; nach der Rückfrage mit Anzahl kommen die Dateien in den **Windows-Papierkorb** (wiederherstellbar).

| Datei | Was passiert |
|---|---|
| Neuester Auswertungsbericht je Ordner | bleibt |
| Ältere Auswertungsberichte, Vergleichs-CSVs (`_Tagging_Vergleich_…`), gesperrt gespeicherte Kopien der Vergleichsübersicht | werden vorgeschlagen |
| Vergleichsübersicht (`_Modellvergleich_Uebersicht.csv`), KI-Protokoll, Problemfotos, feste Tags & Ort je Ordner, andere CSV-Dateien | bleiben immer |

**Schutz:** Ältere Auswertungen in Ordnern ohne KI-Protokoll bleiben, solange sie KI-Tags eines noch vorhandenen Fotos
enthalten, die sonst nirgends vermerkt sind – daraus erkennt Fotiqueta frühere KI-Tags. Bei einem offenen Journal
(unterbrochener Lauf) bleiben alle älteren Auswertungen. Die Dateien in `%APPDATA%\Fotiqueta` (Einstellungen,
Bibliotheken, Rückgängig-Protokolle) werden nie angefasst.

---
