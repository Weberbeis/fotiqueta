# Fotiqueta – Gesichter

*Teil 05 der Anleitung · Stand: Version V26.11.28 · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Gesichter“

Die Gesichtserkennung findet Gesichter in Ihren Fotos, schlägt Namen vor und schreibt bestätigte Namen so in die
Fotos, wie digiKam sie liest. **Alles läuft lokal**, ohne Grafikkarte (etwa 0,3 s je Foto) und auch ohne KI-Server.
Grundlage sind zwei frei lizenzierte Modelle im Ordner `modelle` neben der EXE: YuNet findet die Gesichter, SFace
bildet einen „Fingerabdruck“ je Gesicht.

### In drei Schritten

Oben steht die **Foto-Bibliothek**: der **oberste Ordner aller Fotos**, in denen Sie in digiKam Gesichter benannt
haben (z. B. Ihr ganzer Bilder-Ordner). Sie ist nicht zu verwechseln mit dem **Bilderordner** im Kopf, der gerade
bearbeitet wird. Darunter die drei Schritte, jeweils mit ihrem Stand:

| Schritt | Knopf | Wirkung |
|---|---|---|
| **1** | **Namen lernen** | Liest alle in digiKam benannten Gesichter der Foto-Bibliothek und merkt sich, wie Ihre Personen aussehen. Beim ersten Mal dauert es: Einlesen der digiKam-Namen (bei rund 15.000 Fotos etwa 5 Minuten), dann etwa 0,3 s je Foto mit Gesicht (insgesamt rund 20 Minuten). Danach nur neue oder geänderte Fotos. |
| **2** | **Gesichter suchen** | Sucht die Gesichter im Bilderordner samt Unterordnern, auch ohne zu taggen – z. B. für alte, schon getaggte Ordner. Schon untersuchte, unveränderte Fotos werden übersprungen. |
| **3** | **Gesichter zuordnen** | Öffnet das Fenster zum Bestätigen (unten) – „37 offen“ nennt die Gesichter, die auf eine Entscheidung warten. |

Der **nächste offene Schritt** ist blau umrahmt und hat den blauen Knopf; erledigte Schritte zeigen „✓ erledigt“,
spätere sind grau („erst nach Schritt 1“). Ein rotes Schild sagt, was fehlt („offen · noch nie gelernt“, „noch nicht
durchsucht“), ein oranges, wenn das Gelernte veraltet ist („312 neue Fotos seit dem Lernen“). Die Zeile darunter fasst
zusammen und führt mit **„Weiter mit Schritt N →“** direkt weiter. Das Zahl-Schild bei „Gesichter“ in der Seitenleiste
nennt die offenen Gesichter im Bilderordner.

Während Lernen oder Suchen läuft, erscheint darunter der rote Knopf **Lernen/Suchen stoppen**. Er wirkt auch während
des Einlesens der digiKam-Namen; was bis dahin gelernt bzw. gesucht wurde, bleibt gespeichert, beim nächsten Mal geht es dort weiter.
Fortschritt und Restzeit stehen über dem Protokoll unten – auch schon beim Einlesen der digiKam-Namen („Namen aus
digiKam einlesen: 2.400/17.788 Fotos, noch ca. 4 min“), das bei großen Ordnern einige Minuten dauert.

**Empfohlene Reihenfolge:** einmal **Namen lernen** ganz durchlaufen lassen, danach taggen bzw. Gesichter suchen –
dann kommen die Vorschläge sofort. Späteres Lernen wirkt auch rückwirkend: Die Vorschläge werden beim Öffnen des
Fensters aus den gespeicherten Fingerabdrücken neu berechnet, neu suchen ist nicht nötig.

### Beim Taggen

| Einstellung | Wirkung |
|---|---|
| Beim Taggen die Gesichter gleich mitsuchen | Nach dem letzten Foto eines normalen Durchlaufs werden die Gesichter der bearbeiteten Fotos gesucht. Namen werden dabei **nicht** geschrieben – das geschieht erst unter „Gesichter zuordnen“. |
| auch im Vergleichsmodus | Sucht auch nach einem Vergleichslauf (schreibt ebenfalls nichts). Nur bedienbar, wenn „gleich mitsuchen“ an ist. Bei „Nur analysieren“ wird nie gesucht. |

Unter „Fotos taggen › Durchlauf“ zeigt eine Zeile, ob im gewählten Modus mitgesucht wird.

### Anzeige & Vorschläge

*Mindestbreite eines Gesichts* (Standard 80 Pixel) und *Mindestschärfe* (100) blenden kleine oder unscharfe Gesichter
aus. *Vorschläge* (vorsichtig … großzügig) bestimmt, ab welcher Ähnlichkeit ein Name vorgeschlagen wird; *Unbekannte
gruppieren* (streng … locker), wie ähnlich unbekannte Gesichter sein müssen, um als dieselbe Person zu gelten.
**Standardwerte** setzt alles zurück. Änderungen wirken sofort im offenen Fenster. Der Knopf **Einstellungen …** im
Fenster führt hierher.

### Datenschutz & digiKam

