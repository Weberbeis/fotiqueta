# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 329 (Nutzer 13.12.2026: „etwas Dauerhaftes“): Alben als Tags in der Datei („Album/Name“) - geschützt wie
# Personen, im Tag-Editor zuordnen/entfernen, Alben je Ordner in den Ordner-Angaben, „Album exportieren“ als Kopie.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, time, tempfile, importlib.util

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
A = sys.modules["ft_alben"]
T = sys.modules["ft_tags"]
TE = sys.modules["ft_tageditor"]
OA = sys.modules["ft_ordnerangaben"]
E = sys.modules["ft_einstellungen"]
tmp = tempfile.mkdtemp()


def quelltext(datei):
    with open(os.path.join(paket, datei), encoding="utf-8") as f:
        return f.read()


print("1) Zweig und Erkennung")
check("Zweig in der Tag-Sprache: Album", A.album_zweig() == "Album", A.album_zweig())
check("Album/Name ist ein Album", A.ist_album_pfad(["Album", "Italien 2024"]))
check("auch klein und spanisch (Álbum)", A.ist_album_pfad(["album", "X"]) and A.ist_album_pfad(["Álbum", "X"]))
check("„Album“ allein, fremde Zweige, leere Ebenen und mehr als drei Ebenen nicht", not A.ist_album_pfad(["Album"])
      and not A.ist_album_pfad(["Fotos", "Album", "X"]) and not A.ist_album_pfad(["Album", " "])
      and not A.ist_album_pfad(["Album", "a", "b", "c", "d"]))
check("Unteralben bis drei Ebenen", A.ist_album_pfad(["Album", "Venezuela", "Venezuela 2019"])
      and A.ist_album_pfad(["Album", "V", "V 2019", "V 2019 Anden"]))
check("sprechender Name: „Venezuela/2019“", A.album_schluessel("Venezuela / 2019") == "Venezuela/Venezuela 2019")
check("… schon sprechend bleibt", A.album_schluessel("Venezuela/Venezuela 2019") == "Venezuela/Venezuela 2019")
check("… drei Ebenen, auch mit „›“", A.album_schluessel("Venezuela › 2019 › Anden") == "Venezuela/Venezuela 2019/Venezuela 2019 Anden")
check("… mehr als drei Ebenen: zur letzten zusammengefasst",
      A.album_schluessel("a/b/c/d") == "a/a b/a b c d", A.album_schluessel("a/b/c/d"))
check("Anzeige: letzte Ebene bzw. ganzer Weg", A.album_anzeige("Venezuela/Venezuela 2019") == "Venezuela 2019"
      and A.album_anzeige_lang("Venezuela/Venezuela 2019") == "Venezuela › Venezuela 2019")
check("im Album auch über Unteralben", A.ist_im_album(["Venezuela/Venezuela 2019"], "venezuela")
      and not A.ist_im_album(["Venezuela 2019"], "Venezuela"))
check("Name bereinigt („/“ ist Trenner)", A.album_name_sauber("  Fotobuch / Oma  80 ") == "Fotobuch - Oma 80")
meta = {"SourceFile": os.path.join(tmp, "a.jpg"), "Subject": ["Hund", "Italien 2024", "Luna"],
        "TagsList": ["Tiere/Hund", "Album/Italien 2024", "Personen/Luna"],
        "HierarchicalSubject": ["Album|Italien 2024", "Personen|Luna"]}
check("Alben eines Fotos", A.alben_von(meta) == ["Italien 2024"], A.alben_von(meta))

print("2) Felder schreiben: hinzufügen, entfernen, anlegen")
neu = A.alben_listen(meta, dazu=["Fotobuch"])
check("hinzufügen: TagsList, Hierarchie, Schlagwort", "Album/Fotobuch" in neu["XMP:TagsList"]
      and "Album|Fotobuch" in neu["XMP-lr:HierarchicalSubject"] and "Fotobuch" in neu["XMP:Subject"], neu)
check("vorhandene Einträge bleiben", "Tiere/Hund" in neu["XMP:TagsList"] and "Personen|Luna" in neu["XMP-lr:HierarchicalSubject"])
check("schon im Album: nichts zu tun", A.alben_listen(meta, dazu=["italien 2024"]) == {})
weg = A.alben_listen(meta, weg=["Italien 2024"])
check("entfernen: Pfade und Schlagwort heraus", "Album/Italien 2024" not in weg["XMP:TagsList"]
      and "Italien 2024" not in weg["XMP:Subject"] and "Hund" in weg["XMP:Subject"], weg)
m2 = dict(meta, TagsList=meta["TagsList"] + ["Reisen/Italien 2024"])
check("entfernen: gleiches Wort in anderem Zweig bleibt Schlagwort",
      "Italien 2024" in A.alben_listen(m2, weg=["Italien 2024"]).get("XMP:Subject", m2["Subject"]))
leer = {"SourceFile": "x.jpg", "Subject": ["See", "Steg"]}
n3 = A.alben_listen(leer, dazu=["Sommer"])
check("ohne TagsList: mit vorhandenen Schlagwörtern angelegt (digiKam zeigt sonst nur das Album)",
      n3["XMP:TagsList"] == ["See", "Steg", "Album/Sommer"] and n3["XMP-lr:HierarchicalSubject"] == ["See", "Steg", "Album|Sommer"], n3)
