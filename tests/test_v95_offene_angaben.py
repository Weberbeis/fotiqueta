# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 402 (Nutzer 16.12.2026): Ordner-Angaben, die noch nicht in den Fotos stehen, zeigt die Seitenleiste bei „Alben“
# und „Ordner-Angaben“ mit einem gelben „!“ - bis sie geschrieben sind.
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

import shutil
M = sys.modules
D, GL = M["gui_dialoge"], M["gui_lauf"]
tmp = tempfile.mkdtemp()

gui.lade_modelle = lambda url: []
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: print("showerror", a[1:])
pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": tmp}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
OA, AL, S = M["ft_ordnerangaben"], M["ft_alben"], M["gui_stil"]
app.root.geometry("1300x900+-4000+0"); app.root.deiconify()
b = os.path.join(tmp, "Bilder"); u = os.path.join(b, "Urlaub"); os.makedirs(u)
fotos = [os.path.join(b, "a.jpg"), os.path.join(u, "b.jpg")]
for p in fotos:
    open(p, "wb").write(b"x")
lies = OA.ordner_angaben_lesen


def warte(bed, sek=12):
    ende = time.time() + sek
    while time.time() < ende:
        app.root.update(); time.sleep(0.03)
        if bed():
            return True
    return False


def schild(schl):
    l = app.nav_zahl[schl]
    return (l.cget("text") if l.winfo_manager() else "", l.hinweis.text)


def geprueft():
    """Stand der Seitenleiste neu ermitteln lassen und abwarten."""
    merk = []
    alt = app.alben_liste_zeigen
    app.alben_liste_zeigen = lambda *a, **k: (alt(*a, **k), merk.append(1))
    app.workflow_stand_pruefen()
    gut = warte(lambda: merk)
    app.alben_liste_zeigen = alt
    return gut


print("1) Merkmal „offen“ in den Angaben")
OA.ordner_angaben_speichern(b, "Reise", alben=["Dezember"])
check("neu gespeichert: Alben und Tags offen", lies(b).get("offen") == ["alben", "tags"], lies(b))
check("Ordner gilt als offen, Punkt gelb", OA.ordner_angaben_offen(b)
      and S.ordner_symbol_stand(b) is S.ordner_symbol(punkt="gelb"))
OA.ordner_angaben_stand_merken(b, fotos, [fotos[1]])
check("ein Foto fehlt noch: bleibt offen", OA.ordner_angaben_offen(b) and lies(b).get("offen") == ["alben", "tags"])
OA.ordner_angaben_stand_merken(b, fotos, [])
check("alle Fotos geschrieben: nicht mehr offen", not OA.ordner_angaben_offen(b) and "offen" not in lies(b), lies(b))
check("die Angaben selbst bleiben", lies(b)["tags"] == ["Reise"] and lies(b)["alben"] == ["Dezember"])
OA.ordner_angaben_speichern(b, "Reise", ort="Wien", alben=["Dezember"])
check("Ort dazu: nur der Ort offen", lies(b).get("offen") == ["ort"], lies(b))
OA.ordner_angaben_speichern(b, "Reise", alben=["Dezember"])
check("Ort wieder weg: nichts offen", "offen" not in lies(b), lies(b))
OA.ordner_angaben_stand_leeren()
OA.ordner_angaben_album_umbenennen(b, "Dezember", "Advent", speichern=True)
check("Umbenennen im Tag-Editor (Fotos gehen mit): nicht offen", "offen" not in lies(b) and lies(b)["alben"] == ["Advent"],
      lies(b))
OA.ordner_angaben_speichern(b, "", alben=["Dezember"], entfernt=[], offen=[])

print("2) Seitenleiste und Seite „Alben“")
app.vars["BILD_ORDNER"].set(b)
check("Stand ermittelt", geprueft())
check("alles geschrieben: Zahl bei Alben, Haken bei Ordner-Angaben", schild("alben") == ("1", "")
      and schild("ordnerangaben") == ("✓", ""), (schild("alben"), schild("ordnerangaben")))
OA.ordner_angaben_speichern(b, "", alben=[])            # der Fall des Nutzers: Album herausgenommen, Lauf läuft gerade
geprueft()
check("herausgenommenes Album: „!“ bei Alben", schild("alben")[0] == "!" and schild("alben")[1], schild("alben"))
check("… und bei Ordner-Angaben, mit Ordnername", schild("ordnerangaben")[0] == "!" and "Bilder" in schild("ordnerangaben")[1],
      schild("ordnerangaben"))
