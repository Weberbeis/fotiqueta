# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 236 (Mehrsprachigkeit Phase 4, Grundgerüst): Sprache der Tags (TAG_SPRACHE, getrennt von der
# Programmsprache), Inhaltsdaten in inhalt\<kürzel>\*.json, Bibliotheken je Sprache in BIBLIOTHEK_ORDNER\<kürzel> mit
# Dateinamen IN der Sprache, einmaliger Umzug der alten Bibliotheken nach „de“ (mit Sicherung).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, re, json, zipfile, tempfile, importlib.util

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
IN = sys.modules["ft_inhalt"]
SP = sys.modules["ft_sprache"]
B = sys.modules["ft_bibliotheken"]

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def schluessel(d, pfad=()):
    """Alle Wege zu Blättern (Texte/Listen) eines JSON-Inhalts."""
    if isinstance(d, dict):
        for k, v in d.items():
            yield from schluessel(v, pfad + (k,))
    else:
        yield pfad


SPRACHEN = ("de", "en", "es")
ft.TAG_SPRACHE = "de"

print("1) Inhaltssprachen und ihre Dateien")
check("Drei Tag-Sprachen: de, en, es (Nutzer 30.11.2026: „JA definitiv“)", IN.verfuegbar() == list(SPRACHEN), IN.verfuegbar())
check("Namen in der Sprache selbst", dict(IN.namen()) == {"de": "Deutsch", "en": "English", "es": "Español"}, IN.namen())
check("Vorgabe Deutsch", ft.TAG_SPRACHE == "de" and IN.sprache() == "de")
ft.TAG_SPRACHE = "xx"
check("Unbekannte Tag-Sprache: Deutsch", IN.sprache() == "de")
ft.TAG_SPRACHE = "de"
check("Getrennt von der Programmsprache (eigener Ordner „inhalt“, eigene Einstellung)",
      os.path.basename(IN.INHALT_ORDNER) == "inhalt" and IN.INHALT_ORDNER != SP.SPRACH_ORDNER)
for bereich in sorted(n[:-5] for n in os.listdir(os.path.join(IN.INHALT_ORDNER, "de")) if n.endswith(".json")):
    de = IN.laden("de", bereich)
    for k in ("en", "es"):
        andere = IN.laden(k, bereich)
        # Schritt 240: listen.json hat je Sprache eigene Einträge - dort zählen nur die Listen selbst
        _sk = (lambda d: sorted(d)) if bereich == "listen" else (lambda d: sorted(schluessel(d)))
        check(f"{k}/{bereich}.json: gleiche Schlüssel wie Deutsch", andere is not None and _sk(andere) == _sk(de),
              set(_sk(de)) ^ set(_sk(andere or {})))
        fehlt = []
        for p in schluessel(de):
            a, b = IN.eintrag(bereich, *p, sprache="de"), IN.eintrag(bereich, *p, sprache=k)
            if sorted(re.findall(r"\{(\w+)\}", json.dumps(a))) != sorted(re.findall(r"\{(\w+)\}", json.dumps(b))):
                fehlt.append(p)
        check(f"{k}/{bereich}.json: gleiche Platzhalter", not fehlt, fehlt)
for k in SPRACHEN:
    namen = [B.bibliothek_dateiname(a, k) for a in B.ARTEN + ("ki_regeln",)]
    check(f"{k}: sieben verschiedene Dateinamen, ohne Akzente, .txt", len(set(namen)) == 7
          and all(re.fullmatch(r"[A-Za-z_]+\.txt", n) for n in namen), namen)
    check(f"{k}: jede Datei wird an ihrem Namensanfang richtig erkannt",
          all(B.bibliothek_art(B.bibliothek_dateiname(a, k), k) == ("synonyme" if a == "marken" else a)
              for a in B.ARTEN + ("ki_regeln",)),
          [(a, B.bibliothek_art(B.bibliothek_dateiname(a, k), k)) for a in B.ARTEN + ("ki_regeln",)])
    check(f"{k}: „Bibliothek-Stand:“ (technische Kennung) unverändert im Kopf der KI-Regeln",
          "Bibliothek-Stand: {stand}" in IN.eintrag("bibliotheken", "ki_regeln_kopf", sprache=k))
