# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft die Bibliotheken (Synonyme, Marken, unerwünschte Tags als Textdateien) und die Angleichung von
# KI-Mehrzahl an vorhandene eigene Tags (BESTAND_ANGLEICHEN).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, tempfile, contextlib, importlib.util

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

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

tmp = tempfile.mkdtemp()
ordner = os.path.join(tmp, "Bibliotheken")

print("1) Standard-Bibliotheken anlegen und lesen")
syn, unerw, info = ft.lade_bibliotheken(ordner)
check("Sieben Dateien angelegt (inkl. KI-Regeln; Bekannte Wörter 79, Eigene Synonyme 80, Geschützte Tags 140)",
      sorted(info["dateien"]) == ["Bekannte_Woerter.txt", "Eigene_Synonyme.txt", "Geschuetzte_Tags.txt",
                                  "KI_Regeln.txt", "Marken.txt", "Synonyme.txt",
                                  "Unerwuenschte_Tags.txt"], info)
check("Alle eingebauten Synonyme und Marken enthalten",
      syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}, len(syn))
check("Alle unerwünschten Wörter enthalten", unerw == set(ft.EINGEBAUTE_UNERWUENSCHTE))
check("Wirkt beim Bereinigen", ft.bereinige_ki_tags(["Hunde", "ikea", "Outdoor"], {}) == ["Hund", "IKEA"])

print("2) Bearbeiten: ändern, abschalten, eigene Datei")
p = os.path.join(ordner, "de", "Synonyme.txt")          # Schritt 236: Ordner je Sprache der Tags
t = open(p, encoding="utf-8").read().replace("hunde = Hund", "hunde = Hündchen").replace("welpe = Hund", "# welpe = Hund")
open(p, "w", encoding="utf-8").write(t)
open(os.path.join(ordner, "de", "Synonyme_Englisch.txt"), "w", encoding="utf-8").write(
    "# Bibliothek von jemand anderem\ndog = Hund\ncar -> Auto\n")
open(os.path.join(ordner, "de", "Unerwuenschte_Tags_Extra.txt"), "w", encoding="utf-8").write("irgendwas, sonstiges\n")
syn, unerw, info = ft.lade_bibliotheken(ordner)
check("Geänderter Eintrag gilt", syn["hunde"] == "Hündchen")
check("Abgeschalteter Eintrag (#) gilt nicht", "welpe" not in syn)
check("Zusätzliche Bibliothek wird mitgelesen ('=' und '->')", syn.get("dog") == "Hund" and syn.get("car") == "Auto")
check("Zusätzliche unerwünschte Wörter", {"irgendwas", "sonstiges"} <= unerw)
check("Kommentarzeilen sind keine Einträge", not any(k.startswith("bibliothek") for k in syn))

print("3) Eigene Einträge haben Vorrang")
ft.TAG_SYNONYME = {"hunde": "Hund (eigen)"}; ft.UNERWUENSCHTE_TAGS = {"meinwort"}
check("Eigenes Synonym schlägt Bibliothek", ft.synonyme()["hunde"] == "Hund (eigen)")
check("Eigenes unerwünschtes Wort wirkt", "meinwort" in ft.unerwuenscht() and "outdoor" in ft.unerwuenscht())
ft.TAG_SYNONYME = {}; ft.UNERWUENSCHTE_TAGS = set()

print("4) Update: nur fehlende Einträge ergänzen, Abgeschaltetes bleibt aus")
alt_stand = ft.BIBLIOTHEK_STAND
ft.EINGEBAUTE_SYNONYME["neueswort"] = "Neues Wort"
ft.BIBLIOTHEK_STAND = alt_stand + 1
ft.schreibe_standard_bibliotheken(ordner)
syn, _, _ = ft.lade_bibliotheken(ordner)
text = open(p, encoding="utf-8").read()
check("Neuer eingebauter Eintrag ergänzt", syn.get("neueswort") == "Neues Wort")
check("Eigene Änderung bleibt", syn["hunde"] == "Hündchen")
check("Abgeschalteter Eintrag kommt nicht wieder", "welpe" not in syn and text.count("welpe = Hund") == 1)
check("Stand in der Datei erhöht", f"Bibliothek-Stand: {alt_stand + 1}" in text)
ft.schreibe_standard_bibliotheken(ordner)
check("Zweiter Aufruf ergänzt nichts doppelt", open(p, encoding="utf-8").read().count("neueswort") == 1)
del ft.EINGEBAUTE_SYNONYME["neueswort"]; ft.BIBLIOTHEK_STAND = alt_stand