check("gelb, so breit wie der Haken", str(app.nav_zahl["alben"].cget("bg")) == S.GELB_HELL
      and app.nav_zahl["alben"].cget("width") == 2)
def chips(w):
    for k in w.winfo_children():
        if isinstance(k, S.TagChips):
            yield from k.eintraege()
        else:
            yield from chips(k)
erg = list(chips(app.alben_liste_rahmen))
check("Seite „Alben“: Dezember rot durchgestrichen", [(e["text"], e["art"]) for e in erg] == [("Dezember", "weg")], erg)
app.setze_nav_zahl("alben", 0)
check("ausgeblendet: kein Hinweis übrig", schild("alben") == ("", ""))
OA.ordner_angaben_entfernt_erledigt(b)
geprueft()
check("erledigt: kein „!“ mehr", schild("alben")[0] == "" and schild("ordnerangaben")[0] == "",
      (schild("alben"), schild("ordnerangaben")))
OA.ordner_angaben_speichern(b, "Reise")
geprueft()
check("nur ein fester Tag offen: „!“ nur bei Ordner-Angaben", schild("alben")[0] == "" and schild("ordnerangaben")[0] == "!",
      (schild("alben"), schild("ordnerangaben")))

print("3) Nach dem Lauf")
ft.BILD_ORDNER = b
def lauf(status, start=None, meta=None):
    OA.ordner_angaben_cache_leeren()
    zeilen = [{"Vollstaendiger_Pfad": p, "Status": s, "Hinweis": ""} for p, s in zip(fotos, status)]
    ft.ordner_angaben_offen_nach_lauf({p: meta or {"Subject": ["Hund"]} for p in fotos}, zeilen, start)
    ft.ordner_angaben_entfernt_nach_lauf({p: meta or {"Subject": ["Hund"]} for p in fotos}, zeilen, start)
def start_jetzt():
    return {os.path.normcase(os.path.abspath(o)): a for o, a in OA.ordner_angaben_liste(b)}
lauf(["Aktualisiert", "Fehler KI"])
check("ein Foto nicht geschrieben: bleibt offen", OA.ordner_angaben_offen(b))
lauf(["Aktualisiert", "Aktualisiert"], start_jetzt())
check("alle geschrieben: erledigt", not OA.ordner_angaben_offen(b) and lies(b)["tags"] == ["Reise"], lies(b))
OA.ordner_angaben_speichern(b, "Reise", alben=["Dezember"], offen=[])
s = start_jetzt()
OA.ordner_angaben_speichern(b, "Reise", alben=[])       # während des Laufs herausgenommen
m = {"Subject": ["Reise", "Dezember"], "TagsList": ["Album/Dezember"]}
lauf(["Aktualisiert", "Aktualisiert"], s, m)
check("während des Laufs herausgenommen: bleibt offen", lies(b)["alben_entfernt"] == ["Dezember"], lies(b))
OA.ordner_angaben_speichern(b, "Reise, Neu", alben=[])
s = start_jetzt()
lauf(["Aktualisiert", "Aktualisiert"], s, m)
check("nächster Lauf: Dazugekommenes und Herausgenommenes zusammen erledigt", not OA.ordner_angaben_offen(b)
      and lies(b)["alben_entfernt"] == [], lies(b))

print("4) „In die Fotos schreiben …“ abgebrochen: kein grüner Punkt")
q = open(os.path.join(paket, "gui_seite_einstellungen.py"), encoding="utf-8").read()
check("gemerkt wird auch Herauszunehmendes", "ordner_angaben_stand_merken(ordner, infos, alle)" in q)

print("5) Schritt 404: Fenster „Ordner-Angaben“ - Speichern fragt nicht nach, Schließen fragt im Programmstil")
app.root.geometry("1300x900+-4000+0")
OA.ordner_angaben_speichern(b, "", alben=[], entfernt=[], offen=[])
app.ordner_angaben_oeffnen(); app.root.update()
kn, dlg = app.ordner_angaben_knoepfe, app.ordner_angaben_dialog
gefragt = []
D = M["gui_dialoge"]
alt_d, alt_r = D.dreifach_frage, D.rueckfrage
D.dreifach_frage = lambda e, kopf, teile, ja, nein, **k: (gefragt.append((kopf, ja, nein)), None)[1]
D.rueckfrage = lambda *a, **k: False
eing = kn["in_fotos"]["eingaben"][1]
eing.feld_var.set("Dezember"); eing.uebernehmen(); app.root.update()
check("Schließen mit Ungespeichertem: Knöpfe mit Verb", kn["weiter"]() is False and gefragt
      == [("Ordner-Angaben noch nicht gespeichert", "Speichern", "Nicht speichern")], gefragt)
