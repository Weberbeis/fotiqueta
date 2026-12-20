# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 211: Mehrsprachigkeit, Phase 1 - Ausgabezeilen mit Kennung (ft_ausgabe). Die Oberfläche wertet die Kennung
# aus, nicht mehr den (später übersetzten) Text: Statuszeile, Fortschritt, Farben, Zusammenfassung (Regel 8).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, re, queue, contextlib, importlib.util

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
import ft_ausgabe as A
try:
    import gui_haupt, gui_texte, gui_lauf     # Schritt 275: Lauf/QueueSchreiber in gui_lauf
except Exception as e:                       # ohne tkinter/Pillow: nur der Teil ohne Oberfläche
    gui_haupt = gui_texte = gui_lauf = None
    print("Hinweis: Oberflächen-Module nicht geladen:", e)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

print("1) ft_ausgabe: ohne Hörer wie print, mit Hörer Zeile + Kennung")
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    A.zeile("Modell: x", art="modell", modell="x")
    A.zeile("nur Text")
check("Ohne Hörer: einfache Ausgabe", puffer.getvalue() == "Modell: x\nnur Text\n", puffer.getvalue())
gehoert = []
A.HOERER = lambda text, kennung: gehoert.append((text, kennung))
puffer = io.StringIO()
with contextlib.redirect_stdout(puffer):
    A.zeile("Modell: x", art="modell", modell="x")
    A.zeile("Fehlerzeile", stufe="fehler")
    A.zeile("ohne Kennung")
check("Mit Hörer: Kennung mit Art und Werten", gehoert[0] == ("Modell: x", {"art": "modell", "modell": "x"}), gehoert)
check("Nur Stufe ist auch eine Kennung", gehoert[1] == ("Fehlerzeile", {"stufe": "fehler"}), gehoert)
check("Ohne Art/Stufe: normales print", puffer.getvalue() == "ohne Kennung\n" and len(gehoert) == 2)
gehoert.clear()
gesammelt = []
A.melde(print, "a", art="aufgabe", nr=1)
A.melde(A.zeile, "b", art="aufgabe", nr=2)
A.melde(gesammelt.append, "c", art="aufgabe", nr=3)
A.melde(None, "d", art="aufgabe")
check("melde: Standard (print/zeile) mit Kennung, eigene Funktion nur Text, None nichts",
      [g[0] for g in gehoert] == ["a", "b"] and gesammelt == ["c"], (gehoert, gesammelt))
A.HOERER = None

if gui_haupt:
    print("2) Oberfläche: Zeilen mit Kennung landen in derselben Queue, in der richtigen Reihenfolge")
    q = queue.Queue()
    s = gui_lauf.QueueSchreiber(q)
    s.write("erste ")
    s.mit_kennung("\nUmbenannt: 1 | Fehler: 0\n  Folgezeile", {"art": "vorgang_ergebnis", "stufe": "ok"})
    s.write("danach\n")
    eintraege = []
    while not q.empty():
        eintraege.append(q.get())
    check("Angefangene Zeile zuerst, Kennung an der ersten nicht leeren Zeile, Folgezeile nur mit Farbe",
          eintraege == [("zeile", "erste ", None), ("zeile", "", None),
                        ("zeile", "Umbenannt: 1 | Fehler: 0", {"art": "vorgang_ergebnis", "stufe": "ok"}),
                        ("zeile", "  Folgezeile", {"stufe": "ok"}), ("zeile", "danach", None)], eintraege)

    print("3) Oberfläche liest die Kennung, nicht den Text (übersetzter Text ändert nichts)")
    fremd = "Inventory: 394 pictures | Already tagged: 212 | Open: 182"      # z. B. englische Ausgabe
    check("Fortschritt aus der Kennung, Text egal",
          gui_texte.lese_fortschritt({"art": "bild", "nr": 7, "gesamt": 9}) == (7, 9)
          and gui_texte.lese_fortschritt({"art": "bestand", "gesamt": 394}) == (None, 394))
    check("Farbe aus der Kennung, auch bei fremdem Text",
          gui_texte.farbe_fuer("Result: updated 5, errors 2", {"art": "ergebnis", "fehler": 2}) == "fehler"
          and gui_texte.farbe_fuer("Result: updated 5, errors 0", {"art": "ergebnis", "fehler": 0}) == "ok"
          and gui_texte.farbe_fuer("[1/3] [Done] a.jpg", {"art": "bild", "stufe": "ok"}) == "ok")
    teile = gui_texte.umbenennen_zusammenfassung("Renamed: 3 | Errors: 0",
                                                 {"art": "vorgang_ergebnis", "vorgang": "wiederherstellen",
                                                  "anzahl": 3, "fehler": 0, "rest": "x"})
    check("Abschlusszeile aus der Kennung aufgeteilt", teile and teile[0][0][1] == "ok" and teile[1][0][0]
          == "Wiederhergestellt: 3", teile)
    check("vorgang_ergebnis_text baut die Zeile", gui_texte.vorgang_ergebnis_text("loeschen", 1234, 0, "y")
          == "Gelöscht: 1.234 | Fehler: 0 | y")
    info = {}
    o = types.SimpleNamespace(lauf_info=info)
    for text, kennung in [(fremd, {"art": "bestand", "gesamt": 394}),
                          ("Result: …", {"art": "ergebnis", "inhalt": "Updated: 2", "zaehler": {"Aktualisiert": 2},
                                         "fehler": 0, "aktualisiert": 2}),
                          ("Please check (3):", {"art": "ansehen", "anzahl": 3}),
                          ("Run backup: 2", {"art": "gesichert", "anzahl": 2}),
                          ("CSV saved: D:\\x\\T.csv", {"art": "csv", "pfad": "D:\\x\\T.csv"}),
                          ("[Abort] AI not reachable", {"art": "abbruch", "stufe": "fehler"}),
                          ("Ergebnis: Aktualisiert: 99", None)]:                       # ohne Kennung: wird ignoriert
        gui_haupt.App.merke_laufzeile(o, text, kennung)
    check("Zusammenfassung sammelt aus der Kennung (fremder Text, Zeile ohne Kennung ignoriert)",
          info == {"ergebnis": "Updated: 2", "fehler": 0, "aktualisiert": 2, "ansehen": 3, "gesichert": 2,
                   "csv": "D:\\x\\T.csv", "abbruch": "[Abort] AI not reachable"}, info)

