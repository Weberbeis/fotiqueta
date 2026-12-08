# Fotiqueta – Tag-Editor

*Teil 06 der Anleitung · Stand: Version V26.12.08 · zurück zur [Übersicht](00_Uebersicht.md)*

## Seite „Tag-Editor“ und Fenster „Tag-Editor“

Mit dem Tag-Editor bearbeiten Sie die Tags **vieler Fotos auf einmal** von Hand: einen falschen Tag in allen Fotos
eines Ordners ersetzen, einen fehlenden ergänzen, den Ort korrigieren. Er ist die schnelle Ergänzung zur KI: Was die
KI nicht wissen kann (Anlass, Tierart, Ort ohne GPS), geben Sie hier vor – oder Sie verbessern danach, was sie falsch
erkannt hat.

**Typischer Fall:** 81 Fotos „Baum fällen“, die KI hat überall „Baum fällen“ geschrieben, gemeint war eine Linde; bei
5 Fotos hat das ungenaue Handy-GPS einen Nachbarort ergeben. Im Tag-Editor: alle Fotos markieren, „Baum fällen“ →
„Linde fällen“ ersetzen, die 5 Fotos markieren, Ort aus der Liste wählen, schreiben – eine Minute statt 86
Einzeländerungen.

Die Seite **„Tag-Editor“** in der Seitenleiste (unter „Workflow“) erklärt den Ablauf in drei Schritten und öffnet
mit **Tag-Editor öffnen** das Fenster für den **Bilderordner** oben. Darunter steht der Knopf **Feste Tags & Ort …**
(siehe unten).

## Aufbau des Fensters

| Bereich | Inhalt |
|---|---|
| Kopf | Der volle Pfad des Ordners („Wo bin ich?“), **Im Explorer zeigen**, **Anderen Ordner öffnen …**, **Schließen**. |
| Ordner (links) | Der Ordnerbaum unter dem gewählten Ordner. Ordner mit festen Tags & Ort tragen ein „●“. Darunter **Feste Tags & Ort je Ordner**. |
| Fotos (Mitte, der größte Teil) | Alle Fotos des Ordners als Kacheln, auf Wunsch **mit Unterordnern**. Größe **Klein / Mittel / Groß** (wird gemerkt). Fotos mit noch nicht geschriebenen Änderungen sind **grün umrandet**. |
| Bearbeiten (rechts) | Vorschau des markierten Fotos (mit Personen und GPS-Hinweis), **Tags der Auswahl**, **Beschreibung**, **Ort der Auswahl** und unten **Verwerfen** / **In ausgewählte Fotos schreiben (N)**. |

Die Trenner zwischen den Bereichen lassen sich verschieben; zusätzlicher Platz (z. B. maximiert) geht an die Fotos.
Ein großer Ordner wird im Hintergrund eingelesen – das Fenster bleibt bedienbar.

**Markieren:** Klick = ein Foto, Strg+Klick = dazu/weg, Umschalt+Klick = Bereich, **Rahmen aufziehen** = mehrere,
**Strg+A** = alle, **Esc** = Auswahl und Filter aufheben. **Doppelklick** auf eine Kachel oder die Vorschau öffnet
die Großansicht (←/→ blättern, Esc schließt).

## Tags der Auswahl

Die Liste zeigt alle Tags der markierten Fotos mit ihrer Anzahl („Waller – 12 von 30“). Neu hinzugekommene Tags sind
**grün**, zum Entfernen vorgemerkte **rot**, Personen **grau** (die bearbeiten Sie unter
[Gesichter](05_Gesichter.md)), geschützte Tags **fett**. Tiernamen („Haustiere/Bello“) stehen hier als normale
Tags und lassen sich korrigieren – besser geht das aber unter [Haustiere](05_Gesichter.md), weil Fotiqueta dort
dazulernt. Fügen Sie einen schon vorhandenen Tiernamen hier weiteren Fotos hinzu, kommt er dort ebenfalls unter
„Haustiere/…“.

| Aktion | Wirkung |
|---|---|
| Tag: … **Hinzufügen** | Ergänzt den Tag in allen markierten Fotos. Mehrere Tags mit Komma. Beim Tippen schlägt die Liste Tags aus dem Ordner und dem Vokabular vor. Ein Klick auf einen Tag in der Liste übernimmt ihn ins Feld. |
| **Entfernen (Entf)** | Nimmt die markierten Tags aus allen markierten Fotos. |
| **Ersetzen …** | Ersetzt genau einen markierten Tag in allen markierten Fotos, die ihn tragen – auch nur die Schreibweise („waller“ → „Waller“). Der Tag bleibt dabei an seinem Platz in der Tag-Hierarchie. |
| **Fotos mit diesem Tag** (oder Doppelklick auf den Tag) | Zeigt und markiert nur die Fotos mit diesem Tag. Esc zeigt wieder alle. |
| Rechtsklick → **Tag schützen** / **Schutz aufheben** | Trägt den Tag in die Bibliothek `Geschuetzte_Tags.txt` ein bzw. nimmt ihn heraus. Geschützte Tags fallen beim Ersetzen nie weg (siehe [Schlagwörter und Bibliotheken](09_Schlagwoerter.md)); wirksam, solange unter „Fotos taggen › Schlagwörter“ **Schutzliste aktiv** an ist. |

