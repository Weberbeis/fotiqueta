# Fotiqueta – Alben

*Teil 17 der Anleitung · zurück zur [Übersicht](00_Uebersicht.md)*

## Alben, die bleiben

In den meisten Fotoverwaltungen ist ein Album ein Eintrag in der Datenbank des Programms. Wechselt man das Programm,
ist die ganze Sortierarbeit weg. In Fotiqueta ist ein **Album ein Tag in der Datei selbst**: Jedes Foto des Albums
bekommt den Tag **„Album/Name“** (z. B. „Album/Städtereisen“). Er steht in den üblichen Tag-Feldern (Schlagwörter,
Tag-Hierarchie von digiKam und Lightroom) und bleibt beim Kopieren, Verschieben und beim Wechsel der Fotoverwaltung
erhalten.

- **Ein Foto kann in vielen Alben sein** und bleibt dabei an seinem Ort – nichts wird kopiert oder verschoben.
- **Unteralben:** „Venezuela/2019“ wird zu **„Venezuela › Venezuela 2019“** – der Name der Ebene darüber kommt vorne
  dazu, damit auch das Schlagwort „Venezuela 2019“ allein eindeutig ist. Höchstens drei Ebenen. Ein Foto im
  Unteralbum gehört auch zum übergeordneten Album (beim Zeigen, Zählen und Exportieren).
- **Alben sind geschützt** wie Personen- und Tiernamen: Kein KI-Lauf, kein „Alle Tags ersetzen“ und keine Regel für
  unerwünschte Wörter oder Synonyme nimmt sie heraus. Sie gehen nicht als Inhalt an die KI, und ein Foto, das nur ein
  Album hat, gilt weiter als „ohne Tags“.
- Der Name des Zweigs folgt der Sprache der Tags („Album“, en „Album“, es „Álbum“); Fotiqueta erkennt alle drei.

## Seite „Alben“

Die Seite **Alben** in der Seitenleiste (Gruppe NACHARBEIT) zeigt den Weg zu beiden Arten, Alben zu vergeben. Das
Schild in der Seitenleiste nennt die Zahl der verschiedenen Alben aus den Ordner-Angaben – oder zeigt ein gelbes **!**,
solange eine Änderung noch nicht in allen Fotos steht.

| Bereich | Inhalt |
|---|---|
| **Alben, die bleiben** | Kurz erklärt, was ein Album in Fotiqueta ist. **Fotos in Alben einordnen …** öffnet den Tag-Editor für den Bilderordner; markieren Sie dort Fotos, öffnet sich das Fenster „Alben“ von selbst. **Inhaltsverzeichnis öffnen ↗** zeigt im Browser, welche Fotos in welchem Album sind. |
| **Alben für ganze Ordner** | Die Ordner, deren Ordner-Angaben ein Album enthalten, mit ihren Alben als Chips; herausgenommene Alben stehen rot durchgestrichen dabei, bis sie aus den Fotos sind. Solange etwas offen ist, steht darüber gelb „Noch nicht in allen Fotos …“. **Alben für ganze Ordner festlegen …** öffnet das Fenster „Ordner-Angaben“. |

## Einzelne Fotos: das Fenster „Alben“ im Tag-Editor

Im Tag-Editor öffnet der Knopf **Alben …** (neben „Fotos mit diesem Tag“) das kleine Fenster **Alben**. Ohne
markierte Fotos sagt es, was zuerst zu tun ist: in der Mitte Fotos markieren (Strg+A: alle).

