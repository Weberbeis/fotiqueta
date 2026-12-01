# Fotiqueta – Introduction

*Part 00 of the manual · Version: V26.12.01 · back to the [overview](00_Uebersicht.md) · continue with the [Quick start](02_Schnelleinstieg.md)*

## What Fotiqueta is for

A large photo collection is only as good as its search. If you have thousands of pictures, you will only find “the dog
on the beach” quickly if the photos are **tagged** – that is, if they carry suitable keywords (tags) and a short
description. Doing that by hand is hardly possible for many pictures.

Fotiqueta does it automatically: an **AI model that can understand pictures** looks at every photo and suggests
keywords and a short description. Fotiqueta checks and cleans up these suggestions and writes them **directly into the
picture file** (standard fields XMP and IPTC). That makes the tags visible in every photo manager (e.g. digiKam or
Lightroom), in Windows search and in many picture viewers – and they are kept when the files are copied.

Around tagging, Fotiqueta also covers the rest of the work on a photo collection: **face recognition** learns from faces
that are already named and suggests the same people in new photos; in the same way Fotiqueta recognises **your dogs and
cats**. The **tag editor** changes the tags and place of many photos at once by hand; with **fixed tags & place per
folder** you give a folder its occasion, animal species or place of capture. The window **“Problem photos”** collects
blurred, black or otherwise conspicuous shots, **“Clean up folder”** tidies up names like `IMG_1234 (1).jpg` and sorts
by year/month, and under **“Backups”** every run can be undone.

**Three languages:** Fotiqueta speaks **German, English and Spanish**. On the first start it asks for the app language
(interface and messages). Separately from that you choose the **tag language** – the AI writes tags and descriptions in
it, and place names, the spell check and the libraries follow it. So you can, for example, use the English interface
and tag in German ([AI & context](10_KI.md), “Tag language”).

> **Usable without local AI too – with limits.** If you do not (yet) have an AI model on your computer, set the AI
> server under “Technology & system” to **“Without AI”**. Then only the automatic tagging is missing. Still working:
> recognising and naming faces, recognising pets, the tag editor, fixed tags & place per folder, clean up folder,
> backups and the inventory (“Analyse only”). Face and animal recognition bring their own small models and need no AI
> server ([AI & context](10_KI.md)).

### What exactly it does

| Step | What happens |
|---|---|
| 1 Inventory | All photos (JPG, PNG, WebP) in the chosen folder and all subfolders are read – with existing tags, description, people, capture time and GPS position. |
| 2 AI analysis | A reduced copy of each photo goes to the AI model on your computer. Sent along are the capture time (for the time of day), your existing tags and the folder name (so that the AI adds instead of guessing). |
| 3 Clean-up | Filler words are dropped, terms are unified (“dogs” → “dog”), brands get their official spelling, generic terms next to more precise ones are left out (“vehicle” next to “truck”), singular/plural and spelling are matched to your own tags, unknown words are reported. |
| 4 Place | If the photo has GPS data, place, state and country are determined and added as tags (optional, OpenStreetMap). Photos without GPS can get the place from the fixed details of the folder. |
| 5 Back up and write | Before writing, the previous state of the photo is backed up – always, per run. Then tags, description and place fields are written. The modification date of the file is kept. |
| 6 Remember and report | A log remembers which tags come from the AI and from which model – so they can be replaced specifically later. At the end a report is created as a CSV file. |
| 7 Faces and pets (optional) | After tagging, the faces and pets in the processed photos are searched. Names only go into the photos once you confirm and write them under “Assign faces” or “Assign animals” ([Faces & pets](05_Gesichter.md)). |

### What stays protected

| Kept | Added or replaced |
|---|---|
| your own tags, also from other photo programs (exceptions on the right) | new AI tags and place names |
| names of people and pets – changed only when you confirm it under “Assign faces” or “Assign animals” | a description where there is none yet |
| your own descriptions | if you wish: a description written earlier by Fotiqueta |
| protected tags (protection list), also when replacing | in a repeated run: only the tags set earlier by the AI |
| picture content and quality | only at your explicit request also your own tags: “Replace ALL existing tags”, “Also remove unwanted words from existing tags”, changes in the tag editor |
| the modification date of the file | fixed tags per folder written by a run: removed by the next run as soon as they are no longer in the details |

---