check("Namen wie vereinbart (Nutzer 30.11.2026: „so einplanen“)",
      [B.bibliothek_dateiname("unerwuenscht", k) for k in SPRACHEN]
      == ["Unerwuenschte_Tags.txt", "Unwanted_Tags.txt", "Etiquetas_no_deseadas.txt"]
      and B.bibliothek_dateiname("ki_regeln", "es") == "Reglas_IA.txt"
      and B.bibliothek_dateiname("geschuetzt", "en") == "Protected_Tags.txt")
check("Zusatzdateien: Art am Namensanfang der Sprache",
      B.bibliothek_art("Etiquetas_no_deseadas_Pesca.txt", "es") == "unerwuenscht"
      and B.bibliothek_art("Unwanted_Fishing.txt", "en") == "unerwuenscht"
      and B.bibliothek_art("KI_Regeln_Englisch.txt", "de") == "ki_regeln"
      and B.bibliothek_art("Sinonimos_propios_2.txt", "es") == "eigene"
      and B.bibliothek_art("Sinonimos_Pesca.txt", "es") == "synonyme")

print("2) Umzug der alten Bibliotheken (bis V26.11.30 direkt im Ordner) nach „de“")
bib = os.path.join(tempfile.mkdtemp(), "Bibliotheken"); os.makedirs(bib)
_st = f"# Bibliothek-Stand: {B.BIBLIOTHEK_STAND}\n"          # aktueller Stand: nichts wird ergänzt
alt = {"Synonyme_Deutsch.txt": _st + "tuna = Thunfisch\n",
       "Unerwuenschte_Tags_Deutsch.txt": _st + "kescher\n",
       "KI_Regeln_Deutsch.txt": _st + "Meine Regel.\n",
       "Geschuetzte_Tags.txt": "Firmenfeier\n", "Eigene_Synonyme.txt": "rotauge = Rotauge\n",
       "Unerwuenschte_Tags_Angeln.txt": "blinker\n"}
for n, t in alt.items():
    open(os.path.join(bib, n), "w", encoding="utf-8").write(t)
gemeldet = []
_alt_zeile = sys.modules["ft_ausgabe"].zeile
sys.modules["ft_ausgabe"].zeile = lambda text, **k: gemeldet.append((text, k))
try:
    syn, unerw, info = ft.lade_bibliotheken(bib)
finally:
    sys.modules["ft_ausgabe"].zeile = _alt_zeile
de = os.path.join(bib, "de")
check("Alle Dateien liegen jetzt in „de“, „_Deutsch“ fällt weg, eigene Zusatzdatei wandert mit",
      {"Synonyme.txt", "Unerwuenschte_Tags.txt", "KI_Regeln.txt", "Geschuetzte_Tags.txt", "Eigene_Synonyme.txt",
       "Unerwuenschte_Tags_Angeln.txt"} <= set(os.listdir(de))
      and not [n for n in os.listdir(bib) if n.endswith(".txt")], (os.listdir(bib), os.listdir(de)))
sich = [n for n in os.listdir(bib) if n.startswith("Sicherung_vor_Sprachordnern_") and n.endswith(".zip")]
with zipfile.ZipFile(os.path.join(bib, sich[0])) as z:
    check("Vorher gesichert (Regel 7): ZIP mit allen alten Dateien, Inhalt gleich", len(sich) == 1
          and all(z.read(n).decode("utf-8").replace("\r\n", "\n") == t for n, t in alt.items()), sich)
check("Inhalte gelten weiter (Synonym, unerwünscht, Zusatzdatei, Regel, Schutzliste, eigene Synonyme)",
      syn.get("tuna") == "Thunfisch" and {"kescher", "blinker"} <= unerw and info["regeln"] == ["Meine Regel."]
      and ft.geschuetzte_tags() == {"firmenfeier"} and ft.eigene_synonyme().get("rotauge") == "Rotauge",
      (info["regeln"], ft.geschuetzte_tags()))
check("Hinweis im Protokoll (Anzahl, Ordner, Sicherung)", len(gemeldet) == 1 and de in gemeldet[0][0]
      and sich[0] in gemeldet[0][0] and SP.zahl(6) in gemeldet[0][0], gemeldet)
