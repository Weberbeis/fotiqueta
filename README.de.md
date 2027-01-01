<img src="docs/bilder/logo.png" alt="Fotiqueta Logo" width="96" align="right">

[English](README.md) · **Deutsch** · [Español](README.es.md)

# Fotiqueta – der lokale Foto-Tagger

**Lokale KI-Verschlagwortung für Fotos – mit Gesichtern, Haustieren und Tag-Editor in einem Programm.**

Ein KI-Modell, das Bilder versteht, sieht sich jedes Foto an und schlägt Stichwörter (Tags) und eine kurze
Beschreibung vor. Fotiqueta bereinigt die Vorschläge, ergänzt auf Wunsch den Aufnahmeort aus den GPS-Daten
und schreibt alles mit ExifTool in die Standardfelder **XMP und IPTC** der Bilddatei – sichtbar in jeder
Fotoverwaltung (z. B. digiKam oder Lightroom), der Windows-Suche und vielen Bildprogrammen. Rund um das Taggen: Gesichtserkennung, Wiedererkennung der eigenen
Haustiere, Tag-Editor, Problemfotos, Ordner bereinigen und Rückgängig für jeden Lauf.

> **Alles läuft lokal.** Die Fotos verlassen den Rechner nicht – keine Cloud, kein Konto, keine Gebühren.
> Einzige Ausnahme: Die (abschaltbare) Ortsauflösung schickt GPS-Koordinaten an OpenStreetMap.

![Hauptfenster](docs/bilder/seite_fotos_taggen.png)

## Schnellstart (Windows)

1. Unter **Releases** die Datei `Fotiqueta_V27.01.01_Windows.zip` herunterladen und entpacken.
   `Fotiqueta.exe` und die Ordner `exiftool` und `modelle` müssen nebeneinander bleiben.
