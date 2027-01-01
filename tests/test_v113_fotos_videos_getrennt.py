# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 465 (Nutzer 18.12.2026: „Wir sollten zwischen Fotos und Videos klar unterscheiden“): „Nacharbeiten“ zeigt
# doppelte Fotos und doppelte Videos als zwei eigene Stämme, bei Videos „Video“ statt „Foto“, „▶ Video“ statt „keine
# Vorschau möglich“ und die Länge; „Warum steht das hier?“ je Herkunft (Duplikate suchen / Ordnerstruktur bauen) und
# Art; die Quellzeile nennt „Duplikate suchen“ statt „Noch keine Listen …“.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, io, json, gc, tempfile, importlib.util, contextlib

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
    print("ÜBERSPRUNGEN: Pillow fehlt"); sys.exit(0)
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_sprache as SP

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

def lade(kuerzel):
    with open(os.path.join(paket, "sprachen", kuerzel, "nacharbeiten.json"), encoding="utf-8-sig") as f:
        return json.load(f)

N = sys.modules["ft_nacharbeiten"]
DBM = sys.modules["dateinamen_bereinigen"]
FXM = sys.modules["ft_exiftool"]
DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()
_alt_run = FXM.run_exiftool
laengen_aufrufe = []
def falsches_exiftool(args, **k):
    if "-Duration" in args:
        laengen_aufrufe.append(args[-1])
        return types.SimpleNamespace(stdout=json.dumps([{"SourceFile": args[-1], "Duration": 7.4}]), returncode=0)
    return types.SimpleNamespace(stdout="[]", returncode=0)
FXM.run_exiftool = falsches_exiftool

print("1) Texte in allen drei Sprachen")
texte = {k: lade(k) for k in ("de", "en", "es")}
for k, d in texte.items():
    check(f"{k}: drei neue Erklärungen", all(d["warum"].get(s) for s in ("duplikat_video", "duplikat_suche",
                                                                         "duplikat_suche_video")))
    check(f"{k}: Stamm „Doppelte Videos“ mit Filtername wie „Duplikate“",
          len(d["gruppen"].get("duplikat_video", [])) == 2
          and d["gruppen"]["duplikat_video"][1] == d["gruppen"]["duplikat"][1])
    f = d["fenster"]
    check(f"{k}: video, video_vorschau, dauer, quelle_duplikate, quelle_beide",
          all(f.get(s) for s in ("video", "video_vorschau", "dauer", "quelle_duplikate", "quelle_beide"))
          and "{dauer}" in f["dauer"] and "{zeit}" in f["quelle_duplikate"]
          and "{zeit}" in f["quelle_beide"] and "{zeit2}" in f["quelle_beide"])
    check(f"{k}: Video-Texte sprechen nicht von Fotos", not any(w in (d["warum"]["duplikat_video"]
                                                                       + d["warum"]["duplikat_suche_video"]).lower()
                                                                 for w in ("foto", "photo")))
check("de: Tastenzeile ohne „Bild“", "Bild" not in texte["de"]["fenster"]["tasten"], texte["de"]["fenster"]["tasten"])
# Schritt 521 (Nutzer 28.12.2026: „Doppelte ‚Fotos‘ suchen, wenn Videos auch gesucht werden?“): „Ordner prüfen“ vergleicht
# Fotos UND Videos - alle Texte dazu nennen beide
for _sp, _video in (("de", "Videos"), ("en", "videos"), ("es", "vídeos")):
    _ordner = os.path.join(os.path.dirname(os.path.abspath(SKRIPT)), "sprachen", _sp)
    _p = json.load(open(os.path.join(_ordner, "seite_pruefen.json"), encoding="utf-8"))
    _s = json.load(open(os.path.join(_ordner, "stil.json"), encoding="utf-8"))
    _t = [_p["was"]["punkt1"], _p["lauf"]["doppelte"], _p["lauf"]["doppelte_stand"], _p["punkte"]["doppelt"]["ok"]]
    check(f"{_sp}: „Ordner prüfen“ nennt bei Doppelten Fotos und Videos", all(_video in x for x in _t), _t)
    check(f"{_sp}: … und „von … möglichen Duplikaten“ wie bei „Duplikate suchen“ (Schritt 469)",
          {"de": "möglichen Duplikaten", "en": "possible duplicates", "es": "posibles duplicados"}[_sp]
          in _p["lauf"]["doppelte_stand"], _p["lauf"]["doppelte_stand"])
    check(f"{_sp}: … auch der Untertitel der Seite", _video in json.dumps(_s, ensure_ascii=False).split("pruefen", 1)[1][:260])
check("de: Stämme heißen „Doppelte Fotos“ / „Doppelte Videos“",
      texte["de"]["gruppen"]["duplikat"][0].startswith("Doppelte Fotos")
      and texte["de"]["gruppen"]["duplikat_video"][0].startswith("Doppelte Videos"))

