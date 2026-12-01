# Fotiqueta – Backups and undo

*Part 11 of the manual · Version: V26.12.01 · back to the [overview](00_Uebersicht.md)*

## Page “Backups”

**Fotiqueta always makes a backup.** Before a photo is changed, its previous state goes into the backup folder – **per
run** into its own folder, together with the AI log. This applies to every way in which Fotiqueta writes: tag photos,
tag problem photos again, assign faces, assign animals and the tag editor. There is no way to switch it off.

**Backup settings:** the *backup folder* is preset to `Fotiqueta_Sicherung` in your user folder (the same value as under
“Technology & system”). Choose a folder **outside OneDrive** and outside the picture folder. The backups are as large as
the changed photos.

**Manage backed-up runs & single photos:**

| View | Buttons | Effect |
|---|---|---|
| **Runs** | **Undo selected runs** | Sets the photos back to the state **before** the run – **including the AI log**. Several runs are automatically undone in the right order (newest first), runs already undone are skipped. Locked if a later run that is not selected changed the same photos. The confirmation gives the number of affected photos, e.g. “6 photos (9 backups)” if several runs changed the same photos. |
| | Delete selected runs | Backups to the recycle bin (with number of photos and size). |
| **Single photos** | **Restore selected** | Copies the backup over the photo; the backup stays. If several backups are selected for one photo, Fotiqueta asks: **Oldest backup** (state before the first run – usually the original), **Newest backup** (state before the last run) or **Cancel**. Photos that are briefly locked (e.g. by OneDrive) are retried up to six times. |
| | Delete selected | Single backups to the recycle bin. |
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

The number chip next to “Backups” in the sidebar gives the runs that can still be undone.

**Selecting:** a click selects an entry or removes the selection again – so after *Select all* single entries can be
deselected. Shift-click selects a range, Ctrl+A all.

**Safe against partial success:** if the AI log cannot be written while undoing (e.g. because OneDrive is synchronising
the file), Fotiqueta tries three times. If that fails, it reports an error and the run does **not** count as undone –
simply undo it once more.

Filters: **Only photos from the chosen picture folder** (default: off – all backups are shown) and **Show: All / Only
with photo / Only without photo (orphaned)** – orphaned means: the photo was deleted, moved or renamed. The “?” next to
it explains the views.

## Undoing

- **Whole run:** page “Backups” → view **Runs** → select the run → **Undo selected runs**. Photos and AI log are set to
  the state before the run – also after the tag editor or after “Assign faces” or “Assign animals”.
- **Single photos:** view **Single photos** → **Restore selected**. If a photo has several backups (from several runs),
  choose **Oldest backup** (usually the original) or **Newest backup**. Tip: *Select all*, then click the photos that
  should stay as they are.
- **Only the AI tags in the photo manager:** in digiKam e.g. delete the parent tag “KI-Tags” and let it write the
  metadata.
- **Afterwards in the photo manager:** re-read the metadata ([digiKam & other photo programs](13_digiKam.md)).
- After “undo run”, the photos that were reset are examined again under “Faces” and “Pets” on the next search – so the
  saved names match the file again.
- **Freeing space:** when everything fits, move old runs to the recycle bin with **Delete selected runs**.

---
