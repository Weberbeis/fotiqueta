# Fotiqueta – Interface

*Part 03 of the manual · back to the [overview](00_Uebersicht.md)*

## The interface – overview

The window has three parts: at the top the **header** (picture folder, AI model, status), on the left the **sidebar**
and on the right the chosen **page**. The sidebar follows the workflow – organize first, then recognise, then follow up:

| Group | Page | What for | Chip |
|---|---|---|---|
| **ORGANIZING** | **Check folder** | Before tagging: what needs doing? Duplicate photos, file names, missing place, tags – with a recommendation, changes nothing ([Check folder](12_Ordner_bereinigen.md)). | Number of open items after the check; ✓ when nothing is open. |
| | **Clean up folder** | Tidy up file names, build the folder structure `YYYY\MM` ([Clean up folder](12_Ordner_bereinigen.md)). | Number of files that would still have to be renamed (plus leftovers); ✓ when nothing is left to do. |
| | **Folder details** | Fixed tags, albums and place per folder – opens the window “Folder details” right away ([Folder details](06_Tag_Editor.md)). | ✓ as soon as details are saved (this step is optional). |
| **RECOGNITION** | **Tag photos** | Choose the mode, check options, start the run – with four sub-tabs ([Tag photos](04_Fotos_taggen.md)). Greyed out without AI. | Number of photos not tagged yet; ✓ when all are tagged. |
| | **Faces** | Learn named faces, find faces, confirm suggestions ([Faces & pets](05_Gesichter.md)). | Open faces in the picture folder; ✓ when everything is searched and assigned. |
| | **Pets** | Find dogs and cats, name and recognise your own pets ([Faces & pets](05_Gesichter.md)). | Open animals; ✓ as with faces. |
| **FOLLOW-UP** | **Edit tags** | Opens the tag editor right away: edit tags, description and place of many photos by hand ([Edit tags](06_Tag_Editor.md)). | – |
| | **Albums** | Albums as a tag in the file: sort single photos into albums, albums for whole folders ([Albums](17_Alben.md)). | Number of different albums from the folder details; yellow **!** as long as a change is not yet in all photos. |
| | **Table of contents** | HTML files for the browser: what is in the photos, per subfolder or for all together ([Table of contents](18_Inhaltsverzeichnis.md)). | – |
| **TOOLS** | **Backups** | Restore runs and single photos ([Backups](11_Sicherungen.md)). | Runs that can still be undone. |
| **SYSTEM** | **Technology & system** | One-time settings: AI server, model parameters, paths, program (language, saving, moving, sample photos, Fotiqueta Albums, resetting) ([AI & context, models, technology](10_KI.md)). | – |

The chips in the sidebar show where you are in the workflow: a **number** for what is still open, a green **✓** when
the step is done for the picture folder, and a yellow **!** at “Folder details” and “Albums” as long as saved details
are not yet in all photos. It stays even after a restart until they are written with **Write into photos …** or in the
next run. A blue **…** marks the place where Fotiqueta is working at the moment; afterwards the status appears again. If a task is **paused**, its whole entry turns yellow and
shows the pause symbol – so from any page you can see where you paused (see “Start, pause and stop” below).

Every page starts with an icon, a title and a line saying what it is for. Next to it **“Help for this page ↗”** opens the
matching part of this manual – as does the **F1** key – in the app language. Under “Tag photos” the help follows the
chosen sub-tab. If the manual is missing next to the app, the version on GitHub opens.

**General use:**

- A **tooltip** appears for every setting when the mouse is over it – also over the label. A **“?”** next to an option
  explains it in more detail.
- What cannot work in the chosen mode is **greyed out** (the value is kept), e.g. “Comparison mode: label” in a normal
  run, or all AI fields if “Without AI” is chosen.
- **Input fields for content** – tags, description, place – are light blue and marked with a pencil **✎**: this is
  where you type something that goes into the photos.
