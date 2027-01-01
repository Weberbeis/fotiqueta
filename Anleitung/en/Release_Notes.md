# Fotiqueta – Release notes

[Deutsch](../de/Release_Notes.md) · **English** · [Español](../es/Release_Notes.md)

**Release notes in English start with V26.12.18.** Earlier versions (since the first release V26.11.20) are described
in the [German release notes](../de/Release_Notes.md).

## About this version

**V27.01.01** (released on 01.01.2027) mainly helps you **tidy up duplicate files**: “Follow-up” explains each group, shows the
photos side by side and lets you choose which version stays. The **table of contents** has a page of its own and can
create one file in every subfolder. When **assigning faces and pets**, Fotiqueta responds much faster, and you can zoom
in the large view.

## New in V27.01.01 (compared with V26.12.27)

**Tidying up duplicate files (“Follow-up”)**

- **Rather keep the other version:** below each preview there is **Keep this one …**, and **Keep both** in the middle
  – for several files or whole folders with a right-click.
- **The same photo with different details:** the new group “Same picture” shows both photos side by side with their
  differences. Only photos fully contained in the other one are deleted together. If you like, the tags in the photo
  that stays are deleted so that it is tagged again.
- **Folders and Explorer:** below each preview is the folder as a tree, with “Show in Explorer” – also for the
  original and for whole folders. New is a right-click menu with help and **Delete folder …**.
- **Easier to understand:** the window explains each group and says why an original stays. When deleting many files
  there is a progress bar with the time left; folders that become empty go as well. After each decision the next file
  is already selected.

**“Check folder” and “Clean up folder”**

- **The result of the check is remembered**, also after a restart, and is updated when you delete or tick off files.
  Folders that contain only videos can be checked too.
- **Tidy up in every step:** a row at the very bottom offers “Clean up old reports …” and, new, **Delete existing tags
  …** (with a backup; GPS, place, date, albums, people and pets stay) and **Delete all Fotiqueta files …** (to the
  recycle bin).
- **Options apply to all picture folders** and stay saved. Videos are never moved without you noticing: plan and
  confirmation give their number.
- **Faster:** “Apply” only reads new and changed files again.

**Table of contents on its own page**

- **One file per subfolder**, plus a start page with links to all folders – with thumbnails even for large archives.
  Or one file for everything, as before.
- **Existing** tables of contents are listed: open, update, delete (only the HTML files).
- **Only what has changed is written again** – Nextcloud etc. do not upload unchanged files once more.
- **A run no longer writes one.** It used to replace a version with pictures by one without; the run overview stays.

**Fotiqueta’s files are at the top of the folder**

- The table of contents and the AI log now start with “_” too (`_Fotiqueta_KI_Tags.json`). Existing files remain valid; they
  are renamed by the next run or with “Clean up file names”. Older versions of Fotiqueta do not know the new name – please
  use the same version on all PCs.

**Assigning faces and pets**

- **“Ignore”, “Confirm” and the other decisions respond much faster**, especially with thousands of open faces. Fotiqueta shows
  “Applying …” at once and then what was done, for example “✓ 1× ignored”. Clicks made during a longer wait no longer hit the
  next face.
- **Large view with zoom:** mouse wheel or keys −, +, 0; hold the mouse button to move the view. It now always comes
  to the front.
- **Easier to recognise:** larger pictures, the similarity as a badge in the picture, coloured frames for each state.
  If a suggestion has changed, “1 different name … – show” leads straight to it.
- **Select certain ones** selects only the certain suggestions of a group.
- **Steadier:** the buttons on the right stay in place.
- **Writing names** can be paused and stopped and shows the time left. While something is running, the buttons of the
  pages “Faces” and “Pets” are grey.

**Other changes**

- **“Technology & system”:** below “Tag language follows the app language” it now says how to choose another language for the tags; a click
  takes you straight there.

**Fixed**

- In the tag editor, the picture size (“Small”, “Medium”) and the hint line below the pictures were cut off at the
  normal window size.
