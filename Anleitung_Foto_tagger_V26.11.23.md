# Foto-Tagger V26.11.23

**Installations- und Bedienungsanleitung – Schritt für Schritt**

> **Alles läuft lokal auf deinem Rechner.** Das ist der Hauptgrund, warum es den Foto-Tagger gibt: Kein Foto,
> keine Beschreibung und kein Tag verlässt den PC – es gibt keine Cloud, kein Konto und keine Gebühren.
> **Einzige Ausnahme:** Ist die Ortsauflösung eingeschaltet, werden die GPS-Koordinaten (nicht die Fotos) an
> OpenStreetMap geschickt, um den Ortsnamen zu erfahren. Wer das nicht möchte, schaltet sie ab.

---

## Inhalt

1. [Wozu der Foto-Tagger da ist](#wozu-der-foto-tagger-da-ist)
2. [Was wird benötigt?](#1-was-wird-benötigt)
3. [Installation Schritt für Schritt](#2-installation-schritt-für-schritt-fertiges-paket)
4. [Programm selbst bauen (mit Python)](#3-alternative-programm-selbst-bauen-mit-python)
5. [Die Oberfläche – alle Funktionen erklärt](#4-die-oberfläche--alle-funktionen-erklärt)
6. [Bibliotheken](#5-bibliotheken)
7. [digiKam und der Foto-Tagger](#6-digikam-und-der-foto-tagger)
8. [Empfohlener Arbeitsablauf](#7-empfohlener-arbeitsablauf)
9. [Gleichbleibende Ergebnisse und Modellwechsel](#8-gleichbleibende-ergebnisse-und-modellwechsel)
10. [Ergebnisse prüfen](#9-ergebnisse-prüfen)
11. [Rückgängig machen](#10-rückgängig-machen)
12. [Das „Gedächtnis“ – Dateien, die nicht gelöscht werden dürfen](#11-das-gedächtnis--dateien-die-nicht-gelöscht-werden-dürfen)
13. [Fehlerbehebung](#12-fehlerbehebung)
14. [Lizenz, Haftung und Quellen](#13-lizenz-haftung-und-quellen)
15. [Anhang: Getestete Modelle](#anhang-getestete-modelle)

---

## Wozu der Foto-Tagger da ist

Eine große Fotosammlung ist nur so gut wie ihre Suche. Wer Tausende Bilder hat, findet „den Hund am Strand“
nur dann schnell wieder, wenn die Fotos **verschlagwortet** sind – also passende Stichwörter (Tags) und eine
kurze Beschreibung tragen. Von Hand ist das bei vielen Bildern kaum zu schaffen.

Der Foto-Tagger erledigt das automatisch: Ein **KI-Modell, das Bilder verstehen kann**, schaut sich jedes Foto an
und schlägt Stichwörter und eine kurze deutsche Beschreibung vor. Der Foto-Tagger prüft und bereinigt diese
Vorschläge und schreibt sie **direkt in die Bilddatei** (Standardfelder XMP und IPTC). Damit sind die Tags in
digiKam, in der Windows-Suche und in vielen Bildbetrachtern sichtbar – und bleiben beim Kopieren erhalten.

Zusätzlich räumt der Reiter „Ordner bereinigen“ unschöne Namen wie `IMG_1234 (1).jpg` auf und entfernt alte
CSV-Berichte, und der Reiter „Sicherungen“ macht ganze Läufe rückgängig.

### Was er genau macht

| Schritt | Was passiert |
|---|---|
| 1 Bestandsaufnahme | Alle Fotos (JPG, PNG, WebP) im gewählten Ordner und allen Unterordnern werden eingelesen – mit vorhandenen Tags, Beschreibung, Personen, Aufnahmezeit und GPS-Position. |
| 2 KI-Analyse | Eine verkleinerte Kopie jedes Fotos geht an das KI-Modell auf deinem Rechner. Mitgeschickt werden die Aufnahmezeit (für die Tageszeit) und die vorhandenen eigenen Tags (damit die KI nur ergänzt). |
| 3 Bereinigen | Füllwörter fliegen raus, Begriffe werden vereinheitlicht („Hunde“ → „Hund“), Marken bekommen ihre offizielle Schreibweise, allgemeine Begriffe neben genaueren werden weggelassen („Fahrzeug“ neben „LKW“), Einzahl/Mehrzahl und Schreibweise werden an deine eigenen Tags angeglichen. |
| 4 Ort | Hat das Foto GPS-Daten, werden Ort, Bundesland und Land ermittelt und als Tags ergänzt (optional, OpenStreetMap). |
| 5 Sichern und schreiben | Vor dem Schreiben wird der bisherige Stand des Fotos gesichert (je Lauf). Dann werden Tags, Beschreibung und Ortsfelder geschrieben. Das Änderungsdatum der Datei bleibt erhalten. |
| 6 Merken und Bericht | Ein Protokoll merkt sich, welche Tags von der KI stammen und mit welchem Modell – so können sie später gezielt ersetzt werden. Am Ende entsteht ein Bericht als CSV-Datei. |

### Was dabei geschützt ist

| Bleibt immer erhalten | Wird ergänzt oder ersetzt |
|---|---|
| deine eigenen Tags und alle digiKam-Tags | neue KI-Tags und Ortsnamen |
| Personennamen (Gesichtserkennung) | eine Beschreibung, wo noch keine ist |
| eigene Beschreibungen | auf Wunsch: eine früher vom Foto-Tagger geschriebene Beschreibung |
| Bildinhalt und Qualität | bei einem erneuten Lauf: nur die früher von der KI gesetzten Tags |
| das Änderungsdatum der Datei | |

---

## 1. Was wird benötigt?

| Bestandteil | Wozu | Woher |
|---|---|---|
| **Foto-Tagger-Paket** (`Foto_tagger.exe` + Ordner `exiftool`) | Das Programm mit Oberfläche. ExifTool zum Lesen und Schreiben der Bilddaten ist enthalten. | Ordner `dist` im Paket |
| **LM Studio** | Führt das KI-Modell lokal aus. | lmstudio.ai (kostenlos) |
| **Ein Bild-KI-Modell** (Vision) | Das „Gehirn“, das die Fotos ansieht. Empfohlen: **qwen3-vl-8b-instruct**. | in LM Studio herunterladen |
| *Python 3.12* (optional) | Nur zum Selbstbauen oder zum Start ohne EXE. | python.org |
| *digiKam* (optional) | Bildverwaltung, in der die Tags besonders gut genutzt werden können (Kapitel 6). | digikam.org |

**Hardware**

| | Empfohlen | Hinweis |
|---|---|---|
| Betriebssystem | Windows 10/11, 64 Bit | |
| Grafikkarte | mindestens 8 GB Grafikspeicher – NVIDIA, AMD oder Intel Arc (alles, was LM Studio unterstützt) | Mit 8 GB auf NVIDIA rund 3 bis 5 Sekunden je Foto. Ohne passende Grafikkarte deutlich langsamer. |
| Arbeitsspeicher | 16 GB | |
| Speicherplatz | rund 8 GB für LM Studio und Modell | dazu Platz für die Sicherungen (so groß wie die geänderten Fotos) |

---

## 2. Installation Schritt für Schritt (fertiges Paket)

Python wird **nicht** benötigt.

**Schritt 1 – Paket kopieren.** Den Ordner `dist` an einen beliebigen Ort legen, z. B.
`C:\Programme_eigene\Foto-Tagger`. Darin liegen `Foto_tagger.exe` und der Ordner `exiftool` – **beide müssen
nebeneinander bleiben**.

**Schritt 2 – LM Studio installieren.** Auf lmstudio.ai die Windows-Version herunterladen und installieren. Die
Oberfläche lässt sich unter Einstellungen → Allgemein auf Deutsch umstellen.

**Schritt 3 – Bild-KI-Modell herunterladen.** In LM Studio unter **Erkunden** nach *Qwen3 VL 8B Instruct* suchen.
Eine Variante wählen, die etwa **2 GB kleiner als der Grafikspeicher** ist (bei 8 GB z. B. „Q3_K_S“ mit rund 6 GB).

> **Wichtig: das Augen-Symbol.** Nur Modelle mit dem Augen-Symbol (Vision) können Bilder ansehen.
> **Embedding-Modelle** (Name enthält „embedding“) sind ungeeignet – der Foto-Tagger blendet sie in der
> Modellauswahl aus.

**Schritt 4 – Modell einstellen** (Bibliothek → Zahnrad beim Modell):

| Einstellung | Empfehlung | Warum |
|---|---|---|
| Context Length | 8192 | Reicht für Anfrage, Bild und Antwort. |
| GPU Offload | maximal | Das ganze Modell läuft auf der Grafikkarte. |
| Max Concurrent Predictions | **1** | Der Foto-Tagger schickt immer nur ein Bild. Höhere Werte machen alles deutlich langsamer (im Test 25 statt 4 s je Foto). |
| Flash Attention | an | Spart Grafikspeicher. |
| Temperature | egal | Der Foto-Tagger gibt die Temperatur selbst vor (Kapitel 8). |

**Schritt 5 – Lokalen Server starten.** Unter **API für lokale Modelle**: Lokaler API-Server **an**, Basis-URL
`http://localhost:1234/v1`, „Modelle bei Bedarf laden“ an.

**Schritt 6 – Modell laden.** Unter **Geladene Instanzen** muss das Modell mit „Geladen“ stehen.

**Schritt 7 – Foto-Tagger starten.** `Foto_tagger.exe` doppelklicken. Warnt Windows („Der Computer wurde durch
Windows geschützt“): *Weitere Informationen → Trotzdem ausführen*. Oben muss grün **LM Studio: verbunden** und
**ExifTool: 13.xx** stehen; sonst Server starten und **Prüfen / Modelle laden** klicken. Im Feld **KI-Modell** das
Bild-Modell wählen – fertig.

---

## 3. Alternative: Programm selbst bauen (mit Python)

Nur nötig, um den Programmcode zu ändern oder die EXE neu zu erzeugen.

| Datei / Ordner | Inhalt |
|---|---|
| `Foto_tagger_GUI.py` | Die Oberfläche. |
| `Foto_tagger_kern.py` | Der eigentliche Foto-Tagger: Verarbeitung der Fotos und Ablauf eines Laufs. |
| `ft_*.py` | Die Bausteine des Kerns: Einstellungen, ExifTool, Sicherung, KI-Protokoll, Bibliotheken, Tags, Ort, KI, Bildprüfung. |
| `Entwicklungsverlauf.md` | Alle Änderungen Schritt für Schritt (Anlass, Änderung, Tests). |
| `foto_backups.py` | Logik des Reiters „Sicherungen“. |
| `dateinamen_bereinigen.py` | Logik des Reiters „Ordner bereinigen“ (Dateinamen bereinigen, alte Berichte aufräumen). |
| `EXE_erstellen.bat` | Baut per Doppelklick die fertige Anwendung in den Ordner `dist`. |
| `requirements-build.txt` | Die erprobten Versionen der Python-Pakete für den Bau (openai, Pillow, geopy, PyInstaller). |
| `tests\`, `Foto_tagger_Tests_komplett.py` | Automatische Tests (einzeln oder alle in einer Datei). |

1. **Python 3.12** von python.org installieren, „Add python.exe to PATH“ anhaken (nicht die Version aus dem
   Microsoft Store – dort fehlt tkinter).
2. Optional ExifTool installieren, damit es beim Bauen mitkommt: `winget install OliverBetz.ExifTool`
3. **EXE_erstellen.bat** doppelklicken. Ergebnis: Ordner `dist`. Die Meldung *Hidden import "tzdata" not found*
   beim Bauen ist harmlos. Am Ende fragt das Fenster: **S** = Foto-Tagger gleich starten, **O** = Ordner `dist`
   öffnen, **N** = beenden (nach 60 Sekunden automatisch). Bei einem Fehler bleibt es offen.
4. Ohne EXE: `pip install -r requirements-build.txt`, dann `python Foto_tagger_GUI.py`.

> **Feste Paketversionen:** `EXE_erstellen.bat` installiert genau die Versionen aus `requirements-build.txt` – der
> Bau bleibt so auch Monate später gleich. Für neuere Versionen die Nummern dort ändern, die Tests laufen lassen
> und einen Probelauf mit der neuen EXE machen.

> Vor dem Bauen die laufende `Foto_tagger.exe` schließen. Die Batch-Datei baut außerhalb von OneDrive, weil
> OneDrive sonst Dateien sperrt.

---

## 4. Die Oberfläche – alle Funktionen erklärt

Die Reiter folgen dem Arbeitsablauf: erst festlegen, **welche Fotos** wie bearbeitet werden, dann **was
geschrieben** wird, welche **Schlagwörter** entstehen und wie die **KI** arbeitet. Daneben stehen die Verwaltung der
**Sicherungen** und das **Bereinigen von Dateinamen**. Jeder Reiter ist in beschriftete Rahmen gegliedert. Zu jeder
Einstellung erscheint ein Hinweis, wenn die Maus darüber steht.

### 4.1 Kopfbereich

| Element | Zweck |
|---|---|
| Bilderordner / Durchsuchen | Ordner, der bearbeitet wird – **inklusive aller Unterordner**. |
| KI-Modell | Modell aus LM Studio. Nur Bild-Modelle; Embedding-Modelle werden nicht angezeigt. |
| Prüfen / Modelle laden | Testet die Verbindung zu LM Studio und ExifTool und aktualisiert die Modellliste. |
| **Einstellungen ▾** | *Einstellungen sichern …*, *Einstellungen laden …*, *Automatische Sicherungen öffnen*, *Bibliotheken öffnen*, *Alle Einstellungen zurücksetzen …* (sichert vorher automatisch; es werden höchstens 20 automatische Sicherungen aufgehoben). |
| Anleitung / Release Notes | Öffnet das jeweilige PDF neben dem Programm. Fehlt es, öffnet sich die Fassung im GitHub-Projekt im Browser. |
| Nach Updates suchen | Fragt nur auf Klick bei GitHub nach einer neueren Version und bietet an, die Release-Seite zu öffnen. Übertragen wird nur die Programmkennung, keine Fotos und keine Einstellungen. |

### 4.2 Reiter „Fotos taggen“

**Modus & Umfang**

| Einstellung | Wirkung / Empfehlung |
|---|---|
| **Normaler Durchlauf** | Die KI analysiert, Tags und Beschreibung werden geschrieben (mit Sicherung). |
| **Vergleichsmodus** | Die KI analysiert, die Ergebnisse landen nur in der CSV und in `_Modellvergleich_Uebersicht.csv`. **Die Fotos bleiben unverändert.** Je Modell einen Lauf machen. Darunter optional eine **Bezeichnung**, z. B. „ohne Vorlage“ – um Einstellungen mit demselben Modell zu vergleichen. |
| **Nur analysieren** | Zählt nur, welche Fotos schon Tags haben, und schreibt eine CSV. **Nichts wird verändert**, LM Studio wird nicht gebraucht. |
| Probelauf: nach [N] verarbeiteten Bildern stoppen | Gezählt werden tatsächlich bearbeitete Fotos (bzw. im Vergleichsmodus analysierte). |
| Am Ende den Rechner herunterfahren | Für lange Läufe über Nacht. Gilt **nur für den nächsten Lauf** (wird nicht gespeichert). Heruntergefahren wird nur nach einem normal beendeten Lauf – nicht, wenn Sie selbst *Stoppen* drücken – mit **2 Minuten Vorwarnung** und dem Knopf **Herunterfahren abbrechen** (danach erscheint die Zusammenfassung). Ergebnis und CSV-Bericht sind gespeichert; lädt OneDrive noch hoch, geht das beim nächsten Start weiter. |

**Welche Bilder überspringen?**

| Einstellung | Wirkung / Empfehlung |
|---|---|
| **Schon mit diesem KI-Modell getaggte Bilder überspringen** | Standard: an. Ein erneuter Lauf mit demselben Modell liefert nur andere, nicht bessere Tags. Mit einem neuen Modell werden die Fotos automatisch neu getaggt (Kapitel 8). Ausschalten, wenn geänderte Synonyme oder Regeln auf schon getaggte Fotos wirken sollen. |
| Alle bereits getaggten Bilder überspringen | Fotos mit Tags oder Beschreibung (auch aus digiKam) werden ausgelassen – Personen allein zählen nicht. Für Nachträge neuer Fotos. |
| Alle vom Foto_tagger bearbeiteten Bilder überspringen | Zum Fortsetzen nach einem Abbruch. |
| **Fast schwarze, weiße, einfarbige oder völlig unscharfe Bilder ohne KI überspringen** | Standard: an. Vor der KI wird jedes Foto kurz technisch geprüft. Versehentliche Aufnahmen (z. B. in der Tasche ausgelöst, Finger vor der Linse) bleiben unverändert, stehen am Ende unter „Bitte ansehen“ und zählen nicht als KI-Fehler. |
| **Möglicherweise unscharfe Bilder melden** + **Grenze** | Standard: an, Grenze 180. Unscharfe Fotos werden trotzdem getaggt, aber im CSV-Hinweis und unter „Bitte ansehen“ genannt – mit ihrem Schärfewert. Gewollte Unschärfe (Nebel, Nacht, Hintergrund) kann ebenfalls gemeldet werden. Höhere Grenze = mehr Meldungen. |

**Ortsdaten (GPS & OpenStreetMap)**

| Einstellung | Wirkung / Empfehlung |
|---|---|
| GPS-Koordinaten in Ortsnamen umwandeln | Ort, Bundesland, Land als Tags. **Sendet die Koordinaten an OpenStreetMap.** Aus = alles bleibt lokal. |
| Vorsilben aus Ortsnamen entfernen | Mit Komma getrennt, z. B. „Parroquia“: „Parroquia San José“ → „San José“. |
| Ortsauflösung abschalten nach Fehlern in Folge | Schutz bei Ausfall von OpenStreetMap (0 = nie). |

**Startleiste** (unter den Reitern „Fotos taggen“, „Metadaten schreiben“, „Schlagwörter“ und „KI-Einstellungen“):
**Start** (blau) und **Stoppen** (rot) – immer nur einer ist bedienbar. Stoppen beendet sauber nach dem aktuellen
Foto. Rechts **Ordner öffnen**, **Bericht öffnen**, **Vergleich öffnen**.

**Vor einem schreibenden Lauf** fragt der Foto-Tagger nach – oben steht farbig, ob gesichert wird, darunter
Sicherungsort, Ordner, Modell, Umfang und Ortsauflösung:
- **Sicherung an:** grüne Überschrift **„SICHERUNG IST AN“**, wohin gesichert wird und dass sich der ganze Lauf im
  Reiter „Sicherungen“ rückgängig machen lässt. Knöpfe **Starten** / **Abbrechen**.
- **Sicherung aus:** rote Überschrift **„ACHTUNG – SICHERUNG IST AUS!“** mit Warnsymbol: Ein Wiederherstellen ist
  danach **nicht** möglich. Gestartet wird nur mit dem rot beschrifteten Knopf **„Auf eigene Gefahr ohne Sicherung
  starten“** – vorausgewählt ist **Abbrechen**, ein versehentliches Enter startet also nicht.

**Am Ende jedes Laufs** erscheint eine Zusammenfassung: Dauer, Ergebnis (z. B. „Aktualisiert: 12,
Übersprungen: 3“), wie viele Fotos man sich ansehen sollte, ob und wie sich der Lauf rückgängig machen lässt, und
der Name des CSV-Berichts. Bei Fehlern, einem Abbruch oder ausgeschalteter Sicherung ist die Überschrift rot und mit
Warnsymbol. Knöpfe: **Bericht öffnen** (öffnet den CSV-Bericht dieses Laufs – dort stehen bei jedem Foto Status und
Hinweis, z. B. „möglicherweise unscharf“) und **OK** (vorausgewählt).

In den Reitern „Sicherungen“ und „Ordner bereinigen“ ist die Leiste
bewusst ausgeblendet – dort haben die Knöpfe des Reiters eine eigene Bedeutung.

**Platz für die Ausgabe:** Der Bereich der Reiter ist immer so hoch wie der gerade gewählte Reiter; der Rest des
Fensters gehört der Ausgabe. Die Grenze zwischen Reitern und Ausgabe (schmaler Balken über der Startleiste) lässt
sich mit der Maus verschieben; die gezogene Höhe merkt sich das Programm je Reiter bis zum Schließen. Beim **Start
eines Laufs werden die Reiter automatisch ausgeblendet**, damit die Ausgabe die ganze Höhe hat; nach dem Lauf kommen
sie zurück. Mit dem Knopf **„▲ Einstellungen ausblenden“ / „▼ Einstellungen einblenden“** in der Startleiste lässt
sich das jederzeit selbst umschalten – wer die Reiter selbst ausgeblendet hat, behält diese Ansicht auch nach dem Lauf.

### 4.3 Reiter „Metadaten schreiben“

| Rahmen | Einstellung | Wirkung / Empfehlung |
|---|---|---|
| Vorhandene Metadaten behandeln | Frühere KI-Tags ersetzen statt anhäufen | Bei einem neuen Lauf werden nur die früheren KI-Tags ausgetauscht. **Empfehlung: an.** |
| | Vom Foto-Tagger geschriebene Beschreibungen ersetzen | Für den Wechsel auf ein besseres Modell (Kapitel 8). Eigene oder in digiKam geänderte Beschreibungen bleiben immer. |
| | Alte KI-Tags aus früheren CSV-Berichten erkennen | Für Fotos aus sehr alten Versionen. |
| Datei- & Norm-Optionen | Unveränderte Bilder nicht neu schreiben | Schont OneDrive – kein erneuter Upload. |
| | Änderungsdatum der Dateien erhalten | Sortierung nach Datum bleibt. |
| | IPTC-Werte normgerecht kürzen | IPTC erlaubt nur begrenzte Längen; XMP behält den vollen Text. |
| Berichte | CSV-Bericht im Bilderordner speichern | `_Tagging_Auswertung_DATUM.csv`, im Vergleichsmodus `_Tagging_Vergleich_DATUM.csv` (Kapitel 9). |

### 4.4 Reiter „Schlagwörter“

| Rahmen | Einstellung | Wirkung / Empfehlung |
|---|---|---|
| Tag-Anzahl & Kontext | Mindestzahl / Gewünscht / Höchstzahl | Weniger als die Mindestzahl brauchbarer Tags = Foto bleibt unverändert („Übersprungen“). Gewünscht z. B. „4-6“ – weniger = weniger Vermutungen. Mehr als die Höchstzahl wird abgeschnitten. |
| | Vorhandene Tags des Bildes als Kontext an die KI geben | Die eigenen Tags gelten als richtig – die KI ergänzt nur (kein „Aal“ neben „Wels“). |
| | Ordnernamen als Hinweis auf Anlass und Ort an die KI geben | Standard: an. Die Ordner vom Bilderordner bis zum Foto gehen bereinigt mit – aus `Kinder_Firmung_20190518\Messe` wird „Kinder Firmung 2019 / Messe“ (Datum → Jahr, `_` → Leerzeichen; allgemeine Namen wie „Bilder“, „DCIM“, „100CANON“ entfallen; höchstens die letzten 4 Ordner). So erkennt die KI Anlässe und Orte, die man dem Bild allein nicht ansieht (Firmung, Hochzeit, Urlaubsziel). Vornamen aus Ordnernamen sollen weder Tag noch Beschreibung werden. Nicht jedes Modell hält sich daran, deshalb sichert das Programm ab: Mehrteilige KI-Tags nur aus Ordnerwörtern („Kinder Firmung“) fallen weg, „Firmung“ allein bleibt; ein Tippfehler eines längeren Ordnerworts („Firmaung“) wird korrigiert (Hinweis in der CSV). Einen Vornamen als einzelnen Tag kann das Programm nicht von einem Anlass unterscheiden – Vornamen am besten unter „Eigene unerwünschte Tags“ eintragen. Wirkung mit dem Vergleichsmodus prüfen (einmal an, einmal aus). |
| | Vorhandene Tags der KI als Vorlage geben / Höchstzahl Vorlage-Tags | Die häufigsten Begriffe deiner Sammlung gehen als Wortliste an die KI – in ihrer **häufigsten Schreibweise**. |
| | Einzahl/Mehrzahl an vorhandene Tags angleichen | „Lagerregale“ wird zu deinem „Lagerregal“, „Brett“ zu deinem „Bretter“ – nur auf Begriffe, die du schon verwendest. |
| | Allgemeine Begriffe weglassen, wenn ein genauerer da ist | Kein „Fahrzeug“ neben „LKW“, kein „Rohr“ neben „Kanalrohr“. Eigene Tags und Ortstags werden nie entfernt. |
| Vokabular & eigene Listen | Hauptkategorien | Die KI wählt daraus 1–2 Oberbegriffe, wenn sie eindeutig passen. Nennt sie mehr, bleiben die ersten 2. Schreibt sie fast nur die Liste ab (mindestens 4 Oberbegriffe, kaum etwas Konkretes), fragt der Foto-Tagger einmal ohne die Liste und mit der Bitte um konkrete Dinge nach; die ersten 2 Oberbegriffe bleiben dabei erhalten (Hinweis „Nachgefragt …“ in der CSV); hilft das nicht, steht das Foto unter „Bitte ansehen“. |
| | Eigene unerwünschte Tags | Zusätzlich zur Bibliothek – diese Wörter werden nie geschrieben, auch nicht als Teil eines mehrteiligen KI-Tags („Kinder Firmung“ fällt weg, wenn „Kinder“ unerwünscht ist; „Kinderzimmer“ bleibt). |
| | Eigene Synonyme | Eine Zeile pro Eintrag: `alt = neu`. Haben Vorrang vor den Bibliotheken und gelten genau so geschrieben, z. B. `homag = HOMAG`, auch wenn manche Fotos noch „Homag“ tragen. |
| | Bibliotheken | Anzahl der Einträge und Knopf **Bibliotheken öffnen** (Kapitel 5). |
| digiKam-Integration | KI-Tags auch in die digiKam-TagsList eintragen | Nur bei Fotos, die schon eine digiKam-TagsList haben. |
| | Eltern-Tag in digiKam | KI-Tags erscheinen darunter, z. B. „KI-Tags/Hund“ – leicht zu finden und gesammelt zu löschen. |
| | Vorhandene digiKam-Hierarchie nutzen | Statt „KI-Tags/Hund“ ein vorhandener Pfad wie „Tiere/Hund“. |

### 4.5 Reiter „KI-Einstellungen“

| Rahmen | Einstellung | Wirkung / Empfehlung |
|---|---|---|
| Verbindung & Bildvorbereitung | LM-Studio-Adresse | `http://localhost:1234/v1` |
| | Bildgröße für die KI | Längste Seite der Kopie für die KI (das Foto bleibt unverändert). 1024–1536 ist ein guter Bereich; 0 = Originalgröße. |
| | Aufnahmezeit an die KI geben | Hilft bei Sonnenaufgang/-untergang und Tag/Nacht. Eine Jahreszeit wird bewusst nicht abgeleitet. |
| | Sonnenauf-/-untergang mit der Uhrzeit abgleichen | Vormittags kein Sonnenuntergang, nachmittags kein Sonnenaufgang, 10–15 Uhr keines von beiden. |
| Inhaltliche KI-Regeln | Eigene Regeln für die KI | Zusätzlich zur Bibliothek `KI_Regeln_Deutsch.txt` – werden danach angehängt. Darunter Anzahl der Regeln und Knopf **Bibliotheken öffnen**. |
| Modell-Parameter & Technik | **Temperatur** | **0** (Standard, empfohlen) – Kapitel 8. |
| | Höchstlänge der KI-Antwort | In Tokens, inklusive Denktext. Bei „Antwort abgeschnitten“ erhöhen. |
| | Wartezeit pro Bild | Danach „Fehler KI“, der Lauf geht weiter. |
| | Abbruch nach KI-Fehlern in Folge | Bricht ab, wenn die KI mehrmals hintereinander nichts liefert. 0 = nie. |
| | ExifTool-Ordner | Leer lassen, solange ExifTool neben der EXE liegt. |

### 4.6 Reiter „Sicherungen“

**Sicherungs-Einstellungen:** *Originale vor dem Ändern sichern* – vor jedem Schreiben wird der bisherige Stand
gesichert, **je Lauf** in einem eigenen Ordner, samt KI-Protokoll. **Empfehlung: an.** Den *Sicherungsordner*
außerhalb von OneDrive und außerhalb des Bilderordners wählen.

**Gesicherte Läufe & einzelne Fotos verwalten:**

| Ansicht | Knöpfe | Wirkung |
|---|---|---|
| **Läufe** | *Markierte Läufe rückgängig machen* | Setzt die Fotos auf den Stand **vor** dem Lauf zurück – **samt KI-Protokoll**. Mehrere Läufe werden automatisch in der richtigen Reihenfolge zurückgenommen (neuester zuerst), schon zurückgenommene übersprungen. Gesperrt, wenn ein späterer, nicht markierter Lauf dieselben Fotos geändert hat. Die Rückfrage nennt die Zahl der betroffenen Fotos, z. B. „6 Foto(s) (9 Sicherungen)“, wenn mehrere Läufe dieselben Fotos geändert haben. |
| | *Markierte Läufe löschen* | Sicherungen in den Papierkorb (mit Anzahl Fotos und Größe). |
| **Einzelne Fotos** | *Markierte wiederherstellen* | Kopiert die Sicherung über das Foto; die Sicherung bleibt. Sind für ein Foto mehrere Sicherungen markiert, fragt der Foto-Tagger: **Älteste Sicherung** (Stand vor dem ersten Lauf – meist das Original), **Neueste Sicherung** (Stand vor dem letzten Lauf) oder **Abbrechen**. |
| | *Markierte löschen* | Einzelne Sicherungen in den Papierkorb. |
| beide | *Alle markieren* | Markiert alle Einträge. Sind schon alle markiert, heißt der Knopf **Auswahl aufheben**. |
| | *Liste aktualisieren*, *Sicherungsordner öffnen* | |

**Markieren:** Ein Klick markiert einen Eintrag oder hebt die Markierung wieder auf – so lassen sich nach
*Alle markieren* einzelne Einträge abwählen. Umschalt-Klick markiert einen Bereich, Strg+A alle.

**Sicher gegen Teilerfolge:** Lässt sich beim Zurücknehmen das KI-Protokoll nicht schreiben (z. B. weil OneDrive
die Datei gerade synchronisiert), versucht es der Foto-Tagger dreimal. Gelingt es nicht, meldet er einen Fehler,
und der Lauf gilt **nicht** als zurückgenommen – einfach noch einmal zurücknehmen.

Filter: **Nur Fotos aus dem gewählten Bilderordner** (Standard: aus – es werden alle Sicherungen gezeigt) und
**Anzeigen: Alle / Nur mit Foto / Nur ohne Foto (verwaist)** – verwaist heißt: das Foto wurde gelöscht, verschoben
oder umbenannt.

### 4.7 Reiter „Ordner bereinigen“

Der Reiter hat zwei Rahmen: **Dateinamen bereinigen** und **Alte Berichte aufräumen** (unten).

**Dateinamen bereinigen** räumt Namen von **Bild- und Videodateien** auf – im gewählten Bilderordner samt Unterordnern (JPG, PNG, HEIC,
WebP, TIFF, RAW-Formate wie DNG/CR2/CR3/NEF/ARW, MP4, MOV, AVI, MKV u. a.). **Ordnernamen, andere Dateien (PDF,
Dokumente …) und die Dateiendung bleiben unverändert** – `.JPG` bleibt `.JPG`.

| Regel | Beispiel |
|---|---|
| Zähler „(Zahl)“ werden entfernt – auch mehrfach. Nur Klammern mit reinen Ziffern. | `IMG_1234 (1) (1).jpg` → `IMG_1234.jpg` |
| Klammern mit Text bleiben | `Foto (Kopie).jpg` → `Foto_(Kopie).jpg` |
| Leerzeichen (auch mehrere) werden zu einem „_“ | `Urlaub   001.JPG` → `Urlaub_001.JPG` |
| Doppelte „_“ werden zu einem, „_“ am Anfang und Ende entfallen | `IMG__0815.jpg` → `IMG_0815.jpg` |
| Ziffern, Datum und Uhrzeit bleiben | `IMG_20200218_170855 1.jpg` → `IMG_20200218_170855_1.jpg` |
| Gibt es den Namen schon, wird hochgezählt – **nie überschrieben** | `Foto (1).jpg` → `Foto_1.jpg`, ist der belegt → `Foto_2.jpg` |
| Sync-Konfliktkopien `(# … #)` werden nicht umbenannt, nur aufgelistet | mit Vergleich: identisch = löschbar, abweichend = von Hand prüfen, Original fehlt |

**Sonderzeichen:** Außer Leerzeichen und den Zählern bleibt alles, wie es ist – Umlaute, ß, Akzente, `&`, `,`,
`'`, `+`, `-`, `.`, `!` und Klammern mit Text. Beispiel: `Grüße aus Wörthersee.jpg` → `Grüße_aus_Wörthersee.jpg`.
Für Windows, OneDrive und digiKam ist das kein Problem.

**Berichte des Foto-Taggers:** Neue CSV-Berichte beginnen mit „_“ (`_Tagging_Auswertung_…`,
`_Tagging_Vergleich_…`, `_Modellvergleich_Uebersicht.csv`) und stehen im Explorer bei Sortierung nach Name vor den
Fotos. Ältere Berichte ohne „_“ benennt dieser Reiter mit um, solange das Häkchen **„Auch CSV-Berichte des
Foto-Taggers umbenennen“** gesetzt ist (Standard). Andere CSV-Dateien bleiben unverändert. Gibt es den Namen mit „_“
schon (z. B. beide Vergleichsübersichten), bleibt die alte Datei, wie sie ist, und wird gemeldet. Der Foto-Tagger
findet beide Schreibweisen; eine vorhandene alte Vergleichsübersicht ohne „_“ wird weitergeführt.

Der Plan (CSV) zeigt je Datei den alten und neuen Namen, den Grund und – wenn ein Name schon vergeben war – ob die
beiden Dateien **bytegleich** sind (echte Duplikate).

Knöpfe: **1. Plan erstellen** (verändert nichts, meldet die Anzahl), **2. Umbenennen** (mit Rückfrage),
**Letzte Umbenennung rückgängig**, **Plan öffnen**, **Protokollordner öffnen** (zeigt im Explorer den Ordner
dieses Bilderordners mit Plan, `Konfliktkopien.csv` und allen Rückgängig-Protokollen, auch älterer Umbenennungen;
er liegt unter `%APPDATA%\Foto_tagger\Dateinamen_Protokolle\<Ordnername>_<Kennung>`). Das KI-Protokoll wird automatisch auf die neuen Namen
umgestellt (vorher gesichert). Am besten **vor** dem ersten Taggen bereinigen.

**Rückgängig sicher:** Ist ein alter Name inzwischen von einer anderen Datei belegt, bleibt das umbenannte Foto
beim neuen Namen – samt seinem Eintrag im KI-Protokoll, damit die Tags nie einer fremden Datei zugeordnet werden.
Nach dem Freimachen des Namens einfach erneut **Letzte Umbenennung rückgängig** drücken.

**Alte Berichte aufräumen:** Nach mehreren Läufen oder Modellvergleichen sammeln sich viele CSV-Berichte im
Bilderordner. Der Knopf **„Alte Berichte aufräumen …“** sucht im Bilderordner und allen Unterordnern und zeigt erst
einen Plan mit Grund im Ausgabefenster; nach der Rückfrage mit Anzahl kommen die Dateien in den
**Windows-Papierkorb** (wiederherstellbar).

| Datei | Was passiert |
|---|---|
| Neuester Auswertungsbericht je Ordner | bleibt |
| Ältere Auswertungsberichte, Vergleichs-CSVs (`_Tagging_Vergleich_…`), gesperrt gespeicherte Kopien der Vergleichsübersicht | werden vorgeschlagen |
| Vergleichsübersicht (`_Modellvergleich_Uebersicht.csv`), KI-Protokoll, andere CSV-Dateien | bleiben immer |

**Schutz:** Ältere Auswertungen aus Versionen vor V26.11.20 oder in Ordnern ohne KI-Protokoll bleiben, solange sie
KI-Tags eines noch vorhandenen Fotos enthalten, die sonst nirgends vermerkt sind – daraus erkennt der Foto-Tagger
frühere KI-Tags. Bei einem offenen Journal (unterbrochener Lauf) bleiben alle älteren Auswertungen. Die Dateien in
`%APPDATA%\Foto_tagger` (Einstellungen, Bibliotheken, Rückgängig-Protokolle) werden nie angefasst.

### 4.8 Statuszeile, Fortschritt und Ausgabe

Über der Ausgabe steht eine feste **Statuszeile** – aus der Bestandsaufnahme zu Beginn jedes Laufs:

| Feld | Bedeutung |
|---|---|
| Bilder gesamt | Alle Fotos im Bilderordner samt Unterordnern (Dateiendungen laut Einstellungen). |
| Offen | Fotos ohne Sach-Tags und ohne Beschreibung – also noch ohne Verschlagwortung. |
| Bereits getaggt (inkl. digiKam) | Fotos mit mindestens einem Sach-Tag oder einer Beschreibung – egal ob vom Foto-Tagger, aus digiKam oder einem anderen Programm. Reine Personen-/Gesichtsnamen zählen nicht. Offen + Bereits getaggt = Bilder gesamt. |
| Modell | Das KI-Modell, das LM Studio für diesen Lauf meldet. |

Am Ende eines Laufs, der Fotos verändert, wird sie auf den neuen Stand gesetzt (Zeile „Bestand nach dem Lauf: …“ in
der Ausgabe); im Vergleichsmodus und bei „Nur analysieren“ bleibt sie, wie sie war.
Fortschrittsbalken, „Bild x von y – ca. … je Bild – ca. … verbleibend“ und die Ausgabe stehen unter allen Reitern.
Die Dauer je Bild ist der Durchschnitt seit dem ersten Bild; übersprungene Bilder gehen schnell und senken ihn (beim
Probelauf zählen nur die analysierten Bilder). Große Zahlen erscheinen mit Tausenderpunkt (34.527), in den
CSV-Berichten ohne. Zu jedem Foto
steht das Ergebnis: [Fertig], [Vergleich], [Übersprungen], [Unverändert] oder [Fehler …]. Lange Zeilen werden
umgebrochen und eingerückt, damit Tags und Ort ohne Querscrollen lesbar sind. Am Ende des Laufs folgt unter
**„Bitte ansehen (N)“** eine Liste aller Fotos, die man prüfen sollte – mit Grund: Fehler, zu wenige KI-Tags, zu
dunkel/zu hell/einfarbig/völlig unscharf, möglicherweise unscharf, KI nennt fast nur Hauptkategorien. Die Abschlusszeile meldet „… ohne Fehler abgeschlossen“ oder die
Zahl der Fehler. Die Einstellungen werden pro Windows-Benutzer gespeichert.

Das Fenster lässt sich nur so schmal ziehen, dass Reiter, Links und Knöpfe vollständig sichtbar bleiben – auch
bei vergrößerter Windows-Anzeige (125 %, 150 %).

---

## 5. Bibliotheken

Ordner: `%APPDATA%\Foto_tagger\Bibliotheken` – am einfachsten über **Bibliotheken öffnen**.

| Datei | Inhalt | Format |
|---|---|---|
| `Synonyme_Deutsch.txt` | Mehrzahl, englische Wörter, gleiche Bedeutung → ein Begriff | `alt = neu` |
| `Marken.txt` | Marken in offizieller Schreibweise | `alt = neu` |
| `Unerwuenschte_Tags_Deutsch.txt` | Füllwörter ohne Suchwert | ein Wort pro Zeile |
| `KI_Regeln_Deutsch.txt` | Regeln für die KI; Reihenfolge = Nummerierung in der Anfrage | eine Regel pro Zeile |

- **Bearbeitbar mit jedem Texteditor – auch während eines Laufs.** Änderungen wirken ab dem nächsten Lauf.
- **Abschalten:** ein `#` vor die Zeile setzen (nicht löschen) – dann wird der Eintrag bei Updates nicht wieder
  ergänzt.
- **Updates** neuer Programmversionen ergänzen nur fehlende Einträge; eigene Änderungen bleiben.
- **Weitere Dateien** einfach dazulegen, z. B. eine Synonymliste von jemand anderem. Dateien, deren Name mit
  `Unerwuenscht` beginnt, enthalten unerwünschte Wörter, mit `KI_Regeln` beginnend Regeln, alle anderen
  Synonyme.
- **Andere Sprache:** `KI_Regeln_Deutsch.txt` kopieren (z. B. `KI_Regeln_Englisch.txt`), übersetzen und die
  deutschen Regeln abschalten.
- **Vorrang:** Eigene Einträge in der Oberfläche gehen vor den Bibliotheken.

---

## 6. digiKam und der Foto-Tagger

digiKam und der Foto-Tagger ergänzen sich: Der Foto-Tagger schreibt Tags und Beschreibungen in die Dateien,
digiKam zeigt, sucht und verwaltet sie.

> **Nie gleichzeitig laufen lassen.** digiKam nutzt ebenfalls die Grafikkarte (z. B. für die Gesichtserkennung)
> und schreibt selbst in die Dateien. Vor einem Lauf digiKam schließen, danach wieder öffnen.

- **Gesichtserkennung:** Die von digiKam ist gut und schnell – Personen am besten in digiKam benennen. Der
  Foto-Tagger übernimmt Personennamen nie als Schlagwort und rührt sie nicht an.
- **Neue Tags sichtbar machen:** In digiKam für die bearbeiteten Ordner *Metadaten aus den Dateien neu
  einlesen*. Sonst kann digiKam später seinen alten Stand zurückschreiben.
- **KI-Tags finden:** In digiKam stehen sie unter dem Eltern-Tag „KI-Tags“ (einstellbar) – nur bei Fotos, die
  schon eine digiKam-TagsList haben.
- **KI-Tags loswerden:** den Eltern-Tag „KI-Tags“ in digiKam löschen und die Metadaten schreiben lassen – oder im
  Reiter „Sicherungen“ einen ganzen Lauf rückgängig machen.
- **Einheitliche Schreibweise:** Uneinheitliche eigene Tags (z. B. „HOMAG“ und „Homag“) am besten in digiKam
  zusammenführen; der Foto-Tagger schreibt eigene Tags nie um.
- **Umbenennen:** digiKam sieht umbenannte Dateien als neue Bilder – Tags und Beschreibungen kommen aus den
  Dateien selbst.

---

## 7. Empfohlener Arbeitsablauf

1. **digiKam schließen.** LM Studio starten, Modell laden, Server einschalten.
2. Im Foto-Tagger Bilderordner und Modell wählen, **Prüfen / Modelle laden**.
3. **Probelauf mit Vergleichsmodus**, z. B. 50 Fotos – nichts wird verändert. Ergebnis mit *Bericht öffnen* bzw.
   *Vergleich öffnen* ansehen.
4. Passt es: Vergleichsmodus aus, **Probelauf mit z. B. 20 Fotos** – jetzt wird geschrieben.
5. Stichproben ansehen. Passt alles: Probelauf aus, den ganzen Ordner taggen.
6. In digiKam die **Metadaten aus den Dateien neu einlesen**.

> **Neue Fotos später nachtaggen:** einfach erneut laufen lassen – „Schon mit diesem KI-Modell getaggte Bilder
> überspringen“ lässt bereits getaggte Fotos aus. Wer nur ganz leere Fotos will: „Bereits getaggte Bilder
> überspringen“ einschalten.

---

## 8. Gleichbleibende Ergebnisse und Modellwechsel

### Warum Temperatur 0?

Die Temperatur bestimmt, wie viel Zufall in der Antwort steckt. Bei **0,2** lieferte das Modell im Test bei
**16 von 44 Fotos** andere Tags als im Lauf davor – jeder Lauf hätte Tags ausgetauscht, ohne dass sie besser
werden. Deshalb ist **0** der Standard. Ganz stabil ist auch 0 nicht (LM Studio rechnet nicht immer exakt
gleich): In einem Test waren bei denselben Fotos 58 von 111 Antworten gleich.

### „Schon mit diesem KI-Modell getaggte Bilder überspringen“

Der wirksamste Schutz vor wechselnden Tags. Das KI-Protokoll merkt sich je Foto das Modell, **das tatsächlich
geantwortet hat**. Ein erneuter Lauf mit demselben Modell lässt diese Fotos aus. Fotos aus älteren Versionen
ohne Modellangabe werden einmal neu getaggt.

Ausschalten, wenn geänderte Synonyme, Regeln oder Einstellungen auf schon getaggte Fotos angewendet werden
sollen.

### Ablauf beim Wechsel auf ein besseres Modell

1. Das neue Modell zuerst im **Vergleichsmodus** mit einem Probelauf testen (je Modell ein Lauf; die
   `_Modellvergleich_Uebersicht.csv` zeigt die Ergebnisse nebeneinander).
2. Überzeugt es: im Reiter „Metadaten schreiben“ **„Vom Foto-Tagger geschriebene Beschreibungen ersetzen“**
   einschalten – sonst bleiben die alten KI-Beschreibungen stehen. Eigene Beschreibungen bleiben immer.
3. „Frühere KI-Tags ersetzen statt anhäufen“ an lassen.
4. Den Lauf starten. Weil das Modell neu ist, werden alle Fotos neu getaggt, obwohl „gleiches Modell
   überspringen“ an ist. Die alten KI-Tags werden ersetzt, eigene Tags bleiben.
5. Danach „Beschreibungen ersetzen“ wieder ausschalten.

### Modellempfehlung

**qwen3-vl-8b-instruct** – sauberes Deutsch, treffende Tags, rund 4 Sekunden je Foto. Gemma 4 12B war im Test
rund **20-mal langsamer** (etwa 88 s je Foto) und nicht klar besser.

---

## 9. Ergebnisse prüfen

Nach jedem Lauf liegt im Bilderordner `_Tagging_Auswertung_DATUM.csv` (bzw. `_Tagging_Vergleich_DATUM.csv`).

| Spalte | Bedeutung |
|---|---|
| Status | Aktualisiert, Vergleich, Unverändert, Übersprungen (mit Grund) oder Fehler. |
| Vorher_Tags_und_Personen | Was vor dem Lauf im Foto stand. |
| KI_Tags_neu / KI_Tags_entfernt | Was die KI ergänzt bzw. welche früheren KI-Tags ersetzt wurden. |
| Gesamte_Bereinigte_Tags | Alle Tags nach dem Lauf. |
| Neu_Beschreibung | Neue Beschreibung oder „(unverändert)“. |
| Ermittelter_Ort / Bundesland / Land | Ergebnis der Ortsauflösung. |
| Hinweis | z. B. „Allgemeine Begriffe weggelassen“, „An Bestand angeglichen: Brett -> Bretter“, „Geantwortet hat … (gewählt: …)“, „möglicherweise unscharf (Schärfe 150, Grenze 180)“; bei „Übersprungen (zu dunkel)“ die Messwerte. |
| Modell | Das Modell, das tatsächlich geantwortet hat. |
| KI_Antwort_Tags | Die Antwort der KI vor dem Zusammenführen. |

> **CSV-Dateien öffnen:** Semikolon-getrennt, UTF-8 – lesbar mit jeder Tabellenkalkulation (z. B. LibreOffice
> Calc, Google Tabellen, Microsoft Excel) oder einem Texteditor.

---

## 10. Rückgängig machen

- **Ganzer Lauf:** Reiter „Sicherungen“ → Ansicht **Läufe** → Lauf markieren → *Markierte Läufe
  rückgängig machen*. Fotos und KI-Protokoll werden auf den Stand vor dem Lauf gesetzt.
- **Einzelne Fotos:** Ansicht **Einzelne Fotos** → *Markierte wiederherstellen*. Hat ein Foto mehrere
  Sicherungen (aus mehreren Läufen), wählst du **Älteste Sicherung** (meist das Original) oder **Neueste
  Sicherung**. Tipp: *Alle markieren*, dann die Fotos anklicken, die bleiben sollen, wie sie sind.
- **Nur die KI-Tags in digiKam:** Eltern-Tag „KI-Tags“ löschen und Metadaten schreiben lassen.
- **Platz freigeben:** Wenn alles passt, alte Läufe mit *Markierte Läufe löschen* in den Papierkorb verschieben.

---

## 11. Das „Gedächtnis“ – Dateien, die nicht gelöscht werden dürfen

Der Foto-Tagger legt einige Dateien an, die sein Gedächtnis sind. **Nicht löschen** – sonst gehen Fähigkeiten
verloren:

| Datei / Ordner | Wo | Was passiert, wenn sie fehlt |
|---|---|---|
| `Foto_tagger_KI_Tags.json` (KI-Protokoll) | im Bilderordner | Der Foto-Tagger weiß nicht mehr, welche Tags von der KI stammen: Frühere KI-Tags gelten als eigene und werden nicht mehr ersetzt (Ausnahme: Einträge unter „KI-Tags/…“ in der digiKam-TagsList). „Gleiches Modell überspringen“ greift nicht mehr, und alte KI-Beschreibungen werden nicht mehr erkannt. |
| `Foto_tagger_KI_Tags.json.journal` | im Bilderordner, nur während eines Laufs | Absturzsicherung. Nach einem Abbruch wird es beim nächsten Lauf eingearbeitet. Fehlt es nach einem Absturz, können KI-Tags des abgebrochenen Laufs als eigene gelten. |
| `_Tagging_Auswertung_*.csv`, `_Tagging_Vergleich_*.csv` (ältere ohne `_`) | im Bilderordner | Berichte. Daraus werden KI-Tags und -Beschreibungen sehr alter Läufe rekonstruiert. Ohne sie: keine Nachvollziehbarkeit, keine Rekonstruktion. |
| `_Modellvergleich_Uebersicht.csv` | im Bilderordner | Vergleich aller Vergleichsläufe; fehlt sie, beginnt die Übersicht neu. |
| Lauf-Sicherungen (`…\Laeufe\<Datum_Uhrzeit>\`) | im Sicherungsordner | Die Stände vor jedem Lauf. Ohne sie ist kein Rückgängig mehr möglich. |
| `gui_einstellungen.json`, `Einstellungs_Sicherungen\` | `%APPDATA%\Foto_tagger` | Alle Einstellungen, eigenen Synonyme, Regeln und unerwünschten Tags. Ohne sie startet der Foto-Tagger mit Standardwerten – eigene Einträge sind weg (außer in einer gesicherten Einstellungsdatei). |
| `Bibliotheken\` | `%APPDATA%\Foto_tagger` | Werden beim nächsten Start mit den eingebauten Einträgen neu angelegt – eigene Änderungen und zusätzliche Dateien (z. B. andere Sprachen) sind weg. |
| `Dateinamen_Protokolle\` | `%APPDATA%\Foto_tagger` | Pläne und Rückgängig-Protokolle des Reiters „Ordner bereinigen“. Ohne sie ist „Letzte Umbenennung rückgängig“ nicht mehr möglich. |

> **Tipp:** Diese Dateien in die normale Datensicherung aufnehmen. Fotos nur mit dem Reiter „Ordner bereinigen“
> umbenennen – sonst verliert das KI-Protokoll die Zuordnung.

---

## 12. Fehlerbehebung

| Problem | Ursache | Lösung |
|---|---|---|
| „LM Studio: nicht erreichbar“ | Server aus oder falsche Adresse | In LM Studio den Server einschalten, dann *Prüfen / Modelle laden*. |
| „Fehler KI: Error code 400“ | Modell ohne Bildverständnis oder Kontext zu klein | Modell mit Augen-Symbol, Context Length mindestens 8192. |
| Lauf bricht ab: „… ist ein Embedding-Modell“ | Falsches Modell gewählt | Ein Bild-Modell wählen, z. B. qwen3-vl-8b-instruct. |
| Hinweis „Geantwortet hat … (gewählt: …)“ | LM Studio hat ein anderes Modell genommen | Gewähltes Modell in LM Studio laden oder das tatsächlich geladene wählen. |
| Sehr langsam (über 20 s je Foto) | Grafikspeicher voll oder digiKam läuft | „Max Concurrent Predictions“ = 1, Context Length 8192, digiKam schließen, kleinere „Bildgröße für die KI“. |
| „Antwort abgeschnitten“ | Denkmodell schreibt sehr lange | „Höchstlänge der KI-Antwort“ erhöhen oder ein Modell ohne Denkphase. |
| Lauf bricht nach mehreren „Fehler KI“ ab | LM Studio oder Modell antwortet nicht richtig | LM Studio prüfen. Schwarze Fehlaufnahmen lösen das nicht mehr aus, sie werden ohne KI übersprungen. |
| Zu viele / zu wenige „möglicherweise unscharf“ | Grenze passt nicht zu Kamera und Motiven | Im Reiter „Fotos taggen“ die Grenze ändern; der Schärfewert jedes gemeldeten Fotos steht im CSV-Hinweis. |
| „Not a valid JPG (looks more like a PNG)“ | Datei hat die falsche Endung | Endung korrigieren (z. B. `.png`). |
| „ExifTool: startet nicht“ | Ordner `exiftool_files` fehlt | Den ganzen Ordner `exiftool` neben der EXE lassen. |
| „Fehler beim Schreiben: ExifTool hat nach 120 s nicht geantwortet“ | Datei gesperrt, Netzlaufwerk hängt oder Datei beschädigt | Das Foto wird übersprungen, der Lauf geht weiter, die Sicherung des Fotos bleibt erhalten. Später erneut laufen lassen. |
| „[Abbruch] Doppelstart-Schutz konnte nicht eingerichtet werden“ | Temp-Ordner voll, gesperrt oder ohne Schreibrecht | Ohne Schutz gegen einen zweiten gleichzeitigen Lauf wird nichts geschrieben. Temp-Ordner bzw. Berechtigungen prüfen; Analysieren und Vergleichsmodus funktionieren weiter. |
| „Die Fotos sind wiederhergestellt, aber das KI-Protokoll nicht“ | OneDrive oder ein Virenscanner sperrt das Protokoll gerade | Wiederherstellen bzw. Zurücknehmen einfach wiederholen – das ist gefahrlos. |
| Neue Tags fehlen in digiKam | digiKam hat nicht neu eingelesen | Metadaten aus den Dateien neu einlesen. |
| Tags wechseln bei jedem Lauf | gleiches Foto, gleiches Modell erneut getaggt | „Schon mit diesem KI-Modell getaggte Bilder überspringen“ einschalten, Temperatur 0. |
| Zwei Schreibweisen (z. B. HOMAG/Homag) | uneinheitliche eigene Tags | Eigenes Synonym `homag = HOMAG` eintragen; eigene Tags in digiKam zusammenführen. |
| Falsche Tierart / Marke | Grenzen des Modells | Vorhandene Tags als Kontext, Regeln/Synonyme anpassen, erneut laufen lassen. |

---

## 13. Lizenz, Haftung und Quellen

- **Lizenz:** Der Foto-Tagger steht unter der **MIT-Lizenz** (Datei `LICENSE`). Er darf frei genutzt, verändert
  und weitergegeben werden, solange der Lizenzhinweis erhalten bleibt.
- **Ohne Gewährleistung:** Der Foto-Tagger schreibt in die Bilddateien. Vor einem großen Lauf einen Probelauf
  machen und die Sicherung eingeschaltet lassen. Für Schäden an Daten wird keine Haftung übernommen.
- **Fremdbausteine:** Python, Tcl/Tk, openai, Pillow, geopy, der PyInstaller-Bootloader und ExifTool stehen unter
  ihren eigenen Lizenzen – vollständig in `THIRD_PARTY_LICENSES.txt`.
- **ExifTool** von Phil Harvey (exiftool.org) liest und schreibt die Metadaten.
- **Ortsdaten © OpenStreetMap-Mitwirkende** (openstreetmap.org/copyright). Der Foto-Tagger meldet sich bei
  OpenStreetMap als „Foto-Tagger/<Version>“ (z. B. „Foto-Tagger/26.11.23“) und stellt höchstens eine Anfrage pro Sekunde.
- **LM Studio und die KI-Modelle** sind nicht enthalten; es gelten deren Lizenzen.

---

## Anhang: Getestete Modelle

Vergleichsläufe auf einer Grafikkarte mit 8 GB Speicher. Andere Modelle lassen sich jederzeit im Vergleichsmodus
testen, ohne dass Fotos verändert werden.

| Modell | Tempo | Bewertung |
|---|---|---|
| **qwen3-vl-8b-instruct** | rund 3–4 s je Foto | **Empfohlen.** Sauberes Deutsch, erkennt Zusammenhänge, liest Schriftzüge. |
| Gemma 4 12B | rund 88 s je Foto | Etwa 20-mal langsamer, nicht klar besser. |
| Qwen3 VL 8B (Bildbeschreibungs-Variante) | ähnlich | Sehr detailreich, aber mehr Grammatikfehler und Kunstwörter. |
| Denkmodelle (z. B. Qwen3.5 9B) | langsamer | Lange Denkphase, häufiger falscher Zusammenhang. |
| MiMo VL 7B | rund 4 s je Foto | Schwaches Deutsch, englische und erfundene Wörter – nicht empfohlen. |
