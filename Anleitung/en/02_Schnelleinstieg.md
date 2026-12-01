# Fotiqueta – Quick start

*Part 02 of the manual · Version: V26.12.01 · back to the [overview](00_Uebersicht.md)*

**The first start in ten steps – without all the details. More in the linked parts.**

> **Everything runs locally on your computer.** No photo leaves the PC. Only exception: if place lookup is on, the GPS
> coordinates (not the photos) go to OpenStreetMap.

## 1. Prepare the AI server

Install **LM Studio** (lmstudio.ai) or **Ollama** (ollama.com) and load a **vision model** (recommendation:
*qwen3-vl-8b-nsfw-caption-v4.5*, for photos with a lot of text *vision-deepresearch-8b*). In LM Studio, **switch on the
server** in the API for local models; Ollama runs by itself after installation (select it in Fotiqueta under
“Technology & system”). An 8B model is enough – larger ones are much slower and not better.
*More: [Installation](01_Installation.md), [AI & context, models, technology](10_KI.md).*

## 2. Start Fotiqueta

Start `Fotiqueta.exe`. The first start asks for the **language** (Deutsch, English, Español) – tags and descriptions
then also come in this language; you can change that under “Tag photos” on the right of the tab row (“Tag language”).
If you wish, the first start creates a desktop shortcut. At the top choose the **picture folder** and the **AI model**,
then **Check** – the chip of the AI server next to it (“LM Studio” or “Ollama”) must be green.
*More: [Installation](01_Installation.md), [Interface](03_Oberflaeche.md).*

## 3. Check the backup

Fotiqueta **always** makes a backup before it changes a photo – every run can be undone. The default backup folder is
`Fotiqueta_Sicherung` in your user folder (outside OneDrive); change it under **Technology & system › Paths**.
*More: [Backups and undo](11_Sicherungen.md).*

## 4. Clean up the folder

Page **“Clean up folder”**, step 1: **Create plan**, have a short look, **Run plan**. This tidies up names like
`IMG_1234 (1).jpg` – best **before** the first tagging. Step 3 sorts loose photos into `YYYY\MM` if you wish.
*More: [Clean up folder](12_Ordner_bereinigen.md).*

## 5. Give good hints

What the AI cannot see, you provide: via **Fixed tags & place …** per folder the occasion, the animal species or the
place for photos without GPS, in the **tag editor** single photos. These tags are safely in the photo and go to the AI
as a hint; a meaningful folder name like “Catfish Danube” helps too (in the test the wrong fish species “carp” dropped
from 27 to 7 photos with it).
*More: [Tag editor](06_Tag_Editor.md).*

## 6. Try it out first

Choose a small folder (or a copy) and use **Comparison mode** on the page **“Tag photos”** – it changes nothing, the
result is in the report (**Open report**). On the first start the **trial run** is also on: Fotiqueta stops after 3
processed photos (in comparison mode: 3 analysed ones).
*More: [Tag photos](04_Fotos_taggen.md).*

## 7. Tag for real

Choose **Normal run**, switch off the trial run and click **▶ Start**. The confirmation lists once more everything that
will be written.
*More: [Tag photos](04_Fotos_taggen.md).*

## 8. Look at the result

At the end a summary appears. Under **Problem photos** you see blurred or otherwise conspicuous photos, in the **tag
editor** you correct single tags. If you use a photo manager, re-read the metadata there afterwards.
*More: [Problem photos](07_Problemfotos.md), [digiKam & other photo programs](13_digiKam.md),
[Checking results and troubleshooting](14_Hilfe.md).*

## 9. Faces and pets (optional)

Page **“Faces”**: enter the **photo library** (top folder with faces that are already named), then the three steps
**Learn names** (about 20 minutes the first time), **Find faces** and **Assign faces**. Page **“Pets”**: **Find
animals**, then under **Assign animals** name a group of similar animals once – after that suggestions come. **Write to
photos** writes the confirmed names – always with a backup.
*More: [Faces & pets](05_Gesichter.md).*

## 10. If something is not right

Page **“Backups”**: select the run and **Undo selected runs** – photos and AI log are then back as before.
*More: [Backups and undo](11_Sicherungen.md), [Checking results and troubleshooting](14_Hilfe.md).*
