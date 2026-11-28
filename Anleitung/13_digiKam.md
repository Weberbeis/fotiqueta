# Fotiqueta – digiKam

*Teil 13 der Anleitung · Stand: Version V26.11.28 · zurück zur [Übersicht](00_Uebersicht.md)*

## digiKam und Fotiqueta

digiKam und Fotiqueta ergänzen sich: Fotiqueta schreibt Tags, Beschreibungen, Orte und Namen in die Dateien, digiKam
zeigt, sucht und verwaltet sie. Die Einstellungen dazu stehen unter „Fotos taggen › Metadaten“ im Rahmen **digiKam**
([Metadaten schreiben](08_Metadaten_schreiben.md)).

> **Nie gleichzeitig laufen lassen.** digiKam nutzt ebenfalls die Grafikkarte (z. B. für die Gesichtserkennung)
> und schreibt selbst in die Dateien. Vor einem Lauf digiKam schließen, danach wieder öffnen.

- **Nach jedem Schreiben neu einlesen:** In digiKam für die bearbeiteten Ordner *Metadaten aus den Dateien neu
  einlesen* – nach einem Lauf, nach dem Tag-Editor, nach „Gesichter zuordnen“ und nach einem Rückgängig. Sonst zeigt
  digiKam seinen alten Stand und kann ihn später sogar zurückschreiben.
- **Gesichtserkennung:** Fotiqueta **lernt aus den Namen, die Sie in digiKam vergeben haben** ([Gesichter](05_Gesichter.md)),
  und schreibt bestätigte Namen so, wie digiKam sie liest (Gesichtsbereich und Personen-Tag unter „Personen/…“).
  Vorteil gegenüber digiKam: Man sieht beim Zuordnen das **ganze Foto** mit allen Gesichtern, und gleiche Modelle
  und Filter finden immer dieselben Gesichter – man weiß, wann man fertig ist. Personennamen werden nie zu
  gewöhnlichen Schlagwörtern, und ohne Ihre Bestätigung rührt Fotiqueta sie nicht an.
- **Tags von Hand:** Der Tag-Editor ändert Tags vieler Fotos auf einmal und hält TagsList und Lightroom-Hierarchie
  stimmig – neue Tags kommen in die vorhandene Hierarchie ([Tag-Editor](06_Tag_Editor.md)).
- **KI-Tags finden:** In digiKam stehen sie unter dem Eltern-Tag „KI-Tags“ (einstellbar) – nur bei Fotos, die
  schon eine digiKam-TagsList haben. Mit „Vorhandene digiKam-Hierarchie nutzen“ landen sie stattdessen in Ihren
  Zweigen („Tiere/Hund“).
- **KI-Tags loswerden:** den Eltern-Tag „KI-Tags“ in digiKam löschen und die Metadaten schreiben lassen – oder unter
  „Sicherungen“ einen ganzen Lauf rückgängig machen.
- **Einheitliche Schreibweise:** Uneinheitliche eigene Tags (z. B. „HOMAG“ und „Homag“) im Tag-Editor mit
  „Ersetzen …“ zusammenführen – oder ein eigenes Synonym eintragen und „Eigene Synonyme auch auf vorhandene Tags
  anwenden“ einschalten ([Schlagwörter und Bibliotheken](09_Schlagwoerter.md)). Sonst schreibt Fotiqueta eigene Tags
  nie um.
- **Umbenennen:** digiKam sieht umbenannte Dateien als neue Bilder – Tags und Beschreibungen kommen aus den
  Dateien selbst.

---
