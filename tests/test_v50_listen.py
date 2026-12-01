# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 240 (Mehrsprachigkeit Phase 4): eingebaute Listen in der Sprache der Tags (inhalt\<kürzel>\listen.json) -
# Synonyme, unerwünschte Tags, Oberbegriffe, Anlässe, Verwandtschaft, Tageszeit-Wörter. Deutsch unverändert.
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

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


ft.TAG_SPRACHE = "de"
ft.lade_bibliotheken("")
ft.TAG_SYNONYME = {}; ft.UNERWUENSCHTE_TAGS = set(); ft.BESTAND = {}

print("1) Deutsch unverändert (jetzt aus inhalt\\de\\listen.json)")
check("Umfang wie bis Schritt 239", (len(ft.EINGEBAUTE_SYNONYME), len(ft.EINGEBAUTE_UNERWUENSCHTE), len(ft.OBERBEGRIFFE),
                                    len(ft.ANLAESSE), len(ft.ANLASS_ERSATZ), len(ft.IMMER_UNERWUENSCHT),
                                    len(ft.VERWANDTSCHAFT)) == (419, 51, 6, 40, 7, 8, 42))
check("Stichproben", ft.EINGEBAUTE_SYNONYME["welpe"] == "Hund" and ft.EINGEBAUTE_SYNONYME["dog"] == "Hund"
      and "outdoor" in ft.EINGEBAUTE_UNERWUENSCHTE and ft.ANLAESSE["firmung"] == "Firmung" and "Lkw" in ft.OBERBEGRIFFE["Fahrzeug"]
      and "mutter" in ft.VERWANDTSCHAFT and "berger" in ft.IMMER_UNERWUENSCHT)
src = open(os.path.join(os.path.dirname(SKRIPT), "ft_einstellungen.py"), encoding="utf-8").read()
check("Kein deutscher Listentext mehr im Code", '"haushund"' not in src and '"schwiegermutter"' not in src
      and '"Erstkommunion"' not in src)
check("Deutsch: Liste = Einstellung (Tests ändern sie dort)", IN.liste("synonyme") is ft.EINGEBAUTE_SYNONYME)
check("Tageszeit-Wörter Deutsch", IN.tageszeit() == ("Sonnenaufgang", "Sonnenuntergang"))

print("2) Englisch und Spanisch: eigene Listen, gleich aufgebaut")
hk = {"en": {k.lower() for k in IN.eintrag("anfrage", "hauptkategorien", sprache="en")} | {"pipeline"},
      "es": {k.lower() for k in IN.eintrag("anfrage", "hauptkategorien", sprache="es")} | {"tubería"}}
deutsche_ziele = set(ft.EINGEBAUTE_SYNONYME.values()) - set(ft.EINGEBAUTE_MARKEN.values())
for k in ("en", "es"):
    syn = IN.liste("synonyme", k)
    check(f"{k}: über 100 Synonyme, Schlüssel klein, kein Eintrag zeigt auf sich selbst", len(syn) > 100
          and all(s == s.lower() and s != v.lower() for s, v in syn.items()), len(syn))
    check(f"{k}: keine deutschen Zielwörter (Hund, Baum, Auto …)", not ({"Hund", "Baum", "Kirche", "Wald"} & set(syn.values())))
    check(f"{k}: unerwünschte Wörter, Verwandtschaft, Anlässe vorhanden", len(IN.liste("unerwuenscht", k)) > 30
          and len(IN.liste("verwandtschaft", k)) > 30 and len(IN.liste("anlaesse", k)) >= 15)
    check(f"{k}: Anlässe sind einzelne Wörter (der Ordnername wird wortweise verglichen)",
          all(" " not in a for a in IN.liste("anlaesse", k).values()))
    check(f"{k}: Oberbegriffe passen zu den Hauptkategorien der Sprache",
          {o.lower() for o in IN.liste("oberbegriffe", k)} <= hk[k], set(IN.liste("oberbegriffe", k)))
    check(f"{k}: Synonyme zeigen nie auf ein unerwünschtes Wort, außer auf „Personen/People“",
          not [v for v in syn.values() if v.lower() in IN.liste("unerwuenscht", k)], k)
