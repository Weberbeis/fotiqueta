# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 396 (Nutzertest 16.12.2026): Sicherung aus den Ordner-Angaben heißt „Ordner-Angaben“, Abkürzungen der
# Beschreibung („IPTV“) gelten auch für die Tags, das Protokoll gibt der Seite nach einer Aufgabe den Platz zurück.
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
K, T, RS, SI, FS = M["ft_ki"], M["ft_tags"], M["ft_rechtschreibung"], M["gui_seite_sicherungen"], M["ft_sicherung"]
SP, TE = M["ft_sprache"], M["ft_tageditor"]
tmp = tempfile.mkdtemp()

print("1) Abkürzungen wie in der Beschreibung")
alt_richtig = RS.ist_richtig
KENNT = {"stop", "halt", "box", "router", "haus"}
RS.ist_richtig = lambda w: w.lower() in KENNT


def tags(beschr, *t, vok=None):
    return K.parse_ki_antwort(json.dumps({"beschreibung": beschr, "tags": list(t)}), vok or {})[1]


alt_bestand, alt_formen = T.BESTAND, T.LAUF_FORMEN
try:
    T.BESTAND, T.LAUF_FORMEN = {}, {}
    B = "Ein Router mit IPTV-Box und einem Zettel mit der SSID."
    check("„Iptv“/„Ssid“ werden „IPTV“/„SSID“", tags(B, "Iptv", "SSID", "Router") == ["IPTV", "SSID", "Router"],
          tags(B, "Iptv", "SSID", "Router"))
    check("auch im zusammengesetzten Tag", tags(B, "Iptv-Box", "Iptv Box") == ["IPTV-Box", "IPTV Box"], tags(B, "Iptv-Box", "Iptv Box"))
    check("Teil eines Wortes bleibt", tags(B, "Iptvbox") == ["Iptvbox"], tags(B, "Iptvbox"))
    check("ohne Abkürzung in der Beschreibung bleibt der Tag", tags("Ein Router.", "Iptv") == ["Iptv"])
    check("normales Wort auf einem Schild bleibt („STOP“)", tags("Ein Schild mit STOP am Haus.", "Stop") == ["Stop"])
    check("Marke bleibt („LIDL“)", tags("Ein Schild mit LIDL am Haus.", "Lidl") == ["Lidl"], tags("Ein Schild mit LIDL am Haus.", "Lidl"))
    check("lange Aufschrift bleibt normal", tags("Ein Schild mit MUSTERDORF am Haus.", "Musterdorf") == ["Musterdorf"])
    check("Beschreibung ganz in Großbuchstaben zählt nicht", tags("EIN IPTV ROUTER AM HAUS", "Iptv") == ["Iptv"])
    # Schritt 397 (Code-Review): Aufschriften in Anführungszeichen sind keine Abkürzungen
    for satz in ("Schilder 'KULT' und 'TUI' am Haus.", "Schilder „KULT“ und \"TUI\" am Haus.", "Dos rótulos «KULT» y «TUI» en la pared."):
        check(f"Aufschrift bleibt normal: {satz}", tags(satz, "Kult", "Tui") == ["Kult", "Tui"], tags(satz, "Kult", "Tui"))
    check("Apostroph im Wort ist kein Anführungszeichen", tags("Peter's Router mit IPTV und Anna's Box.", "Iptv") == ["IPTV"])
    E_ = M["ft_einstellungen"]; alt_pruefung = E_.RECHTSCHREIBPRUEFUNG
    E_.RECHTSCHREIBPRUEFUNG = False
    check("Rechtschreibprüfung aus: keine Änderung", tags(B, "Iptv") == ["Iptv"])
    E_.RECHTSCHREIBPRUEFUNG = alt_pruefung
    T.LAUF_FORMEN = {"usb": "Usb"}
    check("von der KI richtig geschrieben bleibt", tags("Ein USB-Stick am Haus.", "USB") == ["USB"])
    T.LAUF_FORMEN = {}
    T.BESTAND = {"iptv": "Iptv"}
    check("vorhandener Tag hat Vorrang", tags(B, "Iptv") == ["Iptv"], tags(B, "Iptv"))
    T.BESTAND, T.LAUF_FORMEN = {}, {"iptv": "Iptv"}
    check("im selben Lauf gilt die erste Schreibweise", tags(B, "Iptv") == ["Iptv"], tags(B, "Iptv"))
    T.LAUF_FORMEN = {}
    RS.ist_richtig = lambda w: None
    check("ohne Wörterbuch keine Änderung", tags(B, "Iptv") == ["Iptv"])
    check("keine Beschreibung: kein Fehler", T.bereinige_ki_tags(["Iptv"], {}) == ["Iptv"])
    RS.ist_richtig = alt_richtig
    print("  INFO Wörterbuch:", {w: alt_richtig(w) for w in ("Iptv", "iptv", "Ssid", "ssid", "Stop", "Haus")},
          tags(B, "Iptv", "Ssid"))
