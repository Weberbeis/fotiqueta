# Foto-Tagger V26.11.23

**Release-Notes – aktuelle Version und Entwicklungsverlauf**

## Über diese Version

**V26.11.23** (freigegeben am 23.11.2026) bringt eine **neue, nach dem Arbeitsablauf geordnete Oberfläche** und erkennt
**Problemfotos** – fast schwarze, weiße, einfarbige oder verwackelte Aufnahmen –, bevor sie an die KI gehen. Die
Ausgabe bekommt während eines Laufs fast die ganze Fensterhöhe, am Ende steht eine Zusammenfassung mit der Liste
„Bitte ansehen“, und lange Läufe können den Rechner danach herunterfahren. Neu erfährt die KI den Ordnernamen
als Hinweis auf Anlass und Ort, und der Reiter „Ordner bereinigen“ räumt auch alte CSV-Berichte auf. Intern ist der Kern in überschaubare Module aufgeteilt. Einstellungen,
Bibliotheken, KI-Protokolle, Berichte und Sicherungen früherer Versionen werden unverändert weiterverwendet.

Die Versionsnummer ist das Freigabedatum im Format **JJ.MM.TT** – spätere Versionen sind dadurch sofort zeitlich
einzuordnen und sortieren sich richtig.

> **Was der Foto-Tagger macht:** Ein lokales KI-Modell (LM Studio) sieht sich jedes Foto an und schlägt
> Stichwörter und eine kurze deutsche Beschreibung vor. Der Foto-Tagger bereinigt diese Vorschläge, ergänzt den
> Aufnahmeort aus GPS-Daten und schreibt alles mit ExifTool in XMP und IPTC – sichtbar in digiKam und vielen
> Bildprogrammen. **Alles läuft lokal**; einzige Ausnahme ist die Ortsauflösung über OpenStreetMap (abschaltbar).

## Neu in V26.11.23 (gegenüber V26.11.22)

### Das Wichtigste in Kürze

- **Neue Oberfläche:** sechs Reiter nach dem Arbeitsablauf, je Reiter beschriftete Rahmen, feste Statuszeile.
- **Problemfotos erkennen:** Versehentliche Aufnahmen werden ohne KI übersprungen, möglicherweise unscharfe gemeldet;
  am Ende jedes Laufs eine Liste „Bitte ansehen“ mit Grund.
- **Mehr Überblick beim Lauf:** Reiter klappen beim Start ein, die Ausgabe hat fast die ganze Höhe; danach eine
  Zusammenfassung zum Bestätigen.
- **Über Nacht:** „Am Ende den Rechner herunterfahren“ mit 2 Minuten Vorwarnung.
- **Berichte zuerst:** CSV-Berichte beginnen mit „_“ und stehen im Explorer vor den Fotos.
- **Ordnername als Hinweis:** Die KI erfährt, in welchem Ordner das Foto liegt (z. B. „Firmung 2019“) und erkennt so
  Anlässe und Orte, die man dem Bild allein nicht ansieht.

### Schlagwörter

| Bereich | Änderung |
|---|---|
| Ordnername an die KI | Neues Häkchen im Reiter „Schlagwörter“ (Standard: an). Die Ordner vom Bilderordner bis zum Foto gehen bereinigt mit: `Kinder_Firmung_20190518\Messe` → „Kinder Firmung 2019 / Messe“; allgemeine Namen wie „Bilder“, „DCIM“ oder „100CANON“ entfallen. Anlass: In einem Ordner mit rund 250 Firmungsfotos stand „Firmung“ nur bei 12, dafür oft „Ausflug“, „Freunde“ oder „Schüler“; mit Ordnerhinweis (Gemma 3 12B) bei 111. Vornamen aus Ordnernamen sollen weder Tag noch Beschreibung werden. |
| Absicherung | Nicht jedes Modell hält sich an die Anweisung. Mehrteilige KI-Tags nur aus Ordnerwörtern („Kinder Firmung“) fallen weg, der Anlass allein bleibt; Tippfehler längerer Ordnerwörter („Firmaung“) werden korrigiert. Einen einzelnen Vornamen kann das Programm nicht von einem Anlass unterscheiden – dafür Vornamen unter „Eigene unerwünschte Tags“ eintragen. |
| Hauptkategorien | Höchstens 2 Oberbegriffe je Foto. Schreibt die KI fast nur die Liste ab („Familie, Freunde, Urlaub, Ausflug, Feier, Geburtstag“), fragt der Foto-Tagger einmal ohne die Liste nach konkreten Dingen; die ersten 2 Oberbegriffe bleiben erhalten. Hilft das nicht, steht das Foto unter „Bitte ansehen“. Anlass: Im Modelltest blieben bei 31 von 192 Firmungsfotos nur „Familie, Freunde“ als KI-Tags. |
| Unerwünschte Tags | Gelten jetzt auch für Wörter in mehrteiligen KI-Tags („Kinder Firmung“, wenn „Kinder“ unerwünscht ist); zusammengesetzte Wörter („Kinderzimmer“) bleiben. |

