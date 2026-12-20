# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 425 (Code-Durchsicht der Schritte 391-424): verschachtelte Alben (Lauf und „In die Fotos schreiben …“ gleich),
# offene Ordner-Angaben, nachgetragene Fotos in Bericht, Übersicht und Zusammenfassung, nicht lesbare Ordner-Angaben,
# Schließen während des Laufendes. Teil 1 ohne Fenster, Teil 2 mit ECHTEM Fenster (ohne ExifTool).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, csv, json, time, random, threading, tempfile, contextlib, importlib.util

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


paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)                 # Testfenster unsichtbar
    _tl_init = tk.Toplevel.__init__

    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"Ohne Fenster: nur Teil 1 ({e})")
    root = None

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec)
sys.modules["Fotiqueta_kern"] = ft
spec.loader.exec_module(ft)
sys.path.insert(0, paket)
M = sys.modules
OA, A, TE, T, PR, PF, UE, KI, OT, NA = (M[n] for n in (
    "ft_ordnerangaben", "ft_alben", "ft_tageditor", "ft_tags", "ft_protokoll", "ft_problemfotos", "ft_uebersicht", "ft_ki",
    "ft_ort", "ft_nacharbeiten"))
ft.GPS_ZU_ORT_AUFLOESEN = False
ft.EXIFTOOL_MARKER_UEBERSPRINGEN = ft.BEREITS_GETAGGTE_UEBERSPRINGEN = ft.GLEICHES_MODELL_UEBERSPRINGEN = False
ft.PROBLEMBILDER_UEBERSPRINGEN = ft.UNSCHAERFE_HINWEIS = False
ft.SICHERUNG_ERSTELLEN = ft.RECHTSCHREIBPRUEFUNG = False
ft.NUR_VERGLEICHEN = ft.NUR_ANALYSIEREN = False
ft.KI_MIN_TAGS = 3


def lies(name):
    with open(os.path.join(paket, name), encoding="utf-8") as f:
        return f.read()


def alben_meta(pfad, *schluessel, tags=()):
    """Metadaten eines Fotos, das in diesen Alben ist (so, wie Fotiqueta sie schreibt)."""
    m = {"SourceFile": pfad}
    neu = A.alben_listen(dict(m, Subject=list(tags), TagsList=list(tags), HierarchicalSubject=list(tags)), dazu=schluessel)
    for feld, schl in (("XMP:Subject", "Subject"), ("XMP:TagsList", "TagsList"),
                       ("XMP-lr:HierarchicalSubject", "HierarchicalSubject")):
        m[schl] = neu.get(feld, list(tags))
    m["Keywords"] = list(m["Subject"])
    return m


def angewandt(meta, listen):
    """Metadaten nach dem Schreiben der geplanten Felder."""
    m = dict(meta)
    for feld, werte in listen.items():
        m[feld.split(":")[-1]] = list(werte)
    return m


print("1) Verschachtelte Alben: ein weiter verlangtes Unteralbum bleibt - und gilt nicht als offen")
t1 = tempfile.mkdtemp(); u1 = os.path.join(t1, "Strand"); os.makedirs(u1)
p1 = os.path.join(u1, "a.jpg"); open(p1, "wb").write(b"x")
OA.ordner_angaben_speichern(t1, "", alben=["Urlaub"]); OA.ordner_angaben_speichern(u1, "", alben=["Urlaub/Strand"])
OA.ordner_angaben_speichern(t1, "", alben=[])                      # oben herausgenommen
w1 = OA.ordner_angaben_fuer_foto(p1)
check("Ausgangslage: oben „Urlaub“ herausgenommen, unten „Urlaub › Urlaub Strand“ verlangt",
      w1["alben_weg"] == ["Urlaub"] and w1["alben"] == ["Urlaub/Urlaub Strand"], w1)
m_beide = alben_meta(p1, "Urlaub", "Urlaub/Strand")
m_unter = alben_meta(p1, "Urlaub/Strand")
check("Foto mit beiden: „Urlaub“ fehlt noch der Schritt heraus", ft.ordner_angaben_fehlen(m_beide, w1, "")
      and A.alben_weg_im_foto(m_beide, w1["alben_weg"], w1["alben"]) == ["Urlaub"])
check("Foto nur im verlangten Unteralbum: nichts mehr offen (vorher in jedem Lauf „noch herauszunehmen“)",
      not ft.ordner_angaben_fehlen(m_unter, w1, "") and A.alben_weg_im_foto(m_unter, w1["alben_weg"], w1["alben"]) == [])
ft.BILD_ORDNER = t1
ft.ordner_angaben_entfernt_nach_lauf({p1: m_unter}, [{"Vollstaendiger_Pfad": p1, "Status": "Unverändert", "Hinweis": ""}])
check("Nach dem Lauf ist die Merkliste leer", not OA.ordner_angaben_lesen(t1)["alben_entfernt"], OA.ordner_angaben_lesen(t1))

info = {"tags": [], "alben": A.alben_von(m_beide), "personen": [], "gps": False, "ort": {}, "beschreibung": "", "meta": m_beide}
a1 = TE.editor_aenderung_neu()
check("„In die Fotos schreiben …“ nimmt nur „Urlaub“ heraus",
      TE.editor_oa_herausnehmen(info, a1, w1, ["Urlaub"], []) and TE.editor_alben(info, a1) == ["Urlaub/Urlaub Strand"], a1)
nach = angewandt(m_beide, TE.editor_plan(m_beide, a1)["listen"])
check("... und genau das wird geschrieben (vorher verschwand auch das Unteralbum)",
      A.alben_von(nach) == ["Urlaub/Urlaub Strand"] and nach["Subject"] == ["Urlaub", "Urlaub Strand"], nach)
