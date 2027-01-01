# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 540: fünf Funde der Code-Prüfung vom 29.12.2026 (Schritte 520-539).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, io, time, shutil, tempfile, contextlib, json

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
import dateinamen_bereinigen as db
import ft_nacharbeiten as N

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

J = os.path.join
def datei(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "wb") as f:
        f.write(inhalt)

basis = tempfile.mkdtemp()
try:
    import gc, importlib.util, tkinter as tk
    gc.disable()                                              # Schritt 425
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    sys.exit(0)
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
NM, DBM = sys.modules["ft_nacharbeiten"], sys.modules["dateinamen_bereinigen"]
DBM.PROTOKOLL_WURZEL = tempfile.mkdtemp()
m, antwort = [], [True]
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, _n=n, **k: m.append((_n, a[1])))
gui.messagebox.askyesno = lambda *a, **k: (m.append(("FRAGE", a[1])), antwort[0])[1]
DBM.in_papierkorb = os.remove
pf = J(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)

def oeffne(name, dateien):
    w = J(basis, name)
    for p, inhalt in dateien.items():
        datei(J(w, *p.split("/")), inhalt)
    with contextlib.redirect_stdout(io.StringIO()):
        NM.suche_duplikate(w, ueber_ordner=True)
    app.vars["BILD_ORDNER"].set(w)
    nf = app.nacharbeiten_oeffnen(); nf.neu_laden(w); nf.fenster.update()
    m.clear()
    return w, nf
def waehle(nf, *namen):
    nf.baum.selection_set([i for i, e in nf.nach_id.items() if e["pfad"].replace(os.sep, "/").endswith(namen)]); nf.fenster.update()
P, TE, EX, E = (sys.modules[n] for n in ("ft_pruefung", "ft_tageditor", "ft_exiftool", "ft_einstellungen"))
E.SICHERUNG_ORDNER = tempfile.mkdtemp()
hat_exif = bool(sys.modules["gui_system"].finde_exiftool("")[0])
if not hat_exif:
    print("  (ExifTool nicht gefunden - Abschnitte 1 und 3 entfallen)")

