"""
Foto_tagger V26.11.22 (Wartungsversion, entstanden aus der Entwicklungsreihe v1-v15)
KI-Verschlagwortung mit LM Studio (lokal) + ExifTool + optionaler Ortsauflösung
+ konsistentem Tag-Vokabular (digiKam-Bestand, Hauptkategorien & Synonyme).

Version V26.11.22, freigegeben am 22.11.2026 (V26.11.20 = Schritt 1-25, V26.11.21 = Schritt 26-41, V26.11.22 = Schritt 42-46).
Release-Notes: Release_Notes_Foto_tagger_V26.11.22.pdf, Anleitung: Anleitung_Foto_tagger_V26.11.22.pdf
(Quelltexte der PDFs: gleichnamige .md-Dateien)

ENTWICKLUNGSVERLAUF

Weiterentwicklung nach den ersten Release-Notes (19.11.2026, für die nächsten Release-Notes)
Schritt für Schritt in zeitlicher Reihenfolge (Anlass -> Änderung). Die Zusammenfassung nach Bereichen folgt danach.

Schritt 1 - Paket V26.11.20 (Kern, GUI, EXE_erstellen.bat):
  Anlass: Freigabe als finale Version, Versionsname = Freigabedatum (JJ.MM.TT).
  Änderung: Foto_tagger_v15.py heißt jetzt Foto_tagger_kern.py (ein Modulname darf keine Punkte enthalten),
  VERSION = "26.11.20", Fenstertitel aus VERSION. Persönliche Voreinstellungen, Pfade und Namen entfernt.
  Screenshots für Anleitung und Release-Notes aus der echten Oberfläche neu erstellt statt nachbearbeitet.
Schritt 2 - Reiter erkennbar (GUI):
  Anlass: Die Reiter waren kaum zu unterscheiden; ein erster Entwurf in Türkis gefiel nicht.
  Änderung: Reiter blau (#1E4E8C aktiv, #DCE5F2 inaktiv). Das Windows-Theme "vista" ignoriert Hintergrundfarben,
  deshalb eigene Elemente aus dem Theme "default". Überschriften in den PDFs ebenfalls blau.
Schritt 3 - Fehler "Plan erstellen" (GUI):
  Anlass: Im Reiter "Dateinamen" war nach "Plan erstellen" keine Ausgabe zu sehen.
  Ursache: Das Ausgabefeld war nur 1 Pixel hoch. Änderung: Fenstergröße wird passend gesetzt, Ausgabe mindestens
  110 Pixel hoch; der Plan meldet zusätzlich die Anzahl.
Schritt 4 - Knöpfe und Ausgabe (GUI):
  Anlass: Start/Stopp waren in jedem Reiter zu sehen; "Dateinamen" hatte keine Statusanzeige wie der Lauf.
  Änderung: Start/Stopp nur im Reiter "Lauf"; Fortschritt, Status und Ausgabe gemeinsam unter allen Reitern.
Schritt 5 - Zurücksetzen (GUI):
  Anlass: "Standardwerte" sah nach dem aktuellen Reiter aus, galt aber für alle.
  Änderung: nach oben verschoben als "Alle Einstellungen zurücksetzen".
Schritt 6 - Abschlusszeile (GUI):
  Anlass: Die ganze Zeile in Rot wirkte wie ein Fehler.
  Änderung: "Umbenannt" grün, "Fehler" rot, Rest blau; davor "… ohne Fehler abgeschlossen".
Schritt 7 - Einstellungen sichern (GUI):
  Anlass: Zurücksetzen löschte auch eigene Synonyme, es gab keine Sicherung.
  Änderung: Knopf "Einstellungen ▾" mit Sichern, Laden, automatischen Sicherungen (höchstens 20) und
  Zurücksetzen, das vorher automatisch sichert.
Schritt 8 - Reiter "Sicherungen verwalten" (neu: foto_backups.py, GUI):
  Anlass: Sicherungen sollten aus dem Programm heraus wiederhergestellt und gelöscht werden (statt robocopy).
  Name nach Abwägung "Foto Backups" -> "Sicherungen" -> "Sicherungen verwalten" (eindeutige Begriffe).
  Änderung: Liste aller Sicherungen, Wiederherstellen, Löschen in den Papierkorb (sonst Rückfrage für endgültig).
  "Dateinamen" ist jetzt der Reiter ganz rechts.
Schritt 9 - Liste und verwaiste Sicherungen (GUI):
  Anlass: Testlauf: Die Liste nutzte den Platz nicht; Sicherungen von Fotos aus gelöschten Ordnern störten.
  Änderung: Die Liste füllt den Reiter; Filter "Alle / Nur mit Foto / Nur ohne Foto (verwaist)".
Schritt 10 - Sicherung je Lauf, echtes Rückgängig (Kern, foto_backups.py):
  Anlass: Wiederherstellen sollte auch für einen ganzen Lauf gehen, nicht nur je Foto.
  Änderung: Sicherung in Laeufe\\<Datum_Uhrzeit>\\ mit lauf.json und lauf.jsonl (Original, Sicherung,
  KI-Protokoll-Eintrag vorher). Rückgängig nimmt Fotos UND KI-Protokoll zurück, neuester Lauf zuerst; gesperrt,
  wenn ein späterer Lauf dieselben Fotos geändert hat. Ansicht "Läufe" / "Einzelne Fotos".
  Fehler im Test: WinError 206 bei Pfaden über 260 Zeichen (Langpfade in Windows aus) -> Pfade mit \\\\?\\.
Schritt 11 - KI-Tags verbessert (Kern):
  Anlass: Auswertung eines Testlaufs (CSV und KI-Protokoll) ergab fünf Verbesserungen.
  Änderung: allgemeine Begriffe weglassen, wenn ein genauerer da ist (Fahrzeug neben LKW); Regel "Dokument nur
  für abfotografiertes Papier"; neue Synonyme (Moos, Künstliche Intelligenz/KI, Mehrzahl-Formen wie Paletten,
  Rohre, Regale; Werkshalle -> Werkhalle). Lastwagen -> "LKW" (ein v15-Test erwartete diese Schreibweise).
Schritt 12 - Beschreibungen ersetzen (Kern, GUI):
  Anlass: Frage, was ein späterer Lauf mit einem besseren Modell macht - alte KI-Beschreibungen blieben stehen.
  Änderung: Schalter "Vom Foto-Tagger geschriebene Beschreibungen ersetzen". Das KI-Protokoll merkt sich die
  geschriebenen Beschreibungen (ältere werden aus CSVs rekonstruiert); eigene Beschreibungen bleiben immer.
Schritt 13 - Bibliotheken und Angleichung (Kern, GUI):
  Anlass: Synonyme sollten als Datei bereitstehen, z. B. auch für andere Sprachen.
  Änderung: Synonyme_Deutsch.txt, Marken.txt, Unerwuenschte_Tags_Deutsch.txt in
  %APPDATA%\\Foto_tagger\\Bibliotheken. Bearbeitbar (auch während eines Laufs), "#" schaltet ab, Updates ergänzen
  nur Fehlendes, eigene Einträge in der Oberfläche haben Vorrang. Mehrzahl wird an vorhandene eigene Tags
  angeglichen (Hinweis in der CSV). Alte Einstellungen werden übernommen (Stand 23).
Schritt 14 - Fenster breiter (GUI):
  Anlass: Bei 150 % Skalierung waren Inhalte abgeschnitten. Änderung: Fenster öffnet 1200 breit.
Schritt 15 - Gleiches Modell überspringen, Temperatur 0 (Kern, GUI):
  Anlass: Testbefund: qwen3-vl lieferte bei Temperatur 0,2 in 16 von 44 Fotos andere Tags als im Lauf davor.
  Änderung: KI-Protokoll merkt das Modell je Foto; "Schon mit diesem KI-Modell getaggte Bilder überspringen".
  Temperatur-Standard 0 (alte Einstellung 0,2 wird auf 0 umgestellt).
  Weiterer Befund: Gemma 4 12B ca. 88 s je Bild, rund 20-mal langsamer und nicht klar besser -> Empfehlung
  qwen3-vl-8b-instruct. Die Restzeit-Berechnung wurde geprüft und ist korrekt.
Schritt 16 - Start/Stopp farbig (GUI):
  Anlass: Man sollte sofort sehen, was gerade möglich ist.
  Änderung: Start grün, Stoppen rot, gesperrt grau - immer nur einer farbig.
Schritt 17 - Ausgabe beim Löschen von Läufen (foto_backups.py):
  Anlass: Die Ausgabe nannte nicht, wie viele Fotos betroffen sind.
  Änderung: "Lauf 19.11.2026 16:32 gelöscht mit 34527 Fotos (…)" und Gesamtzahl. Ohne Tausenderpunkt.
Schritt 18 - Tests (tests\\):
  Tests laufen isoliert (eigener TEMP- und APPDATA-Ordner) - vorher störte die Sperre eines laufenden Foto-Taggers.
  Neue Testdateien für Einstellungen, Sicherungen, Tag-Qualität, Beschreibungen, Bibliotheken.
  Stand: 585 bestanden, 3 bekannte Fehlschläge (test_v09, Startdialog im Terminal).
  Backslashes im Docstring verdoppelt (sonst SyntaxWarning).
Schritt 19 - Einzahl der KI an vorhandene Mehrzahl angleichen (Kern, GUI, tests\\test_v26_bibliotheken.py):
  Anlass: Auswertung von drei Läufen vom 19.11.2026 (Tagging_Auswertung_*.csv, Foto_tagger_KI_Tags.json; 864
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
Schritt 20 - Start-Knopf blau (GUI):
  Anlass: Der grüne Start-Knopf lud zu sehr zum Klicken ein.
  Änderung: Start in Reiter-Blau (#1E4E8C, beim Darüberfahren #2A62AA), Stoppen bleibt rot, gesperrt grau.
  Tests: test_v15_dateinamen_reiter 23 bestanden.
Schritt 21 - Regeln für die KI als Bibliothek (Kern, GUI, tests\\):
  Anlass: Die Regeln für die KI standen nur im Feld des Reiters "KI & Programme" (bzw. fest im Kern). Wie bei
  Synonymen und unerwünschten Tags sollen sie als bearbeitbare Datei extern liegen - auch für Mehrsprachigkeit.
  Änderung: Neue Bibliothek KI_Regeln_Deutsch.txt in %APPDATA%\\Foto_tagger\\Bibliotheken, eine Regel pro Zeile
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
Schritt 22 - Tatsächlich antwortendes Modell, keine Embedding-Modelle (Kern):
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
Schritt 23 - Schreibweise: eigenes Synonym und häufigste Form (Kern, GUI, tests\\test_v26_bibliotheken.py):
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
Schritt 24 - Release-Notes Nachtrag (Release_Notes_Foto_tagger_V26.11.20_Nachtrag.md):
  Anlass: Release-Notes für die Weiterentwicklung seit den ersten Release-Notes.
  Änderung: Release-Notes aus den Schritten 3 bis 23 als Markdown-Datei, auf Wunsch ohne PDF (daher ohne
  Screenshots und ohne farbige Überschriften). Versionsnummer bleibt Arbeitsstand V26.11.20, bis der
  Freigabetag feststeht. Das bisherige PDF Release_Notes_Foto_tagger_V26.11.20.pdf bleibt unverändert.
Schritt 25 - Freigabe V26.11.20 am 20.11.2026, Doku und Paket:
  Anlass: Entwicklung abgeschlossen, Freigabetag = 20.11.2026 - die Versionsnummer V26.11.20 stimmt damit, es war
  nichts umzubenennen (VERSION, Fenstertitel, bat, test_v15, Ordner- und Dateinamen passen bereits).
  Änderung: Neue Anleitung als Markdown (Anleitung_Foto_tagger_V26.11.20.md, ohne PDF) mit den Kapiteln aus der
  Übergabeliste: alles lokal (Ausnahme OpenStreetMap), Bibliotheken, digiKam (nie gleichzeitig, Gesichtserkennung),
  Temperatur 0 und Modellwechsel, "Gedächtnis"-Dateien samt Folgen bei Verlust, Modellempfehlung. Release-Notes
  auf die Freigabe gestellt. Kopf dieses Docstrings angepasst. CLAUDE.md (Übergabe) neu angelegt.
  Hinweis beim Bauen: 'Hidden import "tzdata" not found' ist harmlos.
  Danach auf Wunsch Doku final als PDF: Anleitung_Foto_tagger_V26.11.20.pdf mit neuen Screenshots aller sechs
  Reiter aus der echten Oberfläche (eigener APPDATA-Ordner, neutrale Beispielpfade wie D:\\Fotos\\Beispiel und
  C:\\Users\\<Benutzer>\\..., keine persönlichen Daten) und Release_Notes_Foto_tagger_V26.11.20.pdf (vollständig:
  Neuerungen seit v15, Umstieg, Funktionsumfang, Erkenntnisse, Verlauf v1-v15). Beide ersetzen die PDFs vom
  19.11.2026; die Markdown-Dateien sind die Quelltexte (Nachtrag-Datei in den Release-Notes aufgegangen).
  Paket Foto_tagger_V26.11.20_Paket.zip: Quellcode, Tests, Kombidatei, dist\\Foto_tagger.exe samt ExifTool,
  beide PDFs, CLAUDE.md. Nicht im Paket: Foto_tagger.spec (enthält den Benutzerpfad, entsteht beim Bauen neu).
Schritt 26 - "Nur Fotos aus dem gewählten Bilderordner" standardmäßig aus (GUI, tests\\test_v26_foto_backups.py):
  Anlass: Im Reiter "Sicherungen verwalten" soll der Filter beim Start abgewählt sein.
  Änderung: backup_nur_ordner startet mit False - es werden zunächst alle Sicherungen im Sicherungsordner
  gezeigt; der Filter lässt sich weiter einschalten. Anleitung (Text und Screenshot) angepasst, PDF neu erzeugt.
  Tests: neue Prüfung "Standard ... ist aus". Stand: 632 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt.
Schritt 27 - Vorbereitung der Veröffentlichung (Kern, GUI, neue Dateien, Doku, tests\\test_v26_tag_qualitaet.py):
  Anlass: Das Programm soll anderen zugänglich gemacht werden (z. B. auf GitHub).
  Änderung: Kennung gegenüber OpenStreetMap/Nominatim jetzt "Foto-Tagger/26.11.20" (+ PROJEKT_URL, sobald die
  Projektadresse feststeht) statt "lokaler_foto_tagger_script" - deren Nutzungsregeln verlangen eine eindeutige
  Programmkennung. Quellenangabe "Ortsdaten © OpenStreetMap-Mitwirkende" im Hinweis zum GPS-Schalter, in der
  Ausgabe beim Start eines Laufs mit Ortsauflösung, in Anleitung, Release-Notes und README.
  Neue Dateien: LICENSE (MIT, Name des Rechteinhabers noch einzutragen), THIRD_PARTY_LICENSES.txt (vollständige
  Lizenztexte von Python, Tcl/Tk, openai samt Abhängigkeiten, Pillow, geopy, PyInstaller-Bootloader, Hinweis zu
  ExifTool/Perl), README.md für GitHub, .gitignore, docs\\bilder (Screenshots ohne persönliche Daten).
  Anleitung: neues Kapitel 13 "Lizenz, Haftung und Quellen"; Release-Notes: Abschnitt "Lizenz und Weitergabe".
  Tests: Teil 7 in test_v26_tag_qualitaet (4 Prüfungen). Stand: 636 bestanden, 3 bekannte Fehlschläge
  (test_v09). Kombidatei neu erzeugt. Die EXE muss neu gebaut werden (geänderte Kennung).
Schritt 28 - Rechteinhaber in LICENSE, Projektadresse (LICENSE, Kern):
  Anlass: Name für den Copyright-Vermerk der MIT-Lizenz und GitHub-Konto angegeben.
  Änderung: "Copyright (c) 2026" mit dem Namen des Rechteinhabers (einzige gewollte Namensnennung im Paket).
  PROJEKT_URL = https://github.com/Weberbeis/foto-tagger - die Kennung gegenüber OpenStreetMap lautet damit
  "Foto-Tagger/26.11.20 (+https://github.com/Weberbeis/foto-tagger)". Keine Mailadresse im Programm.
  Test angepasst (prüfte den alten Kennungstext in der ganzen Datei und fand ihn im Verlauf): jetzt "Nominatim
  wird mit der Programmkennung angelegt" und "GitHub-Adresse ohne Mail". Stand: 637 bestanden, 3 bekannte
  Fehlschläge (test_v09). Kombidatei neu erzeugt.
Schritt 29 - Robustheit nach externer Code-Review (foto_backups.py, Kern, Tests):
  Anlass: Eine externe Prüfung (Checkliste mit 7 Punkten) wurde am Code nachvollzogen; 4 Punkte trafen zu.
  Änderung 1 (foto_backups.py): Beim Rückgängigmachen wurde ein Schreibfehler am KI-Protokoll nur ausgegeben - der
  Lauf galt trotzdem als "zurückgenommen", Fotos und Protokoll passten dann nicht zusammen (z. B. wenn OneDrive die
  Datei gerade sperrt). Jetzt: bis zu 3 Versuche (PROTOKOLL_VERSUCHE), danach zählt es als Fehler mit Hinweis
  "Wiederherstellen wiederholen"; der Lauf wird NICHT markiert. Ein zweites Zurücknehmen ist gefahrlos.
  Änderung 2 (Kern): ExifTool hatte kein Zeitlimit. Jetzt EXIFTOOL_TIMEOUT_SCHREIBEN = 120 s für das Schreiben
  eines Bildes; danach wird ExifTool samt Unterprozess (perl.exe) per taskkill beendet - ein einfaches kill()
  ließe die Pipes offen und das Programm hinge weiter. Eine halbe Zwischendatei "<bild>_exiftool_tmp" wird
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
  Tests: neu tests\\test_v26_robustheit.py (27 Prüfungen, u. a. hängendes ExifTool mit Unterprozess); test_v09
  (BadRequest mit/ohne Schemabezug), Integrationstest (Sicherung bleibt nach Schreibfehler); ExifTool-Attrappen
  in test_v09-v14 nehmen das neue timeout-Argument an. Stand: 666 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt. Die EXE muss neu gebaut werden.
Schritt 30 - Spaltenbreiten im Reiter "Sicherungen verwalten" (GUI, tests\\test_v26_foto_backups.py):
  Anlass: Mit der neu gebauten EXE war die Spalte "Lauf vom" zu schmal, das Datum abgeschnitten ("20.11.2026 19:5"),
  ebenso "552,9 ME" in "Größe" - feste Pixelbreiten reichen bei Windows-Skalierung (125/150 %) nicht.
  Änderung: Die Breite der Spalten richtet sich zusätzlich nach einem Mustertext, gemessen in der echten Schrift
  (Datum mit Uhrzeit, "888,8 MB", "888888", "Lauf vom ..."); die bisherigen Werte gelten als Mindestbreite.
  Tests: 3 neue Prüfungen in test_v26_foto_backups. Stand: 669 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt. Die EXE muss neu gebaut werden.
Schritt 31 - Kopfbereich: Überschrift weg, Links zu Doku und Update-Prüfung (GUI, Anleitung, Tests):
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
Schritt 32 - Reiter "Dateinamen bereinigen", gemessene Mindestbreite, Umbruch in der Ausgabe (GUI, Tests):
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
Schritt 33 - Kleinere Reiterschrift (GUI, tests\\test_v26_foto_backups.py):
  Anlass: Die Reiter brauchten viel Breite; eine etwas kleinere Schrift bleibt gut lesbar.
  Änderung: Reiter in Segoe UI 9 statt 10 (wie die übrige Oberfläche), Innenabstand 12 x 5 statt 14 x 6 -
  als Konstanten REITER_SCHRIFT / REITER_ABSTAND, die auch mindestbreite() verwendet (gemessen in Fettschrift,
  weil der aktive Reiter fett ist). Bei 133 % Skalierung bestimmt jetzt die Kopfzeile die Mindestbreite
  (rund 1160 statt 1200 px); die Reiterleiste hat Luft. Stand: 685 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt.
Schritt 34 - Spalte "Status" im Reiter "Sicherungen verwalten" (GUI, tests\\test_v26_foto_backups.py):
  Anlass: "zurückgenommen am 21.11.20…" war abgeschnitten - in Schritt 30 hatte die Status-Spalte keinen
  Mustertext bekommen.
  Änderung: Mustertext = längster möglicher Status (Läufe: "unvollständig (abgebrochen?) - rückgängig möglich",
  jetzt Konstante LAUF_STATUS_UNVOLLSTAENDIG, bzw. "zurückgenommen am …"; Einzelne Fotos: längster der drei
  STATUS_*-Texte). Bei Mindestbreite im echten Fenster geprüft: vollständig lesbar. Tests: 2 neue Prüfungen.
  Stand: 687 bestanden, 3 bekannte Fehlschläge (test_v09). Kombidatei neu erzeugt.
Schritt 35 - Knopf "Alle markieren" auch bei den Läufen, mit Umschalten (GUI, tests\\test_v26_foto_backups.py):
  Anlass: In der Ansicht "Läufe" fehlte "Alle markieren"; gewünscht: nochmals drücken hebt die Auswahl auf.
  Änderung: Knopf zwischen "Liste aktualisieren" und "Markierte Läufe rückgängig machen" - in beiden Ansichten
  gleich: sind alle Einträge markiert, heißt er "Auswahl aufheben" und hebt die Auswahl auf, sonst markiert er
  alle (auch wenn nur ein Teil markiert war). Der Text folgt jeder Auswahländerung (auch Strg+A und Mausklick)
  und springt nach "Liste aktualisieren" zurück; feste Knopfbreite, damit die Leiste nicht springt.
  backups_alle_markieren() (Strg+A-Verhalten) bleibt. Bei Mindestbreite im echten Fenster geprüft: alle Knöpfe
  in einer Zeile. Beschriftungen bleiben groß ("Markierte Läufe …") - Schaltflächen beginnen in Windows immer
  mit Großbuchstaben. Tests: 5 neue Prüfungen. Stand: 692 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt.
Schritt 36 - Einzelne Einträge per Klick ab-/anwählen (GUI, tests\\test_v26_foto_backups.py):
  Anlass: Nach "Alle markieren" ließ ein Klick nicht einzelne Fotos abwählen - der Standard der Liste markierte
  stattdessen NUR den angeklickten Eintrag (alle anderen waren weg). Zum Aussortieren unpraktisch.
  Änderung: In beiden Listen schaltet ein einfacher Klick die Markierung EINES Eintrags um (wie ein Häkchen);
  Umschalt-Klick (Bereich) und Strg-Klick bleiben wie gewohnt, Klicks auf Spaltenköpfe ebenso. Der Knopf
  "Alle markieren"/"Auswahl aufheben" folgt dem. Erklärtext des Reiters ergänzt ("Ein Klick markiert einen
  Eintrag oder hebt die Markierung wieder auf."). Tests: 4 neue Prüfungen (Abwählen bei "alle", erneut
  markieren, Knopftext, Strg-Klick unberührt). Stand: 696 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt.
Schritt 37 - Rückfrage "Läufe rückgängig": Fotos nicht doppelt zählen (GUI, tests\\test_v26_foto_backups.py):
  Anlass: Bei zwei Läufen über denselben Ordner (3 + 6 Fotos) meldete die Rückfrage "9 Foto(s) erhalten den
  Stand VOR dem Lauf zurück" - betroffen waren aber nur 6 verschiedene Fotos.
  Änderung: fotos_text_fuer_laeufe() zählt verschiedene Fotos; bei Überschneidung "6 Foto(s) (9 Sicherungen)",
  sonst wie bisher "9 Foto(s)". Am Ablauf ändert sich nichts (neuester Lauf zuerst, bereits zurückgenommene
  übersprungen). Tests: Rückfrage-Prüfung angepasst, 1 neue Prüfung. Stand: 697 bestanden, 3 bekannte
  Fehlschläge (test_v09). Kombidatei neu erzeugt.
Schritt 38 - Einzelne Fotos: bei mehreren Sicherungen je Foto älteste oder neueste wählen (GUI, Tests):
  Anlass: Nach "Alle markieren" in der Ansicht "Einzelne Fotos" brach "Markierte wiederherstellen" ab, sobald ein
  Foto Sicherungen aus mehreren Läufen hatte ("Bitte pro Foto nur eine Sicherung markieren").
  Änderung: Statt abzubrechen fragt das Programm: Ja = älteste Sicherung je Foto (Stand vor dem ersten Lauf,
  meist das Original; Einmal-Sicherungen und *_original zählen als älteste), Nein = neueste (Stand vor dem
  letzten Lauf), Abbrechen = nichts tun. Danach die gewohnte Rückfrage mit der Anzahl. Neue Funktionen
  mehrfach_gesicherte_fotos() und eine_sicherung_je_foto(). Wie bisher beim Wiederherstellen einzelner Fotos
  werden die Läufe dabei nicht als "zurückgenommen" markiert. Tests: 8 neue Prüfungen (Auswahl je Foto, echtes
  Wiederherstellen neueste/älteste, Abbrechen). Stand: 705 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt.
Schritt 39 - Ende von EXE_erstellen.bat (EXE_erstellen.bat):
  Anlass: Nach dem Bauen sprang das Explorer-Fenster von "dist" in den Vordergrund, die neue EXE ließ sich aber
  erst starten, nachdem das Konsolenfenster ("Drücken Sie eine beliebige Taste") beendet war.
  Änderung: Nach erfolgreichem Bauen kein Explorer und kein "pause" mehr, sondern eine Auswahl
  (choice): S = Foto_tagger direkt starten, O = Ordner dist öffnen, N = beenden (nach 60 s automatisch N);
  danach schließt sich das Fenster selbst. Bei Fehlern bleibt es wie bisher mit "pause" offen, damit die
  Meldung lesbar ist. Datei bleibt CRLF/ASCII. Der neue Schluss wurde einzeln getestet (Standard N nach Ablauf
  der Zeit, Ende erreicht, Rückgabe 0); die bat selbst baut weiterhin nur der Nutzer. Vom Nutzer beim echten
  Bauen bestätigt: alle drei Auswahlen (S, O, N) funktionieren.
Schritt 40 - Rückfrage "älteste/neueste Sicherung" mit klaren Knöpfen (GUI, tests\\test_v26_foto_backups.py):
  Anlass: Die Auswahl aus Schritt 38 lief über Ja/Nein/Abbrechen ("Ja = älteste ...") - irreführend, weil die
  Frage keine Ja/Nein-Frage ist.
  Änderung: Neuer kleiner Dialog waehle_knopf() mit beschrifteten Knöpfen "Älteste Sicherung", "Neueste
  Sicherung", "Abbrechen" (Esc und Schließen-Kreuz = Abbrechen, zentriert über dem Fenster, modal). Im echten
  Fenster per Screenshot geprüft. Tests: 3 neue Prüfungen (Beschriftung, Knopf liefert Wert, Abbrechen), mit
  Notbremse, damit ein Testdialog nie hängen bleibt. Stand: 708 bestanden, 3 bekannte Fehlschläge (test_v09).
  Kombidatei neu erzeugt. Vom Nutzer mit der neuen EXE getestet: Wiederherstellen mit Auswahl funktioniert,
  Bezeichnungen eindeutig.
Schritt 41 - Freigabe V26.11.21 am 21.11.2026, Doku und Veröffentlichung (Kern, bat, Tests, Doku, README):
  Anlass: Schritte 26-40 im echten Betrieb getestet; Freigabe als neue Version am selben Tag.
  Änderung: VERSION = "26.11.21", Kopf-Docstring, Titel in EXE_erstellen.bat, Test "Fenstertitel" (test_v15).
  Doku-Quelltexte umbenannt in Anleitung_Foto_tagger_V26.11.21.md / Release_Notes_Foto_tagger_V26.11.21.md.
  Anleitung: Reiter "Dateinamen bereinigen" ausführlich (Dateitypen, alle Regeln, Sonderzeichen, Duplikate),
  Sicherungen verwalten (Alle markieren/Auswahl aufheben, Klick zum Ab-/Anwählen, älteste/neueste Sicherung,
  3 Versuche beim KI-Protokoll), Ausgabe mit Umbruch, Mindestbreite, Ende von EXE_erstellen.bat, zwei neue
  Zeilen in der Fehlerbehebung (ExifTool-Zeitlimit, KI-Protokoll gesperrt), Programmkennung allgemein
  "Foto-Tagger/<Version>". Release-Notes: neuer Abschnitt "Neu in V26.11.21" (Sicherheit, Oberfläche,
  Sonstiges, bewusst nicht Übernommenes), Zeile V26.11.21 im Entwicklungsverlauf, Qualitätssicherung 19
  Testdateien / 711 Prüfungen, V26.11.20-Teil bleibt vollständig erhalten. README: Dateinamen der Version,
  neue Funktionen. Neue Screenshots aller sechs Reiter (eigenes APPDATA, neutrale Beispielpfade, in
  "Sicherungen verwalten" neutrale Beispiel-Läufe), auch in docs\\bilder; PDFs neu erzeugt (Anleitung 20 Seiten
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
Schritt 42 - Kleinkorrekturen nach weiterer externer Code-Review (Kern, dateinamen_bereinigen.py, Tests):
  Anlass: Externe Prüfung mit 5 Punkten, am Code nachvollzogen. Für die nächste Version, noch nicht veröffentlicht.
  Änderung 1 (Foto_tagger_Tests_komplett.py): Kopf nannte noch "V26.11.20" und "13 Testdateien" - jetzt Stand
  V26.11.21 und "alle_tests.py und 18 Testdateien" (die Prüfung sprach von 12 - tatsächlich 19 Blöcke).
  Änderung 2 (dateinamen_bereinigen.py): index.json der KI-Protokoll-Sicherung wird mit "with" geschrieben und
  gelesen (vorher json.dump/json.load(open(...)) - Datei erst beim Aufräumen geschlossen). Im Programm keine
  weitere solche Stelle.
  Änderung 3 (Kern): Typografische Anführungszeichen („ “ ” ‚ ‘ ’ « » ‹ ›) am Rand eines KI-Tags werden entfernt
  (TYPO_ANFUEHRUNGSZEICHEN) - vorher verwarf FREMDE_SCHRIFT den ganzen Tag. Griechisch/Kyrillisch werden
  weiterhin bewusst verworfen (bei Mehrsprachigkeit später anpassen).
  Nicht übernommen: "/" statt "\\" in den Protokollschlüsseln (nur Windows; vorhandene Protokolle mit über
  10000 Einträgen müssten umgewandelt werden) und Abbau der globalen Variablen (Architektur, siehe Idee
  "Kern in Module aufteilen"). Tests: 1 neue Prüfung (Anführungszeichen). Stand: 709 bestanden, 3 bekannte
  Fehlschläge (test_v09). Kombidatei neu erzeugt. Die EXE muss für einen Test neu gebaut werden.
  Ergänzung nach einer weiteren Bewertung (ChatGPT, Gesamturteil 8,5/10, "jetzt absichern statt neue Funktionen"):
  Änderung 4 (neu tests\\test_v26_dateinamen_kollisionen.py, 25 Prüfungen): Regeln und Namenskollisionen von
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
Schritt 43 - Datenintegrität: vier Randfälle nach "harter" externer Prüfung (foto_backups.py,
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
  Desktop\\Foto_tagger_Werkzeuge (außerhalb des Projekts, enthalten lokale Pfade). VERSION bleibt bis dahin
  "26.11.21". Ordner vom Nutzer schon am 21.11. in Foto_tagger_V26.11.22 umbenannt (Freigabe trotzdem am 22.11.).
  Vereinbart für danach: Umbau der Oberfläche nach dem UI-Konzept des Nutzers (Reiter nach Arbeitsablauf,
  beschriftete Rahmen, Modus als Auswahlknöpfe, Sicherungs-Einstellungen in den Reiter "Sicherungen") als
  eigene Version - Einzelheiten und Entscheidungen in CLAUDE.md.
  Freigabe vorbereitet (Nutzerwunsch, Nummer bleibt bis zum 22.11.): Skript Desktop\\Foto_tagger_Werkzeuge\\
  freigabe.py stellt alle versionsabhängigen Stellen in einem Zug um (sperrt sich vor dem Freigabetag) - an
  einer Kopie des Projekts erprobt: alle Stellen gefunden, bat bleibt CRLF, 753 Tests bestanden, Probe-PDFs
  mit V26.11.22 (Anleitung 20 Seiten/6 Bilder, Release-Notes 8 Seiten), ohne persönliche Daten. Die Hilfsskripte
  (Screenshots, PDFs, Pakete) lesen Projektordner und VERSION jetzt selbst. Außerdem ui_prototyp.py mit
  Entwürfen der neuen Oberfläche (ui_entwurf\\*.png) - vom Nutzer abgenommen, Vorlage für den Umbau.
Schritt 44 - Personen ohne Gesichtsrahmen (Kern, test_v07, Release-Notes):
  Anlass: Frage des Nutzers, wie Bilder mit vielen (4+) Personen aus digiKam behandelt werden. Befund: Die Anzahl
  spielt keine Rolle (alle Namen als Liste, keine Grenze). Aber Personen, die in digiKam OHNE Gesichtsrahmen
  zugewiesen wurden, stehen nur als "People/Name" in der TagsList (kein RegionName) - sie wurden nur im Kontext
  an die KI erkannt, sonst wie Sach-Tags behandelt: Bild galt als "bereits getaggt", Name konnte in die
  Vorlage-Liste, die Angleichung an den Bestand und die digiKam-Hierarchie geraten. Gelöscht wurde nichts.
  Änderung: personennamen_von erkennt zusätzlich die Zweige People/Personen/Person in TagsList ("/") und
  Lightroom-HierarchicalSubject ("|"), auch verschachtelt ("People/Familie/Fritz" -> Fritz); ein oberster Tag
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
Schritt 45 - Allgemeiner Begriff ersetzt alten genaueren KI-Tag: beide gingen verloren (Kern, test_v07):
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
Schritt 46 - Freigabe V26.11.22 am 22.11.2026 (Kern, bat, Tests, Doku, README; Skript freigabe.py):
  Anlass: Wartungsversion mit den Fehlerbehebungen der Schritte 42-45 (Datenintegrität, Tag-Logik), vorbereitet am
  21.11.2026, freigegeben am echten Freigabetag.
  Änderung: VERSION = "26.11.22", Kopf-Docstring, Titel in EXE_erstellen.bat, Test "Fenstertitel" (test_v15),
  Doku-Quelltexte umbenannt (_V26.11.22), Titel der Anleitung, README-Dateinamen, alte PDFs V26.11.21 aus dem
  Projektordner entfernt. Danach Screenshots, PDFs, Tests, EXE, Pakete (Ergebnisse unten nachtragen).
  Ergebnisse: Screenshots aller sechs Reiter mit Fenstertitel V26.11.22 und neutralen Pfaden (docs\\bilder).
  Release-Notes ergänzt (Über diese Version und Entwicklungsverlauf-Zeile V26.11.22 um die Schritte 44/45,
  OpenStreetMap-Kennung im Beispiel 26.11.22). PDFs neu gebaut: Anleitung 861 KB, Release-Notes 271 KB;
  Quelltexte ohne Namen und Benutzerpfade. Tests: 765 bestanden, 3 bekannte Fehlschläge (test_v09);
  Kombidatei neu erzeugt (gleiches Ergebnis).

Zusammenfassung nach Bereichen:
- Oberfläche:
  - Reiter gut erkennbar (blau, aktiver Reiter dunkel). Reihenfolge: Lauf, Schreiben & Sicherung, digiKam &
    Vokabular, KI & Programme, Sicherungen verwalten, Dateinamen.
  - Start/Stopp nur im Reiter "Lauf"; Start blau, Stoppen rot, immer nur einer farbig.
  - Fortschritt, Status und Ausgabe gemeinsam unter allen Reitern; Fenster öffnet breiter (1200) und so hoch,
    dass die Ausgabe sichtbar bleibt.
  - Farbige Abschlusszeilen (grün/rot/blau) mit Hinweis "… ohne Fehler abgeschlossen".
  - Knopf "Einstellungen ▾": Sichern, Laden, automatische Sicherungen, Zurücksetzen (sichert vorher automatisch).
  - Kopf ohne Überschrift; Links "Anleitung", "Release Notes" (PDF, sonst GitHub) und "Nach Updates suchen"
    (nur auf Klick, GitHub).
- Reiter "Dateinamen bereinigen" (vorher "Dateinamen"): Plan meldet die Anzahl, Status wie beim Lauf.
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
- Personen: beliebig viele pro Bild; auch ohne Gesichtsrahmen (nur "People/Name" in digiKam bzw. "People|Name"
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
  %APPDATA%\\Foto_tagger\\Bibliotheken (bearbeitbar, teilbar, weitere Sprachen als zusätzliche Dateien, Updates
  ergänzen nur Fehlendes, Abschalten mit #); in der Oberfläche nur noch eigene Einträge, in beiden Reitern ein
  Knopf "Bibliotheken öffnen".
- "Vom Foto-Tagger geschriebene Beschreibungen ersetzen": für bessere Modelle, eigene Beschreibungen bleiben.
- KI-Protokoll merkt Beschreibung und Modell je Foto. "Schon mit diesem KI-Modell getaggte Bilder überspringen".
  Temperatur-Standard 0 (vorher 0,2: jeder Lauf lieferte andere Tags; auch bei 0 nicht ganz stabil).
  Vermerkt wird das Modell, das laut LM Studio tatsächlich geantwortet hat; Embedding-Modelle sind nicht wählbar.
- Tests laufen isoliert (eigener Temp- und APPDATA-Ordner).

Neu in v15 (gegenüber v14):
- Aufnahmezeit an die KI (AUFNAHMEZEIT_AN_KI): Datum und Uhrzeit aus EXIF werden ans Ende der Anfrage gehängt.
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

Neu in v14 (gegenüber v13):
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
- Testpaket: Integrationstest mit ECHTEM ExifTool (tests\\test_integration_exiftool.py) - läuft auf deinem PC,
  prüft, was wirklich in JPEG/PNG/WebP steht; alle Testdateien liefern einen korrekten Rückgabewert.

Neu in v13 (gegenüber v12):
- VERGLEICH_NAME: Bezeichnung für einen Vergleichslauf, z. B. "ohne Vorlage". Sie wird an die Spalten der
  Vergleichsübersicht und an den CSV-Namen angehängt - so lassen sich auch Einstellungen mit DEMSELBEN Modell
  vergleichen. Parameter:  python Foto_tagger_kern.py --vergleich "ohne Vorlage"  (schaltet den Vergleichsmodus an).
- Hinweis beim Start, wenn im Vergleichsmodus Überspringen-Schalter aktiv sind (sonst fehlen Bilder im Vergleich).
- Der Foto_tagger-Marker wird nur noch gesetzt, wenn er fehlt (keine wachsende Bearbeitungshistorie im Bild).
- Fehlt für ein Bild das KI-Protokoll, gelten Einträge unter "KI-Tags/..." in der digiKam-TagsList als frühere
  KI-Tags (dieser Eltern-Tag gehört ausschließlich dem Skript) - sie bleiben nicht mehr dauerhaft stehen.
- Stopp-Signal ABBRUCH_ANGEFORDERT wird zu Beginn jedes Laufs zurückgesetzt (für die Oberfläche).
- Testpaket im Ordner "tests": python tests\\alle_tests.py

Neu in v12 (gegenüber v11) - Schwerpunkt Genauigkeit:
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

Neu in v11 (gegenüber v10):
- Sicherung atomar: erst in eine temporäre Datei kopieren, Größe prüfen, dann umbenennen. Eine abgebrochene
  Kopie (Platte voll, Netzwerk weg) kann nicht mehr für eine gültige Sicherung gehalten werden.
- Halbe Sicherungen aus v10 werden erkannt (Sicherung = abgeschnittener Anfang des noch unveränderten Bildes)
  und durch eine vollständige Kopie ersetzt.
- Schlagwörter aus einer vorhandenen Lightroom-Hierarchie (XMP-lr:HierarchicalSubject) sind geschützt wie
  digiKam-Tags: Steht "Tiere|Hund" als eigener Eintrag im Bild, wird "Hund" nicht als alter KI-Tag entfernt.
- Alte CSV-Berichte: Zeilen mit Pfaden auf einem anderen Laufwerk werden einzeln übersprungen, statt das Lesen
  der ganzen Datei abzubrechen.
- KI-Verbindung wird zu Beginn jedes Laufs aus den aktuellen Einstellungen erzeugt (erstelle_client) - wichtig,
  wenn eine Oberfläche LM_STUDIO_URL oder KI_TIMEOUT nach dem Laden ändert.

Neu in v10 (gegenüber v9):
- Sicherung nach VOLLEM Pfad statt relativ zum Bilderordner: C:\\Fotos\\2026\\IMG.jpg -> SICHERUNG_ORDNER\\C\\Fotos\\2026\\IMG.jpg,
  Netzlaufwerk \\\\NAS\\Fotos\\IMG.jpg -> SICHERUNG_ORDNER\\UNC\\NAS\\Fotos\\IMG.jpg. Vorher bekamen gleichnamige Bilder aus
  verschiedenen Ordnern (2025\\IMG_0001.jpg, 2026\\IMG_0001.jpg) dieselbe Sicherung - das zweite Original wurde nicht
  gesichert. Zeigt das Ziel nicht sicher in den Sicherungsordner, wird das Bild NICHT geschrieben.
  Sicherungen aus v6-v9 bleiben in der alten Struktur liegen (bitte aufbewahren).
- Unterordner, in denen nur ein Journal liegt (harter Abbruch beim ersten Lauf dort), werden mitgelesen.
- Modellliste mit kurzem Timeout (15 s), damit ein hängender Server den Start nicht minutenlang blockiert.
- digiKam/Lightroom: XMP-lr:HierarchicalSubject wird mitgepflegt, wenn das Bild es schon hat und die TagsList
  ergänzt wird - mit dem dort üblichen Trenner "|": alte KI-Pfade raus, neue KI-Pfade rein, alles andere bleibt.

Neu in v9 (gegenüber v8):
- Bilderordner und Modell sind variabel: Abfrage beim Start (Enter = Vorschlag, Modell aus Liste der in LM Studio
  verfügbaren Modelle wählen) oder als Parameter:  python Foto_tagger_kern.py "D:\\Fotos" --modell <Name>
  Die zuletzt gewählten Werte werden beim nächsten Start vorgeschlagen. --ohne-fragen für Läufe ohne Abfrage.
- Modellprüfung beim Start: Der Name in MODELL wird mit den in LM Studio verfügbaren Modellen abgeglichen.
  Passt er nicht, bricht das Skript sofort ab und zeigt die verfügbaren Namen an.
- Abbruch nach KI_MAX_FEHLER_FOLGE KI-Fehlern in Folge (statt jedes Bild ins Leere laufen zu lassen).
  Defekte Bilddateien zählen nicht mit (eigener Status "Fehler Bild").
- Ortsabfrage erst NACH erfolgreicher KI-Antwort (keine unnötigen Anfragen an OpenStreetMap).
- Denkmodelle (Reasoning): Ausgewertet wird nur der Text nach dem letzten </think>. Ein abgebrochener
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

Neu in v8 (gegenüber v7):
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

Neu in v7 (gegenüber v6):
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

Neu in v6 – sicheres erneutes Taggen (auch mit BEREITS_GETAGGTE_UEBERSPRINGEN = False):
- Die von der KI gesetzten Tags werden pro Bild in "Foto_tagger_KI_Tags.json" gemerkt.
  Bei einem neuen Lauf werden NUR diese alten KI-Tags ersetzt – eigene/digiKam-Tags bleiben.
- Für Bilder aus früheren Läufen (v5 und älter) werden die alten KI-Tags aus den
  bisherigen CSV-Auswertungen ("Tagging_Auswertung_*.csv") rekonstruiert.
- Personennamen (Gesichter) und digiKam-Hierarchien werden nicht mehr in Subject/Keywords kopiert.
- Hat ein Bild eine digiKam-TagsList, werden neue KI-Tags auch dort eingetragen
  (unter "KI-Tags/..."), sonst würde digiKam sie beim Neueinlesen nicht anzeigen.
- Optional Sicherungskopie jedes geänderten Bildes in einem eigenen Ordner außerhalb von OneDrive.
- Vorhandene Beschreibungen werden weiterhin nie überschrieben.
- IPTC-Werte werden normgerecht gekürzt (Schlagwort 64 Bytes, Ort 32 Bytes …); XMP behält den vollen Text.

Benötigt:  pip install openai pillow geopy
"""
import os
import io
import re
import sys
import argparse
import csv
import glob
import json
import time
import base64
import shutil
import tempfile
import subprocess
from collections import Counter, defaultdict
from datetime import datetime

