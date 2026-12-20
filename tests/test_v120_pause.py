# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 483/484 (Nutzer 19.12.2026: „Pause und weitermachen“, „Start wird zu Pause, Pause wird zu Start und Stoppen
# ist immer rechts aktiv. und das überall“): „Ordner prüfen“ und KI-Lauf - links ▶ Start → ⏸ Pause → ▶ Fortsetzen,
# rechts ■ Stoppen. Pause hält zwischen zwei Dateien bzw. vor dem nächsten Bild an.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, gc, time, shutil, threading, tempfile, importlib.util

paket = os.path.dirname(os.path.abspath(SKRIPT))
sys.path.insert(0, paket)

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

try:
    import tkinter as tk
    gc.disable()                                          # Schritt 425: kein Aufräumen im Hintergrund-Thread
    root = tk.Tk(); root.withdraw()
except Exception as ex:
    print(f"ÜBERSPRUNGEN: kein Fenster möglich ({ex})")
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen"); sys.exit(0)
os.environ["APPDATA"] = tempfile.mkdtemp()
spec = importlib.util.spec_from_file_location("Fotiqueta_kern", SKRIPT)
ft = importlib.util.module_from_spec(spec); sys.modules["Fotiqueta_kern"] = ft; spec.loader.exec_module(ft)
gspec = importlib.util.spec_from_file_location("gui", os.path.join(paket, "Fotiqueta.py"))
gui = importlib.util.module_from_spec(gspec); gspec.loader.exec_module(gui)
gui.lade_modelle = lambda url: []
for n in ("showinfo", "showwarning", "showerror"):
    setattr(gui.messagebox, n, lambda *a, **k: None)
pf = os.path.join(os.environ["APPDATA"], "Fotiqueta", "gui_einstellungen.json"); os.makedirs(os.path.dirname(pf))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
fenster.update()
knoepfe = lambda: [(k.cget("text"), k.art, k.aktiv) for k in app.pruefung_reihe.winfo_children()]

print("1) „Ordner prüfen“: links ▶/⏸, rechts immer ■")
app.zeige_seite("pruefen"); fenster.update()
check("vor der Prüfung: ▶ blau, ■ grau", knoepfe() == [("▶ Prüfung starten", "primaer", True), ("■ Stoppen", "stopp", False)],
      knoepfe())
pr_breiten = [app.pruefung_start_knopf.winfo_reqwidth()]
echt_laeuft = app.lauf.laeuft
app.lauf.laeuft = lambda: True
app.lauf.stopp_gewuenscht = False
app.pruefung_ergebnis = {"laeuft": True}
app.aufgabe_pausierbar = True
app._pruefung_start_zeigen("start", "primaer", laeuft=True); fenster.update()
check("läuft: links „⏸ Pause“, rechts ■ bedienbar",
      knoepfe() == [("Pause", "pause", True), ("■ Stoppen", "stopp", True)], knoepfe())
pr_breiten.append(app.pruefung_start_knopf.winfo_reqwidth())
app.fortschritt_text.configure(text="Doppelte Fotos suchen: 5/10")
app.pruefung_start_knopf.invoke(); fenster.update()
check("Pause: links „▶ Fortsetzen“ blau, ■ bleibt",
      knoepfe() == [("▶ Fortsetzen", "primaer", True), ("■ Stoppen", "stopp", True)] and ft.LAUF_PAUSE, knoepfe())
pr_breiten.append(app.pruefung_start_knopf.winfo_reqwidth())
check("Schritt 491: „Prüfung starten“, „Pause“, „Fortsetzen“ gleich breit", len(set(pr_breiten)) == 1, pr_breiten)
check("Anzeige „Pausiert · …“", app.fortschritt_text.cget("text") == "Pausiert · Doppelte Fotos suchen: 5/10",
      app.fortschritt_text.cget("text"))
app.aktualisiere_fortschritt("Doppelte Fotos suchen: 6/10", {"art": "aufgabe", "was": "pruefen", "nr": 6, "gesamt": 10})
check("Schritt 493: eine nachlaufende Zeile lässt „Pausiert · …“ stehen",
      app.fortschritt_text.cget("text") == "Pausiert · Doppelte Fotos suchen: 6/10", app.fortschritt_text.cget("text"))