check("nur Entfernen ohne Felder: nichts angelegt", A.alben_listen(leer, weg=["Sommer"]) == {})
check("Alben im Bestand (Anzahl)", A.alben_im_bestand([meta, meta, leer]) == {"Italien 2024": 2})
sub = A.alben_listen(leer, dazu=["Venezuela/2019"])
check("Unteralbum: EIN Pfad, Schlagwörter aller Ebenen", "Album/Venezuela/Venezuela 2019" in sub["XMP:TagsList"]
      and "Album|Venezuela|Venezuela 2019" in sub["XMP-lr:HierarchicalSubject"]
      and sub["XMP:Subject"] == ["See", "Steg", "Venezuela", "Venezuela 2019"], sub)
mv = {"SourceFile": "v.jpg", "Subject": ["See", "Venezuela", "Venezuela 2019", "Venezuela 2021"],
      "TagsList": ["See", "Album/Venezuela/Venezuela 2019", "Album/Venezuela/Venezuela 2021"]}
check("Alben eines Fotos mit Unteralben", A.alben_von(mv) == ["Venezuela/Venezuela 2019", "Venezuela/Venezuela 2021"])
w1 = A.alben_listen(mv, weg=["Venezuela/2019"])
check("ein Unteralbum heraus: Oberbegriff bleibt (anderes Unteralbum)", w1["XMP:TagsList"] == ["See", "Album/Venezuela/Venezuela 2021"]
      and w1["XMP:Subject"] == ["See", "Venezuela", "Venezuela 2021"], w1)
w2 = A.alben_listen(mv, weg=["Venezuela"])
check("Album heraus: samt Unteralben", w2["XMP:TagsList"] == ["See"] and w2["XMP:Subject"] == ["See"], w2)
check("Bestand zählt Unteralben beim Album mit", A.alben_im_bestand([mv]) ==
      {"Venezuela": 1, "Venezuela/Venezuela 2019": 1, "Venezuela/Venezuela 2021": 1}, A.alben_im_bestand([mv]))
check("alle Ebenen geschützt", {"venezuela", "venezuela 2019", "venezuela 2021"} <= T.personennamen_von(mv))

print("3) Geschützt wie Personen (KI-Lauf, Alle Tags ersetzen, Vokabular)")
check("Album-Namen zählen als geschützte Namen", "italien 2024" in T.personennamen_von(meta))
check("… aber nicht als Sach-Tag (kein Inhalt für die KI)",
      "Italien 2024" not in T.extrahiere_vorhandene_tags(meta, nur_sach_tags=True))
kontext = {"protokoll": {}, "alt_csv": {}, "alt_csv_beschr": {}, "hierarchie": {}}
alt = (E.ALLE_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN)
try:
    E.ALLE_TAGS_ERSETZEN = True
    plan = T.plane_tags(meta, ["Strand"], kontext, "a.jpg")
finally:
    E.ALLE_TAGS_ERSETZEN, E.DIGIKAM_TAGSLIST_ERGAENZEN = alt
check("„Alle Tags ersetzen“: Album bleibt (Schlagwort und Pfade)", "Italien 2024" in plan["subject"]
      and "Album/Italien 2024" in (plan["tagslist"] or meta["TagsList"])
      and "Album|Italien 2024" in (plan["hierarchicalsubject"] or meta["HierarchicalSubject"]), plan)
check("… der eigene Sach-Tag „Hund“ wird ersetzt", "Hund" not in plan["subject"], plan["subject"])
check("bleibt_beim_ersetzen kennt den Album-Zweig", T.bleibt_beim_ersetzen("Album/X", "/", set(), set()))

print("4) KI-Lauf: Alben aus den Ordner-Angaben")
plan = {"subject": ["See", "Wald"], "tagslist": None, "hierarchicalsubject": None}
dazu = A.plan_ergaenzen(plan, leer, ["Sommer", "sommer", "Urlaub"])
check("neue Alben gemeldet (ohne Doppelte)", dazu == ["Sommer", "Urlaub"], dazu)
check("Plan ergänzt: Schlagwort + TagsList + Hierarchie", "Sommer" in plan["subject"] and "Album/Sommer" in plan["tagslist"]
      and "Album|Urlaub" in plan["hierarchicalsubject"], plan)
plan2 = {"subject": ["Hund", "Italien 2024", "Luna"], "tagslist": None, "hierarchicalsubject": None}
check("schon im Album: Plan bleibt unverändert", A.plan_ergaenzen(plan2, meta, ["Italien 2024"]) == []
      and plan2["tagslist"] is None)
check("Kern ruft plan_ergaenzen nach plane_tags auf", "ft_alben.plan_ergaenzen(plan, meta, angaben.get(\"alben\")"
      in quelltext("Fotiqueta_kern.py"))

print("5) Tag-Editor: Alben getrennt von Tags, vormerken, schreiben")
info = TE.editor_info(meta)
check("Album-Name steht nicht bei den Tags, sondern bei den Alben", "Italien 2024" not in info["tags"]
      and info["alben"] == ["Italien 2024"], info["tags"])
a = TE.editor_aenderung_neu()
check("leer am Anfang", TE.editor_leer(a))
check("hinzufügen vorgemerkt", TE.editor_album_hinzufuegen(info, a, "Fotobuch") and not TE.editor_leer(a))
check("doppelt hinzufügen: nichts", not TE.editor_album_hinzufuegen(info, a, "fotobuch"))
check("vorhandenes entfernen vorgemerkt", TE.editor_album_entfernen(info, a, "Italien 2024")
      and TE.editor_alben(info, a) == ["Fotobuch"])
