# Fotiqueta – Fotos taggen

*Teil 04 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Fotos taggen“ – Unterreiter „Durchlauf“

Die Seite „Fotos taggen“ ist der Kern von Fotiqueta: Hier wählen Sie den **Modus**, prüfen die Optionen in vier
Unterreitern und starten den Lauf. Aufbau, Aktionsleiste, Statuswerte und Protokoll beschreibt
[Oberfläche](03_Oberflaeche.md); dieser Teil erklärt den Modus und den Unterreiter **Durchlauf**. Die anderen
Unterreiter: [KI & Kontext](10_KI.md), [Schlagwörter](09_Schlagwoerter.md), [Metadaten](08_Metadaten_schreiben.md).

### Modus

| Modus | Wirkung |
|---|---|
| **Normaler Durchlauf** | Die KI analysiert, Tags und Beschreibung werden geschrieben – **immer mit Sicherung**, jeder Lauf lässt sich unter „Sicherungen“ zurücknehmen. Schild rechts: grün „Sicherung aktiv · rückgängig möglich“. |
| **Vergleichsmodus** | Die KI analysiert, die Ergebnisse landen nur im Bericht und in `_Modellvergleich_Uebersicht.csv`. **Die Fotos bleiben unverändert.** Je Modell einen Lauf machen. Unter „Ablauf“ optional eine **Bezeichnung**, z. B. „ohne Vorlage“ – um Einstellungen mit demselben Modell zu vergleichen. |
| **Nur analysieren** | Zählt nur, welche Fotos schon Tags haben, und schreibt einen Bericht. **Nichts wird verändert**, ein KI-Server wird nicht gebraucht. Ist unter „Technik & System“ **„Ohne KI“** gewählt, ist das der einzige mögliche Modus – die beiden anderen sind dann ausgegraut. Die Optionen zum Überspringen und die Ortsdaten sind dabei ausgegraut – sie wirken nur, wenn die KI die Fotos ansieht. |

Was im gewählten Modus nicht wirken kann, ist ausgegraut – z. B. die Bezeichnung außerhalb des Vergleichsmodus.

### Ablauf

| Einstellung | Wirkung / Empfehlung |
|---|---|
| Vergleichsmodus: Bezeichnung (optional) | Nur im Vergleichsmodus: Zusatz zum Modellnamen in der Vergleichsübersicht. |
| Probelauf: nach [N] verarbeiteten Bildern stoppen | Beim ersten Start **an** mit 3 Bildern. Gezählt werden tatsächlich bearbeitete Fotos (im Vergleichsmodus analysierte); übersprungene zählen nicht. Für den ganzen Ordner ausschalten. |
| Am Ende speichern: ✓ Lauf-Übersicht ✓ Inhaltsverzeichnis | Standard: beide an. Die **Lauf-Übersicht** (HTML neben dem CSV-Bericht) zeigt, was der Lauf je Foto geändert hat; das **Inhaltsverzeichnis** zeigt, was jetzt in den Fotos steht (siehe unten „Lauf-Übersicht und Inhaltsverzeichnis“). Bei „Nur analysieren“ ist die Lauf-Übersicht ausgegraut – das Inhaltsverzeichnis entsteht in allen Modi. |
| Beim Taggen die Gesichter gleich mitsuchen | Sucht nach dem letzten Foto die Gesichter. Dasselbe Häkchen wie auf der Seite „Gesichter“ ([Gesichter](05_Gesichter.md)) – eine Änderung gilt an beiden Stellen. Bei „Nur analysieren“ ausgegraut; im Vergleichsmodus steht „nicht im Vergleichsmodus“ daneben, solange das auf der Seite „Gesichter“ nicht eigens eingeschaltet ist. |
| Beim Taggen die Tiere gleich mitsuchen | Ebenso für Hunde und Katzen – dasselbe Häkchen wie auf der Seite „Haustiere“. |
| Am Ende den Rechner herunterfahren | Für lange Läufe über Nacht. Gilt **nur für den nächsten Lauf** (wird nicht gespeichert). Heruntergefahren wird nur nach einem normal beendeten Lauf – nicht, wenn Sie selbst *Stoppen* drücken – mit **2 Minuten Vorwarnung** und dem Knopf **Herunterfahren abbrechen** (danach erscheint die Zusammenfassung). Ergebnis und Bericht sind gespeichert. **Beim nächsten Start** zeigt Fotiqueta einmal die Zusammenfassung dieses Laufs – „Der letzte Lauf ist heute Nacht um 03:12 fertig geworden …“ – mit denselben Knöpfen wie am Laufende. |

