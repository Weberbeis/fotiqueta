# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 124: „ALLE vorhandenen Tags ersetzen“ (auch eigene und aus digiKam/Lightroom) - Personen und Ortstags
# bleiben, feste Tags der Ordner-Angaben kommen wieder hinein, kein Kontext an die KI, nur mit Sicherung.
# Dazu Schritt 124: Einzahl/Mehrzahl in der Rückfrage „… Namen in 1 Foto schreiben“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, importlib.util, inspect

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
import ft_tags, ft_ki
import ft_einstellungen as E

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


ALT = {k: getattr(E, k) for k in ("ALLE_TAGS_ERSETZEN", "DIGIKAM_TAGSLIST_ERGAENZEN", "KI_TAGS_ERSETZEN",
                                  "VORHANDENE_TAGS_ALS_KONTEXT")}
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
meta = {"Subject": ["Karpfen", "Urlaub", "Anna Muster", "Grünau"],
        "Keywords": ["Karpfen", "Urlaub", "Anna Muster", "Grünau"],
        "TagsList": ["Tiere/Karpfen", "Urlaub", "Personen/Anna Muster", "Orte/Grünau"],
        "HierarchicalSubject": ["Tiere|Karpfen", "Urlaub", "Personen|Anna Muster", "Orte|Grünau"],
        "RegionName": ["Anna Muster"], "City": "Grünau", "Country": "Österreich"}

try:
    print("1) Standard aus: eigene Tags bleiben (wie bisher)")
    E.ALLE_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN, E.KI_TAGS_ERSETZEN = False, True, True
    check("Standardwert der Einstellung ist aus", ALT["ALLE_TAGS_ERSETZEN"] is False)
    plan = ft_tags.plane_tags(meta, ["Thunfisch", "Fluss"], kontext, "a.jpg")
    check("„Karpfen“ und „Urlaub“ bleiben", "Karpfen" in plan["subject"] and "Urlaub" in plan["subject"], plan["subject"])

    print("2) Option an, TagsList wird ergänzt")
    E.ALLE_TAGS_ERSETZEN = True
    plan = ft_tags.plane_tags(meta, ["Thunfisch", "Fluss"], kontext, "a.jpg")
    s = plan["subject"]
    check("Eigene Sach-Tags weg", "Karpfen" not in s and "Urlaub" not in s, s)
    check("Neue KI-Tags drin", "Thunfisch" in s and "Fluss" in s, s)
    check("Person bleibt", "Anna Muster" in s, s)
    check("Ortstag bleibt", "Grünau" in s, s)
    tl = plan["tagslist"] or []
    check("TagsList: „Tiere/Karpfen“ und „Urlaub“ weg", "Tiere/Karpfen" not in tl and "Urlaub" not in tl, tl)
    check("TagsList: Personen- und Orts-Zweig bleiben", "Personen/Anna Muster" in tl and "Orte/Grünau" in tl, tl)
    hs = plan["hierarchicalsubject"] or []
    check("Lightroom-Hierarchie: „Tiere|Karpfen“ weg, „Personen|…“ bleibt",
          "Tiere|Karpfen" not in hs and "Personen|Anna Muster" in hs, hs)
    check("Anzeige „ersetzt“ nennt Karpfen", "Karpfen" in plan["entfernt"], plan["entfernt"])

    print("3) Option an, TagsList wird NICHT ergänzt")
    E.DIGIKAM_TAGSLIST_ERGAENZEN = False
    plan = ft_tags.plane_tags(meta, ["Thunfisch"], kontext, "a.jpg")
    tl = plan["tagslist"]
    check("TagsList trotzdem bereinigt (sonst liest digiKam die alten)", tl is not None and "Tiere/Karpfen" not in tl
          and "Personen/Anna Muster" in tl, tl)

    print("4) Feste Tags der Ordner-Angaben kommen wieder hinein")
    plan = ft_tags.plane_tags(meta, ["Thunfisch"], kontext, "a.jpg", feste=["Urlaub"])
    check("Fester Tag „Urlaub“ bleibt", "Urlaub" in plan["subject"], plan["subject"])

    print("5) Nur Lightroom-Hierarchie (ohne TagsList)")
    m2 = {"Subject": ["Karpfen"], "HierarchicalSubject": ["Tiere|Karpfen", "Personen|Anna Muster"]}
    plan = ft_tags.plane_tags(m2, ["Thunfisch"], kontext, "a.jpg")
    check("HierarchicalSubject ohne „Tiere|Karpfen“ geschrieben", plan["hierarchicalsubject"] == ["Personen|Anna Muster"],
          plan["hierarchicalsubject"])

    print("6) Kontext an die KI und „bleibende eigene Tags“")
    E.VORHANDENE_TAGS_ALS_KONTEXT = True
    check("Kein Kontext-Hinweis mit vorhandenen Tags", ft_ki.kontext_hinweis(meta, []) == "")
    E.ALLE_TAGS_ERSETZEN = False
    check("Ohne Option: Kontext wie bisher", "Karpfen" in ft_ki.kontext_hinweis(meta, []))
    E.ALLE_TAGS_ERSETZEN = True
    bl = ft_tags.bleibende_eigene_tags(meta, {"subject": [], "tagslist": []})
    check("Bleibend nur Person und Ort", set(bl) == {"Anna Muster", "Grünau"}, bl)
