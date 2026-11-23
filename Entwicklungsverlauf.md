# Foto-Tagger – Entwicklungsverlauf

Bis Schritt 46 stand dieser Verlauf im Kopf von `Foto_tagger_kern.py`; seit Schritt 47 steht er hier.
Neue Schritte kommen als `### Schritt N – …` (Anlass → Änderung → betroffene Dateien, mit Testbefunden) vor
„Zusammenfassung nach Bereichen“; danach die Zusammenfassung ergänzen.

## Weiterentwicklung nach den ersten Release-Notes (19.11.2026, für die nächsten Release-Notes)

### Schritt 1 – Paket V26.11.20 (Kern, GUI, EXE_erstellen.bat)

Anlass: Freigabe als finale Version, Versionsname = Freigabedatum (JJ.MM.TT).

Änderung: Foto_tagger_v15.py heißt jetzt Foto_tagger_kern.py (ein Modulname darf keine Punkte enthalten),
VERSION = "26.11.20", Fenstertitel aus VERSION. Persönliche Voreinstellungen, Pfade und Namen entfernt.
Screenshots für Anleitung und Release-Notes aus der echten Oberfläche neu erstellt statt nachbearbeitet.

### Schritt 2 – Reiter erkennbar (GUI)

Anlass: Die Reiter waren kaum zu unterscheiden; ein erster Entwurf in Türkis gefiel nicht.

