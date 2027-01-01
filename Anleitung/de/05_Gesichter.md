# Fotiqueta – Gesichter & Haustiere

*Teil 05 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

Dieser Teil beschreibt zwei Werkzeuge mit derselben Bedienung: die **Gesichtserkennung** (Personen, Seite
„Gesichter“) und die **Wiedererkennung Ihrer Haustiere** (Hunde und Katzen, Seite „Haustiere“, weiter unten).

## Seite „Gesichter“

Die Gesichtserkennung findet Gesichter in Ihren Fotos, schlägt Namen vor und schreibt bestätigte Namen im üblichen
Standard in die Fotos – den lesen z. B. digiKam und Lightroom. **Alles läuft lokal**, ohne Grafikkarte (etwa 0,3 s je Foto) und auch ohne KI-Server.
Grundlage sind zwei frei lizenzierte Modelle im Ordner `modelle` neben der EXE: YuNet findet die Gesichter, SFace
bildet einen „Fingerabdruck“ je Gesicht.

### In drei Schritten

Oben steht die **Foto-Bibliothek**: der **oberste Ordner aller Fotos**, in denen Gesichter schon benannt sind – z. B.
in Ihrer Fotoverwaltung oder mit Fotiqueta (meist Ihr ganzer Bilder-Ordner). Sie ist nicht zu verwechseln mit dem **Bilderordner** im Kopf, der gerade
bearbeitet wird. Darunter die drei Schritte, jeweils mit ihrem Stand:

| Schritt | Knopf | Wirkung |
|---|---|---|
| **1** | **Namen lernen** | Liest alle schon benannten Gesichter der Foto-Bibliothek und merkt sich, wie Ihre Personen aussehen. Beim ersten Mal dauert es: Einlesen der vorhandenen Namen (bei rund 15.000 Fotos etwa 5 Minuten), dann etwa 0,3 s je Foto mit Gesicht (insgesamt rund 20 Minuten). Danach nur neue oder geänderte Fotos. |
| **2** | **Gesichter suchen** | Sucht die Gesichter im Bilderordner samt Unterordnern, auch ohne zu taggen – z. B. für alte, schon getaggte Ordner. Schon untersuchte, unveränderte Fotos werden übersprungen. |
| **3** | **Gesichter zuordnen** | Öffnet das Fenster zum Bestätigen (unten) – „37 offen“ nennt die Gesichter, die auf eine Entscheidung warten. |

Der **nächste offene Schritt** ist blau umrahmt und hat den blauen Knopf; erledigte Schritte zeigen „✓ erledigt“,
spätere sind grau („erst nach Schritt 1“). Ein rotes Schild sagt, was fehlt („offen · noch nie gelernt“, „noch nicht
durchsucht“), ein oranges, wenn das Gelernte veraltet ist („312 neue Fotos seit dem Lernen“). Die Zeile darunter fasst
zusammen und führt mit **„Weiter mit Schritt N →“** direkt weiter. Das Zahl-Schild bei „Gesichter“ in der Seitenleiste
nennt die offenen Gesichter im Bilderordner; ist alles durchsucht und zugeordnet, steht dort ein grünes ✓.

Während Lernen, Suchen oder Schreiben läuft, erscheint darunter eine Zeile mit **Pause** (links, gelb) und dem roten Knopf
**Stoppen** (rechts). **Pause** hält vor dem nächsten Foto an, **▶ Fortsetzen** macht dort weiter; die
Pause zählt nicht zur Restzeit ([Oberfläche](03_Oberflaeche.md), „Start, Pause und Stoppen“). Stoppen wirkt auch während
des Einlesens der vorhandenen Namen; was bis dahin gelernt bzw. gesucht wurde, bleibt gespeichert, beim nächsten Mal
geht es dort weiter. Fortschritt und Restzeit stehen über dem Protokoll unten – auch schon beim Einlesen der Namen
(„Namen aus den Fotos einlesen: 2.400/17.788 Fotos, noch ca. 4 min“), das bei großen Ordnern einige Minuten dauert.

Solange irgendwo ein Lauf oder eine Aufgabe arbeitet, sind die Knöpfe der Seiten „Gesichter“ und „Haustiere“ grau („Es
läuft gerade ein Vorgang“); danach stehen die Zahlen wieder da.

