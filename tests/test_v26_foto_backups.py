# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Prüft den Reiter "Sicherungen verwalten": Sicherungen finden (voller Pfad, UNC, *_original), wiederherstellen (inkl.
# KI-Protokoll) und löschen - Logik und ECHTES Fenster. Der echte Papierkorb wird dabei NICHT benutzt.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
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
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
sys.path.insert(0, paket)
import foto_backups as fb

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

stumm = lambda: contextlib.redirect_stdout(io.StringIO())

print("1) Original zur Sicherung (Umkehrung von sicherungs_ziel)")
S = r"C:\Users\Benutzer\Fotiqueta_Sicherung"
for o in (r"C:\Users\Benutzer\Bilder\2026\IMG_0001.jpg", r"D:\Fotos\a b\Bild (1).png", r"\\NAS\Fotos\2025\x.webp"):
    s = ft.sicherungs_ziel(o, S, pm=ntpath)
    if os.name == "nt":
        check(f"Hin und zurück: {o}", fb.original_zu(s, S) == o, (s, fb.original_zu(s, S)))
check("Alte Ablage (ohne Laufwerk) = unbekannt", os.name != "nt" or fb.original_zu(S + r"\2026\IMG.jpg", S) is None)

# --- Testumgebung: echte Dateien, Sicherungen wie von Fotiqueta angelegt ---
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
check("Halbe Kopien (.fotiqueta_tmp) werden nicht gelistet", len(fb.liste(sicherung, bilder, False)) == 4)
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
    print(f"   (übersprungen: kein Fenster möglich - {e})")
    root = None