- “Other name …” and “New name …” opened invisibly when the large view was minimised.
- The window could get stuck while building “Clean up folder”.
- “Clean up folder” got a scroll bar while a task was running.
- Hints on hovering were missing in some places, e.g. for “Confirm”.
- “Backups” stayed empty if you opened the page during a task; the number on the left is now grey and explains itself
  on hovering.
- If files were locked only briefly (e.g. by synchronisation), Fotiqueta gave up too early for the comparison overview,
  the libraries, the tag editor and when reloading the sample photos.
- **Accented letters from other programs:** some older programs write description, title and place into the IPTC field
  without stating the character set. When Fotiqueta then wrote to such a photo, accented letters there became unreadable
  (“Gr?ße”), or a keyword was added as “KÃ¶ln”. Now all texts are kept.

**Manual:** part 12 explains with a graphic which of the identical files stays. Part 18 is new (table of contents).

## About V26.12.27

**V26.12.27** (released on 27.12.2026) makes **backing up and undoing more reliable**. It is based on a review of the
whole program in which Fotiqueta was deliberately disturbed or stopped at every point in many hundreds of runs. No
photo was lost; fixed are the cases in which undo got stuck or the AI log no longer matched the photos.

## New in V26.12.27 (compared with V26.12.22)

- **“Clean up folder” – undo no longer gets stuck:** if a renamed or sorted file had been deleted in the meantime,
  earlier steps could no longer be undone. Fotiqueta now names such files and continues with the others.
- **AI log after an interruption:** if “Clean up folder” ended in the middle of renaming (power failure, crash) or the
  AI log was locked at that moment, Fotiqueta brings the entries up to date with the next plan, the next apply or before
  the next AI run on that folder. The AI tags thus stay assigned to the right photos. If it does not work while undoing,
  a second click is enough.
- **“Backups” – single backup deleted:** the run can still be undone. Photos without a backup stay as they are and are
  reported; older runs are no longer locked. Deleted backups no longer appear in the list with “0 bytes”.
- **Better protected against power failure:** before Fotiqueta changes a photo, its backup is firmly stored on the disk.
  Videos that move to another drive are deleted from their old place only when the copy is firmly stored there –
  otherwise the original stays and Fotiqueta reports it.
- **Clear message at the start of a run:** if the AI log is locked at the moment (e.g. by a sync program), Fotiqueta says
  so instead of showing an error text. The photos stay untouched.
- **“Technology & system”:** the card “Reset” is white like the others; only the button is red.

## About V26.12.22

**V26.12.22** (released on 22.12.2026) above all fixes a **crash of the tag editor with very large folders** (tens
of thousands of photos “with subfolders”). In addition there is “View duplicates …” directly from “Check folder”, a
tidy start of “Follow-up” and the button **“Sync with cloud …”**, which opens Fotiqueta Albums with the folder –
together with the new version of Fotiqueta Albums released at the same time. The manual now shows how to find tagged
photos with Explorer, Everything, XnView MP, Total Commander, Directory Opus and digiKam.

## New in V26.12.22 (compared with V26.12.20)

- **The tag editor no longer crashes with very large folders:** with tens of thousands of photos “with subfolders”,
  Fotiqueta closed after a few minutes (“Fotiqueta.exe has stopped working”). The reason was a Windows limit for images
  shown at the same time. The tag editor and the window “Assign faces” now keep only the preview images around the
  visible part; when you scroll on, they appear shortly afterwards. Photos were never at risk – reading only reads.
- **“Check folder” → “View duplicates …”:** the button takes over the pairs found and opens “Follow-up” at
  “Duplicates” right away – without a second search. In the assistant “Clean up folder”, step 1 is then done.
- **“Follow-up” starts tidy:** the groups are collapsed, no file is selected, and the right side shows an overview of
  the groups with their number.
- **“Sync with cloud …”:** in the window “Albums” the new button opens Fotiqueta Albums with the tag editor’s folder;
  the other way round, Fotiqueta Albums opens the tag editor. Fotiqueta hands over only the folder and never receives
  credentials. If both programs write to photos at the same time, one waits for the other.
  **This needs the new version of Fotiqueta Albums released at the same time** – an older one only starts, without
  taking over the folder.
