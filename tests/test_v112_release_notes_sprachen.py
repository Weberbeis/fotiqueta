# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 462 (Nutzer 18.12.2026: „so möchte ich das auch in Fotiqueta haben. Releasenotes in 3 sprachen“): Release-Notes
# wie bei Fotiqueta Albums in „Anleitung\de|en|es\Release_Notes.md“ (+ PDF); „Neuigkeiten“ öffnet die Fassung der
# Programmsprache, sonst die deutsche, sonst die Datei auf GitHub.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, re, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
SP = sys.modules["ft_sprache"]
import gui_system as GS

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


print("1) „Neuigkeiten“ in der Programmsprache")
tmp = tempfile.mkdtemp()
prog = os.path.join(tmp, "Programm")
A = os.path.join(prog, "Anleitung")
for unter in ("de", "en"):
    os.makedirs(os.path.join(A, unter), exist_ok=True)
    open(os.path.join(A, unter, "Release_Notes.pdf"), "wb").write(b"%PDF")
alte_txt = os.path.join(prog, f"Release_Notes_Fotiqueta_V{ft.VERSION}.txt")
open(alte_txt, "w").write("alt")
alt_ordner, alt_sprache = GS.programm_ordner, SP.SPRACHE
GS.programm_ordner = lambda: prog
try:
    SP.SPRACHE = "de"
    check("deutsch: Anleitung\\de\\Release_Notes.pdf (vor der alten TXT)",
          GS.finde_dokument("Release_Notes_Fotiqueta") == os.path.join(A, "de", "Release_Notes.pdf"),
          GS.finde_dokument("Release_Notes_Fotiqueta"))
    SP.SPRACHE = "en"
    check("englisch: Anleitung\\en\\Release_Notes.pdf",
          GS.finde_dokument("Release_Notes_Fotiqueta") == os.path.join(A, "en", "Release_Notes.pdf"))
    SP.SPRACHE = "es"
    check("spanisch ohne eigene Fassung: die deutsche",
          GS.finde_dokument("Release_Notes_Fotiqueta") == os.path.join(A, "de", "Release_Notes.pdf"))
    check("GitHub-Ersatz in der Programmsprache",
          GS.dokument_adresse("Release_Notes_Fotiqueta").endswith("/blob/main/Anleitung/es/Release_Notes.md"),
          GS.dokument_adresse("Release_Notes_Fotiqueta"))
    for unter in ("de", "en"):
        os.remove(os.path.join(A, unter, "Release_Notes.pdf"))
    check("ohne neue Fassung: die alte TXT (ältere Pakete)", GS.finde_dokument("Release_Notes_Fotiqueta") == alte_txt)
    check("Anleitung unberührt", GS.finde_dokument("Anleitung_Fotiqueta") is None or
          not GS.finde_dokument("Anleitung_Fotiqueta").endswith("Release_Notes.pdf"))
finally:
    GS.programm_ordner, SP.SPRACHE = alt_ordner, alt_sprache

print("2) Dateien im Projekt")
anl = os.path.join(paket, "Anleitung")
fett = {"de": "**Deutsch**", "en": "**English**", "es": "**Español**"}
for sp in ("de", "en", "es"):
    p = os.path.join(anl, sp, "Release_Notes.md")
    t = open(p, encoding="utf-8-sig").read() if os.path.isfile(p) else ""
    check(f"{sp}: Release_Notes.md vorhanden", bool(t), p)
    if not t:
        continue
    check(f"{sp}: Titel ohne Versionsnummer", re.match(r"# Fotiqueta – \S", t) and not re.match(r"# .*V\d", t), t[:60])
    check(f"{sp}: Sprachzeile mit allen drei Fassungen", fett[sp] in t.split("\n", 4)[2]
          and all(f"(../{x}/Release_Notes.md)" in t for x in fett if x != sp), t.split("\n", 4)[2])
    check(f"{sp}: Abschnitt zur aktuellen Version V{ft.VERSION}", re.search(rf"^## .*V{re.escape(ft.VERSION)}\b", t, re.M))
    check(f"{sp}: keine internen Modulnamen", not re.search(r"\b(ft|gui)_\w+\.py", t))
alt = [f for f in os.listdir(paket) if re.match(r"Release_Notes_Fotiqueta_V.*\.md$", f)]
check("keine alte Release-Notes-Datei mehr im Projektordner", not alt, alt)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
