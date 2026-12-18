# Fotiqueta – Oberfläche

*Teil 03 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Die Oberfläche – Überblick

Das Fenster hat drei Teile: oben den **Kopf** (Bilderordner, KI-Modell, Status), links die **Seitenleiste** und rechts
die gewählte **Seite**. Die Seitenleiste folgt dem Arbeitsablauf – erst ordnen, dann erkennen, dann nacharbeiten:

| Gruppe | Seite | Wofür | Schild |
|---|---|---|---|
| **ORDNUNG** | **Ordner prüfen** | Vor dem Taggen: Was ist zu tun? Doppelte Fotos, Dateinamen, fehlender Ort, Tags – mit Empfehlung, ändert nichts ([Ordner prüfen](12_Ordner_bereinigen.md)). | Zahl der offenen Punkte nach der Prüfung; ✓ wenn nichts offen ist. |
| | **Ordner bereinigen** | Dateinamen aufräumen, Ordnerstruktur `JJJJ\MM` bauen ([Ordner bereinigen](12_Ordner_bereinigen.md)). | Zahl der Dateien, die noch umbenannt werden müssten (plus Übriggebliebenes); ✓ wenn nichts mehr zu tun ist. |
| | **Ordner-Angaben** | Feste Tags, Alben und Ort je Ordner – öffnet gleich das Fenster „Ordner-Angaben“ ([Ordner-Angaben](06_Tag_Editor.md)). | ✓ sobald es gespeicherte Angaben gibt (der Schritt ist freiwillig); gelbes **!**, solange sie nicht in allen Fotos stehen. |
| **ERKENNEN** | **Fotos taggen** | Modus wählen, Optionen prüfen, Lauf starten – mit vier Unterreitern ([Fotos taggen](04_Fotos_taggen.md)). Ohne KI ausgegraut. | Zahl der noch nicht getaggten Fotos; ✓ wenn alle getaggt sind. |
| | **Gesichter** | Benannte Gesichter lernen, Gesichter suchen, Vorschläge bestätigen ([Gesichter](05_Gesichter.md)). | Offene Gesichter im Bilderordner; ✓ wenn alles durchsucht und zugeordnet ist. |
| | **Haustiere** | Hunde und Katzen suchen, die eigenen Tiere benennen und wiedererkennen ([Gesichter & Haustiere](05_Gesichter.md)). | Offene Tiere; ✓ wie bei den Gesichtern. |
| **NACHARBEIT** | **Tags bearbeiten** | Öffnet gleich den Tag-Editor: Tags, Beschreibung und Ort vieler Fotos von Hand bearbeiten ([Tags bearbeiten](06_Tag_Editor.md)). | – |
| | **Alben** | Alben als Tag in der Datei: einzelne Fotos einordnen, Alben für ganze Ordner, Inhaltsverzeichnis ([Alben](17_Alben.md)). | Zahl der verschiedenen Alben aus den Ordner-Angaben; gelbes **!**, solange eine Änderung noch nicht in allen Fotos steht. |
| **WERKZEUGE** | **Sicherungen** | Läufe und einzelne Fotos zurückholen ([Sicherungen](11_Sicherungen.md)). | Läufe, die sich noch rückgängig machen lassen. |
| **SYSTEM** | **Technik & System** | Einmal-Einstellungen: KI-Server, Modell-Parameter, Pfade, Programm (Sichern, Umzug, Zurücksetzen) ([KI & Kontext, Modelle, Technik](10_KI.md)). | – |

Die Schilder in der Seitenleiste zeigen, wo Sie im Ablauf stehen: eine **Zahl** für das, was noch offen ist, ein
grünes **✓**, wenn der Schritt für den Bilderordner erledigt ist, und ein gelbes **!** bei „Ordner-Angaben“ und
„Alben“, solange gespeicherte Angaben noch nicht in allen Fotos stehen. Es bleibt auch nach einem Neustart, bis sie mit
**In die Fotos schreiben …** oder beim nächsten Lauf geschrieben sind. Ein blaues **…** steht dort, wo Fotiqueta gerade
arbeitet; danach erscheint wieder der Stand.

