# Fotiqueta – Release-Notes

**Deutsch** · [English](../en/Release_Notes.md) · [Español](../es/Release_Notes.md)

**Alle Freigaben seit der ersten Freigabe V26.11.20.** Auf Englisch und Spanisch gibt es die Release-Notes ab V26.12.18.

## Über diese Version

**V27.01.01** (freigegeben am 01.01.2027) hilft vor allem beim **Aufräumen doppelter Dateien**: „Nacharbeiten“ erklärt jede Gruppe,
zeigt die Fotos nebeneinander und lässt Sie wählen, welche Fassung bleibt. Das **Inhaltsverzeichnis** hat eine eigene
Seite und legt auf Wunsch in jedem Unterordner eine Datei an. Beim **Zuordnen von Gesichtern und Haustieren** reagiert
Fotiqueta viel schneller, und die Großansicht lässt sich zoomen.

## Neu in V27.01.01 (gegenüber V26.12.27)

**Doppelte Dateien aufräumen („Nacharbeiten“)**

- **Lieber die andere Fassung behalten:** Unter jeder Vorschau gibt es **Diese behalten …**, in der Mitte **Beide
  behalten** – für mehrere Dateien oder ganze Ordner per Rechtsklick.
- **Dasselbe Foto mit anderen Angaben:** Die neue Gruppe „Gleiches Bild“ zeigt beide Fotos nebeneinander mit ihren
  Unterschieden. Gesammelt gelöscht wird nur, was im anderen Foto ganz enthalten ist. Auf Wunsch werden im Foto, das
  bleibt, die Tags gelöscht, damit es neu getaggt wird.
- **Ordner und Explorer:** Unter jeder Vorschau steht der Ordner als Baum, dazu „Im Explorer zeigen“ – auch für das
  Original und für ganze Ordner. Neu ist ein Rechtsklick-Menü mit Hilfe und **Ordner löschen …**.
- **Verständlicher:** Das Fenster erklärt jede Gruppe und sagt, warum ein Original bleibt. Beim Löschen vieler Dateien
  gibt es Balken und Restzeit; leer gewordene Ordner gehen mit. Nach jeder Entscheidung ist gleich die nächste Datei
  gewählt.

**„Ordner prüfen“ und „Ordner bereinigen“**

- **Das Ergebnis der Prüfung bleibt gemerkt**, auch nach einem Neustart, und zählt beim Löschen und Abhaken mit.
  Ordner nur mit Videos lassen sich ebenfalls prüfen.
- **Aufräumen bei jedem Schritt:** Eine Zeile ganz unten bietet „Alte Berichte aufräumen …“ und neu **Vorhandene Tags
  löschen …** (mit Sicherung; GPS, Ort, Datum, Alben, Personen und Haustiere bleiben) und **Alle Fotiqueta-Dateien
  löschen …** (in den Papierkorb).
- **Optionen gelten für alle Bilderordner** und bleiben gespeichert. Videos werden nie unbemerkt verschoben: Plan und
  Rückfrage nennen ihre Zahl.
- **Schneller:** „Anwenden“ liest nur neue und geänderte Dateien noch einmal.

**Inhaltsverzeichnis auf einer eigenen Seite**

- **Je Unterordner eine Datei**, dazu eine Startseite mit Links zu allen Ordnern – mit Vorschaubildern auch bei
  großen Archiven. Oder wie bisher eine Datei für alles.
- **Vorhandene** Inhaltsverzeichnisse stehen in einer Liste: öffnen, aktualisieren, löschen (nur die HTML-Dateien).
- **Nur Geändertes wird neu geschrieben** – Nextcloud & Co. laden unveränderte Dateien nicht noch einmal hoch.
- **Der Lauf schreibt keines mehr.** Vorher ersetzte er eine Fassung mit Bildern durch eine ohne; die Lauf-Übersicht bleibt.

**Dateien von Fotiqueta stehen im Ordner oben**

- Inhaltsverzeichnis und KI-Protokoll beginnen jetzt ebenfalls mit „_“ (`_Fotiqueta_KI_Tags.json`). Vorhandene Dateien gelten
  weiter; umbenannt werden sie beim nächsten Lauf oder mit „Dateinamen bereinigen“. Ältere Versionen von Fotiqueta kennen
  den neuen Namen nicht – bitte auf allen PCs dieselbe Version verwenden.

**Gesichter und Haustiere zuordnen**

- **„Ignorieren“, „Bestätigen“ und die anderen Entscheidungen reagieren viel schneller**, vor allem bei Tausenden offenen Gesichtern.
  Fotiqueta zeigt sofort „Wird übernommen …“ und danach, was geschehen ist, zum Beispiel „✓ 1× ignoriert“. Klicks während einer
  längeren Wartezeit treffen nicht mehr das nächste Gesicht.
- **Großansicht mit Zoom:** Mausrad oder Tasten −, +, 0; mit gedrückter Maustaste verschieben. Sie kommt jetzt immer
  nach vorne.
- **Besser zu erkennen:** größere Bilder, die Ähnlichkeit als Schild im Bild, farbige Rahmen je Stand. Hat sich ein
  Vorschlag geändert, führt „1 anderer Name … – anzeigen“ direkt dorthin.
- **Sichere markieren** wählt nur die sicheren Vorschläge einer Gruppe aus.
- **Ruhiger:** Die Knöpfe rechts bleiben an ihrem Platz.
- **Namen schreiben** lässt sich anhalten und stoppen und zeigt die Restzeit. Solange etwas läuft, sind die Knöpfe der
  Seiten „Gesichter“ und „Haustiere“ grau.

**Weiteres**

- **„Technik & System“:** Unter dem Häkchen „Sprache der Tags folgt der Programmsprache“ steht jetzt, wie Sie eine andere Sprache für die
  Tags wählen; ein Klick führt direkt dorthin.

**Behoben**

- Im Tag-Editor waren in der normalen Fenstergröße die Bildgröße („Klein“, „Mittel“) und die Hinweiszeile unter den
  Bildern abgeschnitten.
- „Anderer Name …“ und „Neuer Name …“ öffneten sich unsichtbar, wenn die Großansicht minimiert war.
- Das Fenster konnte beim Aufbau von „Ordner bereinigen“ hängen bleiben.
- „Ordner bereinigen“ bekam einen Rollbalken, solange eine Aufgabe lief.
- Hinweise beim Darüberfahren fehlten an einigen Stellen, z. B. bei „Bestätigen“.
- „Sicherungen“ blieb leer, wenn man die Seite während einer Aufgabe öffnete; die Zahl links ist jetzt grau und
  erklärt sich beim Darüberfahren.
- Waren Dateien nur kurz gesperrt (z. B. durch die Synchronisierung), gab Fotiqueta bei der Vergleichsübersicht, bei
  Bibliotheken, beim Tag-Editor und beim Neuladen der Beispielfotos zu früh auf.
- **Umlaute aus anderen Programmen:** Manche ältere Programme schreiben Beschreibung, Titel und Ort in das IPTC-Feld, ohne
  den Zeichensatz anzugeben. Schrieb Fotiqueta danach in ein solches Foto, waren die Umlaute dort nicht mehr lesbar
  („Gr?ße“), oder ein Schlagwort kam als „KÃ¶ln“ dazu. Jetzt bleiben alle Texte erhalten.

**Anleitung:** Teil 12 erklärt mit einer Grafik, welche von gleichen Dateien bleibt. Teil 18 ist neu (Inhaltsverzeichnis).

## Über V26.12.27

**V26.12.27** (freigegeben am 27.12.2026) macht das **Sichern und Zurücknehmen zuverlässiger**. Grundlage ist eine
Prüfung des ganzen Programms, bei der Fotiqueta in vielen hundert Durchgängen an jeder Stelle absichtlich gestört oder
abgebrochen wurde. Kein Foto ging dabei verloren; behoben sind die Fälle, in denen „Rückgängig“ hängen blieb oder das
KI-Protokoll nicht mehr zu den Fotos passte.

## Neu in V26.12.27 (gegenüber V26.12.22)

- **„Ordner bereinigen“ – Rückgängig bleibt nicht mehr hängen:** Wurde eine umbenannte oder einsortierte Datei
  inzwischen gelöscht, ließen sich frühere Schritte nicht mehr zurücknehmen. Jetzt nennt Fotiqueta solche Dateien und
  macht mit den übrigen weiter.
- **KI-Protokoll nach einem Abbruch:** Endete „Ordner bereinigen“ mitten im Umbenennen (Stromausfall, Absturz) oder war
  das KI-Protokoll gerade gesperrt, zieht Fotiqueta die Einträge beim nächsten Plan, beim nächsten Anwenden oder vor
  dem nächsten KI-Lauf über diesen Ordner nach. Die KI-Tags bleiben so den richtigen Fotos zugeordnet. Klappt es beim
  Rückgängig nicht, genügt ein zweiter Klick.
- **„Sicherungen“ – einzelne Sicherung gelöscht:** Der Lauf lässt sich trotzdem zurücknehmen. Fotos ohne Sicherung
  bleiben, wie sie sind, und werden gemeldet; ältere Läufe sind nicht mehr gesperrt. Gelöschte Sicherungen stehen
  nicht mehr mit „0 Bytes“ in der Liste.
- **Besser gegen Stromausfall geschützt:** Bevor Fotiqueta ein Foto ändert, ist seine Sicherung fest auf der Platte
  gespeichert. Videos, die auf ein anderes Laufwerk wandern, werden am alten Platz erst gelöscht, wenn die Kopie dort
  fest gespeichert ist – sonst bleibt das Original und Fotiqueta meldet es.
- **Klare Meldung beim Start eines Laufs:** Ist das KI-Protokoll gerade gesperrt (z. B. durch ein Sync-Programm), sagt
  Fotiqueta das, statt einen Fehlertext zu zeigen. Die Fotos bleiben dabei unberührt.
- **„Technik & System“:** Die Karte „Zurücksetzen“ ist weiß wie die anderen; nur der Knopf ist rot.

## Über V26.12.22

**V26.12.22** (freigegeben am 22.12.2026) behebt vor allem einen **Absturz des Tag-Editors bei sehr großen
Ordnern** (zehntausende Fotos „mit Unterordnern“). Dazu kommen „Duplikate ansehen …“ direkt aus „Ordner prüfen“, ein
übersichtlicher Start von „Nacharbeiten“ und der Knopf **„Mit Cloud abgleichen …“**, der Fotiqueta Albums mit dem
Ordner öffnet – zusammen mit der gleichzeitig erschienenen neuen Version von Fotiqueta Albums. Die Anleitung zeigt
jetzt, wie man getaggte Fotos mit Explorer, Everything, XnView MP, Total Commander, Directory Opus und digiKam findet.

## Neu in V26.12.22 (gegenüber V26.12.20)

- **Tag-Editor stürzt bei sehr großen Ordnern nicht mehr ab:** Mit zehntausenden Fotos „mit Unterordnern“ beendete sich
  Fotiqueta nach einigen Minuten („Fotiqueta.exe funktioniert nicht mehr“). Grund war eine Grenze von Windows für
  gleichzeitig angezeigte Bilder. Der Tag-Editor und das Fenster „Gesichter zuordnen“ halten jetzt nur die
  Vorschaubilder rund um den sichtbaren Teil; beim Weiterrollen erscheinen sie kurz danach. Fotos waren nie gefährdet –
  beim Einlesen wird nur gelesen.
- **„Ordner prüfen“ → „Duplikate ansehen …“:** Der Knopf übernimmt die gefundenen Paare und öffnet gleich „Nacharbeiten“
  bei „Duplikate“ – ohne zweite Suche. Im Assistenten „Ordner bereinigen“ ist Schritt 1 damit erledigt.
- **„Nacharbeiten“ startet übersichtlich:** Die Gruppen sind zugeklappt, keine Datei ist gewählt, rechts steht eine
  Übersicht der Gruppen mit ihrer Zahl.
- **„Mit Cloud abgleichen …“:** Im Fenster „Alben“ öffnet der neue Knopf Fotiqueta Albums mit dem Ordner des
  Tag-Editors; umgekehrt öffnet Fotiqueta Albums den Tag-Editor. Fotiqueta übergibt nur den Ordner und bekommt nie
  Zugangsdaten. Schreiben beide Programme gleichzeitig in Fotos, wartet eines auf das andere.
  **Dafür braucht es die gleichzeitig erschienene neue Version von Fotiqueta Albums** – mit einer älteren startet
  Fotiqueta Albums nur, ohne den Ordner zu übernehmen.
- **Verknüpfte Ordner:** Liegt im Bilderordner eine Verknüpfung (Junction) auf einen anderen Ordner, durchsuchen KI-Lauf,
  „Ordner bereinigen“ und Tag-Editor diesen anderen Ordner nicht mehr mit.
- **Anleitung:** neuer Abschnitt „Suchen mit anderen Programmen“ (Teil 13) – geprüft mit Explorer, Everything,
  XnView MP, Total Commander, Directory Opus und digiKam.
- Kleinere Korrekturen, u. a. Überschriften englischer Meldungen mit „can't“/„don't“.

## Über V26.12.20

**V26.12.20** (freigegeben am 20.12.2026) macht das **Aufräumen vor dem Taggen** zum geführten Ablauf: „Ordner
bereinigen“ ist jetzt ein **Assistent** mit Checkliste – Duplikate suchen, Dateinamen bereinigen, Ordnerstruktur bauen,
Übriggebliebene ansehen –, löscht auf Wunsch leere Ordner und nimmt den ganzen Durchgang mit „Alles rückgängig …“
zurück. Viele Duplikate wandern mit einem Klick in den Papierkorb. Überall, wo Fotiqueta länger arbeitet, gibt es jetzt
**Pause und Fortsetzen** – etwa um am Laptop Akku zu sparen. Dazu eine aufgeräumte Kopfzeile, „Technik & System“ als
Karten mit dem Zugang zu **Fotiqueta Albums** und viele Fehlerbehebungen nach einer Prüfung des ganzen Programms.

## Neu in V26.12.20 (gegenüber V26.12.18)

- **„Ordner bereinigen“ als Assistent:** Die Seite führt jetzt Schritt für Schritt durch: 1 Duplikate suchen,
  2 Dateinamen bereinigen, 3 Ordnerstruktur bauen, 4 Übriggebliebene ansehen, Abschluss. Links zeigt eine Checkliste,
  was erledigt ist und was die Schritte geändert haben, darunter die gewählten Optionen; rechts steht immer nur der
  aktuelle Schritt mit seinem Plan. Am Ende nimmt „Alles rückgängig …“ den ganzen Durchgang zurück, und „Alte Berichte
  aufräumen …“ räumt auf. Fotiqueta merkt sich den Stand je Bilderordner. Die Wahl für die Videos gibt es nur noch
  einmal, in „Ordnerstruktur bauen“; beim Umbenennen werden Videos nur umbenannt.
- **Leere Ordner löschen:** „Ordnerstruktur bauen“ hat das Häkchen „Leere Ordner löschen“ (Standard an). Es
  löscht danach alle leeren Ordner im Bilderordner – auch solche, die schon vorher leer waren, solche mit eigenem Namen
  und solche, in denen nur „Thumbs.db“ liegt (ein Ordner mit „desktop.ini“ bleibt). Der Plan nennt sie vorher, „Letzte Änderung
  rückgängig“ legt sie wieder an. Das geht auch, wenn es nichts einzusortieren gibt.
- **Nacharbeiten trennt Fotos und Videos:** Doppelte Fotos und doppelte Videos stehen als eigene Gruppen in der
  Liste. Bei Videos steht „Video“ statt „Foto“, statt „keine Vorschau möglich“ ein Hinweis zum Abspielen und die
  Länge. „Warum steht das hier?“ erklärt jetzt, ob die Datei von „Duplikate suchen“ oder von „Ordnerstruktur bauen“
  kommt; nach „Duplikate suchen“ steht oben nicht mehr „Noch keine Listen“.
- **„Neuigkeiten“ in Ihrer Sprache:** Der Link „Neuigkeiten“ oben rechts öffnet die Release-Notes jetzt in der
  Programmsprache (Deutsch, Englisch oder Spanisch); gibt es keine Fassung in dieser Sprache, die deutsche.
- **Pause – überall gleich:** Links steht ▶ Start, während der Arbeit wird daraus „Pause“, danach ▶ Fortsetzen;
  rechts ist immer ■ Stoppen. Das gilt für den KI-Lauf, „Ordner prüfen“, „Duplikate suchen“ und das Suchen und Lernen
  bei Gesichtern und Haustieren. Fotiqueta hält vor der nächsten Datei an und macht dort weiter – praktisch, um am
  Laptop Akku zu sparen oder die Grafikkarte kurz freizugeben. Die Pause zählt nicht zur Restzeit. Solange pausiert ist,
  ist der ganze Eintrag in der Seitenleiste gelb, und neben der Statuszeile stehen „Fortsetzen“ und „Stoppen“ – so sieht
  man von jeder Seite aus, wo man angehalten hat.
- **Rückfrage beim Schließen:** Läuft noch eine Aufgabe, fragt Fotiqueta beim Schließen mit ihrem Namen nach
  („Abbrechen und schließen“ oder „Weiterlaufen lassen“).
- **Kopfzeile neu geordnet:** ExifTool und die Links Anleitung, Neuigkeiten und Updates stehen oben neben dem
  Bilderordner, das KI-Schild unten neben dem KI-Modell. Auf Seiten, die keine KI brauchen, ist die Zeile „KI-Modell“ grau.
- **„Fotos taggen“:** Die Knöpfe „Tag-Editor“ und „Gesichter zuordnen“ sind aus der Knopfleiste verschwunden – beides
  gibt es links in der Seitenleiste.
- **„Ordner prüfen“ schneller und genauer:** Die Statuszeile zeigt „Teil 1 von 3“ und eine Restzeit, die sich nach der
  Datenmenge richtet (große Videos dauern länger) und nicht mehr bei „gleich fertig“ hängen bleibt. Neuere Handyfotos
  liest Fotiqueta bis zu sechsmal schneller.
