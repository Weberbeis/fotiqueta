# Fotiqueta – Problem photos

*Part 07 of the manual · back to the [overview](00_Uebersicht.md)*

## Window “Problem photos”

The window collects all photos you should look at – from **all** runs in the picture folder, not just the last one. It
opens via **Problem photos** in the action bar of “Tag photos” or via **View problem photos (N)** in the summary at the
end of a run.

Comparison runs also deliver findings (a blue label “Comparison mode – the photo was not changed” then appears below
the photo). A comparison run only adds
findings; only a writing run takes a photo that has been put right off the list again. “Analyse only” does not check
the photos and delivers no findings.

| Area | Contents |
|---|---|
| Header | “N photos to look at”, time of the last finding, tick box **Show checked photos again**. |
| Filter | Buttons per reason with count: **All**, **Errors**, **Skipped without AI** (too dark, too bright, single-coloured, completely blurred), **Too few tags**, **Only main categories**, **Blurred**. Reasons without photos are greyed out. |
| Photos to look at (left) | Grouped by reason, below that the folders as a tree with a blue folder icon and inside them only the file name. Levels with only one subfolder are merged (e.g. `2026\11`, below it 23, 26, 27). Column **Run of** with the date of the finding. If lines are wider than the list, a horizontal scroll bar appears at the bottom. |
| Preview (right) | The selected photo, below it coloured labels (see below), then file name, description, tags and model. |

| Button / key | Effect |
|---|---|
| Open (double-click in the list or on the preview picture) | Open the photo in the default picture program. |
| Show in Explorer | Open the folder and select the photo in it. |
| Tag again | Tag only the selected photos again – even if they are already tagged (with a backup and its own report; under “Backups” with the kind “Tag problem photos again”). Not possible when the AI is switched off. |
| Tag editor | Opens the tag editor for the folder of the selected photo – the photo is already selected there. So you add missing tags (e.g. with “Too few tags”) right away by hand instead of tagging again ([Tag editor](06_Tag_Editor.md)). |
| Mark as checked (Space) | The photo is no longer reported. With “Show checked photos again” they appear grey with “✓ checked”. |
| Move to recycle bin (Del) | After a confirmation into the Windows recycle bin (can be restored). |
| Reload, Close (Esc) | |
| Ctrl/Shift+click | Select several photos. |

| Reason | Meaning and what to do |
|---|---|
| AI error / picture error / write error | The AI did not answer usably, the picture could not be read or not be written. **Tag again** usually helps; if the error remains, see [Troubleshooting](14_Hilfe.md). |
| Skipped (too dark / too bright / single-coloured / completely blurred) | Skipped without AI – mostly accidental shots. Look at them, then mark as checked or move to the recycle bin. |
| Skipped (too few AI tags) | The AI found fewer usable tags than the minimum number, even after asking once more; the photo stayed unchanged because it already had AI tags or no tag was left at all. Tag it yourself with **Tag editor** or tag it again with a different model. |
| AI names almost only main categories | Hardly anything concrete even after asking again (“nature, landscape, holiday”). Add tags in the tag editor. |
| Possibly blurred | Tagged anyway, only a note with the sharpness value – intended blur (fog, night) is included as well. |

### The labels below the photo (traffic light)

| Label | Meaning |
|---|---|
| 🔴 red | The **reason** why the photo is on the list – matching the group on the left, e.g. “Skipped (too few AI tags: 2, at least 3)”. If sharpness itself is the reason, the measured value is included: “possibly blurred – Sharpness: 64 (limit 180)”. |
| 🟡 yellow | A **further weakness**: the sharpness is below the limit although the photo is on the list for another reason. |
| 🟢 green | The sharpness is fine (“sharp enough”). Without a measured value there is no sharpness label. |
| 🔵 blue | Information only: the finding comes from a comparison run, the photo was not changed. |

**Window size:** If you make the window smaller, list and preview shrink together and the photo gets smaller. The
window cannot be made narrower than the button bar. You can move the divider between list and preview; the ratio is
kept afterwards.

The findings and the “checked” ticks are stored permanently in `_Fotiqueta_Problemfotos.json` in the picture folder
([Checking results and troubleshooting](14_Hilfe.md)); photos that no longer exist drop out by themselves.

---
