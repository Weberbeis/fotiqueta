# Fotiqueta – Ordner bereinigen

*Teil 12 der Anleitung · Stand: Version V26.12.08 · zurück zur [Übersicht](00_Uebersicht.md)*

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
| Sync-Konfliktkopien werden nicht umbenannt, nur aufgelistet – zum Klären im Fenster „Nacharbeiten“ (Schritt 2) | `Foto (# Name clash … #).jpg`, `Foto (conflicted copy 2026-01-13 …).jpg`, `Foto.sync-conflict-…jpg` |

**Sonderzeichen:** Außer Leerzeichen und den Zählern bleibt alles, wie es ist – Umlaute, ß, Akzente, `&`, `,`,
`'`, `+`, `-`, `.`, `!` und Klammern mit Text. Beispiel: `Grüße aus Musterdorf.jpg` → `Grüße_aus_Musterdorf.jpg`.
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
automatisch umbenannt oder einsortiert wird: **Sync-Konfliktkopien**, **Serienbilder**, **Live-Fotos**, **Fotos ohne
Aufnahmedatum** (auch ein unmögliches Datum wie Monat oder Tag „00“ von Kameras mit falscher Uhr) und Kopien, deren
Original bleibt. Das orange Schild nennt, wie viele es je Art sind – gezählt werden nur Dateien, die es noch gibt und
die Sie nicht abgehakt haben; ist alles erledigt, wird es grün.

**Nacharbeiten …** (oder ein Klick auf das Schild) öffnet das gleichnamige Fenster – damit erledigen Sie alles mit
einem Klick, ohne Liste und Explorer. **Liste öffnen** zeigt die übrig gebliebenen Fotos weiterhin als CSV.

### Fenster „Nacharbeiten“

Links stehen die Dateien nach **Art** gruppiert, darunter die **Ordner als Baum** (Ebenen mit nur einem Unterordner
werden zusammengefasst, z. B. `2026\12`); oben lassen sie sich nach Art filtern. Konfliktkopien
erscheinen kurz als „Originalname · Namenskonflikt am 13.01.2026“. Ein Klick auf eine Datei zeigt rechts die
**Vorschau** – bei Konfliktkopien Kopie und Original nebeneinander – und darunter den **Befund**:

- **Warum steht das hier?** – in Klartext, z. B. dass beim Synchronisieren ein Foto gleichen Namens dazukam und das
  Sync-Programm die zweite Fassung mit dem Zusatz daneben gelegt hat. Der Zusatz steht unter dem Bild.
- **Ergebnis des Vergleichs** als Schild in Ampelfarben – 🟢 gleich, 🟡 nur teilweise gleich, 🔴 verschieden bzw.
  Original fehlt – mit einer **Empfehlung** (blau hinterlegt):

| Befund | Bedeutung | Empfehlung |
|---|---|---|
| identisch | Byte für Byte gleich | Kopie löschen |
| inhaltlich gleich | Bild, Tags und alle Angaben gleich – verschieden sind nur interne Kennungen, die Sync-Programme und Apps beim Speichern neu setzen | Kopie löschen |
| Bild gleich, Tags oder Angaben verschieden | dasselbe Foto, aber andere Tags oder Beschreibung | die Fassung mit den richtigen Tags behalten |
| Bild verschieden | andere Bildgröße oder andere Bildpunkte (bearbeitet?) | beide groß ansehen (Doppelklick), im Zweifel beide behalten |

- **Prüfliste:** Bildinhalt, Bildgröße, Dateigröße, Aufnahmedatum, Tags, Beschreibung, Ort, Personen und Bewertung,
  je mit ✓ gleich, ✗ verschieden oder „in beiden nicht vorhanden“. Bei Unterschieden stehen die Werte darunter – bei
  Tags, welche **nur in der Kopie** und welche **nur im Original** stehen.

Knöpfe bei einer Konfliktkopie:

| Knopf | Was passiert |
|---|---|
| **Kopie löschen** | die Konfliktkopie kommt in den Windows-Papierkorb, das Original bleibt |
| **Kopie statt Original behalten** | das Original kommt in den Papierkorb, die Kopie bekommt seinen Namen |
| **Beide behalten** | die Kopie bekommt einen eigenen Namen (`IMG_…_1.jpg`) |

