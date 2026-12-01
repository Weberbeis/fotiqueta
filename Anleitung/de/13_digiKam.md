# Fotiqueta – digiKam & andere Fotoprogramme

*Teil 13 der Anleitung · Stand: Version V26.11.29 · zurück zur [Übersicht](00_Uebersicht.md)*

## Fotiqueta und Ihre Fotoverwaltung

Fotiqueta braucht kein anderes Fotoprogramm: Tags, Beschreibungen, Orte und Namen stehen **in den Fotos selbst**, in
den Standardfeldern XMP und IPTC. Jede Fotoverwaltung, die diese Felder liest – z. B. **digiKam**, **Lightroom**, die
Windows-Suche und viele Bildbetrachter –, zeigt sie an, und sie bleiben beim Kopieren erhalten. Wer schon mit einer
Fotoverwaltung arbeitet, kann sie weiter nutzen; die folgenden Hinweise gelten für alle, am Beispiel von digiKam.

> **Nie gleichzeitig laufen lassen.** Fotoverwaltungen nutzen oft ebenfalls die Grafikkarte (digiKam z. B. für seine
> Gesichtserkennung) und schreiben selbst in die Dateien. Vor einem Lauf schließen, danach wieder öffnen.

- **Nach jedem Schreiben neu einlesen:** Die meisten Fotoverwaltungen merken sich die Tags in einer eigenen Datenbank.
  In digiKam für die bearbeiteten Ordner *Metadaten aus den Dateien neu einlesen* (in Lightroom „Metadaten aus Datei
  lesen“) – nach einem Lauf, nach dem Tag-Editor, nach „Gesichter zuordnen“ bzw. „Tiere zuordnen“ und nach einem
  Rückgängig. Sonst zeigt das Programm seinen alten Stand und kann ihn später sogar zurückschreiben.
- **Gesichter:** Fotiqueta **lernt aus schon benannten Gesichtern** – egal ob sie in digiKam oder mit Fotiqueta
  benannt wurden ([Gesichter & Haustiere](05_Gesichter.md)) – und schreibt bestätigte Namen im üblichen Standard
  (Gesichtsbereich MWG und Microsoft, Personen-Tag unter „Personen/…“), den digiKam, Lightroom & Co. lesen. Vorteil:
  Man sieht beim Zuordnen das **ganze Foto** mit allen Gesichtern, und gleiche Modelle und Filter finden immer dieselben
  Gesichter – man weiß, wann man fertig ist. Personennamen werden nie zu gewöhnlichen Schlagwörtern, und ohne Ihre
  Bestätigung rührt Fotiqueta sie nicht an.
- **Haustiere:** Bestätigte Tiernamen stehen als Tag unter **„Haustiere“** (z. B. „Haustiere/Bello“), getrennt von den
  Personen und ohne Rahmen. Bewusst nicht unter „Tiere“ – dort stehen in vielen Sammlungen die Tierarten („Tiere/Hund“).
- **Tag-Hierarchie:** Hierarchische Tags („Tiere/Hund“) stehen in zwei Feldern: der **TagsList**, die digiKam zuerst
  liest, und dem Lightroom-Feld **HierarchicalSubject**. Fotiqueta hält beide stimmig; neue Tags kommen in die
  vorhandene Hierarchie ([Tag-Editor](06_Tag_Editor.md), [Metadaten schreiben](08_Metadaten_schreiben.md)). Hat ein Foto
  noch keine TagsList, legt das Schreiben von Personen- oder Tiernamen sie mit allen vorhandenen Schlagwörtern an –
  sonst sähe digiKam nur noch den neuen Namen.
- **KI-Tags finden:** Sie stehen unter dem Eltern-Tag „KI-Tags“ (einstellbar) – nur bei Fotos, die schon eine
  TagsList haben. Mit „Vorhandene digiKam-Hierarchie nutzen“ landen sie stattdessen in Ihren Zweigen („Tiere/Hund“).
- **KI-Tags loswerden:** in digiKam den Eltern-Tag „KI-Tags“ löschen und die Metadaten schreiben lassen – oder unter
  „Sicherungen“ einen ganzen Lauf rückgängig machen.
- **Einheitliche Schreibweise:** Uneinheitliche eigene Tags (z. B. „HOMAG“ und „Homag“) im Tag-Editor mit
  „Ersetzen …“ zusammenführen – oder ein eigenes Synonym eintragen und „Eigene Synonyme auch auf vorhandene Tags
  anwenden“ einschalten ([Schlagwörter und Bibliotheken](09_Schlagwoerter.md)). Sonst schreibt Fotiqueta eigene Tags
  nie um.
- **Umbenennen:** Fotoverwaltungen sehen umbenannte Dateien meist als neue Bilder – Tags und Beschreibungen kommen
  aus den Dateien selbst.

---