app.aktualisiere_fortschritt("Doppelte Fotos suchen: 5/10", {"art": "aufgabe", "was": "pruefen", "nr": 5, "gesamt": 10})

print("2) Warten zwischen zwei Dateien")
ft.ABBRUCH_ANGEFORDERT = False
fertig = []
t = threading.Thread(target=lambda: fertig.append(app._pruefung_abbruch_oder_warten()), daemon=True)
t.start(); time.sleep(0.6)
check("in der Pause wartet die Prüfung", t.is_alive() and not fertig)
app.pruefung_start_knopf.invoke(); fenster.update()
t.join(2)
check("„▶ Fortsetzen“: sie läuft weiter (kein Abbruch)", fertig == [False] and not ft.LAUF_PAUSE, fertig)
check("Knöpfe wieder wie beim Laufen, Anzeige zurück", knoepfe()[0] == ("Pause", "pause", True)
      and app.fortschritt_text.cget("text") == "Doppelte Fotos suchen: 5/10", (knoepfe(), app.fortschritt_text.cget("text")))
app.lauf_pausieren()
fertig.clear()
t = threading.Thread(target=lambda: fertig.append(app._pruefung_abbruch_oder_warten()), daemon=True)
t.start(); time.sleep(0.4)
ft.ABBRUCH_ANGEFORDERT = True
t.join(2)
check("■ Stoppen während der Pause: Prüfung endet", fertig == [True], fertig)
ft.ABBRUCH_ANGEFORDERT = False
ft.LAUF_PAUSE = False
app.pruefung_ergebnis = None

print("2b) KI-Lauf: derselbe Aufbau")
ss = app.start_stopp
app.zeige_seite("taggen"); fenster.update()
zeige = lambda: (ss.knopf.cget("text"), ss.knopf.art, ss.knopf.aktiv, ss.stopp_anzeige.cget("text"), ss.stopp_anzeige.aktiv)
app.lauf.laeuft = lambda: False
app.start_knopf.configure(state="normal"); app.stopp_knopf.configure(state="disabled")
check("bereit: „▶ Start“ blau, „■ Stoppen“ grau rechts", zeige() == ("▶  Start", "primaer", True, "■  Stoppen", False), zeige())
breiten = [ss.knopf.winfo_reqwidth()]
_reihe = ss.knopf.master.pack_slaves()
check("■ steht rechts direkt neben ▶", ss.stopp_anzeige.master is ss.knopf.master
      and _reihe.index(ss.stopp_anzeige) == _reihe.index(ss.knopf) + 1, _reihe[:3])
app.lauf.laeuft = lambda: True
app.aufgabe_pausierbar = False
app.start_knopf.configure(state="disabled"); app.stopp_knopf.configure(state="normal")
ss._gesperrt_bis = 0; ss.zeigen()
check("Schritt 492: Aufgabe ohne Pause (Schreiben …) - „Pause“ grau, „■ Stoppen“ bedienbar",
      zeige() == ("Pause", "sekundaer", False, "■  Stoppen", True), zeige())
app.fortschritt_text.configure(text="Schreiben 3/9")
ss._klick(); app.lauf_pausieren(); fenster.update()
check("Schritt 492: … und kein „Pausiert“, auch nicht über lauf_pausieren", not ft.LAUF_PAUSE
      and app.fortschritt_text.cget("text") == "Schreiben 3/9", app.fortschritt_text.cget("text"))
check("Schritt 492: grauer Knopf gleich breit", ss.knopf.winfo_reqwidth() == breiten[0], (ss.knopf.winfo_reqwidth(), breiten))
app.aufgabe_pausierbar = True
ss.zeigen()
check("läuft: links „⏸ Pause“, rechts „■ Stoppen“ rot", zeige() == ("Pause", "pause", True, "■  Stoppen", True), zeige())
breiten.append(ss.knopf.winfo_reqwidth())
_gs = sys.modules["gui_stil"]
check("Schritt 490: „Pause“-Knopf in Infogelb (Nutzer: „zurück zu A mit unseren Farben“)",
      ss.knopf.cget("bg") == _gs.GELB_HELL and ss.knopf.cget("fg") == _gs.GELB_SCHRIFT, (ss.knopf.cget("bg"), ss.knopf.cget("fg")))