check("wieder hinzufügen nimmt das Entfernen zurück", TE.editor_album_hinzufuegen(info, a, "Italien 2024")
      and not a["alben_weg"])
p = TE.editor_plan(meta, a)
check("Plan: Album hinein, zählt nicht als Tag-Änderung (KI-Tags bleiben KI-Tags)",
      "Album/Fotobuch" in p["listen"]["XMP:TagsList"] and p["tags_geaendert"] is False, p)
check("Text für Rückfrage/Ausgabe nennt das Album", "Fotobuch" in TE.editor_aenderung_text(info, a))
chips = TE.editor_alben_chips([(info, a), (TE.editor_info(leer), None)])
check("Chips: „Album: …“, neu grün, teil mit 1/2", any(c["text"] == "Album: Fotobuch" and c["art"] == "neu" for c in chips)
      and any(c["schl"] == "a:italien 2024" and c["zusatz"] == "1/2" for c in chips), chips)
a2 = TE.editor_aenderung_neu()
TE.editor_tag_entfernen(info, a2, "Italien 2024")
check("Tag-Operationen fassen Alben nicht an", TE.editor_leer(a2))
iv = TE.editor_info(mv)
a3 = TE.editor_aenderung_neu()
check("Tag-Editor: Album samt Unteralben herausnehmen", TE.editor_album_entfernen(iv, a3, "Venezuela")
      and TE.editor_alben(iv, a3) == [] and len(a3["alben_weg"]) == 2, a3)
a4 = TE.editor_aenderung_neu()
TE.editor_album_hinzufuegen(iv, a4, "Venezuela/2023")
check("Tag-Editor: Unteralbum sprechend vorgemerkt, Chip zeigt die letzte Ebene",
      a4["alben_neu"] == ["Venezuela/Venezuela 2023"]
      and any(c["text"] == "Album: Venezuela 2023" for c in TE.editor_alben_chips([(iv, a4)])), a4)
check("alte Änderungen ohne Album-Schlüssel gelten weiter", TE.editor_leer({"weg": set(), "neu": [], "umbenannt": {},
                                                                           "beschreibung": None, "ort": None}))

# Schritt 338: Knöpfe der Ordner-Angaben im Tag-Editor - hervorheben oder ausgrauen
gesp = {"tags": ["Urlaub"], "alben": ["Venezuela/Venezuela 2019"], "ort": "", "bundesland": "", "land": ""}
leer_ort = {"ort": "", "bundesland": "", "land": ""}
check("Schritt 338: gleich wie gespeichert -> nicht geändert",
      not TE.editor_oa_geaendert(gesp, [" urlaub "], ["Venezuela/2019"], leer_ort))
check("… neues Album -> geändert", TE.editor_oa_geaendert(gesp, ["Urlaub"], ["Venezuela/2019", "Großglockner"], leer_ort))
check("… Ort eingetragen -> geändert", TE.editor_oa_geaendert(gesp, ["Urlaub"], ["Venezuela/2019"],
                                                             {"ort": "Musterdorf", "bundesland": "", "land": ""}))
fotos = {"a": info, "b": TE.editor_info(leer)}
check("„In alle Fotos“: Album fehlt in einem Foto -> möglich",
      TE.editor_oa_offen(fotos, {}, ["a", "b"], [], ["Italien 2024"], leer_ort))
check("… Album schon in allen (auch vorgemerkt) -> nichts zu tun",
      not TE.editor_oa_offen(fotos, {"b": {"alben_neu": ["Italien 2024"], "alben_weg": set(), "weg": set(), "neu": [],
                                           "umbenannt": {}, "beschreibung": None, "ort": None}},
                             ["a", "b"], [], ["Italien 2024"], leer_ort))
check("… ohne Angaben -> nichts zu tun", not TE.editor_oa_offen(fotos, {}, ["a", "b"], [], [], leer_ort))
check("Schritt 341: _stil_text nimmt Platzhalter (geerbte Chips „von „{ordner}““)",
      "def _stil_text(*pfad, **werte):" in quelltext("gui_stil.py"))
check("… Fenster „Ordner-Angaben“ schaltet die Knöpfe danach (Schritt 342: nur noch dort bearbeitet)",
      "speichern_knopf_zeigen" in quelltext("gui_seite_einstellungen.py")
      and "def oa_knoepfe_zeigen" not in quelltext("gui_tageditor.py"))

# Schritt 339: „In alle Fotos …“ mit den geltenden Angaben (eigene + geerbte), vor dem Speichern berechnet
_ob = os.path.join(tmp, "oa339"); _unter = os.path.join(_ob, "Großglockner"); _eigen = os.path.join(_unter, "Videos")
os.makedirs(_eigen)
OA.ordner_angaben_speichern(_ob, "", alben="Test_Auswertung")
OA.ordner_angaben_speichern(_eigen, "Video", alben="")
_f1, _f2 = os.path.join(_unter, "a.jpg"), os.path.join(_eigen, "b.jpg")
_ein = OA.ordner_angaben_aus_eingabe("", "", "", "", "Großglockner")
_w = TE.editor_oa_wirksam([_f1, _f2], _unter, _ein)
check("Schritt 339: wirksam = eigenes (noch nicht gespeichertes) + geerbtes Album",
      [n.lower() for n in _w[_f1]["alben"]] == ["großglockner", "test_auswertung"], _w[_f1])
