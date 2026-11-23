# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft die Verbesserungen aus dem Lauf über einen bereits getaggten Bestand (V26.11.20): Synonyme (Moos,
# Künstliche Intelligenz, Palette, Rohr, Lkw), Regel "Dokument nur für Papier", allgemeine Begriffe weglassen,
# einmaliges Ergänzen in gespeicherten Oberflächen-Einstellungen.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, json, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

print("1) Synonyme")
b = ft.bereinige_ki_tags(["Moss", "KünstlicheIntelligenz", "Paletten", "Rohre", "LASTWAGEN", "KI", "Münzen"], {})
check("Moss->Moos, KünstlicheIntelligenz->Künstliche Intelligenz, Paletten->Palette, Rohre->Rohr, Lastwagen->LKW",
      b[:5] == ["Moos", "Künstliche Intelligenz", "Palette", "Rohr", "LKW"], b)
check("KI -> Künstliche Intelligenz (ohne Dublette), Münzen -> Münze", b[5:] == ["Münze"], b)
check("Vorhandene Schreibweise hat Vorrang ('Lkw' im Bestand bleibt 'Lkw')",
      ft.bereinige_ki_tags(["Lastwagen", "LKW"], {"lkw": "Lkw"}) == ["Lkw"])

b = ft.bereinige_ki_tags(["Geschäfte", "Werkstücke", "Holzbretter", "Lagerregale", "Werkshalle", "Fahrgäste"], {})
check("Mehrzahl aus dem Lauf vereinheitlicht, Personengruppen bleiben",
      b == ["Geschäft", "Werkstück", "Holzbrett", "Lagerregal", "Werkhalle", "Fahrgäste"], b)
check("Werkhalle + Werkshalle = ein Tag", ft.bereinige_ki_tags(["Werkhalle", "Werkshalle"], {}) == ["Werkhalle"])

print("2) Regel 'Dokument nur für Papier'")
check("Regel in den KI-Regeln", any(r.startswith("'Dokument' nur für") for r in ft.EINGEBAUTE_KI_REGELN))
check("Regel steht im Prompt", "'Dokument' nur für abfotografiertes Papier" in ft.baue_prompt([]))

