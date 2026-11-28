<img src="docs/bilder/logo.png" alt="Fotiqueta Logo" width="96" align="right">

# Fotiqueta – der lokale Foto-Tagger

**Lokale KI-Verschlagwortung für Fotos – für digiKam und jede andere Bildverwaltung.**
*Local AI photo tagging for Windows (German user interface).*

Ein KI-Modell, das Bilder versteht, sieht sich jedes Foto an und schlägt Stichwörter (Tags) und eine kurze
deutsche Beschreibung vor. Fotiqueta bereinigt die Vorschläge, ergänzt auf Wunsch den Aufnahmeort aus den GPS-Daten
und schreibt alles mit ExifTool in die Standardfelder **XMP und IPTC** der Bilddatei – sichtbar in digiKam, der
Windows-Suche und vielen Bildprogrammen. Rund um das Taggen: Gesichtserkennung, Tag-Editor, Problemfotos, Ordner
bereinigen und Rückgängig für jeden Lauf.

> **Alles läuft lokal.** Die Fotos verlassen den Rechner nicht – keine Cloud, kein Konto, keine Gebühren.
> Einzige Ausnahme: Die (abschaltbare) Ortsauflösung schickt GPS-Koordinaten an OpenStreetMap.

![Hauptfenster](docs/bilder/seite_fotos_taggen.png)

## Funktionen

