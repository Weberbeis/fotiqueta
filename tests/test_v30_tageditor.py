# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 129: Tag-Editor (ft_tageditor) - Änderungen vormerken (Entfernen, Hinzufügen, Ersetzen auch nur der
# Schreibweise, Ort mit Ortstag-Tausch, Beschreibung), Felder stimmig berechnen (Subject/Keywords/TagsList/
# HierarchicalSubject, Personen und GPS nie), Schreiben mit echtem ExifTool samt Lauf-Sicherung, Rückgängig und
# KI-Protokoll (Tags gelten danach als eigene); dazu das Fenster „Tag-Editor“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, shutil, tempfile, subprocess, importlib.util, contextlib

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m
try:
    from PIL import Image
except ImportError:
    print("ÜBERSPRUNGEN: Pillow fehlt"); print("\n0 bestanden, 0 fehlgeschlagen"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_tageditor as T

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)


def info_von(meta):
    meta = dict(meta); meta.setdefault("SourceFile", "C:/x/a.jpg")
    return T.editor_info(meta)


print("1) Einlesen: Sach-Tags, Personen, Ort, GPS")
meta = {"SourceFile": "C:/x/a.jpg", "Subject": ["Baum fällen", "thunfisch", "Anna Muster", "Musterdorf"],
        "Keywords": ["Baum fällen", "thunfisch", "Anna Muster", "Musterdorf"],
        "TagsList": ["Aktivität/Baum fällen", "Tiere/thunfisch", "Personen/Anna Muster", "Orte/Österreich/Musterdorf"],
        "HierarchicalSubject": ["Aktivität|Baum fällen", "Tiere|thunfisch", "Personen|Anna Muster",
                                "Orte|Österreich|Musterdorf"],
        "RegionName": "Anna Muster", "City": "Musterdorf", "State": "Oberösterreich", "Country": "Österreich",
        "Description": "Ein Baum."}
info = info_von(meta)
check("Sach-Tags ohne Personen", info["tags"] == ["Baum fällen", "thunfisch", "Musterdorf"], info["tags"])
check("Personen getrennt", info["personen"] == ["Anna Muster"], info["personen"])
check("Ort und Beschreibung", info["ort"]["ort"] == "Musterdorf" and info["beschreibung"] == "Ein Baum.")
check("Ohne GPS erkannt", info["gps"] is False)
check("Mit GPS erkannt", info_von(dict(meta, GPSLatitude=48.3, GPSLongitude=13.3))["gps"] is True)

print("2) Vormerken: Entfernen, Hinzufügen, Ersetzen")
a = T.editor_aenderung_neu()
check("Person lässt sich nicht entfernen", not T.editor_tag_entfernen(info, a, "Anna Muster") and T.editor_leer(a))
check("Personenname nicht als Sach-Tag", not T.editor_tag_hinzufuegen(info, a, "anna muster"))
T.editor_tag_entfernen(info, a, "Musterdorf")
check("Entfernt", "Musterdorf" not in T.editor_tags(info, a) and a["weg"] == {"musterdorf"})
T.editor_tag_hinzufuegen(info, a, "Musterdorf")
check("Wieder hinzugefügt (gleiche Schreibweise) hebt das Entfernen auf", T.editor_leer(a), a)
T.editor_tag_ersetzen(info, a, "thunfisch", "Thunfisch")
check("Nur Schreibweise: 'thunfisch' -> 'Thunfisch' (hebt sich nicht auf)",
      "Thunfisch" in T.editor_tags(info, a) and "thunfisch" not in T.editor_tags(info, a) and a["umbenannt"] == {"thunfisch": "Thunfisch"}, a)
T.editor_tag_ersetzen(info, a, "Thunfisch", "thunfisch")
check("Zurück auf die alte Schreibweise -> nichts mehr vorgemerkt", T.editor_leer(a), a)
T.editor_tag_ersetzen(info, a, "Baum fällen", "Linde fällen")
check("Ersetzen: alter weg, neuer da, Umbenennung gemerkt",
      T.editor_tags(info, a) == ["thunfisch", "Musterdorf", "Linde fällen"] and a["umbenannt"] == {"baum fällen": "Linde fällen"}, a)
T.editor_tag_ersetzen(info, a, "Linde fällen", "Eiche fällen")
check("Kette: Baum -> Linde -> Eiche bleibt eine Umbenennung", a["umbenannt"] == {"baum fällen": "Eiche fällen"}
      and a["neu"] == ["Eiche fällen"], a)
T.editor_tag_ersetzen(info, a, "Eiche fällen", "thunfisch")
check("Ersetzen durch vorhandenen Tag = zusammenführen (keine Umbenennung)",
      T.editor_tags(info, a) == ["thunfisch", "Musterdorf"] and not a["umbenannt"], a)
check("Text der Änderung", T.editor_aenderung_text(info, a) == "− Baum fällen", T.editor_aenderung_text(info, a))

