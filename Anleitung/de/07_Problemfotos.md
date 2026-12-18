# Fotiqueta – Problemfotos

*Teil 07 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Fenster „Problemfotos“

Das Fenster sammelt alle Fotos, die man sich ansehen sollte – aus **allen** Läufen im Bilderordner, nicht nur dem
letzten. Zu öffnen über **Problemfotos** in der Aktionsleiste von „Fotos taggen“ oder über **Problemfotos ansehen (N)**
in der Zusammenfassung am Laufende.

Auch Vergleichsläufe liefern Befunde (unter dem Foto steht dann ein blaues Schild „Vergleichsmodus – das Foto wurde
nicht verändert“). Ein Vergleichslauf fügt Befunde nur
hinzu; erst ein schreibender Lauf nimmt ein in Ordnung gebrachtes Foto wieder aus der Liste. „Nur analysieren“ prüft
die Fotos nicht und liefert keine Befunde.

| Bereich | Inhalt |
|---|---|
| Kopf | „N Fotos zum Ansehen“, Zeitpunkt des letzten Befunds, Häkchen **Abgehakte Fotos wieder einblenden**. |
| Filter | Knöpfe je Grund mit Anzahl: **Alle**, **Fehler**, **Ohne KI** (zu dunkel, zu hell, einfarbig, völlig unscharf), **Zu wenige Tags**, **Nur Hauptkategorien**, **Unscharf**. Gründe ohne Fotos sind ausgegraut. |
| Fotos zum Ansehen (links) | Nach Grund gruppiert, darunter die Ordner als Baum mit blauem Ordnersymbol und darin nur noch der Dateiname. Ebenen mit nur einem Unterordner werden zusammengefasst (z. B. `2026\11`, darunter 23, 26, 27). Spalte **Lauf vom** mit dem Datum des Befunds. Sind Zeilen breiter als die Liste, erscheint unten ein waagrechter Rollbalken. |
| Vorschau (rechts) | Das markierte Foto, darunter farbige Schilder (siehe unten), dann Dateiname, Beschreibung, Tags und Modell. |

| Knopf / Taste | Wirkung |
|---|---|
| Öffnen (Doppelklick in der Liste oder auf das Vorschaubild) | Foto im Standard-Bildprogramm öffnen. |
| Im Explorer zeigen | Ordner öffnen und das Foto darin markieren. |
| Neu taggen | Nur die markierten Fotos neu taggen – auch wenn sie schon getaggt sind (mit Sicherung und eigenem Bericht; unter „Sicherungen“ als Art „Problemfotos neu taggen“). Geht nicht, wenn die KI ausgeschaltet ist. |
| Tag-Editor | Öffnet den Tag-Editor für den Ordner des markierten Fotos – das Foto ist dort schon ausgewählt. So ergänzen Sie fehlende Tags (z. B. bei „Zu wenige Tags“) gleich von Hand, statt neu zu taggen ([Tag-Editor](06_Tag_Editor.md)). |
| Als geprüft abhaken (Leertaste) | Das Foto wird nicht mehr gemeldet. Mit „Abgehakte Fotos wieder einblenden“ erscheinen sie grau mit „✓ geprüft“. |
| In den Papierkorb (Entf) | Nach Rückfrage in den Windows-Papierkorb (wiederherstellbar). |
| Neu einlesen, Schließen (Esc) | |
| Strg/Umschalt+Klick | Mehrere Fotos markieren. |

| Grund | Bedeutung und was tun |
|---|---|
| Fehler KI / Fehler Bild / Fehler Schreiben | Die KI antwortete nicht verwertbar, das Bild ließ sich nicht lesen oder nicht schreiben. Meist hilft **Neu taggen**; bleibt der Fehler, siehe [Fehlerbehebung](14_Hilfe.md). |
| Übersprungen (zu dunkel / zu hell / einfarbig / völlig unscharf) | Ohne KI übersprungen – meist versehentliche Aufnahmen. Ansehen, dann abhaken oder in den Papierkorb. |
| Übersprungen (zu wenige KI-Tags) | Die KI fand weniger brauchbare Tags als die Mindestzahl, auch nach einer Nachfrage; das Foto blieb unverändert, weil es schon KI-Tags hatte oder gar kein Tag übrig blieb. Mit **Tag-Editor** selbst taggen oder mit einem anderen Modell neu taggen. |
| KI nennt fast nur Hauptkategorien | Auch nach einer Nachfrage kaum Konkretes („Natur, Landschaft, Urlaub“). Im Tag-Editor ergänzen. |
| Möglicherweise unscharf | Trotzdem getaggt, nur ein Hinweis mit Schärfewert – gewollte Unschärfe (Nebel, Nacht) ist ebenfalls dabei. |

### Die Schilder unter dem Foto (Ampel)

| Schild | Bedeutung |
|---|---|
| 🔴 rot | Der **Grund**, warum das Foto in der Liste steht – passend zur Gruppe links, z. B. „Übersprungen (zu wenige KI-Tags: 2, mindestens 3)“. Ist die Schärfe selbst der Grund, steht der Messwert mit dabei: „möglicherweise unscharf – Schärfe: 64 (Grenze 180)“. |
| 🟡 gelb | Eine **weitere Schwäche**: Die Schärfe liegt unter der Grenze, obwohl das Foto aus einem anderen Grund in der Liste steht. |
| 🟢 grün | Die Schärfe passt („scharf genug“). Ohne Messwert gibt es kein Schärfe-Schild. |
| 🔵 blau | Reine Information: Der Befund stammt aus einem Vergleichslauf, das Foto wurde nicht verändert. |

**Fenstergröße:** Wird das Fenster kleiner gezogen, schrumpfen Liste und Vorschau gemeinsam, das Foto wird kleiner.
Schmaler als die Knopfleiste lässt sich das Fenster nicht ziehen. Den Trenner zwischen Liste und Vorschau können Sie
verschieben; das Verhältnis bleibt danach erhalten.

Die Befunde und die Häkchen „geprüft“ stehen dauerhaft in `_Fotiqueta_Problemfotos.json` im Bilderordner
([Ergebnisse prüfen und Fehlerbehebung](14_Hilfe.md)); nicht mehr vorhandene Fotos fallen von selbst heraus.

---
