# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 330 (Nutzer 13.12.2026, Lauf mit 18 übersprungenen Fotos): zu wenige KI-Tags - einmal nachfragen; bringt das
# nichts, Beschreibung und Tags trotzdem schreiben (Problemfoto) - nur ohne frühere KI-Tags.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, tempfile, contextlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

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
BP = sys.modules["ft_bildpruefung"]
PF = sys.modules["ft_problemfotos"]
KI = sys.modules["ft_ki"]
ft.GPS_ZU_ORT_AUFLOESEN = False
ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.EXIFTOOL_MARKER_UEBERSPRINGEN = False
ft.PROBLEMBILDER_UEBERSPRINGEN = ft.UNSCHAERFE_HINWEIS = False
ft.SICHERUNG_ERSTELLEN = False
ft.KI_MIN_TAGS = 3
ft.RECHTSCHREIBPRUEFUNG = False


def lauf(antworten, meta=None, protokoll=None):
    """Ein Foto durch verarbeite_bild - antworten: Liste der KI-Antworten (je Aufruf eine)."""
    tmp = tempfile.mkdtemp()
    ft.BILD_ORDNER = tmp
    aufrufe, geschrieben = [], []

    def ki(pfad, modell, prompt, vok):
        aufrufe.append(prompt)
        return antworten[min(len(aufrufe), len(antworten)) - 1]
    ft.analysiere_bild = ki
    ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **k: geschrieben.append((b, plan))
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": protokoll or {},
          "protokoll_pfad": os.path.join(tmp, ft.KI_PROTOKOLL_DATEI), "alt_csv": {}}
    with contextlib.redirect_stdout(io.StringIO()):
        z = ft.verarbeite_bild(os.path.join(tmp, "a.jpg"), meta or {"SourceFile": os.path.join(tmp, "a.jpg")},
                               "m", "ANFRAGE", kx, 1, 1)
    return z, aufrufe, geschrieben


print("1) Nachfrage bringt genug Tags")
z, auf, ges = lauf([("Zwei Personen auf einer Bank.", ["Bank", "Steinwand"]),
                    ("anders", ["Bank", "Park", "Personen", "Sonne"])])
check("zweimal gefragt, zweite Anfrage mit der Bitte um mehr Tags", len(auf) == 2 and auf[1].startswith("ANFRAGE")
      and KI.wenige_nachfrage_prompt("") in auf[1] and auf[1] != auf[0], auf)
check("Tags zusammengeführt, erste Beschreibung bleibt", z["Status"] == "Aktualisiert"
      and z["KI_Antwort_Tags"].startswith("Bank, Steinwand, Park") and ges and ges[0][0] == "Zwei Personen auf einer Bank.",
      (z["Status"], z["KI_Antwort_Tags"]))
check("Hinweis „Nachgefragt“, kein Problemfoto", KI.WENIGE_HINWEIS_OK in z["Hinweis"] and BP.grund_zum_ansehen(z) is None,
      z["Hinweis"])

print("2) Nachfrage ohne Ergebnis: trotzdem schreiben, Problemfoto")
z, auf, ges = lauf([("Eine Person in einer Höhle.", ["Höhlen", "Gruppe"])])
check("geschrieben mit Beschreibung", z["Status"] == "Aktualisiert" and ges and ges[0][0] == "Eine Person in einer Höhle.",
      z["Status"])
check("Hinweis mit Anzahl", "zu wenige KI-Tags geschrieben (2, mindestens 3)" in z["Hinweis"]
      and KI.WENIGE_HINWEIS_BLEIBT in z["Hinweis"], z["Hinweis"])
g = BP.grund_zum_ansehen(z)
check("Problemfoto in der Gruppe „Zu wenige KI-Tags“", g == BP.WENIGE_TEXT and PF.gruppe_von(g) == "wenig", g)
check("Grund in der Programmsprache", BP.grund_anzeige(g) != g and BP.grund_anzeige(g), BP.grund_anzeige(g))

print("3) Mit früheren KI-Tags: wie bisher übersprungen")
z, auf, ges = lauf([("x", ["Bank", "Steinwand"])], protokoll={"a.jpg": {"subject": ["Hund"], "tagslist": [],
                                                                         "status": "done"}})
