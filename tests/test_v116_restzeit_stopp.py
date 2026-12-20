# Teil des Testpakets fuer Fotiqueta. Start aller Tests: python tests\alle_tests.py
# Schritt 469 (Nutzer 19.12.2026): „Ordner prüfen“ zeigt Teil x von 3 und die Restzeit dieses Teils; die Duplikat-Suche
# lässt sich schon beim ersten Durchgang stoppen und sagt, wie viele Dateien verglichen werden.
import os, sys, gc, json, tempfile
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
import ft_pruefung
M = sys.modules
P, TE, NA, A, S = M["ft_pruefung"], M["ft_tageditor"], M["ft_nacharbeiten"], M["ft_ausgabe"], M["ft_sprache"]
b = os.path.join(tempfile.mkdtemp(), "Bilder")
os.makedirs(b)
for i in range(30):
    with open(os.path.join(b, f"F{i:02}.jpg"), "wb") as f:
        f.write(b"\xff\xd8\xff\xda" + bytes([65 + i]) * (50 + i) + b"\xff\xd9")
TE.editor_lies_dateien = lambda pfade, abbruch=None, fortschritt=None, **k: {p: TE.editor_info({"SourceFile": p}) for p in pfade}


class Uhr:                              # jede Abfrage 10 s später - so kommt die Restzeit sicher
    t = 1000.0

    def time(self):
        Uhr.t += 10
        return Uhr.t


zeilen = []
alt_hoerer, alt_time = A.HOERER, P.time
A.HOERER = lambda text, kennung: zeilen.append((text, kennung))
P.time = Uhr()
try:
    print("1) Ordner prüfen: Teil und Restzeit")
    P.ordner_pruefen(b)
    stand = [t for t, k in zeilen if k.get("art") == "aufgabe" and k.get("teil") is None and k["nr"] < k["gesamt"]]
    teil1 = S.text("seite_pruefen", "lauf", "teil", nr=1, gesamt=3)
    noch = S.text("allgemein", "restzeit", zeit="").split("{")[0].strip()[:6]
    check("Zwischenstand nennt „Teil 1 von 3“", any(teil1 in t for t in stand), stand[:3])
    check("und eine Restzeit", any(teil1 in t and " · " in t.split(teil1)[1] for t in stand), stand[:3])
    schluss = [t for t, k in zeilen if k.get("art") == "aufgabe" and k.get("teil") is None and k["nr"] == k["gesamt"]]
    check("Schlusszeile eines Teils ohne Teil/Restzeit", schluss and not any("·" in t for t in schluss), schluss)
finally:
    A.HOERER, P.time = alt_hoerer, alt_time

print("2) Duplikat-Suche: Stopp schon beim ersten Durchgang")
gerufen = []


def stopp():
    gerufen.append(1)
    return True


check("Abbruch vor dem ersten Vergleich -> None", NA.suche_duplikate(b, abbruch=stopp) is None and gerufen)
check("keine neue Duplikate.csv", not os.path.isfile(os.path.join(M["dateinamen_bereinigen"].ablage(b), NA.DUPLIKATE_DATEI)))

print("3) Texte in allen Sprachen")
for l in ("de", "en", "es"):
    J = lambda *t: json.load(open(os.path.join(paket, "sprachen", l, *t), encoding="utf-8-sig"))
    sp, sb, na = J("seite_pruefen.json"), J("seite_bereinigen.json"), J("nacharbeiten.json")
    k = na["duplikate"]["kandidaten"]
    check(f"{l}: Teil, Stoppen, Wird gesucht, mögliche Duplikate",
          "{nr}" in sp["lauf"]["teil"] and "{gesamt}" in sp["lauf"]["teil"]
          and sb["assistent"]["knoepfe"]["stoppen"].startswith("■ ") and sb["assistent"]["knoepfe"]["stoppen_hinweis"]
          and sb["assistent"]["dup_sucht"] and "{zahl}" in k["eins"] and "{gesucht}" in k["mehr"] and "{zahl}" in k["mehr"],
          (sp["lauf"], sb["assistent"]["knoepfe"], k))

print("4) Gesperrte Knöpfe grau, nicht blau (Nutzer 19.12.2026: „der Button bleibt im Lauf blau“)")
try:
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk(); root.withdraw()
    G = __import__("gui_stil")
    k = G.Knopf(root, "Start", lambda: None, art="primaer")
    k.sperren(True)
    check("Knopf (primär) gesperrt: grauer Grund, graue Schrift", k.cget("bg") == G.GESPERRT_GRUND
          and k.cget("fg") == G.HELLGRAU, (k.cget("bg"), k.cget("fg")))
    k._raus()
    check("... auch nach dem Darüberfahren", k.cget("bg") == G.GESPERRT_GRUND, k.cget("bg"))
    k.sperren(False)
    check("freigegeben wieder blau", k.cget("bg") == G.AKZENT, k.cget("bg"))
    rot = G.Knopf(root, "Stopp", lambda: None, art="stopp"); rot.sperren(True)
    check("Stopp gesperrt: grau", rot.cget("bg") == G.GESPERRT_GRUND)
    quelle = open(os.path.join(paket, "gui_stil.py"), encoding="utf-8").read()
    teil = quelle.split('st.map("Primaer.TButton"', 1)[1].split("st.configure", 1)[0]
    check("Primaer.TButton gesperrt: grau, nicht hellblau", '("disabled", GESPERRT_GRUND)' in teil
          and '("disabled", HELLGRAU)' in teil and "#c9d3e3" not in teil, teil[:200])
    root.destroy()
except tk.TclError as e:
    check("Fenster verfügbar", False, e)

print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
sys.exit(1 if fail else 0)