finally:
    for k, v in ALT.items():
        setattr(E, k, v)

print("7) Oberfläche: Häkchen, Warnung, Sicherungspflicht, Einzahl")
# Schritt 149: Die Oberfläche ist auf Fotiqueta.py + gui_*.py verteilt - alle zusammen durchsuchen
import glob as _glob, json
quelle = "\n".join(open(f, encoding="utf-8").read() for f in
                   [os.path.join(paket, "Fotiqueta.py")] + sorted(_glob.glob(os.path.join(paket, "gui_*.py"))))
check("Häkchen unter „Metadaten“ im eigenen Rahmen (Schritt 152)",
      '_se_text("gruppen", "alle_tags"), 1, "voll")' in quelle and 'self.feld(g, "ALLE_TAGS_ERSETZEN", 0, werte)' in quelle)
check("Start ohne Sicherung unmöglich (seit 27.11.2026: Sicherung immer an, nicht abschaltbar)",
      "ft.SICHERUNG_ERSTELLEN = True" in quelle and '"SICHERUNG_ERSTELLEN", "bool"' not in quelle
      and "START_OHNE_SICHERUNG if" not in quelle)
# Schritt 215: Einzahl/Mehrzahl über die Sprachdatei (gesichter.json „anzahl_fotos“)
check("Einzahl „Foto“ in der Schreib-Rückfrage", 'fotos=_gf_text("anzahl_fotos", anzahl=len(fotos))' in quelle
      and json.load(open(os.path.join(paket, "sprachen", "de", "gesichter.json"), encoding="utf-8"))
      ["anzahl_fotos"]["eins"] == "{anzahl} Foto")
try:
    import tkinter  # noqa: F401
    import Fotiqueta as gui
    E.ALLE_TAGS_ERSETZEN = True
    check("Start-Rückfrage warnt", "ALLE vorhandenen Tags" in gui.alle_tags_hinweis_start())
    E.ALLE_TAGS_ERSETZEN = False
    check("Ohne Option keine Warnung", gui.alle_tags_hinweis_start() == "")
    check("Feld in FELDER", any(f[0] == "ALLE_TAGS_ERSETZEN" for f in gui.FELDER))

    print("8) Schritt 125: Anleitung in Teilen (Ordner „Anleitung“, Einstieg 00_Uebersicht.pdf)")
    import tempfile
    tmp = tempfile.mkdtemp()
    prog = os.path.join(tmp, "Programm", "dist"); os.makedirs(prog)
    alt_ordner = gui.programm_ordner
    gui.programm_ordner = lambda: prog
    try:
        alt_pdf = os.path.join(prog, f"Anleitung_Fotiqueta_V{ft.VERSION}.pdf"); open(alt_pdf, "wb").write(b"%PDF")
        check("Ohne Ordner: alte Einzel-Anleitung als Ersatz", gui.finde_dokument("Anleitung_Fotiqueta") == alt_pdf)
        oben = os.path.join(tmp, "Programm", "Anleitung"); os.makedirs(oben)
        open(os.path.join(oben, "00_Uebersicht.pdf"), "wb").write(b"%PDF")
        check("Ordner eine Ebene über der EXE (dist) hat Vorrang",
              gui.finde_dokument("Anleitung_Fotiqueta") == os.path.join(oben, "00_Uebersicht.pdf"))
        neben = os.path.join(prog, "Anleitung"); os.makedirs(neben)
        open(os.path.join(neben, "00_Uebersicht.pdf"), "wb").write(b"%PDF")
        check("Ordner neben der EXE zuerst", gui.finde_dokument("Anleitung_Fotiqueta")
              == os.path.join(neben, "00_Uebersicht.pdf"))
        check("GitHub-Ersatz: Anleitung/00_Uebersicht.md",
              gui.dokument_adresse("Anleitung_Fotiqueta").endswith("/blob/main/Anleitung/de/00_Uebersicht.md"))
    finally:
        gui.programm_ordner = alt_ordner
    teile = os.path.join(paket, "Anleitung", "de")          # Schritt 252: deutsche Teile in „Anleitung\de“
    if os.path.isdir(teile):
        mds = sorted(f for f in os.listdir(teile) if f.endswith(".md") and f != "Release_Notes.md")   # Schritt 462
        # Schritt 168: eigener Teil 06 Tag-Editor, die Teile danach eine Nummer weiter
        # Doku-Runde 201: dazu die Einleitung als eigenes Dokument 00_Einleitung (neben 00_Uebersicht)
        # Schritt 280: neuer Teil 16 „Für Experten“ (EXE selbst bauen, Modelle, Tests); Schritt 376: Teil 17 „Alben“
        check("Teile 00-18 als Markdown (00 = Übersicht + Einleitung), 06 = Tag-Editor, 16 = Für Experten, 17 = Alben, 18 = Inhaltsverzeichnis",
              sorted({m[:2] for m in mds}) == [f"{i:02d}" for i in range(19)] and len(mds) == 20
              and "16_Fuer_Experten.md" in mds and "17_Alben.md" in mds and "18_Inhaltsverzeichnis.md" in mds
              and "06_Tag_Editor.md" in mds and "00_Einleitung.md" in mds, mds)
        import re as _re
        kaputt = [(m, z) for m in mds for z in _re.findall(r"\]\(([\w.-]+\.md)\)",
                  open(os.path.join(teile, m), encoding="utf-8-sig").read()) if z not in mds]
        check("Alle Links zwischen den Teilen zeigen auf vorhandene Teile", not kaputt, kaputt)
        check("Keine alten Kapitelnummern mehr („Kapitel 4.3“)", not any(_re.search(r"Kapitel \d", open(
            os.path.join(teile, m), encoding="utf-8-sig").read()) for m in mds))
