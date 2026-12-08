# Fotiqueta – Interface

*Part 03 of the manual · Version: V26.12.08 · back to the [overview](00_Uebersicht.md)*

## The interface – overview

The window has three parts: at the top the **header** (picture folder, AI model, status), on the left the **sidebar**
and on the right the chosen **page**. The sidebar follows the workflow:

| Group | Page | What for |
|---|---|---|
| **WORKFLOW** | **Tag photos** | Choose the mode, check options, start the run – with four sub-tabs ([Tag photos](04_Fotos_taggen.md)). |
| | **Faces** | Learn named faces, find faces, confirm suggestions ([Faces & pets](05_Gesichter.md)). The number chip shows the open faces in the picture folder. |
| | **Pets** | Find dogs and cats, name and recognise your own pets ([Faces & pets](05_Gesichter.md)). The number chip shows the open animals in the picture folder. |
| | **Tag editor** | Edit tags, description and place of many photos by hand ([Tag editor](06_Tag_Editor.md)). |
| **TOOLS** | **Backups** | Restore runs and single photos ([Backups](11_Sicherungen.md)). The number chip shows the runs that can still be undone. |
| | **Clean up folder** | Tidy up file names, build the folder structure `YYYY\MM` ([Clean up folder](12_Ordner_bereinigen.md)). |
| **SYSTEM** | **Technology & system** | One-time settings: AI server, model parameters, paths, program (language, saving, moving, resetting) ([AI & context, models, technology](10_KI.md)). |

Every page starts with an icon, a title and a line saying what it is for. Next to it **“Help for this page ↗”** opens the
matching part of this manual – as does the **F1** key – in the app language. Under “Tag photos” the help follows the
chosen sub-tab. If the manual is missing next to the app, the version on GitHub opens.

**General use:**

- A **tooltip** appears for every setting when the mouse is over it – also over the label. A **“?”** next to an option
  explains it in more detail.
- What cannot work in the chosen mode is **greyed out** (the value is kept), e.g. “Comparison mode: label” in a normal
  run, or all AI fields if “Without AI” is chosen under “Technology & system”.
- Grey fields without a border (e.g. “Libraries”) only show something and cannot be changed.
- Settings apply immediately and are saved per Windows user – there is no “Save” button.
- Sidebar, buttons and links can also be used with the keyboard: **Tab** moves on, **Enter** or **Space** triggers.
- At the start size every page fits into the window without scrolling. If the window is made smaller, the page gets a
  scroll bar – only when something really no longer fits. The window cannot be made very narrow, so that buttons and
  links stay visible (also at 125 % or 150 % Windows scaling); long explanations wrap. Which screen size you need is
  described under [Setup](01_Installation.md), “Screen and Windows scaling”.
- The window remembers its size, position and the last page chosen.
- **App language:** German, English or Spanish – asked on the first start, changeable later under **Technology & system
  › Program › Language** (applies after a restart).
- Only **one** Fotiqueta window can be open; a second start brings the open window to the front.

## Header

| Element | Purpose |
|---|---|
| Logo and name | Fotiqueta – the local photo tagger. |
| Picture folder / Browse … | Folder being processed – **including all subfolders**. Applies to all pages (tagging, finding faces and animals, tag editor, clean up folder, backups). |
| AI model | Vision model of the chosen AI server. A click into the field opens the list; Fotiqueta asks the server again – models you have just downloaded appear without a restart. Pure text and embedding models are not shown. |
| Check | Queries AI server and ExifTool again and refreshes the model list. |
| AI server chip | Green **“LM Studio · 3 models”** (or “Ollama · …”), red if the server cannot be reached, grey **“AI off”** if “Without AI” is chosen under “Technology & system”. |
| ExifTool chip | Green with the version number, red if ExifTool is missing. |
| Manual / What's new | Shown on the right in the line of the ExifTool label. Open this manual or the release notes next to the app; if the file is missing, the version on GitHub. |
| Check for updates | Asks GitHub for a newer version only on click and offers to open the release page. Only the program identifier is transmitted, no photos and no settings. |

## Page “Tag photos” at a glance

At the top the **mode switch** chooses between *Normal run*, *Comparison mode* and *Analyse only*; the line below says
what the mode does. On the right a chip shows whether the photos are protected: green **“Backup active · can be
undone”** in a normal run, blue **“Photos stay unchanged”** in comparison mode and with “Analyse only”. A click on it
leads to “Backups”.

