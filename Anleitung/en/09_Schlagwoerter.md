# Fotiqueta – Keywords and libraries

*Part 09 of the manual · back to the [overview](00_Uebersicht.md)*

## Sub-tab “Keywords”

Under “Tag photos › Keywords” is everything Fotiqueta does with the AI's suggestions **afterwards**: how many tags, which
spelling, what is dropped and what stays protected. What the AI is told beforehand (context, folder name, template,
main categories) is under [AI & context](10_KI.md).

| Frame | Setting | Effect / recommendation |
|---|---|---|
| Number of tags & matching | At least / Desired / At most | With fewer usable tags than the minimum number, Fotiqueta asks once more. If that is still not enough, they are written anyway; a photo that already has AI tags stays unchanged. Both are listed among the problem photos. Desired e.g. “4-6” – fewer = fewer guesses. More than the maximum is cut off. |
| | Match singular/plural to existing tags | “shelves” becomes your “shelf” – only for terms you already use, and only towards the base form. If a photo already has “rocks”, “rock” is not added on top (the existing spelling wins; note in the report). The rules apply per tag language (English “boxes” → “box”, Spanish “árboles” → “árbol”, German “Lagerregale” → “Lagerregal”). This also works within one run: if the AI first writes “market stalls” and later “market stall”, the later photo also gets “market stalls” – the form used first wins. |
| | Leave out generic terms if a more precise one exists | No “vehicle” next to “truck”, no “pipe” next to “sewer pipe”. Own tags and place tags are never removed. |
| | Occasion from the folder name as a tag for every photo | Default: on. If an occasion is in the folder name (“wedding”, “birthday”, “confirmation” …), **every** photo of the folder gets this tag – otherwise the AI names it only for some of the photos and resorts to “outing” or “party”. Does not count towards the minimum number. |
| Checks | Check spelling of new tags (Windows dictionary) | Default: on. See “Spelling” below. |
| | Leave out words the dictionary does not know | Default: off. Strict: unknown words are dropped – also brands and rare but correct words. If no AI tag at all remains, the photo stays unchanged; if there are fewer than the minimum number, this only applies to photos that already have AI tags – earlier AI tags are not removed without replacement. |
| | Allow kinship (mother, brother, grandma …) as a tag | Default: off. The AI cannot see kinship, it only guesses (“mother and brother” next to a teenager). Real names come from face recognition. |
| | Also remove unwanted words from existing tags | Default: off. Otherwise unwanted words only apply to new AI tags; on = existing tags like “mother” also disappear (never names of people or pets, never protected tags). With a backup. |
| | Apply own synonyms to existing tags too | Default: off. On = your **own** synonyms (field and `Custom_Synonyms.txt`, not the built-in library) also change tags that are already in the photo – e.g. `tuna = Tuna` turns an old “tuna” into “Tuna”, also in the tag hierarchy. Never for names of people or pets. The log shows “(adjusted: tuna → Tuna)”. With a backup. |
| Own lists & libraries | Unwanted tags (comma-separated) | In addition to the library – these words are never written, not even as part of a multi-word AI tag (“children confirmation” is dropped if “children” is unwanted; “children's room” stays). First names from folder names are best entered here. **Move to library** writes them into `Unwanted_Tags.txt` and empties the field. |
| | Own synonyms (one line per entry: old = new) | Take priority over the libraries and apply exactly as written, e.g. `homag = HOMAG`. **Move to library** writes them into `Custom_Synonyms.txt` and empties the field – they work the same there. |
| | Protected tags (protection list active) | See “Protection list” below. **Move to library** writes the entries into `Protected_Tags.txt`. |
| (title line of the card) | Libraries: N files / Open libraries | On the right in the heading “Own lists & libraries”: number of files (the “i” shows the entries per kind) and the folder of the libraries. |

> **Open file and Move to library:** below the three fields “Unwanted tags”, “Own synonyms” and “Protected tags” there
> are two buttons each. **Open file** opens exactly the matching library file of the chosen tag language in the text
> editor (one line per entry, “#” in front switches a line off). **Move to library** writes the entries of the field
> into this file and empties the field – settings and library are backed up automatically beforehand. Entries that the
> library would read differently (e.g. “#” at the start or a comma) stay in the field; the message names them. Both
> take effect from the next run.

> **Per tag language:** the fields **Unwanted tags**, **Own synonyms** and **Protected tags** (here) as well as **Own
> rules** and **Main categories** (under “AI & context”) exist once for each tag language. If you switch the tag
> language, the fields show the entries of that language – your entries for the other language are kept and come back
> when you switch back.

Built in and not switchable: words from the request itself (in German “Anlass”, “Ordner” …, in every tag language the
matching words) and “person”/“people” never become tags. An underscore in an AI tag always becomes a space
(“Remote_control” → “Remote control”).

> **Tip – a general term instead of an invented word:** if the AI writes e.g. “waterfish” instead of “fish”, an own
> synonym `waterfish = fish` helps. Merged words like “DigitalScale” can be handled the same way as a synonym
> (`DigitalScale = scale`) or as an unwanted tag.

### Protection list

Some tags the AI can never see – the occasion (“company party”, “business trip”), the club, a project. So that they are
not dropped, you enter them into the **protection list**. As long as **“Protection list active”** is ticked, these tags
stay wherever existing tags could be dropped: with “Replace ALL existing tags”, with “Replace earlier AI tags” and with
“Also remove unwanted words from existing tags”.

- One tag per line, in the field or in `Protected_Tags.txt`. **`Clubs/*`** protects a whole branch of the tag hierarchy
  (e.g. “Clubs/Fire brigade”). Fixed tags per folder that were taken out of the details also stay if they are on the
  protection list.
- In the **tag editor** a right-click on a tag protects it immediately (“Protect tag” / “Remove protection”,
  [Tag editor](06_Tag_Editor.md)).
- The start line of a run gives the number of protected tags; the log shows “protected: …”.
- Tick box off = behaviour as without a protection list; the entries are kept.

### Spelling

New AI tags are checked with the Windows dictionary **in the tag language** (German, English or Spanish). For English
and Spanish the language must be installed in Windows – otherwise Fotiqueta reports this once per run and keeps tagging
without the check ([Setup](01_Installation.md)). Terms Fotiqueta already knows (your own tags, synonyms, brands,
main categories, `Known_Words.txt`) are not checked.

1. **Clear mistakes are corrected silently** – e.g. “Getränkbecher” → “Getränkebecher” in German, if the AI's
   description contains the word correctly (as a whole word, not just as part of a longer one), or “Thunfich” → “Thunfisch”
   after a folder name. If the wrong word is also in the description, it is corrected there too.
2. **Unknown words are only reported** and written anyway (as long as “Leave out words …” is off). Unknown does not mean
   wrong: no dictionary knows brands, names and new compounds. The report is a request to have a look, not an error –
   the report says “Unknown word: …”, at the end of the run there is a line “Spelling: …”.
3. **You decide per word:** if it is correct (a brand, a special term), enter it into `Known_Words.txt` – then it is
   never reported again. If it is nonsense, enter it as an unwanted tag (if needed with “Also remove unwanted words
   from existing tags”). If you want it strict, switch on “Leave out words the dictionary does not know” – but then
   brands are dropped too.

**Abbreviations** of two to four capital letters are written in the tag as they appear in the AI's description (“IPTV”
instead of “Iptv”) – only if the dictionary does not know the word. Lettering in quotation marks does not count, and
tags already written stay as they are.

**Only for English and Spanish:** Fotiqueta splits merged terms into separate words if the dictionary suggests the
split and knows every part (“Cardboardboxes” → “Cardboard boxes”, “CoffeeTable” → “Coffee Table”). Brands such as
“iPhone” stay as they are. In these languages the AI also gets the rule to write multi-word terms with spaces. In German,
compounds (“Kaffeetisch”) naturally stay together.

## Libraries

Folder: `%APPDATA%\Fotiqueta\Bibliotheken` with **one subfolder per tag language** (`de`, `en`, `es`) – only the
folder of the chosen language applies. The easiest way to open it is **Open libraries** (under “Keywords”, “AI &
context” or “Technology & system”). The file names are in the respective language:

| Contents | German (`de`) | English (`en`) | Spanish (`es`) | Format |
|---|---|---|---|---|
| Synonyms: plural, words of other languages, same meaning → one term | `Synonyme.txt` | `Synonyms.txt` | `Sinonimos.txt` | `old = new` |
| Brands in official spelling | `Marken.txt` | `Brands.txt` | `Marcas.txt` | `old = new` |
| Filler words without search value | `Unerwuenschte_Tags.txt` | `Unwanted_Tags.txt` | `Etiquetas_no_deseadas.txt` | one word per line |
| Rules for the AI; order = numbering in the request | `KI_Regeln.txt` | `AI_Rules.txt` | `Reglas_IA.txt` | one rule per line |
| Your own synonyms – apply **exactly as written** (also upper/lower case) and take priority over all other libraries; starts empty, Fotiqueta never adds anything here | `Eigene_Synonyme.txt` | `Custom_Synonyms.txt` | `Sinonimos_propios.txt` | `old = new` |
| Words the spell check always regards as correct (names, special terms, dialect, brands); starts empty | `Bekannte_Woerter.txt` | `Known_Words.txt` | `Palabras_conocidas.txt` | one word per line |
| The protection list; starts empty | `Geschuetzte_Tags.txt` | `Protected_Tags.txt` | `Etiquetas_protegidas.txt` | one tag per line, branches as `Branch/*` |

The built-in libraries contain about 600 brands in official spelling per language (“Stihl”, “Škoda”, “De'Longhi”) and
synonyms – about 400 in German, about 150–190 in English and Spanish – as well as about 50 filler words without search
value each (“close-up”, “idyllic”). Library synonyms take priority over the spellings in your collection – if you want
e.g. “palms” instead of “palm”, switch off the entry or enter an own synonym.

- **Editable with any text editor – even during a run.** Changes take effect from the next run.
- **Switching off:** put a `#` in front of the line (do not delete it) – then the entry is not added again by updates.
- **Updates** of new versions only add missing entries; your own changes stay.
- **Further files** can simply be added to the folder of the language, e.g. a synonym list from someone else. Fotiqueta
  recognises the kind by the beginning of the name in the respective language – in the folder `en`: `Unwanted…` =
  unwanted words, `AI_Rules…` = rules, `Known…` = known words, `Protected…` = protected tags, `Custom…` = own synonyms,
  all others = synonyms (e.g. `Unwanted_Tags_Fishing.txt`). In `de` accordingly `Unerwuenscht…`, `KI_Regeln…`,
  `Bekannt…`, `Geschuetzt…`, `Eigene…`, in `es` `Etiquetas_no_deseadas…`, `Reglas_IA…`, `Palabras_conocidas…`,
  `Etiquetas_protegidas…`, `Sinonimos_propios…`.
- **Priority:** your own entries in the interface and in `Custom_Synonyms.txt` take priority over the libraries.
- **Only new AI tags:** synonyms and unwanted words act on new AI tags. For existing tags there are separate tick boxes
  under “Checks”.
- **Moving:** “Export everything” under “Technology & system” takes all libraries of all languages along
  ([Setup](01_Installation.md)).

---
