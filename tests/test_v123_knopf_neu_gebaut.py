# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 497 (Nutzer 20.12.2026, Bild: „Pause“ in „Ordner prüfen“ -> „Exception in Tkinter callback … TypeError:
# Knopf.__init__.<locals>.<lambda>() missing 1 required positional argument: 'e'“): ein Knopf, dessen Befehl ihn selbst
# zerstört und einen neuen baut (Pause -> Fortsetzen -> Pause), darf danach keinen Fehler im Zeitgeber auslösen.
import os as _os
SKRIPT = _os.environ.get("FOTIQUETA_SKRIPT") or _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), "..", "Fotiqueta_kern.py")
import sys, os, gc, time, tempfile

_os.environ["APPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(SKRIPT)))
gc.disable()                                   # Fallstrick Schritt 425 (Fenstertests ohne mainloop)
import tkinter as tk
import gui_stil

ok = fail = 0
def check(name, cond, info=""):
    global ok, fail
    if cond: ok += 1; print("  OK  ", name)
    else: fail += 1; print("  FAIL", name, "->", info)

root = tk.Tk()
root.withdraw()
fehler = []
root.report_callback_exception = lambda t, w, tb: fehler.append(f"{t.__name__}: {w}")
reihe = tk.Frame(root); reihe.pack()
gedrueckt = [0]
knoepfe = []

def neu_bauen():
    gedrueckt[0] += 1
    for w in reihe.winfo_children():
        w.destroy()
    k = gui_stil.Knopf(reihe, f"Knopf {gedrueckt[0]}", neu_bauen, art="pause" if gedrueckt[0] % 2 else "primaer",
                       hinweis="Hinweis")
    k.pack()
    knoepfe.append(k)

neu_bauen()
print("1) Knopf baut sich beim Klick 40-mal neu")
for _ in range(40):
    knoepfe[-1]._gedrueckt()
    gc.collect()                               # alte Lambdas freigeben - gleiche Speicheradresse wie früher möglich
    root.update()
ende = time.time() + 0.6
while time.time() < ende:                      # die Zeitgeber (140 ms) ablaufen lassen
    root.update(); time.sleep(0.02)
check("Befehl jedes Mal ausgeführt", gedrueckt[0] == 41, gedrueckt[0])
check("kein Fehler im Zeitgeber (Tasten-Lambda ohne Ereignis)", not fehler, fehler[:3])
check("nach dem Klick: Farbe wieder normal bzw. Darüberfahren", knoepfe[-1].cget("bg") in (knoepfe[-1].normal, knoepfe[-1].hover))

print("2) der Zeitgeber nach dem Klick hängt am Hauptfenster, nicht am Knopf")
_echt_after, _gerufen = tk.Misc.after, []
def _after(self, ms, func=None, *args):
    _gerufen.append(self)
    return _echt_after(self, ms, func, *args)
tk.Misc.after = _after
try:
    knoepfe[-1]._gedrueckt()
finally:
    tk.Misc.after = _echt_after
check("Zeitgeber über das Hauptfenster (überlebt das Zerstören des Knopfs)", bool(_gerufen) and all(w is root for w in _gerufen),
      _gerufen)
ende = time.time() + 0.4
while time.time() < ende:
    root.update(); time.sleep(0.02)
check("auch danach kein Fehler", not fehler, fehler[:3])

print("3) gewöhnlicher Knopf: kurzes Aufhellen kehrt zurück")
k = gui_stil.Knopf(root, "Normal", lambda: None, art="primaer"); k.pack()
root.update()
k._gedrueckt()
check("beim Klick tiefer gefärbt", k.cget("bg") == k.GEDRUECKT["primaer"], k.cget("bg"))
ende = time.time() + 0.4
while time.time() < ende:
    root.update(); time.sleep(0.02)
check("danach wieder normal", k.cget("bg") == k.normal, k.cget("bg"))
check("weiterhin kein Fehler", not fehler, fehler[:3])
root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
