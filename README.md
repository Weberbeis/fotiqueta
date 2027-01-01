<img src="docs/bilder/logo.png" alt="Fotiqueta logo" width="96" align="right">

**English** · [Deutsch](README.de.md) · [Español](README.es.md)

# Fotiqueta – the local photo tagger

**Local AI tagging for photos – with faces, pets and a tag editor in one app.**

An AI model that understands pictures looks at every photo and suggests keywords (tags) and a short description.
Fotiqueta cleans up the suggestions, adds the place of capture from the GPS data if you wish and writes everything with
ExifTool into the standard **XMP and IPTC** fields of the picture file – visible in every photo manager (e.g. digiKam or
Lightroom), in Windows search and in many picture programs. Around tagging: face recognition, recognition of your own
pets, tag editor, problem photos, folder clean-up and undo for every run.

> **Everything runs locally.** The photos never leave the computer – no cloud, no account, no fees.
> Only exception: place lookup (can be switched off) sends GPS coordinates to OpenStreetMap.

![Main window](docs/bilder/seite_fotos_taggen_en.png)

## Quick start (Windows)

1. Under **Releases** download the file `Fotiqueta_V27.01.01_Windows.zip` and unpack it. `Fotiqueta.exe` and the
   folders `exiftool` and `modelle` must stay next to each other.