Below are four **sub-tabs**: **Run**, **AI & context**, **Keywords** and **Metadata** (parts
[04](04_Fotos_taggen.md), [10](10_KI.md), [09](09_Schlagwoerter.md), [08](08_Metadaten_schreiben.md)). On the right in
the same row is the selection **“Tag language”** (Deutsch, English, Español) – the AI writes in this language. If the
tag language follows the app language (tick box under “Technology & system › Program”), the selection is locked and
shows grey “follows the app language”; a click leads to the tick box ([AI & context](10_KI.md), “Tag language”).

At the bottom follows the **action bar**:

| Button | Effect |
|---|---|
| **▶ Start** / **■ Stop** | One button for both. During a run it stops after the current photo (then briefly grey “Stopping …”); log and report are saved. Right after starting it is locked for one second, so that a double-click does not stop immediately. |
| **Collapse** / **Expand** | Collapse or expand the options – collapsed, the log has the full height. When a run starts they collapse by themselves and expand again afterwards. |
| Open folder | Opens the picture folder in Explorer. |
| Open report / Open comparison | Opens the newest report or the newest comparison overview ([Checking results](14_Hilfe.md)). |
| Problem photos | Window “Problem photos” ([Problem photos](07_Problemfotos.md)). |
| Tag editor | Window “Tag editor” for the picture folder ([Tag editor](06_Tag_Editor.md)). |
| Assign faces | Window “Assign faces” ([Faces & pets](05_Gesichter.md)). |

## Status values, progress and log

Below the action bar are the **status values** – from the inventory at the beginning of each run:

| Value | Meaning |
|---|---|
| Pictures total | All photos in the picture folder including subfolders (file extensions according to the settings). |
| Open | Photos without subject tags and without description – that is, not yet tagged. |
| Tagged (any program) | Photos with at least one subject tag or a description – whether from Fotiqueta or from another program (e.g. a photo manager). Mere names of people do not count. Open + Tagged = Pictures total. |
| Time left / per picture | During the run: estimated remaining time and average per photo. |

At the end of a run that changes photos, the values are set to the new state (line “Inventory after the run: …” in the
log); in comparison mode and with “Analyse only” they stay as they were. If you then choose a different picture folder, the
values show “–” and the output of the last run is cleared – they belonged to the old folder.

Below it, during a run a narrow **progress bar** appears with the line “Picture x of y – approx. … per picture –
approx. … remaining”; after the message at the end of the run it disappears again and the line shows “Ready.”. The time per picture is the average since the first picture; skipped pictures are fast and do not
count. When writing names (“Write to photos”) the line says “Photo x of y”. For long tasks (learning and finding faces,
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
| Place: … (folder details) | Photo without GPS, place from “Fixed tags & place per folder” ([Tag editor](06_Tag_Editor.md)). |
| photo without GPS | The photo has no coordinates (e.g. a camera without GPS, a picture from a messenger). The placeholder coordinates 0, 0 of some apps also count as “without GPS”. |
| place lookup off | The photo has coordinates, but place lookup is switched off. |
| Place: OpenStreetMap knows no place here | OpenStreetMap answered, but knows no place at these coordinates (e.g. at sea); CSV status “kein Ort gefunden”. |
| Place: no answer from OpenStreetMap | No connection or timeout. |
| place lookup switched off after errors | Switched off for the rest of the run after several errors in a row. |

At the end of the run the line “Location data: …” summarises how many photos had GPS, how many got a place and whether
place lookup was off; the CSV column `Ortsdaten_Status` gives the reason per photo. Further suffixes: “(replaced: …)”
for earlier AI tags that are dropped, “(adjusted: waller → Waller)” for own synonyms applied to existing tags.

At the end of the run the log lists the photos you should check under **“Please check (N)”** – this is more convenient
in the window [Problem photos](07_Problemfotos.md). The final line reports “… finished without errors” (green) or the
number of errors (red); a line with “errors: 0” is never red.

In addition a **summary** appears as its own window, clearly structured: the result large and bold, “Please check” or a
cancellation as a coloured box, the backup in green, place and spelling each on their own line, the report small and
grey. From there a button takes you straight to the problem photos. If the window was minimised at the end of the run,
Fotiqueta flashes in the taskbar.

**Log of the tools:** the pages “Faces”, “Pets”, “Backups” and “Clean up folder” have their own collapsible log at the
bottom (“▸ Show log”). If there is enough room below the content, it expands by itself. Progress messages (“Searching
faces: 1,250/17,788 photos …”) appear there in only **one** line per phase, which keeps updating – so notes and the
result are not lost. What is currently running is always shown on the page where it was started – switching pages
interrupts nothing.

> **CSV values stay German:** the reports keep their German column names and status values (e.g. “kein Ort gefunden”),
> so that Fotiqueta can read them again in every language. Only the display in the app is translated.

---