check("… Unterordner mit eigenen Angaben behält seine festen Tags und bekommt die Alben dazu",
      _w[_f2]["tags"] == ["Video"] and len(_w[_f2]["alben"]) == 2, _w[_f2])
check("… nichts gespeichert (Ersatz nur für die Berechnung)", OA.ordner_angaben_lesen(_unter)["alben"] == [])
_i1 = TE.editor_info({"SourceFile": _f1}); _i2 = TE.editor_info({"SourceFile": _f2, "Subject": ["Video"]})
_fotos = {_f1: _i1, _f2: _i2}
check("… beide Fotos betroffen", TE.editor_oa_betroffen(_fotos, {}, _w) == [_f1, _f2])
_a1 = TE.editor_aenderung_neu()
TE.editor_oa_vormerken(_i1, _a1, _w[_f1])
check("… vormerken: beide Alben", sorted(n.lower() for n in TE.editor_alben(_i1, _a1)) == ["großglockner", "test_auswertung"])
check("… danach nicht mehr betroffen", TE.editor_oa_betroffen(_fotos, {_f1: _a1}, _w) == [_f2])

print("6) Ordner-Angaben: Alben je Ordner, von allen Ebenen")
oben = os.path.join(tmp, "Archiv", "2024")
unten = os.path.join(oben, "Venedig")
os.makedirs(unten)
OA.ordner_angaben_speichern(oben, "Strand", alben="Italien 2024, Familie / Urlaub")
OA.ordner_angaben_speichern(unten, "", alben=["Venedig", "italien 2024"])
check("gespeichert und bereinigt (Unteralbum sprechend)", OA.ordner_angaben_lesen(oben)["alben"]
      == ["Italien 2024", "Familie/Familie Urlaub"], OA.ordner_angaben_lesen(oben))
OA.ordner_angaben_cache_leeren()
w = OA.ordner_angaben_fuer_foto(os.path.join(unten, "x.jpg"))
check("Alben aller Ebenen zusammen (Unterordner zuerst, ohne Doppelte)",
      w["alben"] == ["Venedig", "italien 2024", "Familie/Familie Urlaub"], w["alben"])
OA.ordner_angaben_speichern(oben, "Strand, Meer")
check("Speichern ohne Album-Feld behält die Alben", OA.ordner_angaben_lesen(oben)["alben"]
      == ["Italien 2024", "Familie/Familie Urlaub"])
OA.ordner_angaben_speichern(unten, "", alben="")
# Schritt 369: gelöschte Alben bleiben als Merkliste, bis sie aus den Fotos sind - dann verschwindet die Datei
check("nur Alben gelöscht und sonst leer: Datei bleibt mit Merkliste „entfernt“",
      os.path.exists(os.path.join(unten, OA.ORDNER_ANGABEN_DATEI)) and OA.ordner_angaben_lesen(unten)["alben_entfernt"])
OA.ordner_angaben_entfernt_erledigt(unten)
check("… nach dem Herausnehmen: Datei weg", not os.path.exists(os.path.join(unten, OA.ORDNER_ANGABEN_DATEI)))

print("7) Album exportieren: Kopie, nie überschreiben")
quelle = os.path.join(tmp, "Q")
os.makedirs(os.path.join(quelle, "sub"))
f1, f2 = os.path.join(quelle, "IMG_1.jpg"), os.path.join(quelle, "sub", "IMG_1.jpg")
for f, inhalt in ((f1, b"eins"), (f2, b"zwei-anders")):
    with open(f, "wb") as fh:
        fh.write(inhalt)
with open(f1 + ".xmp", "wb") as fh:
    fh.write(b"<x/>")
os.utime(f1, (1600000000, 1600000000))
ziel_basis = os.path.join(tmp, "Downloads")
os.makedirs(ziel_basis)
erg = A.album_exportieren([f1, f2], ziel_basis, "Fotobuch: Oma?")
ziel = erg["ziel"]
check("Zielordner mit sicherem Namen", os.path.basename(ziel) == "Fotobuch- Oma-" and os.path.isdir(ziel), ziel)
check("beide kopiert, Namenskonflikt als _2", erg["kopiert"] == 2 and os.path.isfile(os.path.join(ziel, "IMG_1.jpg"))
      and os.path.isfile(os.path.join(ziel, "IMG_1_2.jpg")), (erg, os.listdir(ziel)))
check("Dateidatum bleibt", int(os.path.getmtime(os.path.join(ziel, "IMG_1.jpg"))) == 1600000000)
check("Begleitdatei kommt mit", os.path.isfile(os.path.join(ziel, "IMG_1.jpg.xmp")), os.listdir(ziel))
check("Originale unverändert", open(f1, "rb").read() == b"eins" and os.path.isfile(f2))
erg2 = A.album_exportieren([f1, f2], ziel_basis, "Fotobuch: Oma?")
check("Export eines Unteralbums: Ordner mit sprechendem Namen",
      os.path.basename(A.export_ordner(ziel_basis, "Venezuela/Venezuela 2019")) == "Venezuela 2019")