if root is not None:
    gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
    gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
    gui.fb = fb
    gui.lade_modelle = lambda url: []
    antworten = []
    gui.messagebox.askyesno = lambda *a, **k: (antworten.append(a[1] if len(a) > 1 else ""), True)[1]
    gui.messagebox.showinfo = lambda *a, **k: antworten.append("INFO: " + (a[1] if len(a) > 1 else ""))
    gui.messagebox.showwarning = gui.messagebox.showinfo
    pf = os.path.join(tmp, "gui.json")
    json.dump({"BILD_ORDNER": bilder, "SICHERUNG_ORDNER": sicherung}, open(pf, "w", encoding="utf-8"))
    fenster = tk.Toplevel(root); fenster.withdraw()
    app = gui.App(fenster, pf)
    app.vars["BILD_ORDNER"].set(bilder); app.vars["SICHERUNG_ORDNER"].set(sicherung)
    app._abschluss_still = True          # Schritt 224: Abschlussfenster nicht zeigen, Inhalt steht in letzter_abschluss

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

    check("Reiter nach Arbeitsablauf, 'Sicherungen' vor 'Ordner bereinigen' (ganz rechts; Schritt 51, "
          "'Gesichter' seit Schritt 71, ab Schritt 90 neben 'Fotos taggen'; 'Haustiere' seit Schritt 188)",
          gui.REITER == ["Fotos taggen", "Gesichter", "Haustiere", "Metadaten schreiben", "Schlagwörter",
                         "KI-Einstellungen", "Ordner prüfen", "Inhaltsverzeichnis", "Sicherungen", "Ordner bereinigen"], gui.REITER)
    import tkinter.font as _tf
    _reiter_schrift = _tf.Font(family=gui.REITER_SCHRIFT[0], size=gui.REITER_SCHRIFT[1])
    check("Ausgabe bricht lange Zeilen um, Folgezeilen eingerückt (Schritt 32)",
          app.log.cget("wrap") == "word" and int(app.log.tag_cget("umbruch", "lmargin2") or 0) > 0)
    app.schreibe("[1/1] [Fertig] x.jpg -> " + "lang " * 80)
    check("Neue Ausgabezeilen tragen die Einrückung", "umbruch" in app.log.tag_names("end-2l"), app.log.tag_names("end-2l"))
    check("Mindestbreite gemessen (Reiter und Kopfzeile passen)", app.mindestbreite() >= 900
          and app.mindestbreite() >= app.kopf_rahmen.winfo_reqwidth(), app.mindestbreite())
    _leiste = sum(_reiter_schrift.measure(n) + 32 for n in gui.REITER)    # Text + Innenabstand 2 x 14 + Rand
    check("Reiterleiste passt in die Mindestbreite des Fensters (Schritt 32)",
          _leiste + 20 <= app.mindestbreite(), (_leiste, app.mindestbreite()))
    check("Startansicht: Läufe", app.backup_ansicht.get() == gui.ANSICHT_LAEUFE)

    print("6b) Kopfbereich: ohne Überschrift, Links zu Anleitung, Release Notes und Update-Prüfung")
    def alle_texte(w):
        t = []
        try: t.append(str(w.cget("text")))
        except Exception: pass
        for k in w.winfo_children(): t += alle_texte(k)
        return t
    check("Keine Überschrift 'Was soll bearbeitet werden?'", not any("Was soll bearbeitet" in t for t in alle_texte(fenster)))
    check("Drei Links im Kopf", list(app.doku_links) == ["Nach Updates suchen", "Release Notes", "Anleitung"]
          or set(app.doku_links) == {"Anleitung", "Release Notes", "Nach Updates suchen"}, list(app.doku_links))
    geoeffnet = []
    alt_oeffne, alt_adresse, alt_ordner = gui.oeffne, gui.oeffne_adresse, gui.programm_ordner
    gui.oeffne = lambda p: geoeffnet.append(("datei", p))
    gui.oeffne_adresse = lambda a: geoeffnet.append(("web", a))
    prog = os.path.join(tmp, "Programm", "dist"); os.makedirs(prog)
    gui.programm_ordner = lambda: prog
    neben = os.path.join(prog, f"Anleitung_Fotiqueta_V{ft.VERSION}.pdf"); open(neben, "wb").write(b"%PDF")
    oben = os.path.join(tmp, "Programm", f"Release_Notes_Fotiqueta_V{ft.VERSION}.pdf"); open(oben, "wb").write(b"%PDF")
    check("Anleitung neben der EXE gefunden", gui.finde_dokument("Anleitung_Fotiqueta") == neben)
    check("Release Notes eine Ebene über der EXE (dist) gefunden", gui.finde_dokument("Release_Notes_Fotiqueta") == oben)
    # Schritt 77: Hinweise der Doku-Links nennen kein Dateiformat
    for _t in ("Anleitung", "Release Notes"):
        _h = app.doku_links[_t].hinweis.text
        check(f"Hinweis '{_t}' ohne Dateiformat", _h.startswith(f"{_t} öffnen") and "PDF" not in _h
              and "TXT" not in _h.upper().replace("TEXT", ""), _h)
    # Schritt 73: Release-Notes als Textdatei haben Vorrang vor einem alten PDF
    txt = os.path.join(prog, f"Release_Notes_Fotiqueta_V{ft.VERSION}.txt"); open(txt, "w").write("Release-Notes")
    check("Release Notes als TXT bevorzugt", gui.finde_dokument("Release_Notes_Fotiqueta") == txt)
    check("Anleitung bleibt PDF (TXT dort nicht gesucht)", not gui.finde_dokument("Anleitung_Fotiqueta").endswith(".txt"))
    # Schritt 462: Ersatz auf GitHub sind die Release-Notes der Programmsprache in „Anleitung“ (Schritt 73: vorher TXT)
    check("GitHub-Ersatz der Release-Notes in „Anleitung“", gui.dokument_adresse("Release_Notes_Fotiqueta").endswith("/Release_Notes.md")
          and "/Anleitung/" in gui.dokument_adresse("Release_Notes_Fotiqueta"), gui.dokument_adresse("Release_Notes_Fotiqueta"))
    os.remove(txt)
    # Schritt 74: Programmsymbol
    gui.programm_ordner = alt_ordner
    sp = gui.symbol_pfad()
    check("Programmsymbol Fotiqueta.ico gefunden", sp is not None and sp.endswith("Fotiqueta.ico"), sp)
    if sp:
        from PIL import Image as _Bild
        with _Bild.open(sp) as _ico:
            _groessen = set(_ico.info.get("sizes", []))
        check("Symbol enthält 16 und 256 px", {(16, 16), (32, 32), (256, 256)} <= _groessen, _groessen)
    check("Hauptfenster hat das Symbol", os.name != "nt" or app.symbol == sp, app.symbol)
    gui.programm_ordner = lambda: prog
    check("Ohne Symboldatei: kein Absturz, Standardsymbol", gui.symbol_pfad() is None and gui.setze_symbol(root) is None)

    # Schritt 75: Desktop-Verknüpfung (Desktop und EXE nur im Testordner); Startmenü (Schritt 450) prüft test_v108
    if os.name == "nt":
        V = gui.ft_verknuepfung
        alt_desktop, alt_exe, alt_frage, alt_info = V.desktop_ordner, gui.programm_exe, gui.messagebox.askyesno, gui.messagebox.showinfo
        desk = os.path.join(tmp, "Desktop"); os.makedirs(desk)
        exe = os.path.join(tmp, "Neu", "Fotiqueta.exe"); os.makedirs(os.path.dirname(exe)); open(exe, "wb").close()
        alt_ort = os.path.join(tmp, "Alt", "Fotiqueta.exe"); os.makedirs(os.path.dirname(alt_ort)); open(alt_ort, "wb").close()
        lnk = os.path.join(desk, V.NAME)
        fragen, antwort = [], [True]
        V.desktop_ordner = lambda: desk
        alt_start, alt_waehle, V.startmenue_ordner = V.startmenue_ordner, gui.waehle_knopf, lambda: None      # NIE ins echte Startmenü
        gui.waehle_knopf = lambda eltern, text, optionen, **k: (fragen.append(k["kopf"]), optionen[0 if antwort[0] else -1][1])[1]
        gui.messagebox.askyesno = lambda *a, **k: (fragen.append(a[1]), antwort[0])[1]
        gui.messagebox.showinfo = lambda *a, **k: None
        gui.messagebox.showwarning = gui.messagebox.showinfo
        try:
            if os.path.exists(app.verknuepfung_merker()):
                os.remove(app.verknuepfung_merker())
            V.schreibe_merker(app.verknuepfung_merker(), bereinigen_gefragt=True)   # Hinweis aus Schritt 91 unten
            gui.programm_exe = lambda: None
            app.verknuepfung_beim_start()
            check("Start aus Python: keine Rückfrage, keine Verknüpfung", not fragen and not os.path.exists(lnk))
            gui.programm_exe = lambda: exe
            app.verknuepfung_beim_start()
            check("Erster Start der EXE: eine Rückfrage, Ja legt die Verknüpfung an",
                  len(fragen) == 1 and V.gleicher_pfad(V.ziel_von(lnk), exe), (fragen, V.ziel_von(lnk)))
            app.verknuepfung_beim_start()
            check("Verknüpfung passt: keine weitere Rückfrage", len(fragen) == 1, fragen)
            os.remove(lnk)
            app.verknuepfung_beim_start()
            check("Selbst gelöscht: nicht erneut fragen", len(fragen) == 1 and not os.path.exists(lnk), fragen)
            V.lege_an(alt_ort, lnk)
            app.verknuepfung_beim_start()
            check("Zeigt auf alten Ort: Umstellen angeboten und umgestellt",
                  len(fragen) == 2 and "umgestellt" in fragen[-1] and V.gleicher_pfad(V.ziel_von(lnk), exe), fragen)
            V.lege_an(alt_ort, lnk); antwort[0] = False
            gui.programm_exe = lambda: os.path.join(tmp, "Neu2", "Fotiqueta.exe")
            app.verknuepfung_beim_start(); app.verknuepfung_beim_start()
            check("Umstellen abgelehnt: für diese EXE nur einmal gefragt",
                  len(fragen) == 3 and V.gleicher_pfad(V.ziel_von(lnk), alt_ort), fragen)
            gui.programm_exe = lambda: exe
            check("Menüpunkt legt die Verknüpfung an", app.verknuepfung_anlegen() == lnk
                  and V.gleicher_pfad(V.ziel_von(lnk), exe))
            gui.programm_exe = lambda: None
            check("Menüpunkt beim Start aus Python: nur Hinweis", app.verknuepfung_anlegen() is None)
            check("Desktop des Benutzers wird gefunden", alt_desktop() and os.path.isdir(alt_desktop()), alt_desktop())
            # Schritt 91: einmaliger Hinweis „Dateinamen vorher bereinigen?“ nach der Installation
            V.schreibe_merker(app.verknuepfung_merker(), bereinigen_gefragt=False)
            fragen.clear(); antwort[0] = True
            check("Start aus Python: kein Bereinigen-Hinweis", app.bereinigen_hinweis() is False and not fragen)
            gui.programm_exe = lambda: exe
            check("Erster Start der EXE: Hinweis, Ja wechselt zum Reiter „Ordner bereinigen“",
                  app.bereinigen_hinweis() is True and len(fragen) == 1 and "Dateinamen" in fragen[0]
                  and app._reiter_name() == "Ordner bereinigen", (fragen, app._reiter_name()))
            check("Danach nie wieder gefragt", app.bereinigen_hinweis() is False and len(fragen) == 1)
            # Schritt 94: nach der Installation kommt der Bereinigen-Tipp ALS ERSTES, dann die Verknüpfungsfrage
            os.remove(app.verknuepfung_merker())
            if os.path.exists(lnk):
                os.remove(lnk)
            fragen.clear(); antwort[0] = False
            app.verknuepfung_beim_start()
            check("Erster Start: zuerst Bereinigen-Tipp, danach Verknüpfungsfrage",
                  len(fragen) == 2 and "Dateinamen" in fragen[0] and "Verknüpfung" in fragen[1], fragen)
            app.zeige_reiter("Fotos taggen")
        finally:
            V.desktop_ordner, gui.programm_exe = alt_desktop, alt_exe
            V.startmenue_ordner, gui.waehle_knopf = alt_start, alt_waehle
            gui.messagebox.askyesno, gui.messagebox.showinfo = alt_frage, alt_info
            gui.messagebox.showwarning = gui.messagebox.showinfo
    app.doku_links["Anleitung"].aktion(None)
    check("Klick auf 'Anleitung' öffnet das PDF", geoeffnet[-1:] == [("datei", neben)], geoeffnet)
    os.remove(neben); geoeffnet.clear()
    gui.oeffne_dokument("Anleitung_Fotiqueta")
    check("PDF fehlt: Fassung auf GitHub im Browser", geoeffnet and geoeffnet[-1][0] == "web"
          and geoeffnet[-1][1].startswith(ft.PROJEKT_URL) and geoeffnet[-1][1].endswith(".md"), geoeffnet)
    check("Versionen vergleichen", gui.versions_tupel("v26.11.20") == (26, 11, 20) and gui.versions_tupel("x") is None)
    check("Neuere Version erkannt", gui.update_meldung("26.11.20", "v26.12.3")[0] is True)
    check("Gleiche Version = aktuell", gui.update_meldung("26.11.20", "v26.11.20") == (False, "Die installierte Version V26.11.20 ist aktuell."))
    check("Ältere Version online = aktuell", gui.update_meldung("26.12.01", "v26.11.20")[0] is False)
    alt_online = gui.neueste_version_online
    gui.neueste_version_online = lambda timeout=10: ("v99.1.1", ft.PROJEKT_URL + "/releases/tag/v99.1.1")
    antworten.clear(); geoeffnet.clear()
    app.nach_updates_suchen()
    ende = time.time() + 5
    while not antworten and time.time() < ende:
        fenster.update(); time.sleep(0.05)
    check("Update vorhanden: Rückfrage und Release-Seite geöffnet", any("neuere Version" in x for x in antworten)
          and geoeffnet == [("web", ft.PROJEKT_URL + "/releases/tag/v99.1.1")], (antworten, geoeffnet))
    def offline(timeout=10): raise OSError("keine Verbindung")
    gui.neueste_version_online = offline
    antworten.clear(); geoeffnet.clear()
    app.nach_updates_suchen()
    ende = time.time() + 5
    while not antworten and time.time() < ende:
        fenster.update(); time.sleep(0.05)
    check("Keine Verbindung: Hinweis, Release-Seite auf Wunsch", any("nicht erreichbar" in x for x in antworten)
          and geoeffnet == [("web", ft.PROJEKT_URL + "/releases")], (antworten, geoeffnet))
    gui.neueste_version_online, gui.oeffne, gui.oeffne_adresse, gui.programm_ordner = alt_online, alt_oeffne, alt_adresse, alt_ordner
    schrift = gui.tkfont.nametofont("TkDefaultFont")
    check("Spalte 'Lauf vom' breit genug für Datum und Uhrzeit (auch bei Windows-Skalierung)",
          int(app.lauf_baum.column("lauf", "width")) >= schrift.measure("20.11.2026 19:55") + 10,
          (app.lauf_baum.column("lauf", "width"), schrift.measure("20.11.2026 19:55")))
    check("Spalte 'Größe' breit genug für '552,9 MB'",
          int(app.lauf_baum.column("groesse", "width")) >= schrift.measure("552,9 MB") + 10)
    check("Spalte 'Status' (Läufe) breit genug für 'zurückgenommen am …' (Schritt 34)",
          int(app.lauf_baum.column("status", "width")) >= schrift.measure("zurückgenommen am 21.11.2026 06:20") + 10
          and int(app.lauf_baum.column("status", "width")) >= schrift.measure(gui.LAUF_STATUS_UNVOLLSTAENDIG) + 10)
    check("Spalte 'Status' (Einzelne Fotos) breit genug für alle Status",
          all(int(app.backup_baum.column("status", "width")) >= schrift.measure(s) + 10
              for s in (fb.STATUS_DA, fb.STATUS_FEHLT, fb.STATUS_UNBEKANNT)))
    check("Spalte 'Gesichert in' breit genug für 'Lauf vom …'",
          int(app.backup_baum.column("lauf", "width")) >= schrift.measure("Lauf vom 20.11.2026 19:55") + 10)
    check("Standard: 'Nur Fotos aus dem gewählten Bilderordner' ist aus", app.backup_nur_ordner.get() is False)
    app.backup_nur_ordner.set(True)
    app.backup_ansicht.set(gui.ANSICHT_FOTOS); app.backup_ansicht_wechseln(aktualisieren=False)
    e = app.backups_aktualisieren()
    check("Liste im Fenster: 3 Sicherungen (Bilderordner)", len(app.backup_baum.get_children()) == 3,
          len(app.backup_baum.get_children()))
    check("Info-Zeile mit Anzahl", "3 Sicherungen" in app.backup_info.cget("text"), app.backup_info.cget("text"))
    app.backup_nur_ordner.set(False); app.backups_aktualisieren()
    check("Filter aus: auch andere Ordner (3 = a, b, weg)", len(app.backup_baum.get_children()) == 3)
    app.backup_nur_ordner.set(True); app.backups_aktualisieren()

    with open(a, "ab") as f:
        f.write(b"-WIEDER-GETAGGT")
    iid_a = [i for i, x in app.backup_eintraege.items() if x["original"] == a][0]
    iid_weg = [i for i, x in app.backup_eintraege.items() if os.path.basename(x["original"]) == "weg.jpg"][0]
    app.backup_baum.selection_set([iid_a, iid_weg])
    antworten.clear(); app.backups_wiederherstellen(); warte()
    check("Rückfrage nennt Anzahl und übersprungene", any("1 Foto aus der Sicherung" in x and "übersprungen" in x for x in antworten),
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
    check("Zwei Läufe gelistet, neuester oben", len(zeilen) == 2 and zeilen[0][3] == "1" and zeilen[1][3] == "2", zeilen)
    check("Spalte 'Art' nennt die Herkunft (Schritt 161)", all(z[1] == ft.ART_TAGGEN for z in zeilen), zeilen)
    check("Herkunft steht im Kopf des Laufs", all(l["kopf"].get("art") == ft.ART_TAGGEN for l in app.lauf_eintraege.values()))
    check("Alte Läufe ohne 'art': aus dem Modell abgeleitet",
          fb.lauf_art({"modell": "Gesichter"}) == ft.ART_GESICHTER
          and fb.lauf_art({"modell": "Tag-Editor"}) == ft.ART_TAGEDITOR
          and fb.lauf_art({"modell": "qwen3-vl-8b"}) == ft.ART_TAGGEN and fb.lauf_art({}) == ft.ART_TAGGEN
          and fb.lauf_art({"art": ft.ART_NEU_TAGGEN, "modell": "x"}) == ft.ART_NEU_TAGGEN)
    iid_a = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_a][0]
    iid_b = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_b][0]
    knopf = app.markier_knoepfe[str(app.lauf_baum)]
    check("Knopf 'Alle markieren' auch bei den Läufen (Schritt 35)", knopf.cget("text") == gui.MARKIEREN_TEXT)
    app.alle_markieren_umschalten(app.lauf_baum)
    check("Erster Druck: alle Läufe markiert, Knopf heißt 'Auswahl aufheben'",
          set(app.lauf_baum.selection()) == set(app.lauf_baum.get_children()) and knopf.cget("text") == gui.AUFHEBEN_TEXT)
    app.alle_markieren_umschalten(app.lauf_baum)
    check("Zweiter Druck: Auswahl aufgehoben, Knopf wieder 'Alle markieren'",
          not app.lauf_baum.selection() and knopf.cget("text") == gui.MARKIEREN_TEXT)
    app.lauf_baum.selection_set([iid_a]); fenster.update()
    app.alle_markieren_umschalten(app.lauf_baum)
    check("Nur teilweise markiert: Druck markiert alle", set(app.lauf_baum.selection()) == set(app.lauf_baum.get_children()))
    # Einzelne abwählen per Klick (Schritt 36): Klick auf eine Zeile schaltet nur diese um
    app.zeige_reiter("Sicherungen")     # Schritt 78: Seite liegt in einer RollSeite
    fenster.deiconify(); fenster.update(); time.sleep(0.2); fenster.update()
    erste = app.lauf_baum.get_children()[0]
    bbox = app.lauf_baum.bbox(erste)
    app.lauf_baum.selection_set(app.lauf_baum.get_children()); fenster.update()   # Reiterwechsel lädt die Liste neu
    if bbox:
        ereignis = types.SimpleNamespace(x=bbox[0] + 5, y=bbox[1] + bbox[3] // 2, state=0)
        r = app.lauf_baum.klick(ereignis)
        check("Klick bei 'alle markiert' wählt nur diese Zeile ab", r == "break" and erste not in app.lauf_baum.selection()
              and len(app.lauf_baum.selection()) == len(app.lauf_baum.get_children()) - 1,
              (r, erste, app.lauf_baum.selection()))
        check("Knopf nach Abwählen wieder 'Alle markieren'", knopf.cget("text") == gui.MARKIEREN_TEXT or
              (fenster.update() or knopf.cget("text") == gui.MARKIEREN_TEXT))
        app.lauf_baum.klick(ereignis)
        check("Zweiter Klick markiert sie wieder", erste in app.lauf_baum.selection())
        check("Strg-Klick bleibt Standard (Handler greift nicht ein)",
              app.lauf_baum.klick(types.SimpleNamespace(x=ereignis.x, y=ereignis.y, state=4)) is None)
    else:
        check("Zeile sichtbar für Klicktest", False, "keine bbox")
    fenster.withdraw()
    app.backups_aktualisieren()
    check("Nach 'Liste aktualisieren': Knopf wieder 'Alle markieren'", knopf.cget("text") == gui.MARKIEREN_TEXT)
    iid_a = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_a][0]
    iid_b = [i for i, l in app.lauf_eintraege.items() if l["id"] == lauf_b][0]
    app.lauf_baum.selection_set([iid_a])
    antworten.clear(); app.laeufe_rueckgaengig(); warte()
    check("Älterer Lauf allein: Hinweis auf neueren Lauf, nichts geändert",
          any("Neuere Läufe" in x for x in antworten) and open(p2, "rb").read() == b"ORIG-2+A+B", antworten)
    app.lauf_baum.selection_set([iid_a, iid_b])
    antworten.clear(); app.laeufe_rueckgaengig(); warte()
    check("Rückfrage nennt beide Läufe und Fotoanzahl", any("2 Läufe rückgängig" in x and "2 Fotos (3 Sicherungen)" in x
                                                              for x in antworten), antworten)
    check("Ohne Überschneidung nur die Fotoanzahl", gui.fotos_text_fuer_laeufe(
        [{"anzahl": 1, "bilder": [{"original": p1}]}, {"anzahl": 1, "bilder": [{"original": p2}]}]) == "2 Fotos")
    check("Fotos wieder im Ursprungszustand", open(p1, "rb").read() == b"ORIG-1" and open(p2, "rb").read() == b"ORIG-2")
    # Schritt 224 (Nutzer 30.11.2026: „es fehlt mir ein Fenster nach ENDE der Wiederherstellung“)
    _k, _ab = getattr(app, "letzter_abschluss", ("", []))
    check("Abschlussfenster nach „rückgängig machen“: Kopf, Fotos, Läufe, digiKam-Tipp",
          _k == "Läufe rückgängig gemacht" and ("ergebnis", "Zurückgesetzt: 2 Fotos") in _ab       # Schritt 400: 2 Fotos (3 Sicherungen in 2 Läufen)
          and ("modus", "Läufe zurückgenommen: 2 von 2") in _ab and any(a == "sicherung" for a, _ in _ab), (_k, _ab))
    app.sicherungen_abschluss("rueckgaengig", 0, 34, laeufe=(0, 4))
    _k, _ab = app.letzter_abschluss
    check("Abschlussfenster mit Problemen: Kopf, Hinweis aufs Protokoll, Läufe bleiben, kein digiKam-Tipp",
          _k == "Rückgängig machen mit Problemen" and any(a == "ansehen" and "34 Fotos konnten nicht" in t for a, t in _ab)
          and any("rückgängig möglich" in t for _, t in _ab) and not any(a == "sicherung" for a, _ in _ab), (_k, _ab))
    app.sicherungen_abschluss("loeschen", 1, 0, was="geloescht_laeufe")
    check("Abschlussfenster nach dem Löschen: Einzahl, Papierkorb", app.letzter_abschluss[0] == "Löschen abgeschlossen"
          and ("ergebnis", "Gelöscht: 1 Lauf (in den Papierkorb)") in app.letzter_abschluss[1], app.letzter_abschluss)
    daten = json.load(open(prot, encoding="utf-8"))
    check("KI-Protokoll wie vor Lauf A (eins.jpg ohne Eintrag, zwei.jpg 'Alt')",
          "eins.jpg" not in daten and daten.get("zwei.jpg", {}).get("subject") == ["Alt"], daten)
    check("Ergebnis: 'Wiederherstellen ohne Fehler abgeschlossen.'",
          "Wiederherstellen ohne Fehler abgeschlossen." in app.log.get("1.0", "end"))
    zeilen = [app.lauf_baum.item(i, "values") for i in app.lauf_baum.get_children()]
    check("Beide Läufe als zurückgenommen angezeigt", all("zurückgenommen" in z[5] for z in zeilen), zeilen)

    print("7b) Einzelne Fotos: mehrere Sicherungen je Foto markiert -> älteste oder neueste wählen (Schritt 38)")
    S = lambda lauf, orig: {"lauf": lauf, "original": orig}
    liste_ = [S("2026-11-21_06-15-00", "a"), S("2026-11-21_06-08-00", "a"), S("2026-11-21_06-27-00", "a"),
              S("2026-11-21_06-15-00", "b"), S(fb.ALTE_SICHERUNG, "c"), S("2026-11-21_06-08-00", "c")]
    check("Mehrfach gesicherte Fotos gezählt", gui.mehrfach_gesicherte_fotos(liste_) == 2)
    alt_ = gui.eine_sicherung_je_foto(liste_, aelteste=True)
    neu_ = gui.eine_sicherung_je_foto(liste_, aelteste=False)
    check("Älteste je Foto (Einmal-Sicherung gilt als älteste)",
          sorted((e["original"], e["lauf"]) for e in alt_) ==
          [("a", "2026-11-21_06-08-00"), ("b", "2026-11-21_06-15-00"), ("c", fb.ALTE_SICHERUNG)], alt_)
    check("Neueste je Foto", sorted((e["original"], e["lauf"]) for e in neu_) ==
          [("a", "2026-11-21_06-27-00"), ("b", "2026-11-21_06-15-00"), ("c", "2026-11-21_06-08-00")], neu_)
    open(p2, "wb").write(b"SPAETER-GEAENDERT")
    app.backup_ansicht.set(gui.ANSICHT_FOTOS); app.backup_ansicht_wechseln()
    alt_frage = gui.waehle_knopf
    gefragt = []
    for wahl, erwartet in (("neu", b"ORIG-2+A"), ("alt", b"ORIG-2")):
        gui.waehle_knopf = lambda eltern, text, optionen, w=wahl: (gefragt.append((text, optionen)), w)[1]
        app.backups_aktualisieren(); app.backups_alle_markieren()
        gefragt.clear(); app.backups_wiederherstellen(); warte()
        check(f"Rückfrage nennt die Fotos mit mehreren Sicherungen ({wahl})",
              any("Für 1 Foto sind mehrere Sicherungen markiert" in t for t, o in gefragt), gefragt)
        check(f"{'Älteste' if wahl == 'alt' else 'Neueste'} Sicherung zurückgeholt", open(p2, "rb").read() == erwartet,
              open(p2, "rb").read())
    check("Knöpfe klar beschriftet statt Ja/Nein (Schritt 40)",
          gefragt and [b for b, w in gefragt[-1][1]] == ["Älteste Sicherung", "Neueste Sicherung", "Abbrechen"], gefragt)
    gui.waehle_knopf = lambda eltern, text, optionen: None
    open(p2, "wb").write(b"BLEIBT")
    app.backups_aktualisieren(); app.backups_alle_markieren(); app.backups_wiederherstellen(); warte()
    check("Abbrechen: nichts wiederhergestellt", open(p2, "rb").read() == b"BLEIBT")
    gui.waehle_knopf = alt_frage
    # Echter Dialog: Knopf drücken liefert dessen Wert, Esc/Schließen den Abbruch-Wert
    def notbremse():                              # falls etwas schiefgeht: Dialog nach 5 s schließen statt hängen
        try: gui.LETZTER_DIALOG[0].destroy()
        except Exception: pass
    fenster.after(300, lambda: gui.LETZTER_DIALOG[1][1].invoke())
    nb = fenster.after(5000, notbremse)
    check("Dialog: Knopf 'Neueste Sicherung' liefert 'neu'",
          gui.waehle_knopf(fenster, "Test", [("Älteste Sicherung", "alt"), ("Neueste Sicherung", "neu"),
                                              ("Abbrechen", None)]) == "neu")
    fenster.after_cancel(nb)
    fenster.after(300, lambda: gui.LETZTER_DIALOG[1][-1].invoke())       # Knopf "Abbrechen"
    nb = fenster.after(5000, notbremse)
    check("Dialog: Esc/Schließen = Abbrechen", gui.waehle_knopf(fenster, "Test", [("A", "a"), ("Abbrechen", None)]) is None)
    fenster.after_cancel(nb)
    open(p2, "wb").write(b"ORIG-2")
    app.backup_ansicht.set(gui.ANSICHT_LAEUFE); app.backup_ansicht_wechseln()

    print("8) Läufe löschen (ohne echten Papierkorb)")
    fb_alt = fb.in_papierkorb
    fb.in_papierkorb = lambda pfade: False
    app.lauf_baum.selection_set(app.lauf_baum.get_children())
    antworten.clear(); app.laeufe_loeschen(); warte(); warte()
    fb.in_papierkorb = fb_alt
    check("Rückfragen Löschen + endgültig", any("Sicherungen von 2 Läufen" in x for x in antworten)
          and any("ENDGÜLTIG" in x for x in antworten), antworten)
    check("Lauf-Ordner gelöscht, Liste leer", fb.alle_laeufe(ls) == [] and not app.lauf_baum.get_children())
    check("Fotos bleiben", os.path.isfile(p1) and os.path.isfile(p2))
    fenster.destroy(); root.destroy()

