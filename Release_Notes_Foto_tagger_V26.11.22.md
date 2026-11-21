# Foto-Tagger V26.11.22

**Release-Notes – aktuelle Version und Entwicklungsverlauf**

## Über diese Version

**V26.11.22** ist eine Wartungsversion, freigegeben am **22. November 2026**. Sie behebt vier seltene Randfälle
beim Zurücknehmen und Umbenennen, in denen Fotos, Sicherungen und KI-Protokoll nicht mehr zusammenpassen
konnten – gefunden bei einer gründlichen externen Prüfung und mit eigenen Tests nachgewiesen. Dazu kommen zwei
Korrekturen bei den Schlagwörtern aus echten Läufen (Personen ohne Gesichtsrahmen, kein Tag-Verlust beim Weglassen
allgemeiner Begriffe). Neue Funktionen
gibt es bewusst keine. Einstellungen, Bibliotheken, KI-Protokolle und Sicherungen früherer Versionen werden
unverändert weiterverwendet. **Ein Update wird allen Nutzern empfohlen.**

Die Versionsnummer ist das Freigabedatum im Format **JJ.MM.TT** – spätere Versionen sind dadurch sofort zeitlich
einzuordnen und sortieren sich richtig.

> **Was der Foto-Tagger macht:** Ein lokales KI-Modell (LM Studio) sieht sich jedes Foto an und schlägt
> Stichwörter und eine kurze deutsche Beschreibung vor. Der Foto-Tagger bereinigt diese Vorschläge, ergänzt den
> Aufnahmeort aus GPS-Daten und schreibt alles mit ExifTool in XMP und IPTC – sichtbar in digiKam und vielen
> Bildprogrammen. **Alles läuft lokal**; einzige Ausnahme ist die Ortsauflösung über OpenStreetMap (abschaltbar).

## Neu in V26.11.22 (gegenüber V26.11.21)

### Behobene Fehler (Datenintegrität)

| Fall | Vorher | Jetzt |
|---|---|---|
| Journal beim Zurücknehmen gesperrt (z. B. durch OneDrive) | Die Sperre wurde übergangen. Beim nächsten Start setzte das liegengebliebene Journal den Stand **nach** dem Lauf wieder ins KI-Protokoll – obwohl der Lauf als zurückgenommen galt. | Das Journal wird mit zurückgesetzt (3 Versuche). Gelingt das nicht, gibt es eine Fehlermeldung und der Lauf gilt nicht als zurückgenommen; einfach wiederholen. |
| Fotos mit sehr langem Pfad (über 260 Zeichen) | Die Sicherung war vorhanden, aber das Foto galt als „nicht mehr an diesem Ort“ und wurde nicht zurückgesetzt. | Werden wie alle anderen erkannt und zurückgesetzt. |
| Lauf zurücknehmen, ein Foto fehlt inzwischen | Der Lauf wurde trotzdem als „zurückgenommen“ markiert – damit waren ältere Läufe derselben Fotos zum Zurücknehmen frei. | Nur vollständig zurückgenommene Läufe werden markiert. |
| „Letzte Umbenennung rückgängig“, alter Name inzwischen belegt | Das Foto blieb beim neuen Namen, das KI-Protokoll wurde aber komplett zurückgesetzt: Die Tags zeigten auf die **fremde** Datei mit dem alten Namen, Einträge späterer Läufe gingen verloren. | Nur die Einträge tatsächlich zurückbenannter Fotos werden umgestellt. Übersprungene Fotos bleiben samt Eintrag beim neuen Namen und können später zurückbenannt werden. |

### Weitere Änderungen