from openai import OpenAI, BadRequestError
from PIL import Image, ImageOps
from geopy.geocoders import Nominatim

VERSION = "26.11.22"

# --- EINSTELLUNGEN ---
# Ordner und Modell sind variabel: beim Start abfragen (BEIM_START_FRAGEN) oder als Parameter übergeben:
#   python Foto_tagger_kern.py "D:\Fotos\2025" --modell qwen2.5-vl-7b-instruct
# Die beiden Werte hier sind nur die Vorschläge/Standardwerte.
BILD_ORDNER = os.path.join(os.path.expanduser("~"), "Pictures")
BEIM_START_FRAGEN = True                 # True = beim Start Ordner und Modell abfragen (Enter = Vorschlag übernehmen)
LETZTE_WAHL_MERKEN = True                # True = zuletzt gewählter Ordner/Modell wird beim nächsten Start vorgeschlagen
BEREITS_GETAGGTE_UEBERSPRINGEN = False   # True = Bilder mit vorhandenen Tags/Beschreibung/digiKam-Daten überspringen
EXIFTOOL_MARKER_UEBERSPRINGEN = False    # True = Bilder mit Foto_tagger-Marker überspringen
GLEICHES_MODELL_UEBERSPRINGEN = True     # True = Bilder, die schon mit DEMSELBEN Modell getaggt wurden, auslassen -
                                         #   ein erneuter Lauf mit gleichem Modell liefert nur andere, nicht bessere
                                         #   Tags. Ein neues Modell taggt sie automatisch neu. (Merkt sich das
                                         #   KI-Protokoll ab V26.11.20.)
GPS_ZU_ORT_AUFLOESEN = True              # True = GPS -> Ortsname (ACHTUNG: sendet Koordinaten an OpenStreetMap!)
NUR_ANALYSIEREN = False                  # True = Nur Bestandsaufnahme ohne KI (Dry-Run, ändert nichts)
NUR_VERGLEICHEN = False                  # True = KI analysiert, Ergebnis NUR in CSV + Vergleichsübersicht, Bilder bleiben
                                         #   unverändert. Zum Vergleichen von Modellen/Einstellungen (je Modell ein Lauf).
VERGLEICH_NAME = ""                      # optionale Bezeichnung eines Vergleichslaufs, z. B. "ohne Vorlage" - wird an die
                                         #   Spalten der Übersicht angehängt (gleiches Modell, andere Einstellung)
CSV_EXPORTIEREN = True                   # True = Auswertungs-CSV im BILD_ORDNER speichern
PROBELAUF_ANZAHL = 0                     # >0 = nach N tatsächlich getaggten Bildern stoppen (zum Testen)
DATEIDATUM_ERHALTEN = True               # True = "Änderungsdatum" der Datei bleibt unverändert (wichtig für Sortierung)
UNVERAENDERTE_NICHT_SCHREIBEN = True     # True = Bild nicht anfassen, wenn der Lauf nichts ändern würde (schont OneDrive)
GEO_MAX_FEHLER = 3                       # Ortsauflösung nach so vielen Bildern IN FOLGE ohne Antwort abschalten (0 = nie)
ORTSNAMEN_VORSILBEN_ENTFERNEN = ["Parroquia"]  # Verwaltungs-Vorsilben, die OpenStreetMap manchmal voranstellt:
                                         #   "Parroquia San José" -> "San José" (gilt für Ort und Bundesland)

# --- SICHERHEIT BEIM ERNEUTEN TAGGEN ---
SICHERUNG_ERSTELLEN = True               # True = vor dem Ändern wird das Original gesichert
SICHERUNG_ORDNER = os.path.join(os.path.expanduser("~"), "Foto_tagger_Sicherung")
                                         # Sicherungen landen hier (NICHT in OneDrive), abgelegt nach vollem Pfad:
                                         #   C:\Users\x\Bilder\2026\a.jpg -> SICHERUNG_ORDNER\C\Users\x\Bilder\2026\a.jpg
                                         #   Es bleibt immer das allererste Original erhalten.
                                         #   Wiederherstellen und Löschen: Reiter "Sicherungen verwalten" der Oberfläche
                                         #   (Logik in foto_backups.py).
                                         # "" = stattdessen "bild.jpg_original" direkt neben dem Bild (wird mit OneDrive
                                         #   hochgeladen!). Rückgängig: exiftool -restore_original -r "BILD_ORDNER"
                                         #   Löschen: exiftool -delete_original! -r "BILD_ORDNER"
KI_TAGS_ERSETZEN = True                  # True = früher von der KI gesetzte Tags werden ersetzt statt angehäuft
ALTE_CSV_AUSWERTEN = True                # True = alte KI-Tags aus früheren CSV-Auswertungen rekonstruieren
KI_BESCHREIBUNG_ERSETZEN = False         # True = eine Beschreibung, die der Foto-Tagger selbst geschrieben hat (und die
                                         #   seitdem niemand geändert hat), wird durch die neue ersetzt - z. B. nach
                                         #   dem Wechsel zu einem besseren Modell. Eigene Beschreibungen bleiben immer.
                                         #   Aus = vorhandene Beschreibungen werden nie überschrieben.
