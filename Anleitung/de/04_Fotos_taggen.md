# Fotiqueta – Fotos taggen

*Teil 04 der Anleitung · Stand: Version V26.12.08 · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Fotos taggen“ – Unterreiter „Durchlauf“

Die Seite „Fotos taggen“ ist der Kern von Fotiqueta: Hier wählen Sie den **Modus**, prüfen die Optionen in vier
Unterreitern und starten den Lauf. Aufbau, Aktionsleiste, Statuswerte und Protokoll beschreibt
[Oberfläche](03_Oberflaeche.md); dieser Teil erklärt den Modus und den Unterreiter **Durchlauf**. Die anderen
Unterreiter: [KI & Kontext](10_KI.md), [Schlagwörter](09_Schlagwoerter.md), [Metadaten](08_Metadaten_schreiben.md).

### Modus

| Modus | Wirkung |
|---|---|
| **Normaler Durchlauf** | Die KI analysiert, Tags und Beschreibung werden geschrieben – **immer mit Sicherung**, jeder Lauf lässt sich unter „Sicherungen“ zurücknehmen. Schild rechts: grün „Sicherung aktiv · rückgängig möglich“. |
| **Vergleichsmodus** | Die KI analysiert, die Ergebnisse landen nur im Bericht und in `_Modellvergleich_Uebersicht.csv`. **Die Fotos bleiben unverändert.** Je Modell einen Lauf machen. Unter „Ablauf“ optional eine **Bezeichnung**, z. B. „ohne Vorlage“ – um Einstellungen mit demselben Modell zu vergleichen. |
| **Nur analysieren** | Zählt nur, welche Fotos schon Tags haben, und schreibt einen Bericht. **Nichts wird verändert**, ein KI-Server wird nicht gebraucht. Ist unter „Technik & System“ **„Ohne KI“** gewählt, ist das der einzige mögliche Modus – die beiden anderen sind dann ausgegraut. Die Optionen zum Überspringen und die Ortsdaten sind dabei ausgegraut – sie wirken nur, wenn die KI die Fotos ansieht. |

Was im gewählten Modus nicht wirken kann, ist ausgegraut – z. B. die Bezeichnung außerhalb des Vergleichsmodus.

### Ablauf

| Einstellung | Wirkung / Empfehlung |
|---|---|
| Vergleichsmodus: Bezeichnung (optional) | Nur im Vergleichsmodus: Zusatz zum Modellnamen in der Vergleichsübersicht. |
| Probelauf: nach [N] verarbeiteten Bildern stoppen | Beim ersten Start **an** mit 3 Bildern. Gezählt werden tatsächlich bearbeitete Fotos (im Vergleichsmodus analysierte); übersprungene zählen nicht. Für den ganzen Ordner ausschalten. |
| Am Ende den Rechner herunterfahren | Für lange Läufe über Nacht. Gilt **nur für den nächsten Lauf** (wird nicht gespeichert). Heruntergefahren wird nur nach einem normal beendeten Lauf – nicht, wenn Sie selbst *Stoppen* drücken – mit **2 Minuten Vorwarnung** und dem Knopf **Herunterfahren abbrechen** (danach erscheint die Zusammenfassung). Ergebnis und Bericht sind gespeichert; lädt OneDrive noch hoch, geht das beim nächsten Start weiter. |
| Zeile „Gesichter werden (nicht) mitgesucht · ändern …“ | Zeigt, ob nach dem letzten Foto die Gesichter gesucht werden – passend zum Modus. Eingestellt wird das auf der Seite „Gesichter“ („ändern …“ führt dorthin, [Gesichter](05_Gesichter.md)). |

### Welche Bilder überspringen?

