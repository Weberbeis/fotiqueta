# Fotiqueta – Schlagwörter und Bibliotheken

*Teil 09 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Unterreiter „Schlagwörter“

Unter „Fotos taggen › Schlagwörter“ steht alles, was Fotiqueta mit den Vorschlägen der KI **danach** macht: wie viele
Tags, welche Schreibweise, was wegfällt und was geschützt bleibt. Was die KI vorher erfährt (Kontext, Ordnername,
Vorlage, Hauptkategorien), steht unter [KI & Kontext](10_KI.md).

| Rahmen | Einstellung | Wirkung / Empfehlung |
|---|---|---|
| Tag-Anzahl & Angleichen | Mindestens / Gewünscht / Höchstens | Bei weniger brauchbaren Tags als der Mindestzahl fragt Fotiqueta einmal nach. Reicht es dann noch nicht, werden sie trotzdem geschrieben; ein Foto, das schon KI-Tags hat, bleibt unverändert. Beides steht bei den Problemfotos. Gewünscht z. B. „4-6“ – weniger = weniger Vermutungen. Mehr als die Höchstzahl wird abgeschnitten. |
| | Einzahl/Mehrzahl an vorhandene Tags angleichen | „Lagerregale“ wird zu Ihrem „Lagerregal“ – nur auf Begriffe, die Sie schon verwenden, und nur zur Grundform. Hat ein Foto schon „Felsen“, kommt „Fels“ nicht zusätzlich dazu (die vorhandene Schreibweise gewinnt; Hinweis im Bericht). Gebeugte Formen („Priestern“) und Verben („fischen“ ist nicht die Mehrzahl von „Fisch“) zählen nicht. Die Regeln gelten je Sprache der Tags (auch Englisch „boxes“ → „box“, Spanisch „árboles“ → „árbol“). Auch innerhalb eines Laufs: Schreibt die KI erst „Marktstände“ und bei einem späteren Foto „Marktstand“, bekommt auch das spätere Foto „Marktstände“ – die zuerst vergebene Form gewinnt. |
| | Allgemeine Begriffe weglassen, wenn ein genauerer da ist | Kein „Fahrzeug“ neben „LKW“, kein „Rohr“ neben „Kanalrohr“. Eigene Tags und Ortstags werden nie entfernt. |
| | Anlass aus dem Ordnernamen für jedes Foto als Tag | Standard: an. Steht ein Anlass im Ordnernamen („Firmung“, „Hochzeit“, „Geburtstag“ …), bekommt **jedes** Foto des Ordners diesen Tag – die KI nennt ihn sonst nur bei einem Teil der Fotos und greift zu „Ausflug“ oder „Fest“. Zählt nicht für die Mindestzahl. |
| Prüfung | Rechtschreibung neuer Tags prüfen (Windows-Wörterbuch) | Standard: an. Siehe „Rechtschreibung“ unten. |
| | Wörter, die das Wörterbuch nicht kennt, weglassen | Standard: aus. Streng: unbekannte Wörter fallen weg – auch Marken und seltene, aber richtige Wörter. Bleibt danach gar kein KI-Tag übrig, bleibt das Foto unverändert; sind es weniger als die Mindestzahl, gilt das nur für Fotos, die schon KI-Tags haben – frühere KI-Tags werden nicht ohne Ersatz entfernt. |
| | Verwandtschaft (Mutter, Bruder, Oma …) als Tag erlauben | Standard: aus. Die KI kann Verwandtschaft nicht sehen, sie rät nur („Mutter und Bruder“ neben einem Jugendlichen). Echte Namen liefert die Gesichtserkennung. |
| | Unerwünschte Wörter auch aus vorhandenen Tags entfernen | Standard: aus. Sonst gelten unerwünschte Wörter nur für neue KI-Tags; an = auch vorhandene Tags wie „Mutter“ verschwinden (nie Personen- oder Tiernamen, nie geschützte Tags). Mit Sicherung. |
| | Eigene Synonyme auch auf vorhandene Tags anwenden | Standard: aus. An = Ihre **eigenen** Synonyme (Feld und `Eigene_Synonyme.txt`, nicht die eingebaute Bibliothek) ändern auch Tags, die schon im Foto stehen – z. B. macht `thunfisch = Thunfisch` aus einem alten „thunfisch“ ein „Thunfisch“, auch in der Tag-Hierarchie. Nie bei Personen- oder Tiernamen. Das Protokoll zeigt „(angepasst: thunfisch → Thunfisch)“. Mit Sicherung. |
| Eigene Listen & Bibliotheken | Unerwünschte Tags (mit Komma getrennt) | Zusätzlich zur Bibliothek – diese Wörter werden nie geschrieben, auch nicht als Teil eines mehrteiligen KI-Tags („Kinder Firmung“ fällt weg, wenn „Kinder“ unerwünscht ist; „Kinderzimmer“ bleibt). Vornamen aus Ordnernamen am besten hier eintragen. **In Bibliothek übernehmen** schreibt sie nach `Unerwuenschte_Tags.txt` und leert das Feld. |
| | Eigene Synonyme (eine Zeile je Eintrag: alt = neu) | Haben Vorrang vor den Bibliotheken und gelten genau so geschrieben, z. B. `homag = HOMAG`. **In Bibliothek übernehmen** schreibt sie nach `Eigene_Synonyme.txt` und leert das Feld – dort wirken sie genauso. |
| | Geschützte Tags (Schutzliste aktiv) | Siehe „Schutzliste“ unten. **In Bibliothek übernehmen** schreibt die Einträge nach `Geschuetzte_Tags.txt`. |
| (Kopfzeile der Karte) | Bibliotheken: N Dateien / Bibliotheken öffnen | Rechts in der Überschrift „Eigene Listen & Bibliotheken“: Anzahl der Dateien (das „i“ zeigt die Einträge je Art) und der Ordner der Bibliotheken. |