**Empfohlene Reihenfolge:** einmal **Namen lernen** ganz durchlaufen lassen, danach taggen bzw. Gesichter suchen –
dann kommen die Vorschläge sofort. Späteres Lernen wirkt auch rückwirkend: Die Vorschläge werden beim Öffnen des
Fensters aus den gespeicherten Fingerabdrücken neu berechnet, neu suchen ist nicht nötig.

### Beim Taggen

| Einstellung | Wirkung |
|---|---|
| Beim Taggen die Gesichter gleich mitsuchen | Nach dem letzten Foto eines normalen Durchlaufs werden die Gesichter der bearbeiteten Fotos gesucht. Namen werden dabei **nicht** geschrieben – das geschieht erst unter „Gesichter zuordnen“. |
| auch im Vergleichsmodus | Sucht auch nach einem Vergleichslauf (schreibt ebenfalls nichts). Nur bedienbar, wenn „gleich mitsuchen“ an ist. Bei „Nur analysieren“ wird nie gesucht. |

Das Häkchen „Beim Taggen die Gesichter gleich mitsuchen“ steht auch unter „Fotos taggen › Durchlauf“ – es ist dieselbe
Einstellung. Ebenso das Häkchen für die Tiere.

### Anzeige & Vorschläge

*Mindestbreite eines Gesichts* (Standard 80 Pixel) und *Mindestschärfe* (100) blenden kleine oder unscharfe Gesichter
aus. *Vorschläge* (vorsichtig … großzügig) bestimmt, ab welcher Ähnlichkeit ein Name vorgeschlagen wird; *Unbekannte
gruppieren* (streng … locker), wie ähnlich unbekannte Gesichter sein müssen, um als dieselbe Person zu gelten.
**Standardwerte** setzt alles zurück. Änderungen wirken sofort im offenen Fenster. Der Knopf **Einstellungen …** im
Fenster führt hierher.

### Datenschutz & Personen-Zweig

Die Fingerabdrücke und Gesichtsbilder sind **biometrische Daten**. Sie bleiben auf diesem Rechner in
`%APPDATA%\Fotiqueta\Gesichter`; **Lernsammlung und Gesichter-Daten löschen …** entfernt sie vollständig (auch aus den
automatischen Sicherungen vor einem Import). Beim Umzug auf einen neuen Rechner kommen sie nur mit, wenn Sie es
ausdrücklich wählen ([Einrichten](01_Installation.md)). *Zweig für Personennamen* (Standard „Personen“, wie in
Fotoverwaltungen üblich) ist der Zweig, unter dem die Personen-Tags stehen.

## Fenster „Gesichter zuordnen“

Zu öffnen über Schritt 3 der Seite **Gesichter** oder aus der Zeile
„Jetzt zuordnen →“. Sind Fotos noch nicht durchsucht, fragt Fotiqueta vorher: **Jetzt suchen** (danach öffnet sich
das Fenster), **Sofort öffnen** (diese Fotos fehlen dann im Fenster) oder **Abbrechen**.

| Bereich | Inhalt |
|---|---|
| Kopf | Name des Bilderordners, „Offen: N Gesichter in M Fotos“; **Neu einlesen**, **Einstellungen …**, **Schließen**. |
| Gruppen (links) | **Vorschläge** – je Person mit Personenbild; **Unbekannt** – „Unbekannt 1, 2 …“ (ähnliche unbekannte Gesichter derselben Person) und „Einzelne“; **Schon in den Fotos benannt** – zuerst „Prüfen“ (vorhandene Namen, die einer anderen Person deutlich ähnlicher sehen; Taste B „Vorhandenen Namen behalten“; erscheint nur, wenn es etwas zu prüfen gibt), darunter **je Person eine Gruppe** mit Personenbild und Anzahl, z. B. „Anna (12)“ – so sieht man, wer im Ordner schon benannt ist (auch mit B behaltene Namen); **Erledigt / zurückgestellt** – Später, Bestätigt, Ignoriert, Kein Gesicht. |
| Gesichter (Mitte) | Kacheln mit der Ähnlichkeit als Schild links oben im Bild, darunter Name und Stand in der Farbe des Typs (siehe unten). Bildgröße Klein/Mittel/Groß rechts oben; für „Groß“ schneidet Fotiqueta schärfere Bilder aus den Fotos nach. „neu“ markiert frisch berechnete Vorschläge. Ist erst **eine** Person gelernt, gibt es höchstens „bitte prüfen“ – „sicher“ braucht den Vergleich mit einer zweiten. |
| Vorschau (rechts) | **Das ganze Foto** mit allen Gesichtern und ihren Namen bzw. Vorschlägen – ein Klick öffnet die Großansicht mit Zoom, in der die Tasten ebenfalls wirken. Darunter Vorschlag, Ähnlichkeit und die nächstähnliche Person; die Knöpfe stehen fest am unteren Rand. |

