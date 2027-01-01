# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 430 (Nutzer 17.12.2026): Seite „Ordner prüfen“ - doppelte Fotos (auch gleiches Bild mit anderen Tags),
# Dateinamen, Ort und Tags VOR dem Lauf, mit Empfehlung. Teil 1 ohne Fenster (Metadaten vorgegeben), Teil 2 echtes Fenster.
import os, sys, gc, json, time, shutil, hashlib, tempfile, importlib.util
SKRIPT = os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)
gc.disable()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
import ft_pruefung
M = sys.modules
P, TE, OA, NA, EX, AU = (M[n] for n in ("ft_pruefung", "ft_tageditor", "ft_ordnerangaben", "ft_nacharbeiten", "ft_exiftool",
                                        "ft_ausgabe"))
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


b = os.path.join(tempfile.mkdtemp(), "Bilder")
h = os.path.join(b, "Hochzeit")
os.makedirs(h); os.makedirs(os.path.join(b, "2017"))
metas = {}


def jpeg(pfad, bild, tags=b"", **meta):
    """Kleinstes JPEG-Gerüst: Kopf, ein Tag-Block (APP1), Bilddaten ab SOS, Ende."""
    block = b"\xff\xe1" + (len(tags) + 2).to_bytes(2, "big") + tags
    with open(pfad, "wb") as f:
        f.write(b"\xff\xd8" + block + b"\xff\xda" + bild + b"\xff\xd9")
    metas[os.path.normpath(pfad)] = dict({"SourceFile": pfad}, **meta)
    return pfad


TE.editor_lies_dateien = lambda pfade, abbruch=None, fortschritt=None, **k: {p: TE.editor_info(metas[p]) for p in pfade}

print("1) Doppelte")
a = jpeg(os.path.join(h, "IMG_1234.jpg"), b"A" * 500)
shutil.copy(a, os.path.join(h, "IMG_1234_1.jpg")); metas[os.path.join(h, "IMG_1234_1.jpg")] = {"SourceFile": os.path.join(h, "IMG_1234_1.jpg")}
c = jpeg(os.path.join(h, "WhatsApp_Bild_2025.jpg"), b"A" * 500, b"andere Tags", Subject=["Torte"])
d = jpeg(os.path.join(h, "IMG_2345.jpg"), b"B" * 500)                                  # gleich groß, anderes Bild
gleich, aehnlich = P.doppelte_finden([a, os.path.join(h, "IMG_1234_1.jpg"), c, d])
check("gleiche Datei gefunden, der Name ohne Zähler bleibt", gleich == [(os.path.join(h, "IMG_1234_1.jpg"), a)], gleich)
check("gleiches Bild mit anderen Tags gefunden", aehnlich == [(c, a)], aehnlich)
kaputt = os.path.join(b, "kaputt.jpg"); open(kaputt, "wb").write(b"\xff\xd8\xff"); leer = os.path.join(b, "leer.jpg"); open(leer, "wb").close()
check("beschädigte und leere Dateien stören nicht", P.doppelte_finden([kaputt, leer, a]) == ([], []) and P.db.jpeg_bilddaten_ab(kaputt) is None)
os.remove(kaputt); os.remove(leer)
try:
    P.doppelte_finden([a, c], abbruch=lambda: True); check("Stoppen", False)
except EX.ExifToolAbgebrochen:
    check("Stoppen", True)

print("2) Ergebnis und Empfehlung")
g = jpeg(os.path.join(b, "2017", "g.jpg"), b"C" * 90, GPSLatitude=48.2, GPSLongitude=14.3)
jpeg(os.path.join(b, "2017", "mit_ort.jpg"), b"D" * 80, City="Musterdorf", Subject=["Baum"])
vorher = {os.path.join(w, x): hashlib.md5(open(os.path.join(w, x), "rb").read()).hexdigest() for w, _, ds in os.walk(b) for x in ds}
e = P.ordner_pruefen(b, namen_zaehlen=lambda o: 3, nur_angaben=ft.nur_ordner_angaben_im_foto)
check("Zahlen", (e["fotos"], e["ohne_gps"], e["ohne_ort"], e["getaggt"], e["namen"]) == (6, 5, 4, 2, 3), e)
check("Ordner ohne Ort genannt", e["ohne_ort_ordner"] == [("Hochzeit", 4)], e["ohne_ort_ordner"])
pk = P.pruefung_punkte(e)
check("Reihenfolge der Arbeit", [(p["schl"], p["stufe"]) for p in pk] == [("doppelt", "offen"), ("aehnlich", "offen"),
      ("namen", "offen"), ("ort", "offen"), ("tags", "info")], pk)
check("„Ort eintragen“ führt zum Ordner, dem der Ort fehlt", next(p["ziel"] for p in pk if p["schl"] == "ort") == h)
check("Schritt 434: beim Ort steht, dass GPS-Daten unverändert bleiben", "GPS-Daten bleiben unverändert" in next(
      p["text"] for p in pk if p["schl"] == "ort"))
check("Empfehlung in einem Satz, „Doppelte löschen“ nur einmal", P.pruefung_empfehlung(pk) == (
      "Empfehlung: zuerst Doppelte löschen, dann Dateinamen bereinigen, dann den Ort eintragen, dann taggen.", "offen"),
      P.pruefung_empfehlung(pk))
