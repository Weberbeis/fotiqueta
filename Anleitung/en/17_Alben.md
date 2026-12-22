# Fotiqueta – Albums

*Part 17 of the manual · back to the [overview](00_Uebersicht.md)*

## Albums that last

In most photo managers an album is an entry in the program's database. If you switch programs, all the sorting work is
lost. In Fotiqueta an **album is a tag in the file itself**: every photo of the album gets the tag **“Album/name”**
(e.g. “Album/City trips”). It is stored in the usual tag fields (keywords, tag hierarchy of digiKam and Lightroom) and
survives copying, moving and switching to another photo manager.

- **A photo can be in many albums** and stays where it is – nothing is copied or moved.
- **Sub-albums:** “Venezuela/2019” becomes **“Venezuela › Venezuela 2019”** – the name of the level above is added at
  the front so that the keyword “Venezuela 2019” is unique on its own. At most three levels. A photo in a sub-album also
  belongs to the album above it (when showing, counting and exporting).
- **Albums are protected** like names of people and pets: no AI run, no “Replace all tags” and no rule for unwanted
  words or synonyms takes them out. They do not go to the AI as content, and a photo that only has an album still
  counts as “without tags”.
- The name of the branch follows the tag language (“Album”, de “Album”, es “Álbum”); Fotiqueta recognises all three.

## Page “Albums”

The page **Albums** in the sidebar (group FOLLOW-UP) shows the way to both ways of assigning albums. The label in the
sidebar shows the number of different albums from the folder details – or a yellow **!** as long as a change is not yet
in all photos.

| Area | Content |
|---|---|
| **Albums that last** | A short explanation of what an album is in Fotiqueta. **Sort photos into albums …** opens the tag editor for the picture folder; as soon as you select photos there, the window “Albums” opens by itself. **Open table of contents ↗** shows in the browser which photos are in which album. |
| **Albums for whole folders** | The folders whose folder details contain an album, with their albums as chips; albums taken out are shown struck through in red until they are out of the photos. As long as something is open, “Not yet in all photos …” appears above in yellow. **Set albums for whole folders …** opens the window “Folder details”. |

## Single photos: the window “Albums” in the tag editor

In the tag editor the button **Albums …** (next to “Photos with this tag”) opens the small window **Albums**. Without
selected photos it says what to do first: select photos in the middle (Ctrl+A: all).

| Element | Effect |
|---|---|
| ✎ **Album:** | Choose an existing album from the list or type a new name. The list contains the albums of the photos read and the albums from the folder details that are not yet in any photo shown (note “folder details, not yet in any of the photos shown”). Below it: how many photos are in the album and how many are selected. |
| **Add selected** | The selected photos go into this album (marked for writing). Only usable as long as a selected photo is not yet in the album. |
| **Take out selected** | Takes the selected photos out of the album – including its sub-albums. The photos themselves stay. |
| **Show album photos** | Shows and selects only the photos of this album (Esc shows all again). |
| **Export album …** | Copies the photos of the album into a folder of their own – e.g. for a photo book or to pass on. |
| **Rename …** | Gives the album (with its sub-albums) a new name – see below. |

In the tag editor the albums of the selected photos appear as separate chips **“Album: name”** among the tags of the
selection; **×** takes the selected photos out, a double-click shows the photos of the album. Like every change in the
tag editor this is only marked at first – it is written with **Write to selected photos**, always with a backup.
Setting an album does not count as a tag change: earlier AI tags stay AI tags.

**Export album:** Fotiqueta asks for the target every time (the download folder is suggested) and copies the photos to
`<target>\<album>` – with file date and sidecar files (XMP). Nothing is overwritten: a file with the same content
counts as already there, otherwise the copy gets “_2”. If the target is inside the picture folder, the confirmation warns in red
(the photos would then be in the archive twice). What is exported is what is in the files – only changes not yet
written are left out. The originals stay where they are; the export can be deleted and created again at any time.

