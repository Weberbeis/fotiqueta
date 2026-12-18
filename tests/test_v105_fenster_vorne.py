# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 443 (Nutzer 17.12.2026: „Das fenster ‚nacharbeiten‘ kam nicht in den Vordergrund beim öffen“): Werkzeug-Fenster
# holen sich kurz nach dem Öffnen noch einmal nach vorne - nicht, wenn eine Rückfrage oder ein anderes Fenster dran ist.
import os, sys, gc, time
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


import Fotiqueta_kern
import gui_dialoge as D
try:
    import tkinter as tk
    root = tk.Tk(); root.geometry("500x300+40+40")
except Exception as ex:
    print(f"ÜBERSPRUNGEN: ohne Fenster ({ex})")
    sys.exit(0)


def warte(sek):
    ende = time.time() + sek
    while time.time() < ende:
        root.update(); time.sleep(0.01)


geholt = []
D.fenster_nach_vorne = lambda w: geholt.append(str(w))        # zählt nur - ohne den Bildschirm des Rechners zu stören
fokus = {"w": None}
warte(0.3)


def neu():
    geholt.clear()
    f = tk.Toplevel(root); tk.Button(f, text="x").pack()
    f.focus_get = lambda: fokus["w"]
    return f


fokus["w"] = root
f = neu(); D.ueber_hauptfenster(f, root, 400, 300)
warte(0.6)
check("neues Fenster, Windows aktiviert danach das Hauptfenster: wieder nach vorne", geholt and set(geholt) == {str(f)}, geholt)
f.destroy()
f = neu(); fokus["w"] = f; D.ueber_hauptfenster(f, root, 400, 300); warte(0.6)
check("Fenster ist schon vorne: nichts zu tun", not geholt, geholt)
f.destroy()
f = neu(); k = tk.Toplevel(f); fokus["w"] = k; D.ueber_hauptfenster(f, root, 400, 300); warte(0.6)
check("Rückfrage über dem Fenster hat den Fokus: nicht verdrängen", not geholt, geholt)
f.destroy()
f = neu(); fokus["w"] = root; D.ueber_hauptfenster(f, root, 400, 300); f.withdraw(); warte(0.6)
check("inzwischen verstecktes Fenster bleibt versteckt", not geholt and f.state() == "withdrawn", (geholt, f.state()))
f.destroy()
f = neu(); D.ueber_hauptfenster(f, root, 400, 300); f.destroy()
fehler = []
root.report_callback_exception = lambda *a: fehler.append(a)
warte(0.6)
check("sofort wieder geschlossen: kein Fehler", not fehler and not geholt, (fehler, geholt))
f = neu(); D.werkzeug_vorne(f)
check("schon offenes Fenster: gleich nach vorne", geholt == [str(f)], geholt)
warte(0.5)
root.destroy()
quellen = {n: open(os.path.join(paket, n), encoding="utf-8").read() for n in os.listdir(paket) if n.startswith("gui_") and n.endswith(".py")}
check("alle Werkzeug-Seiten nutzen diesen Weg (kein einfaches lift + focus_set mehr)",
      not [n for n, q in quellen.items() if "f.fenster.focus_set()" in q], [n for n, q in quellen.items() if "f.fenster.focus_set()" in q])
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