check("zweiter Export: nichts doppelt", erg2["kopiert"] == 0 and erg2["schon_da"] == 2, erg2)
check("Ziel im Bilderordner wird erkannt", A.ist_innerhalb(os.path.join(quelle, "sub", "x"), quelle)
      and not A.ist_innerhalb(ziel_basis, quelle))
check("Abbrechen wirkt", A.album_exportieren([f1], os.path.join(tmp, "Z2"), "A", abbruch=lambda: True)["abgebrochen"])

print("8) Oberfläche (Quelltext)")
gt = quelltext("gui_tageditor.py")
check("Tag-Editor: Knopf „Alben …“, Album-Chips, Album-Filter", "self.alben_oeffnen" in gt
      and "editor_alben_chips(paare)" in gt and "def album_filter" in gt)
_se = quelltext("gui_seite_einstellungen.py")
check("Schritt 344: leerer Ordner mit Fotos in Unterordnern -> Hinweis mit Knopf „Mit Unterordnern anzeigen“",
      "def unter_hinweis_noetig(self)" in gt and "command=self.unter_einschalten" in gt)
check("Schritt 346: Zahl nachträglich (nach dem Zählen neu zeichnen), kein Rollbalken bei leerer Fläche",
      "if not self.reihenfolge and self.unter_hinweis_noetig():" in gt and "sb.pack_forget()" in gt)
check("Schritt 342: Tag-Editor zeigt die Ordner-Angaben nur an, Knopf öffnet das Fenster mit diesem Ordner",
      "def oa_bearbeiten(self)" in gt and "self.app.ordner_angaben_oeffnen(ordner=self.ordner, zurueck=(self.start, self.ordner))" in gt
      and "TagEingabe" not in gt and "def ordner_angaben_oeffnen(self, ordner=None, zurueck=None)" in _se
      and "self.tageditor_oeffnen(ordner=zurueck[0])" in _se)    # Schritt 345/366: zurück in den Tag-Editor
check("… „In die Fotos schreiben …“ im Fenster: lesen, geltende Angaben, Rückfrage, speichern, schreiben",
      "def ordner_angaben_in_fotos(self, ctx, nach_speichern=False)" in _se
      and "ft_tageditor.editor_oa_wirksam(sorted(infos), ordner, eigene)" in _se
      and '"knopf_speichern" if geaendert else "knopf"' in _se and "ft_tageditor.editor_schreiben(ordner, aend, infos," in _se)
check("Fenster Ordner-Angaben: Feld Alben", 'alben=werte["alben"].get()' in quelltext("gui_seite_einstellungen.py"))
ga = quelltext("gui_alben.py")
check("Export fragt nach dem Ziel (Downloads) und warnt im Archiv",
      "askdirectory" in ga and "initialdir=gui_system.download_ordner()" in ga and "export_im_archiv" in ga)
gs = quelltext("gui_stil.py")
check("Schritt 337: geerbte Alben als umrandete Chips (nur Anzeige, nicht gespeichert)",
      "def geerbt_setzen(self, eintraege)" in gs and '"geerbt": (KARTE, AKZENT_DUNKEL, GRAU, AKZENT)' in gs
      and '"art": "geerbt"' in gt and 'eingaben["alben"].geerbt_setzen(alben_geerbt)' in quelltext("gui_seite_einstellungen.py"))

print("9) Seite „Alben“ unter NACHARBEIT (Schritt 340)")
SA = sys.modules["ft_alben"]
_liste = [(os.path.join(tmp, "B"), {"alben": ["Venezuela/Venezuela 2019"]}), (os.path.join(tmp, "B", "C"), {"alben": []}),
          (os.path.join(tmp, "B", "D"), {"alben": ["Großglockner", "venezuela/venezuela 2019"]})]
_e = SA.alben_aus_angaben(_liste, os.path.join(tmp, "B"))
check("Alben je Ordner relativ, Ordner ohne Alben weggelassen, Unteralbum lang angezeigt",
      _e == [(".", ["Venezuela › Venezuela 2019"]), ("D", ["Großglockner", "venezuela › venezuela 2019"])], _e)
check("Zahl-Schild: verschiedene Alben (ohne Groß-/Kleinschreibung)", SA.alben_anzahl(_e) == 2)
_gs = quelltext("gui_stil.py")
check("Seitenleiste: „Alben“ in NACHARBEIT nach „Tags bearbeiten“", '("alben", "🖼", "nacharbeit")' in _gs
      and _gs.index('("tageditor", "✎", "nacharbeit")') < _gs.index('("alben", "🖼", "nacharbeit")'))
_gh = quelltext("gui_haupt.py")
check("Hauptfenster: Seite gebaut, Alben-Liste im Hintergrund mit dem Workflow-Stand",
      "self.baue_seite_alben()" in _gh and "ft_alben.alben_aus_angaben(liste, ordner)" in _gh
      and "gui_seite_alben.SeiteAlben" in _gh)
check("Knopf öffnet Tag-Editor + Fenster „Alben“ (Schritt 354: erst beim ersten Markieren, bis dahin Hinweis)",
      "f.alben_oeffnen_wenn_fotos" in quelltext("gui_seite_alben.py") and "def alben_oeffnen_wenn_fotos(self)" in gt
      and '"stand_keine_markiert"' in quelltext("gui_alben.py") and 'self.alben_bei_markierung = True' in gt
      and "self.fenster.after_idle(self.alben_oeffnen)" in gt and "alben_nach_lesen" not in gt)