| Bereich | Änderung |
|---|---|
| Allgemeine Begriffe | Lieferte die KI bei einem neuen Lauf einen allgemeineren Begriff als beim letzten Mal (z. B. „Fahrzeug“ statt „Auto“), gingen beide verloren: „Fahrzeug“ wurde wegen des alten „Auto“ weggelassen, „Auto“ als alter KI-Tag entfernt. Jetzt zählen beim Weglassen nur Tags, die im Foto bleiben. |
| Personen ohne Gesichtsrahmen | Wurde eine Person in digiKam ohne markiertes Gesicht zugewiesen (nur „People/Name“), galt ihr Name bisher wie ein Sach-Tag: Das Bild zählte als „bereits getaggt“, und der Name konnte in die Vorlage-Liste für die KI geraten. Jetzt werden solche Personen – wie Gesichter – nie als Schlagwort behandelt, auch in der Lightroom-Hierarchie und bei vielen Personen auf einem Bild. |
| Doppelstart-Schutz | Lässt er sich nicht einrichten (z. B. Temp-Ordner ohne Schreibrecht), bricht ein schreibender Lauf jetzt mit klarer Meldung ab, statt ungeschützt weiterzulaufen. Analysieren und Vergleichsmodus laufen weiter. |
| KI-Tags | Typografische Anführungszeichen am Rand („…“, ‚…‘, «…») werden entfernt – vorher wurde ein solcher Tag ganz verworfen. |
| EXE bauen | `requirements-build.txt` mit den erprobten Paketversionen; `EXE_erstellen.bat` installiert genau diese statt jeweils der neuesten – der Bau bleibt reproduzierbar. |
| Tests | Neue Regressionstests für alle oben genannten Fälle (u. a. gesperrtes Journal, Pfad über 260 Zeichen, belegter Name beim Rückgängigmachen) und 25 Prüfungen der Namensregeln beim Umbenennen (Groß-/Kleinschreibung, Zählerreihen). Gegen V26.11.21 schlagen die neuen Tests fehl – die Fehler waren also echt. |
| Kleinigkeiten | Dateien der Umbenennungs-Sicherung werden sofort geschlossen; Kopf der Test-Gesamtdatei aktualisiert. |

## Neu in V26.11.21 (gegenüber V26.11.20)

### Das Wichtigste in Kürze

- **Sicherer schreiben und zurücknehmen:** Zeitlimit für ExifTool, Sicherungen bleiben nach Schreibfehlern
  erhalten, ein Lauf gilt erst als zurückgenommen, wenn auch das KI-Protokoll stimmt.
- **Sicherungen verwalten:** „Alle markieren“ auch bei den Läufen (nochmals drücken = Auswahl aufheben),
  einzelne Einträge per Klick abwählen, beim Wiederherstellen Wahl zwischen ältester und neuester Sicherung.
- **Hilfe direkt im Programm:** Links zu Anleitung und Release-Notes, „Nach Updates suchen“ über GitHub.
- **Besser lesbar:** Zeilenumbruch in der Ausgabe, Spalten und Fenster passen sich der Windows-Skalierung an.

### Sicherheit und Robustheit

| Bereich | Änderung |
|---|---|
| Rückgängig machen | Lässt sich das KI-Protokoll nicht schreiben (z. B. weil OneDrive es gerade synchronisiert), gibt es bis zu 3 Versuche. Gelingt es nicht, wird das als Fehler gemeldet und der Lauf **nicht** als „zurückgenommen“ markiert – vorher konnten Fotos und Protokoll dann auseinanderlaufen. Ein zweites Zurücknehmen ist gefahrlos. |
| ExifTool-Zeitlimit | Das Schreiben eines Fotos darf höchstens 120 Sekunden dauern. Danach wird ExifTool samt Unterprozess beendet, das Foto zählt als „Fehler beim Schreiben“ und der Lauf geht weiter – vorher konnte ein hängendes Laufwerk den Lauf unbegrenzt anhalten. Eine halb geschriebene Zwischendatei wird entfernt. Das Einlesen ganzer Ordner hat bewusst kein Limit. |
| Sicherung nach Schreibfehler | Bleibt jetzt erhalten (vorher verworfen). Nach einem abgebrochenen Schreibvorgang ist so immer der Stand vorher wiederherstellbar. |
| KI-Anfrage | Ohne festes Antwortformat wird nur noch wiederholt, wenn LM Studio genau dieses ablehnt. Andere Fehler (falsches Modell, kein Bildverständnis) werden direkt gemeldet. |

Bewusst **nicht** übernommen wurden aus der Prüfung: Prüfsummen für jede Sicherung (würden jeden Lauf bremsen; die
Größenprüfung erkennt unvollständige Kopien) und eine eigene Bild-Fähigkeitsprüfung der Modelle (ein Modell ohne
Bildverständnis führt sofort zu „Fehler KI“, nach 5 in Folge bricht der Lauf ab).

### Oberfläche

