# Fotiqueta – Oberfläche

*Teil 03 der Anleitung · Stand: Version V26.12.08 · zurück zur [Übersicht](00_Uebersicht.md)*

## Die Oberfläche – Überblick

Das Fenster hat drei Teile: oben den **Kopf** (Bilderordner, KI-Modell, Status), links die **Seitenleiste** und rechts
die gewählte **Seite**. Die Seitenleiste folgt dem Arbeitsablauf:

| Gruppe | Seite | Wofür |
|---|---|---|
| **WORKFLOW** | **Fotos taggen** | Modus wählen, Optionen prüfen, Lauf starten – mit vier Unterreitern ([Fotos taggen](04_Fotos_taggen.md)). |
| | **Gesichter** | Benannte Gesichter lernen, Gesichter suchen, Vorschläge bestätigen ([Gesichter](05_Gesichter.md)). Das Zahl-Schild nennt die offenen Gesichter im Bilderordner. |
| | **Haustiere** | Hunde und Katzen suchen, die eigenen Tiere benennen und wiedererkennen ([Gesichter & Haustiere](05_Gesichter.md)). Das Zahl-Schild nennt die offenen Tiere im Bilderordner. |
| | **Tag-Editor** | Tags, Beschreibung und Ort vieler Fotos von Hand bearbeiten ([Tag-Editor](06_Tag_Editor.md)). |
| **WERKZEUGE** | **Sicherungen** | Läufe und einzelne Fotos zurückholen ([Sicherungen](11_Sicherungen.md)). Das Zahl-Schild nennt die Läufe, die sich noch rückgängig machen lassen. |
| | **Ordner bereinigen** | Dateinamen aufräumen, Ordnerstruktur `JJJJ\MM` bauen ([Ordner bereinigen](12_Ordner_bereinigen.md)). |
| **SYSTEM** | **Technik & System** | Einmal-Einstellungen: KI-Server, Modell-Parameter, Pfade, Programm (Sichern, Umzug, Zurücksetzen) ([KI & Kontext, Modelle, Technik](10_KI.md)). |

Jede Seite beginnt mit Symbol, Titel und einer Zeile, wozu sie da ist. Daneben öffnet **„Hilfe zu dieser Seite ↗“**
den passenden Teil dieser Anleitung – ebenso die Taste **F1**. Unter „Fotos taggen“ folgt die Hilfe dem gewählten
Unterreiter. Fehlt die Anleitung neben dem Programm, öffnet sich die Fassung auf GitHub.

**Bedienung allgemein:**

- Zu jeder Einstellung erscheint ein **Hinweis**, wenn die Maus darüber steht – auch über der Beschriftung. Ein **„?“**
  neben einer Option erklärt sie ausführlicher.
- Was im gewählten Modus nicht wirken kann, ist **ausgegraut** (der Wert bleibt erhalten), z. B. „Vergleichsmodus:
  Bezeichnung“ im normalen Durchlauf oder alle KI-Felder, wenn unter „Technik & System“ „Ohne KI“ gewählt ist.
- Graue Felder ohne Rahmen (z. B. „Bibliotheken“) zeigen nur etwas an und lassen sich nicht ändern.
- Einstellungen gelten sofort und werden pro Windows-Benutzer gespeichert – es gibt keinen „Speichern“-Knopf.
- Seitenleiste, Knöpfe und Links lassen sich auch mit der Tastatur bedienen: **Tab** wechselt, **Enter** oder
  **Leertaste** löst aus.
- In der Startgröße passt jede Seite ohne Rollen ins Fenster. Wird das Fenster kleiner gezogen, bekommt die Seite einen
  Rollbalken – nur dann, wenn wirklich etwas nicht mehr hineinpasst. Ganz schmal lässt sich das Fenster nicht ziehen,
  damit Knöpfe, Links und Texte sichtbar bleiben (auch bei 125 % oder 150 % Windows-Anzeige); lange Erklärungen brechen
  dabei um. Welche Bildschirmgröße nötig ist, steht unter [Einrichten](01_Installation.md), „Bildschirm und
  Windows-Skalierung“.
- Das Fenster merkt sich Größe, Lage und die zuletzt gewählte Seite.
- **Programmsprache:** Deutsch, Englisch oder Spanisch – beim ersten Start gefragt, später unter **Technik & System ›
  Programm › Sprache** zu ändern (gilt nach einem Neustart).
- Es kann nur **ein** Fotiqueta-Fenster offen sein; ein zweiter Start holt das offene Fenster nach vorne.

## Kopfbereich