| Einstellung | Wirkung / Empfehlung |
|---|---|
| **Schon mit diesem KI-Modell getaggte Bilder überspringen** | Standard: an. Ein erneuter Lauf mit demselben Modell liefert nur andere, nicht bessere Tags. Mit einem neuen Modell werden die Fotos automatisch neu getaggt ([KI & Kontext, Modelle, Technik](10_KI.md)). Ausschalten, wenn geänderte Synonyme oder Regeln auf schon getaggte Fotos wirken sollen. Im Vergleichsmodus ausgegraut: Ein Vergleich prüft absichtlich auch Fotos, die mit diesem Modell schon getaggt sind. |
| Alle bereits getaggten Bilder überspringen | Fotos mit Tags oder Beschreibung (auch aus anderen Programmen) werden ausgelassen – Personen allein zählen nicht (steht im Hinweis am Häkchen). Für Nachträge neuer Fotos. |
| Alle von Fotiqueta bearbeiteten Bilder überspringen | Zum Fortsetzen nach einem Abbruch. |
| **Fast schwarze, weiße, einfarbige oder völlig unscharfe Bilder ohne KI überspringen** | Standard: an. Vor der KI wird jedes Foto kurz technisch geprüft. Versehentliche Aufnahmen (z. B. in der Tasche ausgelöst, Finger vor der Linse) bleiben unverändert, landen bei den Problemfotos und zählen nicht als KI-Fehler. |
| **Möglicherweise unscharfe Bilder melden** + **Grenze** | Standard: an, Grenze 180. Unscharfe Fotos werden trotzdem getaggt, aber im Bericht und bei den Problemfotos genannt – mit ihrem Schärfewert. Gewollte Unschärfe (Nebel, Nacht, Hintergrund) kann ebenfalls gemeldet werden. Höhere Grenze = mehr Meldungen. |

Sehr große Fotos (z. B. 200 Megapixel aus neuen Handys) werden normal verarbeitet und dafür verkleinert eingelesen.

### Feste Tags & Ort je Ordner

Manches weiß nur der Fotograf: was auf den Fotos eines Ordners zu sehen ist („Waller“, nicht „Karpfen“), zu welchem
Anlass sie entstanden sind oder wo, wenn die Kamera kein GPS hatte. Dafür gibt es zwei Knöpfe:

- **Feste Tags & Ort …** öffnet einen kleinen Dialog für einen Ordner – schnell, wenn Sie nur einen Ordner
  vorbereiten wollen.
- **Tag-Editor …** öffnet den Tag-Editor; dort stehen dieselben Angaben neben dem Ordnerbaum, und Sie sehen die
  Fotos dazu ([Tag-Editor](06_Tag_Editor.md)).

| Feld | Wirkung |
|---|---|
| Feste Tags (mit Komma) | Kommen in **jedes** Foto des Ordners, egal was die KI meint – als Ihre eigenen Tags (sie stehen nicht im KI-Protokoll und werden von „Frühere KI-Tags ersetzen“ nicht entfernt). Auch in die Tagliste der Hierarchie (TagsList), wenn das Foto eine hat. Synonyme und unerwünschte Wörter gelten für sie nicht – sie werden genau so geschrieben. |
| Ort / Bundesland / Land | Wird wie ein über OpenStreetMap ermittelter Ort geschrieben (Ortsfelder und Ortstags) – **nur bei Fotos ohne GPS**; echte Koordinaten haben Vorrang. Geht nicht ins Internet und gilt deshalb auch bei abgeschalteter Ortsauflösung. |

- **Gilt für den Ordner und alle Unterordner**, auch bei späteren Läufen. Ein Unterordner kann eigene Angaben haben;
  je Feld gewinnt die nächstgelegene Angabe (z. B. eigene Tags im Unterordner, Ort vom Oberordner).
- **Beides geht auch als Hinweis an die KI** – sie schreibt dann eher „Waller“ in Tags und Beschreibung. Im Test mit
  einem Ordner voller Wallerfotos schrieb ein Modell ohne Hinweis bei 27 Fotos „Karpfen“, mit Hinweis noch bei 7.
- Im Dialog gilt nur, was in der Liste unten steht – Eingaben erst mit **Speichern** übernehmen. Beim Schließen oder
  beim Wechsel des Ordners mit ungespeicherten Eingaben fragt der Dialog nach. **Markierte Angaben entfernen** geht nur,
  wenn in der Liste ein Eintrag markiert ist.