### Neue Oberfläche

| Reiter (vorher) | Inhalt |
|---|---|
| **Fotos taggen** („Lauf“) | „Modus & Umfang“ als Auswahl: Normaler Durchlauf / Vergleichsmodus (+ Bezeichnung) / Nur analysieren; Probelauf „nach [3] verarbeiteten Bildern stoppen“; „Welche Bilder überspringen?“; „Ortsdaten (GPS & OpenStreetMap)“. |
| **Metadaten schreiben** („Schreiben & Sicherung“) | Vorhandene Metadaten behandeln, Datei- & Norm-Optionen, Berichte. |
| **Schlagwörter** („digiKam & Vokabular“) | Tag-Anzahl (Mindest-, gewünschte und Höchstzahl in einer Zeile) & Kontext, Vokabular & eigene Listen, digiKam-Integration. |
| **KI-Einstellungen** („KI & Programme“) | Verbindung & Bildvorbereitung, inhaltliche KI-Regeln, Modell-Parameter & Technik. |
| **Sicherungen** („Sicherungen verwalten“) | Oben die Sicherungs-Einstellungen (Originale sichern, Sicherungsordner), darunter die Verwaltung wie bisher. |
| **Ordner bereinigen** („Dateinamen bereinigen“) | Rahmen „Dateinamen bereinigen“ wie bisher, dazu Berichte umbenennen und „Protokollordner öffnen“; neuer Rahmen „Alte Berichte aufräumen“ (siehe unten). |

Alle Einstellungen behalten ihre Schlüssel – gespeicherte Einstellungen gelten unverändert weiter.

| Bereich | Änderung |
|---|---|
| Startleiste | Start/Stoppen und Ordner/Bericht/Vergleich öffnen nur unter den vier Einstellungs-Reitern – in „Sicherungen“ und „Ordner bereinigen“ wären sie missverständlich. |
| Statuszeile | Fest über der Ausgabe: Bilder gesamt, Offen, Bereits getaggt (inkl. digiKam), Modell. Am Ende eines schreibenden Laufs wird sie auf den neuen Stand gesetzt. |
| Platz für die Ausgabe | Der Reiterbereich ist so hoch wie der gewählte Reiter, nicht mehr wie der höchste. Die Grenze zur Ausgabe lässt sich mit der Maus verschieben (je Reiter gemerkt). Beim Start eines Laufs klappen die Reiter ein und kommen danach zurück; Knopf **„▲ Einstellungen ausblenden / ▼ einblenden“**. |
| Start-Rückfrage | Eigener Absatz zur Sicherung. Ist sie aus: rote Warnung „ACHTUNG – SICHERUNG IST AUS!“, gestartet wird nur mit „Auf eigene Gefahr ohne Sicherung starten“, vorausgewählt ist Abbrechen. |
| Zusammenfassung | Nach jedem Lauf: Dauer, Ergebnis, Zahl der Fotos zum Ansehen, ob und wie sich der Lauf rückgängig machen lässt, CSV-Bericht; Knöpfe **Bericht öffnen** und **OK**. Bei Fehlern, Abbruch oder ohne Sicherung rot mit Warnsymbol. |
| Herunterfahren | Häkchen „Am Ende den Rechner herunterfahren“, gilt nur für den nächsten Lauf. Nur nach normalem Ende (nicht nach eigenem Stoppen), mit 2 Minuten Vorwarnung und **Herunterfahren abbrechen**. |
| Einstellungen ▾ | Öffnet jetzt auch die Bibliotheken. |
| Texte | Richtige Einzahl/Mehrzahl („1 Lauf“, „3 Läufe“) statt „Lauf/Läufe“. |
| Fortschrittszeile | Zeigt neben der Restzeit die ungefähre Dauer je Bild: „Bild 12 von 26 – ca. 30 s je Bild – ca. 7 min verbleibend“ – praktisch beim Vergleich von KI-Modellen. |
| Tausenderpunkt | Große Zahlen in Ausgabe, Statuszeile, Fortschritt und Rückfragen mit Punkt (34.527 Bilder). CSV-Berichte bleiben ohne Punkt, damit Tabellenprogramme richtig rechnen. |

### Problemfotos erkennen

