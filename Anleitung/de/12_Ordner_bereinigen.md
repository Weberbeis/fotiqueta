# Fotiqueta – Ordner bereinigen

*Teil 12 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Ordner prüfen“

Der erste Schritt bei einem neuen Ordner: **Prüfung starten** liest den Bilderordner samt Unterordnern und sagt, was vor dem
Taggen zu tun ist. Es wird **nur gelesen**; die KI wird nicht gebraucht, und **Stoppen** ist jederzeit möglich.

| Punkt | Was geprüft wird | Knopf |
|---|---|---|
| Doppelte Dateien | Fotos und Videos, die gleich sind – auch in verschiedenen Ordnern | **Duplikate ansehen …** |
| Gleiches Bild, andere Angaben | Dasselbe JPEG-Bild, bei dem sich nur Angaben unterscheiden. Daneben steht, was verschieden ist, z. B. „verschieden: Tags, Ort“. Welches bleibt, entscheiden Sie im Fenster „Nacharbeiten“ (Gruppe „Gleiches Bild“, unten). | **Vergleichen …**, **Im Tag-Editor ansehen** (zeigt nur diese Fotos, **Esc** zeigt wieder alle) |
| Dateinamen | Namen, die „Ordner bereinigen“ aufräumen würde | **Ordner bereinigen** |
| Ort | Fotos ohne GPS, für die auch kein Ort eingetragen ist – weder im Foto noch in den Ordner-Angaben. Tragen Sie ihn vor dem Lauf ein, kennt ihn die KI schon beim Beschreiben. Er gilt nur für Fotos ohne GPS; vorhandene GPS-Daten bleiben unverändert. | **Ort eintragen …** |
| Tags | Fotos ohne Tags und ohne Beschreibung | **Fotos taggen** |

**Duplikate ansehen …** übernimmt die Paare, die die Prüfung gefunden hat, und öffnet gleich das Fenster
**Nacharbeiten** bei „Duplikate“ – ohne zweite Suche. Im Assistenten „Ordner bereinigen“ gilt Schritt 1 damit schon
als erledigt.

**Das Ergebnis bleibt gemerkt** – je Bilderordner, auch nach einem Neustart („Geprüft am …“). Löschen oder haken Sie
in „Nacharbeiten“ etwas ab, zählt die Seite von selbst nach. Links steht bei „Ordner prüfen“ ein **!**, solange Punkte
offen sind; die Zahl bei „Ordner bereinigen“ nennt beim Darüberfahren, woraus sie besteht. Auch Ordner nur mit Videos
lassen sich prüfen.

**Ablauf der Prüfung:** Die Statuszeile zeigt „Teil 1 von 3“ (Dateien lesen, Fotos lesen, Vergleichen) und die
Restzeit dieses Teils. Beim Vergleichen richtet sich die Restzeit nach der Datenmenge – große Videos dauern länger – und
springt nicht mehr von „gleich fertig“ auf Minuten. Neuere Handyfotos liest Fotiqueta schnell, weil es nur die Angaben
am Anfang der Datei braucht. Links steht **Prüfung starten** (danach **Erneut prüfen**), während der Prüfung **Pause**
und in der Pause **▶ Fortsetzen**; rechts **■ Stoppen**. Die Pause hält zwischen zwei Dateien an und zählt nicht zur
Restzeit ([Oberfläche](03_Oberflaeche.md), „Start, Pause und Stoppen“).

Oben steht die **Empfehlung**: was zuerst, was danach. Der Knopf für den nächsten Schritt ist blau. Wird danach umbenannt, getaggt oder einsortiert, steht dort „bitte erneut prüfen“. Fotos, die nur in der Cloud liegen, werden gezählt, aber nicht heruntergeladen und nicht geprüft.
Die vollständigen Listen stehen im Protokoll.

## Seite „Ordner bereinigen“

Am besten **vor** dem ersten Taggen und vor der Gesichter- und Tiersuche. Die Seite ist ein **Assistent** in vier
Schritten mit Abschluss: **1 Duplikate suchen**, **2 Dateinamen bereinigen**, **3 Ordnerstruktur bauen**, **4 Übriggebliebene
ansehen**. Beim ersten Start und vor dem Taggen eines neuen Ordners mit unsauberen Namen erinnert Fotiqueta daran. Haben
Fotos schon Gesichter- oder Tier-Daten, warnt es vor dem Umbenennen. Die Seite hat unten ein eigenes Protokoll.

- **Links** steht die Karte **Ablauf** als Checkliste: ▶ für den aktuellen Schritt, ✓ für erledigte, ○ für offene, darunter
  jeweils das Ergebnis (z. B. „1.204 Dateien umbenannt“). Ein Klick springt zu einem erledigten Schritt oder zum ersten
  offenen; spätere Schritte sind grau, bis die vorigen erledigt oder übersprungen sind. Darunter stehen die **gewählten
  Optionen**.
