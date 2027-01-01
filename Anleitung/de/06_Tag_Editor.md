# Fotiqueta – Tags bearbeiten und Ordner-Angaben

*Teil 06 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Tags bearbeiten – der Tag-Editor

Mit dem Tag-Editor bearbeiten Sie die Tags **vieler Fotos auf einmal** von Hand: einen falschen Tag in allen Fotos
eines Ordners ersetzen, einen fehlenden ergänzen, den Ort korrigieren. Er ist die schnelle Ergänzung zur KI: Was die
KI nicht wissen kann (Anlass, Tierart, Ort ohne GPS), geben Sie hier vor – oder Sie verbessern danach, was sie falsch
erkannt hat.

**Typischer Fall:** 81 Fotos „Baum fällen“, die KI hat überall „Baum fällen“ geschrieben, gemeint war eine Linde; bei
5 Fotos hat das ungenaue Handy-GPS einen Nachbarort ergeben. Im Tag-Editor: alle Fotos markieren, „Baum fällen“ →
„Linde fällen“ ersetzen, die 5 Fotos markieren, Ort aus der Liste wählen, schreiben – eine Minute statt 86
Einzeländerungen.

Ein Klick auf **Tags bearbeiten** in der Seitenleiste (Gruppe NACHARBEIT) öffnet gleich das Fenster **Tag-Editor** für
den **Bilderordner** oben – genau über dem Hauptfenster. Fehlt der Bilderordner oder läuft gerade ein Lauf, kommt ein
Hinweis; die Seite erklärt dann den Ablauf in drei Schritten und hat den Knopf **Tag-Editor öffnen** für später.

## Aufbau des Fensters

| Bereich | Inhalt |
|---|---|
| Kopf | Der volle Pfad des Ordners („Wo bin ich?“), **Inhaltsverzeichnis …**, **Im Explorer zeigen**, **Anderen Ordner öffnen …**, **Schließen**. |
| Ordner (links) | Der Ordnerbaum unter dem gewählten Ordner, rechts daneben die **Zahl der Fotos** je Ordner (im Hintergrund gezählt). Ordner mit eigenen Ordner-Angaben haben einen **Punkt in Ampelfarbe** im Symbol (Erklärung darunter): grün = in allen Fotos gespeichert, gelb = nicht in allen Fotos gespeichert, grau = noch nicht geprüft. Darunter die **Ordner-Angaben** des gewählten Ordners als Anzeige – siehe unten. |
| Fotos (Mitte, der größte Teil) | Alle Fotos des Ordners als Kacheln, auf Wunsch **mit Unterordnern**. Größe **Klein / Mittel / Groß** (wird gemerkt). Fotos mit noch nicht geschriebenen Änderungen sind **grün umrandet**. |
| Bearbeiten (rechts) | Vorschau des markierten Fotos (mit Personen und GPS-Hinweis), **Tags der Auswahl**, **Beschreibung**, **Ort der Auswahl** und unten **Verwerfen** / **In ausgewählte Fotos schreiben (N)**. |

Die Trenner zwischen den Bereichen lassen sich verschieben; zusätzlicher Platz (z. B. maximiert) geht an die Fotos.

**Einlesen:** Die Fotos werden im Hintergrund eingelesen – das Fenster bleibt bedienbar. Über den Kacheln stehen dabei
ein schmaler Balken, **Einlesen abbrechen** und der Stand: erst „Fotos werden gezählt …“, dann „Tags werden gelesen:
120 von 580 Fotos · noch ~ 19 s“, am Ende „580 Fotos – eingelesen in 12 s“. Die ersten Fotos erscheinen schon, während
der Rest noch gelesen wird, und lassen sich gleich markieren. Liegen **mit
Unterordnern** mehr als 2.000 Fotos darunter, fragt das Fenster vorher: **Alle einlesen** oder **Nur diesen Ordner**.
Auf einem NAS oder in einem Cloud-Speicher, der die Fotos erst herunterlädt, dauert das Einlesen länger. Liegen im
gewählten Ordner selbst keine Fotos, aber in Unterordnern, steht in der Mitte „In diesem Ordner selbst liegen keine
Fotos – aber 580 in den Unterordnern.“ mit dem Knopf **Mit Unterordnern anzeigen**.