DIGIKAM_TAGSLIST_ERGAENZEN = True        # True = bei Bildern mit digiKam-TagsList die KI-Tags auch dort eintragen
DIGIKAM_KI_ELTERNTAG = "KI-Tags"         # KI-Tags erscheinen in digiKam unter diesem Eltern-Tag (leicht zu finden/löschen)
DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN = False  # True = statt "KI-Tags/Hund" vorhandenen Pfad wie "Tiere/Hund" verwenden
KI_PROTOKOLL_DATEI = "Foto_tagger_KI_Tags.json"  # liegt im BILD_ORDNER – bitte nicht löschen

# --- VOKABULAR-EINSTELLUNGEN (FÜR EINHEITLICHE TAGS IN DIGIKAM) ---
VORHANDENE_TAGS_ALS_VORLAGE = True       # True = Liest bestehende digiKam-Tags aus und gibt sie der KI als Vorlage mit
MAX_VORLAGE_TAGS = 40                    # Höchstzahl der häufigsten bestehenden Tags im KI-Prompt
                                         #   (mehr = einheitlicher, aber die KI übernimmt eher unpassende Begriffe)

# Feste Hauptkategorien, aus denen die KI nach Möglichkeit 1-2 passende Begriffe wählen soll
HAUPTKATEGORIEN = [
    "Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag",
    "Natur", "Landschaft", "Tiere", "Pflanzen", "Essen", "Trinken",
    "Architektur", "Technik", "Fahrzeug", "Sport", "Dokument", "Alltag"
]

# EINGEBAUTE Bibliothek: vereinheitlicht Begriffe automatisch (Schlüssel immer kleingeschrieben!).
# Mit der Oberfläche wird sie als Textdatei in den Ordner "Bibliotheken" geschrieben und kann dort bearbeitet
# werden (BIBLIOTHEK_ORDNER). Eigene Ergänzungen gehören in TAG_SYNONYME (weiter unten) - sie haben Vorrang.
EINGEBAUTE_SYNONYME = {
    "haushund": "Hund",
    "hunde": "Hund",
    "welpe": "Hund",
    "hauskatze": "Katze",
    "katzen": "Katze",
    "pkw": "Auto",
    "kfz": "Auto",
    "kraftfahrzeug": "Auto",
    "personenwagen": "Auto",
    "fahrräder": "Fahrrad",
    "rad": "Fahrrad",
    "bäume": "Baum",
    "blumen": "Blume",
    "berge": "Berg",
    "gebirge": "Berg",
    "wolken": "Wolke",
    "kinder": "Kind",
    "menschen": "Personen",
    "leute": "Personen",
    "speise": "Essen",
    "mahlzeit": "Essen",
    "gericht": "Essen",
    "getränk": "Trinken",
    "sonnig": "Sonnenschein",
    "winterlich": "Winter",
    "sommerlich": "Sommer",
    "herbstlich": "Herbst",
    "frühlingshaft": "Frühling",
    # --- ergänzt in v15 (aus den Testläufen) ---
    # Mehrzahl -> Einzahl
    "flugzeuge": "Flugzeug",
    "männer": "Mann",
    "frauen": "Frau",
    "stühle": "Stuhl",
    "tische": "Tisch",
    "flaschen": "Flasche",
    "bierflaschen": "Bierflasche",
    "wandbilder": "Wandbild",
    "wandgemälde": "Wandbild",
    "boote": "Boot",
    "autos": "Auto",
    "fahrzeuge": "Fahrzeug",
    "häuser": "Haus",
    "steine": "Stein",
    "koffern": "Koffer",
    "kabinen": "Kabine",
    "sitzreihen": "Sitzreihe",
    "schilder": "Schild",
    "informations-schilder": "Schild",
    "palmwedeln": "Palmwedel",
    "zelte": "Zelt",
    "verkehrskegeln": "Verkehrskegel",
    # gleiche Bedeutung -> ein Begriff
    "smartphone": "Handy",
    "telefon": "Handy",
    "mobiltelefon": "Handy",
    "selbstporträt": "Selfie",
    "selbstbildnis": "Selfie",
    "stewardin": "Flugbegleiterin",
    "rollfeld": "Vorfeld",
    "landebahn": "Startbahn",
    "start-und-landebahn": "Startbahn",
    "start- und landebahn": "Startbahn",
    "gepäckförderband": "Gepäckband",
    "durchsuchungsgerät": "Metalldetektor",
    "bauwerk": "Gebäude",
    "laden": "Geschäft",
    # englische Wörter
    "tarmac": "Vorfeld",
    "jetbridge": "Fluggastbrücke",
    "jetway": "Fluggastbrücke",
    "checkin": "Check-in",
    "shop": "Geschäft",
    "pickup": "Pick-up",
    "pickup-truck": "Pick-up",
    "pick-up-truck": "Pick-up",
    "steeringwheel": "Lenkrad",
    "steering wheel": "Lenkrad",
    "grass": "Gras",
    # Schreib- und Kunstwörter der KI
    "berger": "Berg",
    "bergen": "Berg",
    "verkehrskonus": "Verkehrskegel",
    "verkehrskonusse": "Verkehrskegel",
    "start-ende-bahn": "Startbahn",
    "durchgangsmagnet": "Metalldetektor",
    "durchgangssuchgerät": "Metalldetektor",
    "gleitwagen": "Bodenfahrzeug",
    "bodengleitwagen": "Bodenfahrzeug",
    "katzendie": "Katze",
    "macaw": "Ara",
    "macaws": "Ara",
    "parrot": "Papagei",
    "papageien": "Papagei",
    "suitcase": "Koffer",
    "currency": "Währung",
    "money": "Geld",
    "fische": "Fisch",
    "airport": "Flughafen",
    "galeria": "Galerie",
    "galería": "Galerie",
    "strasse": "Straße",
    "bench": "Bank",
    "cafe": "Café",
    "paare": "Paar",
    "küsse": "Kuss",
    "pferde": "Pferd",
    "tannen": "Tanne",
    "fichten": "Fichte",
    "körbe": "Korb",
    "holztische": "Tisch",
    "grasfeld": "Wiese",
    "grasland": "Wiese",
    "grasfläche": "Wiese",
    # --- ergänzt in V26.11.20 (Lauf über einen bereits getaggten Bestand) ---
    "moss": "Moos",
    "künstlicheintelligenz": "Künstliche Intelligenz",
    "kunstliche intelligenz": "Künstliche Intelligenz",
    "ki": "Künstliche Intelligenz",
    "paletten": "Palette",
    "holzpaletten": "Palette",
    "rohre": "Rohr",
    "baumstämme": "Baumstamm",
    "münzen": "Münze",
    "dokumente": "Dokument",
    "geschäfte": "Geschäft",
    "werkstücke": "Werkstück",
    "holzbretter": "Holzbrett",
    "bretter": "Brett",
    "lagerregale": "Lagerregal",
    "regale": "Regal",
    "werkshalle": "Werkhalle",
    "werkshallen": "Werkhalle",
    "werkhallen": "Werkhalle",
    "lastwagen": "LKW",                  # Abkürzung bleibt groß; steht "Lkw" im Bestand, gilt diese Schreibweise
    "lastkraftwagen": "LKW",
}

# Marken in offizieller Schreibweise (sonst würde z. B. "IKEA" zu "Ikea" vereinheitlicht) - eigene Bibliothek.
# Marken, die normal geschrieben werden (Samsung, Nokia, Philips, Dacia ...), brauchen keinen Eintrag.
EINGEBAUTE_MARKEN = {
    "ikea": "IKEA",
    "lego": "LEGO",
    "asus": "ASUS",
    "iphone": "iPhone",
    "ipad": "iPad",
    "imac": "iMac",
    "macbook": "MacBook",
    "airpods": "AirPods",
    "playstation": "PlayStation",
    "youtube": "YouTube",
    "whatsapp": "WhatsApp",
    "paypal": "PayPal",
    "dhl": "DHL",
    "bmw": "BMW",
    "vw": "VW",
    "hp": "HP",
    "lg": "LG",
    "aeg": "AEG",
    "obi": "OBI",
    "dm": "dm",
    "oneplus": "OnePlus",
    "gopro": "GoPro",
    "mercedes": "Mercedes-Benz",
    "mercedes benz": "Mercedes-Benz",
    "coca cola": "Coca-Cola",
    "cocacola": "Coca-Cola",
}

# EIGENE Synonyme (Oberfläche: "Eigene Synonyme") - haben Vorrang vor allen Bibliotheken.
TAG_SYNONYME = {}
# Ordner mit Bibliotheks-Dateien (*.txt). Leer = nur die eingebauten Listen (z. B. beim Start ohne Oberfläche).
BIBLIOTHEK_ORDNER = ""
BESTAND_ANGLEICHEN = True               # True = liefert die KI eine Mehrzahl ("Lagerregale") und gibt es im Bestand
                                        #   schon die Einzahl ("Lagerregal"), wird die vorhandene Form genommen -
                                        #   ebenso umgekehrt (KI "Brett", Bestand "Bretter" -> "Bretter")

LM_STUDIO_URL = "http://localhost:1234/v1"
MODELL = "qwen2.5-vl-7b-instruct"        # None = erstes in LM Studio geladenes Modell verwenden
MAX_BILDSEITE = 1536                     # Die KOPIE für die KI wird auf diese Kantenlänge verkleinert - das Foto auf der
                                         #   Platte bleibt immer unverändert in voller Größe.
                                         #   Größer = mehr Details erkennbar, aber mehr Kontext/Grafikspeicher nötig.
                                         #   0 = nicht verkleinern (Originalgröße an die KI; nur mit viel VRAM und großer
                                         #   Context Length in LM Studio sinnvoll - ein 12-MP-Foto braucht grob 12.000+ Token)
TAG_ANZAHL = "4-6"                       # gewünschte Tag-Anzahl (weniger = weniger Vermutungen)
KI_MIN_TAGS = 3                          # weniger brauchbare Tags = "Übersprungen", gar keine = "Fehler KI"; Bild bleibt
                                         #   in beiden Fällen unverändert (0 = Prüfung aus)
KI_MAX_TAGS = 10                         # mehr Tags werden abgeschnitten (die ersten zählen; 0 = keine Grenze)
AUFNAHMEZEIT_AN_KI = True                # True = Aufnahmedatum/-uhrzeit (EXIF) wird der KI mitgeteilt - hilft bei Tageszeit
                                         #   (Sonnenaufgang morgens, Sonnenuntergang abends, Nacht)
VORHANDENE_TAGS_ALS_KONTEXT = True       # True = die vorhandenen eigenen Tags des Bildes (ohne Personen, ohne frühere
                                         #   KI-Tags) gehen als "gelten als richtig" an die KI - sie ergänzt nur noch
                                         #   und widerspricht nicht (im Test: kein "Aal" mehr neben "Wels")
MAX_KONTEXT_TAGS = 30                    # Höchstzahl dieser Tags pro Bild in der Anfrage
TAGESZEIT_PRUEFEN = True                 # True = KI-Tags Sonnenaufgang/-untergang an die Aufnahmezeit anpassen:
                                         #   vormittags -> Sonnenaufgang, nachmittags -> Sonnenuntergang, 10-15 Uhr -> weg
MARKER = "ExifTool (Foto_tagger)"

# EINGEBAUTE Regeln für die KI (werden nummeriert an den Prompt angehängt). Mit Oberfläche stehen sie in der
# Bibliothek KI_Regeln_Deutsch.txt (BIBLIOTHEK_ORDNER) und sind dort bearbeitbar; eigene Regeln -> PROMPT_REGELN.
EINGEBAUTE_KI_REGELN = [
    "Tagge nur, was im Bild eindeutig zu sehen ist. Im Zweifel weglassen.",
    "Jahreszeit, Wetter, Tageszeit und Stimmung nur angeben, wenn sie eindeutig erkennbar sind.",
    "Marken, Hersteller und Produktnamen (z. B. Samsung, Dacia, Nokia, Xiaomi, Philips) als Tag in der offiziellen "
    "Schreibweise angeben, aber NUR wenn der Name als Logo oder Schriftzug im Bild lesbar ist. Nie nach Form, Farbe "
    "oder Bemalung raten (z. B. keine Airline nach der Lackierung).",
    "Keine Orte, Länder, Personennamen oder Daten aus abgebildeten Texten, Schildern, Bildschirmen oder Fotos ableiten.",
    "Tierarten nur nennen, wenn sie eindeutig sind (z. B. Hund, Katze, Kuh, Pferd). Bei Fischen, Vögeln und Insekten "
    "im Zweifel nur 'Fisch', 'Vogel' oder 'Insekt'.",
    "Personen nicht namentlich benennen und keine Orte raten.",
    "Zeigt das Bild einen Bildschirm, ein Foto oder ein Dokument, tagge zuerst diesen Gegenstand "
    "(z. B. Smartphone, Fotoalbum, Dokument) und den Inhalt nur allgemein.",
    "'Dokument' nur für abfotografiertes Papier, Formulare, Belege oder Text - nie für Fotos von Personen, "
    "Fahrzeugen, Gebäuden oder Landschaften.",
]
PROMPT_REGELN = []                       # EIGENE Regeln (Oberfläche) - werden nach den Bibliotheks-Regeln angehängt

# Allgemeine KI-Tags weglassen, wenn ein genauerer Begriff schon da ist (eigener Tag oder KI-Tag):
#   "Fahrzeug" neben "Lkw", "Rohr" neben "Kanalrohr". Ortstags und eigene Tags werden nie entfernt.
OBERBEGRIFFE_WEGLASSEN = True
OBERBEGRIFFE = {
    "Fahrzeug": ["Auto", "Lkw", "Traktor", "Bus", "Motorrad", "Fahrrad", "Anhänger", "Bagger", "Baumaschine",
                 "Flugzeug", "Boot", "Schiff", "Zug", "Straßenbahn", "Wohnmobil", "Pick-up", "Kran", "Hebebühne",
                 "Gabelstapler", "Roller", "Quad", "Feuerwehrauto", "Krankenwagen", "Polizeiauto"],
    "Rohrleitung": ["Kanalrohr", "Rohr", "Abwasserrohr", "Drainage", "Wasserleitung"],
    "Tiere": ["Hund", "Katze", "Pferd", "Kuh", "Vogel", "Fisch", "Insekt", "Schaf", "Ziege", "Huhn", "Spinne"],
    "Pflanzen": ["Baum", "Blume", "Strauch", "Moos", "Gras", "Wiese", "Tanne", "Fichte"],
    "Essen": ["Kuchen", "Torte", "Pizza", "Brot", "Obst", "Gemüse", "Eis", "Suppe", "Salat"],
    "Technik": ["Computer", "Laptop", "Handy", "Tablet", "Kamera", "Fernseher", "Bildschirm", "Roboter"],
}

# Grenzen für die KI (wichtig bei Denkmodellen, die sonst sehr lange "nachdenken" können)
MAX_ANTWORT_TOKENS = 6000                # Höchstlänge der Antwort inkl. Denktext; ohne Denkmodell reichen ~300
KI_TIMEOUT = 600                         # Sekunden, die auf EIN Bild gewartet wird
KI_TEMPERATUR = 0.0                      # 0 = bei gleichem Foto (fast) immer dieselbe Antwort; im Test lieferte 0.2 bei
                                         #   jedem Lauf andere Tags. Denkmodelle laufen mit ~0.6 oft stabiler.
KI_MAX_FEHLER_FOLGE = 5                  # Lauf abbrechen nach so vielen KI-Fehlern in Folge (0 = nie)

EXIFTOOL = "exiftool"                    # Befehl oder voller Pfad, z. B. r"C:\ExifTool\exiftool.exe"
EXIFTOOL_TIMEOUT_SCHREIBEN = 120         # Sekunden für das Schreiben EINES Bildes; danach wird ExifTool beendet und
                                         #   das Bild als "Fehler Schreiben" gezählt (Lauf geht weiter). Das Einlesen
                                         #   ganzer Ordner hat bewusst kein Limit (10000 Fotos dauern länger).
ABBRUCH_ANGEFORDERT = False              # wird von der Oberfläche gesetzt: Lauf nach dem aktuellen Bild beenden

ENDUNGEN = (".jpg", ".jpeg", ".png", ".webp")
OHNE_IPTC = (".webp",)                   # Formate, in die kein IPTC geschrieben wird (XMP enthält alles)
EINGEBAUTE_UNERWUENSCHTE = {"bild", "foto", "fotografie", "aufnahme", "hintergrund", "szene", "motiv", "image", "photo",
                      # v15: Füllwörter ohne Suchwert
                      "outdoor", "indoor", "außen", "aussen", "außenbereich", "außenaufnahme", "innen",
                      "freiland", "freiluft", "draußen"}
UNERWUENSCHTE_TAGS = set()              # EIGENE unerwünschte Tags (Oberfläche) - zusätzlich zur Bibliothek

# IPTC erlaubt pro Eintrag nur eine bestimmte Anzahl BYTES (Umlaute zählen in UTF-8 doppelt).
# True = IPTC-Werte werden passend gekürzt (ohne Umlaute zu zerschneiden); in XMP steht immer der volle Text.
IPTC_NORMGERECHT = True
IPTC_GRENZEN = {
    "Keywords": 64,
    "Caption-Abstract": 2000,
    "City": 32,
    "Province-State": 32,
    "Country-PrimaryLocationName": 64,
}

def erstelle_client():
    """KI-Verbindung aus den AKTUELLEN Einstellungen (LM_STUDIO_URL, KI_TIMEOUT)."""
    return OpenAI(base_url=LM_STUDIO_URL, api_key="lm-studio", timeout=KI_TIMEOUT, max_retries=1)


client = erstelle_client()   # wird zu Beginn jedes Laufs in main() neu erzeugt
# Kennung gegenüber OpenStreetMap/Nominatim (deren Nutzungsregeln verlangen eine eindeutige Programmkennung,
# höchstens 1 Anfrage pro Sekunde und die Quellenangabe "© OpenStreetMap-Mitwirkende"). Nach der Veröffentlichung
# die Projektadresse eintragen, z. B. "https://github.com/<konto>/foto-tagger".
PROJEKT_URL = "https://github.com/Weberbeis/foto-tagger"
OSM_QUELLENANGABE = "Ortsdaten © OpenStreetMap-Mitwirkende (openstreetmap.org/copyright)"


def programm_kennung():
    """User-Agent für Nominatim: 'Foto-Tagger/26.11.20 (+Projektadresse)' - ohne persönliche Daten."""
    return f"Foto-Tagger/{VERSION}" + (f" (+{PROJEKT_URL})" if PROJEKT_URL else "")


geolocator = Nominatim(user_agent=programm_kennung(), timeout=10)
geo_cache = {}
geo_fehler_folge = 0       # Bilder in Folge, bei denen Nominatim nicht geantwortet hat
geo_abgeschaltet = False   # True = Ortsauflösung für den Rest des Laufs aus

ANTWORT_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "bildanalyse",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "beschreibung": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["beschreibung", "tags"],
            "additionalProperties": False,
        },
    },
}

SPALTEN = [
    "Zeitpunkt", "Status", "Bereits_mit_ExifTool_bearbeitet", "ExifTool_Marker_Details",
    "Ordner", "Dateiname", "Vorher_Beschreibung", "Vorher_Tags_und_Personen",
    "Neu_Beschreibung", "Gesamte_Bereinigte_Tags", "KI_Tags_neu", "KI_Tags_entfernt",
    "digiKam_TagsList_neu", "GPS_Koordinaten",
    "Ermittelter_Ort", "Ermitteltes_Bundesland", "Ermitteltes_Land", "Vollstaendiger_Pfad", "Hinweis",
    "Modell", "KI_Antwort_Tags",
]
VERGLEICH_DATEI = "Modellvergleich_Uebersicht.csv"      # im BILD_ORDNER, wird bei jedem Vergleichslauf ergänzt
SPERR_DATEI = os.path.join(tempfile.gettempdir(), "Foto_tagger.lock")   # Sperre gegen Doppelstart auf diesem PC


# ----------------------------------------------------------------------------
# ExifTool
# ----------------------------------------------------------------------------
class ExifToolZeitueberschreitung(RuntimeError):
    """ExifTool hat innerhalb des Zeitlimits nicht geantwortet und wurde beendet."""


def _beende_prozessbaum(proc):
    """Beendet ExifTool samt Unterprozessen: exiftool.exe startet unter Windows ein eigenes perl.exe - ein
    einfaches kill() ließe das weiterlaufen und die Ausgabe-Pipes offen (dann hinge das Warten darauf)."""
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        proc.kill()
    except OSError:
        pass


def run_exiftool(args, timeout=None):
    """Startet ExifTool über eine UTF-8-Argumentdatei (sicher bei Umlauten in Pfaden und Tags).
    timeout: Sekunden (None = unbegrenzt, z. B. für das Einlesen ganzer Ordner). Bei Überschreitung wird ExifTool
    beendet und ExifToolZeitueberschreitung geworfen."""
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".args", delete=False) as tmp:
        tmp.write("\n".join(args))
        tmp_pfad = tmp.name
    befehl = [EXIFTOOL, "-charset", "utf8", "-charset", "filename=utf8", "-@", tmp_pfad]
    try:
        proc = subprocess.Popen(
            befehl, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="ignore",
            stdin=subprocess.DEVNULL,                                   # nötig, wenn ohne Konsole gestartet (EXE)
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),   # Windows: kein schwarzes Fenster je Aufruf
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            _beende_prozessbaum(proc)
            try:
                proc.communicate(timeout=30)
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass
            raise ExifToolZeitueberschreitung(f"ExifTool hat nach {timeout} s nicht geantwortet und wurde beendet")
        return subprocess.CompletedProcess(befehl, proc.returncode, stdout, stderr)
    finally:
        os.remove(tmp_pfad)


def lese_alle_metadaten(ordner):
    """Liest Metadaten, digiKam-Felder, GPS und Marker aller Bilder in einem Durchlauf."""
    args = ["-r", "-j", "-n"]
    for e in ENDUNGEN:
        args += ["-ext", e.lstrip(".")]
    args += [
        "-XMP:Subject", "-IPTC:Keywords", "-XMP:TagsList", "-XMP-lr:HierarchicalSubject",
        "-XMP:RegionName", "-XMP:PersonInImage",
        "-XMP:Description", "-IPTC:Caption-Abstract",
        "-GPSLatitude", "-GPSLongitude",
        "-EXIF:DateTimeOriginal", "-EXIF:CreateDate", "-XMP:DateCreated",   # Aufnahmezeit für die KI (v15)
        # Ortsfelder: XMP (voller Text, Schlüssel City/State/Country) und IPTC-Felder mit eigenem Namen
        "-XMP:City", "-XMP:State", "-XMP:Country", "-IPTC:Province-State", "-IPTC:Country-PrimaryLocationName",
        "-XMP:CreatorTool", "-EXIF:Software", "-XMP:HistorySoftwareAgent",
        ordner,
    ]
    res = run_exiftool(args)
    fehler = [z.strip() for z in (res.stderr or "").splitlines()
              if z.strip().lower().startswith("error") or "can't locate" in z.lower()]
    if not (res.stdout or "").strip():
        if fehler:   # ExifTool selbst ist kaputt (z. B. exiftool_files fehlt) - NICHT als "0 Bilder" ausgeben
            raise RuntimeError("ExifTool konnte nicht lesen: " + " | ".join(fehler[:3]))
        return {}
    if fehler:
        print(f"[Hinweis] ExifTool meldet {len(fehler)} Lesefehler, z. B.: {fehler[0]}")
    ergebnis = {}
    for eintrag in json.loads(res.stdout):
        src = eintrag.get("SourceFile", "")
        if src.lower().endswith(ENDUNGEN):
            ergebnis[os.path.normpath(src)] = eintrag
    return ergebnis


def pruefe_exiftool_ergebnis(res):
    """
    Wertet die Zusammenfassung von ExifTool aus. Wichtig: "0 image files updated" enthält ebenfalls den Text
    "image files updated" – deshalb wird die ZAHL gelesen. Erfolg = mindestens 1 Bild aktualisiert oder unverändert.
    """
    text = f"{res.stdout or ''}\n{res.stderr or ''}"

    def zahl(muster):
        treffer = re.search(muster, text)
        return int(treffer.group(1)) if treffer else 0

    if zahl(r"(\d+)\s+image files updated") + zahl(r"(\d+)\s+image files unchanged") >= 1:
        return
    zeilen = [z.strip() for z in text.splitlines()
              if z.strip().lower().startswith(("error", "warning")) or "weren't updated" in z]
    meldung = " | ".join(zeilen) or text.strip() or "ExifTool-Fehler (keine Ausgabe)"
    if "already exists" in meldung:
        meldung += (" -> Eine '*_original'-Sicherung neben dem Bild existiert schon. "
                    "Für wiederholtes Taggen SICHERUNG_ORDNER setzen.")
    raise RuntimeError(meldung)