print("4) Kein Auswerten deutscher Ausgabetexte mehr in der Oberfläche")
code = "".join(open(os.path.join(paket, d), encoding="utf-8").read()         # Schritt 275: Hauptfenster in Teilen
               for d in ("gui_haupt.py", "gui_lauf.py", "gui_seite_taggen.py", "gui_seite_system.py",
                         "gui_datenpflege.py", "gui_texte.py"))
alt = [m for m in ("Bestandsaufnahme:", "Bestand nach dem Lauf:", "CSV-Auswertung gespeichert unter:",
                   "Bitte ansehen \\(", "Lauf-Sicherung: (", "(Fertig|Vergleich)", "Gesichter suchen\", \"Gesichter lernen",
                   "startswith(\"Ergebnis:\")", "startswith(\"Modell:\")", "Umbenannt|Wiederhergestellt|Gelöscht")
       if m in code]
check("Keine Text-Muster für Statuszeile, Fortschritt, Zusammenfassung, Abschlusszeilen", not alt, alt)
for datei in ("Fotiqueta_kern.py", "ft_gesichter.py", "ft_tiere.py", "ft_tageditor.py", "dateinamen_bereinigen.py",
              "foto_backups.py"):
    t = open(os.path.join(paket, datei), encoding="utf-8").read()
    check(f"{datei}: gibt Zeilen mit Kennung aus", "ft_ausgabe.zeile(" in t or "ft_ausgabe.melde(" in t)
kern = open(os.path.join(paket, "Fotiqueta_kern.py"), encoding="utf-8").read()
check("Kern: keine Bildzeile mehr per print", 'print(f"{praefix}' not in kern and "bild_zeile(" in kern)
check("Kern: alle [Abbruch]-Zeilen mit Kennung", 'print(f"[Abbruch]' not in kern and 'print("[Abbruch]' not in kern)