Die Fingerabdrücke und Gesichtsbilder sind **biometrische Daten**. Sie bleiben auf diesem Rechner in
`%APPDATA%\Fotiqueta\Gesichter`; **Lernsammlung und Gesichter-Daten löschen …** entfernt sie vollständig (auch aus den
automatischen Sicherungen vor einem Import). Beim Umzug auf einen neuen Rechner kommen sie nur mit, wenn Sie es
ausdrücklich wählen ([Installation](01_Installation.md)). *digiKam-Zweig für Personen* (Standard „Personen“) ist der
Zweig, unter dem digiKam Personen-Tags führt.

## Fenster „Gesichter zuordnen“

Zu öffnen über Schritt 3, über **Gesichter zuordnen** in der Aktionsleiste von „Fotos taggen“ oder aus der Zeile
„Jetzt zuordnen →“. Sind Fotos noch nicht durchsucht, fragt Fotiqueta vorher, ob erst gesucht werden soll.

| Bereich | Inhalt |
|---|---|
| Kopf | Name des Bilderordners, „Offen: N Gesichter in M Fotos“; **Neu einlesen**, **Einstellungen …**, **Schließen**. |
| Gruppen (links) | **Vorschläge** – je Person mit Personenbild; **Unbekannt** – „Unbekannt 1, 2 …“ (ähnliche unbekannte Gesichter derselben Person) und „Einzelne“; **Schon in digiKam benannt** – darunter „Prüfen“ (vorhandene digiKam-Namen, die einer anderen Person deutlich ähnlicher sehen; Taste B „digiKam-Namen behalten“); **Erledigt / zurückgestellt** – Später, Bestätigt, Ignoriert, Kein Gesicht. |
| Gesichter (Mitte) | Kacheln mit „sicher“ (grün) oder „bitte prüfen“ (gelb) und der Ähnlichkeit; „neu“ markiert frisch berechnete Vorschläge. Kachelgröße Klein/Mittel/Groß. |
| Vorschau (rechts) | **Das ganze Foto** mit allen Gesichtern und ihren Namen bzw. Vorschlägen – ein Klick öffnet die Großansicht, in der die Tasten ebenfalls wirken. Darunter Vorschlag, Ähnlichkeit und die nächstähnliche Person. |

| Aktion | Taste | Wirkung |
|---|---|---|
| Bestätigen: *Name* | Enter | Vorschlag übernehmen (für alle markierten Gesichter). |
| Anderer Name … | N | Aus der Liste wählen – oben die 3 ähnlichsten Personen mit Personenbild. |
| Neuer Name … | Strg+N | Neuen Namen eintippen; er wird sofort Grundlage für weitere Vorschläge. |
| Später | S | Name wichtig, aber gerade nicht bekannt – kommt wieder. |
| Ignorieren (nicht zuordnen) | I | Echte, aber unwichtige Gesichter (Fest, Straße, Strand) – nie wieder vorgelegt. |
| Kein Gesicht (Fehlerkennung) | K | Kein Gesicht erkannt, wo keines ist. |
| Wieder offen | O | Entscheidung zurücksetzen. |
| Rückgängig | Strg+Z | Letzte Entscheidung zurück (übersteht auch einen Neustart). |
| Markieren | Strg+A, Rahmen aufziehen, Strg/Umschalt+Klick | Mehrere Gesichter auf einmal; Knöpfe zeigen die Anzahl („Bestätigen (3)“). |

Nach jeder Entscheidung werden die Vorschläge neu berechnet: **Einmal einen neuen Namen vergeben – und dieselbe
Person wird in den übrigen Fotos sofort vorgeschlagen.** (Erprobt: eine neue Person einmal benannt, 62 weitere
Gesichter sofort vorgeschlagen, 67 Fotos geschrieben, alle richtig.) „Alle übrigen Unbekannten ignorieren …“ räumt
nach dem Durchsehen auf; „Als Personenbild“ wählt das Bild einer Person in der Liste.

**In Fotos schreiben** (unten rechts, grün, sobald etwas offen ist) schreibt alle bestätigten Namen als
Gesichtsbereich (MWG und Microsoft) und Personen-Tags (TagsList „Personen/…“, Lightroom-Hierarchie, Subject,
IPTC) – so, wie digiKam sie liest. Auch vorhandene digiKam-Namen lassen sich so korrigieren.

- **Immer mit Sicherung**, unabhängig vom Modus unter „Fotos taggen“ – rückgängig unter „Sicherungen“ (Art „Gesichter
  zuordnen“; ohne Sicherungsordner als `…_original`-Datei neben dem Foto).
- Das Fenster schließt sich, das Schreiben läuft im Hauptfenster weiter (Fortschritt im Protokoll der Seite
  „Gesichter“). Das Hauptfenster kommt dabei nach vorne.
- **Stoppen** wirkt vor dem nächsten Foto; die übrigen Namen bleiben bestätigt und lassen sich später schreiben.
- Schließen mit bestätigten, noch nicht geschriebenen Namen: Rückfrage **Jetzt schreiben / Später (bleibt
  gespeichert) / Abbrechen**. **Esc** schließt ebenfalls (mit derselben Rückfrage).
- **In digiKam danach „Metadaten aus Dateien neu einlesen“** – sonst behält digiKam seine alten Namen. Vor dem ersten
  Schreiben am besten an einer Kopie einiger Fotos ausprobieren.

> **Grenzen:** Babys und Kleinkinder werden leicht verwechselt; sehr kleine, unscharfe oder stark gedrehte Gesichter
> werden ausgeblendet. „sicher“-Vorschläge waren in Tests praktisch immer richtig, „bitte prüfen“ sollte man ansehen.