check("Schritt 490: „Pause“ mit gezeichnetem Symbol (kein Schriftzeichen)", bool(ss.knopf.cget("image"))
      and "⏸" not in ss.knopf.cget("text") and "❚" not in ss.knopf.cget("text"), ss.knopf.cget("image"))
app.erstes_bild_zeit = time.time() - 100
ss.knopf.invoke(); fenster.update()
check("Klick links: Pause, Knopf „▶ Fortsetzen“ blau", ft.LAUF_PAUSE and zeige()[:2] == ("▶  Fortsetzen", "primaer"), zeige())
check("„▶ Fortsetzen“ ohne Pause-Bild", str(ss.knopf.cget("image")) in ("", str(_gs.leer_bild())), ss.knopf.cget("image"))
breiten.append(ss.knopf.winfo_reqwidth())
check("Schritt 491: Start, Pause und Fortsetzen genau gleich breit (Stoppen hüpft nicht)", len(set(breiten)) == 1, breiten)
time.sleep(0.5)
vorher = app.erstes_bild_zeit
ss.knopf.invoke(); fenster.update()
check("Fortsetzen: Pause zählt nicht zur Zeit je Bild", not ft.LAUF_PAUSE and app.erstes_bild_zeit - vorher >= 0.45
      and zeige()[0] == "Pause", (app.erstes_bild_zeit - vorher, zeige()))
gestoppt = []
echt_stoppen = app.stoppen
app.stoppen = lambda: gestoppt.append(1)
ss.stopp_anzeige.invoke()
check("Klick rechts stoppt", gestoppt == [1])
app.stoppen = echt_stoppen
app.nav_arbeit_zeigen("taggen"); app.zeige_seite("pruefen")
app.lauf_pausieren(); fenster.update()
_nt = app.nav["taggen"][2]
check("in der Pause: Eintrag gelb, Statuszeile gelb", _nt.cget("bg") == _gs.GELB_HELL
      and app.fortschritt_text.cget("bg") == _gs.GELB_HELL)
app.stoppen(); fenster.update()
check("Stoppen aus der Pause: Pause aufgehoben, rechts „Wird gestoppt …“ grau",
      not ft.LAUF_PAUSE and zeige()[3] == "Wird gestoppt …" and not zeige()[4], zeige())
check("Schritt 492: … und sofort nichts mehr gelb (Seitenleiste, Schild, Statuszeile)", _nt.cget("bg") != _gs.GELB_HELL
      and not app.nav_zahl["taggen"].cget("image") and app.fortschritt_text.cget("bg") == _gs.KARTE,
      (_nt.cget("bg"), app.fortschritt_text.cget("bg")))
app.nav_arbeit_zeigen(None); app.zeige_seite("taggen"); fenster.update()
kern = open(os.path.join(paket, "Fotiqueta_kern.py"), encoding="utf-8").read()
check("Kern: wartet vor jedem Bild, solange Pause ist", "while E.LAUF_PAUSE and not E.ABBRUCH_ANGEFORDERT:" in kern)
app.lauf.stopp_gewuenscht = False
ft.ABBRUCH_ANGEFORDERT = False
app.lauf.laeuft = echt_laeuft
app.start_knopf.configure(state="normal"); app.stopp_knopf.configure(state="disabled")

print("2c) Schritt 486: Gesichter, Haustiere, Duplikate suchen")
import ft_einstellungen as E
ft.LAUF_PAUSE = True
erg = []
t = threading.Thread(target=lambda: erg.append(E.pause_abwarten()), daemon=True)
t.start(); time.sleep(0.5)
check("E.pause_abwarten wartet in der Pause", t.is_alive() and not erg)
ft.LAUF_PAUSE = False
t.join(2)
check("… und meldet die gewartete Zeit", erg and erg[0] >= 0.4, erg)
for datei, anzahl in (("ft_gesichter.py", 2), ("ft_tiere.py", 1), ("ft_nacharbeiten.py", 2)):
    q = open(os.path.join(paket, datei), encoding="utf-8").read()
    check(f"{datei}: Pause in den Schleifen ({anzahl})", q.count("E.pause_abwarten()") == anzahl, q.count("E.pause_abwarten()"))
