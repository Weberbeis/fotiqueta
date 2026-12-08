# Fotiqueta – Ihre Fotoverwaltung

*Teil 13 der Anleitung · Stand: Version V26.12.08 · zurück zur [Übersicht](00_Uebersicht.md)*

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
- **Haustiere:** Bestätigte Tiernamen stehen als Tag unter **„Haustiere“** (z. B. „Haustiere/Bello“), getrennt von den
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

## Besonderheiten einzelner Programme

- **digiKam:** Neu einlesen über *Metadaten aus den Dateien neu einlesen* (für die bearbeiteten Ordner). digiKam liest
  die Hierarchie zuerst aus der **TagsList**. Hat ein Foto noch keine, legt das Schreiben von Personen- oder
  Tiernamen sie mit allen vorhandenen Schlagwörtern an – sonst sähe digiKam nur noch den neuen Namen. Die
  Gesichtserkennung von digiKam braucht die Grafikkarte: nicht neben einem Lauf verwenden.
- **Lightroom:** Neu einlesen über „Metadaten aus Datei lesen“. Lightroom liest die Hierarchie aus
  **HierarchicalSubject**.
- **Windows-Explorer:** Zeigt die Schlagwörter in den Dateieigenschaften und findet sie über die Suche – ohne
  Neueinlesen.

---
