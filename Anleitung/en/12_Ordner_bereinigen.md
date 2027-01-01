# Fotiqueta – Clean up folder

*Part 12 of the manual · back to the [overview](00_Uebersicht.md)*

## Page “Check folder”

The first step for a new folder: **Start check** reads the photo folder with its subfolders and says what needs doing before
tagging. It **only reads**; the AI is not needed, and you can **Stop** at any time.

| Item | What is checked | Button |
|---|---|---|
| Duplicate files | Photos and videos that are identical – also in different folders | **View duplicates …** |
| Same picture, different details | The same JPEG picture where only details differ. Next to it you see what is different, e.g. “different: tags, place”. You decide which one stays in the window “Follow-up” (group “Same picture”, below). | **Compare …**, **View in tag editor** (shows only these photos, **Esc** shows all again) |
| File names | Names that “Clean up folder” would tidy | **Clean up folder** |
| Place | Photos without GPS that have no place entered either – neither in the photo nor in the folder details. If you enter it before the run, the AI already knows it when describing. It only applies to photos without GPS; existing GPS data stays unchanged. | **Enter place …** |
| Tags | Photos without tags and without a description | **Tag photos** |

**View duplicates …** takes over the pairs the check has found and opens the window **Follow-up** at “Duplicates”
right away – without a second search. In the assistant “Clean up folder”, step 1 then counts as done.

**The result is remembered** – for each picture folder, also after a restart (“Checked on …”). If you delete or tick
off something in “Follow-up”, the page updates its numbers by itself. In the sidebar, “Check folder” shows a **!** as
long as items are open; hover over the number next to “Clean up folder” to see what it consists of. Folders that
contain only videos can be checked too.

**How the check runs:** the status line shows “part 1 of 3” (reading files, reading photos, comparing) and the time
left for this part. When comparing, the remaining time is based on the amount of data – large videos take longer – and
no longer jumps from “almost done” to minutes. Fotiqueta reads newer phone photos quickly because it only needs the
details at the beginning of the file. On the left there is **Start check** (afterwards **Check again**), during the
check **Pause** and, while paused, **▶ Resume**; on the right **■ Stop**. The pause stops between two files and does not
count towards the remaining time ([Interface](03_Oberflaeche.md), “Start, pause and stop”).

At the top is the **recommendation**: what first, what next. The button for the next step is blue. If files are renamed, tagged or sorted afterwards, it says “please check again”. Photos that are only in the cloud are counted, but neither downloaded nor checked. The
complete lists are in the log.

## Page “Clean up folder”

Best done **before** the first tagging and before searching for faces and pets. The page is an **assistant** with four
steps and a finish: **1 Find duplicates**, **2 Clean up file names**, **3 Build folder structure**, **4 Look at what is
left**. On the first start and before tagging a new folder with untidy names, Fotiqueta reminds you of it. If photos
already have face or pet data, it warns before renaming. The page has its own log at the bottom.

- On the **left** is the **Steps** card as a checklist: ▶ for the current step, ✓ for finished ones, ○ for open ones,
  each with its result below (e.g. “1,204 files renamed”). A click jumps to a finished step or to the first open one;
  later steps are grey until the earlier ones are finished or skipped. Below it are the **chosen options**.
- On the **right** there is always only the current step (“Step N of 4”) with a sentence, its options and the **plan
  box**: at the top **Create plan** (changes nothing) and **Open plan**, below them the result as a coloured badge –
  green ✓ “nothing to do”, blue ● what the plan would do (“Nothing has been changed yet”), yellow ● something to look
  at. The badge also names the next step; there are no separate messages for this any more.
- At the **bottom** there are only **← Back**, **Apply and continue →** (or **Next →** if there is nothing to do) and, on
  the right, **Skip step**. Blue is always the action that is possible right now – first “Create plan”, then “Apply and
  continue →”.
- Fotiqueta remembers the **step for each picture folder**. The **options** (folder depth, videos, tick boxes), however, apply
  to all picture folders and stay as you last chose them, also after a restart and after “Start over”.
- At the **very bottom**, in every step, is the row **Tidy up** with three buttons (see “Tidy up” at the end of this part).

**First the plan, then carry it out:** “Open plan” and “Apply and continue →” only apply as long as the plan created
last matches this step and your selection. If you change something afterwards – a tick box, the folder depth, the
choice for videos or the picture folder – the plan box says “please create the plan again”. When carrying it out,
Fotiqueta calculates the plan again to be safe – reading only new and changed files once more – and asks first; everything can be undone.

