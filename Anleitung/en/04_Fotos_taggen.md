# Fotiqueta – Tag photos

*Part 04 of the manual · back to the [overview](00_Uebersicht.md)*

## Page “Tag photos” – sub-tab “Run”

The page “Tag photos” is the core of Fotiqueta: here you choose the **mode**, check the options in four sub-tabs and
start the run. Layout, action bar, status values and log are described in [Interface](03_Oberflaeche.md); this part
explains the mode and the sub-tab **Run**. The other sub-tabs: [AI & context](10_KI.md), [Keywords](09_Schlagwoerter.md),
[Metadata](08_Metadaten_schreiben.md).

### Mode

| Mode | Effect |
|---|---|
| **Normal run** | The AI analyses, tags and description are written – **always with a backup**, every run can be undone under “Backups”. Chip on the right: green “Backup active · can be undone”. |
| **Comparison mode** | The AI analyses, the results only go into the report and into `_Modellvergleich_Uebersicht.csv`. **The photos stay unchanged.** Do one run per model. Under “Procedure” optionally a **label**, e.g. “without template” – to compare settings with the same model. |
| **Analyse only** | Only counts which photos already have tags and writes a report. **Nothing is changed**, no AI server is needed. If **“Without AI”** is chosen under “Technology & system”, this is the only possible mode – the other two are then greyed out. The skip options and the location data are greyed out – they only take effect when the AI looks at the photos. |

What cannot work in the chosen mode is greyed out – e.g. the label outside comparison mode.

### Procedure

| Setting | Effect / recommendation |
|---|---|
| Comparison mode: label (optional) | Only in comparison mode: addition to the model name in the comparison overview. |
| Trial run: stop after [N] processed pictures | **On** with 3 pictures on the first start. Only photos actually processed are counted (in comparison mode: analysed ones); skipped ones do not count. Switch off for the whole folder. |
| Save at the end: ✓ Run overview ✓ Table of contents | Default: both on. The **run overview** (HTML next to the CSV report) shows what the run changed per photo; the **table of contents** shows what is in the photos now (see “Run overview and table of contents” below). With “Analyse only” the run overview is greyed out – the table of contents is created in all modes. |
| Search for faces right away while tagging | Searches for faces after the last photo. The same tick box as on the page “Faces” ([Faces & pets](05_Gesichter.md)) – a change applies in both places. Greyed out with “Analyse only”; in comparison mode “not in comparison mode” is shown next to it unless it is switched on separately on the page “Faces”. |
| Search for pets right away while tagging | The same for dogs and cats – the same tick box as on the page “Pets”. |
| Shut down the computer at the end | For long runs overnight. Applies **only to the next run** (not saved). The computer only shuts down after a run that finished normally – not if you press *Stop* yourself – with a **2-minute warning** and the button **Cancel shutdown** (after that the summary appears). Result and report are saved. **On the next start** Fotiqueta shows the summary of this run once – “The last run finished tonight at 03:12 …” – with the same buttons as at the end of a run. |

### Which pictures to skip?

| Setting | Effect / recommendation |
|---|---|
| **Skip pictures already tagged with this AI model** | Default: on. A repeated run with the same model only delivers different tags, not better ones. With a new model the photos are tagged again automatically ([AI & context, models, technology](10_KI.md)). Switch off if changed synonyms or rules should apply to photos that are already tagged. Greyed out in comparison mode: a comparison deliberately checks photos already tagged with this model as well. |
| Skip all already tagged pictures | Photos with tags or a description (also from other programs) are left out – people alone and folder details alone do not count (see the tooltip of the tick box). For adding new photos. |
| Skip all pictures edited by Fotiqueta | For continuing after a cancellation. |
| **Skip almost black, white, single-coloured or completely blurred pictures without AI** | Default: on. Before the AI, every photo gets a short technical check. Accidental shots (e.g. taken in a pocket, finger in front of the lens) stay unchanged, end up among the problem photos and do not count as AI errors. |
| **Report possibly blurred pictures** + **limit** | Default: on, limit 180. Blurred photos are tagged anyway, but named in the report and among the problem photos – with their sharpness value. Intended blur (fog, night, background) may be reported too. Higher limit = more reports. |

Very large photos (e.g. 200 megapixels from new phones) are processed normally and read in reduced size for that.

### Folder details

Some things only the photographer knows: what can be seen on the photos of a folder (“tuna”, not “carp”), the
occasion on which they were taken, or where, if the camera had no GPS. You set this in the **folder details** – fixed
tags, albums and the place for photos without GPS, per folder and for all subfolders. The button **Folder details …** in the
frame “Folder details (also apply to subfolders)” opens the same window as the page **Folder details** in the sidebar;
in the tag editor the details are on the left below the folder tree.