for name, stopp, pause in (("Gesichter", app._gesichter_stopp, "gesichter_pause_knopf"),
                           ("Haustiere", app._tiere_stopp, "tiere_pause_knopf")):
    p = getattr(app, pause)
    stopp("normal", pause=True); fenster.update()
    reihe = p.master.pack_slaves()
    check(f"{name} suchen: „⏸ Pause“ links vom Stopp", p.winfo_manager() == "pack" and reihe.index(p) < len(reihe) - 1
          and str(p.cget("style")) == "Pause.TButton", (reihe, p.cget("style")))
    b_pause = p.winfo_reqwidth()
    ft.LAUF_PAUSE = True; app._pause_knoepfe_zeigen()
    check(f"{name}: in der Pause „▶ Fortsetzen“ blau", "Fortsetzen" in p.cget("text")
          and str(p.cget("style")) == "Fortsetzen.TButton", (p.cget("text"), p.cget("style")))
    check(f"{name}: Pause und Fortsetzen gleich breit (Schritt 491)", abs(p.winfo_reqwidth() - b_pause) <= 1,
          (b_pause, p.winfo_reqwidth()))
    ft.LAUF_PAUSE = False; app._pause_knoepfe_zeigen()
    stopp("normal", pause=False); fenster.update()
    check(f"{name} schreiben: keine Pause (läuft in einem Zug durch)", not p.winfo_manager())
    stopp("disabled"); fenster.update()
    check(f"{name}: ohne Aufgabe beide Knöpfe weg", not p.master.winfo_manager())
app._duplikate_stopp_zeigen(True); fenster.update()
reihe = app.duplikate_pause_knopf.master.pack_slaves()
check("Duplikate suchen: „⏸ Pause“ direkt links vom Stopp", reihe.index(app.duplikate_pause_knopf) + 1
      == reihe.index(app.duplikate_stopp_knopf), reihe)
app._duplikate_stopp_zeigen(False); fenster.update()
check("… nach der Suche beide weg", not app.duplikate_pause_knopf.winfo_manager() and not app.duplikate_stopp_knopf.winfo_manager())

print("2d) Schritt 489: wo pausiert ist - Seitenleiste und Statuszeile")
echt_laeuft = app.lauf.laeuft
app.lauf.laeuft = lambda: True
app.lauf.stopp_gewuenscht = False
app.aufgabe_pausierbar = True
app.zeige_seite("bereinigen"); fenster.update()
app.nav_arbeit_zeigen("bereinigen"); fenster.update()
schild = app.nav_zahl["bereinigen"]
check("läuft: Seitenleiste „…“", schild.cget("text") == "…", schild.cget("text"))
check("auf der Seite der Arbeit: keine kleinen Knöpfe unten", not app.status_knoepfe.winfo_manager())
app.zeige_seite("pruefen"); fenster.update()
sk = [k.cget("text") for k in app.status_knoepfe.pack_slaves()]
check("auf einer anderen Seite: „⏸ Pause“ und „■ Stoppen“ neben der Statuszeile",
      app.status_knoepfe.winfo_manager() and sk == ["Pause", "■  Stoppen"], sk)
app.status_pause.invoke(); fenster.update()
check("Pause von dort: Seitenleiste zeigt „⏸“ beim Eintrag der Arbeit", ft.LAUF_PAUSE and schild.cget("text") == "" and bool(schild.cget("image"))
      and "pausiert" in schild.hinweis.text, (schild.cget("text"), schild.hinweis.text))