> **Tip:** try it on a **copy** of the folder the first time.

### Step 1 – Find duplicates

Find identical files first – before renaming and sorting in. **Find duplicates** changes nothing; you decide about
the findings in the **Follow-up** window.

**Find duplicates …** finds photos and videos that are **the same** – also in folders that are already
sorted (e.g. `IMG_20170731_135258.jpg` and `IMG_20170731_135258_1.jpg` because a photo was uploaded twice). A
confirmation lets you choose:

| Choice | What is searched |
|---|---|
| **Only within the same folder** | identical files in the same folder – the most common case |
| **Also across folders** | additionally the same photo in different folders anywhere in the picture folder. Careful: an album or a folder for a photo book order sometimes contains copies on purpose. |

**The same** means: byte for byte. For JPEG photos only the time stamp that programs set when writing tags does not count – so two
identical photos are still duplicates if both were given the same tags one after the other.

Fotiqueta first compares the file size and only reads files of the same size in full; the progress line shows how far
it has got. In each group of identical files one stays (rules below). The others appear in step 4 and in the “Follow-up” window in the
group **Duplicates**. The search changes nothing; a new search replaces the previous list (`Duplikate.csv` in the log
folder). Not compared are files other than photos/videos, empty files and sync conflict copies (they have their own
group). Cloud-only files (OneDrive/Nextcloud “online-only”) are not compared – Windows would otherwise download them
first; the message gives their number.

The question names the subfolders that are searched. Before comparing, the box shows e.g. “15,962 files looked at – 2,087
possible duplicates among them will be compared.”, during the search “Searching …”. **Pause** and **■ Stop** then appear next
to **Follow-up …**; Stop cancels, and the list from the last completed search stays. Afterwards the badge says “No
duplicates found (N photos/videos searched)” (green) or “N duplicates found – please decide in “Follow-up”” (yellow). As
long as duplicates are open, **Follow-up …** is blue instead of “Next →”; once they are done, **Next →** leads to step 2.
“Next →” without a search skips the step.

#### Which of the identical files stays?

The first rule in which the files differ decides:

| Rule | Example: stays | Duplicate |
|---|---|---|
| 1. Name **without a suffix** like `_1`, ` (2)` or ` - Copy` | `Photo.jpg` | `Photo (1).jpg` |
| 2. **Shorter name** | `IMG_2041.jpg` | `Holiday_IMG_2041.jpg` |
| 3. **Less deep folder** | `2020\01\clip.mp4` | `2020\01\Videos\clip.mp4` |
| 4. **Alphabet** (whole path) | `Beach\Garden.jpg` | `Holiday\Garden.jpg` |

**The date does not count.** The file that stays is called “original” in the program – that does not say whether it is
the first recording. The rules apply to “Check folder”, “Find duplicates” and “Follow-up”; for finds from “Build
folder structure” the file in the target folder stays. Would you rather keep the other file? Use **Keep this one …**
in the window “Follow-up”.

### Step 2 – Clean up file names

Tidies up the names of **picture and video files** – in the picture folder including subfolders (JPG, PNG, HEIC, WebP,
TIFF, RAW formats such as DNG/CR2/CR3/NEF/ARW, videos such as MP4, MOV, AVI, MKV, MPG, VOB, TS, FLV, WebM and others).
**Folder names, other files (PDF, documents …) and the file extension stay unchanged** – `.JPG` stays `.JPG`.

| Rule | Example |
|---|---|
| Counters “(number)” are removed – also several. Only brackets with digits only. | `IMG_1234 (1) (1).jpg` → `IMG_1234.jpg` |
| Brackets with text stay | `Photo (copy).jpg` → `Photo_(copy).jpg` |
| Spaces (also several) become one “_” | `Holiday   001.JPG` → `Holiday_001.JPG` |
| Spaces around a hyphen are dropped | `Photo - Copy.jpg` → `Photo-Copy.jpg` |
| Double “_” become one, “_” at the beginning and end are dropped | `IMG__0815.jpg` → `IMG_0815.jpg` |
| Digits, date and time stay | `IMG_20200218_170855 1.jpg` → `IMG_20200218_170855_1.jpg` |
| If the name already exists, a number is added – **never overwritten** | `Photo (1).jpg` → `Photo_1.jpg`, if that is taken → `Photo_2.jpg` |
| Sync conflict copies are not renamed, only listed – to be resolved in the window “Follow-up” (step 4) | `Photo (# Name clash … #).jpg`, `Photo (conflicted copy 2026-01-13 …).jpg`, `Photo.sync-conflict-…jpg` |