| Fall | Verhalten |
|---|---|
| Fast schwarz, fast weiß, einfarbig | Ohne KI übersprungen („Übersprungen (zu dunkel)“ usw.), Foto bleibt unverändert. Zählt nicht mehr als KI-Fehler – vorher brachen 5 solche Fotos in Folge den Lauf ab. |
| Völlig unscharf (Schärfe unter 20, z. B. Finger vor der Linse) | Ohne KI übersprungen. |
| Möglicherweise unscharf (Schärfe unter der Grenze, Standard 180) | Wird trotzdem getaggt, aber mit Schärfewert im CSV-Hinweis und unter „Bitte ansehen“ gemeldet. Grenze im Reiter „Fotos taggen“ einstellbar. |
| Liste „Bitte ansehen (N)“ | Am Ende jedes Laufs alle Fotos mit Fehler, zu wenigen KI-Tags oder einem der Fälle oben – mit Pfad und Grund. |

Beide Prüfungen lassen sich abschalten. Erprobt an einem Testordner mit 21 Fotos, davon 8 Problemfotos: alle 8
gemeldet, kein Fehlalarm (gute Fotos ab Schärfe 313, Problemfotos 5 bis 162).

### Berichte und Dateinamen

| Bereich | Änderung |
|---|---|
| Berichtsnamen | `_Tagging_Auswertung_DATUM.csv`, `_Tagging_Vergleich_DATUM.csv`, `_Modellvergleich_Uebersicht.csv` – stehen bei Sortierung nach Name vor den Fotos. Ältere Berichte ohne „_“ werden weiter gelesen; eine vorhandene alte Vergleichsübersicht wird weitergeführt. |
| Dateinamen bereinigen | Häkchen „Auch CSV-Berichte des Foto-Taggers umbenennen“: ältere Berichte bekommen ein „_“, mit Plan und Rückgängig. Andere CSV-Dateien bleiben unverändert. |
| Protokollordner öffnen | Neuer Knopf: zeigt im Explorer Plan, Konfliktkopien und alle Rückgängig-Protokolle dieses Bilderordners. |
| Alte Berichte aufräumen | Neuer Rahmen im Reiter „Ordner bereinigen“: je Ordner bleibt der neueste Auswertungsbericht, ältere Auswertungen und Vergleichs-CSVs kommen nach Plan und Rückfrage in den Windows-Papierkorb. Vergleichsübersicht, KI-Protokoll und fremde CSV-Dateien bleiben immer; alte Berichte, aus denen frühere KI-Tags rekonstruiert werden, sind geschützt. |

### KI-Anfrage

| Bereich | Änderung |
|---|---|
| Beschreibung | Die KI soll nur beschreiben, was zu sehen ist – keine Bemerkungen über Fehlendes („kein Lagerfeuer zu sehen“, wenn „Lagerfeuer“ als eigener Tag für den ganzen Anlass vergeben ist) und keine Angaben zum Foto selbst („Hochformatiges Foto eines …“). Der feste Teil der Anfrage ändert sich dadurch einmal. |

### Intern

| Bereich | Änderung |
|---|---|
| Module | `Foto_tagger_kern.py` ist in Bausteine aufgeteilt (`ft_einstellungen`, `ft_exiftool`, `ft_sicherung`, `ft_protokoll`, `ft_bibliotheken`, `ft_tags`, `ft_ort`, `ft_ki`, neu `ft_bildpruefung`) – der Kern selbst hat noch rund 750 statt vorher rund 3.500 Zeilen; leichter zu lesen und zu prüfen. Für Nutzer ändert sich nichts. |
| Entwicklungsverlauf | Steht in `Entwicklungsverlauf.md` statt im Kopf des Kerns. |
| Tests | Neue Prüfungen für Problembild-Erkennung, Oberfläche (Reiter, Startleiste, Trenner, Einklappen), Zusammenfassung, Herunterfahren (ohne echten Befehl), Berichtsnamen und Dateinamen. Kopf der Test-Gesamtdatei ohne feste Versionsnummer. |

## Neu in V26.11.22 (gegenüber V26.11.21)