- **Linked folders:** if the photo folder contains a link (junction) to another folder, the AI run, “Clean up folder”
  and the tag editor no longer search that other folder as well.
- **Manual:** new section “Searching with other programs” (part 13) – tested with Explorer, Everything, XnView MP,
  Total Commander, Directory Opus and digiKam.
- Smaller fixes, e.g. headings of English messages with “can't”/“don't”.

## About V26.12.20

**V26.12.20** (released on 20.12.2026) turns **tidying up before tagging** into a guided procedure: “Clean up
folder” is now an **assistant** with a checklist – find duplicates, clean up file names, build the folder structure,
look at what is left –, deletes empty folders if you wish and undoes the whole run with “Undo everything …”. Many
duplicates go to the recycle bin with one click. Wherever Fotiqueta works for a longer time, there is now **pause and
resume** – for example to save battery on a laptop. Plus a tidier header, “Technology & system” as cards with access to
**Fotiqueta Albums**, and many bug fixes after a review of the whole program.

## New in V26.12.20 (compared with V26.12.18)

- **“Clean up folder” as a guided assistant:** The page now leads you step by step: 1 Find duplicates, 2 Clean up
  file names, 3 Build folder structure, 4 Look at what is left, Finish. A checklist on the left shows what is done and
  what each step changed, with the chosen options below it; the right side always shows only the current step with its
  plan. At the end, “Undo everything …” undoes the whole run, and “Clean up old reports …” tidies up. Fotiqueta
  remembers the progress for each picture folder. The choice for videos now exists only once, in “Build folder
  structure”; renaming only renames videos.
- **Delete empty folders:** “Build folder structure” has the checkbox “Delete empty folders” (on by default). It
  then deletes all empty folders in the picture folder – including those that were already empty, those with their own
  name and those containing only “Thumbs.db” (a folder with “desktop.ini” stays). The plan lists them first, “Undo last change” creates
  them again. This also works when there is nothing to sort in.
- **Follow-up separates photos and videos:** duplicate photos and duplicate videos are listed as separate groups.
  For videos it says “Video” instead of “Photo”, shows a hint on how to play it instead of “no preview possible”,
  and the length. “Why is this listed?” now explains whether the file comes from “Find duplicates” or from “Build
  folder structure”; after “Find duplicates” the window no longer says “No lists yet”.
- **“What's new” in your language:** The “What's new” link at the top right now opens the release notes in the
  program language (German, English or Spanish); if there is no version in that language, the German one.
- **Pause – the same everywhere:** On the left there is ▶ Start; while working it turns into “Pause”, then into
  ▶ Resume; on the right there is always ■ Stop. This applies to the AI run, “Check folder”, “Find duplicates” and
  searching and learning faces and pets. Fotiqueta stops before the next file and continues there – handy for saving
  battery on a laptop or freeing the graphics card for a while. The pause does not count towards the remaining time.
  While paused, the whole sidebar entry is yellow, and “Resume” and “Stop” appear next to the status line – so from any
  page you can see where you paused.
- **Question when closing:** If a task is still running, Fotiqueta names it and asks when you close the window
  (“Cancel and close” or “Keep running”).
- **Header rearranged:** ExifTool and the links Manual, What's new and Updates are at the top next to the picture
  folder, the AI badge at the bottom next to the AI model. On pages that need no AI, the “AI model” row is grey.
- **“Tag photos”:** The buttons “Tag editor” and “Assign faces” are gone from the button bar – both are in the sidebar
  on the left.
- **“Check folder” faster and more accurate:** The status line shows “part 1 of 3” and a remaining time based on the
  amount of data (large videos take longer) that no longer gets stuck at “almost done”. Fotiqueta reads newer phone
  photos up to six times faster.
- **“Find duplicates”:** The question names the subfolders that are searched, and during the search it shows how many
  possible duplicates are being compared. If an identical video is already in the “Videos” folder, it is no longer
  placed next to it as “…_1” when sorting, but shown as a duplicate in “Follow-up”.