print("9) Schritt 131: Wiederherstellen wartet, wenn das Foto kurz gesperrt ist")
import tempfile as _tf
_d = _tf.mkdtemp()
_orig, _sich = os.path.join(_d, "foto.jpg"), os.path.join(_d, "sicherung.jpg")
open(_orig, "wb").write(b"NEU"); open(_sich, "wb").write(b"ALT-STAND")
_echt_replace, _pause = os.replace, fb.ERSETZEN_PAUSE
fb.ERSETZEN_PAUSE = 0
_versuche = []
def _gesperrt(n):
    def ersetze(a, b):
        _versuche.append(1)
        if len(_versuche) <= n:
            raise PermissionError(5, "Zugriff verweigert (Test)")
        return _echt_replace(a, b)
    return ersetze
try:
    os.replace = _gesperrt(2)
    fb._kopiere_zurueck(_sich, _orig)
    check("Zweimal gesperrt, dann frei: Foto zurückgeholt", open(_orig, "rb").read() == b"ALT-STAND"
          and len(_versuche) == 3, len(_versuche))
    open(_orig, "wb").write(b"NEU"); _versuche.clear()
    os.replace = _gesperrt(99)
    try:
        fb._kopiere_zurueck(_sich, _orig)
        _fehler = None
    except PermissionError as e:
        _fehler = e
    check("Dauerhaft gesperrt: Fehler nach allen Versuchen, Foto unverändert", _fehler is not None
          and len(_versuche) == fb.ERSETZEN_VERSUCHE and open(_orig, "rb").read() == b"NEU", len(_versuche))
    check("... keine Zwischendatei bleibt liegen", not os.path.exists(_orig + fb.TMP_ENDUNG))
finally:
    os.replace, fb.ERSETZEN_PAUSE = _echt_replace, _pause

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