Erkannt werden die Konfliktkopien der gängigen Sync-Programme: Zusatz `(# Name clash … #)` und `(# Edit conflict … #)`,
**Nextcloud** `(conflicted copy …)`, **Dropbox** `(… conflicted copy …)` bzw. `(Konfliktkopie …)` und **Syncthing**
`.sync-conflict-…`. Die Kopien von OneDrive (Name des Computers angehängt, z. B. `Foto-PC.jpg`) sind nicht sicher von
normalen Namen zu unterscheiden und werden deshalb nicht erkannt.

### Serienbilder und übrige Fotos

Bei **Serienbildern** stehen die Fotos derselben Sekunde nebeneinander. Fotiqueta vergleicht sie: Sind sie inhaltlich
gleich, steht dort rot „Doppelt“ – dann eines in den Papierkorb; sonst gelb „Serienbild – verschiedene Aufnahmen“. Sonst schlägt **Trotzdem nach Datum umbenennen** die
neuen Namen vor (`IMG_20250614_152016.JPG`, `IMG_20250614_152016_1.JPG`; Reihenfolge nach Sekundenbruchteil, sonst
nach Dateiname). Fotos **ohne Aufnahmedatum** lassen sich mit **Umbenennen …** von Hand umbenennen. **Live-Fotos**
bleiben bewusst, wie sie sind – meist genügt Abhaken.

Für alle Arten gibt es **Öffnen** (auch Doppelklick auf ein Bild), **Im Explorer zeigen**, **In den Papierkorb**
(Taste Entf) und **Als geprüft abhaken** (Leertaste) – abgehakte Dateien verschwinden aus der Liste und aus der Zahl
auf der Seite; „Abgehakte wieder einblenden“ zeigt sie grau. Ein Klick auf einen **Ordner** zeigt eine Übersicht mit
„Ordner im Explorer öffnen“. Wird das Fenster kleiner gezogen, schrumpfen Liste und Vorschauen
gemeinsam; schmaler als die Knopfleiste lässt es sich nicht ziehen.

Liegt ein Foto in einem **Datumsordner**, passt sein Aufnahmedatum aber nicht dazu (Art „Aufnahmedatum passt nicht zum
Ordner“, Schritt 3), nennt das Fenster das Datum – legen Sie das Foto von Hand in den passenden Ordner oder haken Sie es
ab, wenn es so richtig ist.

**Rückgängig:** Gelöschtes holen Sie aus dem **Windows-Papierkorb** zurück. Umbenennungen nimmt **Letzte Änderung
rückgängig** (unten auf der Seite) zurück – jede Aktion einzeln, die neueste zuerst; KI-Protokoll und Problemfotos
werden dabei wie beim Umbenennen umgestellt. Bei „Kopie statt Original behalten“ sind es zwei Schritte: Umbenennung
zurücknehmen und das Original aus dem Papierkorb wiederherstellen. Während ein Vorgang läuft, ändert das Fenster
nichts.

### Schritt 3 – Ordnerstruktur bauen

Sortiert **lose** Fotos und Videos direkt im Bilderordner nach ihrem Aufnahmedatum in Datumsordner. Die Auswahl
**Ordner:** legt die Tiefe fest:

| Ordner | Beispiel |
|---|---|
| **JJJJ** | ein Ordner je Jahr: `2024` |
| **JJJJ\MM** (Vorgabe) | Jahr, darin ein Ordner je Monat: `2024\07` |
| **JJJJ\MM\TT** | Jahr und Monat, darin ein Ordner je Tag: `2024\07\15` |

Die Auswahl wird nicht gespeichert – nach einem Neustart steht sie wieder auf JJJJ\MM. Ordner mit eigenem Namen
(z. B. „2016-06-18 Ausflug“) und ihr Inhalt bleiben unverändert. Ohne Aufnahmedatum bleibt die Datei liegen (das
Dateidatum wird bewusst nicht genommen) und steht in der Liste von Schritt 2. Schon richtig einsortierte Fotos werden
nicht angefasst.