## Beschreibung und Ort

**Beschreibung (nur bei einem Foto):** Ist genau ein Foto markiert, lässt sich seine Beschreibung direkt ändern.
Zeilenumbrüche werden beim Schreiben zu Leerzeichen – die Beschreibung steht im Foto in einer Zeile.

**Ort der Auswahl:** Ort, Bundesland und Land als Auswahllisten mit Anzahl („Musterdorf (76)“); haben die
markierten Fotos verschiedene Werte, nennt eine Zeile darunter alle. Der letzte Eintrag **„✎ eintragen …“** nimmt
einen neuen Namen auf. **Ort übernehmen (auch Ortstags tauschen)** setzt den Ort für die markierten Fotos und tauscht
die Ortstags mit (alter Ortsname heraus, neuer hinein). Solange ein geänderter Ort noch nicht übernommen ist, ist der
Knopf blau; **In ausgewählte Fotos schreiben** übernimmt ihn sonst selbst. „(verschieden)“ lässt den Wert jedes Fotos, wie er ist. Die
**GPS-Koordinaten bleiben unverändert** – ein späterer Lauf mit Ortsauflösung kann einen hier korrigierten Ort daher
wieder aus dem GPS ermitteln.

## Feste Tags & Ort je Ordner

Für einen Ordner – und alle seine Unterordner – legen Sie fest, was in **jedes** Foto kommt: **feste Tags** (z. B.
„Waller“, „Firmung“) und den **Aufnahmeort für Fotos ohne GPS**. Dasselbe geht im Hauptfenster über **Feste Tags &
Ort …** (Seite „Tag-Editor“ und „Fotos taggen“).

- **Angaben speichern** legt im Ordner die Datei `_Fotiqueta_Ordner.json` an. Sie gilt bei **jedem späteren Lauf**:
  Die festen Tags kommen in jedes Foto, der Ort in Fotos ohne GPS (echte GPS-Daten haben Vorrang), und beides geht als
  Hinweis an die KI. Eine Angabe in einem Unterordner gilt dort vor der des übergeordneten Ordners.
- **In alle Fotos …** merkt die festen Tags für alle angezeigten Fotos vor, den Ort nur für die ohne GPS – geschrieben
  wird erst mit „In ausgewählte Fotos schreiben“.
- Feste Tags zählen im Foto als **eigene Tags**: „Frühere KI-Tags ersetzen“ nimmt sie nicht heraus. Ändern oder löschen
  Sie die Angabe, nimmt der **nächste Lauf** über diese Fotos die festen Tags wieder heraus, die ein **Lauf** aus den
  Angaben geschrieben hat (Ihre übrigen eigenen Tags bleiben). Was Sie hier im Tag-Editor mit „In alle Fotos …“
  geschrieben haben, gilt dagegen als Ihr eigener Tag und bleibt – entfernen Sie es bei Bedarf hier (Entfernen).
- Personen lieber über [Gesichter](05_Gesichter.md) eintragen statt als festen Tag.

> **Warum das so viel bringt:** Die KI kann vieles nicht sehen – etwa, um welche Fischart es geht. Im Test schrieb ein
> Modell die falsche Art „Karpfen“ 27-mal, wenn der Ordnername sie nicht nannte, und nur 7-mal mit aussagekräftigem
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
  mit „Frühere KI-Tags ersetzen“ nimmt sie nicht wieder heraus.
- Das Schreiben läuft im Hauptfenster (Fortschritt im Protokoll von „Fotos taggen“); das Hauptfenster kommt dabei nach
  vorne, ebenso beim Schließen des Tag-Editors.
- **Verwerfen** vergisst alle ungeschriebenen Änderungen. Beim Wechsel des Ordners oder beim Schließen mit offenen
  Änderungen fragt das Fenster nach.
- **In der Fotoverwaltung danach die Metadaten neu einlesen** – sonst zeigt sie noch den alten Stand
  ([Ihre Fotoverwaltung](13_digiKam.md)).
- Der Tag-Editor öffnet auch, wenn auf anderen Seiten noch ungültige KI-Einstellungen stehen – er braucht keine KI.

> **Tipp:** Vor dem KI-Lauf wenige gute Tags vorgeben – ordnerweit über feste Tags, einzelne Fotos im Tag-Editor. Mit
> „Kontext“ an (Standard) nutzt die KI sie und beschreibt genauer. Ausnahme: Bei „ALLE vorhandenen Tags ersetzen“
> geht kein Kontext an die KI, und vorgegebene Tags fallen weg – außer geschützten Tags und festen Tags.