finally:
    RS.ist_richtig, T.BESTAND, T.LAUF_FORMEN = alt_richtig, alt_bestand, alt_formen

print("2) Herkunft „Ordner-Angaben“")
check("Anzeige aus der Sprachdatei", SI.art_text(FS.ART_ORDNERANGABEN) == SP.text("seite_sicherungen", "arten", "ordnerangaben"),
      SI.art_text(FS.ART_ORDNERANGABEN))
check("Tag-Editor bleibt", SI.art_text(FS.ART_TAGEDITOR) == SP.text("seite_sicherungen", "arten", "tageditor"))
arten = []
alt_starte = FS.starte_lauf_sicherung
FS.starte_lauf_sicherung = lambda modell, schreibt_immer=False, art=None: arten.append((modell, art))
alt_leer = TE.editor_leer
TE.editor_leer = lambda a: False
try:
    for art in (None, FS.ART_ORDNERANGABEN):
        TE.editor_schreiben(tmp, {os.path.join(tmp, "x.jpg"): {}}, None, fortschritt=lambda *a, **k: None,
                            abbruch=lambda: True, art=art)
finally:
    FS.starte_lauf_sicherung, TE.editor_leer = alt_starte, alt_leer
check("editor_schreiben gibt die Herkunft weiter", arten == [(FS.MODELL_TAGEDITOR, FS.ART_TAGEDITOR),
                                                            (FS.MODELL_TAGEDITOR, FS.ART_ORDNERANGABEN)], arten)
quelle = open(os.path.join(paket, "gui_seite_einstellungen.py"), encoding="utf-8").read()
check("Fenster „Ordner-Angaben“ nennt sich als Herkunft", "art=ft_sicherung.ART_ORDNERANGABEN" in quelle)

for s in ("de", "en", "es"):                         # Schritt 399: die Fertig-Meldung nannte noch den „Tag-Editor“
    lies_ = lambda n: json.load(open(os.path.join(paket, "sprachen", s, n), encoding="utf-8"))
    check(f"{s}: Fertig-Meldung nennt dieselbe Herkunft wie „Sicherungen“", lies_("seite_sicherungen.json")["arten"]["ordnerangaben"]
          in lies_("seite_einstellungen.json")["dialog"]["schreiben"]["rueckgaengig"])

print("3) Protokoll nach einer Aufgabe")
gui.lade_modelle = lambda url: []
gui.messagebox.showinfo = lambda *a, **k: None
gui.messagebox.showwarning = gui.messagebox.showinfo
gui.messagebox.showerror = lambda *a, **k: print("showerror", a[1:])
pf = os.path.join(tmp, "gui.json")
json.dump({"BILD_ORDNER": tmp}, open(pf, "w", encoding="utf-8"))
fenster = tk.Toplevel(root); fenster.withdraw()
app = gui.App(fenster, pf)
S = "bereinigen"


def warte(sek=0.4):
    ende = time.time() + sek
    while time.time() < ende:
        fenster.update(); time.sleep(0.02)


def aufgabe(funktion=lambda: print("fertig")):
    """Aufgabe wie im Programm; gibt zurück, ob das Protokoll während und nach der Aufgabe offen ist."""
    stand = {}
    app._starte_aufgabe(funktion, "Test", nach_ende=lambda: stand.update(nach=app.protokoll_offen[S]))
    stand["waehrend"] = app.protokoll_offen[S]
    ende = time.time() + 10
    while "nach" not in stand and time.time() < ende:
        warte(0.05)
    warte()
    return stand["waehrend"], stand.get("nach"), app.protokoll_offen[S]


app.zeige_seite(S)
inhalt = app.werkzeug_teile[S][2]
# Fenster genau so hoch, dass die Seite passt, aber nicht auch noch das Protokoll
app.root.maxsize(6000, 6000)                          # sonst begrenzt der Bildschirm die Höhe
app.root.geometry("1500x1300+-4000+0"); app.root.deiconify(); warte(0.8)
platz, bedarf, kopf, mindest = app._werkzeug_masse(S)
if platz - bedarf - kopf < mindest + 40:              # große Skalierung: 1300 px reichen nicht für Seite + Protokoll
    app.root.geometry(f"1500x{1300 + mindest + 40 - (platz - bedarf - kopf)}+-4000+0"); warte(0.8)
    platz, bedarf, kopf, mindest = app._werkzeug_masse(S)