- **Rechts** steht immer nur der aktuelle Schritt („Schritt N von 4“) mit einem Satz, seinen Optionen und dem
  **Plan-Kasten**: oben **Plan erstellen** (verändert nichts) und **Plan öffnen**, darunter das Ergebnis als farbiges
  Schild – grün ✓ „nichts zu tun“, blau ● was der Plan tun würde („Es wurde noch nichts geändert“), gelb ● etwas zum
  Ansehen. Das Schild nennt auch den nächsten Schritt; einzelne Meldungen gibt es dafür nicht mehr.
- **Unten** stehen nur **← Zurück**, **Anwenden und weiter →** (bzw. **Weiter →**, wenn nichts zu tun ist) und rechts
  **Schritt überspringen**. Blau ist immer die gerade mögliche Aktion – erst „Plan erstellen“, dann „Anwenden und
  weiter →“.
- Fotiqueta merkt sich den **Schritt je Bilderordner**. Die **Optionen** (Ordnertiefe, Videos, Häkchen) gelten dagegen für alle
  Bilderordner und bleiben auch nach einem Neustart und nach „Neu beginnen“ so, wie Sie sie zuletzt gewählt haben.
- **Ganz unten** steht bei jedem Schritt die Zeile **Aufräumen** mit drei Knöpfen (siehe „Aufräumen“ am Ende dieses Teils).

**Erst der Plan, dann das Ausführen:** „Plan öffnen“ und „Anwenden und weiter →“ gelten nur, solange der zuletzt
erstellte Plan zu diesem Schritt und zur Auswahl passt. Ändern Sie danach etwas – ein Häkchen, die Ordnertiefe, die
Wahl bei den Videos oder den Bilderordner –, sagt der Plan-Kasten „bitte den Plan neu erstellen“. Beim Ausführen berechnet Fotiqueta den Plan zur Sicherheit neu – dabei liest es nur neue und geänderte Dateien noch einmal – und fragt vorher; alles lässt sich rückgängig machen.

> **Tipp:** Beim ersten Mal an einer **Kopie** des Ordners ausprobieren.

### Schritt 1 – Duplikate suchen

Gleiche Dateien zuerst finden – vor dem Umbenennen und Einsortieren. **Duplikate suchen** ändert nichts; die Funde
entscheiden Sie im Fenster **Nacharbeiten**.

**Duplikate suchen …** findet Fotos und Videos, die **gleich** sind – auch in Ordnern, die schon fertig
sortiert sind (z. B. `IMG_20170731_135258.jpg` und `IMG_20170731_135258_1.jpg`, weil ein Foto zweimal hochgeladen
wurde). Eine Rückfrage lässt wählen:

| Wahl | Was gesucht wird |
|---|---|
| **Nur im selben Ordner** | gleiche Dateien im selben Ordner – der häufigste Fall |
| **Auch über Ordner hinweg** | zusätzlich dasselbe Foto in verschiedenen Ordnern im ganzen Bilderordner. Vorsicht: Ein Album oder ein Ordner für einen Fotobuch-Auftrag enthält manchmal absichtlich Kopien. |

**Gleich** heißt: Byte für Byte. Bei JPEG-Fotos zählt nur der Zeitstempel nicht, den Programme beim Schreiben von Tags setzen –
so gelten zwei gleiche Fotos auch dann als Duplikat, wenn beide nacheinander dieselben Tags bekommen haben.

Fotiqueta vergleicht zuerst die Dateigröße und liest nur gleich große Dateien ganz; die Fortschrittszeile zeigt, wie
weit es ist. Je Gruppe gleicher Dateien bleibt eine stehen (Regeln unten). Die übrigen erscheinen in Schritt 4 und im Fenster „Nacharbeiten“ in der
Gruppe **Duplikate**. Die Suche ändert nichts; eine neue Suche ersetzt die vorige Liste (`Duplikate.csv` im
Protokollordner). Nicht verglichen werden andere Dateien als Fotos/Videos, leere Dateien und Sync-Konfliktkopien (die
haben ihre eigene Gruppe). Dateien, die nur in der Cloud liegen (OneDrive/Nextcloud „nur online“), werden nicht
verglichen – sonst lädt Windows sie erst herunter; die Meldung nennt ihre Anzahl.

Die Rückfrage nennt die Unterordner, die durchsucht werden. Vor dem Vergleichen steht im Kasten z. B. „15.962 Dateien
angesehen – davon werden 2.087 mögliche Duplikate verglichen.“, während der Suche „Wird gesucht …“. Neben **Nacharbeiten …**
stehen dann **Pause** und **■ Stoppen**; Stoppen bricht ab, und es bleibt die Liste der letzten fertigen Suche. Danach
sagt das Schild „Keine Duplikate gefunden (N Fotos/Videos durchsucht)“ (grün) oder „N Duplikate gefunden – bitte in
„Nacharbeiten“ entscheiden“ (gelb). Solange Duplikate offen sind, ist **Nacharbeiten …** blau statt „Weiter →“; sind sie
erledigt, geht es mit **Weiter →** zu Schritt 2. „Weiter →“ ohne Suche überspringt den Schritt.

#### Welche von gleichen Dateien bleibt?

Es entscheidet die erste Regel, bei der sich die Dateien unterscheiden:

| Regel | Beispiel: bleibt | Duplikat |
|---|---|---|
| 1. Name **ohne Zusatz** wie `_1`, ` (2)` oder ` - Kopie` | `Foto.jpg` | `Foto (1).jpg` |
| 2. **Kürzerer Name** | `IMG_2041.jpg` | `Urlaub_IMG_2041.jpg` |
| 3. **Weniger tiefer Ordner** | `2020\01\clip.mp4` | `2020\01\Videos\clip.mp4` |
| 4. **Alphabet** (ganzer Pfad) | `Ausflug\Garten.jpg` | `Urlaub\Garten.jpg` |

**Das Datum zählt nicht.** Die Datei, die bleibt, heißt im Programm „Original“ – ob sie die ursprüngliche Aufnahme
ist, sagt das nicht. Die Regeln gelten für „Ordner prüfen“, „Duplikate suchen“ und „Nacharbeiten“; bei Funden aus
„Ordnerstruktur bauen“ bleibt die Datei im Zielordner. Lieber die andere Datei behalten? Das geht mit **Diese behalten
…** im Fenster „Nacharbeiten“.

### Schritt 2 – Dateinamen bereinigen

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
| Sync-Konfliktkopien werden nicht umbenannt, nur aufgelistet – zum Klären im Fenster „Nacharbeiten“ (Schritt 4) | `Foto (# Name clash … #).jpg`, `Foto (conflicted copy 2026-01-13 …).jpg`, `Foto.sync-conflict-…jpg` |

**Sonderzeichen:** Außer Leerzeichen und den Zählern bleibt alles, wie es ist – Umlaute, ß, Akzente, `&`, `,`,
`'`, `+`, `-`, `.`, `!` und Klammern mit Text. Beispiel: `Grüße aus Musterdorf.jpg` → `Grüße_aus_Musterdorf.jpg`.
Für Windows, Cloud-Speicher und Fotoverwaltungen ist das kein Problem.

Ein Häkchen erweitert diesen Schritt (Videos werden hier nur umbenannt, nie verschoben – das macht Schritt 3):

| Häkchen | Wirkung |
|---|---|
| **Reine Kameranamen nach Aufnahmedatum** | `IMG_4201.jpg` → `IMG_20230319_075421.jpg` (wie bei Android-Fotos). Nur Namen, die **ganz** aus einer Kameranummer bestehen (`IMG_1234`, `DSC_1234`, `DSCF1234`, `P1010001` …) – eigene Namen wie `Urlaub_Kreta_12` bleiben. Nur Einzelfotos (JPG, JPEG, HEIC); **Serienbilder** (mehrere Fotos in derselben Sekunde) und **Live-Fotos** (Video gleichen Namens daneben) bleiben, ebenso Fotos ohne Aufnahmedatum. Eine **Kopie** folgt ihrem Original: `DSC08425 - Kopie.jpg` wird zu `IMG_…_Kopie.jpg`. |

**Neue CSV-Berichte** beginnen mit „_“ (`_Tagging_Auswertung_…`, `_Tagging_Vergleich_…`,
`_Modellvergleich_Uebersicht.csv`) und stehen im Explorer bei Sortierung nach Name vor den Fotos. Ältere Berichte ohne
„_“ benennt dieser Schritt mit um, solange **„Alte Berichte und KI-Protokoll mit „_“ vorne
benennen“** angehakt ist (Standard), ebenso ein KI-Protokoll mit altem Namen (`Fotiqueta_KI_Tags.json`).

Knöpfe: **Plan erstellen** (verändert nichts, das Schild nennt die Anzahl), **Plan öffnen** (CSV mit altem und neuem Namen, Grund
und – wenn ein Name schon vergeben war – ob beide Dateien **bytegleich** sind), **Anwenden und weiter →** (mit Rückfrage).
Das KI-Protokoll und die Liste der Problemfotos werden automatisch auf die neuen Namen umgestellt (vorher gesichert) –
auch die in Oberordnern, wenn Sie früher über einen höheren Ordner getaggt haben und jetzt nur einen Unterordner
bereinigen. Umbenennungen, deren Ziel gerade erst frei wird (z. B. `IMG_0001 (1).jpg` → `IMG_0001.jpg`, während
`IMG_0001.jpg` nach Datum umbenannt wird), gelingen unabhängig von der Reihenfolge.

### Schritt 3 – Ordnerstruktur bauen

Sortiert **lose** Fotos und Videos direkt im Bilderordner nach ihrem Aufnahmedatum in Datumsordner. Die Auswahl
**Ordner:** legt die Tiefe fest:

| Ordner | Beispiel |
|---|---|
| **JJJJ** | ein Ordner je Jahr: `2024` |
| **JJJJ\MM** (Vorgabe) | Jahr, darin ein Ordner je Monat: `2024\07` |
| **JJJJ\MM\TT** | Jahr und Monat, darin ein Ordner je Tag: `2024\07\15` |

