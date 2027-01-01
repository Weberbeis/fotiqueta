# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\\alle_tests.py
# Schritt 554: Funde der Code-Prüfung vom 30.12.2026 (Schritte 540-553) - gesperrte Datei beim Aufnahmedatum, Kurznamen mit „✓“/„?“,
# Ausschnitte beim Schreiben und Löschen, Übernahme von „Videos: nicht anfassen“, weniger Zeichenelemente in großen Gruppen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, json, time, tempfile, types, shutil

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)
J = os.path.join
try:
    import gc, importlib.util, tkinter as tk
    from PIL import Image
    gc.disable()
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})"); sys.exit(0)
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
gspec = importlib.util.spec_from_file_location("gui", J(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
M = sys.modules
EX, DB, FG, G, D = (M[n] for n in ("ft_exiftool", "dateinamen_bereinigen", "ft_gesichter", "gui_gesichter", "gui_dialoge"))
DB.PROTOKOLL_WURZEL = tempfile.mkdtemp()

print("1) Aufnahmedatum: gerade gesperrte Datei")
b = tempfile.mkdtemp()
for i in range(3):
    with open(J(b, f"IMG_{i}.jpg"), "wb") as d: d.write(b"x" * (i + 1))
rufe, gesperrt, _echt = [], [True], EX.run_exiftool
def lesen(args, **k):
    dateien = [a for a in args if a.endswith(".jpg")]; rufe.append(dateien)
    erg = [{"SourceFile": p, "Error": "Error opening file"} if gesperrt[0] and "IMG_1" in p else
           {"SourceFile": p, "DateTimeOriginal": "2020:05:06 07:08:09"} for p in dateien]
    return types.SimpleNamespace(stdout=json.dumps(erg), stderr="", returncode=0)
EX.run_exiftool = lesen; DB._AUFNAHMEDATEN.clear()
alt = DB.DATUM_LESER; DB.DATUM_LESER = None
erster = DB.plane_einsortieren(b); offen = [u["Datei"] for u in DB.LETZTE_UEBRIG]
check("gesperrt: bleibt vorerst liegen", len(erster) == 2 and offen == ["IMG_1.jpg"], (len(erster), offen))
gesperrt[0] = False; rufe.clear(); zweiter = DB.plane_einsortieren(b)
check("wieder frei: beim nächsten Plan dabei, ohne Neustart", len(zweiter) == 3 and DB.LETZTE_UEBRIG == [], (len(zweiter), DB.LETZTE_UEBRIG))
check("nur diese eine Datei neu gelesen", [[os.path.basename(p) for p in r] for r in rufe] == [["IMG_1.jpg"]], rufe)
rufe.clear(); DB.plane_einsortieren(b); check("danach ist auch sie gemerkt", rufe == [], rufe)
EX.run_exiftool = _echt; DB.DATUM_LESER = alt
if M["gui_system"].finde_exiftool("")[0]:
    leer = J(b, "leer.jpg"); open(leer, "wb").close()
    r = json.loads(EX.run_exiftool(["-j", "-q", "-q", "-DateTimeOriginal", "-Error", leer]).stdout)
    check("ExifTool meldet Unlesbares im Feld „Error“", bool(r and r[0].get("Error")), r)

print("2) Kurznamen")
K = G.kurzname
check("„✓“ davor: Vorname bleibt", K("✓ Annemarie Musterfrau-Beispiel") == "✓ Annemarie M.", K("✓ Annemarie Musterfrau-Beispiel"))
check("„?“ dahinter bleibt", K("Bernadette Mustermann-Beispiel?") == "Bernadette M.?", K("Bernadette Mustermann-Beispiel?"))
check("beides, sehr lang: höchstens 16 Zeichen", K("✓ Maximiliane-Theodora Muster?") == "✓ Maximiliane-…?" and len(K("✓ Maximiliane-Theodora Muster?")) == 16, K("✓ Maximiliane-Theodora Muster?"))
check("kurze und einfache Namen wie bisher", [K(x) for x in ("Anna", "✓ Anna", "Anna?", "Anna Musterfrau-Beispiel", "Anna-Magdalena-Theodora")]
      == ["Anna", "✓ Anna", "Anna?", "Anna M.", "Anna-Magdalena-…"], [K(x) for x in ("Anna Musterfrau-Beispiel", "Anna-Magdalena-Theodora")])
check("Klammerzusatz zählt nicht", K("✓ Anna Muster (Tante aus Musterdorf)") == "✓ Anna M.", K("✓ Anna Muster (Tante aus Musterdorf)"))

print("2b) Schritt 556: Hinweiszeile unter den Bildern passt in die Startgröße")
for sp in ("de", "en", "es"):
    with open(J(paket, "sprachen", sp, "gesichter.json"), encoding="utf-8") as d: texte = json.load(d)
    lang = {k: len(v) for q in (texte["hinweise"], texte["personen"], texte["tiere"]) for k, v in q.items()
            if isinstance(v, str) and (q is texte["hinweise"] or k in ("hinweis_u", "hinweis_e", "hinweis_pruefen", "hinweis_vorhanden")) and len(v) > 100}
    check(f"{sp}: höchstens 100 Zeichen", not lang, lang)

print("3) Ausschnitte: Foto nur kurz offen, beim Schreiben keine neuen")
h = tempfile.mkdtemp(); foto = J(h, "a.jpg"); Image.effect_noise((5000, 5000), 60).convert("RGB").save(foto, quality=90)
quellen, _lade = [], FG.lade_bild
FG.lade_bild = lambda p, voll=False: (quellen.append((p, voll)), _lade(p, voll))[1]
gut = FG.schneide_gross(foto, (100, 100, 60, 80), (5000, 5000), J(h, "z.jpg")); FG.lade_bild = _lade
check("Zerlegen aus dem Speicher, nicht aus der offenen Datei", gut and [v for _, v in quellen] == [False, True] and not any(isinstance(p, str) for p, _ in quellen), quellen)
w = object.__new__(G.GesichterFenster); w.app = types.SimpleNamespace(lauf=types.SimpleNamespace(laeuft=lambda: False), werte=dict)
w.fenster, w.gross, w.T, aufgaben = tk.Toplevel(root), None, G.GesichterFenster.T, []
w.od = types.SimpleNamespace(g={0: {"rel": "a.jpg"}}); w.vs = types.SimpleNamespace(zu_schreiben=lambda: [0])
w.aufgabe = lambda *a, **k: aufgaben.append(len(w._gross_liste)); w.hauptfenster_zeigen = lambda *a, **k: None
_ue = M["gui_einstellungen"].uebernehme_einstellungen; M["gui_einstellungen"].uebernehme_einstellungen = lambda *a, **k: None
liste = w._gross_liste = [("noch", "offen")] * 5
check("„In Fotos schreiben“: offene Ausschnitte verworfen", w.schreiben(bestaetigt=True) and aufgaben == [0] and w._gross_liste is liste, aufgaben)
M["gui_einstellungen"].uebernehme_einstellungen = _ue; w.fenster.destroy()

print("4) Gesichter-Daten löschen, während noch ein Ausschnitt fertig wird")
o = tempfile.mkdtemp(); bilder = J(o, "Gesichter", "bilder"); os.makedirs(bilder)
for i in range(3): open(J(bilder, f"{i}.jpg"), "w").close()
_weg, n = os.remove, [0]
def weg(p):
    _weg(p); n[0] += 1
    if n[0] == 3: open(J(bilder, "2_gross.jpg"), "w").close()
os.remove = weg
try: erg = FG.loesche_ordner(J(o, "Gesichter"))
finally: os.remove = _weg
check("auch der letzte ist weg", erg == (4, []) and not os.path.exists(J(o, "Gesichter")), (erg, os.path.exists(bilder)))
check("Ordner fehlt: nichts zu tun", FG.loesche_ordner(J(o, "Gesichter")) == (0, []))

print("5) Optionen: erste Übernahme")
def stand(name, zeit, **opt):
    p = J(DB.PROTOKOLL_WURZEL, name, DB.ASSISTENT_DATEI); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as d: json.dump({"optionen": opt}, d)
    os.utime(p, (zeit, zeit))
check("ohne Stände: leer", DB.optionen_lies() == {})
stand("a", 1000, videos="eigener", video_ziel="D:\\Videos"); stand("b", 2000, videos="monat", video_ziel="")
check("neuere Vorgabe: der selbst gewählte Video-Ordner gilt", DB.optionen_lies()["videos"] == "eigener")
stand("c", 3000, videos="nicht", video_ziel="")
check("zuletzt „nicht anfassen“: das gilt", DB.optionen_lies()["videos"] == "nicht", DB.optionen_lies())
stand("a", 4000, videos="eigener", video_ziel="D:\\Videos")
check("danach wieder eigener Ordner: der gilt", DB.optionen_lies()["videos"] == "eigener")

print("6) Große Gruppen: Rahmen und Schild nur bei geladenen Bildern")
aus = tempfile.mkdtemp()
Image.new("RGB", (128, 170), (0, 0, 250)).save(J(aus, "x.jpg"))
w = object.__new__(G.GesichterFenster); w.fenster = tk.Toplevel(root); w.fenster.geometry("900x500+20+20")
w.cv = tk.Canvas(w.fenster, bg="white"); w.cv.pack(fill="both", expand=True); w.kgr = tk.IntVar(value=120)
N = 1500; name = "Annemarie Musterfrau-Beispiel"
w.ansicht, w.gruppe, w.markiert, w.aktiv, w.vorher, w.bilder = list(range(N)), ("name",), set(), None, {}, {}
w.od = types.SimpleNamespace(ausschnitt_pfad=lambda i: J(aus, "x.jpg"), entsch={i: {"a": "name", "n": name} for i in range(N)})
w.vs = types.SimpleNamespace(p1=[name] * N, s1=[0.7] * N, ids=list(range(N)), stufe=lambda k: "hoch", status=lambda k: "name")
w.knoepfe_beschriften = lambda: None
def warte(s=0.3):
    ende = time.time() + s
    while time.time() < ende: root.update(); time.sleep(0.01)
warte(); w.zeichne_kacheln(); warte()
texte = {w.cv.itemcget(i, "text") for i in w.cv.find_all() if w.cv.type(i) == "text"}
check("bestätigte Kachel zeigt „✓ Annemarie M.“", "✓ Annemarie M." in texte and "✓ M." not in texte, texte)
da = [k for k in w.ansicht if w._rahmen_items[k]["schild"]]
check("Schild nur, wo ein Bild geladen ist", 0 < len(da) < 200 and set(da) == {k for k, _ in w.bilder}, (len(da), len(w.bilder)))
check("Zeichenelemente: höchstens 4 je Kachel und die sichtbaren Zusätze", len(w.cv.find_all()) <= 4 * N + 3 * len(da), len(w.cv.find_all()))
def reihenfolge(k):                                          # Rahmen unter dem Bild, Schild darüber
    alle = list(w.cv.find_all()); r = w._rahmen_items[k]
    kette = [r["rahmen"]] * bool(r["rahmen"]) + [w._bild_items[k], *r["schild"]]
    return [alle.index(i) for i in kette] == sorted(alle.index(i) for i in kette) and len(kette) == 3 + bool(r["dicke"])
check("Rahmen liegt unter dem Bild, Schild darüber", all(reihenfolge(k) for k in da[:10]))
w.cv.yview_moveto(1.0); w.gesichter_vorschau(); warte()
check("nach dem Rollen: auch die letzte Kachel hat ihr Schild", bool(w._rahmen_items[N - 1]["schild"]) and reihenfolge(N - 1))
try: root.destroy()
except tk.TclError: pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