gefragt.clear()
kn["in_fotos"]["knoepfe"][0].invoke()
warte(lambda: False, 1)
check("Klick auf „Speichern“: gespeichert, keine Nachfrage „nicht gespeichert“", gefragt == []
      and lies(b)["alben"] == ["Dezember"] and not kn["geaendert"](), (gefragt, lies(b)))
check("… danach schließt es ohne Frage", kn["weiter"]() is True and gefragt == [])
D.dreifach_frage, D.rueckfrage = alt_d, alt_r
dlg.destroy()

print("6) Schritt 406: getippt und gleich „Speichern“ geklickt - der Knopf rutscht beim Drücken nicht weg")
OA.ordner_angaben_speichern(b, "", alben=[], entfernt=[], offen=[])
D.rueckfrage = lambda *a, **k: False
app.ordner_angaben_oeffnen(); dlg = app.ordner_angaben_dialog
dlg.geometry("1300x860+20+20"); dlg.lift(); warte(lambda: False, 1)
kn = app.ordner_angaben_knoepfe
for nr, (feldname, text) in enumerate((("alben", "12"), ("tags", "Reise"))):
    eing = kn["in_fotos"]["eingaben"][1 if feldname == "alben" else 0]
    knopf = kn["in_fotos"]["knoepfe"][0]
    eing.feld.focus_force(); warte(lambda: False, 0.3)
    eing.feld_var.set(text); warte(lambda: False, 0.3)
    x, y = knopf.winfo_rootx() + knopf.winfo_width() // 2, knopf.winfo_rooty() + knopf.winfo_height() // 2
    def maus(ereignis):                                  # fester Bildschirmpunkt - wie die echte Maus
        knopf.event_generate(ereignis, x=x - knopf.winfo_rootx(), y=y - knopf.winfo_rooty())
    maus("<Enter>"); maus("<ButtonPress-1>")
    if dlg.focus_get() is eing.feld:
        knopf.focus_force()
    warte(lambda: False, 0.4)                            # Taste noch gedrückt
    check(f"{feldname}: Knopf bleibt unter der Maus", knopf.winfo_rooty() <= y < knopf.winfo_rooty() + knopf.winfo_height(),
          (y, knopf.winfo_rooty(), knopf.winfo_height()))
    if knopf.winfo_rooty() <= y < knopf.winfo_rooty() + knopf.winfo_height():
        maus("<ButtonRelease-1>")
    else:
        knopf.event_generate("<Leave>", state=0x100); maus("<ButtonRelease-1>")    # so verliert der Knopf den Klick
    warte(lambda: False, 0.5)
    check(f"{feldname}: gespeichert, Schließen fragt nicht", lies(b)[feldname] == [text] and not kn["geaendert"](), lies(b))
    check(f"{feldname}: Eingabe ist als Kästchen da", eing.feld_var.get() == "" and text in eing.tags(), eing.tags())
eing = kn["in_fotos"]["eingaben"][1]
eing.feld.focus_force(); warte(lambda: False, 0.2); eing.feld_var.set("Advent")
kn["in_fotos"]["eingaben"][0].feld.focus_force(); warte(lambda: False, 0.4)
check("mit Tab ins nächste Feld: gleich übernommen", "Advent" in eing.tags(), eing.tags())
D.rueckfrage = alt_r
dlg.destroy()

print("7) Schritt 407: kurzer Satz beim Herausnehmen")
SE = M["gui_seite_einstellungen"]
satz = SE._se_text("dialog", "schreiben", "heraus", anzahl=59,
                   liste=SE._se_text("dialog", "schreiben", "heraus_album", album="Dezember"))
check("Mehrzahl", satz == "Wird aus 59 Fotos genommen: Album „Dezember“ (samt Unteralben)", satz)
check("Einzahl, fester Tag", SE._se_text("dialog", "schreiben", "heraus", anzahl=1, liste=SE._se_text(
    "dialog", "schreiben", "heraus_tag", tag="Reise")) == "Wird aus 1 Foto genommen: fester Tag „Reise“")

if os.environ.get("BILD"):
    OA.ordner_angaben_speichern(b, "Reise", alben=["Dezember"]); OA.ordner_angaben_speichern(b, "Reise", alben=["Advent"])
    app.root.geometry("1300x900+0+0"); app.root.attributes("-alpha", 1.0); app.zeige_seite("alben"); geprueft()
    warte(lambda: False, 1); os.system("import -window root " + os.environ["BILD"])

try:
    fenster.destroy(); root.destroy()
except tk.TclError:
    pass
shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