Jede Seite beginnt mit Symbol, Titel und einer Zeile, wozu sie da ist. Daneben öffnet **„Hilfe zu dieser Seite ↗“**
den passenden Teil dieser Anleitung – ebenso die Taste **F1**. Unter „Fotos taggen“ folgt die Hilfe dem gewählten
Unterreiter. Fehlt die Anleitung neben dem Programm, öffnet sich die Fassung auf GitHub.

**Bedienung allgemein:**

- Zu jeder Einstellung erscheint ein **Hinweis**, wenn die Maus darüber steht – auch über der Beschriftung. Ein **„?“**
  neben einer Option erklärt sie ausführlicher.
- Was im gewählten Modus nicht wirken kann, ist **ausgegraut** (der Wert bleibt erhalten), z. B. „Vergleichsmodus:
  Bezeichnung“ im normalen Durchlauf oder alle KI-Felder, wenn „Ohne KI“ gewählt ist.
- **Eingabefelder für Inhalte** – Tags, Beschreibung, Ort – sind hellblau und mit einem Stift **✎** markiert: Hier
  tippen Sie etwas ein, das in die Fotos kommt.
- **Eigene Fenster** (Tag-Editor, Ordner-Angaben, Gesichter bzw. Tiere zuordnen, Problemfotos, Lauf-Übersicht,
  Nacharbeiten) öffnen genau über dem Hauptfenster, in derselben Größe (maximiert, wenn das Hauptfenster maximiert
  ist). Beim Schließen ist das Hauptfenster wieder vorne. Jedes dieser Fenster gibt es nur einmal – ein zweiter Aufruf
  holt es nach vorne. **Tag-Editor und Ordner-Angaben** sind nie zugleich offen: Wer das eine öffnet, schließt das
  andere (bei ungespeicherten Eingaben mit Rückfrage) – so kann nichts an zwei Stellen gleichzeitig geändert werden.
- **Knöpfe** heben die mögliche Aktion hervor (blau bzw. dunkelgrün). Würde ein Klick nichts ändern – z. B.
  „Speichern“ direkt nach dem Speichern –, ist der Knopf grau.
- **Einfügen mit Schutz:** Je Tag, Ort oder Name fügt Fotiqueta höchstens 100 Zeichen ein. Ist der kopierte Text länger – etwa
  eine ganze Seite –, wird nichts eingefügt, und eine Meldung sagt warum.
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
| Bilderordner / Durchsuchen … | Ordner, der bearbeitet wird – **inklusive aller Unterordner**. Gilt für alle Seiten (Taggen, Gesichter und Tiere suchen, Tag-Editor, Ordner-Angaben, Ordner bereinigen, Sicherungen). |
| KI-Modell | Bild-Modell des gewählten KI-Servers. Ein Klick ins Feld öffnet die Liste; dabei fragt Fotiqueta den Server neu – auch eben erst heruntergeladene Modelle erscheinen ohne Neustart. Reine Text- und Embedding-Modelle werden nicht angezeigt. Ohne KI steht hier grau **„Ohne KI – kein Modell nötig“**; das gewählte Modell bleibt gemerkt. Ist der Server **nicht erreichbar** oder hat er kein Modell, ist das Feld leer; Ihre Wahl bleibt gespeichert und steht wieder da, sobald der Server sie anbietet. |
| Auswählen … | Öffnet die kleine Rückfrage **„KI auswählen“**: LM Studio, Ollama oder **Ohne KI**, darunter das Modell (die Liste des gewählten Servers wird gleich geholt; grün „N Modelle gefunden“ bzw. rot „Nicht erreichbar – Server starten“). **Übernehmen** stellt dieselbe Einstellung wie unter „Technik & System“ um und fragt KI-Server und ExifTool neu ab. |
| Schild KI-Server | Grün **„LM Studio · 3 Modelle“** (bzw. „Ollama · …“), rot, wenn der Server nicht erreichbar ist, grau **„Ohne KI – einschalten mit ‚Auswählen …‘“**, wenn keine KI gewählt ist. |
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
| Vergleich öffnen | Öffnet die neueste Vergleichsübersicht ([Ergebnisse prüfen](14_Hilfe.md)). |
| Inhalt | Öffnet das **Inhaltsverzeichnis** des Bilderordners im Browser – was jetzt in den Fotos steht. Grau, solange es keines gibt ([Fotos taggen](04_Fotos_taggen.md)). |
| Lauf-Übersicht | Fenster „Lauf-Übersicht“: was ein Lauf je Foto geändert hat, vorher und nachher ([Fotos taggen](04_Fotos_taggen.md)). |
| Problemfotos | Fenster „Problemfotos“ ([Problemfotos](07_Problemfotos.md)). |
| Tag-Editor | Fenster „Tag-Editor“ für den Bilderordner ([Tags bearbeiten](06_Tag_Editor.md)). |
| Gesichter zuordnen | Fenster „Gesichter zuordnen“ ([Gesichter](05_Gesichter.md)). |

