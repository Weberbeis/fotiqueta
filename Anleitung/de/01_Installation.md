# Fotiqueta – Installation

*Teil 01 der Anleitung · Stand: Version V26.12.01 · zurück zur [Übersicht](00_Uebersicht.md)*

## Was wird benötigt?

| Bestandteil | Wozu | Woher |
|---|---|---|
| **Fotiqueta-Paket** (`Fotiqueta.exe` + Ordner `exiftool` und `modelle`) | Das Programm mit Oberfläche. ExifTool zum Lesen und Schreiben der Bilddaten und die zwei Modelle der Gesichtserkennung sind enthalten. | Windows-ZIP von GitHub (Releases) |
| **LM Studio** (oder Ollama) | Führt das KI-Modell lokal aus. Ohne KI-Server gehen Gesichter, Haustiere, Tag-Editor und Werkzeuge trotzdem (siehe unten). | lmstudio.ai bzw. ollama.com (kostenlos) |
| **Ein Bild-KI-Modell** (Vision) | Das „Gehirn“, das die Fotos ansieht. Empfohlen: **qwen3-vl-8b-nsfw-caption-v4.5** (sachlich, rät keine Tierarten) oder **vision-deepresearch-8b** (liest Schrift und Etiketten am besten) – Begründung in [KI & Kontext, Modelle, Technik](10_KI.md). | im KI-Server herunterladen (LM Studio: „Erkunden“, Ollama: `ollama pull …`) |
| *Python 3.14* (optional) | Nur zum Selbstbauen oder zum Start ohne EXE. | python.org |
| *Fotoverwaltung* (optional) | Fotiqueta braucht keine – die Tags stehen in den Fotos. Wer eine nutzt (z. B. digiKam oder Lightroom), sieht dort alles ([digiKam & andere Fotoprogramme](13_digiKam.md)). | z. B. digikam.org |

**Hardware**

| | Empfohlen | Hinweis |
|---|---|---|
| Betriebssystem | Windows 10/11, 64 Bit | |
| Grafikkarte | mindestens 8 GB Grafikspeicher – NVIDIA, AMD oder Intel Arc (alles, was LM Studio bzw. Ollama unterstützt) | Mit 8 GB auf NVIDIA rund 3 bis 5 Sekunden je Foto. Ohne passende Grafikkarte deutlich langsamer. Die Gesichtserkennung braucht keine Grafikkarte (etwa 0,3 s je Foto auf dem Prozessor). |
| Arbeitsspeicher | 16 GB | |
| Speicherplatz | rund 8 GB für KI-Server und Modell | dazu Platz für die Sicherungen (so groß wie die geänderten Fotos) |

## Installation Schritt für Schritt (fertiges Paket)

Python wird **nicht** benötigt.

**Schritt 1 – Paket entpacken.** Das Windows-ZIP an einen beliebigen Ort entpacken, z. B.
`C:\Programme_eigene\Fotiqueta`. Darin liegen `Fotiqueta.exe`, die Ordner `exiftool` und `modelle`, der Ordner
`Anleitung` (je Sprache ein Unterordner: deutsch `Anleitung\de`, englisch `en`, spanisch `es`; Einstieg jeweils
`00_Uebersicht.pdf`) und die Release-Notes – **EXE und die Ordner müssen nebeneinander
bleiben**.

**Schritt 2 – LM Studio installieren.** Auf lmstudio.ai die Windows-Version herunterladen und installieren. Die
Oberfläche lässt sich unter Einstellungen → Allgemein auf Deutsch umstellen.

**Schritt 3 – Bild-KI-Modell herunterladen.** In LM Studio unter **Erkunden** nach *qwen3-vl-8b-nsfw-caption*
suchen (Alternative: *vision-deepresearch-8b*; beide sind Qwen3-VL-Modelle mit 8 Milliarden Parametern). Eine Variante
wählen, die etwa **2 GB kleiner als der Grafikspeicher** ist (bei 8 GB z. B. „Q3_K_S“ mit rund 6 GB). Größere Modelle
sind nicht besser – im Test erfanden sie mehr und waren deutlich langsamer.

> **Wichtig: das Augen-Symbol.** Nur Modelle mit dem Augen-Symbol (Vision) können Bilder ansehen.
> **Embedding-Modelle** (Name enthält „embedding“) und reine Text-Modelle blendet Fotiqueta in der Modellauswahl aus.

**Schritt 4 – Modell einstellen** (Bibliothek → Zahnrad beim Modell):

