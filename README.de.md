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
- **Tag-Editor:** Tags, Beschreibung und Ort vieler Fotos auf einmal bearbeiten – Ordnerbaum, Kacheln mit
  Mehrfachauswahl, Ersetzen in allen markierten Fotos, feste Tags & Ort je Ordner.
- **Gesichtserkennung (lokal):** lernt aus schon benannten Gesichtern (z. B. aus digiKam), schlägt dieselben Personen
  in neuen Fotos vor und schreibt bestätigte Namen im üblichen Standard – mit dem ganzen Foto im Blick, ohne
  Grafikkarte.
- **Haustiere wiedererkennen (lokal):** findet Hunde und Katzen, lernt Ihre eigenen Tiere beim ersten Benennen und
  schlägt sie in den übrigen Fotos vor; bestätigte Namen kommen als Tag „Haustiere/Name“ in die Fotos. Fremde Tiere
  lassen sich mit einem Tastendruck ignorieren.
- **Gute Vorgaben statt Raten:** feste Tags und Aufnahmeort je Ordner, Ordnername und vorhandene Tags als Hinweis an
  die KI („Waller“ statt „Karpfen“).
- **Einheitliches Vokabular:** Bibliotheken für Synonyme, Marken, unerwünschte Wörter, bekannte Wörter, geschützte
  Tags und Regeln für die KI – als bearbeitbare Textdateien. Rechtschreibprüfung neuer Tags mit dem
  Windows-Wörterbuch; Einzahl/Mehrzahl und Schreibweise werden an die eigenen Tags angeglichen.
- **Immer gesichert:** jeder Lauf – auch Tag-Editor, Gesichter und Haustiere – lässt sich im Programm rückgängig machen.
- **Probelauf und Vergleichsmodus:** Modelle und Einstellungen testen, ohne Fotos zu verändern; CSV-Bericht zu jedem
  Lauf.
- **Problemfotos:** fast schwarze, weiße oder völlig unscharfe Aufnahmen ohne KI überspringen, möglicherweise
  unscharfe melden – im Fenster „Problemfotos“ mit Vorschau, Neu taggen, Abhaken und Papierkorb.
- **Ordner bereinigen:** „(1)“ und Leerzeichen aus Dateinamen entfernen, Kameranamen nach Aufnahmedatum benennen,
  Ordnerstruktur `JJJJ`, `JJJJ\MM` oder `JJJJ\MM\TT` bauen (auch später umbauen) – alles mit Plan und Rückgängig. Was übrig bleibt (Sync-Konfliktkopien,
  Serienbilder …), erledigt das Fenster „Nacharbeiten“ mit Vorschau, Vergleich Kopie ↔ Original und Empfehlung.
- **Umzug auf einen neuen Rechner** mit einer einzigen Export-Datei.
- **Hilfe im Programm:** „Hilfe zu dieser Seite“ und F1 öffnen den passenden Teil der Anleitung; „Nach Updates
  suchen“ (nur auf Klick).

## Schnellstart (Windows)

1. Unter **Releases** die Datei `Fotiqueta_V26.12.06_Windows.zip` herunterladen und entpacken.
   `Fotiqueta.exe` und die Ordner `exiftool` und `modelle` müssen nebeneinander bleiben.
