# Fotiqueta – Faces & pets

*Part 05 of the manual · back to the [overview](00_Uebersicht.md)*

This part describes two tools that work the same way: **face recognition** (people, page “Faces”) and **recognising your
pets** (dogs and cats, page “Pets”, further down).

## Page “Faces”

Face recognition finds faces in your photos, suggests names and writes confirmed names into the photos in the usual
standard – read e.g. by digiKam and Lightroom. **Everything runs locally**, without a graphics card (about 0.3 s per
photo) and also without an AI server. It is based on two freely licensed models in the folder `modelle` next to the EXE:
YuNet finds the faces, SFace creates a “fingerprint” per face.

### In three steps

At the top is the **photo library**: the **top folder of all photos** in which faces are already named – e.g. in your photo manager
or with Fotiqueta (usually your whole pictures folder). Do not confuse it with the **picture folder** in the header that
is currently being processed. Below are the three steps, each with its status:

| Step | Button | Effect |
|---|---|---|
| **1** | **Learn names** | Reads all faces already named in the photo library and remembers what your people look like. The first time it takes a while: reading the existing names (about 5 minutes for some 15,000 photos), then about 0.3 s per photo with a face (about 20 minutes in total). After that only new or changed photos. |
| **2** | **Find faces** | Finds the faces in the picture folder including subfolders, also without tagging – e.g. for old folders that are already tagged. Photos already examined and unchanged are skipped. |
| **3** | **Assign faces** | Opens the window for confirming (below) – “37 open” gives the faces waiting for a decision. |

The **next open step** has a blue frame and the blue button; finished steps show “✓ done”, later ones are grey (“after
step 1”). A red chip says what is missing (“open · never learned”, “not searched yet”), an orange one when what was
learned is out of date (“312 new photos since learning”). The line below sums up and leads straight on with **“Continue
with step N →”**. The number chip next to “Faces” in the sidebar gives the open faces in the picture folder; when everything is
searched and assigned, it shows a green ✓.

While learning, finding or writing is running, a row with **Pause** (left, yellow) and the red button **Stop** (right)
appears below. **Pause** stops before the next photo, **▶ Resume** continues there; the pause does not count
towards the remaining time ([Interface](03_Oberflaeche.md), “Start, pause and stop”). Stop also works while the
existing names are being read; whatever has been learned or found up to then stays saved, next time it continues from
there. Progress and remaining time are shown above the log at the bottom – already while reading the names, which takes
a few minutes for large folders.

As long as a run or a task is working anywhere, the buttons of the pages “Faces” and “Pets” are grey (“A task is in
progress”); afterwards the numbers are back.

**Recommended order:** let **Learn names** run through completely once, then tag or find faces – then the suggestions
come immediately. Learning later also works retroactively: the suggestions are recalculated from the saved fingerprints
when the window opens; finding again is not necessary.

### While tagging

| Setting | Effect |
|---|---|
| Search for faces right away while tagging | After the last photo of a normal run, the faces of the processed photos are searched. Names are **not** written in the process – that only happens under “Assign faces”. |
| also in comparison mode | Also searches after a comparison run (also writes nothing). Only available if “search right away” is on. With “Analyse only” there is never a search. |

The tick box “Search for faces right away while tagging” is also under “Tag photos › Run” – it is the same setting. The
same goes for the tick box for pets.

### Display & suggestions

*Minimum width of a face* (default 80 pixels) and *minimum sharpness* (100) hide small or blurred faces. *Suggestions*
(cautious … generous) determines from what similarity a name is suggested; *Group unknown faces* (strict … loose) how
similar unknown faces must be to count as the same person. **Defaults** resets everything. Changes take effect
immediately in the open window. The button **Settings …** in the window leads here.

### Privacy & person branch

The fingerprints and face pictures are **biometric data**. They stay on this computer in `%APPDATA%\Fotiqueta\Gesichter`;
**Delete learned collection and face data …** removes them completely (also from the automatic backups before an
import). When moving to a new computer they only come along if you explicitly choose so
([Setup](01_Installation.md)). *Branch for names of persons* (default “Personen”, as usual in German photo
collections) is the branch under which the person tags are stored.

## Window “Assign faces”

Opened via step 3 on the page **Faces** or from the line “Assign now →”. If photos have
not been searched yet, Fotiqueta first asks: **Search now** (the window opens afterwards), **Open right away** (these
photos are then missing in the window) or **Cancel**.