check("Spanisch: Wörter verschiedener Länder werden nicht angeglichen (coche/carro/auto, móvil/celular)",
      IN.liste("synonyme", "es").get("carros") == "Carro" and IN.liste("synonyme", "es").get("autos") == "Auto"
      and "celular" not in IN.liste("synonyme", "es") and "móvil" not in IN.liste("synonyme", "es"))

print("3) Spanisch im Ablauf")
ft.TAG_SPRACHE = "es"
ft.lade_bibliotheken("")
r = ft.bereinige_ki_tags(["Perros", "Imagen", "Madre", "Playas", "Coches"], {})
check("Synonyme, unerwünschte Wörter und Verwandtschaft greifen", r == ["Perro", "Playa", "Coche"], r)
check("Oberbegriff fällt neben genauerem Tag weg (Vehículo neben Camión)",
      ft.entferne_oberbegriffe(["Vehículo", "Camión"], []) == (["Camión"], ["Vehículo"]))
check("Keine Regel für zusammengesetzte Wörter im Spanischen (Vela neben Novela bleibt)",
      ft.entferne_oberbegriffe(["Vela", "Novela"], [])[0] == ["Vela", "Novela"])
ft.BILD_ORDNER = os.path.join(tempfile.mkdtemp(), "Fotos"); ft.ORDNERNAME_AN_KI = True; ft.ANLASS_AUS_ORDNER = True
tags, neu = ft.anlass_aus_ordner(["Fiesta", "Pastel"], os.path.join(ft.BILD_ORDNER, "Boda_Ana", "x.jpg"))
check("Anlass aus dem Ordnernamen („Boda“), allgemeines „Fiesta“ fällt weg", tags == ["Boda", "Pastel"] and neu == "Boda",
      (tags, neu))
ft.TAGESZEIT_PRUEFEN = True
t, h = ft.pruefe_tageszeit(["Atardecer", "Mar"], {"DateTimeOriginal": "2024:05:01 08:30:00"})
check("Tageszeit-Prüfung mit spanischen Tags (8:30 Uhr: Atardecer -> Amanecer)", t == ["Amanecer", "Mar"]
      and "Atardecer -> Amanecer" in h, (t, h))
check("Rechtschreibung: Hauptkategorien der Sprache gelten als bekannt (kein Deutsch)",
      "familia" in {x.lower() for x in IN.hauptkategorien()})
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
syn, unerw, _ = ft.lade_bibliotheken(bib)
txt = open(os.path.join(bib, "es", "Sinonimos.txt"), encoding="utf-8").read()
check("„Sinonimos.txt“ und „Etiquetas_no_deseadas.txt“ bekommen die spanischen Listen",
      "perros = Perro" in txt and syn.get("perros") == "Perro" and "imagen" in unerw and "welpe" not in syn)
ft.lade_bibliotheken("")

print("4) Englisch im Ablauf")
ft.TAG_SPRACHE = "en"
r = ft.bereinige_ki_tags(["Dogs", "Photo", "Grandma", "Lorry"], {})
check("Englische Listen greifen", r == ["Dog", "Truck"], r)
t, _ = ft.pruefe_tageszeit(["Sunrise"], {"DateTimeOriginal": "2024:05:01 19:30:00"})
check("Tageszeit englisch (19:30 Uhr: Sunrise -> Sunset)", t == ["Sunset"], t)
check("Oberbegriff englisch (Animals neben Dog)", ft.entferne_oberbegriffe(["Animals", "Dog"], [])[1] == ["Animals"])

print("5) Deutsch weiter mit zusammengesetzten Wörtern")
ft.TAG_SPRACHE = "de"
check("„Rohr“ neben „Kanalrohr“ fällt weiter weg", ft.entferne_oberbegriffe(["Rohr", "Kanalrohr"], [])[1] == ["Rohr"])
ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