**Sehr große Ordner:** Auch mit zehntausenden Fotos bleibt das Fenster stabil. Fotiqueta hält nur die Vorschaubilder
rund um den sichtbaren Teil; rollen Sie weiter, erscheinen die Bilder kurz danach – erst die sichtbaren, dann die
darunter.

**Markieren:** Klick = ein Foto, Strg+Klick = dazu/weg, Umschalt+Klick = Bereich, **Rahmen aufziehen** = mehrere,
**Strg+A** = alle, **Esc** = Auswahl und Filter aufheben. **Doppelklick** auf eine Kachel oder die Vorschau öffnet
die Großansicht (←/→ blättern, Esc schließt).

## Tags der Auswahl

Die Tags der markierten Fotos stehen als **Chips** in einem Rahmen: **dunkel** = in allen markierten Fotos, **hell** =
nur in einigen (mit Anzahl, z. B. „Thunfisch 12/30“). Neu hinzugekommene Tags sind **grün**, zum Entfernen
vorgemerkte **rot durchgestrichen**, Personen **grau** (die bearbeiten Sie unter [Gesichter](05_Gesichter.md)),
geschützte Tags **fett**. Ein Klick markiert einen Chip (blau mit ✓; Strg/Umschalt: mehrere). Ohne markiertes Foto
oder ohne Tags sagt ein Hinweis im Rahmen, was zu tun ist. Tiernamen („Haustiere/Cora“) stehen hier als normale Tags
und lassen sich korrigieren – besser geht das aber unter [Haustiere](05_Gesichter.md), weil Fotiqueta dort dazulernt.
Fügen Sie einen schon vorhandenen Tiernamen hier weiteren Fotos hinzu, kommt er dort ebenfalls unter „Haustiere/…“.
**Alben** stehen als eigene Chips „Album: Name“; der Knopf **Alben …** öffnet das Fenster „Alben“
([Alben](17_Alben.md)).

| Aktion | Wirkung |
|---|---|
| ✎ Tag: … **Hinzufügen** | Ergänzt den Tag in allen markierten Fotos. Mehrere Tags mit Komma. Beim Tippen schlägt die Liste Tags aus dem Ordner und dem Vokabular vor. |
| **×** am Chip (oder markieren und **Entf**) | Nimmt den Tag aus allen markierten Fotos. |
| **Ersetzen …** | Ersetzt genau einen markierten Tag in allen markierten Fotos, die ihn tragen – auch nur die Schreibweise („thunfisch“ → „Thunfisch“). Der Tag bleibt dabei an seinem Platz in der Tag-Hierarchie. |
| **Fotos mit diesem Tag** (oder Doppelklick auf den Chip) | Zeigt und markiert nur die Fotos mit diesem Tag. Esc zeigt wieder alle. |
| Rechtsklick → **Tag schützen** / **Schutz aufheben** | Trägt den Tag in die Bibliothek `Geschuetzte_Tags.txt` ein bzw. nimmt ihn heraus. Geschützte Tags fallen beim Ersetzen nie weg (siehe [Schlagwörter und Bibliotheken](09_Schlagwoerter.md)); wirksam, solange unter „Fotos taggen › Schlagwörter“ **Schutzliste aktiv** an ist. |

## Beschreibung und Ort

**Beschreibung (nur bei einem Foto):** Ist genau ein Foto markiert, steht seine Beschreibung in einem hellblauen
Feld und lässt sich direkt ändern; **✎ hier ändern** in der Überschrift setzt den Cursor hinein. Sind mehrere oder
keine Fotos markiert, sagt ein Hinweis, dass die Beschreibung nur bei einem Foto bearbeitbar ist. Zeilenumbrüche
werden beim Schreiben zu Leerzeichen – die Beschreibung steht im Foto in einer Zeile.