_ga = quelltext("gui_alben.py")
check("Schritt 350: Auswahlliste mit Alben aus den Ordner-Angaben (gekennzeichnet), füllt sich beim Einlesen",
      "def ordner_alben(self)" in _ga and '_ab_text("nur_angabe"' in _ga and "def schluessel_aus_eingabe(self)" in _ga
      and "self.alben_fenster.aktualisieren()" in gt)
check("Schritt 353: Einlesen zeigt oben Balken, Stand und Restzeit (auch wenn schon Kacheln da sind), danach die Dauer",
      "self.lese_balken_kopf.pack(" in gt and '_te_text("lese_rest", stand=stand' in gt
      and "self.lese_anzeige(self.lese_stand_text(erg[1], erg[2]), erg[1:3])" in gt
      and "self.lese_kopf_aus(gelesen=len(self.reihenfolge))" in gt)
# Schritt 357: aus den Ordner-Angaben genommene Alben/feste Tags auch aus den Fotos nehmen
_info = {"tags": ["Urlaub", "Strand"], "alben": ["Dezember", "Dezember/Weihnachten", "Test_Auswertung"],
         "personen": [], "meta": {}}
check("Schritt 357: entfernte Alben/Tags erkannt (Ort nie)",
      TE.editor_oa_entfernt({"alben": ["Dezember", "Test_Auswertung"], "tags": ["Urlaub"], "ort": "Musterdorf"},
                            {"alben": ["test_auswertung"], "tags": [], "ort": ""}) == (["Dezember"], ["Urlaub"]))
_a = TE.editor_aenderung_neu()
check("Schritt 357: Album herausgenommen samt Unteralbum (wie im Lauf, Entscheidung 15.12.2026), geerbtes Album bleibt",
      TE.editor_oa_herausnehmen(_info, _a, {"alben": ["Test_Auswertung"]}, ["Dezember"], [])
      and TE.editor_alben(_info, _a) == ["Test_Auswertung"], TE.editor_alben(_info, _a))
_a = TE.editor_aenderung_neu()
check("Schritt 357: verlangt eine andere Ordner-Angabe das Album weiter, bleibt es",
      not TE.editor_oa_herausnehmen(_info, _a, {"alben": ["Dezember"]}, ["Dezember"], []))
_a = TE.editor_aenderung_neu()
check("Schritt 357: fester Tag herausgenommen, andere Tags bleiben",
      TE.editor_oa_herausnehmen(_info, _a, {}, [], ["Urlaub"]) and TE.editor_tags(_info, _a) == ["Strand"])
check("Schritt 357: betroffene Fotos (nur die mit dem Album)",
      TE.editor_oa_heraus_betroffen({"x.jpg": _info, "y.jpg": dict(_info, alben=[])}, {"x.jpg": {}, "y.jpg": {}},
                                    ["Dezember"], []) == ["x.jpg"]
      and TE.editor_oa_heraus_betroffen({"x.jpg": _info}, {"x.jpg": {}}, [], []) == [])
check("Schritt 358: Stand vor jedem Speichern wird mitgemerkt (Herausnehmen auch nach Zwischenspeichern)",
      TE.editor_oa_vereint({"alben": ["Test"], "tags": []}, {"alben": ["dezember", "test"], "tags": ["Urlaub"]}, None)
      == {"alben": ["Test", "dezember"], "tags": ["Urlaub"]}
      and TE.editor_oa_entfernt(TE.editor_oa_vereint({"alben": []}, {"alben": ["Dezember"]}), {"alben": []})
      == (["Dezember"], []))
_se0 = quelltext("gui_seite_einstellungen.py")
check("Schritt 359: gespeicherte Angaben als Blöcke (Symbol mit Punkt, Chips, eingerückt), gelbe Rückfrage beim "
      "Herausnehmen", "class OrdnerAngabenListe(" in _se0 and "lrahmen = OrdnerAngabenListe(" in _se0
      and '_se_text("dialog", "liste_zeile", "entfernt")' in _se0 and 'symbol="ampel_gelb" if heraus else "question"' in _se0
      and "tk.Listbox(lrahmen" not in _se0)
check("Schritt 358: Fenster merkt den Stand vor dem Speichern; „gespeichert, nichts zu schreiben“ grün",
      'geladen["angaben"] = ft_tageditor.editor_oa_vereint(' in _se0
      and "weg_alben, weg_tags = ft_tageditor.editor_oa_entfernt(vorher, eigene)" in _se0
      and "kopf_farbe=farbe_kopf, symbol=symbol" in _se0)
check("Schritt 357: Fenster „Ordner-Angaben“ nimmt Herausgenommenes auch aus den Fotos (mit gelbem Kasten in der "
      "Rückfrage, auch nach „Speichern“), meldet stilles Speichern, zeigt Entferntes rot bis zum Speichern",
      "ft_tageditor.editor_oa_heraus_betroffen(infos, wirksam, weg_alben, weg_tags)" in _se0
      and "ft_tageditor.editor_oa_herausnehmen(infos[p], a, wirksam[p], weg_alben, weg_tags)" in _se0
      and "if not nach_speichern or heraus:" in _se0 and '"nichts_gespeichert"' in _se0
      and 'eingaben["alben"].basis_setzen(' in _se0 and "alben_eingabe.basis_setzen(alben_eingabe.tags() + stand" in _se0
      and '"art": "weg"} for t in self.entfernte()' in quelltext("gui_stil.py"))
