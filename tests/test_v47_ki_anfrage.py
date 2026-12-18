# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 237 (Mehrsprachigkeit Phase 4): Anfrage an die KI und eingebaute KI-Regeln in der Sprache der Tags
# (inhalt\<kürzel>\anfrage.json). Deutsch bleibt Wort für Wort wie bisher.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, json, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
IN = sys.modules["ft_inhalt"]
OA = sys.modules["ft_ordnerangaben"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")
ft.PROMPT_REGELN = []
ft.TAG_ANZAHL = "4-6"

print("1) Deutsch: Anfrage wortgleich wie bis Schritt 236")
ALT_GRUND = (
    "Analysiere dieses Bild für die Verschlagwortung einer Fotosammlung. "
    "Antworte ausschließlich als gültiges JSON ohne Markdown. "
    "'beschreibung': ein kurzer, sachlicher deutscher Satz zum sichtbaren Bildinhalt - nur, was zu sehen ist; "
    "keine Bemerkungen darüber, was im Bild fehlt oder nicht zu sehen ist, und keine Angaben zum Foto selbst "
    "(Format, Aufnahme). "
    "'tags': 4-6 deutsche Stichwörter (Hauptmotiv, Objekte, Tiere, Umgebung), das Wichtigste zuerst, "
    "je 1-2 Wörter, Substantive und Eigennamen großgeschrieben, keine Verben. "
    "Keine allgemeinen Tags wie 'Bild' oder 'Foto'.")
ALT_KAT = ["Familie", "Freunde", "Urlaub", "Ausflug", "Feier", "Geburtstag", "Natur", "Landschaft", "Tiere", "Pflanzen",
           "Essen", "Trinken", "Architektur", "Technik", "Fahrzeug", "Sport", "Dokument", "Alltag"]
check("Hauptkategorien unverändert (jetzt aus inhalt\\de\\anfrage.json)", ft.HAUPTKATEGORIEN == ALT_KAT, ft.HAUPTKATEGORIEN)
check("8 eingebaute Regeln, erste und Tierarten-Regel wie bisher", len(ft.EINGEBAUTE_KI_REGELN) == 8
      and ft.EINGEBAUTE_KI_REGELN[0] == "Tagge nur, was im Bild eindeutig zu sehen ist. Im Zweifel weglassen."
      and any(r.startswith("Tierarten nur nennen") for r in ft.EINGEBAUTE_KI_REGELN))
erwartet = (ALT_GRUND + " Regeln: " + " ".join(f"({i}) {r}" for i, r in enumerate(ft.EINGEBAUTE_KI_REGELN, 1))
            + f" Falls eindeutig passend, nimm 1-2 Oberbegriffe aus dieser Liste: {', '.join(ALT_KAT)}."
            + " Diese Schlagwörter gibt es schon in der Sammlung. Passt einer davon zum Bild, verwende genau diese "
              "Schreibweise - übernimm aber keinen Begriff, nur weil er in der Liste steht: Thunfisch, Boot.")
check("Ganze Anfrage zeichengleich", ft.baue_prompt(["Thunfisch", "Boot"]) == erwartet, ft.baue_prompt(["Thunfisch", "Boot"])[:200])
meta = {"DateTimeOriginal": "2020:02:16 17:57:34"}
check("Uhrzeit wie bisher („16.02.2020, 17:57 Uhr“), Stunde 17",
      ft.aufnahmezeit_text(meta) == "16.02.2020, 17:57 Uhr" and ft.aufnahmezeit_stunde(meta) == 17)
check("Nachfrage wie bisher", ft.nachfrage_prompt(ft.baue_prompt([])).endswith(
    " Wichtig: Nenne als Tags nur konkrete, im Bild sichtbare Dinge, Personengruppen, Tätigkeiten und den Ort - "
    "keine allgemeinen Oberbegriffe wie Familie, Freunde, Feier oder Ausflug.")
      and "Falls eindeutig passend" not in ft.nachfrage_prompt(ft.baue_prompt([])))
check("Ordner-Angaben wie bisher", OA.ordner_angaben_hinweis({"tags": ["Thunfisch"], "ort": "Musterdorf"}).startswith(
    "\nLaut Fotograf ist auf diesen Fotos zu sehen bzw. gehört dazu: Thunfisch. Verwende diese Begriffe, wo sie zum Bild "
    "passen, auch in der Beschreibung."), OA.ordner_angaben_hinweis({"tags": ["Thunfisch"], "ort": "Musterdorf"}))

print("2) Alle Sprachen gleich aufgebaut")
for k in ("de", "en", "es"):
    grund = IN.anfrage("grund", tag_anzahl="4-6") if k == ft.TAG_SPRACHE else IN.text("anfrage", "grund", sprache=k,
                                                                                          tag_anzahl="4-6")
    check(f"{k}: Feldnamen der JSON-Antwort bleiben 'beschreibung' und 'tags'",
          "'beschreibung':" in grund and "'tags': 4-6 " in grund, grund[:160])
    # Schritt 244: en/es eine Regel mehr („mehrteilige Begriffe mit Leerzeichen“)
    check(f"{k}: 8 (de) bzw. 9 Regeln, 18 Hauptkategorien", len(IN.eingebaute_regeln(k)) == (8 if k == "de" else 9)
          and len(IN.eintrag("anfrage", "hauptkategorien", sprache=k)) == 18)

print("3) Spanisch: ganze Anfrage auf Spanisch")
ft.TAG_SPRACHE = "es"
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
_, _, info = ft.lade_bibliotheken(bib)
p = ft.baue_prompt(["Barco"])
check("Grundtext, Regeln aus „Reglas_IA.txt“, spanische Hauptkategorien, Vokabular",
      p.startswith("Analiza esta imagen") and " Reglas: (1) Etiqueta solo lo que se ve" in p
      and "Familia, Amigos, Vacaciones" in p and p.endswith(": Barco.") and info["regel_dateien"] == ["Reglas_IA.txt"], p[:300])
check("Kein deutscher Satz mehr in der Anfrage", not any(w in p for w in ("Analysiere", "Regeln:", "Tagge", "Familie",
                                                                          "Schlagwörter", "deutsch")), p)
check("Uhrzeit spanisch, Stunde trotzdem erkannt", ft.aufnahmezeit_text(meta) == "16/02/2020, 17:57"
      and ft.aufnahmezeit_stunde(meta) == 17 and "Momento de la toma según la cámara: 16/02/2020, 17:57 (hora local)"
      in ft.aufnahmezeit_hinweis(meta))
ft.BILD_ORDNER = os.path.join(tempfile.mkdtemp(), "Fotos"); ft.ORDNERNAME_AN_KI = True
_h = ft.ordner_hinweis(os.path.join(ft.BILD_ORDNER, "Boda_Ana", "x.jpg"))
check("Ordnername-Hinweis spanisch", _h.startswith(" La foto está en la carpeta \"Boda Ana\""), _h)
check("Nachfrage spanisch, ohne Kategorien-Satz", ft.nachfrage_prompt(p).endswith(
    "ningún término general como familia, amigos, fiesta o excursión.") and "Familia, Amigos" not in ft.nachfrage_prompt(p))
check("Ordner-Angaben spanisch", "Según el fotógrafo" in OA.ordner_angaben_hinweis({"tags": ["Atún"]})
      and "Lugar de la toma según el fotógrafo" in OA.ordner_angaben_hinweis({"tags": [], "ort": "Musterdorf"}))
ft.VORHANDENE_TAGS_ALS_KONTEXT = True; ft.ALLE_TAGS_ERSETZEN = False
check("Kontext-Hinweis spanisch", ft.kontext_hinweis({"Subject": ["Pesca"]}, []).startswith(
    " Palabras clave existentes de esta imagen"), ft.kontext_hinweis({"Subject": ["Pesca"]}, []))
check("Hauptkategorien auch beim Auszählen/Bereinigen spanisch", ft.ft_inhalt.hauptkategorien()[:2] == ["Familia", "Amigos"]
      if hasattr(ft, "ft_inhalt") else IN.hauptkategorien()[:2] == ["Familia", "Amigos"])
alt = list(ft.HAUPTKATEGORIEN)
ft.HAUPTKATEGORIEN = ["Pesca", "Barcos"]
check("Selbst geänderte Hauptkategorien gelten in jeder Sprache", IN.hauptkategorien() == ["Pesca", "Barcos"]
      and "lista: Pesca, Barcos." in ft.baue_prompt([]))
ft.HAUPTKATEGORIEN = []
check("Leere Liste: kein Kategorien-Satz", IN.hauptkategorien() == [] and "lista:" not in ft.baue_prompt([]))
ft.HAUPTKATEGORIEN = alt

print("4) Englisch")
ft.TAG_SPRACHE = "en"
_, _, info = ft.lade_bibliotheken(bib)
p = ft.baue_prompt([])
check("Englische Anfrage mit „AI_Rules.txt“ und englischen Kategorien", p.startswith("Analyse this picture")
      and " Rules: (1) Tag only what is clearly visible" in p and "Family, Friends, Holiday" in p
      and info["regel_dateien"] == ["AI_Rules.txt"], p[:200])
check("Uhrzeit englisch", ft.aufnahmezeit_text(meta) == "2020-02-16, 17:57" and ft.aufnahmezeit_stunde(meta) == 17)

print("5) Bestehende Regel-Datei einer Sprache bekommt die eingebauten Regeln (Stand)")
es = os.path.join(bib, "es", "Reglas_IA.txt")
open(es, "w", encoding="utf-8").write("# Bibliothek-Stand: 0\nMi regla.\n")
ft.TAG_SPRACHE = "es"
_, _, info = ft.lade_bibliotheken(bib)
check("Eigene Regel bleibt, eingebaute kommen dazu", info["regeln"][0] == "Mi regla." and len(info["regeln"]) == 10
      and "añadido con la versión" in open(es, encoding="utf-8").read(), info["regeln"][:2])

ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