## Statuswerte, Fortschritt und Protokoll

Unter der Aktionsleiste stehen die **Statuswerte** – aus der Bestandsaufnahme zu Beginn jedes Laufs:

| Wert | Bedeutung |
|---|---|
| Bilder gesamt | Alle Fotos im Bilderordner samt Unterordnern (Dateiendungen laut Einstellungen). |
| **Noch zu tun** (blau) | Während des Laufs: wie viele Fotos noch kommen – zählt mit jedem Foto herunter (beim Probelauf bis zum Ziel). Vor und nach dem Lauf „–“. |
| **Restzeit / je Bild** (blau) | Während des Laufs: geschätzte Restzeit (z. B. „~ 3 min“) und Durchschnitt je Foto. |
| Mit Tags (alle Programme) | Fotos mit mindestens einem Sach-Tag oder einer Beschreibung – egal ob von Fotiqueta oder aus einem anderen Programm (z. B. einer Fotoverwaltung). Reine Personennamen, Alben und das, was nur aus den Ordner-Angaben stammt (Ort, feste Tags), zählen nicht. Ohne Tags + Mit Tags = Bilder gesamt. |
| Ohne Tags | Fotos ohne Sach-Tags und ohne Beschreibung – also noch ohne Verschlagwortung. Das ist der Bestand zu Laufbeginn, kein Rest des Laufs. |

Während des Laufs sind die drei Werte, die sich ändern, hellblau hinterlegt und blau umrandet; „Noch zu tun“
leuchtet bei einem fertigen Foto kurz grün auf. Auch beim Schreiben ohne KI (Tag-Editor, Ordner-Angaben, Namen) laufen
diese Werte mit; „Bilder gesamt“ nennt dann die Fotos dieser Aufgabe.

Am Ende eines Laufs, der Fotos verändert, werden die Werte auf den neuen Stand gesetzt (Zeile „Bestand nach dem Lauf:
…“ im Protokoll); im Vergleichsmodus und bei „Nur analysieren“ bleiben sie, wie sie waren. Wählen Sie danach einen anderen Bilderordner, zeigen die Werte
„–“, und die Ausgabe des letzten Laufs wird geleert – sie gehörten zum alten Ordner.