**Farben der Kacheln:**

| Anzeige | Bedeutung |
|---|---|
| **sicher** – grüne Schrift, kein Rahmen | Der Vorschlag passt sehr gut. |
| **bitte prüfen** – gelber Rahmen | Ähnlich, aber nicht eindeutig: ansehen. |
| **unbekannt** – grauer Rahmen | Kein passender Name bekannt. |
| **✓ bestätigt** – dunkelgrüner Rahmen | Schon entschieden, noch nicht unbedingt in die Fotos geschrieben. |
| **anderer Name** – dicker roter Rahmen | Der Vorschlag hat sich inzwischen geändert und passt nicht mehr zur offenen Gruppe. |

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
| Markieren | Strg+A, Rahmen aufziehen, Strg/Umschalt+Klick, Leertaste | Mehrere Gesichter auf einmal; Knöpfe zeigen die Anzahl („Bestätigen (3)“). |
| **Sichere markieren** | – | Markiert nur die grünen Gesichter der Gruppe; danach mit Enter gemeinsam bestätigen. Gut für große Gruppen, in denen auch unsichere Vorschläge stehen. |

**Anderer Name in der Gruppe:** Über den Bildern steht dann z. B. „1 anderer Name: Ben – anzeigen“. Ein Klick springt
zum Gesicht; mit der Leertaste nehmen Sie es aus der Auswahl. Fahren Sie mit der Maus über **Bestätigen**, sehen Sie
alle Namen mit Anzahl.

**Großansicht mit Zoom:** Das Mausrad vergrößert an der Stelle des Mauszeigers (bis achtfach), mit gedrückter
Maustaste verschieben Sie den Ausschnitt. Dazu gibt es rechts unten **−**, **+** und **Ganzes Bild** (Tasten −, +, 0).
Ein Klick auf ein anderes Gesicht wählt es.

Nach jeder Entscheidung werden die Vorschläge neu berechnet: **Einmal einen neuen Namen vergeben – und dieselbe
Person wird in den übrigen Fotos sofort vorgeschlagen.** (Erprobt: eine neue Person einmal benannt, 62 weitere
Gesichter sofort vorgeschlagen, 67 Fotos geschrieben, alle richtig.) „Alle übrigen Unbekannten ignorieren …“ räumt
nach dem Durchsehen auf; „Als Personenbild“ wählt das Bild einer Person in der Liste.

**In Fotos schreiben** (unten rechts, grün, sobald etwas offen ist) schreibt alle bestätigten Namen als
Gesichtsbereich (MWG und Microsoft) und Personen-Tags (TagsList „Personen/…“, Lightroom-Hierarchie, Subject,
IPTC) – im üblichen Standard, den Fotoverwaltungen wie digiKam und Lightroom lesen. Auch vorhandene Namen lassen sich so
korrigieren. Hat ein Foto noch keine Tagliste, legt Fotiqueta sie mit den vorhandenen Schlagwörtern an.

- **Immer mit Sicherung**, unabhängig vom Modus unter „Fotos taggen“ – rückgängig unter „Sicherungen“ (Art „Gesichter
  zuordnen“; ohne Sicherungsordner als `…_original`-Datei neben dem Foto).
- Das Fenster verschwindet so lange, das Schreiben läuft im Hauptfenster weiter (Fortschritt mit Balken und Restzeit,
  „Foto 3 von 64“, im Protokoll der Seite „Gesichter“). Das Hauptfenster kommt dabei nach vorne; danach ist das Zuordnen-Fenster wieder da.
- **Pause** und **Stoppen** wirken vor dem nächsten Foto; die übrigen Namen bleiben bestätigt und lassen sich später schreiben.
- Schließen mit bestätigten, noch nicht geschriebenen Namen: Rückfrage **Jetzt schreiben / Später (bleibt
  gespeichert) / Abbrechen**. **Esc** schließt ebenfalls (mit derselben Rückfrage).
- **In der Fotoverwaltung danach die Metadaten neu einlesen** (digiKam: „Metadaten aus Dateien neu einlesen“, siehe
  [Ihre Fotoverwaltung](13_digiKam.md)) – sonst behält sie die alten Namen. Vor dem ersten Schreiben am
  besten an einer Kopie einiger Fotos ausprobieren.