**Special characters:** apart from spaces and the counters, everything stays as it is – umlauts, ß, accents, `&`, `,`,
`'`, `+`, `-`, `.`, `!` and brackets with text. Example: `Grüße aus Musterdorf.jpg` →
`Grüße_aus_Musterdorf.jpg`. That is no problem for Windows, cloud storage and photo managers.

One tick box extends this step (videos are only renamed here, never moved – step 3 does that):

| Tick box | Effect |
|---|---|
| **Plain camera names by capture date** | `IMG_4201.jpg` → `IMG_20230319_075421.jpg` (as with Android photos). Only names that consist **entirely** of a camera number (`IMG_1234`, `DSC_1234`, `DSCF1234`, `P1010001` …) – own names like `Holiday_Crete_12` stay. Only single photos (JPG, JPEG, HEIC); **burst photos** (several photos in the same second) and **Live Photos** (video of the same name next to it) stay, as do photos without a capture date. A **copy** follows its original: `DSC08425 - Kopie.jpg` becomes `IMG_…_Kopie.jpg`. |

**New CSV reports** start with “_” (`_Tagging_Auswertung_…`, `_Tagging_Vergleich_…`, `_Modellvergleich_Uebersicht.csv`)
and appear before the photos in Explorer when sorted by name. This step also renames older reports without “_” as long as
**“Name old reports and the AI log with “_” at the front”** is ticked (default), and an AI log with the old name
(`Fotiqueta_KI_Tags.json`).

Buttons: **Create plan** (changes nothing, the badge gives the number), **Open plan** (CSV with old and new name, reason and –
if a name was already taken – whether both files are **byte-identical**), **Apply and continue →** (with confirmation). The AI log
and the list of problem photos are switched to the new names automatically (backed up beforehand) – also those in parent
folders, if you tagged via a higher folder earlier and now only clean up a subfolder. Renamings whose target only just
becomes free (e.g. `IMG_0001 (1).jpg` → `IMG_0001.jpg` while `IMG_0001.jpg` is renamed by date) succeed regardless of the
order.

### Step 3 – Build folder structure

Sorts **loose** photos and videos directly in the picture folder into date folders by their capture date. The choice
**Folders:** sets the depth:

| Folders | Example |
|---|---|
| **YYYY** | one folder per year: `2024` |
| **YYYY\MM** (default) | year, with one folder per month inside: `2024\07` |
| **YYYY\MM\DD** | year and month, with one folder per day inside: `2024\07\15` |

The choice is saved and applies to all picture folders. Folders with their own name (e.g. “2016-06-18
Outing”) and their contents stay unchanged. Without a capture date the file stays where it is (the file date is
deliberately not used) and appears in the list of step 4. Photos that are already sorted correctly are not touched.

The **videos** have a choice of their own – only here; it applies to the whole run:

| Videos | Effect |
|---|---|
| **with the photos** (default) | Loose videos go into the subfolder “Videos” of their date folder, next to the photos: `2024\07\Videos\clip.mp4`. |
| **in the separate video folder** | The videos leave the picture folder and go into date folders inside the separate video folder: `Videos\2024\07\clip.mp4`. Large videos then no longer travel along when you copy, back up or sync your photos. Suggested is a folder “Videos” **next to** the picture folder; **Choose folder …** allows any other, also on another drive – just not inside the picture folder and not a whole drive. Across drives the file is copied first, its size checked and the copy firmly stored, and only then the original removed. If that fails, the original stays. |
| **leave alone** | Videos stay where they are. |

Videos in folders with their own name stay where they are; the file date is kept.

**Videos are never moved without you noticing:** the plan gives their number, and the confirmation shows it in yellow,
e.g. “12 videos will be moved to “Videos” subfolders next to the photos.” If you once chose your own video folder that
is not selected at the moment, it says so.

The video of a **Live Photo** always stays with the photo (same folder, same name).