- **Own windows** (tag editor, folder details, assign faces or animals, problem photos, run overview, follow-up) open
  exactly over the main window, in the same size (maximised if the main window is maximised). When closing, the main
  window is in front again. Each of these windows exists only once – calling it again brings it to the front. **Tag
  editor and folder details** are never open at the same time: opening one closes the other (asking first if there are
  unsaved entries) – so nothing can be changed in two places at once.
- **Buttons** highlight the possible action (blue or dark green). If a click would change nothing – e.g. “Save” right
  after saving – the button is grey.
- **Pasting is protected:** Fotiqueta pastes at most 100 characters per tag, place or name. If the copied text is longer – a
  whole page, for example – nothing is pasted, and a message says why.
- Grey fields without a border (e.g. “Libraries”) only show something and cannot be changed.
- Settings apply immediately and are saved per Windows user – there is no “Save” button.
- Sidebar, buttons and links can also be used with the keyboard: **Tab** moves on, **Enter** or **Space** triggers.
- At the start size every page fits into the window without scrolling. If the window is made smaller, the page gets a
  scroll bar – only when something really no longer fits. The window cannot be made very narrow, so that buttons and
  links stay visible (also at 125 % or 150 % Windows scaling); long explanations wrap. Which screen size you need is
  described under [Setup](01_Installation.md), “Screen and Windows scaling”.
- The window remembers its size, position and the last page chosen.
- **App language:** German, English or Spanish – asked on the first start, changeable later under **Technology & system
  › Language** (applies after a restart).
- Only **one** Fotiqueta window can be open; a second start brings the open window to the front.
- If you close Fotiqueta while a task is still running, a question names the task: **Cancel and close** or **Keep
  running** (for the AI run **Stop and close** – log and CSV are saved). What is already done stays done.

## Header

The header has two rows: at the top the **picture folder**, the ExifTool chip and, on the right, the links **Manual**,
**What's new** and **Check for updates**; below it the **AI model** with **Select …** and the AI server chip. The
“AI model” row is only active on pages that need AI (“Tag photos” and “Technology & system”); on all other pages it is
grey, and the chip shows its state in grey instead of a traffic-light colour (without AI only “Without AI”). The setting
itself does not change.

| Element | Purpose |
|---|---|
| Logo and name | Fotiqueta – the local photo tagger. |
| Picture folder / Browse … | Folder being processed – **including all subfolders**. Applies to all pages (tagging, finding faces and animals, tag editor, folder details, clean up folder, backups). |
| AI model | Vision model of the chosen AI server. A click into the field opens the list; Fotiqueta asks the server again – models you have just downloaded appear without a restart. Pure text and embedding models are not shown. Without AI it shows grey **“Without AI – no model needed”**; the chosen model is remembered. If the server **cannot be reached** or has no model, the field is empty; your choice stays saved and is back as soon as the server offers it. |
| Select … | Opens the small dialog **“Select AI”**: LM Studio, Ollama or **Without AI**, below it the model (the list of the chosen server is fetched right away; green “N models found” or red “Not reachable – start the server”). **Apply** changes the same setting as under “Technology & system” and queries AI server and ExifTool again. |
| AI server chip | Green **“LM Studio · 3 models”** (or “Ollama · …”), red if the server cannot be reached, grey **“Without AI – switch on with ‘Select …’”** if no AI is chosen. |
| ExifTool chip | Green with the version number, red if ExifTool is missing. |
| Manual / What's new | Shown at the top right in the row of the picture folder. Open this manual or the release notes next to the app; if the file is missing, the version on GitHub. |
| Check for updates | Asks GitHub for a newer version only on click and offers to open the release page. Only the program identifier is transmitted, no photos and no settings. |

## Page “Tag photos” at a glance

At the top the **mode switch** chooses between *Normal run*, *Comparison mode* and *Analyse only*; the line below says
what the mode does. On the right a chip shows whether the photos are protected: green **“Backup active · can be
undone”** in a normal run, blue **“Photos stay unchanged”** in comparison mode and with “Analyse only”. A click on it
leads to “Backups”.

