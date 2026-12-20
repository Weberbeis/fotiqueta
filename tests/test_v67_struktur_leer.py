# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 263 (Nutzer 05.12.2026, „Ich dachte meine Fotos hätten ein Aufnahmedatum?“): Meldung bei leerem Struktur-Plan
# nennt den Grund - Fotos nur in Unterordnern (bleiben immer unverändert) bzw. lose Dateien, die sich nicht einsortieren
# lassen (kein Aufnahmedatum / Videos „nicht anfassen“).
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
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import dateinamen_bereinigen as db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def leer(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    open(pfad, "wb").close()


print("1) db.einsortier_stand")
with tempfile.TemporaryDirectory() as t:
    check("leerer Ordner: nichts", db.einsortier_stand(t) == {"lose": 0, "unterordner": 0, "datumsordner": 0, "ordner": ""},
          db.einsortier_stand(t))
    for d in ("11\\a.jpg", "11\\b.HEIC", "11\\tief\\c.mp4", "12\\d.jpg", "12\\notiz.txt", "Musterdorf\\e.png",
              "$RECYCLE.BIN\\x.jpg", "_Tagging_Auswertung_2026-12-05_12-46-10.csv"):
        leer(os.path.join(t, d))
    s = db.einsortier_stand(t)
    check("nur Unterordner: 0 lose, 5 Fotos/Videos darunter (ohne txt/csv/Papierkorb)",
          s["lose"] == 0 and s["unterordner"] == 5, s)
    check("Unterordner nach Namen, nur oberste Ebene", s["ordner"] == "11, 12, Musterdorf", s)
    leer(os.path.join(t, "lose.jpg"))
    leer(os.path.join(t, "lose (# Name clash 2026-12-05 abc #).jpg"))
    s = db.einsortier_stand(t)
    check("loses Foto gezählt, Konfliktkopie nicht", s["lose"] == 1 and s["unterordner"] == 5, s)
    for i in range(7):
        leer(os.path.join(t, f"Ordner{i}", "f.jpg"))
    s = db.einsortier_stand(t)
    check("mehr als 5 Unterordner: gekürzt mit „…“", s["ordner"].endswith(" …") and s["ordner"].count(",") == 4, s)

print("2) Meldung in der Oberfläche")
import gui_seite_bereinigen as sb
alt = db.einsortier_stand
try:
    db.einsortier_stand = lambda o: {"lose": 0, "unterordner": 143, "ordner": "11, 12"}
    text = sb.SeiteBereinigen._nichts_einzusortieren_text("X")
    check("nur Unterordner: keine losen + Grund + Tipp", "keine Fotos oder Videos" in text and "143 Fotos/Videos" in text
          and "(11, 12)" in text and "Ordner als Bilderordner" in text and "Aufnahmedatum" not in text, text)
    db.einsortier_stand = lambda o: {"lose": 1, "unterordner": 0, "ordner": ""}
    text = sb.SeiteBereinigen._nichts_einzusortieren_text("X")
    check("1 loses Foto ohne Datum: Einzahl, Grund, kein Unterordner-Satz",
          "liegt 1 Foto/Video" in text and "Aufnahmedatum" in text and "eigenem Namen" not in text, text)
    db.einsortier_stand = lambda o: {"lose": 1234, "unterordner": 1, "ordner": "Musterdorf"}
    text = sb.SeiteBereinigen._nichts_einzusortieren_text("X")
    check("beides: Mehrzahl mit Tausenderpunkt + Einzahl Unterordner",
          "1.234 Fotos/Videos" in text and "Das 1 Foto/Video in einem Ordner mit eigenem Namen (Musterdorf)" in text, text)
    db.einsortier_stand = lambda o: {"lose": 0, "unterordner": 0, "ordner": ""}
    text = sb.SeiteBereinigen._nichts_einzusortieren_text("X")
    check("ganz leer: nur der kurze Satz", text == "Nichts einzusortieren – direkt im Bilderordner liegen keine Fotos "
          "oder Videos.", text)

    def kaputt(o):
        raise OSError("weg")
    db.einsortier_stand = kaputt
    check("Fehler beim Zählen: kurzer Satz statt Absturz",
          sb.SeiteBereinigen._nichts_einzusortieren_text("X").startswith("Nichts einzusortieren"))
finally:
    db.einsortier_stand = alt

quelle = open(sb.__file__, encoding="utf-8").read()
# Schritt 468: Assistent - die Tafel „Ordnerstruktur bauen“ hat den Plan-Kasten mit „Plan öffnen“
schritt3 = quelle[quelle.index('# 3 Ordnerstruktur bauen'):quelle.index('# 4 Übriggebliebene ansehen')]
kasten = quelle[quelle.index('def plan_kasten('):quelle.index('# 1 Duplikate suchen')]
check("Schritt 3 hat den Knopf „Plan öffnen“ (Meldung verweist darauf)",
      "plan_kasten(t" in schritt3 and "self.dateinamen_plan_oeffnen" in kasten, schritt3[:300])

print("3) Texte in allen Sprachen")
for s in ("de", "en", "es"):
    t = json.load(open(os.path.join(paket, "sprachen", s, "seite_bereinigen.json"), encoding="utf-8"))
    n = t["nichts_einzusortieren"]
    check(f"{s}: drei Fälle, Einzahl/Mehrzahl, Platzhalter",
          isinstance(n["keine_losen"], str) and all(n[k][f] for k in ("lose", "unterordner") for f in ("eins", "mehr"))
          and "{anzahl}" in n["lose"]["mehr"] and all("{ordner}" in n["unterordner"][f] for f in ("eins", "mehr"))
          and "{anzahl}" in n["unterordner"]["mehr"])
    check(f"{s}: nennt Knopf „{t['knoepfe']['struktur']['text']}“ und Auswahl „{t['videos_nicht']['text']}“",
          all(t["knoepfe"]["struktur"]["text"] in n["unterordner"][f] for f in ("eins", "mehr"))
          and all(t["videos_nicht"]["text"] in n["lose"][f] for f in ("eins", "mehr")))

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