**Changing the depth later:** a structure that has already been built can be rearranged, e.g. from `YYYY\MM` to
`YYYY\MM\DD` or back. For this, step 3 also rearranges existing **date folders** (`YYYY` directly in the picture folder,
in it `MM`, in it `DD`, each with “Videos”) – but only if their name matches the photos in them: at least 80 % of the
photos and videos with a capture date must belong to the folder name. A folder “2020” full of scanned photos from 2015
therefore stays, as does an “08” directly in the picture folder; the output names such folders. Single photos with a
different date in a matching folder stay where they are and appear in step 4. A date folder that has
**[folder details](06_Tag_Editor.md)** always stays – these details only apply to it.

The confirmation says how many files from existing date folders are rearranged. Date folders that become empty are
removed (even if a sync program has marked them read-only); undo creates them again. The AI log and the list of problem photos
move along: an entry always ends up where Fotiqueta looks for it in the next run – if needed in a new AI log in the
picture folder. The result reads “Sorted in: 142”, when undoing “Brought back: 142”.

**Delete empty folders** (tick box in the frame “Folders” next to the depth, on by default): afterwards Fotiqueta deletes all empty folders in
the picture folder – including those that were already empty before, those with their own name and those containing
only `Thumbs.db` or a table of contents. A folder with `desktop.ini` stays (it holds e.g. the display name and icon of “My Pictures”), as do
the picture folder itself, hidden folders and links. The plan box and “Open plan” list the folders beforehand; the
confirmation shows the top ones with a folder icon (“and N more – “Open plan” shows all”). If there is nothing to sort
in but there are empty folders, Fotiqueta asks **“Delete empty folders now?”** with the button **Delete**. “Undo last
change” creates the folders again.

If **the same file** is already in the target folder (same name, same content – e.g. because the phone
uploaded a photo a second time), it is no longer put next to it as a second version with `_1`: it stays where it is,
the output gives the number, and it appears in step 4 as a **duplicate**. Same name with different content still gets
the suffix `_1`.

This also applies to videos: if the same video is already in the “Videos” folder, Fotiqueta does not put a `…_1` next to
it – it stays where it is and is listed as a **duplicate** in step 4 and in the “Follow-up” window.

For the **plan** of this step, Fotiqueta first reads the capture dates of all photos and videos. With large folders the
progress line shows how far it has got and the approximate time left, e.g. “Reading capture dates: 600 of 1,800 files
· approx. 3 min left”. If the photos in a cloud folder are online-only, Windows downloads them first – which takes
correspondingly longer.

**If the picture folder is itself a date folder** (e.g. `2026\12`), step 3 does not create a second one inside it: matching
photos stay where they are, and with YYYY\MM\DD only the day folders are created (`2026\12\05`). The message about the plan
names the actual subfolders.

If there is nothing to sort, the plan box gives the reason – e.g. that the photos are only in subfolders with their own
names or that loose photos have no capture date.

Buttons: **Create plan** (changes nothing), **Open plan** (also with the list of empty folders), **Apply and continue →** (with confirmation).

### Step 4 – Look at what is left

After “Create plan” in steps 2 and 3, this step shows what is **not** renamed or sorted in
automatically: **sync conflict copies**, **burst photos**, **Live Photos**, **photos without a capture date** (also an
impossible date like month or day “00” from cameras with a wrong clock), copies whose original stays, **duplicates**
(the same file is already in the target folder) and photos whose capture date **does not match their date folder**. The yellow chip
says how many there are of each kind – only files that still exist and that you have not ticked off are counted; when
everything is done, it turns green.

**Follow-up …** (or a click on the chip) opens the window of the same name – with it you deal with everything in one
click, without list and Explorer. **Open list** still shows the remaining photos as a CSV.

### Finish

The finish sums up the run: at the top in bold the total (“3 files changed, 0 errors”, possibly “…, N empty folders
deleted”; green, yellow with errors, otherwise grey “Nothing changed”), below it one line per step with a sign –
✓ green changed, ! yellow errors, ● blue duplicates found, ● yellow files left, – grey skipped. If files fail (e.g.
locked), the step stays with a yellow “!”.

| Button | Effect |
|---|---|
| **Undo everything …** | After a confirmation, undoes all changes of this run, the last one first – including renamings in “Follow-up”. Older runs stay. |
| **Undo last change** | Only the last change (see below). |
| **Open log folder** | Plan, lists and undo logs (see below). |
| **Start over** | Starts again at step 1; the changes stay. |
| **Next: Tag photos →** | To the page “Tag photos”. |