Die Auswahl bleibt gespeichert und gilt für alle Bilderordner. Ordner mit eigenem Namen
(z. B. „2016-06-18 Ausflug“) und ihr Inhalt bleiben unverändert. Ohne Aufnahmedatum bleibt die Datei liegen (das
Dateidatum wird bewusst nicht genommen) und steht in der Liste von Schritt 4. Schon richtig einsortierte Fotos werden
nicht angefasst.

Die **Videos** haben eine eigene Wahl – nur hier, sie gilt für den ganzen Durchgang:

| Videos | Wirkung |
|---|---|
| **bei den Fotos** (Vorgabe) | Lose Videos kommen in den Unterordner „Videos“ ihres Datumsordners, neben die Fotos: `2024\07\Videos\clip.mp4`. |
| **im eigenen Video-Ordner** | Die Videos verlassen den Bilderordner und kommen in Datumsordner im eigenen Video-Ordner: `Videos\2024\07\clip.mp4`. So wandern große Videos beim Kopieren, Sichern oder Synchronisieren der Fotos nicht mehr mit. Vorgeschlagen ist ein Ordner „Videos“ **neben** dem Bilderordner; mit **Ordner wählen …** geht jeder andere, auch auf einem anderen Laufwerk – nur nicht im Bilderordner selbst und kein ganzes Laufwerk. Über Laufwerksgrenzen wird erst kopiert, die Größe geprüft und die Kopie fest gespeichert, dann erst das Original entfernt. Gelingt das nicht, bleibt das Original. |
| **nicht anfassen** | Videos bleiben liegen. |

Videos in Ordnern mit eigenem Namen bleiben, wo sie sind; das Dateidatum bleibt erhalten.

**Videos werden nie unbemerkt verschoben:** Der Plan nennt ihre Zahl, und die Rückfrage zeigt sie gelb, z. B. „12
Videos werden in Unterordner „Videos“ bei den Fotos verschoben.“ Haben Sie früher einen eigenen Video-Ordner gewählt,
der gerade nicht eingestellt ist, steht das dabei.

Das Video eines **Live-Fotos** bleibt immer beim Foto (gleicher Ordner, gleicher Name).

**Tiefe später wechseln:** Eine schon gebaute Struktur lässt sich umbauen, z. B. von `JJJJ\MM` nach `JJJJ\MM\TT`
oder zurück. Dazu ordnet Schritt 3 auch vorhandene **Datumsordner** um (`JJJJ` direkt im Bilderordner, darin `MM`,
darin `TT`, jeweils mit „Videos“) – aber nur, wenn ihr Name zu den Fotos darin passt: Mindestens 80 % der Fotos und
Videos mit Aufnahmedatum müssen zum Ordnernamen gehören. Ein Ordner „2020“ voller eingescannter Fotos von 2015 bleibt
deshalb stehen, ebenso ein „08“ direkt im Bilderordner; die Ausgabe nennt solche Ordner. Einzelne Fotos mit anderem
Datum in einem passenden Ordner bleiben liegen und erscheinen in Schritt 4. Ein Datumsordner, für den es
**[Ordner-Angaben](06_Tag_Editor.md)** gibt, bleibt immer stehen – diese Angaben gelten nur für ihn.

Die Rückfrage nennt, wie viele Dateien aus vorhandenen Datumsordnern umgeordnet werden. Leer gewordene Datumsordner
werden entfernt (auch wenn ein Sync-Programm sie schreibgeschützt markiert hat); Rückgängig legt sie wieder an. Das KI-Protokoll
und die Liste der Problemfotos ziehen mit: Ein Eintrag landet immer dort, wo Fotiqueta ihn beim nächsten Lauf sucht
– bei Bedarf in einem neuen KI-Protokoll im Bilderordner. Das Ergebnis lautet „Einsortiert: 142“, beim Zurücknehmen
„Zurückgeholt: 142“.

**Leere Ordner löschen** (Häkchen im Rahmen „Ordner“ neben der Tiefe, Standard an): Danach löscht Fotiqueta alle leeren Ordner im
Bilderordner – auch solche, die schon vorher leer waren, solche mit eigenem Namen und solche, in denen nur `Thumbs.db`
oder ein Inhaltsverzeichnis liegt. Ein Ordner mit `desktop.ini` bleibt (er trägt z. B. Anzeigename und Symbol von „Eigene Bilder“), ebenso der
Bilderordner selbst, versteckte Ordner und Verknüpfungen. Der Plan-Kasten und „Plan öffnen“ nennen die Ordner vorher; die
Rückfrage zeigt die obersten mit Ordnersymbol („und N weitere – „Plan öffnen“ zeigt alle“). Gibt es nichts
einzusortieren, aber leere Ordner, fragt Fotiqueta **„Leere Ordner jetzt löschen?“** mit dem Knopf **Löschen**.
„Letzte Änderung rückgängig“ legt die Ordner wieder an.

Liegt im Zielordner schon **dieselbe Datei** (gleicher Name, gleicher Inhalt – etwa weil das Handy ein Foto ein
zweites Mal hochgeladen hat), wird sie nicht als zweite Fassung mit `_1` daneben gelegt: Sie bleibt liegen, die
Ausgabe nennt die Anzahl, und in Schritt 4 erscheint sie als **Duplikat**. Gleicher Name mit anderem Inhalt bekommt
weiterhin den Zusatz `_1`.