print("5) Abschalten per Programm (früher gelöschte Einträge)")
ft.schalte_bibliothek_eintraege_ab(ordner, {"grasfeld", "outdoor"})
syn, unerw, _ = ft.lade_bibliotheken(ordner)
check("Synonym abgeschaltet", "grasfeld" not in syn)
check("Unerwünschtes Wort abgeschaltet", "outdoor" not in unerw)
# Schritt 108: beim nächsten Bibliotheks-Update kam das abgeschaltete Wort wieder aktiv dazu
alt_stand = ft.BIBLIOTHEK_STAND
ft.BIBLIOTHEK_STAND = alt_stand + 1
ft.schreibe_standard_bibliotheken(ordner)
ft.BIBLIOTHEK_STAND = alt_stand
syn, unerw, _ = ft.lade_bibliotheken(ordner)
_uz = [z.strip() for z in open(os.path.join(ordner, "de", "Unerwuenschte_Tags.txt"), encoding="utf-8-sig")]
check("Update: abgeschaltetes unerwünschtes Wort bleibt aus", "outdoor" not in unerw and "outdoor" not in _uz, unerw)
check("Update: abgeschaltetes Synonym bleibt aus", "grasfeld" not in syn)
check("Abgeschaltet-Hinweis: Zeile gilt als bekannt",
      "outdoor" in sys.modules["ft_bibliotheken"]._lies_bibliothek(os.path.join(ordner, "de", "Unerwuenschte_Tags.txt"))[1])

print("5b) Schritt 122: Einträge aus der Nutzer-Bibliothek im Programm")
_E = sys.modules["ft_einstellungen"]
check("Bibliothek-Stand mindestens 22", ft.BIBLIOTHEK_STAND >= 22, ft.BIBLIOTHEK_STAND)
check("„berger/bergen = Berg“ nicht mehr eingebaut", "berger" not in _E.EINGEBAUTE_SYNONYME
      and "bergen" not in _E.EINGEBAUTE_SYNONYME)
check("Neue Synonyme: dog -> Hund, backpack -> Rucksack, thunfisch -> Thunfisch, gardine -> Vorhang",
      _E.EINGEBAUTE_SYNONYME.get("dog") == "Hund" and _E.EINGEBAUTE_SYNONYME.get("backpack") == "Rucksack"
      and _E.EINGEBAUTE_SYNONYME.get("thunfisch") == "Thunfisch" and _E.EINGEBAUTE_SYNONYME.get("gardine") == "Vorhang")
check("Neue Marken: Stihl, Škoda, HOMAG", _E.EINGEBAUTE_MARKEN.get("stihl") == "Stihl"
      and _E.EINGEBAUTE_MARKEN.get("skoda") == "Škoda" and _E.EINGEBAUTE_MARKEN.get("homag") == "HOMAG")
check("„man“ wird NICHT zur Marke MAN", "man" not in _E.EINGEBAUTE_MARKEN and "man" not in _E.EINGEBAUTE_SYNONYME)
check("Neue unerwünschte Wörter: nahaufnahme, idyllisch", {"nahaufnahme", "idyllisch"} <= _E.EINGEBAUTE_UNERWUENSCHTE)
_neu = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
_s, _u, _ = ft.lade_bibliotheken(_neu)
check("Neuer Nutzer bekommt sie in den Dateien (über 450 Synonyme/Marken)", len(_s) > 450 and "dog" in _s, len(_s))
ft.lade_bibliotheken(ordner)

print("6) Ohne Bibliotheks-Ordner: eingebaute Listen")
ft.lade_bibliotheken("")
check("Eingebaute Synonyme aktiv", ft.synonyme().get("welpe") == "Hund" and "outdoor" in ft.unerwuenscht())

