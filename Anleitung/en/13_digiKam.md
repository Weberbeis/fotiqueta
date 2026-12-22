# Fotiqueta – Your photo manager

*Part 13 of the manual · back to the [overview](00_Uebersicht.md)*

## Fotiqueta does not need another program

Tags, descriptions, places and names are stored **in the photos themselves**, in the standard XMP and IPTC fields.
They are kept when copying and moving, and they are visible wherever these fields are read – in Windows search, in
many image viewers and in photo managers such as digiKam or Lightroom. Faces, pets, the tag editor, problem photos,
clean up folders and backups work without any photo manager.

If you already work with a photo manager, you can keep using it. The following notes apply to all of them.

## What applies to every photo manager

> **Never run both at the same time.** Photo managers often use the graphics card as well (e.g. for their own face
> recognition) and write to the files themselves. Close it before a run and open it again afterwards.

- **Re-read after every write:** Most photo managers keep the tags in their own database. After a run, after the tag
  editor, after “Assign faces” or “Assign animals” and after an undo, **re-read the metadata from the files** for the
  folders concerned. Otherwise the program shows its old state and may even write it back later.
- **Faces:** Fotiqueta **learns from faces that are already named** – no matter which program named them
  ([Faces & pets](05_Gesichter.md)) – and writes confirmed names in the usual standard (face region MWG and Microsoft,
  person tag under “Personen/…”). Advantage: while assigning you see the **whole photo** with all faces, and the same
  models and filters always find the same faces – you know when you are done. Names of people never become ordinary
  keywords, and Fotiqueta does not touch them without your confirmation.
- **Pets:** Confirmed pet names are stored as a tag under **“Haustiere”** (e.g. “Haustiere/Cora”), separate from the
  people and without a region. Deliberately not under “Tiere” – in many collections that branch holds the animal
  species (“Tiere/Hund”).
- **Tag hierarchy:** Hierarchical tags (“Tiere/Hund”) are stored in two fields: the **TagsList** and the
  **HierarchicalSubject** field. Fotiqueta keeps both consistent; new tags go into the existing hierarchy
  ([Tag editor](06_Tag_Editor.md), [Writing metadata](08_Metadaten_schreiben.md)). AI tags appear there under the
  parent tag “KI-Tags” (adjustable) – with “Use existing tag hierarchy” they go into your own branches instead
  (“Tiere/Hund”).
- **Getting rid of AI tags:** undo a whole run under “Backups” – or delete the parent tag “KI-Tags” in the photo
  manager and let it write the metadata to the files.
- **Consistent spelling:** Merge inconsistent own tags (e.g. “HOMAG” and “Homag”) in the tag editor with
  “Replace …” – or add an own synonym and switch on “Apply own synonyms to existing tags too”
  ([Keywords and libraries](09_Schlagwoerter.md)). Otherwise Fotiqueta never rewrites your own tags.
- **Renaming:** Photo managers usually see renamed files as new pictures – tags and descriptions come from the files
  themselves.
- **Albums:** Fotiqueta albums are tags under the branch “Album” in the file. No photo manager shows them in its own
  album list, but every one that reads keywords finds them in the tag tree; Apple Photos and Lightroom turn them into a
  self-updating album with a keyword condition ([Albums](17_Alben.md)).

## Notes on individual programs

- **digiKam:** Re-read with *Reread metadata from files* (for the folders concerned). digiKam reads the hierarchy
  from the **TagsList** first. If a photo has none yet, writing names of people or pets creates it with all existing
  keywords – otherwise digiKam would only see the new name. digiKam's face recognition uses the graphics card: do not
  use it alongside a run.
- **Lightroom:** Re-read with “Read Metadata from File”. Lightroom reads the hierarchy from **HierarchicalSubject**.
- **Nextcloud:** Turning the album tags into real Nextcloud albums is the job of the separate program
  [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums); see [Albums](17_Alben.md).
- **Windows Explorer and Photos app:** see the next section – no re-reading needed.

## Viewing descriptions and tags in Windows

You do not need an additional program:

| Where | What you see |
|---|---|
| **Photos app** – open a photo, click **ⓘ** (info) at the bottom | The **description** right below the file name, plus date taken and camera data |
| **Explorer** – right-click the photo › **Properties** › **Details** | The tags under **Tags**, the description under **Title** (if the photo has no title of its own) |
| **Explorer** – search box at the top right in the photo folder | Photos with a tag, place, pet, album **or a word from the description**: simply type the word, e.g. “harbour” |

- **Tags and description in the file list:** in Explorer choose **View › Details**, then right-click a column heading and show the
  columns **Title** (description) and **Tags**.
- **Do not click** “Remove Properties and Personal Information” in the properties of a photo. It can delete tags, description and
  place from the photo.
- Photos that are only in the cloud (“online only”) cannot be found by their tags – not with any program. Set the photo
  folder to “Always keep on this device” in the sync program.
- Use both only for **viewing**. Change descriptions and tags in the [tag editor](06_Tag_Editor.md) – it writes all fields
  consistently and makes a backup first.

## Searching with other programs

Fotiqueta writes tags and descriptions into the usual fields of the photos. That is why other programs find them too –
tested with the sample photos (tag, word only in the description, place, pet, album: all photos found each time):

| Program | How to search |
|---|---|
| **Windows Explorer** | Type the word in the search box at the top right – also finds the description (and Fotiqueta’s reports that contain the word). |
| **Everything** (1.5) | `"C:\path\to\photo folder\" tags:harbour` for tags, place, pet and album; `title:harbour` for the description. Put the folder path first, otherwise Everything reads the properties of every file on the computer. |
| **XnView MP** | **Tools › Search**, “Search in subfolders” on, condition **IPTC-IIM › Keywords**; for the description **IPTC-IIM › Caption** with the comparison **contains** (otherwise the whole description must match). The “Quick search” box only filters file names. |
| **Total Commander** | **Commands › Search** (Alt+F7): search for `*.jpg`, **Find text** with the word, tick **UTF8**. Finds tags and description inside the photos, but reads every file for it (slower); use “Whole words only” if needed. |
| **Directory Opus** | Ctrl+F, **Advanced mode**, condition **Tags**; for the description **Image › Image description** with `*harbour*`. The condition “Description” on its own is Opus’s own file comment and finds nothing. |
| **digiKam** | Left sidebar **Search** (magnifier), type the word – searches tags and description at the same time. |

---
