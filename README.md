<img src="docs/bilder/logo.png" alt="Foto-Tagger Logo" width="96" align="right">

# Foto-Tagger

**Lokale KI-Verschlagwortung für Fotos – für digiKam und jede andere Bildverwaltung.**
*Local AI photo tagging for Windows (German user interface).*

Ein KI-Modell, das Bilder versteht, sieht sich jedes Foto an und schlägt Stichwörter (Tags) und eine kurze
deutsche Beschreibung vor. Der Foto-Tagger bereinigt die Vorschläge, ergänzt auf Wunsch den Aufnahmeort aus den
GPS-Daten und schreibt alles mit ExifTool in die Standardfelder **XMP und IPTC** der Bilddatei – sichtbar in
digiKam, der Windows-Suche und vielen Bildprogrammen.

> **Alles läuft lokal.** Die Fotos verlassen den Rechner nicht – keine Cloud, kein Konto, keine Gebühren.
> Einzige Ausnahme: Die (abschaltbare) Ortsauflösung schickt GPS-Koordinaten an OpenStreetMap.

![Hauptfenster](docs/bilder/reiter_fotos_taggen.png)

## Funktionen

- **KI-Tags und Beschreibung** mit einem lokalen Bildmodell in [LM Studio](https://lmstudio.ai)
  (empfohlen: *qwen3-vl-8b-instruct*, rund 2–4 Sekunden je Foto auf einer Grafikkarte mit 8 GB).
- **Eigene Tags bleiben unangetastet:** Nur frühere KI-Tags werden bei einem neuen Lauf ersetzt; Personen,
  eigene Tags und eigene Beschreibungen bleiben immer erhalten.
- **Einheitliches Vokabular:** Bibliotheken für Synonyme, Marken, unerwünschte Wörter und Regeln für die KI –
  als bearbeitbare Textdateien, auch für andere Sprachen. Einzahl/Mehrzahl und Schreibweise werden an die
  eigenen Tags angeglichen.
- **Gleichbleibende Ergebnisse:** Temperatur 0 und „Schon mit diesem KI-Modell getaggte Bilder überspringen“.
- **Sicherung je Lauf** – ganze Läufe oder einzelne Fotos lassen sich im Programm rückgängig machen
  (bei mehreren Sicherungen eines Fotos wahlweise das Original oder der letzte Stand).
- **digiKam:** KI-Tags unter „KI-Tags/…“ in der digiKam-TagsList, vorhandene Hierarchie nutzbar.
- **Probelauf und Vergleichsmodus:** Modelle und Einstellungen testen, ohne Fotos zu verändern.
- **CSV-Bericht** zu jedem Lauf.
- **Ordner bereinigen:** „(1)“ und Leerzeichen aus Bild- und Videonamen entfernen (mit Rückgängig), alte
  CSV-Berichte in den Papierkorb.
- **Problemfotos erkennen:** fast schwarze, weiße oder völlig unscharfe Aufnahmen ohne KI überspringen,
  möglicherweise unscharfe melden – im Fenster „Problemfotos“ mit Vorschau, Neu taggen, Abhaken und Papierkorb.
- **Gesichtserkennung (lokal):** lernt aus den Namen, die in digiKam vergeben wurden, schlägt dieselben Personen in
  neuen Fotos vor und schreibt bestätigte Namen als Gesichtsbereich und Personen-Tag so, wie digiKam sie liest –
  mit dem ganzen Foto im Blick, mit Sicherung, ohne Grafikkarte.
- **Ordner-Angaben:** feste Tags und bekannter Aufnahmeort für einen Ordner samt Unterordnern – auch als Hinweis
  an die KI.
- **Bessere Schlagwörter:** Rechtschreibprüfung neuer Tags (Windows-Wörterbuch), Grundformen, Anlass aus dem
  Ordnernamen, eigene Synonyme auf Wunsch auch für vorhandene Tags.
- **Hilfe im Programm:** Links zu Anleitung und Release-Notes, „Nach Updates suchen“ (nur auf Klick).

## Schnellstart (Windows)

1. Unter **Releases** die Datei `Foto_tagger_V26.11.24_Windows.zip` herunterladen und entpacken.
   `Foto_tagger.exe` und die Ordner `exiftool` und `modelle` müssen nebeneinander bleiben.
2. [LM Studio](https://lmstudio.ai) installieren, ein Bildmodell (Augen-Symbol) laden, z. B. *Qwen3 VL 8B Instruct*,
   und den lokalen Server starten (`http://localhost:1234/v1`).
3. `Foto_tagger.exe` starten, Bilderordner und Modell wählen, erst einen **Probelauf im Vergleichsmodus** machen.

Erste Schritte: **[Schnelleinstieg (PDF)](Schnelleinstieg_Foto_tagger_V26.11.24.pdf)** ·
Ausführlich: **[Anleitung (PDF)](Anleitung_Foto_tagger_V26.11.24.pdf)** ·
**[Release-Notes (Text)](Release_Notes_Foto_tagger_V26.11.24.txt)**

> Windows warnt beim ersten Start („Der Computer wurde durch Windows geschützt“), weil die Anwendung nicht
> signiert ist: *Weitere Informationen → Trotzdem ausführen*.

## Aus dem Quellcode starten oder selbst bauen

Voraussetzung: Python 3.12 (von python.org, mit tkinter).

```
pip install -r requirements-build.txt
python Foto_tagger_GUI.py
```

Die EXE baut `EXE_erstellen.bat` (mit PyInstaller) in den Ordner `dist`; ist ExifTool installiert
(`winget install OliverBetz.ExifTool`), wird es automatisch daneben gelegt. Am Ende: **S** = starten,
**O** = Ordner öffnen, **N** = beenden.

Die zwei Modelle der Gesichtserkennung sind wegen ihrer Größe nicht im Quellcode enthalten. Für die
Gesichtserkennung den Ordner `modelle` aus dem Windows-ZIP (Releases) neben die Quelldateien legen – oder die Dateien
`face_detection_yunet_2023mar.onnx` (MIT) und `face_recognition_sface_2021dec.onnx` (Apache 2.0) aus dem
[OpenCV-Modellzoo](https://github.com/opencv/opencv_zoo) in einen Ordner `modelle` legen. Ohne sie läuft alles außer
der Gesichtserkennung.

Tests (ohne LM Studio, verändern keine echten Fotos):

```
python tests\alle_tests.py
```

## Wichtig vor dem ersten Lauf

- **Probelauf** machen und die Sicherung eingeschaltet lassen – der Foto-Tagger schreibt in die Bilddateien.
- **digiKam und Foto-Tagger nicht gleichzeitig** laufen lassen (beide nutzen die Grafikkarte und die Dateien).
- Die „Gedächtnis“-Dateien (`Foto_tagger_KI_Tags.json` im Bilderordner, CSV-Berichte, Sicherungen,
  `%APPDATA%\Foto_tagger`) nicht löschen – Details in der Anleitung.

## Weitere Screenshots

| | |
|---|---|
| ![Gesichter](docs/bilder/reiter_gesichter.png) | ![Schlagwörter](docs/bilder/reiter_schlagwoerter.png) |
| ![KI-Einstellungen](docs/bilder/reiter_ki.png) | ![Sicherungen](docs/bilder/reiter_sicherungen.png) |
| ![Ordner bereinigen](docs/bilder/reiter_dateinamen.png) | ![Metadaten schreiben](docs/bilder/reiter_metadaten.png) |

## Lizenz und Quellen

- Foto-Tagger: **MIT-Lizenz** – siehe [LICENSE](LICENSE). Ohne Gewährleistung.
- Mitgelieferte Fremdbausteine (Python, Tcl/Tk, openai, Pillow, geopy, numpy, onnxruntime, PyInstaller-Bootloader,
  ExifTool u. a.) stehen unter ihren eigenen Lizenzen – siehe [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
- Gesichter-Modelle aus dem OpenCV-Modellzoo: YuNet (MIT) und SFace (Apache 2.0), Lizenztexte im Ordner `modelle`.
- [ExifTool](https://exiftool.org) von Phil Harvey liest und schreibt die Metadaten.
- Ortsdaten © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright) (Nominatim, höchstens eine
  Anfrage pro Sekunde).
- LM Studio und die KI-Modelle sind nicht enthalten und werden von jedem selbst heruntergeladen; es gelten deren
  Lizenzen.

## Entstehung

- Der Foto-Tagger wurde mit KI-Unterstützung entwickelt (Programmierung, Tests, Fehlersuche und Code-Prüfung durch
  mehrere KI-Assistenten). Planung, Erprobung an echten Fotos und alle Entscheidungen liegen beim Herausgeber.
- Der Foto-Tagger ist ein unabhängiges Open-Source-Projekt und nicht mit anderen Programmen ähnlichen Namens verbunden.