**Ort der Auswahl:** Eine Zeile zeigt den Ort der markierten Fotos – „Kein Ort eingetragen“ oder bei verschiedenen
Werten „Verschiedene Orte“ mit den einzelnen Orten und ihrer Anzahl. **Ort ändern …** klappt die Auswahllisten Ort,
Bundesland und Land auf (mit Anzahl, z. B. „Musterdorf (76)“); **Felder ausblenden** klappt sie wieder zu. Der letzte
Eintrag **„✎ eintragen …“** nimmt einen neuen Namen auf. **Ort übernehmen (auch Ortstags tauschen)** setzt den Ort
für die markierten Fotos und tauscht die Ortstags mit (alter Ortsname heraus, neuer hinein). Solange ein geänderter
Ort noch nicht übernommen ist, ist der Knopf blau; **In ausgewählte Fotos schreiben** übernimmt ihn sonst selbst.
„(verschieden)“ lässt den Wert jedes Fotos, wie er ist. Die **GPS-Koordinaten bleiben unverändert** – ein späterer
Lauf mit Ortsauflösung kann einen hier korrigierten Ort daher wieder aus dem GPS ermitteln.

## Ordner-Angaben – feste Tags, Alben und Ort je Ordner

Für einen Ordner – und alle seine Unterordner – legen Sie fest, was in **jedes** Foto kommt: **feste Tags** (z. B.
„Thunfisch“, „Firmung“), **Alben** und den **Aufnahmeort für Fotos ohne GPS**. Gemeint ist immer der Bilderordner oben
oder einer seiner Unterordner. Bearbeitet werden die Ordner-Angaben nur im Fenster „Ordner-Angaben“; der Tag-Editor
zeigt sie links unter dem Ordnerbaum an.

**Fenster „Ordner-Angaben“:** Die Seite **Ordner-Angaben** in der Seitenleiste (Gruppe ORDNUNG) öffnet es gleich –
ebenso der Knopf **Ordner-Angaben …** unter „Fotos taggen › Durchlauf“ und im Tag-Editor **Ordner-Angaben
bearbeiten …** (dann gleich mit dem dort gewählten Ordner; beim Schließen geht es zurück in den Tag-Editor). Ein
offener Tag-Editor wird vorher geschlossen – bei ungeschriebenen Änderungen mit Rückfrage. Das Fenster hat drei
Bereiche:

| Bereich | Inhalt |
|---|---|
| Ordner (links) | Der Ordnerbaum des Bilderordners; Ordner mit eigenen Angaben haben einen Punkt in Ampelfarbe (grün = in allen Fotos gespeichert, gelb = nicht in allen Fotos gespeichert, grau = noch nicht geprüft). Nach dem Speichern ist er gelb, bis die Angaben in allen Fotos stehen. Geprüft wird beim Einlesen im Tag-Editor, bei „In die Fotos schreiben …“ und nach einem Lauf. Ein Klick wählt den Ordner. |
| Angaben für diesen Ordner (Mitte) | Name und Pfad des Ordners; „Geerbt: …“, wenn ein übergeordneter Ordner feste Tags oder einen Ort hat; **✎ Feste Tags** und **✎ Alben** als Chips (eintippen, Enter fügt hinzu, × entfernt, Doppelklick benennt um); **✎ Ort – nur für Fotos ohne GPS** (Ort, Bundesland, Land); **Speichern** und **In die Fotos schreiben …**. |
| Gespeicherte Angaben (rechts) | Je Ordner ein Block: Ordnersymbol mit Punkt, Name, darunter feste Tags und Alben als Chips und der Ort. Ein Klick lädt den Ordner links zum Bearbeiten; **Markierte Angaben entfernen** löscht seine Angaben. |

| Feld | Wirkung |
|---|---|
| Feste Tags | Kommen in **jedes** Foto des Ordners, egal was die KI meint – als Ihre eigenen Tags (sie stehen nicht im KI-Protokoll und werden von „Frühere KI-Tags ersetzen“ nicht entfernt). Auch in die Tagliste der Hierarchie (TagsList), wenn das Foto eine hat. Synonyme und unerwünschte Wörter gelten für sie nicht. |
| Alben | Jedes Foto kommt in diese Alben ([Alben](17_Alben.md)). Anders als Tags und Ort **addieren sich Alben über die Ebenen**: Geerbte Alben eines übergeordneten Ordners stehen weiß mit blauem Rand im Feld („gilt auch hier, ändern nur dort“). |
| Ort / Bundesland / Land | Wird wie ein über OpenStreetMap ermittelter Ort geschrieben (Ortsfelder und Ortstags) – **nur bei Fotos ohne GPS**; echte Koordinaten haben Vorrang. Geht nicht ins Internet und gilt deshalb auch bei abgeschalteter Ortsauflösung. |