# Schritt 364: Album umbenennen
check("Schritt 364: Schlüssel umbenannt, sprechende Unteralben ziehen mit, fremde bleiben",
      A.album_umbenannt("Venezuela/Venezuela 2019", "Venezuela", "Südamerika") == "Südamerika/Südamerika 2019"
      and A.album_umbenannt("Dezember", "dezember", "Advent") == "Advent"
      and A.album_umbenannt("Italien 2024", "Dezember", "Advent") is None
      and A.album_umbenannt("Dezemberfeier", "Dezember", "Advent") is None)
_i = {"tags": [], "alben": ["Venezuela", "Venezuela/Venezuela 2019", "Test"], "personen": [], "meta": {}}
_a = TE.editor_aenderung_neu()
check("Schritt 364: im Foto umbenannt (vorgemerkt), anderes Album bleibt",
      TE.editor_album_umbenennen(_i, _a, "Venezuela", "Südamerika")
      and sorted(TE.editor_alben(_i, _a)) == ["Südamerika", "Südamerika/Südamerika 2019", "Test"], TE.editor_alben(_i, _a))
check("Schritt 364: Foto ohne das Album: nichts", not TE.editor_album_umbenennen(_i, TE.editor_aenderung_neu(), "X", "Y"))
import ft_ordnerangaben as _OA
import tempfile as _tf
with _tf.TemporaryDirectory() as _d:
    _u = _os.path.join(_d, "12")
    _os.makedirs(_u)
    _OA.ordner_angaben_speichern(_d, "Urlaub", alben=["Test"])
    _OA.ordner_angaben_speichern(_u, "", alben=["Dezember", "Dezember/Weihnachten"])
    _vor = _OA.ordner_angaben_album_umbenennen(_d, "Dezember", "Advent")
    check("Schritt 364: Ordner-Angaben erst nur gefunden, nicht geändert",
          _vor == [_u] and _OA.ordner_angaben_lesen(_u)["alben"][0] == "Dezember", _vor)
    _OA.ordner_angaben_album_umbenennen(_d, "Dezember", "Advent", speichern=True)
    check("Schritt 364: Ordner-Angaben umbenannt (samt Unteralbum), anderer Ordner unberührt",
          _OA.ordner_angaben_lesen(_u)["alben"] == ["Advent", "Advent/Advent Weihnachten"]
          and _OA.ordner_angaben_lesen(_d)["alben"] == ["Test"] and _OA.ordner_angaben_lesen(_d)["tags"] == ["Urlaub"],
          (_OA.ordner_angaben_lesen(_u), _OA.ordner_angaben_lesen(_d)))
_se3 = quelltext("gui_seite_einstellungen.py")
check("Schritt 365: Fenster „Ordner-Angaben“ vergleicht mit dem eigenen Stand, lädt anderswo Geändertes neu und "
      "überschreibt es nie still", "def extern_geaendert():" in _se3 and "def extern_pruefen(_=None):" in _se3
      and "if extern_geaendert():" in _se3 and 'd.bind("<FocusIn>"' in _se3
      and 'stand["datei"] = ft_ordnerangaben.ordner_angaben_lesen(werte["ordner"].get())' in _se3
      and "e.app.ordner_angaben_punkte_auffrischen()" in quelltext("gui_alben.py"))
_se3 = quelltext("gui_seite_einstellungen.py")
check("Schritt 366: nur EIN Fenster bearbeitet - Tag-Editor schließt Ordner-Angaben und umgekehrt (mit Rückfrage)",
      "if not self.ordner_angaben_schliessen():" in quelltext("gui_haupt.py")
      and "def ordner_angaben_schliessen(self):" in _se3 and 'wahl = t.offene_fragen("Fenster")' in _se3
      and "f.ordner_ansteuern(zurueck[1])" in _se3 and "def ordner_ansteuern(self, pfad):" in gt)
check("Schritt 367: eigenes Fenster „Album umbenennen“ (✎ hellblau, Weiter/Abbrechen, Weiter grau ohne neuen Namen)",
      "def neuer_name_fragen(self, alt):" in quelltext("gui_alben.py") and "simpledialog" not in quelltext("gui_alben.py")
      and 'style="Eingabe.TEntry"' in quelltext("gui_stil.py"))
check("Schritt 368: Ordner-Angaben - Doppelklick auf einen Chip benennt Album/festen Tag um (gemeinsames Eingabefenster)",
      "def umbenennen_in(eingabe, art):" in _se3 and 'umbenennen=lambda alt: umbenennen_in(alben_eingabe, "alben")(alt)' in _se3
      and "def namen_fragen(" in quelltext("gui_stil.py") and "self.umbenennen(t)" in quelltext("gui_stil.py")
      and "gui_stil.namen_fragen(self.fenster" in quelltext("gui_alben.py"))
