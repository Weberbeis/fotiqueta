# Fotiqueta – Tag photos

*Part 04 of the manual · Version: V26.12.08 · back to the [overview](00_Uebersicht.md)*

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
| Shut down the computer at the end | For long runs overnight. Applies **only to the next run** (not saved). The computer only shuts down after a run that finished normally – not if you press *Stop* yourself – with a **2-minute warning** and the button **Cancel shutdown** (after that the summary appears). Result and report are saved; if OneDrive is still uploading, it continues on the next start. |
| Line “Faces are (not) searched · change …” | Shows whether the faces are searched after the last photo – matching the mode. This is set on the page “Faces” (“change …” leads there, [Faces & pets](05_Gesichter.md)). |

### Which pictures to skip?

| Setting | Effect / recommendation |
|---|---|
| **Skip pictures already tagged with this AI model** | Default: on. A repeated run with the same model only delivers different tags, not better ones. With a new model the photos are tagged again automatically ([AI & context, models, technology](10_KI.md)). Switch off if changed synonyms or rules should apply to photos that are already tagged. Greyed out in comparison mode: a comparison deliberately checks photos already tagged with this model as well. |
| Skip all already tagged pictures | Photos with tags or a description (also from other programs) are left out – people alone do not count (see the tooltip of the tick box). For adding new photos. |
| Skip all pictures edited by Fotiqueta | For continuing after a cancellation. |
| **Skip almost black, white, single-coloured or completely blurred pictures without AI** | Default: on. Before the AI, every photo gets a short technical check. Accidental shots (e.g. taken in a pocket, finger in front of the lens) stay unchanged, end up among the problem photos and do not count as AI errors. |
| **Report possibly blurred pictures** + **limit** | Default: on, limit 180. Blurred photos are tagged anyway, but named in the report and among the problem photos – with their sharpness value. Intended blur (fog, night, background) may be reported too. Higher limit = more reports. |

Very large photos (e.g. 200 megapixels from new phones) are processed normally and read in reduced size for that.

### Fixed tags & place per folder

Some things only the photographer knows: what can be seen on the photos of a folder (“wels catfish”, not “carp”), the
occasion on which they were taken, or where, if the camera had no GPS. For this there are two buttons:

- **Fixed tags & place …** opens a small dialog for one folder – quick if you only want to prepare one folder.
- **Tag editor …** opens the tag editor; the same details are shown there next to the folder tree, and you see the
  photos as well ([Tag editor](06_Tag_Editor.md)).

| Field | Effect |
|---|---|
| Fixed tags (comma-separated) | Go into **every** photo of the folder, whatever the AI thinks – as your own tags (they are not in the AI log and are not removed by “Replace earlier AI tags”). Also into the tag list of the hierarchy (TagsList) if the photo has one. Synonyms and unwanted words do not apply to them – they are written exactly like this. |
| Place / State / Country | Written like a place determined via OpenStreetMap (place fields and place tags) – **only for photos without GPS**; real coordinates take priority. Does not go to the internet and therefore also applies when place lookup is switched off. |

- **Applies to the folder and all subfolders**, also in later runs. A subfolder can have its own details; per field
  the nearest detail wins (e.g. own tags in the subfolder, place from the parent folder).
- **Both also go to the AI as a hint** – it then tends to write “wels catfish” in tags and description. In a test with
  a folder full of catfish photos one model wrote “carp” on 27 photos without the hint, and on 7 with it.
- In the dialog only what is in the list below applies – take over entries with **Save** first. When closing or
  switching folders with unsaved entries, the dialog asks. **Remove selected details** only works if an entry is
  selected in the list.
- **Changing and removing:** if you take a fixed tag out of the details (or remove the details completely), the **next
  run** over these photos removes exactly that tag again – only tags that provably come from the details; your own tags
  stay. It works immediately in the tag editor.
- Saved as a small file `_Fotiqueta_Ordner.json` in the respective folder
  ([Checking results and troubleshooting](14_Hilfe.md)). The start of a run lists the folders with details, the
  confirmation names them.
- Better name **people** via face recognition ([Faces & pets](05_Gesichter.md)) instead of as a fixed tag. The folder
  name still goes to the AI as a hint – a folder “Max Miller” can be read as a person's name.

### Location data (GPS & OpenStreetMap)