- The fixed tags and albums go into **every** photo of the folder in every run, the place into photos **without GPS** –
  and tags and place go to the AI as a hint. Photos the run skips (“already tagged with this model”, “already tagged”)
  also get missing details – without asking the AI, only what is missing; the report says “Ordner-Angaben
  nachgetragen (ohne KI)” (folder details added without AI). An album taken out of the details is removed again by the
  run. In a test with a folder full of fish photos one model wrote a wrong fish species on 27 photos
  without the hint, and on 7 with it.
- The start of a run lists the folders with details (fixed tags, albums, place, “Will be removed: …”), the
  confirmation names them.
- Everything else – window, fields, changing and removing – is under
  [Edit tags and folder details](06_Tag_Editor.md).

### Location data (GPS & OpenStreetMap)

| Setting | Effect / recommendation |
|---|---|
| Use GPS | Converts the GPS coordinates into place names: place, state, country as tags. **Sends the coordinates to OpenStreetMap.** Off = everything stays local. Photos with the placeholder coordinates 0, 0 (some apps and messengers) count as “without GPS” – nothing is sent for them. |
| *before the AI / after the AI* | **before the AI** (default): Fotiqueta asks OpenStreetMap first and gives the place to the AI as a hint – it can name buildings, animals, plants or dishes more precisely and should not name anything just because it fits the place. **after the AI**: the AI only describes what it sees and is not told the place. The place tags are the same in both cases. You can compare it with two runs in comparison mode. |
| *(language of place names)* | Place names come in the **tag language** (“Oberösterreich” in German, “Upper Austria” in English, “Alta Austria” in Spanish). If you switch the tag language, an already tagged collection will afterwards contain both forms side by side – existing place tags stay as they are. |
| Remove prefixes | Comma-separated. Default: “Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde” – e.g. “Marktgemeinde Sampletown” → “Sampletown”, “Parroquia San José” → “San José”. Only whole words at the beginning (“Gemeindeberg” stays). |
| Switch off after errors in a row | Protection if OpenStreetMap fails (0 = never). |

## Start, confirmation and summary

**Before a writing run** Fotiqueta asks – **only** in a normal run; in comparison mode and with “Analyse only” nothing
is written, so there is no confirmation there. It is deliberately short: at the top in green **“BACKUP IS ON”**, below
that the **folder** (shortened, the full path appears when hovering) and a list with ticks – **✓** on, **–** off: trial
run (if on), place names from GPS, search faces and pets too, **everything that changes existing content** (replace
earlier AI tags and descriptions, unwanted words and synonyms on existing tags too, replace all tags),
folder details (if any apply), run overview and table of contents, shut down (if on); skip options
only if they differ from the default. Then the **tag language**. If **“Replace ALL existing tags”** is on, a red box
appears below. If a new folder still has untidy file names (“(1)”, spaces), there is a yellow **tip** with the button
**“Clean up folder first”**.
Buttons: **Start** (preselected), if applicable **Clean up folder first**, **Cancel**.

Fotiqueta never starts without a backup. “Replace ALL existing tags” only starts with a backup folder, because it also
removes your own tags ([Writing metadata](08_Metadaten_schreiben.md)).

**During the run** **▶ Start** turns into **Pause**: Fotiqueta stops before the next photo (the current one is still
finished), **▶ Resume** continues there. This lets you interrupt a long run on a laptop to save battery, or free the
graphics card for something else for a while. The pause does not count towards the remaining time. **■ Stop** next to
it ends the run after the current photo – also from a pause; log and report are saved, and everything written can be
undone as always. The pause also applies to the face and pet search at the end of the run. More:
[Interface](03_Oberflaeche.md), “Start, pause and stop”.

**At the end of every run** the summary appears: duration, result (e.g. “Updated: 12, Skipped: 3”), how the run can be
undone, place and the name of the report. What to do is shown by coloured boxes and labels in traffic-light colours:

| Colour | Meaning |
|---|---|
| 🔴 red | **Photos with errors** (AI, picture or write errors) or a **cancellation** – the list with reasons is at the end of the output. |
| 🟡 yellow | **Please check** (e.g. too few tags, possibly blurred – without the errors, which are already shown in red above) and notes from the **spell check**. |
| 🟢 green | **Completed without errors** – only if there were neither errors nor anything to check and the run was not stopped. |
| 🔵 blue | Information, e.g. “Comparison mode – no photos were changed” or “Run stopped after …” – stopping is not a warning; it only turns yellow or red if there is something to look at or errors occurred. After closing the message the status line below shows “Ready.” again; if you choose a different picture folder, the numbers and the output of the last run are cleared as well. |