**Rename album:** a small window asks for the new name (“Next” is grey while the name is empty or unchanged). The
confirmation says how many photos read get the new name and which folder details are changed too. The photos are then
written right away (with a backup, undo under “Backups”). Sub-albums follow (“Venezuela › Venezuela 2019” becomes
“South America › South America 2019”). Photos outside the ones read keep the old name for now – the next run over the
folder takes it out there and sets the new one.

## Whole folders: albums in the folder details

For a folder and all its subfolders you set albums in the window **Folder details** (field **✎ Albums**). Unlike fixed
tags and place, **albums add up over the levels**: if “2024” has the album “Italy 2024” and “2024\Venice” the album
“Venice”, the photos in Venice are in both albums. Inherited albums appear in the subfolder's field in white with a blue
border (“applies here too, change it only there”).

- **They get into the photos** with **Write into photos …** in the window “Folder details” (right away) or in the
  **next run** – also into photos the run otherwise skips (then without AI, only the missing details).
- **Taking out:** an album removed from the folder details stays struck through in red until it is out of the photos.
  When saving, the window asks: **Remove from the photos now …** or **In the next run**.
- **Renaming:** double-click on the album in the field.

More about the window: [Edit tags and folder details](06_Tag_Editor.md).

## Albums in other programs

No program shows Fotiqueta albums in its own “Albums” list – that list only contains the albums from the program's
database or the folders. But every program that reads keywords finds the branch **“Album”**:

| Program | How the albums appear |
|---|---|
| **digiKam** | In the tag tree under “Album › City trips”; a click shows all photos of the album across all folders. |
| **Lightroom Classic** | As a keyword hierarchy; a **smart collection** with the keyword as condition keeps an album up to date. |
| **Apple Photos** | With **File › New Smart Album** and the condition “Keyword is …” an album fills itself (the album name is also a plain keyword in the photo). |
| **Immich**, **Synology Photos** and others | Among the tags (Immich with hierarchy from the TagsList). |
| **Nextcloud** | Nextcloud albums do not read the tags. For this there is the separate program [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums), see below. |
| **Windows Explorer** | The album names appear among the tags and can be searched. |

A smart album or smart collection is set up once per album. The assignment itself always stays in the photos – after
switching programs you only set up these collections again.

### Nextcloud: Fotiqueta Albums

[Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums) is a **separate program** for Windows. It is not included with
Fotiqueta, and Fotiqueta does not need it. It matches the album tags with the albums in Nextcloud:

- **Photos → Nextcloud:** the album tags become albums in Nextcloud. The photos are only linked there, not copied.
- **Nextcloud → photos:** albums you created in Nextcloud are written into the photos as album tags – with a backup first.

**Sync with cloud …** (in the window **Albums**) opens Fotiqueta Albums directly with the tag editor’s folder. There
you choose “Photos → Cloud”, “Cloud → Photos” or “Google → Photos”. Fotiqueta hands over only the folder: sign-in and
services are managed by Fotiqueta Albums alone, Fotiqueta never receives any credentials. If there are pending changes
not yet written, Fotiqueta asks first (“Write now …”), because Fotiqueta Albums reads the albums from the photos. If
Fotiqueta Albums is not installed, **Install …** leads to the project page. The other way round, “Open in Fotiqueta” in
Fotiqueta Albums opens the tag editor with the folder. If both programs write at the same time, one waits for the other.

For this the photos must be in the folder that the Nextcloud client synchronises. Renaming an album in Fotiqueta does not change
Nextcloud. The program is not affiliated with Nextcloud GmbH. Its status and download are on the project page.

## Table of contents: which photos are in which album

The **table of contents** (`Fotiqueta_Inhaltsverzeichnis.html` in the picture folder) lists every album with its photos
under **“Photos per album”** (expandable, sub-albums counted with the album above). It is created at the end of every
run and in the tag editor with **Table of contents …**; you open it with one click on **Contents** in the action bar of
“Tag photos” or on the page “Albums” ([Tag photos](04_Fotos_taggen.md), “Run overview and table of contents”).