### Welche Bilder überspringen?

| Einstellung | Wirkung / Empfehlung |
|---|---|
| **Schon mit diesem KI-Modell getaggte Bilder überspringen** | Standard: an. Ein erneuter Lauf mit demselben Modell liefert nur andere, nicht bessere Tags. Mit einem neuen Modell werden die Fotos automatisch neu getaggt ([KI & Kontext, Modelle, Technik](10_KI.md)). Ausschalten, wenn geänderte Synonyme oder Regeln auf schon getaggte Fotos wirken sollen. Im Vergleichsmodus ausgegraut: Ein Vergleich prüft absichtlich auch Fotos, die mit diesem Modell schon getaggt sind. |
| Alle bereits getaggten Bilder überspringen | Fotos mit Tags oder Beschreibung (auch aus anderen Programmen) werden ausgelassen – Personen allein und Ordner-Angaben allein zählen nicht (steht im Hinweis am Häkchen). Für Nachträge neuer Fotos. |
| Alle von Fotiqueta bearbeiteten Bilder überspringen | Zum Fortsetzen nach einem Abbruch. |
| **Fast schwarze, weiße, einfarbige oder völlig unscharfe Bilder ohne KI überspringen** | Standard: an. Vor der KI wird jedes Foto kurz technisch geprüft. Versehentliche Aufnahmen (z. B. in der Tasche ausgelöst, Finger vor der Linse) bleiben unverändert, landen bei den Problemfotos und zählen nicht als KI-Fehler. |
| **Möglicherweise unscharfe Bilder melden** + **Grenze** | Standard: an, Grenze 180. Unscharfe Fotos werden trotzdem getaggt, aber im Bericht und bei den Problemfotos genannt – mit ihrem Schärfewert. Gewollte Unschärfe (Nebel, Nacht, Hintergrund) kann ebenfalls gemeldet werden. Höhere Grenze = mehr Meldungen. |

Sehr große Fotos (z. B. 200 Megapixel aus neuen Handys) werden normal verarbeitet und dafür verkleinert eingelesen.

### Ordner-Angaben

Manches weiß nur der Fotograf: was auf den Fotos eines Ordners zu sehen ist („Thunfisch“, nicht „Karpfen“), zu welchem
Anlass sie entstanden sind oder wo, wenn die Kamera kein GPS hatte. Das legen Sie in den **Ordner-Angaben** fest –
feste Tags, Alben und den Ort für Fotos ohne GPS, je Ordner und für alle Unterordner. Der Knopf **Ordner-Angaben …** im Rahmen
„Ordner-Angaben (gelten auch für Unterordner)“ öffnet dasselbe Fenster wie die Seite **Ordner-Angaben** in der
Seitenleiste; im Tag-Editor stehen die Angaben links unter dem Ordnerbaum.

- Die festen Tags und Alben kommen bei jedem Lauf in **jedes** Foto des Ordners, der Ort in Fotos **ohne GPS** – und
  Tags und Ort gehen als Hinweis an die KI. Auch Fotos, die der Lauf überspringt („schon mit diesem Modell getaggt“,
  „bereits getaggt“), bekommen fehlende Angaben – dann ohne KI-Anfrage, nur das Fehlende; im Bericht steht
  „Ordner-Angaben nachgetragen (ohne KI)“. Ein aus den Angaben genommenes Album nimmt der Lauf wieder heraus. Im Test mit einem Ordner voller Fischfotos schrieb ein Modell ohne Hinweis bei 27 Fotos eine
  falsche Fischart, mit Hinweis noch bei 7.
- Der Laufbeginn listet die Ordner mit Angaben (feste Tags, Alben, Ort, „Wird entfernt: …“), die Start-Rückfrage nennt
  sie.
- Alles Weitere – Fenster, Felder, Ändern und Entfernen – steht unter
  [Tags bearbeiten und Ordner-Angaben](06_Tag_Editor.md).

