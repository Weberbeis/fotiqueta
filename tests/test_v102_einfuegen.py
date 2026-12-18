# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 435 (Nutzer 17.12.2026: „mit Copy/paste Fotiqueta zum hängen gebracht“): in einzeilige Felder wird kein sehr
# langer Text eingefügt, Zeilenumbrüche verschwinden. Ohne Zwischenablage des Rechners (clipboard_get ersetzt).
import os, sys, gc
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
import gui_stil as S
import gui_dialoge as D
seite = "\n".join(f"montreal wetter {i}" for i in range(3000))
check("normaler Text unverändert", S.text_fuer_feld("Montreal ") == "Montreal ")
check("Zeilenumbrüche und Tabs werden Leerzeichen", S.text_fuer_feld("Montreal\r\n\tQuébec\n\n") == "Montreal Québec")
check("Liste für Tags", S.text_fuer_feld("Urlaub\nSchnee\n", ", ") == "Urlaub, Schnee")
check("ganze Webseite: zu lang", S.text_fuer_feld(seite) is None and S.text_fuer_feld("x" * 1001) is None
      and S.text_fuer_feld("x" * 1000) == "x" * 1000)
try:
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk(); root.withdraw(); root.attributes("-alpha", 0.0)
except Exception as e:
    print(f"Ohne Fenster: nur Teil 1 ({e})")
    root = None
if root:
    S.richte_neuen_stil_ein(root)
    f = tk.Toplevel(root); f.geometry("400x200+-4000+0")
    meldungen, ablage = [], [""]
    D.messagebox.showwarning = lambda t, x, **k: meldungen.append(x)       # Schritt 438: gelb, nicht blau
    D.messagebox.showinfo = lambda t, x, **k: meldungen.append("BLAU")
    tk.Misc.clipboard_get = lambda self, **k: ablage[0]

    def einfuegen(w, text):
        ablage[0] = text
        w.event_generate("<<Paste>>"); root.update()
    for art in (ttk.Entry, ttk.Combobox, ttk.Spinbox):
        w = art(f); w.pack(); root.update()
        einfuegen(w, "Montreal\nKarte")
        erst = w.get()
        w.selection_range(0, "end"); einfuegen(w, "Toronto")
        check(f"{art.__name__}: eine Zeile, Markiertes wird ersetzt", (erst, w.get()) == ("Montreal Karte", "Toronto"), (erst, w.get()))
        meldungen.clear(); einfuegen(w, seite)
        check(f"{art.__name__}: Webseite nicht eingefügt, Meldung nennt die Länge", w.get() == "Toronto" and len(meldungen) == 1
              and "zu lang" in meldungen[0], meldungen)
        w.configure(state="readonly"); einfuegen(w, "x")
        check(f"{art.__name__}: schreibgeschützt bleibt schreibgeschützt", w.get() == "Toronto")
    var = tk.StringVar()
    t = S.TagEingabe(f, var); t.pack(); root.update()
    einfuegen(t.feld, "Urlaub\nSchnee\nMontreal"); t.uebernehmen()
    check("Feste Tags/Alben: aus jeder Zeile ein eigener Eintrag", t.tags() == ["Urlaub", "Schnee", "Montreal"], var.get())
    print("Schritt 439: ein Tag, Ort oder Name höchstens 100 Zeichen")
    ort = ttk.Entry(f, style="Eingabe.TEntry"); ort.pack(); root.update()
    meldungen.clear(); einfuegen(ort, "x" * 100); passt = ort.get()
    ort.delete(0, "end"); einfuegen(ort, "y" * 101)
    check("Ort: 100 Zeichen gehen, 101 nicht, Meldung nennt beide Zahlen", passt == "x" * 100 and ort.get() == ""
          and len(meldungen) == 1 and "101" in meldungen[0] and "100" in meldungen[0], (meldungen, ort.get()))
    meldungen.clear(); einfuegen(ort, seite)
    check("Ort: ganze Webseite - Meldung nennt 100 statt 1.000", len(meldungen) == 1 and "sind 100." in meldungen[0], meldungen)
    var.set(""); meldungen.clear()
    einfuegen(t.feld, "\n".join(f"Schlagwort {i}" for i in range(30))); t.uebernehmen()
    check("Tags: Liste mit 30 Tags geht weiter", len(t.tags()) == 30 and not meldungen, (len(t.tags()), meldungen))
    var.set(""); einfuegen(t.feld, "Urlaub\n" + "z" * 150)
    check("Tags: ein zu langer Eintrag - nichts eingefügt", t.tags() == [] and t.feld.get() == "" and len(meldungen) == 1
          and "150" in meldungen[0], meldungen)
    meldungen.clear(); einfuegen(t.feld, "\n".join(f"Schlagwort {i}" for i in range(100)))
    check("Tags: 100 kurze Tags auf einmal - die Grenze für Listen wird genannt", len(meldungen) == 1 and "sind 1.000." in meldungen[0],
          meldungen)
    pfad = ttk.Entry(f); pfad.pack(); root.update(); meldungen.clear(); einfuegen(pfad, "C:\\Fotos\\" + "a" * 240)
    check("Ordnerpfad über 100 Zeichen geht weiter", len(pfad.get()) == 249 and not meldungen, meldungen)
    print("Schritt 436: Rückfragen bleiben bedienbar")
    stand = {}

    def schau(rest=25):
        d, k = D.LETZTER_DIALOG
        stand["hoehe"], stand["knopf"] = d.winfo_height(), k[0].winfo_rooty() + k[0].winfo_height()
        stand["bild"] = d.winfo_screenheight()
        if rest and max(stand["hoehe"], stand["knopf"]) > stand["bild"]:      # Verkleinern kommt verzögert an: bis 5 s warten
            root.after(200, schau, rest - 1)
            return
        k[0].invoke()
    f.geometry("400x200+100+100")
    for name, args in (("langer Abschnitt", dict(abschnitte=[("text", "montreal wetter karte " * 2000)])),
                       ("sehr viele Zeilen", dict(abschnitte=[("punkte", [(True, f"Punkt {i}") for i in range(200)])]))):
        root.after(600, schau)
        erg = D.waehle_knopf(f, "x", [("Ja", 1), ("Nein", 0)], kopf="Frage", **args)
        check(f"{name}: Fenster passt auf den Bildschirm, Knöpfe sichtbar", erg == 1 and stand["hoehe"] <= stand["bild"]
              and stand["knopf"] <= stand["bild"], stand)
    f.destroy(); root.destroy()
print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