- **KI-Tags und Beschreibung** mit einem lokalen Bildmodell in [LM Studio](https://lmstudio.ai) oder
  [Ollama](https://ollama.com) (empfohlen: *qwen3-vl-8b-nsfw-caption-v4.5*, rund 4 Sekunden je Foto auf einer
  Grafikkarte mit 8 GB). Ohne KI-Server laufen Gesichter, Tag-Editor und Werkzeuge trotzdem.
- **Eigene Tags bleiben unangetastet:** Nur frühere KI-Tags werden bei einem neuen Lauf ersetzt; Personen, eigene
  Tags und eigene Beschreibungen bleiben. Auf ausdrücklichen Wunsch lassen sich auch **alle** Tags ersetzen – eine
  **Schutzliste** hält dabei Anlass-Tags fest, die die KI nicht sehen kann.
- **Tag-Editor:** Tags, Beschreibung und Ort vieler Fotos auf einmal bearbeiten – Ordnerbaum, Kacheln mit
  Mehrfachauswahl, Ersetzen in allen markierten Fotos, feste Tags & Ort je Ordner.
- **Gesichtserkennung (lokal):** lernt aus den Namen, die in digiKam vergeben wurden, schlägt dieselben Personen in
  neuen Fotos vor und schreibt bestätigte Namen so, wie digiKam sie liest – mit dem ganzen Foto im Blick, ohne
  Grafikkarte.
- **Gute Vorgaben statt Raten:** feste Tags und Aufnahmeort je Ordner, Ordnername und vorhandene Tags als Hinweis an
  die KI („Wels“ statt „Karpfen“).
- **Einheitliches Vokabular:** Bibliotheken für Synonyme, Marken, unerwünschte Wörter, bekannte Wörter, geschützte
  Tags und Regeln für die KI – als bearbeitbare Textdateien. Rechtschreibprüfung neuer Tags mit dem
  Windows-Wörterbuch; Einzahl/Mehrzahl und Schreibweise werden an die eigenen Tags angeglichen.
- **Immer gesichert:** jeder Lauf – auch Tag-Editor und Gesichter – lässt sich im Programm rückgängig machen.
- **Probelauf und Vergleichsmodus:** Modelle und Einstellungen testen, ohne Fotos zu verändern; CSV-Bericht zu jedem
  Lauf.
- **Problemfotos:** fast schwarze, weiße oder völlig unscharfe Aufnahmen ohne KI überspringen, möglicherweise
  unscharfe melden – im Fenster „Problemfotos“ mit Vorschau, Neu taggen, Abhaken und Papierkorb.
- **Ordner bereinigen:** „(1)“ und Leerzeichen aus Dateinamen entfernen, Kameranamen nach Aufnahmedatum benennen,
  Ordnerstruktur `JJJJ\MM` bauen – alles mit Plan und Rückgängig.
- **Umzug auf einen neuen Rechner** mit einer einzigen Export-Datei.
- **Hilfe im Programm:** „Hilfe zu dieser Seite“ und F1 öffnen den passenden Teil der Anleitung; „Nach Updates
  suchen“ (nur auf Klick).

## Schnellstart (Windows)

1. Unter **Releases** die Datei `Fotiqueta_V26.11.28_Windows.zip` herunterladen und entpacken.
   `Fotiqueta.exe` und die Ordner `exiftool` und `modelle` müssen nebeneinander bleiben.
2. [LM Studio](https://lmstudio.ai) installieren, ein Bildmodell (Augen-Symbol) laden, z. B.
   *qwen3-vl-8b-nsfw-caption-v4.5*, und den lokalen Server starten.
3. `Fotiqueta.exe` starten, Bilderordner und Modell wählen, **Ordner bereinigen**, dann erst einen **Probelauf im
   Vergleichsmodus** machen.

Empfohlener Ablauf: Ordner bereinigen → feste Tags & Ort für Ordner, deren Anlass oder Ort Sie kennen → Vergleichslauf
an einem kleinen Ordner → normaler Durchlauf → Problemfotos und Tag-Editor → Gesichter zuordnen → in digiKam
„Metadaten neu einlesen“.

Erste Schritte: **[Schnelleinstieg](Anleitung/02_Schnelleinstieg.md)**
([PDF](Anleitung/02_Schnelleinstieg.pdf)) ·
Ausführlich: **[Anleitung – Übersicht aller Teile](Anleitung/00_Uebersicht.md)**
([PDF](Anleitung/00_Uebersicht.pdf)) ·
**[Release-Notes (Text)](Release_Notes_Fotiqueta_V26.11.28.txt)**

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

Die zwei Modelle der Gesichtserkennung sind wegen ihrer Größe nicht im Quellcode enthalten. Für die
Gesichtserkennung den Ordner `modelle` aus dem Windows-ZIP (Releases) neben die Quelldateien legen – oder die Dateien
`face_detection_yunet_2023mar.onnx` (MIT) und `face_recognition_sface_2021dec.onnx` (Apache 2.0) aus dem
[OpenCV-Modellzoo](https://github.com/opencv/opencv_zoo) in einen Ordner `modelle` legen. Ohne sie läuft alles außer
der Gesichtserkennung.

Tests (ohne KI-Server, verändern keine echten Fotos):

```
python tests\alle_tests.py
```

## Wichtig vor dem ersten Lauf

- **Probelauf** machen – Fotiqueta schreibt in die Bilddateien (immer mit Sicherung).
- **digiKam und Fotiqueta nicht gleichzeitig** laufen lassen (beide nutzen die Grafikkarte und die Dateien).
- Die „Gedächtnis“-Dateien (`Fotiqueta_KI_Tags.json` im Bilderordner, CSV-Berichte, Sicherungen,
  `%APPDATA%\Fotiqueta`) nicht löschen – Details in der Anleitung.

## Weitere Screenshots

| | |
|---|---|
| ![Tag-Editor](docs/bilder/fenster_tageditor.png) | ![Gesichter](docs/bilder/seite_gesichter.png) |
| ![Problemfotos](docs/bilder/fenster_problemfotos.png) | ![KI & Kontext](docs/bilder/seite_ki_kontext.png) |
| ![Schlagwörter](docs/bilder/seite_schlagwoerter.png) | ![Metadaten](docs/bilder/seite_metadaten.png) |
| ![Ordner bereinigen](docs/bilder/seite_ordner_bereinigen.png) | ![Sicherungen](docs/bilder/seite_sicherungen.png) |
| ![Tag-Editor-Seite](docs/bilder/seite_tageditor.png) | ![Technik & System](docs/bilder/seite_technik.png) |

## Lizenz und Quellen

- Fotiqueta: **MIT-Lizenz** – siehe [LICENSE](LICENSE). Ohne Gewährleistung.
- Mitgelieferte Fremdbausteine (Python, Tcl/Tk, openai, Pillow, geopy, numpy, onnxruntime, PyInstaller-Bootloader,
  ExifTool u. a.) stehen unter ihren eigenen Lizenzen – siehe [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
- Gesichter-Modelle aus dem OpenCV-Modellzoo: YuNet (MIT) und SFace (Apache 2.0), Lizenztexte im Ordner `modelle`.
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