Darunter erscheint während eines Laufs ein schmaler **Fortschrittsbalken** mit der Zeile „Bild x von y“ – Restzeit
und Dauer je Bild stehen in den Kacheln darüber. Nach der Meldung am Laufende verschwindet der Balken wieder, und die
Zeile zeigt „Bereit.“. Die Dauer je Bild ist der Durchschnitt seit dem ersten Bild; übersprungene Bilder gehen schnell
und zählen nicht mit. Auch Aufgaben wie das Schreiben aus dem Tag-Editor oder den Ordner-Angaben klappen die Optionen
dabei ein und danach wieder aus. Beim Schreiben von Namen („In Fotos schreiben“) heißt die Zeile „Foto x von y“. Bei langen Aufgaben (Gesichter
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
| Ort: … (Ordner-Angaben) | Foto ohne GPS, Ort aus den Ordner-Angaben ([Ordner-Angaben](06_Tag_Editor.md)). |
| Foto ohne GPS | Das Foto bringt keine Koordinaten mit (z. B. Kamera ohne GPS, Bild aus einem Messenger). Auch die Platzhalter-Koordinaten 0, 0 mancher Apps gelten als „ohne GPS“. |
| Ortsauflösung aus | Das Foto hat Koordinaten, aber die Ortsauflösung ist abgeschaltet. |
| Ort: OpenStreetMap kennt hier keinen Ort | OpenStreetMap hat geantwortet, kennt an diesen Koordinaten aber keinen Ort (z. B. auf dem Meer); CSV-Status „kein Ort gefunden“. |
| Ort: keine Antwort von OpenStreetMap | Keine Verbindung oder Zeitüberschreitung. |
| Ortsauflösung nach Fehlern abgeschaltet | Nach mehreren Fehlern in Folge für den Rest des Laufs abgeschaltet. |

Am Ende des Laufs fasst die Zeile „Ortsdaten: …“ zusammen, wie viele Fotos GPS hatten, wie viele einen Ort bekamen und
ob die Ortsauflösung aus war; die CSV-Spalte `Ortsdaten_Status` nennt den Grund je Foto. Weitere Zusätze: „(ersetzt:
…)“ für frühere KI-Tags, die wegfallen, „(angepasst: thunfisch → Thunfisch)“ für eigene Synonyme auf vorhandenen Tags.

Im Protokoll folgt am Laufende unter **„Bitte ansehen (N)“** die Liste der Fotos, die man prüfen sollte – bequemer
geht das im Fenster [Problemfotos](07_Problemfotos.md). Die Abschlusszeile meldet „… ohne Fehler abgeschlossen“ (grün)
oder die Zahl der Fehler (rot); eine Zeile mit „Fehler: 0“ ist nie rot.

Zusätzlich erscheint eine **Zusammenfassung** als eigenes Fenster, übersichtlich gegliedert: das Ergebnis groß und
fett, „Bitte ansehen“ oder ein Abbruch als farbiger Kasten, die Sicherung grün, Ort und Rechtschreibung je in eigener
Zeile, der Bericht klein und grau. Von dort kommen Sie mit einem Knopf direkt zu den Problemfotos. War das Fenster beim
Laufende minimiert, blinkt Fotiqueta in der Taskleiste. Mehr zur Zusammenfassung, zur Lauf-Übersicht und zum
Inhaltsverzeichnis: [Fotos taggen](04_Fotos_taggen.md).

**Protokoll der Werkzeuge:** Die Seiten „Ordner prüfen“, „Ordner bereinigen“, „Gesichter“, „Haustiere“ und „Sicherungen“ haben unten ein eigenes,
einklappbares Protokoll („▸ Protokoll anzeigen“). Ist unter dem Inhalt genug Platz, klappt es von selbst auf. Ist es
zugeklappt, steht das Ergebnis der letzten Aufgabe daneben.
Fortschrittsmeldungen („Gesichter suchen: 1.250/17.788 Fotos …“) stehen dort je Phase nur in **einer** Zeile, die
sich laufend aktualisiert – Hinweise und Ergebnis gehen so nicht unter. Was
gerade läuft, zeigt immer die Seite, auf der es gestartet wurde – ein Wechsel der Seite unterbricht nichts.

---
