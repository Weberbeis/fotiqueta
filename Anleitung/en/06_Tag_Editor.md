# Fotiqueta – Tag editor

*Part 06 of the manual · Version: V26.12.08 · back to the [overview](00_Uebersicht.md)*

## Page “Tag editor” and window “Tag editor”

With the tag editor you edit the tags of **many photos at once** by hand: replace a wrong tag in all photos of a folder,
add a missing one, correct the place. It is the quick complement to the AI: what the AI cannot know (occasion, animal
species, place without GPS), you set here – or you improve afterwards what it recognised wrongly.

**Typical case:** 81 photos “tree felling”, the AI wrote “tree felling” everywhere, but it was a lime tree; on 5 photos
the inaccurate phone GPS gave a neighbouring village. In the tag editor: select all photos, replace “tree felling” →
“lime tree felling”, select the 5 photos, choose the place from the list, write – one minute instead of 86 single
changes.

The page **“Tag editor”** in the sidebar (under “Workflow”) explains the procedure in three steps and opens the window
for the **picture folder** at the top with **Open tag editor**. Below it is the button **Fixed tags & place …** (see
below).

## Layout of the window

| Area | Contents |
|---|---|
| Header | The full path of the folder (“where am I?”), **Show in Explorer**, **Open another folder …**, **Close**. |
| Folders (left) | The folder tree below the chosen folder. Folders with fixed tags & place carry a “●”. Below it **Fixed tags & place per folder**. |
| Photos (middle, the largest part) | All photos of the folder as tiles, optionally **with subfolders**. Size **Small / Medium / Large** (remembered). Photos with changes not written yet have a **green frame**. |
| Edit (right) | Preview of the selected photo (with people and GPS note), **Tags of the selection**, **Description**, **Place of the selection** and at the bottom **Discard** / **Write to selected photos (N)**. |

The dividers between the areas can be moved; extra space (e.g. maximised) goes to the photos. A large folder is read in
the background – the window stays usable.

**Selecting:** click = one photo, Ctrl+click = add/remove, Shift+click = range, **drag a frame** = several, **Ctrl+A** =
all, **Esc** = clear selection and filter. A **double-click** on a tile or on the preview opens the large view (←/→ to
browse, Esc closes).

## Tags of the selection

The list shows all tags of the selected photos with their count (“wels catfish – 12 of 30”). Newly added tags are
**green**, tags marked for removal **red**, people **grey** (you edit those under [Faces](05_Gesichter.md)), protected
tags **bold**. Pet names (“Haustiere/Bello”) appear here as normal tags and can be corrected – it works better under
[Pets](05_Gesichter.md), though, because Fotiqueta learns there. If you add an existing pet name to further photos here,
it also goes under “Haustiere/…” there.

| Action | Effect |
|---|---|
| Tag: … **Add** | Adds the tag to all selected photos. Several tags with commas. While typing, the list suggests tags from the folder and the vocabulary. A click on a tag in the list takes it into the field. |
| **Remove (Del)** | Takes the selected tags out of all selected photos. |
| **Replace …** | Replaces exactly one selected tag in all selected photos that carry it – also just the spelling (“waller” → “Waller”). The tag keeps its place in the tag hierarchy. |
| **Photos with this tag** (or double-click on the tag) | Shows and selects only the photos with this tag. Esc shows all again. |
| Right-click → **Protect tag** / **Remove protection** | Enters the tag into the library of protected tags (`Protected_Tags.txt` in the folder of the tag language) or takes it out. Protected tags never disappear when replacing (see [Keywords and libraries](09_Schlagwoerter.md)); effective as long as **Protection list active** is on under “Tag photos › Keywords”. |

## Description and place

**Description (single photo only):** if exactly one photo is selected, its description can be changed directly. Line
breaks become spaces when writing – the description is stored in the photo on one line.

**Place of the selection:** place, state and country as drop-down lists with counts (“Sampletown (76)”); if the selected
photos have different values, a line below lists them all. The last entry **“✎ enter …”** takes a new name. **Apply
place (also swap place tags)** sets the place for the selected photos and swaps the place tags too (old place name out,
new one in). As long as a changed place has not been applied yet, the button is blue; otherwise **Write to selected
photos** applies it itself. “(different)” leaves the value of each photo as it is. The **GPS coordinates stay unchanged** – a later run
with place lookup may therefore determine a place corrected here from the GPS again.

## Fixed tags & place per folder

For a folder – and all its subfolders – you specify what goes into **every** photo: **fixed tags** (e.g. “wels catfish”,
“confirmation”) and the **place of capture for photos without GPS**. The same is possible in the main window via
**Fixed tags & place …** (pages “Tag editor” and “Tag photos”).

- **Save details** creates the file `_Fotiqueta_Ordner.json` in the folder. It applies to **every later run**: the
  fixed tags go into every photo, the place into photos without GPS (real GPS data take priority), and both go to the AI
  as a hint. A detail in a subfolder takes priority there over that of the parent folder.
- **Into all photos …** marks the fixed tags for all photos shown, the place only for those without GPS – written only
  with “Write to selected photos”.
- Fixed tags count as **your own tags** in the photo: “Replace earlier AI tags” does not take them out. If you change or
  delete the detail, the **next run** over these photos takes out again the fixed tags that a **run** wrote from the
  details (your other own tags stay). What you wrote here in the tag editor with “Into all photos …”, however, counts as
  your own tag and stays – remove it here if needed (Remove).
- Better enter people via [Faces](05_Gesichter.md) instead of as a fixed tag.

> **Why this helps so much:** the AI cannot see many things – for instance which fish species it is. In the test a
> model wrote the wrong species “carp” 27 times when the folder name did not mention it, and only 7 times with a
> meaningful folder name. As a fixed tag, the right species is reliably in every photo. A few good hints before the AI
> run save a lot of rework.

## Writing

All changes are at first only **marked**. Only **Write to selected photos (N)** (dark green as soon as something is
open) transfers them into the selected photos; a confirmation shows what changes per photo.

- **Always with a backup** – the run appears under “Backups” with the kind “Tag editor” and can be undone there
  ([Backups and undo](11_Sicherungen.md)).
- Everything is written consistently into all tag fields (Subject, IPTC keywords, hierarchy fields TagsList and
  Lightroom); new tags go to their place in the existing hierarchy. People and GPS stay untouched.
- In photos whose tags you changed here, **all tags then count as your own** – a later AI run with “Replace earlier AI
  tags” does not take them out again.
- Writing runs in the main window (progress in the log of “Tag photos”); the main window comes to the front, also when
  closing the tag editor.
- **Discard** forgets all unwritten changes. When switching folders or closing with open changes, the window asks.
- **Re-read the metadata in the photo manager afterwards** – otherwise it still shows the old state
  ([Your photo manager](13_digiKam.md)).
- The tag editor also opens if invalid AI settings are still entered on other pages – it needs no AI.

> **Tip:** before the AI run, set a few good tags – folder-wide via fixed tags, single photos in the tag editor. With
> “context” on (default) the AI uses them and describes more precisely. Exception: with “Replace ALL existing tags” no
> context goes to the AI, and tags set beforehand are dropped – except protected tags and fixed tags.
