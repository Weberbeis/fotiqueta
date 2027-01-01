# Fotiqueta – Edit tags and folder details

*Part 06 of the manual · back to the [overview](00_Uebersicht.md)*

## Edit tags – the tag editor

With the tag editor you edit the tags of **many photos at once** by hand: replace a wrong tag in all photos of a folder,
add a missing one, correct the place. It is the quick complement to the AI: what the AI cannot know (occasion, animal
species, place without GPS), you set here – or you improve afterwards what it recognised wrongly.

**Typical case:** 81 photos “tree felling”, the AI wrote “tree felling” everywhere, but it was a lime tree; on 5 photos
the inaccurate phone GPS gave a neighbouring village. In the tag editor: select all photos, replace “tree felling” →
“lime tree felling”, select the 5 photos, choose the place from the list, write – one minute instead of 86 single
changes.

A click on **Edit tags** in the sidebar (group FOLLOW-UP) opens the window **Tag editor** for the **picture folder** at
the top right away – exactly over the main window. If no picture folder is set or a run is in progress, a note
appears; the page then explains the procedure in three steps and has the button **Open tag editor** for later.

## Layout of the window

| Area | Contents |
|---|---|
| Header | The full path of the folder (“where am I?”), **Table of contents …**, **Show in Explorer**, **Open another folder …**, **Close**. |
| Folders (left) | The folder tree below the chosen folder, next to it the **number of photos** per folder (counted in the background). Folders with their own folder details have a **dot in traffic-light colour** in the icon (explained below the tree): green = saved in all photos, yellow = not saved in all photos, grey = not checked yet. Below it the **folder details** of the chosen folder as a display – see below. |
| Photos (middle, the largest part) | All photos of the folder as tiles, optionally **with subfolders**. Size **Small / Medium / Large** (remembered). Photos with changes not written yet have a **green frame**. |
| Edit (right) | Preview of the selected photo (with people and GPS note), **Tags of the selection**, **Description**, **Place of the selection** and at the bottom **Discard** / **Write to selected photos (N)**. |

The dividers between the areas can be moved; extra space (e.g. maximised) goes to the photos.

**Reading:** the photos are read in the background – the window stays usable. Above the tiles there is a narrow bar,
**Stop reading** and the status: first “Counting photos …”, then “Reading tags: 120 of 580 photos · ~19 s left”, at the
end “580 photos – read in 12 s”. The first photos appear while the rest is still being read and can be selected right
away. If there are more than 2,000 photos **with subfolders**, the window
asks first: **Read all** or **Only this folder**. On a NAS or in a cloud storage that downloads the photos first,
reading takes longer. If the chosen folder itself contains no photos but its subfolders do, the middle shows “There are
no photos in this folder itself – but 580 in the subfolders.” with the button **Show with subfolders**.

**Very large folders:** even with tens of thousands of photos the window stays stable. Fotiqueta keeps only the
preview images around the visible part; when you scroll on, the images appear shortly afterwards – first the visible
ones, then those below.

**Selecting:** click = one photo, Ctrl+click = add/remove, Shift+click = range, **drag a frame** = several, **Ctrl+A** =
all, **Esc** = clear selection and filter. A **double-click** on a tile or on the preview opens the large view (←/→ to
browse, Esc closes).

## Tags of the selection

The tags of the selected photos are shown as **chips** in a frame: **dark** = in all selected photos, **light** = only
in some (with a count, e.g. “tuna 12/30”). Newly added tags are **green**, tags marked for removal **red and struck
through**, people **grey** (you edit those under [Faces](05_Gesichter.md)), protected tags **bold**. A click selects a
chip (blue with ✓; Ctrl/Shift: several). Without a selected photo or without tags, a note in the frame says what to do.
Pet names (“Haustiere/Cora”) appear here as normal tags and can be corrected – it works better under
[Pets](05_Gesichter.md), though, because Fotiqueta learns there. If you add an existing pet name to further photos here,
it also goes under “Haustiere/…” there. **Albums** appear as separate chips “Album: name”; the button **Albums …** opens
the window “Albums” ([Albums](17_Alben.md)).

