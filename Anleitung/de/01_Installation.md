# Fotiqueta – Einrichten

*Teil 01 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Was wird benötigt?

| Bestandteil | Wozu | Woher |
|---|---|---|
| **Fotiqueta-Paket** (`Fotiqueta.exe` + Ordner `exiftool` und `modelle`) | Das Programm mit Oberfläche. ExifTool zum Lesen und Schreiben der Bilddaten und die zwei Modelle der Gesichtserkennung sind enthalten. | Windows-ZIP von GitHub (Releases) |
| **LM Studio** (oder Ollama) | Führt das KI-Modell lokal aus. Ohne KI-Server gehen Gesichter, Haustiere, Tag-Editor und Werkzeuge trotzdem (siehe unten). | lmstudio.ai bzw. ollama.com (kostenlos) |
| **Ein Bild-KI-Modell** (Vision) | Das „Gehirn“, das die Fotos ansieht. Empfohlen: **qwen3-vl-8b-nsfw-caption-v4.5** (sachlich, rät keine Tierarten) oder **vision-deepresearch-8b** (liest Schrift und Etiketten am besten) – Begründung in [KI & Kontext, Modelle, Technik](10_KI.md). | im KI-Server herunterladen (LM Studio: „Erkunden“, Ollama: `ollama pull …`) |
| *Fotoverwaltung* (optional) | Fotiqueta braucht keine – die Tags stehen in den Fotos. Wer eine nutzt (z. B. digiKam oder Lightroom), sieht dort alles ([Ihre Fotoverwaltung](13_digiKam.md)). | z. B. digikam.org |

**Hardware**

| | Empfohlen | Hinweis |
|---|---|---|
| Betriebssystem | Windows 10/11, 64 Bit | |
| Grafikkarte | mindestens 8 GB Grafikspeicher – NVIDIA, AMD oder Intel Arc (alles, was LM Studio bzw. Ollama unterstützt) | Mit 8 GB auf NVIDIA rund 3 bis 5 Sekunden je Foto. Ohne passende Grafikkarte deutlich langsamer. Die Gesichtserkennung braucht keine Grafikkarte (etwa 0,3 s je Foto auf dem Prozessor). |
| Arbeitsspeicher | 16 GB | |
| Speicherplatz | rund 8 GB für KI-Server und Modell | dazu Platz für die Sicherungen (so groß wie die geänderten Fotos) |
| Bildschirm | ab 1.366 × 768 bei 100 % Windows-Skalierung; Full HD mit 100 % oder 125 % | Bei kleinen Laptops mit hoher Skalierung siehe unten „Bildschirm und Windows-Skalierung“. |

## Herunterladen, entpacken, starten

Fotiqueta wird **nicht installiert**: ZIP herunterladen, entpacken, `Fotiqueta.exe` starten – fertig. Python oder
andere Werkzeuge braucht es dafür nicht.

**Schritt 1 – Herunterladen und entpacken.** Auf der GitHub-Seite des Projekts unter **Releases** die Datei
`Fotiqueta_V…_Windows.zip` herunterladen und an einen beliebigen Ort entpacken, z. B.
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
Windows geschützt“): *Weitere Informationen → Trotzdem ausführen*. Oben rechts neben **Auswählen …** müssen zwei grüne
Schilder stehen: **LM Studio · N Modelle** und **ExifTool 13.xx**; ist eines rot, den Server starten, **Auswählen …**
klicken und **Übernehmen** – Fotiqueta fragt dann neu nach. Im Feld **KI-Modell** das Bild-Modell wählen – fertig.

**Beim allerersten Start** fragt ein kleines Fenster **„Sprache · Language · Idioma“** nach der Programmsprache
(Deutsch, English, Español; vorgeschlagen ist die Sprache von Windows). Bei neuen Installationen folgt die **Sprache
der Tags** dieser Wahl (Häkchen „Sprache der Tags folgt der Programmsprache“ unter **Technik & System › Programm**);
später lässt sich beides getrennt ändern ([KI & Kontext](10_KI.md), „Sprache der Tags“). Danach kommen zwei kurze
Fragen: ein Tipp, die Dateinamen vor dem ersten Taggen unter
„Ordner bereinigen“ aufzuräumen ([Ordner bereinigen](12_Ordner_bereinigen.md)), und ob Fotiqueta ins
**Startmenü** und auf den **Desktop** soll („Beides anlegen“, „Nur Startmenü“, „Nur Desktop“ oder „Nicht anlegen“). Beides
lässt sich später jederzeit unter **Technik & System › Programm** anlegen und wieder entfernen: Je ein Knopf wechselt
zwischen „… anlegen“ und „… entfernen“. Entfernt wird nur die Verknüpfung, nie das Programm. Nach dem Wechsel auf eine neue
Version fragt Fotiqueta beim ersten Start, ob die Verknüpfungen auf die neue EXE umgestellt werden sollen. Es kann immer nur **ein** Fotiqueta-Fenster offen sein – ein zweiter Start holt
das offene Fenster nach vorne.

