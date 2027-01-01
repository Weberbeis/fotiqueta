# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 392 (Nutzertest 16.12.2026): Album nach „Rückgängig“ aus den Ordner-Angaben genommen - die Meldung behauptet
# nicht mehr, es stehe noch in den Fotos; „Jetzt aus den Fotos nehmen …“ ohne Fund erledigt die Merkliste; die Meldung
# nach „Rückgängig“ nennt gespeicherte Ordner-Angaben (mit ECHTEM Fenster, ohne ExifTool).
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, types, os, csv, gc, json, time, tempfile, importlib.util
gc.disable()          # Schritt 563: Fensterreste nie im Hintergrund-Thread aufräumen (Test ohne mainloop, siehe CLAUDE.md „Fallstrick“)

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

M = sys.modules
OA, TE, D, fb = M["ft_ordnerangaben"], M["ft_tageditor"], M["gui_dialoge"], M["foto_backups"]
tmp = tempfile.mkdtemp()
ordner = os.path.join(tmp, "Fotos"); os.makedirs(ordner)
fotos = [os.path.join(ordner, f"IMG_{i}.jpg") for i in range(2)]
for p in fotos:
    open(p, "wb").write(b"x")
gui.lade_modelle = lambda url: []
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: print("showerror", a[1:])
pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": ordner}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
app.vars["BILD_ORDNER"].set(ordner)

def warte(sek):
    ende = time.time() + sek
    while time.time() < ende:
        fenster.update(); time.sleep(0.03)
warte(2)

print("1) Fotos geprüft: steht ein herausgenommenes Album noch in einem Foto? (Schritt 425: ohne editor_oa_nirgends)")
info = lambda *alben: {"alben": list(alben), "tags": []}
noch = lambda infos, weg: TE.editor_oa_heraus_betroffen(infos, {p: {"alben": []} for p in infos}, weg, [])
check("in keinem Foto -> erledigt", noch({"a": info(), "b": info("Anderes")}, ["Dezember 2026"]) == [])
check("in einem Foto -> nicht (Groß-/Kleinschreibung egal)",
      noch({"a": info(), "b": info("dezember 2026")}, ["Dezember 2026"]) == ["b"])
check("Unteralbum zählt mit", noch({"a": info("Urlaub/Urlaub Strand")}, ["Urlaub"]) == ["a"])
check("gleicher Wortanfang zählt nicht", noch({"a": info("Urlaubsfotos")}, ["Urlaub"]) == [])
check("nicht alle Fotos gelesen -> nichts abhaken", not TE.editor_alle_gelesen({"a": info()}, 2)
      and not TE.editor_alle_gelesen({"a": info(), "b": None}, 2) and TE.editor_alle_gelesen({"a": info(), "b": info()}, 2))

print("2) Fenster „Ordner-Angaben“")
dialoge = []
D.waehle_knopf = lambda eltern, text, optionen, **k: (dialoge.append((k.get("kopf"), k.get("abschnitte"))), None)[1]
TE.editor_dateien = lambda *a, **k: list(fotos)
bestand = {p: info() for p in fotos}
TE.editor_lies_dateien = lambda pfade, **k: dict(bestand)

def in_fotos_nehmen():
    dialoge.clear()
    app.ordner_angaben_in_fotos(app.ordner_angaben_knoepfe["in_fotos"], nach_speichern=True)
    # 16.12.2026: auf die Meldung warten statt fest 1 s (Windows-Lauf 15:57: in zusammen 2 s kam keine); Dauer melden
    beginn = time.time()
    while not dialoge and time.time() < beginn + 20:
        warte(0.1)
    print(f"  INFO Ordner-Angaben: Meldung nach {time.time() - beginn:.1f} s")
    warte(0.3)

OA.ordner_angaben_speichern(ordner, [], alben=["Dezember 2026"])
OA.ordner_angaben_speichern(ordner, [], alben=[])
check("Ausgangslage: Album als herausgenommen gemerkt", OA.ordner_angaben_lesen(ordner)["alben_entfernt"] == ["Dezember 2026"])
app.ordner_angaben_oeffnen(ordner); warte(0.5)
bestand.pop(fotos[1])
in_fotos_nehmen()
check("ein Foto nicht lesbar: Merkliste bleibt", OA.ordner_angaben_lesen(ordner)["alben_entfernt"] == ["Dezember 2026"], dialoge)
bestand[fotos[1]] = info()
in_fotos_nehmen()
texte = [t for _, ab in dialoge for _, t in (ab or [])]
check("in keinem Foto: Meldung sagt es", any("In keinem Foto steht noch: Dezember 2026" in str(t) for t in texte), dialoge)
check("... und die Merkliste ist leer", not OA.ordner_angaben_lesen(ordner)["alben_entfernt"])
check("... ohne übrige Angaben ist auch die Datei weg", not os.path.exists(os.path.join(ordner, OA.ORDNER_ANGABEN_DATEI)))