info_u = dict(info, alben=["Urlaub/Urlaub Berge"], meta=alben_meta(p1, "Urlaub/Berge"))
a2 = TE.editor_aenderung_neu()
check("Foto nur im Unteralbum eines herausgenommenen Albums: das Unteralbum geht mit (wie im Lauf)",
      TE.editor_oa_herausnehmen(info_u, a2, {"alben": []}, ["Urlaub"], []) and TE.editor_alben(info_u, a2) == []
      and TE.editor_oa_heraus_betroffen({p1: info_u}, {p1: {"alben": []}}, ["Urlaub"], []) == [p1])
check("Foto nur im verlangten Unteralbum: auch „In die Fotos schreiben …“ hat nichts mehr zu tun",
      TE.editor_oa_heraus_betroffen({p1: dict(info, alben=["Urlaub/Urlaub Strand"])}, {p1: w1}, ["Urlaub"], []) == []
      and TE.editor_oa_betroffen({p1: dict(info, alben=["Urlaub/Urlaub Strand"])}, {}, {p1: w1}) == [])
a3 = TE.editor_aenderung_neu()
TE.editor_album_entfernen(info, a3, "Urlaub"); TE.editor_album_hinzufuegen(info, a3, "Urlaub/Strand")
nach = angewandt(m_beide, TE.editor_plan(m_beide, a3)["listen"])
check("Tag-Editor: „Urlaub“ heraus, Unteralbum wieder hinein - geschrieben wird, was die Vorschau zeigt",
      TE.editor_alben(info, a3) == ["Urlaub/Urlaub Strand"] == A.alben_von(nach), (a3, nach))
fremd = {"SourceFile": p1, "TagsList": ["Album/Urlaub/Strand"], "Subject": ["Strand"]}
info_f = dict(info, alben=A.alben_von(fremd), meta=fremd)
a4 = TE.editor_aenderung_neu()
check("Unteralbum aus einem anderen Programm („Urlaub/Strand“) lässt sich herausnehmen",
      TE.editor_album_entfernen(info_f, a4, "urlaub/strand") and TE.editor_alben(info_f, a4) == []
      and A.alben_von(angewandt(fremd, TE.editor_plan(fremd, a4)["listen"])) == [], a4)

print("2) Zufallstest: Lauf und „In die Fotos schreiben …“ ergeben dieselben Alben")
random.seed(425)
namen = ["Urlaub", "Urlaub/Strand", "Urlaub/Strand/Abend", "Familie", "Familie/Feste", "Dezember"]
unterschiede, offen_danach, faelle = [], [], 0
for _ in range(150):
    wurzel = tempfile.mkdtemp()
    ordner = [wurzel, os.path.join(wurzel, "A"), os.path.join(wurzel, "A", "B"), os.path.join(wurzel, "C")]
    for o in ordner:
        os.makedirs(o, exist_ok=True)
        if random.random() < 0.7:
            da = random.sample(namen, random.randint(0, 3))
            OA.ordner_angaben_speichern(o, "", alben=da, offen=[],
                                        entfernt=[n for n in random.sample(namen, random.randint(0, 2)) if n not in da])
    OA.ordner_angaben_cache_leeren()
    for o in ordner:
        faelle += 1
        p = os.path.join(o, "x.jpg")
        meta = alben_meta(p, *random.sample(namen, random.randint(0, 4)), tags=["Hund"])
        w = OA.ordner_angaben_fuer_foto(p)
        kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {}, "protokoll_pfad": os.path.join(wurzel, "x"), "alt_csv": {}}
        plan = T.plane_tags(meta, [], kx, "x", nur_ordner_angaben=True)
        A.plan_ergaenzen(plan, meta, w["alben"], weg=w["alben_weg"])
        lauf = angewandt(meta, {k: v for k, v in (("XMP:Subject", plan["subject"]), ("XMP:TagsList", plan["tagslist"]),
                                                  ("XMP-lr:HierarchicalSubject", plan["hierarchicalsubject"])) if v is not None})
        inf = dict(info, alben=A.alben_von(meta), tags=["Hund"], meta=meta)
        a = TE.editor_aenderung_neu()
        eigen = OA.ordner_angaben_lesen(wurzel)
        wirk = TE.editor_oa_wirksam([p], wurzel, OA.ordner_angaben_aus_eingabe("", alben=eigen["alben"]))[p]
        TE.editor_oa_herausnehmen(inf, a, wirk, eigen["alben_entfernt"], [])
        TE.editor_oa_vormerken(inf, a, wirk)
        fenster_weg = angewandt(meta, TE.editor_plan(meta, a)["listen"])
        if sorted(A.alben_von(lauf)) != sorted(A.alben_von(fenster_weg)) or \
                sorted(lauf["Subject"]) != sorted(fenster_weg["Subject"]):
            unterschiede.append((w["alben"], w["alben_weg"], A.alben_von(meta), A.alben_von(lauf), A.alben_von(fenster_weg)))
        if ft.ordner_angaben_fehlen(lauf, w, "") or TE.editor_oa_betroffen(
                {p: dict(inf, alben=A.alben_von(fenster_weg))}, {}, {p: wirk}):
            offen_danach.append((w["alben"], w["alben_weg"], A.alben_von(lauf), A.alben_von(fenster_weg)))
check(f"{faelle} Fotos: gleiche Alben und Schlagwörter auf beiden Wegen", not unterschiede, unterschiede[:2])
check("... und danach ist nirgends mehr etwas offen", not offen_danach, offen_danach[:2])

print("3) Fotos, die die KI auslässt: Bericht, Übersicht, Problemfotos")
ORT = {"ort": "Musterdorf", "bundesland": "", "land": "Österreich"}