| Bereich | Änderung |
|---|---|
| Kopfbereich | Ohne Überschrift; rechts die Links **Anleitung** und **Release Notes** (öffnen das PDF neben dem Programm, sonst die Fassung auf GitHub) und **Nach Updates suchen** (fragt nur auf Klick bei GitHub nach; übertragen wird nur die Programmkennung). |
| Reiter | „Dateinamen“ heißt jetzt **„Dateinamen bereinigen“**. Reiterschrift so groß wie die übrige Oberfläche. |
| Fenster | Die Mindestbreite wird aus der tatsächlichen Schrift berechnet – Reiter, Links und Knöpfe bleiben auch bei 125/150 % Windows-Skalierung vollständig sichtbar. |
| Ausgabe | Lange Zeilen werden umgebrochen und eingerückt; kein Querscrollen mehr. |
| Sicherungen verwalten | Spalten „Lauf vom“, „Größe“, „Gesichert in“ und „Status“ breit genug für Datum, Uhrzeit und „zurückgenommen am …“. |
| | **Alle markieren** in beiden Ansichten; sind alle markiert, heißt der Knopf **Auswahl aufheben**. |
| | Ein Klick markiert einen Eintrag oder hebt die Markierung auf – zum Aussortieren nach „Alle markieren“. Umschalt- und Strg-Klick wie gewohnt. |
| | Einzelne Fotos mit mehreren markierten Sicherungen: Auswahl **Älteste Sicherung** (meist das Original) / **Neueste Sicherung** / **Abbrechen** statt Abbruch mit Hinweis. |
| | Rückfrage beim Zurücknehmen mehrerer Läufe zählt jedes Foto nur einmal, z. B. „6 Foto(s) (9 Sicherungen)“. |

### Sonstiges

| Bereich | Änderung |
|---|---|
| EXE_erstellen.bat | Am Ende Auswahl **S** = Foto-Tagger starten, **O** = Ordner öffnen, **N** = beenden (nach 60 s automatisch); kein Explorer-Fenster und kein „beliebige Taste“ mehr. |
| Anleitung | Reiter „Dateinamen bereinigen“ ausführlich: betroffene Dateitypen, alle Regeln, Umgang mit Sonderzeichen, Duplikate. |

## V26.11.20 – Das Wichtigste in Kürze

- **Sicherungen verwalten:** neuer Reiter. Ganze Läufe lassen sich rückgängig machen – Fotos *und* KI-Protokoll.
- **Bibliotheken:** Synonyme, Marken, unerwünschte Tags und die **Regeln für die KI** liegen als bearbeitbare
  Textdateien vor – auch als Grundlage für weitere Sprachen.
- **Weniger wechselnde Tags:** Temperatur 0 als Standard und „Schon mit diesem KI-Modell getaggte Bilder
  überspringen“.
- **Richtiges Modell im Protokoll:** Vermerkt wird das Modell, das tatsächlich geantwortet hat.
  Embedding-Modelle sind nicht mehr wählbar.
- **Bessere Tags:** keine allgemeinen Begriffe neben genaueren, Einzahl/Mehrzahl und Schreibweise passend zu den
  eigenen Tags.
- **Einstellungen sichern und laden**, Zurücksetzen nur noch mit automatischer Sicherung.

## Neu in V26.11.20 (gegenüber v15)

### Freigabe und Paket

| Bereich | Änderung |
|---|---|
| Versionsnummer | Fenstertitel „Foto_tagger V26.11.20“, im Programm als VERSION = "26.11.20". |
| Dateinamen | Die Programmdatei heißt `Foto_tagger_kern.py` (statt Foto_tagger_v15.py) und bleibt bei künftigen Versionen gleich. |
| Keine persönlichen Voreinstellungen | Vorgeschlagener Bilderordner ist „Bilder“ des angemeldeten Windows-Benutzers; Beispiel- und Testdaten verwenden nur neutrale Namen. |
| Dokumentation | Neue Anleitung mit Screenshots der Version V26.11.20 und diese Release-Notes. |

### Oberfläche

