# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 493 (Code-Prüfung des ganzen Programms, Nutzer 19.12.2026: „Behebe die Fehler“):
# B1 Lernen vergisst keine Gesichter außerhalb der Foto-Bibliothek, B2 „Pausiert · …“ bleibt bei nachlaufenden Zeilen,
# B3 Gesichter-Suche löscht nur Daten wirklich fehlender Fotos, B4 Angaben fremder Programme am Gesichtsrahmen bleiben,
# B5 KI-Protokoll beim Schreiben der Namen nur einmal laden, dazu: Papierkorb nie, wenn Duplikat = Gegenstück.
# Weiterprüfung: B7 Problemfotos nur bei wirklich fehlenden Fotos entfernen (B6 zurückgenommen - Fehlalarm, test_v46),
# B8 Papierkorb/Systemordner des Laufwerks nicht mitlesen, B10 Tag-Editor (Sortierschlüssel, Abholen), B11 Personenbild,
# B12 Übersicht → Tag-Editor nur für vorhandene Fotos, B13 nicht lesbare Einstellungsdatei nie ohne Kopie überschreiben.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, shutil, tempfile, importlib.util

_os.environ["APPDATA"] = tempfile.mkdtemp()               # eigene Lernsammlung, nie die echte
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import numpy as np
import ft_gesichter as G
import ft_tiere
import ft_nacharbeiten as N
import ft_protokoll
import ft_einstellungen as E
import ft_zahlen
import ft_problemfotos

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