If there are old reports in the picture folder, a blue box offers **Clean up old reports …** (see “Tidy up”).

### Window “Follow-up”

On the left the files are grouped by **kind**, below that the **folders as a tree** (levels with only one subfolder are
merged, e.g. `2026\12`); at the top they can be filtered by kind. Conflict copies
appear briefly as “original name · name clash on 13/01/2026”. A click on a file shows the **preview** on the right – for
conflict copies copy and original side by side – and below it the **findings**:

The window opens with **collapsed groups** and no file selected. On the right you see for each group what it means,
how many files and folders there are, how much space would be freed and what to do. A click on a group (or ▷) shows
its files and the buttons for them; collapse the group again and the explanation is back.

**Below each preview** is the folder of the file as a small tree – what is missing in the other path is bold and blue
– and below it **Show in Explorer**, for the original as well. For a whole folder there is “This folder” on the left
and “Originals” on the right, each with **Open folder in Explorer**.

**Right-click** a file or a folder for a menu with everything that is possible there. **Help** in the menu explains
every item and, for duplicates, the four rules.

**After each decision** the next file of the group is already selected. A double-click or a held space bar ticks off
only one file.

Duplicate **photos** and duplicate **videos** are listed as separate groups; for videos it says “Video” instead of
“Photo”, with the length and a hint on how to play it instead of a preview. **Why is this listed?** also says whether
the file comes from “Find duplicates” or from “Build folder structure”.

**Many duplicates at once:** a click on a **group** or a **folder** shows, next to “Open folder in Explorer”, the red
button **Move all N duplicates to the recycle bin …** (all open duplicates in it, including subfolders). The
confirmation gives the space freed and the folders affected; the counterpart of each duplicate stays, and before each
deletion Fotiqueta compares the two files byte for byte once more. Deleting runs in the background with a progress bar, the time left and a **Stop** button. Folders that become empty are deleted as well. **Ctrl+A** selects all files of the chosen group or folder (never the whole list). Every move to the
recycle bin – also single ones – is recorded in the list `Papierkorb_<time>.csv` in the log folder (folder, file,
counterpart, time).

**Deleting a whole folder:** right-click a folder → **Delete folder …** moves all duplicates in it to the recycle bin
and then deletes the folder – but only if everything in it is a duplicate. If there is anything else in it, the folder
stays; Fotiqueta names the files and offers **Delete only the duplicates …**.

- **Why is this listed?** – in plain words, e.g. that during synchronisation a photo of the same name was added and the
  sync program placed the second version next to it with the suffix. The suffix is shown below the picture.
- **Result of the comparison** as a label in traffic-light colours – 🟢 same, 🟡 only partly the same, 🔴 different or
  original missing – with a **recommendation** (blue background):

| Finding | Meaning | Recommendation |
|---|---|---|
| identical | byte for byte the same | delete the copy |
| same content | picture, tags and all details the same – only internal identifiers differ, which sync programs and apps set anew when saving | delete the copy |
| same picture, different tags or details | the same photo, but other tags or description | keep the version with the right tags |
| different picture | other picture size or other pixels (edited?) | look at both large (double-click), if in doubt keep both |

- **Checklist:** picture content, picture size, file size, capture date, tags, description, place, people and rating/label,
  each with ✓ same, ✗ different or “not present in either”. Where there are differences, the values are shown below –
  for tags, which are **only in the copy** and which **only in the original**.

Buttons for a conflict copy:

| Button | What happens |
|---|---|
| **Delete copy** | the conflict copy goes into the Windows recycle bin, the original stays |
| **Keep copy instead of original** | the original goes into the recycle bin, the copy gets its name |
| **Keep both** | the copy gets its own name (`IMG_…_1.jpg`) |

The conflict copies of the common sync programs are recognised: suffix `(# Name clash … #)` and
`(# Edit conflict … #)`, **Nextcloud** `(conflicted copy …)`, **Dropbox** `(… conflicted copy …)` or `(Konfliktkopie …)` and **Syncthing**
`.sync-conflict-…`. Copies where only the name of the computer is appended (e.g. `Photo-PC.jpg`) cannot be reliably told
apart from normal names and are therefore not recognised.

### Burst photos and other photos