V26.11.22 war eine Wartungsversion (22. November 2026): vier seltene Randfälle beim Zurücknehmen und Umbenennen
behoben, zwei Korrekturen bei den Schlagwörtern, keine neuen Funktionen.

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
| Fenster | Öffnet 1.200 Pixel breit und so hoch, dass die Ausgabe sichtbar bleibt (auch bei 150 % Skalierung). |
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
  (z. B. „Lauf 19.11.2026 16:32 gelöscht mit 34.527 Fotos“).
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
| Problemfotos | Fast schwarze, weiße, einfarbige und völlig unscharfe Fotos ohne KI überspringen, möglicherweise unscharfe melden; Liste „Bitte ansehen“ am Laufende. |
| Bericht | CSV-Auswertung jedes Laufs, Vergleichsübersicht über mehrere Läufe, Zusammenfassung zum Bestätigen. |
| Ordner bereinigen | „(1)“ und Leerzeichen aus Bild- und Videonamen entfernen, ältere Berichte mit „_“ versehen – mit Plan und Rückgängig; alte CSV-Berichte in den Papierkorb. |
| Oberfläche & EXE | Windows-Oberfläche mit sechs Reitern nach Arbeitsablauf, Statuszeile, Fortschritt und Restzeit, Ausgabe beim Lauf in voller Höhe, Herunterfahren am Laufende; eigenständige EXE mit ExifTool. |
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
| **V26.11.23** | **Oberfläche & Problemfotos** | Reiter nach Arbeitsablauf, Statuszeile, Trenner und Einklappen beim Lauf, Zusammenfassung, Herunterfahren am Laufende; Problemfotos ohne KI überspringen, Unschärfe melden, Liste „Bitte ansehen“; Ordnername als Hinweis an die KI, höchstens 2 Hauptkategorien mit Nachfrage; Berichte mit „_“ vorne, alte Berichte aufräumen; Tausenderpunkt; Kern in Module aufgeteilt. |

## Qualitätssicherung

20 Testdateien mit 928 Einzelprüfungen (925 bestanden, dazu die 3 bekannten Fehlschläge unten). Sie laufen ohne LM Studio, isoliert mit eigenem TEMP- und APPDATA-Ordner,
und verändern keine echten Fotos. Der Integrationstest schreibt mit dem echten ExifTool in eigene Testbilder
(JPEG, PNG, WebP). Alle Tests stehen auch in einer Datei (`Foto_tagger_Tests_komplett.py`).

```
python tests\alle_tests.py
```

Ergebnis der Freigabe V26.11.23: **925 bestanden** (V26.11.22: 765). Neu sind die Prüfungen der
Problembild-Erkennung, der neuen Oberfläche (Reiter, Startleiste, Trenner, Einklappen, Statuszeile), der
Zusammenfassung, des Herunterfahrens, der Berichtsnamen, des Aufräumens alter Berichte, des Ordnerhinweises, der
Hauptkategorien-Nachfrage und des Tausenderpunkts. Drei Prüfungen des Start-Dialogs für den Betrieb ohne Oberfläche
(Eingabe im Terminal) schlagen fehl – unverändert seit v14. Oberfläche und EXE sind nicht betroffen.

## Lizenz und Weitergabe

- Der Foto-Tagger steht unter der **MIT-Lizenz** (`LICENSE`) – frei nutzbar, veränderbar und weitergebbar, ohne
  Gewährleistung.
- Die Lizenzen aller mitgelieferten Fremdbausteine stehen in `THIRD_PARTY_LICENSES.txt`.
- Gegenüber OpenStreetMap meldet sich der Foto-Tagger mit einer eindeutigen Programmkennung
  („Foto-Tagger/<Version>“, z. B. „Foto-Tagger/26.11.23“) und hält höchstens eine Anfrage pro Sekunde ein. Ortsdaten © OpenStreetMap-Mitwirkende.
- Im Reiter „Sicherungen“ ist „Nur Fotos aus dem gewählten Bilderordner“ beim Start abgewählt – es
  werden zunächst alle Sicherungen gezeigt.

## Bekannte Einschränkungen

- Die KI kann sich irren und liefert auch bei Temperatur 0 nicht immer dieselben Tags. Probelauf,
  Vergleichsmodus und CSV-Bericht helfen beim Prüfen.
- Die Unschärfe-Grenze hängt von Kamera und Motiv ab; gewollte Unschärfe (Nebel, Nacht, Hintergrund) kann als
  „möglicherweise unscharf“ gemeldet werden. Solche Fotos werden trotzdem getaggt.
- Einzahl/Mehrzahl wird nur an Tags angeglichen, die vor dem Lauf schon da waren – im selben Lauf neu entstandene
  Formen (z. B. „Figur“ und „Figuren“) noch nicht untereinander.
- Dateien mit falscher Endung (z. B. eine PNG-Datei als `.jpg`) kann ExifTool nicht beschreiben.
- Eigene Tags werden nie umgeschrieben – uneinheitliche Schreibweisen am besten in digiKam vereinheitlichen.
- digiKam zeigt neue Tags erst nach „Metadaten aus Dateien neu einlesen“.
- Die Ortsauflösung sendet GPS-Koordinaten an OpenStreetMap. Wer das nicht möchte, schaltet sie ab.
- Unterstützte Formate: JPG, PNG und WebP (WebP ohne IPTC).