If there are problem photos, **“View problem photos (N)”** is the highlighted button; next to it **View overview**
(window “Run overview” with exactly this run), **Contents** and **OK**. After a comparison run, **Open comparison**
opens the comparison table; the result then reads e.g. “Compared: 10 photos”. The message stays open until you press
**OK** – so you can look at the overview and the table of contents one after the other. In case of errors or a
cancellation the heading is red.

If the AI gives a photo too few tags, Fotiqueta asks once more. If that is still not enough and the photo had no AI tags
yet, description and tags are written anyway and the photo appears among the problem photos under “too few AI tags”.

Photos the AI leaves out (e.g. completely blurred or without usable tags) still get the **folder details**: album, fixed
tags and place, just no AI tags and no description. They still appear among the problem photos. The summary gives their
number (“3 photos without new AI tags received the folder details”), the run overview shows what was added.

## Run overview and table of contents

Two overviews answer two different questions:

| | Run overview | Table of contents |
|---|---|---|
| **Question** | What did **this run** do? | What is in my photos **now**? |
| **File** | One per run, next to the CSV report (`_Tagging_Auswertung_<time>.html`) | One per folder: `Fotiqueta_Inhaltsverzeichnis.html` (replaced each time) |
| **Source** | The CSV report of the run | The photos themselves – including what was changed afterwards in the tag editor |
| **Content** | Summary, problem photos, tags and description per photo **before / after** (new in green, removed struck through in red) | Photos, with/without tags, people, pets, **photos per album**, places, most frequent tags, photos without tags, every photo per folder |
| **Open** | Button **Run overview** or **View overview** at the end of a run | Button **Contents** at the end of a run and in the action bar, page “Albums”, in the tag editor **Table of contents …** (creates it anew) |

Both are simple HTML files for any browser – without scripts, with links to the photos that still work after the
folder has moved. Previews are only included if you want them (“with previews”; the file then becomes larger).

**Window “Run overview”:** At the top you choose the run (all reports in the picture folder, the newest at the top).
Below it the summary with the problem photo label (click = show only these) and the most frequent new tags – content
and places separately. Filters: All, Problem photos, changed, unchanged, skipped, errors. On the left the photos by
folder, on the right the preview, tags before and after as chips and the description. Buttons: **Open in tag editor**
(also Enter), **Open photo** (also double-click), **Show in Explorer**, **Open in browser** (writes the HTML file, with
previews if wanted, with progress) and **Open CSV report**. After a comparison run the column is called “Suggestion” –
nothing was written.

**Tidying up:** Older run overviews can be deleted together with the reports under “Clean up folder › Clean up old
reports …” ([Clean up folder](12_Ordner_bereinigen.md)); the table of contents is never “old” and stays.

## Recommended workflow

1. **Close the photo manager** (e.g. digiKam). Start the AI server (LM Studio: load the model, switch on the server).
2. In Fotiqueta choose picture folder and model (AI server with **Select …**). The backup folder is preset (`Fotiqueta_Sicherung` in the
   user folder); change it under “Technology & system”.
3. **Clean up folder** – before the first tagging ([Clean up folder](12_Ordner_bereinigen.md)).
4. **Give good hints:** folder details for folders whose occasion, animal species or place you know; single photos
   under “Edit tags”. Meaningful folder names (“Tuna Mediterranean”) also help the AI.
5. **Trial run in comparison mode**, e.g. 50 photos – nothing is changed. Look at the result with *Run overview* or
   *Open comparison*.
6. If it fits: **Normal run**, trial run with e.g. 20 photos – now it is written.
7. Look at samples. If everything fits: trial run off, tag the whole folder. If you need the computer in between (or
   the laptop is on battery), press **Pause** and later **▶ Resume**.
8. Look at the **run overview** and the **problem photos**, improve in the **tag editor**, sort photos into **albums**, confirm the suggestions under **Assign faces** and
   **Assign animals** and **Write to photos**.
9. In your photo manager **re-read the metadata from the files** ([Your photo manager](13_digiKam.md)).

> **Tagging new photos later:** just run it again – “Skip pictures already tagged with this AI model” leaves out photos
> that are already tagged. If you only want completely empty photos: switch on “Skip all already tagged pictures”.

---