### Ortsdaten (GPS & OpenStreetMap)

| Einstellung | Wirkung / Empfehlung |
|---|---|
| GPS verwenden | Wandelt die GPS-Koordinaten in Ortsnamen um: Ort, Bundesland, Land als Tags. **Sendet die Koordinaten an OpenStreetMap.** Aus = alles bleibt lokal. Fotos mit den Platzhalter-Koordinaten 0, 0 (manche Apps und Messenger) gelten als „ohne GPS“ – dafür wird nichts gesendet. |
| *vor der KI / nach der KI* | **vor der KI** (Standard): Fotiqueta fragt erst OpenStreetMap und gibt den Ort der KI als Hinweis mit – sie kann Bauwerke, Tiere, Pflanzen oder Speisen genauer benennen und soll nichts nennen, nur weil es zum Ort passt. **nach der KI**: Die KI beschreibt nur, was sie sieht, und erfährt den Ort nicht. Die Ortstags sind in beiden Fällen gleich. Vergleichen lässt es sich mit zwei Läufen im Vergleichsmodus. |
| *(Sprache der Ortsnamen)* | Ortsnamen kommen in der **Sprache der Tags** („Oberösterreich“ bei Deutsch, „Upper Austria“ bei Englisch, „Alta Austria“ bei Spanisch). Wechselt man die Sprache der Tags, stehen in einem schon getaggten Bestand danach beide Formen nebeneinander – vorhandene Ortstags bleiben, wie sie sind. |
| Vorsilben entfernen | Mit Komma getrennt. Standard: „Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde“ – z. B. „Marktgemeinde Musterdorf“ → „Musterdorf“, „Parroquia San José“ → „San José“. Nur ganze Wörter am Anfang („Gemeindeberg“ bleibt). |
| Abschalten nach Fehlern in Folge | Schutz bei Ausfall von OpenStreetMap (0 = nie). |

## Start, Rückfrage und Zusammenfassung

**Vor einem schreibenden Lauf** fragt Fotiqueta nach – **nur** beim normalen Durchlauf; im Vergleichsmodus und bei
„Nur analysieren“ wird nichts geschrieben, daher kommt dort keine Rückfrage. Sie ist bewusst kurz: oben grün
**„SICHERUNG IST AN“**, darunter der **Ordner** (gekürzt, der volle Pfad erscheint beim Darüberfahren) und eine Liste
mit Haken – **✓** an, **–** aus: Probelauf (wenn an), Ortsnamen aus GPS, Gesichter und Tiere mitsuchen, **alles, was
vorhandene Inhalte ändert** (frühere KI-Tags und Beschreibungen ersetzen, Unerwünschte und Synonyme auch auf vorhandene
Tags, Alle Tags ersetzen), Ordner-Angaben (wenn welche gelten), Lauf-Übersicht und Inhaltsverzeichnis,
Herunterfahren (wenn an); Überspring-Optionen nur, wenn sie vom Standard abweichen. Dann die **Sprache der Tags**. Ist **„ALLE vorhandenen Tags ersetzen“** an, steht zusätzlich ein roter Kasten darunter. Hat ein neuer Ordner
noch unsaubere Dateinamen („(1)“, Leerzeichen), steht dort ein gelber **Tipp** mit dem Knopf **„Zuerst Ordner
bereinigen“**. Knöpfe: **Starten** (vorausgewählt), ggf. **Zuerst Ordner bereinigen**, **Abbrechen**.

Ohne Sicherung startet Fotiqueta nie. „ALLE vorhandenen Tags ersetzen“ startet nur mit Sicherungsordner, weil es auch
Ihre eigenen Tags entfernt ([Metadaten schreiben](08_Metadaten_schreiben.md)).

**Während des Laufs** wird **▶ Start** zu **Pause**: Fotiqueta hält vor dem nächsten Foto an (das aktuelle wird noch
fertig), **▶ Fortsetzen** macht dort weiter. So lässt sich ein langer Lauf am Laptop unterbrechen, um Akku zu sparen,
oder die Grafikkarte kurz für etwas anderes freigeben. Die Pause zählt nicht zur Restzeit. **■ Stoppen** rechts daneben
beendet den Lauf nach dem aktuellen Foto – auch aus der Pause; Protokoll und Bericht werden gespeichert, alles
Geschriebene lässt sich wie immer rückgängig machen. Die Pause gilt auch für die Gesichter- und Tiersuche am Ende des
Laufs. Mehr: [Oberfläche](03_Oberflaeche.md), „Start, Pause und Stoppen“.

