# Teil des Testpakets fuer Foto_tagger. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Sicherungen verwalten": Sicherungen finden (voller Pfad, UNC, *_original), wiederherstellen (inkl.
# KI-Protokoll) und löschen - Logik und ECHTES Fenster. Der echte Papierkorb wird dabei NICHT benutzt.
import os as _os
SKRIPT = _os.environ.get("FOTO_TAGGER_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Foto_tagger_kern.py")
import sys, types, os, io, json, time, ntpath, tempfile, contextlib, importlib.util

for name, attrs in {"openai": ["OpenAI", "BadRequestError"], "geopy": [], "geopy.geocoders": ["Nominatim"]}.items():
    try:
        __import__(name)
    except ImportError:
        m = types.ModuleType(name)
        for a in attrs:
            setattr(m, a, type(a, (Exception,), {"__init__": lambda s, *a, **k: None}))
        sys.modules[name] = m

paket = os.path.dirname(os.path.abspath(SKRIPT))
spec = importlib.util.spec_from_file_location("Foto_tagger_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Foto_tagger_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
import foto_backups as fb

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())

print("1) Original zur Sicherung (Umkehrung von sicherungs_ziel)")
S = r"C:\Users\Benutzer\Foto_tagger_Sicherung"
for o in (r"C:\Users\Benutzer\Bilder\2026\IMG_0001.jpg", r"D:\Fotos\a b\Bild (1).png", r"\\NAS\Fotos\2025\x.webp"):
    s = ft.sicherungs_ziel(o, S, pm=ntpath)
    if os.name == "nt":
        check(f"Hin und zurück: {o}", fb.original_zu(s, S) == o, (s, fb.original_zu(s, S)))
check("Alte Ablage (ohne Laufwerk) = unbekannt", os.name != "nt" or fb.original_zu(S + r"\2026\IMG.jpg", S) is None)

# --- Testumgebung: echte Dateien, Sicherungen wie vom Foto-Tagger angelegt ---
tmp = tempfile.mkdtemp()
bilder = os.path.join(tmp, "Bilder"); andere = os.path.join(tmp, "Andere")
sicherung = os.path.join(tmp, "Sicherung")
for o in (os.path.join(bilder, "2026"), andere):
    os.makedirs(o)
ft.SICHERUNG_ORDNER = sicherung; ft.BILD_ORDNER = bilder
def foto(pfad, inhalt):
    open(pfad, "wb").write(inhalt); t = time.time() - 86400 * 400; os.utime(pfad, (t, t))
a = os.path.join(bilder, "2026", "a.jpg"); b = os.path.join(bilder, "b.jpg"); c = os.path.join(andere, "c.jpg")
for p in (a, b, c):
    foto(p, b"ORIGINAL-" + os.path.basename(p).encode())
    ft.sichere_original(p)
    with open(p, "ab") as f:
        f.write(b"-GETAGGT")                     # Foto nach dem Taggen
weg = os.path.join(bilder, "weg.jpg"); foto(weg, b"ORIGINAL-weg"); ft.sichere_original(weg); os.remove(weg)
json.dump({os.path.normcase(os.path.join("2026", "a.jpg")): {"subject": ["Hund"]},
           "b.jpg": {"subject": ["Katze"]}, "anderes.jpg": {"subject": ["X"]}},
          open(os.path.join(bilder, fb.KI_PROTOKOLL), "w", encoding="utf-8"))

print("2) Auflisten")
alle = fb.liste(sicherung, bilder, nur_bilderordner=False)
nur = fb.liste(sicherung, bilder, nur_bilderordner=True)
check("Alle 4 Sicherungen gefunden", len(alle) == 4, [e["original"] for e in alle])
check("Filter Bilderordner: 3 (ohne Andere\\c.jpg)", len(nur) == 3 and all(fb.liegt_unter(e["original"], bilder) for e in nur))
status = {os.path.basename(e["original"]): e["status"] for e in alle}
check("Status: vorhanden / fehlt", status.get("a.jpg") == fb.STATUS_DA and status.get("weg.jpg") == fb.STATUS_FEHLT, status)
check("Größe und Datum gelesen", all(e["groesse"] > 0 and e["zeit"] for e in alle))
open(ft.sicherungs_ziel(b) + fb.TMP_ENDUNG, "wb").write(b"x")
check("Halbe Kopien (.foto_tagger_tmp) werden nicht gelistet", len(fb.liste(sicherung, bilder, False)) == 4)
os.remove(ft.sicherungs_ziel(b) + fb.TMP_ENDUNG)
check("Fehlender Sicherungsordner: leere Liste", fb.liste(os.path.join(tmp, "gibtsnicht"), bilder) == [])
check("Größentext", fb.groesse_text(1536) == "1,5 KB" and fb.groesse_text(500) == "500 Bytes")