print("3) Allgemeine Begriffe weglassen")
ft.OBERBEGRIFFE_WEGLASSEN = True
behalten, weg = ft.entferne_oberbegriffe(["LKW", "Erdarbeiten", "Hof", "Fahrzeug"], ["Drainage"])
check("'Fahrzeug' neben 'LKW' weg", weg == ["Fahrzeug"] and behalten == ["LKW", "Erdarbeiten", "Hof"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Fahrzeug", "Erdarbeiten"], ["Lkw"])
check("'Fahrzeug' neben eigenem 'Lkw' weg", weg == ["Fahrzeug"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Rohr", "Rohrleitung", "Hof"], ["Kanalrohr", "Drainage"])
check("'Rohr' (Teil von Kanalrohr) und 'Rohrleitung' (Liste) weg", sorted(weg) == ["Rohr", "Rohrleitung"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Holz", "Motorsäge"], ["Brennholz"])
check("'Holz' neben eigenem 'Brennholz' weg", weg == ["Holz"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Tor", "Hof", "Wiese"], ["Traktor", "Bahnhof"])
check("Kurze Wörter bleiben ('Tor' neben 'Traktor', 'Hof' neben 'Bahnhof')", weg == [], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Fahrzeug", "Straße"], ["Hochzeit"])
check("Ohne genaueren Begriff bleibt 'Fahrzeug'", weg == [], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Tiere", "Hund"], [])
check("'Tiere' neben KI-Tag 'Hund' weg", weg == ["Tiere"], (behalten, weg))
behalten, weg = ft.entferne_oberbegriffe(["Künstliche Intelligenz", "Intelligenz"], [])
check("Mehrwort-Begriffe werden nicht zerlegt", weg == [], (behalten, weg))
ft.OBERBEGRIFFE_WEGLASSEN = False
check("Abschaltbar", ft.entferne_oberbegriffe(["Lkw", "Fahrzeug"], []) == (["Lkw", "Fahrzeug"], []))
ft.OBERBEGRIFFE_WEGLASSEN = True
check("Ortstags sind nicht betroffen (kommen erst danach dazu): 'Österreich' neben 'Oberösterreich' bleibt",
      ft.vereinige_tags(["Oberösterreich"], ["Österreich"]) == ["Oberösterreich", "Österreich"])

print("4) Oberfläche: gespeicherte Einstellungen werden einmalig ergänzt")
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
tmp = tempfile.mkdtemp()
ft.BIBLIOTHEK_ORDNER = os.path.join(tmp, "Bibliotheken")      # nie in die echte Bibliothek schreiben
pf = os.path.join(tmp, "g.json")
alt_regeln = "\n".join(r for r in ft.EINGEBAUTE_KI_REGELN if not r.startswith("'Dokument'"))
def wirksame_regeln(feld):
    """Regeln, die im Prompt landen: Regel-Bibliothek + Feld 'Eigene Regeln'."""
    ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)
    ft.PROMPT_REGELN = [z for z in feld.splitlines() if z.strip()]
    try:
        return ft.ki_regeln()
    finally:
        ft.PROMPT_REGELN = []
# gespeicherte Liste wie bei Stand 19: alle damaligen eingebauten Einträge, ohne "grasfeld" (vom Nutzer gelöscht),
# dazu ein eigener Eintrag
spaeter = set().union(*gui.SYNONYME_SEIT.values())
stand19 = [f"{k} = {v}" for k, v in {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN}.items()
           if k not in spaeter and k != "grasfeld"] + ["meinwort = Mein Wort"]
json.dump({"TAG_SYNONYME": "\n".join(stand19), "PROMPT_REGELN": alt_regeln, "_synonyme_stand": 19},
          open(pf, "w", encoding="utf-8"))
w = gui.lade_einstellungen(pf)
check("Im Feld bleibt nur der eigene Eintrag", w["TAG_SYNONYME"] == "meinwort = Mein Wort", w["TAG_SYNONYME"][:120])
syn = ft.lade_bibliotheken(ft.BIBLIOTHEK_ORDNER)[0]
check("Neue Einträge (moss) wirken über die Bibliothek", syn.get("moss") == "Moos")
check("Früher gelöschter Eintrag (grasfeld) ist in der Bibliothek abgeschaltet", "grasfeld" not in syn
      and "# grasfeld = Wiese" in open(os.path.join(ft.BIBLIOTHEK_ORDNER, "Synonyme_Deutsch.txt"), encoding="utf-8").read())
check("Regel 'Dokument' einmalig ergänzt", sum(r.startswith("'Dokument' nur für")
                                                for r in wirksame_regeln(w["PROMPT_REGELN"])) == 1)
ohne_tier = "\n".join(r for r in ft.EINGEBAUTE_KI_REGELN if not r.startswith("Tierarten"))
json.dump({"PROMPT_REGELN": ohne_tier, "_synonyme_stand": 19}, open(pf, "w", encoding="utf-8"))
w = gui.lade_einstellungen(pf)
check("Selbst gelöschte Tierarten-Regel kommt bei Stand 19 nicht wieder",
      not any("Tierarten" in r for r in wirksame_regeln(w["PROMPT_REGELN"])))
json.dump({"PROMPT_REGELN": "Nur meine Regel", "_synonyme_stand": gui.SYNONYME_STAND}, open(pf, "w", encoding="utf-8"))
check("Aktueller Stand: nichts ergänzt", gui.lade_einstellungen(pf)["PROMPT_REGELN"] == "Nur meine Regel")
check("Schalter in der Oberfläche", any(f[0] == "OBERBEGRIFFE_WEGLASSEN" for f in gui.FELDER)
      and gui.STANDARD["OBERBEGRIFFE_WEGLASSEN"] is True)

print("5) Temperatur und gleiches Modell")
check("Standard-Temperatur 0", ft.KI_TEMPERATUR == 0.0 and gui.STANDARD["KI_TEMPERATUR"] in ("0.0", "0"))
json.dump({"KI_TEMPERATUR": "0.2", "_synonyme_stand": 22}, open(pf, "w", encoding="utf-8"))
check("Gespeicherte 0.2 wird einmalig auf 0 gesetzt", gui.lade_einstellungen(pf)["KI_TEMPERATUR"] == gui.STANDARD["KI_TEMPERATUR"])
json.dump({"KI_TEMPERATUR": "0.5", "_synonyme_stand": 22}, open(pf, "w", encoding="utf-8"))
check("Selbst gewählter Wert (0.5) bleibt", gui.lade_einstellungen(pf)["KI_TEMPERATUR"] == "0.5")
json.dump({"KI_TEMPERATUR": "0.2", "_synonyme_stand": gui.SYNONYME_STAND}, open(pf, "w", encoding="utf-8"))
check("Nach der Umstellung bewusst gesetzte 0.2 bleibt", gui.lade_einstellungen(pf)["KI_TEMPERATUR"] == "0.2")
check("Schalter 'gleiches Modell' in der Oberfläche, Standard an",
      any(f[0] == "GLEICHES_MODELL_UEBERSPRINGEN" for f in gui.FELDER) and gui.STANDARD["GLEICHES_MODELL_UEBERSPRINGEN"] is True)
e = ft.endgueltiger_eintrag([], [], {"ki_subject": ["A"], "ki_tagslist": []}, None, "modell-x")
check("Protokoll merkt sich das Modell", e.get("modell") == "modell-x", e)

print("6) Modell: Embedding-Modelle aussortieren, antwortendes Modell vermerken")
NS = types.SimpleNamespace
check("Embedding erkannt", ft.ist_embedding_modell("text-embedding-nomic-embed-text-v1.5")
      and not ft.ist_embedding_modell("qwen3-vl-8b-instruct"))
alt_client = ft.erstelle_client
daten = [NS(id="qwen3-vl-8b-instruct"), NS(id="text-embedding-nomic-embed-text-v1.5"), NS(id="gemma-4-12b")]
ft.erstelle_client = lambda: NS(with_options=lambda **o: NS(models=NS(list=lambda: NS(data=daten))))
check("Modellliste ohne Embedding-Modell", ft.modell_liste() == ["qwen3-vl-8b-instruct", "gemma-4-12b"], ft.modell_liste())
alt_modell = ft.MODELL
ft.MODELL = "text-embedding-nomic-embed-text-v1.5"
try:
    ft.waehle_modell(); fehler = ""
except RuntimeError as ex:
    fehler = str(ex)
check("Gewähltes Embedding-Modell bricht mit klarer Meldung ab", "Embedding-Modell" in fehler, fehler)
ft.MODELL = alt_modell; ft.erstelle_client = alt_client

antwort_json = '{"beschreibung": "Ein Hund auf einer Wiese.", "tags": ["Hund", "Wiese", "Baum"]}'
alt_b64, alt_cl = ft.bild_zu_base64, getattr(ft, "client", None)
ft.bild_zu_base64 = lambda p: "AAAA"
ft.client = NS(chat=NS(completions=NS(create=lambda **k: NS(model="qwen3-vl-8b-instruct", choices=[
    NS(message=NS(content=antwort_json), finish_reason="stop")]))))
ft.analysiere_bild("x.jpg", "text-embedding-nomic-embed-text-v1.5", "Prompt", {})
check("analysiere_bild merkt sich das antwortende Modell", ft.LETZTES_ANTWORT_MODELL == "qwen3-vl-8b-instruct",
      ft.LETZTES_ANTWORT_MODELL)
ft.bild_zu_base64 = alt_b64; ft.client = alt_cl

import io, contextlib
alt_an, alt_vgl, alt_gps = ft.analysiere_bild, ft.NUR_VERGLEICHEN, ft.GPS_ZU_ORT_AUFLOESEN
def ki_mit_anderem_modell(pfad, modell, prompt, vmap):
    ft.LETZTES_ANTWORT_MODELL = "qwen3-vl-8b-instruct"
    return "Ein Hund.", ["Hund", "Wiese", "Baum"]
ft.analysiere_bild = ki_mit_anderem_modell
ft.NUR_VERGLEICHEN = True; ft.GPS_ZU_ORT_AUFLOESEN = False
ft.BILD_ORDNER = tmp; ft.MODELL_ABWEICHUNG_GEMELDET.clear()
kontext = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(tmp, "p.json"),
           "alt_csv": {}, "alt_csv_beschr": {}}
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    z1 = ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), {"SourceFile": "a.jpg"}, "text-embedding-x", "P", kontext, 1, 2)
    z2 = ft.verarbeite_bild(os.path.join(tmp, "b.jpg"), {"SourceFile": "b.jpg"}, "text-embedding-x", "P", kontext, 2, 2)
check("CSV vermerkt das antwortende Modell", z1["Modell"] == "qwen3-vl-8b-instruct", z1.get("Modell"))
check("Hinweis nennt gewähltes und antwortendes Modell",
      "Geantwortet hat qwen3-vl-8b-instruct (gewählt: text-embedding-x)" in z1["Hinweis"], z1["Hinweis"])
check("Warnung in der Ausgabe nur einmal je Lauf", puffer.getvalue().count("[Warnung] Gewählt ist") == 1,
      puffer.getvalue()[-300:])
def ki_gleiches_modell(pfad, modell, prompt, vmap):
    ft.LETZTES_ANTWORT_MODELL = modell
    return "Ein Hund.", ["Hund", "Wiese", "Baum"]
ft.analysiere_bild = ki_gleiches_modell
with contextlib.redirect_stdout(io.StringIO()):
    z3 = ft.verarbeite_bild(os.path.join(tmp, "c.jpg"), {"SourceFile": "c.jpg"}, "qwen3-vl-8b-instruct", "P", kontext, 1, 1)
check("Gleiches Modell: kein Hinweis", z3["Modell"] == "qwen3-vl-8b-instruct" and "Geantwortet" not in z3["Hinweis"], z3)
ft.analysiere_bild, ft.NUR_VERGLEICHEN, ft.GPS_ZU_ORT_AUFLOESEN = alt_an, alt_vgl, alt_gps

print("7) Veröffentlichung: Kennung gegenüber OpenStreetMap")
alt_url = ft.PROJEKT_URL
ft.PROJEKT_URL = ""
check("Kennung ohne Projektadresse", ft.programm_kennung() == f"Foto-Tagger/{ft.VERSION}", ft.programm_kennung())
ft.PROJEKT_URL = "https://example.org/foto-tagger"
check("Kennung mit Projektadresse", ft.programm_kennung() == f"Foto-Tagger/{ft.VERSION} (+https://example.org/foto-tagger)")
ft.PROJEKT_URL = alt_url
check("Quellenangabe OpenStreetMap vorhanden", "© OpenStreetMap-Mitwirkende" in ft.OSM_QUELLENANGABE)
check("Nominatim wird mit der Programmkennung angelegt",
      "Nominatim(user_agent=programm_kennung()" in open(os.path.join(os.path.dirname(SKRIPT), "ft_ort.py"), encoding="utf-8").read())
check("Projektadresse ist eine GitHub-Adresse ohne Mail", ft.PROJEKT_URL.startswith("https://github.com/")
      and "@" not in ft.programm_kennung(), ft.programm_kennung())

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