print("1) Gleiches Bild: „enthält alles“ auch bei Drehung, Windows-Feldern, Höhe, Markierung, Belichtung, Farbprofil")
if hat_exif:
    from PIL import Image, ImageCms
    w = J(basis, "Bild"); os.makedirs(w)
    def exif(*args): EX.run_exiftool(["-overwrite_original", "-q", "-n"] + list(args))
    grund = J(w, "grund.jpg"); Image.effect_noise((120, 80), 40).convert("RGB").save(grund)
    exif("-XMP-dc:Subject=Haus", "-Make=Kamera", "-Orientation=1", "-DateTimeOriginal=2020:01:02 03:04:05", grund)
    profil = J(w, "p.icc"); open(profil, "wb").write(ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
    def paar(name, *args):
        a, b = J(w, name + ".jpg"), J(w, name + "_mit_langem_namen.jpg")
        shutil.copy(grund, a); shutil.copy(grund, b); exif(*args, b)
        ang = N_.angaben_lesen([a, b])
        return a, b, ang
    N_ = NM
    for name, args in (("Kommentar", ["-XPComment=Notiz"]), ("Windows-Schlagwort", ["-XPKeywords=Familie"]), ("Hoehe", ["-GPSAltitude=812"]),
                       ("Alternativtext", ["-XMP-iptcCore:AltTextAccessibility=Text"]), ("Markierung", ["-XMP:Label=Rot"]),
                       ("Bruchteil", ["-SubSecTimeOriginal=21"]), ("Belichtung", ["-ExposureTime=0.01"]), ("Farbprofil", [f"-ICC_Profile<={profil}"])):
        a, b, ang = paar(name, *args)
        neu, voll = NM.aehnlich_ordnen([(b, a)], ang)
        check(f"{name}: das Foto mit mehr Angaben bleibt, nur das andere gilt als überflüssig", neu == [(a, b)] and voll == [a], (neu, voll))
    a, b, ang = paar("Drehung", "-Orientation=6")
    check("anders gedreht: keines der beiden ist überflüssig", NM.aehnlich_ordnen([(b, a)], ang)[1] == [], ang)
    a, b, ang = paar("Ohne", "-Orientation=")
    check("Drehung „normal“ und keine Angabe sind dasselbe", sorted(NM.aehnlich_ordnen([(b, a)], ang)[1]) in ([a], [b]), ang)
    a, b, ang = paar("Zeit", "-XMP:CreateDate=2020:01:02 03:04:05.210+01:00")
    check("Bruchteile und Zeitzone im XMP-Datum sind keine eigene Angabe", NM.enthaelt_alles(ang[NM.schluessel(a)], ang[NM.schluessel(b)]), ang)
    a, b, ang = paar("Schlagwort_gleich", "-XPKeywords=haus")
    check("Windows-Schlagwort, das schon als Tag da ist: nichts Eigenes", NM.enthaelt_alles(ang[NM.schluessel(a)], ang[NM.schluessel(b)]), ang)
    a, b, _ = paar("Kaputt")
    d = bytearray(open(b, "rb").read()); i = d.find(b"Exif\0\0") + 14; d[i:i + 2] = b"\xff\xff"; open(b, "wb").write(d)
    ang = NM.angaben_lesen([a, b])
    check("beschädigte Angaben: im Zweifel nicht überflüssig", not NM.enthaelt_alles(ang.get(NM.schluessel(a)), ang.get(NM.schluessel(b))), ang)
    leer = J(w, "leer.jpg"); open(leer, "wb").close()
    check("nicht lesbar: keine Angaben, nie überflüssig", NM.angaben_lesen([leer]) == {}, NM.angaben_lesen([leer]))

    a, b = J(w, "Drehung.jpg"), J(w, "Drehung_mit_langem_namen.jpg")
    v = NM.vergleiche(b, a); zeile = next(x for x in v["pruefung"] if x[0] == "drehung")
    check("Vergleich nennt die Drehung mit Grad", zeile[1] is False and v["werte"]["drehung"] == (["90°"], ["0°"]), v["werte"].get("drehung"))
    nur = J(basis, "Fenster"); os.makedirs(nur)
    for p in (a, b): shutil.copy(p, nur)
    a, b = J(nur, os.path.basename(a)), J(nur, os.path.basename(b))
    NM.aehnlich_uebernehmen(nur, [(b, a)], [b])                       # Liste von früher: galt noch als überflüssig
    app.vars["BILD_ORDNER"].set(nur); nf = app.nacharbeiten_oeffnen(); nf.neu_laden(nur); nf.fenster.update()
    waehle(nf, "Drehung_mit_langem_namen.jpg")
    ende = time.time() + 20
    while "Drehung" not in nf.details.get("1.0", "end") and time.time() < ende: nf.fenster.update(); time.sleep(0.03)
    t = nf.details.get("1.0", "end")
    check("Fenster: Drehung steht da, was gleich ist (Kamera) nicht", "Drehung" in t and "90°" in t and "Kamera, Belichtung" not in t, t)
    er, fe = NM.papierkorb_eintraege([dict(e, nur_vollstaendig=True) for e in nf.eintraege])
    check("alte Liste: vor dem Löschen neu geprüft, nichts gelöscht", er == [] and len(fe) == 1 and os.path.isfile(a) and os.path.isfile(b), (er, fe))
    nf.schliessen()

    # viele Paare: gelesen wird paketweise, „Anhalten“ wirkt auch dabei
    liste = []
    for k in range(7):
        x, y = J(w, f"v{k}.jpg"), J(w, f"v{k}_kopie.jpg"); shutil.copy(grund, x); shutil.copy(grund, y); exif("-XMP:Title=Mehr", x)
        liste.append({"art": "aehnlich", "pfad": y, "original": x, "datei": os.path.basename(y), "ordner": w, "nur_vollstaendig": True})
    NM.ANGABEN_PAKET, alt_paket = 3, NM.ANGABEN_PAKET
    weg, rufe, _run = [], [], NM.ft_exiftool.run_exiftool
    NM.ft_exiftool.run_exiftool = lambda args, **k: (rufe.append((len(weg), k.get("abbruch") is not None)), _run(args, **k))[1]
    er, fe = NM.papierkorb_eintraege(liste, weg.append, abbruch=lambda: False)
    check("7 Paare in 3 Paketen, jedes kurz vor dem Löschen, anhaltbar", len(er) == 7 and not fe and rufe == [(0, True), (3, True), (6, True)], (rufe, fe))
    weg.clear()
    def stopp(*a, **k): raise EX.ExifToolAbgebrochen("x")
    NM.ft_exiftool.run_exiftool = stopp
    check("beim Lesen angehalten: nichts gelöscht, kein Fehler", NM.papierkorb_eintraege(liste, weg.append, abbruch=lambda: False) == ([], []) and not weg)
    NM.ft_exiftool.run_exiftool, NM.ANGABEN_PAKET = _run, alt_paket

print("2) Abhaken: das nächste Paar nie ungesehen")
w, nf = oeffne("Doppel", {f"{x}/IMG_{k}.jpg": f"{k}".encode() * 300 for x in ("A", "Kopien/A") for k in (1, 2, 3, 4, 5)})
waehle(nf, "Kopien/A/IMG_1.jpg"); nf.beide_knopf.invoke(); nf.beide_knopf.invoke(); nf.fenster.update()
check("Doppelklick auf „Beide behalten“: nur ein Paar abgehakt", len(nf.geprueft) == 1, nf.geprueft)
time.sleep(nf.NACH_SPRUNG + 0.05); nf.beide_knopf.invoke(); nf.fenster.update()
check("kurz danach geht es weiter", len(nf.geprueft) == 2, nf.geprueft)
nf.NACH_SPRUNG = 60; waehle(nf, "Kopien/A/IMG_4.jpg"); nf.beide_knopf.invoke(); nf.fenster.update()
check("selbst gewählt: gilt sofort", len(nf.geprueft) == 3, nf.geprueft)
nf.geprueft.clear(); nf.abhaken_speichern(); nf.fenster.update(); waehle(nf, "Kopien/A/IMG_1.jpg"); nf.NACH_SPRUNG = 0   # ab hier nur die Leertaste
nf._leertaste(); nf._leer_gedrueckt()                                 # Reihenfolge wie bei Tk: erst die Liste, dann das Fenster
for _ in range(4): nf._leertaste(); nf._leer_gedrueckt()
check("gehaltene Leertaste: nur eines", len(nf.geprueft) == 1, nf.geprueft)
nf._leer_unten = False; nf._leertaste(); nf._leer_gedrueckt()
check("losgelassen und wieder gedrückt: das nächste", len(nf.geprueft) == 2, nf.geprueft)
nf._leer_zuletzt = time.time() - 2; nf._leertaste()
check("Loslassen nie gemeldet: nach gut 1 s wieder frei", len(nf.geprueft) == 3, nf.geprueft)
check("Leertaste ist so verbunden", nf.baum.bind("<space>") and nf.fenster.bind("<KeyPress-space>") and nf.fenster.bind("<KeyRelease-space>"))

print("3) „Vorhandene Tags löschen“: Stoppen und Stand schon beim Einlesen")
if hat_exif:
    o = J(basis, "Tags"); os.makedirs(o); viele = [shutil.copy(grund, J(o, f"{k}.jpg")) for k in range(30)]
    vorher = open(viele[0], "rb").read(); n, _run = [0], TE.ft_exiftool.run_exiftool
    def zaehle(*a, **k): n[0] += 1; return _run(*a, **k)
    TE.ft_exiftool.run_exiftool = zaehle
    with contextlib.redirect_stdout(io.StringIO()):
        erg = TE.editor_tags_leeren(o, viele, abbruch=lambda: True)
    check("gestoppt: kein Foto mehr gelesen, nichts geändert", erg == (0, 0) and n[0] == 0 and open(viele[0], "rb").read() == vorher, (erg, n))
    TE.ft_exiftool.run_exiftool, staende = _run, []
    with contextlib.redirect_stdout(io.StringIO()):
        erg = TE.editor_tags_leeren(o, viele[:25], abbruch=lambda: False, gelesen=lambda *a: staende.append(a))
    check("Stand beim Einlesen, danach alle geleert", staende == [(20, 25), (25, 25)] and erg == (25, 0), (staende, erg))

print("4) „Ordner bereinigen“ wartet, solange „Nacharbeiten“ löscht")
gest, _start, _bereit = [], app._starte_aufgabe, app.tags_schreiben_bereit
app._starte_aufgabe, app.aufgabe_mit_stopp, app.tags_schreiben_bereit = lambda f, t, **k: gest.append(t), lambda: None, lambda *a: True
app.vars["BILD_ORDNER"].set(w); nf._loescht = True; m.clear()
alle = (app.alle_tags_loeschen, app.fotiqueta_dateien_loeschen, app.berichte_aufraeumen, app.duplikate_suchen, app.einsortieren_plan, app.dateinamen_plan)
for f in alle: f()
check("nichts gestartet, jedes Mal gelber Hinweis", gest == [] and [x[0] for x in m] == ["showwarning"] * len(alle), (gest, m))
nf._loescht = False; m.clear(); app.alle_tags_loeschen(); app.fotiqueta_dateien_loeschen()
check("danach geht es wieder", len(gest) == 2 and not m, (gest, m))
app._starte_aufgabe, app.tags_schreiben_bereit = _start, _bereit; nf.schliessen()

print("5) „Ordner prüfen“: Zahl der abgehakten geht auch wieder zurück")
w = J(basis, "Zahl")
for x in ("a.jpg", "lang_a.jpg"): datei(J(w, x), b"A" * 500)
for x in ("b.jpg", "lang_b.jpg"): datei(J(w, x), b"B" * 600)
g, ae = P.doppelte_finden([J(w, x) for x in sorted(os.listdir(w))])
e = P.pruefung_abschliessen({"ordner": w, "gleich": g, "aehnlich": ae, "fotos": 4, "zeit": "1", "datum": "2"})
k1, k2 = (NM.schluessel(x[0]) for x in g); folge = []
for menge in ({k1}, set(), {k1}, {k1, k2}, {k2}, set()):
    NM.speichere_geprueft(w, menge); e = P.pruefung_nachziehen(e); folge.append((e["abgehakt"], len(e["gleich"])))
check("abgehakt und offen ergeben immer 2", folge == [(1, 1), (0, 2), (1, 1), (2, 0), (1, 1), (0, 2)], folge)
NM.speichere_geprueft(w, {k1}); alt = {k: v for k, v in e.items() if k != "abgehakt_dateien"}; alt.update(abgehakt=7, gleich=[g[1]])
NM.speichere_geprueft(w, {k1, k2}); e = P.pruefung_nachziehen(alt)
check("Ergebnis einer älteren Fassung: Zahl berichtigt", e["abgehakt"] == 2 and json.dumps(e), e)
os.remove(g[0][0]); NM.speichere_geprueft(w, {k1}); e = P.pruefung_nachziehen(e)
check("abgehakt und dann gelöscht: zählt nicht mehr", e["abgehakt"] == 0, e)
shutil.rmtree(basis, ignore_errors=True)

print(f"\nErgebnis: {ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