| Element | Wirkung |
|---|---|
| ✎ **Album:** | Vorhandenes Album aus der Liste wählen oder einen neuen Namen eingeben. Die Liste enthält die Alben der eingelesenen Fotos und die Alben aus den Ordner-Angaben, die noch in keinem angezeigten Foto stehen (Zusatz „Ordner-Angabe, noch in keinem der angezeigten Fotos“). Darunter steht, wie viele Fotos im Album sind und wie viele markiert sind. |
| **Markierte hinzufügen** | Die markierten Fotos kommen in dieses Album (vorgemerkt). Nur bedienbar, solange ein markiertes Foto noch nicht im Album ist. |
| **Markierte herausnehmen** | Nimmt die markierten Fotos aus dem Album – samt seinen Unteralben. Die Fotos selbst bleiben. |
| **Fotos des Albums zeigen** | Zeigt und markiert nur die Fotos dieses Albums (Esc zeigt wieder alle). |
| **Album exportieren …** | Kopiert die Fotos des Albums in einen eigenen Ordner – z. B. für ein Fotobuch oder zum Weitergeben. |
| **Umbenennen …** | Gibt dem Album (samt Unteralben) einen neuen Namen – siehe unten. |

Im Tag-Editor stehen die Alben der markierten Fotos als eigene Chips **„Album: Name“** bei den Tags der Auswahl; **×** nimmt die
markierten Fotos heraus, ein Doppelklick zeigt die Fotos des Albums. Wie jede Änderung im Tag-Editor ist das zunächst
nur vorgemerkt – geschrieben wird mit **In ausgewählte Fotos schreiben**, immer mit Sicherung. Ein Album zu setzen
zählt nicht als Tag-Änderung: frühere KI-Tags bleiben KI-Tags.

**Album exportieren:** Fotiqueta fragt jedes Mal nach dem Ziel (vorgeschlagen ist der Download-Ordner) und kopiert
die Fotos nach `<Ziel>\<Album>` – mit Dateidatum und Begleitdateien (XMP). Nichts wird überschrieben: eine Datei
mit gleichem Inhalt gilt als schon vorhanden, sonst bekommt die Kopie „_2“. Liegt das Ziel im Bilderordner, warnt die
Rückfrage rot (die Fotos lägen dann doppelt im Archiv). Exportiert wird, was in den Dateien steht – nur Vorgemerktes
kommt nicht mit. Die Originale bleiben, wo sie sind; der Export lässt sich jederzeit löschen und neu erzeugen.

**Album umbenennen:** Ein kleines Fenster fragt nach dem neuen Namen („Weiter“ ist grau, solange der Name leer oder
unverändert ist). Die Rückfrage nennt, wie viele eingelesene Fotos den neuen Namen bekommen und welche Ordner-Angaben
mit geändert werden. Danach werden die Fotos gleich geschrieben (mit Sicherung, rückgängig unter „Sicherungen“).
Unteralben ziehen mit („Venezuela › Venezuela 2019“ wird zu „Südamerika › Südamerika 2019“). Fotos außerhalb der
eingelesenen behalten den alten Namen zunächst – der nächste Lauf über den Ordner nimmt ihn dort heraus und setzt den
neuen.

## Ganze Ordner: Alben in den Ordner-Angaben

Für einen Ordner und alle Unterordner legen Sie Alben im Fenster **Ordner-Angaben** fest (Feld **✎ Alben**). Anders
als feste Tags und Ort **addieren sich Alben über die Ebenen**: Hat „2024“ das Album „Italien 2024“ und „2024\Venedig“
das Album „Venedig“, sind die Fotos in Venedig in beiden Alben. Geerbte Alben stehen im Feld des Unterordners weiß mit
blauem Rand („gilt auch hier, ändern nur dort“).

- **In die Fotos kommen sie** mit **In die Fotos schreiben …** im Fenster „Ordner-Angaben“ (sofort) oder beim
  **nächsten Lauf** – auch in Fotos, die der Lauf sonst überspringt (dann ohne KI, nur die fehlenden Angaben).
- **Herausnehmen:** Ein aus den Ordner-Angaben entferntes Album bleibt rot durchgestrichen stehen, bis es aus den
  Fotos genommen ist. Beim Speichern fragt das Fenster: **Jetzt aus den Fotos nehmen …** oder **Beim nächsten Lauf**.
- **Umbenennen:** Doppelklick auf das Album im Feld.

Mehr zum Fenster: [Tags bearbeiten und Ordner-Angaben](06_Tag_Editor.md).

## Alben in anderen Programmen