| Area | Contents |
|---|---|
| Header | Name of the picture folder, “Open: N faces in M photos”; **Reload**, **Settings …**, **Close**. |
| Groups (left) | **Suggestions** – per person with a person picture; **Unknown** – “Unknown 1, 2 …” (similar unknown faces of the same person) and “Single”; **Already named in the photos** – first “Check” (existing names that look clearly more like another person; key B “Keep existing name”; only appears when there is something to check), below that **one group per person** with person picture and count, e.g. “Anna (12)” – so you see who is already named in the folder (also names kept with B); **Done / put back** – Later, Confirmed, Ignored, No face. |
| Faces (middle) | Tiles with the similarity as a badge at the top left of the picture, below it name and status in the colour of the type (see below). Picture size Small/Medium/Large at the top right; for “Large” Fotiqueta cuts sharper pictures from the photos. “new” marks freshly calculated suggestions. If only **one** person has been learned, there is at most “please check” – “certain” needs the comparison with a second one. |
| Preview (right) | **The whole photo** with all faces and their names or suggestions – a click opens the large view with zoom, in which the keys also work. Below: suggestion, similarity and the next most similar person; the buttons stay fixed at the bottom. |

**Colours of the tiles:**

| Display | Meaning |
|---|---|
| **certain** – green text, no frame | The suggestion fits very well. |
| **please check** – yellow frame | Similar but not clear: have a look. |
| **unknown** – grey frame | No matching name known. |
| **✓ confirmed** – dark green frame | Already decided, not necessarily written to the photos yet. |
| **different name** – thick red frame | The suggestion has changed in the meantime and no longer fits the open group. |

| Action | Key | Effect |
|---|---|---|
| Confirm: *name* | Enter | Take over the suggestion (for all selected faces). |
| Other name … | N | Choose from the list – at the top the 3 most similar people with person picture. |
| New name … | Ctrl+N | Type a new name; it immediately becomes the basis for further suggestions. |
| Later | S | Name important, but not known right now – comes back. |
| Ignore (do not assign) | I | Real but unimportant faces (party, street, beach) – never shown again. |
| No face (false detection) | K | A face was detected where there is none. |
| Open again | O | Reset the decision. |
| Undo | Ctrl+Z | Take back the last decision (also survives a restart). |
| Select | Ctrl+A, drag a frame, Ctrl/Shift+click, space bar | Several faces at once; buttons show the number (“Confirm (3)”). |
| **Select certain ones** | – | Selects only the green faces of the group; then confirm them together with Enter. Good for large groups that also contain uncertain suggestions. |

The keys are fixed letters (from the German words) in every language; the buttons show them.

**Different name in the group:** above the pictures it then says e.g. “1 different name: Ben – show”. A click jumps to
the face; the space bar removes it from the selection. Hover over **Confirm** to see all names with their number.

**Large view with zoom:** the mouse wheel zooms in at the mouse pointer (up to eight times); hold the mouse button and
drag to move the view. At the bottom right there are also **−**, **+** and **Whole picture** (keys −, +, 0). A click
on another face selects it.

After every decision the suggestions are recalculated: **name a new person once – and the same person is suggested
immediately in the other photos.** (Tried out: a new person named once, 62 further faces suggested immediately, 67 photos
written, all correct.) “Ignore all remaining unknown …” tidies up after looking through; “As person picture” chooses the
picture of a person in the list.

**Write to photos** (bottom right, green as soon as something is open) writes all confirmed names as face regions (MWG
and Microsoft) and person tags (TagsList “Personen/…”, Lightroom hierarchy, Subject, IPTC) – in the usual standard read
by photo managers such as digiKam and Lightroom. Existing names can also be corrected this way. If a photo does not have
a tag list yet, Fotiqueta creates it with the existing keywords.

- **Always with a backup**, regardless of the mode under “Tag photos” – undo under “Backups” (kind “Assign faces”;
  without a backup folder as a `…_original` file next to the photo).
- The window disappears for that time, writing continues in the main window (progress with bar and remaining time, “Photo 3 of 64”, in
  the log of the page “Faces”). The main window comes to the front; afterwards the assign window is back.
- **Pause** and **Stop** take effect before the next photo; the remaining names stay confirmed and can be written later.
- Closing with confirmed names not yet written: question **Write now / Later (stays saved) / Cancel**. **Esc** also
  closes (with the same question).
- **Re-read the metadata in the photo manager afterwards** (digiKam: “Reread metadata from files”, see
  [Your photo manager](13_digiKam.md)) – otherwise it keeps the old names. Before writing for the first
  time, best try it on a copy of a few photos.

> **Limits:** babies and toddlers are easily confused; very small, blurred or strongly turned faces are hidden.
> “certain” suggestions were practically always right in tests; “please check” should be looked at.

## Page “Pets”

Fotiqueta finds **dogs and cats** in your photos and recognises **your own pets**. Confirmed names go into the photos as
the tag **“Haustiere/Name”** (e.g. “Haustiere/Cora”) – photo managers such as digiKam show them under “Haustiere”
(German for “pets”), separate from the people. Everything runs locally and without a graphics card (about 0.12 s per
photo). It is based on two freely licensed models in the folder `modelle`: NanoDet finds the animals, DINOv2 creates a
“fingerprint” per animal.