def ein_foto(angaben=None, antwort=("Eine Bank im Park.", ["Bank"]), meta=None, protokoll=None, **einst):
    """Ein Foto durch verarbeite_bild -> (Zeile, geschriebene Pläne, Anfragen an die KI, Ausgabe)."""
    t = tempfile.mkdtemp(); ft.BILD_ORDNER = t
    p = os.path.join(t, "a.jpg"); open(p, "wb").write(b"x")
    if angaben:
        OA.ordner_angaben_speichern(t, **angaben)
    OA.ordner_angaben_cache_leeren()
    ki, ges = [], []
    ft.analysiere_bild = lambda *a, **k: ki.append(a) or antwort
    ft.ermittle_ortsdaten = lambda lat, lon: dict(ORT)
    ft.schreibe_metadaten = lambda pfad, b, plan, vb, od, **k: ges.append(plan)
    kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {PR.protokoll_schluessel(p): protokoll} if protokoll else {},
          "protokoll_pfad": os.path.join(t, ft.KI_PROTOKOLL_DATEI), "alt_csv": {}}
    vorher = {k: getattr(ft, k) for k in einst}
    for k, v in einst.items():
        setattr(ft, k, v)
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            z = ft.verarbeite_bild(p, dict({"SourceFile": p}, **(meta or {})), "m", "A", kx, 1, 1)
    finally:
        for k, v in vorher.items():
            setattr(ft, k, v)
    return z, ges, ki, out.getvalue()


ANG = {"tags": "Reise", "alben": ["November"]}
z, ges, ki, out = ein_foto(ANG, WENIGE_TAGS_SCHREIBEN=False)
check("Zu wenige KI-Tags: Ordner-Angaben nachgetragen", "Übersprungen" in z["Status"] and OA.ordner_angaben_nachgetragen(z)
      and len(ges) == 1 and "November" in ges[0]["subject"], z)
check("... Beschreibung und Tags der KI stehen weiter im Bericht", z["Neu_Beschreibung"] == "Eine Bank im Park."
      and z["KI_Antwort_Tags"] == "Bank", (z["Neu_Beschreibung"], z["KI_Antwort_Tags"]))
e = PF.eintrag_aus_zeile(z, "2026-12-17 10:00:00")
check("... und in „Problemfotos“ (nicht nur das Album)", e["tags"] == "Bank" and e["beschreibung"] == "Eine Bank im Park.", e)
f = UE.foto_eintrag(dict(z, Vorher_Tags_und_Personen=""), os.path.dirname(z["Vollstaendiger_Pfad"]))
check("Lauf-Übersicht: Album und feste Tags als neu, nicht „unverändert“; Beschreibung bleibt",
      set(f["neu"]) == {"Reise", "November"} and f["nachgetragen"] and not f["beschr_geaendert"]
      and f["nachgetragen"] == "Ordner-Angaben nachgetragen" and f["art"] == "uebersprungen", f)
d = UE.auswerten([z], os.path.join(os.path.dirname(z["Vollstaendiger_Pfad"]), "_Tagging_Auswertung_2026-12-17_10-00-00.csv"))
check("... sie zählen bei den neuen Tags mit", d["neue_tags"] == 2 and [t for t, _ in d["tags"]] == ["November", "Reise"], d["tags"])
check("... und die HTML-Fassung sagt es", '<div class="klein">Ordner-Angaben nachgetragen</div>' in UE.html_text(d))

z, ges, ki, out = ein_foto(ANG, meta={"GPSLatitude": 0, "GPSLongitude": 0}, WENIGE_TAGS_SCHREIBEN=False)
check("GPS 0, 0: der Hinweis steht nur einmal da", z["Hinweis"].count("GPS 0, 0") == 1, z["Hinweis"])
for mit, angaben in (("mit", ANG), ("ohne", None)):
    z, ges, ki, out = ein_foto(angaben, meta={"GPSLatitude": 48.1, "GPSLongitude": 14.2}, GPS_ZU_ORT_AUFLOESEN=True,
                               GPS_ORT_AN_KI=True, WENIGE_TAGS_SCHREIBEN=False)
    check(f"Ort vor der KI, Foto ausgelassen ({mit} Ordner-Angaben): „Ort ermittelt“ nicht ohne Ort",
          z["Ortsdaten_Status"] == "Ort ermittelt" and z["Ermittelter_Ort"] == "Musterdorf"
          and z["Ermitteltes_Land"] == "Österreich", {k: v for k, v in z.items() if "Ort" in k or "Ermittelt" in k})

T.LAUF_FORMEN = {}
merke = []
alt_merke = T.merke_lauf_formen
T.merke_lauf_formen = lambda tags: merke.append(list(tags))
z, ges, ki, out = ein_foto(None, antwort=("Platz.", ["Kirche", "Platz", "Brunnen", "Musterdorf"]),
                           meta={"GPSLatitude": 48.1, "GPSLongitude": 14.2}, GPS_ZU_ORT_AUFLOESEN=True, GPS_ORT_AN_KI=True)
T.merke_lauf_formen = alt_merke
check("Nennt die KI den Ort selbst, ist er trotzdem kein Muster für spätere Tags", merke == [["Kirche", "Platz", "Brunnen"]]
      and "Musterdorf" in ges[0]["subject"], (merke, ges))

t3 = tempfile.mkdtemp()
OA.ordner_angaben_speichern(t3, "", alben=["Dezember"]); OA.ordner_angaben_speichern(t3, "", alben=[])
m3 = alben_meta("x", "Dezember", tags=["Hund"])
z, ges, ki, out = ein_foto({"tags": "", "alben": [], "entfernt": ["Dezember"]}, antwort=("Hund.", ["Wiese", "Ball", "Gras"]), meta=m3)
f = UE.foto_eintrag(z, os.path.dirname(z["Vollstaendiger_Pfad"]))
check("Herausgenommenes Album: in der Lauf-Übersicht unter „entfernt“, nicht mehr unter „nachher“",
      f["weg"] == ["Dezember"] and "Dezember" not in f["nachher"] and "Hund" in f["nachher"], f)