except ImportError as e:
    print("  (GUI nicht ladbar:", e, ")")
finally:
    E.ALLE_TAGS_ERSETZEN = ALT["ALLE_TAGS_ERSETZEN"]

print("9) Schritt 127: Modellliste nur Bildmodelle, Auffrischen beim Aufklappen")
class _M:
    def __init__(self, i): self.id = i
class _Client:
    def with_options(self, **k): _Client.opt = k; return self
    @property
    def models(self): return self
    def list(self): return types.SimpleNamespace(data=[_M(i) for i in ("bild-a", "text-b", "neu-c", "x-embed-1")])
_alt_c, _alt_t = ft_ki.erstelle_client, ft_ki.modell_typen
try:
    ft_ki.erstelle_client = lambda: _Client()
    ft_ki.modell_typen = lambda url=None: {"bild-a": "vlm", "text-b": "llm", "x-embed-1": "embeddings"}
    check("Reine Text-Modelle (llm) und Embeddings fallen weg, unbekannter Typ bleibt",
          ft_ki.modell_liste() == ["bild-a", "neu-c"], ft_ki.modell_liste())
    ft_ki.modell_typen = lambda url=None: {}
    check("Ohne Typ-Schnittstelle: wie bisher (nur Embeddings weg)",
          ft_ki.modell_liste() == ["bild-a", "text-b", "neu-c"])
    ft_ki.modell_liste(timeout=3, versuche=0)
    check("Kurze Wartezeit beim Aufklappen möglich", _Client.opt == {"timeout": 3, "max_retries": 0}, _Client.opt)
finally:
    ft_ki.erstelle_client, ft_ki.modell_typen = _alt_c, _alt_t
_alt_url = E.LM_STUDIO_URL
E.LM_STUDIO_URL = "http://127.0.0.1:9/v1"                   # niemand hört dort - darf nicht hängen oder werfen
check("Typ-Abfrage ohne Server: leer statt Fehler", ft_ki.modell_typen() == {})
E.LM_STUDIO_URL = _alt_url
check("Modellauswahl frischt beim Aufklappen auf (postcommand)", "postcommand=self.modelle_auffrischen" in quelle)

print("10) Schritt 128: Knopf „Gesichter“ fragt vor der Suche")
try:
    _f = gui.gesichter_suche_frage(1234, 3000)
    check("Frage nennt Anzahl mit Tausenderpunkt und Dauer", "1.234 von 3.000 Fotos" in _f and "ca. 6 min" in _f, _f)
    _k, _t, _ja, _nein = gui.gui_texte.suche_frage_teile("gesichter", _f)          # Schritt 285: beschriftete Knöpfe
    check("Frage mit beschrifteten Knöpfen statt Ja/Nein/Abbrechen", _ja == "Jetzt suchen" and _nein == "Sofort öffnen"
          and "Ja = " not in _f and _k.endswith("?"), (_k, _ja, _nein))
    check("Einzahl und kurze Dauer", "1 von 1 Foto im Bilderordner ist" in gui.gesichter_suche_frage(1, 1)
          and "unter 1 min" in gui.gesichter_suche_frage(1, 1), gui.gesichter_suche_frage(1, 1))
    import re as _re      # Schritt 149: Namen anderer Module stehen jetzt als gui_modul.NAME
    check("Knopf fragt statt still zu suchen",
          _re.search(r"suche_frage_teile\(\"gesichter\", (gui_\w+\.)?gesichter_suche_frage\(", quelle) is not None
          and "dreifach_frage(" in quelle)
except NameError:
    print("  (GUI nicht geladen)")

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