def kuerze_bytes(text, max_bytes):
    """Kürzt Text auf max_bytes UTF-8-Bytes, ohne ein Zeichen (z. B. Umlaut) zu zerschneiden."""
    roh = str(text).encode("utf-8")
    if len(roh) <= max_bytes:
        return str(text)
    return roh[:max_bytes].decode("utf-8", errors="ignore").rstrip(" ,;-")


def iptc_wert(feld, text):
    if not IPTC_NORMGERECHT:
        return text
    return kuerze_bytes(text, IPTC_GRENZEN[feld])


def iptc_liste(werte):
    """Keywords für IPTC: jeden Eintrag kürzen, dabei entstehende Doppelte entfernen."""
    return vereinige_tags([], [iptc_wert("Keywords", w) for w in werte if iptc_wert("Keywords", w)])


def iptc_moeglich(pfad):
    """False für Formate, in die kein IPTC geschrieben wird (siehe OHNE_IPTC)."""
    return not str(pfad).lower().endswith(OHNE_IPTC)


def listen_args(tag, werte):
    """Leert ein Listenfeld und schreibt jeden Wert einzeln (sicher auch bei Kommas im Tag)."""
    return [f"-{tag}="] + [f"-{tag}={w}" for w in werte]


def sicherungs_ziel(pfad, sicherung=None, pm=os.path):
    """
    Ziel der Sicherung aus dem VOLLEN Pfad (eindeutig, egal welcher BILD_ORDNER gewählt ist):
      C:\\Fotos\\2026\\a.jpg       -> <Sicherung>\\C\\Fotos\\2026\\a.jpg
      \\\\NAS\\Fotos\\2026\\a.jpg    -> <Sicherung>\\UNC\\NAS\\Fotos\\2026\\a.jpg
    pm = Pfadmodul (nur für Tests mit ntpath). Wirft RuntimeError, wenn das Ziel nicht sicher im Sicherungsordner läge.
    """
    sicherung = pm.abspath(sicherung if sicherung is not None else SICHERUNG_ORDNER)
    voll = pm.abspath(pfad)
    laufwerk, rest = pm.splitdrive(voll)
    teile = [t for t in re.split(r"[\\/:]+", laufwerk) if t]
    if laufwerk.startswith(("\\\\", "//")):
        teile = ["UNC"] + teile
    teile += [t for t in re.split(r"[\\/]+", rest) if t and t != ".."]
    ziel = pm.join(sicherung, *teile)
    norm = pm.normcase
    if (not teile or norm(ziel) == norm(voll)
            or not norm(ziel).startswith(norm(sicherung).rstrip("\\/") + pm.sep)):
        raise RuntimeError(f"Sicherungsziel unsicher ({ziel}) - Bild wird nicht geschrieben")
    return ziel


def ist_teilkopie(sicherung, pfad, block=65536):
    """
    True, wenn die Sicherung nur der abgeschnittene ANFANG des (noch unveränderten) Bildes ist - also eine
    abgebrochene Kopie. Eine echte Sicherung eines später getaggten Bildes unterscheidet sich schon in den ersten
    Bytes (ExifTool schreibt die Metadaten vorne in die Datei), der Vergleich endet dann sofort.
    """
    groesse_s, groesse_p = os.path.getsize(sicherung), os.path.getsize(pfad)
    if groesse_s >= groesse_p:
        return False
    with open(sicherung, "rb") as fs, open(pfad, "rb") as fp:
        while True:
            a = fs.read(block)
            if not a:
                return True               # ganze Sicherung = Anfang des Bildes
            if fp.read(len(a)) != a:
                return False


def sichere_original(pfad, bild_bearbeitet=False):
    """
    Kopiert das Bild vor der ersten Änderung in den Sicherungsordner (vorhandene Sicherung bleibt).
    Atomar: erst in eine temporäre Datei, Größe prüfen, dann umbenennen - eine abgebrochene Kopie trägt nie den
    endgültigen Namen. Schlägt die Sicherung fehl, wird eine Exception geworfen und das Bild NICHT geschrieben.
    bild_bearbeitet=True (Foto_tagger-Marker im Bild): Eine vorhandene Sicherung wird NIE ersetzt - das Bild ist
    schon verändert, die Sicherung ist das Original. (Eine halbe Kopie aus v10 kann nur bei einem noch
    unbearbeiteten Bild entstehen; nur dann wird sie repariert.)
    """
    ziel = lang_pfad(sicherungs_ziel(pfad))
    if os.path.exists(ziel):
        if bild_bearbeitet or not ist_teilkopie(ziel, pfad):
            return                        # gültige Sicherung vorhanden - das allererste Original bleibt
        print(f"   [Hinweis] Unvollständige Sicherung gefunden und ersetzt: {ziel}")
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    tmp = ziel + ".foto_tagger_tmp"
    try:
        shutil.copy2(pfad, tmp)
        if os.path.getsize(tmp) != os.path.getsize(pfad):
            raise OSError(f"Sicherung unvollständig ({os.path.getsize(tmp)} von {os.path.getsize(pfad)} Bytes)")
        os.replace(tmp, ziel)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


# ---------------------------------------------------------------------------------------------------------------
# Sicherung JE LAUF (ab V26.11.20): Vor jedem Schreiben wird der aktuelle Stand des Bildes in den Ordner des Laufs
# kopiert -> jeder Lauf lässt sich exakt zurücknehmen (Reiter "Sicherungen verwalten").
#   <SICHERUNG_ORDNER>\Laeufe\<JJJJ-MM-TT_hh-mm-ss>\C\Fotos\2026\a.jpg    (voller Pfad wie bisher)
#   <SICHERUNG_ORDNER>\Laeufe\<...>\lauf.json      Kopf: Start, Ende, Bilderordner, Modell, Version
#   <SICHERUNG_ORDNER>\Laeufe\<...>\lauf.jsonl     je Bild eine Zeile: Original, KI-Protokoll-Eintrag VORHER
# Die erste Lauf-Sicherung eines Bildes ist sein Original. Sicherungen aus älteren Versionen (direkt unter
# SICHERUNG_ORDNER\C\...) bleiben gültig und werden weiter angezeigt.
# ---------------------------------------------------------------------------------------------------------------
LAEUFE_ORDNER = "Laeufe"
LAUF = None          # während eines schreibenden Laufs: {"id", "ordner", "kopf", "anzahl"}


def lang_pfad(pfad):
    """Windows: Pfad in Langpfad-Schreibweise (\\\\?\\...) für Dateioperationen - Sicherungen enthalten den vollen
    Pfad des Fotos noch einmal und werden sonst bei tiefen Ordnern länger als 260 Zeichen (WinError 206)."""
    if os.name != "nt" or not pfad:
        return pfad
    p = os.path.abspath(pfad)
    if p.startswith("\\\\?\\"):
        return p
    if p.startswith("\\\\"):
        return "\\\\?\\UNC\\" + p[2:]
    return "\\\\?\\" + p


def lauf_kopf_speichern():
    tmp = os.path.join(LAUF["ordner"], "lauf.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(LAUF["kopf"], f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(LAUF["ordner"], "lauf.json"))


def starte_lauf_sicherung(modell):
    """Legt die Kennung des Laufs fest. Der Ordner entsteht erst beim ersten geänderten Bild."""
    global LAUF
    LAUF = None
    if not (schreibt_dateien() and SICHERUNG_ERSTELLEN and SICHERUNG_ORDNER):
        return
    kennung = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    basis = os.path.join(SICHERUNG_ORDNER, LAEUFE_ORDNER)
    ordner, n = os.path.join(basis, kennung), 1
    while os.path.exists(ordner):
        n += 1
        ordner = os.path.join(basis, f"{kennung}_{n}")
    LAUF = {"id": os.path.basename(ordner), "ordner": ordner, "anzahl": 0, "angelegt": False,
            "kopf": {"id": os.path.basename(ordner), "start": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                     "ende": None, "bild_ordner": BILD_ORDNER, "modell": modell, "version": VERSION,
                     "zurueckgenommen": None}}


def beende_lauf_sicherung():
    global LAUF
    if LAUF and LAUF["angelegt"]:
        LAUF["kopf"]["ende"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        LAUF["kopf"]["anzahl"] = LAUF["anzahl"]
        try:
            lauf_kopf_speichern()
        except OSError as e:
            print(f"[Hinweis] Lauf-Sicherung: Abschluss nicht gespeichert ({e}) - die Sicherungen sind vollständig.")
    LAUF = None


def _lauf_zeile(daten):
    with open(os.path.join(LAUF["ordner"], "lauf.jsonl"), "a", encoding="utf-8") as f:
        f.write("\n" + json.dumps(daten, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def sichere_fuer_lauf(pfad, ki_vorher, protokoll_pfad, schluessel):
    """Stand VOR diesem Lauf sichern (atomar). Wirft eine Exception, wenn das nicht gelingt - dann wird das Bild
    NICHT geschrieben."""
    if not LAUF["angelegt"]:
        os.makedirs(LAUF["ordner"], exist_ok=True)
        lauf_kopf_speichern()
        LAUF["angelegt"] = True
    ziel = sicherungs_ziel(pfad, LAUF["ordner"])
    lz = lang_pfad(ziel)
    os.makedirs(os.path.dirname(lz), exist_ok=True)
    tmp = lz + ".foto_tagger_tmp"
    try:
        shutil.copy2(lang_pfad(pfad), tmp)
        if os.path.getsize(tmp) != os.path.getsize(lang_pfad(pfad)):
            raise OSError(f"Sicherung unvollständig ({os.path.getsize(tmp)} von {os.path.getsize(pfad)} Bytes)")
        os.chmod(tmp, 0o666)                      # Schreibschutz des Bildes nicht in die Sicherung übernehmen
        os.replace(tmp, lz)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    _lauf_zeile({"original": os.path.abspath(pfad), "sicherung": os.path.relpath(ziel, LAUF["ordner"]),
                 "protokoll": protokoll_pfad, "schluessel": schluessel, "ki_vorher": ki_vorher})
    LAUF["anzahl"] += 1


def verwirf_lauf_sicherung(pfad):
    """Schreiben ist gescheitert, das Bild ist unverändert -> seine Lauf-Sicherung wird nicht gebraucht."""
    try:
        ziel = lang_pfad(sicherungs_ziel(pfad, LAUF["ordner"]))
        if os.path.exists(ziel):
            os.remove(ziel)
        _lauf_zeile({"original": os.path.abspath(pfad), "verworfen": True})
        LAUF["anzahl"] -= 1
    except (OSError, RuntimeError):
        pass


def schreibe_metadaten(pfad, beschreibung, plan, vorhandene_beschr, ortsdaten, marker_vorhanden=False):
    """Schreibt Tags, Beschreibung, Ortsdaten und (falls noch nicht vorhanden) den Marker; prüft den ExifTool-Erfolg."""
    jetzt = datetime.now().strftime("%Y:%m:%d %H:%M:%S")

    args = ["-m", "-charset", "iptc=UTF8", "-codedcharacterset=utf8"]
    if SICHERUNG_ERSTELLEN and SICHERUNG_ORDNER:
        if LAUF is None:                          # außerhalb eines Laufs (Einzelaufruf): Sicherung wie bisher
            sichere_original(pfad, bild_bearbeitet=marker_vorhanden)
        # im Lauf hat verarbeite_bild den Stand vorher schon in den Lauf-Ordner gesichert
        args.append("-overwrite_original")
    elif not SICHERUNG_ERSTELLEN:
        args.append("-overwrite_original")
    if DATEIDATUM_ERHALTEN:
        args.insert(0, "-P")
    mit_iptc = iptc_moeglich(pfad)

    args += listen_args("XMP:Subject", plan["subject"])
    if mit_iptc:
        args += listen_args("IPTC:Keywords", iptc_liste(plan["subject"]))
    if plan["tagslist"] is not None:
        args += listen_args("XMP:TagsList", plan["tagslist"])
    if plan.get("hierarchicalsubject") is not None:
        args += listen_args("XMP-lr:HierarchicalSubject", plan["hierarchicalsubject"])
    if not marker_vorhanden:   # nur einmal setzen - sonst wächst die Bearbeitungshistorie (xmpMM:History) mit jedem Lauf
        args += [f"-XMP:HistorySoftwareAgent-={MARKER}", f"-XMP:HistorySoftwareAgent+={MARKER}"]
    args.append(f"-XMP:MetadataDate={jetzt}")

    if not vorhandene_beschr and beschreibung:
        args.append(f"-XMP:Description={beschreibung}")
        if mit_iptc:
            args.append(f"-IPTC:Caption-Abstract={iptc_wert('Caption-Abstract', beschreibung)}")

    if ortsdaten:
        if ortsdaten.get("ort"):
            args.append(f"-XMP:City={ortsdaten['ort']}")
            if mit_iptc:
                args.append(f"-IPTC:City={iptc_wert('City', ortsdaten['ort'])}")
        if ortsdaten.get("bundesland"):
            args.append(f"-XMP:State={ortsdaten['bundesland']}")
            if mit_iptc:
                args.append(f"-IPTC:Province-State={iptc_wert('Province-State', ortsdaten['bundesland'])}")
        if ortsdaten.get("land"):
            args.append(f"-XMP:Country={ortsdaten['land']}")
            if mit_iptc:
                args.append(f"-IPTC:Country-PrimaryLocationName="
                            f"{iptc_wert('Country-PrimaryLocationName', ortsdaten['land'])}")

    args.append(pfad)
    try:
        res = run_exiftool(args, timeout=EXIFTOOL_TIMEOUT_SCHREIBEN)
    except ExifToolZeitueberschreitung:
        # ExifTool schreibt erst in "<bild>_exiftool_tmp" und ersetzt dann das Bild. Wurde es mittendrin beendet,
        # bleibt die halbe Zwischendatei liegen - und ließe jeden weiteren Schreibversuch dieses Bildes scheitern.
        rest = lang_pfad(pfad) + "_exiftool_tmp"
        if os.path.exists(rest):
            try:
                os.remove(rest)
            except OSError:
                pass
        raise
    pruefe_exiftool_ergebnis(res)


# ----------------------------------------------------------------------------
# KI-Protokoll (welche Tags hat die KI gesetzt?)
# ----------------------------------------------------------------------------
def protokoll_schluessel(pfad):
    return os.path.normcase(os.path.relpath(os.path.normpath(pfad), BILD_ORDNER))


def journal_pfad(pfad):
    return pfad + ".journal"


def lade_ki_protokoll(pfad):
    """Lädt das Protokoll und spielt das Journal (Änderungen seit der letzten Zusammenführung) darüber ab."""
    daten = {}
    if os.path.exists(pfad):
        with open(pfad, encoding="utf-8") as f:
            daten = json.load(f)
    if os.path.exists(journal_pfad(pfad)):
        with open(journal_pfad(pfad), encoding="utf-8") as f:
            for zeile in f:
                zeile = zeile.strip()
                if not zeile:
                    continue
                try:
                    eintrag = json.loads(zeile)
                    daten[eintrag["k"]] = eintrag["e"]
                except (json.JSONDecodeError, KeyError, TypeError):
                    continue  # unvollständige letzte Zeile nach einem Abbruch: ExifTool lief dafür nie
    return daten


def speichere_ki_protokoll(daten, pfad):
    """Atomar speichern: bei Abbruch bleibt immer eine gültige Datei zurück."""
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False, indent=1)
    os.replace(tmp, pfad)


def kompaktiere_ki_protokoll(daten, pfad):
    """Schreibt das komplette Protokoll und räumt das Journal weg (nochmaliges Abspielen wäre harmlos)."""
    speichere_ki_protokoll(daten, pfad)
    try:
        os.remove(journal_pfad(pfad))
    except FileNotFoundError:
        pass


def merke_ki_eintrag(kontext, schluessel, eintrag, versuche=3):
    """
    Hängt einen Eintrag ans Journal an (klein und sofort auf der Platte) und merkt ihn danach im Speicher.
    Bei Dateifehlern (z. B. OneDrive hält die Datei kurz gesperrt) wird mehrmals kurz wiederholt, danach
    wird der OSError weitergegeben - der Speicher bleibt dann unverändert.
    Die führende Leerzeile trennt eine eventuell abgebrochene Zeile eines früheren Versuchs sauber ab
    (leere Zeilen und kaputte Zeilen werden beim Laden ignoriert).
    """
    zeile = "\n" + json.dumps({"k": schluessel, "e": eintrag}, ensure_ascii=False) + "\n"
    letzter_fehler = None
    for versuch in range(versuche):
        try:
            with open(journal_pfad(kontext["protokoll_pfad"]), "a", encoding="utf-8") as f:
                f.write(zeile)
                f.flush()
                os.fsync(f.fileno())
            kontext["protokoll"][schluessel] = eintrag
            return
        except OSError as e:
            letzter_fehler = e
            time.sleep(0.3 * (versuch + 1))
    raise letzter_fehler


def protokoll_listen(eintrag):
    """(subject, tagslist) eines Protokolleintrags - immer Listen, auch bei null, fehlenden Feldern oder Unsinn."""
    if not isinstance(eintrag, dict):
        return [], []
    return ([str(t) for t in (eintrag.get("subject") or [])],
            [str(t) for t in (eintrag.get("tagslist") or [])])


def hole_alte_ki(kontext, schluessel, meta=None):
    """
    Bisherige KI-Tags eines Bildes. Leer, wenn nicht ersetzt wird.
    1. Protokolleintrag vorhanden: genau dieser.
    2. Sonst: aus alten CSVs rekonstruiert, dazu (wenn meta übergeben) alles unter dem KI-Eltern-Tag in der
       digiKam-TagsList - dieser Eltern-Tag gehört ausschließlich dem Skript (z. B. nach Verlust der Protokolldatei).
    Alle Stellen (Ortstags behalten, Tag-Planung) rufen DIESE Funktion auf und arbeiten so mit denselben Daten.
    """
    if not KI_TAGS_ERSETZEN:
        return {"subject": [], "tagslist": []}
    eintrag = kontext["protokoll"].get(schluessel)
    if eintrag is not None:
        subject, tagslist = protokoll_listen(eintrag)
        return {"subject": subject, "tagslist": tagslist}
    subject = [str(t) for t in (kontext["alt_csv"].get(schluessel) or [])]
    tagslist = []
    if meta is not None and DIGIKAM_KI_ELTERNTAG:
        ki_pfade = [p for p in als_liste(meta.get("TagsList")) if p.startswith(DIGIKAM_KI_ELTERNTAG + "/")]
        if ki_pfade:
            subject = vereinige_liste(subject, [p.split("/")[-1].strip() for p in ki_pfade])
            tagslist = list(ki_pfade)
    return {"subject": subject, "tagslist": tagslist}


def endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan, beschreibungen=None, modell=None):
    """Protokolleintrag nach erfolgreichem Lauf: nur die neuen KI-Tags - oder, wenn nichts entfernt wird, auch die alten.
    beschreibungen = vom Foto-Tagger geschriebene Beschreibung(en), die jetzt in der Datei stehen (für
    KI_BESCHREIBUNG_ERSETZEN); leer = die Beschreibung im Bild ist eine eigene oder es gibt keine."""
    if KI_TAGS_ERSETZEN:
        subject, tagslist = plan["ki_subject"], plan["ki_tagslist"]
    else:  # nichts wird entfernt -> alte KI-Tags bleiben in der Datei und müssen weiter bekannt sein
        subject = vereinige_liste(vorher_subject, plan["ki_subject"])
        tagslist = vereinige_liste(vorher_tagslist, plan["ki_tagslist"])
    eintrag = {"subject": list(subject), "tagslist": list(tagslist),
               "zeit": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "status": "done"}
    if beschreibungen:
        eintrag["beschreibungen"] = list(dict.fromkeys(b for b in beschreibungen if b))
    if modell:
        eintrag["modell"] = modell                   # für GLEICHES_MODELL_UEBERSPRINGEN
    return eintrag


def uebergeordnete_ordner(ordner):
    """Alle Ordner oberhalb von ordner (nächster zuerst), bis zum Laufwerk."""
    ergebnis = []
    aktuell = os.path.abspath(ordner)
    while True:
        eltern = os.path.dirname(aktuell)
        if not eltern or eltern == aktuell:
            return ergebnis
        ergebnis.append(eltern)
        aktuell = eltern


def neuerer_eintrag(a, b):
    """Von zwei Protokolleinträgen den neueren (Feld 'zeit'); bei Gleichstand/fehlender Zeit gilt a."""
    za = a.get("zeit", "") if isinstance(a, dict) else ""
    zb = b.get("zeit", "") if isinstance(b, dict) else ""
    return b if str(zb) > str(za) else a


def lade_weitere_protokolle(protokoll, protokoll_pfad):
    """
    Liest KI-Protokolle aus Unterordnern und übergeordneten Ordnern (frühere Läufe mit anderem BILD_ORDNER)
    und rechnet ihre Schlüssel auf den aktuellen BILD_ORDNER um. Gibt die Anzahl übernommener Einträge zurück.
    Diese Dateien werden nur gelesen, nie verändert.
    """
    basis = os.path.abspath(BILD_ORDNER)
    eigenes = os.path.normcase(os.path.abspath(protokoll_pfad))
    gefunden = []   # (pfad, umrechnung)

    for wurzel, _, dateien in os.walk(basis):
        if KI_PROTOKOLL_DATEI in dateien or os.path.basename(journal_pfad(KI_PROTOKOLL_DATEI)) in dateien:
            pfad = os.path.join(wurzel, KI_PROTOKOLL_DATEI)
            if os.path.normcase(os.path.abspath(pfad)) == eigenes:
                continue
            praefix = os.path.relpath(wurzel, basis)
            gefunden.append((pfad, lambda k, p=praefix: os.path.normcase(os.path.normpath(os.path.join(p, k)))))

    for eltern in uebergeordnete_ordner(basis):
        pfad = os.path.join(eltern, KI_PROTOKOLL_DATEI)
        if os.path.exists(pfad) or os.path.exists(journal_pfad(pfad)):
            praefix = os.path.normcase(os.path.relpath(basis, eltern)) + os.sep
            gefunden.append((pfad, lambda k, p=praefix: k[len(p):] if os.path.normcase(k).startswith(p) else None))

    uebernommen = 0
    for pfad, umrechnen in gefunden:
        try:
            fremd = lade_ki_protokoll(pfad)
        except Exception as e:
            print(f"   [Hinweis] Protokoll {pfad} nicht lesbar ({e}) - wird ignoriert.")
            continue
        for k, eintrag in fremd.items():
            neu_k = umrechnen(k)
            if not neu_k:
                continue
            if neu_k in protokoll:
                besser = neuerer_eintrag(protokoll[neu_k], eintrag)
                if besser is not protokoll[neu_k]:
                    protokoll[neu_k] = besser
                    uebernommen += 1
            else:
                protokoll[neu_k] = eintrag
                uebernommen += 1
    return uebernommen


def rekonstruiere_alte_ki_tags(ordner):
    """
    Liest frühere CSV-Auswertungen und ermittelt pro Bild, welche Tags damals von der KI kamen:
    v3-v6: Gesamte_Bereinigte_Tags minus Vorher_Tags_und_Personen
    v2:    Spalte Neu_Hinzugefuegte_Tags direkt
    Gesucht wird im Ordner, in allen Unterordnern und in den übergeordneten Ordnern.
    """
    ergebnis = defaultdict(set)
    dateien = glob.glob(os.path.join(glob.escape(ordner), "**", "Tagging_Auswertung_*.csv"), recursive=True)
    for eltern in uebergeordnete_ordner(ordner):
        dateien += glob.glob(os.path.join(glob.escape(eltern), "Tagging_Auswertung_*.csv"))
    for datei in sorted(set(dateien)):
        csv_ordner = os.path.dirname(datei)
        try:
            with open(datei, encoding="utf-8-sig", errors="replace", newline="") as f:
                kopf = f.readline()
                f.seek(0)
                trenner = ";" if kopf.count(";") >= kopf.count(",") else ","
                for z in csv.DictReader(f, delimiter=trenner):
                    if (z.get("Status") or "").strip() != "Aktualisiert":
                        continue
                    gesamt = z.get("Gesamte_Bereinigte_Tags")
                    nur_neu = z.get("Neu_Hinzugefuegte_Tags")
                    if not gesamt and not nur_neu:
                        continue
                    pfad = z.get("Vollstaendiger_Pfad")
                    if not pfad and z.get("Dateiname"):
                        pfad = os.path.join(csv_ordner, z.get("Ordner") or ".", z["Dateiname"])
                    if not pfad:
                        continue
                    try:
                        schluessel = protokoll_schluessel(pfad)
                    except ValueError:
                        continue   # Windows: Pfad auf anderem Laufwerk als BILD_ORDNER (z. B. umgezogener Ordner)
                    if gesamt:
                        vorher = {t.strip().lower() for t in (z.get("Vorher_Tags_und_Personen") or "").split(",")}
                    else:
                        gesamt, vorher = nur_neu, set()
                    for t in gesamt.split(","):
                        t = t.strip()
                        if t and t.lower() not in vorher:
                            ergebnis[schluessel].add(t)
        except Exception as e:
            print(f"   [Hinweis] Alte Auswertung nicht lesbar ({os.path.basename(datei)}): {e}")
    return {k: sorted(v) for k, v in ergebnis.items()}


def rekonstruiere_alte_ki_beschreibungen(ordner):
    """Beschreibungen, die frühere Läufe geschrieben haben (Spalte Neu_Beschreibung der CSV-Berichte, Status
    'Aktualisiert'). Pro Bild alle bekannten Fassungen - für KI_BESCHREIBUNG_ERSETZEN, wenn das Protokoll sie
    noch nicht kennt (Läufe vor V26.11.20)."""
    ergebnis = defaultdict(set)
    dateien = glob.glob(os.path.join(glob.escape(ordner), "**", "Tagging_Auswertung_*.csv"), recursive=True)
    for eltern in uebergeordnete_ordner(ordner):
        dateien += glob.glob(os.path.join(glob.escape(eltern), "Tagging_Auswertung_*.csv"))
    for datei in sorted(set(dateien)):
        csv_ordner = os.path.dirname(datei)
        try:
            with open(datei, encoding="utf-8-sig", errors="replace", newline="") as f:
                kopf = f.readline()
                f.seek(0)
                trenner = ";" if kopf.count(";") >= kopf.count(",") else ","
                for z in csv.DictReader(f, delimiter=trenner):
                    b = (z.get("Neu_Beschreibung") or "").strip()
                    if (z.get("Status") or "").strip() != "Aktualisiert" or not b or b == "(unverändert)":
                        continue
                    pfad = z.get("Vollstaendiger_Pfad")
                    if not pfad and z.get("Dateiname"):
                        pfad = os.path.join(csv_ordner, z.get("Ordner") or ".", z["Dateiname"])
                    try:
                        ergebnis[protokoll_schluessel(pfad)].add(b)
                    except (ValueError, TypeError):
                        continue
        except Exception:
            continue
    return {k: sorted(v) for k, v in ergebnis.items()}


def _beschr_norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().rstrip(".").casefold()


def bekannte_ki_beschreibungen(kontext, schluessel):
    """Alle Beschreibungen, von denen bekannt ist, dass der Foto-Tagger sie für dieses Bild geschrieben hat."""
    eintrag = kontext["protokoll"].get(schluessel)
    bekannt = list(eintrag.get("beschreibungen") or []) if isinstance(eintrag, dict) else []
    bekannt += kontext.get("alt_csv_beschr", {}).get(schluessel, [])
    return [b for b in bekannt if b]


def beschreibung_ersetzbar(vorhandene, neue, kontext, schluessel):
    """True, wenn die vorhandene Beschreibung vom Foto-Tagger stammt (unverändert) und durch eine ANDERE neue
    ersetzt werden soll. Eigene oder in digiKam geänderte Beschreibungen sind nie ersetzbar."""
    if not (KI_BESCHREIBUNG_ERSETZEN and vorhandene and neue):
        return False
    if _beschr_norm(vorhandene) == _beschr_norm(neue):
        return False                                   # gleicher Text -> nichts zu tun
    v = _beschr_norm(vorhandene)
    return any(_beschr_norm(b) == v or kuerze_bytes(b, IPTC_GRENZEN["Caption-Abstract"]).strip() == vorhandene.strip()
               for b in bekannte_ki_beschreibungen(kontext, schluessel))


# ----------------------------------------------------------------------------
# Tags & Vokabular
# ----------------------------------------------------------------------------
def text_aus(wert):
    if wert is None:
        return ""
    if isinstance(wert, list):
        return " ".join(str(x) for x in wert).strip()
    return re.sub(r"\s+", " ", str(wert)).strip()


def als_liste(wert):
    """
    ExifTool-JSON liefert Listen, bei nur einem Eintrag aber einen String. Ein einzelner String ist EIN Eintrag
    und wird nie an Kommas zerschnitten ("Müller, Anna" bleibt ein Tag). Mehrere Einträge kommen als Liste.
    """
    if wert is None or wert == "":
        return []
    teile = wert if isinstance(wert, list) else [wert]
    return [str(t).strip() for t in teile if str(t).strip()]


PERSONEN_ZWEIGE = ("people", "personen", "person")   # oberste Tags der Personen-Hierarchie (digiKam/Lightroom)


def personennamen_von(meta):
    """Alle Personennamen eines Bildes, klein geschrieben: Gesichter (RegionName/PersonInImage) UND Personen, die
    in digiKam ohne Gesichtsrahmen zugewiesen wurden - die stehen nur als 'People/Name' in der TagsList bzw. als
    'People|Name' in der Lightroom-Hierarchie. Die Anzahl der Personen pro Bild spielt keine Rolle."""
    namen = {p.lower() for feld in ("RegionName", "PersonInImage") for p in als_liste(meta.get(feld))}
    for feld, trenner in (("TagsList", "/"), ("HierarchicalSubject", "|")):
        for pfad in als_liste(meta.get(feld)):
            teile = [t.strip() for t in pfad.split(trenner)]
            if len(teile) > 1 and teile[0].lower() in PERSONEN_ZWEIGE and teile[-1]:
                namen.add(teile[-1].lower())
    return namen


def hat_sach_tags_oder_beschreibung(meta):
    """True, wenn das Bild Sach-Tags oder eine Beschreibung hat. Reine Gesichter/Personen zählen nicht."""
    return bool(extrahiere_vorhandene_tags(meta, nur_sach_tags=True)
                or text_aus(meta.get("Description") or meta.get("Caption-Abstract")))


def extrahiere_vorhandene_tags(meta, nur_sach_tags=False):
    """
    Vorhandene XMP-/IPTC-/digiKam-Tags inkl. Personen. Hierarchien ('Tiere/Hund') -> nur 'Hund'.
    Wenn nur_sach_tags=True, werden Personen ignoriert: Gesichtsnamen (RegionName/PersonInImage) UND
    gleichnamige Einträge in Subject/Keywords/TagsList (digiKam legt Personen auch unter TagsList ab).
    (Nur für Anzeige, CSV und Vokabular – geschrieben wird über plane_tags.)
    """
    felder = ("Subject", "Keywords", "TagsList") if nur_sach_tags else (
        "Subject", "Keywords", "TagsList", "RegionName", "PersonInImage"
    )
    personen = personennamen_von(meta) if nur_sach_tags else set()
    tags = []
    for feld in felder:
        for t in als_liste(meta.get(feld)):
            if feld == "TagsList":
                t = t.split("/")[-1].strip()
            if t and t.lower() not in personen:
                tags.append(t)
    return list(dict.fromkeys(tags))


def sammle_vokabular_aus_bestand(alle_meta):
    """
    Sammelt die häufigsten bestehenden Sach-Tags aus der Sammlung (ohne Personennamen),
    damit die KI bestehende digiKam-Begriffe bevorzugt wiederverwendet.
    """
    if not VORHANDENE_TAGS_ALS_VORLAGE:
        return []

    personennamen = set()
    for meta in alle_meta.values():
        personennamen |= personennamen_von(meta)

    zaehler = Counter()
    schreibweisen = defaultdict(Counter)
    weg = unerwuenscht()
    for meta in alle_meta.values():
        for tag in extrahiere_vorhandene_tags(meta, nur_sach_tags=True):
            low = tag.lower()
            if low in personennamen or low in weg:
                continue
            zaehler[low] += 1
            schreibweisen[low][tag] += 1

    # Gibt es mehrere Schreibweisen (HOMAG / Homag), gilt die häufigste - nicht die zuerst gefundene
    return [schreibweisen[low].most_common(1)[0][0] for low, _ in zaehler.most_common(MAX_VORLAGE_TAGS)]


def sammle_bestand(alle_meta, kontext):
    """Alle EIGENEN Sach-Tags der Sammlung (klein -> häufigste Schreibweise) - ohne Personen und ohne frühere
    KI-Tags. Grundlage für die Angleichung von KI-Tags an vorhandene Begriffe (BESTAND_ANGLEICHEN)."""
    zaehler = defaultdict(Counter)
    for pfad, meta in alle_meta.items():
        personen = personennamen_von(meta)
        try:
            alte_ki = {t.lower() for t in hole_alte_ki(kontext, protokoll_schluessel(pfad), meta)["subject"]}
        except ValueError:
            alte_ki = set()
        for tag in extrahiere_vorhandene_tags(meta, nur_sach_tags=True):
            low = tag.lower()
            if low not in personen and low not in alte_ki:
                zaehler[low][tag] += 1
    return {low: c.most_common(1)[0][0] for low, c in zaehler.items()}


def sammle_hierarchie(alle_meta):
    """Blattname -> häufigster vorhandener digiKam-Pfad (z. B. 'hund' -> 'Tiere/Hund'), ohne KI- und Personen-Tags."""
    pfade = defaultdict(Counter)
    for meta in alle_meta.values():
        personen = personennamen_von(meta)
        for p in als_liste(meta.get("TagsList")):
            if DIGIKAM_KI_ELTERNTAG and p.startswith(DIGIKAM_KI_ELTERNTAG + "/"):
                continue
            blatt = p.split("/")[-1].strip().lower()
            if blatt and blatt not in personen:
                pfade[blatt][p] += 1
    return {blatt: c.most_common(1)[0][0] for blatt, c in pfade.items()}


# ---------------------------------------------------------------------------------------------------------------
# Bibliotheken (ab V26.11.20): Synonyme, Marken und unerwünschte Tags als Textdateien im Ordner BIBLIOTHEK_ORDNER.
#   Synonyme_Deutsch.txt, Marken.txt          eine Zeile pro Eintrag:  alt = neu
#   Unerwuenschte_Tags_Deutsch.txt            ein Wort pro Zeile (oder mit Komma getrennt)
#   KI_Regeln_Deutsch.txt                     eine Regel für die KI pro Zeile (Reihenfolge = Nummerierung im Prompt)
#   Jede weitere *.txt wird mitgelesen (Name beginnt mit "Unerwuenscht" -> unerwünschte Tags, mit "KI_Regeln" ->
#   Regeln für die KI, sonst Synonyme).
#   Zeilen mit # sind Kommentare. "# alt = neu" schaltet einen Eintrag ab - er wird bei Updates NICHT wieder ergänzt.
# Wirksam ist: Bibliotheken (alphabetisch) + eigene Einträge aus den Einstellungen (die haben Vorrang).
# ---------------------------------------------------------------------------------------------------------------
BIBLIOTHEK_STAND = 21                    # erhöhen, wenn neue eingebaute Einträge dazukommen
BIBLIOTHEK_SYNONYME = None               # aus den Dateien geladen (None = eingebaute Listen verwenden)
BIBLIOTHEK_UNERWUENSCHT = None
BIBLIOTHEK_KI_REGELN = None              # aus KI_Regeln*.txt geladen (None = EINGEBAUTE_KI_REGELN verwenden)
KI_REGELN_DATEI = "KI_Regeln_Deutsch.txt"
KI_REGELN_PRAEFIX = "ki_regeln"          # Dateien, deren Name so beginnt, enthalten Regeln (keine Synonyme)
KI_REGELN_KOPF = [
    "# Foto-Tagger Bibliothek: Regeln für die KI (Deutsch)",
    "# Bibliothek-Stand: {stand}",
    "# Eine Regel pro Zeile. Die Regeln werden in dieser Reihenfolge nummeriert an die Anfrage an die KI gehängt.",
    "# Abschalten: ein # davor setzen (nicht löschen) - dann wird die Regel bei Updates nicht wieder ergänzt.",
    "# Neue Programmversionen ergänzen hier nur FEHLENDE Regeln; eigene Änderungen bleiben.",
    "# Andere Sprache: Datei kopieren (z. B. KI_Regeln_Englisch.txt), übersetzen und die Regeln hier abschalten.",
    "# Änderungen wirken ab dem nächsten Lauf. Eigene Regeln in der Oberfläche kommen am Ende dazu.",
    "",
]
BESTAND = {}                             # alle vorhandenen Sach-Tags des Laufs: klein -> Schreibweise
LETZTE_ANGLEICHUNGEN = []                # für den CSV-Hinweis: ["Lagerregale -> Lagerregal", ...]

STANDARD_BIBLIOTHEKEN = {
    "Synonyme_Deutsch.txt": ("synonyme", "Synonyme (Deutsch): Mehrzahl, Englisch, gleiche Bedeutung -> ein Begriff"),
    "Marken.txt": ("marken", "Marken in offizieller Schreibweise"),
    "Unerwuenschte_Tags_Deutsch.txt": ("unerwuenscht", "Unerwünschte Tags (Füllwörter ohne Suchwert)"),
}


def _eingebaut(art):
    if art == "synonyme":
        return dict(EINGEBAUTE_SYNONYME)
    if art == "marken":
        return dict(EINGEBAUTE_MARKEN)
    return {w: None for w in sorted(EINGEBAUTE_UNERWUENSCHTE)}


def _bibliothek_zeile(k, v):
    return k if v is None else f"{k} = {v}"


def _lies_bibliothek(pfad):
    """(eintraege, bekannte_schluessel, stand). Auskommentierte Einträge zählen als bekannt (abgeschaltet)."""
    eintraege, bekannt, stand = {}, set(), 0
    with open(pfad, encoding="utf-8-sig") as f:
        for zeile in f:
            z = zeile.strip()
            m = re.match(r"#\s*Bibliothek-Stand:\s*(\d+)", z)
            if m:
                stand = int(m.group(1))
                continue
            aus = z.startswith("#")
            z = z.lstrip("#").strip()
            if not z or (aus and not re.search(r"\S\s*(=|->)\s*\S", z) and " " in z):
                continue                               # leere Zeile oder normaler Kommentartext
            if re.search(r"\s*(=|->)\s*", z):
                teile = re.split(r"\s*(?:=|->)\s*", z, maxsplit=1)
                if len(teile) == 2 and teile[0] and teile[1]:
                    bekannt.add(teile[0].lower())
                    if not aus:
                        eintraege[teile[0].lower()] = teile[1].strip()
            else:
                for w in [w.strip() for w in z.split(",") if w.strip()]:
                    bekannt.add(w.lower())
                    if not aus:
                        eintraege[w.lower()] = None
    return eintraege, bekannt, stand


def schreibe_standard_bibliotheken(ordner):
    """Legt die Standard-Bibliotheken an bzw. ergänzt bei neuerem Programmstand fehlende eingebaute Einträge.
    Geänderte und abgeschaltete (#) Einträge bleiben, wie sie sind."""
    os.makedirs(ordner, exist_ok=True)
    for name, (art, titel) in STANDARD_BIBLIOTHEKEN.items():
        pfad = os.path.join(ordner, name)
        eingebaut = _eingebaut(art)
        if not os.path.exists(pfad):
            kopf = [f"# Foto-Tagger Bibliothek: {titel}",
                    f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}",
                    "# Eine Zeile pro Eintrag" + (": alt = neu" if art != "unerwuenscht" else " (ein Wort)") +
                    ". Groß-/Kleinschreibung links ist egal.",
                    "# Abschalten: ein # davor setzen (nicht löschen) - dann wird der Eintrag bei Updates nicht wieder ergänzt.",
                    "# Neue Programmversionen ergänzen hier nur FEHLENDE Einträge; eigene Änderungen bleiben.",
                    "# Weitere Bibliotheken: einfach eine weitere .txt-Datei in diesen Ordner legen.", ""]
            with open(pfad, "w", encoding="utf-8") as f:
                f.write("\n".join(kopf + [_bibliothek_zeile(k, v) for k, v in eingebaut.items()]) + "\n")
            continue
        _, bekannt, stand = _lies_bibliothek(pfad)
        if stand >= BIBLIOTHEK_STAND:
            continue
        neu = [_bibliothek_zeile(k, v) for k, v in eingebaut.items() if k not in bekannt]
        text = open(pfad, encoding="utf-8-sig").read()
        if re.search(r"#\s*Bibliothek-Stand:\s*\d+", text):
            text = re.sub(r"#\s*Bibliothek-Stand:\s*\d+", f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}", text, count=1)
        else:
            text = f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}\n" + text
        if neu:
            text = text.rstrip("\n") + f"\n\n# --- ergänzt mit Stand {BIBLIOTHEK_STAND} ---\n" + "\n".join(neu) + "\n"
        tmp = pfad + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, pfad)