Das gilt auch für Videos: Liegt im Ordner „Videos“ schon dasselbe Video, legt Fotiqueta kein `…_1` daneben – es bleibt
liegen und steht als **Duplikat** in Schritt 4 und im Fenster „Nacharbeiten“.

Beim **Plan** dieses Schritts liest Fotiqueta zuerst die Aufnahmedaten aller Fotos und Videos. Bei großen Ordnern zeigt die
Fortschrittszeile, wie weit es ist, und die ungefähre Restzeit, z. B. „Aufnahmedaten lesen: 600 von 1.800 Dateien ·
noch ca. 3 min“. Liegen die Fotos in einem Cloud-Ordner nur online, lädt Windows sie dabei erst herunter – das
dauert entsprechend länger.

**Ist der Bilderordner selbst ein Datumsordner** (z. B. `2026\12`), legt Schritt 3 darin keinen zweiten an: Passende Fotos
bleiben, wo sie sind, und bei JJJJ\MM\TT entstehen nur die Tagesordner (`2026\12\05`). Die Meldung zum Plan nennt die
echten Unterordner.

Gibt es nichts einzusortieren, nennt der Plan-Kasten den Grund – z. B. dass die Fotos nur in Unterordnern mit eigenem
Namen liegen oder lose Fotos kein Aufnahmedatum haben.

Knöpfe: **Plan erstellen** (verändert nichts), **Plan öffnen** (auch mit der Liste der leeren Ordner), **Anwenden und weiter →** (mit Rückfrage).

### Schritt 4 – Übriggebliebene ansehen

Nach „Plan erstellen“ in Schritt 2 und 3 zeigt dieser Schritt, was **nicht**
automatisch umbenannt oder einsortiert wird: **Sync-Konfliktkopien**, **Serienbilder**, **Live-Fotos**, **Fotos ohne
Aufnahmedatum** (auch ein unmögliches Datum wie Monat oder Tag „00“ von Kameras mit falscher Uhr), Kopien, deren
Original bleibt, **Duplikate** (dieselbe Datei liegt schon im Zielordner) und Fotos, deren Aufnahmedatum **nicht zum
Datumsordner passt**. Das gelbe Schild nennt, wie viele es je Art sind – gezählt werden nur Dateien, die es noch gibt und
die Sie nicht abgehakt haben; ist alles erledigt, wird es grün.

**Nacharbeiten …** (oder ein Klick auf das Schild) öffnet das gleichnamige Fenster – damit erledigen Sie alles mit
einem Klick, ohne Liste und Explorer. **Liste öffnen** zeigt die übrig gebliebenen Fotos weiterhin als CSV.

### Abschluss

Der Abschluss fasst den Durchgang zusammen: oben fett die Summe („3 Dateien geändert, 0 Fehler“, ggf. „…, N leere Ordner
gelöscht“; grün, gelb bei Fehlern, sonst grau „Nichts geändert“), darunter je Schritt eine Zeile mit Zeichen –
✓ grün geändert, ! gelb Fehler, ● blau Duplikate gefunden, ● gelb Dateien übrig, – grau übersprungen. Scheitern Dateien
(z. B. gesperrt), bleibt der Schritt mit gelbem „!“ stehen.

| Knopf | Wirkung |
|---|---|
| **Alles rückgängig …** | Nimmt nach einer Rückfrage alle Änderungen dieses Durchgangs zurück, die letzte zuerst – auch Umbenennungen in „Nacharbeiten“. Ältere Läufe bleiben. |
| **Letzte Änderung rückgängig** | Nur die letzte Änderung (siehe unten). |
| **Protokollordner öffnen** | Plan, Listen und Rückgängig-Protokolle (siehe unten). |
| **Neu beginnen** | Fängt wieder bei Schritt 1 an; die Änderungen bleiben. |
| **Weiter: Fotos taggen →** | Zur Seite „Fotos taggen“. |

Liegen im Bilderordner alte Berichte, bietet ein blauer Kasten **Alte Berichte aufräumen …** an (siehe „Aufräumen“).

### Fenster „Nacharbeiten“

Links stehen die Dateien nach **Art** gruppiert, darunter die **Ordner als Baum** (Ebenen mit nur einem Unterordner
werden zusammengefasst, z. B. `2026\12`); oben lassen sie sich nach Art filtern. Konfliktkopien
erscheinen kurz als „Originalname · Namenskonflikt am 13.01.2026“. Ein Klick auf eine Datei zeigt rechts die
**Vorschau** – bei Konfliktkopien Kopie und Original nebeneinander – und darunter den **Befund**:

Das Fenster öffnet mit **zugeklappten Gruppen** und ohne gewählte Datei. Rechts steht je Gruppe, was sie bedeutet, wie
viele Dateien und Ordner es sind, wie viel Platz frei würde und was zu tun ist. Ein Klick auf eine Gruppe (oder ▷)
zeigt ihre Dateien und die Knöpfe dafür; klappen Sie die Gruppe wieder zu, erscheint wieder die Erklärung.

