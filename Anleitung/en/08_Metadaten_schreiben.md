# Fotiqueta – Writing metadata

*Part 08 of the manual · back to the [overview](00_Uebersicht.md)*

## Sub-tab “Metadata”

Under “Tag photos › Metadata” you specify **what** is written into the photos and how what is already in them is
treated.

| Frame | Setting | Effect / recommendation |
|---|---|---|
| Existing metadata | Replace earlier AI tags instead of piling them up | In a new run only the earlier AI tags are exchanged; your own stay. **Recommendation: on.** |
| | Replace descriptions written by Fotiqueta | For switching to a better model ([AI & context, models, technology](10_KI.md)). Your own descriptions or ones changed in another program always stay. |
| | Recognise old AI tags from earlier CSV reports | For photos that were tagged before the AI log existed. |
| | Copied folders: treat earlier Fotiqueta content as AI content | Default: on. If a photo carries the Fotiqueta marker, but there is no AI log in the folder (e.g. a copy), the existing subject tags and a description written earlier count as earlier AI content and are replaced. Own tags that were added after the earlier run would be replaced too – the backup covers that. People always stay. |
| File, standard & report | Shorten IPTC values to the standard (XMP keeps the full text) | IPTC only allows limited lengths. |
| | Save CSV report in the picture folder | `_Tagging_Auswertung_DATE.csv`, in comparison mode `_Tagging_Vergleich_DATE.csv` ([Checking results and troubleshooting](14_Hilfe.md)). |
| Replace all existing tags | **Replace ALL existing tags (also own ones)** | Default: off. **Caution:** all subject tags of a photo are replaced by the new AI tags – also ones you set yourself and the tag hierarchy (TagsList, Lightroom). Only **people**, **pet names** (“Haustiere/…”), **place tags** (place, state, country, branch “Orte/…”) and **protected tags** (protection list) stay; fixed tags per folder are added back. Only with a backup folder – see below. |
| Tag hierarchy | Also enter AI tags into the tag hierarchy | The hierarchy fields TagsList (read e.g. by digiKam) and HierarchicalSubject (read e.g. by Lightroom). Only for photos that already have a tag hierarchy. |
| | Parent tag | AI tags appear below it in the hierarchy, e.g. “KI-Tags/dog” – easy to find and to delete together. |
| | Use existing tag hierarchy | Instead of “KI-Tags/dog” an existing path such as “Animals/dog”. |

The capture date and the modification date of the files **always** stay unchanged, and photos with nothing to change
are never rewritten (spares NAS and cloud storage) – there is no setting for this.

**The only exception – Nextcloud:** the Nextcloud client only uploads a changed file if its size or its modification
date has changed. If a photo keeps the same size after writing (e.g. one tag swapped for another of the same length),
Fotiqueta therefore moves the modification date by **one second** in folders synced by the Nextcloud client –
alternately forward and back, so it always stays at the original date. The capture date in the photo never changes.

You edit people under “Faces”; after writing, re-read the metadata in your photo manager
([Your photo manager](13_digiKam.md)).

### What is written

| Content | Fields |
|---|---|
| Tags | XMP `dc:Subject`, IPTC `Keywords`; depending on photo and setting also the hierarchy fields `TagsList` (digiKam, with parent tag) and `HierarchicalSubject` (Lightroom) |
| Description | XMP `dc:Description`, IPTC `Caption-Abstract` – only where there is no own description yet |
| Place | XMP/IPTC city, state, country together with place tags (Fotiqueta never changes the GPS coordinates themselves) |
| Marker | “ExifTool (Fotiqueta)” in the editing history (XMP) – this is how Fotiqueta recognises its own photos later; it is set only once |

## Replacing all tags

Intended for collections whose old tags (also from other programs) are no longer right. This is the best way to go
about it:

1. Enter tags the AI cannot see (occasions like “company party”, “business trip”, clubs) into the **protection list**
   beforehand ([Keywords and libraries](09_Schlagwoerter.md)) – otherwise they are dropped.
2. Choose a **copy** of a small folder and switch on the tick box.
3. Run it in **comparison mode** – the report shows what would be dropped and what would be added. The photos stay
   unchanged.
4. Under “Run” switch off **“Skip pictures already tagged with this AI model”** and **“Skip all already tagged
   pictures”** – otherwise photos that are already tagged are not processed at all.
5. Then start the **normal run**. Without a **backup folder** the tick box is greyed out and the run does not start –
   only this way can the whole run be undone under “Backups”. The confirmation explicitly mentions the tick box.
6. Afterwards **re-read the metadata** in your photo manager (digiKam: “Reread metadata from files”) – otherwise it
   keeps showing the old tags from its database.

As long as the tick box is on, the existing tags do **not** go to the AI as context (otherwise it would repeat the wrong
ones). Tags you set beforehand in the tag editor are also dropped – except the protection list and fixed tags per
folder. Descriptions are not replaced – the tick box “Replace descriptions written by Fotiqueta” applies to them. If the
result does not fit, the run can be undone under “Backups”.

---
