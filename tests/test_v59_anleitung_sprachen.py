# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 251 (Doku-Runde, Nutzer 01.12.2026: „Auch Anleitung übersetzen“): Anleitung in Anleitung\en und Anleitung\es
# mit denselben Dateinamen wie die deutsche; „Hilfe zu dieser Seite“, F1 und „Anleitung“ öffnen zuerst die Fassung der
# Programmsprache (Rückfall: deutsch, dann GitHub in der Programmsprache). README in drei Sprachen.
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


print("1) Hilfe in der Programmsprache")
tmp = tempfile.mkdtemp()
prog = os.path.join(tmp, "Programm")
A = os.path.join(prog, "Anleitung")
for unter in ("de", "en"):
    os.makedirs(os.path.join(A, unter), exist_ok=True)
# Schritt 252: deutsche Teile in „Anleitung\de“; „15_Lizenz“ liegt nur im alten Aufbau direkt in „Anleitung“
for p in (os.path.join(A, "de", "04_Fotos_taggen.pdf"), os.path.join(A, "de", "10_KI.pdf"),
          os.path.join(A, "en", "04_Fotos_taggen.pdf"), os.path.join(A, "15_Lizenz.pdf"),
          os.path.join(A, "de", "00_Uebersicht.pdf"), os.path.join(A, "en", "00_Uebersicht.pdf")):
    open(p, "wb").write(b"%PDF")
alt_ordner = GS.programm_ordner
GS.programm_ordner = lambda: prog
alt_sprache = SP.SPRACHE
try:
    SP.SPRACHE = "de"
    check("Deutsch: Teil aus „Anleitung\\de“",
          GS.hilfe_pfad("04_Fotos_taggen") == os.path.join(A, "de", "04_Fotos_taggen.pdf"))
    check("Deutsch: Link „Anleitung“ öffnet „Anleitung\\de\\00_Uebersicht.pdf“",
          GS.finde_dokument("Anleitung_Fotiqueta") == os.path.join(A, "de", "00_Uebersicht.pdf"))
    check("Alter Aufbau (Teil direkt in „Anleitung“) wird weiter gefunden",
          GS.hilfe_pfad("15_Lizenz") == os.path.join(A, "15_Lizenz.pdf"))
    SP.SPRACHE = "en"
    check("Englisch: Teil aus „Anleitung\\en“",
          GS.hilfe_pfad("04_Fotos_taggen") == os.path.join(A, "en", "04_Fotos_taggen.pdf"))
    check("Englisch, Teil fehlt in „en“: deutscher Teil als Rückfall",
          GS.hilfe_pfad("10_KI") == os.path.join(A, "de", "10_KI.pdf"))
    check("Link „Anleitung“ öffnet die englische Übersicht",
          GS.finde_dokument("Anleitung_Fotiqueta") == os.path.join(A, "en", "00_Uebersicht.pdf"))
    SP.SPRACHE = "es"
    check("Spanisch ohne Ordner „es“: deutsche Fassung",
          GS.hilfe_pfad("04_Fotos_taggen") == os.path.join(A, "de", "04_Fotos_taggen.pdf"))
    check("GitHub-Ersatz in der Programmsprache",
          GS.anleitung_adresse("05_Gesichter.md").endswith("/blob/main/Anleitung/es/05_Gesichter.md"))
    SP.SPRACHE = "de"
    check("GitHub-Ersatz deutsch in „Anleitung/de“",
          GS.anleitung_adresse("05_Gesichter.md").endswith("/blob/main/Anleitung/de/05_Gesichter.md"))
finally:
    GS.programm_ordner = alt_ordner
    SP.SPRACHE = alt_sprache

print("2) Übersetzte Anleitung vollständig")
anl = os.path.join(paket, "Anleitung")
de = sorted(f for f in os.listdir(os.path.join(anl, "de")) if re.match(r"\d\d_[\w]+\.md$", f))
check("deutsche Teile in „Anleitung\\de“ (20, seit Schritt 560 mit 18_Inhaltsverzeichnis)", len(de) == 20, len(de))
oben = sorted(f for f in os.listdir(anl) if os.path.isfile(os.path.join(anl, f)))
check("direkt in „Anleitung“ nur die Verweis-Übersicht (für alte Links)", oben == ["00_Uebersicht.md"], oben)
verweis = open(os.path.join(anl, "00_Uebersicht.md"), encoding="utf-8").read()
check("Verweis-Übersicht führt zu de/en/es",
      all(f"]({sp}/00_Uebersicht.md)" in verweis for sp in ("de", "en", "es")))