2. Install [LM Studio](https://lmstudio.ai), load a vision model (eye icon), e.g. *qwen3-vl-8b-nsfw-caption-v4.5*, and
   start the local server.
3. Start `Fotiqueta.exe` (the first start asks for the language – choose **English**), choose picture folder and
   model, **Clean up folder**, then first do a **trial run in comparison mode**. For trying things out there are
   **sample photos** (42 photos without people): **Technology & system › Program › Sample photos: Download …**

Recommended procedure (like the sidebar): check folder → clean up folder → folder details for folders whose occasion or place you
know → comparison run on a small folder → normal run → assign faces and animals → problem photos and edit tags →
re-read the metadata in your photo manager (if you use one).

What Fotiqueta is and can do: **[Introduction](Anleitung/en/00_Einleitung.md)**
([PDF](Anleitung/en/00_Einleitung.pdf)) ·
First steps: **[Quick start](Anleitung/en/02_Schnelleinstieg.md)**
([PDF](Anleitung/en/02_Schnelleinstieg.pdf)) ·
In detail: **[Manual – overview of all parts](Anleitung/en/00_Uebersicht.md)**
([PDF](Anleitung/en/00_Uebersicht.pdf)) ·
**[Release notes](Anleitung/en/Release_Notes.md)**

> The manual and the release notes are available in English, German and Spanish; the German manual is the original.

> Windows warns on the first start (“Windows protected your PC”) because the app is not signed:
> *More info → Run anyway*.

> **Screen:** from 1,366 × 768 at 100 % Windows scaling; Full HD at 100 % or 125 %. On Full HD at 150 % (many small
> laptops) set the scaling to 125 % – details in the [setup guide](Anleitung/en/01_Installation.md).

## The AI suggests – you decide

- **Suggestions, not forced changes:** your own tags, people and descriptions stay; fixed tags, the protection list
  and the libraries steer the AI.
- **Test first, then write:** comparison mode and trial run show the result without changing a single photo.
- **Every run can be undone:** Fotiqueta makes a backup before every change – also for tag editor, faces and pets.
- **Open standards:** everything is stored as XMP/IPTC in the picture file itself – no separate database, no lock-in
  to one program.

## Features

- **English, German and Spanish:** interface, messages and manual in three languages – the first start asks for the
  language. Separately you choose the **tag language** (tags, descriptions, place names, spell check and libraries); if
  you like, it follows the app language (tick box “Tag language follows the app language”).
- **AI tags and description** with a local vision model in [LM Studio](https://lmstudio.ai) or
  [Ollama](https://ollama.com) (recommended: *qwen3-vl-8b-nsfw-caption-v4.5*, about 4 seconds per photo on a graphics
  card with 8 GB). Without an AI server, faces, pets, tag editor and tools still work.
- **Your own tags stay untouched:** only earlier AI tags are replaced in a new run; people, your own tags and your own
  descriptions stay. If you explicitly want it, **all** tags can be replaced – a **protection list** keeps occasion tags
  the AI cannot see.
- **Tag editor:** edit tags, description and place of many photos at once – folder tree with photo counts, tiles with
  multiple selection, tags as chips, replace in all selected photos.
- **Folder details:** fixed tags, albums and place of capture per folder – apply to all subfolders, go to the AI as a
  hint and can be written into the existing photos with one click.
- **Albums that last:** an album is a tag “Album/name” in the file – every photo manager sees it, even after switching
  programs. Sort single photos in the tag editor, whole folders via the folder details, sub-albums, rename and export
  as a copy (e.g. for a photo book).
- **Run overview and table of contents:** after every run, tags and description per photo before/after (new in green,
  removed in red) – and a table of contents of what is in the photos now (albums, people, pets, places, photos without
  tags). Both as HTML for any browser.
- **Face recognition (local):** learns from faces that are already named (e.g. in digiKam), suggests the same people in
  new photos and writes confirmed names in the usual standard – with the whole photo in view, no graphics card needed.
- **Recognising pets (local):** finds dogs and cats, learns your own animals the first time you name them and suggests
  them in the other photos; confirmed names go into the photos as the tag “Haustiere/Name”. Other people's animals can
  be ignored with one key press.
- **Good hints instead of guessing:** fixed tags and place of capture per folder, folder name and existing tags as a hint
  to the AI (“tuna” instead of “carp”).
- **Consistent vocabulary:** libraries per tag language for synonyms, brands (about 600 per language), unwanted words,
  known words, protected tags and rules for the AI – as editable text files. Spell check of new tags with the Windows
  dictionary; singular/plural and spelling are matched to your own tags.
- **Always backed up:** every run – also tag editor, faces and pets – can be undone in the app.
- **Trial run and comparison mode:** test models and settings without changing photos; a CSV report for every run.
- **Problem photos:** skip almost black, white or completely blurred shots without AI, report possibly blurred ones – in
  the window “Problem photos” with preview, tag again, tick off and recycle bin.
- **Check folder:** says what needs doing before tagging – duplicate photos, file names, missing place, tags. It only reads.
- **Clean up folder:** an assistant with a checklist – find duplicates, remove “(1)” and spaces from file names, rename
  camera names by capture date, build a folder structure `YYYY`, `YYYY\MM` or `YYYY\MM\DD` (videos with the photos or in a
  separate folder outside), delete empty folders – all with a plan and undo, “Undo everything” at the end. Whatever is
  left (duplicates, sync conflict copies, burst photos …) is handled in the window “Follow-up” with preview, comparison
  copy ↔ original and a recommendation – many duplicates go to the recycle bin at once.
- **Pause:** the AI run, “Check folder” and the duplicate, face and pet search can be paused and resumed – for example
  to save battery on a laptop.
- **Nextcloud albums:** the separate program [Fotiqueta Albums](https://github.com/Weberbeis/fotiqueta-albums) matches the album tags with the
  albums in Nextcloud (not affiliated with Nextcloud GmbH).
- **Moving to a new computer** with a single export file.
- **Help in the app:** “Help for this page” and F1 open the matching part of the manual in the app language; “Check for
  updates” (only on click).

## Important before the first run

- Do a **trial run** – Fotiqueta writes into the picture files (always with a backup).
- **Do not run your photo manager (e.g. digiKam) and Fotiqueta at the same time** (both use the graphics card and the
  files).
- Do not delete the “memory” files (`_Fotiqueta_KI_Tags.json` in the picture folder, CSV reports, backups,
  `%APPDATA%\Fotiqueta`) – details in the manual.

## More screenshots

| | |
|---|---|
| ![Assign faces](docs/bilder/fenster_gesichter_en.png) | ![Assign animals](docs/bilder/fenster_tiere_en.png) |
| ![Faces](docs/bilder/seite_gesichter_en.png) | ![Pets](docs/bilder/seite_haustiere_en.png) |
| ![Tag editor](docs/bilder/fenster_tageditor_en.png) | ![Folder details](docs/bilder/fenster_ordnerangaben_en.png) |
| ![Problem photos](docs/bilder/fenster_problemfotos_en.png) | ![AI & context](docs/bilder/seite_ki_kontext_en.png) |
| ![Keywords](docs/bilder/seite_schlagwoerter_en.png) | ![Metadata](docs/bilder/seite_metadaten_en.png) |
| ![Clean up folder](docs/bilder/seite_ordner_bereinigen_en.png) | ![Backups](docs/bilder/seite_sicherungen_en.png) |
| ![Check folder](docs/bilder/seite_pruefen_en.png) | ![Window Albums](docs/bilder/fenster_alben_en.png) |
| ![Follow-up](docs/bilder/fenster_nacharbeiten_en.png) | ![Technology & system](docs/bilder/seite_technik_en.png) |
| ![Run overview](docs/bilder/fenster_uebersicht_en.png) | ![Albums](docs/bilder/seite_alben_en.png) |

## Feedback

Found a bug, have an idea or a question? Feedback is welcome – a free GitHub account is all you need:

- **Bug or feature request:** [open an issue](https://github.com/Weberbeis/fotiqueta/issues/new/choose) – the form asks for the Fotiqueta version,
  program language and AI server.
- **Questions, tips, ideas:** [Discussions](https://github.com/Weberbeis/fotiqueta/discussions).
- **Security issue:** please report it privately via [Security → Report a vulnerability](https://github.com/Weberbeis/fotiqueta/security).

Issues and discussions are public: please do not attach private photos, names or personal folder paths.

## For experts: running from source, building it yourself, tests

Not needed for working with Fotiqueta – the Windows ZIP is enough. If you want to change the code, build the EXE
yourself or run the tests, everything is in **[For experts](Anleitung/en/16_Fuer_Experten.md)**.

## Licence and sources

- Fotiqueta: **MIT licence** – see [LICENSE](LICENSE). No warranty.
- Bundled third-party components (Python, Tcl/Tk, openai, Pillow, geopy, numpy, onnxruntime, PyInstaller bootloader,
  ExifTool and others) are under their own licences – see [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
- Face models from the OpenCV model zoo: YuNet (MIT) and SFace (Apache 2.0); animal models: NanoDet-Plus (Apache 2.0,
  OpenCV model zoo) and DINOv2 small (Meta, Apache 2.0) – licence texts in the folder `modelle`.
- [ExifTool](https://exiftool.org) by Phil Harvey reads and writes the metadata.
- Location data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (Nominatim, at most one request
  per second).
- LM Studio, Ollama and the AI models are not included and are downloaded by everyone themselves; their licences apply.

## Background

- Fotiqueta (called “Foto-Tagger” until it was renamed) was developed with AI assistance (programming, tests,
  debugging and code review by several AI assistants). Planning, testing on real photos and all decisions lie with the
  publisher.
- Fotiqueta is an independent open-source project and not connected with other programs of similar names.