**Unter jeder Vorschau** steht der Ordner der Datei als kleiner Baum – fett blau ist, was im anderen Pfad fehlt – und
darunter **Im Explorer zeigen**, auch für das Original. Bei einem ganzen Ordner stehen links „Dieser Ordner“ und
rechts „Originale“, jeweils mit **Ordner im Explorer öffnen**.

**Rechtsklick** auf eine Datei oder einen Ordner öffnet ein Menü mit allem, was dort möglich ist. **Hilfe** im Menü
erklärt jeden Punkt und bei Duplikaten die vier Regeln.

**Nach jeder Entscheidung** ist gleich die nächste Datei der Gruppe gewählt. Ein Doppelklick oder eine gehaltene
Leertaste hakt dabei nur eine Datei ab.

Doppelte **Fotos** und doppelte **Videos** stehen als eigene Gruppen; bei Videos steht „Video“ statt „Foto“, die Länge und
ein Hinweis zum Abspielen statt einer Vorschau. **Warum steht das hier?** sagt auch, ob die Datei von „Duplikate suchen“
oder von „Ordnerstruktur bauen“ kommt.

**Viele Duplikate auf einmal:** Ein Klick auf eine **Gruppe** oder einen **Ordner** zeigt neben „Ordner im Explorer
öffnen“ den roten Knopf **Alle N Duplikate in den Papierkorb …** (alle offenen Duplikate darin, samt Unterordnern). Die
Rückfrage nennt die frei werdende Größe und die betroffenen Ordner; das Gegenstück jedes Duplikats bleibt, und vor jedem
Löschen vergleicht Fotiqueta die beiden Dateien noch einmal Byte für Byte. Gelöscht wird im Hintergrund mit Balken, Restzeit und Knopf **Anhalten**. Ordner, die dabei leer werden, werden mitgelöscht. **Strg+A** markiert alle Dateien der gewählten Gruppe bzw. des gewählten Ordners (nie die ganze
Liste). Jedes Verschieben in den Papierkorb – auch einzeln – hält die Liste `Papierkorb_<Zeit>.csv` im Protokollordner
fest (Ordner, Datei, Gegenstück, Zeit).

**Ganzen Ordner löschen:** Rechtsklick auf einen Ordner → **Ordner löschen …** legt alle Duplikate darin in den
Papierkorb und löscht danach den Ordner – aber nur, wenn alles darin doppelt ist. Liegt noch etwas anderes darin,
bleibt der Ordner; Fotiqueta nennt die Dateien und bietet **Nur die Duplikate löschen …** an.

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

- **Prüfliste:** Bildinhalt, Bildgröße, Dateigröße, Aufnahmedatum, Tags, Beschreibung, Ort, Personen und Bewertung/Markierung,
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
`.sync-conflict-…`. Kopien, bei denen nur der Name des Computers angehängt wird (z. B. `Foto-PC.jpg`), sind nicht
sicher von normalen Namen zu unterscheiden und werden deshalb nicht erkannt.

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
Ordner“, Schritt 3), nennt das Fenster unter dem Befund das **Ziel**, z. B. „Ziel: 2020\02 (nach Aufnahmedatum
2020-02-23)“. **In den Datumsordner verschieben** legt das Foto dorthin – der Ordner wird bei Bedarf angelegt, das
Video eines Live-Fotos geht mit, der Aufbau (Jahr, Monat, Tag, „Videos“) folgt dem Ordner, in dem das Foto liegt.
Trägt der **Dateiname ein anderes Datum** (z. B. `IMG_20200413_…` mit Aufnahmedatum 23.02.2020), wird nie ohne
Rückfrage verschoben: Sie wählen „Nach Aufnahmedatum“ oder „Nach Dateiname“ – passt der Dateiname zum jetzigen Ordner,
heißt die zweite Wahl „Hier lassen“, das Foto gilt dann als geprüft. Sind **mehrere** Fotos markiert, zeigt eine
Rückfrage die Übersicht „Datei → Ziel“; Fotos mit widersprüchlichem Datum bleiben dabei liegen und werden einzeln
entschieden. Liegt am Ziel schon eine Datei gleichen Namens, die gleich ist, bietet Fotiqueta an, die
Kopie in den Papierkorb zu legen; bei anderem Inhalt bekommt das Foto den Zusatz `_1`.

#### Duplikate: diese, die andere oder beide behalten

Links steht das Duplikat, rechts (grün) das Original, das nach den Regeln in Schritt 1 bleiben soll; „Warum bleibt das
Original?“ nennt die Regel.

| Sie möchten | So geht es |
|---|---|
| das Duplikat löschen | **In den Papierkorb**; bei mehreren markierten Dateien gilt er für alle |
| lieber die andere Fassung behalten, z. B. wegen des Namens | **Diese behalten …** unter der Fassung, die bleiben soll – sie behält Name und Ordner, die andere kommt nach einer Rückfrage in den Papierkorb |
| beide behalten | **Beide behalten** in der Mitte – nichts wird gelöscht, das Paar gilt als geprüft und erscheint auch nach einer neuen Suche nicht mehr |
| das für mehrere Dateien oder einen ganzen Ordner | Rechtsklick → **… Duplikate behalten, Originale löschen …** oder, wenn alle bleiben sollen, die Dateien markieren und **Als geprüft abhaken** |

