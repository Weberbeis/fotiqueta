# Fotiqueta – Your photo manager

*Part 13 of the manual · Version: V26.12.08 · back to the [overview](00_Uebersicht.md)*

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
- **Pets:** Confirmed pet names are stored as a tag under **“Haustiere”** (e.g. “Haustiere/Bello”), separate from the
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

## Notes on individual programs

- **digiKam:** Re-read with *Reread metadata from files* (for the folders concerned). digiKam reads the hierarchy
  from the **TagsList** first. If a photo has none yet, writing names of people or pets creates it with all existing
  keywords – otherwise digiKam would only see the new name. digiKam's face recognition uses the graphics card: do not
  use it alongside a run.
- **Lightroom:** Re-read with “Read Metadata from File”. Lightroom reads the hierarchy from **HierarchicalSubject**.
- **Windows Explorer:** Shows the keywords in the file properties and finds them in the search – no re-reading
  needed.

---