h = tempfile.mkdtemp()
try:
    print("B1) Lernen: Gesichter außerhalb der Foto-Bibliothek bleiben")
    bib, aussen = os.path.join(h, "bib"), os.path.join(h, "aussen")
    os.makedirs(bib); os.makedirs(aussen)
    def foto(ordner, name):
        p = os.path.join(ordner, name); open(p, "wb").write(b"x"); return p
    p_aussen, p_ohne, p_weg = foto(aussen, "a.jpg"), foto(bib, "ohne.jpg"), foto(bib, "weg.jpg")
    v = np.zeros(128, np.float32); v[0] = 1
    G.speichere_sammlung({"v": [], "name": [], "pfad": [], "stand": {}})
    G.sammlung_ergaenzen([(p_aussen, "Luna", v), (p_ohne, "Rex", v), (p_weg, "Bello", v)])
    os.remove(p_weg)
    echt = G.lies_rahmen
    k_ohne = os.path.normcase(os.path.normpath(p_ohne))
    G.lies_rahmen = lambda *a, **k: {k_ohne: {"pfad": p_ohne, "orientierung": 1, "rahmen": []}}
    try:
        G.lerne_bibliothek(bib, fortschritt=lambda *a, **k: None)
    finally:
        G.lies_rahmen = echt
    namen = sorted(str(n) for n in G.lade_sammlung()["name"])
    check("bestätigtes Gesicht aus einem Ordner außerhalb der Bibliothek bleibt gelernt", "Luna" in namen, namen)
    check("Foto der Bibliothek ohne benannten Rahmen: vergessen", "Rex" not in namen, namen)
    check("gelöschtes Foto: vergessen", "Bello" not in namen, namen)

    print("B3) Gesichter-Suche: nur wirklich fehlende Fotos verlieren ihre Daten")
    o = os.path.join(h, "ordner"); os.makedirs(os.path.join(o, "da")); os.makedirs(os.path.join(o, "offline"))
    f_geloescht, f_offline = os.path.join(o, "da", "x.jpg"), os.path.join(o, "offline", "y.jpg")
    check("Datei fehlt, Ordner lesbar: wirklich weg", ft_zahlen.wirklich_weg(f_geloescht) is True)
    check("Unterordner fehlt, Elternordner lesbar: wirklich weg", ft_zahlen.wirklich_weg(os.path.join(o, "nie", "z.jpg")) is True)
    echt_listdir, echt_isdir = os.listdir, os.path.isdir
    gesperrt = os.path.join(o, "offline")
    os.listdir = lambda p=".": (_ for _ in ()).throw(PermissionError(13, "gesperrt")) if os.path.abspath(p) == gesperrt \
        else echt_listdir(p)
    try:
        check("Ordner nicht lesbar: NICHT weg", ft_zahlen.wirklich_weg(f_offline) is False)
    finally:
        os.listdir = echt_listdir
    # Unterordner aufgeführt, aber nicht erreichbar (getrenntes Laufwerk): isdir False, Name steht im Elternordner
    os.path.isdir = lambda p: False if os.path.abspath(p) == gesperrt else echt_isdir(p)
    try:
        check("Unterordner aufgeführt, aber nicht erreichbar: NICHT weg", ft_zahlen.wirklich_weg(f_offline) is False)
    finally:
        os.path.isdir = echt_isdir
    od = G.OrdnerDaten(o)
    od.fotos = {os.path.join("da", "x.jpg"): {"mtime": 1.0, "ids": [1]}, os.path.join("offline", "y.jpg"): {"mtime": 1.0, "ids": [2]}}
    od.g = {i: {"rel": r, "v": v, "box": np.zeros(4, np.float32), "breite": 100.0, "schaerfe": 100.0, "lang": 1600.0,
                "name": "", "groesse": (10, 10)} for i, r in ((1, os.path.join("da", "x.jpg")), (2, os.path.join("offline", "y.jpg")))}
    od.entsch = {1: {"a": "name", "n": "Luna"}, 2: {"a": "name", "n": "Rex"}}
    os.path.isdir = lambda p: False if os.path.abspath(p) == gesperrt else echt_isdir(p)
    try:
        od.suche(fortschritt=lambda *a, **k: None)
    finally:
        os.path.isdir = echt_isdir
    check("Suche: gelöschtes Foto vergessen, nicht erreichbares behält Daten und Entscheidung",
          list(od.fotos) == [os.path.join("offline", "y.jpg")] and list(od.entsch) == [2], (list(od.fotos), od.entsch))

    daten = {"version": 1, "fotos": {"da/x.jpg": {"rel": os.path.join("da", "x.jpg"), "grund": "Fehler"},
                                    "offline/y.jpg": {"rel": os.path.join("offline", "y.jpg"), "grund": "Fehler"}},
             "geprueft": {"offline/y.jpg": "Fehler"}}
    os.path.isdir = lambda p: False if os.path.abspath(p) == gesperrt else echt_isdir(p)
    try:
        n = ft_problemfotos.entferne_fehlende(o, daten)
    finally:
        os.path.isdir = echt_isdir
    check("Problemfotos: gelöschtes Foto entfernt, nicht erreichbares behält Eintrag und Haken",
          n == 1 and list(daten["fotos"]) == ["offline/y.jpg"] and daten["geprueft"] == {"offline/y.jpg": "Fehler"}, daten)

    print("B5) KI-Protokoll beim Schreiben der Namen nur einmal laden")
    po = os.path.join(h, "proto"); os.makedirs(po)
    E.KI_PROTOKOLL_DATEI = getattr(E, "KI_PROTOKOLL_DATEI", "_Fotiqueta_KI_Tags.json")
    ft_protokoll.speichere_ki_protokoll({"a.jpg": {"subject": ["x"]}}, os.path.join(po, E.KI_PROTOKOLL_DATEI))
    geladen = []
    echt_lade = ft_protokoll.lade_ki_protokoll
    ft_protokoll.lade_ki_protokoll = lambda p: (geladen.append(p), echt_lade(p))[1]
    try:
        G.PROTOKOLL_MERKER = None
        G._protokoll_fuer(os.path.join(po, "a.jpg")); G._protokoll_fuer(os.path.join(po, "b.jpg"))
        ohne = len(geladen)
        G.PROTOKOLL_MERKER = {}
        del geladen[:]
        e1 = G._protokoll_fuer(os.path.join(po, "a.jpg")); G._protokoll_fuer(os.path.join(po, "b.jpg"))
        check("ohne Merker je Foto geladen, mit Merker einmal", ohne == 2 and len(geladen) == 1, (ohne, len(geladen)))
        check("Eintrag stimmt", e1[2] == {"subject": ["x"]}, e1)
    finally:
        ft_protokoll.lade_ki_protokoll = echt_lade
        G.PROTOKOLL_MERKER = None
    for datei, modul in (("ft_gesichter.py", "PROTOKOLL_MERKER = {}"), ("ft_tiere.py", "ft_gesichter.PROTOKOLL_MERKER = {}")):
        q = open(os.path.join(paket, datei), encoding="utf-8").read()
        check(f"{datei}: Merker beim Schreiben an und danach wieder aus", modul in q and "PROTOKOLL_MERKER = None" in q)

    print("Papierkorb: nie, wenn Duplikat und Gegenstück dieselbe Datei sind")
    d = os.path.join(h, "dup"); os.makedirs(d)
    a, b = foto(d, "a.jpg"), foto(d, "b.jpg")
    weg = []
    def eintrag(p, orig):
        return {"art": "duplikat", "pfad": p, "datei": os.path.basename(p), "ordner": d, "original": orig}
    erl, fe = N.papierkorb_eintraege([eintrag(a, a)], papierkorb_funktion=weg.append)
    check("dieselbe Datei als Gegenstück: nicht gelöscht, Fehler gemeldet", not weg and not erl and len(fe) == 1, (weg, fe))
    erl, fe = N.papierkorb_eintraege([eintrag(a, os.path.join(d, ".", "a.jpg"))], papierkorb_funktion=weg.append)
    check("andere Schreibweise desselben Pfads: nicht gelöscht", not weg and not erl, weg)
    erl, fe = N.papierkorb_eintraege([eintrag(a, b)], papierkorb_funktion=weg.append)
    check("echtes Duplikat: gelöscht", weg == [a] and erl == [a] and not fe, (weg, fe))

    print("B8) Papierkorb und Systemordner des Laufwerks werden nicht mitgelesen")
    import ft_tageditor, ft_exiftool
    lw = os.path.join(h, "laufwerk")
    for unter in ("$RECYCLE.BIN", "System Volume Information", "Urlaub"):
        os.makedirs(os.path.join(lw, unter))
        foto(os.path.join(lw, unter), "x.jpg")
    foto(lw, "a.jpg")
    namen = sorted(os.path.relpath(p, lw) for p in ft_tageditor.editor_dateien(lw, mit_unter=True))
    check("Tag-Editor/Ordner prüfen: nur echte Fotos", namen == sorted(["a.jpg", os.path.join("Urlaub", "x.jpg")]), namen)
    q = open(os.path.join(paket, "ft_exiftool.py"), encoding="utf-8").read()
    check("KI-Lauf: ExifTool lässt die Ordner aus", all(o in ft_exiftool.SYSTEM_ORDNER for o in ("$RECYCLE.BIN", "System Volume Information"))
          and 'for o in SYSTEM_ORDNER for x in ("-i", o)' in q)

    print("B10) Tag-Editor: Sortierschlüssel und Abholen")
    tq = open(os.path.join(paket, "gui_tageditor.py"), encoding="utf-8").read()
    import re as _re
    m = _re.search(r"def natur_schluessel\(rel\):.*?\n(        return .*?)\n", tq, _re.S)
    ns = eval("lambda rel: " + m.group(1).strip()[len("return "):], {"re": _re})
    try:
        werte = sorted(["3²4.jpg", "²3.jpg", "a10.jpg", "a2.jpg", "①1.jpg"], key=ns)
    except Exception as ex:
        werte = ex
    check("Dateinamen mit „²“ zwischen Ziffern brechen das Sortieren nicht ab", isinstance(werte, list)
          and werte.index("a2.jpg") < werte.index("a10.jpg"), werte)
    check("Abholen meldet sich auch nach einem Fehler wieder an",
          "self._abholen_jetzt()\n        finally:" in tq and tq.count("self.fenster.after(60 if getattr(self, \"_abgeholt\", 0) else 120, self.abholen)") == 1)
    check("Ordnerbaum des Tag-Editors zeigt Papierkorb und Systemordner nicht",
          'not n.startswith((".", "_", "$RECYCLE", "System Volume Information"))' in tq)

    print("B11/B12) Personenbild, Lauf-Übersicht")
    gq = open(os.path.join(paket, "gui_gesichter.py"), encoding="utf-8").read()
    check("beschädigtes Personenbild hindert das Fenster nicht am Öffnen", "except Exception:\n                self.pbilder[schl] = None" in gq)
    check("Personenbild wird erst vollständig geschrieben, dann ersetzt",
          'img.save(ziel + ".tmp", "JPEG", quality=88)' in gq and 'ft_zahlen.ersetze_sicher(ziel + ".tmp", ziel)' in gq)
    uq = open(os.path.join(paket, "gui_uebersicht.py"), encoding="utf-8").read()
    check("Übersicht: Tag-Editor nur für Fotos, die es noch gibt",
          'm = [f for f in alle if f["pfad"] and os.path.isfile(f["pfad"])]' in uq)

    print("B13) nicht lesbare Einstellungsdatei wird nie ohne Kopie überschrieben")
    import json, builtins, glob
    import gui_einstellungen as GE
    ed = os.path.join(h, "einst"); os.makedirs(ed)
    ep = os.path.join(ed, "gui_einstellungen.json")
    eigene = dict(GE.STANDARD, UNERWUENSCHTE_TAGS="meins, deins")
    open(ep, "w", encoding="utf-8").write(json.dumps(eigene))
    original = open(ep, "rb").read()
    echt_open, echt_copy, pause = builtins.open, GE.shutil.copy2, GE.LESE_PAUSE
    versuche = []
    def datei_gesperrt(datei, *a, **k):
        if os.path.abspath(str(datei)) == os.path.abspath(ep) and not (a and "w" in a[0]) and "w" not in k.get("mode", ""):
            versuche.append(1)
            raise PermissionError(13, "gesperrt")
        return echt_open(datei, *a, **k)
    def keine_kopie(*a, **k):
        raise PermissionError(13, "gesperrt")
    GE.LESE_PAUSE = 0
    builtins.open, GE.shutil.copy2 = datei_gesperrt, keine_kopie
    try:
        w = GE.lade_einstellungen(ep)
        check("gesperrte Datei: mehrmals versucht, dann Vorgaben und Meldung",
              len(versuche) == GE.LESE_VERSUCHE and w["UNERWUENSCHTE_TAGS"] != "meins, deins" and bool(GE.LADE_FEHLER), len(versuche))
        builtins.open = echt_open
        GE.speichere_einstellungen(w, ep)
        check("Speichern, solange keine Kopie möglich ist: Datei bleibt unverändert", open(ep, "rb").read() == original)
        GE.shutil.copy2 = echt_copy
        GE.speichere_einstellungen(w, ep)
        kopien = glob.glob(os.path.join(ed, "gui_einstellungen_defekt_*.json"))
        check("sobald die Kopie gelingt: alte Einstellungen aufbewahrt, dann gespeichert",
              len(kopien) == 1 and open(kopien[0], "rb").read() == original and open(ep, "rb").read() != original
              and GE.UNGELESEN is None, kopien)
    finally:
        builtins.open, GE.shutil.copy2, GE.LESE_PAUSE = echt_open, echt_copy, pause
    versuche.clear()
    def einmal(datei, *a, **k):
        if os.path.abspath(str(datei)) == os.path.abspath(ep) and not versuche:
            versuche.append(1)
            raise PermissionError(13, "gesperrt")
        return echt_open(datei, *a, **k)
    open(ep, "w", encoding="utf-8").write(json.dumps(eigene))
    builtins.open, GE.LESE_PAUSE = einmal, 0
    try:
        w = GE.lade_einstellungen(ep)
    finally:
        builtins.open, GE.LESE_PAUSE = echt_open, pause
    check("nur kurz gesperrt: beim zweiten Versuch gelesen, keine Meldung",
          w["UNERWUENSCHTE_TAGS"] == "meins, deins" and not GE.LADE_FEHLER and GE.UNGELESEN is None, GE.LADE_FEHLER)

    print("B4) Angaben fremder Programme am Gesichtsrahmen bleiben")
    q = open(os.path.join(paket, "ft_gesichter.py"), encoding="utf-8").read()
    check("Durchmesser „D“ wird mitgeschrieben", '("X", "Y", "W", "H", "D")' in q)
    exiftool = shutil.which("exiftool")
    if exiftool:
        import json, subprocess
        from PIL import Image
        bild = os.path.join(h, "rahmen.jpg")
        Image.new("RGB", (400, 300), (120, 130, 140)).save(bild)
        subprocess.run([exiftool, "-q", "-overwrite_original",
                        "-XMP-mwg-rs:RegionInfo={AppliedToDimensions={W=400,H=300,Unit=pixel},RegionList=["
                        "{Area={X=0.5,Y=0.5,W=0.2,H=0.3,Unit=normalized},Name=Luna,Type=Face,Rotation=1.5},"
                        "{Area={X=0.2,Y=0.2,D=0.1,Unit=normalized},Type=Focus}]}", bild], capture_output=True)
        E.EXIFTOOL, sich = exiftool, E.SICHERUNG_ERSTELLEN
        E.SICHERUNG_ERSTELLEN = False
        try:
            G._schreibe_foto(bild, [({"groesse": (400, 300), "box": np.array([180, 105, 80, 90], np.float32)}, "Rex")])
        finally:
            E.SICHERUNG_ERSTELLEN = sich
        r = json.loads(subprocess.run([exiftool, "-j", "-struct", "-XMP-mwg-rs:RegionInfo", bild],
                                      capture_output=True, text=True).stdout)[0]["RegionInfo"]["RegionList"]
        check("Name geändert, Rotation bleibt", r[0].get("Name") == "Rex" and float(r[0].get("Rotation", 0)) == 1.5, r[0])
        check("Kreisbereich behält seinen Durchmesser", float(r[1]["Area"].get("D", 0)) == 0.1 and r[1].get("Type") == "Focus", r[1])
        from PIL import Image as _I
        for unter in ("$RECYCLE.BIN", "Urlaub"):
            _I.new("RGB", (40, 30), (1, 2, 3)).save(os.path.join(lw, unter, "x.jpg"))
        _I.new("RGB", (40, 30), (1, 2, 3)).save(os.path.join(lw, "a.jpg"))
        os.remove(os.path.join(lw, "System Volume Information", "x.jpg"))
        gelesen = sorted(os.path.relpath(p, lw) for p in ft_exiftool.lese_alle_metadaten(lw))
        check("KI-Lauf liest mit ExifTool nur echte Fotos", gelesen == sorted(["a.jpg", os.path.join("Urlaub", "x.jpg")]), gelesen)
    else:
        print("  (ExifTool nicht gefunden - Schreibprobe ausgelassen)")
finally:
    shutil.rmtree(h, ignore_errors=True)
    shutil.rmtree(_os.environ["APPDATA"], ignore_errors=True)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
