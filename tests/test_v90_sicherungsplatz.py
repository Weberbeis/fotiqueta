# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 393 (Nutzer 16.12.2026: großes Archiv auf NAS/Cloud, die Sicherung passt nicht auf den Rechner): Warnung vor
# dem Start, sauberes Stoppen, wenn der Platz ausgeht - kein Foto ohne Sicherung, die KI rechnet nicht umsonst weiter.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, csv, json, time, tempfile, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
    # Testfenster unsichtbar (durchsichtig) - sie sprangen sonst bei jedem Testlauf auf (Nutzer, 23.11.2026)
    root.attributes("-alpha", 0.0)
    _tl_init = tk.Toplevel.__init__
    def _tl_unsichtbar(self, *a, **k):
        _tl_init(self, *a, **k)
        try:
            self.attributes("-alpha", 0.0)
        except tk.TclError:
            pass
    tk.Toplevel.__init__ = _tl_unsichtbar
except Exception as e:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({e})")
    print("\n0 bestanden, 0 fehlgeschlagen")
    sys.exit(0)

spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
db = gui.db

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

import errno, contextlib
M = sys.modules
SI, TE, D, E, K = M["ft_sicherung"], M["ft_tageditor"], M["gui_dialoge"], M["ft_einstellungen"], M["ft_ki"]
EX, AU = M["ft_exiftool"], M["ft_ausgabe"]
GB = 1024 ** 3
tmp = tempfile.mkdtemp()
ordner, sich = os.path.join(tmp, "Fotos"), os.path.join(tmp, "Sicherung")
os.makedirs(os.path.join(ordner, "Unter")); os.makedirs(os.path.join(ordner, ".dtrash"))
fotos = []
for i, n in enumerate((1000, 2000, 3000)):
    p = os.path.join(ordner, "Unter" if i == 2 else "", f"IMG_{i}.jpg")
    open(p, "wb").write(b"x" * n); fotos.append(p)
open(os.path.join(ordner, ".dtrash", "weg.jpg"), "wb").write(b"x" * 9000)
open(os.path.join(ordner, "film.mp4"), "wb").write(b"x" * 9000)
echt_frei, echt_kopie = SI.freier_platz, SI.kopiere_geprueft

print("1) Schätzung")
check("freier Platz auch für einen Ordner, den es noch nicht gibt", (SI.freier_platz(os.path.join(sich, "a", "b")) or 0) > 0)
SI.freier_platz = lambda o: 100 * GB
s = SI.platz_schaetzung(ordner, sich)
check("alle Fotos samt Unterordnern, ohne Papierkorb und Videos", s["braucht"] == 6000 and s["reicht"] and s["ganz"], s)
check("Probelauf: höchstens die größten", SI.platz_schaetzung(ordner, sich, hoechstens=2)["braucht"] == 5000)
check("nur ausgewählte Fotos", SI.platz_schaetzung(ordner, sich, dateien=fotos[:1])["braucht"] == 1000)
innen = os.path.join(ordner, "Sich"); os.makedirs(innen); open(os.path.join(innen, "alt.jpg"), "wb").write(b"x" * 500)
check("der Sicherungsordner selbst zählt nicht", SI.platz_schaetzung(ordner, innen)["braucht"] == 6000)
os.remove(os.path.join(innen, "alt.jpg")); os.rmdir(innen)
SI.freier_platz = lambda o: SI.PLATZ_RESERVE + 5999
check("ein Byte zu wenig -> reicht nicht (Reserve eingerechnet)", not SI.platz_schaetzung(ordner, sich)["reicht"])
SI.freier_platz = lambda o: SI.PLATZ_RESERVE + 6000
check("genau genug -> reicht", SI.platz_schaetzung(ordner, sich)["reicht"])
SI.freier_platz = lambda o: None
check("nicht feststellbar -> keine Warnung", SI.platz_schaetzung(ordner, sich)["reicht"])
check("abgebrochen: „ganz“ ist falsch", not SI.platz_schaetzung(ordner, sich, abbruch=lambda: True)["ganz"])

print("2) Sichern hört rechtzeitig auf")
E.SICHERUNG_ERSTELLEN, E.SICHERUNG_ORDNER, E.BILD_ORDNER = True, sich, ordner

def sichern(pfad):
    try:
        SI.sichere_fuer_lauf(pfad, None, None, "x")
    except Exception as e:
        return e