ft.lade_bibliotheken(bib)
check("Zweites Laden: kein zweiter Umzug, keine zweite Sicherung",
      len([n for n in os.listdir(bib) if n.endswith(".zip")]) == 1)
# alte Export-Datei importiert, „de“ gibt es schon: die importierte Datei gilt, die alte steht in der Sicherung
open(os.path.join(bib, "Eigene_Synonyme.txt"), "w", encoding="utf-8").write("barbe = Barbe\n")
open(os.path.join(bib, "Synonyme.txt"), "w", encoding="utf-8").write("a = B\n")
open(os.path.join(bib, "Synonyme_Deutsch.txt"), "w", encoding="utf-8").write("c = D\n")
ft.lade_bibliotheken(bib)
check("Nachzügler (Import einer alten Umzugs-ZIP): ersetzen die Datei in „de“",
      "barbe = Barbe" in open(os.path.join(de, "Eigene_Synonyme.txt"), encoding="utf-8").read()
      and ft.eigene_synonyme().get("barbe") == "Barbe")
check("Gleicher Zielname zweimal („Synonyme.txt“ + „Synonyme_Deutsch.txt“): nichts wird überschrieben",
      "a = B" in open(os.path.join(de, "Synonyme.txt"), encoding="utf-8").read()
      and "c = D" in open(os.path.join(de, "Synonyme_Deutsch.txt"), encoding="utf-8").read()
      and ft.synonyme().get("a") == "B" and ft.synonyme().get("c") == "D")
with zipfile.ZipFile(os.path.join(bib, sorted(n for n in os.listdir(bib) if n.endswith(".zip"))[-1])) as z:
    check("Die zweite Sicherung enthält auch den Ordner „de“ vorher", "de/Eigene_Synonyme.txt" in z.namelist()
          and "rotauge" in z.read("de/Eigene_Synonyme.txt").decode("utf-8"), z.namelist())

print("3) Deutsche Bibliotheken wie bisher (gleicher Inhalt und Kopf)")
neu = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
syn, unerw, info = ft.lade_bibliotheken(neu)
check("Neuer Nutzer: alles in „de“, eingebaute Listen und Regeln", sorted(info["dateien"]) == sorted(
      B.bibliothek_dateiname(a, "de") for a in B.ARTEN + ("ki_regeln",))
      and syn == {**ft.EINGEBAUTE_SYNONYME, **ft.EINGEBAUTE_MARKEN} and info["regeln"] == ft.EINGEBAUTE_KI_REGELN
      and info["ordner"] == os.path.join(neu, "de") and os.listdir(neu) == ["de"], info["dateien"])
kopf = open(os.path.join(neu, "de", "Synonyme.txt"), encoding="utf-8").read().splitlines()[:7]
check("Kopf der Synonyme wortgleich wie bis V26.11.30", kopf == [
    "# Fotiqueta Bibliothek: Synonyme (Deutsch): Mehrzahl, Englisch, gleiche Bedeutung -> ein Begriff",
    f"# Bibliothek-Stand: {ft.BIBLIOTHEK_STAND}",
    "# Eine Zeile pro Eintrag: alt = neu. Groß-/Kleinschreibung links ist egal.",
    "# Abschalten: ein # davor setzen (nicht löschen) - dann wird der Eintrag bei Updates nicht wieder ergänzt.",
    "# Neue Programmversionen ergänzen hier nur FEHLENDE Einträge; eigene Änderungen bleiben.",
    "# Weitere Bibliotheken: einfach eine weitere .txt-Datei in diesen Ordner legen.", ""], kopf)
kopf = open(os.path.join(neu, "de", "Geschuetzte_Tags.txt"), encoding="utf-8").read().splitlines()[2:4]
check("Kopf der Schutzliste wie bisher", kopf == ["# Eine Zeile pro Eintrag (ein Tag). Groß-/Kleinschreibung links ist egal.",
                                                 "# Ein # davor schaltet einen Eintrag ab, ohne ihn zu löschen."], kopf)

print("4) Andere Tag-Sprache: eigener Ordner, eigene Namen, keine deutschen Listen")
ft.TAG_SPRACHE = "es"
syn, unerw, info = ft.lade_bibliotheken(neu)
es = os.path.join(neu, "es")
check("Ordner „es“ mit spanischen Dateinamen", sorted(os.listdir(es)) == sorted(
      B.bibliothek_dateiname(a, "es") for a in B.ARTEN + ("ki_regeln",)) and info["ordner"] == es, os.listdir(es))