check("Schritt 371/560: Inhaltsverzeichnis öffnen im Hauptfenster, Seite „Alben“ führt auf die Seite „Inhaltsverzeichnis“",
      "def inhaltsverzeichnis_oeffnen(self, ordner=None):" in quelltext("gui_haupt.py")
      and "self.verzeichnis_knopf = gui_stil.Knopf(" in quelltext("gui_seite_taggen.py")
      and '("verzeichnis", ' not in quelltext("gui_lauf.py") and 'lambda: self.zeige_seite("verzeichnis"), art=' in quelltext("gui_seite_alben.py")
      and "self.alben_verzeichnis_knopf = gui_stil.Knopf(" in quelltext("gui_seite_alben.py"))
check("Code-Prüfung 13.12.2026: nach „Stoppen“ gilt das Schreiben nicht als vollständig (Punkt, Merkliste)",
      'erg.get("ok", 0) >= soll' in quelltext("gui_seite_einstellungen.py"))
check("Schritt 373: nach dem Speichern werden die Knöpfe nachgezogen („Speichern“ grau)",
      "d.after_idle(speichern_knopf_zeigen)" in quelltext("gui_seite_einstellungen.py"))
check("Schritt 374: Alben – „Hinzufügen“/„Herausnehmen“ nur, wenn sich etwas ändern würde",
      'state="normal" if rein else "disabled"' in quelltext("gui_alben.py")
      and 'state="normal" if raus else "disabled"' in quelltext("gui_alben.py"))
check("Schritt 374: „In die Fotos schreiben …“ grau, wenn alles schon in den Fotos steht",
      "ordner_angaben_stand(o) is True" in quelltext("gui_seite_einstellungen.py"))
check("Schritt 374: Tag-Editor – „Verwerfen“ nur mit ungeschriebenen Änderungen",
      'v.configure(state="normal" if self.aenderung else "disabled")' in quelltext("gui_tageditor.py"))
_ga2 = quelltext("gui_alben.py")
check("Schritt 364: Knopf „Umbenennen …“ im Fenster „Alben“, schreibt nur die betroffenen Fotos",
      "def umbenennen(self):" in _ga2 and "e.schreiben(bestaetigt=True, pfade=fotos)" in _ga2
      and "ordner_angaben_album_umbenennen(wurzel, alt, neu, speichern=True)" in _ga2
      and "pfade=None" in gt)
with _tf.TemporaryDirectory() as _d:
    _a, _b, _c = (_os.path.join(_d, *x) for x in (("A",), ("A", "B"), ("A", "C")))
    for _o in (_b, _c):
        _os.makedirs(_o)
    for _o in (_a, _b):
        open(_os.path.join(_o, _OA.ORDNER_ANGABEN_DATEI), "w").close()
    _fotos = [_os.path.join(_b, "1.jpg"), _os.path.join(_c, "2.jpg"), _os.path.join(_a, "3.jpg")]
    _OA.ordner_angaben_stand_leeren()
    check("Schritt 355: ungeprüft = None", _OA.ordner_angaben_stand(_a) is None)
    _gem = _OA.ordner_angaben_stand_merken(_a, _fotos, [_fotos[1]])
    check("Schritt 355: Stand je Ordner mit eigenen Angaben (A fehlt noch etwas in C, B vollständig, C ohne Datei)",
          _OA.ordner_angaben_stand(_a) is False and _OA.ordner_angaben_stand(_b) is True
          and _OA.ordner_angaben_stand(_c) is None and len(_gem) == 2)
    _OA.ordner_angaben_stand_leeren(_b)
    check("Schritt 355: Speichern in B vergisst B und den Oberordner A",
          _OA.ordner_angaben_stand(_a) is None and _OA.ordner_angaben_stand(_b) is None)
    _OA.ordner_angaben_stand_merken(_b, [_fotos[0]], [])
    check("Schritt 355: nur B gelesen -> nur B bewertet", _OA.ordner_angaben_stand(_b) is True
          and _OA.ordner_angaben_stand(_a) is None)
    _OA.ordner_angaben_stand_leeren()
_se = quelltext("gui_seite_einstellungen.py")
check("Schritt 355: Fenster „Ordner-Angaben“ mit denselben Punkten wie der Tag-Editor",
      "S.ordner_symbol_stand(p)" in _se and "ft_ordnerangaben.ordner_angaben_stand_merken(ordner, infos, alle)" in _se
      and "ft_ordnerangaben.ordner_angaben_stand_merken(ordner, infos, [])" in _se
      and 'ft_ordnerangaben.ordner_angaben_stand_leeren(werte["ordner"].get())' in _se
      and '"  ●"' not in _se and "gui_stil.ordner_symbol_stand(pfad)" in gt)
check("Schritt 356: Erklärung der Punkte unter beiden Ordnerbäumen",
      "S.ordner_punkte_legende(g)" in gt and "S.ordner_punkte_legende(karte_b.innen)" in _se
      and '_stil_text("ordner_punkte", schl)' in quelltext("gui_stil.py"))
check("Schritt 352: Punkte im Ordnerbaum des Tag-Editors in Ampelfarben (grün/gelb/grau), nach Änderungen neu bewertet",
      "def knoten_bild(" in gt and 'punkt="offen" if stand is None else ("gruen" if stand else "gelb")' in quelltext("gui_stil.py")
      and "self.oa_stand_merken(" in gt)
check("Schritt 351: Tag-Editor sagt, ob die Ordner-Angaben schon in den angezeigten Fotos stehen (Soll/Ist)",
      '_te_text("oa_anzeige", "fehlt"' in gt and '_te_text("oa_anzeige", "drin")' in gt)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