Below are four **sub-tabs**: **Run**, **AI & context**, **Keywords** and **Metadata** (parts
[04](04_Fotos_taggen.md), [10](10_KI.md), [09](09_Schlagwoerter.md), [08](08_Metadaten_schreiben.md)). On the right in
the same row is the selection **“Tag language”** (Deutsch, English, Español) – the AI writes in this language. If the
tag language follows the app language (tick box under “Technology & system › Language”), the selection is locked and
shows grey “follows the app language”; a click leads to the tick box ([AI & context](10_KI.md), “Tag language”).

At the bottom follows the **action bar**:

| Button | Effect |
|---|---|
| **▶ Start** / **Pause** / **▶ Resume** | The large button on the left: starts the run, then turns into **Pause** (yellow) and, while paused, into **▶ Resume**. The pause takes effect before the next photo. Right after starting it is locked for one second, so that a double-click does not pause immediately. For tasks without a pause (writing from the tag editor, folder details or faces) it is grey. |
| **■ Stop** | On the right, red, only during a run: stops after the current photo (then briefly grey “Stopping …”), also from a pause; log and report are saved. |
| **Collapse** / **Expand** | Collapse or expand the options – collapsed, the log has the full height. When a run starts they collapse by themselves and expand again afterwards. |
| Open folder | Opens the picture folder in Explorer. |
| Open comparison | Opens the newest comparison overview ([Checking results](14_Hilfe.md)). |
| Contents | Opens the **table of contents** of the picture folder in the browser – what was in the photos when it was last created. Grey as long as there is none ([Table of contents](18_Inhaltsverzeichnis.md)). |
| Run overview | Window “Run overview”: what a run changed per photo, before and after ([Tag photos](04_Fotos_taggen.md)). |
| Problem photos | Window “Problem photos” ([Problem photos](07_Problemfotos.md)). |

Open the tag editor and “Assign faces” from the sidebar (**Edit tags**, **Faces**).

## Start, pause and stop

Wherever Fotiqueta works for a longer time, the controls are the same: on the **left** the button **▶ Start**, which
turns into **Pause** (yellow) while working and into **▶ Resume** (blue) while paused; on the **right** always
**■ Stop** (red). There is a pause for the AI run, “Check folder”, “Find duplicates” and for searching and learning on
the pages “Faces” and “Pets” (including the face and pet search at the end of an AI run). Writing to the photos only has
“Stop” – it runs in one go.

- Fotiqueta stops **before the next file** and continues exactly there. On a laptop this saves battery, or it frees
  the graphics card and the drive for other things.
- The pause does **not count towards the remaining time** or the time per picture.
- While paused, the status line shows **“Paused · …”** in yellow, and the page's entry in the sidebar is completely
  yellow with the pause symbol. On every other page, small buttons **▶ Resume** and **■ Stop** appear next to the
  status line – so you do not have to go back to the page where you paused.
- **■ Stop** also ends the work from a pause; what is finished stays finished.

## Status values, progress and log

Below the action bar are the **status values** – from the inventory at the beginning of each run:

| Value | Meaning |
|---|---|
| Pictures total | All photos in the picture folder including subfolders (file extensions according to the settings). |
| **Still to do** (blue) | During the run: how many photos are still to come – counts down with every photo (in a trial run up to the target). “–” before and after the run. |
| **Time left / per picture** (blue) | During the run: estimated remaining time (e.g. “~3 min”) and average per photo. |
| With tags (any program) | Photos with at least one subject tag or a description – whether from Fotiqueta or from another program (e.g. a photo manager). Mere names of people, albums and what only comes from the folder details (place, fixed tags) do not count. Without tags + With tags = Pictures total. |
| Without tags | Photos without subject tags and without description – that is, not yet tagged. This is the stock at the start of the run, not what is left of the run. |