def _lies_ki_regeln(pfad):
    """(aktive_regeln, bekannte_regeln, stand) einer Regel-Bibliothek. Jede Zeile ist eine Regel - Kommas, '=' und
    '->' gehören zum Text. '# Regel' ist abgeschaltet, zählt aber als bekannt (wird bei Updates nicht ergänzt)."""
    aktiv, bekannt, stand = [], set(), 0
    with open(pfad, encoding="utf-8-sig") as f:
        for zeile in f:
            z = zeile.strip()
            m = re.match(r"#\s*Bibliothek-Stand:\s*(\d+)", z)
            if m:
                stand = int(m.group(1))
            elif z.startswith("#"):
                bekannt.add(z.lstrip("#").strip())
            elif z:
                bekannt.add(z)
                if z not in aktiv:
                    aktiv.append(z)
    return aktiv, bekannt, stand


def _schreibe_atomar(pfad, text):
    with open(pfad + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(pfad + ".tmp", pfad)


def schreibe_ki_regeln(ordner, reihenfolge=None, abgeschaltet=()):
    """Legt KI_Regeln_Deutsch.txt an (Reihenfolge: zuerst 'reihenfolge', dann die übrigen eingebauten Regeln;
    'abgeschaltet' mit # davor) bzw. ergänzt bei neuerem Programmstand fehlende eingebaute Regeln."""
    os.makedirs(ordner, exist_ok=True)
    pfad = os.path.join(ordner, KI_REGELN_DATEI)
    abgeschaltet = set(abgeschaltet)
    if not os.path.exists(pfad):
        regeln = [r for r in (reihenfolge or []) if r in EINGEBAUTE_KI_REGELN]
        regeln += [r for r in EINGEBAUTE_KI_REGELN if r not in regeln]
        zeilen = [k.format(stand=BIBLIOTHEK_STAND) for k in KI_REGELN_KOPF]
        zeilen += [f"# {r}" if r in abgeschaltet else r for r in regeln]
        _schreibe_atomar(pfad, "\n".join(zeilen) + "\n")
        return
    _, bekannt, stand = _lies_ki_regeln(pfad)
    if stand >= BIBLIOTHEK_STAND:
        return
    text = open(pfad, encoding="utf-8-sig").read()
    if re.search(r"#\s*Bibliothek-Stand:\s*\d+", text):
        text = re.sub(r"#\s*Bibliothek-Stand:\s*\d+", f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}", text, count=1)
    else:
        text = f"# Bibliothek-Stand: {BIBLIOTHEK_STAND}\n" + text
    neu = [r for r in EINGEBAUTE_KI_REGELN if r not in bekannt]
    if neu:
        text = text.rstrip("\n") + f"\n\n# --- ergänzt mit Stand {BIBLIOTHEK_STAND} ---\n" + "\n".join(neu) + "\n"
    _schreibe_atomar(pfad, text)


def uebernimm_ki_regeln(ordner, gespeicherte_regeln, abgeschaltet=()):
    """Umstellung der Oberfläche auf die Regel-Bibliothek: Gibt es die Datei noch nicht, übernimmt sie die
    eingebauten Regeln in der gespeicherten Reihenfolge (der Prompt bleibt gleich). 'abgeschaltet' = eingebaute
    Regeln, die der Nutzer gelöscht hatte - sie bekommen ein # davor."""
    pfad = os.path.join(ordner, KI_REGELN_DATEI)
    if not os.path.exists(pfad):
        schreibe_ki_regeln(ordner, gespeicherte_regeln, abgeschaltet)
        return
    abgeschaltet = set(abgeschaltet)
    if not abgeschaltet:
        return
    zeilen = open(pfad, encoding="utf-8-sig").read().splitlines()
    neu = [f"# {z.strip()}" if z.strip() in abgeschaltet else z for z in zeilen]
    if neu != zeilen:
        _schreibe_atomar(pfad, "\n".join(neu) + "\n")


def ki_regeln():
    """Wirksame Regeln für die KI: Bibliothek (oder eingebaute Liste) + eigene Regeln (doppelte nur einmal)."""
    basis = BIBLIOTHEK_KI_REGELN if BIBLIOTHEK_KI_REGELN is not None else EINGEBAUTE_KI_REGELN
    return list(dict.fromkeys(r.strip() for r in [*basis, *PROMPT_REGELN] if r and r.strip()))


def schalte_bibliothek_eintraege_ab(ordner, schluessel):
    """Setzt in den Standard-Bibliotheken ein # vor die Einträge mit diesen Schlüsseln (z. B. früher gelöschte
    eingebaute Synonyme). Sie bleiben sichtbar und werden bei Updates nicht wieder aktiv."""
    schluessel = {s.lower() for s in schluessel}
    for name in STANDARD_BIBLIOTHEKEN:
        pfad = os.path.join(ordner, name)
        if not os.path.isfile(pfad):
            continue
        zeilen, geaendert = [], False
        with open(pfad, encoding="utf-8-sig") as f:
            for zeile in f.read().splitlines():
                z = zeile.strip()
                k = re.split(r"\s*(?:=|->)\s*", z, maxsplit=1)[0].lower() if z and not z.startswith("#") else None
                if k in schluessel:
                    zeilen.append(f"# {z}   (abgeschaltet - war in deinen Einstellungen gelöscht)")
                    geaendert = True
                else:
                    zeilen.append(zeile)
        if geaendert:
            with open(pfad + ".tmp", "w", encoding="utf-8") as f:
                f.write("\n".join(zeilen) + "\n")
            os.replace(pfad + ".tmp", pfad)


def lade_bibliotheken(ordner=None):
    """Liest alle *.txt im Bibliotheks-Ordner. Gibt (synonyme, unerwuenscht, info) zurück und setzt die globalen
    Bibliotheks-Listen. info: {"dateien": [...], "regeln": [...], "regel_dateien": [...]}. Ohne Ordner: eingebaute
    Listen."""
    global BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN
    ordner = BIBLIOTHEK_ORDNER if ordner is None else ordner
    if not ordner:
        BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN = None, None, None
        return ({**EINGEBAUTE_SYNONYME, **EINGEBAUTE_MARKEN}, set(EINGEBAUTE_UNERWUENSCHTE),
                {"dateien": [], "regeln": list(EINGEBAUTE_KI_REGELN), "regel_dateien": []})
    schreibe_standard_bibliotheken(ordner)
    schreibe_ki_regeln(ordner)
    syn, unerw, regeln, dateien, regel_dateien = {}, set(), [], [], []
    for name in sorted(os.listdir(ordner)):
        pfad = os.path.join(ordner, name)
        if not name.lower().endswith(".txt") or not os.path.isfile(pfad):
            continue
        try:
            if name.lower().startswith(KI_REGELN_PRAEFIX):
                aktiv, _, _ = _lies_ki_regeln(pfad)
                regeln += [r for r in aktiv if r not in regeln]
                regel_dateien.append(name)
            else:
                eintraege, _, _ = _lies_bibliothek(pfad)
                if name.lower().startswith("unerwuenscht"):
                    unerw |= set(eintraege)
                else:
                    syn.update({k: v for k, v in eintraege.items() if v})
        except (OSError, UnicodeDecodeError) as e:
            print(f"[Hinweis] Bibliothek {name} nicht lesbar ({e}) - wird übersprungen.")
            continue
        dateien.append(name)
    BIBLIOTHEK_SYNONYME, BIBLIOTHEK_UNERWUENSCHT, BIBLIOTHEK_KI_REGELN = syn, unerw, regeln
    return syn, unerw, {"dateien": dateien, "regeln": regeln, "regel_dateien": regel_dateien}


def synonyme():
    """Wirksame Synonyme: Bibliotheken (oder eingebaute Listen) + eigene Einträge (Vorrang)."""
    basis = BIBLIOTHEK_SYNONYME if BIBLIOTHEK_SYNONYME is not None else {**EINGEBAUTE_SYNONYME, **EINGEBAUTE_MARKEN}
    return {**basis, **{k.lower(): v for k, v in TAG_SYNONYME.items()}}


def unerwuenscht():
    """Wirksame unerwünschte Tags: Bibliotheken (oder eingebaute Liste) + eigene."""
    basis = BIBLIOTHEK_UNERWUENSCHT if BIBLIOTHEK_UNERWUENSCHT is not None else EINGEBAUTE_UNERWUENSCHTE
    return set(basis) | {t.lower() for t in UNERWUENSCHTE_TAGS}


def _ohne_umlaut(wort):
    """Letzten Umlaut zurücksetzen: 'bäum' -> 'baum', 'häus' -> 'haus' (Mehrzahl mit Umlaut)."""
    for i in range(len(wort) - 1, -1, -1):
        if wort[i] in "äöü":
            return wort[:i] + {"ä": "a", "ö": "o", "ü": "u"}[wort[i]] + wort[i + 1:]
    return wort


# (Endung, Mindestlänge der Einzahl) - Mindestlängen verhindern Fehlgriffe wie Reise->Reis, Eisen->Eis, Rinde->Rind
MEHRZAHL_REGELN = (("en", 5), ("n", 4), ("er", 4), ("e", 5), ("s", 4))


def _einzahl_formen(low):
    """Mögliche Einzahl-Formen eines kleingeschriebenen Wortes nach MEHRZAHL_REGELN (mit Mindestlängen)."""
    for endung, minimum in MEHRZAHL_REGELN:
        if not low.endswith(endung):
            continue
        basis = low[:-len(endung)]
        for kandidat in dict.fromkeys((basis, _ohne_umlaut(basis))):
            umlaut = kandidat != basis
            if len(kandidat) >= minimum or (umlaut and len(kandidat) >= 4):
                yield kandidat


def einzahl_im_bestand(tag):
    """Liefert die im Bestand vorhandene Einzahl zu einer Mehrzahl ('Lagerregale' -> 'Lagerregal'), sonst None.
    Nur Begriffe, die es im Bestand schon gibt - es wird nichts Neues erfunden."""
    low = tag.lower()
    if not BESTAND or low in BESTAND or " " in low:
        return None
    for kandidat in _einzahl_formen(low):
        if kandidat in BESTAND:
            return BESTAND[kandidat]
    return None


def mehrzahl_im_bestand(tag):
    """Umkehrung von einzahl_im_bestand: liefert die im Bestand vorhandene Mehrzahl zu einer Einzahl der KI
    ('Brett' -> 'Bretter', 'Palette' -> 'Paletten', 'Baum' -> 'Bäume'), sonst None. Es gelten dieselben Regeln
    und Mindestlängen (kein 'Reis' -> 'Reise', kein 'Eis' -> 'Eisen')."""
    low = tag.lower()
    if not BESTAND or low in BESTAND or " " in low:
        return None
    staemme = [low] + [low[:i] + {"a": "ä", "o": "ö", "u": "ü"}[low[i]] + low[i + 1:]
                       for i in range(len(low) - 1, -1, -1) if low[i] in "aou"]
    for endung, _ in MEHRZAHL_REGELN:
        for stamm in staemme:
            kandidat = stamm + endung
            if kandidat in BESTAND and low in _einzahl_formen(kandidat):
                return BESTAND[kandidat]
    return None


def wende_vokabular_an(tag, vokabular_map):
    """Normalisiert einen KI-Tag über Synonyme und gleicht ihn mit bestehenden Vokabular-Tags ab.
    Ein EIGENES Synonym (Oberfläche) gilt genau so, wie es eingetragen ist - auch gegen eine andere Groß-/Klein-
    schreibung in den vorhandenen Tags (z. B. 'homag = HOMAG', obwohl manche Fotos noch 'Homag' haben)."""
    low = tag.lower()
    eigene = {k.lower(): v for k, v in TAG_SYNONYME.items()}
    if low in eigene and eigene[low]:
        return eigene[low]
    syn = synonyme()
    if low in syn:
        tag = syn[low]
        low = tag.lower()
    if low in vokabular_map:
        return vokabular_map[low]
    if low in BESTAND:
        return BESTAND[low]
    if BESTAND_ANGLEICHEN:
        form = einzahl_im_bestand(tag) or mehrzahl_im_bestand(tag)
        if form:
            LETZTE_ANGLEICHUNGEN.append(f"{tag} -> {form}")
            return form
    return tag


FREMDE_SCHRIFT = re.compile(r"[^\u0000-ɏ‐-―]")   # alles außer lateinischer Schrift (inkl. Umlaute, é, ñ)
TYPO_ANFUEHRUNGSZEICHEN = "„“”‚‘’«»‹›"   # „ “ ” ‚ ‘ ’ « » ‹ ›


def normalisiere_schreibweise(t):
    """'FLUGZEUG' -> 'Flugzeug', 'TEILnehmer' -> 'Teilnehmer'. Abkürzungen bis 3 Buchstaben (LKW, USA, BMW) bleiben.
    Marken mit besonderer Schreibweise (IKEA, LEGO, iPhone) stellt danach die Synonymliste wieder her."""
    woerter = []
    for w in t.split(" "):
        if (w.isupper() and len(w) > 3) or re.fullmatch(r"[A-ZÄÖÜ]{2,}[a-zäöüß]+", w):
            w = w[0] + w[1:].lower()
        woerter.append(w)
    return " ".join(woerter)


def bereinige_ki_tags(tags, vokabular_map):
    ergebnis = []
    weg = unerwuenscht()
    del LETZTE_ANGLEICHUNGEN[:]
    for t in tags:
        # auch typografische Anführungszeichen am Rand entfernen - sonst verwirft FREMDE_SCHRIFT den ganzen Tag
        t = re.sub(r"\s+", " ", str(t)).strip(" .,;:#\"' -" + TYPO_ANFUEHRUNGSZEICHEN)
        if len(t) < 2 or len(t) > 40 or t.lower() in weg:
            continue
        if FREMDE_SCHRIFT.search(t):          # z. B. chinesische Zeichen - als Tag unbrauchbar
            continue
        t = normalisiere_schreibweise(t)
        if t.islower():
            t = t[0].upper() + t[1:]
        t = wende_vokabular_an(t, vokabular_map)
        if t.lower() not in weg:
            ergebnis.append(t)
    return list(dict.fromkeys(ergebnis))


def entferne_oberbegriffe(ki_tags, vorhandene):
    """
    Allgemeine KI-Tags weglassen, wenn ein genauerer Begriff schon da ist - in den eigenen Tags oder den KI-Tags:
      1. Liste OBERBEGRIFFE ("Fahrzeug" neben "Lkw", "Tiere" neben "Hund")
      2. zusammengesetzte Wörter: "Rohr" neben "Kanalrohr", "Holz" neben "Brennholz" (Oberbegriff mind. 4 Buchstaben,
         damit z. B. "Tor" neben "Traktor" oder "Hof" neben "Bahnhof" bleibt)
    Nur für KI-Sach-Tags gedacht (Ortstags kommen erst danach dazu - "Österreich" neben "Oberösterreich" bleibt).
    Gibt (behaltene_tags, weggelassene_tags) zurück.
    """
    if not OBERBEGRIFFE_WEGLASSEN:
        return list(ki_tags), []
    alle = {t.lower() for t in list(ki_tags) + list(vorhandene)}
    genauer = {k.lower(): {u.lower() for u in v} for k, v in OBERBEGRIFFE.items()}
    behalten, weg = [], []
    for t in ki_tags:
        low = t.lower()
        andere = alle - {low}
        if low in genauer and genauer[low] & andere:
            weg.append(t)
        elif len(low) >= 4 and " " not in low and any(
                a.endswith(low) and len(a) > len(low) + 2 and " " not in a for a in andere):
            weg.append(t)
        else:
            behalten.append(t)
    return behalten, weg


def vereinige_tags(vorhandene, neue):
    """Vorhandene Tags bleiben unverändert (auch Groß-/Kleinschreibung), neue werden ohne Duplikate ergänzt."""
    gesamt = {}
    for t in list(vorhandene) + list(neue):
        gesamt.setdefault(t.lower(), t)
    return list(gesamt.values())


def als_hs_pfad(tagslist_pfad):
    """digiKam-TagsList-Pfad 'KI-Tags/Hund' -> Lightroom-HierarchicalSubject 'KI-Tags|Hund'."""
    return "|".join(teil.strip() for teil in str(tagslist_pfad).split("/"))


def geschuetzte_tags(meta, alte_ki_tl):
    """Nie als alter KI-Tag entfernt (klein geschrieben): Personen und die Blätter der eigenen digiKam- UND
    Lightroom-Hierarchie (alles außer früheren KI-Pfaden)."""
    alte_ki_tl = set(alte_ki_tl)
    alte_ki_hs = {als_hs_pfad(p) for p in alte_ki_tl}
    return (personennamen_von(meta)
            | {p.split("/")[-1].strip().lower() for p in als_liste(meta.get("TagsList")) if p not in alte_ki_tl}
            | {h.split("|")[-1].strip().lower() for h in als_liste(meta.get("HierarchicalSubject")) if h not in alte_ki_hs})


def bleibende_eigene_tags(meta, alte_ki):
    """Subject/Keywords, die nach dem Lauf sicher im Bild bleiben: ohne frühere KI-Tags (die werden ersetzt), außer
    sie sind geschützt. Grundlage für 'allgemeine Begriffe weglassen' - sonst fiel z. B. ein neuer KI-Tag 'Fahrzeug'
    wegen eines alten KI-Tags 'Auto' weg, der im selben Schritt gelöscht wurde (beide verloren, Schritt 45)."""
    alte_low = {t.lower() for t in alte_ki["subject"]}
    geschuetzt = geschuetzte_tags(meta, alte_ki["tagslist"])
    return [t for t in als_liste(meta.get("Subject")) + als_liste(meta.get("Keywords"))
            if t.lower() not in alte_low or t.lower() in geschuetzt]


def plane_tags(meta, ki_tags, kontext, schluessel):
    """
    Berechnet die neuen Tag-Listen:
    - Subject/Keywords: bisherige Einträge minus früherer KI-Tags, plus neue KI-Tags.
      Geschützt (nie entfernt) werden Personennamen und alles, was der Nutzer in digiKam vergeben hat.
    - digiKam-TagsList (nur wenn vorhanden): bisherige Pfade minus frühere KI-Pfade, plus neue KI-Pfade.
    """
    alt = hole_alte_ki(kontext, schluessel, meta)
    alte_ki_subject = {t.lower() for t in alt["subject"]}
    alte_ki_tl = set(alt["tagslist"])

    personen = personennamen_von(meta)
    tagslist_alt = als_liste(meta.get("TagsList"))
    eigene_tl = [p for p in tagslist_alt if p not in alte_ki_tl]

    # Lightroom-Hierarchie (Trenner "|"): eigene Einträge = alles außer früheren KI-Pfaden
    hs_alt = als_liste(meta.get("HierarchicalSubject"))
    alte_ki_hs = {als_hs_pfad(p) for p in alte_ki_tl}
    eigene_hs = [h for h in hs_alt if h not in alte_ki_hs]

    geschuetzt = geschuetzte_tags(meta, alte_ki_tl)

    # Basis = XMP-Subject (voller Text) + IPTC-Keywords, die keine gekürzte Fassung eines Subject-Eintrags sind
    subject = als_liste(meta.get("Subject"))
    gekuerzt = {kuerze_bytes(t, IPTC_GRENZEN["Keywords"]).lower() for t in subject}
    keywords = [k for k in als_liste(meta.get("Keywords")) if k.lower() not in gekuerzt]
    basis = vereinige_tags(subject + keywords, [])
    entfernt = [t for t in basis if t.lower() in alte_ki_subject and t.lower() not in geschuetzt]
    basis = [t for t in basis if t not in entfernt]
    basis_low = {t.lower() for t in basis}
    ki_neu = [t for t in vereinige_tags([], ki_tags) if t.lower() not in basis_low and t.lower() not in personen]

    # Lightroom-Hierarchie wird nur gepflegt, wenn sie vorhanden ist UND die TagsList ergänzt wird
    tagslist_neu, ki_tl, hs_neu = None, [], None
    if DIGIKAM_TAGSLIST_ERGAENZEN and tagslist_alt:
        blaetter = {p.split("/")[-1].strip().lower() for p in eigene_tl}
        blaetter |= {h.split("|")[-1].strip().lower() for h in eigene_hs}
        for t in ki_neu:
            if t.lower() in blaetter:
                continue
            pfad_tl = kontext["hierarchie"].get(t.lower()) if DIGIKAM_BESTEHENDE_HIERARCHIE_NUTZEN else None
            if not pfad_tl:
                name = t.replace("/", "-").replace("|", "-")
                pfad_tl = f"{DIGIKAM_KI_ELTERNTAG}/{name}" if DIGIKAM_KI_ELTERNTAG else name
            if pfad_tl not in eigene_tl and pfad_tl not in ki_tl:
                ki_tl.append(pfad_tl)
        tagslist_neu = eigene_tl + ki_tl
        if hs_alt:
            hs_neu = vereinige_liste(eigene_hs, [als_hs_pfad(p) for p in ki_tl])

    # Für Anzeige/CSV nur Tags, die wirklich verschwinden (nicht erneut von der KI vergeben)
    ki_neu_low = {t.lower() for t in ki_neu}
    entfernt_anzeige = [t for t in entfernt if t.lower() not in ki_neu_low]
    if tagslist_neu is not None:
        entfernt_anzeige += [p for p in tagslist_alt if p in alte_ki_tl and p not in ki_tl]
    return {
        "subject": basis + ki_neu,
        "tagslist": tagslist_neu,
        "hierarchicalsubject": hs_neu,
        "ki_subject": ki_neu,
        "ki_tagslist": ki_tl,
        "alt_ki_subject": list(alt["subject"]),   # für das absturzsichere Protokoll
        "alt_ki_tagslist": list(alt["tagslist"]),
        "entfernt": entfernt_anzeige,
    }


def vereinige_liste(*listen):
    """Mehrere Listen zusammenführen, Reihenfolge behalten, Duplikate (exakt) entfernen."""
    return list(dict.fromkeys(x for liste in listen for x in liste))


def ort_tags(ortsdaten, vokabular_map):
    """
    Ortsnamen als Tags. Bewusst OHNE Synonym-Liste (ein Ort "Rad" darf nicht zu "Fahrrad" werden);
    nur Leerraum bereinigen und die Schreibweise an bereits vorhandene Tags angleichen.
    """
    ergebnis = []
    for t in (ortsdaten.get("ort"), ortsdaten.get("bundesland"), ortsdaten.get("land")):
        t = re.sub(r"\s+", " ", str(t or "")).strip()
        if t and len(t) <= 40:
            ergebnis.append(vokabular_map.get(t.lower(), t))
    return list(dict.fromkeys(ergebnis))


def ort_aus_datei(meta):
    """Die Ortsfelder, die in der Datei stehen (XMP bevorzugt, IPTC nur bei Bundesland/Land als Ersatz)."""
    return {
        "ort": text_aus(meta.get("City")),
        "bundesland": text_aus(meta.get("State")) or text_aus(meta.get("Province-State")),
        "land": text_aus(meta.get("Country")) or text_aus(meta.get("Country-PrimaryLocationName")),
    }


def behalte_ort_tags(meta, alte_ki_subject, vokabular_map):
    """
    Die Ortsauflösung hat nichts geliefert: Früher gesetzte Ortstags bleiben erhalten, wenn sie zu den
    Ortsfeldern der Datei passen. Sonst würden sie beim Ersetzen der alten KI-Tags verschwinden.
    """
    alt_low = {t.lower() for t in alte_ki_subject}
    return [t for t in ort_tags(ort_aus_datei(meta), vokabular_map) if t.lower() in alt_low]


def ist_unveraendert(plan, meta, beschreibung, vorhandene_beschr, ortsdaten, et_status):
    """
    True, wenn ein Schreibvorgang nichts ändern würde. Dann bleibt die Datei unangetastet (kein neues
    MetadataDate, kein erneuter OneDrive-Upload). Listen werden als Mengen verglichen (Reihenfolge egal).
    """
    if et_status != "Ja":                                   # Marker fehlt -> muss gesetzt werden
        return False
    if set(plan["subject"]) != set(als_liste(meta.get("Subject"))):
        return False
    if iptc_moeglich(meta.get("SourceFile", "")) and \
            set(iptc_liste(plan["subject"])) != set(als_liste(meta.get("Keywords"))):
        return False
    if plan["tagslist"] is not None and set(plan["tagslist"]) != set(als_liste(meta.get("TagsList"))):
        return False
    if plan.get("hierarchicalsubject") is not None and \
            set(plan["hierarchicalsubject"]) != set(als_liste(meta.get("HierarchicalSubject"))):
        return False
    if not vorhandene_beschr and beschreibung:              # neue Beschreibung würde geschrieben
        return False
    if ortsdaten:
        datei = ort_aus_datei(meta)
        for feld in ("ort", "bundesland", "land"):
            if ortsdaten.get(feld) and text_aus(ortsdaten[feld]) != datei[feld]:
                return False
    return True


def pruefe_exiftool_marker(meta):
    """Nur der eigene Foto_tagger-Marker zählt (MetadataDate setzen auch digiKam, Lightroom & Co.)."""
    history = meta.get("HistorySoftwareAgent")
    if history:
        h = ", ".join(str(x) for x in history) if isinstance(history, list) else str(history)
        if "foto_tagger" in h.lower():
            return "Ja", h
    return "Nein", ""


# ----------------------------------------------------------------------------
# Ort
# ----------------------------------------------------------------------------
def bereinige_ortsname(name):
    """Entfernt Verwaltungs-Vorsilben ('Parroquia San José' -> 'San José'). Nur ganze Wörter am Anfang;
    bleibt danach nichts übrig, bleibt der Name unverändert."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    for vorsilbe in ORTSNAMEN_VORSILBEN_ENTFERNEN or []:
        v = str(vorsilbe).strip()
        if v and name.lower().startswith(v.lower() + " ") and name[len(v):].strip():
            name = name[len(v):].strip()
    return name


def ermittle_ortsdaten(lat, lon):
    global geo_fehler_folge, geo_abgeschaltet
    if lat is None or lon is None or geo_abgeschaltet:
        return None
    key = (round(float(lat), 3), round(float(lon), 3))
    if key in geo_cache:
        return geo_cache[key]

    for versuch in range(3):
        try:
            time.sleep(1.1)  # OSM-Limit: max. 1 Anfrage/Sekunde
            location = geolocator.reverse((lat, lon), language="de", exactly_one=True)
            geo_fehler_folge = 0   # Dienst hat geantwortet
            if not location:
                geo_cache[key] = None
                return None
            adr = location.raw.get("address", {})
            # Gemeinde vor Weiler/Hof: Gemeindename statt Name eines einzelnen Hofs (v15)
            ort = (adr.get("city") or adr.get("town") or adr.get("village")
                   or adr.get("municipality") or adr.get("hamlet") or adr.get("suburb") or "")
            ergebnis = {"ort": bereinige_ortsname(ort), "bundesland": bereinige_ortsname(adr.get("state") or ""),
                        "land": adr.get("country") or ""}
            geo_cache[key] = ergebnis
            return ergebnis
        except Exception as e:
            print(f"   [Hinweis] Ortsauflösung Versuch {versuch + 1}/3 fehlgeschlagen: {e}")
            if any(w in type(e).__name__ for w in ("RateLimit", "Quota", "Insufficient")):
                break   # gesperrt/gedrosselt: Wiederholen verschlimmert es nur
            time.sleep(3)
    geo_fehler_folge += 1
    if GEO_MAX_FEHLER and geo_fehler_folge >= GEO_MAX_FEHLER:
        geo_abgeschaltet = True
        print(f"[Warnung] Nominatim antwortet bei {geo_fehler_folge} Bildern in Folge nicht - "
              f"Ortsauflösung wird für den Rest dieses Laufs abgeschaltet. Vorhandene Ortstags bleiben erhalten.")
    return None


# ----------------------------------------------------------------------------
# KI
# ----------------------------------------------------------------------------
def bild_zu_base64(pfad):
    """Kopie für die KI: dreht nach EXIF, verkleinert (außer MAX_BILDSEITE = 0) und kodiert als JPEG.
    Die Datei auf der Platte wird dabei nicht verändert."""
    with Image.open(pfad) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode != "RGB":
            img = img.convert("RGB")
        if MAX_BILDSEITE and MAX_BILDSEITE > 0:
            img.thumbnail((MAX_BILDSEITE, MAX_BILDSEITE))
        puffer = io.BytesIO()
        img.save(puffer, "JPEG", quality=88)
    return base64.b64encode(puffer.getvalue()).decode("ascii")


class BildFehler(Exception):
    """Die Bilddatei selbst ist nicht lesbar (zählt nicht als KI-Fehler)."""


def entferne_denktext(text):
    """
    Denkmodelle schreiben vor die Antwort einen Denktext, der selbst JSON-Entwürfe enthalten kann.
    Manche Vorlagen setzen das öffnende <think> schon in den Prompt - in der Antwort steht dann nur </think>.
    Daher zählt nur der Text nach dem LETZTEN </think>. Ein <think> ohne Ende = Denken abgebrochen.
    """
    text = text or ""
    if "</think>" in text:
        return text.rsplit("</think>", 1)[1]
    if "<think>" in text:
        raise ValueError("Denkvorgang nicht abgeschlossen (Antwort abgeschnitten?) - "
                         "MAX_ANTWORT_TOKENS oder KI_TIMEOUT erhöhen")
    return text


def tags_als_liste(wert):
    """'tags' kann je nach Modell Liste, Text ("Hund, Wiese") oder fehlerhaft sein - immer eine Liste daraus machen."""
    if wert is None:
        return []
    if isinstance(wert, str):
        return [t for t in re.split(r"[,;\n]", wert)]
    if isinstance(wert, list):
        ergebnis = []
        for t in wert:
            if isinstance(t, (str, int, float)) and not isinstance(t, bool):
                ergebnis.append(str(t))
        return ergebnis
    return []


def parse_ki_antwort(text, vokabular_map):
    """
    Liest das erste gültige JSON-Objekt mit "tags" oder "beschreibung" aus der Antwort. Steht davor Text mit
    geschweiften Klammern (z. B. "Ich antworte im Format {...}:"), wird zur nächsten "{" weitergesucht.
    """
    text = entferne_denktext(text)
    if "{" not in text:
        raise ValueError(f"Kein JSON in Antwort: {text[:120]!r}")
    decoder = json.JSONDecoder()
    daten, letzter_fehler = None, None
    for treffer in re.finditer(r"\{", text):
        try:
            objekt, _ = decoder.raw_decode(text[treffer.start():])   # liest genau EIN JSON-Objekt ab dieser "{"
        except json.JSONDecodeError as e:
            letzter_fehler = e
            continue
        if isinstance(objekt, dict) and ("tags" in objekt or "beschreibung" in objekt):
            daten = objekt
            break
    if daten is None:
        grund = f" ({letzter_fehler})" if letzter_fehler else ""
        raise ValueError(f"Ungültiges JSON in Antwort: {text[:120]!r}{grund}")
    beschreibung = text_aus(daten.get("beschreibung"))
    if beschreibung:
        beschreibung = beschreibung[0].upper() + beschreibung[1:]
    return beschreibung, bereinige_ki_tags(tags_als_liste(daten.get("tags")), vokabular_map)


def baue_prompt(vokabular_liste):
    teile = [
        "Analysiere dieses Bild für die Verschlagwortung einer Fotosammlung. "
        "Antworte ausschließlich als gültiges JSON ohne Markdown. "
        "'beschreibung': ein kurzer, sachlicher deutscher Satz zum sichtbaren Bildinhalt. "
        f"'tags': {TAG_ANZAHL} deutsche Stichwörter (Hauptmotiv, Objekte, Tiere, Umgebung), das Wichtigste zuerst, "
        "je 1-2 Wörter, Substantive und Eigennamen großgeschrieben, keine Verben. "
        "Keine allgemeinen Tags wie 'Bild' oder 'Foto'."
    ]
    regeln = ki_regeln()
    if regeln:
        teile.append(" Regeln: " + " ".join(f"({i}) {r}" for i, r in enumerate(regeln, 1)))
    if HAUPTKATEGORIEN:
        teile.append(
            f" Falls eindeutig passend, nimm 1-2 Oberbegriffe aus dieser Liste: {', '.join(HAUPTKATEGORIEN)}."
        )
    if vokabular_liste:
        teile.append(
            f" Diese Schlagwörter gibt es schon in der Sammlung. Passt einer davon zum Bild, verwende genau diese "
            f"Schreibweise - übernimm aber keinen Begriff, nur weil er in der Liste steht: {', '.join(vokabular_liste)}."
        )
    return "".join(teile)


def aufnahmezeit_text(meta):
    """'16.02.2020, 17:57 Uhr' aus DateTimeOriginal / CreateDate / XMP:DateCreated - sonst ''."""
    for feld in ("DateTimeOriginal", "CreateDate", "DateCreated"):
        m = re.match(r"(\d{4})[:\-](\d{2})[:\-](\d{2})[ T](\d{2}):(\d{2})", str(meta.get(feld) or ""))
        if m and m.group(1) != "0000" and m.group(2) != "00":
            j, mo, t, h, mi = m.groups()
            return f"{t}.{mo}.{j}, {h}:{mi} Uhr"
    return ""


def aufnahmezeit_stunde(meta):
    """Stunde der Aufnahme (0-23) oder None."""
    m = re.search(r", (\d{2}):\d{2} Uhr$", aufnahmezeit_text(meta))
    return int(m.group(1)) if m else None


def pruefe_tageszeit(ki_tags, meta):
    """
    Macht Sonnenauf-/-untergang-Tags mit der Aufnahmezeit stimmig - gilt überall auf der Welt:
    vormittags geht keine Sonne unter, nachmittags keine auf, und zwischen 10 und 15 Uhr gibt es keines von beiden.
    Gibt (neue_tags, hinweis) zurück.
    """
    stunde = aufnahmezeit_stunde(meta)
    if not TAGESZEIT_PRUEFEN or stunde is None:
        return ki_tags, ""
    neu, geaendert = [], []
    for t in ki_tags:
        low = t.lower()
        if low not in ("sonnenaufgang", "sonnenuntergang"):
            neu.append(t)
        elif 10 <= stunde < 15:
            geaendert.append(f"{t} entfernt")
        elif stunde < 12 and low == "sonnenuntergang":
            neu.append("Sonnenaufgang"); geaendert.append("Sonnenuntergang -> Sonnenaufgang")
        elif stunde >= 12 and low == "sonnenaufgang":
            neu.append("Sonnenuntergang"); geaendert.append("Sonnenaufgang -> Sonnenuntergang")
        else:
            neu.append(t)
    if not geaendert:
        return ki_tags, ""
    return vereinige_tags([], neu), f"Tageszeit korrigiert ({stunde} Uhr): " + ", ".join(geaendert)


def kontext_tags(meta, alte_ki_subject):
    """Eigene Sach-Tags des Bildes für die KI: ohne Personen, ohne frühere KI-Tags, ohne Datums-Tags ('Mai 2019')."""
    personen = personennamen_von(meta)
    ki_eltern = (DIGIKAM_KI_ELTERNTAG + "/").lower() if DIGIKAM_KI_ELTERNTAG else None
    for p in als_liste(meta.get("TagsList")):
        teile = [t.strip() for t in str(p).split("/")]
        if ki_eltern and p.lower().startswith(ki_eltern):
            personen.add(teile[-1].lower())          # KI-Zweig der digiKam-Hierarchie auslassen (Personen: personennamen_von)
    alt = {str(t).lower() for t in alte_ki_subject}
    tags = [t for t in extrahiere_vorhandene_tags(meta, nur_sach_tags=True)
            if t.lower() not in personen and t.lower() not in alt and not re.search(r"\b(19|20)\d{2}\b", t)]
    return tags[:MAX_KONTEXT_TAGS] if MAX_KONTEXT_TAGS else tags


def kontext_hinweis(meta, alte_ki_subject):
    """Zusatz am ENDE der Anfrage: vorhandene eigene Tags gelten als richtig, die KI ergänzt nur."""
    if not VORHANDENE_TAGS_ALS_KONTEXT:
        return ""
    tags = kontext_tags(meta, alte_ki_subject)
    if not tags:
        return ""
    return (" Vorhandene Schlagwörter dieses Bildes (vom Besitzer vergeben, gelten als richtig): " + ", ".join(tags)
            + ". Ergänze nur fehlende Begriffe und widersprich ihnen nicht (z. B. keine andere Tierart).")


def aufnahmezeit_hinweis(meta):
    """Zusatz am ENDE der Anfrage (der gleichbleibende Teil davor kann von LM Studio zwischengespeichert werden)."""
    if not AUFNAHMEZEIT_AN_KI:
        return ""
    zeit = aufnahmezeit_text(meta)
    if not zeit:
        return ""
    # Bewusst ohne Beispielsätze - manche Modelle schreiben Formulierungen aus der Anfrage wörtlich ab.
    return (f" Aufnahmezeitpunkt laut Kamera: {zeit} (Ortszeit). Er dient nur dazu, die Tageszeit richtig "
            "einzuordnen. Sonnenaufgang oder Sonnenuntergang nur angeben, wenn die Sonne im Bild zu sehen ist oder "
            "tief am Horizont steht - vormittags nie Sonnenuntergang, nachmittags nie Sonnenaufgang. "
            "Erwähne die Uhrzeit nicht und leite daraus KEINE Jahreszeit ab.")


def analysiere_bild(pfad, modell, prompt_text, vokabular_map):
    try:
        b64 = bild_zu_base64(pfad)
    except Exception as e:
        raise BildFehler(f"{type(e).__name__}: {e}") from e
    nachrichten = [{
        "role": "user",
        "content": [
            {"type": "text", "text": prompt_text},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
        ],
    }]
    parameter = {"model": modell, "messages": nachrichten, "temperature": KI_TEMPERATUR}
    if MAX_ANTWORT_TOKENS:
        parameter["max_tokens"] = MAX_ANTWORT_TOKENS
    try:
        antwort = client.chat.completions.create(response_format=ANTWORT_SCHEMA, **parameter)
    except BadRequestError as e:
        if not schema_nicht_unterstuetzt(e):
            raise                                 # andere Ursache (Modell, Bild, Parameter) sichtbar lassen
        antwort = client.chat.completions.create(**parameter)
    global LETZTES_ANTWORT_MODELL
    LETZTES_ANTWORT_MODELL = str(getattr(antwort, "model", "") or "").strip() or None
    wahl = antwort.choices[0]
    try:
        return parse_ki_antwort(wahl.message.content, vokabular_map)
    except ValueError as e:
        if getattr(wahl, "finish_reason", None) == "length":
            raise ValueError(f"Antwort nach {MAX_ANTWORT_TOKENS} Tokens abgeschnitten - "
                             f"MAX_ANTWORT_TOKENS erhöhen ({e})") from e
        raise


SCHEMA_FEHLER_WOERTER = ("response_format", "json_schema", "schema", "structured output", "grammar")


def schema_nicht_unterstuetzt(fehler):
    """True, wenn ein BadRequest erkennbar am vorgegebenen Antwortformat (JSON-Schema) liegt - nur dann wird ohne
    Schema wiederholt. Andere Ursachen (falsches Modell, kein Bildinput, ungültige Parameter) bleiben sichtbar."""
    teile = [str(fehler), getattr(fehler, "message", None), getattr(fehler, "body", None)]
    text = " ".join(str(t) for t in teile if t).lower()
    return any(w in text for w in SCHEMA_FEHLER_WOERTER)


LETZTES_ANTWORT_MODELL = None            # Modell, das laut LM Studio die letzte Antwort geliefert hat
MODELL_ABWEICHUNG_GEMELDET = set()       # (gewählt, geantwortet) - Warnung nur einmal je Lauf


def ist_embedding_modell(modell_id):
    """Embedding-Modelle (z. B. text-embedding-nomic-embed-text-v1.5) erzeugen nur Zahlenvektoren und können keine
    Bilder beschreiben. LM Studio leitet Anfragen an sie still an ein anderes geladenes Modell weiter."""
    return "embed" in str(modell_id or "").lower()


def modell_liste():
    """Verfügbare Modelle in LM Studio - mit kurzem Timeout (Server aus: sofort Fehler; Server hängt: nach 15 s).
    Embedding-Modelle werden weggelassen (können keine Bilder beschreiben)."""
    return [m.id for m in erstelle_client().with_options(timeout=15, max_retries=1).models.list().data
            if not ist_embedding_modell(m.id)]


def waehle_modell():
    """
    Fragt LM Studio nach den verfügbaren Modellen. MODELL gesetzt: Name muss darunter sein (Groß-/Kleinschreibung
    egal), sonst Abbruch mit Liste. MODELL = None: erstes Modell. Wirft RuntimeError bei jedem Problem.
    """
    if MODELL and ist_embedding_modell(MODELL):
        raise RuntimeError(f"'{MODELL}' ist ein Embedding-Modell und kann keine Bilder beschreiben - LM Studio würde "
                           "die Anfragen still an ein anderes Modell weitergeben. Bitte ein Bild-Modell (Vision) "
                           "wählen, z. B. qwen3-vl-8b-instruct.")
    modelle = modell_liste()
    if not modelle:
        raise RuntimeError("In LM Studio ist kein Modell geladen.")
    if not MODELL:
        if len(modelle) > 1:
            print(f"[Hinweis] Mehrere Modelle verfügbar, verwende das erste: {modelle[0]} "
                  f"(andere: {', '.join(modelle[1:])})")
        return modelle[0]
    for m in modelle:
        if m.lower() == MODELL.lower():
            return m
    raise RuntimeError(f"Modell '{MODELL}' ist in LM Studio nicht verfügbar. "
                       f"Verfügbar: {', '.join(modelle)} -> diesen Namen in MODELL eintragen.")


# ----------------------------------------------------------------------------
# Verarbeitung
# ----------------------------------------------------------------------------
def verarbeite_bild(pfad, meta, modell, prompt_text, kontext, nr, gesamt):
    vokabular_map = kontext["vokabular_map"]
    rel_pfad = os.path.relpath(pfad, BILD_ORDNER)
    schluessel = protokoll_schluessel(pfad)
    vorhandene_tags = extrahiere_vorhandene_tags(meta)
    vorhandene_beschr = text_aus(meta.get("Description") or meta.get("Caption-Abstract"))
    et_status, et_details = pruefe_exiftool_marker(meta)
    lat, lon = meta.get("GPSLatitude"), meta.get("GPSLongitude")
    gps_str = f"{lat}, {lon}" if (lat is not None and lon is not None) else ""
    praefix = f"[{nr}/{gesamt}]"

    zeile = {
        "Zeitpunkt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Bereits_mit_ExifTool_bearbeitet": et_status,
        "ExifTool_Marker_Details": et_details,
        "Ordner": os.path.dirname(rel_pfad) or ".",
        "Dateiname": os.path.basename(pfad),
        "Vorher_Beschreibung": vorhandene_beschr,
        "Vorher_Tags_und_Personen": ", ".join(vorhandene_tags),
        "Neu_Beschreibung": "", "Gesamte_Bereinigte_Tags": "",
        "KI_Tags_neu": "", "KI_Tags_entfernt": "", "digiKam_TagsList_neu": "",
        "GPS_Koordinaten": gps_str,
        "Ermittelter_Ort": "", "Ermitteltes_Bundesland": "", "Ermitteltes_Land": "",
        "Vollstaendiger_Pfad": pfad, "Hinweis": "",
        "Modell": modell or "", "KI_Antwort_Tags": "",
    }

    def fertig(status, ortsdaten=None, **extra):
        zeile["Status"] = status
        if ortsdaten:
            zeile["Ermittelter_Ort"] = ortsdaten["ort"]
            zeile["Ermitteltes_Bundesland"] = ortsdaten["bundesland"]
            zeile["Ermitteltes_Land"] = ortsdaten["land"]
        zeile.update(extra)
        return zeile

    hat_inhalt = hat_sach_tags_oder_beschreibung(meta)   # Gesichter/Personen allein zählen nicht

    if NUR_ANALYSIEREN:
        status = "Vorhanden (Analyse)" if hat_inhalt else "Leer (Analyse)"
        print(f"{praefix} [{status} | ExifTool: {et_status}] {rel_pfad}")
        return fertig(status)

    if EXIFTOOL_MARKER_UEBERSPRINGEN and et_status == "Ja":
        print(f"{praefix} [Übersprungen (Marker)] {rel_pfad}")
        return fertig("Übersprungen (ExifTool-Marker vorhanden)")

    if BEREITS_GETAGGTE_UEBERSPRINGEN and hat_inhalt:
        print(f"{praefix} [Übersprungen (bereits getaggt / digiKam)] {rel_pfad}")
        return fertig("Übersprungen (bereits getaggt / digiKam)")

    if GLEICHES_MODELL_UEBERSPRINGEN and not NUR_VERGLEICHEN and modell:
        eintrag = kontext["protokoll"].get(schluessel)
        if isinstance(eintrag, dict) and eintrag.get("status") == "done" and \
                str(eintrag.get("modell") or "").lower() == str(modell).lower():
            print(f"{praefix} [Übersprungen (gleiches Modell)] {rel_pfad}")
            return fertig("Übersprungen (schon mit diesem Modell getaggt)")

    global LETZTES_ANTWORT_MODELL
    LETZTES_ANTWORT_MODELL = None
    try:
        zusatz = aufnahmezeit_hinweis(meta) + kontext_hinweis(meta, hole_alte_ki(kontext, schluessel, meta)["subject"])
        beschreibung, ki_tags = analysiere_bild(pfad, modell, prompt_text + zusatz, vokabular_map)
    except BildFehler as e:
        print(f"{praefix} [Bild nicht lesbar] {rel_pfad}: {e}")
        return fertig(f"Fehler Bild: {e}")
    except Exception as e:
        print(f"{praefix} [Fehler bei KI-Analyse] {rel_pfad}: {e}")
        return fertig(f"Fehler KI: {e}")

    # Ins Protokoll und in die CSV kommt das Modell, das laut LM Studio TATSÄCHLICH geantwortet hat - LM Studio
    # leitet Anfragen an ein nicht passendes Modell (z. B. Embedding) still an ein anderes geladenes weiter.
    geantwortet = LETZTES_ANTWORT_MODELL
    if geantwortet and modell and geantwortet.lower() != str(modell).lower():
        zeile["Hinweis"] = f"Geantwortet hat {geantwortet} (gewählt: {modell})"
        if (modell, geantwortet) not in MODELL_ABWEICHUNG_GEMELDET:
            MODELL_ABWEICHUNG_GEMELDET.add((modell, geantwortet))
            print(f"[Warnung] Gewählt ist '{modell}', LM Studio hat aber mit '{geantwortet}' geantwortet - "
                  f"Protokoll und CSV vermerken '{geantwortet}'.")
        modell = geantwortet
        zeile["Modell"] = geantwortet

    angeglichen = list(dict.fromkeys(LETZTE_ANGLEICHUNGEN))     # aus bereinige_ki_tags dieses Bildes
    ki_tags, zeit_hinweis = pruefe_tageszeit(ki_tags, meta)
    if zeit_hinweis:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], zeit_hinweis) if h)
    if angeglichen:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "An Bestand angeglichen: " + ", ".join(angeglichen)) if h)

    # Zu wenige brauchbare Tags = unbrauchbare Antwort: NICHTS schreiben (sonst würden frühere KI-Tags gelöscht)
    if KI_MAX_TAGS and len(ki_tags) > KI_MAX_TAGS:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"],
                                     f"{len(ki_tags) - KI_MAX_TAGS} weitere KI-Tags abgeschnitten (KI_MAX_TAGS)") if h)
        ki_tags = ki_tags[:KI_MAX_TAGS]
    zeile["KI_Antwort_Tags"] = ", ".join(ki_tags)
    if not ki_tags:
        # Gar nichts Brauchbares: das Modell arbeitet nicht richtig -> zählt für den Abbruch nach KI_MAX_FEHLER_FOLGE
        print(f"{praefix} [Fehler bei KI-Analyse] {rel_pfad}: keine brauchbaren Tags - Bild bleibt unverändert")
        return fertig("Fehler KI: keine brauchbaren Tags", Neu_Beschreibung=beschreibung)
    if len(ki_tags) < KI_MIN_TAGS:
        # Wenige, aber vorhandene Tags: oft ein schlichtes Motiv oder Dokument - Bild bleibt unverändert, Lauf geht weiter
        print(f"{praefix} [Übersprungen (zu wenige KI-Tags)] {rel_pfad}: {len(ki_tags)} von mindestens "
              f"{KI_MIN_TAGS} ({', '.join(ki_tags)}) - Bild bleibt unverändert")
        return fertig(f"Übersprungen (zu wenige KI-Tags: {len(ki_tags)}, mindestens {KI_MIN_TAGS})",
                      Neu_Beschreibung=beschreibung)

    # Allgemeine Begriffe weglassen, wenn ein genauerer schon da ist ("Fahrzeug" neben "Lkw") - vor den Ortstags
    # Verglichen wird nur mit Tags, die bleiben - nicht mit alten KI-Tags, die gleich ersetzt werden
    eigene_sach_tags = bleibende_eigene_tags(meta, hole_alte_ki(kontext, schluessel, meta))
    ki_tags, weggelassen = entferne_oberbegriffe(ki_tags, eigene_sach_tags)
    if weggelassen:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"],
                                     "Allgemeine Begriffe weggelassen: " + ", ".join(weggelassen)) if h)

    # Ort erst nach erfolgreicher KI-Antwort abfragen (keine Anfragen für Bilder, die ohnehin scheitern)
    ortsdaten = ermittle_ortsdaten(lat, lon) if (GPS_ZU_ORT_AUFLOESEN and gps_str) else None

    if ortsdaten:
        ki_tags += ort_tags(ortsdaten, vokabular_map)
    else:
        # Keine (neuen) Ortsdaten: früher gesetzte Ortstags nicht mit den alten KI-Tags wegwerfen
        behalten = behalte_ort_tags(meta, hole_alte_ki(kontext, schluessel, meta)["subject"], vokabular_map)
        ki_tags += behalten
        ort_hinweis = ""
        if GPS_ZU_ORT_AUFLOESEN and gps_str:
            ort_hinweis = "Ortsauflösung ohne Ergebnis" + (" - vorhandene Ortstags beibehalten" if behalten else "")
        elif behalten:
            ort_hinweis = "Ortsauflösung aus - vorhandene Ortstags beibehalten"
        if ort_hinweis:
            zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], ort_hinweis) if h)

    plan = plane_tags(meta, ki_tags, kontext, schluessel)
    vorher_subject, vorher_tagslist = protokoll_listen(kontext["protokoll"].get(schluessel))

    # Beschreibung: eine eigene bleibt immer. Eine vom Foto-Tagger geschriebene (seitdem unverändert) wird ersetzt,
    # wenn KI_BESCHREIBUNG_ERSETZEN an ist - "vorhanden" gilt dann für das Schreiben als leer.
    ki_beschr_alt = vorhandene_beschr and any(_beschr_norm(b) == _beschr_norm(vorhandene_beschr)
                                              for b in bekannte_ki_beschreibungen(kontext, schluessel))
    beschr_ersetzen = beschreibung_ersetzbar(vorhandene_beschr, beschreibung, kontext, schluessel)
    vorhanden_fuer_schreiben = "" if beschr_ersetzen else vorhandene_beschr
    schreibt_beschr = bool(beschreibung and not vorhanden_fuer_schreiben)
    beschr_danach = [beschreibung] if schreibt_beschr else ([vorhandene_beschr] if ki_beschr_alt else [])
    if beschr_ersetzen:
        zeile["Hinweis"] = "; ".join(h for h in (zeile["Hinweis"], "KI-Beschreibung ersetzt") if h)

    tags_anzeige = ", ".join(plan["subject"])

    # Vergleichsmodus: zeigen, was geschrieben WÜRDE - Bild, Protokoll und Sicherung bleiben unberührt
    if NUR_VERGLEICHEN:
        print(f"{praefix} [Vergleich] {rel_pfad} -> {beschreibung} [{zeile['KI_Antwort_Tags']}]")
        return fertig(
            "Vergleich", ortsdaten,
            Neu_Beschreibung=beschreibung,
            Gesamte_Bereinigte_Tags=tags_anzeige,
            KI_Tags_neu=", ".join(plan["ki_subject"]),
            KI_Tags_entfernt=", ".join(plan["entfernt"]),
            digiKam_TagsList_neu=", ".join(plan["ki_tagslist"]),
        )

    # Nichts zu ändern? Dann Datei nicht anfassen (kein MetadataDate, kein OneDrive-Upload).
    if UNVERAENDERTE_NICHT_SCHREIBEN and ist_unveraendert(plan, meta, beschreibung, vorhanden_fuer_schreiben,
                                                          ortsdaten, et_status):
        try:
            merke_ki_eintrag(kontext, schluessel, endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan,
                                                                       beschr_danach, modell))
        except OSError as e:   # unkritisch: die Datei bleibt ja unverändert, das alte Protokoll stimmt weiter
            print(f"{praefix} [Warnung] Protokoll nicht aktualisiert ({e})")
        print(f"{praefix} [Unverändert] {rel_pfad}")
        return fertig(
            "Unverändert", ortsdaten,
            Gesamte_Bereinigte_Tags=tags_anzeige,
            KI_Tags_neu=", ".join(plan["ki_subject"]),
        )

    # Absturzsicher: VOR dem Schreiben alles merken, was jetzt als KI-Tag in die Datei kommen KÖNNTE
    # (bisherige KI-Tags + neue). Bricht der Lauf mitten im Schreiben ab, werden beim nächsten Lauf beide
    # entfernt statt als "eigene" Tags zu kleben. Tags, die gar nicht in der Datei stehen, schaden nicht.
    if LAUF is not None:
        # Stand VOR diesem Lauf sichern - samt KI-Protokoll-Eintrag, damit "Lauf rückgängig" beides zurückholt
        try:
            sichere_fuer_lauf(pfad, kontext["protokoll"].get(schluessel), kontext["protokoll_pfad"], schluessel)
        except Exception as e:
            print(f"{praefix} [Fehler Sicherung] {rel_pfad}: {e} - Bild wird nicht geschrieben")
            return fertig(f"Fehler Sicherung: {e}", ortsdaten)

    pending = {
        "subject": vereinige_liste(vorher_subject, plan["alt_ki_subject"], plan["ki_subject"]),
        "tagslist": vereinige_liste(vorher_tagslist, plan["alt_ki_tagslist"], plan["ki_tagslist"]),
        "zeit": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "pending",
    }
    # Beide Fassungen merken (alte KI-Beschreibung + neue): Bricht der Lauf beim Schreiben ab, ist die Beschreibung
    # im Bild weiterhin als "vom Foto-Tagger" erkennbar - egal, welche von beiden drinsteht.
    pending_beschr = ([vorhandene_beschr] if ki_beschr_alt else []) + ([beschreibung] if schreibt_beschr else [])
    if pending_beschr:
        pending["beschreibungen"] = list(dict.fromkeys(pending_beschr))
    try:
        merke_ki_eintrag(kontext, schluessel, pending)
    except OSError as e:
        # Ohne gesichertes Journal gibt es keine Absturzsicherung -> dieses Bild NICHT schreiben, Lauf geht weiter.
        if LAUF is not None:
            verwirf_lauf_sicherung(pfad)
        print(f"{praefix} [Fehler Protokoll] {rel_pfad}: {e} - Bild wird nicht geschrieben")
        return fertig(f"Fehler Protokoll: {e}", ortsdaten)

    try:
        schreibe_metadaten(pfad, beschreibung, plan, vorhanden_fuer_schreiben, ortsdaten,
                           marker_vorhanden=(et_status == "Ja"))
    except Exception as e:
        # Der pending-Eintrag bleibt absichtlich stehen (Obermenge, ungefährlich).
        # Die Lauf-Sicherung bleibt ebenfalls (Schritt 29): Nach einem Schreibfehler - vor allem nach einem
        # abgebrochenen ExifTool - ist nicht sicher, dass das Bild unverändert ist. "Lauf rückgängig" holt dann
        # den Stand vorher zurück; war das Bild doch unverändert, wird nur dieselbe Datei zurückkopiert.
        print(f"{praefix} [Fehler beim Schreiben] {rel_pfad}: {e}")
        return fertig(f"Fehler Schreiben: {e}", ortsdaten)

    fertig_eintrag = endgueltiger_eintrag(vorher_subject, vorher_tagslist, plan, beschr_danach, modell)
    try:
        merke_ki_eintrag(kontext, schluessel, fertig_eintrag)
    except OSError as e:
        # Der pending-Eintrag deckt den Zustand weiterhin ab; im Speicher gilt der endgültige Stand.
        kontext["protokoll"][schluessel] = fertig_eintrag
        print(f"{praefix} [Warnung] Abschluss-Eintrag nicht ins Journal geschrieben ({e}) - pending-Eintrag bleibt gültig")

    ort_info = f" | Ort: {ortsdaten['ort']}, {ortsdaten['land']}" if ortsdaten and ortsdaten["ort"] else ""
    entfernt_info = f" (ersetzt: {', '.join(plan['entfernt'])})" if plan["entfernt"] else ""
    print(f"{praefix} [Fertig] {rel_pfad} -> {beschreibung} [{tags_anzeige}]{entfernt_info}{ort_info}")
    return fertig(
        "Aktualisiert", ortsdaten,
        ExifTool_Marker_Details=et_details or f"Neu gesetzt: {MARKER}",
        Neu_Beschreibung=beschreibung if schreibt_beschr else "(unverändert)",
        Gesamte_Bereinigte_Tags=tags_anzeige,
        KI_Tags_neu=", ".join(plan["ki_subject"]),
        KI_Tags_entfernt=", ".join(plan["entfernt"]),
        digiKam_TagsList_neu=", ".join(plan["ki_tagslist"]),
    )


def speichere_csv_bericht(zeilen, ordner):
    if not zeilen:
        return
    art = "Vergleich" if NUR_VERGLEICHEN and not NUR_ANALYSIEREN else "Auswertung"
    zusatz = ""
    if art == "Vergleich" and VERGLEICH_NAME:
        zusatz = "_" + re.sub(r'[\\/:*?"<>|\s]+', "_", VERGLEICH_NAME).strip("_")[:40]
    pfad = os.path.join(ordner, f"Tagging_{art}_{datetime.now():%Y-%m-%d_%H-%M-%S}{zusatz}.csv")
    with open(pfad, mode="w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SPALTEN, delimiter=";")
        writer.writeheader()
        writer.writerows(zeilen)
    print("-" * 70)
    print(f"CSV-Auswertung gespeichert unter: {pfad}")


def aktualisiere_vergleich(zeilen, ordner, modell):
    """
    Führt die Vergleichsübersicht: eine Zeile pro Bild, je Modell zwei Spalten (Tags, Beschreibung).
    Ein neuer Lauf mit demselben Modell ersetzt dessen Spalten, andere Modelle bleiben stehen.
    Ist die Datei gesperrt (z. B. in einer Tabellenkalkulation geöffnet), wird eine Kopie mit Zeitstempel geschrieben.
    """
    pfad = os.path.join(ordner, VERGLEICH_DATEI)
    feste = ["Datei", "Vorher_Tags_und_Personen", "Ort"]
    name = f"{modell} ({VERGLEICH_NAME})" if VERGLEICH_NAME else modell
    spalte_tags, spalte_beschr = f"{name} | Tags", f"{name} | Beschreibung"
    zeilen_alt, spalten = {}, list(feste)
    if os.path.exists(pfad):
        try:
            with open(pfad, encoding="utf-8-sig", newline="") as f:
                leser = csv.DictReader(f, delimiter=";")
                spalten = list(leser.fieldnames or feste)
                for z in leser:
                    if z.get("Datei"):
                        zeilen_alt[z["Datei"]] = z
        except Exception as e:
            print(f"[Hinweis] Vergleichsübersicht nicht lesbar ({e}) - wird neu angelegt.")
            zeilen_alt, spalten = {}, list(feste)
    for s in (spalte_tags, spalte_beschr):
        if s not in spalten:
            spalten.append(s)
    for z in zeilen:
        if not z.get("Dateiname"):
            continue
        datei = os.path.join(z.get("Ordner") or ".", z["Dateiname"]) if z.get("Ordner") not in (None, "", ".") \
            else z["Dateiname"]
        eintrag = zeilen_alt.setdefault(datei, {"Datei": datei})
        eintrag["Vorher_Tags_und_Personen"] = z.get("Vorher_Tags_und_Personen", "")
        ort = ", ".join(x for x in (z.get("Ermittelter_Ort"), z.get("Ermitteltes_Land")) if x)
        if ort:
            eintrag["Ort"] = ort
        if z.get("Status") == "Vergleich":
            eintrag[spalte_tags] = z.get("KI_Antwort_Tags", "")
            eintrag[spalte_beschr] = z.get("Neu_Beschreibung", "")
        elif str(z.get("Status", "")).startswith(("Fehler", "Übersprungen")):
            eintrag[spalte_tags] = f"({z['Status'][:80]})"
            eintrag[spalte_beschr] = ""
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        schreiber = csv.DictWriter(f, fieldnames=spalten, delimiter=";", extrasaction="ignore")
        schreiber.writeheader()
        for datei in sorted(zeilen_alt):
            schreiber.writerow(zeilen_alt[datei])
    try:
        os.replace(tmp, pfad)
        print(f"Vergleichsübersicht aktualisiert: {pfad}")
    except OSError:
        ersatz = pfad.replace(".csv", f"_{datetime.now():%Y-%m-%d_%H-%M-%S}.csv")
        os.replace(tmp, ersatz)
        print(f"[Hinweis] {VERGLEICH_DATEI} ist gesperrt (in einem anderen Programm geöffnet?) - gespeichert als {ersatz}")


def liegt_in(innen, aussen):
    """True, wenn Ordner innen gleich aussen ist oder darin liegt."""
    i = os.path.normcase(os.path.abspath(innen))
    a = os.path.normcase(os.path.abspath(aussen)).rstrip("\\/")
    return i == a or i.startswith(a + os.sep)


class SperreNichtMoeglich(Exception):
    """Die Sperrdatei ließ sich nicht anlegen - der Lauf geht ohne Doppelstart-Schutz weiter."""


class LaufSperre:
    """Verhindert zwei gleichzeitige Läufe auf diesem PC. Die Sperre endet automatisch, wenn das Programm endet
    (auch bei Absturz) - es bleibt keine 'hängende' Sperre zurück."""

    def __init__(self, pfad):
        self.pfad, self.datei = pfad, None

    def erwerben(self):
        try:
            self.datei = open(self.pfad, "a+")
        except OSError as e:   # Sperrdatei nicht anlegbar (Rechte, Temp-Ordner) - das heißt NICHT "läuft bereits"
            self.datei = None
            raise SperreNichtMoeglich(str(e)) from e
        try:
            if os.name == "nt":
                import msvcrt
                self.datei.seek(0)
                msvcrt.locking(self.datei.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.datei.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.datei.close()
            self.datei = None
            raise RuntimeError("Foto_tagger läuft auf diesem PC bereits. Bitte warten, bis der andere Lauf fertig ist.")

    def freigeben(self):
        if not self.datei:
            return
        try:
            if os.name == "nt":
                import msvcrt
                self.datei.seek(0)
                msvcrt.locking(self.datei.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.datei.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        self.datei.close()
        self.datei = None


def schreibt_dateien():
    """False im Analyse- und Vergleichsmodus: dann werden weder Bilder noch Protokoll verändert."""
    return not NUR_ANALYSIEREN and not NUR_VERGLEICHEN


def main():
    """Ein Lauf: Einstellungen frisch übernehmen, Grundprüfungen, Sperre gegen Doppelstart, dann der eigentliche Lauf."""
    global client, geo_fehler_folge, geo_abgeschaltet, ABBRUCH_ANGEFORDERT
    ABBRUCH_ANGEFORDERT = False                     # ein Stopp aus einem früheren Lauf gilt nicht für diesen
    client = erstelle_client()                      # immer mit den aktuellen Einstellungen (URL, Timeout)
    geo_fehler_folge, geo_abgeschaltet = 0, False   # Ortsauflösung startet jeden Lauf frisch

    if NUR_ANALYSIEREN and NUR_VERGLEICHEN:
        print("[Hinweis] NUR_ANALYSIEREN und NUR_VERGLEICHEN sind beide an - es wird nur analysiert (ohne KI).")
    if schreibt_dateien() and SICHERUNG_ERSTELLEN and SICHERUNG_ORDNER and \
            (liegt_in(SICHERUNG_ORDNER, BILD_ORDNER) or liegt_in(BILD_ORDNER, SICHERUNG_ORDNER)):
        print(f"[Abbruch] Sicherungsordner und Bilderordner überschneiden sich:\n"
              f"          Sicherung: {SICHERUNG_ORDNER}\n          Bilder:    {BILD_ORDNER}\n"
              f"          Die Sicherungen würden selbst getaggt. SICHERUNG_ORDNER außerhalb wählen.")
        return
    sperre = None
    if schreibt_dateien():
        sperre = LaufSperre(SPERR_DATEI)
        try:
            sperre.erwerben()
        except SperreNichtMoeglich as e:
            # Schritt 43: Ohne Sperre könnten zwei Läufe gleichzeitig dieselben Fotos, Sicherungen und das
            # KI-Protokoll schreiben - das ist gefährlicher als ein abgebrochener Lauf. Analysieren und
            # Vergleichsmodus (schreiben keine Fotos) brauchen keine Sperre und laufen weiter.
            print(f"[Abbruch] Doppelstart-Schutz konnte nicht eingerichtet werden ({e}).\n"
                  f"          Ohne ihn wird nichts geschrieben. Bitte den Temp-Ordner bzw. die Berechtigungen prüfen\n"
                  f"          (Sperrdatei: {SPERR_DATEI}).")
            return
        except RuntimeError as e:
            print(f"[Abbruch] {e}")
            return
    try:
        _lauf()
    finally:
        if sperre:
            sperre.freigeben()


def _lauf():
    print(f"Scanne Ordner inkl. Unterordner: {BILD_ORDNER} ...")
    try:
        alle_meta = lese_alle_metadaten(BILD_ORDNER)
    except RuntimeError as e:
        print(f"[Abbruch] {e}\n          ExifTool-Installation prüfen (Test: exiftool -ver).")
        return
    gesamt = len(alle_meta)
    if not gesamt:
        print(f"Keine Bilder ({', '.join(ENDUNGEN)}) gefunden in {BILD_ORDNER} - stimmt der Ordner?")
        return

    protokoll_pfad = os.path.join(BILD_ORDNER, KI_PROTOKOLL_DATEI)
    try:
        protokoll = lade_ki_protokoll(protokoll_pfad)
    except Exception as e:
        print(f"KI-Protokoll {protokoll_pfad} ist beschädigt ({e}). Abbruch, damit nichts doppelt getaggt wird.")
        return
    if os.path.exists(journal_pfad(protokoll_pfad)) and schreibt_dateien():
        print("Journal eines früheren (evtl. abgebrochenen) Laufs gefunden - wird ins Protokoll übernommen.")
        kompaktiere_ki_protokoll(protokoll, protokoll_pfad)
    weitere = lade_weitere_protokolle(protokoll, protokoll_pfad) if KI_TAGS_ERSETZEN else 0
    if weitere:
        print(f"KI-Protokolle aus Unter-/Elternordnern (frühere Läufe mit anderem Ordner): {weitere} Einträge übernommen.")
    alt_csv = rekonstruiere_alte_ki_tags(BILD_ORDNER) if (ALTE_CSV_AUSWERTEN and KI_TAGS_ERSETZEN) else {}

    global BESTAND
    try:
        b_syn, b_unerw, b_info = lade_bibliotheken()
        if b_info["dateien"]:
            print(f"Bibliotheken: {len(b_info['dateien'])} Datei(en), {len(b_syn)} Synonyme, "
                  f"{len(b_unerw)} unerwünschte Wörter (+ eigene: {len(TAG_SYNONYME)} / {len(UNERWUENSCHTE_TAGS)}), "
                  f"{len(b_info['regeln'])} KI-Regeln (+ eigene: {len(PROMPT_REGELN)})")
    except OSError as e:
        lade_bibliotheken("")                         # eingebaute Listen
        print(f"[Hinweis] Bibliotheken nicht lesbar ({e}) - es gelten die eingebauten Listen.")
    if GPS_ZU_ORT_AUFLOESEN and not NUR_ANALYSIEREN:
        print(f"Ortsauflösung an - {OSM_QUELLENANGABE}")

    marker = sum(1 for m in alle_meta.values() if pruefe_exiftool_marker(m)[0] == "Ja")
    getaggt = sum(1 for m in alle_meta.values() if hat_sach_tags_oder_beschreibung(m))
    vokabular_liste = sammle_vokabular_aus_bestand(alle_meta)

    # Nachschlage-Map für exakte Schreibweise aus Hauptkategorien + bestehendem Bestand
    vokabular_map = {t.lower(): t for t in HAUPTKATEGORIEN}
    for t in vokabular_liste:
        vokabular_map.setdefault(t.lower(), t)

    kontext = {
        "vokabular_map": vokabular_map,
        "hierarchie": sammle_hierarchie(alle_meta),
        "protokoll": protokoll,
        "protokoll_pfad": protokoll_pfad,
        "alt_csv": alt_csv,
        "alt_csv_beschr": (rekonstruiere_alte_ki_beschreibungen(BILD_ORDNER)
                           if (ALTE_CSV_AUSWERTEN and KI_BESCHREIBUNG_ERSETZEN) else {}),
    }
    BESTAND = sammle_bestand(alle_meta, kontext) if BESTAND_ANGLEICHEN else {}

    print(f"Bestandsaufnahme: {gesamt} Bilder | Bereits getaggt (inkl. digiKam): {getaggt} | "
          f"Foto_tagger-Marker: {marker} | Offen: {gesamt - getaggt}")
    if vokabular_liste:
        print(f"Vokabular-Vorlage aus digiKam-Bestand: {len(vokabular_liste)} Begriffe übernommen.")
    if KI_TAGS_ERSETZEN:
        ohne_info = sum(1 for p, m in alle_meta.items()
                        if pruefe_exiftool_marker(m)[0] == "Ja"
                        and protokoll_schluessel(p) not in protokoll and protokoll_schluessel(p) not in alt_csv)
        nur_csv = sum(1 for k in alt_csv if k not in protokoll)
        print(f"Gemerkte KI-Tags: {len(protokoll)} Bilder (Protokoll) + {nur_csv} (aus alten CSVs rekonstruiert).")
        if ohne_info:
            print(f"[Hinweis] {ohne_info} Bilder mit Marker ohne bekannte KI-Tags – dort werden alte "
                  f"KI-Tags behalten und neue nur ergänzt.")
    if NUR_VERGLEICHEN and not NUR_ANALYSIEREN:
        print("VERGLEICHSMODUS: Die KI analysiert, Ergebnisse nur in CSV und Vergleichsübersicht - "
              "Bilder bleiben unverändert." + (f" Bezeichnung: {VERGLEICH_NAME}" if VERGLEICH_NAME else ""))
        if BEREITS_GETAGGTE_UEBERSPRINGEN or EXIFTOOL_MARKER_UEBERSPRINGEN:
            print("[Hinweis] Im Vergleichsmodus sind Überspringen-Schalter aktiv - bereits getaggte bzw. markierte "
                  "Bilder fehlen im Vergleich. Für einen vollständigen Vergleich beide auf False setzen.")
    elif SICHERUNG_ERSTELLEN and schreibt_dateien():
        if SICHERUNG_ORDNER:
            print(f"Sicherung aktiv: Der Stand vor diesem Lauf wird nach {os.path.join(SICHERUNG_ORDNER, LAEUFE_ORDNER)} "
                  f"kopiert - der Lauf lässt sich danach komplett zurücknehmen (Reiter 'Sicherungen verwalten').")
        else:
            print("Sicherung aktiv: Originale werden als *_original neben den Bildern abgelegt.")
    if not NUR_ANALYSIEREN and not (MAX_BILDSEITE and MAX_BILDSEITE > 0):
        print("[Hinweis] MAX_BILDSEITE = 0: Die Bilder gehen in Originalgröße an die KI. Das braucht sehr viel "
              "Context Length in LM Studio und Grafikspeicher - bei Fehlern wie 'context length' oder Abbrüchen "
              "MAX_BILDSEITE wieder auf z. B. 1536 oder 2048 setzen.")
    print("-" * 70)

    modell = None
    prompt_text = baue_prompt(vokabular_liste)
    if not NUR_ANALYSIEREN:
        try:
            modell = waehle_modell()
            MODELL_ABWEICHUNG_GEMELDET.clear()
            print(f"Modell: {modell}")
        except RuntimeError as e:
            print(f"[Abbruch] {e}")
            return
        except Exception as e:
            print(f"[Abbruch] LM Studio nicht erreichbar ({LM_STUDIO_URL}): {e}\n"
                  f"          Server in LM Studio starten (Developer -> Status: Running) und Modell laden.")
            return

    zeilen = []
    bearbeitet = 0
    unerwartet_in_folge = 0
    ki_fehler_folge = 0
    starte_lauf_sicherung(modell)
    try:
        for nr, (pfad, meta) in enumerate(sorted(alle_meta.items()), 1):
            if ABBRUCH_ANGEFORDERT:
                print("Abbruch angefordert - Lauf wird beendet, bisheriger Stand wird gespeichert.")
                break
            try:
                zeile = verarbeite_bild(pfad, meta, modell, prompt_text, kontext, nr, gesamt)
                unerwartet_in_folge = 0
            except Exception as e:   # unerwarteter Fehler bei EINEM Bild beendet nicht den ganzen Lauf
                unerwartet_in_folge += 1
                print(f"[{nr}/{gesamt}] [Unerwarteter Fehler] {os.path.relpath(pfad, BILD_ORDNER)}: "
                      f"{type(e).__name__}: {e}")
                zeile = {k: "" for k in SPALTEN}
                zeile.update({
                    "Zeitpunkt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Status": f"Fehler unerwartet: {type(e).__name__}: {e}",
                    "Ordner": os.path.dirname(os.path.relpath(pfad, BILD_ORDNER)) or ".",
                    "Dateiname": os.path.basename(pfad),
                    "Vollstaendiger_Pfad": pfad,
                })
                zeilen.append(zeile)
                if unerwartet_in_folge >= 10:
                    print("10 unerwartete Fehler in Folge - Lauf wird beendet.")
                    break
                continue
            zeilen.append(zeile)
            status = zeile["Status"]
            if status.startswith("Fehler KI"):
                ki_fehler_folge += 1
                if KI_MAX_FEHLER_FOLGE and ki_fehler_folge >= KI_MAX_FEHLER_FOLGE:
                    print(f"[Abbruch] {ki_fehler_folge} KI-Fehler in Folge - LM Studio/Modell prüfen "
                          f"(letzter Fehler: {status}).")
                    break
            elif not status.startswith(("Übersprungen", "Fehler Bild", "Vorhanden", "Leer")):
                ki_fehler_folge = 0   # die KI hat geantwortet
            if status in ("Aktualisiert", "Vergleich"):
                bearbeitet += 1
                if PROBELAUF_ANZAHL and bearbeitet >= PROBELAUF_ANZAHL:
                    print(f"Probelauf beendet nach {bearbeitet} Bildern.")
                    break
    except KeyboardInterrupt:
        print("\nAbgebrochen - bisheriger Stand wird gespeichert.")
    finally:
        if LAUF is not None and LAUF["angelegt"]:
            print(f"Lauf-Sicherung: {LAUF['anzahl']} Bild(er) in {LAUF['ordner']}")
        beende_lauf_sicherung()
        BESTAND = {}                                   # gilt nur für diesen Lauf
        if schreibt_dateien() and (bearbeitet or os.path.exists(journal_pfad(protokoll_pfad))):
            try:
                kompaktiere_ki_protokoll(kontext["protokoll"], protokoll_pfad)
            except Exception as e:
                print(f"[Hinweis] Protokoll konnte nicht zusammengeführt werden ({e}). "
                      f"Das Journal bleibt erhalten und wird beim nächsten Start übernommen.")
        if zeilen:
            status_zaehler = Counter(z["Status"].split(":")[0].split(" (")[0] for z in zeilen)
            print("Ergebnis: " + ", ".join(f"{k}: {v}" for k, v in status_zaehler.most_common()))
        if CSV_EXPORTIEREN:
            speichere_csv_bericht(zeilen, BILD_ORDNER)
        if NUR_VERGLEICHEN and not NUR_ANALYSIEREN and zeilen and modell:
            try:
                aktualisiere_vergleich(zeilen, BILD_ORDNER, modell)
            except Exception as e:
                print(f"[Hinweis] Vergleichsübersicht konnte nicht geschrieben werden ({e}). "
                      f"Die Ergebnisse stehen in der CSV dieses Laufs.")


# ----------------------------------------------------------------------------
# Start: Ordner und Modell wählen (Parameter > Abfrage > Einstellungen oben)
# ----------------------------------------------------------------------------
LETZTE_WAHL_DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Foto_tagger_letzte_Wahl.json")


def lade_letzte_wahl():
    try:
        with open(LETZTE_WAHL_DATEI, encoding="utf-8") as f:
            daten = json.load(f)
        return daten if isinstance(daten, dict) else {}
    except Exception:
        return {}


def speichere_letzte_wahl(ordner, modell):
    try:
        with open(LETZTE_WAHL_DATEI, "w", encoding="utf-8") as f:
            json.dump({"ordner": ordner, "modell": modell}, f, ensure_ascii=False, indent=1)
    except OSError:
        pass   # unwichtig: nur ein Vorschlag für den nächsten Start


def frage(text):
    try:
        return input(text).strip()
    except EOFError:
        return ""


def bereinige_pfad(text):
    """Pfad aus Eingabe/Parameter: Leerraum und Anführungszeichen weg (beim Hineinziehen ins Fenster), ~ auflösen."""
    text = str(text or "").strip().strip('"').strip("'").strip()
    return os.path.abspath(os.path.expanduser(text)) if text else ""


def frage_ordner(vorschlag):
    while True:
        eingabe = frage(f"Bilderordner (Enter = {vorschlag}): ")
        pfad = bereinige_pfad(eingabe) if eingabe else vorschlag
        if pfad and os.path.isdir(pfad):
            return pfad
        print(f"   Ordner nicht gefunden: {pfad}\n   Bitte erneut eingeben (Ordner ins Fenster ziehen geht auch).")


def frage_modell(vorschlag, modelle):
    std = 0
    for i, m in enumerate(modelle):
        if vorschlag and m.lower() == str(vorschlag).lower():
            std = i
    if len(modelle) == 1:
        print(f"Modell: {modelle[0]} (einziges verfügbares Modell)")
        return modelle[0]
    print("Verfügbare Modelle in LM Studio (nur Modelle mit Bildverständnis/Vision sind geeignet):")
    for i, m in enumerate(modelle, 1):
        print(f"  {i:>2}) {m}{'   <- Vorschlag' if i - 1 == std else ''}")
    while True:
        eingabe = frage(f"Modell-Nummer oder Name (Enter = {std + 1}): ")
        if not eingabe:
            return modelle[std]
        if eingabe.isdigit() and 1 <= int(eingabe) <= len(modelle):
            return modelle[int(eingabe) - 1]
        for m in modelle:
            if m.lower() == eingabe.lower():
                return m
        print("   Ungültige Auswahl.")


def start_auswahl(argv=None):
    """
    Legt BILD_ORDNER und MODELL für diesen Lauf fest. Reihenfolge:
    1. Parameter beim Aufruf  2. Abfrage im Fenster (BEIM_START_FRAGEN)  3. Werte aus den Einstellungen.
    Gibt (ok, interaktiv) zurück.
    """
    global BILD_ORDNER, MODELL, NUR_VERGLEICHEN, VERGLEICH_NAME
    parser = argparse.ArgumentParser(description="Foto_tagger: KI-Verschlagwortung mit LM Studio und ExifTool")
    parser.add_argument("ordner", nargs="?", help="Bilderordner (ersetzt BILD_ORDNER)")
    parser.add_argument("--modell", "-m", help="Modellname aus LM Studio (ersetzt MODELL)")
    parser.add_argument("--ohne-fragen", action="store_true",
                        help="nichts abfragen, Parameter bzw. Einstellungen verwenden (z. B. für geplante Läufe)")
    parser.add_argument("--vergleich", nargs="?", const="", metavar="NAME",
                        help="Vergleichsmodus einschalten (Bilder bleiben unverändert); optional mit Bezeichnung, "
                             "z. B. --vergleich \"ohne Vorlage\"")
    args = parser.parse_args(argv)
    if args.vergleich is not None:
        NUR_VERGLEICHEN = True
        if args.vergleich.strip():
            VERGLEICH_NAME = args.vergleich.strip()
        print("Vergleichsmodus über Parameter eingeschaltet" +
              (f" - Bezeichnung: {VERGLEICH_NAME}" if VERGLEICH_NAME else "") + ".")

    interaktiv = bool(BEIM_START_FRAGEN and not args.ohne_fragen and sys.stdin is not None and sys.stdin.isatty())
    letzte = lade_letzte_wahl() if (LETZTE_WAHL_MERKEN and interaktiv) else {}

    # --- Ordner ---
    if args.ordner:
        ordner = bereinige_pfad(args.ordner)
    elif interaktiv:
        vorschlag = letzte.get("ordner") if os.path.isdir(str(letzte.get("ordner") or "")) else BILD_ORDNER
        ordner = frage_ordner(vorschlag)
    else:
        ordner = BILD_ORDNER
    if not os.path.isdir(ordner):
        print(f"[Abbruch] Bilderordner nicht gefunden: {ordner}")
        return False, interaktiv
    BILD_ORDNER = os.path.abspath(ordner)

    # --- Modell ---
    if args.modell:
        MODELL = args.modell.strip()
    elif interaktiv and not NUR_ANALYSIEREN:
        try:
            modelle = modell_liste()
        except Exception as e:
            print(f"[Abbruch] LM Studio nicht erreichbar ({LM_STUDIO_URL}): {e}\n"
                  f"          Server in LM Studio starten (Developer -> Status: Running) und Modell laden.")
            return False, interaktiv
        if not modelle:
            print("[Abbruch] In LM Studio ist kein Modell geladen.")
            return False, interaktiv
        MODELL = frage_modell(letzte.get("modell") or MODELL, modelle)

    if LETZTE_WAHL_MERKEN and interaktiv:
        speichere_letzte_wahl(BILD_ORDNER, MODELL)
    print("-" * 70)
    return True, interaktiv


if __name__ == "__main__":
    ok, interaktiv = start_auswahl()
    if ok:
        try:
            main()
        except FileNotFoundError as e:
            print(f"[Abbruch] Programm oder Datei nicht gefunden: {e}\n"
                  f"          Ist ExifTool installiert und im PATH? Test in der Eingabeaufforderung: exiftool -ver")
        except Exception:
            import traceback
            traceback.print_exc()
    if interaktiv:   # bei Doppelklick bleibt das Fenster offen, damit das Ergebnis lesbar ist
        frage("\nFertig - Enter zum Schließen.")