**Speichern und in die Fotos schreiben:**

- **Speichern** ist nur bedienbar und blau, wenn sich etwas geändert hat. Gespeichert wird die kleine Datei
  `_Fotiqueta_Ordner.json` im Ordner. Sie gilt bei **jedem späteren Lauf** und geht als Hinweis an die KI. Ein
  Unterordner kann eigene Angaben haben; für feste Tags und Ort gewinnt die nächstgelegene Angabe.
- Nach dem Speichern fragt das Fenster: **Gilt ab dem nächsten Lauf – jetzt schon in die Fotos schreiben?** –
  **In die Fotos schreiben …** oder **Später**. Bei „Später“ erinnert in der Seitenleiste ein gelbes **!** bei
  „Ordner-Angaben“ (und bei „Alben“, wenn ein Album betroffen ist), bis alles in den Fotos steht. Auch was Sie
  ändern, während ein Lauf arbeitet, bleibt offen, bis Sie es schreiben oder der nächste Lauf es übernimmt.
- **In die Fotos schreiben …** liest die Fotos des Ordners samt Unterordnern (mit Fortschritt und **Abbrechen**),
  zeigt in einer Rückfrage, was je Foto dazukommt (eigene und geerbte Angaben getrennt, den Ort nur für Fotos ohne GPS)
  und schreibt dann – **immer mit Sicherung** (rückgängig unter „Sicherungen“, Art „Ordner-Angaben“). Das Ergebnis meldet
  ein grünes ✓ („Ordner-Angaben in 43 Fotos geschrieben“), bei Fehlern rot. Steht schon alles in den Fotos (grüner
  Punkt), ist der Knopf grau. Die Tags der KI bleiben dabei KI-Tags – „Frühere KI-Tags ersetzen“ wirkt beim nächsten
  Lauf weiter.
- **Herausnehmen:** Was Sie aus den Feldern entfernen, bleibt bis zum Speichern **rot durchgestrichen** stehen
  (Doppelklick holt es zurück). „In die Fotos schreiben …“ nimmt es auch aus den Fotos – nur, wenn keine andere
  Ordner-Angabe es weiter verlangt; die Rückfrage zeigt das gelb („Wird aus 59 Fotos genommen: Album „Dezember“ (samt
  Unteralben)“). Ein Unteralbum, das ein Unterordner weiter verlangt, bleibt; was in Unterordnern herausgenommen wurde,
  kommt gleich mit heraus. Ein entferntes **Album** merkt sich der Ordner, bis es
  aus allen Fotos heraus ist: Beim Speichern fragt das Fenster **Jetzt aus den Fotos nehmen …** oder **Beim nächsten
  Lauf** – dann nimmt es der nächste Lauf heraus. Der Ort wird nie herausgenommen.
- **Umbenennen:** Doppelklick auf einen eigenen Chip öffnet „Album umbenennen“ bzw. „Festen Tag umbenennen“. Der neue
  Name steht danach im Feld, der alte bis zum Speichern rot durchgestrichen; „In die Fotos schreiben …“ tauscht beides
  in den Fotos. Geerbte Einträge benennt man im Ordner um, wo sie stehen.
- **Schutz vor Doppeländerungen:** Wurden die Angaben inzwischen an anderer Stelle geändert (z. B. „Album umbenennen“
  im Fenster „Alben“) und haben Sie hier nichts geändert, lädt das Fenster den neuen Stand still. Haben Sie hier auch
  etwas geändert, fragt **Speichern** gelb nach: **Gespeicherte übernehmen** oder **Meine Eingaben speichern**.
- Beim Wechsel des Ordners, beim Schließen oder beim Beenden von Fotiqueta mit ungespeicherten Eingaben fragt das
  Fenster nach: **Speichern**, **Nicht speichern** oder **Abbrechen**.

**Im Tag-Editor** stehen die Angaben des gewählten Ordners links unter dem Ordnerbaum – feste Tags und Alben als Chips
(geerbte weiß umrandet), der Ort als Zeile – und eine Zeile, ob sie schon in den angezeigten Fotos stehen: grün **„✓ In
allen angezeigten Fotos gespeichert.“** oder gelb **„Nicht in allen Fotos gespeichert: 42 von 42 angezeigten Fotos“**.
**Ordner-Angaben bearbeiten …** öffnet das Fenster mit diesem Ordner.

