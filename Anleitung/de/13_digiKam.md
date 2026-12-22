# Fotiqueta – Ihre Fotoverwaltung

*Teil 13 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Fotiqueta braucht kein anderes Programm

Tags, Beschreibungen, Orte und Namen stehen **in den Fotos selbst**, in den Standardfeldern XMP und IPTC. Sie
bleiben beim Kopieren und Verschieben erhalten und sind überall sichtbar, wo diese Felder gelesen werden – in der
Windows-Suche, in vielen Bildbetrachtern und in Fotoverwaltungen wie digiKam oder Lightroom. Gesichter, Haustiere,
Tag-Editor, Problemfotos, Ordner bereinigen und Sicherungen funktionieren ganz ohne Fotoverwaltung.

Wer schon mit einer Fotoverwaltung arbeitet, kann sie weiter nutzen. Die folgenden Hinweise gelten für alle.

## Was für jede Fotoverwaltung gilt

> **Nie gleichzeitig laufen lassen.** Fotoverwaltungen nutzen oft ebenfalls die Grafikkarte (z. B. für eine eigene
> Gesichtserkennung) und schreiben selbst in die Dateien. Vor einem Lauf schließen, danach wieder öffnen.

- **Nach jedem Schreiben neu einlesen:** Die meisten Fotoverwaltungen merken sich die Tags in einer eigenen Datenbank.
  Nach einem Lauf, nach dem Tag-Editor, nach „Gesichter zuordnen“ bzw. „Tiere zuordnen“ und nach einem Rückgängig
  für die bearbeiteten Ordner die **Metadaten aus den Dateien neu einlesen**. Sonst zeigt das Programm seinen alten
  Stand und kann ihn später sogar zurückschreiben.
- **Gesichter:** Fotiqueta **lernt aus schon benannten Gesichtern** – egal mit welchem Programm sie benannt wurden
  ([Gesichter & Haustiere](05_Gesichter.md)) – und schreibt bestätigte Namen im üblichen Standard (Gesichtsbereich
  MWG und Microsoft, Personen-Tag unter „Personen/…“). Vorteil: Man sieht beim Zuordnen das **ganze Foto** mit allen
  Gesichtern, und gleiche Modelle und Filter finden immer dieselben Gesichter – man weiß, wann man fertig ist.
  Personennamen werden nie zu gewöhnlichen Schlagwörtern, und ohne Ihre Bestätigung rührt Fotiqueta sie nicht an.
- **Haustiere:** Bestätigte Tiernamen stehen als Tag unter **„Haustiere“** (z. B. „Haustiere/Cora“), getrennt von den
  Personen und ohne Rahmen. Bewusst nicht unter „Tiere“ – dort stehen in vielen Sammlungen die Tierarten („Tiere/Hund“).
- **Tag-Hierarchie:** Hierarchische Tags („Tiere/Hund“) stehen in zwei Feldern: der **TagsList** und dem Feld
  **HierarchicalSubject**. Fotiqueta hält beide stimmig; neue Tags kommen in die vorhandene Hierarchie
  ([Tag-Editor](06_Tag_Editor.md), [Metadaten schreiben](08_Metadaten_schreiben.md)). KI-Tags stehen dort unter dem
  Eltern-Tag „KI-Tags“ (einstellbar) – mit „Vorhandene Tag-Hierarchie nutzen“ landen sie stattdessen in Ihren Zweigen
  („Tiere/Hund“).
- **KI-Tags loswerden:** unter „Sicherungen“ einen ganzen Lauf rückgängig machen – oder in der Fotoverwaltung den
  Eltern-Tag „KI-Tags“ löschen und die Metadaten in die Dateien schreiben lassen.
- **Einheitliche Schreibweise:** Uneinheitliche eigene Tags (z. B. „HOMAG“ und „Homag“) im Tag-Editor mit
  „Ersetzen …“ zusammenführen – oder ein eigenes Synonym eintragen und „Eigene Synonyme auch auf vorhandene Tags
  anwenden“ einschalten ([Schlagwörter und Bibliotheken](09_Schlagwoerter.md)). Sonst schreibt Fotiqueta eigene Tags
  nie um.
- **Umbenennen:** Fotoverwaltungen sehen umbenannte Dateien meist als neue Bilder – Tags und Beschreibungen kommen
  aus den Dateien selbst.
- **Alben:** Fotiqueta-Alben sind Tags unter dem Zweig „Album“ in der Datei. Keine Fotoverwaltung zeigt sie in ihrer
  eigenen Album-Liste, aber jede, die Schlagwörter liest, findet sie im Tag-Baum; Apple Fotos und Lightroom machen mit
  einer Schlagwort-Bedingung daraus ein Album, das sich selbst füllt ([Alben](17_Alben.md)).

## Besonderheiten einzelner Programme