| Bereich | Änderung |
|---|---|
| Reiter | Größer und farbig: der aktive dunkelblau mit weißer, fetter Schrift, die übrigen hellblau. Reihenfolge: Lauf, Schreiben & Sicherung, digiKam & Vokabular, KI & Programme, Sicherungen verwalten, Dateinamen. |
| Start und Stopp | Nur im Reiter „Lauf“. Start **blau**, Stoppen rot, gesperrt grau – immer nur einer farbig. |
| Fortschritt und Ausgabe | Stehen gemeinsam unter allen Reitern. |
| Fenster | Öffnet 1200 Pixel breit und so hoch, dass die Ausgabe sichtbar bleibt (auch bei 150 % Skalierung). |
| Abschlusszeile | „… ohne Fehler abgeschlossen“; erfolgreiche Teile grün, Fehler rot, der Rest blau. |
| Einstellungen ▾ | Einstellungen sichern, laden, automatische Sicherungen (höchstens 20) und „Alle Einstellungen zurücksetzen“ – das sichert vorher automatisch. |
| Reiter „Dateinamen“ | Fest eingebaut, ganz rechts. Behoben: Nach „Plan erstellen“ war keine Ausgabe zu sehen. Der Plan meldet die Anzahl der Dateien. |
| Reiter „KI & Programme“ | Feld „Eigene Regeln für die KI“ und Zeile „Bibliotheken“ mit Knopf „Bibliotheken öffnen“. |

### Reiter „Sicherungen verwalten“ (neu)

- Ersetzt das Zurückkopieren von Hand.
- **Sicherung je Lauf:** Vor jedem Lauf wird der Stand der geänderten Fotos samt KI-Protokoll-Eintrag gesichert.
- **Ansicht „Läufe“:** einen ganzen Lauf rückgängig machen oder löschen. Rückgängig nimmt Fotos *und*
  KI-Protokoll zurück, neuester Lauf zuerst. Gesperrt, wenn ein späterer Lauf dieselben Fotos geändert hat.
- **Ansicht „Einzelne Fotos“** mit Filter „Alle / Nur mit Foto / Nur ohne Foto (verwaist)“.
- Löschen in den Papierkorb, mit Anzahl der Fotos und Größe je Lauf
  (z. B. „Lauf 19.11.2026 16:32 gelöscht mit 34527 Fotos“).
- Pfade über 260 Zeichen werden unterstützt.

### Bibliotheken

Ordner `%APPDATA%\Foto_tagger\Bibliotheken`, Knopf „Bibliotheken öffnen“ in den Reitern „digiKam & Vokabular“
und „KI & Programme“.

| Datei | Inhalt |
|---|---|
| `Synonyme_Deutsch.txt` | Mehrzahl, englische Wörter, gleiche Bedeutung → ein Begriff (`alt = neu`) |
| `Marken.txt` | Marken in offizieller Schreibweise |
| `Unerwuenschte_Tags_Deutsch.txt` | Füllwörter ohne Suchwert |
| `KI_Regeln_Deutsch.txt` | Regeln für die KI, eine pro Zeile, Reihenfolge = Nummerierung in der Anfrage |

- Mit jedem Texteditor bearbeitbar, auch während eines Laufs (wirkt ab dem nächsten Lauf).
- `#` vor einer Zeile schaltet einen Eintrag ab; er kommt bei Updates nicht wieder.
- Neue Programmversionen ergänzen nur **fehlende** Einträge, eigene Änderungen bleiben.
- Weitere Dateien einfach dazulegen, z. B. `KI_Regeln_Englisch.txt` oder eine Synonymliste von jemand anderem.
- In der Oberfläche stehen nur noch **eigene** Einträge; sie haben Vorrang vor den Bibliotheken.

### KI-Tags

| Verbesserung | Beispiel |
|---|---|
| Allgemeine Begriffe weglassen, wenn ein genauerer da ist | kein „Fahrzeug“ neben „LKW“, kein „Rohr“ neben „Kanalrohr“, keine „Wanderung“ neben „Winterwanderung“ (Hinweis in der CSV) |
| Regel „Dokument“ | nur für abfotografiertes Papier, Formulare, Belege oder Text |
| Neue Synonyme | Moos, Künstliche Intelligenz, Mehrzahl-Formen (Paletten, Rohre, Regale), Werkshalle → Werkhalle |
| Einzahl/Mehrzahl an eigene Tags angleichen – in beide Richtungen | „Lagerregale“ → eigenes „Lagerregal“; „Brett“ → eigenes „Bretter“ |
| Mehrere Schreibweisen in den eigenen Tags | Es gilt die häufigste. Ein eigenes Synonym gilt immer genau so, wie es eingetragen ist, z. B. `homag = HOMAG`. |

