# Fotiqueta – Problem photos

*Part 07 of the manual · Version: V26.12.01 · back to the [overview](00_Uebersicht.md)*

## Window “Problem photos”

The window collects all photos you should look at – from **all** runs in the picture folder, not just the last one. It
opens via **Problem photos** in the action bar of “Tag photos” or via **View problem photos (N)** in the summary at the
end of a run.

Comparison runs also deliver findings (then “(comparison)” is shown next to the run date). A comparison run only adds
findings; only a writing run takes a photo that has been put right off the list again. “Analyse only” does not check
the photos and delivers no findings.

| Area | Contents |
|---|---|
| Header | “N photos to look at”, time of the last finding, tick box **Show checked photos again**. |
| Filter | Buttons per reason with count: **All**, **Errors**, **Skipped without AI** (too dark, too bright, single-coloured, completely blurred), **Too few tags**, **Only main categories**, **Blurred**. Reasons without photos are greyed out. |
| Photos to look at (left) | List grouped by reason, with sharpness value and run date. |
| Preview (right) | The selected photo with reason, description, tags and model. |

| Button / key | Effect |
|---|---|
| Open (double-click) | Open the photo in the default picture program. |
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
| Skipped (too few AI tags) | The AI found fewer usable tags than the minimum number; the photo stayed unchanged. Tag it yourself with **Tag editor** or tag it again with a different model. |
| AI names almost only main categories | Hardly anything concrete even after asking again (“nature, landscape, holiday”). Add tags in the tag editor. |
| Possibly blurred | Tagged anyway, only a note with the sharpness value – intended blur (fog, night) is included as well. |

The findings and the “checked” ticks are stored permanently in `_Fotiqueta_Problemfotos.json` in the picture folder
([Checking results and troubleshooting](14_Hilfe.md)); photos that no longer exist drop out by themselves.

---