- **digiKam:** Neu einlesen über *Metadaten aus den Dateien neu einlesen* (für die bearbeiteten Ordner). digiKam liest
  die Hierarchie zuerst aus der **TagsList**. Hat ein Foto noch keine, legt das Schreiben von Personen- oder
  Tiernamen sie mit allen vorhandenen Schlagwörtern an – sonst sähe digiKam nur noch den neuen Namen. Die
  Gesichtserkennung von digiKam braucht die Grafikkarte: nicht neben einem Lauf verwenden.
- **Lightroom:** Neu einlesen über „Metadaten aus Datei lesen“. Lightroom liest die Hierarchie aus
  **HierarchicalSubject**.
- **Nextcloud:** Aus den Album-Tags echte Nextcloud-Alben machen – das kann das eigenständige Programm
  [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums); mehr dazu unter [Alben](17_Alben.md).
- **Windows-Explorer und Fotos-App:** siehe nächster Abschnitt – ohne Neueinlesen.

## Beschreibungen und Tags unter Windows ansehen

Dafür brauchen Sie kein zusätzliches Programm:

| Wo | Was Sie sehen |
|---|---|
| **Fotos-App** – Foto öffnen, unten auf **ⓘ** (Info) klicken | Die **Beschreibung** direkt unter dem Dateinamen, dazu Aufnahmedatum und Kameradaten |
| **Explorer** – Rechtsklick auf das Foto › **Eigenschaften** › **Details** | Die Tags unter **Markierungen**, die Beschreibung unter **Titel** (wenn das Foto keinen eigenen Titel hat) |
| **Explorer** – Suchfeld oben rechts im Bilderordner | Fotos mit einem Tag, Ort, Haustier, Album **oder einem Wort aus der Beschreibung**: einfach das Wort eingeben, z. B. „Hafen“ |

- **Tags und Beschreibung in der Dateiliste:** im Explorer **Anzeigen › Details** wählen, mit Rechtsklick auf eine
  Spaltenüberschrift die Spalten **Titel** (Beschreibung) und **Markierungen** (Tags) einblenden.
- **Nicht anklicken:** „Eigenschaften und persönliche Informationen entfernen“ in den Eigenschaften eines Fotos. Das kann Tags,
  Beschreibung und Ort aus dem Foto löschen.
- Fotos, die nur in der Cloud liegen („nur online“), findet keine Suche über ihre Tags – auch kein anderes Programm. Stellen
  Sie den Bilderordner im Sync-Programm auf „Immer auf diesem Gerät behalten“.
- Nutzen Sie beides nur zum **Ansehen**. Ändern Sie Beschreibung und Tags im [Tag-Editor](06_Tag_Editor.md) – er schreibt alle
  Felder stimmig und legt vorher eine Sicherung an.

## Suchen mit anderen Programmen

Fotiqueta schreibt Tags und Beschreibung in die üblichen Felder der Fotos. Deshalb finden auch andere Programme sie
wieder – geprüft mit den Beispielfotos (Tag, Wort nur in der Beschreibung, Ort, Haustier, Album: jeweils alle Fotos gefunden):

| Programm | So suchen Sie |
|---|---|
| **Windows-Explorer** | Wort ins Suchfeld oben rechts – findet auch die Beschreibung (und Fotiquetas Berichte, die das Wort enthalten). |
| **Everything** (1.5) | `"C:\Pfad\zum\Bilderordner\" tags:Hafen` für Tags, Ort, Haustier und Album; `title:Hafen` für die Beschreibung. Den Ordnerpfad voranstellen, sonst liest Everything die Eigenschaften aller Dateien des Rechners. |
| **XnView MP** | **Werkzeuge › Suchen**, „In Unterordnern suchen“ an, Bedingung **IPTC-IIM › Stichwörter**; für die Beschreibung **IPTC-IIM › Objektbeschreibung** mit dem Vergleich **enthält** (sonst muss die ganze Beschreibung passen). Das Feld „Schnellsuche“ filtert nur Dateinamen. |
| **Total Commander** | **Befehle › Suchen** (Alt+F7): Suchen nach `*.jpg`, **Text suchen** mit dem Wort, Häkchen **UTF8**. Findet Tags und Beschreibung im Inhalt der Fotos, liest dafür aber jede Datei (langsamer); ggf. „nur ganze Wörter“. |
| **Directory Opus** | Strg+F, **Erweiterter Modus**, Bedingung **Tags**; für die Beschreibung **Bild › Bildbeschreibung** mit `*Hafen*`. Die Bedingung „Beschreibung“ allein ist der eigene Datei-Kommentar von Opus und findet nichts. |
| **digiKam** | Linke Leiste **Suchen** (Lupe), Wort eingeben – sucht Tags und Beschreibung zugleich. |

---