print("2) Logik (ft_nacharbeiten)")
for name, soll in (("clip.mp4", True), ("CLIP.MOV", True), ("x.m2ts", True), ("IMG_1.jpg", False), ("a.heic", False),
                   ("", False), (None, False)):
    check(f"ist_video({name!r}) = {soll}", N.ist_video(name) == soll)
check("anzeige_gruppe: Video-Duplikat", N.anzeige_gruppe({"gruppe": "duplikat", "pfad": "a.mp4"}) == "duplikat_video")
check("anzeige_gruppe: Foto-Duplikat bleibt", N.anzeige_gruppe({"gruppe": "duplikat", "pfad": "a.jpg"}) == "duplikat")
check("anzeige_gruppe: andere Gruppen unverändert, auch mit Video",
      N.anzeige_gruppe({"gruppe": "live", "pfad": "a.mov"}) == "live")
w = texte["de"]["warum"]
for e, schl in (({"pfad": "a.jpg"}, "duplikat"), ({"pfad": "a.mp4"}, "duplikat_video"),
                ({"pfad": "a.jpg", "herkunft": "suche"}, "duplikat_suche"),
                ({"pfad": "a.mp4", "herkunft": "suche"}, "duplikat_suche_video")):
    check(f"duplikat_warum → {schl}", N.duplikat_warum(e) == w[schl], N.duplikat_warum(e))
for sek, soll in ((0, "0:00"), (7.4, "0:07"), (59.6, "1:00"), (754, "12:34"), (3723, "1:02:03")):
    check(f"Länge {sek} s → {soll}", N.video_laenge_text(sek) == soll, N.video_laenge_text(sek))
check("video_laenge über ExifTool (Zahl)", N.video_laenge("x.mp4") == 7.4)
FXM.run_exiftool = lambda a, **k: (_ for _ in ()).throw(OSError("kein ExifTool"))
check("video_laenge: ExifTool fehlt → None", N.video_laenge("x.mp4") is None)
FXM.run_exiftool = lambda a, **k: types.SimpleNamespace(stdout='[{"SourceFile": "x"}]', returncode=0)
check("video_laenge: kein Wert → None", N.video_laenge("x.mp4") is None)
FXM.run_exiftool = lambda a, **k: types.SimpleNamespace(stdout='[{"Duration": "kaputt"}]', returncode=0)
check("video_laenge: kein Zahlwert → None", N.video_laenge("x.mp4") is None)
FXM.run_exiftool = falsches_exiftool

basis = tempfile.mkdtemp()
wurzel = os.path.join(basis, "Videos")
a, b = os.path.join(wurzel, "Urlaub"), os.path.join(wurzel, "Urlaub", "Videos")
os.makedirs(b)
Image.new("RGB", (40, 30), (10, 120, 200)).save(os.path.join(a, "IMG_1.jpg"))
with open(os.path.join(a, "IMG_1.jpg"), "rb") as f:
    jpg = f.read()
for p, inhalt in ((os.path.join(b, "IMG_1.jpg"), jpg), (os.path.join(a, "VID_1.mp4"), b"V" * 3000),
                  (os.path.join(b, "VID_1.mp4"), b"V" * 3000), (os.path.join(a, "VID_2.mp4"), b"W" * 2000),
                  (os.path.join(b, "VID_2.mp4"), b"W" * 2000)):
    with open(p, "wb") as f:
        f.write(inhalt)
with contextlib.redirect_stdout(io.StringIO()):
    erg = N.suche_duplikate(wurzel, ueber_ordner=True)
check("Duplikat-Suche findet 1 Foto + 2 Videos", erg and erg["dateien"] == 3, erg)
ein = N.lade_eintraege(wurzel)
check("Einträge aus „Duplikate suchen“ tragen herkunft „suche“",
      ein and all(e.get("herkunft") == "suche" for e in ein), ein)
check("Gruppe bleibt „duplikat“ (Filter, Schild), Anzeige getrennt",
      all(e["gruppe"] == "duplikat" for e in ein)
      and sorted(N.anzeige_gruppe(e) for e in ein) == ["duplikat", "duplikat_video", "duplikat_video"],
      [(e["datei"], N.anzeige_gruppe(e)) for e in ein])
st = N.stand(wurzel)
check("Schild der Seite zählt weiter alle 3 als Duplikate", st and st["gruppen"] == {"duplikat": 3}, st)