| Action | Effect |
|---|---|
| ✎ Tag: … **Add** | Adds the tag to all selected photos. Several tags with commas. While typing, the list suggests tags from the folder and the vocabulary. |
| **×** on the chip (or select it and press **Del**) | Takes the tag out of all selected photos. |
| **Replace …** | Replaces exactly one selected tag in all selected photos that carry it – also just the spelling (“tuna” → “Tuna”). The tag keeps its place in the tag hierarchy. |
| **Photos with this tag** (or double-click on the chip) | Shows and selects only the photos with this tag. Esc shows all again. |
| Right-click → **Protect tag** / **Remove protection** | Enters the tag into the library of protected tags (`Protected_Tags.txt` in the folder of the tag language) or takes it out. Protected tags never disappear when replacing (see [Keywords and libraries](09_Schlagwoerter.md)); effective as long as **Protection list active** is on under “Tag photos › Keywords”. |

## Description and place

**Description (single photo only):** if exactly one photo is selected, its description is shown in a light blue field
and can be changed directly; **✎ edit here** in the heading puts the cursor into it. If several or no photos are
selected, a note says that the description can only be edited for one photo. Line breaks become spaces when writing –
the description is stored in the photo on one line.

**Place of the selection:** a line shows the place of the selected photos – “No place entered” or, with different
values, “Different places” with the single places and their counts. **Change place …** opens the drop-down lists for
place, state and country (with counts, e.g. “Sampletown (76)”); **Hide fields** closes them again. The last entry
**“✎ enter …”** takes a new name. **Apply place (also swap place tags)** sets the place for the selected photos and
swaps the place tags too (old place name out, new one in). As long as a changed place has not been applied yet, the
button is blue; otherwise **Write to selected photos** applies it itself. “(different)” leaves the value of each photo
as it is. The **GPS coordinates stay unchanged** – a later run with place lookup may therefore determine a place
corrected here from the GPS again.

## Folder details – fixed tags, albums and place per folder

For a folder – and all its subfolders – you set what goes into **every** photo: **fixed tags** (e.g. “tuna”,
“confirmation”), **albums** and the **place of capture for photos without GPS**. This always means the picture folder
at the top or one of its subfolders. Folder details are only edited in the window “Folder details”; the tag editor
shows them on the left below the folder tree.

**Window “Folder details”:** the page **Folder details** in the sidebar (group ORGANIZING) opens it right away – so do
the button **Folder details …** under “Tag photos › Run” and **Edit folder details …** in the tag editor (then right
away with the folder chosen there; closing takes you back to the tag editor). An open tag editor is closed first –
asking first if there are unwritten changes. The window has three areas:

| Area | Content |
|---|---|
| Folders (left) | The folder tree of the picture folder; folders with their own details have a dot in traffic-light colour (green = saved in all photos, yellow = not saved in all photos, grey = not checked yet). After saving it is yellow until the details are in all photos. They are checked when the tag editor reads the photos, with “Write into photos …” and after a run. A click chooses the folder. |
| Details for this folder (middle) | Name and path of the folder; “Inherited: …” if a parent folder has fixed tags or a place; **✎ Fixed tags** and **✎ Albums** as chips (type, Enter adds, × removes, double-click renames); **✎ Place – only for photos without GPS** (place, state, country); **Save** and **Write into photos …**. |
| Saved details (right) | One block per folder: folder icon with dot, name, below it fixed tags and albums as chips and the place. A click loads the folder on the left for editing; **Remove selected details** deletes its details. |

| Field | Effect |
|---|---|
| Fixed tags | Go into **every** photo of the folder, whatever the AI thinks – as your own tags (they are not in the AI log and are not removed by “Replace earlier AI tags”). Also into the tag list of the hierarchy (TagsList) if the photo has one. Synonyms and unwanted words do not apply to them. |
| Albums | Every photo goes into these albums ([Albums](17_Alben.md)). Unlike tags and place, **albums add up over the levels**: inherited albums of a parent folder appear white with a blue border in the field (“applies here too, change it only there”). |
| Place / state / country | Written like a place found via OpenStreetMap (place fields and place tags) – **only for photos without GPS**; real coordinates take precedence. Does not go to the internet and therefore also applies when place lookup is switched off. |

**Saving and writing into the photos:**

- **Save** can only be used and is blue when something has changed. The small file `_Fotiqueta_Ordner.json` is saved
  in the folder. It applies to **every later run** and goes to the AI as a hint. A subfolder can have its own details;
  for fixed tags and place the nearest details win.