| Einstellung | Empfehlung | Warum |
|---|---|---|
| Context Length | 8192 | Reicht für Anfrage, Bild und Antwort. |
| GPU Offload | maximal | Das ganze Modell läuft auf der Grafikkarte. |
| Max Concurrent Predictions | **1** | Fotiqueta schickt immer nur ein Bild. Höhere Werte machen alles deutlich langsamer (im Test 25 statt 4 s je Foto). |
| Flash Attention | an | Spart Grafikspeicher. |
| Temperature | egal | Fotiqueta gibt die Temperatur selbst vor ([KI & Kontext, Modelle, Technik](10_KI.md)). |

**Schritt 5 – Lokalen Server starten.** Unter **API für lokale Modelle**: Lokaler API-Server **an**, Port 1234,
„Modelle bei Bedarf laden“ an. Fotiqueta spricht den Server unter `http://127.0.0.1:1234/v1` an (schneller als
`localhost`, das unter Windows bei jeder Verbindung rund zwei Sekunden verlieren kann).

**Schritt 6 – Modell laden.** Unter **Geladene Instanzen** muss das Modell mit „Geladen“ stehen.

**Schritt 7 – Fotiqueta starten.** `Fotiqueta.exe` doppelklicken. Warnt Windows („Der Computer wurde durch
Windows geschützt“): *Weitere Informationen → Trotzdem ausführen*. Oben rechts neben **Prüfen** müssen zwei grüne
Schilder stehen: **LM Studio · N Modelle** und **ExifTool 13.xx**; ist eines rot, den Server starten und **Prüfen**
klicken. Im Feld **KI-Modell** das Bild-Modell wählen – fertig.

**Beim allerersten Start** fragt ein kleines Fenster **„Sprache · Language · Idioma“** nach der Programmsprache
(Deutsch, English, Español; vorgeschlagen ist die Sprache von Windows). Bei neuen Installationen folgt die **Sprache
der Tags** dieser Wahl (Häkchen „Sprache der Tags folgt der Programmsprache“ unter **Technik & System › Programm**);
später lässt sich beides getrennt ändern ([KI & Kontext](10_KI.md), „Sprache der Tags“). Danach kommen zwei kurze
Fragen: ein Tipp, die Dateinamen vor dem ersten Taggen unter
„Ordner bereinigen“ aufzuräumen ([Ordner bereinigen](12_Ordner_bereinigen.md)), und ob eine **Desktop-Verknüpfung**
angelegt werden soll. Die Verknüpfung lässt sich später jederzeit unter **Technik & System › Programm ›
Desktop-Verknüpfung anlegen** nachholen; nach dem Wechsel auf eine neue Version zeigt sie auf die neue EXE, sobald Sie
diese einmal starten und zustimmen. Es kann immer nur **ein** Fotiqueta-Fenster offen sein – ein zweiter Start holt
das offene Fenster nach vorne.

## KI-Server: LM Studio, Ollama oder ohne KI

Unter **Technik & System › KI-Server** wählen Sie, womit Fotiqueta die Fotos verschlagwortet:

| Auswahl | Wann | Einrichten |
|---|---|---|
| **LM Studio** (Vorgabe) | Mit Oberfläche zum Suchen und Laden von Modellen; die Modellempfehlungen dieser Anleitung beziehen sich darauf. | Wie oben beschrieben; Adresse `http://127.0.0.1:1234/v1`. |
| **Ollama** | Schlank, läuft im Hintergrund, Modelle per Befehl. | Ollama installieren (Befehl unten), ein Bild-Modell holen, z. B. `ollama pull qwen3-vl:8b-instruct`, in den Ollama-Einstellungen die Kontextlänge auf etwa 8192 stellen. Fotiqueta schlägt beim Wechsel die Adresse `http://127.0.0.1:11434/v1` vor. |
| **Ohne KI** | Nur Gesichter, Haustiere, Tag-Editor, feste Tags & Ort, Ordner bereinigen, Sicherungen – ohne automatisches Taggen. | Nichts. Die Modellauswahl ist ausgegraut, oben steht grau „KI aus“, unter „Fotos taggen“ geht nur „Nur analysieren“ – keine Fehlermeldungen, weil kein Modell da ist. |

**Ollama installieren** (offizieller Weg, in PowerShell; danach prüft `ollama --version` die Installation):

```
irm https://ollama.com/install.ps1 | iex
```

Bei **Ollama** zeigt Fotiqueta nur Modelle mit Bildverständnis. Denk-Modelle (z. B. `qwen3-vl:8b` ohne „-instruct“)
schaltet Fotiqueta auf „ohne Nachdenken“ – nehmen Sie trotzdem lieber die „-instruct“-Variante (im Test brauchte die
Denk-Variante über 6.000 Tokens für ein Foto, ohne zu antworten). Ältere Bild-Modelle wie `llava:7b` laufen zwar,
sind aber ungeeignet: Im Test verloren sie sich bei 4 von 14 Fotos in endlosen Wortlisten, schrieben englische Wörter
und erfanden Gegenstände. LM Studio und Ollama nicht gleichzeitig mit geladenen
Modellen laufen lassen – beide teilen sich den Grafikspeicher.