- **Ändern und Entfernen:** Nimmt man einen festen Tag aus den Angaben heraus (oder entfernt die Angaben ganz),
  entfernt der **nächste Lauf** über diese Fotos genau diesen Tag wieder – nur Tags, die nachweislich aus den Angaben
  stammen; Ihre eigenen Tags bleiben. Sofort geht es im Tag-Editor.
- Gespeichert als kleine Datei `_Fotiqueta_Ordner.json` im jeweiligen Ordner
  ([Ergebnisse prüfen und Fehlerbehebung](14_Hilfe.md)). Der Laufbeginn listet die Ordner mit Angaben, die
  Start-Rückfrage nennt sie.
- **Personen** lieber über die Gesichtserkennung benennen ([Gesichter](05_Gesichter.md)) statt als festen Tag. Der
  Ordnername geht weiterhin als Hinweis an die KI – ein Ordner „Max Waller“ kann als Personenname gelesen werden.

### Ortsdaten (GPS & OpenStreetMap)

| Einstellung | Wirkung / Empfehlung |
|---|---|
| GPS-Koordinaten in Ortsnamen umwandeln | Ort, Bundesland, Land als Tags. **Sendet die Koordinaten an OpenStreetMap.** Aus = alles bleibt lokal. Fotos mit den Platzhalter-Koordinaten 0, 0 (manche Apps und Messenger) gelten als „ohne GPS“ – dafür wird nichts gesendet. |
| *(Sprache der Ortsnamen)* | Ortsnamen kommen in der **Sprache der Tags** („Oberösterreich“ bei Deutsch, „Upper Austria“ bei Englisch, „Alta Austria“ bei Spanisch). Wechselt man die Sprache der Tags, stehen in einem schon getaggten Bestand danach beide Formen nebeneinander – vorhandene Ortstags bleiben, wie sie sind. |
| Vorsilben entfernen | Mit Komma getrennt. Standard: „Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde“ – z. B. „Marktgemeinde Musterdorf“ → „Musterdorf“, „Parroquia San José“ → „San José“. Nur ganze Wörter am Anfang („Gemeindeberg“ bleibt). |
| Abschalten nach Fehlern in Folge | Schutz bei Ausfall von OpenStreetMap (0 = nie). |

## Start, Rückfrage und Zusammenfassung

**Vor einem schreibenden Lauf** fragt Fotiqueta nach – **nur** beim normalen Durchlauf; im Vergleichsmodus und bei
„Nur analysieren“ wird nichts geschrieben, daher kommt dort keine Rückfrage. Sie ist bewusst kurz: oben grün
**„SICHERUNG IST AN“**, darunter der **Ordner** (gekürzt, der volle Pfad erscheint beim Darüberfahren) und eine Liste
mit Haken – **✓** an, **–** aus: Probelauf (wenn an), Ortsnamen aus GPS, Gesichter und Tiere mitsuchen, **alles, was
vorhandene Inhalte ändert** (frühere KI-Tags und Beschreibungen ersetzen, Unerwünschte und Synonyme auch auf vorhandene
Tags, Alle Tags ersetzen), feste Tags & Ort je Ordner (wenn welche gelten),
Herunterfahren (wenn an); Überspring-Optionen nur, wenn sie vom Standard abweichen. Dann die **Sprache der Tags**. Ist **„ALLE vorhandenen Tags ersetzen“** an, steht zusätzlich ein roter Kasten darunter. Hat ein neuer Ordner
noch unsaubere Dateinamen („(1)“, Leerzeichen), steht dort ein gelber **Tipp** mit dem Knopf **„Zuerst Ordner
bereinigen“**. Knöpfe: **Starten** (vorausgewählt), ggf. **Zuerst Ordner bereinigen**, **Abbrechen**.