For **burst photos** the photos of the same second are shown side by side. Fotiqueta compares them: if they have the
same content, it says “Duplicate” in red – then move one to the recycle bin; otherwise “Burst photo – different shots” in
yellow. Otherwise **Rename by date anyway** suggests the
new names (`IMG_20250614_152016.JPG`, `IMG_20250614_152016_1.JPG`; order by fraction of a second, otherwise by file
name). Photos **without a capture date** can be renamed by hand with **Rename …**. **Live Photos** deliberately stay as
they are – usually ticking them off is enough.

For all kinds there are **Open** (also double-click on a picture), **Show in Explorer**, **Move to recycle bin** (Del key)
and **Tick off as checked** (Space) – files ticked off disappear from the list and from the number on the page; “Show
ticked-off again” shows them grey. A click on a **folder** shows an overview with “Open folder in Explorer”. If you make the window smaller, list and previews shrink together; it
cannot be made narrower than the button bar.

If a photo is in a **date folder** but its capture date does not match it (kind “capture date does not match the
folder”, step 3), the window shows the **target** below the finding, e.g. “Target: 2020\02 (by capture date
2020-02-23)”. **Move to date folder** puts the photo there – the folder is created if needed, the video of a Live Photo
goes along, and the layout (year, month, day, “Videos”) follows the folder the photo is in. If the **file name carries
a different date** (e.g. `IMG_20200413_…` with capture date 23 Feb 2020), nothing is moved without asking: you choose
“By capture date” or “By file name” – if the file name matches the current folder, the second choice is “Leave it
here” and the photo then counts as checked. With **several** photos selected, a confirmation shows the overview
“file → target”; photos with contradicting dates stay where they are and are decided one by one. If a file of the
same name and content is already in the target, Fotiqueta offers to move the copy to the recycle
bin; with different content the photo gets the suffix `_1`.

#### Duplicates: keep this one, the other one or both

On the left is the duplicate, on the right (green) the original, which stays according to the rules in step 1; “Why
does the original stay?” names the rule.

| You want to | How |
|---|---|
| delete the duplicate | **To the recycle bin**; with several files selected it applies to all of them |
| rather keep the other version, e.g. because of its name | **Keep this one …** below the version that should stay – it keeps its name and folder, the other one goes to the recycle bin after a confirmation |
| keep both | **Keep both** in the middle – nothing is deleted, the pair counts as checked and does not appear again after a new search |
| do this for several files or a whole folder | right-click → **Keep … duplicates, delete originals …** or, if all should stay, select the files and **Tick off as checked** |

Before deleting, Fotiqueta checks each duplicate once more: if the identical file is gone or has been changed in the
meantime, it stays and is reported – so both versions never end up in the recycle bin, even with several selected.

#### Group “Same picture”: the same photo with different details

These are photos whose **picture is the same** but whose tags or details differ – found by “Check folder”. Both are
shown side by side with the differences below. The suggestion “stays” is the version with the most details. **Keep
this one …** and **Keep both** work as with duplicates.

- **Compared are** tags including branches, title, description and comments (also the Windows fields and the
  alternative text), GPS including altitude, place, people, capture date, rating and colour label, camera and
  exposure, author, colour profile and rotation.
- **Many at once:** the red button **Delete … photos with a complete counterpart …** only takes photos whose
  counterpart contains **all** of this. Picture and details are read again shortly before; if in doubt, the photo
  stays. Look at the others one by one.
- **Have it tagged again:** the tick box **Delete the tags in the photo that stays** in the confirmation (also for
  duplicates) removes tags and description there so that the next run tags the photo again. The same things stay as
  with “Delete existing tags …” (see “Tidy up”), here too with a backup.

**Undo:** get deleted files back from the **Windows recycle bin**. **Undo last change** (at the bottom of the page)
takes back renamings – each action separately, the newest first; AI log and problem photos are switched as when
renaming. With “Keep copy instead of original” there are two steps: undo the renaming and restore the original from the
recycle bin. While an operation is running, the window changes nothing.

### Undo

**Undo last change** takes back the last execution of step 2 or step 3, including moved videos; folders that became
empty are removed, date folders removed while rearranging are created again. If an old name has meanwhile been taken by
another file, the photo keeps the new name – together with its entry in the AI log, so that the tags are never assigned
to a different file. After freeing the name, simply press it again; Fotiqueta remembers across all attempts what has
already been brought back.