## Auf eine neue Version wechseln

Die neue Version wie oben entpacken und `Fotiqueta.exe` starten. Ihre Einstellungen, Bibliotheken, Gesichter- und
Tier-Daten liegen in `%APPDATA%\Fotiqueta` und gelten weiter; was zu den Fotos gehört (KI-Protokoll, Berichte, feste
Tags & Ort), liegt ohnehin in den Fotoordnern.

**Neue Vorgaben:** Manchmal bringt eine neue Version eine bessere **Vorgabe** für eine Einstellung mit – zum Beispiel
nennt „Vorsilben entfernen“ jetzt „Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde“ statt nur „Parroquia“. Beim
ersten Start der neuen Version gleicht Fotiqueta das ab und meldet es im Fenster **„NEUE VORGABEN“**:

| Ihre Einstellung | Was passiert |
|---|---|
| nie selbst geändert (steht noch auf der alten Vorgabe) | Die neue Vorgabe gilt sofort. Die Meldung nennt alt → neu. |
| selbst geändert | Ihr Wert bleibt. Die Meldung fragt einmal: **Neue Vorgaben übernehmen** oder **Meine Werte behalten**. |
| Bilderordner, KI-Modell, Sicherungsordner, Foto-Bibliothek, ExifTool-Ordner | bleiben immer, wie sie sind. |

Vorher sichert Fotiqueta Ihre bisherigen Einstellungen automatisch; zurückholen lassen sie sich unter **Technik &
System › Programm › Einstellungen laden …** (die Sicherung liegt unter „Automatische Sicherungen öffnen“). Gefragt
wird je Vorgabe nur einmal. Bei den Bibliotheken (Synonyme, unerwünschte Tags, KI-Regeln …) kommen neue Einträge
ebenso dazu, ohne Ihre Änderungen anzutasten ([Schlagwörter und Bibliotheken](09_Schlagwoerter.md)).

**Bibliotheken je Sprache (ab dieser Version):** Jede Sprache der Tags hat einen eigenen Unterordner im
Bibliotheksordner (`de`, `en`, `es`). Beim ersten Start der neuen Version verschiebt Fotiqueta Ihre vorhandenen
Bibliotheken – auch selbst angelegte Zusatzdateien – in den Ordner `de`; die Endung „_Deutsch“ im Dateinamen fällt
dabei weg (`Synonyme_Deutsch.txt` → `de\Synonyme.txt`). Vorher legt es eine Sicherung
`Sicherung_vor_Sprachordnern_….zip` im Bibliotheksordner an. Das Protokoll meldet den Umzug einmal.

**Sprache und Rechtschreibung:** Die Rechtschreibprüfung nutzt das Wörterbuch von Windows in der Sprache der Tags. Für
Englisch oder Spanisch muss die Sprache in Windows installiert sein (**Windows-Einstellungen › Zeit und Sprache ›
Sprache und Region › Sprache hinzufügen**); fehlt sie, meldet Fotiqueta das einmal je Lauf und taggt trotzdem – nur
ohne Prüfung. Ein neu installiertes Wörterbuch wirkt ab dem nächsten Lauf, ohne Neustart.

## Auf einen neuen Rechner umziehen

Mit zwei Knöpfen unter **Technik & System › Programm** nehmen Sie alles mit, was Fotiqueta über Ihre Arbeit weiß:

1. **Auf dem alten Rechner:** **Alles exportieren (für neuen Rechner) …** – Fotiqueta fragt, ob die Gesichter-Daten
   mit sollen (siehe unten), und schreibt **eine ZIP-Datei** (Vorschlag `Fotiqueta_Export_JJJJ-MM-TT.zip` im Ordner
   „Downloads“). Diese Datei z. B. per USB-Stick mitnehmen.
2. **Auf dem neuen Rechner:** Fotiqueta wie oben installieren und starten, dann **Alles importieren …** und die
   ZIP-Datei wählen. Fotiqueta prüft die ganze Datei zuerst – ist sie beschädigt (z. B. nach dem Kopieren), ändert
   sich nichts. Der bisherige Stand des neuen Rechners wird vorher automatisch gesichert (`Vor_Import_…zip` unter
   „Automatische Sicherungen öffnen“, die letzten drei bleiben; Gesichter-Daten nur, wenn der Import sie ersetzt).
3. Fotiqueta nennt danach die Ordner aus den Einstellungen, die es auf dem neuen Rechner **nicht gibt** (z. B. der
   Bilderordner auf einem anderen Laufwerk). Diese einmal anpassen: Bilderordner oben, Foto-Bibliothek unter
   „Gesichter“, Sicherungsordner unter „Technik & System“ (dort hilft auch **Standard**).