2. [LM Studio](https://lmstudio.ai) installieren, ein Bildmodell (Augen-Symbol) laden, z. B.
   *qwen3-vl-8b-nsfw-caption-v4.5*, und den lokalen Server starten.
3. `Fotiqueta.exe` starten (der erste Start fragt nach der Sprache), Bilderordner und Modell wählen, **Ordner bereinigen**, dann erst einen **Probelauf im
   Vergleichsmodus** machen.

Empfohlener Ablauf: Ordner bereinigen → feste Tags & Ort für Ordner, deren Anlass oder Ort Sie kennen → Vergleichslauf
an einem kleinen Ordner → normaler Durchlauf → Problemfotos und Tag-Editor → Gesichter und Tiere zuordnen → in der
Fotoverwaltung (falls genutzt) die Metadaten neu einlesen.

Was Fotiqueta ist und kann: **[Einleitung](Anleitung/de/00_Einleitung.md)**
([PDF](Anleitung/de/00_Einleitung.pdf)) ·
Erste Schritte: **[Schnelleinstieg](Anleitung/de/02_Schnelleinstieg.md)**
([PDF](Anleitung/de/02_Schnelleinstieg.pdf)) ·
Ausführlich: **[Anleitung – Übersicht aller Teile](Anleitung/de/00_Uebersicht.md)**
([PDF](Anleitung/de/00_Uebersicht.pdf)) ·
**[Release-Notes (Text)](Release_Notes_Fotiqueta_V26.12.06.txt)** ·
Anleitung auch auf [Englisch](Anleitung/en/00_Uebersicht.md) und [Spanisch](Anleitung/es/00_Uebersicht.md)

> Windows warnt beim ersten Start („Der Computer wurde durch Windows geschützt“), weil die Anwendung nicht
> signiert ist: *Weitere Informationen → Trotzdem ausführen*.

## Aus dem Quellcode starten oder selbst bauen

Voraussetzung: Python 3.14 (von python.org, mit tkinter).

```
pip install -r requirements-build.txt
python Fotiqueta.py
```

Die EXE baut `EXE_erstellen.bat` (mit PyInstaller) in den Ordner `dist`; ist ExifTool installiert
(`winget install OliverBetz.ExifTool`), wird es automatisch daneben gelegt. Am Ende: **S** = starten,
**O** = Ordner öffnen, **N** = beenden.

Die Modelle der Gesichts- und Tiererkennung sind wegen ihrer Größe nicht im Quellcode enthalten. Dafür den Ordner
`modelle` aus dem Windows-ZIP (Releases) neben die Quelldateien legen – oder die Dateien selbst in einen Ordner
`modelle` legen: `face_detection_yunet_2023mar.onnx` (MIT), `face_recognition_sface_2021dec.onnx` (Apache 2.0) und
`object_detection_nanodet_2022nov.onnx` (Apache 2.0) aus dem [OpenCV-Modellzoo](https://github.com/opencv/opencv_zoo)
sowie eine int8-ONNX-Fassung von DINOv2 small (Apache 2.0) als `dinov2_small_int8.onnx`. Ohne sie läuft alles außer
der Gesichts- bzw. Tiererkennung.

Tests (ohne KI-Server, verändern keine echten Fotos):

```
python tests\alle_tests.py
```

## Wichtig vor dem ersten Lauf

- **Probelauf** machen – Fotiqueta schreibt in die Bilddateien (immer mit Sicherung).
- **Fotoverwaltung (z. B. digiKam) und Fotiqueta nicht gleichzeitig** laufen lassen (beide nutzen die Grafikkarte und
  die Dateien).
- Die „Gedächtnis“-Dateien (`Fotiqueta_KI_Tags.json` im Bilderordner, CSV-Berichte, Sicherungen,
  `%APPDATA%\Fotiqueta`) nicht löschen – Details in der Anleitung.

## Weitere Screenshots

| | |
|---|---|
| ![Gesichter zuordnen](docs/bilder/fenster_gesichter.png) | ![Tiere zuordnen](docs/bilder/fenster_tiere.png) |
| ![Gesichter](docs/bilder/seite_gesichter.png) | ![Haustiere](docs/bilder/seite_haustiere.png) |
| ![Tag-Editor](docs/bilder/fenster_tageditor.png) | ![Tag-Editor-Seite](docs/bilder/seite_tageditor.png) |
| ![Problemfotos](docs/bilder/fenster_problemfotos.png) | ![KI & Kontext](docs/bilder/seite_ki_kontext.png) |
| ![Schlagwörter](docs/bilder/seite_schlagwoerter.png) | ![Metadaten](docs/bilder/seite_metadaten.png) |
| ![Ordner bereinigen](docs/bilder/seite_ordner_bereinigen.png) | ![Sicherungen](docs/bilder/seite_sicherungen.png) |
| ![Nacharbeiten](docs/bilder/fenster_nacharbeiten.png) | ![Technik & System](docs/bilder/seite_technik.png) |

## Feedback

Fehler gefunden, eine Idee oder eine Frage? Rückmeldungen sind willkommen – dafür genügt ein kostenloses GitHub-Konto:

- **Fehler oder Wunsch:** [Issue anlegen](https://github.com/Weberbeis/fotiqueta/issues/new/choose) – das Formular fragt nach Fotiqueta-Version,
  Programmsprache und KI-Server. Gern auch auf Deutsch.
- **Fragen, Tipps, Ideen:** [Discussions](https://github.com/Weberbeis/fotiqueta/discussions).
- **Sicherheitslücke:** bitte vertraulich über [Security → Report a vulnerability](https://github.com/Weberbeis/fotiqueta/security) melden.

Issues und Discussions sind öffentlich: bitte keine privaten Fotos, Namen oder persönlichen Ordnerpfade anhängen.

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