- **„Duplikate suchen“:** Die Rückfrage nennt die Unterordner, die durchsucht werden, und während der Suche steht da, wie
  viele mögliche Duplikate verglichen werden. Liegt ein Video schon gleich im Ordner „Videos“, wird es beim Einsortieren
  nicht mehr als „…_1“ daneben gelegt, sondern als Duplikat in „Nacharbeiten“ gezeigt.
- **Assistent „Ordner bereinigen“ verfeinert:** spätere Schritte erst nach den vorigen; „Plan erstellen“ oben im
  Plan-Kasten, das Ergebnis als farbiges Schild mit dem nächsten Schritt statt einzelner Meldungen; unten nur noch
  Zurück, Weiter und „Schritt überspringen“. Gibt es noch Duplikate, ist „Nacharbeiten …“ blau hervorgehoben. Der Abschluss nennt
  die Summe, „Leere Ordner jetzt löschen?“ zeigt die Ordner, und „Plan öffnen“ listet sie mit.
- **Nacharbeiten: alle Duplikate auf einmal:** Ist eine Gruppe oder ein Ordner angeklickt, verschiebt „Alle … Duplikate in
  den Papierkorb …“ alle auf einmal (im Hintergrund, anhaltbar); Strg+A markiert alle. Eine Liste
  `Papierkorb_<Zeit>.csv` hält fest, was verschoben wurde.
- **„Technik & System“ aufgeräumt:** Der untere Bereich besteht jetzt aus Karten mit einem kurzen Satz und den Knöpfen
  (Sprache, Fotiqueta starten, Auf einen neuen Rechner umziehen, Einstellungen sichern, Beispielfotos); „Zurücksetzen“
  steht rot über die ganze Breite. Neu ist die Karte **Fotiqueta Albums**: „Öffnen“ startet das Programm, ist es noch
  nicht installiert, führt „Installieren …“ zur Download-Seite.
- **Fehler behoben** nach einer Prüfung des ganzen Programms, unter anderem: Lernen vergisst keine Gesichter außerhalb der
  Bibliothek mehr, Angaben anderer Programme zu Gesichtsrahmen bleiben erhalten, eine gesperrte Einstellungsdatei wird
  nie ohne Kopie überschrieben.

## Über V26.12.18

**V26.12.18** (freigegeben am 18.12.2026) ordnet Fotiqueta **nach dem Ablauf der Arbeit**: Die Seitenleiste führt von
ORDNUNG (Ordner prüfen, Ordner bereinigen, Ordner-Angaben) über ERKENNEN (Fotos taggen, Gesichter, Haustiere) zur
NACHARBEIT (Tags bearbeiten, Alben), mit Zahl und grünem ✓ je Schritt. **Alben** sind Tags in der Datei und bleiben
damit in jeder Fotoverwaltung erhalten. „Ordner prüfen“ und „Duplikate suchen“ zeigen vor dem Taggen, was aufzuräumen
ist; die **Lauf-Übersicht** und das **Inhaltsverzeichnis** zeigen danach, was in den Fotos steht. Für **Nextcloud**
kommen Änderungen jetzt sicher auf dem Server an, und das eigenständige Programm **Fotiqueta Albums** macht aus den
Album-Tags echte Nextcloud-Alben. Dazu **Beispielfotos** zum Ausprobieren und ein neues Programmsymbol.

## Neu in V26.12.18 (gegenüber V26.12.08)

### Das Wichtigste in Kürze

- **Seitenleiste in der Reihenfolge der Arbeit:** ORDNUNG (Ordner prüfen, Ordner bereinigen, Ordner-Angaben) → ERKENNEN
  (Fotos taggen, Gesichter, Haustiere) → NACHARBEIT (Tags bearbeiten, Alben) – mit Zahl und grünem ✓ je Schritt.
- **Ordner-Angaben** als eigene Seite und eigenes Fenster mit Ordnerbaum.
- **Tag-Editor neu gestaltet:** Tags als Chips, Fortschritt beim Einlesen, Fotozahlen im Ordnerbaum.
- **KI auswählen statt Prüfen:** LM Studio, Ollama oder ohne KI direkt oben im Kopf.
- **Beispielfotos** zum gefahrlosen Ausprobieren – mit einem Klick heruntergeladen.
- **Lauf-Übersicht:** nach jedem Lauf auf einen Blick, welche Tags und Beschreibungen vorher und nachher in den
  Fotos stehen – mit Problemfotos und Zusammenfassung, als Fenster und als HTML-Datei.
- **Alben, die bleiben:** Ein Album ist ein Tag in der Datei („Album/Italien 2024“) – jede Fotoverwaltung sieht es,
  auch nach einem Programmwechsel. Eigene Seite „Alben“ unter NACHARBEIT; zuordnen im Tag-Editor oder für ganze
  Ordner, exportieren als Kopie.
- **Ordner prüfen und Duplikate suchen:** vor dem Taggen sehen, was aufzuräumen ist.
- **Nextcloud:** Änderungen an den Fotos kommen sicher auf dem Server an; Fotiqueta Albums macht aus den Album-Tags
  echte Nextcloud-Alben.

### Neu und verbessert

- **Neues Symbol:** Das Etikett im Programmsymbol ist jetzt weiß und kräftiger gezeichnet – im selben Stil wie das
  Symbol von Fotiqueta Albums, damit man beide Programme in Taskleiste und Startmenü gut unterscheidet.
- **Warnungen in Gelb:** Hinweise wie „1 Foto fehlt“, Warnzeilen im Protokoll, „noch offen“ in „Ordner bereinigen“ und
  „prüfen“ bei den Gesichtern sind jetzt gelb wie alle Hinweise – kein Orange mehr.
- **Umbenennen aus Fotiqueta Albums:** Läufe, in denen Fotiqueta Albums ein Album auch in Nextcloud oder in den
  Ordner-Angaben umbenannt hat, nimmt Fotiqueta nicht zurück und verweist auf Fotiqueta Albums – sonst gingen nur die
  Fotos zurück und die Namen liefen auseinander.
- **Offene Änderungen auf einen Blick:** Ein gelbes „!“ in der Seitenleiste bei „Alben“ und „Ordner-Angaben“ zeigt, dass
  gespeicherte Angaben noch nicht in allen Fotos stehen – etwa ein herausgenommenes Album. Es verschwindet, sobald sie
  geschrieben sind, mit „In die Fotos schreiben …“ oder beim nächsten Lauf. Nach „Rückgängig“ erscheint es wieder, wenn
  die Angaben dadurch in den Fotos fehlen.
- **Gesichter und Haustiere mitsuchen:** Die Häkchen stehen jetzt auch direkt bei „Fotos taggen“ unter „Durchlauf“ –
  dieselben Einstellungen wie auf den Seiten „Gesichter“ und „Haustiere“.
- **Neu: „Ordner prüfen“** – ganz oben in der Seitenleiste: Fotiqueta liest den Ordner vor dem Taggen und empfiehlt, was
  zuerst zu tun ist: doppelte Fotos (auch gleiche Bilder mit anderen Angaben), Dateinamen, Fotos ohne GPS und ohne Ort, Tags.
  Bei gleichen Bildern steht daneben, was verschieden ist, und „Im Tag-Editor ansehen“ zeigt nur diese Fotos.
- **Startmenü:** Fotiqueta lässt sich ins Startmenü eintragen – gefragt beim ersten Start, später unter „Technik & System“. Je ein
  Knopf legt Startmenü-Eintrag und Desktop-Verknüpfung an und entfernt sie wieder.
- **Schlagwörter nur in IPTC:** Hatte ein Foto Schlagwörter nur im IPTC-Feld, bleiben sie beim Zuordnen von Alben, Personen und Tieren
  erhalten und lassen sich im Tag-Editor einzeln löschen.
- **Duplikate auch nach dem Taggen:** Zwei gleiche JPEG-Fotos gelten auch dann als Duplikat, wenn beide nacheinander dieselben Tags
  bekommen haben.
- **Freier Speicherplatz:** Die Seite „Sicherungen“ zeigt neben dem belegten auch den freien Platz auf dem Laufwerk.
- **Gesperrte Dateien:** Ist eine Datei kurz gesperrt (Virenscanner, Synchronisieren), meldet Fotiqueta das und überschreibt nichts;
  beim Zurücknehmen mehrerer Läufe bleibt die richtige Reihenfolge gewahrt.