print("3) Ort mit Ortstag-Tausch, Beschreibung")
a = T.editor_aenderung_neu()
T.editor_ort_setzen(info, a, {"ort": "Anderdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
check("Ortstag umbenannt (Platz unter 'Orte/…' bleibt)", a["umbenannt"] == {"musterdorf": "Anderdorf"}
      and "Anderdorf" in T.editor_tags(info, a) and "Musterdorf" not in T.editor_tags(info, a), a)
check("Ort vorgemerkt", T.editor_ort(info, a)["ort"] == "Anderdorf")
T.editor_ort_setzen(info, a, {"ort": "Musterdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
check("Ort zurück -> nichts vorgemerkt", T.editor_leer(a), a)
T.editor_beschreibung_setzen(info, a, "Ein Baum.  ")
check("Gleiche Beschreibung -> nichts", T.editor_leer(a))
T.editor_beschreibung_setzen(info, a, "Eine Linde wird gefällt.")
check("Neue Beschreibung vorgemerkt", a["beschreibung"] == "Eine Linde wird gefällt.")

print("4) Felder berechnen")
a = T.editor_aenderung_neu()
T.editor_tag_ersetzen(info, a, "Baum fällen", "Linde fällen")
T.editor_tag_ersetzen(info, a, "thunfisch", "Thunfisch")
T.editor_tag_hinzufuegen(info, a, "Fisch")
T.editor_ort_setzen(info, a, {"ort": "Anderdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
plan = T.editor_plan(meta, a, {"fisch": "Tiere/Fisch"})
L = plan["listen"]
check("Subject: Umbenannte an ihrem Platz, Personen bleiben, nur geänderte Ortsfelder tauschen",
      L["XMP:Subject"] == ["Linde fällen", "Thunfisch", "Anna Muster", "Anderdorf", "Fisch"], L.get("XMP:Subject"))
check("TagsList: Umbenennung behält Platz, neuer Tag an vorhandenen Platz, Person bleibt",
      L["XMP:TagsList"] == ["Aktivität/Linde fällen", "Tiere/Thunfisch", "Personen/Anna Muster",
                            "Orte/Österreich/Anderdorf", "Tiere/Fisch"], L.get("XMP:TagsList"))
check("HierarchicalSubject gleich gepflegt",
      L["XMP-lr:HierarchicalSubject"] == ["Aktivität|Linde fällen", "Tiere|Thunfisch", "Personen|Anna Muster",
                                          "Orte|Österreich|Anderdorf", "Tiere|Fisch"], L.get("XMP-lr:HierarchicalSubject"))
check("IPTC-Keywords wie Subject", L["IPTC:Keywords"] == L["XMP:Subject"])
check("Ort geändert, GPS nicht angefasst", plan["ort"]["ort"] == "Anderdorf"
      and not any("GPS" in x for x in T.editor_args("a.jpg", plan)))
a2 = T.editor_aenderung_neu(); T.editor_beschreibung_setzen(info, a2, "Neu.")
p2 = T.editor_plan(dict(meta, Keywords=["Nur IPTC"]), a2)
check("Nur Beschreibung: Tag-Felder bleiben unberührt", not p2["listen"] and p2["beschreibung"] == "Neu.", p2)
m3 = {"SourceFile": "C:/x/b.jpg", "Subject": ["Hund"]}
a3 = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(T.editor_info(m3), a3, "Wiese")
p3 = T.editor_plan(m3, a3)
check("Ohne TagsList im Foto wird keine angelegt", set(p3["listen"]) == {"XMP:Subject", "IPTC:Keywords"}, p3["listen"])
m4 = {"SourceFile": "C:/x/c.jpg", "Subject": ["Hund"], "TagsList": ["Hund"]}
a4 = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(T.editor_info(m4), a4, "Wiese/Feld")
check("Neuer Tag ohne vorhandenen Platz oben in die TagsList ('/' ersetzt)",
      T.editor_plan(m4, a4)["listen"]["XMP:TagsList"] == ["Hund", "Wiese-Feld"])
check("Neuer Protokolleintrag: alle Tags eigene, Modell bleibt",
      T.editor_neuer_eintrag({"subject": ["Hund"], "tagslist": ["KI-Tags/Hund"], "modell": "m", "feste": ["Thunfisch", "X"]},
                             {"tags": ["Hund", "Thunfisch"]}) | {"zeit": 0, "editor": 0}
      == {"subject": [], "tagslist": [], "modell": "m", "feste": ["Thunfisch"], "zeit": 0, "editor": 0})

print("5) Schreiben mit echtem ExifTool, Sicherung, Rückgängig, KI-Protokoll")
et = os.environ.get("FOTIQUETA_EXIFTOOL") or shutil.which("exiftool") or \
    os.path.join(paket, "dist", "exiftool", "exiftool.exe")
if not os.path.isfile(et) and not shutil.which(et):
    print("  (ExifTool nicht gefunden - Teil übersprungen)")
else:
    ft.EXIFTOOL = et

    def et_run(args):                                              # UTF-8-Argumentdatei (Umlaute in Tags/Pfaden)
        r = ft.run_exiftool(args)
        assert r.returncode == 0, r.stderr
    wurzel = tempfile.mkdtemp()
    bilder = os.path.join(wurzel, "Baum_fällt")                     # Umlaut im Pfad (Prototyp-Befund)
    os.makedirs(os.path.join(bilder, "Unter"))
    for n in ("a.jpg", "b.jpg", os.path.join("Unter", "c.jpg"), "_x.jpg"):
        Image.new("RGB", (64, 48), (90, 120, 160)).save(os.path.join(bilder, n))
    fa, fb_, fc = (os.path.join(bilder, n) for n in ("a.jpg", "b.jpg", os.path.join("Unter", "c.jpg")))
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Baum fällen", "-XMP:Subject=thunfisch",
                    "-XMP:Subject=Anna Muster", "-XMP:Subject=Nachbarort", "-IPTC:Keywords=Baum fällen",
                    "-XMP:TagsList=Aktivität/Baum fällen", "-XMP:TagsList=KI-Tags/thunfisch",
                    "-XMP:TagsList=Personen/Anna Muster", "-XMP:TagsList=KI-Tags/Nachbarort",
                    "-XMP-lr:HierarchicalSubject=Aktivität|Baum fällen", "-XMP:PersonInImage=Anna Muster",
                    "-XMP:City=Nachbarort", "-XMP:Country=Österreich", "-XMP:Description=Alt.",
                    "-GPSLatitude=48.3", "-GPSLatitudeRef=N", "-GPSLongitude=13.3", "-GPSLongitudeRef=E",
                    "-XMP:HistorySoftwareAgent=ExifTool (Fotiqueta)", fa])
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Hund", fb_])
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Katze", fc])
    prot = os.path.join(bilder, ft.KI_PROTOKOLL_DATEI)
    json.dump({"a.jpg": {"subject": ["thunfisch", "Nachbarort"], "tagslist": ["KI-Tags/thunfisch", "KI-Tags/Nachbarort"],
                         "status": "done", "modell": "m1", "zeit": "2026-11-01 10:00:00"}},
              open(prot, "w", encoding="utf-8"))
    ft.SICHERUNG_ERSTELLEN = True; ft.SICHERUNG_ORDNER = os.path.join(wurzel, "Sicherung"); ft.BILD_ORDNER = bilder
    ft.PERSONEN_ELTERNTAG = "Personen"
    infos = T.editor_lies_ordner(bilder)
    check("Einlesen ohne Unterordner, '_'-Dateien weg, Umlaut-Pfad geht",
          sorted(os.path.basename(p) for p in infos) == ["a.jpg", "b.jpg"], list(infos))
    alle = T.editor_lies_ordner(bilder, mit_unter=True)
    check("Mit Unterordnern", len(alle) == 3, list(alle))
    # Schritt 301: erst zählen (ohne ExifTool), dann in Paketen lesen - mit Fortschritt
    _pf = T.editor_dateien(bilder, mit_unter=True)
    check("Schritt 301: Fotos zählen ohne ExifTool, „_“-Dateien weg", sorted(os.path.basename(p) for p in _pf)
          == ["a.jpg", "b.jpg", "c.jpg"], _pf)
    _st = []
    _pk = T.editor_lies_dateien(_pf, fortschritt=lambda k, g, teil: _st.append((k, g, len(teil))), paket=2)
    check("… in Paketen gelesen, Fortschritt je Paket (mit den Fotos des Pakets)",
          _st == [(2, 3, 2), (3, 3, 1)] and set(_pk) == set(alle), (_st, list(_pk)))
    try:
        T.editor_lies_dateien(_pf, abbruch=lambda: True)
        _ab = False
    except sys.modules["ft_exiftool"].ExifToolAbgebrochen:
        _ab = True
    check("… Abbrechen beendet das Einlesen", _ab)
    _az = T.editor_anzahl_je_ordner(_pf, bilder)
    check("Schritt 303: Fotos je Ordner samt Unterordnern", _az.get(os.path.normcase(bilder)) == 3
          and _az.get(os.path.normcase(os.path.join(bilder, "Unter"))) == 1, _az)
    ia = infos[fa]
    check("Gelesen: Tags, Person, GPS", ia["tags"] == ["Baum fällen", "thunfisch", "Nachbarort"]
          and ia["personen"] == ["Anna Muster"] and ia["gps"], ia)
    aend = {fa: T.editor_aenderung_neu(), fb_: T.editor_aenderung_neu()}
    T.editor_tag_ersetzen(ia, aend[fa], "Baum fällen", "Linde fällen")
    T.editor_tag_ersetzen(ia, aend[fa], "thunfisch", "Thunfisch")
    T.editor_ort_setzen(ia, aend[fa], {"ort": "Musterdorf", "bundesland": "Oberösterreich", "land": "Österreich"})
    T.editor_beschreibung_setzen(ia, aend[fa], "Eine Linde wird gefällt.")
    T.editor_tag_hinzufuegen(infos[fb_], aend[fb_], "Wiese")
    vorher_a = open(fa, "rb").read()
    zeilen = []
    ok_, fehler_, fertig = T.editor_schreiben(bilder, aend, infos, fortschritt=zeilen.append)
    check("Zwei Fotos geschrieben, keine Fehler", (ok_, fehler_, len(fertig)) == (2, 0, 2), (ok_, fehler_, zeilen))
    check("Ausgabe mit Änderung", any("[Geschrieben] a.jpg" in z and "Baum fällen → Linde fällen" in z for z in zeilen), zeilen)
    m = T.editor_lies_foto(fa)
    L = lambda k: ft.als_liste(m.get(k))
    check("Subject im Foto (Bundesland neu -> neuer Ortstag)",
          L("Subject") == ["Linde fällen", "Thunfisch", "Anna Muster", "Musterdorf", "Oberösterreich"], L("Subject"))
    check("IPTC-Keywords wie Subject", L("Keywords") == L("Subject"), L("Keywords"))
    check("TagsList stimmig (Platz behalten, Person bleibt, neuer Tag oben)",
          L("TagsList") == ["Aktivität/Linde fällen", "KI-Tags/Thunfisch", "Personen/Anna Muster", "KI-Tags/Musterdorf",
                            "Oberösterreich"], L("TagsList"))
    check("HierarchicalSubject: Umbenennung, nur wirklich neuer Tag dazu", L("HierarchicalSubject") ==
          ["Aktivität|Linde fällen", "Oberösterreich"], L("HierarchicalSubject"))
    check("Ort und Beschreibung im Foto", m.get("City") == "Musterdorf" and m.get("State") == "Oberösterreich"
          and m.get("Description") == "Eine Linde wird gefällt.", m)
    check("GPS unverändert", abs(float(m.get("GPSLatitude")) - 48.3) < 0.001, m.get("GPSLatitude"))
    check("Personen-Gesichtsbereich unverändert", "anna muster" in ft.personennamen_von(m)
          and ft.als_liste(m.get("PersonInImage")) == ["Anna Muster"], m)
    e = ft.lade_ki_protokoll(prot)["a.jpg"]
    check("KI-Protokoll: Tags gelten jetzt als eigene, Modell bleibt", e["subject"] == [] and e["tagslist"] == []
          and e["modell"] == "m1" and e.get("editor"), e)
    check("Protokoll vorhanden: auch b.jpg bekommt einen Eintrag 'eigene Tags'",
          ft.lade_ki_protokoll(prot)["b.jpg"]["subject"] == [])
    # Schritt 137: kein offenes Journal mehr (blockierte sonst „Ordner bereinigen“ bis zum nächsten Tagging-Lauf)
    check("Journal nach dem Schreiben zusammengeführt, JSON enthält die Einträge",
          not os.path.exists(ft.journal_pfad(prot))
          and json.load(open(prot, encoding="utf-8"))["a.jpg"].get("editor")
          and json.load(open(prot, encoding="utf-8"))["b.jpg"]["subject"] == [], os.listdir(bilder))
    laeufe = os.path.join(ft.SICHERUNG_ORDNER, ft.LAEUFE_ORDNER)
    lauf = os.listdir(laeufe)
    kopf = json.load(open(os.path.join(laeufe, lauf[0], "lauf.json"), encoding="utf-8")) if lauf else {}
    check("Eigene Lauf-Sicherung „Tag-Editor“ mit Bilderordner", len(lauf) == 1 and kopf.get("modell") == "Tag-Editor"
          and kopf.get("bild_ordner") == bilder and kopf.get("anzahl") == 2, kopf)
    check("Herkunft „Tag-Editor“ im Kopf (Spalte „Art“, Schritt 161)", kopf.get("art") == ft.ART_TAGEDITOR, kopf)
    import foto_backups as fb
    check("Lauf erscheint im Reiter „Sicherungen“ für den Bilderordner",
          [l["id"] for l in fb.laeufe(ft.SICHERUNG_ORDNER, bilder)] == lauf)
    with contextlib.redirect_stdout(io.StringIO()):
        ergebnis = fb.laeufe_zuruecknehmen(ft.SICHERUNG_ORDNER, lauf)
    check("Rückgängig: 2 Fotos zurück, Lauf zurückgenommen", ergebnis == (2, 0, 1), ergebnis)
    check("Rückgängig: Foto wieder wie vorher", open(fa, "rb").read() == vorher_a)
    check("Rückgängig: Protokolleintrag wieder der alte", ft.lade_ki_protokoll(prot)["a.jpg"]["subject"]
          == ["thunfisch", "Nachbarort"])
    # Stoppen vor dem ersten Foto: nichts geschrieben, Änderungen bleiben
    zeilen = []
    ok_, fehler_, fertig = T.editor_schreiben(bilder, {fb_: aend[fb_]}, infos, fortschritt=zeilen.append,
                                              abbruch=lambda: True)
    check("Stoppen: nichts geschrieben", (ok_, fehler_, fertig) == (0, 0, []) and "gestoppt" in zeilen[0], zeilen)
    # Foto ohne Protokoll, aber mit KI-Eltern-Tag -> neuer Eintrag im Ordner des Fotos
    et_run(["-q", "-overwrite_original", "-XMP:Subject=Katze", "-XMP:TagsList=KI-Tags/Katze", fc])
    unter_prot = os.path.join(bilder, "Unter", ft.KI_PROTOKOLL_DATEI)
    os.replace(prot, prot + ".weg")
    ic = T.editor_lies_ordner(os.path.join(bilder, "Unter"))[fc]
    ac = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(ic, ac, "Sofa")
    T.editor_schreiben(os.path.join(bilder, "Unter"), {fc: ac}, {fc: ic}, fortschritt=lambda z: None)
    check("Kein Protokoll + KI-Eltern-Tag: neuer Eintrag 'eigene Tags'",
          ft.lade_ki_protokoll(unter_prot).get("c.jpg", {}).get("subject") == [], ft.lade_ki_protokoll(unter_prot))
    check("... TagsList: neuer Tag oben", ft.als_liste(T.editor_lies_foto(fc).get("TagsList")) == ["KI-Tags/Katze", "Sofa"])
    # Schreibfehler (Foto schreibgeschützt): Fehler gezählt, Sicherung bleibt nur, wenn ExifTool schrieb
    os.chmod(fb_, 0o444)
    try:
        ab = T.editor_aenderung_neu(); T.editor_tag_hinzufuegen(infos[fb_], ab, "Zaun")
        with contextlib.redirect_stdout(io.StringIO()):
            ok_, fehler_, fertig = T.editor_schreiben(bilder, {fb_: ab}, infos, fortschritt=lambda z: None)
        check("Schreibgeschütztes Foto: als Fehler gezählt", fehler_ == 1 and not fertig, (ok_, fehler_))
    finally:
        os.chmod(fb_, 0o666)

print("6) Fenster-Einstellung (Kachelgröße) wird gemerkt")
alt_appdata = os.environ.get("APPDATA")
os.environ["APPDATA"] = tempfile.mkdtemp()
T.editor_einstellung_setzen("kachel", 160)
check("Kachelgröße gemerkt", T.editor_einstellung("kachel", 120) == 160)
check("Standard ohne Datei", T.editor_einstellung("gibtsnicht", 7) == 7)

print("7) Fenster „Tag-Editor“")
root = None
if os.path.isfile(et) or shutil.which(et):
    try:
        import tkinter as tk
        root = tk.Tk(); root.withdraw()
        root.attributes("-alpha", 0.0)                       # Testfenster unsichtbar (Nutzer, 23.11.2026)
        _tl_init = tk.Toplevel.__init__
        def _tl_unsichtbar(self, *a, **k):
            _tl_init(self, *a, **k)
            try:
                self.attributes("-alpha", 0.0)
            except tk.TclError:
                pass
        tk.Toplevel.__init__ = _tl_unsichtbar
    except Exception as e:
        root = None
        print(f"  (kein Fenster möglich: {e} - Teil übersprungen)")
if root:
    import time
    import Fotiqueta as gui
    from tkinter import messagebox
    app = gui.App(root, os.path.join(tempfile.mkdtemp(), "e.json"))
    fenster_ordner = os.path.join(tempfile.mkdtemp(), "Thunfisch Ordner")
    os.makedirs(os.path.join(fenster_ordner, "Teil 2"))
    for n in ("w1.jpg", "w2.jpg", "w3.jpg", os.path.join("Teil 2", "w4.jpg")):
        Image.new("RGB", (300, 200), (40, 90, 140)).save(os.path.join(fenster_ordner, n))
    for n, tags in (("w1.jpg", ["Karpfen", "Fisch"]), ("w2.jpg", ["Karpfen"]), ("w3.jpg", ["Fisch"])):
        et_run(["-q", "-overwrite_original"] + [f"-XMP:Subject={t}" for t in tags] +
               [f"-XMP:TagsList=Tiere/{t}" for t in tags] + ["-XMP:City=Nachbarort", os.path.join(fenster_ordner, n)])
    app.vars["BILD_ORDNER"].set(fenster_ordner)
    app.vars["SICHERUNG_ORDNER"].set(os.path.join(wurzel, "Sicherung_GUI")) if "SICHERUNG_ORDNER" in app.vars else None
    os.environ["APPDATA"] = tempfile.mkdtemp()
    _alt = (messagebox.askyesno, messagebox.showinfo, gui.waehle_knopf)
    _fragen = []
    messagebox.askyesno = lambda *a, **k: (_fragen.append(a[1] if len(a) > 1 else k.get("message")), True)[1]
    messagebox.showinfo = lambda *a, **k: _fragen.append(a[1] if len(a) > 1 else k.get("message"))
    messagebox.showwarning = messagebox.showinfo
    try:
        f = app.tageditor_oeffnen()

        def warten():
            ende = time.time() + 30
            while (f.liest or not f.fotos) and time.time() < ende:
                root.update(); time.sleep(0.05)
            root.update()
        warten()
        check("Fenster liest im Hintergrund ein (ohne Unterordner)", len(f.reihenfolge) == 3, f.reihenfolge)
        check("Kacheln auf EINEM Canvas", len(f.kachel_items) == 3 and not f.cv.winfo_children())
        # Schritt 152: Fenster im Design des Programms (Nutzer 27.11.2026)
        _texte = []
        def _alle_texte(w):
            for c in w.winfo_children():
                try:
                    _texte.append(str(c.cget("text")))
                except Exception:
                    pass
                _alle_texte(c)
        _alle_texte(f.kopf)
        check("Kopf wie im Hauptfenster: „Tag-Editor“ + „Fotiqueta“", "Tag-Editor" in _texte and "Fotiqueta" in _texte,
              _texte)
        f.fenster.update()
        _y, _h = f.fenster.winfo_rooty(), f.fenster.winfo_height()
        _ber = gui.arbeitsbereich_bei(f.fenster.winfo_rootx(), _y, f.fenster)
        check("Fenster startet im Arbeitsbereich, mit Abstand zur Taskleiste (Nutzer 27.11.2026)",
              _y + _h + gui.fensterrahmen()[1] // 4 < _ber[3], (_y, _h, _ber))
        _w = f.baum.get_children()[0]
        check("Ordnerbaum kräftiger: eigener Stil mit Ordnersymbol", str(f.baum.cget("style")) == "Ordner.Treeview"
              and bool(f.baum.item(_w, "image")))
        f.mit_unter.set(True); f.unter_umschalten(); warten()
        check("Mit Unterordnern", len(f.reihenfolge) == 4, f.reihenfolge)
        check("Schritt 303: Ordnerbaum zeigt die Zahl der Fotos (samt Unterordnern)",
              f.baum.set(f.baum.get_children("")[0], "anzahl") == "4", f.baum.set(f.baum.get_children("")[0], "anzahl"))
        f.alle()
        # Schritt 298: Tags als Chips - „2/4“ = nur in einigen der markierten Fotos (hell)
        werte = {e["text"]: (e["zusatz"], e["art"]) for e in f.tag_chips.eintraege()}
        check("Tags der Auswahl mit Anzahl (Chips)", werte.get("Karpfen") == ("2/4", "teil")
              and werte.get("Fisch") == ("2/4", "teil"), werte)
        check("Schritt 298: Beschreibung bei mehreren Fotos als blauer Kasten (kein gesperrtes Feld)",
              f.beschr_kasten.winfo_manager() and not f.beschr.winfo_manager()
              and "4" in f.beschr_kasten.titel.cget("text"), f.beschr_kasten.titel.cget("text"))
        check("… Legende unter den Chips", bool(f.legende.cget("text")))
        check("Schritt 298: Ort als eine Zeile, Felder erst mit „Ort ändern …“", not f.ort_felder.winfo_manager()
              and bool(f.ort_zeile.cget("text")), f.ort_zeile.cget("text"))
        f.ort_felder_umschalten(); root.update()
        check("… „Ort ändern …“ zeigt die Felder", bool(f.ort_felder.winfo_manager()))
        check("Ort verschieden", f.ort_vars["ort"].get() == gui.TAGEDITOR_VERSCHIEDEN, f.ort_vars["ort"].get())
        f.tag_chips.auswahl_setzen("t:karpfen"); f.fenster.update()
        check("Schritt 152: gewählter Tag steht im Feld „Tag:“", f.neu_var.get() == "Karpfen", f.neu_var.get())
        _gefragt = []
        _alt_eingabe = gui.tageditor_eingabe
        gui.tageditor_eingabe = lambda eltern, frage, vorgabe="", vorschlaege=(): _gefragt.append(vorgabe) or None
        f.neu_var.set("Thunfisch"); f.tag_ersetzen()
        check("… „Ersetzen …“ ist mit dem im Feld verbesserten Text vorbelegt", _gefragt == ["Thunfisch"], _gefragt)
        f.neu_var.set("Karpfen"); f.tag_ersetzen()
        check("… unverändertes Feld: Vorgabe ist der alte Tag", _gefragt[-1] == "Karpfen", _gefragt)
        gui.tageditor_eingabe = _alt_eingabe
        f.tag_chips.auswahl_setzen("t:karpfen", "t:fisch"); f.fenster.update()
        check("… mehrere gewählte Tags mit Komma", set(t.strip() for t in f.neu_var.get().split(",")) == {"Karpfen", "Fisch"},
              f.neu_var.get())
        f.tag_chips.auswahl_setzen("t:karpfen"); f.neu_var.set("")
        f.tag_ersetzen("Thunfisch")
        check("Ersetzen vorgemerkt (2 Fotos, grün markiert)", len(f.aenderung) == 2
              and "In ausgewählte Fotos schreiben (2)" == f.b_schreiben.cget("text"), f.b_schreiben.cget("text"))
        check("Schreiben-Knopf dunkelgrün, sobald etwas zu schreiben ist", f.b_schreiben.cget("bg") == gui.GRUEN,
              f.b_schreiben.cget("bg"))
        check("Vorschläge aus Ordner und Vokabular", "Fisch" in f.vokabular and len(f.vokabular) > 3)
        f.ort_vars["ort"].set("Musterdorf")
        check("Schritt 285, Nachtrag: geänderter Ort noch nicht übernommen - erkannt, Knopf blau",
              f.ort_offen() and str(f.ort_knopf.cget("style")) == "Primaer.TButton", f.ort_knopf.cget("style"))
        f.ort_setzen()
        check("… nach „Ort übernehmen“ nichts mehr offen, Knopf wieder normal",
              not f.ort_offen() and str(f.ort_knopf.cget("style")) == "TButton", f.ort_knopf.cget("style"))
        check("Ort für alle vorgemerkt (Ortstag-Tausch)", len(f.aenderung) == 4
              and all(ft.editor_ort(f.fotos[p], f.aenderung[p])["ort"] == "Musterdorf" for p in f.reihenfolge))
        check("Schritt 298: Ort-Zeile zeigt den gemeinsamen Ort", f.ort_zeile.cget("text").startswith("Musterdorf"),
              f.ort_zeile.cget("text"))
        # Schritt 298: × an einem Chip entfernt den Tag aus allen markierten Fotos (vorgemerkt) -> rot durchgestrichen
        import copy as _copy
        _vorher = _copy.deepcopy(f.aenderung)
        f.chips_entfernen(["t:fisch"]); root.update()
        _arten = {e["schl"]: e["art"] for e in f.tag_chips.eintraege()}
        check("× entfernt: „Fisch“ wird entfernt (Chip „weg“), aus keinem Foto mehr wirksam",
              _arten.get("w:fisch") == "weg" and "t:fisch" not in _arten
              and not any(f.hat_tag(p, "Fisch") for p in f.reihenfolge), _arten)
        f.aenderung = _vorher; f.auswahl_geaendert()
        check("… zurückgesetzt (Testvorbereitung)", any(f.hat_tag(p, "Fisch") for p in f.reihenfolge))
        # Nachtrag 3: Fenster nicht hinter der Taskleiste
        _ab = gui.arbeitsbereich_bei
        try:
            gui.arbeitsbereich_bei = lambda x, y, w: (0, 0, 1600, 860)
            f.fenster.geometry("1200x700+100+400"); root.update()
            gui.fenster_im_arbeitsbereich(f.fenster); root.update()
            rb, rh = gui.fensterrahmen()
            check("Fenster wird in den Arbeitsbereich geschoben",
                  f.fenster.winfo_y() + f.fenster.winfo_height() + rh <= 860 + 2,
                  (f.fenster.winfo_y(), f.fenster.winfo_height(), rh))
            gui.fenster_mittig(f.fenster, None, 1500, 2000); root.update()
            check("Mittig öffnen: höchstens so hoch wie der Arbeitsbereich",
                  f.fenster.winfo_height() + rh <= 860 + 2 and f.fenster.winfo_y() >= 0, f.fenster.winfo_geometry())
        finally:
            gui.arbeitsbereich_bei = _ab
        # Ordnerwechsel mit ungeschriebenen Änderungen: Rückfrage
        _fragen.clear()
        messagebox.askyesno = lambda *a, **k: (_fragen.append(a[1]), False)[1]
        kind = f.baum.get_children(f.baum.get_children("")[0])[0]
        f.baum.selection_set(kind); root.update()
        check("Ordnerwechsel fragt nach, „Nein“ bleibt beim Ordner", _fragen and f.ordner == fenster_ordner
              and len(f.aenderung) == 4, _fragen)
        messagebox.askyesno = lambda *a, **k: (_fragen.append(a[1] if len(a) > 1 else ""), True)[1]
        # Schreiben (synchron statt im Hintergrund-Lauf)
        app.tageditor_aufgabe = lambda fn, titel, nach_ende=None: (fn(), nach_ende and nach_ende())
        # Schritt 348: das Ergebnis kommt im Stil der Rückfragen (waehle_knopf) statt als Windows-Meldung
        gui.waehle_knopf = lambda *a, **k: (_fragen.append(a[1] if len(a) > 1 else ""), None)[1]
        with contextlib.redirect_stdout(io.StringIO()):
            f.alle(); f.schreiben()
        warten()
        check("Geschrieben: keine offenen Änderungen mehr", not f.aenderung, f.aenderung)
        m1 = T.editor_lies_foto(os.path.join(fenster_ordner, "w1.jpg"))
        check("Im Foto: Karpfen -> Thunfisch (Platz in 'Tiere/' bleibt), Ort Musterdorf",
              ft.als_liste(m1.get("TagsList")) == ["Tiere/Thunfisch", "Tiere/Fisch", "Musterdorf"]
              and m1.get("City") == "Musterdorf" and ft.als_liste(m1.get("Subject")) == ["Thunfisch", "Fisch", "Musterdorf"],
              m1)
        check("Lauf-Sicherung im eingestellten Sicherungsordner",
              os.path.isdir(os.path.join(wurzel, "Sicherung_GUI", ft.LAEUFE_ORDNER)))
        check("Rückfrage nannte Sicherung und das Neueinlesen in der Fotoverwaltung (Schritt 282)",
              any("Sicherung" in str(x) and "Fotoverwaltung" in str(x) for x in _fragen))
        check("Schritt 348: Ergebnis „In die Fotos geschrieben – N Fotos geschrieben.“ (Ampel, nicht Windows-Meldung)",
              any("In die Fotos geschrieben" in str(x) and "Fotos geschrieben." in str(x) for x in _fragen), _fragen)
        # Schließen mit ungeschriebener Änderung: Rückfrage mit Knöpfen
        f.auswahl = {f.reihenfolge[0]}; f.tag_hinzufuegen(["Angeln"])
        _wk = []
        gui.waehle_knopf = lambda *a, **k: (_wk.append(a[1]), None)[1]
        f.schliessen()
        check("Schließen + Abbrechen: Fenster bleibt", _wk and f.fenster.winfo_exists() and f.aenderung)
        gui.waehle_knopf = lambda *a, **k: "verwerfen"
        f.schliessen()
        check("Schließen + Verwerfen: Fenster zu", f.geschlossen)
        # Schritt 487: kein eigener Knopf mehr in der Leiste von „Fotos taggen“ - der Tag-Editor ist links im Menü
        check("Tag-Editor über das Menü links", "tageditor" in app.nav and not hasattr(app, "tageditor_knopf"))
        # Nachtrag 2: Hinweis unten am Bildschirm kommt über das Element (nicht unter die Taskleiste)
        _ab = gui.arbeitsbereich_bei
        try:
            knopf = app.problem_knopf
            root.deiconify(); root.update()
            unten = knopf.winfo_rooty() + knopf.winfo_height() + 10          # Taskleiste direkt unter dem Knopf
            gui.arbeitsbereich_bei = lambda x, y, w: (0, 0, 3000, unten)
            h = gui.Hinweis(knopf, "Ein Hinweis\nmit\nmehreren\nZeilen")
            h.zeige(); root.update()
            check("Hinweis unten am Rand: über dem Knopf", h.fenster.winfo_rooty() + h.fenster.winfo_height()
                  <= knopf.winfo_rooty(), (h.fenster.winfo_rooty(), knopf.winfo_rooty()))
            h.verstecke()
            gui.arbeitsbereich_bei = lambda x, y, w: (0, 0, 3000, 5000)
            h.zeige(); root.update()
            check("Genug Platz: Hinweis wie bisher unter dem Knopf", h.fenster.winfo_rooty() > knopf.winfo_rooty())
            h.verstecke()
        finally:
            gui.arbeitsbereich_bei = _ab
            root.withdraw()
        # Schritt 130: Modellauswahl hängt beim Aufklappen nicht (LM Studio wird im Hintergrund gefragt)
        import ft_ki
        _ml = ft_ki.modell_liste
        try:
            gefragt = []
            def langsam(timeout=15, versuche=1, url=None, **k):
                gefragt.append(url); time.sleep(1.0); return ["bild-a", "bild-b"]
            ft_ki.modell_liste = langsam
            app.modell_box["values"] = ["alt"]
            t0 = time.time(); app.modelle_auffrischen(); dauer = time.time() - t0
            check("Aufklappen wartet nicht auf LM Studio", dauer < 0.3, dauer)
            check("... die bisherige Liste steht sofort da", list(app.modell_box["values"]) == ["alt"])
            ende = time.time() + 5
            while list(app.modell_box["values"]) != ["bild-a", "bild-b"] and time.time() < ende:
                root.update(); time.sleep(0.05)
            check("... frische Modelle kommen im Hintergrund nach (mit der Adresse aus dem Feld)",
                  list(app.modell_box["values"]) == ["bild-a", "bild-b"] and gefragt and gefragt[0], (app.modell_box["values"], gefragt))
            ft_ki.modell_liste = lambda **k: (_ for _ in ()).throw(OSError("aus"))
            app.modelle_auffrischen()
            for _ in range(10):
                root.update(); time.sleep(0.05)
            check("Schritt 407: LM Studio aus - keine Modelle in der Liste", not app.modell_box["values"], app.modell_box["values"])
        finally:
            ft_ki.modell_liste = _ml
        l, o, r_, u = gui.arbeitsbereich_bei(10, 10, root)
        check("Arbeitsbereich des Bildschirms lesbar", r_ > l and u > o, (l, o, r_, u))
        f.fenster.update() if f.fenster.winfo_exists() else None
    finally:
        messagebox.askyesno, messagebox.showinfo, gui.waehle_knopf = _alt
        messagebox.showwarning = messagebox.showinfo
    try:
        root.destroy()
    except Exception:
        pass

if alt_appdata is not None:
    os.environ["APPDATA"] = alt_appdata

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
