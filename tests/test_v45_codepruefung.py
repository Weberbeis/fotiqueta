# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 235: Befunde der tiefen Code-Prüfung (max) über die Schritte 210–234 – je Befund eine Prüfung.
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
SP = sys.modules["ft_sprache"]                  # der Kern lädt ft_sprache frisch (CLAUDE.md, Schritt 229)
import ft_bildpruefung, ft_nacharbeiten, foto_backups

ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1; print("  OK  ", name)
    else:
        fail += 1; print("  FAIL", name, "->", info)


def sprache(k):
    SP.SPRACHE = k
    SP.neu_laden()


def quelle(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


alt_sprache = SP.SPRACHE
try:
    print("1) Platzhalter {ersatz} wurde von text() verschluckt (Vergleichsübersicht gesperrt)")
    for k in ("de", "en", "es"):
        sprache(k)
        t = SP.text("kern", "vergleich_gesperrt", datei="a.csv", ausweich="b_2.csv")
        check(f"{k}: Datei und Ausweichdatei stehen im Text", "a.csv" in t and "b_2.csv" in t and "{" not in t, t)
    check("Kern übergibt ausweich=", "ausweich=ersatz" in quelle("Fotiqueta_kern.py"))

    print("2) Tausenderzeichen auch in Texten ohne Einzahl/Mehrzahl (Regel 3)")
    sprache("de")
    check("de: Problemfotos ansehen (1.234)", SP.text("haupt", "abschluss", "problemfotos", anzahl=1234).endswith("(1.234)"))
    sprache("en")
    check("en: View … (1,234)", SP.text("haupt", "abschluss", "problemfotos", anzahl=1234).endswith("(1,234)"))

    print("3) Einzahl/Mehrzahl ergänzt")
    sprache("en")
    check("en: 1 read error", "1 read error:" in SP.text("meldungen", "exiftool", "lesefehler", anzahl=1, beispiel="x"))
    check("en: 1 face in 1 photo", SP.text("kern", "suche", "gesichter_anzahl", anzahl=1) == "1 face"
          and SP.text("kern", "suche", "in_fotos", anzahl=1) == "1 photo")
    sprache("es")
    check("es: omitida / omitidas statt omitida(s)",
          SP.text("rechtschreibung", "weggelassen", anzahl=1) == " omitida"
          and SP.text("rechtschreibung", "weggelassen", anzahl=2) == " omitidas")

    print("4) Fehlertexte: angezeigt in der Programmsprache, gespeichert deutsch (CSV, Problemfotos)")
    sprache("en")
    t = SP.mit_deutsch("meldungen", "ki", "kein_json", text="'x'")
    check("Anzeige englisch, .de deutsch", str(t).startswith("No JSON") and t.de.startswith("Kein JSON"), (t, t.de))
    check("deutsch(Ausnahme) liefert die deutsche Fassung", SP.deutsch(ValueError(t)).startswith("Kein JSON"))
    check("+ verbindet beide Fassungen", (SP.Text("ExifTool: x") + t).de == "ExifTool: x" + t.de)
    check("unbekannte Ausnahme bleibt, wie sie ist", SP.deutsch(OSError("kaputt")) == "kaputt")
    q = quelle("Fotiqueta_kern.py")
    check("Kern speichert Fehler KI/Bild/Schreiben deutsch",
          'f"Fehler KI: {ft_sprache.deutsch(e)}"' in q and 'f"Fehler Bild: {ft_sprache.deutsch(e)}"' in q
          and 'f"Fehler Schreiben: {ft_sprache.deutsch(e)}"' in q)

    print("5) Liste „Bitte ansehen“ mit Farbe (Kennung)")
    sprache("de")
    zeilen = [{"Ordner": ".", "Dateiname": "a.jpg", "Status": "Fehler KI: Kein JSON in Antwort: 'x'"},
              {"Ordner": "U", "Dateiname": "b.jpg", "Status": "Übersprungen (zu wenige KI-Tags: 1, mindestens 3)"}]
    liste = ft_bildpruefung.liste_zum_ansehen(zeilen, mit_stufe=True)
    check("Fehler rot, Übersprungen orange", [s for _, s in liste] == ["fehler", "warnung"], liste)
    check("ohne mit_stufe weiter nur Texte", ft_bildpruefung.liste_zum_ansehen(zeilen) == [t for t, _ in liste])
    q = quelle("Fotiqueta_kern.py")
    check("Schutzliste aus / Ortsdaten / Gesichter- und Tiersuche mit Kennung",
          '_kt_text("start", "schutzliste_aus"), stufe="warnung"' in q and 'art="ortsdaten", stufe=' in q
          and 'was="gesichter_suchen", teil="start"' in q and 'was="tiere_suchen", teil="start"' in q)
    rest = [d for d in ("ft_problemfotos.py", "ft_sicherung.py", "ft_bibliotheken.py", "ft_tageditor.py",
                        "ft_gesichter.py", "ft_tiere.py") if 'print(f"[Hinweis]' in quelle(d) or "[Geschrieben]" in quelle(d)
            or "[Fehler Schreiben]" in quelle(d) or "[Namen geschrieben]" in quelle(d)]
    check("keine deutschen [Hinweis]-/Schreibzeilen mehr im Code", not rest, rest)

    print("6) Anzeige in der Programmsprache: Nacharbeiten-Grund, Datum unter „Sicherungen“")
    sprache("en")
    check("Grund „kein Aufnahmedatum“ übersetzt",
          ft_nacharbeiten.grund_anzeige({"grund": "kein Aufnahmedatum", "art": "ohne_datum"}) != "kein Aufnahmedatum")
    g = ft_nacharbeiten.grund_anzeige({"grund": "Kopie (Original IMG_1.jpg wird nicht umbenannt)", "art": "kopie"})
    check("Kopie mit Original-Namen übersetzt", "IMG_1.jpg" in g and "wird" not in g, g)
    check("Unbekannter Grund bleibt", ft_nacharbeiten.grund_anzeige({"grund": "etwas", "art": ""}) == "etwas")
    check("Datum en: 30/11/2026 20:05", foto_backups.lauf_zeit_text("2026-11-30_20-05-09") == "30/11/2026 20:05")
    sprache("de")
    check("Datum de: 30.11.2026 20:05", foto_backups.lauf_zeit_text("2026-11-30_20-05-09") == "30.11.2026 20:05")

    print("7) Abschlussfenster: Fehler nach Art getrennt")
    foto_backups.wiederherstellen([{"original": "", "sicherung": "x.jpg"}], leise=True)
    check("Foto ohne Original zählt als Fotofehler", foto_backups.LETZTE_FEHLER == {"fotos": 1, "protokoll": 0, "laeufe": 0},
          foto_backups.LETZTE_FEHLER)
    q = quelle("gui_seite_sicherungen.py")
    check("Fenster nennt KI-Protokolle und blockierte Läufe eigens",
          'A("protokoll_nicht"' in q and 'A("laeufe_blockiert"' in q)

    print("8) Erststart überschreibt keine vorhandene Einstellungsdatei")
    tmp = tempfile.mkdtemp()
    pfad = os.path.join(tmp, "Fotiqueta", "gui_einstellungen.json")

    def frage(vorschlag):                          # während der Dialog offen ist, speichert ein anderer Start
        os.makedirs(os.path.dirname(pfad), exist_ok=True)
        with open(pfad, "w", encoding="utf-8") as f:
            json.dump({"SPRACHE": "de", "BILD_ORDNER": "X:\\Fotos"}, f)
        return "en"
    SP.erststart(pfad, frage)
    with open(pfad, encoding="utf-8") as f:
        check("volle Einstellungen bleiben erhalten", json.load(f).get("BILD_ORDNER") == "X:\\Fotos")

    print("9) Oberfläche: Tag-Editor, Sprache beim Zurücksetzen, Fenstersuche")
    q = quelle("gui_haupt.py") + quelle("gui_datenpflege.py")     # Schritt 275: Einstellungen laden/Import ausgelagert
    check("offener Tag-Editor übernimmt Ordner/Auswahl", "f.zeige_ordner(ordner, auswahl, nur=nur)" in q)
    check("Zurücksetzen und Laden behalten die gewählte Sprache",
          q.count('["SPRACHE"] = self.vars["SPRACHE"].get()') == 2)
    q = quelle("Fotiqueta.py")
    check("zweiter Start sucht den Titel aller Sprachen", "fenstertitel_aller_sprachen()" in q)
    try:
        import tkinter as tk
        r = tk.Tk(); r.withdraw()
    except Exception as e:
        r = None
        print(f"  (Fenster-Teil übersprungen: {e})")
    if r is not None:
        gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
        gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
        titel = gui.fenstertitel_aller_sprachen()
        check("Titel in de, en und es", len(titel) >= 3 and all(t.startswith("Fotiqueta – ") for t in titel), titel)
        TE = sys.modules["gui_tageditor"]
        te = TE.TagEditorFenster.__new__(TE.TagEditorFenster)
        a, b = os.path.join(tmp, "a.jpg"), os.path.join(tmp, "b.jpg")
        te.fotos, te.liest, te.auswahl, te.aenderung = {a: {}, b: {}}, False, {a}, {}
        gerufen = []
        te.auswahl_geaendert = lambda: gerufen.append("auswahl")
        te.zeige_ordner(tmp, [b])
        check("gleicher Ordner: nur die Auswahl wechselt", te.auswahl == {b} and gerufen == ["auswahl"], te.auswahl)

        class _Baum:
            def get_children(self, *a): return ()
            def delete(self, *a): gerufen.append("delete")
        te.baum, te.start = _Baum(), tmp
        te.baum_fuellen = lambda: gerufen.append("baum")
        te.verwerfen_fragen = lambda: True
        anders = os.path.join(tmp, "anders")
        te.zeige_ordner(anders, [os.path.join(anders, "c.jpg")])
        check("anderer Ordner: Baum neu, Vorauswahl gesetzt",
              te.start == os.path.normpath(anders) and "baum" in gerufen
              and te.vorauswahl == {os.path.normcase(os.path.normpath(os.path.join(anders, "c.jpg")))}, te.vorauswahl)
        r.destroy()
finally:
    sprache(alt_sprache)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