2. [LM Studio](https://lmstudio.ai) installieren, ein Bildmodell (Augen-Symbol) laden, z. B.
   *qwen3-vl-8b-nsfw-caption-v4.5*, und den lokalen Server starten.
3. `Fotiqueta.exe` starten (der erste Start fragt nach der Sprache), Bilderordner und Modell wählen, **Ordner bereinigen**, dann erst einen **Probelauf im
   Vergleichsmodus** machen. Zum Ausprobieren gibt es **Beispielfotos** (42 Fotos ohne Personen): **Technik & System ›
   Programm › Beispielfotos: Herunterladen …**

Empfohlener Ablauf (wie die Seitenleiste): Ordner prüfen → Ordner bereinigen → Ordner-Angaben für Ordner, deren Anlass oder Ort Sie
kennen → Vergleichslauf an einem kleinen Ordner → normaler Durchlauf → Gesichter und Tiere zuordnen → Problemfotos
und Tags bearbeiten → in der
Fotoverwaltung (falls genutzt) die Metadaten neu einlesen.

Was Fotiqueta ist und kann: **[Einleitung](Anleitung/de/00_Einleitung.md)**
([PDF](Anleitung/de/00_Einleitung.pdf)) ·
Erste Schritte: **[Schnelleinstieg](Anleitung/de/02_Schnelleinstieg.md)**
([PDF](Anleitung/de/02_Schnelleinstieg.pdf)) ·
Ausführlich: **[Anleitung – Übersicht aller Teile](Anleitung/de/00_Uebersicht.md)**
([PDF](Anleitung/de/00_Uebersicht.pdf)) ·
**[Release-Notes](Anleitung/de/Release_Notes.md)** ·
Anleitung auch auf [Englisch](Anleitung/en/00_Uebersicht.md) und [Spanisch](Anleitung/es/00_Uebersicht.md)

> Windows warnt beim ersten Start („Der Computer wurde durch Windows geschützt“), weil die Anwendung nicht
> signiert ist: *Weitere Informationen → Trotzdem ausführen*.

> **Bildschirm:** ab 1.366 × 768 bei 100 % Windows-Skalierung; Full HD mit 100 % oder 125 %. Bei Full HD mit 150 %
> (viele kleine Laptops) die Skalierung auf 125 % stellen – Details in der
> [Einrichten](Anleitung/de/01_Installation.md).

## Die KI schlägt vor – Sie entscheiden

- **Vorschläge statt Zwang:** Eigene Tags, Personen und Beschreibungen bleiben; feste Tags, Schutzliste und
  Bibliotheken lenken die KI.
- **Erst testen, dann schreiben:** Vergleichsmodus und Probelauf zeigen das Ergebnis, ohne ein Foto zu verändern.
- **Jeder Lauf lässt sich zurücknehmen:** Fotiqueta sichert vor jeder Änderung – auch bei Tag-Editor, Gesichtern
  und Haustieren.
- **Offene Standards:** Alles steht als XMP/IPTC in der Bilddatei selbst – keine eigene Datenbank, keine Bindung an
  ein Programm.

## Funktionen

- **Deutsch, Englisch und Spanisch:** Oberfläche, Meldungen und Anleitung in drei Sprachen – der erste Start fragt
  nach der Sprache. Getrennt davon wählen Sie die **Sprache der Tags** (Tags, Beschreibungen, Ortsnamen,
  Rechtschreibung und Bibliotheken); auf Wunsch folgt sie der Programmsprache (Häkchen „Sprache der Tags folgt der
  Programmsprache“).
- **KI-Tags und Beschreibung** mit einem lokalen Bildmodell in [LM Studio](https://lmstudio.ai) oder
  [Ollama](https://ollama.com) (empfohlen: *qwen3-vl-8b-nsfw-caption-v4.5*, rund 4 Sekunden je Foto auf einer
  Grafikkarte mit 8 GB). Ohne KI-Server laufen Gesichter, Haustiere, Tag-Editor und Werkzeuge trotzdem.
- **Eigene Tags bleiben unangetastet:** Nur frühere KI-Tags werden bei einem neuen Lauf ersetzt; Personen, eigene
  Tags und eigene Beschreibungen bleiben. Auf ausdrücklichen Wunsch lassen sich auch **alle** Tags ersetzen – eine
  **Schutzliste** hält dabei Anlass-Tags fest, die die KI nicht sehen kann.
- **Tag-Editor:** Tags, Beschreibung und Ort vieler Fotos auf einmal bearbeiten – Ordnerbaum mit Fotozahlen, Kacheln
  mit Mehrfachauswahl, Tags als Chips, Ersetzen in allen markierten Fotos.
- **Ordner-Angaben:** feste Tags, Alben und Aufnahmeort je Ordner – gelten für alle Unterordner, gehen als Hinweis an
  die KI und lassen sich mit einem Klick in die vorhandenen Fotos schreiben.
- **Alben, die bleiben:** Ein Album ist ein Tag „Album/Name“ in der Datei – jede Fotoverwaltung sieht es, auch nach
  einem Programmwechsel. Einzelne Fotos im Tag-Editor einordnen, ganze Ordner über die Ordner-Angaben, Unteralben,
  umbenennen und als Kopie exportieren (z. B. für ein Fotobuch).
- **Lauf-Übersicht und Inhaltsverzeichnis:** nach jedem Lauf je Foto Tags und Beschreibung vorher/nachher (neu grün,
  entfernt rot) – und ein Inhaltsverzeichnis, was jetzt in den Fotos steht (Alben, Personen, Haustiere, Orte, Fotos
  ohne Tags). Beides als HTML für jeden Browser.
- **Gesichtserkennung (lokal):** lernt aus schon benannten Gesichtern (z. B. aus digiKam), schlägt dieselben Personen
  in neuen Fotos vor und schreibt bestätigte Namen im üblichen Standard – mit dem ganzen Foto im Blick, ohne
  Grafikkarte.
- **Haustiere wiedererkennen (lokal):** findet Hunde und Katzen, lernt Ihre eigenen Tiere beim ersten Benennen und
  schlägt sie in den übrigen Fotos vor; bestätigte Namen kommen als Tag „Haustiere/Name“ in die Fotos. Fremde Tiere
  lassen sich mit einem Tastendruck ignorieren.
- **Gute Vorgaben statt Raten:** feste Tags und Aufnahmeort je Ordner, Ordnername und vorhandene Tags als Hinweis an
  die KI („Thunfisch“ statt „Karpfen“).
- **Einheitliches Vokabular:** Bibliotheken für Synonyme, Marken, unerwünschte Wörter, bekannte Wörter, geschützte
  Tags und Regeln für die KI – als bearbeitbare Textdateien. Rechtschreibprüfung neuer Tags mit dem
  Windows-Wörterbuch; Einzahl/Mehrzahl und Schreibweise werden an die eigenen Tags angeglichen.
- **Immer gesichert:** jeder Lauf – auch Tag-Editor, Gesichter und Haustiere – lässt sich im Programm rückgängig machen.
- **Probelauf und Vergleichsmodus:** Modelle und Einstellungen testen, ohne Fotos zu verändern; CSV-Bericht zu jedem
  Lauf.
- **Problemfotos:** fast schwarze, weiße oder völlig unscharfe Aufnahmen ohne KI überspringen, möglicherweise
  unscharfe melden – im Fenster „Problemfotos“ mit Vorschau, Neu taggen, Abhaken und Papierkorb.
- **Ordner prüfen:** sagt vor dem Taggen, was zu tun ist – doppelte Fotos, Dateinamen, fehlender Ort, Tags. Es wird nur gelesen.
- **Ordner bereinigen:** ein Assistent mit Checkliste – Duplikate suchen, „(1)“ und Leerzeichen aus Dateinamen entfernen,
  Kameranamen nach Aufnahmedatum benennen, Ordnerstruktur `JJJJ`, `JJJJ\MM` oder `JJJJ\MM\TT` bauen (Videos bei den Fotos oder
  in einem eigenen Ordner außerhalb), leere Ordner löschen – alles mit Plan und Rückgängig, am Ende „Alles rückgängig“.
  Was übrig bleibt (Duplikate, Sync-Konfliktkopien, Serienbilder …), erledigt das Fenster „Nacharbeiten“ mit Vorschau,
  Vergleich Kopie ↔ Original und Empfehlung – viele Duplikate auf einmal in den Papierkorb.
- **Pause:** KI-Lauf, „Ordner prüfen“, Duplikat-, Gesichter- und Tiersuche lassen sich anhalten und fortsetzen – etwa
  um am Laptop Akku zu sparen.
- **Nextcloud-Alben:** Das eigenständige Programm [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums) gleicht die Album-Tags mit
  den Alben in Nextcloud ab (nicht mit der Nextcloud GmbH verbunden).
- **Umzug auf einen neuen Rechner** mit einer einzigen Export-Datei.
- **Hilfe im Programm:** „Hilfe zu dieser Seite“ und F1 öffnen den passenden Teil der Anleitung; „Nach Updates
  suchen“ (nur auf Klick).

## Wichtig vor dem ersten Lauf

- **Probelauf** machen – Fotiqueta schreibt in die Bilddateien (immer mit Sicherung).
- **Fotoverwaltung (z. B. digiKam) und Fotiqueta nicht gleichzeitig** laufen lassen (beide nutzen die Grafikkarte und
  die Dateien).
- Die „Gedächtnis“-Dateien (`_Fotiqueta_KI_Tags.json` im Bilderordner, CSV-Berichte, Sicherungen,
  `%APPDATA%\Fotiqueta`) nicht löschen – Details in der Anleitung.

## Weitere Screenshots

| | |
|---|---|
| ![Gesichter zuordnen](docs/bilder/fenster_gesichter.png) | ![Tiere zuordnen](docs/bilder/fenster_tiere.png) |
| ![Gesichter](docs/bilder/seite_gesichter.png) | ![Haustiere](docs/bilder/seite_haustiere.png) |
| ![Tag-Editor](docs/bilder/fenster_tageditor.png) | ![Ordner-Angaben](docs/bilder/fenster_ordnerangaben.png) |
| ![Problemfotos](docs/bilder/fenster_problemfotos.png) | ![KI & Kontext](docs/bilder/seite_ki_kontext.png) |
| ![Schlagwörter](docs/bilder/seite_schlagwoerter.png) | ![Metadaten](docs/bilder/seite_metadaten.png) |
| ![Ordner bereinigen](docs/bilder/seite_ordner_bereinigen.png) | ![Sicherungen](docs/bilder/seite_sicherungen.png) |
| ![Ordner prüfen](docs/bilder/seite_pruefen.png) | ![Fenster Alben](docs/bilder/fenster_alben.png) |
| ![Nacharbeiten](docs/bilder/fenster_nacharbeiten.png) | ![Technik & System](docs/bilder/seite_technik.png) |
| ![Lauf-Übersicht](docs/bilder/fenster_uebersicht.png) | ![Alben](docs/bilder/seite_alben.png) |

## Feedback

Fehler gefunden, eine Idee oder eine Frage? Rückmeldungen sind willkommen – dafür genügt ein kostenloses GitHub-Konto:

- **Fehler oder Wunsch:** [Issue anlegen](https://github.com/Weberbeis/fotiqueta/issues/new/choose) – das Formular fragt nach Fotiqueta-Version,
  Programmsprache und KI-Server. Gern auch auf Deutsch.
- **Fragen, Tipps, Ideen:** [Discussions](https://github.com/Weberbeis/fotiqueta/discussions).
- **Sicherheitslücke:** bitte vertraulich über [Security → Report a vulnerability](https://github.com/Weberbeis/fotiqueta/security) melden.

Issues und Discussions sind öffentlich: bitte keine privaten Fotos, Namen oder persönlichen Ordnerpfade anhängen.

## Für Experten: aus dem Quellcode starten, selbst bauen, Tests

Für die Arbeit mit Fotiqueta nicht nötig – das Windows-ZIP genügt. Wer den Code ändern, die EXE selbst bauen oder die
Tests laufen lassen möchte, findet alles dazu in **[Für Experten](Anleitung/de/16_Fuer_Experten.md)**.

## Lizenz und Quellen

- Fotiqueta: **MIT-Lizenz** – siehe [LICENSE](LICENSE). Ohne Gewährleistung.
- Mitgelieferte Fremdbausteine (Python, Tcl/Tk, openai, Pillow, geopy, numpy, onnxruntime, PyInstaller-Bootloader,
  ExifTool u. a.) stehen unter ihren eigenen Lizenzen – siehe [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
- Gesichter-Modelle aus dem OpenCV-Modellzoo: YuNet (MIT) und SFace (Apache 2.0); Tier-Modelle: NanoDet-Plus
  (Apache 2.0, OpenCV-Modellzoo) und DINOv2 small (Meta, Apache 2.0) – Lizenztexte im Ordner `modelle`.
- [ExifTool](https://exiftool.org) von Phil Harvey liest und schreibt die Metadaten.
- Ortsdaten © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright) (Nominatim, höchstens eine
  Anfrage pro Sekunde).
- LM Studio, Ollama und die KI-Modelle sind nicht enthalten und werden von jedem selbst heruntergeladen; es gelten
  deren Lizenzen.

## Entstehung

- Fotiqueta (bis zur Umbenennung „Foto-Tagger“) wurde mit KI-Unterstützung entwickelt (Programmierung, Tests,
  Fehlersuche und Code-Prüfung durch mehrere KI-Assistenten). Planung, Erprobung an echten Fotos und alle
  Entscheidungen liegen beim Herausgeber.
- Fotiqueta ist ein unabhängiges Open-Source-Projekt und nicht mit anderen Programmen ähnlichen Namens verbunden.