Änderung: Reiter blau (#1E4E8C aktiv, #DCE5F2 inaktiv). Das Windows-Theme "vista" ignoriert Hintergrundfarben,
deshalb eigene Elemente aus dem Theme "default". Überschriften in den PDFs ebenfalls blau.

### Schritt 3 – Fehler "Plan erstellen" (GUI)

Anlass: Im Reiter "Dateinamen" war nach "Plan erstellen" keine Ausgabe zu sehen.

Ursache: Das Ausgabefeld war nur 1 Pixel hoch. Änderung: Fenstergröße wird passend gesetzt, Ausgabe mindestens
110 Pixel hoch; der Plan meldet zusätzlich die Anzahl.

### Schritt 4 – Knöpfe und Ausgabe (GUI)

Anlass: Start/Stopp waren in jedem Reiter zu sehen; "Dateinamen" hatte keine Statusanzeige wie der Lauf.

Änderung: Start/Stopp nur im Reiter "Lauf"; Fortschritt, Status und Ausgabe gemeinsam unter allen Reitern.

### Schritt 5 – Zurücksetzen (GUI)

Anlass: "Standardwerte" sah nach dem aktuellen Reiter aus, galt aber für alle.

Änderung: nach oben verschoben als "Alle Einstellungen zurücksetzen".

### Schritt 6 – Abschlusszeile (GUI)

Anlass: Die ganze Zeile in Rot wirkte wie ein Fehler.

Änderung: "Umbenannt" grün, "Fehler" rot, Rest blau; davor "… ohne Fehler abgeschlossen".

### Schritt 7 – Einstellungen sichern (GUI)

Anlass: Zurücksetzen löschte auch eigene Synonyme, es gab keine Sicherung.

Änderung: Knopf "Einstellungen ▾" mit Sichern, Laden, automatischen Sicherungen (höchstens 20) und
Zurücksetzen, das vorher automatisch sichert.

### Schritt 8 – Reiter "Sicherungen verwalten" (neu: foto_backups.py, GUI)

Anlass: Sicherungen sollten aus dem Programm heraus wiederhergestellt und gelöscht werden (statt robocopy).
Name nach Abwägung "Foto Backups" -> "Sicherungen" -> "Sicherungen verwalten" (eindeutige Begriffe).

Änderung: Liste aller Sicherungen, Wiederherstellen, Löschen in den Papierkorb (sonst Rückfrage für endgültig).
"Dateinamen" ist jetzt der Reiter ganz rechts.

### Schritt 9 – Liste und verwaiste Sicherungen (GUI)

Anlass: Testlauf: Die Liste nutzte den Platz nicht; Sicherungen von Fotos aus gelöschten Ordnern störten.

Änderung: Die Liste füllt den Reiter; Filter "Alle / Nur mit Foto / Nur ohne Foto (verwaist)".

### Schritt 10 – Sicherung je Lauf, echtes Rückgängig (Kern, foto_backups.py)

Anlass: Wiederherstellen sollte auch für einen ganzen Lauf gehen, nicht nur je Foto.

Änderung: Sicherung in `Laeufe\<Datum_Uhrzeit>\` mit lauf.json und lauf.jsonl (Original, Sicherung,
KI-Protokoll-Eintrag vorher). Rückgängig nimmt Fotos UND KI-Protokoll zurück, neuester Lauf zuerst; gesperrt,
wenn ein späterer Lauf dieselben Fotos geändert hat. Ansicht "Läufe" / "Einzelne Fotos".

Fehler im Test: WinError 206 bei Pfaden über 260 Zeichen (Langpfade in Windows aus) -> Pfade mit `\\?\`.

### Schritt 11 – KI-Tags verbessert (Kern)

Anlass: Auswertung eines Testlaufs (CSV und KI-Protokoll) ergab fünf Verbesserungen.

Änderung: allgemeine Begriffe weglassen, wenn ein genauerer da ist (Fahrzeug neben LKW); Regel "Dokument nur
für abfotografiertes Papier"; neue Synonyme (Moos, Künstliche Intelligenz/KI, Mehrzahl-Formen wie Paletten,
Rohre, Regale; Werkshalle -> Werkhalle). Lastwagen -> "LKW" (ein v15-Test erwartete diese Schreibweise).

### Schritt 12 – Beschreibungen ersetzen (Kern, GUI)

Anlass: Frage, was ein späterer Lauf mit einem besseren Modell macht - alte KI-Beschreibungen blieben stehen.

Änderung: Schalter "Vom Foto-Tagger geschriebene Beschreibungen ersetzen". Das KI-Protokoll merkt sich die
geschriebenen Beschreibungen (ältere werden aus CSVs rekonstruiert); eigene Beschreibungen bleiben immer.

### Schritt 13 – Bibliotheken und Angleichung (Kern, GUI)

Anlass: Synonyme sollten als Datei bereitstehen, z. B. auch für andere Sprachen.

Änderung: Synonyme_Deutsch.txt, Marken.txt, Unerwuenschte_Tags_Deutsch.txt in
`%APPDATA%\Foto_tagger\Bibliotheken`. Bearbeitbar (auch während eines Laufs), "#" schaltet ab, Updates ergänzen
nur Fehlendes, eigene Einträge in der Oberfläche haben Vorrang. Mehrzahl wird an vorhandene eigene Tags
angeglichen (Hinweis in der CSV). Alte Einstellungen werden übernommen (Stand 23).

### Schritt 14 – Fenster breiter (GUI)

Anlass: Bei 150 % Skalierung waren Inhalte abgeschnitten. Änderung: Fenster öffnet 1200 breit.

### Schritt 15 – Gleiches Modell überspringen, Temperatur 0 (Kern, GUI)

Anlass: Testbefund: qwen3-vl lieferte bei Temperatur 0,2 in 16 von 44 Fotos andere Tags als im Lauf davor.

Änderung: KI-Protokoll merkt das Modell je Foto; "Schon mit diesem KI-Modell getaggte Bilder überspringen".
Temperatur-Standard 0 (alte Einstellung 0,2 wird auf 0 umgestellt).

Weiterer Befund: Gemma 4 12B ca. 88 s je Bild, rund 20-mal langsamer und nicht klar besser -> Empfehlung
qwen3-vl-8b-instruct. Die Restzeit-Berechnung wurde geprüft und ist korrekt.

### Schritt 16 – Start/Stopp farbig (GUI)

Anlass: Man sollte sofort sehen, was gerade möglich ist.

Änderung: Start grün, Stoppen rot, gesperrt grau - immer nur einer farbig.

### Schritt 17 – Ausgabe beim Löschen von Läufen (foto_backups.py)

Anlass: Die Ausgabe nannte nicht, wie viele Fotos betroffen sind.

Änderung: "Lauf 19.11.2026 16:32 gelöscht mit 34527 Fotos (…)" und Gesamtzahl. Ohne Tausenderpunkt.

### Schritt 18 – Tests (`tests\`)

Tests laufen isoliert (eigener TEMP- und APPDATA-Ordner) - vorher störte die Sperre eines laufenden Foto-Taggers.
Neue Testdateien für Einstellungen, Sicherungen, Tag-Qualität, Beschreibungen, Bibliotheken.

Stand: 585 bestanden, 3 bekannte Fehlschläge (test_v09, Startdialog im Terminal).
Backslashes im Docstring verdoppelt (sonst SyntaxWarning).

### Schritt 19 – Einzahl der KI an vorhandene Mehrzahl angleichen (Kern, GUI, `tests\test_v26_bibliotheken.py`)

Anlass: Auswertung von drei Läufen vom 19.11.2026 (`Tagging_Auswertung_*.csv`, Foto_tagger_KI_Tags.json; 864
CSV-Zeilen, 546 Protokolleinträge). Neben dem eigenen Tag "Bretter" setzte die KI zusätzlich "Brett" (3 Fotos),
früher ebenso "Palette" neben "Paletten". Ursache: Die Synonymliste macht aus "Bretter" der KI "Brett", die
Angleichung an den Bestand kannte aber nur Mehrzahl -> Einzahl.

Änderung: neue Funktion mehrzahl_im_bestand() (Umkehrung von einzahl_im_bestand, dieselben Regeln und
Mindestlängen, gemeinsame Hilfsfunktion _einzahl_formen); wende_vokabular_an() probiert nach der Einzahl auch
die vorhandene Mehrzahl. CSV-Hinweis wie bisher "An Bestand angeglichen: Brett -> Bretter". Gibt es beide Formen
im Bestand, bleibt die Form der KI. Schalter in der GUI heißt jetzt "Einzahl/Mehrzahl an vorhandene Tags
angleichen" (Tooltip ergänzt).
Weitere Befunde der Auswertung (keine Fehler): Lauf 2 lief noch mit Temperatur 0,2 (Einstellungssicherung von
13:34, Protokolleinträge ohne "modell") - daher bei gleicher Eingabe nur 58 von 220 Stadl-Fotos mit gleichen
Tags; Temperatur 0 ist mit einem zweiten Lauf noch zu prüfen. 271 Protokolleinträge ohne "modell" werden beim
nächsten Lauf einmal neu getaggt. digiKam-TagsList wird wie vorgesehen nur bei Fotos mit vorhandener TagsList
ergänzt.

Tests: 16 neue Prüfungen (Brett -> Bretter, Palette -> Paletten, Baum -> Bäume, Haus -> Häuser, Auto -> Autos;
kein Reis -> Reise, Eis -> Eisen, Rind -> Rinde, West -> Westen). Stand: 601 bestanden, 3 bekannte Fehlschläge
(test_v09). Kombidatei neu erzeugt, liefert dasselbe Ergebnis.

### Schritt 20 – Start-Knopf blau (GUI)

Anlass: Der grüne Start-Knopf lud zu sehr zum Klicken ein.

Änderung: Start in Reiter-Blau (#1E4E8C, beim Darüberfahren #2A62AA), Stoppen bleibt rot, gesperrt grau.

Tests: test_v15_dateinamen_reiter 23 bestanden.

### Schritt 21 – Regeln für die KI als Bibliothek (Kern, GUI, `tests\`)

Anlass: Die Regeln für die KI standen nur im Feld des Reiters "KI & Programme" (bzw. fest im Kern). Wie bei
Synonymen und unerwünschten Tags sollen sie als bearbeitbare Datei extern liegen - auch für Mehrsprachigkeit.

Änderung: Neue Bibliothek KI_Regeln_Deutsch.txt in `%APPDATA%\Foto_tagger\Bibliotheken`, eine Regel pro Zeile
(Kommas, "=" und "->" gehören zum Text), "#" schaltet ab, Updates ergänzen nur fehlende Regeln. Jede Datei, deren
Name mit "KI_Regeln" beginnt, wird mitgelesen (z. B. KI_Regeln_Englisch.txt) und nicht mehr als Synonymliste
gelesen. Kern: EINGEBAUTE_KI_REGELN (bisher PROMPT_REGELN), PROMPT_REGELN = nur noch eigene Regeln,
ki_regeln() = Bibliothek + eigene (doppelte einmal), baue_prompt() nutzt ki_regeln(); lade_bibliotheken() liefert
zusätzlich "regeln" und "regel_dateien". GUI: Feld heißt "Eigene Regeln für die KI", darunter Zeile
"Bibliotheken" mit Anzahl der Regeln und Knopf "Bibliotheken öffnen" (wie im Reiter "digiKam & Vokabular").
Umstellung (Einstellungs-Stand 24): Gespeicherte eingebaute Regeln wandern in gespeicherter Reihenfolge in die
Datei (der Prompt bleibt Zeichen für Zeichen gleich), eigene bleiben im Feld, ab Stand 18 selbst gelöschte
eingebaute Regeln werden in der Datei mit # abgeschaltet.

Tests: test_v26_bibliotheken Teil 9 und 10 neu (16 Prüfungen); test_v12, test_v15, test_v26_tag_qualitaet auf
EINGEBAUTE_KI_REGELN bzw. die wirksamen Regeln umgestellt. Stand: 618 bestanden, 3 bekannte Fehlschläge
(test_v09). Probe mit einer Kopie der echten Einstellungen: Feld danach leer, Prompt identisch.

### Schritt 22 – Tatsächlich antwortendes Modell, keine Embedding-Modelle (Kern)

Anlass: Auswertung des Laufs vom 19.11.2026 17:58 (111 Fotos): Als Modell war versehentlich
"text-embedding-nomic-embed-text-v1.5" gewählt. Eine Testanfrage zeigte: LM Studio leitet Chat-Anfragen an ein
Embedding-Modell still an das geladene qwen3-vl-8b-instruct weiter. CSV und KI-Protokoll vermerkten aber das
Embedding-Modell -> "Gleiches Modell überspringen" griff nicht, alle 111 Fotos wurden erneut getaggt (25 mit
geänderten KI-Tags), und beim nächsten qwen-Lauf würden sie wieder getaggt.

Änderung: analysiere_bild() merkt sich das laut Antwort tatsächlich verwendete Modell (LETZTES_ANTWORT_MODELL);
verarbeite_bild() schreibt dieses in CSV-Spalte "Modell" und ins KI-Protokoll, Hinweis "Geantwortet hat X
(gewählt: Y)" und eine Warnung je Lauf. ist_embedding_modell(): modell_liste() lässt Embedding-Modelle weg (die
Auswahl in der Oberfläche springt dann auf ein Bild-Modell), waehle_modell() bricht bei einem gewählten
Embedding-Modell mit klarer Meldung ab. Ein Zeit-Hinweis überschreibt frühere Hinweise nicht mehr.

Weiterer Befund: Gleiche Fotos, gleiches Modell (qwen), Temperatur 0 (Läufe 17:47 und 17:58): nur 45 von 111
Antworten identisch, 58 als Menge gleich - auch Temperatur 0 liefert in LM Studio nicht immer dieselben Tags.
Schutz vor wechselnden Tags ist daher vor allem "Gleiches Modell überspringen". Die 111 Protokolleinträge mit
dem Embedding-Modell wurden nicht vom Programm geändert, sondern auf Wunsch einmalig von Hand auf
qwen3-vl-8b-instruct gesetzt (nur das Feld "modell"; vorher Sicherung
Foto_tagger_KI_Tags_Sicherung_vor_Modellkorrektur_2026-11-19.json im Bilderordner).

Tests: test_v26_tag_qualitaet Teil 6 (8 Prüfungen). Stand: 626 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt, gleiches Ergebnis.

### Schritt 23 – Schreibweise: eigenes Synonym und häufigste Form (Kern, GUI, `tests\test_v26_bibliotheken.py`)

Anlass: Vergleichsläufe vom 19.11.2026 18:20 und 18:26 lieferten einmal "Homag", einmal "HOMAG". Im Bilderordner
stehen beide Schreibweisen als eigene Tags (HOMAG 28-mal, Homag 10-mal in den Tag-Feldern). Richtig ist HOMAG
(Vorgabe: "Homag = HOMAG").
Ursachen: (1) Die Vorlage-Liste (sammle_vokabular_aus_bestand) nahm die zuerst gefundene Schreibweise statt der
häufigsten. (2) Die Schreibweise aus den vorhandenen Tags hatte Vorrang sogar vor einem eigenen Synonym - ein
Eintrag "homag = HOMAG" hätte nichts bewirkt.

Änderung: Vorlage-Liste nimmt die häufigste Schreibweise (wie schon sammle_bestand). wende_vokabular_an(): ein
EIGENES Synonym (Oberfläche) gilt genau so, wie es eingetragen ist, auch gegen andere Groß-/Kleinschreibung im
Bestand. Eingebaute/Bibliotheks-Synonyme lassen der vorhandenen Schreibweise weiter den Vorrang (Lkw bleibt Lkw).
Tooltip "Eigene Synonyme" angepasst. Eigene Tags in den Fotos werden weiterhin nie umgeschrieben.

Tests: test_v26_bibliotheken Teil 8b (5 Prüfungen). Stand: 631 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt, gleiches Ergebnis.

### Schritt 24 – Release-Notes Nachtrag (Release_Notes_Foto_tagger_V26.11.20_Nachtrag.md)

Anlass: Release-Notes für die Weiterentwicklung seit den ersten Release-Notes.

Änderung: Release-Notes aus den Schritten 3 bis 23 als Markdown-Datei, auf Wunsch ohne PDF (daher ohne
Screenshots und ohne farbige Überschriften). Versionsnummer bleibt Arbeitsstand V26.11.20, bis der
Freigabetag feststeht. Das bisherige PDF Release_Notes_Foto_tagger_V26.11.20.pdf bleibt unverändert.

### Schritt 25 – Freigabe V26.11.20 am 20.11.2026, Doku und Paket

Anlass: Entwicklung abgeschlossen, Freigabetag = 20.11.2026 - die Versionsnummer V26.11.20 stimmt damit, es war
nichts umzubenennen (VERSION, Fenstertitel, bat, test_v15, Ordner- und Dateinamen passen bereits).

Änderung: Neue Anleitung als Markdown (Anleitung_Foto_tagger_V26.11.20.md, ohne PDF) mit den Kapiteln aus der
Übergabeliste: alles lokal (Ausnahme OpenStreetMap), Bibliotheken, digiKam (nie gleichzeitig, Gesichtserkennung),
Temperatur 0 und Modellwechsel, "Gedächtnis"-Dateien samt Folgen bei Verlust, Modellempfehlung. Release-Notes
auf die Freigabe gestellt. Kopf dieses Docstrings angepasst. CLAUDE.md (Übergabe) neu angelegt.

Hinweis beim Bauen: 'Hidden import "tzdata" not found' ist harmlos.
Danach auf Wunsch Doku final als PDF: Anleitung_Foto_tagger_V26.11.20.pdf mit neuen Screenshots aller sechs
Reiter aus der echten Oberfläche (eigener APPDATA-Ordner, neutrale Beispielpfade wie `D:\Fotos\Beispiel` und
`C:\Users\<Benutzer>\`..., keine persönlichen Daten) und Release_Notes_Foto_tagger_V26.11.20.pdf (vollständig:
Neuerungen seit v15, Umstieg, Funktionsumfang, Erkenntnisse, Verlauf v1-v15). Beide ersetzen die PDFs vom
19.11.2026; die Markdown-Dateien sind die Quelltexte (Nachtrag-Datei in den Release-Notes aufgegangen).
Paket Foto_tagger_V26.11.20_Paket.zip: Quellcode, Tests, Kombidatei, `dist\Foto_tagger.exe` samt ExifTool,
beide PDFs, CLAUDE.md. Nicht im Paket: Foto_tagger.spec (enthält den Benutzerpfad, entsteht beim Bauen neu).

### Schritt 26 – "Nur Fotos aus dem gewählten Bilderordner" standardmäßig aus (GUI, `tests\test_v26_foto_backups.py`)

Anlass: Im Reiter "Sicherungen verwalten" soll der Filter beim Start abgewählt sein.

Änderung: backup_nur_ordner startet mit False - es werden zunächst alle Sicherungen im Sicherungsordner
gezeigt; der Filter lässt sich weiter einschalten. Anleitung (Text und Screenshot) angepasst, PDF neu erzeugt.

Tests: neue Prüfung "Standard ... ist aus". Stand: 632 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt.

### Schritt 27 – Vorbereitung der Veröffentlichung (Kern, GUI, neue Dateien, Doku, `tests\test_v26_tag_qualitaet.py`)

Anlass: Das Programm soll anderen zugänglich gemacht werden (z. B. auf GitHub).

Änderung: Kennung gegenüber OpenStreetMap/Nominatim jetzt "Foto-Tagger/26.11.20" (+ PROJEKT_URL, sobald die
Projektadresse feststeht) statt "lokaler_foto_tagger_script" - deren Nutzungsregeln verlangen eine eindeutige
Programmkennung. Quellenangabe "Ortsdaten © OpenStreetMap-Mitwirkende" im Hinweis zum GPS-Schalter, in der
Ausgabe beim Start eines Laufs mit Ortsauflösung, in Anleitung, Release-Notes und README.
Neue Dateien: LICENSE (MIT, Name des Rechteinhabers noch einzutragen), THIRD_PARTY_LICENSES.txt (vollständige
Lizenztexte von Python, Tcl/Tk, openai samt Abhängigkeiten, Pillow, geopy, PyInstaller-Bootloader, Hinweis zu
ExifTool/Perl), README.md für GitHub, .gitignore, `docs\bilder` (Screenshots ohne persönliche Daten).
Anleitung: neues Kapitel 13 "Lizenz, Haftung und Quellen"; Release-Notes: Abschnitt "Lizenz und Weitergabe".

Tests: Teil 7 in test_v26_tag_qualitaet (4 Prüfungen). Stand: 636 bestanden, 3 bekannte Fehlschläge
(test_v09). Kombidatei neu erzeugt. Die EXE muss neu gebaut werden (geänderte Kennung).

### Schritt 28 – Rechteinhaber in LICENSE, Projektadresse (LICENSE, Kern)

Anlass: Name für den Copyright-Vermerk der MIT-Lizenz und GitHub-Konto angegeben.

Änderung: "Copyright (c) 2026" mit dem Namen des Rechteinhabers (einzige gewollte Namensnennung im Paket).
PROJEKT_URL = https://github.com/Weberbeis/foto-tagger - die Kennung gegenüber OpenStreetMap lautet damit
"Foto-Tagger/26.11.20 (+https://github.com/Weberbeis/foto-tagger)". Keine Mailadresse im Programm.

Test angepasst (prüfte den alten Kennungstext in der ganzen Datei und fand ihn im Verlauf): jetzt "Nominatim
wird mit der Programmkennung angelegt" und "GitHub-Adresse ohne Mail". Stand: 637 bestanden, 3 bekannte
Fehlschläge (test_v09). Kombidatei neu erzeugt.

### Schritt 29 – Robustheit nach externer Code-Review (foto_backups.py, Kern, Tests)

Anlass: Eine externe Prüfung (Checkliste mit 7 Punkten) wurde am Code nachvollzogen; 4 Punkte trafen zu.

Änderung 1 (foto_backups.py): Beim Rückgängigmachen wurde ein Schreibfehler am KI-Protokoll nur ausgegeben - der
Lauf galt trotzdem als "zurückgenommen", Fotos und Protokoll passten dann nicht zusammen (z. B. wenn OneDrive die
Datei gerade sperrt). Jetzt: bis zu 3 Versuche (PROTOKOLL_VERSUCHE), danach zählt es als Fehler mit Hinweis
"Wiederherstellen wiederholen"; der Lauf wird NICHT markiert. Ein zweites Zurücknehmen ist gefahrlos.

Änderung 2 (Kern): ExifTool hatte kein Zeitlimit. Jetzt EXIFTOOL_TIMEOUT_SCHREIBEN = 120 s für das Schreiben
eines Bildes; danach wird ExifTool samt Unterprozess (perl.exe) per taskkill beendet - ein einfaches kill()
ließe die Pipes offen und das Programm hinge weiter. Eine halbe Zwischendatei "`<bild>_exiftool_tmp`" wird
entfernt (sie ließe sonst jeden weiteren Schreibversuch scheitern). Das Bild zählt als "Fehler Schreiben", der
Lauf geht weiter. Das Einlesen ganzer Ordner bleibt bewusst ohne Limit (10000 Fotos dauern länger als 120 s -
die Empfehlung "ein Limit für alle Aufrufe" hätte das Einlesen großer Ordner abgebrochen).

Änderung 3 (Kern): Nach einem Schreibfehler wird die Lauf-Sicherung des Bildes nicht mehr verworfen - nach einem
abgebrochenen ExifTool ist nicht sicher, dass das Bild unverändert ist. Bei einem Protokollfehler VOR dem
Schreiben (Bild sicher unberührt) wird sie weiterhin verworfen.

Änderung 4 (Kern): Ohne JSON-Schema wird nur noch wiederholt, wenn der BadRequest erkennbar am Antwortformat
liegt (schema_nicht_unterstuetzt); andere Ursachen (Modell, Bildinput, Parameter) bleiben sichtbar.

Nicht übernommen: Prüfsummen für Sicherungen (Sicherung wird je Lauf frisch kopiert, Größenprüfung erkennt
Teilkopien; Hashes würden jeden Lauf bremsen), echte Vision-Prüfung der Modelle (Nicht-Vision-Modelle führen
sofort zu "Fehler KI", nach 5 in Folge bricht der Lauf ab), Linux-Pfadannahme im Test (reines Windows-Programm).

Tests: neu `tests\test_v26_robustheit.py` (27 Prüfungen, u. a. hängendes ExifTool mit Unterprozess); test_v09
(BadRequest mit/ohne Schemabezug), Integrationstest (Sicherung bleibt nach Schreibfehler); ExifTool-Attrappen
in test_v09-v14 nehmen das neue timeout-Argument an. Stand: 666 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt. Die EXE muss neu gebaut werden.

### Schritt 30 – Spaltenbreiten im Reiter "Sicherungen verwalten" (GUI, `tests\test_v26_foto_backups.py`)

Anlass: Mit der neu gebauten EXE war die Spalte "Lauf vom" zu schmal, das Datum abgeschnitten ("20.11.2026 19:5"),
ebenso "552,9 ME" in "Größe" - feste Pixelbreiten reichen bei Windows-Skalierung (125/150 %) nicht.

Änderung: Die Breite der Spalten richtet sich zusätzlich nach einem Mustertext, gemessen in der echten Schrift
(Datum mit Uhrzeit, "888,8 MB", "888888", "Lauf vom ..."); die bisherigen Werte gelten als Mindestbreite.

Tests: 3 neue Prüfungen in test_v26_foto_backups. Stand: 669 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt. Die EXE muss neu gebaut werden.

### Schritt 31 – Kopfbereich: Überschrift weg, Links zu Doku und Update-Prüfung (GUI, Anleitung, Tests)

Anlass: Die Überschrift "Was soll bearbeitet werden?" war überflüssig; gewünscht waren Links zur Anleitung, zu
den Release-Notes und eine Update-Prüfung über GitHub.

Änderung: Kopfrahmen ohne Überschrift (ttk.Frame statt LabelFrame - dieser ließ oben eine leere Lücke). Rechts
in der Statuszeile die Links "Anleitung", "Release Notes" und "Nach Updates suchen". Die PDFs werden neben der
EXE (Windows-ZIP) oder eine Ebene darüber (EXE in "dist") gesucht, bevorzugt zur laufenden Version; fehlen sie,
öffnet sich die Markdown-Fassung im GitHub-Projekt. "Nach Updates suchen" fragt NUR auf Klick die GitHub-API
(releases/latest) im Hintergrund ab, vergleicht die Versionsnummer (v26.11.20 -> (26, 11, 20)) und bietet bei
einer neueren Version an, die Release-Seite zu öffnen; ohne Verbindung wird angeboten, die Release-Seite im
Browser zu öffnen. Übertragen wird nur die Programmkennung (User-Agent). Anleitung Kapitel 4.1 ergänzt.

Tests: 12 neue Prüfungen in test_v26_foto_backups (Dokumentsuche, GitHub-Ersatz, Versionsvergleich,
Update-Rückfrage, keine Verbindung - ohne echtes Netz). Live geprüft: GitHub meldet v26.11.20 = aktuell.

Stand: 681 bestanden, 3 bekannte Fehlschläge (test_v09). Kombidatei neu erzeugt. Die PDFs (Screenshots des
Kopfbereichs) und die EXE müssen zur Freigabe neu erzeugt werden.

### Schritt 32 – Reiter "Dateinamen bereinigen", gemessene Mindestbreite, Umbruch in der Ausgabe (GUI, Tests)

Anlass: "Dateinamen" sagte nicht, was der Reiter tut; in der Ausgabe waren lange Zeilen (Tags, Ort) nur per
Querscrollen lesbar.

Änderung: Reiter heißt "Dateinamen bereinigen". Mindestbreite zuerst fest auf 900 gesetzt - die Prüfung im
echten Fenster zeigte, dass das bei Windows-Skalierung (133 %) nicht reicht (Reiter abgeschnitten, Links über
dem ExifTool-Status). Jetzt misst mindestbreite() Reiterleiste und Kopfzeile in der echten Schrift (bei 133 %
rund 1200 px, mindestens 900). Ausgabe mit Zeilenumbruch an Wortgrenzen; Folgezeilen rücken bis hinter die
Bildnummer ein ("[10000/10000] "), damit jedes Foto als Block erkennbar bleibt; die waagrechte Bildlaufleiste
entfällt.

Tests: test_v15 und test_v26_foto_backups angepasst (Reitername), 4 neue Prüfungen (Umbruch, Einrückung,
Mindestbreite, Reiterleiste passt). Stand: 685 bestanden, 3 bekannte Fehlschläge (test_v09). Kombidatei neu
erzeugt. Anleitung und Release-Notes (Reitername, Details zum Bereinigen) folgen später.

### Schritt 33 – Kleinere Reiterschrift (GUI, `tests\test_v26_foto_backups.py`)

Anlass: Die Reiter brauchten viel Breite; eine etwas kleinere Schrift bleibt gut lesbar.

Änderung: Reiter in Segoe UI 9 statt 10 (wie die übrige Oberfläche), Innenabstand 12 x 5 statt 14 x 6 -
als Konstanten REITER_SCHRIFT / REITER_ABSTAND, die auch mindestbreite() verwendet (gemessen in Fettschrift,
weil der aktive Reiter fett ist). Bei 133 % Skalierung bestimmt jetzt die Kopfzeile die Mindestbreite
(rund 1160 statt 1200 px); die Reiterleiste hat Luft. Stand: 685 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt.

### Schritt 34 – Spalte "Status" im Reiter "Sicherungen verwalten" (GUI, `tests\test_v26_foto_backups.py`)

Anlass: "zurückgenommen am 21.11.20…" war abgeschnitten - in Schritt 30 hatte die Status-Spalte keinen
Mustertext bekommen.

Änderung: Mustertext = längster möglicher Status (Läufe: "unvollständig (abgebrochen?) - rückgängig möglich",
jetzt Konstante LAUF_STATUS_UNVOLLSTAENDIG, bzw. "zurückgenommen am …"; Einzelne Fotos: längster der drei
`STATUS_*-Texte`). Bei Mindestbreite im echten Fenster geprüft: vollständig lesbar. Tests: 2 neue Prüfungen.

Stand: 687 bestanden, 3 bekannte Fehlschläge (test_v09). Kombidatei neu erzeugt.

### Schritt 35 – Knopf "Alle markieren" auch bei den Läufen, mit Umschalten (GUI, `tests\test_v26_foto_backups.py`)

Anlass: In der Ansicht "Läufe" fehlte "Alle markieren"; gewünscht: nochmals drücken hebt die Auswahl auf.

Änderung: Knopf zwischen "Liste aktualisieren" und "Markierte Läufe rückgängig machen" - in beiden Ansichten
gleich: sind alle Einträge markiert, heißt er "Auswahl aufheben" und hebt die Auswahl auf, sonst markiert er
alle (auch wenn nur ein Teil markiert war). Der Text folgt jeder Auswahländerung (auch Strg+A und Mausklick)
und springt nach "Liste aktualisieren" zurück; feste Knopfbreite, damit die Leiste nicht springt.
backups_alle_markieren() (Strg+A-Verhalten) bleibt. Bei Mindestbreite im echten Fenster geprüft: alle Knöpfe
in einer Zeile. Beschriftungen bleiben groß ("Markierte Läufe …") - Schaltflächen beginnen in Windows immer
mit Großbuchstaben. Tests: 5 neue Prüfungen. Stand: 692 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt.

### Schritt 36 – Einzelne Einträge per Klick ab-/anwählen (GUI, `tests\test_v26_foto_backups.py`)

Anlass: Nach "Alle markieren" ließ ein Klick nicht einzelne Fotos abwählen - der Standard der Liste markierte
stattdessen NUR den angeklickten Eintrag (alle anderen waren weg). Zum Aussortieren unpraktisch.

Änderung: In beiden Listen schaltet ein einfacher Klick die Markierung EINES Eintrags um (wie ein Häkchen);
Umschalt-Klick (Bereich) und Strg-Klick bleiben wie gewohnt, Klicks auf Spaltenköpfe ebenso. Der Knopf
"Alle markieren"/"Auswahl aufheben" folgt dem. Erklärtext des Reiters ergänzt ("Ein Klick markiert einen
Eintrag oder hebt die Markierung wieder auf."). Tests: 4 neue Prüfungen (Abwählen bei "alle", erneut
markieren, Knopftext, Strg-Klick unberührt). Stand: 696 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt.

### Schritt 37 – Rückfrage "Läufe rückgängig": Fotos nicht doppelt zählen (GUI, `tests\test_v26_foto_backups.py`)

Anlass: Bei zwei Läufen über denselben Ordner (3 + 6 Fotos) meldete die Rückfrage "9 Foto(s) erhalten den

Stand VOR dem Lauf zurück" - betroffen waren aber nur 6 verschiedene Fotos.

Änderung: fotos_text_fuer_laeufe() zählt verschiedene Fotos; bei Überschneidung "6 Foto(s) (9 Sicherungen)",
sonst wie bisher "9 Foto(s)". Am Ablauf ändert sich nichts (neuester Lauf zuerst, bereits zurückgenommene
übersprungen). Tests: Rückfrage-Prüfung angepasst, 1 neue Prüfung. Stand: 697 bestanden, 3 bekannte
Fehlschläge (test_v09). Kombidatei neu erzeugt.

### Schritt 38 – Einzelne Fotos: bei mehreren Sicherungen je Foto älteste oder neueste wählen (GUI, Tests)

Anlass: Nach "Alle markieren" in der Ansicht "Einzelne Fotos" brach "Markierte wiederherstellen" ab, sobald ein
Foto Sicherungen aus mehreren Läufen hatte ("Bitte pro Foto nur eine Sicherung markieren").

Änderung: Statt abzubrechen fragt das Programm: Ja = älteste Sicherung je Foto (Stand vor dem ersten Lauf,
meist das Original; Einmal-Sicherungen und `*_original` zählen als älteste), Nein = neueste (Stand vor dem
letzten Lauf), Abbrechen = nichts tun. Danach die gewohnte Rückfrage mit der Anzahl. Neue Funktionen
mehrfach_gesicherte_fotos() und eine_sicherung_je_foto(). Wie bisher beim Wiederherstellen einzelner Fotos
werden die Läufe dabei nicht als "zurückgenommen" markiert. Tests: 8 neue Prüfungen (Auswahl je Foto, echtes
Wiederherstellen neueste/älteste, Abbrechen). Stand: 705 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt.

### Schritt 39 – Ende von EXE_erstellen.bat (EXE_erstellen.bat)

Anlass: Nach dem Bauen sprang das Explorer-Fenster von "dist" in den Vordergrund, die neue EXE ließ sich aber
erst starten, nachdem das Konsolenfenster ("Drücken Sie eine beliebige Taste") beendet war.

Änderung: Nach erfolgreichem Bauen kein Explorer und kein "pause" mehr, sondern eine Auswahl
(choice): S = Foto_tagger direkt starten, O = Ordner dist öffnen, N = beenden (nach 60 s automatisch N);
danach schließt sich das Fenster selbst. Bei Fehlern bleibt es wie bisher mit "pause" offen, damit die
Meldung lesbar ist. Datei bleibt CRLF/ASCII. Der neue Schluss wurde einzeln getestet (Standard N nach Ablauf
der Zeit, Ende erreicht, Rückgabe 0); die bat selbst baut weiterhin nur der Nutzer. Vom Nutzer beim echten
Bauen bestätigt: alle drei Auswahlen (S, O, N) funktionieren.

### Schritt 40 – Rückfrage "älteste/neueste Sicherung" mit klaren Knöpfen (GUI, `tests\test_v26_foto_backups.py`)

Anlass: Die Auswahl aus Schritt 38 lief über Ja/Nein/Abbrechen ("Ja = älteste ...") - irreführend, weil die
Frage keine Ja/Nein-Frage ist.

Änderung: Neuer kleiner Dialog waehle_knopf() mit beschrifteten Knöpfen "Älteste Sicherung", "Neueste
Sicherung", "Abbrechen" (Esc und Schließen-Kreuz = Abbrechen, zentriert über dem Fenster, modal). Im echten
Fenster per Screenshot geprüft. Tests: 3 neue Prüfungen (Beschriftung, Knopf liefert Wert, Abbrechen), mit
Notbremse, damit ein Testdialog nie hängen bleibt. Stand: 708 bestanden, 3 bekannte Fehlschläge (test_v09).
Kombidatei neu erzeugt. Vom Nutzer mit der neuen EXE getestet: Wiederherstellen mit Auswahl funktioniert,
Bezeichnungen eindeutig.

### Schritt 41 – Freigabe V26.11.21 am 21.11.2026, Doku und Veröffentlichung (Kern, bat, Tests, Doku, README)

Anlass: Schritte 26-40 im echten Betrieb getestet; Freigabe als neue Version am selben Tag.

Änderung: VERSION = "26.11.21", Kopf-Docstring, Titel in EXE_erstellen.bat, Test "Fenstertitel" (test_v15).
Doku-Quelltexte umbenannt in Anleitung_Foto_tagger_V26.11.21.md / Release_Notes_Foto_tagger_V26.11.21.md.
Anleitung: Reiter "Dateinamen bereinigen" ausführlich (Dateitypen, alle Regeln, Sonderzeichen, Duplikate),
Sicherungen verwalten (Alle markieren/Auswahl aufheben, Klick zum Ab-/Anwählen, älteste/neueste Sicherung,
3 Versuche beim KI-Protokoll), Ausgabe mit Umbruch, Mindestbreite, Ende von EXE_erstellen.bat, zwei neue
Zeilen in der Fehlerbehebung (ExifTool-Zeitlimit, KI-Protokoll gesperrt), Programmkennung allgemein
"`Foto-Tagger/<Version>`". Release-Notes: neuer Abschnitt "Neu in V26.11.21" (Sicherheit, Oberfläche,

Sonstiges, bewusst nicht Übernommenes), Zeile V26.11.21 im Entwicklungsverlauf, Qualitätssicherung 19
Testdateien / 711 Prüfungen, V26.11.20-Teil bleibt vollständig erhalten. README: Dateinamen der Version,
neue Funktionen. Neue Screenshots aller sechs Reiter (eigenes APPDATA, neutrale Beispielpfade, in
"Sicherungen verwalten" neutrale Beispiel-Läufe), auch in `docs\bilder`; PDFs neu erzeugt (Anleitung 20 Seiten
mit 6 Screenshots, Release-Notes 7 Seiten; geprüft: ohne persönliche Daten). Die PDFs von V26.11.20 sind im
Paket nicht mehr enthalten (bleiben im GitHub-Release V26.11.20). Stand: 708 bestanden, 3 bekannte
Fehlschläge (test_v09). Kombidatei neu erzeugt. Die EXE muss mit der neuen Versionsnummer neu gebaut werden.
Nachtrag: Ordner vom Nutzer in Foto_tagger_V26.11.21 umbenannt (aus der laufenden Sitzung heraus nicht
möglich - das Claude-Programm hielt den Ordner offen) und EXE neu gebaut. Anleitung Kapitel 1: Grafikkarte
herstellerneutral ("mindestens 8 GB Grafikspeicher – NVIDIA, AMD oder Intel Arc (alles, was LM Studio
unterstützt)"; Tempoangabe ausdrücklich auf NVIDIA gemessen) - der Foto-Tagger selbst nutzt keine Grafikkarte,
das macht LM Studio. PDF neu erzeugt (beim ersten Versuch war es im PDF-Programm geöffnet und wurde nicht
überschrieben - geprüft: neue Fassung in allen Paketen). Windows-ZIP Foto_tagger_V26.11.21_Windows.zip
(560 Dateien, 50,3 MB), Quellcode-Ordner (39 Dateien) und Foto_tagger_V26.11.21_Paket.zip (594 Dateien)
erzeugt. Tests im umbenannten Ordner: nur die 3 bekannten Fehlschläge.
Veröffentlicht auf GitHub am 21.11.2026: Release v26.11.21 ("Foto-Tagger V26.11.21", neuestes Release), Datei
Foto_tagger_V26.11.21_Windows.zip mit identischer SHA256-Prüfsumme; Quellcode im Projekt identisch mit dem
lokalen Stand (alle Dateien per Git-Prüfsumme verglichen), alte V26.11.20-Doku im Hauptordner entfernt.

### Schritt 42 – Kleinkorrekturen nach weiterer externer Code-Review (Kern, dateinamen_bereinigen.py, Tests)

Anlass: Externe Prüfung mit 5 Punkten, am Code nachvollzogen. Für die nächste Version, noch nicht veröffentlicht.

Änderung 1 (Foto_tagger_Tests_komplett.py): Kopf nannte noch "V26.11.20" und "13 Testdateien" - jetzt Stand
V26.11.21 und "alle_tests.py und 18 Testdateien" (die Prüfung sprach von 12 - tatsächlich 19 Blöcke).

Änderung 2 (dateinamen_bereinigen.py): index.json der KI-Protokoll-Sicherung wird mit "with" geschrieben und
gelesen (vorher json.dump/json.load(open(...)) - Datei erst beim Aufräumen geschlossen). Im Programm keine
weitere solche Stelle.

Änderung 3 (Kern): Typografische Anführungszeichen („ “ ” ‚ ‘ ’ « » ‹ ›) am Rand eines KI-Tags werden entfernt
(TYPO_ANFUEHRUNGSZEICHEN) - vorher verwarf FREMDE_SCHRIFT den ganzen Tag. Griechisch/Kyrillisch werden
weiterhin bewusst verworfen (bei Mehrsprachigkeit später anpassen).

Nicht übernommen: "/" statt "`\`" in den Protokollschlüsseln (nur Windows; vorhandene Protokolle mit über
10000 Einträgen müssten umgewandelt werden) und Abbau der globalen Variablen (Architektur, siehe Idee
"Kern in Module aufteilen"). Tests: 1 neue Prüfung (Anführungszeichen). Stand: 709 bestanden, 3 bekannte
Fehlschläge (test_v09). Kombidatei neu erzeugt. Die EXE muss für einen Test neu gebaut werden.
Ergänzung nach einer weiteren Bewertung (ChatGPT, Gesamturteil 8,5/10, "jetzt absichern statt neue Funktionen"):

Änderung 4 (neu `tests\test_v26_dateinamen_kollisionen.py`, 25 Prüfungen): Regeln und Namenskollisionen von
dateinamen_bereinigen.py ohne Oberfläche - Groß-/Kleinschreibung (foto.jpg belegt: "FOTO (2).JPG" ->
FOTO_1.JPG, "Foto (1).jpg" -> Foto_2.jpg), Zählerreihen (Bild_9/Bild_10 belegt -> Bild_11, Serie_99/Serie_100
belegt -> Serie_101, Jahreszahl Jahr_2019 ist kein Zähler -> Jahr_2019_1), mehrere Dateien mit demselben Ziel,
Duplikat-Kennzeichnung, Sonderzeichen, unberührte PDFs/Ordner/Endungen, Konfliktkopien, echtes Umbenennen
(nichts überschrieben, jeder Inhalt genau einmal) und Rückgängig. Das bestehende Verhalten war bereits richtig.

Änderung 5 (neu requirements-build.txt, EXE_erstellen.bat): feste Paketversionen statt "pip install --upgrade"
(openai==3.57.0, pillow==13.0.0, geopy==2.5.0, pyinstaller==6.22.3 - die erprobten Versionen); die bat prüft,
ob die Datei da ist, und installiert mit "pip install -r requirements-build.txt". Datei bleibt CRLF/ASCII;
per "pip install --dry-run" geprüft. Anleitung (Kapitel 3, Markdown) und README entsprechend; die Datei kommt
in Quellcode-Ordner und Paket. Kombidatei-Kopf: 19 Testdateien. Stand: 734 bestanden, 3 bekannte
Fehlschläge (test_v09).

### Schritt 43 – Datenintegrität: vier Randfälle nach "harter" externer Prüfung (foto_backups.py,

dateinamen_bereinigen.py, Kern, Tests, Anleitung):

Anlass: Externe Prüfung (ChatGPT) mit drei reproduzierten Fehlern; alle am Code bestätigt und per Gegentest
gegen den veröffentlichten Stand V26.11.21 nachgewiesen (die neuen Tests schlagen dort fehl). Dabei ein vierter
gefunden. Für die nächste Version, noch nicht veröffentlicht.

Änderung 1 (foto_backups.py, _setze_ki_protokoll): Ein nicht löschbares Journal wurde in Schritt 29 als
"harmlos" übergangen - falsch: Das Journal enthält den Stand NACH dem Lauf und hat beim Laden Vorrang, beim
nächsten Start kam der alte Stand zurück, der Lauf galt aber als zurückgenommen. Jetzt gehört das Löschen
des Journals zur Anpassung (3 Versuche, sonst Fehler; ein späterer Versuch setzt den Stand erneut).

Änderung 2 (foto_backups.py): Langpfade (über 260 Zeichen) auch bei den Prüfungen, ob das Original noch da
ist (Übersicht "fehlen", Status "Original vorhanden", Ordner vorhanden, Lauf zurücknehmen) - vorher galt ein
Foto mit Langpfad als "nicht mehr an diesem Ort" und wurde nicht zurückgesetzt, obwohl die Sicherung
(mit Langpfad geschrieben) vorhanden war.

Änderung 3 (foto_backups.py, laeufe_zuruecknehmen): Übersprungene Fotos (nicht mehr am Ort) zählen jetzt für
die Markierung mit - vorher wurde ein Lauf trotzdem als "zurückgenommen" markiert (gab ältere Läufe frei).

Änderung 4 (dateinamen_bereinigen.py, zurueck): Statt die ganze Protokoll-Sicherung zurückzukopieren, werden
nur die Einträge tatsächlich zurückbenannter Dateien umgestellt (umgekehrte Richtung über
stelle_protokolle_um, vorher gesichert). Vorher: War ein alter Name inzwischen von einer anderen Datei belegt,
wurde die Umbenennung übersprungen, das Protokoll aber trotzdem zurückgesetzt - die Tags zeigten auf die
fremde Datei; außerdem gingen Protokoll-Einträge späterer Tagging-Läufe verloren. Übersprungene Dateien
bleiben im Rückgängig-Protokoll für einen späteren Versuch.

Änderung 5 (Kern, main): Lässt sich der Doppelstart-Schutz nicht einrichten, bricht ein SCHREIBENDER Lauf mit
klarer Meldung ab (vorher: weiter ohne Sperre - zwei Läufe hätten gleichzeitig dieselben Fotos, Sicherungen
und das KI-Protokoll schreiben können). Analysieren und Vergleichsmodus brauchen keine Sperre.

Nicht übernommen (P2, später): sys.stdout-Umleitung der Oberfläche durch einen Logger ersetzen.

Tests: test_v26_robustheit Teile 7-9 (Journal gesperrt, Langpfad Byte für Byte, fehlendes Foto,
Dateinamen-Rückgängig mit belegtem Namen und späterem Eintrag), test_v14 (Abbruch statt "weiter ohne Sperre",
Vergleichsmodus läuft). Anleitung (Markdown): Rückgängig beim Umbenennen, neue Zeile Fehlerbehebung.

Stand: 753 bestanden, 3 bekannte Fehlschläge (test_v09). Kombidatei neu erzeugt.

Vorbereitung der Freigabe V26.11.22 (Nutzerentscheid: Nummer erst am echten Freigabetag 22.11.2026 setzen,
keine Zusatznummer am selben Tag - die Update-Prüfung vergleicht nur drei Stellen): Release-Notes-Quelltext
mit Titel V26.11.22, "Über diese Version" (Wartungsversion, Update empfohlen), Abschnitt "Neu in V26.11.22"
(vier behobene Randfälle als Vorher/Jetzt-Tabelle, weitere Änderungen), Zeile im Entwicklungsverlauf,
Qualitätssicherung 19 Testdateien / 756 Prüfungen (für V26.11.21 waren es 18 Testdateien - die dortige
Angabe "19" war um eins zu hoch). Checkliste für den Freigabetag in CLAUDE.md; Hilfsskripte dauerhaft in
`Desktop\Foto_tagger_Werkzeuge` (außerhalb des Projekts, enthalten lokale Pfade). VERSION bleibt bis dahin
"26.11.21". Ordner vom Nutzer schon am 21.11. in Foto_tagger_V26.11.22 umbenannt (Freigabe trotzdem am 22.11.).

Vereinbart für danach: Umbau der Oberfläche nach dem UI-Konzept des Nutzers (Reiter nach Arbeitsablauf,
beschriftete Rahmen, Modus als Auswahlknöpfe, Sicherungs-Einstellungen in den Reiter "Sicherungen") als
eigene Version - Einzelheiten und Entscheidungen in CLAUDE.md.

Freigabe vorbereitet (Nutzerwunsch, Nummer bleibt bis zum 22.11.): Skript `Desktop\Foto_tagger_Werkzeuge\`
freigabe.py stellt alle versionsabhängigen Stellen in einem Zug um (sperrt sich vor dem Freigabetag) - an
einer Kopie des Projekts erprobt: alle Stellen gefunden, bat bleibt CRLF, 753 Tests bestanden, Probe-PDFs
mit V26.11.22 (Anleitung 20 Seiten/6 Bilder, Release-Notes 8 Seiten), ohne persönliche Daten. Die Hilfsskripte
(Screenshots, PDFs, Pakete) lesen Projektordner und VERSION jetzt selbst. Außerdem ui_prototyp.py mit
Entwürfen der neuen Oberfläche (`ui_entwurf\*.png`) - vom Nutzer abgenommen, Vorlage für den Umbau.

### Schritt 44 – Personen ohne Gesichtsrahmen (Kern, test_v07, Release-Notes)

Anlass: Frage des Nutzers, wie Bilder mit vielen (4+) Personen aus digiKam behandelt werden. Befund: Die Anzahl
spielt keine Rolle (alle Namen als Liste, keine Grenze). Aber Personen, die in digiKam OHNE Gesichtsrahmen
zugewiesen wurden, stehen nur als "People/Name" in der TagsList (kein RegionName) - sie wurden nur im Kontext
an die KI erkannt, sonst wie Sach-Tags behandelt: Bild galt als "bereits getaggt", Name konnte in die
Vorlage-Liste, die Angleichung an den Bestand und die digiKam-Hierarchie geraten. Gelöscht wurde nichts.

Änderung: personennamen_von erkennt zusätzlich die Zweige People/Personen/Person in TagsList ("/") und
Lightroom-HierarchicalSubject ("`|`"), auch verschachtelt ("People/Familie/Fritz" -> Fritz); ein oberster Tag
"Personen" ohne Namen bleibt Sach-Tag. Damit gilt es überall gleich (getaggt-Prüfung, Vorlage, Bestand,
Hierarchie, plane_tags: die KI kann keinen Personennamen hinzufügen); kontext_tags nutzt die gemeinsame Prüfung.

Tests: test_v07 Teil 3b (7 Prüfungen: Personen nur in TagsList, Lightroom-Zweig, 6 Personen auf einem Bild
davon eine ohne Rahmen, oberster Tag "Personen", Vorlage, Hierarchie) - gegen den alten Stand 6 Fehlschläge.

Stand: 760 bestanden, 3 bekannte Fehlschläge (test_v09). Kombidatei neu erzeugt. Kommt mit V26.11.22.

Außerdem UI-Entwurf nachgebessert (Probelauf "verarbeiteten Bildern", Überspringen mit "Personen allein zählen
nicht", Vorsilben-Feld volle Breite, CSV-Name im Vergleichsmodus, "3 Läufe") - Programm unverändert.

Außerdem (nur Nutzerdaten, mit Zustimmung und Sicherung Bibliotheken_Sicherung_2026-11-21_175513): erweiterte
Bibliotheken eingespielt, Fehlzuordnungen mit # abgeschaltet (man = Mann, rock(s) = Fels, plane = Flugzeug,
blüte = Blume, berger/bergen = Berg). Die eingebauten Listen enthalten weiter rad/berger/bergen (offen).

### Schritt 45 – Allgemeiner Begriff ersetzt alten genaueren KI-Tag: beide gingen verloren (Kern, test_v07)

Anlass: Echter Lauf des Nutzers (42 Fotos, Gewünscht 5-8): Ein Foto hatte den alten KI-Tag "Auto", die KI
lieferte diesmal "Fahrzeug". "Fahrzeug" wurde als allgemeiner Begriff weggelassen (wegen "Auto"), danach "Auto"
als alter KI-Tag entfernt - am Ende stand keines von beiden im Bild. Ursache: entferne_oberbegriffe verglich mit
ALLEN Subject/Keywords, also auch mit alten KI-Tags, die im selben Schritt ersetzt werden.

Änderung: neue Funktion bleibende_eigene_tags - verglichen wird nur noch mit Tags, die sicher bleiben (eigene
Tags und geschützte, d. h. Personen und eigene digiKam-/Lightroom-Hierarchie). Die Schutzregel aus plane_tags
steckt jetzt in geschuetzte_tags und wird von beiden Stellen genutzt (gleiches Ergebnis wie vorher).

Tests: test_v07 Teil 9 (5 Prüfungen: Auto -> Fahrzeug, beide genannt, eigener Lkw, alter KI-Tag zugleich eigener
digiKam-Tag) - gegen den alten Stand schlägt "Fahrzeug bleibt" fehl. Stand: 765 bestanden, 3 bekannte
Fehlschläge (test_v09). Kombidatei neu erzeugt. Kommt mit V26.11.22.

### Schritt 46 – Freigabe V26.11.22 am 22.11.2026 (Kern, bat, Tests, Doku, README; Skript freigabe.py)

Anlass: Wartungsversion mit den Fehlerbehebungen der Schritte 42-45 (Datenintegrität, Tag-Logik), vorbereitet am
21.11.2026, freigegeben am echten Freigabetag.

Änderung: VERSION = "26.11.22", Kopf-Docstring, Titel in EXE_erstellen.bat, Test "Fenstertitel" (test_v15),
Doku-Quelltexte umbenannt (_V26.11.22), Titel der Anleitung, README-Dateinamen, alte PDFs V26.11.21 aus dem
Projektordner entfernt. Danach Screenshots, PDFs, Tests, EXE, Pakete (Ergebnisse unten nachtragen).

Ergebnisse: Screenshots aller sechs Reiter mit Fenstertitel V26.11.22 und neutralen Pfaden (`docs\bilder`).
Release-Notes ergänzt (Über diese Version und Entwicklungsverlauf-Zeile V26.11.22 um die Schritte 44/45,
OpenStreetMap-Kennung im Beispiel 26.11.22). PDFs neu gebaut: Anleitung 861 KB, Release-Notes 271 KB;
Quelltexte ohne Namen und Benutzerpfade. Tests: 765 bestanden, 3 bekannte Fehlschläge (test_v09);
Kombidatei neu erzeugt (gleiches Ergebnis).
EXE vom Nutzer gebaut (erstmals mit requirements-build.txt). Quellcode-Ordner 41 Dateien (Fundstellen der
Datenprüfung nur Platzhalter `C:\Users\Benutzer` bzw. `\x` und der Rechteinhaber in LICENSE), Windows-ZIP 560 Dateien
/ 50.3 MB, internes Paket 596 Dateien / 51.1 MB. Auf GitHub veröffentlicht, per API geprüft: Release v26.11.22
(kein Entwurf), ZIP-SHA256 identisch, 40 von 41 Dateien Byte für Byte identisch, alte V26.11.21-Doku entfernt;
nur .gitignore fehlte (Web-Upload übergeht versteckte Dateien) - vom Nutzer nachgeladen, erneut geprüft: alle
41 Dateien identisch.

### Schritt 47 – Entwicklungsverlauf ausgelagert (Kern, neu Entwicklungsverlauf.md, README, Anleitung, Hilfsskripte)

Anlass: Der Verlauf im Kopf von Foto_tagger_kern.py war auf rund 680 Zeilen gewachsen (fast ein Fünftel der Datei).
Vereinbarte Reihenfolge nach der Freigabe V26.11.22: erst Kopf auslagern, dann Kern in Module aufteilen.

Änderung: Verlauf, Zusammenfassung nach Bereichen und "Neu in v6-v15" stehen jetzt hier als Markdown
(Schritte als Überschriften, keine doppelten Backslashes mehr; Pfade und Zeichen wie `<`, `*`, `|` in Code-Schrift,
damit GitHub sie anzeigt). Der Kern-Kopf behält Titel, Freigabezeile, PDF-Namen, einen Verweis auf diese Datei und
"Benötigt" - Kern 3500 -> 2822 Zeilen, keine Änderung am Programmcode. Per Skript umgewandelt und geprüft: alle 46
Schritte vorhanden, Wortlaut Wort für Wort gleich, Kern übersetzbar; der alte Kern liegt in
`Foto_tagger_Werkzeuge\alte_staende`. README verlinkt die Datei, Anleitung Kapitel 3 nennt sie (Markdown; PDF erst
bei der nächsten Freigabe). Hilfsskripte: freigabe.py trägt den Freigabe-Schritt jetzt hier ein, zählt die Schritte
seit der letzten Freigabe selbst und hängt sie an die Freigabezeile im Kern an (statt fester Zahlen);
veroeffentlichung.py und paket.py nehmen Entwicklungsverlauf.md mit. Regel 1 in CLAUDE.md angepasst.

Tests: 765 bestanden, 3 bekannte Fehlschläge (test_v09) - unverändert. freigabe.py an einer Kopie erprobt.

### Schritt 48 – Kern in Module aufgeteilt (Kern, neu `ft_*.py`, 4 Quelltext-Prüfungen in Tests, Hilfsskripte)

Anlass: Vereinbarte Reihenfolge nach der Freigabe V26.11.22: nach dem Auslagern des Verlaufs den Kern (rund 2800
Zeilen) in Module aufteilen - ohne Funktionsänderung. Hürde: Oberfläche und Tests setzen Einstellungen und ersetzen
Funktionen direkt am Kern (Tests: 302 Zuweisungen wie `ft.KI_MIN_TAGS = 0`, 109 ersetzte Funktionen wie
`ft.run_exiftool = Attrappe`). Nutzerentscheid: Oberfläche und Tests bleiben, der Kern wird zur Fassade; die neue
Oberfläche setzt die Einstellungen später direkt in `ft_einstellungen`, die Tests folgen Datei für Datei, danach
entfällt die Fassade.

Änderung: Acht Module nach den bisherigen Abschnitten: ft_einstellungen (Einstellungen, eingebaute Listen,
schreibt_dateien), ft_exiftool (ExifTool, Lesen/Schreiben, IPTC), ft_sicherung (Sicherung je Lauf), ft_protokoll
(KI-Protokoll, Journal, alte CSVs), ft_bibliotheken, ft_tags (vorhandene Tags, Personen, Bereinigen, Angleichen,
Tag-Planung, Ortstags), ft_ort (OpenStreetMap), ft_ki (Anfrage, Antwort, Modellwahl). Im Kern bleiben VERSION (für
die Hilfsskripte), verarbeite_bild, CSV/Vergleich, Sperre, main/Lauf und die Startabfrage: 3500 -> 811 Zeilen.
Jeder Name steht genau einmal: Einstellungen werden als `E.NAME` gelesen, Funktionen anderer Module als
`ft_modul.name` aufgerufen; `global`-Anweisungen für fremde Namen wurden zu `E.NAME = ...` bzw. `ft_modul.name = ...`.
Der Kern als Fassade: `ft.NAME` lesen holt den aktuellen Wert aus dem zuständigen Modul, `ft.NAME = Wert` und
`del ft.NAME` werden an alle Module weitergegeben, in denen NAME steht (steht er nirgends, wie `ft.open` in einem
Test: an alle - wie früher in einer Datei). Bei jedem Laden des Kerns werden die Module frisch geladen (Tests laden
den Kern mehrfach und erwarten frische Standardwerte). Umgestellt per Skript mit symtable (dieselbe Analyse wie
Python selbst) und Ersetzung nur an den Fundstellen - Kommentare und Formatierung bleiben; 310 Verweise und 4
`global`-Anweisungen umgestellt, jeder Name in jedem Modul auflösbar. Skript und alter Kern in
`Foto_tagger_Werkzeuge\alte_staende`.

Tests: Beim ersten Lauf in einer Arbeitskopie waren alle Verhaltenstests grün; es scheiterten nur 4 Prüfungen, die
im QUELLTEXT nach einem Text suchen (der steht jetzt in einem Modul bzw. als `E.NAME`): test_v09 (Client mit
timeout -> ft_ki.py), test_v12 (eingebaute Regeln -> ft_einstellungen.py), test_v26_robustheit (Zeitlimit beim
Schreiben: `timeout=E.EXIFTOOL_TIMEOUT_SCHREIBEN`), test_v26_tag_qualitaet (Nominatim-Kennung -> ft_ort.py). Nur
diese 4 Zeilen angepasst. Stand: 765 bestanden, 3 bekannte Fehlschläge (test_v09) - wie vorher; Kombidatei neu
erzeugt (gleiches Ergebnis). Kern und Oberfläche mit den echten Bibliotheken geladen: Einstellungen kommen im
zuständigen Modul an, Fenstertitel stimmt. Hilfsskripte: veroeffentlichung.py und paket.py nehmen alle `ft_*.py`
mit, freigabe.py findet VERSION ohne die frühere Folgezeile; an einer Kopie erprobt.

Erprobung durch den Nutzer: EXE mit den Modulen gebaut (PyInstaller hat sie ohne Änderung an der Spec gefunden),
echter Lauf über einen Testordner mit 14 Fotos: alle "Aktualisiert", kein Fehler; KI, ExifTool-Schreiben, Marker,
"KI-Beschreibung ersetzt", alte KI-Tags ersetzt und CSV-Bericht arbeiten wie vorher.

### Schritt 49 – Problembild-Erkennung (neu `ft_bildpruefung.py`, Kern, ft_einstellungen, GUI, Tests, Anleitung)

Anlass: Wunsch des Nutzers (21.11.2026): fehlerhafte Fotos (schwarz, komplett unscharf) im Lauf auflisten.
Bisher zählten schwarze Fotos als "Fehler KI" und konnten den Lauf nach 5 in Folge abbrechen; unscharfe Fotos
wurden gar nicht erkannt. Vereinbart: als eigenes Modul nach dem Aufteilen des Kerns, mit viel Zeit zum Erproben.

Messung vorab (nur gelesen) an 56 echten Fotos des Nutzers (Großglockner, Testordner), rund 20 ms je Foto: Die
Schärfe über das ganze Bild (Varianz nach Laplace-Filter) hielt ein scharfes Motiv vor glatter Wand für das
unschärfste Foto (Wert 90) - Fehlalarm. Deshalb Schärfe je Kachel (4 x 4), gewertet die zweitschärfste: das
einzige verwackelte Foto 162, weiche aber brauchbare Kompaktkamera-Fotos 210-230, übliche 300-2000. Die Werte hängen
von Kamera und Messauflösung ab; mit einem einzigen verwackelten Beispiel ist keine sichere Grenze möglich -> nur
Hinweis, Grenze einstellbar (Standard 180), weitere Abstimmung an echten Fotos offen. Schwarze/leere Fotos waren
nicht dabei; dafür eindeutige Merkmale (Helligkeit und Streuung der Grauwerte).

Änderung: `ft_bildpruefung.pruefe_bild` (Pillow erst beim Prüfen geladen; nicht prüfbar = kein Urteil, die KI
entscheidet wie bisher). Fast schwarz (Helligkeit < 20 und Streuung < 12), fast weiß (> 240), einfarbig (Streuung
< 5) -> ohne KI "Übersprungen (zu dunkel/zu hell/einfarbig)", Messwerte im Hinweis, zählt nicht für den Abbruch.
Möglicherweise unscharf -> trotzdem getaggt, Hinweis "möglicherweise unscharf (Schärfe X, Grenze Y)". Nach
"Ergebnis: …" die Liste "Bitte ansehen (N):" mit Pfad und Grund (Fehler, zu wenige KI-Tags, Problembild,
unscharf). Neue Einstellungen PROBLEMBILDER_UEBERSPRINGEN, UNSCHAERFE_HINWEIS (beide an), UNSCHAERFE_GRENZE und
die Messgrenzen in ft_einstellungen; in der Oberfläche zwei Häkchen und die Grenze im Reiter "Lauf". Nebenbei:
"Geantwortet hat …" überschrieb bisher einen schon gesetzten Hinweis, jetzt wird angehängt. Anleitung (Markdown):
Einstellungen, Ausgabe ("Bitte ansehen"), CSV-Hinweis, Fehlerbehebung.

Tests: neu `tests\test_v26_bildpruefung.py` (35 Prüfungen: erzeugte schwarze/weiße/graue Bilder, Nachtaufnahme mit
Lichtern kein Problembild, scharf/weichgezeichnet, scharfes Motiv vor glatter Wand nicht unscharf, kaputte und
winzige Dateien, Grenze 0/hoch, Einbau in verarbeite_bild, ganzer Lauf mit 6 schwarzen Fotos ohne Abbruch, Liste).
Zwei bestehende Testdateien nutzen einfarbige Testbilder für andere Zwecke (Integrationstest ExifTool,
Beschreibung ersetzen): dort die Prüfung mit einer kommentierten Zeile aus. Stand: 800 bestanden, 3 bekannte
Fehlschläge (test_v09); Kombidatei um die neue Datei ergänzt (20 Testdateien), gleiches Ergebnis. Oberfläche
geprüft (Screenshot): die drei Felder stehen im Reiter "Lauf". Noch nicht veröffentlicht.

Erste Erprobung (22.11.2026, nur gelesen): Der Nutzer hat den Testordner um echte Problemfotos ergänzt (21 Fotos).
Gemeldet wurden genau die 8 Problemfotos: 1x "zu hell" (überbelichtet, Helligkeit 254), 7x "möglicherweise
unscharf" - Finger vor der Linse (Schärfe 5, 7, 7), Foto zu drei Vierteln vom Finger verdeckt (65), zwei dunkle,
verwackelte Raumaufnahmen mit Wand im Bild (104, 106), die verwackelten Figuren (162). Alle 13 guten Fotos ohne
Meldung (Schärfe 313-2517) - kein Fehlalarm, keines übersehen; großer Abstand zur Grenze 180, sie bleibt. Ein
schwarzes Foto war nicht dabei (durch die erzeugten Testbilder abgedeckt).
Danach Lauf des Nutzers mit der neu gebauten EXE im Vergleichsmodus über denselben Ordner: identisches Ergebnis
(1x "Übersprungen (zu hell)" mit Messwerten, 7 Hinweise mit Schärfewert, keine Meldung bei den guten Fotos). Dabei
sichtbar: Die völlig unscharfen Fotos (Schärfe 5-7) bekamen von der KI unbrauchbare Tags ("Farbverlauf, Rot,
Abstrakt", "Unschärfe, Formen, Braun", "Farbe, Abstrakt, Tönung").

### Schritt 50 – „Völlig unscharf“ ohne KI überspringen (ft_bildpruefung, ft_einstellungen, GUI-Text, Tests, Anleitung)

Anlass: Erprobung im Testordner (Schritt 49): Die völlig unscharfen Fotos (Finger vor der Linse, Schärfe 5-7)
bekamen von der KI nur Suchmüll ("Farbverlauf, Rot, Abstrakt"), je nach Lauf mal 2, mal 3 Tags - ob sie
beschrieben wurden, war Zufall. Ab Schärfe 65 (Foto teilweise verdeckt) lieferte die KI noch Brauchbares; gute Fotos
liegen ab 313. Nutzerentscheid: unter Schärfe 20 ohne KI überspringen.

Änderung: Neue Einstellung VOELLIG_UNSCHARF_GRENZE = 20 (0 = aus); darunter gilt ein Foto als Problembild
"völlig unscharf" und wird mit PROBLEMBILDER_UEBERSPRINGEN wie "zu dunkel" ohne KI übersprungen ("Übersprungen
(völlig unscharf)", Messwerte im Hinweis, in der Liste "Bitte ansehen"). Darüber bis UNSCHAERFE_GRENZE bleibt es beim
Hinweis. Text des Häkchens in der Oberfläche und Anleitung ergänzt; keine neue Eingabe in der Oberfläche.

Tests: test_v26_bildpruefung: das bisher stark weichgezeichnete Testbild (Schärfe 5) fällt jetzt zu Recht unter
"völlig unscharf" - aufgeteilt in leicht unscharf (Schärfe um 65, Hinweis) und völlig unscharf (Überspringen);
neu: Grenze 0 = aus, Status beim Verarbeiten, Eintrag in der Liste (38 Prüfungen). Nachmessung Testordner (nur
gelesen): genau die drei Fotos mit Schärfe 5-7 sind "völlig unscharf", sonst unverändert. Stand: 803 bestanden,
3 bekannte Fehlschläge (test_v09); Kombidatei neu erzeugt.

### Schritt 51 – Neue Oberfläche: Reiter nach Arbeitsablauf (GUI, GUI-Tests, Anleitung Kapitel 4, README, Hilfsskripte)

Anlass: UI-Konzept des Nutzers (21.11.2026) und daraus der Prototyp `ui_prototyp.py`, vom Nutzer abgenommen
(inklusive Nachträgen). Vereinbart als eigener Schritt nach Aufteilen des Kerns und Problembild-Erkennung; der Nutzer
hat den Umbau am 22.11.2026 angestoßen.

Änderung: Reiter "Fotos taggen", "Metadaten schreiben", "Schlagwörter", "KI-Einstellungen", "Sicherungen",
"Dateinamen bereinigen" mit beschrifteten Rahmen (blaue, fette Überschrift, Stil "Gruppe.TLabelframe"), teils
zweispaltig, Aufbau wie im Prototyp: Modus als Auswahlknöpfe (Normaler Durchlauf / Vergleichsmodus + Bezeichnung /
Nur analysieren) statt zwei Häkchen - die Schlüssel NUR_VERGLEICHEN/NUR_ANALYSIEREN bleiben und werden in beide
Richtungen abgeglichen; Probelauf in einer Zeile "nach [N] verarbeiteten Bildern stoppen"; "Welche Bilder
überspringen?" samt Problembild-Häkchen und Unschärfe-Grenze; Ortsdaten über die volle Breite, Vorsilben-Feld über
die ganze Zeile; Tag-Anzahl (Mindestzahl/Gewünscht/Höchstzahl) in einer Zeile, Min/Max aus "KI & Programme" hierher;
Vorlage + Höchstzahl in einer Zeile; Modell-Parameter zweispaltig; Sicherungs-Einstellungen (Originale sichern,
Sicherungsordner) oben im Reiter "Sicherungen", darunter die Verwaltung. Startleiste (Start/Stoppen, Ordner/Bericht/
Vergleich öffnen) nur unter den vier Einstellungs-Reitern. Feste Statuszeile über der Ausgabe (Bilder gesamt, Offen,
Bereits getaggt, Modell) aus den Zeilen "Bestandsaufnahme: …" und "Modell: …". "Bibliotheken öffnen" zusätzlich im
Menü "Einstellungen ▾". "Lauf/Läufe" durch richtige Einzahl/Mehrzahl ersetzt (laeufe_text). Einstellungsschlüssel,
Hinweise und `self.vars` unverändert - gespeicherte Einstellungen gelten weiter, an der Verarbeitung ändert sich
nichts. Alte Reiternamen in Meldungen, Kommentaren, Anleitung (Kapitel 4 neu, Verweise in Kapitel 1, 3, 7, 8, 10,
12) und README ersetzt; Screenshot-Skript und PDF-Bildzuordnung auf die neuen Reiter umgestellt (neue Dateinamen
`reiter_fotos_taggen/metadaten/schlagwoerter/ki/sicherungen/dateinamen.png`).

Tests: test_v26_einstellungen_sichern Teil 6 (11 Prüfungen: jedes Feld hat ein Element und einen Reiter, alle
Rahmen wie im Entwurf, Modus in beide Richtungen, Startleiste je Reiter, Statuszeile, Einzahl/Mehrzahl, Werte
vollständig). Dabei gefunden und behoben: Beim Klick auf "Vergleichsmodus" setzte die Rückmeldung des ersten
Häkchens die Auswahl zurück, bevor das zweite gesetzt war - der Modus wird jetzt vorher gemerkt. Angepasst, weil
beabsichtigt geändert: Menüeinträge (+ "Bibliotheken öffnen"), Reiterliste, zwei Rückfragen ("2 Läufe" statt
"2 Lauf/Läufe"). Stand: 813 bestanden, 3 bekannte Fehlschläge (test_v09); Kombidatei neu erzeugt. Geprüft am echten
Fenster (2560 x 1440): passt mit 1332 px auf den Arbeitsbereich (1368), Ausgabe 10 Zeilen, Mindestbreite 1087 px;
höchster Reiter "Schlagwörter" (Textfelder auf 3 Zeilen verkürzt). Screenshots aller Reiter geprüft. Noch nicht
veröffentlicht; bei der Freigabe `docs\bilder` erneuern und die alten Bilddateien entfernen.

### Schritt 52 – Rückfrage zur Sicherung beim Start, Zusammenfassung am Laufende (GUI, Tests, Anleitung)

Anlass: Rückmeldung des Nutzers zur neuen Oberfläche: Bei ausgeschalteter Sicherung fehlte beim Start der
eindeutige Hinweis, dass ein Wiederherstellen NICHT mehr möglich ist; bei eingeschalteter Sicherung fehlte der
Hinweis, dass es ein Backup gibt, das zurückgeschrieben werden kann; am Ende eines Laufs fehlte eine Zusammenfassung
des Ergebnisses, die mit OK bestätigt werden muss. (Bisher eine Zeile "Sicherung: AUS - Originale werden nicht
gesichert!" in der Start-Rückfrage, am Ende nur die Statuszeile.)

Änderung: `sicherungs_hinweis_start` - eigener Absatz zur Sicherung in der Start-Rückfrage (nur bei schreibenden
Läufen): an mit Sicherungsordner -> Ziel (`…\Laeufe`) und "ganzer Lauf im Reiter Sicherungen rückgängig"; an ohne
Ordner -> "*_original" neben den Fotos, nur einzelne Fotos zurücksetzbar; aus -> "ACHTUNG – SICHERUNG IST AUS!
… Wiederherstellen ist danach NICHT möglich", Ja/Nein mit Warnsymbol und Vorauswahl "Nein". `zusammenfassung_lauf` +
`merke_laufzeile` - nach jedem Tagging-Lauf (auch Vergleich/Analyse) eine Meldung mit OK: Dauer (gestoppt),
Ergebnis, Abbruchzeile, "Bitte ansehen: N Foto(s)", Sicherung (N Fotos gesichert, rückgängig möglich / Sicherung war
AUS – nicht rückgängig / *_original / kein Foto verändert / Vergleich und Analyse: nichts verändert), CSV-Bericht;
Warnsymbol bei Fehlern, Abbruch oder ohne Sicherung mit Änderungen. Nicht bei Dateinamen- und Sicherungs-Aufgaben
und nicht beim Schließen während eines Laufs. Daten kommen aus der Ausgabe des Kerns - am Kern nichts geändert.

Tests: test_v26_einstellungen_sichern Teil 7 (11 Prüfungen: drei Sicherungs-Fälle beim Start, Zusammenfassung mit
Sicherung, ohne Sicherung, Vergleichsmodus, nichts geändert/gestoppt, Abbruch, Meldung erscheint nach dem Laufende
genau einmal, keine Meldung bei anderen Aufgaben). Anleitung Kapitel 4.2 (Markdown) ergänzt. Stand: 824 bestanden,
3 bekannte Fehlschläge (test_v09); Kombidatei neu erzeugt.
Nachtrag nach Rückmeldung des Nutzers (Bildschirmfoto der Rückfrage): Die Windows-Standardmeldung kann weder rote
Schrift noch eigene Knöpfe. Jetzt eigener Dialog (`waehle_knopf` erweitert um farbige Überschrift mit Symbol,
vorausgewählten Knopf und rote Gefahren-Knöpfe): ohne Sicherung rote Überschrift "ACHTUNG – SICHERUNG IST AUS!",
Knöpfe "Auf eigene Gefahr ohne Sicherung starten" (rot) und "Abbrechen" (vorausgewählt, Enter bricht ab); mit
Sicherung grüne Überschrift "SICHERUNG IST AN", Knöpfe "Starten" / "Abbrechen". Beide Dialoge als Bild geprüft
(Fokus richtig). Zweiter Nachtrag (Bildschirmfoto der Zusammenfassung): Knopf "Bericht öffnen" fehlte, um die
gemeldeten Fotos schnell zu finden - die Zusammenfassung nutzt jetzt denselben Dialog: Überschrift "Lauf beendet …"
(blau, bei Fehlern/Abbruch/ohne Sicherung rot mit Warnsymbol), Knöpfe "Bericht öffnen" (öffnet den CSV-Bericht
dieses Laufs; fehlt er, Fehlermeldung) und "OK" (vorausgewählt). Test: Knöpfe, Vorauswahl, geöffneter Bericht
(13 Prüfungen in Teil 7). Anleitung 4.2 an die neuen Dialoge angepasst. Stand: 826 bestanden, 3 bekannte
Fehlschläge (test_v09); Kombidatei neu erzeugt.

### Schritt 53 – „Am Ende den Rechner herunterfahren“ (GUI, Tests, Anleitung)

Anlass: Wunsch des Nutzers: im Reiter "Fotos taggen" eine Option, am Ende den Rechner herunterzufahren (lange Läufe
über Nacht); Wortlaut auf Wunsch "Am Ende den Rechner herunterfahren" (nicht "Nach dem Lauf …").

Änderung: Häkchen im Rahmen "Modus & Umfang" unter dem Probelauf - bewusst nicht in FELDER und nicht gespeichert,
nach jedem Lauf wieder aus (sonst fährt der Rechner Tage später bei einem Testlauf unerwartet herunter). Nur nach
einem normal beendeten Tagging-Lauf (nicht nach eigenem "Stoppen"): `herunterfahren_planen` ruft Windows `shutdown
/s /t 120` auf; ein Fenster (immer im Vordergrund) zeigt die Restzeit, die Zusammenfassung des Laufs und den Knopf
"Herunterfahren abbrechen" (`shutdown /a`, auch beim Schließen-Kreuz); danach erscheint die normale Zusammenfassung.
Keine Meldung, die auf OK wartet und das Herunterfahren blockieren würde. Lässt sich nicht planen/abbrechen:
Fehlermeldung (beim Abbrechen mit Hinweis auf `shutdown /a`). Die Start-Rückfrage nennt es. Nebenbei: Die
LM-Studio-Prüfung im Hintergrund meldete sich nach dem Schließen des Fensters mit einem Fehler zurück - jetzt
abgefangen.

Tests: test_v26_einstellungen_sichern Teil 8 (8 Prüfungen; der echte Befehl ist ersetzt, kein Test fährt etwas
herunter): Häkchen aus und nicht gespeichert, Planen mit 120 s, keine wartende Zusammenfassung, Countdown-Fenster,
Häkchen danach aus, Abbrechen ruft `shutdown /a` und zeigt die Zusammenfassung, kein Herunterfahren nach eigenem
Stoppen oder ohne Häkchen. Anleitung Kapitel 4.2 ergänzt. Stand: 834 bestanden, 3 bekannte Fehlschläge (test_v09);
Kombidatei neu erzeugt.

Erprobung durch den Nutzer am 22.11.2026 (Testordner, 21 Fotos, Lauf 36 s): Countdown-Fenster mit Zusammenfassung
und Windows-Meldung „in 2 Minuten“ erschienen, der Rechner fuhr pünktlich herunter. Zweiter Lauf: „Herunterfahren
abbrechen“ funktionierte, der Rechner blieb an. Nebenbefund: Die Statuszeile zeigt nach dem Lauf noch die
Bestandsaufnahme vom Laufbeginn („Offen: 21“, „Bereits getaggt: 0“, obwohl 17 Fotos aktualisiert wurden) –
behoben in Schritt 54.

### Schritt 54 – Statuszeile am Laufende aktualisiert (Kern, GUI, test_v08, test_v26_einstellungen_sichern)

Anlass: Nebenbefund aus der Erprobung von Schritt 53 – die feste Statuszeile „Bilder gesamt | Offen | Bereits
getaggt“ zeigte nach dem Lauf weiter die Zahlen vom Laufbeginn.

Änderung: Der Kern gibt am Laufende nach „Ergebnis: …“ die Zeile „Bestand nach dem Lauf: N Bilder | Bereits getaggt
(inkl. digiKam): X | Offen: Y“ aus (nur wenn der Lauf Dateien schreibt, also nicht im Vergleichsmodus und nicht bei
„Nur analysieren“). Berechnet ohne erneutes Einlesen der Metadaten: Jedes Bild mit Status „Aktualisiert“ hat
KI-Tags bekommen; neu hinzu zählen nur die, die vorher weder Sach-Tags noch Beschreibung hatten. Die Oberfläche liest
diese Zeile wie die Bestandsaufnahme und aktualisiert damit die Statuszeile. Keine Änderung an der Verarbeitung.

Tests: test_v08 Teil 6 (ein Bild war schon getaggt, 10 aktualisiert → getaggt 10, offen 2), test_v26_einstellungen_sichern
(Statuszeile aus „Bestand nach dem Lauf“). Stand: 836 bestanden, 3 bekannte Fehlschläge (test_v09); Kombidatei neu
erzeugt.

### Schritt 55 – Kopf der Kombidatei ohne feste Versionsnummer (`Foto_tagger_Tests_komplett.py`)

Anlass: Externe Einschätzung – im Kopf der Kombidatei stand noch "Stand: Foto_tagger V26.11.21", weil weder
`freigabe.py` noch `kombi_update.py` diese Zeile anpassen. Außerdem fehlten Prüfern beim Hochladen die
Nachbardateien, sodass die Tests der Oberfläche und der Sicherungen nicht vollständig liefen.

Änderung: Kopf nennt keine feste Version und keine feste Zahl der Testdateien mehr (verweist auf `VERSION` im Kern)
und zählt auf, welche Dateien im selben Ordner liegen müssen (Kern, `ft_*.py`, GUI, `foto_backups.py`,
`dateinamen_bereinigen.py`). Nur Kommentartext, keine Änderung an Programm oder Tests.

Tests: Kombidatei syntaktisch geprüft, `kombi_update.py` meldet keine Abweichung zu `tests\`.

### Schritt 56 – Berichte mit „_“ vorne, auch über „Dateinamen bereinigen“ (ft_einstellungen, Kern, ft_protokoll, GUI, dateinamen_bereinigen.py, Tests, Anleitung)

Anlass: Wunsch des Nutzers – die CSV-Berichte sollen im Explorer immer als erste stehen. Ein „_“ reicht: Der
Explorer sortiert ihn vor Ziffern und Buchstaben (wirkt bei Sortierung nach Name).

Änderung:
- Neue Berichte heißen `_Tagging_Auswertung_DATUM.csv`, `_Tagging_Vergleich_DATUM.csv` und
  `_Modellvergleich_Uebersicht.csv` (`BERICHT_VORSILBE`, `VERGLEICH_DATEI`, neu `VERGLEICH_DATEI_ALT` in
  ft_einstellungen).
- Alte Namen gelten weiter: `ft_protokoll.alte_auswertungen` sucht beide Schreibweisen (Rekonstruktion alter
  KI-Tags/-Beschreibungen), „Bericht öffnen“ nimmt den neuesten Bericht beider Schreibweisen, `vergleich_pfad` (Kern)
  führt eine vorhandene alte Übersicht weiter, wenn es die neue noch nicht gibt. Vorhandene Dateien benennt der
  Foto-Tagger nie selbst um (Gedächtnis-Dateien).
- „Dateinamen bereinigen“: neue Regel 5 – Berichte mit altem Namen (`Tagging_Auswertung_*`, `Tagging_Vergleich_*`,
  `Modellvergleich_Uebersicht*.csv`) bekommen ein „_“, mit Plan und Rückgängig wie bei Fotos; andere CSV-Dateien
  bleiben. Gibt es den Namen mit „_“ schon, kein Hochzählen, sondern Hinweis und Eintrag in `Konfliktkopien.csv`
  (sonst würde eine falsche Übersicht weitergeführt). Häkchen „Auch CSV-Berichte des Foto-Taggers umbenennen“ im
  Reiter (Standard an, nicht gespeichert). Meldungen sagen „Datei(en)“ statt „Bild-/Videodateien“, der Plan nennt
  Berichte getrennt.
- Anleitung: neue Namen in Kapitel 4, 9 und Dateiübersicht, Absatz zu den Berichten in 4.7.

Tests: test_v15_dateinamen_reiter Teil 7 (8 Prüfungen: Häkchen an/aus, Plan nennt Berichte, Hinweis bei vorhandener
Übersicht mit „_“, andere CSV unverändert, beide Schreibweisen gelesen, Rückgängig), test_v12 (neue Namen;
`vergleich_pfad` neu/alt/beide); Suchmuster in fünf Testdateien auf die neuen Namen umgestellt (die Tests mit alten
CSV-Namen in test_v09/test_v11 prüfen weiter das Lesen alter Berichte). Stand: 846 bestanden, 3 bekannte
Fehlschläge (test_v09); Kombidatei neu erzeugt. Noch nicht in der echten Oberfläche erprobt.

### Schritt 57 – Knopf „Protokollordner öffnen“ im Reiter „Dateinamen bereinigen“ (GUI, dateinamen_bereinigen.py, test_v15_dateinamen_reiter, Anleitung)

Anlass: Der Nutzer fand den Umbenennungsplan nur über den langen Pfad
(`%APPDATA%\Foto_tagger\Dateinamen_Protokolle\<Ordnername>_<Kennung>`); er möchte ältere Rückgängig-Protokolle
ansehen bzw. sich vergewissern können.

Änderung: Fünfter Knopf „Protokollordner öffnen“ öffnet den Protokollordner des gewählten Bilderordners im Explorer.
Gibt es für diesen Bilderordner noch keinen, wird mit Hinweis der gemeinsame Ordner aller Bilderordner geöffnet;
gibt es gar keine Protokolle, nur ein Hinweis. `ablage()` hat dafür `anlegen=False`, damit beim Nachsehen keine
leeren Ordner entstehen.

Tests: test_v15_dateinamen_reiter (fünf Knöpfe; ohne Protokolle nur Hinweis und nichts angelegt; nach dem Plan der
richtige Ordner; anderer Bilderordner → gemeinsamer Ordner, kein leerer Unterordner). Stand: 849 bestanden,
3 bekannte Fehlschläge (test_v09); Kombidatei neu erzeugt.

### Schritt 58 – Trenner zwischen Reitern und Ausgabe, Reiter beim Lauf einklappen (GUI, test_v26_einstellungen_sichern, Anleitung)

Anlass: Bei einem Lauf über 288 Fotos waren nur etwa 5 Zeilen der Ausgabe zu sehen; der Verlauf war schwer zu
verfolgen. Ursache: Der Reiterbereich war immer so hoch wie der höchste Reiter, unter „Fotos taggen“ blieb rund ein
Drittel der Fensterhöhe leer. Der Nutzer fragte nach einem eigenen Ausgabefenster; vereinbart wurde stattdessen
Einklappen + Trenner (eigenes Fenster verschwindet leicht hinter anderen Fenstern).

Änderung:
- Reiter (oben) und Startleiste/Statuszeile/Fortschritt/Ausgabe (unten) liegen in einem `tk.PanedWindow` mit
  verschiebbarem Trenner. Der obere Teil ist so hoch wie der gewählte Reiter (Reiterleiste + Inhalt), beim
  Reiterwechsel neu angepasst; eine mit der Maus gezogene Höhe wird je Reiter für die Sitzung gemerkt (nicht
  gespeichert). Unterer Teil mindestens 200 Pixel.
- Neuer Knopf „▲ Einstellungen ausblenden“ / „▼ Einstellungen einblenden“ in der Startleiste. Beim Start eines
  Tagging-Laufs werden die Reiter automatisch ausgeblendet und am Laufende wieder eingeblendet – aber nur, wenn der
  Start sie ausgeblendet hat (selbst ausgeblendet bleibt ausgeblendet). Dateinamen-/Sicherungs-Aufgaben klappen
  nicht ein.
- Keine Änderung an Einstellungsschlüsseln oder Verarbeitung.

Tests: test_v26_einstellungen_sichern Teil 9 (7 Prüfungen, echtes Fenster): Höhe je Reiter, Ausgabe sichtbar,
gezogene Höhe gemerkt, Aus-/Einblenden mit Knopftext, automatisches Zurückholen am Laufende, selbst ausgeblendet
bleibt. Bildschirmfotos der echten Oberfläche geprüft (Fotos taggen: rund 20 statt 5 Zeilen Ausgabe; Schlagwörter
vollständig; eingeklappt fast volle Höhe). Stand: 856 bestanden, 3 bekannte Fehlschläge (test_v09); Kombidatei neu
erzeugt.

Nachtrag (Erprobung durch den Nutzer): Der Mauszeiger war fast überall im Fenster ein Doppelpfeil – `cursor=` am
PanedWindow vererbt Tk an alle Elemente darin. Jetzt nur `sashcursor` (Doppelpfeil allein über dem Trenner).
Prüfung ergänzt; Stand: 857 bestanden, 3 bekannte Fehlschläge. Danach vom Nutzer in der neu gebauten EXE erprobt:
„sieht viel besser aus“.

Nachtrag 2: Nach dem Start der EXE stand teils noch der Doppelpfeil, bis die Maus bewegt wurde. Ursache: Windows
setzt den Mauszeiger erst bei einer Mausbewegung neu; beim Start und beim Reiterwechsel schiebt das Programm den
Trenner unter der ruhenden Maus weg. Jetzt löst `_zeiger_auffrischen` nach dem Verschieben (und beim Ausblenden der
Reiter) eine Mausbewegung an dieselbe Stelle aus – nur wenn die Maus über dem Fenster steht. Den Zeiger selbst
können die Tests nicht prüfen; Stand: 884 bestanden, 3 bekannte Fehlschläge.

Nachtrag 3: Eine Bildschirmaufnahme des Nutzers zeigte den Doppelpfeil auch beim BEWEGEN der Maus über Reitern,
Texten und Statuszeile – Nachtrag 2 traf also nicht die Ursache. Nachgeprüft: Tk stellt über dem Trenner die
Einstellung `cursor` des ganzen PanedWindow auf Doppelpfeil (alle Elemente darin erben sie) und nimmt sie nur bei
einem „Leave“-Ereignis zurück, das beim zügigen Verlassen nicht immer ankommt. Jetzt setzt `_zeiger_pruefen`
(`bind_all("<Motion>")`) sie bei jeder Mausbewegung über einem anderen Element zurück, ebenso nach dem Ziehen und
nach jedem Verschieben des Trenners (`_zeiger_zuruecksetzen`); die Mausbewegung aus Nachtrag 2 entfällt. Neue
Prüfung bildet den Fall nach (Doppelpfeil über dem Trenner, Bewegung in der Ausgabe ohne „Leave“ → zurückgesetzt).
Stand: 895 bestanden, 3 bekannte Fehlschläge. Vom Nutzer in der neu gebauten EXE erprobt: Doppelpfeil verschwunden.

### Schritt 59 – Doku für die nächste Version vorbereitet (Anleitung, Release-Notes, Vorschau-PDFs)

Anlass: Der Nutzer möchte Anleitung und Release-Notes vor der nächsten Freigabe ansehen.

Änderung:
- Anleitung: Kapitel 3 nennt `ft_bildpruefung` bei den Bausteinen; Kapitel 4.8 beschreibt die Statuszeile am
  Laufende (Schritt 54).
- Release-Notes: neuer Abschnitt „Neu in der nächsten Version (gegenüber V26.11.22)“ als Entwurf ohne
  Versionsnummer (Das Wichtigste in Kürze, Neue Oberfläche, Problemfotos erkennen, Berichte und Dateinamen, Intern);
  „Über diese Version“ für die nächste Version, Kurzfassung von V26.11.22 darunter; Verlaufstabelle,
  Funktionsumfang, Qualitätssicherung (Stand des Entwurfs), Lizenz-Absatz (Reitername „Sicherungen“) und Bekannte
  Einschränkungen (dunkle Fotos kein „Fehler KI“ mehr; neu: Unschärfe-Grenze, Einzahl/Mehrzahl im selben Lauf)
  angepasst. Am Freigabetag Überschriften „nächste Version“ durch die Nummer ersetzen und den Entwurfshinweis
  entfernen (`freigabe.py` prüft „Neu in V…“).
- Screenshots mit `screenshots.py` neu erzeugt (erster Versuch lieferte leere 219x39-Bilder – einmaliger Aussetzer
  der Bildschirmaufnahme, Wiederholung in Ordnung) und Vorschau-PDFs mit dem Ablauf von `pdf_bauen.py` in den Ordner
  `Vorschau_Doku` gebaut; die PDFs der Version V26.11.22 bleiben unverändert.

Tests: keine Programmänderung.

### Schritt 60 – Ordnernamen als Hinweis auf Anlass und Ort an die KI (ft_ki, ft_einstellungen, Kern, GUI, test_v15_aufnahmezeit_ort_synonyme, Anleitung, Release-Notes)

Anlass: Auswertung zweier Läufe über einen fast ungetaggten Ordner (288 Fotos, davon rund 250 von einer Firmung):
„Firmung“ stand nur bei 12 Fotos, dafür oft „Ausflug“, „Freunde“, „Familie“ oder „Schüler“ (Hauptkategorien).
Der Anlass steht im Ordnernamen, nicht im Bild.

Änderung:
- Neue Einstellung `ORDNERNAME_AN_KI` (Standard an), Häkchen im Reiter „Schlagwörter“ neben „Vorhandene Tags … als
  Kontext“.
- `ft_ki.ordner_hinweis`: Ordner vom Bilderordner bis zum Foto, bereinigt (`bereinige_ordnername`: `_`/`-`/`.` →
  Leerzeichen, Datum → Jahr, übrige Zahlen und Kamera-Ordner wie `100CANON` weg; allgemeine Namen wie „Bilder“,
  „DCIM“, „Videos“ entfallen; höchstens die letzten 4, ohne Wiederholungen), z. B. `Kinder_Firmung_20190518\Messe` →
  „Kinder Firmung 2019 / Messe“. Der Hinweis steht nach dem festen Teil der Anfrage (Zwischenspeicher von LM Studio
  bleibt nutzbar) und vor der Aufnahmezeit; er erlaubt Anlass/Ort als Tag und verbietet Personennamen in Tags und
  Beschreibung sowie Jahreszahlen als Tag.
- Beispiele in Code, Tests und Doku bewusst ohne echte Namen (Regel 5).
- Keine Änderung an der Schreiblogik; die Wirkung soll der Nutzer im Vergleichsmodus prüfen (an/aus).

Tests: test_v15_aufnahmezeit_ort_synonyme Teil 3b (15 Prüfungen: Bereinigung von 7 Ordnernamen, Pfad vom
Bilderordner, allgemeine Namen, Grenze 4, Wortlaut, Schalter aus, Position in der echten Anfrage). Bildschirmfoto
des Reiters „Schlagwörter“ geprüft. Stand: 872 bestanden, 3 bekannte Fehlschläge (test_v09); Kombidatei neu erzeugt.
Noch nicht mit LM Studio an echten Fotos erprobt.

### Schritt 61 – Ordnerhinweis abgesichert: Vornamen und Tippfehler (ft_ki, ft_tags, Kern, test_v15_aufnahmezeit_ort_synonyme, Anleitung, Release-Notes)

Anlass: Erster echter Lauf mit Ordnerhinweis (288 Fotos, amoral-gemma3-12b-vision, 10,1 s je Foto): „Firmung“ bei
111 statt 12 Fotos – der Hinweis wirkt. Aber das Modell übernahm trotz Verbot den Vornamen aus dem Ordnernamen
(bei 91 Fotos in Tags oder Beschreibung, davon 23 als „Vorname Firmung“) und schrieb 10-mal „Firmaung“.

Änderung:
- `ft_ki.pruefe_ordner_tags` (nach der Tageszeit-Prüfung in `verarbeite_bild`): mehrteilige KI-Tags, die nur aus
  Wörtern der Ordnernamen bestehen, fallen weg (der Anlass allein bleibt); ein einteiliger KI-Tag, der sich nur um
  einen Buchstaben von einem Ordnerwort ab 7 Buchstaben unterscheidet, bekommt dessen Schreibweise (kürzere Wörter
  nicht, sonst würde aus „Messer“ „Messe“ oder aus „Rinder“ „Kinder“). Beides mit Hinweis in der CSV
  („Ordnername-Tag weggelassen: …“, „Schreibweise wie im Ordner: …“). Nur bei eingeschaltetem Ordnerhinweis.
- `ft_tags.bereinige_ki_tags`: unerwünschte Wörter gelten auch innerhalb mehrteiliger KI-Tags (ganze Wörter;
  „Kinderzimmer“ bleibt). Damit wirkt ein Vorname unter „Eigene unerwünschte Tags“ auch gegen „Vorname Firmung“.
- Einzelne Vornamen als Tag kann der Code nicht von einem Anlass unterscheiden – Empfehlung in der Anleitung:
  Vornamen unter „Eigene unerwünschte Tags“ eintragen.

Tests: test_v15_aufnahmezeit_ort_synonyme Teil 3c (7 Prüfungen: mehrteiliger Ordner-Tag weg, Tippfehler korrigiert,
keine Dublette, keine Korrektur kurzer Wörter, Schalter aus, unerwünschtes Wort in mehrteiligem Tag, echter Lauf mit
CSV-Hinweis). Stand: 879 bestanden, 3 bekannte Fehlschläge (test_v09); Kombidatei neu erzeugt.

### Schritt 62 – Höchstens 2 Hauptkategorien je Foto (ft_einstellungen, ft_tags, Kern, test_v15_aufnahmezeit_ort_synonyme)

Anlass: Lauf mit qwen3-vl-flux2-8b (288 Fotos, 4,0 s je Foto, mit Ordnerhinweis): Anlass gut erkannt („Firmung“ 100
als Tag, 91 in Beschreibungen), kein Vorname als Tag. Aber die Anfrage verlangt „1-2 Oberbegriffe“ und das Modell
nahm oft alle: z. B. „Familie, Freunde, Urlaub, Ausflug, Feier, Geburtstag“ als einzige Tags eines Firmungsfotos;
„Urlaub“ 41-mal, „Geburtstag“ 21-mal.

Änderung:
- Neue Einstellung `MAX_HAUPTKATEGORIEN = 2` (0 = keine Grenze, ohne eigenes Feld in der Oberfläche).
  `ft_tags.begrenze_hauptkategorien` lässt nur die ersten zwei KI-Tags aus den Hauptkategorien durch, Hinweis in der
  CSV („Hauptkategorien begrenzt (weggelassen: …)“).
- Nachgerechnet am flux2-Lauf: 49 Fotos betroffen, 135 Tags weggelassen – 41 Fotos wären danach unter die
  Mindestzahl von 3 Tags gefallen und gar nicht getaggt worden, obwohl die Beschreibung gut war. Deshalb zählen die
  weggelassenen Hauptkategorien für die Mindestzahl mit (sie misst, ob die KI brauchbar geantwortet hat). Solche
  Fotos bekommen dann nur 2 Tags plus Ortstags.
- Anleitung und Release-Notes noch nicht ergänzt (Nutzerwunsch: erst weitere Tests).

Tests: test_v15_aufnahmezeit_ort_synonyme Teil 3d (5 Prüfungen: die ersten 2 bleiben, 0 = keine Grenze, Lauf mit
CSV-Hinweis, nur Hauptkategorien → trotzdem getaggt). Stand: 884 bestanden, 3 bekannte Fehlschläge (test_v09);
Kombidatei neu erzeugt.

### Schritt 63 – Reiter „Ordner aufräumen“ mit „Alte Berichte aufräumen“ (dateinamen_bereinigen.py, GUI, Kern-Kommentar, GUI-Tests)

Anlass: Nach mehreren Modelltests lagen im Bilderordner viele CSV-Berichte. Der Nutzer wünschte eine Funktion zum
Löschen alter, verwaister Berichte und einen umfassenderen Reiternamen. Vereinbart: „Ordner aufräumen“ (statt des
Vorschlags „Dateisystem bereinigen“, das nach Windows-Technik klingt); Regel „je Ordner bleibt der neueste Bericht“.

Änderung:
- Reiter „Dateinamen bereinigen“ heißt jetzt „Ordner aufräumen“, mit zwei Rahmen: „Dateinamen bereinigen“ (wie
  bisher) und neu „Alte Berichte aufräumen“ (Knopf „Alte Berichte aufräumen …“).
- `dateinamen_bereinigen.plane_berichte`: im Bilderordner und allen Unterordnern je Ordner der neueste
  Auswertungsbericht bleibt (alter und neuer Name, sortiert nach dem Zeitstempel im Namen); ältere Auswertungen,
  Vergleichs-CSVs und gesperrt gespeicherte Kopien der Vergleichsübersicht werden vorgeschlagen. Die
  Vergleichsübersicht selbst, das KI-Protokoll und fremde CSV-Dateien bleiben immer. Schutz: Eine ältere Auswertung
  bleibt, solange sie KI-Tags eines noch vorhandenen Fotos enthält, das kein KI-Protokoll (im Ordner oder darüber)
  kennt – daraus rekonstruiert der Foto-Tagger frühere KI-Tags; bei einem offenen Journal bleiben alle älteren
  Auswertungen.
- Ablauf wie beim Umbenennen: Plan mit Grund im Ausgabefenster, Rückfrage mit Anzahl, dann `in_papierkorb`
  (Windows-Papierkorb über `SHFileOperationW`, wiederherstellbar). Abschlusszeile „Gelöscht: n | Fehler: m“ wird
  wie die übrigen eingefärbt. `%APPDATA%\Foto_tagger` wird bewusst nicht angefasst (Einstellungen, Bibliotheken,
  Rückgängig-Protokolle; zusammen rund 3,5 MB).
- Nebenbei: OneDrive hatte beim schnellen Speichern zwei Konfliktkopien angelegt
  (`Foto_tagger_kern (# Name clash … #).py`, alter Stand von 01:01 Uhr, und
  `tests\test_v26_einstellungen_sichern (# Edit conflict … #).py`); beide aus dem Projekt verschoben. Verglichen:
  der Kern ist aktuell, aus der Kopie nur die Erwähnung von `ft_bildpruefung` im Kommentarkopf übernommen.
- Anleitung, Release-Notes und `pdf_bauen.py` (Screenshot-Zuordnung zu Kapitel 4.7) noch auf dem alten Reiternamen –
  kommt mit der Doku nach den Tests des Nutzers.

Tests: test_v15_dateinamen_reiter Teil 8 (10 Prüfungen: Regel, Schutz bei fehlendem Protokolleintrag, entfällt bei
gelöschtem Foto, offenes Journal, Ablauf in der Oberfläche mit ersetztem Papierkorb, Abschlusszeile, zweiter Durchgang
leer, Knopf); Reitername in drei GUI-Testdateien angepasst. Der echte Papierkorb-Aufruf einmal von Hand mit einer
Testdatei geprüft. Bildschirmfoto des Reiters geprüft. Stand: 894 bestanden, 3 bekannte Fehlschläge (test_v09);
Kombidatei neu erzeugt.

Nachtrag: Auf Wunsch des Nutzers heißt der Reiter „Ordner bereinigen“ statt „Ordner aufräumen“ (passt zum Rahmen
„Dateinamen bereinigen“). Der Rahmen „Alte Berichte aufräumen“ behält seinen Namen. GUI, Modulkopf und Tests
angepasst; Stand: 895 bestanden, 3 bekannte Fehlschläge; Kombidatei neu erzeugt.

Nachtrag 2 (Erprobung im Testordner): Vier ältere Auswertungen blieben stehen („enthält KI-Tags …, die kein
KI-Protokoll kennt“). Ursache: Die Läufe waren im Reiter „Sicherungen“ rückgängig gemacht – dabei wird auch das
KI-Protokoll zurückgesetzt, die Fotos tragen die Tags gar nicht mehr. Die Schutzregel ist nur für Berichte sehr alter
Versionen nötig, die noch kein vollständiges Protokoll führten. Jetzt: Berichte ab V26.11.20 (Spalte „Modell“) sind
nicht geschützt, sobald im Ordner oder darüber ein KI-Protokoll liegt (diese Versionen schreiben das Protokoll immer
vor dem Foto und setzen es beim Rückgängigmachen mit zurück); ohne Protokoll und bei älteren Berichten gilt der Schutz
wie bisher. Plan für den Testordner nachgerechnet (nur gelesen): jetzt 4 ältere Auswertungen + 1 Vergleichs-CSV zum
Löschen, der neueste Bericht bleibt. Neue Prüfung in test_v15_dateinamen_reiter; Stand: 897 bestanden, 3 bekannte
Fehlschläge; Kombidatei neu erzeugt.

### Schritt 64 – Beschreibung: nur Sichtbares, keine Bemerkungen über Fehlendes (ft_ki, test_v12)

Anlass: Vergleichslauf mit qwen3-vl-flux2-8b in einem gut vorgetaggten Ordner (34 Fotos). Die eigenen Tags gelten
für die KI als richtig; ist ein für den ganzen Anlass vergebener Tag („Lagerfeuer“) auf einem einzelnen Foto nicht zu
sehen, schrieb das Modell das in die Beschreibung („… kein Feuer oder Lagerfeuer zu sehen“, „Lagerfeuer brennt nicht,
nur Feuer bereit“). Dazu Beschreibungen des Fotos statt des Inhalts („Hochformatiges Foto eines …“).

Änderung: Die feste Beschreibungsanweisung in `baue_prompt` verlangt jetzt „nur, was zu sehen ist; keine
Bemerkungen darüber, was im Bild fehlt oder nicht zu sehen ist, und keine Angaben zum Foto selbst (Format,
Aufnahme)“. Bewusst nicht als eingebaute KI-Regel der Bibliothek – die würde beim Update in die Bibliotheksdatei des
Nutzers ergänzt (Gedächtnis-Datei). Der feste Teil der Anfrage ändert sich damit einmal (Zwischenspeicher von LM Studio
baut sich neu auf). Erfundene Details („Motorsäge-Logo“) verhindert keine Regel zuverlässig.

Tests: test_v12 (Wortlaut in der Anfrage). Stand: 896 bestanden, 3 bekannte Fehlschläge (test_v09); Kombidatei neu
erzeugt. Wirkung noch mit LM Studio zu prüfen.

### Schritt 65 – Dauer je Bild in der Fortschrittszeile (GUI, test_v15_aufnahmezeit_ort_synonyme)

Anlass: Beim Modellvergleich wollte der Nutzer sehen, wie lange ein Modell ungefähr je Foto braucht; die
Fortschrittszeile zeigte nur „Bild 12 von 26 - ca. 7 min verbleibend“.

Änderung: Ab dem zweiten Bild steht vor der Restzeit der Durchschnitt je Bild: „Bild 12 von 26  -  ca. 30 s je
Bild  -  ca. 7 min verbleibend“ (neue Funktion `dauer_je_bild_text`: unter 10 s mit einer Nachkommastelle, z. B.
„4,2 s“, sonst wie die Restzeit). Beim Probelauf ebenso, dort wie bisher nur aus den analysierten Bildern gerechnet.
Im normalen Lauf zählen übersprungene Bilder mit (sie gehen schnell und senken den Durchschnitt) – genau wie bei der
Restzeit.

Tests: test_v15 (Probelauf, normaler Lauf, erstes Bild ohne Dauer, Formate). Stand: 903 bestanden, 3 bekannte
Fehlschläge (test_v09).

### Schritt 66 – Tausenderpunkt in der Anzeige (neu `ft_zahlen.py`, Kern, ft_exiftool, GUI, foto_backups.py, dateinamen_bereinigen.py, test_v15, Anleitung, Release-Notes)

Anlass: Der Nutzer hat seine frühere Vorgabe „Zahlen ohne Tausenderpunkt“ zurückgenommen – große Zahlen sollen mit
Punkt erscheinen (34.527 Bilder). Vereinbart: überall außer in CSV-Berichten und anderen Dateien.

Änderung: Neues Modul `ft_zahlen` mit `zahl(n)` (1352 → „1.352“, Text und Kommazahlen bleiben) und `lies_zahl`
(Gegenstück). Es importiert nichts vom Foto-Tagger und wird auch von `foto_backups.py` und
`dateinamen_bereinigen.py` benutzt; im Kern in `_MODULNAMEN`/`_MODULE` eingetragen. Mit Punkt: Fortschritt
`[1.200/34.527]`, Bestandsaufnahme und „Bestand nach dem Lauf“, Ergebnis-Zeile, „Bitte ansehen (N)“, Lauf-Sicherung,
Probelauf, Bibliotheken/Vokabular/Protokoll-Zählungen, ExifTool-Lesefehler, Fortschrittszeile und Statuszeile der
Oberfläche, Zusammenfassung und Rückfragen (Umbenennen, Berichte, Sicherungen, Läufe), Ausgaben der Reiter
„Sicherungen“ und „Ordner bereinigen“, Größenangaben („1.234,5 GB“). Die Oberfläche liest Zahlen aus der Ausgabe
jetzt mit und ohne Punkt (Fortschritt, Statuszeile, Probelauf-Zählung, Zusammenfassung, Abschlusszeile
„Umbenannt: … | Fehler: …“). Bewusst ohne Punkt: CSV-Berichte (auch die Spalte „Hinweis“ mit Schärfewerten),
Protokolle, Einstellungen und technische Werte, die man so eintippt (Port 1234, Context Length 8192, Bildgröße 1536).
Doku: Release-Notes (3.500 Zeilen, 1.200 Pixel, 34.527 Fotos; neue Zeilen „Fortschrittszeile“ und „Tausenderpunkt“),
Anleitung 4.8 (Statuszeile als Tabelle erklärt, Dauer je Bild, Tausenderpunkt). Projektregel 3 in `CLAUDE.md`
angepasst.

Tests: test_v15 Abschnitt 9 (Format, Lesen mit Punkt, Fortschritt und Probelauf, Zusammenfassung, Abschlusszeile,
Läufe- und Größentext). Stand: 913 bestanden, 3 bekannte Fehlschläge (test_v09); Kombidatei neu erzeugt.

### Schritt 67 – Abgeschriebene Hauptkategorien-Liste: einmal nachfragen (ft_einstellungen, ft_tags, ft_ki, Kern, ft_bildpruefung, test_v15, Anleitung, Release-Notes)

Anlass: Vergleichslauf qwen3-vl-flux2-8b über 272 Fotos (192 Firmungsfotos). Bei 48 Fotos griff die Grenze aus
Schritt 62; meist hatte das Modell genau die ersten sechs Hauptkategorien abgeschrieben („Familie, Freunde, Urlaub,
Ausflug, Feier, Geburtstag“). Nach der Grenze blieben bei 31 Gruppenfotos nur „Familie, Freunde“ – kein einziger
konkreter Tag, obwohl die Beschreibungen gut waren.

Änderung: `ft_tags.ist_kategorien_schablone` erkennt eine solche Antwort (mindestens 4 Hauptkategorien und höchstens 1
anderer Tag; „Familie, Freunde, Urlaub, Ausflug, Haus, Hecke“ gilt als brauchbar). Dann fragt `verarbeite_bild` einmal
mit dem Zusatz `ft_ki.KATEGORIEN_NACHFRAGE_TEXT` („nicht die Liste abschreiben, konkrete sichtbare Dinge,
Personengruppen, Tätigkeiten und Ort nennen“) nach. Ist die zweite Antwort keine Schablone mehr, gelten ihre Tags und
ihre Beschreibung (Hinweis „Nachgefragt: …“). Sonst – oder wenn die Nachfrage scheitert – gilt die erste Antwort wie
bisher, mit Hinweis „KI nennt fast nur Hauptkategorien (auch nach Nachfrage)“, und das Foto steht unter „Bitte ansehen“.
Abschaltbar über `KATEGORIEN_NACHFRAGE` (Standard an, ohne eigenes Feld in der Oberfläche). Kostet nur bei betroffenen
Fotos eine zweite Anfrage. Wirkung noch mit LM Studio zu prüfen (z. B. Firmungsordner im Vergleichsmodus).

Tests: test_v15 Abschnitt 3d (Erkennung, erfolgreiche Nachfrage mit zweiter Antwort, gescheiterte Nachfrage,
abgeschaltet) und Hinweis im bestehenden Test zu Schritt 62. Stand: 924 bestanden, 3 bekannte Fehlschläge (test_v09);
Kombidatei neu erzeugt.

Nachtrag (Nachfrage ohne Liste): Zweiter flux2-Lauf über dieselben 272 Fotos: 33 Nachfragen, nur 4 brachten
konkrete Tags, 29 Fotos blieben bei „Familie, Freunde“ (je Foto 4,1 statt 3,7 s). Ursache: Die Nachfrage enthielt
weiter den Satz mit der Liste der Oberbegriffe – bei Temperatur 0 schrieb das Modell sie wieder ab. Jetzt baut
`ft_ki.nachfrage_prompt` die Nachfrage OHNE diesen Satz (`ft_ki.hauptkategorien_satz`, auch von `baue_prompt`
benutzt) und bittet nur um konkrete Dinge, Personengruppen, Tätigkeiten und Ort. Bei Erfolg werden die bis zu 2
ersten Oberbegriffe der ersten Antwort hinten angehängt („Firmung, Jugendliche, Kerze, Haus, Familie, Freunde“).
Tests: test_v15 3d angepasst (Anfrage ohne Liste, Oberbegriffe angehängt). Stand: 925 bestanden, 3 bekannte
Fehlschläge; Kombidatei neu erzeugt. Erprobt mit flux2 über dieselben 272 Fotos: 31 von 33 Nachfragen brachten
konkrete Tags (z. B. „Kirche, Personen, Bank, Altar, Orgel, Familie, Freunde“), nur noch 1 Foto mit bloß „Familie,
Freunde“ (vorher 28), 2 Fotos unter „Bitte ansehen“; Laufzeit unverändert 4,1 s je Foto.

### Schritt 68 – Freigabe V26.11.23 am 23.11.2026 (Kern, bat, Tests, Doku, README; Skript freigabe.py)

Anlass: Freigabe der Schritte 47-67 am echten Freigabetag (neue Oberfläche, Problembild-Erkennung, Ordnerhinweis,
Hauptkategorien, Berichte, Module). Nutzerentscheid vom 23.11.2026: freigeben, obwohl die Problembild-Erkennung erst
an wenigen Ordnern und die Beschreibungsanweisung (Schritt 64) noch nicht mit LM Studio erprobt ist.

Änderung:
- Projektordner als Kopie `Foto_tagger_V26.11.23` angelegt (ohne `dist`, `__pycache__`, `Vorschau_Doku`);
  V26.11.22 bleibt als Stand erhalten.
- Doku-Lücken vor der Freigabe geschlossen: Anleitung Kapitel 4.7 jetzt Reiter „Ordner bereinigen“ mit neuem
  Abschnitt „Alte Berichte aufräumen“ (Regel, Schutz, Papierkorb), Reitername auch in Einleitung, Startleiste,
  Dateiliste und Gedächtnis-Kapitel; Release-Notes ohne Entwurfshinweis, „Neu in V26.11.23“, Reiter
  „Ordner bereinigen“, „Alte Berichte aufräumen“, neuer Abschnitt „KI-Anfrage“ (Schritt 64), Verlaufstabelle,
  OpenStreetMap-Kennung; README mit „Ordner bereinigen“ und Problemfotos.
- `freigabe.py 26.11.22 26.11.23` (vorher Probelauf an einer Kopie): VERSION = "26.11.23", Kopf des Kerns (Beschreibung
  von „Wartungsversion“ auf „Oberfläche & Problemfotos“ geändert), Titel in EXE_erstellen.bat, Test „Fenstertitel“
  (test_v15), Doku-Quelltexte umbenannt (`_V26.11.23`), Titel der Anleitung, README-Dateinamen, alte PDFs V26.11.22
  nach `Foto_tagger_Werkzeuge\alte_pdfs_V26.11.22`.
- Screenshots neu (`screenshots.py`, alle sechs Reiter), in `docs\bilder` die alten Bilder `reiter_lauf`,
  `reiter_schreiben`, `reiter_digikam` gelöscht und die neuen kopiert. PDFs neu (`pdf_bauen.py`, Screenshot-Zuordnung
  auf „4.7 Reiter „Ordner bereinigen““ umgestellt): Anleitung 22 Seiten mit 6 Bildern, Release-Notes.
- Werkzeuge: `kombi_update.py` las einen festen Projektordner (V26.11.22) – sucht jetzt wie die übrigen Skripte den
  neuesten Ordner `Foto_tagger_V*`.

Tests: 925 bestanden, 3 bekannte Fehlschläge (test_v09, Startdialog im Terminal); 20 Testdateien. Kombidatei neu
erzeugt. EXE und Pakete: siehe Nachtrag.

Nachtrag (EXE und Pakete): EXE vom Nutzer gebaut (`dist\Foto_tagger.exe`, 39,6 MB, mit ExifTool). `veroeffentlichung.py`:
Quellcode-Ordner mit 53 Dateien; die Namensprüfung meldet nur neutrale Beispielpfade (`C:\Users\Benutzer`,
`C:\Users\x`) und den Rechteinhaber in `LICENSE` – gewollt. `veroeffentlichung.py --zip`:
`Foto_tagger_V26.11.23_Windows.zip`, 560 Dateien, 50,5 MB, ZIP-Prüfung ok, SHA256
`3D082449CC22A5837EC53BAACFF431F9B47B44B02F2541255E264C8E811013C8`. `paket.py`: `Foto_tagger_V26.11.23_Paket.zip`,
608 Dateien, 51,4 MB, Prüfung ok. Upload auf GitHub und API-Prüfung folgen.

## Zusammenfassung nach Bereichen

- Freigabe V26.11.23 am 23.11.2026 (Schritte 47-68): neue Oberfläche, Problemfotos, Ordnerhinweis, Hauptkategorien,
  Berichte mit „_“ und „Alte Berichte aufräumen“, Tausenderpunkt, Module.
- Entwicklungsverlauf in eigener Datei (`Entwicklungsverlauf.md`) statt im Kopf des Kerns; der Kern ist rund
  680 Zeilen kürzer, der Programmcode unverändert.
- Kern in acht Module aufgeteilt (`ft_einstellungen`, `ft_exiftool`, `ft_sicherung`, `ft_protokoll`,
  `ft_bibliotheken`, `ft_tags`, `ft_ort`, `ft_ki`); `Foto_tagger_kern.py` behält Verarbeitung und Lauf und reicht
  Einstellungen und ersetzte Funktionen als Fassade an die Module weiter.
- Problembild-Erkennung (`ft_bildpruefung`): fast schwarze/weiße/einfarbige und völlig unscharfe (Schärfe < 20)
  Fotos ohne KI überspringen (kein Abbruch
  nach KI-Fehlern mehr), möglicherweise unscharfe als Hinweis (Schärfe je Kachel, Grenze einstellbar), Liste
  "Bitte ansehen" am Ende jedes Laufs.
- Hauptkategorien: höchstens 2 je Foto; schreibt die KI fast nur die Liste ab, fragt der Foto-Tagger einmal nach
  (sonst "Bitte ansehen").
- Oberfläche:
  - Reiter gut erkennbar (blau, aktiver Reiter dunkel). Seit Schritt 51 nach Arbeitsablauf: Fotos taggen,
    Metadaten schreiben, Schlagwörter, KI-Einstellungen, Sicherungen, Dateinamen bereinigen - mit beschrifteten
    Rahmen, Modus als Auswahlknöpfe, fester Statuszeile (wird am Laufende auf den neuen Bestand gesetzt).
  - Start/Stopp unter den vier Einstellungs-Reitern; Start blau, Stoppen rot, immer nur einer farbig.
  - Start-Rückfrage mit eigenem Absatz zur Sicherung (ohne Sicherung: deutliche Warnung, Vorauswahl "Nein");
    nach jedem Lauf eine Zusammenfassung zum Bestätigen mit OK.
  - "Am Ende den Rechner herunterfahren" (nur für den nächsten Lauf, 2 Minuten Vorwarnung, abbrechbar).
  - Verschiebbarer Trenner zwischen Reitern und Ausgabe (Reiterbereich so hoch wie der gewählte Reiter); beim Lauf
    werden die Reiter eingeklappt, Knopf "Einstellungen aus-/einblenden".
  - Fortschrittszeile mit Dauer je Bild und Restzeit.
  - Große Zahlen mit Tausenderpunkt in Ausgabe, Oberfläche und Rückfragen (`ft_zahlen`); CSV-Berichte ohne.
  - Fortschritt, Status und Ausgabe gemeinsam unter allen Reitern; Fenster öffnet breiter (1200) und so hoch,
    dass die Ausgabe sichtbar bleibt.
  - Farbige Abschlusszeilen (grün/rot/blau) mit Hinweis "… ohne Fehler abgeschlossen".
  - Knopf "Einstellungen ▾": Sichern, Laden, automatische Sicherungen, Zurücksetzen (sichert vorher automatisch).
  - Kopf ohne Überschrift; Links "Anleitung", "Release Notes" (PDF, sonst GitHub) und "Nach Updates suchen"
    (nur auf Klick, GitHub).
- Reiter "Dateinamen bereinigen" (vorher "Dateinamen"): Plan meldet die Anzahl, Status wie beim Lauf; benennt auf
  Wunsch auch ältere CSV-Berichte des Foto-Taggers mit "_" vorne um; Knopf "Protokollordner öffnen". Seit
  Schritt 63 heißt der Reiter "Ordner bereinigen" und räumt auch alte Berichte in den Papierkorb (je Ordner bleibt
  der neueste; Berichte, die der Foto-Tagger noch braucht, bleiben).
- Berichte beginnen mit "_" (`_Tagging_Auswertung_…`, `_Modellvergleich_Uebersicht.csv`) und stehen im Explorer vor
  den Fotos; alte Namen ohne "_" werden weiter gelesen und weitergeführt.
- Ausgabe bricht lange Zeilen um (Folgezeilen eingerückt); Mindestbreite des Fensters nach der Schrift gemessen.
- Reiter "Sicherungen verwalten" (ersetzt robocopy):
  - Ansicht "Läufe": ganzen Lauf rückgängig machen oder löschen.
  - "Alle markieren" in beiden Ansichten; nochmals drücken = "Auswahl aufheben". Ein Klick schaltet die
    Markierung eines einzelnen Eintrags um (Aussortieren nach "Alle markieren").
  - Ansicht "Einzelne Fotos" mit Filter verwaist/mit Foto. Mehrere Sicherungen eines Fotos markiert: Wahl
    zwischen ältester (meist Original) und neuester.
  - Löschen in den Papierkorb, mit Anzahl Fotos und Größe je Lauf.
  - Spaltenbreiten passen sich der Schriftgröße an (Datum bei Windows-Skalierung vollständig sichtbar).
- Sicherung JE LAUF statt einmalig: Stand vor jedem Lauf samt KI-Protokoll-Eintrag; Langpfade über 260 Zeichen.
  Bleibt auch nach einem Schreibfehler erhalten. Rückgängig gilt erst als erledigt, wenn auch das KI-Protokoll
  zurückgesetzt ist (3 Versuche bei gesperrter Datei, Journal inklusive) und kein Foto übersprungen wurde;
  Langpfade auch bei allen Prüfungen. Schreibende Läufe nur mit Doppelstart-Schutz.
- Dateinamen-Rückgängig stellt das KI-Protokoll nur für tatsächlich zurückbenannte Dateien um.
- ExifTool: Zeitlimit 120 s je geschriebenem Bild (EXIFTOOL_TIMEOUT_SCHREIBEN), danach Abbruch samt Unterprozess,
  Bild = "Fehler Schreiben", Lauf geht weiter. Einlesen ganzer Ordner ohne Limit.
- KI-Aufruf: Wiederholung ohne JSON-Schema nur bei Schema-Fehlern; andere Fehler werden direkt gemeldet.
- Personen: beliebig viele pro Bild; auch ohne Gesichtsrahmen (nur "People/Name" in digiKam bzw. "`People|Name`"
  in Lightroom) zählen sie nie als Sach-Tag, Vorlage, Bestand oder KI-Tag.
- KI-Tags:
  - Typografische Anführungszeichen am Rand werden entfernt (statt den Tag zu verwerfen).
  - Allgemeine Begriffe weglassen, wenn ein genauerer da ist (Fahrzeug neben LKW, Rohr neben Kanalrohr) - aber
    nur gegenüber Tags, die bleiben (nicht gegenüber alten KI-Tags, die gerade ersetzt werden).
  - Regel "Dokument nur für Papier".
  - Neue Synonyme (Moos, Künstliche Intelligenz, Mehrzahl-Formen, Werkhalle).
  - Einzahl/Mehrzahl an vorhandene eigene Tags angleichen, in beide Richtungen (Lagerregale -> Lagerregal,
    Brett -> Bretter).
  - Mehrere Schreibweisen im Bestand (HOMAG/Homag): die häufigste gilt; ein eigenes Synonym ("homag = HOMAG")
    gilt immer genau so.
- Bibliotheken: Synonyme, Marken, unerwünschte Tags und Regeln für die KI als Textdateien in
  `%APPDATA%\Foto_tagger\Bibliotheken` (bearbeitbar, teilbar, weitere Sprachen als zusätzliche Dateien, Updates
  ergänzen nur Fehlendes, Abschalten mit #); in der Oberfläche nur noch eigene Einträge, in beiden Reitern ein
  Knopf "Bibliotheken öffnen".
- "Vom Foto-Tagger geschriebene Beschreibungen ersetzen": für bessere Modelle, eigene Beschreibungen bleiben.
- KI-Protokoll merkt Beschreibung und Modell je Foto. "Schon mit diesem KI-Modell getaggte Bilder überspringen".
  Temperatur-Standard 0 (vorher 0,2: jeder Lauf lieferte andere Tags; auch bei 0 nicht ganz stabil).
  Vermerkt wird das Modell, das laut LM Studio tatsächlich geantwortet hat; Embedding-Modelle sind nicht wählbar.
- Tests laufen isoliert (eigener Temp- und APPDATA-Ordner).

## Neu in v15 (gegenüber v14)

- Aufnahmezeit an die KI (AUFNAHMEZEIT_AN_KI): Datum und Uhrzeit aus EXIF werden ans Ende der Anfrage gehängt.
- Ordnernamen an die KI (ORDNERNAME_AN_KI, Schritt 60): bereinigte Ordnernamen als Hinweis auf Anlass und Ort,
  ohne Personennamen in Tags und Beschreibung; abgesichert (Schritt 61): mehrteilige Ordner-Tags weg, Tippfehler
  längerer Ordnerwörter korrigiert, unerwünschte Wörter auch in mehrteiligen Tags.
  Behebt verwechselten Sonnenauf-/-untergang und Tag/Nacht. Jahreszeit wird bewusst NICHT daraus abgeleitet
  (Februar ist in der Karibik kein Winter). Der gleichbleibende Teil der Anfrage bleibt vorne -> LM Studio kann
  ihn weiter zwischenspeichern.
- Synonymliste aus zwei Testläufen erweitert: Mehrzahl -> Einzahl (Flugzeuge -> Flugzeug), Dubletten (Smartphone,
  Telefon -> Handy; Selbstporträt -> Selfie), englische und erfundene Wörter (Tarmac -> Vorfeld, Steeringwheel ->
  Lenkrad, Durchgangsmagnet -> Metalldetektor).
- Ortsnamen bereinigt (ORTSNAMEN_VORSILBEN_ENTFERNEN): "Parroquia San José" -> "San José", damit derselbe
  Ort nicht als zwei verschiedene Tags erscheint.
- Oberfläche: Restzeit und Fortschrittsbalken berücksichtigen beim Probelauf dessen Grenze.
- Handelsmarken werden getaggt (Samsung, Dacia, Nokia, Xiaomi, Philips ...), damit man danach suchen kann - in
  offizieller Schreibweise (IKEA, LEGO, iPhone, BMW über die Synonymliste), aber nur bei lesbarem Logo/Schriftzug
  (im Test wurde sonst eine Airline nach der Lackierung geraten). Orte/Namen von Bildschirmen weiter nicht.
- Tageszeit-Prüfung (TAGESZEIT_PRUEFEN): Sonnenauf-/-untergang-Tags werden an die Aufnahmezeit angepasst
  (vormittags Aufgang, nachmittags Untergang, 10-15 Uhr keiner). Der Zeit-Hinweis an die KI enthält keine
  Beispielsätze mehr (wurden von manchen Modellen wörtlich abgeschrieben).
- Tags in GROSSBUCHSTABEN werden normal geschrieben (FLUGZEUG -> Flugzeug), Tags mit fremden Schriftzeichen
  (z. B. chinesisch) verworfen.
- Nach dem ersten scharfen Lauf: Tierarten nur bei Eindeutigkeit (sonst "Fisch"/"Vogel"/"Insekt" - im Test wurde ein
  Wels zu "Aal"/"Karpfen"), Füllwörter wie "Outdoor"/"Außenbereich" verworfen, Ortsauflösung nimmt die Gemeinde
  vor einem Weiler oder Hof.
- Vorhandene Tags als Kontext (VORHANDENE_TAGS_ALS_KONTEXT): Die eigenen Sach-Tags des Bildes gehen als "gelten als
  richtig" an die KI (ohne Personen, ohne frühere KI-Tags, ohne Datums-Tags) - die KI ergänzt nur und widerspricht
  nicht mehr ("Aal" neben "Wels"). Steht ans ENDE der Anfrage, der feste Teil bleibt zwischenspeicherbar.

## Neu in v14 (gegenüber v13)

- Behoben (Fehler aus v13): Bei Bildern ohne Protokoll konnte ein Ortstag unter "KI-Tags/..." verloren gehen, wenn
  die Ortsauflösung nichts lieferte. Die Ersatzregel für "KI-Tags/..." steckt jetzt in hole_alte_ki - alle Stellen
  arbeiten mit denselben Daten.
- Zu wenige KI-Tags: 1 bis KI_MIN_TAGS-1 Tags = "Übersprungen (zu wenige KI-Tags)" - Bild unverändert, der Lauf geht
  weiter (schlichte Motive, Dokumente). Nur eine Antwort ganz ohne brauchbare Tags gilt als "Fehler KI" und zählt
  für den Abbruch nach KI_MAX_FEHLER_FOLGE.
- Lässt sich die Sperrdatei gegen Doppelstart nicht anlegen, läuft das Skript mit Hinweis ohne Sperre weiter
  (statt mit einer rohen Fehlermeldung abzubrechen).
- KI-Antwort: Steht vor dem JSON Text mit geschweiften Klammern, wird das erste gültige Objekt mit "tags" bzw.
  "beschreibung" genommen (vorher scheiterte das Bild).
- Sicherung noch sicherer: Trägt ein Bild schon den Foto_tagger-Marker, wird seine vorhandene Sicherung nie ersetzt.
  (Die Erkennung halber Sicherungen aus v10 konnte sonst bei einem Dateiformat, in dem Metadaten am Dateiende
  angehängt werden, eine echte Sicherung für eine halbe halten. Gefunden mit dem neuen Integrationstest.)
- MAX_BILDSEITE = 0 = nicht verkleinern: Die Kopie für die KI geht in Originalgröße (für künftige stärkere
  Hardware). Beim Start erscheint ein Hinweis. Das Foto auf der Platte wird ohnehin nie verkleinert.
- Testpaket: Integrationstest mit ECHTEM ExifTool (`tests\test_integration_exiftool.py`) - läuft auf deinem PC,
  prüft, was wirklich in JPEG/PNG/WebP steht; alle Testdateien liefern einen korrekten Rückgabewert.

## Neu in v13 (gegenüber v12)

- VERGLEICH_NAME: Bezeichnung für einen Vergleichslauf, z. B. "ohne Vorlage". Sie wird an die Spalten der
  Vergleichsübersicht und an den CSV-Namen angehängt - so lassen sich auch Einstellungen mit DEMSELBEN Modell
  vergleichen. Parameter:  python Foto_tagger_kern.py --vergleich "ohne Vorlage"  (schaltet den Vergleichsmodus an).
- Hinweis beim Start, wenn im Vergleichsmodus Überspringen-Schalter aktiv sind (sonst fehlen Bilder im Vergleich).
- Der Foto_tagger-Marker wird nur noch gesetzt, wenn er fehlt (keine wachsende Bearbeitungshistorie im Bild).
- Fehlt für ein Bild das KI-Protokoll, gelten Einträge unter "KI-Tags/..." in der digiKam-TagsList als frühere
  KI-Tags (dieser Eltern-Tag gehört ausschließlich dem Skript) - sie bleiben nicht mehr dauerhaft stehen.
- Stopp-Signal ABBRUCH_ANGEFORDERT wird zu Beginn jedes Laufs zurückgesetzt (für die Oberfläche).
- Testpaket im Ordner "tests": python `tests\alle_tests.py`

## Neu in v12 (gegenüber v11) - Schwerpunkt Genauigkeit

- VERGLEICHSMODUS (NUR_VERGLEICHEN = True): Die KI analysiert die Bilder, geschrieben wird NUR die CSV - Bilder,
  Protokoll und Sicherung bleiben unberührt. Zusätzlich wird "Modellvergleich_Uebersicht.csv" geführt: eine Zeile
  pro Bild, je Modell eine Spalte mit Tags und Beschreibung. Pro Modell einen Lauf machen -> Ergebnisse nebeneinander.
- Strengerer, anpassbarer Prompt (PROMPT_REGELN): nur Sichtbares taggen, Jahreszeit/Stimmung nur wenn eindeutig,
  keine Orte/Namen aus abgebildeten Texten oder Bildschirmen ableiten, im Zweifel weglassen, keine Verben.
  Hauptkategorien und vorhandene Begriffe nur noch, wenn sie wirklich passen.
- Standardwerte auf Genauigkeit: MAX_BILDSEITE 1536, TAG_ANZAHL "4-6", MAX_VORLAGE_TAGS 40,
  MAX_ANTWORT_TOKENS 6000, KI_TIMEOUT 600.
- Schutz vor schlechten KI-Antworten: Weniger als KI_MIN_TAGS brauchbare Tags = "Fehler KI", das Bild bleibt
  unverändert (vorher konnte eine leere Antwort frühere KI-Tags löschen). Mehr als KI_MAX_TAGS werden gekürzt.
- CSV: neue Spalten "Modell" und "KI_Antwort_Tags" (alle Tags der KI-Antwort, auch bereits vorhandene).
- Analysemodus ist vollständig schreibfrei (auch kein Zusammenführen eines alten Journals mehr).
- ExifTool-Lesefehler (z. B. fehlender Ordner exiftool_files) brechen mit Meldung ab, statt "0 Bilder" zu melden.
- Abbruch, wenn der Sicherungsordner im Bilderordner liegt (oder umgekehrt).
- Sperre gegen Doppelstart: Ein zweiter gleichzeitiger Lauf auf diesem PC bricht mit Meldung ab.
- Für die Oberfläche: Modellliste immer mit aktueller Adresse, Ortsauflösung pro Lauf zurückgesetzt.

## Neu in v11 (gegenüber v10)

- Sicherung atomar: erst in eine temporäre Datei kopieren, Größe prüfen, dann umbenennen. Eine abgebrochene
  Kopie (Platte voll, Netzwerk weg) kann nicht mehr für eine gültige Sicherung gehalten werden.
- Halbe Sicherungen aus v10 werden erkannt (Sicherung = abgeschnittener Anfang des noch unveränderten Bildes)
  und durch eine vollständige Kopie ersetzt.
- Schlagwörter aus einer vorhandenen Lightroom-Hierarchie (XMP-lr:HierarchicalSubject) sind geschützt wie
  digiKam-Tags: Steht "`Tiere|Hund`" als eigener Eintrag im Bild, wird "Hund" nicht als alter KI-Tag entfernt.
- Alte CSV-Berichte: Zeilen mit Pfaden auf einem anderen Laufwerk werden einzeln übersprungen, statt das Lesen
  der ganzen Datei abzubrechen.
- KI-Verbindung wird zu Beginn jedes Laufs aus den aktuellen Einstellungen erzeugt (erstelle_client) - wichtig,
  wenn eine Oberfläche LM_STUDIO_URL oder KI_TIMEOUT nach dem Laden ändert.

## Neu in v10 (gegenüber v9)

- Sicherung nach VOLLEM Pfad statt relativ zum Bilderordner: `C:\Fotos\2026\IMG.jpg` -> `SICHERUNG_ORDNER\C\Fotos\2026\IMG.jpg`,
  Netzlaufwerk `\\NAS\Fotos\IMG.jpg` -> `SICHERUNG_ORDNER\UNC\NAS\Fotos\IMG.jpg`. Vorher bekamen gleichnamige Bilder aus
  verschiedenen Ordnern (`2025\IMG_0001.jpg`, `2026\IMG_0001.jpg`) dieselbe Sicherung - das zweite Original wurde nicht
  gesichert. Zeigt das Ziel nicht sicher in den Sicherungsordner, wird das Bild NICHT geschrieben.
  Sicherungen aus v6-v9 bleiben in der alten Struktur liegen (bitte aufbewahren).
- Unterordner, in denen nur ein Journal liegt (harter Abbruch beim ersten Lauf dort), werden mitgelesen.
- Modellliste mit kurzem Timeout (15 s), damit ein hängender Server den Start nicht minutenlang blockiert.
- digiKam/Lightroom: XMP-lr:HierarchicalSubject wird mitgepflegt, wenn das Bild es schon hat und die TagsList
  ergänzt wird - mit dem dort üblichen Trenner "`|`": alte KI-Pfade raus, neue KI-Pfade rein, alles andere bleibt.

## Neu in v9 (gegenüber v8)

- Bilderordner und Modell sind variabel: Abfrage beim Start (Enter = Vorschlag, Modell aus Liste der in LM Studio
  verfügbaren Modelle wählen) oder als Parameter:  python Foto_tagger_kern.py "`D:\Fotos`" --modell `<Name>`
  Die zuletzt gewählten Werte werden beim nächsten Start vorgeschlagen. --ohne-fragen für Läufe ohne Abfrage.
- Modellprüfung beim Start: Der Name in MODELL wird mit den in LM Studio verfügbaren Modellen abgeglichen.
  Passt er nicht, bricht das Skript sofort ab und zeigt die verfügbaren Namen an.
- Abbruch nach KI_MAX_FEHLER_FOLGE KI-Fehlern in Folge (statt jedes Bild ins Leere laufen zu lassen).
  Defekte Bilddateien zählen nicht mit (eigener Status "Fehler Bild").
- Ortsabfrage erst NACH erfolgreicher KI-Antwort (keine unnötigen Anfragen an OpenStreetMap).
- Denkmodelle (Reasoning): Ausgewertet wird nur der Text nach dem letzten `</think>`. Ein abgebrochener
  Denkvorgang gilt als Fehler, statt einen JSON-Entwurf aus dem Denktext zu übernehmen.
- Grenzen für die KI: MAX_ANTWORT_TOKENS, KI_TIMEOUT und nur 1 Wiederholung (vorher bis zu 3 x 600 s je Bild).
  KI_TEMPERATUR ist einstellbar.
- Liefert das Modell "tags" als Text statt Liste, wird an Kommas geteilt (vorher: einzelne Buchstaben als Tags).
  Tags mit nur einem Zeichen werden verworfen.
- Gedächtnis unabhängig vom gewählten Ordner: Protokolle und alte CSVs aus Unterordnern und übergeordneten
  Ordnern werden mitgelesen (bei mehreren Einträgen zählt der neueste). Ordnerwechsel häuft keine KI-Tags mehr an.
- Für die grafische Oberfläche (Foto_tagger_GUI.py / EXE): EXIFTOOL als Pfad einstellbar, ExifTool-Aufrufe ohne
  Konsolenfenster, Stopp-Signal ABBRUCH_ANGEFORDERT (Lauf endet nach dem aktuellen Bild).
- WebP: kein IPTC schreiben/vergleichen (XMP enthält alles) - unveränderte WebP-Bilder werden nicht mehr
  bei jedem Lauf neu geschrieben.

## Neu in v8 (gegenüber v7)

- Ortstags gehen beim erneuten Taggen nicht mehr verloren: Liefert die Ortsauflösung nichts (Dienst nicht
  erreichbar, abgeschaltet, kein GPS), bleiben früher gesetzte Ortstags erhalten, solange sie zu den
  Ortsfeldern (Ort/Bundesland/Land) der Datei passen.
- Nominatim-Schutz: Nach GEO_MAX_FEHLER Bildern in Folge ohne Antwort wird die Ortsauflösung für den Rest
  des Laufs abgeschaltet (statt ~12 s Wartezeit pro Bild). Bei "Rate limit" wird nicht erneut gedrängelt.
- Journal-Fehler (Platte voll, OneDrive sperrt die Datei ...) beenden den Lauf nicht mehr: Nach kurzem
  Wiederholen wird NUR dieses Bild übersprungen und nicht geschrieben (ohne Journal gäbe es keine
  Absturzsicherung). Scheitert nur der abschließende Eintrag, bleibt der pending-Eintrag gültig.
- Unveränderte Bilder werden nicht mehr angefasst: Ergibt der Lauf exakt die Tags, die schon in der Datei
  stehen, wird nichts geschrieben (kein neues MetadataDate, kein erneuter OneDrive-Upload).
  Abschaltbar mit UNVERAENDERTE_NICHT_SCHREIBEN = False.
- Protokolleinträge mit null/fehlenden Listen führen nicht mehr zum Absturz.
- Ein unerwarteter Fehler bei einem Bild beendet den Lauf nicht mehr (Abbruch erst nach 10 in Folge).
- CSV: neue Spalte "Hinweis"; am Ende eine Zusammenfassung der Status.
- Aufgeräumt: ist_getaggt entfernt, unerreichbare Prüfung in parse_ki_antwort entfernt.

## Neu in v7 (gegenüber v6)

- ExifTool-Erfolgscheck repariert: Früher galt "image files updated" in der Ausgabe als Erfolg – diese Zeile
  steht aber auch bei "0 image files updated". Jetzt wird die Anzahl gelesen; Schreibfehler werden gemeldet.
- Tags werden nirgends mehr an Kommas zerschnitten (z. B. "Müller, Anna" bleibt ein Eintrag).
- Absturzsicheres KI-Protokoll: VOR dem Schreiben wird die Vereinigung aus alten und neuen KI-Tags
  gemerkt, nach Erfolg nur die neuen. Bricht der Lauf mittendrin ab, kleben keine KI-Tags in der Datei.
  Das Protokoll wird per Journal (Anhänge-Datei) geführt statt bei jedem Bild komplett neu geschrieben
  (wichtig wegen OneDrive und großer Sammlungen) und beim Start/Ende zusammengeführt.
- "Bereits getaggt" zählt nur noch Sach-Tags und Beschreibungen – Bilder mit nur Gesichtern/Personen
  (auch digiKam-Personen unter TagsList) werden nicht mehr übersprungen.
- Ortsnamen laufen nicht mehr durch die Synonym-Liste (ein Ort "Rad" würde sonst zu "Fahrrad");
  die Schreibweise wird nur an vorhandene Tags angeglichen.
- KI-Antwort wird ab der ersten "{" sauber gelesen (mehrere JSON-Blöcke oder Text drumherum sind kein Problem).

## Neu in v6 – sicheres erneutes Taggen (auch mit BEREITS_GETAGGTE_UEBERSPRINGEN = False)

- Die von der KI gesetzten Tags werden pro Bild in "Foto_tagger_KI_Tags.json" gemerkt.
  Bei einem neuen Lauf werden NUR diese alten KI-Tags ersetzt – eigene/digiKam-Tags bleiben.
- Für Bilder aus früheren Läufen (v5 und älter) werden die alten KI-Tags aus den
  bisherigen CSV-Auswertungen ("`Tagging_Auswertung_*.csv`") rekonstruiert.
- Personennamen (Gesichter) und digiKam-Hierarchien werden nicht mehr in Subject/Keywords kopiert.
- Hat ein Bild eine digiKam-TagsList, werden neue KI-Tags auch dort eingetragen
  (unter "KI-Tags/..."), sonst würde digiKam sie beim Neueinlesen nicht anzeigen.
- Optional Sicherungskopie jedes geänderten Bildes in einem eigenen Ordner außerhalb von OneDrive.
- Vorhandene Beschreibungen werden weiterhin nie überschrieben.
- IPTC-Werte werden normgerecht gekürzt (Schlagwort 64 Bytes, Ort 32 Bytes …); XMP behält den vollen Text.