print("4) „Alle bereits getaggten Bilder überspringen“: Ordner-Angaben allein zählen nicht")
m4 = {"Subject": ["Reise", "Musterdorf"], "Keywords": ["Reise", "Musterdorf"], "TagsList": ["Reise"]}
a4 = {"tags": "Reise", "ort": "Musterdorf", "alben": []}
z, ges, ki, out = ein_foto(a4, antwort=("Haus.", ["Haus", "Garten", "Zaun"]), meta=m4, BEREITS_GETAGGTE_UEBERSPRINGEN=True)
check("nur feste Tags und Ort aus den Ordner-Angaben: die KI taggt das Foto", len(ki) == 1 and z["Status"] == "Aktualisiert", z["Status"])
t33 = tempfile.mkdtemp()
OA.ordner_angaben_speichern(t33, "Reise", "Musterdorf")
OA.ordner_angaben_cache_leeren()
p33 = os.path.join(t33, "a.jpg")
check("Schritt 433: „Mit Tags“ zählt reine Ordner-Angaben nicht, eigene Tags und Beschreibung schon",
      [ft._schon_getaggt(p33, m) for m in (m4, {}, dict(m4, Subject=["Reise", "Hund"]), dict(m4, Description="Haus"))]
      == [False, False, True, True])
z, ges, ki, out = ein_foto(a4, meta=dict(m4, Subject=["Reise", "Hund"]), BEREITS_GETAGGTE_UEBERSPRINGEN=True)
check("ein eigener Tag dazu: übersprungen wie bisher", not ki and z["Status"].startswith("Übersprungen (bereits getaggt"), z["Status"])
z, ges, ki, out = ein_foto(a4, meta=dict(m4, Description="Mein Haus"), BEREITS_GETAGGTE_UEBERSPRINGEN=True)
check("eine Beschreibung: übersprungen wie bisher", not ki, z["Status"])
z, ges, ki, out = ein_foto(None, meta=m4, BEREITS_GETAGGTE_UEBERSPRINGEN=True)
check("ohne Ordner-Angaben: übersprungen wie bisher", not ki, z["Status"])
lang = "Österreichische Meisterschaft der Freiwilligen Feuerwehrjugend in Musterdorf"
check("lange feste Tags auch in der gekürzten IPTC-Fassung erkannt", ft.nur_ordner_angaben_im_foto(
    {"Keywords": [M["ft_exiftool"].kuerze_bytes(lang, 64)]}, {"tags": [lang]}))

print("5) Ordner-Angaben nicht lesbar (gesperrt, beschädigt): nichts herausnehmen")
t5 = tempfile.mkdtemp(); p5 = os.path.join(t5, "a.jpg")
OA.ordner_angaben_speichern(t5, "Reise", alben=["November"])
echt_load, versuche = json.load, []


def gesperrt(anzahl):
    def lade(f, *a, **k):
        versuche.append(1)
        if len(versuche) <= anzahl:
            raise PermissionError(13, "Zugriff verweigert")
        return echt_load(f, *a, **k)
    return lade


OA.json.load = gesperrt(2)
try:
    a5 = OA.ordner_angaben_lesen(t5)
    check("kurz gesperrt: beim dritten Versuch gelesen", a5["tags"] == ["Reise"] and not a5.get("unlesbar"), a5)
    versuche.clear(); OA.json.load = gesperrt(99); OA.ordner_angaben_cache_leeren()
    w5 = OA.ordner_angaben_fuer_foto(p5)
    check("länger gesperrt: als unlesbar gekennzeichnet, nicht als „keine Angaben“", w5["tags"] == []
          and w5.get("unlesbar", "").endswith(OA.ORDNER_ANGABEN_DATEI), w5)
finally:
    OA.json.load = echt_load
check("... und nicht für den Rest des Laufs gemerkt", OA.ordner_angaben_fuer_foto(p5)["tags"] == ["Reise"])
alt_lesen = OA.ordner_angaben_lesen
leer = {"tags": [], "ort": "", "bundesland": "", "land": "", "alben": [], "alben_entfernt": []}
OA.ordner_angaben_lesen = lambda o: dict(leer, unlesbar="Zugriff verweigert")
try:
    z, ges, ki, out = ein_foto(None, meta={"Subject": ["Reise"]},
                               protokoll={"subject": [], "tagslist": [], "status": "done", "feste": ["Reise"]})
finally:
    OA.ordner_angaben_lesen = alt_lesen
check("im Lauf: Foto bleibt, wie es ist (vorher fiel der feste Tag heraus)", not ges and not ki
      and z["Status"].startswith("Fehler Bild: Ordner-Angaben nicht lesbar"), (z["Status"], ges))
check("... zählt nicht als KI-Fehler und steht in „Bitte ansehen“", z["Status"].startswith("Fehler Bild")
      and M["ft_bildpruefung"].grund_zum_ansehen(z))
with open(os.path.join(t5, OA.ORDNER_ANGABEN_DATEI), "w", encoding="utf-8") as fh:
    fh.write("{kaputt")
gelesen, meldungen = [], []
alt_lies_alle, ft.BILD_ORDNER = ft.lese_alle_metadaten, t5
ft.lese_alle_metadaten = lambda o: gelesen.append(o) or {}
AUS = M["ft_ausgabe"]
AUS.HOERER = lambda text, kennung: meldungen.append((text, kennung))
try:
    with contextlib.redirect_stdout(io.StringIO()):
        ft._lauf()
        geschrieben = list(gelesen)
        ft.NUR_VERGLEICHEN = True
        ft._lauf()
finally:
    AUS.HOERER, ft.NUR_VERGLEICHEN, ft.lese_alle_metadaten = None, False, alt_lies_alle