check("Spanische Synonyme + Marken, spanische unerwünschte Wörter (240) und KI-Regeln (237)",
      syn == {**IN.liste("synonyme", "es"), **IN.liste("marken", "es")} and unerw == IN.liste("unerwuenscht", "es")
      and info["regeln"] == IN.eingebaute_regeln("es")
      and info["regeln"][0].startswith("Etiqueta solo"), (len(syn), len(unerw), info["regeln"][:1]))
check("Es gilt NUR der Ordner der Tag-Sprache (deutsche Bibliothek wirkt nicht)",
      "welpe" not in ft.synonyme() and "draußen" not in B.BIBLIOTHEK_UNERWUENSCHT)
txt = open(os.path.join(es, "Etiquetas_protegidas.txt"), encoding="utf-8").read()
check("Kopf auf Spanisch, Stand-Kennung technisch", txt.startswith("# Biblioteca de Fotiqueta: Etiquetas protegidas")
      and f"# Bibliothek-Stand: {ft.BIBLIOTHEK_STAND}" in txt and "Un # delante" in txt, txt[:200])
check("Schutz setzen schreibt in „Etiquetas_protegidas.txt“", B.setze_schutz(neu, "Boda")
      and "Boda" in open(os.path.join(es, "Etiquetas_protegidas.txt"), encoding="utf-8").read()
      and ft.geschuetzte_tags() == {"boda"})
check("Schutz aufheben: Vermerk auf Spanisch", B.setze_schutz(neu, "Boda", False)
      and "(protección quitada el " in open(os.path.join(es, "Etiquetas_protegidas.txt"), encoding="utf-8").read())
n, _ = B.uebernimm_eigene_synonyme(neu, {"perro": "Perro"})
check("Eigene Synonyme gehen in „Sinonimos_propios.txt“ (Vermerk auf Spanisch)", n == 1
      and "--- tomado de la ventana del programa el " in open(os.path.join(es, "Sinonimos_propios.txt"),
                                                            encoding="utf-8").read())
check("Programmtexte nennen den Dateinamen der Tag-Sprache ({bib_…})",
      "Palabras_conocidas.txt" in SP.text("rechtschreibung", "unbekannt", anzahl=2, liste="a", weggelassen="")
      and "{bib_" not in SP.text("einstellungen", "felder", "UNERWUENSCHTE_TAGS", "hinweis"))
ft.TAG_SPRACHE = "en"
check("… und in Englisch", "Known_Words.txt" in SP.text("rechtschreibung", "unbekannt", anzahl=1, liste="a",
                                                         weggelassen=""))
ft.TAG_SPRACHE = "de"
check("Zurück auf Deutsch: deutsche Bibliotheken wieder wirksam, „es“ bleibt liegen",
      ft.lade_bibliotheken(neu)[0].get("welpe") == "Hund" and os.path.isdir(es)
      and "Bekannte_Woerter.txt" in SP.text("rechtschreibung", "unbekannt", anzahl=1, liste="a", weggelassen=""))
ft.lade_bibliotheken("")

print("5) Einstellung TAG_SPRACHE")
ft.TAG_SPRACHE = "de"
pf = os.path.join(tempfile.mkdtemp(), "gui_einstellungen.json")
json.dump({"TAG_SPRACHE": "es"}, open(pf, "w", encoding="utf-8"))
check("Beim Laden des Kerns aus den Einstellungen gelesen", IN.waehle_aus_einstellungen(pf) == "es" and ft.TAG_SPRACHE == "es")
json.dump({"TAG_SPRACHE": "xx"}, open(pf, "w", encoding="utf-8"))
check("Unbekannte Sprache: bisherige bleibt", IN.waehle_aus_einstellungen(pf) == "es")
ft.TAG_SPRACHE = "de"
src = open(SKRIPT, encoding="utf-8").read()
check("Kern liest sie gleich nach den Einstellungen (vor den übrigen Modulen)",
      src.index("ft_inhalt.waehle_aus_einstellungen()") < src.index("import ft_bibliotheken")
      and "'ft_inhalt'" in src)