During the run the three values that change have a light blue background and a blue frame; “Still to do”
lights up green briefly when a photo is finished. These values also run along when writing without AI (tag editor, folder
details, names); the total number of pictures then gives the photos of this task.

At the end of a run that changes photos, the values are set to the new state (line “Inventory after the run: …” in the
log); in comparison mode and with “Analyse only” they stay as they were. If you then choose a different picture folder, the
values show “–” and the output of the last run is cleared – they belonged to the old folder.

Below it, during a run a narrow **progress bar** appears with the line “Picture x of y” – time left and time per
picture are shown in the tiles above. After the message at the end of the run the bar disappears again and the line
shows “Ready.”. The time per picture is the average since the first picture; skipped pictures are fast and do not
count. Tasks such as writing from the tag editor or the folder details also collapse the options and expand them again
afterwards. When writing names (“Write to photos”) the line says “Photo x of y”. For long tasks (learning and finding faces,
finding animals) the remaining time is deliberately estimated a little generously at first and then drops; shortly
before the end it says “almost done”. From 60 minutes on the time is shown in hours (“1 h 12 min”). Large numbers appear
with a thousands separator (34,527 in English), in the CSV reports without.

The **log** shows the result for each photo: [Done], [Comparison], [Skipped …], [Unchanged] or [Error …]. Long lines are
wrapped and indented so that tags and place can be read without horizontal scrolling.

**Place per photo:** every line clearly ends with one of these suffixes – so it is clear whether the **photo** lacks the
coordinates or **place lookup** is switched off:

| Suffix | Meaning |
|---|---|
| Place: Sampletown, Austria | Place determined from the GPS data. |
| Place: … (folder details) | Photo without GPS, place from the folder details ([Folder details](06_Tag_Editor.md)). |
| photo without GPS | The photo has no coordinates (e.g. a camera without GPS, a picture from a messenger). The placeholder coordinates 0, 0 of some apps also count as “without GPS”. |
| place lookup off | The photo has coordinates, but place lookup is switched off. |
| Place: OpenStreetMap knows no place here | OpenStreetMap answered, but knows no place at these coordinates (e.g. at sea); CSV status “kein Ort gefunden”. |
| Place: no answer from OpenStreetMap | No connection or timeout. |
| place lookup switched off after errors | Switched off for the rest of the run after several errors in a row. |

At the end of the run the line “Location data: …” summarises how many photos had GPS, how many got a place and whether
place lookup was off; the CSV column `Ortsdaten_Status` gives the reason per photo. Further suffixes: “(replaced: …)”
for earlier AI tags that are dropped, “(adjusted: tuna → Tuna)” for own synonyms applied to existing tags.

At the end of the run the log lists the photos you should check under **“Please check (N)”** – this is more convenient
in the window [Problem photos](07_Problemfotos.md). The final line reports “… finished without errors” (green) or the
number of errors (red); a line with “errors: 0” is never red.

In addition a **summary** appears as its own window, clearly structured: the result large and bold, “Please check” or a
cancellation as a coloured box, the backup in green, place and spelling each on their own line, the report small and
grey. From there a button takes you straight to the problem photos. If the window was minimised at the end of the run,
Fotiqueta flashes in the taskbar. More on the summary, the run overview and the table of contents:
[Tag photos](04_Fotos_taggen.md).

**Log of the tools:** the pages “Check folder”, “Clean up folder”, “Faces”, “Pets” and “Backups” have their own collapsible log at the
bottom (“▸ Show log”). If there is enough room below the content, it expands by itself. When it is
collapsed, the result of the last task is shown next to it. Progress messages (“Searching
faces: 1,250/17,788 photos …”) appear there in only **one** line per phase, which keeps updating – so notes and the
result are not lost. What is currently running is always shown on the page where it was started – switching pages
interrupts nothing.

> **CSV values stay German:** the reports keep their German column names and status values (e.g. “kein Ort gefunden”),
> so that Fotiqueta can read them again in every language. Only the display in the app is translated.

---