> **Grenzen:** Babys und Kleinkinder werden leicht verwechselt; sehr kleine, unscharfe oder stark gedrehte Gesichter
> werden ausgeblendet. „sicher“-Vorschläge waren in Tests praktisch immer richtig, „bitte prüfen“ sollte man ansehen.

## Seite „Haustiere“

Fotiqueta findet **Hunde und Katzen** in Ihren Fotos und erkennt **Ihre eigenen Tiere** wieder. Bestätigte Namen
kommen als Tag **„Haustiere/Name“** in die Fotos (z. B. „Haustiere/Cora“) – Fotoverwaltungen wie digiKam zeigen sie
unter „Haustiere“, getrennt von den Personen. Alles läuft lokal und ohne Grafikkarte (etwa 0,12 s je Foto). Grundlage sind zwei frei
lizenzierte Modelle im Ordner `modelle`: NanoDet findet die Tiere, DINOv2 bildet einen „Fingerabdruck“ je Tier.

Anders als bei den Gesichtern braucht es **keine Vorarbeit**: Fotiqueta lernt beim Zuordnen. Beim ersten
Mal benennen Sie eine Gruppe ähnlicher Tiere – danach werden dieselben Tiere in den übrigen Fotos vorgeschlagen.

### In zwei Schritten

| Schritt | Knopf | Wirkung |
|---|---|---|
| **1** | **Tiere suchen** | Sucht Hunde und Katzen im Bilderordner samt Unterordnern. Schon untersuchte, unveränderte Fotos werden übersprungen. |
| **2** | **Tiere zuordnen** | Öffnet das Fenster zum Benennen und Bestätigen (unten) – „5 offen“ nennt die Tiere, die auf eine Entscheidung warten. |

Stand, Farben und die Zeile „Weiter mit Schritt N →“ bzw. „Jetzt zuordnen →“ funktionieren wie bei den Gesichtern;
das Zahl-Schild bei „Haustiere“ in der Seitenleiste nennt die offenen Tiere (✓, wenn alles erledigt ist). Während Suchen, Lernen oder Schreiben
läuft, erscheint der rote Knopf **Stoppen** – der bisherige Stand bleibt gespeichert. Links davon steht **Pause**.

### Beim Taggen

| Einstellung | Wirkung |
|---|---|
| Beim Taggen die Tiere gleich mitsuchen | Standard: an. Nach dem letzten Foto eines normalen Durchlaufs werden die Tiere der bearbeiteten Fotos gesucht. Namen werden dabei **nicht** geschrieben. |
| auch im Vergleichsmodus | Sucht auch nach einem Vergleichslauf (schreibt ebenfalls nichts). Nur bedienbar, wenn „gleich mitsuchen“ an ist. Bei „Nur analysieren“ wird nie gesucht. |

### Anzeige & Vorschläge

| Einstellung | Wirkung |
|---|---|
| Mindestgröße eines Tiers | 64 Pixel ist der Standardwert (kürzere Seite, bezogen auf ein Foto mit 1.600 px langer Seite). Kleinere Tiere – weit weg, im Hintergrund – werden nicht vorgelegt. |
| Mindestschärfe eines Tiers | 40 ist der Standardwert, 0 = aus. Verwischte Tiere werden nicht vorgelegt. Eigene Skala, nicht vergleichbar mit der Gesichtsschärfe; dunkle Tiere haben von Natur aus niedrigere Werte. |
| Vorschläge / Unbekannte gruppieren | Regler wie bei den Gesichtern; die Mitte ist die im Test erprobte Einstellung. **Standardwerte** setzt alles zurück. |

### Lernen, Datenschutz & Zweig

Die Tier-Daten (Fingerabdrücke, Ausschnitte, Ihre Entscheidungen je Ordner) bleiben auf diesem Rechner in
`%APPDATA%\Fotiqueta\Tiere`; **Tier-Daten löschen …** entfernt sie (die Namen in den Fotos bleiben). Es sind keine
biometrischen Daten von Personen – beim Umzug auf einen neuen Rechner kommen sie deshalb immer mit
([Einrichten](01_Installation.md)).