bat = open(os.path.join(paket, "EXE_erstellen.bat"), encoding="utf-8").read()
check("EXE-Bau nimmt den Ordner „inhalt“ mit und prüft ft_inhalt.py",
      # Schritt 296: „inhalt“ muss nicht mehr das letzte Modul der ft-Zeile sein (danach kam „beispielfotos“)
      '--add-data "%CD%\\inhalt;inhalt"' in bat and ("inhalt\\de\\bibliotheken.json" in bat or "inhalt\\%%s\\bibliotheken.json" in bat)   # Schritt 390: alle Sprachen
      and __import__("re").search(r'for %%m in \([^)]*\binhalt\b[^)]*\) do if not exist "ft_%%m\.py"', bat))

try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"ÜBERSPRUNGEN (Fenster): kein Fenster möglich ({e})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

print("6) Oberfläche: Auswahl „Sprache der Tags“ (seit Schritt 250 in der Reiterzeile)")
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
GE = gui.gui_einstellungen
check("Feld TAG_SPRACHE mit Beschriftung und Hinweis", "TAG_SPRACHE" in GE.BESCHRIFTUNG
      and GE.BESCHRIFTUNG["TAG_SPRACHE"] == SP.text("einstellungen", "felder", "TAG_SPRACHE", "text"))
check("Eigene Wahl - nie durch eine neue Programm-Vorgabe ersetzt", "TAG_SPRACHE" in GE.VORGABEN_PERSOENLICH)
w = dict(GE.STANDARD, BILD_ORDNER=tempfile.mkdtemp(), TAG_SPRACHE="xx")
check("Ungültige Tag-Sprache wird Deutsch", GE.uebernehme_einstellungen(w) == [] and ft.TAG_SPRACHE == "de")
w["TAG_SPRACHE"] = "en"
check("Gültige wird übernommen", GE.uebernehme_einstellungen(w) == [] and ft.TAG_SPRACHE == "en")
ft.TAG_SPRACHE = "de"
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(a[1] if len(a) > 1 else "")
gui.messagebox.showwarning = gui.messagebox.showinfo
alt_bib = ft.BIBLIOTHEK_ORDNER
ft.BIBLIOTHEK_ORDNER = os.path.join(tempfile.mkdtemp(), "Bibliotheken")
try:
    pfw = os.path.join(tempfile.mkdtemp(), "gui.json")
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pfw)
    check("Auswahl zeigt die Sprachen in ihrer eigenen Schreibweise, gewählt: Deutsch",
          tuple(app.tag_sprache_box.cget("values")) == ("Deutsch", "English", "Español")
          and app.tag_sprache_box.get() == "Deutsch" and app.vars["TAG_SPRACHE"].get() == "de")
    # Schritt 250: steht jetzt rechts in der Reiterzeile von „Fotos taggen“ (vorher im Unterreiter „KI & Kontext“)
    check("Steht in der Reiterzeile von „Fotos taggen“", app.tag_sprache_box.master.master is app.unter_tabs["ki"].master)
    app.tag_sprache_box.set("Español"); app.tag_sprache_gewaehlt()
    gespeichert = json.load(open(pfw, encoding="utf-8"))
    check("Wahl wirkt sofort und wird gespeichert (Kürzel)", ft.TAG_SPRACHE == "es" and gespeichert.get("TAG_SPRACHE") == "es",
          gespeichert.get("TAG_SPRACHE"))
    check("Hinweis nennt Sprache und ihren Bibliotheksordner",
          meldungen and "Español" in meldungen[-1] and os.path.join(ft.BIBLIOTHEK_ORDNER, "es") in meldungen[-1], meldungen)
    check("Bibliotheken der neuen Sprache angelegt", os.path.isfile(os.path.join(ft.BIBLIOTHEK_ORDNER, "es", "Reglas_IA.txt")))
    check("Programmsprache bleibt unverändert", SP.SPRACHE == "de" and app.vars["SPRACHE"].get() == "de")
    fenster.destroy()
finally:
    ft.BIBLIOTHEK_ORDNER = alt_bib
    ft.TAG_SPRACHE = "de"
    ft.lade_bibliotheken("")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
