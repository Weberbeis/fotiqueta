# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 480 (Nutzer 19.12.2026): Zeile „KI-Modell“ im Kopf nur auf Seiten aktiv, auf denen die KI arbeitet („Fotos
# taggen“, „Technik & System“), sonst ausgegraut - die Einstellung bleibt. ExifTool-Schild und Links oben (Zeile
# Bilderordner), KI-Schild unten neben dem KI-Modell.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, gc, tempfile, importlib.util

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
HELL = gui.gui_stil.HELLGRAU


def grau():
    return (str(app.modell_box.cget("state")) == "disabled", str(app.ki_modell_label.cget("foreground")) == HELL,
            app.ki_auswahl_knopf.instate(["disabled"]))


print("1) Seiten mit und ohne KI")
check("Start auf „Fotos taggen“: Zeile aktiv", app.aktive_seite == "taggen" and grau() == (False, False, False), grau())
for seite in ("pruefen", "bereinigen", "ordnerangaben", "gesichter", "haustiere", "tageditor", "alben", "sicherungen"):
    app.zeige_seite(seite); fenster.update()
    check(f"„{seite}“: KI-Modell, Beschriftung und „Auswählen …“ grau", grau() == (True, True, True), grau())
app.zeige_seite("system"); fenster.update()
check("„Technik & System“: Zeile aktiv", grau() == (False, False, False), grau())
app.zeige_seite("taggen"); fenster.update()
check("zurück auf „Fotos taggen“: wieder aktiv", grau() == (False, False, False), grau())
modell = app.vars["MODELL"].get()
app.zeige_seite("pruefen"); app.zeige_seite("taggen")
check("die Einstellung selbst bleibt unverändert", app.vars["MODELL"].get() == modell and not app.ki_aus())

# Schritt 499: erst die echte Server-Prüfung vom Start (after 200 ms) abwarten - sonst setzt sie mitten in die
# Prüfung „… wird geprüft …“ (Fehlschlag am 20.12.2026)
import time as _zeit
_beginn = _zeit.time()
while _zeit.time() - _beginn < 15 and (_zeit.time() - _beginn < 0.6 or "…" in app.lm_status.cget("text")):
    fenster.update(); _zeit.sleep(0.05)
app._schild(app.lm_status, "LM Studio nicht erreichbar", "fehler")
check("KI-Schild auf „Fotos taggen“ rot", app.lm_status.cget("fg") == gui.gui_stil.ROT)
app.zeige_seite("pruefen"); fenster.update()
check("auf „Ordner prüfen“: gleicher Text, aber grau", app.lm_status.cget("fg") == gui.gui_stil.GRAU
      and "nicht erreichbar" in app.lm_status.cget("text"), (app.lm_status.cget("fg"), app.lm_status.cget("text")))
app._schild(app.lm_status, "LM Studio · 2 Modelle", "ok")
check("neue Meldung auf einer Seite ohne KI bleibt grau", app.lm_status.cget("fg") == gui.gui_stil.GRAU)
app.zeige_seite("taggen"); fenster.update()
check("zurück auf „Fotos taggen“: wieder grün", app.lm_status.cget("fg") == gui.gui_stil.GRUEN
      and app.lm_status.cget("text") == "● LM Studio · 2 Modelle", app.lm_status.cget("text"))

print("2) Ohne KI")
if "KI_SERVER" in app.vars:
    app.vars["KI_SERVER"].set("aus")
    app._ki_server_zeigen(); fenster.update()
    check("ohne KI auf „Fotos taggen“: Modellfeld aus, „Auswählen …“ bleibt bedienbar",
          str(app.modell_box.cget("state")) == "disabled" and not app.ki_auswahl_knopf.instate(["disabled"]))
    app.zeige_seite("bereinigen"); fenster.update()
    app._ki_server_zeigen(); fenster.update()
    check("ohne KI, Seite ohne KI: „Auswählen …“ bleibt grau (auch nach neuem Prüfen)",
          app.ki_auswahl_knopf.instate(["disabled"]))
    check("… und das Schild sagt nur „Ohne KI“ (nicht „einschalten mit ‚Auswählen …‘“)",
          app.lm_status.cget("text") == "● Ohne KI", app.lm_status.cget("text"))
    app.zeige_seite("taggen"); fenster.update()
    check("auf „Fotos taggen“ wieder mit Hinweis auf „Auswählen …“",
          app.lm_status.cget("text") == "● Ohne KI – einschalten mit „Auswählen …“", app.lm_status.cget("text"))
    app.zeige_seite("taggen")

print("3) Schilder im Kopf")
fenster.deiconify(); fenster.geometry("1500x900"); fenster.update()
y = lambda w: w.winfo_rooty()
check("ExifTool-Schild in der Zeile Bilderordner (oben)", y(app.et_status) < y(app.modell_box) - gui.gui_stil.px(8),
      (y(app.et_status), y(app.modell_box)))
check("KI-Schild in der Zeile KI-Modell (unten)", abs(y(app.lm_status) - y(app.modell_box)) < gui.gui_stil.px(16),
      (y(app.lm_status), y(app.modell_box)))
check("Anleitung/Neuigkeiten/Updates oben neben ExifTool", abs(y(app.kopf_links) - y(app.et_status)) < gui.gui_stil.px(16)
      and app.kopf_links.winfo_rootx() > app.et_status.winfo_rootx(), (y(app.kopf_links), y(app.et_status)))

print("4) Schritt 482: Schließen während einer Aufgabe")
gefragt = []
echt = gui.gui_dialoge.rueckfrage
gui.gui_dialoge.rueckfrage = lambda eltern, kopf, abschnitte, ja, nein=None, **k: (gefragt.append((kopf, abschnitte, ja, nein)), False)[1]
app.lauf.laeuft = lambda: True
app.aufgabe_art, app.aufgabe_titel = "aufgabe", "Ordner prüfen ..."
app.beim_schliessen()
check("Aufgabe: Überschrift mit ihrem Namen, Knöpfe mit Verb", gefragt and gefragt[-1][0] == "„Ordner prüfen“ läuft noch"
      and gefragt[-1][2] == "Abbrechen und schließen" and gefragt[-1][3] == "Weiterlaufen lassen", gefragt[-1:])
check("… kein Text in Klammern, kein „Bild“", not any("(" in str(a[1]) or "Bild" in str(a[1]) for a in gefragt[-1][1]),
      gefragt[-1][1])
check("„Weiterlaufen lassen“: Programm bleibt offen", not app.schliessen_nach_ende)
app.aufgabe_art = "lauf"
app.beim_schliessen()
check("KI-Lauf: „Ein KI-Lauf ist aktiv“, „Stoppen und schließen“", gefragt[-1][0] == "Ein KI-Lauf ist aktiv"
      and gefragt[-1][2] == "Stoppen und schließen", gefragt[-1:])
gui.gui_dialoge.rueckfrage = echt
app.lauf.laeuft = lambda: False

root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
