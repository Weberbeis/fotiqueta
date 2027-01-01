# Fotiqueta – Table of contents

*Part 18 of the manual · back to the [overview](00_Uebersicht.md)*

## What is in my photos?

The table of contents is an HTML file for any browser. It shows what is in the photos: tags, description, place, people,
pets and albums, plus the photos without tags. Clicking a photo opens it. With **Ctrl+F** you find any word, for example a
wrong sentence in a description, and see at once which photo it belongs to.

For this the photos are only read, never changed. The file shows the state when it was created – after changes to the photos,
create it again. What a single run changed is shown in the **run overview** instead ([Tag photos](04_Fotos_taggen.md)).

## Page “Table of contents”

You find the page in the sidebar, in the same group as “Albums”.

### Create

1. **Folder:** The picture folder is preset. With **Choose another folder …** you take only a subfolder; the picture folder
   at the top stays as it is.
2. **Choose a type** (see the table) and whether thumbnails are included.
3. **Create.** Next to the button you see beforehand how many photos there are and roughly how large the files will be. The
   result then opens in the browser. **Pause** and **Stop** are possible at any time.

| Type | Result | Good for |
|---|---|---|
| **A separate file in every subfolder** | One file per folder with photos, plus a start page in the chosen folder with links to all folders | Large archives with thumbnails |
| **One file for everything** | A single file in the chosen folder; thumbnails only up to 1,000 photos, otherwise it would become too large | Searching all photos at once |

The files are always called `_Fotiqueta_Inhaltsverzeichnis.html`; an existing one is replaced, also one
with the former name without the underscore. **Only what has changed is written again.** Unchanged folders keep their file with its
previous date; cloud programs then do not upload it again.

Photos that are only in the cloud
are not downloaded and are missing from the table of contents – the log states how many.

### Existing tables of contents

The list shows all tables of contents in the chosen folder and its subfolders with number of photos and date.

| Button | Effect |
|---|---|
| **Open in browser** | Opens the selected file, also by double-clicking. |
| **Update selected** | Writes the selected files again, the way they were created. A start page includes all its subfolders. |
| **Delete HTML files …** (red) | After a confirmation, deletes only the selected HTML files, or all in the list if none is selected. Folders, photos and tags stay. The files go to the recycle bin. |

Select several with Ctrl or Shift click, all with Ctrl+A. If it says “older version”, the file comes from an earlier version of
Fotiqueta, which wrote it at the end of every run.

## Other ways

- **In the tag editor**, **Table of contents …** (in the header) creates the file for the open folder from the photos already
  read ([Edit tags](06_Tag_Editor.md)).
- **On “Tag photos”**, **Contents** in the action bar opens the existing file of the picture folder.