- **Seitenleiste:** Ein blaues „…“ zeigt, wo gerade gearbeitet wird.
- **Nextcloud-Alben:** Das eigenständige Programm Fotiqueta Albums (https://github.com/Weberbeis/fotiqueta-albums) gleicht die
  Album-Tags mit den Alben in Nextcloud ab. Es ist nicht Teil von Fotiqueta.
- **Meldung am Laufende:** Nach dem Ansehen der Problemfotos zeigt sie nur noch die offenen; sind alle abgehakt, ist sie
  erledigt.
- **Einfügen mit Schutz:** Landet versehentlich eine ganze Webseite in einem Eingabefeld, fügt Fotiqueta sie nicht ein und
  sagt warum. Rückfragen sind nie mehr höher als der Bildschirm, ihre Knöpfe immer erreichbar.
- **Ruhiger Fortschrittsbalken:** Bei der Gesichter- und Tiersuche am Ende eines Laufs füllt sich der Balken einmal
  gleichmäßig, statt hin und her zu springen.
- **Ordner-Angaben speichern:** Wer ein Album oder einen Tag eintippte und gleich auf „Speichern“ klickte, verlor
  manchmal den Klick – der Knopf rutschte unter der Maus weg. Behoben.
- **KI-Modell nur mit Verbindung:** Ist LM Studio bzw. Ollama nicht erreichbar, ist das Modellfeld leer statt ein Modell
  anzuzeigen, das gerade niemand liefern kann. Ihre Wahl bleibt gemerkt und kommt mit der Verbindung zurück.
- **Plan passt immer zur Auswahl:** Ändern Sie in „Ordner bereinigen“ nach dem Erstellen eines Plans die Auswahl, sind
  „Plan öffnen“ und das Ausführen gesperrt, und ein Hinweis daneben sagt, dass der Plan neu zu erstellen ist.
- **Videos in einen eigenen Ordner:** „Ordner bereinigen“ kann Videos jetzt auch ganz aus dem Bilderordner
  herausnehmen – in einen eigenen Ordner außerhalb (vorgeschlagen: „Videos“ neben dem Bilderordner, auch auf einem
  anderen Laufwerk), mit denselben Unterordnern wie bei den Fotos. So wandern große Videos beim Kopieren, Sichern oder
  Synchronisieren der Fotos nicht mehr mit. Wie immer: erst der Plan, dann ausführen, Dateidatum bleibt, „Letzte
  Änderung rückgängig“ holt alles zurück. Das Video eines Live-Fotos bleibt beim Foto. Auch „Ordnerstruktur bauen“
  kann die Videos in diesen Ordner legen – dort nach demselben Aufbau wie die Fotos (z. B. „Videos\2023\03“);
  der Ordner lässt sich in beiden Schritten wählen und gilt für beide.
- **Ordnerstruktur bauen in einem Datumsordner:** Ist der Bilderordner selbst schon „2026\12“, bleiben passende Fotos
  liegen – bisher entstand darin noch einmal „2026\12“.
- **Ordnerstruktur bauen erkennt Duplikate:** Liegt im Zielordner schon dieselbe Datei (Byte für Byte gleich), wird
  sie nicht mehr als zweite Fassung mit „_1“ daneben gelegt. Sie bleibt liegen und erscheint unter „Nacharbeiten“
  mit dem Gegenstück daneben – von dort kann sie in den Papierkorb.
- **Nacharbeiten – In den Datumsordner verschieben:** Liegt ein Foto in einem Datumsordner, zu dem sein Aufnahmedatum
  nicht passt, zeigt „Nacharbeiten“ den richtigen Ordner an und legt es auf Knopfdruck dorthin (der Ordner wird bei
  Bedarf angelegt, das Video eines Live-Fotos geht mit). Nennt der Dateiname ein anderes Datum, entscheiden Sie, welcher
  Ordner stimmt. „Letzte Änderung rückgängig“ holt alles zurück.
- **Duplikate suchen:** Neuer Knopf in Schritt 2 von „Ordner bereinigen“. Findet Fotos und Videos, die Byte für Byte
  gleich sind – nur im selben Ordner (z. B. „IMG_1234.jpg“ und „IMG_1234_1.jpg“) oder auch über Ordner hinweg. Es
  bleibt jeweils die Datei ohne „_1“, „(2)“ oder „- Kopie“ im Namen; die übrigen erscheinen in „Nacharbeiten“ in der
  neuen Gruppe „Duplikate“ mit der gleichen Datei daneben. Die Suche selbst ändert nichts.
- **Fortschritt beim Struktur-Plan:** Beim Erstellen des Plans (auch beim Dateinamen-Plan) zeigt Fotiqueta, wie viele
  Aufnahmedaten schon gelesen sind, und die ungefähre Restzeit – bei großen Ordnern sieht man, dass es vorangeht.
- **Nextcloud:** In Ordnern, die der Nextcloud-Client synchronisiert, verschiebt Fotiqueta das Dateidatum um eine
  Sekunde, wenn eine Änderung die Datei gleich groß lässt (z. B. ein Tag gegen einen gleich langen getauscht) –
  abwechselnd vor und zurück, es bleibt also immer beim Aufnahmedatum. Sonst lädt Nextcloud solche Änderungen nie
  hoch. In allen anderen Fällen bleibt das Dateidatum wie bisher unverändert.
- **Inhaltsverzeichnis:** Neben der Lauf-Übersicht („Was hat dieser Lauf gemacht?“) gibt es jetzt das
  Inhaltsverzeichnis („Was steht jetzt in meinen Fotos?“): eine HTML-Datei je Ordner mit allen Tags, Beschreibungen,
  Personen, Haustieren, Alben und Orten, dazu die Fotos ohne Tags und die Fotos je Album. Es entsteht am Ende jedes
  Laufs – auch bei „Nur analysieren“ – und jederzeit im Tag-Editor mit „Inhaltsverzeichnis …“. Es zeigt immer den
  aktuellen Stand, auch nach Änderungen im Tag-Editor.
- **Lauf über Nacht:** Wurde der Rechner nach einem Lauf heruntergefahren, zeigt Fotiqueta beim nächsten Start einmal
  die Zusammenfassung, die sonst am Ende des Laufs kommt – mit „Der letzte Lauf ist heute Nacht um 03:12 fertig
  geworden“, Ergebnis, Sicherung, „Problemfotos ansehen“ und „Übersicht ansehen“. So geht das Ergebnis eines langen
  Laufs morgens nicht unter.
- **Weniger übersprungene Fotos:** Nennt die KI zu wenige Tags (oft bei Szenen mit Personen), fragt Fotiqueta einmal
  nach. Reicht es dann immer noch nicht, werden Beschreibung und Tags trotzdem geschrieben und das Foto unter
  „Problemfotos“ gemeldet – bisher blieb das Foto ganz ohne Beschreibung. Fotos mit früheren KI-Tags bleiben dabei
  unverändert, damit diese nicht durch weniger neue ersetzt werden.
- **Alben als Tags:** Alben stehen nicht mehr nur in der Datenbank eines Programms, sondern als Tag „Album/Name“ in
  der Datei – lesbar für digiKam, Lightroom und jede Fotoverwaltung, die Schlagwörter liest. Ein Foto kann in
  beliebig vielen Alben sein und bleibt an seinem Ort. Im Tag-Editor öffnet „Alben …“ ein kleines Fenster: markierte
  Fotos hinzufügen oder herausnehmen, die Fotos eines Albums zeigen und „Album exportieren …“ – die Fotos werden als
  Kopie in einen eigenen Ordner gelegt (Ziel jedes Mal wählbar, vorgeschlagen ist der Download-Ordner), z. B. für ein
  Fotobuch. In den Ordner-Angaben gibt es ein Feld „Alben“: jedes Foto im Ordner und in allen Unterordnern kommt beim
  nächsten Lauf (oder mit „In alle Fotos …“ im Tag-Editor) in diese Alben. Alben sind geschützt wie Personen: kein
  KI-Lauf und kein „Alle Tags ersetzen“ nimmt sie heraus. **Unteralben** für mehrere Reisen an dasselbe Ziel:
  „Venezuela/2019“ wird zu „Venezuela › Venezuela 2019“ (höchstens drei Ebenen) – jedes Schlagwort bleibt auch ohne
  Baum eindeutig, und „Venezuela“ findet alle Reisen.
- **Lauf-Übersicht:** Am Ende jedes Laufs zeigt „Übersicht ansehen“ (auf der Seite „Fotos taggen“ der Knopf
  „Lauf-Übersicht“) gut lesbar, was der Lauf geändert hat: oben eine Zusammenfassung über alle Fotos und die
  Problemfotos (die häufigsten neuen Tags getrennt nach Inhalt und Orten), darunter je Foto Tags und Beschreibung vorher
  und nachher – neue Tags grün, entfernte rot durchgestrichen. Je Foto: öffnen, im Explorer zeigen oder gleich im Tag-Editor öffnen. Dieselbe Übersicht liegt als
  HTML-Datei neben dem CSV-Bericht (zum Aufheben, Drucken oder als PDF), auf Wunsch mit Vorschaubildern. Ein- und
  ausschalten unter „Fotos taggen › Durchlauf › Ablauf“; alte Übersichten räumt „Ordner bereinigen › Alte Berichte
  aufräumen …“ mit auf – nur die älteren (die neueste je Ordner bleibt) oder alle.
- **Seitenleiste:** Die Gruppen folgen dem Ablauf – ORDNUNG, ERKENNEN, NACHARBEIT, WERKZEUGE, SYSTEM. Jeder Schritt
  zeigt, wo Sie stehen: eine Zahl für das, was noch offen ist (z. B. noch nicht getaggte Fotos, umzubenennende
  Dateien), ein grünes ✓, wenn er für den Bilderordner erledigt ist. Ohne KI ist „Fotos taggen“ ausgegraut.
- **Ordner-Angaben** (bisher „Feste Tags & Ort je Ordner“): eigene Seite in der Seitenleiste, die gleich ein eigenes
  Fenster öffnet – links der Ordnerbaum (● = Ordner mit Angaben), in der Mitte feste Tags als Chips und der Ort für
  Fotos ohne GPS, rechts alle gespeicherten Angaben. Der Name ist jetzt überall derselbe.
- **Tags bearbeiten:** Der Eintrag in der Seitenleiste öffnet den Tag-Editor direkt. Die Tags der Auswahl stehen als
  Chips (dunkel = in allen Fotos, hell = nur in einigen, × entfernt), markierte Chips sind deutlich hervorgehoben.
  Die Beschreibung steht in einem hellblauen Feld mit „✎ hier ändern“; der Ort erscheint als eine Zeile, die Felder
  klappen mit „Ort ändern …“ auf.
- **Einlesen großer Ordner:** Der Tag-Editor zeigt Fortschritt, Zahl und „Einlesen abbrechen“; die ersten Fotos
  erscheinen schon während des Lesens. Ab 2.000 Fotos mit Unterordnern fragt er vorher. Der Ordnerbaum nennt die
  Zahl der Fotos je Ordner.
- **KI auswählen:** Der Knopf neben dem KI-Modell heißt „Auswählen …“ und öffnet eine kleine Rückfrage: LM Studio,
  Ollama oder ohne KI, darunter das Modell. Ohne KI steht im Kopf „Ohne KI – kein Modell nötig“.
- **Eigene Fenster** (Tag-Editor, Ordner-Angaben, Gesichter/Tiere zuordnen, Problemfotos, Nacharbeiten) öffnen genau
  über dem Hauptfenster in derselben Größe; beim Schließen ist das Hauptfenster wieder vorne.
- **Eingabefelder für Inhalte** (Tags, Beschreibung, Ort) sind hellblau und mit ✎ markiert; die Tag-Chips gibt es auch
  in Problemfotos und Nacharbeiten.
- **Knöpfe** geben beim Klicken eine sichtbare Rückmeldung, ohne dass danach ein Rahmen stehen bleibt.
- **Beispielfotos:** Unter „Technik & System › Programm“ lassen sich 42 Fotos ohne Personen und ohne Tags
  herunterladen (ca. 42 MB, mit Prüfsumme) und gleich als Bilderordner wählen – und später wieder löschen.
- **Texte:** Hinweise nennen keinen bestimmten Cloud-Speicher mehr, sondern sprechen allgemein von Cloud- und
  Sync-Ordnern bzw. NAS. Beispiel-Fisch in Texten und Anleitung ist jetzt der Thunfisch.
- **Anleitung:** Teil 06 heißt „Tags bearbeiten und Ordner-Angaben“; die Anleitung beschreibt immer die aktuelle
  Version und nennt keine Versionsnummer mehr.
- **Meldungen bleiben stehen:** Übersicht, Inhaltsverzeichnis oder Problemfotos lassen sich am Ende eines Laufs
  nacheinander ansehen – erst „OK“ schließt die Meldung.
- **Abkürzungen:** Steht in der Beschreibung „IPTV“, heißt auch der Tag „IPTV“ (bisher „Iptv“).
- **Protokoll:** Nach einer Aufgabe klappt es wieder zu, wenn die Seite sonst nicht ganz zu sehen wäre.
- **Genug Platz für die Sicherung?** Vor dem Start schätzt Fotiqueta den Platzbedarf der Sicherung und warnt, wenn er
  nicht reicht – mit der Möglichkeit, gleich einen anderen Sicherungsordner zu wählen. Wird der Platz während des
  Schreibens knapp, stoppt Fotiqueta und lässt 2 GB frei. Kein Foto wird ohne Sicherung verändert.
- **Ordner-Angaben nach „Rückgängig“:** Die Abschlussmeldung sagt, welche Angaben gespeichert bleiben und beim nächsten
  Lauf wieder geschrieben werden.
- **Verlässlicher (externe Prüfung des Programms):** Sicherungen von Fotos auf einem NAS lassen sich wiederherstellen;
  aus Fotos entfernte Alben tauchen nicht mehr in anderen Feldern wieder auf; Personen-Tags werden wie die Tiernamen
  geschrieben und berücksichtigen Groß-/Kleinschreibung; Gesichter- und Tiersuche übergehen versteckte Papierkorb- und
  Sicherungsordner; beim Beenden werden laufende Exporte fertig geschrieben; das Mausrad funktioniert nach der Liste
  der Ordner-Angaben überall weiter, auch mit Touchpad. Wird ein Album aus den Ordner-Angaben genommen, gehen seine
  Unteralben mit (sonst stünde das Foto weiter unter dem Album).
- **Ordner bereinigen:** Kann ein Plan nicht erstellt werden (z. B. weil der vorige noch in einer Tabellenkalkulation
  geöffnet ist), sagt Fotiqueta das – und bietet nicht mehr den alten Plan zum Ausführen an.
- **Ort für die KI:** Auf Wunsch erfährt die KI den Ort aus den GPS-Daten schon vor der Analyse und kann genauer benennen,
  was zu sehen ist (Standard; umschaltbar „vor der KI / nach der KI“ unter „Durchlauf › Ortsdaten“).
- **Statuswerte:** neue Reihenfolge; was sich während des Laufs ändert, ist blau hervorgehoben, und „Noch zu tun“ leuchtet bei jedem Foto kurz grün.
- **Ordner-Angaben:** Auch Fotos, die die KI auslässt (z. B. völlig unscharf), bekommen Album, feste Tags und Ort des Ordners.
- **Meldungen:** Hinweise, Fehler und Ja/Nein-Fragen erscheinen im Stil des Programms statt als Windows-Fenster.
- **Ordner-Angaben schreiben – verlässlicher:** „In die Fotos schreiben …“ und der Lauf tun jetzt in jedem Fall dasselbe:
  Nach dem Schreiben fester Tags bleiben die Tags der KI ersetzbar, ein Unteralbum, das ein Unterordner weiter verlangt,
  bleibt im Foto, und was in Unterordnern herausgenommen wurde, kommt mit heraus. Das gelbe „!“ verschwindet genau dann,
  wenn wirklich alles in den Fotos steht. Ist die Datei mit den Ordner-Angaben gerade gesperrt oder beschädigt, nimmt der
  Lauf keine festen Tags mehr aus den Fotos.
- **Lauf-Übersicht:** zeigt auch, was Fotos ohne KI-Tags aus den Ordner-Angaben bekamen, und herausgenommene Alben.
- **Laufende:** Lässt sich der CSV-Bericht nicht speichern (Netzlaufwerk weg, Platte voll), kommt ein Hinweis;
  Inhaltsverzeichnis und Vergleichsübersicht entstehen trotzdem.
- **Aktuelle Komponenten:** ExifTool 13.68 (vorher 13.66), Python 3.14.11 (vorher 3.14.10) und openai 3.73.0
  (vorher 3.65.0); die übrigen Pakete (numpy, onnxruntime, Pillow, geopy, PyInstaller) waren bereits auf dem neuesten Stand.

## Über V26.12.08

**V26.12.08** (freigegeben am 08.12.2026) macht Fotiqueta **übersichtlicher und verlässlicher im Alltag**: Rückfragen
und die Meldung am Laufende zeigen in Ampelfarben auf einen Blick, was zu tun ist, „Problemfotos“ und „Nacharbeiten“
gliedern ihre Listen als Ordnerbaum. **Feste Regeln** statt Einstellungen: Das Änderungsdatum der Dateien bleibt
immer erhalten, unveränderte Fotos werden nie neu geschrieben. Einzahl und Mehrzahl werden jetzt auch innerhalb eines
Laufs angeglichen. Texte und Anleitung sprechen allgemein von Ihrer Fotoverwaltung, statt nur digiKam zu nennen.
Wer vom alten **Foto-Tagger** kommt, liest bitte den Hinweis unter „Über V26.11.28“.

## Neu in V26.12.08 (gegenüber V26.12.06)

### Das Wichtigste in Kürze

- **Rückfragen und Meldung am Laufende in Ampelfarben** – kurz, mit Haken-Liste und Knöpfen mit Namen.
- **Problemfotos und Nacharbeiten als Ordnerbaum.**
- **Dateidatum bleibt immer erhalten, unveränderte Fotos werden nie neu geschrieben** – feste Regeln statt Häkchen.
- **Einheitlichere Tags:** Einzahl/Mehrzahl auch innerhalb eines Laufs angeglichen.
- **Nicht an digiKam gebunden:** Texte und Anleitung für jede Fotoverwaltung.

### Neu und verbessert

- **Ampelfarben für Befunde:** In „Problemfotos“, „Nacharbeiten“ und in der Meldung am Laufende zeigen farbige
  Schilder auf einen Blick, was los ist – **rot** der Grund bzw. Fehler, **gelb** eine weitere Schwäche oder „bitte
  ansehen“, **grün** in Ordnung („Ohne Fehler abgeschlossen“), **blau** reine Information (z. B. Vergleichslauf).
  Das bräunliche Orange ist verschwunden.
- **Problemfotos übersichtlicher:** Liste als Ordnerbaum (Grund → Ordner → Dateiname, einfache Ketten wie
  `2026\11` zusammengefasst) statt langer Pfade, die Schärfe steht als Schild unter dem Foto statt in einer eigenen
  Spalte, Befunde aus Vergleichsläufen bekommen ein blaues Schild, Doppelklick auf das Vorschaubild öffnet das Foto.
- **Nacharbeiten:** ebenfalls mit Ordnerbaum und Befund als Ampel-Schild („identisch“ grün, „Serienbild –
  verschiedene Aufnahmen“ gelb, „Doppelt“ rot).
- **Kleine Bildschirme und Spanisch:** Die Mindestbreite des Fensters wird jetzt gemessen statt geschätzt – kein
  abgeschnittener Text mehr, auch auf Spanisch; lange Erklärungen brechen um, die Links „Anleitung · Neuigkeiten ·
  Nach Updates suchen“ stehen in der Zeile der ExifTool-Anzeige. Fenster „Problemfotos“ und „Nacharbeiten“: Liste und
  Vorschau schrumpfen gemeinsam, waagrechter Rollbalken bei langen Zeilen, alle Knöpfe bleiben sichtbar.
- **Meldung am Laufende:** Fotos mit Fehler eigener roter Kasten, „Bitte ansehen“ gelb, Rechtschreibhinweise gelb,
  grünes „Ohne Fehler abgeschlossen“. Ein gestoppter Lauf heißt immer „Lauf gestoppt nach …“ und ist blau (Stoppen ist keine Warnung); war noch kein Foto fertig, steht nur „Es wurde kein Foto bearbeitet“.
  Nach dem Schließen der Meldung zeigt die Statuszeile unten wieder „Bereit.“; wählen Sie einen anderen
  Bilderordner, verschwinden auch die Zahlen und die Ausgabe des letzten Laufs. Nach einem Vergleichslauf öffnet der
  Knopf „Vergleich öffnen“ direkt die Vergleichstabelle.
- **Dateidatum bleibt immer erhalten:** Die Einstellung „Änderungsdatum der Dateien erhalten“ gibt es nicht mehr –
  Fotiqueta ändert das Datum der Dateien nie, genau wie das Aufnahmedatum. Ebenso werden Fotos, an denen sich nichts
  ändert, nie neu geschrieben (Einstellung „Unveränderte Bilder nicht neu schreiben“ entfällt). Wie „Sicherung immer
  an“ feste Regeln.
- **Einheitliche Tags im selben Lauf:** Einzahl und Mehrzahl werden jetzt auch zwischen den Fotos eines Laufs
  angeglichen – schreibt die KI erst „Marktstände“ und später „Marktstand“, bleibt es bei „Marktstände“. Bisher galt
  das nur für Tags, die schon vor dem Lauf in den Fotos standen.
- **Rückfrage vor dem Start kürzer:** Ordner gekürzt, darunter eine Liste mit Haken (✓ an, – aus) statt vieler
  Zeilen mit Klammern; „ALLE Tags ersetzen“ als roter Kasten.
- **Weitere Rückfragen aufgeräumt:** vor „Gesichter/Tiere zuordnen“ (Jetzt suchen / Sofort öffnen), beim Schreiben
  im Tag-Editor und der Namen, unter „Sicherungen“ und „Ordner bereinigen“ – Überschrift, kurze Abschnitte, farbige
  Kästen und Knöpfe mit Namen („Rückgängig machen“, „Löschen“) statt „Ja/Nein“.
- **Symbole in den Rückfragen:** passend zur Ampel gezeichnet – grünes Häkchen, rotes „!“, blaues „?“ bzw. „i“ –
  statt der Windows-Symbole.
- **Nicht an digiKam gebunden:** Beschriftungen und Hinweise sprechen allgemein von Ihrer Fotoverwaltung
  („Getaggt (alle Programme)“, „Vorhandene Tag-Hierarchie nutzen“); digiKam und Lightroom kommen nur noch als Beispiele
  und dort vor, wo es um ihre Besonderheiten geht. Anleitungsteil 13 heißt jetzt „Ihre Fotoverwaltung“.
- **Vergleichsmodus:** „Schon mit diesem KI-Modell getaggte Bilder überspringen“ ist dort ausgegraut (wirkt im
  Vergleich nicht), bei „Nur analysieren“ ebenso alle Optionen, die nichts bewirken.
- **Anleitung:** Teil 01 heißt jetzt „Einrichten“ (Fotiqueta wird nicht installiert) und ist auf „herunterladen,
  entpacken, starten“ verkürzt, neuer Abschnitt „Bildschirm und
  Windows-Skalierung“; Bauen aus dem Quellcode, Tests und Mitarbeit stehen jetzt im neuen Teil 16 „Für Experten“.

### Fehlerbehebungen

- **Tag-Editor:** Ein geänderter Ort ging verloren, wenn man „Schreiben“ drückte, ohne vorher „Ort übernehmen“ zu
  klicken („nichts geändert“). Jetzt wird „Ort übernehmen“ blau, solange ein Ort noch offen ist, und „Schreiben“
  übernimmt ihn selbst.
- **Statuszeile nach dem Lauf:** Balken und Fortschritt blieben nach der Meldung stehen; Zahlen und Ausgabe des
  letzten Laufs blieben auch nach dem Wechsel des Bilderordners. Beides wird jetzt geleert.
- **Hinweis zur Schutzliste** zeigte eine interne Schrittnummer.

### Hinter den Kulissen

- **Automatische Tests auf GitHub:** Bei jeder Änderung prüfen jetzt mehr als 7.000 Tests auf einem frischen
  Windows-Rechner, ob alles noch funktioniert. Das Ergebnis ist im Reiter „Actions“ des Projekts zu sehen.
- **Hauptfenster im Code neu gegliedert:** in fünf überschaubare Dateien aufgeteilt. Am Programm ändert sich dadurch
  nichts – es erleichtert die weitere Pflege.
- **Aktuelle Komponenten:** ExifTool 13.66 (vorher 13.64) und openai 3.65.0 (vorher 3.60.0); die übrigen Pakete
  (Python 3.14, numpy, onnxruntime, Pillow, geopy, PyInstaller) waren bereits auf dem neuesten Stand.

## Über V26.12.06

**V26.12.06** (freigegeben am 06.12.2026) macht das **Aufräumen der Fotoordner beweglicher und robuster**: „Ordnerstruktur
bauen“ sortiert wahlweise nach Jahr, Monat oder Tag ein, und eine schon gebaute Struktur lässt sich später in eine andere
Tiefe umbauen – Fotiqueta prüft vorher, ob Ordnername und Aufnahmedaten zusammenpassen. Vor jedem Lauf mit KI prüft
Fotiqueta, ob LM Studio bzw. Ollama antwortet. Eigene Listen pflegen Sie mit „Datei öffnen“ und „In Bibliothek
übernehmen“ direkt am Feld. Dazu viele Absicherungen für OneDrive-Ordner und für fremde Dateien aus mehreren
Code-Prüfungen. Wer vom alten **Foto-Tagger** kommt, liest bitte den Hinweis unter „Über V26.11.28“.

## Neu in V26.12.06 (gegenüber V26.12.01)

### Das Wichtigste in Kürze

- **„Ordnerstruktur bauen“ in drei Tiefen** (JJJJ, JJJJ\MM, JJJJ\MM\TT) – auch nachträglich umbaubar, mit Prüfung von
  Ordnername und Aufnahmedatum.
- **Hinweis „KI-Modell nicht erreichbar“** gleich nach „Start“ statt erst nach dem Einlesen aller Fotos.
- **„Datei öffnen“ und „In Bibliothek übernehmen“** bei allen eigenen Listen.
- **Robuster in OneDrive-Ordnern** und mehr Sicherheit bei fremden Dateien.

### Neu

- **Hinweis „KI-Modell nicht erreichbar“ gleich beim Start:** Antwortet LM Studio bzw. Ollama nicht (oder fehlt das
  gewählte Modell), kommt der Hinweis sofort nach „Start“ – mit „Erneut prüfen“ und „Lauf abbrechen“. Bisher kam die
  Meldung erst, nachdem alle Fotos eingelesen waren. Der Grund steht in der Programmsprache (z. B. „keine Verbindung“,
  „Zeitüberschreitung“ oder „Fehler 404 – stimmt die Adresse?“).
- **„Ordnerstruktur bauen“ in drei Tiefen:** Ordner je Jahr (JJJJ), je Monat (JJJJ\MM, wie bisher) oder je Tag
  (JJJJ\MM\TT). Lose Videos kommen jeweils in den Unterordner „Videos“ daneben; Rückgängig entfernt alle leeren Ordner.
  Der Knopf „Plan öffnen“ steht jetzt auch in Schritt 3. Gibt es nichts einzusortieren, nennt die Meldung den Grund
  (z. B. „die 143 Fotos in Unterordnern bleiben unverändert“ statt nur „keine Fotos mit Aufnahmedatum“).
- **Tiefe der Ordnerstruktur später wechseln:** Eine schon gebaute Struktur (z. B. JJJJ\MM) lässt sich in eine andere
  Tiefe umbauen (z. B. JJJJ\MM\TT). Fotiqueta prüft vorher, ob Ordnername und Aufnahmedaten zusammenpassen: Ein Ordner
  „2020“ voller eingescannter Fotos von 2015 bleibt unverändert, ebenso alle Ordner mit eigenem Namen. Einzelne Fotos mit
  anderem Datum bleiben liegen und erscheinen unter „Übriggebliebene ansehen“.
- **Klarere Wörter unter „Ordner bereinigen“:** Der Knopf heißt jetzt „Letzte Änderung rückgängig“ (vorher „Letzte
  Umbenennung rückgängig“) – er nimmt auch eine gebaute Ordnerstruktur zurück. Nach „Ordnerstruktur bauen“ steht im
  Ergebnis „Einsortiert: 141“ statt „Umbenannt: 141“, beim Zurücknehmen „Zurückgeholt“ statt „Zurückbenannt“.
- **Kurz geöffnete Dateien bleiben nicht mehr liegen:** Hält gerade ein anderes Programm ein Foto fest (z. B. die
  Vorschau im Explorer oder OneDrive beim Synchronisieren), versucht „Ordner bereinigen“ das Umbenennen, Verschieben und
  Zurücknehmen einige Sekunden lang erneut, statt die Datei mit „von einem anderen Prozess verwendet“ auszulassen.
- **Eigene Listen schneller pflegen:** Unter „Eigene unerwünschte Tags“, „Eigene Synonyme“, „Geschützte Tags“ und
  „Eigene Regeln“ für die KI gibt es jetzt je zwei Knöpfe: „Datei öffnen“ öffnet genau die passende Bibliotheksdatei
  (z. B. nur die unerwünschten Tags), „In Bibliothek übernehmen“ schreibt die Einträge aus dem Feld dorthin – auch für
  unerwünschte Tags und KI-Regeln, die das bisher nicht konnten.
- **Robuster in OneDrive-Ordnern:** Hält OneDrive oder ein Virenscanner das KI-Protokoll, die Liste der Problemfotos
  oder die Ordner-Angaben kurz fest, versucht Fotiqueta das Speichern einige Sekunden lang erneut; halbfertige
  Zwischendateien bleiben nicht mehr im Fotoordner liegen.

### Fehlerbehebungen aus einer gründlichen Code-Prüfung

- **Frühere KI-Tags bleiben beim Umordnen erkannt:** Wandert ein Foto beim Wechsel der Ordnertiefe in einen anderen
  Ordner, zieht sein Eintrag im KI-Protokoll (und in der Liste der Problemfotos) jetzt immer an die Stelle, an der
  Fotiqueta ihn später sucht – bei Bedarf in ein neues Protokoll im Bilderordner. Vorher konnten die früheren KI-Tags
  danach als eigene gelten. Rückgängig bringt die Einträge wieder zurück.
- **Mehrmals „Letzte Änderung rückgängig“:** Wird eine Änderung in mehreren Anläufen zurückgenommen (weil zwischendurch
  Dateien gesperrt waren), merkt sich Fotiqueta jetzt alle zurückgeholten Dateien – ältere Änderungen hängen danach
  nicht mehr an „alter Name belegt“ fest.
- **Ordner mit „Feste Tags & Ort“ bleiben beim Umordnen stehen:** Ein Datumsordner, für den es feste Tags oder einen
  Ort gibt, wird nicht aufgelöst – seine Fotos verlören sonst diese Angaben. Die Ausgabe nennt den Ordner.
- **Rückfrage vor „Ordnerstruktur bauen“** nennt, wie viele Dateien aus vorhandenen Datumsordnern umgeordnet werden, und
  sagt ehrlich, dass leer gewordene Datumsordner entfernt werden (Rückgängig legt sie wieder an).
- **„In Bibliothek übernehmen“** übernimmt keine Einträge mehr, die die Bibliothek anders lesen würde („#“ am Anfang,
  „=“, „->“ oder Komma bei Tags) – sie bleiben im Feld, die Meldung nennt sie.
- **Kein zweiter Start während der KI-Prüfung:** Solange Fotiqueta prüft, ob LM Studio/Ollama antwortet, startet keine
  andere Aufgabe. Hängt der Server, gilt er nach etwa 12 Sekunden als „nicht erreichbar“.
- **Kleinere Absicherungen:** Verknüpfungen (Junctions) im Bilderordner werden beim Einsortieren nicht als Datumsordner
  gelesen; leere Ordner werden auch entfernt, wenn der Bilderordner ein ganzes Laufwerk ist; „Nacharbeiten“ erklärt
  Fotos, deren Aufnahmedatum nicht zum Datumsordner passt, und nennt das Datum.

### Weitere Fehlerbehebungen

- **„Letzte Änderung rückgängig“ hängt nicht mehr fest:** Lagen Dateien schon wieder am alten Platz (weil ein
  späterer Lauf mit denselben Dateien schon zurückgenommen war), blieben sie als „übersprungen“ stehen und jeder weitere
  Klick kam nicht mehr weiter. Außerdem legt Rückgängig entfernte Datumsordner wieder an, zählt Fotos und Videos
  getrennt (vorher „78 Videos“ für 78 Fotos) und entfernt leere Datumsordner auch dann, wenn OneDrive sie
  schreibgeschützt markiert hat. Hält OneDrive das KI-Protokoll oder die Problemfotos-Liste kurz fest, versucht Fotiqueta
  das Speichern mehrmals.
- **Tageszeit:** Nachts (vor 4 und ab 22 Uhr) ändert Fotiqueta „Sonnenaufgang“/„Sonnenuntergang“ nicht mehr – ein
  Sonnenuntergang um Mitternacht kann nur ein Bild sein (vorher wurde daraus „Sonnenaufgang“).
- **Keine doppelten Tags in anderer Schreibweise:** Trägt ein Foto einen Tag schon (z. B. „E Bike“), kommt derselbe
  Begriff von der KI nicht noch einmal mit Bindestrich („E-Bike“) dazu.
- Der Hinweis „An Bestand angeglichen“ nennt nur noch Tags, die wirklich ins Foto kommen.
- **Problemfotos bleiben abgehakt**, auch nach einem Wechsel der Programmsprache – Fehlermeldungen werden in Berichten
  und in der Liste der Problemfotos immer gleich (deutsch) gespeichert.
- **„Ordner bereinigen“ und „Nacharbeiten“**: Ist das Rückgängig-Protokoll kurz gesperrt (z. B. durch OneDrive oder
  einen Virenscanner), fehlt trotzdem keine Umbenennung darin; „Letzte Änderung rückgängig“ verträgt auch einen
  Absturz mitten im Schreiben.
- **Tags mit Unterstrich** aus den eigenen Schlagwörtern (z. B. „Baum_fällt“) kommen nicht mehr doppelt ins Foto.
- **Spanische Tags**: Wörter, die sich nur im Akzent unterscheiden („papá“/„papas“), werden nicht mehr verwechselt.
- **Bibliotheken**: Das Protokoll meldet den Umzug in den Ordner der deutschen Tags jetzt auch beim ersten Start, und
  jede Sicherung davor bleibt erhalten.
- **Schutzliste** gilt über alle Tag-Sprachen – nach dem Wechsel auf English bleiben die geschützten deutschen Tags
  geschützt.
- **Sprache der Tags**: lässt sich während eines Laufs nicht mehr umschalten; „Alles importieren“ behält die Sprachen
  dieses Rechners; neue Vorgaben für Felder je Sprache landen in der richtigen Sprache.
- Kleinigkeiten: „1 error“ statt „1 errors“ (und ebenso auf Spanisch) an mehreren Stellen.

### Mehr Sicherheit bei fremden Dateien

- **Fotoordner, Sicherungsordner und Export-Dateien von anderen** können Fotiqueta nicht mehr dazu bringen, ein Programm
  zu starten, fremde Dateien zu überschreiben oder zu löschen oder einen fremden Server im Netzwerk anzusprechen.
- **„Einstellungen laden“** übernimmt aus fremden Dateien keinen ExifTool-Ordner und keine fremde KI-Adresse; Ordner auf
  einem anderen Rechner im Netzwerk erst nach Rückfrage. Die eigenen automatischen Sicherungen bringen weiter alles
  zurück. Der Dateidialog beginnt jetzt im Ordner „Downloads“ – wie beim Sichern.
- **CSV-Berichte** enthalten keine Formeln mehr, die eine Tabellenkalkulation ausführen würde – auch nicht, wenn das
  Programm die Datei an Kommas statt an Strichpunkten trennt.
- **Beschädigte Dateien** in Fotoordnern (Ordner-Angaben, KI-Protokolle, Berichte) brechen keine Abläufe mehr ab; ein
  fremdes KI-Protokoll kann keine Einträge anderer Fotos ändern.
- **„Einstellungen laden“** ändert Bibliotheksdateien erst, wenn Sie die Rückfrage mit „Ja“ beantworten.
- Windows-Programme (ExifTool, Explorer, Herunterfahren) werden mit vollem Pfad gestartet.
- **Sicherungen:** Läufe aus V26.11.20 bis V26.11.24 lassen sich wieder vollständig wiederherstellen; ein beschädigter
  Eintrag sperrt keinen Lauf mehr; die Seite bleibt bei vielen Läufen schneller.
- **Robuster beim Start und beim Rückgängigmachen:** Bibliotheken, die versehentlich als „ANSI“ gespeichert wurden, und
  Dateien mit UTF-8-BOM verhindern den Start nicht mehr; „Lauf rückgängig“ meldet ein beschädigtes KI-Protokoll, statt
  abzubrechen; eine beschädigte Ordner-Angaben-Datei wird als „.defekt“ beiseitegelegt statt überschrieben; Kopien von
  Berichten gelten nicht mehr als neuester Bericht.
- **Unlesbare Bibliotheken:** Ist eine Bibliothek (z. B. KI-Regeln oder Synonyme) nicht lesbar, gelten für sie die
  eingebauten Einträge. Ist die Schutzliste nicht lesbar, startet kein Lauf, der Fotos ändert – sonst könnten geschützte
  Tags wegfallen. „Ordner bereinigen“ legt kein „'“ mehr vor Namen, die mit „-“, „=“, „+“ oder „@“ beginnen.

### Anleitung

- Teil 12 (Ordner bereinigen) beschreibt die drei Tiefen, den Umbau einer vorhandenen Struktur, „Letzte Änderung
  rückgängig“ und einen Tipp für OneDrive; Teile 09 und 10 die neuen Knöpfe an den eigenen Listen; Teil 14 neue
  Einträge zur Fehlerbehebung (z. B. „KI-Modell nicht erreichbar“). Alles auf Deutsch, Englisch und Spanisch.
- Die Startseite auf GitHub ist jetzt **englisch** (`README.md`); die deutsche Fassung heißt `README.de.md`, die
  spanische weiterhin `README.es.md`.
- **Feedback über GitHub:** Die README nennt die Wege für Rückmeldungen – Fehler und Wünsche als Issue (mit Formular,
  das nach Version, Programmsprache und KI-Server fragt), Fragen in den Discussions, Sicherheitslücken vertraulich.

## Über V26.12.01

**V26.12.01** (freigegeben am 01.12.2026) macht Fotiqueta **dreisprachig**: Oberfläche, Meldungen, Anleitung und die
GitHub-Seite gibt es auf **Deutsch, Englisch und Spanisch**. Unabhängig davon wählen Sie die **Sprache der Tags** – in
ihr schreibt die KI Tags und Beschreibungen, und in ihr kommen Ortsnamen, Rechtschreibprüfung und Bibliotheken. Dazu
rund 600 Marken je Sprache, sauberere Schreibweise englischer und spanischer Tags und mehrere Absicherungen aus drei
externen Code-Prüfungen. Ihre bisherigen Bibliotheken zieht Fotiqueta beim ersten Start in den Ordner der deutschen
Tags um (vorher mit Sicherung). Wer vom alten **Foto-Tagger** kommt, liest bitte den Hinweis unter „Über V26.11.28“.

## Neu in V26.12.01 (gegenüber V26.11.30)

### Das Wichtigste in Kürze

- **Fotiqueta auf Englisch und Spanisch** – Oberfläche, Anleitung und README; Sprachfrage beim ersten Start.
- **Sprache der Tags** (Deutsch, English, Español) mit eigener KI-Anfrage, eigenen Listen und Bibliotheken je Sprache;
  auf Wunsch folgt sie der Programmsprache.
- **Rund 600 Marken je Sprache**, Einzahl/Mehrzahl je Sprache, zusammengeschriebene Begriffe werden getrennt.
- **Mehr Sicherheit** beim Import, bei Sicherungen und beim Rückgängigmachen von Umbenennungen.

### Fotiqueta auf Englisch und Spanisch

- **Die ganze Oberfläche gibt es jetzt auf Deutsch, Englisch und Spanisch** – Seiten, Fenster, Meldungen, Protokoll,
  Zusammenfassung und Berichtsanzeigen. Beim ersten Start fragt ein kleines Fenster „Sprache · Language · Idioma“
  (vorgeschlagen ist die Sprache von Windows); später unter „Technik & System › Programm › Sprache“ (gilt nach einem
  Neustart). Die spanischen Texte hat eine Muttersprachlerin geprüft.
- Die CSV-Berichte behalten ihre Spaltennamen und Werte, damit Fotiqueta sie in jeder Sprache wieder lesen kann.
- **Die Anleitung gibt es jetzt auch auf Englisch und Spanisch** – je Sprache ein Ordner (`Anleitung\de`, `Anleitung\en`, `Anleitung\es`); „Hilfe zu dieser
  Seite“, F1 und der Link „Anleitung“ öffnen sie in der Programmsprache. Die README auf GitHub gibt es ebenfalls in
  drei Sprachen.

### Sprache der Tags

- **Neue Einstellung „Sprache der Tags“** rechts in der Reiterzeile von „Fotos taggen“, immer sichtbar (Deutsch,
  English, Español). Gilt für alle Ordner und steht auch in der Start-Rückfrage und im Kopf jedes Laufs. Die Tags,
  die schon in den Fotos stehen, bleiben, wie sie sind.
- **Häkchen „Sprache der Tags folgt der Programmsprache“** unter „Technik & System › Programm“: Wer es setzt, bekommt
  Tags immer in der Sprache der Oberfläche; ohne Häkchen sind beide getrennt einstellbar. Bei einer neuen Installation
  ist es gesetzt, bei bestehenden Einstellungen nicht.
- **Bibliotheken je Sprache:** Synonyme, unerwünschte Tags, Regeln für die KI usw. liegen jetzt in einem eigenen
  Ordner je Sprache der Tags (`Bibliotheken\de`, `\en`, `\es`), mit Dateinamen in dieser Sprache (z. B.
  `Etiquetas_no_deseadas.txt`). Ihre bisherigen Bibliotheken zieht Fotiqueta beim ersten Start einmal in den Ordner
  `de` um (die Endung „_Deutsch“ fällt dabei weg) und sichert den Ordner vorher als ZIP.
- **Die KI wird in der Sprache der Tags gefragt** – mit eigenen Regeln und Hauptkategorien je Sprache. Auf Deutsch
  bleibt die Anfrage genau wie bisher.
- **Ortsnamen und Rechtschreibprüfung** folgen der Sprache der Tags: OpenStreetMap liefert z. B. „Vienna“ bzw.
  „Viena“ statt „Wien“, geprüft wird mit dem passenden Windows-Wörterbuch. Ist es in Windows nicht installiert,
  sagt Fotiqueta einmal, wo man es hinzufügt, und lässt die Tags ungeprüft.
- **Eigene Listen je Sprache:** Hauptkategorien, eigene Synonyme, unerwünschte und geschützte Tags sowie eigene Regeln
  für die KI haben je Sprache der Tags einen eigenen Inhalt und wechseln beim Umschalten mit. Ihre bisherigen Einträge
  gelten weiter für Deutsch.
- **Eingebaute Listen auf Englisch und Spanisch:** Synonyme (z. B. Mehrzahl → Einzahl), unerwünschte Füllwörter,
  Oberbegriffe, Anlässe aus dem Ordnernamen („Boda“, „Wedding“) und die Prüfung von Sonnenauf- und -untergang.
- **Saubere Schreibweise auf Englisch und Spanisch:** Mehrteilige Begriffe kommen mit Leerzeichen („Remote control“
  statt „Remote_control“ oder „CoffeeTable“); deutsche Wörter aus vorhandenen Tags rutschen seltener durch.
  Zusammengeschriebene Begriffe trennt Fotiqueta mit dem Windows-Wörterbuch („Cardboardboxes“ → „Cardboard boxes“).
- **Rechtschreibprüfung:** korrigiert nur noch, wenn das richtige Wort als ganzes Wort in der Beschreibung steht (vorher
  wurde z. B. aus der Marke „Milka“ das Wort „Milk“). Ein frisch installiertes Windows-Wörterbuch wirkt ohne Neustart.
- **Rund 600 Marken je Sprache** in offizieller Schreibweise (vorher 82 für alle Sprachen) – auch Handel und Marken
  aus Österreich, Spanien und Lateinamerika. Wörter, die in einer Sprache zugleich ein normales Wort sind (z. B.
  „Krone“), fehlen dort bewusst.
- **Einzahl/Mehrzahl je Sprache:** Die Angleichung an vorhandene Tags („Árboles“ → „Árbol“, „Cities“ → „City“) folgt
  den Regeln der Sprache der Tags.

### Mehr Sicherheit

- **„Alles importieren“** setzt bei einem Fehler (z. B. volle Platte) jetzt alles zurück – auch Einstellungen und
  Bibliotheken, nicht nur Gesichter- und Tier-Daten.
- **Sicherungen** erkennen, wenn ein anderes Programm (z. B. OneDrive) das Foto genau während des Kopierens ändert,
  und kopieren dann neu.
- Sehr große Bilder werden enger begrenzt (Fotos mit 200 Megapixeln gehen weiter).
- **Umbenennen** („Ordner bereinigen“, „Nacharbeiten“): Jede Umbenennung steht sofort im Rückgängig-Protokoll. Auch
  nach einem Absturz oder Stromausfall mitten im Vorgang nimmt „Letzte Umbenennung rückgängig“ alles zurück – und auch
  ein abgebrochenes Rückgängigmachen bringt das KI-Protokoll wieder in Ordnung.
- **„Alles importieren“** übernimmt eine KI-Adresse nur, wenn sie wirklich auf diesen Rechner zeigt (vorher ließ sich
  die Prüfung mit Adressen wie „127.beispiel.com“ umgehen).
- Gesichter- und Tierdaten vergessen gelöschte Fotos jetzt zuverlässig.

### Weitere Verbesserungen

- **Problemfotos → Tag-Editor:** Neuer Knopf „Tag-Editor“ im Fenster „Problemfotos“ – öffnet den Tag-Editor mit dem
  markierten Foto, z. B. um bei „Zu wenige Tags“ gleich von Hand zu ergänzen.
- **Rechtschreibung auch in der Beschreibung:** Korrigiert Fotiqueta einen Tag eindeutig („Waler“ → „Waller“), wird
  dasselbe Wort auch in der Beschreibung korrigiert.
- **Modellvergleich:** Ein Fehler (z. B. „Fehler KI“) überschreibt in `_Modellvergleich_Uebersicht.csv` kein früheres
  gutes Ergebnis desselben Modells mehr.

### Anleitung

- Neue Abschnitte zur **Sprache der Tags** (Teil 10), zu **Bibliotheken je Sprache** und zur Rechtschreibung je Sprache
  (Teil 09), zum Umzug der Bibliotheken und zum Windows-Wörterbuch (Teil 01) und neue Einträge in der Fehlerbehebung
  (Teil 14). Tipp für Oberbegriffe statt Fantasiewörter (`Wasserfisch = Fisch`).

## Über V26.11.30

**V26.11.30** (freigegeben am 30.11.2026) macht das **Aufräumen der Fotoordner fertig**: Was „Ordner bereinigen“
nicht automatisch erledigen kann – Konfliktkopien von Sync-Programmen, Serienbilder, Fotos ohne Aufnahmedatum –,
erledigen Sie im neuen Fenster **„Nacharbeiten“** mit Vorschau, Vergleich und Empfehlung per Klick. Dazu kommen
verbesserte Vorgaben, die nach einem Update auch bei bestehenden Einstellungen ankommen, eine einheitliche Optik in
allen Fenstern und der erste Schritt zu einem mehrsprachigen Fotiqueta. Wer vom alten **Foto-Tagger** kommt, liest
bitte den Hinweis unter „Über V26.11.28“.

## Neu in V26.11.30 (gegenüber V26.11.29)

### Das Wichtigste in Kürze

- **Neues Fenster „Nacharbeiten“** für alles, was „Ordner bereinigen“ übrig lässt – Konfliktkopien neben ihrem
  Original mit Befund und Empfehlung, Serienbilder nebeneinander, Erledigen mit einem Klick.
- **Konfliktkopien von Nextcloud, Dropbox und Syncthing** werden jetzt ebenfalls erkannt.
- **Neue Vorgaben kommen nach einem Update an** – ohne selbst geänderte Einstellungen anzutasten.
- **Einheitliche Optik** in allen Fenstern (Farben, Knöpfe, Überschriften).

### Neu: Fenster „Nacharbeiten“

- **Was „Ordner bereinigen“ übrig lässt, erledigen Sie jetzt mit einem Klick** – statt Liste öffnen und Dateien im
  Explorer suchen. Knopf „Nacharbeiten …“ in Schritt 2 der Seite „Ordner bereinigen“.
- **Konfliktkopien** von Sync-Programmen stehen neben ihrem Original, mit Erklärung („Warum steht das hier?“),
  Befund und Empfehlung: identisch, inhaltlich gleich (nur interne Kennungen verschieden), nur Tags/Beschreibung
  verschieden (mit beiden Werten) oder Bild verschieden. Dann: „Kopie löschen“, „Kopie statt Original behalten“ oder
  „Beide behalten“.
- **Serienbilder** (mehrere Fotos in derselben Sekunde) nebeneinander – „Trotzdem nach Datum umbenennen“ (mit „_1“,
  „_2“) oder ein doppeltes Foto in den Papierkorb. Fotos ohne Aufnahmedatum lassen sich von Hand umbenennen.
- Gelöscht wird nur in den Windows-Papierkorb; Umbenennungen nimmt „Letzte Umbenennung rückgängig“ zurück.
  Erledigtes lässt sich abhaken.
- Erkannt werden jetzt auch Konfliktkopien von **Nextcloud, Dropbox und Syncthing**.
- Die Texte dafür stehen in eigenen Sprachdateien (Deutsch, Englisch, Spanisch) – ein erster Schritt zu einem
  mehrsprachigen Fotiqueta.

### Verbesserungen

- **Neue Vorgaben kommen nach einem Update an:** Einstellungen, die Sie nie selbst geändert haben, bekommen beim
  ersten Start die verbesserte Vorgabe (z. B. „Vorsilben entfernen“ jetzt mit „Gemeinde, Marktgemeinde,
  Stadtgemeinde“). Selbst geänderte Werte bleiben – Fotiqueta fragt einmal, ob die neue Vorgabe gelten soll. Vorher
  wird automatisch gesichert.
- **Ordner bereinigen – Sync-Konfliktkopien:** Eine Konfliktkopie wie „Foto 1 (# Name clash … #).jpg“ findet ihr
  Original jetzt auch dann, wenn es schon bereinigt „Foto_1.jpg“ heißt (vorher fälschlich „Original fehlt“). Ein
  Kamerafoto (z. B. „DSCF2986.JPG“), neben dem eine Konfliktkopie liegt, wird erst nach Aufnahmedatum umbenannt,
  wenn die Kopie geklärt ist – so bleibt erkennbar, wozu die Kopie gehört. Es steht bis dahin in der Liste „Nicht
  umbenannt“ mit dem Grund „Konfliktkopie daneben“.
- **Ordner bereinigen – Kleinigkeiten:** Wer ohne „nach Aufnahmedatum“ plant, sieht keine veraltete Liste „Nicht
  umbenannt“ eines früheren Plans mehr; jede Zeile im Umbenennungsplan nennt einen Grund (auch wenn nur doppelte „_“
  bereinigt werden).
- **Einheitliche Optik:** Alle Fenster und Seiten nutzen dieselben Farben (Grün = gut, Orange = Warnung, Rot = Fehler),
  dieselben Knöpfe und blaue Bereichsüberschriften; Ordner stehen überall mit blauem Symbol. „Problemfotos“ schreibt
  „1 Foto“ bzw. „4 Fotos“ statt „Foto(s)“.

### Anleitung

- Teil 12 „Ordner bereinigen“ erklärt das Fenster „Nacharbeiten“ mit zwei neuen Screenshots; Teil 01 hat einen neuen
  Abschnitt „Auf eine neue Version wechseln“ (neue Vorgaben); Teil 10 ergänzt.

## Über V26.11.29

**V26.11.29** (freigegeben am 29.11.2026) bringt die **Wiedererkennung Ihrer Haustiere**: Fotiqueta findet Hunde und
Katzen, Sie benennen Ihre Tiere einmal, danach schlägt es sie in den übrigen Fotos vor – lokal und ohne Grafikkarte.
Dazu kommen die Ergebnisse von zwei gründlichen Code-Prüfungen und einer externen Prüfung (viele kleine und einige
wichtige Fehler behoben) und eine überarbeitete Anleitung mit eigener **Einleitung**, die Fotiqueta als eigenständiges
Programm beschreibt.

## Neu in V26.11.29 (gegenüber V26.11.28)

### Das Wichtigste in Kürze

- **Haustiere wiedererkennen:** Neue Seite „Haustiere“ und Fenster „Tiere zuordnen“. Fotiqueta findet Hunde und
  Katzen, Sie benennen eine Gruppe ähnlicher Tiere einmal – danach werden Ihre Tiere in den übrigen Fotos
  vorgeschlagen. Bestätigte Namen kommen als Tag „Haustiere/Name“ in die Fotos (in Fotoverwaltungen wie digiKam unter
  „Haustiere“), immer mit Sicherung und rückgängig. Alles lokal, ohne Grafikkarte (etwa 0,12 s je Foto).
- **Gesichter zuordnen:** Unter „Schon in den Fotos benannt“ steht jetzt je Person eine Gruppe mit Bild und Anzahl.
- **Fortschritt beim Schreiben von Namen:** Der Balken zeigt den echten Stand („Foto 3 von 64“) statt nur Bewegung.
- **Gründlich geprüft:** zwei umfassende Code-Prüfungen – viele kleine und einige wichtige Fehler behoben (siehe
  „Verbesserungen“).

### Verbesserungen

- **Gesichter und Tiere werden nicht mehr unnötig neu durchsucht** – auch nicht nach einem KI-Lauf oder dem
  Tag-Editor. Nach „Lauf rückgängig“ werden die zurückgesetzten Fotos gezielt neu untersucht.
- **Nichts geht verloren**, wenn man im Fenster „Gesichter zuordnen“ bzw. „Tiere zuordnen“ arbeitet, während ein Lauf
  sucht; nach dem Lauf lädt sich das Fenster neu.
- **Mit nur einer gelernten Person bzw. einem Tier** gibt es höchstens „bitte prüfen“, nie „sicher“.
- **Korrekturen nehmen niemandem den Namen weg:** Heißt ein zweites Tier im Foto genauso oder eine Person gleich, bleibt
  ihr Name stehen. Fehlt einem Foto die Tag-Hierarchie (TagsList), wird sie mit allen vorhandenen Schlagwörtern
  angelegt.
- **Fenster:** richtige Bilder nach „Neu einlesen“, Wechsel zum neuen Bilderordner, zugeklappte Abschnitte bleiben zu,
  „Prüfen“ nur, wenn es etwas zu prüfen gibt, Tausenderpunkte und Einzahl („1 Tier in 1 Foto“), eigenes Protokoll für
  „Haustiere“, beim Beenden wird zu beiden Fenstern gefragt.
- **Tag-Editor:** mehrzeilige Beschreibungen werden einzeilig geschrieben (vorher Fehler); ein ergänzter Tiername kommt
  unter „Haustiere/…“; Schlagwörter wie „24.10“ bleiben unverändert; öffnet auch bei ungültigen KI-Einstellungen.
- **KI-Lauf:** Fallen alle KI-Tags weg (z. B. „Unbekannte weglassen“), bleibt das Foto unverändert – frühere KI-Tags
  werden nicht ohne Ersatz gelöscht.
- **Ordner bereinigen:** unmögliche Aufnahmedaten (Monat/Tag „00“) gelten als „ohne Datum“; Umbenennungen in Ketten
  gelingen unabhängig von der Reihenfolge; KI-Protokolle in Oberordnern werden mit umgestellt.
- **Ort:** Die Vorsilben „Gemeinde“, „Marktgemeinde“ und „Stadtgemeinde“ werden standardmäßig entfernt
  („Marktgemeinde Musterdorf“ → „Musterdorf“).
- **Gesichtsrahmen bei gespiegelten Fotos** (manche Selfie-Kameras) stehen an der richtigen Stelle.
- **Zweig für Tiernamen** darf verschachtelt sein („Tiere/Haustiere“), leer geht nicht; der Tag „Haustiere“ allein gilt
  nicht als Name.
- **Import:** Die Rückfrage nennt klar „ALLE Tier-Daten“; nach einem Fehler beim Einspielen kommt der vorherige Stand
  zurück; Größengrenze 4 GB. Einstellungen werden sicher (über eine Zwischendatei) gespeichert.
- **EXE-Bau** prüft Gesichter- und Tier-Modelle einzeln.
- Weitere Absicherungen: sehr lange Pfade bei Sicherungen, abgeschnittene ExifTool-Ausgaben, Schutzliste auch für
  frühere feste Ordner-Tags, Rechtschreibprüfung, Hinweis bei abgeschnittenem Denktext.
- Texte: „digiKam“ steht im Programm nur noch dort, wo es wirklich um digiKam geht („Vorhandenen Namen behalten“
  statt „digiKam-Namen behalten“, „Schon in den Fotos benannt“); die Beschriftung „bereits getaggte überspringen“ wird
  nicht mehr abgeschnitten.

### Haustiere

- Zwei Schritte: **Tiere suchen** (Bilderordner samt Unterordnern) und **Tiere zuordnen** – Stand, Zahl-Schild und
  „Weiter mit Schritt …“ wie bei den Gesichtern.
- **Beim Taggen die Tiere gleich mitsuchen** (Standard an, schreibt nichts) und **auch im Vergleichsmodus**.
- **Mindestgröße** (64 Pixel) und **Mindestschärfe** (40) blenden ferne und verwischte Tiere aus; Regler für
  Vorschläge und Gruppierung.
- Im Fenster: Gruppen je Tier mit Tierbild, „Unbekannt“, „Schon benannt“ je Name; **I** ignoriert fremde Tiere, **K**
  markiert Fehlfunde des Tierfinders; ein doppelt gefundenes Tier (Kopf und ganzes Tier) erscheint als „doppelt?“
  statt mit einem falschen Namen.
- Tiernamen sind wie Personennamen geschützt (KI-Lauf, „ALLE vorhandenen Tags ersetzen“, unerwünschte Wörter); im
  Tag-Editor erscheinen sie als normale Tags.
- Die Tier-Daten (`%APPDATA%\Fotiqueta\Tiere`) kommen beim Umzug immer mit; „Tier-Daten löschen …“ entfernt sie.
- Neue Modelle im Ordner `modelle`: NanoDet-Plus und DINOv2 small (beide Apache 2.0).

### Anleitung

- Teil 05 heißt jetzt **„Gesichter & Haustiere“** und beschreibt Seite und Fenster „Haustiere“; dazu ein Screenshot
  des Fensters „Gesichter zuordnen“ und der beiden neuen Bilder. Übersicht, Schnelleinstieg und die übrigen Teile
  nennen die Haustiere, wo sie dazugehören.
- Die Übersicht zeigt auf der ersten Seite nur noch die Teile; die **Einleitung** folgt auf der nächsten Seite und
  sagt auch, was ohne lokale KI geht.
- Fotiqueta wird als eigenständiges Programm beschrieben; digiKam erscheint nur noch, wo es nötig ist – gebündelt in
  Teil 13 **„digiKam & andere Fotoprogramme“**. Beispiele mit „Waller“ statt „Wels“ (Wels ist auch eine Stadt).

## Über V26.11.28 (erste Version als Fotiqueta)

**V26.11.28** (freigegeben am 28.11.2026) ist die erste Version unter dem neuen Namen. Aus dem **Foto-Tagger** wird **Fotiqueta – der lokale Foto-Tagger**: neuer Name, neue Oberfläche mit Seitenleiste,
dazu der **Tag-Editor**, die Wahl zwischen **LM Studio, Ollama oder ganz ohne KI**, eine **Schutzliste** für Tags, die
die KI nicht sehen kann, **„Ordner bereinigen“ in drei Schritten** bis zur Ordnerstruktur `JJJJ\MM`, der **Umzug auf
einen neuen Rechner** mit einer einzigen Datei und eine Anleitung in Teilen mit Hilfe zu jeder Seite.

> **Wichtig beim Umstieg vom Foto-Tagger:** Fotiqueta beginnt **neu**. Es liest die Daten des Foto-Taggers nicht:
> Einstellungen und Bibliotheken (`%APPDATA%\Foto_tagger`), Gesichter-Lernsammlung, KI-Protokolle
> (`Foto_tagger_KI_Tags.json`), Problemfotos, Ordner-Angaben und Sicherungen bleiben, wo sie sind, werden aber nicht
> übernommen; Fotos mit dem alten Marker „ExifTool (Foto_tagger)“ gelten als von einem anderen Programm getaggt. Eigene
> Bibliotheken (z. B. `Eigene_Synonyme.txt`) lassen sich von Hand nach `%APPDATA%\Fotiqueta\Bibliotheken` kopieren;
> die Gesichter einmal neu lernen. Tags und Beschreibungen in den Fotos selbst bleiben natürlich erhalten.

## Neu in V26.11.28 (gegenüber V26.11.24)

### Das Wichtigste in Kürze

- **Neuer Name und neue Oberfläche:** „Fotiqueta“; Seitenleiste mit WORKFLOW (Fotos taggen, Gesichter, Tag-Editor),
  WERKZEUGE (Sicherungen, Ordner bereinigen) und SYSTEM (Technik & System); „Fotos taggen“ mit Modus-Umschalter und
  vier Unterreitern; alle Seiten passen ohne Rollen ins Fenster.
- **Tag-Editor:** Tags, Beschreibung und Ort vieler Fotos auf einmal bearbeiten – Ordnerbaum, Kacheln mit
  Mehrfachauswahl, Ersetzen in allen markierten Fotos, Ort korrigieren, feste Tags & Ort je Ordner, mit Sicherung.
- **KI-Server wählbar:** LM Studio, Ollama oder „Ohne KI“ (dann nur Gesichter, Tag-Editor und Werkzeuge – ohne
  Fehlermeldungen).
- **Immer gesichert:** Kein Lauf mehr ohne Sicherung; „ALLE vorhandenen Tags ersetzen“ nur mit Sicherungsordner.
- **ALLE vorhandenen Tags ersetzen** (auch eigene und aus digiKam) und eine **Schutzliste** für Anlass-Tags, die
  dabei nie wegfallen.
- **Ordner bereinigen in drei Schritten:** Kameranamen nach Aufnahmedatum, Übriggebliebene ansehen,
  Ordnerstruktur `JJJJ\MM` bauen; Videos neben ihre Fotos; Live-Fotos bleiben zusammen.
- **Umzug:** „Alles exportieren“ / „Alles importieren“ nimmt Einstellungen, Bibliotheken und auf Wunsch die
  Gesichter-Daten in einer ZIP-Datei mit.
- **Hilfe zu jeder Seite:** Link neben jedem Seitentitel und Taste F1 öffnen den passenden Teil der Anleitung.

### Oberfläche

| Bereich | Änderung |
|---|---|
| Aufbau | Kopf mit Logo, Bilderordner, KI-Modell, Prüfen und Status-Schildern (KI-Server, ExifTool); Anleitung, Neuigkeiten, Nach Updates suchen oben rechts. Helle Seitenleiste mit Zahl-Schildern (offene Gesichter, rückgängig machbare Läufe). |
| Fotos taggen | Modus-Umschalter Normaler Durchlauf / Vergleichsmodus / Nur analysieren, Sicherungs-Schild, Unterreiter Durchlauf, KI & Kontext (alles, was die KI erfährt, an einer Stelle), Schlagwörter, Metadaten (mit digiKam). Ein Knopf für Start und Stopp. Statuswerte, schmaler Fortschrittsbalken, Protokoll füllt den restlichen Platz. |
| Ausgrauen | Was im gewählten Modus nicht wirken kann, ist ausgegraut (Wert bleibt). |
| Technik & System | Einmal-Einstellungen: KI-Server, Modell-Parameter, Pfade (mit „Standard“), Programm (Export/Import, Einstellungen sichern/laden, Zurücksetzen, Desktop-Verknüpfung). |
| Fenster | Tag-Editor, Gesichter zuordnen und Problemfotos im neuen Stil; nach dem Schreiben oder Schließen kommt das Hauptfenster nach vorne. Nur ein Fotiqueta-Fenster je Rechner – ein zweiter Start holt das offene nach vorne. |
| Zusammenfassung | Am Laufende gegliedert (Ergebnis, Problemfotos, Sicherung, Ort, Rechtschreibung); „Problemfotos ansehen (N)“ als Hauptknopf. Zeilen mit „Fehler: 0“ sind nicht mehr rot. Zeiten ab 60 Minuten in Stunden. |
| Bedienung | Knöpfe, Seitenleiste und Links per Tastatur (Tab, Enter, Leertaste); Hinweise auch an den Beschriftungen; Nur-Lese-Felder grau. |

### Taggen und Schlagwörter

| Bereich | Änderung |
|---|---|
| Alle Tags ersetzen | Häkchen „ALLE vorhandenen Tags ersetzen“: alle Sach-Tags werden durch die neuen KI-Tags ersetzt; Personen, Ortstags, geschützte und feste Tags bleiben. Kein Kontext an die KI, Start nur mit Sicherungsordner. |
| Schutzliste | `Geschuetzte_Tags.txt` + Feld + Häkchen „Schutzliste aktiv“; gilt beim Ersetzen und Entfernen; Zweige als `Vereine/*`; im Tag-Editor per Rechtsklick „Tag schützen“. |
| Einzahl/Mehrzahl | Hat ein Foto schon „Felsen“, kommt „Fels“ nicht mehr dazu; „palm“ wird „Palme“. |
| Feste Wörter | „Person“/„Personen“ und Wörter aus der Anfrage nie als Tag. |
| Gesichter | „Gesichter gleich mitsuchen“ auf Wunsch auch im Vergleichsmodus. |
| Große Fotos | Fotos mit 200 Megapixeln werden verarbeitet (vorher „DecompressionBombError“). |
| Ort | GPS 0, 0 (Platzhalter mancher Apps) gilt als „ohne GPS“; „OpenStreetMap kennt hier keinen Ort“ statt „keine Antwort“. |
| Modelle | Vorgabe jetzt qwen3-vl-8b-nsfw-caption-v4.5 und `http://127.0.0.1:1234/v1` (schneller als `localhost`); die Modellliste lädt im Hintergrund und zeigt nur Bild-Modelle. |

### KI-Server

| Bereich | Änderung |
|---|---|
| Auswahl | LM Studio, Ollama oder Ohne KI unter „Technik & System“; passende Adresse wird vorgeschlagen. |
| Ollama | Nur Modelle mit Bildverständnis; Denk-Modelle werden auf „ohne Nachdenken“ geschaltet. |
| Ohne KI | Keine Abfrage des Servers, graues Schild „KI aus“, nur „Nur analysieren“ möglich; Gesichter, Tag-Editor und Werkzeuge wie gewohnt. |

### Ordner bereinigen

| Bereich | Änderung |
|---|---|
| Schritt 1 | Reine Kameranamen (`IMG_4201`, `DSC_1234` …) nach Aufnahmedatum umbenennen – nur Einzelfotos, keine Serien- und Live-Fotos; eine Kopie folgt ihrem Original. Videos in einen Unterordner „Videos“ **neben** ihren Fotos (statt gesammelt oben). |
| Schritt 2 | Liste der übrig gebliebenen Fotos (Serienbilder, Live-Fotos, ohne Aufnahmedatum) zum Nachbearbeiten. |
| Schritt 3 | Lose Fotos nach `JJJJ\MM` einsortieren, Videos nach `JJJJ\MM\Videos` oder liegen lassen; das Video eines Live-Fotos bleibt beim Foto. |
| Rückgängig | Für alle drei Schritte wie bisher. |

### Sicherungen, Umzug, Technik

| Bereich | Änderung |
|---|---|
| Sicherung | Immer an, kein Abschalten mehr; Vorgabe-Ordner `Fotiqueta_Sicherung` im Benutzerordner. Spalte „Art“ (Fotos taggen, Problemfotos neu taggen, Gesichter zuordnen, Tag-Editor). Wiederherstellen versucht kurz gesperrte Fotos (OneDrive) mehrmals. |
| Umzug | „Alles exportieren (für neuen Rechner)“ / „Alles importieren“: eine ZIP-Datei; der Import prüft zuerst alles und sichert den bisherigen Stand; ExifTool-Ordner und fremde KI-Adressen werden aus Sicherheitsgründen nicht übernommen. Vorgeschlagener Ordner: Downloads. |
| Beenden | Beim Schließen bleiben keine ExifTool-Prozesse zurück. |
| Gesichter | Stand der drei Schritte wird im Hintergrund ermittelt (abbrechbar), die Seite bleibt bedienbar. |
| Technik | Python 3.14 und aktuelle Pakete (openai, numpy, onnxruntime, Pillow, geopy, PyInstaller), ExifTool 13.64. Oberfläche in Module aufgeteilt. |

### Anleitung

| Bereich | Änderung |
|---|---|
| In Teilen | 16 Teile im Ordner `Anleitung` (Einstieg `00_Uebersicht.pdf`, Schnelleinstieg `02`), ohne Versionsnummer im Namen; Links zwischen den Teilen. Neu: Teil 06 Tag-Editor. |
| Inhalt | Erkenntnisse aus den Modell- und Kontext-Tests (Modellempfehlung, „größer ist nicht besser“, gute Vorgaben vor dem KI-Lauf), Rechtschreibung, Schutzliste, KI-Server, Umzug. |

## Über V26.11.24 (noch als „Foto-Tagger“)

**V26.11.24** (freigegeben am 24.11.2026) bringt die **Gesichtserkennung**: Der Foto-Tagger lernt aus den Namen, die
Sie in digiKam vergeben haben, findet dieselben Personen in neuen Fotos wieder und schreibt Gesichtsrahmen und
Personen-Tags so, wie digiKam sie liest – alles lokal, mit dem ganzen Foto im Blick und mit Sicherung. Dazu kommen
das Fenster **„Problemfotos“**, **Ordner-Angaben** (feste Tags und bekannter Ort für einen Ordner und seine
Unterordner), deutlich **bessere Schlagwörter** (Rechtschreibprüfung, Grundformen, viel größere eingebaute
Bibliotheken) und ein **Programmsymbol**. Einstellungen, Bibliotheken, KI-Protokolle, Berichte und Sicherungen
früherer Versionen werden unverändert weiterverwendet.

Die Versionsnummer ist das Freigabedatum im Format **JJ.MM.TT** – spätere Versionen sind dadurch sofort zeitlich
einzuordnen und sortieren sich richtig.

> **Was der Foto-Tagger macht:** Ein lokales KI-Modell (LM Studio) sieht sich jedes Foto an und schlägt
> Stichwörter und eine kurze deutsche Beschreibung vor. Der Foto-Tagger bereinigt diese Vorschläge, ergänzt den
> Aufnahmeort aus GPS-Daten und schreibt alles mit ExifTool in XMP und IPTC – sichtbar in digiKam und vielen
> Bildprogrammen. **Alles läuft lokal**; einzige Ausnahme ist die Ortsauflösung über OpenStreetMap (abschaltbar).

## Neu in V26.11.24 (gegenüber V26.11.23)

### Das Wichtigste in Kürze

- **Gesichtserkennung:** neuer Reiter und Fenster „Gesichter“ – Namen lernen aus digiKam, Gesichter suchen (auch
  gleich beim Taggen), Vorschläge bestätigen, ändern, später oder ignorieren, dann „In Fotos schreiben“.
- **Fenster „Problemfotos“:** alle gemeldeten Fotos aller Läufe an einem Ort – mit Vorschau, Öffnen, Im Explorer
  zeigen, Neu taggen, Abhaken und Papierkorb.
- **Ordner-Angaben:** feste Tags (z. B. „Wels“) und der Aufnahmeort für Fotos ohne GPS – je Ordner gemerkt, gilt
  auch für die Unterordner und hilft der KI („Wels“ statt „Karpfen“).
- **Bessere Schlagwörter:** Rechtschreibprüfung neuer Tags, Grundformen statt gebeugter Formen, Verwandtschaft
  („Mutter“) nie als Tag, Anlass aus dem Ordnernamen für jedes Foto, eigene Synonyme auf Wunsch auch für vorhandene
  Tags; rund dreimal so viele eingebaute Synonyme, Marken und Füllwörter.
- **Ordner bereinigen:** Videos auf Wunsch in einen Ordner „Videos“, mehr Videoformate, klare Knöpfe.
- **Programmsymbol und Desktop-Verknüpfung** (Rückfrage beim ersten Start).
- **Klarere Anzeigen:** jede Zeile sagt, ob ein Foto kein GPS hat oder die Ortsauflösung aus ist; die Ausgabe zeigt
  immer, was gerade läuft; Restzeiten eher zu hoch geschätzt statt steigend.

### Gesichtserkennung

| Bereich | Änderung |
|---|---|
| Grundlage | Zwei frei lizenzierte Modelle im Ordner `modelle` (YuNet zum Finden, MIT-Lizenz; SFace für den „Fingerabdruck“ eines Gesichts, Apache-2.0-Lizenz), gerechnet mit `onnxruntime` auf dem Prozessor (etwa 0,3 s je Foto, keine Grafikkarte nötig). |
| Namen lernen | Liest alle in digiKam benannten Gesichter der Foto-Bibliothek (oberster Fotoordner) und merkt sich, wie Ihre Personen aussehen. Beim ersten Mal einige Minuten Einlesen plus etwa 0,3 s je Foto mit Gesicht, danach nur neue oder geänderte Fotos. Stoppbar, auch während des Einlesens. |
| Gesichter suchen | Im Bilderordner auf Knopfdruck oder gleich nach dem Taggen (Häkchen, nur im normalen Durchlauf). Schon untersuchte, unveränderte Fotos werden übersprungen. |
| Fenster „Gesichter“ | Gruppen nach Vorschlag („sicher“ / „bitte prüfen“), unbekannte Gesichter derselben Person gruppiert, das ganze Foto mit allen Namen daneben. Bestätigen, Anderer Name, Neuer Name, Später, Ignorieren, Kein Gesicht; mehrere markieren (Rahmen aufziehen, Strg+A), Rückgängig. Nach jeder Entscheidung werden die Vorschläge neu berechnet – ein neu benannter Mensch wird in den übrigen Fotos sofort vorgeschlagen. |
| Schreiben | „In Fotos schreiben“ schreibt Gesichtsbereich (MWG und Microsoft) und Personen-Tags so, wie digiKam sie liest – immer mit Sicherung (rückgängig im Reiter „Sicherungen“), auch vorhandene digiKam-Namen lassen sich korrigieren. In digiKam danach „Metadaten aus Dateien neu einlesen“. |
| Datenschutz | Alles lokal. Die Fingerabdrücke sind biometrische Daten und liegen nur in `%APPDATA%\Foto_tagger\Gesichter`; „Lernsammlung und Gesichter-Daten löschen“ entfernt sie. |

### Problemfotos

| Bereich | Änderung |
|---|---|
| Fenster „Problemfotos“ | Knopf in der Startleiste und in der Zusammenfassung. Fotos nach Grund gruppiert (zu dunkel, unscharf, KI-Fehler …) mit Vorschau, Beschreibung und Tags. Öffnen, Im Explorer zeigen, Neu taggen (nur die markierten, auch wenn schon getaggt), Als geprüft abhaken (wird nicht mehr gemeldet), In den Papierkorb. |
| Dauerhaft | Die Befunde stehen in `_Foto_tagger_Problemfotos.json` im Bilderordner und bleiben über alle Läufe erhalten. |

### Schlagwörter und Bibliotheken

| Bereich | Änderung |
|---|---|
| Rechtschreibung | Neue KI-Tags werden mit dem Windows-Wörterbuch geprüft; Tippfehler korrigiert („Waler“ → „Waller“), unbekannte Wörter auf Wunsch weggelassen. Eigene Liste `Bekannte_Woerter_Deutsch.txt` für Namen, Fachwörter und Mundart. |
| Grundformen | Keine Angleichung an gebeugte Formen („Priestern“), ein kleines Verb im Bestand („fischen“) gilt nicht als Mehrzahl von „Fisch“. |
| Unerwünscht | Verwandtschaft („Mutter“, „Bruder“ – die KI rät sie nur) und „Anlass“ nie als Tag; unerwünschte Wörter auf Wunsch auch aus vorhandenen Tags entfernen. Abgeschaltete Einträge bleiben bei Updates aus. |
| Anlass aus dem Ordner | Ein Anlass im Ordnernamen („Firmung“, „Hochzeit“) wird Tag für jedes Foto des Ordners. |
| Kopierte Ordner | Fotos mit Foto-Tagger-Marker, aber ohne Protokoll (z. B. Kopien) – frühere KI-Inhalte werden als solche erkannt und ersetzt. |
| Eigene Synonyme | Eigene Bibliothek `Eigene_Synonyme.txt` (gilt genau so geschrieben, mit Vorrang), Knopf „In Bibliothek übernehmen“. Neu: „Eigene Synonyme auch auf vorhandene Tags anwenden“ – z. B. macht „waller = Waller“ aus einem alten „waller“ ein „Waller“, auch in der digiKam-Hierarchie (nie bei Personen). |
| Eingebaute Bibliotheken | Rund 290 weitere Synonyme (englische Wörter, Mehrzahlformen), 56 Marken und 32 Füllwörter („Nahaufnahme“, „idyllisch“); „berger/bergen = Berg“ entfernt. Bestehende Bibliotheken bekommen nur, was ihnen fehlt. |

### Ordner-Angaben (feste Tags und Ort)

| Bereich | Änderung |
|---|---|
| Wo | Reiter „Fotos taggen“, Rahmen „Angaben zu Ordnern/Unterordnern (feste Tags & Ort)“, Knopf „Ordner-Angaben …“. |
| Was | Für einen Ordner feste Tags und Ort/Bundesland/Land festlegen. Gilt für den Ordner und seine Unterordner, auch bei späteren Läufen; ein Unterordner kann eigene Angaben haben. Gespeichert als `_Foto_tagger_Ordner.json` im Ordner. |
| Wirkung | Feste Tags kommen in jedes Foto (als eigene Tags). Der Ort gilt nur für Fotos ohne GPS. Beides geht als Hinweis an die KI. Nimmt man einen festen Tag wieder heraus, entfernt ihn der nächste Lauf aus den Fotos (nur diesen). |

### Ordner bereinigen

| Bereich | Änderung |
|---|---|
| Videos | Häkchen „Videos in den Ordner „Videos“ verschieben“ (Unterordner-Struktur bleibt, rückgängig möglich), deutlich gemeldet; weitere Formate (.vob, .ts, .flv, .webm, .divx, .mod, .asf, .ogv). |
| Namen | „X - Kopie“ wird „X-Kopie“ statt „X_-_Kopie“. |
| Knöpfe | „Plan erstellen“, „Plan öffnen“, „Plan ausführen“, „Letzte Umbenennung rückgängig“ – in Ablauf-Reihenfolge, ohne Nummern. |
| Tipp | Beim ersten Start und vor dem Taggen eines neuen Ordners mit unsauberen Dateinamen ein Tipp „Ordner bereinigen“ mit Knopf. Warnung, wenn Fotos schon Gesichter-Daten haben. |

### Oberfläche und Anzeigen

| Bereich | Änderung |
|---|---|
| Reiter | Neue Reihenfolge: Fotos taggen, Gesichter, Metadaten schreiben, Schlagwörter, KI-Einstellungen, Sicherungen, Ordner bereinigen. Reiter mit Rollbalken, wenn sie nicht ins Fenster passen. |
| Ortsdaten | Jede Zeile der Ausgabe endet mit „Ort: …“, „Foto ohne GPS“, „Ortsauflösung aus“ oder „Ort: keine Antwort von OpenStreetMap“ – eindeutig, ob dem Foto die Koordinaten fehlen oder die Ortsauflösung abgeschaltet ist; Zeile am Laufende und CSV-Spalte `Ortsdaten_Status`. |
| Ausgabe | Während eines Laufs zeigt jeder Reiter die laufende Ausgabe; eigene Ausgaben für „Gesichter“, „Ordner bereinigen“ und „Sicherungen“. |
| Restzeit | Bei Gesichter lernen/suchen eher zu hoch geschätzt und dann nur sinkend; „gleich fertig“ statt „0 min“. |
| Start-Rückfrage | Nennt auch Gesichtersuche und Ordner-Angaben. |
| Fenster | Startet ganz sichtbar, merkt Größe, Lage und Reiter. Eigenes Programmsymbol; Desktop-Verknüpfung beim ersten Start (auch über „Einstellungen ▾“). |

### Sicherheit und Robustheit

| Bereich | Änderung |
|---|---|
| Gesichter schreiben | Immer mit Sicherung – auch wenn im Reiter „Fotos taggen“ Vergleich oder Analyse gewählt ist; Sicherung bleibt nach Schreibfehlern; halbe ExifTool-Zwischendateien werden aufgeräumt; Stoppen wirkt vor dem nächsten Foto. |
| Hierarchie | TagsList und Lightroom-Hierarchie laufen nicht mehr auseinander, wenn die TagsList nur wegen Unerwünschten, Synonymen oder festen Tags geschrieben wird. |
| EXE-Bau | Robuster unter OneDrive (keine Konfliktordner mehr); der Bau legt ExifTool und die Gesichter-Modelle dazu. |

## Neu in V26.11.23 (gegenüber V26.11.22)

### Das Wichtigste in Kürze

- **Neue Oberfläche:** sechs Reiter nach dem Arbeitsablauf, je Reiter beschriftete Rahmen, feste Statuszeile.
- **Problemfotos erkennen:** Versehentliche Aufnahmen werden ohne KI übersprungen, möglicherweise unscharfe gemeldet;
  am Ende jedes Laufs eine Liste „Bitte ansehen“ mit Grund.
- **Mehr Überblick beim Lauf:** Reiter klappen beim Start ein, die Ausgabe hat fast die ganze Höhe; danach eine
  Zusammenfassung zum Bestätigen.
- **Über Nacht:** „Am Ende den Rechner herunterfahren“ mit 2 Minuten Vorwarnung.
- **Berichte zuerst:** CSV-Berichte beginnen mit „_“ und stehen im Explorer vor den Fotos.
- **Ordnername als Hinweis:** Die KI erfährt, in welchem Ordner das Foto liegt (z. B. „Firmung 2019“) und erkennt so
  Anlässe und Orte, die man dem Bild allein nicht ansieht.

### Schlagwörter

| Bereich | Änderung |
|---|---|
| Ordnername an die KI | Neues Häkchen im Reiter „Schlagwörter“ (Standard: an). Die Ordner vom Bilderordner bis zum Foto gehen bereinigt mit: `Kinder_Firmung_20190518\Messe` → „Kinder Firmung 2019 / Messe“; allgemeine Namen wie „Bilder“, „DCIM“ oder „100CANON“ entfallen. Anlass: In einem Ordner mit rund 250 Firmungsfotos stand „Firmung“ nur bei 12, dafür oft „Ausflug“, „Freunde“ oder „Schüler“; mit Ordnerhinweis (Gemma 3 12B) bei 111. Vornamen aus Ordnernamen sollen weder Tag noch Beschreibung werden. |
| Absicherung | Nicht jedes Modell hält sich an die Anweisung. Mehrteilige KI-Tags nur aus Ordnerwörtern („Kinder Firmung“) fallen weg, der Anlass allein bleibt; Tippfehler längerer Ordnerwörter („Firmaung“) werden korrigiert. Einen einzelnen Vornamen kann das Programm nicht von einem Anlass unterscheiden – dafür Vornamen unter „Eigene unerwünschte Tags“ eintragen. |
| Hauptkategorien | Höchstens 2 Oberbegriffe je Foto. Schreibt die KI fast nur die Liste ab („Familie, Freunde, Urlaub, Ausflug, Feier, Geburtstag“), fragt der Foto-Tagger einmal ohne die Liste nach konkreten Dingen; die ersten 2 Oberbegriffe bleiben erhalten. Hilft das nicht, steht das Foto unter „Bitte ansehen“. Anlass: Im Modelltest blieben bei 31 von 192 Firmungsfotos nur „Familie, Freunde“ als KI-Tags. |
| Unerwünschte Tags | Gelten jetzt auch für Wörter in mehrteiligen KI-Tags („Kinder Firmung“, wenn „Kinder“ unerwünscht ist); zusammengesetzte Wörter („Kinderzimmer“) bleiben. |

### Neue Oberfläche

| Reiter (vorher) | Inhalt |
|---|---|
| **Fotos taggen** („Lauf“) | „Modus & Umfang“ als Auswahl: Normaler Durchlauf / Vergleichsmodus (+ Bezeichnung) / Nur analysieren; Probelauf „nach [3] verarbeiteten Bildern stoppen“; „Welche Bilder überspringen?“; „Ortsdaten (GPS & OpenStreetMap)“. |
| **Metadaten schreiben** („Schreiben & Sicherung“) | Vorhandene Metadaten behandeln, Datei- & Norm-Optionen, Berichte. |
| **Schlagwörter** („digiKam & Vokabular“) | Tag-Anzahl (Mindest-, gewünschte und Höchstzahl in einer Zeile) & Kontext, Vokabular & eigene Listen, digiKam-Integration. |
| **KI-Einstellungen** („KI & Programme“) | Verbindung & Bildvorbereitung, inhaltliche KI-Regeln, Modell-Parameter & Technik. |
| **Sicherungen** („Sicherungen verwalten“) | Oben die Sicherungs-Einstellungen (Originale sichern, Sicherungsordner), darunter die Verwaltung wie bisher. |
| **Ordner bereinigen** („Dateinamen bereinigen“) | Rahmen „Dateinamen bereinigen“ wie bisher, dazu Berichte umbenennen und „Protokollordner öffnen“; neuer Rahmen „Alte Berichte aufräumen“ (siehe unten). |

Alle Einstellungen behalten ihre Schlüssel – gespeicherte Einstellungen gelten unverändert weiter.

| Bereich | Änderung |
|---|---|
| Startleiste | Start/Stoppen und Ordner/Bericht/Vergleich öffnen nur unter den vier Einstellungs-Reitern – in „Sicherungen“ und „Ordner bereinigen“ wären sie missverständlich. |
| Statuszeile | Fest über der Ausgabe: Bilder gesamt, Offen, Bereits getaggt (inkl. digiKam), Modell. Am Ende eines schreibenden Laufs wird sie auf den neuen Stand gesetzt. |
| Platz für die Ausgabe | Der Reiterbereich ist so hoch wie der gewählte Reiter, nicht mehr wie der höchste. Die Grenze zur Ausgabe lässt sich mit der Maus verschieben (je Reiter gemerkt). Beim Start eines Laufs klappen die Reiter ein und kommen danach zurück; Knopf **„▲ Einstellungen ausblenden / ▼ einblenden“**. |
| Start-Rückfrage | Eigener Absatz zur Sicherung. Ist sie aus: rote Warnung „ACHTUNG – SICHERUNG IST AUS!“, gestartet wird nur mit „Auf eigene Gefahr ohne Sicherung starten“, vorausgewählt ist Abbrechen. |
| Zusammenfassung | Nach jedem Lauf: Dauer, Ergebnis, Zahl der Fotos zum Ansehen, ob und wie sich der Lauf rückgängig machen lässt, CSV-Bericht; Knöpfe **Bericht öffnen** und **OK**. Bei Fehlern, Abbruch oder ohne Sicherung rot mit Warnsymbol. |
| Herunterfahren | Häkchen „Am Ende den Rechner herunterfahren“, gilt nur für den nächsten Lauf. Nur nach normalem Ende (nicht nach eigenem Stoppen), mit 2 Minuten Vorwarnung und **Herunterfahren abbrechen**. |
| Einstellungen ▾ | Öffnet jetzt auch die Bibliotheken. |
| Texte | Richtige Einzahl/Mehrzahl („1 Lauf“, „3 Läufe“) statt „Lauf/Läufe“. |
| Fortschrittszeile | Zeigt neben der Restzeit die ungefähre Dauer je Bild: „Bild 12 von 26 – ca. 30 s je Bild – ca. 7 min verbleibend“ – praktisch beim Vergleich von KI-Modellen. |
| Tausenderpunkt | Große Zahlen in Ausgabe, Statuszeile, Fortschritt und Rückfragen mit Punkt (34.527 Bilder). CSV-Berichte bleiben ohne Punkt, damit Tabellenprogramme richtig rechnen. |

### Problemfotos erkennen

| Fall | Verhalten |
|---|---|
| Fast schwarz, fast weiß, einfarbig | Ohne KI übersprungen („Übersprungen (zu dunkel)“ usw.), Foto bleibt unverändert. Zählt nicht mehr als KI-Fehler – vorher brachen 5 solche Fotos in Folge den Lauf ab. |
| Völlig unscharf (Schärfe unter 20, z. B. Finger vor der Linse) | Ohne KI übersprungen. |
| Möglicherweise unscharf (Schärfe unter der Grenze, Standard 180) | Wird trotzdem getaggt, aber mit Schärfewert im CSV-Hinweis und unter „Bitte ansehen“ gemeldet. Grenze im Reiter „Fotos taggen“ einstellbar. |
| Liste „Bitte ansehen (N)“ | Am Ende jedes Laufs alle Fotos mit Fehler, zu wenigen KI-Tags oder einem der Fälle oben – mit Pfad und Grund. |

Beide Prüfungen lassen sich abschalten. Erprobt an einem Testordner mit 21 Fotos, davon 8 Problemfotos: alle 8
gemeldet, kein Fehlalarm (gute Fotos ab Schärfe 313, Problemfotos 5 bis 162).

### Berichte und Dateinamen

| Bereich | Änderung |
|---|---|
| Berichtsnamen | `_Tagging_Auswertung_DATUM.csv`, `_Tagging_Vergleich_DATUM.csv`, `_Modellvergleich_Uebersicht.csv` – stehen bei Sortierung nach Name vor den Fotos. Ältere Berichte ohne „_“ werden weiter gelesen; eine vorhandene alte Vergleichsübersicht wird weitergeführt. |
| Dateinamen bereinigen | Häkchen „Auch CSV-Berichte des Foto-Taggers umbenennen“: ältere Berichte bekommen ein „_“, mit Plan und Rückgängig. Andere CSV-Dateien bleiben unverändert. |
| Protokollordner öffnen | Neuer Knopf: zeigt im Explorer Plan, Konfliktkopien und alle Rückgängig-Protokolle dieses Bilderordners. |
| Alte Berichte aufräumen | Neuer Rahmen im Reiter „Ordner bereinigen“: je Ordner bleibt der neueste Auswertungsbericht, ältere Auswertungen und Vergleichs-CSVs kommen nach Plan und Rückfrage in den Windows-Papierkorb. Vergleichsübersicht, KI-Protokoll und fremde CSV-Dateien bleiben immer; alte Berichte, aus denen frühere KI-Tags rekonstruiert werden, sind geschützt. |

### KI-Anfrage

| Bereich | Änderung |
|---|---|
| Beschreibung | Die KI soll nur beschreiben, was zu sehen ist – keine Bemerkungen über Fehlendes („kein Lagerfeuer zu sehen“, wenn „Lagerfeuer“ als eigener Tag für den ganzen Anlass vergeben ist) und keine Angaben zum Foto selbst („Hochformatiges Foto eines …“). Der feste Teil der Anfrage ändert sich dadurch einmal. |

### Intern

| Bereich | Änderung |
|---|---|
| Module | `Foto_tagger_kern.py` ist in Bausteine aufgeteilt (`ft_einstellungen`, `ft_exiftool`, `ft_sicherung`, `ft_protokoll`, `ft_bibliotheken`, `ft_tags`, `ft_ort`, `ft_ki`, neu `ft_bildpruefung`) – der Kern selbst hat noch rund 750 statt vorher rund 3.500 Zeilen; leichter zu lesen und zu prüfen. Für Nutzer ändert sich nichts. |
| Entwicklungsverlauf | Wird intern geführt; die Release-Notes beginnen bei der ersten Freigabe V26.11.20 und erscheinen als Textdatei. |
| Tests | Neue Prüfungen für Problembild-Erkennung, Oberfläche (Reiter, Startleiste, Trenner, Einklappen), Zusammenfassung, Herunterfahren (ohne echten Befehl), Berichtsnamen und Dateinamen. Kopf der Test-Gesamtdatei ohne feste Versionsnummer. |

## Neu in V26.11.22 (gegenüber V26.11.21)

V26.11.22 war eine Wartungsversion (22. November 2026): vier seltene Randfälle beim Zurücknehmen und Umbenennen
behoben, zwei Korrekturen bei den Schlagwörtern, keine neuen Funktionen.

### Behobene Fehler (Datenintegrität)

| Fall | Vorher | Jetzt |
|---|---|---|
| Journal beim Zurücknehmen gesperrt (z. B. durch OneDrive) | Die Sperre wurde übergangen. Beim nächsten Start setzte das liegengebliebene Journal den Stand **nach** dem Lauf wieder ins KI-Protokoll – obwohl der Lauf als zurückgenommen galt. | Das Journal wird mit zurückgesetzt (3 Versuche). Gelingt das nicht, gibt es eine Fehlermeldung und der Lauf gilt nicht als zurückgenommen; einfach wiederholen. |
| Fotos mit sehr langem Pfad (über 260 Zeichen) | Die Sicherung war vorhanden, aber das Foto galt als „nicht mehr an diesem Ort“ und wurde nicht zurückgesetzt. | Werden wie alle anderen erkannt und zurückgesetzt. |
| Lauf zurücknehmen, ein Foto fehlt inzwischen | Der Lauf wurde trotzdem als „zurückgenommen“ markiert – damit waren ältere Läufe derselben Fotos zum Zurücknehmen frei. | Nur vollständig zurückgenommene Läufe werden markiert. |
| „Letzte Umbenennung rückgängig“, alter Name inzwischen belegt | Das Foto blieb beim neuen Namen, das KI-Protokoll wurde aber komplett zurückgesetzt: Die Tags zeigten auf die **fremde** Datei mit dem alten Namen, Einträge späterer Läufe gingen verloren. | Nur die Einträge tatsächlich zurückbenannter Fotos werden umgestellt. Übersprungene Fotos bleiben samt Eintrag beim neuen Namen und können später zurückbenannt werden. |

### Weitere Änderungen

| Bereich | Änderung |
|---|---|
| Allgemeine Begriffe | Lieferte die KI bei einem neuen Lauf einen allgemeineren Begriff als beim letzten Mal (z. B. „Fahrzeug“ statt „Auto“), gingen beide verloren: „Fahrzeug“ wurde wegen des alten „Auto“ weggelassen, „Auto“ als alter KI-Tag entfernt. Jetzt zählen beim Weglassen nur Tags, die im Foto bleiben. |
| Personen ohne Gesichtsrahmen | Wurde eine Person in digiKam ohne markiertes Gesicht zugewiesen (nur „People/Name“), galt ihr Name bisher wie ein Sach-Tag: Das Bild zählte als „bereits getaggt“, und der Name konnte in die Vorlage-Liste für die KI geraten. Jetzt werden solche Personen – wie Gesichter – nie als Schlagwort behandelt, auch in der Lightroom-Hierarchie und bei vielen Personen auf einem Bild. |
| Doppelstart-Schutz | Lässt er sich nicht einrichten (z. B. Temp-Ordner ohne Schreibrecht), bricht ein schreibender Lauf jetzt mit klarer Meldung ab, statt ungeschützt weiterzulaufen. Analysieren und Vergleichsmodus laufen weiter. |
| KI-Tags | Typografische Anführungszeichen am Rand („…“, ‚…‘, «…») werden entfernt – vorher wurde ein solcher Tag ganz verworfen. |
| EXE bauen | `requirements-build.txt` mit den erprobten Paketversionen; `EXE_erstellen.bat` installiert genau diese statt jeweils der neuesten – der Bau bleibt reproduzierbar. |
| Tests | Neue Regressionstests für alle oben genannten Fälle (u. a. gesperrtes Journal, Pfad über 260 Zeichen, belegter Name beim Rückgängigmachen) und 25 Prüfungen der Namensregeln beim Umbenennen (Groß-/Kleinschreibung, Zählerreihen). Gegen V26.11.21 schlagen die neuen Tests fehl – die Fehler waren also echt. |
| Kleinigkeiten | Dateien der Umbenennungs-Sicherung werden sofort geschlossen; Kopf der Test-Gesamtdatei aktualisiert. |

## Neu in V26.11.21 (gegenüber V26.11.20)

### Das Wichtigste in Kürze

- **Sicherer schreiben und zurücknehmen:** Zeitlimit für ExifTool, Sicherungen bleiben nach Schreibfehlern
  erhalten, ein Lauf gilt erst als zurückgenommen, wenn auch das KI-Protokoll stimmt.
- **Sicherungen verwalten:** „Alle markieren“ auch bei den Läufen (nochmals drücken = Auswahl aufheben),
  einzelne Einträge per Klick abwählen, beim Wiederherstellen Wahl zwischen ältester und neuester Sicherung.
- **Hilfe direkt im Programm:** Links zu Anleitung und Release-Notes, „Nach Updates suchen“ über GitHub.
- **Besser lesbar:** Zeilenumbruch in der Ausgabe, Spalten und Fenster passen sich der Windows-Skalierung an.

### Sicherheit und Robustheit

| Bereich | Änderung |
|---|---|
| Rückgängig machen | Lässt sich das KI-Protokoll nicht schreiben (z. B. weil OneDrive es gerade synchronisiert), gibt es bis zu 3 Versuche. Gelingt es nicht, wird das als Fehler gemeldet und der Lauf **nicht** als „zurückgenommen“ markiert – vorher konnten Fotos und Protokoll dann auseinanderlaufen. Ein zweites Zurücknehmen ist gefahrlos. |
| ExifTool-Zeitlimit | Das Schreiben eines Fotos darf höchstens 120 Sekunden dauern. Danach wird ExifTool samt Unterprozess beendet, das Foto zählt als „Fehler beim Schreiben“ und der Lauf geht weiter – vorher konnte ein hängendes Laufwerk den Lauf unbegrenzt anhalten. Eine halb geschriebene Zwischendatei wird entfernt. Das Einlesen ganzer Ordner hat bewusst kein Limit. |
| Sicherung nach Schreibfehler | Bleibt jetzt erhalten (vorher verworfen). Nach einem abgebrochenen Schreibvorgang ist so immer der Stand vorher wiederherstellbar. |
| KI-Anfrage | Ohne festes Antwortformat wird nur noch wiederholt, wenn LM Studio genau dieses ablehnt. Andere Fehler (falsches Modell, kein Bildverständnis) werden direkt gemeldet. |

Bewusst **nicht** übernommen wurden aus der Prüfung: Prüfsummen für jede Sicherung (würden jeden Lauf bremsen; die
Größenprüfung erkennt unvollständige Kopien) und eine eigene Bild-Fähigkeitsprüfung der Modelle (ein Modell ohne
Bildverständnis führt sofort zu „Fehler KI“, nach 5 in Folge bricht der Lauf ab).

### Oberfläche

| Bereich | Änderung |
|---|---|
| Kopfbereich | Ohne Überschrift; rechts die Links **Anleitung** und **Release Notes** (öffnen das PDF neben dem Programm, sonst die Fassung auf GitHub) und **Nach Updates suchen** (fragt nur auf Klick bei GitHub nach; übertragen wird nur die Programmkennung). |
| Reiter | „Dateinamen“ heißt jetzt **„Dateinamen bereinigen“**. Reiterschrift so groß wie die übrige Oberfläche. |
| Fenster | Die Mindestbreite wird aus der tatsächlichen Schrift berechnet – Reiter, Links und Knöpfe bleiben auch bei 125/150 % Windows-Skalierung vollständig sichtbar. |
| Ausgabe | Lange Zeilen werden umgebrochen und eingerückt; kein Querscrollen mehr. |
| Sicherungen verwalten | Spalten „Lauf vom“, „Größe“, „Gesichert in“ und „Status“ breit genug für Datum, Uhrzeit und „zurückgenommen am …“. |
| | **Alle markieren** in beiden Ansichten; sind alle markiert, heißt der Knopf **Auswahl aufheben**. |
| | Ein Klick markiert einen Eintrag oder hebt die Markierung auf – zum Aussortieren nach „Alle markieren“. Umschalt- und Strg-Klick wie gewohnt. |
| | Einzelne Fotos mit mehreren markierten Sicherungen: Auswahl **Älteste Sicherung** (meist das Original) / **Neueste Sicherung** / **Abbrechen** statt Abbruch mit Hinweis. |
| | Rückfrage beim Zurücknehmen mehrerer Läufe zählt jedes Foto nur einmal, z. B. „6 Foto(s) (9 Sicherungen)“. |

### Sonstiges

| Bereich | Änderung |
|---|---|
| EXE_erstellen.bat | Am Ende Auswahl **S** = Foto-Tagger starten, **O** = Ordner öffnen, **N** = beenden (nach 60 s automatisch); kein Explorer-Fenster und kein „beliebige Taste“ mehr. |
| Anleitung | Reiter „Dateinamen bereinigen“ ausführlich: betroffene Dateitypen, alle Regeln, Umgang mit Sonderzeichen, Duplikate. |

## V26.11.20 – erste Freigabe: das Wichtigste in Kürze

- **Sicherungen verwalten:** neuer Reiter. Ganze Läufe lassen sich rückgängig machen – Fotos *und* KI-Protokoll.
- **Bibliotheken:** Synonyme, Marken, unerwünschte Tags und die **Regeln für die KI** liegen als bearbeitbare
  Textdateien vor – auch als Grundlage für weitere Sprachen.
- **Weniger wechselnde Tags:** Temperatur 0 als Standard und „Schon mit diesem KI-Modell getaggte Bilder
  überspringen“.
- **Richtiges Modell im Protokoll:** Vermerkt wird das Modell, das tatsächlich geantwortet hat.
  Embedding-Modelle sind nicht mehr wählbar.
- **Bessere Tags:** keine allgemeinen Begriffe neben genaueren, Einzahl/Mehrzahl und Schreibweise passend zu den
  eigenen Tags.
- **Einstellungen sichern und laden**, Zurücksetzen nur noch mit automatischer Sicherung.

## Funktionsumfang auf einen Blick

| Funktion | Kurzbeschreibung |
|---|---|
| KI-Verschlagwortung | 4–6 treffende Tags und eine kurze Beschreibung pro Foto mit einem lokalen Bildmodell in LM Studio oder Ollama (empfohlen: qwen3-vl-8b-nsfw-caption-v4.5). Ohne KI-Server laufen alle übrigen Werkzeuge. |
| Zusatzwissen für die KI | Aufnahmezeit und die vorhandenen eigenen Tags gehen mit, damit die KI ergänzt statt widerspricht. |
| Einheitliches Vokabular | Bibliotheken für Synonyme, Marken, Füllwörter und Regeln; Vorlage aus dem Bestand; Angleichung an eigene Tags. |
| Drei Sprachen | Oberfläche, Meldungen und Anleitung auf Deutsch, Englisch und Spanisch; Sprache der Tags (KI-Anfrage, Listen, Bibliotheken, Ortsnamen, Rechtschreibung) getrennt wählbar. |
| Ortsauflösung | GPS → Ort, Bundesland, Land über OpenStreetMap (abschaltbar), in der Sprache der Tags. |
| Sicheres Neutaggen | Nur frühere KI-Tags werden ersetzt; eigene Tags, Personen und Beschreibungen bleiben. „Gleiches Modell überspringen“. |
| Sicherung und Rückgängig | Sicherung je Lauf, ganze Läufe oder einzelne Fotos zurücksetzen – im Programm. |
| Fotoverwaltungen | Standardfelder XMP und IPTC – sichtbar in digiKam, Lightroom, der Windows-Suche und vielen Bildprogrammen; Tag-Hierarchie (TagsList, Lightroom) wird mitgepflegt. |
| Probelauf & Vergleichsmodus | Wenige Bilder testen; Modelle oder Einstellungen nebeneinander vergleichen, ohne Fotos zu verändern. |
| Gesichtserkennung | Lernt aus schon benannten Gesichtern, schlägt Namen in neuen Fotos vor, schreibt Gesichtsrahmen und Personen-Tags im üblichen Standard – lokal, mit Sicherung. |
| Haustiere | Findet Hunde und Katzen, lernt die eigenen Tiere beim ersten Benennen und schlägt sie in den übrigen Fotos vor; Tag „Haustiere/Name“ – lokal, mit Sicherung. |
| Tag-Editor | Tags, Beschreibung und Ort vieler Fotos auf einmal bearbeiten, mit Ordnerbaum und Mehrfachauswahl. |
| Feste Tags & Ort je Ordner | Feste Tags und bekannter Ort je Ordner (samt Unterordnern), auch als Hinweis an die KI. |
| Problemfotos | Fast schwarze, weiße, einfarbige und völlig unscharfe Fotos ohne KI überspringen, möglicherweise unscharfe melden; Fenster „Problemfotos“ mit Vorschau, Neu taggen, Abhaken und Papierkorb. |
| Bericht | CSV-Auswertung jedes Laufs, Vergleichsübersicht über mehrere Läufe, Zusammenfassung zum Bestätigen. |
| Ordner bereinigen | „(1)“ und Leerzeichen aus Bild- und Videonamen entfernen, Kameranamen nach Aufnahmedatum benennen, Ordnerstruktur `JJJJ\MM` bauen – mit Plan und Rückgängig; Konfliktkopien und Serienbilder im Fenster „Nacharbeiten“ klären; alte CSV-Berichte in den Papierkorb. |
| Oberfläche & EXE | Windows-Oberfläche mit Seitenleiste nach Arbeitsablauf, Statuswerte, Fortschritt und Restzeit, Herunterfahren am Laufende; eigenständige EXE mit ExifTool, den Modellen für Gesichter und Haustiere und eigenem Programmsymbol. |
| Umzug | Einstellungen, Bibliotheken, Tag-Editor, Tier-Daten und auf Wunsch Gesichter-Daten in einer einzigen Export-Datei. |
| Hilfe & Updates | Anleitung in Teilen mit „Hilfe zu dieser Seite“ und F1, Release-Notes direkt aus dem Programm; „Nach Updates suchen“ über GitHub (nur auf Klick). |

## Versionen im Überblick

| Version | Schwerpunkt | Wichtigste Neuerungen |
|---|---|---|
| **V26.11.20** | **Finale Version** | Sicherungen verwalten, Bibliotheken samt KI-Regeln, Temperatur 0 und „gleiches Modell überspringen“, antwortendes Modell im Protokoll, Angleichung von Einzahl/Mehrzahl und Schreibweise, Einstellungen sichern, neue Anleitung. |
| **V26.11.21** | **Sicherheit & Bedienung** | Zeitlimit für ExifTool, Sicherung bleibt nach Schreibfehlern, konsistentes Zurücknehmen; Links zu Doku und Update-Prüfung, „Dateinamen bereinigen“, Markieren per Klick, älteste/neueste Sicherung wählen, Zeilenumbruch, Anpassung an die Windows-Skalierung. |
| **V26.11.22** | **Wartung** | Vier Randfälle der Datenintegrität behoben (Journal beim Zurücknehmen, Langpfade, fehlendes Foto, Rückgängig beim Umbenennen), Personen ohne Gesichtsrahmen nie als Schlagwort, kein Tag-Verlust beim Weglassen allgemeiner Begriffe, Doppelstart-Schutz verpflichtend, feste Paketversionen für den Bau. |
| **V26.11.23** | **Oberfläche & Problemfotos** | Reiter nach Arbeitsablauf, Statuszeile, Trenner und Einklappen beim Lauf, Zusammenfassung, Herunterfahren am Laufende; Problemfotos ohne KI überspringen, Unschärfe melden, Liste „Bitte ansehen“; Ordnername als Hinweis an die KI, höchstens 2 Hauptkategorien mit Nachfrage; Berichte mit „_“ vorne, alte Berichte aufräumen; Tausenderpunkt; Kern in Module aufgeteilt. |
| **V26.11.24** | **Gesichter & Schlagwörter** | Gesichtserkennung mit Lernen aus digiKam, Fenster „Gesichter“ und Schreiben wie digiKam; Fenster „Problemfotos“; Ordner-Angaben (feste Tags und Ort je Ordner); Rechtschreibprüfung, Grundformen, eigene Synonyme auch für vorhandene Tags, größere Bibliotheken; Videos verschieben; Programmsymbol und Desktop-Verknüpfung; eindeutige Ortsanzeige je Foto. |
| **V26.11.28** | **Fotiqueta** | Neuer Name und neue Oberfläche mit Seitenleiste; Tag-Editor; KI-Server wählbar (LM Studio, Ollama, ohne KI); Schutzliste; „Ordner bereinigen“ in drei Schritten bis `JJJJ\MM`; Sicherung immer an; Umzug mit einer Datei; Anleitung in Teilen mit Hilfe zu jeder Seite. |
| **V26.11.29** | **Haustiere & Prüfung** | Haustiere wiedererkennen (Seite und Fenster „Tiere zuordnen“); Ergebnisse von zwei Code-Prüfungen und einer externen Prüfung; Anleitung mit eigener Einleitung, Fotiqueta als eigenständiges Programm beschrieben. |
| **V26.11.30** | **Nacharbeiten** | Fenster „Nacharbeiten“ für Konfliktkopien und Serienbilder mit Vergleich und Empfehlung; Konfliktkopien von Nextcloud, Dropbox, Syncthing; neue Vorgaben nach Updates; einheitliche Optik; Texte in Sprachdateien. |
| **V26.12.01** | **Drei Sprachen** | Oberfläche, Anleitung und README auf Deutsch, Englisch und Spanisch; Sprache der Tags mit KI-Anfrage, Listen und Bibliotheken je Sprache; rund 600 Marken je Sprache; Wörter trennen, Unterstrich → Leerzeichen; Absicherungen aus drei externen Prüfungen; Problemfotos → Tag-Editor. |
| **V26.12.06** | **Ordnerstruktur & Robustheit** | „Ordnerstruktur bauen“ in drei Tiefen (Jahr, Monat, Tag) und später umbaubar; KI-Prüfung vor dem Start; „Datei öffnen“/„In Bibliothek übernehmen“ an den eigenen Listen; erneute Versuche bei kurz gesperrten Dateien (OneDrive); Befunde aus mehreren Code- und Sicherheitsprüfungen. |

## Qualitätssicherung

65 Testdateien mit 7.298 Einzelprüfungen – **alle bestanden, keine Fehlschläge**. Sie laufen ohne KI-Server, isoliert
mit eigenem TEMP- und APPDATA-Ordner, und verändern keine echten Fotos. Die Integrationstests schreiben mit dem echten
ExifTool in eigene Testbilder (JPEG, PNG, WebP). Alle Tests stehen auch in einer Datei (`Fotiqueta_Tests_komplett.py`).

```
python tests\alle_tests.py
```

Ergebnis der Freigabe V26.12.06: **7.298 bestanden, 0 fehlgeschlagen** (V26.12.01: 6.640). Neu sind vor allem die
Prüfungen der drei Ordnertiefen samt Umbau und Rückgängig, der KI-Prüfung vor dem Start, der Knöpfe an den eigenen
Listen, der erneuten Versuche bei gesperrten Dateien und der Befunde aus mehreren Code- und Sicherheitsprüfungen.

## Lizenz und Weitergabe

- Fotiqueta steht unter der **MIT-Lizenz** (`LICENSE`) – frei nutzbar, veränderbar und weitergebbar, ohne
  Gewährleistung.
- Die Lizenzen aller mitgelieferten Fremdbausteine stehen in `THIRD_PARTY_LICENSES.txt`. Die Modelle im Ordner
  `modelle` bringen ihre Lizenztexte mit (Gesichter: YuNet – MIT, SFace – Apache 2.0; Haustiere: NanoDet-Plus und
  DINOv2 small – beide Apache 2.0).
- Gegenüber OpenStreetMap meldet sich Fotiqueta mit einer eindeutigen Programmkennung („Fotiqueta/<Version>“, z. B.
  „Fotiqueta/26.12.06“) und hält höchstens eine Anfrage pro Sekunde ein. Ortsdaten © OpenStreetMap-Mitwirkende.

## Bekannte Einschränkungen

- Die KI kann sich irren und liefert auch bei Temperatur 0 nicht immer dieselben Tags. Probelauf,
  Vergleichsmodus und CSV-Bericht helfen beim Prüfen.
- Die Unschärfe-Grenze hängt von Kamera und Motiv ab; gewollte Unschärfe (Nebel, Nacht, Hintergrund) kann als
  „möglicherweise unscharf“ gemeldet werden. Solche Fotos werden trotzdem getaggt.
- Dateien mit falscher Endung (z. B. eine PNG-Datei als `.jpg`) kann ExifTool nicht beschreiben.
- Eigene Tags werden nur umgeschrieben, wenn Sie es einschalten (eigene Synonyme auch für vorhandene Tags,
  unerwünschte Wörter auch aus vorhandenen Tags) – sonst uneinheitliche Schreibweisen am besten im Tag-Editor mit
  „Ersetzen …“ vereinheitlichen.
- Gesichtserkennung: Babys und Kleinkinder werden leicht verwechselt; gedrehte oder sehr kleine Gesichter (unter 80
  Pixel Breite) und unscharfe werden ausgeblendet (einstellbar). Vorschläge immer kurz prüfen.
- Haustiere: Größtes Risiko sind fremde Tiere derselben Rasse und Farbe – Vorschläge kurz ansehen. Ein kleines zweites
  Tier, das fast ganz auf oder vor einem großen liegt, wird nicht gefunden (damit derselbe Hund nicht doppelt zählt).
- Die KI-Beschreibung kann kleine Grammatikfehler enthalten („an einem Waage“) – die Tags sind davon nicht betroffen.
- Fotoverwaltungen wie digiKam zeigen neue Tags und Namen erst, nachdem sie die Metadaten aus den Dateien neu
  eingelesen haben.
- Die Ortsauflösung sendet GPS-Koordinaten an OpenStreetMap. Wer das nicht möchte, schaltet sie ab.
- Konfliktkopien von OneDrive (Name des Computers angehängt, z. B. `Foto-PC.jpg`) sind nicht sicher von normalen Namen
  zu unterscheiden und werden deshalb nicht als Konfliktkopie erkannt.
- Die Anleitung ist im Deutschen das Original; die Release-Notes gibt es nur auf Deutsch. CSV-Berichte behalten
  deutsche Spaltennamen und Werte (in jeder Programmsprache).
- Die Rechtschreibprüfung für englische oder spanische Tags braucht die Sprache in Windows (Windows-Einstellungen ›
  Zeit und Sprache › Sprache hinzufügen); sonst wird ohne Prüfung getaggt.
- Wechselt man die Sprache der Tags, bleiben die vorhandenen Tags in der bisherigen Sprache („Oberösterreich“ neben
  „Upper Austria“) – bei Bedarf im Tag-Editor angleichen. Auf Spanisch nennt die KI öfter nur ein bis zwei Tags.
- Unterstützte Formate: JPG, PNG und WebP (WebP ohne IPTC).