print("3) Wiederherstellen")
mtime_vorher = os.path.getmtime(ft.sicherungs_ziel(a))
with stumm() as aus:
    r = fb.wiederherstellen([e for e in nur if os.path.basename(e["original"]) in ("a.jpg", "b.jpg")])
check("Zwei wiederhergestellt, kein Fehler", r == (2, 0), r)
check("Inhalt wieder Original", open(a, "rb").read() == b"ORIGINAL-a.jpg" and open(b, "rb").read() == b"ORIGINAL-b.jpg")
check("Dateidatum des Originals zurück", abs(os.path.getmtime(a) - mtime_vorher) < 2)
check("Sicherung bleibt erhalten", os.path.isfile(ft.sicherungs_ziel(a)))
prot = json.load(open(os.path.join(bilder, fb.KI_PROTOKOLL), encoding="utf-8"))
check("KI-Protokoll: Einträge der Fotos entfernt, andere bleiben", list(prot) == ["anderes.jpg"], prot)
check("Zusammenfassung in der Ausgabe", "Wiederhergestellt: 2 | Fehler: 0" in aus.getvalue(), aus.getvalue()[-200:])
check("c.jpg (nicht markiert) unverändert", open(c, "rb").read().endswith(b"-GETAGGT"))

print("4) Löschen (endgültig - ohne echten Papierkorb)")
ziel_c = ft.sicherungs_ziel(c)
with stumm() as aus:
    r = fb.loeschen([e for e in alle if e["original"] == c], sicherung, endgueltig=True)
check("Eine Sicherung gelöscht", r == (1, 0, False) and not os.path.exists(ziel_c), r)
check("Leere Ordner im Sicherungsordner entfernt", not os.path.exists(os.path.dirname(ziel_c)))
check("Sicherungsordner selbst bleibt", os.path.isdir(sicherung))
check("Foto selbst bleibt", os.path.isfile(c))
fb_alt = fb.in_papierkorb
fb.in_papierkorb = lambda pfade: False
with stumm():
    r = fb.loeschen([e for e in alle if os.path.basename(e["original"]) == "weg.jpg"], sicherung)
check("Papierkorb nicht möglich: nichts gelöscht, Rückfrage nötig", r[2] is True and r[0] == 0
      and os.path.isfile([e for e in alle if os.path.basename(e["original"]) == "weg.jpg"][0]["sicherung"]), r)
fb.in_papierkorb = fb_alt

print("5) *_original neben den Bildern (kein Sicherungsordner)")
o2 = os.path.join(tmp, "Ohne"); os.makedirs(o2)
foto(os.path.join(o2, "x.jpg"), b"NEU"); foto(os.path.join(o2, "x.jpg_original"), b"ALT")
l2 = fb.liste("", o2)
check("*_original gefunden und zugeordnet", len(l2) == 1 and l2[0]["original"] == os.path.join(o2, "x.jpg"), l2)
with stumm():
    fb.wiederherstellen(l2)
check("*_original wiederhergestellt", open(os.path.join(o2, "x.jpg"), "rb").read() == b"ALT")

print("6) Reiter im echten Fenster")
try:
    import tkinter as tk
    root = tk.Tk(); root.withdraw()
except Exception as e:
    print(f"   (übersprungen: kein Fenster möglich - {e})")
    root = None