**Aus der Foto-Bibliothek lernen** ist nur nötig, wenn Tiernamen schon als Tag „Haustiere/Name“ in Fotos der
Foto-Bibliothek stehen (Seite „Gesichter“) – etwa auf einem zweiten Rechner oder nach „Tier-Daten löschen“. Gelernt
wird aus Fotos mit genau einem Tier und einem Namen. *Zweig für Tiernamen* (Standard „Haustiere“) heißt bewusst nicht
„Tiere“: Dort führen viele Sammlungen Tierarten („Tiere/Hund“). **Alles unter diesem Zweig gilt als Tiername** – legen
Sie dort also keine Tierarten ab (nicht „Haustiere/Hund“). Ein verschachtelter Zweig wie „Tiere/Haustiere“ geht auch;
leer lassen geht nicht.

Tiernamen sind wie Personennamen **geschützt**: Kein KI-Lauf, kein „ALLE vorhandenen Tags ersetzen“ und keine Liste
unerwünschter Wörter entfernt sie. Im Tag-Editor erscheinen sie als normale Tags und lassen sich dort auch
korrigieren; besser geht es aber hier, weil Fotiqueta dabei dazulernt.

## Fenster „Tiere zuordnen“

Aufbau, Tasten, Großansicht, Markieren und Rückgängig sind dieselben wie im Fenster „Gesichter zuordnen“ (oben). Die
Unterschiede:

| Bereich / Aktion | Bei den Tieren |
|---|---|
| Gruppen | **Vorschläge** je Tier mit Tierbild; **Unbekannt** – Gruppen ähnlicher Tiere und „Einzelne“; **Schon benannt (Tag „Haustiere/…“)** – „Prüfen“ (nur wenn es etwas zu prüfen gibt) und je Tier eine Gruppe mit Anzahl, z. B. „Cora (64)“. |
| Erster Start | Es gibt noch keine Vorschläge. Eine Gruppe unter „Unbekannt“ markieren (Strg+A) und mit **Neuer Name …** (Strg+N) benennen – ähnliche Fotos derselben Situation landen oft gemeinsam in einer Gruppe. Danach kommen Vorschläge in anderen Fotos. |
| Ignorieren | **I** – echtes Tier, aber nicht Ihres (fremder Hund, Tier im Zoo): wird nie wieder vorgelegt. „Alle übrigen Unbekannten ignorieren …“ räumt fremde Tiere auf einmal weg. |
| Kein Tier | **K** – der Tierfinder hat sich geirrt (Stein, Schatten, Kissen …). |
| „doppelt?“ | Kachel mit gelbem Rahmen, „doppelt?“ und „wie Cora“: Das Tier gleicht stark einem Namen, der **in diesem Foto schon vergeben** ist – meist dasselbe Tier zweimal gefunden. Mit **I** ignorieren (oder K); ist es doch ein anderes Tier, Namen zuweisen. |
| In Fotos schreiben | Schreibt nur den Tag „Haustiere/Name“ (TagsList, Lightroom-Hierarchie „Haustiere\|Name“, Subject, IPTC) – **keinen Rahmen**. Immer mit Sicherung, rückgängig unter „Sicherungen“ (Art „Tiere zuordnen“). Eine Korrektur entfernt den alten Namen – außer ein anderes Tier im Foto heißt noch so; eine gleichnamige Person behält ihr Schlagwort. |

Danach in der Fotoverwaltung die **Metadaten neu einlesen** (digiKam: „Metadaten aus Dateien neu einlesen“).

> **Erfahrungen aus dem Test** (eigene Fotos aus zwei Jahren): Der eigene Hund wurde über Monate und Situationen
> hinweg wiedererkannt (drinnen, Schnee, Wiese, Auto), ein fremder Hund blieb sauber getrennt, und kein fremdes Tier
> bekam einen „sicheren“ Namen. Fehlfunde des Tierfinders (Steine, Schatten) bekommen von selbst keinen Vorschlag.
> **Grenzen:** Die Angabe Hund/Katze des Tierfinders ist unzuverlässig (liegende Hunde gelten oft als Katze) und wird
> deshalb nie als Tag geschrieben. Größtes Risiko sind fremde Tiere **derselben Rasse und Farbe** – Vorschläge darum
> wie bei den Gesichtern kurz ansehen. Ist erst **ein** Tier gelernt, gibt es höchstens „bitte prüfen“. Ein kleines
> zweites Tier, das fast ganz auf oder vor einem großen liegt (Welpe auf dem Hund), wird nicht gefunden – bewusst so,
> damit derselbe Hund nicht doppelt zählt (Kopf und ganzer Hund).