SI.freier_platz = lambda o: SI.PLATZ_RESERVE + 1500
SI.starte_lauf_sicherung("Test", schreibt_immer=True)
check("Foto passt noch", sichern(fotos[0]) is None and SI.LAUF["anzahl"] == 1)
e = sichern(fotos[1])
check("nächstes würde die Reserve angreifen -> SicherungPlatzFehlt", isinstance(e, SI.SicherungPlatzFehlt), e)
check("... Meldung am Lauf vermerkt, nennt die Reserve", "2,0 GB" in (SI.LAUF.get("platz_fehlt") or ""), SI.LAUF)
check("... keine Kopie liegt herum", sum(len(f) for _, _, f in os.walk(SI.LAUF["ordner"])) == 3)     # Foto, json, jsonl
SI.beende_lauf_sicherung()
SI.freier_platz = lambda o: 100 * GB

def voll(*a):
    raise OSError(errno.ENOSPC, "No space left on device")

def gesperrt(*a):
    raise PermissionError(errno.EACCES, "gesperrt")
SI.starte_lauf_sicherung("Test", schreibt_immer=True)
SI.kopiere_geprueft = gesperrt
e = sichern(fotos[0])
check("anderer Fehler bleibt, wie er ist (kein Stopp)", isinstance(e, PermissionError) and not SI.LAUF.get("platz_fehlt"), e)
SI.kopiere_geprueft = voll
check("Laufwerk meldet „voll“ (z. B. Kontingent) -> ebenso SicherungPlatzFehlt", isinstance(sichern(fotos[0]), SI.SicherungPlatzFehlt))
SI.beende_lauf_sicherung()

print("3) Tag-Editor und Ordner-Angaben")
geschrieben = []
alt = EX.schreibe_mit_exiftool, TE.editor_lies_foto, TE.editor_plan, TE.editor_plan_leer, TE.editor_args, TE.editor_leer
EX.schreibe_mit_exiftool = lambda args, pfad: geschrieben.append(pfad)
TE.editor_lies_foto = lambda p: {}
TE.editor_plan = lambda *a: {"tags_geaendert": False}
TE.editor_plan_leer = lambda p: False
TE.editor_args = lambda *a: []
TE.editor_leer = lambda a: False
SI.kopiere_geprueft = echt_kopie
frei = [SI.PLATZ_RESERVE + 1500]
SI.freier_platz = lambda o: frei[0]
with contextlib.redirect_stdout(open(os.devnull, "w", encoding="utf-8")):
    erg = TE.editor_schreiben(ordner, {p: {} for p in fotos}, None, fortschritt=lambda *a, **k: None)
check("1 geschrieben, dann gestoppt; die übrigen zählen als nicht geschrieben",
      erg[0] == 1 and erg[1] == 2 and geschrieben == [fotos[0]], (erg, geschrieben))
(EX.schreibe_mit_exiftool, TE.editor_lies_foto, TE.editor_plan, TE.editor_plan_leer, TE.editor_args, TE.editor_leer) = alt
for m in ("ft_gesichter.py", "ft_tiere.py"):
    with open(os.path.join(paket, m), encoding="utf-8") as f:
        check(f"{m}: hört ebenso auf", "isinstance(e, ft_sicherung.SicherungPlatzFehlt)" in f.read())

print("4) KI-Lauf")
SI.freier_platz = lambda o: 100 * GB
EX.lese_alle_metadaten = lambda o: {p: {} for p in fotos}
K.waehle_modell = lambda *a, **k: "Testmodell"
aufrufe, zeilen = [], []

def bild(pfad, meta, modell, *a):
    aufrufe.append(pfad)
    SI.LAUF["platz_fehlt"] = "KEIN PLATZ"
    z = {k: "" for k in E.SPALTEN}
    z.update(Status="Fehler Sicherung: x", Vollstaendiger_Pfad=pfad, Dateiname=os.path.basename(pfad), Ordner=".")
    return z
ft.verarbeite_bild = bild
E.NUR_VERGLEICHEN = E.NUR_ANALYSIEREN = False
E.INHALTSVERZEICHNIS_ERSTELLEN = E.UEBERSICHT_ERSTELLEN = False
alt_zeile = AU.zeile
AU.zeile = lambda text, **k: zeilen.append((k.get("art"), text))
try:
    with contextlib.redirect_stdout(open(os.devnull, "w", encoding="utf-8")):
        ft._lauf()