### Gleichbleibende Ergebnisse

- **Temperatur 0** ist der neue Standard (vorher 0,2). Eine gespeicherte 0,2 wird einmalig umgestellt, ein selbst
  gewählter anderer Wert bleibt.
- **„Schon mit diesem KI-Modell getaggte Bilder überspringen“** (Standard: an). Das KI-Protokoll merkt sich das
  Modell je Foto.
- **„Vom Foto-Tagger geschriebene Beschreibungen ersetzen“:** für den Wechsel auf ein besseres Modell. Eigene
  Beschreibungen bleiben immer.

### Modell

- Ins KI-Protokoll und in die CSV-Spalte „Modell“ kommt das Modell, das laut LM Studio **tatsächlich geantwortet**
  hat. Bei einer Abweichung gibt es einen Hinweis in der CSV und eine Warnung in der Ausgabe.
- **Embedding-Modelle** (z. B. „text-embedding-…“) stehen nicht mehr in der Modellauswahl; ist eines gewählt, bricht
  der Lauf mit klarer Meldung ab.

## Umstieg von v14 oder v15

- Den Ordner `dist` aus dem Paket verwenden (`Foto_tagger.exe` und Ordner `exiftool` nebeneinander) – oder
  `EXE_erstellen.bat` doppelklicken. Die Meldung *Hidden import "tzdata" not found* beim Bauen ist harmlos.
- **Einstellungen bleiben erhalten** (`%APPDATA%\Foto_tagger\gui_einstellungen.json`). Beim ersten Start werden sie
  einmalig umgestellt:
  - Die bisherigen Regeln für die KI wandern in `KI_Regeln_Deutsch.txt` – in der bisherigen Reihenfolge, die
    Anfrage an die KI bleibt dadurch gleich. Im Feld „Eigene Regeln für die KI“ bleiben nur eigene Regeln.
  - Selbst gelöschte eingebaute Regeln werden in der Datei mit `#` abgeschaltet.
  - Eine gespeicherte Temperatur 0,2 wird auf 0 gesetzt.
- **KI-Protokolle, Sicherungen und CSV-Berichte** früherer Läufe werden weiter genutzt. Ältere Protokolleinträge
  haben noch kein Modell – diese Fotos werden beim nächsten Lauf einmal neu getaggt.
- Einstellungen nach der Umstellung nicht mehr mit einer älteren Version öffnen.

## Funktionsumfang auf einen Blick

| Funktion | Kurzbeschreibung |
|---|---|
| KI-Verschlagwortung | 4–6 treffende Tags und eine kurze Beschreibung pro Foto mit einem lokalen Bildmodell (empfohlen: qwen3-vl-8b-instruct). |
| Zusatzwissen für die KI | Aufnahmezeit und die vorhandenen eigenen Tags gehen mit, damit die KI ergänzt statt widerspricht. |
| Einheitliches Vokabular | Bibliotheken für Synonyme, Marken, Füllwörter und Regeln; Vorlage aus dem Bestand; Angleichung an eigene Tags. |
| Ortsauflösung | GPS → Ort, Bundesland, Land über OpenStreetMap (abschaltbar). |
| Sicheres Neutaggen | Nur frühere KI-Tags werden ersetzt; eigene Tags, Personen und Beschreibungen bleiben. „Gleiches Modell überspringen“. |
| Sicherung und Rückgängig | Sicherung je Lauf, ganze Läufe oder einzelne Fotos zurücksetzen – im Programm. |
| digiKam & Lightroom | Tags unter „KI-Tags/…“ in der digiKam-TagsList, Lightroom-Hierarchie wird mitgepflegt. |
| Probelauf & Vergleichsmodus | Wenige Bilder testen; Modelle oder Einstellungen nebeneinander vergleichen, ohne Fotos zu verändern. |
| Bericht | CSV-Auswertung jedes Laufs, Vergleichsübersicht über mehrere Läufe. |
| Dateinamen bereinigen | „(1)“ und Leerzeichen aus Bild- und Videonamen entfernen, mit Plan und Rückgängig. |
| Oberfläche & EXE | Windows-Oberfläche mit sechs Reitern, Fortschritt und Restzeit; eigenständige EXE mit ExifTool. |
| Hilfe & Updates | Anleitung und Release-Notes direkt aus dem Programm; „Nach Updates suchen“ über GitHub (nur auf Klick). |