If a file no longer exists in its new place (deleted or moved by hand), Fotiqueta names it and takes it out of the undo log
– the other files and earlier steps can still be undone. If only the drive cannot be reached at the moment, the entry
stays for a later attempt.

If the AI log could not be adjusted (locked at that moment, power failure in the middle of renaming), Fotiqueta makes up for
it: with the next plan, the next apply or before the next AI run on that folder. If it reports the error while undoing,
simply press “Undo last change” once more.

**Undo everything …** (in the finish) takes back all runs of this pass, the newest first. If there is another, later
change in the folder, Fotiqueta says that it has to be undone first with “Undo last change”.

If another program is holding a file at that moment (preview in Explorer, a sync program while syncing), renaming, moving and
undoing try again for a few seconds.

> **Tip for synchronised folders (cloud storage, NAS with sync):** after sorting in or undoing, wait until the sync
> program has finished before you start the next run. With moves in quick succession, a sync program put single files
> back in their old place during a trial.
> Alternatively pause syncing for a moment.

**Open log folder** shows in Explorer the folder of this picture folder with the plan, `Konfliktkopien.csv`,
`Nicht_umbenannt.csv`, the list of ticked-off files and all undo logs, also of older renamings and of the actions in the
window “Follow-up”; it is located under `%APPDATA%\Fotiqueta\Dateinamen_Protokolle\<folder name>_<identifier>`.

### Tidy up

The row **Tidy up** is at the very bottom of the page, in every step. All three buttons search first, then show the
number and ask; “Cancel” is preselected, and red means that something is deleted here. While deleting, the bar shows
the progress with the time left; **Pause** and **■ Stop** are below it on the left. Nothing starts here while
“Follow-up” is deleting in the background.

| Button | What goes | What stays | Getting it back |
|---|---|---|---|
| **Clean up old reports …** | older reports and run overviews | the newest report, AI log, folder details | Windows recycle bin |
| **Delete existing tags …** (red) | tags, titles and descriptions of all photos in the picture folder including subfolders – no matter which program they come from or whether they are your own | GPS, place, capture date, albums, people, pets and proofs of origin (Content Credentials) | page “Backups”: each photo is backed up first |
| **Delete all Fotiqueta files …** (red) | everything Fotiqueta has created in the picture folder: reports, overviews, table of contents, AI log, problem photos, folder details | photos and videos including their tags, backups, settings, undo lists | Windows recycle bin |

**Delete existing tags …** is meant for a fresh start: the next run tags these photos again. The confirmation also
says how much space the backup needs. Photos that are only in the cloud stay as they are.

**Delete all Fotiqueta files …** has two consequences: without the AI log all tags count as your own – “Replace
earlier AI tags” no longer works for these photos, and the next run tags them again. Fixed tags, albums and places
from the folder details that are not yet in the photos are lost. In a sync folder (Nextcloud, OneDrive …) the files
are deleted there too.

**Clean up old reports …** in detail: after several runs or model comparisons many CSV reports and run overviews
(`.html`) collect in the picture folder. The button first shows a plan with reasons in the log; after a confirmation
with the number, the files go into the **Windows recycle bin** (can be restored). If there are run overviews, the
confirmation asks **Clean up older** (the newest per folder stays) or **Delete all overviews**; the table of contents
always stays – delete it on its own page ([Table of contents](18_Inhaltsverzeichnis.md)).

| File | What happens |
|---|---|
| Newest evaluation report per folder | stays |
| Older evaluation reports, comparison CSVs (`_Tagging_Vergleich_…`), copies of the comparison overview saved while it was locked | are suggested |
| Older run overviews (`_Tagging_Auswertung_…html`, `_Tagging_Vergleich_…html`) | are suggested (or all of them, depending on the answer) |
| Comparison overview (`_Modellvergleich_Uebersicht.csv`), AI log, problem photos, folder details, table of contents, other CSV and HTML files | always stay |

**Protection with “Clean up old reports …”:** older evaluations in folders without an AI log stay as long as they contain AI tags of a photo that
still exists and that are not recorded anywhere else – Fotiqueta recognises earlier AI tags from them. With an open
journal (interrupted run) all older evaluations stay. The files in `%APPDATA%\Fotiqueta` (settings, libraries, undo
logs) are never touched.

---