> **Datei öffnen und In Bibliothek übernehmen:** Unter den drei Feldern „Unerwünschte Tags“, „Eigene Synonyme“ und
> „Geschützte Tags“ stehen je zwei Knöpfe. **Datei öffnen** öffnet genau die passende Bibliotheksdatei der gewählten
> Sprache der Tags im Texteditor (eine Zeile je Eintrag, „#“ davor schaltet eine Zeile ab). **In Bibliothek
> übernehmen** schreibt die Einträge des Feldes in diese Datei und leert das Feld – vorher werden Einstellungen und
> Bibliothek automatisch gesichert. Einträge, die die Bibliothek anders lesen würde (z. B. „#“ am Anfang oder ein
> Komma), bleiben im Feld; die Meldung nennt sie. Beides wirkt ab dem nächsten Lauf.

> **Je Sprache der Tags:** Die Felder **Unerwünschte Tags**, **Eigene Synonyme** und **Geschützte Tags** (hier) sowie
> **Eigene Regeln** und **Hauptkategorien** (unter „KI & Kontext“) gibt es für jede Sprache der Tags einmal. Wechseln Sie
> die Sprache der Tags, zeigen die Felder die Einträge dieser Sprache – Ihre deutschen Einträge bleiben erhalten und
> kommen beim Zurückwechseln wieder.

Fest eingebaut und nicht abschaltbar: Wörter aus der Anfrage selbst („Anlass“, „Ordner“, „Ordnername“,
„Testordner“) und „Person“/„Personen“ werden nie Tag. Ein Unterstrich in einem KI-Tag wird immer zum Leerzeichen
(„Fernbedienung_Gerät“ → „Fernbedienung Gerät“).

> **Tipp – Oberbegriff statt Fantasiewort:** Schreibt die KI z. B. „Wasserfisch“ statt „Fisch“, hilft ein eigenes
> Synonym `Wasserfisch = Fisch`. Ähnlich lassen sich zusammengezogene Wörter wie „DigitaleWaage“ als Synonym
> (`DigitaleWaage = Waage`) oder als unerwünschter Tag behandeln.

### Schutzliste

Manche Tags kann die KI nie sehen – den Anlass („Firmenfeier“, „Dienstreise“), den Verein, ein Projekt. Damit sie
nicht wegfallen, tragen Sie sie in die **Schutzliste** ein. Solange **„Schutzliste aktiv“** angehakt ist, bleiben diese
Tags überall stehen, wo vorhandene Tags wegfallen könnten: bei „ALLE vorhandenen Tags ersetzen“, bei „Frühere KI-Tags
ersetzen“ und bei „Unerwünschte Wörter auch aus vorhandenen Tags entfernen“.

- Ein Tag je Zeile, im Feld oder in `Geschuetzte_Tags.txt`. **`Vereine/*`** schützt einen ganzen Zweig der Tag-Hierarchie
  (z. B. „Vereine/Feuerwehr“). Auch feste Tags je Ordner, die aus den Angaben genommen wurden, bleiben stehen, wenn
  sie auf der Schutzliste sind.
- Im **Tag-Editor** schützt ein Rechtsklick auf einen Tag ihn sofort („Tag schützen“ / „Schutz aufheben“,
  [Tag-Editor](06_Tag_Editor.md)).
- Die Start-Zeile eines Laufs nennt die Zahl der geschützten Tags; das Protokoll zeigt „geschützt: …“.
- Häkchen aus = Verhalten wie ohne Schutzliste; die Einträge bleiben erhalten.

### Rechtschreibung

Neue KI-Tags werden mit dem Windows-Wörterbuch **in der Sprache der Tags** geprüft (Deutsch, Englisch oder Spanisch).
Für Englisch und Spanisch muss die Sprache in Windows installiert sein – sonst meldet Fotiqueta das einmal je Lauf und
taggt ohne Prüfung weiter ([Einrichten](01_Installation.md)). Begriffe, die Fotiqueta schon kennt (Ihre eigenen
Tags, Synonyme, Marken, Hauptkategorien, `Bekannte_Woerter.txt`), werden nicht geprüft.

1. **Eindeutige Fehler werden still korrigiert** – z. B. „Getränkbecher“ → „Getränkebecher“, wenn die Beschreibung der
   KI das Wort richtig enthält (als ganzes Wort, nicht nur als Teil eines längeren), oder „Thunfich“ → „Thunfisch“ nach einem
   Ordnernamen. Steht das falsche Wort auch in der Beschreibung, wird es dort ebenfalls korrigiert.
2. **Unbekannte Wörter werden nur gemeldet** und trotzdem geschrieben (solange „Wörter … weglassen“ aus ist). Unbekannt
   heißt nicht falsch: Marken, Namen und neue Zusammensetzungen kennt kein Wörterbuch. Die Meldung ist eine Bitte zum
   Nachsehen, kein Fehler – im Bericht steht „Unbekanntes Wort: …“, am Laufende eine Zeile „Rechtschreibung: …“.
3. **Je Wort entscheiden Sie:** Ist es richtig („Wanddeko“, eine Marke), tragen Sie es in
   `Bekannte_Woerter.txt` ein – dann wird es nie wieder gemeldet. Ist es Unsinn, tragen Sie es als
   unerwünschten Tag ein (bei Bedarf mit „auch aus vorhandenen Tags entfernen“). Wer es streng will, schaltet
   „Wörter, die das Wörterbuch nicht kennt, weglassen“ ein – dann fallen aber auch Marken weg.

**Abkürzungen** aus zwei bis vier Großbuchstaben schreibt Fotiqueta im Tag so, wie sie in der Beschreibung der KI stehen
(„IPTV“ statt „Iptv“) – nur, wenn das Wörterbuch das Wort nicht kennt. Aufschriften in Anführungszeichen zählen nicht,
und schon geschriebene Tags bleiben, wie sie sind.

**Nur bei Englisch und Spanisch:** Zusammengeschriebene Begriffe trennt Fotiqueta in einzelne Wörter, wenn das
Wörterbuch die Trennung vorschlägt und jedes Teilwort kennt („Cardboardboxes“ → „Cardboard boxes“, „CoffeeTable“ →
„Coffee Table“). Marken wie „iPhone“ bleiben, wie sie sind. Die KI bekommt in diesen Sprachen außerdem die Regel,
mehrteilige Begriffe mit Leerzeichen zu schreiben. Im Deutschen bleiben Zusammensetzungen („Kaffeetisch“) natürlich
zusammen.

## Bibliotheken

Ordner: `%APPDATA%\Fotiqueta\Bibliotheken` mit einem **Unterordner je Sprache der Tags** (`de`, `en`, `es`) – es gilt
nur der Ordner der gewählten Sprache. Am einfachsten öffnen Sie ihn über **Bibliotheken öffnen** (unter „Schlagwörter“,
„KI & Kontext“ oder „Technik & System“). Die Dateinamen stehen in der jeweiligen Sprache:

| Inhalt | Deutsch (`de`) | Englisch (`en`) | Spanisch (`es`) | Format |
|---|---|---|---|---|
| Synonyme: Mehrzahl, Wörter anderer Sprachen, gleiche Bedeutung → ein Begriff | `Synonyme.txt` | `Synonyms.txt` | `Sinonimos.txt` | `alt = neu` |
| Marken in offizieller Schreibweise | `Marken.txt` | `Brands.txt` | `Marcas.txt` | `alt = neu` |
| Füllwörter ohne Suchwert | `Unerwuenschte_Tags.txt` | `Unwanted_Tags.txt` | `Etiquetas_no_deseadas.txt` | ein Wort pro Zeile |
| Regeln für die KI; Reihenfolge = Nummerierung in der Anfrage | `KI_Regeln.txt` | `AI_Rules.txt` | `Reglas_IA.txt` | eine Regel pro Zeile |
| Ihre eigenen Synonyme – gelten **genau so geschrieben** (auch Groß-/Kleinschreibung) und haben Vorrang vor allen anderen Bibliotheken; beginnt leer, Fotiqueta ergänzt hier nie etwas | `Eigene_Synonyme.txt` | `Custom_Synonyms.txt` | `Sinonimos_propios.txt` | `alt = neu` |
| Wörter, die die Rechtschreibprüfung immer als richtig ansieht (Namen, Fachwörter, Mundart, Marken); beginnt leer | `Bekannte_Woerter.txt` | `Known_Words.txt` | `Palabras_conocidas.txt` | ein Wort pro Zeile |
| Die Schutzliste; beginnt leer | `Geschuetzte_Tags.txt` | `Protected_Tags.txt` | `Etiquetas_protegidas.txt` | ein Tag pro Zeile, Zweige als `Zweig/*` |

Die eingebauten Bibliotheken enthalten je Sprache rund 600 Marken in offizieller Schreibweise („Stihl“, „Škoda“,
„De'Longhi“) und Synonyme – im Deutschen rund 400 (englische Wörter wie „dog“ → „Hund“ oder „palm“ → „Palme“,
Mehrzahlformen), im Englischen und Spanischen rund 150–190 – sowie je rund 50 Füllwörter ohne Suchwert („Nahaufnahme“,
„idyllisch“). Bibliotheks-Synonyme gehen vor den Schreibweisen Ihres Bestands – wer z. B. „Palmen“ statt „Palme“
möchte, schaltet den Eintrag ab oder trägt ein eigenes Synonym ein.

- **Bearbeitbar mit jedem Texteditor – auch während eines Laufs.** Änderungen wirken ab dem nächsten Lauf.
- **Abschalten:** ein `#` vor die Zeile setzen (nicht löschen) – dann wird der Eintrag bei Updates nicht wieder
  ergänzt.
- **Updates** neuer Programmversionen ergänzen nur fehlende Einträge; eigene Änderungen bleiben.
- **Weitere Dateien** einfach in den Ordner der Sprache dazulegen, z. B. eine Synonymliste von jemand anderem. Die Art
  erkennt Fotiqueta am Namensanfang in der jeweiligen Sprache – im Ordner `de`: `Unerwuenscht…` = unerwünschte Wörter,
  `KI_Regeln…` = Regeln, `Bekannt…` = bekannte Wörter, `Geschuetzt…` = geschützte Tags, `Eigene…` = eigene Synonyme,
  alle anderen = Synonyme (z. B. `Unerwuenschte_Tags_Angeln.txt`). In `en` entsprechend `Unwanted…`, `AI_Rules…`,
  `Known…`, `Protected…`, `Custom…`, in `es` `Etiquetas_no_deseadas…`, `Reglas_IA…`, `Palabras_conocidas…`,
  `Etiquetas_protegidas…`, `Sinonimos_propios…`.
- **Vorrang:** Eigene Einträge in der Oberfläche und in `Eigene_Synonyme.txt` gehen vor den Bibliotheken.
- **Nur neue KI-Tags:** Synonyme und unerwünschte Wörter wirken auf neue KI-Tags. Für vorhandene Tags gibt es unter
  „Prüfung“ eigene Häkchen.
- **Umzug:** „Alles exportieren“ unter „Technik & System“ nimmt alle Bibliotheken aller Sprachen mit
  ([Einrichten](01_Installation.md)).

---
