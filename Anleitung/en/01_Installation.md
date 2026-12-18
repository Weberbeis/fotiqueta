# Fotiqueta – Setup

*Part 01 of the manual · back to the [overview](00_Uebersicht.md)*

## What do you need?

| Component | What for | Where from |
|---|---|---|
| **Fotiqueta package** (`Fotiqueta.exe` + folders `exiftool` and `modelle`) | The app with its interface. ExifTool for reading and writing the picture data and the models for face and animal recognition are included. | Windows ZIP from GitHub (Releases) |
| **LM Studio** (or Ollama) | Runs the AI model locally. Without an AI server, faces, pets, tag editor and tools still work (see below). | lmstudio.ai or ollama.com (free) |
| **A vision AI model** | The “brain” that looks at the photos. Recommended: **qwen3-vl-8b-nsfw-caption-v4.5** (factual, does not guess animal species) or **vision-deepresearch-8b** (reads text and labels best) – reasons in [AI & context, models, technology](10_KI.md). | download in the AI server (LM Studio: “Discover”, Ollama: `ollama pull …`) |
| *Photo manager* (optional) | Fotiqueta does not need one – the tags are in the photos. If you use one (e.g. digiKam or Lightroom), you see everything there ([Your photo manager](13_digiKam.md)). | e.g. digikam.org |

**Hardware**

| | Recommended | Note |
|---|---|---|
| Operating system | Windows 10/11, 64-bit | |
| Graphics card | at least 8 GB of video memory – NVIDIA, AMD or Intel Arc (anything LM Studio or Ollama supports) | With 8 GB on NVIDIA about 3 to 5 seconds per photo. Without a suitable graphics card much slower. Face recognition needs no graphics card (about 0.3 s per photo on the processor). |
| Memory | 16 GB | |
| Disk space | about 8 GB for AI server and model | plus space for the backups (as large as the changed photos) |
| Screen | from 1,366 × 768 at 100 % Windows scaling; Full HD at 100 % or 125 % | For small laptops with high scaling see “Screen and Windows scaling” below. |

## Download, unpack, start

Fotiqueta is **not installed**: download the ZIP, unpack it, start `Fotiqueta.exe` – done. You do not need Python or
any other tools for this.

**Step 1 – Download and unpack.** On the project’s GitHub page, under **Releases**, download the file
`Fotiqueta_V…_Windows.zip` and unpack it anywhere, e.g. `C:\Programs_own\Fotiqueta`. It contains
`Fotiqueta.exe`, the folders `exiftool` and `modelle`, the folder `Anleitung` (the manual, one subfolder per language:
English in `Anleitung\en`, German `de`, Spanish `es`; start: `00_Uebersicht.pdf`) and the release notes – **the EXE and the folders must stay next to each other**.

**Step 2 – Install LM Studio.** Download and install the Windows version from lmstudio.ai.

**Step 3 – Download a vision AI model.** In LM Studio, search for *qwen3-vl-8b-nsfw-caption* under **Discover**
(alternative: *vision-deepresearch-8b*; both are Qwen3-VL models with 8 billion parameters). Choose a variant that is
about **2 GB smaller than your video memory** (with 8 GB e.g. “Q3_K_S” with about 6 GB). Larger models are not better
– in the test they invented more and were much slower.

> **Important: the eye icon.** Only models with the eye icon (vision) can look at pictures. Fotiqueta hides
> **embedding models** (name contains “embedding”) and pure text models in the model selection.

**Step 4 – Configure the model** (library → gear icon next to the model):

| Setting | Recommendation | Why |
|---|---|---|
| Context Length | 8192 | Enough for request, picture and answer. |
| GPU Offload | maximum | The whole model runs on the graphics card. |
| Max Concurrent Predictions | **1** | Fotiqueta only ever sends one picture. Higher values make everything much slower (in the test 25 instead of 4 s per photo). |
| Flash Attention | on | Saves video memory. |
| Temperature | does not matter | Fotiqueta sets the temperature itself ([AI & context, models, technology](10_KI.md)). |

**Step 5 – Start the local server.** Under the API for local models: local API server **on**, port 1234, load models on
demand on. Fotiqueta talks to the server at `http://127.0.0.1:1234/v1` (faster than `localhost`, which can lose about
two seconds per connection under Windows).

**Step 6 – Load the model.** Under the loaded instances the model must show as loaded.

**Step 7 – Start Fotiqueta.** Double-click `Fotiqueta.exe`. If Windows warns (“Windows protected your PC”): *More info →
Run anyway*. At the top right next to **Select …** there must be two green chips: **LM Studio · N models** and **ExifTool
13.xx**; if one is red, start the server, click **Select …** and **Apply** – Fotiqueta then asks again. In the field
**AI model** choose the vision model – done.