if root is not None:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Foto_tagger_GUI.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.fb = fb
    gui.lade_modelle = lambda url: []
    antworten = []
    gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
    gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
    pf = os.path.join(tmp, "gui.json")
    json.dump({"BILD_ORDNER": bilder, "SICHERUNG_ORDNER": sicherung}, open(pf, "w", encoding="utf-8"))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.vars["BILD_ORDNER"].set(bilder); app.vars["SICHERUNG_ORDNER"].set(sicherung)

    def warte(sek=20):
        ende = time.time() + sek
        while time.time() < ende:
            fenster.update()
            if not app.lauf.laeuft() and app.lauf.q.empty() and not getattr(app, "nach_ende", None):
                for _ in range(5):
                    fenster.update(); time.sleep(0.05)
                if not app.lauf.laeuft():
                    return
            time.sleep(0.05)

    check("Reiter 'Sicherungen verwalten' vor 'Dateinamen' (ganz rechts)",
          gui.REITER[-2:] == ["Sicherungen verwalten", "Dateinamen"], gui.REITER)
    check("Startansicht: Läufe", app.backup_ansicht.get() == gui.ANSICHT_LAEUFE)
    check("Standard: 'Nur Fotos aus dem gewählten Bilderordner' ist aus", app.backup_nur_ordner.get() is False)
    app.backup_nur_ordner.set(True)
    app.backup_ansicht.set(gui.ANSICHT_FOTOS); app.backup_ansicht_wechseln(aktualisieren=False)
    e = app.backups_aktualisieren()
    check("Liste im Fenster: 3 Sicherungen (Bilderordner)", len(app.backup_baum.get_children()) == 3,
          len(app.backup_baum.get_children()))
    check("Info-Zeile mit Anzahl", "3 Sicherung(en)" in app.backup_info.cget("text"), app.backup_info.cget("text"))
    app.backup_nur_ordner.set(False); app.backups_aktualisieren()
    check("Filter aus: auch andere Ordner (3 = a, b, weg)", len(app.backup_baum.get_children()) == 3)
    app.backup_nur_ordner.set(True); app.backups_aktualisieren()

    with open(a, "ab") as f:
        f.write(b"-WIEDER-GETAGGT")
    iid_a = [i for i, x in app.backup_eintraege.items() if x["original"] == a][0]
    iid_weg = [i for i, x in app.backup_eintraege.items() if os.path.basename(x["original"]) == "weg.jpg"][0]
    app.backup_baum.selection_set([iid_a, iid_weg])
    antworten.clear(); app.backups_wiederherstellen(); warte()
    check("Rückfrage nennt Anzahl und übersprungene", any("1 Foto(s)" in x and "übersprungen" in x for x in antworten),
          antworten)
    check("Foto wiederhergestellt", open(a, "rb").read() == b"ORIGINAL-a.jpg")
    check("Ergebnis farbig: 'Wiederherstellen ohne Fehler abgeschlossen.'",
          "Wiederherstellen ohne Fehler abgeschlossen." in app.log.get("1.0", "end"))

    fb_alt = fb.in_papierkorb
    fb.in_papierkorb = lambda pfade: False           # Papierkorb "geht nicht" -> Rückfrage endgültig
    app.backups_aktualisieren()
    app.backups_alle_markieren()
    antworten.clear(); app.backups_loeschen(); warte(); warte()
    fb.in_papierkorb = fb_alt
    check("Rückfrage Papierkorb + endgültig", any("Papierkorb" in x for x in antworten)
          and any("ENDGÜLTIG" in x for x in antworten), antworten)
    check("Alle Sicherungen des Bilderordners gelöscht", fb.liste(sicherung, bilder, True) == [])
    check("Liste danach leer", len(app.backup_baum.get_children()) == 0)
    check("Fotos selbst unverändert da", os.path.isfile(a) and os.path.isfile(b))

    app.lauf.thread = types.SimpleNamespace(is_alive=lambda: True)
    antworten.clear(); app.backups_loeschen()
    check("Sperre während eines Vorgangs", any("läuft gerade" in x for x in antworten), antworten)
    app.lauf.thread = None

    print("7) Läufe: zwei Läufe ändern dieselben Fotos - rückgängig in richtiger Reihenfolge")
    lb = os.path.join(tmp, "LaufBilder"); ls = os.path.join(tmp, "LaufSicherung"); os.makedirs(lb)
    p1, p2 = os.path.join(lb, "eins.jpg"), os.path.join(lb, "zwei.jpg")
    foto(p1, b"ORIG-1"); foto(p2, b"ORIG-2")
    prot = os.path.join(lb, fb.KI_PROTOKOLL)
    json.dump({"zwei.jpg": {"subject": ["Alt"], "status": "done"}}, open(prot, "w", encoding="utf-8"))
    ft.BILD_ORDNER = lb; ft.SICHERUNG_ORDNER = ls; ft.SICHERUNG_ERSTELLEN = True
    ft.NUR_ANALYSIEREN = False; ft.NUR_VERGLEICHEN = False

    def simulierter_lauf(dateien, neu_tag):
        ft.starte_lauf_sicherung("test-modell")
        daten = json.load(open(prot, encoding="utf-8"))
        for p in dateien:
            k = os.path.basename(p)
            ft.sichere_fuer_lauf(p, daten.get(k), prot, k)
            with open(p, "ab") as f:
                f.write(b"+" + neu_tag.encode())
            daten[k] = {"subject": [neu_tag], "status": "done"}
        json.dump(daten, open(prot, "w", encoding="utf-8"))
        lid = ft.LAUF["id"]
        ft.beende_lauf_sicherung()
        time.sleep(1.1)
        return lid

    lauf_a = simulierter_lauf([p1, p2], "A")
    lauf_b = simulierter_lauf([p2], "B")
    app.vars["BILD_ORDNER"].set(lb); app.vars["SICHERUNG_ORDNER"].set(ls)
    app.backup_ansicht.set(gui.ANSICHT_LAEUFE); app.backup_ansicht_wechseln()
    zeilen = [app.lauf_baum.item(i, "values") for i in app.lauf_baum.get_children()]
    check("Zwei Läufe gelistet, neuester oben", len(zeilen) == 2 and zeilen[0][2] == "1" and zeilen[1][2] == "2", zeilen)
    iid_a = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_a][0]
    iid_b = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_b][0]
    app.lauf_baum.selection_set([iid_a])
    antworten.clear(); app.laeufe_rueckgaengig(); warte()
    check("Älterer Lauf allein: Hinweis auf neueren Lauf, nichts geändert",
          any("Neuere Läufe" in x for x in antworten) and open(p2, "rb").read() == b"ORIG-2+A+B", antworten)
    app.lauf_baum.selection_set([iid_a, iid_b])
    antworten.clear(); app.laeufe_rueckgaengig(); warte()
    check("Rückfrage nennt beide Läufe und Fotoanzahl", any("2 Lauf/Läufe" in x and "3 Foto(s)" in x for x in antworten), antworten)
    check("Fotos wieder im Ursprungszustand", open(p1, "rb").read() == b"ORIG-1" and open(p2, "rb").read() == b"ORIG-2")
    daten = json.load(open(prot, encoding="utf-8"))
    check("KI-Protokoll wie vor Lauf A (eins.jpg ohne Eintrag, zwei.jpg 'Alt')",
          "eins.jpg" not in daten and daten.get("zwei.jpg", {}).get("subject") == ["Alt"], daten)
    check("Ergebnis: 'Wiederherstellen ohne Fehler abgeschlossen.'",
          "Wiederherstellen ohne Fehler abgeschlossen." in app.log.get("1.0", "end"))
    zeilen = [app.lauf_baum.item(i, "values") for i in app.lauf_baum.get_children()]
    check("Beide Läufe als zurückgenommen angezeigt", all("zurückgenommen" in z[4] for z in zeilen), zeilen)

    print("8) Läufe löschen (ohne echten Papierkorb)")
    fb_alt = fb.in_papierkorb
    fb.in_papierkorb = lambda pfade: False
    app.lauf_baum.selection_set(app.lauf_baum.get_children())
    antworten.clear(); app.laeufe_loeschen(); warte(); warte()
    fb.in_papierkorb = fb_alt
    check("Rückfragen Löschen + endgültig", any("Sicherungen von 2 Lauf/Läufen" in x for x in antworten)
          and any("ENDGÜLTIG" in x for x in antworten), antworten)
    check("Lauf-Ordner gelöscht, Liste leer", fb.alle_laeufe(ls) == [] and not app.lauf_baum.get_children())
    check("Fotos bleiben", os.path.isfile(p1) and os.path.isfile(p2))
    fenster.destroy(); root.destroy()

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