check("übersprungen, nichts geschrieben (frühere KI-Tags bleiben)",
      z["Status"].startswith("Übersprungen (zu wenige KI-Tags: 2") and not ges, (z["Status"], ges))

print("4) Grenzfälle")
z, auf, ges = lauf([("x", [])])
check("keine Tags: Fehler KI, keine Nachfrage", z["Status"].startswith("Fehler KI") and len(auf) == 1)
ft.KI_MIN_TAGS = 0
z, auf, ges = lauf([("x", ["Bank"])])
check("Mindestzahl 0: keine Nachfrage, geschrieben", len(auf) == 1 and z["Status"] == "Aktualisiert")
ft.KI_MIN_TAGS = 3
ft.WENIGE_TAGS_NACHFRAGE = False
z, auf, ges = lauf([("x", ["Bank", "See"])])
check("Nachfrage abgeschaltet: einmal gefragt", len(auf) == 1 and z["Status"] == "Aktualisiert")
ft.WENIGE_TAGS_NACHFRAGE = True
ft.WENIGE_TAGS_SCHREIBEN = False
z, auf, ges = lauf([("x", ["Bank", "See"])])
check("Schreiben abgeschaltet: übersprungen wie früher", z["Status"].startswith("Übersprungen") and not ges)
ft.WENIGE_TAGS_SCHREIBEN = True

print("5) Mehrere Anlässe aus dem Ordnernamen zählen nicht als KI-Tags (Schritt 412)")
_alt = KI.anlass_aus_ordner
RS = sys.modules["ft_rechtschreibung"]
_alt_rs = RS.pruefe_tags
try:
    KI.anlass_aus_ordner = lambda tags, pfad: (["Firmung", "Messe"] + tags, "Firmung, Messe")
    RS.pruefe_tags = lambda tags, *a, **k: ([t for t in tags if t in ("Firmung", "Messe")], "")     # alle KI-Tags fallen weg
    z, auf, ges = lauf([("x", ["Aaa", "Bbb", "Ccc"])])
    check("nur die beiden Anlässe übrig: 0 KI-Tags, nichts geschrieben",
          z["Status"].startswith("Übersprungen (zu wenige KI-Tags: 0") and not ges, (z["Status"], ges))
    RS.pruefe_tags = lambda tags, *a, **k: (tags, "")
    z, auf, ges = lauf([("x", ["Bank", "See", "Kirche"])])
    check("genug echte KI-Tags: geschrieben", z["Status"] == "Aktualisiert" and ges, z["Status"])
finally:
    KI.anlass_aus_ordner, RS.pruefe_tags = _alt, _alt_rs

print("6) CSV-Bericht und Vergleichsübersicht nicht schreibbar (Schritt 412)")
Z = sys.modules["ft_zahlen"]
tmp = tempfile.mkdtemp()
zeile = [{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Vergleich", "KI_Antwort_Tags": "Bank"}]
_ersetze, _replace = Z.ersetze_sicher, os.replace


def voll(*a, **k):
    raise OSError(28, "Datenträger voll")


aus = io.StringIO()
try:
    Z.ersetze_sicher = voll
    with contextlib.redirect_stdout(aus):
        erg = ft.speichere_csv_bericht(zeile, tmp)
finally:
    Z.ersetze_sicher = _ersetze
check("Bericht: Hinweis statt Abbruch, keine Reste im Ordner", erg is None and "CSV-Bericht konnte nicht" in aus.getvalue()
      and os.listdir(tmp) == [], (erg, aus.getvalue(), os.listdir(tmp)))
with contextlib.redirect_stdout(io.StringIO()):
    erg = ft.speichere_csv_bericht(zeile, os.path.join(tmp, "weg"))
check("Bericht: Ordner nicht erreichbar - kein Abbruch", erg is None)
try:
    os.replace = voll
    with contextlib.redirect_stdout(io.StringIO()):
        ft.aktualisiere_vergleich(zeile, tmp, "m")
    erg = "kein Fehler"
except OSError:
    erg = "gemeldet"
finally:
    os.replace = _replace
check("Vergleichsübersicht: Fehler gemeldet, keine .tmp zurückgelassen", erg == "gemeldet" and os.listdir(tmp) == [],
      (erg, os.listdir(tmp)))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