- **“Clean up folder” assistant refined:** later steps only after the earlier ones; “Create plan” at the top of the plan
  box, the result as a coloured badge naming the next step instead of separate messages; at the bottom only Back, Next
  and Skip step. If duplicates are still open, “Follow-up …” is highlighted in blue. The finish shows the total, “Delete empty
  folders now?” shows the folders, and “Open plan” lists them too.
- **Follow-up: all duplicates at once:** When a group or a folder is selected, “Move all … duplicates to the recycle
  bin …” moves them all in one go (in the background, can be paused); Ctrl+A selects all. A list
  `Papierkorb_<time>.csv` records what was moved.
- **“Technology & system” tidied up:** The lower part now consists of cards with a short sentence and their buttons
  (Language, Starting Fotiqueta, Moving to a new computer, Back up settings, Sample photos); “Reset” is shown in red
  across the full width. New is the **Fotiqueta Albums** card: “Open” starts the program; if it is not installed yet,
  “Install …” leads to the download page.
- **Bugs fixed** after a review of the whole program, among them: learning no longer forgets faces outside the
  library, face-region details written by other programs are kept, and a locked settings file is never overwritten
  without a copy.

## About V26.12.18

**V26.12.18** (released on 18.12.2026) arranges Fotiqueta **in the order of the work**: the sidebar leads from
ORGANIZING (Check folder, Clean up folder, Folder details) via RECOGNITION (Tag photos, Faces, Pets) to FOLLOW-UP
(Edit tags, Albums), with a number and a green ✓ for each step. **Albums** are tags in the file and so stay with
the photos in any photo manager. “Check folder” and “Find duplicates” show before tagging what needs tidying up;
the **run overview** and the **table of contents** show afterwards what is in the photos. With **Nextcloud**, changes
now reliably reach the server, and the separate program **Fotiqueta Albums** turns the album tags into real Nextcloud
albums. Plus **sample photos** to try things out and a new program icon.

## New in V26.12.18 (compared with V26.12.08)

### The most important points

- **Sidebar in the order of the work:** ORGANIZING (Check folder, Clean up folder, Folder details) → RECOGNITION
  (Tag photos, Faces, Pets) → FOLLOW-UP (Edit tags, Albums) – with a number and a green ✓ for each step.
- **Folder details** as a page and a window of their own, with a folder tree.
- **Tag editor redesigned:** tags as chips, progress while reading, number of photos in the folder tree.
- **Select the AI instead of “Check”:** LM Studio, Ollama or without AI, right at the top.
- **Sample photos** to try everything out safely – downloaded with one click.
- **Run overview:** after each run you see at a glance which tags and descriptions were in the photos before and
  after – with problem photos and a summary, as a window and as an HTML file.
- **Albums that stay:** an album is a tag in the file (“Album/Italy 2024”) – every photo manager sees it, even after
  switching programs. Own page “Albums” under FOLLOW-UP; assign in the tag editor or for whole folders, export as a copy.
- **Check folder and find duplicates:** see before tagging what needs tidying up.
- **Nextcloud:** changes to the photos reliably reach the server; Fotiqueta Albums turns the album tags into real
  Nextcloud albums.

### New and improved

- **New icon:** the label in the program icon is now white and drawn more boldly – in the same style as the icon of
  Fotiqueta Albums, so the two programs are easy to tell apart in the taskbar and Start menu.
- **Warnings in yellow:** notes such as “1 photo missing”, warning lines in the log, “still open” in “Clean up folder”
  and “check” for faces are now yellow like all notes – no more orange.
- **Renaming in Fotiqueta Albums:** runs in which Fotiqueta Albums renamed an album also in Nextcloud or in the folder
  details are not undone by Fotiqueta; it refers you to Fotiqueta Albums – otherwise only the photos would go back and
  the names would no longer match.
- **Open changes at a glance:** a yellow “!” in the sidebar next to “Albums” and “Folder details” shows that saved
  details are not yet in all photos – for example an album that was taken out. It disappears as soon as they are
  written, with “Write into photos …” or in the next run. After “Undo” it appears again if the details are then
  missing in the photos.