finally:
    AU.zeile = alt_zeile
check("nach dem ersten Foto ohne Platz ist Schluss", len(aufrufe) == 1, aufrufe)
check("... mit der Meldung als Abbruch (Zusammenfassung rot)", ("abbruch", "KEIN PLATZ") in zeilen, zeilen)

print("5) Start-Rückfrage")
gui.lade_modelle = lambda url: []
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: print("showerror", a[1:])
pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": ordner, "SICHERUNG_ORDNER": sich}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)

def warte(sek):
    ende = time.time() + sek
    while time.time() < ende:
        fenster.update(); time.sleep(0.03)
warte(2)
GS = M["gui_system"]
GS.finde_exiftool = lambda *a, **k: ("exiftool", "13")
app._ki_bereit_pruefen = lambda: True
gestartet, dialoge, wahl = [], [], []
app.lauf.starte = lambda: gestartet.append(1)

def knopf(eltern, text, optionen, **k):
    dialoge.append((k.get("kopf"), text, [o[0] for o in optionen]))
    return wahl.pop(0) if wahl else optionen[-1][1]
D.waehle_knopf = knopf

def start(frei_bytes, *antworten):
    SI.freier_platz = lambda o: frei_bytes
    dialoge.clear(); gestartet.clear(); wahl[:] = antworten
    app.vars["BILD_ORDNER"].set(ordner); app.vars["NUR_VERGLEICHEN"].set(False); app.vars["NUR_ANALYSIEREN"].set(False)
    app.starten(); warte(0.5)
start(100 * GB, False)
check("genug Platz: nur die gewohnte Rückfrage", len(dialoge) == 1 and "Platz" not in (dialoge[0][0] or ""), dialoge)
start(1 * GB)
check("zu wenig: eigene Warnung mit Bedarf und freiem Platz", len(dialoge) == 1
      and dialoge[0][0] == "Zu wenig Platz für die Sicherung" and "frei sind 1,0 GB" in dialoge[0][1], dialoge)
check("... Abbrechen startet nicht", not gestartet)
start(1 * GB, "weiter", False)
check("„Trotzdem weiter“: danach die gewohnte Rückfrage", len(dialoge) == 2 and not gestartet, dialoge)
neu = os.path.join(tmp, "Extern"); os.makedirs(neu)
M["gui_lauf"].filedialog.askdirectory = lambda **k: neu
start(1 * GB, "anderer")
check("anderer Ordner: übernommen und noch einmal geprüft", app.vars["SICHERUNG_ORDNER"].get() == os.path.normpath(neu)
      and len(dialoge) == 2 and dialoge[1][0] == "Zu wenig Platz für die Sicherung", dialoge)
app.vars["NUR_VERGLEICHEN"].set(True)
gui_e = M["gui_einstellungen"]; gui_e.uebernehme_einstellungen(app.werte())
check("Vergleichsmodus schreibt nicht -> keine Platzprüfung", app._sicherungsplatz_schaetzen() is None)

# Schritt 452 (Nutzer 17.12.2026): belegter und freier Platz auf der Seite „Sicherungen“
SI.freier_platz = lambda o: 310 * GB
check("belegt und frei", app.belegt_und_frei(5 * GB, neu) == "5,0 GB belegt, 310,0 GB frei auf dem Laufwerk", app.belegt_und_frei(5 * GB, neu))
check("ohne Sicherungsordner: nur belegt", app.belegt_und_frei(5 * GB, "") == "5,0 GB belegt")
for ansicht in (gui_e.ANSICHT_LAEUFE, gui_e.ANSICHT_FOTOS):
    app.backup_ansicht.set(ansicht); app.backups_aktualisieren()
    check(f"Infozeile „{ansicht}“ nennt beides", "belegt, 310,0 GB frei" in app.backup_info.cget("text"), app.backup_info.cget("text"))
SI.freier_platz = lambda o: None
app.backups_aktualisieren()
check("nicht feststellbar: nur belegt", "frei" not in app.backup_info.cget("text") and "belegt" in app.backup_info.cget("text"), app.backup_info.cget("text"))
SI.freier_platz = echt_frei
try:
    fenster.destroy(); root.destroy()
except tk.TclError:
    pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
