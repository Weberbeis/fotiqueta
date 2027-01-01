# Fotiqueta – Quick start

*Part 02 of the manual · back to the [overview](00_Uebersicht.md)*

**The first start in ten steps – without all the details. More in the linked parts.**

> **Everything runs locally on your computer.** No photo leaves the PC. Only exception: if place lookup is on, the GPS
> coordinates (not the photos) go to OpenStreetMap.

## 1. Prepare the AI server

Install **LM Studio** (lmstudio.ai) or **Ollama** (ollama.com) and load a **vision model** (recommendation:
*qwen3-vl-8b-nsfw-caption-v4.5*, for photos with a lot of text *vision-deepresearch-8b*). In LM Studio, **switch on the
server** in the API for local models; Ollama runs by itself after installation (select it in Fotiqueta under
“Technology & system”). An 8B model is enough – larger ones are much slower and not better.
*More: [Setup](01_Installation.md), [AI & context, models, technology](10_KI.md).*

## 2. Start Fotiqueta

Start `Fotiqueta.exe`. The first start asks for the **language** (Deutsch, English, Español) – tags and descriptions
then also come in this language; you can change that under “Tag photos” on the right of the tab row (“Tag language”).
If you wish, the first start adds Fotiqueta to the Start menu and the desktop. At the top choose the **picture folder** and the **AI model**,
– the chip of the AI server next to it (“LM Studio” or “Ollama”) must be green. **Select …** switches between LM Studio,
Ollama and “Without AI” and asks the server again.
*More: [Setup](01_Installation.md), [Interface](03_Oberflaeche.md).*

## 3. Check the backup

Fotiqueta **always** makes a backup before it changes a photo – every run can be undone. The default backup folder is
`Fotiqueta_Sicherung` in your user folder. Another drive with plenty of space is better; change it under **Technology & system › Paths**.
*More: [Backups and undo](11_Sicherungen.md).*

## 4. Clean up the folder

For a new folder, start with **“Check folder” › Start check**: Fotiqueta says what needs doing before tagging.

After that, the page **“Clean up folder”** guides you step by step: **1 Find duplicates**, **2 Clean up file names**
(tidies up names like `IMG_1234 (1).jpg`), **3 Build folder structure** (sorts loose photos into `YYYY\MM` if you
wish), **4 Look at what is left**. In each step: **Create plan**, have a short look, then **Apply and continue →** – or
**Skip step**. Best **before** the first tagging.
*More: [Clean up folder](12_Ordner_bereinigen.md).*

## 5. Give good hints

What the AI cannot see, you provide: on the page **Folder details** per folder the occasion, the animal species, an album
or the place for photos without GPS, under **Edit tags** single photos. These tags are safely in the photo and go to the AI
as a hint; a meaningful folder name like “Tuna Mediterranean” helps too (in the test the number of photos with a wrong fish species dropped from 27 to 7 with it).
*More: [Edit tags and folder details](06_Tag_Editor.md).*

## 6. Try it out first

For trying things out safely there are **sample photos**: **Technology & system › Sample photos › Download …**
(42 photos without people, about 42 MB) – afterwards they can be chosen as picture folder right away.
Or choose a small folder (or a copy) and use **Comparison mode** on the page **“Tag photos”** – it changes nothing, the
result is shown by the **run overview** (or **Open comparison**). On the first start the **trial run** is also on: Fotiqueta stops after 3
processed photos (in comparison mode: 3 analysed ones).
*More: [Tag photos](04_Fotos_taggen.md).*

## 7. Tag for real

Choose **Normal run**, switch off the trial run and click **▶ Start**. The confirmation lists once more everything that
will be written. During the run the button turns into **Pause** (stops before the next photo, e.g. to save battery on a
laptop) and then into **▶ Resume**; **■ Stop** next to it ends the run.
*More: [Tag photos](04_Fotos_taggen.md).*

## 8. Look at the result

At the end a summary appears. The **run overview** shows per photo which tags were in it before and after; the **table
of contents** (button **Contents**) shows what is in the photos now. Under **Problem photos** you see blurred or
otherwise conspicuous photos, in the **tag editor** you correct single tags and sort photos into **albums**. If you use a photo manager, re-read the metadata there afterwards.
*More: [Problem photos](07_Problemfotos.md), [Your photo manager](13_digiKam.md),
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
