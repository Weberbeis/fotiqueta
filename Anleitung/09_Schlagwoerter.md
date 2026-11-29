# Fotiqueta – Schlagwörter und Bibliotheken

*Teil 09 der Anleitung · Stand: Version V26.11.29 · zurück zur [Übersicht](00_Uebersicht.md)*

## Unterreiter „Schlagwörter“

Unter „Fotos taggen › Schlagwörter“ steht alles, was Fotiqueta mit den Vorschlägen der KI **danach** macht: wie viele
Tags, welche Schreibweise, was wegfällt und was geschützt bleibt. Was die KI vorher erfährt (Kontext, Ordnername,
Vorlage, Hauptkategorien), steht unter [KI & Kontext](10_KI.md).

| Rahmen | Einstellung | Wirkung / Empfehlung |
|---|---|---|
| Tag-Anzahl & Angleichen | Mindestens / Gewünscht / Höchstens | Weniger als die Mindestzahl brauchbarer Tags = Foto bleibt unverändert („Übersprungen (zu wenige KI-Tags)“, bei den Problemfotos). Gewünscht z. B. „4-6“ – weniger = weniger Vermutungen. Mehr als die Höchstzahl wird abgeschnitten. |
| | Einzahl/Mehrzahl an vorhandene Tags angleichen | „Lagerregale“ wird zu Ihrem „Lagerregal“ – nur auf Begriffe, die Sie schon verwenden, und nur zur Grundform. Hat ein Foto schon „Felsen“, kommt „Fels“ nicht zusätzlich dazu (die vorhandene Schreibweise gewinnt; Hinweis im Bericht). Gebeugte Formen („Priestern“) und Verben („fischen“ ist nicht die Mehrzahl von „Fisch“) zählen nicht. |
| | Allgemeine Begriffe weglassen, wenn ein genauerer da ist | Kein „Fahrzeug“ neben „LKW“, kein „Rohr“ neben „Kanalrohr“. Eigene Tags und Ortstags werden nie entfernt. |
| | Anlass aus dem Ordnernamen für jedes Foto als Tag | Standard: an. Steht ein Anlass im Ordnernamen („Firmung“, „Hochzeit“, „Geburtstag“ …), bekommt **jedes** Foto des Ordners diesen Tag – die KI nennt ihn sonst nur bei einem Teil der Fotos und greift zu „Ausflug“ oder „Fest“. Zählt nicht für die Mindestzahl. |
| Prüfung | Rechtschreibung neuer Tags prüfen (Windows-Wörterbuch) | Standard: an. Siehe „Rechtschreibung“ unten. |
| | Wörter, die das Wörterbuch nicht kennt, weglassen | Standard: aus. Streng: unbekannte Wörter fallen weg – auch Marken und seltene, aber richtige Wörter. Bleiben danach weniger KI-Tags als die Mindestzahl (oder gar keiner), bleibt das Foto unverändert – frühere KI-Tags werden dann nicht ohne Ersatz entfernt. |
| | Verwandtschaft (Mutter, Bruder, Oma …) als Tag erlauben | Standard: aus. Die KI kann Verwandtschaft nicht sehen, sie rät nur („Mutter und Bruder“ neben einem Jugendlichen). Echte Namen liefert die Gesichtserkennung. |
| | Unerwünschte Wörter auch aus vorhandenen Tags entfernen | Standard: aus. Sonst gelten unerwünschte Wörter nur für neue KI-Tags; an = auch vorhandene Tags wie „Mutter“ verschwinden (nie Personen- oder Tiernamen, nie geschützte Tags). Mit Sicherung. |
| | Eigene Synonyme auch auf vorhandene Tags anwenden | Standard: aus. An = Ihre **eigenen** Synonyme (Feld und `Eigene_Synonyme.txt`, nicht die eingebaute Bibliothek) ändern auch Tags, die schon im Foto stehen – z. B. macht `waller = Waller` aus einem alten „waller“ ein „Waller“, auch in der Tag-Hierarchie. Nie bei Personen- oder Tiernamen. Das Protokoll zeigt „(angepasst: waller → Waller)“. Mit Sicherung. |
| Eigene Listen & Bibliotheken | Unerwünschte Tags (mit Komma getrennt) | Zusätzlich zur Bibliothek – diese Wörter werden nie geschrieben, auch nicht als Teil eines mehrteiligen KI-Tags („Kinder Firmung“ fällt weg, wenn „Kinder“ unerwünscht ist; „Kinderzimmer“ bleibt). Vornamen aus Ordnernamen am besten hier eintragen. |
| | Eigene Synonyme (eine Zeile je Eintrag: alt = neu) | Haben Vorrang vor den Bibliotheken und gelten genau so geschrieben, z. B. `homag = HOMAG`. **In Bibliothek übernehmen** schreibt sie nach `Eigene_Synonyme.txt` und leert das Feld – dort wirken sie genauso. |
| | Geschützte Tags (Schutzliste aktiv) | Siehe „Schutzliste“ unten. **In Bibliothek übernehmen** schreibt die Einträge nach `Geschuetzte_Tags.txt`. |
| | Bibliotheken: N Dateien / Bibliotheken öffnen | Anzahl der Dateien (das „i“ zeigt die Einträge je Art) und der Ordner der Bibliotheken. |