**Am Ende jedes Laufs** erscheint die Zusammenfassung: Dauer, Ergebnis (z. B. „Aktualisiert: 12, Übersprungen: 3“),
wie sich der Lauf rückgängig machen lässt, Ort und der Name des Berichts. Was zu tun ist, zeigen farbige Kästen und
Schilder in Ampelfarben:

| Farbe | Bedeutung |
|---|---|
| 🔴 rot | **Fotos mit Fehler** (KI-, Bild- oder Schreibfehler) bzw. ein **Abbruch** – die Liste mit Grund steht am Ende der Ausgabe. |
| 🟡 gelb | **Bitte ansehen** (z. B. zu wenige Tags, möglicherweise unscharf – ohne die Fehler, die stehen schon rot darüber) und Hinweise der **Rechtschreibprüfung**. |
| 🟢 grün | **Ohne Fehler abgeschlossen** – nur, wenn es weder Fehler noch etwas zum Ansehen gab und der Lauf nicht gestoppt wurde. |
| 🔵 blau | Information, z. B. „Vergleichsmodus – es wurden keine Fotos verändert“ oder „Lauf gestoppt nach …“ – ein Stopp ist keine Warnung; gelb oder rot wird es nur, wenn es etwas anzusehen gibt oder Fehler auftraten. Nach dem Schließen der Meldung steht unten wieder „Bereit.“; wählen Sie einen anderen Bilderordner, werden auch die Zahlen und die Ausgabe des letzten Laufs geleert. |

Gibt es Problemfotos, ist **„Problemfotos ansehen (N)“** der hervorgehobene Knopf; daneben **Übersicht ansehen**
(Fenster „Lauf-Übersicht“ mit genau diesem Lauf), **Inhaltsverzeichnis** und **OK**. Nach einem Vergleichslauf öffnet
**Vergleich öffnen** die Vergleichstabelle; als Ergebnis steht dort z. B. „Verglichen: 10 Fotos“. Die Meldung bleibt
offen, bis Sie **OK** drücken – Sie können also nacheinander Übersicht und Inhaltsverzeichnis ansehen. Bei Fehlern oder
einem Abbruch ist die Überschrift rot.

Bekommt ein Foto von der KI zu wenige Tags, fragt Fotiqueta einmal nach. Reicht es danach immer noch nicht und hatte
das Foto noch keine KI-Tags, werden Beschreibung und Tags trotzdem geschrieben, und das Foto erscheint bei den
Problemfotos unter „Zu wenige KI-Tags“.

Fotos, die die KI auslässt (z. B. völlig unscharf oder ohne brauchbare Tags), bekommen trotzdem die **Ordner-Angaben**:
Album, feste Tags und den Ort, nur keine KI-Tags und keine Beschreibung. Sie erscheinen weiter bei den Problemfotos.
Die Zusammenfassung nennt ihre Zahl („3 Fotos ohne neue KI-Tags haben die Ordner-Angaben bekommen“), die Lauf-Übersicht
zeigt, was dazukam.

## Lauf-Übersicht und Inhaltsverzeichnis

Zwei Übersichten beantworten zwei verschiedene Fragen:

| | Lauf-Übersicht | Inhaltsverzeichnis |
|---|---|---|
| **Frage** | Was hat **dieser Lauf** gemacht? | Was steht **jetzt** in meinen Fotos? |
| **Datei** | Eine je Lauf, neben dem CSV-Bericht (`_Tagging_Auswertung_<Zeit>.html`) | Eine je Ordner: `Fotiqueta_Inhaltsverzeichnis.html` (wird ersetzt) |
| **Quelle** | Der CSV-Bericht des Laufs | Die Fotos selbst – auch, was danach im Tag-Editor geändert wurde |
| **Inhalt** | Zusammenfassung, Problemfotos, je Foto Tags und Beschreibung **vorher / nachher** (neu grün, entfernt rot durchgestrichen) | Fotos, mit/ohne Tags, Personen, Haustiere, **Fotos je Album**, Orte, häufigste Tags, Fotos ohne Tags, je Ordner jedes Foto |
| **Öffnen** | Knopf **Lauf-Übersicht** bzw. **Übersicht ansehen** am Laufende | Knopf **Inhalt** bzw. **Inhaltsverzeichnis** am Laufende, Seite „Alben“, im Tag-Editor **Inhaltsverzeichnis …** (neu erstellen) |