check("Beschädigte Datei: ein schreibender Lauf startet nicht und sagt warum", not geschrieben and meldungen
      and meldungen[0][1].get("art") == "abbruch" and os.path.basename(t5) in meldungen[0][0], meldungen)
check("... ein Vergleichslauf schon, mit Hinweis", gelesen == [t5] and len(meldungen) >= 2
      and meldungen[1][1].get("stufe") == "warnung" and meldungen[1][1].get("art") is None, meldungen)

print("6) Nach dem Lauf: Zahlen und Meldung")
import gui_texte
teile, warnen = gui_texte.zusammenfassung_teile({"ergebnis": "Übersprungen: 3", "nachgetragen": 3}, "normal", True, "5 s")
arten = {a for a, _ in teile}
check("nur Ordner-Angaben geschrieben: nicht „Es wurde kein Foto verändert“", ("nachgetragen", "3 Fotos ohne neue KI-Tags haben "
      "die Ordner-Angaben bekommen.") in teile and "sicherung" in arten and "modus" not in arten, teile)
teile, _ = gui_texte.zusammenfassung_teile({"ergebnis": "Übersprungen: 3"}, "normal", True, "5 s")
check("wirklich nichts geschrieben: steht weiter da", any(a == "modus" for a, _ in teile), teile)
n = UE._nacht_zusammenfassung({"info": {"ergebnis": "Verglichen: 10 Fotos", "ergebnis_ganz": True, "fehler": 0, "x": True},
                               "modus": "vergleich"})
check("Nach dem Herunterfahren: „Verglichen: 10 Fotos“ ohne „Ergebnis:“ davor", n["info"].get("ergebnis_ganz") is True
      and "x" not in n["info"] and ("ergebnis", "Verglichen: 10 Fotos") in gui_texte.zusammenfassung_teile(n["info"], "vergleich", True)[0], n)
t6 = tempfile.mkdtemp()
with open(os.path.join(t6, "_Tagging_Auswertung_2026-12-16_10-00-00.csv"), "w", encoding="utf-8-sig", newline="") as fh:
    schreiber = csv.writer(fh, delimiter=";")
    schreiber.writerow(["Status", "Ordner", "Dateiname", "Vollstaendiger_Pfad", "Hinweis"])
    schreiber.writerow(["Übersprungen (zu dunkel)", ".", "a.jpg", os.path.join(t6, "a.jpg"),
                        "Feste Tags aus Ordner-Angaben: Reise; Ordner-Angaben nachgetragen (ohne KI)"])
ft.BILD_ORDNER = t6
check("Feste Tags nachgetragener Fotos auch aus alten Berichten bekannt", PR.rekonstruiere_alte_feste(t6) == {"a.jpg": ["Reise"]},
      PR.rekonstruiere_alte_feste(t6))
teile6 = gui_texte.ordner_angaben_hinweis_start(t1 if OA.ordner_angaben_lesen(t1)["alben"] else u1)
check("Start-Rückfrage zeigt Alben lesbar („Urlaub › Urlaub Strand“)", "Urlaub › Urlaub Strand" in teile6, teile6)
w6 = os.path.join(tempfile.mkdtemp(), "2026", "12"); os.makedirs(w6)
ziele, wid = NA.datumsziele(w6, {"ordner": w6, "datei": "IMG_20261205_101010.jpg", "grund": "Aufnahmedatum passt nicht zum Ordner (2026-12-04)"})
check("Datumsordner als Bilderordner: gleiches Ziel aus Name und Aufnahme ist kein Widerspruch", len(ziele) <= 1 and not wid, ziele)

print("7) „In die Fotos schreiben …“ mit festen Tags: KI-Tags bleiben KI-Tags (wie im Lauf)")
t7a = tempfile.mkdtemp(); ft.BILD_ORDNER = t7a
pa, pb = os.path.join(t7a, "a.jpg"), os.path.join(t7a, "b.jpg")
for p in (pa, pb):
    open(p, "wb").write(b"x")
datei = {pa: {"SourceFile": pa, "Subject": ["Haus", "Garten", "Baum"], "Keywords": ["Haus", "Garten", "Baum"],
              "TagsList": ["Natur/Baum", "KI-Tags/Haus", "KI-Tags/Garten"]},
         pb: {"SourceFile": pb, "Subject": ["Reise"], "TagsList": ["Ereignisse/Reise"]}}
prot = os.path.join(t7a, ft.KI_PROTOKOLL_DATEI)
ki_alt = {"subject": ["Haus", "Garten"], "tagslist": ["KI-Tags/Haus", "KI-Tags/Garten"], "status": "done", "modell": "m1",
          "feste": ["Alt"]}
with open(prot, "w", encoding="utf-8") as fh:
    json.dump({PR.protokoll_schluessel(pa): ki_alt}, fh)
EX = M["ft_exiftool"]
echt = TE.editor_lies_foto, EX.schreibe_mit_exiftool
TE.editor_lies_foto = lambda p: dict(datei[p])
EX.schreibe_mit_exiftool = lambda args, pfad, **k: None
infos7 = {p: TE.editor_info(datei[p]) for p in datei}


def fenster_schreibt(**k):
    aend = {}
    for p in datei:
        a = TE.editor_aenderung_neu()
        TE.editor_oa_vormerken(infos7[p], a, {"tags": ["Reise"], "alben": []})
        aend[p] = a
    with contextlib.redirect_stdout(io.StringIO()):
        erg = TE.editor_schreiben(t7a, aend, infos7, fortschritt=None, abbruch=lambda: False, **k)
    return erg, PR.lade_ki_protokoll(prot)


