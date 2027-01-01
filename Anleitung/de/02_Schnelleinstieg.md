# Fotiqueta – Schnelleinstieg

*Teil 02 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

**Der erste Start in zehn Schritten – ohne alle Einzelheiten. Mehr dazu jeweils in den verlinkten Teilen.**

> **Alles läuft lokal auf Ihrem Rechner.** Kein Foto verlässt den PC. Einzige Ausnahme: Ist die Ortsauflösung an,
> gehen die GPS-Koordinaten (nicht die Fotos) an OpenStreetMap.

## 1. KI-Server vorbereiten

**LM Studio** (lmstudio.ai) oder **Ollama** (ollama.com) installieren und ein **Bild-Modell** laden (Empfehlung:
*qwen3-vl-8b-nsfw-caption-v4.5*, für Fotos mit viel Text *vision-deepresearch-8b*). Bei LM Studio unter „API für
lokale Modelle“ den **Server einschalten**; Ollama läuft nach der Installation von selbst (in Fotiqueta unter „Technik
& System“ auswählen). Ein 8B-Modell genügt – größere sind viel langsamer und nicht besser.
*Mehr dazu: [Einrichten](01_Installation.md), [KI & Kontext, Modelle, Technik](10_KI.md).*

## 2. Fotiqueta starten

`Fotiqueta.exe` starten. Der erste Start fragt nach der **Sprache** (Deutsch, English, Español) – Tags und
Beschreibungen kommen dann ebenfalls in dieser Sprache; ändern lässt sich das unter „Fotos taggen“ rechts in der
Reiterzeile („Sprache der Tags“). Auf Wunsch kommt Fotiqueta beim ersten Start ins Startmenü und auf den Desktop. Oben den **Bilderordner** und
das **KI-Modell** wählen – rechts daneben muss das Schild des KI-Servers („LM Studio“ bzw. „Ollama“) grün sein.
**Auswählen …** wechselt zwischen LM Studio, Ollama und „Ohne KI“ und fragt den Server neu.
*Mehr dazu: [Einrichten](01_Installation.md), [Oberfläche](03_Oberflaeche.md).*

## 3. Sicherung prüfen

Fotiqueta sichert **immer**, bevor es ein Foto ändert – jeder Lauf lässt sich rückgängig machen. Vorgabe für den
Sicherungsordner ist `Fotiqueta_Sicherung` in Ihrem Benutzerordner. Besser ist ein anderes Laufwerk mit viel Platz; ändern unter
**Technik & System › Pfade**.
*Mehr dazu: [Sicherungen und Rückgängig](11_Sicherungen.md).*

## 4. Ordner bereinigen

Bei einem neuen Ordner zuerst **„Ordner prüfen“ › Prüfung starten**: Fotiqueta sagt, was vor dem Taggen zu tun ist.

Danach führt die Seite **„Ordner bereinigen“** als Assistent Schritt für Schritt durch: **1 Duplikate suchen**,
**2 Dateinamen bereinigen** (räumt Namen wie `IMG_1234 (1).jpg` auf), **3 Ordnerstruktur bauen** (sortiert lose Fotos
auf Wunsch nach `JJJJ\MM`), **4 Übriggebliebene ansehen**. Jeder Schritt: **Plan erstellen**, kurz ansehen, dann
**Anwenden und weiter →** – oder **Schritt überspringen**. Am besten **vor** dem ersten Taggen.
*Mehr dazu: [Ordner bereinigen](12_Ordner_bereinigen.md).*

## 5. Gute Vorgaben machen

Was die KI nicht sehen kann, geben Sie vor: auf der Seite **Ordner-Angaben** je Ordner den Anlass, die Tierart, ein
Album oder den Ort für Fotos ohne GPS, unter **Tags bearbeiten** einzelne Fotos. Diese Tags stehen sicher im Foto und gehen als Hinweis an die
KI; auch ein aussagekräftiger Ordnername wie „Thunfisch Mittelmeer“ hilft (im Test sank die Zahl der Fotos mit falscher Fischart damit von 27 auf 7).
*Mehr dazu: [Tags bearbeiten und Ordner-Angaben](06_Tag_Editor.md).*

## 6. Erst ausprobieren

Zum gefahrlosen Ausprobieren gibt es **Beispielfotos**: **Technik & System › Beispielfotos › Herunterladen …**
(42 Fotos ohne Personen, ca. 42 MB) – danach lassen sie sich gleich als Bilderordner wählen.
Oder einen kleinen Ordner (oder eine Kopie) wählen und auf der Seite **„Fotos taggen“** den **Vergleichsmodus** nutzen –
er verändert nichts, das Ergebnis zeigt die **Lauf-Übersicht** (bzw. **Vergleich öffnen**). Beim ersten Start ist außerdem der
**Probelauf** an: Fotiqueta stoppt nach 3 verarbeiteten Fotos (im Vergleichsmodus: 3 analysierten).
*Mehr dazu: [Fotos taggen](04_Fotos_taggen.md).*

## 7. Richtig taggen

**Normaler Durchlauf** wählen, Probelauf ausschalten und **▶ Start**. Die Rückfrage nennt noch einmal alles, was
geschrieben wird. Während des Laufs wird der Knopf zu **Pause** (hält vor dem nächsten Foto an, z. B. um am Laptop Akku
zu sparen) und danach zu **▶ Fortsetzen**; **■ Stoppen** rechts daneben beendet den Lauf.
*Mehr dazu: [Fotos taggen](04_Fotos_taggen.md).*

## 8. Ergebnis ansehen

Am Ende erscheint eine Zusammenfassung. Die **Lauf-Übersicht** zeigt je Foto, welche Tags vorher und nachher drin
stehen; das **Inhaltsverzeichnis** (Knopf **Inhalt**) zeigt, was jetzt in den Fotos steht. Über **Problemfotos** sehen
Sie verwackelte oder sonst auffällige Fotos, im **Tag-Editor** korrigieren Sie einzelne Tags und ordnen Fotos in
**Alben** ein. Nutzen Sie eine Fotoverwaltung, lesen Sie dort danach die Metadaten neu
ein. *Mehr dazu: [Problemfotos](07_Problemfotos.md), [Ihre Fotoverwaltung](13_digiKam.md),
[Ergebnisse prüfen und Fehlerbehebung](14_Hilfe.md).*

## 9. Gesichter und Haustiere (optional)

Seite **„Gesichter“**: die **Foto-Bibliothek** angeben (oberster Ordner mit schon benannten Gesichtern), dann die drei
Schritte **Namen lernen** (beim ersten Mal etwa 20 Minuten), **Gesichter suchen** und **Gesichter zuordnen**. Seite
**„Haustiere“**: **Tiere suchen**, dann unter **Tiere zuordnen** eine Gruppe ähnlicher Tiere einmal benennen – danach
kommen Vorschläge. Bestätigte Namen schreibt jeweils **In Fotos schreiben** – immer mit Sicherung.
*Mehr dazu: [Gesichter & Haustiere](05_Gesichter.md).*

## 10. Wenn etwas nicht passt

Seite **„Sicherungen“**: den Lauf markieren und **Markierte Läufe rückgängig machen** – Fotos und KI-Protokoll stehen
dann wieder wie vorher.
*Mehr dazu: [Sicherungen und Rückgängig](11_Sicherungen.md), [Ergebnisse prüfen und Fehlerbehebung](14_Hilfe.md).*