print("3) Meldung nach „Rückgängig“")
app._abschluss_still = True
app._sich_frage = lambda *a, **k: True
app._sicherungs_ordner = lambda: tmp
app.backups_aktualisieren = lambda *a, **k: None
app._markierte_laeufe = lambda: [{"id": "L1", "zurueckgenommen": None, "anzahl": 2, "bilder": [{"original": p} for p in fotos]}]
fb.spaetere_laeufe_mit_denselben_fotos = lambda *a: []
fb.lauf_zeit_text = lambda i: i
fb.laeufe_zuruecknehmen = lambda *a, **k: (2, 0, 1)
TE.editor_lies_dateien = lambda pfade, *a, **k: {}                # Schritt 428: hier ohne ExifTool

def rueckgaengig():
    app.letzter_abschluss = None
    app.laeufe_rueckgaengig(); warte(2)
    return [t for a, t in (app.letzter_abschluss or ("", []))[1] if a == "tipp"]

t = rueckgaengig()
check("ohne Ordner-Angaben kein Hinweis", app.letzter_abschluss and not t, app.letzter_abschluss)
OA.ordner_angaben_speichern(ordner, ["Garten"], alben=["Dezember 2026"])
t = rueckgaengig()
check("mit Ordner-Angaben: Album und feste Tags genannt, der nächste Lauf schreibt sie wieder",
      t == ["Die Ordner-Angaben bleiben gespeichert (Album: Dezember 2026 · Feste Tags: Garten). "
            "Der nächste Lauf schreibt sie wieder in die Fotos."], app.letzter_abschluss)
# Schritt 428: fehlen sie danach wirklich in den Fotos, kommt das gelbe „!“ zurück (hier: Fotos ohne jedes Tag)
OA.ordner_angaben_offen_erledigt(ordner)
TE.editor_lies_dateien = lambda pfade, *a, **k: {p: TE.editor_info({"SourceFile": p}) for p in pfade}
t = rueckgaengig()
check("Schritt 428: Angaben fehlen nach „Rückgängig“ - wieder offen, und die Meldung nennt das gelbe „!“",
      OA.ordner_angaben_lesen(ordner).get("offen") == ["alben", "tags"] and t and "gelbe „!“" in t[0], t)
TE.editor_lies_dateien = lambda pfade, *a, **k: {}
OA.ordner_angaben_offen_erledigt(ordner)
app.sicherungen_abschluss("rueckgaengig", 2, 0, laeufe=(1, 1), angaben={"alben": list("ABCDE"), "tags": []})
check("viele Alben gekürzt, Mehrzahl", any("(Alben: A, B, C, D …)" in t for _, t in app.letzter_abschluss[1]), app.letzter_abschluss)

# Schritt 400 (Nutzertest 16.12.2026): zwei Läufe über dieselben Fotos - „Zurückgesetzt: 118 Fotos“ statt 59
SIC = sys.modules["ft_sicherung"]
app._markierte_laeufe = lambda: [{"id": n, "zurueckgenommen": None, "anzahl": len(fotos), "art": art,
                                  "bilder": [{"original": p} for p in fotos]}
                                 for n, art in (("L2", SIC.ART_ORDNERANGABEN), ("L1", SIC.ART_TAGGEN))]
fb.laeufe_zuruecknehmen = lambda *a, **k: (2 * len(fotos), 0, 2)
fragen = []
app._sich_frage = lambda text, *a, **k: fragen.append(text) or True
rueckgaengig()
check("zwei Läufe, dieselben Fotos: jedes Foto einmal gezählt",
      (app.letzter_abschluss[1][0][1]) == f"Zurückgesetzt: {len(fotos)} Fotos", app.letzter_abschluss)
check("Rückfrage nennt die Art jedes Laufs", "L2 – Ordner-Angaben  (" in fragen[-1] and "L1 – Fotos taggen  (" in fragen[-1], fragen)

print("4) Texte in allen Sprachen")
for l, falsch in (("de", "steht aber noch"), ("en", "still in the photos"), ("es", "sigue en las fotos")):
    with open(os.path.join(paket, "sprachen", l, "seite_einstellungen.json"), encoding="utf-8-sig") as f:
        s = json.load(f)["dialog"]["schreiben"]
    check(f"{l}: Meldung behauptet nichts Ungeprüftes", falsch not in s["entfernt_noch"] and "{liste}" in s["entfernt_nirgends"], s)

try:
    fenster.destroy(); root.destroy()
except tk.TclError:
    pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