print("7) Mehrzahl an den eigenen Bestand angleichen")
ft.BESTAND = {"lagerregal": "Lagerregal", "reis": "Reis", "baum": "Baum", "eis": "Eis", "haus": "Haus",
              "brett": "Brett", "auto": "Auto", "rind": "Rind", "west": "West", "tanne": "Tanne", "kuh": "Kuh"}
faelle = {"Lagerregale": "Lagerregal", "Bäume": "Baum", "Häuser": "Haus", "Bretter": "Brett", "Autos": "Auto",
          "Tannen": "Tanne", "Reise": None, "Eisen": None, "Rinde": None, "Westen": None, "Kühe": None,
          "Holzbretter": None}
for wort, erwartet in faelle.items():
    check(f"{wort} -> {erwartet}", ft.einzahl_im_bestand(wort) == erwartet, ft.einzahl_im_bestand(wort))
ft.BESTAND_ANGLEICHEN = True
ft.BESTAND.update({"kiste": "Kiste", "hecke": "Hecke"})       # Schritt 122: „zäune“ ist jetzt ein Synonym
check("Testwörter stehen nicht in der Synonymliste", not {"kisten", "hecken"} & set(ft.synonyme()))
r = ft.bereinige_ki_tags(["Kisten", "Reise", "Hecken"], {})
check("Beim Bereinigen angewandt", r == ["Kiste", "Reise", "Hecke"], r)
check("Für den CSV-Hinweis gemerkt", ft.LETZTE_ANGLEICHUNGEN == ["Kisten -> Kiste", "Hecken -> Hecke"],
      ft.LETZTE_ANGLEICHUNGEN)
ft.BESTAND_ANGLEICHEN = False
check("Abschaltbar", ft.bereinige_ki_tags(["Kisten"], {}) == ["Kisten"])
ft.BESTAND_ANGLEICHEN = True
check("Schreibweise des Bestands gewinnt ('lagerregal' -> 'Lagerregal')",
      ft.bereinige_ki_tags(["lagerregal"], {}) == ["Lagerregal"])

print("7b) Umgekehrt: Einzahl der KI an vorhandene Mehrzahl angleichen")
ft.BESTAND = {"bretter": "Bretter", "paletten": "Paletten", "bäume": "Bäume", "häuser": "Häuser",
              "reise": "Reise", "eisen": "Eisen", "rinde": "Rinde", "westen": "Westen", "autos": "Autos",
              "holzbretter": "Holzbretter"}
faelle = {"Brett": "Bretter", "Palette": "Paletten", "Baum": "Bäume", "Haus": "Häuser", "Auto": "Autos",
          "Reis": None, "Eis": None, "Rind": None, "West": None, "Holz": None, "Bretter": None}
for wort, erwartet in faelle.items():
    check(f"{wort} -> {erwartet}", ft.mehrzahl_im_bestand(wort) == erwartet, ft.mehrzahl_im_bestand(wort))
del ft.LETZTE_ANGLEICHUNGEN[:]
r = ft.bereinige_ki_tags(["Brett", "Reis"], {})
check("Beim Bereinigen angewandt (Brett -> Bretter)", r == ["Bretter", "Reis"], r)
check("Für den CSV-Hinweis gemerkt", ft.LETZTE_ANGLEICHUNGEN == ["Brett -> Bretter"], ft.LETZTE_ANGLEICHUNGEN)
check("Synonym 'bretter = Brett' steht nicht über dem eigenen Bestand",
      ft.bereinige_ki_tags(["Bretter", "Paletten"], {}) == ["Bretter", "Paletten"],
      ft.bereinige_ki_tags(["Bretter", "Paletten"], {}))
ft.BESTAND = {"brett": "Brett", "bretter": "Bretter"}
check("Gibt es beide Formen, bleibt die KI-Form", ft.bereinige_ki_tags(["Brett"], {}) == ["Brett"])
ft.BESTAND_ANGLEICHEN = False
check("Abschaltbar (auch umgekehrt)", ft.bereinige_ki_tags(["Brett"], {}) == ["Brett"])
ft.BESTAND_ANGLEICHEN = True
ft.BESTAND = {}