**On the very first start** a small window **“Sprache · Language · Idioma”** asks for the app language (Deutsch,
English, Español; the language of Windows is suggested). On new installations the **tag language** follows this choice
(tick box “Tag language follows the app language” under **Technology & system › Program**); later both can be changed
separately ([AI & context](10_KI.md), “Tag language”). After that come two short questions: a tip to tidy up the file
names under “Clean up folder” before the first tagging ([Clean up folder](12_Ordner_bereinigen.md)), and whether
Fotiqueta should be added to the **Start menu** and the **desktop** (“Add both”, “Start menu only”, “Desktop only” or “Do
not add”). Both can be created and removed at any time under **Technology & system › Program**: one button each switches
between “Create …” and “Remove …”. Only the shortcut is removed, never the program. After switching to a new version,
Fotiqueta asks on the first start whether the shortcuts should be switched to the new EXE. Only **one** Fotiqueta window can be open – a second start brings the open window to the front.

## Screen and Windows scaling

At 100 % Windows scaling the window needs about **1,210 pixels of width** (German 1,240, Spanish 1,280). With scaling it
gets wider accordingly: about 1,600 pixels at 125 %, about 1,900 at 150 %.

| Screen | Scaling | Fits? |
|---|---|---|
| 1,366 × 768 | 100 % | yes (pages can be scrolled vertically) |
| 1,920 × 1,080 (Full HD) | 100 % or 125 % | yes |
| 1,920 × 1,080 (Full HD) | 150 % (the default on many 13- and 14-inch laptops) | tight: English and German fit, Spanish lacks a few pixels |
| 2,560 × 1,440 and larger | up to 150 % | yes |
| 2,560 × 1,600 | 200 % | tight |

**If it does not quite fit,** set the scaling one step lower: **Windows Settings › System › Display › Scale**, e.g.
150 % → 125 %. Long explanations wrap when the window is narrow; the window cannot be made narrower than needed, so no
button disappears.

## AI server: LM Studio, Ollama or without AI

With **Select …** next to the AI model at the top (or under **Technology & system › AI server**) you choose what
Fotiqueta uses to tag the photos:

| Choice | When | Setup |
|---|---|---|
| **LM Studio** (default) | With an interface for finding and loading models; the model recommendations in this manual refer to it. | As described above; address `http://127.0.0.1:1234/v1`. |
| **Ollama** | Lean, runs in the background, models via command. | Install Ollama (command below), fetch a vision model, e.g. `ollama pull qwen3-vl:8b-instruct`, set the context length to about 8192 in the Ollama settings. When you switch, Fotiqueta suggests the address `http://127.0.0.1:11434/v1`. |
| **Without AI** | Only faces, pets, tag editor, folder details, clean up folder, backups – without automatic tagging. | Nothing. Instead of the model selection the header shows grey “Without AI – no model needed”, the chip next to it is grey, under “Tag photos” only “Analyse only” works – no error messages because there is no model. |

**Other local AI servers** with an OpenAI-compatible interface usually work too. Tried with **Magnitude**: choose “LM
Studio” as the AI server, enter the address `http://127.0.0.1:10100/inference/v1` under “Technology & system”, then
**Select …** and choose the model. The display still says “LM Studio”, and pure text models may appear in the list –
take one that understands pictures. LM Studio remains the recommended way.

**Installing Ollama** (official way, in PowerShell; afterwards `ollama --version` checks the installation):

```
irm https://ollama.com/install.ps1 | iex
```

With **Ollama**, Fotiqueta only shows models that understand pictures. Fotiqueta switches thinking models (e.g.
`qwen3-vl:8b` without “-instruct”) to “no thinking” – still, preferably take the “-instruct” variant (in the test the
thinking variant used more than 6,000 tokens for one photo without answering). Older vision models such as `llava:7b`
run, but are unsuitable: in the test they got lost in endless word lists on 4 of 14 photos, wrote English words into
German tags and invented objects. Do not run LM Studio and Ollama with loaded models at the same time – both share the
video memory.

## Switching to a new version

Unpack the new version as above and start `Fotiqueta.exe`. Your settings, libraries, face and pet data are in
`%APPDATA%\Fotiqueta` and remain valid; whatever belongs to the photos (AI log, reports, folder details) is in the
photo folders anyway.

**New defaults:** sometimes a new version brings a better **default** for a setting – for example “Remove prefixes” now
lists “Parroquia, Gemeinde, Marktgemeinde, Stadtgemeinde” instead of only “Parroquia”. On the first start of the new
version Fotiqueta compares this and reports it in the window **“NEW DEFAULTS”**:

| Your setting | What happens |
|---|---|
| never changed yourself (still on the old default) | The new default applies immediately. The message shows old → new. |
| changed yourself | Your value stays. The message asks once: **Apply new defaults** or **Keep my values**. |
| picture folder, AI model, backup folder, photo library, ExifTool folder | always stay as they are. |

Beforehand Fotiqueta automatically backs up your previous settings; you can get them back under **Technology & system ›
Program › Load settings …** (the backup is under “Open automatic backups”). Each default is only asked about once. In
the libraries (synonyms, unwanted tags, AI rules …) new entries are added in the same way, without touching your
changes ([Keywords and libraries](09_Schlagwoerter.md)).

**Libraries per language (from this version):** every tag language has its own subfolder in the library folder (`de`,
`en`, `es`). On the first start of the new version Fotiqueta moves your existing libraries – including additional files
you created yourself – into the folder `de` (German); the ending “_Deutsch” in the file name is dropped
(`Synonyme_Deutsch.txt` → `de\Synonyme.txt`). Beforehand it creates a backup `Sicherung_vor_Sprachordnern_….zip` in
the library folder. The log reports the move once.

**Language and spelling:** the spell check uses the Windows dictionary of the tag language. For English or Spanish the
language must be installed in Windows (**Windows Settings › Time & language › Language & region › Add a language**); if
it is missing, Fotiqueta reports this once per run and tags anyway – just without the check. A newly installed
dictionary works from the next run, without a restart.

## Moving to a new computer

With two buttons under **Technology & system › Program** you take along everything Fotiqueta knows about your work:

1. **On the old computer:** **Export everything (for a new computer) …** – Fotiqueta asks whether the face data should
   be included (see below) and writes **one ZIP file** (suggested name `Fotiqueta_Export_YYYY-MM-DD.zip` in the folder
   “Downloads”). Take this file along, e.g. on a USB stick.
2. **On the new computer:** unpack and start Fotiqueta as above, then **Import everything …** and choose the ZIP
   file. Fotiqueta checks the whole file first – if it is damaged (e.g. after copying), nothing changes. The previous
   state of the new computer is backed up automatically beforehand (`Vor_Import_…zip` under “Open automatic backups”,
   the last three are kept; face data only if the import replaces it).
3. Afterwards Fotiqueta lists the folders from the settings that **do not exist** on the new computer (e.g. the picture
   folder on a different drive). Adjust them once: picture folder at the top, photo library under “Faces”, backup
   folder under “Technology & system” (**Default** helps there too).

> **Security:** only settings, libraries as text files, face and pet data are imported. Not taken over are the
> **ExifTool folder** and an **AI address that is not on this computer** – both belong to this computer (a planted
> file could otherwise start a foreign program or send photos to a foreign server). After the import Fotiqueta lists
> what it did not take over for this reason. Only import your own export files.

| In the export file | Not in the export file |
|---|---|
| all settings (also own synonyms, unwanted and protected tags, AI rules) | window position, Start menu entry and desktop shortcut (only fit the old computer) |
| all libraries (text files of all languages, also ones you added) | undo logs of “Clean up folder” |
| tag editor settings (e.g. tile size) | automatic settings backups |
| the pet data (learned pets, findings and decisions per folder) | the backups of the runs (usually very large – copy the backup folder yourself if needed) |
| if you wish: the face data | |

**What travels with the photos:** AI log, reports, folder details and the problem photos are **in the
photo folders themselves** – if you copy the photos as usual, all of that comes along.

**Face data:** the learned collection saves you from “Learn names” again on the new computer – as long as the photo
library is there under **the same path** (Fotiqueta remembers the photos by their path; if it is elsewhere, the next
“Learn names” learns anew). Likewise, found faces and your decisions apply per picture folder and only fit with the
same path, otherwise Fotiqueta searches once more. The face data (fingerprints and face pictures) are **biometric
data**: that is why they only come along if you explicitly choose so when exporting – then keep the export file
carefully and do not pass it on. “Delete learned collection and face data …” also removes the automatic backups before
an import that contain face data.

**Pet data:** these are not biometric data of persons and therefore always come along. As with faces, findings and
decisions only fit with the same path of the picture folder.

> **Only the settings?** “Save settings …” and “Load settings …” save or load just the settings as a JSON file (without
> libraries and faces) – handy for trying out different settings.

## Building the app yourself

This is only needed if you want to change the program code or build the EXE yourself – everything about it is in
the part [For experts](16_Fuer_Experten.md).

---
