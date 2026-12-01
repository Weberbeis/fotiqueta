# Fotiqueta – digiKam & other photo programs

*Part 13 of the manual · Version: V26.12.01 · back to the [overview](00_Uebersicht.md)*

## Fotiqueta and your photo manager

Fotiqueta needs no other photo program: tags, descriptions, places and names are **in the photos themselves**, in the
standard fields XMP and IPTC. Every photo manager that reads these fields – e.g. **digiKam**, **Lightroom**, Windows
search and many picture viewers – shows them, and they are kept when copying. If you already work with a photo manager,
you can keep using it; the following notes apply to all of them, using digiKam as the example.

> **Never run them at the same time.** Photo managers often also use the graphics card (digiKam e.g. for its face
> recognition) and write into the files themselves. Close it before a run, open it again afterwards.

- **Re-read after every writing:** most photo managers keep the tags in their own database. In digiKam choose *Reread
  metadata from files* for the processed folders (in Lightroom “Read Metadata from File”) – after a run, after the tag
  editor, after “Assign faces” or “Assign animals” and after an undo. Otherwise the program shows its old state and may
  even write it back later.
- **Faces:** Fotiqueta **learns from faces that are already named** – whether they were named in digiKam or with
  Fotiqueta ([Faces & pets](05_Gesichter.md)) – and writes confirmed names in the usual standard (face region MWG and
  Microsoft, person tag under “Personen/…”), which digiKam, Lightroom & co. read. Advantage: when assigning you see the
  **whole photo** with all faces, and the same models and filters always find the same faces – you know when you are
  done. Names of people never become ordinary keywords, and Fotiqueta does not touch them without your confirmation.
- **Pets:** confirmed pet names are stored as a tag under **“Haustiere”** (e.g. “Haustiere/Bello”), separate from the
  people and without a frame. Deliberately not under “Tiere” (animals) – many collections keep the animal species there
  (“Tiere/Hund”).
- **Tag hierarchy:** hierarchical tags (“Animals/dog”) are stored in two fields: the **TagsList**, which digiKam reads
  first, and the Lightroom field **HierarchicalSubject**. Fotiqueta keeps both consistent; new tags go into the existing
  hierarchy ([Tag editor](06_Tag_Editor.md), [Writing metadata](08_Metadaten_schreiben.md)). If a photo has no TagsList
  yet, writing names of people or pets creates it with all existing keywords – otherwise digiKam would only see the new
  name.
- **Finding AI tags:** they are under the parent tag “KI-Tags” (adjustable) – only for photos that already have a
  TagsList. With “Use existing digiKam hierarchy” they go into your branches instead (“Animals/dog”).
- **Getting rid of AI tags:** delete the parent tag “KI-Tags” in digiKam and let it write the metadata – or undo a whole
  run under “Backups”.
- **Consistent spelling:** merge inconsistent own tags (e.g. “HOMAG” and “Homag”) in the tag editor with “Replace …” –
  or enter an own synonym and switch on “Apply own synonyms to existing tags too”
  ([Keywords and libraries](09_Schlagwoerter.md)). Otherwise Fotiqueta never rewrites your own tags.
- **Renaming:** photo managers usually see renamed files as new pictures – tags and descriptions come from the files
  themselves.

---