print("8) Bestand = nur EIGENE Tags (frühere KI-Tags zählen nicht)")
meta = {"a.jpg": {"Subject": ["Lagerregal", "Geschäfte"], "SourceFile": "a.jpg"}}
ft.BILD_ORDNER = tmp
kontext = {"protokoll": {"a.jpg": {"subject": ["Geschäfte"]}}, "alt_csv": {}}
b = ft.sammle_bestand({os.path.join(tmp, "a.jpg"): meta["a.jpg"]}, kontext)
check("Eigener Tag im Bestand, alter KI-Tag nicht", b == {"lagerregal": "Lagerregal"}, b)

print("8b) Mehrere Schreibweisen (HOMAG / Homag)")
ft.VORHANDENE_TAGS_ALS_VORLAGE = True; ft.MAX_VORLAGE_TAGS = 50
metas = {f"{i}.jpg": {"Subject": ["Homag" if i < 2 else "HOMAG", "Typenschild"]} for i in range(5)}
v = ft.sammle_vokabular_aus_bestand(metas)
check("Vorlage nimmt die häufigste Schreibweise, nicht die zuerst gefundene", "HOMAG" in v and "Homag" not in v, v)
vmap = {t.lower(): t for t in v}
ft.BESTAND = {"homag": "Homag"}                       # z. B. nur alte Fotos im Lauf
check("Ohne eigenes Synonym gilt die Schreibweise der Vorlage", ft.bereinige_ki_tags(["Homag"], vmap) == ["HOMAG"])
ft.TAG_SYNONYME = {"homag": "HOMAG"}
check("Eigenes Synonym 'Homag = HOMAG' schlägt die Schreibweise im Bestand",
      ft.bereinige_ki_tags(["Homag", "homag"], {"homag": "Homag"}) == ["HOMAG"],
      ft.bereinige_ki_tags(["Homag", "homag"], {"homag": "Homag"}))
check("KI-Antwort 'HOMAG' (wird zuerst zu 'Homag' normalisiert) bleibt HOMAG",
      ft.bereinige_ki_tags(["HOMAG"], {"homag": "Homag"}) == ["HOMAG"])
ft.TAG_SYNONYME = {}
check("Eingebaute Synonyme: vorhandene Schreibweise hat weiter Vorrang ('Lkw')",
      ft.bereinige_ki_tags(["Lastwagen"], {"lkw": "Lkw"}) == ["Lkw"])
ft.BESTAND = {}

print("9) Regeln für die KI als Bibliothek (de\\KI_Regeln.txt)")
ordner2 = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
ft.PROMPT_REGELN = []
syn, _, info = ft.lade_bibliotheken(ordner2)
rp = os.path.join(ordner2, "de", "KI_Regeln.txt")
check("Datei angelegt, alle eingebauten Regeln aktiv", info["regeln"] == ft.EINGEBAUTE_KI_REGELN
      and info["regel_dateien"] == ["KI_Regeln.txt"], info["regeln"][:2])
check("Regeln werden nicht als Synonyme gelesen (Kommas, Klammern)", syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN})
check("Prompt unverändert gegenüber den eingebauten Regeln",
      all(f"({i}) {r}" in ft.baue_prompt([]) for i, r in enumerate(ft.EINGEBAUTE_KI_REGELN, 1)))
tier = next(r for r in ft.EINGEBAUTE_KI_REGELN if r.startswith("Tierarten"))
t = open(rp, encoding="utf-8").read().replace(tier, "# " + tier) + "Sonnenaufgang -> nur bei sichtbarer Sonne = Regel A.\n"
open(rp, "w", encoding="utf-8").write(t)
open(os.path.join(ordner2, "de", "KI_Regeln_Englisch.txt"), "w", encoding="utf-8").write(
    "# Rules in English\nTag only what is clearly visible.\n")
_, _, info = ft.lade_bibliotheken(ordner2)
check("Abgeschaltete Regel (#) gilt nicht", tier not in info["regeln"] and tier not in ft.baue_prompt([]))
check("Eigene Zeile in der Datei gilt ('->' und '=' gehören zum Text)",
      "Sonnenaufgang -> nur bei sichtbarer Sonne = Regel A." in info["regeln"]
      and "sonnenaufgang" not in ft.synonyme())