- After saving, the window asks: **Applies from the next run on – write into the photos now?** – **Write into photos …**
  or **Later**. With “Later”, a yellow **!** in the sidebar at “Folder details” (and at “Albums” if an album is affected)
  reminds you until everything is in the photos. What you change while a run is in progress also stays open
  until you write it or the next run takes it over.
- **Write into photos …** reads the photos of the folder including subfolders (with progress and **Cancel**), shows in
  a confirmation what each photo gets (own and inherited details separately, the place only for photos without GPS) and
  then writes – **always with a backup** (undo under “Backups”, kind “Folder details”). The result is reported with a green
  ✓ (“Folder details written into 43 photos”), in red if there were errors. If everything is already in the photos
  (green dot), the button is grey. The AI's tags stay AI tags – “Replace earlier AI tags” keeps working in the next run.
- **Taking out:** what you remove from the fields stays **struck through in red** until you save (double-click brings
  it back). “Write into photos …” also takes it out of the photos – only if no other folder details still require it;
  the confirmation shows this in yellow (“Will be removed from 59 photos: album “December” (with sub-albums)”).
  A sub-album that a subfolder still requires stays; what was taken out in subfolders is removed along with it. A removed **album** is remembered by the folder until it is out of all photos:
  when saving, the window asks **Remove from the photos now …** or **In the next run** – then the next run removes it.
  The place is never taken out.
- **Renaming:** double-click on one of your own chips opens “Rename album” or “Rename fixed tag”. The new name is then
  in the field, the old one struck through in red until you save; “Write into photos …” swaps both in the photos.
  Inherited entries are renamed in the folder where they are set.
- **Protection against double changes:** if the details were changed elsewhere in the meantime (e.g. “Rename album” in
  the window “Albums”) and you changed nothing here, the window quietly loads the new state. If you also changed
  something here, **Save** asks in yellow: **Use the saved ones** or **Save my entries**.
- When switching folders, closing or quitting Fotiqueta with unsaved entries, the window asks: **Save**, **Don't save** or
  **Cancel**.

**In the tag editor** the details of the chosen folder are on the left below the folder tree – fixed tags and albums as
chips (inherited ones with a white border), the place as a line – plus a line saying whether they are already in the
photos shown: green **“✓ Saved in all photos shown.”** or yellow **“Not saved in all photos: 42 of 42 photos shown”**.
**Edit folder details …** opens the window with this folder.

- Better name **people** via face recognition ([Faces & pets](05_Gesichter.md)) than as a fixed tag. The folder name
  still goes to the AI as a hint – a folder “Max Fischer” may be read as a person's name.

> **Why this helps so much:** the AI cannot see many things – for instance which fish species it is. In the test a
> model wrote a wrong fish species on 27 photos when the folder name did not mention it, and only on 7 with a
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
  tags” does not take them out again. Changing only albums does not count.
- Writing runs in the main window (progress in the log of “Tag photos”); the main window comes to the front, also when
  closing the tag editor.
- The result is reported with a green ✓ “Written to the photos” (in red if there were errors).
- **Discard** forgets all unwritten changes (grey as long as there are none). When switching folders or closing with open changes, the window asks.
- **Re-read the metadata in the photo manager afterwards** – otherwise it still shows the old state
  ([Your photo manager](13_digiKam.md)).
- The tag editor also opens if invalid AI settings are still entered on other pages – it needs no AI.

**Table of contents …** (in the header) writes the file `_Fotiqueta_Inhaltsverzeichnis.html` from the photos read into
the folder and opens it in the browser – what is in the photos now, with albums, people, pets, places and the photos
without tags. The confirmation names folder and number and warns in yellow about changes not yet written; **Create with
thumbnails** includes small pictures; if there are subfolders, each then gets its own file. There are more options on
the page [Table of contents](18_Inhaltsverzeichnis.md).

> **Tip:** before the AI run, set a few good tags – folder-wide via the folder details, single photos in the tag editor. With
> “context” on (default) the AI uses them and describes more precisely. Exception: with “Replace ALL existing tags” no
> context goes to the AI, and tags set beforehand are dropped – except protected tags and fixed tags.