print("3) Fenster „Nacharbeiten“")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    FXM.run_exiftool = _alt_run
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen"); sys.exit(1 if fail else 0)
gc.disable()                                      # Fallstrick Schritt 425: Tk-Schriften im Hintergrund-Thread
os.environ["APPDATA"] = tempfile.mkdtemp()
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
meldungen = []
gui.messagebox.showinfo = lambda *a, **k: meldungen.append(("INFO", a[1] if len(a) > 1 else ""))
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = gui.messagebox.showinfo
pf = os.path.join(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()
N = sys.modules["ft_nacharbeiten"]
sys.modules["dateinamen_bereinigen"].PROTOKOLL_WURZEL = DBM.PROTOKOLL_WURZEL
sys.modules["ft_exiftool"].run_exiftool = falsches_exiftool
with contextlib.redirect_stdout(io.StringIO()):     # die Oberfläche hat ihre eigenen Module geladen
    N.suche_duplikate(wurzel, ueber_ordner=True)
app.vars["BILD_ORDNER"].set(wurzel)
nf = app.nacharbeiten_oeffnen()
check("Fenster öffnet sich mit nur „Duplikate suchen“", nf is not None, meldungen)
nf.fenster.withdraw(); nf.fenster.update()
F = texte["de"]["fenster"]
check("Quellzeile nennt „Duplikate suchen“ statt „Noch keine Listen“",
      nf.quelle.cget("text").startswith("Aus „Duplikate suchen“") and "Noch keine Listen" not in nf.quelle.cget("text"),
      nf.quelle.cget("text"))
stamm = [nf.baum.item(i, "text") for i in nf.baum.get_children("")]
check("Zwei Stämme: „Doppelte Fotos (1)“ und „Doppelte Videos (2)“",
      stamm == ["Doppelte Fotos – gleich wie eine andere Datei (1)", "Doppelte Videos – gleich wie eine andere Datei (2)"],
      stamm)
check("Ein Filter „Duplikate (3)“", nf.filter_knoepfe["duplikat"].cget("text") == "Duplikate (3)",
      nf.filter_knoepfe["duplikat"].cget("text"))
nf.filter.set("duplikat"); nf.fuelle()
check("Filter „Duplikate“ zeigt beide Stämme", len(nf.baum.get_children("")) == 2)
vid = next(i for i, e in nf.nach_id.items() if e["datei"] == "VID_1.mp4")
nf.baum.selection_set(vid); nf.fenster.update(); nf.zeige()
check("Video: Schild „Video“ statt „Foto“", nf.titel[0].cget("text") == "Video", nf.titel[0].cget("text"))
check("Video: „▶ Video“ statt „keine Vorschau möglich“, ohne Bild",
      nf.bild[0].cget("text") == F["video_vorschau"] and nf.bild[1].cget("text") == F["video_vorschau"]
      and not str(nf.bild[0].cget("image")), nf.bild[0].cget("text"))
check("Video: Länge unter beiden Seiten", nf.unter[0].cget("text").endswith("Dauer 0:07")
      and nf.unter[1].cget("text").endswith("Dauer 0:07"), (nf.unter[0].cget("text"), nf.unter[1].cget("text")))
inhalt = nf.details.get("1.0", "end")
check("Video: Erklärung von „Duplikate suchen“ für Videos",
      texte["de"]["warum"]["duplikat_suche_video"] in inhalt and "Ordnerstruktur bauen" not in inhalt, inhalt[:400])
n_vorher = len(laengen_aufrufe)
nf.zeige()
check("Länge je Datei nur einmal gelesen", len(laengen_aufrufe) == n_vorher, laengen_aufrufe)
foto = next(i for i, e in nf.nach_id.items() if e["datei"] == "IMG_1.jpg")
nf.baum.selection_set(foto); nf.fenster.update(); nf.zeige()
inhalt = nf.details.get("1.0", "end")
check("Foto: Schild „Foto“, Bildvorschau, keine Länge", nf.titel[0].cget("text") == "Foto"
      and str(nf.bild[0].cget("image")) and "Dauer" not in nf.unter[0].cget("text"))
check("Foto: Erklärung von „Duplikate suchen“ für Fotos", texte["de"]["warum"]["duplikat_suche"] in inhalt, inhalt[:400])
stamm_id = nf.baum.get_children("")[1]
nf.baum.selection_set(stamm_id); nf.fenster.update(); nf.zeige()
check("Klick auf „Doppelte Videos“: Übersicht mit diesem Titel",
      nf.details.get("1.0", "end").startswith("Doppelte Videos"), nf.details.get("1.0", "2.0"))
# Ordnerstruktur bauen (Nicht_umbenannt.csv) + Duplikate suchen: beide Zeiten in der Quellzeile
DBS = sys.modules["dateinamen_bereinigen"]
DBS.schreibe(DBS.uebrig_datei(wurzel), [], DBS.UEBRIG_FELDER)
nf.neu_laden()
check("Plan und Duplikat-Suche: Quellzeile nennt beide", "Ordner bereinigen" in nf.quelle.cget("text")
      and "Duplikate suchen" in nf.quelle.cget("text"), nf.quelle.cget("text"))
check("Tastenzeile ohne „Bild“", "Bild" not in F["tasten"])
nf.schliessen()
FXM.run_exiftool = _alt_run
sys.modules["ft_exiftool"].run_exiftool = _alt_run
root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