Beide sind einfache HTML-Dateien für jeden Browser – ohne Skripte, mit Links zu den Fotos, die auch nach einem Umzug
des Ordners stimmen. Vorschaubilder kommen nur auf Wunsch hinein („mit Vorschaubildern“; die Datei wird dann größer).

**Fenster „Lauf-Übersicht“:** Oben wählen Sie den Lauf (alle Berichte im Bilderordner, der neueste oben). Darunter
die Zusammenfassung mit dem Schild der Problemfotos (Klick = nur diese zeigen) und den häufigsten neuen Tags – Inhalt
und Orte getrennt. Filter: Alle, Problemfotos, geändert, unverändert, übersprungen, Fehler. Links die Fotos nach
Ordnern, rechts Vorschau, Tags vorher und nachher als Chips und die Beschreibung. Knöpfe: **Im Tag-Editor öffnen**
(auch Enter), **Foto öffnen** (auch Doppelklick), **Im Explorer zeigen**, **Im Browser öffnen** (schreibt die
HTML-Datei, auf Wunsch mit Vorschaubildern, mit Fortschrittsanzeige) und **CSV-Bericht öffnen**. Nach einem
Vergleichslauf heißt die Spalte „Vorschlag“ – geschrieben wurde nichts.

**Aufräumen:** Ältere Lauf-Übersichten lassen sich mit den Berichten unter „Ordner bereinigen › Alte Berichte
aufräumen …“ löschen ([Ordner bereinigen](12_Ordner_bereinigen.md)); das Inhaltsverzeichnis ist nie „alt“ und bleibt.

## Empfohlener Arbeitsablauf

1. **Fotoverwaltung schließen** (z. B. digiKam). KI-Server starten (LM Studio: Modell laden, Server einschalten).
2. In Fotiqueta Bilderordner und Modell wählen (KI-Server mit **Auswählen …**). Der Sicherungsordner ist vorbelegt
   (`Fotiqueta_Sicherung` im Benutzerordner); ändern unter „Technik & System“.
3. **Ordner bereinigen** – vor dem ersten Taggen ([Ordner bereinigen](12_Ordner_bereinigen.md)).
4. **Gute Vorgaben machen:** Ordner-Angaben für Ordner, deren Anlass, Tierart oder Ort Sie kennen; einzelne Fotos
   unter „Tags bearbeiten“. Aussagekräftige Ordnernamen („Thunfisch Mittelmeer“) helfen der KI ebenfalls.
5. **Probelauf im Vergleichsmodus**, z. B. 50 Fotos – nichts wird verändert. Ergebnis mit *Lauf-Übersicht* bzw.
   *Vergleich öffnen* ansehen.
6. Passt es: **Normaler Durchlauf**, Probelauf mit z. B. 20 Fotos – jetzt wird geschrieben.
7. Stichproben ansehen. Passt alles: Probelauf aus, den ganzen Ordner taggen. Brauchen Sie den Rechner zwischendurch
   (oder läuft der Laptop auf Akku), drücken Sie **Pause** und später **▶ Fortsetzen**.
8. **Lauf-Übersicht** und **Problemfotos** ansehen, im **Tag-Editor** nachbessern, Fotos in **Alben** einordnen, unter **Gesichter zuordnen** bzw. **Tiere zuordnen**
   die Vorschläge bestätigen und **In Fotos schreiben**.
9. In Ihrer Fotoverwaltung die **Metadaten aus den Dateien neu einlesen** ([Ihre Fotoverwaltung](13_digiKam.md)).

> **Neue Fotos später nachtaggen:** einfach erneut laufen lassen – „Schon mit diesem KI-Modell getaggte Bilder
> überspringen“ lässt bereits getaggte Fotos aus. Wer nur ganz leere Fotos will: „Alle bereits getaggten Bilder
> überspringen“ einschalten.

---