| Setting | Effect / recommendation |
|---|---|
| Convert GPS coordinates into place names | Place, state, country as tags. **Sends the coordinates to OpenStreetMap.** Off = everything stays local. Photos with the placeholder coordinates 0, 0 (some apps and messengers) count as “without GPS” – nothing is sent for them. |
| *(language of place names)* | Place names come in the **tag language** (“Oberösterreich” in German, “Upper Austria” in English, “Alta Austria” in Spanish). If you switch the tag language, an already tagged collection will afterwards contain both forms side by side – existing place tags stay as they are. |
| Remove prefixes | Comma-separated. Default: “Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde” – e.g. “Marktgemeinde Sampletown” → “Sampletown”, “Parroquia San José” → “San José”. Only whole words at the beginning (“Gemeindeberg” stays). |
| Switch off after errors in a row | Protection if OpenStreetMap fails (0 = never). |

## Start, confirmation and summary

**Before a writing run** Fotiqueta asks – **only** in a normal run; in comparison mode and with “Analyse only” nothing
is written, so there is no confirmation there. It is deliberately short: at the top in green **“BACKUP IS ON”**, below
that the **folder** (shortened, the full path appears when hovering) and a list with ticks – **✓** on, **–** off: trial
run (if on), place names from GPS, search faces and pets too, **everything that changes existing content** (replace
earlier AI tags and descriptions, unwanted words and synonyms on existing tags too, replace all tags),
fixed tags & place per folder (if any apply), shut down (if on); skip options
only if they differ from the default. Then the **tag language**. If **“Replace ALL existing tags”** is on, a red box
appears below. If a new folder still has untidy file names (“(1)”, spaces), there is a yellow **tip** with the button
**“Clean up folder first”**.
Buttons: **Start** (preselected), if applicable **Clean up folder first**, **Cancel**.

Fotiqueta never starts without a backup. “Replace ALL existing tags” only starts with a backup folder, because it also
removes your own tags ([Writing metadata](08_Metadaten_schreiben.md)).

**At the end of every run** the summary appears: duration, result (e.g. “Updated: 12, Skipped: 3”), how the run can be
undone, place and the name of the report. What to do is shown by coloured boxes and labels in traffic-light colours:

| Colour | Meaning |
|---|---|
| 🔴 red | **Photos with errors** (AI, picture or write errors) or a **cancellation** – the list with reasons is at the end of the output. |
| 🟡 yellow | **Please check** (e.g. too few tags, possibly blurred – without the errors, which are already shown in red above) and notes from the **spell check**. |
| 🟢 green | **Completed without errors** – only if there were neither errors nor anything to check and the run was not stopped. |
| 🔵 blue | Information, e.g. “Comparison mode – no photos were changed” or “Run stopped after …” – stopping is not a warning; it only turns yellow or red if there is something to look at or errors occurred. After closing the message the status line below shows “Ready.” again; if you choose a different picture folder, the numbers and the output of the last run are cleared as well. |

If there are problem photos, **“View problem photos (N)”** is the highlighted button; next to it **Open report** and
**OK**. After a comparison run, **Open comparison** opens the comparison table. In case of errors or a cancellation the heading is red.

## Recommended workflow

1. **Close the photo manager** (e.g. digiKam). Start the AI server (LM Studio: load the model, switch on the server).
2. In Fotiqueta choose picture folder and model, **Check**. The backup folder is preset (`Fotiqueta_Sicherung` in the
   user folder); change it under “Technology & system”.
3. **Clean up folder** – before the first tagging ([Clean up folder](12_Ordner_bereinigen.md)).
4. **Give good hints:** fixed tags & place for folders whose occasion, animal species or place you know; single photos
   in the tag editor. Meaningful folder names (“Catfish Danube”) also help the AI.
5. **Trial run in comparison mode**, e.g. 50 photos – nothing is changed. Look at the result with *Open report* or
   *Open comparison*.
6. If it fits: **Normal run**, trial run with e.g. 20 photos – now it is written.
7. Look at samples. If everything fits: trial run off, tag the whole folder.
8. Look at the **problem photos**, improve in the **tag editor**, confirm the suggestions under **Assign faces** and
   **Assign animals** and **Write to photos**.
9. In your photo manager **re-read the metadata from the files** ([Your photo manager](13_digiKam.md)).

> **Tagging new photos later:** just run it again – “Skip pictures already tagged with this AI model” leaves out photos
> that are already tagged. If you only want completely empty photos: switch on “Skip all already tagged pictures”.

---
