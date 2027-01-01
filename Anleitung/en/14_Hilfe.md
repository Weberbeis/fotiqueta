# Fotiqueta – Checking results and troubleshooting

*Part 14 of the manual · back to the [overview](00_Uebersicht.md)*

## Checking results

After every run there is `_Tagging_Auswertung_DATE.csv` (or `_Tagging_Vergleich_DATE.csv`) in the picture folder. The
column names and status values stay German in every app language, so that Fotiqueta can read the reports again.

| Column | Meaning |
|---|---|
| Status | Aktualisiert (updated), Vergleich (comparison), Unverändert (unchanged), Übersprungen (skipped, with reason) or Fehler (error). |
| Vorher_Tags_und_Personen | What was in the photo before the run. |
| KI_Tags_neu / KI_Tags_entfernt | What the AI added, or which earlier AI tags were replaced. |
| Gesamte_Bereinigte_Tags | All tags after the run. |
| Neu_Beschreibung | New description or “(unverändert)”. |
| Ermittelter_Ort / Bundesland / Land | Result of place lookup or of the fixed details per folder (place / state / country). |
| Ortsdaten_Status | Why there is (no) place: “kein GPS im Foto” (no GPS), “Ortsauflösung aus” (lookup off), “Ort ermittelt” (place found), “Ort aus Ordner-Angaben” (from folder details), “kein Ort gefunden” (OpenStreetMap knows no place there), “ohne Ergebnis” (no answer), “abgeschaltet nach Fehlern” (switched off after errors), “nicht abgefragt” (comparison/analysis). |
| Hinweis | Notes, e.g. generic terms left out, matching to the collection, “Geantwortet hat … (gewählt: …)” (another model answered), “möglicherweise unscharf (Schärfe 150, Grenze 180)”, spelling corrections, occasion from the folder name, fixed tags from folder details, synonym applied to existing tags, unknown word, “GPS 0, 0 (Platzhalter) ignoriert”, asked again; with “Übersprungen (zu dunkel)” the measured values. |
| Modell | The model that actually answered. |
| KI_Antwort_Tags | The AI's answer before merging. |

> **Opening CSV files:** semicolon-separated, UTF-8 – readable with any spreadsheet program (e.g. LibreOffice Calc,
> Google Sheets, Microsoft Excel) or a text editor.

## The “memory” – files that must not be deleted

Fotiqueta creates some files that are its memory. **Do not delete them** – otherwise abilities are lost:

| File / folder | Where | What happens if it is missing |
|---|---|---|
| `_Fotiqueta_KI_Tags.json` (AI log) | in the picture folder | Fotiqueta no longer knows which tags come from the AI: earlier AI tags count as your own and are no longer replaced (exception: entries under “KI-Tags/…” in the TagsList hierarchy). “Skip pictures already tagged with this AI model” no longer works, and old AI descriptions are no longer recognised. Files from older versions are still called `Fotiqueta_KI_Tags.json`; they remain valid and are renamed by the next run in the folder or with “Clean up file names”. |
| `_Fotiqueta_KI_Tags.json.journal` | in the picture folder, only during a run | Crash protection. After a cancellation it is incorporated in the next run. If it is missing after a crash, AI tags of the interrupted run may count as your own. |
| `_Tagging_Auswertung_*.csv`, `_Tagging_Vergleich_*.csv` (older ones without `_`) | in the picture folder | Reports. AI tags and descriptions of very old runs are reconstructed from them. Without them: no traceability, no reconstruction. |
| `_Tagging_Auswertung_*.html`, `_Fotiqueta_Inhaltsverzeichnis.html` | in the picture folder | Run overview ([Tag photos](04_Fotos_taggen.md)) and table of contents ([Table of contents](18_Inhaltsverzeichnis.md), also in subfolders). Only for viewing – if they are missing nothing is lost; create them anew in the window “Run overview” (**Open in browser**) or on the page “Table of contents”. |
| `_Modellvergleich_Uebersicht.csv` | in the picture folder | Comparison of all comparison runs (per photo and model the newest run; an error such as “AI error” does not overwrite an earlier good result). If it is missing, the overview starts anew. |
| `_Fotiqueta_Problemfotos.json` | in the picture folder | The reported and ticked-off problem photos. If it is missing, the window “Problem photos” rebuilds the list from the reports – ticked-off photos then appear again. |
| `_Fotiqueta_Ordner.json` | in each folder with folder details | Fixed tags, albums and place of the folder (folder details) and the albums still to be taken out of the photos. If it is missing, no folder details apply any more (tags and albums already written stay in the photos). |
| `Gesichter\` | `%APPDATA%\Fotiqueta` | Learned collection (fingerprints of your people), found faces and your decisions per folder. If the folder is missing, learning and searching must be done again; decisions not yet written are gone. **Biometric data** – do not pass on. |
| `Tiere\` | `%APPDATA%\Fotiqueta` | Learned collection of your pets, found animals and your decisions per folder. If the folder is missing, Fotiqueta searches again and only suggests again after the next naming (or after “Learn from the photo library” if the names are already in photos); decisions not yet written are gone. |
| Run backups (`…\Laeufe\<date_time>\`) | in the backup folder | The states before every run. Without them undo is no longer possible. |
| `gui_einstellungen.json`, `Einstellungs_Sicherungen\` | `%APPDATA%\Fotiqueta` | All settings, own synonyms, rules and unwanted tags. Without them Fotiqueta starts with default values – your own entries are gone (unless in a saved settings file). |
| `tag_editor.json` | `%APPDATA%\Fotiqueta` | Tile size and “with subfolders” of the tag editor; if it is missing, the defaults apply. |
| `Bibliotheken\de\`, `en\`, `es\` | `%APPDATA%\Fotiqueta` | One folder per tag language. If it is missing, the next start creates it anew with the built-in entries – your own changes and additional files are gone. `Sicherung_vor_Sprachordnern_….zip` is the backup from the move into the language folders and may be deleted after checking. |
| `Dateinamen_Protokolle\` | `%APPDATA%\Fotiqueta` | Plans and undo logs of “Clean up folder”. Without them “Undo last change” is no longer possible. |

> **Tip:** include these files in your normal backup. Rename photos only with “Clean up folder” – otherwise the AI log
> loses the assignment.

> **New computer:** the files from `%APPDATA%\Fotiqueta` (settings, libraries, tag editor, pets, if you wish faces) are
> taken along in one ZIP file by **Technology & system › Export everything (for a new computer) …**; on the new
> computer **Import everything …** – details under [Setup](01_Installation.md).

## Troubleshooting

| Problem | Cause | Solution |
|---|---|---|
| Red chip “LM Studio not reachable” (or “Ollama …”), the model field is empty | Server off or wrong address | Switch on the server (LM Studio: API for local models; Ollama runs in the background after installation), then **Select …** and **Apply** (asks again). Check the address under “Technology & system”. |
| After “Start” the message “AI model not reachable” or “AI model not available” | Before every run with AI, Fotiqueta briefly checks the server (at most about 12 seconds). The reason is given: “no connection” (server off, wrong address), “timeout”, “error 404 …” (the address usually ends in “/v1”) or the chosen model is missing | Switch on the server or load the model, then **Check again** – or **Cancel run**. While the check is running, no other task starts. |
| Grey “Without AI …”, normal run greyed out | “Without AI” is chosen | Choose LM Studio or Ollama with **Select …**. |
| “AI error: Error code 400” | Model without picture understanding or context too small | Model with the eye icon, context length at least 8192 (for Ollama in its settings). |
| Run does not start: “The folder details of “…” are not readable” | The small file `_Fotiqueta_Ordner.json` in this folder is damaged or currently locked by another program. Without it, fixed tags could be removed from the photos | Locked: wait a moment and start again. Damaged: choose the folder in the window “Folder details”, enter the details again and **Save** (the old file stays as `….json.defekt`) – or **Remove selected details**. |
| Run stops: “… is an embedding model” | Wrong model chosen | Choose a vision model, e.g. qwen3-vl-8b-nsfw-caption-v4.5. |
| Note “Geantwortet hat … (gewählt: …)” | LM Studio took a different model | Load the chosen model in LM Studio or choose the one actually loaded. |
| Very slow (over 20 s per photo) | Video memory full, a photo manager running alongside, thinking model or model too large | “Max Concurrent Predictions” = 1, context length 8192, close the photo manager (e.g. digiKam), run only one AI server with a loaded model, an 8B model without a thinking phase ([AI & context, models, technology](10_KI.md)). |
| “Answer cut off after … tokens” | Thinking model or endless loop of the model | Choose a model without a thinking phase (“-instruct”); increasing rarely helps. To try out an unknown model, rather lower the maximum length (e.g. 1,500) – then an endless loop stops after seconds. |
| Run stops after several “AI error” | AI server or model does not answer properly | Check the server. Black accidental shots do not trigger this, they are skipped without AI. |
| Too many / too few “possibly blurred” | Limit does not fit camera and subjects | Change the limit under “Tag photos › Run”; the sharpness value of every reported photo is in the report. |
| “Not a valid JPG (looks more like a PNG)” | File has the wrong extension | Correct the extension (e.g. `.png`). |
| Chip “ExifTool” red / “does not start” | Folder `exiftool_files` missing | Keep the whole folder `exiftool` next to the EXE. |
| “Error while writing: ExifTool did not answer after 120 s” | File locked, network drive hangs or file damaged | The photo is skipped, the run continues, the backup of the photo is kept. Run again later. |
| “[Stopped] protection against double start could not be set up” | Temp folder full, locked or without write permission | Without protection against a second simultaneous run nothing is written. Check the temp folder or permissions; analysing and comparison mode keep working. |
| A second start does not open a second window | Intended: only one Fotiqueta window per computer | The open window comes to the front. If it hangs, end “Fotiqueta” in Task Manager and start again. |
| “The photos are restored, but the AI log is not” | A sync program or a virus scanner is locking the log right now | Simply repeat restoring or undoing – that is safe. |
| After “Build folder structure” single photos are back in their old place | A sync program was still syncing during the quick moving back and forth | Wait until it has finished (or pause syncing for a moment), then create the structure plan again ([Clean up folder](12_Ordner_bereinigen.md)). |
| “Find duplicates” finds many again after tidying up | Often videos lying twice – in the month folder and in the subfolder `Videos` (e.g. from an older sorting) | In the **Follow-up** window, click the group or the folder and choose **Move all … duplicates to the recycle bin …** (Ctrl+A selects all); the list `Papierkorb_<time>.csv` records what was moved. “Build folder structure” no longer puts an identical video in the `Videos` folder next to it as `…_1`, but shows it as a duplicate ([Clean up folder](12_Ordner_bereinigen.md)). |
| The computer is needed during a long run, the laptop is on battery | The AI run, face/pet search or “Check folder” put load on the graphics card or the drive | Press **Pause** – Fotiqueta stops before the next file; later **▶ Resume**. The pause does not count towards the remaining time ([Interface](03_Oberflaeche.md), “Start, pause and stop”). |
| Yellow entry in the sidebar, status line “Paused · …” | A task is paused | Next to the status line, **▶ Resume** or **■ Stop** – or click the yellow entry. |
| Window cannot be made narrower, sticks out over the screen or texts look cramped | Screen too narrow for the chosen Windows scaling (e.g. Full HD at 150 %) | Set the scaling one step lower (**Windows Settings › System › Display › Scale**, e.g. 125 %) – see [Setup](01_Installation.md), “Screen and Windows scaling”. |
| “Replace ALL existing tags” greyed out / run does not start | No backup folder | Choose a backup folder under “Technology & system” or “Backups” (**Default**). |
| New tags or names missing in the photo manager | It has not re-read the files | Re-read the metadata from the files ([Your photo manager](13_digiKam.md)). |
| Tags change with every run | same photo, same model tagged again | Switch on “Skip pictures already tagged with this AI model”, temperature 0. |
| Two spellings (e.g. HOMAG/Homag) | inconsistent own tags | Enter an own synonym `homag = HOMAG` and switch on “Apply own synonyms to existing tags too” – or “Replace …” in the tag editor. |
| “rock” next to “rocks” | singular/plural | No longer added anew since this version; clean up old tags in the tag editor with “Replace …”. |
| Wrong animal species / brand | Limits of the model | Fixed tags per folder (e.g. “tuna”) – the AI also gets it as a hint; meaningful folder names; correct single photos in the tag editor. |
| Unknown words reported (“Unknown word: …”) | The Windows dictionary does not know the word | Not an error: correct → `Known_Words.txt` (in the folder of the language), nonsense → unwanted tag ([Keywords and libraries](09_Schlagwoerter.md)). |
| “Windows dictionary … not installed” | The tag language (e.g. English) is not installed in Windows | Windows Settings › Time & language › Add a language. Works from the next run; until then tagging happens without a spell check. |
| Tags in two languages (“Oberösterreich” and “Upper Austria”) | The tag language was switched; existing tags stay | Intended. If needed, unify them in the tag editor with “Replace …” ([AI & context](10_KI.md), “Tag language”). |
| Tags come in the wrong language | Tag language different than expected, or it follows the app language | Check the selection on the right of the tab row of “Tag photos” or the tick box under “Technology & system › Language”; the confirmation names the language. |
| Occasion tags are dropped when replacing | The AI cannot see the occasion | Enter them into the protection list beforehand. |
| No place although the place of capture is known | Photo without GPS (“photo without GPS” in the log) | Enter the place as a fixed detail of the folder or set it in the tag editor ([Tag editor](06_Tag_Editor.md)). |
| Place wrong (inaccurate phone GPS) | GPS deviation | “Apply place” in the tag editor – a later run with place lookup may overwrite it again for photos with GPS, though. |
| Faces or pets: “model missing” / “not available” | Folder `modelle` missing next to the EXE | Put the whole folder `modelle` from the package next to the EXE. |
| “Please enter the photo library first” | Field “Photo library” on the page “Faces” empty | Enter the top photo folder with faces that are already named (not the picture folder). |
| Faces: no or hardly any suggestions | Not (completely) learned yet | Let step 1 “Learn names” run through completely once; the status is shown at the step (“✓ done · N faces”). |
| No face search while tagging | Tick box off, comparison mode without “also in comparison mode” or “Analyse only” | The tick box under “Run” shows it; otherwise step 2 “Find faces”. |
| Pets: no suggestions | No animal named yet | Under “Assign animals” select a group under “Unknown” and name it with **New name …** – after that suggestions come. |
| Pets: the same dog twice / tile “double?” | The animal finder recognised an animal twice (e.g. head and whole animal) | Ignore the “double?” tile with **I**. |
| Pets: someone else's dog is suggested | Same breed and colour as your animal | Ignore with **I**; set the slider “Suggestions” one step more cautious. |
| Pets: dog in the background or blurred is missing | Minimum size or minimum sharpness | Lower the values on the page “Pets” (sharpness 0 = off). |

---
