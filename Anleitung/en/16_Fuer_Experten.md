# Fotiqueta – For experts

*Part 16 of the manual · back to the [overview](00_Uebersicht.md)*

You do **not** need this part to work with Fotiqueta – the ready-made program from the Windows ZIP is enough
([Setup](01_Installation.md)). This part is for developers and the curious: starting the program from the
source code or building it yourself, the automatic tests, and how to take part in the project.

## Building the app yourself (with Python)

Only needed to change the program code or to create the EXE anew.

| File / folder | Contents |
|---|---|
| `Fotiqueta.py` | Start file of the interface (small; the interface itself is in the `gui_*.py` files). |
| `gui_*.py` | The interface: style, header and sidebar, the pages (Tag photos, Faces, Pets, Backups, Clean up folder, Technology & system) and the windows tag editor, Assign faces, Assign animals and Problem photos. |
| `Fotiqueta_kern.py` | The actual procedure: processing the photos and a run. |
| `ft_*.py` | The building blocks of the core: settings, ExifTool, backup, AI log, libraries, tags, place, AI, picture check, problem photos, spelling, faces, pets, folder details, tag editor, desktop shortcut, numbers, program and content language, output lines, follow-up, albums, run overview, table of contents, sample photos. |
| `sprachen\de\`, `en\`, `es\` | All program texts per app language (one file per page or window); notes for translators in `sprachen\LIESMICH.txt`. |
| `inhalt\de\`, `en\`, `es\` | Everything per tag language: request to the AI, AI rules, main categories, built-in lists (synonyms, brands, unwanted words, singular/plural) and the names of the libraries. |
| `modelle\` | The models of face recognition (YuNet, SFace) and animal recognition (NanoDet, DINOv2) with their licence texts – the build puts them next to the EXE. |
| `Fotiqueta.ico` | The program icon (embedded in the EXE). |
| `foto_backups.py` | Logic of the page “Backups”. |
| `dateinamen_bereinigen.py` | Logic of the page “Clean up folder”. |
| `EXE_erstellen.bat` | Builds the finished app into the folder `dist` with a double-click. |
| `requirements-build.txt` | The tested versions of the Python packages for the build (openai, Pillow, geopy, numpy, onnxruntime, PyInstaller). |
| `tests\`, `Fotiqueta_Tests_komplett.py` | Automatic tests (one by one or all in one file). |

1. Install **Python 3.14** from python.org and tick “Add python.exe to PATH” (not the version from the Microsoft Store –
   tkinter is missing there).
2. Optionally install ExifTool so that it is included in the build: `winget install OliverBetz.ExifTool`
3. Double-click **EXE_erstellen.bat**. Result: folder `dist`. The message *Hidden import "tzdata" not found* during the
   build is harmless. The build takes **about 3–5 minutes**; in the step “[2/3]” the window shows nothing new for a long
   time – that is normal. The old `Fotiqueta.exe` is deleted at the beginning, the new one only appears in `dist` at the
   very end. At the end the window asks: **S** = start Fotiqueta right away, **O** = open the folder `dist`, **N** =
   quit. **Without a key press it closes by itself after 60 seconds** – if a new `Fotiqueta.exe` is then in `dist`, the
   build was successful. In case of an error the window stays open. (The messages of the build script are in German.)
4. Without EXE: `pip install -r requirements-build.txt`, then `python Fotiqueta.py`.

> **Fixed package versions:** `EXE_erstellen.bat` installs exactly the versions from `requirements-build.txt` – so the
> build stays the same even months later. For newer versions change the numbers there, run the tests and do a trial run
> with the new EXE.

> Close the running `Fotiqueta.exe` before building. The batch file builds outside synchronised folders, because a
> sync program would otherwise lock files, and synchronises the folders `exiftool` and `modelle` in `dist` instead of
> deleting and recreating them (otherwise conflict folders appear in synchronised folders). If the models are missing in `dist\modelle`, the build
> stops with a message.

## Models when starting from the source code

Because of their size, the face and pet recognition models are not part of the source code on GitHub. Put the folder
`modelle` from the Windows ZIP (Releases) next to the source files – or put the files into a folder `modelle`
yourself: `face_detection_yunet_2023mar.onnx` (MIT), `face_recognition_sface_2021dec.onnx` (Apache 2.0) and
`object_detection_nanodet_2022nov.onnx` (Apache 2.0) from the OpenCV model zoo, plus an int8 ONNX version of DINOv2
small (Apache 2.0) as `dinov2_small_int8.onnx`. Without them, everything except face and pet recognition works.

## Automatic tests

The tests need no AI server and never change real photos – they work in their own temporary folders and with their own
settings:

```
py -3.14 tests\alle_tests.py
```

At the end you see the total (“Gesamt: … bestanden, 0 fehlgeschlagen” – passed/failed), the affected checks if anything
failed, and under “Zur Info:” measured values, e.g. the minimum window width per language with the value from the last
run. Single test files can also be started directly, but they then read your real settings (e.g. the program
language) – for a reliable result always use `alle_tests.py`.

**On GitHub** the same tests run automatically on a fresh Windows machine after every change; the result is in the
project’s **“Actions”** tab. There the test run downloads the models from their original sources and checks them by
SHA256 checksum.

## Feedback and contributing

- **Report a bug or suggest something:** on GitHub under **Issues** (with templates for bug reports and ideas).
- **Questions and experiences:** under **Discussions**.
- **Security vulnerabilities:** please not publicly, but via **Security › Report a vulnerability**.

Please do not attach photos showing recognisable people or other private data.

---
