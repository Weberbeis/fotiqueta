# Fotiqueta – Für Experten

*Teil 16 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

Für die Arbeit mit Fotiqueta brauchen Sie diesen Teil **nicht** – das fertige Programm aus dem Windows-ZIP genügt
([Einrichten](01_Installation.md)). Hier steht, was Entwickler und Neugierige wissen möchten: das Programm aus dem
Quellcode starten oder selbst bauen, die automatischen Tests und wie Sie sich am Projekt beteiligen.

## Programm selbst bauen (mit Python)

Nur nötig, um den Programmcode zu ändern oder die EXE neu zu erzeugen.

| Datei / Ordner | Inhalt |
|---|---|
| `Fotiqueta.py` | Startdatei der Oberfläche (klein; die Oberfläche selbst steckt in den `gui_*.py`). |
| `gui_*.py` | Die Oberfläche: Stil, Kopf und Seitenleiste, die Seiten (Fotos taggen, Gesichter, Haustiere, Sicherungen, Ordner bereinigen, Technik & System) und die Fenster Tag-Editor, Gesichter zuordnen, Tiere zuordnen und Problemfotos. |
| `Fotiqueta_kern.py` | Der eigentliche Ablauf: Verarbeitung der Fotos und eines Laufs. |
| `ft_*.py` | Die Bausteine des Kerns: Einstellungen, ExifTool, Sicherung, KI-Protokoll, Bibliotheken, Tags, Ort, KI, Bildprüfung, Problemfotos, Rechtschreibung, Gesichter, Haustiere, Ordner-Angaben, Tag-Editor, Desktop-Verknüpfung, Zahlen, Programm- und Inhaltssprache, Ausgabezeilen, Nacharbeiten, Alben, Lauf-Übersicht, Inhaltsverzeichnis, Beispielfotos. |
| `sprachen\de\`, `en\`, `es\` | Alle Programmtexte je Programmsprache (eine Datei je Seite bzw. Fenster); Hinweise für Übersetzer in `sprachen\LIESMICH.txt`. |
| `inhalt\de\`, `en\`, `es\` | Alles je Sprache der Tags: Anfrage an die KI, KI-Regeln, Hauptkategorien, eingebaute Listen (Synonyme, Marken, unerwünschte Wörter, Einzahl/Mehrzahl) und die Namen der Bibliotheken. |
| `modelle\` | Die Modelle der Gesichtserkennung (YuNet, SFace) und der Tiererkennung (NanoDet, DINOv2) samt Lizenztexten – der Bau legt sie neben die EXE. |
| `Fotiqueta.ico` | Das Programmsymbol (wird in die EXE eingebettet). |
| `foto_backups.py` | Logik der Seite „Sicherungen“. |
| `dateinamen_bereinigen.py` | Logik der Seite „Ordner bereinigen“. |
| `EXE_erstellen.bat` | Baut per Doppelklick die fertige Anwendung in den Ordner `dist`. |
| `requirements-build.txt` | Die erprobten Versionen der Python-Pakete für den Bau (openai, Pillow, geopy, numpy, onnxruntime, PyInstaller). |
| `tests\`, `Fotiqueta_Tests_komplett.py` | Automatische Tests (einzeln oder alle in einer Datei). |

1. **Python 3.14** von python.org installieren, „Add python.exe to PATH“ anhaken (nicht die Version aus dem
   Microsoft Store – dort fehlt tkinter).
2. Optional ExifTool installieren, damit es beim Bauen mitkommt: `winget install OliverBetz.ExifTool`
3. **EXE_erstellen.bat** doppelklicken. Ergebnis: Ordner `dist`. Die Meldung *Hidden import "tzdata" not found*
   beim Bauen ist harmlos. Der Bau dauert **etwa 3–5 Minuten**; im Schritt „[2/3] EXE bauen“ zeigt das Fenster
   lange nichts Neues – das ist normal. Die alte `Fotiqueta.exe` wird zu Beginn gelöscht, die neue erscheint erst
   ganz am Ende in `dist`. Am Ende fragt das Fenster: **S** = Fotiqueta gleich starten, **O** = Ordner `dist`
   öffnen, **N** = beenden. **Ohne Tastendruck schließt es sich nach 60 Sekunden von selbst** – liegt danach eine
   neue `Fotiqueta.exe` in `dist`, war der Bau erfolgreich. Bei einem Fehler bleibt das Fenster offen.
4. Ohne EXE: `pip install -r requirements-build.txt`, dann `python Fotiqueta.py`.

> **Feste Paketversionen:** `EXE_erstellen.bat` installiert genau die Versionen aus `requirements-build.txt` – der
> Bau bleibt so auch Monate später gleich. Für neuere Versionen die Nummern dort ändern, die Tests laufen lassen
> und einen Probelauf mit der neuen EXE machen.

> Vor dem Bauen die laufende `Fotiqueta.exe` schließen. Die Batch-Datei baut außerhalb synchronisierter
> Ordner, weil ein Sync-Programm sonst Dateien sperrt, und gleicht die Ordner `exiftool` und `modelle` in `dist` ab,
> statt sie zu löschen und neu anzulegen (sonst entstehen in synchronisierten Ordnern Konfliktordner). Fehlen die Modelle in `dist\modelle`, bricht
> der Bau mit einer Meldung ab.

## Modelle beim Start aus dem Quellcode

Die Modelle der Gesichts- und Tiererkennung sind wegen ihrer Größe nicht im Quellcode auf GitHub enthalten. Dafür den
Ordner `modelle` aus dem Windows-ZIP (Releases) neben die Quelldateien legen – oder die Dateien selbst in einen Ordner
`modelle` legen: `face_detection_yunet_2023mar.onnx` (MIT), `face_recognition_sface_2021dec.onnx` (Apache 2.0) und
`object_detection_nanodet_2022nov.onnx` (Apache 2.0) aus dem OpenCV-Modellzoo sowie eine int8-ONNX-Fassung von
DINOv2 small (Apache 2.0) als `dinov2_small_int8.onnx`. Ohne sie läuft alles außer der Gesichts- bzw. Tiererkennung.

## Automatische Tests

Die Tests brauchen keinen KI-Server und verändern keine echten Fotos – sie arbeiten in eigenen, vorübergehenden
Ordnern und mit eigenen Einstellungen:

```
py -3.14 tests\alle_tests.py
```

Am Ende stehen die Summe („Gesamt: … bestanden, 0 fehlgeschlagen“), bei Fehlern die betroffenen Prüfungen und unter
„Zur Info:“ Messwerte, z. B. die Mindestbreite des Fensters je Sprache mit dem Wert des letzten Laufs. Einzelne
Testdateien lassen sich auch direkt starten; sie lesen dann aber Ihre echten Einstellungen (z. B. die
Programmsprache) – für ein verlässliches Ergebnis immer `alle_tests.py` verwenden.

**Auf GitHub** laufen dieselben Tests bei jeder Änderung automatisch auf einem frischen Windows-Rechner; das Ergebnis
steht im Reiter **„Actions“** des Projekts. Die Modelle lädt der Testlauf dort von den Originalquellen und prüft sie
per SHA256-Prüfsumme.

## Rückmeldungen und Mitarbeit

- **Fehler melden oder Wünsche äußern:** auf GitHub unter **Issues** (mit Vorlagen für Fehlerberichte und Ideen).
- **Fragen und Erfahrungen:** unter **Discussions**.
- **Sicherheitslücken** bitte nicht öffentlich, sondern über **Security › Report a vulnerability** melden.

Bitte keine Fotos mit erkennbaren Personen oder andere private Daten anhängen.

---
