# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 441 (Code-Durchsicht der Schritte 426-440): „Ordner prüfen“ (nur Cloud, getaggte Namen, Ordnerwechsel, Stand),
# Liste aus dem Windows-Explorer einfügen, Ort in der Meldung nach „Rückgängig“.
import os, sys, gc, json, time, tempfile, importlib.util
paket = os.path.dirname(os.path.abspath(os.environ.get("FOTIQUETA_SKRIPT") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")))
sys.path.insert(0, paket)
gc.disable()
ok = fail = 0


def check(name, cond, info=""):
    global ok, fail
    if cond:
        ok += 1
        print("  OK  ", name)
    else:
        fail += 1
        print("  FAIL", name, "->", info)


import Fotiqueta_kern as ft
import ft_pruefung                    # lädt sonst erst die Seite
M = sys.modules
P, TE, OA, NA = M["ft_pruefung"], M["ft_tageditor"], M["ft_ordnerangaben"], M["ft_nacharbeiten"]
b = os.path.join(tempfile.mkdtemp(), "Bilder")
h = os.path.join(b, "Hochzeit")
os.makedirs(h)
for i, n in enumerate(("IMG_1234 (1).jpg", "IMG_2000 (1).jpg", "Baum.jpg")):
    with open(os.path.join(h, n), "wb") as f:
        f.write(b"\xff\xd8\xff\xda" + bytes([65 + i]) * (50 + i) + b"\xff\xd9")
TE.editor_lies_dateien = lambda pfade, abbruch=None, fortschritt=None, **k: {p: TE.editor_info({"SourceFile": p}) for p in pfade}

print("1) Prüfung")
_no = NA._nur_online
NA._nur_online = lambda st: True
e = P.ordner_pruefen(b)
pk = P.pruefung_punkte(e)
check("alles nur in der Cloud: nicht „Keine Fotos gefunden“", [p["schl"] for p in pk] == ["online"] and "3 Fotos" in pk[0]["titel"], pk)
NA._nur_online = _no
namen = lambda n, g: next(p for p in P.pruefung_punkte(dict(P.ordner_pruefen(b, namen_zaehlen=lambda o: (n, g)))) if p["schl"] == "namen")
p = namen(0, 2)
check("schlechte Namen nur bei getaggten Fotos: genannt, nicht „in Ordnung“", p["stufe"] == "info" and p["titel"].startswith("2 Dateinamen")
      and p["aktion"] == "bereinigen", p)
p = namen(3, 2)
check("beides: offen und „dazu 2“", p["stufe"] == "offen" and "3" in p["titel"] and p["text"].startswith("dazu 2"), p)
check("keine: in Ordnung", namen(0, 0)["stufe"] == "ok")
gemeldet = []
_z = M["ft_ausgabe"].zeile
M["ft_ausgabe"].zeile = lambda text, **k: gemeldet.append((text, k.get("phase"), k.get("nr")))
P.ordner_pruefen(b)
M["ft_ausgabe"].zeile = _z
check("Stand schon beim Ansehen der Dateien, drei Abschnitte in einem Balken", [g[1] for g in gemeldet if g[1]] == [(0, 3), (1, 3), (2, 3)]
      and ("Dateien ansehen: 3/3", None, 3) in gemeldet, gemeldet)

print("2) Ort nach „Rückgängig“")
foto = os.path.join(h, "Baum.jpg")
OA.ordner_angaben_speichern(h, [], "Musterdorf", "", "Österreich", offen=[])
check("Ort erledigt: nicht genannt (z. B. Fotos mit GPS)", OA.ordner_angaben_fuer_fotos([foto])["orte"] == [])
OA.ordner_angaben_als_offen_merken(h, ["ort"])
check("Ort offen: genannt", OA.ordner_angaben_fuer_fotos([foto])["orte"] == ["Musterdorf, Österreich"], OA.ordner_angaben_fuer_fotos([foto]))

print("3) Echtes Fenster")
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
    with open(os.path.join(h, "_Fotiqueta_KI_Tags.json"), "w", encoding="utf-8") as f:
        json.dump({"IMG_1234 (1).jpg": {}}, f)
    T = M["gui_texte"]
    check("Namen: noch nie getaggt und schon getaggt getrennt", T.bereinigen_zahlen(b) == (1, 1) and T.bereinigen_vorschlag(b) == 1,
          T.bereinigen_zahlen(b))
    pf = os.path.join(os.path.dirname(b), "gui.json")
    with open(pf, "w", encoding="utf-8") as f:
        json.dump({"BILD_ORDNER": b}, f)
    w = tk.Toplevel(root); w.withdraw()
    app = gui.App(w, pf)

    def warte(bed, sek=15):
        ende = time.time() + sek
        while time.time() < ende:
            root.update(); time.sleep(0.02)
            if bed():
                return True
        return False
    PR = M["ft_pruefung"]
    echt = PR.ordner_pruefen
    frei = []

    def langsam(*a, **k):
        while not frei:
            time.sleep(0.02)
        return echt(*a, **k)
    PR.ordner_pruefen = langsam
    anderer = os.path.join(os.path.dirname(b), "Anderer"); os.makedirs(anderer)
    app.pruefung_starten(); root.update()
    app.vars["BILD_ORDNER"].set(anderer); root.update()
    frei.append(1)
    warte(lambda: not app.lauf.laeuft() and not (app.pruefung_ergebnis or {}).get("laeuft"))
    check("Bilderordner während der Prüfung gewechselt: kein Ergebnis des alten Ordners", app.pruefung_ergebnis is None, app.pruefung_ergebnis)
    app.vars["BILD_ORDNER"].set('"' + b + '"'); root.update()
    app.pruefung_starten(); warte(lambda: "ordner" in (app.pruefung_ergebnis or {}))
    check("Pfad in Anführungszeichen: Ergebnis bleibt stehen", (app.pruefung_ergebnis or {}).get("fotos") == 3, app.pruefung_ergebnis)
    app.pruefung_veraltet()
    check("danach als veraltet markiert", app.pruefung_ergebnis.get("veraltet") is True)
    print("Schritt 445: „Ordner öffnen“ allein ändert nichts")
    paar = [os.path.join(h, n) for n in ("kopie.jpg", "Baum.jpg")]
    open(paar[0], "wb").close()
    app.pruefung_ergebnis = dict(app.pruefung_ergebnis, aehnlich=[tuple(paar)], veraltet=False)
    M["gui_system"].oeffne = lambda *a: None
    app.pruefung_aktion("ordner_oeffnen", h); app.pruefung_zurueck()
    check("geöffnet und nichts gelöscht: Ergebnis gilt weiter", not app.pruefung_ergebnis.get("veraltet"))
    os.remove(paar[0]); app.pruefung_zurueck()
    check("Foto gelöscht: Zahl nachgeführt statt „bitte erneut prüfen“ (Schritt 529)", not app.pruefung_ergebnis.get("veraltet")
          and not app.pruefung_ergebnis["aehnlich"] and app.pruefung_ergebnis.get("nachgezogen"), app.pruefung_ergebnis)
    print("Schritt 446: Tag-Editor nur mit den betroffenen Fotos")
    unter = os.path.join(h, "Unter"); os.makedirs(unter)
    zwei = [os.path.join(h, "Baum.jpg"), os.path.join(unter, "Baum2.jpg")]
    with open(zwei[1], "wb") as f:
        f.write(b"\xff\xd8\xff\xda" + b"x" * 50 + b"\xff\xd9")
    pk = PR.pruefung_punkte(dict(app.pruefung_ergebnis, aehnlich=[(zwei[1], zwei[0])]))
    pp = next(p for p in pk if p["schl"] == "aehnlich")
    check("Knöpfe: „Vergleichen“ zuerst (Schritt 530), Tag-Editor als zweiter", pp["aktion"] == "paare_vergleichen"
          and pp["zweite"] == ("paar_ansehen", [zwei[1], zwei[0]]), pp)
    check("gemeinsamer Ordner", PR.gemeinsamer_ordner(zwei) == h and PR.gemeinsamer_ordner([zwei[0]]) == h)
    app.ordner_angaben_schliessen = lambda: True
    app.pruefung_aktion(*pp["zweite"])
    te = app.tageditor_fenster
    te.fenster.geometry("900x600+-4000+0")
    warte(lambda: not te.liest and te.fotos)
    namen_von = lambda liste: sorted(os.path.basename(x) for x in liste)
    check("nur die beiden Fotos, beide markiert (auch aus dem Unterordner)", namen_von(te.sichtbare()) == ["Baum.jpg", "Baum2.jpg"]
          and namen_von(te.auswahl) == ["Baum.jpg", "Baum2.jpg"] and "2 Fotos" in te.filter_info.cget("text"),
          (namen_von(te.sichtbare()), namen_von(te.auswahl), te.filter_info.cget("text")))
    te.keine(); root.update()
    check("Esc zeigt alle", len(te.sichtbare()) == 4 and not te.filter_info.cget("text"), namen_von(te.sichtbare()))
    app.tageditor_oeffnen(h, auswahl=[zwei[0]], nur=True); root.update()
    check("schon offen: übernimmt die Auswahl", namen_von(te.sichtbare()) == ["Baum.jpg"], namen_von(te.sichtbare()))
    te.geschlossen = True; te.fenster.destroy()
    app.letzter_abschluss = None; app._abschluss_still = True
    app.sicherungen_abschluss("rueckgaengig", 1, 0, laeufe=(1, 1), angaben=dict(OA.ordner_angaben_fuer_fotos([foto]), offen=1))
    tipp = [t for a, t in app.letzter_abschluss[1] if a == "tipp"]
    check("Meldung nach „Rückgängig“ nennt den Ort und das „!“", len(tipp) == 1 and "Ort: Musterdorf" in tipp[0] and "„!“" in tipp[0], tipp)
    S = M["gui_stil"]
    f = tk.Toplevel(root); f.geometry("300x100+-4000+0")
    var = tk.StringVar(); t = S.TagEingabe(f, var); t.pack(); root.update()
    tk.Misc.clipboard_get = lambda self, **k: "Tennis; Fernseher; Restaurant"
    t.feld.event_generate("<<Paste>>"); root.update(); t.uebernehmen()
    check("„Markierungen“ aus dem Windows-Explorer: einzelne Tags", t.tags() == ["Tennis", "Fernseher", "Restaurant"], t.tags())
    for x in (f, w):
        x.destroy()
    root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
