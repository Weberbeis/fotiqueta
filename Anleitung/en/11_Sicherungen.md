# Fotiqueta – Backups and undo

*Part 11 of the manual · back to the [overview](00_Uebersicht.md)*

## Page “Backups”

**Fotiqueta always makes a backup.** Before a photo is changed, its previous state goes into the backup folder – **per
run** into its own folder, together with the AI log. This applies to every way in which Fotiqueta writes: tag photos,
tag problem photos again, assign faces, assign animals, folder details and the tag editor. There is no way to switch it off.

**Backup settings:** the *backup folder* is preset to `Fotiqueta_Sicherung` in your user folder (the same value as under
“Technology & system”). It is best placed on **another drive** with plenty of free space: the backups are as large as the
changed photos. It has to be outside the picture folder and does not belong in a synced folder (Nextcloud, OneDrive …),
otherwise the backups are uploaded as well.

**Is there enough space?** Before a writing run, Fotiqueta compares the size of the photos with the free space in the
backup folder. If it is not enough, the message “Not enough space for the backup” appears: **Choose another backup folder
…**, **Continue anyway** or **Cancel**. If space runs low during the run (less than 2 GB free), Fotiqueta stops by itself –
photos already written stay valid, the others unchanged. This also applies to the tag editor, folder details, faces and
animals.

**How much space is used?** The line below the list gives the space of the backups shown and the free space on the drive,
e.g. “4 runs: 2.7 GB used, 310.0 GB free on the drive”.

**Another backup folder:** existing backups do not move along. They stay in the old folder and appear again as soon as you
set it again.

**Manage backed-up runs & single photos:**

| View | Buttons | Effect |
|---|---|---|
| **Runs** | **Undo selected runs** | Sets the photos back to the state **before** the run – **including the AI log**. Several runs are automatically undone in the right order (newest first), runs already undone are skipped. Locked if a later run that is not selected changed the same photos. The confirmation gives the number of affected photos, e.g. “6 photos (9 backups)” if several runs changed the same photos, and the time and kind of each run. |
| | Delete selected runs | Backups to the recycle bin (with number of photos and size). |
| **Single photos** | **Restore selected** | Copies the backup over the photo; the backup stays. If several backups are selected for one photo, Fotiqueta asks: **Oldest backup** (state before the first run – usually the original), **Newest backup** (state before the last run) or **Cancel**. Photos that are briefly locked (e.g. by OneDrive) are retried up to six times. |
| | Delete selected | Single backups to the recycle bin. The run can still be undone afterwards: photos without a backup stay as they are and are reported. |
| both | Select all | Selects all entries. If all are already selected, the button is called **Clear selection**. |
| | Refresh list, Open backup folder | |

The list of runs shows **Run of**, **Kind**, **Picture folder**, **Photos**, **Size** and **Status** (“can be undone”,
“undone on …”, grey; “incomplete” for a cancelled run; “N photos missing” if photos have since been deleted or moved).
The **kind** says where the run comes from:

| Kind | Created by |
|---|---|
| Tag photos | a normal run |
| Tag problem photos again | “Tag again” in the window “Problem photos” |
| Assign faces | “Write to photos” in the window “Assign faces” |
| Assign animals | “Write to photos” in the window “Assign animals” |
| Tag editor | “Write to selected photos” in the tag editor |
| Folder details | “Write into photos …” in the window “Folder details” |
| Fotiqueta Albums | the separate program [Fotiqueta Albums](17_Alben.md), if it uses the same backup folder. If it renamed an album there – also in Nextcloud or in the folder details –, only Fotiqueta Albums undoes the run completely. Fotiqueta then declines it with a note; single photos from it can still be restored, but Nextcloud and the folder details keep the new name. |

The grey number next to “Backups” in the sidebar gives the runs that can still be undone – it is not an open task. If
you open the page while something is running, the empty list says “The list will be loaded after the current task.”;
it then fills by itself.

**Selecting:** a click selects an entry or removes the selection again – so after *Select all* single entries can be
deselected. Shift-click selects a range, Ctrl+A all.

**Safe against partial success:** if the AI log cannot be written while undoing (e.g. because a sync program is synchronising
the file), Fotiqueta tries three times. If that fails, it reports an error and the run does **not** count as undone –
simply undo it once more. The same applies if the data of a run is locked at the moment: Fotiqueta reports it and changes
nothing, not even in older runs.

Filters: **Only photos from the chosen picture folder** (default: off – all backups are shown) and **Show: All / Only
with photo / Only without photo (orphaned)** – orphaned means: the photo was deleted, moved or renamed. The “?” next to
it explains the views.

## Undoing

- **Whole run:** page “Backups” → view **Runs** → select the run → **Undo selected runs**. Photos and AI log are set to
  the state before the run – also after the tag editor or after “Assign faces” or “Assign animals”.
  Saved folder details stay as they are: the message names them, because the next run writes them into the photos again.
  If the photos now lack them, a yellow **!** in the sidebar reminds you.
- **Single photos:** view **Single photos** → **Restore selected**. If a photo has several backups (from several runs),
  choose **Oldest backup** (usually the original) or **Newest backup**. Tip: *Select all*, then click the photos that
  should stay as they are.
- **Only the AI tags in the photo manager:** in digiKam e.g. delete the parent tag “KI-Tags” and let it write the
  metadata.
- **Afterwards in the photo manager:** re-read the metadata ([Your photo manager](13_digiKam.md)).
- After “undo run”, the photos that were reset are examined again under “Faces” and “Pets” on the next search – so the
  saved names match the file again.
- **Freeing space:** when everything fits, move old runs to the recycle bin with **Delete selected runs**.

---