if gui_haupt:
    print("5) Schritt 212: umgestellte Module (gui_stil, gui_dialoge, gui_system) zeigen die gewählte Sprache")
    import importlib, json as _json, ft_sprache as SP, gui_stil, gui_dialoge, gui_system
    def datei(k, b):
        return _json.load(open(os.path.join(paket, "sprachen", k, b + ".json"), encoding="utf-8"))
    for k in ("de", "en", "es"):
        SP.SPRACHE = k
        importlib.reload(gui_stil); importlib.reload(gui_dialoge)
        st, sy = datei(k, "stil"), datei(k, "system")
        check(f"{k}: Seitentitel, Gruppen, Modi, Statuswerte aus stil.json",
              [s[2] for s in gui_stil.SEITEN] == [st["seiten"][s[0]]["titel"] for s in gui_stil.SEITEN]
              and gui_stil.GRUPPEN == st["gruppen"] and gui_stil.MODI[1][1] == st["modi"]["vergleich"]["titel"]
              and gui_stil.KPI[0][1] == st["kpi"]["gesamt"] and [x[0] for x in gui_stil.KPI] == ["gesamt", "noch", "rest", "getaggt", "offen", "je"]
              and [x[0] for x in gui_stil.KPI if x[2] == gui_stil.AKZENT] == ["noch", "rest", "je"] and gui_stil.UNTERTITEL == st["untertitel"]
              and gui_stil.MARKIEREN_TEXT == st["alle_markieren"], [s[2] for s in gui_stil.SEITEN])
        check(f"{k}: Gruppen der Seitenleiste sind Schlüssel (Logik unabhängig vom Text)",
              {s[4] for s in gui_stil.SEITEN} == {"vorarbeit", "workflow", "nacharbeit", "werkzeuge", "system"})
        check(f"{k}: Update-Meldung und Dialogtext aus der Sprachdatei",
              gui_system.update_meldung("26.11.20", "v26.11.20")[1] == sy["update"]["aktuell"].format(installiert="26.11.20")
              and gui_dialoge.START_OHNE_SICHERUNG == datei(k, "dialoge")["start_ohne_sicherung"])
        # Schritt 213: Problemfotos (Gruppen in ft_problemfotos, Texte des Fensters, Datum je Sprache)
        import ft_problemfotos, gui_problemfotos
        importlib.reload(ft_problemfotos)
        pf = datei(k, "problemfotos")
        check(f"{k}: Problemfoto-Gruppen (Titel, Kurzname) aus problemfotos.json, Schlüssel unverändert",
              ft_problemfotos.GRUPPEN == [(g, pf["gruppen"][g]["titel"], pf["gruppen"][g]["kurz"])
                                          for g in ("fehler", "ohne_ki", "wenig", "haupt", "unscharf")])
        check(f"{k}: Fenstertexte mit Einzahl/Mehrzahl",
              gui_problemfotos._pf_text("info", anzahl=1) == pf["info"]["eins"].format(anzahl="1")
              and gui_problemfotos._pf_text("info", anzahl=1234) == pf["info"]["mehr"].format(anzahl=SP.zahl(1234))
              and gui_problemfotos._pf_text("papierkorb_frage", anzahl=1, namen="a.jpg")
              == pf["papierkorb_frage"]["eins"].format(namen="a.jpg"))
        check(f"{k}: Datum in der Schreibweise der Sprache",
              gui_problemfotos.ProblemFenster._zeit("2026-11-30 14:39:00")
              == {"de": "30.11.2026 14:39", "en": "30/11/2026 14:39", "es": "30/11/2026 14:39"}[k])
        # Schritt 214: Tag-Editor - Konstanten der Ortslisten und „Wert (Anzahl)“ mit dem Tausenderzeichen der Sprache
        import gui_tageditor
        importlib.reload(gui_tageditor)
        te = datei(k, "tageditor")
        wert = gui_tageditor._te_text("ort_wert", wert="Musterdorf", anzahl=SP.zahl(1234))
        check(f"{k}: Ortsliste „{wert}“ -> „Musterdorf“ (auch mit Tausenderzeichen der Sprache)",
              gui_tageditor.TAGEDITOR_ANZAHL_ZUSATZ.sub("", wert) == "Musterdorf"
              and gui_tageditor.TAGEDITOR_LEER == te["leer"] and gui_tageditor.TAGEDITOR_VERSCHIEDEN == te["verschieden"]
              and gui_tageditor.TAGEDITOR_ORT_NAMEN["land"] == te["ort_namen"]["land"]
              and [g for g, _ in gui_tageditor.TagEditorFenster.GROESSEN] == [te["groessen"][s] for s in ("klein", "mittel", "gross")],
              wert)
        # Schritt 215: Fenster „Gesichter/Tiere zuordnen“ - Texte je Art, Gruppentitel und Rückgängig in der Sprache
        import gui_gesichter, gui_tiere, ft_gesichter as _FG
        importlib.reload(gui_gesichter); importlib.reload(gui_tiere)
        ge = datei(k, "gesichter")
        check(f"{k}: T der Gesichter/Tiere aus gesichter.json",
              gui_gesichter.GesichterFenster.T["kein"] == ge["personen"]["kein"]
              and gui_tiere.TiereFenster.T["kein"] == ge["tiere"]["kein"]
              and gui_tiere.TiereFenster.T["titel"] == ge["tiere"]["titel"] and gui_tiere.TiereFenster.ART == "tiere")
        class _VS(_FG.Vorschlaege):
            def __init__(self):
                pass
        class _VT(_VS):
            ART = "tiere"
        vs_p, vs_t = _VS(), _VT()
        check(f"{k}: Gruppentitel je Art über Schlüssel („Kein Gesicht“/„Kein Tier“), Unbekannt mit Nummer",
              vs_p.art_text("gruppen", "kein") == ge["personen"]["gruppen"]["kein"]
              and vs_t.art_text("gruppen", "kein") == ge["tiere"]["gruppen"]["kein"]
              and vs_t.art_text("gruppen", "unbekannt", nr=2) == ge["gruppen"]["unbekannt"].format(nr=2))
        check(f"{k}: Rückgängig-Text erst beim Anzeigen gebaut (Sprache, Tausenderzeichen)",
              vs_t.rueck_text({"aktion": "kein", "anzahl": 1234, "alt": {}})
              == ge["rueck_aktion"].format(anzahl=SP.zahl(1234), aktion=ge["tiere"]["aktion"]["kein"])
              and vs_p.rueck_text({"aktion": "name", "namen": [["Anna", 3]], "alt": {}})
              == ge["rueck_name"].format(liste=ge["rueck_teil"].format(anzahl="3", name="Anna")))
        check(f"{k}: Ähnlichkeit mit dem Dezimalzeichen der Sprache",
              SP.dezimal(0.834) == {"de": "0,83", "en": "0.83", "es": "0,83"}[k])
        # Schritt 216: Seiten „Gesichter“ und „Haustiere“ - Schild- und Statustexte mit Einzahl/Mehrzahl je Sprache
        import gui_seite_gesichter as _SG
        sg, sh = datei(k, "seite_gesichter"), datei(k, "seite_haustiere")
        check(f"{k}: Seite „Gesichter“: Schild „erledigt · 1 Gesicht“ / Status mit Mehrzahl",
              _SG._sg_text("schild", "erledigt_gelernt", gesichter=_SG._sg_text("anzahl_gesichter", anzahl=1))
              == sg["schild"]["erledigt_gelernt"].format(gesichter=sg["anzahl_gesichter"]["eins"].format(anzahl="1"))
              and _SG._sg_text("anzahl_personen", anzahl=2500) == sg["anzahl_personen"]["mehr"].format(anzahl=SP.zahl(2500)))
        check(f"{k}: Seite „Haustiere“: Löschmeldung mit Einzahl",
              gui_tiere._sh_text("nicht_geloescht", anzahl=1, dateien=gui_tiere._sh_text("anzahl_dateien", anzahl=3),
                                 ordner="X")
              == sh["nicht_geloescht"]["eins"].format(dateien=sh["anzahl_dateien"]["mehr"].format(anzahl="3"), ordner="X"))
        # Schritt 217: „Sicherungen“ - gespeicherte Art/berechneter Status bleiben, angezeigt wird die Übersetzung
        import gui_seite_sicherungen as _SI, gui_seite_bereinigen as _SB, ft_sicherung as _FS, foto_backups as _FB
        si, sb = datei(k, "seite_sicherungen"), datei(k, "seite_bereinigen")
        check(f"{k}: Spalte „Art“ und Status übersetzt, Unbekanntes unverändert",
              _SI.art_text(_FS.ART_TAGEDITOR) == si["arten"]["tageditor"] and _SI.art_text("Eigenes") == "Eigenes"
              and _SI.status_text(_FB.STATUS_FEHLT) == si["status"]["fehlt"])
        check(f"{k}: „Ordner bereinigen“ mit Video-Ordner und Einzahl",
              _SB._sb_text("videos_meldung", anzahl=1, wo="X") == sb["videos_meldung"]["eins"].format(wo="X")
              and "{videos}" not in _SB._sb_text("videos_monat", "text"))   # Schritt 467
        # Schritt 218: Unterreiter „Fotos taggen“, „Technik & System“, Dialog „Feste Tags & Ort“
        import gui_seite_einstellungen as _SE
        se = datei(k, "seite_einstellungen")
        check(f"{k}: Technik & System: KI-Server-Beschriftung, Bibliotheks-Zeile mit Einzahl/Mehrzahl",
              _SE._se_text("ki_server", "aus") == se["ki_server"]["aus"]
              and _SE._se_text("bib", "regeln_n", anzahl=1) == se["bib"]["regeln_n"]["eins"]
              and _SE._se_text("geschuetzte", "schon", anzahl=2500)
              == se["geschuetzte"]["schon"]["mehr"].format(anzahl=SP.zahl(2500)))
        # Schritt 219: Beschriftungen/Hinweise aller Einstellungen und Prüfmeldungen aus der Sprachdatei
        import gui_einstellungen as _GE
        importlib.reload(_GE)
        ei = datei(k, "einstellungen")
        # Schritt 236: {bib_…} in Hinweisen = Dateiname der Bibliothek in der Sprache der Tags
        _bib = {n: (q() if callable(q) else q) for n, q in SP.PLATZHALTER.items()}
        check(f"{k}: Einstellungen: jede Beschriftung und jeder Hinweis aus der Datei",
              all(b == ei["felder"][s]["text"] and h == SP.fuellen(ei["felder"][s]["hinweis"], **_bib)
                  for s, _, b, h, _ in _GE.FELDER)
              and "{bib_" not in " ".join(h for *_, h, _ in _GE.FELDER)
              and _GE.BESCHRIFTUNG["KI_TIMEOUT"] == ei["felder"]["KI_TIMEOUT"]["text"])
        try:
            _GE.einlesen("KI_TIMEOUT", "int", "abc")
            meldung = ""
        except ValueError as e:
            meldung = str(e)
        check(f"{k}: Prüfmeldung in der Sprache",
              meldung == ei["fehler"]["keine_ganze_zahl"].format(name=ei["felder"]["KI_TIMEOUT"]["text"], text="abc"),
              meldung)
        # Schritt 220: Hauptfenster - Einzahl/Mehrzahl und ganze Sätze aus haupt.json
        import gui_haupt as _GH
        hp = datei(k, "haupt")
        check(f"{k}: Hauptfenster: Modell-Schild, Neu taggen und Import-Frage aus der Datei",
              _GH._hp_text("schild", "modelle", server="LM Studio", anzahl=1)
              == hp["schild"]["modelle"]["eins"].format(server="LM Studio")
              and _GH._hp_text("lauf", "neu_taggen", anzahl=2500)
              == hp["lauf"]["neu_taggen"]["mehr"].format(anzahl=SP.zahl(2500))
              and "{" not in _GH._hp_text("import", "frage", pfad="X", version="1", erstellt="2", gesichter="",
                                          tiere=""))
        # Schritt 221: gemeinsame Texte (gui_texte) - Zusammenfassung, Vorgangszeile, Suche-Frage
        import gui_texte as _GT
        tx = datei(k, "texte")
        teile, _w = _GT.zusammenfassung_teile({"ansehen": 1, "gesichert": 2500}, "normal", True, "3 min", True)
        check(f"{k}: Zusammenfassung am Laufende aus der Datei",
              teile[0][1] == tx["zusammenfassung"]["gestoppt_kopf"].format(nach=tx["zusammenfassung"]["nach"].format(dauer="3 min"))
              and dict(teile)["ansehen"] == tx["zusammenfassung"]["ansehen_normal"]["eins"]
              and dict(teile)["sicherung"] == tx["zusammenfassung"]["gesichert"]["mehr"].format(anzahl=SP.zahl(2500)))
        zeilen = _GT.umbenennen_zusammenfassung("", {"art": "vorgang_ergebnis", "vorgang": "loeschen", "anzahl": 3,
                                                      "fehler": 1})
        check(f"{k}: Vorgangszeile mit Verb und Einzahl aus der Datei",
              zeilen[0][0][0] == tx["vorgang"]["mit_fehler"]["eins"].format(
                  vorgang=tx["vorgaenge"]["loeschen"]["vorgang"], verb=tx["vorgaenge"]["loeschen"]["verb"])
              and "{" not in _GT.gesichter_suche_frage(1, 1) + _GT.tiere_suche_frage(5, 2500))
        # Schritt 222: Fenster „Nacharbeiten“ und Fehlermeldungen von ft_nacharbeiten
        import gui_nacharbeiten as _GN, ft_nacharbeiten as _FN
        na = datei(k, "nacharbeiten")
        check(f"{k}: Nacharbeiten: Namensprüfung und Papierkorb-Frage aus der Datei",
              _FN.name_pruefen("") == na["fehler"]["name_leer"]
              and _GN._fw("papierkorb_frage", anzahl=1, namen="a.jpg")
              == na["fenster"]["papierkorb_frage"]["eins"].format(namen="a.jpg"))
        # Schritt 223: Ausgabe von „Ordner bereinigen“ (CSV-Werte bleiben deutsch)
        import dateinamen_bereinigen as _DB
        dbt = datei(k, "dateinamen_bereinigen")
        check(f"{k}: Ordner bereinigen: Meldungen und Vorgangszeile aus der Datei",
              _DB._db_text("umzubenennen", anzahl=1) == dbt["umzubenennen"]["eins"]
              and _DB._vorgang_zeile("umbenennen", 2, 0, "x").startswith(
                  tx["vorgaenge"]["umbenennen"]["wort"] + ": 2"))
        # Schritt 224: Sicherungen wiederherstellen/löschen - Größe mit Dezimalzeichen der Sprache
        import foto_backups as _FB2
        fbt = datei(k, "foto_backups")
        check(f"{k}: Sicherungen: Zeile „zurückgesetzt“ mit Einzahl, Größe mit Dezimalzeichen der Sprache",
              _FB2._fb_text("zurueckgesetzt", anzahl=1) == fbt["zurueckgesetzt"]["eins"]
              and _FB2.groesse_text(1.5 * 1024 ** 2) == "1" + SP.eintrag("allgemein", "zahl_dezimal") + "5 MB")
        # Schritt 225: Ausgabe des Tagging-Laufs - CSV-Status bleibt deutsch, angezeigt in der Programmsprache
        import Fotiqueta_kern as _K
        kt = datei(k, "kern")
        check(f"{k}: Kern: CSV-Status übersetzt angezeigt, Unbekanntes unverändert, Probelauf mit Einzahl",
              _K.status_anzeige("Aktualisiert") == kt["status"]["Aktualisiert"]
              and _K.status_anzeige("Irgendwas") == "Irgendwas"
              and _K._kt_text("lauf", "probelauf", anzahl=1) == kt["lauf"]["probelauf"]["eins"])
        # Schritt 226: gespeicherte (deutsche) Gründe und Ortsstatus in der Programmsprache angezeigt
        import ft_bildpruefung as _BP, ft_ort as _OR
        bp, ot = datei(k, "bildpruefung"), datei(k, "ort")
        check(f"{k}: Gründe zum Ansehen und Ortszusatz übersetzt angezeigt (CSV-Werte bleiben deutsch)",
              _BP.grund_anzeige("Übersprungen (zu wenige KI-Tags: 2, mindestens 3)")
              == bp["zu_wenige"].format(anzahl="2", mindestens="3")
              and _BP.grund_anzeige("Übersprungen (zu dunkel)") == bp["uebersprungen"].format(grund=bp["gruende"]["dunkel"])
              and _BP.grund_anzeige("Fehler KI: Timeout").endswith(": Timeout")
              and _BP.grund_anzeige("Etwas anderes") == "Etwas anderes"
              and _OR.ort_zusatz_anzeige("kein GPS im Foto", None) == ot["zusatz"]["ohne_gps"])
        # Schritt 227: Restzeit, Fortschritt der Erkennung, Meldungen
        import ft_zahlen as _FZ, ft_ki as _FKI
        al, er, mt = datei(k, "allgemein"), datei(k, "erkennung"), datei(k, "meldungen")
        try:
            _FKI.parse_ki_antwort("nur Text", {})
            _ki = ""
        except ValueError as e:
            _ki = str(e)
        check(f"{k}: Restzeit, „gleich fertig“, KI-Fehlermeldung und Suche-Fortschritt aus der Datei",
              _FZ.restzeit_text(30) == al["gleich_fertig"] and _FZ.restzeit_text(600) == al["restzeit"].format(zeit="10 min")
              and _ki == mt["ki"]["kein_json"].format(text=repr("nur Text"))
              and "{" not in __import__("ft_gesichter")._er_text("suche_fortschritt", "tiere", nr="1", gesamt="2"))
    SP.SPRACHE = "de"
    importlib.reload(_GE)
    importlib.reload(gui_stil); importlib.reload(gui_dialoge); importlib.reload(ft_problemfotos)
    importlib.reload(gui_tageditor); importlib.reload(gui_gesichter); importlib.reload(gui_tiere)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