Unlike faces, **no preparation** is needed: Fotiqueta learns while you assign. The first time you name a group of
similar animals – after that the same animals are suggested in the other photos.

### In two steps

| Step | Button | Effect |
|---|---|---|
| **1** | **Find animals** | Finds dogs and cats in the picture folder including subfolders. Photos already examined and unchanged are skipped. |
| **2** | **Assign animals** | Opens the window for naming and confirming (below) – “5 open” gives the animals waiting for a decision. |

Status, colours and the line “Continue with step N →” or “Assign now →” work as for faces; the number chip next to “Pets”
in the sidebar gives the open animals (✓ when everything is done). While finding, learning or writing is running, the red button **Stop** appears –
the state so far stays saved. **Pause** is to its left.

### While tagging

| Setting | Effect |
|---|---|
| Search for pets right away while tagging | Default: on. After the last photo of a normal run, the animals in the processed photos are searched. Names are **not** written in the process. |
| also in comparison mode | Also searches after a comparison run (also writes nothing). Only available if “search right away” is on. With “Analyse only” there is never a search. |

### Display & suggestions

| Setting | Effect |
|---|---|
| Minimum size of a pet | 64 pixels is the default (shorter side, relative to a photo with a 1,600 px long side). Smaller animals – far away, in the background – are not shown. |
| Minimum sharpness of a pet | 40 is the default, 0 = off. Blurred animals are not shown. Its own scale, not comparable with the face sharpness; dark animals naturally have lower values. |
| Suggestions / Group unknown | Sliders as for faces; the middle is the setting tried out in the test. **Defaults** resets everything. |

### Learning, privacy & branch

The pet data (fingerprints, cut-outs, your decisions per folder) stay on this computer in `%APPDATA%\Fotiqueta\Tiere`;
**Delete animal data …** removes them (the names in the photos stay). These are not biometric data of persons – so they
always come along when moving to a new computer ([Setup](01_Installation.md)).

**Learn from the photo library** is only needed if pet names are already in photos of the photo library as the tag
“Haustiere/Name” (page “Faces”) – e.g. on a second computer or after “Delete animal data”. It learns from photos with
exactly one animal and one name. *Branch for pet names* (default “Haustiere”) is deliberately not called “Tiere”
(“animals”): many collections keep animal species there (“Tiere/Hund”). **Everything under this branch counts as a pet
name** – so do not file animal species there (not “Haustiere/Hund”). A nested branch such as “Tiere/Haustiere” also
works; leaving it empty does not.

Pet names are **protected** like names of people: no AI run, no “Replace ALL existing tags” and no list of unwanted
words removes them. In the tag editor they appear as normal tags and can be corrected there too; it works better here,
though, because Fotiqueta learns from it.

## Window “Assign animals”

Layout, keys, large view, selecting and undo are the same as in the window “Assign faces” (above). The differences:

| Area / action | For pets |
|---|---|
| Groups | **Suggestions** per animal with an animal picture; **Unknown** – groups of similar animals and “Single”; **Already named (tag “Haustiere/…”)** – “Check” (only when there is something to check) and one group per animal with count, e.g. “Cora (64)”. |
| First start | There are no suggestions yet. Select a group under “Unknown” (Ctrl+A) and name it with **New name …** (Ctrl+N) – similar photos of the same situation often end up together in one group. After that suggestions come in other photos. |
| Ignore | **I** – a real animal, but not yours (someone else's dog, an animal in the zoo): never shown again. “Ignore all remaining unknown …” clears away foreign animals in one go. |
| No animal | **K** – the animal finder was wrong (stone, shadow, cushion …). |
| “double?” | Tile with a yellow frame, “double?” and “like Cora”: the animal strongly resembles a name that has **already been given in this photo** – usually the same animal found twice. Ignore with **I** (or K); if it is a different animal after all, assign a name. |
| Write to photos | Only writes the tag “Haustiere/Name” (TagsList, Lightroom hierarchy “Haustiere\|Name”, Subject, IPTC) – **no frame**. Always with a backup, undo under “Backups” (kind “Assign animals”). A correction removes the old name – unless another animal in the photo still has it; a person of the same name keeps their keyword. |

Afterwards **re-read the metadata** in the photo manager (digiKam: “Reread metadata from files”).

> **Experience from the test** (own photos from two years): the own dog was recognised over months and situations
> (indoors, snow, meadow, car), another dog stayed cleanly separate, and no foreign animal got a “certain” name. False
> detections of the animal finder (stones, shadows) get no suggestion by themselves.
> **Limits:** the dog/cat label of the animal finder is unreliable (lying dogs often count as cats) and is therefore
> never written as a tag. The biggest risk is foreign animals **of the same breed and colour** – so look at suggestions
> briefly, as with faces. If only **one** animal has been learned, there is at most “please check”. A small second
> animal lying almost completely on or in front of a large one (puppy on the dog) is not found – deliberately, so that
> the same dog is not counted twice (head and whole dog).
