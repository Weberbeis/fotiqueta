# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 210: Mehrsprachigkeit, Phase 0 - Sprachdateien modular (sprachen\<kürzel>\<modul>.json), Vollständigkeit,
# Platzhalter, Einzahl/Mehrzahl, Tausenderzeichen je Sprache, Rückfall auf Deutsch, Verweise im Code (Regel 8).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, re, json, glob, shutil, tempfile

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import ft_sprache as SP
import ft_zahlen

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

ECHT = SP.SPRACH_ORDNER
PLATZ = re.compile(r"\{(\w+)\}")


def blaetter(d, pfad=()):
    """Alle Texte einer Datei: {pfad: text} (Listen nach Index, Schlüssel mit „_“ = Anmerkung, ausgelassen)."""
    erg = {}
    if isinstance(d, dict):
        for k, v in d.items():
            if not str(k).startswith("_"):
                erg.update(blaetter(v, pfad + (k,)))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            erg.update(blaetter(v, pfad + (i,)))
    else:
        erg[pfad] = d
    return erg


print("1) Aufbau: ein Ordner je Sprache, eine Datei je Modul")
check("Drei Sprachen", SP.verfuegbar() == ["de", "en", "es"], SP.verfuegbar())
check("LIESMICH.txt für Übersetzer vorhanden", os.path.isfile(os.path.join(ECHT, "LIESMICH.txt")))
check("Keine alten Sammeldateien Texte_*.json mehr", not glob.glob(os.path.join(ECHT, "Texte_*.json")))
de_dateien = SP.bereiche("de")
check("Deutsch hat allgemein, konfliktkopien, nacharbeiten, einstellungen",
      {"allgemein", "konfliktkopien", "nacharbeiten", "einstellungen"} <= set(de_dateien), de_dateien)
for kuerzel in SP.verfuegbar():
    for b in SP.bereiche(kuerzel):
        check(f"{kuerzel}\\{b}.json ist gültiges JSON (UTF-8)", SP.laden(kuerzel, b) is not None)
        check(f"{kuerzel}\\{b}.json: Dateiname ohne Leer-/Sonderzeichen", re.fullmatch(r"[a-z0-9_]+", b), b)
    check(f"{kuerzel}: allgemein.json nennt Sprache und Tausenderzeichen",
          isinstance(SP.eintrag("allgemein", "sprache", sprache=kuerzel), str)
          and SP.laden(kuerzel, "allgemein").get("zahl_tausender") in (".", ",", " ", " ", " "))

print("2) Vollständigkeit, Platzhalter, Einzahl/Mehrzahl (je Datei gegen Deutsch)")
for kuerzel in [k for k in SP.verfuegbar() if k != "de"]:
    check(f"{kuerzel}: dieselben Dateien wie de", SP.bereiche(kuerzel) == de_dateien,
          sorted(set(SP.bereiche(kuerzel)) ^ set(de_dateien)))
    for b in de_dateien:
        de_t, an_t = blaetter(SP.laden("de", b)), blaetter(SP.laden(kuerzel, b) or {})
        fehlt, zuviel = set(de_t) - set(an_t), set(an_t) - set(de_t)
        check(f"{kuerzel}\\{b}: alle Texte aus de vorhanden", not fehlt, sorted(fehlt, key=str)[:5])
        check(f"{kuerzel}\\{b}: keine verwaisten Texte", not zuviel, sorted(zuviel, key=str)[:5])
        abw = [p for p in set(de_t) & set(an_t) if isinstance(de_t[p], str) and isinstance(an_t[p], str)
               and p[-1] != "muster" and sorted(PLATZ.findall(de_t[p])) != sorted(PLATZ.findall(an_t[p]))]
        check(f"{kuerzel}\\{b}: Platzhalter gleich wie de", not abw, abw[:5])
        leer = [p for p, t in an_t.items() if isinstance(t, str) and not t.strip() and de_t.get(p, "").strip()]
        check(f"{kuerzel}\\{b}: keine leeren Übersetzungen", not leer, leer[:5])
for kuerzel in SP.verfuegbar():
    for b in SP.bereiche(kuerzel):
        def formen(d, pfad=()):
            if isinstance(d, dict):
                if "eins" in d or "mehr" in d:
                    yield pfad, SP.ist_mehrzahl_form(d)
                for k, v in d.items():
                    yield from formen(v, pfad + (k,))
        kaputt = [p for p, gut in formen(SP.laden(kuerzel, b)) if not gut]
        check(f"{kuerzel}\\{b}: Einzahl/Mehrzahl immer mit „eins“ UND „mehr“", not kaputt, kaputt[:5])