Kein Programm zeigt Fotiqueta-Alben in seiner eigenen Liste „Alben“ – dort stehen nur die Alben aus der Datenbank des
Programms bzw. die Ordner. Jedes Programm, das Schlagwörter liest, findet aber den Zweig **„Album“**:

| Programm | So erscheinen die Alben |
|---|---|
| **digiKam** | Im Tag-Baum unter „Album › Städtereisen“; ein Klick zeigt alle Fotos des Albums über alle Ordner hinweg. |
| **Lightroom Classic** | Als Stichwort-Hierarchie; eine **Smart-Sammlung** mit dem Stichwort als Bedingung hält ein Album aktuell. |
| **Apple Fotos** | Über **Ablage › Neues intelligentes Album** mit der Bedingung „Schlagwort ist …“ füllt sich ein Album von selbst (der Album-Name steht auch als einfaches Schlagwort im Foto). |
| **Immich**, **Synology Photos** und andere | Unter den Tags (Immich mit Hierarchie aus der TagsList). |
| **Nextcloud** | Die Nextcloud-Alben lesen die Tags nicht. Dafür gibt es das eigenständige Programm [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums), siehe unten. |
| **Windows-Explorer** | Die Album-Namen stehen bei den Markierungen und lassen sich suchen. |

Ein intelligentes Album bzw. eine Smart-Sammlung legt man einmal je Album an. Die Zuordnung selbst bleibt immer in den
Fotos – nach einem Programmwechsel legt man höchstens diese Sammlungen neu an.

### Nextcloud: Fotiqueta Albums

[Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums) ist ein **eigenständiges Programm** für Windows. Es gehört nicht zum
Lieferumfang von Fotiqueta, und Fotiqueta braucht es nicht. Es gleicht die Album-Tags mit den Alben in Nextcloud ab:

- **Fotos → Nextcloud:** Aus den Album-Tags entstehen Alben in Nextcloud. Die Fotos werden dort nur verknüpft, nicht kopiert.
- **Nextcloud → Fotos:** Alben, die Sie in Nextcloud angelegt haben, kommen als Album-Tag in die Fotos – vorher gesichert.

**Mit Cloud abgleichen …** (im Fenster **Alben**) öffnet Fotiqueta Albums direkt mit dem Ordner des Tag-Editors. Dort
wählen Sie „Fotos → Cloud“, „Cloud → Fotos“ oder „Google → Fotos“. Fotiqueta übergibt nur den Ordner: Anmeldung und
Dienste verwaltet allein Fotiqueta Albums, Fotiqueta bekommt nie Zugangsdaten. Gibt es noch vorgemerkte, nicht
geschriebene Änderungen, fragt Fotiqueta zuerst nach („Jetzt schreiben …“), denn Fotiqueta Albums liest die Alben aus
den Fotos. Ist Fotiqueta Albums nicht installiert, führt **Installieren …** zur Projektseite. Umgekehrt öffnet
„In Fotiqueta öffnen“ in Fotiqueta Albums den Tag-Editor mit dem Ordner. Schreiben beide Programme gleichzeitig, wartet
eines auf das andere.

Die Fotos müssen dafür im Ordner liegen, den der Nextcloud-Client synchronisiert. Benennen Sie ein Album in Fotiqueta um, ändert
das Nextcloud nicht. Das Programm ist nicht mit der Nextcloud GmbH verbunden. Stand und Download stehen auf der Projektseite.

## Inhaltsverzeichnis: welche Fotos in welchem Album sind

Das **Inhaltsverzeichnis** (`Fotiqueta_Inhaltsverzeichnis.html` im Bilderordner) listet unter **„Fotos je Album“**
jedes Album mit seinen Fotos (aufklappbar, Unteralben beim Oberalbum mitgezählt). Es entsteht am Ende jedes Laufs und
im Tag-Editor mit **Inhaltsverzeichnis …**; öffnen lässt es sich mit einem Klick auf **Inhalt** in der Aktionsleiste
von „Fotos taggen“ oder auf der Seite „Alben“ ([Fotos taggen](04_Fotos_taggen.md), „Lauf-Übersicht und
Inhaltsverzeichnis“).