- **Personen** lieber über die Gesichtserkennung benennen ([Gesichter](05_Gesichter.md)) statt als festen Tag. Der
  Ordnername geht weiterhin als Hinweis an die KI – ein Ordner „Max Fischer“ kann als Personenname gelesen werden.

> **Warum das so viel bringt:** Die KI kann vieles nicht sehen – etwa, um welche Fischart es geht. Im Test schrieb ein
> Modell bei 27 Fotos eine falsche Fischart, wenn der Ordnername sie nicht nannte, und nur bei 7 mit aussagekräftigem
> Ordnernamen. Als fester Tag steht die richtige Art sicher in jedem Foto. Ein paar gute Vorgaben vor dem KI-Lauf
> sparen viel Nacharbeit.

## Schreiben

Alle Änderungen sind zunächst nur **vorgemerkt**. Erst **In ausgewählte Fotos schreiben (N)** (dunkelgrün, sobald
etwas offen ist) überträgt sie in die markierten Fotos; eine Rückfrage zeigt, was sich je Foto ändert.

- **Immer mit Sicherung** – der Lauf erscheint unter „Sicherungen“ mit der Art „Tag-Editor“ und lässt sich dort
  rückgängig machen ([Sicherungen und Rückgängig](11_Sicherungen.md)).
- Geschrieben wird stimmig in alle Tag-Felder (Subject, IPTC-Keywords, Hierarchie-Felder TagsList und Lightroom); neue
  Tags landen an ihrem Platz in der vorhandenen Hierarchie. Personen und GPS bleiben unangetastet.
- In Fotos, deren Tags Sie hier geändert haben, gelten danach **alle Tags als Ihre eigenen** – ein späterer KI-Lauf
  mit „Frühere KI-Tags ersetzen“ nimmt sie nicht wieder heraus. Nur Alben zu ändern, zählt nicht dazu.
- Das Schreiben läuft im Hauptfenster (Fortschritt im Protokoll von „Fotos taggen“); das Hauptfenster kommt dabei nach
  vorne, ebenso beim Schließen des Tag-Editors.
- Das Ergebnis meldet ein grünes ✓ „In die Fotos geschrieben“ (bei Fehlern rot).
- **Verwerfen** vergisst alle ungeschriebenen Änderungen (grau, solange es keine gibt). Beim Wechsel des Ordners oder beim Schließen mit offenen
  Änderungen fragt das Fenster nach.
- **In der Fotoverwaltung danach die Metadaten neu einlesen** – sonst zeigt sie noch den alten Stand
  ([Ihre Fotoverwaltung](13_digiKam.md)).
- Der Tag-Editor öffnet auch, wenn auf anderen Seiten noch ungültige KI-Einstellungen stehen – er braucht keine KI.

**Inhaltsverzeichnis …** (oben im Kopf) schreibt aus den eingelesenen Fotos die Datei
`_Fotiqueta_Inhaltsverzeichnis.html` in den Ordner und öffnet sie im Browser – was jetzt in den Fotos steht, mit Alben,
Personen, Haustieren, Orten und den Fotos ohne Tags. Die Rückfrage nennt Ordner und Anzahl und warnt gelb vor noch
nicht geschriebenen Änderungen; **Mit Vorschaubildern erstellen** nimmt kleine Bilder mit;
sind Unterordner dabei, bekommt dann jeder seine eigene Datei. Mehr Möglichkeiten hat die Seite
[Inhaltsverzeichnis](18_Inhaltsverzeichnis.md).

> **Tipp:** Vor dem KI-Lauf wenige gute Tags vorgeben – ordnerweit über die Ordner-Angaben, einzelne Fotos im
> Tag-Editor. Mit „Kontext“ an (Standard) nutzt die KI sie und beschreibt genauer. Ausnahme: Bei „ALLE vorhandenen Tags ersetzen“
> geht kein Kontext an die KI, und vorgegebene Tags fallen weg – außer geschützten Tags und festen Tags.