Fest eingebaut und nicht abschaltbar: Wörter aus der Anfrage selbst („Anlass“, „Ordner“, „Ordnername“,
„Testordner“) und „Person“/„Personen“ werden nie Tag.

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

Neue KI-Tags werden mit dem deutschen Windows-Wörterbuch geprüft. Begriffe, die Fotiqueta schon kennt (Ihre eigenen
Tags, Synonyme, Hauptkategorien, `Bekannte_Woerter_Deutsch.txt`), werden nicht geprüft.

1. **Eindeutige Fehler werden still korrigiert** – z. B. „Getränkbecher“ → „Getränkebecher“, wenn die Beschreibung der
   KI das Wort richtig enthält, oder „Waler“ → „Waller“ nach einem Ordnernamen.
2. **Unbekannte Wörter werden nur gemeldet** und trotzdem geschrieben (solange „Wörter … weglassen“ aus ist). Unbekannt
   heißt nicht falsch: Marken, Namen und neue Zusammensetzungen kennt kein Wörterbuch. Die Meldung ist eine Bitte zum
   Nachsehen, kein Fehler – im Bericht steht „Unbekanntes Wort: …“, am Laufende eine Zeile „Rechtschreibung: …“.
3. **Je Wort entscheiden Sie:** Ist es richtig („Wanddeko“, eine Marke), tragen Sie es in
   `Bekannte_Woerter_Deutsch.txt` ein – dann wird es nie wieder gemeldet. Ist es Unsinn, tragen Sie es als
   unerwünschten Tag ein (bei Bedarf mit „auch aus vorhandenen Tags entfernen“). Wer es streng will, schaltet
   „Wörter, die das Wörterbuch nicht kennt, weglassen“ ein – dann fallen aber auch Marken weg.

## Bibliotheken

Ordner: `%APPDATA%\Fotiqueta\Bibliotheken` – am einfachsten über **Bibliotheken öffnen** (unter „Schlagwörter“, „KI &
Kontext“ oder „Technik & System“).

| Datei | Inhalt | Format |
|---|---|---|
| `Synonyme_Deutsch.txt` | Mehrzahl, englische Wörter, gleiche Bedeutung → ein Begriff | `alt = neu` |
| `Marken.txt` | Marken in offizieller Schreibweise | `alt = neu` |
| `Unerwuenschte_Tags_Deutsch.txt` | Füllwörter ohne Suchwert | ein Wort pro Zeile |
| `KI_Regeln_Deutsch.txt` | Regeln für die KI; Reihenfolge = Nummerierung in der Anfrage | eine Regel pro Zeile |
| `Eigene_Synonyme.txt` | Ihre eigenen Synonyme – gelten **genau so geschrieben** (auch Groß-/Kleinschreibung) und haben Vorrang vor allen anderen Bibliotheken; beginnt leer, Fotiqueta ergänzt hier nie etwas | `alt = neu` |
| `Bekannte_Woerter_Deutsch.txt` | Wörter, die die Rechtschreibprüfung immer als richtig ansieht (Namen, Fachwörter, Mundart, Marken); beginnt leer | ein Wort pro Zeile |
| `Geschuetzte_Tags.txt` | Die Schutzliste; beginnt leer | ein Tag pro Zeile, Zweige als `Zweig/*` |

Die eingebauten Bibliotheken enthalten rund 500 Synonyme und Marken (englische Wörter wie „dog“ → „Hund“ oder „palm“ →
„Palme“, Mehrzahlformen, Marken wie „Stihl“ oder „Škoda“) und rund 50 Füllwörter ohne Suchwert („Nahaufnahme“,
„idyllisch“). Bibliotheks-Synonyme gehen vor den Schreibweisen Ihres Bestands – wer z. B. „Palmen“ statt „Palme“ möchte,
schaltet den Eintrag ab oder trägt ein eigenes Synonym ein.

- **Bearbeitbar mit jedem Texteditor – auch während eines Laufs.** Änderungen wirken ab dem nächsten Lauf.
- **Abschalten:** ein `#` vor die Zeile setzen (nicht löschen) – dann wird der Eintrag bei Updates nicht wieder
  ergänzt.
- **Updates** neuer Programmversionen ergänzen nur fehlende Einträge; eigene Änderungen bleiben.
- **Weitere Dateien** einfach dazulegen, z. B. eine Synonymliste von jemand anderem. Dateien, deren Name mit
  `Unerwuenscht` beginnt, enthalten unerwünschte Wörter, mit `KI_Regeln` beginnend Regeln, mit `Bekannt` beginnend
  bekannte Wörter, mit `Geschuetzt` beginnend geschützte Tags, alle anderen Synonyme.
- **Andere Sprache:** `KI_Regeln_Deutsch.txt` kopieren (z. B. `KI_Regeln_Englisch.txt`), übersetzen und die
  deutschen Regeln abschalten.
- **Vorrang:** Eigene Einträge in der Oberfläche und in `Eigene_Synonyme.txt` gehen vor den Bibliotheken.
- **Nur neue KI-Tags:** Synonyme und unerwünschte Wörter wirken auf neue KI-Tags. Für vorhandene Tags gibt es unter
  „Prüfung“ eigene Häkchen.
- **Umzug:** „Alles exportieren“ unter „Technik & System“ nimmt alle Bibliotheken mit ([Installation](01_Installation.md)).

---