for f in de:                                     # auch die deutschen Links prüfen
    t = open(os.path.join(anl, "de", f), encoding="utf-8").read()
    for ziel in re.findall(r"\]\(((?:\.\./|[\w-]+/)*[\w.-]+\.md)\)", t):
        if not os.path.isfile(os.path.normpath(os.path.join(anl, "de", ziel))):
            check(f"de/{f}: Link {ziel}", False, "fehlt")
# Schritt 319 (Nutzer 11.12.2026: „In der Doku wird KEINE Version mehr gezeigt“ – es gibt nur die aktuelle Version)
_mit_version = [f"{sp}/{f}" for sp in ("de", "en", "es") if os.path.isdir(os.path.join(anl, sp))
                for f in os.listdir(os.path.join(anl, sp)) if f.endswith(".md")
                and f != "Release_Notes.md"      # Schritt 465: nur die Release-Notes nennen Versionen (CLAUDE.md)
                and re.search(r"(Stand: Version|Version: V|Versión: V|nächste Version|next version|próxima versión)",
                              open(os.path.join(anl, sp, f), encoding="utf-8").read())]
check("Anleitung nennt keine Versionsnummer (de/en/es)", not _mit_version, _mit_version)
for sp, kopf in (("en", "of the manual · "), ("es", "del manual · ")):
    ordner = os.path.join(anl, sp)
    teile = sorted(f for f in os.listdir(ordner) if re.match(r"\d\d_[\w]+\.md$", f)) if os.path.isdir(ordner) else []
    check(f"{sp}: dieselben Teile wie die deutsche Anleitung", teile == de, sorted(set(de) ^ set(teile)))
    check(f"{sp}: keine OneDrive-Konfliktkopie", not [f for f in os.listdir(ordner) if "Name clash" in f])
    kaputt, ohne_kopf = [], []
    for f in teile:
        t = open(os.path.join(ordner, f), encoding="utf-8").read()
        if f != "00_Uebersicht.md" and kopf not in t.split("\n", 4)[2]:
            ohne_kopf.append(f)
        for ziel in re.findall(r"\]\(((?:\.\./|[\w-]+/)*[\w.-]+\.md)\)", t):
            if not os.path.isfile(os.path.normpath(os.path.join(ordner, ziel))):
                kaputt.append((f, ziel))
    check(f"{sp}: jede Kopfzeile ist die Teil-Zeile („{kopf.strip()}“, ohne Version)", not ohne_kopf, ohne_kopf)
    check(f"{sp}: alle Links zwischen den Teilen führen zu vorhandenen Dateien", not kaputt, kaputt[:5])
    # jeder Teil, den „Hilfe zu dieser Seite“ öffnet, liegt auch übersetzt vor
    check(f"{sp}: jeder Hilfe-Teil vorhanden", all(t + ".md" in teile for t in GS.HILFE_TEILE.values()))

print("3) README in drei Sprachen mit Sprachzeile")
# Schritt 272: GitHub zeigt README.md – sie ist jetzt die englische Fassung, die deutsche heißt README.de.md
check("README.en.md gibt es nicht mehr", not os.path.isfile(os.path.join(paket, "README.en.md")))
for datei, fett in (("README.md", "**English**"), ("README.de.md", "**Deutsch**"), ("README.es.md", "**Español**")):
    p = os.path.join(paket, datei)
    t = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    zeile = next((z for z in t.splitlines() if "README" in z and "·" in z), "")
    check(f"{datei}: Sprachzeile mit eigener Sprache fett", fett in zeile and zeile.count("·") == 2, zeile)
    bilder = re.findall(r"\((docs/bilder/[\w.]+)\)", t)
    fehlt = [b for b in bilder if not os.path.isfile(os.path.join(paket, *b.split("/")))]
    check(f"{datei}: alle Bilder vorhanden ({len(bilder)})", bilder and not fehlt, fehlt)
    check(f"{datei}: keine überholte Zeile „German user interface“", "German user interface" not in t)
    # Schritt 273: Abschnitt „Feedback“ mit Issues, Discussions und vertraulicher Sicherheitsmeldung
    check(f"{datei}: Feedback-Abschnitt", all(f"fotiqueta/{z}" in t for z in ("issues/new/choose", "discussions", "security")))

print("4) Vorlagen für Issues (.github/ISSUE_TEMPLATE)")
vorlagen = os.path.join(paket, ".github", "ISSUE_TEMPLATE")
for n in ("bug_report.yml", "feature_request.yml", "config.yml"):
    p = os.path.join(vorlagen, n)
    t = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    check(f"{n} vorhanden", bool(t))
    check(f"{n}: keine Tabulatoren (YAML)", "\t" not in t)
    if n != "config.yml":
        check(f"{n}: Kopf name/description/body", all(f"\n{k}:" in "\n" + t for k in ("name", "description", "body")))
        check(f"{n}: Hinweis auf private Fotos", "private photos" in t)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