check("… und unten „▶ Fortsetzen“ blau", app.status_pause.cget("text") == "▶  Fortsetzen" and app.status_pause.art == "primaer")
S = gui.gui_stil if hasattr(gui, "gui_stil") else sys.modules["gui_stil"]
check("Schritt 490: Pause in Infogelb - Schild in der Seitenleiste gelb", schild.cget("bg") == S.GELB_HELL, schild.cget("bg"))
_z, _s, _t = app.nav[app.nav_arbeit]
check("Schritt 491: der ganze Eintrag der angehaltenen Arbeit ist gelb", _z.cget("bg") == S.GELB_HELL
      and _t.cget("bg") == S.GELB_HELL and _t.cget("fg") == S.GELB_SCHRIFT, (_z.cget("bg"), _t.cget("fg")))
check("Schritt 490: Statuszeile „Pausiert · …“ gelb", app.fortschritt_text.cget("bg") == S.GELB_HELL
      and app.fortschritt_text.cget("fg") == S.GELB_SCHRIFT, app.fortschritt_text.cget("bg"))
app.status_pause.invoke(); fenster.update()
check("Fortsetzen von dort: wieder „…“", not ft.LAUF_PAUSE and schild.cget("text") == "…")
check("Schritt 491: nach „Fortsetzen“ ist der Eintrag nicht mehr gelb", _t.cget("bg") != S.GELB_HELL, _t.cget("bg"))
check("Schritt 490: nach „Fortsetzen“ Schild blau, Statuszeile wieder grau", schild.cget("bg") == S.AKZENT_HELL
      and app.fortschritt_text.cget("bg") == S.KARTE and app.fortschritt_text.cget("fg") == S.GRAU)
app.aufgabe_pausierbar = False
app.status_knoepfe_zeigen(); fenster.update()
check("Aufgabe ohne Pause (z. B. Schreiben): unten nur „■ Stoppen“",
      [k.cget("text") for k in app.status_knoepfe.pack_slaves()] == ["■  Stoppen"])
app.lauf.laeuft = echt_laeuft
app.nav_arbeit_zeigen(None); fenster.update()
check("nichts läuft: keine Knöpfe, kein Schild", not app.status_knoepfe.winfo_manager() and not schild.cget("image"))

print("3) Pause zählt nicht zur Restzeit, Ergebnis vollständig")
import ft_pruefung as P
h = tempfile.mkdtemp()
try:
    for i in range(4):
        open(os.path.join(h, f"v{i}.mp4"), "wb").write(b"V" * 1000)
    gewartet = [0]

    def einmal_warten():
        gewartet[0] += 1
        if gewartet[0] == 3:
            time.sleep(0.8)
        return False
    e = P.ordner_pruefen(h, abbruch=einmal_warten)
    check("Prüfung mit einer Pause mittendrin: 3 doppelte Videos", len(e["gleich"]) == 3, e["gleich"])
finally:
    shutil.rmtree(h, ignore_errors=True)
quelle = open(os.path.join(paket, "ft_pruefung.py"), encoding="utf-8").read()
check("Wartezeit rückt die Uhr des Teils nach", 'teil["start"] += dauer' in quelle)

print("4) Schritt 492: „Nacharbeiten“ löscht im Hintergrund - kein KI-Lauf, kein Beenden")
rufe = []


class _NF:
    _loescht = True

    def papierkorb_laeuft_melden(self):
        rufe.append("melden")
        return self._loescht

    def schliessen(self):
        rufe.append("schliessen")


ft.LAUF_PAUSE = False
app.lauf.laeuft = lambda: False
app.nacharbeiten_fenster = _NF()
echt_werte, echt_beenden = app.werte, app.alles_beenden
app.werte = lambda: rufe.append("werte") or echt_werte()
app.alles_beenden = lambda: rufe.append("beenden")
app.starten()
check("Start während des Löschens: Hinweis, kein Lauf", rufe == ["melden"], rufe)
rufe.clear()
app.beim_schliessen()
check("Beenden während des Löschens: Fenster „Nacharbeiten“ meldet sich, Programm bleibt offen", rufe == ["schliessen"], rufe)
app.werte, app.alles_beenden = echt_werte, echt_beenden
app.nacharbeiten_fenster = None
q = open(os.path.join(paket, "gui_nacharbeiten.py"), encoding="utf-8").read()
check("Fenster „Nacharbeiten“: papierkorb_laeuft_melden vorhanden", "def papierkorb_laeuft_melden(self):" in q)

root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
