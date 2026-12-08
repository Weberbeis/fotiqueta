# Fotiqueta – Clean up folder

*Part 12 of the manual · Version: V26.12.08 · back to the [overview](00_Uebersicht.md)*

## Page “Clean up folder”

Best done **before** the first tagging and before searching for faces and pets: first tidy up the names, then look at
what is left, finally build the folder structure. Every step first creates a **plan** (changes nothing) and then
carries it out after a confirmation; everything can be undone. On the first start and before tagging a new folder with
untidy names, Fotiqueta reminds you of it. If photos already have face or pet data, it warns before renaming. The page
has its own log at the bottom; the “?” at the steps explain them briefly.

> **Tip:** try it on a **copy** of the folder the first time.

### Step 1 – Clean up file names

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
| Sync conflict copies are not renamed, only listed – to be resolved in the window “Follow-up” (step 2) | `Photo (# Name clash … #).jpg`, `Photo (conflicted copy 2026-01-13 …).jpg`, `Photo.sync-conflict-…jpg` |

**Special characters:** apart from spaces and the counters, everything stays as it is – umlauts, ß, accents, `&`, `,`,
`'`, `+`, `-`, `.`, `!` and brackets with text. Example: `Grüße aus Musterdorf.jpg` →
`Grüße_aus_Musterdorf.jpg`. That is no problem for Windows, OneDrive and photo managers.

Two tick boxes extend step 1:

| Tick box | Effect |
|---|---|
| **Plain camera names by capture date** | `IMG_4201.jpg` → `IMG_20230319_075421.jpg` (as with Android photos). Only names that consist **entirely** of a camera number (`IMG_1234`, `DSC_1234`, `DSCF1234`, `P1010001` …) – own names like `Holiday_Crete_12` stay. Only single photos (JPG, JPEG, HEIC); **burst photos** (several photos in the same second) and **Live Photos** (video of the same name next to it) stay, as do photos without a capture date. A **copy** follows its original: `DSC08425 - Kopie.jpg` becomes `IMG_…_Kopie.jpg`. |
| **Move videos into a subfolder “Videos” next to their photos** | `Holiday\clip.mp4` → `Holiday\Videos\clip.mp4`. Videos already in a folder “Videos” and videos of Live Photos stay where they are. Plan, confirmation and result mention the moving explicitly. |

**New CSV reports** start with “_” (`_Tagging_Auswertung_…`, `_Tagging_Vergleich_…`, `_Modellvergleich_Uebersicht.csv`)
and appear before the photos in Explorer when sorted by name. Step 1 also renames older reports without “_” as long as
**“Name old CSV reports with “_” at the front”** is ticked at the bottom (default).

Buttons: **Create plan** (changes nothing, reports the number), **Open plan** (CSV with old and new name, reason and –
if a name was already taken – whether both files are **byte-identical**), **Run plan** (with confirmation). The AI log
and the list of problem photos are switched to the new names automatically (backed up beforehand) – also those in parent
folders, if you tagged via a higher folder earlier and now only clean up a subfolder. Renamings whose target only just
becomes free (e.g. `IMG_0001 (1).jpg` → `IMG_0001.jpg` while `IMG_0001.jpg` is renamed by date) succeed regardless of the
order.

### Step 2 – Look at what is left

After “Create plan” (step 1) or “Create structure plan” (step 3), step 2 shows what is **not** renamed or sorted in
automatically: **sync conflict copies**, **burst photos**, **Live Photos**, **photos without a capture date** (also an
impossible date like month or day “00” from cameras with a wrong clock) and copies whose original stays. The orange chip
says how many there are of each kind – only files that still exist and that you have not ticked off are counted; when
everything is done, it turns green.

**Follow-up …** (or a click on the chip) opens the window of the same name – with it you deal with everything in one
click, without list and Explorer. **Open list** still shows the remaining photos as a CSV.

### Window “Follow-up”

On the left the files are grouped by **kind**, below that the **folders as a tree** (levels with only one subfolder are
merged, e.g. `2026\12`); at the top they can be filtered by kind. Conflict copies
appear briefly as “original name · name clash on 13/01/2026”. A click on a file shows the **preview** on the right – for
conflict copies copy and original side by side – and below it the **findings**:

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

- **Checklist:** picture content, picture size, file size, capture date, tags, description, place, people and rating,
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
`.sync-conflict-…`. The copies of OneDrive (name of the computer appended, e.g. `Photo-PC.jpg`) cannot be reliably told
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
folder”, step 3), the window shows the date – put the photo into the matching folder by hand, or tick it off if it is
right as it is.