gross = app.root.winfo_height()
print(f"  INFO Ordner bereinigen: Höhe {gross}, Platz {platz}, Inhalt {bedarf}, Leiste {kopf}, Protokoll mind. {mindest}")
knapp = gross - (platz - bedarf - kopf) + mindest // 2
app.root.geometry(f"1500x{knapp}+-4000+0"); warte(0.8)
check("vorher: Seite ganz zu sehen, Protokoll zu", not app.protokoll_offen[S] and not inhalt.rollbar(), app._werkzeug_masse(S))
erg = aufgabe()
check("wenig Platz: während der Aufgabe offen, zur Meldung am Ende schon wieder zu", erg == (True, False, False), erg)
check("… Seite wieder ganz zu sehen (kein Rollen, nichts abgeschnitten)", not inhalt.rollbar()
      and inhalt.cv.winfo_height() >= inhalt.inhalt.winfo_reqheight(),
      (inhalt.cv.winfo_height(), inhalt.inhalt.winfo_reqheight()))


kopfzeile = lambda: app.protokoll_kopf[S].cget("text")
check("… Ergebnis steht neben „Protokoll anzeigen“ (ohne Ergebniszeile: letzte Protokollzeile)",
      kopfzeile().startswith(SP.text("haupt", "protokoll", "anzeigen")) and kopfzeile().endswith("fertig"), kopfzeile())
aufgabe(lambda: M["ft_ausgabe"].zeile("Umbenannt: 9 | Fehler: 0", art="ergebnis", fehler=0))
check("… mit Ergebniszeile", "Umbenannt: 9 | Fehler: 0" in kopfzeile(), kopfzeile())
check("… Seite trotzdem ganz zu sehen", not inhalt.rollbar())
app.protokoll_umschalten(S, True); app.protokoll_umschalten(S, False)
check("… nach dem Ansehen weg", kopfzeile() == SP.text("haupt", "protokoll", "anzeigen"), kopfzeile())
app.protokoll_manuell.discard(S)


def mit_fehler():
    M["ft_ausgabe"].zeile("Testfehler", stufe="fehler")


erg = aufgabe(mit_fehler)
check("nach Fehlern bleibt es offen", erg == (True, True, True), erg)
erg = aufgabe()
check("… und geht nach der nächsten fehlerfreien Aufgabe zu", erg == (True, False, False), erg)
app.protokoll_umschalten(S, True); warte()
erg = aufgabe()
check("vom Nutzer geöffnet: bleibt offen", erg == (True, True, True), erg)
app.protokoll_umschalten(S, False); warte()
app.root.geometry(f"1500x{gross}+-4000+0"); warte(0.8)
erg = aufgabe()
check("vom Nutzer zugeklappt: danach wieder zu, auch wenn Platz wäre", erg == (True, False, False)
      and S in app.protokoll_manuell, erg)
app.protokoll_manuell.discard(S); app._werkzeug_platz(S); warte()
erg = aufgabe()
check("genug Platz: bleibt offen", erg == (True, True, True), erg)
app.root.geometry(f"1500x{knapp}+-4000+0"); warte(0.8)
check("… und geht zu, wenn das Fenster kleiner wird", not app.protokoll_offen[S])

print("4) Inhalt wächst bei offenem Protokoll (Schritt 469, Nutzer 19.12.2026: „Das Statusfenster unten schneidet oben was weg“)")
app.root.geometry(f"1500x{gross + 200}+-4000+0"); warte(0.8)
app.protokoll_umschalten(S, True); warte()
alt_text = app.ablauf_optionen.cget("text")
app.ablauf_optionen.configure(text=alt_text + "\nZeile A\nZeile B\nZeile C")   # wie neue „Gewählte Optionen“
app.werkzeug_neu_messen(S); warte()

check("Seite ganz zu sehen, Protokoll offen darunter", app.protokoll_offen[S] and not inhalt.rollbar()
      and inhalt.cv.winfo_height() >= inhalt.inhalt.winfo_reqheight(),
      (app.protokoll_offen[S], inhalt.cv.winfo_height(), inhalt.inhalt.winfo_reqheight()))
app.ablauf_aktualisieren(); warte()                   # setzt den Text zurück und misst selbst neu
check("… und nach „ablauf_aktualisieren“ wieder passend", not inhalt.rollbar()
      and inhalt.cv.winfo_height() >= inhalt.inhalt.winfo_reqheight())
zeilen = lambda: int(app.ausgaben["werkzeuge"].cget("height"))
check("genug Platz: Protokoll mit 5 Zeilen", zeilen() == 5, zeilen())
app.root.geometry(f"1500x{knapp}+-4000+0"); warte(0.8)
check("wenig Platz: Protokoll gibt Zeilen ab, damit die Seite nicht rollt (Schritt 536)", 2 <= zeilen() < 5, zeilen())
unten = app.werkzeug_teile[S][1]
check("wenig Platz, Protokoll offen: es nimmt der Seite keinen Platz weg (nur eigene Höhe)",
      app.protokoll_offen[S] and str(unten.pack_info().get("expand")) in ("0", "False", "false"), unten.pack_info())
app.protokoll_umschalten(S, False); warte()

try:
    app.root.destroy()
except tk.TclError:
    pass
shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