| Element | Zweck |
|---|---|
| Logo und Name | Fotiqueta – der lokale Foto-Tagger. |
| Bilderordner / Durchsuchen … | Ordner, der bearbeitet wird – **inklusive aller Unterordner**. Gilt für alle Seiten (Taggen, Gesichter und Tiere suchen, Tag-Editor, Ordner bereinigen, Sicherungen). |
| KI-Modell | Bild-Modell des gewählten KI-Servers. Ein Klick ins Feld öffnet die Liste; dabei fragt Fotiqueta den Server neu – auch eben erst heruntergeladene Modelle erscheinen ohne Neustart. Reine Text- und Embedding-Modelle werden nicht angezeigt. |
| Prüfen | Fragt KI-Server und ExifTool neu ab und aktualisiert die Modellliste. |
| Schild KI-Server | Grün **„LM Studio · 3 Modelle“** (bzw. „Ollama · …“), rot, wenn der Server nicht erreichbar ist, grau **„KI aus“**, wenn unter „Technik & System“ „Ohne KI“ gewählt ist. |
| Schild ExifTool | Grün mit der Versionsnummer, rot, wenn ExifTool fehlt. |
| Anleitung / Neuigkeiten | Stehen rechts in der Zeile des ExifTool-Schilds. Öffnen diese Anleitung bzw. die Release-Notes neben dem Programm; fehlt die Datei, die Fassung auf GitHub. |
| Nach Updates suchen | Fragt nur auf Klick bei GitHub nach einer neueren Version und bietet an, die Release-Seite zu öffnen. Übertragen wird nur die Programmkennung, keine Fotos und keine Einstellungen. |

## Seite „Fotos taggen“ im Überblick

Oben wählt der **Modus-Umschalter** zwischen *Normaler Durchlauf*, *Vergleichsmodus* und *Nur analysieren*; die Zeile
darunter sagt, was der Modus tut. Rechts zeigt ein Schild, ob die Fotos geschützt sind: grün **„Sicherung aktiv ·
rückgängig möglich“** im normalen Durchlauf, blau **„Fotos bleiben unverändert“** im Vergleich und bei „Nur
analysieren“. Ein Klick darauf führt zu „Sicherungen“.

Darunter liegen vier **Unterreiter**: **Durchlauf**, **KI & Kontext**, **Schlagwörter** und **Metadaten** (Teile
[04](04_Fotos_taggen.md), [10](10_KI.md), [09](09_Schlagwoerter.md), [08](08_Metadaten_schreiben.md)). Rechts in
derselben Zeile steht die Auswahl **„Sprache der Tags“** (Deutsch, English, Español) – in dieser Sprache schreibt die
KI. Folgt die Sprache der Tags der Programmsprache (Häkchen unter „Technik & System › Programm“), steht dort grau „folgt
der Programmsprache“; ein Klick führt zum Häkchen ([KI & Kontext](10_KI.md), „Sprache der Tags“).

Unten folgt die **Aktionsleiste**:

| Knopf | Wirkung |
|---|---|
| **▶ Start** / **■ Stoppen** | Ein Knopf für beides. Während eines Laufs stoppt er nach dem aktuellen Foto (danach kurz grau „Wird gestoppt …“); Protokoll und Bericht werden gespeichert. Gleich nach dem Start ist er eine Sekunde gesperrt, damit ein Doppelklick nicht sofort stoppt. |
| **Einklappen** / **Ausklappen** | Optionen ein- oder ausklappen – eingeklappt hat das Protokoll die ganze Höhe. Beim Start eines Laufs klappen sie von selbst ein, danach wieder aus. |
| Ordner öffnen | Öffnet den Bilderordner im Explorer. |
| Bericht öffnen / Vergleich öffnen | Öffnet den neuesten Bericht bzw. die neueste Vergleichsübersicht ([Ergebnisse prüfen](14_Hilfe.md)). |
| Problemfotos | Fenster „Problemfotos“ ([Problemfotos](07_Problemfotos.md)). |
| Tag-Editor | Fenster „Tag-Editor“ für den Bilderordner ([Tag-Editor](06_Tag_Editor.md)). |
| Gesichter zuordnen | Fenster „Gesichter zuordnen“ ([Gesichter](05_Gesichter.md)). |

## Statuswerte, Fortschritt und Protokoll

Unter der Aktionsleiste stehen die **Statuswerte** – aus der Bestandsaufnahme zu Beginn jedes Laufs:

| Wert | Bedeutung |
|---|---|
| Bilder gesamt | Alle Fotos im Bilderordner samt Unterordnern (Dateiendungen laut Einstellungen). |
| Offen | Fotos ohne Sach-Tags und ohne Beschreibung – also noch ohne Verschlagwortung. |
| Getaggt (alle Programme) | Fotos mit mindestens einem Sach-Tag oder einer Beschreibung – egal ob von Fotiqueta oder aus einem anderen Programm (z. B. einer Fotoverwaltung). Reine Personennamen zählen nicht. Offen + Getaggt = Bilder gesamt. |
| Restzeit / je Bild | Während des Laufs: geschätzte Restzeit und Durchschnitt je Foto. |

Am Ende eines Laufs, der Fotos verändert, werden die Werte auf den neuen Stand gesetzt (Zeile „Bestand nach dem Lauf:
…“ im Protokoll); im Vergleichsmodus und bei „Nur analysieren“ bleiben sie, wie sie waren. Wählen Sie danach einen anderen Bilderordner, zeigen die Werte
„–“, und die Ausgabe des letzten Laufs wird geleert – sie gehörten zum alten Ordner.