## Erkenntnisse aus den Testläufen

- **Temperatur:** Bei 0,2 lieferte qwen3-vl in 16 von 44 Fotos andere Tags als im Lauf davor. Auch **bei 0**
  waren bei denselben Fotos nur 58 von 111 Antworten gleich. Der wirksame Schutz vor wechselnden Tags ist
  deshalb „gleiches Modell überspringen“.
- **Modellwahl:** qwen3-vl-8b-instruct bleibt die Empfehlung (rund 4 s je Foto). Gemma 4 12B brauchte rund 88 s je
  Foto – etwa 20-mal langsamer – und war nicht klar besser.
- **Falsches Modell gewählt:** LM Studio leitet Anfragen an ein Embedding-Modell ohne Meldung an das geladene
  Bildmodell weiter – das Protokoll vermerkte das falsche Modell. Behoben.
- **Einzahl/Mehrzahl:** Die Synonymliste machte aus „Bretter“ der KI „Brett“, obwohl die eigenen Tags „Bretter“
  verwenden. Behoben durch die Angleichung in beide Richtungen.
- **Schreibweise:** Bei zwei Schreibweisen in den eigenen Tags (z. B. „HOMAG“/„Homag“) lieferte die KI mal die eine,
  mal die andere. Behoben.
- **Ein Bild nach dem anderen:** Mit „Max Concurrent Predictions = 1“ in LM Studio sank die Zeit je Bild deutlich.
- **digiKam und Foto-Tagger** nutzen beide die Grafikkarte – nicht gleichzeitig laufen lassen.

## Entwicklungsverlauf

Der Foto-Tagger ist in 15 Entwicklungsstufen gewachsen – vom kurzen Skript zur Anwendung mit Oberfläche.

| Version | Schwerpunkt | Wichtigste Neuerungen |
|---|---|---|
| v1 | Grundgerüst | Metadaten aller Fotos in einem ExifTool-Durchlauf lesen, Foto an LM Studio senden, Tags und Beschreibung schreiben, GPS in Ortsnamen umwandeln. |
| v2 | Bericht | CSV-Auswertung jedes Laufs. |
| v3 | Marker | Bearbeitete Fotos erhalten einen Foto-Tagger-Marker. |
| v4 | Umbau | Probelauf, Änderungsdatum bleibt, verkleinerte Kopie für die KI, Tag-Anzahl, unerwünschte Tags, festes Antwortformat (JSON), Modellwahl. |
| v5 | Einheitliches Vokabular | Vorhandene digiKam-Tags als Vorlage, Hauptkategorien, Synonym-Wörterbuch. |
| v6 | Sicheres Neutaggen | KI-Protokoll je Foto, nur KI-Tags werden ersetzt; Rekonstruktion aus CSV; Personen nicht als Schlagwort; digiKam-TagsList; normgerechte IPTC-Längen. |
| v7 | Robustheit | Zuverlässige ExifTool-Prüfung, absturzsicheres Protokoll per Journal. |
| v8 | Nichts unnötig ändern | Ortstags bleiben bei Ausfall der Ortsauflösung; unveränderte Fotos werden nicht neu geschrieben. |
| v9 | Flexibel & vorbereitet | Ordner und Modell beim Start wählbar, Abbruch nach KI-Fehlern, Denkmodelle, Zeitgrenzen, WebP ohne IPTC. |
| v10 | Sicherung nach vollem Pfad | Gleichnamige Fotos bekommen eigene Sicherungen; Lightroom-Hierarchie. |
| v11 | Atomare Sicherung | Sicherungen werden vollständig kopiert und geprüft. |
| v12 | Genauigkeit | Vergleichsmodus, strengere Regeln für die KI, Schutz vor leeren Antworten, Sperre gegen Doppelstart. |
| v13 | Feinschliff | Bezeichnung für Vergleichsläufe, Marker nur einmal, Testpaket. |
| v14 | Oberfläche & EXE | Windows-Oberfläche und EXE samt ExifTool; Integrationstest mit echtem ExifTool. |
| v15 | Qualität der KI-Tags | Aufnahmezeit und Tageszeit-Prüfung, vorhandene Tags als Kontext, Marken nur bei lesbarem Logo, Tierarten nur wenn eindeutig, Reiter „Dateinamen“. |
| **V26.11.20** | **Finale Version** | Sicherungen verwalten, Bibliotheken samt KI-Regeln, Temperatur 0 und „gleiches Modell überspringen“, antwortendes Modell im Protokoll, Angleichung von Einzahl/Mehrzahl und Schreibweise, Einstellungen sichern, neue Anleitung. |
| **V26.11.21** | **Sicherheit & Bedienung** | Zeitlimit für ExifTool, Sicherung bleibt nach Schreibfehlern, konsistentes Zurücknehmen; Links zu Doku und Update-Prüfung, „Dateinamen bereinigen“, Markieren per Klick, älteste/neueste Sicherung wählen, Zeilenumbruch, Anpassung an die Windows-Skalierung. |
| **V26.11.22** | **Wartung** | Vier Randfälle der Datenintegrität behoben (Journal beim Zurücknehmen, Langpfade, fehlendes Foto, Rückgängig beim Umbenennen), Personen ohne Gesichtsrahmen nie als Schlagwort, kein Tag-Verlust beim Weglassen allgemeiner Begriffe, Doppelstart-Schutz verpflichtend, feste Paketversionen für den Bau. |

