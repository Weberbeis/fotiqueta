# Fotiqueta – Ergebnisse prüfen und Fehlerbehebung

*Teil 14 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Ergebnisse prüfen

Nach jedem Lauf liegt im Bilderordner `_Tagging_Auswertung_DATUM.csv` (bzw. `_Tagging_Vergleich_DATUM.csv`).

| Spalte | Bedeutung |
|---|---|
| Status | Aktualisiert, Vergleich, Unverändert, Übersprungen (mit Grund) oder Fehler. |
| Vorher_Tags_und_Personen | Was vor dem Lauf im Foto stand. |
| KI_Tags_neu / KI_Tags_entfernt | Was die KI ergänzt bzw. welche früheren KI-Tags ersetzt wurden. |
| Gesamte_Bereinigte_Tags | Alle Tags nach dem Lauf. |
| Neu_Beschreibung | Neue Beschreibung oder „(unverändert)“. |
| Ermittelter_Ort / Bundesland / Land | Ergebnis der Ortsauflösung oder der festen Angaben je Ordner. |
| Ortsdaten_Status | Warum (k)ein Ort: „kein GPS im Foto“, „Ortsauflösung aus“, „Ort ermittelt“, „Ort aus Ordner-Angaben“, „kein Ort gefunden“ (OpenStreetMap kennt dort keinen Ort), „ohne Ergebnis“ (keine Antwort), „abgeschaltet nach Fehlern“, „nicht abgefragt“ (Vergleich/Analyse). |
| Hinweis | z. B. „Allgemeine Begriffe weggelassen“, „An Bestand angeglichen: Brett -> Bretter“, „Geantwortet hat … (gewählt: …)“, „möglicherweise unscharf (Schärfe 150, Grenze 180)“, „Rechtschreibung: Thunfich -> Thunfisch“, „Anlass aus Ordnername: Firmung“, „Feste Tags aus Ordner-Angaben: …“, „Synonym auf vorhandene Tags: thunfisch → Thunfisch“, „Unbekanntes Wort: …“, „GPS 0, 0 (Platzhalter) ignoriert“, „Nachgefragt: …“; bei „Übersprungen (zu dunkel)“ die Messwerte. |
| Modell | Das Modell, das tatsächlich geantwortet hat. |
| KI_Antwort_Tags | Die Antwort der KI vor dem Zusammenführen. |

> **CSV-Dateien öffnen:** Semikolon-getrennt, UTF-8 – lesbar mit jeder Tabellenkalkulation (z. B. LibreOffice
> Calc, Google Tabellen, Microsoft Excel) oder einem Texteditor.

## Das „Gedächtnis“ – Dateien, die nicht gelöscht werden dürfen

Fotiqueta legt einige Dateien an, die sein Gedächtnis sind. **Nicht löschen** – sonst gehen Fähigkeiten
verloren:

| Datei / Ordner | Wo | Was passiert, wenn sie fehlt |
|---|---|---|
| `_Fotiqueta_KI_Tags.json` (KI-Protokoll) | im Bilderordner | Fotiqueta weiß nicht mehr, welche Tags von der KI stammen: Frühere KI-Tags gelten als eigene und werden nicht mehr ersetzt (Ausnahme: Einträge unter „KI-Tags/…“ in der Tag-Hierarchie TagsList). „Schon mit diesem KI-Modell getaggte Bilder überspringen“ greift nicht mehr, und alte KI-Beschreibungen werden nicht mehr erkannt. Dateien aus älteren Versionen heißen noch `Fotiqueta_KI_Tags.json`; sie gelten weiter und werden beim nächsten Lauf im Ordner oder mit „Dateinamen bereinigen“ umbenannt. |
| `_Fotiqueta_KI_Tags.json.journal` | im Bilderordner, nur während eines Laufs | Absturzsicherung. Nach einem Abbruch wird es beim nächsten Lauf eingearbeitet. Fehlt es nach einem Absturz, können KI-Tags des abgebrochenen Laufs als eigene gelten. |
| `_Tagging_Auswertung_*.csv`, `_Tagging_Vergleich_*.csv` (ältere ohne `_`) | im Bilderordner | Berichte. Daraus werden KI-Tags und -Beschreibungen sehr alter Läufe rekonstruiert. Ohne sie: keine Nachvollziehbarkeit, keine Rekonstruktion. |
| `_Tagging_Auswertung_*.html`, `_Fotiqueta_Inhaltsverzeichnis.html` | im Bilderordner | Lauf-Übersicht ([Fotos taggen](04_Fotos_taggen.md)) und Inhaltsverzeichnis ([Inhaltsverzeichnis](18_Inhaltsverzeichnis.md), auch in Unterordnern). Nur zum Ansehen – fehlen sie, geht nichts verloren; neu erstellen im Fenster „Lauf-Übersicht“ (**Im Browser öffnen**) bzw. auf der Seite „Inhaltsverzeichnis“. |
| `_Modellvergleich_Uebersicht.csv` | im Bilderordner | Vergleich aller Vergleichsläufe (je Foto und Modell der neueste Lauf; ein Fehler wie „Fehler KI“ überschreibt dabei kein früheres gutes Ergebnis). Fehlt sie, beginnt die Übersicht neu. |
| `_Fotiqueta_Problemfotos.json` | im Bilderordner | Die gemeldeten und abgehakten Problemfotos. Fehlt sie, baut das Fenster „Problemfotos“ die Liste aus den Berichten neu auf – abgehakte Fotos erscheinen dann wieder. |
| `_Fotiqueta_Ordner.json` | im jeweiligen Ordner mit Ordner-Angaben | Feste Tags, Alben und Ort des Ordners (Ordner-Angaben) und die Alben, die noch aus den Fotos zu nehmen sind. Fehlt sie, gelten keine Ordner-Angaben mehr (schon geschriebene Tags und Alben bleiben in den Fotos). |
| `Gesichter\` | `%APPDATA%\Fotiqueta` | Lernsammlung (Fingerabdrücke Ihrer Personen), gefundene Gesichter und Ihre Entscheidungen je Ordner. Fehlt der Ordner, muss neu gelernt und gesucht werden; noch nicht geschriebene Entscheidungen sind weg. **Biometrische Daten** – nicht weitergeben. |
| `Tiere\` | `%APPDATA%\Fotiqueta` | Lernsammlung Ihrer Haustiere, gefundene Tiere und Ihre Entscheidungen je Ordner. Fehlt der Ordner, sucht Fotiqueta neu und schlägt erst nach dem nächsten Benennen wieder vor (oder nach „Aus der Foto-Bibliothek lernen“, wenn die Namen schon in Fotos stehen); noch nicht geschriebene Entscheidungen sind weg. |
| Lauf-Sicherungen (`…\Laeufe\<Datum_Uhrzeit>\`) | im Sicherungsordner | Die Stände vor jedem Lauf. Ohne sie ist kein Rückgängig mehr möglich. |
| `gui_einstellungen.json`, `Einstellungs_Sicherungen\` | `%APPDATA%\Fotiqueta` | Alle Einstellungen, eigenen Synonyme, Regeln und unerwünschten Tags. Ohne sie startet Fotiqueta mit Standardwerten – eigene Einträge sind weg (außer in einer gesicherten Einstellungsdatei). |
| `tag_editor.json` | `%APPDATA%\Fotiqueta` | Kachelgröße und „mit Unterordnern“ des Tag-Editors; fehlt sie, gelten die Vorgaben. |
| `Bibliotheken\de\`, `en\`, `es\` | `%APPDATA%\Fotiqueta` | Je Sprache der Tags ein Ordner. Fehlt er, legt der nächste Start ihn mit den eingebauten Einträgen neu an – eigene Änderungen und zusätzliche Dateien sind weg. `Sicherung_vor_Sprachordnern_….zip` ist die Sicherung vom Umzug in die Sprachordner und darf nach einer Prüfung gelöscht werden. |
| `Dateinamen_Protokolle\` | `%APPDATA%\Fotiqueta` | Pläne und Rückgängig-Protokolle von „Ordner bereinigen“. Ohne sie ist „Letzte Änderung rückgängig“ nicht mehr möglich. |

> **Tipp:** Diese Dateien in die normale Datensicherung aufnehmen. Fotos nur mit „Ordner bereinigen“
> umbenennen – sonst verliert das KI-Protokoll die Zuordnung.

> **Neuer Rechner:** Die Dateien aus `%APPDATA%\Fotiqueta` (Einstellungen, Bibliotheken, Tag-Editor, Tiere,
> auf Wunsch Gesichter) nimmt **Technik & System › Alles exportieren (für neuen Rechner) …** in einer ZIP-Datei mit; auf dem
> neuen Rechner **Alles importieren …** – Einzelheiten unter [Einrichten](01_Installation.md).

## Fehlerbehebung

| Problem | Ursache | Lösung |
|---|---|---|
| Rotes Schild „LM Studio nicht erreichbar“ (bzw. „Ollama …“), das Modellfeld ist leer | Server aus oder falsche Adresse | Den Server einschalten (LM Studio: „API für lokale Modelle“; Ollama läuft nach der Installation im Hintergrund), dann **Auswählen …** und **Übernehmen** (fragt neu). Adresse unter „Technik & System“ prüfen. |
| Nach „Start“ Hinweis „KI-Modell nicht erreichbar“ bzw. „KI-Modell nicht verfügbar“ | Fotiqueta prüft vor jedem Lauf mit KI kurz den Server (höchstens etwa 12 Sekunden). Der Grund steht dabei: „keine Verbindung“ (Server aus, Adresse falsch), „Zeitüberschreitung“, „Fehler 404 …“ (Adresse endet meist auf „/v1“) oder das gewählte Modell fehlt | Server einschalten bzw. Modell laden, dann **Erneut prüfen** – oder **Lauf abbrechen**. Solange die Prüfung läuft, startet keine andere Aufgabe. |
| Grau „Ohne KI …“, Normaler Durchlauf ausgegraut | „Ohne KI“ ist gewählt | Mit **Auswählen …** LM Studio oder Ollama wählen. |
| „Fehler KI: Error code 400“ | Modell ohne Bildverständnis oder Kontext zu klein | Modell mit Augen-Symbol, Context Length mindestens 8192 (bei Ollama in dessen Einstellungen). |
| Lauf startet nicht: „Die Ordner-Angaben von „…“ sind nicht lesbar“ | Die kleine Datei `_Fotiqueta_Ordner.json` in diesem Ordner ist beschädigt oder gerade von einem anderen Programm gesperrt. Ohne sie könnten feste Tags aus den Fotos fallen | Gesperrt: kurz warten und neu starten. Beschädigt: den Ordner im Fenster „Ordner-Angaben“ wählen, die Angaben neu eintragen und **Speichern** (die alte Datei bleibt als `….json.defekt` liegen) – oder **Markierte Angaben entfernen**. |
| Lauf bricht ab: „… ist ein Embedding-Modell“ | Falsches Modell gewählt | Ein Bild-Modell wählen, z. B. qwen3-vl-8b-nsfw-caption-v4.5. |
| Hinweis „Geantwortet hat … (gewählt: …)“ | LM Studio hat ein anderes Modell genommen | Gewähltes Modell in LM Studio laden oder das tatsächlich geladene wählen. |
| Sehr langsam (über 20 s je Foto) | Grafikspeicher voll, eine Fotoverwaltung läuft mit, Denk-Modell oder zu großes Modell | „Max Concurrent Predictions“ = 1, Context Length 8192, Fotoverwaltung (z. B. digiKam) schließen, nur einen KI-Server mit geladenem Modell laufen lassen, ein 8B-Modell ohne Denkphase ([KI & Kontext, Modelle, Technik](10_KI.md)). |
| „Antwort nach … Tokens abgeschnitten“ | Denk-Modell oder Endlosschleife des Modells | Ein Modell ohne Denkphase („-instruct“) wählen; erhöhen hilft selten. Zum Ausprobieren eines unbekannten Modells die Höchstlänge eher senken (z. B. 1.500) – dann bricht eine Endlosschleife nach Sekunden ab. |
| Lauf bricht nach mehreren „Fehler KI“ ab | KI-Server oder Modell antwortet nicht richtig | Server prüfen. Schwarze Fehlaufnahmen lösen das nicht aus, sie werden ohne KI übersprungen. |
| Zu viele / zu wenige „möglicherweise unscharf“ | Grenze passt nicht zu Kamera und Motiven | Unter „Fotos taggen › Durchlauf“ die Grenze ändern; der Schärfewert jedes gemeldeten Fotos steht im Bericht. |
| „Not a valid JPG (looks more like a PNG)“ | Datei hat die falsche Endung | Endung korrigieren (z. B. `.png`). |
| Schild „ExifTool“ rot / „startet nicht“ | Ordner `exiftool_files` fehlt | Den ganzen Ordner `exiftool` neben der EXE lassen. |
| „Fehler beim Schreiben: ExifTool hat nach 120 s nicht geantwortet“ | Datei gesperrt, Netzlaufwerk hängt oder Datei beschädigt | Das Foto wird übersprungen, der Lauf geht weiter, die Sicherung des Fotos bleibt erhalten. Später erneut laufen lassen. |
| „[Abbruch] Doppelstart-Schutz konnte nicht eingerichtet werden“ | Temp-Ordner voll, gesperrt oder ohne Schreibrecht | Ohne Schutz gegen einen zweiten gleichzeitigen Lauf wird nichts geschrieben. Temp-Ordner bzw. Berechtigungen prüfen; Analysieren und Vergleichsmodus funktionieren weiter. |
| Zweiter Start öffnet kein zweites Fenster | Gewollt: nur ein Fotiqueta-Fenster je Rechner | Das offene Fenster kommt nach vorne. Hängt es, im Task-Manager „Fotiqueta“ beenden und neu starten. |
| „Die Fotos sind wiederhergestellt, aber das KI-Protokoll nicht“ | Ein Sync-Programm oder ein Virenscanner sperrt das Protokoll gerade | Wiederherstellen bzw. Zurücknehmen einfach wiederholen – das ist gefahrlos. |
| Nach „Ordnerstruktur bauen“ liegen einzelne Fotos wieder am alten Platz | Ein Sync-Programm hat beim schnellen Hin- und Zurückverschieben noch synchronisiert | Warten, bis es fertig ist (oder die Synchronisierung kurz anhalten), dann den Struktur-Plan neu erstellen ([Ordner bereinigen](12_Ordner_bereinigen.md)). |
| „Duplikate suchen“ findet nach dem Aufräumen wieder viele | Oft Videos, die doppelt liegen – im Monatsordner und im Unterordner `Videos` (z. B. aus einer älteren Sortierung) | Im Fenster **Nacharbeiten** die Gruppe oder den Ordner anklicken und **Alle … Duplikate in den Papierkorb …** wählen (Strg+A markiert alle); die Liste `Papierkorb_<Zeit>.csv` hält fest, was verschoben wurde. Ein gleiches Video im Ordner `Videos` legt „Ordnerstruktur bauen“ nicht mehr als `…_1` daneben, sondern zeigt es als Duplikat ([Ordner bereinigen](12_Ordner_bereinigen.md)). |
| Rechner wird während eines langen Laufs gebraucht, Laptop läuft auf Akku | KI-Lauf, Gesichter-/Tiersuche oder „Ordner prüfen“ belasten Grafikkarte bzw. Laufwerk | **Pause** drücken – Fotiqueta hält vor der nächsten Datei an; später **▶ Fortsetzen**. Die Pause zählt nicht zur Restzeit ([Oberfläche](03_Oberflaeche.md), „Start, Pause und Stoppen“). |
| Gelber Eintrag in der Seitenleiste, Statuszeile „Pausiert · …“ | Eine Arbeit ist pausiert | Neben der Statuszeile **▶ Fortsetzen** oder **■ Stoppen** – oder auf den gelben Eintrag klicken. |
| Fenster lässt sich nicht schmaler ziehen, ragt über den Bildschirm hinaus oder Texte wirken gedrängt | Bildschirm zu schmal für die gewählte Windows-Skalierung (z. B. Full HD mit 150 %) | Skalierung eine Stufe kleiner stellen (**Windows-Einstellungen › System › Bildschirm › Skalierung**, z. B. 125 %) – siehe [Einrichten](01_Installation.md), „Bildschirm und Windows-Skalierung“. |
| „ALLE vorhandenen Tags ersetzen“ ausgegraut / Lauf startet nicht | Kein Sicherungsordner | Unter „Technik & System“ oder „Sicherungen“ einen Sicherungsordner wählen (**Standard**). |
| Neue Tags oder Namen fehlen in der Fotoverwaltung | Sie hat die Dateien nicht neu eingelesen | Metadaten aus den Dateien neu einlesen ([Ihre Fotoverwaltung](13_digiKam.md)). |
| Tags wechseln bei jedem Lauf | gleiches Foto, gleiches Modell erneut getaggt | „Schon mit diesem KI-Modell getaggte Bilder überspringen“ einschalten, Temperatur 0. |
| Zwei Schreibweisen (z. B. HOMAG/Homag) | uneinheitliche eigene Tags | Eigenes Synonym `homag = HOMAG` eintragen und „Eigene Synonyme auch auf vorhandene Tags anwenden“ einschalten – oder im Tag-Editor „Ersetzen …“. |
| „Fels“ neben „Felsen“, „Palm“ neben „Palme“ | Einzahl/Mehrzahl oder Englisch | Kommt seit dieser Version nicht mehr neu dazu; Altbestand im Tag-Editor mit „Ersetzen …“ bereinigen. |
| Falsche Tierart / Marke | Grenzen des Modells | Feste Tags je Ordner (z. B. „Thunfisch“) – die KI bekommt ihn auch als Hinweis; aussagekräftige Ordnernamen; einzelne Fotos im Tag-Editor korrigieren. |
| Unbekannte Wörter gemeldet („Unbekanntes Wort: …“) | Das Windows-Wörterbuch kennt das Wort nicht | Kein Fehler: richtig → `Bekannte_Woerter.txt` (im Ordner der Sprache), Unsinn → unerwünschter Tag ([Schlagwörter und Bibliotheken](09_Schlagwoerter.md)). |
| „Windows-Wörterbuch … nicht installiert“ | Die Sprache der Tags (z. B. Englisch) ist in Windows nicht installiert | Windows-Einstellungen › Zeit und Sprache › Sprache hinzufügen. Wirkt ab dem nächsten Lauf; bis dahin wird ohne Rechtschreibprüfung getaggt. |
| Tags in zwei Sprachen („Oberösterreich“ und „Upper Austria“) | Die Sprache der Tags wurde gewechselt; vorhandene Tags bleiben | Gewollt. Bei Bedarf im Tag-Editor mit „Ersetzen …“ vereinheitlichen ([KI & Kontext](10_KI.md), „Sprache der Tags“). |
| Tags kommen in der falschen Sprache | Sprache der Tags anders als gedacht, oder sie folgt der Programmsprache | Auswahl rechts in der Reiterzeile von „Fotos taggen“ bzw. Häkchen unter „Technik & System › Sprache“ prüfen; die Start-Rückfrage nennt die Sprache. |
| Anlass-Tags fallen beim Ersetzen weg | Die KI kann den Anlass nicht sehen | Vorher in die Schutzliste eintragen. |
| Kein Ort, obwohl der Aufnahmeort bekannt ist | Foto ohne GPS („Foto ohne GPS“ im Protokoll) | Ort als feste Angabe des Ordners eintragen oder im Tag-Editor setzen ([Tag-Editor](06_Tag_Editor.md)). |
| Ort falsch (ungenaues Handy-GPS) | GPS-Abweichung | Im Tag-Editor „Ort übernehmen“ – ein späterer Lauf mit Ortsauflösung kann ihn bei Fotos mit GPS allerdings wieder überschreiben. |
| Gesichter oder Tiere: „Modell fehlt“ / „nicht verfügbar“ | Ordner `modelle` fehlt neben der EXE | Den ganzen Ordner `modelle` aus dem Paket neben die EXE legen. |
| „Bitte zuerst die Foto-Bibliothek angeben“ | Feld „Foto-Bibliothek“ auf der Seite „Gesichter“ leer | Den obersten Fotoordner mit schon benannten Gesichtern eintragen (nicht der Bilderordner). |
| Gesichter: keine oder kaum Vorschläge | Noch nicht (vollständig) gelernt | Schritt 1 „Namen lernen“ einmal ganz durchlaufen lassen; der Stand steht am Schritt („✓ erledigt · N Gesichter“). |
| Beim Taggen keine Gesichtersuche | Häkchen aus, Vergleichsmodus ohne „auch im Vergleichsmodus“ oder „Nur analysieren“ | Das Häkchen unter „Durchlauf“ zeigt es; sonst Schritt 2 „Gesichter suchen“. |
| Tiere: keine Vorschläge | Noch kein Tier benannt | Unter „Tiere zuordnen“ eine Gruppe unter „Unbekannt“ markieren und mit **Neuer Name …** benennen – danach kommen Vorschläge. |
| Tiere: derselbe Hund zweimal / Kachel „doppelt?“ | Der Tierfinder hat ein Tier doppelt erkannt (z. B. Kopf und ganzes Tier) | Die „doppelt?“-Kachel mit **I** ignorieren. |
| Tiere: fremder Hund wird vorgeschlagen | Gleiche Rasse und Farbe wie Ihr Tier | Mit **I** ignorieren; Regler „Vorschläge“ eine Stufe vorsichtiger stellen. |
| Tiere: Hund im Hintergrund oder verwischt fehlt | Mindestgröße bzw. Mindestschärfe | Auf der Seite „Haustiere“ die Werte senken (Schärfe 0 = aus). |

---