> **Sicherheit:** Eingespielt werden nur Einstellungen, Bibliotheken als Textdateien, Gesichter- und Tier-Daten. Nicht
> übernommen werden der **ExifTool-Ordner** und eine **KI-Adresse, die nicht auf diesem Rechner liegt** – beides gilt
> für diesen Rechner (eine untergeschobene Datei könnte sonst ein fremdes Programm starten oder Fotos an einen fremden
> Server schicken). Fotiqueta nennt nach dem Import, was es deshalb nicht übernommen hat. Importieren Sie nur eigene
> Export-Dateien.

| In der Export-Datei | Nicht in der Export-Datei |
|---|---|
| alle Einstellungen (auch eigene Synonyme, unerwünschte und geschützte Tags, KI-Regeln) | Fensterposition und Desktop-Verknüpfung (passen nur zum alten Rechner) |
| alle Bibliotheken (Textdateien aller Sprachen, auch selbst ergänzte) | Rückgängig-Protokolle von „Ordner bereinigen“ |
| Einstellungen des Tag-Editors (z. B. Kachelgröße) | automatische Einstellungs-Sicherungen |
| die Tier-Daten (gelernte Haustiere, Funde und Entscheidungen je Ordner) | die Sicherungen der Läufe (meist sehr groß – bei Bedarf den Sicherungsordner selbst kopieren) |
| auf Wunsch: die Gesichter-Daten | |

**Was mit den Fotos mitwandert:** KI-Protokoll, Berichte, feste Tags & Ort je Ordner und die Problemfotos liegen
**in den Fotoordnern selbst** – kopieren Sie die Fotos wie gewohnt, kommt das alles mit.

**Gesichter-Daten:** Die Lernsammlung erspart auf dem neuen Rechner das erneute „Namen lernen“ – solange die
Foto-Bibliothek dort unter **demselben Pfad** liegt (Fotiqueta merkt sich die Fotos mit ihrem Pfad; liegt sie anders,
lernt das nächste „Namen lernen“ neu). Ebenso gelten gesuchte Gesichter und Ihre Entscheidungen je Bilderordner und
passen nur bei demselben Pfad, sonst sucht Fotiqueta einmal neu. Die Gesichter-Daten (Fingerabdrücke und
Gesichtsbilder) sind **biometrische Daten**: Deshalb kommen sie nur mit, wenn Sie es beim Export ausdrücklich wählen –
die Export-Datei dann sorgfältig aufbewahren und nicht weitergeben. „Lernsammlung und Gesichter-Daten löschen …“
entfernt auch die automatischen Sicherungen vor einem Import, die Gesichter-Daten enthalten.

**Tier-Daten:** Sie sind keine biometrischen Daten von Personen und kommen deshalb immer mit. Wie bei den Gesichtern
passen Funde und Entscheidungen nur bei demselben Pfad des Bilderordners.

> **Nur die Einstellungen?** „Einstellungen sichern …“ und „Einstellungen laden …“ speichern bzw. laden nur die
> Einstellungen als JSON-Datei (ohne Bibliotheken und Gesichter) – praktisch, um verschiedene Einstellungen
> auszuprobieren.

## Alternative: Programm selbst bauen (mit Python)

Nur nötig, um den Programmcode zu ändern oder die EXE neu zu erzeugen.

| Datei / Ordner | Inhalt |
|---|---|
| `Fotiqueta.py` | Startdatei der Oberfläche (klein; die Oberfläche selbst steckt in den `gui_*.py`). |
| `gui_*.py` | Die Oberfläche: Stil, Kopf und Seitenleiste, die Seiten (Fotos taggen, Gesichter, Haustiere, Sicherungen, Ordner bereinigen, Technik & System) und die Fenster Tag-Editor, Gesichter zuordnen, Tiere zuordnen und Problemfotos. |
| `Fotiqueta_kern.py` | Der eigentliche Ablauf: Verarbeitung der Fotos und eines Laufs. |
| `ft_*.py` | Die Bausteine des Kerns: Einstellungen, ExifTool, Sicherung, KI-Protokoll, Bibliotheken, Tags, Ort, KI, Bildprüfung, Problemfotos, Rechtschreibung, Gesichter, Haustiere, Ordner-Angaben, Tag-Editor, Desktop-Verknüpfung, Zahlen. |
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

> Vor dem Bauen die laufende `Fotiqueta.exe` schließen. Die Batch-Datei baut außerhalb von OneDrive, weil
> OneDrive sonst Dateien sperrt, und gleicht die Ordner `exiftool` und `modelle` in `dist` ab, statt sie zu löschen
> und neu anzulegen (sonst entstehen unter OneDrive Konfliktordner). Fehlen die Modelle in `dist\modelle`, bricht
> der Bau mit einer Meldung ab.

---