## Bildschirm und Windows-Skalierung

Das Fenster braucht bei 100 % Windows-Skalierung etwa **1.240 Bildpunkte Breite** (Englisch 1.210, Spanisch 1.280).
Mit Skalierung wird es entsprechend breiter: bei 125 % etwa 1.600, bei 150 % etwa 1.900 Bildpunkte.

| Bildschirm | Skalierung | Passt? |
|---|---|---|
| 1.366 × 768 | 100 % | ja (Seiten lassen sich in der Höhe rollen) |
| 1.920 × 1.080 (Full HD) | 100 % oder 125 % | ja |
| 1.920 × 1.080 (Full HD) | 150 % (bei vielen 13- und 14-Zoll-Laptops voreingestellt) | knapp: Deutsch und Englisch passen, auf Spanisch fehlen einige Bildpunkte |
| 2.560 × 1.440 und größer | bis 150 % | ja |
| 2.560 × 1.600 | 200 % | knapp |

**Passt es nicht ganz,** die Skalierung eine Stufe kleiner stellen: **Windows-Einstellungen › System › Bildschirm ›
Skalierung**, z. B. 150 % → 125 %. Lange Erklärungen brechen bei schmalem Fenster um; schmaler als nötig lässt sich
das Fenster nicht ziehen, damit kein Knopf verschwindet.

## KI-Server: LM Studio, Ollama oder ohne KI

Oben neben dem KI-Modell mit **Auswählen …** (oder unter **Technik & System › KI-Server**) wählen Sie, womit
Fotiqueta die Fotos verschlagwortet:

| Auswahl | Wann | Einrichten |
|---|---|---|
| **LM Studio** (Vorgabe) | Mit Oberfläche zum Suchen und Laden von Modellen; die Modellempfehlungen dieser Anleitung beziehen sich darauf. | Wie oben beschrieben; Adresse `http://127.0.0.1:1234/v1`. |
| **Ollama** | Schlank, läuft im Hintergrund, Modelle per Befehl. | Ollama installieren (Befehl unten), ein Bild-Modell holen, z. B. `ollama pull qwen3-vl:8b-instruct`, in den Ollama-Einstellungen die Kontextlänge auf etwa 8192 stellen. Fotiqueta schlägt beim Wechsel die Adresse `http://127.0.0.1:11434/v1` vor. |
| **Ohne KI** | Nur Gesichter, Haustiere, Tag-Editor, Ordner-Angaben, Ordner bereinigen, Sicherungen – ohne automatisches Taggen. | Nichts. Statt der Modellauswahl steht grau „Ohne KI – kein Modell nötig“, das Schild daneben ist grau, unter „Fotos taggen“ geht nur „Nur analysieren“ – keine Fehlermeldungen, weil kein Modell da ist. |

**Andere lokale KI-Server** mit OpenAI-kompatibler Schnittstelle gehen meist auch. Ausprobiert mit **Magnitude**: als
KI-Server „LM Studio“ wählen, unter „Technik & System“ die Adresse `http://127.0.0.1:10100/inference/v1` eintragen, dann
**Auswählen …** und das Modell wählen. Die Anzeige heißt weiter „LM Studio“, und auch reine Textmodelle können in der
Liste stehen – nehmen Sie eines, das Bilder versteht. LM Studio bleibt der empfohlene Weg.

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
2. **Auf dem neuen Rechner:** Fotiqueta wie oben entpacken und starten, dann **Alles importieren …** und die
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
| alle Einstellungen (auch eigene Synonyme, unerwünschte und geschützte Tags, KI-Regeln) | Fensterposition, Startmenü-Eintrag und Desktop-Verknüpfung (passen nur zum alten Rechner) |
| alle Bibliotheken (Textdateien aller Sprachen, auch selbst ergänzte) | Rückgängig-Protokolle von „Ordner bereinigen“ |
| Einstellungen des Tag-Editors (z. B. Kachelgröße) | automatische Einstellungs-Sicherungen |
| die Tier-Daten (gelernte Haustiere, Funde und Entscheidungen je Ordner) | die Sicherungen der Läufe (meist sehr groß – bei Bedarf den Sicherungsordner selbst kopieren) |
| auf Wunsch: die Gesichter-Daten | |

**Was mit den Fotos mitwandert:** KI-Protokoll, Berichte, Ordner-Angaben und die Problemfotos liegen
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

## Programm selbst bauen

Nur nötig, wenn Sie den Programmcode ändern oder die EXE selbst erzeugen möchten – alles dazu steht im Teil
[Für Experten](16_Fuer_Experten.md).

---