print("3) Texte holen: Platzhalter, Mehrzahl, Rückfall")
probe = tempfile.mkdtemp()
for k, inhalt in {"de": {"allgemein": {"sprache": "Deutsch", "zahl_tausender": "."},
                         "probe": {"fotos": {"eins": "1 Foto geschrieben", "mehr": "{anzahl} Fotos geschrieben"},
                                   "nur_de": "nur deutsch", "gruss": "Hallo {name}"}},
                  "en": {"allgemein": {"sprache": "English", "zahl_tausender": ","},
                         "probe": {"fotos": {"eins": "1 photo written", "mehr": "{anzahl} photos written"},
                                   "gruss": "Hello {name}"}},
                  "es": {"allgemein": {"sprache": "Español", "zahl_tausender": "."}}}.items():
    os.makedirs(os.path.join(probe, k))
    for b, d in inhalt.items():
        with open(os.path.join(probe, k, b + ".json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
with open(os.path.join(probe, "en", "kaputt.json"), "w", encoding="utf-8") as f:
    f.write("{ kein json")
SP.SPRACH_ORDNER = probe; SP.neu_laden(); SP.SPRACHE = "de"
check("Einzahl", SP.text("probe", "fotos", anzahl=1) == "1 Foto geschrieben")
check("Mehrzahl mit Tausenderpunkt", SP.text("probe", "fotos", anzahl=1352) == "1.352 Fotos geschrieben",
      SP.text("probe", "fotos", anzahl=1352))
check("Mehrzahl bei 0", SP.text("probe", "fotos", anzahl=0) == "0 Fotos geschrieben")
check("ft_zahlen.zahl Deutsch: Punkt", ft_zahlen.zahl(34527) == "34.527" and ft_zahlen.zahl(999) == "999")
SP.SPRACHE = "en"
check("Englisch: Mehrzahl mit Komma", SP.text("probe", "fotos", anzahl=2500) == "2,500 photos written")
check("ft_zahlen.zahl Englisch: Komma", ft_zahlen.zahl(34527) == "34,527")
check("lies_zahl liest Punkt, Komma und ohne", (ft_zahlen.lies_zahl("1.352"), ft_zahlen.lies_zahl("1,352"),
                                               ft_zahlen.lies_zahl("1352")) == (1352,) * 3)
check("Platzhalter englisch", SP.text("probe", "gruss", name="Anna") == "Hello Anna")
check("Text fehlt in en: deutscher Text", SP.text("probe", "nur_de") == "nur deutsch")
check("Kaputte Datei: Deutsch bzw. Ersatz, kein Absturz", SP.text("kaputt", "x", ersatz="E") == "E")
SP.SPRACHE = "es"
check("Datei fehlt in es: deutscher Text", SP.text("probe", "fotos", anzahl=3) == "3 Fotos geschrieben")
check("Spanisch: Tausenderpunkt", ft_zahlen.zahl(1352) == "1.352")
SP.SPRACHE = "xx"
check("Unbekannte Sprache: Deutsch", SP.text("probe", "gruss", name="Anna") == "Hallo Anna"
      and ft_zahlen.zahl(1352) == "1.352")
check("Fehlende Datei überall: Ersatz bzw. letzter Schlüssel",
      SP.text("gibtsnicht", "a", ersatz="E") == "E" and SP.text("gibtsnicht", "b") == "b")
check("eintrag ohne Pfad: None", SP.eintrag() is None)
check("Falscher Platzhalter (Übersetzung) bricht nicht ab", SP.fuellen("a {x} b", y=1) == "a {x} b")
SP.SPRACHE = "de"; SP.SPRACH_ORDNER = ECHT; SP.neu_laden()
shutil.rmtree(probe, ignore_errors=True)
check("Zurück auf echte Dateien", SP.text("allgemein", "sprache") == "Deutsch")

print("4) Verweise im Code: jeder angefragte Bereich/Text existiert in de")
aufruf = re.compile(r"ft_sprache\.(?:text|eintrag|mit_deutsch)\(\s*((?:\"[^\"]+\"\s*,\s*)*\"[^\"]+\")")
gefunden = 0
for datei in glob.glob(os.path.join(paket, "*.py")):
    if os.path.basename(datei).startswith(("Fotiqueta_Tests", "ft_sprache")):
        continue
    with open(datei, encoding="utf-8") as f:
        code = f.read()
    for m in aufruf.finditer(code):
        pfad = re.findall(r"\"([^\"]+)\"", m.group(1))
        gefunden += 1
        check(f"{os.path.basename(datei)}: {'/'.join(pfad)} vorhanden",
              SP.eintrag(*pfad, sprache="de") is not None, pfad)
check("Verweise gefunden (Prüfung greift)", gefunden >= 3, gefunden)

# Schritt 214: auch die Hilfsfunktionen je Modul (def _te_text(*pfad, …): return ft_sprache.text("tageditor", *pfad …))
helfer_def = re.compile(r"def (_\w+)\(\*pfad[^)]*\):\s*(?:\"\"\"[\s\S]*?\"\"\"\s*)?return ft_sprache\.(?:text|mit_deutsch)\(\"(\w+)\", \*pfad")   # Schritt 235: auch mit_deutsch
gefunden_h, helfer_alle = 0, 0
for datei in glob.glob(os.path.join(paket, "*.py")):
    if os.path.basename(datei).startswith("Fotiqueta_Tests"):
        continue
    with open(datei, encoding="utf-8") as f:
        code = f.read()
    for name, bereich in helfer_def.findall(code):
        helfer_alle += 1
        for m in re.finditer(re.escape(name) + r"\(\s*((?:\"[^\"]+\"\s*,\s*)*\"[^\"]+\")", code):
            pfad = [bereich] + re.findall(r"\"([^\"]+)\"", m.group(1))
            gefunden_h += 1
            for k in ("de", "en", "es"):
                check(f"{os.path.basename(datei)}: {name}({'/'.join(pfad[1:])}) in {k}\\{bereich}.json",
                      SP.eintrag(*pfad, sprache=k) is not None and (k == "de" or SP._suche(SP.laden(k, bereich), pfad[1:])
                                                                     is not None), pfad)
check("Hilfsfunktionen erkannt (mindestens stil, system, problemfotos, tageditor)", helfer_alle >= 4, helfer_alle)
check("Aufrufe der Hilfsfunktionen geprüft", gefunden_h >= 50, gefunden_h)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