OA.ordner_angaben_speichern(h, [], "Musterdorf", "", "Österreich")
e2 = P.ordner_pruefen(b)
check("Ort in den Ordner-Angaben eingetragen: erledigt, auch vor dem Lauf", e2["ohne_ort"] == 0 and e2["ohne_gps"] == 5, e2)
os.remove(os.path.join(h, OA.ORDNER_ANGABEN_DATEI))
check("kein Foto verändert", vorher == {os.path.join(w, x): hashlib.md5(open(os.path.join(w, x), "rb").read()).hexdigest()
                                        for w, _, ds in os.walk(b) for x in ds})
fertig = dict(e, gleich=[], aehnlich=[], namen=0, ohne_ort=0, ohne_ort_ordner=[])
check("nur noch taggen", P.pruefung_empfehlung(P.pruefung_punkte(fertig))[0] == "Alles bereit – Sie können die Fotos taggen.")
check("alles erledigt", P.pruefung_empfehlung(P.pruefung_punkte(dict(fertig, getaggt=6)))[1] == "ok")
check("leerer Ordner", [p["schl"] for p in P.pruefung_punkte(dict(fertig, fotos=0, verglichen=0))] == ["fotos"])
_no = NA._nur_online
gelesen = []
_alt = TE.editor_lies_dateien
TE.editor_lies_dateien = lambda pfade, *x, **k: gelesen.extend(pfade) or {}
NA._nur_online = lambda st: True
e3 = P.ordner_pruefen(b)
check("Dateien nur in der Cloud werden nicht geöffnet", not gelesen and e3["nur_online"] == 6 and not e3["gleich"], (gelesen, e3))
NA._nur_online, TE.editor_lies_dateien = _no, _alt

print("3) Seite im echten Fenster")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as ex:
    print(f"Ohne Fenster: nur Teil 1 und 2 ({ex})")
    root = None
if root:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.lade_modelle = lambda url: []
    for n in ("showinfo", "showwarning", "showerror"):
        setattr(gui.messagebox, n, lambda *a, **k: print("Meldung:", a[1:]))
    M["gui_system"].finde_exiftool = lambda *a, **k: ("exiftool", "13.66")
    pf = os.path.join(os.path.dirname(b), "gui.json")
    json.dump({"BILD_ORDNER": b}, open(pf, "w", encoding="utf-8"))
    f = tk.Toplevel(root); f.withdraw()
    app = gui.App(f, pf)
    app.root.geometry("1300x900+-4000+0"); app.root.deiconify()

    def warte(bed, sek=20):
        ende = time.time() + sek
        while time.time() < ende and not bed():
            app.root.update(); time.sleep(0.02)
        for _ in range(15):
            app.root.update(); time.sleep(0.02)

    def schild():
        l = app.nav_zahl["pruefen"]
        return l.cget("text") if l.winfo_manager() else ""
    app.zeige_seite("pruefen"); app.root.update()
    check("vor der Prüfung: „Prüfung starten“ blau, kein Schild", app.pruefung_start_knopf.art == "primaer" and schild() == ""
          and app.pruefung_erklaerung.winfo_manager())
    app.pruefung_start_knopf.invoke()
    check("während der Prüfung lässt sie sich stoppen (Schritt 484: links „⏸ Pause“ statt grauem Start)",
          app.pruefung_stopp_knopf is not None and app.pruefung_stopp_knopf.winfo_exists() and app.pruefung_stopp_knopf.aktiv
          and "Pause" in app.pruefung_start_knopf.cget("text"))
    warte(lambda: "ordner" in (app.pruefung_ergebnis or {}))
    check("Ergebnis: „!“ (Schritt 529), die offenen Punkte stehen im Hinweis",
          schild() == "!" and len(app.nav_zahl["pruefen"].hinweis.text.splitlines()) == 3, (schild(), app.pruefung_ergebnis))
    blau = [s for s, k in app.pruefung_knoepfe.items() if k.art == "primaer"]
    check("genau der nächste Schritt ist blau", blau == ["doppelt"] and app.pruefung_start_knopf.art == "sekundaer", blau)
    app.root.geometry("2400x900+-4000+0"); warte(lambda: False, 0.3)
    xs = {k.winfo_x() for k in app.pruefung_knoepfe.values()}
    check("Schritt 431: Knöpfe bündig links neben dem Text, auch im breiten Fenster", len(xs) == 1 and max(xs) < 1000, xs)
    app.pruefung_veraltet()
    check("danach etwas geändert: Schild weg, „Erneut prüfen“ blau", schild() == "" and app.pruefung_start_knopf.art == "primaer")
    aufrufe = []
    app.ordner_angaben_oeffnen = lambda o=None, z=None: aufrufe.append(o)
    app.pruefung_aktion("angaben", h)
    check("„Ort eintragen …“ öffnet die Ordner-Angaben beim richtigen Ordner", aufrufe == [h] and app.aktive_seite == "ordnerangaben")
    app.pruefung_aktion("taggen")
    check("„Fotos taggen“ führt auf die Seite", app.aktive_seite == "taggen")
    app.zeige_seite("pruefen"); app.root.update()
    w = app.ausgaben["pruefen"]
    check("Schritt 432: nach dem Seitenwechsel steht das Protokoll der Prüfung noch da", w.winfo_manager() and "Empfehlung" in w.get(
          "1.0", "end") and "Empfehlung" in app.fortschritt_text.cget("text") and not app.ausgaben["lauf"].winfo_manager(),
          app.fortschritt_text.cget("text"))
    app.vars["BILD_ORDNER"].set(h); warte(lambda: app.pruefung_ergebnis is None, 3)
    check("anderer Bilderordner: Ergebnis und Protokoll weg", app.pruefung_ergebnis is None and not w.get("1.0", "end").strip())
    try:
        f.destroy(); root.destroy()
    except tk.TclError:
        pass
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