Ohne Sicherung startet Fotiqueta nie. „ALLE vorhandenen Tags ersetzen“ startet nur mit Sicherungsordner, weil es auch
Ihre eigenen Tags entfernt ([Metadaten schreiben](08_Metadaten_schreiben.md)).

**Am Ende jedes Laufs** erscheint die Zusammenfassung: Dauer, Ergebnis (z. B. „Aktualisiert: 12, Übersprungen: 3“),
wie sich der Lauf rückgängig machen lässt, Ort und der Name des Berichts. Was zu tun ist, zeigen farbige Kästen und
Schilder in Ampelfarben:

| Farbe | Bedeutung |
|---|---|
| 🔴 rot | **Fotos mit Fehler** (KI-, Bild- oder Schreibfehler) bzw. ein **Abbruch** – die Liste mit Grund steht am Ende der Ausgabe. |
| 🟡 gelb | **Bitte ansehen** (z. B. zu wenige Tags, möglicherweise unscharf – ohne die Fehler, die stehen schon rot darüber) und Hinweise der **Rechtschreibprüfung**. |
| 🟢 grün | **Ohne Fehler abgeschlossen** – nur, wenn es weder Fehler noch etwas zum Ansehen gab und der Lauf nicht gestoppt wurde. |
| 🔵 blau | Information, z. B. „Vergleichsmodus – es wurden keine Fotos verändert“ oder „Lauf gestoppt nach …“ – ein Stopp ist keine Warnung; gelb oder rot wird es nur, wenn es etwas anzusehen gibt oder Fehler auftraten. Nach dem Schließen der Meldung steht unten wieder „Bereit.“; wählen Sie einen anderen Bilderordner, werden auch die Zahlen und die Ausgabe des letzten Laufs geleert. |

Gibt es Problemfotos, ist **„Problemfotos ansehen (N)“** der hervorgehobene Knopf; daneben **Bericht öffnen** und
**OK**. Nach einem Vergleichslauf öffnet **Vergleich öffnen** die Vergleichstabelle. Bei Fehlern oder einem Abbruch ist die Überschrift rot.

## Empfohlener Arbeitsablauf

1. **Fotoverwaltung schließen** (z. B. digiKam). KI-Server starten (LM Studio: Modell laden, Server einschalten).
2. In Fotiqueta Bilderordner und Modell wählen, **Prüfen**. Der Sicherungsordner ist vorbelegt
   (`Fotiqueta_Sicherung` im Benutzerordner); ändern unter „Technik & System“.
3. **Ordner bereinigen** – vor dem ersten Taggen ([Ordner bereinigen](12_Ordner_bereinigen.md)).
4. **Gute Vorgaben machen:** feste Tags & Ort für Ordner, deren Anlass, Tierart oder Ort Sie kennen; einzelne Fotos im
   Tag-Editor. Aussagekräftige Ordnernamen („Waller Donau“) helfen der KI ebenfalls.
5. **Probelauf im Vergleichsmodus**, z. B. 50 Fotos – nichts wird verändert. Ergebnis mit *Bericht öffnen* bzw.
   *Vergleich öffnen* ansehen.
6. Passt es: **Normaler Durchlauf**, Probelauf mit z. B. 20 Fotos – jetzt wird geschrieben.
7. Stichproben ansehen. Passt alles: Probelauf aus, den ganzen Ordner taggen.
8. **Problemfotos** ansehen, im **Tag-Editor** nachbessern, unter **Gesichter zuordnen** bzw. **Tiere zuordnen**
   die Vorschläge bestätigen und **In Fotos schreiben**.
9. In Ihrer Fotoverwaltung die **Metadaten aus den Dateien neu einlesen** ([Ihre Fotoverwaltung](13_digiKam.md)).

> **Neue Fotos später nachtaggen:** einfach erneut laufen lassen – „Schon mit diesem KI-Modell getaggte Bilder
> überspringen“ lässt bereits getaggte Fotos aus. Wer nur ganz leere Fotos will: „Alle bereits getaggten Bilder
> überspringen“ einschalten.

---