try:
    erg, danach = fenster_schreibt(feste={pa: ["Reise"], pb: ["Reise"]})
    e7 = danach[PR.protokoll_schluessel(pa)]
    check("KI-Tags des alten Modells bleiben bekannt (vorher galten sie als eigene und wurden nie mehr ersetzt)",
          erg[:2] == (1, 0) and e7["subject"] == ["Haus", "Garten"] and e7["tagslist"] == ki_alt["tagslist"]
          and e7["modell"] == "m1", (erg, e7))
    check("... der feste Tag ist als solcher gemerkt, samt Pfad in der TagsList; ein nicht mehr vorhandener fällt weg",
          e7["feste"] == ["Reise"] and e7.get("feste_tl") == ["Ereignisse/Reise"], e7)
    erg, danach = fenster_schreibt()
    check("Tag-Editor selbst unverändert: von Hand geänderte Fotos gelten als eigene Tags",
          danach[PR.protokoll_schluessel(pa)]["subject"] == [], danach)
finally:
    TE.editor_lies_foto, EX.schreibe_mit_exiftool = echt
kx = {"vokabular_map": {}, "hierarchie": {}, "protokoll": {"a": {"subject": ["Strand", "Meer"], "tagslist": [], "status": "done"}},
      "protokoll_pfad": prot, "alt_csv": {}}
plan = T.plane_tags({"Subject": ["Strand", "Meer"]}, ["Boot"], kx, "a", feste=["Strand"])
check("Früherer KI-Tag, der jetzt fester Tag ist, steht nicht unter „entfernt“", plan["entfernt"] == ["Meer"]
      and "Strand" in plan["subject"], (plan["entfernt"], plan["subject"]))

t7b = tempfile.mkdtemp(); u7b = os.path.join(t7b, "12"); os.makedirs(u7b)
p7b = os.path.join(u7b, "a.jpg"); open(p7b, "wb").write(b"x")
OA.ordner_angaben_speichern(t7b, "Familie", "Musterdorf", "", "", offen=[])
OA.ordner_angaben_speichern(u7b, "Advent", "Musterstadt", "", "", alben=["Dezember"], offen=[])
check("Ausgangslage: oben und unten eigene Angaben, nichts offen", not OA.ordner_angaben_offen(t7b) and not OA.ordner_angaben_offen(u7b))
OA.ordner_angaben_speichern(u7b, "", "", "", "", alben=["Dezember"])
check("Unterordner ohne eigene Tags und Ort: dort gelten wieder die von oben - oben als offen gemerkt (gelbes „!“)",
      sorted(OA.ordner_angaben_lesen(t7b).get("offen", [])) == ["ort", "tags"] and not OA.ordner_angaben_offen(u7b),
      OA.ordner_angaben_lesen(t7b))
OA.ordner_angaben_stand_merken(t7b, [p7b], [])
check("... stehen sie in den Fotos: erledigt", not OA.ordner_angaben_offen(t7b))
OA.ordner_angaben_album_umbenennen(t7b, "Dezember", "Advent", speichern=True)
check("Album umbenannt: das alte gilt zunächst als herauszunehmen", OA.ordner_angaben_lesen(u7b)["alben_entfernt"] == ["Dezember"])
OA.ordner_angaben_stand_merken(t7b, [p7b], [])
check("... steht es in keinem gelesenen Foto mehr, ist auch das erledigt (vorher blieb das „!“ bis zum nächsten Lauf)",
      not OA.ordner_angaben_offen(u7b) and OA.ordner_angaben_lesen(u7b)["alben"] == ["Advent"], OA.ordner_angaben_lesen(u7b))

if root is None:
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    sys.exit(1 if fail else 0)

print("8) Mit Fenster: Tag-Editor - ein ungelesener Ordner gilt nie als erledigt")
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec)
gspec.loader.exec_module(gui)
D, S = M["gui_dialoge"], M["gui_stil"]
# Ohne mainloop: räumt ein Hintergrund-Thread (Garbage Collector) Tk-Schriften geschlossener Fenster auf, wartet er je
# Schrift 1 s auf die Fensterschleife - Lesen dauerte so manchmal 10 s. Darum hier abschalten.
import gc
gc.disable()
OA, A, TE = M["ft_ordnerangaben"], M["ft_alben"], M["ft_tageditor"]
gui.lade_modelle = lambda url: []
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: print("showerror", a[1:])
gui.messagebox.askyesno = lambda *a, **k: True
t7 = tempfile.mkdtemp()
b7 = os.path.join(t7, "Bilder"); o_a, o_b = os.path.join(b7, "A"), os.path.join(b7, "B")
os.makedirs(o_a); os.makedirs(o_b)
fotos7 = [os.path.join(o_a, f"a{i}.jpg") for i in range(3)] + [os.path.join(o_b, "b.jpg")]
for p in fotos7:
    open(p, "wb").write(b"x")
metas = {p: {"SourceFile": p} for p in fotos7}


def dateien(ordner, mit_unter=False, abbruch=None, fortschritt=None):
    o = os.path.normcase(os.path.abspath(ordner))
    return [p for p in fotos7 if os.path.normcase(os.path.dirname(p)) == o
            or (mit_unter and os.path.normcase(p).startswith(o + os.sep))]


TE.editor_dateien = dateien
TE.editor_lies_dateien = lambda pfade, abbruch=None, fortschritt=None, paket=None: {p: TE.editor_info(metas[p]) for p in pfade}
pf7 = os.path.join(t7, "gui.json")
with open(pf7, "w", encoding="utf-8") as fh:
    json.dump({"BILD_ORDNER": b7, "SICHERUNG_ORDNER": os.path.join(t7, "Sicherung")}, fh)
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf7)


def warte(bed=lambda: False, sek=10.0):
    ende = time.time() + sek
    while time.time() < ende:
        root.update()
        if bed():
            return True
        time.sleep(0.02)
    return False