**Undo:** get deleted files back from the **Windows recycle bin**. **Undo last change** (at the bottom of the page)
takes back renamings – each action separately, the newest first; AI log and problem photos are switched as when
renaming. With “Keep copy instead of original” there are two steps: undo the renaming and restore the original from the
recycle bin. While an operation is running, the window changes nothing.

### Step 3 – Build folder structure

Sorts **loose** photos and videos directly in the picture folder into date folders by their capture date. The choice
**Folders:** sets the depth:

| Folders | Example |
|---|---|
| **YYYY** | one folder per year: `2024` |
| **YYYY\MM** (default) | year, with one folder per month inside: `2024\07` |
| **YYYY\MM\DD** | year and month, with one folder per day inside: `2024\07\15` |

The choice is not saved – after a restart it is back on YYYY\MM. Folders with their own name (e.g. “2016-06-18
Outing”) and their contents stay unchanged. Without a capture date the file stays where it is (the file date is
deliberately not used) and appears in the list of step 2. Photos that are already sorted correctly are not touched.

| Videos | Effect |
|---|---|
| **with the photos (…\Videos)** (default) | The video goes into the subfolder “Videos” of its date folder, next to the photos. |
| **leave alone** | Videos stay where they are. |

The video of a **Live Photo** always stays with the photo in both cases (same folder, same name).

**Changing the depth later:** a structure that has already been built can be rearranged, e.g. from `YYYY\MM` to
`YYYY\MM\DD` or back. For this, step 3 also rearranges existing **date folders** (`YYYY` directly in the picture folder,
in it `MM`, in it `DD`, each with “Videos”) – but only if their name matches the photos in them: at least 80 % of the
photos and videos with a capture date must belong to the folder name. A folder “2020” full of scanned photos from 2015
therefore stays, as does an “08” directly in the picture folder; the output names such folders. Single photos with a
different date in a matching folder stay where they are and appear in step 2. A date folder that has
**[fixed tags & place](04_Fotos_taggen.md)** always stays – these details only apply to it.

The confirmation says how many files from existing date folders are rearranged. Date folders that become empty are
removed (even if OneDrive has marked them read-only); undo creates them again. The AI log and the list of problem photos
move along: an entry always ends up where Fotiqueta looks for it in the next run – if needed in a new AI log in the
picture folder. The result reads “Sorted in: 142”, when undoing “Brought back: 142”.

If there is nothing to sort, the message gives the reason – e.g. that the photos are only in subfolders with their own
names or that loose photos have no capture date.

Buttons: **Create structure plan** (changes nothing), **Open plan**, **Build folder structure** (with confirmation).

### Undo & clean up

**Undo last change** takes back the last execution of step 1 or step 3, including moved videos; folders that became
empty are removed, date folders removed while rearranging are created again. If an old name has meanwhile been taken by
another file, the photo keeps the new name – together with its entry in the AI log, so that the tags are never assigned
to a different file. After freeing the name, simply press it again; Fotiqueta remembers across all attempts what has
already been brought back.

If another program is holding a file at that moment (preview in Explorer, OneDrive while syncing), renaming, moving and
undoing try again for a few seconds.

> **Tip for OneDrive folders:** after sorting in or undoing, wait until OneDrive has finished syncing before you start
> the next run. With moves in quick succession, OneDrive put single files back in their old place during a trial.
> Alternatively pause syncing for a moment.

**Open log folder** shows in Explorer the folder of this picture folder with the plan, `Konfliktkopien.csv`,
`Nicht_umbenannt.csv`, the list of ticked-off files and all undo logs, also of older renamings and of the actions in the
window “Follow-up”; it is located under `%APPDATA%\Fotiqueta\Dateinamen_Protokolle\<folder name>_<identifier>`.

**Clean up old reports …:** after several runs or model comparisons many CSV reports collect in the picture folder. The
button searches the picture folder and all subfolders and first shows a plan with reasons in the log; after a
confirmation with the number, the files go into the **Windows recycle bin** (can be restored).

| File | What happens |
|---|---|
| Newest evaluation report per folder | stays |
| Older evaluation reports, comparison CSVs (`_Tagging_Vergleich_…`), copies of the comparison overview saved while it was locked | are suggested |
| Comparison overview (`_Modellvergleich_Uebersicht.csv`), AI log, problem photos, fixed tags & place per folder, other CSV files | always stay |

**Protection:** older evaluations in folders without an AI log stay as long as they contain AI tags of a photo that
still exists and that are not recorded anywhere else – Fotiqueta recognises earlier AI tags from them. With an open
journal (interrupted run) all older evaluations stay. The files in `%APPDATA%\Fotiqueta` (settings, libraries, undo
logs) are never touched.

---