## Qualitätssicherung

19 Testdateien mit 768 Einzelprüfungen. Sie laufen ohne LM Studio, isoliert mit eigenem TEMP- und APPDATA-Ordner,
und verändern keine echten Fotos. Der Integrationstest schreibt mit dem echten ExifTool in eigene Testbilder
(JPEG, PNG, WebP). Alle Tests stehen auch in einer Datei (`Foto_tagger_Tests_komplett.py`).

```
python tests\alle_tests.py
```

Ergebnis der Freigabe V26.11.22: **765 bestanden** (V26.11.21: 708). Neu sind die Regressionstests der
behobenen Randfälle, die Prüfungen der Namensregeln beim Umbenennen, der Personen ohne Gesichtsrahmen und der
allgemeinen Begriffe. Drei Prüfungen des Start-Dialogs für den Betrieb ohne Oberfläche
(Eingabe im Terminal) schlagen fehl – unverändert seit v14. Oberfläche und EXE sind nicht betroffen.

## Lizenz und Weitergabe

- Der Foto-Tagger steht unter der **MIT-Lizenz** (`LICENSE`) – frei nutzbar, veränderbar und weitergebbar, ohne
  Gewährleistung.
- Die Lizenzen aller mitgelieferten Fremdbausteine stehen in `THIRD_PARTY_LICENSES.txt`.
- Gegenüber OpenStreetMap meldet sich der Foto-Tagger mit einer eindeutigen Programmkennung
  („Foto-Tagger/<Version>“, z. B. „Foto-Tagger/26.11.22“) und hält höchstens eine Anfrage pro Sekunde ein. Ortsdaten © OpenStreetMap-Mitwirkende.
- Im Reiter „Sicherungen verwalten“ ist „Nur Fotos aus dem gewählten Bilderordner“ beim Start abgewählt – es
  werden zunächst alle Sicherungen gezeigt.

## Bekannte Einschränkungen

- Die KI kann sich irren und liefert auch bei Temperatur 0 nicht immer dieselben Tags. Probelauf,
  Vergleichsmodus und CSV-Bericht helfen beim Prüfen.
- Sehr dunkle oder leere Fotos gelten als „Fehler KI“. Folgen 5 davon direkt aufeinander, bricht der Lauf ab.
- Dateien mit falscher Endung (z. B. eine PNG-Datei als `.jpg`) kann ExifTool nicht beschreiben.
- Eigene Tags werden nie umgeschrieben – uneinheitliche Schreibweisen am besten in digiKam vereinheitlichen.
- digiKam zeigt neue Tags erst nach „Metadaten aus Dateien neu einlesen“.
- Die Ortsauflösung sendet GPS-Koordinaten an OpenStreetMap. Wer das nicht möchte, schaltet sie ab.
- Unterstützte Formate: JPG, PNG und WebP (WebP ohne IPTC).