warte(sek=1)
OA.ordner_angaben_speichern(o_b, "", alben=["Advent"])
te = app.tageditor_oeffnen(ordner=b7)
te.mit_unter.set(False)
warte(lambda: not te.liest and bool(getattr(te, "ordner_anzahl", None)))
te.unter_einfuegen(next(iter(te.pfad_von)))


def gleich(a, b):
    return os.path.normcase(a) == os.path.normcase(b)


def waehle(ordner):
    k = next(k for k, p in te.pfad_von.items() if gleich(p, ordner))
    te.baum.selection_set(k); te.baum.focus(k)


waehle(o_a)
warte(lambda: gleich(te.ordner, o_a) and not te.liest and len(te.reihenfolge) == 3)
check("Ausgangslage: Ordner A (3 Fotos) gelesen, in B (1 Foto) sind die Angaben offen",
      len(te.reihenfolge) == 3 and OA.ordner_angaben_lesen(o_b).get("offen") == ["alben"])
echt_neu, te.neu_laden = te.neu_laden, lambda *a, **k: None       # Einlesen von B noch nicht begonnen
waehle(o_b); warte(lambda: gleich(te.ordner, o_b), 5); warte(sek=0.3)
check("Klick auf Ordner B: noch nichts gelesen, also weiter offen (vorher verschwand das gelbe „!“)",
      gleich(te.ordner, o_b) and OA.ordner_angaben_lesen(o_b).get("offen") == ["alben"] and OA.ordner_angaben_stand(o_b) is None,
      (OA.ordner_angaben_lesen(o_b), OA.ordner_angaben_stand(o_b)))
te.neu_laden = echt_neu
te.neu_laden(); warte(lambda: not te.liest and len(te.reihenfolge) == 1); warte(sek=0.2)
check("... nach dem Einlesen: Album fehlt im Foto, Punkt gelb", OA.ordner_angaben_stand(o_b) is False)
a7 = te.aend(fotos7[3]); TE.editor_album_hinzufuegen(te.fotos[fotos7[3]], a7, "Advent")
te.oa_laden()
check("nur vorgemerkt, noch nicht geschrieben: bleibt offen", OA.ordner_angaben_stand(o_b) is False
      and OA.ordner_angaben_lesen(o_b).get("offen") == ["alben"], OA.ordner_angaben_lesen(o_b))
metas[fotos7[3]] = alben_meta(fotos7[3], "Advent")
te.aenderung = {}
te.neu_laden(); warte(lambda: not te.liest and len(te.reihenfolge) == 1); warte(sek=0.2)
check("steht es in der Datei: erledigt", OA.ordner_angaben_stand(o_b) is True and not OA.ordner_angaben_offen(o_b))
te.zerstoeren()
warte(sek=0.2)

print("9) Mit Fenster: „In die Fotos schreiben …“")
meldungen8, fragen8, geschrieben8 = [], [], []
dreifach = [None]
D.waehle_knopf = lambda eltern, text, optionen, **k: (meldungen8.append(text), optionen[-1][1])[1]
D.rueckfrage = lambda *a, **k: (fragen8.append(a), True)[1]
D.dreifach_frage = lambda *a, **k: (fragen8.append(a), dreifach[0])[1]


def schreiben_attrappe(ordner, aend, infos, art=None, **k):
    anzahl = 0
    for p, a in aend.items():
        if TE.editor_leer(a):
            continue
        metas[p] = angewandt(metas[p], TE.editor_plan(metas[p], a)["listen"])
        geschrieben8.append(p); anzahl += 1
    return anzahl, 0, True


TE.editor_schreiben = schreiben_attrappe


def in_fotos():
    meldungen8.clear(); fragen8.clear(); geschrieben8.clear()
    app.ordner_angaben_in_fotos(app.ordner_angaben_knoepfe["in_fotos"])
    warte(lambda: bool(meldungen8) or (fragen8 and dreifach[0] is True), 15)
    warte(lambda: not app.lauf.laeuft(), 10)
    warte(sek=0.4)


for o in (b7, o_a, o_b):
    OA.ordner_angaben_speichern(o, "", alben=[], entfernt=[], offen=[])
metas[fotos7[0]] = alben_meta(fotos7[0], "Dezember")
OA.ordner_angaben_speichern(o_a, "", alben=["Dezember"], offen=[]); OA.ordner_angaben_speichern(o_a, "", alben=[])
OA.ordner_angaben_stand_leeren()
app.ordner_angaben_oeffnen(b7); warte(sek=0.5)
OA.ordner_angaben_speichern(b7, "Reise", alben=[])
app.ordner_angaben_knoepfe["laden"]()
check("Ausgangslage: „Dezember“ im UNTERordner A herausgenommen, steht noch in einem Foto",
      OA.ordner_angaben_lesen(o_a)["alben_entfernt"] == ["Dezember"] and OA.ordner_angaben_offen(o_a))
in_fotos()
check("Schreiben im Oberordner nimmt es auch dort heraus (vorher „In 1 Foto schreiben“, geschrieben 0, „!“ blieb)",
      A.alben_von(metas[fotos7[0]]) == [] and all("Reise" in metas[p]["Subject"] for p in fotos7), metas[fotos7[0]])
check("... die Rückfrage nennt das Album", any("Dezember" in str(t) for f in fragen8 for art, t in f[2] if art == "ansehen"), fragen8)
check("... danach ist nichts mehr offen", not OA.ordner_angaben_offen(b7) and not OA.ordner_angaben_offen(o_a)
      and not OA.ordner_angaben_entfernte_unter(b7), (OA.ordner_angaben_lesen(b7), OA.ordner_angaben_lesen(o_a)))

werte = app.ordner_angaben_werte
werte["tags"].set("Reise, Hund")
for p in fotos7:
    metas[p] = dict(metas[p], Subject=metas[p]["Subject"] + ["Hund"], Keywords=metas[p].get("Keywords", []) + ["Hund"],
                    TagsList=metas[p].get("TagsList", []) + ["Hund"])
