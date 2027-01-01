# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 333 (Nutzer 13.12.2026): Inhaltsverzeichnis - „was steht jetzt in den Fotos“, eine Datei je Ordner
# (_Fotiqueta_Inhaltsverzeichnis.html, wird ersetzt), getrennt von der Lauf-Übersicht („was hat der Lauf gemacht“).
# Seit Schritt 560 nur noch im Tag-Editor (Knopf „Inhaltsverzeichnis …“), mit Vorschaubildern je Ordner eine Datei + Startseite.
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
check("Name fest im Ordner", p1 == os.path.join(os.path.abspath(ordner), "_Fotiqueta_Inhaltsverzeichnis.html"), p1)
d2 = V.verzeichnis_daten({k: v for k, v in infos.items() if not k.endswith("leer.jpg")}, ordner)
p2 = V.verzeichnis_schreiben(d2)
with open(p2, encoding="utf-8") as f:
    inhalt = f.read()
check("zweites Erstellen ersetzt (gleicher Pfad, neuer Inhalt)", p1 == p2 and "Fotos ohne Tags (0)" in inhalt)
check("keine .tmp übrig", not os.path.exists(p2 + ".tmp"))

print("5) Schritt 560: mit Vorschaubildern je Ordner eine Datei, dazu die Startseite")
from PIL import Image
bild_ordner = os.path.join(tmp, "Archiv")
namen = ["oben.jpg", os.path.join("Urlaub 2026", "u1.jpg"), os.path.join("Urlaub 2026", "u2.jpg"),
         os.path.join("Daniel", "2019", "d ü.jpg")]
for n in namen:
    os.makedirs(os.path.dirname(os.path.join(bild_ordner, n)), exist_ok=True)
    Image.new("RGB", (60, 40), "red").save(os.path.join(bild_ordner, n))
viele = {os.path.join(bild_ordner, n): TE.editor_info({"SourceFile": os.path.join(bild_ordner, n),
                                                       "Subject": [] if "u2" in n else ["Tag" + str(i)]})
         for i, n in enumerate(namen)}
gruppen = V.verzeichnis_ordner(viele, bild_ordner)
check("Ordner mit Fotos: hier, Urlaub 2026, Daniel/2019 (nicht der leere Zwischenordner)",
      set(gruppen) == {".", "Urlaub 2026", os.path.join("Daniel", "2019")}, gruppen)
schritte = []
erg = V.verzeichnisse_schreiben(viele, bild_ordner, fortschritt=lambda nr, g: schritte.append((nr, g)))
name = "_Fotiqueta_Inhaltsverzeichnis.html"


def lies_html(*teile):
    with open(os.path.join(bild_ordner, *teile, name), encoding="utf-8") as f:
        return f.read()


start, urlaub, daniel = lies_html(), lies_html("Urlaub 2026"), lies_html("Daniel", "2019")
check("3 Dateien, Startseite im gewählten Ordner", erg["anzahl"] == 3 and erg["pfad"] == os.path.join(bild_ordner, name)
      and not erg["fehler"] and erg["bytes"] > 0, erg)
check("kein Verzeichnis im Zwischenordner ohne Fotos", not os.path.exists(os.path.join(bild_ordner, "Daniel", name)))
check("Unterordner: nur die eigenen Fotos, mit Bildern", urlaub.count("data:image") == 2 and "u1.jpg" in urlaub and "d ü.jpg" not in urlaub)
check("Unterordner: Link zurück zur Startseite, passend zur Tiefe", f'href="../{name}"' in urlaub and f'href="../../{name}"' in daniel)
check("Startseite: Links zu den Unterordnern", f'href="Urlaub%202026/{name}"' in start and f'href="Daniel/2019/{name}"' in start)
check("Startseite: Unterordner stehen oben, vor der Zusammenfassung", 0 < start.index("Unterordner") < start.index("Zusammenfassung"))
check("Startseite: nur die Bilder der eigenen Fotos", start.count("data:image") == 1 and "oben.jpg" in start)
check("Startseite: Zusammenfassung über alle 4 Fotos", "<td><b>4</b></td>" in start and "Fotos ohne Tags (1)" in start)
check("Fortschritt über alle Fotos, zuletzt 4 von 4 oder darüber hinaus nie", schritte and max(n for n, _ in schritte) == 4
      and all(g == 4 for _, g in schritte), schritte)
vor = {n: os.path.getmtime(os.path.join(bild_ordner, n)) for n in namen}
echt = V.verzeichnis_schreiben


def gesperrt(daten, **k):
    if daten["wurzel"].endswith("Urlaub 2026"):
        raise PermissionError("gesperrt")
    return echt(daten, **k)


V.verzeichnis_schreiben = gesperrt
try:
    erg = V.verzeichnisse_schreiben(viele, bild_ordner, mit_vorschau=False)          # andere Art: alle neu (Schritt 561)
finally:
    V.verzeichnis_schreiben = echt
start = lies_html()
check("gesperrter Ordner hält die übrigen nicht auf, wird gemeldet und nicht verlinkt", erg["anzahl"] == 2
      and [o for o, _ in erg["fehler"]] == ["Urlaub 2026"] and f'href="Urlaub%202026/{name}"' not in start and "Urlaub 2026" in start, erg)
os.remove(os.path.join(bild_ordner, name))
check("Abbruch: keine Startseite, keine .tmp", V.verzeichnisse_schreiben(viele, bild_ordner, abbruch=lambda: True) is None
      and not os.path.exists(os.path.join(bild_ordner, name))
      and not [f for _, _, fs in os.walk(bild_ordner) for f in fs if f.endswith(".tmp")])
nur_unten = {p: i for p, i in viele.items() if "oben" not in p}
V.verzeichnisse_schreiben(nur_unten, bild_ordner)
check("ohne eigene Fotos: Startseite nur mit Liste, vollständiges HTML", "data:image" not in lies_html()
      and lies_html().rstrip().endswith("</html>") and lies_html().count("<div") == lies_html().count("</div>"))
check("Startseite mit eigenen Fotos: div ausgeglichen", start.count("<div") == start.count("</div>"))
check("Fotos unverändert", vor == {n: os.path.getmtime(os.path.join(bild_ordner, n)) for n in namen})

print("6) Oberfläche: Tag-Editor (Seite „Inhaltsverzeichnis“: test_v149)")
check("Schritt 560: der Lauf schreibt keines mehr, keine Einstellung dafür",
      "verzeichnis_nach_lauf" not in quelltext("Fotiqueta_kern.py") + quelltext("ft_verzeichnis.py")
      and not hasattr(E, "INHALTSVERZEICHNIS_ERSTELLEN")
      and not any("INHALTSVERZEICHNIS_ERSTELLEN" in quelltext(d) for d in os.listdir(paket) if d.endswith(".py") and "Tests_komplett" not in d))
gt = quelltext("gui_tageditor.py")
check("Tag-Editor: Knopf im Kopf, ohne neues Lesen", 'self.verzeichnis_erstellen' in gt
      and "fotos, wurzel = dict(self.fotos), self.ordner" in gt)
check("mit Vorschaubildern und mehreren Ordnern: je Ordner", "if mit and viele:" in gt and "ft_verzeichnis.verzeichnisse_schreiben(" in gt)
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