check("Weitere Regel-Datei (andere Sprache) wird mitgelesen", "Tag only what is clearly visible." in info["regeln"]
      and info["regel_dateien"] == ["KI_Regeln.txt", "KI_Regeln_Englisch.txt"], info["regel_dateien"])
ft.PROMPT_REGELN = ["Meine Regel.", ft.EINGEBAUTE_KI_REGELN[0]]
r = ft.ki_regeln()
check("Eigene Regeln kommen am Ende dazu, doppelte nur einmal",
      r[-1] == "Meine Regel." and r.count(ft.EINGEBAUTE_KI_REGELN[0]) == 1, r[-3:])
ft.PROMPT_REGELN = []
alt_stand = ft.BIBLIOTHEK_STAND
ft.EINGEBAUTE_KI_REGELN.append("Neue eingebaute Regel.")
ft.BIBLIOTHEK_STAND = alt_stand + 1
_, _, info = ft.lade_bibliotheken(ordner2)
text = open(rp, encoding="utf-8").read()
check("Update ergänzt fehlende Regel, Abgeschaltetes bleibt aus", "Neue eingebaute Regel." in info["regeln"]
      and tier not in info["regeln"] and text.count(tier) == 1)
ft.lade_bibliotheken(ordner2)
check("Zweiter Aufruf ergänzt nichts doppelt", open(rp, encoding="utf-8").read().count("Neue eingebaute Regel.") == 1)
ft.EINGEBAUTE_KI_REGELN.pop(); ft.BIBLIOTHEK_STAND = alt_stand
ft.lade_bibliotheken("")
check("Ohne Bibliotheks-Ordner: eingebaute Regeln", ft.ki_regeln() == ft.EINGEBAUTE_KI_REGELN)

print("10) Oberfläche: gespeicherte Regeln wandern in die Bibliothek")
paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter  # noqa: F401
    gui_da = os.path.isfile(os.path.join(paket, "Fotiqueta.py"))
except ImportError:
    gui_da = False
if not gui_da:
    print("  (Oberfläche/tkinter nicht vorhanden - Teil 10 entfällt)")
else:
    sys.path.insert(0, paket)
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")   # nie in die echte Bibliothek
    pf = os.path.join(tempfile.mkdtemp(), "g.json")
    eb = ft.EINGEBAUTE_KI_REGELN
    gespeichert = [eb[1], eb[0], "Meine Regel."] + [r for r in eb[2:] if not r.startswith("Tierarten")]
    json.dump({"PROMPT_REGELN": "\n".join(gespeichert), "_synonyme_stand": 23}, open(pf, "w", encoding="utf-8"))
    w = gui.lade_einstellungen(pf)
    check("Im Feld bleibt nur die eigene Regel", w["PROMPT_REGELN"] == "Meine Regel.", w["PROMPT_REGELN"])
    _, _, info = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    erwartet = [r for r in gespeichert if r != "Meine Regel."]
    check("Bibliothek übernimmt die gespeicherte Reihenfolge (Prompt bleibt gleich)", info["regeln"] == erwartet,
          info["regeln"][:2])
    check("Selbst gelöschte Regel ist in der Bibliothek abgeschaltet", not any(r.startswith("Tierarten")
          for r in info["regeln"]) and "# Tierarten" in open(os.path.join(ft.BIBLIOTHEK_ORDNER, "de",
                                                                         "KI_Regeln.txt"), encoding="utf-8").read())
    ft.PROMPT_REGELN = gui.einlesen("PROMPT_REGELN", "zeilen", w["PROMPT_REGELN"])
    check("Wirksame Regeln = vorher gespeicherte Liste", ft.ki_regeln() == erwartet + ["Meine Regel."], ft.ki_regeln()[-2:])
    gui.speichere_einstellungen(w, pf)
    check("Nach dem Speichern: keine erneute Umstellung", gui.lade_einstellungen(pf)["PROMPT_REGELN"] == "Meine Regel.")
    check("Neuer Standard: Feld leer", gui.STANDARD["PROMPT_REGELN"] == "")
    ft.PROMPT_REGELN = []
    ft.BIBLIOTHEK_ORDNER = ""
    ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