in_fotos()
check("Neue Angabe steht schon in allen Fotos: gespeichert und nicht „offen“ (vorher blieb das gelbe „!“)",
      OA.ordner_angaben_lesen(b7)["tags"] == ["Reise", "Hund"] and not OA.ordner_angaben_offen(b7) and not geschrieben8
      and OA.ordner_angaben_stand(b7) is True, (OA.ordner_angaben_lesen(b7), meldungen8))

werte["tags"].set("Reise, Hund, Falsch")
OA.ordner_angaben_speichern(b7, "Reise, Katze", alben=[], offen=[])       # inzwischen an anderer Stelle geändert
dreifach[0] = True                                                          # „Gespeicherten Stand übernehmen“
in_fotos()
check("Anderswo geändert, gespeicherter Stand übernommen: die verworfene Eingabe kommt nicht in die Fotos",
      not geschrieben8 and OA.ordner_angaben_lesen(b7)["tags"] == ["Reise", "Katze"]
      and werte["tags"].get() == "Reise, Katze", (geschrieben8, OA.ordner_angaben_lesen(b7), werte["tags"].get()))
dreifach[0] = None

echt_liste, gesucht = OA.ordner_angaben_liste, []
app.ordner_angaben_dialog.destroy(); warte(sek=0.2)
OA.ordner_angaben_liste = lambda w: gesucht.append(threading.current_thread() is threading.main_thread()) or echt_liste(w)
app.ordner_angaben_punkte_auffrischen()
OA.ordner_angaben_liste = echt_liste
check("Fenster zu: kein Durchsuchen des Bilderordners im Vordergrund", not any(gesucht), gesucht)

print("10) Mit Fenster: Schließen, Meldungen, Eingabefenster, Seite „Alben“")
laeuft, geplant = [True], []
echt_laeuft, echt_after = app.lauf.laeuft, app.root.after
app.lauf.laeuft = lambda: laeuft[0]
# Schritt 482: die Frage kommt jetzt als Rückfrage im Stil des Programms (gui_dialoge.rueckfrage)
echt_rueckfrage = gui.gui_dialoge.rueckfrage
gui.gui_dialoge.rueckfrage = lambda *a, **k: (laeuft.__setitem__(0, False), True)[1]    # Lauf endet, während gefragt wird
app.root.after = lambda ms, f=None, *a: geplant.append(f)
app.schliessen_nach_ende = False
app.beim_schliessen()
app.root.after, app.lauf.laeuft = echt_after, echt_laeuft
gui.gui_dialoge.rueckfrage = echt_rueckfrage
check("Lauf endet während der Frage „stoppen und schließen?“: gleich schließen, nicht erst nach der nächsten Aufgabe",
      not app.schliessen_nach_ende and geplant == [app.beim_schliessen], (app.schliessen_nach_ende, geplant))
f9 = tk.Toplevel(root); f9.geometry("200x100"); f9.update()
sichtbar = D._eltern_fenster(f9) is f9
f9.withdraw(); f9.update()
versteckt = D._eltern_fenster(f9)
f9.destroy()
check("Meldung nie an einem versteckten oder geschlossenen Fenster", sichtbar and versteckt is not f9
      and D._eltern_fenster(f9) is not f9, (sichtbar, versteckt))


def ausfuellen():
    w = [x for x in fenster.winfo_children() if isinstance(x, tk.Toplevel)][-1]
    alle = []

    def sammle(x):
        for k in x.winfo_children():
            alle.append(k); sammle(k)
    sammle(w)
    knoepfe = [k for k in alle if k.winfo_class() == "TButton"]
    gesehen.append(str(knoepfe[0].cget("state")))
    feld = next(k for k in alle if k.winfo_class() == "TEntry")
    feld.insert(0, "  Mia   Max "); root.update()
    gesehen.append(str(knoepfe[0].cget("state")))
    gesehen.append([str(k.cget("text")) for k in knoepfe])
    knoepfe[0].invoke()


gesehen = []
fenster.after(300, ausfuellen)
notaus = fenster.after(15000, lambda: [x.destroy() for x in fenster.winfo_children() if isinstance(x, tk.Toplevel)])
name = S.namen_fragen(fenster, "Neuer Name", "", "Name der Person:", "", "Zuweisen", lambda t: " ".join(t.split()) or None)
fenster.after_cancel(notaus)
check("Neuer Name im Programmstil: Knopf erst mit Text, Leerzeichen bereinigt", name == "Mia Max"
      and gesehen[:2] == ["disabled", "normal"] and gesehen[2] == ["Zuweisen", "Abbrechen"], (name, gesehen))
pb = lies("Fotiqueta.py").split("def programm_beenden():", 1)[1]
check("Beenden: Fensterreste im Hauptthread aufgeräumt, bevor auf schreibende Threads gewartet wird",
      0 < pb.find("gc.collect()") < pb.find("t.join(timeout=SCHREIB_THREAD_WARTEN)"))
check("kein Windows-Eingabefenster mit „OK/Cancel“ mehr", not [n for n in os.listdir(paket) if n.startswith("gui_")
      and n.endswith(".py") and "simpledialog" in lies(n)])
eintraege = [(f"{i:02d}", ["Album %d" % i]) for i in range(1, 12)]
app.alben_liste_zeigen(eintraege, [("11", ["Alt"])])
tabelle = next(w for w in app.alben_liste_rahmen.winfo_children() if w.grid_slaves(row=0, column=1))
erste = tabelle.grid_slaves(row=0, column=1)[0].cget("text")
check("Seite „Alben“: der Ordner mit der offenen Änderung steht oben (die Liste zeigt nur die ersten)", erste == "11", erste)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