| Videos | Wirkung |
|---|---|
| **bei den Fotos (…\Videos)** (Vorgabe) | Das Video kommt in den Unterordner „Videos“ seines Datumsordners, neben die Fotos. |
| **nicht anfassen** | Videos bleiben liegen. |

Das Video eines **Live-Fotos** bleibt in beiden Fällen immer beim Foto (gleicher Ordner, gleicher Name).

**Tiefe später wechseln:** Eine schon gebaute Struktur lässt sich umbauen, z. B. von `JJJJ\MM` nach `JJJJ\MM\TT`
oder zurück. Dazu ordnet Schritt 3 auch vorhandene **Datumsordner** um (`JJJJ` direkt im Bilderordner, darin `MM`,
darin `TT`, jeweils mit „Videos“) – aber nur, wenn ihr Name zu den Fotos darin passt: Mindestens 80 % der Fotos und
Videos mit Aufnahmedatum müssen zum Ordnernamen gehören. Ein Ordner „2020“ voller eingescannter Fotos von 2015 bleibt
deshalb stehen, ebenso ein „08“ direkt im Bilderordner; die Ausgabe nennt solche Ordner. Einzelne Fotos mit anderem
Datum in einem passenden Ordner bleiben liegen und erscheinen in Schritt 2. Ein Datumsordner, für den es
**[feste Tags & Ort](04_Fotos_taggen.md)** gibt, bleibt immer stehen – diese Angaben gelten nur für ihn.

Die Rückfrage nennt, wie viele Dateien aus vorhandenen Datumsordnern umgeordnet werden. Leer gewordene Datumsordner
werden entfernt (auch wenn OneDrive sie schreibgeschützt markiert hat); Rückgängig legt sie wieder an. Das KI-Protokoll
und die Liste der Problemfotos ziehen mit: Ein Eintrag landet immer dort, wo Fotiqueta ihn beim nächsten Lauf sucht
– bei Bedarf in einem neuen KI-Protokoll im Bilderordner. Das Ergebnis lautet „Einsortiert: 142“, beim Zurücknehmen
„Zurückgeholt: 142“.

Gibt es nichts einzusortieren, nennt die Meldung den Grund – z. B. dass die Fotos nur in Unterordnern mit eigenem
Namen liegen oder lose Fotos kein Aufnahmedatum haben.

Knöpfe: **Struktur-Plan erstellen** (verändert nichts), **Plan öffnen**, **Ordnerstruktur bauen** (mit Rückfrage).

### Rückgängig & Aufräumen

**Letzte Änderung rückgängig** nimmt die letzte Ausführung von Schritt 1 oder Schritt 3 zurück, samt verschobener
Videos; leer gewordene Ordner werden entfernt, beim Umordnen entfernte Datumsordner wieder angelegt. Ist ein alter Name
inzwischen von einer anderen Datei belegt, bleibt das Foto beim neuen Namen – samt seinem Eintrag im KI-Protokoll, damit
die Tags nie einer fremden Datei zugeordnet werden. Nach dem Freimachen des Namens einfach erneut drücken; Fotiqueta
merkt sich über alle Anläufe, was schon zurückgeholt ist.

Hält gerade ein anderes Programm eine Datei fest (Vorschau im Explorer, OneDrive beim Synchronisieren), versuchen
Umbenennen, Verschieben und Zurücknehmen es einige Sekunden lang erneut.

> **Tipp für OneDrive-Ordner:** Nach dem Einsortieren oder Zurücknehmen erst warten, bis OneDrive fertig
> synchronisiert hat, bevor Sie den nächsten Durchgang starten. Bei schnell aufeinanderfolgenden Verschiebungen hat
> OneDrive in einer Erprobung einzelne Dateien an den alten Platz zurückgelegt. Alternativ die Synchronisierung kurz
> anhalten.

**Protokollordner öffnen** zeigt im Explorer den Ordner dieses Bilderordners mit Plan, `Konfliktkopien.csv`,
`Nicht_umbenannt.csv`, der Liste der abgehakten Dateien und allen Rückgängig-Protokollen, auch älterer Umbenennungen
und der Aktionen im Fenster „Nacharbeiten“; er liegt unter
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
