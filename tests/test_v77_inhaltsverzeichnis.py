# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 333 (Nutzer 13.12.2026): Inhaltsverzeichnis - „was steht jetzt in den Fotos“, eine Datei je Ordner
# (Fotiqueta_Inhaltsverzeichnis.html, wird ersetzt), getrennt von der Lauf-Übersicht („was hat der Lauf gemacht“).
# Am Ende jedes Laufs (alle Modi, liest die Fotos frisch) und im Tag-Editor (Knopf „Inhaltsverzeichnis …“).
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
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec)
sys.modules["Fotiqueta_kern"] = ft
spec.loader.exec_module(ft)
sys.path.insert(0, paket)
V = sys.modules["ft_verzeichnis"]
TE = sys.modules["ft_tageditor"]
E = sys.modules["ft_einstellungen"]
S = sys.modules["ft_sprache"]
S.SPRACHE = "de"
tmp = tempfile.mkdtemp()


def quelltext(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


ordner = os.path.join(tmp, "Fotos")
os.makedirs(os.path.join(ordner, "Urlaub 2026"))
tier = "/".join(sys.modules["ft_tags"].tiere_zweig_teile()) or "haustiere"
metas = [
    {"SourceFile": os.path.join(ordner, "a.jpg"),
     "Subject": ["Hund", "See", "Musterdorf", "Anna", "Luna", "Venezuela 2019", "Venezuela"],
     "TagsList": ["Hund", "See", "Orte/Musterdorf", "People/Anna", tier.title() + "/Luna",
                  "Album/Venezuela/Venezuela 2019"],
     "RegionName": ["Anna"], "Description": "Ein Hund am See.", "City": "Musterdorf", "Country": "Österreich"},
    {"SourceFile": os.path.join(ordner, "Urlaub 2026", "b c.jpg"),
     "Subject": ["<script>alert(1)</script>", "Thunfisch"], "Description": "<img src=x onerror=alert(1)>"},
    {"SourceFile": os.path.join(ordner, "leer.jpg")},
]
infos = {os.path.normpath(m["SourceFile"]): TE.editor_info(m) for m in metas}

print("1) Einträge: Inhalt getrennt von Personen, Haustieren, Alben und Ort")
d = V.verzeichnis_daten(infos, ordner, zeit="2026-12-13 08:30:00")
a = next(f for f in d["fotos"] if f["datei"] == "a.jpg")
check("Inhalt ohne Person, Tier, Album, Ortsnamen", a["inhalt"] == ["Hund", "See"], a["inhalt"])
check("Personen", a["personen"] == ["Anna"], a["personen"])
check("Haustiere", a["haustiere"] == ["Luna"], a["haustiere"])
check("Album (Unteralbum als ein Schlüssel)", len(a["alben"]) == 1 and "Venezuela 2019" in a["alben"][0], a["alben"])
check("Ort als Zeile", a["ort"] == "Musterdorf, Österreich", a["ort"])
check("Beschreibung", a["beschreibung"] == "Ein Hund am See.")
b = next(f for f in d["fotos"] if f["datei"] == "b c.jpg")
check("Unterordner relativ", b["ordner"] == "Urlaub 2026" and b["rel"] == os.path.join("Urlaub 2026", "b c.jpg"), b)

print("2) Zusammenfassung")
zf = {k: w for k, _, w in V.verzeichnis_zusammenfassung(d)}
check("3 Fotos, 2 mit Tags, 1 ohne", (zf["fotos"], zf["mit_tags"], zf["ohne_tags"]) == ("3", "2", "1"), zf)
check("ohne Beschreibung: 1", zf["ohne_beschreibung"] == "1", zf)
check("Personen/Haustiere/Alben/Orte gezählt", all(zf.get(k) for k in ("personen", "haustiere", "alben", "orte")), zf)
check("Fotos ohne Tags = leer.jpg", [f["datei"] for f in d["ohne_tags"]] == ["leer.jpg"])
check("Album mit ganzem Weg angezeigt", any(x[0] == "Venezuela › Venezuela 2019" for x in d["alben"]), d["alben"])
# Schritt 375 (externe Prüfung M5): Oberalbum zählt das Foto im Unteralbum mit (wie das Fenster „Alben“)
check("Schritt 375: Oberalbum „Venezuela“ mit dem Foto aus dem Unteralbum",
      any(x[0] == "Venezuela" and x[1] >= 1 for x in d["alben"]), d["alben"])
leer = V.verzeichnis_daten({}, ordner)
check("leerer Ordner geht", [k for k, _, _ in V.verzeichnis_zusammenfassung(leer)][:3] == ["fotos", "mit_tags", "ohne_tags"])

print("3) HTML: maskiert, ohne Skript, relative Links, alle Abschnitte")
h = V.verzeichnis_html(d)
check("kein Skript aus Tags/Beschreibung", "<script>" not in h and "<img src=x" not in h)
check("maskiert sichtbar", "&lt;script&gt;" in h)
check("Content-Security-Policy", "default-src 'none'" in h)
check("relativer Link mit %20", 'href="Urlaub%202026/b%20c.jpg"' in h, re.findall(r'href="[^"]*b%20c[^"]*"', h))
check("Abschnitte: Zusammenfassung, Alben, ohne Tags, je Ordner",
      all(t in h for t in ("Zusammenfassung", "Fotos je Album", "Fotos ohne Tags (1)", "Fotos je Ordner")))
check("Zeilen Personen/Haustiere/Alben/Ort", all(t in h for t in ("Personen:</b> Anna", "Haustiere:</b> Luna",
                                                                  "Alben:</b> Venezuela › Venezuela 2019",
                                                                  "Ort:</b> Musterdorf, Österreich")))
check("Titel mit Ordnername", "Inhaltsverzeichnis – Fotos" in h)
check("ohne Vorschau keine Bilder", "data:image" not in h)
check("kein Vorher/Nachher (das ist die Lauf-Übersicht)", "Vorher" not in h and "Nachher" not in h)

print("4) Schreiben: eine Datei je Ordner, ersetzt")
p1 = V.verzeichnis_schreiben(d)
check("Name fest im Ordner", p1 == os.path.join(os.path.abspath(ordner), "Fotiqueta_Inhaltsverzeichnis.html"), p1)
d2 = V.verzeichnis_daten({k: v for k, v in infos.items() if not k.endswith("leer.jpg")}, ordner)
p2 = V.verzeichnis_schreiben(d2)
with open(p2, encoding="utf-8") as f:
    inhalt = f.read()
check("zweites Erstellen ersetzt (gleicher Pfad, neuer Inhalt)", p1 == p2 and "Fotos ohne Tags (0)" in inhalt)
check("keine .tmp übrig", not os.path.exists(p2 + ".tmp"))

print("5) Am Laufende (Kern): liest die Fotos frisch, Fehler stören den Lauf nicht")
gelesen = []
alt = TE.editor_lies_dateien


def lies(pfade, abbruch=None, **k):
    gelesen.append(list(pfade))
    return infos


TE.editor_lies_dateien = lies
try:
    p = V.verzeichnis_nach_lauf(sorted(infos), ordner, abbruch=lambda: False)
    check("geschrieben und alle Fotos gelesen", p and os.path.exists(p) and gelesen and len(gelesen[0]) == 3, gelesen)
    check("nach Abbruch keins", V.verzeichnis_nach_lauf(sorted(infos), ordner, abbruch=lambda: True) is None)
    check("ohne Fotos keins", V.verzeichnis_nach_lauf([], ordner) is None)
    vorher = open(p, encoding="utf-8").read()
    TE.editor_lies_dateien = lambda pfade, abbruch=None, **k: {}
    check("nichts gelesen -> vorhandenes nicht leer überschrieben",
          V.verzeichnis_nach_lauf(sorted(infos), ordner) is None and open(p, encoding="utf-8").read() == vorher)

    def kaputt(*a, **k):
        raise RuntimeError("ExifTool fehlt")
    TE.editor_lies_dateien = kaputt
    check("Lesefehler -> None, keine Ausnahme", V.verzeichnis_nach_lauf(sorted(infos), ordner) is None)
finally:
    TE.editor_lies_dateien = alt
kern = quelltext("Fotiqueta_kern.py")
check("Kern ruft es in allen Modi auf (nicht an NUR_ANALYSIEREN/Vergleich gebunden)",
      "if zeilen and E.INHALTSVERZEICHNIS_ERSTELLEN and not E.ABBRUCH_ANGEFORDERT:" in kern
      and "ft_verzeichnis.verzeichnis_nach_lauf(sorted(alle_meta)" in kern)
check("Einstellung INHALTSVERZEICHNIS_ERSTELLEN, Standard an", getattr(E, "INHALTSVERZEICHNIS_ERSTELLEN", None) is True)

print("6) Oberfläche (Quelltext)")
check("Ablauf: eine Zeile „Am Ende speichern: Lauf-Übersicht, Inhaltsverzeichnis“",
      'self.kurzfeld(hz, "INHALTSVERZEICHNIS_ERSTELLEN"' in quelltext("gui_seite_einstellungen.py")
      and '("INHALTSVERZEICHNIS_ERSTELLEN", "bool", "Fotos taggen")' in quelltext("gui_einstellungen.py"))
check("Start-Rückfrage nennt es", '_feld_text("INHALTSVERZEICHNIS_ERSTELLEN")' in quelltext("gui_texte.py"))
gt = quelltext("gui_tageditor.py")
check("Tag-Editor: Knopf im Kopf, ohne neues Lesen", 'self.verzeichnis_erstellen' in gt
      and "ft_verzeichnis.verzeichnis_daten(self.fotos, self.ordner)" in gt)
check("Analyse-Modus graut nur die Lauf-Übersicht aus, nicht das Inhaltsverzeichnis",
      "INHALTSVERZEICHNIS_ERSTELLEN" not in quelltext("gui_seite_taggen.py"))
check("EXE-Prüfung kennt das Modul", " verzeichnis " in quelltext("EXE_erstellen.bat"))

print("7) Texte in de/en/es")
for sprache, wort in (("en", "Table of contents"), ("es", "Índice de contenido")):
    S.SPRACHE = sprache
    h = V.verzeichnis_html(d)
    check(f"{sprache}: Titel übersetzt", wort in h and "Inhaltsverzeichnis –" not in h)
    check(f"{sprache}: Tag-Editor-Knopf", S.text("tageditor", "verzeichnis", "text").startswith(wort))
S.SPRACHE = "de"

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