Vor dem Löschen prüft Fotiqueta jedes Duplikat noch einmal: Ist die gleiche Datei nicht mehr da oder inzwischen
verändert, bleibt es liegen und wird gemeldet – so landen nie beide Fassungen im Papierkorb, auch wenn mehrere
markiert sind.

#### Gruppe „Gleiches Bild“: dasselbe Foto mit anderen Angaben

Hier stehen Fotos, deren **Bild gleich** ist, deren Tags oder Angaben sich aber unterscheiden – gefunden von „Ordner
prüfen“. Beide stehen nebeneinander, darunter die Unterschiede. Der Vorschlag „bleibt“ ist die Fassung mit den meisten
Angaben. **Diese behalten …** und **Beide behalten** wirken wie bei Duplikaten.

- **Verglichen werden** Tags samt Zweigen, Titel, Beschreibung und Kommentare (auch die Windows-Felder und der
  Alternativtext), GPS samt Höhe, Ort, Personen, Aufnahmedatum, Bewertung und Farbmarkierung, Kamera und Belichtung,
  Urheber, Farbprofil und Drehung.
- **Viele auf einmal:** Der rote Knopf **… Fotos mit vollständigem Gegenstück löschen …** nimmt nur Fotos, deren
  Gegenstück **alles** davon enthält. Bild und Angaben werden kurz vorher neu gelesen; im Zweifel bleibt das Foto. Die
  übrigen sehen Sie einzeln an.
- **Neu taggen lassen:** Das Häkchen **Tags im Foto, das bleibt, löschen** in der Rückfrage (auch bei Duplikaten)
  entfernt dort Tags und Beschreibung, damit der nächste Lauf das Foto neu taggt. Es bleibt dasselbe wie bei
  „Vorhandene Tags löschen …“ (siehe „Aufräumen“), auch hier mit Sicherung.

**Rückgängig:** Gelöschtes holen Sie aus dem **Windows-Papierkorb** zurück. Umbenennungen nimmt **Letzte Änderung
rückgängig** (unten auf der Seite) zurück – jede Aktion einzeln, die neueste zuerst; KI-Protokoll und Problemfotos
werden dabei wie beim Umbenennen umgestellt. Bei „Kopie statt Original behalten“ sind es zwei Schritte: Umbenennung
zurücknehmen und das Original aus dem Papierkorb wiederherstellen. Während ein Vorgang läuft, ändert das Fenster
nichts.

### Rückgängig

**Letzte Änderung rückgängig** nimmt die letzte Ausführung von Schritt 2 oder Schritt 3 zurück, samt verschobener
Videos; leer gewordene Ordner werden entfernt, beim Umordnen entfernte Datumsordner wieder angelegt. Ist ein alter Name
inzwischen von einer anderen Datei belegt, bleibt das Foto beim neuen Namen – samt seinem Eintrag im KI-Protokoll, damit
die Tags nie einer fremden Datei zugeordnet werden. Nach dem Freimachen des Namens einfach erneut drücken; Fotiqueta
merkt sich über alle Anläufe, was schon zurückgeholt ist.

Gibt es eine Datei am neuen Platz nicht mehr (gelöscht oder von Hand verschoben), nennt Fotiqueta sie und nimmt sie aus dem
Rückgängig-Protokoll – die übrigen Dateien und frühere Schritte lassen sich weiter zurücknehmen. Ist nur das Laufwerk
gerade nicht erreichbar, bleibt der Eintrag für einen späteren Versuch.

Konnte das KI-Protokoll nicht angepasst werden (gerade gesperrt, Stromausfall mitten im Umbenennen), holt Fotiqueta das nach:
beim nächsten Plan, beim nächsten Anwenden oder vor dem nächsten KI-Lauf über diesen Ordner. Meldet es den Fehler beim
Rückgängig, einfach noch einmal auf „Letzte Änderung rückgängig“ drücken.

**Alles rückgängig …** (im Abschluss) nimmt alle Läufe des Durchgangs zurück, die neueste zuerst. Ist danach noch
eine fremde, spätere Änderung im Ordner, sagt Fotiqueta, dass zuerst diese mit „Letzte Änderung rückgängig“
zurückzunehmen ist.

Hält gerade ein anderes Programm eine Datei fest (Vorschau im Explorer, ein Sync-Programm beim Synchronisieren), versuchen
Umbenennen, Verschieben und Zurücknehmen es einige Sekunden lang erneut.

> **Tipp für synchronisierte Ordner (Cloud-Speicher, NAS mit Sync):** Nach dem Einsortieren oder Zurücknehmen erst
> warten, bis das Sync-Programm fertig ist, bevor Sie den nächsten Durchgang starten. Bei schnell aufeinanderfolgenden
> Verschiebungen hat ein Sync-Programm in einer Erprobung einzelne Dateien an den alten Platz zurückgelegt. Alternativ die Synchronisierung kurz
> anhalten.