Darunter erscheint während eines Laufs ein schmaler **Fortschrittsbalken** mit der Zeile „Bild x von y – ca. … je Bild –
ca. … verbleibend“; nach der Meldung am Laufende verschwindet er wieder, und die Zeile zeigt „Bereit.“. Die Dauer je Bild ist der Durchschnitt seit dem ersten Bild; übersprungene Bilder gehen schnell und
zählen nicht mit. Beim Schreiben von Namen („In Fotos schreiben“) heißt die Zeile „Foto x von y“. Bei langen Aufgaben (Gesichter
lernen und suchen, Tiere suchen) ist die Restzeit am Anfang bewusst etwas großzügig
geschätzt und sinkt dann; kurz vor dem Ende steht „gleich fertig“. Ab 60 Minuten steht die Zeit in Stunden
(„1 h 12 min“). Große Zahlen erscheinen mit Tausenderpunkt (34.527), in den CSV-Berichten ohne.

Im **Protokoll** steht zu jedem Foto das Ergebnis: [Fertig], [Vergleich], [Übersprungen …], [Unverändert] oder
[Fehler …]. Lange Zeilen werden umgebrochen und eingerückt, damit Tags und Ort ohne Querscrollen lesbar sind.

**Ortsangabe je Foto:** Jede Zeile endet eindeutig mit einem dieser Zusätze – so ist klar, ob dem **Foto** die
Koordinaten fehlen oder die **Ortsauflösung** abgeschaltet ist:

| Zusatz | Bedeutung |
|---|---|
| Ort: Musterdorf, Österreich | Ort aus den GPS-Daten ermittelt. |
| Ort: … (Ordner-Angaben) | Foto ohne GPS, Ort aus „Feste Tags & Ort je Ordner“ ([Tag-Editor](06_Tag_Editor.md)). |
| Foto ohne GPS | Das Foto bringt keine Koordinaten mit (z. B. Kamera ohne GPS, Bild aus einem Messenger). Auch die Platzhalter-Koordinaten 0, 0 mancher Apps gelten als „ohne GPS“. |
| Ortsauflösung aus | Das Foto hat Koordinaten, aber die Ortsauflösung ist abgeschaltet. |
| Ort: OpenStreetMap kennt hier keinen Ort | OpenStreetMap hat geantwortet, kennt an diesen Koordinaten aber keinen Ort (z. B. auf dem Meer); CSV-Status „kein Ort gefunden“. |
| Ort: keine Antwort von OpenStreetMap | Keine Verbindung oder Zeitüberschreitung. |
| Ortsauflösung nach Fehlern abgeschaltet | Nach mehreren Fehlern in Folge für den Rest des Laufs abgeschaltet. |

Am Ende des Laufs fasst die Zeile „Ortsdaten: …“ zusammen, wie viele Fotos GPS hatten, wie viele einen Ort bekamen und
ob die Ortsauflösung aus war; die CSV-Spalte `Ortsdaten_Status` nennt den Grund je Foto. Weitere Zusätze: „(ersetzt:
…)“ für frühere KI-Tags, die wegfallen, „(angepasst: waller → Waller)“ für eigene Synonyme auf vorhandenen Tags.

Im Protokoll folgt am Laufende unter **„Bitte ansehen (N)“** die Liste der Fotos, die man prüfen sollte – bequemer
geht das im Fenster [Problemfotos](07_Problemfotos.md). Die Abschlusszeile meldet „… ohne Fehler abgeschlossen“ (grün)
oder die Zahl der Fehler (rot); eine Zeile mit „Fehler: 0“ ist nie rot.

Zusätzlich erscheint eine **Zusammenfassung** als eigenes Fenster, übersichtlich gegliedert: das Ergebnis groß und
fett, „Bitte ansehen“ oder ein Abbruch als farbiger Kasten, die Sicherung grün, Ort und Rechtschreibung je in eigener
Zeile, der Bericht klein und grau. Von dort kommen Sie mit einem Knopf direkt zu den Problemfotos. War das Fenster beim
Laufende minimiert, blinkt Fotiqueta in der Taskleiste.

**Protokoll der Werkzeuge:** Die Seiten „Gesichter“, „Haustiere“, „Sicherungen“ und „Ordner bereinigen“ haben unten ein eigenes,
einklappbares Protokoll („▸ Protokoll anzeigen“). Ist unter dem Inhalt genug Platz, klappt es von selbst auf.
Fortschrittsmeldungen („Gesichter suchen: 1.250/17.788 Fotos …“) stehen dort je Phase nur in **einer** Zeile, die
sich laufend aktualisiert – Hinweise und Ergebnis gehen so nicht unter. Was
gerade läuft, zeigt immer die Seite, auf der es gestartet wurde – ein Wechsel der Seite unterbricht nichts.

---