- **Look for faces and pets at the same time:** the check boxes are now also directly in “Tag photos” under “Run” –
  the same settings as on the pages “Faces” and “Pets”.
- **New: “Check folder”** – at the very top of the sidebar: Fotiqueta reads the folder before tagging and recommends
  what to do first: duplicate photos (also identical pictures with different details), file names, photos without GPS
  and without a place, tags. For identical pictures it says what is different, and “View in tag editor” shows just
  these photos.
- **Start menu:** Fotiqueta can be added to the Start menu – asked at the first start, later under “Technology &
  system”. One button each creates and removes the Start menu entry and the desktop shortcut.
- **Keywords only in IPTC:** if a photo had keywords only in the IPTC field, they are kept when albums, people and
  animals are assigned, and they can be deleted one by one in the tag editor.
- **Duplicates even after tagging:** two identical JPEG photos also count as duplicates if both received the same tags
  one after the other.
- **Free space:** the page “Backups” shows the free space on the drive as well as the space used.
- **Locked files:** if a file is briefly locked (virus scanner, synchronising), Fotiqueta reports it and overwrites
  nothing; when several runs are undone, the right order is kept.
- **Sidebar:** a blue “…” shows where work is going on.
- **Nextcloud albums:** the separate program Fotiqueta Albums (https://github.com/Weberbeis/fotiqueta-albums) syncs the
  album tags with the albums in Nextcloud. It is not part of Fotiqueta.
- **Message at the end of a run:** after you have looked at the problem photos it shows only the open ones; when all
  are ticked off, it is done.
- **Protected pasting:** if a whole web page lands in an input field by mistake, Fotiqueta does not paste it and says
  why. Dialogs are never taller than the screen any more, their buttons are always within reach.
- **Calmer progress bar:** during the face and animal search at the end of a run, the bar fills up once evenly instead
  of jumping back and forth.
- **Saving folder details:** if you typed an album or a tag and clicked “Save” right away, the click was sometimes
  lost – the button slipped away under the mouse. Fixed.
- **AI model only with a connection:** if LM Studio or Ollama cannot be reached, the model field is empty instead of
  showing a model that nobody can deliver at the moment. Your choice is remembered and comes back with the connection.
- **Plan always matches the selection:** if you change the selection in “Clean up folder” after creating a plan,
  “Open plan” and running it are locked, and a note next to it says that the plan has to be created again.
- **Videos into a folder of their own:** “Clean up folder” can now also take videos out of the picture folder
  altogether – into a folder of their own outside it (suggested: “Videos” next to the picture folder, also on another
  drive), with the same subfolders as the photos. So large videos no longer travel along when the photos are copied,
  backed up or synchronised. As always: first the plan, then run it; the file date is kept, “Undo last change” brings
  everything back. The video of a live photo stays with the photo. “Build folder structure” can also put the videos
  into this folder – there in the same structure as the photos (e.g. “Videos\2023\03”); the folder can be chosen in
  both steps and applies to both.
- **Build folder structure inside a date folder:** if the picture folder itself is already “2026\12”, matching photos
  stay where they are – until now another “2026\12” was created inside it.
- **Build folder structure recognises duplicates:** if the same file (identical byte for byte) is already in the target
  folder, it is no longer put next to it as a second copy with “_1”. It stays where it is and appears in “Follow-up”
  with its counterpart next to it – from there it can go to the recycle bin.
- **Follow-up – Move to date folder:** if a photo is in a date folder that does not match its capture date,
  “Follow-up” shows the right folder and moves it there at the click of a button (the folder is created if needed, the
  video of a live photo goes along). If the file name gives another date, you decide which folder is right. “Undo last
  change” brings everything back.
- **Find duplicates:** new button in step 2 of “Clean up folder”. Finds photos and videos that are identical byte for
  byte – only in the same folder (e.g. “IMG_1234.jpg” and “IMG_1234_1.jpg”) or across folders too. The file without
  “_1”, “(2)” or “- Copy” in its name stays; the others appear in “Follow-up” in the new group “Duplicates” with the
  identical file next to them. The search itself changes nothing.
- **Progress for the structure plan:** while the plan is created (also the file name plan), Fotiqueta shows how many
  capture dates have been read and roughly how long it will still take – with large folders you can see that it is
  moving on.
- **Nextcloud:** in folders synchronised by the Nextcloud client, Fotiqueta moves the file date by one second if a change
  leaves the file the same size (e.g. a tag swapped for one of the same length) – alternately forwards and back, so it
  always stays at the capture date. Otherwise Nextcloud would never upload such changes. In all other cases the file
  date stays unchanged as before.
- **Table of contents:** next to the run overview (“What did this run do?”) there is now the table of contents (“What
  is in my photos now?”): one HTML file per folder with all tags, descriptions, people, pets, albums and places, plus
  the photos without tags and the photos per album. It is created at the end of every run – also with “Analyse only” –
  and at any time in the tag editor with “Table of contents …”. It always shows the current state, also after changes
  in the tag editor.
- **Run overnight:** if the computer was shut down after a run, Fotiqueta shows the summary that otherwise comes at the
  end of the run once at the next start – with “The last run finished tonight at 03:12”, result, backup, “View problem
  photos” and “View overview”. So the result of a long run is not lost in the morning.
- **Fewer skipped photos:** if the AI gives too few tags (often with scenes with people), Fotiqueta asks once more. If
  that is still not enough, description and tags are written anyway and the photo is reported under “Problem photos” –
  until now the photo stayed without any description. Photos with earlier AI tags stay unchanged, so that these are
  not replaced by fewer new ones.
- **Albums as tags:** albums are no longer only in the database of one program, but a tag “Album/Name” in the file –
  readable for digiKam, Lightroom and every photo manager that reads keywords. A photo can be in any number of albums
  and stays where it is. In the tag editor, “Albums …” opens a small window: add or take out selected photos, show the
  photos of an album and “Export album …” – the photos are put as a copy into a folder of their own (target chosen
  each time, suggested is the Downloads folder), e.g. for a photo book. The folder details have a field “Albums”: every
  photo in the folder and all subfolders goes into these albums in the next run (or with “Into all photos …” in the
  tag editor). Albums are protected like people: no AI run and no “Replace all tags” takes them out. **Sub-albums** for
  several trips to the same place: “Venezuela/2019” becomes “Venezuela › Venezuela 2019” (at most three levels) – every
  keyword stays unique even without the tree, and “Venezuela” finds all trips.
- **Run overview:** at the end of every run, “View overview” (on the page “Tag photos” the button “Run overview”) shows
  clearly what the run changed: at the top a summary of all photos and the problem photos (the most frequent new tags
  separated by content and places), below that, for each photo, tags and description before and after – new tags
  green, removed ones red and struck through. For each photo: open it, show it in Explorer or open it right away in the
  tag editor. The same overview is saved as an HTML file next to the CSV report (to keep, print or save as PDF), with
  thumbnails if you like. Switch it on and off under “Tag photos › Run › Procedure”; old overviews are tidied up by
  “Clean up folder › Clean up old reports …” – only the older ones (the newest per folder stays) or all.
- **Sidebar:** the groups follow the work – ORGANIZING, RECOGNITION, FOLLOW-UP, TOOLS, SYSTEM. Each step shows where you
  are: a number for what is still open (e.g. photos not yet tagged, files to rename), a green ✓ when it is done for the
  picture folder. Without AI, “Tag photos” is greyed out.
- **Folder details** (until now “Fixed tags & place per folder”): a page of its own in the sidebar that opens a window
  of its own right away – on the left the folder tree (● = folder with details), in the middle fixed tags as chips and
  the place for photos without GPS, on the right all saved details. The name is now the same everywhere.
- **Edit tags:** the sidebar entry opens the tag editor directly. The tags of the selection are shown as chips (dark =
  in all photos, light = only in some, × removes), selected chips are clearly highlighted. The description is in a
  light blue field with “✎ change here”; the place appears as one line, the fields open with “Change place …”.
- **Reading large folders:** the tag editor shows progress, count and “Stop reading”; the first photos appear while
  reading is still going on. From 2,000 photos with subfolders it asks first. The folder tree gives the number of
  photos per folder.
- **Select the AI:** the button next to the AI model is called “Select …” and opens a small dialog: LM Studio, Ollama or
  without AI, below it the model. Without AI the top of the window says “Without AI – no model needed”.
- **Windows of their own** (tag editor, folder details, assign faces/animals, problem photos, follow-up) open exactly
  over the main window in the same size; when they are closed, the main window is in front again.
- **Input fields for content** (tags, description, place) are light blue and marked with ✎; the tag chips are also in
  problem photos and follow-up.
- **Buttons** give visible feedback when clicked, without a frame staying behind afterwards.
- **Sample photos:** under “Technology & system › Program”, 42 photos without people and without tags can be
  downloaded (about 42 MB, with checksum) and chosen as the picture folder right away – and deleted again later.
- **Texts:** notes no longer name a particular cloud storage, but speak generally of cloud and sync folders or NAS.
  The example fish in texts and the manual is now the tuna.
- **Manual:** part 06 is called “Edit tags and folder details”; the manual always describes the current version and
  no longer gives a version number.
- **Messages stay open:** at the end of a run, the overview, the table of contents or the problem photos can be viewed
  one after the other – only “OK” closes the message.
- **Abbreviations:** if the description says “IPTV”, the tag is also “IPTV” (until now “Iptv”).
- **Log:** after a task it folds up again if the page could not be seen in full otherwise.
- **Enough space for the backup?** Before the start, Fotiqueta estimates the space the backup needs and warns if it is
  not enough – with the option to choose another backup folder right away. If space runs short while writing,
  Fotiqueta stops and leaves 2 GB free. No photo is changed without a backup.
- **Folder details after “Undo”:** the final message says which details stay saved and are written again in the next
  run.
- **More reliable (external review of the program):** backups of photos on a NAS can be restored; albums removed from
  photos no longer reappear in other fields; person tags are written like pet names and take upper and lower case
  into account; the face and animal search skip hidden recycle bin and backup folders; running exports are finished
  when the program is closed; the mouse wheel keeps working everywhere after the list of folder details, also with a
  touchpad. If an album is taken out of the folder details, its sub-albums go with it (otherwise the photo would still
  be under the album).
- **Clean up folder:** if a plan cannot be created (e.g. because the previous one is still open in a spreadsheet
  program), Fotiqueta says so – and no longer offers the old plan to run.
- **Place for the AI:** if you like, the AI learns the place from the GPS data before the analysis and can name more
  precisely what is shown (default; switchable “before the AI / after the AI” under “Run › Location data”).
- **Status values:** new order; what changes during the run is highlighted in blue, and “Still to do” lights up green
  briefly for each photo.
- **Folder details:** photos that the AI leaves out (e.g. completely blurred) also get album, fixed tags and place of
  the folder.
- **Messages:** notes, errors and yes/no questions appear in the style of the program instead of as Windows windows.
- **Writing folder details – more reliable:** “Write into photos …” and the run now do the same in every case: after
  fixed tags have been written, the AI tags stay replaceable, a sub-album that a subfolder further down asks for stays
  in the photo, and what was taken out in subfolders comes out too. The yellow “!” disappears exactly when everything
  really is in the photos. If the file with the folder details is locked or damaged at the moment, the run no longer
  takes fixed tags out of the photos.
- **Run overview:** also shows what photos without AI tags got from the folder details, and albums that were taken out.
- **End of a run:** if the CSV report cannot be saved (network drive gone, disk full), a note appears; the table of
  contents and the comparison overview are created anyway.
- **Up-to-date components:** ExifTool 13.68 (before 13.66), Python 3.14.11 (before 3.14.10) and openai 3.73.0 (before
  3.65.0); the other packages (numpy, onnxruntime, Pillow, geopy, PyInstaller) were already up to date.

## Earlier versions

V26.11.20 to V26.12.08 are described in the [German release notes](../de/Release_Notes.md).