**Protokollordner öffnen** zeigt im Explorer den Ordner dieses Bilderordners mit Plan, `Konfliktkopien.csv`,
`Nicht_umbenannt.csv`, der Liste der abgehakten Dateien und allen Rückgängig-Protokollen, auch älterer Umbenennungen
und der Aktionen im Fenster „Nacharbeiten“; er liegt unter
`%APPDATA%\Fotiqueta\Dateinamen_Protokolle\<Ordnername>_<Kennung>`.

### Aufräumen

Die Zeile **Aufräumen** steht ganz unten auf der Seite, bei jedem Schritt. Alle drei Knöpfe suchen zuerst, zeigen dann
die Zahl und fragen nach; „Abbrechen“ ist vorgewählt, Rot heißt: hier wird gelöscht. Beim Löschen zeigt der Balken den
Stand mit Restzeit, **Pause** und **■ Stoppen** stehen links darunter. Solange „Nacharbeiten“ im Hintergrund löscht,
startet hier nichts.

| Knopf | Was weg ist | Was bleibt | Zurückholen |
|---|---|---|---|
| **Alte Berichte aufräumen …** | ältere Berichte und Lauf-Übersichten | der neueste Bericht, KI-Protokoll, Angaben | Windows-Papierkorb |
| **Vorhandene Tags löschen …** (rot) | Tags, Titel und Beschreibungen aller Fotos im Bilderordner samt Unterordnern – egal, von welchem Programm oder ob von Ihnen selbst | GPS, Ort, Aufnahmedatum, Alben, Personen, Haustiere und Herkunftsnachweise (Content Credentials) | Seite „Sicherungen“: jedes Foto wird vorher gesichert |
| **Alle Fotiqueta-Dateien löschen …** (rot) | alles, was Fotiqueta im Bilderordner angelegt hat: Berichte, Übersichten, Inhaltsverzeichnis, KI-Protokoll, Problemfotos, Ordner-Angaben | Fotos und Videos samt ihren Tags, Sicherungen, Einstellungen, Rückgängig-Listen | Windows-Papierkorb |

**Vorhandene Tags löschen …** ist für den Neuanfang gedacht: Der nächste Lauf taggt diese Fotos neu. Die Rückfrage
nennt auch, wie viel Platz die Sicherung braucht. Fotos, die nur in der Cloud liegen, bleiben, wie sie sind.

**Alle Fotiqueta-Dateien löschen …** hat zwei Folgen: Ohne KI-Protokoll gelten alle Tags als Ihre eigenen – „Frühere
KI-Tags ersetzen“ wirkt bei diesen Fotos nicht mehr, und der nächste Lauf taggt sie noch einmal. Feste Tags, Alben und
Orte aus den Ordner-Angaben, die noch nicht in den Fotos stehen, gehen verloren. In einem Sync-Ordner (Nextcloud,
OneDrive …) wird auch dort gelöscht.

**Alte Berichte aufräumen …** im Einzelnen: Nach mehreren Läufen oder Modellvergleichen sammeln sich viele
CSV-Berichte und Lauf-Übersichten (`.html`) im Bilderordner. Der Knopf zeigt erst einen Plan mit Grund im Protokoll;
nach der Rückfrage mit Anzahl kommen die Dateien in den **Windows-Papierkorb** (wiederherstellbar). Gibt es
Lauf-Übersichten, fragt die Rückfrage **Ältere aufräumen** (je Ordner bleibt die neueste) oder **Alle Übersichten
löschen**; das Inhaltsverzeichnis bleibt immer – löschen auf seiner
eigenen Seite ([Inhaltsverzeichnis](18_Inhaltsverzeichnis.md)).

| Datei | Was passiert |
|---|---|
| Neuester Auswertungsbericht je Ordner | bleibt |
| Ältere Auswertungsberichte, Vergleichs-CSVs (`_Tagging_Vergleich_…`), gesperrt gespeicherte Kopien der Vergleichsübersicht | werden vorgeschlagen |
| Ältere Lauf-Übersichten (`_Tagging_Auswertung_…html`, `_Tagging_Vergleich_…html`) | werden vorgeschlagen (oder alle, je nach Antwort) |
| Vergleichsübersicht (`_Modellvergleich_Uebersicht.csv`), KI-Protokoll, Problemfotos, Ordner-Angaben, Inhaltsverzeichnis, andere CSV- und HTML-Dateien | bleiben immer |

**Schutz bei „Alte Berichte aufräumen …“:** Ältere Auswertungen in Ordnern ohne KI-Protokoll bleiben, solange sie KI-Tags eines noch vorhandenen Fotos
enthalten, die sonst nirgends vermerkt sind – daraus erkennt Fotiqueta frühere KI-Tags. Bei einem offenen Journal
(unterbrochener Lauf) bleiben alle älteren Auswertungen. Die Dateien in `%APPDATA%\Fotiqueta` (Einstellungen,
Bibliotheken, Rückgängig-Protokolle) werden nie angefasst.

---
